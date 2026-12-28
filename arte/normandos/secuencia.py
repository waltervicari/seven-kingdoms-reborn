#!/usr/bin/env python3
"""Cuadros seguidos de la propuesta en una sola lámina, para juzgar el movimiento: pasos, giros, turnos de pelea.

El reloj avanza parejo aunque la PC esté cargada (--write-movie de Godot), así la separación entre cuadros es real.
Uso: arte/normandos/secuencia.py SALIDA.png --camara x,z,ancho,grados[,giro] [--luz dorada] [--cuantos 9] [--cada 0.2]
     [--momento SEGUNDOS] [--recorte x0,y0,x1,y1] [--columnas 3]
Ejemplos: la pelea, --camara=-1.35,-4.0,4.6,30,60; la patrulla doblando, --camara 3.6,2.2,9,45 --momento 29.5 --cada 0.7
7k-moderno. GPL-3.0-or-later.
"""
import argparse
import os
import pathlib
import shutil
import sys

from PIL import Image, ImageDraw

RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "arte/normandos/soldado"))
sys.dont_write_bytecode = True
from correr_godot import cargar_sk  # noqa: E402

FPS = 15


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("salida")
    p.add_argument("--camara", required=True)
    p.add_argument("--luz", default="dorada")
    p.add_argument("--cuantos", type=int, default=9)
    p.add_argument("--cada", type=float, default=.2)
    p.add_argument("--momento", type=float, default=0)
    p.add_argument("--recorte", default="0,0,1920,1080")
    p.add_argument("--columnas", type=int, default=3)
    a = p.parse_args()
    sk = cargar_sk()
    d = RAIZ / ".sk/secuencia"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    paso, antes = max(1, round(a.cada * FPS)), 6
    os.environ.update(SK_LUZ=a.luz, SK_CAMARA=a.camara, SK_MOMENTO=str(a.momento - antes / FPS))
    rc, texto = sk.godot(["--rendering-method", "forward_plus", "--resolution", "1920x1080", "--disable-vsync", "--write-movie", str(d / "c.png"),
                          "--fixed-fps", str(FPS), "--quit-after", str(antes + a.cuantos * paso + 2), "res://escenas/propuesta.tscn"], 1920, 1080, limite=300)
    if rc:
        sys.exit(texto[-2000:])
    caja = tuple(map(int, a.recorte.split(",")))
    an = 1920 // a.columnas
    al = round(an * (caja[3] - caja[1]) / (caja[2] - caja[0]))
    r = Image.new("RGB", (an * a.columnas, al * -(-a.cuantos // a.columnas)))
    for i in range(a.cuantos):
        im = Image.open(d / f"c{antes + i * paso:08d}.png").convert("RGB").crop(caja).resize((an, al), Image.LANCZOS)
        ImageDraw.Draw(im).text((6, 4), f"{a.momento + i * paso / FPS:.2f} s", fill="yellow")
        r.paste(im, (i % a.columnas * an, i // a.columnas * al))
    pathlib.Path(a.salida).parent.mkdir(parents=True, exist_ok=True)
    r.save(a.salida)
    shutil.rmtree(d)
    print(a.salida)


if __name__ == "__main__":
    main()
