#!/usr/bin/env python3
# letras_copyright.py - la letra del copyright del menú principal, sacada de la imagen original.
# Python 3 estándar. Licencia: GPL-2.0-or-later (misma que el juego). Las letras derivan de la imagen: GPL-2.0.
"""
"Copyright 1997/98 Trevor Chan & Enlight Software" estaba pintado en M_MAIN (I_IF.RES), con una letra que no
está en ninguna fuente del juego ni en las libres que usa LabelText. Este script recorta de la imagen original
(etiqueta original-2.15.7) una muestra de cada letra, con su borde y su sombra, y arma FNT_COPY.RES con el formato
de las demás fuentes (src/OFONT.cpp). Sólo tiene las 25 letras de esa frase: si una traducción usa otra, el juego
la escribe con LabelText (put_copyright, OGAMMAIN.cpp).

  letras_copyright.py rearmar     escribe juego/data/RESOURCE/FNT_COPY.RES
  letras_copyright.py comprobar   que esté al día, y que la frase salga con cada letra en el píxel original
"""
import argparse
import struct
import sys

import empaquetar as emp

SALIDA = emp.DATOS / "RESOURCE" / "FNT_COPY.RES"
FRASE = "Copyright 1997/98 Trevor Chan & Enlight Software"
# Dónde empieza cada letra en la imagen original (el primer píxel dorado), con espacios incluidos
LUGARES = [171, 183, 192, 205, 216, 224, 226, 240, 253, 0, 268, 272, 283, 294, 305, 314, 327, 0, 346, 356, 364, 373, 382,
           392, 0, 408, 420, 432, 444, 0, 462, 0, 486, 497, 509, 514, 516, 530, 543, 0, 555, 568, 575, 587, 592, 609, 621, 629]
CAJA = (160, 543, 648, 578)             # x1, y1, x2, y2 (sin incluir): el renglón, con la sombra

# letra: (x1, x2 de la mancha dorada de donde se toma, desde qué x y hasta cuál si está pegada a otra,
#         lugar libre a la izquierda, avance)
LETRAS = {
    "C": (408, 421, None, 2, 13), "o": (382, 391, None, 1, 10), "p": (192, 204, None, 0, 13),
    "y": (205, 225, (205, 216), 0, 10), "r": (392, 401, None, 1, 8), "i": (514, 518, None, 1, 4),
    "g": (516, 531, None, -1, 12), "h": (530, 540, None, 1, 12), "t": (543, 550, None, 2, 7),
    "1": (268, 273, None, 3, 6), "9": (283, 294, None, 1, 11), "7": (294, 306, None, 1, 12),
    "/": (305, 316, None, 0, 8), "8": (327, 337, None, 3, 13), "T": (346, 360, None, 2, 11),
    "e": (629, 636, None, 1, 9), "v": (364, 382, (373, 382), 1, 9), "a": (432, 443, None, 1, 12),
    "n": (444, 454, None, 1, 12), "&": (462, 479, None, 0, 16), "E": (486, 497, None, 1, 11),
    "l": (509, 514, None, 1, 5), "S": (555, 567, None, 0, 12), "f": (575, 592, None, -2, 8),
    "w": (587, 609, (592, 609), 0, 16),
}
PUNTO_DE_LA_I = (517, 545, 523, 552)
MARGEN = 4                              # columnas libres a la izquierda del mapa: la f empieza antes de su lugar
ALTO = 35                               # del renglón, con la sombra de la g
NEGRO = 145                             # (16, 16, 16): el color más repetido de la sombra


def leer():
    r = emp.Indexado(emp.original("RESOURCE/I_IF.RES"))
    w, _, pix, _ = emp.leer_imagen(r.datos[r.nombres.index("M_MAIN")])
    pal = emp.original("RESOURCE/PAL_STD.RES")[8:]
    x1, y1, x2, y2 = CAJA
    return {(x, y): (pix[y * w + x], tuple(pal[3 * pix[y * w + x]:3 * pix[y * w + x] + 3]))
            for y in range(y1, y2) for x in range(x1, x2)}


