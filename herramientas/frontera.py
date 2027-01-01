#!/usr/bin/env python3
"""
Frontera entre la simulación y la pantalla (docs/analisis/01, sección 7).

Compila aparte juego/src sin optimizar, arma el grafo de llamadas con los .o y sigue todo lo que
alcanzan un paso de juego (Sys::process), los métodos virtuales de los objetos, las órdenes
(RemoteMsg), crear, cargar y guardar una partida, y el arranque sin pantalla (PARTIDA). Falla si
alguna de esas reglas:
  - llama a la pantalla o al sonido, o usa una variable de un archivo de pantalla;
  - escribe o lee el estado de la pantalla (qué está elegido, la vista, la cámara, los menús);
  - está definida en un archivo de pantalla;
o si hay algún camino desde el paso hasta Sys::yield(), que sondea eventos y red.
Lo que las reglas quieran contar va en la cola de eventos (juego/include/SimEvent.h), y lo que tenga que
pasar en el momento, mientras se crea, carga o guarda una partida, en SimFront (juego/include/SimFront.h).

  python3 herramientas/frontera.py             resumen y controles. También: ./sk probar frontera
  python3 herramientas/frontera.py --lista     además, lo que las reglas leen de la pantalla y se acepta
  python3 herramientas/frontera.py --enlazar   además, enlaza las reglas sin los archivos de pantalla, SDL ni OpenAL
  python3 herramientas/frontera.py --fuera-de-la-biblioteca     los archivos de juego/src sin los que se enlaza la simulación
                                               que usa Godot. Los lee frente3d/puente/Makefile

Los objetos y lo que se leyó de cada uno quedan en .sk/frontera: la primera vez tarda un minuto, después sólo
lo que cambió. Límites: ve llamadas y variables globales, no los campos que se leen a través de un puntero.
Las llamadas virtuales a la pantalla (VIRTUALES) y los campos de su estado (ESTADO) los busca en el texto. No
mira los escenarios y lecciones más allá de cargar su archivo.
"""
import argparse, collections, concurrent.futures, inspect, os, pickle, re, subprocess, sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SRC, INC, OBJ = RAIZ/"juego/src", RAIZ/"juego/include", RAIZ/".sk/frontera"

# Archivos que son sólo pantalla, sonido, menús o entrada. Uno nuevo se agrega acá.
PANTALLA = set("""
AM ArtLabel CreditText EncyPlate GameOptionLabels HandOverMenu IconInitial LabelTest LabelText LanguageMenu LoadCheck TextCheck TextFit
OANLINE OBLOB OBOX OBULLDRW OBUTT3D OBUTTCUS OBUTTON OCOLTBL OENCYTXT OFIRMDRW OFIRMIF OFIRMIF2 OFIRMIF3 OFONT
OF_BASEIF OF_CAMPIF OF_FACTIF OF_HARBIF OF_INNIF OF_MARKIF OF_MINEIF OF_MONSIF OF_RESEIF OF_WARIF OGAMCRED OGAMEMP
OGAMENCY OGAMMAIN OGAMMENU OGAMSCE2 OGAMSCEN OGAMSING OGETA OGRPSEL OHELP OIMGRES OINFO OINGMENU OLIGHTN OLIGHTN2
OMOUSE OMOUSECR OMUSIC OOPTMENU OPOWER ORAIN1 ORAIN2 ORAIN3 OR_AI OR_ECO OR_MIL OR_NAT OR_NEWS OR_RANK OR_SPY OR_TECH
OR_TOWN OR_TRADE OSCROLL OSE OSERES OSITEDRW OSLIDCUS OSNOW1 OSNOW2 OSPRIDRW OSPYAIF OSYS OSYS2 OTOWNDRW OTOWNIF OTUTOR OTUTOR2 OUNITDRW
OUNITIF OU_CARAIF OU_GODIF OU_MARIF OVBROWIF OVBROWSE OVGA OVGABUF OVGABUF2 OVGALOCK OVIDEO OVOLUME OWALLRES OWORLD_M
OWORLD_Z SimView SimViewGame vgautil vgautil2
""".split())
# Lo que las reglas le piden al sistema. No es de la pantalla, pero la biblioteca de Godot tiene otros: puente/sim/aislar.cpp
DEL_SISTEMA = {"OERROR", "SysSDL"}
# No tocan la pantalla ni el audio: eligen qué suena y cuán fuerte, escriben una letra en una imagen en memoria, y tienen los textos de la
# Enciclopedia. Las reglas no los llaman, pero el frente 3D sí (puente/sim/sonidos.cpp, fichas.cpp y aprender.cpp)
DEL_FRENTE_3D = {"OSE", "OSERES", "OVOLUME", "ArtLabel", "IconInitial", "LabelText", "OENCYTXT"}
# Métodos virtuales de pantalla: los únicos que un archivo de pantalla puede definir en una clase del juego.
VIRTUALES = """draw draw_frame draw_full_size draw_outlined display_layer put_info detect_info disp_info
disp_unit_profile detect_unit_profile is_in_build_menu""".split()
CLASES_PANTALLA = set("""Matrix MapMatrix ZoomMatrix VBrowse VBrowseIF VBrowseIF_HOut Lightning YLightning SimView""".split())
# Funciones de pantalla que todavía viven en un archivo con reglas.
SUELTAS = re.compile(r"^(disp_|draw|put_info|detect_info|Font::|Vga|Music::|OpenALAudio::|Power::|Info::(disp|update)|Game::show_game_end)")
NO_SUELTAS = {"Config::disp_player_name", "Unit::detect_surround_target"}

