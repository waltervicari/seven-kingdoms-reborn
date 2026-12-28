#!/usr/bin/env python3
# alinear_fuentes.py - pone las letras con tilde, diéresis, etc. en el mismo renglón que las demás, y corrige las mal dibujadas.
# Python 3 estándar, sin bibliotecas. Licencia: GPL-2.0-or-later (misma que el juego).
"""
En las fuentes originales, muchas letras con acento están 1 o 2 píxeles más arriba o más abajo que la
misma letra sin acento. Es un dato de la fuente (la altura a la que se dibuja cada letra), no del código.
Otras están mal dibujadas: la diéresis inclinada de FNT_STD, º, ª y ° en varias, y las de FNT_MID (I-29).
Este script parte siempre del ORIGINAL (se lee de git, etiqueta original-2.15.7), corrige esas letras y no
toca ninguna otra. El inglés, que sólo usa ASCII, queda idéntico, menos b, d, s, x y z en FNT_MID: esa fuente
escribe los números del panel y, con letras, sólo la fecha de la barra, así que en inglés cambia nada más «Feb».

  alinear_fuentes.py rearmar       escribe las fuentes corregidas en juego/data/RESOURCE
  alinear_fuentes.py comprobar     que juego/data esté al día, que lo demás sea el original, que nada se salga
                                   del alto de la fuente y que cada letra apoye donde su letra sin acento

Formato de FNT_*.RES (src/OFONT.cpp): 5 x u16 (ancho y alto máximos, alto del renglón, primer y último
carácter); por carácter {i8 dy, u8 ancho, u8 alto, u32 posición}; y los mapas {u16 ancho, u16 alto, píxeles}.
"""
import argparse
import struct
import sys
import unicodedata

from empaquetar import DATOS, TRANSPARENTE, original

LATIN = "cp1252"
ESPERANTO = "iso8859-3"

# fuente: (codificación, {píxeles que baja (+) o sube (-): letras})
MOVER = {
    "FNT_STD.RES": (LATIN, {-2: "àáâãäåæèéêëìíîïðñòóôõöœßùúûüšÆØŒÐÞ¿¡", -1: "Çø…", -4: "°"}),
    "FNT_MID.RES": (LATIN, {-1: "ÀÁÂÃÄÅÈÉÊËÌÍÎÏÐÑÒÓÔÕÖØÙ¿", 1: "Ç", 2: "ª°", 3: "º"}),
    "FNT_SMAL.RES": (LATIN, {1: "ÌÍÎÏÑÒÓÔÕÖØÙÚÛÜÝàáâãäåæçèéêëìíîï", -1: "ýÿ", 2: "ºª", -2: "°"}),
    "FNT_CASA.RES": (LATIN, {1: "òóôõöøùúûü", 4: "º"}),
    "FNT_SAN.RES": (LATIN, {}),
    "FNT_NEWS.RES": (LATIN, {1: "º"}),
    "FNT_MID_88593.RES": (ESPERANTO, {}),
    "FNT_SAN_88593.RES": (ESPERANTO, {-1: "ĤİĞĴŻĥÀÁÂĊĈÈÉÊÌÍÎÑÒÓÔĠĜÙÚÛŬŜ"}),
    "FNT_NEWS_88593.RES": (ESPERANTO, {-1: "ĤİĞĴŻĥÀÁÂĊĈÈÉÊÌÍÎÑÒÓÔĠĜÙÚÛŬŜ"}),
}

# En FNT_STD las mayúsculas con acento también están 2 píxeles abajo, pero ya empiezan en la fila 0: si
# subieran, el acento se dibujaría fuera del renglón y quedaría pintado al desplazar un texto. Se les quita
# una fila repetida del cuerpo (que empieza en la fila 4) y, si el acento es de tres filas, una del acento.
# La Ï trae además una fila 0 con dos puntos sueltos en las esquinas.
ACHICAR = {"FNT_STD.RES": (LATIN, {1: "ÀÁÂÈÉÊÌÍÎÒÓÔÙÚÛÝ", 2: "ÅŠ", 0: "Ï", None: "ÄÃËÑÖÕÜŸ"})}
CUERPO = 4
FILA_SI_NO_HAY_REPETIDA = 6             # la Š no tiene dos filas iguales

