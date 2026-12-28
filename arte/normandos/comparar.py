"""Pone el pueblo A-43 y el fuerte CAMP_A originales al lado de una captura de la escena de revisión, a la misma escala.

Uso: comparar.py CAPTURA.png SALIDA.jpg   (la captura es la vista de juego: VISTA=juego ./sk godot revision_edificios)
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import csv
import pathlib
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw

RAIZ = pathlib.Path(__file__).parents[2]
RES = RAIZ / "juego/data/RESOURCE"
# recorte de la captura de 1920x1080 donde cae cada uno en la vista de juego
RECORTES = {"pueblo": (475, 300, 895, 720), "fuerte": (1060, 280, 1400, 700)}


def extraer(archivo, carpeta):
    subprocess.run([sys.executable, RAIZ / "herramientas/recursos.py", "extraer", RES / archivo, carpeta, "--nacion", "1"], check=True, stdout=subprocess.DEVNULL)
    return carpeta


def abrir(p):
    return Image.open(p).convert("RGBA")


def fondo(t, w, h):
    g = abrir(t / "tpict/TERA_DG.png")
    c = Image.new("RGBA", (w, h))
    for x in range(0, w, 64):
        for y in range(0, h, 64):
            c.paste(g, (x, y))
    return c


def main():
    captura, salida = Image.open(sys.argv[1]).convert("RGB"), pathlib.Path(sys.argv[2])
    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t)
        for a, c in (("STD.SET", "std"), ("I_TOWN.RES", "town"), ("I_FIRM.RES", "firm"), ("I_TPICT1.RES", "tpict"), ("I_SPICT.RES", "spict"), ("I_PLANT1.RES", "plant")):
            extraer(a, t / c)
        lee = lambda n: list(csv.DictReader(open(t / f"std/{n}.csv")))
        casas = {r["CODE"]: r["FILENAME"] for r in lee("TOWNBULD") if r["RACE"] == "NORMAN"}
        d = next(r for r in lee("TOWNLAY") if r["CODE"] == "A-43")
        i0, n = int(d["FIRSTSLOT"]) - 1, int(d["SLOTCOUNT"])
        M = 20
        pueblo = fondo(t, 128 + 2 * M, 128 + 2 * M)
        g = abrir(t / f"tpict/{d['GROUNDNAME']}.png")
        pueblo.paste(g, (M + (128 - g.width) // 2, M + (128 - g.height) // 2), g)
        for s in lee("TOWNSLOT")[i0:i0 + n]:
            x, y = int(s["BASE_X"]) + M, int(s["BASE_Y"]) + M
            if s["TYPE"] == "HOUSE":
                im = abrir(t / f"town/{casas[s['CODE']]}.png")
                p = (x - im.width // 2, y - im.height)
            elif s["TYPE"] == "FARM":
                im, p = abrir(t / f"spict/FARM-{s['CODE']}.png"), (x, y)
            elif s["TYPE"] == "FLAG":
                im, p = abrir(t / "spict/FLAG-1.png"), (x - 9, y - 97)
            else:       # las plantas se dejan afuera: tapan las casas y son del terreno
                continue
            pueblo.paste(im, p, im)
        fuerte = fondo(t, 96 + 2 * M, 96 + 2 * M)
        for f, dx, dy in (("CAMP_DIR", 54, 75), ("CAMP_A", -6, 6)):
            im = abrir(t / f"firm/{f}.png")
            fuerte.paste(im, (M + dx, M + dy), im)
    filas = []
    for original, nombre in ((pueblo, "pueblo"), (fuerte, "fuerte")):
        r = captura.crop(RECORTES[nombre])
        h = 700
        filas.append((original.convert("RGB").resize((original.width * h // original.height, h), Image.NEAREST), r.resize((r.width * h // r.height, h), Image.LANCZOS)))
    ancho = max(a.width + b.width for a, b in filas) + 10
    hoja = Image.new("RGB", (ancho, 1410), (30, 30, 30))
    for k, (a, b) in enumerate(filas):
        hoja.paste(a, (0, k * 710))
        hoja.paste(b, (a.width + 10, k * 710))
    ImageDraw.Draw(hoja).text((8, 8), "original 1998 (x4) | propuesta 3D, camara de juego", fill=(255, 255, 0))
    hoja.save(salida, quality=84)
    print(salida, salida.stat().st_size // 1024, "KB")


main()
