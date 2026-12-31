"""La sede del poder zulú, de 4x4 casilleros: el caserío sagrado donde se le reza a uNkulunkulu, el viejo de los viejos, el que salió del cañaveral.

Manda el dibujo del mapa (BASE ZULU de I_FIRM.RES): una muralla de piedra gris con forma de riñón y la entrada al sudoeste, entre dos jambas claras; adentro,
la choza de colmena dorada, enorme, con la punta del color del reino, y otras dos chicas; dos torres de barro con su collar del reino, y dos escudos de cuero
gigantes contra el muro. De la lámina salen la piedra apilada en seco, las costillas de madera, el collar de duelas, la punta de terrones de las torres y los
escudos más altos que el muro. Con su fuerte no se confunde: acá no hay troncos de punta, ni mirador, ni armas, ni corral: todo es piedra gris y paja dorada.
Lo del dios: el cañaveral del que nació, brotando de la piedra partida; las raíces como víboras con sus bulbos de luz, que en su lámina lo rodean, trepan por las
torres; y adelante, el altar con las hierbas que se queman, la cerveza de los antepasados y los cráneos de las vacas ofrecidas.
Medidas en casilleros, x al este, y al norte, Z arriba. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import fuerte as F  # noqa: E402
import malla  # noqa: E402
import partes as Z  # noqa: E402
import taller  # noqa: E402
from malla import ARRIBA, Malla, V, alto_reg, pieza, por, ruido, uvr  # noqa: E402

G = math.radians
dir_ = F.dir_
# el eje del muro, desde la jamba de la derecha y todo alrededor hasta la de la izquierda: (este, norte)
RUTA = [(-.04, -1.14), (.02, -1.42), (.26, -1.68), (.72, -1.79), (1.22, -1.66), (1.60, -1.26), (1.83, -.66), (1.86, .06), (1.72, .76), (1.32, 1.28), (.70, 1.54), (-.05, 1.55), (-.80, 1.36), (-1.42, .98), (-1.80, .38),
        (-1.86, -.30), (-1.70, -.82), (-1.32, -1.06), (-.98, -1.12), (-.68, -1.13)]
GR, ALTO = .24, .62                     # espesor y alto del muro
GRANDE, OESTE, SUR = (.48, .22), (-1.08, -.10), (.72, -1.12)
TORRES = [((-.76, .74), .185, 2.62, .60), ((1.44, -.50), .195, 2.20, .58)]      # dónde, radio, alto y a qué parte del alto empieza el collar
GRIS = (.61, .61, .625)
DORADA = (1.30, .98, .58)               # la paja: más dorada que la de las casas, como en el dibujo
f_grande = lambda: Z.Forma(.90, 1.80, 2.0, .80, (*GRANDE, 0), 12, .022, 31.0)
f_oeste = lambda: Z.Forma(.50, 1.04, 2.0, .70, (*OESTE, 0), 9, .016, 32.0)
f_sur = lambda: Z.Forma(.46, .96, 2.0, .70, (*SUR, 0), 9, .016, 33.0)


# ---------- la muralla ----------
def _eje(paso=.10):
    """El eje del muro, parejo: [punto], [afuera]."""
    q = [V((p[0] * .975, p[1] * .985, 0)) for p in RUTA]
    q = [q[0] * 2 - q[1]] + q + [q[-1] * 2 - q[-2]]
    r = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        n = max(1, round((c - b).length / paso))
        r += [.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in (k / n for k in range(n))]
    r.append(q[-2])
    nor = []
    for i in range(len(r)):
        t = (r[min(i + 1, len(r) - 1)] - r[max(i - 1, 0)]).normalized()
        nor.append(t.cross(ARRIBA))
    return r, nor


def alto_muro(f):
    """Más alto atrás; lo apilaron a ojo."""
    return ALTO + .10 * math.sin(math.pi * f) ** 2 + .045 * ruido((f * 13, 0, 0), 1, 4)


def _gris(f, z):
    k = ruido((f * 17, z * 2, 0), 1.0, 8)
    return por(GRIS, 1 + .16 * k + .12 * z) if k < .42 else por((.74, .70, .66), 1.0)


@pieza
def muralla(m):
    """Piedra seca: dos caras de lajas grises, y arriba las que las atan, cruzadas."""
    c, n = _eje()
    m.muro_piedra([p + q * GR / 2 for p, q in zip(c, n)], n, alto_muro, 5, (.17, .42), .045, .050, _gris, tosca=.95, partir=.30)
    return c, n


@pieza
def cara_de_adentro(m, c, n):
    dentro = [p - q * GR / 2 for p, q in zip(c, n)][::-1]
    m.muro_piedra(dentro, [-q for q in n][::-1], lambda f: alto_muro(1 - f), 3 if malla.BAJO else 4, (.22, .50), .035, .040, lambda f, z: por(_gris(1 - f, z), .92), tosca=.9, partir=.10)


@pieza
def losas(m, c, n):
    """Las de arriba, de lado a lado: es lo más claro del muro."""
    L = [0.0]
    for a, b in zip(c, c[1:]):
        L.append(L[-1] + (b - a).length)
    T, s = L[-1], .10
    while s < T - .06:
        w = m.r.uniform(.16, .30) * (1.25 if malla.BAJO else 1)
        k = next(i for i in range(len(L) - 1) if L[i + 1] >= min(s + w / 2, T - .001))
        f = (min(s + w / 2, T) - L[k]) / (L[k + 1] - L[k])
        p, nn = c[k].lerp(c[k + 1], f), n[k].lerp(n[k + 1], f).normalized()
        d = ARRIBA.cross(nn)
        z = alto_muro((s + w / 2) / T)
        tira = (ARRIBA + nn * m.r.uniform(-.08, .08) + d * m.r.uniform(-.06, .06)).normalized()
        a = (d - tira * d.dot(tira)).normalized()
        m.laja(p + nn * m.r.uniform(-.02, .03) + ARRIBA * (z + .002), a, tira.cross(a), tira, w - .010, GR + m.r.uniform(.03, .10), .034, por(_gris(s / T, 1), m.r.uniform(1.02, 1.28)), 1.0)
        s += w
    for i in range(0 if malla.BAJO else 15):                # las chicas que calzan
        k = m.r.randrange(3, len(c) - 3)
        m.roca(c[k] + n[k] * m.r.uniform(-.09, .09) + ARRIBA * (alto_muro(L[k] / T) + .035), m.r.uniform(.028, .05), .7, m.r.uniform(.62, .95))


@pieza
def jambas(m):
    """Las dos piedras paradas de la entrada, claras, clavadas en la punta de cada brazo del muro."""
    for (x, y), g, h in ((RUTA[0], .25, .84), (RUTA[-1], -.04, .80)):
        s = 1 if x < -.4 else -1
        m.bloque((x + s * .02, y, h / 2 - .02), (.155, GR + .10, h + .04), "sillar", .030, g, (.02, -.03 * s), tono=(1.30, 1.28, 1.22), sin=("z-",), jit=.016)
        m.bloque((x + s * .02, y - .01, h + .035), (.20, GR + .14, .070), "sillar", .022, g + .06, (.0, .05 * s), tono=(1.16, 1.13, 1.06), jit=.012)
        m.torno((x + s * .02, y - .01, h + .06), [(.042, 0), (.070, .030), (.080, .070), (.068, .072), (.050, .050), (.001, .045)], 11, "olla", 1.5)      # un cuenco de grasa que arde
        m.mancha((x, y - .16, h), "chorro", .10, .5, .8)
        m.mancha((x, y, h + .14), "hollin", .12, 0, .6)


# ---------- el piso ----------
@pieza
def piso(m, c, n):
    """Tierra de hormiguero, apisonada y barrida."""
    b = [p - q * .10 + ARRIBA * .004 for p, q in zip(c, n)][::3]
    o, k = V((.05, 0, .024)), 4 if malla.BAJO else 7
    al = alto_reg("barro") - .03

    def f(i, j):
        p = o.lerp(b[i % len(b)], (j / k) ** .8)
        q = (p.y + 3) / al % 2
        return p, uvr("barro", 1.5 + p.x, .015 + al * (q if q <= 1 else 2 - q)), por((.92, .78, .62), 1 + .16 * ruido(p, 2, 3))
    m.grilla(f, len(b), k, hacia=ARRIBA)


# ---------- las chozas ----------
@pieza
def aros(m, Fo, ss, r=.012):
    """Los aros de vara que cruzan las costillas por afuera."""
    n = Fo.costillas * (2 if malla.BAJO else 4)
    for s in ss:
        k = 2 if malla.BAJO else 3

        def f(i, j):
            a, b = math.pi / 2 + 2 * math.pi * i / n, math.pi * j / k
            return Fo.sobre(a, s + (math.cos(b) * r) / Fo.largo, .034 + r * math.sin(b)), uvr("viga", (.3 + .1 * i) % 4, .01 + .03 * j / k), por(Z.PALO_OSCURO, .65 + .5 * math.sin(b))
        m.grilla(f, n, k, hacia=Fo.hacia)


@pieza
def espiga(m, Fo, e=1.0):
    """La punta de la choza grande: hierba teñida del color del reino, apretada con vueltas de soga."""
    p = Fo.sobre(0, 0, 0, True)
    reg = F.CORDONES()
    m.torno(p, [(.185 * e, -.095 * e), (.160 * e, -.010 * e), (.100 * e, .050 * e), (.074 * e, .080 * e), (.098 * e, .115 * e), (.076 * e, .170 * e), (.044 * e, .270 * e), (.001, .440 * e)], 14, reg, (1.32, 1.32, 1.32), x=1.0 if reg == "manto" else None)
    m.torno(p, [(.080 * e, .070 * e), (.104 * e, .084 * e), (.080 * e, .100 * e)], 12, "cuerda", (.72, .54, .38))


@pieza
def choza_grande(m):
    """De la mitad para abajo; lo de arriba, que se quema, va aparte."""
    Fo = f_grande()
    Z.paja(m, Fo, 4 if malla.BAJO else 5, DORADA, (-1, -.5), .036, desde=.46, partes=3, mechas=.9)
    Z.varas(m, Fo, .026, Z.PALO_OSCURO, desde=.44, sale=.030, hollin=(-1, -.5))
    aros(m, Fo, (.60, .80), .013)
    Z.boca(m, Fo, .40, .50, a=G(-122), sale=.10, grueso=.085, marco=(.62, .44, .30), tono_puerta=(.66, .44, .34))


@pieza
def techo_sano(m):
    Fo = f_grande()
    Z.paja(m, Fo, 4 if malla.BAJO else 6, DORADA, (.02, .22), .036, hasta=.48, partes=3, mechas=.6)
    Z.varas(m, Fo, .026, Z.PALO_OSCURO, hasta=.48, sale=.030)
    aros(m, Fo, (.17, .38), .013)
    espiga(m, Fo)
    m.mancha(Fo.sobre(0, 0, .02, True), "hollin", .20, 0, .6)


def chicas(m):
    for Fo, a, k in ((f_oeste(), -128, 1), (f_sur(), -128, 2)):
        Z.paja(m, Fo, 5 if malla.BAJO else 6, por(DORADA, 1.06), (.03, .24), .030, partes=3, mechas=.6)
        Z.varas(m, Fo, .017, Z.PALO_OSCURO, sale=.026, hollin=(.03, .25))
        Z.nudo(m, Fo, "espiga", (.50, .38, .28))
        Z.boca(m, Fo, .24, .30, a=G(a), sale=.06, grueso=.055, marco=(.66, .48, .33), tono_puerta=(.70, .48, .38))


# ---------- las torres ----------
@pieza
def torre(m, c, r, h, z0):
    """El fuste de barro, áspero, hecho a mano por tandas; y arriba del collar, la punta de terrones, como un hormiguero."""
    (na, nz), sem = (10, 13) if malla.BAJO else (16, 25), m.r.uniform(0, 50)
    c = V((*c, 0))
    pf = [(0, 1.34), (.06, 1.14), (.25, 1.02), (z0, .94), (z0 + .16, .92), (z0 + .24, .86), (z0 + .32, .70), (.965, .40), (1.0, .02)]

    def radio(t):
        i = next(k for k in range(len(pf) - 1) if t <= pf[k + 1][0] + 1e-9)
        (a, p), (b, q) = pf[i], pf[i + 1]
        return r * (p + (q - p) * (t - a) / (b - a))

    def f(i, j):
        t = j / nz
        a = 2 * math.pi * i / na
        x, y, z = math.cos(a), math.sin(a), t * h
        k = .06 + .24 * Z.suave(z0 + .10, z0 + .22, t)
        tandas = .020 * math.sin(z * 24 + 2 * ruido((x, y, z), 1, sem)) * (t < z0)
        q = radio(t) * (1 + k * ruido((x * 2.2, y * 2.2, z * 6), 1.0, sem) + k * .9 * ruido((x * 5, y * 5, z * 11), 1.0, sem) + tandas)
        g = 1 + (.12 + k * .9) * ruido((x * 3, y * 3, z * 6), 1.0, sem + 4) + (.12 if t > z0 + .15 else 0)
        return c + V((q * x + .05 * r * math.sin(z * 2 + sem), q * y, z)), uvr("barro", 1 + a * r, .02 + .10 * abs(j % 10 - 5)), por((1.06, .98, .86), g)
    m.grilla(f, na, nz, hacia=lambda p: V((p[0] - c.x, p[1] - c.y, .02 if p[2] < h * .93 else .1)))
    for k in range(0 if malla.BAJO else 15):                # los terrones sueltos de la punta
        a, t = m.r.uniform(0, 6.28), m.r.uniform(z0 + .20, .95)
        m.roca(c + V((math.cos(a) * radio(t), math.sin(a) * radio(t), t * h)), m.r.uniform(.022, .045), .9, m.r.uniform(.95, 1.25), "barro")
    for k in range(5):
        a = m.r.uniform(-2.6, -.4)
        m.mancha(c + V((math.cos(a) * r, math.sin(a) * r, z0 * h)), "chorro", .08, .6, 1.0)


@pieza
def collar(m, c, r, h, z0):
    """El collar de duelas, abierto hacia arriba y pintado del color del reino, con dos vueltas de soga: lo que dice de quién es."""
    c = V((*c, h * z0))
    H, n = .47, 11 if malla.BAJO else 20
    ra, rb = r * 1.20, r * 1.56
    paso = 2 * math.pi / n
    for k in range(n):
        a = paso * k
        d, l = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        wa, wb = ra * paso * .49, rb * paso * .49
        z1 = H + (m.r.uniform(-.020, .025) if not malla.BAJO else 0)
        g = m.r.uniform(.88, 1.14)
        t = (1.14 if malla.BAJO else 1.26 * g,) * 3
        q = [c + d * ra - l * wa, c + d * ra + l * wa, c + d * rb + l * wb + ARRIBA * z1, c + d * rb - l * wb + ARRIBA * z1]
        reg, xx = ("manto", 1.0) if malla.BAJO else ("tabla", 1.0)
        u, v = m.r.uniform(.05, 2.2), .049 * m.r.randrange(9) + .004
        uv = [uvr(reg, u, v), uvr(reg, u, v + .040), uvr(reg, u + H, v + .040), uvr(reg, u + H, v)]
        if malla.BAJO:
            m.cara(q, uv, d, t, normales=[(d - l * .3).normalized(), (d + l * .3).normalized(), (d + l * .3).normalized(), (d - l * .3).normalized()], x=xx)
        else:                                               # combada: tres caras
            s = [q[0], q[0].lerp(q[1], .28) + d * .012, q[0].lerp(q[1], .72) + d * .012, q[1]]
            w = [q[3], q[3].lerp(q[2], .28) + d * .012, q[3].lerp(q[2], .72) + d * .012, q[2]]
            for i, ll in enumerate((-.8, 0, .8)):
                m.cara([s[i], s[i + 1], w[i + 1], w[i]], [uvr("manto", .2 + .02 * i + .02 * k, .05), uvr("manto", .22 + .02 * i + .02 * k, .05), uvr("manto", .22 + .02 * i + .02 * k, .05 + H * .5), uvr("manto", .2 + .02 * i + .02 * k, .05 + H * .5)], d + l * ll,
                       por(t, (.78, 1.0, .78)[i]), x=xx)
        m.cara([q[3], q[2], q[2] - d * .035, q[3] - d * .035], [uvr("testa", *g_) for g_ in ((.1, .1), (.2, .1), (.2, .15), (.1, .15))], ARRIBA, (1.2, 1.1, 1.0))
        m.cara([q[3] - d * .035, q[2] - d * .035, c + d * r * .8 + l * wa + ARRIBA * (H - .10), c + d * r * .8 - l * wa + ARRIBA * (H - .10)], [uvr("hueco", .1, .05)] * 4, ARRIBA - d * .3, (1.2, 1.0, .9))
        m.cara([q[0], q[1], c + d * r * .8 + l * wa * .5, c + d * r * .8 - l * wa * .5], [uvr("hueco", .1, .05)] * 4, -ARRIBA, (1, .9, .8))
    for f in (.16, .80):
        rr = ra + (rb - ra) * f + .014
        m.torno(c + ARRIBA * H * f, [(rr - .012, -.022), (rr + .014, -.010), (rr + .016, .010), (rr - .010, .024)], 22, "cuerda", (.80, .60, .42))


# ---------- las raíces de uNkulunkulu ----------
def _curva(pts, n):
    q = [V(p) for p in pts]
    q = [q[0] * 2 - q[1]] + q + [q[-1] * 2 - q[-2]]
    r = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        r += [.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in (k / n for k in range(n))]
    return r + [q[-2]]


@pieza
def raiz(m, pts, r=.034, tono=(.46, .36, .38), bulbo=(1.5, .80, .95), n=5):
    """Una raíz como una víbora: se afina, se retuerce y termina en un bulbo a medio abrir."""
    c = _curva(pts, 2 if malla.BAJO else n)
    k = 4 if malla.BAJO else 7
    T = len(c) - 1
    tan = [(c[min(i + 1, T)] - c[max(i - 1, 0)]).normalized() for i in range(T + 1)]
    a = tan[0].orthogonal().normalized()
    marco = []
    for t in tan:
        a = (a - t * a.dot(t)).normalized()
        marco.append((a, t.cross(a)))
    u0 = m.r.uniform(0, 2)
    L = [0.0]
    for p, q in zip(c, c[1:]):
        L.append(L[-1] + (q - p).length)

    def f(i, j):
        x, y = marco[i]
        an = 2 * math.pi * j / k
        g = r * (1 - .62 * (i / T) ** 1.4) * (1 + .16 * math.sin(L[i] * 23 + an))
        return c[i] + (x * math.cos(an) + y * math.sin(an)) * g, uvr("viga", u0 + L[i], .01 + .10 * abs(2 * j / k - 1)), por(tono, .78 + .40 * max(0, (x * math.cos(an) + y * math.sin(an)).z) + .16 * math.sin(L[i] * 40))
    m.grilla(f, T, k, hacia=lambda p: V(p) - min(c, key=lambda q: (q - V(p)).length_squared))
    if bulbo:
        g = tan[-1].to_track_quat('Z', 'Y').to_matrix()
        m.torno(c[-1] - tan[-1] * .01, [(r * .4, 0), (r * .92, r * 1.0), (r * 1.02, r * 2.0), (r * .70, r * 3.8), (r * .34, r * 5.0), (.001, r * 6.2)], 7, "lienzo", bulbo, giro=g)
        if not malla.BAJO:
            for q in range(3):
                an = 2.1 * q
                d = g @ V((math.cos(an), math.sin(an), 1.3))
                m.tubo(c[-1] + tan[-1] * r * 1.4, c[-1] + tan[-1] * r * 1.4 + d.normalized() * r * 3.4, r * .34, .002, 5, "lienzo", (.44, .58, .36), caps=(False, False))


ROSA, LILA, VERDE = (1.05, .34, .48), (.52, .44, .98), (.44, .92, .46)      # apagados: son de verdad, no de fiesta


def trepadoras(m):
    """Dos por torre: salen del pie, dan la vuelta al fuste y se abren abajo del collar."""
    for (c, r, h, z0), fase, colores in ((TORRES[0], -2.6, (ROSA, VERDE)), (TORRES[1], -2.2, (LILA, ROSA))):
        for k in range(2):
            v, pts = 1.7 + .3 * k, []
            for i in range(13):
                f = i / 12
                a = fase + math.pi * k + 2 * math.pi * v * f * (1 if k == 0 else -1)
                q = r * (1.34 - .42 * min(1, f * 5)) + .034 + (.20 * (1 - f * 7) if f < .143 else 0) + (.13 if i == 12 else 0)
                pts.append((c[0] + math.cos(a) * q, c[1] + math.sin(a) * q, .02 + (h * z0 - .12) * f ** .9))
            raiz(m, pts, .036, bulbo=colores[k], n=3)


@pieza
def canaveral(m):
    """El uhlanga: el cañaveral partido del que salió el primero de los hombres, brotando de una piedra rajada, contra el muro de atrás."""
    c = V((-.18, 1.12, 0))
    for x, y, r, k in ((-.26, .06, .15, .62), (.20, -.05, .17, .56), (.02, .16, .13, .70), (-.02, -.17, .09, .66)):
        m.roca(c + V((x, y, .05)), r, .95, k)
    n = 16 if malla.BAJO else 40
    for i in range(n):
        s = -1 if i % 2 else 1                              # dos matas, abiertas al medio
        a, q = m.r.uniform(0, 6.28), m.r.uniform(0, .11)
        p = c + V((s * .085 + math.cos(a) * q * .8, math.sin(a) * q, .04))
        h = m.r.uniform(.85, 1.42)
        d = V((s * m.r.uniform(.05, .34), m.r.uniform(-.22, .10), 1)).normalized()
        t = m.r.choice(((.74, .92, .46), (.90, .98, .52), (1.10, 1.0, .62), (.58, .76, .40)))
        g = .011 * (1.7 if malla.BAJO else 1)
        m.tubo(p, p + d * h, g, g * .6, 5, "viga", por(t, m.r.uniform(1.1, 1.5)), caps=(False, False))
        for _ in range(1 if malla.BAJO else 2):             # las hojas
            f = m.r.uniform(.30, .95)
            o, b = p + d * h * f, m.r.uniform(0, 6.28)
            e = (V((math.cos(b), math.sin(b), m.r.uniform(.5, 1.3)))).normalized()
            lat = e.cross(ARRIBA).normalized() * (.026 if malla.BAJO else .016)
            l = m.r.uniform(.16, .30)
            q = [o - lat * .4, o + lat * .4, o + e * l * .5 + lat, o + e * l * .5 - lat]
            fin = o + e * l - ARRIBA * l * .35
            nn = lat.cross(e)
            for sg in (1, -1):
                m.cara(q, [uvr("hoja", *u) for u in ((.05, .05), (.05, .09), (.25, .10), (.25, .04))], nn * sg, por(t, 1.2), normales=[ARRIBA] * 4)
                m.cara([q[3], q[2], fin], [uvr("hoja", *u) for u in ((.25, .04), (.25, .10), (.5, .07))], nn * sg, por(t, 1.1), normales=[ARRIBA] * 3)
        if i % 3 == 0:                                      # el plumero
            m.torno(p + d * h * .97, [(.010, 0), (.026, .05), (.020, .12), (.001, .19)], 6, "hierba", (1.05, .84, .66), giro=d.to_track_quat('Z', 'Y').to_matrix())


# ---------- el altar y lo que se ofrece ----------
ALTAR = (-.42, -.58)


@pieza
def altar(m):
    """La piedra de los antepasados: un anillo de lajas con las hierbas que se queman (impepho), y las raíces que salen de abajo. Devuelve de dónde sale el humo."""
    c = V((*ALTAR, .02))
    n = 7 if malla.BAJO else 10
    for i in range(n):
        a = 2 * math.pi * i / n
        m.bloque(c + dir_(math.degrees(a)) * .150 + ARRIBA * .055, (.098, .075, .13 * m.r.uniform(.85, 1.15)), "piedra", .014, a + math.pi / 2, (m.r.uniform(-.1, .1), 0), tono=por((.86, .84, .82), m.r.uniform(.8, 1.1)), sin=("z-",), jit=.010)
    q = [c + dir_(360 * i / 10) * .135 + ARRIBA * .095 for i in range(10)]
    m.cara(q, [uvr("brasa", .19 + x.x - c.x, .12 + x.y - c.y) for x in q], ARRIBA, (1.2, 1.1, 1.0))
    for i in range(4 if malla.BAJO else 12):
        d = dir_(m.r.uniform(0, 360))
        m.tubo(c + d * .10 + ARRIBA * .11, c - d * m.r.uniform(.02, .10) + ARRIBA * m.r.uniform(.13, .18), .012, .008, 5, "hierba", por((.52, .56, .36), m.r.uniform(.6, 1.2)))
    for a, col in ((200, ROSA), (268, VERDE), (330, LILA)):
        d, l = dir_(a), dir_(a + 90)
        raiz(m, [c + d * .10, c + d * .19 + ARRIBA * .10, c + d * .25 + l * .06 + ARRIBA * .02, c + d * .30 + l * .10 + ARRIBA * .12, c + d * .25 + l * .13 + ARRIBA * .24], .022, bulbo=col)
    return c + ARRIBA * .16


@pieza
def ofrendas(m):
    """La cerveza, los canastos de grano, las esteras; y los cráneos de las vacas sobre el muro, a los lados de la entrada."""
    for x, y, r, t in ((-.72, -.72, .080, "imbiza"), (-.88, -.70, .058, "ukhamba"), (-.63, -.86, .052, "ukhamba"), (.10, -.98, .072, "imbiza")):
        Z.vasija(m, (x, y, .02), r, t, 1.0, t == "ukhamba" and x < -.8)
    for x, y, r in ((.22, -1.12, .070), (1.18, -1.00, .085), (1.25, .92, .095), (-1.35, .55, .085)):
        Z.cesto(m, (x, y, .02), r, 1.5)
    for x, y, z, g in ((-1.02, -1.20, .74, -8), (.10, -1.68, .74, -28)):
        n = V((math.sin(G(g)), -math.cos(G(g)), 0))
        F.craneo(m, V((x, y, z)), n + ARRIBA * .30, .145)
    for (x, y), g, w, l in (((-.30, -1.42), 12, .30, .20), ((-.52, -1.60), -20, .26, .18)):      # las lajas donde pisan todos
        m.laja((x, y, .003), dir_(g), dir_(g + 90), ARRIBA, w, l, .012, por((.62, .56, .50), m.r.uniform(.9, 1.1)), tosca=.5)
    for (x, y), g in (((-.22, -.86), 18), ((-.10, -.70), 40)):      # la estera de rezar
        a, b = dir_(g), dir_(g + 90)
        c = V((x, y, .032))
        m.cara([c + a * s * .10 + b * t * .055 for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("cesto", *u) for u in ((.03, .30), (.40, .30), (.40, .12), (.03, .12))], ARRIBA, (1.1, 1.0, .85))


def escudos(m, c, n):
    """Los dos gigantes, más altos que el muro, apoyados afuera, en el lugar del dibujo."""
    for x, y, alto, ancho, l in ((-1.62, -.90, 1.36, .56, .05), (.84, -1.9, 1.42, .58, -.04)):
        i = min(range(len(c)), key=lambda k: (c[k] - V((x, y, 0))).length)
        F.isihlangu(m, c[i] + n[i] * (GR / 2 + .175), n[i] + ARRIBA * .075, alto, ancho, l, "piel", (1.24, 1.16, 1.02), 9)


@pieza
def mata(m, c, h):
    """Un mechón de pasto. Como objetos.yuyo, pero verde hasta el pie: contra la piedra clara, el otro se veía gris."""
    c, g = V(c), m.r.uniform(.8, 1.25)
    for _ in range(3 if malla.BAJO else 7):
        a = m.r.uniform(0, 6.28)
        d = V((math.cos(a), math.sin(a), 0))
        lat, b = V((-d.y, d.x, 0)) * h * m.r.uniform(.07, .12), c + d * m.r.uniform(0, h * .3)
        p, u, nn = b + d * h * m.r.uniform(.2, .6) + ARRIBA * h * m.r.uniform(.6, 1.1), m.r.uniform(.02, .4), (ARRIBA + d * .3).normalized()
        t = por((1.08, 1.0, .62), g)
        for s in (1, -1):
            m.cara([b - lat, b + lat, p], [uvr("hoja", u, .12), uvr("hoja", u + .04, .12), uvr("hoja", u + .02, .02)], d * s, [por(t, .5)] * 2 + [t], normales=[nn] * 3)


@pieza
def pie(m, c, n):
    """Piedras caídas y yuyos al pie del muro, a manchones."""
    T = len(c)
    for f, k in ((.10, 4), (.24, 3), (.40, 4), (.55, 4), (.70, 5), (.82, 3), (.93, 3)):
        for _ in range(k):
            i = min(T - 1, max(0, round(T * (f + m.r.uniform(-.03, .03)))))
            p = c[i] + n[i] * (GR / 2 + m.r.uniform(.04, .12))
            if max(abs(p.x), abs(p.y)) < 1.99:
                m.roca(p + ARRIBA * .008, m.r.uniform(.030, .062), .7, m.r.uniform(.52, .85))
            for _ in range(2):
                q = c[i] + n[i] * (GR / 2 + m.r.uniform(.03, .10))
                mata(m, (q.x + m.r.uniform(-.06, .06), q.y + m.r.uniform(-.04, .04), 0), m.r.uniform(.06, .13))
    for i in range(4 if malla.BAJO else 9):
        j = m.r.randrange(4, T - 4)
        q = c[j] - n[j] * (GR / 2 + .05)
        mata(m, (q.x, q.y, .015), m.r.uniform(.06, .12))


# ---------- el daño ----------
@pieza
def techo_quemado(m):
    """Lo que queda de la choza grande: las costillas negras, un aro, y el borde de paja chamuscado y a jirones."""
    Fo = f_grande()
    n = Fo.costillas * (1 if malla.BAJO else 3)
    for k in range(Fo.costillas):
        a, h = math.pi / 2 + 2 * math.pi * k / Fo.costillas, .05 if k in (0, 2, 3, 5, 8, 10) else m.r.uniform(.20, .36)
        pts = [Fo.sobre(a + .08 * m.r.uniform(-1, 1) * (1 - q), h + (.50 - h) * q, -.02, True) for q in ((0, 1) if malla.BAJO else (0, .33, .66, 1))]
        for p, q in zip(pts, pts[1:]):
            m.tubo(p, q, .022, .027, 6, tono=(.15, .125, .115), caps=(False, False))
    for i in range(n):
        if i % 9 != 4:
            a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1.04) / n
            m.tubo(Fo.sobre(a, .33, -.025, True), Fo.sobre(b, .33, -.025, True), .015, .015, 4, tono=(.16, .13, .12), caps=(False, False))
    g = [m.r.uniform(.36, .49) for _ in range(n)]
    for dentro in (0, 1):
        m.grilla(lambda i, j: (Fo.sobre(2 * math.pi * i / n, (g[i % n], .52)[j], .016 - .04 * dentro), uvr("hierba", .4 + .9 * 2 * math.pi * i / n, .05 + .2 * j), ((.15, .12, .10), (.50, .37, .26))[j if not dentro else 0]), n, 1, hacia=lambda p: Fo.hacia(p) * (-1 if dentro else 1))
    q = [Fo.sobre(2 * math.pi * i / 14, .54, -.04, True) - ARRIBA * .10 for i in range(14)]
    m.cara(q, [uvr("cesped", 1 + p.x * .4, .2 + p.y * .15) for p in q], ARRIBA, (.20, .17, .15))
    for _ in range(4 if malla.BAJO else 9):
        p = V((*GRANDE, q[0].z + .02)) + V((m.r.uniform(-.42, .42), m.r.uniform(-.42, .42), 0))
        d = V((m.r.uniform(-1, 1), m.r.uniform(-1, 1), m.r.uniform(.1, .7))).normalized() * .24
        m.tubo(p - d, p + d, .021, .015, 5, tono=(.17, .14, .125))


@pieza
def muro_abierto(m, c, n):
    """Muy dañada: el muro del frente desparramado hacia afuera y adentro, y las chozas chicas con agujeros negros."""
    for i in range(22 if malla.BAJO else 46):
        j = round(len(c) * m.r.choice((m.r.uniform(.05, .12), m.r.uniform(.05, .12), m.r.uniform(.93, .985))))
        j = min(len(c) - 1, j)
        e = m.r.uniform(-.34, .24)
        p = c[j] + n[j] * e
        if abs(e) < .13:
            z = alto_muro(j / len(c)) + .03
        else:
            z = .03 + max(0, .16 - abs(abs(e) - .13)) * m.r.uniform(0, 1.2)
        if max(abs(p.x), abs(p.y)) > 1.98:
            continue
        w = m.r.uniform(.09, .20)
        m.bloque(p + ARRIBA * z, (w, w * m.r.uniform(.6, .9), w * m.r.uniform(.35, .55)), "piedra", .016, m.r.uniform(0, 3), (m.r.uniform(-.5, .5), m.r.uniform(-.5, .5)), tono=por(GRIS, m.r.uniform(.8, 1.35)), jit=.016)
    for Fo, a0, a1, s0, s1 in ((f_oeste(), -90, -20, .24, .70), (f_sur(), -80, 0, .20, .66), (f_oeste(), 150, 215, .30, .74)):
        nu = 5 if malla.BAJO else 12
        medio, l = (s0 + s1) / 2, (s1 - s0) / 2
        redondo = [math.sqrt(max(.03, 1 - (2 * i / nu - 1) ** 2)) for i in range(nu + 1)]
        b = [[medio + sg * l * redondo[i] * m.r.uniform(.62, 1.0) for i in range(nu + 1)] for sg in (-1, 1)]
        en = lambda i, s, e: Fo.sobre(G(a0 + (a1 - a0) * i / nu), s, e)
        m.grilla(lambda i, j: (en(i, b[j][i], .048), uvr("hueco", .1 + .05 * i, .05), (.75, .65, .58)), nu, 1, hacia=Fo.hacia)
        for k, sg in ((0, -1), (1, 1)):
            m.grilla(lambda i, j: (en(i, b[k][i] + sg * (.075 * j - .012), (.050, .036)[j]), uvr("hierba", .3 + .04 * i, .10 + .06 * j), ((.05, .04, .035), (.34, .24, .16))[j]), nu, 1, hacia=Fo.hacia)
        for i in range(1, nu, 2):
            m.tubo(en(i, b[0][i] - .03, .052), en(i + m.r.uniform(-.5, .5), b[1][i] + .03, .052), .012, .011, 4, tono=(.20, .155, .13), caps=(False, False))


LUGARES = {}


def armar():
    m = Malla(5201)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    c, n = muralla(m); van("muro")
    cara_de_adentro(m, c, n)
    losas(m, c, n)
    jambas(m); van("adentro, losas y jambas")
    piso(m, c, n)
    choza_grande(m); van("choza grande")
    chicas(m); van("chicas")
    for t in TORRES:
        torre(m, *t)
        collar(m, *t)
    van("torres")
    trepadoras(m); van("raíces")
    canaveral(m); van("cañaveral")
    humo = altar(m)
    ofrendas(m); van("altar y ofrendas")
    escudos(m, c, n); van("escudos")
    pie(m, c, n); van("pie")
    print("  " + ", ".join(cuenta), flush=True)
    sueltas = {"sano_techo": Malla(5210), "dano1_techo": Malla(5211), "dano2_muro": Malla(5212)}
    techo_sano(sueltas["sano_techo"])
    techo_quemado(sueltas["dano1_techo"])
    muro_abierto(sueltas["dano2_muro"], c, n)
    todas = {"sede": m, **sueltas}
    for q in todas.values():
        q.deformar(.012, 1.5, 11, .5)
    for k, q in todas.items():
        q.hornear(32, sem=11, otras=[todas["sano_techo" if k == "sede" else "sede"]])
    fg, fo, fs = f_grande(), f_oeste(), f_sur()
    LUGARES.update({"Antorcha1": V((RUTA[0][0] - .02, RUTA[0][1], .955)), "Antorcha2": V((RUTA[-1][0] + .02, RUTA[-1][1], .915)), "Hogar": fg.sobre(0, 0, .05, True), "Altar": humo,
                    "fuego_1": fg.sobre(G(-100), .40, 0), "fuego_2": fo.sobre(G(-50), .35, .02), "fuego_3": fs.sobre(G(-40), .35, .02)})
    return todas


if __name__ == "__main__":
    import sede_obra
    # las antorchas se apagan apenas se mueve lo suyo
    sede_obra.PRENDIDOS = lambda: {n: (LUGARES[n], False) for n in ("Antorcha1", "Antorcha2")}
    taller.sacar("zulu_sede", armar, (1024, 1024), 11, salida=etnia.carpeta(D), obras=taller.con_obra({"sede": sede_obra}, sys.modules[__name__], F, Z))
    taller.anotar("edificios/edificio1_10.tscn", {k: v for k, v in LUGARES.items() if k != "bandera" and not k.startswith("fuego_")})
