"""La mina maya, de 3x3 casilleros: el cerro, la vía y los lugares del neutro (arte/edificios/mina.py), hechos por la gente de la sede y del fuerte.

La boca es la del monstruo de la montaña, como en Chicanná: una portada de piedra con arco falso, los colmillos colgando, el mascarón arriba y la greca del
color del reino; detrás, el techo de palma de la galería. La entrada chica es una casita estucada con su techo de palma y su olla. El cartel lleva la
insignia del pueblo bajo un tejadillo de palma, con collares de plumas. El cerro es de caliza clara y al lado de la boca lo sostiene un talud de lajas.
S(este, sur, alto), como en la ficha. Semilla 2600. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import importlib.util
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
sys.path.insert(1, str(pathlib.Path(__file__).parent / "modulos"))
import edif as E  # noqa: E402
import fuerte as F  # noqa: E402  antes que el neutro, que pone adelante la carpeta normanda, con otro fuerte.py
import malla  # noqa: E402
import numpy as np  # noqa: E402
import obra as O  # noqa: E402
import objetos as ob  # noqa: E402
import partes as Y  # noqa: E402
import taller  # noqa: E402
from malla import ARRIBA, Malla, V, alto_reg, ancho_reg, pieza, por, uvr  # noqa: E402

_e = importlib.util.spec_from_file_location("mina_neutra", taller.RAIZ / "arte/edificios/mina.py")
N = importlib.util.module_from_spec(_e)
sys.modules["mina_neutra"] = N
_e.loader.exec_module(N)
S = N.S

CALIZA, PARDA = F.CALIZA, F.PARDA
# ---------- el cerro: la misma forma, de caliza ----------
_TONOS = {N.CLARA: (1.16, 1.08, .90), N.MEDIA: (.90, .83, .68), N.PIZARRA: (.33, .34, .27), N.OCRE: (1.08, .94, .68)}
N.CAPAS = [(s, _TONOS.get(t), d) for s, t, d in N.CAPAS]
_huecos = N._huecos


def huecos(P):
    """Lo que el neutro deja libre y, además, el lugar de la galería de palma y el de la casita."""
    c, e, n, w = N._boca()
    q = P - np.array(c)
    u, v = q @ np.array(e), q @ np.array(n)
    x, sur, z = P[..., 0], -P[..., 1], P[..., 2]
    return np.min([_huecos(P), np.max([np.abs(u) - .60, z - 1.46, -v - .72, v - 1.0], axis=0), np.max([np.abs(x + 1.24) - .33, -.30 - sur, sur - 1.0, z - 1.02], axis=0)], axis=0)


N._huecos = huecos


def en_boca():
    """La boca como si mirara al sur, con el medio en el origen: x a lo ancho, -y hacia afuera."""
    c, e, n, w = N._boca()
    return ob.en(c.x, c.y, math.degrees(math.atan2(e.y, e.x)))


def en_cartel():
    a, b = N.CARTEL
    d = b - a
    c = (a + b) / 2
    return ob.en(c.x, c.y, math.degrees(math.atan2(d.y, d.x))), d.length


# ---------- la boca ----------
ANCHO, LUZ, FRENTE, FONDO = 1.02, .275, -.06, .15
HOMBRO, CIERRE, TOPE = .56, .88, .925


@pieza
def boca(m):
    """La portada: cada hilada avanza sobre la de abajo hasta cerrar el arco; en el filo, los colmillos del monstruo."""
    M, m.M = m.M, m.M @ en_boca()
    k = 3 if malla.BAJO else 5
    paso = (CIERRE - HOMBRO) / k
    hil = [(-.03, HOMBRO, LUZ)] + [(HOMBRO + paso * i, HOMBRO + paso * (i + 1), LUZ - (LUZ - .05) * (i + 1) / k) for i in range(k)] + [(CIERRE, TOPE, 0.0)]
    tono = por(CALIZA, 1.08)
    for z0, z1, l in hil:
        t = por(tono, m.r.uniform(.95, 1.05))
        for s in (-1, 1):
            a, b = s * l, s * ANCHO / 2
            uv = lambda c: uvr("sillar", 3.2 + c.x, .03 + (.95 - c.z) * .9)
            for y, d in ((FRENTE, -1), (FONDO, 1)):
                q = [V((a, y, z0)), V((b, y, z0)), V((b, y, z1)), V((a, y, z1))]
                m.cara(q, [uv(c) for c in q], (0, d, 0), t if d < 0 else por(t, .55))
            q = [V((b, FRENTE, z0)), V((b, FONDO, z0)), V((b, FONDO, z1)), V((b, FRENTE, z1))]
            m.cara(q, [uvr("sillar", 1 + c.y, .03 + (.95 - c.z) * .9) for c in q], (s, 0, 0), t)
            if l:
                q = [V((a, FRENTE, z0)), V((a, FONDO, z0)), V((a, FONDO, z1)), V((a, FRENTE, z1))]
                m.cara(q, [uvr("sillar", 1 + c.y, .03 + (.95 - c.z) * .9) for c in q], (-s, 0, 0), por(t, .72))
            f = s * min(ANCHO / 2, l + .10)
            q = [V((a, FRENTE, z0)), V((a, FONDO, z0)), V((f, FONDO, z0)), V((f, FRENTE, z0))]
            m.cara(q, [uvr("sillar", .5 + c.y, .2 + abs(c.x)) for c in q], -ARRIBA, por(t, .5))
    n = 2 if malla.BAJO else 4                                  # las piedras labradas de las jambas y del arco
    filo = [(LUZ, HOMBRO * i / n, HOMBRO * (i + 1) / n) for i in range(n)] + [(l, z0, z1) for z0, z1, l in hil[1:-1]]
    for i, (l, z0, z1) in enumerate(filo):
        for s in (-1, 1):
            an = (.125 if (i + s) % 2 else .092) + m.r.uniform(-.008, .008)
            m.bloque((s * (l + an / 2 - .004), FRENTE + .012, (z0 + z1) / 2), (an, .056, (z1 - z0) * .95), "sillar", .010, jit=.004, tono=por(tono, m.r.uniform(.92, 1.10)), sin=("y+",))
    m.M = M


@pieza
def colmillos(m):
    M, m.M = m.M, m.M @ en_boca()
    k = 3 if malla.BAJO else 5
    for s in (-1, 1):
        for i, h in ((1, .13), (2, .17)) if malla.BAJO else ((1, .10), (2, .17), (3, .13)):
            l = LUZ - (LUZ - .05) * i / k
            z = HOMBRO + (CIERRE - HOMBRO) * i / k
            p = V((s * (l + .022), FRENTE - .020, z + .020))
            m.torno(p, [(.001, -h * 1.25), (.030, -h * .6), (.042, 0)], 7, "lienzo", (1.30, 1.22, 1.02))
    m.M = M


def mascaron(m):
    """El monstruo de la montaña, de bulto sobre la greca: la nariz, los ojos y las cejas salen."""
    w, h, z0, y = .150, .280, TOPE - .045, FRENTE - .052
    f = lambda u, v, e=0.0: V((u * w, y - e, z0 + h * v))
    uv = lambda u, v: uvr("mascaron", .012 + (ancho_reg("mascaron") - .024) * (u + 1) / 2, .012 + (alto_reg("mascaron") - .024) * (1 - v))
    e4 = ((-1, 0), (1, 0), (1, 1), (-1, 1))
    m.cara([f(*q) for q in e4], [uv(*q) for q in e4], (0, -1, 0), (1.16, 1.16, 1.16))
    for (a, b), d in zip(zip(e4, e4[1:] + e4[:1]), ((0, 0, -1), (1, 0, 0), (0, 0, 1), (-1, 0, 0))):
        p, q = f(*a), f(*b)
        m.cara([p, q, V((q.x, FRENTE + .02, q.z)), V((p.x, FRENTE + .02, p.z))], [uvr("sillar", *c) for c in ((.1, .1), (.35, .1), (.35, .16), (.1, .16))], d, por(CALIZA, 1.0))
    for s in (-1, 1) if not malla.BAJO else ():
        m.cara([f(0, .72, .012), f(s * .10, .72, .002), f(s * .19, .36, .004), f(0, .36, .060)], [uv(0, .72), uv(s * .08, .72), uv(s * .17, .36), uv(0, .36)], (s * .5, -1, 0), (1.2, 1.2, 1.2))
    if not malla.BAJO:
        m.cara([f(-.19, .36, .004), f(0, .36, .060), f(.19, .36, .004)], [uv(-.1, .37), uv(0, .39), uv(.1, .37)], (0, 0, -1), (.7, .7, .7))


@pieza
def chapa_reino(m):
    """Arriba del arco: la cornisa del color del reino, la greca, el mascarón de la montaña y el remate escalonado. Devuelve dónde arde el incensario."""
    M, m.M = m.M, m.M @ en_boca()
    cy, g = (FRENTE + FONDO) / 2, (FONDO - FRENTE) / 2
    F.losa(m, F._rect(0, cy, ANCHO / 2 + .028, g + .028), TOPE, .050, "cenefa", 1.0, por(CALIZA, 1.1))
    r = F._rect(0, cy, ANCHO / 2 - .012, g - .006)
    F.faja(m, r, r, TOPE + .050, TOPE + .185, "greca", 1.08)
    z = TOPE + .185
    F.losa(m, F._rect(0, cy, ANCHO / 2 + .022, g + .022), z, .040, "sillar", por(CALIZA, 1.12), por(CALIZA, 1.1))
    z += .040
    for an, h, k in ((.44, .070, 3), (.22, .070, 1)):
        for i in range(k):
            m.bloque((an * ((i + .5) / k - .5), cy, z + h / 2), (an / k * .98, .11, h), "sillar", .012, m.r.uniform(-.02, .02), tono=por(CALIZA, m.r.uniform(.94, 1.10)), sin=("z-",), jit=.005)
        z += h
    mascaron(m)
    for x in (-.36, .34):
        m.mancha(V((x, FRENTE, TOPE)), "chorro", .08, .5, .8)
    llama = m.M @ F.incensario(m, (.395, cy, TOPE + .225))
    m.M = M
    return llama


@pieza
def socavon(m):
    """Lo de adentro: las paredes y el techo del túnel, oscuros, y dos marcos de palos."""
    M, m.M = m.M, m.M @ en_boca()
    x, y0, y1, h = .325, FONDO - .02, .985, .93
    roca = lambda q, a: [uvr("roca", .2 + c.y * .6, .05 + (c.z if a else c.x + .4) * .5) for c in q]
    for s in (-1, 1):
        q = [V((s * x, y0, -.03)), V((s * x, y1, -.03)), V((s * x, y1, h)), V((s * x, y0, h))]
        m.cara(q, roca(q, 1), (-s, 0, 0), [(.42, .37, .30), (.12, .11, .10), (.12, .11, .10), (.42, .37, .30)])
    q = [V((-x, y0, h)), V((x, y0, h)), V((x, y1, h)), V((-x, y1, h))]
    m.cara(q, roca(q, 0), -ARRIBA, (.2, .18, .15))
    m.cara([V((-x, y1, -.03)), V((x, y1, -.03)), V((x, y1, h)), V((-x, y1, h))], [uvr("hueco", .1, .05)] * 4, (0, -1, 0), (.6, .6, .6))
    for y in (.36, .66):
        for s in (-1, 1):
            m.tubo((s * .285, y, -.03), (s * .270, y, .84), .034, .030, 7, tono=por(Y.PALO, .8), caps=(False, False))
        m.tubo((-.32, y, .86), (.32, y, .86), .036, .034, 7, tono=por(Y.PALO, .8))
    m.M = M


@pieza
def costados_boca(m):
    """Los costados de la galería, de lajas en talud, hasta la roca."""
    M, m.M = m.M, m.M @ en_boca()
    for s in (-1, 1):
        x = s * (ANCHO / 2 - .045)
        q = [V((x + s * .04, FONDO - .02, -.03)), V((x + s * .04, .74, -.03)), V((x, .74, 1.02)), V((x, FONDO - .02, 1.02))]
        k = .32
        for z0, z1 in ((0, 1),):
            for i in range(3):
                a, b = i / 3, (i + 1) / 3
                c = [q[0].lerp(q[3], a), q[1].lerp(q[2], a), q[1].lerp(q[2], b), q[0].lerp(q[3], b)]
                m.cara(c, [uvr("lajas", 1 + i * .7 + p.y, .005 + k * (1 - g)) for p, g in zip(c, (0, 0, 1, 1))], (s, 0, .04), por(PARDA, m.r.uniform(.94, 1.06)))
    m.M = M


def techo_boca(m):
    """La palma de la galería, detrás de la portada."""
    M, m.M = m.M, m.M @ en_boca()
    with Y.puesto(m, 0, .435):
        Y.techo_palma(m, .545, .300, .06, 1.045, 1.43, .33, tono=Y.DORADA, panza=.16, corona=.12, vetas=.17, oscuras=.30, pisos=2, flecos=.6, sem=31.0)
        Y.cumbrera(m, -.37, .37, 1.425, .046, cruces=5)
    m.M = M


# ---------- lo que sostiene el cerro ----------
TALUD = -.085, .42, 10


@pieza
def talud(m):
    """Dos cuerpos de lajas con su cornisa de caliza, entre la grieta y la boca."""
    x, sur, g = TALUD
    with Y.puesto(m, x, -sur, 0, g):
        for a, b, z0, z1, t in ((.235, .325, -.03, .50, .045), (.180, .245, .55, .93, .040)):
            F.faja(m, F._rect(0, 0, a, b), F._rect(0, .0, a - t, b - t), z0, z1, "lajas", PARDA, sombra=.84)
            F.losa(m, F._rect(0, 0, a - t + .022, b - t + .022), z1, .050, "sillar", por(CALIZA, 1.1), por(CALIZA, 1.04))
    with Y.puesto(m, 1.285, -.235, 0, 42):                      # y a la derecha de la boca, uno más bajo
        F.faja(m, F._rect(0, 0, .185, .17), F._rect(0, 0, .15, .135), -.03, .48, "lajas", PARDA, sombra=.84)
        F.losa(m, F._rect(0, 0, .172, .157), .48, .050, "sillar", por(CALIZA, 1.1), por(CALIZA, 1.04))


@pieza
def matas(m):
    """La selva que vuelve: lo verde agarrado de los escalones del cerro."""
    P, T = [], []
    for q in N._esculpir()["bloques"]:
        T += (q["cerca"][1] + len(P)).tolist()
        P += q["cerca"][0].tolist()
    roca = N.BVHTree.FromPolygons(P, T)
    for x, sur in ((-.95, .02), (-1.12, -.40), (-.62, -.10), (-.18, .02), (-.30, -.52), (.18, -.62), (.86, -.52), (1.12, -.30), (.42, -.95), (-.72, -.72), (1.02, .08), (.55, .02)):
        p = roca.ray_cast(S(x, sur, 3), -ARRIBA)[0]
        if p is None:
            continue
        desde, k = len(m.T), 5 if malla.BAJO else 9            # hojas anchas, del verde oliva de la palma nueva: el yuyo común, contra la roca, se veía blanco
        for i in range(k):
            g = 2 * math.pi * (i + m.r.uniform(-.3, .3)) / k
            d, l = V((math.cos(g), math.sin(g), 0)), m.r.uniform(.10, .19)
            lat, o = V((-d.y, d.x, 0)) * (.024 if malla.BAJO else .017), p - ARRIBA * .025
            a, b = o + d * l * .45 + ARRIBA * l * .62, o + d * l + ARRIBA * l * m.r.uniform(.25, .60)
            u, c = m.r.uniform(0, 4), por((.42, .78, .24), m.r.uniform(.75, 1.25))
            for s in (1, -1):
                m.cara([o - lat * .5, o + lat * .5, a + lat, b, a - lat], [uvr("palma", u + x, y) for x, y in ((0, .30), (.02, .30), (.03, .38), (.015, .48), (0, .38))], (ARRIBA + d * .3) * s, [por(c, .55)] * 2 + [c, por(c, 1.25), c])
        E.pedazos(m, desde, lambda q: 0, E.mata)


# ---------- la entrada chica ----------
CASITA = -1.235, .015, 14


@pieza
def entrada_chica(m):
    """Por donde sale la vía: una casita estucada con la franja roja al pie."""
    with Y.puesto(m, CASITA[0], -CASITA[1], 0, CASITA[2]):
        Y.pared(m, .205, .205, .05, -.02, .53, "estuco", por(F.CREMA, 1.06), sombra=.74)
        Y.puerta(m, .02, -.208, -.01, .30, .42)


def techo_chica(m):
    with Y.puesto(m, CASITA[0], -CASITA[1], 0, CASITA[2]):
        Y.techo_palma(m, .285, .285, .20, .50, .945, .0, tono=Y.DORADA, panza=.24, corona=.16, vetas=.155, oscuras=.30, pisos=3, flecos=.6, sem=33.0)
        Y.olla_punta(m, (0, 0, .945), .046)


# ---------- el cartel ----------
ALTO = 2.31


@pieza
def cartel(m):
    """Dos horcones calzados con piedras, los travesaños atados y un collar de plumas en cada uno."""
    G, L = en_cartel()
    M, m.M = m.M, m.M @ G
    for s in (-1, 1):
        x = s * L / 2
        m.tubo((x, 0, -.05), (x, 0, ALTO), .056, .046, 9, tono=por(Y.PALO, m.r.uniform(.70, .84)), segs=2, combado=.010)
        for i in range(4):
            a = 1.6 * i + m.r.uniform(0, 1)
            N.cascote(m, (x + math.cos(a) * .095, math.sin(a) * .095, -.012), m.r.uniform(.036, .050), (1.0, .92, .76), "roca", .8, 8)
        for z in (ALTO - .10, ALTO - .74):
            O.atadura(m, (x, 0, z - .055), .052, 2)
            O.atadura(m, (x, 0, z + .030), .052, 2)
        F.collar(m, (x, 0, ALTO - .83), ARRIBA, .046, .25, .080, 11, ((F.CRUDA, None), (1.0, 1.0), (F.JADE, None)), .75)
        m.torno((x, 0, ALTO - .855), [(.050, 0), (.064, .010), (.064, .040), (.050, .050)], 9, "cuerda", (.86, .68, .46))
    for z, r in ((ALTO - .10, .036), (ALTO - .74, .036)):
        m.tubo((-L / 2 - .13, -.076, z), (L / 2 + .13, -.076, z + m.r.uniform(-.01, .01)), r, r * .92, 8, tono=por(Y.PALO, m.r.uniform(.74, .88)), segs=2, combado=.006)
    m.M = M


@pieza
def pano_cartel(m):
    """La manta del reino con la insignia del pueblo, tirante en el marco y atada con soga."""
    G, L = en_cartel()
    M, m.M = m.M, m.M @ G
    w, za, zb = L - .15, ALTO - .150, ALTO - .690
    nu, nv, lazos = (12, 4, 8) if malla.BAJO else (32, 8, 8)
    lw, lh = ancho_reg("insignia"), alto_reg("insignia")

    def f(i, j, e=0.0):
        s, q = i / nu, j / nv
        fr = abs(((s * lazos) % 1) - .5) * 2
        cae = .018 * (1 - fr) ** 1.5
        z = za - cae * (1 - q) + (zb + cae - za + cae * (1 - q)) * q
        plie = .010 * math.cos(2 * math.pi * s * lazos) * abs(1 - 2 * q) ** 1.6
        pan = math.sin(math.pi * q) * math.sin(math.pi * s)
        k = 1.12 + 6 * plie + .05 * pan
        return V((w * (s - .5), -.074 - .030 * pan - plie + e, z)), uvr("insignia", .008 + (lw - .016) * s, .008 + (lh - .016) * q), (k, k, k)
    m.grilla(f, nu, nv, hacia=(0, -1, 0))
    m.grilla(lambda i, j: (lambda p, uv, c: (p, uv, por(c, .72)))(*f(i * 2, j * 2, .005)), nu // 2, nv // 2, hacia=(0, 1, 0))
    for i in range(lazos + 1) if not malla.BAJO else ():
        for j, s in ((0, 1), (nv, -1)):
            p = f(min(nu - .4, max(.4, i / lazos * nu)), j)[0]
            m.tubo(p + V((0, -.004, -.012 * s)), p + V((0, -.040, .050 * s)), .0065, n=5, reg="cuerda", tono=1.0)
    m.M = M


def tejadillo(m):
    """El tejadillo de palma que cuida la manta de la lluvia: de lejos es lo que dice que el cartel es maya."""
    G, L = en_cartel()
    M, m.M = m.M, m.M @ G
    Y.techo_palma(m, L / 2 + .13, .155, .05, ALTO + .015, ALTO + .215, L / 2 + .03, tono=Y.DORADA, panza=.12, relieve=.022, corona=0, vetas=.15, esp=.045, oscuras=.30, pisos=2, collar=False, flecos=.6, sem=35.0)
    Y.cumbrera(m, -L / 2 - .06, L / 2 + .06, ALTO + .205, .034, cruces=7)
    m.M = M


# ---------- lo que se usa ----------
@pieza
def forro(m, reg="petate", tono=(1.06, .92, .70)):
    """Las esteras que forran la caja de la vagoneta, por afuera."""
    p, t, _ = N._lugar_via(N.VAGONETA)
    w = V((-t.y, t.x, 0))
    z0 = N.DURMIENTE + .003 + N.RIEL + .072 + .018
    zb, za = z0 + .044, z0 + .335
    esq = lambda f, a, b: p + t * a * (.185 + .100 * f) + w * b * (.112 + .093 * f) + ARRIBA * (zb + (za - zb) * f)
    e4 = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    for (a0, b0), (a1, b1) in zip(e4, e4[1:] + e4[:1]):
        n = ((t * (a0 + a1) + w * (b0 + b1)) - ARRIBA * .7).normalized()
        q = [esq(f, a, b) + n * .020 for f, a, b in ((.02, a0, b0), (.02, a1, b1), (.97, a1, b1), (.97, a0, b0))]
        l = min((q[2] - q[3]).length, ancho_reg(reg) - .04)
        m.cara(q, [uvr(reg, .02 + l * a, .02 + .30 * b) for a, b in ((.1, 1), (.9, 1), (1, 0), (0, 0))], n, por(tono, m.r.uniform(.94, 1.06)))


@pieza
def canastos(m):
    for x, z, r, h in ((1.17, .80, .092, .125), (1.32, .97, .078, .105)):
        Y.canasto(m, x, -z, r, h, lleno="mena")
        for i in range(5):
            a = 2.4 * i
            rr = 0 if i == 4 else r * .46
            N.cascote(m, S(x + math.cos(a) * rr, z + math.sin(a) * rr, h * (.72 if rr else 1.0)), r * .44, (1.8, 1.77, 1.72), "mena", .9, 9)
    for x, z, r in ((1.12, 1.00, .044), (1.42, .82, .034), (1.20, 1.10, .030)):
        N.cascote(m, S(x, z, -.004), r, (1.7, 1.67, 1.62), "mena", .85, 9)
    Y.olla(m, 1.42, -.60, .058)


@pieza
def pico(m, pie, arriba, plano):
    """El pico de pedernal: un cabo con dos puntas talladas, atadas con soga."""
    pie, arriba = V(pie), V(arriba)
    e = (arriba - pie).normalized()
    m.tubo(pie, arriba, .015, .013, 7, tono=por(Y.PALO, 1.3), segs=2, combado=.004)
    a = (V(plano) - e * e.dot(V(plano))).normalized()
    c = arriba - e * .045
    for s in (-1, 1):
        F.punta_pedernal(m, c + a * s * .004, a * s - e * .18, e, .165, .070, tono=(1.45, 1.38, 1.22))
    m.tubo(c - e * .028, c + e * .028, .024, .024, 7, "cuerda", (.86, .70, .48))


@pieza
def herramientas(m):
    """Los picos contra el talud y la jamba, y la coa de cavar."""
    pico(m, S(.13, .93, .0), S(.10, .775, .47), (1, .3, .1))
    pico(m, S(1.28, .66, .0), S(1.215, .47, .455), (.8, .5, .1))
    m.tubo(S(.02, .95, .0), S(-.03, .765, .56), .015, .012, 6, tono=por(Y.PALO, 1.2))


@pieza
def puntales(m):
    """Los dos palos con anillos, a los lados de la grieta: acá, lanzas de pedernal con sus plumas y la tela del reino."""
    for a, d, largo in ((S(-.725, .30), S(-.10, -1), 1.42), (S(-.30, .80), S(-.12, -1), 1.40)):
        b = N._recostar(a, d, largo, .032)
        e = (b - a).normalized()
        m.tubo(a - ARRIBA * .03, b, .033, .027, 8, tono=por(Y.PALO, 1.0), segs=2, combado=.004)
        F.punta_pedernal(m, b - e * .03, e, (1, 0, 0), .30, .125)
        m.tubo(b - e * .13, b - e * .02, .034, .032, 8, "cuerda", (.86, .70, .48))
        F.collar(m, b - e * .13, e, .030, .22, .072, 10, ((F.CRUDA, None), (1.0, 1.0)), .8)
        m.tubo(b - e * .62, b - e * .47, .038, .037, 8, reg="manto", tono=1.0, caps=(False, False))


# Para la obra y el derrumbe: las funciones que arman una sola cosa, como en el neutro
ENTERAS = N.ENTERAS + ("incensario", "olla", "punta_pedernal", "collar")
LUGARES = {}


def armar():
    m = Malla(2600)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    N._esculpir(12500, 5600)
    N.corazon(m)
    N.penasco(m); van("cerro")
    talud(m)
    N.derrumbe(m)
    N.yuyos(m)
    matas(m); van("talud, derrumbe y matas")
    boca(m)
    colmillos(m)
    llama = chapa_reino(m)
    socavon(m)
    costados_boca(m); van("boca")
    techo_boca(m); van("su palma")
    cartel(m)
    pano_cartel(m); van("cartel")
    tejadillo(m); van("tejadillo")
    N.durmientes(m)
    N.rieles(m); van("vía")
    N.vagoneta(m)
    forro(m)
    N.carga(m); van("vagoneta")
    entrada_chica(m)
    techo_chica(m); van("entrada chica")
    canastos(m)
    herramientas(m)
    puntales(m); van("canastos, herramientas y puntales")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 4, .010)
    N.bultos.revisar(m)
    LUGARES.update({"Llama": llama})
    return {"mina": m}


if __name__ == "__main__":
    # la portada es de piedra y va toda junta: la cornisa y el mascarón suben apenas cierra el arco, antes que la palma de atrás
    obra = E.variante("mina", (*ENTERAS, "mascaron", "pano_cartel", "forro"), FOCOS=[(.74, -.56, 1.30, 1.0), (-1.23, -.10, .85, .8), (-.68, -.70, .52, .7)],
                      partes={"socavon": (.095, .180), "colmillos": (.205, .235), "chapa_reino": (.235, .310), "talud": (.400, .510), "techo_chica": (.275, .330), "tejadillo": (.745, .795),
                              "forro": (.760, .765), "matas": (.880, .930)})
    # el tejadillo se suelta antes que los horcones: si no, al volcarse lo tiran para arriba
    obra.GUIONES = [sorted([(.60, "separa", dict(parte="tejadillo", de=("cartel", "pano_cartel"))), (.60, "afloja", dict(donde=(.64, -.70, 2.40), velocidad=4, hasta=.03, alcance=1.1)), *g], key=lambda q: q[0])
                    for g in obra.GUIONES]
    taller.sacar("maya_mina", armar, (1024, 1024), 4, salida=etnia.carpeta(D), obras=taller.con_obra({"mina": obra}, sys.modules[__name__], N, E, F, Y, O, ob))
    taller.anotar(f"edificios/edificio6_etnia{D.RAZA}.tscn", LUGARES)
