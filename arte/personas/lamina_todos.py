#!/usr/bin/env python3
"""Los ocho aspectos de una etnia, tomados del juego: el rey y el general, grandes, al lado de su ícono de 1997; los ocho en fila, de frente, de atrás y peleando; y a la distancia de juego.

    SK="./sk" arte/personas/lamina_todos.py vikinga vikingos x.jpg
    SK=... arte/personas/lamina_todos.py diez x.jpg          las diez etnias con sus ocho aspectos, una fila cada una

Con el python3 del sistema (Pillow). 7k-moderno. GPL-3.0-or-later."""
import os
import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

sys.dont_write_bytecode = True
RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "arte/gente"))
import originales as O
from PIL import Image, ImageDraw

OCHO = {"rey": "rey", "general": "general", "soldado": "soldado", "aldeano": "aldeano", "constructor": "constructor", "minero": "minero", "obrero": "obrero", "cientifico": "científico"}
TONO = (".13", ".37", ".62")
AN, FONDO = 2320, (28, 29, 32)


def foto(que):
    nombre, tamano, extra = que
    subprocess.run([*os.environ.get("SK", "./sk").split(), "godot", "revision_gente", "--nombre", nombre, "--tamano", tamano, "--", *extra], cwd=RAIZ, check=True, stdout=subprocess.DEVNULL)
    return Image.open(RAIZ / f"capturas/{nombre}.png").convert("RGB")


PUEBLOS = dict(zip("normanda vikinga griega egipcia persa mogola china japonesa maya zulu".split(), "normandos vikingos griegos egipcios persas mogoles chinos japoneses mayas zulúes".split()))


def las_diez(salida):
    """Una fila por etnia y una columna por aspecto, con las tres caras repartidas."""
    w, h, izq, arr = 262, 440, 150, 44
    pide = [(f"to10_{e}_{a}", f"{w}x{h}", [f"--etnias={e}", f"--aspectos={a}", "--clip=quieto", "--t=0.2", "--nivel=cerca", f"--giro={30 if a == 'constructor' else -22}", "--inclina=14", "--ancho=.68", "--alto=.59", f"--tono={TONO[(i + j) % 3]}"])
            for j, e in enumerate(PUEBLOS) for i, a in enumerate(OCHO)]
    with ThreadPoolExecutor(8) as ha:
        f = list(ha.map(foto, pide))
    t = Image.new("RGB", (izq + 8 * w, arr + 10 * h), FONDO)
    d = ImageDraw.Draw(t)
    for i, a in enumerate(OCHO.values()):
        d.text((izq + i * w + 10, 8), a, O.LETRA, O.letra(24))
    for j, p in enumerate(PUEBLOS.values()):
        d.text((8, arr + j * h + h // 2 - 12), p, O.LETRA, O.letra(24))
        for i in range(8):
            t.paste(f[j * 8 + i], (izq + i * w, arr + j * h))
    t.save(salida, quality=90)
    print(salida, t.size)


def main():
    if sys.argv[1] == "diez":
        return las_diez(sys.argv[2])
    e, pueblo, salida = sys.argv[1:4]
    quieto = ["--clip=quieto", "--t=0.2", "--nivel=cerca"]
    pide = [(f"to_{e}_{a}", "560x900", [f"--etnias={e}", f"--aspectos={a}", *quieto, "--giro=-24", "--inclina=10", "--ancho=.98", "--alto=.56", "--tono=.37"]) for a in ("rey", "general")]
    pide += [(f"to_{e}_{a}_2", "340x900", [f"--etnias={e}", f"--aspectos={a}", *quieto, "--giro=155", "--inclina=22", "--ancho=.66", "--alto=.53", "--tono=.62"]) for a in ("rey", "general")]
    uno = lambda a, *mas: [f"--etnias={e}", f"--aspectos={a}", "--nivel=cerca", *mas]                # de a uno: en una fila sola, los de las puntas salen estirados
    pide += [(f"to_{e}_{a}_f", "290x560", uno(a, "--clip=quieto", "--t=0.2", "--giro=-22", "--inclina=14", "--ancho=.56", "--alto=.54", f"--tono={TONO[i % 3]}")) for i, a in enumerate(OCHO)]
    pide += [(f"to_{e}_{a}_a", "290x480", uno(a, "--clip=caminar", "--t=0.3", "--giro=150", "--inclina=30", "--ancho=.70", "--alto=.52", f"--tono={TONO[(i + 1) % 3]}")) for i, a in enumerate(OCHO)]
    pide += [(f"to_{e}_{a}_g", "290x480", uno(a, "--clip=atacar_1", "--t=0.22", "--giro=-30", "--inclina=26", "--ancho=.78", "--alto=.60", f"--tono={TONO[(i + 2) % 3]}")) for i, a in enumerate(OCHO)]
    pide += [(f"to_{e}_{a}_l", "290x300", [f"--etnias={e}", f"--aspectos={a}", "--calidad=media", "--clip=caminar", "--t=0.1", "--giro=-20", "--inclina=50", "--ancho=3", f"--tono={TONO[i % 3]}"]) for i, a in enumerate(OCHO)]
    with ThreadPoolExecutor(3) as h:
        f = list(h.map(foto, pide))
    t = Image.new("RGB", (AN, 940 + 600 + 520 + 520 + 340), FONDO)
    d = ImageDraw.Draw(t)

    def pone(rotulo, im, x, y):
        d.text((x + 8, y + 8), rotulo, O.LETRA, O.letra(22))
        t.paste(im, (x, y + 40))
    x = 0
    for i, (a, archivo, p) in enumerate((("rey", "I_UNITKI.RES", "K_"), ("general", "I_UNITGI.RES", "G_"))):
        ico = O.icono(archivo, p, e).convert("RGB")
        ico = ico.resize((230, ico.height * 230 // ico.width), O.R.VECINO)
        pone("su ícono, 1997", ico, x, 0)
        pone(f"el {a}, entre los {pueblo}", f[i], x + 240, 0)
        pone("y de atrás", f[2 + i], x + 808, 0)
        x += 1164
    for i, a in enumerate(OCHO.values()):
        for j, (y, que) in enumerate(((940, "el " + a), (1540, "de atrás, andando"), (2060, "peleando"))):
            pone(que, f[4 + i + 8 * j], i * 290, y)
        t.paste(f[28 + i], (i * 290, 2620))
    d.text((8, 2588), "a la distancia de juego (24 casilleros), en el mismo orden", O.LETRA, O.letra(22))
    pathlib.Path(salida).parent.mkdir(parents=True, exist_ok=True)
    t.save(salida, quality=91)
    print(salida, t.size)


if __name__ == "__main__":
    main()
