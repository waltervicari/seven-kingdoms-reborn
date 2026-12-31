"""La guarida de los Sauroid, 4 x 4: tres hongos de sombrero escamado y blanco, rodeados de colmillos (LIZARD).

Los lugares salen del dibujo del mapa: dos hongos atrás y uno adelante, con el medio verde y la vuelta en espiral; cinco colmillos blancos alrededor; tres garras
verdes de uña blanca que salen de abajo, al oeste, al este y al sur. El carácter, de la lámina: troncos como patas, con contrafuertes, pardos y verdes;
sombreros grises de manchas claras; colmillos veteados que se alzan en arco hacia los hongos.
S(este, sur, alto), como en la ficha. Semillas 1350 a 1359. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from guaridas_formas import ARRIBA, S, V, Camino, cuerpo, malla, manto, mata, medir, mez, pastos, pieza, por, rama, ruido, suave, uvr  # noqa: E402  (primero: pone las carpetas)
import obra as O  # noqa: E402
import taller  # noqa: E402
from malla import Malla  # noqa: E402
from mina import cascote  # noqa: E402

BLANCO, GRIS_, VERDE = (1.62, 1.56, 1.46), (.70, .67, .64), (.60, .95, .22)
CORTEZA, MUSGO = (.44, .27, .17), (.30, .42, .15)
HONGOS = [      # este, sur, alto de la copa, radio, para dónde se vuelca
    (-.52, .10, 1.52, .74, (-.10, .10)), (.86, .28, 1.60, .74, (.16, -.05)), (.14, 1.08, 1.30, .60, (.02, -.14))]


@pieza
def tronco(m, x, z, alto, r, sem):
    """Un tronco como una pata: contrafuertes que se abren en raíces, y la corteza a tiras pardas y verdes."""
    c = S(x, z)
    n = 7

    def f(u, v):
        g = 2 * math.pi * v
        h = alto * (1 - u)
        baja = suave(.45, 1.0, u)
        onda = .5 + .5 * math.cos(n * g + sem + .8 * math.sin(g * 2 + sem))
        R = r * (.50 + .07 * suave(.12, .0, u) + (.10 + .62 * onda ** 1.6) * baja ** 1.7 + .06 * onda)
        d = V((math.sin(g), -math.cos(g), 0))
        p = c + d * R + ARRIBA * (h - .06)
        return p + d * (.030 * ruido(p, 4, sem) + .012 * ruido(p, 12, sem))

    def tono(p, n_, u, v):
        g = 2 * math.pi * v
        onda = .5 + .5 * math.cos(n * g + sem + .8 * math.sin(g * 2 + sem))
        tira = ruido((math.sin(g) * 5, math.cos(g) * 5, p.z * .7 + sem), 1.0, 5)
        t = mez(CORTEZA, por(CORTEZA, (2.0, 1.75, 1.45)), suave(.2, .7, tira) * .8)
        t = mez(t, MUSGO, suave(.05, .5, -tira + .3 * suave(.3, 1, u)) * .85)
        return por(t, (.40 + .60 * onda) * (.55 + .45 * suave(.0, .5, u)))
    manto(m, f, 18, 56, "veta", 2, 4, tono, lejos=.6, dentro=lambda u, v: c + ARRIBA * alto * (1 - u), cerrado=True, gajos=(3, 5))


@pieza
def copa(m, x, z, alto, R, vuelca, sem):
    """El sombrero: una bóveda de escamas blancas y, encima, otra más chica y corrida, con el labio levantado: la media luna oscura del dibujo. En el medio, musgo."""
    c = S(x, z, alto)
    e = V((vuelca[0], -vuelca[1], 1)).normalized()
    a = (V((0, -1, 0)) - e * e.dot(V((0, -1, 0)))).normalized()
    b = e.cross(a)
    alza = R * .58
    corre = (a * .45 + b * .89) * (.13 * R)                     # la de arriba, corrida al sudeste
    domo = lambda ro: alza * (1 - (ro / R) ** 2.3) - .15 * R * suave(.80, 1.02, ro / R)

    def en(p):
        """Sube un punto del plano a la bóveda."""
        ro = p.length
        q = c + p + e * domo(ro)
        return q + e * (.018 * ruido(q, 5, sem) + .030 * ruido(q, 2, sem + 1))

    def abajo(u, v):
        g = 2 * math.pi * v
        return en((a * math.cos(g) + b * math.sin(g)) * (R * u * (1 + .035 * math.sin(3 * g + sem) + .02 * math.sin(7 * g))))

    def arriba(u, v):
        g = 2 * math.pi * v
        lar = .70 * R * (1 + .03 * math.sin(4 * g + sem) + .10 * math.cos(g + 2.2))
        q = en(corre * (1 - .4 * (1 - u)) + (a * math.cos(g) + b * math.sin(g)) * (lar * min(1, u * 1.08)))
        return q + e * R * (.110 * suave(.0, .5, u) + .035 - .200 * suave(.935, 1.0, u))

    def tono(p, n, u, v):
        q = ruido(p, 3.2, sem + 3) + .5 * ruido(p, 9, sem + 4)
        t = mez(GRIS_, BLANCO, suave(-.45, .30, q))
        o = (p - c - corre * .98).dot(a), (p - c - corre * .98).dot(b)
        ro, g = math.hypot(*o), math.atan2(o[1], o[0])
        lar = .70 * R * (1 + .03 * math.sin(4 * g + sem) + .10 * math.cos(g + 2.2))
        return por(t, (1 - .30 * suave(.05, .4, -n.z)) * (1 - .66 * suave(.13 * R, .0, ro - lar)))      # la sombra al pie del labio

    def de_arriba(p, n, u, v):
        q = ruido(p, 9, sem + 4)
        t = mez(mez(GRIS_, BLANCO, suave(-.45, .30, ruido(p, 3.2, sem + 3) + .5 * q)), VERDE, suave(.58, .46, u + .07 * q))
        t = mez(t, (.30, .48, .10), suave(.56, .26, u + .12 * q) * suave(-.1, .5, q))
        return por(t, 1 - .55 * suave(.94, 1.0, u))
    manto(m, abajo, 12, 54, "escama", 2, 9, tono, lejos=.65, dentro=lambda u, v: c - e * R * 2, cerrado=True, gajos=(2, 7))
    manto(m, arriba, 14, 48, "escama", 1, 8, de_arriba, lejos=.65, dentro=lambda u, v: c - e * R * 2, cerrado=True, gajos=(2, 5))
    # abajo, las láminas
    n = 14 if malla.BAJO else 44
    for i in range(n):
        g = 2 * math.pi * i / n
        d, d2 = a * math.cos(g) + b * math.sin(g), a * math.cos(g + math.pi * 2 / n) + b * math.sin(g + math.pi * 2 / n)
        o, w = c - e * R * .06, .94 * R
        m.cara([o + d * .30 * R - e * .10 * R, o + d2 * .30 * R - e * .10 * R, o + d2 * w, o + d * w], [uvr("tabla", .1, .02 + .02 * (i % 9)), uvr("tabla", .1, .04 + .02 * (i % 9)), uvr("tabla", .6, .04 + .02 * (i % 9)), uvr("tabla", .6, .02 + .02 * (i % 9))], -e, por((.62, .48, .38), .7 + .5 * (i % 2)))
    for i in range(4 if malla.BAJO else 14):                   # matas en el medio
        g, ro = m.r.uniform(0, 6.28), R * .30 * math.sqrt(m.r.random())
        mata(m, en(corre * .7 + (a * math.cos(g) + b * math.sin(g)) * ro) + e * .05 * R, .075, 5, (.95, 1.15, .6))


COLMILLOS = [      # del pie, afuera, a la punta, que se arrima a los hongos: (este, sur, alto, radio)
    [(-1.46, .78, -.10, .215), (-1.46, .70, .34, .205), (-1.34, .58, .72, .165), (-1.12, .46, 1.02, .100), (-.86, .40, 1.18, .010)],
    [(-1.20, 1.30, -.10, .150), (-1.20, 1.24, .28, .140), (-1.10, 1.12, .58, .110), (-.94, 1.00, .80, .064), (-.78, .92, .90, .008)],
    [(-.64, 1.72, -.10, .170), (-.66, 1.66, .28, .158), (-.60, 1.54, .60, .122), (-.48, 1.42, .84, .070), (-.36, 1.34, .96, .008)],
    [(1.50, 1.26, -.10, .205), (1.52, 1.18, .36, .195), (1.42, 1.04, .78, .155), (1.24, .92, 1.10, .092), (1.04, .84, 1.26, .010)],
    [(.98, -1.02, -.10, .170), (1.02, -.96, .34, .160), (.98, -.82, .70, .122), (.90, -.66, .96, .070), (.84, -.52, 1.06, .008)],
    [(-.86, -1.02, -.10, .190), (-.92, -.94, .34, .176), (-.88, -.80, .72, .136), (-.78, -.62, .98, .078), (-.70, -.48, 1.08, .008)],
]


@pieza
def colmillos(m):
    """Marfil viejo, veteado de gris: sucio al pie, partido a lo largo, pulido en la punta."""
    for i, q in enumerate(COLMILLOS):
        m.sembrar(f"colmillo{i}")
        cam = Camino([(*c, .80) for c in q], lomo=S(*q[0][:2]) - S(*q[-1][:2]))

        def tono(p, n, u, v):
            g = ruido((math.sin(6.283 * v) * 4, math.cos(6.283 * v) * 4, u * 3 + i), 1.0, 7)
            t = mez((1.72, 1.70, 1.62), (.86, .85, .86), suave(.05, .6, g))
            t = mez(t, (.74, .58, .40), suave(.26, .04, p.z + .08 * g) * .9)
            return por(t, 1 + .12 * suave(.7, 1, u))
        cuerpo(m, cam, "veta", 1 if q[0][3] < .16 else 2, 7, 12 if q[0][3] < .16 else 7, tono, lambda u, v: .012 * math.sin(6.283 * v * 5 + i) * suave(.9, .2, u) + .008 * ruido((u * 9, v * 6, i), 1.0, 2), estira=1.5, minimo=.06, lejos=.7, gajos=(.42, 1))


GARRAS = [      # del nudillo a la uña: (este, sur, alto, radio)
    [(-.94, .02, .16, .17), (-1.26, -.12, .30, .165), (-1.54, -.26, .22, .135), (-1.76, -.36, .10, .105), (-1.88, -.42, .06, .080)],
    [(1.10, .12, .16, .17), (1.36, -.02, .30, .160), (1.60, -.14, .24, .130), (1.78, -.24, .12, .100), (1.88, -.30, .07, .078)],
    [(.22, 1.12, .16, .19), (.28, 1.36, .32, .185), (.34, 1.58, .25, .150), (.40, 1.78, .12, .115), (.44, 1.88, .07, .088)],
]


@pieza
def garras(m):
    """Tres dedos verdes que salen de abajo de los hongos, con nudillos, y la uña blanca clavada en la tierra."""
    for i, q in enumerate(GARRAS):
        m.sembrar(f"garra{i}")
        cam = Camino([(*c, .9) for c in q])
        nudo = lambda u, v: .030 * (math.exp(-((u - .34) / .09) ** 2) + math.exp(-((u - .72) / .08) ** 2)) * suave(.15, .5, min(v, 1 - v)) - .012 * math.exp(-((u - .54) / .07) ** 2)
        cuerpo(m, cam, "escama", 4, 16, 5, lambda p, n, u, v: por(mez((.34, .50, .12), (.74, 1.10, .26), suave(-.4, .5, ruido(p, 4.5, i) + .5 * n.z)), 1 - .3 * suave(.35, .1, min(v, 1 - v))), nudo, minimo=.08, gajos=(.36, 1))
        a, d = S(*q[-1][:3]), (S(*q[-1][:3]) - S(*q[-2][:3])).normalized()
        d = V((d.x, d.y, 0)).normalized()
        p = [a - d * .07, a + d * .06 + ARRIBA * .015, a + d * .14 - ARRIBA * .02, a + d * .20 - ARRIBA * .09]
        cuerpo(m, Camino([(e.x, -e.y, e.z, r) for e, r in zip(p, (.070, .066, .042, .006))]), "veta", 1, 6, 10, (1.9, 1.86, 1.70), minimo=.05)
        for k in range(3 if malla.BAJO else 7):                # espolones por el lomo
            u = .10 + .72 * k / (3 if malla.BAJO else 7)
            p, d_, a_, s_, r, _ = cam.en(u)
            o = p + a_ * (r * .9 + nudo(u, .5))
            q_ = [o - s_ * .030, o + d_ * .040, o + s_ * .030, o - d_ * .040]
            for j in range(4):
                m.cara([q_[j], q_[(j + 1) % 4], o + a_ * .075 - d_ * .045], [uvr("escama", .3, .06), uvr("escama", .34, .06), uvr("escama", .32, .12)], (q_[j] + q_[(j + 1) % 4]) / 2 - o, (.80, 1.05, .34))


@pieza
def alrededor(m):
    """Raíces, terrones claros y hojarasca entre los troncos."""
    r = lambda *c: rama(m, c, tono=por((.62, .42, .28), m.r.uniform(.8, 1.2)), lados=6)
    r((-.30, .60, .10, .10), (-.62, .98, .09, .070), (-.96, 1.02, .04, .045), (-1.10, .94, -.05, .015))
    r((.60, .92, .10, .10), (.94, 1.36, .08, .070), (.98, 1.66, .04, .045), (1.12, 1.84, -.05, .015))
    r((-.02, 1.44, .10, .09), (-.18, 1.78, .06, .060), (-.10, 1.98, -.05, .015))
    r((1.20, .60, .10, .09), (1.66, .62, .07, .060), (1.92, .50, -.05, .015))
    r((-.86, .34, .10, .09), (-1.18, .18, .08, .060), (-1.66, .22, .03, .04), (-1.84, .32, -.05, .012))
    r((.20, -.30, .10, .11), (.08, -.74, .08, .070), (.24, -1.10, -.05, .015))
    for i, (x, z, r_, t) in enumerate(((-.96, 1.52, .085, 1.1), (-.28, 1.60, .070, .9), (-1.72, 1.06, .075, 1.1), (.76, 1.52, .095, 1.15), (1.24, 1.62, .070, .9), (1.76, .92, .090, 1.1), (1.88, 1.46, .055, .9), (-1.62, -.02, .060, 1), (-1.86, .52, .070, 1.1), (.70, 1.86, .050, .8),
                                       (-.40, -.66, .11, 1), (.44, -.80, .09, .9), (1.60, -.62, .10, 1.1), (-1.44, -.74, .09, .9), (1.66, .34, .060, 1.1), (-.92, 1.86, .05, 1))):
        m.sembrar(f"terron{i}")
        cascote(m, S(x, z, -r_ * .15), r_, por((1.06, .88, .70), t), "roca", .7, 12)


def armar():
    m = Malla(1350)
    for i, (x, z, alto, R, vuelca) in enumerate(HONGOS):
        tronco(m, x, z, alto + .10, R, 2.1 * i)
        copa(m, x, z, alto, R, vuelca, 1.9 * i + .4)
    colmillos(m)
    garras(m)
    alrededor(m)
    pastos(m, [(-1.76, .74, 4), (-1.40, 1.50, 4), (-.84, 1.94, 4), (-.20, 1.92, 4), (.60, 1.80, 4), (1.10, 1.94, 4), (1.80, 1.40, 4), (1.92, .74, 4), (-1.86, .10, 3), (.26, -.96, 4), (1.30, -1.12, 4), (-1.12, -1.12, 4)], .13)
    O.cerrar(m, 31, amp=.004)
    medir("sauroid", [m])
    return {"guarida_sauroid": m}


if __name__ == "__main__":
    import guarida_sauroid_obra
    import guaridas_formas
    taller.sacar("guarida_sauroid", armar, (1024, 1024), 31, salida=taller.COMUNES,
                 obras=taller.con_obra({"guarida_sauroid": guarida_sauroid_obra}, sys.modules[__name__], guaridas_formas, O))
