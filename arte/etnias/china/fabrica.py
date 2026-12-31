"""La fábrica china, de 3x3: los mismos lugares que la de todas las naciones (arte/edificios/fabrica.py), con lo construido a la manera de su fuerte y de
sus casas. Era lo que más fama tenía de lo chino: loza y hierro colado.
  la torre           abajo de ladrillo gris, arriba columnas rojas y ventanas de enrejado; el techo grande, de faldón y hastial, es de teja vidriada del
                     reino, con la cumbrera, las limatesas y los cuernos claros
  las chimeneas      pilares de ladrillo que se afinan, con un alero de teja de puntas levantadas debajo de la boca, como un piso de pagoda
  las alas           a dos aguas la de la fragua, a una la del carbón, de teja quemada por el humo
  los muros          ladrillo gris con su tejadillo; la puerta y las ventanas, de madera laqueada
Lo que no está acá sale del neutro, que se carga como N. Las partes que lo reemplazan llevan su mismo nombre. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import importlib.util
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import fuerte as F  # noqa: E402
import malla  # noqa: E402
import obra as O  # noqa: E402
import partes as S  # noqa: E402     la carpeta de la etnia va primero en sys.path: es el chino
import taller  # noqa: E402
from atlas import REG  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, uvr  # noqa: E402
from partes import CAL, OSCURA, PIEDRA, QUEMADA, ROJA, TEJA, mad, puesto  # noqa: E402

_de = importlib.util.spec_from_file_location("fabrica_neutra", etnia.RAIZ / "arte/edificios/fabrica.py")      # con otro nombre: este archivo también se llama fabrica
N = importlib.util.module_from_spec(_de)
_de.loader.exec_module(N)
en_el_taller = N.en_el_taller
U0, U1, V0, V1, GR, MURO_Z = N.U0, N.U1, N.V0, N.V1, N.GR, N.MURO_Z
TU0, TU1, TV0, TV1, CHO, CHE, SUR = N.TU0, N.TU1, N.TV0, N.TV1, N.CHO, N.CHE, N.SUR

LADRILLO = (.80, .755, .70)                   # más ahumado que el del fuerte
NEGRA = (.34, .40, .46)                       # laca negra: los dinteles
FAJA = (1.75, 1.66, 1.48)                     # la raya de cal que separa el color del reino de lo rojo
VIDRIADA = (1.30, 1.30, 1.30)                 # la teja del reino
ALA = 1.10                                    # hasta dónde llegan los muros de las alas


def de_teja_del_reino(m, desde, franjas=("canal", "lomera", "disco")):
    """Las tejas que se armaron desde ese vértice, del color del reino. Las cumbreras y las limatesas quedan claras."""
    for i in range(desde, len(m.P)):
        u, v = m.UV[i]
        if v < 5:
            continue
        x, y = u * 2048, (11 - v) * 2048
        for n in franjas:
            a, b, w, h = REG[n][:4]
            if b - .5 <= y <= b + h + .5 and (w >= 2048 or a <= x <= a + w):
                m.X[i] = 1.0


def revisar_huella(mallas, lugares=None, ancho=1.5, fondo=1.5):
    """Lo mismo que mira el juego: abajo nada se sale más de 0,13, ni arriba más de 0,35."""
    for n, m in mallas.items():
        x, y = (*(lugares or {}).get(n, (0, 0)), 0)[:2]
        for tope, si in ((.13, lambda z: z <= .45), (.35, lambda z: z > .45)):
            q = max(((max(abs(p.x + x) - ancho, abs(p.y + y) - fondo), tuple(round(e, 2) for e in p)) for p in m.P if si(p.z)), default=(0, 0))
            print(f"  huella de {n}: {q[0]:.3f} de {tope} en {q[1]}" + ("   SE SALE" if q[0] > tope - .004 else ""), flush=True)


@pieza
def tapia(m, o, d, L, z0, z1, tono=LADRILLO):
    """Un paño de ladrillo gris con su pie de lajas."""
    n, p = F.base(o, d)
    F.ladrillos(m, p, n, 0, L, z0, z1, tono=tono)
    if z0 < .05:
        m.viga(p(0, .040, .004), p(L, .040, .004), .050, .10, reg="losa", bisel=.14, tono=por(PIEDRA, m.r.uniform(.66, .78)), caps=False, oculta=-n)


@pieza
def tejadillo(m, o, d, L, z, medio=.125, sube=.085, tono=QUEMADA):
    """La teja que cubre un muro: dos aguas, con su hilera clara arriba. o = la línea del medio."""
    n, p = F.base(o, d)
    nu, e = max(1, round(L / (1.2 if malla.BAJO else .5))), .020
    for sg in (1, -1):
        q = lambda a, t, c=0.0: p(a, z + sube * (max(0, 1 - t) ** 1.2 + min(0, 1 - t)) + c, sg * medio * t)
        fuera = (n * sg * sube + ARRIBA * medio).normalized()
        u = m.r.randrange(S.COLUMNAS) * S.PASO
        m.grilla(lambda i, j: (q(L * i / nu, j, e), uvr("canal", u + L * i / nu, .02 + .15 * j), tono), nu, 1, hacia=fuera)
        m.cara([q(0, 1, e), q(L, 1, e), q(L, 1, -.014), q(0, 1, -.014)], [uvr("laca", .2 + a, b) for a, b in ((0, .01), (L, .01), (L, .04), (0, .04))], n * sg, OSCURA)
        k, r = max(1, int(L / S.PASO)), S.PASO * .24
        for i in range(0, k, 2 if malla.BAJO else 1):
            a, g, cc = L * (i + .5) / k, m.r.uniform(.9, 1.2), 2 if malla.BAJO else 3
            m.grilla(lambda s, j: (q(a + r * (1 - 2 * j / cc), .08 + .96 * s, e) + fuera * (r * 1.1 * (0 if j in (0, cc) else 1)), uvr("lomera", .2 + .14 * s, .008 + .125 * j / cc), por(tono, g * (.85 if j in (0, cc) else 1.15))), 1, cc, hacia=fuera)
    S.filete(m, [p(0, z + sube + .012), p(L * .5, z + sube + .008), p(L, z + sube + .012)], .030)


# ---------- los muros ----------
@en_el_taller
def muro_frente(m):
    L = CHE[0] - .20 - SUR.x
    tapia(m, SUR, (1, 0, 0), L, -.02, MURO_Z)
    tapia(m, SUR + V((L, GR, 0)), (-1, 0, 0), L, N.PISO, MURO_Z, por(LADRILLO, .85))


@en_el_taller
def muro_oeste(m):
    f = -.16
    tapia(m, (U0, V1, 0), (0, -1, 0), V1 - f, -.02, ALA, por(LADRILLO, .92))
    tapia(m, (U0, f, 0), (0, -1, 0), f - CHO[1] - .14, -.02, MURO_Z, por(LADRILLO, .92))
    tapia(m, (U0 + GR, CHO[1] + .18, 0), (0, 1, 0), f - CHO[1] - .18, N.PISO, MURO_Z, por(LADRILLO, .85))


@en_el_taller
def muros_de_atras(m):
    y = CHE[1] + .14
    tapia(m, (U1, y, 0), (0, 1, 0), .15 - y, -.02, MURO_Z)
    tapia(m, (U1 - GR, .15, 0), (0, -1, 0), .15 - y, N.PISO, MURO_Z, por(LADRILLO, .85))
    tapia(m, (U1, .15, 0), (0, 1, 0), V1 - .15, -.02, ALA + .10)
    tapia(m, (U1, V1, 0), (-1, 0, 0), U1 - TU1, -.02, ALA + .10)
    tapia(m, (TU0, V1, 0), (-1, 0, 0), TU0 - U0, -.02, ALA)
    m.cara([V((U0, V1, ALA)), V((TU0, V1, ALA)), V((TU0, V1, 1.50))], [uvr("ladrillo_gris", u, v) for u, v in ((.1, .42), (.8, .42), (.8, .02))], (0, 1, 0), LADRILLO)


@en_el_taller
def cornisa(m):
    """El tejadillo de los muros del patio."""
    y = CHE[1] + .21
    tejadillo(m, (SUR.x + .02, V0 + GR / 2, 0), (1, 0, 0), CHE[0] - .22 - SUR.x, MURO_Z)
    tejadillo(m, (U0 + GR / 2, -.20, 0), (0, -1, 0), -.20 - CHO[1] - .22, MURO_Z)
    tejadillo(m, (U1 - GR / 2, y, 0), (0, 1, 0), .12 - y, MURO_Z)


@en_el_taller
def ventanas(m):
    """Las cuatro del frente, de enrejado, con su marco de laca y el antepecho de laja."""
    n, p = F.base((0, V0, 0), (1, 0, 0))
    w, h, z = N.V_W + .035, N.V_H + .01, N.V_Z - .02
    for x in N.VENTANAS:
        S.placa(m, p, x - w / 2, x + w / 2, z, z + h, "reja", (1.35, 1.30, 1.20), .006, modulo=128)
        for s in (-1, 1):
            m.viga(p(x + s * w / 2, z, .010), p(x + s * w / 2, z + h, .010), .026, .030, arriba=n, reg="laca", bisel=0, tono=mad(m, ROJA), caps=False)
        m.viga(p(x - w / 2 - .03, z + h, .012), p(x + w / 2 + .03, z + h, .012), .036, .030, reg="laca", bisel=.14, tono=mad(m, ROJA))
        m.viga(p(x - w / 2 - .04, z - .010, .016), p(x + w / 2 + .04, z - .010, .016), .060, .030, reg="losa", bisel=.14, tono=PIEDRA)
        m.mancha(p(x, z + h + .05, .02), "hollin", .12, 0, .7)


@en_el_taller
def puerta(m):
    """Dos hojas de enrejado entre columnas, con el dintel negro y, arriba, la tabla del reino en su marco de cal."""
    n, p = F.base((N.P_X, V0, 0), (1, 0, 0))
    w, h = .32, .46
    m.cara([p(-w / 2, 0, .010), p(w / 2, 0, .010), p(w / 2, h, .010), p(-w / 2, h, .010)], [uvr("puertas", *q) for q in ((.004, .455), (.282, .455), (.282, .004), (.004, .004))], n, (1.25, 1.15, 1.05))
    for s in (-1, 1):
        m.bloque(p(s * (w / 2 + .02), .022, .03), (.080, .080, .044), "losa", .008, tono=PIEDRA, sin=("z-",))
        m.tubo(p(s * (w / 2 + .02), .04, .03), p(s * (w / 2 + .02), h + .03, .03), .026, .024, 8, reg="laca", tono=mad(m, ROJA, 1.15), caps=(False, False))
        m.torno(p(s * .035, .22, .012), [(.016, 0), (.012, .008), (.001, .012)], 6, "oro", 1.0, giro=n.to_track_quat("Z", "Y").to_matrix())
    m.viga(p(-w / 2 - .08, h + .025, .030), p(w / 2 + .08, h + .025, .030), .060, .050, reg="laca", bisel=.14, tono=NEGRA)
    m.tabla(p(-.150, h + .115, .032), p(.150, h + .115, .032), .105, .020, n, 1.25, x=1.0)
    for s in (-1, 1):
        m.viga(p(-.170, h + .115 + s * .058, .034), p(.170, h + .115 + s * .058, .034), .034, .018, reg="revoque", bisel=0, tono=FAJA)
        m.viga(p(s * .160, h + .058, .034), p(s * .160, h + .172, .034), .018, .034, arriba=n, reg="revoque", bisel=0, tono=FAJA)
    m.bloque(p(0, .012, .09), (.42, .16, .030), "losa", .008, tono=por(PIEDRA, .85), sin=("z-",))


# ---------- las chimeneas ----------
@pieza
def cana(m, c, z0, z1, s0, s1, tono):
    """Un tramo de pilar de ladrillo que se afina, de cuatro caras."""
    k = max(1, round((z1 - z0) / .40))
    for i in range(k):
        a, b = (z0 + (z1 - z0) * q / k for q in (i, i + 1))
        ra, rb = (s0 + (s1 - s0) * q / k for q in (i, i + 1))
        u = m.r.uniform(0, 4)
        for x, y in ((0, -1), (1, 0), (0, 1), (-1, 0)):
            d = V((-y, x, 0))
            q = lambda s, r, z: V((*c, z)) + V((x, y, 0)) * r + d * (s * r)
            m.cara([q(-1, ra, a), q(1, ra, a), q(1, rb, b), q(-1, rb, b)], [uvr("ladrillo_gris", u + e, v) for e, v in ((-ra + .5, .008 + b - a), (ra + .5, .008 + b - a), (rb + .5, .008), (-rb + .5, .008))], (x, y, 0), F.gasto(q(0, ra, a), tono))
            u += .7


@pieza
def anillo(m, c, s, z, h, reg="losa", tono=PIEDRA):
    m.bloque((*c, z + h / 2), (2 * s, 2 * s, h), reg, .010, tono=tono)


@pieza
def faja_del_reino(m, c, s, z, h):
    """Tablas pintadas del reino alrededor del pilar, entre dos rayas de cal."""
    for o, d, L in O.lados(2 * s, 2 * s, *c):
        n = d.cross(ARRIBA)
        for i in range(2):
            p = o + ARRIBA * (z + h * (i + .5) / 2)
            m.viga(p - d * .012, p + d * (L + .012), h / 2 - .003, .024, n, .12, reg="tabla", tono=m.r.uniform(1.0, 1.2), x=1.0, oculta=-n)
    for q in (z - .016, z + h - .010):
        anillo(m, c, s + .024, q, .026, "revoque", FAJA)


def _chimenea(m, c, alto, s0, s1, sem):
    za = alto - .66                                # de dónde sale el alero de teja
    s = lambda z: s0 + (s1 - s0) * z / alto
    anillo(m, c, s0 + .045, -.02, .075, tono=por(PIEDRA, .8))
    cana(m, c, .05, za, s0, s(za), LADRILLO)
    faja_del_reino(m, c, s(.18) + .012, .090, .200)
    faja_del_reino(m, c, s(za - .30) + .012, za - .335, .190)
    anillo(m, c, s(za) + .030, za - .060, .055, "laca", OSCURA)
    with puesto(m, *c):
        S.falda(m, s1 + .170, s1 + .170, za - .010, s1 - .010, s1 - .010, za + .165, QUEMADA, punta=.060, vuela=.020, curva=.24, sem=sem, cola=.050, cabios=False)
    desde = len(m.P)
    cana(m, c, za + .10, alto - .17, s1, s1 - .012, por(LADRILLO, .90))
    anillo(m, c, s1 + .020, za + .165, .030, "revoque", FAJA)
    anillo(m, c, s1 + .022, alto - .185, .045, "ladrillo_gris", LADRILLO)
    N.brocal(m, c, s1 + .046, .080, alto - .140, .140, (.62, .60, .57))
    N.tizne(m, desde, (*c, alto), s1 + .150, .95, .62)
    m.mancha((c[0], c[1] - s1, alto - .3), "hollin", .25, 0, .8)


@en_el_taller
def chimenea_oeste(m):
    _chimenea(m, CHO, 2.72, .185, .140, 21.0)


@en_el_taller
def chimenea_este(m):
    _chimenea(m, CHE, 2.30, .190, .150, 27.0)


# ---------- la torre y el techo grande ----------
PISO_ALTO, ALERO = 1.34, 1.94                 # donde terminan los ladrillos, y el alero del techo grande


@en_el_taller
def torre(m):
    """Abajo, ladrillo; arriba, columnas rojas con cal y enrejado, sobre una hilada de lajas."""
    w, d = TU1 - TU0, TV1 - TV0
    for k, (o, dr, L) in enumerate(O.lados(w, d, (TU0 + TU1) / 2, (TV0 + TV1) / 2)):
        tapia(m, o, dr, L, -.02 if k in (0, 2) else .9, PISO_ALTO, por(LADRILLO, .92 if k == 0 else 1.0))
    with puesto(m, (TU0 + TU1) / 2, (TV0 + TV1) / 2):
        m.bloque((0, 0, PISO_ALTO + .008), (w + .080, d + .080, .044), "losa", .010, tono=PIEDRA)
        S.cuerpo(m, w - .02, d - .02, PISO_ALTO + .028, ALERO + .05, ("vvv", "cvc", "cvc", "cvc"), riel=.30, base=False)
        for i in range(4):
            x = -w / 2 + .01 + (w - .02) * i / 3
            m.bloque((x, -d / 2 - .035, ALERO + .010), (.034, .130, .034), "revoque", 0, tono=(1.35, 1.18, .86))
    m.mancha((TU0 + .25, TV0, 1.0), "hollin", .34, 0, .75)
    m.mancha((TU1 - .10, TV0, 1.05), "hollin", .30, 0, .85)


@en_el_taller
def techo_grande(m):
    """Lo que se reconoce de lejos: la teja vidriada del reino, con sus bordes claros."""
    desde = len(m.P)
    with puesto(m, (TU0 + TU1) / 2, (TV0 + TV1) / 2):
        S.faldon_y_hastial(m, .640, .620, ALERO, .440, .315, ALERO + .185, ALERO + .680, VIDRIADA, sale=.045, punta=.110, vuela=.030, sube=.045, sem=11.0, h=.200, cola=.075)
    de_teja_del_reino(m, desde)


# ---------- las alas ----------
@en_el_taller
def ala_oeste(m):
    """El galpón del carbón y la arcilla: el frente que da al patio, con su portón oscuro."""
    y, a = -.16, U0 + GR
    tapia(m, (U0, y, 0), (1, 0, 0), TU0 - U0, N.PISO, ALA)
    m.cara([V((U0, y, ALA)), V((TU0, y, ALA)), V((TU0, y, 1.50))], [uvr("ladrillo_gris", *q) for q in ((.1, .42), (.8, .42), (.8, .02))], (0, -1, 0), LADRILLO)
    n, p = F.base((a + .10, y, 0), (1, 0, 0))
    m.cara([p(0, N.PISO, .006), p(.27, N.PISO, .006), p(.27, .62, .006), p(0, .62, .006)], [uvr("hueco", .1, .05)] * 4, n)
    for x in (-.01, .28):
        m.viga(p(x, N.PISO, .010), p(x, .62, .010), .034, .034, arriba=n, reg="laca", bisel=0, tono=mad(m, OSCURA), caps=False)
    m.viga(p(-.05, .64, .014), p(.32, .64, .014), .040, .044, reg="laca", bisel=.14, tono=OSCURA)


@en_el_taller
def techo_oeste(m):
    """Un agua de teja quemada, que cae contra el costado."""
    y0, y1, x0 = -.235, V1 + .085, U0 - .080
    f = S.agua(m, (x0, y1, ALA - .005), (x0, y0, ALA - .005), (TU0 + .01, y1, 1.530), (TU0 + .01, y0, 1.530), QUEMADA, curva=.16, punta=.035, sem=14.0, cabios=False)
    for k in (.025, .975):
        S.filete(m, [f(k, t) for t in (.0, .5, .98)], .026)


@en_el_taller
def ala_este(m):
    """El frente de la fragua."""
    tapia(m, (TU1, .15, 0), (1, 0, 0), U1 - TU1, N.PISO, ALA + .10)
    m.viga((TU1, .135, ALA + .085), (U1 + .01, .135, ALA + .085), .050, .050, reg="laca", bisel=.14, tono=OSCURA)
    m.mancha((TU1 + .44, .15, 1.0), "hollin", .34, 0, .95)


@en_el_taller
def techo_este(m):
    with puesto(m, (TU1 + U1 + .09) / 2, .50):
        S.dos_aguas(m, (U1 + .09 - TU1) / 2, .470, ALA + .080, ALA + .470, QUEMADA, ((U1 - TU1) / 2 - .046, .35, ALA + .09), sem=17.0, curva=.20, sube=.040, punta=.040, h=.13, colas=(False, True))


# ---------- el frente ----------
@en_el_taller
def alero(m, x):
    """Un agua de teja sobre dos columnas rojas."""
    y0, y1, z = V0 - .285, V0 - .005, .400
    for s in (-1, 1):
        q = (x + s * .175, y0 + .070)
        m.bloque((*q, .020), (.095, .095, .050), "losa", .010, tono=por(PIEDRA, .85), sin=("z-",))
        m.tubo((*q, .040), (*q, z), .027, .025, 8, reg="laca", tono=mad(m, ROJA, 1.12), caps=(False, False))
        m.viga((q[0], q[1], z - .012), (q[0], y1, z + .040), .030, .036, reg="laca", bisel=0, tono=OSCURA, caps=False)
    m.viga((x - .225, y0 + .070, z - .008), (x + .225, y0 + .070, z - .008), .036, .040, reg="laca", bisel=.14, tono=NEGRA)
    f = S.agua(m, (x - .260, y0, z - .005), (x + .260, y0, z - .005), (x - .245, y1, z + .135), (x + .245, y1, z + .135), TEJA, curva=.18, punta=.040, vuela=.010, sem=31.0 + x, cabios=False)
    for k in (.04, .96):
        S.limatesa(m, f, k, r=.022, cola=.040)
    S.filete(m, [f(0, .02), f(1, .02)], .024)


@en_el_taller
def mastiles(m):
    """Los dos palos pintados del dibujo, con una perla dorada."""
    for x, y, a, b in ((U0 + .10, V1 - .10, 1.05, 2.15), (TU1 + .47, V1 - .10, 1.30, 2.62)):
        m.tubo((x, y, a), (x, y, b), .024, .018, 7, tono=.95, x=1.0)
        S.bola(m, (x, y, b - .006), .024)


@en_el_taller
def loza(m):
    """La porcelana recién sacada del horno, blanca y azul, y dos tinajas grandes de ayer."""
    for x, y, r, h, t in ((-1.170, -.095, .055, .135, (1.05, 1.10, 1.12)), (-1.160, -.205, .040, .095, (.42, .62, 1.05)), (.34, -1.09, .040, .090, (1.05, 1.10, 1.12)), (.42, -1.08, .034, .085, (.42, .62, 1.05))):
        S.tinaja(m, (x, y, 0), r, h, t)


ENTERAS = (*N.ENTERAS, "tinaja", "bola", "cola_de_buho")
LUGARES = {}


def armar():
    m = Malla(1210)                                # la semilla del neutro: así lo suelto cae igual, y nada se sale de la huella
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    muro_frente(m)
    muro_oeste(m)
    muros_de_atras(m)
    cornisa(m); van("muros")
    ventanas(m)
    puerta(m); van("ventanas y puerta")
    chimenea_oeste(m)
    chimenea_este(m); van("chimeneas")
    torre(m); van("torre")
    techo_grande(m); van("techo grande")
    ala_oeste(m)
    techo_oeste(m); van("ala oeste")
    ala_este(m)
    techo_este(m); van("ala este")
    N.piso_del_patio(m)
    N.apoyos_de_la_rueda(m)
    N.artesa(m); van("piso, apoyos y artesa")
    brasas = N.fragua(m)
    N.fuelle(m)
    N.pluma(m)
    N.moldes(m); van("fragua, fuelle, pluma y moldes")
    boca = N.horno(m); van("horno")
    for x in (-.470, .478):
        alero(m, x)
    van("aleros")
    mastiles(m)
    N.carbon(m)
    N.yunque(m)
    N.toneles(m)
    N.lingotes(m)
    loza(m)
    N.lenera(m)
    N.al_pie(m); van("mástiles y lo de afuera")
    g = N.rueda()
    cuenta.append(f"rueda {g.tris}")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 4, .012)
    N.bultos.revisar(m)
    LUGARES.update({"Humo1": N.BASE @ V((*CHO, 2.72)), "Humo2": N.BASE @ V((*CHE, 2.30)), "Fragua": brasas, "Horno": boca, "FuegoFragua": brasas, "FuegoHorno": boca})
    revisar_huella({"fabrica": m})
    return {"fabrica": m, "gira_z_rueda": g}


if __name__ == "__main__":
    from armado.variante import Variante
    # sus tejas y sus tapias son muchas piezas chicas: paquetes más grandes, y sin lados de adentro donde no se ven
    obra = Variante(etnia.RAIZ / "arte/edificios/fabrica_obra.py", juntas=ENTERAS, LOSA=.42, TROZO=(.28, .18, (.80, .60)), partes={"loza": (.880, .930)}, MENUDO=(8e-3, (.48, .38)), DURA=3.3,
                    SIN_REVES=("piso_del_patio", "al_pie", "horno", "carbon", "techo_este", "chimenea_oeste", "chimenea_este"), SIN_REVES_LEJOS=("chimenea_oeste", "chimenea_este", "torre", "muros_de_atras", "muro_frente", "muro_oeste"))
    Q = obra.comun
    # en el segundo del común los mástiles quedaban parados. Para atrás y desde el principio: hacia el patio, levantaban el techo o salían despedidos
    obra.GUIONES[1] += [Q.voltea(.0, "mastiles", Q.MASTIL_OESTE, Q.h(-.3, 1), 1.0), Q.voltea(.1, "mastiles", Q.MASTIL_ESTE, Q.h(.3, 1), 1.0)]
    taller.sacar("china_fabrica", armar, (1024, 1024), 4, salida=etnia.carpeta(D), lugares={"gira_z_rueda": tuple(N.BASE @ N.RUEDA)},
                 obras=taller.con_obra({"fabrica": obra}, sys.modules[__name__], N, F, S, O, N.ob))
    for n, p in LUGARES.items():
        print("  lugar", n, *(round(e, 3) for e in taller.godot(p)))
    taller.anotar("edificios/edificio2_etnia6.tscn", LUGARES)
