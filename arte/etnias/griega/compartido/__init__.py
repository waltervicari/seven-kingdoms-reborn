"""Lo que se repite en los edificios griegos: la fábrica, el mercado, la de guerra, la posada, la torre y el puerto. Va en carpeta para que construir.sh no lo
tome por un edificio. Se importa después de etnia.abrir(). GPL-3.0-or-later. Parte de 7k-moderno.
"""
import contextlib
import importlib.util
import math
import sys

import etnia
import fuerte as F
import malla
import obra as O
import partes as G
from atlas import PX, REG
from fuerte import cerca, puesto  # noqa: F401
from malla import ARRIBA, V, pieza, por, ruido, terna, uvr

TEJA = (.62, .50, .46)                        # la de la mina: parda rojiza
MARMOL, SILLAR, CALIZA, CLARA = F.MARMOL, F.SILLAR, F.CALIZA, F.CLARA


def neutro(nombre):
    """El módulo de todos (arte/edificios/NOMBRE.py), con otro nombre: acá también hay un NOMBRE.py. Va después de importar lo griego."""
    if f"{nombre}_comun" not in sys.modules:
        de = importlib.util.spec_from_file_location(f"{nombre}_comun", etnia.RAIZ / f"arte/edificios/{nombre}.py")
        N = importlib.util.module_from_spec(de)
        sys.modules[f"{nombre}_comun"] = N
        de.loader.exec_module(N)
    return sys.modules[f"{nombre}_comun"]


@contextlib.contextmanager
def del_reino(canal=.50):
    """Mientras dura, los techos de partes.py salen de teja pintada del color del reino, con las canales más oscuras para que se sigan viendo las tejas."""
    antes = G.aguada

    def pintada(m, a0, a1, c0, c1, tono=1.0, *a, **k):
        d, W = len(m.C), (V(a1) - V(a0)).length
        antes(m, a0, a1, c0, c1, 1.12, *a, **k)
        n = (max(1, round(W / .5)) + 1) * 2 if malla.BAJO else (max(2, round(W / .16)) + 1) * 4
        m.C[d:d + n] = [por(q, canal) for q in m.C[d:d + n]]
    G.aguada = pintada
    try:
        with F.tejas_del_reino():
            yield
    finally:
        G.aguada = antes


@pieza
def pared(m, a, b, z0, z1, tono=G.BLANCA, huecos=(), zocalo=.14, corte=None, reg="cal"):
    """Un tramo encalado de a a b, con lo de afuera a la derecha de la marcha. corte(x) = hasta dónde sube, en z del edificio."""
    a, b = V((*a[:2], 0)), V((*b[:2], 0))
    d, L = (b - a).normalized(), (b - a).length
    n = d.cross(ARRIBA)
    m.muro(a + ARRIBA * z0, d, L, z1 - z0, reg, [h[1:5] for h in huecos], paso=.2, tono=terna(tono), fondo=.055, corte=(lambda x: corte(x) - z0) if corte else None)
    for h in huecos:
        if h[0] != "h":
            (G.puerta if h[0] == "p" else G.ventana)(m, a + ARRIBA * z0, d, *h[1:5], **(h[5] if len(h) > 5 else {}))
    if zocalo:
        x = -.012
        for p, q in [*sorted((h[1] - .045, h[1] + h[3] + .045) for h in huecos if h[2] < zocalo and h[0] != "v"), (L + .012, 0)]:
            if p - x > .03:
                G.base(m, a + d * x + n * .014 + ARRIBA * z0, d, p - x, zocalo)
            x = q


@pieza
def poligonal(m, a, b, z0, z1, tono=CALIZA, an=.215, al=.158, fuera=None):
    """Un tramo de piedra poligonal, como la del fuerte."""
    L = math.dist(a[:2], b[:2])
    n, p = F.base(a, (b[0] - a[0], b[1] - a[1]))
    F.panio(m, p, L, z0, z1, tono, an, al, .024, fuera)


