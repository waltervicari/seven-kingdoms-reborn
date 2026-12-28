"""Pasa las piezas de .sk/interfaz a frente3d/arte/interfaz, en WebP, y a la que no lo tiene le escribe cómo importarla: comprimida para la placa en alta
calidad (BC7) y con mipmaps, como las de los menús. python3 arte/interfaz/a_webp.py [las que empiecen así...]. GPL-3.0-or-later. Parte de 7k-moderno."""
import pathlib
import sys

from PIL import Image

RAIZ = pathlib.Path(__file__).parents[2]
SALE = RAIZ / "frente3d/arte/interfaz"
SALE.mkdir(exist_ok=True)
IMPORTAR = (RAIZ / "frente3d/arte/menus/placa.webp.import").read_text()
IMPORTAR = f"""[remap]

importer="texture"
type="CompressedTexture2D"

[deps]

source_file="res://arte/interfaz/%s"

[params]
{IMPORTAR.split("[params]")[1]}"""
# el cursor no lo dibuja la placa: cursor.gd lo achica al tamaño justo, así que va como imagen suelta
IMAGEN = """[remap]

importer="image"
type="Image"

[deps]

source_file="res://arte/interfaz/%s"

[params]
"""
for f in sorted((RAIZ / ".sk/interfaz").glob("*.png")):
    if sys.argv[1:] and not f.stem.startswith(tuple(sys.argv[1:])):
        continue
    i, s = Image.open(f), SALE / f"{f.stem}.webp"
    i.save(s, quality=93, method=6, alpha_quality=100)
    if not (importar := s.with_name(s.name + ".import")).exists():
        importar.write_text((IMAGEN if f.stem.startswith("cursor_") else IMPORTAR) % s.name)
    print(f"{s.name}: {i.size[0]} x {i.size[1]}, {s.stat().st_size / 1e6:.2f} MB")
