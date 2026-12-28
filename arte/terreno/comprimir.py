#!/usr/bin/env python3
"""Pasa las imágenes horneadas (.sk/terreno/*.png) a archivos livianos en frente3d/arte/terreno/: WebP las que tienen
color y alfa, JPG sin submuestreo las normales (el WebP les emborrona los bordes). Usa Pillow, del Python del sistema.
7k-moderno, GPL-3.0-or-later"""
import pathlib
from PIL import Image, ImageFile

R = pathlib.Path(__file__).resolve().parents[2]
ImageFile.MAXBLOCK = 2 ** 24   # sin esto, Pillow falla con imágenes de mucho detalle
total = 0
H = R / ".sk/terreno"
# los cinco suelos de cada terreno van apilados en una sola imagen: Godot la importa como arreglo de texturas y el sombreador elige capa
CAPAS = {"suelo": ["pasto", "seco", "tierra", "playa", "roca"],
         "suelo_nevado": ["nevado_" + c for c in ("nieve", "costra", "pisada", "orilla", "roca")],
         "suelo_arido": ["arido_" + c for c in ("estepa", "cuarteada", "polvo", "arena", "roca")]}
for junta_, capas in CAPAS.items():
    for t in ("color", "normal"):
        if not all((H / f"{c}_{t}.png").exists() for c in capas):       # no se hornearon en esta carpeta: quedan los que están
            continue
        im = [Image.open(H / f"{c}_{t}.png") for c in capas]
        if (H / f"{junta_}_{t}.png").exists() and all((H / f"{c}_{t}.png").stat().st_mtime < (H / f"{junta_}_{t}.png").stat().st_mtime for c in capas):
            continue
        junta = Image.new(im[0].mode, (im[0].width, im[0].height * len(im)))
        for i, x in enumerate(im):
            junta.paste(x, (0, i * x.height))
        junta.save(H / f"{junta_}_{t}.png", compress_level=1)
for f in sorted(H.glob("*.png")):
    if f.stem.rsplit("_", 1)[0] in sum(CAPAS.values(), []):
        continue
    d = R / "frente3d/arte/terreno" / {"nevado_risco": "risco_nevado", "arido_risco": "risco_arido"}.get(f.stem.rsplit("_", 1)[0], f.stem.rsplit("_", 1)[0])
    d = d.with_name("_".join([d.name, *f.stem.rsplit("_", 1)[1:]]))
    ya = d.with_suffix({"_normal": ".jpg", "_color": ".webp"}.get("_" + f.stem.split("_")[-1], ".png"))
    if ya.exists() and ya.stat().st_mtime > f.stat().st_mtime:
        total += ya.stat().st_size
        continue
    im = Image.open(f)
    if f.stem.endswith("_normal"):
        d = d.with_suffix(".jpg"); im.convert("RGB").save(d, quality=91, subsampling=0, optimize=True)
    elif f.stem.endswith("_color"):
        d = d.with_suffix(".webp"); im.save(d, quality=88, method=4, alpha_quality=90, exact=True)
    else:
        d = d.with_suffix(".png"); im.save(d, optimize=True)
    total += d.stat().st_size
    print(f"{d.name:22s} {d.stat().st_size / 1024:6.0f} KB")
print(f"total {total / 1048576:.1f} MB")