@pieza
def losa(m, c, w, d, h, tono=SILLAR, giro=0.0, **k):
    """Una losa labrada, de w x d, con el pie en c. La franja mide poco más de un casillero: las largas van de a dos."""
    n = max(1, math.ceil(w / .95))
    for i in range(n):
        x = w * ((i + .5) / n - .5)
        m.bloque(V(c) + V((math.cos(giro) * x, math.sin(giro) * x, h / 2)), (w / n - (.003 if n > 1 else 0), d, h), "losas", .008, giro, tono=por(tono, m.r.uniform(.95, 1.05)), **k)


@pieza
def greca(m, a, b, z, alto=.13, sale=.004, tono=(1.15, 1.12, 1.05)):
    """La guarda pintada, en una pared de a a b."""
    n, p = F.base(a, (b[0] - a[0], b[1] - a[1]))
    L, u = math.dist(a[:2], b[:2]), m.r.uniform(.1, 1.2)
    m.cara([p(0, z, sale), p(L, z, sale), p(L, z + alto, sale), p(0, z + alto, sale)], [uvr("guarda", *q) for q in ((u, .135), (u + L * .127 / alto, .135), (u + L * .127 / alto, .008), (u, .008))], n, tono)


@pieza
def faja(m, a, b, z0, z1, sale=.008, tono=1.08):
    """Un paño liso del color del reino, pintado en la pared."""
    n, p = F.base(a, (b[0] - a[0], b[1] - a[1]))
    L, u, k = math.dist(a[:2], b[:2]), m.r.uniform(.05, 1.4), max(1, round(math.dist(a[:2], b[:2]) / .25))
    m.grilla(lambda i, j: (p(L * i / k, z0 + (z1 - z0) * j, sale), uvr("manto", u + L * i / k, .05 + (z1 - z0) * (1 - j)), terna(tono * (1 + .10 * ruido((L * i / k, j, u), 3, 2)))), k, 1, hacia=n)


def hollin(m, desde, tope, baja, fuerza=.8):
    """Humo viejo en lo que se agregó desde ese vértice: negro arriba, y va aclarando hasta 'baja' más abajo, a lenguas."""
    for i in range(desde, len(m.P)):
        p = m.P[i]
        k = fuerza * max(0.0, 1 - (tope - p.z) / (baja * (1 + .5 * ruido((p.x * 6, p.y * 6, 0), 1.0, 3)))) ** 1.3
        if k > 0:
            m.C[i] = tuple(a * (1 - min(1, k) * (1 - b)) for a, b in zip(m.C[i], (.19, .19, .20)))


