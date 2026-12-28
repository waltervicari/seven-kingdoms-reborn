#!/usr/bin/env python3
"""Los dibujos originales de una etnia, juntos en una hoja, para tenerlos a mano al vestirla: el dibujo del mapa en marcha,
golpe, guardia y muerte (SPRITE), los íconos de rey, general y soldado (I_UNIT*.RES), su lámina de la enciclopedia
(ENCYC/UNIT o ENCYC2/UNIT) y su retrato (IMAGE).

  arte/gente/originales.py maya hoja.png            una etnia
  arte/gente/originales.py todas CARPETA            las diez, una hoja cada una
  arte/gente/originales.py fila fila.png            las diez en marcha, lado a lado

Con el python3 del sistema (Pillow). El mapa va con el color de un reino (--reino 1..7), que es como se ve en el juego.
7k-moderno. GPL-3.0-or-later.
"""
import argparse
import pathlib
import sys

sys.dont_write_bytecode = True
RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "herramientas"))
import recursos as R
from PIL import Image, ImageDraw, ImageFont

DATOS = RAIZ / "juego/data"
# etnia: (archivo de sus dibujos, cómo empieza el nombre en los íconos)
ETNIAS = {"normanda": ("NORMAN", "NORMAN"), "maya": ("MAYA", "MAYA"), "griega": ("GREEK", "GREEK"), "vikinga": ("VIKING", "VIKING"),
          "persa": ("PERSIAN", "PERSIA"), "china": ("CHINESE", "CHINES"), "japonesa": ("JAPANESE", "JAPANE"), "egipcia": ("EGYPTIAN", "EGYPTI"),
          "mogola": ("INDIAN", "INDIAN"), "zulu": ("ZULU", "ZULU")}
CLASES = {"M": "marcha", "A1": "golpe 1", "A2": "golpe 2", "A3": "golpe 3", "G": "guardia", "GM": "guardia andando", "D": "muerte"}
FONDO, LETRA = (74, 92, 54), (235, 230, 210)


def letra(n):
    try:
        return ImageFont.truetype("DejaVuSans.ttf", n)
    except OSError:
        return ImageFont.load_default()


def rgba(im, pal, reino=None, opaca=False):
    return R.a_pil(im, pal, reino, opaca).convert("RGBA")


def cuadros(etnia, reino):
    """{acción: {dirección: [imágenes en orden]}}"""
    ruta = str(DATOS / "SPRITE" / (ETNIAS[etnia][0] + ".SPR"))
    pal = R.paleta_de(ruta)[0]
    r = {}
    for im in R.Recurso(ruta).imagenes():
        k = dict(x.split("=", 1) for x in im.nota.split() if "=" in x)
        if k.get("acc"):
            r.setdefault(k["acc"], {}).setdefault(k["dir"], []).append(rgba(im, pal, reino))
    return r


def icono(archivo, prefijo, etnia):
    ruta = str(DATOS / "RESOURCE" / archivo)
    pal = R.paleta_de(ruta)[0]
    for im in R.Recurso(ruta).imagenes():
        if im.nombre == prefijo + ETNIAS[etnia][1]:
            return rgba(im, pal, opaca=True)


def grande(etnia, carpetas):
    for c in carpetas:
        f = DATOS / c / (ETNIAS[etnia][0] + ".ICN")
        if f.exists():
            return rgba(R.Recurso(str(f)).imagenes()[0], R.paleta_de(str(f))[0], opaca=True)


def fila(ims, zoom, alto=None):
    ims = [i.resize((i.width * zoom, i.height * zoom), R.VECINO) for i in ims if i]
    h = max(i.height for i in ims)
    t = Image.new("RGBA", (sum(i.width + 8 for i in ims), h), (0, 0, 0, 0))
    x = 0
    for i in ims:
        t.alpha_composite(i, (x, h - i.height))
        x += i.width + 8
    return t


def hoja(etnia, reino):
    c = cuadros(etnia, reino)
    filas = [("rey, general, soldado", fila([icono("I_UNITKI.RES", "K_", etnia), icono("I_UNITGI.RES", "G_", etnia), icono("I_UNITLI.RES", "L_", etnia)], 4))]
    for a in CLASES:
        if a in c:
            d = c[a]
            ver = [d[x] for x in (["S", "SE", "E", "N"] if a == "M" else ["S", "SE"]) if x in d] or list(d.values())
            filas.append((CLASES[a], fila([i for v in ver for i in (v[::2] if a == "M" else v)], 2)))
    der = [i for i in (grande(etnia, ["ENCYC/UNIT", "ENCYC2/UNIT"]), grande(etnia, ["IMAGE"])) if i]
    der = [i.resize((620, i.height * 620 // i.width), Image.LANCZOS) for i in der]
    an = max(f.width for _, f in filas) + 20
    al = max(40 + sum(f.height + 26 for _, f in filas), 40 + sum(i.height + 10 for i in der))
    t = Image.new("RGBA", (an + 640, al), FONDO)
    d = ImageDraw.Draw(t)
    d.text((10, 8), etnia, LETRA, letra(20))
    y = 36
    for nombre, f in filas:
        d.text((10, y), nombre, LETRA, letra(13))
        t.alpha_composite(f, (10, y + 18))
        y += f.height + 26
    y = 36
    for i in der:
        t.alpha_composite(i, (an, y))
        y += i.height + 10
    return t.convert("RGB")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("etnia", choices=[*ETNIAS, "todas", "fila"])
    p.add_argument("salida", type=pathlib.Path)
    p.add_argument("--reino", type=int, default=2)
    a = p.parse_args()
    if a.etnia == "todas":
        a.salida.mkdir(parents=True, exist_ok=True)
        for e in ETNIAS:
            hoja(e, a.reino).save(a.salida / f"{e}.png")
    elif a.etnia == "fila":
        ims = [cuadros(e, a.reino)["M"]["S"][0] for e in ETNIAS]
        f = fila(ims, 4)
        t = Image.new("RGBA", (f.width + 20, f.height + 40), FONDO)
        t.alpha_composite(f, (10, 10))
        t.convert("RGB").save(a.salida)
    else:
        a.salida.parent.mkdir(parents=True, exist_ok=True)
        hoja(a.etnia, a.reino).save(a.salida)
    print(a.salida)


if __name__ == "__main__":
    main()