# La diéresis de FNT_STD tiene la fila de arriba corrida un píxel a la derecha: de lejos parece un acento doble (Kőnig).
# Las dos filas quedan iguales a la que cae sobre el centro de la letra: 1 = la de abajo, 0 = la de arriba.
ENDEREZAR = {"FNT_STD.RES": (LATIN, {1: "äëïöüÄËÏÖÜŸ", 0: "ÿ"})}

# Dibujadas de nuevo: (alto a que empieza, píxeles por fila). En FNT_SAN la º era un rombo macizo. En FNT_CASA la ª era una
# mancha de 4 píxeles y ° una o minúscula apoyada en el renglón; lleva el dibujo de la º. La ª de FNT_STD medía 16 x 15 y
# tenía basura en la última fila. Las tres empiezan a la altura de los números.
_, O, L = TRANSPARENTE, 0x71, 0x5f                              # trazo y luz de FNT_SAN
DIBUJAR = {
    "FNT_SAN.RES": (LATIN, {
        "º": (2, [(_, O, O, O, _, _),
                  (O, O, L, O, O, _),
                  (O, O, L, O, O, L),
                  (O, O, L, O, O, L),
                  (_, O, O, O, L, L),
                  (_, _, L, L, L, _)])}),
    "FNT_CASA.RES": (LATIN, {
        "ª": (5, [(_, 0x9d, 0x9d, 0x9d, _, _, _),
                  (0x9d, 0x91, 0x92, 0x00, 0xbd, 0x9d, _),
                  (_, 0x9d, 0x9d, 0x92, 0x00, 0x7f, _),
                  (0x9d, 0xbd, 0x92, 0x92, 0x00, 0x7f, _),
                  (0x9d, 0x00, 0xbd, 0x9d, 0x00, 0x7f, _),
                  (0x9d, 0x92, 0x00, 0x92, 0x00, 0xbd, 0x7f),
                  (_, 0x7f, 0x7f, 0x7f, 0x7f, 0x7f, _)]),
        "°": (5, [(_, _, 0x9d, 0x9d, 0x9d, 0x9d, _, _),
                  (_, 0x9d, 0xbe, 0x92, 0x71, 0x96, 0x7f, _),
                  (0x9d, 0xbd, 0x00, 0xbd, 0xbd, 0x00, 0xbd, 0x7f),
                  (0x9d, 0xbd, 0x00, 0x7f, 0x9d, 0x92, 0xdf, 0x7f),
                  (0x9d, 0xbd, 0xdb, 0xbd, 0x9d, 0x91, 0xbf, 0x7f),
                  (_, 0x9d, 0xbd, 0x72, 0x94, 0xdf, 0x7f, _),
                  (_, _, _, 0x7f, 0x7f, 0x7f, _, _)])}),
    "FNT_STD.RES": (LATIN, {
        "ª": (1, [(_, 0, 0, 0, _),
                  (_, _, _, 0, _),
                  (_, 0, 0, 0, _),
                  (0, _, _, 0, _),
                  (0, 0, 0, 0, _)])}),
}


def tinta(fila, *renglones):
    """Un dibujo de FNT_MID: '#' es negro. La luz blanca va abajo y a la derecha de lo negro, como en toda la fuente."""
    ancho = len(renglones[0])
    negro = {(x, y) for y, l in enumerate(renglones) for x, v in enumerate(l) if v == "#"}
    return fila, [tuple(0 if (x, y) in negro else LUZ if (x - 1, y - 1) in negro else TRANSPARENTE for x in range(ancho))
                  for y in range(len(renglones) + 1)]


