"""Las piezas con que se arma todo lo mogol: el techo arqueado de teja moteada, las paredes encaladas con su pie de tierra roja, los arcos lobulados, el
balcón cubierto (jharokha), el alero de piedra (chhajja), el pretil con la banda del reino y el templete de cúpula (chhatri).

De dónde sale: la silueta, de las doce casas del mapa (I_TOWN.RES), que son todas de cal blanca, con marcos de madera parda y un techo grande, oscuro y
moteado de tejas rosadas; las altas, con un techo por piso o en ele. La arenisca rosada, la cúpula de bulbo con gajos, el templete y la banda del color del
reino en la cornisa, de la sede, su lámina y el retrato. La historia pone lo demás: la teja de campo (khaprail), la cal y la tierra roja (geru) son de las
aldeas del norte de la India; el techo de cumbrera y aleros arqueados (bangla) nació en las chozas de caña de Bengala, y los mogoles lo llevaron a sus
palacios en el siglo XVII. Se importa después de etnia.abrir(). GPL-3.0-or-later. Parte de 7k-moderno.
"""
import contextlib
import math

from mathutils import Matrix

import casas as C
import comunes as K
import datos
import malla
from malla import ARRIBA, Malla, V, alto_reg, ancho_reg, pieza, por, ruido, terna, uvr

# ---------- tonos: multiplican a la franja ----------
TEJA, TEJA_PARDA, TEJA_VIEJA = (.235, .224, .210), (.250, .223, .195), (.215, .213, .207)
CABALLETE = (.62, .48, .41)                                      # las tejas de la cumbrera y del borde, más claras y rosadas, como en el dibujo
CAL, CREMA = (1.78, 1.74, 1.68), (1.74, 1.62, 1.44)                # paredes
MARMOL = (1.80, 1.76, 1.68)
ARENISCA, PALIDA, OSCURA = (1.0, .98, .96), (1.14, 1.14, 1.12), (.74, .70, .68)
MARCO = (1.12, .76, .50)                                           # la madera parda de los marcos, que en el dibujo es lo único de color
BARRO = (1.02, .56, .36)                                           # cántaros de barro cocido, sobre "revoque"

PASO = 2048 / 448 / datos.COLUMNAS      # de una tapa a la siguiente
HILADA = 1.0 / datos.HILADAS            # lo que se ve de cada teja
lados = C.lados


@contextlib.contextmanager
def en(m, lado, x=0.0, z=0.0):
    """Adentro, el origen está sobre esa pared, a x de su esquina y a z del suelo; X corre a lo largo y -Y es para afuera."""
    o, d, _ = lado
    antes, p = m.M, o + d * x + ARRIBA * z
    m.M = antes @ Matrix.Translation(p) @ Matrix.Rotation(math.atan2(d.y, d.x), 4, "Z")
    try:
        yield
    finally:
        m.M = antes


