#!/usr/bin/env python3
"""Las tres caras de una etnia, tomadas del juego, al lado de su lámina y su retrato de 1997. Primero, arte/personas/mirar.py.

    arte/personas/lamina.py maya x.png            una etnia: de frente, de tres cuartos y desde arriba al mediodía, y con la luz dorada
    arte/personas/lamina.py antes maya x.png      antes y ahora, lado a lado (el de antes, en .sk/caras/antes_maya.glb)
    arte/personas/lamina.py sin_pelo x.png        las treinta sin pelo ni adornos: ¿se distinguen por la cara?
    arte/personas/lamina.py generales CARPETA     sólo las de todas juntas, que dice abajo
    arte/personas/lamina.py todas CARPETA         las diez, treinta.png y treinta-dorada.png con todas juntas, a-la-distancia-de-juego.png y sin-pelo.png

Con el python3 del sistema (Pillow).  7k-moderno. GPL-3.0-or-later.
"""
import os
import pathlib
import subprocess
import sys

sys.dont_write_bytecode = True
RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "arte/gente"))
import originales
from PIL import Image

ETNIAS = ("normanda", "china", "zulu", "maya", "vikinga", "griega", "japonesa", "persa", "egipcia", "mogola")


def foto(nombre, tamano, *extra):
    subprocess.run([*os.environ.get("SK", "./sk").split(), "godot", "revision_caras", "--nombre", nombre, "--tamano", tamano, "--cuadros", "30", "--", *extra],
                   cwd=RAIZ, check=True, stdout=subprocess.DEVNULL)
    return Image.open(RAIZ / f"capturas/{nombre}.png").convert("RGB")


def lamina(etnia, sale):
    f = foto(f"cara_{etnia}", "1410x1410", f"--etnias={etnia}", "--vistas=frente,tres,arriba")
    g = foto(f"cara_{etnia}_d", "1410x470", f"--etnias={etnia}", "--vistas=tres", "--luz=dorada", "--rotulos=0")
    der = [originales.grande(etnia, c).convert("RGB") for c in (["ENCYC/UNIT", "ENCYC2/UNIT"], ["IMAGE"])]
    an = 1880 * 100 // sum(100 * d.height // d.width + 1 for d in der)
    t = Image.new("RGB", (1410 + 10 + an, 1880), (40, 40, 40))
    t.paste(f, (0, 0))
    t.paste(g, (0, 1410))
    y = 0
    for d in der:
        d = d.resize((an, d.height * an // d.width), Image.LANCZOS)
        t.paste(d, (1420, y))
        y += d.height + 8
    t.save(sale)
    print(sale)


def antes(etnia, sale):
    foto(f"antes_{etnia}", "2100x1400", f"--etnias=antes_{etnia},{etnia}", "--vistas=frente,tres,arriba,juego").save(sale)
    print(sale)


if __name__ == "__main__":
    que, sale = sys.argv[1], pathlib.Path(sys.argv[-1])
    todas = "--etnias=" + ",".join(ETNIAS)
    if que == "antes":
        antes(sys.argv[2], sale)
        sys.exit()
    if que == "sin_pelo":
        foto("sin_pelo", "2000x1200", todas, "--vistas=cara", "--columnas=10", "--sin_pelo=1").save(sale)
        sys.exit()
    if que not in ("todas", "generales"):
        lamina(que, sale)
        sys.exit()
    sale.mkdir(parents=True, exist_ok=True)
    for e in ETNIAS if que == "todas" else ():
        lamina(e, sale / f"{e}.png")
    foto("treinta", "1980x1800", todas, "--vistas=tres,arriba", "--columnas=10").save(sale / "treinta.png")
    foto("treinta_d", "1980x1800", todas, "--vistas=tres,arriba", "--columnas=10", "--luz=dorada").save(sale / "treinta-dorada.png")
    foto("sin_pelo", "2000x1200", todas, "--vistas=cara", "--columnas=10", "--sin_pelo=1").save(sale / "sin-pelo.png")
    filas = [foto(f"juego_{k}", "1980x600", "--etnias=" + ",".join(k + e for e in ETNIAS), "--vistas=juego", "--columnas=10", "--rotulos=0") for k in ("antes_", "")]
    t = Image.new("RGB", (1980, 1230), (40, 40, 40))
    t.paste(filas[0], (0, 0))
    t.paste(filas[1], (0, 630))
    t.save(sale / "a-la-distancia-de-juego.png")
    print(sale / "treinta.png")
