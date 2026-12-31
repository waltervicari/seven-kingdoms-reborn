#!/usr/bin/env python3
"""Pasa a los catálogos las traducciones que dejan las tareas de código en docs/textos-nuevos/.

  python3 herramientas/sumar_textos.py [ARCHIVO.tsv ...] [--sin-plantilla]

1. Regenera juego/po/7kaa.pot sobre una copia (tools/genpot escribe dentro de data/), con los textos del juego y los del
   puente con Godot (frente3d/puente/sim).
2. Suma a es.po y de.po cada fila de los .tsv y pasa msgmerge a los ocho idiomas.
3. Lista lo que quedó difuso o sin traducir en español y alemán, y las filas que no
   corresponden a ningún mensaje de la plantilla (texto cambiado o nunca usado).

Fila: msgctxt <TAB> msgid <TAB> español <TAB> alemán <TAB> dónde se ve. Los saltos de línea se
escriben \\n. En los plurales, singular y plural van separados por " || " en las tres columnas.
CODIGO-otros.tsv lleva las traducciones de los demás idiomas, una por fila, para que ninguno pierda
textos cuando cambia el inglés: idioma <TAB> msgctxt <TAB> msgid <TAB> traducción (en ruso y polaco,
las tres formas del plural separadas por " || ").

Hasta que se suman, lo de los .tsv es lo que muestra el 3D, por encima del catálogo: si uno dice algo distinto que el otro, `./sk probar
idiomas` falla (ver diferencias()). O se igualan, o la última columna explica la corrección como lo pide la prueba.
"""
import argparse
import hashlib
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

RAIZ = pathlib.Path(__file__).resolve().parent.parent
PO = RAIZ / "juego" / "po"
PUENTE = "frente3d/puente/sim"          # de ahí salen los textos de la interfaz del 3D
CABECERA = ('msgid ""\nmsgstr ""\n"Content-Type: text/plain; charset=UTF-8\\n"\n'
            '"Content-Transfer-Encoding: 8bit\\n"\n"Plural-Forms: nplurals=2; plural=(n != 1);\\n"\n\n')


def correr(*cmd, **kw):
    r = subprocess.run([str(c) for c in cmd], text=True, capture_output=True, **kw)
    if r.returncode:
        sys.exit(f"ERROR en {' '.join(map(str, cmd))}:\n{r.stderr[-1500:]}")
    return r


def comillas(t):
    """El TSV trae el texto tal cual, con \\n escrito; sólo faltan las comillas sin escapar."""
    t = t.replace('\\"', '"').replace('"', '\\"')
    return f'"{t}"'


def leer(tsvs):
    """{idioma: [(archivo, renglón, contexto, original, traducción)]}"""
    filas = {"es": [], "de": []}
    for tsv in tsvs:
        otros = tsv.stem.endswith("-otros")
        for n, linea in enumerate(tsv.read_text(encoding="utf-8").splitlines(), 1):
            if not linea.strip() or linea.startswith(("#", "msgctxt\t", "idioma\t")):
                continue
            c = linea.split("\t")
            if len(c) < 4 or not c[2 if otros else 1]:
                sys.exit(f"ERROR: {tsv.name}:{n}: faltan columnas")
            if otros and not (PO / f"{c[0]}.po").exists():
                sys.exit(f"ERROR: {tsv.name}:{n}: no hay catálogo {c[0]!r}")
            if otros:
                filas.setdefault(c[0], []).append((tsv.name, n, *c[1:4]))
            else:
                filas["es"].append((tsv.name, n, *c[:3]))
                filas["de"].append((tsv.name, n, *c[:2], c[3]))
    return filas


def mini_po(filas, destino):
    vistos, partes, corregidos = {}, [CABECERA], {}
    for archivo, n, ctx, mid, t in filas:       # si hay dos, la última: una tarea posterior corrige a otra
        if not t.strip() or t.strip() == "—":
            continue
        mid = mid.replace('\\"', '"')
        if vistos.setdefault((ctx, mid), t) != t:
            corregidos.setdefault(archivo, []).append(str(n))
        vistos[ctx, mid] = t
    for archivo, cuales in corregidos.items():
        print(f"AVISO: {archivo} cambia lo que decía otro archivo; queda lo suyo (renglones {', '.join(cuales)})")
    for (ctx, mid), t in vistos.items():
        if ctx:
            partes.append(f"msgctxt {comillas(ctx)}\n")
        if " || " in mid:
            uno, varios = mid.split(" || ")
            partes.append(f"msgid {comillas(uno)}\nmsgid_plural {comillas(varios)}\n")
            partes += [f"msgstr[{i}] {comillas(x)}\n" for i, x in enumerate(t.split(" || "))]
        else:
            partes.append(f"msgid {comillas(mid)}\nmsgstr {comillas(t)}\n")
        partes.append("\n")
    destino.write_text("".join(partes), encoding="utf-8")
    return set(vistos)


