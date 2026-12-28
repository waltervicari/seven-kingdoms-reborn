#!/usr/bin/env python3
"""Arma una tira o un video con los cuadros que deja la escena obra_prueba.

  arte/armado/tira.py CARPETA SALIDA.jpg [--columnas 5] [--recorte x,y,ancho,alto] [--ancho 480] [--desde s] [--hasta s]
  arte/armado/tira.py CARPETA SALIDA.mp4 [--cps 30]         (necesita ffmpeg)
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import argparse
import pathlib
import subprocess

from PIL import Image, ImageDraw

p = argparse.ArgumentParser()
p.add_argument("carpeta", type=pathlib.Path)
p.add_argument("salida", type=pathlib.Path)
p.add_argument("--columnas", type=int, default=5)
p.add_argument("--recorte")
p.add_argument("--ancho", type=int, default=480)
p.add_argument("--cps", type=int, default=30)
p.add_argument("--desde", type=float, default=0)
p.add_argument("--hasta", type=float, default=1e9)
p.add_argument("--cada", type=int, default=1)
a = p.parse_args()
fs = [f for f in sorted(a.carpeta.glob("*.jpg")) if a.desde <= float(f.stem.split("_")[1]) <= a.hasta][::a.cada]
if a.salida.suffix == ".mp4":
    lista = a.carpeta / "lista.txt"
    lista.write_text("".join(f"file '{f.resolve()}'\nduration {1 / a.cps}\n" for f in fs))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lista), "-r", str(a.cps), "-pix_fmt", "yuv420p", "-crf", "20", str(a.salida)], check=True)
else:
    ims = []
    for f in fs:
        i = Image.open(f)
        if a.recorte:
            x, y, w, h = map(int, a.recorte.split(","))
            i = i.crop((x, y, x + w, y + h))
        i = i.resize((a.ancho, round(a.ancho * i.height / i.width)), Image.LANCZOS)
        ImageDraw.Draw(i).text((5, 3), f.stem.split("_")[1] + " s", fill=(255, 255, 255), stroke_width=2, stroke_fill=(0, 0, 0))
        ims.append(i)
    w, h = ims[0].size
    filas = -(-len(ims) // a.columnas)
    t = Image.new("RGB", (w * a.columnas, h * filas))
    for k, i in enumerate(ims):
        t.paste(i, (k % a.columnas * w, k // a.columnas * h))
    t.save(a.salida, quality=90)
print(a.salida, len(fs), "cuadros")
