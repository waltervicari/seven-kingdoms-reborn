"""Rattus (LYW): un horno de piedras como muelas, paradas en hiladas que se angostan, con la boca roja de brasas arriba; otro más chico a su lado, y al pie una
media luna que arde detrás de una fila de piedras más grandes.

Los dos conos, las tres bocas y los cascotes salen del dibujo del mapa; las muelas rayadas de blanco y negro, los escalones, la luz roja en las juntas y las peñas con
líquenes, de la lámina de la enciclopedia. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import guaridas1_piezas as G  # noqa: E402
import guarida_lyw_obra  # noqa: E402
from guaridas1_piezas import Malla, Matrix, V, lugar, mezcla, piedra, pieza, por, ruido, suave  # noqa: E402

GRANDE, CHICO = (-.12, .10), (1.08, .52)                         # dónde está parado cada cono (x, z)
# cada hilada: (radio, desde, hasta, cuántas piedras)
HILADAS = [(1.25, -.04, .50, 23), (1.12, .42, .92, 21), (.99, .84, 1.32, 19), (.87, 1.24, 1.70, 17), (.76, 1.62, 2.04, 15), (.66, 1.96, 2.36, 13)]
HILADAS_CHICO = [(.70, -.04, .38, 14), (.61, .32, .70, 13), (.52, .64, 1.00, 12), (.44, .94, 1.26, 10)]
CLARA, NEGRA = (1.94, 1.97, 2.0), (.30, .31, .34)


def muela(m, c, R, w, h, prof, k):
    """Una piedra parada, más ancha abajo, con la corona redonda y rayada de arriba a abajo."""
    forma = G.Talla(m.r, (w / 2, prof / 2, h / 2), 5, 5.0, (.84, 1.04), .07)
    base = m.r.random()

    def tono(p, n):
        z = (p.z - (c.z - h / 2)) / h
        r = ruido((p.x * 1.0, p.y * 1.0, p.z * .25), 11, base * 9)              # rayas que bajan
        q = suave(-.62, .30, r + .55 * (z - .45) + (base - .5) * .7)
        return por(mezcla(NEGRA, CLARA, q), k)
    piedra(m, c, (w / 2 * 1.08, prof / 2 * 1.1, h / 2 * 1.06), R, "veta", tono, n=3 if h > .3 else 2, nl=2, parada=True, forma=forma)


@pieza
def cono(m, centro, hiladas, mella=None):
    """Las hiladas de muelas, cada una apoyada un poco más adentro. mella = (desde, hasta) en grados desde el sur hacia el este: ahí la de abajo no va."""
    cx, cz = centro
    for i, (r, z0, z1, n) in enumerate(hiladas):
        fase = m.r.uniform(0, 6.28)
        cortes = [0.0]
        for _ in range(n):
            cortes.append(cortes[-1] + m.r.uniform(.78, 1.25))
        for a, b in zip(cortes, cortes[1:]):
            g = fase + 2 * math.pi * (a + b) / 2 / cortes[-1]
            w = 2 * math.pi * r * (b - a) / cortes[-1] * .98
            h = (z1 - z0) * m.r.uniform(.92, 1.14)
            sale = m.r.uniform(-.018, .022)
            prof = .27 if r > .5 else .21
            fuera = V((math.cos(g), math.sin(g), 0))
            c = lugar(cx, cz, z0 + h / 2) + fuera * (r - prof / 2 + sale)
            R = Matrix.Rotation(g - math.pi / 2 + m.r.gauss(0, .05), 3, 'Z') @ Matrix.Rotation(m.r.gauss(-.16, .035), 3, 'X') @ Matrix.Rotation(m.r.gauss(0, .035), 3, 'Y')
            muela(m, c, R, w, h, prof, m.r.uniform(.86, 1.16))


def brasa(p, n=None, s=0, t=0):
    """Carbón encendido: más vivo a manchones."""
    return por((1.5, 1.35, 1.2), .72 + .75 * suave(-.4, .7, ruido(p, 4, 3)))


@pieza
def alma(m, centro, hiladas, hondo):
    """Lo que se ve por las juntas y adentro de la boca: negro de hollín con lenguas de brasa."""
    cx, cz = centro
    q = [(r - .115, (z0 + z1) / 2) for r, z0, z1, _ in hiladas]
    perfil = [(q[0][0] + .02, -.02)] + q + [(q[-1][0] - .02, hiladas[-1][2] - .06)]

    def tono(p, n, s, t):
        k = suave(.10, .55, ruido(p, 2.3, 7) + .4 * ruido(p, 6, 2))
        return mezcla((.10, .08, .08), brasa(p), k)
    G.bulbo(m, lugar(cx, cz), perfil, 12, 24, "brasa", tono, lejos=.5)
    r = hiladas[-1][0] - .13                         # el pozo
    z = hiladas[-1][2]

    def pared(s, t):
        a = 2 * math.pi * t
        rr = (r + .02) * (1 - .25 * s)
        return lugar(cx, cz) + V((math.cos(a) * rr, math.sin(a) * rr, z - .05 - s * hondo))
    G.piel(m, pared, 3, 16, "brasa", hondo, 2 * math.pi * r, lambda p, n, s, t: mezcla((.25, .20, .20), brasa(p), suave(.15, .9, s)), adentro=True, medio=lugar(cx, cz, z - hondo / 2))
    lecho(m, lambda a, k: lugar(cx, cz) + V((math.cos(a) * r * .80 * k, math.sin(a) * r * .80 * k, z - .05 - hondo * (.95 - .30 * (1 - k * k)))), r)


def lecho(m, f, r, desde=0.0, hasta=2 * math.pi):
    """Un lecho de brasas en rueda: f(ángulo, 0 a 1 del centro al borde) -> punto."""
    cerrado = hasta - desde > 6
    G.piel(m, lambda s, t: f(desde + (hasta - desde) * t, max(s, .01)) + V((0, 0, .02 * ruido(f(desde + (hasta - desde) * t, max(s, .01)), 14, 2))), 4, 18 if cerrado else 12, "brasa", r, r * 3,
           brasa, vuelta=cerrado, medio=f((desde + hasta) / 2, .5) - V((0, 0, 1)))


@pieza
def media_luna(m):
    """La boca de abajo, a la izquierda: brasas detrás de una fila de muelas grandes."""
    cx, cz = GRANDE
    d, h = math.radians(188), math.radians(292)
    G.piel(m, lambda s, t: lugar(cx, cz) + V((math.cos(d + (h - d) * s), math.sin(d + (h - d) * s), 0)) * (1.13 + .36 * t) + V((0, 0, .23 - .05 * t + .03 * ruido((s * 9, t * 3, 0), 1.6))), 14, 3, "brasa", 2.2, .36,
           brasa, vuelta=False, medio=lugar(cx, cz, -2))
    n = 9
    for i in range(n):
        g = d - .06 + (h - d + .12) * (i + .5) / n
        b = math.sin(math.pi * (i + .5) / n)
        w, alto = .30 * m.r.uniform(.88, 1.10), (.30 + .12 * b) * m.r.uniform(.9, 1.1)
        c = lugar(cx, cz, alto / 2 - .03) + V((math.cos(g), math.sin(g), 0)) * (1.51 + .06 * b)
        muela(m, c, Matrix.Rotation(g - math.pi / 2 + m.r.gauss(0, .07), 3, 'Z') @ Matrix.Rotation(m.r.gauss(-.10, .05), 3, 'X'), w, alto, .28, m.r.uniform(.92, 1.18))


@pieza
def pie(m):
    """Los cascotes del frente y las peñas con líquenes."""
    LIQUEN = [(1.00, .92, .70), (.86, .84, .66), (.74, .70, .62), (1.10, 1.02, .86)]
    sueltas = [(-1.62, .62), (-1.80, .95), (-1.42, 1.42), (-1.02, 1.72), (-.62, 1.62), (-.28, 1.62), (-.40, 1.90), (.06, 1.78), (.40, 1.62), (.26, 1.92), (.74, 1.78), (1.02, 1.55), (1.40, 1.50), (1.74, 1.34), (1.86, .92),
               (1.74, .40), (1.62, -.10), (1.72, -.42), (1.55, .98), (1.18, 1.84), (-1.72, .06), (-1.55, -.42), (1.90, 1.70), (-1.88, 1.52), (.58, 1.98)]
    G.cascotes(m, sueltas, LIQUEN, "roca", (.055, .15))
    for x, z, r in ((.12, 1.42, .23), (.56, 1.36, .19), (1.62, .76, .17), (.90, 1.40, .15), (-.18, 1.50, .14)):
        piedra(m, lugar(x, z, r * .42), (r * 1.25, r, r * .72), None, "roca", por((1.12, 1.02, .78), m.r.uniform(.8, 1.05)), 7, 7.0, n=3, nl=2)


def armar():
    m = Malla(1300)
    van = G.Cuenta(m)
    cono(m, GRANDE, HILADAS); van("cono grande")
    cono(m, CHICO, HILADAS_CHICO); van("cono chico")
    alma(m, GRANDE, HILADAS, .36)
    alma(m, CHICO, HILADAS_CHICO, .24); van("brasas")
    media_luna(m); van("media luna")
    pie(m); van("pie")
    for (cx, cz), h in ((GRANDE, HILADAS), (CHICO, HILADAS_CHICO)):
        m.mancha(lugar(cx, cz, h[-1][2]), "hollin", h[-1][0] * .9, .3, .55)
    G.cerrar(m, 31, .010, .6)
    van.decir()
    return {"rattus": m}


if __name__ == "__main__":
    G.sacar("lyw", armar, 31, guarida_lyw_obra, sys.modules[__name__])
    (gx, gz), (cx, cz) = GRANDE, CHICO
    G.escena("lyw", 1.7, [lugar(gx, gz, 2.3), lugar(cx, cz, 1.25), lugar(-1.0, 1.05, .35)],
             G.luz("Boca", lugar(gx, gz, 2.30), (1, .34, .07), .9, .62) + G.luz("MediaLuna", lugar(-.86, 1.02, .46), (1, .34, .07), 1.2, .75))
