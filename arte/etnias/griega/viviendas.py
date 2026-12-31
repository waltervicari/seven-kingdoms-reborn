"""Las casas del pueblo griego y lo que hay alrededor.

En los dibujos del juego (GR-1-1 a GR-3-4) todas son lo mismo: cal blanca y un anillo de teja a rayas, tostada y naranja, alrededor de un patio abierto; las
de dos plantas, más anchas, con dos puertas y un árbol adentro; las de tres, con un faldón a media altura y una fila de ventanas con marco. Acá cada una
cambia la planta, que es lo que se ve desde arriba: anillo cerrado, U con su portiquito, L con la parra, frente de columnas, galería alta, torre de campo.
El color del reino, donde lo lleva la sede: el triángulo del frontón, los remates de las puntas y la fila de cuadros de abajo del alero; y un paño.

Frente al sur (-Y), centro de la base en el origen, un 11 % más grandes de lo que quedan (etnia.ESCALA). De alero a alero, hasta 1,16 x 1,16; la alta, 1,38.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import math  # noqa: E402

import casas as C  # noqa: E402
import malla  # noqa: E402
import objetos as ob  # noqa: E402
import obra as O  # noqa: E402
import partes as G  # noqa: E402
from malla import ARRIBA, Malla, V, por, uvr  # noqa: E402

ALERO = .085


def caja(w, d, cx=0.0, cy=0.0):
    """Las esquinas de una planta, contra el reloj: el tramo 0 es el frente, 1 el este, 2 el norte y 3 el oeste."""
    return [(cx + x * w / 2, cy + y * d / 2) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


# ---------- una planta ----------
def chica_patio():
    """La de los dibujos 11 a 14: el anillo de teja cerrado, con el patio claro al medio."""
    m = Malla(3311)
    w, d, z, a, p = .93, .92, .50, .265, .46
    G.muros(m, caja(w, d), 0, z, G.BLANCA, {0: [("p", .36, 0, .22, .37)], 1: [("v", .30, .27, .11, .10)], 3: [("v", .50, .27, .11, .10)]})
    G.patio(m, 0, 0, w - 2 * a, d - 2 * a, z)
    G.alas(m, caja(w - a, d - a), a, z, p, True, ALERO, .03, tono=G.SOL, sem=1.1)
    G.tinaja(m, (.10, .12, .03), .22)
    G.al_pie(m, w, d, ((G.banco, (-.30, -.545, 0), .24), (G.anfora, (.36, -.54, 0), .17)))
    return C.cerrar(m, 1.0, .012)


def chica_portico():
    """La U abierta al sur: adelante, una tapia y la entrada con dos columnas y su frontón, como los portiquitos de la sede. Lleva el color del reino."""
    m = Malla(3312)
    w, d, z, a, p, cy = .93, .84, .50, .27, .46, .075
    x, s, n = w / 2, cy - d / 2, cy + d / 2
    G.muros(m, [(-x, s), (-x + a, s), (-x + a, n - a), (x - a, n - a), (x - a, s), (x, s), (x, n), (-x, n)], 0, z, G.BLANCA,
            {2: [("p", .10, 0, .18, .36)], 5: [("v", .36, .26, .11, .10)]})
    G.muros(m, [(-x + a, s + .02), (x - a, s + .02)], 0, .36, G.BLANCA, {0: [("p", .10, 0, .20, .34)]}, zocalo=0, cerrado=False)
    m.cara([(-x + a, s + .02, .36), (x - a, s + .02, .36), (x - a, s + .08, .36), (-x + a, s + .08, .36)], [uvr("cal", *q) for q in ((0, .1), (.4, .1), (.4, .16), (0, .16))], ARRIBA, G.BLANCA)
    G.muros(m, [(x - a, s + .08), (-x + a, s + .08)], 0, .36, G.SOMBRA, zocalo=0, cerrado=False)
    m.cara([(-x + a, s, .03), (x - a, s, .03), (x - a, n - a, .03), (-x + a, n - a, .03)], [uvr("losas", *q) for q in ((.1, .40), (.5, .40), (.5, .01), (.1, .01))], ARRIBA, (1.15, 1.13, 1.08))
    r = G.alas(m, [(x - a / 2, s), (x - a / 2, n - a / 2), (-x + a / 2, n - a / 2), (-x + a / 2, s)], a, z, p, False, ALERO, .03, tono=G.TOSTADA, sem=2.3)
    for k in (-1, 1):                            # un paño a cada lado de la entrada, contra la cal
        O.colgadura(m, V((k * (x - a / 2 + .01), s - .004, .425)), V((1, 0, 0)), .15, .27, tono=1.15)
    fr = .38                                     # el portiquito
    for k in (-1, 1):
        G.columna(m, (k * (fr / 2 - .035), s - .045, 0), .027, .40, acanalada=True)
    m.bloque((0, s - .02, .015), (fr + .06, .15, .03), "losas", .008, tono=G.LOSA, sin=("z-",))
    G.fronton(m, 0, s - .075, fr, .455, .74, .22, reino=True, tono=G.SOL, sem=4.0)
    for q, k in ((r["cumbrera"][0], .13), (r["cumbrera"][-1], .13)):
        G.acrotera(m, q + V((0, .03, -.01)), k, reino=True, cruzada=False)
    G.arbolito(m, (.05, n - a - .10, .03), .42, .12, G.OLIVA, 3)
    G.al_pie(m, w, d, ((G.anfora, (-.40, s - .06, 0), .18), (G.anfora, (-.32, s - .05, 0), .15), (G.banco, (.35, s - .06, 0), .20)), cy=cy)
    return C.cerrar(m, 2.0, .012)


def chica_parra():
    """La L: dos alas, y en la esquina que queda, el patio con tapia y la parra encima."""
    m = Malla(3313)
    w, d, z, a, p = .96, .94, .48, .34, .46
    x, y = w / 2, d / 2
    G.muros(m, [(-x, -y), (-x + a, -y), (-x + a, y - a), (x, y - a), (x, y), (-x, y)], 0, z, G.CREMA,
            {0: [("v", .11, .24, .11, .11, {"postigo": "izq"})], 1: [("p", .20, 0, .20, .36)], 2: [("v", .34, .22, .12, .12)], 3: [("v", .10, .24, .11, .11)]})
    h = .27                                      # la tapia, con su puerta
    G.muros(m, [(-x + a, -y + .02), (x - .02, -y + .02), (x - .02, y - a)], 0, h, G.CREMA, {0: [("h", .22, 0, .20, h)]}, zocalo=.08, cerrado=False)
    G.muros(m, [(x - .08, y - a), (x - .08, -y + .08), (-x + a, -y + .08)], 0, h, G.SOMBRA, {1: [("h", .14, 0, .20, h)]}, zocalo=0, cerrado=False)
    for q in ([(-x + a, -y + .02), (-x + a + .22, -y + .08)], [(-x + a + .42, -y + .02), (x - .02, -y + .08)], [(x - .08, -y + .08), (x - .02, y - a)]):
        (x0, y0), (x1, y1) = q                   # el lomo de tejas de la tapia
        m.cara([(x0, y0, h), (x1, y0, h), (x1, y1, h), (x0, y1, h)], [uvr("arcilla", *e) for e in ((.1, .1), (.3, .1), (.3, .15), (.1, .15))], ARRIBA, (1, 1, 1))
        G.cobijera(m, [((x0 + x1) / 2, y0, h), ((x0 + x1) / 2, y1, h)] if y1 - y0 > x1 - x0 else [(x0, (y0 + y1) / 2, h), (x1, (y0 + y1) / 2, h)], .046, G.VIEJA)
    m.cara([(-x + a, -y + .03, .025), (x - .03, -y + .03, .025), (x - .03, y - a, .025), (-x + a, y - a, .025)], [uvr("losas", *q) for q in ((.05, .42), (.65, .42), (.65, .01), (.05, .01))], ARRIBA, (1.12, 1.10, 1.05))
    G.parral(m, -x + a + .10, x - .06, -y + .16, y - a - .06, .46, 9)
    G.alas(m, [(x, y - a / 2), (-x + a / 2, y - a / 2), (-x + a / 2, -y)], a, z, p, False, ALERO, .05, tono=G.ROJIZA, sem=3.7)
    G.al_pie(m, w, d, ((G.tinaja, (.40, -.54, 0), .20, {"hundida": .04}), (G.anfora, (-.18, -.54, 0), .16)))
    return C.cerrar(m, 3.0, .012)


def chica_columnas():
    """La sala con el frente abierto y dos columnas entre las paredes, y al lado el depósito, más bajo."""
    m = Malla(3314)
    w, d, z, p, cx = .66, .98, .54, .52, -.13
    x, y, fondo = w / 2, d / 2, .20
    G.muros(m, [(cx - x, -y), (cx - x + .05, -y), (cx - x + .05, -y + fondo), (cx + x - .05, -y + fondo), (cx + x - .05, -y), (cx + x, -y), (cx + x, y), (cx - x, y)], 0, z, G.BLANCA,
            {2: [("p", .17, 0, .22, .40)], 7: [("v", .55, .28, .11, .11)]})
    m.bloque((cx, -y + fondo / 2 - .015, .022), (w + .04, fondo + .07, .044), "losas", .009, tono=G.LOSA, sin=("z-",))
    m.bloque((cx, -y - .085, .011), (w * .7, .09, .022), "losas", .007, tono=por(G.LOSA, .92), sin=("z-",))
    for k in (-1, 1):
        G.columna(m, (cx + k * .105, -y + .045, .044), .032, z - .055 - .044, acanalada=True)
    G.fronton(m, cx, -y, w, z, p, d, tono=G.SOL, sem=5.1, alero=.075, vuela=.05)
    b, zb = .30, .31                             # el depósito, de una sola caída
    G.muros(m, [(cx + x, -y + .24), (cx + x + b, -y + .24), (cx + x + b, y - .04), (cx + x, y - .04)], 0, zb, G.OCRE, {0: [("p", .06, 0, .17, .26, {"hojas": 1})], 1: [("v", .30, .15, .11, .09)]})
    e, y0, y1 = cx + x + b + .06, -y + .19, y + .01
    G.aguada(m, (e, y0, zb - .02), (e, y1, zb - .02), (cx + x, y0, zb + .115), (cx + x, y1, zb + .115), G.VIEJA, sem=6.2, costados=True)
    G.cobijera(m, [(cx + x + .012, y0, zb + .140), (cx + x + .012, y1, zb + .140)], .034, G.VIEJA)
    for yy in (-y + .24, y - .04):               # la punta de pared que sostiene esa caída
        s = -1 if yy < 0 else 1
        m.cara([(cx + x, yy, zb), (cx + x + b, yy, zb), (cx + x, yy, zb + .12)], [uvr("cal", *q) for q in ((1, .3), (1.3, .3), (1, .17))], (0, s, 0), G.OCRE)
    G.al_pie(m, w + b, d, ((G.tinaja, (.36, -.36, 0), .24, {"tapa": True}), (G.anfora, (.24, -.42, 0), .18)), cx=cx + b / 2)
    return C.cerrar(m, 4.0, .012)


# ---------- dos plantas ----------
def media_patio():
    """La de los dibujos 21 a 24: el anillo más ancho y más alto, dos puertas juntas al frente y el árbol del patio asomando por arriba."""
    m = Malla(3315)
    w, d, z, a, p = .92, .92, .80, .255, .46
    G.muros(m, caja(w, d), 0, z, G.CREMA, {0: [("p", .28, 0, .18, .38), ("p", .57, 0, .18, .38), ("v", .12, .56, .12, .13), ("v", .69, .56, .12, .13)],
                                           1: [("v", .18, .56, .12, .13), ("v", .62, .56, .12, .13)], 3: [("v", .40, .56, .12, .13)]})
    for o, dr, L in C.lados(w, d):               # la solera de madera entre los dos pisos
        m.viga(o + dr * -.012 + dr.cross(ARRIBA) * .008 + ARRIBA * .475, o + dr * (L + .012) + dr.cross(ARRIBA) * .008 + ARRIBA * .475, .030, .034, tono=G.MADERA, caps=False, oculta=-dr.cross(ARRIBA))
    G.patio(m, 0, 0, w - 2 * a, d - 2 * a, z)
    G.alas(m, caja(w - a, d - a), a, z, p, True, ALERO, .03, tono=G.TOSTADA, sem=7.7)
    G.arbolito(m, (.02, .03, .03), .92, .19, G.HOJA, 5)
    G.al_pie(m, w, d, ((G.banco, (.41, -.56, 0), .16), (G.tinaja, (-.40, -.55, 0), .22, {"tapa": True})))
    return C.cerrar(m, 5.0, .014)


def media_galeria():
    """Como decía Sócrates que tiene que ser una casa: alta al norte y baja al sur, para que el sol del invierno entre a la galería. Lleva el color del reino."""
    m = Malla(3316)
    w, d, a, p, zb, z = .98, .97, .27, .46, .42, .86
    x, y, fn = w / 2, d / 2, .37                 # fn = lo que mide de fondo el cuerpo alto
    n = y - fn
    G.muros(m, [(-x, -y), (x, -y), (x, n), (-x, n)], 0, zb, G.BLANCA, {0: [("p", .38, 0, .21, .36)], 1: [("v", .22, .22, .11, .10)], 3: [("v", .28, .22, .11, .10)]})
    G.patio(m, 0, (-y + a + n) / 2, w - 2 * a, n + y - a, zb, h=.40)
    G.muros(m, [(-x, n), (x, n), (x, y), (-x, y)], 0, .46, G.BLANCA)
    g = .12                                      # la galería de arriba: la pared se mete y adelante van las columnas
    G.muros(m, [(-x, n), (-x + .05, n), (-x + .05, n + g), (x - .05, n + g), (x - .05, n), (x, n), (x, y), (-x, y)], .46, z, G.BLANCA,
            {2: [("p", .12, 0, .15, .32, {"umbral": False}), ("p", .40, 0, .15, .32, {"umbral": False}), ("v", .70, .13, .10, .12)], 5: [("v", .16, .15, .10, .12)]}, zocalo=0)
    m.viga((-x - .02, n - .010, .452), (x + .02, n - .010, .452), .065, .045, tono=G.CEDRO)
    m.cara([(-x, n - .03, .475), (x, n - .03, .475), (x, n + g, .475), (-x, n + g, .475)], [uvr("tabla", *q) for q in ((0, .02), (.98, .02), (.98, .2), (0, .2))], ARRIBA, G.MADERA)
    for k in range(4):
        G.columna(m, (-x + .16 + (w - .32) * k / 3, n + .022, .475), .022, z - .045 - .475)
    m.viga((-x, n + .022, z - .022), (x, n + .022, z - .022), .050, .045, tono=G.CEDRO, caps=False)
    m.viga((-x + .04, n + .004, .60), (x - .04, n + .004, .60), .022, .022, tono=G.MADERA, caps=False)
    if not malla.BAJO:
        for k in range(13):
            q = -x + .07 + (w - .14) * k / 12
            m.tubo((q, n + .004, .475), (q, n + .004, .595), .0065, n=4, tono=G.MADERA, caps=(False, False))
    O.colgadura(m, V((.24, n - .008, .612)), V((1, 0, 0)), .26, .24, vara=False, tono=1.25)      # un paño en la baranda
    e, f = -w / 2 + a - .02, -y + a / 2          # y el toldo que le da sombra a medio patio, de la galería a la cumbrera de adelante
    O.lona_ancha(m, (e, f, zb + p * a / 2 + .06), (e + .24, f, zb + p * a / 2 + .06), (e, n - .03, .60), (e + .24, n - .03, .60), flecha=.03, fleco=.03, tono=1.25)
    G.alas(m, [(x - a / 2, n), (x - a / 2, -y + a / 2), (-x + a / 2, -y + a / 2), (-x + a / 2, n)][::-1], a, zb, p, False, ALERO, .03, vuela=.0, tono=G.SOL, sem=8.4)
    r = G.alas(m, [(x, (n + y) / 2), (-x, (n + y) / 2)], fn, z, p, False, ALERO, .10, vuela=.04, tono=G.SOL, sem=9.2)
    for q, s in zip(r["cumbrera"], (-1, 1)):
        G.acrotera(m, q + V((s * .03, 0, -.01)), .13, reino=True, cruzada=True)
    G.al_pie(m, w, d, ((G.anfora, (-.36, -.55, 0), .19), (G.anfora, (-.27, -.56, 0), .16), (G.banco, (.33, -.55, 0), .22)))
    return C.cerrar(m, 6.0, .014)


def media_torre():
    """La granja del Ática: la casa baja y, en la esquina, la torre donde se guardaba lo que valía. A la torre se entra por arriba, con escalera."""
    m = Malla(3317)
    w, d, z, a, p, t = .98, .97, .44, .30, .46, .46
    x, y = w / 2, d / 2
    G.muros(m, caja(w, d), 0, z, G.OCRE, {0: [("p", .56, 0, .22, .37), ("v", .20, .23, .11, .10)], 1: [("v", .24, .23, .11, .10)], 3: [("v", .30, .23, .11, .10)]})
    G.patio(m, 0, 0, w - 2 * a, d - 2 * a, z)
    G.alas(m, caja(w - a, d - a), a, z, p, True, ALERO, .03, tono=G.ROJIZA, sem=10.4)
    c, H = -x + t / 2 - .01, 1.24
    e = y - t / 2 + .01
    for z0, z1, k in ((0, .42, 1.02), (.42, .84, .98), (.84, H, .94)):      # se angosta un poco por piso
        G.muros(m, caja(t * k, t * k, c, e), z0, z1, (G.CREMA, G.BLANCA, G.BLANCA)[z0 > 0], {0: [("p", .13, .12, .16, .27, {"hojas": 1, "umbral": False})] if z0 == .42 else [("v", .06, .14, .11, .14), ("v", .26, .14, .11, .14)] if z0 > .5 else [],
                1: [("v", .15, .15, .13, .14, {"postigo": "der"})] if z0 > .5 else [("v", .17, .20, .09, .10)] if z0 else [], 3: [("v", .15, .15, .13, .14)] if z0 > .5 else []}, zocalo=0)
        if z0:
            for o, dr, L in C.lados(t * k + .035, t * k + .035, c, e):
                m.bloque(o + dr * (L / 2) + ARRIBA * z0 - dr.cross(ARRIBA) * .02, (L, .04, .034), "piedra", .007, math.atan2(dr.y, dr.x), tono=G.PIEDRA, sin=("y+",))
    u = G.piramide(m, t * .94, t * .94, H, .62, c, e, .085, G.SOL, sem=11.3)
    G.acrotera(m, u - ARRIBA * .02, .12, cruzada=True)
    O.escalera_mano(m, (c + .02, e - t / 2 - .20, z + .02), (c + .02, e - t / 2 - .015, .60), .10, 5, lado=(1, 0, 0))
    G.al_pie(m, w, d, ((G.tinaja, (.42, -.53, 0), .22, {"hundida": .03}), ("saco", (-.40, -.55, 0)), ("saco", (-.31, -.56, 0), .042)))
    return C.cerrar(m, 7.0, .014)


# ---------- tres plantas ----------
def alta_doble():
    """La de los dibujos 31 y 32: ancha, tres puertas abajo, un faldón de teja a media altura, cuatro ventanas con marco y el anillo arriba, con plantas."""
    m = Malla(3318)
    w, d, zf, z, a, p = 1.14, .92, .66, 1.22, .27, .46
    cy = .10
    s = cy - d / 2
    G.muros(m, caja(w, d + .14, 0, cy - .07), 0, .54, G.CREMA, {0: [("p", .15, 0, .18, .38), ("p", .48, 0, .18, .38), ("p", .81, 0, .18, .38)], 1: [("v", .28, .24, .12, .12), ("v", .70, .24, .12, .12)]})
    m.cara([(-w / 2, s - .14, .54), (w / 2, s - .14, .54), (w / 2, s, .54), (-w / 2, s, .54)], [uvr("tabla", *q) for q in ((0, .01), (1, .01), (1, .2), (0, .2))], ARRIBA, G.MADERA)
    G.muros(m, caja(w - .01, d - .01, 0, cy), .54, z, G.BLANCA, {0: [("v", .085 + .27 * k, .26, .15, .17) for k in range(4)], 1: [("v", .16, .26, .15, .17), ("v", .58, .26, .15, .17)], 3: [("v", .40, .26, .15, .17)]}, zocalo=0)
    G.tejadillo(m, -w / 2 - .045, w / 2 + .045, s, zf, .225, .50, G.ROJIZA, sem=12.1)
    for k in (-1, 1):                            # la punta de pared de los costados del faldón
        m.cara([(k * w / 2, s, .54), (k * w / 2, s - .14, .54), (k * w / 2, s - .14, .575), (k * w / 2, s, .645)], [uvr("cal", *q) for q in ((1, .3), (1.14, .3), (1.14, .27), (1, .2))], (k, 0, 0), G.CREMA)
    G.patio(m, 0, cy, w - 2 * a, d - 2 * a, z)
    r = G.alas(m, caja(w - a, d - a, 0, cy), a, z, p, True, ALERO, .03, tono=G.SOL, sem=13.8)
    G.arbolito(m, (-.13, cy, .03), 1.28, .17, G.HOJA, 5)
    G.arbolito(m, (.17, cy + .02, .03), 1.22, .13, G.OLIVA, 4)
    G.al_pie(m, w, d + .14, ((G.anfora, (-.27, s - .22, 0), .20), (G.anfora, (.24, s - .21, 0), .18), (G.tinaja, (.56, s - .20, 0), .24, {"tapa": True})), cy=cy - .07)
    return C.cerrar(m, 8.0, .016)


def alta_columnas():
    """La casa del consejo, donde comían los que gobernaban: el patio atrás y, al frente, el pórtico de la sede, con cuatro columnas. Lleva el color del reino."""
    m = Malla(3319)
    w, d, z, a, p, cy = 1.06, .88, 1.10, .27, .46, .14
    s, x = cy - d / 2, w / 2
    G.muros(m, caja(w, d, 0, cy), 0, z, G.BLANCA, {0: [("p", w / 2 - .14, 0, .28, .54), ("v", .12, .60, .14, .17), ("v", w - .26, .60, .14, .17)],
                                                  1: [("v", .16, .68, .14, .17), ("v", .54, .68, .14, .17), ("v", .35, .24, .12, .12)], 3: [("v", .36, .68, .14, .17)]})
    for o, dr, L in C.lados(w, d, 0, cy)[1:]:
        m.bloque(o + dr * (L / 2) + ARRIBA * .56 + dr.cross(ARRIBA) * -.008, (L + .03, .045, .036), "piedra", .007, math.atan2(dr.y, dr.x), tono=G.PIEDRA, sin=("y+",))
    G.metopas(m, V((x, s, 0)), V((0, 1, 0)), d, z - .115, 5)
    G.patio(m, 0, cy, w - 2 * a, d - 2 * a, z)
    r = G.alas(m, caja(w - a, d - a, 0, cy), a, z, p, True, ALERO, .03, tono=G.TOSTADA, sem=14.6)
    fr, y = .84, s - .20                         # el pórtico
    for k, e in ((0, .055), (1, .0)):
        m.bloque((0, y + .09 - e / 2, .018 + .036 * k), (fr + .10 + (.08 if not k else 0), .26 + e, .036), "losas", .009, tono=por(G.LOSA, .94 + .06 * k), sin=("z-",))
    for k in range(4):
        G.columna(m, (-fr / 2 + .05 + (fr - .10) * k / 3, y + .035, .072), .038, .93 - .072 - .10, acanalada=True)
    G.metopas(m, V((-fr / 2, y, 0)), V((1, 0, 0)), fr, .885, 6)
    m.bloque((0, y + .10, .885), (fr - .01, .19, .085), "piedra", 0, tono=por(G.MARMOL, .9), sin=("y-",))
    G.fronton(m, 0, y, fr, .955, .52, s - y + .02, reino=True, tono=G.SOL, sem=15.9, alero=.065, h_arq=.03)
    for k in (0, 1):
        G.acrotera(m, r["esquinas"][k] + V((-.05 if k else .05, .05, .02)), .12, reino=True, cruzada=False)
    O.colgadura(m, V((x + .012, cy + .25, .52)), V((0, 1, 0)), .20, .34, tono=1.1)
    G.al_pie(m, w, d, ((G.anfora, (-.47, s - .08, 0), .22), (G.tinaja, (.50, s - .08, 0), .24)), cy=cy)
    return C.cerrar(m, 9.0, .016)


CASAS = {f.__name__: f for f in (chica_patio, chica_portico, chica_parra, chica_columnas, media_patio, media_galeria, media_torre, alta_doble, alta_columnas)}


# ---------- lo de alrededor ----------
@etnia.cosa(3331)
def huerta(m):
    """El cultivo del juego, que acá es la viña: cepas cortas atadas a su estaca, en hileras, y un cerco de piedra suelta."""
    for s in range(4):
        x = -.27 + .18 * s

        def f(i, j):
            y, q = -.25 + .50 * i / 6, j / 3
            return V((x + .12 * (q - .5), y, .030 * math.sin(math.pi * q) * (.2 if i in (0, 6) else 1))), uvr("tierra", .02 + .06 * i, .02 + .1 * q), (1.1, 1.05, 1.0)
        m.grilla(f, 6, 3)
        for k in range(4):
            y = -.20 + .135 * k + m.r.uniform(-.015, .015)
            cepa(m, V((x + m.r.uniform(-.012, .012), y, .015)))
    pts = [(-.10, -.32), (-.39, -.32), (-.40, .31), (.39, .32), (.40, -.31), (.12, -.32)]
    for a, b in zip(pts, pts[1:]):
        pirca(m, V((*a, 0)), V((*b, 0)))


@malla.pieza
def cepa(m, p):
    h = m.r.uniform(.15, .20)
    m.tubo(p, p + V((m.r.uniform(-.02, .02), m.r.uniform(-.02, .02), h * .62)), .014, .010, 5, tono=(.66, .54, .46), caps=(False, False))
    m.tubo(p + V((.018, 0, 0)), p + V((.018, 0, h * 1.35)), .007, .006, 5, tono=(1.15, .92, .70), caps=(False, not malla.BAJO))
    G.follaje(m, [(p + ARRIBA * h * .85, .062, 34)], .033, G.VID, .45, .36, .80, 1.75)
    for _ in range(2):
        G.racimo(m, p + V((m.r.uniform(-.05, .05), m.r.uniform(-.05, .05), h * .62)), .016)


@malla.pieza
def pirca(m, a, b, h=.10, g=.055):
    """Cerco de piedra seca, sin barro."""
    d, L = (b - a).normalized(), (b - a).length
    n = d.cross(ARRIBA)
    if malla.BAJO:
        for s in (1, -1):
            m.cara([a + n * s * g / 2, b + n * s * g / 2, b + n * s * g * .4 + ARRIBA * h, a + n * s * g * .4 + ARRIBA * h], [uvr("mampo", *q) for q in ((1, .2), (1 + L, .2), (1 + L, .1), (1, .1))], n * s, por(G.PIEDRA, 1.1))
        m.cara([a + n * g * .4 + ARRIBA * h, b + n * g * .4 + ARRIBA * h, b - n * g * .4 + ARRIBA * h, a - n * g * .4 + ARRIBA * h], [uvr("mampo", *q) for q in ((1, .2), (1 + L, .2), (1 + L, .15), (1, .15))], ARRIBA, por(G.PIEDRA, 1.3))
        return
    x = 0.0
    while x < L:
        w = m.r.uniform(.06, .10)
        for z in (.026, .074):
            m.roca(a + d * (x + w / 2 + (.03 if z > .05 else 0)) + ARRIBA * (z - .012) + n * m.r.uniform(-.006, .006), w * .52, .62, m.r.uniform(.80, 1.12))
        x += w


@etnia.cosa(3332)
def mastil(m):
    ob.mastil(m, (0, 0, 0), D.MASTIL, .025)


@etnia.cosa(3333)
def brocal(m):
    """El pozo: un tambor de mármol sin techo, dos postes con el torno y el balde."""
    m.bloque((0, 0, .014), (.40, .40, .028), "losas", .010, .2, tono=por(G.LOSA, .92), sin=("z-",))
    m.torno((0, 0, .028), [(.118, 0), (.122, .018), (.108, .030), (.106, .125), (.122, .140), (.124, .160), (.088, .160), (.086, .06)], 16, "marmol", (1.10, 1.08, 1.03))
    m.cara([(math.cos(.7854 * i) * .088, math.sin(.7854 * i) * .088, .10) for i in range(8)], [uvr("hueco", .05, .05)] * 8, ARRIBA, (.8, .8, .8))
    for s in (-1, 1):
        O.poste(m, V((s * .155, 0, 0)), V((s * .145, 0, .40)), .017, tono=G.MADERA, n=7)
    m.tubo((-.19, 0, .37), (.21, 0, .37), .016, n=7, tono=G.MADERA)
    m.tubo((0, 0, .37), (0, 0, .22), .007, n=4, reg="cuerda", caps=(False, False))
    m.torno((0, 0, .165), [(.026, 0), (.036, .05), (.034, .06), (.028, .052)], 8, "viga", (1.0, .85, .68))
    G.anfora(m, (.235, -.09, 0), .20)
    G.anfora(m, (-.20, -.16, 0), .17, acostada=.7)
    for x, y in ((.19, .14), (-.17, .17), (.06, -.23)):
        ob.yuyo(m, (x, y, 0), .06, 5)


@etnia.cosa(3334)
def prensa(m):
    """La prensa de aceite: la piedra con su canaleta, los capachos de esparto apilados y la palanca, con piedras colgadas en la punta."""
    c = V((-.06, 0, 0))
    m.torno(c, [(.155, 0), (.160, .06), (.150, .085), (.128, .085), (.120, .072), (.02, .072)], 14, "marmol", (.98, .92, .82))
    m.bloque(c + V((.02, -.175, .066)), (.055, .07, .026), "piedra", .007, tono=G.PIEDRA)
    G.tinaja(m, c + V((.02, -.235, 0)), .115)
    for k in range(4):
        m.torno(c + ARRIBA * (.074 + .026 * k), [(.080, 0), (.090, .011), (.082, .024), (.01, .026)], 11, "soga", por((1.25, 1.10, .82), m.r.uniform(.85, 1.1)))
    m.torno(c + ARRIBA * .180, [(.074, 0), (.074, .024), (.01, .026)], 9, "viga", G.MADERA)
    for s in (-1, 1):
        O.poste(m, c + V((-.185, s * .045, 0)), c + V((-.180, s * .040, .38)), .018, tono=G.MADERA, n=7)
    m.viga(c + V((-.22, 0, .235)), c + V((.36, 0, .205)), .036, .036, tono=(1.15, .92, .70), segs=2, combado=.006)
    for x, r in ((.30, .045), (.215, .040)):
        m.tubo(c + V((x, 0, .20)), c + V((x, 0, .09)), .007, n=4, reg="cuerda", caps=(False, False))
        m.roca(c + V((x, 0, .055)), r, 1.0, 1.05)
    G.anfora(m, (.17, -.19, 0), .18)


@etnia.cosa(3335)
def anforas(m):
    """La cosecha: dos tinajas enterradas hasta la mitad y las ánforas listas para el barco."""
    G.tinaja(m, (-.12, .08, 0), .34, hundida=.08)
    G.tinaja(m, (.13, .11, 0), .30, (1.10, 1.0, .90), hundida=.07, tapa=True)
    G.anfora(m, (-.02, -.10, 0), .24)
    G.anfora(m, (.11, -.13, 0), .22)
    G.anfora(m, (.22, -.05, 0), .20)
    G.anfora(m, (-.18, -.15, 0), .21, acostada=.5)


@etnia.cosa(3341)
def olivo(m):
    """Tronco corto y torcido, partido en dos, y la copa redonda y gris verdosa."""
    q, pts = V((.02, 0, .22)), []
    m.tubo((0, 0, 0), q, .050, .034, 8, tono=(1.20, 1.08, .96), segs=2, combado=.012, caps=(False, False))
    for k in range(6):
        a = 2.399 * k + .4
        p = q + V((math.cos(a) * .16, math.sin(a) * .16, .20 + .11 * (k % 3)))
        m.tubo(q - ARRIBA * .03, p, .022, .010, 6, tono=(1.20, 1.08, .96), caps=(False, False))
        pts.append((p, .140, 130))
    G.follaje(m, pts, .031, G.OLIVA, .30, .185, .44, 2.35)


@etnia.cosa(3342)
def cipres(m):
    """Alto, angosto y oscuro: el árbol de la sede."""
    h, r = 1.18, .15
    m.torno((0, 0, .10), [(r * .35, 0), (r * .72, .20), (r * .62, .48), (r * .36, .80), (.004, 1.0)], 11, "hoja", (.27, .35, .23))
    m.tubo((0, 0, 0), (0, 0, .30), .026, .016, 6, tono=(.62, .52, .46), caps=(False, False))
    n = 560
    azar = [[m.r.random() for _ in range(4)] for _ in range(n)]
    for k in range(0, n, 4 if malla.BAJO else 1):
        t = (k + azar[k][0]) / n
        a, R = 2.399 * k + 1.6 * azar[k][3], r * (.35 + 2.2 * t if t < .22 else .835 * ((1 - t) / .78) ** .62) * (.68 + .5 * azar[k][1])
        d = V((math.cos(a), math.sin(a), .55)).normalized()
        o = V((math.cos(a) * R * .8, math.sin(a) * R * .8, .09 + (h - .11) * t))
        L, w = (.130, .062) if malla.BAJO else (.060 + .045 * azar[k][2], .021)
        e, f = (ARRIBA + V((d.x, d.y, 0)) * .35).normalized() * L, V((-d.y, d.x, 0)).normalized() * w
        u, tt = .02 + .36 * azar[k][2], por((.35, .44, .29), .62 + .42 * azar[k][3] + .22 * t)
        m.cara([o - e * .4, o - f, o + e, o + f], [uvr("hoja", u + p, q) for p, q in ((0, .07), (.03, .01), (.06, .07), (.03, .13))], d, tt, normales=[(d + ARRIBA * .25).normalized()] * 4)


COSAS = {f.__name__: f for f in (huerta, mastil, brocal, prensa, anforas, olivo, cipres)}

if __name__ == "__main__":
    import taller  # primero: es el que deja a mano el paquete armado
    import casas_obra
    etnia.sacar_pueblo(D, CASAS, COSAS, ob.bandera(l=1.05, h=.42, reg="insignia", cola=.10), obras=taller.con_casas("griega_pueblo", casas_obra, sys.modules[__name__], G, C, O, ob))