@pieza
def chimenea(m, c, alto, s0, s1, cortes=(.52, 1.0)):
    """Un pilar encalado de cantos de mármol, como una estela: el zócalo y la banda del reino, la greca y una cornisa con palmetas; arriba, la boca ahumada."""
    cx, cy = c
    tope, desde = alto - .235, len(m.P)
    medio = lambda z: s0 + (s1 - s0) * min(1, max(0, z / tope))
    e = lambda x, y, z, k=0.0: V((cx + x * (medio(z) + k), cy + y * (medio(z) + k), z))
    lados = [((-1, -1), (1, -1), (0, -1)), ((1, -1), (1, 1), (1, 0)), ((1, 1), (-1, 1), (0, 1)), ((-1, 1), (-1, -1), (-1, 0))]
    zs = [-.02, *[tope * q for q in cortes if q < 1], tope]
    for a, b, n in lados:
        for z0, z1 in zip(zs, zs[1:]):
            k, u = cerca(5, 2), m.r.uniform(0, 4)
            m.grilla(lambda i, j: (e(*a, z0 + (z1 - z0) * j / k).lerp(e(*b, z0 + (z1 - z0) * j / k), i), uvr("cal", u + i * 2 * medio(z0), .02 + min(.67, z1 - z0) * (1 - j / k)), por(G.BLANCA, .80 + .20 * min(1, (z0 + (z1 - z0) * j / k) / .5))), 1, k, hacia=(*n, 0))
    for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):             # los cantos labrados
        azar = m.r.getstate()                                     # por tramos, con la junta detrás de los anillos: así se levanta y se cae por partes, y no queda un palo parado
        for z0, z1 in zip(zs, zs[1:]):
            m.r.setstate(azar)
            m.viga(e(x, y, z0, -.012), e(x, y, z1, -.012), .046, .046, arriba=(0, 1, 0), reg="marmol", tono=por(MARMOL, .98), bisel=.15, caps=False)
    anillo = lambda z, h, sale, t=1.0: losa(m, (cx, cy, z), 2 * (medio(z) + sale), 2 * (medio(z) + sale), h, por(SILLAR, t))
    anillo(-.02, .085, .045, .92)
    for z in zs[1:-1]:
        anillo(z - .02, .034, .020)
    za, zb = tope - .255, tope - .02
    for a, b, n in lados:
        p, q = e(*a, .15, .012), e(*b, .15, .012)
        faja(m, p, q, .065, .255)
        p, q = e(*a, zb, .012), e(*b, zb, .012)
        faja(m, p, q, zb - .125, zb)
        greca(m, p, q, za, .105, .002)
    anillo(.25, .024, .026)
    anillo(za - .022, .024, .026)
    anillo(zb - .134, .018, .022)
    hollin(m, desde, m.M.translation.z + alto - .05, .75, .55)
    desde = len(m.P)
    anillo(zb, .050, .040, 1.05)
    anillo(zb + .050, .060, .085, 1.10)
    z, s, g = zb + .110, s1 + .030, .075                          # la boca: cuatro piedras paradas que dejan el hueco abierto
    for o, d, L in O.lados(2 * s, 2 * s, cx, cy):
        m.bloque(o + d * ((L - g) / 2) - d.cross(ARRIBA) * (g / 2) + ARRIBA * (z + (alto - z) / 2), (L - g - .004, g, alto - z), "losas", .010, math.atan2(d.y, d.x), tono=por(SILLAR, m.r.uniform(.80, .95)), sin=("z-",))
    b = s - g
    m.cara([V((cx + x * b, cy + y * b, z + .02)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("hueco", .1, .05)] * 4, ARRIBA, (.4, .4, .4))
    hollin(m, desde, m.M.translation.z + alto + .02, .26, .92)
    for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)) if not malla.BAJO else ((-1, -1), (1, -1)):
        r = s1 + .062
        F.palmeta(m, (cx + x * r, cy + y * r, zb + .105), .095, (x * .6, y, 0))
    m.mancha((cx, cy, alto), "hollin", .16, 0, .9)


@pieza
def tejado_frente(m, x0, x1, y0, y1, z0, z1, tono=TEJA, sem=1.0):
    """Un agua sola que cae hacia el frente, con su cobija arriba."""
    G.aguada(m, (x0, y0, z0), (x1, y0, z0), (x0, y1, z1), (x1, y1, z1), tono, sem=sem, costados=True)
    G.cobijera(m, [(x0, y1 - .008, z1 + .034), (x1, y1 - .008, z1 + .034)], .036, tono)


@pieza
def tinaja_de_agua(m, c, h=.17):
    c = V(c)
    G.tinaja(m, c, h)
    r = h * .40
    m.cara([c + V((math.cos(i * math.pi / 4) * r * .55, math.sin(i * math.pi / 4) * r * .55, h * .93)) for i in range(8)], [uvr("hueco", .1, .05)] * 8, ARRIBA, (1.2, 1.9, 2.4))


