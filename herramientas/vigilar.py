#!/usr/bin/env python3
"""
Vigilar las reglas de hoy (tarea R-09): qué números al azar pide la partida y quién los pide, y qué cuentas hace que C++ deja sin definir.

  ./sk probar traza                      cada llamada al azar de una partida, dos veces: la lista tiene que ser la misma
  ./sk probar traza --completo           lo mismo con las 9 partidas de referencia, enteras
  ./sk probar traza --contra CARPETA     contra otra copia del repo, ya compilada: cuál es la primera llamada que cambió. Es lo que hay
                                         que correr cuando «./sk probar simulacion» dice que la partida cambió
  ./sk probar sin-definir [--completo]   las partidas con el detector de gcc (UBSan). Lo que ya se conoce está explicado en
                                         pruebas/vigilar/conocidos.tsv; falla si aparece algo nuevo
  python3 herramientas/vigilar.py comparar A B      dos listas ya hechas (carpetas de .sk/simulacion-traza)
  python3 herramientas/vigilar.py ver LISTA CUADRO  qué se pidió en un cuadro
  python3 herramientas/vigilar.py seguidas          las sentencias que piden más de un número: ahí importa el orden

Cada lista son dos archivos: llamadas.bin (la escribe pruebas/vigilar/anotar.cpp, 20 bytes por llamada) y sitios.tsv, con la función, el archivo
y el renglón de cada una. Se comparan los números y las funciones, no los renglones: mover código de lugar no cuenta como un cambio.
"""
import json
import os
import re
import shutil
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
VIGILAR = RAIZ / "pruebas" / "vigilar"
CONOCIDOS = VIGILAR / "conocidos.tsv"
UNA = struct.Struct("<IIIiI")           # cuadro, quién, semilla, máximo, tipo: struct Llamada de anotar.cpp
TIPOS = ("misc.random", "misc.rand", "misc.set_random_seed", "misc2.random", "misc2.rand", "misc2.set_random_seed", "el azar del clima")
RANDOM, RAND, SEMILLA, RANDOM2, RAND2, SEMILLA2, CLIMA = range(7)
A_LA_VEZ = 4

# De todos los días: (partida, cuadros)
CORTAS = (("3-reinos-1234", 20000), ("7-reinos-muy-dificil-42", 12000), ("persona-dificil-1234", 6000))


# ------------------------------------------------------------------ el azar

def sitios(programa, llamadas, src):
    """{quién: (función, archivo:renglón, lo que dice el renglón)} de las direcciones que aparecen en la lista."""
    quienes = sorted({q for q, in struct.iter_unpack("<4xI12x", llamadas)} - {0})
    r = subprocess.run(["addr2line", "-a", "-f", "-C", "-i", "-e", str(programa)], text=True, capture_output=True,
                       input="".join(f"{q - 1:#x}\n" for q in quienes))      # -1: adónde vuelve es la instrucción de después
    fuentes, res = {}, {0: ("el clima", "OWEATHER.cpp", "")}
    for q, bloque in zip(quienes, re.split(r"^0x[0-9a-f]+\n", r.stdout, flags=re.M)[1:], strict=True):
        funcion, donde = bloque.splitlines()[:2]
        archivo, _, n = donde.split(" ")[0].rpartition(":")
        f = src / Path(archivo).name
        if f not in fuentes:
            fuentes[f] = f.read_text(encoding="latin-1").splitlines() if f.exists() else []
        texto = fuentes[f][int(n) - 1] if n.isdigit() and 0 < int(n) <= len(fuentes[f]) else ""
        res[q] = funcion, f"{f.name}:{n}", " ".join(texto.split())
    return res


def leer(carpeta):
    tabla = {}
    for l in (carpeta / "sitios.tsv").read_text().splitlines():
        q, *resto = l.split("\t")
        tabla[int(q, 16)] = tuple(resto)
    return (carpeta / "llamadas.bin").read_bytes(), tabla


def salio(semilla, maximo):
    """Lo que devuelve Misc::random: la misma cuenta que OMISC.cpp."""
    semilla = (0x015a4e35 * semilla + 1) & 0xffffffff
    return maximo * ((semilla >> 16) & 0x7fff) // 0x8000


def contar(llamada, tabla):
    cuadro, q, semilla, maximo, tipo = llamada
    funcion, donde, texto = tabla[q]
    if tipo == CLIMA:
        return f"cuadro {cuadro}: el clima pasó a la semilla {maximo & 0xffffffff}"
    pide = f"{TIPOS[tipo]}({maximo})" + (f" = {salio(semilla, maximo)}" if tipo not in (SEMILLA, SEMILLA2) else "")
    return f"cuadro {cuadro}: {pide}, lo pide {funcion} ({donde})" + (f"  «{texto}»" if texto else "")


