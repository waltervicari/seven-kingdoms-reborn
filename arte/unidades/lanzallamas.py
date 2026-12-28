"""El lanzallamas («Spitfire»). El dibujo del mapa y la lámina: cuatro ruedas anchas con púas y mazas de hierro; en el medio, una caldera redonda de borde brillante, llena de
brasas, encajonada entre pilas de troncos con púas; barandas a los costados, también con púas para afuera; y al frente un pico de hierro que se abre, con la boca del color
del reino. No lleva gente. En la lámina y en el ícono la caldera arde, y acá también. Al atacar, el pico escupe fuego y la caldera se aviva.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import armas as A
from armas import ARRIBA, V, X, atado, clavo, llamarada, madero, malla, onda, pieza, pintada, por, pua, rodar, rueda, sale, tubo_de_hierro, uvr, zuncho

T = A.T

R, EJES = .178, (-.370, .360)
RUEDAS = {"rueda_1": (-.262, EJES[0]), "rueda_2": (.262, EJES[0]), "rueda_3": (-.250, EJES[1]), "rueda_4": (.250, EJES[1])}
OLLA, BORDE = (0, .040), .615                              # el medio de la caldera (x, y) y la altura de su borde
BOCA = (-.640, .640)                                       # la punta del pico (y, z)
PASO = 2 * math.pi * R
FUEGOS = {"fuego_1": (-.045, .015), "fuego_2": (.055, .055), "fuego_3": (.0, .115)}

HUESOS = {"chasis": ((0, 0, .20), None), "caldera": ((0, .10, .36), "chasis"), "chorro": ((0, BOCA[0] + .05, BOCA[1] - .012), "caldera"), "chorro_2": ((0, BOCA[0] + .05, BOCA[1] - .012), "caldera"),
          **{n: ((x, y, R), "raiz") for n, (x, y) in RUEDAS.items()}, **{n: ((x, y + OLLA[1], BORDE - .075), "caldera") for n, (x, y) in FUEGOS.items()}}
A.ESCONDIDOS |= {"chorro", "chorro_2"}
A.LUZ |= {"chorro", "chorro_2", "brasas", *FUEGOS}
HUESOS["brasas"] = ((0, OLLA[1], BORDE - .08), "caldera")


@pieza
def chasis(m):
    with m.en("chasis"):
        for s in (-1, 1):
            madero(m, (s * .092, -.500, .205), (s * .092, .510, .205), .056, .078, A.VIEJO)
            # las barandas de los costados: dos troncos cada una, con púas para afuera
            for k, (z, x, r) in enumerate(((.262, .438, .034), (.332, .428, .031))):
                a, b = V((s * x, -.150, z)), V((s * x, .335 - .03 * k, z))
                m.tubo(a, b, r, r * .95, 7, reg="viga", tono=por((1.30, 1.10, .90), m.r.uniform(.9, 1.1)), segs=2, combado=.004)
                for t in (.10, .90):
                    atado(m, a, b, t, r, 2, .010)
            for i in range(4):
                pua(m, (s * .455, -.095 + .125 * i, .305), (s, 0, .10), .118, .022)
            for y in (-.115, .300):
                madero(m, (s * .080, y, .282), (s * .420, y, .286), .050, .050, .9)
                zuncho(m, (s * .080, y, .282), (s * .420, y, .286), .86, .050, .050, .030)
        for y in EJES:
            m.tubo((-.405, y, R), (.405, y, R), .028, n=7, reg="madero", tono=.8)
        for y in (-.500, .515):
            pintada(m, (-.150, y, .215), (.150, y, .215), .056, .074)
        for i in range(2 if malla.BAJO else 5):                                             # el piso donde se apoya la caldera
            k = 2 if malla.BAJO else 5
            m.tubo((-.075 + .150 * i / (k - 1), -.20, .270), (-.075 + .150 * i / (k - 1), .290, .270), .021 if k > 2 else .040, n=6, reg="madero", tono=.8)


@pieza
def caldera(m):
    c = lambda z: V((*OLLA, z))
    with m.en("caldera"):
        # la olla, con el borde grueso y brillante; adentro, negra de hollín
        alto = BORDE - .300
        tubo_de_hierro(m, c(.300), c(BORDE), [(0, .120), (.10, .165), (.42, .198), (.80, .205), (.90, .222), (1.0, .222)], 16, tono=lambda f: .62 + .75 * max(0, f - .7) / .3)
        A._vuelta(m, c(0), A.V((0, 0, 1)).to_track_quat("Z", "Y").to_matrix(), [(.222, BORDE), (.182, BORDE)], 8 if malla.BAJO else 16, "fundido", (1.55, 1.52, 1.48), None)
        tubo_de_hierro(m, c(BORDE - .10), c(BORDE), [(0, .176), (1, .182)], 16, tono=lambda f: .30 + .55 * f, adentro=True)
        if not malla.BAJO:
            for i in range(10):
                g = 2 * math.pi * (i + .5) / 10
                clavo(m, c(BORDE - .055) + V((math.cos(g), math.sin(g), 0)) * .206, (math.cos(g), math.sin(g), 0), .011, 1.6)
        # las pilas de troncos que la abrazan, con púas que miran para atrás, como en la lámina
        for s in (-1, 1):
            for k, (z, x, r) in enumerate(((.350, .235, .036), (.425, .250, .036), (.500, .246, .034))):
                a, b = V((s * x, -.190 + .02 * k, z)), V((s * x, .270 - .01 * k, z))
                m.tubo(a, b, r, r * .96, 7, reg="viga", tono=por((1.20, 1.02, .84), m.r.uniform(.85, 1.2)), segs=2, combado=.004)
                for t in (.12, .88) if k != 1 else ():
                    zuncho_redondo(m, a, b, t, r)
                if k != 1:
                    pua(m, b - V((0, .002, 0)), (0, 1, .04), .100, .028)
                    if not malla.BAJO:
                        for j in range(2):
                            pua(m, a.lerp(b, .36 + .30 * j) + X * s * r * .95, (s, .15, .25), .060, .016)
        for y in (-.175, .235):                                                              # y los travesaños que las juntan
            pintada(m, (-.290, y, .545), (.290, y, .545), .048, .040)
            for s in (-1, 1):
                clavo(m, (s * .250, y, .565), ARRIBA, .013)
        # el pico: tres tramos de hierro, cada vez más abierto, y la boca pintada
        a, b = V((0, OLLA[1] - .150, .505)), V((0, *BOCA))
        tubo_de_hierro(m, a, b, [(0, .060), (.10, .066), (.105, .076), (.17, .076), (.175, .066), (.40, .066), (.405, .076), (.47, .076), (.475, .068), (.70, .080)], 12, tono=1.35)
        d = (b - a)
        tubo_de_hierro(m, a + d * .68, b, [(0, .083), (.62, .098), (.80, .112), (1.0, .114)], 12, reg="pintado", tono=1.15, x=1.0)
        A._vuelta(m, b, d.to_track_quat("Z", "Y").to_matrix(), [(.114, 0), (.090, 0)], 6 if malla.BAJO else 12, "fundido", (1.4, 1.36, 1.3), None)
        tubo_de_hierro(m, a + d * .80, b, [(0, .070), (1, .090)], 12, reg="hueco", tono=1.5, adentro=True)
        g = d.normalized()
        q = b - g * .09
        n = 6 if malla.BAJO else 10
        u, v = X, g.cross(X)
        m.cara([q + u * .074 * math.cos(6.283 * i / n) + v * .074 * math.sin(6.283 * i / n) for i in range(n)], [uvr("hueco", .1, .05)] * n, g, (1, 1, 1))
        for s in (-1, 1):                                                                    # las dos barras que lo sostienen
            m.tubo((s * .085, -.420, .235), (s * .062, -.330, .520), .016, n=5, reg="hierro", tono=1.2)
        if not malla.BAJO:
            for f in (.14, .435):
                for i in range(6):
                    w = u * math.cos(1.047 * i) + v * math.sin(1.047 * i)
                    clavo(m, a + d * f + w * .076, w, .0085, 1.5)
        m.mancha(b - d * .04 + ARRIBA * .1, "hollin", .10, 0, .8)
    with m.en("brasas"):                                                                     # el carbón encendido
        k = 6 if malla.BAJO else 9

        def carbon(i, j):
            g, r = 2 * math.pi * i / k, .182 * j / 3
            p = c(BORDE - .085) + V((math.cos(g) * r, math.sin(g) * r, .045 * (1 - (r / .18) ** 2) + (0 if malla.BAJO or j in (0, 3) else m.r.uniform(-.012, .014))))
            return p, uvr("brasa", .107 + .098 * math.cos(g) * j / 3, .072 + .064 * math.sin(g) * j / 3), (1.9, 1.7, 1.5)
        puntos = [[carbon(i % k, j) for j in range(4)] for i in range(k + 1)]
        m.grilla(lambda i, j: puntos[i][j], k, 3, hacia=ARRIBA)
    for i, (n, (x, y)) in enumerate(FUEGOS.items()):
        with m.en(n):
            llamarada(m, (x, OLLA[1] + y, BORDE - .070), (0, 0, 1), (.30, .25, .27)[i], .105, 4, abre=.30)
    with m.en("chorro"):
        llamarada(m, (0, BOCA[0] + .05, BOCA[1] - .012), (0, -1, -.05), .92, .20, 9, abre=.20)
    with m.en("chorro_2"):
        llamarada(m, (0, BOCA[0] + .05, BOCA[1] - .012), (.02, -1, .10), .62, .26, 6, abre=.42)


def zuncho_redondo(m, a, b, t, r):
    G = (V(b) - V(a)).to_track_quat("Z", "Y").to_matrix()
    if not malla.BAJO:
        m.torno(V(a).lerp(V(b), t), [(r, -.014), (r + .006, -.012), (r + .006, .012), (r, .014)], 8, "hierro", 1.25, giro=G)


def armar(m):
    chasis(m)
    caldera(m)
    for n, (x, y) in RUEDAS.items():
        with m.en(n):
            rueda(m, (x, y, R), R, .245 if y < 0 else .225, 9, .061, mazas=(-1 if x < 0 else 1,), maza=.50)


# ---------- cómo se mueve ----------
def arde(f, fuerza=1.0):
    """Las tres lenguas de la caldera, cada una a su ritmo; siempre vueltas enteras."""
    r = {}
    for i, n in enumerate(FUEGOS):
        k = .62 + .22 * onda((3 + i) * f, .37 * i) + .13 * onda((7 + 2 * i) * f, .6 * i)
        r[n] = ((7 * onda((2 + i) * f, .2 * i), 7 * onda((3 + i) * f, .5 * i), 0), (0, 0, 0), (A.CHICA * fuerza * (.75 + .25 * k), A.CHICA * fuerza * (.75 + .25 * k), A.CHICA * fuerza * k))
    return r


def quieto(f, t):
    return arde(f) | {"caldera": (.12 * onda(f), 0, 0)}


def caminar(f, t):
    return rodar(f, *RUEDAS) | arde(f, .95) | {"chasis": ((.4 * onda(2 * f), .5 * onda(f, .15) + .3 * onda(3 * f), 0), (0, 0, .004 * onda(4 * f))), "caldera": (.4 * onda(2 * f, .3), .4 * onda(3 * f, .2), 0)}


def atacar(f, t):
    """A los 0,08 s sale el fuego; dura medio segundo, y la caldera se aviva con el soplido."""
    k = sale(t, .05, .72)
    tiembla = 1.2 * math.sin(t * 95) * (.05 < t < .55)
    aviva = 1 + 1.1 * T.pasa(t, (0, 0), (.12, 1), (.45, .8), (.80, 0))
    r = arde((t * 1.1) % 1 if t < .8 else 0, aviva)
    atras = T.pasa(t, (0, 0), (.10, 1), (.50, .7), (.85, 0))
    return r | {"chorro": ((2.5 * math.sin(t * 61), 2.5 * math.cos(t * 47), 40 * t), (0, 0, 0), (k * (.8 + .2 * math.sin(t * 70)), k, k * (.8 + .2 * math.cos(t * 58)))),
                "chorro_2": ((4 * math.cos(t * 53), 3 * math.sin(t * 67), -90 * t), (0, 0, 0), sale(t, .07, .60)),
                "chasis": ((1.6 * atras, .25 * tiembla, 0), (0, .026 * atras, 0)), "caldera": (-1.5 * atras, .3 * tiembla, 0)}


def morir(f, t):
    """Las ruedas de un lado ceden, la caldera se vuelca hacia adelante y las brasas se apagan."""
    a, b, c = T.pasa(t, (0, 0), (.30, 1), (.40, .90), (.50, 1)), T.pasa(t, (.10, 0), (.62, 1), (.74, .92), (.84, 1)), T.pasa(t, (.05, 0), (1.0, 1))
    r = arde((t * 1.1) % 1, T.pasa(t, (0, 1), (.25, 2.1), (.70, .8), (1.15, .0)))
    r |= {"chasis": ((6 * a, -13 * a, 0), (0, 0, -.075 * a)), "caldera": ((52 * b, -14 * b, 10 * b), (0, -.16 * b, -.03 * b)), "brasas": ((0, 0, 0), (0, 0, 0), 1 - .3 * c)}
    acuesta = T.pasa(t, (.42, 0), (.98, 1), (1.10, .94), (1.21, 1))
    r["rueda_1"] = ((190 * c, -80 * acuesta, -30 * c), (-.24 * c, -.26 * c, -.045 * acuesta))
    r["rueda_3"] = ((-40 * c, -34 * b, 0), (-.12 * b, .06 * b, -.01 * b))
    r["rueda_2"] = ((20 * c, -8 * b, -8 * b), (.02 * b, -.04 * b, 0))
    r["rueda_4"] = ((-10 * c, -6 * b, 0), (.02 * b, .02 * b, 0))
    return r


T.sacar("lanzallamas", armar, HUESOS, {"quieto-loop": (3, quieto), "caminar-loop": (1, caminar), "atacar_1": (.9, atacar), "morir": (1.3, morir)}, paso=PASO, sem=15, **A.SACAR)
