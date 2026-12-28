"""Deja listos los .import de Godot: las texturas, comprimidas para la placa, y lo de la obra y el derrumbe (NOMBRE_piezas*), sin tocarle un número.
Los demás .glb no necesitan nada: el importador del juego (guiones/importar_modelo.gd) les pone solo el material que se llama igual.

La primera vez que hay un archivo nuevo le crea el .import; Godot completa lo que falta al importar.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import pathlib
import re

ARTE = pathlib.Path(__file__).parents[2] / "frente3d/arte"
CARPETAS = [ARTE / "normandos", ARTE / "edificios", *sorted((ARTE / "etnias").glob("*/"))]
PLACA = {"compress/mode": 2, "compress/high_quality": "true", "compress/normal_map": 2, "mipmaps/generate": "true", "process/fix_alpha_border": "false", "detect_3d/compress_to": 0}
NUMEROS = {"compress/mode": 0, "compress/normal_map": 2, "mipmaps/generate": "false", "process/fix_alpha_border": "false", "detect_3d/compress_to": 0}
QUE_ES = {"texture": "CompressedTexture2D", "scene": "PackedScene", "image": "Image"}


def poner(t, clave, valor):
    return re.sub(rf"(?m)^{re.escape(clave)}=.*$", f"{clave}={valor}", t)


def dejar(f, importador, p):
    """Que el .import de f tenga esos valores; si no está, lo crea."""
    i = f.with_name(f.name + ".import")
    if not i.exists():
        t, o = f'[remap]\n\nimporter="{importador}"\ntype="{QUE_ES[importador]}"\n\n[deps]\n\nsource_file="res://arte/{f.relative_to(ARTE).as_posix()}"\n\n[params]\n\n' + "".join(f"{k}={v}\n" for k, v in p.items()), ""
    else:
        t = o = i.read_text()
        for k, v in p.items():
            t = poner(t, k, v)
    if t != o:
        i.write_text(t)
        print("ajustado", i.name)


for f in sorted(f for d in CARPETAS for f in d.glob("*.webp")):
    p = dict(PLACA)
    if "_normal" in f.name:
        p |= {"compress/high_quality": "false", "compress/normal_map": 1}
    if f.name == "normando_orm.webp":        # oclusión, rugosidad y metal son suaves: a la mitad no se nota y ahorra 12 MB
        p["process/size_limit"] = 2048
    elif f.name.endswith("_orm.webp"):       # y el de cada etnia, lo mismo
        p["process/size_limit"] = 1024
    dejar(f, "texture", p)
for f in sorted((ARTE / "obra").glob("*.png")):
    dejar(f, "texture", PLACA)
# la obra y el derrumbe de cualquier edificio: las tablas son números, ni comprimir ni achicar; y el modelo se mueve por pieza, nada de simplificar ni de soldar
for f in sorted(f for d in CARPETAS for q in ("*_piezas.exr", "*_piezas_suelo.png") for f in d.glob(q)):
    dejar(f, "texture", NUMEROS)
for f in sorted(f for d in CARPETAS for f in d.glob("*_piezas_derrumbe.png")):      # ésta no va a la placa como está: la arma Piezas3D.preparar()
    dejar(f, "image", {})
for f in sorted(f for d in CARPETAS for f in d.glob("*_piezas.glb")):
    dejar(f, "scene", {"meshes/generate_lods": "false", "meshes/create_shadow_meshes": "false", "import_script/path": '"res://guiones/importar_modelo.gd"'})
# de cuando los materiales se anotaban a mano en cada .glb: sin el .import, Godot lo hace de nuevo con el importador del juego
for i in sorted(CARPETAS[0].glob("*.glb.import")):
    if i.name != "soldado.glb.import" and "importar_modelo.gd" not in i.read_text():
        i.unlink()
        print("de nuevo", i.name)
