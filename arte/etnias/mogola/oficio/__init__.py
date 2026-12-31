"""Lo que comparten los edificios mogoles que siguen al de todos (arte/edificios): cómo se carga el neutro y se le cambia la piedra por arenisca, y las partes que se
repiten. Los tonos, el arco y la cúpula del reino son los del fuerte, que no se puede importar sin que cambie lo suyo en todo lo demás. Va en su carpeta, y no
suelto, para que construir.sh no lo tome por un edificio. Se importa después de etnia.abrir(). GPL-3.0-or-later. Parte de 7k-moderno.
"""
import contextlib
import importlib.util
import math
import pathlib

import malla
import partes as T
from malla import ARRIBA, Malla, V, alto_reg, pieza, por, terna, uvr
from mathutils import Matrix

ROJA, ROSADA, OSCURA = (.70, .285, .225), (.86, .42, .34), (.52, .22, .18)      # los del fuerte, sobre «arenisca»
MARMOL = (1.24, 2.02, 2.06)
SOLADO = (.92, .80, .66)
REINO = (1.22, 1.22, 1.22)                                                     # sobre «manto»
EN_VEZ = {"mampo": "arenisca", "roca": "arenisca", "sillar": "arenisca"}        # las piedras del neutro


def cerca(si, no):
    return no if malla.BAJO else si


@contextlib.contextmanager
def puesto(m, x=0.0, y=0.0, z=0.0, giro=0.0):
    """Lo que se arma adentro queda corrido y girado (en grados)."""
    M = m.M
    m.M = M @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(giro), 4, "Z")
    try:
        yield
    finally:
        m.M = M


def giro_de(d):
    return math.atan2(d.y, d.x)


class Arenisca(Malla):
    """La malla de siempre, que donde el neutro pide piedra pone arenisca."""

    def muro(s, o, d, L, H, reg="revoque", *a, **k):
        return super().muro(o, d, L, H, EN_VEZ.get(reg, reg), *a, **k)

    def bloque(s, c, t, reg="piedra", *a, **k):
        return super().bloque(c, t, EN_VEZ.get(reg, reg), *a, **k)

    def torno(s, c, p, n=10, reg="viga", *a, **k):
        return torneado(s, c, p, n, EN_VEZ.get(reg, reg), *a, **k)


def torneado(m, *a, **k):
    """Todo lo torneado pasa por acá: con «torneado» en las juntas de la obra, un tramo de caña llega y cae entero, y no abierto en tablas."""
    return Malla.torno(m, *a, **k)


def _uvr(reg, u, v):
    r = EN_VEZ.get(reg, reg)
    return uvr(r, u, min(v, alto_reg(r) - .01) if r != reg else v)


@pieza
def mamposteria(m, o, d, L, hiladas, tono, huecos=(), tapado=(), ancho=None, prof=.03, corte=None, fondo=.08, puntas=(0, 0)):
    """En vez de la pared de piedras del neutro, una de arenisca, con las mismas medidas."""
    o, d = V(o), V(d).normalized()
    m.muro(o + d.cross(ARRIBA) * prof * .6, d, L, hiladas[-1], "arenisca", huecos, paso=.30, fondo=fondo, tono=tono, corte=corte)


def neutro(nombre, **tonos):
    """El módulo del edificio de todos, con otro nombre (el nuestro se llama igual) y con sus piedras de arenisca."""
    e = importlib.util.spec_from_file_location(f"{nombre}_neutra", pathlib.Path(__file__).parents[3] / f"edificios/{nombre}.py")
    N = importlib.util.module_from_spec(e)
    e.loader.exec_module(N)
    N.uvr = _uvr
    if hasattr(N, "mamposteria"):
        N.mamposteria = mamposteria
    for k, t in tonos.items():
        assert hasattr(N, k), k
        setattr(N, k, t)
    return N


# ---------- partes que se repiten ----------
def muros(m, w, d, z0, z1, tono=ROJA, sin="", cx=0.0, cy=0.0, **huecos):
    """Las paredes de un cuerpo de arenisca, por tramos para que los sillares no se estiren. huecos = sur, este, norte, oeste: [(x, z desde z0, ancho, alto)]."""
    for q, nombre, (o, dr, L) in zip("seno", ("sur", "este", "norte", "oeste"), T.lados(w, d, cx, cy)):
        if q not in sin:
            m.muro(o + ARRIBA * z0, dr, L, z1 - z0, "arenisca", huecos.get(nombre, ()), tono=tono, paso=.2, fondo=.07)


