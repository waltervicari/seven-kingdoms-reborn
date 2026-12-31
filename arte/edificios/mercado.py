"""El mercado de 3x3 casilleros, el mismo para todas las naciones, y los seis bultos de mercadería.

La silueta y los lugares salen de MARKET (I_FIRM.RES): dos toldos grandes del color del reino con franjas crudas, uno tendido como una vela y otro en
punta sobre su palo; el gancho de hierro donde se juntan; las sogas tensas, con la larga de la derecha; la plaza vacía, y los toneles, los cajones y el
carro a los costados. El carácter, de la lámina: una feria del desierto, con lona pesada que cae, tinajas de loza pintada, cajones con piedras verdes y
un camello cargado. La arena la pone el terreno (piso = "arena", en la escena).

La plaza queda libre: ahí el juego pone la mercadería, y bultos.py cuida que nada la pise. Los lugares van como en la ficha: P(x, s, h), con s al sur.
Cada parte es una función del módulo, con la malla primero, y cada tabla, soga, paño y cacharro va suelto y apoyado: la obra y el derrumbe los
reconocen así. Lo que mueve el viento va aparte, con mercado_viento.tres. La obra y el derrumbe, en mercado_obra.py. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import contextlib
import functools
import math
import pathlib
import random
import re
import sys

import bmesh
import bpy

sys.path[:0] = [str(pathlib.Path(__file__).parents[1] / "normandos"), str(pathlib.Path(__file__).parent)]
import bultos as plaza  # noqa: E402
import camello_echado  # noqa: E402
import malla  # noqa: E402
import obra as O  # noqa: E402
import taller  # noqa: E402
from atlas import PX, REG, TABLAS  # noqa: E402
from malla import ARRIBA, Malla, V, exportar, limpiar, pieza, por, ruido, terna, uvr  # noqa: E402
from mathutils import Matrix  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

SEM = 4                                                     # con cuál se tuerce todo: O.cerrar y torcido()
OSCURA, CLARA, VIEJA = (.60, .50, .43), (1.42, 1.16, .84), (.86, .80, .74)      # la madera de los toneles, la de aros y marcos, y la de las mesas
MIMBRE, BARRO = (1.62, 1.42, 1.08), (.92, .52, .33)
TRIGO, HARINA, ACEITUNA, AZAFRAN, CANELA, MANZANA, DATIL = (1.62, 1.06, .40), (1.42, 1.44, 1.46), (.66, .74, .36), (1.50, .86, .26), (.84, .52, .34), (.98, .98, .46), (.62, .38, .24)


def P(x, s, h=0.0):
    return V((x, -s, h))


@contextlib.contextmanager
def en(m, x, s, giro=0.0, h=0.0, vuelca=0.0):
    """Lo de adentro se arma derecho y en el origen, con el frente al sur (-Y); acá se lo gira y se lo lleva a su lugar."""
    antes = m.M
    m.M = antes @ Matrix.Translation((x, -s, h)) @ Matrix.Rotation(math.radians(giro), 4, 'Z') @ Matrix.Rotation(vuelca, 4, 'Y')
    try:
        yield
    finally:
        m.M = antes


def rango(a, b, n):
    return [a + (b - a) * i / n for i in range(n + 1)]


# ---------- lo que le falta al taller ----------
def tela(m, f, us, vs, reg, uvf, tono, dorso=.5, grueso=.007):
    """Un paño de una superficie más grande f(u, v), con su revés. Las normales salen de la superficie y no de los puntos: los paños cosidos no
    muestran la costura en la luz, y el de lejos tiene las curvas del de cerca."""
    e = .03 if malla.BAJO else .004

    def nor(a, b):
        n = (f(a + e, b) - f(a - e, b)).cross(f(a, b + e) - f(a, b - e)).normalized()
        return n if n.z > 0 else -n
    pts = [[(f(a, b), nor(a, b), uvr(reg, *uvf(a, b)), terna(tono(a, b))) for b in vs] for a in us]
    for sg, k in ((1, 1.0), (-1, dorso)):
        ids = [[m.vert(p - n * (grueso if sg < 0 else 0), n * sg, uv, por(t, k)) for p, n, uv, t in q] for q in pts]
        for i in range(len(us) - 1):
            for j in range(len(vs) - 1):
                a, b, c, d = ids[i][j], ids[i + 1][j], ids[i + 1][j + 1], ids[i][j + 1]
                m.tri(a, b, c)
                m.tri(a, c, d)


def piel(m, f, n, k):
    """Un tubo cualquiera, f(vuelta, a lo largo) -> (punto, uv, tono): cerrado y con la luz suave, también donde se juntan las puntas de la vuelta."""
    q = [[f(i, j) for j in range(k + 1)] for i in range(n + 1)]
    cen = [sum((V(q[i][j][0]) for i in range(n)), V((0, 0, 0))) / n for j in range(k + 1)]
    nor, suma = {}, 0.0
    for i in range(n + 1):
        for j in range(k + 1):
            a = V(q[(i + 1) % n][j][0]) - V(q[(i - 1) % n][j][0])
            b = V(q[i][min(j + 1, k)][0]) - V(q[i][max(j - 1, 0)][0])
            v = a.cross(b)
            if v.length < 1e-9:
                v = V(q[i][j][0]) - cen[min(max(j, 1), k - 1)] if k > 1 else b
                nor[i, j] = (v.normalized(), True)
                continue
            nor[i, j] = (v.normalized(), False)
            suma += v.normalized().dot(V(q[i][j][0]) - cen[j])
    ids = [[m.vert(q[i][j][0], nor[i, j][0] if nor[i, j][1] or suma > 0 else -nor[i, j][0], q[i][j][1], q[i][j][2]) for j in range(k + 1)] for i in range(n + 1)]
    for i in range(n):
        for j in range(k):
            a, b, c, d = ids[i][j], ids[i + 1][j], ids[i + 1][j + 1], ids[i][j + 1]
            m.tri(a, b, c)
            m.tri(a, c, d)


def cuerpo(m, secs, n=10, reg="lienzo", tono=1.0, arriba=ARRIBA, golpes=0.0):
    """Una forma blanda por cortes: secs = [(centro, medio ancho, medio alto)]. Panes, peces y fardos."""
    n = max(4, n // 2 + 1) if malla.BAJO else n
    cs = [V(c) for c, _, _ in secs]
    k = len(cs) - 1
    lon = [0.0]
    for a, b in zip(cs, cs[1:]):
        lon.append(lon[-1] + (b - a).length)
    lw, lh = REG[reg][2] / PX, REG[reg][3] / PX
    per = min(lh - .02, 2 * math.pi * max(max(a, b) for _, a, b in secs))
    eu = min(1.0, (lw - .03) / max(1e-6, lon[-1]))
    u0, v0, t = m.r.uniform(.01, max(.011, lw - lon[-1] * eu - .015)), m.r.uniform(.008, max(.009, lh - per - .01)), terna(tono)
    sem = m.r.uniform(0, 50)

    def f(i, j):
        e = (cs[min(j + 1, k)] - cs[max(j - 1, 0)]).normalized()
        lado = e.cross(V(arriba)).normalized()
        a = 2 * math.pi * i / n
        p = cs[j] + lado * math.cos(a) * secs[j][1] + lado.cross(e) * math.sin(a) * secs[j][2]
        if golpes:
            p = p + (p - cs[j]) * golpes * ruido((math.cos(a), math.sin(a), lon[j] * 9), 1.5, sem)
        return p, uvr(reg, u0 + lon[j] * eu, v0 + per * i / n), t
    piel(m, f, n, k)


def punta_de_tela(m, c, eje, r, tono, vueltas=(1.15, .45, 1.0, .40)):
    """La punta de algo enrollado: anillos claros y oscuros. Con el corte de tronco del atlas parecía leña."""
    eje = V(eje).normalized()
    a = eje.orthogonal().normalized()
    b, n = eje.cross(a), 6 if malla.BAJO else 10
    vueltas = vueltas[:1] if malla.BAJO else vueltas
    for i, k in enumerate(vueltas):
        q = r * (1 - i / len(vueltas))
        m.cara([V(c) + eje * .0008 * (i + 1) + (a * math.cos(2 * math.pi * j / n) + b * math.sin(2 * math.pi * j / n)) * q for j in range(n)], [uvr("lienzo", .1 + .03 * math.cos(j), .1 + .03 * math.sin(j)) for j in range(n)], eje, por(tono, k))


def soga(m, a, b, r=.0125, comba=.015, tono=1.12):
    """Soga tirante. En la lámina y en el mapa son blancas: es lo primero que se ve después de los toldos."""
    n, k = (3, 2) if malla.BAJO else (6, 6)
    a, b = V(a), V(b)
    if malla.BAJO:
        r *= 1.15
    pts = [a.lerp(b, i / k) - ARRIBA * comba * math.sin(math.pi * i / k) for i in range(k + 1)]
    e = (b - a).normalized()
    p = e.orthogonal().normalized()
    q = e.cross(p)
    L, u0 = min((b - a).length, 1.08), m.r.uniform(.01, .05)
    piel(m, lambda i, j: (pts[j] + (p * math.cos(2 * math.pi * i / n) + q * math.sin(2 * math.pi * i / n)) * r, uvr("cuerda", u0 + L * j / k, .012 + .10 * i / n), (tono,) * 3), n, k)


def nudo(m, p, eje, r, vueltas=3):
    """Vueltas de soga alrededor de un palo que va hacia 'eje'."""
    eje = V(eje).normalized()
    a = eje.orthogonal().normalized()
    G = Matrix((a, eje.cross(a), eje)).transposed()
    k = 1 if malla.BAJO else vueltas
    al = .020 * vueltas / k
    for i in range(k):
        m.torno(V(p) + eje * al * (i - k / 2), [(r, 0), (r + .010, al * .25), (r + .010, al * .75), (r, al)] if malla.BAJO else [(r, 0), (r + .012, al * .5), (r, al)], 8, "cuerda", m.r.uniform(.95, 1.15), giro=G)


def monton(m, c, r, alto, reg="granos", tono=1.0, esc=1.7):
    """Lo que asoma de un tonel, una bolsa o una cesta: una loma de lo que sea."""
    n, k = (8, 2) if malla.BAJO else (14, 4)
    if tono == HARINA:                                      # harina y sal son lisas
        reg = "lienzo"
    c, t, sem = V(c), terna(tono), m.r.uniform(0, 50)
    lw, lh = REG[reg][2] / PX, REG[reg][3] / PX
    esc = min(esc, (lw - .02) / (2 * r), (lh - .02) / (2 * r))
    u0, v0 = m.r.uniform(r * esc + .005, lw - r * esc - .005), m.r.uniform(r * esc + .005, lh - r * esc - .005)

    def f(i, j):
        q, a = j / k, 2 * math.pi * i / n
        x, y = r * q * math.cos(a), r * q * math.sin(a)
        z = alto * (1 - q ** 1.7) * (1 + .30 * ruido((x * 14, y * 14, 0), 1, sem))
        return c + V((x, y, z)), uvr(reg, u0 + x * esc, v0 + y * esc), por(t, .72 + .30 * (1 - q))
    m.grilla(f, n, k)


@functools.lru_cache(None)
def _piedra(n, cual):
    """Una piedra partida: la cáscara de n puntos desparejos. Con caras todas iguales parecía un dado."""
    r = random.Random(cual * 97 + 5)
    ps = []
    while len(ps) < n:
        q = V((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized()
        if all((q - p).length > 1.75 / math.sqrt(n) for p in ps):
            ps.append(q)
    ps = [V((q.x * r.uniform(.84, 1.10), q.y * r.uniform(.84, 1.10), q.z * r.uniform(.84, 1.10))) for q in ps]
    bm = bmesh.new()
    for q in ps:
        bm.verts.new(q)
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bm.verts.index_update()
    caras = [[tuple(v.co) for v in c.verts] for c in bm.faces]
    bm.free()
    return caras


@pieza
def terron(m, c, r, tono=1.0, reg="roca", alto=.85, liso=0.0, estira=1.0):
    """Piedra o terrón: caras planas y desparejas. liso = cuánto se redondea la luz (los panes de arcilla)."""
    c, t, giro = V(c), terna(tono), Matrix.Rotation(m.r.uniform(0, 6.28), 3, 'Z')
    lw, lh = REG[reg][2] / PX, REG[reg][3] / PX
    l = min(r * 2.1, lh - .03, lw - .03)
    u0, v0 = m.r.uniform(.01, lw - l - .01), m.r.uniform(.01, lh - l - .01)
    for q in _piedra(9 if malla.BAJO else 15, m.r.randrange(12)):
        q = [giro @ V((p[0] * estira, p[1], p[2] * alto)) for p in q]
        n = (q[1] - q[0]).cross(q[2] - q[0]).normalized()
        n = n if n.dot(sum(q, V((0, 0, 0)))) > 0 else -n
        if n.z < -.45:                                      # la cara de abajo no se ve
            continue
        a = max(range(3), key=lambda k: abs(n[k]))
        i, j = [k for k in range(3) if k != a]
        nor = [(n * (1 - liso) + p.normalized() * liso).normalized() for p in q] if liso else None
        m.cara([c + p * r for p in q], [uvr(reg, u0 + l * (.5 + p[i] * .42), v0 + l * (.5 + p[j] * .42)) for p in q], n, por(t, m.r.uniform(.82, 1.16) * (.86 + .14 * n.z)), normales=nor)


def vasija(m, c, r, h, perfil, reg="ceramica", tono=1.0, n=14, boca=True, giro=None, sombra=.13):
    """Cacharro de torno: perfil = [(radio, altura)] de 0 a 1, del pie a la boca. La unión del dibujo queda atrás."""
    c = V(c)
    if malla.BAJO and len(perfil) > 5:
        perfil = perfil[:1] + perfil[2:-1:2] + perfil[-1:]
    m.torno(c, [(r * a, h * b) for a, b in perfil], n, reg, tono, fase=math.pi / 2, giro=giro)
    if boca:                                                # el labio, la pared de adentro en sombra y el fondo negro
        G, k, rb = giro or Matrix.Identity(3), max(5, n // 2 + 1) if malla.BAJO else n, r * perfil[-1][0]
        gr, hondo = min(.016, rb * .22), min(h * .22, rb * .8)
        dentro = "lienzo" if reg == "ceramica" else reg
        t = por((1.18, 1.05, .82), tono) if reg == "ceramica" else por(tono, 1.10)
        m.torno(c + G @ V((0, 0, h)), [(rb, 0), (rb - gr, .003)], n, dentro, t, fase=math.pi / 2, giro=giro)
        m.torno(c + G @ V((0, 0, h)), [(rb - gr, .003), (rb - gr * 1.3, -hondo)], n, dentro, por(t, .30 + sombra), fase=math.pi / 2, giro=giro)
        rb -= gr * 1.3
        m.cara([c + G @ V((rb * math.cos(math.pi / 2 + 2 * math.pi * i / k), rb * math.sin(math.pi / 2 + 2 * math.pi * i / k), h - hondo)) for i in range(k)], [uvr(dentro, .1 + .04 * math.cos(i), .1 + .04 * math.sin(i)) for i in range(k)], G @ ARRIBA, por(t, sombra))


TINAJA = [(.62, 0), (.56, .05), (.70, .18), (.93, .38), (1.0, .52), (.92, .66), (.66, .80), (.57, .87), (.70, .95), (.84, 1.0)]
PANZONA = [(.50, 0), (.72, .12), (.96, .34), (1.0, .50), (.90, .68), (.58, .84), (.40, .90), (.46, 1.0)]
JARRA = [(.70, 0), (.92, .22), (1.0, .42), (.82, .66), (.56, .82), (.66, 1.0)]
CUENCO = [(.42, 0), (.72, .30), (.92, .68), (1.0, 1.0)]
OLLA = [(.55, 0), (.90, .20), (1.0, .48), (.84, .78), (.78, .86), (.92, 1.0)]


def asa(m, p, q, fuera, sale, r=.008, reg="lienzo", tono=1.0):
    """Un asa de tres tramos entre dos puntos."""
    p, q, f = V(p), V(q), V(fuera) * sale
    a, b = p.lerp(q, .22) + f, p.lerp(q, .78) + f
    if malla.BAJO:
        a = b = p.lerp(q, .5) + f
    for x, y in ((p, a), (a, b), (b, q)):
        if (x - y).length > 1e-4:
            m.tubo(x, y, r, r, 5, reg=reg, tono=tono, caps=(False, False))


def pano(m, o, d, w, h, n, reg="lienzo", tono=1.0, onda=.012, acostado=False, sale=.006, entero=False, reves=.62, nu=None, nv=None):
    """Tela colgada quieta. o = el medio de arriba, d = a lo ancho, n = para dónde mira. acostado = lo largo de la franja va a lo ancho; entero =
    entra la franja completa, sea cual sea el tamaño: los tapices."""
    o, d, n = V(o), V(d).normalized(), V(n).normalized()
    lw, lh = REG[reg][2] / PX - .012, REG[reg][3] / PX - .012
    nu, nv = (nu or 3, nv or 2) if malla.BAJO else (nu or 10, nv or 6)
    f1, f2, t = m.r.uniform(0, 6), m.r.uniform(0, 6), terna(tono)
    a, b = (w, h) if acostado else (h, w)
    a, b = (lw, lh) if entero else (min(a, lw), min(b, lh))
    u0, v0 = m.r.uniform(.006, lw - a + .007), m.r.uniform(.006, lh - b + .007)

    def f(i, j):
        s, q = i / nu, j / nv
        pl = onda * (.15 + q) * (math.sin(f1 + s * w * 26) * .7 + math.sin(f2 + s * 4 + q * 2) * .5)
        x, y = (s, q) if acostado else (q, s)
        return o + d * (w * (s - .5)) - ARRIBA * h * q + n * (sale + onda * q + pl), uvr(reg, u0 + a * x, v0 + b * y), por(t, 1 + 7 * pl)
    m.grilla(f, nu, nv, hacia=n)
    m.grilla(lambda i, j: (f(i, j)[0] - n * .005, f(i, j)[1], por(t, reves)), nu, nv, hacia=-n)


# ---------- los palos ----------
# nombre: (pie, punta, radio). El de atrás al medio es el del gancho
PALOS = {"adelante": (P(-1.24, -.57), P(-1.34, -.53, 1.20), .034), "tornapunta": (P(-.37, -.585), P(-.33, -.28, .98), .028), "atras": (P(-1.02, -1.42), P(-1.10, -1.47, 1.46), .033),
         "gancho": (P(.22, -1.25), P(.23, -1.26, 1.74), .038), "punta": (P(.76, -1.0), P(.765, -1.005, 1.90), .038), "este": (P(1.45, -.64), P(1.53, -.61, 1.00), .029)}
ESTACAS = {"gancho": P(-.16, -.61), "larga": P(1.03, .93), "este": P(1.55, -.33), "adelante": P(-1.55, -.12), "atras": P(-1.36, -1.56), "norte": P(1.54, -1.56), "gancho_atras": P(.14, -1.55)}


def en_palo(cual, h):
    a, b, _ = PALOS[cual]
    return a.lerp(b, h / b.z)


@pieza
def palo(m, cual):
    a, b, r = PALOS[cual]
    O.poste(m, a - ARRIBA * .05, b, r, tono=m.r.uniform(.78, .95), n=8)
    if not malla.BAJO:                                      # las piedras con que se lo acuña en la arena
        for i in range(3):
            g = 2.1 * i + m.r.uniform(0, 1)
            terron(m, a + V((math.cos(g), math.sin(g), 0)) * (r + .028) + ARRIBA * .008, .026, (1.25, 1.12, .92))


@pieza
def gancho(m):
    """El gancho de hierro del palo del medio: de ahí salen las sogas de los dos toldos."""
    a, b, r = PALOS["gancho"]
    e = (b - a).normalized()
    G = Matrix((V((1, 0, 0)), e.cross(V((1, 0, 0))), e)).transposed()
    m.torno(b - e * .10, [(r * .96, 0), (r * 1.30, .012), (r * 1.30, .085), (r * .9, .10)], 8, "acero", .9, giro=G)
    pts = [b - ARRIBA * .01, b + V((.004, 0, .075)), b + V((-.010, -.004, .135)), b + V((-.055, -.012, .175)), b + V((-.105, -.022, .175)), b + V((-.145, -.030, .145)), b + V((-.160, -.032, .100)), b + V((-.150, -.030, .060))]
    pts = pts[::2] + pts[-1:] if malla.BAJO else pts
    n, k = (5 if malla.BAJO else 9), len(pts) - 1
    r_ = lambda j: .032 * (1 - .78 * (j / k) ** 2.2)

    def f(i, j):
        t_ = (pts[min(j + 1, k)] - pts[max(j - 1, 0)]).normalized()
        a_ = 2 * math.pi * i / n
        q = V((0, 1, 0)) - t_ * t_.y
        q.normalize()
        return pts[j] + (q * math.cos(a_) + t_.cross(q) * math.sin(a_)) * r_(j), uvr("acero", .06 + .40 * j / k, .02 + .17 * i / n), (1.0, 1.0, 1.0)
    piel(m, f, n, k)


@pieza
def estaca(m, cual, hacia):
    p, e = ESTACAS[cual], V(hacia) - ESTACAS[cual]
    e.z = 0
    e = e.normalized()
    m.tubo(p - ARRIBA * .04 + e * .015, p + ARRIBA * .17 - e * .05, .021, .024, 6, tono=.92)
    nudo(m, p + ARRIBA * .105 - e * .028, ARRIBA - e * .3, .024, 3)


def atar(m, cual, desde):
    """Una soga de 'desde' a su estaca, y la estaca."""
    estaca(m, cual, desde)
    e = V(desde) - ESTACAS[cual]
    e.z = 0
    soga(m, desde, ESTACAS[cual] + ARRIBA * .105 - e.normalized() * .010)


@pieza
def sogas(m):
    """Las tirantes que se ven en el mapa (la del medio, la larga de la derecha y la corta del este) y las que hacen falta para que esto no se caiga."""
    G = PALOS["gancho"][1] + V((-.100, -.022, .150))
    atar(m, "gancho", G)
    atar(m, "larga", PUNTAS_B["s"] + V((0, .014, .002)))
    atar(m, "este", en_palo("este", .96))
    atar(m, "adelante", en_palo("adelante", 1.13))
    atar(m, "atras", en_palo("atras", 1.38))
    atar(m, "norte", PUNTAS_B["ne"])
    atar(m, "gancho_atras", en_palo("gancho", 1.62))
    for cual, h, a in (("adelante", 1.13, PUNTAS_A["fl"]), ("tornapunta", .92, PUNTAS_A["fr"]), ("atras", 1.38, PUNTAS_A["bl"]), ("gancho", 1.60, PUNTAS_A["br"]), ("este", .95, PUNTAS_B["e"]), ("gancho", 1.30, PUNTAS_B["no"])):
        p = en_palo(cual, h)
        nudo(m, p, PALOS[cual][1] - PALOS[cual][0], PALOS[cual][2] * 1.02, 4)
        soga(m, p, a, .0105, .0)
    q = G.lerp(ESTACAS["gancho"] + ARRIBA * .105, .43)      # la punta oeste del segundo toldo va atada a la tirante del medio
    soga(m, q, PUNTAS_B["o"], .0105, .0)


@pieza
def tirante(m):
    """La vara que levanta el frente del toldo, trabada contra el poste de adelante: está en el dibujo del mapa."""
    p, q = en_palo("adelante", .56), sup_a(.42, .985) - ARRIBA * .022
    m.tubo(p, q, .021, .017, 6, tono=.95, segs=2, combado=.006)
    nudo(m, p.lerp(q, .06), q - p, .023, 3)


# ---------- los toldos ----------
PUNTAS_A = {"bl": P(-1.03, -1.42, 1.37), "br": P(.15, -1.235, 1.555), "fr": P(-.375, -.325, .925), "fl": P(-1.275, -.555, 1.13)}
BANDAS_A = [(0, .12, "manto"), (.12, .27, "lona"), (.27, .60, "manto"), (.60, .75, "lona"), (.75, 1, "manto")]
PICO = P(.76, -1.0, 1.72)
PUNTAS_B = {"no": P(.40, -1.40, 1.13), "o": P(.15, -.88, 1.07), "s": P(.95, -.24, .90), "e": P(1.47, -.62, .95), "ne": P(1.36, -1.42, 1.00)}
ORDEN_B = ("no", "o", "s", "e", "ne")
BANDAS_B = [(.045, .46, "manto"), (.46, .62, "lona"), (.62, 1, "manto")]
RIBETE = (.15, .11, .09)


def _arrugas(p, puntas, fuerza):
    """Pliegues que salen en abanico de donde la tela está atada."""
    z = 0.0
    for k, q in enumerate(puntas):
        d = V((p.x - q.x, p.y - q.y, 0))
        l = d.length
        z += fuerza * math.sin(math.atan2(d.y, d.x) * 9 + k * 1.9) * math.exp(-((l - .22) / .24) ** 2) * min(1.0, l / .10)
    return z


def sup_a(u, v):
    """El toldo de la izquierda: una vela tendida de cuatro puntas, con los bordes que se meten y la panza que cae entre palo y palo."""
    A = PUNTAS_A
    q = A["bl"].lerp(A["br"], u).lerp(A["fl"].lerp(A["fr"], u), v)
    su, sv = math.sin(math.pi * u), math.sin(math.pi * v)
    q = q + V((.085 * sv * (1 - 2 * u), su * (.05 * v - .06 * (1 - v)), 0))
    h = -.085 * su * (.75 + .25 * v) - .050 * sv + .062 * math.exp(-((u - .42) / .16) ** 2) * v ** 3         # el tirante levanta el frente
    h += .032 * math.sin(v * 12.5 + u * 2.4 + .6) * (.25 + .75 * su) + .013 * math.sin(u * 15 - v * 7) * (.3 + .7 * v)
    return q + ARRIBA * (h + _arrugas(q, A.values(), .020))


def _sol(p, k=1.0):
    """La lona vieja: lavada donde le da el sol, sucia a lamparones."""
    return k * (1 + .13 * ruido(p, 2.3, 7) + .08 * ruido(p, 6.0, 9))


def sup_b(k):
    """Un gajo del toldo en punta: del palo a dos de sus cinco puntas. En las puntas la tela está tirante y entre ellas afloja."""
    c0, c1 = PUNTAS_B[ORDEN_B[k]], PUNTAS_B[ORDEN_B[(k + 1) % 5]]

    def f(t, r):
        r = max(r, 0)
        s = 4 * t * (1 - t)
        e = c0.lerp(c1, t)
        e = e.lerp(V((PICO.x, PICO.y, e.z)), .16 * s) - ARRIBA * .035 * s
        q = V((PICO.x, PICO.y, 0)).lerp(V((e.x, e.y, 0)), r)
        h = PICO.z + (e.z - PICO.z) * r ** (.90 - .30 * s)
        h += (.022 * math.sin(t * 15.7 + k * 2) + .012 * math.sin(r * 17 + k)) * s * r * (1.25 - r) * 2
        return q + ARRIBA * (h + _arrugas(V((q.x, q.y, 0)), PUNTAS_B.values(), .011) * max(0.0, s) ** .5)
    return f


@pieza
def ribete(m, pts, adentro, ancho=.026):
    """El borde de la lona: vuelta de lana parda, con la soga adentro. Recorta al toldo amarillo contra la arena."""
    n = len(pts) - 1
    u0 = m.r.uniform(.01, .05)
    L = REG["lienzo"][3] / PX - .02
    t = [m.r.uniform(.85, 1.15) for _ in pts]
    for a, b, da, db, ta, tb in zip(pts, pts[1:], adentro, adentro[1:], t, t[1:]):
        up = (b - a).cross(da)
        up = (up if up.z > 0 else -up).normalized()
        i = pts.index(a)
        v = lambda k: .01 + L * k / n
        for (q0, e0), (q1, e1), hacia in (((ancho, .005), (-.006, .008), up), ((-.006, .008), (-.006, -.014), -da), ((-.006, -.014), (ancho, -.012), -up)):
            m.cara([a + da * q0 + up * e0, b + db * q0 + up * e0, b + db * q1 + up * e1, a + da * q1 + up * e1],
                   [uvr("lienzo", u0, v(i)), uvr("lienzo", u0, v(i + 1)), uvr("lienzo", u0 + .03, v(i + 1)), uvr("lienzo", u0 + .03, v(i))], hacia, [por(RIBETE, ta), por(RIBETE, tb), por(RIBETE, tb), por(RIBETE, ta)])


def _borde(f, n):
    """Puntos de un borde f(t) y para dónde queda la tela, para ribete(). f(t, e) = el punto a 'e' del borde."""
    ts = rango(0, 1, n)
    return [f(t, 0) for t in ts], [(f(t, .05) - f(t, 0)).normalized() for t in ts]


@pieza
def pano_cosido(m, f, us, v0, v1, nv, reg, ancho, largo, atraviesa):
    """Uno de los paños con que está hecho un toldo, con su revés. atraviesa = la veta va a lo ancho. Los crudos montan un pelo sobre los del reino."""
    cruda = reg == "lona"
    a0, b0 = (.06, .03) if cruda else (m.r.uniform(.05, 2.8 - (ancho if atraviesa else largo)), m.r.uniform(.01, max(.011, .69 - (largo if atraviesa else ancho))))
    k, monta = (1.02, .004) if cruda else (m.r.uniform(.91, 1.06), .0)
    g = (lambda u, v: f(u, v) + ARRIBA * .0025) if cruda else f
    uv = (lambda u, v: (a0 + ancho * u, b0 + largo * (v - v0) / (v1 - v0))) if atraviesa else (lambda u, v: (a0 + largo * (v - v0) / (v1 - v0), b0 + ancho * u))
    tela(m, g, us, rango(v0 - monta, v1 + monta, nv), reg, uv, lambda u, v: _sol(f(u, v), k))


def toldo_vela(m):
    nu = 11 if malla.BAJO else 22
    for a, b, reg in BANDAS_A:
        pano_cosido(m, sup_a, rango(0, 1, nu), a, b, max(1, round((b - a) * (13 if malla.BAJO else 25))), reg, 1.36 if reg == "manto" else 1.30, (b - a) * 1.05, True)


def ribete_vela(m):
    n = 8 if malla.BAJO else 18
    for f in (lambda t, e: sup_a(t, 1 - e), lambda t, e: sup_a(1 - e, t), lambda t, e: sup_a(e, t), lambda t, e: sup_a(t, e)):
        ribete(m, *_borde(f, n))


def toldo_punta(m):
    nt, esc = (5, 8) if malla.BAJO else (9, 16)
    for k in range(5):
        W = min(.66, (PUNTAS_B[ORDEN_B[k]] - PUNTAS_B[ORDEN_B[(k + 1) % 5]]).length)
        for a, b, reg in BANDAS_B:
            pano_cosido(m, sup_b(k), rango(0, 1, nt), a, b, max(1, round((b - a) * esc)), reg, W * b, (b - a) * .8, False)


def ribete_punta(m):
    n = 5 if malla.BAJO else 10
    for k in range(5):
        f = sup_b(k)
        ribete(m, *_borde(lambda t, e: f(t, 1 - e), n))


@pieza
def remiendos(m):
    """Lo que ya se rompió y se cosió, con sus puntadas. Del color del reino, uno más nuevo y otro más viejo: en crudo, de lejos parecían números."""
    for f, u, v, du, dv, reg, k in ((sup_a, .72, .440, .13, .115, "manto", .66), (sup_a, .20, .875, .10, .10, "manto", 1.32), (sup_b(1), .30, .78, .20, .14, "manto", .68), (sup_b(2), .60, .80, .19, .15, "manto", 1.34)):
        n = 1 if malla.BAJO else 3
        g = m.r.uniform(-.25, .25)

        def q(a, b, e=.004):
            x, y = (a - .5) * du, (b - .5) * dv
            p, o = f(u + x - y * g, v + y + x * g), .01
            up = (f(u + o, v) - f(u - o, v)).cross(f(u, v + o) - f(u, v - o)).normalized()
            return p + (up if up.z > 0 else -up) * e
        r = m.r.uniform(.05, .3)
        m.grilla(lambda i, j: (q(i / n, j / n), uvr(reg, r + .15 * i / n, r + .12 * j / n), (k,) * 3), n, n)
        for i in range(0 if malla.BAJO else 16):            # puntadas de hilo grueso, atravesadas al borde
            a, b = divmod(i, 4)
            c = (b + .5) / 4
            p0, p1 = [q(*((c, -.06 + .12 * e), (1 - .06 + .12 * e, c), (c, 1 - .06 + .12 * e), (-.06 + .12 * e, c))[a], .006) for e in (0, 1)]
            l = (p1 - p0).cross(ARRIBA).normalized() * .0035
            m.cara([p0 - l, p0 + l, p1 + l, p1 - l], [uvr("cuerda", .1, .02), uvr("cuerda", .1, .03), uvr("cuerda", .13, .03), uvr("cuerda", .13, .02)], ARRIBA, (.75, .68, .55))


@pieza
def collar(m):
    """Donde el palo levanta la tela: una vuelta de soga gruesa y la punta de hierro."""
    a, b, r = PALOS["punta"]
    m.torno(PICO - ARRIBA * .055, [(r * 1.9, 0), (r * 1.75, .02), (r * 1.45, .045), (r * 1.02, .06)], 10, "cuerda", 1.0)
    nudo(m, PICO + ARRIBA * .035, ARRIBA, r * 1.0, 3)
    m.torno(b - ARRIBA * .02, [(r * 1.0, 0), (r * 1.12, .02), (r * .62, .045), (r * .95, .075), (r * .80, .105), (.002, .15)], 8, "acero", .95)


# ---------- toneles, cajones, tinajas ----------
@pieza
def tonel(m, x, s, r=.2, h=.34, dentro=None):
    """Tonel de duelas oscuras con aros de vara clara, como los del mapa. dentro = qué tiene; si no, va con su tapa."""
    c = P(x, s)
    k, zs, gr = (11, (0, .5, 1), .030) if malla.BAJO else (16, (0, .22, .5, .78, 1), .026)
    panza = lambda z: r * (.80 + .20 * math.sin(math.pi * (.12 + .80 * z)))
    fondo = h - .075
    for i in range(k):
        a0, a1 = 2 * math.pi * i / k, 2 * math.pi * (i + 1) / k
        t, al, v0, u0 = por(OSCURA, m.r.uniform(.80, 1.20)), h + m.r.uniform(-.006, .006), m.r.randrange(TABLAS) * 22 / PX + .004, m.r.uniform(0, 4)
        ra = V((math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), 0))
        q = lambda a, rr, z: c + V((rr * math.cos(a), rr * math.sin(a), z))
        m.grilla(lambda i_, j: (q((a0, a1)[i_], panza(zs[j]), al * zs[j]), uvr("tabla", u0 + al * zs[j], v0 + i_ * .040), t), 1, len(zs) - 1, hacia=ra)
        ro, ri = panza(1), panza(1) - gr
        m.cara([q(a0, ro, al), q(a1, ro, al), q(a1, ri, al), q(a0, ri, al)], [uvr("tabla", u0, v0), uvr("tabla", u0, v0 + .04), uvr("tabla", u0 + gr, v0 + .04), uvr("tabla", u0 + gr, v0)], ARRIBA, por(CLARA, m.r.uniform(.9, 1.2)))
        m.cara([q(a0, ri, al), q(a1, ri, al), q(a1, ri, fondo), q(a0, ri, fondo)], [uvr("tabla", u0, v0), uvr("tabla", u0, v0 + .04), uvr("tabla", u0 + .1, v0 + .04), uvr("tabla", u0 + .1, v0)], -ra, por(t, .75))
    for z, a in ((.20, .024), (.82, .024)) if malla.BAJO else ((.07, .015), (.24, .014), (.76, .014), (.93, .015)):
        rr = panza(z)
        m.torno(c + ARRIBA * h * z, [(rr + .004, -a), (rr + .011, -a * .6), (rr + .010, a * .7), (rr - .002, a)], 20 if malla.BAJO else 16, "viga", por(CLARA, m.r.uniform(.85, 1.1)))
    ri = panza(1) - gr - .002
    if dentro is None:
        tapa_tonel(m, c + ARRIBA * (h - .035), ri + .001)
    elif dentro == "peces":
        monton(m, c + ARRIBA * (h - .062), ri, .02, "liquido", .9)
        for i in range(8):                                  # al montón, casi todos para el mismo lado
            a = 2.4 * i + m.r.uniform(-.3, .3)
            pez(m, c + V((math.cos(a) * ri * (.18 + .062 * i), math.sin(a) * ri * (.18 + .062 * i), h - .034 + .008 * (i % 3))), .5 + m.r.uniform(-.75, .75) + math.pi * (i % 2), ri * m.r.uniform(.80, 1.05))
    elif dentro == "agua":                                  # lo que brilla en los toneles del mapa, con su cucharón
        z = c + ARRIBA * (h - .045)
        m.grilla(lambda i, j: (z + V((ri * j / 2 * math.cos(2 * math.pi * i / k), ri * j / 2 * math.sin(2 * math.pi * i / k), 0)), uvr("liquido", .16 + .07 * j / 2 * math.cos(2 * math.pi * i / k), .08 + .07 * j / 2 * math.sin(2 * math.pi * i / k)),
                               por((.98, 1.0, 1.16), (1.25, 1.05, .42)[j])), k, 2)
        p, q = z + V((-.030, .020, .012)), c + V((ri * .86, .070, h + .030))
        vasija(m, p - ARRIBA * .018, .036, .032, CUENCO, "cobre", 1.1, 10)
        m.tubo(p + V((.030, .006, .010)), q, .0075, .0065, 5, tono=CLARA)
    else:
        monton(m, c + ARRIBA * (h - .045), ri, .075, "granos", dentro, .7 if dentro in (MANZANA, ACEITUNA) else 1.7)


def tapa_tonel(m, c, r):
    k = 8 if malla.BAJO else 16
    for i in range(1 if malla.BAJO else 4):                 # cuatro tablas y su travesaño
        n = 1 if malla.BAJO else 4
        y0, y1 = -r + 2 * r * i / n, -r + 2 * r * (i + 1) / n - (.003 if n > 1 else 0)
        pts = [(r * math.cos(2 * math.pi * j / k), max(y0, min(y1, r * math.sin(2 * math.pi * j / k)))) for j in range(k)]
        pts = [q for j, q in enumerate(pts) if q != pts[j - 1]]
        v0 = m.r.randrange(6) * 22 / PX
        m.cara([c + V((x, y, 0)) for x, y in pts], [uvr("tabla", .3 + x, v0 + .004 + (y - y0) * (.7 if n == 1 else .4)) for x, y in pts], ARRIBA, por(VIEJA, m.r.uniform(.75, 1.0)))
    m.viga(c + V((-.012, -r * .92, .008)), c + V((.012, r * .92, .008)), .045, .016, reg="tabla", bisel=.1, tono=por(CLARA, .8))


@pieza
def pez(m, c, giro, l):
    """Un arenque: lo que brilla adentro de los toneles del mapa."""
    d, a = V((math.cos(giro), math.sin(giro), m.r.uniform(-.10, .10))).normalized(), l * .16
    c = V(c)
    t = m.r.uniform(1.05, 1.35)
    q = [(c - d * l * .5, a * .12, a * .2), (c - d * l * .28, a * .75, a), (c + d * l * .02, a * .8, a * 1.15), (c + d * l * .33, a * .12, a * .35)]
    cuerpo(m, q, 6, "acero", (t, t * 1.02, t * 1.10))
    la = d.cross(ARRIBA).normalized()
    p = c + d * l * .30
    m.cara([p, p + d * l * .20 + la * a * .9, p + d * l * .13, p + d * l * .20 - la * a * .9], [uvr("acero", .4, .1), uvr("acero", .5, .13), uvr("acero", .47, .1), uvr("acero", .5, .06)], ARRIBA, (t * .8,) * 3)


@pieza
def cajon(m, w, d, h, tapa=False, dentro=None, tono=OSCURA):
    """Cajón de tablas paradas oscuras con marcos claros, como los del mapa: se arma en el origen, para usar con en()."""
    e, b = .016, .036
    for o, dr, L in O.lados(w - .012, d - .012):
        n = dr.cross(ARRIBA)
        u0, v0 = m.r.uniform(0, 3), m.r.randrange(3) * 22 / PX
        if malla.BAJO:
            lv = min(L, .44)
            for sg, z1, k in ((1, h, 1.0), (-1, h, .55)) if not tapa else ((1, h, 1.0),):
                q = [o + n * e * (sg - 1) * .5, o + dr * L + n * e * (sg - 1) * .5]
                m.cara([q[0], q[1], q[1] + ARRIBA * z1, q[0] + ARRIBA * z1], [uvr("tabla", u0 + a, v0 + c * lv) for a, c in ((0, 0), (0, 1), (z1, 1), (z1, 0))], n * sg, por(tono, k))
        else:
            k = max(3, round(L / .068))
            for i in range(k):
                q = o + dr * L * (i + .5) / k - n * e / 2
                m.viga(q + ARRIBA * .006, q + ARRIBA * (h - .004 + m.r.uniform(-.004, .003)), L / k - .004, e, arriba=n, bisel=0, reg="tabla", tono=por(tono, m.r.uniform(.72, 1.25)))
        for z in (b / 2 + .004, h - b / 2):
            m.viga(o - dr * .010 + n * .010 + ARRIBA * z, o + dr * (L + .010) + n * .010 + ARRIBA * z, .020, b, reg="tabla", bisel=.12, tono=por(CLARA, m.r.uniform(.8, 1.05)), oculta=-n, caps=not malla.BAJO)
    if tapa:
        k = 2 if malla.BAJO else 4
        for i in range(k):
            y = -d / 2 + d * (i + .5) / k
            m.viga((-w / 2 - .008, y, h + .008), (w / 2 + .008, y, h + .008), d / k - .004, .018, reg="tabla", bisel=.1, tono=por(CLARA, m.r.uniform(.62, .85)), caps=not malla.BAJO)
        for x in (-w * .32, w * .32):
            m.viga((x, -d / 2 + .01, h + .024), (x, d / 2 - .01, h + .024), .036, .014, reg="tabla", bisel=.1, tono=por(CLARA, .95), caps=not malla.BAJO)
    elif dentro == "piedras":                              # las piedras verdes de la lámina
        m.cara([V((sx * (w / 2 - e), sy * (d / 2 - e), h * .62)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("hueco", .1, .05)] * 4, ARRIBA)
        nx = 4
        for i in range(nx):
            for j in range(nx):
                x, y = (i + .5) / nx - .5, (j + .5) / nx - .5
                q = V((x * (w - .075) + m.r.uniform(-.012, .012), y * (d - .075) + m.r.uniform(-.012, .012), h - .020 + .060 * (1 - 2 * max(abs(x), abs(y))) + m.r.uniform(-.014, .014)))
                terron(m, q, m.r.uniform(.133, .187) * w, por(m.r.choice(((.50, .98, .62), (.62, 1.05, .74), (.42, .84, .60), (.74, .98, .66))), m.r.uniform(.8, 1.3)), "roca", 1.0, estira=m.r.uniform(.85, 1.25))
    elif dentro:
        m.grilla(lambda i, j: (V(((i / 3 - .5) * (w - 2 * e), (j / 3 - .5) * (d - 2 * e), h - .035 + .07 * math.sin(math.pi * i / 3) * math.sin(math.pi * j / 3))), uvr("granos", .03 + .4 * i / 3 * .8, .02 + .34 * j / 3 * .8), dentro), 3, 3)


@pieza
def tinaja(m, x, s, r, h, tono=1.0):
    """Las tinajas de loza de la lámina, con su guarda de flores."""
    vasija(m, P(x, s), r, h, TINAJA, "ceramica", tono, 16)


@pieza
def anfora(m, x, s, r, h, h0=0.0):
    """Ánfora panzona de barro, con dos asas y el cuello atado."""
    c = P(x, s, h0)
    vasija(m, c, r, h, PANZONA, "lienzo", BARRO, 14)
    for sg in (-1, 1):
        d = V((sg * .94, sg * .34, 0))
        asa(m, c + d * r * .40 + ARRIBA * h * .90, c + d * r * .88 + ARRIBA * h * .66, d, .035, .012, "lienzo", BARRO)
    if not malla.BAJO:
        nudo(m, c + ARRIBA * h * .89, ARRIBA, r * .42, 2)


@pieza
def alfombra_suelo(m, x, s, w, d, giro, tono=1.0):
    """Un tapiz tendido en la arena, con las puntas levantadas: arriba van las tinajas."""
    lw, lh = REG["alfombra"][2] / PX, REG["alfombra"][3] / PX
    nu, nv = (4, 2) if malla.BAJO else (12, 6)
    with en(m, x, s, giro):
        def f(i, j):
            a, b = i / nu, j / nv
            z = .008 + .010 * abs(ruido((a * 3, b * 2, 1), 1.3, x)) + .018 * max(0, abs(2 * a - 1) + abs(2 * b - 1) - 1.6)
            return V(((a - .5) * w, (b - .5) * d, z)), uvr("alfombra", .004 + (lw - .008) * a, .004 + (lh - .008) * (1 - b)), terna(tono)
        m.grilla(f, nu, nv)


# ---------- los puestos ----------
@pieza
def mesa(m, largo, fondo, alto):
    """Tablas sobre dos caballetes."""
    for x in (-largo / 2 + .11, largo / 2 - .11):
        m.viga((x, -fondo * .46, alto - .040), (x, fondo * .46, alto - .040), .040, .038, tono=.80)
        for sy in (-1, 1):
            for sx in (-1, 1):
                m.viga((x + sx * .055, sy * fondo * .44, 0), (x + sx * .008, sy * fondo * .30, alto - .058), .026, .026, tono=m.r.uniform(.75, .95), bisel=0, caps=False)
        if not malla.BAJO:
            m.viga((x, -fondo * .38, alto * .36), (x, fondo * .38, alto * .36), .020, .026, tono=.85, bisel=0)
    k = 2 if malla.BAJO else 4
    for i in range(k):
        y = -fondo / 2 + fondo * (i + .5) / k
        m.tabla((-largo / 2 + m.r.uniform(-.02, .02), y, alto - .010), (largo / 2 + m.r.uniform(-.02, .02), y, alto - .010), fondo / k - .004, .022, ARRIBA, (.92, .80, .66), segs=2, comba=.003)


@pieza
def cesta(m, c, r, h, dentro, esc=1.0, asas=True, lleno=.05):
    """Cesta de mimbre con su borde trenzado."""
    c = V(c)
    m.torno(c, [(r * .74, 0), (r * .94, h * .55), (r * .99, h)], 14, "soga", por(MIMBRE, m.r.uniform(.88, 1.08)))
    if not malla.BAJO:
        m.torno(c + ARRIBA * h, [(r * .90, -.004), (r * 1.04, -.010), (r * 1.09, .004), (r * 1.0, .014), (r * .88, .004)], 14, "cuerda", por(MIMBRE, .62))
    monton(m, c + ARRIBA * (h - .012), r * .94, lleno, "granos", dentro, esc)
    if asas and not malla.BAJO:
        for sg in (-1, 1):
            asa(m, c + V((sg * r * 1.0, -.030, h)), c + V((sg * r * 1.0, .030, h)), V((sg * .6, 0, .8)), .035, .0055, "cuerda", por(MIMBRE, .6))


@pieza
def pan(m, c, l, giro):
    d, c = V((math.cos(giro), math.sin(giro), 0)), V(c)
    t = por((.98, .60, .30), m.r.uniform(.85, 1.15))
    cuerpo(m, [(c - d * l * .5 + ARRIBA * .012, .006, .006), (c - d * l * .30 + ARRIBA * .024, l * .24, .026), (c + ARRIBA * .028, l * .29, .032), (c + d * l * .30 + ARRIBA * .024, l * .24, .026), (c + d * l * .5 + ARRIBA * .012, .006, .006)],
           8, "lienzo", t)


@pieza
def queso(m, c, r, h, tono=(1.35, 1.08, .58)):
    c = V(c)
    m.torno(c, [(r * .96, 0), (r, h * .3), (r, h * .7), (r * .94, h)], 14, "lienzo", por(tono, .78), fase=0)
    n = 8 if malla.BAJO else 14
    m.cara([c + V((r * .94 * math.cos(2 * math.pi * i / n), r * .94 * math.sin(2 * math.pi * i / n), h)) for i in range(n)], [uvr("lienzo", .17 + .1 * math.cos(2 * math.pi * i / n), .2 + .1 * math.sin(2 * math.pi * i / n)) for i in range(n)], ARRIBA, tono)


@pieza
def genero(m, a, b, r, tono):
    """Una pieza de género enrollada, con la punta suelta que cae adelante."""
    a, b = V(a), V(b)
    m.tubo(a, b, r, r, 9, reg="lienzo", tono=tono, caps=(False, False))
    punta_de_tela(m, a, a - b, r, tono)
    if not malla.BAJO:
        d = (b - a).normalized()
        lado = ARRIBA.cross(d)
        q = [a + d * .012 + lado * r * .72 + ARRIBA * r * .72, b - d * .012 + lado * r * .72 + ARRIBA * r * .72]
        m.cara([q[0], q[1], q[1] + lado * r * .52 - ARRIBA * r * .95, q[0] + lado * r * .52 - ARRIBA * r * .95], [uvr("lienzo", .05, .05), uvr("lienzo", .05, .25), uvr("lienzo", .09, .25), uvr("lienzo", .09, .05)], lado + ARRIBA * .5, por(tono, 1.12))


@pieza
def rollo(m, a, b, r, tono=1.0):
    """Alfombra enrollada, atada en dos partes."""
    a, b = V(a), V(b)
    m.tubo(a, b, r, r, 9, reg="alfombra", tono=tono, caps=(False, False))
    punta_de_tela(m, b, b - a, r, (.72, .54, .36), (.55, 1.5, .5, 1.3))
    if not malla.BAJO:
        for q in (.30, .78):
            nudo(m, a.lerp(b, q), b - a, r * 1.0, 2)


@pieza
def jarra(m, c, r, h, reg="ceramica", tono=1.0, lado=0.0):
    c = V(c)
    vasija(m, c, r, h, JARRA, reg, tono, 12)
    d = V((math.cos(lado), math.sin(lado), 0))
    asa(m, c + d * r * .62 + ARRIBA * h * .92, c + d * r * .96 + ARRIBA * h * .36, d, r * .42, max(.0075, r * .13), "lienzo", por(BARRO, .9))


@pieza
def olla(m, c, r, h, tono=1.0):
    c = V(c)
    vasija(m, c, r, h, OLLA, "cobre", tono, 14)
    asa(m, c + V((-r * .86, 0, h * .9)), c + V((r * .86, 0, h * .9)), ARRIBA, r * .75, .0062, "hierro", 1.2)


@pieza
def cuenco(m, c, r, h, dentro=None, reg="ceramica", tono=1.0):
    vasija(m, c, r, h, CUENCO, reg, tono, 12, boca=dentro is None, sombra=.50)
    if dentro:
        monton(m, V(c) + ARRIBA * (h - .012), r * .95, r * .75, "granos", dentro, .8)


@pieza
def balanza(m, c, alto, brazo, plato, giro=0.0, cae=.12, tripode=False, cargas=()):
    """Balanza de dos platos, colgada de un palo con pie o, la grande, de tres varas. cae = cuánto baja un lado."""
    c = V(c)
    if tripode:
        for i in range(3):
            a = math.radians(giro) + math.pi / 2 + 2 * math.pi * i / 3
            d = V((math.cos(a), math.sin(a), 0))
            m.tubo(c + d * alto * .34 - ARRIBA * .02, c - d * alto * .045 + ARRIBA * (alto + .06), .017, .013, 6, tono=m.r.uniform(.85, 1.05), segs=2, combado=.004)
        nudo(m, c + ARRIBA * (alto - .005), ARRIBA, .030, 4)
        cen = c + ARRIBA * (alto - .13)
        soga(m, c + ARRIBA * (alto - .02), cen, .007, 0)
    else:
        m.torno(c, [(alto * .30, 0), (alto * .28, .014), (alto * .10, .024), (.011, .034)], 10, "cobre", .75)
        m.tubo(c + ARRIBA * .02, c + ARRIBA * alto, .0085, .0075, 6, reg="cobre", tono=.9)
        cen = c + ARRIBA * (alto - .008)
    d = V((math.cos(math.radians(giro)), math.sin(math.radians(giro)), cae)).normalized()
    m.viga(cen - d * brazo, cen + d * brazo, max(.012, brazo * .05), max(.016, brazo * .075), reg="hierro", tono=1.1, bisel=.2)
    for i, sg in enumerate((-1, 1)):
        q = cen + d * brazo * sg * .97
        h = brazo * 1.05
        k = plato * .92
        for j in range(3):
            a = 2 * math.pi * j / 3 + .5
            soga(m, q, q + V((math.cos(a) * k, math.sin(a) * k, -h)), .0062 if tripode else .0060, 0, .95)
        vasija(m, q - ARRIBA * (h + plato * .30), plato, plato * .34, [(.10, 0), (.62, .22), (.90, .66), (1.0, 1.0)], "cobre", 1.15, 12, boca=False)
        n = 7 if malla.BAJO else 12
        m.cara([q - ARRIBA * (h + plato * .10) + V((math.cos(2 * math.pi * j / n), math.sin(2 * math.pi * j / n), 0)) * plato * .84 for j in range(n)], [uvr("cobre", .15 + .1 * math.cos(2 * math.pi * j / n), .12 + .1 * math.sin(2 * math.pi * j / n)) for j in range(n)], ARRIBA, (.75,) * 3)
        if i < len(cargas) and cargas[i]:
            p = q - ARRIBA * (h + plato * .08)
            if cargas[i] == "pesa":
                m.torno(p, [(plato * .38, 0), (plato * .40, plato * .5), (plato * .22, plato * .62), (plato * .12, plato * .8)], 8, "hierro", 1.0)
            else:
                monton(m, p, plato * .80, plato * .62, "granos", cargas[i], .8)


@pieza
def bolsa(m, c, r, h, dentro, tono=(1.02, .84, .62)):
    """Bolsa de arpillera abierta, con el borde vuelto para afuera."""
    c, sem = V(c), m.r.uniform(0, 50)
    pf = [(.80, 0), (1.02, .22), (1.03, .55), (.88, .90), (.96, 1.0), (1.10, .93), (1.08, .80)]
    pf = [pf[i] for i in (0, 2, 4, 6)] if malla.BAJO else pf
    n = 7 if malla.BAJO else 12
    lon = [0.0]
    for a, b in zip(pf, pf[1:]):
        lon.append(lon[-1] + math.hypot((b[0] - a[0]) * r, (b[1] - a[1]) * h))
    ev = min(1, .46 / lon[-1])

    def f(i, j):
        a = 2 * math.pi * (i % n) / n
        k = 1 + .10 * ruido((math.cos(a) * 1.3, math.sin(a) * 1.3, j * .5), 1.4, sem)
        return c + V((math.cos(a) * r * pf[j][0] * k, math.sin(a) * r * pf[j][0] * k, h * pf[j][1])), uvr("lienzo", .02 + .30 * i / n, .02 + (lon[-1] - lon[j]) * ev), por(tono, .80 if j > len(pf) - 3 else 1.0)
    piel(m, f, n, len(pf) - 1)
    monton(m, c + ARRIBA * h * .90, r * .92, r * .42, "granos", dentro)


@pieza
def fardo(m, a, b, r, tono, reg="lienzo", vueltas=2):
    """Bulto atado: cuero o arpillera, con sus sogas."""
    a, b = V(a), V(b)
    q = lambda t, k: (a.lerp(b, t), r * k, r * k * .92)
    cuerpo(m, [q(0, .34), q(.07, .84), q(.30, 1.04), q(.52, .90), q(.76, 1.05), q(.94, .80), q(1, .34)] if not malla.BAJO else [q(0, .4), q(.2, .95), q(.8, .95), q(1, .4)], 11, reg, tono, golpes=.16)
    for i in range(vueltas):
        nudo(m, a.lerp(b, (i + 1) / (vueltas + 1)), b - a, r * 1.0, 1)


@pieza
def jaula(m, w, d, h, con_gallina=True):
    """Jaula de varas con una gallina: se arma en el origen, para usar con en()."""
    for y in (-d / 2, d / 2):
        m.viga((-w / 2 - .01, y, .010), (w / 2 + .01, y, .010), .020, .020, tono=CLARA, bisel=0)
        m.viga((-w / 2 - .01, y, h), (w / 2 + .01, y, h), .017, .017, tono=CLARA, bisel=0)
    for x in (-w / 2, w / 2):
        m.viga((x, -d / 2, .012), (x, d / 2, .012), .018, .018, tono=CLARA, bisel=0, caps=False)
        m.viga((x, -d / 2, h), (x, d / 2, h), .016, .016, tono=CLARA, bisel=0, caps=False)
    m.cara([V((sx * w / 2, sy * d / 2, .012)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("paja", 1, .2), uvr("paja", 1 + w, .2), uvr("paja", 1 + w, .2 + d), uvr("paja", 1, .2 + d)], ARRIBA, (.75, .70, .55))
    kx, ky = (4, 2) if malla.BAJO else (6, 4)
    ba = lambda p, q: m.viga(p, q, .012, .012, tono=por(CLARA, m.r.uniform(.85, 1.15)), bisel=0, caps=False)
    for i in range(kx + 1):
        x = -w / 2 + w * i / kx
        ba((x, -d / 2, .01), (x, -d / 2, h))
        if not malla.BAJO:
            ba((x, d / 2, .01), (x, d / 2, h))
        if 0 < i < kx:
            ba((x, -d / 2, h), (x, d / 2, h))
    for j in range(1, ky):
        y = -d / 2 + d * j / ky
        for sx in (-1, 1):
            ba((sx * w / 2, y, .01), (sx * w / 2, y, h))
    if con_gallina:
        gallina(m, 200)


def gallina(m, giro):
    t = (1.62, 1.55, 1.40)
    with en(m, 0, .005, giro, .016):
        q = [((0, .052, .072), .006, .020), ((0, .030, .062), .024, .030), ((0, -.004, .056), .032, .034), ((0, -.030, .064), .020, .026), ((0, -.040, .094), .012, .013), ((0, -.052, .108), .010, .011), ((0, -.070, .106), .002, .003)]
        cuerpo(m, q if not malla.BAJO else [q[i] for i in (0, 2, 4, 6)], 7, "lienzo", t)
        for s in (1, -1):
            m.cara([V((0, -.040, .118)), V((0, -.058, .118)), V((0, -.050, .134))], [uvr("lienzo", .05, .1)] * 3, (s, 0, 0), (.95, .16, .10))


@pieza
def rueda(m, c, eje, r):
    """Rueda de carro: llanta de madera con su aro de hierro, ocho rayos y la maza."""
    c, eje = V(c), V(eje).normalized()
    a = eje.cross(ARRIBA).normalized()
    b = eje.cross(a)
    G = Matrix((a, b, eje)).transposed()
    e = .017
    m.torno(c, [(r * .80, -e), (r * .97, -e), (r * .97, e), (r * .80, e), (r * .80, -e)], 18, "viga", (1.05, .90, .72), giro=G)
    m.torno(c, [(r * .965, -e * 1.12), (r * 1.03, -e), (r * 1.03, e), (r * .965, e * 1.12)], 18, "hierro", .95, giro=G)
    m.tubo(c - eje * .034, c + eje * .034, r * .14, n=8, tono=(1.0, .85, .7))
    for i in range(6 if malla.BAJO else 8):
        g = 2 * math.pi * i / (6 if malla.BAJO else 8) + .2
        d = a * math.cos(g) + b * math.sin(g)
        m.viga(c + d * r * .12, c + d * r * .83, .015, .019, arriba=eje, bisel=0, caps=False, tono=(1.15, 1.0, .8))


R_CARRO, VARA = .155, .63
CAE_CARRO = math.asin((R_CARRO + .002) / VARA)              # las varas llegan al suelo


@pieza
def carro(m, x, s, giro):
    """Carro de mano con la caja llena, apoyado en sus varas. Va en el lugar del cajón de la derecha del mapa."""
    r, l, w, cae = R_CARRO, .54, .30, CAE_CARRO
    with en(m, x, s, giro):
        for sg in (-1, 1):
            rueda(m, (0, sg * (w / 2 + .050), r), (0, sg, 0), r)
        m.tubo((0, -w / 2 - .075, r), (0, w / 2 + .075, r), .016, n=6, tono=.9)
    with en(m, x, s, giro, r, cae):
        for sg in (-1, 1):
            m.viga((-l / 2 - .02, sg * w * .36, .029), (VARA, sg * w * .42, .018), .030, .034, tono=(1.1, .95, .78), segs=2, combado=.004)
        for q in (-.18, .18):
            m.viga((q, -w / 2, .049), (q, w / 2, .049), .034, .024, tono=.9, bisel=0)
        k = 3 if malla.BAJO else 5
        for i in range(k):
            y = -w / 2 + w * (i + .5) / k
            m.viga((-l / 2, y, .069), (l / 2, y, .069), w / k - .004, .018, reg="tabla", bisel=.1, tono=por(VIEJA, m.r.uniform(.85, 1.2)))
        for sg in (-1, 1):
            for q in (-l / 2 + .03, 0, l / 2 - .03):
                m.viga((q, sg * (w / 2 - .008), .070), (q, sg * (w / 2 + .022), .235), .022, .022, tono=(1.1, .95, .78), arriba=V((1, 0, 0)), bisel=.12)
            for z in (.135, .200):
                m.viga((-l / 2, sg * (w / 2 - .012 + (z - .07) * .17), z), (l / 2, sg * (w / 2 - .012 + (z - .07) * .17), z), .013, .044, reg="tabla", bisel=.1, tono=por(CLARA, m.r.uniform(.7, .95)), caps=not malla.BAJO)
        for q, sx in ((-l / 2, -1), (l / 2, 1)):
            m.viga((q, -w / 2 + .01, .130), (q, w / 2 - .01, .130), .014, .074, reg="tabla", bisel=.1, tono=por(CLARA, .8), caps=False)


@pieza
def carga(m, x, s, giro):
    """Lo que trae el carro: un cajón, dos bolsas y la jaula arriba de todo."""
    with en(m, x, s, giro, R_CARRO, CAE_CARRO):
        with en(m, -.115, 0, 4, .079):
            cajon(m, .25, .25, .17, tapa=True, tono=(.80, .66, .52))
            with en(m, .005, .0, 86, .204):
                jaula(m, .23, .19, .17)
        bolsa(m, V((.125, -.068, .079)), .068, .150, TRIGO)
        bolsa(m, V((.135, .068, .079)), .062, .130, HARINA, (.88, .74, .58))


@pieza
def rollo_de_soga(m, x, s):
    """La soga que sobró, enrollada en la arena: el rollo está en la obra del mapa."""
    c = P(x, s)
    for i, (r, z) in enumerate(((.082, .013), (.060, .014), (.076, .034), (.066, .052))):
        q = c + V((m.r.uniform(-.006, .006), m.r.uniform(-.006, .006), z))
        e = .0125
        m.torno(q, [(r - e, 0), (r, -e * .9), (r + e, 0), (r, e * .9), (r - e, 0)] if not malla.BAJO else [(r + e * 1.2, -e), (r, e), (r - e, .002)], 14, "cuerda", m.r.uniform(.95, 1.12), fase=i)
    soga(m, c + V((.082, .0, .013)), c + V((.215, -.075, .012)), .0115, .0)


@pieza
def mazo(m, x, s):
    """El mazo de clavar las estacas, apoyado al lado de la larga."""
    c = P(x, s)
    d = V((.80, -.60, 0))
    m.tubo(c + ARRIBA * .036, c + d * .21 + ARRIBA * .012, .0105, .009, 6, tono=1.15)
    n = d.cross(ARRIBA)
    m.tubo(c - n * .062 + ARRIBA * .036, c + n * .062 + ARRIBA * .036, .035, .034, 8, tono=.95)
    if not malla.BAJO:
        for k in (-.045, .045):
            nudo(m, c + n * k + ARRIBA * .036, n, .034, 1)


@pieza
def brasero(m, x, s):
    """Brasero de hierro con carbón y dos espetos: el hilo de humo del mercado sale de acá."""
    c = P(x, s)
    for i in range(3):
        a = 2.1 * i + .4
        d = V((math.cos(a), math.sin(a), 0))
        m.viga(c + d * .085, c + d * .055 + ARRIBA * .15, .014, .014, reg="hierro", bisel=0, caps=False, tono=1.0)
    vasija(m, c + ARRIBA * .105, .095, .075, [(.35, 0), (.80, .30), (1.0, .85), (1.04, 1.0)], "hierro", 1.05, 12, boca=False)
    monton(m, c + ARRIBA * .158, .088, .022, "granos", (.20, .15, .13), .9)
    for y in (-.024, .026):
        m.tubo(c + V((-.135, y, .187)), c + V((.135, y + .012, .187)), .0062, .0062, 4, reg="hierro", tono=1.4, caps=(False, False))
        for k in range(3 if malla.BAJO else 5):
            m.bloque(c + V((-.066 + (.066 if malla.BAJO else .033) * k, y + .006, .189)), (.027, .026, .024), "lienzo", .006, k * .7, tono=por((.70, .36, .22), m.r.uniform(.8, 1.2)))
    return c + ARRIBA * .20


# ---------- el puesto de comida, bajo la vela ----------
MESA_A, MESA_B = (-.80, -.865, -17.0), (.70, -.835, 13.0)          # x, s y giro


@pieza
def puesto_comida(m):
    with en(m, *MESA_A):
        mesa(m, .88, .34, .31)
        pano(m, (-.06, -.172, .312), (1, 0, 0), .62, .235, (0, -1, 0), "alfombra", 1.05, .010, acostado=True, entero=True)
        z = .3125
        for x, r, que, e in ((-.362, .067, AZAFRAN, 1.7), (-.207, .068, CANELA, 1.7), (-.052, .067, ACEITUNA, .9)):
            cesta(m, (x, -.090, z), r, .042, que, e, asas=False, lleno=.052)
        cesta(m, (-.31, .080, z), .098, .085, MANZANA, .55, lleno=.060)
        for i, (x, y, k) in enumerate(((-.135, .085, 0), (-.120, .092, 1), (-.130, .080, 2))):
            queso(m, (x, y, z + .046 * k), .080 - .008 * k, .045)
        for i, (x, y, k, g) in enumerate(((.075, -.105, 0, .3), (.085, -.030, 0, .1), (.080, -.068, 1, .25), (.190, -.095, 0, -.2))):
            pan(m, (x, y, z + .046 * k), .125, g)
        jarra(m, (.055, .090, z), .050, .125, lado=.6)
        jarra(m, (.175, .085, z), .056, .150, "lienzo", BARRO, 2.4)
        cuenco(m, (.330, -.085, z), .066, .045, DATIL)
        cesta(m, (.330, .070, z), .078, .070, TRIGO, 1.7, lleno=.045)


@pieza
def puesto_oficios(m):
    with en(m, *MESA_B):
        mesa(m, .90, .32, .31)
        pano(m, (.03, -.162, .312), (1, 0, 0), .76, .235, (0, -1, 0), "lienzo", (.66, .44, .30), .021, nu=6 if malla.BAJO else 22, nv=2 if malla.BAJO else 5)
        z = .3125
        for i, (x, k, t) in enumerate(((-.405, 0, (.50, .60, .78)), (-.333, 0, (1.02, .74, .38)), (-.261, 0, (1.20, 1.14, 1.0)), (-.369, 1, (.62, .68, .42)), (-.297, 1, (.62, .40, .28)))):
            g = m.r.uniform(-.012, .012)
            genero(m, (x + g, -.135, z + .036 + .062 * k), (x - g, .125, z + .036 + .062 * k), .036, t)
        jarra(m, (-.160, -.090, z), .050, .130, lado=2.8)
        cuenco(m, (-.140, .070, z), .078, .055)
        cuenco(m, (-.140, .070, z + .030), .074, .052)
        balanza(m, (.020, -.010, z), .225, .125, .054, 6, -.14, cargas=("pesa", AZAFRAN))
        olla(m, (.215, -.070, z), .064, .090)
        olla(m, (.205, .080, z), .078, .115, .92)
        jarra(m, (.345, -.085, z), .046, .115, "cobre", 1.0, .4)
        vasija(m, (.350, .060, z), .056, .175, TINAJA, "ceramica", (1.0, .95, .88), 12)


@pieza
def entre_puestos(m):
    """Las alfombras paradas en su cesto y dos bolsas abiertas, entre un puesto y el otro."""
    c = P(.005, -.865)
    m.torno(c, [(.095, 0), (.118, .10), (.125, .19)], 14, "soga", por(MIMBRE, .95))
    m.torno(c + ARRIBA * .19, [(.112, -.004), (.130, -.008), (.136, .004), (.125, .014), (.110, .004)], 14, "cuerda", por(MIMBRE, .62))
    m.cara([c + V((.118 * math.cos(i * math.pi / 5), .118 * math.sin(i * math.pi / 5), .15)) for i in range(10)], [uvr("hueco", .1, .05)] * 10, ARRIBA)
    for x, y, dx, dy, l, r, t in ((-.050, .035, -.09, .05, .58, .046, (1.55, 1.42, 1.20)), (.050, .040, .08, .05, .64, .044, (1.25, 1.32, 1.42)), (.010, -.050, .00, -.09, .50, .047, (1.65, 1.40, 1.05))):
        rollo(m, c + V((x, y, .02)), c + V((x + dx, y + dy, l)), r, t)
    bolsa(m, P(.205, -.660), .082, .165, HARINA)
    bolsa(m, P(-.205, -.745), .076, .150, DATIL, (.86, .70, .52))


@pieza
def tendal(m):
    """La vara del fondo, entre los dos toldos, con un tapiz doblado encima."""
    a, b = en_palo("gancho", .88) + P(0, .05), P(-.30, -1.13, .85)
    O.poste(m, P(-.30, -1.16, -.04), P(-.30, -1.16, .90), .022, tono=.9, n=6)
    m.tubo(a + V((.05, 0, 0)), b - V((.05, 0, 0)), .016, .015, 6, tono=1.05)
    nudo(m, a, b - a, .017, 3)
    nudo(m, b, b - a, .017, 3)


# ---------- las variantes ----------
# Todos los mercados eran la misma copia, y las máquinas hacen tres juntos. Los toldos, los puestos y los palos no cambian: son lo que se reconoce. Lo que
# cambia de lugar, o no está, son estas tres cosas, cada una en su nodo. Lo hace guiones/variantes3d.gd, según el casillero: dos pegados salen distintos.
SUELTOS = {"camello": (1.03, 1.300, 187), "carro": (1.255, .47, -86), "toneles": (-.96, 1.21, 0)}      # este, sur y giro, en la primera variante: la del mapa
VARIANTES = [SUELTOS,
             {"camello": (-1.09, 1.300, -6), "toneles": (1.23, 1.08, 90)},              # el camello del otro lado, y el carro se fue
             {"carro": (1.12, 1.345, 184), "toneles": (-1.05, 1.25, 210)},              # sin camello: el carro, adelante
             {"carro": (-.97, 1.345, 172), "toneles": (1.23, 1.08, 90)}]                # al revés que en el mapa


def anotar_variantes(escena):
    """Pasa la tabla a la escena, con las medidas de Godot: nodo -> (este, sur, cuánto se lo gira)."""
    f = taller.RAIZ / "frente3d/escenas" / escena
    filas = ", ".join("{" + ", ".join(f'"{n}": Vector3({x:.3f}, {s:.3f}, {(g - SUELTOS[n][2] + 180) % 360 - 180:.1f})' for n, (x, s, g) in v.items()) + "}" for v in VARIANTES)
    t, k = re.subn(r"(?m)^variantes = .*$", lambda _: f"variantes = Array[Dictionary]([{filas}])", f.read_text())
    assert k == 1, f"en {escena} no está variantes"
    f.write_text(t)


def revisar_variantes(m, sueltos):
    """Que en cada variante lo suelto quede adentro de la huella, no pise la plaza de la mercadería ni se meta en lo demás."""
    fijo = BVHTree.FromPolygons(m.P, m.T)
    for i, v in enumerate(VARIANTES):
        puestos = [("lo fijo", fijo)]
        for n, (x, s, giro) in v.items():
            M = Matrix.Translation((x, -s, 0)) @ Matrix.Rotation(math.radians(giro - SUELTOS[n][2]), 4, 'Z')
            q = Malla()
            q.P, q.T = [M @ p for p in sueltos[n].P], sueltos[n].T
            sale = max(max(abs(p.x), abs(p.y)) for p in q.P) - 1.5
            assert sale < .125, f"variante {i}: {n} se sale {sale:.3f} de la huella"
            plaza.revisar(q, plaza.DEL_MERCADO)
            arbol = BVHTree.FromPolygons(q.P, q.T)
            for otro, a in puestos:
                pisa = arbol.overlap(a)
                assert not pisa, f"variante {i}: {n} se mete en {otro}, cerca de {tuple(round(e, 2) for e in q.P[q.T[pisa[0][0]][0]])}"
            puestos.append((n, arbol))


# ---------- armar ----------
# Para la obra y el derrumbe (JUNTAS, en docs/obra-y-derrumbe.md): las funciones que arman una sola cosa, aunque tenga varias partes
ENTERAS = ("pano_cosido", "ribete", "remiendos", "collar", "gancho", "estaca", "nudo", "pano", "tonel", "pez", "cajon", "tinaja", "anfora", "cesta", "pan", "queso", "genero", "rollo", "jarra", "olla", "cuenco",
           "balanza", "bolsa", "fardo", "jaula", "rueda", "rollo_de_soga", "mazo", "brasero")


def armar():
    m = Malla(1220)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    toldo_vela(m)
    ribete_vela(m); van("vela")
    toldo_punta(m)
    ribete_punta(m)
    remiendos(m)
    collar(m); van("punta")
    for cual in PALOS:
        palo(m, cual)
    gancho(m)
    tirante(m); van("palos")
    sogas(m); van("sogas")
    puesto_comida(m); van("comida")
    puesto_oficios(m); van("oficios")
    entre_puestos(m)
    tendal(m); van("entre puestos")
    for x, s, r, h, que in ((1.275, -.015, .200, .345, HARINA), (-1.33, .425, .175, .350, None)):
        tonel(m, x, s, r, h, que)
    van("toneles")
    with en(m, -.965, .615, -14):
        cajon(m, .34, .34, .27, dentro="piedras")
    van("cajon")
    alfombra_suelo(m, -1.265, -.10, .56, .27, -62)
    tinaja(m, -1.275, -.255, .122, .48)
    tinaja(m, -1.33, .070, .110, .42, (1.0, .93, .84))
    anfora(m, -.875, -.455, .092, .27); van("tinajas")
    balanza(m, P(-1.0, .175), .60, .190, .088, 4, .10, tripode=True, cargas=(MANZANA, "pesa")); van("balanza")
    rollo_de_soga(m, -.25, 1.40)
    mazo(m, .66, 1.09)
    brasero(m, 1.17, -.41); van("soga, mazo y brasero")
    # lo que cambia de lugar de un mercado a otro: cada cosa en su nodo, armada en el origen y girada como en la primera variante
    # (el camello es la caravana del mapa, echada: va con su material, y lo suma camello())
    sueltos = {n: Malla(1223 + i) for i, n in enumerate(SUELTOS) if n != "camello"}
    carro(sueltos["carro"], 0, 0, SUELTOS["carro"][2])
    carga(sueltos["carro"], 0, 0, SUELTOS["carro"][2])
    with en(sueltos["toneles"], 0, 0, SUELTOS["toneles"][2]):
        for x, s, r, h, que in ((-.305, -.190, .200, .345, "peces"), (.340, .025, .190, .325, TRIGO), (-.040, .175, .200, .335, "agua")):
            tonel(sueltos["toneles"], x, s, r, h, que)
    print("  " + ", ".join([*cuenta, *(f"{n} {q.tris}" for n, q in sueltos.items())]), flush=True)
    for q in (m, *sueltos.values()):
        O.cerrar(q, SEM, .012)
    plaza.revisar(m, plaza.DEL_MERCADO)
    revisar_variantes(m, {"camello": camello_echado.Bulto("lejos" if malla.BAJO else "juego", SUELTOS["camello"][2]), **sueltos})
    return {"mercado": m, **sueltos}


def camello(nivel):
    x, s, giro = SUELTOS["camello"]
    camello_echado.poner("camello", nivel, (x, -s), giro)


# ---------- lo que mueve el viento ----------
VIENTO = '''[gd_resource type="ShaderMaterial" load_steps=5 format=3]

[ext_resource type="Shader" path="res://arte/normandos/viento.gdshader" id="1"]
[ext_resource type="Texture2D" path="res://arte/normandos/normando_color.webp" id="2"]
[ext_resource type="Texture2D" path="res://arte/normandos/normando_normal.webp" id="3"]
[ext_resource type="Texture2D" path="res://arte/normandos/normando_orm.webp" id="4"]

[resource]
shader = ExtResource("1")
shader_parameter/atlas_color = ExtResource("2")
shader_parameter/atlas_normal = ExtResource("3")
shader_parameter/atlas_orm = ExtResource("4")
shader_parameter/velocidad = 2.4
shader_parameter/amplitud = 0.042
'''


def torcido(p):
    """Dónde queda un punto después de O.cerrar(): lo que va aparte tiene que seguir agarrado."""
    q = Malla()
    q.P = [V(p)]
    q.deformar(.012, 1.5, SEM, .5)
    return q.P[0]


def marco(o, abajo, n):
    """El lugar de una tela que cuelga: el sombreador la deja quieta en x = 0 y la mueve, cada vez más, hacia +X. Acá +X es para abajo e Y para dónde mira."""
    x = V(abajo).normalized()
    y = (V(n) - x * V(n).dot(x)).normalized()
    z = x.cross(y)
    return Matrix.Translation(o) @ Matrix((x, y, z)).transposed().to_4x4()


def suelta(nombre, M, caras):
    """caras = [(f(i, j) -> (punto en el mundo, uv, tono), nu, nv)]: cada una con su revés."""
    m, Mi = Malla(3), M.inverted()
    n = M.to_3x3() @ V((0, 1, 0))
    for f, nu, nv in caras:
        for sg, k in ((1, 1.0), (-1, .62)):
            m.grilla(lambda i, j: (Mi @ (V(f(i, j)[0]) + n * (.003 * sg)), f(i, j)[1], por(f(i, j)[2], k)), nu, nv, hacia=(0, sg, 0))
    m.A = [.92] * len(m.P)
    m.objeto(nombre, "mercado_viento").matrix_world = M


def al_viento():
    """El volado del frente de la vela, las dos telas del tendal, la pieza de género que cuelga del segundo toldo y el banderín del palo."""
    r = random.Random(1229)
    # el volado: la tela que sobra, con el borde en ondas y su ribete crudo
    n, a, b = 18, torcido(sup_a(0, 1)), torcido(sup_a(1, 1))
    e = (b - a).normalized()
    ab = (-ARRIBA - e * e.dot(-ARRIBA)).normalized()
    pts = [torcido(sup_a(.012 + .976 * i / n, 1.0)) - ARRIBA * .004 for i in range(n + 1)]
    lar = [.092 + .022 * abs(math.sin(i * math.pi / 3)) for i in range(n + 1)]
    q = lambda i, z: pts[i] + ab * lar[i] * z + V((0, -.010 - .012 * z * math.sin(i * 1.7), 0))
    franja = lambda z0, z1, reg, t, v0, nz: (lambda i, j: (q(i, z0 + (z1 - z0) * j / nz), uvr(reg, .1 + .1 * j / nz, v0 + .60 * i / n), terna(t)), n, nz)
    # el origen va un poco más arriba que la tela: es corta, y el sombreador recién mueve a partir de ahí
    suelta("volado", marco(max(pts, key=lambda p: p.dot(ab)) - ab * .13, ab, V((0, -1, 0))), [franja(0, .74, "manto", .92, .05, 2), franja(.74, 1, "lona", .95, .05, 1)])
    # las telas: tres géneros teñidos, apagados
    telas = [("genero_1", en_palo("gancho", .88).lerp(P(-.30, -1.13, .85), .36), .185, .52, "alfombra", (1.35, 1.25, 1.10), P(-.52, -.05)), ("genero_2", en_palo("gancho", .88).lerp(P(-.30, -1.13, .85), .74), .150, .44, "lienzo", (1.18, .84, .46), P(-.52, -.05))]
    for nombre, o, w, h, reg, t, d in telas:
        o, d = torcido(o - P(0, 0, .018)), V((d.x, d.y, 0)).normalized()
        n_ = V((-d.y, d.x, 0))
        n_ = n_ if n_.y < 0 else -n_
        fa, lw, lh = r.uniform(0, 6), REG[reg][2] / PX - .012, REG[reg][3] / PX - .012

        def f(i, j, w=w, h=h, o=o, d=d, n_=n_, fa=fa, lw=lw, lh=lh, reg=reg, t=t):
            s, z = i / (6 if reg == "alfombra" else 8), j / (7 if reg == "alfombra" else 5)
            tapiz = reg == "alfombra"                       # el tapiz entra entero; el género, a escala y con pliegues
            pl = (.008 if tapiz else .016) * math.sin(fa + s * (9 if tapiz else 15)) * (.3 + z)
            return o + d * w * (s - .5) * (1 if tapiz else 1 - .10 * z) - ARRIBA * h * z + n_ * (.020 + pl), uvr(reg, .006 + min(lw, 9 if tapiz else h) * z, .006 + (lh * s if tapiz else .10 + w * 1.15 * s)), por(t, 1 + 9 * pl)
        suelta(nombre, marco(o + n_ * .020, -ARRIBA, n_), [(f, 8 if reg == "lienzo" else 6, 7 if reg == "alfombra" else 5)])
    # el banderín de la punta: si el mercado no es de nadie, el juego lo esconde
    o = torcido(PALOS["punta"][1] - ARRIBA * .035)
    L, H = .34, .15

    def g(i, j):
        s, z = i / 8, j / 2
        return o + V((.036 + L * s, 0, H * (.5 - z) * (1 - .86 * s) - .05)), uvr("manto", .4 + L * s, .30 + H * z), (1, 1, 1)
    suelta("bandera_punta", Matrix.Translation(o + V((.036, 0, -.05))), [(g, 8, 2)])


# ---------- los seis bultos ----------
# Van a 0,17 uno del otro y girados de cualquier manera: ninguno pasa de 0,085 del centro. En la mina y la fábrica se apilan de a tres: arriba terminan
# todos justo en ALTO y con dónde apoyar. No llevan mapa propio ni color de reino: los dibuja un MultiMesh.
ALTO, RADIO = .21, .084


@pieza
def b_arcilla(m):
    """Arcilla cruda: panes cortados y todavía húmedos, anaranjados, apilados de a pares cruzados."""
    T = (1.00, .47, .26)
    for i, k in enumerate((.80, 1.0, 1.12, .88, .95, 1.22)):
        z, sg, g = .0345 + .070 * (i // 2), (i % 2) * 2 - 1, math.pi / 2 * (i // 2) + m.r.uniform(-.10, .10)
        q = V((.0285 * sg * math.cos(g), .0285 * sg * math.sin(g), z))
        m.bloque(q, (.053, .108 - .008 * (i // 2), .067), "piedra", .013, g, tono=por(T, k), jit=.0035, sin=("z-",), desgaste=1.10)


def _mineral(m, tonos, z, r, semilla):
    for i, (x, y, dz, k) in enumerate(((-.030, -.026, 0, 1), (.034, -.018, .004, .95), (.002, .036, 0, 1.0), (-.002, -.002, .034, .92))):
        terron(m, (x * r / .062, y * r / .062, z + dz), r * .58 * k, tonos[i], "roca", .9)


@pieza
def b_cobre(m):
    """Mineral de cobre: piedra parda con verde, en una cesta redonda."""
    m.torno((0, 0, 0), [(.060, 0), (.080, .070), (.083, .118)], 9, "soga", por(MIMBRE, 1.05))
    m.torno((0, 0, .118), [(.083, 0), (.066, .004), (.060, -.03)], 9, "soga", por(MIMBRE, .75))
    _mineral(m, ((.34, .74, .44), (.66, .44, .29), (.58, .38, .25), (.40, .86, .50)), .130, .070, 2)


@pieza
def b_hierro(m):
    """Mineral de hierro: piedra gris oscura con óxido, en un cajón cuadrado."""
    w = .112
    for o, dr, L in O.lados(w - .010, w - .010):
        n = dr.cross(ARRIBA)
        for z in (.030, .086):
            m.viga(o - dr * .004 + ARRIBA * z, o + dr * (L + .004) + ARRIBA * z, .012, .050, reg="tabla", bisel=0, tono=por(CLARA, m.r.uniform(.72, 1.0)), caps=False, oculta=-n)
        m.cara([o + ARRIBA * .111, o + dr * L + ARRIBA * .111, o + dr * L - n * .014 + ARRIBA * .111, o - n * .014 + ARRIBA * .111], [uvr("tabla", .1, .01), uvr("tabla", .2, .01), uvr("tabla", .2, .024), uvr("tabla", .1, .024)], ARRIBA, CLARA)
    _mineral(m, ((.50, .52, .58), (.78, .44, .28), (.42, .44, .50), (.56, .58, .64)), .130, .066, 3)


@pieza
def b_loza(m):
    """Loza: un cántaro crema con su guarda pintada."""
    m.torno((0, 0, 0), [(r * .082, h * ALTO) for r, h in ((.58, 0), (.90, .22), (1.0, .46), (.80, .70), (.50, .84), (.66, 1.0))], 10, "ceramica", (1.18, 1.14, 1.06))
    m.torno((0, 0, ALTO), [(.054, 0), (.038, -.002), (.030, -.05)], 10, "lienzo", (.50, .30, .20))


@pieza
def b_cobre_trabajado(m):
    """Cobre trabajado: la urna batida y brillante del dibujo, de cintura fina y boca abierta. El pie de la de arriba se apoya en el labio de la de abajo."""
    m.torno((0, 0, 0), [(.056, 0), (.046, .014), (.072, .046), (.083, .088), (.066, .132), (.047, .156), (.055, .182), (.074, ALTO)], 10, "cobre", (1.46, 1.30, 1.18))
    m.torno((0, 0, ALTO), [(.074, 0), (.052, -.001), (.034, -.052)], 10, "cobre", (.98, .82, .72))


@pieza
def b_hierro_trabajado(m):
    """Hierro trabajado: barras de forja paradas, atadas con dos sogas. Oscuras, con el corte claro arriba: ni piedra ni cobre."""
    k = 0
    for y, xs in ((-.038, (-.021, .021)), (0, (-.043, 0, .043)), (.038, (-.021, .021))):
        for x in xs:
            h = ALTO if k in (3, 0, 6) else ALTO - m.r.uniform(.010, .036)
            t = por((.56, .55, .57), m.r.uniform(.70, 1.25))
            m.viga((x, y, 0), (x, y, h), .036, .036, arriba=V((math.cos(k), math.sin(k), 0)), reg="acero", bisel=0, tono=t, caps=False)
            a, b = V((math.cos(k), math.sin(k), 0)), V((-math.sin(k), math.cos(k), 0))
            m.cara([V((x, y, h)) + a * .018 * p + b * .018 * q for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("acero", .5, .19 + .01 * q) for q in (0, 1, 1, 0)], ARRIBA, (1.20, 1.22, 1.28))
            k += 1
    for z in (.050, .135):
        m.torno((0, 0, z), [(.066, 0), (.0725, .009), (.066, .018)], 9, "cuerda", 1.1)


BULTOS = {"bulto1": b_arcilla, "bulto2": b_cobre, "bulto3": b_hierro, "bulto11": b_loza, "bulto12": b_cobre_trabajado, "bulto13": b_hierro_trabajado}


def bultos():
    """mercaderia.glb: un nodo por bulto, con el origen en el centro de su base."""
    limpiar()
    malla.BAJO = False
    for i, (nombre, hacer) in enumerate(BULTOS.items()):
        m = Malla(1225)
        hacer(m)
        # que termine justo en ALTO y no pase de RADIO
        k, r = ALTO / max(p.z for p in m.P), max(math.hypot(p.x, p.y) for p in m.P)
        q = min(1, RADIO / r)
        m.P = [V((p.x * q, p.y * q, max(0, p.z) * k)) for p in m.P]
        m.hornear(24, .5, suciedad=.35, sem=i)
        m.A = [max(a, .45) for a in m.A] if hasattr(m, "A") else [1.0] * len(m.P)
        m.objeto(nombre, "normando").location = (i * .4, 0, 0)
        print(f"  {nombre:9} {m.tris:4} triángulos, alto {max(p.z for p in m.P):.3f}, radio {max(math.hypot(p.x, p.y) for p in m.P):.3f} (achicado a {q:.2f}, estirado {k:.2f})", flush=True)
        assert m.tris <= 200, nombre
    exportar(taller.COMUNES / "mercaderia.glb")


if __name__ == "__main__":
    (taller.COMUNES / "mercado_viento.tres").write_text(VIENTO)
    import mercado_obra
    taller.sacar("mercado", armar, (1024, 1024), SEM, salida=taller.COMUNES, extras=lambda: (al_viento(), camello("juego")), extras_lejos=lambda: camello("lejos"),
                 lugares={n: (x, -s) for n, (x, s, _) in SUELTOS.items()}, obras=taller.con_obra({"mercado": mercado_obra}, sys.modules[__name__], O, plaza))
    anotar_variantes("edificios/edificio4.tscn")
    bultos()
