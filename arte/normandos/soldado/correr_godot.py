#!/usr/bin/env python3
"""Corre una escena de frente3d/ con la GPU real, pasando argumentos propios y mostrando lo que imprime.

Usa la misma pantalla virtual que ./sk godot, que no deja pasar argumentos ni ver los print().
Uso: correr_godot.py ESCENA --nombre PNG [--cuadros N] [--tamano 1920x1080] [--importar] [-- --modo=300 ...]
7k-moderno. GPL-3.0-or-later.
"""
import argparse
import importlib.machinery
import importlib.util
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[3]


def cargar_sk():
    cargador = importlib.machinery.SourceFileLoader("sk", str(RAIZ / "sk"))
    esp = importlib.util.spec_from_loader("sk", cargador)
    mod = importlib.util.module_from_spec(esp)
    sys.dont_write_bytecode = True
    cargador.exec_module(mod)
    return mod


def main():
    propios = []
    argv = sys.argv[1:]
    if "--" in argv:
        i = argv.index("--")
        argv, propios = argv[:i], argv[i + 1:]
    p = argparse.ArgumentParser()
    p.add_argument("escena")
    p.add_argument("--nombre", default="soldado")
    p.add_argument("--cuadros", type=int, default=60)
    p.add_argument("--tamano", default="1920x1080")
    p.add_argument("--importar", action="store_true")
    a = p.parse_args(argv)
    sk = cargar_sk()
    if a.importar:
        sk.importar_recursos()
    ancho, alto = map(int, a.tamano.split("x"))
    png = RAIZ / "capturas" / f"{a.nombre}.png"
    png.parent.mkdir(exist_ok=True)
    png.unlink(missing_ok=True)
    rc, texto = sk.godot(["--resolution", a.tamano, "--disable-vsync", f"res://escenas/{a.escena}.tscn", "--",
                          f"--captura={png}", f"--cuadros={a.cuadros}", *propios], ancho, alto)
    ruido = ("Godot Engine", "Vulkan", "OpenGL", "xim server", "input_method", "   at:", "https://")
    for linea in texto.splitlines():
        if linea.strip() and not any(r in linea for r in ruido):
            print(linea)
    if rc or not png.exists():
        sys.exit(f"Godot terminó con {rc} y captura={png.exists()}")
    print(png)


if __name__ == "__main__":
    main()
