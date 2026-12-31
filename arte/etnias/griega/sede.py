"""La sede del poder griega, de 4x4: el templo del Fénix, el dios de los griegos en el juego, donde se le reza y se le entrena la gente.

Manda el dibujo del mapa (BASE_A griega de I_FIRM.RES), y los materiales, la lámina de la enciclopedia:
  el templo     girado, con la esquina hacia la cámara: escalinata al sudoeste, seis columnas dóricas al frente y ocho a los costados
  el techo      medio dibujo es techo: dos aguas de teja en dos tramos, el de atrás más alto, con una faja blanca entre los dos
  el frontón    el paño del reino, y encima el fénix con las alas abiertas entre los que le rezan: la lámina lo tiene lleno de figuras talladas
  los pórticos  dos portales de pilares con su techito, uno a cada lado de la escalinata
  el templete   el del este, con el techo del reino abierto al medio: ahí arde el fuego que no se apaga
  los canteros  el muro blanco con árboles que cierra los dos costados
Del dios, además: el altar redondo delante de la escalinata, siempre encendido, con el fénix de bronce que sale de las llamas.
No lleva muralla, ni torre, ni armas gigantes, ni escudo: eso es el fuerte (fuerte.py), de donde salen las piezas que comparten.
El color del reino, sólo donde lo tiene el dibujo: el frontón, los cuadros del friso, las palmetas, el techo del templete y los frentes de los pórticos.

GPL-3.0-or-later. Parte de 7k-moderno.
"""
import contextlib
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import fuerte as F  # noqa: E402
import malla  # noqa: E402
import objetos as ob  # noqa: E402
import obra as O  # noqa: E402
import partes as G  # noqa: E402
import taller  # noqa: E402
from fuerte import BRONCE, CARBON, CLARA, MARMOL, SILLAR, base, cerca, cuadros, ensuciar, escombros, giro_a, palmeta  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, ruido, terna, uvr  # noqa: E402

GIRO = -22                               # hacia dónde mira: al sur, un poco al oeste
TEMPLO = (.02, .16)
W, L = 1.66, 2.04                        # la fila de columnas, de canto a canto
GRADAS, ALZA = 5, .076
PISO = GRADAS * ALZA                     # donde pisan las columnas
COL, R = 1.02, .066
ZC = PISO + COL                          # arriba del capitel
ZT = ZC + .235                           # arriba de la cornisa: donde apoya el techo
PEND, VUELA = .56, .085
CORTE, SUBE = .34, .20                   # dónde cambia el tramo de atrás, y cuánto más alto es
BLANCO = (1.36, 1.31, 1.22)
TEJA, SOMBRIA = (.33, .27, .27), (.23, .16, .17)   # el techo del dibujo es pardo rojizo, y el agua del oeste, casi vino. Con la teja clara del pueblo parecía de un reino naranja


@contextlib.contextmanager
def puesto(m, x=0.0, y=0.0, z=0.0, giro=0.0, esc=1.0):
    M = m.M
    m.M = M @ O.en(x, y, giro, z, esc)
    try:
        yield
    finally:
        m.M = M


def adentro(m, desde):
    """La franja «marmol» es la última del atlas y mide medio casillero: los cantos de un bloque ancho se pasan y leen la bandera. Los trae de vuelta."""
    for i in range(desde, len(m.UV)):
        u, v = m.UV[i]
        if u > .9975 and v > 5:
            m.UV[i] = (.9975, v)


# ---------- el basamento ----------
@pieza
def grada(m, x0, x1, y0, y1, z, h, hondo, k1, k2, tono=(1.16, 1.08, .94)):
    """Un escalón entero, de bloques largos, que da la vuelta. Los del frente, gastados por los que suben."""
    for i in range(k1):
        a, b = x0 + (x1 - x0) * i / k1, x0 + (x1 - x0) * (i + 1) / k1
        for s, y in ((-1, y0 + hondo[0] / 2), (1, y1 - hondo[1] / 2)):
            m.bloque(((a + b) / 2, y, z + h / 2 - (m.r.uniform(0, .006) if s < 0 else 0)), (b - a - .004, hondo[0 if s < 0 else 1], h), "marmol", .011 if s < 0 else .006, jit=.003, tono=por(tono, m.r.uniform(.84, 1.08)), sin=("z-", "y+" if s < 0 else "y-"))
    for i in range(k2):
        a, b = y0 + hondo[0] + (y1 - y0 - hondo[0] - hondo[1]) * i / k2, y0 + hondo[0] + (y1 - y0 - hondo[0] - hondo[1]) * (i + 1) / k2
        for s, x in ((-1, x0 + hondo[1] / 2), (1, x1 - hondo[1] / 2)):
            m.bloque((x, (a + b) / 2, z + h / 2), (hondo[1], b - a - .004, h), "marmol", .008 if s > 0 else 0, jit=.003, tono=por(tono, m.r.uniform(.88, 1.06)), sin=("z-", "x+" if s < 0 else "x-"))


def basamento(m):
    """Cinco gradas. A los costados son angostas, para mirarlas; al frente, hondas, para subir."""
    for k in range(GRADAS):
        e, f = .035 + .048 * (GRADAS - 1 - k), .035 + .098 * (GRADAS - 1 - k)
        z = ALZA * k - (.03 if k == 0 else 0)
        grada(m, -W / 2 - e, W / 2 + e, -L / 2 - f, L / 2 + e, z, ALZA * (k + 1) - z, (.20, .13), cerca(6, 5), cerca(6, 5))      # «marmol» mide medio casillero: más largo, lee la franja de al lado
    k = cerca(4, 1)
    for i in range(k):                    # las losas del piso
        for j in range(k):
            a, b = -W / 2 + .07 + (W - .14) * i / k, -L / 2 + .12 + (L - .2) * j / k
            w, h = (W - .14) / k, (L - .2) / k
            u = .02 + m.r.uniform(0, .3)
            m.cara([(a, b, PISO - .002), (a + w, b, PISO - .002), (a + w, b + h, PISO - .002), (a, b + h, PISO - .002)], [uvr("losas", *q) for q in ((u, .42), (u + min(w, .7), .42), (u + min(w, .7), .01), (u, .01))], ARRIBA, por(SILLAR, m.r.uniform(.84, .96)))


