"""La sede del poder japonesa, de 4x4: el castillo de cinco techos donde se entrena y se le reza al Dominamentes (Mind Turner, ENCY_GODS; unidad JA_GOD).

Manda su dibujo del mapa (I_FIRM.RES) y, para el detalle, su lámina de la enciclopedia:
  la torre       cinco techos grises, uno sobre otro y cada vez más chicos, con paredes crema y ventanitas de barrotes; arriba, los dos peces de las puntas
  el hastial     el triángulo blanco enorme del frente, sobre el primer techo; a los costados, los chicos y uno de panza (karahafu)
  la base        de piedra calzada en seco que se abre como un abanico, con su borde ancho de tablas, y la escalera y los dos aros del color del reino
  la soga        gruesa y azul, colgada del costado este, con sus tiras quebradas del reino: la que en los santuarios marca dónde hay un dios (shimenawa)
  los depósitos  dos, blancos y bajos, uno a cada lado
Del dios: su cara de bronce con el casco, en lo alto del hastial; la mano que levanta la esfera de luz, como en su lámina, al lado de la escalera, que
alumbra cuando hay gente rezando; y la soga con sus tiras.
Del fuerte (fuerte.py) se distingue sola: no tiene armas, escudo ni recinto; es una montaña de techos el doble de ancha.

Todo se arma derecho, frente al sur, y el conjunto se gira GIRO grados. Las piezas que se repiten salen de fuerte.py y partes.py. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys
from contextlib import contextmanager

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import fuerte as F  # noqa: E402     la carpeta de la etnia va primero en sys.path: es el japonés
import malla  # noqa: E402
import objetos as ob  # noqa: E402
import obra as O  # noqa: E402
import partes as J  # noqa: E402
import taller  # noqa: E402
import viviendas as W  # noqa: E402
from atlas import PX, REG  # noqa: E402
from fuerte import AZUL, BRONCE, CARBON, CIPRES, TINTA, X, Y, base, cerca, tramos  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, ruido, terna, uvr  # noqa: E402
from mathutils import Matrix  # noqa: E402
from partes import TOSTADA, mad, puesto  # noqa: E402

J.FALTAN, J.CARAS = 1, 4                                # al castillo del dios casi no le falta una teja
GIRO = -28
BASE = (1.20, -1.28, 1.20, .74)               # medio ancho de la base arriba, de dónde a dónde va, y su alto
TALUD = .17
PISO = BASE[3] + .055                         # el borde de tablas
CY = -.02                                     # el medio de la torre
# De cada piso: medio ancho de la pared y de dónde arranca; y de su techo, medio ancho en el alero y arriba
PISOS = [(.93, PISO, 1.17, .77), (.74, 1.40, .93, .60), (.57, 1.90, .75, .46), (.43, 2.33, .59, .35), (.32, 2.73, .47, 0)]
ALEROS = [1.16, 1.71, 2.18, 2.60, 2.98]       # el alto de cada alero
SUBE = [.28, .22, .18, .16]                   # cuánto trepa cada faldón
CREMA = (1.96, 1.80, 1.48)                    # las paredes del dibujo: crema, no la cal blanca del fuerte
BLANCO = F.BLANCO
MADERA = (.66, .54, .44)                      # el zócalo de tablas de la lámina: pardo, menos negro que en el fuerte
TEJA = (.76, .765, .79)
TABLON = (1.42, 1.16, .80)                    # el borde de tablas de la base: la faja ocre del dibujo
PIEDRA = (1.10, 1.02, .90)
LUZ = (1.50, 1.30, 1.90)                      # la esfera del dios: blanca, apenas violeta
ESCALERA = (-.50, .42, .72)                   # dónde, el ancho y cuánto avanza


@contextmanager
def paredes(cal, tablas=MADERA):
    """Los pisos que se arman adentro con F.cuerpo_blanco, con otra cal y otras tablas."""
    antes, (F.BLANCO, F.AHUMADA) = (F.BLANCO, F.AHUMADA), (cal, tablas)
    try:
        yield
    finally:
        F.BLANCO, F.AHUMADA = antes


# ---------- la base ----------
def pardo(f, z, _gris=F.granito):
    """La piedra del dibujo: parda y despareja, más cálida que la del fuerte."""
    return por(_gris(f, z), (1.06, .90, .70))


def piedra(m):
    """El pie de piedra: cuatro paños que se abren hacia abajo, y las esquinas trabadas."""
    F.granito = pardo
    a, y0, y1, H = BASE
    for o, d, L in (((-a, y0, 0), X, 2 * a), ((a, y0, 0), Y, y1 - y0), ((a, y1, 0), -X, 2 * a), ((-a, y1, 0), -Y, y1 - y0)):
        F.ishigaki(m, o, d, L, H, 5, TALUD, ancho=(.15, .31))
    for sx, y, sy in ((-1, y0, -1), (1, y0, -1), (1, y1, 1), (-1, y1, 1)):
        F.esquina(m, sx * a, y, sx, sy, H, cerca(6, 5), TALUD)


@pieza
def borde(m):
    """La galería de tablas que da toda la vuelta sobre la piedra: es la faja ocre del dibujo. Con los cantos, las puntas de las vigas que la llevan y su
    baranda baja, cortada donde llega la escalera."""
    a, y0, y1, H = BASE
    s, w = .055, .36
    cy = (y0 + y1) / 2
    for (o, d, L) in O.lados(2 * (a + s), y1 - y0 + 2 * s, 0, cy):
        n, p = base(o, d)
        k, filas = cerca(4, 1), 3 if not malla.BAJO else 1
        for j in range(filas):                 # tablas a lo largo, en tres hileras, cada una con su tono
            c0, c1 = -w * j / filas, -w * (j + 1) / filas
            for i in range(k):
                xa, xb, u = L * i / k, L * (i + 1) / k, m.r.uniform(0, 3)
                e0, e1 = (min(max(x, -c), L + c) for x, c in ((xa, c0), (xb, c0)))
                f0, f1 = (min(max(x, -c), L + c) for x, c in ((xa, c1), (xb, c1)))
                m.cara([p(e0, PISO, c0), p(e1, PISO, c0), p(f1, PISO, c1 + .004), p(f0, PISO, c1 + .004)], [uvr("piso", u + x, v) for x, v in ((e0, .01), (e1, .01), (f1, .01 + w / filas), (f0, .01 + w / filas))], ARRIBA, por(TABLON, m.r.uniform(.88, 1.08)))
        m.viga(p(-.01, PISO - .028, -.018), p(L + .01, PISO - .028, -.018), .040, .056, reg="cepillada", tono=por(TABLON, m.r.uniform(.95, 1.05)), bisel=cerca(.14, 0), oculta=-n)
        for i in range(cerca(round(L / .20), 0)):      # las puntas de las vigas
            x = L * (i + .5) / round(L / .20)
            m.viga(p(x, PISO - .070, -.09), p(x, PISO - .070, .022), .034, .034, reg="cepillada", tono=por(TOSTADA, m.r.uniform(.8, 1.0)), bisel=0)
        for f in (.2, .55, .85):
            m.mancha(p(L * f, PISO - .08, -.04), "chorro", .08, .35, .8)
    xe, ae = ESCALERA[0], ESCALERA[1] / 2 + .05
    e, y = a + s - .035, y0 - s + .035
    J.baranda(m, [(xe - ae, y), (-e, y), (-e, y1 + s - .035), (e, y1 + s - .035), (e, y), (xe + ae, y)], PISO, .095, cerca(.30, .8), por(TOSTADA, 1.05))


@pieza
def escalera(m):
    """La del reino: ancha, entre dos bordes de piedra clara que bajan hasta el suelo."""
    x, w, largo = ESCALERA
    y0, n = BASE[1] - .055, cerca(10, 6)
    for i in range(n):
        z = PISO * (n - i) / (n + 1) * 1.02
        y = y0 - .02 - largo * (i + .5) / n
        m.bloque((x, y, z / 2), (w, largo / n + .008, z), "tabla", cerca(.006, 0), tono=((1.50, 1.42, 1.34) if i % 2 else (1.16, 1.10, 1.05)), x=1.0, sin=("z-", "y+"))
    for sg in (-1, 1):
        q = lambda t, z: V((x + sg * (w / 2 + .040), y0 + .04 - (largo + .06) * t, z))
        m.viga(q(0, PISO + .02), q(1, .045), .078, .11, reg="roca", tono=por(PIEDRA, 1.20), bisel=cerca(.14, 0))
        lado = [q(0, PISO), q(1, .02), q(1, -.02), q(0, -.02)]
        m.cara([a + X * (sg * .030) for a in lado], [uvr("roca", .2 - a.y, .60 - a.z * .6) for a in lado], X * sg, por(PIEDRA, .80))
        c = q(1.02, 0)
        m.bloque(c + ARRIBA * .065, (.115, .12, .15), "roca", .012, tono=por(PIEDRA, 1.24), sin=("z-",))


@pieza
def aros(m):
    """Las dos argollas gigantes del frente, del color del reino: van colgadas de su grapa contra la piedra."""
    a, y0, _, H = BASE
    for x in (-1.00, .30):
        z = .40
        n = V((0, -1, .30)).normalized()
        y = y0 - TALUD * (1 - z / H) ** 1.4 - .055
        c, b = V((x, y, z)), n.cross(X)
        R, r = .150, .030
        k = cerca(8, 5)
        m.torno(c, [(R + r * math.cos(2 * math.pi * i / k), r * math.sin(2 * math.pi * i / k)) for i in range(k + 1)], cerca(22, 20), "manto", 1.18, giro=Matrix((X, b, n)).transposed())
        m.viga(c + b * (R - .045) + n * .042, c + b * (R + .075) + n * .020, .050, .040, reg="hierro", tono=por(TINTA, 2.4), bisel=0)
        m.mancha(c - b * R, "oxido", .10, .16, .9)


@pieza
def cordon(m):
    """La soga gruesa y azul del costado este, en dos ondas largas, con sus borlas y las tiras quebradas del reino."""
    a, y0, y1, H = BASE
    r, k = .040, 2
    ya, yb = y0 + .02, y1 - .06
    nudo = lambda p: m.torno(p + ARRIBA * -.055, [(r * .8, 0), (r * 1.6, .016), (r * 1.7, .060), (r * .9, .085)], cerca(10, 8), "cuerda", por(AZUL, 1.15))
    for i in range(k):
        p, q = ya + (yb - ya) * i / k, ya + (yb - ya) * (i + 1) / k
        t, cae = cerca(11, 5), .20
        sale = lambda z: TALUD * max(0, 1 - z / H) ** 1.4 + .075
        def f(s):
            z = H - .055 - cae * math.sin(math.pi * s)
            return V((a + sale(z), p + (q - p) * s, z))
        for j in range(t):
            m.tubo(f(j / t), f((j + 1) / t), r, r, 9, reg="cuerda", tono=por(AZUL, m.r.uniform(.90, 1.08)), caps=(False, False))
        nudo(f(0))
        for s in (.16, .40, .64, .86):         # las tiras: papel doblado en zigzag, acá en tela del reino
            o, w, l = f(s) + V((.012, 0, -r * .8)), .105, .115
            for g in range(3):
                e = (g % 2 - .5) * .070
                zt = o.z - l * g
                x_ = lambda z: a + sale(z) + .012
                c = [(e - w / 2, zt), (e + w / 2, zt), (e + w / 2 + .018, zt - l * 1.08), (e - w / 2 + .018, zt - l * 1.08)]
                c = [(v, max(.03, z)) for v, z in c]
                if zt > .06:
                    m.cara([V((x_(z), o.y + v, z)) for v, z in c], [uvr("manto", .3 + .2 * i + h * .1, .1 + g_ * .08) for g_, h in ((0, 0), (1, 0), (1, 1), (0, 1))], (1, 0, .2), terna(1.22 if g % 2 else 1.0))
    nudo(f(1))


# ---------- la torre ----------
@pieza
def panza(m, ancho, alto, hondo, ventana=True):
    """Un hastial de panza (karahafu): el techo se comba como un arco tendido, con las puntas hacia afuera. Se arma mirando al sur, con la base en el
    origen: hondo = cuánto entra en el techo de atrás."""
    A = ancho / 2
    z = lambda s: alto * (.5 + .5 * math.cos(math.pi * min(1, abs(s) * 1.08))) ** 1.15 + .030 * max(0, abs(s) - .75) * 4
    nu = cerca(14, 6)
    P = lambda s, t, e=0.0: V((s * A, hondo * t, z(s) + e))
    m.grilla(lambda i, j: (P(2 * i / nu - 1, j, .030), uvr("kawara", .3 + ancho * i / nu, .02 + hondo * j), por(TEJA, .98)), nu, 1, hacia=ARRIBA)
    m.grilla(lambda i, j: (P(2 * i / nu - 1, j * .4, .0), uvr("piso", .3 + ancho * i / nu, .02 + .1 * j), por(TOSTADA, .55)), nu, 1, hacia=-ARRIBA)
    k = max(3, round(ancho / J.PASO) // cerca(1, 2))
    for i in range(k + 1):                     # las tapas, de adelante hacia atrás
        s, r = (2 * i / k - 1) * .97, J.PASO * cerca(.215, .30)
        p, q = P(s, -.03, .032), P(s, 1, .032)
        m.grilla(lambda a, j: ((p.lerp(q, a) + X * (math.cos(math.pi * j / 2) * r) + ARRIBA * (math.sin(math.pi * j / 2) * r)), uvr("tapa", .3 * i + hondo * a, .008 + .05 * j), por(TEJA, .98 + .30 * math.sin(math.pi * j / 2))), 1, 2, hacia=ARRIBA)
    for i in range(nu):                        # la tabla del frente, que sigue la comba
        a, b = P(2 * i / nu - 1, -.02), P(2 * (i + 1) / nu - 1, -.02)
        m.cara([a + ARRIBA * .036, b + ARRIBA * .036, b - ARRIBA * .036, a - ARRIBA * .036], [uvr("cepillada", .2 + ancho * e, f) for e, f in ((i / nu, .01), ((i + 1) / nu, .01), ((i + 1) / nu, .08), (i / nu, .08))], -Y, por(CIPRES, 1.45))
        m.cara([V((a.x, .03, a.z)), V((b.x, .03, b.z)), V((b.x, .03, -.03)), V((a.x, .03, -.03))], [uvr("revoque", .2 + e * ancho, .2 - f) for e, f in ((i / nu, a.z), ((i + 1) / nu, b.z), ((i + 1) / nu, 0), (i / nu, 0))], -Y, CREMA)
    J.oni(m, (0, -.035, alto + .030), -Y, .11, TEJA)
    if ventana:
        w, h = ancho * .30, alto * .52
        m.cara([V((x, .026, zz)) for x, zz in ((-w / 2, .015), (w / 2, .015), (w / 2, h), (-w / 2, h))], [uvr("celosia", .3 + e, g) for e, g in ((0, .28), (w * 1.3, .28), (w * 1.3, .17), (0, .17))], -Y, (1.35, 1.20, .92))


@pieza
def cara_del_dios(m, c, e=1.0):
    """La cara del Dominamentes, de bronce, clavada en lo alto del hastial: el casco en punta con sus alas a los costados, el ceño y la boca cerrada, como
    en su retrato. Mira al sur."""
    c, t = V(c), por(BRONCE, 1.45)
    q = lambda x, z, y=0.0: c + V((x * e, -y * e, z * e))
    nu, nv = cerca(10, 5), cerca(12, 6)
    ancho = lambda t_: .078 * (math.sin(math.pi * (.16 + .74 * t_)) ** .6) * (1 - .30 * max(0, .45 - t_))

    def f(i, j):
        s, v = 2 * i / nu - 1, j / nv          # v de la pera al casco
        x, z = s * ancho(v), -.095 + .190 * v
        b = lambda x0, z0, rx, rz: math.exp(-(((x - x0) / rx) ** 2 + ((z - z0) / rz) ** 2))
        y = .052 * math.sqrt(max(0, 1 - (s * .97) ** 2)) + .026 * b(0, .0, .016, .030) - .016 * (b(.032, .022, .018, .011) + b(-.032, .022, .018, .011)) + .012 * (b(.034, .043, .026, .009) + b(-.034, .043, .026, .009)) + .010 * b(0, -.048, .026, .008) - .012 * b(0, -.038, .028, .005) + .008 * b(0, -.082, .022, .014)
        k = 1.0 - .55 * (b(.032, .022, .017, .009) + b(-.032, .022, .017, .009)) - .45 * b(0, -.038, .026, .005)
        return q(x, z, y), uvr("bronce", .3 + x, .18 + .09 * v), por(t, k)
    m.grilla(f, nu, nv, hacia=-Y)
    raya = lambda pts, y, tono, reg="hueco": m.cara([q(x_, z_, y) for x_, z_ in pts], [uvr("hueco", .1, .05)] * len(pts) if reg == "hueco" else [uvr("bronce", .3 + x_, .20 + z_ * .3) for x_, z_ in pts], -Y + ARRIBA * .2, tono)
    for sg in (-1, 1):                         # los ojos, hundidos y en diagonal, y encima el ceño
        raya([(sg * .010, .012), (sg * .050, .026), (sg * .052, .036), (sg * .012, .026)], .058, terna(1.0))
        m.viga(q(sg * .006, .030, .060), q(sg * .060, .056, .044), .020 * e, .016 * e, reg="bronce", tono=por(t, 1.15), bisel=0)
        if not malla.BAJO:                     # los pómulos
            m.viga(q(sg * .022, -.022, .056), q(sg * .062, .004, .036), .014 * e, .012 * e, reg="bronce", tono=por(t, 1.05), bisel=0)
    raya([(-.032, -.052), (.032, -.052), (.026, -.040), (-.026, -.040)], .060, terna(1.0))
    m.viga(q(0, .032, .058), q(0, -.020, .078), .018 * e, .016 * e, reg="bronce", tono=por(t, 1.2), bisel=0)      # la nariz
    casco = [(.078, 0), (.088, .010), (.080, .024), (.074, .060), (.052, .100), (.022, .128), (.012, .165), (.001, .200)]
    m.torno(q(0, .078, -.022), [(r * e, z * e) for r, z in casco], cerca(12, 11), "bronce", por(BRONCE, 1.10))
    for sg in (-1, 1):                         # las alas del casco
        pts = [(.082, .095), (.150, .140), (.158, .060), (.138, -.020), (.104, -.052), (.084, .020)]
        m.cara([q(sg * x, z, .030 - .10 * abs(x - .082)) for x, z in pts], [uvr("bronce", .1 + x, .18 + abs(z) * .5) for x, z in pts], -Y, por(BRONCE, 1.30))
        if not malla.BAJO:
            for a, b in zip(pts, pts[1:-1]):
                m.viga(q(sg * a[0], a[1], .034 - .10 * abs(a[0] - .082)), q(sg * b[0], b[1], .034 - .10 * abs(b[0] - .082)), .012 * e, .012 * e, reg="bronce", tono=por(BRONCE, 2.3), bisel=0, caps=False)


def torre(m):
    """Los cinco pisos con sus techos. Devuelve la función de cada faldón: sobre(s, t)."""
    fs = []
    ventanas = [([(.12, .15), (.30, .15), (.54, .15), (.70, .15), (.88, .15)], [(.12, .15), (.31, .15), (.50, .15), (.69, .15), (.88, .15)]),
                ([(.09, .10), (.91, .10)], [(.14, .14), (.50, .16), (.86, .14)]), ([(.16, .14), (.50, .16), (.84, .14)], [(.20, .14), (.80, .14)]),
                ([(.24, .15), (.76, .15)], [(.24, .15), (.76, .15)]), ([(.26, .15), (.74, .15)], [(.26, .15), (.74, .15)])]
    with puesto(m, 0, CY):
        for i, (a, z0, A, b) in enumerate(PISOS):
            ze = ALEROS[i]
            sur, este = ventanas[i]
            with paredes(CREMA):
                F.cuerpo_blanco(m, 2 * a, 2 * a, z0, ze + .03, (sur, este, este[:cerca(5, 0)], este), zocalo=.34 if i == 0 else .22, hv=.62)
            if i == 4:
                break
            q = SUBE[i]
            with tramos(3 if i < 2 else 2):
                fs.append(J.falda(m, A, A, ze, b, b, ze + q, TEJA, punta=.060, curva=.24, sem=90.0 + 5 * i, cabios=False))
        ze = ALEROS[4]                         # el de arriba de todo: la cumbrera corre de adelante hacia atrás, y el hastial chico mira al frente
        with puesto(m, 0, 0, 0, 90), tramos(2):
            J.irimoya(m, .49, .46, ze, .30, .24, ze + .115, ze + .40, TEJA, sem=117.0, sale=.055, escalon=.026, punta=.060, placa=.13, reg="revoque", tono_pared=CREMA, cabios=False)
            for sg in (-1, 1):
                with puesto(m, sg * .30, 0, ze + .46):
                    F.shachihoko(m, (0, 0, 0), sg)
                    if not malla.BAJO:         # la cola, más grande que la del fuerte: se recorta contra el cielo
                        m.tubo(V((sg * -.03, 0, .14)), V((sg * -.045, 0, .23)), .016, .003, 6, reg="tapa", tono=por(TEJA, 2.0), caps=(False, False))
    return fs


HASTIAL = (.03, .80, 2.06)                    # dónde va el triángulo grande, su medio ancho con el alero y su punta


def hastiales(m):
    """El grande del frente, los chicos de los costados y los de panza."""
    x, B, zr = HASTIAL
    ze = ALEROS[0] + .055
    with puesto(m, x, CY - .72, 0, -90), tramos(3):
        J.dos_aguas(m, .34, B, ze, zr, TEJA, (.235, B - .09, ze - .02), sem=121.0, reg="revoque", tono_pared=BLANCO, placa=.16, cabios=False, onis=(False, True), curva=.20)
    F_ = lambda giro, dist, lado: puesto(m, *((lado, CY - dist) if giro == -90 else (dist, CY + lado) if giro == 0 else (-dist, CY + lado)), 0, giro)
    for giro, dist, lado, A, B_, zb, zt in ((0, .50, 0, .20, .32, ALEROS[2] + .035, ALEROS[2] + .40), (180, .66, 0, .22, .36, ALEROS[1] + .035, ALEROS[1] + .46)):
        with F_(giro, dist, lado), tramos(2):
            J.dos_aguas(m, A, B_, zb, zt, TEJA, (A - .070, B_ - .045, zb), sem=125.0 + dist + lado, reg="revoque", tono_pared=CREMA, placa=.10, cabios=False, onis=(False, True), curva=.18)
    for gx, gy, giro, w, h, hondo in ((1.05, CY, 90, .95, .30, .42), (0, CY - .52, 0, .48, .165, .24)):      # el del costado este, sobre el primer techo, y el del frente, en el cuarto
        with puesto(m, gx, gy, ALEROS[0] + .085 if giro else ALEROS[3] + .055, giro):
            panza(m, w, h, hondo)
    ventanas_del_hastial(m)
    y = CY - .72 - .235
    cara_del_dios(m, (x, y - .012, zr - .325), 1.18)


@pieza
def ventanas_del_hastial(m):
    """Las dos ventanas altas de la lámina, encendidas, con su marco negro."""
    x, B, zr = HASTIAL
    n, p = base((x, CY - .72 - .235, 0), X)
    z0 = ALEROS[0] + .13
    for sg in (-1, 1):
        a, b, h = sg * .260 - .056, sg * .260 + .056, .30
        m.cara([p(a, z0, .004), p(b, z0, .004), p(b, z0 + h, .004), p(a, z0 + h, .004)], [uvr("celosia", .3 + e, g) for e, g in ((0, .34), (.13, .34), (.13, .12), (0, .12))], n, (1.35, 1.20, .92))
        for (xa, za), (xb, zb) in (((a, z0), (b, z0)), ((a, z0 + h), (b, z0 + h)), ((a, z0), (a, z0 + h)), ((b, z0), (b, z0 + h)))[:cerca(4, 0)]:
            m.viga(p(xa, za, .010), p(xb, zb, .010), .022, .022, arriba=n, reg="cepillada", tono=(.36, .42, .50), bisel=0)
        m.mancha(p((a + b) / 2, z0, .01), "chorro", .06, .12, .8)


# ---------- lo del dios ----------
@pieza
def mano(m, x, y, z):
    """La mano de bronce que sostiene en alto la esfera de luz, en su pedestal. Devuelve el medio de la esfera."""
    c, t = V((x, y, z)), por(BRONCE, 1.75)
    m.bloque(c + ARRIBA * .055, (.23, .23, .11), "roca", .014, tono=por(PIEDRA, 1.16), sin=("z-",))
    m.bloque(c + ARRIBA * .125, (.18, .18, .035), "cepillada", .006, tono=por(TOSTADA, .8))
    b = c + ARRIBA * .140
    m.torno(b, [(.056, 0), (.060, .020), (.050, .024), (.040, .075), (.036, .115), (.046, .150), (.040, .172)], cerca(10, 8), "bronce", t)      # la muñeca, con su puño
    if not malla.BAJO:
        m.torno(b, [(.058, .026), (.066, .034), (.058, .046)], 10, "bronce", por(BRONCE, 2.3))
    pal = b + ARRIBA * .180
    o, R = pal + ARRIBA * .100, .072
    m.torno(pal - ARRIBA * .020, [(.034, 0), (.058, .020), (.066, .040), (.050, .046)], cerca(10, 8), "bronce", t)
    for i in range(cerca(5, 4)):               # los dedos, curvos alrededor de la esfera; el pulgar, aparte
        a = (-2.9, -1.1, -.45, .20, .85)[i] if not malla.BAJO else 1.57 * i
        d = V((math.cos(a), math.sin(a), 0))
        q = [pal + d * .050 + ARRIBA * .010, pal + d * (R + .024) + ARRIBA * .058, pal + d * (R + .020) + ARRIBA * .118, pal + d * (R - .012) + ARRIBA * (.160 if i else .135)]
        for (e, f), r0, r1 in zip(zip(q, q[1:]), (.019, .017, .014), (.017, .014, .007)):
            m.tubo(e, f, r0, r1, 7, reg="bronce", tono=por(t, m.r.uniform(.95, 1.1)), caps=(False, False))
    k = cerca(7, 4)
    m.torno(o - ARRIBA * R, [(max(.001, R * math.sin(math.pi * i / k)), R - R * math.cos(math.pi * i / k)) for i in range(k + 1)], cerca(14, 11), "nieve", LUZ)
    return m.M @ o


# ---------- los depósitos ----------
DEPOSITOS = [(1.56, .34, .44, 1.06), (-1.60, -.22, .42, .98)]      # el medio, el ancho y el largo


def deposito(m, techo, cx, cy, w, l, sem):
    """Uno de los dos depósitos blancos: el pie de piedra, las paredes de cal sin zócalo y el techo a dos aguas con el hastial al frente."""
    H = .56
    J.pie_de_cantera(m, w + .02, l + .02, .12, .035, cx, cy, por(PIEDRA, 1.12), 1)
    with paredes(BLANCO):
        F.cuerpo_blanco(m, w, l, .11, H, ([(.5, .22)], [(.2, .15), (.5, .15), (.8, .15)], [], [(.25, .15), (.75, .15)]), cx, cy, .12, .34)
    with puesto(techo, cx, cy, 0, -90), tramos(2):
        J.dos_aguas(techo, l / 2 + .075, w / 2 + .085, H - .020, H + .235, TEJA, (l / 2, w / 2, H - .012), sem=sem, curva=.16, placa=.12, reg="revoque", tono_pared=BLANCO, cabios=False)


# ---------- lo que se usa ----------
@pieza
def mastil(m):
    """El palo de la enseña, atrás a la izquierda, sobre la piedra. Devuelve de dónde sale la tela."""
    p, h = V((-1.222, BASE[2] + .022, PISO - .02)), 2.95
    m.tubo(p, V((p.x, p.y, h)), .027, .018, 8, reg="viga", tono=(1.2, .95, .70), segs=3, combado=.006, caps=(False, False))
    m.torno((p.x, p.y, h - .01), [(.020, 0), (.036, .012), (.022, .03), (.014, .05), (.030, .085), (.018, .14), (.001, .20)], 8, "bronce", por(BRONCE, 1.9))
    for z in (h - .05, h - .50):
        F.soga(m, (p.x, p.y, z), .020)
    return m.M @ V((p.x, p.y, h - .30))


@pieza
def alrededor(m):
    """Lo de afuera: los fardos de arroz de la ofrenda, la tina contra el fuego, las piedras y los yuyos."""
    F.baldes(m, .72, BASE[1] - TALUD - .16)
    with puesto(m, 1.08, BASE[1] - TALUD - .14, 0, 0):
        W.fardos(m, 0, 0, 12, 3)
    for x, y, z in ((-.18, BASE[1] - .10, .36), (.86, BASE[1] - .13, .22), (1.33, .92, .26), (-1.32, -.98, .20), (.62, BASE[1] - .06, .58)):
        ob.yuyo(m, (x, y, z), .07, 4)          # el pasto de las juntas
    for x, y in ((-1.22, -1.60), (.02, -1.62), (1.50, -1.02), (1.44, .92), (-1.50, .86)):
        m.roca((x, y, .008), m.r.uniform(.032, .055), .75, m.r.uniform(.66, .92), reg="roca")
    for _ in range(13):
        k, s_ = m.r.randrange(4), m.r.uniform(-1.05, 1.05)
        q = [(s_, -1.57), (1.46, s_), (s_, 1.46), (-1.46, s_)][k]
        if k == 0 and abs(q[0] - ESCALERA[0]) < .42:
            continue
        for _ in range(m.r.choice((2, 4))):
            ob.yuyo(m, (q[0] + m.r.uniform(-.08, .08), q[1] + m.r.uniform(-.04, .04), 0), m.r.uniform(.05, .11), 5)


# ---------- el daño ----------
HUECOS = [(-.78, CY - 1.17, ALEROS[0], CY - .75, ALEROS[0] + SUBE[0], .52, .24), (.42, CY - .79, ALEROS[2], CY - .44, ALEROS[2] + SUBE[2], .50, .24), (-.26, CY - .97, ALEROS[1], CY - .57, ALEROS[1] + SUBE[1], .22, .24)]


def golpes(m):
    """Dañado: el techo del depósito del este en el suelo, con las vigas a la vista, y un boquete en el primer techo."""
    cx, cy, w, l = DEPOSITOS[0]
    z = .565
    m.cara([V((cx + a * w * .48, cy + b * l * .48, z - .05)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("hueco", .1, .05)] * 4, ARRIBA)
    for i in range(5):                         # los tirantes que quedaron, y la cumbrera quebrada
        y = cy + l * (i / 4 - .5) * .94
        m.viga((cx - w / 2, y, z), (cx + w / 2 - (.10 if i == 2 else 0), y + .02 * (i % 2), z - (.10 if i == 2 else 0)), .034, .036, tono=por(CARBON, 1.7), bisel=0)
    for a, b in (((cx - .20, cy - .5, z), (cx + .02, cy - .36, z + .20)), ((cx + .20, cy + .42, z), (cx, cy + .36, z + .18)), ((cx, cy - .36, z + .20), (cx + .03, cy + .02, z + .02))):
        m.viga(a, b, .032, .034, tono=por(CARBON, 1.5), bisel=0)
    x, *q = HUECOS[0]
    c, b = F.en_techo(x, *q)
    F.agujero(m, c, X, b, .34, .28)
    F.escombros(m, 1.40, 1.74, -.52, -.34, 10, alto=.055)
    F.escombros(m, 1.42, 1.70, -.10, .75, 9, .50, .050)
    F.escombros(m, -1.20, -.95, -1.62, -1.52, 7, alto=.050)


def incendio(m):
    """Muy dañado: otros dos techos abiertos, y vigas caídas sobre la galería y la escalera."""
    for (x, *q), w, h in zip(HUECOS[1:], (.30, .26), (.24, .24)):
        c, b = F.en_techo(x, *q)
        F.agujero(m, c, X, b, w, h)
    for a, b in (((-.62, -1.92, .16), (-.36, -1.30, .98)), ((.30, -1.62, .02), (.52, -1.24, 1.02)), ((.80, -1.30, PISO), (.62, -.92, 1.16))):
        m.viga(a, b, .050, .050, tono=por(CARBON, 1.3), bisel=0)
    F.escombros(m, .10, .90, -1.26, -1.06, 9, PISO, .050)
    F.escombros(m, .20, .62, -1.66, -1.54, 6, alto=.050)


LUGARES = {}


def armar():
    m, suelta, golpe, fuego = Malla(7400), Malla(7401), Malla(7402), Malla(7403)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris + suelta.tris - antes}")
        antes = m.tris + suelta.tris
    with puesto(m, 0, 0, 0, GIRO), puesto(suelta, 0, 0, 0, GIRO):
        piedra(m); van("piedra")
        borde(m); van("borde")
        escalera(m); van("escalera")
        aros(m); van("aros")
        cordon(m); van("soga")
        torre(m); van("torre")
        hastiales(m); van("hastiales")
        for i, (cx, cy, w, l) in enumerate(DEPOSITOS):
            deposito(m, m if i else suelta, cx, cy, w, l, 130.0 + i)
        van("depósitos")
        LUGARES["Esfera"] = mano(m, .10, BASE[1] - TALUD - .20, 0)
        van("mano")
        LUGARES["bandera"] = mastil(m)
        LUGARES["Brasero"] = F.brasero(m, -1.06, BASE[1] - TALUD - .19)
        alrededor(m); van("alrededor")
    for q, f in ((golpe, golpes), (fuego, incendio)):
        with puesto(q, 0, 0, 0, GIRO):
            f(q)
    G = O.en(0, 0, GIRO)
    LUGARES.update({f"fuego_{i + 1}": G @ F.en_techo(*h)[0] for i, h in enumerate(HUECOS)})
    print("  " + ", ".join(cuenta), flush=True)
    for q in (m, suelta, golpe, fuego):
        O.cerrar(q, 9, .010, rayos=32)
    golpe.paneles = fuego.paneles = []
    return {"sede": m, "sano_techo": suelta, "dano1_golpes": golpe, "dano2_incendio": fuego}


def bandera():
    ob.bandera(l=1.12, h=.45, reg="insignia", cola=.10).objeto("bandera", "normando_viento").location = LUGARES["bandera"] + V((.018, 0, 0))


if __name__ == "__main__":
    import sede_obra
    # la bandera cae con su palo; las llamas se apagan apenas se mueve lo suyo
    sede_obra.PRENDIDOS = lambda: {"bandera": (LUGARES["bandera"], True)}
    taller.sacar("japonesa_sede", armar, (1024, 1024), 9, extras=bandera, salida=etnia.carpeta(D), huella=(4, 4), obras=taller.con_obra({"sede": sede_obra}, sys.modules[__name__], F, J, W, O, ob))
    taller.anotar("edificios/edificio1_7.tscn", {k: v for k, v in LUGARES.items() if k != "bandera" and not k.startswith("fuego_")})
