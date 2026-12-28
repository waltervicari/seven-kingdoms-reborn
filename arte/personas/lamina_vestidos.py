#!/usr/bin/env python3
"""El soldado y el aldeano de una etnia, tomados del juego, al lado de su lámina, su ícono y su dibujo del mapa de 1997.

    SK="./sk" arte/personas/lamina_vestidos.py persa x.jpg --titulo=Persas --golpes=guardia,atacar_1,ballesta,caminar

Con el python3 del sistema (Pillow). 7k-moderno. GPL-3.0-or-later."""
import os
import pathlib
import subprocess
import sys

sys.dont_write_bytecode = True
RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "arte/gente"))
import originales as O
from PIL import Image, ImageDraw

FONDO, ALTO, FILA = (28, 29, 32), 1000, 560


def foto(nombre, tamano, *extra):
    subprocess.run([*os.environ.get("SK", "./sk").split(), "godot", "revision_gente", "--nombre", nombre, "--tamano", tamano, "--", "--nivel=cerca", *extra], cwd=RAIZ, check=True, stdout=subprocess.DEVNULL)
    return Image.open(RAIZ / f"capturas/{nombre}.png").convert("RGB")


def alto(im, h, modo=Image.LANCZOS):
    return im.resize((round(im.width * h / im.height), h), modo)


def pegar(filas):
    """filas: listas de (rótulo, imagen), todas las de una fila del mismo alto."""
    an = max(sum(i.width + 10 for _, i in f) for f in filas)
    t = Image.new("RGB", (an, sum(f[0][1].height + 46 for f in filas)), FONDO)
    d, y = ImageDraw.Draw(t), 0
    for f in filas:
        x = 0
        for rotulo, i in f:
            d.text((x + 8, y + 9), rotulo, (235, 230, 215), O.letra(22))
            t.paste(i, (x, y + 40))
            x += i.width + 10
        y += f[0][1].height + 46
    return t


def main():
    op = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--"))
    etnia, sale = [a for a in sys.argv[1:] if not a.startswith("--")]
    e = f"--etnias={etnia}"
    lam = O.grande(etnia, ["ENCYC/UNIT", "ENCYC2/UNIT"]).convert("RGB")
    w = round(lam.height * .80)                                                # la figura, sin todo el paisaje
    x = round((lam.width - w) * float(op.get("corte", ".5")))
    lam = alto(lam.crop((x, 0, x + w, lam.height)), ALTO)
    ico = O.icono("I_UNITLI.RES", "L_", etnia).convert("RGB")
    c = O.cuadros(etnia, 2)
    chicos = [c["M"]["S"][0], c["A1"]["SE" if "SE" in c["A1"] else "S"][2]]
    col = Image.new("RGB", (400, ALTO), O.FONDO)
    ico = ico.resize((400, ico.height * 400 // ico.width), O.R.VECINO)
    col.paste(ico, (0, 0))
    y, h = ico.height + 10, (ALTO - ico.height - 20) // 2
    for i in chicos:
        z = min(380 // i.width, h // i.height)
        i = i.resize((i.width * z, i.height * z), O.R.VECINO)
        col.paste(i, ((400 - i.width) // 2, y + (h - i.height) // 2), i)
        y += h
    uno = ["--clip=quieto", "--t=0", "--inclina=8"]
    sol = foto(f"l_{etnia}_s", "720x1000", e, "--aspectos=soldado", "--ancho=.92", "--alto=.52", "--giro=" + op.get("giro", "25"), *uno)
    ald = foto(f"l_{etnia}_a", "640x1000", e, "--aspectos=aldeano", "--ancho=.80", "--alto=.50", "--giro=-20", *uno)
    n = len(op["golpes"].split(","))
    tot = lam.width + col.width + sol.width + ald.width + 30
    a1, a2 = round(tot * .56), 0
    a2 = tot - a1 - 10
    gol = foto(f"l_{etnia}_g", f"{a1}x{FILA}", e, "--aspectos=soldado", "--ancho=" + op.get("ancho", "4.1"), "--separa=.85", "--alto=.52", "--inclina=22", "--giro=20", "--clips=" + op["golpes"], "--t=" + op.get("t", ".33"))
    car = foto(f"l_{etnia}_c", f"{a2}x{FILA}", e, "--aspectos=soldado", "--tonos=3", "--ancho=1.5", "--separa=.5", "--alto=.84", "--giro=15", *uno)
    t = pegar([[(op.get("titulo", etnia) + ": la lámina de 1997", lam), ("su ícono y su dibujo en el mapa", col), ("el soldado, en el juego", sol), ("el aldeano, en el juego", ald)], [("peleando y andando", gol), ("las tres caras", car)]])
    t.save(sale, quality=90)
    print(sale, t.size)


main()
