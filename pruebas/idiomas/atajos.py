#!/usr/bin/env python3
"""Lista con qué letra se responde cada cuadro de pregunta en cada idioma. Lo llama `./sk probar atajos`.

  atajos.py CARPETA_JUEGO CARPETA_DE_CATALOGOS

En los cuadros de Box::ask la primera letra de cada botón responde. Si un idioma tiene la misma en los dos,
el juego no usa ninguna: es un error en los idiomas terminados y un aviso en los demás.
Los botones se leen de las llamadas a box.ask() que hay en el código.
"""
import gettext
import pathlib
import re
import sys
from collections import Counter

JUEGO, CATALOGOS = (pathlib.Path(p).resolve() for p in sys.argv[1:3])
TERMINADOS = ("es", "de")
POR_DEFECTO = ("Ok", "Cancel")      # lo que pone Box::ask_button si no le dan texto
FICHA = re.compile(r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*.*?\*/|.', re.S)


def argumentos(codigo, desde):
    """Los argumentos de una llamada, desde el carácter que sigue al paréntesis."""
    partes, nivel = [""], 0
    for ficha in FICHA.finditer(codigo, desde):
        t = ficha[0]
        if t.startswith(("//", "/*")):
            continue
        if t == ")" and nivel == 0:
            return [p.strip() for p in partes]
        nivel += {"(": 1, ")": -1}.get(t, 0)
        if t == "," and nivel == 0:
            partes.append("")
        else:
            partes[-1] += t
    return []


def botones():
    """{(botón 1, botón 2): [dónde]} de todas las preguntas, en inglés."""
    pares = {}
    for fuente in sorted((JUEGO / "src").glob("*.cpp")):
        codigo = fuente.read_text(encoding="latin-1")
        for m in re.finditer(r"^[^\n/]*\bbox\.ask(?:_button)?\s*\(", codigo, re.M):
            args = argumentos(codigo, m.end())[1:]
            par = []
            for i, defecto in enumerate(POR_DEFECTO):
                texto = re.fullmatch(r'(?:\(char\s*\*\)\s*)?_\(\s*"(.*)"\s*\)', args[i]) if i < len(args) else None
                if i < len(args) and not texto and args[i] not in ("NULL", "0"):
                    sys.exit(f"{fuente.name}: no entiendo el botón {args[i]!r}, hay que enseñárselo a esta prueba")
                par.append(texto[1] if texto else defecto)
            linea = codigo.count("\n", 0, m.start()) + 1
            pares.setdefault(tuple(par), []).append(f"{fuente.name}:{linea}")
    return pares


def main():
    pares = botones()
    if not pares:
        sys.exit("no encontré ninguna pregunta en el código: cambió Box::ask y hay que corregir esta prueba")
    for par, donde in pares.items():
        print(f"{' / '.join(par)}: {', '.join(donde)}")
    mal = 0
    for idioma in ["en", *sorted(m.parent.parent.name for m in CATALOGOS.glob("*/LC_MESSAGES/7kaa.mo"))]:
        t = gettext.translation("7kaa", CATALOGOS, [idioma], fallback=idioma == "en")
        renglon = []
        for par in pares:
            textos = [t.gettext(x) for x in par]
            letras = [x[:1].lower() for x in textos]
            nota = ""
            if letras[0] == letras[1] or not all(x.isalnum() for x in letras):
                nota = " NO SIRVE: tienen que empezar con dos letras distintas"
                mal += idioma in TERMINADOS
            renglon.append(f"{textos[0]} [{letras[0].upper()}] / {textos[1]} [{letras[1].upper()}]{nota}")
        print(f"{idioma}: {'  ·  '.join(renglon)}")
    sys.exit(1 if mal else 0)


main()