def comparar(a, b, nombres=("la primera", "la segunda")):
    """(qué cambió o "", cuántas llamadas hay, renglones que dicen otra cosa). La primera llamada que difiere, y las de antes.
    Que un número lo pida la misma función desde un renglón que dice otra cosa no es una diferencia: se cuenta aparte."""
    (la, ta), (lb, tb) = leer(a), leer(b)
    total = len(la) // UNA.size
    if la == lb and ta == tb:
        return "", total, []
    if ta == tb:                        # el mismo programa: se saltea de a pedazos lo que es igual
        paso = UNA.size * 65536
        desde = next((i for i in range(0, max(len(la), len(lb)), paso) if la[i:i + paso] != lb[i:i + paso]), 0)
    else:
        desde = 0
    editados, n = {}, desde // UNA.size
    va, vb = memoryview(la)[desde:len(la) // UNA.size * UNA.size], memoryview(lb)[desde:len(lb) // UNA.size * UNA.size]
    x = y = None
    for x, y in zip(UNA.iter_unpack(va), UNA.iter_unpack(vb)):
        fa, fb = ta[x[1]], tb[y[1]]
        if x[0] != y[0] or x[2:] != y[2:] or fa[0] != fb[0]:
            break
        if fa[2] != fb[2]:
            editados[f"{fa[0]}: {fa[1]} «{fa[2]}», ahora {fb[1]} «{fb[2]}»"] = 1
        n += 1
    else:
        otro = len(lb) // UNA.size
        if total == otro:
            return "", total, list(editados)
        larga, tabla, quien = (la, ta, 0) if total > otro else (lb, tb, 1)
        sigue = UNA.unpack_from(larga, n * UNA.size)
        return f"iguales hasta la llamada {n}, donde termina {nombres[1 - quien]}; {nombres[quien]} sigue con {contar(sigue, tabla)}", total, list(editados)
    dice = [f"la primera llamada que difiere es la {n + 1}, en el cuadro {min(x[0], y[0])}"]
    dice += [f"    antes, igual en las dos: {contar(UNA.unpack_from(la, i * UNA.size), ta)}" for i in range(max(0, n - 2), n)]
    dice += [f"    en {nombres[0]}: {contar(x, ta)}", f"    en {nombres[1]}: {contar(y, tb)}"]
    if x[2] != y[2] and x[4] != CLIMA and y[4] != CLIMA:
        dice.append("    la semilla ya venía distinta: entre estas dos llamadas alguien la cambió por fuera de Misc")
    return "\n".join(dice), total, list(editados)


def armar(sk, juego):
    """El juego que anota: los .o ya compilados y anotar.cpp. Cuesta sólo enlazar."""
    if juego != sk.JUEGO:               # puede haber quedado el de otra copia
        (sk.SALIDA / "7kaa-traza-contra").unlink(missing_ok=True)
    return sk.enlazar_sonda(VIGILAR / "anotar.cpp", sk.SALIDA / ("7kaa-traza" if juego == sk.JUEGO else "7kaa-traza-contra"), juego=juego)


def compilada_con_otro_codigo(sk, juego):
    """Por qué lo compilado en la carpeta juego/ de otra copia no es de su código de ahora, o "". Es lo que hace sk.juego_viejo con la propia."""
    try:
        d = json.loads((juego / "src/7kaa.fuentes.json").read_text())
        if d["binario"] != sk.suma(juego / "src/7kaa"):
            return "no se sabe con qué código se compiló: el juego que hay no es el que dejó «./sk compilar»"
        antes = d["fuentes"]
    except (OSError, ValueError, KeyError):
        return "no está compilada con «./sk compilar»"
    rutas = [f for d in ("src", "include") for f in (juego / d).rglob("*") if f.suffix in (".cpp", ".c", ".h", ".hpp") and f.name != "config.h"]
    ahora = {str(f.relative_to(juego)): sk.suma(f) for f in [*rutas, juego / "configure.ac", *juego.rglob("Makefile.am")]}
    otras = sorted(f for f in antes.keys() | ahora.keys() if antes.get(f) != ahora.get(f))
    return f"cambiaron después de compilar: {', '.join(otras[:4])}{f' y {len(otras) - 4} más' if len(otras) > 4 else ''}" if otras else ""


def anotar(sk, programa, juego, nombre, cuadros, donde, **entorno):
    """Juega una partida de referencia anotando. Devuelve (si llegó al final, qué salió mal o ""): también si anotar cambió la partida."""
    donde.mkdir(parents=True)
    args, entera = sk.PARTIDAS_DE_REFERENCIA[nombre]
    cuadros = min(cuadros or entera, entera)
    salida, partes = sk.correr_sin_ventana(donde, [*args, "-testframes", str(cuadros)], limite=120, binario=programa,
                                           TRAZA=str(donde / "llamadas.bin"), **entorno)
    lista = donde / "llamadas.bin"
    lista.touch()
    os.truncate(lista, lista.stat().st_size // UNA.size * UNA.size)     # si la partida se cayó, la última puede estar cortada
    llamadas = lista.read_bytes()
    tabla = sitios(programa, llamadas, juego / "src")
    (donde / "sitios.tsv").write_text("".join(f"{q:x}\t" + "\t".join(s) + "\n" for q, s in tabla.items()))
    if salida != 0 or not llamadas:
        hasta = f"la última llamada que anotó es del cuadro {UNA.unpack_from(llamadas, len(llamadas) - UNA.size)[0]}" if llamadas else "no anotó ninguna llamada"
        como = f"se cerró con la señal {-salida}" if isinstance(salida, int) and salida < 0 else f"terminó con {salida}" if isinstance(salida, int) else salida
        return False, f"{nombre}: la partida {como}; {hasta}"
    if juego != sk.JUEGO or entorno:
        return True, ""
    cambio = como_la_referencia(sk, nombre, cuadros, partes)
    return True, f"{nombre}: {cambio}" if cambio else ""


def como_la_referencia(sk, nombre, cuadros, partes):
    esperado = sk.referencia_ampliada(nombre)
    if cuadros < sk.PARTIDAS_DE_REFERENCIA[nombre][1]:
        esperado = esperado[:len(partes)] if len(partes) >= cuadros // 10 else esperado[:cuadros // 10 + 1]
    return sk.explicar_cambio(esperado, partes)


def elegidas(sk, completo):
    return [(n, c) for n, (_, c) in sk.PARTIDAS_DE_REFERENCIA.items()] if completo else list(CORTAS)


def prueba_traza(sk, completo=False, contra=None):
    base = sk.SALIDA / "simulacion-traza"
    shutil.rmtree(base, ignore_errors=True)
    programa, error = armar(sk, sk.JUEGO)
    if not programa:
        return False, ["no se pudo armar el juego que anota:", error]
    partidas, otro, juego = elegidas(sk, completo), programa, sk.JUEGO
    nombres = ("la primera corrida", "la segunda")
    if contra:
        viejo = compilada_con_otro_codigo(sk, contra)
        if viejo:
            return False, [f"{contra.parent}: {viejo}. Corré ahí: ./sk compilar"]
        otro, error = armar(sk, contra)
        if not otro:
            return False, [f"no se pudo armar con {contra}:", error]
        juego, nombres = contra, (str(contra.parent), "esta copia")

    def una(p):
        """Las dos corridas de una partida, comparadas: (está bien, qué decir). Si son iguales y se corre todo, las listas se borran: son de cientos de MB."""
        nombre, cuadros = p
        with ThreadPoolExecutor(2) as dos:
            corridas = [dos.submit(anotar, sk, *quien, nombre, cuadros, base / f"{nombre}-{vez}") for vez, quien in ((1, (otro, juego)), (2, (programa, sk.JUEGO)))]
        mal = [(llego, m) for llego, m in (c.result() for c in corridas)]
        cerradas = [f"en {quien}, {m}" for quien, (llego, m) in zip(nombres, mal) if not llego]
        if cerradas:
            dice = comparar(base / f"{nombre}-1", base / f"{nombre}-2", nombres)[0]
            return False, "\n    ".join([*cerradas, dice or "hasta ahí, las mismas llamadas"]), []
        if not contra and any(m for _, m in mal):
            return False, "\n    ".join(m for _, m in mal if m), []
        dice, total, editados = comparar(base / f"{nombre}-1", base / f"{nombre}-2", nombres)
        if completo and not dice:
            shutil.rmtree(base / f"{nombre}-1")
            shutil.rmtree(base / f"{nombre}-2")
        return not dice, f"{nombre}, {cuadros} cuadros: " + (dice or f"{total} llamadas, las mismas"), editados

    with ThreadPoolExecutor(A_LA_VEZ // 2) as hilos:
        res = list(hilos.map(una, partidas))
    ok, detalle = all(bien for bien, _, _ in res), [d for _, d, _ in res]
    detalle += [f"el mismo número, desde un renglón editado. {e}" for e in dict.fromkeys(e for _, _, suyos in res for e in suyos)]
    if contra or not ok:
        return ok, detalle
    # y que la comparación encuentre una llamada cambiada: se pide mal una del medio
    if completo:                        # con las cortas ya se prueba, y las listas se borraron
        return True, detalle
    nombre, cuadros = partidas[0]
    llamadas, tabla = leer(base / f"{nombre}-1")
    n = next(i for i in range(len(llamadas) // UNA.size // 2, len(llamadas) // UNA.size) if UNA.unpack_from(llamadas, i * UNA.size)[4] == RANDOM)
    cual = UNA.unpack_from(llamadas, n * UNA.size)
    mal = anotar(sk, programa, sk.JUEGO, nombre, cuadros, base / "cambiada", CAMBIAR=str(n))[1]
    dice = mal or comparar(base / f"{nombre}-1", base / "cambiada")[0]
    if f"la {n + 1}, en el cuadro {cual[0]}\n" not in dice or dice.count(tabla[cual[1]][1]) < 2:
        return False, [*detalle, f"se cambió a propósito la llamada {n + 1} ({contar(cual, tabla)}) y la comparación dice: {dice or 'nada'}"]
    return True, [*detalle, f"al pedir mal a propósito la llamada {n + 1}, la comparación la encuentra: {tabla[cual[1]][0]} ({tabla[cual[1]][1]})"]


def ver(carpeta, cuadro):
    llamadas, tabla = leer(carpeta)
    for i, l in enumerate(UNA.iter_unpack(llamadas)):
        if l[0] == cuadro:
            print(f"{i + 1}. {contar(l, tabla)}")


def seguidas():
    """Las sentencias de juego/src que piden dos números o más, ellas o las funciones que llaman, para mirar en qué orden. Es una búsqueda por texto,
    de un solo nivel: no ve una función que llama a otra que pide."""
    textos = {f: re.sub(r"//[^\n]*|/\*.*?\*/", lambda m: re.sub(r"[^\n]", " ", m[0]), f.read_text(encoding="latin-1"), flags=re.S)
              for f in sorted((RAIZ / "juego/src").glob("*.cpp"))}
    piden = {"misc.random", "misc.rand"}
    for texto in textos.values():
        for m in re.finditer(r"^[\w][^\n;]*?(\w+)\([^;{}]*\)[^;{}()]*\{(.*?)^\}", texto, flags=re.S | re.M):
            if re.search(r"\bmisc\.rand(om)?\s*\(", m[2]):
                piden.add(m[1])
    pide = re.compile(r"(?<![\w])(?:" + "|".join(map(re.escape, sorted(piden))) + r")\s*\(")
    for f, texto in textos.items():
        for m in re.finditer(r"[^;{}]+", texto):
            if len(pide.findall(m[0])) > 1:
                n = texto.count("\n", 0, m.start() + len(m[0]) - len(m[0].lstrip())) + 1
                print(f"{f.name}:{n}: {' '.join(m[0].split())}")


# ------------------------------------------------------------------ las cuentas sin definir

AVISO = re.compile(r"^(\S+?):(\d+):(\d+): runtime error: (.*)$", re.M)


CLASES = {"misaligned": "dirección no alineada", "insufficient space": "fuera de la lista", "does not point to an object": "objeto de otra clase",
          "division by zero": "división por cero", "signed integer overflow": "entero que se pasa", "left shift": "correr bits de un negativo o de más",
          "outside the range": "decimal que no entra en el entero", "null pointer": "puntero nulo"}


def clase(mensaje):
    """La de CLASES; si no es ninguna, el aviso sin los números de esta corrida."""
    return next((c for dice, c in CLASES.items() if dice in mensaje), re.sub(r"0x[0-9a-f]+|-?\b\d[\d.]*\b", "N", mensaje))


# Lo que tiene que avisar pruebas/vigilar/testigo.cpp al arrancar, en cada partida
TESTIGO = {"entero que se pasa", "correr bits de un negativo o de más", "división por cero", "decimal que no entra en el entero", "dirección no alineada"}


def avisos(texto):
    """{(archivo, lo que dice el renglón, clase): (renglón, mensaje)}"""
    res = {}
    for archivo, n, _, mensaje in AVISO.findall(texto):
        f = RAIZ / archivo
        renglones = f.read_text(encoding="latin-1").splitlines() if f.exists() else []
        dice = " ".join(renglones[int(n) - 1].split()) if int(n) <= len(renglones) else ""
        res.setdefault((f.name, dice, clase(mensaje)), (n, mensaje))
    return res


def conocidos():
    """{(archivo, renglón, clase): por qué}. En el archivo y en el renglón, * es cualquiera."""
    return {tuple(l.split("\t")[:3]): l.split("\t")[3] for l in CONOCIDOS.read_text().splitlines() if l and not l.startswith("#")}


def explicado(aviso, ya):
    """El renglón de conocidos.tsv que lo explica, o None."""
    archivo, dice, que = aviso
    return next((k for k in ((archivo, dice, que), (archivo, "*", que), ("*", "*", que)) if k in ya), None)


def falta_el_detector(sk):
    """Por qué no se puede usar el detector en esta PC, o ""."""
    prueba = sk.SALIDA / "7kaa-prueba-detector"
    r = subprocess.run(["g++", "-fsanitize=undefined", "-x", "c++", "-", "-o", str(prueba)], input="int main() { return 0; }", text=True, capture_output=True)
    return "" if r.returncode == 0 else (r.stderr.strip().splitlines() or ["g++ no anda"])[-1]


def prueba_sin_definir(sk, completo=False):
    falta = falta_el_detector(sk)
    if falta:
        return False, [f"NO SE PROBÓ: a gcc le falta la biblioteca del detector (libubsan) en esta PC: {falta}"]
    r = subprocess.run(["nice", "make", "-f", str(VIGILAR / "detector.mk"), f"-j{A_LA_VEZ}"], cwd=RAIZ, text=True, capture_output=True)
    if r.returncode:
        return False, ["no compila con el detector:", (r.stdout + r.stderr)[-1500:]]
    base = sk.SALIDA / "simulacion-detector"
    shutil.rmtree(base, ignore_errors=True)
    partidas = elegidas(sk, completo)

    def una(p):
        nombre, cuadros = p
        d = base / nombre
        d.mkdir(parents=True)
        salida, partes = sk.correr_sin_ventana(d, [*sk.PARTIDAS_DE_REFERENCIA[nombre][0], "-testframes", str(cuadros)], limite=300,
                                               binario=sk.SALIDA / "7kaa-detector" / "7kaa", UBSAN_OPTIONS=f"log_path='{d / 'avisos'}'")
        mal = f"terminó con {salida}" if salida else como_la_referencia(sk, nombre, cuadros, partes)
        todos = avisos("\n".join(f.read_text(errors="replace") for f in d.glob("avisos*")))
        suyos = {a: donde for a, donde in todos.items() if a[0] != "testigo.cpp"}
        faltan = TESTIGO - {que for archivo, _, que in todos if archivo == "testigo.cpp"}
        if faltan:
            mal = "\n    ".join(filter(None, [f"EL DETECTOR NO ESTÁ MIRANDO: no avisó de las cuentas mal hechas a propósito ({', '.join(sorted(faltan))}). "
                                               "Borrá .sk/7kaa-detector y probá de nuevo", mal]))
        return mal, suyos

    with ThreadPoolExecutor(A_LA_VEZ) as hilos:
        res = list(hilos.map(una, partidas))
    ya, vistos, detalle = conocidos(), {}, []
    for (nombre, cuadros), (mal, suyos) in zip(partidas, res):
        if mal:
            detalle.append(f"{nombre}: {mal}")
        for clave, donde in suyos.items():
            vistos.setdefault(clave, (*donde, nombre))
    for aviso, (n, mensaje, nombre) in sorted(vistos.items()):
        if not explicado(aviso, ya):
            detalle.append(f"AVISO NUEVO ({aviso[2]}) en {nombre}: {aviso[0]}:{n}: {mensaje}  «{aviso[1]}»")
    if detalle:
        return False, [*detalle, "un aviso nuevo se arregla, o se explica en pruebas/vigilar/conocidos.tsv"]
    usados = {explicado(a, ya) for a in vistos}
    detalle = [f"{len(partidas)} partidas, {sum(c for _, c in partidas)} cuadros: iguales a la referencia, y los {len(vistos)} avisos que salieron están explicados"]
    if completo and ya.keys() - usados:
        detalle += [f"ya no aparece, se puede sacar de conocidos.tsv: {a}: «{d}» ({q})" for a, d, q in sorted(ya.keys() - usados)]
    return True, detalle


if __name__ == "__main__":
    que, *resto = sys.argv[1:] or ["-h"]
    if que == "comparar" and len(resto) == 2:
        dice, total, editados = comparar(*map(Path, resto), nombres=resto)
        print("\n".join([dice or f"iguales: {total} llamadas", *(f"desde un renglón editado: {e}" for e in editados)]))
        sys.exit(1 if dice else 0)
    elif que == "ver" and len(resto) == 2:
        ver(Path(resto[0]), int(resto[1]))
    elif que == "seguidas":
        seguidas()
    else:
        print(__doc__)
