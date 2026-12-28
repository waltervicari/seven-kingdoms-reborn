"""Pasa las piezas de .sk/menus a frente3d/arte/menus, en WebP. Lo que se alumbró, casi sin pérdida; los relieves, sin ninguna: ahí un escalón se ve.
Y a la que no lo tiene le escribe cómo importarla: comprimida para la placa en alta calidad (BC7) y con mipmaps, así entra rápido y se ve bien achicada.
python3 arte/menus/a_webp.py [las que empiecen así...]. GPL-3.0-or-later. Parte de 7k-moderno."""
import pathlib
import sys

from PIL import Image

RAIZ = pathlib.Path(__file__).parents[2]
SALE = RAIZ / "frente3d/arte/menus"
SALE.mkdir(exist_ok=True)
IMPORTAR = """[remap]

importer="texture"
type="CompressedTexture2D"

[deps]

source_file="res://arte/menus/%s"

[params]

compress/mode=2
compress/high_quality=true
compress/normal_map=2
mipmaps/generate=true
mipmaps/limit=-1
process/fix_alpha_border=true
detect_3d/compress_to=0
"""
for f in sorted((RAIZ / ".sk/menus").glob("*.png")):
    if f.stem.endswith("_chico") or f.stem in ("logo_normal", "placa_normal") or sys.argv[1:] and not f.stem.startswith(tuple(sys.argv[1:])):
        continue
    exacta = f.stem.endswith(("_normal", "_relieve"))
    i, s = Image.open(f), SALE / f"{f.stem}.webp"
    i.save(s, lossless=exacta, quality=93, method=6, alpha_quality=100)
    if not (importar := s.with_name(s.name + ".import")).exists():
        importar.write_text(IMPORTAR % s.name)
    print(f"{s.name}: {i.size[0]} x {i.size[1]}, {s.stat().st_size / 1e6:.2f} MB")
