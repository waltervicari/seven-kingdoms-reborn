"""La sede del poder egipcia, de 4x4: el templo de Isis, la diosa de los egipcios en el juego, donde se le reza y se le entrena la gente.

Manda el dibujo del mapa (BASE_A egipcia de I_FIRM.RES), y los materiales, la lámina de la enciclopedia:
  las torres    cuatro macizos en talud, de bloques de arenisca, uno por esquina, con la faja del reino debajo del remate de ladrillos parados
  los mástiles  ocho, blancos y en pares, más altos que todo, agarrados a las torres con abrazaderas de cobre; el estandarte es la corona de Isis
  los obeliscos dos, dorados, llenos de jeroglíficos, al frente: es la única sede que mira al este-sudeste
  las estatuas  Isis en su trono, con los cuernos y el disco, a los dos lados de la entrada
  las salas     bajas, a los costados, con techo de rollos de caña y barro que baja hacia afuera; la nave del medio, más alta, con sus dos fajas de ocre
  las pinturas  en la pared del sur: la diosa en su trono, el rey y los que le llevan ofrendas; y la diosa con las alas abiertas
El color del reino, sólo donde lo tiene el dibujo: la faja de las torres y los ocho estandartes.
Los dibujos (figuras, jeroglíficos, el disco con alas) son propios, hechos con polígonos: ninguna textura nueva. Los jeroglíficos no dicen nada.

GPL-3.0-or-later. Parte de 7k-moderno.
"""
import contextlib
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import malla  # noqa: E402
import mapa  # noqa: E402
import objetos as ob  # noqa: E402
import obra as O  # noqa: E402
import partes as K  # noqa: E402
import taller  # noqa: E402
from atlas import PX, REG  # noqa: E402
from malla import ARRIBA, Malla, V, alto_reg, pieza, por, ruido, terna, uvr  # noqa: E402

GIRO, CENTRO = -24, (-.27, -.10)         # en lo girado, X es para donde mira el templo, y el lado de las pinturas es -Y
AU, AV, TARIMA = 1.30, 1.32, .13         # la plataforma: medio largo, medio ancho y alto
ARENA = (1.20, .85, .47)                 # la arenisca, en «roca»
OCRE = (1.12, .74, .34)
CLARA = (1.24, 1.10, .86)                # la caliza de los bordes
COBRE = (.44, .40, .34)
ORO = (1.30, 1.10, .74)                  # con «bronce», las chapas; y SOL, con «oro», lo repujado
SOL = (.86, .74, .60)
GRANITO = (.36, .30, .30)
PALO = (1.32, 1.30, 1.26)
NAVE, Z_NAVE = .36, 1.40                 # medio ancho de la del medio, y su alto
ALERO, ALTO_SALA = .84, 1.16             # las bajas: en la pared de afuera y contra la nave
CARBON = (.26, .22, .20)
TINTA = {"negro": (.13, .11, .10), "rojo": (.86, .33, .20), "azul": (.20, .42, .66), "verde": (.26, .54, .40), "oro": (1.20, .82, .30), "blanco": (1.28, 1.24, 1.14),
         "piel": (.74, .39, .23), "clara": (1.10, .80, .48), "crema": (1.14, 1.02, .80)}


def cerca(si, no):
    return no if malla.BAJO else si


@contextlib.contextmanager
def puesto(m, x=0.0, y=0.0, z=0.0, giro=0.0, esc=1.0):
    M = m.M
    m.M = M @ O.en(x, y, giro, z, esc)
    try:
        yield
    finally:
        m.M = M


def ensuciar(m, desde, z0, alto, fuerza=.8, sem=0.0, c=(.80, .62, .42)):
    """La arena que sopla el viento y se pega abajo."""
    for i in range(desde, len(m.C)):
        p = m.P[i]
        k = fuerza * max(0.0, 1 - max(0.0, p.z - z0) / (alto * (1 + .7 * ruido(p, 3.1, sem)))) ** 1.2 if p.z < z0 + alto * 2 else 0
        if k > .01:
            m.C[i] = tuple(e * (1 - k * (1 - q)) for e, q in zip(m.C[i], c))