# El arranque sin pantalla, y crear, cargar y guardar una partida: por acá entra quien la muestra, además del paso y de las órdenes
PARTIDA = set("""Sys::set_game_dir Sys::set_config_dir Sys::init_data LocaleRes::init LocaleRes::set_language Config::init ConfigAdv::init
AutoTest::before_loop AutoTest::after_frame Game::init Game::deinit Info::init_random_seed Battle::create Sys::begin_loop
GameFile::save_game GameFile::load_game GameFile::set_file_name GameFile::read_game_header GameFile::status_str""".split())

# Estado de la pantalla, por el nombre del campo: lo que está elegido, la vista, la cámara y los menús.
ESTADO = re.compile(r"\b(selected_(?:flag|recno|count|worker_id|unit_id|x_loc|y_loc)|\w+_need_redraw|need_redraw_flag|(?<!save_)view_mode|"
                    r"(?:default_)?viewing_(?:nation|spy)_recno|browse_\w+recno|close_menu_flag|\w*menu_mode|nation_report_mode|(?:bribe|assassinate)_result|"
                    r"action_spy_recno|if_town_recno|power\.\w+|(?:zoom|map)_matrix\w*)\b")
ASIGNA = r"\s*(?:=(?!=)|\+\+|--|[-+]=)"
# Lo que se acepta, y por qué: (función, campo, motivo). Está explicado en docs/analisis/01, sección 7.
ACEPTADO = [
    (r"\w+::clear_ptr", r"selected_\w+|menu_mode", "limpia la copia que va a la suma de control"),
    (r"(\w+::(read|write)_derived|(Unit|Firm)::(read|write))_record", r"selected_\w+|menu_mode", "se guarda con la partida"),
    (r"(Unit|Site|Town|Firm)Array::(read|write)_file", r"selected_(recno|count)|if_town_recno|firm_menu_mode|action_spy_recno|\w+_result", "se guarda con la partida"),
    (r"Info::(read|write)_record", r"\w*viewing_\w+|browse_\w+|nation_report_mode", "se guarda con la partida"),
    (r"Sys::(read|write)_file", r"view_mode", "se guarda con la partida"),
    (r"Info::init", r"browse_\w+|nation_report_mode", "valor inicial de lo que se mira en los reportes, que se guarda con la partida"),
    (r"(Unit|Firm|UnitMarine|FirmWar)::(\1|init)", r"selected_\w+|menu_mode", "valor inicial de un campo del panel que vive en el objeto"),
    (r"Info::(next_day|process_viewing_spy|end_viewing_spy)|NationBase::deinit", r"viewing_\w+|default_viewing_\w+",
     "el espía que mira un reporte secreto puede quedar expuesto: es una acción del jugador"),
    (r"NationArray::new_nation", r"viewing_\w+|default_viewing_\w+", "al crear el reino de la persona"),
    (r"Info::(set_rank_data|get_rank_pos_str)", r"viewing_\w+", "la regla los llama sin pedir contactos; el resultado es sólo del reporte y de la lámina final"),
    (r"UnitArray::\w+", r"selected_\w+", "si la orden viene sin lista, son las unidades marcadas; por red y desde la IA la lista viene siempre"),
]


