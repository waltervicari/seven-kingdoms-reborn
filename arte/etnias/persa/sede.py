"""La sede del poder persa, de 4x4: el palacio de adoración de I_FIRM.RES (la sede persa) y de su lámina, donde se le reza al Gran Sanador.

La silueta es la del dibujo del mapa: un cubo claro, ancho y de techo hundido, con almenas del reino en todo el borde; al frente, entre dos pilares, cuatro
columnas de capitel gordo y arriba el abanico calado; todo sobre una plataforma con escaleras en rampa, y adelante dos pedestales blancos en escalones.
No tiene nada de lo que hace fuerte a su fuerte: ni recinto, ni torres redondas, ni armas gigantes, ni escudo.
De la lámina: la piedra ocre, los paños granates y verde agua, los capiteles dorados en espiral, y el fuego de los pedestales, que se prende cuando hay
gente rezando (la escena, nodo Trabajando). El dios es el del juego (PEHEALER): barba negra, tiara de oro, alas blancas abiertas y la luz celeste en las
manos; está en ladrillo vidriado en el medio de la escalera y en la pared del este, y su disco con alas, de bronce, arriba de las columnas.
Lo que ya hace el fuerte (almenas, paños vidriados, arqueros, león, escombros) se le pide a fuerte.py. Lo de la época está escrito de memoria.

Todo se arma derecho, con el frente al sur, y se gira GIRO grados. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import fuerte as F  # noqa: E402    deja puestos, además, los tres arreglos de la malla que hacen falta con este atlas
import malla  # noqa: E402
import objetos as ob  # noqa: E402
import obra as O  # noqa: E402
import partes as S  # noqa: E402
import taller  # noqa: E402
from fuerte import almena, base, cerca, escombros, puesto, vidriado  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, uvr  # noqa: E402

GIRO = -26
HP = .50                                                   # el piso de la plataforma
PX0, PX1, PY0, PY1 = -1.42, 1.36, -.96, 1.34               # la plataforma
BX0, BX1, BY0, BY1 = -1.20, 1.12, -.58, 1.16               # el cuerpo
NX0, NX1 = -.86, .78                                       # la nave: el medio de cada pilar
CX = (NX0 + NX1) / 2
ZALA, ZF, ZNAVE = 1.80, .135, 2.44                         # hasta dónde van las paredes de las alas, el alto del friso, y el borde de la nave
ES0, ES1, EY = -.36, .26, -1.33                            # la escalera: el descanso y la cara de afuera
ESD, ESI = .92, -1.10                                      # dónde terminan las dos bajadas
PASOS = 7

PIEDRA = (.74, .54, .30)                                   # la piedra ocre de la lámina, con «yeso»
CLARA = (.93, .72, .44)                                   # pilares y pilastras, lo más claro de las paredes
BLANCA = (1.10, 1.07, 1.00)                                # los pedestales y las columnas
GRANATE = (.42, .235, .245)                                # sobre «adobe»: el ladrillo granate de la lámina
SOLADO = (.58, .43, .26)
ORO = (.62, .46, .30)
NEGRO = F.NEGRA


def hiladas(z0, z1, alto=.17):
    n = max(1, round((z1 - z0) / cerca(alto, alto * 2.2)))
    return [z0 + (z1 - z0) * i / n for i in range(n + 1)]


@pieza
def fila(m, o, d, L, z, alto, fondo, largo=.24, sale=0.0, tono=PIEDRA, reg="yeso", bisel=.009, vista=True):
    """Una hilada de bloques apoyada en la cara de una pared: la cornisa, el borde de la plataforma, el zócalo."""
    n = V(d).cross(ARRIBA)
    k = max(1, round(L / cerca(largo, largo * 2.6)))
    corte = [0, *sorted((i + m.r.uniform(-.14, .14)) / k for i in range(1, k)), 1]
    for a, b in zip(corte, corte[1:]):
        m.bloque(V(o) + V(d) * (L * (a + b) / 2) + n * (sale - fondo / 2) + ARRIBA * z, (L * (b - a) - cerca(.004, 0), fondo, alto), reg, bisel if vista else 0, F.giro_de(V(d)), jit=cerca(.003, 0),
                 tono=por(tono, m.r.uniform(.88, 1.08)), sin=("y+",))


def faja(m, o, d, L, z, alto=ZF, sale=.012, tono=1.05):
    """El friso verde agua con rosetas, sobre una sola pared. z = su borde de arriba."""
    n = V(d).cross(ARRIBA)
    k = max(1, round(L * S.FRISO_ALTO / alto * 7)) / 7
    q = [V(o) + V(d) * a + ARRIBA * b + n * sale for a, b in ((0, z - alto), (L, z - alto), (L, z), (0, z))]
    m.cara(q, [uvr("azulejo", *p) for p in ((0, .2125), (k, .2125), (k, .001), (0, .001))], n, (tono,) * 3)


# ---------- la plataforma ----------
@pieza
def plataforma(m):
    """El basamento: paños de ladrillo granate entre pilastras de piedra, con su zócalo y su borde, y arriba el piso de losas."""
    w, d = PX1 - PX0, PY1 - PY0
    for k, (o, dr, L) in enumerate(O.lados(w, d, (PX0 + PX1) / 2, (PY0 + PY1) / 2)):
        vista = k != 2
        n, p = base(o, dr)
        c = max(2, round(L / .46))
        fila(m, o, dr, L, .045, .13, .09, .30, .045, por(PIEDRA, .86), vista=vista)
        fila(m, o, dr, L, HP - .035, .080, .16, .26, .040, CLARA, vista=vista)
        for i in range(c):
            a, b = L * i / c, L * (i + 1) / c
            u = m.r.uniform(0, 4)
            m.cara([p(a, .09), p(b, .09), p(b, HP - .07), p(a, HP - .07)], [uvr("adobe", u + x, y) for x, y in ((0, .36), (b - a, .36), (b - a, .02), (0, .02))], n, por(GRANATE, m.r.uniform(.9, 1.12)))
        for i in range(c + 1):
            x = max(.045, min(L - .045, L * i / c))
            m.viga(p(x, .09, .004), p(x, HP - .06, .004), .085, .044, arriba=n, reg="yeso", tono=por(PIEDRA, m.r.uniform(.88, 1.04)), bisel=.15, caps=False, oculta=-n)
    nx, ny = cerca(11, 5), cerca(9, 4)
    X = lambda i: PX0 + .10 + (w - .20) * i / nx
    Y = lambda j: PY0 + .10 + (d - .20) * j / ny
    for i in range(nx):
        for j in range(ny):
            if BX0 + .02 < X(i) and X(i + 1) < BX1 - .02 and BY0 + .42 < Y(j) and Y(j + 1) < BY1 - .02:
                continue                                   # abajo del cuerpo no se ve nada
            e, z = cerca(.004, 0), HP + cerca(m.r.uniform(-.004, .004), 0)
            q = [(X(i) + e, Y(j) + e), (X(i + 1) - e, Y(j) + e), (X(i + 1) - e, Y(j + 1) - e), (X(i) + e, Y(j + 1) - e)]
            u, v = m.r.uniform(.01, .30), m.r.uniform(.01, .14)
            m.cara([V((x, y, z)) for x, y in q], [uvr("yeso", u + a, v + b) for a, b in ((0, .25), (.28, .25), (.28, 0), (0, 0))], ARRIBA, por(SOLADO, m.r.uniform(.82, 1.12)))
    if not malla.BAJO:                                     # la junta
        m.cara([V((x, y, HP - .006)) for x, y in ((PX0 + .08, PY0 + .08), (PX1 - .08, PY0 + .08), (PX1 - .08, PY1 - .08), (PX0 + .08, PY1 - .08))], [uvr("yeso", .1, .1)] * 4, ARRIBA, por(SOLADO, .45))


def rampa(x):
    """A qué altura va el escalón en x, en la escalera del frente."""
    if ES0 <= x <= ES1:
        return HP
    t = (ESD - x) / (ESD - ES1) if x > ES1 else (x - ESI) / (ES0 - ESI)
    return HP * max(0, min(1, t))


@pieza
def escalera_frente(m):
    """Dos bajadas que arrancan del mismo descanso, pegadas al frente, como en el dibujo; el antepecho de afuera acompaña la rampa con el borde del reino."""
    n_, p = base((0, EY, 0), (1, 0, 0))
    y0, y1 = EY + .06, PY0 + .02
    prof, ym = y1 - y0, (y0 + y1) / 2
    k = cerca(PASOS, 5)
    for a, b in ((ES1, ESD), (ES0, ESI)):
        for i in range(k):
            x, z, l = a + (b - a) * (i + .5) / k, HP * (k - i) / (k + 1), abs(b - a) / k
            m.bloque((x, ym, z / 2), (l + .004, prof, z), "yeso", .009, tono=por(PIEDRA, m.r.uniform(.94, 1.14)), jit=cerca(.002, 0), sin=("z-", "y+", "x-" if b > a else "x+"))
    m.bloque(((ES0 + ES1) / 2, ym, HP / 2 - .002), (ES1 - ES0 + .004, prof, HP), "yeso", .009, tono=por(SOLADO, 1.25), sin=("z-", "y+"))
    al = lambda x: rampa(x) + .085                         # el antepecho
    pts = [(ESI - .02, 0), (ESD + .02, 0), (ESD + .02, al(ESD)), (ES1 + .02, al(ES1)), (ES0 - .02, al(ES0)), (ESI - .02, al(ESI))]
    for sg, y in ((1, EY), (-1, EY + .07)):
        nn = V((0, -sg, 0))
        for i0, i1, i2, i3 in ((ESI - .02, ES0 - .02, ES0 - .02, ESI - .02), (ES0 - .02, ES1 + .02, ES1 + .02, ES0 - .02), (ES1 + .02, ESD + .02, ESD + .02, ES1 + .02)):
            m.cara([V((i0, y, 0)), V((i1, y, 0)), V((i2, y, al(i2))), V((i3, y, al(i3)))], [uvr("adobe", 2 + i0, .58), uvr("adobe", 2 + i1, .58), uvr("adobe", 2 + i2, .58 - al(i2)), uvr("adobe", 2 + i3, .58 - al(i3))], nn, por(S.LADRILLO_TURQUI, (.95, .72, .72)) if sg > 0 else PIEDRA)
    m.bloque(((ESI + ESD) / 2, EY - .012, .030), (ESD - ESI + .10, .075, .075), "yeso", .010, tono=por(PIEDRA, .9), sin=("z-",))
    for (xa, za), (xb, zb) in zip(pts[2:], pts[3:]):       # el marco de piedra, y arriba el borde pintado en escalones
        a, b = V((xa, EY + .035, za - .028)), V((xb, EY + .035, zb - .028))
        m.viga(a, b, .105, .056, reg="yeso", tono=por(CLARA, m.r.uniform(.95, 1.05)), bisel=.14)
        L = (b - a).length
        c = max(2, round(L / cerca(.095, .24)))
        for i in range(c):
            q = a.lerp(b, (i + .5) / c) + ARRIBA * .054
            m.bloque(q, (L / c * .74, .070, .062), "pintado", .007, tono=por(S.REINO, m.r.uniform(.90, 1.08)), sin=("z-",))
    for x in (ESI - .02, ESD + .02):
        m.bloque((x, EY + .035, .085), (.115, .12, .17), "yeso", .012, tono=CLARA, sin=("z-",))
        m.bloque((x, EY + .035, .195), (.075, .08, .055), "pintado", .007, tono=S.REINO, sin=("z-",))
    f = lambda x, z, c=0.0: p(x, z, c)
    for x in (ES0 - .02, ES1 + .02):                       # las dos pilastras que encierran al dios
        m.viga(f(x, .06, .004), f(x, HP + .03, .004), .050, .030, arriba=n_, reg="yeso", tono=CLARA, bisel=.15, caps=False, oculta=-n_)
    sanador(m, f, (ES0 + ES1) / 2, .085, .50)
    for sg, x, xf in ((1, .52, ES1 + .02), (-1, -.66, ES0 - .02)):
        F.leon(m, f, x, .095, .27, sg)
        if not malla.BAJO:
            for a, r in ((x - sg * .155, .038), (x + sg * .20, .026)):       # rosetas sueltas en el paño
                roseta(m, f(a, min(.30, rampa(a) - .08), .004), n_, r)


@pieza
def roseta(m, c, n, r, petalo=(1.05, 1.02, .92)):
    c, n = V(c), V(n)
    a = n.cross(ARRIBA).normalized()
    b = a.cross(n)
    for i in range(8):
        t = math.pi * i / 4
        u, v = a * math.cos(t) + b * math.sin(t), a * math.cos(t + 1.57) + b * math.sin(t + 1.57)
        m.cara([c + n * .004 + u * r * .2, c + n * .008 + u * r * .75 + v * r * .24, c + n * .006 + u * r, c + n * .008 + u * r * .75 - v * r * .24], [uvr("yeso", .1, .1)] * 4, n, petalo)
    m.cara([c + n * .012 + (a * math.cos(t) + b * math.sin(t)) * r * .24 for t in (math.pi * i / 3 for i in range(6))], [uvr("yeso", .1, .1)] * 6, n, (.86, .55, .18))


@pieza
def sanador(m, p, x, z, w):
    """El Gran Sanador, de frente, como en el juego: tiara de oro, barba negra, las alas levantadas y la luz celeste en las manos. w = de punta a punta."""
    T = lambda q, s=1: [(x + s * a * w, z + b * w) for a, b in q]
    piel, barba, pluma, oro, manto = (.80, .56, .40), (.115, .085, .075), (1.10, 1.08, 1.02), (.98, .66, .20), (.62, .36, .22)
    pl = lambda q, t, c, can=0, s=1, reg="yeso": F._plano(m, p, T(q, s), por(t, m.r.uniform(.95, 1.05)), c + .004, reg, canto=.012 * can)
    for s in (-1, 1):
        filas = ((7, .37, .0, 1.0), (5, .24, .006, .84), (4, .14, .012, .98)) if not malla.BAJO else ((4, .36, .0, 1.0), (3, .20, .006, .84))
        for c, largo, sube, tt in filas:                   # tres vueltas de plumas, abiertas como un abanico desde el hombro
            for i in range(c):
                t0 = math.radians(60 - 76 * i / (c - 1))
                ox, oz = .10 + .10 * (1 - i / (c - 1)) , .47 + .13 * (1 - i / (c - 1))
                dx, dz = math.cos(t0), math.sin(t0)
                g = largo * (.36 if malla.BAJO else .20) * (1.0 if largo > .2 else 1.5)
                L_ = largo * (1 - .22 * i / (c - 1))
                pl([(ox + dz * g * .3, oz - dx * g * .3), (ox + dx * L_ * .8 + dz * g * .5, oz + dz * L_ * .8 - dx * g * .5), (ox + dx * L_, oz + dz * L_), (ox + dx * L_ * .8 - dz * g * .5, oz + dz * L_ * .8 + dx * g * .5), (ox - dz * g * .3, oz + dx * g * .3)],
                   por(pluma, tt * (1.0 if i % 2 else .80)), .004 + sube + .0012 * i, 0, s)
        pl([(.06, .44), (.12, .53), (.20, .62), (.17, .52), (.10, .42)], por(pluma, .9), .022, 0, s)             # el hueso del ala
        pl([(.075, .40), (.135, .43), (.205, .27), (.150, .24)], piel, .026, 1, s)                     # el brazo, y el antebrazo hacia adelante
        pl([(.150, .24), (.205, .275), (.285, .235), (.265, .175)], por(piel, 1.08), .030, 1, s)
        pl([(.225, .19), (.250, .255), (.280, .242), (.262, .176)], oro, .034, 0, s)
        pl([(.270, .175), (.290, .245), (.335, .225), (.325, .175)], por(piel, 1.1), .032, 0, s)
        pl([(.305, .20), (.340, .285), (.375, .20), (.340, .115)], (.62, 1.35, 1.60), .036, 0, s)     # la luz
    pl([(-.13, .0), (.13, .0), (.10, .20), (-.10, .20)], manto, .020, 1)
    for a in cerca((-.085, -.030, .025, .080), ()):
        pl([(a, .01), (a + .016, .01), (a * .8 + .012, .19), (a * .8, .19)], por(manto, 1.7), .023)
    pl([(-.10, .19), (.10, .19), (.135, .43), (-.135, .43)], piel, .024, 1)
    pl([(-.108, .185), (.108, .185), (.104, .222), (-.104, .222)], oro, .028)
    pl([(-.055, .44), (.055, .44), (.060, .56), (-.060, .56)], por(piel, 1.08), .034, 1)
    pl([(-.070, .33), (.070, .33), (.066, .475), (-.066, .475)], barba, .038, 1)
    pl([(-.020, .275), (.020, .275), (.060, .34), (-.060, .34)], barba, .037)
    for s in cerca((-1, 1), ()):
        pl([(.012, .500), (.046, .500), (.046, .516), (.012, .520)], barba, .037, 0, s)
        pl([(.052, .44), (.080, .43), (.076, .56), (.056, .56)], barba, .036, 0, s)
    pl([(-.066, .55), (.066, .55), (.078, .70), (-.078, .70)], oro, .040, 1)
    pl([(-.080, .69), (.080, .69), (.050, .735), (-.050, .735)], por(oro, .8), .038)
    if not malla.BAJO:
        pl([(-.068, .585), (.068, .585), (.070, .605), (-.070, .605)], (.60, .30, .12), .043)


@pieza
def escalera_este(m):
    """La del costado: sube contra la plataforma, de sur a norte, y se llega al piso por atrás."""
    x0, x1, ya, yb, k = PX1 - .02, PX1 + .24, -.56, .52, cerca(8, 5)
    for i in range(k):
        z, l = HP * (i + 1) / (k + 1), (yb - ya) / k
        m.bloque(((x0 + x1) / 2, ya + l * (i + .5), z / 2), (x1 - x0, l + .004, z), "yeso", .009, tono=por(PIEDRA, m.r.uniform(.78, .98)), jit=cerca(.002, 0), sin=("z-", "x-", "y+"))
    m.bloque(((x0 + x1) / 2, yb + .15, HP / 2), (x1 - x0, .30, HP + .002), "yeso", .010, tono=por(PIEDRA, .86), sin=("z-", "x-", "y-"))
    a, b = V((x1 + .012, ya - .02, .075)), V((x1 + .012, yb + .02, HP + .055))
    m.viga(a, b, .050, .085, reg="adobe", tono=por(GRANATE, 1.25), bisel=.12)
    m.viga(b, b + V((0, .29, 0)), .050, .085, reg="adobe", tono=por(GRANATE, 1.15), bisel=.12)


@pieza
def pedestal(m, x, y, clave):
    """El altar del fuego: una escalera blanca de escalones que se angostan y, arriba, el cuenco. Devuelve de dónde sale la llama."""
    w, k, largo, alto = .27, cerca(8, 5), .37, .92
    t = BLANCA
    for i in range(k):
        z, l = alto * (i + 1) / (k + 1), largo / k
        m.bloque((x, y - largo + l * (i + .5), z / 2), (w * (1 - .16 * i / k), l + .004, z), "yeso", .013, tono=por(t, m.r.uniform(.88, 1.04)), jit=cerca(.003, 0), sin=("z-", "y+"))
    for z0, z1, a, b in ((0, .34, .29, .25), (.34, .66, .26, .235), (.66, alto - .05, .235, .225), (alto - .05, alto, .30, .29)):
        m.bloque((x, y + .10, (z0 + z1) / 2), (a, b, z1 - z0 - .003), "yeso", .013, m.r.uniform(-.02, .02), tono=por(t, m.r.uniform(.84, 1.02)), jit=cerca(.004, 0), sin=("z-",))
    c = V((x, y + .10, alto))
    m.torno(c, [(.075, 0), (.050, .022), (.050, .040), (.112, .085), (.138, .140), (.128, .180), (.108, .180), (.095, .150), (.001, .140)], 16, "yeso", por(t, 1.02))
    m.torno(c + ARRIBA * .128, [(.139, 0), (.145, .012), (.139, .024)], 16, "bronce", por(F.BRONCE, 2.0))
    for i in range(cerca(9, 5)):                           # el carbón
        a, r = 2.399 * i, .075 * math.sqrt(i / 9)
        m.tinte = V((.50, .42, .38)) if i % 3 else V((1.3, .55, .22))
        m.roca(c + V((math.cos(a) * r, math.sin(a) * r, .158 + .010 * (i % 2))), .028, .8, 1.0)
    m.tinte = V((1, 1, 1))
    m.mancha(c + ARRIBA * .15, "hollin", .16, 0, .6)
    m.mancha((x, y - .05, .50), "chorro", .10, .4, .6)
    return m.M @ (c + ARRIBA * .19)


# ---------- el cuerpo ----------
@pieza
def pano(m, o, d, L, c, vista=True, dios=None):
    """Una pared de las alas: el zócalo, los paños granates hundidos entre pilastras claras, con su ventana larga, y arriba el friso, la cornisa y las almenas.
    dios = en qué tramos, corridos, va el Sanador en lugar de las ventanas."""
    n, p = base(V(o) + ARRIBA * 0, d)
    z0, z1, g = HP, ZALA, .055
    fila(m, V(o), V(d), L, z0 + .055, .12, .13, .30, .026, por(CLARA, .94), vista=vista)
    dios = dios or ()
    for i in range(c):
        a, b = L * i / c, L * (i + 1) / c
        u, t = m.r.uniform(0, 4), por(GRANATE, m.r.uniform(.92, 1.10))
        if dios and dios[0] <= i <= dios[1]:
            t = por(S.LADRILLO_TURQUI, (.90, .70, .72))
        for q in range(cerca(3, 1)):                       # en tres hiladas de tono distinto
            za, zb = (z0 + (z1 - z0) * (q + e) / cerca(3, 1) for e in (0, 1))
            m.cara([p(a, za, -g), p(b, za, -g), p(b, zb, -g), p(a, zb, -g)], [uvr("adobe", u + x, y) for x, y in ((0, .02 + zb - za), (b - a, .02 + zb - za), (b - a, .02), (0, .02))], n, por(t, m.r.uniform(.92, 1.06)))
        if dios and dios[0] <= i <= dios[1]:
            continue
        x, v = (a + b) / 2, min(.095, (b - a) * .40)       # la ventana, larga y negra, en su marco
        m.cara([p(x + s * v / 2, z, -g + .004) for s, z in ((-1, .82), (1, .82), (1, 1.54), (-1, 1.54))], [uvr("hueco", *q) for q in ((.1, .1), (.2, .1), (.2, .02), (.1, .02))], n, (.8, .72, .66))
        if vista:
            for s in (-1, 1):
                m.viga(p(x + s * (v / 2 + .010), .80, -g + .006), p(x + s * (v / 2 + .010), 1.56, -g + .006), .022, .028, arriba=n, reg="yeso", tono=por(PIEDRA, m.r.uniform(.90, 1.05)), bisel=0, caps=False, oculta=-n)
            m.bloque(p(x, 1.575, -g + .012), (v + .075, .040, .034), "yeso", .005, F.giro_de(V(d)), tono=CLARA, sin=("y+",))
            m.bloque(p(x, .795, -g + .014), (v + .060, .046, .026), "yeso", .005, F.giro_de(V(d)), tono=CLARA, sin=("y+",))
    hs = hiladas(z0 + .10, z1, .24)
    for i in range(c + 1):                                 # las pilastras, de tres o cuatro piedras cada una
        if dios and dios[0] < i <= dios[1]:
            continue
        w = .115 if i in (0, c) else .075
        x = max(w / 2, min(L - w / 2, L * i / c))
        for za, zb in zip(hs, hs[1:]) if vista else ((hs[0], hs[-1]),):
            m.bloque(p(x, (za + zb) / 2, -.022), (w, .075, zb - za - cerca(.003, 0)), "yeso", .008 if vista else 0, F.giro_de(V(d)), jit=cerca(.002, 0), tono=por(CLARA, m.r.uniform(.90, 1.06)), sin=("y+", "z-", "z+") if malla.BAJO else ("y+",))
        m.bloque(p(x, z1 - .022, -.012), (w + .035, .10, .044), "yeso", .007, F.giro_de(V(d)), tono=por(CLARA, 1.06), sin=("y+",))
    if dios:
        a, b = L * dios[0] / c, L * (dios[1] + 1) / c
        w = b - a - .06
        sanador(m, lambda x, z, f=0.0: p(x, z, f - g), (a + b) / 2, .86, min(w, .78))
        for x in ((a + b) / 2 - w * .34, (a + b) / 2 + w * .34) if vista else ():
            roseta(m, p(x, .78, -g + .004), n, .050)
            roseta(m, p(x, 1.62, -g + .004), n, .050)
        roseta(m, p((a + b) / 2, 1.66, -g + .004), n, .062)
        roseta(m, p((a + b) / 2, .76, -g + .004), n, .050)
    remate(m, o, d, L, ZALA, vista)
    for x in [L * (i + .5) / c for i in range(c)]:
        m.mancha(p(x, .80, -.03), "chorro", m.r.uniform(.05, .09), .24, .7)


def remate(m, o, d, L, z, vista=True):
    """Lo de arriba de una pared: el friso de rosetas entre dos hiladas de piedra."""
    fila(m, V(o), V(d), L, z + .016, .034, .10, .30, .030, CLARA, vista=vista, bisel=.006)
    faja(m, V(o), V(d), L, z + .033 + ZF, sale=.018)
    fila(m, V(o), V(d), L, z + .033 + ZF + .024, .050, .16, .26, .050, por(CLARA, 1.05), vista=vista)


ZT = ZALA + .033 + ZF + .049                               # desde dónde salen las almenas de las alas


def almenas(m, a, b, n, z, h=.20, w=.15, g=.07, vista=True, rotas=()):
    """La fila de dientes del reino, de a hasta b."""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    for i in range(n):
        q = a.lerp(b, (i + .5) / n)
        if dict(rotas).get(i, 0) < 3:
            almena(m, V((q.x, q.y, z)), F.giro_de(d), min(w, (b - a).length / n * .90), h, g, True, vista, falta=dict(rotas).get(i, 0))


def alas(m, alto):
    """Las cuatro paredes de los costados y de atrás, sus almenas, y los dos techos bajos de troncos. alto = la malla de lo que se cae."""
    pano(m, (BX1, BY0, 0), (0, 1, 0), BY1 - BY0, 7, True, (2, 4))
    pano(m, (BX0, BY1, 0), (0, -1, 0), BY1 - BY0, 7, not malla.BAJO)
    pano(m, (BX1, BY1, 0), (-1, 0, 0), BX1 - BX0, 9, False)
    g = .035
    almenas(m, (BX1 - g, BY0 + .10, 0), (BX1 - g, BY1 - .06, 0), 10, ZT, rotas={6: 1})
    almenas(m, (BX0 + g, BY1 - .06, 0), (BX0 + g, BY0 + .10, 0), 10, ZT, rotas={3: 1}, vista=False)
    almenas(m, (BX1 - .06, BY1 - g, 0), (NX1 + .05, BY1 - g, 0), 2, ZT, vista=False)
    almenas(m, (NX0 - .05, BY1 - g, 0), (BX0 + .06, BY1 - g, 0), 2, ZT, vista=False)
    for x0, x1, esq, malla_ in ((BX0, NX0 - .085, BX0, m), (NX1 + .085, BX1, BX1, alto)):
        L = x1 - x0
        n, p = base((x0, BY0, 0), (1, 0, 0))
        frente_ala(m, x0, L)
        remate(m, (x0, BY0, 0), (1, 0, 0), L, ZALA)
        almenas(malla_, (x0 + .01, BY0 + g, 0), (x1 - .01, BY0 + g, 0), 2, ZT, rotas={})
        techo_ala(m, x0, x1)


@pieza
def frente_ala(m, x0, L):
    """El frente angosto de cada ala: un guardia en ladrillo vidriado, como los del fuerte, entre dos pilastras altas."""
    n, p = base((x0, BY0, 0), (1, 0, 0))
    g, cx = .040, L / 2
    m.cara([p(0, HP, -g), p(L, HP, -g), p(L, ZALA, -g), p(0, ZALA, -g)], [uvr("adobe", *q) for q in ((1, .60), (1 + L, .60), (1 + L, .02), (1, .02))], n, GRANATE)
    fila(m, (x0, BY0, 0), (1, 0, 0), L, HP + .055, .12, .12, .30, .026, por(CLARA, .94))
    for x in (.050, L - .040):
        for za, zb in zip(hiladas(HP + .11, ZALA, .24), hiladas(HP + .11, ZALA, .24)[1:]):
            m.bloque(p(x, (za + zb) / 2, -.018), (.080, .075, zb - za - cerca(.003, 0)), "yeso", .008, tono=por(CLARA, m.r.uniform(.90, 1.06)), jit=cerca(.002, 0), sin=("y+",))
    q = lambda a, b, c=0.0: p(a, b, c - g)
    vidriado(m, q, cx - .082, cx + .092, .68, 1.38, .016)
    F.arquero(m, q, cx + .002, .72, .50, 1 if x0 > 0 else -1)
    roseta(m, q(cx + .005, 1.31, .012), n, .040)
    m.cara([q(cx + s * .034, z, .004) for s, z in ((-1, 1.46), (1, 1.46), (1, 1.70), (-1, 1.70))], [uvr("hueco", .1, .05)] * 4, n, (.8, .72, .66))


@pieza
def techo_ala(m, x0, x1):
    """El techo de un ala: hundido detrás de las almenas, de troncos de cedro pegados sobre el barro, como las rayas oscuras del dibujo."""
    z, y0, y1 = ZT - .07, BY0 + .07, BY1 - .07
    S.piso(m, x1 - x0 + .06, y1 - y0 + .04, z, por(S.PISO, 1.1), (x0 + x1) / 2, (y0 + y1) / 2)      # se mete abajo del muro de la nave
    for x, s in ((x0 + .07 if x0 < 0 else x1 - .07, 1 if x0 < 0 else -1),):
        m.cara([V((x, y0, z)), V((x, y1, z)), V((x, y1, ZT)), V((x, y0, ZT))], [uvr("yeso", .1, .1), uvr("yeso", .3, .1), uvr("yeso", .3, .02), uvr("yeso", .1, .02)], (s, 0, 0), por(PIEDRA, .8))
    k = cerca(13, 7)
    for i in range(k):
        y = y0 + (y1 - y0) * (i + .5) / k
        t = m.r.uniform(.62, .95)
        m.tubo((x0 + .05, y + m.r.uniform(-.01, .01), z + .022), (x1 - .05, y + m.r.uniform(-.01, .01), z + .022), .030, .028, cerca(6, 4), tono=por(F.CEDRO, t), caps=(False, False))


QUIEBRE = 1.85                                             # por dónde se parte el pilar del este, dañado


@pieza
def pilar(m, x, y, z0, z1, w=.17, f=.24, vista=True, alto=None):
    """Uno de los dos pilares altos del frente: piedras grandes, con su base y su cabeza en escalones. alto = la malla de la mitad de arriba,
    si es el que se parte con el daño."""
    zs = hiladas(z0 + .10, z1 - .08, .23)
    if vista:                                              # rosetas de oro, una cada dos piedras
        for i in range(1, len(zs) - 1, 2):
            roseta(alto if alto and zs[i] > QUIEBRE else m, (x, y - f / 2 - .001, (zs[i] + zs[i + 1]) / 2), (0, -1, 0), .042, (.92, .60, .20))
    m.bloque((x, y, z0 + .05), (w + .06, f + .06, .10), "yeso", .013, tono=por(CLARA, .92), sin=("z-",))
    arriba = []
    for a, b in zip(zs, zs[1:]):
        q = (x, y, (a + b) / 2), (w, f, b - a - cerca(.003, 0)), "yeso", .012 if vista else 0
        k = dict(jit=cerca(.003, 0), tono=por(CLARA, m.r.uniform(.90, 1.08)), sin=("z-", "z+") if malla.BAJO else ())
        if alto and a > QUIEBRE:
            arriba.append((q, k))
        else:
            m.bloque(*q, **k)
    arriba += [(((x, y, z1 - .055), (w + .035, f + .035, .05), "yeso", .008), dict(tono=por(CLARA, 1.05))), (((x, y, z1 - .010), (w + .075, f + .075, .045), "yeso", .010), dict(tono=por(CLARA, 1.10)))]
    punta_de_pilar(alto or m, arriba)


def punta_de_pilar(m, piedras):
    """Aparte, para que la obra sepa qué es también en la malla de lo que se cae."""
    for q, k in piedras:
        m.bloque(*q, **k)


ZC = 1.62                                                  # donde termina el capitel


@pieza
def columna(m, x, y, z0, z1):
    """Las del frente: la campana al pie, la caña acanalada y el capitel de la lámina, dos bollos con espirales de oro, con la ménsula que se abre."""
    h, c, n = z1 - z0, V((x, y, z0)), cerca(20, 8)
    m.bloque(c + ARRIBA * .022, (.17, .17, .044), "yeso", .008, tono=por(BLANCA, .90), sin=("z-",))
    m.torno(c + ARRIBA * .044, [(.078, 0), (.074, .028), (.056, .066), (.050, .086)], 14, "yeso", por(BLANCA, .98))
    za, zb = .13, h - .330
    m.grilla(lambda i, j: (c + V((math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n), 0)) * ((.046 - .008 * j) * (1 if i % 2 or malla.BAJO else .86)) + ARRIBA * (za + (zb - za) * j), uvr("yeso", .02 + .28 * i / n, .02 + .38 * (1 - j)), por(BLANCA, 1.04 if i % 2 or malla.BAJO else .74)),
             n, 1, hacia=lambda p: V((p[0] - x, p[1] - y, 0)))
    for k, (z, r, al) in enumerate(((h - .335, .064, .105), (h - .225, .080, .125))):
        m.torno(c + ARRIBA * z, [(r * .66, 0), (r, al * .30), (r * 1.03, al * .55), (r * .80, al * .88), (r * .62, al)], 14, "yeso", por(BLANCA, 1.03))
        for q in range(cerca(7, 0)):                       # las espirales
            a0 = 2 * math.pi * q / 7
            pts = [c + ARRIBA * (z + al * (.10 + .80 * s)) + V((math.cos(a0 + 1.5 * s), math.sin(a0 + 1.5 * s), 0)) * (r * (.84 + .22 * math.sin(math.pi * (.10 + .80 * s)))) for s in (0, .35, .68, 1)]
            for a, b in zip(pts, pts[1:]):
                m.tubo(a, b, .0085, .0085, 4, reg="bronce", tono=por(ORO, 2.6), caps=(False, False))
        m.torno(c + ARRIBA * (z + al - .008), [(r * .70, 0), (r * .78, .008), (r * .70, .016)], 12, "bronce", por(ORO, 2.4))
    for z, a in ((h - .075, .13), (h - .030, .20)):        # la ménsula
        m.bloque(c + ARRIBA * (z), (a, .125, .048), "yeso", .008, tono=por(CLARA, 1.04))


@pieza
def abanico(m):
    """El sol calado de arriba del pórtico: un paño de piedra abierto de lado a lado, con los rayos, por donde se ve el cielo."""
    x0, x1, y, z0, z1, e = NX0 + .085, NX1 - .085, BY0 - .02, 1.905, 2.330, .085
    L, cx, z = x1 - x0, CX, z0 + .035
    rx, rz, k = L / 2 - .06, z1 - z0 - .075, cerca(18, 8)
    arco = [(cx + rx * math.cos(math.pi * i / k), z + rz * math.sin(math.pi * i / k) ** .85) for i in range(k + 1)]
    for sg, yy in ((-1, y - e / 2), (1, y + e / 2)):       # las enjutas, adelante y atrás
        m.grilla(lambda i, j: (V((arco[i][0], yy, arco[i][1] + (z1 - arco[i][1]) * j)), uvr("yeso", .02 + .40 * i / k, .30 - .4 * (arco[i][1] + (z1 - arco[i][1]) * j - z0)), PIEDRA), k, 1, hacia=(0, sg, 0))
        for a, b in ((x0, cx - rx), (cx + rx, x1)):
            m.cara([V((a, yy, z0)), V((b, yy, z0)), V((b, yy, z1)), V((a, yy, z1))], [uvr("yeso", .1, .3), uvr("yeso", .15, .3), uvr("yeso", .15, .02), uvr("yeso", .1, .02)], (0, sg, 0), PIEDRA)
    m.grilla(lambda i, j: (V((arco[i][0], y - e / 2 + e * j, arco[i][1])), uvr("yeso", .02 + .4 * i / k, .1 + e * j), por(PIEDRA, .72)), k, 1, hacia=lambda p: V((cx - p[0], 0, z - p[2])))
    m.bloque((cx, y, z0 + .016), (L, e + .02, .044), "yeso", .008, tono=por(CLARA, 1.02))
    n = cerca(9, 7)
    for i in range(n):
        a = math.pi * (i + .5) / n
        q = lambda r: V((cx + rx * r * math.cos(a), y, z + rz * r * math.sin(a) ** .85))
        m.viga(q(.20), q(1.0), .034, .055, arriba=(0, -1, 0), reg="yeso", tono=por(CLARA, m.r.uniform(.94, 1.08)), bisel=.15, caps=False, afinar=1.7)
    m.torno((cx, y + e * .55, z), [(.17, 0), (.17, .075), (.145, .100), (.10, .100), (.085, .085), (.001, .085)], cerca(20, 18), "yeso", por(CLARA, 1.08), giro=F.eje_((0, -1, 0)))
    m.bloque((cx, y, z1 + .022), (L + .02, e + .05, .050), "yeso", .009, tono=por(CLARA, 1.06))


@pieza
def disco(m, c, w):
    """El disco con alas, de bronce dorado, arriba de las columnas."""
    c, t = V(c), por(ORO, 2.7)
    m.torno(c, [(.066, 0), (.070, .016), (.052, .026), (.044, .018), (.030, .026), (.001, .032)], 16, "bronce", t, giro=F.eje_((0, -1, 0)))
    for s in (-1, 1):
        for q, (z0, l) in enumerate(((.040, 1.0), (.008, .84), (-.024, .62))):
            k = cerca(6, 3)
            for i in range(k):                             # tres vueltas de plumas parejas, que se afinan hacia la punta
                a, b = .050 + (w / 2 * l - .050) * i / k, .050 + (w / 2 * l - .050) * (i + 1) / k
                m.cara([c + V((s * x, -.010 - .004 * q, z)) for x, z in ((a, z0 - .042 + .010 * i / k), (b, z0 - .042 + .010 * (i + 1) / k), (b, z0 + .010), (a, z0 + .010))], [uvr("bronce", .1 + x, .05) for x in (0, .03, .03, 0)], (0, -1, 0), por(t, (.74, 1.04)[(i + q) % 2]))
        m.cara([c + V((s * x, -.010, z)) for x, z in ((.012, -.050), (.075, -.110), (.050, -.118), (.0, -.060))], [uvr("bronce", .1, .05)] * 4, (0, -1, 0), por(t, .8))


def nave(m, alto):
    """El medio: los dos pilares, las cuatro columnas, el friso, el abanico, los dos muros claros que cruzan el techo y el techo hundido."""
    for x in (NX0, NX1):
        pilar(m, x, BY0 + .02, HP, ZNAVE + .10, alto=alto if x == NX1 else None)
        pilar(m, x, BY1 - .09, ZT - .10, ZNAVE + .10, vista=False)
    xs = [CX + (NX1 - NX0) * f for f in (-.305, -.102, .102, .305)]
    for x in xs:
        columna(m, x, BY0 + .01, HP, ZC)
    portico(m)
    x0, L = NX0 + .085, NX1 - NX0 - .17
    fila(m, (x0, BY0 - .075, 0), (1, 0, 0), L, ZC + .040, .080, .19, .34, 0, CLARA)
    faja(m, (x0, BY0 - .060, 0), (1, 0, 0), L, ZC + .080 + .150, .150, 0)
    fila(m, (x0, BY0 - .085, 0), (1, 0, 0), L, ZC + .256, .056, .16, .26, .012, por(CLARA, 1.06))
    m.cara([V((x, BY0 + .06, z)) for x, z in ((x0, ZC), (x0 + L, ZC), (x0 + L, 1.92), (x0, 1.92))], [uvr("yeso", .1, .1), uvr("yeso", .4, .1), uvr("yeso", .4, .02), uvr("yeso", .1, .02)], (0, 1, 0), por(PIEDRA, .7))
    y = BY0 + .20                                          # lo de atrás del abanico, a oscuras: si no, se ve el pasto por adentro del edificio
    m.cara([V((x, y, z)) for x, z in ((x0 - .03, ZC), (x0 + L + .03, ZC), (x0 + L + .03, ZNAVE - .23), (x0 - .03, ZNAVE - .23))], [uvr("hueco", *q) for q in ((.1, .1), (.4, .1), (.4, .02), (.1, .02))], (0, -1, 0), (1.0, .86, .74))
    disco(m, (CX, BY0 - .068, ZC + .155), .62)
    abanico(m)
    almenas(alto, (x0 + .01, BY0 - .02, 0), (x0 + L - .01, BY0 - .02, 0), 9, ZNAVE - .062, .24, .165, .085)
    for x, s in ((NX0, -1), (NX1, 1)):                     # los dos muros claros que van de adelante a atrás
        y0, y1 = BY0 + .14, BY1 - .21
        k = cerca(6, 3)
        for i in range(k):
            a, b = y0 + (y1 - y0) * i / k, y0 + (y1 - y0) * (i + 1) / k
            m.bloque((x, (a + b) / 2, (ZT - .08 + ZNAVE - .03) / 2), (.115, b - a - .003, ZNAVE - .03 - ZT + .08), "yeso", .010, tono=por(PIEDRA, m.r.uniform(.92, 1.10)), jit=cerca(.002, 0), sin=("z-", "y-", "y+"))
            m.bloque((x, (a + b) / 2, ZNAVE), (.155, b - a - .003, .062), "yeso", .010, tono=por(CLARA, m.r.uniform(.96, 1.10)), sin=("z-", "y-", "y+"))
    y = BY1 - .035
    remate_atras(m, x0, L, y)
    techo_nave(m)


@pieza
def remate_atras(m, x0, L, y):
    m.cara([V((x0 + L, y + .035, ZT - .1)), V((x0, y + .035, ZT - .1)), V((x0, y + .035, ZNAVE - .06)), V((x0 + L, y + .035, ZNAVE - .06))], [uvr("adobe", 1 + a, b) for a, b in ((0, .4), (L, .4), (L, .02), (0, .02))], (0, 1, 0), GRANATE)
    m.cara([V((x0, y - .045, ZT)), V((x0 + L, y - .045, ZT)), V((x0 + L, y - .045, ZNAVE - .03)), V((x0, y - .045, ZNAVE - .03))], [uvr("adobe", 1 + a, b) for a, b in ((0, .4), (L, .4), (L, .02), (0, .02))], (0, -1, 0), por(PIEDRA, .8))
    fila(m, (x0 + L, y + .035, 0), (-1, 0, 0), L, ZNAVE - .050, .060, .13, .30, .020, CLARA, vista=False)
    almenas(m, (x0 + .01, y, 0), (x0 + L - .01, y, 0), 9, ZNAVE - .030, .20, .16, .070, not malla.BAJO, {6: 1})


@pieza
def portico(m):
    """Lo de atrás de las columnas: el piso, la pared granate con su puerta de piedra negra y la cortina del reino."""
    x0, x1, y0, y1 = NX0 + .06, NX1 - .06, BY0 - .10, BY0 + .40
    n, p = base((x0, y1, 0), (1, 0, 0))
    L = x1 - x0
    for a, b in ((0, L / 2), (L / 2, L)):
        m.cara([p(a, HP), p(b, HP), p(b, ZC + .1), p(a, ZC + .1)], [uvr("adobe", 1 + x, z) for x, z in ((a, .60), (b, .60), (b, .02), (a, .02))], n, por(GRANATE, .95))
    for x, s in ((x0 + .025, 1), (x1 - .025, -1)):
        m.cara([V((x, y0 + .08, HP)), V((x, y1, HP)), V((x, y1, ZC + .1)), V((x, y0 + .08, ZC + .1))], [uvr("yeso", *q) for q in ((.05, .40), (.30, .40), (.30, .02), (.05, .02))], (s, 0, 0), por(PIEDRA, .85))
    m.cara([V((x0, y0 + .16, ZC + .02)), V((x1, y0 + .16, ZC + .02)), V((x1, y1, ZC + .02)), V((x0, y1, ZC + .02))], [uvr("tabla", *q) for q in ((.1, .3), (.6, .3), (.6, .02), (.1, .02))], -ARRIBA, (.30, .24, .20))
    q = lambda x, z, c: V((CX + x, y1 - c, HP + z))
    m.cara([q(x, z, .012) for x, z in ((-.15, 0), (.15, 0), (.15, .82), (-.15, .82))], [uvr("hueco", *k) for k in ((.1, .1), (.2, .1), (.2, .02), (.1, .02))], (0, -1, 0), (.9, .8, .7))
    for s in (-1, 1):
        m.bloque(q(s * .185, .42, .02), (.075, .07, .84), "yeso", .008, tono=por(NEGRO, 1.5), sin=("z-", "y+"))
        O.colgadura(m, q(s * .10, .82, .030), (1, 0, 0), .10, .66, reg="manto", sale=.004, onda=.012, tono=1.12, vara=False, dorso=False)
        for z in (.18, .50):                               # los nichos, con su luz
            m.cara([q(s * .45 + x, z + h, .010) for x, h in ((-.075, 0), (.075, 0), (.075, .22), (-.075, .22))], [uvr("hueco", .1, .05)] * 4, (0, -1, 0), (.8, .7, .62))
    m.bloque(q(0, .87, .024), (.47, .08, .075), "yeso", .008, tono=por(NEGRO, 1.6), sin=("y+",))
    S.alfombra(m, (CX, BY0 + .13, HP + .004), .46, .26, math.pi / 2, "tapete")
    S.alfombra(m, (CX, BY0 - .24, HP + .004), .30, .22, math.pi / 2, "tapiz")


@pieza
def techo_nave(m):
    """Hundido entre los dos muros: barro apisonado, y al medio la claraboya del dibujo, dos marcos de piedra uno adentro del otro con su reja de cedro."""
    x0, x1, y0, y1, z = NX0 + .05, NX1 - .05, BY0 + .03, BY1 - .07, ZNAVE - .24
    S.piso(m, x1 - x0, y1 - y0, z, por(S.PISO, 1.45), CX, (y0 + y1) / 2)
    cy = (y0 + y1) / 2 + .02
    for w, d, h, g, t in ((1.10, 1.14, .045, .085, .92), (.76, .80, .105, .075, 1.06)):
        for (o, dr, L) in O.lados(w, d, CX, cy):
            fila(m, V(o), V(dr), L - g, z + h / 2, h, g, .28, 0, por(PIEDRA, t))
    m.cara([V((CX + a * .31, cy + b * .33, z + .020)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("hueco", *q) for q in ((.1, .1), (.4, .1), (.4, .02), (.1, .02))], ARRIBA, (.8, .72, .66))
    for i in range(cerca(6, 3)):
        x = CX - .31 + .62 * (i + .5) / cerca(6, 3)
        m.viga((x, cy - .335, z + .075), (x, cy + .335, z + .075), .034, .030, tono=por(F.CEDRO, m.r.uniform(.7, .95)), caps=False, bisel=0 if malla.BAJO else .15)
    for i in range(cerca(4, 2)):
        y = cy - .33 + .66 * (i + .5) / cerca(4, 2)
        m.viga((CX - .31, y, z + .098), (CX + .31, y, z + .098), .028, .022, tono=por(F.CEDRO, m.r.uniform(.8, 1.05)), caps=False, bisel=0)
    for x in (x0 + .12, x1 - .12):
        S.tinaja(m, (x, y0 + .16, z), .045, x < 0)


# ---------- lo de alrededor ----------
@pieza
def cipres(m, x, y, h):
    """Un ciprés en su tinaja de piedra: el árbol de los relieves de Persépolis."""
    m.torno((x, y, HP), [(.050, 0), (.075, .05), (.082, .10), (.068, .105), (.001, .095)], 10, "yeso", por(PIEDRA, 1.0))
    c, n, k = V((x, y, HP + .13)), cerca(9, 6), cerca(7, 4)
    perf = lambda t: .070 * math.sin(math.pi * min(1, .16 + .84 * t) ** .72) ** .8 + .004
    m.tubo((x, y, HP + .09), (x, y, HP + .17), .012, .012, 5)
    m.grilla(lambda i, j: (c + V((math.cos(2 * math.pi * (i + .5 * (j % 2)) / n), math.sin(2 * math.pi * (i + .5 * (j % 2)) / n), 0)) * (perf(j / k) * (1 + .22 * math.sin(i * 2.6 + j * 4.1) * (i % n > 0))) + ARRIBA * (h * j / k), uvr("hoja", .02 + .2 * i / n, .02 + .2 * (1 - j / k)), por((.34, .52, .22), .72 + .5 * j / k)),
             n, k, hacia=lambda p: V((p[0] - x, p[1] - y, .02)))


def ofrendas(m):
    """Lo que trae la gente: cántaros, telas dobladas, canastos y unas lámparas en el piso de la plataforma."""
    for x, y, r, v in ((-1.30, -.80, .060, True), (-1.20, -.86, .044, False), (1.24, -.78, .055, False), (1.14, -.84, .042, True), (1.26, -.65, .038, True), (-1.31, .92, .055, False)):
        S.tinaja(m, (x, y, HP), r, v)
    for x, y, h in ((-1.31, -.42, .62), (1.25, 1.16, .60), (-1.31, .30, .56)):
        cipres(m, x, y, h)
    for x in (-.60, .52):                                  # pebeteros a los lados del pórtico
        m.torno((x, -.83, HP), [(.050, 0), (.040, .016), (.012, .040), (.012, .20), (.040, .235), (.046, .260), (.030, .262), (.001, .255)], 10, "bronce", por(ORO, 2.0))
    for i, (x, y) in enumerate(((-.90, -1.50), (-.78, -1.56), (.62, -1.48), (.05, -1.50), (.14, -1.55))):
        S.tinaja(m, (x, y, 0), .050 - .006 * (i % 3), i % 2 == 0)
    S.rollo(m, (.34, -1.50, .030), (.56, -1.55, .030), .032, "tapete")


@pieza
def alrededor(m):
    for _ in range(cerca(12, 8)):
        k, s_ = m.r.randrange(4), m.r.uniform(-1, 1)
        q = [(s_ * 1.2, EY - .14), (PX1 + .34, s_), (s_ * 1.2, PY1 + .12), (PX0 - .12, s_)][k]
        for _ in range(3):
            x, y = q[0] + m.r.uniform(-.07, .07), q[1] + m.r.uniform(-.04, .04)
            if max(abs(v) for v in m.M @ V((x, y, 0))) < 1.98:
                ob.yuyo(m, (x, y, 0), m.r.uniform(.05, .11), 5)
    for x, y in ((-1.56, .10), (-1.52, .55), (-1.50, -.62), (.20, 1.46), (-.60, 1.45), (1.50, 1.10), (1.50, -.80), (-.45, -1.46)):
        m.roca((x, y, .008), m.r.uniform(.024, .046), .7, m.r.uniform(.62, .90))


# ---------- el daño ----------
def golpes(m):
    """Dañado: el frente sin dientes, la esquina del este abierta, y las piedras en la plataforma."""
    m.sembrar("golpes")
    x0, L = NX0 + .085, NX1 - NX0 - .17
    for i in range(cerca(10, 6)):
        h = m.r.uniform(.03, .13)
        m.bloque((x0 + L * (i + .5) / cerca(10, 6), BY0 - .02, ZNAVE - .062 + h / 2), (.13 * m.r.uniform(.8, 1.2), .080, h), "yeso", 0, m.r.uniform(-.1, .1), (0, m.r.uniform(-.15, .15)), tono=por(PIEDRA, m.r.uniform(.65, .95)), jit=.010, sin=("z-",))
    for x in (NX1 + .16, BX1 - .06):
        m.bloque((x, BY0 + .035, ZT + .03), (.12, .07, .07), "yeso", 0, .1, (0, .1), tono=por(PIEDRA, .8), jit=.010, sin=("z-",))
    for i in range(5):                                     # el pilar del este, partido, y sus piedras abajo
        h = (.16, .10, .20, .08, .13)[i]
        m.bloque((NX1 - .05 + .10 * (i % 2), BY0 - .06 + .075 * (i // 2), 1.98 + h / 2 - .02), (.10, .085, h), "yeso", 0, m.r.uniform(-.1, .1), (m.r.uniform(-.1, .1), m.r.uniform(-.1, .1)), tono=por(CLARA, m.r.uniform(.70, .95)), jit=.010, sin=("z-",))
    m.bloque((NX1, BY0 + .02, 1.955), (.165, .235, .05), "yeso", 0, tono=por(PIEDRA, .6), jit=.006, sin=("z-",))
    for x, y, g, k in ((.66, -.82, .5, 1.0), (.93, -.84, 1.9, .8)):
        m.bloque((x, y, HP + .075 * k), (.20 * k, .16 * k, .16 * k), "yeso", .012, g, (.35, .2), tono=por(CLARA, .92), jit=.006)
    n, p = base((BX1, BY0, 0), (0, 1, 0))
    F.desprendido(m, lambda a, b, c=0.0: p(.25 + a, 1.50 + b, c + .030), .42, .46, 13, True)
    F.desprendido(m, lambda a, b, c=0.0: p(1.52 + a, 1.02 + b, c + .030), .26, .34, 11)
    escombros(m, 1.16, 1.32, -.72, -.10, cerca(12, 8), HP, .060)
    escombros(m, -.60, .50, -.94, -.72, cerca(12, 8), HP, .055)
    for x, y, g in ((-.25, -.86, .4), (.33, -.80, 1.2)):   # dientes enteros, caídos
        m.bloque((x, y, HP + .045), (.15, .10, .085), "pintado", .006, g, (.3, .2), tono=por(S.REINO, .85))


def incendio(m):
    """Muy dañado: una columna partida, el abanico tiznado, la claraboya quemada y las vigas negras entre los escombros."""
    m.sembrar("incendio")
    z = ZNAVE - .24
    F.agujero(m, (CX + .30, .62, z + .022), (1, 0, 0), (0, 1, 0), .56, .50, 12)
    F.agujero(m, (CX - .42, .02, z + .022), (1, 0, 0), (0, 1, 0), .34, .30, 10)
    F.agujero(m, ((NX1 + BX1) / 2 + .03, .30, ZT - .008), (1, 0, 0), (0, 1, 0), .20, .46, 10)
    for a, b in (((CX - .32, .30, z), (CX + .20, .80, z + .46)), ((CX + .34, .20, z), (CX + .05, .62, z + .34)), ((.96, .10, ZT - .04), (1.08, .52, ZT + .34)), ((-.10, -1.55, .02), (.16, -1.20, .62)), ((1.62, -.70, .02), (1.24, -.55, .78))):
        m.viga(a, b, .050, .050, tono=por(F.CARBON, 1.3), bisel=0)
    x = CX - .52
    for i, (a, g, t) in enumerate(((.0, .5, 0), (.26, .9, .2), (.47, 1.3, .1))):      # los tambores de una columna en el suelo
        c = V((x + a, -.80 - .05 * i, HP + .045))
        d = V((math.cos(g), -math.sin(g) * .4, 0)).normalized() * .095
        m.tubo(c - d, c + d, .046, .046, 10, reg="yeso", tono=por(BLANCA, .82))
    n, p = base((BX1, BY0, 0), (0, 1, 0))
    F.desprendido(m, lambda a, b, c=0.0: p(1.02 + a, 1.76 + b, c + .040), .46, .26, 12, True)
    escombros(m, .70, 1.25, -1.62, -1.46, cerca(10, 6), 0, .060)
    escombros(m, 1.40, 1.62, -.90, -.62, cerca(10, 6), 0, .060)
    escombros(m, CX - .2, CX + .5, .30, .90, cerca(10, 6), z, .055)


LUGARES = {}


def armar():
    m, alto, golpe, fuego = Malla(5400), Malla(5401), Malla(5402), Malla(5403)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris + alto.tris - antes}")
        antes = m.tris + alto.tris
    with puesto(m, 0, 0, 0, GIRO), puesto(alto, 0, 0, 0, GIRO):
        plataforma(m); van("plataforma")
        escalera_frente(m); escalera_este(m); van("escaleras")
        LUGARES["Fuego1"] = pedestal(m, -1.40, -1.18, 1)
        LUGARES["Fuego2"] = pedestal(m, 1.13, -1.31, 2); van("pedestales")
        alas(m, alto); van("alas")
        nave(m, alto); van("nave")
        ofrendas(m); alrededor(m); van("alrededor")
    for q, f in ((golpe, golpes), (fuego, incendio)):
        with puesto(q, 0, 0, 0, GIRO):
            f(q)
    print("  " + ", ".join(cuenta), flush=True)
    for q in (m, alto, golpe, fuego):
        O.cerrar(q, 7, .010, rayos=32)
    golpe.paneles = fuego.paneles = []
    return {"sede": m, "sano_alto": alto, "dano1_golpes": golpe, "dano2_incendio": fuego}


if __name__ == "__main__":
    import sede_obra
    taller.sacar("persa_sede", armar, (1024, 1024), 7, salida=etnia.carpeta(D), huella=(4, 4), obras=taller.con_obra({"sede": sede_obra}, sys.modules[__name__], F, S, O, ob))
    taller.anotar("edificios/edificio1_5.tscn", LUGARES)
