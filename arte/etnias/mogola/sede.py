"""La sede del poder mogola (INDIAN), de 4x4: el mausoleo de I_FIRM.RES (la sede india) y de su lámina, donde se le reza al Genio.

La silueta es la del dibujo del mapa: una gran cúpula en bulbo, de gajos, con su aguja; cuatro alminares de anillos en las esquinas de una plataforma
cuadrada; un cuerpo de cubo con un arco hondo en cada frente, y cuatro cupulitas en el techo. El color del reino va donde lo pone el original: la faja del
borde del techo y los ocho paños del piso, cuatro por lado, que acá son alfombras. De la lámina: las hiladas finas, los arcos apuntados uno adentro del
otro, la reja de la puerta y la aguja de varias bolas.
El dios es el del juego (IN_GOD): un genio verde de colmillos y rodete, sentado en una alfombra que vuela. Está en azulejo a los lados de la escalera y en
la cara del este; suyas son las alfombras, la grande que baja los escalones, y las dos lámparas de bronce, que se prenden cuando hay gente rezando (la
escena, nodo Trabajando). Lo de la época está escrito de memoria.

Todo se arma derecho, con el frente al sur, y se gira GIRO grados. GPL-3.0-or-later. Parte de 7k-moderno.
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
import partes as T  # noqa: E402
import taller  # noqa: E402
from atlas import CLASE  # noqa: E402
from malla import ARRIBA, Malla, V, alto_reg, pieza, por, terna, uvr  # noqa: E402
from mathutils import Matrix  # noqa: E402

CLASE.update(arenisca="revoque", talla="revoque")          # acá la piedra envejece como un revoque: seca, sin el musgo verde que le pone el mapa propio
GIRO = -26
P, HP = 1.42, .42                                          # medio lado de la plataforma, y su alto
B, ZB = .86, 1.60                                          # medio lado del cuerpo, y hasta dónde van las paredes
E = 1.20                                                   # el centro de cada alminar
RC, ZC = .685, 1.86                                        # la cúpula: su radio y dónde nace
IW, IH = .46, .86                                          # el arco grande de cada frente
PW = .66                                                   # el ancho del paño que lo lleva

CREMA = (.98, 1.52, 1.32)                                 # sobre «arenisca»: la piedra crema del mapa, que conserva sus hiladas
CLARA = (1.10, 1.84, 1.70)
ROSA = (1.12, 1.10, 1.06)
CUPULITA = (1.34, 1.50, 1.24)                              # las chicas son más rosadas que la grande
MARMOL = (1.16, 1.98, 2.00)
BRONCE = (1.35, 1.00, .62)
SOLADO = (.90, 1.34, 1.12)
CARBON = (.24, .20, .18)


def cerca(si, no):
    return no if malla.BAJO else si


@contextlib.contextmanager
def puesto(m, x=0.0, y=0.0, z=0.0, giro=0.0):
    M = m.M
    m.M = M @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(giro), 4, "Z")
    try:
        yield
    finally:
        m.M = M


def base(o, d):
    """p(a lo largo, alto, afuera) sobre una pared que arranca en o y corre hacia d."""
    o, d = V(o), V(d)
    n = d.cross(ARRIBA)
    return n, lambda a, b, c=0.0: o + d * a + ARRIBA * b + n * c


def giro_de(d):
    return math.atan2(d[1], d[0])


def eje_(e):
    return V(e).to_track_quat("Z", "Y").to_matrix()


@pieza
def fila(m, o, d, L, z, alto, fondo, largo=.30, sale=0.0, tono=CREMA, reg="arenisca", bisel=.009, vista=True):
    """Una hilada de piedras apoyada en la cara de una pared: zócalos, bordes y cornisas."""
    n = V(d).cross(ARRIBA)
    k = max(1, round(L / cerca(largo, largo * 2.6)))
    corte = [0, *sorted((i + m.r.uniform(-.14, .14)) / k for i in range(1, k)), 1]
    for a, b in zip(corte, corte[1:]):
        m.bloque(V(o) + V(d) * (L * (a + b) / 2) + n * (sale - fondo / 2) + ARRIBA * z, (L * (b - a) - cerca(.004, 0), fondo, alto), reg, bisel if vista else 0, giro_de(V(d)), jit=cerca(.002, 0),
                 tono=por(tono, m.r.uniform(.90, 1.08)), sin=("y+",))


def talla(m, o, d, L, z, sale, tono=CREMA, alto=.075):
    """La guarda de pétalos de loto. z = su borde de arriba."""
    n = V(d).cross(ARRIBA)
    k, h = round(L * .105 / alto * 14) / 14, alto_reg("talla") - .003
    q = [V(o) + V(d) * a + ARRIBA * b + n * sale for a, b in ((0, z - alto), (L, z - alto), (L, z), (0, z))]
    m.cara(q, [uvr("talla", *p) for p in ((0, h), (k, h), (k, .002), (0, .002))], n, terna(tono))


# ---------- figuras chatas, de azulejo ----------
def _plano(m, p, pts, tono, c, reg="revoque", canto=.0):
    """Una pieza chata, en relieve sobre el paño: pts convexos, en (x, z)."""
    n = p(0, 0, 1) - p(0, 0, 0)
    m.cara([p(x, z, c) for x, z in pts], [uvr(reg, .30 + .6 * (x - pts[0][0]), .20 + .3 * (z - pts[0][1])) for x, z in pts], n, tono)
    if canto and not malla.BAJO:
        s = 1 if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) > 0 else -1
        for (x0, z0), (x1, z1) in zip(pts, pts[1:] + pts[:1]):
            d = p(x1, z1) - p(x0, z0)
            m.cara([p(x0, z0, c), p(x1, z1, c), p(x1, z1, c - canto), p(x0, z0, c - canto)], [uvr(reg, .1, .1), uvr(reg, .12, .1), uvr(reg, .12, .11), uvr(reg, .1, .11)], d.cross(n) * s, por(tono, .7))


@pieza
def genio(m, p, x, z, w):
    """El Genio, de frente como en el juego: verde, de brazos cruzados, con el rodete, las orejas en punta y los colmillos, sentado en su alfombra.
    w = el ancho de la alfombra."""
    piel, negro, blanco, oro, tela = (.62, .88, .34), (.10, .09, .09), (1.9, 1.85, 1.7), (1.55, 1.05, .34), (.92, .34, .30)
    T_ = lambda q, s=1: [(x + s * a * w, z + b * w) for a, b in q]
    pl = lambda q, t, c, can=0, s=1, reg="revoque": _plano(m, p, T_(q, s), por(t, m.r.uniform(.94, 1.06)), c, reg, .010 * can)
    pl([(-.48, .04), (.48, .04), (.44, .13), (-.44, .13)], (1.1, 1.1, 1.1), .008, 1, 1, "banda")       # la alfombra, del color del reino
    for s in (-1, 1):
        pl([(.43, .015), (.52, .03), (.53, .11), (.43, .145)], por(oro, .8), .012, 1, s)             # la punta enrollada, y su borla
        pl([(.485, -.05), (.52, -.05), (.515, .03), (.49, .03)], oro, .011, 0, s)
        pl([(.02, .12), (.30, .11), (.33, .18), (.22, .24), (.02, .22)], tela, .014, 1, s)            # la pierna cruzada
        pl([(.10, .10), (.24, .10), (.22, .15), (.10, .15)], por(piel, .85), .018, 0, s)
        pl([(.10, .52), (.19, .55), (.265, .47), (.255, .32), (.18, .30)], piel, .020, 1, s)          # el hombro y el brazo
        pl([(.24, .33), (.25, .40), (-.06, .43), (-.06, .36)] if s > 0 else [(.24, .30), (.25, .37), (-.05, .38), (-.05, .31)], por(piel, 1.14 if s > 0 else .92), .026 if s > 0 else .023, 1, s)
        pl([(.195, .32), (.225, .32), (.235, .405), (.20, .405)], oro, .030, 0, s)
        pl([(.075, .62), (.175, .705), (.085, .685)], por(piel, .9), .024, 0, s)                       # la oreja
        pl([(.020, .665), (.060, .675), (.058, .690), (.018, .682)], blanco, .034, 0, s)
        pl([(.012, .690), (.070, .706), (.070, .718), (.010, .700)], negro, .035, 0, s)
        pl([(.030, .585), (.050, .585), (.043, .635)], blanco, .036, 0, s)                             # el colmillo
    pl([(-.12, .20), (.12, .20), (.17, .50), (-.17, .50)], por(piel, .92), .016, 1)
    pl([(-.14, .20), (.14, .20), (.135, .26), (-.135, .26)], blanco, .019)
    pl([(-.06, .50), (.06, .50), (.095, .58), (.090, .70), (.045, .765), (-.045, .765), (-.090, .70), (-.095, .58)], por(piel, 1.08), .028, 1)
    pl([(-.045, .570), (.045, .570), (.040, .590), (-.040, .590)], negro, .033)
    pl([(-.016, .615), (.016, .615), (.010, .665), (-.010, .665)], por(piel, .75), .033)
    pl([(-.030, .755), (.030, .755), (.018, .80), (.040, .87), (.0, .91), (-.040, .87), (-.018, .80)], negro, .030, 1)


@pieza
def azulejo(m, p, x0, x1, z0, z1, marco=.026, fondo=(.30, .42, .66)):
    """El paño azul donde va el Genio, con su marco de piedra rosada y estrellas."""
    n = p(0, 0, 1) - p(0, 0, 0)
    m.cara([p(x0, z0, .004), p(x1, z0, .004), p(x1, z1, .004), p(x0, z1, .004)], [uvr("revoque", *q) for q in ((.4, .3), (.4 + x1 - x0, .3), (.4 + x1 - x0, .3 - z1 + z0), (.4, .3 - z1 + z0))], n, fondo)
    e = marco / 2
    for a, b in (((x0 - e, z0 - marco), (x0 - e, z1 + marco)), ((x1 + e, z0 - marco), (x1 + e, z1 + marco)), ((x0, z1 + e), (x1, z1 + e)), ((x0, z0 - e), (x1, z0 - e))):
        m.viga(p(*a, .008), p(*b, .008), marco, .030, arriba=n, reg="arenisca", tono=por(ROSA, m.r.uniform(.9, 1.05)), caps=False, bisel=.15, oculta=-n)
    for a, b in ((.12, .86), (.88, .84), (.26, .94), (.76, .95), (.07, .52), (.93, .50)) if not malla.BAJO else ():
        c, r = (x0 + (x1 - x0) * a, z0 + (z1 - z0) * b), .011
        _plano(m, p, [(c[0] - r, c[1]), (c[0], c[1] - r), (c[0] + r, c[1]), (c[0], c[1] + r)], (1.7, 1.4, .8), .007)


# ---------- la plataforma ----------
@pieza
def plataforma(m):
    """La base cuadrada: hiladas finas, una fila de arcos ciegos y el borde de loto; arriba, el piso de losas con su guarda rosada."""
    for k, (o, d, L) in enumerate(O.lados(2 * P, 2 * P)):
        n, p = base(o, d)
        vista = k != 2
        fila(m, o, d, L, .040, .12, .10, .34, .050, por(CREMA, .80), vista=vista)
        fila(m, o, d, L, HP - .028, .062, .20, .34, .045, CLARA, vista=vista)
        talla(m, o, d, L, HP - .058, .012, por(CREMA, 1.02))
        c = 2
        for i in range(c):
            a, b, u = L * i / c, L * (i + 1) / c, m.r.uniform(0, 3)
            m.cara([p(a, .08), p(b, .08), p(b, HP - .13), p(a, HP - .13)], [uvr("arenisca", u + x, z) for x, z in ((0, .30), (b - a, .30), (b - a, .02), (0, .02))], n, por(CREMA, m.r.uniform(.78, .86)))
        # los arcos ciegos, salvo donde va la escalera o un azulejo
        k_ = 13
        for i in range(k_):
            x = L * (i + .5) / k_
            if k == 0 and 1 <= i <= 11 or k == 1 and 5 <= i <= 7:
                continue
            w, z0, z1 = .125, .115, .275
            q = [(x - w / 2, z0), (x + w / 2, z0), (x + w / 2, z0 + .085), (x + w * .28, z1 - .035), (x, z1), (x - w * .28, z1 - .035), (x - w / 2, z0 + .085)]
            m.cara([p(a, b, .003) for a, b in q], [uvr("arenisca", a, .2 - b * .4) for a, b in q], n, por(ROSA, .52))
            if vista and not malla.BAJO:
                for (a0, b0), (a1, b1) in zip(q[1:], q[2:]):
                    m.viga(p(a0, b0, .006), p(a1, b1, .006), .016, .016, arriba=n, reg="arenisca", tono=CLARA, bisel=0, caps=False, oculta=-n)
        for i in range(cerca(10, 4)):
            m.mancha(p(L * m.r.random(), HP - .06, .03), "chorro", m.r.uniform(.05, .10), m.r.uniform(.15, .3), .7)
    # el piso: losas crema
    c = cerca(13, 6)
    a0 = P - .150
    for i in range(c):
        for j in range(c):
            x, y = (-a0 + 2 * a0 * q / c for q in (i, j))
            l = 2 * a0 / c
            if max(abs(x), abs(x + l)) < B - .10 and max(abs(y), abs(y + l)) < B - .10:
                continue
            e, z = cerca(.004, 0), HP + cerca(m.r.uniform(-.004, .003), 0)
            u, v = m.r.uniform(0, 4), m.r.choice((.006, .131, .256, .381)) * .9
            m.cara([V((x + e, y + e, z)), V((x + l - e, y + e, z)), V((x + l - e, y + l - e, z)), V((x + e, y + l - e, z))], [uvr("arenisca", *q) for q in ((u, v + .105), (u + .24, v + .105), (u + .24, v), (u, v))], ARRIBA, por(SOLADO, m.r.uniform(.84, 1.10)))
    if not malla.BAJO:
        m.cara([V((x * a0, y * a0, HP - .008)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("arenisca", .1, .1)] * 4, ARRIBA, por(SOLADO, .5))


@pieza
def alfombra(m, x, y, l, w, giro, tono=1.0):
    """Una de las ocho del piso: del color del reino, con la orla del mapa, sus flecos y una borla en cada punta, como la del Genio."""
    R, c = Matrix.Rotation(math.radians(giro), 3, "Z"), V((x, y, HP + .006))
    T.alfombra(m, c, l, w, math.radians(giro), 1.22 * tono)
    q = lambda a, b, z=.012: c + R @ V((a, b, z))
    for s in (-1, 1):                                      # los dos bordes lisos, del reino
        for a0, a1 in ((-l / 2, l / 2),):
            m.cara([q(a0, s * (w / 2) - .014, .018), q(a1, s * (w / 2) - .014, .018), q(a1, s * (w / 2) + .014, .018), q(a0, s * (w / 2) + .014, .018)], [uvr("manto", *k) for k in ((.1, .1), (.5, .1), (.5, .13), (.1, .13))], ARRIBA, (1.15 * tono,) * 3)
        for i in range(cerca(9, 3)):                       # los flecos
            b = -w / 2 + w * (i + .5) / cerca(9, 3)
            h = w / cerca(9, 3) * .32
            m.cara([q(s * l / 2, b - h), q(s * l / 2, b + h), q(s * (l / 2 + .030), b + h * .7, .004), q(s * (l / 2 + .030), b - h * .7, .004)], [uvr("lona", *k) for k in ((.1, .1), (.12, .1), (.12, .13), (.1, .13))], ARRIBA, terna(.95))
        for t in (-1, 1):
            if not malla.BAJO:
                m.tubo(q(s * l / 2, t * w / 2, .012), q(s * (l / 2 + .045), t * (w / 2 + .012), .010), .010, .014, 5, reg="oro", tono=1.0)


def alfombras(m):
    y = (P - .085 - .085 + B) / 2 + .015
    for i in range(4):
        x = (-.75, -.27, .27, .75)[i]
        alfombra(m, x, -y, .36, .345, m.r.uniform(-3, 3) + 90 * 0)
        alfombra(m, y, x, .36, .345, 90 + m.r.uniform(-3, 3))


# ---------- la entrada ----------
@pieza
def escalera(m):
    """Cuatro escalones contra el frente, con la alfombra grande que baja y se enrolla al pie, y a los lados los dos pilares de las lámparas."""
    k, w, y0, l = 4, .52, -P - .035, .072
    for i in range(k):
        z = HP * (k - i) / (k + 1) + .01
        m.bloque((0, y0 - l * (i + .5), z / 2), (w, l + .004, z), "arenisca", .010, tono=por(CLARA, m.r.uniform(.80, .96)), jit=cerca(.002, 0), sin=("z-", "y+"))
    a = .125                                               # la alfombra: del piso a la tierra, siguiendo los escalones
    per = [(y0 + .26, HP + .012), (y0 - .004, HP + .014)]
    for i in range(k):
        z = HP * (k - i) / (k + 1) + .022
        per += [(y0 - l * i - .012, z + .004), (y0 - l * (i + 1) - .006, z)]
    per += [(y0 - l * k - .014, .035), (y0 - l * k - .10, .014)]
    s = [0.0]
    for q, r in zip(per, per[1:]):
        s.append(s[-1] + math.dist(q, r))
    for x0, x1, reg, t in ((-a, a, "alfombra", 1.22), (-a - .022, -a, "manto", 1.2), (a, a + .022, "manto", 1.2)):
        f = lambda i, j: (V((x0 + (x1 - x0) * i, per[j][0], per[j][1])), uvr(reg, .004 + .70 * s[j] / s[-1], .004 + (.42 if reg == "alfombra" else .04) * i), terna(t))
        m.grilla(f, 1, len(per) - 1, hacia=lambda p: V((0, -.5, 1)))
    y = per[-1][0] - .030
    m.tubo((-a - .025, y, .040), (a + .025, y, .040), .038, .038, 10, reg="manto", tono=1.05)
    for sg in (-1, 1):
        m.tubo((sg * (a + .024), y, .040), (sg * (a + .030), y, .040), .026, .026, 8, reg="oro", tono=.9)


@pieza
def lampara(m, x, y, giro):
    """La lámpara del Genio, enorme, de bronce, sobre su pilar de piedra. Devuelve de dónde sale la llama."""
    m.bloque((x, y, .035), (.29, .29, .07), "arenisca", .010, tono=por(CREMA, .85), sin=("z-",))
    m.bloque((x, y, .245), (.215, .215, .35), "arenisca", .012, tono=por(CREMA, 1.0), sin=("z-", "z+"))
    m.bloque((x, y, .440), (.285, .285, .055), "arenisca", .012, tono=CLARA)
    t = por(BRONCE, 1.0)
    with puesto(m, x, y, .468, giro):
        m.torno((0, 0, 0), [(.070, 0), (.074, .010), (.030, .026), (.026, .040), (.090, .070), (.118, .105), (.112, .135), (.070, .158), (.050, .162)], 18, "oro", t)
        m.torno((0, 0, .160), [(.054, 0), (.056, .012), (.040, .030), (.016, .040), (.012, .050), (.022, .062), (.014, .078), (.001, .086)], 14, "oro", por(t, 1.1))
        pts = [(.085, .100), (.150, .112), (.195, .150), (.232, .172)]             # el pico
        rs = (.046, .034, .026, .034)
        for (a, b), (c, d), r0, r1 in zip(pts, pts[1:], rs, rs[1:]):
            m.tubo((a, 0, b), (c, 0, d), r0, r1, 9, reg="oro", tono=t, caps=(False, False))
        m.torno((.236, 0, .176), [(.036, -.006), (.040, .004), (.026, .006), (.020, -.008)], 9, "oro", por(t, 1.15), giro=eje_((.35, 0, 1)))
        aro = [(-.085, .130), (-.150, .172), (-.200, .150), (-.205, .100), (-.160, .066), (-.095, .080)]      # el asa
        for (a, b), (c, d) in zip(aro, aro[1:]):
            m.tubo((a, 0, b), (c, 0, d), .015, .015, 6, reg="oro", tono=t, caps=(False, False))
        for i in range(cerca(10, 0)):                      # una vuelta de piedras y de gajos
            q = 2 * math.pi * i / 10
            m.torno((math.cos(q) * .114, math.sin(q) * .114, .112), [(.011, 0), (.008, .008), (.001, .010)], 5, "revoque", (.30, .62, .30) if i % 2 else (.95, .22, .20), giro=eje_((math.cos(q), math.sin(q), .1)))
        f = m.M @ V((.238, 0, .185))
    return f


# ---------- el cuerpo ----------
def ojiva(w, pie, h, k):
    """La mitad de la izquierda y la de la derecha de un arco apuntado de cuatro centros, de abajo a la punta y de vuelta."""
    n = k // 2
    izq = [(-w / 2 * (1 - t ** 1.9), pie + (h - pie) * (.80 * math.sin(math.pi / 2 * t) ** .9 + .20 * t ** 3)) for t in (i / n for i in range(n + 1))]
    return izq + [(-x, z) for x, z in izq[-2::-1]]


@pieza
def ivan(m, o, d, cx, z0, ancho, alto, w, h, hondo, principal):
    """El paño del medio de cada frente: un marco de piedra que sale, con un arco apuntado y hondo, otro más chico adentro, y la reja."""
    n, p0 = base(o, d)
    p = lambda x, z, c=0.0: p0(cx + x, z0 + z, c)
    s, k = .055, cerca(14, 6)
    q = ojiva(w, h * .58, h, k)
    uv = lambda x, z: uvr("arenisca", 2 + x, .012 + max(0, alto - z) * .40)
    # el marco
    for a, b in ((-ancho / 2, -w / 2), (w / 2, ancho / 2)):
        m.cara([p(a, 0, s), p(b, 0, s), p(b, alto, s), p(a, alto, s)], [uv(a, 0), uv(b, 0), uv(b, alto), uv(a, alto)], n, CLARA)
    m.grilla(lambda i, j: (p(q[i][0], q[i][1] + (alto - q[i][1]) * j, s), uv(q[i][0], q[i][1] + (alto - q[i][1]) * j), CLARA), len(q) - 1, 1, hacia=n)
    for sg in (-1, 1):
        m.cara([p(sg * ancho / 2, 0, s), p(sg * ancho / 2, 0, -.01), p(sg * ancho / 2, alto, -.01), p(sg * ancho / 2, alto, s)], [uv(0, 0), uv(.06, 0), uv(.06, alto), uv(0, alto)], V(d) * sg, por(CLARA, .9))
        for x in (sg * (ancho / 2 - .022), sg * (w / 2 + .030)):                    # los cordones de los cantos
            m.viga(p(x, 0, s + .004), p(x, alto - .02, s + .004), .024, .024, arriba=n, reg="arenisca", tono=por(ROSA, m.r.uniform(.92, 1.06)), bisel=.2, caps=False, oculta=-n)
    # el hueco
    r = [(-w / 2, 0.0), *q, (w / 2, 0.0)]
    c = p(0, h * .5, 0)
    m.grilla(lambda i, j: (p(r[i][0], r[i][1], s - (hondo + s) * j), uvr("arenisca", 3 + .12 * i, .02 + .20 * j), por(CREMA, .86 - .22 * j)), len(r) - 1, 1, hacia=lambda x: c - x)
    m.cara([p(x, z, -hondo) for x, z in r], [uvr("arenisca", x, .012 + max(0, h - z) * .5) for x, z in r], n, por(CREMA, .74))
    if not malla.BAJO:                                      # la guarda que bordea el arco
        for (x0, za), (x1, zb) in zip(q, q[1:]):
            m.viga(p(x0 * 1.045, za + .014, s + .003), p(x1 * 1.045, zb + .014, s + .003), .028, .022, arriba=n, reg="arenisca", tono=ROSA, bisel=.15, caps=False, oculta=-n)
        for sg in (-1, 1):                                  # una flor en cada enjuta
            f = p(sg * w * .40, h + .015, s + .003)
            for i in range(6):
                a = math.pi * i / 3
                u, v = V(d) * math.cos(a) + ARRIBA * math.sin(a), ARRIBA * math.cos(a) - V(d) * math.sin(a)
                m.cara([f, f + u * .024 + v * .010, f + u * .038, f + u * .024 - v * .010], [uvr("revoque", .4, .1)] * 4, n, por(CARBON, 2.0))
    talla(m, p(-ancho / 2 + .04, 0, 0), d, ancho - .08, alto - .035, s + .004, CREMA, .085)
    # adentro: el arco chico con su marco, la reja abajo y la celosía arriba
    w2, h2 = w * .52, h * .66
    q2 = ojiva(w2, h2 * .62, h2, cerca(10, 6))
    r2 = [(-w2 / 2, 0.0), *q2, (w2 / 2, 0.0)]
    m.cara([p(x, z, -hondo + .006) for x, z in r2], [uvr("hueco", .1 + x * .1, .06 - z * .05) for x, z in r2], n, (.9, .8, .72))
    for (x0, za), (x1, zb) in zip(r2, r2[1:]):
        m.viga(p(x0, za, -hondo + .010), p(x1, zb, -hondo + .010), .030, .030, arriba=n, reg="arenisca", tono=por(CLARA, 1.0), bisel=0, caps=False, oculta=-n)
    for x in cerca((-.33, -.11, .11, .33), ()):
        m.tubo(p(x * w2, 0, -hondo + .014), p(x * w2, h2 * (.93 - abs(x) * .7), -hondo + .014), .007, n=4, reg="hierro", tono=.9, caps=(False, False))
    for z in cerca((.22, .44, .64), ()):
        m.tubo(p(-w2 / 2, h2 * z, -hondo + .016), p(w2 / 2, h2 * z, -hondo + .016), .006, n=4, reg="hierro", tono=.9, caps=(False, False))
    if principal:                                           # las cortinas del reino, corridas
        for sg in (-1, 1):
            O.colgadura(m, p(sg * w2 * .36, h2 * .74, -hondo + .022), d, w2 * .26, h2 * .70, n=n, reg="manto", sale=.004, onda=.012, tono=1.15, vara=False, dorso=False)
    m.bloque(p(0, .010, -hondo / 2 + .05), (w, hondo + .10, .024), "arenisca", .006, giro_de(V(d)), tono=por(CLARA, .92), sin=("z-", "y+"))
    m.mancha(p(0, h, s), "chorro", .10, .3, .4)


@pieza
def nicho(m, o, d, x, z, w, h, vista=True):
    """Un arco ciego apuntado, hundido en su recuadro, con la celosía al fondo."""
    n, p0 = base(o, d)
    p = lambda a, b, c=0.0: p0(x + a, z + b, c)
    e = .030
    for a, b, g, t in ((-w / 2 - e, 0, .012, ROSA), (w / 2 + e, 0, .012, ROSA)):
        m.viga(p(a, -.02, g - .006), p(a, h + .05, g - .006), .022, .026, arriba=n, reg="arenisca", tono=por(t, m.r.uniform(.92, 1.05)), bisel=.15, caps=False, oculta=-n)
    for zz in (-.028, h + .055):
        m.viga(p(-w / 2 - e - .011, zz, .008), p(w / 2 + e + .011, zz, .008), .026, .030, arriba=n, reg="arenisca", tono=por(ROSA, m.r.uniform(.95, 1.08)), bisel=.15, caps=False, oculta=-n)
    q = ojiva(w, h * .56, h, cerca(10, 6))
    r = [(-w / 2, 0.0), *q, (w / 2, 0.0)]
    m.cara([p(a, b, .003) for a, b in r], [uvr("hueco", .1 + a * .1, .06 - b * .05) for a, b in r], n, (.9, .78, .70))
    for (x0, za), (x1, zb) in zip(r, r[1:]):
        m.viga(p(x0, za, .006), p(x1, zb, .006), .020, .022, arriba=n, reg="arenisca", tono=CLARA, bisel=0, caps=False, oculta=-n)
    if vista and not malla.BAJO:
        a = h * .56
        m.cara([p(-w / 2 + .01, .01, .007), p(w / 2 - .01, .01, .007), p(w / 2 - .01, a, .007), p(-w / 2 + .01, a, .007)], [uvr("celosia", *k) for k in ((.012, .012 + a), (.012 + w, .012 + a), (.012 + w, .012), (.012, .012))], n, por(CREMA, .9))
    m.mancha(p(0, -.03, .01), "chorro", w * .5, .2, .6)


@pieza
def cuerpo(m):
    """El cubo: en cada cara el arco grande, dos pisos de nichos a los costados, el alero y la faja del reino entre dos molduras."""
    for k, (o, d, L) in enumerate(O.lados(2 * B, 2 * B)):
        n, p = base(o, d)
        vista = k != 2
        for a, b in ((0, B - PW / 2 + .01), (B + PW / 2 - .01, L)):
            m.muro(p(a, HP), d, b - a, ZB - HP, "arenisca", tono=CREMA, paso=.3)
        fila(m, o, d, L, HP + .050, .10, .09, .30, .030, por(CREMA, .86), vista=vista)
        for s in (-1, 1):
            x = B + s * (PW / 2 + (B - PW / 2) / 2)
            nicho(m, o, d, x, HP + .16, .165, .36, vista)
            nicho(m, o, d, x, HP + .68, .165, .34, vista)
            m.viga(p(B + s * (B - .030), HP + .10, .006), p(B + s * (B - .030), ZB, .006), .055, .040, arriba=n, reg="arenisca", tono=CLARA, bisel=.18, caps=False, oculta=-n)
        ivan(m, o, d, B, HP + .02, PW, ZB - HP - .02, IW, IH, .20, k == 0)
    T.alero_piedra(m, 2 * B, 2 * B, ZB + .012, .105, .040, tono=CLARA, mensulas=.17)
    T.pretil(m, 2 * B, 2 * B, ZB + .030, .150, tono=CLARA, piso=(1.42, 1.26, 1.00), pomos=False, cal=(1.55, 1.42, 1.18))


ZT = ZB + .030                                             # el piso del techo


@pieza
def cupula(m):
    """La grande: el tambor con su guarda de loto y el bulbo de gajos, con la aguja de varias bolas."""
    r = RC
    m.bloque((0, 0, ZT + .050), (1.16, 1.16, .10), "arenisca", .012, math.radians(45), tono=por(CREMA, 1.0), sin=("z-",))
    m.torno((0, 0, ZT + .06), [(r * .97, 0), (r * .97, .045), (r * .87, .055), (r * .87, .125), (r * .93, .135), (r * .93, .170), (r * .82, .176)], cerca(36, 34), "arenisca", CLARA)
    for i in range(cerca(36, 18)):                         # la guarda de loto, en el tambor
        n = cerca(36, 18)
        q = [V((math.cos(2 * math.pi * e / n), math.sin(2 * math.pi * e / n), 0)) * (r * .885) for e in (i, i + 1)]
        L, h = (.143 * 72 / n) * .5, alto_reg("talla") - .003
        m.cara([q[0] + ARRIBA * (ZT + .112), q[1] + ARRIBA * (ZT + .112), q[1] + ARRIBA * (ZT + .188), q[0] + ARRIBA * (ZT + .188)], [uvr("talla", *s) for s in ((L * i, h), (L * i + L, h), (L * i + L, .002), (L * i, .002))], q[0] + q[1], CREMA)
    bulbo(m, V((0, 0, ZC)), r, 20, MARMOL, 1.30)
    aguja(m, V((0, 0, ZC + r * 1.36)), .46)


@pieza
def bulbo(m, c, r, gajos, tono, alto=1.44, reg="arenisca"):
    """Un bulbo de gajos redondeados, de verdad: cada gajo es un lomo, con la canaleta honda entre uno y otro."""
    P_ = [(.80, 0), (.93, .11), (.995, .25), (1.0, .38), (.965, .54), (.885, .70), (.76, .86), (.60, 1.00), (.43, 1.12), (.27, 1.22), (.14, 1.32), (.055, 1.44)]
    P_ = P_[::2] + P_[-1:] if malla.BAJO else P_ if r > .3 else [P_[i] for i in (0, 1, 3, 5, 7, 9, 11)]
    div = cerca(4 if r > .3 else 2, 2)
    n, u, al, vuelta = gajos * div, .37, alto_reg(reg) - .008, 2048 / 448 if r > .3 else 1.0
    e = min(1.0, al / (r * 1.9))

    def f(i, j):
        a, (q, z) = 2 * math.pi * i / n, P_[j]
        g = (i % div) / div                                 # 0 es la canaleta
        lomo = math.sin(math.pi * g) ** .6 if g else 0.0
        hondo = .105 * min(1, q * 1.5)
        s = q * (1 - hondo * (1 - lomo))
        return c + V((math.cos(a) * r * s, math.sin(a) * r * s, z * r * alto / 1.44)), uvr(reg, u + a / 6.2832 * vuelta, .004 + (1.44 - z) * r * e), por(tono, (.42 + .66 * lomo) * (.90 + .12 * z))
    m.grilla(f, n, len(P_) - 1, hacia=lambda p: V((p[0] - c.x, p[1] - c.y, .12 * r)))


@pieza
def aguja(m, c, h, reg="oro", tono=BRONCE):
    """Kalash: el loto dado vuelta y las bolas, una arriba de otra, cada vez más chicas."""
    c, k = V(c), h / .46
    m.torno(c, [(.115 * k, -.030 * k), (.120 * k, .0), (.070 * k, .030 * k), (.030 * k, .050 * k), (.026 * k, .070 * k), (.062 * k, .100 * k), (.066 * k, .125 * k), (.028 * k, .160 * k), (.020 * k, .180 * k), (.044 * k, .205 * k),
                (.044 * k, .225 * k), (.018 * k, .255 * k), (.014 * k, .280 * k), (.030 * k, .305 * k), (.012 * k, .335 * k), (.001, .46 * k)], cerca(12 if h > .3 else 6, 8), reg, tono) if h > .3 or not malla.BAJO else m.torno(c, [(.10 * k, 0), (.05 * k, .1 * k), (.001, .46 * k)], 8, reg, tono)


@pieza
def farol(m, c, r, h, n, tono, base_=.030, gajos=10):
    """Un templete de n columnas con su alero redondo y su cupulita: los del techo y la linterna de los alminares."""
    c = V(c)
    m.torno(c, [(r * 1.22, 0), (r * 1.22, base_), (r * 1.1, base_ + .001), (.001, base_ + .001)], 2 * n, "arenisca", CLARA)
    for i in range(n):
        a = 2 * math.pi * (i + .5) / n
        g = r * .11 + .004
        q = c + V((math.cos(a) * r, math.sin(a) * r, base_))
        m.torno(q, [(g * 1.6, 0), (g * 1.3, h * .16), (g * .85, h * .24), (g * .80, h * .78), (g * 1.7, h)] if not malla.BAJO else [(g * 1.1, 0), (g * 1.1, h)], 6, "arenisca", por(CLARA, m.r.uniform(.92, 1.04)))
    z = base_ + h
    if not malla.BAJO:
        m.torno(c + ARRIBA * (z - .004), [(r * 1.1, 0), (.001, .0005)], n * 2, "arenisca", por(CREMA, .35), giro=None)
    m.torno(c + ARRIBA * z, [(r * 1.08, 0), (r * 1.50, -.012), (r * 1.52, .004), (r * 1.10, .040), (r * 1.08, .066), (r * .84, .070)], 2 * n, "arenisca", por(CLARA, 1.02))
    bulbo(m, c + ARRIBA * (z + .058), r * 1.14, gajos, tono, 1.34)
    aguja(m, c + ARRIBA * (z + .058 + r * 1.14 * 1.30), max(.12, r * 1.1))


def base_de_farol(m, *a, **k):
    """Aparte, para que la obra sepa qué es en cualquiera de las dos mallas."""
    m.bloque(*a, **k)


def techo(m, alto):
    """Las cuatro cupulitas. alto = la malla de lo que se cae: la del sur."""
    a = B - .215
    for i, (x, y) in enumerate(((-a, -a), (a, -a), (a, a), (-a, a))):
        q = alto if i == 1 else m
        base_de_farol(q, (x, y, ZT + .045), (.33, .33, .09), "arenisca", .012, tono=CREMA, sin=("z-",))
        farol(q, (x, y, ZT + .088), .135, .200, 6, CUPULITA)


# ---------- los alminares ----------
ANILLOS = 6
ZA = 2.54                                                  # donde termina la caña


def radio(z):
    return .150 - .042 * (z - HP) / (ZA - HP)


@pieza
def tambores(m, x, y, desde=0, hasta=ANILLOS):
    """La caña: tambores de piedra crema, cada uno apenas distinto, con un anillo rosado saliente entre uno y otro."""
    c, n = V((x, y, 0)), cerca(13, 14)
    for i in range(desde, hasta):
        z0, z1 = HP + .13 + (ZA - HP - .13) * i / ANILLOS, HP + .13 + (ZA - HP - .13) * (i + 1) / ANILLOS
        r0, r1, t = radio(z0), radio(z1), por(CREMA, m.r.uniform(.94, 1.12))
        zm = (z0 + z1) / 2
        rm = (r0 + r1) / 2
        m.torno(c, [(r0 * 1.03, z0), (rm * 1.01, zm - .005), (rm * .965, zm), (rm * 1.005, zm + .005), (r1 * 1.01, z1 - .034)] if not malla.BAJO else [(r0 * 1.03, z0), (r1 * 1.01, z1 - .03)], n, "arenisca", t)
        m.torno(c, [(r1 * .98, z1 - .036), (r1 * 1.15, z1 - .024), (r1 * 1.15, z1 - .008), (r1 * 1.02, z1 + .002)] if not malla.BAJO else [(r1, z1 - .036), (r1 * 1.17, z1 - .018), (r1, z1 + .002)], n, "arenisca", por(ROSA, m.r.uniform(.84, 1.0)))
    for i in range(3):
        a = m.r.uniform(-2.6, .2)
        m.mancha(c + V((math.cos(a) * .14, math.sin(a) * .14, m.r.uniform(1.4, 2.4))), "chorro", .07, .5, .6)


@pieza
def pie(m, x, y):
    m.torno((x, y, HP), [(.225, 0), (.225, .050), (.205, .058), (.195, .100), (.165, .125), (.150, .135)], 8 if not malla.BAJO else 14, "arenisca", CLARA, fase=math.pi / 8)


@pieza
def cabeza(m, x, y):
    """El balcón sobre ménsulas y el farolito con su cúpula."""
    c, r, n = V((x, y, ZA)), radio(ZA), cerca(16, 14)
    m.torno(c, [(r * .96, -.02), (r * 1.10, .010), (r * 1.70, .070), (r * 1.80, .076), (r * 1.80, .104), (.001, .106)], n, "arenisca", CLARA)
    R = r * 1.70
    if not malla.BAJO:
        for i in range(12):
            q = [c + V((math.cos(2 * math.pi * e / 12), math.sin(2 * math.pi * e / 12), 0)) * (R - .004) + ARRIBA * .104 for e in (i, i + 1)]
            u = q[0] + q[1] - c * 2
            for s, t_ in ((1, 1.05), (-1, .6)):             # el dibujo de la celosía, achicado a la mitad
                m.cara([q[0], q[1], q[1] + ARRIBA * .085, q[0] + ARRIBA * .085], [uvr("celosia", *k) for k in ((.02, .19), (.21, .19), (.21, .02), (.02, .02))], V((u.x, u.y, 0)) * s, por(CREMA, t_))
        for i in range(8):                                 # las ménsulas
            a = 2 * math.pi * i / 8
            u = V((math.cos(a), math.sin(a), 0))
            m.viga(c + u * r * .9 - ARRIBA * .045, c + u * r * 1.62 + ARRIBA * .062, .026, .034, reg="arenisca", tono=ROSA, bisel=0)
    m.torno(c + ARRIBA * .186, [(R - .014, 0), (R + .010, .004), (R + .010, .020), (R - .014, .022)], n, "arenisca", CLARA)
    farol(m, c + ARRIBA * .104, r * 1.02, .185, cerca(8, 6), CUPULITA, .016, 8)


def alminares(m, alto):
    for i, (x, y) in enumerate(((-E, -E), (E, -E), (E, E), (-E, E))):
        pie(m, x, y)
        if i == 1:                                         # el del sur, el que está más cerca, es el que se quiebra
            tambores(m, x, y, 0, 4)
            tambores(alto, x, y, 4)
            cabeza(alto, x, y)
        else:
            tambores(m, x, y)
            cabeza(m, x, y)


# ---------- lo de alrededor ----------
def ofrendas(m):
    """Lo que trae la gente: cántaros, bandejas de bronce con flores, un catre no: acá se viene a rezar."""
    T.cantaros(m, -1.02, -.98, HP, .046)
    T.cantaros(m, .98, 1.02, HP, .046)
    for x, y in ((-.115, -1.30), (.70 - .22, -1.29), (1.29, .02), (1.30, -.50)):
        bandeja(m, x, y)
    for x, y, r in ((-.72, -1.60, .060), (-.60, -1.64, .046), (.66, -1.60, .052)):
        T.cantaro(m, (x, y, 0), r)


@pieza
def bandeja(m, x, y):
    c = V((x, y, HP + .008))
    m.torno(c, [(.030, 0), (.052, .006), (.060, .018), (.050, .012), (.001, .011)], 10, "oro", por(BRONCE, .95))
    for i in range(cerca(6, 3)):
        a, r = 2.399 * i, .036 * math.sqrt(i / 6)
        m.torno(c + V((math.cos(a) * r, math.sin(a) * r, .012)), [(.016, 0), (.018, .009), (.001, .020)], 5, "revoque", ((1.9, .82, .16), (1.9, 1.4, .3), (1.6, .35, .30))[i % 3])


@pieza
def alrededor(m):
    for _ in range(cerca(9, 5)):
        k, s_ = m.r.randrange(4), m.r.uniform(-1.2, 1.2)
        q = [(s_, -P - .13), (P + .13, s_), (s_, P + .13), (-P - .13, s_)][k]
        if k == 0 and abs(s_) < .55:
            continue
        for _ in range(3):
            x, y = q[0] + m.r.uniform(-.07, .07), q[1] + m.r.uniform(-.03, .04)
            if max(abs(v) for v in m.M @ V((x, y, 0))) < 1.99:
                ob.yuyo(m, (x, y, 0), m.r.uniform(.05, .11), 5)
    for x, y in ((-1.56, .20), (-1.55, .62), (-1.05, -1.57), (1.10, -1.56), (.30, 1.56), (-.70, 1.56), (1.56, .75), (1.56, -.40)):
        m.roca((x, y, .008), m.r.uniform(.024, .046), .7, m.r.uniform(.70, .95))


# ---------- el daño ----------
@pieza
def escombros(m, x0, x1, y0, y1, n, z=0.0, alto=.05):
    for _ in range(n):
        c = V((m.r.uniform(x0, x1), m.r.uniform(y0, y1), z))
        if m.r.random() < .6:
            m.bloque(c + ARRIBA * .024, (.11, .070, .052), "arenisca", 0, m.r.uniform(0, 3), (m.r.uniform(-.5, .5), m.r.uniform(-.4, .4)), tono=por(CREMA, m.r.uniform(.65, 1.0)), jit=.007)
        else:
            m.roca(c, m.r.uniform(.6, 1.2) * alto, .75, m.r.uniform(.8, 1.1))


@pieza
def boquete(m, en, w, h, n, puntas=11, borde=True):
    """Un agujero de bordes rotos: en(x, z, afuera) -> punto sobre el paño, que puede ser curvo. n(p) = para dónde mira ahí."""
    k = [(math.cos(2 * math.pi * i / puntas) * w / 2 * m.r.uniform(.70, 1.18), math.sin(2 * math.pi * i / puntas) * h / 2 * m.r.uniform(.70, 1.18)) for i in range(puntas)]
    for i in range(puntas):
        a, b = k[i], k[(i + 1) % puntas]
        for e0, e1, f, reg, t in ((0, .72, .016, "hueco", (.5, .45, .4)), (.72, 1.0, .012, "ladrillo", (.62, .56, .50))):
            q = [en(a[0] * e0, a[1] * e0, f), en(b[0] * e0, b[1] * e0, f), en(b[0] * e1, b[1] * e1, f), en(a[0] * e1, a[1] * e1, f)]
            m.cara(q if e0 else [q[0], q[2], q[3]], [uvr(reg, *s) for s in ((.10, .10), (.14, .10), (.14, .05), (.10, .05))][:4 if e0 else 3], n(q[2]), t)
        if borde:
            c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            m.roca(en(*c, .006), m.r.uniform(.022, .038), .9, m.r.uniform(.95, 1.15))


def golpes(m):
    """Dañado: el alminar del sur quebrado, su cabeza en el piso, y una cupulita menos."""
    m.sembrar("golpes")
    z = HP + .13 + (ZA - HP - .13) * 4 / ANILLOS
    r = radio(z)
    for i in range(cerca(9, 6)):                           # el borde roto de la caña
        a = 2 * math.pi * i / cerca(9, 6)
        h = m.r.uniform(.03, .16)
        m.bloque((E + math.cos(a) * r * .80, -E + math.sin(a) * r * .80, z + h / 2 - .01), (.080, .050, h), "arenisca", 0, a + math.pi / 2, (0, m.r.uniform(-.1, .1)), tono=por(CREMA, m.r.uniform(.7, 1.0)), jit=.010, sin=("z-",))
    m.torno((E, -E, z + .004), [(r * .85, 0), (.001, .001)], 10, "hueco", (.7, .6, .55))
    for x, y, g, l in ((.52, -1.17, 14, .15), (.90, -1.05, 70, .11)):               # los tambores caídos
        u = V((math.cos(math.radians(g)), math.sin(math.radians(g)), 0)) * l
        c = V((x, y, HP + .115))
        m.tubo(c - u, c + u, .118, .112, 12, reg="arenisca", tono=por(CREMA, .92))
        m.torno(c + u * .8, [(.112, 0), (.132, .012), (.132, .030), (.112, .040)], 12, "arenisca", por(ROSA, .9), giro=eje_(u))
    with puesto(m, .20, -1.20, HP + .05, 20):              # y su cupulita, acostada
        G = Matrix.Rotation(math.radians(68), 4, "Y")
        M = m.M
        m.M = M @ G
        bulbo(m, V((0, 0, 0)), .125, 8, por(CUPULITA, .9), 1.34)
        m.M = M
    a = B - .215
    for i in range(cerca(8, 5)):
        t = 2.399 * i
        m.bloque((a + math.cos(t) * .10, -a + math.sin(t) * .10, ZT + .10 + .02 * (i % 2)), (.10, .065, .05), "arenisca", 0, t, (.3 * math.sin(t * 3), .2), tono=por(CREMA, m.r.uniform(.65, 1.0)), jit=.008)
    n, p = base((-B, -B, 0), (1, 0, 0))
    boquete(m, lambda x, z, f=0.0: p(2 * B - .24 + x, ZB - .20 + z, f + .014), .32, .34, lambda q: n)
    escombros(m, .25, 1.12, -1.34, -.95, cerca(14, 9), HP, .060)
    escombros(m, .85, 1.35, -1.62, -1.50, cerca(8, 5), 0, .055)


def incendio(m):
    """Muy dañado: la cúpula abierta, tizne en el arco, un boquete en el costado y vigas quemadas del andamiaje de adentro."""
    m.sembrar("incendio")
    c = V((0, 0, ZC))

    def en(az, el):
        def g(x, z, f=0.0):
            t = math.radians(az) + x / RC
            q = max(0.0, min(1.25, el + z / RC))
            P_ = ((0, .80), (.25, .995), (.38, 1.0), (.54, .965), (.70, .885), (.86, .76), (1.0, .60), (1.12, .43), (1.22, .27), (1.32, .14))
            rr = next(a1 + (b1 - a1) * (q - z0) / (z1 - z0) for (z0, a1), (z1, b1) in zip(P_, P_[1:]) if q <= z1)
            return c + V((math.cos(t), math.sin(t), 0)) * (RC * rr + f) + ARRIBA * (q * RC * 1.30 / 1.44 + f * .5)
        return g
    afuera = lambda q: V((q[0], q[1], (q[2] - ZC) * .5))
    boquete(m, en(-62, .62), .62, .50, afuera, 13)
    boquete(m, en(-150, .50), .30, .28, afuera, 9)
    n, p = base((B, -B, 0), (0, 1, 0))
    boquete(m, lambda x, z, f=0.0: p(1.42 + x, ZB - .34 + z, f + .014), .38, .42, lambda q: n)
    for a, b in (((.30, -.66, ZT), (.12, -.38, ZC + .72)), ((.55, -.50, ZT), (.36, -.30, ZC + .52)), ((.35, -1.55, .02), (.62, -1.22, .82)), ((1.30, .40, HP), (.92, .62, HP + .85))):
        m.viga(a, b, .050, .050, tono=por(CARBON, 1.3), bisel=0)
    escombros(m, .98, 1.32, .30, .92, cerca(12, 7), HP, .060)
    escombros(m, .10, .60, -.80, -.62, cerca(8, 5), ZT, .050)
    escombros(m, 1.50, 1.60, .10, .80, cerca(7, 5), 0, .055)


# ---------- tres arreglos, los mismos que en el fuerte persa ----------
_poner, _bloque = mapa.poner, Malla.bloque


def _sin_lo_roto(grupos, *a, **k):
    """Lo del daño no entra en el mapa propio: ahí le haría sombra al edificio sano. Lleva la oclusión por vértice, como toda pieza chica."""
    _poner([([m for m in mallas if m.paneles], e) for mallas, e in grupos], *a, **k)
    for mallas, _ in grupos:
        for m in mallas:
            m.UV2 = getattr(m, "UV2", [(8 / 1024, 1 - 8 / 1024)] * len(m.P))


mapa.poner = _sin_lo_roto
LUGARES = {}


def armar():
    m, alto, golpe, fuego = Malla(5900), Malla(5901), Malla(5902), Malla(5903)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris + alto.tris - antes}")
        antes = m.tris + alto.tris
    with puesto(m, 0, 0, 0, GIRO), puesto(alto, 0, 0, 0, GIRO):
        plataforma(m); van("plataforma")
        n, p = base((-P, -P, 0), (1, 0, 0))
        for s in (-1, 1):
            c = P + s * .87
            azulejo(m, lambda a, b, f=0.0: p(a, b, f + .012), c - .26, c + .26, .050, .350, .024)
            genio(m, lambda a, b, f=0.0: p(a, b, f + .014), c, .072, .300)
        n, p2 = base((P, -P, 0), (0, 1, 0))
        azulejo(m, lambda a, b, f=0.0: p2(a, b, f + .012), P - .26, P + .26, .050, .350, .024)
        genio(m, lambda a, b, f=0.0: p2(a, b, f + .014), P, .072, .300)
        alfombras(m); van("alfombras")
        escalera(m)
        LUGARES["Fuego1"] = lampara(m, -.395, -1.60, -112)
        LUGARES["Fuego2"] = lampara(m, .395, -1.60, -68); van("entrada")
        cuerpo(m); van("cuerpo")
        cupula(m); van("cúpula")
        techo(m, alto); van("cupulitas")
        alminares(m, alto); van("alminares")
        ofrendas(m); alrededor(m); van("alrededor")
    for q, f in ((golpe, golpes), (fuego, incendio)):
        with puesto(q, 0, 0, 0, GIRO):
            f(q)
    print("  " + ", ".join(cuenta), flush=True)
    for q in (m, alto, golpe, fuego):
        O.cerrar(q, 9, .008, rayos=32)
    golpe.paneles = fuego.paneles = []
    return {"sede": m, "sano_alto": alto, "dano1_golpes": golpe, "dano2_incendio": fuego}


if __name__ == "__main__":
    import sede_obra
    taller.sacar("mogola_sede", armar, (1024, 1024), 9, salida=etnia.carpeta(D), huella=(4, 4), obras=taller.con_obra({"sede": sede_obra}, sys.modules[__name__], T, O, ob))
    taller.anotar("edificios/edificio1_9.tscn", LUGARES)