def compilar():
    """Un .o por fuente, sin optimizar. Cada uno se rehace si cambió algo de lo que incluye."""
    OBJ.mkdir(parents=True, exist_ok=True)
    if not (INC/"config.h").exists():
        sys.exit("Falta juego/include/config.h: corré antes ./sk compilar")
    fuentes = sorted(SRC.glob("*.cpp"))
    for sobra in {f for e in ("o", "d", "leido") for f in OBJ.glob("*." + e)} - {OBJ/(f.stem + "." + e) for f in fuentes for e in ("o", "d", "leido")}:
        sobra.unlink()
    orden = ["g++", "-DHAVE_CONFIG_H", '-DPACKAGE_DATA_DIR=""', '-DLOCALE_DIR=""', "-I", INC, "-include", INC/"config.h",
             "-fsigned-char", "-mfpmath=387", "-ffloat-store", "-I/usr/include/SDL2", "-D_REENTRANT", "-I/usr/include/AL",
             "-O0", "-g1", "-ffunction-sections", "-fdata-sections", "-w", "-MMD", "-c"]
    fechas = {}

    def fecha(ruta):
        if ruta not in fechas:
            fechas[ruta] = os.stat(ruta).st_mtime if os.path.exists(ruta) else float("inf")
        return fechas[ruta]

    def uno(f):
        o, d = OBJ/(f.stem + ".o"), OBJ/(f.stem + ".d")
        if o.exists() and d.exists():
            de, usa = d.read_text().replace("\\\n", " ").split(":", 1)
            usa = usa.split()
            # una copia de trabajo hecha de otra trae los .o de allá, que miran las fuentes de allá
            if de.strip() == str(o) and o.stat().st_mtime > max(fecha(u) for u in usa if not u.startswith("/usr/")):
                return None
        r = subprocess.run([*orden, f, "-o", o], capture_output=True, text=True)
        if r.returncode:
            o.unlink(missing_ok=True)
            return f"{f.name}: {r.stderr[:500]}"
    with concurrent.futures.ThreadPoolExecutor(4) as ex:
        mal = [x for x in ex.map(uno, fuentes) if x]
    if mal:
        sys.exit("No compila:\n" + "\n".join(mal))


def leer_objeto(o):
    """leer_de_nuevo(o), guardado al lado del .o junto con la versión de la función que lo leyó."""
    guardado, version = o.with_suffix(".leido"), inspect.getsource(leer_de_nuevo)
    if guardado.exists() and guardado.stat().st_mtime > o.stat().st_mtime:
        de, res = pickle.loads(guardado.read_bytes())
        if de == version:
            return res
    res = leer_de_nuevo(o)
    guardado.write_bytes(pickle.dumps((version, res)))
    return res