def diferencias():
    """[(idioma, archivo, renglón, lo que dice, lo que dice el catálogo, explicación)] de los .tsv que esperan y dicen algo distinto que juego/po, sin que esté
    explicado. Cuenta la última fila de cada texto, que es la que vale. La explicación lleva la suma del texto que corrige: si después el catálogo cambia, ya no
    sirve. Así una fila vieja no tapa en el 3D, ni deshace al sumarla, una corrección hecha después en el catálogo."""
    sys.path.insert(0, str(RAIZ / "herramientas"))
    from leer_po import load
    limpio = lambda s: s.replace("\\n", "\n").replace('\\"', '"')
    tsvs = sorted((RAIZ / "docs/textos-nuevos").glob("*.tsv"))
    renglones = {f.name: f.read_text(encoding="utf-8").splitlines() for f in tsvs}
    mal = []
    for idioma, filas in leer(tsvs).items():
        valen = {(ctx, limpio(mid)): (archivo, n, limpio(texto)) for archivo, n, ctx, mid, texto in filas if texto.strip() not in ("", "—")}
        for e in load(str(PO / f"{idioma}.po")):
            clave = (e.get("msgctxt", ""), " || ".join([e["msgid"], *([e["msgid_plural"]] if "msgid_plural" in e else [])]))
            formas = [e[k] for k in sorted(e) if k.startswith("msgstr")]
            if clave not in valen or e["fuzzy"] or not all(formas):
                continue
            (archivo, n, dice), catalogo = valen[clave], " || ".join(formas)
            explicacion = f"corrige {idioma} {hashlib.sha1(catalogo.encode()).hexdigest()[:8]}: "
            if dice != catalogo and not re.search(re.escape(explicacion) + r"\S", renglones[archivo][n-1].split("\t", 4)[-1]):
                mal.append((idioma, archivo, n, dice, catalogo, explicacion))
    return mal


def regenerar_plantilla():
    with tempfile.TemporaryDirectory(dir=RAIZ / ".sk") as t:
        copia = pathlib.Path(t) / "juego"
        shutil.copytree(RAIZ / "juego", copia, ignore=shutil.ignore_patterns("*.o", "*.a", "SPRITE", "SOUND", "autom4te.cache"))
        # los textos de la interfaz del 3D: update-pot sólo mira lo que nombra POTFILES.in, que es de juego/src
        (copia.parent / PUENTE).mkdir(parents=True)
        with open(copia / "po" / "POTFILES.in", "a", encoding="utf-8") as lista:
            for f in sorted((RAIZ / PUENTE).glob("*.cpp")):
                codigo = f.read_text(encoding="utf-8")
                if "gettext.h" in codigo:
                    # xgettext no quiere acentos, y acá sólo los hay en los comentarios
                    (copia.parent / PUENTE / f.name).write_text(codigo.encode("ascii", "replace").decode(), encoding="ascii")
                    lista.write(f"../{PUENTE}/{f.name}\n")
        r = correr("tools/update-pot", cwd=copia)
        # update-pot sale con código 0 aunque falte un archivo de POTFILES.in, y deja la plantilla vacía
        cuantos = (copia / "po" / "7kaa.pot").read_text(encoding="utf-8", errors="replace").count("\nmsgid ")
        if cuantos < 1500 or "error" in r.stderr.lower():
            sys.exit(f"ERROR: la plantilla nueva tiene {cuantos} mensajes. update-pot dijo:\n{r.stderr[:1500]}")
        shutil.copy(copia / "po" / "7kaa.pot", PO / "7kaa.pot")


