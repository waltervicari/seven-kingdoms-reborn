"""La fábrica japonesa, de 3x3: los mismos lugares que la de todas las naciones (arte/edificios/fabrica.py), con lo construido a la manera de su fuerte y de
sus casas. Es una ferrería (tatara): una casa muy alta de techo grande, para que el calor suba y no la prenda fuego.
  la torre           piedra calzada, tablas ahumadas y cal; el techo grande, de faldón y hastial, es de teja del reino con el caballete gris
  las chimeneas      torrecitas de respiro: pie de piedra en talud, yeso entre postes oscuros y, arriba, la boca tapada por un techito de cuatro aguas
  las alas           de paja gruesa con sus palos cruzados la de la fragua, de teja gris la del carbón
  los muros          zócalo de piedra, yeso blanco entre postes y su tejadillo gris
Lo que no está acá sale del neutro, que se carga como N. Las partes que lo reemplazan llevan su mismo nombre. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import importlib.util
import pathlib
import sys
from contextlib import contextmanager

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import casas as C  # noqa: E402
import fuerte as F  # noqa: E402
import malla  # noqa: E402
import obra as O  # noqa: E402
import partes as J  # noqa: E402     la carpeta de la etnia va primero en sys.path: es el japonés
import taller  # noqa: E402
import viviendas as W  # noqa: E402
from atlas import REG  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, uvr  # noqa: E402
from partes import CENIZA, PIEDRA, mad, puesto  # noqa: E402

_de = importlib.util.spec_from_file_location("fabrica_neutra", etnia.RAIZ / "arte/edificios/fabrica.py")      # con otro nombre: este archivo también se llama fabrica
N = importlib.util.module_from_spec(_de)
_de.loader.exec_module(N)
en_el_taller = N.en_el_taller
U0, U1, V0, V1, GR, MURO_Z = N.U0, N.U1, N.V0, N.V1, N.GR, N.MURO_Z
TU0, TU1, TV0, TV1, CHO, CHE, SUR = N.TU0, N.TU1, N.TV0, N.TV1, N.CHO, N.CHE, N.SUR

J.TRAMOS, J.CARAS, J.FALTAN = 3, 3, 0.0
AHUMADA = (.33, .27, .235)                    # la madera de afuera, oscura
BLANCO = (1.86, 1.78, 1.62)
PAJA = (.86, .82, .76)
DEL_REINO = (1.10, 1.10, 1.10)                # la teja que se pinta
GRIS = (.62, .625, .645)
ZOCALO, ALA = .34, 1.08                       # el alto de la piedra, y hasta dónde llegan los muros de las alas


@contextmanager
def tejas_del_reino():
    """Los techos que se arman adentro van con la teja del color del reino y los caballetes grises."""
    antes = J.agua, J.lomo, J.caballete

    def agua(m, *a, **k):
        desde = len(m.P)
        f = antes[0](m, *a, **k)
        for i in range(desde, len(m.P)):
            u, v = m.UV[i]
            x, y = u * 2048, (11 - v) * 2048
            if v > 5 and any(b - .5 <= y <= b + h + .5 and (w >= 2048 or c <= x <= c + w) for c, b, w, h in (REG[n][:4] for n in ("kawara", "tapa", "disco"))):
                m.X[i] = 1.0
        return f
    J.agua, J.lomo = agua, lambda m, pts, r=.030, tono=CENIZA, alza=.0: antes[1](m, pts, r, CENIZA, alza)
    J.caballete = lambda m, a, b, **k: antes[2](m, a, b, **{**k, "tono": CENIZA})
    try:
        yield
    finally:
        J.agua, J.lomo, J.caballete = antes


def revisar_huella(mallas, lugares=None, ancho=1.5, fondo=1.5):
    """Lo mismo que mira el juego: abajo nada se sale más de 0,13, ni arriba más de 0,35."""
    for n, m in mallas.items():
        x, y = (*(lugares or {}).get(n, (0, 0)), 0)[:2]
        for tope, si in ((.13, lambda z: z <= .45), (.35, lambda z: z > .45)):
            q = max(((max(abs(p.x + x) - ancho, abs(p.y + y) - fondo), tuple(round(e, 2) for e in p)) for p in m.P if si(p.z)), default=(0, 0))
            print(f"  huella de {n}: {q[0]:.3f} de {tope} en {q[1]}" + ("   SE SALE" if q[0] > tope - .004 else ""), flush=True)


@pieza
def tapia(m, o, d, L, z1, postes, z0=ZOCALO, talud=.045, piedra=True):
    """Un paño de muro: abajo piedras calzadas, encima yeso blanco entre postes oscuros. o = la esquina."""
    n, p = F.base(o, d)
    if piedra:
        F.ishigaki(m, o, d, L, z0, 2, talud, ancho=(.15, .30), borde=0)
    J.placa(m, p, 0, L, z0 - .01, z1, "revoque", BLANCO, u=m.r.uniform(0, 4.5 - L))
    for z in (z0 + .012, z1 - .016):
        m.viga(p(0, z, .008), p(L, z, .008), .034, .036, reg="cepillada", bisel=.14, tono=mad(m, AHUMADA), caps=False, oculta=-n)
    for i in range(postes + 1):
        x = min(L - .016, max(.016, L * i / postes))
        m.viga(p(x, z0, .006), p(x, z1, .006), .034, .034, arriba=n, reg="cepillada", bisel=.14, tono=mad(m, AHUMADA), caps=False)


def tapa(m, o, d, L, z):
    F.tejadillo(m, o, d, L, z, medio=.125, sube=.080, tono=GRIS, falta=0, tapado=0)


# ---------- los muros ----------
@en_el_taller
def muro_frente(m):
    L = CHE[0] - .20 - SUR.x
    tapia(m, SUR, (1, 0, 0), L, MURO_Z, 6)
    tapia(m, SUR + V((L, GR, 0)), (-1, 0, 0), L, MURO_Z, 3, N.PISO + .1, piedra=False)


@en_el_taller
def muro_oeste(m):
    f = -.16
    tapia(m, (U0, V1, 0), (0, -1, 0), V1 - f, ALA, 4)
    tapia(m, (U0, f, 0), (0, -1, 0), f - CHO[1] - .14, MURO_Z, 2, talud=.0)
    tapia(m, (U0 + GR, CHO[1] + .18, 0), (0, 1, 0), f - CHO[1] - .18, MURO_Z, 1, N.PISO + .1, piedra=False)


@en_el_taller
def muros_de_atras(m):
    y = CHE[1] + .14
    tapia(m, (U1, y, 0), (0, 1, 0), .15 - y, MURO_Z, 3)
    tapia(m, (U1 - GR, .15, 0), (0, -1, 0), .15 - y, MURO_Z, 2, N.PISO + .1, piedra=False)
    tapia(m, (U1, .15, 0), (0, 1, 0), V1 - .15, ALA, 3)
    tapia(m, (U1, V1, 0), (-1, 0, 0), U1 - TU1, ALA, 3)
    tapia(m, (TU0, V1, 0), (-1, 0, 0), TU0 - U0, ALA, 3)
    m.cara([V((U0, V1, ALA)), V((TU0, V1, ALA)), V((TU0, V1, 1.48))], [uvr("piso", u, v) for u, v in ((.1, .29), (.8, .29), (.8, .02))], (0, 1, 0), por(AHUMADA, 1.3))
    F.esquina(m, U1, V1, 1, 1, ZOCALO, 3, .045, k=.6)
    F.esquina(m, U0, V1, -1, 1, ZOCALO, 3, .045, k=.6)


@en_el_taller
def cornisa(m):
    """El tejadillo de los muros del patio."""
    y = CHE[1] + .21
    tapa(m, (SUR.x + .02, V0 + GR / 2, 0), (1, 0, 0), CHE[0] - .22 - SUR.x, MURO_Z)
    tapa(m, (U0 + GR / 2, -.20, 0), (0, -1, 0), -.20 - CHO[1] - .22, MURO_Z)
    tapa(m, (U1 - GR / 2, y, 0), (0, 1, 0), .12 - y, MURO_Z)


@en_el_taller
def ventanas(m):
    """Las cuatro del frente, de barrotes gruesos sobre lo oscuro."""
    n, p = F.base((0, V0, 0), (1, 0, 0))
    w, h, z = N.V_W + .035, N.V_H, N.V_Z
    for x in N.VENTANAS:
        J.placa(m, p, x - w / 2, x + w / 2, z, z + h, "celosia", (1.0, .95, .90), .012)
        for s in (-1, 1):
            m.viga(p(x - w / 2 - .02, z + h / 2 + s * h / 2, .016), p(x + w / 2 + .02, z + h / 2 + s * h / 2, .016), .030, .024, reg="cepillada", bisel=0, tono=por(AHUMADA, 1.15))
        m.mancha(p(x, z + h + .05, .02), "hollin", .12, 0, .8)


@en_el_taller
def puerta(m):
    """La puerta corrida de tablas, a medio abrir, y la cortina del reino colgada del dintel."""
    n, p = F.base((N.P_X, V0, 0), (1, 0, 0))
    w, h = .32, .50
    m.cara([p(a, b, .050) for a, b in ((-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h))], [uvr("hueco", .1, .05)] * 4, n, (.9, .9, .9))
    J.placa(m, p, .0, w / 2, .0, h, "piso", por(AHUMADA, 1.7), .058, parada=True)
    for s in (-1, 1):
        m.viga(p(s * (w / 2 + .015), 0, .040), p(s * (w / 2 + .015), h + .02, .040), .050, .060, arriba=n, reg="cepillada", bisel=.16, tono=AHUMADA, caps=False)
    m.viga(p(-w / 2 - .08, h + .030, .045), p(w / 2 + .08, h + .030, .045), .072, .056, reg="cepillada", bisel=.16, tono=por(AHUMADA, 1.1))
    J.cortina(m, p(0, h - .004, .085), (1, 0, 0), .30, .170, 3, 1.15)
    m.bloque(p(0, .012, .10), (.42, .16, .036), "roca", .012, tono=(1.0, .96, .90), sin=("z-",))


# ---------- las chimeneas ----------
def _chimenea(m, c, alto, s0, s1, sem):
    zb = alto - .56                                # hasta dónde llega la pared
    with puesto(m, *c):
        J.pie_de_cantera(m, 2 * s0 - .05, 2 * s0 - .05, .46, .026, tono=por(PIEDRA, .84), hiladas=3)
        s, k = s1 + .010, max(1, round((zb - .46) / .55))
        for i in range(k):                         # los pisos de yeso, con su solera
            a, b = (.46 + (zb - .46) * q / k for q in (i, i + 1))
            J.cuerpo(m, 2 * s, 2 * s, a, b, ("cc",) * 4, cal=BLANCO, tono=AHUMADA, poste=.034, solera=.036)
        for z, h in ((.470, .150), (zb - .300, .200)):      # las dos fajas del reino, de tablas, entre listones oscuros
            for o, d, L in O.lados(2 * s + .030, 2 * s + .030):
                n = d.cross(ARRIBA)
                for i in range(2):
                    p = o + ARRIBA * (z + h * (i + .5) / 2)
                    m.viga(p - d * .012, p + d * (L + .012), h / 2 - .003, .024, n, .12, reg="tabla", tono=m.r.uniform(1.0, 1.2), x=1.0, oculta=-n)
                for q in (z - .014, z + h + .010):
                    m.viga(o + ARRIBA * q - d * .024 + n * .008, o + d * (L + .024) + ARRIBA * q + n * .008, .040, .026, reg="cepillada", bisel=0, tono=AHUMADA)
        m.bloque((0, 0, zb + .010), (2 * s + .090, 2 * s + .090, .036), "cepillada", .008, tono=AHUMADA)
        q = s1 - .020
        desde = len(m.P)
        m.bloque((0, 0, zb + .10), (2 * q - .02, 2 * q - .02, .20), "hueco", 0, tono=(.8, .8, .8), sin=("z-", "z+"))
        for x in (-1, 1):
            for y in (-1, 1):
                m.viga((x * q, y * q, zb), (x * q, y * q, zb + .215), .036, .036, arriba=(1, 0, 0), reg="cepillada", bisel=0, tono=AHUMADA, caps=False)
        for o, d, L in O.lados(2 * q, 2 * q):      # las tablillas del respiro
            for z in (.05, .11):
                m.viga(o + ARRIBA * (zb + z), o + d * L + ARRIBA * (zb + z), .030, .012, reg="cepillada", bisel=0, tono=por(AHUMADA, 1.3), caps=False)
        J.cuatro_aguas(m, s1 + .185, s1 + .155, zb + .195, alto - .10, GRIS, sem=sem, punta=.040, curva=.24, placa=.10)
        N.tizne(m, desde, (0, 0, zb + .20), s1 + .18, .75, .8)
    m.mancha((c[0], c[1] - s1, zb), "hollin", .22, 0, .7)


@en_el_taller
def chimenea_oeste(m):
    _chimenea(m, CHO, 2.72, .185, .150, 21.0)


@en_el_taller
def chimenea_este(m):
    _chimenea(m, CHE, 2.30, .200, .155, 27.0)


# ---------- la torre y el techo grande ----------
PISO_ALTO, ALERO = 1.24, 1.93                 # donde termina lo de piedra, y el alero del techo grande


@en_el_taller
def torre(m):
    """Abajo, piedra calzada; arriba, las tablas quemadas y la cal de su fuerte, con ventanas de barrotes."""
    w, d = TU1 - TU0, TV1 - TV0
    for k, (o, dr, L) in enumerate(O.lados(w, d, (TU0 + TU1) / 2, (TV0 + TV1) / 2)):
        if k in (0, 2):
            F.ishigaki(m, o, dr, L, PISO_ALTO, 6, .020, ancho=(.16, .32), borde=0)
        else:
            m.cara([o + dr * a + ARRIBA * z for a, z in ((0, .9), (L, .9), (L, PISO_ALTO), (0, PISO_ALTO))], [uvr("cantera", .1 + a, .02 + b) for a, b in ((0, .34), (L, .34), (L, 0), (0, 0))], dr.cross(ARRIBA), PIEDRA)
    m.bloque(((TU0 + TU1) / 2, (TV0 + TV1) / 2, PISO_ALTO + .008), (w + .080, d + .080, .044), "cepillada", .010, tono=por(AHUMADA, 1.1))
    F.cuerpo_blanco(m, w, d, PISO_ALTO + .02, ALERO + .05, ([(.30, .17), (.70, .17)], [(.5, .22)], [(.3, .16), (.7, .16)], [(.5, .22)]), (TU0 + TU1) / 2, (TV0 + TV1) / 2, .34, .56)
    m.mancha((TU0 + .25, TV0, 1.0), "hollin", .34, 0, .75)
    m.mancha((TU1 - .10, TV0, 1.05), "hollin", .30, 0, .85)


@en_el_taller
def techo_grande(m):
    """Lo que se reconoce de lejos: la teja del reino, con los caballetes grises y su placa en cada punta."""
    with puesto(m, (TU0 + TU1) / 2, (TV0 + TV1) / 2), tejas_del_reino():
        J.irimoya(m, .650, .630, ALERO, .440, .300, ALERO + .190, ALERO + .640, DEL_REINO, sale=.060, escalon=.030, punta=.035, sem=11.0, tabla=por(AHUMADA, 1.5), placa=.17, cabios=False)


# ---------- las alas ----------
@en_el_taller
def ala_oeste(m):
    """El galpón del carbón y la arcilla: el frente de tablas que da al patio, con su portón oscuro."""
    y, a = -.16, U0 + GR
    n, p = F.base((U0, y, 0), (1, 0, 0))
    for i in range(3):
        J.placa(m, p, (TU0 - U0) * i / 3, (TU0 - U0) * (i + 1) / 3, N.PISO, ALA, "piso", por(AHUMADA, m.r.uniform(1.1, 1.4)), parada=True)
    m.cara([V((U0, y, ALA)), V((TU0, y, ALA)), V((TU0, y, 1.48))], [uvr("piso", *q) for q in ((.1, .29), (.8, .29), (.8, .02))], (0, -1, 0), por(AHUMADA, 1.3))
    m.viga(p(0, ALA, .010), p(TU0 - U0, ALA, .010), .034, .040, reg="cepillada", bisel=.14, tono=AHUMADA, oculta=-n)
    n, p = F.base((a + .10, y, 0), (1, 0, 0))
    m.cara([p(0, N.PISO, .006), p(.27, N.PISO, .006), p(.27, .62, .006), p(0, .62, .006)], [uvr("hueco", .1, .05)] * 4, n)
    for x in (-.01, .28):
        m.viga(p(x, N.PISO, .010), p(x, .62, .010), .034, .034, arriba=n, reg="cepillada", bisel=0, tono=AHUMADA, caps=False)
    m.viga(p(-.05, .64, .014), p(.32, .64, .014), .040, .044, reg="cepillada", bisel=.14, tono=AHUMADA)


@en_el_taller
def techo_oeste(m):
    """Un agua de teja gris, que cae contra el costado."""
    y0, y1, x0 = -.235, V1 + .085, U0 - .090
    f = J.agua(m, (x0, y1, ALA - .005), (x0, y0, ALA - .005), (TU0 + .01, y1, 1.500), (TU0 + .01, y0, 1.500), GRIS, curva=.12, punta=.018, sem=14.0, cabios=False)
    for k in (.030, .970):
        J.lomo(m, [f(k, t) for t in (.02, .5, .97)], .030, GRIS, .008)


@en_el_taller
def ala_este(m):
    """El frente de la fragua: piedra, que ahí hay fuego, y arriba una faja de yeso."""
    F.ishigaki(m, (TU1, .15, 0), (1, 0, 0), U1 - TU1, .88, 4, .0, ancho=(.16, .30), borde=0)
    tapia(m, (TU1, .15, 0), (1, 0, 0), U1 - TU1, ALA, 3, .88, piedra=False)
    m.mancha((TU1 + .44, .15, 1.0), "hollin", .34, 0, .95)


@en_el_taller
def techo_este(m):
    """Paja gruesa, con el caballete a lo largo del frente y el hastial de tablas al este."""
    cx, cy = (TU1 + U1) / 2, .50
    q = [(cy - .35, ALA - .01), (cy + .35, ALA - .01), (cy, 1.485)]
    m.cara([V((U1 - .004, y, z)) for y, z in q], [uvr("piso", .1 + y, .28 - (z - ALA) * .6) for y, z in q], (1, 0, 0), por(AHUMADA, 1.5))
    with puesto(m, cx + .030, cy, 0, 90):
        t = C.techo_paja(m, .70, .70, ALA - .015, 1.12, alero=.110, hastial=.085, hund=.018, tono=PAJA, sem=7.6, esp=.090, nuevo=.15)
    with puesto(m, cx + .030, cy):
        W.palos_cruzados(m, t.sobre(0, 0) + .010, .62, 4, .15, (.80, .68, .56))


# ---------- el frente ----------
@en_el_taller
def alero(m, x):
    """Un agua de tablas apretadas con piedras, sobre dos postes."""
    y0, y1, z = V0 - .285, V0 - .005, .400
    for s in (-1, 1):
        q = (x + s * .180, y0 + .070)
        m.bloque((*q, .016), (.100, .095, .050), "roca", .014, tono=(1.0, .96, .90), sin=("z-",))
        m.viga((*q, .036), (*q, z), .046, .046, arriba=(1, 0, 0), reg="cepillada", bisel=.16, tono=mad(m, AHUMADA), caps=False)
        m.viga((q[0], q[1], z - .010), (q[0], y1, z + .070), .036, .040, reg="cepillada", bisel=0, tono=AHUMADA, caps=False)
    m.viga((x - .235, y0 + .070, z - .006), (x + .235, y0 + .070, z - .006), .044, .044, reg="cepillada", bisel=.14, tono=por(AHUMADA, 1.15))
    f = J.agua(m, (x - .265, y0, z + .004), (x + .265, y0, z + .004), (x - .255, y1, z + .130), (x + .255, y1, z + .130), GRIS, curva=.10, punta=.012, sem=31.0 + x, cabios=False)
    for k in (.05, .95):
        J.lomo(m, [f(k, t) for t in (.03, .97)], .026, GRIS, .008)
    J.lomo(m, [f(0, .03), f(1, .03)], .030, GRIS, .006)


@en_el_taller
def mastiles(m):
    """Los dos palos pintados del dibujo: con la bandera larga de la ferrería, el de atrás."""
    for x, y, a, b in ((U0 + .10, V1 - .10, 1.05, 2.15), (TU1 + .47, V1 - .10, 1.20, 2.62)):
        m.tubo((x, y, a), (x, y, b), .024, .018, 7, tono=.95, x=1.0)
        m.torno((x, y, b - .004), [(.022, 0), (.026, .012), (.014, .030), (.001, .040)], 7, "hierro", 1.2)


@en_el_taller
def loza(m):
    """Vasijas de barro ahumado, enfriándose al lado de la boca del horno."""
    for x, y, r in ((-1.170, -.095, .058), (-1.160, -.205, .042)):
        t = m.r.uniform(.9, 1.1)
        m.torno((x, y, 0), [(r * .60, 0), (r, r * .8), (r * 1.02, r * 1.5), (r * .74, r * 2.0), (r * .56, r * 2.1), (r * .66, r * 2.35), (r * .50, r * 2.3)], 11, "sillar", (.62 * t, .46 * t, .38 * t))


@en_el_taller
def lenera(m):
    """Los fardos de paja para el horno, contra el costado."""
    W.fardos(m, U0 - .16, .74, 90, 3)


ENTERAS = (*N.ENTERAS, "oni")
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
    lenera(m)
    N.al_pie(m); van("mástiles y lo de afuera")
    g = N.rueda()
    cuenta.append(f"rueda {g.tris}")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 4, .012)
    N.bultos.revisar(m)
    LUGARES.update({"Humo1": N.BASE @ V((*CHO, 2.42)), "Humo2": N.BASE @ V((*CHE, 2.00)), "Fragua": brasas, "Horno": boca, "FuegoFragua": brasas, "FuegoHorno": boca})
    revisar_huella({"fabrica": m})
    return {"fabrica": m, "gira_z_rueda": g}


if __name__ == "__main__":
    from armado.variante import Variante
    # sus tejas y sus tapias son muchas piezas chicas: paquetes más grandes, y sin lados de adentro donde no se ven
    obra = Variante(etnia.RAIZ / "arte/edificios/fabrica_obra.py", juntas=ENTERAS, LOSA=.42, TROZO=(.28, .18, (.80, .60)), partes={"loza": (.880, .930)}, MENUDO=(9e-3, (.54, .38)), DURA=3.3,
                    SIN_REVES=("piso_del_patio", "al_pie", "horno", "carbon", "techo_este", "chimenea_oeste", "chimenea_este"), SIN_REVES_LEJOS=("chimenea_oeste", "chimenea_este", "torre", "muros_de_atras", "muro_frente", "muro_oeste"))
    Q = obra.comun
    # en el segundo del común los mástiles quedaban parados. Para atrás y desde el principio: hacia el patio, levantaban el techo o salían despedidos
    obra.GUIONES[1] += [Q.voltea(.0, "mastiles", Q.MASTIL_OESTE, Q.h(-.3, 1), 1.0), Q.voltea(.1, "mastiles", Q.MASTIL_ESTE, Q.h(.3, 1), 1.0)]
    taller.sacar("japonesa_fabrica", armar, (1024, 1024), 4, salida=etnia.carpeta(D), lugares={"gira_z_rueda": tuple(N.BASE @ N.RUEDA)},
                 obras=taller.con_obra({"fabrica": obra}, sys.modules[__name__], N, C, F, J, W, O, N.ob))
    for n, p in LUGARES.items():
        print("  lugar", n, *(round(e, 3) for e in taller.godot(p)))
    taller.anotar("edificios/edificio2_etnia7.tscn", LUGARES)