# En FNT_MID la panza de la b y la d no llegaba al renglón («Feb» parecía «Fet»), la s y la z eran manchas, la × tenía
# píxeles verdes y el punto de ¡ medía cuatro píxeles.
LUZ = 0x5f
DIBUJAR["FNT_MID.RES"] = (LATIN, {
    "b": tinta(2, "##......", ".###....", ".##.....", ".##.....", ".##.....", ".##.....",
               ".#####..", ".##..##.", ".##..##.", ".##..##.", ".#####.."),
    "d": tinta(2, "...##...", "....##..", "....##..", "....##..", "....##..", "....##..",
               ".#####..", "##..##..", "##..##..", "##..##..", ".######."),
    "s": tinta(8, ".####..", "##.....", ".####..", "...##..", "#####.."),
    "x": tinta(8, "##..##.", ".####..", "..##...", ".####..", "##..##."),
    "z": tinta(8, "#####.", "...##.", "..##..", ".##...", "#####."),
    "×": tinta(5, "##.....##..", ".##...##...", "..##.##....", "...###.....", "..##.##....", ".##...##...", "##.....##.."),
    "¡": tinta(3, ".##..", ".##..", ".....", ".....", ".##..", ".##..", ".##..", ".###.", "####.", "##..."),
})

# En FNT_MID las letras con acento no se armaban con la letra sola: la ä de «März» era un bloque negro y la é parecía una ó.
# Acá sí. {letra sola: {acento, y cuántas columnas se corre: letra que sale}}; sin la fila de luz entre acento y letra se pegan.
ACENTOS = {
    "`": ("##...", "###..", "..##."),
    "´": ("...##", "..###", ".##.."),
    "^": ("..##..", ".####.", "##..##"),
    "~": ("", ".##..#", "#..##."),
    "¨": ("", "##.##", "##.##"),
    "°": (".###.", "##.##", ".###."),
}
FILA_DEL_ACENTO = 3
COMPONER = {"FNT_MID.RES": (LATIN, {
    "a": {"à": ("`", 1), "á": ("´", 1), "â": ("^", 1), "ã": ("~", 1), "ä": ("¨", 1), "å": ("°", 1)},
    "e": {"è": ("`", 1), "é": ("´", 0), "ê": ("^", 0), "ë": ("¨", 0)},
    "n": {"ñ": ("~", 0)},
    "o": {"õ": ("~", 0)}})}

# Las demás diéresis de FNT_MID eran una raya («ü» parecía «ū»): {letra: (fila de los puntos, cuántas filas miden, fila en
# que empieza la letra, columna de cada punto)}, contadas antes de `MOVER`.
PUNTOS = {
    "FNT_MID.RES": (LATIN, {
        "ï": (3, 2, 6, 0, 4), "ö": (3, 2, 7, 1, 4), "ü": (3, 2, 7, 1, 5), "ÿ": (3, 2, 7, 2, 5), "Ÿ": (0, 2, 3, 2, 5),
        "Ä": (2, 2, 5, 2, 5), "Ë": (2, 2, 5, 2, 5), "Ï": (2, 2, 5, 0, 3), "Ö": (2, 2, 5, 2, 5), "Ü": (1, 2, 4, 2, 5)}),
    "FNT_MID_88593.RES": (ESPERANTO, {
        "ä": (5, 1, 7, 0, 3), "ë": (5, 1, 7, 0, 4), "ï": (5, 1, 7, 0, 3), "ö": (5, 1, 7, 0, 4), "ü": (5, 1, 7, 0, 4),
        "Ë": (2, 1, 4, 1, 4), "Ï": (2, 1, 4, 0, 3), "Ü": (2, 1, 4, 2, 5)}),
}