# ---------- las columnas ----------
@pieza
def columna(m, x, y, fina=True):
    """Dórica, panzona, con sus estrías de canto vivo; los tambores apenas corridos y algún golpe. Sin base: pisa la grada."""
    t = por(MARMOL, m.r.uniform(.94, 1.04))
    c, h, k = V((x, y, PISO)), COL, R * .62
    alto = h - 2 * k - .012
    u0, v0 = m.r.uniform(.02, .06), m.r.uniform(.01, .02)
    perfil = [(0, 1.08), (.33, 1.07), (.70, .96), (1, .82)]
    if malla.BAJO:
        m.torno(c, [(R * 1.08, 0), (R * 1.0, alto * .55), (R * .82, alto), (R * 1.36, alto + k)], 12, "marmol", por(t, .97))
    else:
        n = 32 if fina else 14
        corre = [(m.r.uniform(-.003, .003), m.r.uniform(-.003, .003)) for _ in perfil]

        def f(i, j):
            an, (q, r), (dx, dy) = 2 * math.pi * i / n, perfil[j], corre[j]
            honda = i % 2
            rr = R * r * (.875 if honda else 1.0)
            return c + V((math.cos(an) * rr + dx, math.sin(an) * rr + dy, alto * q)), uvr("marmol", u0 + .40 * i / n, v0 + .38 * (1 - q)), por(t, .74 if honda else 1.08)
        m.grilla(f, n, len(perfil) - 1, hacia=lambda q: V((q[0] - x, q[1] - y, 0)))
        m.torno(c + ARRIBA * alto, [(R * .84, 0), (R * .90, .006), (R * .86, .012), (R * 1.18, .012 + k * .55), (R * 1.36, .012 + k * .95), (R * 1.32, .012 + k)] if fina else [(R * .84, 0), (R * 1.34, k)], 12 if fina else 8, "marmol", por(t, 1.02))
    m.bloque(c + ARRIBA * (h - k / 2), (R * 2.95, R * 2.95, k), "marmol", .006, tono=por(t, 1.06), jit=.002)
    m.mancha(c + ARRIBA * (h - k * 2.4) + V((0, -R, 0)), "chorro", R * 1.2, .34, .55)


def columnas(m):
    a, b = W / 2 - .075, L / 2 - .075
    for i in range(6):
        x = -a + 2 * a * i / 5
        columna(m, x, -b)
        columna(m, x, b, False)
    for j in range(1, 7):
        y = -b + 2 * b * j / 7
        columna(m, a, y)
        columna(m, -a, y, False)


# ---------- la sala del dios ----------
SALA, FRENTE_S = .50, -.60                # medio ancho, y dónde está su pared del frente


