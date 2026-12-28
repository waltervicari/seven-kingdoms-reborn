#!/usr/bin/env python3
"""Genera juego/data/RESOURCE/FNT_LABEL.RES y FNT_LABU.RES, las letras de la función de etiquetas (LabelText).

  herramientas/letras.py                        rehace los dos: el primero con letra itálica y el segundo,
                                                de los carteles y del salón de la fama, con letra derecha
  herramientas/letras.py --ttf OTRA.ttf --salida ARCHIVO.RES
                                                prueba otra; anotá su licencia en docs/LICENCIAS-ARTE.md

Cada letra se guarda una sola vez, en grande (128 px, blanco y negro), con su código Unicode:
el juego la reduce al tamaño que haga falta y suaviza los bordes. Por eso alcanza un archivo
para todos los idiomas y tamaños, y no depende de la codificación de la sesión.

Formato, little-endian:
  "7KLB"  u16 versión  u16 em  u16 alto de mayúscula  u16 alto de minúscula  u16 letras  u16 pares
  letra:  u16 código  u16 avance (1/16 px)  i16 izquierda  i16 arriba  u16 ancho  u16 alto  u32 posición
  par:    u16 primera  u16 segunda  i16 ajuste (1/16 px)
  mapas:  1 bit por píxel, cada fila empieza en un byte nuevo, el bit alto es el de la izquierda
"""
import argparse
import pathlib
import struct
import sys

from PIL import Image, ImageDraw, ImageFont

RAIZ = pathlib.Path(__file__).resolve().parent.parent
RECURSOS = RAIZ / "juego/data/RESOURCE"
TTF = pathlib.Path("/usr/share/fonts/truetype/liberation")
ARCHIVOS = {RECURSOS / "FNT_LABEL.RES": TTF / "LiberationSerif-Italic.ttf",
            RECURSOS / "FNT_LABU.RES": TTF / "LiberationSerif-Regular.ttf"}
EM = 128
CODIGOS = [*range(0x20, 0x7F), *range(0xA1, 0xAD), *range(0xAE, 0x180), *range(0x401, 0x45D), 0x45E, 0x45F, 0x490, 0x491,
           0x2013, 0x2014, 0x2018, 0x2019, 0x201A, 0x201C, 0x201D, 0x201E, 0x2026, 0x20AC, 0x2116]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--ttf", type=pathlib.Path)
    p.add_argument("--salida", type=pathlib.Path)
    a = p.parse_args()
    if bool(a.ttf) != bool(a.salida):
        p.error("--ttf y --salida van juntos")
    for salida, ttf in ({a.salida: a.ttf} if a.ttf else ARCHIVOS).items():
        generar(ttf, salida)


def generar(ttf, salida):
    fuente = ImageFont.truetype(str(ttf), EM, layout_engine=ImageFont.Layout.BASIC)
    m = 64  # margen: las itálicas se salen de su avance por los dos lados
    alto, base = EM * 2 + m, EM + m // 2

    def dibujar(c):
        im = Image.new("L", (int(fuente.getlength(c)) + 2 * m, alto), 0)
        ImageDraw.Draw(im).text((m, base), c, font=fuente, fill=255, anchor="ls")
        return im.point(lambda v: 255 if v >= 128 else 0)

    # un carácter que no está en la tipografía se dibuja igual que uno que seguro no existe
    vacio = dibujar("\uFFFE").tobytes()
    letras, mapas, faltan = [], bytearray(), []
    for cod in CODIGOS:
        im = dibujar(chr(cod))
        if cod != 0x20 and im.tobytes() == vacio:
            faltan.append(f"U+{cod:04X}")
            continue
        x1, y1, x2, y2 = im.getbbox() or (m, base, m, base)
        letras.append((cod, round(fuente.getlength(chr(cod)) * 16), x1 - m, base - y1, x2 - x1, y2 - y1, len(mapas)))
        if x2 > x1:
            mapas += im.crop((x1, y1, x2, y2)).convert("1", dither=Image.Dither.NONE).tobytes()
    if faltan:
        sys.exit(f"la tipografía no trae: {' '.join(faltan)}")

    solo = {c: fuente.getlength(chr(c)) for c in CODIGOS}
    abc = [c for c in CODIGOS if chr(c).isalpha()]
    pares = []
    for x in abc:
        for y in abc:
            k = round((fuente.getlength(chr(x) + chr(y)) - solo[x] - solo[y]) * 16)
            if k:
                pares.append((x, y, k))

    def altura(c):
        caja = dibujar(c).getbbox()
        return base - caja[1]

    with open(salida, "wb") as f:
        f.write(struct.pack("<4s6H", b"7KLB", 1, EM, altura("H"), altura("x"), len(letras), len(pares)))
        for l in letras:
            f.write(struct.pack("<2H2h2HI", *l))
        for k in pares:
            f.write(struct.pack("<2Hh", *k))
        f.write(mapas)
    print(f"{salida}: {len(letras)} letras, {len(pares)} pares, {salida.stat().st_size // 1024} KB, "
          f"mayúscula {altura('H')}, minúscula {altura('x')} de {EM}")


if __name__ == "__main__":
    main()