class Fuente:
    def __init__(self, d):
        self.d = d
        self.cab = struct.unpack_from("<5H", d, 0)
        self.alto_max, self.primero = self.cab[1], self.cab[3]
        self.n = self.cab[4] - self.cab[3] + 1
        self.base = 10 + 7 * self.n
        self.letras = [list(struct.unpack_from("<bBBI", d, 10 + 7 * i)) for i in range(self.n)]

    def filas(self, cod):
        """{fila de la pantalla: píxeles} de una letra."""
        dy, _, _, pos = self.letras[cod - self.primero]
        w, h = struct.unpack_from("<2H", self.d, self.base + pos)
        p = self.base + pos + 4
        return {dy + r: self.d[p + r * w:p + (r + 1) * w] for r in range(h)}

    def fondo(self, cod):
        return max(r for r, f in self.filas(cod).items() if any(v != TRANSPARENTE for v in f))


def mover(f, cod, dy):
    f.letras[cod - f.primero][0] += dy
    return f


def achicar(f, cambios):
    """Rehace el archivo con menos filas en esas letras. cambios: {código: filas que se quitan}."""
    letras, mapas = [], bytearray()
    for i, (dy, w, h, pos) in enumerate(f.letras):
        if pos != sum(4 + a[1] * a[2] for a in f.letras[:i]):
            raise SystemExit("los mapas de esta fuente no están uno detrás del otro")
        filas = f.filas(f.primero + i)
        for r in cambios.get(f.primero + i, ()):
            del filas[r]
        if f.primero + i in cambios:
            dy = 0
        letras.append(struct.pack("<bBBI", dy, w, len(filas), len(mapas)))
        mapas += struct.pack("<2H", w, len(filas)) + b"".join(filas[r] for r in sorted(filas))
    return Fuente(f.d[:10] + b"".join(letras) + bytes(mapas))


def redibujar(f, nuevas):
    """Rehace el archivo con otro dibujo en esas letras. nuevas: {código: (dy, [píxeles de cada fila])}."""
    letras, mapas = [], bytearray()
    for i, (dy, w, _, _) in enumerate(f.letras):
        filas = [v for _, v in sorted(f.filas(f.primero + i).items())]
        if f.primero + i in nuevas:
            dy, filas = nuevas[f.primero + i]
            w = len(filas[0])
        letras.append(struct.pack("<bBBI", dy, w, len(filas), len(mapas)))
        mapas += struct.pack("<2H", w, len(filas)) + b"".join(map(bytes, filas))
    return Fuente(f.d[:10] + b"".join(letras) + bytes(mapas))


def encima(f, c, desde, acento, fila, columna):
    """La letra `c` desde esa fila, con un acento dibujado encima: (dy, píxeles por fila) para `redibujar`."""
    letra = {y: list(v) for y, v in f.filas(c).items() if y >= desde}
    ancho = max(len(next(iter(letra.values()))), columna + max(map(len, acento)) + 1)       # 1 = la luz
    letra = {y: v + [TRANSPARENTE] * (ancho - len(v)) for y, v in letra.items()}
    renglones = [("." * columna + l).ljust(ancho, ".") for l in acento]
    for y, v in enumerate(tinta(fila, *renglones)[1], fila):
        abajo = letra.setdefault(y, [TRANSPARENTE] * ancho)
        letra[y] = [a if a != TRANSPARENTE else b for a, b in zip(abajo, v)]
    y1, y2 = min(letra), max(letra)
    return y1, [tuple(letra.get(y, [TRANSPARENTE] * ancho)) for y in range(y1, y2 + 1)]