def leer_de_nuevo(o):
    """Símbolos definidos, referencias (de, a, archivo, línea) y renglones de cada función."""
    from elftools.elf.elffile import ELFFile
    from elftools.elf.relocation import RelocationSection
    arch = o.stem
    elf = ELFFile(o.open("rb"))
    secs = [s.name for s in elf.iter_sections()]
    simb = list(elf.get_section_by_name(".symtab").iter_symbols())
    nombre, porsec, defs = {}, collections.defaultdict(list), {}
    for s in simb:
        if s["st_info"]["type"] not in ("STT_FUNC", "STT_OBJECT") or s["st_shndx"] == "SHN_UNDEF":
            continue
        local = s["st_info"]["bind"] == "STB_LOCAL"
        n = f"{arch}|{s.name}" if local else s.name
        nombre[s.name] = n
        if isinstance(s["st_shndx"], int):
            porsec[secs[s["st_shndx"]]].append((s["st_value"], s["st_size"], n))
        defs[n] = (arch, s["st_info"]["type"] == "STT_FUNC", s["st_info"]["bind"] == "STB_WEAK")

    def cual(n, pos):
        if n in porsec:
            return next((x for v, t, x in porsec[n] if v <= pos < v + max(t, 1)), porsec[n][0][2])
        return None if n.startswith(".") else nombre.get(n, n)
    refs, reng = set(), collections.defaultdict(set)
    for s in elf.iter_sections():           # tablas virtuales y tablas de funciones
        if isinstance(s, RelocationSection) and secs[s["sh_info"]].startswith((".data", ".rodata")):
            for r in s.iter_relocations():
                y = simb[r["r_info_sym"]]
                a = cual(secs[y["st_shndx"]] if y["st_info"]["type"] == "STT_SECTION" else y.name, r.entry.get("r_addend", 0))
                de = cual(secs[s["sh_info"]], r["r_offset"])
                if a and de:
                    refs.add((de, a, arch, 0))
    txt = subprocess.run(["objdump", "-drl", "--no-show-raw-insn", o], capture_output=True, text=True, env={**os.environ, "LC_ALL": "C"}).stdout
    fun, arc, lin = None, arch, 0
    for l in txt.split("\n"):
        if m := re.match(r"^[0-9a-f]+ <(.+)>:$", l):
            fun = nombre.get(m[1], m[1])
        elif m := re.match(r"^(\S+\.(?:cpp|h)):(\d+)", l):
            arc, lin = os.path.basename(m[1]), int(m[2])
            reng[fun].add((arc, lin))
        elif m := re.match(r"^\s+[0-9a-f]+: (R_X86_64_\w+)\s+(\S+?)([+-]0x[0-9a-f]+)?$", l):
            pos = int(m[3], 16) if m[3] else 0
            a = cual(m[2], pos + (4 if m[1] != "R_X86_64_64" else 0))
            if a:
                refs.add((fun, a, arc, lin))
    return defs, refs, dict(reng)


