"""La sede del poder china, de 4x4: el palacio donde se entrena y se le reza a Jing Nung, que en el juego es un dragón (ENCY_GODS; unidad CHDRAGON).

Manda su dibujo del mapa (I_FIRM.RES) y, para el detalle, su lámina de la enciclopedia:
  las torres     cuatro, una en cada esquina, que se angostan: paneles rojos en marcos claros, y arriba un farol abierto con techo en punta. El rojo es fijo
  el patio       bajo y claro, con su muralla de ladrillo gris y el portón de tablas con flores doradas
  el salón       sobre una terraza, con los dos techos de puntas levantadas, uno arriba del otro, los bordes y la cumbrera dorados, y las columnas doradas
  la escalera    ancha, de piedra, con el camino del color del reino: es lo que más dice de quién es
Del dios: los dos guardianes enroscados del portón son dragones, dos más juegan con la perla en la cumbrera, hay uno tallado en la rampa de la escalera
(en la bandera ya estaba), y en el patio, el incensario de bronce donde se le reza y la campana.
Del fuerte (fuerte.py) se distingue sola: no tiene armas ni escudo, es pareja de los dos lados y es casi toda techo.

Todo se arma derecho, frente al sur, y el conjunto se gira GIRO grados. Las piezas que se repiten salen de fuerte.py y partes.py. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import atlas  # noqa: E402
import fuerte as F  # noqa: E402     la carpeta de la etnia va primero en sys.path: es el chino
import malla  # noqa: E402
import objetos as ob  # noqa: E402
import obra as O  # noqa: E402
import partes as S  # noqa: E402
import taller  # noqa: E402
from atlas import PX, REG  # noqa: E402
from fuerte import BRONCE, CLARA, Y, base, cerca, escombros  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, ruido, terna, uvr  # noqa: E402
from mathutils import Matrix  # noqa: E402
from partes import PIEDRA, ROJA, mad, puesto  # noqa: E402

GIRO = -22
MURO, ALTO_M, PATIO = 1.36, .43, .14          # la muralla: a cuánto del medio va su cara de afuera, hasta dónde sube, y el piso del patio
TORRES = 1.335                                # el centro de cada torre
TZ0, TZ1 = .13, 1.70                          # el cuerpo de las torres: del pie a la galería
PUERTA, LUZ = -.10, .255                      # el medio del portón y media luz
TERRAZA = (1.12, -.36, 1.24, .58)             # medio ancho de la terraza del salón, de dónde a dónde va, y su alto
CY = .46                                      # el medio del salón
E1, Q1, E2, Q2, CUMBRERA = 1.16, 1.50, 1.88, 2.20, 2.72      # el alero y el quiebre de cada techo, y la cumbrera
DORADO = (1.50, 1.02, .36)
COLUMNA = (1.85, 1.22, .36)                   # las columnas doradas, con la franja «piedra»: lisas y laqueadas
PARDA = (.90, 1.10, 1.22)                      # la teja: en el dibujo es más parda que la de las casas
ORO = (.86, .74, .56)                         # la franja «bronce», bajada: si no, brilla como un reino amarillo
MARMOL = (1.42, 1.39, 1.34)                   # la piedra clara del patio. Va en «losa», que no junta musgo: con «piedra», el patio quedaba verde
LADRILLO_CLARO = (1.36, 1.33, 1.26)           # en el dibujo la muralla es gris clara: la del fuerte es parda
CARBON = F.CARBON


def dorar(m, desde, tono=DORADO):
    """Los filetes de cal de partes.py, desde ese vértice: en la sede son dorados."""
    x, y, w, h = REG["caballete"]
    for i in range(desde, len(m.P)):
        if m.UV[i][1] > atlas.APARTE / 2:
            _, v, _, al = atlas.de_quien(m.UV[i])
            if y <= (1 - v) * al < y + h:
                m.C[i] = por(m.C[i], tono)


# ---------- las torres ----------
def medio(z):
    return .140 + .092 * (1 - (z - TZ0) / (TZ1 - TZ0)) ** 1.25


def _cara(k):
    d = [V((1, 0, 0)), V((0, 1, 0)), V((-1, 0, 0)), V((0, -1, 0))][k]
    n = d.cross(ARRIBA)
    return d, n, lambda a, z, c=0.0: d * (a * medio(z)) + n * (medio(z) + c) + ARRIBA * z


@pieza
def fuste(m):
    """El cuerpo de una torre, alrededor del origen: los paneles rojos de tablas, los marcos claros y la moldura de piedra de arriba."""
    m.bloque((0, 0, .065), (.560, .560, .15), "losa", .016, tono=por(MARMOL, .82), sin=("z-",))
    zs = [TZ0, .55, 1.05, TZ1] if not malla.BAJO else [TZ0, .80, TZ1]
    for k in range(4):
        d, n, P = _cara(k)
        t = cerca(6, 2)
        for z0, z1 in zip(zs, zs[1:]):         # lo oscuro que se ve entre tabla y tabla
            m.cara([P(-1, z0, -.008), P(1, z0, -.008), P(1, z1, -.008), P(-1, z1, -.008)], [uvr("hueco", .1, .05)] * 4, n, (1.6, .8, .7))
        for i in range(t):                     # las tablas de los paneles: rojas al sol, y alguna más gastada
            a, w, s_ = -1 + 2 * (i + .5) / t, 2 / t, m.r.uniform(.84, 1.16)
            u, v = m.r.uniform(0, 2.4), m.r.uniform(.005, .05)
            for z0, z1 in zip(zs, zs[1:]):
                q = [P(a - w / 2, z0), P(a + w / 2 - .03, z0), P(a + w / 2 - .03, z1), P(a - w / 2, z1)]
                an = .10 if not malla.BAJO else .15
                m.cara(q, [uvr("laca", *e) for e in ((u + z0, v), (u + z0, v + an), (u + z1, v + an), (u + z1, v))], n, por((1.55, .98, .84), s_ * (.86 + .14 * z1 / TZ1)))
        for z0, z1 in zip(zs, zs[1:]):         # el parante del medio y los de las esquinas, que siguen la curva
            m.viga(P(0, z0, .004), P(0, z1, .004), .044, .026, arriba=n, reg="pintura", tono=por(CLARA, m.r.uniform(1.0, 1.14)), caps=False, oculta=-n, bisel=0)
            m.viga(P(-1, z0, -.010), P(-1, z1, -.010), .062, .062, arriba=d, reg="pintura", tono=por(CLARA, m.r.uniform(1.04, 1.18)), caps=False, bisel=cerca(.16, 0))
        for z, h in ((TZ0 + .03, .060), (1.13, .040))[:cerca(2, 1)]:
            m.viga(P(-1, z, .004), P(1, z, .004), .030, h, reg="pintura", tono=por(CLARA, m.r.uniform(.96, 1.10)), caps=False, oculta=-n, bisel=.14)
        for a in (-.5, .5):
            m.mancha(P(a, TZ1 - .02, .01), "chorro", .05, .5, .8)
        m.mancha(P(0, .20, .02), "barro", .16, 0, .8)
    for z, b, h in ((TZ1 + .020, .180, .050), (TZ1 + .062, .208, .040)):
        m.bloque((0, 0, z), (2 * b, 2 * b, h), "losa", .010, tono=por(MARMOL, 1.02))


@pieza
def farol(m, techo):
    """La galería y el farol: columnas doradas, la baranda y el techo en punta con su perla. techo = la malla donde va el techo."""
    zp, c, H = TZ1 + .082, .140, .275
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.tubo((sx * c, sy * c, zp - .01), (sx * c, sy * c, zp + H), .022, .019, 7, reg="piedra", tono=por(COLUMNA, m.r.uniform(.94, 1.06)), caps=(False, False))
    m.bloque((0, 0, zp + H * .5), (.17, .17, H), "reja", 0, tono=(1.35, 1.12, .70), sin=("z-", "z+"))      # el farol de papel
    for k in range(4):
        d = [V((1, 0, 0)), V((0, 1, 0)), V((-1, 0, 0)), V((0, -1, 0))][k]
        n = d.cross(ARRIBA)
        m.viga(d * -.18 + n * .184 + ARRIBA * (zp + .085), d * .194 + n * .184 + ARRIBA * (zp + .085), .022, .022, reg="laca", tono=por(ROJA, 1.5), bisel=0)
        for i in range(cerca(4, 1)):
            p = d * (-.184 + .368 * i / 4) + n * .184
            m.viga(p + ARRIBA * (zp - .01), p + ARRIBA * (zp + (.105 if i == 0 else .08)), .020, .020, arriba=d, reg="laca", tono=por(ROJA, 1.4), bisel=0, caps=False)
        m.viga(d * -.19 + n * c + ARRIBA * (zp + H - .016), d * .19 + n * c + ARRIBA * (zp + H - .016), .030, .036, reg="laca", tono=por(ROJA, 1.35), bisel=0)
    q = techo
    desde = len(q.P)
    S.en_punta(q, .262, zp + H - .020, zp + H + .320, (1.22, 1.95, 2.0), punta=.045, vuela=.018, sem=62.0, cola=.034, perla=.030)
    dorar(q, desde, (1.30, 1.05, .62))


def torres(m, suelta):
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        rota = i == 1                          # la de adelante: su techo es lo primero que se cae
        with puesto(m, sx * TORRES, sy * TORRES), puesto(suelta, sx * TORRES, sy * TORRES):
            fuste(m)
            farol(m, suelta if rota else m)


# ---------- la muralla, el portón y el patio ----------
@pieza
def lienzo(m, o, d, L):
    """Un paño de la muralla: ladrillo gris claro en hiladas, el pie y la albardilla de piedra."""
    n, p = base(o, d)
    G = .12
    F.ladrillos(m, p, n, 0, L, -.03, ALTO_M, lambda z: .020 * (1 - z / ALTO_M), LADRILLO_CLARO)
    S.placa(m, lambda a, b, c=0.0: p(L - a, b, -G - c), 0, L, PATIO, ALTO_M, "ladrillo_gris", por(LADRILLO_CLARO, .96))
    x = 0.0
    while x < L - .01:
        w = min(m.r.uniform(.24, .38) * cerca(1, 1.8), L - x)
        w = L - x if L - x - w < .14 else w
        g = math.atan2(d[1], d[0])
        m.bloque(p(x + w / 2, ALTO_M + .020, -G / 2), (w - .003, G + .055, .044), "losa", cerca(.010, 0), g, jit=.003, tono=por(MARMOL, m.r.uniform(.86, 1.06)), sin=("z-",))
        m.bloque(p(x + w / 2, .045, .012), (w - .003, .05, .13), "losa", 0, g, jit=.004, tono=por(MARMOL, m.r.uniform(.70, .88)), sin=("y+", "z-"))
        if m.r.random() < .8:
            m.mancha(p(x + w * m.r.uniform(.2, .8), ALTO_M - .01, .01), "chorro", m.r.uniform(.05, .10), m.r.uniform(.2, .4), .8)
        x += w


def muralla(m):
    a = TORRES - .20
    for o, d, L in (((-a, -MURO, 0), (1, 0, 0), PUERTA - LUZ - .07 + a), ((PUERTA + LUZ + .07, -MURO, 0), (1, 0, 0), a - PUERTA - LUZ - .07),
                    ((MURO, -a, 0), (0, 1, 0), 2 * a), ((a, MURO, 0), (-1, 0, 0), 2 * a), ((-MURO, a, 0), (0, -1, 0), 2 * a)):
        lienzo(m, o, V(d), L)


@pieza
def patio(m):
    """Las lajas claras del patio, en hileras, con la tierra en las juntas."""
    a = MURO - .11
    m.cara([V((x, y, PATIO - .012)) for x, y in ((-a, -a), (a, -a), (a, a), (-a, a))], [uvr("losa", .1 + u, v) for u, v in ((0, .12), (2.5, .12), (2.5, .01), (0, .01))], ARRIBA, terna(.50))
    filas, y0, y1 = cerca(5, 3), -a, TERRAZA[1] + .02
    for (xa, xb, ya, yb, n) in ((-a, a, y0, y1, filas), (-a, -TERRAZA[0], y1, a, cerca(6, 3)), (TERRAZA[0], a, y1, a, cerca(6, 3))):
        h = (yb - ya) / n
        for j in range(n):
            x, w0 = xa, m.r.uniform(.6, 1.0)
            while x < xb - .01:
                w = min(m.r.uniform(.26, .42) * cerca(1, 1.7) * w0, xb - x)
                w, w0 = xb - x if xb - x - w < .12 else w, 1.0
                m.bloque((x + w / 2, ya + h * (j + .5), PATIO - .012), (w - .010, h - .010, .030), "losa", 0, m.r.uniform(-.008, .008), jit=.004, tono=por(MARMOL, m.r.uniform(.80, 1.02)), sin=("z-",))
                x += w


@pieza
def porton(m):
    """Dos hojas de tablas pardas con las flores doradas de la lámina, entre dos pilares de piedra; una quedó entornada. Y los escalones de afuera."""
    y, H = -MURO, .40
    n, p = base((PUERTA, y, 0), (1, 0, 0))
    for sg in (-1, 1):
        x = sg * (LUZ + .040)
        m.bloque(p(x, .265, -.06), (.105, .19, .57), "losa", .014, tono=por(MARMOL, m.r.uniform(.92, 1.02)), sin=("z-",))
        m.bloque(p(x, .570, -.06), (.135, .22, .045), "losa", .010, tono=por(MARMOL, 1.06))
        m.torno(p(x, .590, -.06), [(.040, 0), (.046, .016), (.024, .032), (.046, .060), (.040, .095), (.001, .115)], 9, "bronce", por(ORO, 1.05))
    m.bloque(p(0, PATIO / 2, -.03), (2 * LUZ, .22, PATIO), "losa", .008, tono=por(MARMOL, .84), sin=("z-",))
    for i, (z, a) in enumerate(((.095, .145), (.048, .225))):
        m.bloque(p(0, z / 2, a - .03), (2 * LUZ + .10 + .08 * i, .115, z), "losa", .010, tono=por(MARMOL, m.r.uniform(.84, .98)), sin=("z-", "y+"))
    for sg, abre in ((-1, 0.0), (1, .42)):
        w = LUZ - .016
        o = p(sg * w, PATIO + .010, -.055)
        dd = V((-sg * math.cos(abre), math.sin(abre), 0))
        nn = V((-math.sin(abre), -math.cos(abre), 0)) if sg > 0 else V((0, -1, 0))
        t = cerca(4, 2)
        for i in range(t):
            m.tabla(o + dd * (w * (i + .5) / t), o + dd * (w * (i + .5) / t) + ARRIBA * H, w / t - .003, .028, nn, por((1.30, .80, .50), m.r.uniform(.92, 1.08)), dorso=True)
        for z in (.045, H - .045):
            m.viga(o + nn * .018 + ARRIBA * z, o + dd * (w - .004) + nn * .018 + ARRIBA * z, .014, .040, reg="bronce", tono=por(ORO, .80), bisel=0, caps=False)
        G = Matrix((dd, nn.cross(dd), nn)).transposed()
        for i in range(2):                     # las flores
            for j in range(3):
                c = o + dd * (w * (.27 + .46 * i)) + nn * .016 + ARRIBA * (.110 + .088 * j)
                if malla.BAJO:
                    m.torno(c, [(.030, 0), (.001, .014)], 5, "bronce", ORO, giro=G)
                    continue
                for q in range(5):
                    e = c + dd * (math.cos(q * math.pi * .4) * .020) + ARRIBA * (math.sin(q * math.pi * .4) * .020)
                    m.torno(e, [(.013, 0), (.009, .007), (.001, .009)], 5, "bronce", por(ORO, 1.15), giro=G)
                m.torno(c, [(.012, 0), (.012, .010), (.001, .016)], 6, "bronce", por(ORO, 1.35), giro=G)


# ---------- la terraza y la escalera ----------
@pieza
def terraza(m):
    """El basamento del salón: ladrillo claro, con el borde de lajas y las gárgolas de donde cae el agua, y su baranda de piedra."""
    w, y0, y1, H = TERRAZA
    S.zocalo(m, 2 * w, y1 - y0, H, 0, (y0 + y1) / 2, borde=.050, tono=1.36)
    for (o, d, L) in O.lados(2 * w, y1 - y0, 0, (y0 + y1) / 2):
        n, p = base(o, d)
        m.bloque(p(L / 2, PATIO + .035, .008), (L + .05, .05, .075), "losa", .008, math.atan2(d.y, d.x), tono=por(MARMOL, .86), sin=("y+", "z-"))
        k = 4 if n.y < -.5 else 5
        for i in range(k + 1):                 # los postes, y entre uno y otro la baranda; al frente, corta donde va la escalera
            x = L * i / k
            if n.y < -.5 and i == k // 2:
                continue
            m.bloque(p(x, H + .070, -.045), (.052, .052, .150), "losa", 0 if malla.BAJO else .007, tono=por(MARMOL, m.r.uniform(.96, 1.08)), sin=("z-",))
            if not malla.BAJO:
                m.torno(p(x, H + .143, -.045), [(.018, 0), (.028, .012), (.024, .034), (.001, .046)], 7, "piedra", por(MARMOL, 1.04))
            if i < k and not (n.y < -.5 and i in (1, 2)):
                for z, al in ((H + .105, .026), (H + .045, .050)):
                    m.viga(p(x, z, -.045), p(x + L / k, z, -.045), .026, al, reg="losa", tono=por(MARMOL, m.r.uniform(.90, 1.02)), caps=False, bisel=0)
    if not malla.BAJO:                         # las cabezas por donde desagua
        n, p = base((-w, y0, 0), (1, 0, 0))
        for x in (.12, .42, 2 * w - .42, 2 * w - .12):
            m.bloque(p(x, H - .055, .045), (.045, .095, .045), "losa", .010, tono=por(MARMOL, .95), sin=("y+",))
            m.mancha(p(x, H - .08, .01), "chorro", .06, .30, 1.0)


@pieza
def escalera(m):
    """La del dibujo: ancha, con el camino del reino en el medio y las dos rampas de piedra a los costados, que terminan en un tambor."""
    y1, H, x0 = TERRAZA[1], TERRAZA[3], PUERTA * .35
    n, largo, w, al = cerca(9, 5), .72, .74, .40
    alto = H - PATIO
    perf = [(y1 + .16, H + .006)]
    for i in range(n):
        z, y = PATIO + alto * (1 - (i + 1) / (n + 1)), y1 - largo * (i + .5) / n
        for sg in (-1, 1):
            m.bloque((x0 + sg * (al / 2 + (w - al) / 4), y, (z + PATIO) / 2), ((w - al) / 2, largo / n + .006, z - PATIO), "losa", cerca(.007, 0), tono=por(MARMOL, m.r.uniform(.88, 1.06)), sin=("z-", "y+"))
        f = y1 - largo * i / n - .004
        perf += [(f, perf[-1][1]), (f, z + .006)]
    f = y1 - largo - .006
    perf += [(f, perf[-1][1]), (f, PATIO + .010), (f - .10, PATIO + .010)]
    l, u, v = 0.0, .2, .06
    for (ya, za), (yb, zb) in zip(perf, perf[1:]):      # el camino del reino, tendido escalón por escalón, con su orilla de lino
        g = math.hypot(yb - ya, zb - za)
        nn = V((0, zb - za - .001, ya - yb + .001))
        for xa, xb, reg, t in ((-al / 2, -al / 2 + .026, "lona", 1.0), (-al / 2 + .026, al / 2 - .026, "manto", 1.16 if abs(za - zb) < .01 else .92), (al / 2 - .026, al / 2, "lona", 1.0)):
            m.cara([V((x0 + x, y, z)) for x, y, z in ((xa, ya, za), (xb, ya, za), (xb, yb, zb), (xa, yb, zb))], [uvr(reg, u + l + a, v + b) for a, b in ((0, 0), (0, xb - xa), (g, xb - xa), (g, 0))], nn, terna(t))
        l += g
    for sg in (-1, 1):                         # las rampas
        q = lambda t, e=0.0: V((x0 + sg * (w / 2 + .045), y1 + .02 - (largo + .06) * t, H + .035 - (alto - .03) * t + e))
        m.viga(q(0, -.02), q(1, -.02), .085, .12, reg="losa", tono=por(MARMOL, 1.0), bisel=cerca(.12, 0))
        m.viga(q(0, .048), q(1, .048), .105, .026, reg="losa", tono=por(MARMOL, 1.10), bisel=0)
        lado = [q(0, -.05), q(1, -.05), V((q(1).x, q(1).y, PATIO)), V((q(1).x, y1, PATIO))]
        for s_ in (-1, 1):
            m.cara([a + V((s_ * .036, 0, 0)) for a in lado], [uvr("ladrillo_gris", .3 - a.y, .40 - a.z * .6) for a in lado], (s_, 0, 0), LADRILLO_CLARO)
        c = q(1.03)                            # el tambor de piedra del pie
        m.bloque((c.x, c.y - .020, PATIO + .03), (.12, .16, .06), "losa", .008, tono=por(MARMOL, .94), sin=("z-",))
        m.torno((c.x - .045, c.y - .020, PATIO + .145), [(.070, 0), (.088, .014), (.092, .045), (.088, .076), (.070, .090), (.001, .092)], 14, "piedra", por(MARMOL, 1.02), giro=Matrix(((0, 0, 1), (1, 0, 0), (0, 1, 0))))


# ---------- el salón ----------
@pieza
def columnas(m):
    """El pórtico de columnas doradas de la lámina, sobre basas de piedra, con la viga pintada y la tela del reino recogida entre una y otra."""
    x0, y, z0, z1 = .94, CY - .66, TERRAZA[3], E1 + .02
    k = 6
    for i in range(k):
        x = -x0 + 2 * x0 * i / (k - 1)
        m.torno((x, y, z0), [(.050, 0), (.050, .016), (.036, .040)], 9, "piedra", MARMOL)
        m.tubo((x, y, z0 + .02), (x, y, z1), .029, .026, 9, reg="piedra", tono=por(COLUMNA, m.r.uniform(.94, 1.06)), caps=(False, False))
        m.torno((x, y, z1 - .09), [(.030, 0), (.044, .012), (.030, .024)], 8, "bronce", ORO)
        if not malla.BAJO:                     # las ménsulas, escalonadas
            for sg in (-1, 1):
                m.viga((x, y, z1 - .045), (x + sg * .095, y, z1 - .010), .030, .034, reg="laca", tono=mad(m, ROJA, 1.3), bisel=0)
    for z, h, t in ((z1 - .008, .055, 1.25), (z1 - .125, .026, 1.1)):
        m.viga((-x0 - .05, y, z), (x0 + .05, y, z), .040, h, reg="laca", tono=por(ROJA, t), bisel=cerca(.14, 0))
    for sg in (-1, 1):                         # los costados del pórtico
        for yy in (CY - .22, CY + .22, CY + .66):
            m.tubo((sg * x0, yy, z0), (sg * x0, yy, z1), .029, .026, 9, reg="piedra", tono=por(COLUMNA, m.r.uniform(.90, 1.02)), caps=(False, False))
        m.viga((sg * x0, y, z1 - .008), (sg * x0, CY + .70, z1 - .008), .040, .055, reg="laca", tono=por(ROJA, 1.2), bisel=0)
    for i in range(k - 1):
        xa, xb = -x0 + 2 * x0 * i / (k - 1), -x0 + 2 * x0 * (i + 1) / (k - 1)
        if i != 2:
            S.guirnalda(m, (xa + .02, y - .030, z1 - .070), (xb - .02, y - .030, z1 - .070), cae=.045, alto=.070, tono=1.12, n=1)


def salon(m):
    """Los dos pisos y sus techos. Devuelve sobre(s, t) del agua de adelante del techo de abajo."""
    z0 = TERRAZA[3]
    S.cuerpo(m, 1.56, .92, z0, E1 + .06, ("hvhphvh", "vhv", "cvc", "vhv"), cy=CY, riel=.36)
    columnas(m)
    desde = len(m.P)
    with puesto(m, 0, CY):
        fs = S.falda(m, 1.17, .90, E1, .74, .47, Q1, PARDA, punta=.135, vuela=.055, curva=.34, sem=71.0, cola=.095, cierra=True)
    dorar(m, desde)
    S.cuerpo(m, 1.42, .88, Q1 - .02, E2 + .05, ("vvvvv", "vvv", "vcv", "vvv"), cy=CY, riel=.30, cal=(1.62, 1.50, 1.26), base=False)
    n, p = base((-.71, CY - .44, 0), (1, 0, 0))
    m.viga(p(-.03, Q1 + .085, .016), p(1.45, Q1 + .085, .016), .026, .095, reg="losa", tono=por(MARMOL, 1.02), bisel=0)      # la faja clara del dibujo, entre un techo y el otro
    for i in range(cerca(12, 6)):
        x = .03 + 1.36 * (i + .5) / cerca(12, 6)
        m.torno(p(x, Q1 + .085, .030), [(.030, 0), (.018, .012), (.001, .016)], 6, "bronce", ORO, giro=Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0))))
    desde = len(m.P)
    with puesto(m, 0, CY):
        S.faldon_y_hastial(m, .95, .68, E2, .60, .35, Q2, CUMBRERA, PARDA, sale=.045, punta=.135, vuela=.055, sube=.034, sem=76.0, h=.17, cola=.095)
    dorar(m, desde)
    return fs[0]


@pieza
def cumbrera(m):
    """Lo de arriba de todo, contra el cielo: las dos bolas doradas de la lámina, y entre ellas dos dragones que juegan con la perla."""
    z = CUMBRERA + .085
    for sg in (-1, 1):
        m.torno((sg * .58, CY, z - .02), [(.034, 0), (.026, .05), (.040, .070), (.022, .090), (.044, .120), (.056, .155), (.044, .190), (.016, .205), (.022, .225), (.001, .262)], cerca(11, 9), "bronce", por(ORO, 1.12))
        pts, rad, k = [], [], cerca(15, 7)
        for i in range(k):                     # de la cola, contra la bola, a la cabeza, que mira a la perla
            t = i / (k - 1)
            pts.append(V((sg * (.49 - .33 * t), CY + .020 * math.sin(t * 8), z + .038 + .036 * math.sin(t * 9.5 + .6) + .055 * t)))
            rad.append(.006 + .019 * math.sin(math.pi * min(1, t * 1.1 + .06)) ** .7)
        dragon(m, pts, rad, .52, ORO, reg="bronce", n=7)
    c = V((0, CY, z + .105))
    m.torno(c - ARRIBA * .085, [(.040, 0), (.016, .025), (.022, .050)], 8, "bronce", por(ORO, 1.05))
    m.torno(c - ARRIBA * .040, [(.012, 0), (.036, .016), (.042, .042), (.034, .068), (.001, .084)], cerca(12, 9), "loza", (1.45, 1.30, 1.02))
    for a in range(cerca(5, 3)):               # las llamas de la perla
        an = math.pi * (.10 + .80 * a / (cerca(5, 3) - 1))
        d = V((math.cos(an), 0, math.sin(an)))
        lat = V((-d.z, 0, d.x)) * .016
        for s_ in (-1, 1):
            m.cara([c + d * .036 - lat, c + d * .036 + lat, c + d * .098 + lat * .5], [uvr("oro", .03, .05), uvr("oro", .10, .05), uvr("oro", .06, .15)], (0, s_, 0), (1.15, 1.0, .8))


# ---------- el dragón ----------
@pieza
def dragon(m, pts, rad, e, tono, reg="escama", n=9, arriba=None, patas=()):
    """Un dragón a lo largo de una lista de puntos, de la cola a la cabeza: el cuerpo de escamas con la panza lisa, la cresta de púas, y la cabeza con
    cuernos, melena, hocico y bigotes. e = tamaño de la cabeza (1 = .16 de largo). arriba(i) = para dónde va la cresta. patas = en qué puntos."""
    pts = [V(p) for p in pts]
    k, n = len(pts), cerca(n, 5)
    sube = arriba or (lambda i: ARRIBA)
    marcos = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, k - 1)] - pts[max(i - 1, 0)]).normalized()
        u = V(sube(i))
        u = (u - d * u.dot(d)).normalized()
        marcos.append((p, d, u, d.cross(u)))
    largo = [0.0]
    for a, b in zip(pts, pts[1:]):
        largo.append(largo[-1] + (b - a).length)
    esc = min(2.2, 1.55 / max(.01, largo[-1]))      # las escamas, a menos de la mitad de lo que miden en la franja

    def f(i, j):
        p, d, u, l = marcos[i]
        an = 2 * math.pi * j / n
        c, s_ = math.cos(an), math.sin(an)
        t = por(tono, 1.0 + .16 * s_ + (.18 if s_ < -.6 else 0))
        uv = uvr("escama", .04 + largo[i] * esc, .040 + .27 * abs(2 * j / n - 1)) if reg == "escama" else uvr("bronce", .02 + largo[i], .175 + .10 * abs(2 * j / n - 1))
        return p + (l * c + u * s_) * rad[i] * (1 if s_ > -.6 else .90), uv, t
    m.grilla(f, k - 1, n, hacia=lambda q: _afuera(q, pts))
    paso = 1 if not malla.BAJO else 2
    for i in range(1, k - 1, paso):            # la cresta
        p, d, u, l = marcos[i]
        h, w = rad[i] * .95 + .010 * e, rad[i] * 1.0 + .006
        a, b, c = p + u * rad[i] * .85 - d * w * .7, p + u * rad[i] * .85 + d * w * .7, p + u * (rad[i] + h) - d * w * .55
        for s_ in (1, -1):
            m.cara([a, b, c], [uvr("oro", *q) for q in ((.02, .02), (.10, .02), (.06, .10))] if reg != "escama" else [uvr("piedra", *q) for q in ((.1, .02), (.16, .02), (.13, .08))], l * s_, por(tono, .82))
    for i in patas:                            # una pata corta con sus garras, de cada lado
        p, d, u, l = marcos[i]
        for s_ in (-1, 1):
            r = rad[i]
            q = p + l * s_ * r * 1.5 - u * r * .5 + d * r * .6
            g = q - u * r * 1.5 + d * r * .9
            m.tubo(p + l * s_ * r * .5, q, r * .52, r * .36, 6, reg="piedra", tono=tono, caps=(False, False))
            m.tubo(q, g, r * .36, r * .26, 6, reg="piedra", tono=tono, caps=(False, False))
            for w in (-1, 0, 1) if not malla.BAJO else (0,):
                m.tubo(g, g + d * r * .9 + l * w * r * .45 - u * r * .25, r * .17, r * .04, 5, reg="piedra", tono=por(tono, 1.2), caps=(False, False))
    # la cabeza
    p, d, u, l = marcos[-1]
    R = Matrix((l, d, u)).transposed()         # x a un costado, y para adelante, z arriba
    q = lambda x, y, z: p + R @ V((x, y, z)) * e
    r_ = "piedra" if reg == "escama" else "bronce"
    uvb = (lambda a, b: uvr("piedra", .1 + a, .02 + b)) if reg == "escama" else (lambda a, b: uvr("bronce", .1 + a, .18 + b))

    def tronco(secs, t):
        """Un cuerpo de secciones: [(y, medio ancho, z de abajo, z de arriba)], de ocho lados."""
        kk = cerca(8, 5)

        def g(i, j):
            y, w, z0, z1 = secs[i]
            an = 2 * math.pi * j / kk
            return q(math.cos(an) * w, y, (z0 + z1) / 2 + math.sin(an) * (z1 - z0) / 2), uvb(y * e + .1, .10 * abs(2 * j / kk - 1)), por(t, 1 + .15 * math.sin(an))
        eje = [q(0, s_[0], (s_[2] + s_[3]) / 2) for s_ in secs]
        m.grilla(g, len(secs) - 1, kk, hacia=lambda v: _afuera(v, eje))
        for i, s_ in ((0, -1), (len(secs) - 1, 1)):
            m.cara([g(i, j)[0] for j in range(kk)], [uvb(.01 * j, .02 * (j % 2)) for j in range(kk)], d * s_, por(t, .9))
    tronco([(-.02, .038, -.034, .036), (.030, .056, -.030, .058), (.075, .050, -.006, .056), (.120, .034, .006, .036), (.165, .036, .004, .046), (.182, .022, .010, .036)], por(tono, 1.08))      # el cráneo y el hocico
    tronco([(.010, .034, -.048, -.018), (.075, .030, -.052, -.026), (.130, .022, -.050, -.030), (.150, .010, -.044, -.032)], por(tono, .92))      # la quijada, abierta
    for s_ in (-1, 1):
        a, b, c = q(s_ * .026, .015, .048), q(s_ * .046, -.055, .100), q(s_ * .040, -.120, .112)      # los cuernos, para atrás
        m.tubo(a, b, .0125 * e, .0095 * e, 6, reg=r_, tono=por(tono, 1.25), caps=(False, False))
        m.tubo(b, c, .0095 * e, .0020 * e, 6, reg=r_, tono=por(tono, 1.25), caps=(False, False))
        if malla.BAJO:
            continue
        m.torno(q(s_ * .040, .072, .036), [(.014 * e, 0), (.013 * e, .008 * e), (.001, .014 * e)], 6, "hueco", 2.2, giro=(R @ V((s_, .35, .35))).normalized().to_track_quat("Z", "Y").to_matrix())      # el ojo
        m.tubo(q(s_ * .050, .062, .058), q(s_ * .030, .092, .054), .010 * e, .006 * e, 5, reg=r_, tono=por(tono, 1.2), caps=(False, False))      # la ceja
        for y, z, h in ((.170, .038, .013), (.128, -.026, .010)):
            m.tubo(q(s_ * .018, y, z), q(s_ * .020, y + .006, z + h * 1.4), .007 * e, .002 * e, 5, reg=r_, tono=por(tono, 1.3), caps=(False, False))      # las narinas y los colmillos
        a, b, c = q(s_ * .032, .160, .020), q(s_ * .085, .190, .040), q(s_ * .120, .130, .080)      # los bigotes
        m.tubo(a, b, .006 * e, .0045 * e, 5, reg=r_, tono=por(tono, 1.2), caps=(False, False))
        m.tubo(b, c, .0045 * e, .0012 * e, 5, reg=r_, tono=por(tono, 1.2), caps=(False, False))
    for i in range(cerca(9, 4)):               # la melena, en mechones hacia atrás
        an = math.pi * (-.15 + 1.30 * i / (cerca(9, 4) - 1))
        c, s_ = math.cos(an), math.sin(an)
        a, b = q(c * .046, .012, .010 + s_ * .040), q(c * .098, -.075 - .020 * (i % 2), .012 + s_ * .082)
        m.tubo(a, b, .017 * e, .003 * e, 5, reg=r_, tono=por(tono, .88 + .16 * (i % 2)), caps=(False, False))


def _afuera(q, eje):
    """Para dónde mira la piel en q: desde el punto más cercano del eje."""
    q = V(q)
    mejor, d2 = eje[0], 1e9
    for a, b in zip(eje, eje[1:]):
        t = min(1, max(0, (q - a).dot(b - a) / max(1e-9, (b - a).length_squared)))
        c = a.lerp(b, t)
        if (q - c).length_squared < d2:
            mejor, d2 = c, (q - c).length_squared
    return q - mejor


@pieza
def guardian(m, x, y, mira):
    """Uno de los dos de la puerta: un dragón de piedra clara enroscado en su columna, sobre el pedestal con los paneles del reino del dibujo."""
    a, h = .25, .20
    m.bloque((x, y, .022), (a + .05, a + .05, .048), "losa", .008, tono=por(MARMOL, .94), sin=("z-",))
    m.bloque((x, y, h / 2 + .02), (a - .02, a - .02, h), "losa", 0, tono=por(MARMOL, 1.0), sin=("z-", "z+"))
    m.bloque((x, y, h / 2 + .022), (a - .008, a - .070, h - .075), "tabla", 0, tono=(1.60, 1.55, 1.50), x=1.0, sin=("z-", "z+", "y-", "y+"))      # los paneles, lisos
    m.bloque((x, y, h / 2 + .022), (a - .070, a - .008, h - .075), "tabla", 0, tono=(1.60, 1.55, 1.50), x=1.0, sin=("z-", "z+", "x-", "x+"))
    m.bloque((x, y, h + .035), (a + .03, a + .03, .040), "losa", .009, tono=por(MARMOL, 1.10))
    c = V((x, y, h + .052))
    m.torno(c, [(.052, 0), (.040, .030), (.034, .24), (.044, .27), (.001, .29)], 9, "piedra", por(MARMOL, .80))
    k, vueltas, pts, rad = cerca(34, 15), 1.72, [], []
    for i in range(k):
        t = i / (k - 1)
        an = mira * 2 * math.pi * vueltas * (t - 1) - math.pi / 2 - mira * .95
        g = .078 + .030 * math.sin(math.pi * t) - .010 * t
        z = .030 + .275 * t ** 1.05
        if t > .86:                            # el cuello se separa y sale hacia adelante
            s_ = (t - .86) / .14
            g, z = g + .045 * s_, z + .035 * s_
        pts.append(c + V((math.cos(an) * g, math.sin(an) * g, z)))
        rad.append(.010 + .030 * math.sin(math.pi * min(.80, .10 + t * .80)) ** .8)
    dragon(m, pts, rad, 1.02, (1.62, 1.60, 1.54), n=9, arriba=lambda i: (pts[i] - V((x, y, pts[i].z))).normalized() * .8 + ARRIBA * .75, patas=(k // 3, int(k * .72)))


@pieza
def rampa_tallada(m):
    """El dragón de la losa: en el medio de la escalera de un palacio nadie pisa, porque por ahí sube el dragón. Va en relieve en el frente de la terraza,
    uno a cada lado de la escalera."""
    if malla.BAJO:
        return
    y, z = TERRAZA[1] - .018, (PATIO + TERRAZA[3]) / 2 + .015
    for sg in (-1, 1):
        x0, pts, rad = sg * .77 + PUERTA * .10, [], []
        for i in range(16):
            t = i / 15
            pts.append(V((x0 + sg * (.225 - .37 * t), y, z + .062 * math.sin(t * 8.6 + .5) * (1 - .3 * t))))
            rad.append(.006 + .017 * math.sin(math.pi * min(1, t * 1.05 + .05)) ** .7)
        dragon(m, pts, rad, .52, por(MARMOL, 1.05), n=6)


# ---------- lo del patio ----------
def _trafo(d):
    return V(d).normalized().to_track_quat("Z", "Y").to_matrix()


@pieza
def incensario(m, x, y):
    """El gran caldero de tres patas donde se quema el incienso para el dios. Devuelve de dónde sale el humo."""
    c, t = V((x, y, PATIO)), por(BRONCE, 1.25)
    m.bloque(c + ARRIBA * .025, (.36, .36, .050), "losa", .010, tono=por(MARMOL, .96), sin=("z-",))
    for i in range(3):
        a = 2 * math.pi * i / 3 + .5
        d = V((math.cos(a), math.sin(a), 0))
        m.tubo(c + d * .105 + ARRIBA * .045, c + d * .082 + ARRIBA * .16, .017, .027, 7, reg="bronce", tono=t, caps=(False, False))
    m.torno(c + ARRIBA * .14, [(.030, 0), (.100, .022), (.128, .075), (.122, .118), (.108, .130), (.138, .146), (.138, .164), (.112, .164), (.100, .140), (.001, .135)], cerca(16, 13), "bronce", t)
    m.torno(c + ARRIBA * .280, [(.098, 0), (.070, .012), (.001, .016)], 9, "tierra", 1.7)      # la ceniza
    for sg in (-1, 1):                         # las dos asas
        a, b = c + V((sg * .120, 0, .285)), c + V((sg * .165, 0, .385))
        for e in (-.034, .034):
            m.tubo(a + Y * e, b + Y * e, .011, .010, 6, reg="bronce", tono=por(t, 1.15), caps=(False, False))
        m.tubo(b - Y * .042, b + Y * .042, .012, .012, 6, reg="bronce", tono=por(t, 1.2))
    for i in range(cerca(7, 3)):               # los palos de incienso
        a = i * 2.4
        q = c + V((math.cos(a) * .050, math.sin(a) * .050, .28))
        m.tubo(q, q + V((math.cos(a) * .014, math.sin(a) * .014, .105)), .0055, .0045, 5, reg="laca", tono=(1.6, 1.0, .9))
    return m.M @ (c + ARRIBA * .36)


@pieza
def campana(m, x, y):
    """La campana del rezo, en su marco rojo con techito."""
    H, w = .58, .185
    with puesto(m, x, y, PATIO, 0):
        for sg in (-1, 1):
            m.viga((sg * w, 0, 0), (sg * w * .92, 0, H), .042, .042, arriba=Y, reg="laca", tono=por(ROJA, 1.35), bisel=0, caps=False)
            m.viga((sg * w, -.11, .024), (sg * w, .11, .024), .046, .048, reg="laca", tono=por(ROJA, 1.1), bisel=0)
        m.viga((-w - .06, 0, H - .035), (w + .06, 0, H - .035), .044, .050, reg="laca", tono=por(ROJA, 1.4), bisel=0)
        m.torno((0, 0, .175), [(.112, 0), (.098, .020), (.088, .12), (.080, .19), (.052, .228), (.012, .238), (.016, .30)], cerca(14, 11), "bronce", por(BRONCE, 1.35))
        if not malla.BAJO:
            for z in (.055, .145):
                m.torno((0, 0, .175 + z), [(.098, 0), (.104, .006), (.096, .013)], 14, "bronce", por(BRONCE, 1.9))
        desde = len(m.P)
        S.dos_aguas(m, .30, .155, H - .010, H + .115, PARDA, sem=81.0, punta=.030, sube=.024, h=.070)
        dorar(m, desde)
        m.tubo((.0, -.165, .24), (.0, -.375, .235), .020, .018, 7, tono=1.2)      # el tronco con que se la golpea, sobre su horqueta
        m.viga((0, -.27, 0), (0, -.27, .225), .024, .024, reg="laca", tono=por(ROJA, 1.1), bisel=0, caps=False)


def pabellones(m):
    """Los dos chicos de los costados, a caballo de la muralla: cuatro postes rojos y su techo."""
    for sg in (-1, 1):
        x, y, H = sg * 1.30, -.02, .84
        with puesto(m, x, y, 0, 90):
            for sx in (-1, 1):
                for sy in (-1, 1):
                    m.tubo((sx * .30, sy * .155, 0), (sx * .30, sy * .155, H), .024, .021, 7, reg="laca", tono=por(ROJA, 1.45), caps=(False, False))
                m.viga((sx * .30, -.19, H - .022), (sx * .30, .19, H - .022), .032, .038, reg="laca", tono=por(ROJA, 1.2), bisel=0)
            for sy in (-1, 1):
                m.viga((-.34, sy * .155, H - .022), (.34, sy * .155, H - .022), .032, .038, reg="laca", tono=por(ROJA, 1.25), bisel=0)
            desde = len(m.P)
            S.dos_aguas(m, .43, .285, H - .010, H + .235, PARDA, sem=84.0 + sg, punta=.060, sube=.045, h=.095, curva=.34)
            dorar(m, desde)


@pieza
def mastil(m):
    """El palo de la enseña, detrás de la muralla: adentro atravesaba el alero. Devuelve de dónde sale la tela."""
    p, h = V((-.16, MURO + .075, 0)), 2.98
    m.tubo(p, V((p.x, p.y, h)), .027, .018, 8, reg="laca", tono=(1.25, 1.05, 1.0), segs=3, combado=.006, caps=(False, False))
    m.torno((p.x, p.y, h - .01), [(.020, 0), (.036, .012), (.022, .03), (.014, .05), (.030, .085), (.018, .14), (.001, .20)], 8, "bronce", por(ORO, 1.1))
    return m.M @ V((p.x, p.y, h - .28))


@pieza
def ofrendas(m):
    """Lo que trae la gente: vasijas, un canasto, farolitos en la terraza, y afuera la carga y los yuyos."""
    for x, y, r, h, t in ((-1.02, -1.10, .060, .13, (.30, .42, .36)), (-1.12, -1.00, .048, .10, (.62, .36, .20)), (1.06, -.62, .058, .12, (.30, .135, .065))):
        S.tinaja(m, (x, y, PATIO), r, h, t, y < -1.05)
    S.canasto(m, (-.94, -1.17, PATIO), .055, .060, 1.1, (1.6, .9, .4))
    for x, y in ((.55, -MURO - .10), (.64, -MURO - .13)):
        S.tinaja(m, (x, y, 0), .056, .12, (.30, .135, .065))
    S.canasto(m, (-.72, -MURO - .14, 0), .058, .075, 1.1, (1.2, 1.0, .5))
    for _ in range(8):
        k, s_ = m.r.randrange(4), m.r.uniform(-1.0, 1.0)
        q = [(s_, -MURO - .09), (MURO + .09, s_), (s_, MURO + .09), (-MURO - .09, s_)][k]
        if k == 0 and abs(q[0] - PUERTA) < .62:
            continue
        for _ in range(m.r.choice((2, 4))):
            ob.yuyo(m, (q[0] + m.r.uniform(-.09, .09), q[1] + m.r.uniform(-.04, .04), 0), m.r.uniform(.05, .11), 5)
    for x, y in ((-.98, -MURO - .10), (.98, -MURO - .12), (MURO + .11, .72), (MURO + .09, -.72)):
        m.roca((x, y, .010), m.r.uniform(.030, .050), .75, m.r.uniform(.7, .95))


def pendones(m):
    """Dos banderas largas del reino, a los lados de la escalera."""
    for x, d in ((-.60, (-1, -.10, 0)), (.54, (1, -.10, 0))):
        S.pendon(m, (x, -1.13, PATIO), 1.12, .20, .66, d, 1.12)
        m.torno((x, -1.13, PATIO), [(.060, 0), (.055, .05), (.024, .07)], 8, "piedra", MARMOL)
        m.torno((x, -1.13, PATIO + 1.115), [(.012, 0), (.020, .014), (.001, .060)], 6, "bronce", ORO)


@pieza
def candil(m, x):
    """El farol de piedra de cada lado del pórtico. Devuelve dónde va la llama."""
    c = V((x, TERRAZA[1] + .06, TERRAZA[3]))
    m.torno(c, [(.045, 0), (.030, .02), (.022, .10), (.055, .125), (.055, .140), (.038, .140), (.001, .130)], 8, "piedra", por(MARMOL, 1.0))
    return m.M @ (c + ARRIBA * .165)


# ---------- el daño ----------
def _en_techo(x, ye, ze, yc, zc, t, curva):
    """Un punto del agua del sur de un techo, encima de las tejas, y para dónde sube: las cuentas de partes.agua()."""
    n = V((0, ze - zc, yc - ye)).normalized()
    return V((x, yc + (ye - yc) * t, zc + (ze - zc) * (1 - (1 - t) ** (1 + curva)))) + n * .072, V((0, yc - ye, zc - ze))


HUECOS = [(.42, CY - .90, E1, CY - .47, Q1, .50, .34), (-.30, CY - .68, E2, CY - .35, Q2, .48, .34), (.16, CY - .372, Q2 - .010, CY, CUMBRERA, .52, .14)]


def golpes(m):
    """Dañado: a la torre de adelante se le cayó el techo, y hay un boquete en el de abajo del salón."""
    z = TZ1 + .082 + .275
    with puesto(m, TORRES, -TORRES):
        m.cara([V((a * .155, b * .155, z)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("hueco", .1, .05)] * 4, ARRIBA)
        for a, b in (((-.17, -.15, z), (.10, .02, z + .17)), ((.16, -.14, z), (-.04, .05, z + .20)), ((.15, .16, z), (.02, .02, z + .12))):
            m.viga(a, b, .030, .032, tono=por(CARBON, 1.5), bisel=0)
    x, *q = HUECOS[0]
    c, b = _en_techo(x, *q)
    F.agujero(m, c, (1, 0, 0), b, .36, .30)
    escombros(m, 1.00, 1.30, -1.66, -1.60, 7, alto=.055)
    escombros(m, .50, .98, -1.62, -1.45, 11, alto=.055)
    escombros(m, .55, 1.02, -1.05, -.55, 10, PATIO, .050)


def incendio(m):
    """Muy dañado: el techo de arriba abierto, y vigas quemadas en el patio."""
    for (x, *q), w, h in zip(HUECOS[1:], (.36, .30), (.28, .30)):
        c, b = _en_techo(x, *q)
        F.agujero(m, c, (1, 0, 0), b, w, h)
    for a, b in (((.62, -1.12, PATIO), (.86, -.42, .74)), ((-.86, -.98, PATIO + .02), (-.50, -.40, .70)), ((-.70, -.62, PATIO), (-1.10, -.86, .20))):
        m.viga(a, b, .050, .050, tono=por(CARBON, 1.3), bisel=0)
    escombros(m, -1.02, -.48, -1.02, -.50, 9, PATIO, .050)


LUGARES = {}


def armar():
    m, suelta, golpe, fuego = Malla(6400), Malla(6401), Malla(6402), Malla(6403)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris + suelta.tris - antes}")
        antes = m.tris + suelta.tris
    with puesto(m, 0, 0, 0, GIRO), puesto(suelta, 0, 0, 0, GIRO):
        torres(m, suelta); van("torres")
        muralla(m); van("muralla")
        patio(m); van("patio")
        porton(m); van("portón")
        terraza(m); van("terraza")
        escalera(m); van("escalera")
        salon(m); van("salón")
        cumbrera(m); van("cumbrera")
        for sg in (-1, 1):
            guardian(m, PUERTA + sg * .53, -MURO - .215, sg)
        rampa_tallada(m); van("dragones")
        LUGARES["Incienso"] = incensario(m, -.76, -.82); van("incensario")
        campana(m, .70, -.84); van("campana")
        pabellones(m); van("pabellones")
        LUGARES["bandera"] = mastil(m)
        pendones(m); van("mástil y pendones")
        LUGARES["Candil1"], LUGARES["Candil2"] = candil(m, -.52), candil(m, .45)
        ofrendas(m); van("ofrendas")
    for q, f in ((golpe, golpes), (fuego, incendio)):
        with puesto(q, 0, 0, 0, GIRO):
            f(q)
    G = O.en(0, 0, GIRO)
    LUGARES.update({f"fuego_{i + 1}": G @ _en_techo(*h)[0] for i, h in enumerate(HUECOS)})
    print("  " + ", ".join(cuenta), flush=True)
    for q in (m, suelta, golpe, fuego):
        O.cerrar(q, 8, .010, rayos=32)
    golpe.paneles = fuego.paneles = []
    return {"sede": m, "sano_techo": suelta, "dano1_golpes": golpe, "dano2_incendio": fuego}


def bandera():
    S.bandera().objeto("bandera", "normando_viento").location = LUGARES["bandera"] + V((.018, 0, 0))


if __name__ == "__main__":
    import sede_obra
    # la bandera cae con su palo; las llamas se apagan apenas se mueve lo suyo
    sede_obra.PRENDIDOS = lambda: {"bandera": (LUGARES["bandera"], True)}
    taller.sacar("china_sede", armar, (1024, 1024), 8, extras=bandera, salida=etnia.carpeta(D), huella=(4, 4), obras=taller.con_obra({"sede": sede_obra}, sys.modules[__name__], S, O, ob))
    taller.anotar("edificios/edificio1_6.tscn", {k: v for k, v in LUGARES.items() if k != "bandera" and not k.startswith("fuego_")})
