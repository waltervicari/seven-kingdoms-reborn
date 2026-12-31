#!/usr/bin/env python3
"""Lo que las reglas nombran del 2D (ventanas, mouse, letras) y en la biblioteca no está. GPL-3.0-or-later. Parte de 7k-moderno.

  ausentes.py x86_64-w64-mingw32- SALIDA.s ARCHIVO.o...

En Linux no molesta: "--gc-sections" saca las funciones a las que no se llega, y con ellas esos nombres; si alguna hiciera falta de verdad, no enlazaría. El enlazador
de Windows las deja todas, por las tablas de excepciones. Acá se define cada nombre con una instrucción que corta: si se llegara a usar, se nota en el momento.
La lista queda al lado, en SALIDA.txt."""
import pathlib
import subprocess
import sys

TIPO, SALIDA, OBJETOS = sys.argv[1], pathlib.Path(sys.argv[2]), sys.argv[3:]


def nombres(archivos, *opciones):
    r = subprocess.run([TIPO + "nm", "-g", *opciones, *archivos], capture_output=True, text=True)
    return {l.split()[-1] for l in r.stdout.splitlines() if l.strip() and not l.endswith(":")}


def biblioteca(nombre):
    r = subprocess.run([TIPO + "g++-posix", f"-print-file-name=lib{nombre}.a"], capture_output=True, text=True).stdout.strip()
    return [r] if "/" in r else []


hay = nombres(OBJETOS, "--defined-only")
for b in "stdc++ gcc gcc_eh mingw32 mingwex msvcrt pthread winpthread kernel32 user32 advapi32 shell32 ole32 uuid ws2_32 winmm".split():
    hay |= nombres(biblioteca(b), "--defined-only")
faltan = sorted(n for n in nombres(OBJETOS, "--undefined-only") - hay if not n.startswith("__imp_") and n not in ("atexit", "__real_atexit", "__wrap_atexit", "__ImageBase"))
SALIDA.with_suffix(".txt").write_text("\n".join(faltan) + "\n")
SALIDA.write_text(".text\n" + "".join(f'.globl "{n}"\n"{n}":\n' for n in faltan) + "\tud2\n")
