"""El fuerte zulú, de 3x3 casilleros: un cuartel del rey (ikhanda) como los que hacía levantar Shaka hacia 1820, apretado en la huella del juego.

Se reconoce como fuerte por lo mismo que el normando: el recinto cerrado con el portón al sur-sudeste, un cuerpo alto con la bandera, el manojo de armas gigantes atado al
costado noroeste y un escudo enorme junto al portón. Lo demás es de esta gente:
  - la empalizada doble (uthango): dos filas de troncos volcadas una contra la otra, que se cruzan arriba, y entre las dos, ramas de espino;
  - el portón, un arco de paja como la puerta de sus casas pero gigante, entre los dos pilares de barro con faja del reino de la sede;
  - el mirador de troncos, forrado con cueros, con escudos en la baranda y su choza arriba, teñida del color del reino;
  - la casa grande del rey, en ojiva, otra de la guardia, y el corral (isibaya) en el medio, donde estaba el corazón de cada cuartel;
  - las armas: la iklwa de hoja ancha, la assegai de arrojar, de hierro largo y hoja chica, y la iwisa, la maza de bola; y el escudo, el isihlangu de cuero de vaca.
Medidas en casilleros, x al este, y al norte, Z arriba. Cada parte es una función, con la malla primero. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import comunes as K  # noqa: E402
import malla  # noqa: E402
import objetos as ob  # noqa: E402
import obra as O  # noqa: E402
import partes as Z  # noqa: E402
import taller  # noqa: E402
from atlas import PX, REG  # noqa: E402
from malla import ARRIBA, Malla, V, alto_reg, pieza, por, ruido, uvr  # noqa: E402
from mathutils import Matrix  # noqa: E402

G = math.radians
A0, A1 = -40.0, 274.0                    # dónde empieza y termina el cerco, en grados: el este es 0 y el sur, -90. En el hueco va el portón
ANCHO_PORTON = 46.0
TRONCO, NUEVO, VIEJO = (.86, .80, .74), (1.08, .94, .72), (.68, .70, .76)      # los del cerco: descortezado, recién puesto, y gris de años
PALO = (1.40, 1.16, .90)                 # los de armar, en «viga», más pardos
OSCURO = (.62, .43, .31)                 # la madera de las astas, engrasada y ahumada
HUESO = (1.30, 1.20, 1.00)
CUERO = (1.06, 1.03, .96)
REINO = lambda k=1.0: (k * (1.22 if malla.BAJO else 1.32),) * 3
CORDONES = lambda: "manto" if malla.BAJO else "cordones"        # de lejos, las rendijas entre cordón y cordón apagan el color: ahí va la tela lisa
ESPINO = (1.70, .86, 2.05)               # la rama de la acacia, seca y gris: parda y rojiza parecía un terraplén


def dir_(a):
    return V((math.cos(G(a)), math.sin(G(a)), 0))


def radio(a):
    """El cerco no es un compás: lo hicieron a ojo."""
    c = dir_(a)
    return 1.215 + .045 * ruido((c.x * 1.3, c.y * 1.3, 0), 1.0, 7.7)


def alto_cerco(a):
    """Bajo adelante, que se vea el corral; más alto atrás; y sube contra los pilares del portón."""
    t = (a - A0) / (A1 - A0)
    return .56 + .32 * math.sin(math.pi * min(1, max(0, (t - .04) / .80))) ** 2 + .10 * math.exp(-t / .05) + .08 * math.exp(-(1 - t) / .06) + .03 * ruido((a * .06, 0, 0), 1, 3)


def azimutes(paso, desde=A0, hasta=A1):
    n = max(1, round(G(hasta - desde) * 1.2 / paso))
    return [desde + (hasta - desde) * (i + .5) / n for i in range(n)]


# ---------- el cerco ----------
def palo_claro(m, a, b, r0, r1, tono, punta=.08, n=6, nz=2):
    """Un palo sin corteza, plantado: apenas torcido, con la veta a lo largo (la da «hierba», peinada de arriba abajo) y la punta recién hachada."""
    a, b = V(a), V(b)
    e = (b - a).normalized()
    x = e.orthogonal().normalized()
    y = e.cross(x)
    n, nz = (3, 1) if malla.BAJO else (n, nz)
    u0, fase, L = m.r.uniform(0, 4), m.r.uniform(0, 6.28), (b - a).length
    v0 = m.r.uniform(.02, max(.021, alto_reg("hierba") - L * .8 - .03))
    tuerce = (x * m.r.uniform(-1, 1) + y * m.r.uniform(-1, 1)) * L * .018
    en = lambda i: 2 * math.pi * i / n
    c = lambda i: x * math.cos(fase + en(i)) + y * math.sin(fase + en(i))
    cen = lambda j: a.lerp(b, j / nz) + tuerce * (nz > 1 and j == 1)
    m.grilla(lambda i, j: (cen(j) + c(i) * (r0 + (r1 - r0) * j / nz) * (1 + .12 * math.sin(i * 2.4 + fase + j)), uvr("hierba", u0 + r0 * 1.4 * en(i), v0 + L * .8 * (1 - j / nz)), por(tono, (.62 + .38 * j / nz) * (1 + .10 * math.sin(i * 2 + fase)))), n, nz,
             hacia=lambda p: (V(p) - a) - e * (V(p) - a).dot(e))
    if punta:
        p = b + e * punta + (x * m.r.uniform(-1, 1) + y * m.r.uniform(-1, 1)) * r1 * .5
        for i in range(n):
            q0, q1 = b + c(i) * r1 * (1 + .12 * math.sin(i * 2.4 + fase + nz)), b + c(i + 1) * r1 * (1 + .12 * math.sin((i + 1) * 2.4 + fase + nz) if i < n - 1 else 1 + .12 * math.sin(fase + nz))
            m.cara([q0, q1, p], [uvr("hierba", u0 + r1 * en(i), .20), uvr("hierba", u0 + r1 * en(i + 1), .20), uvr("hierba", u0 + r1 * en(i + .5), .12)], (q0 + q1) / 2 - b + e * r1 * .2, por((1.22, 1.08, .86), m.r.uniform(.82, 1.08)))


@pieza
def espina(m, p, d, l, w, reg, tono, doble=False):
    """Una púa o una rama finita: un triángulo de los dos lados, o dos cruzados de cerca."""
    p, d = V(p), V(d).normalized()
    a = d.orthogonal().normalized()
    u = m.r.uniform(.02, .10)
    for k in range(2 if doble and not malla.BAJO else 1):
        q = a if k == 0 else d.cross(a)
        for s in (1, -1):
            m.cara([p - q * w, p + q * w, p + d * l], [uvr(reg, u, .02), uvr(reg, u, .05), uvr(reg, u + l, .035)], d.cross(q) * s, tono)


@pieza
def troncos(m):
    """Las dos filas de troncos. La de adentro se vuelca para afuera y la de afuera para adentro: arriba se cruzan, y no hay cómo treparlas."""
    for a in azimutes(.092):
        r, h, d = radio(a), alto_cerco(a), dir_(a)
        lat = V((-d.y, d.x, 0))
        suerte = m.r.random()
        roto = suerte < .05 and abs(a - 100) > 30
        h = h * m.r.uniform(.94, 1.08) * (.62 if roto else 1)
        g = m.r.uniform(.030, .050)
        tono = por(NUEVO if .05 <= suerte < .13 else VIEJO if suerte > .60 else TRONCO, m.r.uniform(.82, 1.10))
        p = d * (r - .055)
        palo_claro(m, p - ARRIBA * .03, p + d * .115 * h / .6 + lat * m.r.uniform(-.03, .03) + ARRIBA * h, g, g * .86, tono, .02 if roto else .085, 6, 2 if suerte > .45 else 1)
    for a in azimutes(.150):
        r, h, d = radio(a), alto_cerco(a), dir_(a)
        lat = V((-d.y, d.x, 0))
        g = m.r.uniform(.026, .034)
        p = d * (r + .150 + m.r.uniform(-.012, .012))
        palo_claro(m, p - ARRIBA * .03, p - d * .175 * h / .6 + lat * m.r.uniform(-.09, .09) + ARRIBA * h * m.r.uniform(.94, 1.12), g, g * .80, por(VIEJO if m.r.random() > .3 else TRONCO, m.r.uniform(.84, 1.10)), .075, 5, 1)


@pieza
def espinar(m):
    """El espino metido entre las dos filas, y amontonado afuera, a manchones: una masa parda y despareja contra la que se recortan los troncos, erizada de ramas
    y de púas blancas de acacia."""
    n, nv = (36, 2) if malla.BAJO else (72, 4)
    perfil = [(.130, 0), (.120, .26), (.030, .52)] if malla.BAJO else [(.130, 0), (.150, .16), (.115, .32), (.060, .46), (.000, .53)]
    seis = n // 6
    monton = lambda a: max(0.0, ruido((a * .045, 0, 0), 1.0, 13) - .02)          # cuánto se amontona afuera

    def f(i, j):
        a = A0 + (A1 - A0) * i / n
        e, z = perfil[j]
        q, q2 = ruido((a * .13, j * .9, 0), 1.0, 5), ruido((a * .45, j * 1.7, 0), 1.0, 9)
        x = i % (2 * seis)
        x = (x if x <= seis else 2 * seis - x) / seis              # la franja no se repite: va y vuelve
        return dir_(a) * (radio(a) + e + (.030 * q + .035 * q2 + .16 * monton(a) * (1 - z)) * (j < nv)) + ARRIBA * (alto_cerco(a) * z * (1 + .30 * q2 + .45 * monton(a))), \
            uvr("follaje", .03 + 1.36 * x, .015 + .25 * (1 - j / nv)), por(ESPINO, (.42 + .50 * j / nv) * (1 + .75 * q2))
    m.grilla(f, n, nv, hacia=lambda p: V((p[0], p[1], .8)))
    m.grilla(lambda i, j: (dir_(A0 + (A1 - A0) * i / n * 2) * (radio(A0 + (A1 - A0) * i / n * 2) + .005 + .065 * j) + ARRIBA * (.52 * j * alto_cerco(A0 + (A1 - A0) * i / n * 2)), uvr("hueco", .1, .05), (1.6, 1.4, 1.2)), n // 2, 1, hacia=lambda p: V((-p[0], -p[1], 0)))
    for _ in range(22 if malla.BAJO else 54):               # ramas secas tiradas a lo largo, unas sobre otras
        a, s = m.r.uniform(A0 + 4, A1 - 4), m.r.choice((-1, 1))
        l = m.r.uniform(5, 11)
        z = m.r.uniform(.05, .42)
        p, q = (dir_(x) * (radio(x) + .125 + .15 * monton(x) + e) + ARRIBA * alto_cerco(x) * k for x, k, e in ((a - s * l, z, .02), (a + s * l, z + m.r.uniform(.05, .32), m.r.uniform(-.03, .06))))
        m.tubo(p, q, .013, .006, 4, tono=por((1.10, .86, .68), m.r.uniform(.75, 1.25)), caps=(False, False), segs=2, combado=.03)
        if not malla.BAJO:
            for _ in range(3):
                k = p.lerp(q, m.r.uniform(.2, 1))
                espina(m, k, (q - p).normalized() * .5 + dir_(a) * m.r.uniform(.2, 1) + ARRIBA * m.r.uniform(-.3, .8), m.r.uniform(.04, .08), .005, "lienzo", (.86, .76, .62))
    for _ in range(110 if malla.BAJO else 230):
        a = m.r.uniform(A0 + 1, A1 - 1)
        if m.r.random() > .45 + 1.6 * monton(a):
            continue
        d = dir_(a)
        z = m.r.uniform(0, 1) ** 1.2
        lat = V((-d.y, d.x, 0))
        p = d * (radio(a) + .11 + .16 * monton(a) * (1 - z) - .10 * z) + ARRIBA * (alto_cerco(a) * (.04 + .50 * z))
        clara = m.r.random() < .42
        e = d * m.r.uniform(.3, 1.2) + lat * m.r.uniform(-1.1, 1.1) + ARRIBA * m.r.uniform(.0, 1.0)
        espina(m, p, e, m.r.uniform(.09, .15) if clara else m.r.uniform(.13, .24), m.r.uniform(.005, .008) * (1.6 if malla.BAJO else 1) * (1 if clara else 1.4), "lienzo" if clara else "viga", por((.90, .80, .66) if clara else (1.25, .98, .76), m.r.uniform(.8, 1.15)), not clara)


@pieza
def ataduras(m):
    """Las varas largas donde se cruzan las dos filas, con vueltas de soga de hierba. La de adentro se ve atrás."""
    n = 17
    for dentro in (False, True):
        for i in range(n):
            a, b = A0 + (A1 - A0) * i / n, A0 + (A1 - A0) * (i + 1) / n
            if dentro and not 20 < (a + b) / 2 < 190:
                continue
            p, q = (dir_(x) * (radio(x) + (-.045 if dentro else .085)) + ARRIBA * (alto_cerco(x) * (.52 if dentro else .66) + m.r.uniform(-.012, .012)) for x in (a, b))
            e = (q - p) * .07
            m.tubo(p - e, q + e, .020, .017, 5, tono=por(PALO, m.r.uniform(.80, 1.10)), caps=(False, False))
            if not dentro and not malla.BAJO:
                for t in (.35,):
                    c = p.lerp(q, t)
                    k = (q - p).normalized()
                    m.tubo(c - k * .022, c + k * .022, .027, .028, 6, "cuerda", (.84, .68, .48), caps=(False, False))


@pieza
def pie_del_cerco(m):
    """Las piedras que calzan los troncos, y yuyos: a manchones."""
    for c, k in ((255, 3), (206, 3), (60, 2), (8, 3), (-28, 3)):
        for _ in range(k):
            a = c + m.r.uniform(-9, 9)
            r = m.r.uniform(.028, .055)
            m.roca(dir_(a) * (radio(a) + m.r.uniform(.20, .27)) + ARRIBA * r * .15, r, .7, m.r.uniform(.50, .80))
    for _ in range(8):
        a = m.r.uniform(A0, A1)
        for _ in range(m.r.choice((2, 3, 5))):
            q = dir_(a + m.r.uniform(-4, 4)) * (radio(a) + m.r.uniform(.21, .30))
            ob.yuyo(m, (q.x, q.y, 0), m.r.uniform(.05, .11), 5)


@pieza
def piso(m):
    """El patio, de tierra de hormiguero apisonada y barrida: más claro que el barro de afuera. En el corral, bosta seca y pisoteada."""
    n = 18
    c = V((0, 0, .022))
    borde = [dir_(a) * (radio(a) - .03) + ARRIBA * .016 for a in (360 * i / n - 63 for i in range(n))]
    for p, q in zip(borde, borde[1:] + borde[:1]):
        m.cara([c, p, q], [uvr("barro", 2 + x.x * .6, .28 + x.y * .20) for x in (c, p, q)], ARRIBA, [por((.86, .74, .62), 1 + .12 * ruido(x, 2, 3)) for x in (c, p, q)])
    k = V((*CORRAL, .028))
    b2 = [k + dir_(a) * .34 for a in (360 * i / 12 for i in range(12))]
    m.cara(b2, [uvr("cesped", .8 + p.x, .25 + p.y * .3) for p in b2], ARRIBA, (.78, .66, .56))


def vueltas(m, p, e, r, k=2):
    """Unas vueltas de soga alrededor de un palo, a lo largo de e."""
    e = V(e).normalized()
    for i in range(1 if malla.BAJO else k):
        a = V(p) + e * (.026 * i - .013 * (k - 1))
        m.tubo(a - e * (.013 * (k if malla.BAJO else 1)), a + e * (.012 * (k if malla.BAJO else 1)), r + .008, r + .006, 8, "cuerda", m.r.uniform(.85, 1.1), caps=(False, False))


# ---------- el mirador ----------
TORRE, GIRO = (-.20, .48), 14.0
ZP = 1.56                                 # el piso de la plataforma
F_VIGIA = lambda: Z.Forma(.425, .76, 2.1, .55, (0, 0, CAPA), 8, .014, 21.0)
CAPA = 1.90                               # y desde dónde arranca la choza de arriba


def con_giro(c, giro):
    """La parte se arma derecha y con el centro en el origen; esto la gira y la lleva a su lugar."""
    def deco(f):
        @pieza
        def g(m, *a, **k):
            fuera = m.M
            m.M = fuera @ Matrix.Translation((*c, 0)) @ Matrix.Rotation(G(giro), 4, 'Z')
            try:
                return f(m, *a, **k)
            finally:
                m.M = fuera
        g.__name__ = f.__name__
        return g
    return deco


def pata(sx, sy, z):
    """Dónde está cada una de las cuatro patas a esa altura: se cierran hacia arriba."""
    e = .325 - .085 * z / ZP
    return V((sx * e, sy * e, z))


@con_giro(TORRE, GIRO)
def torre(m):
    """Cuatro troncos enteros sobre un cajón de troncos trabados y lleno de piedra; arriba, cruces atadas."""
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.tubo(pata(sx, sy, -.04), pata(sx, sy, ZP + .05), .054, .044, 8, tono=por(PALO, m.r.uniform(.62, .80)), segs=3, combado=.012)
            for z in (.60, 1.40):
                vueltas(m, pata(sx, sy, z), ARRIBA, .052, 3)
    for k in range(4):                    # el cajón: un tronco para cada lado, trabados en las esquinas
        z = .06 + .118 * k
        for x in (0, 1):
            zz = z + .059 * x
            for s in (-1, 1):
                a, b = (pata(-1, s, zz), pata(1, s, zz)) if x == 0 else (pata(s, -1, zz), pata(s, 1, zz))
                e = (b - a).normalized() * m.r.uniform(.07, .11)
                f = V((0, s * .035, 0)) if x == 0 else V((s * .035, 0, 0))
                m.tubo(a - e + f, b + e + f, .056, .052, 6, tono=por(PALO, m.r.uniform(.55, .82)))
    for s in range(4):                    # lo hondo, para que no se vea del otro lado
        e = .25
        a, b = [(V((-e, -e, 0)), V((e, -e, 0))), (V((e, -e, 0)), V((e, e, 0))), (V((e, e, 0)), V((-e, e, 0))), (V((-e, e, 0)), V((-e, -e, 0)))][s]
        m.cara([a, b, b + ARRIBA * .55, a + ARRIBA * .55], [uvr("hueco", .1, .05)] * 4, (a + b), (1.2, 1.1, 1.0))
    m.cara([V((x * .28, y * .28, .53)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("cesped", 1 + x * .2, .25 + y * .1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], ARRIBA, (.8, .7, .62))
    for s, (a, b) in enumerate((((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1)))):
        n = V((a[0] + b[0], a[1] + b[1], 0)).normalized() * .012
        for q, r, z0, z1 in ((a, b, .60, 1.46), (b, a, .60, 1.46)):
            m.tubo(pata(*q, z0) + n, pata(*r, z1) + n, .022, .019, 6, tono=por(PALO, m.r.uniform(.66, .92)), caps=(False, False))
        m.tubo(pata(*a, 1.44) * 1.04 + n, pata(*b, 1.44) * 1.04 + n, .030, .028, 6, tono=por(PALO, m.r.uniform(.6, .8)))


@con_giro(TORRE, GIRO)
def cueros_torre(m):
    """Cueros de vaca atados entre las patas: paran las lanzas y tapan al que sube. Son lo claro de la torre, como la piedra encalada en el dibujo original."""
    for s, reg, z0, z1 in ((0, "piel", .66, 1.36), (3, "pinta", .72, 1.34), (1, "pinta", .70, 1.36), (2, "piel", .76, 1.38)):
        (a, b) = (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1)))[s]
        n = V((a[0] + b[0], a[1] + b[1], 0)).normalized()
        nu, nv = (4, 3) if malla.BAJO else (7, 5)
        u0, f = m.r.uniform(.05, .35), m.r.uniform(0, 6)

        def c(i, j):
            u, v = i / nu * 2 - 1, j / nv
            # el contorno de un cuero: estirado en las patas, entrado en el medio
            aa = u * (1.04 - .16 * math.sin(math.pi * v) + .05 * math.sin(v * 9 + f))
            z = z1 + (z0 - z1) * v + .05 * abs(u) ** 2 * (1 if v < .5 else -1) * abs(2 * v - 1) - .03 * (1 - u * u) * (v > .9) * math.sin(u * 7 + f)
            p = pata(*a, z).lerp(pata(*b, z), (aa + 1) / 2)
            hundido = .026 * (1 - u * u) * math.sin(math.pi * v)
            return p + n * (.074 - hundido + .008 * math.sin(u * 6 + v * 5 + f)), uvr(reg, u0 + .27 * (u + 1), .03 + .74 * v), por(CUERO, 1 - .20 * abs(u) ** 6 - .10 * v + .06 * math.sin(u * 6 + v * 5 + f))
        m.grilla(c, nu, nv, hacia=n)
        if not malla.BAJO:
            for i, j in ((0, 0), (nu, 0), (0, nv), (nu, nv), (0, 3), (nu, 2), (3, 0)):
                p = c(i, j)[0]
                q = p + n * -.02 + (V((0, 0, .06)) if j == 0 else V((0, 0, -.05)) if j == nv else V((0, 0, 0)))
                m.tubo(p + n * .004, q, .006, .006, 4, "cuerda", (.95, .80, .58), caps=(False, False))
        m.mancha(pata(*a, z1).lerp(pata(*b, z1), .5) + n * .08, "chorro", .10, .4, .5)


@con_giro(TORRE, GIRO)
def plataforma(m):
    """El piso redondo de palos, la baranda y los postes que sostienen la choza de arriba."""
    r, n = .415, 12 if malla.BAJO else 20
    pts = [V((math.cos(6.2832 * i / n) * r, math.sin(6.2832 * i / n) * r, ZP)) for i in range(n)]
    m.cara(pts, [uvr("mimbre", 1.0 + p.x, .21 + p.y * .45) for p in pts], ARRIBA, (.95, .82, .68))
    m.torno((0, 0, ZP - .055), [(r - .05, 0), (r + .008, .010), (r + .014, .035), (r - .006, .057)], n, "viga", por(PALO, .72))
    for k in range(6 if malla.BAJO else 10):           # las puntas de los palos del piso
        y = -r * .9 + 2 * r * .9 * k / (5 if malla.BAJO else 9)
        x = math.sqrt(max(0, r * r - y * y))
        for sg in (-1, 1):
            m.tubo(V((sg * (x - .05), y, ZP - .030)), V((sg * (x + m.r.uniform(.03, .07)), y, ZP - .030)), .017, .015, 5, tono=por(PALO, m.r.uniform(.65, 1.0)), caps=(False, True))
    for k in range(7):
        a = 2 * math.pi * (k + .5) / 7
        d = V((math.cos(a), math.sin(a), 0))
        m.tubo(d * (r - .045) + ARRIBA * (ZP - .02), d * (r - .055) + ARRIBA * (CAPA + .03), .022, .018, 6, tono=por(PALO, m.r.uniform(.60, .85)), caps=(False, False))
    m.torno((0, 0, ZP + .20), [(r - .055, 0), (r - .030, .012), (r - .030, .024), (r - .055, .034)], n, "viga", por(PALO, .85))


@con_giro(TORRE, GIRO)
def choza_del_mirador(m):
    """La choza del vigía: el alero de paja y, encima, dos polleras de hierba teñida del color del reino."""
    F = F_VIGIA()
    Z.paja(m, F, 5 if malla.BAJO else 6, Z.MIEL, (.0, .20), partes=3, mechas=.3)
    Z.varas(m, F, .014, Z.PALO_OSCURO, sale=.028)
    Z.faja(m, F, .22, .56, REINO(), 28, .018, .046, CORDONES(), 0, sogas=0, vuelo=.016)
    Z.nudo(m, F, "espiga", (1, 1, 1), "cordones")
    n = 12
    q = [V((math.cos(6.2832 * i / n) * .41, math.sin(6.2832 * i / n) * .41, CAPA + .012)) for i in range(n)]
    m.cara(q, [uvr("hueco", .4, .05)] * n, -ARRIBA, (.9, .8, .7))
    return m.M @ V((.06, .10, 0))


@con_giro(TORRE, GIRO)
def escudos_del_mirador(m):
    """Los escudos de la guardia, colgados de la baranda: blancos los de los veteranos, manchados los de los demás."""
    for k, a in enumerate((-160, -127, -95, -62, -30, 4, 40, 168)):
        d = dir_(a)
        isihlangu(m, d * .432 + ARRIBA * (ZP - .11), d + ARRIBA * .16, .37, .175, m.r.uniform(-.07, .07), ("pinta", "adarga", "piel", "adarga", "pinta", "adarga", "piel", "adarga")[k], chico=True)


@con_giro(TORRE, GIRO)
def subida(m):
    """La escalera de palos, por la cara del patio."""
    a, b = V((.13, -.56, 0)), V((.16, -.33, ZP + .15))
    for s in (-1, 1):
        m.tubo(a + V((s * .080, 0, 0)), b + V((s * .066, 0, 0)), .017, .014, 6, tono=por(PALO, 1.05), caps=(False, True))
    k = 8 if malla.BAJO else 13
    for i in range(k):
        c = a.lerp(b, (i + .7) / (k + .2))
        m.tubo(c - V((.100, .012, 0)), c + V((.100, -.012, m.r.uniform(-.008, .008))), .012, .011, 5, tono=por(PALO, m.r.uniform(1.0, 1.25)), caps=(False, False))


@pieza
def asta(m, p):
    """El palo de la bandera, atado al mirador, con su cola de vaca en la punta. Devuelve dónde se ata la tela."""
    a, b = V((p.x, p.y, ZP + .02)), V((p.x + .02, p.y, 3.22))
    m.tubo(a, b, .021, .014, 7, tono=(1.12, .90, .66), segs=2, combado=.006)
    m.torno(b - ARRIBA * .035, [(.014, 0), (.038, .026), (.034, .066), (.013, .105), (.001, .125)], 8, "lienzo", (1.05, .92, .70))
    return b - ARRIBA * .065


# ---------- las casas y el corral ----------
CASA, GUARDIA, CORRAL = (.62, .30), (-.80, .09), (-.27, -.44)
F_CASA = lambda: Z.Forma(.475, 1.10, 2.0, .78, (*CASA, 0), 9, .018, 22.0)


@pieza
def remiendo(m, F, a0, a1, s0, s1, tono):
    """Un pedazo de techo cambiado: paja de otro año, con el borde a los flecos y su soga."""
    nu, nv = (3, 1) if malla.BAJO else (9, 2)
    ha = [s1 + (s1 - s0) * m.r.uniform(-.16, .16) for _ in range(nu + 1)]
    u0 = m.r.uniform(0, 3)
    en = lambda i, v, e: F.sobre(G(a0 + (a1 - a0) * i / nu), s0 + (ha[i] - s0) * v, e)
    m.grilla(lambda i, j: (en(i, j / nv, .034 + .010 * j / nv), uvr("hierba", u0 + F.R * G(a1 - a0) * i / nu, .05 + .28 * j / nv), por(tono, (.70 + .36 * j / nv) * (1 + .10 * math.sin(i * 2.1)))), nu, nv, hacia=F.hacia)
    if not malla.BAJO:
        m.grilla(lambda i, j: (en(i, .30 + .07 * j, .044 + .008 * (j == 1)), uvr("cuerda", .1 + .05 * i, .02 + .03 * j), (.52, .37, .25)), nu, 2, hacia=F.hacia)


@pieza
def casa_grande(m):
    """La casa del rey, en ojiva como la de la sede: acá, de la mitad para abajo."""
    F = F_CASA()
    Z.paja(m, F, 3 if malla.BAJO else 4, Z.MIEL, (-1, -.5), desde=.50, partes=3, mechas=.7)
    Z.varas(m, F, .018, Z.PALO_OSCURO, desde=.48, sale=.028, hollin=(-1, -.5))
    Z.boca(m, F, .24, .32, a=G(-118))
    remiendo(m, F, -84, -48, .60, .86, (1.02, .74, .44))


@pieza
def techo_sano(m):
    """Y la mitad de arriba, con su collar y su espiga del color del reino. Va aparte: dañado, se quemó."""
    F = F_CASA()
    Z.paja(m, F, 3 if malla.BAJO else 4, Z.MIEL, (.02, .22), hasta=.52, partes=3, mechas=.4)
    Z.varas(m, F, .018, Z.PALO_OSCURO, hasta=.52, sale=.028)
    Z.faja(m, F, .20, .375, REINO(), 32, .017, .046, CORDONES(), 0, sogas=0, vuelo=.014)
    Z.nudo(m, F, "espiga", (1.2, 1.2, 1.2), "cordones")
    m.mancha(F.sobre(0, 0, .02, True), "hollin", .16, 0, .7)


@pieza
def techo_quemado(m):
    """Lo que queda del techo: las costillas negras, dos aros, y el borde de paja chamuscado y a jirones."""
    F = F_CASA()
    n = F.costillas * (1 if malla.BAJO else 3)
    for k in range(F.costillas):
        a, h = math.pi / 2 + 2 * math.pi * k / F.costillas, .06 if k in (0, 2, 3, 5, 8) else m.r.uniform(.22, .36)
        pts = [F.sobre(a + .10 * m.r.uniform(-1, 1) * (1 - q), h + (.54 - h) * q, -.015, True) for q in ((0, 1) if malla.BAJO else (0, .33, .66, 1))]
        for p, q in zip(pts, pts[1:]):
            m.tubo(p, q, .014, .017, 5, tono=(.15, .125, .115), caps=(False, False))
    for s, falta in ((.43, 6),) if malla.BAJO else ((.36, 3),):
        for i in range(n // (1 if malla.BAJO else 2)):
            a, b = (2 * math.pi * (i + x) / (n // (1 if malla.BAJO else 2)) for x in (0, 1.04))
            if i % 7 != falta:
                m.tubo(F.sobre(a, s, -.02, True), F.sobre(b, s + m.r.uniform(-.01, .01), -.02, True), .010, .010, 4, tono=(.16, .13, .12), caps=(False, False))
    g = [m.r.uniform(.40, .535) for _ in range(n)]
    for dentro in (0, 1):
        m.grilla(lambda i, j: (F.sobre(2 * math.pi * i / n, (g[i % n], .56)[j], .012 - .03 * dentro), uvr("hierba", .4 + .45 * 2 * math.pi * i / n, .05 + .16 * j), ((.15, .12, .10), (.50, .37, .26))[j if not dentro else 0]), n, 1, hacia=lambda p: F.hacia(p) * (-1 if dentro else 1))
    q = [F.sobre(2 * math.pi * i / 12, .56, -.03, True) - ARRIBA * .05 for i in range(12)]
    m.cara(q, [uvr("cesped", 1 + p.x * .5, .2 + p.y * .2) for p in q], ARRIBA, (.20, .17, .15))
    for _ in range(3 if malla.BAJO else 7):               # lo que cayó adentro
        p = V((*CASA, .60)) + V((m.r.uniform(-.22, .22), m.r.uniform(-.22, .22), 0))
        d = V((m.r.uniform(-1, 1), m.r.uniform(-1, 1), m.r.uniform(.1, .7))).normalized() * .16
        m.tubo(p - d, p + d, .014, .010, 5, tono=(.17, .14, .125))


@pieza
def cerco_roto(m):
    """Muy dañado: troncos arrancados del cerco y tirados afuera, y la choza del mirador chamuscada."""
    for a, g, l in ((228, 18, .56), (247, -30, .50), (244, 55, .40), (221, -8, .54), (14, 12, .50), (24, -14, .50)):
        p, d = dir_(a) * (radio(a) + .235) + ARRIBA * .045, dir_(a + 90 + g)
        palo_claro(m, p - d * l / 2, p + d * l / 2 + ARRIBA * m.r.uniform(0, .10), .036, .031, por(VIEJO, (.55, .46, .38)), .07)
    M = m.M
    m.M = M @ Matrix.Translation((*TORRE, 0)) @ Matrix.Rotation(G(GIRO), 4, 'Z')
    F = F_VIGIA()
    for a0, a1, s0, s1 in ((-150, -80, .52, .90), (-30, 22, .28, .66), (95, 170, .22, .74)):      # agujeros: lo negro de adentro, el borde chamuscado y las varas que quedaron
        nu = 5 if malla.BAJO else 12
        medio, l = (s0 + s1) / 2, (s1 - s0) / 2
        redondo = [math.sqrt(max(.03, 1 - (2 * i / nu - 1) ** 2)) for i in range(nu + 1)]
        bordes = [[medio + sg * l * redondo[i] * m.r.uniform(.62, 1.0) for i in range(nu + 1)] for sg in (-1, 1)]
        en = lambda i, s, e: F.sobre(G(a0 + (a1 - a0) * i / nu), s, e)
        m.grilla(lambda i, j: (en(i, bordes[j][i], .066), uvr("hueco", .1 + .05 * i, .05), (.75, .65, .58)), nu, 1, hacia=F.hacia)
        for k, sg in ((0, -1), (1, 1)):
            m.grilla(lambda i, j: (en(i, bordes[k][i] + sg * (.075 * m.r.uniform(.6, 1.2) * j - .012), (.068, .050)[j]), uvr("hierba", .3 + .04 * i, .10 + .06 * j), ((.05, .04, .035), (.34, .24, .16))[j]), nu, 1, hacia=F.hacia)
        for i in range(1, nu, 2):
            m.tubo(en(i, bordes[0][i] - .03, .070), en(i + m.r.uniform(-.5, .5), bordes[1][i] + .03, .070), .011, .010, 4, tono=(.20, .155, .13), caps=(False, False))
    m.M = M


@pieza
def casa_guardia(m):
    F = Z.Forma(.295, .60, 2.2, .35, (*GUARDIA, 0), 7, .014, 23.0)
    Z.paja(m, F, 5 if malla.BAJO else 6, Z.CREMA, (.06, .46), .026, partes=3)
    Z.varas(m, F, .012, hollin=(.06, .40))
    Z.nudo(m, F)
    remiendo(m, F, -116, -72, .40, .74, (.78, .62, .47))
    Z.boca(m, F, .19, .24, a=G(-38), puerta="hueco", grueso=.040)
    m.mancha(F.sobre(0, 0, .02, True), "hollin", .15, 0, .9)


@pieza
def corral(m):
    """El isibaya: el cerco de ramas en el medio del cuartel, con las vacas del rey. Ahí se juntaba el regimiento."""
    Z.ramas(m, [(CORRAL[0] + .315 * math.cos(G(a)), CORRAL[1] + .315 * math.sin(G(a))) for a in (-14 + 328 * i / 10 for i in range(11))], .17, (1.35, 1.12, .86), paso=.085, espinas=6)
    Z.vaca(m, (CORRAL[0] + .02, CORRAL[1] + .10), 14, .30, "piel")
    Z.vaca(m, (CORRAL[0] - .04, CORRAL[1] - .12), 200, .28, "pinta", echada=True)


# ---------- el portón ----------
GA, GB = V((.075, -1.215, 0)), V((.935, -.775, 0))
LUZ, HOMBRO = .56, .40                    # ancho del paso, y dónde arranca el arco


def _porton():
    d = (GB - GA).normalized()
    n = d.cross(ARRIBA)
    return d, n, (GB - GA).length, lambda x, z, c=0.0: GA + d * x + ARRIBA * z + n * c


@pieza
def pilares(m):
    """Los dos pilares de barro de la sede, con su faja del reino, haciendo de jambas."""
    d, n, L, p = _porton()
    Z.pilar(m, p(.015, -.02, .02), .118, 1.22, (.60, .80))
    Z.pilar(m, p(L - .015, -.02, .02), .124, 1.44, (.60, .78))
    if malla.BAJO:                        # de lejos, tela lisa sobre la faja: ver CORDONES
        for x, r, z0, z1 in ((.015, .138, .725, .985), (L - .015, .144, .855, 1.13)):
            m.torno(p(x, z0, .02), [(r, 0), (r, z1 - z0)], 14, "manto", REINO())


@pieza
def arco(m):
    """El arco de paja apretada, atado con sogas: la puerta de una de sus casas, pero del tamaño de la guerra."""
    d, n, L, p = _porton()
    k = 6 if malla.BAJO else 14
    R, gr, x0 = LUZ / 2, .150, L / 2
    dentro = [(-R, 0)] + [(-R * math.cos(math.pi * i / k), HOMBRO + R * .96 * math.sin(math.pi * i / k)) for i in range(k + 1)] + [(R, 0)]
    fuera = [(-R - gr, 0)] + [(-(R + gr) * math.cos(math.pi * i / k), HOMBRO + (R * .96 + gr * 1.12) * math.sin(math.pi * i / k)) for i in range(k + 1)] + [(R + gr, 0)]
    largo = [0.0]
    for a, b in zip(fuera, fuera[1:]):
        largo.append(largo[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    q = lambda a, c: p(x0 + a[0], a[1], c)
    F, B = .165, -.170
    t = (1.10, .90, .64)
    u0 = m.r.uniform(0, 2)
    tn = [m.r.uniform(.86, 1.12) for _ in largo]
    cen = p(x0, HOMBRO * .5, 0)
    # por arriba, redondeado hacia los dos frentes
    corte = ((F - .02, .955), (F - .055, 1.0), (B + .055, 1.0), (B + .02, .955)) if not malla.BAJO else ((F, .97), (B, .97))
    m.grilla(lambda i, j: (q((dentro[i][0] + (fuera[i][0] - dentro[i][0]) * corte[j][1], dentro[i][1] + (fuera[i][1] - dentro[i][1]) * corte[j][1]), corte[j][0]), uvr("hierba", u0 + largo[i], .04 + .10 * j), por(t, tn[i] * (1.05 if j < 2 else .85))),
             len(largo) - 1, len(corte) - 1, hacia=lambda x: V(x) - cen)
    for s, c in ((1, F), (-1, B)):
        for i in range(len(largo) - 1):
            a, b, e, f = dentro[i], dentro[i + 1], fuera[i + 1], fuera[i]
            if not malla.BAJO:            # el canto, con panza: las puntas cortadas de la paja
                me, mf = ((b[0] + e[0]) / 2, (b[1] + e[1]) / 2), ((a[0] + f[0]) / 2, (a[1] + f[1]) / 2)
                e, f = tuple(b[j] + (e[j] - b[j]) * .955 for j in (0, 1)), tuple(a[j] + (f[j] - a[j]) * .955 for j in (0, 1))
                m.cara([q(a, c), q(b, c), q(me, c + s * .022), q(mf, c + s * .022)], [uvr("corte", .02 + largo[i] % 1.3, .15), uvr("corte", .02 + largo[i] % 1.3 + .09, .15), uvr("corte", .02 + largo[i] % 1.3 + .09, .08), uvr("corte", .02 + largo[i] % 1.3, .08)], n * s, [por(t, .52)] * 2 + [por(t, 1.0 * tn[i])] * 2)
                m.cara([q(mf, c + s * .022), q(me, c + s * .022), q(e, c - s * .02), q(f, c - s * .02)], [uvr("corte", .02 + largo[i] % 1.3, .08), uvr("corte", .02 + largo[i] % 1.3 + .09, .08), uvr("corte", .02 + largo[i] % 1.3 + .09, .01), uvr("corte", .02 + largo[i] % 1.3, .01)], n * s + ARRIBA * .3, [por(t, 1.0 * tn[i])] * 2 + [por(t, 1.22 * tn[i])] * 2)
            else:
                m.cara([q(a, c), q(b, c), q(e, c), q(f, c)], [uvr("hierba", largo[i], .20), uvr("hierba", largo[i + 1], .20), uvr("hierba", largo[i + 1], .05), uvr("hierba", largo[i], .05)], n * s, [por(t, .42)] * 2 + [por(t, .92 * tn[i])] * 2)
    for i in range(len(largo) - 1):       # y por abajo
        a, b = dentro[i], dentro[i + 1]
        m.cara([q(a, F), q(b, F), q(b, B), q(a, B)], [uvr("hierba", u0 + largo[i], .02), uvr("hierba", u0 + largo[i + 1], .02), uvr("hierba", u0 + largo[i + 1], .3), uvr("hierba", u0 + largo[i], .3)], cen - q(a, 0), por(t, .45))
    for i in range(1, len(largo) - 1, 1 if malla.BAJO else 2):              # las sogas que lo aprietan
        a, f = dentro[i], fuera[i]
        e = V((-(f[1] - a[1]), f[0] - a[0])).normalized() * .014 if i else None
        for c0, c1, h0, h1 in ((F + .024, F + .030, .02, .52), (F + .030, F - .012, .52, .97), (F - .012, B + .02, 1.01, 1.01)):
            A, B_ = ((a[0] + (f[0] - a[0]) * h, a[1] + (f[1] - a[1]) * h) for h in (h0, h1))
            m.cara([q((A[0] - e.x, A[1] - e.y), c0), q((A[0] + e.x, A[1] + e.y), c0), q((B_[0] + e.x, B_[1] + e.y), c1), q((B_[0] - e.x, B_[1] - e.y), c1)],
                   [uvr("cuerda", .1, .02), uvr("cuerda", .1, .08), uvr("cuerda", .25, .08), uvr("cuerda", .25, .02)], q(f, F * 2) - cen, (.62, .46, .32))


@pieza
def hojas(m):
    """Las dos hojas del portón: ramas tejidas en un marco de palos, la tranca y la faja del color del reino, de cordones de hierba."""
    d, n, L, p = _porton()
    k, R, x0, c = 4 if malla.BAJO else 8, LUZ / 2 + .01, L / 2, .035
    for s in (-1, 1):
        abre = .055                       # quedaron arrimadas: por el medio se ve oscuro
        pts = [(s * .012, 0), (s * .012, HOMBRO + R * .95)] + [(s * R * math.sin(math.pi / 2 * i / k), HOMBRO + R * .95 * math.cos(math.pi / 2 * i / k)) for i in range(1, k + 1)] + [(s * R, 0)]
        q = lambda x, z, e=0.0: p(x0 + x, z, c + abre * (1 - abs(x) / R) + e)
        m.cara([q(x, z) for x, z in pts], [uvr("mimbre", 1.5 + x + s * .5, .02 + (HOMBRO + R - z) * .6) for x, z in pts], n, (1.25, .98, .76))
        for x in (.035, .5 * R, R - .035):
            zt = HOMBRO + math.sqrt(max(0, R * R - x * x)) * .93
            m.tubo(q(s * x, 0, .018), q(s * x, zt, .018), .021, .018, 6, tono=por(PALO, m.r.uniform(.62, .90)), caps=(False, True))
        for z in (.10, HOMBRO + .10):
            m.tubo(q(s * .015, z, .040), q(s * (R - .02), z, .040), .018, .016, 6, tono=por(PALO, m.r.uniform(.62, .90)))
        nu = 4 if malla.BAJO else 14
        g = [m.r.uniform(-.010, .014) for _ in range(nu + 1)]
        m.grilla(lambda i, j: (q(s * (.012 + (R - .02) * i / nu), (.375, .20 + g[i])[j], .050 + (.010 if i % 2 else 0) * (not malla.BAJO)), uvr(CORDONES(), .4 + (s + 1) * .4 + .28 * i / nu, .01 + .16 * j), REINO()), nu, 1, hacia=n)
    m.cara([p(x0 - .06, 0, -.02), p(x0 + .06, 0, -.02), p(x0 + .06, HOMBRO + R, -.02), p(x0 - .06, HOMBRO + R, -.02)], [uvr("hueco", .1, .05)] * 4, n)


@pieza
def craneo(m, c, n, s=.15, cuernos=1.0):
    """Un cráneo de vaca con los cuernos en lira. c = el hueso de la frente; n = para dónde mira."""
    c, n = V(c), V(n).normalized()
    lat = ARRIBA.cross(n).normalized()
    up = n.cross(lat)
    abajo = (-up * .92 + n * .38).normalized()
    fr = abajo.cross(lat)
    fr = fr if fr.dot(n) > 0 else -fr
    cortes = [(-.30, .34, .16), (.0, .42, .24), (.30, .34, .24), (.62, .20, .20), (1.0, .17, .13), (1.10, .06, .03)]
    cortes = cortes if not malla.BAJO else cortes[::2] + cortes[-1:]
    na = 5 if malla.BAJO else 8

    def f(i, j):
        t, a, h = cortes[i]
        b = 2 * math.pi * j / na
        return c + abajo * (t * s) + lat * (a * s * math.cos(b)) + fr * (h * s * math.sin(b)), uvr("lienzo", .03 + .2 * t / 1.2 + .06, .05 + .3 * j / na), por(HUESO, .95 + .2 * math.sin(b))
    m.grilla(f, len(cortes) - 1, na, hacia=lambda x: (V(x) - c) - abajo * (V(x) - c).dot(abajo))
    for sg in (-1, 1):
        if not malla.BAJO:
            o = c + abajo * .16 * s + lat * sg * .30 * s + fr * .20 * s
            m.cara([o + (lat * x + abajo * z) * s for x, z in ((-.075, 0), (0, -.07), (.075, 0), (0, .085))], [uvr("hueco", .1, .05)] * 4, fr + lat * sg * .4)
        h0 = c - abajo * .22 * s + lat * sg * .26 * s
        h1 = h0 + (lat * sg * .72 + up * .34 + fr * .15) * s * cuernos
        h2 = h1 + (lat * sg * .26 + up * .74 + fr * .1) * s * cuernos
        h3 = h2 + (-lat * sg * .16 + up * .55) * s * cuernos
        m.tubo(h0, h1, .100 * s, .088 * s, 6, "lienzo", (1.10, 1.0, .84), caps=(False, False))
        m.tubo(h1, h2, .088 * s, .060 * s, 6, "lienzo", (.80, .70, .58), caps=(False, False))
        m.tubo(h2, h3, .060 * s, .010, 6, "lienzo", (.34, .29, .25), caps=(False, False))


@pieza
def trofeos(m):
    """Los cráneos de las vacas sacrificadas, sobre el portón y en los troncos del frente."""
    d, n, L, p = _porton()
    craneo(m, p(L / 2, HOMBRO + LUZ / 2 + .17, .190), n + ARRIBA * .30, .150)
    for a in (252,):
        k = dir_(a)
        craneo(m, k * (radio(a) + .10) + ARRIBA * (alto_cerco(a) + .02), k + ARRIBA * .25, .120, .9)


# ---------- las armas y los escudos ----------
IKLWA = [(.0, .20), (.03, .42), (.09, .80), (.18, .97), (.30, 1.0), (.46, .95), (.64, .80), (.82, .50), (.93, .23), (1.0, .0)]      # ancha hasta casi la punta: es para clavar de cerca
ASSEGAI = [(.0, .20), (.06, .45), (.18, .86), (.32, 1.0), (.50, .84), (.70, .50), (.88, .18), (1.0, .0)]


@pieza
def hoja(m, base, eje, frente, largo, ancho, perf, tono=1.06):
    """Hoja de hierro forjado, con el nervio al medio y los filos claros."""
    base, eje = V(base), V(eje).normalized()
    a = V(frente) - eje * eje.dot(V(frente))
    a.normalize()
    n = eje.cross(a)
    perf = perf[::2] + ([perf[-1]] if len(perf) % 2 == 0 else []) if malla.BAJO else perf
    vm, esp, lu = REG["acero"][3] / PX / 2, ancho * .13, min(largo, 1.10) * .5      # las marcas de la forja, estiradas a lo largo
    u0 = m.r.uniform(0, 1.13 - lu)
    for (f0, w0), (f1, w1) in zip(perf, perf[1:]):
        for sa in (-1, 1):
            for sn in (-1, 1):
                g = m.r.uniform(.95, 1.05)
                e0, e1 = esp * (w0 * .6 + .4) * (1 - f0 ** 5), esp * (w1 * .6 + .4) * (1 - f1 ** 5)
                q = [base + eje * largo * f0 + n * sn * e0, base + eje * largo * f0 + a * sa * w0 * ancho / 2, base + eje * largo * f1 + a * sa * w1 * ancho / 2, base + eje * largo * f1 + n * sn * e1]
                uv = [uvr("acero", u0 + lu * f0, vm), uvr("acero", u0 + lu * f0, vm + sa * vm * .95 * w0), uvr("acero", u0 + lu * f1, vm + sa * vm * .95 * w1), uvr("acero", u0 + lu * f1, vm)]
                c = [(tono * .88 * g,) * 3, (tono * 1.16 * g,) * 3, (tono * 1.16 * g,) * 3, (tono * .88 * g,) * 3]
                k = 3 if w1 == 0 else 4
                m.cara(q[:k], uv[:k], n * sn + a * sa * .5, c[:k])


@pieza
def lanza(m, p, tipo, alto, largo, ancho, inclina, giro):
    """iklwa: asta corta y gruesa y hoja enorme. assegai: asta larga, un hierro finito y la hoja en la punta. El cuello va forrado en cuero crudo."""
    p = V(p)
    top = p + V((*inclina, 1)) * alto
    eje = (top - p).normalized()
    frente = V((math.cos(giro), math.sin(giro), 0))
    r = .050 if tipo == "iklwa" else .040
    m.tubo(p - eje * .03, top, r * 1.10, r * .86, 8, tono=por(OSCURO, m.r.uniform(1.1, 1.5)), segs=2, combado=.012, caps=(False, False))
    m.tubo(top - eje * .26, top + eje * .03, r * 1.22, r * 1.10, 8, "cuerda", (.92, .74, .52), segs=1, caps=(False, True))
    m.torno(top - eje * .30, [(r * 1.0, 0), (r * 1.55, .030), (r * 1.70, .075), (r * 1.1, .110)], 8, "lienzo", (1.12, 1.02, .86), giro=eje.to_track_quat('Z', 'Y').to_matrix())
    if tipo == "iklwa":
        m.tubo(top, top + eje * .10, r * .62, r * .50, 6, "hierro", 1.35, caps=(False, False))
        hoja(m, top + eje * .06, eje, frente, largo, ancho, IKLWA)
    else:
        cuello = largo * .55
        m.tubo(top, top + eje * cuello, r * .55, r * .38, 6, "hierro", 1.45, caps=(False, False))
        hoja(m, top + eje * (cuello - .02), eje, frente, largo * .75, ancho, ASSEGAI)


@pieza
def iwisa(m, p, alto, bola, inclina):
    """La maza: un palo con la bola tallada en la misma madera, lustrada de sebo, y vueltas de alambre en el cuello."""
    p = V(p)
    top = p + V((*inclina, 1)) * alto
    eje = (top - p).normalized()
    g = eje.to_track_quat('Z', 'Y').to_matrix()
    m.tubo(p - eje * .03, top, .050, .040, 8, tono=por(OSCURO, 1.25), segs=2, combado=.012, caps=(False, False))
    perf = [(.040, -.01), (.60 * bola, bola * .22), (.92 * bola, bola * .62), (bola, bola * 1.0), (.92 * bola, bola * 1.40), (.60 * bola, bola * 1.76), (.001, bola * 1.90)]
    na, u0, sem = 8 if malla.BAJO else 14, m.r.uniform(.05, .3), m.r.uniform(0, 50)
    bx = (V((0, 1, 0)) - eje * eje.y).normalized()         # la costura, para el norte
    by = eje.cross(bx)

    def f(i, j):                          # tallada a cuchillo: apenas facetada, y lustrada
        a, (q, z) = 2 * math.pi * i / na, perf[j]
        k = 1 + .035 * ruido((math.cos(a) * 2, math.sin(a) * 2, z * 9), 1.0, sem)
        return top + (bx * math.cos(a) + by * math.sin(a)) * q * k + eje * z, uvr("olla", u0 + .06 * a, .19 + .08 * j / 6), por((2.3, 1.18, .74), 1 + .25 * ruido((math.cos(a) * 1.5, math.sin(a) * 1.5, z * 14), 1.0, sem + 3))
    cen = top + eje * bola
    m.grilla(f, na, 6, hacia=lambda x: V(x) - cen)
    for k in range(3):
        m.torno(top - eje * (.13 + .05 * k), [(.041, 0), (.056, .008), (.056, .022), (.041, .030)], 8, "acero", (1.15, .95, .62), giro=g)


# (cuál, grados, alto del asta, largo del hierro, ancho, cuánto se inclina al este y al norte por casillero de alto, giro de la hoja): en abanico, que ninguna tape a otra
ARMAS = [("assegai", 202, 1.28, .60, .20, -.06, .0, .2), ("iklwa", 186, 1.72, .98, .30, -.105, .0, .0), ("assegai", 175, 2.30, .66, .21, -.085, .0, -.2), ("iwisa", 164, 1.98, .165, 0, -.005, .0, 0),
         ("iklwa", 153, 2.42, 1.06, .32, -.045, .02, .1), ("assegai", 143, 2.62, .66, .21, .015, .02, .1), ("iwisa", 133, 2.10, .150, 0, .035, .0, 0)]


@pieza
def armas(m):
    """Lo que más se recuerda del fuerte original: el manojo de armas gigantes del oeste, más altas que todo, atadas con varas al cerco."""
    pies = []
    for cual, a, h, largo, ancho, ix, iy, g in ARMAS:
        d = dir_(a)
        p = d * (radio(a) + .235)
        if cual == "iwisa":
            iwisa(m, p, h, largo, (ix, iy))
        else:
            lanza(m, p, cual, h, largo, ancho, (ix, iy), g)
        pies.append((p, V((ix, iy, 1))))
        for k in range(1):
            q = p + dir_(a + m.r.uniform(-50, 50)) * .080
            m.roca(q + ARRIBA * .006, m.r.uniform(.030, .045), .8, m.r.uniform(.55, .85))
    for z in (.66, 1.22):
        for (p, e), (q, f) in zip(pies, pies[1:]):
            u, v = p + e * z, q + f * z
            n = V((u.x + v.x, u.y + v.y, 0)).normalized() * .055
            s = (v - u) * .10
            m.tubo(u + n - s + ARRIBA * m.r.uniform(-.02, .02), v + n + s + ARRIBA * m.r.uniform(-.02, .02), .024, .021, 6, tono=por(PALO, m.r.uniform(.7, 1.0)))
        for p, e in pies:
            vueltas(m, p + e * z, e, .060, 3)


@pieza
def flecos_del_reino(m):
    """La franja del color del reino que en el dibujo original corre al pie de las armas: acá, polleras de cordones de hierba teñida colgadas de una vara."""
    an = (184, 198, 212, 226)
    z = .575
    for a, b in zip(an, an[1:]):
        p, q = (dir_(x) * (radio(x) + .315) for x in (a, b))
        n, e = (p + q).normalized(), (q - p).normalized()
        L = (q - p).length
        m.tubo(p - e * .03 + ARRIBA * z, q + e * .03 + ARRIBA * z, .017, .015, 6, tono=por(PALO, .9))
        nu = 6 if malla.BAJO else 22
        u0 = m.r.uniform(.05, 2.2)
        g = [m.r.uniform(-.035, .030) for _ in range(nu + 1)]
        w = [m.r.uniform(-.008, .012) for _ in range(nu + 1)]
        nv = 1 if malla.BAJO else 3
        m.grilla(lambda i, j: (p + e * (L * i / nu) + n * (.016 + w[i] * j / nv + .020 * j / nv) + ARRIBA * (z - (.37 + g[i]) * j / nv), uvr(CORDONES(), u0 + L * i / nu, .01 + .25 * j / nv), REINO(.94 - .15 * j / nv)), nu, nv, hacia=n)


@pieza
def isihlangu(m, p, n, alto, ancho, ladea=0.0, reg="piel", tono=CUERO, tiras=9, chico=False, girado=False):
    """El escudo de guerra: un cuero entero en óvalo de punta a punta, con dos hileras de tiras pasadas por tajos, que son las del color del reino, y el palo
    por atrás, con su cola de gineta. p = dónde apoya la punta; n = para dónde mira."""
    p, n = V(p), V(n).normalized()
    lat = ARRIBA.cross(n).normalized()
    eje = n.cross(lat).normalized()
    eje, lat = eje * math.cos(ladea) + lat * math.sin(ladea), lat * math.cos(ladea) - eje * math.sin(ladea)
    nu, nv = ((5, 2) if malla.BAJO else (8, 4)) if chico else (9, 4) if malla.BAJO else (26, 8)
    lw, lh = REG[reg][2] / PX, REG[reg][3] / PX
    es = min(1.0, (lw - .04) / alto)
    u0, v0 = m.r.uniform(.015, max(.016, lw - alto * es - .02)), lh / 2 + m.r.uniform(-1, 1) * max(0, lh / 2 - ancho / 2 - .02)
    f1 = m.r.uniform(0, 6)
    media = lambda t: ancho / 2 * max(.0, math.sin(math.pi * min(1, max(0, .012 + .976 * t)))) ** .74

    def en(t, q, e=0.0):
        w = media(t)
        alabeo = 0 if chico else .010 * math.sin(t * 9 + f1 + q) * abs(q) ** 3
        return p + eje * (alto * t) + lat * (w * q) + n * (ancho * .16 * (1 - q * q) * math.sin(math.pi * t) ** .6 + alabeo + e)

    def f(i, j):
        t, q = i / nu, 2 * j / nv - 1
        if reg == "adarga":
            uv = uvr("adarga", .015 + (lw - .03) * t, lh / 2 + (lh / 2 - .015) * q * (media(t) / (ancho / 2)))
        else:
            uv = uvr(reg, u0 + alto * es * t, v0 + media(t) * q)
        return en(t, q), uv, por(tono, 1.05 - .30 * abs(q) ** 4)
    m.grilla(f, nu, nv, hacia=n)
    e = .010 if chico else .020
    k2 = 1 if chico else nv          # el revés
    m.grilla(lambda i, j: (en(i / nu, 2 * j / k2 - 1, -e), uvr("piel", .1 + .8 * i / nu, .1 + .3 * j / k2), (.60, .50, .41)), nu, k2, hacia=-n)
    if not chico:                         # el canto del cuero, doblado y cosido
        for s in (-1, 1):
            m.grilla(lambda i, j: (en(i / nu, s, -e * j) + lat * s * (.006 if j == 0 else 0), uvr("piel", .05 + .8 * i / nu, .03 + .02 * j), (.55, .42, .33)), nu, 1, hacia=lat * s)
        if not malla.BAJO:
            for i in range(1, 25):
                for s in (-1, 1):
                    a, b = en(i / 25, s * .90, .003), en((i + .35) / 25, s * .985, .004)
                    m.cara([a, a + eje * .016, b + eje * .016, b], [uvr("cuerda", .1, .02), uvr("cuerda", .1, .05), uvr("cuerda", .16, .05), uvr("cuerda", .16, .02)], n, (.80, .62, .44))
    if reg != "adarga":                   # en ésa ya están pintadas
        k = tiras if not (chico and malla.BAJO) else 5
        for s in (-1, 1):
            for i in range(k):
                t = .15 + .70 * (i + .5) / k
                h = .70 / k * (.33 if chico else .40)      # las del gigante, más anchas: son lo que de lejos dice de quién es
                x0, x1 = ancho * .075, ancho * .075 + ancho * (.185 if chico else .235)
                w = media(t)
                q = [(t - h, s * x0 / w), (t - h, s * x1 / w), (t + h, s * x1 / w), (t + h, s * x0 / w)]
                g = m.r.uniform(.92, 1.12)
                ee = .006 if chico else .016
                cara = [en(a, b, ee) for a, b in q]
                m.cara(cara, [uvr("manto", .3 + a * alto, .2 + .3 * b) for a, b in q], n, (g, g, g))
                if not chico and not malla.BAJO:
                    base = [en(a, b, -.002) for a, b in q]
                    for j in range(4):
                        a, b, c, d_ = cara[j], cara[(j + 1) % 4], base[(j + 1) % 4], base[j]
                        m.cara([a, b, c, d_], [uvr("manto", .3, .2), uvr("manto", .36, .2), uvr("manto", .36, .22), uvr("manto", .3, .22)], (a + b) / 2 - (cara[0] + cara[2]) / 2, (g * .72,) * 3)
    r = .009 if chico else .024
    a, b = en(0, 0, -e - r * .6) - eje * (.03 if chico else .06), en(1, 0, -e - r * .6) + eje * (.07 if chico else .13)
    m.tubo(a, b, r, r * .85, 5 if chico else 8, tono=por(OSCURO, 1.3))
    q = eje.to_track_quat('Z', 'Y').to_matrix()
    if chico and malla.BAJO:
        return
    if chico:
        m.torno(b - eje * .045, [(.009, 0), (.022, .018), (.019, .042), (.003, .068)], 6, "lienzo", (1.0, .86, .64), giro=q)
    else:
        for i, c in enumerate(((1.15, 1.0, .78), (.42, .34, .27), (1.15, 1.0, .78), (.42, .34, .27))):
            s = 1 - .13 * i
            m.torno(b - eje * (.10 - .070 * i), [(.028 * s, 0), (.062 * s, .022), (.058 * s, .060), (.034 * s, .085)], 9, "hierba", c, giro=q)
        m.torno(b + eje * .175, [(.036, 0), (.020, .05), (.001, .10)], 8, "hierba", (1.15, 1.0, .78), giro=q)


@pieza
def escudo_gigante(m):
    """Apoyado contra el pilar y el cerco, a la derecha del portón, en el mismo lugar que el del fuerte original."""
    isihlangu(m, (1.36, -.90, .00), (.26, -.90, .34), 1.26, .66, -.06, "piel", (1.22, 1.17, 1.06), 8)


@pieza
def escudos_guardia(m):
    """Los de los dos que cuidan la puerta, colgados del cerco, con sus iklwas cruzadas."""
    for a, reg, l in ((236, "pinta", .10), (262, "piel", -.08)):
        d = dir_(a)
        isihlangu(m, d * (radio(a) + .245) + ARRIBA * .07, d + ARRIBA * .18, .46, .225, l, reg, tiras=6, chico=True)


# ---------- lo que se usa ----------
@pieza
def patio(m):
    """El fuego del patio con su olla, las de la cerveza y un haz de lanzas. Devuelve de dónde sale el humo."""
    f = V((.30, -.40, .02))
    for k in range(3):
        a = 2.0944 * k + .4
        m.roca(f + V((math.cos(a) * .062, math.sin(a) * .062, .012)), .032, .9, .55)
    if not malla.BAJO:
        for k in range(5):
            a = 1.2566 * k
            m.tubo(f + V((math.cos(a) * .15, math.sin(a) * .15, .010)), f + V((math.cos(a) * .03, math.sin(a) * .03, .016)), .012, .009, 5, tono=(.55, .42, .34))
    Z.vasija(m, f + ARRIBA * .034, .080, "imbiza")
    if not malla.BAJO:
        Z.vasija(m, (.20, -.13, .02), .055, "ukhamba", 1.0, True)
        Z.vasija(m, (.10, -.17, .02), .045)
    Z.cesto(m, (.98, -.22, .02), .085, 1.5)
    c = V((.72, -.42, .02))               # el haz de lanzas
    for k in range(5):
        a = 1.2566 * k + .3
        q = c + dir_(math.degrees(a)) * .075
        t = c - dir_(math.degrees(a)) * .035 + ARRIBA * .50
        e = (t - q).normalized()
        m.tubo(q, t, .009, .008, 5, tono=por(OSCURO, 1.5))
        if not malla.BAJO:
            hoja(m, t, e, (1, 0, 0), .10, .035, [(.0, .25), (.35, 1.0), (1.0, .0)])
    return f + ARRIBA * .24


@pieza
def afuera(m):
    """Lo de afuera: el arreglo del cerco a medio hacer (troncos nuevos, el tocón y las astillas), un cuero secándose, las ollas junto a la puerta y la estera."""
    c = V((-1.16, -1.20, 0))
    e, l = V((.80, -.52, 0)).normalized(), V((.52, .80, 0)).normalized()
    for i, (x, z, s) in enumerate(((-.085, .042, .0), (.0, .040, .03), (.085, .042, -.02), (-.04, .110, .01), (.045, .108, -.03))):
        a = c + l * x + ARRIBA * z + e * s
        palo_claro(m, a - e * .26, a + e * .24, .044, .038, por(NUEVO, m.r.uniform(.80, 1.02)), .085, 7, 1)
    ob.tocon(m, (-.72, -1.40, 0), .052)
    for _ in range(2 if malla.BAJO else 7):
        a, r = m.r.uniform(0, 6.28), m.r.uniform(.08, .15)
        q = V((-.72 + r * math.cos(a), -1.40 + r * math.sin(a), .010))
        k = V((math.cos(a * 3), math.sin(a * 3), 0)) * .030
        m.viga(q - k, q + k, .026, .014, bisel=0, tono=(1.9, 1.6, 1.1))
    Z.vasija(m, (-.10, -1.50, 0), .066, "imbiza")
    Z.vasija(m, (-.24, -1.53, 0), .050, "ukhamba", 1.0, True)
    Z.cesto(m, (-.36, -1.46, 0), .066, 1.4)
    d, n, L, p = _porton()                # lajas hundidas en el barro, donde pisan todos
    for x, c_, w_, g in ((.30, .27, .15, .3), (.52, .33, .17, -.2), (.42, .47, .14, .5), (.70, .45, .12, .1), (.58, .60, .11, -.4)):
        e = d * math.cos(g) + n * math.sin(g)
        m.laja(p(x, .002, c_), e, ARRIBA.cross(e), ARRIBA, w_, w_ * .74, .010, por((.60, .50, .41), m.r.uniform(.85, 1.1)), tosca=.35)


@pieza
def antorcha(m, p, n):
    """Un atado de hierba con sebo en la punta de un palo; la llama y la luz las pone Godot. Devuelve la punta."""
    p, n = V(p), V(n).normalized()
    b = p + n * .10 + ARRIBA * .20
    m.tubo(p, b, .012, .012, 5, tono=por(OSCURO, 1.2))
    e = (b - p).normalized()
    m.torno(b - e * .03, [(.012, 0), (.030, .03), (.034, .075), (.020, .10)], 7, "hierba", (.62, .46, .32), giro=e.to_track_quat('Z', 'Y').to_matrix())
    return b + e * .055


# ---------- armarlo ----------
LUGARES = {}


def armar():
    m = Malla(5101)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    troncos(m); van("troncos")
    espinar(m); van("espinos")
    ataduras(m)
    pie_del_cerco(m)
    piso(m); van("ataduras, pie y piso")
    torre(m); van("torre")
    cueros_torre(m)
    plataforma(m)
    subida(m); van("cueros, plataforma y escalera")
    pie_asta = choza_del_mirador(m); van("choza del mirador")
    escudos_del_mirador(m); van("sus escudos")
    tela = asta(m, pie_asta)
    casa_grande(m); van("casa grande")
    casa_guardia(m); van("casa de la guardia")
    corral(m); van("corral")
    pilares(m)
    arco(m)
    hojas(m); van("portón")
    trofeos(m); van("cráneos")
    armas(m); van("armas")
    flecos_del_reino(m); van("flecos")
    escudo_gigante(m)
    escudos_guardia(m); van("escudos")
    humo = patio(m)
    afuera(m); van("patio y afuera")
    d, n, L, p = _porton()
    puntas = [antorcha(m, p(x, z, .13), n) for x, z in ((.015, .56), (L - .015, .66))]
    for q in puntas:                      # el hollín de las antorchas en el barro, y las salpicaduras de cada lluvia al pie
        m.mancha(q - n * .10 + ARRIBA * .10, "hollin", .15, 0, .8)
    for x in (.015, L - .015):
        m.mancha(p(x, .02, .10), "barro", .20, 0, .9)
    van("antorchas")
    print("  " + ", ".join(cuenta), flush=True)
    sueltas = {}
    for i, (n, f) in enumerate((("sano_techo", techo_sano), ("dano1_techo", techo_quemado), ("dano2_cerco", cerco_roto))):
        sueltas[n] = Malla(5110 + i)
        f(sueltas[n])
        print(f"  {n} {sueltas[n].tris}", flush=True)
    todas = {"fuerte": m, **sueltas}
    for q in todas.values():              # torcidas igual, para que sigan calzando
        q.deformar(.012, 1.5, 11, .5)
    ve = {"fuerte": ["sano_techo"], "sano_techo": ["fuerte"], "dano1_techo": ["fuerte"], "dano2_cerco": ["fuerte"]}
    for n, q in todas.items():
        q.hornear(32, sem=11, otras=[todas[x] for x in ve[n]])
    LUGARES.update({"Antorcha1": puntas[0], "Antorcha2": puntas[1], "Fogon": humo, "tela": tela})
    return todas


def bandera():
    ob.bandera(l=.98, h=.40, reg="insignia").objeto("bandera", "normando_viento").location = LUGARES["tela"] + V((.014, 0, -.20))


if __name__ == "__main__":
    import fuerte_obra
    # la bandera cae con su palo; las llamas se apagan apenas se mueve lo suyo
    fuerte_obra.PRENDIDOS = lambda: {"bandera": (LUGARES["tela"] + ARRIBA * .07, True), **{n: (LUGARES[n], False) for n in ("Antorcha1", "Antorcha2", "Fogon")}}
    obras = taller.con_obra({"fuerte": fuerte_obra}, sys.modules[__name__], Z, K, O, ob)
    taller.sacar("zulu_fuerte", armar, (1024, 1024), 11, extras=bandera, salida=etnia.carpeta(D), obras=obras)
    taller.anotar("edificios/edificio5_etnia10.tscn", {k: v for k, v in LUGARES.items() if k != "tela"})
