"""Pasa las texturas de arte/unidades de PNG (.sk/unidades) a WebP (frente3d/arte/unidades) y deja listos los .import de Godot, también los de los .glb.

Con argumentos, sólo las que empiezan así. Con el python3 del sistema (Pillow). GPL-3.0-or-later. Parte de 7k-moderno.
"""
import pathlib
import re
import sys

from PIL import Image

RAIZ = pathlib.Path(__file__).resolve().parents[2]
DEST = RAIZ / "frente3d/arte/unidades"
CALIDAD = {"color": 88, "normal": 92, "orm": 82, "propio": 88}
TEXTURA = {"compress/mode": 2, "compress/high_quality": "true", "compress/normal_map": 2, "mipmaps/generate": "true", "process/fix_alpha_border": "false", "detect_3d/compress_to": 0}
# sin comprimir los vértices: la V corrida de lo que lleva una franja suya (taller_unidad.py) perdería precisión
MODELO = {"meshes/ensure_tangents": "true", "meshes/generate_lods": "false", "meshes/create_shadow_meshes": "false", "meshes/force_disable_compression": "true",
          "animation/fps": 30, "import_script/path": '"res://guiones/importar_unidad.gd"'}


def anotar(f, importador, tipo, p):
    i = f.with_name(f.name + ".import")
    if not i.exists():                # Godot completa lo que falta
        i.write_text(f'[remap]\n\nimporter="{importador}"\ntype="{tipo}"\n\n[deps]\n\nsource_file="res://arte/unidades/{f.name}"\n\n[params]\n\n' + "".join(f"{k}={v}\n" for k, v in p.items()))
        return
    t = o = i.read_text()
    for k, v in p.items():
        t = re.sub(rf"(?m)^{re.escape(k)}=.*$", lambda _: f"{k}={v}", t)
    if t != o:
        i.write_text(t)


for f in sorted((RAIZ / ".sk/unidades").glob("*.png")):
    que = f.stem.rsplit("_", 1)[1]
    if len(sys.argv) > 1 and not f.stem.startswith(tuple(sys.argv[1:])):
        continue
    s = DEST / f"{f.stem}.webp"
    Image.open(f).save(s, quality=CALIDAD[que], method=5, exact=True)
    p = dict(TEXTURA)
    if que == "normal":
        p |= {"compress/high_quality": "false", "compress/normal_map": 1}
    tres = DEST / f"{f.stem.rsplit('_', 1)[0]}.tres"
    if que == "propio" and tres.exists() and any(q in tres.read_text() for q in ("_pelo_tropa", "/thor_tropa")):      # recortada (bichos.py): que de lejos los mechones no se afinen
        p |= {"mipmaps/preserve_alpha_test_coverage": "true", "mipmaps/alpha_test_threshold": 0.45}
    if que == "orm":                  # oclusión, rugosidad y metal son suaves: a la mitad no se nota. El del Fénix va entero: ahí van las barbas de cada pluma
        p["process/size_limit"] = 0 if f.name.startswith("fenix") else max(Image.open(f).size) // 2
    anotar(s, "texture", "CompressedTexture2D", p)
for f in sorted(DEST.glob("*.glb")):
    anotar(f, "scene", "PackedScene", MODELO)