def ojiva(w, pie, h, k):
    """Un arco apuntado de cuatro centros, de un pie al otro."""
    n = k // 2
    izq = [(-w / 2 * (1 - t ** 1.9), pie + (h - pie) * (.80 * math.sin(math.pi / 2 * t) ** .9 + .20 * t ** 3)) for t in (i / n for i in range(n + 1))]
    return izq + [(-x, z) for x, z in izq[-2::-1]]


def filete(m, lado, r, g=.016, tono=MARMOL):
    """Una línea de mármol embutida en una pared: r = los puntos (x, z)."""
    o, d, _ = lado
    n = d.cross(ARRIBA)
    p = lambda q: o + d * q[0] + ARRIBA * q[1] + n * .005
    for a, b in zip(r, r[1:]):
        m.viga(p(a), p(b), g, g * .8, arriba=n, reg="arenisca", tono=tono, bisel=0, caps=False, oculta=-n)


@pieza
def recuadro(m, lado, x0, x1, z0, z1, g=.014):
    """Un paño marcado con su línea de mármol, como las paredes de Agra."""
    filete(m, lado, [(x0, z0), (x1, z0), (x1, z1), (x0, z1), (x0, z0)], g)


@pieza
def nicho(m, lado, x, z0, z1, w, tono=OSCURA, g=.014):
    """Un nicho ciego, apuntado, con su filete de mármol."""
    o, d, _ = lado
    n = d.cross(ARRIBA)
    q = [(x + a, z) for a, z in [(-w / 2, z0), *ojiva(w, z0 + (z1 - z0) * .62, z1, cerca(8, 4)), (w / 2, z0)]]
    m.cara([o + d * a + ARRIBA * z + n * .003 for a, z in q], [uvr("arenisca", 1 + a, .44 - min(.42, .4 * (z - z0))) for a, z in q], n, tono)
    filete(m, lado, q + q[:1], g)


@pieza
def ventana(m, lado, x, z, w, h, marco=.022, lobulos=2):
    """El marco de mármol, cortado en lóbulos, de un hueco que ya está en la pared."""
    T.arco(m, lado, x, z, w, h, marco, "arenisca", MARMOL, .012, lobulos=lobulos)


@pieza
def zocalo(m, o, d, L, alto=.12, sale=.03, sin=(), tono=OSCURA):
    """El pie de la pared, de piedra más oscura, con el canto de mármol."""
    o, d = V(o), V(d).normalized()
    n, x = d.cross(ARRIBA), 0.0
    for a, b in (*sorted(sin), (L, L)):
        if a - x > .03:
            c, l = o + d * ((x + a) / 2), a - x
            m.bloque(c + n * (sale / 2 - .01) + ARRIBA * (alto / 2 - .01), (l, sale + .02, alto), "arenisca", cerca(.008, 0), giro_de(d), tono=por(tono, 1.1), sin=("z-", "y+"))
            m.bloque(c + n * (sale / 2 - .01) + ARRIBA * (alto - .004), (l, sale + .010, .014), "arenisca", 0, giro_de(d), tono=MARMOL, sin=("z-", "y+"))
        x = b


def faja(m, w, d, z0, z1, cx=0.0, cy=0.0, sale=.010, sin="", tono=1.12):
    """La banda del reino de la cornisa de la sede, alrededor de un cuerpo."""
    a = alto_reg("banda") - .003
    for q, (o, dr, L) in zip("seno", T.lados(w + 2 * sale, d + 2 * sale, cx, cy)):
        if q in sin:
            continue
        k = max(1, round((z1 - z0) / .16))
        for i in range(k):
            b, c = z0 + (z1 - z0) * i / k, z0 + (z1 - z0) * (i + 1) / k
            m.cara([o + ARRIBA * b, o + dr * L + ARRIBA * b, o + dr * L + ARRIBA * c, o + ARRIBA * c], [uvr("banda", *p) for p in ((0, a), (L, a), (L, .002), (0, .002))], dr.cross(ARRIBA), terna(tono))


