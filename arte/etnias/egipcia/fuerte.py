"""El fuerte egipcio de 3x3: una fortaleza de Nubia, como las que los faraones de la dinastía XII levantaron en Buhen y en Mirgissa para cuidar el Nilo.

Se reconoce como fuerte por lo mismo que los otros: el recinto cerrado con su portón al sur, la torre alta al medio, las armas gigantes atadas al muro del
oeste, más altas que todo, y el escudo enorme al lado del portón. Lo demás es de ellos, y es lo contrario de su sede: aquella es un templo de piedra, con
obeliscos y mástiles; esto es un cuartel de adobe.
  los muros      de ladrillo crudo y muy en talud, con contrafuertes y torres cuadradas; cada tantas hiladas, una capa de esteras de junco, que ataba el
                 adobe. Arriba, una faja encalada y las almenas de punta redonda, también blancas: son la silueta
  el foso        seco, con su borde de piedra blanqueada, y un puente de tablas que se podía retirar
  el portón      hondo, entre dos torres con cornisa de gola y la faja del reino, como la de las torres de la sede; el disco con alas sobre el dintel
  la torre       el migdol: alta, con balcones de madera para tirar para abajo, como en los relieves de Medinet Habu; arriba, el toldo del vigía
  las armas      el khopesh, la espada en forma de hoz; el hacha de bronce de tres espigas; la maza de piedra blanca; y las lanzas de hoja de bronce
  el escudo      de punta redonda y pie recto, de cuero de vaca con su pelo; y en los muros, los de la guarnición
El color del reino: el toldo de la torre y el de la puerta, las fajas, los escudos, las vendas de las armas y la bandera.
Lo de la época está escrito de memoria, sin consultar fuentes.

Todo se arma derecho, frente al sur, y el conjunto se gira GIRO grados: se ven el frente y el muro de las armas. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import contextlib
import math
import pathlib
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
from mathutils import Matrix  # noqa: E402

GIRO = 13
A, TALUD, GR = .97, .085, .25                 # medio lado del recinto, por afuera y arriba; cuánto se abre abajo; y el espesor
ADARVE, CRESTA, PATIO = .52, .62, .03         # por dónde se camina, el borde del parapeto y el patio
E = .86                                       # el centro de cada torre de esquina
GX, GY = .03, -.985                           # el portón: el medio, y el centro de sus dos torres
TX, TW, TF, TH = .355, .33, .44, 1.13         # las torres del portón: a cuánto del medio, ancho y fondo de arriba, y alto hasta la cornisa
TC, TA, TB, HT = (.06, .27), .68, .60, 1.62   # la torre alta: centro, ancho y fondo de arriba, y alto
F0, F1 = 1.225, 1.315                         # el borde del foso, por adentro y por afuera

CRUDO = (.92, .70, .49)                       # el ladrillo de barro, en «adobe»
CHICO = 1.85                                  # por cuánto se achica el dibujo: estos muros son mucho más grandes que los de una casa
CAL = (1.22, 1.16, 1.04)                      # la cal de las almenas, en «yeso»
PISO = (.82, .72, .58)
ARENA = (1.20, .90, .56)                      # la piedra del portón, en «roca»
CLARA = (1.24, 1.12, .92)
BRONCE = (.60, .32, .12)                     # con «plata»: hojas de bronce bruñido
LOMO, HOJA, FILO = (.17, .19, .13), (.27, .135, .045), (1.02, .68, .34)      # el lomo verdoso, el cuerpo y el filo recién afilado
PARDO = (.62, .40, .24)                       # bronce viejo: aros y conteras
CEDRO = (.92, .62, .44)
ACACIA = (1.10, .86, .62)
CUERO = (.42, .27, .19)
CARBON = (.24, .20, .18)
NADA = (.50, .46, .42)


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
    return math.atan2(d[1], d[0])


def eje_(e):
    return V(e).to_track_quat("Z", "Y").to_matrix()


def met(u, v):
    """El metal bruñido, que en el atlas mide 0,78: pasando eso, vuelve en espejo."""
    w = REG["plata"][2] / PX - .02
    u = u % (2 * w)
    return uvr("plata", .01 + (u if u < w else 2 * w - u), min(v, alto_reg("plata") - .01))


def soga(m, p, r, eje=ARRIBA, vueltas=2):
    """Unas vueltas de soga, en una sola pieza."""
    if malla.BAJO:
        m.torno(V(p), [(r, 0), (r + .010, .010), (r + .010, .018 * vueltas - .010), (r, .018 * vueltas)], 8, "cuerda", .95, giro=eje_(eje))
        return
    q = [(r, 0)]
    for i in range(vueltas):
        q += [(r + .012, .018 * i + .009), (r + .003, .018 * i + .018)]
    m.torno(V(p), q, 7, "cuerda", m.r.uniform(.85, 1.1), giro=eje_(eje))


# ---------- el adobe ----------
def paramento(m, a, b, c, d, tono=CRUDO, come=.018, capa=.21, estera=True, paso=.15, z_cal=None):
    """Una cara de ladrillo crudo entre cuatro esquinas (abajo izquierda, abajo derecha, arriba derecha, arriba izquierda, vistas de afuera), comida por el
    viento y partida en tramos por las capas de estera. z_cal = desde esa altura va encalada, con el borde de abajo descascarado."""
    a, b, c, d = map(V, (a, b, c, d))
    n = (b - a).cross(d - a).normalized()
    L, H = (b - a).length, ((d - a).length + (c - b).length) / 2
    k, nu, nv = max(1, round(H / capa)), max(1, round(L / cerca(paso, .55))), cerca(2, 1)
    u, al = m.r.uniform(0, 4), min(alto_reg("adobe") - .02, CHICO * H / k)

    def p(s, t):
        q = a.lerp(b, s).lerp(d.lerp(c, s), t)
        borde = min(1, 9 * s, 9 * (1 - s)) * min(1, 7 * (1 - t))
        return q + n * (borde * (come * ruido(q, 2.6, 3) + cerca(come * .5, 0) * ruido(q, 7, 5)))
    for i in range(k):
        t0, t1 = i / k, (i + 1) / k
        v0 = m.r.uniform(.005, max(.006, alto_reg("adobe") - al - .005))
        tt = por(tono, m.r.uniform(.93, 1.05))
        m.grilla(lambda x, j: (p(x / nu, t0 + (t1 - t0) * j / nv), uvr("adobe", u + .53 * i + CHICO * L * x / nu, v0 + al * (1 - j / nv)), por(tt, (1 + .13 * ruido(p(x / nu, t0 + (t1 - t0) * j / nv), 2.1, 9)) * (.80 + .20 * min(1, (t0 + (t1 - t0) * j / nv) * H / .22)))), nu, nv, hacia=n)
        if estera and i and (i % 2 == 0 or k < 3) and not malla.BAJO and (z_cal is None or p(.5, t0).z < z_cal - .05):            # la capa de junco asoma, deshilachada
            for s0, s1 in ((0, .5), (.5, 1)):
                m.viga(p(s0, t0) + n * .003, p(s1, t0) + n * .003, .022, .016, arriba=ARRIBA, reg="cuerda", tono=por((.80, .66, .46), m.r.uniform(.85, 1.1)), bisel=0, caps=False, oculta=-n)
    if not malla.BAJO and L > .3 and estera:                      # las esquinas, comidas: ladrillos que asoman y ladrillos que faltan
        for s in (0, 1):
            for i in range(max(1, round(H * 3))):
                t = (i + m.r.uniform(.2, .8)) / max(1, round(H * 3))
                if z_cal is None or a.z + (d.z - a.z) * t < z_cal - .06:
                    q = p(s, t) + (b - a).normalized() * (.040 if s == 0 else -.040)
                    m.bloque(q - n * .020, (.088, .066, .038), "adobe", 0, giro_de(b - a) + m.r.uniform(-.10, .10), (0, m.r.uniform(-.06, .06)), tono=por(tono, m.r.uniform(.78, 1.18)), jit=.004)
    if estera and L > .3:                              # y remiendos de barro alisado, que tapan las hiladas
        for i in range(max(1, round(L * H * 4))):
            s0, w, h, q = m.r.uniform(.16, .84), m.r.uniform(.07, .16), m.r.uniform(.05, .11), cerca(11, 7)
            t0 = m.r.uniform(.12, .86 if z_cal is None else max(.2, (z_cal - .16 - a.z) / (d.z - a.z)))
            r_ = [m.r.uniform(.70, 1.2) for _ in range(q)]
            pts = [(s0 + math.cos(2 * math.pi * e / q) * w * r_[e] / L, t0 + math.sin(2 * math.pi * e / q) * h * r_[e] / H) for e in range(q)]
            tt, uu = por((.80, .56, .36), m.r.uniform(.9, 1.12)), m.r.uniform(0, 4)
            for e in range(q):
                g = [(s0, t0), pts[e], pts[(e + 1) % q]]
                m.cara([p(*x) + n * (.013 if x is g[0] else .008) for x in g], [uvr("azotea", uu + L * x[0], .05 + .5 * x[1]) for x in g], n, tt)
    if z_cal is not None:                              # la cal
        za, zb = (a.z + b.z) / 2, (c.z + d.z) / 2
        tc = (z_cal - za) / (zb - za)
        nc, sem = max(1, round(L / cerca(.034, .28))), m.r.uniform(0, 50)
        baja = [(.050 * ruido((x * L / nc * 5, sem, 0), 1) + cerca(.022, 0) * ruido((x * L / nc * 17, sem, 4), 1)) / H for x in range(nc + 1)]
        uu, vv = m.r.uniform(0, 4), m.r.uniform(.02, .4)
        m.grilla(lambda x, j: (p(x / nc, 1 - (1 - tc - baja[x]) * j) + n * (.010 - .004 * j), uvr("yeso", uu + L * x / nc, vv + (zb - z_cal) * j), por(CAL, (1.0, .88)[j])), nc, 1, hacia=n)
    return p, n


def esquinas(cx, cy, w, d, z):
    return [V((cx + x * w / 2, cy + y * d / 2, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def macizo(m, cx, cy, w, d, z0, z1, abre, lados="seno", **k):
    """Un cuerpo en talud: w y d son las medidas de arriba; abajo se abre «abre» de cada lado."""
    ab, ar = esquinas(cx, cy, w + 2 * abre, d + 2 * abre, z0), esquinas(cx, cy, w, d, z1)
    return {q: paramento(m, ab[i], ab[(i + 1) % 4], ar[(i + 1) % 4], ar[i], **k) for i, q in enumerate("seno") if q in lados}


@pieza
def almena(m, p, giro, w, h, g, tono=CAL, falta=0):
    """Una almena egipcia: derecha abajo y redonda arriba, como un escudo, y encalada. falta = de 0 a 1, cuánto se le cayó."""
    ca, sa = math.cos(giro), math.sin(giro)
    p, a, n = V(p), V((ca, sa, 0)), V((sa, -ca, 0))
    t = por(tono, m.r.uniform(.90, 1.06))
    r, k = w / 2, cerca(6, 4)
    q = [(-r * 1.04, 0), (r * 1.04, 0)] + [(r * math.cos(math.pi * i / k), h - r * .92 + r * .92 * math.sin(math.pi * i / k)) for i in range(k + 1)]
    if falta:
        c = h * (1 - falta)
        q = [(-r, 0), (r, 0), (r * .96, c * .8), (r * .35, c * 1.15), (-r * .2, c * .85), (-r * .97, c * 1.1)]
        t = por(t, (.80, .70, .58))
    u, v = m.r.uniform(0, 4), m.r.uniform(.05, .45)
    centro = (0, h * .45 * (1 - falta))
    for s in (1, -1):
        m.cara([p + a * x + ARRIBA * z + n * (s * g / 2) for x, z in q], [uvr("yeso", u + x, v + h - z) for x, z in q], n * s, [por(t, .90 + .12 * z / h) for x, z in q])
    for (x0, z0), (x1, z1) in zip(q[1:], q[2:] + q[:1]):
        o = V((0, 0, 0)) + a * ((x0 + x1) / 2 - centro[0]) + ARRIBA * ((z0 + z1) / 2 - centro[1])
        m.cara([p + a * x0 + ARRIBA * z0 + n * g / 2, p + a * x1 + ARRIBA * z1 + n * g / 2, p + a * x1 + ARRIBA * z1 - n * g / 2, p + a * x0 + ARRIBA * z0 - n * g / 2],
               [uvr("yeso", u + e, v + f) for e, f in ((x0, 0), (x1, 0), (x1, g), (x0, g))], o, por(t, 1.10 if z0 + z1 > h else .92))


def fila(m, o, d, L, n, z, w=.125, h=.150, g=.062, rotas=(), adentro=.036):
    """n almenas repartidas en L. rotas = {cuál: cuánto le falta}; 1, no está."""
    o, d = V(o), V(d)
    nn, rotas = d.cross(ARRIBA), dict(rotas)
    for i in range(n):
        f = rotas.get(i, 0)
        if f < 1:
            almena(m, V((*(o + d * (L * (i + .5) / n) - nn * adentro)[:2], z - .004)), giro_de(d), min(w, L / n * .84), h, g, falta=f)


@pieza
def tapa(m, cx, cy, w, d, z, hondo=.09, g=.072, piso=PISO):
    """La azotea de una torre: el borde del parapeto, su cara de adentro y el piso, más abajo."""
    e, i, b = esquinas(cx, cy, w, d, z), esquinas(cx, cy, w - 2 * g, d - 2 * g, z), esquinas(cx, cy, w - 2 * g, d - 2 * g, z - hondo)
    u = m.r.uniform(0, 4)
    for k in range(4):
        j = (k + 1) % 4
        L = (e[j] - e[k]).length
        n = (e[j] - e[k]).normalized().cross(ARRIBA)
        m.cara([e[k], e[j], i[j], i[k]], [uvr("yeso", u + a, b_) for a, b_ in ((0, .2), (L, .2), (L - g, .2 - g), (g, .2 - g))], ARRIBA, por(CAL, 1.0))
        m.cara([i[k], i[j], b[j], b[k]], [uvr("yeso", u + a, b_) for a, b_ in ((g, .3), (L - g, .3), (L - g, .3 + hondo), (g, .3 + hondo))], -n, por(CAL, .74))
    K.piso_de(m, w - 2 * g, d - 2 * g, z - hondo, cx, cy, piso)


def ronda(m, cx, cy, wx, wy, z, nx, ny, rotas=(), corona=None, **k):
    """Las almenas de una torre. rotas = {(lado, cuál): cuánto}; corona = la malla donde van las que se caen (las del sur y el oeste)."""
    e, rotas = esquinas(cx, cy, wx, wy, z), dict(rotas)
    for i in range(4):
        j = (i + 1) % 4
        L = (e[j] - e[i]).length
        fila(corona if corona is not None and i in (0, 3) else m, e[i], (e[j] - e[i]) / L, L, (nx, ny)[i % 2], z, rotas={q: f for (l, q), f in rotas.items() if l == i}, **k)


def faja(m, cx, cy, w, d, z0, z1, abre=.0, reg="manto", tono=1.06, sale=.028):
    """La faja pintada del color del reino, la misma de las torres de la sede. w y d = lo que mide el muro en z0; abre = cuánto más angosto es en z1."""
    ab, ar = esquinas(cx, cy, w + 2 * sale, d + 2 * sale, z0), esquinas(cx, cy, w - 2 * abre + 2 * sale, d - 2 * abre + 2 * sale, z1)
    for k in range(4):
        j = (k + 1) % 4
        L, n, u = (ab[j] - ab[k]).length, (ab[j] - ab[k]).normalized().cross(ARRIBA), m.r.uniform(.05, 1.6)
        m.cara([ab[k], ab[j], ar[j], ar[k]], [uvr(reg, u + a, .1 + b) for a, b in ((0, z1 - z0), (L, z1 - z0), (L, 0), (0, 0))], n, [por(terna(tono), q) for q in (.90, .94, 1.06, 1.04)])
        if not malla.BAJO:
            for z, q in ((z0, ab), (z1, ar)):
                m.viga(q[k], q[j], .020, .016, arriba=n, reg="yeso", tono=por(CAL, 1.04), bisel=.2, caps=False, oculta=-n)


# ---------- la muralla ----------
@pieza
def lienzo(m, o, d, L, na, alto=None, rotas=(), contrafuertes=(), adentro=True):
    """Un paño de muralla: el talud de adobe, el parapeto encalado con sus almenas, el adarve y la cara del patio."""
    o, d = V(o), V(d)
    n = d.cross(ARRIBA)
    P = lambda a, z, c=0.0: o + d * a + ARRIBA * z + n * c
    paramento(m, P(0, -.03, TALUD), P(L, -.03, TALUD), P(L, CRESTA), P(0, CRESTA), z_cal=CRESTA - .115)
    g, u = .072, m.r.uniform(0, 4)
    m.cara([P(0, CRESTA), P(L, CRESTA), P(L, CRESTA, -g), P(0, CRESTA, -g)], [uvr("yeso", u + a, b) for a, b in ((0, .2), (L, .2), (L, .2 - g), (0, .2 - g))], ARRIBA, CAL)
    m.cara([P(0, CRESTA, -g), P(L, CRESTA, -g), P(L, ADARVE, -g), P(0, ADARVE, -g)], [uvr("yeso", u + a, b) for a, b in ((0, .3), (L, .3), (L, .4), (0, .4))], -n, por(CAL, .74))
    m.cara([P(0, ADARVE, -g), P(L, ADARVE, -g), P(L, ADARVE, -GR), P(0, ADARVE, -GR)], [uvr("azotea", u + a, b) for a, b in ((0, .3), (L, .3), (L, .3 - GR + g), (0, .3 - GR + g))], ARRIBA, por(PISO, m.r.uniform(.95, 1.06)))
    if adentro:
        m.cara([P(0, PATIO, -GR), P(L, PATIO, -GR), P(L, ADARVE, -GR), P(0, ADARVE, -GR)], [uvr("adobe", u + a, b) for a, b in ((0, .41), (L, .41), (L, .02), (0, .02))], -n, por(CRUDO, .88))
    fila(alto or m, P(0, 0), d, L, na, CRESTA, rotas=rotas)
    for x in contrafuertes:                       # macizos, para que el muro aguante el ariete
        w, s = .20, .055
        q = [P(x - w / 2 - .02, -.03, TALUD + s), P(x + w / 2 + .02, -.03, TALUD + s), P(x + w / 2, CRESTA - .13, s + .010), P(x - w / 2, CRESTA - .13, s + .010)]
        paramento(m, *q, estera=False, tono=por(CRUDO, 1.06))
        r = [P(x - w / 2 - .02, -.03, 0), P(x + w / 2 + .02, -.03, 0), P(x + w / 2, CRESTA - .13, -.01), P(x - w / 2, CRESTA - .13, -.01)]
        for i, j, sg in ((0, 3, -1), (1, 2, 1)):
            m.cara([q[i], r[i], r[j], q[j]], [uvr("adobe", u + a, b) for a, b in ((0, .42), (.12, .42), (.07, .02), (0, .02))], d * sg, por(CRUDO, .94))
        m.cara([q[3], q[2], r[2], r[3]], [uvr("yeso", u + a, b) for a, b in ((0, .1), (w, .1), (w, .03), (0, .03))], ARRIBA, por(CAL, .98))
    for _ in range(int(L / .35)):
        m.mancha(P(m.r.uniform(.05, L - .05), CRESTA - .10, .02), "chorro", m.r.uniform(.04, .08), m.r.uniform(.2, .4), .5)


ALTO_T = {(-1, -1): .86, (1, -1): .82, (1, 1): .92, (-1, 1): .92}
LT = .42                                      # el lado de arriba de las torres de esquina


@pieza
def torreon(m, sx, sy, corona=None):
    """Una torre de esquina: cuadrada, en talud, con la faja encalada y sus almenas."""
    H, cx, cy = ALTO_T[sx, sy], sx * E, sy * E
    macizo(m, cx, cy, LT, LT, -.03, H, .105, z_cal=H - .115)
    tapa(m, cx, cy, LT, LT, H)
    ronda(m, cx, cy, LT, LT, H, 3, 3, {(1, 1): {(1, 0): .5}, (-1, 1): {(0, 2): .6}}.get((sx, sy), {}), corona, w=.118, h=.145)
    if sy < 0:                                    # troneras
        for q in (-.09, .09):
            for o, d in (((cx + q, cy - LT / 2 - .040, 0), (1, 0, 0)), ((cx + sx * (LT / 2 + .040), cy + q, 0), (0, sx, 0))):
                d = V(d)
                n = d.cross(ARRIBA)
                m.cara([V(o) + d * a + ARRIBA * (H * .62 + b) + n * (.012 - b * .11) for a, b in ((-.013, -.07), (.013, -.07), (.013, .06), (-.013, .06))], [uvr("hueco", .1, .05)] * 4, n, (.7, .65, .6))


def muralla(m, alto):
    """alto = la malla de lo que se cae: las almenas de la torre del sudoeste y las del lienzo de la izquierda."""
    a = E - LT / 2 + .02
    x0, x1 = GX - TX - TW / 2 + .02, GX + TX + TW / 2 - .02
    lienzo(m, (-a, -A, 0), (1, 0, 0), x0 + a, 2, alto, adentro=False)
    if a - x1 > .03:
        lienzo(m, (x1, -A, 0), (1, 0, 0), a - x1, 1, adentro=False)
    lienzo(m, (A, -a, 0), (0, 1, 0), 2 * a, 8, rotas={5: .5}, contrafuertes=(.24, .66, 1.08))
    lienzo(m, (a, A, 0), (-1, 0, 0), 2 * a, 8, rotas={2: .6}, contrafuertes=(.35, .97), adentro=False)
    lienzo(m, (-A, a, 0), (0, -1, 0), 2 * a, 8, rotas={6: .4})
    for sx, sy in ALTO_T:
        torreon(m, sx, sy, alto if (sx, sy) == (-1, -1) else None)


@pieza
def patio(m):
    a, k = A - GR + .02, 3
    for i in range(k):
        for j in range(k):
            q = [(-a + 2 * a * (i + e) / k, -a + 2 * a * (j + f) / k) for e, f in ((0, 0), (1, 0), (1, 1), (0, 1))]
            m.cara([V((x, y, PATIO)) for x, y in q], [uvr("azotea", 2 + x * .8, .31 + y * .36) for x, y in q], ARRIBA, (.62, .53, .42))


@pieza
def foso(m):
    """El foso seco: el fondo de tierra removida, y el borde de piedras. Se corta delante del portón."""
    r0 = A + .02
    for k in range(4):
        with puesto(m, giro=90 * k):
            m.grilla(lambda i, j: (V(((r0 + (F0 - r0) * j) * (i / 2 - 1), -(r0 + (F0 - r0) * j), .010)), uvr("azotea", .7 * i, .1 + .26 * j), por((.42, .33, .24), 1 + .12 * ruido((i, j, k), 1.3))), 4, 1, hacia=ARRIBA)
            for a, b in ((-F1, GX - .25), (GX + .25, F1)) if k == 0 else ((-F1, F1),):
                x = a
                while x < b - .05:
                    w = min(m.r.uniform(.12, .24) * cerca(1, 1.9), b - x)
                    h = .095 + m.r.uniform(-.014, .020)
                    m.bloque((x + w / 2, -(F0 + .042 + m.r.uniform(-.008, .008)), h / 2 - .012), (w - .006, .105 + m.r.uniform(-.018, .020), h + .024), "yeso", .012, m.r.uniform(-.05, .05), (m.r.uniform(-.06, .06), m.r.uniform(-.03, .03)),
                             tono=por((.80, .62, .43), m.r.uniform(.74, 1.12)), sin=("z-",), jit=cerca(.008, 0))
                    x += w


# ---------- el portón ----------
PW, PH, PY = .35, .64, GY - .165               # la puerta: ancho y alto; y su plano


@pieza
def torre_porton(m, x):
    """Una de las dos torres del portón: adobe en talud, la faja del reino, la gola pintada y sus almenas."""
    m.sembrar(f"porton{x:.2f}")
    abre = .095
    macizo(m, x, GY, TW, TF, -.03, TH, abre, z_cal=TH - .30)
    k = abre / (TH + .03)
    faja(m, x, GY, TW + 2 * k * .165, TF + 2 * k * .165, TH - .165, TH - .015, k * .15)
    K.gola(m, TW, TF, TH - .012, x, GY, CAL, PISO)
    ronda(m, x, GY, TW + .02, TF + .02, TH + .124, 2, 3, w=.112, h=.130, g=.056, adentro=.034)
    n, y = V((0, -1, 0)), GY - TF / 2             # una tronera alta, y el chorro
    for z in (.62,):
        m.cara([(x + a, y - .012 - k * (TH - z - b), z + b) for a, b in ((-.016, -.08), (.016, -.08), (.016, .07), (-.016, .07))], [uvr("hueco", .1, .05)] * 4, n, (.7, .65, .6))


@pieza
def puerta(m):
    """El paso, entre las dos torres: jambas y dintel de piedra con el disco con alas, las hojas de acacia con sus flejes de bronce, y arriba la pasarela."""
    x0, x1, zt = GX - TX + TW / 2 - .02, GX + TX - TW / 2 + .02, .94
    P = lambda a, b, c=0.0: V((GX + a, PY - c, b))
    n = V((0, -1, 0))
    paramento(m, (x0, PY, PH + .10), (x1, PY, PH + .10), (x1, PY, zt), (x0, PY, zt), z_cal=PH + .11, estera=False)
    K.piso_de(m, x1 - x0, .30, zt - .08, GX, PY + .19, PISO)
    m.cara([(x0, PY, zt), (x1, PY, zt), (x1, PY + .07, zt), (x0, PY + .07, zt)], [uvr("yeso", .5 + a, b) for a, b in ((0, .2), (.4, .2), (.4, .13), (0, .13))], ARRIBA, CAL)
    m.cara([(x0, PY + .07, zt), (x1, PY + .07, zt), (x1, PY + .07, zt - .08), (x0, PY + .07, zt - .08)], [uvr("yeso", .5 + a, b) for a, b in ((0, .2), (.4, .2), (.4, .28), (0, .28))], -n, por(CAL, .7))
    m.cara([(x0, PY + .40, PATIO), (x1, PY + .40, PATIO), (x1, PY + .40, zt - .08), (x0, PY + .40, zt - .08)], [uvr("adobe", .5 + a, b) for a, b in ((0, .4), (.4, .4), (.4, .02), (0, .02))], -n, por(CRUDO, .85))
    fila(m, (x0, PY, 0), (1, 0, 0), x1 - x0, 3, zt, w=.112, h=.140)
    for s in (-1, 1):                              # jambas, en tres piedras
        zs = (0, .21, .40, PH)
        for z0, z1 in zip(zs, zs[1:]):
            m.bloque((GX + s * (PW / 2 + .028), PY - .010, (z0 + z1) / 2), (.074 + m.r.uniform(-.004, .006), .11, z1 - z0 - .004), "roca", .010, 0, tono=por(ARENA, m.r.uniform(.9, 1.08)), sin=("z-",))
    m.bloque((GX, PY - .022, PH + .055), (PW + .17, .13, .112), "yeso", .012, 0, tono=(1.02, .76, .47))
    ala(m, lambda a, b, c=0.0: P(a, PH + .055 + b, .089 + c), .205, .038)
    m.cara([P(a, b, -.09) for a, b in ((-PW / 2, 0), (PW / 2, 0), (PW / 2, PH), (-PW / 2, PH))], [uvr("hueco", .1 + a, .05) for a in (0, .2, .2, 0)], n, (.6, .55, .5))
    for s, ab in ((-1, .10), (1, .42)):            # las hojas: una entornada
        o = P(s * PW / 2, .012, -.010)
        d = V((-s * math.cos(ab), math.sin(ab), 0))
        w, h = PW / 2 - .004, PH - .022
        nn = d.cross(ARRIBA) * (1 if s < 0 else -1)
        for i in range(cerca(4, 2)):
            k = cerca(4, 2)
            b = o + d * (w * (i + .5) / k)
            m.viga(b, b + ARRIBA * h, w / k - .003, .024, arriba=nn, bisel=.12, reg="tabla", tono=por(ACACIA, m.r.uniform(1.25, 1.6)), caps=False)
        for z, al, t in ((.09, .034, None), (.31, .100, "reino"), (.52, .034, None)):
            if t:
                m.cara([o + d * a + nn * .020 + ARRIBA * (z + b) for a, b in ((.004, -al / 2), (w - .004, -al / 2), (w - .004, al / 2), (.004, al / 2))], [uvr("manto", .3 + a, .1 + b) for a, b in ((0, al), (w, al), (w, 0), (0, 0))], nn, terna(1.05))
            else:
                m.cara([o + d * a + nn * .020 + ARRIBA * (z + b) for a, b in ((.004, -al / 2), (w - .004, -al / 2), (w - .004, al / 2), (.004, al / 2))], [met(.3 + a, .05 + b) for a, b in ((0, al), (w, al), (w, 0), (0, 0))], nn, por(BRONCE, .72))


@pieza
def ala(m, P, W, h):
    """El disco con alas, que cuida las puertas: dos filas de plumas de cada lado."""
    n = P(0, 0, 1) - P(0, 0, 0)
    AZUL, ROJO, ORO = (.22, .44, .66), (.86, .33, .20), (1.10, .80, .34)
    f = lambda q, t, c: m.cara([P(*e, c) for e in q], [uvr("lona", .7 + e[0], .3 + e[1]) for e in q], n, t)
    for s in (-1, 1):
        for a, b, t, y0, y1, c in ((.10, .55, ROJO, -.2, 1.0, .006), (.2, 1.0, AZUL, -.9, .9, .003)) if not malla.BAJO else ((.1, 1.0, AZUL, -.6, .9, .003),):
            k = cerca(5, 1)
            for i in range(k):
                xa, xb = W * (a + (b - a) * i / k), W * (a + (b - a) * (i + .86) / k)
                f([(s * xa, h * y0 * (1 - .4 * i / k)), (s * xb, h * y0 * (1 - .5 * i / k)), (s * xb, h * y1), (s * xa, h * y1)], por(t, .85 + .3 * (i % 2)), c)
    m.torno(P(0, 0, .002), [(h * 1.05, 0), (h * .95, .012), (h * .5, .020), (.001, .022)], 14, "yeso", ORO, giro=eje_(n))


@pieza
def puente(m):
    """Tablas sobre dos vigas, para cruzar el foso: se sacaban si venía el enemigo."""
    y0, y1 = -F1 - .075, PY - .06
    for s in (-1, 1):
        m.viga((GX + s * .16, y0 + .03, .040), (GX + s * .16, y1, .040), .040, .040, tono=por(ACACIA, .7), bisel=.1)
    k = cerca(8, 6)
    for i in range(k):
        y = y0 + (y1 - y0) * (i + .5) / k
        g = m.r.uniform(-.035, .035)
        m.tabla((GX - .225 + m.r.uniform(-.02, .02), y - g * .2, .070), (GX + .225 + m.r.uniform(-.02, .02), y + g * .2, .070), (y1 - y0) / k * .92, .020, ARRIBA, (1.02, .84, .64), rota=.02)


# ---------- la torre ----------
@pieza
def cuerpo_torre(m):
    """El migdol: un prisma de adobe en talud con tres capas de estera, la faja del reino y las almenas; troneras y ventanas de reja."""
    abre = .12
    macizo(m, 0, 0, TA, TB, PATIO, HT, abre, z_cal=HT - .30, capa=.22)
    k = abre / (HT - PATIO)
    faja(m, 0, 0, TA + 2 * k * .27, TB + 2 * k * .27, HT - .27, HT - .13, k * .14)
    tapa(m, 0, 0, TA, TB, HT)
    ronda(m, 0, 0, TA, TB, HT, 4, 4, {(1, 2): .5, (2, 1): .6}, w=.128, h=.155)
    en = lambda z: TB / 2 + k * (HT - z)
    n = V((0, -1, 0))
    for x, z, w, h in ((-.20, .66, .10, .14), (.17, .98, .11, .15), (-.24, 1.02, .040, .13)):       # al frente
        y = -en(z)
        m.cara([(x + a, y - .016 + b * k, z + b) for a, b in ((0, 0), (w, 0), (w, h), (0, h))], [uvr("hueco", .1 + a, .05) for a in (0, .1, .1, 0)], n, (.6, .55, .5))
        if w > .08:
            for i in range(cerca(3, 2)):
                q = x + w * (i + 1) / cerca(4, 3)
                m.viga((q, y - .018, z), (q, y - .018 + h * k, z + h), .018, .014, arriba=n, reg="yeso", tono=por(CAL, 1.06), bisel=0, caps=False, oculta=-n)
        m.bloque((x + w / 2, y - .020 + h * k, z + h + .018), (w + .06, .036, .036), "roca", .006, 0, tono=CLARA, sin=("y+",))
        m.mancha((x + w / 2, y - .01, z), "chorro", w * .5, .2, .5)
    for y, z in ((-.14, .80), (.12, 1.05)):       # al este y al oeste, troneras
        for s in (-1, 1):
            x = s * (TA / 2 + k * (HT - z) + .016)
            m.cara([(x, y + a, z + b) for a, b in ((-.018, -.07), (.018, -.07), (.018, .07), (-.018, .07))], [uvr("hueco", .1, .05)] * 4, (s, 0, 0), (.7, .65, .6))
    return k


@pieza
def balcon(m, o, d, w, h=.20, sale=.17, tela=True):
    """El balcón de tablas de donde se tira para abajo: ménsulas, piso, baranda forrada de tablas y un cuero del reino. o = el medio, contra el muro."""
    o, d = V(o), V(d)
    n = d.cross(ARRIBA)
    P = lambda a, z, c=0.0: o + d * a + ARRIBA * z + n * c
    for a in (-w / 2 + .04, w / 2 - .04):
        m.viga(P(a, -.15, -.02), P(a, -.012, sale - .02), .034, .034, tono=por(CEDRO, .9), bisel=.1)
        m.viga(P(a, -.012, -.04), P(a, -.012, sale + .03), .036, .036, tono=por(CEDRO, 1.05), bisel=.1)
    m.cara([P(-w / 2, .010, -.03), P(w / 2, .010, -.03), P(w / 2, .010, sale), P(-w / 2, .010, sale)], [uvr("tabla", .2 + a, .1 + b) for a, b in ((0, 0), (w, 0), (w, .2), (0, .2))], ARRIBA, por(ACACIA, .8))
    k = cerca(6, 3)
    for i in range(k):
        a = -w / 2 + w * (i + .5) / k
        m.viga(P(a, -.03, sale), P(a, h + m.r.uniform(-.012, .015), sale), w / k - .003, .020, arriba=n, reg="tabla", tono=por(ACACIA, m.r.uniform(.8, 1.15)), bisel=.1, caps=False)
    for s in (-1, 1):
        for i in range(2 if not malla.BAJO else 1):
            q = cerca(2, 1)
            c = sale * (i + .5) / q
            m.viga(P(s * w / 2, -.03, c), P(s * w / 2, h * .97, c), sale / q - .002, .020, arriba=d * s, reg="tabla", tono=por(ACACIA, m.r.uniform(.8, 1.1)), bisel=.1, caps=False)
    if tela:
        escudo_chico(m, P(0, h * .44, sale + .020), n, .27, .175)


@pieza
def anexo(m):
    """El cuerpo bajo, pegado al este: las armerías. Con su escalera a la torre."""
    x, y, w, d, h = .505, .02, .33, .50, .98
    macizo(m, x, y, w, d, PATIO, h, .07, z_cal=h - .10, lados="sen")
    tapa(m, x, y, w, d, h)
    ronda(m, x, y, w, d, h, 3, 4, {(3, i): 1 for i in range(4)}, w=.112, h=.140)
    O.escalera_mano(m, V((x - .02, y + .02, h - .08)), V((x - .135, y + .02, HT - .36)), .085, 6)
    K.vasija(m, (x + .06, y + .14, h - .09), .11, "yeso", K.TERRACOTA)
    n, k = V((0, -1, 0)), .07 / (h - PATIO)       # la puerta del patio
    m.cara([(x - .02 + a, y - d / 2 - .012 - k * (h - b), b) for a, b in ((-.06, PATIO), (.06, PATIO), (.06, .33), (-.06, .33))], [uvr("hueco", .1, .05)] * 4, n, (.6, .55, .5))
    m.bloque((x - .02, y - d / 2 - .012 - k * (h - .35), .350), (.19, .05, .045), "roca", .006, 0, tono=CLARA)


Z_PANO = 2.17


def pano(x, y):
    """Lo alto que está el toldo del vigía: atado en las cuatro puntas y hundido al medio, con la punta de atrás más alta."""
    a, b = x / (TA / 2 + .06), y / (TB / 2 + .06)
    return HT + .50 + .045 * b - .055 * (1 - a * a) * (1 - .3 * b * b) - .02 * (1 - b * b)


@pieza
def postes_toldo(m):
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (TA / 2 - .035), sy * (TB / 2 - .035)
            m.tubo((x, y, HT - .09), (x + sx * .020, y + sy * .02, pano(x, y) + .075), .019, .015, 8, reg="yeso", tono=por(CAL, 1.05), caps=(False, True))
            soga(m, (x + sx * .018, y + sy * .018, pano(x, y) - .012), .018)


@pieza
def toldo_vigia(m):
    """El toldo del vigía, del color del reino, con dos franjas de lino cosidas y el volado cortado en lengüetas."""
    ax, ay = TA / 2 + .055, TB / 2 + .055
    nu, nv, u = cerca(10, 6), cerca(8, 4), m.r.uniform(.1, 1.2)
    P = lambda s, t, e=0.0: V((ax * s, ay * t, pano(ax * s, ay * t) + e))
    for sg, e, q in ((1, .004, 1.10), (-1, -.004, .55)):
        m.grilla(lambda i, j: (P(2 * i / nu - 1, 2 * j / nv - 1, e), uvr("manto", u + ax * 2 * i / nu, .02 + .66 * j / nv), terna(q * (1 + .07 * math.sin(i * 2.3 + j)))), nu, nv, hacia=ARRIBA * sg)
    for c in (-.60, .60):                       # las franjas claras
        m.grilla(lambda i, j: (P(c + .085 * (2 * i - 1), 2 * j / nv - 1, .009), uvr("lona", u + .07 * i, .02 + .6 * j / nv), (1.02, .99, .92)), 1, nv, hacia=ARRIBA)
    for k, (o, d, L) in enumerate((((-1, -1), (1, 0), 2 * ax), ((1, -1), (0, 1), 2 * ay), ((1, 1), (-1, 0), 2 * ax), ((-1, 1), (0, -1), 2 * ay))):
        n = V((d[0], d[1], 0)).cross(ARRIBA)
        c = cerca(6, 3)
        for i in range(c):
            s0, s1 = 2 * i / c, 2 * (i + 1) / c
            a, b = P(o[0] + d[0] * s0, o[1] + d[1] * s0), P(o[0] + d[0] * s1, o[1] + d[1] * s1)
            cae, w = m.r.uniform(.065, .085), L / c
            q = [a, b, b - ARRIBA * cae * .55 + n * .010, (a + b) / 2 - ARRIBA * cae + n * .014, a - ARRIBA * cae * .55 + n * .010]
            for sg in (1, -1):
                m.cara([x + n * .002 * sg for x in q], [uvr("manto", .3 + e, .1 + f) for e, f in ((0, 0), (w, 0), (w, .04), (w / 2, .08), (0, .04))], n * sg, terna((1.0 if i % 2 else 1.16) * (1 if sg > 0 else .6)))


@pieza
def mastil(m):
    x, y = -TA / 2 + .03, TB / 2 + .035
    m.tubo((x, y, HT - .35), (x, y, 2.90), .021, .014, 8, reg="yeso", tono=por(CAL, 1.08), caps=(False, False))
    for z in (HT - .20, HT - .02):
        m.torno((x, y, z), [(.022, 0), (.034, .006), (.034, .030), (.022, .036)], 8, "plata", por(BRONCE, .7))
    m.torno((x, y, 2.895), [(.014, 0), (.030, .020), (.034, .045), (.020, .072), (.001, .085)], 10, "plata", por(BRONCE, .95))
    LUGARES["bandera"] = m.M @ V((x, y, 2.68))


def torre(m, alto):
    with puesto(m, *TC), puesto(alto, *TC):
        k = cuerpo_torre(m)
        z = 1.13
        balcon(m, (-.115, -(TB / 2 + k * (HT - z)) - .004, z), (1, 0, 0), .30)
        balcon(m, (-(TA / 2 + k * (HT - z)) - .004, .02, z), (0, -1, 0), .32)
        anexo(m)
        postes_toldo(m)
        toldo_vigia(alto)
        mastil(m)


# ---------- los escudos ----------
def contorno(k):
    """El escudo egipcio, de alto 1 y ancho 1: pie recto, algo más angosto abajo, y la punta redonda. Desde abajo a la izquierda, en contra del reloj."""
    q = [(-.43, 0), (.43, 0), (.485, .40)]
    q += [(.5 * math.cos(math.pi * i / k), .70 + .30 * math.sin(math.pi * i / k)) for i in range(k + 1)]
    return q + [(-.485, .40)]


@pieza
def escudo_chico(m, c, n, alto, ancho, reino=True):
    """El de un soldado: pintado del reino, con el borde de cuero claro y el tachón."""
    n = V(n).normalized()
    a = ARRIBA.cross(n).normalized()
    b = n.cross(a)
    c = V(c) - b * (alto / 2)
    f, u = contorno(cerca(6, 4)), m.r.uniform(.1, 1.5)
    borde = [c + a * (x * ancho) + b * (z * alto) for x, z in f]
    aden = [c + a * (x * ancho * .82) + b * ((.08 + z * .845) * alto) + n * .012 for x, z in f]
    m.cara(aden, [uvr("manto" if reino else "lona", u + x * ancho, .2 + z * alto) for x, z in f], n, terna(1.12) if reino else (1.0, .9, .76))
    for i in range(len(f)):
        j = (i + 1) % len(f)
        m.cara([borde[i], borde[j], aden[j], aden[i]], [uvr("lona", .3 + .05 * i, .2), uvr("lona", .35 + .05 * i, .2), uvr("lona", .35 + .05 * i, .22), uvr("lona", .3 + .05 * i, .22)], n + (borde[i] - c - b * alto * .5) * .5, (1.05, .90, .70))
    if not malla.BAJO:
        m.torno(c + b * alto * .62 + n * .010, [(ancho * .17, 0), (ancho * .13, .010), (.001, .018)], 8, "plata", por(BRONCE, .9), giro=eje_(n))


def escudos_del_muro(m):
    """Los de la guarnición, colgados afuera del parapeto: es la fila del reino que en el dibujo del mapa corre al pie de las armas."""
    m.sembrar("escudos")
    k = TALUD / (CRESTA + .03)
    pon = lambda o, d, z=.40, r=True: escudo_chico(m, V(o) + V(d).cross(ARRIBA) * (k * (CRESTA - z) + .022) + ARRIBA * z, V(d).cross(ARRIBA) + ARRIBA * k, .27, .175, r)
    for y in (.52, .28, .04, -.20, -.44):
        pon((-A, y, 0), (0, -1, 0))
    pon((-.515, -A, 0), (1, 0, 0))
    for y in (-.21, .21):
        pon((A, y, 0), (0, 1, 0))


@pieza
def escudo_gigante(m):
    """El escudo del faraón, más alto que el muro: un cuero de vaca con su pelo, tenso sobre un marco, con el borde del reino, la franja del medio y el
    tachón de bronce. Se apoya en la torre del portón, al borde del foso."""
    W, H = .74, 1.22
    c, n = V((.96, -1.455, .02)), V((-.10, -.975, .17)).normalized()
    a = ARRIBA.cross(n).normalized()
    b = n.cross(a)
    P = lambda x, z, f=0.0: c + a * (W * x) + b * (H * z) + n * (.075 * (1 - 4 * x * x) + f)
    med = lambda z: .5 * (.86 + .11 * min(1, z / .4)) if z < .40 else .5 * (.97 + .03 * (z - .4) / .3) if z < .70 else .5 * math.sqrt(max(0, 1 - ((z - .70) / .30) ** 2))
    zs = cerca([0, .10, .22, .34, .46, .58, .70, .78, .85, .91, .955, .985, 1.0], [0, .2, .45, .70, .80, .89, .96, 1.0])
    nu = cerca(10, 6)
    bx, bz = .115, .070                        # lo que ocupa el borde
    dentro = lambda s, z: (s * max(0, med(z) - bx) , .0)
    esc = lambda z: bz + z * (1 - 2 * bz)
    pelo = lambda s, z, f=0.0: P(s * med(z) * (1 - 2 * bx), esc(z), f)
    u = .2
    m.grilla(lambda i, j: (pelo(2 * i / nu - 1, zs[j]), uvr("lona", u + W * i / nu, .05 + .60 * (1 - zs[j])), por((1.10, 1.03, .92), .92 + .10 * zs[j])), nu, len(zs) - 1, hacia=n)
    # las manchas del pelo, de bordes sueltos
    TINTAS = ((.34, .165, .085), (.145, .095, .075))
    limite = lambda z: med(z) * (1 - 2 * bx) * .995
    for x, z, rx, rz, t in ((-.36, .84, .27, .17, 0), (.34, .60, .22, .21, 0), (-.40, .43, .22, .16, 0), (.10, .20, .27, .12, 0), (-.30, .06, .20, .07, 0), (.22, .955, .16, .06, 0), (-.05, .46, .05, .035, 0), (.05, .365, .035, .025, 0), (-.12, .30, .04, .03, 0),
                            (.02, .84, .035, .03, 0)):
        k, f0, sem = cerca(22 if rx > .1 else 8, 11 if rx > .1 else 5), m.r.uniform(0, 6), m.r.uniform(0, 50)
        q = []
        for i in range(k):
            t_ = 2 * math.pi * i / k
            r = 1 + .34 * ruido((math.cos(t_) * 1.3, math.sin(t_) * 1.3, sem), 1, 1) + cerca(.13, .05) * math.sin(5 * t_ + f0) * math.sin(3 * t_)
            zz = max(.0, min(.997, z + math.sin(t_) * rz * r))
            lim = limite(zz)
            q.append((max(-lim, min(lim, x + math.cos(t_) * rx * r)), zz))
        cx_, cz_ = sum(e[0] for e in q) / k, sum(e[1] for e in q) / k
        for i in range(k):                       # el medio oscuro y el borde más claro, como el pelo que se mezcla
            p = [(cx_, cz_), q[i], q[(i + 1) % k]]
            m.cara([P(e, esc(f), .006) for e, f in p], [uvr("lona", .5 + e * W, .1 + .5 * f) for e, f in p], n, [por(TINTAS[t], e) for e in (.72, 1.12, 1.12)])
    # el borde del reino, acolchado, y su ribete claro
    nb = len(zs) - 1
    fuera = [(-med(z), z) for z in reversed(zs)] + [(s * med(0), 0) for s in (-.33, .33)] + [(med(z), z) for z in zs]
    aden = [(-med(z) * (1 - 2 * bx), esc(z)) for z in reversed(zs)] + [(s * med(0) * (1 - 2 * bx), bz) for s in (-.33, .33)] + [(med(z) * (1 - 2 * bx), esc(z)) for z in zs]
    k = len(fuera) - 1
    lon = [0]
    for p, q in zip(fuera, fuera[1:]):
        lon.append(lon[-1] + math.hypot((q[0] - p[0]) * W, (q[1] - p[1]) * H))
    perf = cerca(((0, -.020), (0, .012), (.30, .030), (.72, .028), (1, .004)), ((0, -.020), (.12, .026), (1, .010)))

    def f_borde(i, j):
        t, e = perf[j]
        (x0, z0), (x1, z1) = fuera[i], aden[i]
        return P(x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, e), uvr("manto", .1 + lon[i] % 2.6, .1 + .10 * t), terna(1.14 * (.86 if j in (0, len(perf) - 1) else 1.0))
    m.grilla(f_borde, k, len(perf) - 1, hacia=n)
    m.grilla(lambda i, j: (P(*[aden[i][q] + (fuera[i][q] - aden[i][q]) * (.10 - .24 * j) for q in (0, 1)], (.022, .009)[j]), uvr("lona", .1 + lon[i] % 1.5, .1 + .03 * j), (.92, .74, .50)), k, 1, hacia=n)      # el ribete
    G = Matrix((a, b, n)).transposed()          # el tachón
    m.torno(P(0, .665, .002), [(.128, 0), (.122, .018), (.096, .012), (.064, .018), (.048, .046), (.001, .062)] if not malla.BAJO else [(.128, 0), (.120, .020), (.060, .018), (.044, .048), (.001, .062)], cerca(14, 12), "plata", por(BRONCE, .95), giro=G)
    # de atrás: el cuero sin pelo, el marco y el puntal
    m.grilla(lambda i, j: (P((2 * i / 4 - 1) * med(zs[j]), zs[j], -.020), uvr("lona", .1 + W * i / 4, .05 + .6 * zs[j]), (.62, .44, .30)), 4, len(zs) - 1, hacia=-n)
    for z in (.26, .66):
        m.viga(P(-.44, z, -.075), P(.44, z, -.075), .040, .034, arriba=n, tono=por(CEDRO, .9))
    top = P(0, .70, -.09)
    m.viga(top, V((top.x + .02, -A - .06, .02)), .042, .042, tono=por(CEDRO, 1.0))


# ---------- las armas ----------
AFUERA = A + TALUD + .055                     # a cuánto del medio va el pie de las armas


def _marco_de(eje, ancha):
    """Para dónde es ancha y para dónde mira algo chato que va sobre un palo."""
    eje = V(eje).normalized()
    a = V(ancha) - eje * eje.dot(V(ancha))
    a.normalize()
    return eje, a, eje.cross(a)


@pieza
def asta(m, p, alto, r, inclina, vendas=(), tono=None):
    """El palo de un arma gigante, con vueltas de tela del reino."""
    p = V(p)
    top = p + V((*inclina, 1)) * alto
    m.tubo(p - V((*inclina, 1)) * .03, top, r * 1.12, r * .90, 8, segs=3, combado=.010, tono=tono or por(ACACIA, m.r.uniform(.8, .95)), caps=(False, False))
    O.vendas(m, p, top, r, vendas)
    return top, (top - p).normalized()


def _cinta(m, c, eje, a, n, dentro, fuera, esp, k, u=.1):
    """Una hoja entre dos curvas: dentro(s) y fuera(s) dan (a lo ancho, a lo largo). Lomo grueso y oscuro del lado de adentro, filo claro del otro."""
    lh = REG["plata"][3] / PX

    def f(i, t, e, tono, sn):
        (x0, y0), (x1, y1) = dentro(i / k), fuera(i / k)
        return c + a * (x0 + (x1 - x0) * t) + eje * (y0 + (y1 - y0) * t) + n * (sn * esp * e), met(u + .74 * i / k, lh * (.5 + .46 * t)), tono
    # tres caras de cada lado, sin mezclar los tonos: el lomo, el cuerpo y el bisel del filo. Con un degradado parecía un colmillo
    for (t0, e0, q0), (t1, e1, q1) in (((0, .75, LOMO), (.12, 1.0, LOMO)), ((.12, 1.0, por(HOJA, .85)), (.74, .85, por(HOJA, 1.25))), ((.74, .85, FILO), (1, .06, por(FILO, 1.25)))):
        for sn in (-1, 1):
            m.grilla(lambda i, j: f(i, (t0, t1)[j], (e0, e1)[j], (q0, q1)[j], sn), k, 1, hacia=n * sn)
    m.grilla(lambda i, j: f(i, 0, .75, LOMO, 1 - 2 * j), k, 1, hacia=a * -1)
    for i in (0, k):
        r = [f(i, q, e, HOJA, sn) for q, e, sn in ((0, .75, 1), (.74, .85, 1), (1, .06, 1), (.74, .85, -1), (0, .75, -1))]
        m.cara([e[0] for e in r], [e[1] for e in r], f(i, .5, 0, HOJA, 1)[0] - f(1 if i == 0 else k - 1, .5, 0, HOJA, 1)[0], HOJA)


@pieza
def khopesh(m, p, alto, inclina, ancha):
    """La espada egipcia: puño largo, un tramo derecho y la hoja en forma de hoz, con el filo por la panza."""
    p = V(p)
    eje, a, n = _marco_de(V((*inclina, 1)), ancha)
    G, L = eje_(eje), alto
    r = .042
    m.torno(p, [(.030, .0), (.075, .015), (.070, .045), (.040, .080), (r, .13), (r * 1.15, L * .20), (r, L * .30), (r * 1.5, L * .305), (r * 1.5, L * .325), (r * .9, L * .33)], 10, "viga", por(CEDRO, .55), giro=G)
    for z0, z1 in ((.17, .30), (.44, .56)):
        O.vendas(m, p, p + eje * L, r * 1.10, ((z0, z1),))
    z0, z1 = L * .30, L * .50                      # la espiga y el tramo derecho, con su nervio
    m.viga(p + eje * z0, p + eje * (z1 + .03), .078, .046, arriba=n, reg="plata", tono=por(BRONCE, .82), bisel=.3, caps=False)
    m.torno(p + eje * (z1 - .02), [(.050, 0), (.062, .008), (.062, .036), (.050, .044)], 8, "plata", por(BRONCE, .7), giro=G)
    B, h = .30, L - z1
    # el eje de la hoz: sale para el lado del filo, hace panza y vuelve, con la punta apenas hacia atrás
    xe = lambda s: B * math.sin(math.pi * s ** .72) - .02 * s ** 3 + .30 * max(0, s - .86)
    ancho = lambda s: .088 + .150 * math.sin(math.pi * min(1, s * .80 + .02)) ** 1.1 - .045 * s ** 8
    def curva(s, k):
        e = .004
        dx, dy = xe(min(1, s + e)) - xe(max(0, s - e)), h * (min(1, s + e) - max(0, s - e))
        l = math.hypot(dx, dy)
        w = ancho(s) * k
        return xe(s) + dy / l * w, z1 + h * s - dx / l * w
    _cinta(m, p, eje, a, n, lambda s: curva(s, -.45), lambda s: curva(s, .55), .024, cerca(20, 12))


@pieza
def hacha(m, p, alto, r, inclina, ancha, vendas):
    """El hacha de tres espigas: una hoja en media luna, agarrada al palo por tres lengüetas atadas, con dos ojos entre ellas."""
    top, eje = asta(m, p, alto, r, inclina, vendas)
    eje, a, n = _marco_de(eje, ancha)
    c = top - eje * .47
    R = .47
    ang = lambda s: math.radians(-86 + 172 * s)
    fuera = lambda s: (.080 + .38 * math.cos(ang(s)) ** .8 if abs(math.cos(ang(s))) > 1e-6 else .075, R * math.sin(ang(s)))
    dentro = lambda s: (.055 + .150 * max(0, math.cos(ang(s))) ** .7, R * .90 * math.sin(ang(s)))
    _cinta(m, c, eje, a, n, dentro, fuera, .024, cerca(16, 10))
    for z, l in ((-R * .84, .10), (0, .24), (R * .84, .12)):
        m.viga(c + eje * z - a * r * .8, c + eje * z + a * l, .060, .042, arriba=n, reg="plata", tono=por(BRONCE, .78), bisel=.25, caps=False)
        soga(m, c + eje * (z - .035), r * 1.02, eje, 4)
    m.torno(top - eje * .01, [(r * .9, 0), (r * 1.3, .012), (r * 1.2, .040), (r * .5, .06), (.001, .065)], 9, "plata", por(BRONCE, .7), giro=eje_(eje))


@pieza
def lanza(m, p, alto, largo, ancho, r, inclina, frente, vendas):
    top, eje = asta(m, p, alto, r, inclina, vendas)
    G = eje_(eje)
    m.torno(top - eje * .12, [(r * .95, 0), (r * 1.35, .012), (r * 1.15, .030), (r * 1.10, .11), (r * .70, .23)], 9, "plata", por(BRONCE, .70), giro=G)
    eje, a, n = _marco_de(eje, frente)
    b = top + eje * .04
    f, w = (0, .10, .26, .48, .74, 1.0), (.22, .72, 1.0, .82, .46, 0)
    if malla.BAJO:
        f, w = (0, .24, .62, 1.0), (.25, 1.0, .64, 0)
    vm = REG["plata"][3] / PX / 2
    for i in range(len(f) - 1):                   # la hoja, de sauce, con su nervio y el filo aparte
        e = [ancho * .16 * (1 - q ** 5) for q in (f[i], f[i + 1])]
        P = lambda k, s, sa, sn: b + eje * largo * f[i + k] + a * (sa * w[i + k] * ancho / 2 * s) + n * (sn * e[k] * (1 - .85 * s))
        U = lambda k, s, sa: met(.05 + largo * f[i + k], vm + sa * vm * .95 * w[i + k] * s)
        for sa in (-1, 1):
            for sn in (-1, 1):
                for s0, s1, tono in ((0, .70, por(HOJA, .85 if sa * sn > 0 else 1.35)), (.70, 1, FILO)):
                    q = [(0, s0), (0, s1), (1, s1), (1, s0)]
                    m.cara([P(k, s, sa, sn) for k, s in q], [U(k, s, sa) for k, s in q], n * sn + a * sa * .5, tono)


@pieza
def maza(m, p, alto, r, inclina, vendas):
    """La maza de cabeza de pera, de piedra blanca: con ella pega el faraón en todos los relieves."""
    top, eje = asta(m, p, alto, r, inclina, vendas, por(CEDRO, .75))
    G = eje_(eje)
    m.torno(top - eje * .20, [(r, 0), (.080, .020), (.128, .085), (.150, .165), (.138, .245), (.095, .305), (.045, .325)] if not malla.BAJO else [(r, 0), (.115, .050), (.150, .165), (.105, .295), (.040, .325)], 16, "yeso", por(CAL, 1.10), giro=G)
    m.torno(top + eje * .115, [(r * .9, 0), (r * 1.1, .02), (r * .8, .045), (.001, .05)], 8, "plata", por(BRONCE, .7), giro=G)
    soga(m, top - eje * .245, r, eje, 3)


def armas(m):
    """El manojo del oeste, más alto que la torre, atado a dos varas que agarran unas vigas del muro."""
    m.sembrar("armas")
    ancha = lambda g=0: V((math.cos(math.radians(-GIRO + g)), math.sin(math.radians(-GIRO + g)), 0))       # lo chato, de cara a la cámara
    pies = []

    def pie(y, ix, iy, sale=0.0):
        q = V((-AFUERA - sale, y, 0))
        pies.append((q, V((ix, iy, 1))))
        return q
    lanza(m, pie(.74, .035, .02), 2.10, .84, .300, .046, (.035, .02), ancha(-6), ((1.36, 1.52), (1.84, 1.96)))
    hacha(m, pie(.44, .110, .0), 2.26, .050, (.110, .0), ancha(-4), ((1.05, 1.20), (1.36, 1.50)))
    khopesh(m, pie(.10, -.060, .01), 2.72, (-.060, .01), -ancha(4))
    lanza(m, pie(-.18, .060, -.01), 1.06, .62, .235, .040, (.060, -.01), ancha(6), ((.84, .96),))
    maza(m, pie(-.46, -.050, -.02), 1.12, .038, (-.050, -.02), ((.70, .82),))
    for z in (.50, .98):
        q = [p + d * z + V((.050, 0, 0)) for p, d in pies]
        q = q if z < .9 else q[:-1]
        for u, v in zip(q, q[1:]):
            s = (v - u) * .09
            m.tubo(u - s, v + s, .022, .020, 6, tono=por(ACACIA, m.r.uniform(.6, .8)), caps=(False, False))
        for i, (p, d) in enumerate(pies[:len(q)]):
            soga(m, p + d * (z - .025), .046, d, 3)
    for y in (.62, .10, -.36):
        m.viga((-A + .02, y, .505), (-AFUERA - .02, y - .01, .50), .046, .046, tono=por(ACACIA, .7))
    for p, d in pies:
        O.piedras_al_pie(m, [p + V((-.05, .03, 0)), p + V((.02, -.06, 0))], m.r, (.024, .044))


# ---------- lo que se usa ----------
@pieza
def pertrechos(m):
    """En el patio, un toldo de esteras con las vasijas de la ración; en el adarve y las torres, lo del que hace guardia."""
    K.sombra(m, -.66, -.40, -.40, .10, PATIO, .44)
    K.vasija(m, (-.55, -.58, PATIO), .13)
    K.vasija(m, (-.42, -.62, PATIO), .11, "yeso", K.TERRACOTA)
    K.canasto(m, (.42, -.60, PATIO), .06)
    z = ALTO_T[-1, -1] - .09
    K.tapete(m, -E + .02, -E + .02, z, .20, .15, .3)
    K.vasija(m, (-E - .07, -E + .08, z), .085, "yeso", K.TERRACOTA)
    O.piedras_al_pie(m, [V((E - .06, -E + .05, z - .03)), V((E + .02, -E + .08, z - .03)), V((E - .01, -E - .02, z - .03))], m.r, (.024, .038))
    K.escalera(m, .46, -.70, -.32, ADARVE, .15, cerca(7, 4), CRUDO, PATIO)


@pieza
def brasero(m, p):
    p = V(p)
    m.torno(p, [(.040, 0), (.022, .020), (.018, .070), (.060, .105), (.068, .130), (.055, .128), (.001, .110)], 10, "plata", por(PARDO, .9))
    return m.M @ (p + ARRIBA * .125)


@pieza
def alrededor(m):
    """Los ladrillos secándose junto al foso, con su molde, para remendar el muro; y yuyos a manchones."""
    for i in range(6):
        x, y = -.74 + .105 * (i % 3) + m.r.uniform(-.01, .01), -1.365 - .070 * (i // 3)
        m.bloque((x, y, .020), (.082, .050, .040), "adobe", .004, m.r.uniform(-.12, .12), tono=por(CRUDO, m.r.uniform(.85, 1.15)), sin=("z-",))
    for _ in range(8):
        k, s_ = m.r.randrange(4), m.r.uniform(-1.05, 1.05)
        q = [(s_, -F1 - .03), (F1 + .03, s_), (s_, F1 + .03), (-F1 - .03, s_)][k]
        for _ in range(m.r.choice((2, 3))):
            x, y, h = q[0] + m.r.uniform(-.08, .08), q[1] + m.r.uniform(-.03, .03), m.r.uniform(.05, .10)
            if max(abs(v) for v in m.M @ V((x, y, 0))) < 1.54:
                ob.yuyo(m, (x, y, 0), h, 5)
    for i in range(cerca(9, 5)):                  # lo que rodó al fondo del foso
        k, s_ = i % 4, m.r.uniform(-1.0, 1.0)
        q = [(s_, -1.17), (1.17, s_), (s_, 1.17), (-1.21, s_)][k]
        m.roca((*q, .012), m.r.uniform(.018, .036), .7, m.r.uniform(.70, .95))


# ---------- el daño: aparece dañado (dano1_) y muy dañado (dano2_)
@pieza
def escombros(m, x0, x1, y0, y1, n, z=0.0, alto=.045):
    """Terrones y adobes sueltos al pie de lo que se cayó."""
    for _ in range(n):
        c = V((m.r.uniform(x0, x1), m.r.uniform(y0, y1), z))
        if m.r.random() < .6:
            m.bloque(c + ARRIBA * .020, (.090, .058, .042), "adobe", 0, m.r.uniform(0, 3), (m.r.uniform(-.5, .5), m.r.uniform(-.4, .4)), tono=por(CRUDO, m.r.uniform(.7, 1.05)), jit=.006)
        else:
            m.roca(c, m.r.uniform(.6, 1.3) * alto, .75, m.r.uniform(.6, .95), reg="yeso")


@pieza
def boquete(m, en, w, h, puntas=11, hondo=True):
    """Un agujero de bordes rotos en el muro. en(x, z, afuera) -> punto sobre la pared. Sin «hondo», sólo se desmoronó la cara."""
    k = [(math.cos(2 * math.pi * i / puntas) * w / 2 * m.r.uniform(.70, 1.18), math.sin(2 * math.pi * i / puntas) * h / 2 * m.r.uniform(.70, 1.18)) for i in range(puntas)]
    n = en(0, 0, 1) - en(0, 0, 0)
    for i in range(puntas):
        a, b = k[i], k[(i + 1) % puntas]
        q = [(0, 0), a, b]
        m.cara([en(x, z, .022) for x, z in q], [uvr("adobe", 1.5 + x, .22 - z * .4) for x, z in q], n, [por(CRUDO, e) for e in (.28, .50, .50)])
        if hondo:
            m.cara([en(x * .68, z * .68, .026) for x, z in q], [uvr("hueco", .1, .05)] * 3, n, NADA)
        if i % 2 or not malla.BAJO:            # los ladrillos que quedaron agarrados al borde
            c = en((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, .016)
            m.bloque(c, (.088, .060, .042), "adobe", 0, giro_de(ARRIBA.cross(n)) + m.r.uniform(-.25, .25), (m.r.uniform(-.2, .2), m.r.uniform(-.25, .25)), tono=por(CRUDO, m.r.uniform(.66, 1.05)), jit=.006)


@pieza
def pano_roto(m):
    """Lo que queda del toldo: la mitad del este, con el borde a jirones, y un pedazo colgado sobre el frente de la torre."""
    ax, ay = TA / 2 + .055, TB / 2 + .055
    nv, k = cerca(8, 4), cerca(4, 2)
    fin = [m.r.uniform(-.25, .35) for _ in range(nv + 1)]
    u = m.r.uniform(.1, 1.6)
    en = lambda i, j: (ax * (1 + (fin[j] - 1) * i / k), ay * (2 * j / nv - 1))
    for sg, dz, som in ((1, 0, 1.0), (-1, -.006, .5)):
        m.grilla(lambda i, j: (V((*en(i, j), pano(*en(i, j)) + dz - .10 * (i / k) ** 2)), uvr("manto", u + ax * i / k, .02 + .6 * j / nv), por(terna(som * (1.02 + .10 * math.sin(i * 2.1 + j * 1.7))), 1 if i < k else .30)), k, nv, hacia=ARRIBA * sg)
    y, z = -TB / 2 - .055, HT + .10
    k2, f0 = cerca(5, 2), m.r.uniform(0, 6)
    la = [.50 * m.r.uniform(.70, 1.1) for _ in range(5)]
    for sg in (1, -1):
        m.grilla(lambda i, j: (V((.02 + .062 * i * (1 - .25 * j / k2), y - .040 * math.sin(math.pi * j / k2) - .012 * math.sin(f0 + i * 1.9 + j) + .002 * -sg, z - la[i] * j / k2)), uvr("manto", .5 + .42 * j / k2, .1 + .058 * i), terna((1.08 if sg > 0 else .6) + .14 * math.sin(f0 + i * 1.9 + j))), 4, k2, hacia=V((0, -sg, 0)))


def golpes(m):
    """Dañado: la torre del sudoeste desmochada, el lienzo de al lado sin almenas, la cal y el adobe en el foso y el toldo rasgado."""
    m.sembrar("golpes")
    H = ALTO_T[-1, -1]
    for i in range(cerca(14, 10)):             # las hiladas que quedaron, en el sur y el oeste
        t = i / cerca(13, 9)
        s = t * 2 * LT
        p = V((-E - LT / 2 + .04, -E + LT / 2 - s, H)) if s < LT else V((-E - LT / 2 + s - LT, -E - LT / 2 + .04, H))
        h = m.r.uniform(.03, .13)
        m.bloque(p + ARRIBA * (h / 2 - .01), (.075 if s < LT else .085, .085 if s < LT else .075, h), "adobe", 0, m.r.uniform(-.15, .15), (m.r.uniform(-.1, .1), m.r.uniform(-.12, .12)), tono=por(CRUDO, m.r.uniform(.66, 1.0)), jit=.012, sin=("z-",))
    k = .105 / (H + .03)
    boquete(m, lambda x, z, f=0.0: V((-E + .03 + x, -E - LT / 2 - k * (H - .60 - z) - f, .60 + z)), .34, .36, 12, False)
    boquete(m, lambda x, z, f=0.0: V((-A - .01, .30, 0)) + V((-TALUD * (1 - (.30 + z) / CRESTA) - f, -x, .30 + z)), .26, .26, 9, False)
    for i in range(cerca(5, 3)):
        m.bloque((-.60 + .19 * (i + .5) / cerca(5, 3) * 1.6, -A + .04, CRESTA + .015), (.085, .070, m.r.uniform(.03, .10)), "adobe", 0, m.r.uniform(-.2, .2), (0, m.r.uniform(-.15, .15)), tono=por(CRUDO, m.r.uniform(.70, 1.0)), jit=.010, sin=("z-",))
    escombros(m, -1.10, -.45, -1.25, -1.12, cerca(16, 11), alto=.058)
    escombros(m, -.95, -.72, -.92, -.72, 5, H - .09, .045)
    with puesto(m, *TC):
        pano_roto(m)


def incendio(m):
    """Muy dañado: un boquete en la torre alta y otro en la del portón, la de armas abierta, y vigas negras caídas."""
    m.sembrar("incendio")
    k = .12 / (HT - PATIO)
    with puesto(m, *TC):
        boquete(m, lambda x, z, f=0.0: V((.13 + x, -(TB / 2 + k * (HT - 1.28 - z)) - f, 1.28 + z)), .38, .46, 13)
        for a, b in (((-.10, -.10, HT - .06), (.28, .20, HT + .42)), ((.20, -.44, 1.30), (.26, -.16, 1.42))):
            m.viga(a, b, .046, .046, tono=por(CARBON, 1.3), bisel=0)
    q = .095 / (TH + .03)
    boquete(m, lambda x, z, f=0.0: V((GX + TX + .02 + x, GY - TF / 2 - q * (TH - .62 - z) - f, .62 + z)), .28, .40, 11)
    boquete(m, lambda x, z, f=0.0: V((TC[0] + .505 + x, TC[1] + .02 - .25 - .07 * (1 - (.70 + z)) - f, .70 + z)), .24, .26, 9)
    for a, b in (((.52, -1.34, .02), (.30, -1.15, .56)), ((-.12, -.70, .06), (-.40, -.20, .70)), ((-.62, .40, PATIO), (-.40, .70, .60))):
        m.viga(a, b, .050, .050, tono=por(CARBON, 1.3), bisel=0)
    escombros(m, .30, .62, -1.33, -1.22, cerca(9, 6), .02, .052)
    escombros(m, -.55, .0, -.55, -.25, 5, PATIO, .045)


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
    m, alto, golpe, fuego = Malla(8500), Malla(8501), Malla(8502), Malla(8503)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris + alto.tris - antes}")
        antes = m.tris + alto.tris
    with puesto(m, 0, 0, 0, GIRO), puesto(alto, 0, 0, 0, GIRO):
        muralla(m, alto); van("muralla")
        patio(m); foso(m); van("patio y foso")
        for s in (-1, 1):
            torre_porton(m, GX + s * TX)
        van("torres del portón")
        puerta(m); puente(m); van("puerta y puente")
        torre(m, alto); van("torre")
        armas(m); van("armas")
        escudos_del_muro(m); van("escudos")
        escudo_gigante(m); van("escudo gigante")
        pertrechos(m); van("pertrechos")
        LUGARES["Antorcha"] = brasero(m, (GX - TX, GY, TH + .024))
        LUGARES["Antorcha2"] = brasero(m, (GX + TX, GY, TH + .024))
        alrededor(m); van("alrededor")
    for q, f in ((golpe, golpes), (fuego, incendio)):
        with puesto(q, 0, 0, 0, GIRO):
            f(q)
    print("  " + ", ".join(cuenta), flush=True)
    for q in (m, alto, golpe, fuego):
        O.cerrar(q, 8, .010, rayos=32)
    golpe.paneles = fuego.paneles = []
    return {"fuerte": m, "sano_alto": alto, "dano1_golpes": golpe, "dano2_incendio": fuego}


def bandera():
    ob.bandera(l=1.00, h=.402, reg="insignia", cola=.0).objeto("bandera", "normando_viento").location = LUGARES["bandera"] + V((.016, 0, 0))


if __name__ == "__main__":
    import fuerte_obra
    # la bandera cae con su asta; las llamas se apagan apenas se mueve lo suyo
    fuerte_obra.PRENDIDOS = lambda: {"bandera": (LUGARES["bandera"], True), **{n: (LUGARES[n], False) for n in ("Antorcha", "Antorcha2")}}
    taller.sacar("egipcia_fuerte", armar, (1024, 1024), 8, extras=bandera, salida=etnia.carpeta(D), obras=taller.con_obra({"fuerte": fuerte_obra}, sys.modules[__name__], K, O, ob))
    taller.anotar("edificios/edificio5_etnia8.tscn", {k: v for k, v in LUGARES.items() if k != "bandera"})
