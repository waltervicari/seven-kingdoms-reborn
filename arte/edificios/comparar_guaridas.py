"""Pone cada guarida al lado de lo que era: la lámina de la enciclopedia, el dibujo del mapa y capturas del modelo en la partida.

  comparar_guaridas.py SALIDA.jpg NOMBRE=captura.png[,captura.png...] [NOMBRE=...]      NOMBRE: skeleton, lyw, hobglob... (los de original.py)

Cada captura se recorta al medio, cuadrada; con @0.4 al final del archivo, qué parte del alto entra.

Dónde está cada una en una partida, para capturarla (la cámara apunta a su centro; --luz=dorada, a la tarde; 24 es la distancia de juego y 12, de cerca):
  ./sk godot partida3d --nombre x --tamano 1600x1000 -- --sim='{"semilla": 78, "reinos": 2, "dificultad": 4}' --hasta=60 --velocidad=0 --camara=47,160,24
  semilla 78: Deezboanz 47,160; Doink 194,29; Haubudam 50,15      semilla 75: Pfith 11,142; Rokken 143,160; Broosken 21,183      semilla 51: Rattus 89,96
La lámina docs/propuestas/edificios/img/modelos_guaridas_1.jpg lleva tres capturas de cada una: a 24 al mediodía y a la tarde, con @0.42, y a 12, con @0.86.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import pathlib
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import original as o  # noqa: E402

LADO, AIRE, FONDO = 420, 6, (30, 28, 26)


def cuadro(im, lado=LADO):
    k = min(lado / im.width, lado / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS if k < 1 else Image.NEAREST)
    q = Image.new("RGB", (lado, lado), FONDO)
    q.paste(im, ((lado - im.width) // 2, (lado - im.height) // 2))
    return q


def captura(ruta):
    ruta, _, parte = ruta.partition("@")
    im = Image.open(ruta).convert("RGB")
    a = round(im.height * float(parte or 1))
    x, y = (im.width - a) // 2, (im.height - a) // 2
    return im.crop((x, y, x + a, y + a)).resize((LADO, LADO), Image.LANCZOS)


def main():
    salida, filas = sys.argv[1], [q.split("=") for q in sys.argv[2:]]
    letra = ImageFont.load_default(17)
    renglones = []
    with tempfile.TemporaryDirectory() as t:
        d = o.Datos(pathlib.Path(t))
        for n, capturas in filas:
            e = o.Edificio(f"guarida_{n}", d)
            mapa = e.pintar(e.indices(e.capas("fin")), o.PASTO).convert("RGB")
            renglones.append((n, [cuadro(d.enciclopedia(f"guarida_{n}").resize((LADO, round(LADO * 229 / 299)), Image.BICUBIC)), mapa.resize((LADO, LADO), Image.NEAREST)] + [captura(c) for c in capturas.split(",")]))
    ancho = max(len(r) for _, r in renglones)
    h = Image.new("RGB", (ancho * (LADO + AIRE) + AIRE, len(renglones) * (LADO + AIRE) + AIRE), FONDO)
    p = ImageDraw.Draw(h)
    for j, (n, r) in enumerate(renglones):
        for i, im in enumerate(r):
            h.paste(im, (AIRE + i * (LADO + AIRE), AIRE + j * (LADO + AIRE)))
        x, y = AIRE, AIRE + j * (LADO + AIRE)
        p.rectangle((x, y, x + 12 + p.textlength(o.NOMBRES[n], letra), y + 26), FONDO)
        p.text((x + 6, y + 3), o.NOMBRES[n], (240, 230, 210), letra)
    h.save(salida, quality=84)
    print(salida, h.size)


if __name__ == "__main__":
    main()
