"""El Fénix de los griegos. El dibujo del mapa: un pájaro largo visto de arriba, la cabeza púrpura, el cuerpo y las alas de naranja y oro, la cola del color del reino con un ojo oscuro en
la punta de cada pluma, y cintas color lavanda a los costados. La lámina: el cuello corto y erguido con su melena colorada y dorada, la corona de oro que brilla, el ala púrpura, el cuerpo
de bronce, las garras claras, y la cola de plumas sueltas, dentadas, que se prenden en las puntas.

El cuerpo y la cabeza se esculpen; encima van las plumas, una por una, apoyadas en la piel: láminas con su silueta, y el dibujo de las barbas en el mapa. Cada nivel de detalle tiene las
suyas (menos y más anchas de lejos), y no las mismas achicadas. Por vértice: rojo, el tono de esa pluma; verde, cuánto cielo ve; azul, qué tan suelta está. En el mapa «propio», el rojo es
lo que arde; en el orm, el azul es lo tornasolado, y no metal. Lo leen fenix.gdshaderinc y guiones/fenix3d.gd, que saca de metadata/brotes de dónde salen las brasas.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import os
import sys

import cielo as C
import fenix_brotes
import numpy as np
from cielo import Cadena, Piel, bola, cano, celdas, curva, espejo, mez, rgb, ruido, suave, unidad
from mathutils import Vector
from mathutils.bvhtree import BVHTree

A = np.array
C.LADO = 2048
P = lambda *a: A(a, float)

# ---------------------------------------------------------------- los huesos
HUESOS = {
    "cadera": ((0, .20, .46), None), "pecho": ((0, -.06, .50), "cadera"),
    "cuello_1": ((0, -.23, .58), "pecho"), "cuello_2": ((0, -.335, .67), "cuello_1"), "cuello_3": ((0, -.415, .77), "cuello_2"), "cuello_4": ((0, -.47, .87), "cuello_3"),
    "cabeza": ((0, -.515, .945), "cuello_4"), "cresta": ((0, -.536, 1.057), "cabeza")}
TRAMOS = 6
# la cabeza se dibuja en sus medidas, y después va a su lugar, algo más grande
DE_ACA, A_ACA, CRECE = P(0, -.56, 1.03), P(0, -.49, .93), 1.15
puesta = lambda Q: (A(Q, float) - DE_ACA) * CRECE + A_ACA
suelta_ = lambda Q: (A(Q, float) - A_ACA) / CRECE + DE_ACA
gorda = lambda pts: [(*puesta(p[:3]), p[3] * CRECE, p[4] * CRECE) for p in pts]
LARGOS = {"cola": .33, "costa": .30, "lava": .34, "oro": .37}           # lo que mide cada hueso de esas cadenas
RUMBOS = {"cola": (0, .40, .475, 0), "costa": (.05, .40, .465, 17), "lava": (.10, .33, .47, 27), "oro": (.07, .36, .42, 9)}


def sale_de(c, s):
    """A qué punto se llega andando s por esa cadena."""
    x, y, z, g = RUMBOS[c]
    g = math.radians(g)
    return P(x + math.sin(g) * s, y + math.cos(g) * s, z)


for c in LARGOS:
    for l, sx in (("", 1),) if c == "cola" else (("_i", 1), ("_d", -1)):
        for k in range(TRAMOS):
            HUESOS[f"{c}_{k + 1}{l}"] = (tuple(float(v) for v in sale_de(c, k * LARGOS[c]) * [sx, 1, 1]), f"{c}_{k}{l}" if k else "cadera")
HOMBRO, CODO, MUNECA, MANO = P(.11, -.15, .585), P(.43, .06, .635), P(.80, -.22, .675), P(1.06, -.19, .675)
for l, sx in (("i", 1), ("d", -1)):
    for h, p, de in (("ala", HOMBRO, "pecho"), ("ante", CODO, f"ala_{l}"), ("mano", MUNECA, f"ante_{l}"), ("punta", (1.38, -.10, .68), f"mano_{l}"),
                     ("muslo", (.085, .09, .41), "cadera"), ("pata", (.108, .20, .205), f"muslo_{l}"), ("garra", (.108, .13, .075), f"pata_{l}")):
        HUESOS[f"{h}_{l}"] = ((float(p[0] * sx), float(p[1]), float(p[2])), de)

# ---------------------------------------------------------------- el cuerpo
TORSO = Cadena("torso", [(0, .50, .455, .030, .028), (0, .40, .455, .072, .060), (0, .24, .455, .135, .125), (0, .06, .465, .178, .172), (0, -.10, .495, .180, .186), (0, -.23, .545, .140, .150), (0, -.32, .60, .085, .09)],
               [(0, "cadera"), (.48, "pecho"), (.93, "cuello_1")], .13, n=36, lados=24)
CUELLO = Cadena("cuello", [(0, -.15, .545, .140, .150), (0, -.26, .615, .124, .134), (0, -.355, .700, .106, .114), (0, -.425, .795, .094, .100), (0, -.48, .880, .086, .092), (0, -.54, .965, .070, .074)],
                [(0, "pecho"), (.16, "cuello_1"), (.38, "cuello_2"), (.60, "cuello_3"), (.80, "cuello_4"), (.95, "cabeza")], .10, n=32, lados=22)
MUSLO = Cadena("muslo_i", [(.070, .07, .43, .095, .115), (.095, .10, .34, .080, .098), (.106, .16, .255, .047, .056), (.108, .200, .200, .025, .028), (.108, .165, .130, .0185, .021), (.108, .125, .066, .021, .020)],
               [(0, "cadera"), (.16, "muslo_i"), (.58, "pata_i"), (.95, "garra_i")], .07, n=26, lados=14, arriba=(1, 0, 0))
BRAZO = Cadena("ala_i", [(.05, -.12, .565, .070, .070), (.14, -.13, .600, .062, .066), (.28, -.035, .625, .042, .046), (*CODO, .033, .034), (.61, -.085, .660, .028, .028), (*MUNECA, .025, .024), (*MANO, .010, .010)],
               [(0, "pecho"), (.18, "ala_i"), (.50, "ante_i"), (.83, "mano_i")], .06, n=32, lados=12)
PIE = P(.108, .125, .066)
DEDOS = []
for k, (g, l) in enumerate(((-30, .125), (2, .140), (34, .120), (176, .100))):
    a = math.radians(g)
    d = P(math.sin(a), -math.cos(a), 0)
    DEDOS.append((d, l, Cadena(f"dedo{k}_i", [(*(PIE + d * l * f + P(0, 0, z)), r, r) for f, z, r in ((-.05, 0, .017), (.30, .010, .0155), (.55, .001, .0125), (.80, .004, .0135), (1, -.010, .0085))], [(0, "garra_i")], n=16, lados=10)))
CADENAS = [TORSO, CUELLO] + [x for c in (MUSLO, BRAZO, *(d[2] for d in DEDOS)) for x in (c, c.espejo())]
NOMBRES = [c.nombre for c in CADENAS]
MUSCULOS = [bola((0, -.15, .47), (.145, .19, .140))] + espejo([bola((.095, .09, .40), (.080, .13, .115)), bola((.085, -.10, .56), (.090, .17, .085))])

# la cabeza: de rapaz, con la ceja que le hace sombra al ojo
SESERA = Cadena("cara", gorda([(0, -.53, 1.000, .064, .068), (0, -.585, 1.060, .080, .084), (0, -.65, 1.096, .083, .082), (0, -.715, 1.092, .068, .067), (0, -.765, 1.080, .050, .049), (0, -.79, 1.075, .036, .036)]), [(0, "cabeza")], n=26, lados=22)
OJO, RADIO_OJO = P(.0565, -.7020, 1.1060), .0190
CARA = espejo([bola((.0565, -.694, 1.1290), (.0200, .058, .0115), (17, 0, -10)), bola((.0580, -.692, 1.0800), (.0130, .034, .0090), (-6, 0, -8)), bola((.052, -.640, 1.060), (.034, .056, .036)), bola((.040, -.735, 1.058), (.020, .040, .017)),
               bola((.050, -.695, 1.085), (.020, .038, .013), (-10, 0, 0))]) + [bola((0, -.60, 1.03), (.060, .075, .060))]
CARA = [(puesta(V), t) for V, t in CARA]

ORO, NARANJA, ROJO, GRANATE = rgb(240, 178, 62), rgb(232, 112, 26), rgb(168, 34, 14), rgb(84, 14, 16)
PURPURA, VIOLETA, LAVANDA, BRONCE, UMBRA = rgb(70, 18, 100), rgb(104, 32, 150), rgb(160, 118, 210), rgb(134, 82, 34), rgb(46, 26, 18)


# ---------------------------------------------------------------- pinturas
def escamas_de_pluma(t, a, largo, ancho):
    """Plumitas encimadas como tejas: por dónde va de cada una, a qué distancia del cañón, y su número."""
    s, radio, best = t * largo, 360 / ancho, None
    for df in (-1, 0):
        f = np.floor(s) + df
        xx = a / radio + .5 * (f % 2)
        c = np.floor(xx + .5)
        dx = xx - c
        num = C._azar3(np.stack([f, c % ancho, f * 0], 1), 7)[:, 0]
        u = (s - f) / 1.75 + .07 * (num - .5)
        dentro = u < 1 - 1.9 * dx ** 2
        if best is None:
            best = [u, dx, num, dentro]
        else:
            k = ~best[3]
            best = [np.where(k, u, best[0]), np.where(k, dx, best[1]), np.where(k, num, best[2]), best[3]]
    return np.clip(best[0], 0, 1), best[1], best[2]


def cuerpo(q):
    """La piel de abajo: se la ve entre pluma y pluma, así que es el plumón oscuro. Y las patas peladas, con sus escudos."""
    Q, cual = q.P, q.cual
    de = lambda *x: np.isin(cual, [i for i, n in enumerate(NOMBRES) if n.startswith(x)])
    cuello, pata, dedo, ala = de("cuello"), de("muslo"), de("dedo"), de("ala")
    t = np.where((cual == 0) | cuello, 1 - q.t, q.t)
    u, dx, num = escamas_de_pluma(t, q.a, np.where(cuello, 16, 18), np.where(cuello, 16, np.where(cual == 0, 20, 9)))
    barba = np.sin((np.abs(dx) * 40 + u * 18) + num * 6)
    c = mez(mez(UMBRA, BRONCE, suave(.2, .95, u + .1 * barba)), mez(GRANATE * .7, ROJO, suave(.3, 1, u + .1 * barba)), suave(-.12, -.34, Q[:, 1]))
    c = mez(c, mez(GRANATE, rgb(206, 84, 24), suave(.3, 1, u)), ala * suave(.16, .34, np.abs(Q[:, 0])))
    c = c * (.60 + .35 * num)[:, None] * (.62 + .38 * suave(0, .4, u))[:, None]
    alto = .007 * u ** 1.3 - .004 * np.abs(dx) + .0006 * barba
    # las escamas: anchas y cruzadas adelante de la caña, como en un águila, y granitos atrás
    pel = np.clip(pata * suave(.225, .185, Q[:, 2]) + dedo, 0, 1)
    escudo = np.abs((np.where(dedo, q.t * 13, q.t * 62)) % 1 - .5) * 2
    adelante = np.where(dedo, suave(70, 45, np.abs(q.a)), suave(.35, -.2, q.N[:, 1]))
    e, ide = celdas(Q, .0085, 5)
    e = mez(suave(0, .45, e), suave(1, .72, escudo), adelante)
    piel = mez(rgb(120, 74, 26), rgb(226, 168, 62), .30 + .5 * e * (.6 + .4 * ide)) * (.82 + .3 * ruido(Q, .03, 4, 2))[:, None]
    c = mez(c, mez(piel, rgb(70, 40, 26), .75 * (1 - e)), pel)
    return Piel(c, alto * (1 - pel) + pel * .0030 * e, rug=.62 - .20 * pel * e, metal=.25 * (1 - pel) * suave(.4, 1, u))


def cabeza(q):
    """Terciopelo púrpura de plumitas cortas, tornasolado; la cera y los bordes del ojo, pelados; una raya de oro sobre la ceja."""
    Q = suelta_(q.P)
    x, y, z = np.abs(Q[:, 0]), Q[:, 1], Q[:, 2]
    u, dx, num = escamas_de_pluma(1 - q.t + .010 * ruido(Q, .010, 8, 2), q.a + 7 * ruido(Q, .010, 9, 2), 62, 52)
    pelusa = ruido(Q * [1, .35, 1], .0035, 12, 3)              # hebras cortas para atrás, y no una trama
    barba = np.sin((np.abs(dx) * 30 + u * 14) + num * 6)
    c = mez(mez(rgb(40, 8, 58), rgb(116, 36, 158), suave(.15, .95, u + .1 * barba)), rgb(196, 70, 130), suave(.72, 1, u) * suave(.45, .95, num) * .55)
    c = mez(c, mez(GRANATE, rgb(196, 62, 22), suave(.3, 1, u)), suave(-.60, -.55, y + .25 * (z - 1.06)))      # la nuca ya es melena
    d = np.linalg.norm(np.stack([x, y, z], 1) - OJO, axis=1)
    # lo pelado: el anillo del ojo y de ahí al pico
    lin = np.hypot((z - 1.093 + .10 * (y + .74)) / .026, (y + .745) / .046)
    pelo = np.clip(suave(.0345, .0275, d) + suave(1.05, .80, lin), 0, 1)
    arruga = ruido(Q * [1, 1, 2.4], .006, 3, 2)
    c = mez(c, mez(rgb(34, 14, 26), rgb(120, 56, 44), suave(-.5, .9, arruga)) * .8, pelo)
    aro = suave(.0060, .0020, np.abs(d - .0225))
    c = mez(c, rgb(150, 74, 30), aro * .35)
    ceja = suave(.009, .003, np.abs(z - 1.137 - .24 * (y + .69))) * suave(-.775, -.735, y) * suave(-.59, -.64, y) * suave(.012, .030, x)
    c = mez(c, ORO * (.72 + .4 * num)[:, None], ceja * .92)
    alto = (.0009 * u ** 1.2 - .0004 * np.abs(dx) + .0010 * pelusa) * (1 - pelo) + pelo * .0009 * arruga + .0022 * aro
    c = c * (.80 + (.20 * num + .42 * pelusa) * (1 - pelo))[:, None]
    return Piel(c, alto, rug=.60 - .16 * pelo, metal=.45 * (1 - pelo) * (1 - ceja), brilla=.10 * ceja)


def pluma(ancho, colorea, barbas=90, tajos=.30, corre=0.0, brilla=None, reino=None, tornasol=.5, pasa=.6, sem=0, alto=1.0, bandas=0.0, plumon=.0, rug=.46, cana=.3):
    """Una pluma en su lámina. ancho(u): medio ancho, de 0 a 1. corre: cuánto se corre el cañón del medio (las de volar son angostas adelante). plumon: hasta qué parte, desde la raíz, es
    plumón deshecho. colorea(u, l, n, x) recibe por dónde va, a cuánto del cañón (0 a 1 del ancho de ese lado), el número de esa barba y el lado."""
    def f(q):
        u, x = (q.uv[:, 0] - .005) / .99, (q.uv[:, 1] - .01) / .98 * 2 - 1
        eje = corre * suave(1.0, .55, u) + .012 * np.sin(u * 9 + sem)
        x = x - eje
        w0 = np.maximum(ancho(u) - np.sign(x) * eje, .02)
        lado = np.abs(x)
        l = np.clip(lado / w0, 0, 1.3)
        s = u * barbas - lado * barbas * .24                # salen para la punta, en diagonal
        n = np.floor(s)
        suya = C._azar3(np.stack([n, np.sign(x), n * 0], 1), 11 + sem)
        m = s / 3.1 + suya[:, 1] * .4
        mechon = C._azar3(np.stack([np.floor(m), np.sign(x), n * 0], 1), 12 + sem)
        w = w0 * (1 - tajos * (.22 * suya[:, 0] + .78 * mechon[:, 0] ** 2.4))
        filo = np.abs(s - n - .5) * 2
        fina = ruido(np.stack([s * 1.9, l * 2.2, np.sign(x) * 3 + sem], 1), 1.0, sem, 3)      # las barbillas: hebras, y no rayas parejas
        canon = suave(.052, .022, lado / np.maximum(1.10 - u, .12))
        raja = (mechon[:, 1] > .70) * suave(.20 + .25 * mechon[:, 2], .0, np.abs(m % 1 - .5) * 2) * suave(.30 + .4 * mechon[:, 2], .85, l)
        rec = suave(w, w - .07, lado) * (1 - raja)
        if plumon:                                          # abajo, hilos sueltos
            k = suave(plumon, plumon * .4, u)
            rec = rec * (1 - k * suave(.35, .75, filo) * suave(.1, .6, l))
        rec = np.clip(rec + canon * (u < .955), 0, 1)
        c = colorea(u, l, suya[:, 2], x)
        c = c * (.78 + .20 * suave(1, .25, filo) + .16 * (suya[:, 0] - .5) + .30 * fina)[:, None]
        if bandas:
            c = c * (1 - bandas * suave(.25, .75, np.sin(u * 46 - l * 3.2) * .5 + .5) * suave(.95, .3, l))[:, None]
        c = c * (.42 + .58 * suave(.0, .30, u))[:, None]   # la raíz queda abajo de las otras
        c = c * (1 - .30 * suave(.16, .02, lado))[:, None]
        c = mez(c, c * 1.25 + rgb(236, 170, 90) * .30, canon * cana)
        h = alto * (.0010 * (1 - filo ** 2) + .0011 * fina + .0085 * canon * (1 - .6 * u) - .006 * l ** 2)
        b = brilla(u, l, suya[:, 2]) if brilla else 0
        r = np.clip(reino(u, l, x), 0, 1) * (1 - .8 * canon) if reino else 0
        return Piel(c, h, rug=rug + .16 * suave(.3, 1, filo), metal=tornasol, brilla=b, reino=r, pasa=pasa * (1 - .8 * canon), recorte=rec)
    return f


def grado(u, *pasos):
    """Un color que va pasando por esos: (dónde, color)."""
    c = np.broadcast_to(pasos[0][1], (len(u), 3))
    for (a, _), (b, k) in zip(pasos, pasos[1:]):
        c = mez(c, k, suave(a, b, u))
    return c


redonda = lambda a, b, c=1.4, m=.9: lambda u: m * suave(-.03, .13, u) * (1 - suave(a, b, u) ** c)
FORMA = {"remera": lambda u: .90 * suave(-.03, .10, u) * (1 - suave(.70, 1.015, u) ** 1.5), "cob_v": redonda(.58, 1.02, 1.6), "cob_o": redonda(.55, 1.02, 1.7), "cue_a": redonda(.50, 1.02, 1.6), "cue_b": redonda(.45, 1.02, 1.5),
         "gol_r": lambda u: .72 * suave(-.04, .16, u) * (1 - suave(.22, 1.02, u)) ** .75, "gol_v": lambda u: .72 * suave(-.04, .16, u) * (1 - suave(.24, 1.02, u)) ** .72, "gol_o": lambda u: .60 * suave(-.04, .16, u) * (1 - suave(.15, 1.02, u)) ** .70}
FORMA["remera_b"] = lambda u: .94 * suave(-.03, .09, u) * (1 - suave(.80, 1.015, u) ** 1.6)

c_remera = lambda u, l, n, x: mez(grado(u + .05 * (n - .5) - .10 * l, (0, rgb(190, 60, 24)), (.22, rgb(156, 32, 62)), (.46, rgb(112, 26, 122)), (.70, rgb(74, 16, 88)), (.84, rgb(64, 12, 40)), (.94, rgb(120, 28, 14)), (1.0, rgb(214, 84, 20))), rgb(212, 96, 150), .30 * suave(.78, 1, l) * suave(.75, .5, u))
c_remera_b = lambda u, l, n, x: mez(grado(u + .05 * (n - .5) - .08 * l, (0, rgb(214, 88, 24)), (.30, rgb(180, 44, 44)), (.55, rgb(120, 28, 116)), (.84, rgb(82, 18, 88)), (.94, rgb(96, 20, 30)), (1.0, rgb(200, 72, 24))), rgb(236, 142, 70), .45 * suave(.72, 1, l) * suave(.9, .6, u))
c_cob_v = lambda u, l, n, x: mez(grado(u - .12 * l, (0, rgb(84, 18, 34)), (.40, rgb(122, 28, 112)), (.72, rgb(158, 40, 104)), (.95, rgb(222, 96, 60))), rgb(240, 146, 70), .40 * suave(.84, 1.0, np.maximum(l, u)))
c_cob_o = lambda u, l, n, x: mez(grado(u - .10 * l, (0, rgb(110, 22, 10)), (.36, rgb(200, 58, 12)), (.68, rgb(242, 128, 22)), (.95, rgb(255, 198, 74))), rgb(255, 214, 120), .40 * suave(.84, 1.0, np.maximum(l, u)))
c_cue_a = lambda u, l, n, x: mez(grado(u - .10 * l, (0, rgb(66, 30, 14)), (.42, rgb(126, 60, 20)), (.74, rgb(166, 86, 26)), (.96, rgb(216, 138, 50))), rgb(150, 44, 20), .35 * suave(.5, .9, n))
c_cue_b = lambda u, l, n, x: grado(u - .10 * l, (0, rgb(64, 10, 8)), (.42, rgb(168, 34, 8)), (.74, rgb(226, 88, 16)), (.96, rgb(255, 184, 64)))
c_gol_r = lambda u, l, n, x: mez(grado(u, (0, rgb(58, 8, 14)), (.35, rgb(142, 20, 14)), (.70, rgb(196, 50, 16)), (1, rgb(252, 160, 54))), rgb(60, 8, 12), .55 * suave(.35, .9, l) * suave(.9, .5, u))
c_gol_v = lambda u, l, n, x: mez(grado(u, (0, rgb(48, 10, 66)), (.35, rgb(112, 26, 132)), (.68, rgb(158, 28, 74)), (1, rgb(226, 82, 34))), rgb(40, 6, 40), .45 * suave(.35, .9, l) * suave(.9, .5, u))
c_gol_o = lambda u, l, n, x: mez(grado(u, (0, rgb(110, 26, 12)), (.35, rgb(206, 86, 18)), (.70, rgb(244, 160, 44)), (1, rgb(255, 222, 130))), rgb(140, 30, 12), .45 * suave(.35, .9, l) * suave(.9, .5, u))

# la de la cola: dientes que salen para la punta, sueltos unos de otros, y al final el ojo que arde
DIENTES = 15.0
OJO_U = .875


def diente(u, l0):
    """Qué tan adentro de su diente está: s, por dónde va; el diente es una lanza que nace en el cañón y termina más atrás."""
    s = u * DIENTES - l0 * 1.15
    return s, s - np.floor(s)


def a_cola(u):
    return np.clip(.10 + (.62 + .16 * suave(.2, .7, u)) * suave(.02, .16, u) * suave(.86, .74, u) + .92 * np.exp(-((u - OJO_U + .005) / .062) ** 2) * (u < OJO_U) + (u >= OJO_U) * .92 * (1 - suave(OJO_U, 1.0, u) ** 1.25) - .10 * suave(.9, 1, u), .02, 1)


def cola(q):
    u, x = (q.uv[:, 0] - .005) / .99, (q.uv[:, 1] - .01) / .98 * 2 - 1
    lado = np.abs(x)
    env = a_cola(u)
    s, f = diente(u + .012 * np.sign(x), lado)
    num = C._azar3(np.stack([np.floor(s), np.sign(x), s * 0], 1), 31)
    # de cada diente: ancho en la raíz, y arriba se afina hacia la punta
    g = np.clip(lado / np.maximum(env * (.80 + .20 * num[:, 0]), .02), 0, 1.4)
    abre = 1 - g ** 1.5
    diente_ = suave(-.02, .10, abre - np.abs(f - .52 + .10 * g) * 1.55 * (.45 + .55 * g)) * suave(.03, .09, u) * suave(OJO_U - .035, OJO_U - .075, u)
    barba = (u * 100 - lado * 15)
    hebra = ruido(np.stack([barba * 1.7, lado * 3, np.sign(x) * 3], 1), 1.0, 9, 3)
    filo = np.abs(barba % 1 - .5) * 2
    canon = suave(.060, .030, lado / np.maximum(1.1 - u, .2)) * (u < OJO_U)
    d = np.hypot((u - OJO_U) / np.where(u > OJO_U, .088, .050), lado / .62)              # la gota
    onda = ruido(np.stack([u * 40, x * 3.2, x * 0], 1), 1.0, 8, 3)
    rayo = ruido(np.stack([np.arctan2(x * .8, (u - OJO_U) * 9) * 9, d * 1.1, x * 0], 1), 1.0, 14, 3)      # las barbas del ojo salen en rueda
    ojo = suave(1.46, 1.20, d + (.22 * onda + .34 * rayo) * suave(.6, 1.3, d))
    # el color: el reino en los dientes, con la raíz oscura y el borde que ya se está prendiendo
    claro = (.16 + .84 * g ** 1.3) * (.74 + .30 * suave(1, .2, filo) + .42 * hebra) * (.72 + .56 * num[:, 1]) * (1.25 - .45 * np.abs(f - .5) * 2)
    c = np.ones((len(u), 3)) * (1.05 * claro)[:, None]
    borde = suave(.72, 1.02, g)
    c = mez(c, rgb(255, 150, 48), borde * .85)
    c = mez(c, mez(PURPURA, VIOLETA, suave(0, 1, filo)), suave(.20, .06, u))
    ojo_c = grado(d + .07 * rayo, (0, rgb(18, 6, 34)), (.20, rgb(38, 14, 74)), (.36, rgb(74, 24, 120)), (.52, rgb(120, 18, 40)), (.70, rgb(170, 44, 10)), (.90, rgb(150, 28, 8)), (1.2, rgb(110, 14, 4))) * (.80 + .45 * rayo)[:, None]
    c = mez(c, ojo_c, ojo)
    c = mez(c, rgb(240, 186, 96), canon * .85)
    arde = np.maximum(borde * .34 * diente_ * suave(.25, .8, u), ojo * suave(.42, 1.12, d + .22 * rayo) * .84)
    r = diente_ * (1 - .9 * borde) * (1 - ojo) * suave(.10, .22, u) * (1 - .85 * canon)
    return Piel(c, .0013 * (1 - filo ** 2 + hebra) * (1 - ojo) + .006 * canon - .004 * g ** 2, rug=.44, metal=.35 * (1 - ojo), brilla=arde, reino=np.clip(r, 0, 1), pasa=.7 * (1 - canon), recorte=np.clip(np.maximum(diente_, ojo) + canon, 0, 1))


def flama(q):
    """El diente suelto, para el bulto de la cola: el mismo color, con la punta prendida."""
    u, x = (q.uv[:, 0] - .005) / .99, (q.uv[:, 1] - .01) / .98 * 2 - 1
    x = x + .30 * np.sin(u * 2.6) * u - .10 * u
    lado = np.abs(x)
    w = .66 * suave(-.05, .22, u) * (1 - suave(.30, 1.02, u)) ** .8
    barba = u * 24 - lado * 6
    filo = np.abs(barba % 1 - .5) * 2
    w = w * (1 - .30 * C._azar3(np.stack([np.floor(barba / 3), np.sign(x), u * 0], 1), 5)[:, 0] ** 2)
    prende = suave(.55, .95, u + .15 * lado)
    c = mez(np.ones((len(u), 3)) * (.60 * (.45 + .55 * u) * (.76 + .32 * suave(1, .2, filo)))[:, None], rgb(255, 160, 56), prende)
    return Piel(c, .0010 * (1 - filo ** 2) - .003 * lado, rug=.45, metal=.3, brilla=.75 * prende, reino=(1 - prende) * suave(0, .12, u), pasa=.7, recorte=suave(w, w - .10, lado))


def cinta(raiz, medio, punta, arde, sem):
    def f(q):
        u, x = (q.uv[:, 0] - .005) / .99, (q.uv[:, 1] - .01) / .98 * 2 - 1
        l = np.abs(x)
        w = a_cinta(u) * (.88 + .10 * np.sin(u * 60 + np.sign(x) + sem))
        h = np.stack([u * 60 - l * 6, x * 2.5, x * 0 + sem], 1)
        ve = ruido(h * [1, 3, 1], 1.0, 3, 3)
        c = grado(u, (0, raiz), (.25, medio), (.80, medio), (1, punta)) * (.72 + .30 * ve + .34 * suave(.55, .0, l))[:, None]
        c = mez(c, punta, suave(.12, .02, l) * .5)
        return Piel(c, .003 * (1 - l ** 2) + .0016 * ve, rug=.34, metal=.55, recorte=suave(w, w - .16, l), pasa=.75, brilla=arde * suave(.70, 1, u) + .05 * suave(.12, .02, l))
    return f


a_cinta = lambda u: .86 * suave(-.02, .08, u) * (1 - .55 * suave(.15, .8, u)) * (1 - suave(.86, 1.01, u) * .97) + .30 * np.exp(-((u - .90) / .045) ** 2)


def cresta(q):
    """Un cañón de oro con su gota de lumbre en la punta."""
    u, x = (q.uv[:, 0] - .005) / .99, (q.uv[:, 1] - .01) / .98 * 2 - 1
    l = np.abs(x)
    w = a_cresta(u)
    filo = np.abs((u * 30 - l * 5) % 1 - .5) * 2
    gota = suave(.25, .95, u + .10 * ruido(np.stack([u * 30 - l * 5, x, u * 0], 1), 1.0, 3, 2))
    c = mez(grado(u, (0, rgb(120, 30, 16)), (.4, rgb(196, 84, 20)), (.8, rgb(240, 160, 50))), rgb(170, 50, 16), .5 * suave(.4, 1, l / np.maximum(w, .02)) * (1 - gota)) * (.78 + .28 * suave(1, .2, filo))[:, None]
    return Piel(c, .0008 * (1 - filo ** 2) - .003 * l, rug=.36, metal=.2, brilla=.05 + .72 * gota, pasa=.6, recorte=np.clip(suave(w, w - .14, l), 0, 1))


# una pluma angosta que se ensancha como una llama y termina en punta
a_cresta = lambda u: (.20 + .66 * suave(.10, .62, u)) * (1 - suave(.56, 1.01, u) ** .9)

PINTA = {
    "remera": pluma(FORMA["remera"], c_remera, 64, .22, corre=-.34, sem=1, tornasol=.85, pasa=.85, bandas=.24, cana=.75, brilla=lambda u, l, n: suave(.68, 1.0, u + .22 * (n - .5) + .05 * l) ** 1.3),
    "remera_b": pluma(FORMA["remera_b"], c_remera_b, 56, .18, corre=-.16, sem=2, tornasol=.8, pasa=.85, bandas=.24, cana=.6, brilla=lambda u, l, n: suave(.80, 1.02, u + .20 * (n - .5) + .04 * l) * .7),
    "cob_v": pluma(FORMA["cob_v"], c_cob_v, 36, .20, sem=3, tornasol=.7, pasa=.45, plumon=.25), "cob_o": pluma(FORMA["cob_o"], c_cob_o, 34, .20, sem=4, tornasol=.12, pasa=.45, plumon=.25, brilla=lambda u, l, n: .07 * suave(.85, 1, u)),
    "cue_a": pluma(FORMA["cue_a"], c_cue_a, 32, .48, sem=5, tornasol=.12, pasa=.35, plumon=.35, bandas=.12), "cue_b": pluma(FORMA["cue_b"], c_cue_b, 32, .30, sem=6, tornasol=.10, pasa=.4, plumon=.35),
    "gol_r": pluma(FORMA["gol_r"], c_gol_r, 46, .45, sem=7, tornasol=.10, pasa=.6, brilla=lambda u, l, n: .12 * suave(.75, 1, u)), "gol_v": pluma(FORMA["gol_v"], c_gol_v, 46, .45, sem=9, tornasol=.55, pasa=.5), "gol_o": pluma(FORMA["gol_o"], c_gol_o, 46, .45, sem=8, tornasol=.05, pasa=.6, brilla=lambda u, l, n: .22 * suave(.6, 1, u)),
    "cola": cola, "flama": flama, "lava": cinta(PURPURA, LAVANDA, rgb(255, 214, 220), .55, 1), "oro": cinta(rgb(150, 58, 14), rgb(236, 160, 44), rgb(255, 226, 130), .95, 2), "cresta": cresta}
FORMA |= {"cola": a_cola, "flama": lambda u: np.minimum(.20 + .85 * suave(-.1, .3, u) * (1 - .55 * suave(.6, 1, u)), 1), "lava": a_cinta, "oro": a_cinta, "cresta": a_cresta}
# el lugar de cada una en el mapa, y lo que mide de verdad (para que el relieve salga a escala)
HOJAS = {"remera": (.5, .07, .74, .13), "remera_b": (.5, .07, .52, .14), "cob_v": (.17, .07, .24, .11), "cob_o": (.17, .07, .16, .09), "cue_a": (.14, .07, .13, .08), "cue_b": (.14, .07, .13, .08), "gol_r": (.19, .07, .24, .07), "gol_v": (.19, .07, .24, .07), "gol_o": (.19, .07, .24, .07),
         "cola": (.72, .11, 1.9, .30), "flama": (.28, .11, .20, .09), "lava": (.36, .035, 1.9, .07), "oro": (.36, .035, 2.1, .07), "cresta": (.28, .035, .24, .05)}


# ---------------------------------------------------------------- las láminas
def tira(base, hacia, arriba, largo, ancho, forma, n=6, m=3, cae=.10, comba=.10, rola=0.0, abre=0.0, holgura=1.10):
    """Una pluma con su silueta: nace en base, va para hacia y se arquea hacia abajo (cae) y al costado (abre). Devuelve V, T y sus UV; de frente se la ve desde arriba."""
    hacia, arriba = unidad(P(*hacia)), P(*arriba)
    lado = unidad(np.cross(hacia, arriba))
    arr = np.cross(lado, hacia)
    r = math.radians(rola)
    lado, arr = lado * math.cos(r) + arr * math.sin(r), arr * math.cos(r) - lado * math.sin(r)
    u = np.linspace(0, 1, n)
    eje = P(*base) + hacia * u[:, None] * largo - arr * cae * largo * u[:, None] ** 2 + lado * abre * largo * u[:, None] ** 2
    return _lamina(eje, np.broadcast_to(lado, eje.shape), np.broadcast_to(arr, eje.shape), u, ancho, forma, m, comba, holgura)


def _medio_ancho(u, forma, holgura):
    # entre fila y fila la silueta no puede quedar por adentro del dibujo
    fino = np.linspace(0, 1, 121)
    v = forma(fino)
    cerca = np.abs(fino[None] - u[:, None]) <= .55 / max(len(u) - 1, 1)
    return np.clip((np.where(cerca, v[None], 0).max(1)) * holgura + .03, .06, 1)


def _lamina(eje, lado, arr, u, ancho, forma, m, comba, holgura=1.10):
    n = len(u)
    w = _medio_ancho(u, forma, holgura)
    x = np.linspace(-1, 1, m)
    V = eje[:, None] + lado[:, None] * (w[:, None] * x)[..., None] * ancho / 2 - arr[:, None] * ((w[:, None] * x) ** 2)[..., None] * ancho * comba
    uv = np.stack([np.broadcast_to(u[:, None], (n, m)), .5 + .5 * w[:, None] * x], -1).reshape(-1, 2)
    i = np.arange(n * m).reshape(n, m)
    a, b, c, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
    return V.reshape(-1, 3), np.concatenate([np.stack([a, c, b], 1), np.stack([a, d, c], 1)]), uv * [.99, .98] + [.005, .01]


otro = lambda h: h[:-2] + ("_d" if h.endswith("_i") else "_i") if h[-2:] in ("_i", "_d") else h


def por_cadena(c, s, l="_i"):
    """Cuánto manda cada hueso de una cadena a esa distancia de donde nace."""
    s, L = np.asarray(s, float), LARGOS[c]
    w = [suave(k * L - .45 * L, k * L + .45 * L, s) if k else np.ones(len(s)) for k in range(TRAMOS)]
    return {f"{c}_{k + 1}{l if c != 'cola' else ''}": w[k] - (w[k + 1] if k + 1 < TRAMOS else 0) for k in range(TRAMOS)}


def armar():
    e = C.Escultura("fenix", 9)
    e.propio_entero = True
    azar = np.random.default_rng(4)
    e.vertices, e.brotes = [], {"ala": [], "cola": [], "cinta": [], "cresta": [], "cuerpo": []}
    for n, (w, h, largo, ancho) in HOJAS.items():          # la hoja entera, que no va en ningún nivel: de ella se pinta el mapa
        V, t, uv = tira((0, 0, 3), (0, 1, 0), (0, 0, 1), largo, ancho, lambda u: u * 0 + 1, 2, 2, 0, 0)
        e.parte(n, V, t, {"cadera": 1}, PINTA[n], uv=uv, hoja=(n, w, h), sombra=False)
        e.partes[-1].desde, e.partes[-1].hasta = 9, 9

    def una(nombre, malla, pesos, nivel, suelta, tono, sx):
        V, t, uv = malla
        W = {(otro(h) if sx < 0 else h): k for h, k in pesos(V).items()}
        V = V * [sx, 1, 1]
        e.parte(nombre, V, t if sx > 0 else t[:, ::-1], W, PINTA[nombre], uv=uv, hoja=(nombre, *HOJAS[nombre][:2]), sombra=False, hasta=nivel, cuida=60)
        e.partes[-1].desde = nivel
        e.partes[-1].extra = np.stack([np.full(len(V), tono), (uv[:, 0] ** 1.5) * suelta], 1)

    def poner(nombre, hacer, pesos, niveles, suelta=.3, los_dos=True):
        """hacer(n, m) = su lámina con tantas filas y columnas. niveles = {nivel: (n, m)}."""
        for sx in ((1, -1) if los_dos else (1,)):
            tono = azar.random()
            for nivel, (n, m) in niveles.items():
                una(nombre, hacer(n, m), pesos, nivel, suelta, tono, sx)

    fijo = lambda w: lambda V: w

    # ------------ el ala: las remeras de la mano, en abanico y con los dedos abiertos; las del antebrazo; y las que cierran contra el cuerpo
    N = 10
    for k in range(N):
        f = k / (N - 1)
        a = math.radians(4 + 76 * (1 - f) ** 1.10)
        d = P(math.cos(a), math.sin(a), 0)
        l = .56 + .25 * math.sin(math.pi * min(.12 + f * .92, 1)) + .03 * f - .13 * max(1 - k / 3, 0)
        b = MUNECA * (1 - f) + MANO * f - d * .03 + P(0, .012, -.006 - .0038 * (N - k) - .022 * max(1 - k / 3, 0))
        hacer = lambda n, m, b=b, d=d, l=l, k=k: tira(b, d, (0, 0, 1), l, .150, FORMA["remera"], n, m, cae=.05 - .12 * min(k / 4, 1), comba=.10, rola=8, abre=-.13)
        q = hacer(9, 3)[0]
        eje = lambda V, b=b, d=d, l=l: np.clip((V - b) @ d / l, 0, 1)
        poner("remera", hacer, lambda V, eje=eje: (lambda s: {"mano_i": 1 - .9 * s, "punta_i": .9 * s})(suave(.25, .80, eje(V))), {0: (9, 5), 1: (5, 3), 2: (3, 3)}, suelta=.55)
        e.brotes["ala"].append(("punta_i", q[-2] * .92 + q[len(q) // 2] * .08))
    N = 12
    for k in range(N):
        f = (k + .3) / N
        b = CODO * (1 - f) + MUNECA * f + P(0, .0, -.012 - .003 * (N - k))
        a = math.radians(99 - 17 * f)
        hacer = lambda n, m, b=b, a=a, f=f: tira(b, (math.cos(a), math.sin(a), 0), (0, 0, 1), .47 + .08 * f + .02 * math.sin(k * 2.1), .150, FORMA["remera_b"], n, m, cae=.03, comba=.09, rola=7)
        poner("remera_b", hacer, fijo({"ante_i": 1.0}), {0: (7, 5), 1: (4, 3), 2: (3, 3)}, suelta=.40)
        if k % 3 == 1:
            e.brotes["ala"].append(("ante_i", hacer(8, 3)[0][-2]))
    for k in range(6):
        f = (k + .4) / 6
        b = HOMBRO * (1 - f) + CODO * f + P(-.03 * (1 - f), .02, -.012 - .003 * (6 - k))
        hacer = lambda n, m, b=b, f=f: tira(b, (.06 - .22 * (1 - f), 1, -.04 - .10 * (1 - f)), (0, 0, 1), .38 + .08 * f, .160, FORMA["remera_b"], n, m, cae=.06, comba=.10, rola=6)
        poner("remera_b", hacer, fijo({"ala_i": .50 + .50 * f, "pecho": .50 * (1 - f)}), {0: (7, 5), 1: (4, 3), 2: (3, 3)}, suelta=.3)
    # las que cubren sus raíces, encimadas en cuatro hileras por arriba y dos por abajo: de púrpura las de atrás, y de brasa a oro hacia el filo
    ejes = curva([HOMBRO + P(-.02, 0, .01), CODO * .5 + HOMBRO * .5 + P(0, .02, 0), CODO, MUNECA * .5 + CODO * .5 + P(0, -.02, 0), MUNECA, MANO, MANO + P(.10, .02, 0)], 240)
    HILERAS = (("cob_v", 20, .300, .120, .010, .020, 1), ("cob_v", 22, .215, .105, .021, .000, 1), ("cob_o", 26, .150, .088, .031, -.016, 1), ("cob_o", 30, .098, .068, .036, -.034, 1), ("cob_o", 30, .100, .066, .012, -.046, 0), ("cob_o", 36, .092, .070, .038, -.046, 1), ("cob_v", 18, .30, .125, -.028, .020, -1), ("cob_o", 20, .18, .105, -.036, -.008, -1))
    for hoja, n_, largo, ancho, z, atras, cara in HILERAS:
        for cada, niveles in ((1, {0: (6, 3) if n_ < 36 else (4, 3)}), (.72, {1: (3, 3)}), (.42, {2: (3, 2)})):
            n = max(int(n_ * cada), 5)
            if 2 in niveles and largo < .16 or 1 in niveles and cara < 0 and largo < .2:
                continue
            for k in range(n):
                f = (k + .5 + azar.uniform(-.12, .12)) / n
                b = ejes[int(np.clip(f, 0, 1) * 239)]
                a = math.radians(np.interp(f, [0, .3, .60, .82, 1], [104, 99, 88, 62, 16]) + azar.uniform(-4, 4))
                g = f * 6
                w = {"pecho": max(0, .5 - g), "ala_i": float(suave(0, .7, g) * suave(2.4, 1.6, g)), "ante_i": float(suave(1.6, 2.4, g) * suave(4.3, 3.7, g)), "mano_i": float(suave(3.7, 4.3, g))}
                hacer = lambda n, m, b=b, a=a, f=f: tira(b + P(0, atras, z - .003 * (k % 2)), (math.cos(a), math.sin(a), -.05 * cara), (0, 0, cara) if cara else (.3 * (f > .8), -.75, .66), largo * (1 - .18 * f) * (1 + .06 * math.sin(k * 5.1)), ancho / cada ** .8, FORMA[hoja], n, m, cae=.04 if cara > 0 else -.02 if cara else .25, comba=.16, rola=5)
                poner(hoja, hacer, fijo(w), niveles, suelta=.10)

    # ------------ la piel, y las plumas apoyadas en ella
    G = C.fundir([c.malla for c in CADENAS[:6]] + MUSCULOS, .009, 4)
    NG = C.M.normales(*G)
    bvh = BVHTree.FromPolygons(G[0].tolist(), G[1].tolist())

    def en_la_piel(p):
        q, n, f, _ = bvh.find_nearest(Vector(p))
        n = unidad(NG[G[1][f]].mean(0))
        return A(q), n

    pesos_de = lambda V: {h: w for h, w in e._puntos(CADENAS[:6], V, None, 5.0).W.items() if w.max() > .02}

    def flujo(p):
        q = e._puntos(CADENAS[:6], p[None], None, 5.0)
        r = P(0, 0, 0)
        for c in CADENAS[:6]:
            k = int(np.clip(q.donde[c.nombre][0][0], 0, 1) * 79)
            r = r + q.de[c.nombre][0] * (P(.15 * np.sign(p[0]), 1, -.12) if c.nombre.startswith("ala") else c.t[k] * (1 if c.nombre.startswith("muslo") else -1))
        return unidad(r + P(0, .0, -.06))

    def tapada(p, largo, ancho, hoja, sube, en_la_piel=en_la_piel, flujo=flujo):
        """Una pluma que sigue la piel: la raíz pegada, la punta que se levanta sobre la que sigue."""
        def hacer(n, m):
            u = np.linspace(0, 1, n)
            q, nn = en_la_piel(p)
            eje, lados, arr = [], [], []
            for k in range(n):
                d = flujo(q)
                d = unidad(d - nn * (d @ nn))
                eje.append(q + nn * (.004 + sube * u[k]))
                lados.append(np.cross(d, nn))
                arr.append(nn)
                q, nn = en_la_piel(q + d * largo / (n - 1))
            return _lamina(A(eje), A(lados), A(arr), u, ancho, FORMA[hoja], m, .22)
        return hacer

    r = np.random.default_rng(12)
    ar = np.linalg.norm(np.cross(G[0][G[1][:, 1]] - G[0][G[1][:, 0]], G[0][G[1][:, 2]] - G[0][G[1][:, 0]]), axis=1)
    for nivel, por, dibujo in ((0, 1.0, (4, 3)), (1, 1.42, (3, 3)), (2, 2.5, (3, 2))):
        van, radios = np.zeros((0, 3)), np.zeros(0)
        for i in r.choice(len(ar), 9000, p=ar / ar.sum()):
            p = G[0][G[1][i]].T @ r.dirichlet((1, 1, 1))
            y, z, x = p[1], p[2], abs(p[0])
            brazo = x > .20
            if brazo and (x > 1.06 or NG[G[1][i][0]][1] > .42 or nivel):
                continue
            if not brazo and (y < -.33 or z > .72 or y > .44 or z < .235):                  # el cuello lo tapa la melena; el brazo, sus hileras
                continue
            muslo = z < .36 and x > .035
            rad = (.034 if muslo and not brazo else .036 if brazo else .044 + .010 * suave(-.1, .3, y)) * por * (1.45 if NG[G[1][i][0]][2] < -.45 else 1)
            if len(van) and (np.linalg.norm(van - p, axis=1) < (radios + rad) / 2).any():
                continue
            van, radios = np.concatenate([van, p[None]]), np.append(radios, rad)
            frente = float(suave(.02, -.24, y))
            hoja = "cob_o" if brazo else "cue_b" if r.random() < .12 + .80 * frente else "cue_a"
            poner(hoja, tapada(p, rad * (2.9 if not muslo else 3.2), rad * 1.9, hoja, .012), pesos_de, {nivel: dibujo}, suelta=.06, los_dos=False)
    H = C.fundir([SESERA.malla] + CARA, .008, 3)
    NH = C.M.normales(*H)
    bvh_h = BVHTree.FromPolygons(H[0].tolist(), H[1].tolist())

    def en_la_cabeza(p):
        q, n, f, _ = bvh_h.find_nearest(Vector(p))
        return A(q), unidad(NH[H[1][f]].mean(0))
    BAJA = unidad(A(CUELLO.pts[3][:3]) - A(CUELLO.pts[5][:3]))              # para dónde va el cuello desde la cabeza
    ar = np.linalg.norm(np.cross(H[0][H[1][:, 1]] - H[0][H[1][:, 0]], H[0][H[1][:, 2]] - H[0][H[1][:, 0]]), axis=1)
    for nivel, por, dibujo in ((0, 1.0, (4, 3)), (1, 1.9, (3, 2))):
        van = np.zeros((0, 3))
        for i in r.choice(len(ar), 5000, p=ar / ar.sum()):
            p = H[0][H[1][i]].T @ r.dirichlet((1, 1, 1))
            q = suelta_(p)
            d = np.linalg.norm(q * [np.sign(q[0]), 1, 1] - OJO)
            if q[1] < -.758 + .5 * max(1.10 - q[2], 0) or d < .040 or q[1] < -.70 and q[2] < 1.115 and q[2] > 1.06 or q[1] > -.512 or NH[H[1][i][0]] @ BAJA > .90 or len(van) and np.linalg.norm(van - p, axis=1).min() < .0165 * por:
                continue
            van = np.concatenate([van, p[None]])
            chica = .55 + .65 * float(suave(-.755, -.61, q[1]))
            if q[1] > -.645:                                 # de la nuca y el cachete nacen las primeras de la melena, y tapan el borde: del púrpura al rojo
                g, nn = float(suave(-.645, -.53, q[1])), unidad(NH[H[1][i][0]])
                d = unidad(unidad(BAJA - nn * (nn @ BAJA)) + nn * (.10 + .16 * g))
                hacer = lambda n_, m, p=p, nn=nn, d=d, l=(.10 + .09 * g) * r.uniform(.88, 1.14), an=r.uniform(-14, 14): tira(p - d * .012 + nn * .003, d, nn, l, .052 * por ** .8, FORMA["gol_v"], n_, m, cae=.10, comba=.20, rola=an)
                poner("gol_v" if r.random() < .80 - .35 * g else "gol_r", hacer, lambda V: {h: w for h, w in e._puntos([TORSO, CUELLO], V, None, 5.0).W.items() if w.max() > .02}, {nivel: (5, 3) if nivel == 0 else (3, 3)}, suelta=.25, los_dos=False)
                continue
            poner("cob_v" if q[1] < -.60 or r.random() < .5 else "gol_r", tapada(p, .062 * chica * por ** .7, .036 * chica * por, "cob_v", .006, en_la_cabeza, lambda q: unidad(P(q[0] * 2.0, 1, -.55 if q[1] > -.50 else .10))), fijo({"cabeza": 1}), {nivel: dibujo}, suelta=.04, los_dos=False)
    # la melena: larga, de la nuca a los hombros, más despegada cuanto más atrás
    eje = curva(CUELLO.pts, 80)
    tn = unidad(np.gradient(eje[:, :3], axis=0))
    for nivel, filas, cada, dibujo in ((0, 17, 1.0, (6, 3)), (1, 11, .74, (4, 3)), (2, 7, .52, (3, 2))):
        for fila in range(filas):
            t = .97 - .86 * fila / (filas - 1)
            i = int(t * 79)
            c, ade = eje[i], -tn[i]
            nc = int((13 + 7 * (1 - t)) * cada)
            for k in range(nc):
                a = 2 * math.pi * (k + .5 * (fila % 2)) / nc + azar.uniform(-.16, .16)
                l = P(1, 0, 0)
                up = np.cross(l, ade) * -1
                n = unidad(l * math.sin(a) + up * math.cos(a))
                atras = .5 + .5 * n[1]                       # 1 en la nuca, 0 en la garganta
                b = c[:3] + n * c[3] * .86 - ade * .02
                hoja = "gol_o" if azar.random() < .20 + .30 * (fila % 3 == 1) else "gol_v" if azar.random() < 1.1 * (t - .72) / .25 else "gol_r"
                hacer = lambda n_, m, b=b, n=n, ade=ade, atras=atras, l=(.20 + .12 * (1 - t)) * azar.uniform(.86, 1.16), an=azar.uniform(-12, 12), hoja=hoja: tira(b, ade + n * (.26 + .42 * atras), n, l, .078 / cada ** .9, FORMA[hoja], n_, m, cae=.04 + .10 * atras, comba=.18, rola=an)
                poner(hoja, hacer, lambda V: {h: w for h, w in e._puntos([TORSO, CUELLO], V, None, 5.0).W.items() if w.max() > .02}, {nivel: dibujo}, suelta=.38, los_dos=False)

    # ------------ la cola: cinco plumas sueltas, con aire entre una y otra
    PLUMAS = ((0, 1.96, .040, 0), (11, 1.80, .022, .7), (23, 1.52, .004, 1))
    for k, (g, l, z, cost) in enumerate(PLUMAS):
        d = P(math.sin(math.radians(g)), math.cos(math.radians(g)), .01)
        b = P(.014 * k, .40, .462 + z)

        def pesos(V, b=b, cost=cost):
            s = V[:, 1] - .40
            r = {h: w * (1 - cost) for h, w in por_cadena("cola", s).items()} if cost < 1 else {}
            return r | ({h: w * cost for h, w in por_cadena("costa", s * 1.03).items()} if cost else {})
        hacer = lambda n, m, b=b, d=d, l=l, k=k: tira(b, d, (0, 0, 1), l, .235, a_cola, n, m, cae=.03 - .012 * k, comba=.12, rola=6 * (k > 0), abre=.035 * (k > 0), holgura=1.05)
        poner("cola", hacer, pesos, {0: (32, 5), 1: (19, 3), 2: (12, 3)}, suelta=.8, los_dos=k > 0)
        fin = hacer(36, 5)[0].reshape(36, 5, 3)[:, 2]
        e.brotes["cola"].append((f"cola_{TRAMOS}" if cost < .5 else f"costa_{TRAMOS}_i" if l > 1.7 else f"costa_{TRAMOS - 1}_i", fin[32]))
        for j in range(13):                                    # y los dientes que se levantan del cañón, para que tenga bulto
            u = .10 + .052 * j
            for lado in (1, -1):
                p = fin[int(u * 35)] * (1 - u * 35 % 1) + fin[int(u * 35) + 1] * (u * 35 % 1)
                sl = P(d[1], -d[0], 0) * lado
                sube = .42 * (1 if j % 2 else -.55)
                f = lambda n, m, p=p, sl=sl, sube=sube, d=d, j=j: tira(p, d + sl * .42 + P(0, 0, sube), P(0, 0, 1) - sl * .2, .135 + .02 * math.sin(j * 2.3), .062, FORMA["flama"], n, m, cae=.12, comba=.12, rola=20 * lado, abre=.10 * lado)
                poner("flama", f, pesos, {0: (4, 3)}, suelta=.5, los_dos=k > 0)
    # el nacimiento, de plumas púrpura que se afinan sobre los cañones, como en la lámina
    for nivel, n_, dibujo in ((0, 30, (6, 3)), (1, 18, (3, 3)), (2, 9, (3, 2))):
        for k in range(n_):
            a = k * 2.39996
            f = (k + .5) / n_
            n = P(math.sin(a), 0, math.cos(a))
            b = P(0, .26 + .17 * f, .455) + n * (.105 - .070 * f)
            hacer = lambda n1, m, b=b, n=n, f=f: tira(b, P(n[0] * .20, 1, n[2] * .05), n, .30 + .16 * f, .095 * (30 / n_) ** .5, FORMA["cob_v"], n1, m, cae=.03, comba=.2)
            poner("cob_v", hacer, lambda V: {"cadera": 1 - suave(.42, .62, V[:, 1])} | {h: w * suave(.42, .62, V[:, 1]) for h, w in por_cadena("cola", V[:, 1] - .40).items()}, {nivel: dibujo}, suelta=.2, los_dos=False)
    # las cintas: dos lavanda y dos de oro, que andan por su cuenta
    for c, largo, ancho, sale, giro in (("lava", 1.96, .062, .10, .7), ("oro", 2.12, .046, -.05, -.9)):
        def hacer(n, m, c=c, largo=largo, ancho=ancho, sale=sale, giro=giro):
            u = np.linspace(0, 1, n)
            eje = A([sale_de(c, s * largo) for s in u]) + np.stack([sale * np.sin(u * 5.2) * u, u * 0, .045 * np.sin(u * 7.5 + sale * 9) * u], 1)
            t = unidad(np.gradient(eje, axis=0))
            l0 = unidad(np.cross(t, (0, 0, 1)))
            g = giro * np.sin(u * 6.0) * .9
            up = np.cross(l0, t)
            l = l0 * np.cos(g)[:, None] + up * np.sin(g)[:, None]
            return _lamina(eje, l, np.cross(l, t), u, ancho, a_cinta, m, .12)
        poner(c, hacer, lambda V, c=c: por_cadena(c, (V[:, 1] - RUMBOS[c][1]) / math.cos(math.radians(RUMBOS[c][3]))), {0: (46, 3), 1: (30, 2), 2: (18, 2)}, suelta=.9)
        e.brotes["cinta"].append((f"{c}_{TRAMOS}_i", hacer(46, 3)[0].reshape(46, 3, 3)[42, 1]))
    # la corona
    for k in range(9):
        for lado in ((1,) if k == 0 else (1, -1)):
            f = k / 8
            b = P(lado * (.006 + .030 * f), -.690 + .062 * f, 1.171 - .010 * f)
            hacer = lambda n, m, b=puesta(b), lado=lado, f=f, s=azar.uniform(-1, 1, 3): tira(b, P(lado * (.04 + .55 * f) + .06 * s[0], .62 + .50 * f + .10 * s[1], 1.0 - .55 * f), P(lado * .2, -1, .5), (.29 - .10 * f) * (1 + .26 * s[2]), .040, a_cresta, n, m, cae=.32 + .08 * s[1], comba=.05, abre=.06 * s[0])
            poner("cresta", hacer, lambda V: (lambda s: {"cabeza": 1 - s, "cresta": s})(suave(1.17, 1.30, suelta_(V)[:, 2] + .5 * (suelta_(V)[:, 1] + .66))), {0: (9, 3), 1: (5, 3), 2: (4, 2)}, suelta=.30, los_dos=False)
            if lado > 0 and k % 2 == 0:
                e.brotes["cresta"].append(("cresta", hacer(9, 3)[0].reshape(9, 3, 3)[7, 1]))
    e.brotes["cuerpo"] = [("pecho", P(0, -.12, .62)), ("cadera", P(0, .20, .55)), ("cuello_3", P(0, -.38, .80)), ("ala_i", P(.30, .05, .64)), ("ante_i", P(.62, .05, .66)), ("mano_i", P(1.0, .1, .67)), ("cola_2", P(0, .9, .47)), ("cola_4", P(0, 1.5, .47)), ("costa_3_i", P(.3, 1.1, .46))]

    # ------------ lo esculpido
    e.cuerpo("cuerpo", CADENAS, MUSCULOS, grano=.0062, tris=5200, pintar=cuerpo, denso=.75, cuida=lambda q: 1 + 6 * suave(.24, .17, q.P[:, 2]))
    e.cuerpo("cabeza", [SESERA], CARA, grano=.0046, tris=3000, pintar=cabeza, alisa=3, denso=2.4, cuida=8)
    # el pico: gancho de rapaz, con lomo, y su cera
    lomo = lambda t, g: 1 + .10 * math.cos(math.radians(g)) ** 8 * (1 - t) - .16 * (abs(g - 180) < 60)
    V, t = cano([(0, -.748, 1.084, .040, .040), (0, -.785, 1.095, .036, .038), (0, -.822, 1.086, .027, .031), (0, -.849, 1.060, .016, .021), (0, -.858, 1.029, .008, .011), (0, -.853, 1.004, .001, .002)], 20, 18, forma=lomo)

    def pico(q):
        q = C.types.SimpleNamespace(P=suelta_(q.P), uv=q.uv)
        u, a = q.uv[:, 0], q.uv[:, 1] * 2 * math.pi
        crece = np.sin(u * 95 + 2.4 * ruido(q.P, .02, 2)) * .5 + .5
        raya, mancha = ruido(q.P * [3, .5, .5], .010, 21, 3), ruido(q.P, .020, 22, 4)        # rayitas a lo largo y manchas: es cuerno gastado
        cera = suave(.27, .20, u + .03 * np.cos(a))
        c = grado(u, (.18, rgb(222, 160, 60)), (.42, rgb(176, 100, 36)), (.66, rgb(82, 46, 28)), (.9, rgb(24, 16, 16))) * (.88 + .10 * crece + .20 * raya + .34 * mancha)[:, None]
        c = mez(c, rgb(246, 188, 40) * (.86 + .2 * ruido(q.P, .008, 7, 2))[:, None], cera)
        nariz = suave(1.15, .75, np.hypot((u - .155) / .038, (np.abs(np.abs(q.P[:, 0]) - .034) + np.abs(q.P[:, 2] - 1.108)) / .013))
        c = mez(c, rgb(22, 10, 10), nariz)
        return Piel(c, .0004 * crece * (1 - cera) + .0007 * raya + .0005 * ruido(q.P, .009, 11, 3) + .0022 * cera - .005 * nariz, rug=.44 + .12 * cera - .08 * suave(.6, 1, u) + .16 * mancha)
    corto = lambda V: (V - P(0, -.748, 1.080)) * .75 + P(0, -.748, 1.080)
    e.parte("pico", puesta(corto(V)), t, {"cabeza": 1}, pico, uv=C.lateral(20, 18), denso=2.2, cuida=6)
    V, t = cano([(0, -.748, 1.058, .035, .022), (0, -.785, 1.058, .030, .019), (0, -.815, 1.055, .020, .013), (0, -.835, 1.052, .004, .004)], 10, 12)
    e.parte("pico", puesta(corto(V)), t, {"cabeza": 1}, pico, uv=C.lateral(10, 12), denso=1.5, cuida=3, hasta=1)
    for sx in (1, -1):
        o = puesta(OJO * [sx, 1, 1])
        V, t = bola(o, RADIO_OJO * CRECE, n=9)

        def ojo(q, o=o, sx=sx):
            mira = unidad(P(sx * .86, -.50, .10))
            d = unidad(q.P - o)
            z = np.degrees(np.arccos(np.clip(d @ mira, -1, 1)))
            fibra = ruido(np.stack([np.degrees(np.arctan2(d[:, 2], d[:, 1])) * .16, z * .03, z * 0], 1), 1.0, 5, 3)
            c = grado(z + 3 * fibra, (20, rgb(255, 206, 70)), (32, rgb(250, 136, 18)), (44, rgb(150, 36, 8)), (50, rgb(16, 6, 6)))
            pupila = suave(22, 18, z)
            return Piel(mez(c, rgb(4, 2, 4), pupila), 0, rug=.07, brilla=.26 * suave(20, 26, z) * suave(48, 34, z) * (.8 + .4 * fibra))
        e.parte("ojo", V, t, {"cabeza": 1}, ojo, denso=3.0, cuida=3, hasta=1)
        # las uñas: claras, como en la lámina, y con la punta oscura
        for d, l, c in DEDOS:
            q = PIE + d * l
            pts = [q + d * -.012 + P(0, 0, -.004), q + d * .022 + P(0, 0, .002), q + d * .048 + P(0, 0, -.022), q + d * .050 + P(0, 0, -.054)]
            V, t = cano([(*(x * [sx, 1, 1]), r, r) for x, r in zip(pts, (.0105, .0110, .0075, .0008))], 9, 8)
            una_ = lambda q: Piel(grado(q.uv[:, 0], (.1, rgb(214, 200, 172)), (.55, rgb(150, 126, 100)), (.95, rgb(36, 26, 26))) * (.9 + .16 * ruido(q.P * [1, 1, .3], .006, 3, 2))[:, None], .0004 * ruido(q.P, .006, 3), rug=.26)
            e.parte("uña", V, t, {"garra_i" if sx > 0 else "garra_d": 1}, una_, uv=C.lateral(9, 8), denso=.9, hasta=1)
    return e


# ---------------------------------------------------------------- lo que lleva cada vértice: su tono, cuánto cielo ve, y qué tan suelto está
def anotar_vertices(e):
    from mathutils.kdtree import KDTree
    van = [p for p in e.partes if getattr(p, "desde", 0) < 9]
    dato = [getattr(p, "extra", np.tile([.5, 0], (len(p.V), 1))) for p in van]
    opaco = {k: BVHTree.FromPolygons(*(lambda j: (j[0].tolist(), j[1].tolist()))(C.juntar([(p.V, p.T) for p in van if getattr(p, "desde", 0) <= k <= p.hasta]))) for k in range(3)}
    V = np.concatenate([p.V for p in van])
    N = np.concatenate([C.M.normales(p.V, p.T) for p in van])
    de = np.concatenate([np.full(len(p.V), max(getattr(p, "desde", 0), 0)) for p in van])
    dato = np.concatenate(dato)
    rayos = 8 if C.BORRADOR else 22
    i = np.arange(rayos) + .5
    z = 1 - .92 * i / rayos
    a = i * 2.39996
    D = np.stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z], 1)
    ve = np.empty(len(V))
    for k in range(len(V)):
        n = N[k]
        t = unidad(np.cross(n, (1, 0, 0) if abs(n[0]) < .7 else (0, 1, 0)))
        d = D[:, :1] * t + D[:, 1:2] * np.cross(n, t) + D[:, 2:] * n
        o = Vector(V[k] + n * .009)
        s = 0.0
        for q, w in zip(d, z):
            h = opaco[de[k]].ray_cast(o, Vector(q), .30)[3]
            s += w * (1 if h is None else (h / .30) ** .6)
        ve[k] = s
    ve /= z.sum()
    arbol = KDTree(len(V))
    for k, p in enumerate(V.tolist()):
        arbol.insert(p, k)
    arbol.balance()
    antes = C._al_juego

    def al_juego(nivel, m, nombres, esq):
        import bpy
        antes(nivel, m, nombres, esq)
        i = A([arbol.find(p)[1] for p in m["V"].tolist()])
        c = np.stack([dato[i, 0], ve[i], dato[i, 1], np.full(len(i), .4)], 1)
        bpy.data.objects[nivel].data.color_attributes["Color"].data.foreach_set("color", np.clip(c, 0, 1).astype(np.float32).ravel())
    C._al_juego = al_juego


def brotes(e):
    """De dónde salen las brasas, en los ejes de Godot: metadata/brotes = {parte: [hueso, lugar, hueso, lugar...]}, con los dos lados."""
    r = []
    for n, van in e.brotes.items():
        q = []
        for h, p in van:
            for sx, k in ((1, h), (-1, otro(h))) if h != otro(h) or abs(p[0]) > .02 else ((1, h),):
                q.append(f'"{k}", Vector3({p[0] * sx:.3f}, {p[2]:.3f}, {-p[1]:.3f})')
        r.append(f'"{n}": [{", ".join(q)}]')
    return "metadata/brotes = {" + ", ".join(r) + "}\n"


# ---------------------------------------------------------------- los movimientos
TAU = 2 * math.pi
sen = lambda f, corre=0.0: math.sin(TAU * (f - corre))


def los_dos(p):
    r = {}
    for h, v in p.items():
        r[h] = v
        if h.endswith("_i"):
            g, va = v if isinstance(v[0], tuple) else (v, None)
            g = (g[0], -g[1], -g[2])
            r[h[:-2] + "_d"] = (g, (-va[0], va[1], va[2])) if va else g
    return r


def aleteo(f, fuerza=1.0, base=8.0):
    """Baja con el ala abierta y de golpe; sube plegada, y la punta llega siempre tarde."""
    x = f % 1
    g = x / .46 * .5 if x < .46 else .5 + (x - .46) / .54 * .5
    alto, vel = math.cos(TAU * g), math.sin(TAU * g)
    sube = max(-vel, 0) ** 1.2
    tarde = math.sin(TAU * (g - .10))
    return {"ala_i": (-6 * vel * fuerza, -(base + 34 * alto * fuerza), -12 * sube * fuerza), "ante_i": (0, -(11 * math.cos(TAU * (g - .09)) * fuerza - 22 * sube * fuerza), 26 * sube * fuerza),
            "mano_i": (6 * vel * fuerza, -(-14 * vel * fuerza + 6 * alto * fuerza), -32 * sube * fuerza), "punta_i": (5 * tarde * fuerza, 20 * tarde * fuerza, -9 * sube * fuerza)}


def onda(f, cola, cinta, sube, lento=None, ladea=0.0):
    """El cuerpo cuelga de las alas: sube cuando bajan. La cola y las cintas repiten el envión, cada tramo después del anterior. lento = una vuelta entera del clip, para lo que va de costado."""
    lento = f if lento is None else lento
    r = {"cadera": ((-2.4 * sen(f, .3), 0, 0), (0, 0, -sube * math.cos(TAU * (f - .06)))), "pecho": (2.2 * sen(f, .22), 0, 0)}
    for k in range(1, 5):
        r[f"cuello_{k}"] = ((2.0, 1.4, -1.2, -2.0)[k - 1] * sen(f, .26 + .04 * k), 0, 0)
    for k in range(1, TRAMOS + 1):
        m = .55 + .16 * k
        r[f"cola_{k}"] = (cola * m * sen(f, .22 + .115 * k), 0, ladea * m * sen(lento, .10 * k))
        r[f"costa_{k}_i"] = (cola * m * sen(f, .28 + .125 * k), 0, .9 * cola * sen(lento, .15 + .13 * k) * m)
        r[f"lava_{k}_i"] = (cinta * m * sen(f, .18 + .17 * k), 0, 1.15 * cinta * m * sen(lento, .40 + .19 * k))
        r[f"oro_{k}_i"] = (1.1 * cinta * m * sen(f, .55 + .16 * k), 0, .8 * cinta * m * sen(lento, .05 + .21 * k))
    r["cabeza"] = (-1.5 * sen(f, .4), 0, 0)
    r["cresta"] = (9 * sen(f, .52), 0, 0)
    r["muslo_i"], r["pata_i"], r["garra_i"] = (4 * sen(f, .4), 0, 0), (5 * sen(f, .5), 0, 0), (14 + 6 * sen(f, .6), 0, 0)
    return r


def vaiven(p, f, grados):
    """La cola entera se hamaca de costado como una cinta en el aire: la misma ola para las cinco plumas, que baja del nacimiento a la punta, y en las de afuera llega un poco más tarde. Las
    cintas la siguen más flojas. Va después de los_dos(), porque no es un movimiento espejado."""
    for k in range(1, TRAMOS + 1):
        for c, tarde, cuanto in (("cola", 0, 1), ("costa", .035, 1), ("lava", .12, 1.35), ("oro", .17, 1.5)):
            for l in ("",) if c == "cola" else ("_i", "_d"):
                g, va = (lambda v: v if isinstance(v[0], tuple) else (v, None))(p[f"{c}_{k}{l}"])
                g = (g[0], g[1], g[2] + grados * cuanto * (.55 + .13 * k) * sen(f, tarde + .125 * k))
                p[f"{c}_{k}{l}"] = (g, va) if va else g
    return p


def quieto(f, t):
    """Se sostiene en el aire casi parado, con el pecho en alto: dos aleteos, uno hondo y uno más corto, y mira para los dos lados."""
    p = {**aleteo(2 * f, .92 + .10 * math.cos(TAU * f), 13), **onda(2 * f, 3.6, 5.0, .060, f, 1.6)}
    p["cadera"] = ((-22 + p["cadera"][0][0], 1.5 * sen(f, .2), 0), p["cadera"][1])
    for k, g in enumerate((-10, -4, 9, 14), 1):           # en ese: el pecho afuera y la cabeza recogida
        c = p[f"cuello_{k}"]
        p[f"cuello_{k}"] = (c[0] + g, 0, 5 * sen(f, .03 * k))
    for k in range(1, TRAMOS + 1):
        for n in (f"cola_{k}", f"costa_{k}_i"):
            c = p[n]
            p[n] = (c[0] + (1.5, 3, 4, 4, 5, 6)[k - 1], 0, c[2])
        for n in (f"lava_{k}_i", f"oro_{k}_i"):
            c = p[n]
            p[n] = (c[0] + 3, 0, c[2])
    p["cabeza"] = (p["cabeza"][0] + 13, 0, 16 * sen(f, .16))
    p["muslo_i"], p["pata_i"] = (8 + 3 * sen(2 * f, .4), 0, 0), (-10 + 4 * sen(2 * f, .5), 0, 0)
    return vaiven(los_dos(p), f, 9)


def caminar(f, t):
    p = {**aleteo(f, 1.0, 7), **onda(f, 2.8, 5.2, .050, f, .8)}
    for k, g in enumerate((15, 13, 8, 4), 1):                 # estira el cuello para adelante, y la cabeza queda mirando el camino
        c = p[f"cuello_{k}"]
        p[f"cuello_{k}"] = (c[0] + g, 0, 0)
    p["cabeza"] = (p["cabeza"][0] - 34, 0, 0)
    p["muslo_i"], p["pata_i"], p["garra_i"] = (62 + 3 * sen(f, .4), 0, 0), (48, 0, 0), (44, 0, 0)      # las patas, recogidas para atrás
    return vaiven(los_dos(p), f, 6.5)


def morir(f, t):
    """Se yergue, abre las alas arriba, y se consume: el pecho cae y las alas se cierran sobre él mientras se vuelve ceniza (las llamas las pone fenix3d.gd)."""
    q, cae = float(suave(0, .30, f)), float(suave(.42, 1.0, f))
    p = {**aleteo(.02 + .06 * f, 1.0, 13), **onda(.35 * f, 3 * (1 - cae), 5, 0)}
    p["cadera"] = ((-22 - 20 * q + 34 * cae, 0, 0), (0, 0, .16 * q - .62 * cae * cae))
    p["ala_i"] = (0, -(47 + 12 * q - 52 * cae), 6 * q + 10 * cae)
    p["ante_i"], p["mano_i"], p["punta_i"] = (0, 4 * q + 20 * cae, 30 * cae), (0, 2 * q + 18 * cae, -46 * cae), (0, -10 * q + 26 * cae, 0)
    for k in range(1, 5):
        p[f"cuello_{k}"] = (-7 * q + 20 * cae, 0, 0)
    p["cabeza"] = (-10 * q + 16 * cae, 0, 0)
    for k in range(1, TRAMOS + 1):
        for n in (f"cola_{k}", f"costa_{k}_i"):
            c = p[n]
            p[n] = (c[0] + 3 - 4 * q - 5 * cae, 0, c[2] * (1 - cae))
    return los_dos(p)


if __name__ == "__main__":
    e = armar()
    for k in range(3):
        n = {}
        for p in e.partes:
            if getattr(p, "desde", 0) <= k <= p.hasta:
                n[p.nombre] = n.get(p.nombre, 0) + len(p.T)
        print(f"  nivel {k}: {sum(n.values())} antes de achicar: {n}", flush=True)
    if os.environ.get("MIRAR"):
        e.partes = [p for p in e.partes if getattr(p, "desde", 0) == int(os.environ.get("NIVEL", 0))]
        C.mirar(e, os.environ["MIRAR"], float(os.environ.get("ANCHO", 4.2)))
        sys.exit()
    fenix_brotes.pintar()
    anotar_vertices(e)
    e.sacar(HUESOS, {"quieto-loop": (3.0, quieto), "caminar-loop": (.9, caminar), "morir": (1.8, morir)}, paso=2.4, sombreador="fenix", datos=brotes(e))