@pieza
def borde(m, a, b, ancho, z, tono=ROSADA, alto=.05, blanco=1):
    """Las losas de arenisca que tapan un muro, de a hasta b, con el canto de mármol. blanco = de qué lado: 1 a la derecha de la marcha, -1, o 0."""
    a, b = V((*a, z)), V((*b, z))
    d = (b - a).normalized()
    n, L = d.cross(ARRIBA), (b - a).length
    k = max(1, round(L / cerca(.30, 1.2)))
    for i in range(k):
        m.bloque(a + d * (L * (i + .5) / k) + ARRIBA * (alto / 2), (L / k - .003, ancho + .040, alto), "arenisca", cerca(.008, 0), giro_de(d), tono=por(tono, m.r.uniform(.92, 1.06)), sin=("z-",))
    if blanco:
        c = a.lerp(b, .5) + n * (blanco * (ancho / 2 + .020))
        m.bloque(c + ARRIBA * alto * .55, (L, .020, alto * .55), "arenisca", 0, giro_de(d), tono=MARMOL)


def bulbo(m, c, r, gajos, tono, alto=1.44, reg="arenisca"):
    """El bulbo de gajos redondeados de la sede: cada gajo es un lomo, con la canaleta honda entre uno y otro."""
    P_ = [(.80, 0), (.93, .11), (.995, .25), (1.0, .38), (.965, .54), (.885, .70), (.76, .86), (.60, 1.00), (.43, 1.12), (.27, 1.22), (.14, 1.32), (.055, 1.44)]
    P_ = P_[::2] + P_[-1:] if malla.BAJO else P_ if r > .22 else [P_[i] for i in (0, 1, 3, 5, 7, 9, 11)]
    div = cerca(4 if r > .22 else 2, 2)
    n, u, al = gajos * div, .37, alto_reg(reg) - .008
    e = min(1.0, al / (r * 1.9))

    def f(i, j):
        a, (q, z) = 2 * math.pi * i / n, P_[j]
        g = (i % div) / div                                 # 0 es la canaleta
        lomo = math.sin(math.pi * g) ** .6 if g else 0.0
        s = q * (1 - .105 * min(1, q * 1.5) * (1 - lomo))
        return c + V((math.cos(a) * r * s, math.sin(a) * r * s, z * r * alto / 1.44)), uvr(reg, u + a / 6.2832, .004 + (1.44 - z) * r * e), por(tono, (.42 + .66 * lomo) * (.90 + .12 * z))
    m.grilla(f, n, len(P_) - 1, hacia=lambda p: V((p[0] - c.x, p[1] - c.y, .12 * r)))


@pieza
def cupula(m, c, r, gajos=10, alto=1.36, reg="manto", tono=REINO):
    """La del color del reino, sobre un loto de mármol y con la punta blanca, como en el fuerte."""
    c = V(c)
    m.torno(c - ARRIBA * .004, [(r * .84, -.014), (r * 1.00, .004), (r * .98, .022), (r * .80, .030)], cerca(16, 12), "arenisca", MARMOL)
    if malla.BAJO and r < .15:
        q = [(.80, 0), (1.0, .32), (.82, .80), (.36, 1.16), (.05, 1.44)]
        m.grilla(lambda i, j: (c + V((math.cos(math.pi * i / 4) * r * q[j][0], math.sin(math.pi * i / 4) * r * q[j][0], .016 + q[j][1] * r * alto / 1.44)), uvr(reg, .4 + i * .05, .02 + .1 * j), por(tono, .93 - .18 * (i % 2))), 8, 4, hacia=lambda p: p - c)
    else:
        bulbo(m, c + ARRIBA * .016, r, gajos, tono, alto, reg)
    z, h = c.z + .016 + r * alto * .925, max(.10, r * .80)
    k = h / .16
    m.torno((c.x, c.y, z), [(.066 * k, -.026 * k), (.060 * k, .004), (.022 * k, .022 * k), (.018 * k, .034 * k), (.036 * k, .056 * k), (.014 * k, .080 * k), (.020 * k, .098 * k), (.001, .16 * k)] if not malla.BAJO else
            [(.070 * k, -.030 * k), (.020 * k, .022 * k), (.036 * k, .056 * k), (.001, .16 * k)], 9, "arenisca", MARMOL)
    return z + h