def manchas(oro):
    """Grupos de píxeles dorados que se tocan: {(x mínimo, x máximo): píxeles}."""
    falta, res = set(oro), {}
    while falta:
        pila, c = [falta.pop()], set()
        while pila:
            x, y = p = pila.pop()
            c.add(p)
            for q in [(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)]:
                if q in falta:
                    falta.remove(q)
                    pila.append(q)
        if len(c) >= 10:
            res[min(x for x, _ in c), max(x for x, _ in c)] = c
    return res


def cerca(p, m, radio=1, dx=0, dy=0):
    return any((p[0] - dx + i, p[1] - dy + j) in m for i in range(-radio, radio + 1) for j in range(-radio, radio + 1)
               if i * i + j * j <= radio * radio + 1)


def recortar(img, oro, grupos, letra):
    """{(columna desde el lugar de la letra, fila): color}"""
    x1, x2, corte, izquierda, _ = LETRAS[letra]
    m = {p for p in grupos[x1, x2] if not corte or corte[0] <= p[0] <= corte[1]}
    if letra == "i":
        a, b, c, d = PUNTO_DE_LA_I
        m |= {p for p in oro if a <= p[0] < c and b <= p[1] < d}
    ajeno, lugar, res = oro - m, min(x for x, _ in m) - izquierda, {}
    for p, (color, (r, g, b)) in img.items():
        amarillo = (r + g) / 2 - b
        if p in m or (cerca(p, m) and not cerca(p, ajeno) and amarillo >= 20):
            pass                                                        # la letra y su borde suavizado
        elif not cerca(p, m, 3, 2, 2) or p[0] <= min((x for x, y in m if y == p[1]), default=0):
            continue                                                    # ni letra ni sombra, que cae abajo a la derecha
        elif p in ajeno or (amarillo >= 20 and cerca(p, ajeno)):        # ahí el original tiene otra letra
            if not cerca(p, m, 1, 2, 2):
                continue
            color = NEGRO
        res[p[0] - lugar, p[1] - CAJA[1]] = color
    return res


def armar():
    img = leer()
    oro = {p for p, (_, (r, g, b)) in img.items() if (r - b >= 75 and r >= 95) or (r > 230 and g > 200)}
    grupos = manchas(oro)
    primero, ultimo = min(map(ord, LETRAS)), max(map(ord, LETRAS))
    cab, mapas = bytearray(), bytearray()
    for cod in range(primero, ultimo + 1):
        if chr(cod) not in LETRAS:
            cab += struct.pack("<bBBI", 0, 0, 0, 0)
            continue
        dibujo = recortar(img, oro, grupos, chr(cod))
        ancho, y1, y2 = max(x for x, _ in dibujo) + MARGEN + 1, min(y for _, y in dibujo), max(y for _, y in dibujo)
        assert min(x for x, _ in dibujo) >= -MARGEN and y2 < ALTO, chr(cod)
        cab += struct.pack("<bBBI", y1, LETRAS[chr(cod)][4], y2 - y1 + 1, len(mapas))
        mapas += struct.pack("<2H", ancho, y2 - y1 + 1)
        mapas += bytes(dibujo.get((x - MARGEN, y), emp.TRANSPARENTE) for y in range(y1, y2 + 1) for x in range(ancho))
    return struct.pack("<5H", max(a[4] for a in LETRAS.values()), ALTO, ALTO, primero, ultimo) + bytes(cab + mapas)


def comprobar():
    mal = []
    if not SALIDA.exists() or SALIDA.read_bytes() != armar():
        mal.append("no está al día: corré `letras_copyright.py rearmar`")
    x = LUGARES[0] - LETRAS["C"][3]
    for letra, lugar in zip(FRASE, LUGARES):
        if letra == " ":
            x += LETRAS["t"][4]                 # Font usa la t para el espacio
            continue
        if x + LETRAS[letra][3] != lugar:
            mal.append(f"{letra} empieza en {x + LETRAS[letra][3]} y en la imagen en {lugar}")
        x += LETRAS[letra][4]
    return mal


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("orden", choices=["rearmar", "comprobar"])
    if p.parse_args().orden == "rearmar":
        SALIDA.write_bytes(armar())
    mal = comprobar()
    print(f"{SALIDA.name}: " + ("; ".join(mal) or "bien"))
    sys.exit(bool(mal))


if __name__ == "__main__":
    main()