class Grafo:
    def __init__(self):
        self.defs, self.sale, self.reng, self.virtuales = {}, collections.defaultdict(list), collections.defaultdict(set), set()
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            for d, refs, rg in ex.map(leer_objeto, sorted(OBJ.glob("*.o"))):
                for k, v in d.items():
                    if k not in self.defs or self.defs[k][2] and not v[2]:
                        self.defs[k] = v
                for de, a, f, l in refs:
                    if de and de.startswith("_ZTV"):
                        self.virtuales.add(a)
                    elif de and not a.startswith(("_ZTV", "_ZTI", "_ZTS")):
                        self.sale[de].append((a, f, l))
                for k, v in rg.items():
                    self.reng[k] |= v
        todos = list(self.defs)
        lindo = subprocess.run(["c++filt"], input="\n".join(k.split("|")[-1] for k in todos), capture_output=True, text=True).stdout.split("\n")
        self.corto = {k: (k.split("|")[0] + "::" if "|" in k and "::" not in n.split("(")[0] else "") + re.sub(r"\(.*", "", n)
                      for k, n in zip(todos, lindo)}
        clase, metodo = (lambda k: self.corto[k].split("::")[-2] if "::" in self.corto[k] else ""), self.metodo
        es_v = lambda k: k in self.defs and self.defs[k][1] and clase(k) not in CLASES_PANTALLA
        propia = lambda k: metodo(k) in VIRTUALES
        self.raices = ([k for k in self.defs if self.corto[k] == "Sys::process"]
                       + [k for k in self.virtuales if es_v(k) and not propia(k) and self.defs[k][0] not in PANTALLA])
        self.ordenes = [k for k in self.defs if self.corto[k].startswith("RemoteMsg::")]
        self.partida = [k for k in self.defs if self.corto[k] in PARTIDA and self.defs[k][1]]
        if faltan := PARTIDA - {self.corto[k] for k in self.partida}:
            sys.exit(f"ya no existe {', '.join(sorted(faltan))}: corregí PARTIDA en frontera.py")
        # un método virtual que no es de pantalla, en un archivo de pantalla. Constructores y destructores no cuentan
        self.mudar = sorted(f"{self.corto[k]} en {self.defs[k][0]}.cpp" for k in self.virtuales
                            if es_v(k) and self.defs[k][0] in PANTALLA and not self.defs[k][2] and not propia(k)
                            and clase(k) + "::" + clase(k) not in self.corto[k] and "~" not in self.corto[k])

    def metodo(self, k):
        return self.corto[k].split("::")[-1]

    def pantalla(self, k):
        return (self.defs[k][0] in PANTALLA and not (self.defs[k][2] and self.defs[k][1])      # las funciones en línea se siguen
                or self.corto[k] not in NO_SUELTAS and (bool(SUELTAS.match(self.metodo(k))) or bool(SUELTAS.match(self.corto[k]))))

    def seguir(self, raices, cortar=lambda k: False):
        """{función: quién la llamó} de todo lo que se alcanza, y los pasos cortados (archivo, línea, a, de)."""
        vistos, cortes, cola = dict.fromkeys(raices), set(), list(raices)
        while cola:
            de = cola.pop()
            for a, f, l in self.sale[de]:
                if a not in self.defs or self.defs[a][0] in DEL_SISTEMA:
                    continue
                if cortar(a):
                    cortes.add((f, l, a, de))
                elif a not in vistos:
                    vistos[a] = de
                    cola.append(a)
        return vistos, cortes

    def camino(self, vistos, k):
        res = []
        while k:
            res.append(self.corto[k])
            k = vistos[k]
        return " <- ".join(res)


def sin_comentarios(texto):
    """Conserva los renglones: los números de línea siguen valiendo."""
    return re.sub(r'"(?:\\.|[^"\\\n])*"|//[^\n]*|/\*.*?\*/', lambda m: m[0] if m[0][0] == '"' else "\n" * m[0].count("\n"), texto, flags=re.S).split("\n")


def enlazar(g, vistos):
    """Enlaza las reglas sin los archivos de pantalla, SDL ni OpenAL, con entrada en el paso, en las órdenes, en el arranque y en
    crear, cargar y guardar. Los objetos globales de cada archivo también se construyen."""
    objs = [str(o) for o in sorted(OBJ.glob("*.o")) if o.stem not in PANTALLA | DEL_SISTEMA]
    entradas = [k for k in g.raices + g.ordenes + g.partida if "|" not in k]
    r = subprocess.run(["g++", "-no-pie", "-nostartfiles", "-Wl,--gc-sections", "-Wl,--unresolved-symbols=report-all", "-Wl,--no-demangle", "-Wl,-e,_ZN3Sys7processEv",
                        *[f"-Wl,-u,{k}" for k in entradas], "-o", str(OBJ/"reglas"), *objs, *map(str, SRC.glob("enet/*.a")), *map(str, SRC.glob("imgfun/*/*.a")), "-lenet"], capture_output=True, text=True, env={**os.environ, "LC_ALL": "C"})
    if "undefined reference" not in r.stderr:
        sys.exit(f"no se pudo probar el enlace: {r.stderr[-800:]}")
    faltan = set(re.findall(r"undefined reference to `([^']+)'", r.stderr)) - {"__dso_handle"}
    # los métodos virtuales de dibujo los pide la tabla de cada clase, aunque ninguna regla los llame
    return sorted(g.corto.get(k, k) for k in faltan if not (k in g.defs and (g.defs[k][0] in DEL_SISTEMA or g.metodo(k) in VIRTUALES)))


