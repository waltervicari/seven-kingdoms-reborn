"""El fuerte mogol de 3x3: el Fuerte Rojo de Agra en chico, de arenisca roja con filetes de mármol, como los de la India de los emperadores mogoles.

Se reconoce como fuerte por lo mismo que los otros: el recinto cerrado con su portón al sur, el cuerpo alto adentro, las armas gigantes atadas contra el
muro del oeste y el escudo enorme al lado del portón. Lo demás es de los suyos, y al revés de su sede, que es blanca y de rezar:
  la muralla     doble, una baja y otra alta atrás, de esquinas redondas y con las almenas en hoja, que son las de Agra
  el portón      la Puerta del Elefante: un arco hondo entre dos torres de ocho lados con filetes de mármol, cada una con su templete; las hojas llevan
                 púas de hierro a la altura de la frente de un elefante, y a los lados hay dos elefantes de piedra con su manta. Arriba, los timbales
  el pabellón    el Panch Mahal de Fatehpur Sikri: pisos de puras columnas, cada uno más chico y corrido, que terminan en un templete con la cúpula del reino
  las armas      el talwar, un sable muy curvo con su pomo de disco; el katar, la daga de puño en H; la maza de aletas; el ankus, el gancho de guiar
                 elefantes; y dos lanzas con su banderola
  el escudo      el dhal: redondo, abombado, con cuatro bollones y la media luna
El color del reino va en las cúpulas, la tienda de campaña del patio, el toldo de la terraza, los paños de las torres, la faja del portón y el escudo:
siempre con mármol blanco al lado, que lo despega de la piedra roja cuando el reino también es rojo. Lo de la época está escrito de memoria.

Todo se arma derecho, frente al sur, y el conjunto se gira GIRO grados. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import malla  # noqa: E402
import objetos as ob  # noqa: E402
import obra as O  # noqa: E402
import partes as T  # noqa: E402
import sede as X  # noqa: E402  (también deja afuera del mapa propio lo que se rompe: X._sin_lo_roto)
import taller  # noqa: E402
from atlas import PX, REG  # noqa: E402
from malla import ARRIBA, Malla, V, alto_reg, pieza, por, ruido, terna, uvr  # noqa: E402
from mathutils import Matrix  # noqa: E402
from sede import base, cerca, eje_, giro_de, ojiva, puesto  # noqa: E402

GIRO = 14
A, RE = 1.12, .40                              # medio lado del recinto, por afuera, y el radio de sus esquinas
Z1, Z2 = .30, .66                              # los dos adarves: el de la muralla baja y el de la alta
D1, D2, D3 = -.125, -.145, -.29                # cuánto entra la muralla alta (al pie y arriba), y su cara de adentro
PATIO = .05
GX, GY = -.13, -1.09                           # el portón: su medio, y la cara del arco
TX, TY, TA, HT = .405, -1.01, .205, .97        # las torres: a los lados, su centro, la apotema y el alto
PC = (.17, .34)                                # el pabellón

ROJA = (.70, .285, .225)                        # sobre «arenisca»
ROSADA = (.86, .42, .34)
OSCURA = (.52, .22, .18)
MARMOL = (1.24, 2.02, 2.06)
SOLADO = (.92, .80, .66)
ACERO = (.92, .95, 1.02)
BRONCE = (.80, .56, .30)
MADERA = (.62, .42, .32)


def cascote(m, c, r, achata, tono):
    """Una piedra suelta, del color que se le diga."""
    antes, m.tinte = m.tinte, V(tono)
    m.roca(c, r, achata, 1.0)
    m.tinte = antes


# ---------- la muralla ----------
def camino():
    """El recorrido de la muralla, del lado oeste del portón, por el oeste y el norte, hasta el lado este: (punto, para afuera, largo hasta ahí)."""
    a, r, k = A, RE, cerca(6, 3)
    paso = cerca(.17, .55)
    q = []

    def recta(p0, p1, n):
        c = max(1, round((V(p1) - V(p0)).length / paso))
        q.extend((V(p0).lerp(V(p1), i / c), V(n)) for i in range(c + 1))

    def curva(cx, cy, g0):
        for i in range(1, k):
            g = math.radians(g0 - 90 * i / k)
            n = V((math.cos(g), math.sin(g), 0))
            q.append((V((cx, cy, 0)) + n * r, n))
    b = a - r
    recta((GX - TX, -a, 0), (-b, -a, 0), (0, -1, 0))
    curva(-b, -b, 270)
    recta((-a, -b, 0), (-a, b, 0), (-1, 0, 0))
    curva(-b, b, 180)
    recta((-b, a, 0), (b, a, 0), (0, 1, 0))
    curva(b, b, 90)
    recta((a, b, 0), (a, -b, 0), (1, 0, 0))
    curva(b, -b, 360)
    recta((b, -a, 0), (GX + TX, -a, 0), (0, -1, 0))
    s, l = [0.0], 0.0
    for (p, _), (o, _) in zip(q, q[1:]):
        l += (o - p).length
        s.append(l)
    return [(p, n, x) for (p, n), x in zip(q, s)]


def en_camino(C, s):
    for (p, n, a), (q, u, b) in zip(C, C[1:]):
        if s <= b and b > a:
            t = (s - a) / (b - a)
            return p.lerp(q, t), n.lerp(u, t).normalized()
    return C[-1][0], C[-1][1]


def tira(m, C, per, tono, hacia, reg="arenisca", u0=0.0):
    """Una faja a lo largo de la muralla: per = [(cuánto sale, z, v del atlas, claridad)]."""
    h = {"afuera": lambda p: V((p[0], p[1], .02)), "adentro": lambda p: V((-p[0], -p[1], .02)), "arriba": ARRIBA}[hacia]
    m.grilla(lambda i, j: (C[i][0] + C[i][1] * per[j][0] + ARRIBA * per[j][1], uvr(reg, u0 + C[i][2], per[j][2]), por(tono, per[j][3] * (1 + .16 * ruido((C[i][2] * 1.9, per[j][1] * 4, per[j][0]), 1, 9)))), len(C) - 1, len(per) - 1, hacia=h)


HOJA = [(-.50, 0), (.50, 0), (.50, .46), (.40, .70), (.18, .88), (0, 1.0), (-.18, .88), (-.40, .70), (-.50, .46)]


@pieza
def almena(m, p, n, w, h, g, tono=ROJA, filo=False, rota=0.0):
    """Una almena en hoja, como las de Agra. filo = con su filete de mármol. rota = cuánto le falta de arriba."""
    p, n = V(p), V(n).normalized()
    d = ARRIBA.cross(n)
    q = [HOJA[i] for i in (0, 1, 2, 5, 8)] if malla.BAJO else HOJA
    if rota:
        q = [(-.5, 0), (.5, 0), (.5, .30 + .2 * m.r.random()), (.1, .62 - .3 * rota), (-.2, .42), (-.5, .5 - .3 * rota)]
    t, u, v = por(tono, m.r.uniform(.84, 1.12)), m.r.uniform(0, 3), m.r.choice((.02, .145, .27))
    en = lambda a, b, c: p + d * (a * w) + ARRIBA * (b * h) + n * c
    uv = lambda a, b: uvr("arenisca", u + a * w, v + (1 - b) * min(h, .11))
    for c, s, k in ((g / 2, 1, 1.0), (-g / 2, -1, .86)):
        m.cara([en(a, b, c) for a, b in q], [uv(a, b) for a, b in q], n * s, por(t, k))
    for (a0, b0), (a1, b1) in list(zip(q, q[1:] + q[:1]))[1:]:
        e = d * (b1 - b0) * h - ARRIBA * (a1 - a0) * w
        m.cara([en(a0, b0, g / 2), en(a1, b1, g / 2), en(a1, b1, -g / 2), en(a0, b0, -g / 2)], [uvr("arenisca", u + e_, v + f) for e_, f in ((0, 0), (.05, 0), (.05, .03), (0, .03))], e, por(t, 1.28))
    if rota:
        return
    if filo:                                   # la hoja de mármol embutida
        k = [(a * .60, .10 + b * .72) for a, b in q]
        m.cara([en(a, b, g / 2 + .003) for a, b in k], [uvr("arenisca", .37 + a * w, .02 + (1 - b) * h * .6) for a, b in k], n, MARMOL)
    elif not malla.BAJO:                       # y la tronera
        m.cara([en(a, b, g / 2 + .002) for a, b in ((-.09, .16), (.09, .16), (.09, .50), (0, .60), (-.09, .50))], [uvr("hueco", .1, .05)] * 5, n, (.8, .7, .6))


def muralla(m, alto):
    """alto = la malla de lo que se cae: las almenas de la esquina del sudoeste, la que se ve."""
    C = camino()
    L = C[-1][2]
    tira(m, C, [(0, Z1, .02, 1.05), (.030, .10, .24, .95), (.060, -.03, .40, .70)] if not malla.BAJO else [(0, Z1, .02, 1.05), (.060, -.03, .40, .72)], ROJA, "afuera")
    tira(m, C, [(0, Z1, .1, 1.0), (D1, Z1, .2, .80)], SOLADO, "arriba")
    tira(m, C, [(D2, Z2, .02, 1.08), (D1, Z1, .37, .74)], ROJA, "afuera", u0=1.7)
    tira(m, C, [(D2, Z2, .1, 1.0), (D3, Z2, .22, .92)], SOLADO, "arriba")
    tira(m, C, [(D3, Z2, .02, .85), (D3, PATIO, .47, .60)], ROJA, "adentro", u0=.6)
    # el cordón de mármol de cada una, y la moldura de abajo
    for o, z, s, t in ((D2, Z2 - .045, .024, MARMOL), (0, Z1 - .040, .022, ROSADA)):
        tira(m, C, [(o, z + .020, .30, 1.1), (o + s, z, .315, 1.0), (o, z - .020, .33, .55)], t, "afuera", u0=.4)
    rotas = {21: .6, 30: .3, 37: .9, 52: .5}
    n1, n2 = 45, 41
    for filas, off, z, w, h, g in ((n1, -.030, Z1 - .004, .118, .130, .046), (n2, D2 - .030, Z2 - .004, .125, .160, .052)):
        m.sembrar(f"almenas{filas}")
        alto.sembrar(f"almenas{filas}")
        for i in range(filas):
            s = L * (i + .5) / filas
            p, n = en_camino(C, s)
            q = p + n * off + ARRIBA * z
            if s < 1.05 and filas == n2 or s < .75:
                almena(alto, q, n, w, h, g)
            else:
                almena(m, q, n, w, h, g, rota=rotas.get(i + (0 if filas == n1 else 9), 0))
    if not malla.BAJO:                         # las aspilleras de la muralla baja, cada una con su dintel
        for i in range(24):
            p, n = en_camino(C, L * (i + .5) / 24)
            d = ARRIBA.cross(n)
            f = lambda a, b, c: p + d * a + n * (.003 + c + .15 * (Z1 - b)) + ARRIBA * b
            m.cara([f(a, b, .004) for a, b in ((-.013, .09), (.013, .09), (.013, .19), (0, .21), (-.013, .19))], [uvr("hueco", .1, .05)] * 5, n, (.8, .7, .6))
            m.mancha(f(0, .09, .01), "chorro", .05, .1, .5)
        for i in range(46):                    # sillares cambiados, más claros o más oscuros
            fila, s = m.r.randrange(2), L * (i + m.r.random()) / 46
            z = Z2 - .20 - .125 * fila
            q = [en_camino(C, max(0, min(L, s + e))) for e in (0, .12 + .06 * m.r.random())]
            s_ = .003 + (Z2 - z) * .055
            m.cara([a + b * (D2 + s_ + c) + ARRIBA * (z + e) for a, b, e, c in ((*q[0], 0, .003), (*q[1], 0, .003), (*q[1], .105, 0), (*q[0], .105, 0))], [uvr("arenisca", .35 + e, .015 + g) for e, g in ((0, .1), (.14, .1), (.14, 0), (0, 0))], q[0][1], por(ROJA, m.r.choice((.72, .80, 1.20, 1.34))))
    for i in range(30):                        # rombos de mármol embutidos
        s = L * (i + .5) / 30
        if not TA + .06 < s < L - TA - .06:    # ahí ya es la torre del portón
            continue
        p, n = en_camino(C, s)
        d = ARRIBA.cross(n)
        c = p + n * (D2 + .016) + ARRIBA * (Z2 - .125)
        m.cara([c - d * .030, c - ARRIBA * .036 + n * .002, c + d * .030, c + ARRIBA * .036 - n * .002], [uvr("arenisca", .35 + e, .05 + g) for e, g in ((0, .03), (.03, .06), (.06, .03), (.03, 0))], n, MARMOL)
    for i in range(16):
        p, n = en_camino(C, L * (i + .3) / 16)
        m.mancha(p + n * D2 + ARRIBA * (Z2 - .06), "chorro", m.r.uniform(.07, .14), m.r.uniform(.2, .4), .95)
        m.mancha(p + n * .02 + ARRIBA * (Z1 - .06), "chorro", m.r.uniform(.07, .14), m.r.uniform(.15, .28), .95)
        if i % 2:
            m.mancha(p + n * .07 + ARRIBA * .02, "barro", m.r.uniform(.12, .22), 0, .8)


@pieza
def patio(m):
    a = A + D3 + .02
    k = 4
    for i in range(k):
        for j in range(k):
            q = [(-a + 2 * a * (i + e) / k, -a + 2 * a * (j + f) / k) for e, f in ((0, 0), (1, 0), (1, 1), (0, 1))]
            m.cara([V((x, y, PATIO)) for x, y in q], [uvr("arenisca", 2 + x, .46 - f * .44) for (x, y), f in zip(q, (0, 0, 1, 1))], ARRIBA, por(SOLADO, .80))


# ---------- templetes ----------
def cupula(m, c, r, gajos=8, alto=1.36):
    """Del color del reino, sobre un loto de mármol y con la punta blanca."""
    c = V(c)
    m.torno(c - ARRIBA * .004, [(r * .84, -.014), (r * 1.00, .004), (r * .98, .022), (r * .80, .030)], cerca(16, 12), "arenisca", MARMOL)
    if malla.BAJO and r < .15:                 # de lejos, las chicas van sin gajos: ocho lados, claros y oscuros
        P_ = [(.80, 0), (1.0, .32), (.82, .80), (.36, 1.16), (.05, 1.44)]
        m.grilla(lambda i, j: (c + V((math.cos(math.pi * i / 4) * r * P_[j][0], math.sin(math.pi * i / 4) * r * P_[j][0], .016 + P_[j][1] * r * alto / 1.44)), uvr("manto", .4 + i * .05, .02 + .1 * j), terna(1.14 - .22 * (i % 2))), 8, 4, hacia=lambda p: p - c)
    else:
        X.bulbo(m, c + ARRIBA * .016, r, gajos, (1.22, 1.22, 1.22), alto, "manto")
    z = c.z + .016 + r * alto * .925
    h = max(.10, r * .80)
    k = h / .16
    m.torno((c.x, c.y, z), [(.066 * k, -.026 * k), (.060 * k, .004), (.022 * k, .022 * k), (.018 * k, .034 * k), (.036 * k, .056 * k), (.014 * k, .080 * k), (.020 * k, .098 * k), (.001, .16 * k)] if not malla.BAJO else
            [(.070 * k, -.030 * k), (.020 * k, .022 * k), (.036 * k, .056 * k), (.001, .16 * k)], 9, "arenisca", MARMOL)
    return z + h


@pieza
def pilar(m, c, h, r=.020, tono=ROSADA):
    """Una columna de los pisos: fina, cuadrada abajo, con su capitel abierto."""
    c = V(c)
    if malla.BAJO:
        m.torno(c, [(r * 1.1, 0), (r * 1.3, h)], 7, "arenisca", tono, fase=math.pi / 4)
        return
    t = por(tono, m.r.uniform(.90, 1.08))
    m.torno(c, [(r * 1.7, 0), (r * 1.6, h * .10), (r * 1.05, h * .16), (r * .92, h * .74), (r * 1.25, h * .77), (r * 1.0, h * .81), (r * 2.1, h)], 6, "arenisca", t)


@pieza
def templete(m, c, r, h, n=6, cupu=None):
    """Chhatri: columnas en rueda, el alero de losas y la cúpula del reino."""
    c = V(c)
    m.torno(c, [(r * 1.32, 0), (r * 1.32, .026), (.001, .027)], cerca(12, 11), "arenisca", ROSADA)
    for i in range(n):
        a = 2 * math.pi * (i + .5) / n
        pilar(m, c + V((math.cos(a) * r, math.sin(a) * r, .026)), h, r * .115 + .004, ROSADA)
    z = .026 + h
    if not malla.BAJO:
        m.torno(c + ARRIBA * (z - .003), [(r * 1.1, 0), (.001, .0005)], 12, "arenisca", por(OSCURA, .45))
    m.torno(c + ARRIBA * z, [(r * 1.10, .002), (r * 1.62, -.022), (r * 1.62, -.008), (r * 1.12, .030), (r * 1.06, .050), (r * .84, .052)] if not malla.BAJO else [(r * 1.1, 0), (r * 1.62, -.020), (r * 1.10, .034), (r * .8, .050)], cerca(12, 11), "arenisca", ROSADA)
    return cupula(m, c + ARRIBA * (z + .050), cupu or r * 1.12)


# ---------- el portón ----------
def ocho(cx, cy, a):
    """Los ocho lados: (esquina, para dónde corre, largo). El 0 mira al sur, el 1 al sudeste."""
    R = a / math.cos(math.pi / 8)
    q = [V((cx + R * math.cos(math.radians(-112.5 + 45 * i)), cy + R * math.sin(math.radians(-112.5 + 45 * i)), 0)) for i in range(8)]
    return [(q[i], (q[(i + 1) % 8] - q[i]).normalized(), (q[(i + 1) % 8] - q[i]).length) for i in range(8)]


def pared(m, p, n, x0, x1, z0, z1, c0=0.0, c1=0.0, tono=ROJA, k0=.86, k1=1.05, u=None):
    """Un paño de arenisca, de z0 a z1; c0 y c1, cuánto sale abajo y arriba."""
    u = m.r.uniform(0, 3) if u is None else u
    z = min(.47, z1 - z0)
    m.cara([p(x0, z0, c0), p(x1, z0, c0), p(x1, z1, c1), p(x0, z1, c1)], [uvr("arenisca", u + x, v) for x, v in ((x0, .015 + z), (x1, .015 + z), (x1, .015), (x0, .015))], n, [por(tono, k0)] * 2 + [por(tono, k1)] * 2)


def chapita(m, p, n, pts, c, tono, reg="arenisca"):
    m.cara([p(x, z, c) for x, z in pts], [uvr(reg, .30 + x, .47 - .45 * min(1, abs(z))) for x, z in pts], n, tono)


def marco(m, p, n, r, c, g, tono):
    """Un filete que sigue una línea."""
    for (x0, z0), (x1, z1) in zip(r, r[1:]):
        m.viga(p(x0, z0, c), p(x1, z1, c), g, g * .8, arriba=n, reg="arenisca", tono=tono, bisel=0, caps=False, oculta=-n)


@pieza
def torre(m, alto, cx, pano):
    """Una de las dos del portón, de ocho lados: talud, dos pisos de arcos ciegos fileteados de mármol, la cornisa, las almenas y el templete."""
    H = HT
    for i, (o, d, L) in enumerate(ocho(cx, TY, TA)):
        n, p = base(o, d)
        vista = i in (0, 1, 7, 2, 6)
        e = .024                               # lo que ensancha el talud en cada esquina
        z = min(.47, .36)
        m.cara([p(-e, -.03, .058), p(L + e, -.03, .058), p(L, .34, 0), p(0, .34, 0)], [uvr("arenisca", i * .7 + x, v) for x, v in ((0, .02 + z), (L, .02 + z), (L, .02), (0, .02))], n, [por(ROJA, .72)] * 2 + [por(ROJA, .98)] * 2)
        pared(m, p, n, 0, L, .34, H - .05, tono=ROJA, k0=.92, k1=1.04, u=i * .7 + 1)
        for z, s, h, t in ((.345, .014, .030, MARMOL), (H - .115, .012, .024, MARMOL), (H - .035, .036, .060, ROSADA)):
            m.viga(p(-s * .4, z, s / 2 - .004), p(L + s * .4, z, s / 2 - .004), s + .008, h, arriba=ARRIBA, reg="arenisca", tono=por(t, m.r.uniform(.92, 1.05)), bisel=cerca(.15, 0), caps=False, oculta=-n)
        if vista and not (pano and i == 0):     # el arco ciego
            w, z0, h = L * .62, .43, .32
            q = [(L / 2 + a, z0 + b) for a, b in [(-w / 2, 0), *ojiva(w, h * .58, h, cerca(8, 4)), (w / 2, 0)]]
            chapita(m, p, n, q, .003, OSCURA)
            marco(m, p, n, q + q[:1], .006, .016, MARMOL)
            if not malla.BAJO:
                chapita(m, p, n, [(L / 2 - .010, .50), (L / 2 + .010, .50), (L / 2 + .010, .62), (L / 2, .64), (L / 2 - .010, .62)], .006, (.8, .7, .6), "hueco")
        elif vista:
            O.colgadura(m, p(L / 2, H - .13, .004), d, L * .86, .56, n=n, reg="manto", sale=.012, onda=.008, tono=1.20, vara=False, dorso=False, rota=.04)
            for s in (-1, 1):                  # las orillas blancas del paño
                m.viga(p(L / 2 + s * L * .40, H - .13, .034), p(L / 2 + s * L * .40, H - .67, .036), .018, .006, arriba=n, reg="lona", tono=1.1, bisel=0, caps=False, oculta=-n)
        almena((alto if cx < GX else m) if vista else m, p(L / 2, H - .008, -.028), n, L * .82, .150, .050, filo=vista)
        m.mancha(p(L * .3, H - .12, .01), "chorro", .06, .25, .7)
    q = [o + ARRIBA * (H - .01) for o, _, _ in ocho(cx, TY, TA)]
    m.cara(q, [uvr("arenisca", 1 + v.x, .25 + (v.y - TY) * .5) for v in q], ARRIBA, SOLADO)


@pieza
def puerta(m):
    """El arco hondo con su marco, las enjutas de mármol, la faja del reino, las dos hojas con púas y arriba la azotea de los timbales."""
    x0, x1, y1, H, w, h = GX - .24, GX + .24, -.78, 1.0, .325, .66
    n, p0 = base((GX, GY, 0), (1, 0, 0))
    p = p0
    q = ojiva(w, h * .60, h, cerca(12, 6))
    fondo = .13
    zf = H - .145                              # donde empieza la faja
    for a, b in ((-.24, -w / 2), (w / 2, .24)):
        pared(m, p, n, a, b, 0, .45, k0=.80, k1=.95, u=1)
        pared(m, p, n, a, b, .45, zf, k0=.95, k1=1.05, u=2)
    r = [(-w / 2, 0.0), *q, (w / 2, 0.0)]
    m.grilla(lambda i, j: (p(q[i][0], q[i][1] + (zf - q[i][1]) * j, 0), uvr("arenisca", 2 + q[i][0], .02 + (zf - q[i][1]) * (1 - j)), ROJA), len(q) - 1, 1, hacia=n)
    m.grilla(lambda i, j: (p(r[i][0], r[i][1], -fondo * j), uvr("arenisca", 3 + .1 * i, .02 + .13 * j), por(ROSADA, .92 - .40 * j)), len(r) - 1, 1, hacia=lambda x: p(0, h * .5) - x)
    marco(m, p, n, [(a * 1.10, b * 1.022) for a, b in r], .008, .026, MARMOL)
    for s in (-1, 1):                          # una flor de mármol en cada enjuta
        k = cerca(6, 4)
        c = (s * w * .43, h + .045)
        for i in range(k):
            a = 2 * math.pi * i / k
            u, v = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
            chapita(m, p, n, [(c[0], c[1]), (c[0] + u[0] * .022 + v[0] * .012, c[1] + u[1] * .022 + v[1] * .012), (c[0] + u[0] * .036, c[1] + u[1] * .036), (c[0] + u[0] * .022 - v[0] * .012, c[1] + u[1] * .022 - v[1] * .012)], .004, MARMOL)
    # la faja: del reino, entre dos listones de mármol
    m.cara([p(a, b, .014) for a, b in ((-.24, zf), (.24, zf), (.24, H - .02), (-.24, H - .02))], [uvr("banda", *k) for k in ((.07, .105), (.55, .105), (.55, .001), (.07, .001))], n, (1.2, 1.2, 1.2))
    for z in (zf - .008, H - .012):
        m.viga(p(-.24, z, .012), p(.24, z, .012), .036, .024, reg="arenisca", tono=MARMOL, bisel=cerca(.15, 0), caps=False, oculta=-n)
    # las hojas, con sus herrajes y las púas
    zh = h * .80
    m.cara([p(a, b, -fondo) for a, b in r], [uvr("hueco", .1 + a * .1, .06 - b * .05) for a, b in r], n, (.7, .6, .5))
    for s in (-1, 1):
        k, wl = cerca(4, 2), w / 2 - .006
        for i in range(k):
            a = s * (wl * (i + .5) / k + .004)
            t = min(zh, max(z for x, z in q if abs(x) >= abs(a) - .03) - .01)
            m.viga(p(a, .02, -fondo + .022), p(a, t, -fondo + .022), wl / k - .003, .026, arriba=n, reg="tabla", tono=por(MADERA, m.r.uniform(.85, 1.15)), bisel=.1, caps=True, oculta=-n)
        for z in (.10, .30, .47):
            m.viga(p(s * .008, z, -fondo + .038), p(s * wl, z, -fondo + .038), .034, .010, arriba=n, reg="hierro", tono=1.3, bisel=0, caps=False, oculta=-n)
        for z in cerca((.16, .235, .365, .425), (.235, .40)):
            for a in cerca((.030, .080, .130), (.045, .115)):
                m.torno(p(s * a, z, -fondo + .034), [(cerca(.013, .018), 0), (.009, .020), (.001, .075)] if not malla.BAJO else [(.020, 0), (.001, .080)], cerca(5, 5), "acero", ACERO, giro=eje_(n))
    m.bloque(p(0, .012, .02), (w + .06, .20, .03), "arenisca", .008, tono=por(ROSADA, .85), sin=("z-", "y+"))
    # el macizo de atrás, la azotea y sus almenas
    n2, pb = base((GX + .24, y1, 0), (-1, 0, 0))
    pared(m, pb, n2, 0, .48, .55, H, k0=.8)
    pared(m, pb, n2, 0, .48, .05, .55, k0=.6, k1=.8)
    chapita(m, pb, n2, [(.24 + a, b * .85) for a, b in r], .004, (.8, .7, .6), "hueco")
    for sx in (-1, 1):
        ns, ps = base((GX + sx * .24, (GY if sx > 0 else y1), 0), (0, sx, 0))
        pared(m, ps, ns, 0, y1 - GY, .55, H, k0=.85)
    m.cara([V((a, b, H - .012)) for a, b in ((x0, GY), (x1, GY), (x1, y1), (x0, y1))], [uvr("arenisca", *k) for k in ((0, .4), (.48, .4), (.48, .06), (0, .06))], ARRIBA, SOLADO)
    for i in range(3):
        almena(m, p(-.155 + .155 * i, H - .004, -.022), n, .125, .125, .046, filo=True)
    for i in range(3):
        almena(m, pb(.085 + .155 * i, H - .010, -.022), n2, .125, .125, .046)


@pieza
def timbal(m, x, y, z, r):
    """Naqqara: el timbal de cobre que se toca arriba del portón, con su parche y las tiras del reino."""
    c = V((x, y, z))
    m.torno(c, [(r * .35, 0), (r * .78, r * .30), (r * 1.0, r * .80), (r * 1.02, r * 1.10)][cerca(0, 1):], cerca(14, 9), "oro", por(BRONCE, .75))
    m.torno(c + ARRIBA * r * 1.02, [(r * 1.03, -.012), (r * 1.10, 0), (r * 1.06, .014), (r * .96, .012)], 9 if malla.BAJO else 14, "manto", 1.15)
    m.torno(c + ARRIBA * (r * 1.02 + .008), [(r * .98, 0), (.001, .003)], 14, "lona", 1.1)


# ---------- el elefante ----------
@pieza
def elefante(m, x, y, giro, e, trompa=1):
    """Uno de los dos de piedra que guardan la puerta: blanco, con la trompa en alto y la manta del reino. e = su largo de cuerpo."""
    piedra, e_ = por(MARMOL, .80), e
    with puesto(m, x, y, 0, giro):             # mira a +X
        m.bloque((e * .05, 0, .045), (e * 1.22, e * .80, .09), "arenisca", .010, tono=ROSADA, sin=("z-",))
        q = lambda a, b, c: V((a * e, b * e, .09 + c * e))
        g = eje_((1, 0, -.02))
        m.torno(q(-.52, 0, .66), [(.001, 0), (.16 * e, .02 * e), (.29 * e, .14 * e), (.34 * e, .38 * e), (.33 * e, .62 * e), (.27 * e, .86 * e), (.18 * e, 1.0 * e)], 14, "arenisca", piedra, giro=g)
        for a, b in ((-.30, -.19), (-.30, .19), (.27, -.19), (.27, .19)):
            m.tubo(q(a, b, -.02), q(a, b, .58), .115 * e, .14 * e, 9, reg="arenisca", tono=por(piedra, .92), caps=(False, False))
        m.torno(q(.38, 0, .84), [(.001, -.02 * e), (.17 * e, .03 * e), (.235 * e, .16 * e), (.21 * e, .30 * e), (.12 * e, .40 * e), (.001, .43 * e)], 12, "arenisca", por(piedra, 1.04), giro=eje_((1, 0, .15)))
        tr = ((.74, .84, .110), (.88, .66, .088), (.95, .46, .070), (1.05, .32, .058), (1.18, .34, .048), (1.24, .46, .040)) if trompa > 0 else ((.72, .84, .115), (.92, .74, .095), (1.03, .84, .080), (1.05, 1.04, .068), (1.00, 1.24, .056), (1.03, 1.42, .046))
        tr = (tr[0], tr[1], tr[3], tr[5]) if malla.BAJO else tr
        for (a, c, r0), (b, d, r1) in zip(tr, tr[1:]):
            m.tubo(q(a, 0, c), q(b, 0, d), r0 * e, r1 * e, 8, reg="arenisca", tono=piedra, caps=(False, b == tr[-1][0]))
        for s in (-1, 1):
            o = [(.46, .18, 1.08), (.34, .36, 1.12), (.20, .47, .98), (.17, .46, .76), (.27, .38, .56), (.40, .28, .52), (.47, .20, .72)]          # la oreja
            medio_ = q(.36, s * .24, .82)      # hundida al medio
            for k in (1, -1):
                for u, v in zip(o, o[1:] + o[:1]):
                    m.cara([medio_, q(u[0], s * u[1], u[2]), q(v[0], s * v[1], v[2])], [uvr("arenisca", .37 + w[0] * .1, .02 + w[2] * .05) for w in ((.36, 0, .8), u, v)], V((.7 * k, s * .5 * k, 0)), [por(piedra, e * (1 if k > 0 else .8)) for e in (.80, 1.12, 1.12)])
            m.tubo(q(.70, s * .12, .70), q(1.00, s * .17, .60), .034 * e, .012 * e, 6, reg="revoque", tono=(1.2, 1.12, .95))
        # la manta y la frentera, del reino, con su orla blanca
        k, na = cerca(4, 2), cerca(10, 6)
        for i0, i1, reg, t in ((-.98, .98, "manto", 1.2), (-1.12, -.98, "lona", 1.1), (.98, 1.12, "lona", 1.1)):
            f = lambda i, j: (q(-.36 + .58 * i / k, .375 * math.sin(i0 * 1.35 + (i1 - i0) * 1.35 * j / na), .665 + .365 * math.cos(i0 * 1.35 + (i1 - i0) * 1.35 * j / na) - .02), uvr(reg, .2 + .1 * i / k, .06 + .1 * j / na), terna(t))
            m.grilla(f, k, na if reg == "manto" else 1, hacia=lambda v: v - q(-.05, 0, .60))
        for e in (-.36, .22):                  # la orla de adelante y la de atrás
            m.grilla(lambda i, j: (q(e + .07 * (i - .5), .382 * math.sin(-1.32 + 2.64 * j / na), .650 + .372 * math.cos(-1.32 + 2.64 * j / na)), uvr("lona", .2 + .03 * i, .06 + .1 * j / na), terna(1.12)), 1, na, hacia=lambda v: v - q(e, 0, .60))
        for s in (-1, 1):
            m.torno(q(.745, s * .175, .965), [(.020 * e_, 0), (.001, .012 * e_)] if not malla.BAJO else [(.02 * e_, 0), (.001, .01 * e_)], 5, "hueco", (.6, .5, .4), giro=eje_((.5, s, .2)))
        m.cara([q(.60, -.12, 1.06), q(.60, .12, 1.06), q(.80, 0, .86)], [uvr("manto", *v) for v in ((.1, .1), (.13, .1), (.12, .13))], (1, 0, 1), (1.2,) * 3)


# ---------- el pabellón ----------
def losa(m, x, y, z, w, d, h, tono=ROSADA, piso=None):
    T.losa(m, x, y, z - h, w, d, h, tono=tono)


def alero(m, w, d, z, sale, cae, cx, cy, mensulas=.21):
    """El alero de losas, con el canto de mármol: es la raya que parte los pisos."""
    T.alero_piedra(m, w, d, z, sale, cae, cx=cx, cy=cy, tono=ROSADA, mensulas=mensulas)
    for o, dr, L in O.lados(w + 2 * sale, d + 2 * sale, cx, cy):
        n, p = base(o + ARRIBA * (z - cae), dr)
        m.cara([p(0, -.017, .002), p(L, -.017, .002), p(L, .005, .002), p(0, .005, .002)], [uvr("arenisca", *v) for v in ((0, .04), (L, .04), (L, .02), (0, .02))], n, MARMOL)
        m.cara([p(0, .003, .002), p(L, .003, .002), p(L, .010, -.016), p(0, .010, -.016)], [uvr("arenisca", *v) for v in ((0, .04), (L, .04), (L, .02), (0, .02))], n + ARRIBA * 2, MARMOL)


@pieza
def columnata(m, cx, cy, w, d, z, h, nx, ny, nucleo, telas=()):
    """Un piso de puras columnas, con su cuarto cerrado al medio, la viga tallada, el alero y la azotea."""
    pts = [(cx - w / 2 + w * i / (nx - 1), cy + s * d / 2) for i in range(nx) for s in (-1, 1)] + [(cx + s * w / 2, cy - d / 2 + d * j / (ny - 1)) for j in range(1, ny - 1) for s in (-1, 1)]
    for a, b in pts:
        pilar(m, (a, b, z), h, .021)
    nw, nd, nx_, ny_ = nucleo
    for o, dr, L in O.lados(nw, nd, nx_, ny_):
        n, p = base(o + ARRIBA * z, dr)
        pared(m, p, n, 0, L, 0, h, tono=OSCURA, k0=.62, k1=.50)
        c = max(1, round(L / .22))
        for i in range(c):
            a = ojiva(.10, .13, .22, cerca(6, 2))
            chapita(m, p, n, [(L * (i + .5) / c + u, v) for u, v in [(-.05, 0), *a, (.05, 0)]], .004, (.8, .7, .6), "hueco")
    for o, dr, L in O.lados(w + .05, d + .05, cx, cy):         # la viga, tallada, de mármol
        n, p = base(o + ARRIBA * (z + h), dr)
        k, al = round(L * 1.75 * 14) / 14, alto_reg("talla") - .003
        m.cara([p(0, -.008), p(L, -.008), p(L, .052), p(0, .052)], [uvr("talla", *v) for v in ((0, al), (k, al), (k, .002), (0, .002))], n, por(MARMOL, .86))
    m.cara([V((cx + a * (w + .05) / 2, cy + b * (d + .05) / 2, z + h - .008)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("arenisca", .1, .1)] * 4, -ARRIBA, por(OSCURA, .5))
    alero(m, w + .05, d + .05, z + h + .062, .072, .034, cx, cy)
    m.cara([V((cx + a * (w + .05) / 2, cy + b * (d + .05) / 2, z + h + .064)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("arenisca", *v) for v in ((0, .46), (w, .46), (w, .46 - min(.44, d)), (0, .46 - min(.44, d)))], ARRIBA, SOLADO)
    return z + h + .064


@pieza
def baranda(m, x0, y0, x1, y1, z, h=.065):
    """Un antepecho de piedra calada."""
    a, b = V((x0, y0, z)), V((x1, y1, z))
    d, L = (b - a).normalized(), (b - a).length
    n, c = d.cross(ARRIBA), max(1, round((b - a).length / .38))
    for i in range(c):
        p, q = a + d * (L * i / c), a + d * (L * (i + 1) / c)
        for s in (1, -1):
            m.cara([p + n * .008 * s, q + n * .008 * s, q + n * .008 * s + ARRIBA * h, p + n * .008 * s + ARRIBA * h], [uvr("celosia", *k) for k in ((.012, .012 + h), (.012 + min(.40, L / c), .012 + h), (.012 + min(.40, L / c), .012), (.012, .012))], n * s, por(MARMOL, .60))
    m.viga(a + ARRIBA * h, b + ARRIBA * h, .028, .018, reg="arenisca", tono=MARMOL, bisel=0)


def pabellon(m, alto):
    """El cuerpo alto: una planta cerrada y tres de columnas, cada una más chica y corrida al este; a la izquierda quedan las terrazas."""
    x, y = PC
    w, d, z0 = .98, .78, .58
    for k, (o, dr, L) in enumerate(O.lados(w, d, x, y)):
        n, p = base(o, dr)
        pared(m, p, n, 0, L, PATIO, .32, k0=.7, k1=.85)
        pared(m, p, n, 0, L, .32, z0, k0=.85, k1=1.02)
        c = 4 if L > .8 else 3
        for i in range(c):
            r = [(L * (i + .5) / c + a, .10 + b) for a, b in [(-.075, 0), *ojiva(.15, .20, .33, cerca(8, 4)), (.075, 0)]]
            chapita(m, p, n, r, .004, por(OSCURA, .7))
            marco(m, p, n, r, .006, .016, MARMOL)
    alero(m, w, d, z0 + .012, .075, .034, x, y)
    m.cara([V((x + a * w / 2, y + b * d / 2, z0 + .014)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("arenisca", *v) for v in ((0, .46), (w, .46), (w, .02), (0, .02))], ARRIBA, SOLADO)
    z = columnata(m, x, y + .01, .84, .62, z0 + .014, .31, 5, 4, (.52, .34, x + .04, y + .04))
    x2, y2 = x + .135, y + .055
    a, b = x - .435, x + .435
    baranda(m, a, y - .31, x2 - .29, y - .31, z)
    baranda(m, a, y + .33, a, y - .31, z)
    zz = columnata(m, x2, y2, .53, .44, z, .28, 4, 3, (.30, .22, x2, y2 + .02))
    x3, y3 = x2 + .02, y2 + .01
    baranda(m, x2 - .28, y2 - .235, x2 + .28, y2 - .235, zz, .05)
    baranda(m, x2 + .28, y2 - .235, x2 + .28, y2 + .235, zz, .05)
    for i in (-1, 1):
        for j in (-1, 1):
            pilar(m, (x3 + i * .135, y3 + j * .135, zz), .23, .024)
    zt = zz + .23
    for o, dr, L in O.lados(.33, .33, x3, y3):
        n, p = base(o + ARRIBA * zt, dr)
        m.cara([p(0, -.008), p(L, -.008), p(L, .05), p(0, .05)], [uvr("talla", *v) for v in ((0, .10), (.57, .10), (.57, .002), (0, .002))], n, por(MARMOL, .9))
    alero(m, .33, .33, zt + .058, .070, .034, x3, y3, 0)
    losa(m, x3, y3, zt + .085, .33, .33, .035)
    CUPULA[:] = [x3, y3, zt + .085]
    punta = cupula(alto, (x3, y3, zt + .095), .185, 10, 1.40)
    # la terraza del oeste: la alfombra, los almohadones del que manda y su toldo del reino
    T.alfombra(m, (x - .27, y - .05, z), .40, .22, math.pi / 2, 1.2)
    for s in (-1, 1):
        m.torno((x - .27 + s * .05, y + .10, z + .030), [(.001, -.045), (.026, -.036), (.028, .036), (.001, .045)], 9, "lienzo", 1.1, giro=eje_((1, 0, 0)))
    t0 = zz - .055
    T.toldo(alto, (a + .02, y + .31, t0 - .02), (x2 - .31, y + .31, t0 + .03), (a + .02, y - .17, t0 - .09), (x2 - .31, y - .17, t0 - .04), comba=.030, reg="manto", tono=1.22, palos=z)
    # las cortinas corridas, entre columna y columna
    for i, c in enumerate((-.32, .32)):
        O.colgadura(m, V((x + c, y - .318, z0 + .31)), V((1, 0, 0)), .13, .27, n=V((0, -1, 0)), reg="manto", sale=.012, onda=.012, tono=1.15, vara=False, dorso=False)
    return punta, (a + .015, y + .315, z)


@pieza
def carpa(m, x, y, w, h):
    """La tienda de campaña del emperador, plantada en el patio: el techo del reino, de lados hundidos, con nervios y volado blancos."""
    z0 = .46
    k, ku = cerca(5, 2), cerca(6, 2)
    per = lambda t: (w / 2 * (1 - t) ** 1.0, z0 + h * (t ** 1.55 * .62 + t * .38))
    for g in range(4):
        R = Matrix.Rotation(g * math.pi / 2, 3, "Z")
        n = R @ V((0, -1, 0))

        def f(i, j):
            r, z = per(j / k)
            s = 2 * i / ku - 1
            hund = .012 * (1 - s * s) * (1 - j / k)
            return V((x, y, 0)) + R @ V((s * r, -r + hund, z - hund)), uvr("manto", .1 + g * .5 + .4 * j / k, .02 + .28 * i / ku), terna(1.22 - .10 * (1 - s * s))
        m.grilla(f, ku, k, hacia=n + ARRIBA)
        pts = [V((x, y, 0)) + R @ V((-per(t)[0], -per(t)[0], per(t)[1] + .004)) for t in (i / k for i in range(k + 1))]
        for a, b in zip(pts, pts[1:]):
            m.tubo(a, b, .012, .012, 5, reg="lona", tono=1.12, caps=(False, False))
        c = cerca(6, 4)
        for i in range(c):                     # el volado, en ondas
            a, b = (V((x, y, z0)) + R @ V((w * (e / c - .5), -w / 2, 0)) for e in (i, i + 1))
            m.cara([a, b, b - ARRIBA * .035, (a + b) / 2 - ARRIBA * .070, a - ARRIBA * .035], [uvr("lona", *v) for v in ((.1, .1), (.18, .1), (.18, .14), (.14, .17), (.1, .14))], n, (1.12,) * 3)
        O.colgadura(m, V((x, y, z0 - .02)) + n * (w / 2 - .02), R @ V((1, 0, 0)), w * .92, z0 - PATIO - .03, n=n, reg="lona", sale=0, onda=.010, tono=.95, vara=False, dorso=False)
    m.torno((x, y, z0 + h - .01), [(.018, 0), (.030, .018), (.012, .036), (.022, .058), (.001, .11)], 8, "arenisca", MARMOL)


@pieza
def mastil(m, p):
    p, h = V(p), 1.62
    m.tubo(p, p + ARRIBA * h, .022, .015, 8, segs=3, tono=(1.05, .85, .68), caps=(False, False))
    m.torno(p + ARRIBA * h, [(.016, 0), (.034, .018), (.030, .036), (.010, .052), (.001, .10)], 9, "oro", por(BRONCE, 1.1))
    return m.M @ (p + ARRIBA * (h - .19))


# ---------- las armas ----------
def forro(m, a, b, r, tramos):
    """Vueltas de tela del reino en un asta: [(z0, z1)] desde el pie."""
    e, L = (b - a).normalized(), (b - a).length
    for z0, z1 in tramos:
        k = cerca(4, 1)
        for i in range(k):
            z, s = z0 + (z1 - z0) * i / k, (z1 - z0) / k
            f = 1.10 - .14 * z / L
            m.tubo(a + e * z, a + e * (z + s * .98), r * f + .010, r * f + .006, cerca(8, 9), reg="manto", tono=m.r.uniform(1.05, 1.25), caps=(False, False))


AFUERA = A + .125                              # a cuánto del medio va el pie de las armas


def hoja(m, c, eje, a, n, lomo, filo, esp, k, t0=1.0, u=.05, largo=.8):
    """Una hoja plana entre dos curvas: lomo(s) y filo(s) dan (a lo ancho, a lo largo). Gruesa en el lomo, nada en el filo."""
    ts = cerca((0, .22, .60, 1), (0, .45, 1))
    al = REG["acero"][3] / PX

    def f(i, j, sn):
        s, t = i / k, ts[j]
        (x0, y0), (x1, y1) = lomo(s), filo(s)
        e = esp * (.8 if t == 0 else 1.0 if t < .5 else .55 if t < .9 else .05) * (1 - .6 * s ** 4)
        return c + a * (x0 + (x1 - x0) * t) + eje * (y0 + (y1 - y0) * t) + n * (sn * e), uvr("acero", u + largo * s, al * (.06 + .88 * t)), por(terna(t0), (.74, .66, .92, 1.35)[j] if len(ts) == 4 else (.74, .82, 1.30)[j])
    for sn in (-1, 1):
        m.grilla(lambda i, j: f(i, j, sn), k, len(ts) - 1, hacia=n * sn)
    m.grilla(lambda i, j: f(i, 0, 1 - 2 * j), k, 1, hacia=-a)


def _marco_de(eje, ancha):
    eje = V(eje).normalized()
    a = V(ancha) - eje * eje.dot(V(ancha))
    a.normalize()
    return eje, a, eje.cross(a)


@pieza
def talwar(m, p, largo, inclina, frente, k=1.0):
    """El sable: la hoja muy curva, que se ensancha antes de la punta, la cruz corta, el puño forrado del reino y el pomo de disco."""
    eje, a, n = _marco_de(V((*inclina, 1)), frente)
    p, G = V(p), eje_(eje)
    m.torno(p + eje * .02, [(.001, -.03), (.10 * k, -.012), (.115 * k, .010), (.050 * k, .022), (.030 * k, .040)], 12, "acero", por(ACERO, .9), giro=G)       # el pomo
    m.tubo(p + eje * .06, p + eje * .34, .034 * k, .042 * k, 8, reg="manto", tono=1.15, caps=(False, False))
    c = p + eje * .36
    m.viga(c - a * .15 * k, c + a * .15 * k, .055, .045, arriba=n, reg="acero", tono=por(ACERO, .95), bisel=cerca(.3, 0))
    for s in (-1, 1):
        m.torno(c + a * .16 * k * s, [(.001, -.034), (.034, -.012), (.034, .012), (.001, .034)], 8, "acero", ACERO, giro=G)
    m.viga(c - eje * .03, c + eje * .13, .055, .050, arriba=n, reg="acero", tono=por(ACERO, .8), bisel=0)
    L = largo - .36
    g = lambda s: -.50 * L * (s ** 2.1) * .72                                      # para dónde se va la curva
    w = lambda s: k * (.150 - .030 * s + .085 * math.exp(-((s - .80) / .13) ** 2)) * (1 if s < .84 else math.sqrt(max(0, 1 - ((s - .84) / .16) ** 2)) * .97 + .03)
    # medida a lo ancho según la curva: la hoja gira con ella
    def borde(s, e):
        t = .01
        d = V((g(min(1, s + t)) - g(max(0, s - t)), 0, L * (min(1, s + t) - max(0, s - t)))).normalized()
        return g(s) + d.z * e, L * s - d.x * e
    hoja(m, c + eje * .02, eje, a, n, lambda s: borde(s, -w(s) * .42 if s < .84 else -w(s) * .42), lambda s: borde(s, w(s) * .58), .020, cerca(18, 9), por(ACERO, 1.35), .56, .36)
    return c, eje


@pieza
def katar(m, p, largo, ancho, inclina, frente):
    """La daga de puño: dos barras largas unidas por dos agarraderas, y la hoja ancha en triángulo con su nervio."""
    eje, a, n = _marco_de(V((*inclina, 1)), frente)
    p = V(p)
    h = largo * .42
    for s in (-1, 1):
        m.viga(p + a * s * ancho * .36, p + a * s * ancho * .40 + eje * h, .050, .036, arriba=n, reg="acero", tono=por(ACERO, .85), bisel=cerca(.25, 0))
    for z in (.36, .60):
        m.tubo(p - a * ancho * .38 + eje * h * z, p + a * ancho * .38 + eje * h * z, .026, .026, 8, reg="manto", tono=1.15, caps=(False, False))
        m.torno(p + eje * h * z, [(.026, -.03), (.044, 0), (.026, .03)], 8, "acero", ACERO, giro=eje_(a))
    m.viga(p - a * ancho * .47 + eje * h, p + a * ancho * .47 + eje * h, .075, .060, arriba=n, reg="acero", tono=por(ACERO, .95), bisel=cerca(.3, 0))
    c, L = p + eje * (h + .02), largo - h
    per = lambda s: ancho * .42 * (1 - s) ** .72 * (1 - .10 * math.sin(math.pi * min(1, s * 1.6)))
    for s in (-1, 1):
        k, al = cerca(8, 4), REG["acero"][3] / PX
        for sn in (-1, 1):
            m.grilla(lambda i, j: (c + eje * L * i / k + a * s * per(i / k) * (0, .82, 1)[j] + n * sn * (.030, .014, .001)[j] * (1 - i / k * .8), uvr("acero", .56 + .36 * i / k, al * (.5 - .44 * (0, .82, 1)[j])), por(ACERO, (1.30, .74, 1.4)[j])), k, 2, hacia=n * sn + a * s * .2)


@pieza
def maza(m, p, alto, r, inclina, vendas):
    """La maza de aletas: ocho hojas de acero en rueda y una punta."""
    p = V(p)
    top = p + V((*inclina, 1)) * alto
    e = (top - p).normalized()
    m.tubo(p, top, r * 1.1, r * .9, 8, reg="acero", tono=por(ACERO, .62), caps=(False, False))
    forro(m, p, top, r, vendas)
    G = eje_(e)
    R, H = .185, .40
    m.torno(top - e * .10, [(r, 0), (r * 1.7, .02), (r * 1.4, .05), (r * 1.6, .25), (r * 1.4, H + .06), (r * 1.8, H + .09), (r * .9, H + .12), (.001, H + .30)], 9, "acero", por(ACERO, .9), giro=G)
    k = cerca(8, 6)
    q = [(r, .04), (.62 * R, .06), (.80 * R, .14), (R, .25), (.80 * R, .36), (.40 * R, H + .04), (r, H + .05)]
    for i in range(k):
        d = G @ V((math.cos(2 * math.pi * i / k), math.sin(2 * math.pi * i / k), 0))
        l = e.cross(d)
        pts = [top + e * (b - .10) + d * a_ for a_, b in q]
        for s in (1, -1):
            m.cara([v + l * .006 * s for v in pts], [uvr("acero", .2 + b, .02 + a_ * .9) for a_, b in q], l * s, [por(ACERO, t) for t in (.6, .8, 1.0, 1.35, 1.0, .8, .6)])


@pieza
def ankus(m, p, alto, r, inclina, frente):
    """El gancho de los que guían elefantes: una punta derecha y otra que se vuelve."""
    eje, a, n = _marco_de(V((*inclina, 1)), frente)
    p = V(p)
    top = p + eje * alto
    m.tubo(p, top, r * 1.1, r * .9, 8, segs=2, tono=(1.02, .72, .52), caps=(False, False))
    forro(m, p, top, r, ((alto * .48, alto * .56), (alto * .80, alto * .90)))
    G = eje_(eje)
    m.torno(top - eje * .04, [(r, 0), (r * 1.7, .02), (r * 1.3, .05), (r * 1.3, .12), (r * 1.8, .15), (r * 1.1, .18)], 9, "oro", BRONCE, giro=G)
    O.hoja_lanza(m, top + eje * .10, eje, a, .52, .15)
    k = cerca(9, 5)                            # el gancho
    pts = [(top + eje * (.12 + .27 * math.sin(math.pi * t * 1.12)) + a * (.02 + .30 * (1 - math.cos(math.pi * t * 1.0)) / 2 * 1.25), .040 * (1 - t) ** .7 + .003) for t in (i / k for i in range(k + 1))]
    for (q0, r0), (q1, r1) in zip(pts, pts[1:]):
        m.tubo(q0, q1 + (q1 - q0) * .05, r0, r1, 8, reg="acero", tono=por(ACERO, 1.1), caps=(False, False))


@pieza
def lanza(m, p, alto, largo, ancho, r, inclina, frente, vendas, banderola=None):
    p = V(p)
    top = p + V((*inclina, 1)) * alto
    e = (top - p).normalized()
    m.tubo(p, top, r * 1.12, r * .88, 8, segs=3, combado=.010, tono=por((1.02, .74, .54), m.r.uniform(.9, 1.1)), caps=(False, False))
    forro(m, p, top, r, vendas)
    m.torno(top - e * .08, [(r * .95, 0), (r * 1.6, .015), (r * 1.2, .035), (r * 1.7, .080), (r * .8, .16)], 9, "oro", BRONCE, giro=eje_(e))
    O.hoja_lanza(m, top + e * .04, e, frente, largo, ancho, tono=.95)
    if banderola:                              # una cola del reino atada abajo del hierro
        d = V(frente).normalized()
        l, h = banderola
        k = cerca(6, 3)
        f = m.r.uniform(0, 6)
        for sg in (1, -1):
            m.grilla(lambda i, j: (top - e * (.10 + h * (j - .0) * (1 - .8 * i / k) + .10 * (i / k) ** 1.4 + h * .4 * i / k) + d * (l * i / k) + d.cross(e) * (.025 * math.sin(f + i * 1.3) * i / k + .002 * sg), uvr("manto", .2 + l * i / k, .1 + h * j), terna((1.2 if sg > 0 else .8) + .1 * math.sin(f + i * 1.3))), k, 1, hacia=d.cross(e) * sg)


def armas(m):
    m.sembrar("armas")
    ancha = lambda g=0: V((math.cos(math.radians(-GIRO + g)), math.sin(math.radians(-GIRO + g)), 0))
    pies = []

    def pie(y, ix, iy, sale=0.0):
        q = V((-AFUERA - sale, y, 0))
        pies.append((q, V((ix, iy, 1))))
        return q
    lanza(m, pie(.90, .02, .02), 2.22, .66, .215, .040, (.02, .02), ancha(5), ((1.5, 1.66), (1.95, 2.05)), (.42, .17))
    maza(m, pie(.68, -.055, .0), 2.02, .044, (-.055, .0), ((1.30, 1.50),))
    talwar(m, pie(.36, .125, .0, .02), 2.55, (.125, .0), ancha(0), 1.12)
    ankus(m, pie(.06, .045, .0), 1.66, .042, (.045, .0), -ancha(0))
    lanza(m, pie(-.16, -.035, -.02), 1.42, .60, .20, .038, (-.035, -.02), ancha(-8), ((.98, 1.12),))
    katar(m, pie(-.46, -.02, -.05, .01) + ARRIBA * .06, 1.34, .32, (-.02, -.05), ancha(0))
    for z in (.50, 1.02):                      # las dos varas que las agarran, y las ataduras
        q = [p + d * z + V((.055, 0, 0)) for p, d in (pies if z < 1 else pies[:-1])]      # la de arriba atravesaba la hoja del katar
        for u, v in zip(q, q[1:]):
            s = (v - u) * .10
            m.tubo(u - s, v + s, .022, .020, 6, tono=por(MADERA, m.r.uniform(1.1, 1.5)), caps=(False, False))
        for i, (p, d) in enumerate(pies[:-1]):
            O.atadura(m, p + d * z, .046, 3)
    for y in (.80, .20, -.32):
        m.viga((-A + .16, y, .50), (-AFUERA - .02, y - .01, .495), .044, .044, tono=por(MADERA, 1.2))
    for p, d in pies:
        O.piedras_al_pie(m, [p + V((-.05, .03, 0)), p + V((.02, -.06, 0))], m.r, (.024, .044))


# ---------- el escudo ----------
@pieza
def dhal(m):
    """El escudo redondo, abombado: cuero pintado del reino con el canto de acero, cuatro bollones, la media luna y una orla de mármol pintado."""
    R = .445
    c, n = V((.87, -1.36, R + .015)), V((-.10, -.965, .26)).normalized()
    a = ARRIBA.cross(n).normalized()
    b = n.cross(a)
    comba = lambda t: .150 * (1 - t * t)
    e = lambda r, g, f=0.0: c + a * (R * r * math.cos(g)) + b * (R * r * math.sin(g)) + n * (comba(r) + f)
    k = cerca(36, 20)

    def aro(rs, reg, tonos, x=0.0, f=0.0):
        q = len(rs) - 1
        m.grilla(lambda i, j: (e(rs[j], 2 * math.pi * i / k, f), uvr(reg, .06 + .16 * (1 + rs[j] * math.cos(2 * math.pi * i / k)), .05 + .11 * (1 + rs[j] * math.sin(2 * math.pi * i / k))) if reg != "acero" else uvr(reg, 1.0 * abs((2 * i / k) % 2 - 1), .02 + .16 * j / q), terna(tonos[j])), k, q, hacia=n, x=x)
    aro((0.001, .30, .52, .74), "manto", (1.28, 1.24, 1.18, 1.10))
    aro((.74, .80), "lona", (1.12, 1.12), f=.003)
    aro((.80, .91), "manto", (1.12, 1.02))
    aro((.90, .955, 1.0), "acero", (.95, 1.25, .85), f=.012)
    m.grilla(lambda i, j: (e(1.0, 2 * math.pi * i / k, .012 - .045 * j), uvr("acero", .02 * i, .05 + .03 * j), por(ACERO, .8)), k, 1, hacia=lambda p: p - c)
    m.cara([e(.995, -2 * math.pi * i / k, -.02) for i in range(k)], [uvr("tabla", .4 + .3 * math.cos(2 * math.pi * i / k), .2 + .15 * math.sin(2 * math.pi * i / k)) for i in range(k)], -n, (.5, .4, .34))
    B = Matrix((a, b, n)).transposed()
    for i in range(4):                         # los bollones: tapan los remaches de las manijas
        g = math.pi / 4 + math.pi / 2 * i
        q = e(.42, g, -.006)
        m.torno(q, [(.082, 0), (.078, .016), (.056, .016), (.050, .038), (.026, .058), (.001, .064)] if not malla.BAJO else [(.082, 0), (.076, .018), (.048, .040), (.001, .064)], cerca(12, 11), "acero", por(ACERO, 1.15), giro=B)
        if not malla.BAJO:
            for h in range(8):                 # y su corona de pétalos
                w = 2 * math.pi * h / 8
                u, v = a * math.cos(w) + b * math.sin(w), b * math.cos(w) - a * math.sin(w)
                m.cara([q + n * .008 + u * .078 + v * .024, q + n * .006 + u * .122, q + n * .008 + u * .078 - v * .024], [uvr("lona", *s) for s in ((.1, .1), (.13, .1), (.12, .12))], n, (1.1,) * 3)
    k2 = cerca(12, 6)                          # la media luna, arriba
    o = .60
    for i in range(k2):
        g0, g1 = (math.radians(-205 + 230 * (i + s) / k2) for s in (0, 1))
        w0, w1 = (math.sin(math.pi * (i + s) / k2) for s in (0, 1))
        f = lambda g, r: c + a * (R * r * math.cos(g)) + b * (R * (o + r * math.sin(g))) + n * (comba(min(1, math.hypot(r * math.cos(g), o + r * math.sin(g)))) + .010)
        m.cara([f(g0, .115), f(g1, .115), f(g1, .115 - .058 * w1), f(g0, .115 - .058 * w0)], [uvr("acero", *s) for s in ((.3, .1), (.34, .1), (.34, .14), (.3, .14))], n, por(ACERO, 1.35))
    for s in (-1, 1):                          # el puntal
        m.viga(e(.5, math.pi / 2 + .6 * s, -.14), (c.x + .16 * s, -1.13, .04), .040, .040, tono=por(MADERA, 1.2))


# ---------- lo que se usa ----------
@pieza
def usado(m):
    """El agua, las balas de piedra de las hondas, un fardo de caña para los elefantes y las tablas sobre el barro."""
    T.cantaros(m, .47, -1.40, 0, .046)
    for i in range(cerca(10, 5)):              # en la muralla del este
        a, r = 2.399 * i, .060 * math.sqrt(i / 10)
        cascote(m, (.88 + math.cos(a) * r, -.10 + math.sin(a) * r, Z2 + (.030 if i < 3 else .006)), .028, .9, (1.1, 1.05, .95))
    for x, y in ((GX + TX - .07, TY + .13), (.90, .35)):
        T.cantaro(m, (x, y, (HT - .01) if x < .5 else Z2), .038)
    for i in range(cerca(9, 5)):               # la caña
        a = m.r.uniform(-.25, .25)
        c = V((-.80 + .012 * i, -1.36 + .008 * (i % 3), .020 + .014 * (i % 4)))
        m.tubo(c - V((.13, a * .1, 0)), c + V((.15, a * .1, .012)), .011, .009, 5, reg="cuerda", tono=(.80, 1.15, .45), caps=(True, True))
    if not malla.BAJO:
        O.escalera_mano(m, V((.62, -.70, PATIO)), V((.80, -.80, Z2 + .10)), .10, 7, V((.4, .9, 0)).normalized())


@pieza
def alrededor(m):
    for _ in range(9):
        k, s_ = m.r.randrange(4), m.r.uniform(-1.0, 1.0)
        q = [(s_, -A - .18), (A + .15, s_), (s_, A + .15), (-A - .24, s_)][k]
        if k == 0 and abs(s_ - GX) < .3:
            continue
        for _ in range(m.r.choice((2, 4))):
            x, y, h = q[0] + m.r.uniform(-.08, .08), q[1] + m.r.uniform(-.04, .04), m.r.uniform(.05, .11)
            if max(abs(v) for v in m.M @ V((x, y, 0))) < 1.54:
                ob.yuyo(m, (x, y, 0), h, 5)
    for i in range(cerca(8, 5)):
        s = m.r.uniform(0, 6.28)
        x, y = max(-1, min(1, 1.5 * math.cos(s))) * (A + .12), max(-1, min(1, 1.5 * math.sin(s))) * (A + .12)
        cascote(m, (x, y, .008), m.r.uniform(.022, .042), .7, (.95, .62, .52))


# ---------- el daño ----------
CARBON = (.24, .20, .18)


@pieza
def escombros(m, x0, x1, y0, y1, n, z=0.0, alto=.05):
    for _ in range(n):
        c = V((m.r.uniform(x0, x1), m.r.uniform(y0, y1), z))
        t = MARMOL if m.r.random() < .15 else ROJA
        if m.r.random() < .65:
            m.bloque(c + ARRIBA * .022, (.105, .070, .050), "arenisca", 0, m.r.uniform(0, 3), (m.r.uniform(-.5, .5), m.r.uniform(-.4, .4)), tono=por(t, m.r.uniform(.7, 1.1)), jit=.007)
        else:
            cascote(m, c, m.r.uniform(.6, 1.2) * alto, .75, por((.95, .55, .46), m.r.uniform(.7, 1.1)))


@pieza
def boquete(m, en, w, h, n, puntas=11):
    """Un agujero de bordes rotos, con el relleno de ladrillo a la vista."""
    k = [(math.cos(2 * math.pi * i / puntas) * w / 2 * m.r.uniform(.70, 1.18), math.sin(2 * math.pi * i / puntas) * h / 2 * m.r.uniform(.70, 1.18)) for i in range(puntas)]
    for i in range(puntas):
        a, b = k[i], k[(i + 1) % puntas]
        for e0, e1, f, reg, t in ((0, .66, .014, "hueco", (.5, .45, .4)), (.66, 1.0, .011, "ladrillo", (.55, .42, .36))):
            q = [en(a[0] * e0, a[1] * e0, f), en(b[0] * e0, b[1] * e0, f), en(b[0] * e1, b[1] * e1, f), en(a[0] * e1, a[1] * e1, f)]
            m.cara(q if e0 else [q[0], q[2], q[3]], [uvr(reg, *s) for s in ((.10, .10), (.14, .10), (.14, .05), (.10, .05))][:4 if e0 else 3], n(q[2]), t)
        cascote(m, en((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, .004), m.r.uniform(.020, .036), .9, (.95, .55, .46))


def golpes(m):
    """Dañado: la torre izquierda del portón sin templete ni almenas, su cúpula en el suelo, la esquina del sudoeste mordida y la tienda y el toldo caídos."""
    m.sembrar("golpes")
    cx = GX - TX
    for i, (o, d, L) in enumerate(ocho(cx, TY, TA)):
        if i in (3, 4, 5):
            continue
        h = m.r.uniform(.03, .11)
        n, p = base(o, d)
        m.bloque(p(L * m.r.uniform(.3, .7), HT + h / 2 - .02, -.035), (L * m.r.uniform(.5, .9), .06, h), "arenisca", 0, giro_de(d), (0, m.r.uniform(-.12, .12)), tono=por(ROJA, m.r.uniform(.7, 1.0)), jit=.010, sin=("z-",))
    escombros(m, cx - .12, cx + .12, TY - .12, TY + .12, cerca(8, 5), HT - .01, .045)
    n, p = base((cx - .1, TY - TA, 0), (1, 0, 0))
    boquete(m, lambda x, z, f=0.0: p(.10 + x, .80 + z, f + .010), .20, .20, lambda q: n, 9)
    G = Matrix.Rotation(math.radians(74), 4, "Y")          # la cúpula, acostada al pie
    M = m.M
    m.M = M @ Matrix.Translation((-.83, -1.25, .10)) @ Matrix.Rotation(math.radians(-150), 4, "Z") @ G
    cupula(m, (0, 0, 0), .118)
    m.M = M
    C = camino()
    for s in (.42, .72):
        q, n1 = en_camino(C, s)
        d1 = ARRIBA.cross(n1)
        boquete(m, lambda x, z, f=0.0: q + d1 * x + n1 * (D2 + .012 + f) + ARRIBA * (.52 + z), .26, .24, lambda _: n1, 9)
    for i in range(cerca(9, 6)):               # lo que quedó de las almenas
        q, n1 = en_camino(C, .12 + .90 * i / cerca(9, 6))
        h = m.r.uniform(.02, .08)
        m.bloque(q + n1 * (D2 - .03) + ARRIBA * (Z2 + h / 2 - .008), (.10, .055, h), "arenisca", 0, giro_de(ARRIBA.cross(n1)), tono=por(ROJA, m.r.uniform(.7, 1.0)), jit=.010, sin=("z-",))
    escombros(m, -1.02, -.66, -1.34, -1.18, cerca(15, 10), 0, .055)
    # la cúpula grande: queda el arranque, con el borde roto, y adentro lo oscuro
    x, y, z = CUPULA
    c, r = V((x, y, z)), .185
    m.torno(c, [(r * .84, -.004), (r * 1.00, .014), (r * .98, .032), (r * .80, .040)], cerca(16, 12), "arenisca", MARMOL)
    k = cerca(18, 10)
    sube = [(.62 if .25 < i / k < .62 else .16) * m.r.uniform(.6, 1.5) for i in range(k)]
    for sg, q, tt in ((1, 1.0, 1.15), (-1, .90, .40)):
        m.grilla(lambda i, j: (c + V((math.cos(2 * math.pi * i / k), math.sin(2 * math.pi * i / k), 0)) * (r * q * (.82, .97, 1.0 - .22 * sube[i % k] ** 2)[j]) + ARRIBA * (.026 + r * sube[i % k] * (0, .45, 1.1)[j]), uvr("manto" if sg > 0 else "ladrillo", .4 + .03 * i, .10 - .04 * j), terna(tt * (1.1 - .2 * (i % 2)))), k, 2, hacia=lambda p: (p - c) * sg)
    m.torno(c + ARRIBA * .030, [(r * .84, 0), (.001, .002)], 12, "hueco", (.6, .5, .45))
    escombros(m, x - .22, x + .05, y - .24, y - .12, cerca(6, 4), z - .345, .04)
    # la tienda, en el piso
    k = cerca(7, 4)
    f0 = m.r.uniform(0, 6)
    m.grilla(lambda i, j: (V((-.62 + .42 * i / k, -.38 + .48 * j / k, PATIO + .10 + .07 * math.sin(f0 + i * 1.7 + j * .9) + .05 * math.sin(j * 2.1 - i))), uvr("manto", .3 + .5 * i / k, .02 + .26 * j / k), terna(.95 + .2 * math.sin(f0 + i * 1.7 + j))), k, k, hacia=ARRIBA)
    m.tubo((-.50, -.30, PATIO), (-.22, -.12, .62), .018, .015, 7, tono=por(MADERA, 1.2))


def incendio(m):
    """Muy dañado: la cúpula grande abierta, el pabellón tiznado y sin columnas en una punta, un boquete al lado del arco y vigas negras."""
    m.sembrar("incendio")
    x, y = PC
    n, p = base((x - .49, y - .39, 0), (1, 0, 0))
    e, pe = base((x + .49, y - .39, 0), (0, 1, 0))
    boquete(m, lambda a, b, f=0.0: pe(.42 + a, .40 + b, f + .012), .34, .28, lambda q: e)
    ng, pg = base((GX, GY, 0), (1, 0, 0))
    boquete(m, lambda a, b, f=0.0: pg(.13 + a, .80 + b, f + .024), .20, .20, lambda q: ng, 9)
    for a, b in (((x - .30, y - .36, .95), (x - .02, y - .02, 1.50)), ((x - .40, y + .10, .95), (x - .12, y - .16, 1.42)), ((.72, -.62, PATIO), (.52, -.20, .92)), ((GX - .22, -1.52, .02), (GX - .02, -1.22, .62))):
        m.viga(a, b, .046, .046, tono=por(CARBON, 1.3), bisel=0)
    m.cara([V((x - .27 + math.cos(i) * .17, y - .05 + math.sin(i) * .22, .972 + .001)) for i in (2 * math.pi * k / 9 for k in range(9))], [uvr("hueco", .1, .05)] * 9, ARRIBA, (.7, .6, .55))
    escombros(m, x - .42, x - .10, y - .28, y + .20, cerca(8, 5), .962, .045)
    escombros(m, GX + .02, GX + .24, -1.42, -1.28, cerca(8, 5), 0, .050)


CUPULA = [0, 0, 0]                             # dónde quedó la grande: lo deja pabellon()
PER = ((0, .80), (.25, .995), (.38, 1.0), (.54, .965), (.70, .885), (.86, .76), (1.0, .60), (1.12, .43), (1.22, .27))
LUGARES = {}


def armar():
    m, alto, golpe, fuego = Malla(8800), Malla(8801), Malla(8802), Malla(8803)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris + alto.tris - antes}")
        antes = m.tris + alto.tris
    with puesto(m, 0, 0, 0, GIRO), puesto(alto, 0, 0, 0, GIRO):
        muralla(m, alto); van("muralla")
        patio(m); van("patio")
        for s in (-1, 1):
            torre(m, alto, GX + s * TX, True); van("torre")
            templete(alto if s < 0 else m, (GX + s * TX, TY, HT - .012), .105, .175, 6); van("templete")
        templete(m, (-A + RE - .10, A - RE + .10, Z2 - .004), .110, .200, 6); van("templete")
        puerta(m); van("puerta")
        timbal(m, GX - .085, -.95, 1.0 - .012, .078)
        timbal(m, GX + .095, -.93, 1.0 - .012, .064); van("timbales")
        elefante(m, GX - .285, -1.325, -90, .212, -1)
        elefante(m, GX + .285, -1.325, -90, .212, -1); van("elefantes")
        punta, p = pabellon(m, alto); van("pabellón")
        LUGARES["bandera"] = mastil(m, p); van("mástil")
        carpa(alto, -.55, -.22, .46, .40); van("tienda")
        armas(m); van("armas")
        dhal(m); van("escudo")
        usado(m); alrededor(m); van("alrededor")
    print("  punta", round(punta, 2))
    for q, f in ((golpe, golpes), (fuego, incendio)):
        with puesto(q, 0, 0, 0, GIRO):
            f(q)
    print("  " + ", ".join(cuenta), flush=True)
    for q in (m, alto, golpe, fuego):
        O.cerrar(q, 9, .008, rayos=32)
    golpe.paneles = fuego.paneles = []
    return {"fuerte": m, "sano_alto": alto, "dano1_golpes": golpe, "dano2_incendio": fuego}


def bandera():
    T.pendon(1.08, .46).objeto("bandera", "normando_viento").location = LUGARES["bandera"] + V((.016, 0, 0))


if __name__ == "__main__":
    import fuerte_obra
    # la bandera cae con su asta
    fuerte_obra.PRENDIDOS = lambda: {"bandera": (LUGARES["bandera"], True)}
    taller.sacar("mogola_fuerte", armar, (1024, 1024), 9, extras=bandera, salida=etnia.carpeta(D), obras=taller.con_obra({"fuerte": fuerte_obra}, sys.modules[__name__], T, X, O, ob))