@pieza
def sala(m):
    y1 = L / 2 - .30
    for i, (o, d, la) in enumerate((((-SALA, FRENTE_S), (1, 0), 2 * SALA), ((SALA, FRENTE_S), (0, 1), y1 - FRENTE_S), ((SALA, y1), (-1, 0), 2 * SALA), ((-SALA, y1), (0, -1), y1 - FRENTE_S))):
        t = 0
        while t < la - .01:               # la franja es angosta: de a tramos
            w = min(.70, la - t)
            F.hiladas(m, V((*o, 0)) + V((*d, 0)) * t, d, w, PISO, ZC, por(SILLAR, .96))
            t += w
        n, p = base(o, d)
        m.bloque(p(la / 2, PISO + .055, .008), (la + .03, .05, .11), "piedra", .006, math.atan2(d[1], d[0]), tono=por(CLARA, .92), sin=("z-", "y+"))
    # la puerta de bronce, entreabierta: adentro hay fuego
    n, p = base((-SALA, FRENTE_S), (1, 0))
    c, a, h = SALA, .175, .74
    m.cara([p(c - a, PISO, .006), p(c + a, PISO, .006), p(c + a, PISO + h, .006), p(c - a, PISO + h, .006)], [uvr("hueco", .1, .05)] * 4, n, (1.3, .9, .6))
    for s in (-1, 1):
        m.bloque(p(c + s * (a + .030), PISO + h / 2, .020), (.060, .050, h), "piedra", .006, tono=BLANCO, sin=("z-", "z+", "y+"))
        e = V((-s * math.cos(.75), -math.sin(.75), 0)) if s > 0 else V((1, 0, 0))
        q, w = p(c + s * a, PISO, .012), a - .004
        nn = e.cross(ARRIBA) if s < 0 else ARRIBA.cross(e)
        for lado in (1, -1):
            m.cara([q + nn * .010 * lado, q + e * w + nn * .010 * lado, q + e * w + nn * .010 * lado + ARRIBA * h, q + nn * .010 * lado + ARRIBA * h], [uvr("bronce", *g) for g in ((.05, .278), (.05 + w, .278), (.05 + w, .172), (.05, .172))], nn * lado, F.BATIDO)
        for zz in (.06, .29, .52) if not malla.BAJO else ():      # los paneles, con su clavo
            u, v = q + e * w * .5 + ARRIBA * (zz + .10) + nn * .014, w * .34
            m.bloque(u, (v * 2, .012, .17), "bronce", .005, math.atan2(e.y, e.x), tono=por(F.BATIDO, 1.25))
            m.torno(u + nn * .006, [(.030, 0), (.022, .010), (.001, .014)], 8, "cobre", por(BRONCE, 1.5), giro=giro_a(nn))
    m.bloque(p(c, PISO + h + .038, .026), (2 * a + .17, .070, .076), "piedra", .008, tono=BLANCO, sin=("y+",))
    m.bloque(p(c, PISO + h + .086, .034), (2 * a + .22, .090, .022), "piedra", .005, tono=por(BLANCO, 1.04), sin=("y+",))
    m.cara([V((x * (W / 2 - .04), y * (L / 2 - .04), ZC - .001)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("hueco", .1, .05)] * 4, -ARRIBA, (.9, .9, .9))


# ---------- el entablamento ----------
@pieza
def entablamento(m):
    """La viga lisa, la fila de cuadros del reino, y la cornisa que sale, con sus gotas."""
    w, f = W + .010, L + .010
    for k, (o, d, la) in enumerate(O.lados(w, f)):
        n, p = base(o, d)
        g = math.atan2(d.y, d.x)
        j = cerca((5, 7)[k % 2], 1)
        for i in range(j):                # una piedra de columna a columna
            m.bloque(p(la * (i + .5) / j, ZC + .043, -.055), (la / j - .003, .120, .086), "piedra", .007 if k < 2 else 0, g, jit=.0015, tono=por(BLANCO, m.r.uniform(.90, 1.02)), sin=("y+", "z+"))
        cuadros(m, o, d, la, ZC + .143, (5, 7)[k % 2], .112, .004, por(BLANCO, .94))
        for i in range(j):
            m.bloque(p(la * (i + .5) / j, ZC + .218, .010), (la / j + (.075 / j if i in (0, j - 1) else 0) - .003, .135, .036), "piedra", .008 if k < 2 else 0, g, jit=.002, tono=por(BLANCO, m.r.uniform(.98, 1.08)), sin=("y+",))
        m.mancha(p(la * m.r.uniform(.2, .8), ZC + .19, .01), "chorro", .12, .22, .7)


# ---------- el techo ----------
def alto_techo(w=W):
    return PEND * w / 2


@pieza
def agua(m, s, y0, y1, z, tono, sem, m2=None):
    """Una de las dos aguas de un tramo. s = +1, la del este."""
    b, za, zb = W / 2 + VUELA, z - PEND * VUELA, z + alto_techo()
    a0, a1, c0, c1 = (b * s, y0, za), (b * s, y1, za), (0, y0, zb), (0, y1, zb)
    if s < 0:
        a0, a1, c0, c1 = a1, a0, c1, c0
    G.aguada(m, a0, a1, c0, c1, tono, .036, .010, sem, True)


@pieza
def cresta(m, y0, y1, z):
    G.cobijera(m, [(0, y0, z + alto_techo() + .032), (0, y1, z + alto_techo() + .032)], .044, por(TEJA, 1.1))


@pieza
def faja(m, y, z, s=-1, guarda=True):
    """La moldura inclinada de un hastial: el borde blanco de piedra, y contra el frente, la greca pintada."""
    b, H = W / 2 + VUELA, alto_techo()
    for k in (-1, 1):
        a, c = V((k * b, y, z - PEND * VUELA)), V((0, y, z + H))
        d = (c - a).normalized()
        arriba = d.cross(V((0, 1, 0))) * (1 if k < 0 else -1)
        arriba = arriba if arriba.z > 0 else -arriba
        j, la = cerca(5, 1), (c - a).length
        for i in range(j):
            p, q = a + d * (la * i / j), a + d * (la * (i + 1) / j)
            m.viga(p + arriba * .030, q + arriba * .030 - d * .003, .075, .060, arriba=arriba, reg="piedra", tono=por(BLANCO, m.r.uniform(.96, 1.08)), bisel=.12)
        if guarda:
            e = arriba * .030
            y2 = V((0, s * .040, 0))
            q = [a + y2 + arriba * .030 - e, c + y2 + arriba * .030 - e, c + y2 + arriba * .030 + e, a + y2 + arriba * .030 + e]
            m.cara(q, [uvr("guarda", *g) for g in ((.2, .135), (.2 + la, .135), (.2 + la, .008), (.2, .008))], (0, s, 0), (1.18, 1.15, 1.08))


@pieza
def timpano(m, y, z, s=-1):
    """El paño del reino del frontón."""
    H = alto_techo()
    q = [(-W / 2 - .03, 0), (W / 2 + .03, 0), (0, H + .02)]
    m.cara([V((x, y, z + h)) for x, h in q], [uvr("manto", .9 + x, .34 - h * .5) for x, h in q], (0, s, 0), (1.14, 1.12, 1.12))


@pieza
def fenix_tallado(m, c, e, n=(0, -1, 0), hondo=.030, tono=BLANCO, reg="marmol"):
    """El dios: pluma por pluma, en relieve, con su sombra atrás. c = el medio; e = el tamaño."""
    c, n = V(c), V(n)
    lat = n.cross(ARRIBA) * -1
    P = lambda x, z, h: c + lat * (x * e) + ARRIBA * (z * e) + n * h
    for q, t in F.fenix():
        g = q if not malla.BAJO else [q[0], q[1], q[3], q[5]]
        x0, z0 = sum(p[0] for p in q) / len(q), sum(p[1] for p in q) / len(q)
        largo = [(x + (x - x0) / max(.02, math.hypot(x - x0, z - z0)) * .030, z + (z - z0) / max(.02, math.hypot(x - x0, z - z0)) * .030) for x, z in g]
        m.cara([P(x, z, .004) for x, z in largo], [uvr("hueco", .1, .05)] * len(g), n, (1.4, 1.1, .9))
        m.cara([P(x, z, hondo * (1.25 if i in (0, len(g) - 1) else .85)) for i, (x, z) in enumerate(g)], [uvr(reg, .02 + .19 * (x + 1) / 2, .02 + .3 * (1 - z) / 2) for x, z in g], n, por(tono, t * 1.05))
        if not malla.BAJO:
            for a, b in zip(g, g[1:] + g[:1]):
                f = P(b[1] - a[1], a[0] - b[0], 0) - P(0, 0, 0)
                m.cara([P(*a, hondo * .85), P(*b, hondo * .85), P(*b, .004), P(*a, .004)], [uvr(reg, .1, .1 + .02 * i) for i in range(4)], f, por(tono, t * .60))


@pieza
def rezador(m, x, y, z, h, mira, gesto):
    """Una figura del frontón, en bulto: manto con pliegues, cabeza, y los brazos hacia el dios. gesto = "pie", "rodillas" o "tendido"."""
    t = por(BLANCO, m.r.uniform(.94, 1.04))
    a = h * (.15 if gesto == "pie" else .20)
    n = 8
    if gesto == "tendido":
        e = V((mira * .96, 0, .28)).normalized()
        b = V((x - mira * h * .8, y, z + a * .7))
        m.torno(b, [(a * .4, 0), (a * .75, h * .35), (a * .95, h * .8), (a * .80, h * 1.15), (a * .95, h * 1.45), (a * .35, h * 1.6)], n, "marmol", t, giro=giro_a(e))
        cab = b + e * h * 1.72 + ARRIBA * a * .3
    else:
        e = V((mira * (.10 if gesto == "pie" else .22), 0, 1)).normalized()
        b = V((x, y, z))
        alto = h * (.82 if gesto == "pie" else .74)
        m.torno(b, [(a * 1.20, 0), (a * 1.0, alto * .30), (a * .74, alto * .58), (a * 1.0, alto * .84), (a * .40, alto * .97), (a * .34, alto * 1.04)], n, "marmol", t, giro=giro_a(e))
        if gesto == "rodillas" and not malla.BAJO:
            m.torno(b + V((-mira * a * 1.5, 0, a * .5)), [(a * .3, -a), (a * .75, 0), (a * .3, a * 1.2)], 7, "marmol", por(t, .92), giro=giro_a((mira, 0, .1)))
        cab = b + e * alto * 1.13
        if not malla.BAJO:
            for i in range(7):            # los pliegues del manto
                an = math.pi * (1.05 + .90 * i / 6)
                d = V((math.cos(an), math.sin(an), 0))
                m.viga(b + d * a * 1.16, b + e * alto * .60 + d * a * .76, a * .16, a * .12, arriba=d, reg="marmol", tono=por(t, .84 if i % 2 else 1.1), bisel=0, caps=False)
    m.torno(cab - ARRIBA * a * .52, [(a * .30, 0), (a * .52, a * .35), (a * .52, a * .72), (a * .34, a * 1.02), (.001, a * 1.12)], 8, "marmol", por(t, 1.06))
    if not malla.BAJO:
        o = cab - ARRIBA * a * 1.05
        for s in (0, 1):                  # los brazos, levantados hacia el fénix
            q = o + V((mira * h * .20, -.010 - .012 * s, h * (.06 + .07 * s)))
            m.tubo(o + V((0, -a * .7, -a * .1)), q, a * .26, a * .22, 5, "marmol", t, caps=(False, False))
            m.tubo(q, q + V((mira * h * .13, 0, h * .17)), a * .22, a * .14, 5, "marmol", t, caps=(False, True))


def techo(m, suelta):
    """Los dos tramos. suelta = la malla de lo que se cae: el agua del este del tramo de adelante."""
    y0, y1, yc = -L / 2 - .055, L / 2 + .055, CORTE
    z2 = ZT + SUBE
    agua(m, -1, y0, yc, ZT, SOMBRIA, 31.0)
    agua(suelta, 1, y0, yc, ZT, TEJA, 32.0)
    agua(m, -1, yc - .02, y1, z2, por(SOMBRIA, .95), 33.0)
    agua(m, 1, yc - .02, y1, z2, por(TEJA, .95), 34.0)
    cresta(m, y0, yc, ZT)
    cresta(m, yc - .02, y1, z2)
    # la pared que levanta el tramo de atrás
    b, H = W / 2 + .010, alto_techo()
    for s in (-1, 1):
        o, d = ((b, yc), (0, 1)) if s > 0 else ((-b, y1 - .05), (0, -1))
        n, p = base(o, d)
        la = y1 - .05 - yc
        j = cerca(3, 1)
        for i in range(j):
            m.bloque(p(la * (i + .5) / j, ZT + SUBE / 2, -.03), (la / j - .003, .08, SUBE), "piedra", .006, math.atan2(d[1], d[0]), tono=por(BLANCO, m.r.uniform(.88, 1.0)), sin=("y+", "z-", "z+"))
    q = [V((-b, yc - .012, ZT - .02)), V((b, yc - .012, ZT - .02)), V((b, yc - .012, z2)), V((0, yc - .012, z2 + H)), V((-b, yc - .012, z2))]
    m.cara(q, [uvr("sillar", 2 + p.x, .92 - (p.z - ZT)) for p in q], (0, -1, 0), por(BLANCO, .92))
    faja(m, yc - .030, z2, -1, False)
    faja(m, y0, ZT)
    faja(m, y1, z2, 1)
    timpano(m, -L / 2 + .030, ZT)
    timpano(m, L / 2 - .010, z2, 1)
    m.cara([V((x, L / 2 - .008, z)) for x, z in ((-b, ZT - .01), (b, ZT - .01), (b, z2), (-b, z2))], [uvr("sillar", 1 + x, y) for x, y in ((0, .33), (W, .33), (W, .12), (0, .12))], (0, 1, 0), por(BLANCO, .92))
    fy = -L / 2 + .024
    fenix_tallado(m, (0, fy, ZT + .205), .235)
    for x, h, mira, g in ((-.335, .225, 1, "pie"), (.335, .225, -1, "pie"), (-.480, .165, 1, "rodillas"), (.480, .165, -1, "rodillas"), (-.640, .070, 1, "tendido"), (.640, .070, -1, "tendido")):
        rezador(m, x, fy - .030, ZT + .004, h, mira, g)
    # las palmetas: en la punta y en las esquinas de cada tramo, como las V de la lámina
    for y, z, s in ((y0, ZT, -1), (yc - .03, z2, -1), (y1, z2, 1)):
        palmeta(m, (0, y, z + H + .080), .200, (0, s, 0))
        for k in (-1, 1):
            palmeta(m, (k * (W / 2 + VUELA - .055), y, z - PEND * (VUELA - .055) + .050), .150, (0, s, 0))


# ---------- los pórticos ----------
@pieza
def portico(m, w=.50, f=.46, h=.60, sem=1.0):
    """El portal de la lámina: cuatro pilares macizos, el techo de teja y su propio frontoncito. Mira al sur."""
    for x in (-1, 1):
        for y in (-1, 1):
            m.bloque((x * (w + .10) / 4, y * (f + .10) / 4, .020), ((w + .10) / 2 - .003, (f + .10) / 2 - .003, .070), "marmol", .012, tono=por(MARMOL, m.r.uniform(.84, .94)), sin=("z-",), jit=.004)
    z0 = .055
    for x in (-1, 1):
        for y in (-1, 0, 1):
            if y == 0 and malla.BAJO:
                continue
            q = (x * (w / 2 - .045), y * (f / 2 - .045))
            m.bloque((*q, z0 + (h - z0) / 2), (.080, .080, h - z0), "marmol", .008, tono=por(MARMOL, m.r.uniform(.96, 1.08)), sin=("z-", "z+"), jit=.002)
            m.bloque((*q, h - .016), (.108, .108, .036), "marmol", .006, tono=por(MARMOL, 1.10))
            m.bloque((*q, z0 + .018), (.100, .100, .036), "marmol", .006, tono=por(MARMOL, .94), sin=("z-",))
    for o, d, la in O.lados(w + .02, f + .02):
        n, p = base(o, d)
        m.bloque(p(la / 2, h + .040, -.045), (la, .095, .080), "piedra", .007, math.atan2(d.y, d.x), tono=por(BLANCO, .98), sin=("y+",))
    m.cara([V((x * w / 2, y * f / 2, h + .002)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("hueco", .1, .05)] * 4, -ARRIBA)
    G.fronton(m, 0, -f / 2 - .01, w + .02, h + .080, .62, f + .02, reino=True, tono=por(TEJA, 1.12), cal=G.BLANCA, sem=sem, remates=False, alero=.060, vuela=.040, h_arq=.03)


@pieza
def fuente(m):
    """La pila de agua para lavarse las manos antes de entrar."""
    m.torno((0, 0, .05), [(.060, 0), (.036, .025), (.030, .16), (.050, .185), (.125, .225), (.140, .250), (.122, .250), (.001, .232)], 14, "marmol", MARMOL)


# ---------- los canteros ----------
@pieza
def arbol(m, x, y, z, h, r, sem=0, tono=(.58, .80, .34)):
    """Un laurel de copa cerrada: un corazón oscuro y las hojas encima."""
    c = V((x, y, z))
    m.tubo(c - ARRIBA * .03, c + ARRIBA * h * .45, .026, .016, 6, tono=(.80, .66, .54), caps=(False, False))
    m.torno(c + ARRIBA * h * .20, [(r * .20, 0), (r * .60, h * .16), (r * .62, h * .36), (r * .36, h * .56), (.004, h * .66)], 7, "hoja", por(tono, .30))
    pts = []
    for k, (q, e, cu) in enumerate(((.28, .95, 44), (.48, 1.05, 56), (.68, .88, 44), (.87, .55, 24))):
        a = 2.399 * k + sem
        pts.append((c + V((math.cos(a) * r * .22, math.sin(a) * r * .22, h * q)), r * e, cu))
    G.follaje(m, pts, .058, tono, .30, .42, .56, 1.45)


@pieza
def cantero(m, a, b, ancho, h, lado, arboles):
    """El muro blanco con su tapa, de a a b, y la tierra con los árboles del lado de adentro. lado = para dónde queda el edificio (+1, a la izquierda de la marcha)."""
    a, b = V((*a, 0)), V((*b, 0))
    d, la = (b - a).normalized(), (b - a).length
    t = V((-d.y, d.x, 0)) * lado
    g = math.atan2(d.y, d.x)
    j = cerca(round(la / .30), 2)
    for i in range(j):
        c = a + d * (la * (i + .5) / j)
        m.bloque(c + ARRIBA * (h / 2 - .02), (la / j - .004, .085, h + .02), "piedra", .009, g, jit=.004, tono=por(BLANCO, m.r.uniform(.80, .96)), sin=("z-", "z+"))
        m.bloque(c + ARRIBA * (h + .012), (la / j - .003, .120, .036), "piedra", .009, g, jit=.004, tono=por(BLANCO, m.r.uniform(.98, 1.10)), sin=("z-",))
    for q in (a, b):                      # los dos pilares de las puntas
        m.bloque(q + t * (ancho / 2 - .02) + ARRIBA * (h / 2 + .01), (.11, ancho + .06, h + .08), "piedra", .012, g, jit=.004, tono=por(BLANCO, m.r.uniform(.88, .98)), sin=("z-",))
        m.bloque(q + t * (ancho / 2 - .02) + ARRIBA * (h + .064), (.145, ancho + .10, .034), "piedra", .009, g, jit=.004, tono=por(BLANCO, 1.10), sin=("z-",))
    c = a + t * ancho
    m.bloque(c + d * la / 2 + ARRIBA * .06, (la, .05, .14), "piedra", 0, g, tono=por(CLARA, .80), sin=("z-",))
    k = max(1, math.ceil(la / 1.0))
    for i in range(k):
        q = [a + d * (la * i / k), a + d * (la * (i + 1) / k), a + d * (la * (i + 1) / k) + t * ancho, a + d * (la * i / k) + t * ancho]
        m.cara([p + ARRIBA * .105 for p in q], [uvr("cesped", .1 + u, .02 + v) for u, v in ((0, ancho), (la / k, ancho), (la / k, 0), (0, 0))], ARRIBA, (.80, .66, .56))
    for i, (s, al, r) in enumerate(arboles):
        p = a + d * (la * s) + t * (ancho * .52)
        arbol(m, p.x, p.y, .10, al, r, i * 1.7 + s, por((.58, .80, .34), m.r.uniform(.86, 1.12)))


# ---------- el altar del dios ----------
@pieza
def altar(m):
    """Redondo, de mármol, con su guirnalda; arriba el fuego, y saliendo de él, el fénix de bronce. Devuelve de dónde sale la llama."""
    for k, r in enumerate((.225, .180)):
        m.torno((0, 0, .055 * k - .02), [(r, 0), (r, .070), (r - .008, .075), (.001, .075)], 18, "marmol", por(MARMOL, .84 + .08 * k))
    z = .110
    m.torno((0, 0, z), [(.138, 0), (.138, .020), (.116, .038), (.112, .250), (.130, .268), (.150, .290), (.150, .316), (.120, .322), (.001, .300)], 18, "marmol", BLANCO)
    n = cerca(16, 0)
    for i in range(n):                    # la guirnalda de laurel, que cae entre cabeza y cabeza
        an, an2 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        q = lambda a: V((math.cos(a) * .124, math.sin(a) * .124, z + .215 - .045 * abs(math.sin(a * 2))))
        m.tubo(q(an), q(an2), .013, .013, 5, "hoja", (.60, .78, .34), caps=(False, False))
    zb = z + .322
    m.cara([V((math.cos(i * .7854) * .118, math.sin(i * .7854) * .118, zb - .010)) for i in range(8)], [uvr("brasa", .19 + math.cos(i * .7854) * .1, .12 + math.sin(i * .7854) * .1) for i in range(8)], ARRIBA, (1.4, 1.2, 1.0))
    m.mancha((0, 0, zb), "hollin", .16, 0, .7)
    return zb


@pieza
def fenix_de_bronce(m, z, e=.30):
    """La estatua, de bulto: el cuerpo hacia adelante, el cuello alzado y las alas abiertas y levantadas, pluma por pluma."""
    t, claro = por(F.ORO, 1.10), por(F.ORO, 1.45)
    m.torno((0, 0, z - .02), [(.050, 0), (.040, .03), (.018, .05), (.016, .12)], 9, "cobre", BRONCE)
    c = V((0, .01, z + .15))
    eje = V((0, -.42, 1)).normalized()
    m.torno(c - eje * e * .22, [(.003, 0), (e * .10, e * .08), (e * .155, e * .22), (e * .150, e * .36), (e * .085, e * .50), (e * .055, e * .60)], 10, "oro", t, giro=giro_a(eje))
    q = c + eje * e * .36                 # el cuello, en S, y la cabeza
    pts = [q, q + V((0, -.10 * e, .16 * e)), q + V((0, -.08 * e, .30 * e)), q + V((0, -.17 * e, .38 * e))]
    for a, b, r0, r1 in zip(pts, pts[1:], (.058, .050, .046), (.050, .046, .056)):
        m.tubo(a, b, r0 * e * 1.15, r1 * e * 1.15, 8, "oro", t, caps=(False, False))
    m.torno(pts[-1] + V((0, .02 * e, -.03 * e)), [(.001, -.03 * e), (.060 * e, .01 * e), (.052 * e, .08 * e), (.001, .12 * e)], 8, "oro", claro)
    m.tubo(pts[-1] + V((0, -.04 * e, .02 * e)), pts[-1] + V((0, -.17 * e, -.03 * e)), .024 * e, .004 * e, 6, "oro", claro, caps=(False, False))
    dy = V((0, 1, 0))

    def pluma(p, d, frente, la, w, tt):
        """Una pluma con lomo: cuatro caras."""
        d = V(d).normalized()
        l_ = d.cross(V(frente)).normalized()
        n = l_.cross(d).normalized()
        a, b, c_ = p + d * la * .60 + l_ * w, p + d * la * .60 - l_ * w, p + d * la
        lomo = p + d * la * .55 + n * w * .35
        for s in (1, -1):
            for x, y in ((a, c_), (c_, b), (b, p), (p, a)) if not malla.BAJO else ((a, c_), (c_, b), (b, a if False else p), (p, a)):
                m.cara([x, y, lomo - n * (0 if s > 0 else w * .5)], [uvr("oro", .02 + .1 * k, .04 + .1 * k) for k in (0, .5, 1)], n * s, por(tt, 1.0 if s > 0 else .75))
    for k in range(3):                    # la cresta
        pluma(pts[-1] + ARRIBA * .05 * e, (0, .5 - .25 * k, 1), (0, -1, 0), .20 * e, .022 * e, claro)
    for s in (-1, 1):
        o = c + V((s * .10 * e, .02 * e, .18 * e))
        codo = o + V((s * .34 * e, .10 * e, .30 * e))
        m.tubo(o, codo, .060 * e, .042 * e, 6, "oro", t, caps=(True, True))
        nn = cerca(8, 5)
        for k in range(nn):               # las largas, en abanico
            q = k / (nn - 1)
            p = o.lerp(codo, .15 + .85 * q)
            an = 2.35 - 1.95 * q
            pluma(p, (s * math.sin(an), .25, math.cos(an)), (0, -1, .15), e * (.52 + .30 * math.sin(math.pi * (.25 + .6 * q))), .060 * e, por(t, .88 + .24 * (k % 2)))
        for k in range(cerca(6, 0)):      # las cortas, encima
            q = k / 5
            p = o.lerp(codo, .10 + .85 * q) - dy * .025 * e
            an = 2.25 - 1.7 * q
            pluma(p, (s * math.sin(an), .10, math.cos(an)), (0, -1, .15), e * .34, .048 * e, claro)
    for k in range(5):                    # la cola, larga, que cae entre las llamas
        a = -.5 + .25 * k
        pluma(c - eje * e * .16, (math.sin(a) * .8, .75, -.55), (0, .5, 1), e * (.78 - .10 * abs(k - 2)), .050 * e, por(t, .95 + .15 * (k % 2)))


@pieza
def tripode(m, x, y, z, h=.30):
    """El trípode de bronce de las ofrendas, a los lados de la escalinata. Devuelve dónde arde."""
    c = V((x, y, z))
    m.bloque(c + ARRIBA * .010, (.17, .17, .030), "piedra", .006, .2, tono=por(CLARA, 1.0), sin=("z-",))
    for k in range(3):
        a = 2.094 * k + .5
        d = V((math.cos(a), math.sin(a), 0))
        m.tubo(c + d * .070 + ARRIBA * .02, c + d * .054 + ARRIBA * h * .80, .009, .008, 5, "cobre", BRONCE, caps=(False, False))
        if not malla.BAJO:
            q = c + d * .062 + ARRIBA * h * .98
            m.torno(q, [(.022, -.006), (.027, 0), (.022, .006), (.017, 0), (.022, -.006)], 8, "cobre", por(BRONCE, 1.3), giro=giro_a(d.cross(ARRIBA)))
    m.torno(c + ARRIBA * h * .62, [(.012, 0), (.055, .025), (.078, .070), (.082, .100), (.070, .100), (.040, .060), (.001, .055)], 12, "cobre", por(BRONCE, 1.08))
    m.cara([c + V((math.cos(i * 1.0472) * .064, math.sin(i * 1.0472) * .064, h * .62 + .085)) for i in range(6)], [uvr("brasa", .19 + math.cos(i * 1.0472) * .1, .12 + math.sin(i * 1.0472) * .1) for i in range(6)], ARRIBA, (1.3, 1.2, 1.1))
    return m.M @ (c + ARRIBA * (h * .62 + .10))


@pieza
def flancos(m):
    """Los dos macizos que encierran la escalinata."""
    r = []
    for s in (-1, 1):
        x, y0, y1 = s * (W / 2 + .035 + .048 * 2), -L / 2 - .035 - .098 * 3.2, -L / 2 - .02
        for k in range(cerca(2, 1)):
            j = cerca(2, 1)
            h = (PISO - ALZA) / j
            m.bloque((x, (y0 + y1) / 2 + .02 * k, h * (k + .5) - .02), (.19, y1 - y0, h  + .02), "marmol", .010, jit=.004, tono=por(MARMOL, m.r.uniform(.84, .96)), sin=("z-",))
        m.bloque((x, (y0 + y1) / 2, PISO - ALZA + .016), (.23, y1 - y0 + .05, .036), "piedra", .010, jit=.003, tono=por(BLANCO, 1.0), sin=("z-",))
        r.append(tripode(m, x, y0 + .13, PISO - ALZA + .034))
    return r


@pieza
def alrededor(m):
    """Lo que trae y deja la gente que viene a rezar, y lo que va con los años."""
    G.anfora(m, (-1.28, -1.42, 0), .22)
    G.anfora(m, (-1.38, -1.33, 0), .18)
    G.anfora(m, (-1.20, -1.56, 0), .17, acostada=.8)
    for k in range(cerca(6, 3)):              # el camino de losas que llega a la escalinata
        x, y = -.62 - .035 * k + m.r.uniform(-.03, .03), -1.50 - .10 * k
        for s in (-1, 1):
            if y > -1.93:
                m.bloque((x + s * .13, y - .02 * s, .006), (.23, .092, .026), "piedra", .009, -.38 + m.r.uniform(-.06, .06), jit=.008, tono=por(CLARA, m.r.uniform(.72, .90)), sin=("z-",))
    for x, y, gi, r in ((1.24, 1.42, .5, .085), (1.02, 1.52, 0, .080)):      # tambores de columna que sobraron
        Q = giro_a((math.cos(gi), math.sin(gi), 0)) if gi else None
        c = V((x, y, r * .95 if gi else 0))
        m.torno(c, [(.001, 0), (r * .93, 0), (r, .008), (r * .98, .15), (r * .90, .158), (.001, .158)], 14, "marmol", por(MARMOL, .86), giro=Q)
    r = m.r
    for _ in range(16):
        a = r.uniform(0, 6.28)
        q = V((math.cos(a) * 1.16, math.sin(a) * 1.36, 0))
        q = V((TEMPLO[0] + q.x * .927 + q.y * .375, TEMPLO[1] - q.x * .375 + q.y * .927, 0))
        for _ in range(r.choice((1, 3))):
            p = q + V((r.uniform(-.08, .08), r.uniform(-.08, .08), 0))
            if max(abs(p.x), abs(p.y)) < 1.95 and p.y > -1.0:
                ob.yuyo(m, tuple(p), r.uniform(.05, .11), 5)


# ---------- el daño ----------
def golpes(m):
    """Dañado: el agua del este del tramo de adelante sin la mitad de las tejas, con los cabios a la vista, y lo que cayó."""
    b, H = W / 2 + VUELA, alto_techo()
    y0, y1, za, zb = -L / 2 - .055, CORTE, ZT - PEND * VUELA, ZT + H
    en = lambda s, t, e=0.0: V((b * (1 - t), y0 + (y1 - y0) * s, za + (zb - za) * t + e))      # s a lo largo, t del alero a la cumbrera
    q = [en(0, 0, -.05), en(1, 0, -.05), en(1, 1, -.05), en(0, 1, -.05)]
    m.cara(q, [uvr("hueco", *p) for p in ((.02, .13), (1.0, .13), (1.0, .01), (.02, .01))], (PEND, 0, 1), (.7, .7, .7))
    for i in range(9):
        s = (i + .5) / 9
        corta = m.r.choice((1, 1, .7, .45)) if .15 < s < .8 else 1
        m.viga(en(s, 0, -.012), en(s + m.r.uniform(-.01, .01), corta, -.012), .040, .045, tono=por((.62, .46, .34), m.r.uniform(.6, 1.1)), bisel=.1)
    for t in (.30, .62):
        m.viga(en(0, t, .016), en(.44 if t < .5 else .30, t, .016), .034, .022, tono=por((.70, .52, .38), 1.0), bisel=0)
    for s0, s1, t0, t1 in ((0, .17, 0, 1), (.17, .30, 0, .55), (.78, 1, 0, 1), (.62, .78, .52, 1), (.52, .78, 0, .20)):      # lo que quedó
        G.aguada(m, en(s0, t0), en(s1, t0), en(s0, t1), en(s1, t1), por(TEJA, .86), .036, .0, 41.0 + s0, True)


def golpes_suelo(m):
    escombros(m, .75, 1.05, -.75, .55, 12, 0, 1.2)
    escombros(m, -.35, .20, -1.75, -1.50, 6, 0, 1.0)


def incendio(m):
    """Muy dañado: el agua del oeste quemada en dos partes, una columna caída por la escalinata y el friso partido."""
    H, w = alto_techo(), W
    for y, la, an, k, t, dz, lado in ((-.62, .62, .52, 0, .42, 0, -1), (.02, .40, .34, 1, .62, 0, -1), (.72, .46, .36, 2, .5, SUBE, 1)):
        d = V((0, -lado, 0))
        sube = V((-lado, 0, PEND)).normalized()
        nn = V((lado * PEND, 0, 1)).normalized()
        c = V((lado * w / 2 * (1 - t), y, ZT + dz + H * t)) + nn * .078
        r = random.Random(k + 5)
        q = [c + d * (math.cos(2 * math.pi * i / 9) * la / 2 * r.uniform(.72, 1.15)) + sube * (math.sin(2 * math.pi * i / 9) * an / 2 * r.uniform(.72, 1.15)) for i in range(9)]
        for a, b in zip(q, q[1:] + q[:1]):
            m.cara([c, a, b], [uvr("hueco", .1, .05)] * 3, nn, (.5, .5, .5))
            m.viga(a - nn * .004, b + nn * r.uniform(-.004, .008), .050, .018, arriba=nn, reg="arcilla", bisel=0, tono=r.uniform(.28, .66), caps=False)
        for i in range(4):
            x = la * ((i + .5) / 4 - .5) * .8
            m.viga(c + d * x - sube * an * .48 - nn * .004, c + d * (x + .02) + sube * an * .46 - nn * .002, .030, .022, arriba=nn, bisel=0, tono=por(CARBON, r.uniform(.8, 1.6)))
    p0, e = V((.10, -L / 2 - .16, PISO - .02)), V((.55, -.80, -.42)).normalized()
    for i, (a, la) in enumerate(((0, .24), (.27, .20), (.51, .16))):      # la columna, en tambores, escalinata abajo
        Q = giro_a(e + V((.10 * i, 0, .05 * i)))
        c = p0 + e * a + ARRIBA * (R * .7 + .02 * i)
        m.torno(c, [(.001, 0), (R, 0), (R * 1.02, .01), (R * .98, la - .01), (R * .9, la), (.001, la)], 14, "marmol", por(MARMOL, .86), giro=Q)
    for a, b in (((.62, -1.40, .02), (.44, -1.05, .72)), ((-.40, -1.42, .06), (-.62, -1.08, .80)), ((.95, .10, .02), (.78, -.10, .95))):
        m.viga(a, b, .055, .055, tono=por(CARBON, 1.3), bisel=0)
    escombros(m, -.60, .55, -1.36, -1.12, 10, ALZA * 2, 1.1)


LUGARES = {}


def armar():
    m, suelta, golpe, fuego = Malla(3311), Malla(3312), Malla(3313), Malla(3314)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    lugar = (*TEMPLO, 0, GIRO)
    with puesto(m, *lugar), puesto(suelta, *lugar):
        basamento(m)
        ensuciar(m, 0, 0, .16, .70, 2)
        fl = flancos(m)
        adentro(m, 0)
        LUGARES["Incienso1"], LUGARES["Incienso2"] = fl
        van("basamento")
        columnas(m); van("columnas")
        sala(m); van("sala")
        entablamento(m); van("entablamento")
        techo(m, suelta); van("techo")
        with puesto(m, 0, L / 2 - .10):
            LUGARES["bandera"] = F.mastil(m, ZT + SUBE + alto_techo() + .05); van("mástil")
    k = len(m.P)
    with puesto(m, -1.60, -.66, 0, GIRO):
        portico(m, sem=51.0)
    with puesto(m, .76, -1.53, 0, GIRO):
        portico(m, sem=53.0)
        fuente(m)
    adentro(m, k)
    F.herma(m, -1.60, -.64, GIRO)
    van("pórticos")
    with puesto(m, 1.31, -.16, -F.PATIO * 1.08, GIRO, 1.08):
        LUGARES["Humo"] = F.pabellon(m)
    van("templete")
    cantero(m, (1.36, -1.86), (1.90, -.26), .24, .27, 1, ((.13, .60, .17), (.38, .72, .19), (.63, .66, .18), (.88, .86, .20)))
    cantero(m, (1.92, .40), (1.62, 1.55), .24, .24, 1, ((.18, .84, .21), (.55, .98, .22), (.88, .80, .20)))
    cantero(m, (-1.88, .10), (-1.22, 1.72), .24, .24, -1, ((.10, .62, .18), (.34, .84, .20), (.60, .98, .22), (.88, .86, .20)))
    van("canteros")
    with puesto(m, -1.02, -1.60, 0, GIRO):
        z = altar(m)
        fenix_de_bronce(m, z)
        LUGARES["Altar"] = m.M @ V((0, -.075, z - .01))
    van("altar")
    alrededor(m)
    ensuciar(m, k, 0, .10, .75, 9)
    van("alrededor")
    with puesto(golpe, *lugar), puesto(fuego, *lugar):
        golpes(golpe)
        incendio(fuego)
    golpes_suelo(golpe)
    print("  " + ", ".join(cuenta), flush=True)
    for q in (m, suelta, golpe, fuego):
        O.cerrar(q, 6, .010, rayos=32)
    golpe.paneles = fuego.paneles = []
    return {"sede": m, "sano_techo": suelta, "dano1_golpes": golpe, "dano2_incendio": fuego}


def bandera():
    """En lo alto del tramo de atrás: el dibujo sólo lleva el reino en el frontón y en el templete, y desde lejos o de atrás no se sabía de quién era."""
    ob.bandera(l=.98, h=.40, reg="insignia", cola=.10).objeto("bandera", "normando_viento").location = LUGARES["bandera"] + V((.016, 0, 0))


if __name__ == "__main__":
    import sede_obra
    # la bandera cae con su asta; las llamas se apagan apenas se mueve lo suyo
    sede_obra.PRENDIDOS = lambda: {"bandera": (LUGARES["bandera"], True), **{n: (LUGARES[n], False) for n in ("Altar", "Humo")}}
    taller.sacar("griega_sede", armar, (1024, 1024), 6, extras=bandera, salida=etnia.carpeta(D), huella=(4, 4), obras=taller.con_obra({"sede": sede_obra}, sys.modules[__name__], F, G, O, ob))
    taller.anotar("edificios/edificio1_3.tscn", {k: v for k, v in LUGARES.items() if k != "bandera"})
