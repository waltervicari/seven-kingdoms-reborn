"""Textos que no entran: junta lo que el juego contesta en cada pantalla (juego/include/TextCheck.h) y lo informa.

Lo usa ./sk recorrer --cortes. Qué puede pasar con un texto:
  cortado    no se dibujó entero: chocó con su límite o con el borde de la pantalla
  partido    una palabra quedó cortada entre dos renglones
  renglones  un párrafo tenía más renglones que los que entraban, y no hay una barra que los alcance
  largo      la frase no entró en la memoria reservada (MAX_STR_LEN) y le falta el final
  encimado   pisa a otro texto
  pegado     está a menos de 2 píxeles de otro texto del mismo renglón
  tapado     algo dibujado después (un número, un botón) lo tapa en parte, o quedó un resto sin borrar
  borde      cruza el borde de un panel
  detras     se ve a través de un panel transparente que se dibujó encima
  casilla    pisa una casilla o el cuadrito de color de un reino, o está a menos de 2 píxeles
"""
import json
import subprocess
import time
from collections import defaultdict
from fnmatch import fnmatch

# Funciones que escriben por encargo de otra: lo que interesa es quién las llamó.
ENVOLTORIOS = ("Font::", "LabelText::", "TextCheck::", "VgaUtil::", "Vga::", "Button::", "ButtonGroup::", "ButtonCustom::")

# Ventanas que se abren encima de lo que había: tapan los textos de abajo a propósito. Ahí sólo se mira lo que escribe la ventana.
VENTANAS = {"*partida-menu": "InGameMenu::", "*partida-guardar": "GameFileArray::", "*partida-cargar": "GameFileArray::",
            "*partida-opciones*": "OptionMenu::", "*pregunta-*": "Box::", "*ayuda-*": "Help::"}

# Cruzan un panel o no entran enteros a propósito.
A_PROPOSITO = {
    ("borde", "Help::draw_help"): "la ayuda se dibuja encima de los paneles",
}


def resolver(sk, direcciones):
    """{dirección: (función, archivo:línea)}"""
    direcciones = sorted(direcciones)
    if not direcciones:
        return {}
    r = subprocess.run(["addr2line", "-f", "-C", "-e", str(sk.BINARIO)], input="\n".join(direcciones), text=True,
                       capture_output=True).stdout.splitlines()
    return {d: (r[2 * k].split("(")[0], r[2 * k + 1].split("/")[-1].split(" ")[0]) for k, d in enumerate(direcciones)}


def leer(sk, textos):
    """[{idioma, pantalla, que, texto, rect, ..., de, de2}] y {idioma: {pantalla: cuántos textos se miraron}}"""
    filas = [dict(f, idioma=i, pantalla=n) for i, pantallas in textos.items() for n, fs in pantallas.items() for f in fs]
    nombres = resolver(sk, {d for f in filas for p in ("pila", "pila2") for d in f.get(p, ())})
    cuantos = defaultdict(dict)
    problemas = []
    for f in filas:
        if f["que"] == "fin":
            cuantos[f["idioma"]][f["pantalla"]] = f["textos"]
            continue
        pilas = [[nombres[d] for d in f.pop(p)] for p in ("pila", "pila2") if p in f]
        ventana = next((v for p, v in VENTANAS.items() if fnmatch(f["pantalla"], p)), "")
        if not all(any(funcion.startswith(ventana) for funcion, _ in pila) for pila in pilas):
            continue
        for k, pila in zip(("de", "de2"), pilas):
            while len(pila) > 1 and (pila[0][0].startswith(ENVOLTORIOS) or pila[0][0] == "??"):
                pila = pila[1:]
            f[k] = [f"{funcion} {donde}" for funcion, donde in pila[:2]]
        if not all(any(map(str.isalnum, f.get(t, "x"))) for t in ("texto", "texto2")):
            continue                    # el punto de «2. » se escribe aparte del número: no es otro texto
        if (f["que"], f["de"][0].split(" ")[0]) not in A_PROPOSITO:
            problemas.append(f)
    return problemas, cuantos


def ayudas(sk, idioma):
    """Lo que el juego dice de todas sus ayudas (HELP.RES y los nombres que muestra como ayuda), sin visitarlas: -testhelps."""
    nombre = f"ayudas-{idioma}"
    aviso = sk.ruta_sesion(nombre) / "textos.jsonl"
    s = sk.abrir(nombre, ["-testtexts", str(aviso), "-testhelps"], idioma)
    fin, filas = time.time() + 60, []
    while time.time() < fin:
        vivo = sk.vivo(s["pid"], "7kaa")
        lineas = aviso.read_text(errors="replace").splitlines() if aviso.exists() else []
        if lineas and '"fin"' in lineas[-1] and lineas[-1].endswith("}"):
            filas = [json.loads(l) for l in lineas]
            break
        if not vivo:
            break
        time.sleep(0.1)
    sk.cerrar(s)
    return filas


def describir(f):
    def corto(t):
        t = t.replace("\n", " ")
        return f"«{t if len(t) < 60 else t[:57] + '...'}»"

    r = f"{f['que']:<9} {corto(f['texto'])} {f['letra']} {f['rect']}"
    if f["pide"]:
        r += f", pide {f['pide']} y hay {f['hay']}"
    if "texto2" in f:
        r += f" con {corto(f['texto2'])} {f['rect2']}"
    elif "rect2" in f:
        r += f" {'de la casilla' if f['que'] == 'casilla' else 'del panel'} {f['rect2']}"
    r += f"   [{' < '.join(f['de'])}]"
    if f.get("de2") and f["de2"][0] != f["de"][0]:
        r += f" [{f['de2'][0]}]"
    return r


def informar(sk, textos, destino):
    """Imprime y guarda la lista, cada problema una sola vez por idioma. True si hay algo mal."""
    problemas, cuantos = leer(sk, textos)
    for i in textos:
        grupos = defaultdict(list)
        for f in problemas:
            if f["idioma"] == i:
                grupos[f["que"], f["texto"], f["letra"], f["de"][0]].append(f)
        print(f"{i}: {sum(cuantos[i].values())} textos mirados en {len(cuantos[i])} pantallas, {len(grupos)} con problemas")
        for fs in grupos.values():
            pantallas = list(dict.fromkeys(f["pantalla"] for f in fs))
            print(f"  {pantallas[0]}{f' y {len(pantallas) - 1} más' if pantallas[1:] else ''}: {describir(fs[0])}")
    (destino / "cortes.json").write_text(json.dumps(problemas, ensure_ascii=False, indent=1))
    print(f"La lista completa: {sk.relativo(destino / 'cortes.json')}")
    ciegos = [i for i in textos if not any(cuantos[i].values())]
    ciegos += [f"{i} (las ayudas)" for i in textos if not cuantos[i].get("todas-las-ayudas", 1) or textos[i].get("todas-las-ayudas") == []]
    if ciegos:
        print("  EL AVISO NO VIO NINGÚN TEXTO EN:", *ciegos)
    return bool(problemas or ciegos)
