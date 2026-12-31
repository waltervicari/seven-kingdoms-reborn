"""La fábrica de guerra: 3x3 casilleros, la misma para todas las naciones. Herrería y fortaleza a la vez: de acá salen las máquinas de guerra.

La silueta, los lugares y los colores salen de WAR (I_FIRM.RES) y de la lámina de la enciclopedia: cuatro torres redondas que son hornos, dos bajas
adelante y dos altas atrás; cada una, de abajo arriba, con su jaula de barrotes de hierro y el fuego adentro, dos polleras claras de escamas, el
anillo del reino y un cucurucho claro. Entre ellas, un cuerpo oscuro y escalonado de tablas y chapas, con techos muy empinados: la nave del
frente, el piso alto con la ventana larga del reino y, a caballo de la cumbrera, una casilla de la que salen dos cuernos retorcidos, también del
reino, que son lo más alto. Adelante, corrido hacia el oeste, el portón de las máquinas debajo de un porche claro a dos aguas.

Todo se arma derecho, con el frente al sur, y la matriz BASE lo gira y lo lleva a su lugar. Cada parte es una función de este módulo, con la malla
primero y con su material y su tono como parámetros; lo que va por defecto es el modelo neutro. Una nación hace el suyo sin rehacer nada: le pasa a
armar() un estilo, {"polleras": {"tono": ...}, "techos": {...}}, con el nombre de la parte y lo que cambia. Cada piedra, tabla, chapa, barrote y
escama va suelta: así las reconocen la obra y el derrumbe (docs/obra-y-derrumbe.md).
La obra y el derrumbe, en guerra_obra.py. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import functools
import math
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).parents[1] / "normandos"), str(pathlib.Path(__file__).parent)]
import malla  # noqa: E402
import obra as O  # noqa: E402
import objetos as ob  # noqa: E402
import taller  # noqa: E402
from atlas import FILA_TEJA, HILERAS, PX, REG, cortes_tejado  # noqa: E402
from malla import ARRIBA, T1, Malla, V, pieza, por, ruido, terna, uvr  # noqa: E402
from mathutils import Matrix  # noqa: E402

GIRO, LUGAR = -20, (.02, -.16)             # cuánto está girado, y dónde cae su centro: el frente mira al sur-sudoeste y se le ve el costado este
BASE = Matrix.Translation((*LUGAR, 0)) @ Matrix.Rotation(math.radians(GIRO), 4, 'Z')
CENTRO = -.11                               # el cuerpo queda corrido al oeste: la torre del este va separada, como en el dibujo
AL_SUR = math.radians(-90 - GIRO)           # hacia dónde queda la cámara, en los ejes del cuerpo
# el cuerpo, en sus propios ejes: u hacia el este, v hacia el fondo
AN, V0, V1 = .585, -.42, .46                # media nave de abajo, su frente y su fondo
ZN = .84                                    # alero de la nave
AN2, W0, W1, ZW, ZR = .50, -.08, .44, 1.54, 1.97      # el piso alto: medio ancho, frente, fondo, alero y cumbrera
CU, CA, C0, C1, ZC, ZCR = .04, .205, .01, .35, 2.25, 2.52      # la casilla: centro, medio ancho, frente, fondo, alero y cumbrera
PU, PA, P0, ZP, ZPR = -.215, .335, -.81, .73, 1.10      # el porche: centro, medio ancho, frente, alero y cumbrera
# las torres: lugar, radio de la jaula y alto. Las de atrás, más altas y más gordas
TORRES = {"oeste": (-.90, -.42, .215, 2.25), "sur": (.69, -.42, .215, 2.25), "este": (.88, .40, .265, 2.88), "norte": (-.99, .42, .265, 2.72)}

VIEJA = (.62, .56, .52)                     # la madera ahumada del cuerpo: lo oscuro
ESCAMA = (1.58, 1.54, 1.48)                 # las polleras: lo más claro
COBRE = (1.36, .98, .70)                   # los cucuruchos: claros también, pero tostados
PIZARRA = (.95, .96, 1.14)                   # los techos del cuerpo: grises, en el medio
ROJIZA = (.54, .32, .25)                    # las hojas del portón
ZOCALO = (.62, .55, .50)
LUGARES = {}                                # lo que Godot agrega, para la escena: lo deja armar()


def en_el_cuerpo(f):
    """La parte se arma derecha, en los ejes del cuerpo; esto la gira y la lleva a su lugar."""
    @pieza
    @functools.wraps(f)
    def g(m, *a, **k):
        fuera = m.M
        m.M = fuera @ BASE @ Matrix.Translation((CENTRO, 0, 0))
        try:
            return f(m, *a, **k)
        finally:
            m.M = fuera
    return g


def en_la_torre(f):
    """La parte se arma con el eje de la torre en el origen; el primer dato es cuál."""
    @pieza
    @functools.wraps(f)
    def g(m, cual, *a, **k):
        fuera = m.M
        x, y, r, h = TORRES[cual]
        m.M = fuera @ BASE @ Matrix.Translation((x, y, 0))
        try:
            return f(m, r, h, *a, **k)
        finally:
            m.M = fuera
    return g


def rueda(a, r=1.0, z=0.0):
    return V((math.cos(a) * r, math.sin(a) * r, z))


# ---------- las torres, de abajo hacia arriba ----------
def alturas(h):
    """Dónde empieza cada parte de una torre: fin de la jaula, de la primera pollera, de la segunda y del anillo."""
    return h * .385, h * .460, h * .635, h * .825


@en_la_torre
def pie_de_torre(m, r, h, reg="roca", tono=ZOCALO, piedras=9):
    """Un anillo de bloques, donde apoya el hierro."""
    for i in range(piedras):
        a = 2 * math.pi * (i + m.r.uniform(-.08, .08)) / piedras
        w = 2 * math.pi * (r + .05) / piedras
        al = m.r.uniform(.12, .17)
        m.bloque(rueda(a, r - .02, al / 2 - .02), (w * .97, .14, al + .04), reg, .018, a + math.pi / 2, jit=.010, tono=por(tono, m.r.uniform(.82, 1.18)), sin=("z-", "y+"))


@en_la_torre
def jaula(m, r, h, reg="hierro", tono=.98, barrotes=9, forro="ladrillo", brasa=(1.05, .52, .30)):
    """El horno: barrotes de hierro alrededor de un forro de ladrillo que se ve por dentro, tiznado arriba, y el fogón en el piso.
    El forro mira hacia el eje: del lado de la cámara no se dibuja, y por entre los barrotes se ve el fuego que Godot pone adentro."""
    z0, z1 = .10, alturas(h)[0]
    zf = .17                                       # hasta acá, chapas cerradas
    ri = r * .84
    n = 8 if malla.BAJO else 14
    alto = z1 - zf

    def pared(i, j):
        q = (0, .45, 1)[j]
        c = tuple(b * (1 - q) + .16 * q for b in brasa)
        return rueda(2 * math.pi * i / n, ri, zf + alto * q), uvr(forro, .1 + 1.2 * i / n, .08 + .4 * (1 - q)), c
    m.grilla(pared, n, 2, hacia=lambda p: V((-p[0], -p[1], .001)))
    m.cara([rueda(2 * math.pi * i / 8, ri, zf + .02) for i in range(8)], [uvr(forro, .5 + .2 * math.cos(math.pi * i / 4), .25 + .2 * math.sin(math.pi * i / 4)) for i in range(8)], ARRIBA, por(brasa, .55))
    for i in range(0 if malla.BAJO else 7):        # el carbón del fogón
        a, q = m.r.uniform(0, 6.28), ri * m.r.uniform(.1, .7)
        m.roca(rueda(a, q, zf + .035), m.r.uniform(.035, .055), .7, m.r.uniform(.16, .30))
    k = 8                                          # abajo, chapas remachadas
    for i in range(k):
        a = 2 * math.pi * (i + .5) / k
        O.chapa(m, rueda(a, r * math.cos(math.pi / k) + .004, (z0 + zf) / 2 + .01), rueda(a + math.pi / 2), ARRIBA, rueda(a), 2 * r * math.sin(math.pi / k) * 1.02, zf - z0 + .05, .012, tono * m.r.uniform(.70, .95))
    for i in range(barrotes):
        a = 2 * math.pi * (i + .5) / barrotes
        w = r * .175
        m.viga(rueda(a, r, zf - .02), rueda(a, r, z1 + .01), w, .036, arriba=rueda(a), reg=reg, tono=por(terna(tono), m.r.uniform(.85, 1.2)), bisel=.2, caps=False, oculta=rueda(a) * -1)
    for z, al, sale in ((zf - .01, .040, .034), (zf + alto * .52, .030, .028), (z1 - .035, .055, .038)):
        m.torno(V((0, 0, z)), [(r + .012, 0), (r + sale, .004), (r + sale, al), (r - .02, al + .006)], 16, reg, por(terna(tono), 1.15))
    m.mancha(rueda(AL_SUR, r, z1 - .1), "hollin", .22, 0, .8)


@pieza
def escamas(m, perfil, tono=ESCAMA, reg="roca", hilada=.078, ancho=.080, levanta=.014, borde=.026):
    """Un techo redondo de tablillas sueltas, hilada por hilada. perfil = [(radio, z), ...] de arriba hacia abajo. reg = "roca", pizarras lisas y claras; "tablon",
    tablillas casi blancas con la veta para abajo; o "tejado", las del pueblo, más pardas. borde = lo grueso del alero, que hace la raya de sombra entre una pollera y la otra. De lejos, las mismas hiladas con piezas apenas más anchas."""
    L = [0.0]
    for a, b in zip(perfil, perfil[1:]):
        L.append(L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))

    def en(q):
        s = min(max(q, 0), 1) * L[-1]
        k = next(k for k in range(len(L) - 1) if s <= L[k + 1] + 1e-9)
        l = L[k + 1] - L[k]
        t = (s - L[k]) / l
        (r0, z0), (r1, z1) = perfil[k], perfil[k + 1]
        return r0 + (r1 - r0) * t, z0 + (z1 - z0) * t, (z0 - z1) / l, (r1 - r0) / l         # radio, alto y para dónde mira
    filas = max(2, round(L[-1] / hilada))
    FH, cortes, sem = FILA_TEJA / PX, cortes_tejado(), m.r.uniform(0, 50)
    t0 = terna(tono)

    def tinte(a, q, k=1.0):                        # lenguas de agua y de hollín que bajan, y el alero más sucio
        s = 1 + .16 * ruido((math.cos(a) * 1.6, math.sin(a) * 1.6, q * .8), 1.6, sem) - .12 * q
        g = .5 + .5 * ruido((math.cos(a) * 1.2, math.sin(a) * 1.2, q * .5), 2.2, sem + 5)
        return (t0[0] * s * k, t0[1] * s * k * (.97 + .03 * g), t0[2] * s * k * (.90 + .12 * g))

    def punto(a, q, e):
        r, z, nr, nz = en(q)
        return rueda(a, r + e * nr, z + e * nz), (rueda(a, nr) + ARRIBA * nz).normalized()

    def dibujo(w):
        """El pedazo del atlas de una tablilla: f(a lo ancho, hacia abajo), de 0 a 1."""
        if reg == "tablon":
            # al principio y al final la franja tiene grietas negras, grandes como una tablilla
            u, v, w = m.r.uniform(.90, 3.95), m.r.randrange(4) * T1 + T1 / 2, min(w, T1 * .80)
            v += m.r.uniform(-.5, .5) * (T1 * .84 - w)
            return lambda x, y: uvr(reg, u + y * FH * 1.1, v + (x - .5) * w)
        if reg != "tejado":
            u, v = m.r.uniform(.02, REG[reg][2] / PX - .20), m.r.uniform(.02, REG[reg][3] / PX - .14)
            return lambda x, y: uvr(reg, u + x * min(w, .16), v + y * FH * 1.1)
        fv = m.r.randrange(HILERAS)
        x0, x1, _, _ = m.r.choice(cortes[fv])
        return lambda x, y: uvr(reg, (x0 + (x1 - x0) * x) / PX, (fv + y) * FH)
    if not malla.BAJO:
        m.torno(V((0, 0, 0)), [(max(.001, r - .012), z - .006) for r, z in reversed(perfil)], 14, "tabla", .30)      # lo oscuro de las rendijas
    for f in range(filas):
        q0, q1 = max(0, (f - (0 if malla.BAJO else .32)) / filas), (f + 1) / filas
        n = max(6, round(2 * math.pi * en(q1)[0] / (ancho * (1.25 if malla.BAJO else 1))))
        fase = m.r.uniform(0, 1)
        for i in range(n):
            a0, a1 = 2 * math.pi * (i + fase) / n, 2 * math.pi * (i + 1 + fase) / n
            am, g = (a0 + a1) / 2, 0 if malla.BAJO else (a1 - a0) * .025
            lev, tuerce = levanta * m.r.uniform(.8, 1.5) * (1.3 if malla.BAJO else 1), 0 if malla.BAJO else m.r.uniform(-.25, .25) * levanta
            baja = q1 + (0 if malla.BAJO else m.r.uniform(-.05, .07) / filas)
            t = tinte(am, q1, m.r.uniform(.86, 1.08) * (.84 if m.r.random() < .05 else 1))
            uv = dibujo((a1 - a0) * en(q1)[0])
            e = [(a0 + g, q0, .001, 0), (a1 - g, q0, .001, 1), (a1 - g, baja, lev + tuerce, 1), (a0 + g, baja, lev - tuerce, 0)]
            ps = [punto(*w[:3]) for w in e]
            nn = punto(am, q1, 0)[1]
            m.cara([p for p, _ in ps], [uv(w[3], 0 if k < 2 else 1) for k, w in enumerate(e)], nn, t)
            b = nn * (lev + .004) if f < filas - 1 else nn * lev + ARRIBA * borde
            m.cara([ps[3][0], ps[2][0], ps[2][0] - b, ps[3][0] - b], [uv(0, .95), uv(1, .95), uv(1, 1), uv(0, 1)], rueda(am) - ARRIBA, por(t, .30 if malla.BAJO or f == filas - 1 else .42))


@en_la_torre
def polleras(m, r, h, tono=ESCAMA, **k):
    """Dos faldas de escamas, una metida en la otra: la de abajo, corta y abierta; la de arriba, alta, en campana hasta el cuello."""
    z0, z1, z2, _ = alturas(h)
    cu = r * .62
    escamas(m, [(r * .88, z1 + .03), (r * 1.06, z0 + (z1 - z0) * .45), (r * 1.25, z0 - .025)], tono, **k)
    escamas(m, [(cu + .012, z2 + .02), (r * .74, z1 + (z2 - z1) * .55), (r * .95, z1 + (z2 - z1) * .20), (r * 1.10, z1 + .020)], tono, **k)


@en_la_torre
def anillo(m, r, h, tono=.68, x=1.0, duelas=10, ventana=True, aros="hierro"):
    """El cuello del color del reino: duelas pintadas, oscuras para que ni el amarillo se confunda con las pizarras, dos aros de hierro y la ventana de la lámina, del lado de la cámara."""
    _, _, z0, z1 = alturas(h)
    cu = r * .62
    for i in range(duelas):
        a = 2 * math.pi * (i + .5) / duelas
        w = 2 * cu * math.tan(math.pi / duelas) * 1.03
        m.tabla(rueda(a, cu - .008, z0 - .02), rueda(a, cu - .008, z1 + .03), w, .017, rueda(a), tono * m.r.uniform(.94, 1.06), x=x)
    for z in (z0 + .030, z1 - .040):
        m.torno(V((0, 0, z)), [(cu + .004, 0), (cu + .019, .003), (cu + .019, .026), (cu + .004, .029)], 14, aros, .75)
    if ventana:
        a = AL_SUR + .30
        d, n, al, w = rueda(a + math.pi / 2), rueda(a), (z1 - z0) * .42, cu * .42
        c = n * (cu + .006) + ARRIBA * ((z0 + z1) / 2 + .01)
        m.cara([c + d * (sx * w / 2) + ARRIBA * (sz * al / 2) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("hueco", .1, .05)] * 4, n)
        for s in (-1, 1):
            m.viga(c + d * (s * w * .62) - ARRIBA * al * .56, c + d * (s * w * .62) + ARRIBA * al * .56, .016, .020, arriba=n, reg="hierro", bisel=0, tono=.7, caps=False)
            m.viga(c + d * (-w * .72) + ARRIBA * (s * al * .56), c + d * (w * .72) + ARRIBA * (s * al * .56), .022, .018, arriba=n, reg="hierro", bisel=0, tono=.7, caps=False)


@en_la_torre
def cucurucho(m, r, h, tono=COBRE, punta="hierro", **k):
    """El sombrero de escamas, con el ala apenas levantada y una punta de hierro."""
    z = alturas(h)[3]
    R = r * .92
    escamas(m, [(.006, h), (R * .36, z + (h - z) * .60), (R * .72, z + (h - z) * .22), (R, z - .010)], tono, **k)
    m.cara([rueda(-2 * math.pi * i / 9, R * .97, z - .012) for i in range(9)], [uvr("hueco", .1, .05)] * 9, -ARRIBA)
    m.torno(V((0, 0, h - .045)), [(.030, 0), (.022, .022), (.012, .05), (.0008, .11)], 6, punta, .9)


# ---------- el cuerpo ----------
def faldon(m, a0, a1, c0, c1, reg, tono, hundir=None, u=1.0, grueso=.018, faltan=.02, suelto=1.0):
    """Un paño de techo, del alero a0-a1 a la cumbrera c0-c1: de tablillas ("tejado"), de "paja" o de "tablas"."""
    if reg == "tejado":
        m.tejado(a0, a1, c0, c1, tono, hundir, u=u, grueso=grueso, faltan=faltan, suelto=suelto)
    elif reg == "paja":
        m.faldon_paja(a0, a1, c0, c1, tono, hundir, u=u, esp=.05)
    else:
        O.techo_tablas(m, a0, a1, c0, c1, .098, None, tono, .024, .8, .02, hundir)


def techo_dos_aguas(m, u0, u1, v0, v1, za, zc, reg, tono, vuelo=.075, hund=.030, remate=.8, sem=1.0):
    """Dos faldones con la cumbrera de oeste a este, muy empinados, con sus tapas."""
    vm = (v0 + v1) / 2
    p = (zc - za) / (v1 - vm)
    a, b, ze = u0 - vuelo, u1 + vuelo, za - p * vuelo * .7
    L = b - a
    baja = lambda q: -hund * math.sin(math.pi * min(1, max(0, (q.x - a) / L))) + .010 * ruido(q, 3.0, sem)
    e = vuelo * .7
    faldon(m, (a, v0 - e, ze), (b, v0 - e, ze), (a, vm, zc), (b, vm, zc), reg, tono, baja, sem * 1.7, suelto=1.2)
    faldon(m, (b, v1 + e, ze), (a, v1 + e, ze), (b, vm, zc), (a, vm, zc), reg, tono, baja, sem * 2.9, suelto=1.2)
    for x in (a + .004, b - .004):                 # las tapas de los costados
        for s, y in ((-1, v0 - e), (1, v1 + e)):
            m.viga((x, y, ze - .012), (x, vm, zc - .004), .022, .050, tono=.70, bisel=.12, caps=False)
    q = 3
    for i in range(q):                             # la cumbrera sigue la panza
        c, d = V((a - .015 + (L + .03) * i / q, vm, zc)), V((a - .015 + (L + .03) * (i + 1) / q, vm, zc))
        O.cumbrera_tablas(m, c + ARRIBA * baja(c), d + ARRIBA * baja(d), .036, remate)


def pared(m, o, d, L, z0, z1, reg="tabla", tono=VIEJA, ancho=.082, fondo=True):
    """Un paño del cuerpo: de tablas sueltas o, con otra franja (mampo, sillar, revoque, ladrillo), un muro liso de ese material."""
    if reg == "tabla":
        O.pared_tablas(m, o, d, L, z0, z1, ancho=ancho, tono=tono, fondo=fondo)
    else:
        m.muro(o + ARRIBA * z0, d, L, z1 - z0, reg, tono=terna(tono))


@en_el_cuerpo
def zocalo(m, reg="roca", tono=ZOCALO):
    """Donde apoya el cuerpo: bloques grandes y desparejos."""
    for o, d, L in O.lados(2 * AN, V1 - V0, 0, (V0 + V1) / 2)[:2]:
        n, x = d.cross(ARRIBA), 0.0
        while x < L - .02:
            w = m.r.uniform(.16, .32)
            w = L - x if L - x - w < .12 else w
            al = m.r.uniform(.12, .19)
            m.bloque(o + d * (x + w / 2) + n * .010 + ARRIBA * (al / 2 - .02), (w * .97, .12, al + .04), reg, .018, math.atan2(d.y, d.x), jit=.012, tono=por(tono, m.r.uniform(.82, 1.2)), sin=("z-", "y+"))
            x += w


@en_el_cuerpo
def nave(m, reg="tabla", tono=VIEJA, chapas=.95, tablas=.082):
    """La planta baja: tablas ahumadas, con chapas clavadas donde el fuego la quemó."""
    y = (V0 + V1) / 2
    for k, (o, d, L) in enumerate(O.lados(2 * AN, V1 - V0, 0, y)):
        n = d.cross(ARRIBA)
        pared(m, o, d, L, .10, ZN + (-.035 if k == 0 else .16), reg, tono, tablas * (2.2 if k in (2, 3) else 1))
        if k == 0:
            for x, w, z, al in ((.885, .30, .335, .34), (1.02, .27, .655, .24), (.70, .20, .66, .20)):
                O.chapa(m, o + d * x + n * .016 + ARRIBA * z, d, ARRIBA, n, w, al, .012, chapas * m.r.uniform(.85, 1.1))
                m.mancha(o + d * x + n * .02 + ARRIBA * (z - al / 2), "oxido", w, .2, .7)
            O.travesano(m, o, d, .60, L, ZN - .045, .05, .034)
    for s in (-1, 1):
        O.poste(m, V((s * AN, V0 - .005, .06)), V((s * AN, V0 - .005, ZN - .05)), .034, n=6, segs=1, tono=.8)


@en_el_cuerpo
def techo_nave(m, reg="tejado", tono=PIZARRA):
    """El faldón del frente, de una caída, y los dos chicos de los costados del piso alto."""
    baja = lambda q: -.020 * math.sin(math.pi * min(1, max(0, (q.x + .7) / 1.4))) + .012 * ruido(q, 3.0, 4)
    a, z1 = AN + .075, 1.09
    faldon(m, (-a, V0 - .10, ZN - .035), (a, V0 - .10, ZN - .035), (-a, W0 + .03, z1), (a, W0 + .03, z1), reg, tono, baja, 3.1, suelto=1.2)
    for x in (-a, a):
        m.viga((x, V0 - .105, ZN - .048), (x, W0 + .03, z1 - .012), .022, .048, tono=.7, bisel=.12)
    m.viga((-a, V0 - .085, ZN - .062), (a, V0 - .085, ZN - .062), .030, .036, tono=.7, bisel=0, caps=False)
    m.viga((-a, W0 - .010, z1 + .002), (a, W0 - .010, z1 + .002), .036, .030, tono=.75, bisel=.15)
    for s in (-1, 1):
        b = [(s * a, W0 + .02, 1.00), (s * a, V1 + .04, 1.00), (s * (AN2 - .01), W0 + .02, z1 + .01), (s * (AN2 - .01), V1 + .04, z1 + .01)]
        b = b if s > 0 else [b[1], b[0], b[3], b[2]]
        faldon(m, *b, reg, tono, None, 1.1 + s, faltan=.0)


@en_el_cuerpo
def piso_alto(m, reg="tabla", tono=VIEJA, chapas=.95, tablas=.082):
    """El piso alto y sus dos hastiales. El del este, que es el que se ve, lleva una chapa y la casita de la roldana."""
    L = 2 * AN2
    pend = (ZR - ZW) / ((W1 - W0) / 2)
    for k, (o, d, l) in enumerate(O.lados(L, W1 - W0, 0, (W0 + W1) / 2)):
        n = d.cross(ARRIBA)
        pared(m, o, d, l, 1.00, ZW + (.01 if k in (1, 3) else -.075), reg, tono, tablas * (2.4 if k == 2 else 1))
        if k in (1, 3):
            hastial(m, o, d, l, ZW, pend, tono, reg)
            O.travesano(m, o, d, -.01, l + .01, ZW, .046, .026, tono=.72)
    for s in (-1, 1):
        O.poste(m, V((s * AN2, W0 - .004, 1.02)), V((s * AN2, W0 - .004, ZW - .06)), .030, n=6, segs=1, tono=.8)


@pieza
def hastial(m, o, d, L, z0, pend, tono, reg="tabla"):
    """El triángulo de arriba: de tablas de pie o, con otra franja, de un solo paño."""
    if reg != "tabla":
        m.muro(o + ARRIBA * (z0 - .01), d, L, pend * L / 2 + .01, reg, tono=terna(tono), corte=lambda x: .01 + pend * min(x, L - x))
        return
    n, H, q = d.cross(ARRIBA), pend * L / 2, 5 if malla.BAJO else 7
    for i in range(q):
        x0, x1 = L * i / q, L * (i + 1) / q - .003
        z = [(x0, -.01), (x1, -.01), (x1, pend * min(x1, L - x1))] + ([(L / 2, H)] if x0 < L / 2 < x1 else []) + [(x0, pend * min(x0, L - x0))]
        fila, t = m.r.randrange(10), por(tono, m.r.uniform(.82, 1.16))
        m.cara([o + d * a + ARRIBA * (z0 + b) + n * .012 for a, b in z], [uvr("tabla", .3 + b, .004 + fila * 22 / PX + (a - x0) / (x1 - x0) * .040) for a, b in z], n, t)


@en_el_cuerpo
def ventana_larga(m, tono=.80, x=1.0, marco=.95, hojas=3):
    """La ventana del piso alto: un hueco corrido con postigos del reino, entre postes claros."""
    o, d, n = V((0, W0 - .012, 0)), V((1, 0, 0)), V((0, -1, 0))
    a, b, z0, z1 = -.37, .23, 1.140, 1.395
    p = lambda u, z, e=0.0: o + d * u + ARRIBA * z + n * e
    m.cara([p(a, z0, .006), p(b, z0, .006), p(b, z1, .006), p(a, z1, .006)], [uvr("hueco", .1, .05)] * 4, n)
    paso = (b - a) / hojas
    for i in range(hojas):                         # cada postigo, dos tablas pintadas; entre uno y otro se ve lo negro
        c = a + paso * (i + .5)
        for s in (-1, 1):
            m.viga(p(c + s * .031, z0 + .006, .022), p(c + s * .031, z1 - .006, .022), .060, .020, arriba=n, reg="tabla", bisel=.1, tono=tono * m.r.uniform(.92, 1.08), x=x, oculta=-n)
    for i in range(hojas + 1):
        m.viga(p(a + paso * i, z0 - .02, .018), p(a + paso * i, z1 + .02, .018), .024, .026, arriba=n, tono=marco * .75, bisel=0, caps=False)
    for z in (z0 - .016, z1 + .016):
        m.viga(p(a - .04, z, .030), p(b + .04, z, .030), .040, .036, tono=marco, bisel=.15)
    m.mancha(p((a + b) / 2, z0 - .03, .01), "chorro", .25, .12, .7)


@en_el_cuerpo
def techo_alto(m, reg="tejado", tono=PIZARRA):
    techo_dos_aguas(m, -AN2, AN2, W0, W1, ZW, ZR, reg, tono, sem=1.3)


@en_el_cuerpo
def casita_este(m, reg="tabla", tono=VIEJA, techo=(1.35, 1.28, 1.18), reg_techo="tejado"):
    """La casita del hastial este, con su techo claro: por ahí se suben las piezas."""
    y0, y1, x0, x1, z0, z1 = .05, .29, AN2 - .01, AN2 + .16, 1.10, 1.46
    for o, d, L in ((V((x0, y0, 0)), V((1, 0, 0)), x1 - x0), (V((x1, y0, 0)), V((0, 1, 0)), y1 - y0), (V((x1, y1, 0)), V((-1, 0, 0)), x1 - x0)):
        pared(m, o, d, L, z0, z1, reg, tono, .075, False)
    m.cara([V((x1 + .013, y0 + .05, z0 + .08)), V((x1 + .013, y1 - .05, z0 + .08)), V((x1 + .013, y1 - .05, z1 - .06)), V((x1 + .013, y0 + .05, z1 - .06))], [uvr("hueco", .1, .05)] * 4, V((1, 0, 0)))
    faldon(m, (x1 + .06, y0 - .05, z1 - .02), (x1 + .06, y1 + .05, z1 - .02), (x0, y0 - .05, z1 + .17), (x0, y1 + .05, z1 + .17), reg_techo, techo, None, 5.3, .016, 0)


@en_el_cuerpo
def casilla(m, reg="tabla", tono=(.78, .74, .72), chapas=1.1, techo=PIZARRA, reg_techo="tejado"):
    """La casilla de la cumbrera, de donde salen los cuernos: tablas viejas forradas de chapa."""
    pend = (ZCR - ZC) / ((C1 - C0) / 2)
    vm = (W0 + W1) / 2
    z0 = ZR - (vm - C0) * (ZR - ZW) / (vm - W0) - .06
    for k, (o, d, l) in enumerate(O.lados(2 * CA, C1 - C0, CU, (C0 + C1) / 2)):
        n = d.cross(ARRIBA)
        pared(m, o, d, l, z0, ZC + (.01 if k in (1, 3) else -.050), reg, tono, .075 if k < 2 else .14)
        if k in (1, 3):
            hastial(m, o, d, l, ZC, pend, tono, reg)
        if k < 2:
            O.chapa(m, o + d * (l / 2) + n * .014 + ARRIBA * (ZC - .20 if k == 0 else ZC - .13), d, ARRIBA, n, l * .74, .28 if k == 0 else .26, .012, chapas)
            m.mancha(o + d * (l / 2) + n * .02 + ARRIBA * (ZC - .30), "oxido", .18, .25, .8)
    for s in (-1, 1):
        O.poste(m, V((CU + s * CA, C0 - .004, z0)), V((CU + s * CA, C0 - .004, ZC - .05)), .024, n=6, segs=1, tono=.85)
    techo_dos_aguas(m, CU - CA, CU + CA, C0, C1, ZC, ZCR, reg_techo, techo, vuelo=.060, hund=.012, sem=2.2)


# ---------- los cuernos ----------
@pieza
def rama(m, pts, radios, x, reg="viga", tono=1.1, n=9, retorcido=.16):
    """Un cuerno: un solo tubo que se afina y se retuerce, por los puntos dados."""
    n = 5 if malla.BAJO else n
    u0, L, al, lat = m.r.uniform(0, 3), 0.0, .19, V((0, 1, 0))
    ant = None
    for j, (p, r) in enumerate(zip(pts, radios)):
        t = (pts[min(j + 1, len(pts) - 1)] - pts[max(j - 1, 0)]).normalized()
        a = (lat - t * lat.dot(t)).normalized()
        b = t.cross(a)
        L += (p - pts[j - 1]).length if j else 0
        fila = []
        for i in range(n + 1):
            an = 2 * math.pi * i / n
            q = a * math.cos(an) + b * math.sin(an)
            k = 1 + retorcido * math.cos(3 * an + L * 14)
            fila.append(m.vert(p + q * (r * k), q, uvr(reg, u0 + L, .01 + (al - .02) * i / n), (tono * (.72 + .4 * (k - .84)),) * 3 if not malla.BAJO else (tono,) * 3, x))
        for i in range(n if ant else 0):
            m.tri(ant[i], ant[i + 1], fila[i + 1])
            m.tri(ant[i], fila[i + 1], fila[i])
        ant = fila


@en_el_cuerpo
def cuernos(m, tono=.92, x=1.0, grueso=1.0, reg="viga"):
    """Lo que no tiene nadie más: dos cuernos retorcidos y ramificados, como de ciervo o de dragón, que se abren desde las puntas de la cumbrera."""
    y = (C0 + C1) / 2
    for s in (-1, 1):
        o = V((CU + s * (CA - .01), y, ZCR - .05))
        p = lambda a, b, c=0.0: o + V((s * a, c, b)) * 1.08
        alto = 1.0 if s < 0 else .94                # no son iguales
        tronco = [(0, 0, 0), (.08, .06, -.01), (.16, .15, -.02), (.205, .27, -.02), (.235, .38, -.01), (.305, .47, .01), (.355, .56, .02), (.350, .66, .02)]
        g = [.066, .064, .060, .054, .046, .038, .026, .007]
        rama(m, [p(a, b * alto, c) for a, b, c in tronco], [r * grueso for r in g], x, reg, tono)
        rama(m, [p(.10, .07 * alto, -.01), p(.205, .065 * alto, -.05), p(.285, .115 * alto, -.07), p(.310, .185 * alto, -.07)], [r * grueso for r in (.044, .038, .028, .006)], x, reg, tono)
        rama(m, [p(.215, .30 * alto, -.02), p(.150, .39 * alto, .0), p(.125, .50 * alto, .01)], [r * grueso for r in (.038, .028, .006)], x, reg, tono)
        rama(m, [p(.29, .45 * alto, .0), p(.375, .455 * alto, -.02), p(.430, .52 * alto, -.02)], [r * grueso for r in (.032, .024, .006)], x, reg, tono)
        m.torno(o + V((s * .02, 0, .0)), [(.088, 0), (.092, .02), (.074, .055), (.056, .062)], 10, "hierro", .9)


# ---------- el portón y su porche ----------
@en_el_cuerpo
def porche(m, reg="tablas", tono=(1.98, 1.86, 1.72), madera=.78, costados=VIEJA, grueso=.026):
    """El techito a dos aguas de tablones claros, adelantado, sobre cuatro postes: lo que dice dónde está la puerta."""
    y0, y1 = P0 - .08, V0 + .10
    p = (ZPR - ZP) / PA
    al, atras = .075, y1 + .10
    for s in (-1, 1):                              # el alero, de atrás hacia adelante del lado oeste y al revés del este: así miran las dos para arriba
        a = [V((PU + s * (PA + al), y, ZP - p * al)) for y in ((y1, y0) if s < 0 else (y0, y1))]
        c = [V((PU, y, ZPR)) for y in ((atras, y0) if s < 0 else (y0, atras))]
        if reg == "tablas":
            O.techo_tablas(m, a[0], a[1], c[0], c[1], .098, None, tono, grueso, .7, .02, listones=(.10, .80))
        else:
            faldon(m, a[0], a[1], c[0], c[1], reg, tono, u=2.0 + s)
    O.cumbrera_tablas(m, V((PU, y0 - .02, ZPR + .022)), V((PU, atras, ZPR + .022)), .042, 1.35)
    for s in (-1, 1):
        x = PU + s * PA
        O.poste(m, V((x, P0, -.02)), V((x, P0, ZP - .045)), .038, n=6, segs=1, tono=madera)
        m.viga((x - s * .012, P0 - .05, ZP - .045), (x - s * .012, V0, ZP - .045), .044, .052, tono=madera, bisel=.15)
        m.viga((x + s * .05, P0 - .062, ZP - .125), (PU - s * .01, P0 - .062, ZPR - .085), .030, .060, tono=madera * 1.25, bisel=.15, caps=False)      # los tirantes del frente
        o, d = (V((x, V0, 0)), V((0, -1, 0))) if s < 0 else (V((x, P0, 0)), V((0, 1, 0)))
        O.pared_tablas(m, o, d, V0 - P0, .02, ZP - .03, ancho=.080, tono=costados, fondo=False)
    m.viga((PU - PA + .005, P0 - .012, ZP - .035), (PU + PA - .005, P0 - .012, ZP - .035), .050, .060, tono=madera, bisel=.15)
    hastial(m, V((PU - PA, P0 - .004, 0)), V((1, 0, 0)), 2 * PA, ZP - .02, p, por(costados, .85))
    m.viga((PU, P0 - .03, ZP), (PU, P0 - .03, ZPR - .04), .036, .030, arriba=(0, -1, 0), tono=madera, bisel=0, caps=False)


@en_el_cuerpo
def porton(m, tono=ROJIZA, faja=1.15, abierta=.10):
    """El portón de granero, para máquinas y no para personas: tablas rojizas y ahumadas y una faja lisa de hierro."""
    n = V((0, -1, 0))
    a, b = V((PU - PA + .035, P0 + .02, 0)), V((PU + PA - .035, P0 + .02, 0))
    O.hojas_porton(m, a, b, n, ZP - .045, ZP - .040, 0, abierta, tono, None, (.40, .135))


# ---------- lo que se usa ----------
@pieza
def carbonera(m, x=.20, y=-1.02):
    """El montón de carbón de los hornos, entre el porche y la torre sur, con su pala."""
    for i in range(16 if not malla.BAJO else 7):
        a, q = i * 2.4, .036 * math.sqrt(i)
        m.roca(V((x + q * math.cos(a) * 1.2, y + q * math.sin(a) * .8, .105 - .024 * math.sqrt(i))), m.r.uniform(.050, .075) * (1.35 if malla.BAJO else 1), .75, m.r.uniform(.14, .26))


@pieza
def rueda_maciza(m, c, eje, r, grueso=.045, tono=(.95, .84, .72)):
    """Una rueda de máquina de guerra: tablones cortados en redondo, dos listones, el cubo y el aro de hierro."""
    eje = eje.normalized()
    a = (ARRIBA - eje * eje.z).normalized()
    b = eje.cross(a)
    R = Matrix((a, b, eje)).transposed()
    n, h = 10 if malla.BAJO else 18, grueso / 2
    p = lambda i, k, e: c + (a * math.cos(2 * math.pi * i / n) + b * math.sin(2 * math.pi * i / n)) * (r * k) + eje * e
    for s in (1, -1):
        m.cara([p(i, .97, s * h * .8) for i in range(n)], [uvr("tablon", .4 + r * math.cos(2 * math.pi * i / n), .285 + r * math.sin(2 * math.pi * i / n)) for i in range(n)], eje * s, tono)
    m.torno(c, [(r * .95, -h), (r * 1.03, -h * .9), (r * 1.03, h * .9), (r * .95, h)], 18, "hierro", 1.1, giro=R)
    for s in (-.5, .5):
        m.viga(c + b * (s * r) - a * (r * .78) + eje * (h + .004), c + b * (s * r) + a * (r * .78) + eje * (h + .004), .045, .022, arriba=eje, tono=.95, bisel=.15)
    m.torno(c + eje * h * .5, [(r * .30, 0), (r * .28, .035), (r * .12, .042), (.0005, .042)], 8, "hierro", 1.0, giro=R)


@pieza
def ruedas(m, x=1.10, y=-.60):
    """Dos ruedas de máquina apoyadas contra la torre del este, y las vigas de la próxima."""
    for dx, dy, r, a in ((0, 0, .155, .30), (.10, -.10, .140, .62)):
        rueda_maciza(m, V((x + dx, y + dy, r * .97)), V((math.sin(a), -math.cos(a), .30)), r)
    for i, (dx, dy, l, a) in enumerate(((-.16, -.20, .46, .30), (-.10, -.27, .40, .42), (-.13, -.235, .36, .22))):
        d = V((math.cos(a), math.sin(a), 0))
        o = V((x + dx, y + dy, .025 + (.045 if i == 2 else 0)))
        m.viga(o - d * l / 2, o + d * l / 2, .050, .045, tono=m.r.uniform(1.0, 1.3), bisel=.15)


@pieza
def al_pie(m):
    """Piedras sueltas y matas a manchones, donde el edificio toca la tierra."""
    for x, y, k in ((-1.24, -.36, 3), (-1.10, .28, 2), (-.32, -1.12, 2), (.62, -1.06, 3), (1.27, -.10, 3), (.93, -.72, 2)):
        for _ in range(k):
            r = m.r.uniform(.025, .050)
            m.roca((x + m.r.uniform(-.09, .09), y + m.r.uniform(-.07, .07), r * .1), r, .7, m.r.uniform(.5, .8))
        for _ in range(k):
            ob.yuyo(m, (x + m.r.uniform(-.11, .11), y + m.r.uniform(-.08, .08), 0), m.r.uniform(.05, .11), 5)


@pieza
def taller_al_frente(m):
    """Lo que se está usando: toneles y un cajón junto a la torre del oeste, y el yunque al lado del carbón."""
    ob.barril(m, (-.93, -.70, 0), .072, .165)
    ob.barril(m, (-1.09, -.62, 0), .066, .150)
    ob.cajon(m, (-.87, -.90, 0), .150, .115, .45, True)
    x, y = .02, -1.24
    m.tubo(V((x, y, -.02)), V((x, y, .105)), .060, .054, 9, tono=.85)
    B = Matrix.Rotation(.35, 4, 'Z')
    d = B.to_3x3() @ V((1, 0, 0))
    m.bloque((x, y, .125), (.075, .050, .040), "hierro", .006, .35, tono=.75, sin=("z-",))
    m.bloque((x, y, .165), (.170, .062, .042), "hierro", .008, .35, tono=1.1)
    m.tubo(V((x, y, .166)) + d * .08, V((x, y, .172)) + d * .155, .024, .006, 8, reg="hierro", tono=1.1, caps=(False, False))


def armar(estilo=None):
    e = lambda q: (estilo or {}).get(q, {})
    m = Malla(1240)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    for cual in TORRES:
        pie_de_torre(m, cual, **e("pie"))
        jaula(m, cual, **e("jaula"))
        polleras(m, cual, **e("polleras"))
        anillo(m, cual, **e("anillo"))
        cucurucho(m, cual, **e("cucurucho")); van("torre " + cual)
    zocalo(m, **e("zocalo"))
    nave(m, **e("muros"))
    piso_alto(m, **e("muros")); van("muros")
    techo_nave(m, **e("techos"))
    techo_alto(m, **e("techos")); van("techos")
    ventana_larga(m, **e("ventana"))
    casita_este(m, **e("casita")); van("ventana y casita")
    casilla(m, **e("casilla")); van("casilla")
    cuernos(m, **e("cuernos")); van("cuernos")
    porche(m, **e("porche"))
    porton(m, **e("porton")); van("porche y portón")
    carbonera(m)
    ruedas(m)
    taller_al_frente(m)
    al_pie(m); van("afuera")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 4, .012)
    for cual, (x, y, r, h) in TORRES.items():
        LUGARES[f"Fuego_{cual}"] = BASE @ V((x, y, .15)) - V((0, r * .45, 0))      # corrido hacia la cámara: que se vea por entre los barrotes
        LUGARES[f"Luz_{cual}" if h < 2.5 else f"Humo_{cual}"] = BASE @ V((x, y, .40 if h < 2.5 else h))      # dos luces, en las de adelante; el humo, atrás
    return {"guerra": m}


if __name__ == "__main__":
    import guerra_obra
    taller.sacar("guerra", armar, (1024, 1024), 4, salida=taller.COMUNES, obras=taller.con_obra({"guerra": guerra_obra}, sys.modules[__name__], O, ob))
    taller.anotar("edificios/edificio8.tscn", LUGARES)
