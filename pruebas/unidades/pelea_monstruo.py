#!/usr/bin/env python3
"""La segunda mitad de pelea_monstruo.sh: a cada cuadro de la partida le pega en la esquina el cuadro del dibujo de 1997 que tocaba en ese momento, y qué
decía la simulación. El borde es rojo si en ese cuadro alguien perdió vida. pelea_monstruo.py NOMBRE CARPETA SALIDA.jpg [--pasos=desde,hasta] [--alto=N]
7k-moderno. GPL-3.0-or-later."""
import json
import pathlib
import sys

sys.dont_write_bytecode = True
RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "arte/unidades"))
import original as O
from PIL import Image, ImageDraw

nombre, carpeta, salida = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
op = dict(a[2:].split("=") for a in sys.argv[4:])
d = json.loads((carpeta / "cuadros.json").read_text())
w, h, n = d["ancho"], d["alto"], d["por_fila"]
tipo, viejos = O.nombres()[nombre], O.Cosa(nombre).cuadros()
DIR = ["N", "NE", "E", "SE", "S", "SO", "O", "NO"]
ESPEJO = {"SO": "SE", "O": "E", "NO": "NE"}


def viejo(q):
    """El dibujo del mapa que el juego de 1997 mostraba ahí."""
    acc = {5: f"A{q['ataque'] + 1}", 8: "D"}.get(q["accion"], "M" if q["accion"] in (3, 7) else "S")
    de = viejos.get(acc) or viejos["M"]
    lado = DIR[q["dir"] & 7]
    v = de.get(lado) or de.get(ESPEJO.get(lado, lado)) or next(iter(de.values()))
    im = min(v, key=lambda c: abs(c[3] - q["cuadro"]))[0]
    if lado in ESPEJO and lado not in de and acc != "D":
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    return im


por = {}
for c in d["cuadros"]:
    por.setdefault(c["en"], []).append(c)
desde, hasta = (int(x) * d["cada"] for x in op.get("pasos", "0,999").split(","))
filas, letra = [], O.letra(max(11, w // 26))
for en, cs in por.items():
    if "solo" in op and en not in op["solo"].split(","):
        continue
    hoja = Image.open(carpeta / f"{en}.jpg")
    van = []
    for c in cs[desde:hasta]:
        k = c["k"]
        im = hoja.crop((k % n * w, k // n * h, k % n * w + w, k // n * h + h))
        t = ImageDraw.Draw(im)
        suyos = [q for q in c["hay"] if q["tipo"] == tipo]
        if suyos:
            q = suyos[0]
            v = viejo(q)
            z = max(1, round(w * 0.36 / 100))
            v = v.resize((v.width * z, v.height * z), Image.NEAREST)
            im.paste((74, 92, 54), (0, h - v.height - 4, v.width + 4, h))
            im.paste(v, (2, h - v.height - 2), v)
            dice = f"{k // d['cada']}: {q['clip']} {q['t']:.2f}" + (f"  {q['cuadro']}/{q['cuadros']}" if q["accion"] in (5, 8) else "") + (f" e{q['espera']}" if q["espera"] else "") + (" cuerpo" if q["cuerpo"] else "")
            t.text((4, 2), dice, (255, 255, 160), letra, stroke_width=2, stroke_fill=(0, 0, 0))
        bajan = [q for q in c["hay"] if q["baja"]]
        if bajan:
            t.rectangle((0, 0, w - 1, h - 1), outline=(255, 40, 30) if any(q["tipo"] != tipo for q in bajan) else (60, 160, 255), width=4)
        van.append(im)
    r = max(1, -(-len(van) // n))
    f = Image.new("RGB", (w * n, h * r + 22), O.FONDO)
    ImageDraw.Draw(f).text((6, 3), f"{nombre}: {en}.   Rojo: le sacó vida al otro.   Celeste: se la sacaron a él", O.LETRA, O.letra(14))
    for i, im in enumerate(van):
        f.paste(im, (i % n * w, i // n * h + 22))
    filas.append(f)
t = Image.new("RGB", (max(f.width for f in filas), sum(f.height for f in filas)), O.FONDO)
y = 0
for f in filas:
    t.paste(f, (0, y))
    y += f.height
if "ancho" in op and t.width > int(op["ancho"]):
    t = t.resize((int(op["ancho"]), t.height * int(op["ancho"]) // t.width), Image.LANCZOS)
salida.parent.mkdir(parents=True, exist_ok=True)
t.save(salida, quality=82)
print(salida)
