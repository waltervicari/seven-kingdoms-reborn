"""El fuerte japonés de 3x3: un castillo chico de los samuráis, hecho con las partes de su sede y del siglo XVI.

Se reconoce como fuerte por lo mismo que los otros nueve: el recinto cerrado con su portón al sur, el cuerpo alto, las armas gigantes atadas al muro del
oeste, más altas que todo, y el escudo enorme al lado del portón. Lo demás es de su sede y de su época:
  el recinto     un pie de piedra calzada en seco, que se abre hacia abajo como un abanico (musha-gaeshi), y encima un muro blanco bajo, con tejadillo gris
                 y troneras redondas, cuadradas y en triángulo. El patio está a la altura de la piedra: desde arriba se lo ve entero
  la torre       tres techos cada vez más chicos sobre su propio pie, que es la esquina del recinto; tablas negras abajo y cal arriba, y al frente el gran
                 hastial blanco de la sede (I_FIRM.RES), con la escalera del color del reino, los aros en la piedra y la soga gruesa con sus tiras
  la puerta      dos macizos de piedra y, a caballo, un cuerpo blanco con techo (yagura-mon); abajo, las hojas de tablones con herrajes
  las armas      dos naginatas, dos yaris en cruz y uno derecho, un tachi con su puño trenzado y una maza de hierro con tachas (kanabo)
  el escudo      un tate: tablas paradas con la flor de ciruelo de su bandera y un puntal atrás
El color del reino va en telas y pintura: el puesto del general (la sombrilla, la alfombra y las cortinas de campaña), las banderas largas, los paños del
muro, la baranda de arriba, la escalera, los aros y el escudo.

Todo se arma derecho, frente al sur, y el conjunto se gira GIRO grados: se ven el frente y el muro de las armas. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import random
import sys
from contextlib import contextmanager

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import malla  # noqa: E402
import mapa  # noqa: E402
import objetos as ob  # noqa: E402
import obra as O  # noqa: E402
import partes as J  # noqa: E402
import taller  # noqa: E402
import viviendas as W  # noqa: E402
from atlas import PX, REG  # noqa: E402
from malla import ARRIBA, Malla, V, alto_reg, pieza, por, ruido, terna, uvr  # noqa: E402
from mathutils import Matrix  # noqa: E402
from partes import CENIZA, TOSTADA, mad, puesto  # noqa: E402

J.TRAMOS, J.CARAS, J.PANO = 3, 3, .22         # son muchos techos: de cerca, cada tapa con menos caras que las de las casas
J.FALTAN = 7
GIRO = 14
MURO, TALUD, PIE = 1.14, .13, .37             # medio lado por afuera, arriba de la piedra; cuánto se abre abajo; y su alto
PATIO, ALERO = .30, .655                      # el piso de adentro, y el alero del muro blanco
PUERTA, MEDIO_P, PISO_P = (.30, -.985), .30, .70      # el centro de la puerta, media luz y el piso del cuerpo de arriba
TORRE, PIE_T = (.55, .565), .80               # el centro de la torre y el alto de su pie
T0 = (-.05, -.02)                             # la esquina de adentro del pie de la torre: la otra es la del recinto
CIPRES = (.82, .72, .62)                      # la madera a la intemperie: vieja y gris, menos dorada que la de las casas
AHUMADA = (.44, .37, .33)                     # las tablas de afuera, quemadas y negras
BLANCO = (1.96, 1.90, 1.76)
TEJA = (.60, .605, .63)                       # más oscura que la de las casas: lo claro son la cal y los caballetes
TINTA = (.24, .25, .29)                       # hierro negro de los herrajes, sobre «chapa» y «hierro»
BRONCE = (.42, .40, .52)                      # viejo, pardo: la franja es muy amarilla
AZUL = (.22, .46, .88)                        # la soga gruesa de la sede
CARBON = (.26, .22, .20)
X, Y = V((1, 0, 0)), V((0, 1, 0))


def base(o, d):
    """p(a lo largo, alto, afuera) sobre una pared que arranca en o y corre hacia d."""
    o, d = V(o), V(d)
    n = d.cross(ARRIBA)
    return n, lambda a, b, c=0.0: o + d * a + ARRIBA * b + n * c


def cerca(si, no):
    return no if malla.BAJO else si


def suerte(*donde):
    """Azar de 0 a 1 que sale del lugar: lo roto es lo mismo de cerca y de lejos."""
    return random.Random(" ".join(f"{q:.2f}" for q in donde)).random()


@contextmanager
def tramos(n):
    """Los techos que se arman adentro, con menos cortes de alero a cumbrera."""
    antes, J.TRAMOS = J.TRAMOS, n
    try:
        yield
    finally:
        J.TRAMOS = antes


def soga(m, p, r, eje=ARRIBA):
    """Dos vueltas de soga, en una sola pieza."""
    m.torno(V(p), cerca([(r, 0), (r + .012, .010), (r + .012, .026), (r, .036)], [(r, 0), (r + .014, .018), (r, .036)]), cerca(7, 5), "cuerda", m.r.uniform(.85, 1.1), giro=V(eje).to_track_quat("Z", "Y").to_matrix())


def vara(m, a, b, r=.012, tono=(1.35, 1.12, .72)):
    m.tubo(a, b, r, r * .85, 6, tono=tono, caps=(False, False))


# ---------- la piedra ----------
def granito(f, z):
    """Piedra de río y de cantera, mezcladas: gris, parda y alguna oscura. Clara, y más el pie: si no, a la distancia de juego se pierde contra la tierra."""
    if f == z == .5:                           # el relleno de las juntas: del color de la piedra, que si no parecen agujeros
        return 1.25, 1.12, .98
    q = ruido((f * 41.3, z * 7.7, 0), 1.0, 5)
    t = (.98, .91, .81) if q < -.12 else (.88, .83, .77) if q < .10 else (1.06, .96, .80) if q < .28 else (.78, .75, .72)
    return por(t, .96 + .10 * min(1, z / .6))


@pieza
def ishigaki(m, o, d, L, alto, hiladas, talud=TALUD, z=0.0, ancho=(.17, .36), borde=.14):
    """Un paño del pie de piedra: bloques calzados en seco, la pared que se abre abajo y el canto de arriba."""
    n, p = base(o, d)
    with puesto(m, z=z):
        m.muro_piedra([p(0, 0), p(L, 0)], [n, n], alto - z, hiladas, ancho, .034, talud, granito, tosca=1.0, partir=.16)
    if borde:
        m.cara([p(0, alto - .001, .036), p(L, alto - .001, .036), p(L, alto - .004, -borde), p(0, alto - .004, -borde)], [uvr("roca", .2 + a, .1 + b) for a, b in ((0, 0), (L, 0), (L, borde), (0, borde))], ARRIBA, (.72, .66, .58))


@pieza
def esquina(m, x, y, sx, sy, alto, n, talud=TALUD, z=0.0, k=1.0):
    """Las piedras de la esquina, largas y cortas trabadas (sangi-zumi): lo mejor cortado de todo el pie."""
    for i in range(n):
        a, b = ((.30, .16) if i % 2 else (.16, .30))
        h = (alto - z) / n
        f = (i + .5) / n
        s = talud * (1 - f) ** 1.4 + .026
        desde = len(m.P)
        m.bloque((x + sx * (s - a * k) / 2, y + sy * (s - b * k) / 2, z + h * (i + .5)), (a * k + s, b * k + s, h * .965), "roca", .016, m.r.uniform(-.015, .015), jit=.005, tono=por((1.04, .96, .84), m.r.uniform(.86, 1.10) * (.94 + .08 * f)), sin=("z-",))
        giro, zm = m.M.to_3x3(), z + h * (i + .5)
        for q in range(desde, len(m.P)):       # la cara de cada piedra sigue la curva del paño
            c = talud * (max(0, 1 - (m.P[q].z - z) / (alto - z)) ** 1.4 - max(0, 1 - (zm - z) / (alto - z)) ** 1.4)
            m.P[q] = m.P[q] + giro @ V((sx * c, sy * c, 0))


# ---------- el muro blanco ----------
@pieza
def tejadillo(m, o, d, L, z, medio=.088, sube=.080, tono=(.66, .665, .69), falta=.07, tapado=1.0):
    """Dos aguas de teja a lo largo de un muro. o = la línea del medio. Faltan algunas tapas, y alguna se corrió."""
    n, p = base(o, d)
    esp = .018
    for sg in (1, -1):
        q = lambda a, t, e=0.0: p(a, z + sube * (1 - t) + e, sg * medio * t)
        fuera = (n * sg * sube + ARRIBA * medio).normalized()
        nu, u = max(1, round(L / cerca(.55, 1.4))), m.r.randrange(J.COLUMNAS) * J.PASO
        m.grilla(lambda i, j: (q(L * i / nu, j, esp), uvr("kawara", u + L * i / nu, .02 + .118 * j), por(tono, .96 + .10 * ruido((L * i / nu, sg, o[0]), 2.2, 4))), nu, 1, hacia=fuera)
        m.cara([q(0, 1, esp), q(L, 1, esp), q(L, 1, -.012), q(0, 1, -.012)], [uvr("tapa", .2 + a, b) for a, b in ((0, .01), (L, .01), (L, .05), (0, .05))], n * sg, por(tono, .85))
        if not malla.BAJO:
            m.cara([q(0, 1, -.012), q(L, 1, -.012), q(L, .3, -.012 - sube * .5), q(0, .3, -.012 - sube * .5)], [uvr("piso", .2 + a, b) for a, b in ((0, .02), (L, .02), (L, .07), (0, .07))], n * sg - ARRIBA, por(TOSTADA, .6))
        k, r = max(1, round(L / J.PASO)), J.PASO * .22
        for i in range(k):
            a = L * (i + .5) / k
            s = suerte(o[0] * 7 + a, o[1] * 5, sg)
            if s < falta or (malla.BAJO and (i % 2 or (sg < 0 and tapado > .5))):
                continue
            rr, corre, g = r * cerca(1, 1.35), (.10 if s > .94 else 0), m.r.uniform(.88, 1.14)
            cc, uk = cerca(3, 2), m.r.uniform(0, 4)
            m.grilla(lambda e, j: (q(a + math.cos(math.pi * j / cc) * rr, .10 + .92 * e + corre, esp - .004) + fuera * (math.sin(math.pi * j / cc) * rr * 1.1), uvr("tapa", uk + .13 * e, .008 + .10 * j / cc), por(tono, g * (.98 + .32 * math.sin(math.pi * j / cc)))), 1, cc, hacia=fuera)
            if not malla.BAJO:
                c = q(a, 1.02 + corre, esp + r * .25) + n * sg * .003
                m.cara([c + V(d) * (math.cos(t) * r * 1.25) + ARRIBA * (math.sin(t) * r * 1.25) for t in (.52, 1.57, 2.62, 3.67, 4.71, 5.76)], [uvr("disco", .0714 + math.cos(t) * .062, .0714 - math.sin(t) * .062) for t in (.52, 1.57, 2.62, 3.67, 4.71, 5.76)], n * sg, por(tono, 1.3 * g))
    w = cerca(6, 1)
    J.lomo(m, [p(L * i / w, z + sube + .012 + .005 * ruido((L * i / w, 0, o[1]), 3, 2)) for i in range(w + 1)], .027, tono)


@pieza
def tronera(m, p, n, x, z, forma, r=.036):
    """Redonda, cuadrada o en triángulo, con su marco de madera: por ahí salían las flechas y los tiros."""
    k = {"o": cerca(9, 6), "c": 4, "t": 3}[forma]
    f = {"o": 0, "c": math.pi / 4, "t": math.pi / 2}[forma]
    e = r * {"o": 1.0, "c": 1.12, "t": 1.30}[forma]
    q = lambda s, c: [p(x + math.cos(f + 2 * math.pi * i / k) * s, z + math.sin(f + 2 * math.pi * i / k) * s, c) for i in range(k)]
    a, b = q(e, .004), q(e * 1.36, .010)
    m.cara(a, [uvr("hueco", .1, .05)] * k, n)
    if not malla.BAJO:
        for i in range(k):
            j = (i + 1) % k
            m.cara([b[i], b[j], a[j], a[i]], [uvr("cepillada", .1 + .05 * i, g) for g in (.02, .05, .05, .02)], n, por(CIPRES, .75))
    m.mancha(p(x, z - e * .6, .01), "chorro", .035, .20, .9)


@pieza
def muro(m, o, d, L, sem, formas="", caido=None, z0=PIE, postes=True):
    """Un paño del muro blanco: barro encalado sobre cañas, con sus troneras, los puntales de adentro y el tejadillo. caido = (desde, hasta): el tramo que
    va en otra malla."""
    n, p = base(o, d)
    G, H, c = .085, ALERO - z0, -.040
    tramos = [(0, L)] if caido is None else [q for q in ((0, caido[0]), (caido[1], L)) if q[1] - q[0] > .02]
    for a, b in tramos:
        nu, nv, u = max(1, round((b - a) / cerca(.17, .6))), cerca(3, 1), m.r.uniform(0, 4.5 - L)

        def f(i, j):
            x, t = a + (b - a) * i / nu, j / nv
            e = .007 * ruido((x * 3, t * 2, sem), 1, 3) * (0 < j < nv)
            return p(x, z0 - .01 + (H + .03) * t, c + e), uvr("revoque", u + x, .02 + .30 * (1 - t)), por(BLANCO, .90 + .10 * t)
        m.grilla(f, nu, nv, hacia=n)
        m.cara([p(b, PATIO, c - G), p(a, PATIO, c - G), p(a, ALERO + .02, c - G), p(b, ALERO + .02, c - G)], [uvr("revoque", u + x, y) for x, y in ((b, .38), (a, .38), (a, .02), (b, .02))], -n, por(BLANCO, .92))
        m.viga(p(a, z0 + .012, c + .006), p(b, z0 + .012, c + .006), .024, .030, reg="cepillada", tono=por(CIPRES, .72), caps=False, bisel=cerca(.14, 0), oculta=-n)
        tejadillo(m, p(a, 0, c - G / 2), d, b - a, ALERO)
    for i, q in enumerate(formas):
        x = L * (i + .5) / len(formas)
        if q != "-" and not (caido and caido[0] - .04 < x < caido[1] + .04):
            tronera(m, p, n, x, z0 + H * .50, q, .036)
    if postes and not malla.BAJO:              # los puntales que lo sostienen por adentro
        k = max(1, round(L / .36))
        for i in range(k):
            x = L * (i + .5) / k
            m.viga(p(x, PATIO, c - G - .13), p(x, ALERO - .04, c - G - .004), .026, .026, arriba=d, bisel=0, reg="cepillada", tono=mad(m, TOSTADA, .8), caps=False)


# ---------- la puerta ----------
def herraje(m, c, w, h):
    """Una chapa negra clavada, de cara al sur."""
    m.viga(c - X * (w / 2), c + X * (w / 2), .010, h, reg="chapa", tono=por(TINTA, 1.6), bisel=0, caps=False)


@pieza
def macizos(m):
    """Los dos cuerpos de piedra de la puerta."""
    cx, cy = PUERTA
    w, y0, y1 = .25, cy - .215, cy + .215
    for sg in (-1, 1):
        a, b = cx + sg * MEDIO_P, cx + sg * (MEDIO_P + w)
        x0, x1 = min(a, b), max(a, b)
        ishigaki(m, (x0, y0, 0), X, w, PISO_P, 4, .075, ancho=(.13, .24), borde=0)
        ishigaki(m, (cx + sg * MEDIO_P, y0 if sg < 0 else y1, 0), Y * -sg, y1 - y0, PISO_P, 3, .0, ancho=(.20, .30), borde=0)
        ishigaki(m, (b, y0 if sg > 0 else y1, 0), Y * sg, y1 - y0, PISO_P, 3, .060, ancho=(.20, .30), borde=0)
        for q in (-1, 1):                      # las esquinas del frente
            if q == sg or not malla.BAJO:
                esquina(m, x0 if q < 0 else x1, y0, q, -1, PISO_P, cerca(5, 4), .060 if q == sg else .02, k=.62)
        m.cara([V((x, y, PISO_P)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], [uvr("cantera", .1 + e, .1 + f) for e, f in ((0, .3), (.2, .3), (.2, 0), (0, 0))], ARRIBA, terna(.8))


@pieza
def hojas(m):
    """Los dos postes gruesos, el dintel que pasa de largo y las hojas de tablones con herrajes negros; una quedó entornada."""
    cx, cy = PUERTA
    n, p = base((cx, cy - .10, 0), X)
    z0, h = .13, .60
    for sg in (-1, 1):
        m.viga(p(sg * (MEDIO_P - .035), z0 - .03, .0), p(sg * (MEDIO_P - .035), h + .01, .0), .072, .072, arriba=X, reg="viga", tono=por((1.10, .84, .62), m.r.uniform(.9, 1.1)), caps=False)
        for z in (z0 + .03, h - .10):
            herraje(m, p(sg * (MEDIO_P - .035), z, .040), .078, .055)
    m.viga(p(-MEDIO_P - .05, h + .045, .02), p(MEDIO_P + .05, h + .045, .02), .085, .095, reg="viga", tono=(1.15, .88, .66))
    for sg in (-1, 1):
        herraje(m, p(sg * (MEDIO_P - .03), h + .045, .066), .070, .080)
    m.cara([p(-MEDIO_P, 0, -.09), p(MEDIO_P, 0, -.09), p(MEDIO_P, h, -.09), p(-MEDIO_P, h, -.09)], [uvr("hueco", .1, .05)] * 4, n)
    m.cara([p(-MEDIO_P, z0, -.12), p(MEDIO_P, z0, -.12), p(MEDIO_P, z0, .14), p(-MEDIO_P, z0, .14)], [uvr("tablon", a, b) for a, b in ((.1, .1), (.7, .1), (.7, .36), (.1, .36))], ARRIBA, (.62, .54, .46))
    w = MEDIO_P - .072
    for sg, abre in ((-1, .0), (1, .30)):
        o = p(sg * w, z0 + .012, -.010)
        dd = V((-sg * math.cos(abre), math.sin(abre), 0))
        nn = V((-sg * math.sin(abre), -math.cos(abre), 0)) if sg > 0 else V((0, -1, 0))
        nn = nn if nn.y < 0 else -nn
        t, H = cerca(4, 2), h - z0 - .02
        for i in range(t):
            m.tabla(o + dd * (w * (i + .5) / t), o + dd * (w * (i + .5) / t) + ARRIBA * H, w / t - .003, .026, nn, (.86, .66, .50))
        for z in (.09, .25, .40):              # las fajas de hierro, con sus tachas
            m.viga(o + dd * .004 + nn * .016 + ARRIBA * z, o + dd * (w - .006) + nn * .016 + ARRIBA * z, .012, .046, reg="chapa", tono=por(TINTA, 1.5), bisel=0, caps=False)
            for i in range(cerca(4, 0)):
                q = o + dd * (w * (i + .5) / 4) + nn * .022 + ARRIBA * z
                m.torno(q, [(.013, 0), (.010, .007), (.001, .011)], 5, "hierro", por(TINTA, 3.2), giro=Matrix((dd, nn.cross(dd), nn)).transposed())


def cuerpo_blanco(m, w, d, z0, z1, ventanas, cx=0.0, cy=0.0, zocalo=.45, hv=.62):
    """Las paredes de un piso del castillo: abajo tablas quemadas con sus tapajuntas y arriba cal lisa, sin postes a la vista. ventanas = por pared (sur,
    este, norte, oeste), [(dónde, ancho)] en partes del largo y casilleros: barrotes gruesos sobre lo oscuro."""
    zz = z0 + (z1 - z0) * zocalo
    for (o, dr, L), vs in zip(O.lados(w, d, cx, cy), ventanas):
        n, p = base(o, dr)
        k = max(1, math.ceil(L / .29))
        for i in range(k):
            J.placa(m, p, L * i / k, L * (i + 1) / k, z0, zz, "piso", por(AHUMADA, m.r.uniform(.9, 1.1)), .006, parada=True)
        J.placa(m, p, 0, L, zz, z1, "revoque", BLANCO, u=m.r.uniform(0, 4.5 - L))
        m.viga(p(-.012, zz, .008), p(L + .012, zz, .008), .024, .022, reg="cepillada", tono=por(AHUMADA, 1.25), bisel=0, oculta=-n, caps=False)
        if not malla.BAJO:
            for i in range(max(2, round(L / .115)) + 1):       # los tapajuntas
                a = L * i / max(2, round(L / .115))
                m.viga(p(a, z0, .010), p(a, zz, .010), .014, .012, arriba=dr, reg="cepillada", tono=por(AHUMADA, m.r.uniform(.95, 1.35)), bisel=0, caps=False, oculta=-n)
        for f, a in vs:
            x, b0, b1 = L * f, zz + (z1 - zz) * (.5 - hv / 2), zz + (z1 - zz) * (.5 + hv / 2)
            u = m.r.uniform(0, 3.5)
            m.cara([p(x - a / 2, b0, .003), p(x + a / 2, b0, .003), p(x + a / 2, b1, .003), p(x - a / 2, b1, .003)], [uvr("celosia", u + e * 1.3, g) for e, g in ((0, .28), (a, .28), (a, .17), (0, .17))], n, (.95, .90, .86))
            if not malla.BAJO:
                for z, al in ((b0 - .004, .016), (b1 + .004, .014)):
                    m.viga(p(x - a / 2 - .012, z, .008), p(x + a / 2 + .012, z, .008), .020, al, reg="cepillada", tono=por(CIPRES, .85), bisel=0, caps=False, oculta=-n)
            m.mancha(p(x - a * .3, b0, .01), "chorro", .04, .16, .8)
            m.mancha(p(x + a * .4, b0, .01), "chorro", .03, .12, .8)


def yagura_de_la_puerta(m):
    """El cuerpo blanco a caballo de los macizos."""
    cx, cy = PUERTA
    w, d, z0, z1 = 2 * (MEDIO_P + .245), .43, PISO_P, PISO_P + .375
    m.bloque((cx, cy, z0 + .012), (w + .05, d + .05, .040), "cepillada", .008, tono=por(CIPRES, .92))
    cuerpo_blanco(m, w, d, z0 + .03, z1, ([(.18, .17), (.50, .24), (.82, .17)], [(.5, .15)], [(.3, .16), (.7, .16)], [(.5, .15)]), cx, cy, .18, .50)
    with puesto(m, cx, cy), tramos(2):
        J.dos_aguas(m, w / 2 + .080, d / 2 + .085, z1 - .022, z1 + .230, TEJA, (w / 2, d / 2, z1 - .01), sem=31.0, curva=.18, placa=.135, reg="revoque", tono_pared=BLANCO, cabios=False)


# ---------- la torre ----------
E1, E2, E3 = PIE_T + .34, PIE_T + .84, PIE_T + 1.32      # los tres aleros


def shachihoko(m, p, sg):
    """El pez de cabeza de tigre de las dos puntas del techo: la cola para arriba, contra los incendios."""
    pts = [(.0, .0, .034), (.012, .050, .038), (-.004, .095, .029), (-.030, .130, .019), (-.030, .168, .009)]
    q = [V(p) + X * (sg * a) + ARRIBA * b for a, b, _ in pts]
    t = por(CENIZA, 1.65)
    for (a, b, r0), (c, d) in zip(((q[i], q[i + 1], pts[i][2]) for i in range(4)), ((pts[i + 1][2], 0) for i in range(4))):
        m.tubo(a, b, r0, c, 7, reg="tapa", tono=t, caps=(False, False))
    for (a, b), e in (((q[3], q[4]), .052), ((q[1], q[2]), .046)):      # la cola abierta y las aletas
        for s in (-1, 1):
            f = (b - a).normalized()
            m.cara([a, a + Y * (s * e) + f * .030, b + f * .040 + Y * (s * e * .35)], [uvr("tapa", .1, .02), uvr("tapa", .16, .02), uvr("tapa", .16, .08)], X * sg, por(t, 1.1))
            m.cara([a, a + Y * (s * e) + f * .030, b + f * .040 + Y * (s * e * .35)], [uvr("tapa", .1, .02), uvr("tapa", .16, .02), uvr("tapa", .16, .08)], -X * sg, t)


def pie_de_torre(m):
    """El pie de la torre: las dos caras de afuera son la esquina del recinto, y es más del doble de alto."""
    x0, y0, a, H = T0[0], T0[1], MURO + .02, PIE_T
    ishigaki(m, (a, y0 - .10, 0), Y, a - y0 + .10, H, 4, TALUD + .02, ancho=(.26, .48))
    ishigaki(m, (a, a, 0), -X, a - x0 + .10, H, 4, TALUD + .02, ancho=(.26, .48))
    ishigaki(m, (x0, y0, 0), X, a - x0, H, 3, .085, PATIO - .02, ancho=(.20, .38))
    ishigaki(m, (x0, a, 0), -Y, a - y0, H, 3, .085, PATIO - .02, ancho=(.20, .38))
    esquina(m, a, a, 1, 1, H, 6, TALUD + .02)
    esquina(m, x0, y0, -1, -1, H, cerca(4, 3), .085, PATIO - .02)
    esquina(m, a, y0 - .02, 1, -1, H, 6, TALUD + .02)
    esquina(m, x0 - .02, a, -1, 1, H, 6, TALUD + .02)


def torre(m):
    """Tres pisos blancos y negros con sus techos, el hastial grande del frente y, arriba, el mirador con la baranda del reino."""
    cx, cy = TORRE
    with puesto(m, cx, cy):
        cuerpo_blanco(m, 1.00, .96, PIE_T, E1 + .02, ([(.14, .15), (.40, .15), (.64, .15), (.87, .15)], [(.2, .16), (.5, .16), (.8, .16)], [(.25, .16), (.75, .16)], [(.60, .16), (.84, .16)]), zocalo=.36, hv=.60)
        f1 = J.falda(m, .630, .610, E1, .375, .355, E1 + .200, TEJA, sem=41.0, punta=.040, cabios=False)
        cuerpo_blanco(m, .75, .71, E1 + .16, E2 + .02, ([(.12, .11), (.88, .11)], [(.25, .15), (.75, .15)], [(.5, .3)], [(.25, .15), (.70, .15)]), zocalo=.16, hv=.50)
        f2 = J.falda(m, .495, .475, E2, .270, .250, E2 + .165, TEJA, sem=44.0, punta=.036, cabios=False)
        techo_viejo(m, f1, f2)
        cuerpo_blanco(m, .53, .49, E2 + .14, E3 + .02, ([(.27, .16), (.73, .16)], [(.27, .15), (.73, .15)], [(.5, .3)], [(.27, .15), (.73, .15)]), zocalo=.16, hv=.52)
        J.irimoya(m, .395, .370, E3, .255, .175, E3 + .115, E3 + .395, TEJA, sem=47.0, sale=.050, escalon=.026, punta=.036, placa=.115, reg="revoque", tono_pared=BLANCO, cabios=False)
        for sg in (-1, 1):
            shachihoko(m, (sg * .262, 0, E3 + .455), sg)
        with puesto(m, .02, -.375, 0, -90), tramos(2):    # el hastial grande del frente, que muere en el segundo piso
            J.dos_aguas(m, .225, .345, E1 + .030, E1 + .430, TEJA, (.150, .275, E1 + .035), sem=49.0, reg="revoque", tono_pared=BLANCO, placa=.13, cabios=False, onis=(False, True), curva=.20)
        with puesto(m, -.255, .02, 0, 180), tramos(2):    # y uno chico al costado de las armas, en el segundo techo
            J.dos_aguas(m, .190, .190, E2 + .030, E2 + .235, TEJA, (.130, .150, E2 + .035), sem=52.0, reg="revoque", tono_pared=BLANCO, placa=.09, cabios=False, onis=(False, True), curva=.16)
    ventana_del_hastial(m)
    mirador(m)


@pieza
def techo_viejo(m, f1, f2):
    """Lo que le hicieron los años a las tejas: pasto donde se junta tierra, y un remiendo de tablas y piedras donde se volaron."""
    for f, k, s, t in ((f1, 0, .04, .30), (f1, 0, .93, .62), (f1, 3, .70, .10), (f2, 0, .82, .20), (f2, 3, .30, .55), (f1, 1, .40, .30), (f1, 2, .55, .50)):
        ob.yuyo(m, f[k](s, t) - ARRIBA * .004, m.r.uniform(.055, .085), 5)
    p, q = f1[0], lambda s, t, e=.012: f1[0](s, t) + V((0, -.6, .8)) * e
    m.cara([q(.055, .92), q(.200, .92), q(.205, .40), (q(.075, .40))], [uvr("hueco", .1, .05)] * 4, (0, -.6, .8))
    for i in range(cerca(3, 2)):               # el remiendo
        t = .46 + .40 * i / cerca(3, 2)
        m.tabla(q(.040 + .010 * i, t, .034), q(.222 - .008 * i, t + .03, .034), .062, .014, (0, -.6, .8), (.92, .78, .64), rota=.02)
    for s, t in ((.07, .60), (.19, .72)):
        m.roca(q(s, t, .046), .022, .8, .8)


@pieza
def ventana_del_hastial(m):
    cx, cy = TORRE[0] + .02, TORRE[1] - .375 - .150
    n, p = base((cx, cy, 0), X)
    for sg in (-1, 1):
        m.cara([p(sg * .045 + a, E1 + z, .004) for a, z in ((-.030, .10), (.030, .10), (.030, .235), (-.030, .235))], [uvr("celosia", .3 + e, g) for e, g in ((0, .28), (.09, .28), (.09, .17), (0, .17))], n, (.95, .9, .86))
    m.mancha(p(0, E1 + .10, .01), "chorro", .10, .12, .8)


@pieza
def mirador(m):
    """La galería del último piso, con la baranda del color del reino que pasa de largo en las esquinas."""
    cx, cy, z = TORRE[0], TORRE[1], E2 + .185
    a, b, h = .345, .325, .092
    m.bloque((cx, cy, z - .012), (2 * a + .02, 2 * b + .02, .030), "cepillada", .006, tono=CIPRES)
    for (o, d, L) in O.lados(2 * a, 2 * b, cx, cy):
        n, p = base(o, d)
        for e, al, an in ((h, .026, .028), (h * .48, .020, .018)):
            m.viga(p(-.040, z + e, 0), p(L + .040, z + e, 0), an, al, reg="tabla", tono=(1.5, 1.45, 1.4), x=1.0, bisel=0)
        for i in range(cerca(5, 2)):
            x = L * i / cerca(5, 2)
            m.viga(p(x, z, 0), p(x, z + h + (.022 if i == 0 else 0), 0), .022, .022, arriba=d, reg="tabla", tono=(1.4, 1.35, 1.3), x=1.0, bisel=0, caps=i == 0)


@pieza
def escalera(m):
    """La de la sede: del patio al pie de la torre, con los escalones del color del reino entre dos bordes de piedra."""
    x0, y, w, n = T0[0], .30, .25, cerca(6, 4)
    alto, largo = PIE_T - PATIO, .50
    for i in range(n):
        z = PATIO + alto * (n - i) / (n + 1) * 1.02
        x = x0 - .03 - largo * (i + .5) / n
        m.bloque((x, y, (z + PATIO) / 2), (largo / n + .010, w, z - PATIO), "tabla", .006, tono=((1.45, 1.38, 1.30) if i % 2 else (1.05, 1.0, .95)), x=1.0, sin=("z-",))
    for sg in (-1, 1):
        q = lambda t, z: V((x0 + .02 - (largo + .10) * t, y + sg * (w / 2 + .035), z))
        m.viga(q(0, PIE_T - .02), q(1, PATIO + .01), .062, .10, reg="roca", tono=(.98, .92, .82), bisel=cerca(.14, 0))
        m.bloque(q(1.0, PATIO + .05), (.10, .085, .12), "roca", .012, tono=(1.0, .94, .84), sin=("z-",))


@pieza
def cordon(m):
    """La soga gruesa y azul de la sede, colgada en ondas del pie de la torre, con sus tiras quebradas del color del reino."""
    x0, x1, y, z, k = T0[0] + .02, MURO - .05, T0[1] - .075, PIE_T - .075, 3
    r = .026
    for i in range(k):
        a, b = x0 + (x1 - x0) * i / k, x0 + (x1 - x0) * (i + 1) / k
        t = cerca(6, 3)
        f = lambda s: V((a + (b - a) * s, y - .020 - .02 * math.sin(math.pi * s), z - .115 * math.sin(math.pi * s)))
        for j in range(t):
            m.tubo(f(j / t), f((j + 1) / t), r, r, 8, reg="cuerda", tono=por(AZUL, m.r.uniform(.92, 1.08)), caps=(False, False))
        m.torno(f(0) + V((0, -.004, -.03)), [(r * .8, 0), (r * 1.5, .012), (r * 1.6, .040), (r * .9, .058)], 8, "cuerda", por(AZUL, 1.15))
        for s in (.28, .72):                   # las tiras: tres quiebres cada una
            p, l, w = f(s) - ARRIBA * r + V((0, -r * .9, 0)), .062, .040
            for q in range(cerca(3, 1)):
                e = (q % 2 - .5) * .030 if not malla.BAJO else 0
                o, hh = p - ARRIBA * (l * q) + X * e, l if not malla.BAJO else l * 3
                m.cara([o + X * (g * w) - ARRIBA * (hh * h) + V((0, -.006 * h, 0)) for g, h in ((-.5, 0), (.5, 0), (.62, 1), (-.38, 1))], [uvr("manto", .3 + .2 * i + h * .1, .1 + g * .05) for g, h in ((0, 0), (1, 0), (1, 1), (0, 1))], (0, -1, .2), terna(1.15 if q % 2 else .95))
    m.torno(f(1) + V((0, -.004, -.03)), [(r * .8, 0), (r * 1.5, .012), (r * 1.6, .040), (r * .9, .058)], 8, "cuerda", por(AZUL, 1.15))


# ---------- lo de adentro ----------
@pieza
def patio(m):
    """Tierra pisada, y las lajas sueltas que van de la puerta a la escalera."""
    a, k = MURO - .10, 4
    for i in range(k):
        for j in range(k):
            q = [(-a + 2 * a * (i + e) / k, -a + 2 * a * (j + f) / k) for e, f in ((0, 0), (1, 0), (1, 1), (0, 1))]
            if min(x for x, _ in q) > T0[0] and min(y for _, y in q) > T0[1]:
                continue
            m.cara([V((x, y, PATIO)) for x, y in q], [uvr("cesped", 1.1 + x * .8, .24 + y * .16) for x, y in q], ARRIBA, (1.24, 1.14, 1.20))
    pts = [(.26, -.66), (.16, -.56), (.03, -.46), (-.09, -.34), (-.20, -.20), (-.34, -.08), (-.50, .06), (-.62, .20), (-.68, .32)]
    for x, y in pts[::cerca(1, 2)]:
        m.bloque((x, y, PATIO + .006), (m.r.uniform(.10, .14), m.r.uniform(.08, .11), .022), "roca", .014, m.r.uniform(0, 3), jit=.012, tono=por((.95, .90, .82), m.r.uniform(.85, 1.08)), sin=("z-",))


def torrecita(m):
    """La del noroeste, atrás de las armas (sumi-yagura)."""
    cx, cy = -.800, .790
    cuerpo_blanco(m, .52, .48, PIE, .82, ([(.5, .20)], [(.5, .18)], [(.5, .18)], [(.5, .18)]), cx, cy, .34, .52)
    with puesto(m, cx, cy), tramos(2):
        J.irimoya(m, .365, .345, .805, .220, .150, .905, 1.140, TEJA, sem=61.0, sale=.045, escalon=.026, punta=.032, placa=.105, reg="revoque", tono_pared=BLANCO, cabios=False)


@pieza
def cortina(m, a, b, z, h, dorso=True):
    """Un paño de la cortina de campaña entre dos varas: la flor, dos veces, y la franja cruda de abajo."""
    a, b = V(a), V(b)
    d, L = (b - a).normalized(), (b - a).length
    n = d.cross(ARRIBA)
    nu, nv, f0 = max(2, round(L / cerca(.09, .28))), cerca(3, 1), m.r.uniform(0, 6)
    lw, lh = REG["maku"][2] / PX - .012, REG["maku"][3] / PX - .012

    def f(i, j, e):
        s, t = i / nu, j / nv
        q = .012 * math.sin(f0 + s * L * 26) * (.3 + .7 * t)
        cae = .022 * math.sin(math.pi * s * max(1, round(L / .4))) ** 2 * (1 - t * .5)
        return a + d * (L * s) + ARRIBA * (z - h * t - cae) + n * (q + e), uvr("maku", .006 + lw * s, .006 + lh * t), terna(1.12 + 7 * q)
    for sg in (1, -1) if dorso else (1,):
        m.grilla(lambda i, j: f(i, j, .002 * sg), nu, nv, hacia=n * sg)


@pieza
def puesto_del_general(m):
    """Desde donde manda: la sombrilla grande y la alfombra del reino, el banquito, la armadura en su soporte y las cortinas de campaña alrededor."""
    x0, x1, y0, y1, z = -.98, -.24, -.80, -.10, PATIO
    h = .335
    for x, y in ((x0, y1), ((x0 + x1) / 2, y1 + .01), (x1, y1), (x1 + .01, (y0 + y1) / 2 + .02), (x0, (y0 + y1) / 2)):
        vara(m, (x, y, z - .01), (x, y, z + h + .05), .013)
    cortina(m, (x0, y1, 0), (x1, y1, 0), z + h, .30)
    cortina(m, (x1, y1, 0), (x1 + .01, (y0 + y1) / 2 + .02, 0), z + h, .30)
    cortina(m, (x0, (y0 + y1) / 2, 0), (x0, y1, 0), z + h, .30)
    # el estrado con la alfombra
    cx, cy, a, b = -.56, -.60, .28, .20
    m.bloque((cx, cy, z + .022), (2 * a, 2 * b, .045), "piso", .006, tono=por(TOSTADA, 1.05), sin=("z-",))
    zz = z + .048
    for e, reg, t in ((.0, "lona", 1.0), (.032, "manto", 1.12)):
        q = [V((cx + sx * (a - .02 - e), cy + sy * (b - .02 - e), zz + e * .06)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        m.cara(q, [uvr(reg, .2 + u, .1 + v) for u, v in ((0, .4), (.5, .4), (.5, 0), (0, 0))], ARRIBA, terna(t))
    # la armadura, en su soporte
    ax, ay = cx - .10, cy + .13
    m.bloque((ax, ay, zz + .045), (.10, .08, .090), "cepillada", .006, tono=por(AHUMADA, 1.3), sin=("z-",))
    for i, (r0, r1) in enumerate(((.082, .070), (.072, .060), (.064, .052))):
        m.torno((ax, ay, zz + .090 + .042 * i), [(r0, 0), (r1, .050)], cerca(8, 6), "manto", 1.25 - .15 * i)
    for sg in (-1, 1):
        m.bloque((ax + sg * .092, ay - .006, zz + .178), (.040, .066, .100), "manto", .006, .0, (0, -sg * .30), tono=1.2)
    m.torno((ax, ay, zz + .222), [(.074, 0), (.052, .026), (.048, .060), (.024, .082), (.001, .088)], cerca(9, 6), "hierro", (.62, .62, .66))
    for sg in (-1, 1):                         # los cuernos del casco
        m.viga((ax + sg * .012, ay - .050, zz + .275), (ax + sg * .070, ay - .056, zz + .370), .020, .010, arriba=Y, reg="bronce", tono=por(BRONCE, 2.1), bisel=0, caps=False, afinar=cerca(.3, .5))
    if not malla.BAJO:                         # el banquito, el abanico de mando y el casco de la guardia
        bx, by = cx + .13, cy - .02
        for s in (-1, 1):
            for e in (-.045, .045):
                m.viga((bx - s * .045, by + e, zz), (bx + s * .045, by + e, zz + .085), .012, .012, reg="cepillada", tono=TOSTADA, bisel=0)
        m.bloque((bx, by, zz + .092), (.125, .115, .012), "manto", .003, tono=1.0)
    # la sombrilla
    p = V((-.82, -.30, z))
    e = V((.04, -.12, 1)).normalized()
    top, R, n = p + e * .80, .335, cerca(16, 8)
    m.tubo(p, top + e * .03, .016, .013, 7, tono=(1.25, 1.0, .66), caps=(False, False))
    a1 = e.orthogonal().normalized()
    b1 = e.cross(a1)
    perf = [(0.02, .015), (.5, -.062), (1, -.185)] if not malla.BAJO else [(.02, .015), (1, -.185)]

    def g(i, j, bajo=0.0):
        an, (r, h_) = 2 * math.pi * i / n, perf[j]
        return top + (a1 * math.cos(an) + b1 * math.sin(an)) * (R * r) + e * (h_ - bajo)
    lw, lh = REG["sombrilla"][2] / PX, REG["sombrilla"][3] / PX
    k = 16 // n                                # la franja trae cuatro gajos: de lejos, cada cara lleva dos
    for i in range(n):
        for j in range(len(perf) - 1):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            u0 = (i * k % 4) / 4 * lw
            uv = [uvr("sombrilla", u0 + (lw * k / 4 if e_ > i else 0), .004 + (lh - .008) * perf[f][0]) for e_, f in q]
            c = sum((g(*w) for w in q), V((0, 0, 0))) / 4
            m.cara([g(*w) for w in q], uv, e + (c - top) * .5, terna(1.12))
            m.cara([g(*w, .006) for w in q], [uvr("tablon", .1 + .02 * f, .1) for f in range(4)], -e, (.55, .46, .38))
    m.torno(top + e * .012, [(.020, 0), (.026, .014), (.010, .034), (.001, .040)], 7, "hierro", .8, giro=e.to_track_quat("Z", "Y").to_matrix())


@pieza
def nobori(m, p, alto, d=(1, 0, 0), ancho=.19, largo=.78):
    J.nobori(m, p, alto, ancho, largo, d, 1.12)
    m.torno(V(p) + ARRIBA * (alto - .004), [(.012, 0), (.020, .014), (.011, .036), (.001, .070)], 6, "bronce", por(BRONCE, 2.0))


def banderas(m):
    """Las banderas largas y angostas, en fila sobre el muro: es lo que más se ve de un campamento samurái."""
    for x, y, alto, d in ((-.40, -1.00, 1.02, (1, -.1, 0)), (1.00, -.98, 1.06, (.9, -.3, 0)), (1.02, -.66, 1.10, (.9, -.2, 0)), (1.02, -.34, 1.14, (.9, -.1, 0))):
        nobori(m, (x, y, PATIO), alto, d)


@pieza
def mastil(m):
    """El palo de la enseña, plantado en el patio: más alto que la torre. Devuelve de dónde sale la tela."""
    p, h = V((-.23, .66, PATIO)), 3.46
    m.bloque(p + ARRIBA * .05, (.15, .15, .12), "roca", .012, tono=(.92, .86, .78), sin=("z-",))
    m.tubo(p + ARRIBA * .10, V((p.x, p.y, h)), .027, .018, 8, reg="viga", tono=(1.2, .95, .70), segs=3, combado=.006, caps=(False, False))
    m.torno((p.x, p.y, h - .01), [(.020, 0), (.036, .012), (.022, .03), (.014, .05), (.030, .085), (.018, .14), (.001, .20)], 8, "bronce", por(BRONCE, 1.9))
    for z in (h - .05, h - .50):
        soga(m, (p.x, p.y, z), .020)
    return m.M @ V((p.x, p.y, h - .30))


# ---------- las armas ----------
def _plano(eje, ancha):
    eje = V(eje).normalized()
    a = V(ancha) - eje * eje.dot(V(ancha))
    return eje, a.normalized()


def _por_puntos(q, s):
    """Una curva suave por una lista de (s, a lo ancho, a lo largo)."""
    k = 0
    while k < len(q) - 2 and s > q[k + 1][0]:
        k += 1
    (s0, x0, y0), (s1, x1, y1) = q[k], q[k + 1]
    t = min(1, max(0, (s - s0) / (s1 - s0)))
    pend = lambda i: ((q[min(i + 1, len(q) - 1)][1] - q[max(i - 1, 0)][1]) / (q[min(i + 1, len(q) - 1)][0] - q[max(i - 1, 0)][0])) * (s1 - s0)
    h = lambda a, b, p0, p1: a * (2 * t ** 3 - 3 * t ** 2 + 1) + b * (3 * t ** 2 - 2 * t ** 3) + p0 * (t ** 3 - 2 * t ** 2 + t) + p1 * (t ** 3 - t ** 2)
    return h(x0, x1, pend(k), pend(k + 1)), y0 + (y1 - y0) * t


ACERO = .84                                   # la franja «filo» entera es más clara que la cal: de lejos, las hojas parecían colmillos


def _hoja(m, c, eje, a, n, lomo, filo, esp, tramos, t0=1.0, u=(0.0, 1.0)):
    """Una hoja plana entre dos curvas: lomo(s) y filo(s) dan (a lo ancho, a lo largo). Con bisel: gruesa en el lomo, nada en el filo."""
    lw, lh = REG["filo"][2] / PX, REG["filo"][3] / PX
    ts = [0, .34, 1] if not malla.BAJO else [0, 1]
    k = len(ts) - 1

    def f(i, j, sn):
        s, t = i / tramos, ts[j]
        (x0, y0), (x1, y1) = lomo(s), filo(s)
        e = esp * (1 - .3 * s) * (.8 if t == 0 else 1.0 if t < .5 else 0) * (1 if s < 1 else .2)
        return c + a * (x0 + (x1 - x0) * t) + eje * (y0 + (y1 - y0) * t) + n * (sn * e), uvr("filo", .006 + (u[0] + (u[1] - u[0]) * s) * (lw - .012), .004 + t * (lh - .008)), terna(t0)
    for sn in (-1, 1):
        m.grilla(lambda i, j: f(i, j, sn), tramos, k, hacia=n * sn)
    for i in range(tramos) if not malla.BAJO else ():      # el lomo
        q = [f(i, 0, 1), f(i, 0, -1), f(i + 1, 0, -1), f(i + 1, 0, 1)]
        m.cara([e[0] for e in q], [e[1] for e in q], (q[0][0] + q[2][0]) / 2 - (f(i, 1, 0)[0] + f(i + 1, 1, 0)[0]) / 2, terna(t0 * .8))


@pieza
def asta(m, p, alto, r, inclina, tono=None):
    p = V(p)
    top = p + V((*inclina, 1)) * alto
    m.tubo(p - V((*inclina, 1)) * .03, top, r * 1.12, r * .88, 8, segs=3, combado=.012, tono=tono or m.r.uniform(.95, 1.2), caps=(False, False))
    return top, (top - p).normalized()


@pieza
def envuelto(m, a, b, r, reino=True):
    """Un tramo del asta con la cinta del reino, y dos aros de bronce que la cierran."""
    e = (b - a).normalized()
    G = e.to_track_quat("Z", "Y").to_matrix()
    m.tubo(a, b, r * 1.22, r * 1.18, 8, reg="manto", tono=1.15, caps=(False, False))
    for p in (a, b) if not malla.BAJO else ():
        m.torno(p - e * .012, [(r, 0), (r * 1.42, .006), (r * 1.42, .020), (r, .026)], 8, "bronce", por(BRONCE, 1.7), giro=G)


@pieza
def borla(m, p, eje, r, largo=.15, abre=.055):
    """El fleco de crin blanca debajo del hierro."""
    G = V(eje).to_track_quat("Z", "Y").to_matrix()
    m.torno(V(p) - V(eje) * largo, [(r + abre, 0), (r + abre * .8, largo * .45), (r + .006, largo)], cerca(9, 9), "paja", (1.62, 1.70, 1.95), giro=G)


@pieza
def naginata(m, p, alto, largo, ancho, r, inclina, frente):
    """La alabarda de los samuráis a pie: un sable corto y ancho, curvo, en la punta de un palo."""
    top, eje = asta(m, p, alto, r, inclina, (.72, .52, .40))
    eje, a = _plano(eje, frente)
    n, G = eje.cross(a), eje.to_track_quat("Z", "Y").to_matrix()
    m.torno(top - eje * .03, [(r * .95, 0), (r * 2.3, .006), (r * 2.4, .026), (r * 1.1, .034), (r * 1.25, .075), (r * .8, .085)], 10, "bronce", por(BRONCE, 1.7), giro=G)      # el guardamano y el cuello
    envuelto(m, top - eje * .42, top - eje * .05, r)
    c = top + eje * .04
    curva = lambda q: lambda s: (lambda e: (e[0] * ancho, e[1] * largo))(_por_puntos(q, s))
    lomo = curva([(0, -.15, .0), (.35, -.16, .34), (.65, -.25, .64), (.85, -.45, .85), (1, -.76, 1.0)])
    filo = curva([(0, .15, .0), (.20, .175, .18), (.45, .22, .43), (.65, .18, .64), (.82, .00, .82), (.93, -.34, .94), (1, -.75, 1.002)])
    _hoja(m, c, eje, a, n, lomo, filo, .018, cerca(12, 6), ACERO * m.r.uniform(.96, 1.06))


@pieza
def jumonji(m, p, alto, largo, ancho, r, inclina, frente):
    """El yari en cruz: la hoja del medio y dos que salen a los costados, con las puntas para arriba."""
    top, eje = asta(m, p, alto, r, inclina, (.62, .45, .36))
    eje, a = _plano(eje, frente)
    n, G = eje.cross(a), eje.to_track_quat("Z", "Y").to_matrix()
    m.torno(top - eje * .10, [(r * .95, 0), (r * 1.5, .012), (r * 1.25, .08), (r * 1.45, .13), (r * .7, .19)], 10, "bronce", por(BRONCE, 1.7), giro=G)
    envuelto(m, top - eje * .56, top - eje * .28, r)
    borla(m, top - eje * .10, eje, r)
    O.hoja_lanza(m, top + eje * .05, eje, frente, largo, ancho * .36, 1.05)
    for sg in (1, -1):                         # los brazos: media luna angosta, hacia arriba
        R = ancho * .62
        lomo = lambda s: (sg * (r * .4 + R * math.sin(s * 1.45)), .10 + R * .62 * (1 - math.cos(s * 1.45)) - ancho * .085 * (1 - s) - .012)
        filo = lambda s: (sg * (r * .4 + R * .93 * math.sin(s * 1.45)), .10 + R * .62 * (1 - math.cos(s * 1.45)) + ancho * .115 * (1 - s * .9) + .10 * s)
        _hoja(m, top, eje, a, n, lomo, filo, .014, cerca(7, 4), ACERO * m.r.uniform(.98, 1.06), (.1, .7))


@pieza
def yari(m, p, alto, largo, ancho, r, inclina, frente):
    top, eje = asta(m, p, alto, r, inclina, (.72, .52, .40))
    G = eje.to_track_quat("Z", "Y").to_matrix()
    m.torno(top - eje * .09, [(r * .95, 0), (r * 1.4, .012), (r * 1.2, .07), (r * .62, .17)], 8, "bronce", por(BRONCE, 1.7), giro=G)
    envuelto(m, top - eje * .36, top - eje * .16, r)
    O.hoja_lanza(m, top + eje * .04, eje, frente, largo, ancho, 1.05)


@pieza
def tachi(m, p, alto, largo, ancho, r, inclina, frente):
    """El sable de los jinetes, desnudo y parado sobre su puño: la cinta cruzada del reino, el guardamano de bronce y la hoja larga y curva."""
    p = V(p)
    top, eje = asta(m, p, alto, r * 1.1, inclina)
    eje, a = _plano(eje, frente)
    n, G = eje.cross(a), eje.to_track_quat("Z", "Y").to_matrix()
    b, L = top - eje * .16, .54
    lw, lh = REG["trenza"][2] / PX, REG["trenza"][3] / PX
    k, rr = cerca(10, 6), r * 1.25
    f = lambda i, j: (b + a * (math.cos(2 * math.pi * i / k) * rr * 1.25 - .030 * math.sin(math.pi * j / 2)) + n * (math.sin(2 * math.pi * i / k) * rr * .85) + eje * (L * j / 2), uvr("trenza", .01 + .62 * j / 2, .004 + (lh - .008) * (i / k)), terna(1.2))
    m.grilla(f, k, 2, hacia=lambda q: V(q) - b - eje * (V(q) - b).dot(eje))
    m.torno(b - eje * .030, [(rr * .6, 0), (rr * 1.4, .010), (rr * 1.45, .050), (rr, .060)], 9, "bronce", por(BRONCE, 1.6), giro=G)
    c = b + eje * L
    m.torno(c - eje * .008, [(rr, 0), (.098, .004), (.098, .024), (rr, .028)], cerca(12, 14), "bronce", por(BRONCE, 1.7), giro=G)      # el guardamano
    m.torno(c + eje * .020, [(rr * 1.02, 0), (rr * 1.05, .055), (rr * .9, .058)], 8, "bronce", por(BRONCE, 2.1), giro=G)
    medio = lambda s: ancho * (.5 - .12 * s) if s < .90 else ancho * .392 * math.sqrt(max(0, (1 - s) / .10))
    cur = lambda s: -.17 * largo * s ** 1.9
    _hoja(m, c + eje * .06, eje, a, n, lambda s: (cur(s) - medio(s), largo * s), lambda s: (cur(s) + medio(s), largo * (s - .012 * (s > .9))), .015, cerca(12, 6), ACERO * 1.04)


@pieza
def kanabo(m, p, alto, largo, ancho, r, inclina, frente):
    """La maza de hierro con tachas, la de los ogros de los cuentos."""
    top, eje = asta(m, p, alto, r, inclina)
    G = eje.to_track_quat("Z", "Y").to_matrix()
    envuelto(m, top - eje * .30, top - eje * .04, r)
    t, R = (.78, .76, .78), ancho
    m.torno(top - eje * .02, [(r * 1.1, 0), (R * .55, .05), (R, largo * .82), (R * .96, largo * .95), (R * .55, largo), (.001, largo * 1.01)], 8, "hierro", t, giro=G)
    k, a = 8, eje.orthogonal().normalized()
    b = eje.cross(a)
    for j in range(cerca(5, 3)):
        for i in range(0, k, cerca(1, 2)):
            an = 2 * math.pi * (i + .5 * (j % 2)) / k
            d = a * math.cos(an) + b * math.sin(an)
            f = (j + .6) / cerca(5, 3)
            q = top + eje * (.03 + largo * (.10 + .78 * f)) + d * (R * (.52 + .48 * f) * .93)
            e = .024 * cerca(1, 1.4)
            u = d.cross(eje)
            v = [q + u * e, q + eje * e, q - u * e, q - eje * e]
            for g in range(4):
                m.cara([v[g], v[(g + 1) % 4], q + d * .036], [uvr("acero", .2, .1), uvr("acero", .23, .1), uvr("acero", .215, .13)], d + v[g] - q, terna(1.0))


# (arma, en qué punto del muro oeste (al norte), hasta dónde llega el asta, largo y ancho del hierro, cuánto se inclina al oeste y al norte)
ARMAS = [(naginata, .97, 2.02, 1.10, .46, -.050, .010), (jumonji, .68, 2.42, .62, .48, .060, .0), (tachi, .40, .98, 1.40, .165, .115, .0),
         (naginata, .12, 1.42, .90, .42, -.045, -.01), (kanabo, -.14, .98, .72, .092, -.085, -.01), (jumonji, -.40, 1.22, .46, .37, .055, -.015), (yari, -.63, .98, .46, .160, -.035, -.02)]
AFUERA = MURO + TALUD + .045                  # a cuánto del medio va el pie de las armas


@pieza
def armas(m):
    """El manojo de armas gigantes del oeste, más altas que la torre, atadas a dos varas."""
    pies = []
    for f, y, h, largo, ancho, ix, iy in ARMAS:
        g = m.r.uniform(-.14, .14) - math.radians(GIRO)      # la hoja, de cara a la cámara
        q = V((-AFUERA, y, 0))
        f(m, q, h, largo, ancho, .040, (ix + .035, iy), (-math.cos(g), -math.sin(g), 0))
        pies.append((q, V((ix + .035, iy, 1))))
    for z in (.47, 1.02):
        for (p, e), (q, f) in zip(pies, pies[1:]):
            u, v = p + e * z + X * .045, q + f * z + X * .045
            s = (v - u) * .08
            m.tubo(u - s + ARRIBA * m.r.uniform(-.02, .02), v + s + ARRIBA * m.r.uniform(-.02, .02), .023, .020, 6, tono=m.r.uniform(.9, 1.3))
        for p, e in pies[::cerca(1, 2)] if z < 1 or not malla.BAJO else pies:
            soga(m, p + e * (z - .02), .046, e)
    for y in (.52, -.02, -.52):                # los puntales que la agarran al muro
        m.viga((-MURO + .06, y, .50), (-AFUERA - .02, y - .01, .47), .046, .046, tono=.9)
    for p, e in pies:
        O.piedras_al_pie(m, [p + V((-.05, .03, 0)), p + V((.02, -.06, 0))][:cerca(2, 1)], m.r, (.024, .044))


@pieza
def paños_muro(m):
    """La faja del reino que en el dibujo del mapa corre al pie de las armas: la cortina de campaña tendida contra la piedra."""
    for y0, y1 in ((.80, .10), (.06, -.64)):
        n, z = V((-1, 0, 0)), .43
        x = -MURO - TALUD * .55 - .030
        O.colgadura(m, V((x, (y0 + y1) / 2, z)), -Y, y0 - y1, m.r.uniform(.30, .34), n=n, rota=.10, vara=True, dorso=False, tono=1.08)


# ---------- el escudo ----------
@pieza
def tate(m):
    """El escudo de pie, enorme, parado en su puntal a la derecha del portón: tres tablas, los travesaños de atrás y los cantos de hierro. La cara la
    pinta pintores.tate, con las mismas medidas."""
    A, H = .66, 1.155
    c, n = V((.940, -1.485, .012)), V((-.14, -.980, .115)).normalized()
    a = ARRIBA.cross(n).normalized()
    b = n.cross(a)
    lw, lh = REG["tate"][2] / PX - .008, REG["tate"][3] / PX - .008
    for k in range(3):                         # las tablas: cada una con su alto y un pelo corrida
        x0, x1, sube, sale = A * (k / 3 - .5) + .003, A * ((k + 1) / 3 - .5) - .003, (.0, .020, -.012)[k], (.0, .008, .002)[k]
        nu, nv = 1, cerca(4, 1)
        f = lambda i, j: (c + a * (x0 + (x1 - x0) * i) + b * ((H + sube) * j / nv) + n * (.022 + sale + .008 * ruido((k, j * .7, 0), 1, 7) * (not malla.BAJO)), uvr("tate", .004 + lw * (k + i) / 3, .004 + lh * (1 - j / nv)), terna(1.06))
        m.grilla(f, nu, nv, hacia=n)
        m.cara([c + a * x0 - n * .012, c + a * x1 - n * .012, c + a * x1 + b * (H + sube) - n * .012, c + a * x0 + b * (H + sube) - n * .012], [uvr("tablon", u, v) for u, v in ((.1, .16 * k), (.1, .16 * k + .13), (1.2, .16 * k + .13), (1.2, .16 * k))], -n, (.72, .60, .50))
        for x, s in ((x0, -1), (x1, 1)):
            m.cara([c + a * x + b * z + n * e for z, e in ((0, -.012), (H + sube, -.012), (H + sube, .022 + sale), (0, .022 + sale))], [uvr("tablon", u, v) for u, v in ((.1, .02), (1.2, .02), (1.2, .05), (.1, .05))], a * s, (.80, .66, .54))
        z = H + sube
        m.cara([c + a * x + b * z + n * e for x, e in ((x0, -.012), (x1, -.012), (x1, .022 + sale), (x0, .022 + sale))], [uvr("testa", u, v) for u, v in ((.1, .1), (.25, .1), (.25, .13), (.1, .13))], b, 1.05 if False else (1.05, .95, .82))
    for z in (.10, H - .12):                   # las fajas de hierro, clavadas
        m.viga(c + a * (-A / 2 - .012) + b * z + n * .030, c + a * (A / 2 + .012) + b * z + n * .030, .014, .044, arriba=b, reg="chapa", tono=por(TINTA, 1.7), bisel=0)
        for i in range(cerca(6, 0)):
            m.torno(c + a * (A * ((i + .5) / 6 - .5)) + b * z + n * .038, [(.013, 0), (.009, .008), (.001, .012)], 6, "hierro", por(TINTA, 3.4), giro=Matrix((a, b, n)).transposed())
    for z in (.30, .84):
        m.viga(c + a * (-A * .46) + b * z - n * .026, c + a * (A * .46) + b * z - n * .026, .030, .045, arriba=b, tono=.9)
    top = c + b * .84 - n * .04
    m.viga(top, V((top.x + .05, -MURO - TALUD - .06, .02)), .040, .040, tono=1.0)


# ---------- lo que se usa ----------
@pieza
def aros(m):
    """Las dos argollas de la sede, del color del reino, colgadas de su grapa en la piedra del frente: ahí se ataban los caballos."""
    for x in (-.44, -.86):
        n = V((0, -1, .30)).normalized()
        c, a = V((x, -MURO - .112, .180)), X
        b = n.cross(a)
        R, r = .088, cerca(.017, .015)
        m.torno(c, [(R + r, 0), (R, r), (R - r, 0), (R, -r), (R + r, 0)], 18, "manto", 1.12, giro=Matrix((a, b, n)).transposed())
        m.viga(c + b * (R - .030) + n * .024, c + b * (R + .045) + n * .012, .030, .030, reg="hierro", tono=por(TINTA, 2.2), bisel=0)
        m.mancha(c - b * R, "oxido", .06, .10, .9)


@pieza
def brasero(m, x, y, alto=.36):
    """El canasto de hierro sobre tres palos, con leña prendida: alumbra la puerta. Devuelve dónde va la llama."""
    c = V((x, y, 0))
    for i in range(3):
        a = 2 * math.pi * i / 3 + .5
        d = V((math.cos(a), math.sin(a), 0))
        m.tubo(c + d * .095, c - d * .030 + ARRIBA * (alto + .02), .012, .010, 5, tono=.7, caps=(False, False))
    m.torno(c + ARRIBA * (alto - .03), [(.022, 0), (.050, .020), (.064, .075), (.058, .080), (.044, .028)], cerca(8, 9), "hierro", (.55, .55, .58))
    if not malla.BAJO:
        for i in range(4):
            a = 1.6 * i
            m.tubo(c + V((math.cos(a) * .03, math.sin(a) * .03, alto)), c + V((-math.cos(a) * .035, -math.sin(a) * .035, alto + .085)), .013, .010, 5, tono=.4)
    m.mancha(c, "hollin", .10, 0, .5)
    return m.M @ (c + ARRIBA * (alto + .055))


@pieza
def umbral(m):
    """La entrada: tres escalones de piedra con el camino del reino, y tablas sobre el barro."""
    cx, y = PUERTA[0], PUERTA[1] - .10
    for i, (z, a) in enumerate(((.125, .0), (.080, .11), (.036, .22))):
        k = cerca(3, 1)
        for j in range(k):
            w = (.56 + .05 * i) / k
            m.bloque((cx + w * (j - (k - 1) / 2), y - .13 - a, z / 2), (w - .006, .125, z), "tablon", .010, jit=.004, tono=por((.92, .78, .64), m.r.uniform(.84, 1.10)), sin=("z-", "y+"))
    for i, (x, yy, g) in enumerate(((cx - .02, -1.470, .03), (cx + .02, -1.535, -.05))):
        e = V((math.cos(g), math.sin(g), 0)) * .24
        m.tabla(V((x, yy, .012 + .003 * i)) - e, V((x, yy, .012 + .003 * i)) + e, .066, .020, ARRIBA, (.98, .84, .68), rota=.03)


@pieza
def baldes(m, x, y):
    """La tina de agua contra los incendios, con sus baldes apilados: había una en cada puerta."""
    ob.barril(m, (x, y, 0), .075, .15, tono=.95)
    z = .155
    for i, (a, b) in enumerate(((-.034, .02), (.034, .02), (.0, -.035), (.0, .0))):
        zz = z + (.062 if i == 3 else 0)
        m.torno((x + a, y + b, zz), [(.024, 0), (.032, .058), (.027, .058), (.022, .010)], cerca(8, 8), "tablon", por((1.05, .86, .66), m.r.uniform(.9, 1.1)))


def flecha(m, p, d):
    """Una flecha clavada en p: d = para dónde sale."""
    p, d = V(p), V(d).normalized()
    m.tubo(p - d * .02, p + d * .17, .0062, .0058, 5, tono=(1.35, 1.15, .80), caps=(False, False))
    a = d.cross(ARRIBA).normalized()
    for e in (a, d.cross(a)):
        for sg in (1, -1):
            for s in (1, -1):
                m.cara([p + d * .115, p + d * .165, p + d * .172 + e * .016 * s, p + d * .125 + e * .016 * s], [uvr("lona", .1 + u, .1 + v) for u, v in ((0, 0), (.05, 0), (.05, .02), (0, .02))], d.cross(e) * sg, (.92, .90, .86))


@pieza
def flechas(m):
    """Las del último ataque, clavadas en el muro y en el escudo. De lejos no se ven."""
    if malla.BAJO:
        return
    for p, d in (((-.70, -MURO + .035, .52), (.20, -1, .42)), ((-.62, -MURO + .03, .60), (-.10, -1, .36)), ((-.20, -MURO + .035, .50), (.15, -1, .40)), ((.84, -1.490, .30), (.12, -1, .46)), ((1.14, -1.385, .82), (-.10, -1, .52)),
                 ((.78, -1.450, .56), (.30, -1, .40)), ((.52, -1.205, .84), (.10, -1, .5))):
        flecha(m, p, d)


@pieza
def pino(m, x, y, z, e=1.0):
    """El pino del patio, torcido por el viento."""
    tr = (.66, .54, .48)
    with puesto(m, x, y, z, 30):
        pts = [V((0, 0, 0)), V((.07, .02, .20)), V((-.02, .0, .42)), V((.05, -.02, .64))]
        pts = [p * e for p in pts]
        for a, b, r in zip(pts, pts[1:], (.040, .031, .023)):
            m.tubo(a, b, r, r * .78, 8, tono=tr, caps=(False, False))
        for c, r, desde in ((V((.21, -.06, .33)), .135, pts[1]), (V((-.18, .04, .46)), .150, pts[2]), (V((.06, -.04, .68)), .165, pts[3])):
            m.tubo(desde, c * e, .016, .010, 5, tono=tr, caps=(False, False))
            W.mata_de_pino(m, c * e, r * e)


@pieza
def afuera(m):
    """Lo que se usa, al pie: los fardos de arroz de la tropa, la tina, piedras caídas y yuyos a manchones."""
    baldes(m, -.235, -1.400)
    with puesto(m, -.86, .22, PATIO, 0):       # el arroz de la tropa
        W.fardos(m, 0, 0, 8, 3)
        if not malla.BAJO:
            W.fardos(m, .24, .03, -5, 2)
    for x, y, z in ((-.70, -MURO - .05, .235), (-1.05, -MURO - .10, .12), (-.27, -MURO - .10, .10), (-MURO - .05, -.86, .23), (.06, T0[1] - .06, .60), (.86, T0[1] - .05, .66)):
        ob.yuyo(m, (x, y, z), .06, 4)          # el pasto que sale de las juntas
    for x, y in ((-.36, -1.36), (-.98, -1.34), (-1.09, -1.30), (1.38, -.80), (1.36, .20)):
        m.roca((x, y, .008), m.r.uniform(.028, .050), .75, m.r.uniform(.66, .92), reg="roca")
    for _ in range(11):
        k, s_ = m.r.randrange(4), m.r.uniform(-1.05, 1.05)
        q = [(s_, -MURO - .19), (MURO + .19, s_), (s_, MURO + .19), (-MURO - .24, s_)][k]
        for _ in range(m.r.choice((2, 4))):
            x, y, h = q[0] + m.r.uniform(-.08, .08), q[1] + m.r.uniform(-.04, .04), m.r.uniform(.05, .11)
            if max(abs(v) for v in m.M @ V((x, y, 0))) < 1.54:
                ob.yuyo(m, (x, y, 0), h, 5)
    flechas(m)


# ---------- el daño: aparece dañado (dano1_) y muy dañado (dano2_)
CAIDO = (.12, .52)                             # el tramo de la izquierda del portón que se viene abajo, a lo largo de su paño


@pieza
def escombros(m, x0, x1, y0, y1, n, z=0.0, alto=.045):
    """Pedazos de revoque, tejas y piedras al pie de lo que se cayó."""
    for _ in range(n):
        c, q = V((m.r.uniform(x0, x1), m.r.uniform(y0, y1), z)), m.r.random()
        if q < .45:
            m.bloque(c + ARRIBA * .012, (.075, .045, .016), "tapa", 0, m.r.uniform(0, 3), (m.r.uniform(-.5, .5), m.r.uniform(-.4, .4)), tono=por(CENIZA, m.r.uniform(.9, 1.4)), jit=.004)
        elif q < .80:
            m.bloque(c + ARRIBA * .016, (m.r.uniform(.05, .10), .060, .030), "revoque", 0, m.r.uniform(0, 3), (m.r.uniform(-.4, .4), m.r.uniform(-.4, .4)), tono=por(BLANCO, m.r.uniform(.7, .95)), jit=.010)
        else:
            m.roca(c, m.r.uniform(.6, 1.2) * alto, .75, m.r.uniform(.60, .90), reg="roca")


@pieza
def agujero(m, c, a, b, w, h, tirantes=3):
    """Un hueco de bordes rotos sobre un techo: a y b, a lo ancho y para arriba, sobre el paño. Lo cruzan los tirantes quemados."""
    c, a, b, puntas = V(c), V(a).normalized(), V(b).normalized(), cerca(9, 6)
    n = a.cross(b)
    k = [(math.cos(2 * math.pi * i / puntas) * w / 2 * m.r.uniform(.72, 1.18), math.sin(2 * math.pi * i / puntas) * h / 2 * m.r.uniform(.72, 1.18)) for i in range(puntas)]
    p = [c + a * x + b * y for x, y in k]
    for i in range(puntas):
        j = (i + 1) % puntas
        m.cara([c, p[i], p[j]], [uvr("hueco", .1, .05)] * 3, n, (.5, .5, .5))
        q, e = p[i].lerp(p[j], .5), p[j] - p[i]
        g = [c + (v - c) * s for v, s in ((p[i], 1), (p[j], 1), (p[j], 1.32 + .12 * (j % 3)), (p[i], 1.32 + .12 * (i % 3)))]      # alrededor, tejas negras de humo
        m.cara([v - n * .003 for v in g], [uvr("kawara", .3 + (v - c).dot(a), .4 - (v - c).dot(b)) for v in g], n, [(.24, .23, .23)] * 2 + [(.40, .40, .41)] * 2)
        if i % 3 or not malla.BAJO and i % 2:  # y en el borde, las que quedaron levantadas, cada una para su lado
            l, k_ = e.normalized() * m.r.uniform(.035, .055), b * m.r.uniform(-.018, .018)
            m.viga(q - l + k_ + n * .004, q + l - k_ + n * m.r.uniform(.012, .034), .046, .016, arriba=n, reg="tapa", bisel=0, tono=por(CENIZA, m.r.uniform(.35, .95)), caps=False)
    for i in range(tirantes):
        x = w * ((i + .5) / tirantes - .5) * .8
        m.viga(c + a * (x + m.r.uniform(-.02, .02)) - b * h * .55 + n * .008, c + a * x + b * h * .50 + n * .012, .026, .026, arriba=n, bisel=0, tono=por(CARBON, m.r.uniform(.8, 1.6)))


ESQ = .040                                     # lo que cada paño se corta en la esquina, para que no asome por el otro
X_IZQ = PUERTA[0] - MEDIO_P - .25              # donde el paño del sur muere en el macizo de la puerta


def frente_izquierdo():
    return V((-MURO + ESQ, -MURO, 0)), X, X_IZQ + MURO - ESQ


def en_techo(x, ye, ze, yc, zc, t, curva):
    """Un punto del agua del sur, entre el alero (ye, ze) y lo de arriba (yc, zc), encima de las tapas; y para dónde sube. Las mismas cuentas de partes.agua()."""
    n = V((0, ze - zc, yc - ye)).normalized()
    return V((x, yc + (ye - yc) * t, zc + (ze - zc) * (1 - (1 - t) ** (1 + curva)))) + n * .062, V((0, yc - ye, zc - ze))


def golpes(m):
    """Dañado: un tramo del muro del frente en el suelo, con las cañas de adentro a la vista, y un boquete en el techo de la puerta."""
    o, d, L = frente_izquierdo()
    n, p = base(o, d)
    a, b = CAIDO
    for i in range(cerca(9, 5)):               # las cañas del alma, rotas a distintas alturas
        x = a + (b - a) * (i + .5) / cerca(9, 5)
        vara(m, p(x, PIE - .01, -.082), p(x + m.r.uniform(-.03, .03), PIE + m.r.uniform(.05, .22), -.082 + m.r.uniform(-.02, .02)), .009, (1.2, 1.0, .62))
    m.viga(p(a - .02, PIE + .09, -.082), p(b + .01, PIE + .075, -.082), .012, .012, tono=(1.2, 1.0, .62), bisel=0)
    q = [(a, .0), (a + .03, .20), (a + .07, .15), (a + .10, .07), (a + .17, .03), (b - .14, .045), (b - .09, .10), (b - .05, .13), (b - .02, .22), (b, .0)]
    for (x, z), (x2, z2) in zip(q, q[1:]):     # lo que quedó en pie de la pared
        for sg, c in ((1, -.040), (-1, -.125)):
            m.cara([p(x, PIE - .01, c), p(x2, PIE - .01, c), p(x2, PIE + z2, c), p(x, PIE + z, c)], [uvr("revoque", .4 + e, g) for e, g in ((x, .32), (x2, .32), (x2, .32 - z2), (x, .32 - z))], n * sg, por(BLANCO, .86))
        m.cara([p(x, PIE + z, -.040), p(x2, PIE + z2, -.040), p(x2, PIE + z2, -.125), p(x, PIE + z, -.125)], [uvr("tierra", .05 + e, .1 + g) for e, g in ((0, 0), (.05, 0), (.05, .08), (0, .08))], ARRIBA + n * .2, (1.3, 1.1, .85))
    escombros(m, -MURO + a - .05, -MURO + b + .10, -1.395, -1.29, 15, alto=.050)
    escombros(m, -MURO + a, -MURO + b, -1.00, -.88, 6, PATIO, .040)
    cx, cy, z1 = PUERTA[0], PUERTA[1], PISO_P + .375
    c, b = en_techo(cx + .17, cy - .300, z1 - .022, cy, z1 + .230, .52, .18)
    agujero(m, c, X, b, .32, .24)


def incendio(m):
    """Muy dañado: el techo de la torre abierto en dos lugares, el hastial quemado y vigas caídas en el patio y el portón."""
    cx, cy = TORRE
    for x, w, h, t in ((cx + .40, .24, .22, (cy - .610, E1, cy - .355, E1 + .200, .50, .22)), (cx - .16, .26, .19, (cy - .475, E2, cy - .250, E2 + .165, .50, .22)), (cx + .02, .26, .24, (cy - .225, E3 + .068, cy, E3 + .395, .50, .10))):
        c, b = en_techo(x, *t)
        agujero(m, c, X, b, w, h)
    for a, b in (((.12, -1.60, .02), (.42, -1.28, .56)), ((.62, -.62, PATIO), (.40, -.10, .86)), ((-.44, -.62, .32), (-.16, -.12, .72)), ((.98, -1.16, .66), (1.06, -.70, .36))):
        m.viga(a, b, .050, .050, tono=por(CARBON, 1.3), bisel=0)
    escombros(m, .06, .56, -1.56, -1.40, 7, alto=.050)
    escombros(m, .10, .80, -.40, -.16, 9, PATIO, .045)


_poner = mapa.poner


def _sin_lo_roto(grupos, *a, **k):
    """Lo del daño no entra en el mapa propio: ahí le haría sombra al edificio sano. Lleva la oclusión por vértice, como toda pieza chica."""
    _poner([([m for m in mallas if m.paneles], e) for mallas, e in grupos], *a, **k)
    for mallas, _ in grupos:
        for m in mallas:
            m.UV2 = getattr(m, "UV2", [(8 / 1024, 1 - 8 / 1024)] * len(m.P))


mapa.poner = _sin_lo_roto
LUGARES = {}          # lo que Godot agrega, para la escena: lo deja armar()


def recinto(m, suelta):
    """El pie de piedra y el muro blanco, paño por paño. suelta = la malla donde va el tramo que se cae."""
    a, x1 = MURO, PUERTA[0] + MEDIO_P + .25
    tx, ty = T0[0] - .10, T0[1] - .10          # donde empieza el pie de la torre
    o, d, L = frente_izquierdo()
    paños = [(o, d, L, 1, "ctoct"), ((x1, -a, 0), X, a - x1, 2, "t"), ((a, -a, 0), Y, ty + a, 3, "octo"), ((tx, a, 0), -X, tx + a, 4, "tco"), ((-a, a, 0), -Y, 2 * a, 5, "tococtoc")]
    for o, d, L, sem, formas in paños:
        a0, a1 = {1: (ESQ, 0), 2: (0, ESQ), 3: (ESQ, 0), 4: (0, ESQ), 5: (ESQ, ESQ)}[sem]      # qué puntas son esquina
        o = V(o)
        if sem == 1:
            o, L = o - d * ESQ, L + ESQ
        ishigaki(m, o, d, L, PIE, 2, ancho=(.20, .38))
        muro(m, o + V(d) * a0, d, L - a0 - a1, sem, formas, CAIDO if sem == 1 else None)
    o, d, L = frente_izquierdo()
    muro(suelta, o + d * CAIDO[0], d, CAIDO[1] - CAIDO[0], 1, "t", postes=False)
    for sx, sy in ((-1, -1), (1, -1), (-1, 1)):
        esquina(m, sx * a, sy * a, sx, sy, PIE, 3)
        J.oni(m, (sx * (a - .082), sy * (a - .082) + .02, ALERO + .075), (0, sy, 0), .115, CENIZA)


def armar():
    m, suelta, golpe, fuego = Malla(7300), Malla(7301), Malla(7302), Malla(7303)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    with puesto(m, 0, 0, 0, GIRO), puesto(suelta, 0, 0, 0, GIRO):
        recinto(m, suelta); van("recinto")
        patio(m); van("patio")
        macizos(m); van("macizos")
        hojas(m)
        umbral(m); van("hojas y umbral")
        yagura_de_la_puerta(m); van("yagura")
        pie_de_torre(m); van("pie de la torre")
        torre(m); van("torre")
        escalera(m)
        cordon(m); van("escalera y soga")
        torrecita(m); van("torrecita")
        puesto_del_general(m); van("puesto")
        banderas(m); van("banderas")
        LUGARES["bandera"] = mastil(m); van("mástil")
        pino(m, -.36, .88, PATIO, 1.30); van("pino")
        armas(m); van("armas")
        paños_muro(m); van("paños")
        tate(m); van("escudo")
        aros(m)
        LUGARES["Antorcha1"] = brasero(m, PUERTA[0] - .36, -1.475)
        LUGARES["Antorcha2"] = brasero(m, PUERTA[0] + .345, -1.440); van("aros y braseros")
        afuera(m); van("afuera")
    for q, f in ((golpe, golpes), (fuego, incendio)):
        with puesto(q, 0, 0, 0, GIRO):
            f(q)
    G = O.en(0, 0, GIRO)                       # de dónde sale el humo y el fuego: de los agujeros
    LUGARES.update({"fuego_1": G @ V((PUERTA[0] + .17, PUERTA[1] - .13, PISO_P + .50)), "fuego_2": G @ V((TORRE[0] - .16, TORRE[1] - .37, E2 + .12)), "fuego_3": G @ V((TORRE[0] + .02, TORRE[1] - .12, E3 + .25))})
    print("  " + ", ".join(cuenta), flush=True)
    for q in (m, suelta, golpe, fuego):
        O.cerrar(q, 7, .010, rayos=32)
    golpe.paneles = fuego.paneles = []
    return {"fuerte": m, "sano_muro": suelta, "dano1_golpes": golpe, "dano2_incendio": fuego}


def bandera():
    ob.bandera(l=1.12, h=.45, reg="insignia", cola=.10).objeto("bandera", "normando_viento").location = LUGARES["bandera"] + V((.018, 0, 0))


if __name__ == "__main__":
    import fuerte_obra
    # la bandera cae con su palo; las llamas se apagan apenas se mueve lo suyo
    fuerte_obra.PRENDIDOS = lambda: {"bandera": (LUGARES["bandera"], True), **{n: (LUGARES[n], False) for n in ("Antorcha1", "Antorcha2")}}
    obras = taller.con_obra({"fuerte": fuerte_obra}, sys.modules[__name__], J, W, O, ob)
    ARMAS[:] = [(globals()[f.__name__], *q) for f, *q in ARMAS]      # la lista tenía las de antes de que la obra las envolviera
    taller.sacar("japonesa_fuerte", armar, (1024, 1024), 7, extras=bandera, salida=etnia.carpeta(D), obras=obras)
    taller.anotar("edificios/edificio5_etnia7.tscn", {k: v for k, v in LUGARES.items() if k != "bandera" and not k.startswith("fuego_")})
