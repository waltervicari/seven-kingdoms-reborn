#!/usr/bin/env python3
"""Los cuatro oficios de una etnia, tomados del juego: de cerca, de atrás, trabajando y peleando, y todos juntos a la distancia de juego. Al lado, la figura vieja que reemplazan.

    SK="./sk" arte/personas/lamina_oficios.py normanda "entre los normandos" x.jpg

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

OFICIOS = {"constructor": "El constructor", "minero": "El minero", "obrero": "El obrero", "cientifico": "El científico"}
TONO = {"constructor": .13, "minero": .37, "obrero": .75, "cientifico": .62}
AN, FONDO = 520, (28, 28, 30)


def foto(que):
    nombre, tamano, extra = que
    subprocess.run([*os.environ.get("SK", "./sk").split(), "godot", "revision_gente", "--nombre", nombre, "--tamano", tamano, "--", *extra], cwd=RAIZ, check=False, stdout=subprocess.DEVNULL)
    return Image.open(RAIZ / f"capturas/{nombre}.png").convert("RGB")


def main():
    etnia, titulo, salida = sys.argv[1:4]
    pide = []
    for a in OFICIOS:
        uno = [f"--etnias={etnia}", f"--aspectos={a}", "--nivel=cerca", f"--tono={TONO[a]}"]
        pide.append((f"of_{etnia}_{a}", f"{AN}x860", [*uno, "--clip=quieto", "--t=0.2", "--giro=" + ("30" if a == "constructor" else "-22"), "--inclina=" + ("26" if a == "constructor" else "16"), "--ancho=.86", "--alto=.55"]))
        pide.append((f"of_{etnia}_{a}_atras", f"{AN}x420", [*uno, "--clips=caminar,atacar_1", "--t=0.33", "--giro=" + ("150" if a in ("minero", "cientifico") else "-30"), "--inclina=32", "--ancho=1.9", "--separa=.95", "--alto=.52"]))
    seis = ["soldado", "aldeano", *OFICIOS]
    pide.append((f"of_{etnia}_lejos", f"{AN * 4}x300", ["--mezcla=" + ",".join(f"{etnia}:{a}" for a in seis), "--calidad=media", "--inclina=50", "--giro=-20", "--clip=caminar", "--t=0.1", "--ancho=24", "--separa=2.6"]))
    pide.append((f"of_{etnia}_vieja", f"{AN * 4}x300", ["--mezcla=" + ",".join(f"vieja:{etnia}:{a}" for a in OFICIOS), "--inclina=30", "--giro=-20", "--clip=quieto", "--t=0.2", "--ancho=9", "--separa=1.6"]))
    with ThreadPoolExecutor(4) as h:
        f = list(h.map(foto, pide))
    filas = [(None, f[0:8:2]), ("andando y pegando, desde donde se ve la carga", f[1:8:2]), ("a la distancia de juego (24 casilleros): soldado, aldeano, constructor, minero, obrero y científico", [f[8]]), ("las figuras viejas que reemplazan", [f[9]])]
    alto = sum(r[0].height + 40 for _, r in filas)
    t = Image.new("RGB", (AN * 4 + 24, alto), FONDO)
    d, y = ImageDraw.Draw(t), 0
    for n, r in filas:
        if n:
            d.text((8, y + 8), n, O.LETRA, O.letra(22))
        for i, im in enumerate(r):
            if not n:
                d.text((i * (AN + 8) + 8, y + 8), f"{list(OFICIOS.values())[i]}, {titulo.lower()}", O.LETRA, O.letra(22))
            t.paste(im, (i * (AN + 8), y + 40))
        y += r[0].height + 40
    pathlib.Path(salida).parent.mkdir(parents=True, exist_ok=True)
    t.save(salida, quality=92)
    print(salida, t.size)


if __name__ == "__main__":
    main()