def principal(lista=False, con_enlace=False):
    """(lo que está mal, resumen)"""
    compilar()
    g = Grafo()
    vistos, cortes = g.seguir(g.raices + g.ordenes + g.partida, g.pantalla)
    mal = [f"regla en un archivo de pantalla: {x}" for x in g.mudar]
    mal += sorted(f"{f}:{l} {g.corto[de]} usa {g.corto[a]}, de {g.defs[a][0]}.cpp" for f, l, a, de in cortes)

    texto, aceptadas = {}, collections.Counter()
    pat = re.compile(r"(?<![\w:~])(" + "|".join(VIRTUALES) + r")\s*\(")       # llamadas virtuales: no están en el grafo
    for k in sorted(vistos, key=g.corto.get):
        for f, l in sorted(g.reng[k]) if not g.defs[k][2] else ():
            if f != g.defs[k][0] + ".cpp":
                continue
            if f not in texto:
                texto[f] = sin_comentarios((SRC/f).read_text("latin-1"))
            t = texto[f][l-1]
            if m := pat.search(t):
                mal.append(f"{f}:{l} {g.corto[k]} llama a {m[1]}()")
            for m in ESTADO.finditer(t):
                que = "escribe" if re.match(ASIGNA, t[m.end():]) or re.search(r"(\+\+|--)\s*(\w+(\.|->))*$", t[:m.start()]) else "lee"
                motivo = next((p for fun, campo, p in ACEPTADO if re.fullmatch(fun, g.corto[k]) and re.fullmatch(campo, m[1])), None)
                if motivo:
                    aceptadas[(motivo, f"{g.corto[k]} {que} {m[1]}")] += 1
                else:
                    mal.append(f"{f}:{l} {g.corto[k]} {que} {m[1]}")

    del_paso, _ = g.seguir([k for k in g.raices if g.corto[k] == "Sys::process"] + [k for k in g.raices if k in g.virtuales])
    sondeo = next((k for k in del_paso if g.corto[k] == "Sys::yield"), None)
    if sondeo:
        mal.append(f"el paso llega a sondear eventos: {g.camino(del_paso, sondeo)}")

    resumen = [f"{len(vistos)} funciones alcanzadas por el paso, las órdenes, el arranque, y crear, cargar y guardar; {len(aceptadas)} usos aceptados del estado de la pantalla"]
    if lista:
        for motivo in dict.fromkeys(p for p, _ in aceptadas):
            resumen += [f"  {motivo}:", *(f"    {x}" for p, x in aceptadas if p == motivo)]
    if con_enlace:
        faltan = enlazar(g, vistos)
        mal += [f"al enlazar sin la pantalla falta {x}" for x in faltan]
        if not faltan:
            resumen.append("las reglas enlazan sin los archivos de pantalla ni de sonido, sin SDL y sin OpenAL")
    return mal, resumen


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lista", action="store_true", help="lo que las reglas usan de la pantalla y se acepta, con el motivo")
    ap.add_argument("--enlazar", action="store_true", help="enlazar las reglas sin los archivos de pantalla")
    ap.add_argument("--fuera-de-la-biblioteca", action="store_true", help="los archivos que no van en la biblioteca de Godot, y nada más")
    op = ap.parse_args()
    if op.fuera_de_la_biblioteca:
        return print(" ".join(f"{x}.cpp" for x in sorted((PANTALLA | DEL_SISTEMA) - DEL_FRENTE_3D)))
    mal, resumen = principal(op.lista, op.enlazar)
    print("\n".join(resumen))
    if mal:
        print(f"MAL: {len(mal)} veces una regla usa la pantalla. Lo que tenga que contar va en la cola de eventos (SimEvent.h) o en SimFront.h:")
        print("\n".join("  " + x for x in mal))
        return 1
    print("OK: ninguna regla usa la pantalla ni el sonido, y ningún camino del paso llega a Sys::yield()")


if __name__ == "__main__":
    sys.exit(main())