@pieza
def templete(m, c, r, h, n=6, cupu=None, reg="manto", tono=REINO):
    """Chhatri redondo: columnas en rueda, el alero de losas y la cúpula del reino."""
    c = V(c)
    m.torno(c, [(r * 1.32, 0), (r * 1.32, .026), (.001, .027)], cerca(12, 11), "arenisca", ROSADA)
    q = r * .115 + .004
    for i in range(n):
        a = 2 * math.pi * (i + .5) / n
        m.torno(c + V((math.cos(a) * r, math.sin(a) * r, .026)), [(q * 1.5, 0), (q, h * .25), (q * .9, h * .7), (q * 1.7, h)] if not malla.BAJO else [(q * 1.1, 0), (q * 1.3, h)], 7, "arenisca", ROSADA)
    z = .026 + h
    if not malla.BAJO:
        m.torno(c + ARRIBA * (z - .003), [(r * 1.1, 0), (.001, .0005)], 12, "arenisca", por(OSCURA, .45))
    m.torno(c + ARRIBA * z, [(r * 1.10, .002), (r * 1.62, -.022), (r * 1.62, -.008), (r * 1.12, .030), (r * 1.06, .050), (r * .84, .052)] if not malla.BAJO else [(r * 1.1, 0), (r * 1.62, -.020), (r * 1.10, .034), (r * .8, .050)], cerca(12, 11), "arenisca", ROSADA)
    return cupula(m, c + ARRIBA * (z + .050), cupu or r * 1.12, 8, reg=reg, tono=tono)


@pieza
def portal(m, w, d, h, aw, ah, tono=ROJA, hondo=.10, fin="hueco", tono_fin=(.6, .6, .6), lobulos=3, marco=.036, banda=.075, sin="n", pomos=True):
    """El paño que sale y sube más que la pared, con su arco de lóbulos en mármol, el alero de losas y la faja del reino. El frente en y = 0, para -Y."""
    lado = (V((-w / 2, 0, -.02)), V((1, 0, 0)), w)
    a = aw / 2
    m.muro(*lado, h + .02, "arenisca", [(w / 2 - a, 0, aw, ah + .02)], tono=tono, fondo=hondo, v0=.02, vacio=True)
    m.cara([(-a, hondo, -.02), (a, hondo, -.02), (a, hondo, ah), (-a, hondo, ah)], [uvr(fin, *p) for p in (((.1, .05),) * 4 if fin == "hueco" else ((.1, .02 + min(ah, .45)), (.1 + aw, .02 + min(ah, .45)), (.1 + aw, .02), (.1, .02)))], (0, -1, 0), tono_fin)
    T.arco(m, lado, w / 2 - a, .02, aw, ah, marco, "arenisca", MARMOL, .014, umbral=False, lobulos=lobulos)
    muros(m, w, d, -.02, h, por(tono, .96), "s" + sin, 0, d / 2)
    caras = "".join(k for k in "seno" if k not in sin)
    T.alero_piedra(m, w, d, h - .015, .050, .024, caras, 0, d / 2, tono=ROSADA, mensulas=.12)
    T.pretil(m, w, d, h, banda, caras, 0, d / 2, g=min(.045, d * .4), tono=MARMOL, piso=SOLADO, pomos=pomos)


def minarete(m, x, y, radio, z0, z1, anillos, tono=ROJA, n=10, tramo=.42):
    """La caña de un alminar: redonda, de piezas que no son del mismo tono, con sus anillos de mármol. radio(z); anillos = a qué alturas."""
    k = max(2, round((z1 - z0) / cerca(tramo, .7)))
    for i in range(k):
        a, b = z0 + (z1 - z0) * i / k, z0 + (z1 - z0) * (i + 1) / k
        m.torno((x, y, a), [(radio(a), 0), (radio((a + b) / 2), (b - a) / 2), (radio(b), b - a)][::cerca(1, 2)], cerca(n + 4, n * 2), "arenisca", por(tono, m.r.uniform(.94, 1.10)))
    for z in anillos:
        r = radio(z)
        m.torno((x, y, z), [(r - .004, -.022), (r + .015, -.012), (r + .015, .012), (r - .004, .022)], cerca(n + 4, n * 2), "arenisca", MARMOL)
