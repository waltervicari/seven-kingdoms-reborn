"""El fuerte vikingo de 3x3: un trelleborg chico, el recinto redondo de los reyes daneses de hacia 980.

Se reconoce como fuerte por lo mismo que los otros: el recinto cerrado con su portón al sur, la torre alta al medio, las armas gigantes atadas al costado
del noroeste, más altas que todo, y el escudo enorme al lado del portón. Lo demás es vikingo:
  el recinto     redondo, como Trelleborg y Fyrkat: un terraplén de tepes y, arriba, una empalizada de troncos con su pasarela por adentro
  el portón      un pasaje forrado de troncos, con su puente; a los lados, dos rodas de barco talladas, con cabeza de dragón
  la torre       de vigas cruzadas sobre tablas embreadas, con dos techos, el de arriba de tejuelas pintadas del color del reino y un dragón en cada punta
                 de la cumbrera, como las iglesias de madera noruegas
  adentro        la casa larga de costados curvos, y la carpa de un barco, a rayas, con sus tablas cruzadas: la de Gokstad
  las armas      hacha danesa con hilos de plata, hacha barbada, espada de pomo con lóbulos y lanzas con aletas
  el escudo      redondo, de siete tablas pintadas, con borde de cuero cosido y umbo de hierro
No se tiene que confundir con la sede, que es una casa larga de paja con cuernos blancos y sogas rojas: acá no hay paja, ni puntas blancas en la cumbrera.

La cámara mira desde el sur, a 50 grados: la empalizada es más baja adelante, y sube hacia atrás. Medidas en casilleros, frente al sur (-Y), Z arriba.
Los ángulos, en grados, desde el este y para el norte. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
from mathutils import Matrix  # noqa: E402

import malla  # noqa: E402
import mapa  # noqa: E402
import objetos as ob  # noqa: E402
import obra as O  # noqa: E402
import partes as Q  # noqa: E402
import taller  # noqa: E402
import viviendas as S  # noqa: E402
from atlas import PX, REG  # noqa: E402
from malla import ARRIBA, Malla, V, alto_reg, ancho_reg, pieza, por, ruido, terna, uvr  # noqa: E402

R = 1.20                                     # por dónde va la empalizada
CRESTA, ADARVE, PATIO = .30, .47, .06        # el alto del terraplén, el de la pasarela y el del patio
HONDO = .235                                 # el ancho de la pasarela
PORTON, ABRE = -86, 19                       # hacia dónde mira el portón, y cuánto ocupa a cada lado
ROTO = (-156, -121)                          # el tramo de empalizada que se cae
TORRE, GIRO_TORRE = (-.05, .30), 13
CASA, GIRO_CASA = (.565, .02), 8
CARPA, GIRO_CARPA = (-.43, -.40), 100
BREA = (.60, .47, .38)                       # la madera embreada de la torre: el escalón oscuro
TRONCO = (1.34, 1.20, 1.00)                  # los palos de la empalizada, pelados y viejos: el escalón claro
VIGA = (1.32, 1.06, .78)                     # las vigas de la torre, a la vista sobre la brea
ROBLE = (1.12, .92, .74)
PISO = (1.02, .78, .56)                      # las tablas que se pisan
TEJUELA = (1.02, .97, .92)                   # la madera de los techos sin pintar
CARBON = (.26, .22, .20)
LADO = V((0, 1, 0))


def cerca(si, no):
    return no if malla.BAJO else si


def polar(a, r, z=0.0):
    a = math.radians(a)
    return V((math.cos(a) * r, math.sin(a) * r, z))


def lejos_de(a, b):
    """Cuántos grados hay entre dos ángulos."""
    return abs((a - b + 180) % 360 - 180)


class puesto:
    """with puesto(m, x, y, z, giro): lo que se arma adentro queda corrido y girado."""

    def __init__(s, m, x=0.0, y=0.0, z=0.0, giro=0.0):
        s.m, s.G = m, O.en(x, y, giro, z)

    def __enter__(s):
        s.M = s.m.M
        s.m.M = s.M @ s.G

    def __exit__(s, *_):
        s.m.M = s.M


def loncha(m, secciones, n, reg="viga", tono=1.0, x=None, cuadrada=2.6, tapas=(True, True), estira=1.0):
    """Un cuerpo que sigue una curva: secciones = [(centro, para arriba, medio alto, de costado, medio ancho)]. cuadrada = 2, un óvalo; más, una caja."""
    L = [0.0]
    for a, b in zip(secciones, secciones[1:]):
        L.append(L[-1] + (V(b[0]) - V(a[0])).length)
    t, n = terna(tono), cerca(n, max(4, n // 2))
    al, an = alto_reg(reg) - .02, ancho_reg(reg)
    u0 = m.r.uniform(.01, max(.011, min(an, 4) - L[-1] * estira - .02))
    fase = math.pi / 4 if n == 4 else 0

    def f(i, j):
        c, up, h, lat, w = secciones[i]
        a = fase + 2 * math.pi * j / n
        k = 1.25 if n == 4 else 1
        return V(c) + V(lat) * (Q.signo(math.cos(a), 2 / cuadrada) * w * k) + V(up) * (Q.signo(math.sin(a), 2 / cuadrada) * h * k), a
    ids = []
    for i in range(len(secciones)):
        fila = []
        for j in range(n + 1):
            p, a = f(i, j)
            c, up, h, lat, w = secciones[i]
            nn = V(lat) * (math.cos(a) / max(w, .004)) + V(up) * (math.sin(a) / max(h, .004))
            fila.append(m.vert(p, nn, uvr(reg, u0 + L[i] * estira, .01 + min(al, .22) * j / n), por(t, 1.0 + .12 * math.sin(a)), x))
        ids.append(fila)
    for i in range(len(ids) - 1):
        for j in range(n):
            m.tri(ids[i][j], ids[i + 1][j], ids[i + 1][j + 1])
            m.tri(ids[i][j], ids[i + 1][j + 1], ids[i][j + 1])
    for i, sg, si in ((0, -1, tapas[0]), (len(secciones) - 1, 1, tapas[1])):
        if si:
            e = V(secciones[min(i + 1, len(secciones) - 1)][0]) - V(secciones[max(i - 1, 0)][0])
            m.cara([f(i, j)[0] for j in range(n)], [uvr(reg, u0 + .02 * math.cos(j), .05 + .02 * math.sin(j)) for j in range(n)], e * sg, t, x=x)


# ---------- el recinto ----------
TEPES = ((1.16, 1.12, 1.34), (.94, 1.08, 1.04), (.94, .80, .84), (1.40, 1.34, 1.52))      # seco, verdoso, el que muestra la tierra y el lavado. Con más azul que rojo: si no, parecen de un reino amarillo
FILAS = ((1.478, -.03), (1.425, .085), (1.345, .195), (1.235, CRESTA + .015), (1.13, CRESTA))


@pieza
def terraplen(m):
    """El anillo de tierra, forrado de tepes: panes de pasto cortados y puestos como ladrillos, uno por uno, comidos por la lluvia. Abierto en el portón."""
    a0, a1 = PORTON + ABRE - 1, PORTON + 360 - ABRE + 1
    n = cerca(46, 26)
    for k, ((r0, z0), (r1, z1)) in enumerate(zip(FILAS, FILAS[1:])):
        q = random.Random(300 + k)
        cortes = [a0] + [a0 + (a1 - a0) * (i + (.5 if k % 2 else 0) + q.uniform(-.16, .16)) / n for i in range(1, n)] + [a1]
        for i in range(n):
            a, b = cortes[i], cortes[i + 1]
            baja, sale = q.uniform(-.012, .012), q.uniform(-.010, .022)
            t = por(TEPES[min(3, int(q.random() ** 1.3 * 4))], q.uniform(.84, 1.14) * (.80 + .07 * k))
            u, v = q.uniform(.02, 1.85), q.uniform(.015, .32)
            g = (b - a) * .012
            e = [polar(a + g, r0 + sale, z0 + baja), polar(b - g, r0 + sale + q.uniform(-.012, .012), z0 + baja), polar(b - g * 2, r1 + sale * .6 + .012, z1 + baja), polar(a + g * 2, r1 + sale * .6 + .012, z1 + baja)]
            w, h = (e[1] - e[0]).length, (e[3] - e[0]).length
            fuera = polar((a + b) / 2, 1, .8)
            na, nb = polar(a, .8, .7), polar(b, .8, .7)
            m.cara(e, [uvr("cesped", *c) for c in ((u, v + h), (u + w, v + h), (u + w, v), (u, v))], fuera, [por(t, .72)] * 2 + [por(t, 1.12)] * 2, normales=[na, nb, nb, na])
            if k and not malla.BAJO:                                 # el canto de abajo, con las raíces colgando: hace la raya de sombra
                m.cara([e[0], e[1], e[1] - polar(b, .030, .022), e[0] - polar(a, .030, .022)], [uvr("cesped", *c) for c in ((u, .4), (u + w, .4), (u + w, .43), (u, .43))], polar((a + b) / 2, 1, -.4), (.62, .50, .42))
        if not malla.BAJO:                                           # la tierra que se ve por las juntas
            nu = 30
            m.grilla(lambda i, j: (polar(a0 + (a1 - a0) * i / nu, (r0, r1)[j] - .016, (z0, z1)[j] - .010), uvr("cesped", .05 + 2.1 * i / nu, .40 + .05 * j), (.50, .40, .34)), nu, 1, hacia=lambda p: V((p[0], p[1], .9)))
    for i in range(cerca(26, 10)):                                   # el pasto que sigue creciendo en el terraplén
        r = random.Random(400 + (i if not malla.BAJO else i * 2))
        k = r.choice((1, 2, 3, 3))
        ob.yuyo(m, polar(r.uniform(a0 + 5, a1 - 5), FILAS[k][0] + .012, FILAS[k][1]), r.uniform(.045, .085), 4)
    for _ in range(cerca(20, 9)):
        a = m.r.uniform(a0 + 4, a1 - 4)
        m.roca(polar(a, 1.485, .0), m.r.uniform(.024, .046), .8, m.r.uniform(.6, .9))


def alto_palo(a):
    """Hasta dónde llega la empalizada: baja adelante, para que se vea el patio, y alta atrás."""
    return .72 + .19 * (.5 + .5 * math.sin(math.radians(a))) ** 1.3


PALOS = 88


def palo(i):
    """El palo i: su ángulo, su radio, hasta dónde llega, cuánto se vuelca y su tono. Sale de su número: es el mismo de cerca y de lejos."""
    r = random.Random(1000 + i)
    a = PORTON + 360 * (i + .5) / PALOS + r.uniform(-.35, .35)
    t = r.random()
    tono = por((1.22, .98, .74), r.uniform(.84, 1.12)) if t < .66 else por((.98, .76, .57), r.uniform(.85, 1.1)) if t < .90 else por((.90, .88, .62), .95)
    return a, r.uniform(.039, .047), alto_palo(a) + r.uniform(-.030, .035) - (.05 if r.random() < .08 else 0), r.uniform(-.014, .014), tono


def empalizada(m, suelta):
    """Troncos hincados en la cresta, uno contra otro y con la punta hecha a hacha, atados a una vara por afuera."""
    for i in range(PALOS):
        a, r, z, vuelca, tono = palo(i)
        if lejos_de(a, PORTON) < ABRE - .5:
            continue
        q = suelta if ROTO[0] < a - 360 * (a > 180) < ROTO[1] else m
        tronco(q, a, r, z, vuelca, tono)
    for a in range(int(PORTON + ABRE + 2), int(PORTON + 360 - ABRE - 10), 11):
        b = a + 11
        q = suelta if ROTO[0] - 6 < (a if a < 180 else a - 360) < ROTO[1] - 2 else m
        vara(q, a, b)


@pieza
def tronco(m, a, r, z, vuelca, tono):
    m.tubo(polar(a, R, CRESTA - .10), polar(a + vuelca * 40, R + .012, z), r * 1.05, r * .96, 8, reg="tablon", tono=tono, caps=(False, False), punta=.075 * m.r.uniform(.8, 1.2), tono_punta=1.28)


@pieza
def vara(m, a, b, z=None):
    """Un tramo de la vara de afuera, con sus ataduras."""
    za, zb = alto_palo(a) - .125, alto_palo(b) - .125
    m.tubo(polar(a - .8, R + .062, za), polar(b + .8, R + .062, zb), .019, .017, 6, tono=por(ROBLE, m.r.uniform(.72, .95)), caps=(True, True))
    if not malla.BAJO:
        for k in (.22, .72):
            e, h = a + (b - a) * k, za + (zb - za) * k
            for dz in (-.012, .010):
                m.viga(polar(e, R + .030, h + dz - .034), polar(e + .5, R + .087, h + dz), .016, .012, arriba=polar(e, 1), reg="cuerda", bisel=0, tono=.95, caps=False)
                m.viga(polar(e + .5, R + .087, h + dz), polar(e + 1.0, R + .030, h + dz + .034), .016, .012, arriba=polar(e, 1), reg="cuerda", bisel=0, tono=.95, caps=False)


@pieza
def adarve(m):
    """La pasarela de tablas, por adentro, sobre postes, y el forro del terraplén."""
    a0, a1 = PORTON + ABRE - 2, PORTON + 360 - ABRE + 2
    r1, r0 = R - .035, R - .035 - HONDO
    nu = cerca(30, 14)
    m.grilla(lambda i, j: (polar(a0 + (a1 - a0) * i / nu, r0 + .02, PATIO - .02 + (ADARVE - PATIO) * j), uvr("tabla", .1 + 6.0 * i / nu % 3.5, .02 + .40 * (1 - j)), por((.60, .50, .42), .8 + .3 * j)), nu, 1, hacia=lambda p: V((-p[0], -p[1], 0)))
    if malla.BAJO:
        n = 34
        for i in range(n):
            a, b = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + .97) / n
            m.cara([polar(a, r0, ADARVE), polar(b, r0, ADARVE), polar(b, r1, ADARVE), polar(a, r1, ADARVE)], [uvr("tablon", *e) for e in ((.1, .01), (.1, .13), (.34, .13), (.34, .01))], ARRIBA, por(PISO, m.r.uniform(.80, 1.05)))
    else:
        n = 74
        for i in range(n):
            a = a0 + (a1 - a0) * (i + .5) / n
            if m.r.random() < .03:
                continue
            m.tabla(polar(a, r0 - m.r.uniform(.0, .03), ADARVE + m.r.uniform(-.004, .004)), polar(a + m.r.uniform(-.6, .6), r1, ADARVE), math.radians((a1 - a0) / n) * 1.08 - .004, .018, ARRIBA, por(PISO, m.r.uniform(.80, 1.08)))
    k = cerca(18, 12)
    for i in range(k + 1):
        a, b = a0 + (a1 - a0) * i / k, a0 + (a1 - a0) * (i + 1) / k
        if i < k:
            m.viga(polar(a, r0 + .006, ADARVE - .032), polar(b, r0 + .006, ADARVE - .032), .040, .044, tono=por(VIGA, m.r.uniform(.70, .90)), caps=False, bisel=cerca(.18, 0))
        m.tubo(polar(a, r0 - .004, PATIO - .02), polar(a, r0 - .004, ADARVE - .01), .026, .023, 6, tono=por(VIGA, m.r.uniform(.72, .92)), caps=(False, False))


@pieza
def patio(m):
    """El piso de tierra pisada, y la calle de tablones que va del portón a la torre, como las de Fyrkat."""
    r, n = R - .035 - HONDO + .04, 14
    uv = lambda p: uvr("cesped", 1.1 + p.x * .8, .24 + p.y * .20)
    for i in range(n):
        q = [V((0, 0, PATIO)), polar(360 * i / n, r, PATIO), polar(360 * (i + 1) / n, r, PATIO)]
        m.cara(q, [uv(p) for p in q], ARRIBA, (1.30, 1.18, 1.22))
    for i in range(cerca(10, 5)):
        t = (i + .5) / cerca(10, 5)
        c = polar(PORTON, .97).lerp(V((-.02, -.10, 0)), t)
        d = V((.99, .05, 0)) * m.r.uniform(.15, .19)
        m.tabla(c - d + ARRIBA * (PATIO + .012), c + d + ARRIBA * (PATIO + .012), .084 * cerca(1, 1.9), .020, ARRIBA, por(ROBLE, m.r.uniform(.85, 1.15)), rota=.02)


# ---------- los dragones ----------
def _curva(q, k):
    """k puntos sobre una curva suave que pasa por los de q (cada uno, una tupla de números)."""
    r = []
    for i in range(k + 1):
        t = i / k * (len(q) - 1)
        j = min(int(t), len(q) - 2)
        f = t - j
        a, b, c, d = q[max(j - 1, 0)], q[j], q[j + 1], q[min(j + 2, len(q) - 1)]
        r.append(tuple(.5 * (2 * B + (C - A) * f + (2 * A - 5 * B + 4 * C - E) * f * f + (3 * B - A - 3 * C + E) * f ** 3) for A, B, C, E in zip(a, b, c, d)))
    return r


@pieza
def dragon(m, base, d, cuello, s, tono=VIGA, segs=13, franja="roda", collar=None):
    """Una roda de barco con su cabeza de dragón. base = el pie; d = hacia dónde mira; cuello = [(adelante, alto, ancho del cuello, grueso)], del pie a la nuca;
    s = el tamaño de la cabeza. collar = entre qué puntos (de 0 a 1) va la faja del reino."""
    base, d = V(base), V(d).normalized()
    lat = d.cross(ARRIBA).normalized()
    k = cerca(segs, max(5, segs // 2))
    pts = _curva(cuello, k)
    P = [base + d * q[0] + ARRIBA * q[1] for q in pts]
    E = [(P[min(i + 1, k)] - P[max(i - 1, 0)]).normalized() for i in range(k + 1)]
    F = [e.cross(lat).normalized() for e in E]                       # hacia la garganta
    F = [f if f.dot(d) + f.z * -.2 > 0 else -f for f in F]
    L = [0.0]
    for a, b in zip(P, P[1:]):
        L.append(L[-1] + (b - a).length)
    lw, lh = ancho_reg(franja), alto_reg(franja)
    esc = min(1.5, (lw - .02) / L[-1])
    for sg in (-1, 1):                                               # los dos costados, tallados
        m.grilla(lambda i, j: (P[i] + lat * (sg * pts[i][3] / 2) + F[i] * (pts[i][2] * (j - .5)), uvr(franja, .01 + L[i] * esc, .004 + (lh - .008) * j), por(tono, 1.0)), k, 1, hacia=lat * sg)
    for sg, kk in ((1, 1.12), (-1, .80)):                            # el filo de adelante y el de atrás
        m.grilla(lambda i, j: (P[i] + F[i] * (sg * pts[i][2] / 2) + lat * (pts[i][3] * (j - .5)), uvr("viga", .1 + L[i], .02 + .08 * j), por(tono, kk)), k, 1, hacia=lambda p: F[min(range(k + 1), key=lambda i: (P[i] - V(p)).length)] * sg)
    if collar:
        for i in range(k):
            if collar[0] <= (i + .5) / k <= collar[1]:
                a, b = (P[i], P[i + 1])
                m.viga(a, b + (b - a) * .04, pts[i][3] + .014, pts[i][2] + .014, arriba=F[i], reg="tablon", bisel=0, tono=(1.15, 1.12, 1.1), x=1.0, caps=False)
    n = cerca(9, 4)                                                  # la crin: mechones parados, pintados del color del reino
    for i in range(n):
        q = .30 + .70 * i / (n - 1) * (k - .01) / k
        j = min(k - 1, int(q * k))
        f = q * k - j
        h, w = s * (.16 + .34 * q), .62 * L[-1] / n * cerca(.72, .85)
        c = P[j].lerp(P[j + 1], f) - F[j] * (pts[j][2] * .46)
        z = [c - E[j] * w * .5, c + E[j] * w * .5, c - F[j] * h - E[j] * w * .75]
        for sg in (-1, 1):
            m.cara([p + lat * (sg * pts[j][3] * e) for p, e in zip(z, (.40, .40, .06))], [uvr("tablon", *e) for e in ((.1, .03), (.14, .03), (.12, .09))], lat * sg, (1.2, 1.15, 1.1), x=1.0)
        m.cara([z[1] + lat * pts[j][3] * .4, z[1] - lat * pts[j][3] * .4, z[2]], [uvr("tablon", *e) for e in ((.1, .03), (.14, .03), (.12, .09))], E[j], (1.2, 1.15, 1.1), x=1.0)
    # la cabeza
    c, e = P[-1], (d * .97 - ARRIBA * .16).normalized()
    up = lat.cross(e)
    up = up if up.z > 0 else -up
    G = lambda u, v, w=0.0: c + e * (u * s) + up * (v * s) + lat * (w * s)
    cuerpo = lambda q, tn, kk=2.8: loncha(m, [(G(u, (a + b) / 2), up, (a - b) / 2 * s, lat, w * s) for u, a, b, w in q], 8, reg="tablon", tono=por((1.46, 1.10, .72), tn), cuadrada=kk)
    arriba = [(-.42, .20, -.50, .30), (.02, .46, -.36, .36), (.45, .50, -.06, .33), (.95, .26, -.02, .24), (1.38, .28, .02, .21), (1.62, .40, .08, .17), (1.78, .30, .16, .08)]
    abajo = [(-.05, -.22, -.54, .27), (.42, -.40, -.62, .22), (.92, -.40, -.58, .17), (1.32, -.26, -.42, .13), (1.46, -.14, -.26, .06)]
    if malla.BAJO:
        arriba, abajo = [arriba[i] for i in (0, 2, 3, 5)], [abajo[i] for i in (0, 2, 4)]
    cuerpo(arriba, 1.12)
    cuerpo(abajo, .95)
    for sg in (-1, 1):                                               # las orejas, echadas para atrás
        q = [(G(.10, .42, sg * .22), .11), (G(-.28, .66, sg * .30), .085), (G(-.62, .62, sg * .34), .02)]
        for (a, ra), (b, rb) in zip(q, q[1:]) if not malla.BAJO else ((q[0], q[2]),):
            m.tubo(a, b, ra * s, rb * s, 6, tono=por(tono, 1.2), caps=(False, False))
        if malla.BAJO:
            continue
        gira = Matrix((e, up, lat * sg)).transposed()
        m.torno(G(.40, .27, sg * .29), [(.15 * s, 0), (.15 * s, .05 * s), (.10 * s, .07 * s), (.09 * s, .04 * s)], 8, "viga", por(tono, 1.25), giro=gira)      # el ojo
        m.torno(G(.40, .27, sg * .30), [(.085 * s, 0), (.06 * s, .06 * s), (.001, .08 * s)], 7, "hierro", 1.9, giro=gira)
        for u, h in ((.62, .17), (.82, .13), (1.02, .13), (1.22, .15), (1.44, .22)):      # los dientes, para abajo
            m.cara([G(u - .06, .02, sg * .20), G(u + .06, .02, sg * .20), G(u + .02, -h, sg * .17)], [uvr("lienzo", .05, .05)] * 3, lat * sg, (1.6, 1.5, 1.3))
        for u in (.72, .98, 1.22):
            m.cara([G(u - .05, -.42 + (u - .6) * .22, sg * .15), G(u + .05, -.42 + (u - .6) * .22, sg * .15), G(u + .02, -.25 + (u - .6) * .22, sg * .14)], [uvr("lienzo", .05, .05)] * 3, lat * sg, (1.6, 1.5, 1.3))
    if not malla.BAJO:                                               # la lengua, pintada
        for sg in (-1, 1):
            m.cara([G(.3, -.26, -.10), G(.3, -.26, .10), G(1.25, -.10, .06), G(1.62, -.16, .0), G(1.25, -.10, -.06)], [uvr("lienzo", .05, .05)] * 5, up * sg, (.45, .45, .45), x=1.0)


# ---------- el portón ----------
LUZ, ALTO_LUZ, PUENTE = .235, .60, .73       # la mitad del ancho y el alto de la entrada; el piso del puente


@pieza
def pasaje(m):
    """Lo que sostiene la entrada: los troncos parados de los costados, el dintel tallado, el puente con su parapeto y lo oscuro de adentro."""
    for sg in (-1, 1):
        for i in range(cerca(5, 3)):                                 # los costados del pasaje
            y = -.27 + .50 * i / cerca(4, 2)
            m.tubo((sg * (LUZ + .048), y, -.02), (sg * (LUZ + .048), y, PUENTE - .06), cerca(.052, .075), .048, 8, tono=por(ROBLE, m.r.uniform(.62, .85)), caps=(False, False))
        for i in range(cerca(3, 2)):                                 # el frente, que tapa la punta del terraplén
            x = LUZ + .130 + .085 * i * cerca(1, 1.4)
            m.tubo((sg * x, -.275 + .012 * i, -.02), (sg * x, -.262, PUENTE + (.02 if i else -.06)), .046, .043, 8, tono=por(TRONCO, m.r.uniform(.72, .95)), caps=(False, True))
        m.viga((sg * (LUZ + .10), -.30, .02), (sg * (LUZ + .10), .20, .02), .11, .06, tono=por(ROBLE, .7))
    m.viga((-.50, -.285, PUENTE - .055), (.50, -.285, PUENTE - .050), .105, .115, tono=por(VIGA, .92), bisel=.12)
    m.viga((-.47, -.343, PUENTE - .055), (.47, -.343, PUENTE - .050), .012, .100, reg="talla", tono=por(VIGA, .92), bisel=0, caps=False)
    m.viga((-.46, .22, PUENTE - .055), (.46, .22, PUENTE - .055), .08, .08, tono=por(VIGA, .75))
    k = cerca(9, 5)
    for i in range(k):                                               # el piso del puente, de tablas
        x = -.45 + .90 * (i + .5) / k
        m.tabla((x, -.30, PUENTE + .010), (x + m.r.uniform(-.01, .01), .25 + m.r.uniform(-.02, .02), PUENTE + .010), .90 / k - .004, .022, ARRIBA, por(PISO, m.r.uniform(.84, 1.10)))
    m.cara([V((x, .16, z)) for x, z in ((-LUZ, 0), (LUZ, 0), (LUZ, ALTO_LUZ + .04), (-LUZ, ALTO_LUZ + .04))], [uvr("hueco", .1, .05)] * 4, -LADO)
    m.cara([V((x, y, .025)) for x, y in ((-LUZ, -.33), (LUZ, -.33), (LUZ, .16), (-LUZ, .16))], [uvr("tabla", *q) for q in ((.1, .02), (.1, .40), (.55, .40), (.55, .02))], ARRIBA, por(ROBLE, .72))
    for x in (-.46, -.155, .155, .46):                               # el parapeto
        m.viga((x, -.300, PUENTE - .02), (x, -.300, PUENTE + .235), .042, .042, tono=por(VIGA, m.r.uniform(.85, 1.0)))
    for i in range(cerca(3, 2)):
        z = PUENTE + (.060 + .068 * i if not malla.BAJO else .075 + .10 * i)
        m.tabla((-.49, -.326, z), (.49, -.326, z + m.r.uniform(-.006, .006)), cerca(.064, .098), .018, -LADO, por(ROBLE, m.r.uniform(.70, .95)), rota=.02, dorso=True)
    for sg in (-1, 1):                                               # y sus costados, con la escalerita a la pasarela
        m.tabla((sg * .47, -.30, PUENTE + .11), (sg * .47, .12, PUENTE + .11), .12, .018, V((sg, 0, 0)), por(ROBLE, m.r.uniform(.75, .95)), dorso=True)
        m.bloque((sg * .52, .14, ADARVE + .07), (.12, .17, .14), "tabla", 0, tono=por(ROBLE, .85), sin=("z-",))
    for x in (-.40, -.12, .20, .41):
        m.mancha((x, -.35, PUENTE - .10), "chorro", .07, .35, .8)


@pieza
def hojas(m):
    """Las dos hojas: tablones, la faja del reino y herrajes que se abren en rulos, como los de las puertas de las iglesias de madera."""
    for sg, abre in ((-1, .0), (1, .42)):
        w, o = LUZ - .008, V((sg * (LUZ - .004), -.215, .03))
        d = V((-sg * math.cos(abre), math.sin(abre), 0))
        n = d.cross(ARRIBA)
        n = n if n.y < 0 else -n
        k, H = cerca(3, 2), ALTO_LUZ - .03
        for i in range(k):
            p = o + d * (w * (i + .5) / k)
            m.tabla(p, p + ARRIBA * H, w / k - .003, .028, n, por(ROBLE, m.r.uniform(.88, 1.08)))
        m.tabla(o + d * .004 + n * .018 + ARRIBA * .295, o + d * (w - .004) + n * .018 + ARRIBA * .295, .135, .014, n, (1.15, 1.1, 1.1), x=1.0)
        for z in (.13, .47):
            a = o + n * .022 + ARRIBA * z
            m.viga(a, a + d * w * .86, .010, .026, arriba=ARRIBA, reg="hierro", bisel=0, tono=1.25, caps=False)
            if not malla.BAJO:
                for s in (-1, 1):                                    # los rulos
                    q = [a + d * (w * (.42 + .16 * math.sin(t * 1.3))) + ARRIBA * (s * .020 * t) for t in (0, 1, 2, 3)]
                    for b, c in zip(q, q[1:]):
                        m.viga(b, c, .009, .012, arriba=n, reg="hierro", bisel=0, tono=1.25, caps=False)
                    for t in (.12, .74):
                        m.torno(a + d * w * t, [(.011, 0), (.007, .008), (.001, .010)], 5, "hierro", 1.9, giro=n.to_track_quat("Z", "Y").to_matrix())
        if sg < 0 and not malla.BAJO:
            m.torno(o + d * (w * .80) + n * .02 + ARRIBA * .385, [(.026, 0), (.031, .006), (.026, .012), (.020, .006)], 9, "hierro", 1.6, giro=n.to_track_quat("Z", "Y").to_matrix())


RODA = [(.0, -.03, .170, .100), (-.030, .30, .170, .098), (-.060, .64, .155, .092), (-.050, .98, .138, .084), (.025, 1.27, .124, .076), (.140, 1.400, .112, .070)]


def porton(m):
    with puesto(m, *polar(PORTON, R - .028).xy, 0, PORTON + 90):
        pasaje(m)
        hojas(m)
        for sg in (-1, 1):
            dragon(m, (sg * .535, -.300, 0), (sg * .87, -.46, 0), RODA, .212, collar=(.40, .54))
            for z in (.16, .60):                                     # las sogas que atan la roda al frente
                if not malla.BAJO:
                    for k in range(3):
                        m.viga((sg * .45, -.31, z + .022 * k), (sg * .60, -.390, z + .022 * k), .014, .018, reg="cuerda", bisel=0, tono=.9, caps=False)
        for x in (-.305, .0, .305):
            Q.rodela(m, (x, -.350, PUENTE + .135), (m.r.uniform(-.06, .06), -1, .10), .108)


# ---------- la torre ----------
ANCHO = lambda z: .345 - .070 * z / 1.62     # la mitad del lado, que se angosta
Z1, Z2, Z3, Z4 = .96, 1.56, 2.07, 2.74       # el techo de abajo, la galería, el alero y la cumbrera
CARAS = [V((1, 0, 0)), V((0, 1, 0)), V((-1, 0, 0)), V((0, -1, 0))]


def _cara(k):
    d = CARAS[k]
    n = d.cross(ARRIBA)
    return d, n, lambda a, z, c=0.0: d * (a * ANCHO(z)) + n * (ANCHO(z) + c) + ARRIBA * z


@pieza
def cuerpo_torre(m):
    """Tablas embreadas entre postes, con las vigas cruzadas a la vista."""
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.bloque((sx * ANCHO(0), sy * ANCHO(0), PATIO), (.19, .19, .12), "piedra", .018, m.r.uniform(-.1, .1), jit=.01, tono=por((1, .97, .92), m.r.uniform(.7, .9)), sin=("z-",))
            m.tubo((sx * ANCHO(0), sy * ANCHO(0), PATIO + .03), (sx * ANCHO(Z2), sy * ANCHO(Z2), Z2), .052, .044, 8, tono=por(VIGA, m.r.uniform(.86, 1.02)), segs=2, combado=.004, caps=(False, False))
    for k in range(4):
        d, n, P = _cara(k)
        t = cerca(8, 3)
        for i in range(t):
            a = -1 + 2 * (i + .5) / t
            tono = por(BREA, m.r.uniform(.78, 1.22))
            if malla.BAJO:
                w = 1 / t
                m.cara([P(a - w, PATIO), P(a + w, PATIO), P(a + w, Z2), P(a - w, Z2)], [uvr("tablon", *q) for q in ((.1, .01), (.1, .13), (1.5, .13), (1.5, .01))], n, tono)
            else:
                m.tabla(P(a, PATIO, -.004), P(a, Z2, -.004), 2 * ANCHO(.8) / t - .004, .018, n, tono, segs=1)
        for z in (.13, .78, 1.13, 1.51):
            m.viga(P(-1.04, z, .012), P(1.04, z, .012), .036, .060, tono=por(VIGA, m.r.uniform(.84, 1.0)), caps=False, oculta=-n)
        for z0, z1 in ((1.15, 1.49),) + (((.16, .75),) if k != 0 else ()):      # las aspas
            for sg in (-1, 1):
                m.viga(P(-.92 * sg, z0, .010 + .008 * sg), P(.92 * sg, z1, .010 + .008 * sg), .030, .046, arriba=ARRIBA, tono=por(VIGA, m.r.uniform(.80, .96)), caps=False, bisel=cerca(.18, 0), oculta=-n)
    d, n, P = _cara(0)                                               # la puerta, al sur, con jambas talladas
    m.cara([P(a, z, .010) for a, z in ((-.42, PATIO), (.42, PATIO), (.42, .60), (-.42, .60))], [uvr("hueco", .1, .05)] * 4, n)
    for a in (-.50, .50):
        m.viga(P(a, PATIO, .022), P(a, .66, .022), .034, .080, arriba=d, reg="talla", bisel=0, tono=por(VIGA, .95), oculta=-n)
    m.viga(P(-.66, .665, .026), P(.66, .665, .026), .044, .074, reg="talla", bisel=0, tono=por(VIGA, 1.0), oculta=-n)
    for i in range(cerca(3, 1)):                                     # y la hoja, abierta
        q = P(-.42, PATIO + .02, .02) + (n * .92 - d * .40) * (.075 * (i + .5) * cerca(1, 2.6))
        m.tabla(q, q + ARRIBA * .50, .072 * cerca(1, 2.6), .022, d, por(ROBLE, m.r.uniform(.8, 1.0)), dorso=True)


def dos_pasos(m):
    """La falda de tejuelas sin pintar, a media altura: parte la torre en dos, como en una iglesia de madera."""
    a, b, z0, z1 = ANCHO(Z1) + .155, ANCHO(Z1) + .012, Z1 - .075, Z1 + .115
    for k, d in enumerate(CARAS):
        n = d.cross(ARRIBA)
        m.sembrar(7100 + k)
        m.tejado(d * -a + n * a + ARRIBA * z0, d * a + n * a + ARRIBA * z0, d * -b + n * b + ARRIBA * z1, d * b + n * b + ARRIBA * z1, TEJUELA, None, None, u=1.3 + k, grueso=.018, faltan=.02, suelto=1.2)
        O.cumbrera_tablas(m, d * a + n * a + ARRIBA * (z0 + .014), d * b + n * b + ARRIBA * (z1 + .014), .024, 1.0)


@pieza
def galeria(m):
    """El piso volado sobre sus ménsulas, la baranda con escudos y los cuatro postes del techo."""
    b = .405
    for k in range(4):
        d, n, P = _cara(k)
        for a in (-.92, 0, .92):                                     # las ménsulas
            m.viga(P(a, Z2 - .17, .01), P(a, Z2 - .02, b - ANCHO(Z2) - .015), .036, .040, tono=por(VIGA, m.r.uniform(.80, .95)), caps=False, bisel=0)
        c = n * b + ARRIBA * Z2
        m.viga(c - d * (b + .03) + ARRIBA * .0, c + d * (b + .03) + ARRIBA * .0, .050, .056, tono=por(VIGA, m.r.uniform(.88, 1.0)))
        m.viga(c - d * b + ARRIBA * .215, c + d * b + ARRIBA * .215, .034, .036, tono=por(VIGA, m.r.uniform(.92, 1.05)))
        t = cerca(8, 3)
        for i in range(t):                                           # las tablas de la baranda, y entre ellas, rendijas
            p = c + d * (2 * b * ((i + .5) / t - .5)) + ARRIBA * .02
            m.tabla(p, p + ARRIBA * (.200 + m.r.uniform(-.012, .012)), 2 * b / t - .010, .016, n, por(ROBLE, m.r.uniform(.70, .96)), dorso=True)
        m.tubo(d * b + n * b + ARRIBA * (Z2 - .04), d * b + n * b + ARRIBA * (Z3 + .05), .032, .028, 8, tono=por(VIGA, m.r.uniform(.92, 1.04)), caps=(True, False))
        for sg in (-1, 1):                                           # los codos
            m.viga(d * (sg * b) + n * b + ARRIBA * (Z3 - .13), d * (sg * (b - .12)) + n * b + ARRIBA * (Z3 + .0), .024, .030, tono=por(VIGA, .9), caps=False, bisel=0)
        m.viga(d * -(b + .05) + n * b + ARRIBA * (Z3 + .015), d * (b + .05) + n * b + ARRIBA * (Z3 + .015), .046, .050, tono=por(VIGA, m.r.uniform(.84, .98)))
        for x in (-.20, .20):
            Q.rodela(m, c + d * x + n * .030 + ARRIBA * .115, n + ARRIBA * .16, .100)
    t = cerca(8, 4)
    for i in range(t):
        x = 2 * b * ((i + .5) / t - .5)
        m.tabla((x, -b, Z2 + .012), (x, b, Z2 + .012), 2 * b / t - .004, .020, ARRIBA, por(ROBLE, m.r.uniform(.8, 1.0)))
    m.cara([V((x * b, y * b, Z3 + .03)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("hueco", .1, .05)] * 4, -ARRIBA)


VX, VY = .585, .515                          # la mitad del techo, de largo y de ancho


def hunde(p):
    """El techo se comba hacia el alero, y la cumbrera se vence al medio."""
    q = V(p)
    s = min(1, abs(q.y) / VY)
    return -.055 * math.sin(math.pi * s) - .030 * (1 - (q.x / VX) ** 2) * (1 - s)


def techo_torre(m, suelta):
    """Las dos aguas de tejuela pintada, con los hastiales tallados y un dragón en cada punta. suelta = la malla del agua del frente, que es la que se rompe."""
    ze = Z3 - .065
    for q, sg in ((suelta, -1), (m, 1)):
        q.sembrar(7200 + sg)
        q.tejado((sg * VX, sg * VY, ze) if sg > 0 else (-VX, -VY, ze), (-VX, VY, ze) if sg > 0 else (VX, -VY, ze), (sg * VX * 1.04, 0, Z4), (-sg * VX * 1.04, 0, Z4), (1.50, 1.42, 1.36), hunde, lambda f, x: True, u=3.4 + sg, grueso=.020, faltan=.010, suelto=1.15)
    hastiales(m)
    k = cerca(5, 2)
    for i in range(k):                                               # la cumbrera, tallada
        x0, x1 = -VX * 1.05 + 2.1 * VX * i / k, -VX * 1.05 + 2.1 * VX * (i + 1) / k
        a, b = V((x0, 0, Z4 + .040 + hunde((x0, 0, 0)))), V((x1, 0, Z4 + .040 + hunde((x1, 0, 0))))
        m.viga(a, b + (b - a) * .02, .050, .095, reg="talla", bisel=0, tono=por(VIGA, .98), caps=False)
    for sg in (-1, 1):
        dragon(m, (sg * VX * .98, 0, Z4 + .02), (sg, 0, 0), [(-.05, .0, .110, .062), (.075, .035, .105, .060), (.150, .125, .092, .056), (.165, .215, .082, .052), (.215, .290, .076, .050)], .125, segs=8, franja="talla", tono=por(VIGA, 1.05))


@pieza
def hastiales(m):
    ze = Z3 - .065
    for sg in (-1, 1):
        x = sg * (VX - .10)
        q = [V((x, -VY * .80, Z3 + .03)), V((x, VY * .80, Z3 + .03)), V((x, 0, Z4 - .05))]
        t = cerca(7, 3)
        for i in range(t):                                           # las tablas del triángulo
            a, b = -1 + 2 * i / t, -1 + 2 * (i + 1) / t
            z = lambda e: Z3 + .03 + (Z4 - .08 - Z3) * (1 - abs(e))
            y = lambda e: e * VY * .80
            c = [V((x, y(a), Z3 + .02)), V((x, y(b), Z3 + .02)), V((x, y(b), z(b)))] + ([V((x, 0, z(0)))] if a < 0 < b else []) + [V((x, y(a), z(a)))]
            m.cara(c, [uvr("tablon", .1 + e.z - Z3, .01 + (e.y - y(a)) * .8) for e in c], (sg, 0, 0), por(BREA, m.r.uniform(.9, 1.3)))
        for s in (-1, 1):                                            # las tablas talladas del borde, que siguen la comba
            n = cerca(4, 2)
            p = [V((sg * (VX + .012), s * VY * e, ze + (Z4 - ze) * (1 - e) + hunde((0, VY * e, 0)) * .95 + .012)) for e in [1.05 * (1 - i / n) for i in range(n + 1)]]
            for a, b in zip(p, p[1:]):
                m.viga(a, b + (b - a) * .03, .028, .100, arriba=ARRIBA, reg="talla", bisel=0, tono=por(VIGA, m.r.uniform(.96, 1.06)), caps=False)


def torre(m, suelta):
    for q in (m, suelta):
        q.sembrar(7000)
    with puesto(m, *TORRE, 0, GIRO_TORRE), puesto(suelta, *TORRE, 0, GIRO_TORRE):
        cuerpo_torre(m)
        dos_pasos(m)
        galeria(m)
        techo_torre(m, suelta)


# ---------- adentro ----------
@pieza
def casa_larga(m):
    """La casa de los guerreros: costados curvos como los de un barco, paredes de duelas y puntales inclinados por afuera, con techo de tejuela gris."""
    W, L, ze, zr = .46, 1.02, .40, .82
    with puesto(m, *CASA, 0, GIRO_CASA):
        an = lambda y: W / 2 - .070 * (2 * y / L) ** 2
        n = cerca(10, 4)
        for sg in (-1, 1):
            for i in range(n):
                y0, y1 = -L / 2 + L * i / n, -L / 2 + L * (i + 1) / n
                a, b = V((sg * an(y0), y0, 0)), V((sg * an(y1), y1, 0))
                m.cara([a + ARRIBA * PATIO, b + ARRIBA * PATIO, b + ARRIBA * (ze + .05), a + ARRIBA * (ze + .05)], [uvr("tablon", *q) for q in ((.1, .01), (.1, .13), (.5, .13), (.5, .01))], (sg, 0, 0), por(BREA, m.r.uniform(1.0, 1.35)))
                if i % 2 == 0 and not malla.BAJO:                    # los puntales de afuera
                    y = (y0 + y1) / 2
                    m.viga((sg * (an(y) + .085), y, PATIO - .01), (sg * (an(y) + .012), y, ze + .0), .030, .034, tono=por(VIGA, m.r.uniform(.75, .95)), caps=False)
        for e in (-1, 1):                                            # los hastiales
            w = an(L / 2) + .012
            t = cerca(6, 3)
            for i in range(t):
                a, b = -1 + 2 * i / t, -1 + 2 * (i + 1) / t
                z = lambda q: ze + .05 + (zr - ze - .08) * (1 - abs(q))
                c = [V((a * w, e * L / 2, PATIO)), V((b * w, e * L / 2, PATIO)), V((b * w, e * L / 2, z(b)))] + ([V((0, e * L / 2, z(0)))] if a < 0 < b else []) + [V((a * w, e * L / 2, z(a)))]
                m.cara(c, [uvr("tablon", .1 + p.z, .01 + (p.x - a * w) * .8) for p in c], (0, e, 0), por(BREA, m.r.uniform(1.0, 1.35)))
        m.cara([V((x, -L / 2 - .008, z)) for x, z in ((-.075, PATIO), (.075, PATIO), (.075, .38), (-.075, .38))], [uvr("hueco", .1, .05)] * 4, -LADO)
        for x in (-.09, .09):
            m.viga((x, -L / 2 - .015, PATIO), (x, -L / 2 - .015, .40), .032, .032, tono=por(VIGA, .9), caps=False)
        m.viga((-.13, -L / 2 - .018, .41), (.13, -L / 2 - .018, .41), .036, .044, tono=VIGA)
        vx, vy = W / 2 + .075, L / 2 + .075
        baja = lambda p: -.050 * (1 - abs(p.x) / vx) * (2 * p.y / L) ** 2 - .016 * math.sin(math.pi * min(1, abs(p.x) / vx))
        m.tejado((vx, -vy, ze - .06), (vx, vy, ze - .06), (0, -vy, zr), (0, vy, zr), por(TEJUELA, .92), baja, None, u=4.4, grueso=.018, faltan=.02, suelto=1.2)
        m.tejado((-vx, vy, ze - .06), (-vx, -vy, ze - .06), (0, vy, zr), (0, -vy, zr), por(TEJUELA, .92), baja, None, u=5.9, grueso=.018, faltan=.02, suelto=1.2)
        k = cerca(5, 2)
        for i in range(k):
            y0, y1 = -vy + 2 * vy * i / k, -vy + 2 * vy * (i + 1) / k
            z = lambda y: zr + .020 - .050 * (2 * y / L) ** 2
            m.viga((0, y0, z(y0)), (0, y1 + .01, z(y1)), .056, .034, tono=por(VIGA, m.r.uniform(.84, .98)), caps=False)
        for e in (-1, 1):
            for s in (-1, 1):
                a, b = V((s * vx, e * (vy + .008), ze - .055)), V((0, e * (vy + .008), zr - .045))
                m.viga(a, b, .022, .064, reg="talla", bisel=0, tono=por(VIGA, .95), caps=False)
        T = type("T", (), dict(cx=0, zc=staticmethod(lambda y: zr + .022 - .050 * (2 * y / L) ** 2)))
        Q.salida_de_humo(m, T, .14, .12, .15)
        return m.M @ V((0, .14, zr + .10))


@pieza
def carpa(m):
    """La carpa que llevaban los barcos: lona a rayas del reino sobre dos pares de tablas cruzadas, talladas en cabeza de animal."""
    W, L, ze, zr = .56, .66, .15, .80
    with puesto(m, *CARPA, 0, GIRO_CARPA):
        k = 7
        for sg in (-1, 1):
            for i in range(k):
                y0, y1 = -L / 2 + L * i / k, -L / 2 + L * (i + 1) / k
                reg = "manto" if i % 2 == 0 else "lona"
                nu, nv = cerca(2, 1), cerca(6, 3)
                u, v = m.r.uniform(.05, 1.0), m.r.uniform(.02, .4)

                def f(a, b, cara=1):
                    y, t = y0 + (y1 - y0) * a / nu, b / nv
                    w = .034 * math.sin(math.pi * t) * (1 - .3 * math.cos(2 * math.pi * y / L)) + .008 * math.sin(y * 34 + 4 * t)
                    p = V((sg * W / 2 * t, y, zr + (ze - zr) * t - .012 * (1 - (2 * y / L) ** 2) * (1 - t)))
                    p -= V((sg * (zr - ze), 0, W / 2)).normalized() * (w + (.006 if cara < 0 else 0))
                    return p, uvr(reg, u + .70 * t, v + .1 * a / nu), terna((1.16 if reg == "manto" else 1.02) * (1 if cara > 0 else .55) * (1 + .08 * math.sin(y * 40 + 5 * t)))
                m.grilla(f, nu, nv, hacia=(sg, 0, .5))
                m.grilla(lambda a, b: f(a * nu, b * nv, -1), 1, 1, hacia=(-sg, 0, -.5))
        for e in (-1, 1):
            Q.tijeras(m, e * L / 2, W + .06, ze - .10, zr, e, sobra=.13, ancho=.052, tono=por(VIGA, 1.05), s=.058)
        m.tubo((0, -L / 2 - .10, zr + .012), (0, L / 2 + .10, zr + .012), .020, .018, 6, tono=por(VIGA, .95))
        for sg in (-1, 1):
            m.tubo((sg * (W / 2 + .01), -L / 2 - .05, ze - .02), (sg * (W / 2 + .01), L / 2 + .05, ze - .02), .015, .014, 6, tono=por(VIGA, .85))
        ob.saco(m, (.02, -L / 2 + .14, PATIO), .06)


@pieza
def caldero(m):
    """El fuego de la guardia, al oeste de la torre, con el caldero en su trípode de hierro. Devuelve de dónde sale la llama."""
    c = V((-.63, .13, PATIO))
    for i in range(cerca(7, 5)):
        m.roca(c + polar(360 * i / cerca(7, 5), .125, .005), m.r.uniform(.030, .042), .8, m.r.uniform(.65, .95))
    for a in (20, 80, 140):
        m.tubo(c + polar(a, .10, .02), c + polar(a + 180, .07, .07), .018, .015, 5, tono=(.40, .32, .28))
    for a in (90, 210, 330):
        m.viga(c + polar(a, .17), c + polar(a, .012, .42), .014, .014, reg="hierro", bisel=0, tono=1.1, caps=False)
    m.torno(c + ARRIBA * .15, [(.001, 0), (.055, .012), (.082, .05), (.078, .085), (.090, .10), (.078, .10), (.060, .085), (.001, .080)], 10, "hierro", 1.0)
    m.mancha(c + ARRIBA * .02, "hollin", .20, 0, .8)
    return m.M @ (c + ARRIBA * .06)


@pieza
def mastil(m):
    """El palo de un barco, con sus obenques, para la bandera del cuervo. Devuelve de dónde sale la tela."""
    p, h = polar(58, .80, PATIO), 3.30
    m.bloque(p + ARRIBA * .04, (.24, .15, .10), "viga", .012, .3, tono=por(ROBLE, .85), sin=("z-",))
    m.tubo(p, V((p.x, p.y, h)), .034, .020, 8, tono=por(VIGA, 1.0), segs=3, combado=.006, caps=(False, False))
    m.torno((p.x, p.y, h - .01), [(.020, 0), (.036, .015), (.030, .045), (.001, .11)], 8, "hierro", 1.5)
    for z in (.9, 1.55, 2.5):
        if not malla.BAJO:
            m.torno((p.x, p.y, z), [(.030, 0), (.037, .008), (.037, .030), (.030, .038)], 8, "cuerda", .85)
    for a in (28, 66, 100):
        m.tubo((p.x, p.y, 2.46), polar(a, R - .06, ADARVE), .0075, .0075, 4, reg="cuerda", tono=.75, caps=(False, False))
    return m.M @ V((p.x, p.y, h - .30))


# ---------- las armas ----------
def _marco(eje, ancha):
    eje = V(eje).normalized()
    a = (V(ancha) - eje * eje.dot(V(ancha))).normalized()
    return eje, a, eje.cross(a)


@pieza
def asta(m, p, alto, r, inclina, vendas=()):
    p, i = V(p), V((*inclina, 1))
    top = p + i * alto
    m.tubo(p - i * .03, top, r * 1.12, r * .90, 8, segs=3, combado=.010, tono=por(VIGA, m.r.uniform(.92, 1.10)), caps=(False, False))
    O.vendas(m, p, top, r, vendas)
    return top, i.normalized()


@pieza
def hoja_danesa(m, c, eje, ancha, alto, sale, barba=1.0):
    """La hoja ancha y fina: el cuello angosto contra el palo, los dos cuernos que se abren y el filo en arco. barba = cuánto más baja el cuerno de abajo."""
    eje, a, n = _marco(eje, ancha)
    nu, nv = cerca(7, 3), cerca(4, 2)
    for sg in (1, -1):
        h = alto / 2 * (barba if sg < 0 else 1)

        def f(i, j, sn):
            t, s = i / nu, j / nv
            fil = sale * (1 - .17 * s * s * (1.4 if sg < 0 and barba > 1.2 else 1))
            y = s * (.060 + (h - .060) * t ** (2.1 if sg > 0 or barba < 1.2 else 1.5))
            e = .024 * (1 - t) ** .7 * (1 - .4 * s) + (.004 if t < 1 else 0)
            return c + a * (.01 + fil * t) + eje * (sg * y) + n * (sn * e), uvr("hojaza", .004 + .492 * t, .004 + .312 * s), terna(1.34)
        for sn in (-1, 1):
            m.grilla(lambda i, j: f(i, j, sn), nu, nv, hacia=n * sn)
        for i in range(nu):                                          # los cantos de arriba y de abajo
            q = [f(i, nv, 1), f(i, nv, -1), f(i + 1, nv, -1), f(i + 1, nv, 1)]
            m.cara([e[0] for e in q], [uvr("hojaza", .10, .10), uvr("hojaza", .10, .12), uvr("hojaza", .14, .12), uvr("hojaza", .14, .10)], eje * sg, terna(1.1))


@pieza
def hacha(m, p, alto, hoja, sale, r, inclina, frente, barba=1.0):
    top, eje = asta(m, p, alto, r, inclina, ((alto * .60, alto * .72),))
    G = eje.to_track_quat("Z", "Y").to_matrix()
    c = top - eje * .13
    m.torno(c - eje * .075, [(r * .95, 0), (r * 1.62, .012), (r * 1.62, .138), (r * .95, .150)], 10, "hierro", 1.35, giro=G)
    hoja_danesa(m, c, eje, frente, hoja, sale, barba)
    _, a, n = _marco(eje, frente)
    m.viga(c - a * r * 1.2, c - a * (r * 2.3), .070, .085, arriba=eje, reg="hierro", tono=1.4, bisel=cerca(.2, 0))      # el talón
    m.torno(top - eje * .01, [(r * .92, 0), (r * 1.15, .012), (r * .9, .05), (.001, .065)], 8, "hierro", 1.4, giro=G)
    if not malla.BAJO:
        for k in range(4):
            m.torno(c - eje * (.16 + .024 * k), [(r, 0), (r + .009, .006), (r + .009, .018), (r, .024)], 8, "cuerda", m.r.uniform(.8, 1.0), giro=G)


@pieza
def lanza(m, p, alto, largo, ancho, r, inclina, frente):
    """Lanza de hoja larga, con las dos aletas en el cubo."""
    top, eje = asta(m, p, alto, r, inclina, ((alto * .62, alto * .75),))
    G = eje.to_track_quat("Z", "Y").to_matrix()
    _, a, n = _marco(eje, frente)
    m.torno(top - eje * .12, [(r * .95, 0), (r * 1.32, .012), (r * 1.20, .10), (r * .62, .24)], 8, "hierro", 1.35, giro=G)
    for sg in (-1, 1):
        q = top - eje * .055
        m.viga(q + a * (sg * r * .8), q + a * (sg * r * 3.1) + eje * .035, .020, .050, arriba=eje, reg="acero", tono=.85, bisel=0, afinar=.65)
    O.hoja_lanza(m, top + eje * .05, eje, frente, largo, ancho, 1.30)


@pieza
def espada(m, p, alto, largo, r, inclina, frente):
    """La espada, con la punta para arriba y el puño atado a su palo: pomo de cinco lóbulos, guarda, canaleta y filo."""
    top, eje = asta(m, p, alto - .24, r, inclina)
    G = eje.to_track_quat("Z", "Y").to_matrix()
    _, a, n = _marco(eje, frente)
    plata = (1.0, .98, .92)
    g = lambda z, w, h, e, reg="acero", t=1.0: m.viga(top + eje * z - a * w, top + eje * z + a * w, e, h, arriba=eje, reg=reg, tono=por(plata, t), bisel=cerca(.25, 0))
    g(.0, .115, .036, .075)                                          # la barra del pomo, y los lóbulos, para abajo
    for x, q in ((-.080, .030), (-.043, .040), (0, .050), (.043, .040), (.080, .030)):
        m.torno(top + a * x - eje * (q * .9 + .012), [(.001, 0), (q * .75, q * .3), (q * .8, q * .9), (q * .7, q * 1.2)], cerca(7, 5), "acero", por(plata, .95), giro=G)
    m.tubo(top, top + eje * .225, .030, .030, 8, reg="cuerda", tono=(.62, .48, .38), caps=(False, False))
    if not malla.BAJO:
        for k in range(5):
            m.torno(top + eje * (.028 + .038 * k), [(.030, 0), (.036, .006), (.030, .012)], 8, "oro", .8, giro=G)
    g(.240, .165, .044, .080)                                        # la guarda
    c, w = top + eje * .26, .084
    vm = alto_reg("acero")
    corte = [(0, 1.0), (.5, .90), (.88, .72), (1, 0)] if not malla.BAJO else [(0, 1.0), (.88, .74), (1, 0)]
    for (f0, w0), (f1, w1) in zip(corte, corte[1:]):
        for sn in (-1, 1):
            for sa in (-1, 1):                                       # la canaleta, el lomo y el filo de cada lado
                for (x0, e0), (x1, e1), t in (((0, .006), (.30, .010), .75), ((.30, .010), (.55, .013), 1.20), ((.55, .013), (1, .0), 1.50)):
                    z0, z1 = largo * f0, largo * f1
                    q = [c + a * (sa * x0 * w * w0) + eje * z0 + n * (sn * e0), c + a * (sa * x1 * w * w0) + eje * z0 + n * (sn * e1), c + a * (sa * x1 * w * w1) + eje * z1 + n * (sn * e1 * (w1 > 0)), c + a * (sa * x0 * w * w1) + eje * z1 + n * (sn * e0 * (w1 > 0))]
                    uv = [uvr("acero", .03 + 1.0 * f, vm * (.5 + sa * .45 * x)) for f, x in ((f0, x0), (f0, x1), (f1, x1), (f1, x0))]
                    m.cara(q if w1 else q[:3], uv if w1 else uv[:3], n * sn + a * (sa * .3), terna(t))


# (qué, en qué ángulo y a cuánto del medio va el pie, cuánto se inclina al este y al norte, medidas)
ARMAS = [(hacha, 139, 1.500, (-.004, .000), dict(alto=2.66, hoja=1.0, sale=.62, r=.044)),
         (lanza, 148, 1.470, (.085, .015), dict(alto=2.28, largo=.70, ancho=.215, r=.037)),
         (espada, 159, 1.500, (-.022, .000), dict(alto=1.28, largo=1.18, r=.036)),
         (lanza, 169, 1.470, (.060, -.010), dict(alto=1.86, largo=.62, ancho=.195, r=.036)),
         (hacha, 181, 1.475, (.010, -.005), dict(alto=1.66, hoja=.62, sale=.375, r=.038, barba=1.55)),
         (lanza, 191, 1.490, (.020, -.020), dict(alto=1.40, largo=.54, ancho=.175, r=.034))]


@pieza
def armas(m):
    """El manojo gigante del noroeste, más alto que la torre, atado a la empalizada con dos varas."""
    pies = []
    for f, a, r, inc, q in ARMAS:
        g = m.r.uniform(-.10, .10)
        p = polar(a, r)
        f(m, p, inclina=inc, frente=(-math.cos(g), -math.sin(g) - .12, 0), **q)
        pies.append((p, V((*inc, 1)), q["r"]))
        O.piedras_al_pie(m, [p + V((-.05, .02, 0)), p + V((.02, -.06, 0))], m.r, (.028, .046))
    for z in (.62, 1.02):
        for (p, e, r), (q, f, _) in zip(pies, pies[1:]):
            u, v = p + e * z + V((r + .012, 0, 0)), q + f * z + V((r + .012, 0, 0))
            s = (v - u) * .12
            m.tubo(u - s + ARRIBA * m.r.uniform(-.015, .015), v + s + ARRIBA * m.r.uniform(-.015, .015), .023, .020, 6, tono=por(VIGA, m.r.uniform(.78, .95)))
        for p, e, r in pies:
            G = e.normalized().to_track_quat("Z", "Y").to_matrix()
            for k in range(cerca(2, 1)):
                h = .032 * cerca(1, 2)
                m.torno(p + e * (z - .036 + h * k), [(r * 1.1, 0), (r * 1.1 + .014, h * .3), (r * 1.1 + .014, h * .75), (r * 1.1, h)], 8, "cuerda", m.r.uniform(.85, 1.05), giro=G)
    for a in (147, 171, 189):                                        # los palos que la agarran de la empalizada
        m.tubo(polar(a, R + .02, .62), polar(a, 1.50, .62), .022, .020, 6, tono=por(VIGA, .85))


@pieza
def paños(m):
    """La faja del reino que en el dibujo corre al pie de las armas: paños colgados de la empalizada, contra los troncos claros."""
    for a in (140, 154, 168, 182, 194):
        n = polar(a, 1)
        O.colgadura(m, polar(a, R + .075, alto_palo(a) - .10), n.cross(ARRIBA) * -1, .255, m.r.uniform(.36, .42), n=n, rota=.12, vara=False, dorso=False, tono=1.1)


def rodelas(m, suelta):
    """Los escudos de la guardia, colgados por afuera."""
    for i, a in enumerate((-146, -131, -22, -5, 12, 29, 46, 100, 122)):
        q = suelta if ROTO[0] < a < ROTO[1] else m
        q.sembrar(7300 + i)
        n = polar(a, 1)
        Q.rodela(q, polar(a, R + .100, alto_palo(a) - .10), n + ARRIBA * .22, .112)


# ---------- el escudo ----------
@pieza
def escudo(m):
    """El escudo gigante, redondo, parado contra la empalizada a la derecha del portón. La cara la pinta pintores.broquel."""
    r = .505
    c, n = V((1.130, -1.090, r + .005)), V((.24, -.88, .38)).normalized()
    a = ARRIBA.cross(n).normalized()
    b = n.cross(a)
    k = cerca(32, 14)
    rt = REG["broquel"][2] / PX / 2
    an = [2 * math.pi * i / k for i in range(k + 1)]
    dirr = [a * math.cos(q) + b * math.sin(q) for q in an]
    comba = lambda q: .050 * (1 - q * q)
    uv = lambda q, i: uvr("broquel", rt + .985 * rt * q * math.cos(an[i]), rt - .985 * rt * q * math.sin(an[i]))
    aros = [.17, .50, .78, .94] if not malla.BAJO else [.17, .94]
    m.grilla(lambda i, j: (c + dirr[i] * (r * aros[j]) + n * comba(aros[j]), uv(aros[j], i), terna(1.08)), k, len(aros) - 1, hacia=n)
    m.cara([c + d * r * .95 - n * .012 for d in dirr[:-1]][::cerca(2, 1)], [uvr("tablon", .4 + .30 * math.cos(q), .28 + .24 * math.sin(q)) for q in an[:-1]][::cerca(2, 1)], -n, (.80, .68, .56))
    perf = [(.915, .014), (.930, .034), (.985, .034), (1.0, .010), (1.0, -.020)] if not malla.BAJO else [(.915, .014), (.95, .034), (1.0, -.020)]
    m.grilla(lambda i, j: (c + dirr[i] * (r * perf[j][0]) + n * perf[j][1], uvr("cuero", .3 + 3.0 * i / k, .10 + .10 * j / 4), por((1.20, 1.0, .78), 1 + .10 * math.sin(i * 2.3))), k, len(perf) - 1, hacia=lambda p: V(p) - c + n * .3)
    G = Matrix((a, b, n)).transposed()
    m.torno(c + n * comba(.2), [(r * .235, -.004), (r * .235, .012), (r * .165, .018), (r * .155, .055), (r * .10, .092), (r * .025, .105), (.001, .125)], 16, "hierro", 1.75, giro=G)
    if not malla.BAJO:
        for i in range(8):
            q = 2 * math.pi * i / 8
            m.torno(c + (a * math.cos(q) + b * math.sin(q)) * r * .20 + n * (comba(.2) + .010), [(.014, 0), (.010, .010), (.001, .013)], 6, "hierro", 2.0, giro=G)
        for i in range(36):                                          # las puntadas del borde
            q = 2 * math.pi * (i + .5) / 36
            e = a * math.cos(q) + b * math.sin(q)
            m.viga(c + e * (r * .900) + n * .018, c + e * (r * .945) + n * .040, .012, .008, arriba=n, reg="cuerda", bisel=0, tono=.45, caps=False)
        for q, l in ((.5, .11), (3.6, .09)):                         # dos flechas que quedaron clavadas
            p, d = c + (a * math.cos(q) + b * math.sin(q)) * r * .62 + n * .03, (n + a * .25 + ARRIBA * .25).normalized()
            flecha(m, p, d)
    m.viga(c + b * r * .55 - n * .02, c + b * r * .2 - n * .40 - ARRIBA * .30, .040, .040, tono=por(VIGA, .85))      # el puntal


@pieza
def flecha(m, p, d):
    p, d = V(p), V(d).normalized()
    m.tubo(p - d * .02, p + d * .19, .0062, .0058, 5, tono=(1.35, 1.15, .80), caps=(False, False))
    a = d.cross(ARRIBA).normalized()
    for e in (a, d.cross(a)):
        for sn in (-1, 1):
            m.cara([p + d * .120 - e * .018, p + d * .180 - e * .020, p + d * .180 + e * .020, p + d * .120 + e * .018], [uvr("lona", .1 + u, .1 + v) for u, v in ((0, 0), (.05, 0), (.05, .03), (0, .03))], d.cross(e) * sn, (.95, .92, .86))


# ---------- lo que se usa ----------
@pieza
def amoladora(m, x, y, giro):
    """La piedra de afilar, con su manija, en un caballete."""
    with puesto(m, x, y, 0, giro):
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.viga((sx * .060, sy * .095, 0), (sx * .048, sy * .070, .175), .024, .024, tono=por(ROBLE, m.r.uniform(.8, 1.0)), caps=False)
            m.viga((sx * .050, -.11, .175), (sx * .050, .11, .175), .026, .030, tono=ROBLE)
        X = Matrix(((0, 0, 1), (0, 1, 0), (-1, 0, 0)))
        m.torno((-.028, 0, .178), [(.02, 0), (.105, .004), (.110, .028), (.105, .052), (.02, .056)], 14, "piedra", (.95, .92, .88), giro=X)
        if not malla.BAJO:
            m.tubo((-.10, 0, .178), (.115, 0, .178), .009, n=5, reg="hierro", tono=1.2)
            m.viga((.115, 0, .178), (.115, .05, .150), .012, .014, reg="hierro", tono=1.2, bisel=0)
            m.tubo((.110, .05, .150), (.165, .05, .150), .009, n=5, tono=1.2)


@pieza
def afuera(m):
    """Lo de todos los días, al pie: las tablas del portón, la piedra de afilar, un barril, leña, remos y yuyos."""
    p = polar(PORTON, 1.545)
    for i in range(cerca(3, 2)):
        e, q = V((.97, .20, 0)) * m.r.uniform(.19, .23), polar(PORTON + 1, 1.430 + .058 * i)
        m.tabla(q - e + ARRIBA * .012, q + e + ARRIBA * .012, .058, .018, ARRIBA, por(ROBLE, m.r.uniform(.85, 1.1)), rota=.02)
    amoladora(m, .60, -1.46, -30)
    ob.barril(m, (.875, -1.50, 0), .060, .140)
    ob.lena(m, (1.405, -.02, 0), 84, .34, 4, .030)
    for k, (a, l) in enumerate(((52, 1.10), (56, 1.16), (61, 1.05))):      # los remos, apoyados en la empalizada
        u, v = polar(a, 1.50, .02), polar(a + 1, R + .08, .02) + ARRIBA * l
        m.tubo(u, u.lerp(v, .74), .014, .013, 6, tono=por(VIGA, m.r.uniform(1.0, 1.15)), caps=(False, False))
        m.viga(u.lerp(v, .72), v, .062, .016, arriba=polar(a, 1), tono=por(VIGA, m.r.uniform(1.0, 1.2)), bisel=cerca(.2, 0))
    for i, a in enumerate((-172, -165, -26, 16, 34, 74, 90, 108)):      # estacas en punta, para el que venga corriendo
        b = polar(a, 1)
        m.tubo(polar(a, 1.37, .10), polar(a + m.r.uniform(-3, 3), 1.555, .27), .024, .021, 6, tono=por(TRONCO, m.r.uniform(.75, .95)), caps=(False, False), punta=.055, tono_punta=1.3)
    for i in range(cerca(11, 7)):
        r = random.Random(500 + i)
        a = -70 + 33 * i + r.uniform(-8, 8)
        if lejos_de(a, PORTON) < 24:
            continue
        for _ in range(3):
            ob.yuyo(m, polar(a + r.uniform(-4, 4), 1.50 + r.uniform(-.03, .05)), r.uniform(.06, .12), 5)


@pieza
def antorcha(m, p, n):
    """Canasto de hierro; la llama y la luz las pone Godot. Devuelve la punta."""
    p, n = V(p), V(n).normalized()
    m.viga(p, p + n * .085 + ARRIBA * .01, .014, .014, reg="hierro", bisel=0)
    a = p + n * .085 - ARRIBA * .05
    m.tubo(a, a + ARRIBA * .13, .012, .014, 6, tono=.8)
    m.torno(a + ARRIBA * .115, [(.014, 0), (.028, .02), (.034, .048), (.026, .048), (.012, .02)], 8, "hierro", 1.0)
    return m.M @ (a + ARRIBA * .165)


# ---------- el daño: aparece dañado (dano1_) y muy dañado (dano2_) ----------
def golpes(m):
    """Dañado: el tramo de empalizada de la izquierda del portón, quebrado y volcado, y el agua del frente de la torre, abierta hasta los cabios."""
    for i in range(PALOS):
        a, r, z, vuelca, tono = palo(i)
        if lejos_de(a, PORTON) < ABRE - .5 or not ROTO[0] < a - 360 * (a > 180) < ROTO[1]:
            continue
        q = random.Random(2000 + i)
        borde = min(a - 360 * (a > 180) - ROTO[0], ROTO[1] - a + 360 * (a > 180))
        tocon = CRESTA + (.10 + .10 * q.random() if borde > 5 else .30 * q.random() + .08)
        m.sembrar(2100 + i)
        m.tubo(polar(a, R, CRESTA - .10), polar(a, R + .01, tocon), r * 1.05, r, 8, reg="tablon", tono=por(tono, .80), caps=(False, False), punta=q.uniform(.03, .09), tono_punta=1.45)
        if q.random() < .55:                                         # y lo que se cayó, terraplén abajo
            u = polar(a + q.uniform(-5, 5), 1.32, .27)
            v = polar(a + q.uniform(-16, 16), q.uniform(1.48, 1.54), q.uniform(.03, .10))
            m.tubo(u, v, r, r * .9, 7, reg="tablon", tono=por(tono, q.uniform(.6, .95)), caps=(True, False), punta=.06, tono_punta=1.3)
    m.sembrar(2300)
    for a in (-146, -130):
        Q.rodela(m, polar(a, 1.52, .055), polar(a, .5) + ARRIBA, .112)
    with puesto(m, *TORRE, 0, GIRO_TORRE):
        techo_roto(m)


def techo_roto(m):
    """El agua del frente, con lo que quedó: un pedazo a cada lado, los cabios pelados y el hueco."""
    ze = Z3 - .065
    p = lambda x, t, e=0.0: (lambda q: q + ARRIBA * hunde(q) + V((0, -.76, .65)) * e)(V((x, -VY * t, Z4 + (ze - Z4) * t)))
    m.cara([p(x, t, -.075) for x, t in ((-VX * .92, .04), (VX * .92, .04), (VX * .92, .96), (-VX * .92, .96))], [uvr("hueco", .1, .05)] * 4, (0, -1, 1))
    k = cerca(7, 5)
    for i in range(k):
        x, q = -VX * .90 + 1.8 * VX * i / (k - 1), random.Random(2400 + i)
        corta = 1.0 if i not in (2, 3) else q.uniform(.45, .62)
        m.viga(p(x, .02, -.026), p(x, .5 * corta, -.020), .034, .040, tono=por(VIGA, q.uniform(.45, .75)), caps=False, bisel=0)
        m.viga(p(x, .5 * corta, -.020), p(x, corta, -.026), .034, .040, tono=por(VIGA, q.uniform(.45, .75)), bisel=0)
    for j, (x0, x1, y0, y1, t0, t1) in enumerate(((-VX, -.24, -VX, -.33, .0, 1.0), (.27, VX, .15, VX, .0, 1.0), (-.33, .16, -.27, .05, .0, .26))):      # (abajo: de dónde a dónde; arriba; de qué altura a cuál)
        m.sembrar(2500 + j)
        z = lambda t: Z4 + (ze - Z4) * t
        m.tejado((x0, -VY * t1, z(t1)), (x1, -VY * t1, z(t1)), (y0, -VY * t0, z(t0)), (y1, -VY * t0, z(t0)), (1.30, 1.22, 1.16), hunde, lambda f, x: True, u=2.2 + j, grueso=.022, faltan=.13, suelto=1.9, abajo=False)
    m.sembrar(2600)
    for _ in range(cerca(12, 6)):                                    # tejuelas en la galería, la falda y el patio
        x, y, z = m.r.choice(((m.r.uniform(-.4, .4), -.50, Z1 + .02), (m.r.uniform(-.5, .5), -.60, PATIO + .01), (m.r.uniform(-.35, .35), -.30, Z2 + .03)))
        e = V((m.r.uniform(-1, 1), m.r.uniform(-1, 1), m.r.uniform(-.2, .3))).normalized() * .05
        m.viga(V((x, y, z)) - e, V((x, y, z)) + e, .055, .014, reg="tablon", bisel=0, tono=(1.1, 1.05, 1.0), x=1.0 if m.r.random() < .7 else None, caps=False)


@pieza
def agujero(m, c, a, b, w, h, puntas=9, cabios=3):
    """Un hueco quemado sobre un techo o una tela: a y b, a lo ancho y para arriba."""
    c, a, b = V(c), V(a).normalized(), V(b).normalized()
    n = a.cross(b)
    k = [(math.cos(2 * math.pi * i / puntas) * w / 2 * m.r.uniform(.70, 1.2), math.sin(2 * math.pi * i / puntas) * h / 2 * m.r.uniform(.70, 1.2)) for i in range(puntas)]
    for i in range(puntas):
        p, q = [c + a * x + b * y for x, y in (k[i], k[(i + 1) % puntas])]
        P, S_ = [c + a * x * 1.28 + b * y * 1.28 - n * .004 for x, y in (k[i], k[(i + 1) % puntas])]
        m.cara([c, p, q], [uvr("hueco", .1, .05)] * 3, n, (.5, .5, .5))
        m.cara([p, q, S_, P], [uvr("viga", *e) for e in ((.1, .02), (.2, .02), (.2, .08), (.1, .08))], n, [(.10, .09, .08)] * 2 + [(.34, .29, .25)] * 2)
    for i in range(cabios):
        x = w * ((i + .5) / cabios - .5) * .8
        m.viga(c + a * x - b * h * .5 + n * .010, c + a * (x + m.r.uniform(-.02, .02)) + b * h * .48 + n * .014, .026, .028, arriba=n, bisel=0, tono=por(CARBON, m.r.uniform(.8, 1.7)))


def incendio(m):
    """Muy dañado: la carpa y la casa larga quemadas, vigas negras que asoman de la torre, el puente partido y brasas por todos lados."""
    with puesto(m, *CARPA, 0, GIRO_CARPA):
        ab = V((-.28, 0, .65)).normalized()
        agujero(m, (-.165, -.06, .455), (0, -1, 0), V((.28, 0, .65)), .36, .36, 11, 0)
        agujero(m, (.165, .10, .455), (0, 1, 0), ab, .28, .30, 9, 0)
    with puesto(m, *CASA, 0, GIRO_CASA):
        s = V((.305, 0, .48)).normalized()
        agujero(m, (-.165, -.18, .600), (0, -1, 0), s, .40, .30, 10, 4)
        agujero(m, (.165, .16, .600), (0, 1, 0), V((-s.x, 0, s.z)), .34, .28, 9, 3)
    with puesto(m, *TORRE, 0, GIRO_TORRE):
        for a, b in (((-.30, -.42, Z2 + .05), (.02, -.50, Z3 + .28)), ((.10, -.20, Z3 + .20), (.34, -.62, Z3 + .42)), ((-.12, -.10, Z3 + .30), (-.34, -.40, Z4 + .10)), ((.40, .30, Z2 + .05), (.62, .20, Z3 + .10))):
            m.viga(a, b, .046, .046, tono=por(CARBON, 1.4), bisel=0)
        d, n, P = _cara(0)
        for x, z, w in ((-.3, 1.36, .22), (.35, .98, .20)):
            m.cara([P(x + w * 1.5 * math.cos(t), z + w * .8 * math.sin(t), .034) for t in (.2, 1.1, 2.2, 3.3, 4.3, 5.4)], [uvr("hueco", .1, .05)] * 6, n, (.5, .5, .5))
    with puesto(m, *polar(PORTON, R - .028).xy, 0, PORTON + 90):
        for a, b in (((-.10, -.37, .02), (.12, -.36, PUENTE + .16)), ((.10, -.37, .02), (.36, -.36, .44)), ((-.30, -.40, PUENTE + .22), (-.02, -.10, PUENTE + .06))):
            m.viga(a, b, .056, .056, tono=por(CARBON, 1.5), bisel=0)
    m.sembrar(2700)
    for a, r in ((-118, 1.48), (-30, 1.48), (-125, .80), (-60, .72)):
        for _ in range(3):
            p = polar(a + m.r.uniform(-7, 7), r + m.r.uniform(-.05, .05), (0 if r > 1 else PATIO) + .02)
            e = V((m.r.uniform(-1, 1), m.r.uniform(-1, 1), m.r.uniform(0, .2))).normalized() * m.r.uniform(.05, .10)
            m.viga(p - e, p + e, .034, .030, tono=por(CARBON, m.r.uniform(.8, 1.8)), bisel=0)


_poner = mapa.poner


def _sin_lo_roto(grupos, *a, **k):
    """Lo del daño no entra en el mapa propio: ahí le haría sombra al edificio sano. Lleva la oclusión por vértice, como toda pieza chica."""
    _poner([([m for m in mallas if m.paneles], e) for mallas, e in grupos], *a, **k)
    for mallas, _ in grupos:
        for m in mallas:
            m.UV2 = getattr(m, "UV2", [(8 / 1024, 1 - 8 / 1024)] * len(m.P))


mapa.poner = _sin_lo_roto
LUGARES = {}          # lo que Godot agrega, para la escena: lo deja armar()


def armar():
    m, palos, techo, golpe, fuego = Malla(4501), Malla(4502), Malla(4503), Malla(4504), Malla(4505)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    terraplen(m); van("terraplén")
    empalizada(m, palos); van("empalizada")
    adarve(m); van("adarve")
    patio(m); van("patio")
    porton(m); van("portón")
    torre(m, techo); van("torre")
    LUGARES["Hogar"] = casa_larga(m); van("casa larga")
    carpa(m); van("carpa")
    LUGARES["Fogata"] = caldero(m); van("caldero")
    LUGARES["bandera"] = mastil(m); van("mástil")
    armas(m); van("armas")
    paños(m); van("paños")
    rodelas(m, palos); van("rodelas")
    escudo(m); van("escudo")
    with puesto(m, *polar(PORTON, R - .028).xy, 0, PORTON + 90):
        LUGARES["Antorcha"] = antorcha(m, (-.345, -.315, .46), (0, -1, 0))      # una sola: con la fogata son las dos luces que se pueden
    afuera(m); van("afuera")
    golpes(golpe)
    incendio(fuego)
    for n, (x, y), giro, p in (("fuego_1", TORRE, GIRO_TORRE, (.0, -.28, Z3 + .28)), ("fuego_2", CARPA, GIRO_CARPA, (-.14, -.04, .52)), ("fuego_3", CASA, GIRO_CASA, (-.12, -.10, .68))):
        LUGARES[n] = O.en(x, y, giro) @ V(p)
    print("  " + ", ".join(cuenta), flush=True)
    for q in (m, palos, techo, golpe, fuego):
        O.cerrar(q, 5, .010, rayos=32)
    golpe.paneles = fuego.paneles = []
    return {"fuerte": m, "sano_palos": palos, "sano_techo": techo, "dano1_golpes": golpe, "dano2_incendio": fuego}


def bandera():
    S.bandera(.74, .46).objeto("bandera", "normando_viento").location = LUGARES["bandera"] + V((.022, 0, 0))


if __name__ == "__main__":
    import fuerte_obra
    # la bandera cae con su palo; las llamas se apagan apenas se mueve lo suyo
    fuerte_obra.PRENDIDOS = lambda: {"bandera": (LUGARES["bandera"], True), **{n: (LUGARES[n], False) for n in ("Antorcha", "Fogata", "Hogar")}}
    obras = taller.con_obra({"fuerte": fuerte_obra}, sys.modules[__name__], Q, S, O, ob)
    ARMAS[:] = [(globals()[f.__name__], *q) for f, *q in ARMAS]      # la lista tenía las de antes de que la obra las envolviera
    taller.sacar("vikinga_fuerte", armar, (1024, 1024), 5, extras=bandera, salida=etnia.carpeta(D), obras=obras)
    taller.anotar("edificios/edificio5_etnia4.tscn", {k: v for k, v in LUGARES.items() if k != "bandera" and not k.startswith("fuego_")})
