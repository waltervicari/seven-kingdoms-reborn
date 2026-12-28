#!/usr/bin/env python3
"""Las seis espadas y las placas oscuras de los menús, recortadas de lo que salió de ComfyUI (arte/menus/comfy/, y ahí la receta). De cada espada, la imagen con su
sombra y su relieve con el halo en el azul, como las pide sombreadores/espada.gdshader. Sólo usa Pillow. GPL-3.0-or-later. Parte de 7k-moderno."""
import pathlib
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter

RAIZ = pathlib.Path(__file__).resolve().parents[2]
DE, A = RAIZ / "arte/menus/comfy", RAIZ / "frente3d/arte/menus"
G = ImageFilter.GaussianBlur
EJES = (37, 91, 148.5, 204, 260, 317)      # la altura de cada hoja en SWRD-1, de 295 x 344 puntos
TRECHOS = ((8, 65), (66, 115), (119, 178), (186, 221), (222, 288), (293, 336))      # de dónde a dónde va cada una, para no llevarse a la vecina
P = 3.6                                    # píxeles por punto


def recorte(s):
    """Lo que no es el gris del fondo, y nunca menos que la silueta de 1997."""
    lado = Image.new("RGB", (s.width + 8, s.height + 8), s.getpixel((3, 3)))
    lado.paste(s.filter(ImageFilter.MedianFilter(3)), (4, 4))
    ImageDraw.floodfill(lado, (0, 0), (255, 0, 255), thresh=14)
    r, g, b = ImageChops.difference(lado, Image.new("RGB", lado.size, (255, 0, 255))).split()
    m = ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v else 0).crop((4, 4, 4 + s.width, 4 + s.height))
    fijo = Image.open(DE / "silueta.webp").convert("L").resize(s.size, 1).filter(ImageFilter.MinFilter(9)).point(lambda v: 255 if v > 128 else 0)
    return ImageChops.lighter(m, fijo).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.MinFilter(3))


def corrida(i, x, y, nada=0):
    o = Image.new(i.mode, i.size, nada)
    o.paste(i, (x, y))
    return o


def espadas():
    s = Image.open(DE / "espadas.webp").convert("RGB")
    m = recorte(s)
    k = s.width / 295
    for n, eje in enumerate(EJES, 1):
        caja = [round(v * k) for v in (0, eje - 36, 295, eje + 36)]
        solo = Image.new("L", s.size, 0)                         # las vecinas entran en la misma caja: sólo la suya
        alto = [round(v * k) for v in TRECHOS[n - 1]]
        solo.paste(m.crop((0, alto[0], s.width, alto[1])), (0, alto[0]))
        w, h = round(295 * P), round(72 * P)
        c = s.crop(caja).resize((w, h), 1).filter(ImageFilter.UnsharpMask(1.5, 70, 2))
        a = solo.crop(caja).resize((w, h), 1).filter(G(.7))
        som = ImageChops.lighter(corrida(a, 5, 8).filter(G(6)).point(lambda v: int(v * .72)), corrida(a, 2, 3).filter(G(2)).point(lambda v: int(v * .55)))
        negro = Image.new("RGB", (w, h))
        fin = Image.composite(c, negro, a.filter(ImageFilter.MaxFilter(3)))
        fin.putalpha(ImageChops.lighter(a, som))
        fin.save(A / f"espada{n}.webp", quality=92, method=6)
        # el relieve: abombado hacia el medio, con el detalle de lo dibujado; x hacia la derecha, y hacia arriba
        bulto = Image.blend(a.filter(G(11)), a.filter(G(4)), .4)
        bulto = Image.blend(bulto, c.convert("L").filter(G(1.5)), .22)
        x = ImageChops.subtract(corrida(bulto, -2, 0), corrida(bulto, 2, 0), .55, 128)
        y = ImageChops.subtract(corrida(bulto, 0, 2), corrida(bulto, 0, -2), .55, 128)
        x, y = (Image.composite(ImageChops.invert(v), Image.new("L", (w, h), 128), a).filter(G(.8)) for v in (x, y))
        Image.merge("RGB", (x, y, a.filter(G(2 * P)))).save(A / f"espada{n}_normal.webp", quality=95, method=6)


def placas():
    p = Image.open(DE / "placa.webp").convert("RGB").crop((18, 18, 1326, 356)).resize((556, 142), 1)
    p = ImageEnhance.Brightness(ImageEnhance.Color(p).enhance(.35)).enhance(1.35)
    for hundida in (False, True):
        q = p
        if hundida:
            hueco = Image.new("L", p.size, 255)
            ImageDraw.Draw(hueco).rectangle((16, 16, p.width - 8, p.height - 8), fill=0)
            q = Image.composite(ImageEnhance.Brightness(p).enhance(.35), ImageEnhance.Brightness(p).enhance(.78), hueco.filter(G(7)).point(lambda v: int(v * .8)))
        a = Image.new("L", (580, 162), 0)
        ImageDraw.Draw(a).rounded_rectangle((12, 8, 567, 149), 5, fill=255)
        som = corrida(a, 3, 5).filter(G(3)).point(lambda v: int(v * (.35 if hundida else .75)))
        o = Image.new("RGB", a.size)
        o.paste(q, (12, 8))
        o.putalpha(ImageChops.lighter(a.filter(G(.6)), som))
        o.save(A / f"placa_oscura{'_hundida' if hundida else ''}.webp", quality=92, method=6)


espadas()
placas()
