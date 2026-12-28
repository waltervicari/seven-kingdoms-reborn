"""Pasa las texturas de las personas de PNG (.sk/personas) a WebP (frente3d/arte/personas) y deja listos los .import de Godot.

Con argumentos, sólo esas etnias. Con el python3 del sistema (Pillow). 7k-moderno. GPL-3.0-or-later.
"""
import pathlib
import sys

from PIL import Image

RAIZ = pathlib.Path(__file__).resolve().parents[2]
DEST = RAIZ / "frente3d/arte/personas"
CALIDAD = {"color": 88, "normal": 90, "orm": 80}
TEXTURA = {"compress/mode": 2, "compress/high_quality": "false", "mipmaps/generate": "true", "process/fix_alpha_border": "false", "detect_3d/compress_to": 0}
MODELO = {"meshes/ensure_tangents": "true", "meshes/generate_lods": "false", "meshes/create_shadow_meshes": "false", "animation/fps": 30, "import_script/path": '"res://guiones/importar_tropa.gd"'}


def anotar(f, importador, tipo, p):
    i = f.with_name(f.name + ".import")
    if not i.exists():                # Godot completa lo que falta
        i.write_text(f'[remap]\n\nimporter="{importador}"\ntype="{tipo}"\n\n[deps]\n\nsource_file="res://arte/personas/{f.name}"\n\n[params]\n\n' + "".join(f"{k}={v}\n" for k, v in p.items()))


for f in sorted((RAIZ / ".sk/personas").glob("*.png")):
    etnia, que = f.stem.split("_")[0], f.stem.rsplit("_", 1)[1]
    if len(sys.argv) > 1 and etnia not in sys.argv[1:]:
        continue
    s = DEST / f"{f.stem}.webp"
    Image.open(f).save(s, quality=CALIDAD[que], method=5, exact=True)
    anotar(s, "texture", "CompressedTexture2D", TEXTURA | {"compress/normal_map": 1 if que == "normal" else 2} | ({"mipmaps/preserve_alpha_test_coverage": "true", "mipmaps/alpha_test_threshold": 0.45} if "_pelo" in f.stem and que == "color" else {}))
for f in sorted(DEST.glob("*.glb")):
    anotar(f, "scene", "PackedScene", MODELO)