@pieza
def banda_redonda(m, r0, z0, r1, z1, reg, v0=None, v1=None, tono=1.0, n=18, k=1, veces=None, c=(0, 0)):
    """Una vuelta de algo redondo, de (r0, z0) abajo a (r1, z1) arriba, con el pedazo de franja de v0, arriba, a v1, abajo. veces = cuántos casilleros de franja entran en la vuelta."""
    n, al, an = cerca(n, max(8, n // 2)), REG[reg][3] / PX, REG[reg][2] / PX
    H = math.hypot(r1 - r0, z1 - z0)
    v0 = .01 if v0 is None else v0
    v1 = min(al - .01, v0 + H) if v1 is None else v1
    largo = veces or 2 * math.pi * max(r0, r1)
    if an < 4:
        largo = min(largo, an - .02)
    u, t = m.r.uniform(.01, max(.011, an - largo - .01)), terna(tono)

    def f(i, j):
        a, q = 2 * math.pi * i / n, j / k
        r = r0 + (r1 - r0) * q
        return V((c[0] + math.cos(a) * r, c[1] + math.sin(a) * r, z0 + (z1 - z0) * q)), uvr(reg, u + largo * i / n, v1 + (v0 - v1) * q), por(t, 1 + .08 * ruido((math.cos(a) * 2, math.sin(a) * 2, z0 + q), 1, 4))
    m.grilla(f, n, k, hacia=lambda p: V((p[0] - c[0], p[1] - c[1], (r0 - r1) / max(.01, z1 - z0) * .2)))


@pieza
def techo_redondo(m, r0, z0, r1, z1, nc=12, tono=TEJA, reino=False, c=(0, 0), palmetas=0):
    """Un techo de teja en rueda, como el de un tholos: r0, z0 = el alero; r1, z1 = la punta o contra el muro. nc = cuántas hileras de cobijas."""
    n, k, S = nc * cerca(2, 1), cerca(3, 1), math.hypot(r0 - r1, z1 - z0)
    u, v = G.PASO * m.r.randrange(20), m.r.uniform(0, .2)
    reg = (lambda a, b: uvr("manto", .02 + a * .5, .02 + min(b, .64))) if reino else (lambda a, b: uvr("teja", a, b))
    p = lambda a, q, e=0.0: V((c[0] + math.cos(a) * (r1 + (r0 - r1) * q + e * .3), c[1] + math.sin(a) * (r1 + (r0 - r1) * q + e * .3), z1 + (z0 - z1) * q + e))
    t = por((1.12,) * 3, .55) if reino else terna(tono)
    m.grilla(lambda i, j: (p(2 * math.pi * i / n, j / k), reg(u + G.PASO * nc * i / n, v + S * j / k), t), n, k, hacia=lambda q: V((q[0] - c[0], q[1] - c[1], .3)))
    m.grilla(lambda i, j: (p(2 * math.pi * i / n, 1) - ARRIBA * (.028 * j) + (p(2 * math.pi * i / n, 1 - .05 * j) - p(2 * math.pi * i / n, 1)), uvr("arcilla", .02 + .36 * (i % 2), .02 + .04 * j), por(terna(tono), 1.0 - .4 * j)), n, 1, hacia=lambda q: V((q[0] - c[0], q[1] - c[1], 0)))
    m.cara([p(-2 * math.pi * i / 10, 1) - ARRIBA * .026 for i in range(10)], [uvr("hueco", .1, .05)] * 10, -ARRIBA)
    for i in range(nc):                          # las cobijas, que se afinan hacia arriba
        a = 2 * math.pi * (i + .5) / nc
        w, q0 = math.pi * r0 / nc * .62, max(.0, min(.45, (.030 * nc / math.pi - r1) / max(.01, r0 - r1)))
        tt = por((1.20,) * 3 if reino else terna(tono), m.r.uniform(.9, 1.2))
        for j in range(cerca(2, 1)):
            qa, qb = q0 + (1 - q0) * j / cerca(2, 1), q0 + (1 - q0) * (j + 1) / cerca(2, 1)
            m.tubo(p(a, qa, .006), p(a, qb + .004, .006), w * (.45 + .55 * qa), w * (.45 + .55 * qb), 6, reg="manto" if reino else "arcilla", tono=tt, caps=(False, True))
    for i in range(palmetas):
        a = 2 * math.pi * (i + .5) / palmetas
        F.palmeta(m, p(a, .96, .015), .095, (math.cos(a), math.sin(a), 0))
