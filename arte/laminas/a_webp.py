"""Pasa las láminas de una carpeta a frente3d/arte/laminas, en WebP. GPL-3.0-or-later. Parte de 7k-moderno."""
import pathlib
import sys

from PIL import Image

RAIZ = pathlib.Path(__file__).parents[2]
SALE = RAIZ / "frente3d/arte/laminas"
SALE.mkdir(exist_ok=True)
# comprimidas también en el disco del juego: se abre una por vez, y sin comprimir pesan diez veces más
IMPORTAR = """[remap]

importer="texture"
type="CompressedTexture2D"

[deps]

source_file="res://arte/laminas/%s"

[params]

compress/mode=1
compress/lossy_quality=0.9
mipmaps/generate=true
mipmaps/limit=-1
detect_3d/compress_to=0
"""
total = 0
for f in sorted(pathlib.Path(sys.argv[1]).glob("*.png")):
    va = SALE / f"{f.stem}.webp"
    Image.open(f).convert("RGB").save(va, quality=78 if f.stem.startswith("cartel") else 86, method=6)
    cual = va.with_name(va.name + ".import")
    if not cual.exists():
        cual.write_text(IMPORTAR % va.name)
    total += va.stat().st_size
print(f"{total / 1e6:.1f} MB en {SALE}")