# ---------- techos ----------
@pieza
def pano(m, g, izq, der, S, tono=TEJA, esp=.034, curvo=True, faltan=.012):
    """Un agua de teja. g(x, t) = el punto de abajo, con x a lo largo del alero y t de 0, arriba, a 1, en el alero. izq y der = hasta dónde llega x de cada
    lado, (arriba, en el alero). S = el largo de la caída. Las canales son un paño; las tapas van sueltas, una arriba de cada columna pintada."""
    t, W = terna(tono), der[1] - izq[1]
    n = max(3, round(W / PASO))
    a, u0 = W / n, m.r.randrange(datos.COLUMNAS - n) * PASO
    S = min(S, .985)
    lado = lambda q, k: q[0] + (q[1] - q[0]) * k
    uv = lambda x, k: uvr("khaprail", u0 + (x - izq[1]) / a * PASO, .006 + S * min(1, k))

    def marco(x, k):
        e = .01
        dx, dt = (g(x + e, k) - g(x - e, k)).normalized(), g(x, min(1, k + e)) - g(x, max(0, k - e))
        nn = dx.cross(dt).normalized()
        return g(x, k), dx, nn if nn.z > 0 else -nn

    def canal(i, j):
        k = j / nv
        x = lado(izq, k) + (lado(der, k) - lado(izq, k)) * i / nu
        p, _, nn = marco(x, k)
        return p + nn * esp, uv(x, k), por(t, .92)
    nu, nv = ((6, 2) if curvo else (2, 1)) if malla.BAJO else (max(4, n // 2), 5)
    m.grilla(canal, nu, nv)
    for i in range(nu):                                     # el borde del alero, y lo de abajo
        x0, x1 = (izq[1] + W * f / nu for f in (i, i + 1))
        q = [marco(x, 1) for x in (x0, x1)]
        m.cara([q[0][0] + q[0][2] * esp, q[1][0] + q[1][2] * esp, q[1][0], q[0][0]], [uvr("viga", *p) for p in ((x0 + 2, .02), (x1 + 2, .02), (x1 + 2, .05), (x0 + 2, .05))], g(0, 1) - g(0, .5), (.55, .42, .32))
        if not malla.BAJO:
            y0, y1 = (lado(izq, .3) + (lado(der, .3) - lado(izq, .3)) * f / nu for f in (i, i + 1))
            m.cara([q[0][0], q[1][0], g(y1, .3), g(y0, .3)], [uvr("tabla", *p) for p in ((.1, .02), (.3, .02), (.3, .2), (.1, .2))], -q[0][2], (.34, .29, .25))
    azar = [[(m.r.random(), m.r.uniform(-1, 1), m.r.uniform(-1, 1), m.r.uniform(.86, 1.16)) for _ in range(datos.HILADAS)] for _ in range(n)]
    for k in range(n):
        x = izq[1] + a * (k + .5)
        nace = 0.0
        for q, s in ((izq, -1), (der, 1)):                  # en un faldón que se angosta, cada una nace donde corta la limatesa
            if s * x > s * q[0] + 1e-6:
                nace = max(nace, (x - q[0]) / (q[1] - q[0]))
        if nace > .93:
            continue

        def tapa(t0, t1, r0, r1, sube, tuerce, tt, segs, caras):
            def f(i, j):
                k_, an = t0 + (t1 - t0) * i / segs, math.pi * j / caras
                r = r0 + (r1 - r0) * i / segs
                p, dx, nn = marco(x, k_)
                c = math.cos(an)
                return (p + dx * (c * r + tuerce * (i / segs - .5)) + nn * (esp - .003 + sube * i / segs + math.sin(an) * r * .92),
                        uvr("khaprail", u0 + (k + .5 + .30 * c) * PASO, .006 + S * min(1, k_)), por(t, tt * (.80 + .30 * math.sin(an))))
            m.grilla(f, segs, caras)
        if malla.BAJO:
            tapa(nace, 1.02, a * .40, a * .40, 0, 0, 1.06, 2 if curvo else 1, 3)
            continue
        h = HILADA / S
        for j in range(int(nace / h), math.ceil(1 / h - .2)):
            sale, tu, su, to = azar[k][j]
            if sale > faltan:
                tapa(max(nace, j * h), min(1.025, (j + 1.12) * h), a * .35, a * .44, .010 + .004 * su, .008 * tu, to, 1, 3)


def cumbrera(m, pts, r=.046, cal=False, tono=None):
    """El caballete, una limatesa o el borde de un hastial: tejas apoyadas en cal, o todo encalado."""
    K.lomo(m, pts, r, "revoque" if cal else "khaprail", tono or (MARMOL if cal else CABALLETE))


@pieza
def remate(m, c, h=.13, tono=PALIDA, reg="arenisca"):
    """Kalash: el cantarito con punta de arriba de un techo."""
    k = h / .13
    m.torno(c, [(.020 * k, 0), (.030 * k, .014 * k), (.012 * k, .032 * k), (.030 * k, .056 * k), (.024 * k, .076 * k), (.009 * k, .090 * k), (.001, .13 * k)], 9, reg, tono)


class _Techo:
    """alto(x, y) = la altura de abajo del techo en ese punto: hasta ahí suben las paredes. zr = la cumbrera."""

    def __init__(s, alto, zr):
        s.alto, s.zr = alto, zr


def dos_aguas(m, w, d, zb, pend, eje="x", arco=.035, panza=.0, alero=.09, hastial=.08, esp=.034, tono=TEJA, cal=False, remates=0, cx=0.0, cy=0.0, r=.046):
    """El techo de los dibujos: a dos aguas, con la cumbrera a lo largo de "x" o de "y". arco = cuánto bajan las puntas de la cumbrera y de los aleros: .035
    es un techo viejo, .15 o más un bangla. panza = cuánto se dobla para abajo cada agua (al revés que los de China). cal = bordes encalados."""
    largo, hondo = (w, d) if eje == "x" else (d, w)
    A, B = largo / 2 + hastial, hondo / 2 + alero
    cae = lambda q: pend * B * (q + panza * (q * q - q))
    zr = zb + cae(hondo / 2 / B)
    z = lambda u, v: zr - cae(min(1.3, abs(v) / B)) - arco * (u / A) ** 2 * (1 + .3 * min(1.3, abs(v) / B))
    lleva = (lambda u, v, e=0.0: V((cx + u, cy + v, z(u, v) + e))) if eje == "x" else (lambda u, v, e=0.0: V((cx - v, cy + u, z(u, v) + e)))
    S = sum(math.hypot(B / 8, cae((i + 1) / 8) - cae(i / 8)) for i in range(8))
    hy = math.hypot(1, pend)
    curvo = arco > .08
    for sg in (-1, 1):
        pano(m, lambda x, t: lleva(x, sg * B * t), (-A, -A), (A, A), S, tono, esp, curvo or panza > 0)
        nb = (2 if panza else 1) if malla.BAJO else 5
        for u in (-A, A):                                   # el borde del hastial
            q = [lleva(u, sg * B * (.02 + .985 * i / nb)) for i in range(nb + 1)]
            cumbrera(m, [p + ARRIBA * (esp * hy * .72) for p in q], .034 if cal else .030, cal)
            fuera = lleva(u, 0) - lleva(0, 0)
            for a, b in zip(q, q[1:]):
                m.cara([a, b, b + ARRIBA * esp * hy, a + ARRIBA * esp * hy], [uvr("revoque" if cal else "viga", *p) for p in ((.1, .03), (.3, .03), (.3, .06), (.1, .06))], V((fuera.x, fuera.y, 0)), CAL if cal else (.62, .46, .34))
    n = (6 if curvo else 2) if malla.BAJO else 10
    cumbrera(m, [lleva(A * 1.02 * (2 * i / n - 1), 0, esp * hy * .62) for i in range(n + 1)], r, cal)
    for i in range(remates):
        u = 0 if remates == 1 else A * .86 * (2 * i / (remates - 1) - 1)
        remate(m, lleva(u, 0, esp * hy * .62 + r * .8), .14 if abs(u) < .01 else .11, MARMOL if cal else PALIDA, "revoque" if cal else "arenisca")
    return _Techo((lambda x, y: z(x - cx, y - cy)) if eje == "x" else (lambda x, y: z(y - cy, cx - x)), zr)


def cuatro_aguas(m, w, d, zb, pend, arco=.10, panza=.45, alero=.10, esp=.034, tono=TEJA, cal=False, cx=0.0, cy=0.0, punta=True):
    """Chala de cuatro aguas: cuatro paños con panza y los aleros arqueados, que se juntan en la punta. w >= d."""
    A, B = w / 2 + alero, d / 2 + alero
    r = max(0.0, A - B)
    cae = lambda t: pend * B * (t + panza * (t * t - t))
    zr = zb + cae(d / 2 / B)
    baja = lambda s, t: cae(t) + arco * min(1.1, abs(s)) ** 2 * max(0, t) ** 1.5
    S = sum(math.hypot(B / 8, cae((i + 1) / 8) - cae(i / 8)) for i in range(8))
    hy = math.hypot(1, pend)
    for giro in range(4):
        c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[giro]
        k = r if giro % 2 == 0 else 0.0                     # sólo las aguas largas llegan a la cumbrera
        sale = 0.0 if giro % 2 == 0 else r

        def g(x, t):
            v = -(sale + B * t)
            return V((cx + x * c - v * s, cy + x * s + v * c, zr - baja(x / max(1e-3, k + B * t), t)))
        pano(m, g, (-k, -k - B), (k, k + B), S, tono, esp)
        n = 3 if malla.BAJO else 7
        for sg in ((-1, 1) if giro % 2 == 0 else ()):       # las limatesas
            cumbrera(m, [g(sg * (k + B * t), t) + ARRIBA * (esp * hy * .60) for t in (i / n for i in range(n + 1))], .038, cal)
    if r > .02:
        cumbrera(m, [V((cx - r, cy, zr + esp * hy * .6)), V((cx + r, cy, zr + esp * hy * .6))], .044, cal)
    if punta:
        remate(m, V((cx, cy, zr + esp * hy * .7)), .19, MARMOL if cal else PALIDA, "revoque" if cal else "arenisca")

    def alto(x, y):
        x, y = abs(x - cx), abs(y - cy)
        ts, te = y / B, (x - r) / B
        t = max(ts, te, 1e-3)
        return zr - baja(x / (r + B * t) if ts >= te else y / (B * t), t)
    return _Techo(alto, zr)


def faldon(m, w, d, z, sale=.13, cae=.10, caras="seno", cx=0.0, cy=0.0, arco=.0, esp=.030, tono=TEJA, cal=False, bordes=True):
    """El techo de una vuelta que en los dibujos separa los dos pisos. z = donde se apoya en la pared. caras = de qué lados va, de "seno"; con una sola es
    el techo de una galería o un colgadizo."""
    S = math.hypot(sale, cae)
    for k, (o, dr, L) in zip("seno", lados(w, d, cx, cy)):
        if k not in caras:
            continue
        i = "seno".index(k)
        ant, sig = ("seno"[(i + q) % 4] in caras for q in (-1, 1))
        n = dr.cross(ARRIBA)
        g = lambda x, t: o + dr * x + n * (sale * t) + ARRIBA * (z - cae * t - arco * (2 * x / L - 1) ** 2 * t)
        pano(m, g, (0, -sale if ant else 0), (L, L + sale if sig else L), S, tono, esp, curvo=arco > .03)
        alza = ARRIBA * (esp * 1.1)
        for x0, x1, hay in ((0, -sale, ant), (L, L + sale, sig)):
            if hay and x0 == 0:
                cumbrera(m, [g(x0, 0) + alza, g(x1, 1) + alza], .030, cal)
            elif not hay and bordes:
                cumbrera(m, [g(x0, 0) + alza * .8, g(x0, 1) + alza * .8], .026, cal)
        cumbrera(m, [g(L * f, 0) + alza * 1.25 + n * .012 for f in (-.01, .25, .5, .75, 1.01)], .034, True)          # donde se junta con la pared, un lomo de cal


# ---------- paredes ----------
def muros(m, w, d, z0, alto, tono=CAL, sur=(), este=(), norte=(), oeste=(), cx=0.0, cy=0.0, reg="revoque", fondo=.06, sin="", mete=.014):
    """Las cuatro paredes de un piso. alto = una altura, o la función alto de un techo: la pared sube hasta tocarlo, aunque sea arqueado.
    Huecos: ("p" puerta | "v" ventana | "a" arco lobulado | "h" nada, x, z desde z0, ancho, alto, {opciones})."""
    for k, lado, hs in zip("seno", lados(w, d, cx, cy), (sur, este, norte, oeste)):
        if k in sin:
            continue
        o, dr, L = lado
        o = o + ARRIBA * z0
        if callable(alto):
            h = lambda x: alto(o.x + dr.x * x, o.y + dr.y * x) - z0 + mete
            H = max(h(L * i / 12) for i in range(13))
            # un hueco de nada en el medio: que la pared tenga ahí un punto, y no le falte la punta al hastial
            m.muro(o, dr, L, H, reg, [q[1:5] for q in hs] + [(L * f, 0, 0, 0) for f in (.25, .5, .75)], tono=terna(tono), fondo=fondo, corte=h)
        else:
            m.muro(o, dr, L, alto - z0, reg, [q[1:5] for q in hs], tono=terna(tono), fondo=fondo)
        for q in hs:
            op = q[5] if len(q) > 5 else {}
            if q[0] == "p":
                C.puerta(m, o, dr, *q[1:5], **{"arco": False, "umbral": False, "tono": 1.05, "fondo": .026, **op})
            elif q[0] == "v":
                C.ventana(m, o, dr, *q[1:5], **{"postigos": False, "viga": .032, **op})
                x, z, a, b = q[1:5]                         # lo oscuro empieza enseguida: si no, se ve el antepecho blanco al sol
                m.cara([o + dr * (x + i * a) + ARRIBA * (z + j * b) - dr.cross(ARRIBA) * .020 for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))],
                       [uvr("hueco", *k) for k in ((.1, .1), (.2, .1), (.2, .03), (.1, .03))], dr.cross(ARRIBA), (.9, .8, .7))
            elif q[0] == "a":
                arco(m, (o, dr, L), *q[1:5], **op)


