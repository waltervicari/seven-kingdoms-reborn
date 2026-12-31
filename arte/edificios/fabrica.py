"""La fábrica: 3x3 casilleros, la misma para todas las naciones. Un taller medieval de piedra, ahumado: se trae mineral, sale loza y metal trabajado.

La silueta, los lugares y los colores salen de FACTORY (I_FIRM.RES) y de la lámina de la enciclopedia: un cuerpo de piedra oscura girado, con un
patio abierto detrás del muro del frente; al fondo, la torre clara con el techo grande del reino en un solo faldón hacia la cámara; dos chimeneas
cuadradas adelante, con su banda y su zócalo pintados, la más alta del lado del horno; la rueda dentada parada en el patio; dos losas claras sobre
columnas, a los lados de la puerta; y el horno redondo contra el costado oeste, corrido hacia atrás para dejar libre la esquina de la mercadería: nueve
bultos en el suelo, que cuida bultos.py.

Qué hace la rueda dentada: es la de un molino de afilar. Desde adentro de la torre la mueven los que caminan en una rueda de andar, y ella y la muela de
piedra van clavadas en el mismo eje: dan vueltas juntas, y la muela afila y pule con el pie metido en una artesa de agua. Nada queda haciendo de
cuenta que lo mueven. En la fragua del fondo se calienta el hierro; la pluma, con su aparejo, lleva el crisol hasta los moldes.

Todo se arma derecho, con el frente al sur, y la matriz BASE lo gira y lo lleva a su lugar. Cada parte es una función de este módulo, con la malla
primero, y cada piedra, viga, tabla y tablilla va suelta: así las reconocen la obra y el derrumbe (docs/obra-y-derrumbe.md).
La obra y el derrumbe, en fabrica_obra.py. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).parents[1] / "normandos"), str(pathlib.Path(__file__).parent)]
import malla  # noqa: E402
import obra as O  # noqa: E402
import objetos as ob  # noqa: E402
import taller  # noqa: E402
import bultos  # noqa: E402
from atlas import PX, REG  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, ruido, uvr  # noqa: E402
from mathutils import Matrix  # noqa: E402

GIRO, LUGAR = 24, (.09, -.10)               # cuánto está girado el cuerpo, y dónde cae su centro: se le ven el frente y el costado oeste
BASE = Matrix.Translation((*LUGAR, 0)) @ Matrix.Rotation(math.radians(GIRO), 4, 'Z')
# el cuerpo, en sus propios ejes: u hacia el este, v hacia el fondo
U0, U1, V0, V1 = -1.10, 1.15, -.875, .85
GR, MURO_Z, PRETIL = .15, .80, 1.07         # espesor de los muros, alto del que encierra el patio y del costado del ala oeste
PISO = .03
TU0, TU1, TV0, TV1 = -.42, .36, .12, .85      # la torre
ZOCALO_TORRE = 1.36                          # hasta acá la torre es de piedra oscura
CHO, CHE = (-.91, -.775), (.93, -.775)        # las chimeneas: oeste (la del horno, la más alta) y este
RUEDA = V((.02, -.33, .82))                  # el eje de la rueda dentada
R_RUEDA = .610                                # hasta la punta de los dientes
HORNO, R_HORNO, L_HORNO = (-1.320, -.02, .27), .295, .48     # eje de la bóveda y dónde empieza, su radio y su largo. La boca mira al sur, y delante va la mercadería

PIEDRA = (.46, .405, .37)                      # los muros: lo oscuro
PIEDRA_TORRE = (1.10, 1.04, .95)
PIEDRA_CHIMENEA = (1.34, 1.24, 1.10)
CORNISA = (1.16, .91, .75)                    # la moldura rosada del dibujo
ALERO = (1.50, 1.42, 1.27)                    # lo más claro
CANTERA = ((1, 1, 1), (1, 1, 1), (.90, .93, .97), (1.04, .96, .88), (.80, .80, .82))      # ninguna piedra es del tono de la de al lado
VIEJA = (.62, .54, .48)                       # madera ahumada


def en_el_taller(f):
    """La parte se arma derecha, en los ejes del cuerpo; esto la gira y la lleva a su lugar."""
    @pieza
    def g(m, *a, **k):
        fuera = m.M
        m.M = fuera @ BASE
        try:
            return f(m, *a, **k)
        finally:
            m.M = fuera
    g.__name__, g.__doc__ = f.__name__, f.__doc__
    return g


def suave(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))      # anda también al revés, con a > b
    return t * t * (3 - 2 * t)


def tizne(m, desde, c, radio, fuerza=1.0, alto=1.0):
    """Hollín en los vértices que se agregaron desde el número «desde»: negro contra c y nada a esa distancia. Las manchas del mapa propio no llegan a
    las piezas chicas, y de cerca la boca de una chimenea quedaba limpia. alto = cuánto más llega para arriba y para abajo."""
    c = m.M @ V(c)
    for i in range(desde, len(m.P)):
        q = m.P[i] - c
        d = V((q.x, q.y, q.z / alto)).length / radio + .22 * ruido(m.P[i], 7.0, 5)
        k = fuerza * suave(1.0, .15, d)
        if k > 0:
            m.C[i] = tuple(a * (1 - k * (1 - b)) for a, b in zip(m.C[i], (.165, .17, .18)))


# ---------- piezas de este taller ----------
@pieza
def mamposteria(m, o, d, L, hiladas, tono, huecos=(), tapado=(), ancho=(.15, .30), prof=.036, corte=None, fondo=.08, puntas=(0, 0)):
    """Pared de piedras talladas a golpes, en hiladas que respetan las aberturas: ninguna queda a medio tapar. o = la esquina, en el piso;
    hiladas = las alturas, de abajo hacia arriba; huecos = [(x, z, ancho, alto)], con su fondo oscuro; tapado = lo mismo, donde se apoya otra cosa y
    no hace falta poner piedras; corte(x) = hasta dónde llega. puntas = cuánto sale la primera y la última de cada hilada, para trabar la esquina."""
    o, d = V(o), V(d).normalized()
    n = d.cross(ARRIBA)
    m.muro(o - n * .004, d, L, hiladas[-1], "mampo", huecos, paso=.30, fondo=fondo, tono=por(tono, .50), corte=corte)
    for k, (za, zb) in enumerate(zip(hiladas, hiladas[1:])):
        libres = [(-puntas[0], L + puntas[1])]
        for x, z, w, h in (*huecos, *tapado):
            if z < zb - .03 and z + h > za + .03:
                libres = [q for a, b in libres for q in ((a, min(b, x)), (max(a, x + w), b)) if q[1] - q[0] > .045]
        for a, b in libres:
            x = a
            while x < b - .01:
                w = m.r.uniform(*ancho)
                if b - x - w < ancho[0] * .75:
                    w = b - x
                    if w > ancho[1] * 1.15:
                        w *= m.r.uniform(.42, .58)
                xm = x + w / 2
                techo = min(zb, corte(min(L, max(0, xm)))) if corte else zb
                za_, zb_ = za + .014 * ruido((xm * 2.4, k, 0), 1, 3) * (0 < k), techo + .014 * ruido((xm * 2.4, k + 1, 0), 1, 3) * (k < len(hiladas) - 2)
                sale = prof * m.r.uniform(.75, 1.30)
                if zb_ - za_ > .045:
                    dos = m.r.random() < .16 and zb_ - za_ > .13 and w < .24
                    t = por(tono, 1.06 - .10 * za)
                    for q in ((-.25, .25) if dos else (0,)):
                        alto = (zb_ - za_) / (2 if dos else 1)
                        m.laja(o + d * xm + ARRIBA * ((za_ + zb_) / 2 + (zb_ - za_) * q), d, ARRIBA, n, w - .010, alto - .010, sale * (.8 if dos else 1), t, tosca=.85)
                x += w


@pieza
def hilada(m, c, s, z, h, tono, al_reves=False, reg="sillar", bisel=.017, jit=.007, abierta=False, sucio=0.0):
    """Una hilada de un pilar cuadrado de medio lado s: cuatro bloques en molinete, cada uno dobla su esquina. La que sigue, al revés: así se traban.
    sucio = cuánto más oscuras pueden salir algunas."""
    corte = [2 * s * m.r.uniform(.56, .68) for _ in range(4)]
    for k in range(4):
        largo, prof = corte[k], 2 * s - corte[k - 1]
        p, g = V((-s + largo / 2, -s + prof / 2, z + h / 2)), math.pi / 2 * k
        p = Matrix.Rotation(g, 3, 'Z') @ p
        if al_reves:
            p, g = V((-p.x, p.y, p.z)), -g
        cara = "x-" if al_reves else "x+"
        f = m.r.uniform(.42, .58)
        for a, b in ((0, f), (f, 1)) if abierta else ((0, 1),):      # los del cabezal van de a dos: tan grandes no hay quien los suba
            e = V((((a + b) / 2 - .5) * largo * (-1 if al_reves else 1), 0, 0))
            m.bloque(V((*c, 0)) + p + Matrix.Rotation(g, 3, 'Z') @ e, (largo * (b - a) - .006, prof - .006, h - .005), reg, bisel, g, (m.r.uniform(-.012, .012), m.r.uniform(-.012, .012)),
                     por(por(tono, m.r.choice(CANTERA)), m.r.uniform(.86, 1.10) * (1 - sucio * m.r.random())), jit=jit, sin=("z-",) if abierta else (cara, "y+", "z-"))


@pieza
def zuncho(m, puntos, afuera, eje, ancho=.035, grueso=.012, reg="hierro", tono=1.0):
    """Fleje de hierro que abraza algo: una sola pieza, por la línea de puntos. afuera = para dónde mira en cada uno; eje = a lo ancho."""
    eje = V(eje).normalized()
    lw, lh = REG[reg][2] / PX - .02, REG[reg][3] / PX - .02
    u0, v0 = m.r.uniform(.01, max(.011, lw - ancho - .02)), m.r.uniform(.01, .05)
    L = [0.0]
    for a, b in zip(puntos, puntos[1:]):
        L.append(L[-1] + (V(b) - V(a)).length)
    esc = min(1.0, (lh - .06) / L[-1])
    q = lambda i, a, e: V(puntos[i]) + eje * (ancho / 2 * a) + V(afuera[i]) * e
    t = por(m.r.uniform(.88, 1.1), tono)
    for i in range(len(puntos) - 1):
        va, vb = v0 + L[i] * esc, v0 + L[i + 1] * esc
        for (a0, e0), (a1, e1), n, k in (((-1, grueso), (1, grueso), None, 1.0), ((-1, 0), (-1, grueso), -eje, .8), ((1, 0), (1, grueso), eje, .8)):
            nn = [V(afuera[i]), V(afuera[i]), V(afuera[i + 1]), V(afuera[i + 1])] if n is None else [n] * 4
            m.cara([q(i, a0, e0), q(i, a1, e1), q(i + 1, a1, e1), q(i + 1, a0, e0)], [uvr(reg, u0, va), uvr(reg, u0 + ancho, va), uvr(reg, u0 + ancho, vb), uvr(reg, u0, vb)],
                   n if n is not None else V(afuera[i]) + V(afuera[i + 1]), por(t, k), normales=nn)


def panza(x0, x1, y0, y1, z0, z1, u, hund, lado):
    """La forma de un faldón vencido: cuánto baja en cada punto, y el punto (x, y) del techo, a la altura e sobre él. Lo que lo sostiene sale de la misma
    cuenta, así lo toca."""
    pend, w = (z1 - z0) / (y1 - y0), x1 - x0
    h = lambda q: -hund * math.sin(math.pi * min(1, max(0, (q.x - x0) / w)) ** (1 + lado)) * (.55 + .45 * math.sin(math.pi * min(1, max(0, (q.y - y0) / (y1 - y0))))) + .010 * ruido(q, 3.5, u) + .012 * ruido(q, 1.6, u + 2)
    return h, lambda x, y, e=0.0: (lambda a: a + ARRIBA * (h(a) + e))(V((x, y, z0 + (y - y0) * pend)))


def en_panza(m, a, b, ancho, alto, plano, e, segs, **k):
    """Una viga que sigue la panza del techo, de a a b (x, y), con el medio a la altura e del faldón: se hace derecha y se dobla. De lejos, derecha."""
    segs = 1 if malla.BAJO else segs
    p, q = (V((*r, 10.0)) for r in (a, b))
    d = (q - p) / segs
    desde, M = len(m.P), m.M
    m.viga(p, q, ancho, alto, segs=segs, **k)
    fuera = M.inverted()
    pts = [plano(p.x + d.x * i, p.y + d.y * i, e).z for i in range(segs + 1)]
    for i in range(desde, len(m.P)):
        w = fuera @ m.P[i]
        f = min(segs, max(0, ((w.x - p.x) * d.x + (w.y - p.y) * d.y) / d.length_squared))
        j = min(segs - 1, int(f))
        m.P[i] = M @ V((w.x, w.y, w.z - 10 + pts[j] + (pts[j + 1] - pts[j]) * (f - j)))


@pieza
def techo_vencido(m, x0, x1, y0, y1, z0, z1, pinta, tono, u, hund=.040, faltan=.04, listones=(.36,), piedras=3, lado=None):
    """Tablillas de una sola caída, hacia el frente: el faldón se vence al medio, faltan tablillas, un listón cruzado y piedras que lo aprietan.
    Devuelve z(x, y), la cara de abajo del techo."""
    w = x1 - x0
    h, plano = panza(x0, x1, y0, y1, z0, z1, u, hund, m.r.uniform(-.25, .25) if lado is None else lado)
    m.tejado((x0, y0, z0), (x1, y0, z0), (x0, y1, z1), (x1, y1, z1), tono, h, pinta, u=u, grueso=.019, faltan=faltan, suelto=1.25)
    k = 2 if malla.BAJO else 4
    for x, s in ((x0, -1), (x1, 1)):                  # tablas del costado, por tramos: siguen la panza
        for i in range(2):
            a, b = plano(x + s * .006, y0 - .01 + (y1 - y0) * i / 2, -.010), plano(x + s * .006, y0 + (y1 - y0) * (i + 1) / 2, -.010)
            m.viga(a, b, .020, .052, tono=m.r.uniform(.70, .90), bisel=.15)
    for i in range(k):
        a, b = plano(x0 - .012 + (w + .024) * i / k, y1, .006), plano(x0 - .012 + (w + .024) * (i + 1) / k, y1, .006)
        m.viga(a, b, .055, .030, tono=.8, bisel=.2)
    for i in range(6):                                 # contra la cumbrera, una tabla abajo: si no, entre tablilla y tablilla se ve el pasto
        a, b = x0 + w * i / 6, x0 + w * (i + 1) / 6
        m.cara([plano(a, y1 - .17 * (y1 - y0), -.012), plano(b, y1 - .17 * (y1 - y0), -.012), plano(b, y1, -.012), plano(a, y1, -.012)], [uvr("hueco", .1, .05)] * 4, ARRIBA)
    for t in listones:
        y = y0 + (y1 - y0) * t
        for i in range(3):
            a, b = x0 - .03 + (w + .06) * i / 3, x0 - .03 + (w + .06) * (i + 1) / 3
            m.viga(plano(a, y + .012 * i, .030), plano(b, y + .012 * (i + 1), .030), .032, .020, tono=m.r.uniform(.9, 1.15))
        for i in range(piedras):
            m.roca(plano(x0 + w * (i + m.r.uniform(.25, .75)) / piedras, y - .055, .026), m.r.uniform(.028, .040), .7, m.r.uniform(.6, .75))
    return plano


# ---------- los muros ----------
P_X, P_W, P_H, P_R = .0, .29, .34, .145                    # la puerta: medio, ancho, dónde arranca el arco y su radio
VENTANAS = (-.590, -.350, .355, .600)
V_Z, V_W, V_H = .505, .135, .165
SUR = V((U0 + .39, V0, 0))                                # el frente va de chimenea a chimenea


@en_el_taller
def muro_frente(m):
    """El que se ve entero: piedras oscuras entre las dos chimeneas, con la puerta y las cuatro ventanas del dibujo. Por adentro, lisa y ahumada."""
    L = CHE[0] - .20 - SUR.x
    huecos = [(P_X - P_W / 2 - SUR.x, -.02, P_W, P_H + P_R + .02)] + [(x - V_W / 2 - SUR.x, V_Z, V_W, V_H) for x in VENTANAS]
    marcos = [(P_X - P_W / 2 - .092 - SUR.x, -.05, P_W + .184, P_H + .05)] + [(x - V_W / 2 - .028 - SUR.x, V_Z, V_W + .056, V_H) for x in VENTANAS]
    mamposteria(m, SUR, (1, 0, 0), L, [-.02, .15, .33, V_Z, V_Z + V_H, MURO_Z], PIEDRA, huecos, tapado=marcos)
    m.muro((SUR.x + L, V0 + GR, 0), (-1, 0, 0), L, MURO_Z, "mampo", paso=.4, tono=por(PIEDRA, 1.05))


@en_el_taller
def muro_oeste(m):
    """El costado del horno. Atrás es la pared del ala, más alta: hace de pretil del techo negro."""
    f = -.16                                          # donde termina el ala
    horno = lambda v: (v - (HORNO[1] + L_HORNO), -.05, L_HORNO, .45)
    t = por(PIEDRA, .66)                              # le da el sol de lleno
    mamposteria(m, (U0, V1, 0), (0, -1, 0), V1 - f, [-.02, .17, .34, .50, .66, MURO_Z, .94, PRETIL], t, tapado=[horno(V1)], puntas=(.03, 0))
    mamposteria(m, (U0, f, 0), (0, -1, 0), f - CHO[1] - .20, [-.02, .17, .34, .50, .66, MURO_Z], t, tapado=[horno(f)])
    m.muro((U0 + GR, CHO[1] + .20, 0), (0, 1, 0), -.16 - CHO[1] - .20, MURO_Z, "mampo", paso=.4, tono=por(PIEDRA, .95))


@en_el_taller
def muros_de_atras(m):
    """El este y el norte: se ven al girar la cámara. Las mismas piedras oscuras del frente, más anchas, sobre un paño liso."""
    este, norte, t = V((U1, CHE[1] + .20, 0)), V((U1, V1, 0)), por(PIEDRA, 1.05)
    ancho = (.18, .32)
    mamposteria(m, este, (0, 1, 0), .15 - este.y, [-.02, .26, .54, MURO_Z], t, ancho=ancho)
    mamposteria(m, (U1, .15, 0), (0, 1, 0), V1 - .15, [-.02, .26, .54, .80, 1.06, 1.32, 1.56], t, ancho=ancho, corte=lambda x: 1.20 + .36 * x / (V1 - .15), tapado=[(V1 - .15 - .12, -.1, .2, 2)])
    mamposteria(m, (U1 - GR, .15, 0), (0, -1, 0), .15 - este.y, [-.02, .18, .34, .50, .65, MURO_Z], por(PIEDRA, .95))
    mamposteria(m, norte, (-1, 0, 0), U1 - TU1, [-.02, .26, .54, .80, 1.08, 1.34, 1.60], t, ancho=ancho, tapado=[(-.02, -.1, .12, 2)])
    mamposteria(m, (TU0, V1, 0), (-1, 0, 0), TU0 - U0, [-.02, .26, .54, .80, 1.06, 1.42], t, ancho=ancho, corte=lambda x: max(1.04, 1.44 - .8155 * x), tapado=[(TU0 - U0 - .10, -.1, .2, 2)])
    for (x, y), tope in (((U1, V1), 1.50), ((U0, V1), PRETIL - .02)):                 # las esquinas, trabadas
        z, i = -.02, 0
        while z < tope - .05:
            h = min(m.r.uniform(.12, .19), tope - z)
            a, b = ((.24, .15) if i % 2 else (.15, .24))
            sx = 1 if x > 0 else -1
            m.bloque((x - sx * (a / 2 - .030), y - b / 2 + .030, z + h / 2), (a, b, h * .95), "roca", .018, m.r.uniform(-.04, .04), jit=.010, tono=por(PIEDRA, m.r.uniform(1.0, 1.3)), sin=("x-" if sx > 0 else "x+", "y-", "z-"))
            z += h
            i += 1


@en_el_taller
def cornisa(m):
    """Las losas rosadas que tapan los muros del patio: lo claro que dibuja la planta del edificio desde arriba."""
    ve = CHE[1] + .20
    for o, d, L in ((V((U0 + GR / 2 - .008, V1 + .02, PRETIL)), V((0, -1, 0)), V1 + .02 + .20), (V((SUR.x, V0 + GR / 2, MURO_Z)), V((1, 0, 0)), CHE[0] - .20 - SUR.x), (V((U0 + GR / 2, -.17, MURO_Z)), V((0, -1, 0)), -.17 - CHO[1] - .20), (V((U1 - GR / 2, ve, MURO_Z)), V((0, 1, 0)), .13 - ve)):
        x = 0.0
        while x < L - .01:
            w = m.r.uniform(.17, .33)
            if L - x - w < .13:
                w = L - x
            n = (ARRIBA + V((m.r.uniform(-.06, .06), m.r.uniform(-.06, .06), 0))).normalized()
            m.bloque(o + d * (x + w / 2) + ARRIBA * .030 + d.cross(ARRIBA) * m.r.uniform(-.006, .010), (w - .008, GR + m.r.uniform(.055, .080), m.r.uniform(.058, .078)), "roca", .016, math.atan2(d.y, d.x), (m.r.uniform(-.05, .05), m.r.uniform(-.03, .03)),
                     tono=por(CORNISA, m.r.uniform(.88, 1.10)), jit=.007, sin=("z-",))
            x += w


@en_el_taller
def ventanas(m):
    """Las cuatro del frente: marco de piedra clara, dos barrotes y el tizne arriba."""
    for x in VENTANAS:
        t = lambda: por(CORNISA, m.r.uniform(.64, .82))
        y = V0 - .020
        m.bloque((x, y, V_Z - .018), (V_W + .085, .075, .042), "roca", .008, tono=t(), jit=.003, sin=("y+",))
        m.bloque((x, y, V_Z + V_H + .020), (V_W + .095, .070, .048), "roca", .008, tono=t(), jit=.004, sin=("y+",))
        for s in (-1, 1):
            m.bloque((x + s * (V_W / 2 + .013), y + .006, V_Z + V_H / 2), (.034, .058, V_H - .004), "roca", .006, tono=t(), jit=.003, sin=("y+", "z+", "z-"))
            m.viga((x + s * V_W * .18, V0 + .030, V_Z), (x + s * V_W * .18, V0 + .030, V_Z + V_H), .014, .014, arriba=(0, 1, 0), reg="hierro", tono=1.1, caps=False, bisel=0)
        m.cara([V((x + a * V_W / 2, V0 + .038, V_Z + b * V_H)) for a, b in ((-1, 0), (1, 0), (1, 1), (-1, 1))], [uvr("hueco", .1, .05)] * 4, (0, -1, 0), (.8, .8, .8))
        m.mancha((x, V0 - .02, V_Z + V_H + .05), "hollin", .13, 0, .75)
        m.mancha((x, V0 - .02, V_Z - .04), "chorro", .06, .28, .8)


@en_el_taller
def puerta(m):
    """Arco de dovelas toscas con dos hojas de tabla vieja y un umbral gastado."""
    o, d = V((P_X, V0, 0)), V((1, 0, 0))
    z = 0.0
    for s in (-1, 1):
        z = 0.0
        for i in range(3):
            h = P_H / 3
            a = .120 if (i + (s > 0)) % 2 else .084
            m.bloque(o + V((s * (P_W / 2 + a / 2 - .012), -.018, z + h / 2)), (a, .075, h * .96), "roca", .012, jit=.006, tono=por(CORNISA, m.r.uniform(.68, .88)), sin=("y+",))
            z += h
    k = 7
    for i in range(k):
        an, g = math.pi * (i + .5) / k, .084
        B = Matrix((d * math.sin(an) + ARRIBA * math.cos(an), V((0, 1, 0)), ARRIBA * math.sin(an) - d * math.cos(an))).transposed().to_4x4()
        r = P_R + g / 2 - .010
        m.bloque(o + V((-math.cos(an) * r, -.020, P_H + math.sin(an) * r)), (math.pi * r / k * .97, .090, g * m.r.uniform(.96, 1.10)), "roca", .012, base=B, tono=por(CORNISA, m.r.uniform(.72, .92)), jit=.004, sin=("y+",))
    O.hojas_porton(m, o + V((-P_W / 2, 0, 0)), o + V((P_W / 2, 0, 0)), V((0, -1, 0)), P_H, P_H + P_R, fondo=.045, abierta=.16, tono=(.40, .29, .22), banda=None, chapas=(.29, .09))
    for x, w in ((-.095, .165), (.085, .185)):
        m.laja(o + V((x, -.075, .010)), d, V((0, 1, 0)), ARRIBA, w, .15, .032, por(CORNISA, .72), tosca=.8)


# ---------- las chimeneas ----------
@pieza
def brocal(m, c, s, g, z, h, tono):
    """La boca: ocho bloques parados en rueda, dos por lado, que dejan el hueco abierto. Adentro, todo negro."""
    for o, d, L in O.lados(2 * s, 2 * s, *c):
        n, f = d.cross(ARRIBA), m.r.uniform(.42, .58)
        for a, b in ((0, f), (f, 1)):
            largo = (L - g) * (b - a)
            m.bloque(o + d * ((L - g) * (a + b) / 2) - n * (g / 2) + ARRIBA * (z + h / 2 + m.r.uniform(-.004, .008)), (largo - .006, g - .004, h - .005), "sillar", .015, math.atan2(d.y, d.x),
                     (m.r.uniform(-.02, .02), m.r.uniform(-.03, .03)), por(por(tono, m.r.choice(CANTERA)), m.r.uniform(.82, 1.05)), jit=.009, sin=("z-",))
    b, hondo = s - g + .002, h - .026               # el fondo, justo encima de la hilada que vuela
    q = [V((c[0] + x * b, c[1] + y * b, z + h - .012)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in range(4):
        u, v = q[i], q[(i + 1) % 4]
        m.cara([u, v, v - ARRIBA * hondo, u - ARRIBA * hondo], [uvr("hueco", .1, .05)] * 4, V((*c, 0)) - V(((u.x + v.x) / 2, (u.y + v.y) / 2, 0)), (.6, .6, .6))
    m.cara([p - ARRIBA * hondo for p in q], [uvr("hueco", .1, .05)] * 4, ARRIBA, (.4, .4, .4))


def chorreado(m, desde, c, s, tope, largo, fuerza=.80):
    """Hollín que bajó con la lluvia por dos caras, la del frente y la del oeste, en lenguas de distinto largo: por piedra, en los vértices."""
    c = m.M @ V((*c, 0))
    fr, oe = (m.M.to_3x3() @ V(q) for q in ((0, -1, 0), (-1, 0, 0)))
    for i in range(desde, len(m.P)):
        p, q = m.P[i], m.P[i] - c
        a, b = q.dot(fr), q.dot(oe)
        if max(a, b) < s * .55 or m.X[i] > .5:
            continue
        x = (b if a > b else a + 9) / s
        baja = largo * (.62 + .75 * ruido((x * 1.9, c.x, 1), 1.0, 7))
        k = fuerza * suave(baja, baja * .10, tope - p.z)
        if k > 0:
            m.C[i] = tuple(e * (1 - k * (1 - r)) for e, r in zip(m.C[i], (.205, .21, .22)))


def _chimenea(m, c, alto, s0, s1, flejes):
    """Pilar cuadrado que se afina, de bloques trabados; zócalo de tablas pintadas, banda pintada entre dos flejes y un cabezal más ancho que vuela
    en dos hiladas. El hollín baja desde la boca."""
    tope = alto - .285
    medio = lambda z: s0 + (s1 - s0) * min(1, max(0, z / tope))
    piel = lambda z: por(PIEDRA_CHIMENEA, por(1.08 - .64 * suave(tope * .50, tope * .98, z + .14 * ruido((z * 5, c[0], 0), 1.0)) - .15 * max(0, 1 - z / .6), (1, 1 - .02 * z, 1 - .04 * z)))
    for k, (o, d, L) in enumerate(O.lados(1, 1)):          # lo oscuro de adentro, que asoma por las juntas
        a, b, e, f = (V((c[0] + q.x * 2 * (medio(z) - .026), c[1] + q.y * 2 * (medio(z) - .026), z)) for q, z in ((o, 0), (o + d, 0), (o + d, tope), (o, tope)))
        m.cara([a, b, e, f], [uvr("roca", .3 + k + x, y) for x, y in ((0, .68), (.36, .68), (.34, .02), (.02, .02))], d.cross(ARRIBA), por(PIEDRA_CHIMENEA, .34))
    z, i, pilar = -.02, 0, len(m.P)
    while z < tope - .01:
        h = m.r.uniform(.095, .150)
        fina = i % 5 == 4
        if fina:
            h = .052
        if tope - z - h < .07:
            h = tope - z
        s = medio(z + h / 2) + (.014 if fina else m.r.uniform(-.003, .004))
        hilada(m, c, s, z, h, por(piel(z), 1.08 if fina else 1.0), i % 2 == 1, sucio=.12 + .34 * suave(.25, .95, z / tope))
        z += h
        i += 1
    # el cabezal: dos hiladas que vuelan y la boca, abierta de verdad: un cuarto de casillero, negra de hollín
    desde = len(m.P)
    for sale, h, t in ((.036, .070, .42), (.074, .110, .80)):
        hilada(m, c, s1 + sale, z, h, por(PIEDRA_CHIMENEA, t), i % 2 == 1, bisel=.016, jit=.009, abierta=True)
        z += h
        i += 1
    brocal(m, c, s1 + .058, .088, z, .105, por(PIEDRA_CHIMENEA, .80))
    z += .105
    tizne(m, desde, (*c, z + .01), s1 + .165, .95, .62)
    chorreado(m, pilar, c, s1, tope - .19, tope * .34, .92)
    chorreado(m, desde, c, s1 + .07, z, .30)
    # zócalo y banda del reino, de tablas, apretados con flejes
    adentro = 1 if c[0] < 0 else -1                        # para qué lado está el muro del frente
    vuelta = lambda s, zz: ([V((c[0] + x * s, c[1] + y * s, zz)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))])
    fuera = [V(q).normalized() for q in ((-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0), (-1, -1, 0))]
    za, zb = tope - .215, tope - .015
    for (o, d, L) in O.lados(1, 1):
        n, g = d.cross(ARRIBA), .018
        s = medio(.14) + .016
        k = 5
        for j in range(k):
            x = -1 + 2 * (j + .5) / k
            p = V((*c, 0)) + d * (x * (s + .006)) + n * s
            if n.y > .5 or (n.x * adentro > .5 and p.y > V0 - .02):
                continue
            m.viga(p + ARRIBA * -.01, p + ARRIBA * (.262 + m.r.uniform(-.014, .014)) - n * .006, 2 * s / k * .97, g, n, .12, reg="tabla", tono=m.r.uniform(.92, 1.15), x=1.0, oculta=-n)
        s = medio(zb) + .016
        for j in range(2):
            p = V((*c, za + (zb - za) * (j + .5) / 2)) + n * s
            m.viga(p - d * (s + .008), p + d * (s + .008), (zb - za) / 2 - .003, g, n, .12, reg="tabla", tono=m.r.uniform(.92, 1.15), x=1.0, oculta=-n)
    s = medio(.14) + .026
    zuncho(m, [V((c[0] + x * s, y, .205)) for x, y in ((adentro, V0 - .045), (adentro, c[1] - s), (-adentro, c[1] - s), (-adentro, c[1] + s))],
           [V((adentro, 0, 0)), V((adentro, -1, 0)).normalized(), V((-adentro, -1, 0)).normalized(), V((-adentro, 0, 0))], ARRIBA, .026, .010)
    for zz, s, ancho in ((za + .004, medio(zb) + .026, .022), (zb - .004, medio(zb) + .026, .022), *((f * tope, medio(f * tope) + .008, .034) for f in flejes)):
        zuncho(m, vuelta(s, zz), fuera, ARRIBA, ancho, .010)


@en_el_taller
def chimenea_oeste(m):
    _chimenea(m, CHO, 2.72, .195, .155, (.43, .66))


@en_el_taller
def chimenea_este(m):
    _chimenea(m, CHE, 2.28, .205, .170, (.55,))


# ---------- la torre y el techo grande ----------
TECHO = (TU0 - .20, TU1 + .19, TV0 - .14, TV1 + .14, 2.09, 2.52)       # x0, x1, y0, y1, z0, z1
FORMA = dict(u=2.15, hund=.045, lado=.10)
_, FALDON = panza(*TECHO, **FORMA)
# de arriba para abajo: las tablillas, los cabios, las soleras y el muro. Cada cosa apoya en la de abajo; el entablado es una lámina, y el taller de la obra
# no la cuenta como apoyo: por eso los cabios llegan hasta las tablillas
CABIO, SOLERA = -.0405, -.0925                         # a qué altura del faldón va el medio de cada una: las dos miden 0,05 de alto
BAJO_SOLERA = SOLERA - .027


@en_el_taller
def torre(m):
    """Paños encalados hace años y ahumados, con sillares en las esquinas, una moldura y ventanas angostas. Hasta la moldura es de la piedra oscura de los
    muros: adelante, contra ella se recorta la rueda; atrás, así no queda una pared blanca del techo al piso."""
    for k, (o, d, L) in enumerate(O.lados(TU1 - TU0, TV1 - TV0, (TU0 + TU1) / 2, (TV0 + TV1) / 2)):
        n = d.cross(ARRIBA)
        frente = k in (0, 2)
        za = ZOCALO_TORRE if frente else (.95 if k == 3 else 1.15)         # los costados, sólo por encima de las alas
        tope = lambda x, o=o, d=d, e=(SOLERA - .0115 if frente else BAJO_SOLERA): FALDON((o + d * x).x, (o + d * x).y, e).z       # hasta debajo de la solera
        t = PIEDRA_TORRE if k == 0 else por(PIEDRA_TORRE, (.80, .69, .74) if k == 2 else (.86, .82, .78))
        O.sillares(m, o, d, L, za, max(tope(0), tope(L), tope(L / 2)), k * 1.7 + .4, paso=.24, tono=t, corte=lambda x, za=za, tope=tope: tope(x) - za)
        for x, s in ((0, 1), (L, -1)) if frente else ():                   # esquinas trabadas: doblan al costado
            z, i = (ZOCALO_TORRE + .02 if k == 0 else -.02), int(s > 0)
            zf = tope(x) - .022
            while z < zf - .03:
                h = min(m.r.uniform(.10, .18), zf - z)
                a, b = (.18, .11) if i % 2 else (.11, .18)
                m.bloque(o + d * (x + s * (a / 2 - .020)) - n * (b / 2 - .020) + ARRIBA * (z + h / 2), (a, b, h * .96), "sillar", .012, math.atan2(d.y, d.x), jit=.006,
                         tono=por(PIEDRA_TORRE if k == 0 else (.80, .73, .66), m.r.uniform(.82, 1.06)), sin=("z-", "x+" if s > 0 else "x-", "y+"))
                z += h
                i += 1
        if frente:
            O.cordon(m, o, d, L, ZOCALO_TORRE, .046, .044, 4, 1.02 if k == 0 else .80)
        if k == 0:
            mamposteria(m, o, d, L, [-.02, .60, .76, .92, 1.08, 1.22, ZOCALO_TORRE], por(PIEDRA, .92), tapado=[(-.1, -.1, 1, .7)], ancho=(.15, .28))
        if k == 2:
            mamposteria(m, o, d, L, [-.02, .26, .52, .80, 1.08, ZOCALO_TORRE], por(PIEDRA, 1.05), tapado=[(-.02, -.1, .10, 2), (L - .08, -.1, .10, 2)], ancho=(.17, .30))
        for x, z, w, h in {0: ((L * .34, 1.55, .10, .27), (L * .66, 1.55, .10, .27)), 2: ((L * .50, 1.66, .11, .34),), 3: ((L * .52, 1.70, .10, .27),)}.get(k, ()):
            O.ventana_arco(m, o, d, x - w / 2, z, w, h, 1, 1.08 if k == 0 else .86)
            m.mancha(o + d * x + n * .01 + ARRIBA * (z + h * .92), "hollin", .15 if k == 0 else .22, 0, .7 if k == 0 else .85)
        if k:
            m.mancha(o + d * L * .75 + n * .01 + ARRIBA * (tope(L * .75) - .02), "hollin", .30, 0, .7)
    m.mancha((TU0 + .25, TV0, .95), "hollin", .34, 0, .75)
    m.mancha((TU1 - .10, TV0, 1.05), "hollin", .30, 0, .85)


@en_el_taller
def armazon_del_techo(m):
    """Lo que sostiene el faldón: las soleras sobre los muros, los cabios de punta a punta, que asoman por el alero, y dos tornapuntas."""
    x0, x1, y0, y1, _, _ = TECHO
    for y in (TV0 + .036, TV1 - .036):
        en_panza(m, (x0 + .006, y), (x1 - .006, y), .060, .050, FALDON, SOLERA, 4, tono=.75)
    k = 5                                                 # caen donde se dobla el entablado de m.tejado
    xs = [min(x1 - .024, max(x0 + .024, x0 + (x1 - x0) * i / k)) for i in range(k + 1)]
    for x in xs:                                          # de lejos, sólo la punta que se ve
        en_panza(m, (x, y0 + .020), (x, y0 + .34 if malla.BAJO else y1 - .030), .042, .050, FALDON, CABIO, 4, tono=m.r.uniform(.72, .95), bisel=.12)
    for x in (xs[1], xs[4]):
        m.viga((x, TV0 - .012, 1.74), FALDON(x, y0 + .050, CABIO - .040), .034, .038, tono=.8, bisel=.12, caps=False)


@en_el_taller
def techo_grande(m):
    """Lo que se reconoce de lejos: el faldón del reino, entero y volcado a la cámara, con sus remiendos sin pintar."""
    techo_vencido(m, *TECHO, lambda f, x: ruido((x * 3.4, f * .20, 11), 1.0, 11) < .44, (1, 1, 1), faltan=.03, **FORMA)


# ---------- las alas ----------
AO = (U0 + GR + .022, TU0 - .01, -.225, V1 + .09, 1.10, 1.52)         # la del oeste: x0, x1, y0, y1, z contra el pretil, z contra la torre


@en_el_taller
def ala_oeste(m):
    """El galpón del carbón y la arcilla: un frente de tablas viejas que da al patio y las vigas de su techo."""
    x0, x1, y0, y1, za, zb = AO
    L = TU0 - U0 - GR
    O.pared_tablas(m, V((U0 + GR, -.16, 0)), V((1, 0, 0)), L, PISO, za - .02, [(L * .30, .05, .20, .55)], ancho=.070, tono=VIEJA)
    k = 4
    for i in range(k):                          # el triángulo de arriba, tabla por tabla
        a = U0 + GR + L * (i + .5) / k
        z = za + (zb - za) * (a - x0) / (x1 - x0)
        m.tabla((a, -.165, za - .06), (a, -.165, z - .055), L / k * .97, .018, (0, -1, 0), por(VIEJA, m.r.uniform(.9, 1.15)))
    for y in (-.13, .35, V1 - .04):
        m.viga((x0 + .005, y, za - .045), (x1, y, zb - .055), .045, .050, tono=.65, caps=not malla.BAJO)
    m.viga((x0 + .020, -.17, 1.005), (x0 + .020, V1, 1.005), .050, .055, tono=.7)
    m.cara([V((x0, -.13, .6)), V((x1, -.13, .6)), V((x1, -.13, zb - .06)), V((x0, -.13, za - .03))], [uvr("hueco", .1, .05)] * 4, (0, -1, 0))
    for i, z in enumerate((.87, .97)):          # el muro, que ahí termina de canto
        m.bloque((U0 + GR / 2, -.165, z + .045), (GR + .02, .10, .085), "roca", .012, .02 * i, jit=.006, tono=por(PIEDRA, 1.3), sin=("y+",))


@en_el_taller
def techo_oeste(m):
    """Tablas negras de brea que caen contra el pretil."""
    x0, x1, y0, y1, za, zb = AO
    O.techo_tablas(m, (x0, y1, za), (x0, y0, za), (x1, y1, zb), (x1, y0, zb), ancho=.105, tono=(.072, .066, .064), grueso=.026, desorden=.9, hundir=lambda p: -.030 * math.sin(math.pi * min(1, max(0, (p.y - y0) / (y1 - y0)))), listones=(), palos=2, piedras=3, faltan=.0)


AE = (TU1 + .01, U1 + .09, .06, V1 + .10, 1.24, 1.66)


@en_el_taller
def ala_este(m):
    """El frente de la fragua, con su moldura y su techo pardo sin pintar."""
    o, L = V((TU1, .15, 0)), U1 - TU1
    mamposteria(m, o, (1, 0, 0), L, [-.02, .60, .75, .90, 1.05, 1.20], por(PIEDRA, 1.10), tapado=[(-.1, -.1, 1, .7), (.25, .6, .38, .42)], ancho=(.14, .26))
    O.cordon(m, o, V((1, 0, 0)), L, 1.13, .050, .055, 4, por(CORNISA, .82)[0])
    for y in (.13, V1 - .02):
        z = AE[4] + (y - AE[2]) * (AE[5] - AE[4]) / (AE[3] - AE[2])
        m.viga((AE[0], y, z - .055), (AE[1] - .04, y, z - .055), .050, .046, tono=.75)
    m.mancha((TU1 + .44, .15, 1.0), "hollin", .34, 0, .95)


@en_el_taller
def techo_este(m):
    techo_vencido(m, *AE, None, (.92, .74, .62), 5.3, hund=.030, faltan=.05, listones=(.42,), piedras=2)


# ---------- el patio ----------
@en_el_taller
def piso_del_patio(m):
    """Losas negras de carbonilla."""
    a, b, c, d = U0 + GR, U1 - GR, V0 + GR, .15
    for x0, x1 in ((a, (a + b) / 2), ((a + b) / 2, b)):
        m.cara([V((x0, c, PISO)), V((x1, c, PISO)), V((x1, d, PISO)), V((x0, d, PISO))], [uvr("mampo", 3 + x0 + p * (x1 - x0), .02 + q * .8) for p, q in ((0, 1), (1, 1), (1, 0), (0, 0))], ARRIBA, (.62, .56, .52))
    m.mancha((.70, -.05, PISO), "hollin", .30, 0, .9)
    m.mancha((.05, -.45, PISO), "hollin", .45, 0, .7)


@en_el_taller
def apoyos_de_la_rueda(m):
    """Los dos pilares donde descansa el eje, cada uno con su cojinete de roble sujeto por un fleje."""
    for y, s in ((RUEDA.y - .336, .056), (RUEDA.y + .20, .062)):
        z, i = PISO, 0
        while z < RUEDA.z - .13:
            h = min(m.r.uniform(.11, .16), RUEDA.z - .10 - z)
            m.bloque((RUEDA.x, y, z + h / 2), (s * 3.4 - .02 * i, s * 2, h * .97), "roca", .014, m.r.uniform(-.03, .03), jit=.007, tono=por(PIEDRA, m.r.uniform(1.0, 1.25)), sin=("z-",))
            z += h
            i += 1
        m.bloque((RUEDA.x, y, z + .035), (.17, s * 1.7, .070), "tabla", .010, tono=por(VIEJA, 1.2), sin=("z-",))
        an = [math.pi * i / (4 if malla.BAJO else 8) for i in range((4 if malla.BAJO else 8) + 1)]
        aro = [(V((RUEDA.x + math.cos(a) * .052, y, RUEDA.z + math.sin(a) * .052)), V((math.cos(a), 0, math.sin(a)))) for a in an]
        aro = [(V((RUEDA.x + .052, y, z + .050)), V((1, 0, 0)))] + aro + [(V((RUEDA.x - .052, y, z + .050)), V((-1, 0, 0)))]
        zuncho(m, [q[0] for q in aro], [q[1] for q in aro], (0, 1, 0), .050, .012, tono=1.2)


@en_el_taller
def artesa(m):
    """El agua donde se moja la muela."""
    x, y, z = RUEDA.x, RUEDA.y - .195, RUEDA.z - .27
    for s in (-1, 1):
        for i in range(3):
            m.bloque((x + s * .17, y, PISO + (z - PISO) * (i + .5) / 3), (.085 - .004 * i, .13, (z - PISO) / 3 - .004), "roca", .012, m.r.uniform(-.05, .05), jit=.004, tono=por(PIEDRA, m.r.uniform(1.0, 1.25)), sin=("z-",))
        m.tabla((x - .25, y + s * .072, z + .055), (x + .25, y + s * .072, z + .055), .115, .020, (0, s, 0), por(VIEJA, 1.3), dorso=True)
        m.tabla((x + s * .24, y - .070, z + .055), (x + s * .24, y + .070, z + .055), .115, .020, (s, 0, 0), por(VIEJA, 1.3), dorso=True)
    m.cara([V((x + a * .24, y + b * .065, z + .080)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("hueco", .1, .05)] * 4, ARRIBA, (1.4, 2.0, 2.4))


@en_el_taller
def fragua(m):
    """El hogar de ladrillo contra el ala, con su campana y las brasas. Devuelve dónde arde."""
    cx, y0, w, f = TU1 + .415, .15, .38, .24
    mamposteria(m, (cx - w / 2, y0 - f, PISO), (1, 0, 0), w, [-.02, .12, .24], por(PIEDRA, 1.05), ancho=(.13, .20), prof=.022)
    for s in (-1, 1):
        o, d = (V((cx - w / 2, y0, PISO)), (0, -1, 0)) if s < 0 else (V((cx + w / 2, y0 - f, PISO)), (0, 1, 0))
        m.muro(o, d, f, .24, "ladrillo", tono=(1.0, .95, .9), v0=.28)
    for i in range(3):
        m.bloque((cx - w / 2 + w * (i + .5) / 3, y0 - f / 2, PISO + .255), (w / 3 - .006, f + .03, .035), "roca", .008, jit=.004, tono=por(CORNISA, m.r.uniform(.6, .75)), sin=("z-", "y+"))
    for _ in range(9 if not malla.BAJO else 5):
        m.roca((cx + m.r.uniform(-.13, .13), y0 - f / 2 + m.r.uniform(-.06, .05), PISO + .275), m.r.uniform(.024, .040), .7, m.r.uniform(.05, .12))
    # la campana, de ladrillo ahumado, sobre dos ménsulas y una viga
    zb, zt, e = .62, 1.05, .20
    for s in (-1, 1):
        m.bloque((cx + s * (w / 2 - .03), y0 - .09, zb - .045), (.065, .19, .075), "roca", .010, jit=.004, tono=por(CORNISA, .7), sin=("y+",))
    m.viga((cx - w / 2 - .02, y0 - e, zb + .022), (cx + w / 2 + .02, y0 - e, zb + .022), .055, .060, tono=.6)
    a0, a1 = V((cx - w / 2, y0 - e, zb + .05)), V((cx + w / 2, y0 - e, zb + .05))
    b0, b1 = V((cx - w * .27, y0 - .03, zt)), V((cx + w * .27, y0 - .03, zt))
    c0, c1, d0, d1 = V((cx - w / 2, y0, zb + .05)), V((cx + w / 2, y0, zb + .05)), V((cx - w * .27, y0, zt)), V((cx + w * .27, y0, zt))
    t = (1.05, .98, .92)
    m.cara([a0, a1, b1, b0], [uvr("ladrillo", u, v) for u, v in ((.10, .52), (.10 + w, .52), (.10 + w * .77, .05), (.10 + w * .23, .05))], (0, -1, .4), t)
    m.cara([c0, a0, b0, d0], [uvr("ladrillo", u, v) for u, v in ((.70, .52), (.70 + e, .52), (.70 + e, .05), (.86, .05))], (-1, 0, .4), t)
    m.cara([a1, c1, d1, b1], [uvr("ladrillo", u, v) for u, v in ((1.2, .52), (1.2 + e, .52), (1.24, .05), (1.2, .05))], (1, 0, .4), t)
    m.cara([a0, a1, c1, c0], [uvr("hueco", .1, .05)] * 4, (0, 0, -1))
    return m.M @ V((cx, y0 - f / 2 - .01, PISO + .285))


@en_el_taller
def fuelle(m):
    """El fuelle de cuero al lado de la fragua, sobre su caballete, con el pico hacia las brasas."""
    c, L, w = V((.84, -.33, .30)), .32, .10
    pts = [(.0, .30), (.18, .75), (.45, 1.0), (.75, .92), (1.0, .55)]
    contorno = [(L * (.0 + a), w * b) for a, b in pts] + [(L * a, -w * b) for a, b in reversed(pts)]
    d, e = V((-.22, .975, 0)).normalized(), V((.975, .22, 0)).normalized()
    p = lambda q, z: c + d * (L * .5 - q[0]) + e * q[1] + ARRIBA * (z - .02 + (.05 * q[0] / L if z > .06 else 0))
    for z in (.0, .125):
        for sg in (1, -1):
            m.cara([p(q, z + .010 * sg) for q in contorno], [uvr("tabla", .3 + q[0], .10 + q[1] * .8) for q in contorno], ARRIBA * sg, por(VIEJA, 1.5))
        k = len(contorno)
        for i in range(k):
            a, b = contorno[i], contorno[(i + 1) % k]
            m.cara([p(a, z - .010), p(b, z - .010), p(b, z + .010), p(a, z + .010)], [uvr("tabla", .3, .1), uvr("tabla", .35, .1), uvr("tabla", .35, .11), uvr("tabla", .3, .11)], (p(a, 0) + p(b, 0)) / 2 - c, VIEJA)
    pliegues = 2 if malla.BAJO else 4
    for j in range(pliegues):
        za, zb = .010 + .105 * j / pliegues, .010 + .105 * (j + 1) / pliegues
        for i in range(len(contorno)):
            a, b = contorno[i], contorno[(i + 1) % len(contorno)]
            s = lambda q, r: (q[0], q[1] * r)
            for z0_, z1_, r0, r1, t in ((za, (za + zb) / 2, .86, .98, .9), ((za + zb) / 2, zb, .98, .86, 1.15)):
                m.cara([p(s(a, r0), z0_), p(s(b, r0), z0_), p(s(b, r1), z1_), p(s(a, r1), z1_)], [uvr("lona", .1, .1), uvr("lona", .2, .1), uvr("lona", .2, .12), uvr("lona", .1, .12)], (p(a, 0) + p(b, 0)) / 2 - c, (.34 * t, .20 * t, .12 * t))
    m.tubo(c + d * (L * .5) + ARRIBA * .03, c + d * (L * .5 + .13) + ARRIBA * .03, .020, .010, 6, reg="hierro", tono=.9)
    for a in (-.10, .05):
        for s in (-1, 1):
            O.poste(m, c + d * a + e * (s * .085) - ARRIBA * (c.z - PISO), c + d * a + e * (s * .065) - ARRIBA * .03, .014, .8, n=5, segs=1)
        m.viga(c + d * a - e * .09 - ARRIBA * .045, c + d * a + e * .09 - ARRIBA * .045, .026, .026, tono=.75)


@en_el_taller
def pluma(m):
    """La viga negra que baja de la torre al patio, con sus flejes; de un aparejo cuelga el crisol."""
    a, b = V((.72, -.215, PISO + .060)), V((.295, TV0 - .055, 1.70))
    m.bloque((.725, -.215, PISO + .035), (.15, .11, .075), "roca", .014, .3, jit=.008, tono=por(PIEDRA, 1.2), sin=("z-",))
    m.bloque((.295, TV0 - .040, 1.615), (.13, .12, .085), "sillar", .012, tono=PIEDRA_TORRE, sin=("y+",))
    m.viga(a, b, .066, .078, tono=(.34, .31, .30), segs=3, combado=.010, bisel=.2)
    e = (b - a).normalized()
    lado = e.cross(ARRIBA).normalized()
    arr = lado.cross(e)
    for t in (.10, .42, .74):
        c = a.lerp(b, t)
        q = [c + lado * (x * .035) + arr * (y * .041) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]
        zuncho(m, q, [(p - c).normalized() for p in q], e, .040, .008, tono=1.3)
    g = a.lerp(b, .60)
    m.tubo(g - ARRIBA * .035, g - ARRIBA * .075, .010, n=5, reg="hierro", tono=1.1)
    m.torno(g + lado * -.014 - ARRIBA * .100, [(.006, 0), (.034, .002), (.030, .014), (.034, .026), (.006, .028)], 9, "viga", .9, giro=Matrix((ARRIBA, lado.cross(ARRIBA) * -1, lado)).transposed())
    fin = V((g.x, g.y, .74))
    for s in (-1, 1):
        m.tubo(g + arr * 0 + V((s * .026, 0, -.10)), fin + V((s * .010, 0, 0)), .006, n=4, reg="cuerda", tono=1.1, caps=(False, False))
    m.torno(fin - ARRIBA * .20, [(.030, 0), (.062, .020), (.074, .075), (.070, .135), (.080, .150), (.066, .150), (.058, .110), (.001, .105)], 12, "hierro", .85)
    for s in (-1, 1):
        m.tubo(fin - ARRIBA * .055 + V((s * .072, 0, 0)), fin + ARRIBA * .005, .006, n=4, reg="hierro", tono=1.1, caps=(False, False))


@en_el_taller
def moldes(m):
    """Los moldes de arena esperando el metal, y las barras que ya se enfriaron."""
    for x, y, g in ((.47, -.06, .2), (.56, -.60, -.1)):
        ob.cajon(m, (x, y, PISO), .15, .065, g, abierto=True)
    for i, (x, y, z) in enumerate(((-.72, -.62, 0), (-.72, -.56, 0), (-.72, -.50, 0), (-.72, -.59, 1), (-.72, -.53, 1))):
        m.viga((x - .09, y, PISO + .022 + .040 * z), (x + .09, y + m.r.uniform(-.01, .01), PISO + .022 + .040 * z), .045, .036, reg="acero", tono=.9, bisel=.25)


# ---------- la rueda dentada ----------
class Rueda(Malla):
    """Lo que gira se arma ya puesto de frente, girado con el edificio, para que la oclusión salga bien. Al exportar vuelve derecho y el giro va en
    el nodo: Godot da vueltas alrededor del Z de cada nodo, y si el nodo no estuviera girado la rueda cabecearía."""

    def objeto(s, nombre, material="normando", padre=None):
        R = Matrix.Rotation(math.radians(-GIRO), 3, 'Z')
        P, N = s.P, s.N
        s.P, s.N = [R @ p for p in P], [R @ n for n in N]
        o = super().objeto(nombre, material, padre)
        s.P, s.N = P, N
        o.rotation_euler = (0, 0, math.radians(GIRO))
        return o


GAJOS, DIENTES = 8, 2                        # las placas de hierro forjado que hacen la rueda, y los dientes de cada una
ACERO, FILO = (.98, .93, .87), (1.62, 1.55, 1.46)      # el cuerpo del diente y su punta, lustrada de tanto girar. Tibios: si no, el acero refleja el cielo y es azul
FORJADO, LUSTRE, HERRUMBRE = (1.64, 1.66, 1.68), (.68, .68, .67), (1.25, .80, .52)      # la placa por adentro, la llanta gastada y lo oxidado


def oxidada(p, limpio, sucio=HERRUMBRE):
    """La herrumbre va en manchones grandes, que siguen de una placa a la otra: por placa, la rueda parecía un arco de piedras."""
    k = suave(.16, .50, ruido((p.x, p.z, 3), 2.7, 8) + .45 * ruido((p.x, p.z, 5), 7.0, 9)) * .8
    return tuple(a * (1 + (b - 1) * k) for a, b in zip(limpio, sucio))


@pieza
def camon(g, a, paso):
    """Un gajo de la rueda: la placa oscura, a tope con la que sigue, la brida remachada que las une y sus dientes, finos e inclinados como los de la
    sierra de la lámina. Lo único claro es la punta de los dientes."""
    r0, r1, e = .350, .515, .046
    p = lambda an, r, y: V((math.cos(an) * r, y, math.sin(an) * r))
    q_ = lambda b: (math.cos(b), 0, math.sin(b))
    k = 2 if malla.BAJO else 4
    a0, a1 = a - paso / 2 + .001, a + paso / 2 - .001
    u0, v0, t = g.r.uniform(.01, .03), g.r.uniform(.25, .29), g.r.uniform(.96, 1.04)
    for i in range(k):
        b0, b1 = a0 + (a1 - a0) * i / k, a0 + (a1 - a0) * (i + 1) / k
        u = lambda b: u0 + (b - a0) * .16
        for y, s in ((-e, -1), (e, 1)):
            rm = r0 + (r1 - r0) * .52               # adentro, hierro oscuro; la llanta, de acero gastado, clara en el filo
            for ra, rb, reg, tono in ((r0, r1, "hierro", FORJADO),) if s > 0 else ((r0, rm, "hierro", FORJADO), (rm, r1, "acero", LUSTRE)):
                q = [p(b0, ra, y), p(b1, ra, y), p(b1, rb, y), p(b0, rb, y)]
                va, vb = (.085, .028) if reg == "acero" else (v0 + .17, v0 + .06)
                w = (lambda b: .30 + (b - a0) * .42) if reg == "acero" else u
                g.cara(q, [uvr(reg, w(b0), va), uvr(reg, w(b1), va), uvr(reg, w(b1), vb), uvr(reg, w(b0), vb)], (0, s, 0), [por(oxidada(z, tono), t) for z in q])
        for r, s in ((r1, 1), (r0, -1)):
            m_ = V((math.cos((b0 + b1) / 2), 0, math.sin((b0 + b1) / 2))) * s
            g.cara([p(b0, r, -e), p(b1, r, -e), p(b1, r, e), p(b0, r, e)], [uvr("hierro", .02, .28), uvr("hierro", .02, .38), uvr("hierro", .12, .38), uvr("hierro", .12, .28)], m_, por(FORJADO, 1.15 if s > 0 else .8))
    # los dientes: anchos en la raíz, gastados en la punta y volcados para donde gira
    w0, w1, r2 = .052, .026, R_RUEDA
    for d in range(DIENTES):
        b = a - paso / 2 + paso * (d + .5) / DIENTES
        f, l = V(q_(b)), V((-math.sin(b), 0, math.cos(b)))
        q = lambda x, r, y: f * r + l * (x + .020 * (r > r1)) + V((0, y, 0))
        y, v = e - .004, g.r.uniform(.42, .72)
        punta = por(FILO, g.r.uniform(.92, 1.08))
        for s in (-1, 1):
            z = [q(-w0, r1 - .02, s * y), q(w0, r1 - .02, s * y), q(w1, r2, s * y * .8), q(-w1, r2, s * y * .8)]
            g.cara(z, [uvr("acero", v, .080), uvr("acero", v + .10, .080), uvr("acero", v + .08, .012), uvr("acero", v + .02, .012)], (0, s, 0), [oxidada(z[0], ACERO), oxidada(z[1], ACERO), punta, punta])
            z = [q(s * w0, r1 - .02, -y), q(s * w0, r1 - .02, y), q(s * w1, r2, y * .8), q(s * w1, r2, -y * .8)]
            g.cara(z, [uvr("acero", v, .16), uvr("acero", v + .08, .16), uvr("acero", v + .08, .10), uvr("acero", v, .10)], l * s, [por(ACERO, .8)] * 2 + [por(punta, .8)] * 2)
        g.cara([q(-w1, r2, -y * .8), q(w1, r2, -y * .8), q(w1, r2, y * .8), q(-w1, r2, y * .8)], [uvr("acero", v, .020), uvr("acero", v + .05, .020), uvr("acero", v + .05, .001), uvr("acero", v, .001)], f, punta)
    # la brida, encima de la junta con el gajo que sigue
    f, l = V(q_(a1)), V((-math.sin(a1), 0, math.cos(a1)))
    ra, rb = r0 + .035, r1 - .035
    z = [f * ra - l * .050, f * ra + l * .050, f * rb + l * .050, f * rb - l * .050]
    y = V((0, -e - .010, 0))
    g.cara([w + y for w in z], [uvr("hierro", *w) for w in ((.02, .40), (.10, .40), (.10, .48), (.02, .48))], (0, -1, 0), por(FORJADO, .72))
    if not malla.BAJO:
        for i in range(4):
            w, x = z[i], z[(i + 1) % 4]
            g.cara([w + y, x + y, x + V((0, -e, 0)), w + V((0, -e, 0))], [uvr("hierro", .02, .30), uvr("hierro", .10, .30), uvr("hierro", .10, .31), uvr("hierro", .02, .31)], (w + x) / 2 - f * (ra + rb) / 2, por(FORJADO, .95))
        for x in (-.030, .030):                      # cuatro remaches
            for r in (ra + .020, rb - .020):
                g.torno(f * r + l * x + y, [(.012, -.002), (.009, .006), (.0005, .009)], 6, "hierro", (2.6, 2.4, 2.2), giro=Matrix((l, f, V((0, -1, 0)))).transposed())


def rueda():
    """La rueda dentada con su eje y, delante, la muela de afilar: todo lo que da vueltas junto."""
    g = Rueda(1215)
    g.M = Matrix.Rotation(math.radians(GIRO), 4, 'Z')
    paso = 2 * math.pi / GAJOS
    for i in range(GAJOS):
        camon(g, paso * i, paso)
    frente = Matrix.Rotation(math.pi / 2, 3, 'X')
    for i in range(3):                      # tres vigas cruzadas: seis rayos
        a = math.pi * i / 3 + .26
        d = V((math.cos(a), 0, math.sin(a)))
        for s in (-1, 1):
            g.viga(d * s * .075, d * s * .362, .062, .062, arriba=(0, 1, 0), tono=(.80, .66, .54), caps=False, bisel=.15)
            g.viga(d * s * .305, d * s * .355, .072, .072, arriba=(0, 1, 0), reg="hierro", tono=1.2, caps=False, bisel=0)
    g.torno((0, .070, 0), [(.03, 0), (.105, 0), (.112, .02), (.112, .12), (.105, .14), (.03, .14)], 12, "viga", (.85, .70, .58), giro=frente)
    for y in (.052, -.030):
        g.torno((0, y, 0), [(.112, 0), (.119, .003), (.119, .019), (.112, .022)], 12, "hierro", 1.3, giro=frente)
    # el eje, de roble, hasta adentro de la torre; y la muela
    g.tubo((0, -.370, 0), (0, .47, 0), .046, .046, 8, tono=(.85, .72, .60), caps=(True, False))
    g.torno((0, -.352, 0), [(.047, 0), (.052, .004), (.052, .016), (.001, .030)], 8, "acero", 1.5, giro=frente)
    # 18 siempre: de lejos torno() ya los deja en 10. Con 9 quedaban cinco, y la muela parecía una casita
    g.torno((0, -.150, 0), [(.046, 0), (.176, .0), (.186, .010), (.186, .078), (.176, .088), (.046, .088)], 18, "revoque", (.92, .84, .74), giro=frente)
    g.hornear(32, suelo=False, suciedad=0)
    return g


# ---------- el horno ----------
@en_el_taller
def horno(m):
    """Bóveda de ladrillo acostada contra el muro, sobre un basamento de piedra y apretada con flejes; la boca, ahumada, mira al sur. Devuelve dónde
    arde."""
    cx, y0, zc, R, L = *HORNO, R_HORNO, L_HORNO
    y1, x0, pared = y0 + L, cx - R, U0 - .035
    a0 = math.acos((pared - cx) / R)                       # hasta acá llega contra el muro
    n = 5 if malla.BAJO else 10
    an = [a0 + (math.pi - a0) * i / n for i in range(n + 1)]
    p = lambda a, y, r=R: V((cx + math.cos(a) * r, y, zc + math.sin(a) * r))
    # el basamento
    B = [-.02, .13, zc]
    mamposteria(m, (x0, y0, 0), (1, 0, 0), pared - x0, B, por(PIEDRA, 1.02), huecos=[(R - .11, .10, .22, .40)], ancho=(.13, .22), prof=.028, puntas=(.02, 0), fondo=.14, corte=lambda x: zc)
    mamposteria(m, (x0, y1, 0), (0, -1, 0), L, B, por(PIEDRA, 1.02), ancho=(.13, .24), prof=.028)
    m.muro((pared, y1, 0), (-1, 0, 0), pared - x0, zc, "mampo", tono=PIEDRA)
    # la bóveda: el hollín de la franja cae en la corona
    k = 1 if malla.BAJO else 3
    corona = max(range(n + 1), key=lambda i: math.sin(an[i]))
    for i0, i1 in ((0, corona), (corona, n)):
        def f(i, j):
            a, y = an[i0 + i], y0 + L * j / k
            r = R + .008 * ruido((a * 2, y * 5, 0), 1.0, 3)
            return p(a, y, r), uvr("ladrillo", (.15 if i0 else 1.05) + L * j / k, .03 + min(.50, abs(a - an[corona]) * R)), (1.18, 1.06, .98)
        m.grilla(f, i1 - i0, k, hacia=lambda q: V((q[0] - cx, 0, q[2] - zc)))
    # el frente y el fondo
    rb = .115
    for y, s in ((y0, -1), (y1, 1)):
        for a, b in zip(an, an[1:]):
            r0 = rb if s < 0 else .0
            q = [p(a, y, R), p(b, y, R), p(b, y, r0), p(a, y, r0)]
            uv = [uvr("ladrillo", 1.0 + e.x - cx + .3 * s, .50 - (e.z - zc)) for e in q]
            m.cara(q[:3] if r0 == 0 else q, uv[:3] if r0 == 0 else uv, (0, s, 0), (1.05, .96, .90))
        if s < 0:                                  # lo que falta a la derecha, entre el arco y el muro
            m.cara([p(0, y, rb), V((pared, y, zc)), p(a0, y, R), p(a0, y, rb)], [uvr("ladrillo", 1.3 + e, .54 - z) for e, z in ((rb, 0), (pared - cx, 0), (R * math.cos(a0), R * math.sin(a0)), (rb * math.cos(a0), rb * math.sin(a0)))], (0, s, 0), (1.05, .96, .90))
    m.cara([V((cx + x * (rb + .02), y0 + .10, z)) for x, z in ((-1, .06), (1, .06), (1, zc + rb + .02), (-1, zc + rb + .02))], [uvr("hueco", .1, .05)] * 4, (0, -1, 0))
    k, desde = 7, len(m.P)
    for i in range(k):                              # la boca
        a, g = math.pi * (i + .5) / k, .058
        d = V((1, 0, 0))
        Q = Matrix((d * math.sin(a) + ARRIBA * math.cos(a), V((0, 1, 0)), ARRIBA * math.sin(a) - d * math.cos(a))).transposed().to_4x4()
        r = rb + g / 2
        m.bloque(V((cx - math.cos(a) * r, y0 - .012, zc + math.sin(a) * r)), (math.pi * r / k * .96, .070, g * m.r.uniform(.94, 1.12)), "roca", .008, base=Q, tono=por(CORNISA, m.r.uniform(.62, .82)), jit=.004, sin=("y+",))
    tizne(m, desde, (cx, y0 - .03, zc + rb), .20, .85)
    # los flejes
    for y in (y0 + .045, y0 + L * .37, y0 + L * .66, y1 - .040):
        b = an if n < 6 else an
        zuncho(m, [p(a, y, R + .006) for a in b] + [V((x0 - .032, y, zc - .05))], [V((math.cos(a), 0, math.sin(a))) for a in b] + [V((-1, 0, 0))], (0, 1, 0), .042, .014, tono=1.15)
    m.mancha((cx, y0 - .02, zc + rb + .10), "hollin", .20, 0, 1.0)
    m.mancha((cx, y0 + .15, zc + R), "hollin", .24, 0, .8)
    return m.M @ V((cx, y0 + .035, .13))


# ---------- el frente ----------
@en_el_taller
def alero(m, x):
    """Losas claras sobre dos columnas gordas de tambores; contra el muro, en ménsulas."""
    z, y0, y1, w = .385, V0 - .285, V0 - .020, .49
    for s in (-1, 1):
        c, zz = V((x + s * .165, y0 + .065, 0)), -.02
        for i in range(4):
            h, r = (z - .050 + .02) / 4, .055 - .0015 * i
            m.torno(c + ARRIBA * zz, [(r * .93, 0), (r * 1.03, .012), (r, h * .5), (r * 1.03, h - .012), (r * .93, h)], 12, "sillar", por((.82, .78, .74), m.r.uniform(.88, 1.1)), fase=m.r.uniform(0, 1))
            zz += h
        m.bloque((x + s * .165, V0 - .062, z - .085), (.075, .140, .070), "roca", .010, jit=.004, tono=por(CORNISA, .72), sin=("y+",))
    for y in (y0 + .065, V0 - .110):
        m.viga((x - .23, y, z - .026), (x + .23, y, z - .026), .055, .048, tono=.7)
    medio = y0 + (y1 - y0) * .56
    for ya, yb, k in ((y0, medio, 3), (medio, y1, 2)):        # la fila de adelante monta apenas sobre la viga del medio
        anchos = [m.r.uniform(.8, 1.25) for _ in range(k)]
        a = x - w / 2
        for q in anchos:
            l = w * q / sum(anchos)
            sale = m.r.uniform(.0, .025) if k == 3 else 0
            m.bloque((a + l / 2, (ya + yb - sale) / 2, z + .032), (l - .006, yb - ya + sale - .006, .064), "roca", .016, m.r.uniform(-.02, .02), (-.04 + m.r.uniform(-.02, .02), m.r.uniform(-.025, .025)), por(ALERO, m.r.uniform(.88, 1.06)), jit=.009)
            a += l


@en_el_taller
def mastiles(m):
    """Los dos palos pintados del dibujo, con su punta de hierro."""
    for x, y, a, b in ((U0 + GR + .045, V1 - .16, 1.05, 2.15), (TU1 + .235, V1 - .07, 1.50, 2.72)):
        m.tubo((x, y, a), (x + .010, y, b), .024, .017, 7, tono=.95, segs=2, combado=.006, x=1.0)
        m.torno((x + .010, y, b - .006), [(.017, 0), (.026, .012), (.020, .030), (.001, .075)], 7, "hierro", 1.4)


@en_el_taller
def carbon(m):
    """El carbón delante de la chimenea del este, volcado de un carro: un montón de pedazos sin borde parejo, con los que rodaron alrededor, y su pala."""
    c, r, h, sem = V((.79, -1.33, 0)), .185, .15, 6
    borde = lambda a: 1 + .34 * ruido((math.cos(a), math.sin(a), 1), 1.5, sem) + .16 * ruido((math.cos(a), math.sin(a), 2), 3.5, sem)
    alto = lambda q: h * max(0, 1 - min(1, q) ** 1.5)
    lugar = lambda a, q: c + V((math.cos(a) * r * borde(a) * q * 1.10, math.sin(a) * r * borde(a) * q * .86, 0))
    k = 8 if malla.BAJO else 14

    def f(i, j):                                    # lo menudo, abajo: se ve poco, por entre los pedazos
        a, q = 2 * math.pi * (i % k) / k, 1 - .93 * j / 3
        return lugar(a, q * .82) + ARRIBA * (alto(q) - .012), uvr("roca", 1 + math.cos(a) * q * .15, .3 + math.sin(a) * q * .15), (.085, .080, .082)
    m.grilla(f, k, 3, hacia=lambda p: V((p[0] - c.x, p[1] - c.y, .12)))
    n = 46
    for i in range(n):                              # en espiral: tapan todo, y los de más afuera quedan sueltos
        a, q = i * 2.39996 + m.r.uniform(-.25, .25), math.sqrt((i + .5) / n) * 1.18
        g, tono = m.r.uniform(.026, .046) * (1.0 if q < .95 else .62), m.r.uniform(.10, .22)
        if malla.BAJO and (i % 5 > 2 or q > 1.08):
            continue
        m.roca(lugar(a, q) + ARRIBA * (alto(q) + (.006 if q < .95 else g * .3)), g * (1.35 if malla.BAJO else 1), .8, tono)
    m.viga(c + V((.03, .02, h - .05)), c + V((-.17, -.03, .35)), .014, .014, tono=1.4, bisel=.2)


@en_el_taller
def yunque(m):
    """Yunque, martillo y el tonel de templar, donde da la luz."""
    c = V((-.10, -1.33, 0))
    m.tubo(c, c + ARRIBA * .15, .068, .060, 10, tono=1.0)
    m.torno(c + ARRIBA * .035, [(.069, 0), (.073, .004), (.073, .018), (.069, .022)], 10, "hierro", 1.1)
    z = c + ARRIBA * .15
    m.bloque(z + ARRIBA * .022, (.085, .060, .044), "hierro", .010, .3, tono=1.0, sin=("z-",))
    m.bloque(z + ARRIBA * .066, (.155, .062, .046), "acero", .008, .3, tono=1.0)
    d = V((math.cos(.3), math.sin(.3), 0))
    m.torno(z + d * .076 + ARRIBA * .068, [(.026, 0), (.020, .030), (.0005, .085)], 7, "acero", 1.0, giro=d.to_track_quat('Z', 'Y').to_matrix())
    m.viga(z + V((-.02, -.03, .097)), z + V((.10, -.07, .100)), .013, .013, tono=1.4)
    m.bloque(z + V((-.028, -.026, .103)), (.030, .058, .030), "hierro", .005, -.3, tono=1.3)


@en_el_taller
def toneles(m):
    """El agua de templar y dos barriles más, junto a la chimenea del oeste."""
    ob.barril(m, (.225, -1.245, 0), .072, .165)
    m.cara([V((.225 + .056 * math.cos(6.283 * i / 8), -1.245 + .056 * math.sin(6.283 * i / 8), .160)) for i in range(8)], [uvr("hueco", .1, .05)] * 8, ARRIBA, (1.4, 2.0, 2.4))
    ob.barril(m, (-.62, -1.25, 0), .062, .145)
    ob.barril(m, (-.47, -1.30, 0), .058, .13, acostado=.5)


@en_el_taller
def lingotes(m):
    """Lo que ya está listo: barras de hierro y de cobre cruzadas sobre dos tirantes."""
    x, y = .455, -1.365
    for s in (-1, 1):
        m.viga((x + s * .07, y - .10, .014), (x + s * .07, y + .10, .014), .030, .028, tono=.8)
    for capa in range(3):
        for i in range(4 - capa):
            e, z = (i - (3 - capa) / 2) * .046, .028 + .020 + .038 * capa
            m.viga((x - .115 + m.r.uniform(-.012, .012), y + e, z), (x + .115 + m.r.uniform(-.012, .012), y + e + m.r.uniform(-.004, .004), z), .042, .036, reg="acero", tono=por(((1.05, .98, .90), (1.35, .72, .42))[(i + capa) % 3 == 0], m.r.uniform(.85, 1.1)), bisel=.25)


@en_el_taller
def loza(m):
    """Vasijas recién sacadas del horno, enfriándose al lado de la boca, y las de ayer, en fila sobre el muro."""
    for x, y, z, q in ((-1.170, -.095, 0, 1.0), (-1.160, -.205, 0, .70), (.40, V0 + .07, MURO_Z + .066, .74), (.50, V0 + .08, MURO_Z + .066, .86), (.605, V0 + .07, MURO_Z + .066, .68)):
        r, t = .058 * q, m.r.uniform(1.0, 1.25)
        m.torno((x, y, z), [(r * .55, 0), (r * .95, r * .7), (r, r * 1.3), (r * .72, r * 2.0), (r * .42, r * 2.3), (r * .56, r * 2.6), (r * .40, r * 2.55)], 11, "sillar", (1.05 * t, .60 * t, .40 * t))


@en_el_taller
def umbral(m):
    """Tablas sobre el barro, donde pasan todos."""
    for x, y, l, g in ((-.04, -1.045, .36, .04), (-.07, -1.135, .32, -.05), (-.03, -1.225, .30, .07)):
        d = V((math.cos(g), math.sin(g), 0))
        m.tabla(V((x, y, .008)) - d * l / 2, V((x, y, .010)) + d * l / 2, .080, .022, ARRIBA, (.95, .84, .72), rota=.03)


@en_el_taller
def lenera(m):
    """Leña para el horno, contra el costado."""
    ob.lena(m, (U0 - .20, .72, 0), math.pi / 2, .27, 5, .032)


@en_el_taller
def al_pie(m):
    """Piedras caídas y yuyos a manchones: que el muro no termine en una raya."""
    for x, y, r in ((-.68, -1.02, .035), (.72, -1.05, .045), (1.24, -.45, .045), (1.26, -.36, .03), (-1.21, .545, .04), (.30, .97, .05), (-.60, .96, .04), (1.20, .60, .045), (.62, -1.13, .028)):
        m.roca((x, y, r * .1), r, .7, m.r.uniform(.5, .8))
    for x, y in ((.80, -1.04), (1.22, -.50), (1.24, .10), (-1.22, .93), (-.66, -1.05), (.10, .96), (-.80, .95), (.36, -.95), (-1.66, .10), (-.30, -.94)):
        for _ in range(m.r.choice((2, 3, 4))):
            ob.yuyo(m, (x + m.r.uniform(-.06, .06), y + m.r.uniform(-.04, .04), 0), m.r.uniform(.05, .12), 5)


# Para la obra y el derrumbe (JUNTAS, en docs/obra-y-derrumbe.md): las funciones que arman una sola cosa. La rueda gira y va en otro nodo: rueda entera
ENTERAS = ("barril", "cajon", "yuyo", "camon")
LUGARES = {}        # lo que Godot agrega, para la escena: lo deja armar()


def armar():
    m = Malla(1210)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    muro_frente(m)
    muro_oeste(m)
    muros_de_atras(m); van("muros")
    cornisa(m); van("cornisa")
    ventanas(m)
    puerta(m); van("ventanas y puerta")
    chimenea_oeste(m)
    chimenea_este(m); van("chimeneas")
    torre(m); van("torre")
    armazon_del_techo(m)
    techo_grande(m); van("techo grande")
    ala_oeste(m)
    techo_oeste(m); van("ala oeste")
    ala_este(m)
    techo_este(m); van("ala este")
    piso_del_patio(m)
    apoyos_de_la_rueda(m)
    artesa(m); van("piso, apoyos y artesa")
    brasas = fragua(m)
    fuelle(m)
    pluma(m)
    moldes(m); van("fragua, fuelle, pluma y moldes")
    boca = horno(m); van("horno")
    for x in (-.470, .478):
        alero(m, x)
    van("aleros")
    mastiles(m)
    carbon(m)
    yunque(m)
    toneles(m)
    lingotes(m)
    loza(m)
    umbral(m)
    lenera(m)
    al_pie(m); van("mástiles y lo de afuera")
    g = rueda()
    cuenta.append(f"rueda {g.tris}")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 4, .012)
    bultos.revisar(m)
    LUGARES.update({"Humo1": BASE @ V((*CHO, 2.72)), "Humo2": BASE @ V((*CHE, 2.28)), "Fragua": brasas, "Horno": boca, "FuegoFragua": brasas, "FuegoHorno": boca})
    return {"fabrica": m, "gira_z_rueda": g}


if __name__ == "__main__":
    import fabrica_obra
    taller.sacar("fabrica", armar, (1024, 1024), 4, lugares={"gira_z_rueda": tuple(BASE @ RUEDA)}, salida=taller.COMUNES,
                 obras=taller.con_obra({"fabrica": fabrica_obra}, sys.modules[__name__], O, ob))
    taller.anotar("edificios/edificio2.tscn", LUGARES)
