"""La sede del poder maya, de 4x4 casilleros: la pirámide donde se le reza a Kukulcán, la serpiente emplumada.

Manda el dibujo del mapa (BASE MAYA de I_FIRM.RES): una pirámide de tres cuerpos, girada, con la escalera central larguísima, el templete en la punta con su
cresta del color del reino, las bandas de color en los dos escalones de arriba, dos macizos volcados a los lados de la escalera, y una plataforma a cada
costado con su templete y su escalera. De la lámina salen los materiales: lajas pardas finas apiladas en seco, los cantos claros, las puertas con marco
blanco y la escalera gastada como un tobogán. Con su fuerte no se confunde: acá no hay muro, ni armas, ni palma: es una montaña de piedra parda.
Lo del dios: las dos serpientes que bajan por las alfardas, como en Chichén Itzá, con la piel de oro, la máscara azul y el copete de plumas de la lámina
de Kukulcán; las plumas en las esquinas del templete; los dos braseros y las ofrendas de maíz al pie.

Se modela derecho y con frente al sur (-Y); armar() lo gira GIRO grados, hacia el sudoeste. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import contextlib
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import fuerte as F  # noqa: E402
import malla  # noqa: E402
import objetos as ob  # noqa: E402
import obra as O  # noqa: E402
import partes as Y  # noqa: E402
import taller  # noqa: E402
from malla import ARRIBA, Malla, V, alto_reg, ancho_reg, pieza, por, ruido, uvr  # noqa: E402
from mathutils import Matrix  # noqa: E402

GIRO = -22
CX, CY = -.12, .20                      # el medio de la pirámide
# media planta al pie (x, y), desde y hasta dónde va la laja, y dónde termina la cornisa de cada cuerpo
CUERPOS = [(1.02, 1.06, -.02, .90, .975), (.78, .80, .975, 1.355, 1.555), (.545, .56, 1.555, 1.875, 2.075)]
TOPE = 2.075
TALUD = .20                             # cuánto se mete la laja por casillero de alto
ESTE, OESTE = (1.32, -.17, .56, .80, .86), (-1.45, .02, .43, .76, .98)      # las plataformas: centro, media planta y alto
LAJA = (1.0, .86, .74)                  # la laja parda de la lámina
CLARA, CREMA = (1.18, 1.04, .84), (1.14, 1.02, .84)       # los cantos y las escaleras: lo más claro del dibujo
ORO, AZUL, VERDE, ROJA, BLANCA = (1.60, 1.16, .46), (.26, .52, .86), (.26, .86, .48), (1.30, .32, .22), (1.60, 1.48, 1.24)
MASCARA = (.40, .78, .92)             # piedra pintada de azul maya, ya gastada


@contextlib.contextmanager
def pintada(m, cuanto=1.0):
    """Lo del color del reino, bien pintado: la franja «cenefa» sola está tan gastada que de lejos la banda se cortaba (en la pirámide va «manto», lisa) y no se sabía de quién era."""
    antes, m.reino = m.reino, cuanto
    try:
        yield
    finally:
        m.reino = antes


def rect(cx, cy, a, b, e=.05):
    return F._metidas(cx, cy, a, b, e)


# ---------- las lajas ----------
@pieza
def cuerpo(m, cx, cy, a, b, z0, z1, tono=LAJA, sueltas=15, lados=(0, 3, 6, 9)):
    """Un macizo de lajas en talud, en hiladas que no calzan justo. De cerca, además, las lajas que asoman, una por una."""
    k = max(1, math.ceil((z1 - z0) / .30))
    h = (z1 - z0) / k
    mete = lambda z: (z - max(0, z0)) * TALUD
    for i in range(k):
        za, zb = z0 + h * i, z0 + h * (i + 1)
        q = .010 * (i % 2)
        F.faja(m, rect(cx, cy, a - mete(za) + q, b - mete(za) + q), rect(cx, cy, a - mete(zb) + q * .3, b - mete(zb) + q * .3), za, zb, "lajas", por(tono, m.r.uniform(.94, 1.05)), sombra=.84)
    P0, P1 = rect(cx, cy, a - mete(z0), b - mete(z0)), rect(cx, cy, a - mete(z1), b - mete(z1))
    for q in lados:
        A, B, C, E = P0[q], P0[q + 1], P1[q + 1], P1[q]
        L, d = (B - A).length, (B - A).normalized()
        n = round(L * (z1 - z0) * sueltas)
        g = math.atan2(d.y, d.x)
        for i in range(n):
            f, v = (i + m.r.random()) / n, m.r.uniform(.05, .95)
            w = m.r.uniform(.10, .24)
            al = m.r.uniform(.026, .050)
            t = por(m.r.choice(((.92, .70, .52), (1.0, .82, .64), (.76, .60, .48), (1.10, .96, .80))), m.r.uniform(.80, 1.10))
            if malla.BAJO and i % 2:
                continue
            f = min(1 - w / 2 / L, max(w / 2 / L, f))
            p = A.lerp(B, f).lerp(E.lerp(C, f), v) + ARRIBA * (z0 + (z1 - z0) * v)
            m.bloque(p - d.cross(ARRIBA) * .008, (w, .060, al * (1.3 if malla.BAJO else 1)), "piedra", .007, g + m.r.uniform(-.03, .03), jit=.004, tono=t, sin=("y+",))


@pieza
def tapa(m, cx, cy, a, b, z, borde):
    """El piso de arriba: revoque claro, gastado. borde = el contorno de la cornisa, que lo enmarca con piedra."""
    n = 3 if malla.BAJO else 7
    al = alto_reg("revoque") - .02
    u0 = m.r.uniform(0, 2)

    def f(i, j):
        x, y = -a + 2 * a * i / n, -b + 2 * b * j / n
        q = ((y + b) / al) % 2
        return V((cx + x, cy + y, z)), uvr("revoque", u0 + x + a, .01 + al * (q if q <= 1 else 2 - q)), por((1.06, .93, .73), 1 + .10 * ruido((x, y, z), 2.4, 3))
    m.grilla(f, n, n, hacia=ARRIBA)
    k = rect(cx, cy, a, b, .02)
    for i in range(len(borde)):
        j = (i + 1) % len(borde)
        m.cara([q + ARRIBA * (z - .001) for q in (borde[i], borde[j], k[j], k[i])], [uvr("piedra", *q) for q in ((.3, .03), (.6, .03), (.6, .12), (.3, .12))], ARRIBA, CLARA)


@pieza
def cornisa(m, cx, cy, a, b, z, zc, reino, adentro=None, salen=.030):
    """El canto de arriba: la banda del color del reino y, encima, la hilada de piedra clara. adentro = la planta de lo que apoya."""
    aa, bb = a + salen, b + salen
    P = rect(cx, cy, aa, bb)
    medio = zc - .032 if reino else z
    if reino:                                               # la banda va por delante de la piedra: desde la cámara es lo que dice de quién es
        with pintada(m):
            F.faja(m, P, P, z, medio, "manto", 1.25)
    R = rect(cx, cy, aa - .012, bb - .012) if reino else rect(cx, cy, aa + .012, bb + .012)
    F.faja(m, R, R, medio, zc, "sillar", CLARA)
    if reino:
        for i in range(len(P)):
            j = (i + 1) % len(P)
            m.cara([q + ARRIBA * medio for q in (P[i], P[j], R[j], R[i])], [uvr("cenefa", *q) for q in ((1.1, .02), (1.3, .02), (1.3, .06), (1.1, .06))], ARRIBA, (1.15, 1.15, 1.15))
    tapa(m, cx, cy, aa - .03, bb - .03, zc - .001, R)
    n = len(P)
    for i in range(n):                                      # la cara de abajo de la banda, en sombra
        u, v = P[i], P[(i + 1) % n]
        w, x = (rect(cx, cy, a - .02, b - .02)[j] for j in ((i + 1) % n, i))
        m.cara([q + ARRIBA * z for q in (u, v, w, x)], [uvr("hueco", .1, .05)] * 4, -ARRIBA, (.8, .7, .6))
    if malla.BAJO:
        return
    for i in range(n):                                      # las piedras del borde, una por una; alguna falta
        u, v = R[i], R[(i + 1) % n]
        L, d = (v - u).length, (v - u).normalized()
        if L < .1:
            continue
        x, g, nn = 0.0, math.atan2(d.y, d.x), d.cross(ARRIBA)
        while x < L - .03:
            w = min(m.r.uniform(.11, .24), L - x)
            if m.r.random() > .09:
                m.bloque(u + d * (x + w / 2) - nn * .046 + ARRIBA * (zc + .002), (w * .97, .100, .034), "sillar", .009, g + m.r.uniform(-.02, .02), jit=.005, tono=por(CLARA, m.r.uniform(.84, 1.10)), sin=("z-",))
            x += w
        for _ in range(round(L * 2.2)):
            m.mancha(u + d * m.r.uniform(0, L) + ARRIBA * z, "chorro", m.r.uniform(.05, .10), m.r.uniform(.2, .5), m.r.uniform(.6, 1.0))


def piramide(m):
    for i, (a, b, z0, z1, zc) in enumerate(CUERPOS):
        cuerpo(m, CX, CY, a, b, z0, z1)
        t = (z1 - max(0, z0)) * TALUD
        cornisa(m, CX, CY, a - t, b - t, z1, zc, i > 0, CUERPOS[i + 1][:2] if i < 2 else None)


def plataformas(m):
    for cx, cy, a, b, h in (ESTE, OESTE):
        cuerpo(m, cx, cy, a, b, -.02, h - .085, por(LAJA, 1.04))
        t = (h - .085) * TALUD
        cornisa(m, cx, cy, a - t, b - t, h - .085, h, False)


# ---------- las escaleras ----------
@pieza
def escalera(m, x, y0, y1, z1, w, k, e=.055, alza=.05, fondo=None):
    """Sube del piso, en y0, hasta z1, en y1, entre dos alfardas. Los escalones, gastados al medio: cada uno, de dos o tres piedras.
    fondo = hasta dónde llegan los costados, si la escalera sale de la pared."""
    kk = round(k * .75) if malla.BAJO else k
    P = lambda dx, f, s=0.0: V((x + dx, y0 + (y1 - y0) * f, z1 * f + s))
    r = [V((x + s * w / 2, y0 + (y1 - y0) * f + .035, z1 * f - .012)) for s, f in ((-1, 0), (1, 0), (1, 1), (-1, 1))]
    for i in range(3):                                      # lo hondo, entre escalón y escalón: la raya oscura que en el dibujo los cuenta uno por uno
        q = [r[0].lerp(r[3], i / 3), r[1].lerp(r[2], i / 3), r[1].lerp(r[2], (i + 1) / 3), r[0].lerp(r[3], (i + 1) / 3)]
        m.cara(q, [uvr("piedra", .3 + c.x - x, .02 + .05 * j) for j, c in enumerate(q)], (0, -1, .5), (.42, .33, .26))
    for i in range(kk):
        a, b = P(0, i / kk), P(0, (i + 1) / kk)
        n = 1 if malla.BAJO else m.r.choice((1, 2, 2, 3))
        cor = [0] + [(j + m.r.uniform(-.18, .18)) / n for j in range(1, n)] + [1]
        for u, v in zip(cor, cor[1:]):
            c = -w / 2 + w * (u + v) / 2
            hz = (b.z - a.z) * .62
            m.bloque((x + c, (a.y + b.y) / 2 + .016 + m.r.uniform(-.005, .005), b.z - hz / 2 - .010 * (1 - abs(2 * c / w))), (w * (v - u) - .003, b.y - a.y + .052, hz), "sillar", .012, m.r.uniform(-.012, .012), tono=por(CREMA, m.r.uniform(.90, 1.10)),
                     sin=("y+",), jit=.004)
    pie = y0 + .02
    al = lambda y: z1 * (y - y0) / (y1 - y0)
    fin = fondo if fondo is not None else y1
    for s in (-1, 1):
        xa, xb = x + s * w / 2, x + s * (w / 2 + e)
        L = math.hypot(y1 - y0, z1)
        n = V((0, -z1, y1 - y0)).normalized()
        q = 3 if malla.BAJO else round(L / .20)
        for i in range(q):                                  # la tapa, de piedras largas
            f0, f1 = i / q, (i + 1) / q
            r = [V((xa, y0 + (y1 - y0) * f, z1 * f + alza)) for f in (f0, f1)] + [V((xb, y0 + (y1 - y0) * f, z1 * f + alza)) for f in (f1, f0)]
            m.cara(r, [uvr("piedra", .2 + abs((L * f + 1.6) % 3.2 - 1.6), g) for f, g in ((f0, .05), (f1, .05), (f1, .05 + e), (f0, .05 + e))], n, por(CLARA, m.r.uniform(.88, 1.10)))
        # el costado de afuera, hasta el piso, con las lajas, y el de adentro
        tr = 4 if malla.BAJO else 8
        for i in range(tr):
            ya, yb = y0 + (fin - y0) * i / tr, y0 + (fin - y0) * (i + 1) / tr
            za, zb = min(al(ya), z1) + alza, min(al(yb), z1) + alza
            nz = max(1, math.ceil(zb / .32))
            for j in range(nz):
                g0, g1 = j / nz, (j + 1) / nz
                r = [V((xb, ya, za * g0)), V((xb, yb, zb * g0)), V((xb, yb, zb * g1)), V((xb, ya, za * g1))]
                if (r[0] - r[3]).length + (r[1] - r[2]).length < .01:
                    continue
                m.cara(r, [uvr("lajas", 1.7 + j * .8 + c.y, .33 - min(.32, max(0, c.z - zb * g0))) for c in r], (s, 0, 0), por(LAJA, .95))
        r = [V((xa, y0, alza)), V((xa, y1, z1 + alza)), V((xa, y1, z1 - .12)), V((xa, y0, 0))]
        m.cara(r, [uvr("sillar", 1 + c.y, .5 + c.x) for c in r], (-s, 0, 0), por(CREMA, .6))
        r = [V((xa, y0, 0)), V((xb, y0, 0)), V((xb, y0, alza)), V((xa, y0, alza))]
        m.cara(r, [uvr("sillar", 1 + c.x, .5 - c.z) for c in r], (0, -1, 0), CREMA)
    m.mancha(P(0, .5), "chorro", .12, .5, .5)
    if not malla.BAJO:
        for _ in range(5):
            q = V((x + m.r.uniform(-.8, .8) * w, pie - m.r.uniform(.05, .16), .004))
            m.roca(q, m.r.uniform(.018, .034), .6, m.r.uniform(.8, 1.05))


@pieza
def macizo(m, x):
    """Los dos contrafuertes volcados que salen a los lados de la escalera; arriba, claros, y con un brasero cada uno. Devuelve de dónde sale la llama."""
    w, y0, ym, y1 = .33, -1.72, -1.36, CY - CUERPOS[0][1] + .04
    zf, za = .56, .70                                       # alto del frente y de atrás
    q = 2 if malla.BAJO else 4
    ab, ar = [V((x - w / 2, y0, 0)), V((x + w / 2, y0, 0))], [V((x - w / 2 + .045, ym, zf)), V((x + w / 2 - .045, ym, zf))]
    for i in range(2):                                      # el frente, en talud, de piedras grandes y claras
        a0, a1 = ab[0].lerp(ar[0], i / 2), ab[1].lerp(ar[1], i / 2)
        b0, b1 = ab[0].lerp(ar[0], (i + 1) / 2), ab[1].lerp(ar[1], (i + 1) / 2)
        m.cara([a0, a1, b1, b0], [uvr("lajas", 2.2 + c.x + i, .33 - min(.32, (c - a0).yz.length)) for c in (a0, a1, b1, b0)], (0, -1, .5), por(CLARA, 1.0))
    for s in (-1, 1):
        for i in range(q):
            ya, yb = ym + (y1 - ym) * i / q, ym + (y1 - ym) * (i + 1) / q
            ta, tb = (zf + (za - zf) * (y - ym) / (y1 - ym) for y in (ya, yb))
            xb, xt = x + s * w / 2, x + s * (w / 2 - .045)
            for j in range(2):
                g0, g1 = j / 2, (j + 1) / 2
                r = [V((xb + (xt - xb) * g, y, t * g)) for y, t, g in ((ya, ta, g0), (yb, tb, g0), (yb, tb, g1), (ya, ta, g1))]
                m.cara(r, [uvr("lajas", 3 + c.y + j, .33 - min(.32, c.z - tb * g0 if c.z > tb * g0 else 0)) for c in r], (s, 0, .1), por(LAJA, 1.06))
        r = [ab[0 if s < 0 else 1], V((x + s * w / 2, ym, 0)), ar[0 if s < 0 else 1]]
        m.cara(r, [uvr("lajas", 1 + c.y, .33 - min(.32, c.z * .55)) for c in r], (s, 0, .1), por(LAJA, 1.06))
    r = [ar[0], ar[1], V((x + w / 2 - .045, y1, za)), V((x - w / 2 + .045, y1, za))]
    m.cara(r, [uvr("sillar", 4 + c.x, .5 + c.y * .5) for c in r], ARRIBA, por(CLARA, 1.04))
    y = ym + .03
    while y < y1 - .05:                                     # las losas de arriba y los escalones del frente
        l = min(m.r.uniform(.13, .22), y1 - y)
        z = zf + (za - zf) * (y + l / 2 - ym) / (y1 - ym)
        m.bloque((x + m.r.uniform(-.006, .006), y + l / 2, z + .012), (w - .050, l - .008, .046), "sillar", .012, m.r.uniform(-.03, .03), tono=por(CLARA, m.r.uniform(.88, 1.10)), sin=("z-",), jit=.006)
        y += l
    for i in range(3 if malla.BAJO else 6):
        f = (i + .5) / (3 if malla.BAJO else 6)
        p = V((x, y0 + (ym - y0) * f, zf * f))
        m.bloque(p + V((m.r.uniform(-.005, .005), .010, 0)), (w - .09 * f - .01, .085, zf / (3 if malla.BAJO else 6) - .012), "sillar", .012, m.r.uniform(-.02, .02), tono=por(CREMA, m.r.uniform(.84, 1.12)), sin=("y+",), jit=.006)
    return brasero(m, V((x, ym + .13, zf + .048)))


@pieza
def brasero(m, p, r=.098):
    """Un cuenco de piedra sobre tres pies, lleno de brasas de copal."""
    m.torno(p, [(r * .62, 0), (r * .46, r * .25), (r * .55, r * .55), (r * 1.06, r * 1.10), (r * 1.12, r * 1.38), (r * .92, r * 1.38), (r * .80, r * 1.12)], 14, "arcilla", (.92, .70, .56))
    m.torno(p + ARRIBA * r * .98, [(r * 1.075, 0), (r * 1.13, r * .10), (r * 1.09, r * .22)], 14, "arcilla", (.36, .82, .66))
    n = 7 if malla.BAJO else 12
    q = [p + V((math.cos(6.2832 * i / n) * r * .88, math.sin(6.2832 * i / n) * r * .88, r * 1.20)) for i in range(n)]
    m.cara(q, [uvr("brasa", .19 + (c.x - p.x), .12 + (c.y - p.y)) for c in q], ARRIBA, (1.3, 1.2, 1.1))
    for k in range(0 if malla.BAJO else 6):
        a = m.r.uniform(0, 6.28)
        m.roca(p + V((math.cos(a) * r * .5, math.sin(a) * r * .5, r * 1.22)), r * .22, .7, m.r.uniform(.14, .30))
    m.mancha(p + ARRIBA * r * 1.4, "hollin", .13, 0, .7)
    return p + ARRIBA * r * 1.30


# ---------- la serpiente emplumada ----------
def _piel(a, b):
    """Escamas: a lo largo (va y vuelve) y alrededor, en casilleros."""
    q = a % 3.0
    return uvr("escama", .05 + (q if q <= 1.5 else 3.0 - q), .04 + min(.27, max(0, b)))


@pieza
def lomo(m, x, y0, y1, z1, alza, r=.066):
    """El cuerpo, que baja ondulando por la alfarda: medio tubo de escamas, con el espinazo de plumas cortas."""
    L, n, k = math.hypot(y1 - y0, z1), 12 if malla.BAJO else 40, 4 if malla.BAJO else 8
    t, nn = V((0, y1 - y0, z1)).normalized(), V((0, -z1, y1 - y0)).normalized()
    cen = lambda f: V((x + .014 * math.sin(f * 21), y0, alza)) + t * (L * f) + nn * (.012 + .020 * math.sin(f * 25))

    def f(i, j):
        s = i / n
        a = math.pi * (j / k)
        g = r * (1 if s < .9 else max(.15, (1 - s) * 10))
        c = (.5 + .5 * math.cos(s * L * 26))
        tono = por(ORO, .74 + .30 * math.sin(a)) if c > .25 else por((1.05, 1.15, .58), .70 + .30 * math.sin(a))
        return cen(s) + V((math.cos(a) * g, 0, 0)) + nn * math.sin(a) * g * 1.10, _piel(L * s, .20 * j / k), tono
    m.grilla(f, n, k, hacia=lambda p: nn + V((p[0] - x, 0, 0)) * 6)
    q = 16 if malla.BAJO else 66                           # el espinazo: plumas cortas de quetzal, una para cada lado, echadas hacia atrás
    for i in range(q):
        s, g = .05 + .88 * i / q, (-1, 0, 1)[i % 3]
        F.pluma(m, cen(s) + nn * r * .98 + V((g * .034, 0, 0)) - nn * .014 * abs(g), t + nn * (.34 + .20 * (g == 0)) + V((g * .42, 0, 0)), nn - t * .3 + V((g * .5, 0, 0)), m.r.uniform(.090, .125), .052 if not malla.BAJO else .085, por((.34, .62, .40), m.r.uniform(.7, 1.3)), None, .1)


def _tubo_de(m, secciones, n, reg, tono, tapa=True):
    """Un cuerpo por cortes: [(y, medio ancho, z de abajo, z de arriba, qué tan cuadrado)], de atrás para adelante."""
    n = 8 if malla.BAJO else n
    sg = lambda v, p: math.copysign(abs(v) ** p, v)

    def f(i, j):
        y, w, a, b, q = secciones[i]
        an = 2 * math.pi * j / n - math.pi / 2
        c, s = sg(math.cos(an), q), sg(math.sin(an), q)
        p = V((w * c, y, (a + b) / 2 + (b - a) / 2 * s))
        uv = _piel(.6 - y, .13 + .13 * math.cos(an)) if reg == "escama" else uvr(reg, .05 + .20 * (j / n if j <= n / 2 else 1 - j / n), .05 + .25 * (i / len(secciones)))
        return p, uv, por(tono(y, s) if callable(tono) else tono, 1.0)
    cen = [V((0, y, (a + b) / 2)) for y, w, a, b, q in secciones]
    m.grilla(f, len(secciones) - 1, n, hacia=lambda p: V(p) - min(cen, key=lambda c: abs(c.y - p[1])))
    if tapa:
        m.cara([f(len(secciones) - 1, j)[0] for j in range(n)], [f(len(secciones) - 1, j)[1] for j in range(n)], (0, -1, 0), tono(secciones[-1][0], 0) if callable(tono) else tono)


@pieza
def rollo(m, pts, radios, reg, tono, k=8):
    """Un rollo de piedra que sigue una curva, liso, con las puntas cerradas."""
    q = [V(p) for p in pts]
    n = 1 if malla.BAJO else 3
    e = [q[0] * 2 - q[1]] + q + [q[-1] * 2 - q[-2]]
    c, rr = [], []
    for i in range(1, len(e) - 2):
        a, b, u, v = e[i - 1:i + 3]
        for j in range(n):
            t = j / n
            c.append(.5 * ((2 * b) + (u - a) * t + (2 * a - 5 * b + 4 * u - v) * t * t + (3 * b - a - 3 * u + v) * t ** 3))
            rr.append(radios[i - 1] + (radios[i] - radios[i - 1]) * t)
    c.append(q[-1])
    rr.append(radios[-1])
    k, T = 4 if malla.BAJO else k, len(c) - 1
    x = (c[1] - c[0]).orthogonal().normalized()
    marco = []
    for i in range(T + 1):
        t = (c[min(i + 1, T)] - c[max(i - 1, 0)]).normalized()
        x = (x - t * x.dot(t)).normalized()
        marco.append((x, t.cross(x)))
    m.grilla(lambda i, j: (c[i] + (marco[i][0] * math.cos(6.2832 * j / k) + marco[i][1] * math.sin(6.2832 * j / k)) * rr[i], uvr(reg, .1 + .3 * i / T, .05 + .2 * abs(2 * j / k - 1)), tono), T, k,
             hacia=lambda p: V(p) - min(c, key=lambda w: (w - V(p)).length_squared))


@pieza
def cabeza(m, p, s, mira=0.0):
    """La cabeza de Kukulcán, de piedra tallada y pintada: las escamas de oro, la máscara azul, el hocico vuelto para arriba, las fauces abiertas con sus
    colmillos y el copete de plumas de colores, como en su lámina. s = su largo."""
    M = m.M
    m.M = M @ Matrix.Translation(V(p)) @ Matrix.Rotation(math.radians(mira), 4, 'Z') @ Matrix.Scale(s, 4)
    _tubo_de(m, [(.55, .19, .02, .42, .9), (.26, .25, .10, .52, .8), (.10, .27, .15, .55, .7)], 14, "escama", ORO, False)
    _tubo_de(m, [(.12, .275, .15, .57, .7), (-.04, .285, .17, .56, .6), (-.22, .245, .21, .47, .6), (-.40, .20, .24, .43, .6), (-.54, .175, .27, .46, .7), (-.65, .13, .33, .52, .8), (-.70, .07, .42, .56, .9)], 14, "roca",
             lambda y, k: por(MASCARA, 1.0 + .25 * k))
    _tubo_de(m, [(.55, .18, -.02, .16, .9), (.24, .24, -.12, .08, .8), (.0, .22, -.18, .0, .7), (-.24, .185, -.20, -.05, .7), (-.42, .13, -.19, -.08, .8), (-.50, .07, -.16, -.10, .9)], 12, "escama", por(ORO, .92))
    m.cara([(-.20, .06, -.02), (.20, .06, -.02), (.19, .0, .22), (-.19, .0, .22)], [uvr("hueco", .1, .05)] * 4, (0, -1, 0), (2.2, .9, .7))
    m.cara([(-.17, .10, .012), (.17, .10, .012), (.11, -.42, -.065), (-.11, -.42, -.065)], [uvr("piedra", *q) for q in ((.05, .02), (.3, .02), (.3, .18), (.05, .18))], ARRIBA, (.62, .16, .12))
    for g in (-1, 1):
        m.tubo((g * .012, -.30, -.01), (g * .015, -.52, -.05), .022, .018, 5, "roca", (1.0, .22, .16), caps=(False, False))
        m.tubo((g * .015, -.52, -.05), (g * .075, -.68, -.13), .018, .006, 5, "roca", (1.0, .22, .16), caps=(False, False))
        for y, l, q in ((-.56, .20, .034), (-.34, .11, .026)) if malla.BAJO else ((-.58, .21, .034), (-.47, .10, .024), (-.36, .12, .026), (-.25, .10, .024), (-.14, .09, .022)):
            m.tubo((g * (.125 if y < -.5 else .175), y, .30), (g * .13, y + .03, .30 - l), q, .004, 5, "lienzo", (1.45, 1.32, 1.05), caps=(False, False))
        for y, l in () if malla.BAJO else ((-.42, .15), (-.30, .09), (-.18, .08)):
            m.tubo((g * .115, y, -.09), (g * .125, y - .02, -.09 + l), .024, .004, 5, "lienzo", (1.45, 1.32, 1.05), caps=(False, False))
        # la ceja, un rollo grueso que baja en voluta por detrás del ojo; abajo, el ojo hundido
        rollo(m, [(g * .07, -.50, .44), (g * .14, -.32, .50), (g * .22, -.12, .56), (g * .285, .07, .54), (g * .315, .16, .43), (g * .315, .09, .33), (g * .312, .02, .37)], [.012, .034, .046, .050, .046, .036, .016], "roca", por(ORO, .80))
        n = V((g, -.45, .10)).normalized()
        e = ARRIBA.cross(n).normalized()
        R = Matrix((e, n.cross(e), n)).transposed()
        m.torno((g * .235, -.09, .415), [(.084, 0), (.084, .040), (.056, .060), (.001, .068)], 10, "lienzo", (1.30, .92, .36), giro=R)
        m.torno((g * .235, -.105, .410), [(.040, .050), (.034, .070), (.001, .078)], 8, "obsidiana", .9, giro=R)
        m.torno((g * .085, -.60, .50), [(.044, -.02), (.052, .015), (.032, .036), (.016, .006)], 8, "roca", por(MASCARA, 1.4))
        m.torno((g * .235, .30, .26), [(.11, 0), (.115, .05), (.060, .075), (.050, .04)], 10, "arcilla", (.32, .86, .70), giro=Matrix.Rotation(g * math.pi / 2, 3, 'Y'))
    m.torno((0, .10, .54), [(.15, -.05), (.13, .04), (.07, .075), (.001, .085)], 9, "escama", por(ORO, 1.2))
    # el copete: tres vueltas de plumas, la de atrás la más larga
    for y, l, w, n, colores in ((.42, .86, .19, 13, (AZUL, VERDE, AZUL, ROJA)), (.34, .60, .17, 11, (ROJA, ROJA, BLANCA)), (.27, .34, .15, 9, (BLANCA, AZUL))):
        n = round(n * .7) if malla.BAJO else n
        for i in range(n):
            a = math.pi * (-.12 + 1.24 * i / (n - 1))
            d = V((math.cos(a), .75, math.sin(a) + .12))
            F.pluma(m, V((math.cos(a) * .19, y, .30 + math.sin(a) * .19)), d, V((0, -1, .7)), l * (.78 + .32 * math.sin(max(0, a))) * m.r.uniform(.90, 1.08), w * (1.35 if malla.BAJO else 1), por(colores[i % len(colores)], m.r.uniform(.9, 1.2)), None, .10)
    m.M = M


# ---------- los templetes ----------
@pieza
def capilla(m, cx, cy, z, a, b, h, puertas, grande=False):
    """Un templete: paredes de piedra revocada, puertas con el marco blanco. Chico, techo plano y claro con el canto del reino; el grande, de la punta, con techo en faldón."""
    hz = h * (.80 if grande else .74)
    for i, (o, d, L) in enumerate(O.lados(2 * a, 2 * b, cx, cy)):
        n_, w = puertas if i == 0 else (1, puertas[1])
        paso = L / n_
        hue = [(paso * (k + .5) - w / 2, 0, w, hz) for k in range(n_)] if i != 2 else []
        m.muro(o + ARRIBA * z, d, L, h, "estuco", hue, paso=.2, fondo=.06, tono=(.90, .74, .60) if grande else (1.02, .88, .72))
        n, g = d.cross(ARRIBA), math.atan2(d.y, d.x)
        for x, _, w_, hh in hue:
            m.cara([o + d * (x + q) - n * .055 + ARRIBA * (z + r) for q, r in ((0, 0), (w_, 0), (w_, hh), (0, hh))], [uvr("hueco", .1, .05)] * 4, n, (.40, .36, .34))
            gr = .030 if grande else .042
            for s in (-1, 1):
                m.bloque(o + d * (x + w_ / 2 + s * (w_ / 2 + gr * .4)) + n * .008 + ARRIBA * (z + hh / 2), (gr, .036, hh), "sillar", .007, g, tono=por(BLANCA, .72), sin=("y+", "z-"))
                m.bloque(o + d * (x + w_ / 2 + s * w_ * .32) + n * .008 + ARRIBA * (z + hh - .010), (w_ * .36, .036, .036), "sillar", .006, g, (0, s * .5), tono=por(BLANCA, .72), sin=("y+",))
            m.bloque(o + d * (x + w_ / 2) + n * .010 + ARRIBA * (z + hh + .022), (w_ + 2.2 * gr, .040, .044), "sillar", .008, g, tono=por(BLANCA, .74), sin=("y+",))
            m.mancha(o + d * (x + w_ / 2) + n * .02 + ARRIBA * (z + hh), "hollin", .08, 0, .5)
    zp = z + h
    if not grande:
        with pintada(m):
            F.losa(m, F._rect(cx, cy, a + .055, b + .055), zp, .102, "cenefa", 1.25, CLARA)
        F.losa(m, F._rect(cx, cy, a + .040, b + .040), zp + .102, .026, "sillar", CLARA, por(CLARA, 1.04))
        for i in range(0 if malla.BAJO else 14):            # las losas del techo, ninguna igual
            x, y = m.r.uniform(-1, 1) * (a - .05), m.r.uniform(-1, 1) * (b - .04)
            m.bloque((cx + x, cy + y, zp + .128), (m.r.uniform(.09, .18), m.r.uniform(.07, .13), .018), "sillar", .006, m.r.uniform(-.08, .08), tono=por(CLARA, m.r.uniform(.84, 1.12)), sin=("z-",), jit=.006)
        for s in (-1, 1):
            m.mancha((cx + s * a * .7, cy - b - .05, zp), "chorro", .07, .35, 1.0)
        return zp + .128
    F.losa(m, F._rect(cx, cy, a + .050, b + .050), zp, .050, "sillar", CLARA, CLARA)
    A, B, H = F._rect(cx, cy, a + .035, b + .035), F._rect(cx, cy, a - .085, b - .10), .32
    F.faja(m, A, B, zp + .050, zp + .050 + H, "lajas", (.98, .82, .70), sombra=.9)
    F.losa(m, F._rect(cx, cy, a - .060, b - .075), zp + .050 + H, .045, "sillar", CLARA, CLARA)
    pend = V((0, -H, -.135)).normalized()
    for s in (-1, 0, 1):                                    # tres caras de estuco en el faldón
        w, q = (.24, .22) if s == 0 else (.17, .16)
        c = V((cx + s * a * .60, cy - b - .035 + .135 * .52, zp + .05 + H * .52))
        up, n = V((0, .135, H)).normalized(), V((0, -H, .135)).normalized()
        r = [c + V((x * w / 2, 0, 0)) + up * (y * q / 2) + n * .034 for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        aw, ah = ancho_reg("mascaron") - .02, alto_reg("mascaron") - .02
        m.cara(r, [uvr("mascaron", *g) for g in ((.01, ah), (aw, ah), (aw, .01), (.01, .01))], n, (1.15, 1.10, 1.02))
        for i in range(4):
            u, v = r[i], r[(i + 1) % 4]
            m.cara([u, v, v - n * .036, u - n * .036], [uvr("sillar", *g) for g in ((.1, .1), (.3, .1), (.3, .14), (.1, .14))], (u + v) / 2 - c - n * .034, por(CLARA, .85))
    del pend
    return zp + .095 + H


@pieza
def plumeros(m, cx, cy, z, a, b):
    """Un mástil con plumas de quetzal en cada esquina del templete de arriba: se ven contra el cielo."""
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        p = V((cx + sx * (a + .085), cy + sy * (b + .075), z))
        h = .50 if sy < 0 else .56
        m.tubo(p, p + ARRIBA * h, .017, .013, 6, tono=por(Y.PALO, .9), caps=(False, False))
        m.torno(p + ARRIBA * (h * .74), [(.028, 0), (.040, .02), (.030, .05)], 8, "manto", 1.0)
        F.collar(m, p + ARRIBA * h * .86, ARRIBA, .010, .23, .075, 9, ((VERDE, None), (VERDE, None), (ROJA, None)), .55, True)


def cresta(m, cx, cy, z, cae):
    M = m.M
    m.M = M @ Matrix.Translation((cx, cy, z)) @ Matrix.Scale(1.12, 4)
    F.cresteria(m, 0, 0, 0, cae)
    m.M = M


# ---------- lo de alrededor ----------
@pieza
def ofrendas(m):
    """Al pie de la escalera y arriba, lo que trae la gente: maíz, tinajas, telas dobladas. Y la estela de la plaza."""
    with Y.puesto(m, .83, -1.24, 0, 8):                     # la estela, con su altar redondo
        w, g, h = .27, .10, .66
        m.bloque((0, .05, h / 2), (w, g, h), "sillar", .018, tono=(.86, .84, .76), sin=("z-", "y-"), jit=.008)
        aw, ah = ancho_reg("glifos") - .02, alto_reg("glifos") - .02
        r = [V((x * w / 2, -.004, z)) for x, z in ((-1, .02), (1, .02), (1, h - .01), (-1, h - .01))]
        m.cara(r, [uvr("glifos", *q) for q in ((.01, ah), (aw, ah), (aw, .01), (.01, .01))], (0, -1, 0), (1.12, 1.10, 1.0))
        m.torno((0, -.24, 0), [(.115, 0), (.125, .03), (.120, .085), (.001, .090)], 14, "sillar", (.92, .88, .78))
        Y.olla(m, .03, -.24, .034)
    m.mancha(V((.83, -1.25, .66)), "chorro", .16, .5, 1.0)
    for x, y, r in ((CX - .20, -2.0, .050), (CX + .73, -1.64, .058), (CX + .86, -1.56, .044), (CX - .80, -1.55, .055)):
        Y.olla(m, x, y, r)
    for x, y in ((CX + .74, -1.78), (CX - .82, -1.41)):     # las canastas de maíz, colmadas
        Y.canasto(m, x, y, .070, .075)
        n = 6 if malla.BAJO else 10
        c = V((x, y, .105))
        for i in range(n):
            u, v = (c + V((math.cos(6.2832 * k / n) * .062, math.sin(6.2832 * k / n) * .062, -.03)) for k in (i, i + 1))
            m.cara([u, v, c], [uvr("mazorcas", .3 + q.x - x, .25 + q.y - y) for q in (u, v, c)], (u + v) / 2 - c + ARRIBA * .1, (1.2, 1.1, .95))
    for i in range(0 if malla.BAJO else 6):                 # mazorcas sueltas, en los primeros escalones y al pie de cada serpiente
        a = m.r.uniform(0, 3.1)
        p = V((CX + m.r.uniform(-.7, .7), m.r.uniform(-1.98, -1.86), .018))
        d = V((math.cos(a), math.sin(a), 0)) * .040
        m.tubo(p - d, p + d, .015, .008, 6, "mazorcas", (1.25, 1.1, .9))


@pieza
def mata(m, c, h):
    """Un mechón de pasto. Como objetos.yuyo, pero verde hasta el pie: contra la piedra clara, el otro se veía gris."""
    c, g = V(c), m.r.uniform(.8, 1.25)
    for _ in range(3 if malla.BAJO else 7):
        a = m.r.uniform(0, 6.28)
        d = V((math.cos(a), math.sin(a), 0))
        lat, b = V((-d.y, d.x, 0)) * h * m.r.uniform(.07, .12), c + d * m.r.uniform(0, h * .3)
        p, u, nn = b + d * h * m.r.uniform(.2, .6) + ARRIBA * h * m.r.uniform(.6, 1.1), m.r.uniform(.02, .4), (ARRIBA + d * .3).normalized()
        t = por((1.08, 1.0, .62), g)
        for s in (1, -1):
            m.cara([b - lat, b + lat, p], [uvr("hoja", u, .12), uvr("hoja", u + .04, .12), uvr("hoja", u + .02, .02)], d * s, [por(t, .5)] * 2 + [t], normales=[nn] * 3)


@pieza
def yuyos(m):
    """Lo que crece donde se junta tierra, en las cornisas y al pie, a manchones; y las piedras que ya cayeron."""
    a, b = CUERPOS[0][:2]
    for x, y, z in ((CX + .80, CY - .82, .98), (CX + .84, CY - .10, .98), (CX - .82, CY - .60, .98), (CX + .57, CY - .56, 1.56), (CX - .60, CY - .20, 1.56), (CX + .60, CY + .35, 1.56), (CX - .20, CY + .62, 1.56),
                    (CX + .36, CY - .34, 2.08), (1.74, -.75, .87), (1.72, .45, .87), (-1.74, -.55, .99), (-1.12, .60, .99), (.80, -.78, .87), (1.10, .05, 1.42)):
        for _ in range(1 if malla.BAJO else 3):
            mata(m, (x + m.r.uniform(-.05, .05), y + m.r.uniform(-.05, .05), z), m.r.uniform(.05, .11))
    pies = [(CX + s * m.r.uniform(.2, .9), CY + b + .03) for s in (-1, 1, 1, -1)] + [(ESTE[0] + ESTE[2] + .02, y) for y in (-.7, -.2, .4)] + [(OESTE[0] - OESTE[2] - .01, y) for y in (-.4, .5)] + \
        [(ESTE[0] + x, ESTE[1] - ESTE[3] - .02) for x in (-.42, .44)] + [(OESTE[0] + .30, OESTE[1] - OESTE[3] - .02), (CX + .75, -.90), (.45, 1.15), (-1.2, .85)]
    for x, y in pies:
        for _ in range(m.r.choice((2, 3, 4))):
            mata(m, (x + m.r.uniform(-.09, .09), y + m.r.uniform(-.03, .03), 0), m.r.uniform(.06, .14))
        if m.r.random() < .7:
            m.roca((x + m.r.uniform(-.1, .1), y + m.r.uniform(-.02, .04), .008), m.r.uniform(.03, .055), .7, m.r.uniform(.6, .95))


# ---------- el daño ----------
@pieza
def pedazos(m, lista, n):
    """Bloques rotos, donde fueron a parar: (x, y, z, tamaño)."""
    for x, y, z, w in lista:
        reg = m.r.choice(("sillar", "sillar", "cenefa", "lajas"))
        m.bloque((x, y, z + w * .2), (w, w * m.r.uniform(.5, .8), w * m.r.uniform(.4, .65)), reg, .014, m.r.uniform(0, 3), (m.r.uniform(-.5, .5), m.r.uniform(-.4, .4)), tono=por((1.0, .92, .80), m.r.uniform(.75, 1.05)), jit=.014)
        for _ in range(1 if malla.BAJO else n):
            m.roca((x + m.r.uniform(-.10, .10), y - m.r.uniform(-.04, .12), z + .006), m.r.uniform(.018, .042), .7, m.r.uniform(.6, .95))


def quebrado(m, z):
    """Dañada: los muñones de la cresta, y los pedazos en los escalones y al pie."""
    for x, h, a in ((.12, .06, .06), (.20, .11, .06), (.27, .04, .06), (-.06, .04, .08), (.04, .07, .07)):
        z0 = .275 if abs(x) < .10 else .065
        m.bloque((CX + x, CY + .02, z + z0 + h / 2), (a, .062, h), "sillar", .010, .05, (.06, x), tono=por(CLARA, .84), sin=("z-",), jit=.012)
    pedazos(m, [(CX + .38, CY - .36, 2.08, .14), (CX + .62, CY - .50, 1.56, .17), (CX + .50, CY - .66, 1.56, .11), (CX + .74, CY - .88, .98, .18), (CX + .92, CY - .40, .98, .13), (CX + .28, CY - .92, .98, .14),
                (CX + .66, -1.10, .02, .20), (CX + .80, -1.02, .02, .13), (CX + .05, -1.12, 1.10, .12)], 3)


def derrumbada(m):
    """Muy dañada: se vino abajo la esquina del este, y el escombro tapa los dos escalones de abajo."""
    r = m.r
    lista = []
    for i in range(16 if malla.BAJO else 30):
        f = r.random()
        x, y = CX + .50 + .42 * f + r.uniform(-.10, .10), CY - .52 - .40 * f + r.uniform(-.08, .08)
        z = 1.56 if f < .25 else 1.27 if f < .45 else .98 if f < .85 else .60
        lista.append((x, y, z, r.uniform(.09, .20)))
    pedazos(m, lista, 1)


@pieza
def mastil(m, x, y, z):
    """El asta de la bandera, detrás del templete: la cresta no se ve de atrás, y las bandas, desde lejos, no alcanzan. Es la del fuerte, sobre un pie de piedra."""
    m.bloque((x, y, z + .05), (.15, .15, .11), "sillar", .012, .1, tono=por(CREMA, .95), sin=("z-",))
    m.tubo((x, y, z + .08), (x, y, z + .46), .019, .017, 7, tono=(1.10, .84, .62), caps=(False, False))
    top = m.M @ V((x, y, z + .46))
    F.asta(m, top)
    return top


LUGARES = {}


def armar():
    m, sano, ruina, peor = Malla(2400), Malla(2401), Malla(2402), Malla(2403)
    todas = (m, sano, ruina, peor)
    for q in todas:
        q.M = O.en(0, 0, GIRO)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    piramide(m); van("pirámide")
    plataformas(m); van("plataformas")
    w, y0 = .34, -1.90
    y1 = CY - CUERPOS[2][1] + .10
    escalera(m, CX, y0, y1, TOPE, w, 22, .085, .045, fondo=CY - .60)
    escalera(m, ESTE[0] - .04, ESTE[1] - ESTE[3] - .54, ESTE[1] - ESTE[3] + .20, ESTE[4], .30, 10, .040, .040)
    escalera(m, OESTE[0], OESTE[1] - OESTE[3] - .55, OESTE[1] - OESTE[3] + .22, OESTE[4], .24, 11, .040, .040); van("escaleras")
    llamas = [macizo(m, CX + s * .50) for s in (-1, 1)]; van("macizos")
    for s in (-1, 1):
        x = CX + s * (w / 2 + .043)
        lomo(m, x, y0, y1 - .06, TOPE - .05, .045)
        cabeza(m, (x + s * .035, y0 + .02, .090), .37, s * 9)
    van("serpientes")
    tx, ty = CX, CY + .02
    zt = capilla(m, tx, ty, TOPE, .335, .275, .37, (3, .135), True)
    plumeros(m, tx, ty, TOPE, .335, .275); van("templo")
    ze = capilla(m, ESTE[0] - .02, ESTE[1] + .13, ESTE[4], .285, .235, .36, (1, .17))
    zo = capilla(m, OESTE[0] + .01, OESTE[1] + .15, OESTE[4], .255, .215, .34, (1, .15)); van("templetes")
    ofrendas(m)
    yuyos(m); van("alrededor")
    cresta(m, tx, ty + .02, zt, False)
    cresta(sano, tx, ty + .02, zt, True); van("cresta")
    asta = mastil(m, tx, ty + .37, TOPE); van("mástil")
    quebrado(ruina, zt)
    derrumbada(peor)
    print("  " + ", ".join(cuenta), flush=True)
    for q in todas:
        q.deformar(.012, 1.5, 3)
    m.hornear(32, otras=(sano,), sem=3)
    for q in todas[1:]:
        q.hornear(32, otras=(m,), sem=3)
    G = m.M
    LUGARES.update({"Antorcha1": G @ llamas[0], "Antorcha2": G @ llamas[1], "Copal": G @ V((tx, ty - .30, TOPE + .30)), "CopalEste": G @ V((ESTE[0] - .02, ESTE[1] - .12, ESTE[4] + .22)),
                    "fuego_1": G @ V((tx, ty, zt + .05)), "fuego_2": G @ V((ESTE[0], ESTE[1] + .13, ze + .02)), "fuego_3": G @ V((OESTE[0], OESTE[1] + .1, zo + .02)), "asta": asta})
    return {"sede": m, "sano_cresta": sano, "dano1_quebrado": ruina, "dano2_derrumbe": peor}


def bandera():
    ob.bandera(l=.95, h=.40, reg="insignia", cola=.0).objeto("bandera", "normando_viento").location = LUGARES["asta"] + ARRIBA * 1.13 + V((.012, 0, 0))


if __name__ == "__main__":
    import sede_obra
    # la bandera cae con su asta; las llamas se apagan apenas se mueve lo suyo
    sede_obra.PRENDIDOS = lambda: {"bandera": (LUGARES["asta"] + ARRIBA * 1.13, True), **{n: (LUGARES[n], False) for n in ("Antorcha1", "Antorcha2")}}
    taller.sacar("maya_sede", armar, (1024, 1024), 3, extras=bandera, salida=etnia.carpeta(D), huella=(4, 4), obras=taller.con_obra({"sede": sede_obra}, sys.modules[__name__], F, Y, O, ob))
    taller.anotar("edificios/edificio1_2.tscn", {k: v for k, v in LUGARES.items() if k != "asta" and not k.startswith("fuego_")})