def pie_rojo(m, w, d, z=0.0, alto=.12, cx=0.0, cy=0.0, puertas=(), reg="guarda", sale=.006, tono=1.0):
    """La faja de tierra roja al pie de la pared. puertas = [(pared de "seno", de x, a x)]."""
    a = alto_reg(reg) - .002
    for k, (o, dr, L) in zip("seno", lados(w + 2 * sale, d + 2 * sale, cx, cy)):
        cortes = sorted((x0, x1) for q, x0, x1 in puertas if q == k)
        x = 0.0
        for x0, x1 in [*cortes, (L, L)]:
            if x0 - x > .02:
                m.cara([o + dr * x + ARRIBA * z, o + dr * x0 + ARRIBA * z, o + dr * x0 + ARRIBA * (z + alto), o + dr * x + ARRIBA * (z + alto)],
                       [uvr(reg, *p) for p in ((x, a), (x0, a), (x0, .001), (x, .001))], dr.cross(ARRIBA), terna(tono))
            x = x1


@pieza
def losa(m, x, y, z0, w, d, h, reg="arenisca", tono=ARENISCA, talla=None):
    """Una plataforma o un escalón: la cara de arriba y las cuatro de costado, de una sola piedra. talla = la franja de los costados."""
    t, u, al = terna(tono), m.r.uniform(0, 3), alto_reg(reg) - .02
    k = min(1.0, al / d)
    q = [V((x + a * w / 2, y + b * d / 2, z0 + h)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    m.cara(q, [uvr(reg, u + (a + 1) / 2 * w, .01 + (1 - b) / 2 * d * k) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], ARRIBA, por(t, 1.06))
    r2 = talla or reg
    a2 = min(h, alto_reg(r2) - .004) if not talla else alto_reg(r2) - .004
    for o, dr, L in lados(w, d, x, y):
        o = o + ARRIBA * z0
        m.cara([o, o + dr * L, o + dr * L + ARRIBA * h, o + ARRIBA * h], [uvr(r2, *p) for p in ((u, .002 + a2), (u + L, .002 + a2), (u + L, .002), (u, .002))], dr.cross(ARRIBA), t)


@pieza
def escalones(m, x, y, n=2, w=.30, h=.045, hondo=.07, tono=PALIDA):
    """Suben hacia el norte; (x, y) = el medio del de más arriba, contra la pared."""
    for k in range(n):
        losa(m, x, y - hondo * (n - 1 - k) / 2 - hondo / 2, 0, w + .03 * (n - 1 - k), hondo * (n - k), h * (k + 1), tono=por(tono, m.r.uniform(.94, 1.04)))


# ---------- piedra labrada ----------
@pieza
def arco(m, lado, x, z, w, h, marco=.034, reg="arenisca", tono=ARENISCA, sale=.014, arriba=None, umbral=True, lobulos=3):
    """La cara de piedra de un hueco, cortada en arco de lóbulos que termina en punta. Va arriba de un hueco rectangular de la pared. arriba = hasta dónde sube
    la piedra; umbral = con la piedra de abajo."""
    o, d, _ = lado
    n, t = d.cross(ARRIBA), terna(tono)
    p = lambda a, b, c=sale: o + d * (x + a) + ARRIBA * (z + b) + n * c
    Z = h + (marco * 1.3 if arriba is None else arriba)
    pie = max(.02, h - w * .66)                       # donde nace el arco
    pts = [(0.0, pie)]
    if malla.BAJO:
        pts += [(w * .11, pie + (h - pie) * .48), (w * .30, pie + (h - pie) * .80), (w * .5, h)]
    else:
        for k in range(lobulos):                      # cada lóbulo es una panza entre dos dientes
            f0, f1 = k / lobulos, (k + 1) / lobulos
            q = [(w * .5 * (1 - math.cos(math.pi / 2 * f)) + .0, pie + (h - pie) * math.sin(math.pi / 2 * f) ** 1.05) for f in (f0, f1)]
            for i in range(1, 5):
                f, s = i / 4, .020 * math.sin(math.pi * i / 4) * (w / .24)
                pts.append((max(pts[-1][0], q[0][0] + (q[1][0] - q[0][0]) * f - s * (f0 + f1) / 2 * .5), q[0][1] + (q[1][1] - q[0][1]) * f + s * (.4 + .6 * (f0 + f1) / 2)))
    pts += [(w - a, b) for a, b in pts[-2::-1]]
    u, al = m.r.uniform(0, 3), alto_reg(reg) - .012
    uv = lambda a, b: uvr(reg, u + a + marco, .006 + min(al, Z - b))
    for a0, a1 in ((-marco, 0), (w, w + marco)):      # las jambas
        m.cara([p(a0, 0), p(a1, 0), p(a1, Z), p(a0, Z)], [uv(a, b) for a, b in ((a0, 0), (a1, 0), (a1, Z), (a0, Z))], n, t)
    for (a0, b0), (a1, b1) in zip(pts, pts[1:]):
        if a1 - a0 > 1e-5:
            m.cara([p(a0, b0), p(a1, b1), p(a1, Z), p(a0, Z)], [uv(a, b) for a, b in ((a0, b0), (a1, b1), (a1, Z), (a0, Z))], n, t)
        if not malla.BAJO:                            # el canto del corte
            m.cara([p(a0, b0), p(a1, b1), p(a1, b1, -.022), p(a0, b0, -.022)], [uvr(reg, u, .1), uvr(reg, u + .04, .1), uvr(reg, u + .04, .13), uvr(reg, u, .13)], V((0, 0, -1)) + d * (1 if a0 < w / 2 else -1) * .5, por(t, .62))
    for a, b, c, e, h_ in ((-marco, 0, -marco, Z, -d), (w + marco, 0, w + marco, Z, d), (-marco, Z, w + marco, Z, ARRIBA)):
        m.cara([p(a, b), p(c, e), p(c, e, -.004), p(a, b, -.004)], [uvr(reg, u, .1), uvr(reg, u + .1, .1), uvr(reg, u + .1, .12), uvr(reg, u, .12)], h_, por(t, 1.05))
    if umbral:
        m.bloque(p(w / 2, -.012, sale * .8), (w + 2 * marco + .02, .044, .026), "piedra", .005, math.atan2(d.y, d.x), tono=por(terna(tono), (1.25, .92, .80)), sin=("y+",))
        m.mancha(p(w * .2, -.03, .004), "chorro", .04, .18, .5)


@pieza
def columna(m, c, h, r=.026, reg="arenisca", tono=PALIDA):
    """La columna de los palacios de Agra y Delhi: nace de un bulbo de hojas, se afina y termina en un capitel de loto."""
    c = V(c)
    if malla.BAJO:
        m.torno(c, [(r * 1.5, 0), (r * 1.25, h * .16), (r * .85, h * .5), (r * 1.4, h)], 7, reg, tono)
        return
    m.bloque(c + ARRIBA * .014, (r * 3.2, r * 3.2, .028), "piedra", .004, tono=por(tono, (1.2, .9, .78)), sin=("z-",))
    m.torno(c + ARRIBA * .028, [(r * .9, 0), (r * 1.35, h * .06), (r * 1.25, h * .13), (r * .92, h * .19), (r * 1.0, h * .22), (r * .78, h * .72), (r * .95, h * .75), (r * .76, h * .79), (r * 1.3, h - .05)], 10, reg, tono)
    m.bloque(c + ARRIBA * (h - .012), (r * 3.0, r * 3.0, .026), "piedra", .004, tono=por(tono, (1.2, .9, .78)))


@pieza
def alero_piedra(m, w, d, z, sale=.085, cae=.040, caras="seno", cx=0.0, cy=0.0, tono=PALIDA, mensulas=.15, esp=.016):
    """Chhajja: losas finas volcadas para afuera sobre ménsulas, que le dan sombra a la pared. A la distancia de juego es la raya que parte los pisos."""
    t = terna(tono)
    for k, (o, dr, L) in zip("seno", lados(w, d, cx, cy)):
        if k not in caras:
            continue
        i, n, u = "seno".index(k), dr.cross(ARRIBA), m.r.uniform(0, 3)
        e0, e1 = (sale if "seno"[(i + q) % 4] in caras else .0 for q in (-1, 1))
        q = [o + ARRIBA * z, o + dr * L + ARRIBA * z, o + dr * (L + e1) + n * sale + ARRIBA * (z - cae), o - dr * e0 + n * sale + ARRIBA * (z - cae)]
        uv = [uvr("arenisca", *p) for p in ((u + e0, .13), (u + e0 + L, .13), (u + e0 + L + e1, .24), (u, .24))]
        m.cara(q, uv, ARRIBA, por(t, 1.05))
        m.cara([p - ARRIBA * esp for p in q], uv, -ARRIBA, por(t, .5))
        m.cara([q[3], q[2], q[2] - ARRIBA * esp, q[3] - ARRIBA * esp], [uvr("arenisca", *p) for p in ((u, .02), (u + L, .02), (u + L, .036), (u, .036))], n, por(t, 1.1))
        for s, a, b in ((-1, 0, 3), (1, 1, 2)):
            m.cara([q[a], q[b], q[b] - ARRIBA * esp, q[a] - ARRIBA * esp], [uvr("arenisca", *p) for p in ((.1, .02), (.2, .02), (.2, .036), (.1, .036))], dr * s, por(t, .9))
        if mensulas and not malla.BAJO:
            c = max(2, round(L / mensulas))
            for j in range(c):
                p = o + dr * (L * (j + .5) / c) + ARRIBA * (z - esp)
                m.viga(p - n * .01 - ARRIBA * .040, p + n * sale * .72 - ARRIBA * (cae * .72 + .012), .022, .040, reg="piedra", tono=por(t, (.92, .66, .56)), caps=True, afinar=.7)


@pieza
def pretil(m, w, d, z, alto=.10, caras="seno", cx=0.0, cy=0.0, banda=True, g=.045, tono=PALIDA, piso=(1.20, 1.10, .98), pomos=True, cal=CAL):
    """La azotea de cal y su borde. banda = la faja lisa del color del reino que la sede lleva en la cornisa, entre dos molduras de piedra."""
    n_ = lambda k: "seno".index(k)
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2
    kk = min(1.0, .46 / d)
    m.cara([V((x0, y0, z)), V((x1, y0, z)), V((x1, y1, z)), V((x0, y1, z))], [uvr("revoque", *p) for p in ((1, .01 + d * kk), (1 + w, .01 + d * kk), (1 + w, .01), (1, .01))], ARRIBA, piso)
    for k, (o, dr, L) in zip("seno", lados(w, d, cx, cy)):
        if k not in caras:
            continue
        n, u, a = dr.cross(ARRIBA), m.r.randrange(8) / 7.0, dr
        s0, s1 = o + ARRIBA * (z - .012), o + ARRIBA * (z + alto)
        reg, v = ("banda", alto_reg("banda") - .002) if banda else ("revoque", alto)
        m.cara([p + n * .010 for p in (s0, s0 + dr * L, s1 + dr * L, s1)], [uvr(reg, *p) for p in ((u, v), (u + L, v), (u + L, .001), (u, .001))], n, (1.12, 1.12, 1.12) if banda else cal)
        m.cara([p - n * g for p in (s1, s1 + dr * L, s0 + dr * L, s0)], [uvr("revoque", *p) for p in ((u, .01), (u + L, .01), (u + L, .02 + alto), (u, .02 + alto))], -n, por(cal, .8))
        gi = math.atan2(dr.y, dr.x)
        for zz, h, s in ((z + alto + .010, .024, g + .030), (z - .014, .026, .030)):
            c = o + dr * (L / 2) + ARRIBA * zz - n * (g / 2 - .008 if h == .024 else -.006)
            m.bloque(c, (L + .03 - (.004 if n_(k) % 2 else 0), s, h), "arenisca", .005, gi, tono=tono, sin=("z-",) if h == .024 else ("y+",))
        for e in ((0, L) if pomos else ()):            # guldasta: un pomo de loto en cada esquina
            if (e == 0 and "seno"[(n_(k) - 1) % 4] in caras):
                continue
            p = o + dr * e - n * (g / 2) + a * (g / 2 * (1 if e == 0 else -1)) + ARRIBA * (z - .02)
            m.bloque(p + ARRIBA * (alto / 2 + .02), (g + .022, g + .022, alto + .05), "arenisca", .006, gi, tono=tono, sin=("z-",))
            m.torno(p + ARRIBA * (alto + .040), [(.014, 0), (.030, .016), (.028, .036), (.012, .056), (.001, .080)], 8, "revoque", MARMOL)


@pieza
def cupula(m, c, r, tono=MARMOL, gajos=16, reg="revoque", remata=True):
    """La cúpula de la sede: un bulbo con gajos que se angosta abajo y termina en punta."""
    P = [(.84, 0), (.97, .16), (1.0, .34), (.95, .56), (.80, .80), (.56, 1.02), (.30, 1.20), (.12, 1.33), (.02, 1.44)]
    P = P[::2] if malla.BAJO else P
    n = gajos if malla.BAJO else gajos * 2
    c, t, u, al = V(c), terna(tono), .37, alto_reg(reg) - .03      # el pedazo de cal más limpio y blanco de la franja
    k = min(1.0, al / (r * 1.9))

    def f(i, j):
        a, (q, z) = 2 * math.pi * i / n, P[j]
        s = (.034 if i % 2 else -.046) * min(1, q * 1.6)
        return c + V((math.cos(a) * r * (q + s), math.sin(a) * r * (q + s), z * r)), uvr(reg, u + a / 6.284 * .66, .01 + (1.44 - z) * r * k), por(t, 1.08 if i % 2 else .56)
    m.grilla(f, n, len(P) - 1, hacia=lambda p: V((p[0] - c.x, p[1] - c.y, .12 * r)))
    if remata:
        remate(m, c + ARRIBA * (1.40 * r), max(.10, r * .72), PALIDA)
    return c.z + 1.44 * r


@pieza
def templete(m, c, a, h, r=None, tono=PALIDA, base=.030, sale=.055):
    """Chhatri: cuatro columnas, un alero de losas y una cúpula. a = de columna a columna; h = lo que miden las columnas."""
    c = V(c)
    x, y, z = c
    losa(m, x, y, z, a + .10, a + .10, base, tono=tono)
    for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        columna(m, (x + i * a / 2, y + j * a / 2, z + base), h, .019, tono=tono)
    z += base + h
    losa(m, x, y, z, a + .055, a + .055, .034, tono=tono, talla="talla")
    if not malla.BAJO:                                 # abajo, a la sombra
        m.cara([V((x + i * a / 2, y + j * a / 2, z + .001)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("arenisca", *p) for p in ((0, .1), (.2, .1), (.2, .2), (0, .2))], -ARRIBA, (.45, .42, .40))
    alero_piedra(m, a + .055, a + .055, z + .046, sale, .034, cx=x, cy=y, tono=tono, mensulas=0)
    r = r or a * .52
    m.torno((x, y, z + .030), [(r * .98, 0), (r * .98, .035), (r * .84, .036)], 14, "talla" if not malla.BAJO else "arenisca", tono)
    return cupula(m, (x, y, z + .062), r)


@pieza
def balcon(m, lado, x, z, w, h, sale=.15, tela=None, tono=ARENISCA, techo=True):
    """Jharokha: el balcón cerrado de las casas de ciudad, colgado de la pared sobre un pie que se angosta, con su techito arqueado. (x, z) = el medio de su piso.
    tela = una franja del reino para colgar de la baranda."""
    with en(m, lado, x, z):
        t = terna(tono)
        for k, (f, hh) in enumerate(((.94, .034), (.70, .036), (.40, .040))):      # el pie, en tres vueltas
            m.bloque((0, -sale * f / 2, -.018 - .036 * k), (w * (.98 - .20 * k), sale * f, hh), "arenisca", .008, tono=por(t, .94 - .08 * k), sin=("y+", "z+"))
        losa(m, 0, -sale / 2, 0, w + .03, sale + .015, .022, tono=PALIDA)
        baranda = h * .34
        caja = ((V((-w / 2, -sale, 0)), V((1, 0, 0)), w), (V((w / 2, -sale, 0)), V((0, 1, 0)), sale), (V((-w / 2, 0, 0)), V((0, -1, 0)), sale))
        for k, (o, dr, L) in enumerate(caja):
            n = dr.cross(ARRIBA)
            q = lambda a, b, c=0.0: o + dr * a + ARRIBA * b + n * c
            m.cara([q(0, .02), q(L, .02), q(L, h), q(0, h)], [uvr("hueco", *p) for p in ((.1, .1), (.3, .1), (.3, .02), (.1, .02))], n, (.8, .7, .62))
            m.cara([q(0, .02, .010), q(L, .02, .010), q(L, baranda, .010), q(0, baranda, .010)], [uvr("celosia", *p) for p in ((.012, .012 + baranda), (.012 + min(L, .40), .012 + baranda), (.012 + min(L, .40), .012), (.012, .012))], n, por(t, 1.1))
            m.cara([q(0, baranda, .010), q(L, baranda, .010), q(L, baranda, -.012), q(0, baranda, -.012)], [uvr("arenisca", *p) for p in ((0, .1), (L, .1), (L, .12), (0, .12))], ARRIBA, PALIDA)
            huecos = 2 if k == 0 and w > .26 else 1
            for i in range(huecos):
                b = .018
                arco(m, (o, dr, L), L / huecos * i + b, baranda, L / huecos - 2 * b, h - baranda - .030, b, tono=PALIDA, sale=.010, arriba=.030, umbral=False)
        if tela:
            import obra as O
            O.colgadura(m, V((0, -sale - .012, baranda + .008)), V((1, 0, 0)), w * .74, min(.32, h * .62), reg=tela, onda=.006, vara=False, rota=.0, tono=1.15, dorso=False)
        if techo:
            sombrerito(m, w + .11, sale + .07, h, .13 * (w / .30) ** .5)


@pieza
def sombrerito(m, w, d, z, alto, tono=PALIDA, esp=.020, reg="arenisca"):
    """El techito bangla de un balcón: un lomo arqueado de cal, con las puntas caídas."""
    nu, nv = (6, 2) if malla.BAJO else (12, 5)
    baja = alto * .75

    def g(i, j, e=0.0):
        s, v = 2 * i / nu - 1, j / nv
        return V((s * w / 2, -d * v, z + alto - alto * .92 * v ** 1.7 - baja * s * s + e))
    m.grilla(lambda i, j: (g(i, j, esp), uvr(reg, 2 + w * i / nu, .02 + .30 * j / nv), por(terna(tono), 1.0)), nu, nv, hacia=ARRIBA - V((0, .3, 0)))
    for i in range(nu):
        q = [g(i, nv, esp), g(i + 1, nv, esp), g(i + 1, nv), g(i, nv)]
        m.cara(q, [uvr("arenisca", .1 + f * .05, v) for f, v in ((0, .02), (1, .02), (1, .04), (0, .04))], (0, -1, 0), PALIDA)
        q = [g(i, 0), g(i + 1, 0), g(i + 1, nv), g(i, nv)]
        m.cara(q, [uvr("arenisca", .1, .1)] * 4, -ARRIBA, (.42, .38, .36))
    for i, s in ((0, -1), (nu, 1)):
        for j in range(nv):
            m.cara([g(i, j, esp), g(i, j + 1, esp), g(i, j + 1), g(i, j)], [uvr("arenisca", .1, .1)] * 4, (s, 0, 0), PALIDA)
    if not malla.BAJO:
        remate(m, V((0, -d * .25, z + alto + esp * .6)), .085, MARMOL, "revoque")


# ---------- telas ----------
@pieza
def toldo(m, a0, a1, b0, b1, comba=.045, reg="dosel", tono=1.12, palos=None, tensa=.05):
    """La tela de un puesto (shamiana), de la pared (a0, a1) a dos palos (b0, b1), con el borde en ondas. palos = hasta qué altura bajan: 0, el suelo."""
    a0, a1, b0, b1, t = V(a0), V(a1), V(b0), V(b1), terna(tono)
    lw, lh = ancho_reg(reg), alto_reg(reg)
    n = (a1 - a0).cross((b0 + b1) - (a0 + a1))
    n = (n if n.z > 0 else -n).normalized()
    nu, nv = (4, 2) if malla.BAJO else (10, 5)
    fase = m.r.uniform(0, 6)

    def f(i, j):
        s, q = i / nu, j / nv
        p = a0.lerp(a1, s).lerp(b0.lerp(b1, s), q)
        baja = comba * (math.sin(math.pi * s) * (.3 + .7 * q) + .5 * math.sin(math.pi * q)) - .005 * math.sin(fase + s * 15 + q * 4)
        return p - ARRIBA * baja, uvr(reg, .012 + (lw - .14) * q, .012 + (lh - .024) * s), por(t, 1 + .10 * math.sin(fase + s * 15 + q * 4))
    m.grilla(f, nu, nv, hacia=n)
    m.grilla(lambda i, j: (f(i, j)[0] - n * .004, f(i, j)[1], por(t, .5)), nu, nv, hacia=-n)
    k = 5 if malla.BAJO else 9
    for i in range(k):                                  # el volado
        e = []
        for s in (i / k, (i + 1) / k):
            e.append(b0.lerp(b1, s) - ARRIBA * (comba * math.sin(math.pi * s)))
        p, q = e
        for sg in (1, -1):
            m.cara([p, q, q - ARRIBA * tensa * .55, (p + q) / 2 - ARRIBA * tensa * 1.25, p - ARRIBA * tensa * .55], [uvr(reg, x, .012 + (lh - .024) * (i + y) / k) for x, y in ((lw - .12, 0), (lw - .12, 1), (lw - .05, 1), (lw - .012, .5), (lw - .05, 0))],
                   ((b0 + b1) - (a0 + a1)) * sg, por(t, 1.0 if sg > 0 else .6))
    if palos is not None:
        for p in (b0, b1):
            q = V((p.x, p.y, palos))
            m.tubo(q, p + ARRIBA * .05, .016, .012, 7, tono=por(MARCO, m.r.uniform(.9, 1.15)))


@pieza
def alfombra(m, c, l, w, giro=0.0, tono=1.15, sube=.0):
    """Tendida en el suelo o en una azotea. sube = cuánto se levanta una punta, como la que cuelga de un borde."""
    lw, lh = ancho_reg("alfombra"), alto_reg("alfombra")
    nu, nv = (1, 1) if malla.BAJO else (8, 4)
    R, c = Matrix.Rotation(giro, 3, "Z"), V(c)

    def f(i, j):
        x, y = l * (i / nu - .5), w * (j / nv - .5)
        return c + R @ V((x, y, .008 + (0 if malla.BAJO else .005 * ruido((x, y, c.z), 7, 3)))), uvr("alfombra", .003 + (lw - .006) * i / nu, .003 + (lh - .006) * j / nv), terna(tono)
    m.grilla(f, nu, nv, hacia=ARRIBA)
    if not malla.BAJO:
        for a, b, h in (((-1, -1), (1, -1), (0, -1, 0)), ((1, -1), (1, 1), (1, 0, 0))):
            p, q = (c + R @ V((k[0] * l / 2, k[1] * w / 2, .010)) for k in (a, b))
            m.cara([p, q, q - ARRIBA * .012, p - ARRIBA * .012], [uvr("alfombra", .1, .02)] * 4, R @ V(h), por(tono, .7))


# ---------- lo de todos los días ----------
@pieza
def cantaro(m, c, r=.05, tono=BARRO, tapado=False):
    """Matka: el cántaro redondo del agua."""
    k = por(tono, m.r.uniform(.86, 1.14))
    m.torno(c, [(r * .45, 0), (r * .90, r * .40), (r, r * .85), (r * .80, r * 1.30), (r * .40, r * 1.55), (r * .38, r * 1.68), (r * .60, r * 1.82)], 11, "revoque", k)
    x, y, z = c
    m.cara([V((x + math.cos(a) * r * .52, y + math.sin(a) * r * .52, z + r * 1.78)) for a in (i * math.pi / 3 for i in range(6))], [uvr("hueco", .1, .05)] * 6, ARRIBA, (.8, .7, .6))


def cantaros(m, x, y, z=0.0, r=.05):
    """Tres, uno encima de otro: así se guardan."""
    for a, b, c, q in ((0, 0, 0, 1.0), (-1.75, .5, 0, .86), (-.75, -1.45, 0, .72)):
        cantaro(m, (x + a * r, y + b * r, z + c), r * q)


@pieza
def catre(m, c, l=.36, w=.19, h=.10, giro=0.0, manta=False):
    """Charpai: cuatro patas torneadas, cuatro largueros y la cama tejida de soga."""
    M = m.M
    m.M = M @ Matrix.Translation(V(c)) @ Matrix.Rotation(giro, 4, "Z")
    for x in (-1, 1):
        for y in (-1, 1):
            m.torno((x * l / 2, y * w / 2, 0), [(.010, 0), (.016, h * .3), (.010, h * .5), (.019, h * .8), (.012, h * 1.25)], 7, "viga", MARCO)
    for y in (-1, 1):
        m.tubo((-l / 2, y * w / 2, h), (l / 2, y * w / 2, h), .011, n=6, tono=MARCO)
        m.tubo((y * l / 2, -w / 2, h), (y * l / 2, w / 2, h), .011, n=6, tono=MARCO)
    k = 1 if malla.BAJO else 5
    m.grilla(lambda i, j: (V(((i / k - .5) * l, (j / k - .5) * w, h + .002 - (0 if malla.BAJO else .022 * math.sin(math.pi * i / k) * math.sin(math.pi * j / k)))), uvr("soga", .02 + .80 * i / k, .006 + .18 * j / k), (1.7, 1.55, 1.25)), k, k, hacia=ARRIBA)
    if manta:
        m.torno((-l * .36, -w * .36, h + .020), [(.004, 0), (.024, .008), (.026, .06), (.026, w * .72 - .06), (.024, w * .72 - .008), (.004, w * .72)], 8, "lienzo", (1.3, 1.22, 1.08), giro=Matrix.Rotation(-math.pi / 2, 3, "X"))
    m.M = M


# ---------- plantas ----------
@pieza
def hoja_ancha(m, p, hacia, largo, ancho, cae=.6, tono=(1, 1, 1), pliegue=.22):
    """Hoja de banano: sale para arriba, se dobla, y las dos mitades cuelgan del nervio."""
    p, d = V(p), V(hacia).normalized()
    lat, segs, fila = d.cross(ARRIBA).normalized(), 2 if malla.BAJO else 5, m.r.randrange(2)
    al, an = alto_reg("platano") / 2, ancho_reg("platano")
    q = []
    for i in range(segs + 1):
        s = i / segs
        w = ancho / 2 * (.16 + math.sin(math.pi * min(1, .10 + .88 * s)) ** .7 if i < segs else .10)
        c = p + d * (largo * s) - ARRIBA * (cae * largo * s ** 2.2)
        q.append((c, w, s))
    for (c0, w0, s0), (c1, w1, s1) in zip(q, q[1:]):
        for sg in (-1, 1):
            a, b = (c + lat * (sg * w) - ARRIBA * (w * pliegue) for c, w in ((c0, w0), (c1, w1)))
            nn = (c1 - c0).cross(a - c0)
            nn = nn if nn.z > 0 else -nn
            k0, k1 = (por(tono, .66 + .44 * s) for s in (s0, s1))
            uv = [uvr("platano", .01 + (an - .02) * s, al * (fila + .5 + .46 * e * sg)) for s, e in ((s0, 0), (s1, 0), (s1, 1), (s0, 1))]
            for lado_ in (1, -1):
                m.cara([c0, c1, b, a], uv, nn * lado_, [k0, k1, k1, k0], normales=[(nn.normalized() + ARRIBA * .6).normalized()] * 4)


def pendon(l=1.12, h=.50, reg="insignia"):
    """La bandera: un triángulo largo, como las de las miniaturas mogolas. Nace en el origen y va hacia +X; el viento la mueve el material."""
    m = Malla(3950)
    nu, nv = 14, 6
    lw, lh = ancho_reg(reg), alto_reg(reg)
    for lado in (1, -1):
        def f(i, j):
            s, t = i / nu, j / nv
            z = (.5 - t) * h * (1 - .84 * s ** 1.15)
            return V((l * s, -.001 * lado, z)), uvr(reg, .008 + s * (lw - .016), .008 + t * (lh - .016)), (1.08, 1.08, 1.08)
        m.grilla(f, nu, nv, hacia=(0, -lado, 0))
    m.A = [1.0] * len(m.P)
    return m