def corregir(nombre):
    f = Fuente(original(f"RESOURCE/{nombre}"))
    if nombre in ACHICAR:
        cod, grupos = ACHICAR[nombre]
        cambios = {}
        for acento, letras in grupos.items():
            for c in letras.encode(cod):
                filas = f.filas(c)
                igual = [r for r in range(CUERPO, max(filas)) if filas[r] == filas[r + 1]]
                cambios[c] = [igual[0] if igual else FILA_SI_NO_HAY_REPETIDA] + ([acento] if acento is not None else [])
        f = achicar(f, cambios)
    nuevas = {}
    cod, grupos = ENDEREZAR.get(nombre, (LATIN, {}))
    for buena, letras in grupos.items():
        for c in letras.encode(cod):
            filas = [v for _, v in sorted(f.filas(c).items())]
            nuevas[c] = (f.letras[c - f.primero][0], [filas[buena]] * 2 + filas[2:])
    cod, dibujos = DIBUJAR.get(nombre, (LATIN, {}))
    nuevas.update({letra.encode(cod)[0]: d for letra, d in dibujos.items()})
    cod, grupos = PUNTOS.get(nombre, (LATIN, {}))
    for letra, (fila, alto, cuerpo, izquierda, derecha) in grupos.items():
        c = letra.encode(cod)[0]
        nuevas[c] = encima(f, c, cuerpo, ["##".ljust(derecha - izquierda, ".") + "##"] * alto, fila, izquierda)
    if nuevas:
        f = redibujar(f, nuevas)
    cod, grupos = COMPONER.get(nombre, (LATIN, {}))
    nuevas = {letra.encode(cod)[0]: encima(f, ord(sola), 0, ACENTOS[acento], FILA_DEL_ACENTO, columna)
              for sola, letras in grupos.items() for letra, (acento, columna) in letras.items()}
    if nuevas:
        f = redibujar(f, nuevas)
    cod, grupos = MOVER[nombre]
    for dy, letras in grupos.items():
        for c in letras.encode(cod):
            mover(f, c, dy)
    return f.d[:10] + b"".join(struct.pack("<bBBI", *x) for x in f.letras) + f.d[f.base:]


def comprobar(nombre):
    mal = []
    antes, bien = Fuente(original(f"RESOURCE/{nombre}")), Fuente(corregir(nombre))
    if (DATOS / "RESOURCE" / nombre).read_bytes() != bien.d:
        mal.append("no está al día: corré `alinear_fuentes.py rearmar`")
    if bien.cab != antes.cab:
        mal.append("cambió la cabecera")
    codif = MOVER[nombre][0]
    tocadas = {c for g in (MOVER, ACHICAR, ENDEREZAR) for s in g.get(nombre, (0, {}))[1].values() for c in s.encode(codif)}
    tocadas |= {c.encode(codif)[0] for g in (DIBUJAR, PUNTOS) for c in g.get(nombre, (0, {}))[1]}
    tocadas |= {c.encode(codif)[0] for letras in COMPONER.get(nombre, (0, {}))[1].values() for c in letras}
    for c in range(bien.primero, bien.primero + bien.n):
        if not bien.letras[c - bien.primero][1]:
            continue                    # letra que la fuente no tiene
        filas = bien.filas(c)
        letra = bytes([c]).decode(codif, "replace")
        if c not in tocadas and filas != antes.filas(c):
            mal.append(f"{letra} cambió y no está en la lista")
        if c in tocadas and (min(filas) < 0 or max(filas) >= bien.alto_max):
            mal.append(f"{letra} se sale del alto de la fuente")
        sola = unicodedata.normalize("NFD", letra)
        if c in tocadas and len(sola) == 2 and sola[1] != "\u0327" and bien.fondo(c) != bien.fondo(ord(sola[0])):
            mal.append(f"{letra} no apoya donde la {sola[0]}")
    return mal


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("orden", choices=["rearmar", "comprobar"])
    orden = p.parse_args().orden
    fallas = 0
    for nombre in MOVER:
        if orden == "rearmar":
            (DATOS / "RESOURCE" / nombre).write_bytes(corregir(nombre))
        mal = comprobar(nombre)
        fallas += len(mal)
        print(f"{nombre}: " + ("; ".join(mal) or "bien"))
    sys.exit(1 if fallas else 0)


if __name__ == "__main__":
    main()
