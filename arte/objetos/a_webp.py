"""Pasa las texturas de .sk/objetos a frente3d/arte/objetos, en WebP, y deja escrito cómo se importan, con las mismas opciones que las de arte/unidades.
GPL-3.0-or-later. Parte de 7k-moderno."""
import pathlib

from PIL import Image

RAIZ = pathlib.Path(__file__).resolve().parents[2]
DESDE, SALE = RAIZ / "frente3d/arte/unidades", RAIZ / "frente3d/arte/objetos"
for f in sorted((RAIZ / ".sk/objetos").glob("tirados_*.png")):
    s = SALE / f"{f.stem}.webp"
    Image.open(f).convert("RGB").save(s, quality={"color": 90, "normal": 92, "orm": 84}[f.stem.split("_")[1]], method=6)
    i = s.with_name(s.name + ".import")
    if not i.exists():
        params = (DESDE / f"armas_{f.stem.split('_')[1]}.webp.import").read_text().split("[params]")[1]
        i.write_text(f'[remap]\n\nimporter="texture"\ntype="CompressedTexture2D"\n\n[deps]\n\nsource_file="res://arte/objetos/{s.name}"\n\n[params]{params}')
    print(s.name, round(s.stat().st_size / 1e6, 2), "MB")
g = SALE / "tirados.glb.import"
if not g.exists():                    # como los modelos de arte/unidades, sin su guion de importación, que es para lo que tiene esqueleto
    params = (DESDE / "caravana.glb.import").read_text().split("[params]")[1].replace("res://guiones/importar_unidad.gd", "")
    g.write_text(f'[remap]\n\nimporter="scene"\ntype="PackedScene"\n\n[deps]\n\nsource_file="res://arte/objetos/tirados.glb"\n\n[params]{params}')
