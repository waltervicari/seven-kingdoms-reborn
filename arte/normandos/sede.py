"""La sede del poder normanda, de 4x4: el castillo donde se entrena y se le reza al Dragón, el dios de los normandos en el juego.

La silueta, los lugares y los colores salen de BASE_N (I_FIRM.RES), y el detalle, de la lámina de la enciclopedia: un cuadrado girado 26 grados, con una
esquina hacia la cámara; cuatro torres redondas y blancas en las esquinas, de tres cuerpos, con el remate más ancho y almenado; la muralla parda con su
cinta del color del reino; adentro, el salón en L con el techo del reino y dos buhardillas, entre dos torrecitas flacas con aguja; y atrás el torreón,
redondo sobre un cuerpo cuadrado: lo más alto. El portón mira al sudoeste, con el puente bajado y sus dos cadenas.
Del Dragón: el de bronce viejo, echado arriba del portón, el fuego que se le prende en lo alto del torreón mientras le rezan, las veletas de las agujas
y el «draco», la manga de tela con cabeza de dragón que en el tapiz de Bayeux lleva un portaestandarte.

Se arma derecho, con el portón al sur, y armar() lo gira. Cada parte es una función de este módulo, con la malla primero: la obra y el derrumbe las
reconocen por el nombre. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import malla  # noqa: E402
import obra as O  # noqa: E402
import objetos as ob  # noqa: E402
import taller  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, ruido, uvr  # noqa: E402
from mathutils import Matrix  # noqa: E402

GIRO = -26
H = 1.30                                    # del centro al medio de cada muralla: ahí van las torres
ESP = .13                                   # la mitad de lo gruesa que es la muralla
MURO = 1.02                                 # hasta el camino de ronda
CINTA = (.725, .845)
CAL = (1.24, 1.22, 1.18)                    # las torres: lo más claro
TOSTADA = (1.20, 1.10, .95)                 # las torrecitas de las agujas
PARDA = (.70, .64, .58)                     # la muralla y el salón
GRIS = (.78, .75, .72)                      # el cuerpo cuadrado del torreón
# (u, v, radio, alto): sur, oeste, este y norte. La del norte, más baja: si no, desde la cámara tapa al torreón
TORRES = [(H, -H, .295, 2.30), (-H, -H, .285, 2.24), (H, H, .285, 2.16), (-H, H, .285, 1.96)]
TORREON, LADO, ZB = (.14, .53), .70, 1.88    # el cuerpo cuadrado: dónde, cuánto mide y hasta dónde llega
ALTO = 3.22                                 # el redondo, sin las almenas
PU, PW, PH = -.20, .42, .68                 # el portón: el medio, la luz y el alto
VS, UE, MEDIA, ALERO = -.38, .80, .28, .07  # el salón: el medio de cada ala, media ala y el vuelo del techo
ZE, PEND = 1.14, 1.42
ZR = ZE + PEND * MEDIA
U0, V1 = -.62, 1.02                         # dónde termina cada ala


def rueda(c, r, n, fase=0.0):
    return [V((c[0] + r * math.cos(fase + 2 * math.pi * i / n), c[1] + r * math.sin(fase + 2 * math.pi * i / n), 0)) for i in range(n + 1)]


def pintadas(sem):
    """Las tablillas del reino: casi todas, salvo algún manchón de tablillas nuevas."""
    return lambda f, x: ruido((x * 3.1, f * .16, sem), 1.0, sem) < .40


def ventana(m, o, d, x, z, w, h):
    """Una ventana de medio punto con su marco de piedras, que sale de la pared: como obra.ventana_arco, con la mitad de triángulos. De lejos, el hueco y el
    alféizar."""
    n = d.cross(ARRIBA)
    r, k = w / 2, 5
    p = lambda a, b, c: o + d * (x + r + a) + ARRIBA * b + n * c
    zc = z + h - r
    arco = lambda e: [(-e, z)] + [(-e * math.cos(math.pi * i / k), zc + e * math.sin(math.pi * i / k)) for i in range(k + 1)] + [(e, z)]
    q = arco(r)
    m.cara([p(a, b, .004) for a, b in q], [uvr("hueco", .1, .05)] * len(q), n, (.8, .8, .8))
    m.bloque(p(0, z - .012, .014), (w + .075, .050, .026), "sillar", .006, math.atan2(d.y, d.x), tono=por(CAL, .84), sin=("y+",))
    m.mancha(p(0, z - .02, .01), "chorro", w * .8, .30, .8)
    if malla.BAJO:
        return
    g, s = .030, .024
    fuera = arco(r + g)
    for i in range(len(q) - 1):
        a, b, c, e = q[i], q[i + 1], fuera[i + 1], fuera[i]
        t = por(CAL, m.r.uniform(.74, 1.0))
        u, l = m.r.uniform(.1, 1.8), max(.03, math.hypot(b[0] - a[0], b[1] - a[1]))
        m.cara([p(*a, s), p(*b, s), p(*c, s), p(*e, s)], [uvr("piedra", u, .02), uvr("piedra", u + l, .02), uvr("piedra", u + l, .02 + g), uvr("piedra", u, .02 + g)], n, t)
        for (v, w_), lado in (((a, b), -1), ((e, c), 1)):
            medio = V((0, 0, 0)) + d * ((v[0] + w_[0]) / 2) + ARRIBA * max(0, (v[1] + w_[1]) / 2 - zc)
            m.cara([p(*v, s), p(*w_, s), p(*w_, 0), p(*v, 0)], [uvr("piedra", u, .1), uvr("piedra", u + l, .1), uvr("piedra", u + l, .1 + s), uvr("piedra", u, .1 + s)], medio * lado, por(t, .8))


# ---------- lo redondo ----------
@pieza
def cuerpo_redondo(m, c, r, tramos, tono, n=16, salientes=3):
    """Una torre de varios cuerpos: cada uno apenas más angosto, con un anillo de sillares que sale entre uno y otro, y piedras que asoman."""
    c = V((*c, 0))
    for k, (z0, z1) in enumerate(zip(tramos, tramos[1:])):
        a, b = r - .010 * k, r - .010 * k - .008
        m.torno(c + ARRIBA * z0, [(a, 0), ((a + b) / 2, (z1 - z0) / 2), (b, z1 - z0)], n, "sillar", por(tono, m.r.uniform(.97, 1.02)), fase=.3 * k)
        if z1 != tramos[-1]:
            anillo(m, c + ARRIBA * z1, a + .004, .030, .040, tono)
        for _ in range(3 if malla.BAJO else salientes):
            g, z = m.r.uniform(0, 2 * math.pi), m.r.uniform(z0 + .05, z1 - .05)
            q = c + V((math.cos(g), math.sin(g), 0)) * (a - .020) + ARRIBA * z
            m.bloque(q, (.046, m.r.uniform(.08, .13), m.r.uniform(.045, .075)), "sillar", .010, g, jit=.004, tono=por(tono, m.r.uniform(.84, 1.06)), sin=("x-",))


def anillo(m, c, r, sale, alto, tono, k=None):
    """Una moldura redonda, de sillares sueltos."""
    k = k or max(8, round(2 * math.pi * r / (.34 if malla.BAJO else .21)))
    for i in range(k):
        g = 2 * math.pi * (i + .5) / k
        d = V((math.cos(g), math.sin(g), 0))
        m.bloque(V(c) + d * (r + sale / 2 - .012), (sale + .024, 2 * math.pi * (r + sale) / k * (1.02 if malla.BAJO else .985), alto * m.r.uniform(.92, 1.08)), "sillar", .008, g, jit=.002, tono=por(tono, m.r.uniform(.90, 1.06)), sin=("x-", "y-", "y+"))


@pieza
def pie_redondo(m, c, r, tono=PARDA):
    """El pie en talud, de bloques más toscos y oscuros."""
    n = 12
    q = rueda(c, r + .012, n)
    m.muro_piedra(q, [(p - V((*c, 0))).normalized() for p in q], .20, 1, (.15, .27), .028, .045, tono, tosca=.8)


@pieza
def remate_redondo(m, c, r, z, k=8, tono=CAL, alto=.17):
    """Lo de arriba de una torre: una corona de canecillos, el antepecho que sale, el piso hundido y las almenas gastadas."""
    c = V((*c, z))
    n = 18
    R = r + .046
    for i in range(0 if malla.BAJO else 13):                      # los canecillos
        g = 2 * math.pi * (i + .5) / 13
        d = V((math.cos(g), math.sin(g), 0))
        m.bloque(c + d * (r + .010) - ARRIBA * .035, (.075, .050, .060), "sillar", .010, g, tono=por(tono, m.r.uniform(.72, .90)), sin=("x-", "z+"))
    m.torno(c, [(r - .02, -.004), (R, -.002)], n, "sillar", por(tono, .55))
    m.torno(c, [(R, -.002), (R + .004, .06), (R, .125)], n, "sillar", tono)
    m.torno(c, [(R, .125), (R - .085, .126)], n, "piedra", por(tono, 1.02))
    m.torno(c, [(R - .083, .126), (R - .083, .0)], n, "sillar", por(tono, .60))
    m.cara([c + V((math.cos(6.2832 * i / 10) * (R - .07), math.sin(6.2832 * i / 10) * (R - .07), .012)) for i in range(10)], [uvr("mampo", 1 + .3 * math.cos(6.2832 * i / 10), .4 + .3 * math.sin(6.2832 * i / 10)) for i in range(10)], ARRIBA, (.50, .47, .44))
    for i in range(k):
        g = 2 * math.pi * (i + .25) / k + m.r.uniform(-.03, .03)
        d = V((math.cos(g), math.sin(g), 0))
        w, a = 2 * math.pi * R / k * .60, alto * (m.r.uniform(.94, 1.05) if i != 3 else .55)
        q = c + d * (R - .040)
        m.bloque(q + ARRIBA * (.123 + a / 2), (.090, w, a), "sillar", .016, g, jit=.009, tono=por(tono, m.r.uniform(.92, 1.05)), sin=("z-",))
        if i % 2:
            m.mancha(c + d * (R + .012), "chorro", .06, .5, .9)


def _plano(c, r, g):
    """El plano que toca una torre en el ángulo g: esquina y dirección, como en obra.lados(), con el cero en el medio."""
    d = V((math.cos(g), math.sin(g), 0))
    return V((*c, 0)) + d * r, ARRIBA.cross(d)


@pieza
def ventanas_redondas(m, c, r, cuales):
    """cuales = [(ángulo, z, ancho, alto)]; con menos de 0,05 de ancho es una aspillera."""
    for g, z, w, h in cuales:
        o, d = _plano(c, r, math.radians(g))
        if w < .05:
            O.aspillera(m, o, d, 0, z, h, w)
        else:
            ventana(m, o, d, -w / 2, z, w, h)


def torre_esquina(m, k):
    u, v, r, alto = TORRES[k]
    c = (u, v)
    pie_redondo(m, c, r)
    cuerpo_redondo(m, c, r, (.10, alto * .40, alto * .72, alto), CAL)
    al = [(-128, -64, 0), (-150, -64, -100), (-64, -20, 0), (-64, -110, -160)][k]
    ventanas_redondas(m, c, r + .004, [(al[0], .34, .10, .30), (al[1], .34, .10, .30), (al[2], alto * .50, .024, .15), (al[1] - 20, alto * .82, .024, .13)])
    remate_redondo(m, c, r - .026, alto, 8)


# ---------- la muralla ----------
def _lados():
    """Sur, este, norte y oeste: la esquina de afuera, para dónde corre y el largo, de torre a torre."""
    a = H + ESP
    L = 2 * H - .36
    return [(V((-L / 2, -a, 0)), V((1, 0, 0)), L), (V((a, -L / 2, 0)), V((0, 1, 0)), L), (V((L / 2, a, 0)), V((-1, 0, 0)), L), (V((-a, L / 2, 0)), V((0, -1, 0)), L)]


def _piedras(m, k, o, d, L, z0, z1, hiladas):
    n = d.cross(ARRIBA)
    m.muro_piedra([o, o + d * L], [n, n], z1, hiladas, (.20, .46), .030, .050 if z0 < 0 else 0, lambda f, z: por(PARDA, 1.10 - .16 * z + .16 * ruido((o.x + d.x * f * 2, z * 2, k), 1, 2)), tosca=.62, dorso=2 * ESP, z0=z0, partir=.10)


@pieza
def lienzo(m, k):
    """Un paño de la muralla: hiladas de piedra parda, con el paño de atrás. El del sur va en tres: a los lados del portón y arriba."""
    o, d, L = _lados()[k]
    if k:
        return _piedras(m, k, o, d, L, -.02, MURO, 5)
    a, b = PU + L / 2 - PW / 2 - .06, PU + L / 2 + PW / 2 + .06
    _piedras(m, k, o, d, a, -.02, MURO, 5)
    _piedras(m, k, o + d * b, d, L - b, -.02, MURO, 5)
    _piedras(m, k, o + d * a, d, b - a, PH + .04, MURO, 2)


@pieza
def camino_de_ronda(m, k):
    """El piso de arriba, de lajas, y las almenas: una hilera pareja de dientes con su aspillera abajo, como los puntos oscuros del dibujo."""
    o, d, L = _lados()[k]
    n = d.cross(ARRIBA)
    g = math.atan2(d.y, d.x)
    q = 3 if malla.BAJO else 7
    for i in range(q):
        m.laja(o + d * (L * (i + .5) / q) - n * ESP + ARRIBA * (MURO - .012), d, -n, ARRIBA, L / q * .99, 2 * ESP + .02, .026, por(PARDA, m.r.uniform(1.0, 1.2)), tosca=.5)
    z = MURO + .008
    q = 3 if malla.BAJO else 5
    for i in range(q + 1):                                              # el antepecho
        m.bloque(o + d * (L * (i + .5) / (q + 1)) + n * -.035 + ARRIBA * (z + .035), (L / (q + 1) * .99, .100, .080), "sillar", .010, g, jit=.004, tono=por(PARDA, m.r.uniform(1.10, 1.32)), sin=("z-", "x-", "x+"))
    k_ = 8
    for i in range(k_):
        x = L * (i + .5) / k_
        a = .150 * m.r.uniform(.92, 1.05)
        if (k, i) in ((1, 5), (3, 2)):
            a = .07
        m.bloque(o + d * x - n * .035 + ARRIBA * (z + .075 + a / 2), (.138, .098, a), "sillar", .014, g + m.r.uniform(-.03, .03), jit=.007, tono=por(PARDA, m.r.uniform(1.18, 1.42)), sin=("z-",))
        if not malla.BAJO and a > .1:
            m.bloque(o + d * x - n * .035 + ARRIBA * (z + .075 + a + .012), (.156, .116, .030), "sillar", 0, g + m.r.uniform(-.03, .03), jit=.004, tono=por(PARDA, m.r.uniform(1.30, 1.55)), sin=("z-",))
        if i < k_ - 1:                                                  # la aspillera, con su dintel
            q, w, zz = o + n * .046 + d * (x + L / k_ / 2), .018, CINTA[1] + .030
            m.cara([q + d * a + ARRIBA * b for a, b in ((-w, zz), (w, zz), (w, zz + .10), (-w, zz + .10))], [uvr("hueco", .1, .05)] * 4, n)
            m.bloque(q + ARRIBA * (zz + .115), (.095, .034, .036), "sillar", .008, g, tono=por(PARDA, m.r.uniform(1.25, 1.5)), sin=("y+", "x-", "x+"))
            m.bloque(q + ARRIBA * (zz - .010), (.075, .030, .022), "sillar", 0, g, tono=por(PARDA, 1.3), sin=("y+", "x-", "x+"))


@pieza
def cinta(m, k):
    """La cinta del reino: dos tablas pintadas sobre una cornisa de piedra, clavadas en los canecillos. En el dibujo corre por toda la muralla."""
    o, d, L = _lados()[k]
    n = d.cross(ARRIBA)
    z0, z1 = CINTA
    q = 2 if malla.BAJO else 4
    for i in range(q):
        a, b = L * i / q + .002, L * (i + 1) / q - .002
        for j in range(2):
            h = (z1 - z0) / 2
            z = z0 + h * (j + .5)
            m.viga(o + d * a + n * (.052 + .012 * j) + ARRIBA * z, o + d * b + n * (.052 + .012 * j) + ARRIBA * (z + m.r.uniform(-.003, .003)), .044, h - .003, reg="tabla", bisel=.14, tono=m.r.uniform(1.0, 1.22), x=1.0, oculta=-n, caps=False)
    r = 5 if malla.BAJO else 8
    for i in range(r):
        m.bloque(o + d * (L * (i + .5) / r) + n * .035 + ARRIBA * (z0 - .025), (.060, .085, .050), "sillar", .010, math.atan2(d.y, d.x), jit=.004, tono=por(PARDA, m.r.uniform(1.15, 1.5)), sin=("y+",))
    for i in range(4):
        m.mancha(o + d * (L * (i + .4) / 4) + n * .03 + ARRIBA * (z0 - .05), "chorro", .06, .42, .8)


@pieza
def pie_del_muro(m):
    """Piedras caídas y yuyos, a manchones."""
    for k in range(4):
        o, d, L = _lados()[k]
        n = d.cross(ARRIBA)
        for _ in range(3):
            x = m.r.uniform(.1, L - .1)
            if k == 0 and abs(x - PU - L / 2) < .40:
                continue
            q = o + d * x + n * m.r.uniform(.10, .19)
            m.roca(q, m.r.uniform(.030, .062), .65, m.r.uniform(.50, .75))
        for _ in range(0 if malla.BAJO else 2):
            x = m.r.uniform(.1, L - .1)
            if k == 0 and abs(x - PU - L / 2) < .45:
                continue
            for _ in range(3):
                q = o + d * (x + m.r.uniform(-.10, .10)) + n * m.r.uniform(.09, .18)
                ob.yuyo(m, (q.x, q.y, 0), m.r.uniform(.06, .12), 5)


# ---------- el portón ----------
def _boca(x, z, c=0.0):
    """x desde el medio del portón, c para afuera desde la cara de la muralla."""
    return V((PU + x, -H - ESP - c, z))


@pieza
def porton(m):
    """El marco de vigas pardas del dibujo, el arco de piedra, el pasadizo oscuro y el rastrillo a medio subir."""
    w = PW / 2
    m.cara([_boca(-w, 0, -.17), _boca(w, 0, -.17), _boca(w, PH, -.17), _boca(-w, PH, -.17)], [uvr("hueco", .1, .05)] * 4, (0, -1, 0), (.8, .8, .8))
    for s in (-1, 1):
        m.cara([_boca(s * w, 0, .02), _boca(s * w, 0, -.17), _boca(s * w, PH, -.17), _boca(s * w, PH, .02)], [uvr("mampo", *q) for q in ((.1, .8), (.3, .8), (.3, .1), (.1, .1))], (-s, 0, 0), por(PARDA, .7))
        for i in range(5):                                                # los sillares de las jambas
            a = .10 if i % 2 else .075
            m.bloque(_boca(s * (w + a / 2 + .030), PH * (i + .5) / 5, .030), (a, .085, PH / 5 * .96), "sillar", .012, jit=.005, tono=por(CAL, m.r.uniform(.66, .84)), sin=("y+",))
        m.viga(_boca(s * (w - .012), 0, .030), _boca(s * (w - .012), PH + .01, .030), .070, .085, arriba=V((1, 0, 0)), tono=(1.10, .74, .56))
    m.cara([_boca(-w, PH, .02), _boca(w, PH, .02), _boca(w, PH, -.17), _boca(-w, PH, -.17)], [uvr("tabla", *q) for q in ((.1, .02), (.5, .02), (.5, .2), (.1, .2))], -ARRIBA, (.4, .36, .33))
    m.viga(_boca(-w - .09, PH + .020, .040), _boca(w + .09, PH + .020, .040), .110, .080, tono=(1.05, .72, .55), segs=2, combado=.004)
    q = 5
    for i in range(q):                                                    # el rastrillo
        x = -w + .055 + (PW - .11) * i / (q - 1)
        m.viga(_boca(x, PH * .52, -.05), _boca(x, PH, -.05), .022, .022, reg="hierro", bisel=0, tono=.95)
        if not malla.BAJO:
            m.torno(_boca(x, PH * .52 - .045, -.05), [(.001, 0), (.014, .045)], 5, "hierro", 1.2)
    for z in (.60, .78, .93):
        m.viga(_boca(-w, PH * z, -.042), _boca(w, PH * z, -.042), .016, .022, reg="hierro", bisel=0, tono=1.0)


LARGO = .60


@pieza
def puente(m):
    """El puente bajado: tablones con dos largueros y chapas en las puntas."""
    z0, z1 = .075, .030
    p = lambda x, t, dz=0.0: _boca(x, z0 + (z1 - z0) * t + dz, .05 + LARGO * t)
    for s in (-1, 1):
        m.viga(p(s * (PW / 2 - .02), -.02, -.030), p(s * (PW / 2 - .02), 1.0, -.030), .050, .055, tono=.75)
    q = 8
    for i in range(q):
        t = (i + .5) / q
        m.viga(p(-PW / 2 - .035 + m.r.uniform(-.012, .012), t), p(PW / 2 + .035 + m.r.uniform(-.012, .012), t), LARGO / q * .95, .028, reg="tablon", bisel=.12, tono=por((1.05, .84, .68), m.r.uniform(.85, 1.15)))
    for s in (-1, 1):
        m.viga(p(s * (PW / 2 - .045), .0, .020), p(s * (PW / 2 - .045), 1.0, .020), .030, .010, reg="hierro", bisel=0, tono=1.0)


@pieza
def cadenas(m):
    """Las dos cadenas: eslabones cruzados de cerca, un hierro de lejos."""
    for s in (-1, 1):
        a, b = _boca(s * (PW / 2 + .015), PH - .02, .085), _boca(s * (PW / 2 + .005), .06, .05 + LARGO * .93)
        k = 1 if malla.BAJO else 15
        cuelga = lambda t: a.lerp(b, t) - ARRIBA * .055 * math.sin(math.pi * t)
        if malla.BAJO:
            for t in (0, .5):
                m.viga(cuelga(t), cuelga(t + .5), .020, .020, reg="hierro", bisel=0, tono=1.2, caps=False)
            continue
        for i in range(k):
            p, q = cuelga(i / k), cuelga((i + 1) / k)
            e = (q - p) * .16
            m.viga(p - e, q + e, *((.030, .009) if i % 2 else (.009, .030)), reg="hierro", bisel=0, tono=m.r.uniform(1.0, 1.4))
        m.torno(_boca(s * (PW / 2 + .015), PH - .045, .070), [(.030, 0), (.036, .025), (.030, .05)], 8, "hierro", 1.1)


# ---------- el Dragón ----------
def _espina(pts, n):
    """Catmull-Rom por puntos (x, y, z, radio)."""
    q = [[2 * a - b for a, b in zip(pts[0], pts[1])]] + [list(p) for p in pts] + [[2 * a - b for a, b in zip(pts[-1], pts[-2])]]
    r = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        for k in range(n):
            t = k / n
            r.append([.5 * (2 * w + (y - x) * t + (2 * x - 5 * w + 4 * y - z) * t * t + (3 * w - x - 3 * y + z) * t ** 3) for x, w, y, z in zip(a, b, c, d)])
    return r + [list(q[-2])]


def lomo(m, pts, reg, tono, caras=10, paso=5, chato=1.0, cresta=0.0):
    """Un cuerpo que se retuerce: un tubo de radio cambiante, con placas en el lomo. Devuelve los puntos por donde pasa."""
    q = _espina(pts, 2 if malla.BAJO else paso)
    caras = 6 if malla.BAJO else caras
    P = [V(p[:3]) for p in q]
    ejes = []
    for i in range(len(P)):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        lat = d.cross(ARRIBA)
        lat = lat.normalized() if lat.length > .15 else V((1, 0, 0))
        ejes.append((d, lat, lat.cross(d).normalized()))
    L = [0.0]
    for a, b in zip(P, P[1:]):
        L.append(L[-1] + (b - a).length)
    u0 = m.r.uniform(.1, .6)

    def f(i, j):
        a = 2 * math.pi * j / caras
        d, lat, up = ejes[i]
        r = max(.001, q[i][3]) * (1 + (0 if malla.BAJO else .07 * math.cos(L[i] * 120)))
        return P[i] + lat * (math.cos(a) * r * chato) + up * (math.sin(a) * r), uvr(reg, u0 + L[i], .02 + .30 * abs(j / caras * 2 - 1) * .5), por(tono, .86 + .20 * math.sin(a))
    ids = [[None] * (caras + 1) for _ in P]
    for i in range(len(P)):
        for j in range(caras + 1):
            p, uv, t = f(i, j)
            ids[i][j] = m.vert(p, (p - P[i]).normalized() if q[i][3] > .002 else ejes[i][0], uv, t)
    for i in range(len(P) - 1):
        for j in range(caras):
            m.tri(ids[i][j], ids[i + 1][j], ids[i + 1][j + 1])
            m.tri(ids[i][j], ids[i + 1][j + 1], ids[i][j + 1])
    if cresta:
        for i in range(1, len(P) - 1, 1 if malla.BAJO else 2):
            d, lat, up = ejes[i]
            r = q[i][3]
            h, b = cresta * (r / max(p[3] for p in pts)) ** .5, max(.010, r * .55)
            o = P[i] + up * r * .85
            pico = o + up * h - d * h * .55
            for s in (1, -1):
                m.cara([o - d * b, o + d * b, pico], [uvr(reg, .1, .1), uvr(reg, .1 + b, .1), uvr(reg, .1, .1 + h)], lat * s, por(tono, 1.12))
    return P, ejes


@pieza
def cabeza_de_dragon(m, p, d, s, reg="piedra", tono=CAL):
    """La cabeza, con las fauces abiertas: hocico, mandíbula, dientes, cuernos para atrás y ojos hundidos. p = la nuca, d = para dónde mira."""
    p, d = V(p), V(d).normalized()
    lat = d.cross(ARRIBA).normalized()
    up = lat.cross(d)
    G = lambda a, b, c: p + d * (a * s) + lat * (b * s) + up * (c * s)
    # el perfil: (a lo largo, medio ancho, abajo, arriba) del cráneo y de la mandíbula
    arriba = [(-.25, .34, -.25, .40), (.25, .46, -.12, .52), (.70, .34, .02, .40), (1.25, .24, .10, .32), (1.55, .20, .08, .30), (1.66, .08, .10, .20)]
    abajo = [(-.10, .30, -.42, -.18), (.35, .30, -.52, -.28), (.95, .20, -.62, -.44), (1.30, .08, -.60, -.50)]
    for perf in (arriba, abajo):
        def f(i, j):
            a, w, z0, z1 = perf[i]
            x, z = [(-1, 0), (-.95, .6), (-.45, 1), (.45, 1), (.95, .6), (1, 0), (-1, 0)][j]
            return G(a, w * x, z0 + (z1 - z0) * z), uvr(reg, .3 + a * s, .03 + .02 * j), por(tono, .80 + .28 * z)
        cen = lambda q: G((q - p).dot(d) / s, 0, sum(perf[len(perf) // 2][2:]) / 2)
        m.grilla(f, len(perf) - 1, 6, hacia=lambda q: V(q) - cen(V(q)))
    m.cara([G(.30, -.26, -.27), G(.30, .26, -.27), G(1.2, .10, -.47), G(1.2, -.10, -.47)], [uvr("hueco", .1, .05)] * 4, up, (.8, .8, .8))
    for sg in (-1, 1):
        a, b, c = G(-.05, sg * .28, .40), G(-.65, sg * .46, .78), G(-1.15, sg * .42, 1.12)       # los cuernos
        m.tubo(a, b, .13 * s, .09 * s, 6, reg=reg, tono=por(tono, 1.08), caps=(False, False))
        m.tubo(b, c, .09 * s, .02 * s, 6, reg=reg, tono=por(tono, 1.12), caps=(False, False))
        m.cara([G(-.15, sg * .33, .0), G(-.10, sg * .33, .34), G(-.75, sg * .72, .30)], [uvr(reg, .1, .1), uvr(reg, .2, .1), uvr(reg, .15, .05)], (lat * sg + d), por(tono, .95))
        m.cara([G(-.15, sg * .33, .0), G(-.10, sg * .33, .34), G(-.75, sg * .72, .30)], [uvr(reg, .1, .1), uvr(reg, .2, .1), uvr(reg, .15, .05)], -(lat * sg + d), por(tono, .7))
        if malla.BAJO:
            continue
        m.torno(G(.42, sg * .40, .28), [(.10 * s, -.02 * s), (.085 * s, .05 * s), (.001, .06 * s)], 6, "hueco", 1.0, giro=(lat * sg + up * .35 + d * .2).to_track_quat('Z', 'Y').to_matrix())
        m.viga(G(.18, sg * .40, .50), G(.72, sg * .37, .36), .07 * s, .09 * s, arriba=up, reg=reg, tono=por(tono, 1.1), bisel=.2)
        for a, x, z in ((.80, .29, .05), (1.02, .25, .08), (1.24, .21, .10), (1.46, .16, .09)):
            q = G(a, sg * x, z)
            m.cara([q - d * .05 * s, q + d * .05 * s, q - up * .20 * s], [uvr(reg, .1, .1)] * 3, lat * sg, por(tono, 1.25))
        for a, x in ((.70, .22), (.95, .18), (1.18, .11)):
            q = G(a, sg * x, -.38 - .12 * (a - .6))
            m.cara([q - d * .045 * s, q + d * .045 * s, q + up * .16 * s], [uvr(reg, .1, .1)] * 3, lat * sg, por(tono, 1.25))


@pieza
def ala(m, p, sg, s, sube, reg="piedra", tono=CAL):
    """Un ala abierta: el brazo gordo, cinco varillas y la membrana festoneada, con sus dos caras. p = el hombro; sg = de qué lado (en x); sube = para dónde
    crece: volcada para atrás, se le ve la cara entera desde la cámara."""
    p, u = V(p), V(sube).normalized()
    fuera = V((sg, 0, 0)).cross(u) * sg                              # para el lado de la cámara
    fuera = fuera if fuera.y < 0 else -fuera
    q = lambda x, z, e=0.0: p + V((sg * x * s, 0, 0)) + u * (z * s) + fuera * (e * s)
    codo, mano = q(.26, .40, .05), q(.40, .84, .03)
    puntas = [q(.92, 1.02), q(1.14, .62), q(1.02, .22), q(.70, -.04), q(.30, -.14)]
    m.tubo(p, codo, .075 * s, .058 * s, 7, reg=reg, tono=por(tono, 1.0), caps=(False, True))
    m.tubo(codo, mano, .058 * s, .044 * s, 7, reg=reg, tono=por(tono, 1.05), caps=(False, True))
    m.tubo(mano, mano + u * .16 * s - V((sg * .05 * s, 0, 0)), .034 * s, .004 * s, 5, reg=reg, tono=por(tono, 1.25), caps=(False, False))      # la uña
    for k, z in enumerate(puntas):
        de = mano if k < 3 else codo
        m.tubo(de, z, .030 * s, .012 * s, 5, reg=reg, tono=por(tono, 1.15), caps=(False, False))
    for k, (a, b) in enumerate(zip(puntas, puntas[1:])):
        de = mano if k < 2 else codo
        borde = a.lerp(b, .5).lerp(de, .22)
        t = [(de, a, borde), (de, borde, b)] + ([(mano, puntas[2], codo)] if k == 2 else [])
        for s_ in (1, -1):
            for w in t:
                m.cara([e - fuera * (.012 * s - .004 * s_) for e in w], [uvr("roca", .2 + (e - p).x * .8, .16 + (e - p).z * .3) for e in w], fuera * s_, [por(tono, .62 if e is not borde else .92) for e in w])
    for s_ in (1, -1):
        m.cara([p, codo, puntas[-1]], [uvr("roca", .2, .05)] * 3, fuera * s_, por(tono, .7))


BRONCE = (.33, .42, .36)                    # bronce viejo, verdoso: se despega de la piedra clara de las almenas


@pieza
def dragon_del_porton(m):
    """El Dragón, de bronce viejo, echado sobre el portón: las garras en el antepecho, las alas abiertas, el cuello en ese y la cabeza que mira al que entra.
    La cola sigue por arriba de las almenas."""
    z = MURO + .08
    y = -H - ESP + .10
    x = PU
    cuerpo = [(x + .66, y + .00, z + .20, .004), (x + .56, y + .06, z + .10, .020), (x + .42, y + .12, z + .05, .036), (x + .26, y + .16, z + .07, .056), (x + .10, y + .12, z + .11, .092), (x - .02, y + .03, z + .17, .108),
              (x - .06, y - .03, z + .29, .078), (x - .03, y + .02, z + .42, .058), (x + .01, y - .06, z + .52, .052), (x + .01, y - .13, z + .52, .050)]
    lomo(m, cuerpo, "piedra", BRONCE, 10, 4, 1.0, .075)
    cabeza_de_dragon(m, V((x + .01, y - .13, z + .515)), (.04, -1, -.42), .150, "piedra", por(BRONCE, 1.06))
    for sg in (-1, 1):
        ala(m, V((x + .01 + sg * .07, y + .09, z + .22)), sg, .50, (0, .52, .85), "piedra", BRONCE)
        a, b, c = V((x - .02 + sg * .09, y + .01, z + .12)), V((x - .02 + sg * .15, y - .06, z + .12)), V((x - .02 + sg * .14, y - .115, z + .02))
        m.tubo(a, b, .050, .036, 7, reg="piedra", tono=BRONCE, caps=(False, True))
        m.tubo(b, c, .034, .024, 6, reg="piedra", tono=BRONCE, caps=(False, True))
        for k in range(0 if malla.BAJO else 3):
            q = c + V(((k - 1) * .020, .0, 0))
            m.tubo(q, q + V(((k - 1) * .012, -.022, -.055)), .012, .002, 4, reg="piedra", tono=por(BRONCE, 1.5), caps=(False, False))
    m.mancha(V((x, -H - ESP - .05, MURO)), "oxido", .22, .20, .6)


@pieza
def veleta(m, p, s=.13):
    """Un dragoncito de chapa sobre una punta de aguja."""
    p = V(p)
    m.tubo(p - ARRIBA * .06, p + ARRIBA * .12, .010, .006, 5, reg="hierro", tono=1.3)
    m.torno(p - ARRIBA * .015, [(.012, 0), (.026, .012), (.012, .026)], 7, "hierro", 1.5)
    perfil = [(-1.0, .55), (-.55, .35), (-.15, .32), (.0, .95), (.35, 1.05), (.22, .55), (.55, .75), (.95, .72), (1.05, .52), (.70, .46), (.45, .20), (.10, .02), (-.5, .12)]
    q = [p + V((x * s, 0, .05 + z * s)) for x, z in perfil]
    for t in ((12, 0, 1), (12, 1, 2, 11), (2, 3, 4, 5), (2, 5, 10, 11), (5, 6, 9, 10), (6, 7, 8, 9)):
        for sg in (1, -1):
            m.cara([q[i] for i in t], [uvr("hierro", .1 + .02 * i, .1) for i in range(len(t))], (0, sg, 0), (1.5, 1.45, 1.35))


# ---------- el salón ----------
def techo_en(x, y):
    """El alto del techo del salón en ese punto: el mayor de las dos alas."""
    a = ZR - PEND * abs(y - VS) if x <= UE + (MEDIA + ALERO) else -9
    b = ZR - PEND * abs(x - UE) if y >= VS - (MEDIA + ALERO) else -9
    return max(a, b)


@pieza
def paredes_salon(m):
    """Muros de piedra parda con las esquinas de sillar y ventanas de arco en lo alto: es lo que asoma por encima de la muralla."""
    a, b = VS - MEDIA, VS + MEDIA
    c, d = UE - MEDIA, UE + MEDIA
    ven = lambda L, k, z=.70, w=.095, h=.27: [(L * (i + .5) / k - w / 2, z, w, h) for i in range(k)]
    paños = [((U0, a), (1, 0), d - U0, 4), ((d, a), (0, 1), V1 - a, 5), ((c, V1), (0, -1), V1 - b, 0), ((c, b), (-1, 0), c - U0, 0)]
    for (x, y), dr, L, k in paños:
        o, dr = V((x, y, 0)), V((*dr, 0))
        m.muro(o, dr, L, ZE + .04, "mampo", paso=.6, tono=por(GRIS, 1.18))
        for x_, z, w, h in ven(L, k) if k else ():
            ventana(m, o, dr, x_, z, w, h)
        if k:
            O.cordon(m, o, dr, L, .62, .030, .034, 3, .95)
    for (x, y), dr in (((d, V1), (-1, 0)), ((U0, b), (0, -1))):              # los dos hastiales
        o, dr = V((x, y, 0)), V((*dr, 0))
        m.muro(o, dr, 2 * MEDIA, ZR - .02, "mampo", paso=.20, tono=por(GRIS, 1.18), corte=lambda q: ZE - .02 + PEND * min(q, 2 * MEDIA - q))
        ventana(m, o, dr, MEDIA - .07, 1.02, .14, .26)
        for q in (0, 2 * MEDIA):
            for i in range(5):
                w = .11 if i % 2 else .075
                m.bloque(o + dr * (q + (w / 2 - .012) * (1 if q == 0 else -1)) + dr.cross(ARRIBA) * .004 + ARRIBA * (.14 + i * .21), (w, .05, .19), "sillar", .010, math.atan2(dr.y, dr.x), jit=.004, tono=por(CAL, m.r.uniform(.70, .90)), sin=("y+",))


@pieza
def techo_salon(m):
    """El techo grande del reino: tablillas pintadas, cuatro faldones que se juntan en una limatesa y una limahoya."""
    e = MEDIA + ALERO
    ze = ZR - PEND * e
    h = lambda p: -.026 * math.sin(math.pi * min(1, max(0, (p[0] - U0) / 1.7))) * math.sin(math.pi * min(1, max(0, (p[1] - VS + .3) / 1.7 + .25))) + .010 * ruido(p, 3.0, 4)
    vuelo = .06
    R = V((UE, VS, ZR))
    a, b, c, d = V((U0 - vuelo, VS - e, ze)), V((UE + e, VS - e, ze)), V((UE + e, V1 + vuelo, ze)), V((UE - e, V1 + vuelo, ze))
    f, g = V((UE - e, VS + e, ze)), V((U0 - vuelo, VS + e, ze))
    ro, rn = V((U0 - vuelo, VS, ZR)), V((UE, V1 + vuelo, ZR))
    for i, (a0, a1, c0, c1) in enumerate(((a, b, ro, R), (b, c, R, rn), (d, f, rn, R), (f, g, R, ro))):
        m.tejado(a0, a1, c0, c1, (1.12, 1.10, 1.08), h, pintadas(3 + i), u=1.7 * i + .4, grueso=.020, faltan=.010, suelto=1.25)
        m.viga(a0 + ARRIBA * (h(a0) - .022), a1 + ARRIBA * (h(a1) - .022), .024, .036, bisel=0, tono=.75)
    for p, q in ((a, ro), (g, ro), (c, rn), (d, rn)):
        m.viga(p + ARRIBA * (h(p) - .010), q + ARRIBA * (h(q) - .006), .026, .060, arriba=ARRIBA, bisel=.2, tono=(1.10, .84, .66))
    for p, q in ((ro, R), (R, rn), (b, R)):
        k = 4
        for i in range(k):
            s, t = p.lerp(q, i / k), p.lerp(q, (i + 1) / k)
            O.cumbrera_tablas(m, s + ARRIBA * (h(s) + .012), t + ARRIBA * (h(t) + .014), .032, tono=1.0, x=1.0)


@pieza
def buhardilla(m, y):
    """Las dos del ala este: un frente de piedra clara con su ventana y un techito del reino."""
    w, hh, x1 = .24, .20, UE + MEDIA - .02
    zb = ZE + .02
    o, dr = V((x1, y - w / 2, zb)), V((0, 1, 0))
    m.muro(o, dr, w, hh + w / 2 * 1.15, "sillar", paso=.2, tono=TOSTADA, corte=lambda q: hh + 1.15 * min(q, w - q))
    ventana(m, V((x1, y - w / 2, 0)), dr, w / 2 - .05, zb + .04, .10, .17)
    for s, dd in ((-1, V((1, 0, 0))), (1, V((-1, 0, 0)))):
        q = V((x1 if s > 0 else x1 - .26, y + s * w / 2, zb))
        m.cara([V((x1, y + s * w / 2, zb)), V((x1, y + s * w / 2, zb + hh)), V((x1 - hh / PEND - .02, y + s * w / 2, zb + hh))], [uvr("mampo", *e) for e in ((.1, .5), (.1, .3), (.3, .3))], (0, s, 0), por(GRIS, 1.1))
    v, al = .045, .05
    zr, ze = zb + hh + w / 2 * 1.15 + .012, zb + hh - al * 1.15 + .012
    fin = lambda z: UE + (ZR - z) / PEND - .03                        # dónde se mete en el techo grande
    for s in (-1, 1):
        a, b = V((x1 + v, y + s * (w / 2 + al), ze)), V((fin(ze), y + s * (w / 2 + al), ze))
        c, d = V((x1 + v, y, zr)), V((fin(zr), y, zr))
        q = (a, b, c, d) if s > 0 else (b, a, d, c)
        m.tejado(*q, (1.15, 1.12, 1.1), None, lambda f, x: True, u=2.0 + y + s, grueso=.016, faltan=0)
        m.viga(a - ARRIBA * .010, c - ARRIBA * .008, .020, .040, bisel=0, tono=(1.15, .90, .72))
    O.cumbrera_tablas(m, V((x1 + v, y, zr + .008)), V((fin(zr), y, zr + .008)), .022, x=1.0)


AGUJAS = [(U0 + .01, VS - MEDIA + .01), (UE + MEDIA - .03, VS - MEDIA + .01)]


@pieza
def aguja(m, k):
    """La torrecita flaca que flanquea el frente del salón: piedra tostada y una aguja facetada del reino, con su veleta."""
    c = AGUJAS[k]
    r, z = .150, 1.86
    cuerpo_redondo(m, c, r, (.0, .92, z), TOSTADA, 14, 3)
    q = V((*c, z))
    ventanas_redondas(m, c, r - .006, [(g, 1.42, .055, .20) for g in (-64, -154, 26)])
    anillo(m, q - ARRIBA * .015, r - .012, .045, .045, TOSTADA)
    for r0, r1, z0, z1 in ((.226, .150, .012, .20), (.166, .088, .185, .47), (.100, .002, .455, .86)):       # tres polleras de tablillas, una arriba de la otra
        m.torno(q, [(r0, z0), ((r0 + r1) / 2 - .006, (z0 + z1) / 2), (r1, z1)], 12, "tejado", (1.12, 1.10, 1.08), x=1.0, fase=.2)
        m.torno(q, [(r0 - .03, z0 - .010), (r0, z0)], 12, "tabla", .5)
    veleta(m, q + ARRIBA * .86, .125 if k == 0 else .115)


# ---------- el torreón ----------
@pieza
def torreon_cuadrado(m):
    """El cuerpo de abajo: cuadrado, de piedra gris, con contrafuertes en las esquinas y sus almenas."""
    cx, cy = TORREON
    for k, (o, d, L) in enumerate(O.lados(LADO, LADO, cx, cy)):
        n = d.cross(ARRIBA)
        g = math.atan2(d.y, d.x)
        O.sillares(m, o, d, L, 0, ZB, k * 1.37 + .3, paso=.6, tono=por(GRIS, 1.0))
        for x in (-.030, L - .110) if k != 1 else (-.030,):
            O.pilastra(m, o, d, x, .140, 0, ZB - .16, .034, k * 1.3 + x)
        O.cordon(m, o, d, L, ZB - .06, .046, .045, 5, .98)
        for x in ((L * .36, L * .64) if k in (0, 3) else (L / 2,)):
            ventana(m, o, d, x - .045, ZB - .40, .09, .22)
        for i in range(4):
            x = L * (i + .5) / 4
            a = .15 if (k, i) != (0, 2) else .07
            m.bloque(o + d * x - n * .035 + ARRIBA * (ZB + a / 2), (.115, .095, a), "sillar", .014, g + m.r.uniform(-.03, .03), jit=.007, tono=por(TOSTADA, m.r.uniform(.78, .98)), sin=("z-",))
        m.bloque(o + d * L / 2 - n * .035 + ARRIBA * (ZB + .012), (L, .095, .065), "sillar", .010, g, tono=por(TOSTADA, .8), sin=("z-",))
        m.mancha(o + d * L * .3 + n * .02 + ARRIBA * (ZB - .10), "chorro", .08, .6, .9)
    a = LADO / 2
    m.cara([V((cx + x * a, cy + y * a, ZB + .015)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("mampo", 1 + .6 * x, .4 + .3 * y) for x, y in ((0, 0), (1, 0), (1, 1), (0, 1))], ARRIBA, por(GRIS, .9))


def torreon_redondo(m):
    c = TORREON
    r = .315
    cuerpo_redondo(m, c, r, (ZB, (ZB + ALTO) / 2 + .02, ALTO), CAL, 18, 5)
    ventanas_redondas(m, c, r - .006, [(g, ALTO - .46, .085, .24) for g in (-90, -40, 20, 90, 180, -140)] + [(g, ZB + .24, .026, .16) for g in (-66, -110, 0)])
    remate_redondo(m, c, r - .018, ALTO, 9, CAL, .19)


@pieza
def fogaril(m):
    """La canasta de hierro donde se prende el fuego del Dragón, en lo alto. Devuelve de dónde sale la llama."""
    c = V((*TORREON, ALTO + .01))
    for i in range(3):
        a = 2 * math.pi * i / 3 + .3
        m.viga(c + V((math.cos(a) * .10, math.sin(a) * .10, 0)), c + V((math.cos(a) * .035, math.sin(a) * .035, .17)), .018, .018, reg="hierro", bisel=0, tono=1.1)
    m.torno(c + ARRIBA * .15, [(.03, 0), (.075, .035), (.105, .10), (.110, .125), (.092, .120), (.060, .055)], 10, "hierro", 1.15)
    for i in range(0 if malla.BAJO else 5):
        a = 2.3 * i
        m.tubo(c + V((math.cos(a) * .07, math.sin(a) * .07, .22)), c + V((-math.cos(a) * .04, -math.sin(a) * .04, .30)), .016, .013, 5, tono=(.42, .34, .30))
    return m.M @ (c + ARRIBA * .30)


@pieza
def asta(m):
    """El asta del draco, en el borde del torreón. Devuelve la punta."""
    a = V((*TORREON, ALTO)) + V((.17, .17, 0))
    O.poste(m, a, a + ARRIBA * 1.02, .017, 1.0, n=6)
    m.torno(a + ARRIBA * 1.01, [(.012, 0), (.026, .02), (.018, .042), (.001, .09)], 7, "hierro", 1.6)
    return m.M @ (a + ARRIBA * .88)


# ---------- lo de adentro y lo de alrededor ----------
@pieza
def patio(m):
    a = H - .02
    for i in range(6):                                                    # tierra barrida, en franjas: la del atlas mide medio casillero de alto
        y0, y1, u = -a + i * a / 3, -a + (i + 1) * a / 3, .02 + .6 * (i % 2)
        for j in range(2):
            x0, k = -a + j * a, m.r.uniform(.92, 1.04)
            m.cara([V((x, y, .025)) for x, y in ((x0, y0), (x0 + a, y0), (x0 + a, y1), (x0, y1))], [uvr("cesped", u + x * a, .02 + y * a / 3) for x, y in ((0, 0), (1, 0), (1, 1), (0, 1))], ARRIBA, (k, k * .97, k))
    ob.barril(m, (-.93, -.52, .025), .058, .135)
    ob.lena(m, (-.72, .98, .025), 0, .22, 4, .028)


@pieza
def antorcha(m, p, n):
    """Soporte de hierro; la llama y la luz las pone Godot. Devuelve la punta."""
    p, n = V(p), V(n).normalized()
    m.viga(p, p + n * .06 + ARRIBA * .01, .014, .014, reg="hierro", bisel=0)
    a = p + n * .06 - ARRIBA * .05
    m.tubo(a, a + ARRIBA * .13 + n * .012, .012, .015, 6, tono=.8)
    m.torno(a + ARRIBA * .115 + n * .012, [(.014, 0), (.028, .02), (.032, .045), (.026, .045), (.012, .02)], 8, "hierro", 1.0)
    m.mancha(a + ARRIBA * .28 - n * .05, "hollin", .13, 0, .8)
    return m.M @ (a + ARRIBA * .165 + n * .012)


@pieza
def afuera(m):
    """Lo de todos los días, al lado del puente: barriles, un cajón, escudos apoyados y las lajas del camino."""
    b = -H - ESP
    ob.barril(m, (PU - .42, b - .16, 0), .062, .145)
    ob.barril(m, (PU - .55, b - .13, 0), .055, .130)
    O.escudo_cometa(m, (PU + .58, b - .105, .20), (0, -1, .22), .38, "cometa", .08)
    O.escudo_cometa(m, (PU - .72, b - .105, .20), (.1, -1, .22), .36, "cometa2", -.10)
    for x, c, w in ((-.10, .72, .17), (.13, .70, .15), (.02, .60, .12)):
        m.laja(V((PU + x, b - c, .006)), V((1, 0, 0)), V((0, 1, 0)), ARRIBA, w, w * .8, .018, (.78, .72, .64), tosca=1.0)


LUGARES = {}        # lo que Godot agrega, para la escena: lo deja armar()


def armar():
    m = Malla(700)
    m.M = Matrix.Rotation(math.radians(GIRO), 4, 'Z')
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    for k in range(4):
        lienzo(m, k)
    van("muralla")
    for k in range(4):
        camino_de_ronda(m, k)
    van("almenas")
    for k in range(4):
        cinta(m, k)
    van("cinta")
    for k in range(4):
        torre_esquina(m, k)
    van("torres")
    porton(m)
    puente(m)
    cadenas(m); van("portón")
    dragon_del_porton(m); van("dragón")
    paredes_salon(m); van("paredes")
    techo_salon(m); van("techo")
    for y in (.02, .56):
        buhardilla(m, y)
    van("buhardillas")
    for k in range(2):
        aguja(m, k)
    van("agujas")
    torreon_cuadrado(m)
    torreon_redondo(m); van("torreón")
    fuego, punta = fogaril(m), asta(m)
    patio(m)
    pie_del_muro(m)
    afuera(m); van("patio y afuera")
    b = -H - ESP
    luz = antorcha(m, (PU + PW / 2 + .13, b - .035, .52), (0, -1, 0))
    print("  " + ", ".join(cuenta), flush=True)
    m.M = Matrix.Identity(4)
    O.cerrar(m, 7, .012, rayos=32)
    LUGARES.update({"Antorcha": luz, "Fuego": fuego, "Humo": fuego + ARRIBA * .12, "bandera": punta})
    return {"sede": m}


def draco(l=1.15, r=.095):
    """La manga del dragón: la boca abierta en el asta, el cuerpo del reino que se afina y ondea, y dos lenguas en la cola. Nace en el origen y va hacia +X."""
    m = Malla(701)
    nu, nv = 14, 7
    lw, lh = malla.ancho_reg("manto"), malla.alto_reg("manto")
    radio = lambda s: r * (1.02 - .80 * s ** 1.25) * (1 + .10 * math.sin(s * 34))

    def f(i, j, k=1.0):
        s, a = i / nu, 2 * math.pi * j / nv
        return V((.13 + l * s, math.cos(a) * radio(s) * .62 * k, math.sin(a) * radio(s) * k)), uvr("manto", .02 + s * min(l, lw - .04), .02 + .24 * j / nv), (1.05 - .14 * (i % 2),) * 3
    m.grilla(f, nu, nv, hacia=lambda p: V((0, p[1], p[2])))
    for i in range(1, nu, 2):                       # la cresta de lienzo claro
        s = i / nu
        o = V((.13 + l * s, 0, radio(s) * .95))
        h = .060 * (1 - .6 * s)
        for sg in (1, -1):
            m.cara([o - V((.030, 0, 0)), o + V((.030, 0, -.004)), o + V((.040, 0, h))], [uvr("lona", .1, .1), uvr("lona", .16, .1), uvr("lona", .13, .16)], (0, sg, 0), (1, .95, .85))
    x = .13 + l - .01
    for z, e in ((.012, .10), (-.012, -.10)):       # la cola, en dos lenguas
        for sg in (1, -1):
            m.cara([V((x, 0, z - .016)), V((x, 0, z + .016)), V((x + .17, 0, z + e))], [uvr("lona", .3, .1), uvr("lona", .3, .13), uvr("lona", .45, .12)], (0, sg, 0), (1, .95, .85))
    q = Malla(702)                                   # la cabeza mira al asta: es por donde entra el viento
    cabeza_de_dragon(q, (0, 0, 0), (-1, 0, .12), .105, "piedra", (1.30, 1.16, .86))
    m.pegar(q, Matrix.Translation((.15, 0, .005)))
    m.A = [1.0] * len(m.P)
    return m


def bandera():
    draco().objeto("bandera", "normando_viento").location = LUGARES["bandera"] + V((.012, 0, 0))


if __name__ == "__main__":
    import sede_obra
    # la bandera cae con su asta; la antorcha se apaga apenas se mueve la suya
    sede_obra.PRENDIDOS = lambda: {"bandera": (LUGARES["bandera"], True), "Antorcha": (LUGARES["Antorcha"], False)}
    taller.sacar("sede", armar, (1024, 1024), 7, extras=bandera, huella=(4, 4), obras=taller.con_obra({"sede": sede_obra}, sys.modules[__name__], O, ob))
    taller.anotar("edificios/edificio1_1.tscn", {k: v for k, v in LUGARES.items() if k != "bandera"})
