#!/usr/bin/env python3
"""Ajusta cómo importa Godot las texturas del terreno: comprimidas para la placa y con mipmaps (sin esto el suelo
cuesta 10 veces más). Correr después de generar texturas nuevas; después, ./sk godot ... --importar.
7k-moderno, GPL-3.0-or-later"""
import pathlib, re

A = pathlib.Path(__file__).resolve().parents[2] / "frente3d/arte/terreno"
for n in [s + t for s in ("suelo", "suelo_nevado", "suelo_arido") for t in ("_color.webp", "_normal.jpg")]:     # imagen apilada de 5 capas -> arreglo de texturas
    f = A / (n + ".import")
    if (A / n).exists() and (not f.exists() or "2d_array_texture" not in f.read_text()):
        f.write_text('[remap]\n\nimporter="2d_array_texture"\ntype="CompressedTexture2DArray"\n\n[deps]\n\nsource_file="res://arte/terreno/%s"\n\n'
                     '[params]\n\ncompress/mode=2\ncompress/high_quality=true\nmipmaps/generate=true\nmipmaps/limit=-1\n'
                     'slices/horizontal=1\nslices/vertical=5\n' % n)
        print("ajustado", n)
for f in sorted(A.glob("*.import")):
    n, t = f.name, f.read_text()
    if 'importer="scene"' in t:
        # sin niveles de detalle automáticos: rompen las cartas de hojas, y las versiones de lejos ya vienen hechas
        nuevo = re.sub(r"^meshes/generate_lods=.*$", "meshes/generate_lods=false", t, flags=re.M)
        if nuevo != t:
            f.write_text(nuevo)
            print("ajustado", n)
        continue
    if 'importer="texture"' not in t:
        continue
    v = {"detect_3d/compress_to": 0}
    if n.startswith("mundo_"):
        # se leen exactas. Sin fix_alpha_border: donde el cuarto canal vale 0, Godot pisa los otros tres con los del vecino
        v |= {"compress/mode": 0 if "alturas" in n else 3, "mipmaps/generate": "false", "process/fix_alpha_border": "false"}
    else:
        v |= {"compress/mode": 2, "mipmaps/generate": "true",
              "compress/high_quality": "true" if "_color" in n or "_normal" in n or "agua" in n or "hojas" in n else "false",
              "compress/normal_map": 2}
        if "hojas" in n and "_color" in n:
            v |= {"mipmaps/preserve_alpha_test_coverage": "true"}
    nuevo = t
    for k, x in v.items():
        nuevo = re.sub(rf"^{re.escape(k)}=.*$", f"{k}={x}", nuevo, flags=re.M)
    if nuevo != t:
        f.write_text(nuevo)
        print("ajustado", n)