# ---------- la piedra ----------
@pieza
def bloque_en(m, P, a0, a1, b0, b1, t, sale=.016, reg="roca", junta=.003):
    """Un bloque en una pared: la cara y sus cuatro cantos matados. P(a, b, c) lo lleva a su lugar."""
    n = (P((a0 + a1) / 2, (b0 + b1) / 2, 1) - P((a0 + a1) / 2, (b0 + b1) / 2, 0)).normalized()
    w, h = a1 - a0, b1 - b0
    an, al = REG[reg][2] / PX, alto_reg(reg)
    u, v = m.r.uniform(.02, max(.021, an - w - .03)), m.r.uniform(.02, max(.021, al - h - .03))
    uv = lambda a, b: uvr(reg, u + min(a - a0, an - .05), v + min(b1 - b, al - .05))
    if malla.BAJO:
        q = [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
        m.cara([P(*e, sale) for e in q], [uv(*e) for e in q], n, t)
        return
    e = min(.020, h * .22)
    g = [m.r.uniform(-.006, .008) for _ in range(4)]
    ad = [(a0 + junta + e, b0 + junta + e), (a1 - junta - e, b0 + junta + e), (a1 - junta - e, b1 - junta - e), (a0 + junta + e, b1 - junta - e)]
    af = [(a0 + junta, b0 + junta), (a1 - junta, b0 + junta), (a1 - junta, b1 - junta), (a0 + junta, b1 - junta)]
    c = [P(*q, sale + k) for q, k in zip(ad, g)]
    centro = sum(c, V((0, 0, 0))) / 4
    lat = [(p - centro).normalized() for p in c]
    m.cara(c, [uv(*q) for q in ad], n, t, normales=[(n + q * .22).normalized() for q in lat])
    for i in range(4):
        j = (i + 1) % 4
        m.cara([c[i], c[j], P(*af[j], -.004), P(*af[i], -.004)], [uv(*ad[i]), uv(*ad[j]), uv(*af[j]), uv(*af[i])], n + lat[i] + lat[j], [por(t, 1.10)] * 2 + [por(t, .50)] * 2,
               normales=[(n + lat[i] * .8).normalized(), (n + lat[j] * .8).normalized(), (n * .5 + lat[j]).normalized(), (n * .5 + lat[i]).normalized()])


@pieza
def aparejo(m, P, largo, z0, z1, alto=.150, ancho=.30, tono=ARENA, huecos=(), sale=.016):
    """Una pared de bloques en hiladas desparejas. largo(b) = cuánto mide a esa altura; P recibe a de 0 a largo."""
    k = max(1, round((z1 - z0) / (alto * cerca(1, 1.6))))
    cortes = [z0 + (z1 - z0) * (i + (m.r.uniform(-.14, .14) if 0 < i < k else 0)) / k for i in range(k + 1)]
    n = P(0, z0, 1) - P(0, z0, 0)
    q = [(0, z0), (largo(z0), z0), (largo(z1), z1), (0, z1)]
    if not malla.BAJO and not huecos:
        m.cara([P(*e, -.004) for e in q], [uvr("roca", .1 + min(a, 4), .02 + min(.6, (b - z0) * .3)) for a, b in q], n, por(tono, .42))
    for i, (b0, b1) in enumerate(zip(cortes, cortes[1:])):
        L = (largo(b0) + largo(b1)) / 2
        c = max(1, round(L / (ancho * cerca(1, 1.7)) + (.5 if i % 2 else 0)))
        xs = [0.0]
        for j in range(1, c):
            xs.append((j + (.5 if i % 2 else 0) * (-1 if j else 0) + m.r.uniform(-.13, .13)) / c)
        xs = sorted(x for x in xs if 0 <= x < .97) + [1.0]
        fila = m.r.uniform(.94, 1.05)
        for x0, x1 in zip(xs, xs[1:]):
            a0, a1 = x0 * L, x1 * L
            if a1 - a0 < .03:
                continue
            for h0, h1, g0, g1 in huecos:         # la puerta corta los bloques
                if b0 < g1 - .02 and a0 < h1 and a1 > h0:
                    if a0 < h0 - .03 and a1 > h1 + .03:
                        a1 = h0
                    elif a0 < h0 - .03:
                        a1 = h0
                    elif a1 > h1 + .03:
                        a0 = h1
                    else:
                        a1 = a0
            if a1 - a0 < .02:
                continue
            p = P((a0 + a1) / 2, (b0 + b1) / 2)
            q = m.r.random()
            t = por(por(tono, (1, 1, 1) if q < .6 else (1.06, .97, .88) if q < .85 else (.90, .92, .95)), fila * m.r.uniform(.86, 1.10) * (.86 + .14 * min(1, max(0, p.z - TARIMA) / .5)))
            bloque_en(m, P, a0, a1, b0, b1, t, sale * m.r.uniform(.7, 1.4))


def cara_en_talud(o, d, L, z0, z1, mete):
    """P y largo de una cara que se angosta y se mete hacia arriba: mete = cuánto, a cada lado, de z0 a z1."""
    o, d = V((*o[:2], 0)), V((*d[:2], 0)).normalized()
    n = d.cross(ARRIBA)
    k = lambda b: mete * (b - z0) / (z1 - z0)
    return (lambda a, b, c=0.0: o + d * (k(b) + a) - n * k(b) + ARRIBA * b + n * c), (lambda b: L - 2 * k(b)), n


# ---------- las torres ----------
TALUD = .115


@pieza
def torre(m, cx, cy, a, b, h):
    """Un macizo en talud: bloques, la faja del reino, el remate que sale y los ladrillos parados del borde. Devuelve medio ancho y medio fondo de arriba."""
    z0, z1 = TARIMA - .01, h - .36
    for o, d, L in O.lados(a, b, cx, cy):
        P, largo, n = cara_en_talud(o, d, L, z0, z1, TALUD)
        aparejo(m, P, largo, z0, z1)
    A, B = a - 2 * TALUD, b - 2 * TALUD
    g = lambda w, f, z, alto, reg, t, k=1: [m.bloque(p + d * (L * (i + .5) / k) + ARRIBA * (z + alto / 2) - n * .03, (L / k - .002, .06, alto), reg, .008, math.atan2(d.y, d.x), tono=por(t, m.r.uniform(.93, 1.07)), sin=("y+",))
                                       for p, d, L in O.lados(w, f, cx, cy) for n in (d.cross(ARRIBA),) for i in range(k)]
    g(A + .02, B + .02, z1, .028, "roca", por(ARENA, 1.12))
    for o, d, L in O.lados(A + .035, B + .035, cx, cy):      # la faja, con su paño gastado
        n = d.cross(ARRIBA)
        nu = cerca(4, 1)
        zf = z1 + .026
        m.grilla(lambda i, j: (o + d * (L * i / nu) + n * (.006 * (j == 1)) + ARRIBA * (zf + .105 * j), uvr("manto", .1 + L * i / nu, .30 - .105 * j), terna(1.10 + .10 * ruido((L * i, j, cx * 3), 2, 5))), nu, 1, hacia=n)
        m.mancha(o + d * L * m.r.uniform(.2, .8) + ARRIBA * (zf + .02), "chorro", .10, .4, .6)
    g(A + .07, B + .07, z1 + .130, .035, "roca", por(ARENA, 1.18), cerca(2, 1))
    z2, zc = z1 + .165, h - .055              # el remate: más ancho arriba
    for o, d, L in O.lados(A + .03, B + .03, cx, cy):
        P, largo, n = cara_en_talud(o, d, L, z2, zc, -.028)
        aparejo(m, P, largo, z2, zc, .075, .19, por(ARENA, .90), sale=.008)
    w, f = A + .09, B + .09
    K.piso_de(m, w - .06, f - .06, zc + .010, cx, cy, (.86, .70, .52))
    for o, d, L in O.lados(w, f, cx, cy):      # los ladrillos parados
        n = d.cross(ARRIBA)
        k = max(2, round(L / cerca(.060, .22)))
        for i in range(k):
            if malla.BAJO or m.r.random() > .05:
                m.bloque(o + d * (L * (i + .5) / k) - n * .032 + ARRIBA * (zc + .028), (L / k - cerca(.010, .04), .062, .062 * m.r.uniform(.85, 1.1)), "yeso", 0, math.atan2(d.y, d.x), tono=por((.80, .50, .30), m.r.uniform(.78, 1.12)), jit=.004, sin=("z-",))
    return A / 2, B / 2


# ---------- la nave y las salas ----------
@pieza
def rollos(m, u0, u1, v0, v1, z0, z1, lado):
    """El techo acanalado del dibujo: rollos de caña embarrados, que bajan de la nave (v1) a la pared de afuera (v0)."""
    k = round((u1 - u0) / .112)
    w = (u1 - u0) / k
    e = V((0, v1 - v0, z1 - z0))
    n = V((0, (z1 - z0) * lado, abs(v1 - v0))).normalized()
    nl, ns = cerca(6, 2), cerca(3, 1)
    for i in range(k):
        x, r, t = u0 + w * (i + .5), w * .54, por((.86, .58, .36) if i % 2 else (.64, .43, .28), m.r.uniform(.90, 1.10))
        u, corre = m.r.uniform(.1, 3.4), m.r.uniform(-.015, .020)

        def f(a, b):
            an = math.pi * a / nl
            s = b / ns
            p = V((x - math.cos(an) * r, v0, z0)) + e * s + n * (math.sin(an) * r * .85 + .010 * math.sin(math.pi * s) * -1)
            if b == 0:
                p = p - e.normalized() * (.050 + corre)
            return p, uvr("azotea", u + e.length * s, .02 + .30 * a / nl), por(t, .52 + .60 * math.sin(an))
        m.grilla(f, nl, ns, hacia=n)
        if not malla.BAJO:                    # la punta, con el atado
            q = [f(a, 0)[0] for a in range(nl + 1)]
            m.cara(q, [uvr("testa", .17 + .12 * math.cos(math.pi * a / nl), .17 - .12 * math.sin(math.pi * a / nl)) for a in range(nl + 1)], -e, por(t, .80))


def sala(m, lado):
    """La baja de un costado. lado = -1, la del sur, la de las pinturas; +1, la del norte."""
    u0, u1, v = -1.13, .64, lado * (AV - .13)
    o, d = ((u0, v), (1, 0)) if lado < 0 else ((u1, v), (-1, 0))
    L = u1 - u0
    P, largo, n = cara_en_talud(o, d, L, TARIMA - .01, ALERO, .035)
    pu = (L * .46, L * .46 + .25) if lado < 0 else (L * .55, L * .55 + .22)
    aparejo(m, P, largo, TARIMA - .01, ALERO, .135, .30, por(ARENA, .96), huecos=((pu[0], pu[1], 0, .64),))
    m.cara([P(pu[0] - .02, TARIMA, -.010), P(pu[1] + .02, TARIMA, -.010), P(pu[1] + .02, .66, -.010), P(pu[0] - .02, .66, -.010)], [uvr("hueco", *q) for q in ((.1, .13), (.4, .13), (.4, .01), (.1, .01))], n, (.8, .7, .6))
    for a in pu:
        m.viga(P(a, TARIMA, .012), P(a, .64, .012), .050, .050, arriba=n, reg="roca", tono=por(CLARA, .95), bisel=.12)
    m.viga(P(pu[0] - .06, .665, .018), P(pu[1] + .06, .665, .018), .060, .060, arriba=n, reg="roca", tono=por(CLARA, 1.05), bisel=.12)
    if not malla.BAJO:                        # la estera arrollada
        m.tubo(P(pu[0] + .02, .615, .010), P(pu[1] - .02, .615, .010), .026, n=8, reg="estera", tono=(1.15, 1.08, .95))
    k = cerca(6, 2)                           # la moldura donde apoya el techo
    for i in range(k):
        m.bloque(P(.035 + (L - .07) * (i + .5) / k, ALERO + .012, -.010), ((L - .05) / k - .003, .085, .045), "roca", .008, math.atan2(d[1], d[0]), tono=por(CLARA, m.r.uniform(.86, 1.0)), sin=("y+",))
    # las paredes de las puntas: la de atrás se ve entera; la del frente queda contra la torre
    f = abs(v) - NAVE
    for x, s in ((u0 + .02, -1),):
        a, b = V((x, lado * NAVE, 0)), V((x, v - lado * .035, 0))
        o2, d2 = (a, (b - a).normalized()) if (b - a).cross(ARRIBA).x < 0 else (b, (a - b).normalized())
        n2 = d2.cross(ARRIBA)
        alto = lambda q: ALERO + (ALTO_SALA - ALERO) * (1 - abs((o2 + d2 * q).y - lado * NAVE) / f)
        P2 = lambda a_, b_, c=0.0: o2 + d2 * a_ + ARRIBA * b_ + n2 * c
        aparejo(m, P2, lambda _: (b - a).length, TARIMA, ALERO, .135, .30, por(ARENA, .92))
        q = [(0, ALERO), (f - .035, ALERO), (f - .035, alto(f - .035)), (0, alto(0))]
        m.cara([P2(*e, .010) for e in q], [uvr("roca", 1 + e[0], .5 - (e[1] - ALERO)) for e in q], n2, por(ARENA, .88))
    rollos(m, u0 + .01, u1, v + lado * .025, lado * NAVE, ALERO + .035, ALTO_SALA, lado)
    return P, pu, L


@pieza
def nave(m):
    """La del medio, más alta: sus dos fajas de ocre con ventanas de reja, y las losas del techo."""
    u0, u1 = -.92, .90
    for lado in (-1, 1):
        o, d = ((u0, -NAVE), (1, 0)) if lado < 0 else ((u1, NAVE), (-1, 0))
        P, largo, n = cara_en_talud(o, d, u1 - u0, ALTO_SALA - .12, Z_NAVE, .0)
        m.muro(V((*o, ALTO_SALA - .12)), V((*d, 0)), u1 - u0, Z_NAVE - ALTO_SALA + .12, "yeso", paso=.3, tono=OCRE)
        for i in range(5):
            x = .20 + .33 * i
            m.cara([P(x, ALTO_SALA + .07, .004), P(x + .16, ALTO_SALA + .07, .004), P(x + .16, ALTO_SALA + .19, .004), P(x, ALTO_SALA + .19, .004)], [uvr("hueco", .1, .05)] * 4, n)
            for j in range(cerca(4, 0)):
                m.viga(P(x + .02 + .04 * j, ALTO_SALA + .07, .010), P(x + .02 + .04 * j, ALTO_SALA + .19, .010), .016, .014, arriba=n, reg="yeso", tono=K.BLANCO, bisel=0, caps=False)
        m.mancha(P(.9, Z_NAVE - .03), "chorro", .14, .25, .7)
    o, d = (u0, NAVE), (0, -1)
    P, largo, n = cara_en_talud(o, d, 2 * NAVE, TARIMA, Z_NAVE, .0)
    aparejo(m, P, largo, TARIMA, Z_NAVE, .150, .30, por(ARENA, .94))
    for i in range(cerca(6, 3)):              # las losas, de lado a lado
        k = cerca(6, 3)
        w = (u1 - u0 + .06) / k
        x = u0 - .03 + w * (i + .5)
        for s in (-1, 1):
            m.bloque((x, s * (NAVE + .05) / 2, Z_NAVE + .030 + m.r.uniform(-.004, .004)), (w - .005, NAVE + .05 - .004, .070), "roca", .010, 0, tono=por(por(ARENA, 1.04), m.r.uniform(.86, 1.08)), jit=.004, sin=("z-",))
    # la azotea de los que miran las estrellas: la escalerita, la estera y el toldo de lino
    K.trampilla(m, -.55, .02, Z_NAVE + .068, .17, .20)
    K.tapete(m, .10, -.05, Z_NAVE + .066, .34, .24, .3)
    K.vasija(m, (.34, .17, Z_NAVE + .066), .13)
    K.vasija(m, (-.18, -.20, Z_NAVE + .066), .11, "yeso", K.TERRACOTA)


# ---------- la entrada ----------
GATE = .235                               # medio ancho del hueco


@pieza
def disco(m, P, r, n, tono=SOL, grueso=.030):
    """El sol: un disco abombado de oro. P = el centro."""
    G = V(n).normalized().to_track_quat("Z", "Y").to_matrix()
    m.torno(V(P), [(r, -grueso * .5), (r, 0), (r * .92, grueso * .5), (r * .5, grueso * .85), (.001, grueso)], 20, "oro", tono, giro=G)
    m.torno(V(P), [(r, 0), (r * .9, -grueso * .8), (.001, -grueso)], 20, "oro", por(tono, .8), giro=G)


def corona(m, c, e, n, tono=SOL):
    """Los cuernos de vaca con el sol en el medio: lo que Isis lleva en la cabeza. c = donde nacen; e = el alto; n = para dónde mira."""
    c, n = V(c), V(n).normalized()
    lat = n.cross(ARRIBA)
    disco(m, c + ARRIBA * e * .52, e * .33, n, tono, e * .10)
    for s in (-1, 1):
        q = [(.05, .02), (.30, .10), (.44, .34), (.42, .66), (.30, 1.0)]
        q = q if not malla.BAJO else [q[0], q[2], q[4]]
        for i, ((x0, z0), (x1, z1)) in enumerate(zip(q, q[1:])):
            k = len(q) - 1
            m.tubo(c + lat * (s * x0 * e) + ARRIBA * z0 * e, c + lat * (s * x1 * e) + ARRIBA * z1 * e, e * .075 * (1 - .75 * i / k), e * .075 * (1 - .75 * (i + 1) / k), cerca(7, 8), "yeso", (.34, .30, .27), caps=(False, i == k - 1))


@pieza
def portada(m):
    """Entre las dos torres del frente: jambas y dintel con su cornisa, el disco con alas, y arriba la corona de Isis."""
    x, h, ht = .99, .98, 1.40
    o, d = (x, -.45), (0, 1)
    P, largo, n = cara_en_talud(o, d, .90, TARIMA, ht, 0)
    aparejo(m, P, largo, TARIMA, ht, .155, .28, por(ARENA, 1.04), huecos=((.45 - GATE, .45 + GATE, 0, h),))
    c = .45
    for s in (-1, 1):                         # el pasaje, con sus dos paredes
        a, b = V((x, s * GATE, 0)), V((x - .62, s * GATE, 0))
        o2, d2 = (a, (b - a).normalized()) if s < 0 else (b, (a - b).normalized())
        if d2.cross(ARRIBA).y * s > 0:
            o2, d2 = (b, (a - b).normalized()) if s < 0 else (a, (b - a).normalized())
        P2 = lambda a_, b_, c_=0.0, o2=o2, d2=d2: o2 + d2 * a_ + ARRIBA * b_ + d2.cross(ARRIBA) * c_
        aparejo(m, P2, lambda _: .62, TARIMA, h, .155, .30, por(ARENA, .80), sale=.006)
        m.bloque(P(c + s * (GATE + .045), (h + TARIMA) / 2, .018), (.075, .090, h - TARIMA), "yeso", .008, tono=por(K.BLANCO, .94), sin=("z-", "z+", "x-"))
        for k in range(cerca(6, 0)):          # los signos de las jambas
            glifo(m, lambda a_, b_, c_=0.0, s=s: P(c + s * (GATE + .045) + a_, b_, .062 + c_), 0, TARIMA + .12 + .13 * k, .045, k * 3 + s + 1, "azul" if k % 2 else "rojo")
    m.cara([V((x - .60, -GATE, TARIMA)), V((x - .60, GATE, TARIMA)), V((x - .60, GATE, h)), V((x - .60, -GATE, h))], [uvr("hueco", *q) for q in ((.1, .13), (.5, .13), (.5, .01), (.1, .01))], n, (1.2, .8, .5))
    m.cara([V((x - .60, -GATE, h)), V((x, -GATE, h)), V((x, GATE, h)), V((x - .60, GATE, h))], [uvr("hueco", .1, .05)] * 4, -ARRIBA)
    m.bloque(P(c, h + .075, .020), (.080, 2 * GATE + .30, .150), "yeso", .009, tono=por(K.BLANCO, .98), sin=("x-",))
    alado(m, lambda a, b, r=0.0: P(c + a, h + .078 + b, .062 + r), .30, .055)
    K.gola(m, .30, .92, ht - .01, x - .11, 0, ARENA, (.80, .66, .50))
    corona(m, (x - .02, 0, ht + .125), .34, (1, 0, 0))


@pieza
def alado(m, P, W, h):
    """El disco con alas, que cuida las puertas: tres filas de plumas de cada lado."""
    n = P(0, 0, 1) - P(0, 0, 0)
    f = lambda q, t, c: m.cara([P(*e, c) for e in q], [uvr("lona", .7 + e[0], .3 + e[1]) for e in q], n, TINTA[t] if isinstance(t, str) else t)
    for s in (-1, 1):
        for j, (t, a, b) in enumerate((("rojo", .02, .46), ("verde", .14, .74), ("azul", .30, 1.0)) if not malla.BAJO else (("azul", .02, 1.0),)):
            k = cerca(6, 1)
            for i in range(k):
                x0, x1 = W * (a + (b - a) * i / k), W * (a + (b - a) * (i + .9) / k)
                y1, y0 = h * (.62 - .10 * j), -h * (.10 + .30 * j) * (1 - .35 * i / k)
                f([(s * x0, y0 - .3 * h * (j == 0)), (s * x1, y0), (s * x1, y1), (s * x0, y1)], por(TINTA[t], .85 + .3 * (i % 2)), .004 + .002 * (2 - j))
    disco(m, P(0, 0, .010), h * .80, n, SOL, .018)


# ---------- lo pintado ----------
def _poner(m, P, polis, x, z, h, mira, capa=.004):
    """Una figura hecha de polígonos, de alto 1 y mirando a +x: [(tinta, puntos)]."""
    n = P(0, 0, 1) - P(0, 0, 0)
    e = cerca(.0012, .002)
    for i, (t, q) in enumerate(polis):
        c = capa + e * i
        t = TINTA[t]
        m.cara([P(x + a * h * mira, z + b * h, c) for a, b in q], [uvr("lona", .3 + a * h, .16 + .3 * h * (1 - b)) for a, b in q], n, t)


def _aro(x, y, r, k=10):
    k = cerca(k, 6)
    return [(x + r * math.cos(2 * math.pi * i / k), y + r * math.sin(2 * math.pi * i / k)) for i in range(k)]


def _cuernos(x, y, e):
    return [("negro", [(x - .16 * e, y), (x + .16 * e, y), (x, y + .12 * e)]),
            ("negro", [(x + .10 * e, y + .02 * e), (x + .28 * e, y + .16 * e), (x + .30 * e, y + .36 * e), (x + .22 * e, y + .66 * e), (x + .20 * e, y + .30 * e)]), ("negro", [(x - .10 * e, y + .02 * e), (x - .28 * e, y + .16 * e), (x - .30 * e, y + .36 * e), (x - .22 * e, y + .66 * e), (x - .20 * e, y + .30 * e)]),
            ("oro", _aro(x, y + .30 * e, .17 * e))]


def persona(gesto="ofrece", ropa="blanco", piel="piel", tocado=None, lleva=None):
    """De perfil, con los hombros de frente, como manda la regla: [(tinta, puntos)]."""
    q = []
    if ropa in ("rojo", "verde", "azul"):    # vestido largo, de mujer
        q += [(piel, [(-.05, 0), (.13, 0), (.10, .035), (-.05, .05)]), (ropa, [(-.075, .035), (.085, .035), (.075, .46), (.10, .70), (-.09, .70), (-.065, .46)])]
        q += [("oro", [(-.075, .035), (.085, .035), (.083, .065), (-.075, .065)])] if not malla.BAJO else []
    else:
        q += [(piel, [(-.15, 0), (-.02, 0), (-.02, .025), (-.06, .05), (.01, .32), (-.07, .32), (-.13, .05)]), (piel, [(.05, 0), (.19, 0), (.18, .025), (.12, .05), (.09, .32), (.0, .32), (.06, .05)])]
        q += [(ropa, [(-.09, .29), (.17, .27), (.07, .49), (-.065, .49)]), (piel, [(-.065, .49), (.07, .49), (.12, .74), (-.12, .74)])]
        q += [("rojo", [(-.068, .475), (.073, .475), (.076, .505), (-.069, .505)])] if not malla.BAJO else []
    if gesto == "ofrece":
        q += [(piel, [(.075, .74), (.125, .73), (.22, .60), (.33, .66), (.32, .70), (.21, .65)]), (piel, [(-.125, .74), (-.075, .70), (.10, .55), (.30, .60), (.29, .635), (.09, .60)])]
    elif gesto == "alza":
        q += [(piel, [(.075, .74), (.125, .73), (.23, .70), (.30, .88), (.265, .895), (.20, .74)]), (piel, [(-.125, .74), (-.08, .69), (.14, .64), (.21, .82), (.175, .83), (.11, .69)])]
    else:
        q += [(piel, [(-.125, .74), (-.08, .72), (-.10, .40), (-.14, .40)]), (piel, [(.08, .73), (.125, .74), (.25, .52), (.22, .50)])]
    q += [("oro", [(-.115, .75), (.115, .75), (.05, .66), (-.05, .66)]), (piel, [(-.02, .75), (.035, .75), (.04, .80), (.085, .84), (.075, .90), (.03, .945), (-.04, .93), (-.03, .80)])]
    q += [("negro", [(-.095, .74), (-.035, .74), (-.015, .88), (.055, .925), (.03, .965), (-.05, .965), (-.10, .90)])]
    q += [("negro", [(.030, .885), (.070, .885), (.060, .898), (.035, .900)])] if not malla.BAJO else []
    if tocado == "isis":
        q += _cuernos(-.02, .955, .34)
    elif tocado == "rey":                    # la corona azul
        q += [("azul", [(-.06, .92), (.06, .93), (.05, 1.02), (-.02, 1.09), (-.13, 1.06), (-.12, .95)]), ("oro", [(-.06, .92), (.06, .925), (.058, .945), (-.065, .94)])]
    if lleva == "pan":
        q += [("oro", [(.24, .70), (.42, .70), (.33, .74)]), ("rojo", [(.25, .74), (.41, .74), (.37, .80), (.29, .80)]), ("verde", [(.28, .80), (.38, .80), (.40, .88), (.33, .84), (.26, .88)])]
    elif lleva == "vaso":
        q += [("azul", [(.27, .70), (.36, .70), (.38, .76), (.34, .80), (.35, .84), (.28, .84), (.29, .80), (.25, .76)])]
    elif lleva == "loto":
        q += [("verde", [(.300, .60), (.318, .60), (.345, .90), (.327, .90)]), ("azul", [(.335, .89), (.43, .97), (.36, .955), (.34, 1.0), (.315, .955), (.245, .97)])]
    return q


def isis_sentada():
    """En el trono, que es su nombre: el jeroglífico de Isis es un trono."""
    q = [("oro", [(-.24, .06), (.06, .06), (.06, .34), (-.16, .34), (-.16, .52), (-.24, .52)]), ("azul", [(-.21, .09), (.03, .09), (.03, .31), (-.21, .31)]), ("rojo", [(-.16, .14), (-.02, .14), (-.02, .26), (-.16, .26)]),
         ("blanco", [(-.28, 0), (.34, 0), (.34, .055), (-.28, .055)]), ("clara", [(.14, .055), (.28, .055), (.26, .085), (.15, .09)]),
         ("rojo", [(-.15, .34), (.20, .34), (.205, .09), (.12, .09), (.10, .40), (-.03, .46), (-.15, .46)]), ("rojo", [(-.15, .42), (-.03, .42), (.03, .70), (-.15, .70)]),
         ("clara", [(.02, .70), (.055, .68), (.13, .54), (.27, .60), (.26, .635), (.13, .585), (.06, .70)]), ("oro", [(-.16, .72), (.05, .72), (.0, .64), (-.11, .64)]),
         ("verde", [(.255, .22), (.272, .22), (.272, .86), (.255, .86)]), ("verde", [(.225, .86), (.30, .86), (.285, .93), (.24, .93)])]
    cabeza = [(t, [(a - .05, b - .03) for a, b in p]) for t, p in persona(piel="clara", ropa="rojo", tocado="isis")[-(7 if not malla.BAJO else 6):]]
    return q + cabeza


def isis_alada(llega):
    """Arrodillada y con las alas abiertas, cuidando. llega = hasta dónde van las alas, de alto 1."""
    q = []
    for s in (-1, 1):
        for j, (t, r0, r1) in enumerate((("azul", .46, .95), ("verde", .30, .60), ("rojo", .10, .38))):
            k = cerca(7, 3)
            for i in range(k):
                a0, a1 = -.62 + 1.12 * i / k, -.62 + 1.12 * (i + .88) / k
                b0, b1 = .52, .52
                e = lambda a, r: (s * (.04 + math.cos(a) * r / .95 * (llega - .04)), b0 + math.sin(a) * r * .62 + .10 * r)
                q.append((t if i % 2 == 0 or malla.BAJO else "oro" if j == 1 else "azul" if j == 2 else "verde", [e(a0, r0), e(a0, r1), e((a0 + a1) / 2, r1 * 1.04), e(a1, r1), e(a1, r0)]))
    q += [("rojo", [(-.16, .02), (.22, .02), (.24, .10), (.10, .30), (-.07, .30), (-.18, .12)]), ("rojo", [(-.07, .28), (.08, .28), (.10, .68), (-.10, .68)]), ("clara", [(-.16, .0), (.20, .0), (.20, .025), (-.16, .025)])]
    q += [("clara", [(.09, .68), (.10, .62), (llega * .5, .50), (llega * .5, .535)]), ("clara", [(-.09, .68), (-.10, .62), (-llega * .5, .50), (-llega * .5, .535)])]
    return q + persona(piel="clara", ropa="rojo", tocado="isis")[-(9 if not malla.BAJO else 7):]


GLIFOS = [
    [[(-.4, .1), (.4, .1), (.4, .3), (-.4, .3)], [(-.3, .45), (-.1, .45), (-.1, .95), (-.3, .95)], [(.1, .45), (.3, .45), (.3, .95), (.1, .95)]],
    [[(-.45, .2), (.0, .0), (.35, .15), (.45, .45), (.1, .55), (-.2, .45)], [(.2, .5), (.45, .55), (.4, .85), (.15, .85)], [(.4, .62), (.6, .60), (.42, .74)]],      # un pájaro
    [[(-.12, .0), (.12, .0), (.12, .5), (-.12, .5)], [(-.4, .5), (.4, .5), (.4, .62), (-.4, .62)], [(-.18, .66), (.0, 1.0), (.18, .66)]],
    [[(-.5, .5), (-.1, .8), (.3, .75), (.5, .5), (.1, .3), (-.2, .3)]],      # un ojo
    [[(-.5, .1), (-.25, .35), (0, .1), (-.02, -.05), (-.25, .18), (-.48, -.05)], [(0, .1), (.25, .35), (.5, .1), (.48, -.05), (.25, .18), (.02, -.05)], [(-.4, .6), (.4, .6), (.4, .85), (-.4, .85)]],
    [[(-.1, .0), (.1, .0), (.14, .6), (-.14, .6)], [(-.3, .6), (.3, .6), (.2, .95), (-.2, .95)]],
    [[(-.4, .0), (.4, .0), (.4, .16), (-.15, .16), (-.15, .9), (-.4, .9)]],      # el trono
]


def glifo(m, P, x, z, e, cual, tinta="negro", capa=.003):
    n = P(0, 0, 1) - P(0, 0, 0)
    t = TINTA[tinta] if isinstance(tinta, str) else tinta
    for q in GLIFOS[cual % len(GLIFOS)] + ([_aro(0, .5, .25, 8)] if cual % 9 == 0 else []):
        m.cara([P(x + a * e, z + b * e, capa) for a, b in q], [uvr("lona", .5 + a * e, .1 + b * e) for a, b in q], n, t)


@pieza
def mural(m, P, a0, a1, z0, z1, escena):
    """Un paño de estuco pintado, con su marco: abajo la raya azul del dibujo, arriba la fila de lotos."""
    n = P(0, 0, 1) - P(0, 0, 0)
    base = .024
    Q = lambda a, b, c=0.0: P(a, b, base + c)
    f = lambda x0, x1, y0, y1, t, c=0.0: m.cara([Q(x0, y0, c), Q(x1, y0, c), Q(x1, y1, c), Q(x0, y1, c)], [uvr("yeso", 1 + a, .02 + (y1 - b)) for a, b in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], n, t)
    f(a0, a1, z0, z1, (1.14, 1.0, .74))
    for (x0, x1, y0, y1) in ((a0, a1, z1, z1), (a0, a0, z0, z1), (a1, a1, z0, z1)):      # el canto
        m.cara([Q(x0, y0), Q(x1, y1 if x0 == x1 else y0), P(x1, y1 if x0 == x1 else y0, 0), P(x0, y0, 0)], [uvr("yeso", .1, .1)] * 4, (P(1, 0) - P(0, 0)) * (0 if x0 != x1 else -1 if x0 == a0 else 1) + ARRIBA * (x0 != x1), (.9, .78, .56))
    f(a0, a1, z0 + .030, z0 + .070, TINTA["azul"], .003)
    f(a0, a1, z0 + .076, z0 + .084, TINTA["rojo"], .003)
    m.cara([Q(a0, z1 - .055, .003), Q(a1, z1 - .055, .003), Q(a1, z1 - .008, .003), Q(a0, z1 - .008, .003)], [uvr("friso", *q) for q in ((.3, .12), (.3 + a1 - a0, .12), (.3 + a1 - a0, .004), (.3, .004))], n, (1.05, 1.02, .98))
    h, z = z1 - z0 - .175, z0 + .088
    if escena == "ofrenda":
        c = a0 + .165
        _poner(m, Q, isis_sentada(), c, z, h * .90, 1)
        L = a1 - a0
        for i, (g, r, t, l) in enumerate((("ofrece", "blanco", "rey", "vaso"), ("ofrece", "blanco", None, "pan"), ("ofrece", "verde", None, "loto"))):
            x = c + .235 + .180 * i
            if x < a1 - .05:
                _poner(m, Q, persona(g, r, "piel" if r == "blanco" else "clara", t, l), x + .02, z, h * .90, -1)
        for i in range(cerca(9, 0)):
            glifo(m, Q, a0 + .29 + .066 * (i % 7), z + h * (1.0 if i < 7 else .9), .034, i * 5 + 2, "negro" if i % 3 else "rojo")
    else:
        c = (a0 + a1) / 2
        _poner(m, Q, isis_alada(((a1 - a0) / 2 - .10) / (h * .86)), c, z + .005, h * .86, 1)
        for s in (-1, 1):
            x = c + s * ((a1 - a0) / 2 - .055)
            for i in range(cerca(4, 0)):
                glifo(m, Q, x, z + .02 + .075 * i, .044, i * 4 + s + 2, "negro" if i % 2 else "rojo")


# ---------- lo del frente ----------
@pieza
def obelisco(m, x, y, h=1.50):
    """Una aguja de cuatro caras forradas en oro, con su punta, sobre un dado de piedra oscura. En cada cara, una columna de signos hundidos."""
    m.bloque((x, y, .030), (.36, .36, .10), "roca", .012, tono=por(CLARA, .84), sin=("z-",), jit=.004)
    m.bloque((x, y, .150), (.26, .26, .16), "roca", .014, tono=(.52, .40, .30), sin=("z-",), jit=.004)
    z0, a, b = .23, .098, .060
    zp = z0 + h - .17
    for i, n in enumerate((V((0, -1, 0)), V((1, 0, 0)), V((0, 1, 0)), V((-1, 0, 0)))):
        d = ARRIBA.cross(n)
        en = lambda s, z, c=0.0: V((x, y, 0)) + n * (a + (b - a) * (z - z0) / (zp - z0) + c) + d * s + ARRIBA * z
        w = lambda z: a + (b - a) * (z - z0) / (zp - z0)
        k = cerca(5, 2)
        for j in range(k):                    # chapas de oro, una sobre otra
            za, zb = z0 + (zp - z0) * j / k, z0 + (zp - z0) * (j + 1) / k
            t = por(ORO, m.r.uniform(.88, 1.10))
            u = .05 + .25 * i
            m.cara([en(-w(za), za), en(w(za), za), en(w(zb), zb), en(-w(zb), zb)], [uvr("bronce", *q) for q in ((u, .278), (u + 2 * w(za), .278), (u + 2 * w(za), .172), (u, .172))], n, [por(t, .92)] * 2 + [por(t, 1.08)] * 2)
        punta = V((x, y, z0 + h))
        m.cara([en(-w(zp), zp), en(w(zp), zp), punta], [uvr("bronce", *q) for q in ((.1, .275), (.25, .275), (.17, .175))], n + ARRIBA * .4, por(ORO, 1.35))
        g = cerca(12, 6)
        for j in range(g):
            z = z0 + .05 + (zp - z0 - .09) * j / g
            e = w(z) * 1.30
            glifo(m, lambda s, q, c=0.0: en(s, q, c), 0, z, min(e, (zp - z0) / g * .92), j * 5 + i * 2 + (3 if x > 1.4 else 0), (.34, .22, .10), cerca(.002, .004))
        for s in (-1, 1) if not malla.BAJO else ():
            m.cara([en(s * w(z0) * .80, z0 + .03, .002), en(s * w(z0) * .86, z0 + .03, .002), en(s * w(zp) * .86, zp - .03, .002), en(s * w(zp) * .80, zp - .03, .002)], [uvr("yeso", .1, .1)] * 4, n, (.40, .27, .12))


@pieza
def estatua(m, t=(1.42, 1.32, 1.14)):
    """Isis en su trono, de piedra blanca y granito negro. Mira a +X; el origen, abajo y en el medio."""
    r2 = "piedra"
    m.bloque((.0, 0, .070), (.40, .26, .18), r2, .012, tono=por(CLARA, .86), sin=("z-",), jit=.003)
    z = .160
    m.bloque((-.045, 0, z + .105), (.20, .215, .21), r2, .010, tono=GRANITO, sin=("z-",), jit=.002)
    m.bloque((-.125, 0, z + .27), (.040, .205, .14), r2, .008, tono=GRANITO, sin=("z-",))
    m.bloque((.105, 0, z + .014), (.13, .17, .030), r2, .006, tono=GRANITO, sin=("z-",))
    for s in (-1, 1):
        y = s * .043
        # la falda y las piernas, juntas y firmes
        m.tubo((-.085, y, z + .245), (.075, y, z + .238), .050, .044, cerca(10, 10), r2, t, caps=(False, False))
        m.torno((.078, y, z + .238), [(.001, -.046), (.030, -.036), (.045, 0), (.034, .034), (.001, .046)], cerca(9, 8), r2, t)
        m.tubo((.080, y, z + .235), (.088, y, z + .035), .041, .031, cerca(10, 10), r2, por(t, .96), caps=(False, False))
        m.bloque((.120, y, z + .042), (.090, .046, .028), r2, .008, tono=t, sin=("z-",))
        # los brazos: el hombro, el codo contra el trono y la mano sobre la rodilla
        h, c, w = V((-.062, s * .092, z + .455)), V((-.055, s * .108, z + .318)), V((.055, s * .055, z + .292))
        m.tubo(h, c, .030, .025, cerca(8, 8), r2, t, caps=(False, False))
        m.torno(h, [(.001, -.030), (.028, -.012), (.029, .010), (.001, .030)], cerca(8, 8), r2, t)
        m.tubo(c, w, .025, .018, cerca(8, 8), r2, t, caps=(False, False))
        m.torno(c, [(.001, -.026), (.025, 0), (.001, .026)], cerca(8, 8), r2, t)
        m.bloque(w + V((.026, 0, -.004)), (.062, .034, .018), r2, .006, tono=por(t, 1.05))
        if not malla.BAJO:
            m.torno(c.lerp(w, .75), [(.024, -.012), (.026, 0), (.024, .012)], 8, "bronce", ORO, giro=(w - c).to_track_quat("Z", "Y").to_matrix())
    from mathutils import Matrix
    G = Matrix.Diagonal(V((.72, 1.12, 1)))
    m.torno((-.062, 0, z + .20), [(.080, 0), (.066, .08), (.054, .14), (.070, .205), (.080, .250), (.064, .285), (.026, .300), (.026, .335)], cerca(14, 14), r2, t, giro=G)
    for s in (-1, 1) if not malla.BAJO else ():
        m.torno((-.016, s * .034, z + .395), [(.026, -.012), (.022, .008), (.001, .018)], 8, r2, t, giro=V((1, 0, .1)).to_track_quat("Z", "Y").to_matrix())
    m.torno((-.062, 0, z + .452), [(.070, 0), (.088, .012), (.052, .036), (.030, .040)], cerca(14, 14), "oro", SOL, giro=G)      # el collar
    # la cabeza y la peluca, que cae en tres
    cz = z + .555
    m.torno((-.034, 0, cz), [(.001, -.052), (.026, -.040), (.038, -.010), (.040, .018), (.030, .044), (.001, .058)], cerca(12, 10), r2, por(t, 1.05), giro=Matrix.Diagonal(V((1.0, .88, 1))))
    neg = (.24, .24, .30)
    m.torno((-.072, 0, cz + .010), [(.046, -.050), (.054, -.012), (.054, .022), (.040, .050), (.001, .064)], cerca(12, 10), r2, neg, giro=Matrix.Diagonal(V((.92, 1.0, 1))))
    m.bloque((-.100, 0, cz - .075), (.038, .098, .15), r2, .012, tono=neg)
    for s in (-1, 1):
        m.tubo((-.055, s * .050, cz + .010), (-.018, s * .050, cz - .130), .021, .017, cerca(7, 8), r2, neg, caps=(False, True))
    if not malla.BAJO:                        # la cara
        m.bloque((.007, 0, cz - .004), (.012, .009, .020), r2, .003, tono=t)
        for s in (-1, 1):
            m.bloque((.0015, s * .015, cz + .009), (.004, .014, .006), r2, 0, tono=(.16, .15, .17))
        m.bloque((.0025, 0, cz - .022), (.004, .016, .005), r2, 0, tono=por(t, .62))
    m.torno((-.062, 0, cz + .056), [(.036, 0), (.040, .022), (.030, .024)], cerca(10, 10), "oro", SOL)
    corona(m, (-.062, 0, cz + .070), .185, (1, 0, 0))


@pieza
def mastil(m, x, y, h, ata):
    """El palo de cedro pintado de blanco, tomado a la torre con dos abrazaderas de cobre; la punta, dorada. ata = hacia dónde está la torre (±1 en x)."""
    c = V((x, y, TARIMA))
    m.bloque(c + ARRIBA * .035, (.10, .10, .09), "roca", .008, tono=(.46, .36, .28), sin=("z-",))
    m.tubo(c, V((x, y, h)), .027, .018, 8, "lona", PALO, segs=2, combado=.004, caps=(False, True))
    m.torno((x, y, h - .012), [(.018, 0), (.026, .010), (.030, .035), (.020, .055), (.004, .110)], cerca(8, 8), "bronce", ORO)
    for z, w in ((.95, .115), (1.62, .170)):
        m.bloque((x + ata * (w / 2 - .02), y, z), (w + .03, .066, .090), "cobre", .008, tono=COBRE)
        if not malla.BAJO:
            m.torno((x, y, z - .045), [(.034, 0), (.036, .010), (.034, .090), (.030, .092)], 9, "cobre", por(COBRE, 1.15))
    m.mancha((x, y, .90), "oxido", .05, .25, .5)
    return m.M @ V((x, y, h - .16))


@pieza
def brasero(m, x, y):
    """El pebetero de la entrada. Devuelve dónde arde."""
    c = V((x, y, TARIMA))
    m.torno(c, [(.060, 0), (.056, .016), (.022, .035), (.018, .200), (.034, .225), (.070, .255), (.078, .285), (.068, .285), (.040, .262), (.001, .258)], 12, "cobre", (1.15, .95, .66))
    m.cara([c + V((math.cos(i * 1.0472) * .062, math.sin(i * 1.0472) * .062, .275)) for i in range(6)], [uvr("brasa", .19 + math.cos(i * 1.0472) * .1, .12 + math.sin(i * 1.0472) * .1) for i in range(6)], ARRIBA, (1.3, 1.2, 1.1))
    m.mancha(c + ARRIBA * .2, "hollin", .12, 0, .8)
    return m.M @ (c + ARRIBA * .30)


@pieza
def tarima(m):
    """La plataforma: el borde de caliza gastada, el piso de losas rojizas y la rampa de la entrada."""
    for o, d, L in O.lados(2 * AU, 2 * AV):
        n = d.cross(ARRIBA)
        k = cerca(8, 4)
        for i in range(k):
            m.bloque(o + d * (L * (i + .5) / k) - n * .075 + ARRIBA * (TARIMA / 2 - .02 + m.r.uniform(-.003, .003)), (L / k - .004, .15, TARIMA + .04), "roca", .014, math.atan2(d.y, d.x), jit=.005, tono=por(CLARA, m.r.uniform(.82, 1.02)), sin=("z-", "y+"))
    K.piso_de(m, 2 * AU - .26, 2 * AV - .26, TARIMA - .006, 0, 0, (1.02, .66, .48))
    k = cerca(4, 2)
    for i in range(k):                        # la rampa, entre dos bordes
        for s in (-1, 1):
            a, b = AU + .34 * i / k, AU + .34 * (i + 1) / k
            za, zb = TARIMA * (1 - i / k), TARIMA * (1 - (i + 1) / k)
            m.cara([V((a, s * .24, za)), V((b, s * .24, zb)), V((b, 0, zb)), V((a, 0, za))], [uvr("roca", .3 * i + q, .3 + .2 * s + e) for q, e in ((0, 0), (.08, 0), (.08, .24), (0, .24))], (TARIMA, 0, .34), por(CLARA, m.r.uniform(.84, .96)))
    for s in (-1, 1):
        m.viga((AU - .02, s * .265, TARIMA - .02), (AU + .36, s * .265, .005), .055, .075, reg="roca", tono=por(CLARA, .98), bisel=.15)


@pieza
def ofrendas(m):
    """Lo que trae la gente, contra la pared de las pinturas y en la entrada."""
    f = lambda x, y, *a, **k: K.vasija(m, (x, y, TARIMA), *a, **k)
    f(.40, -AV + .03, .15)
    f(.50, -AV + .05, .12, "yeso", K.TERRACOTA)
    K.canasto(m, (-.42 + .02, -AV + .035, TARIMA), .062)
    K.canasto(m, (1.24, .30, TARIMA), .055)
    f(1.23, -.33, .14)
    for s in (-1, 1):                         # dos matas de papiro en su tinaja, a los lados de la rampa
        m.torno((AU + .10, s * .40, 0), [(.050, 0), (.075, .05), (.080, .10), (.064, .13), (.058, .12)], 10, "alfar", (1.05, 1.0, .95))
        for i in range(cerca(11, 6)):
            a = 2.399 * i
            p = V((AU + .10, s * .40, .11))
            q = p + V((math.cos(a) * .075, math.sin(a) * .075, .24 + .05 * (i % 3)))
            if not malla.BAJO:
                m.tubo(p, q, .005, .004, 4, "hoja", (.60, .74, .34), caps=(False, False))
            for j in range(cerca(5, 3)):
                b = a + 6.283 * j / cerca(5, 3)
                e = V((math.cos(b), math.sin(b), .25)) * .055
                l_ = V((-math.sin(b), math.cos(b), 0)) * cerca(.012, .022)
                m.cara([q - l_, q + e, q + l_], [uvr("hoja", .05, .02), uvr("hoja", .08, .13), uvr("hoja", .11, .02)], ARRIBA, (.62, .84, .34))


@pieza
def arena(m):
    """Los cascotes y las piedras que quedaron al pie, medio tapados."""
    r = m.r
    for x, y in ((-1.36, -.70), (-1.38, .55), (.55, 1.40), (-.40, 1.40), (1.42, 1.05), (.05, -1.38)):
        for _ in range(cerca(2, 1)):
            m.bloque((x + r.uniform(-.06, .06), y + r.uniform(-.05, .05), .005), (r.uniform(.07, .13), r.uniform(.06, .10), .07), "roca", .012, r.uniform(0, 3), (r.uniform(-.2, .2), r.uniform(-.2, .2)), tono=por(ARENA, r.uniform(.75, .95)), jit=.010, sin=("z-",))


# ---------- el daño ----------
@pieza
def escombros(m, x0, x1, y0, y1, n, z=0.0, e=1.0):
    for _ in range(n):
        c = V((m.r.uniform(x0, x1), m.r.uniform(y0, y1), z))
        if m.r.random() < .75:
            m.bloque(c + ARRIBA * .03 * e, (.14 * e * m.r.uniform(.7, 1.3), .10 * e, .080 * e), "roca", 0, m.r.uniform(0, 3), (m.r.uniform(-.5, .5), m.r.uniform(-.4, .4)), tono=por(ARENA, m.r.uniform(.70, 1.0)), jit=.014)
        else:
            m.bloque(c + ARRIBA * .012, (.08, .05, .03), "yeso", 0, m.r.uniform(0, 3), (m.r.uniform(-.4, .4), 0), tono=por((1.05, .70, .46), m.r.uniform(.7, 1)), jit=.006)


def boquete(m, P, x, z, w, h, sem=0, tono=(.42, .33, .22)):
    """Donde saltó la cara de la pared: un hueco de borde roto, con el relleno a la vista."""
    r = random.Random(sem)
    n = P(0, 0, 1) - P(0, 0, 0)
    k = 10
    q = [(x + math.cos(2 * math.pi * i / k) * w / 2 * r.uniform(.72, 1.15), z + math.sin(2 * math.pi * i / k) * h / 2 * r.uniform(.72, 1.15)) for i in range(k)]
    c = P(x, z, .030)
    for a, b in zip(q, q[1:] + q[:1]):
        A, B = P(*a, .036), P(*b, .036)
        m.cara([c, A, B], [uvr("mampo", 1 + e.x + e.y, .1 + (e.z * .4) % .6) for e in (c, A, B)], n, [por(tono, .55)] + [tono] * 2)
        m.bloque(A.lerp(B, .5) - n * .016, (r.uniform(.05, .08),) * 3, "roca", 0, r.uniform(0, 3), (r.uniform(-.4, .4), .3), tono=por(ARENA, r.uniform(.75, 1.0)), jit=.010)


def golpes(m):
    """Dañado: la torre de adelante sin el remate, un boquete en la del este, y el techo de rollos hundido."""
    A, B, h = FT[0] - 2 * TALUD, FT[1] - 2 * TALUD, ALTO_T
    with puesto(m, *TORRES[0][:2]):
        z = h - .36
        m.cara([V((x * A / 2, y * B / 2, z + .030)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("mampo", 1 + .3 * i, .1 + .2 * (i % 2)) for i in range(4)], ARRIBA, (.62, .48, .32))
        r = random.Random(4)
        for i in range(17):
            x, y = r.uniform(-.13, .13), r.uniform(-.28, .28)
            q = .15 * max(0, 1 - abs(x) * 3) * (1 if y > 0 else .55)
            m.bloque((x, y, z + .05 + q * .5), (.12 * r.uniform(.7, 1.3), .11, .09 + q), "roca", 0, r.uniform(0, 3), (r.uniform(-.25, .25), r.uniform(-.25, .25)), tono=por(ARENA, r.uniform(.70, 1.05)), jit=.014, sin=("z-",))
        o, d, L = O.lados(*FT)[0]
        P, largo, n = cara_en_talud(o, d, L, TARIMA - .01, h - .36, TALUD)
        boquete(m, P, .22, 1.62, .26, .42, 3)
    escombros(m, .50, 1.20, -1.62, -1.40, 11, 0, 1.0)
    escombros(m, .10, .55, -1.05, -.60, 6, ALERO + .12, .9)
    hundido(m, -.30, -.80, .50, .46, 1)


def hundido(m, u, v, w, f, sem, quemado=False):
    """Un agujero en el techo de rollos, con las cañas quebradas."""
    r = random.Random(sem)
    pend = (ALTO_SALA - ALERO - .035) / (AV - .105 - NAVE)
    s = -1 if v < 0 else 1
    en = lambda x, y, e=0.0: V((x, y, ALERO + .035 + (AV - .105 - abs(y)) * pend + .058 + e))
    nn = V((0, s * pend, 1)).normalized()
    k = 11
    q = [en(u + math.cos(2 * math.pi * i / k) * w / 2 * r.uniform(.75, 1.15), v + math.sin(2 * math.pi * i / k) * f / 2 * r.uniform(.75, 1.15)) for i in range(k)]
    c = en(u, v)
    for a, b in zip(q, q[1:] + q[:1]):
        m.cara([c, a, b], [uvr("hueco", .1, .05)] * 3, nn, (.5, .45, .4))
    for i in range(3):                        # las vigas de abajo, a la vista
        y = v + f * (i - 1) * .27
        a, b = en(u - w * .46, y, -.075), en(u + w * (.46 if i != 1 else .05), y, -.075 if i != 1 else -.14)
        m.viga(a + ARRIBA * .055, b + ARRIBA * .055, .045, .045, tono=por(CARBON if quemado else (.62, .44, .30), r.uniform(.8, 1.4)), bisel=0)
    for i in range(7):
        x = u + w * ((i + .5) / 7 - .5)
        for t in (-1, 1):
            L = f * r.uniform(.08, .30)
            a = en(x, v + t * f * .52, .0)
            m.tubo(a, a + V((r.uniform(-.02, .02), -t * L, -.02)), .034, .022, 6, "azotea", por(CARBON if quemado else (1.0, .76, .50), r.uniform(.8, 1.3)), caps=(False, True))


def incendio(m):
    """Muy dañado: más techo hundido y quemado, boquetes en la torre del oeste, y las vigas quemadas."""
    hundido(m, .22, -.72, .42, .40, 2, True)
    hundido(m, -.35, .78, .60, .44, 3, True)
    with puesto(m, *TORRES[2][:2]):
        o, d, L = O.lados(*FA)[0]
        P, largo, n = cara_en_talud(o, d, L, TARIMA - .01, ALTO_A - .36, TALUD)
        boquete(m, P, .24, 1.50, .28, .40, 8)
        o, d, L = O.lados(*FA)[1]
        P, largo, n = cara_en_talud(o, d, L, TARIMA - .01, ALTO_A - .36, TALUD)
        boquete(m, P, .30, 1.72, .32, .30, 9)
    for a, b in (((-.75, -1.42, .02), (-.62, -1.10, .75)), ((.18, -1.45, .02), (-.10, -1.16, .60)), ((1.35, .22, .10), (1.05, -.05, .80)), ((.0, -.12, Z_NAVE + .07), (.55, .20, Z_NAVE + .28))):
        m.viga(a, b, .055, .055, tono=por(CARBON, 1.3), bisel=0)
    escombros(m, -.90, .30, -1.58, -1.40, 11, 0, 1.0)
    escombros(m, 1.35, 1.70, -.20, .25, 7, 0, .9)


_poner_mapa = mapa.poner


def _sin_lo_roto(grupos, *a, **k):
    """Lo del daño no entra en el mapa propio: ahí le haría sombra al edificio sano. Lleva la oclusión por vértice, como toda pieza chica."""
    _poner_mapa([([m for m in mallas if m.paneles], e) for mallas, e in grupos], *a, **k)
    for mallas, _ in grupos:
        for m in mallas:
            m.UV2 = getattr(m, "UV2", [(8 / 1024, 1 - 8 / 1024)] * len(m.P))


mapa.poner = _sin_lo_roto
_png = mapa.tx.png


def _sin_musgo(ruta, a):
    """En el desierto no hay musgo: lo que mapa.py pinta de verde en la piedra es acá arena que se pegó."""
    verde = (a[..., 1] - a[..., 0]).clip(0, 1)
    a = a.copy()
    a[..., :3] += (.735 - a[..., :3]) * .30        # y sin lluvia, la mitad de las chorreaduras
    a[..., 0] = (a[..., 0] + verde * 1.5).clip(0, 1)
    a[..., 1] = (a[..., 1] + verde * .25).clip(0, 1)
    a[..., 2] = (a[..., 2] + verde * .10).clip(0, 1)
    _png(ruta, a)


mapa.tx.png = _sin_musgo

# ---------- todo junto
ALTO_T, ALTO_A = 2.42, 2.32                # las del frente y las de atrás
FT, FA = (.60, .86), (.60, .78)            # sus pies: ancho y fondo
TORRES = [(.83, -.80, *FT, ALTO_T), (.83, .80, *FT, ALTO_T), (-.85, -.62, *FA, ALTO_A), (-.85, .78, *FA, ALTO_A)]
LUGARES, BANDERAS = {}, []


def armar():
    m, suelta, golpe, fuego = Malla(8801), Malla(8802), Malla(8803), Malla(8804)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    BANDERAS.clear()
    lugar = (*CENTRO, 0, GIRO)
    with puesto(m, *lugar), puesto(suelta, *lugar):
        tarima(m); van("tarima")
        for i, t in enumerate(TORRES):
            torre(m, *t) if i else torre_partida(m, suelta, *t)
        van("torres")
        P, pu, L = sala(m, -1)
        mural(m, P, .10, pu[0] - .07, TARIMA + .05, ALERO - .03, "ofrenda")
        mural(m, P, pu[1] + .07, L - .10, TARIMA + .05, ALERO - .03, "alas")
        van("sala del sur")
        sala(m, 1); van("sala del norte")
        nave(m); van("nave")
        portada(m); van("portada")
        for s in (-1, 1):
            obelisco(m, 1.88, s * .56 - .02)
        van("obeliscos")
        for s in (-1, 1):
            with puesto(m, 1.50, s * .56, .0, s * -4, 1.12):
                estatua(m)
        van("estatuas")
        for s in (-1, 1):
            for v, h in ((.62, 3.58), (.93, 3.40)):
                BANDERAS.append(mastil(m, 1.20, s * v, h, -1))
        for v0 in (-.60, .78):
            for v, h in ((-.16, 3.42), (.15, 3.26)):
                BANDERAS.append(mastil(m, -1.21, v0 + v, h, 1))
        van("mástiles")
        LUGARES["Antorcha1"], LUGARES["Antorcha2"] = brasero(m, 1.16, -.36), brasero(m, 1.16, .36)
        LUGARES["Incienso"] = m.M @ V((.30, 0, Z_NAVE + .10))
        ofrendas(m)
        arena(m); van("alrededor")
        # la diosa, grabada en la cara de la torre que mira a la cámara
        o, d, L = O.lados(TORRES[0][2], TORRES[0][3], *TORRES[0][:2])[0]
        P, largo, n = cara_en_talud(o, d, L, TARIMA - .01, ALTO_T - .36, TALUD)
        talla(m, lambda a, b, c=0.0: P(a + L / 2 - TALUD * (b - TARIMA) / (ALTO_T - .36 - TARIMA), b, .038 + c)); van("talla")
    ensuciar(m, 0, 0, .10, .60, 9)
    with puesto(golpe, *lugar), puesto(fuego, *lugar):
        golpes(golpe)
        incendio(fuego)
    print("  " + ", ".join(cuenta), flush=True)
    for q in (m, suelta, golpe, fuego):
        O.cerrar(q, 8, .010, rayos=32)
    golpe.paneles = fuego.paneles = []
    return {"sede": m, "sano_remate": suelta, "dano1_golpes": golpe, "dano2_incendio": fuego}


@pieza
def talla(m, P):
    """El nombre de la diosa, grabado en una columna de la torre: signos hundidos entre dos rayas, y el sol arriba."""
    t = (.17, .10, .06)
    for s in (-1, 1):
        q = [(s * .098, .42), (s * .112, .42), (s * .112, 1.66), (s * .098, 1.66)]
        m.cara([P(*e, .004) for e in q], [uvr("roca", .1 + a, .02 + b * .3) for a, b in q], P(0, 0, 1) - P(0, 0, 0), t)
    n = cerca(8, 5)
    for i in range(n):
        glifo(m, P, 0, .46 + (.98 / n) * i, min(.135, .84 / n), i * 5 + 6, t, .004)
    disco(m, P(0, 1.565, .004), .068, P(0, 0, 1) - P(0, 0, 0), SOL, .020)


def torre_partida(m, suelta, cx, cy, a, b, h):
    """La de adelante: su remate va en la malla de lo que se cae."""
    hecha = Malla(8811)
    hecha.M = m.M
    torre(hecha, cx, cy, a, b, h)
    z = h - .36
    de_arriba = lambda t: min(hecha.P[i].z for i in t) > z - .012
    for q, si in ((m, False), (suelta, True)):
        separar(q, hecha, lambda t, si=si: de_arriba(t) == si)
    m.manchas += hecha.manchas


def separar(a, de, cual):
    """Le pasa a la malla a los triángulos de la otra que elige cual(índices). a va primero: así la obra sabe de qué parte son."""
    q = Malla()
    ts = [t for t in de.T if cual(t)]
    ids = sorted({i for t in ts for i in t})
    nuevo = {i: k for k, i in enumerate(ids)}
    for x in ("P", "N", "UV", "C", "X"):
        setattr(q, x, [getattr(de, x)[i] for i in ids])
    q.T = [tuple(nuevo[i] for i in t) for t in ts]
    a.pegar(q)


def banderas():
    """Los ocho estandartes, cada uno en su nodo: el viento los mueve desde el palo."""
    for i, p in enumerate(BANDERAS):
        m = Malla(8820)
        l, h, nu, nv, reg = .60, .27, 7, 2, "insignia"
        lw, lh = REG[reg][2] / PX, REG[reg][3] / PX
        for s in (1, -1):
            m.grilla(lambda a, b: (V((l * a / nu * (1 - (.12 if a == nu and b == 1 else 0)), -.001 * s, (.5 - b / nv) * h * (1 - .18 * a / nu))), uvr(reg, .012 + a / nu * (lw - .024), .012 + b / nv * (lh - .024)), (1, 1, 1)), nu, nv, hacia=(0, -s, 0))
        m.A = [1.0] * len(m.P)
        m.objeto(f"bandera{i + 1}", "normando_viento").location = p + V((.016, 0, 0))


if __name__ == "__main__":
    import sede_obra
    # las banderas caen con su asta; las llamas se apagan apenas se mueve lo suyo
    sede_obra.PRENDIDOS = lambda: {**{f"bandera{i + 1}": (p, True) for i, p in enumerate(BANDERAS)}, **{n: (LUGARES[n], False) for n in ("Antorcha1", "Antorcha2")}}
    taller.sacar("egipcia_sede", armar, (1024, 1024), 8, extras=banderas, salida=etnia.carpeta(D), huella=(4, 4), obras=taller.con_obra({"sede": sede_obra}, sys.modules[__name__], K, O, ob))
    taller.anotar("edificios/edificio1_8.tscn", LUGARES)