def completar_con_etiquetas():
    """Los otros cinco idiomas toman de pruebas/etiquetas.tsv lo que no tengan traducido: son las etiquetas cortas
    de botones y menús, ya medidas para que entren. Nunca pisa una traducción que ya esté.

    Una etiqueta con contexto lo lleva adelante: "Options|Volume|Silent" es msgctxt "Options|Volume", msgid "Silent"."""
    sys.path.insert(0, str(RAIZ / "herramientas"))
    from leer_po import load
    filas = [l.split("\t") for l in (RAIZ / "pruebas/etiquetas.tsv").read_text(encoding="utf-8").splitlines()
             if l and not l.startswith("#")]
    cab, filas = filas[0], filas[1:]
    for col, idioma in enumerate(cab):
        if idioma in ("en", "es", "de"):
            continue
        po = PO / f"{idioma}.po"
        faltan = {(e.get("msgctxt", ""), e["msgid"]) for e in load(str(po))
                  if "msgid_plural" not in e and (e["fuzzy"] or not e.get("msgstr"))}
        utiles = []
        for n, f in enumerate(filas, 1):
            ctx, _, mid = f[0].rpartition("|")
            clave = (ctx, mid) if (ctx, mid) in faltan else ("", f[0])
            if len(f) > col and f[col] and clave in faltan:
                utiles.append(("etiquetas.tsv", n, *clave, f[col]))
        if not utiles:
            continue
        with tempfile.TemporaryDirectory(dir=RAIZ / ".sk") as t:
            t = pathlib.Path(t)
            mini_po(utiles, t / "mini.po")
            (t / "cab.po").write_text(correr("msggrep", "--force-po", "-K", "-e", "^$", po).stdout, encoding="utf-8")
            correr("msgcat", "--use-first", "-o", t / "junto.po", t / "mini.po", po)
            correr("msgcat", "--use-first", "-o", po, t / "cab.po", t / "junto.po")
        correr("msgmerge", "--quiet", "--update", "--backup=none", po, PO / "7kaa.pot")
        print(f"{idioma}: {len(utiles)} etiquetas de pruebas/etiquetas.tsv")


def claves(archivo):
    sys.path.insert(0, str(RAIZ / "herramientas"))
    from leer_po import load
    return {(e.get("msgctxt", ""), e["msgid"]) for e in load(str(archivo))}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tsv", nargs="*", type=pathlib.Path)
    ap.add_argument("--sin-plantilla", action="store_true", help="no regenerar 7kaa.pot")
    a = ap.parse_args()
    filas = leer(a.tsv or sorted((RAIZ / "docs/textos-nuevos").glob("*.tsv")))
    (RAIZ / ".sk").mkdir(exist_ok=True)
    if not a.sin_plantilla:
        regenerar_plantilla()
    pot = PO / "7kaa.pot"
    with tempfile.TemporaryDirectory(dir=RAIZ / ".sk") as t:
        t = pathlib.Path(t)
        for idioma in filas:
            mini_po(filas[idioma], t / f"{idioma}.po")
            junto = t / f"{idioma}-junto.po"
            # lo nuevo va primero: gana sobre una traducción difusa del mismo mensaje
            correr("msgcat", "--use-first", "-o", junto, t / f"{idioma}.po", PO / f"{idioma}.po")
            # el encabezado bueno es el del catálogo, no el provisorio
            cab = correr("msggrep", "--force-po", "-K", "-e", "^$", PO / f"{idioma}.po").stdout
            (t / "cab.po").write_text(cab, encoding="utf-8")
            correr("msgcat", "--use-first", "-o", junto, t / "cab.po", junto)
            shutil.copy(junto, PO / f"{idioma}.po")
    for po in sorted(PO.glob("*.po")):
        correr("msgmerge", "--quiet", "--update", "--backup=none", po, pot)
    completar_con_etiquetas()
    existentes = claves(pot)
    for archivo, n, ctx, mid in sorted({f[:4] for lista in filas.values() for f in lista}):
        clave = (ctx, mid.split(" || ")[0].replace("\\n", "\n").replace('\\"', '"'))
        if clave not in existentes:
            print(f"AVISO: {archivo}:{n}: la plantilla no tiene {ctx + '|' if ctx else ''}{mid[:70]!r}")
    for idioma in filas:
        for que in ("--only-fuzzy", "--untranslated"):
            s = correr("msgattrib", que, "--no-obsolete", "--no-wrap", PO / f"{idioma}.po").stdout
            for l in s.splitlines():
                if idioma in ("es", "de") and l.startswith("msgid ") and l != 'msgid ""':
                    print(f"{idioma} {que[2:]}: {l[6:100]}")
        print(idioma, correr("msgfmt", "-c", "--statistics", "-o", "/dev/null", PO / f"{idioma}.po").stderr.strip().splitlines()[-1])


if __name__ == "__main__":
    main()
