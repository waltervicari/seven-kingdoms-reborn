"""Las casas del pueblo vikingo y lo que hay alrededor. Son nueve: cuatro chicas, tres medianas y dos altas.

La silueta es la de los dibujos de 1997 (VI-1-1 a VI-3-4 y la sede): casas bajas y anchas, de piedra gris, con un techo tostado y redondeado que baja casi
hasta el suelo, sogas oscuras cruzadas con piedras blancas en las puntas, el agujero del humo en la cumbrera, y en las grandes los palos claros cruzados.
El color del reino va en sogas y escudos, como en la sede, y en una casa de cada tamaño.

Cada parte está en partes.py. Frente al sur (-Y), centro de la base en el origen, y se modela un 11 % más grande de lo que queda (etnia.ESCALA). De alero
a alero, hasta 1,16 x 1,16 (la alta, 1,38). La cara del este se ve tanto como el frente. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
from mathutils import Matrix  # noqa: E402

import casas as C  # noqa: E402
import comunes as K  # noqa: E402
import malla  # noqa: E402
import objetos as ob  # noqa: E402
import obra as O  # noqa: E402
import partes as Q  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, uvr  # noqa: E402
from partes import BREA, PALO, ROBLE  # noqa: E402

RUBIO, TOSTADO, PAJIZO = (1.14, 1.06, .95), (.98, .85, .72), (1.08, .97, .83)      # el centeno: nuevo, viejo y a mitad de camino
LAJA, LAJA_PARDA, LAJA_CLARA = (1.24, 1.25, 1.28), (1.24, 1.20, 1.16), (1.42, 1.42, 1.43)
CUERO, TURBA = (1.12, 1.08, 1.02), (1.16, 1.12, 1.0)
REINO = dict(reg="manto", tono=(1.12, 1.12, 1.12), r=.019)      # las sogas del color del reino, gruesas, como en la sede
AL_ESTE = Matrix.Rotation(math.pi / 2, 4, "Z")                  # lo que se arma con la cumbrera de sur a norte queda de oeste a este
PUERTA = {"arco": False, "tono": 1.05}


class Acostada:
    """with Acostada(m): lo de adentro queda con la cumbrera de oeste a este: lo que miraba al este (+X) pasa a mirar al norte, y lo que miraba al oeste, al sur."""

    def __init__(s, m, dy=0.0):
        s.m, s.dy = m, dy

    def __enter__(s):
        s.M = s.m.M
        s.m.M = s.M @ Matrix.Translation((0, s.dy, 0)) @ AL_ESTE

    def __exit__(s, *_):
        s.m.M = s.M


# ---------- una planta ----------
def chica_sogas():
    """La de los dibujos 13 y 14: piedra gris, la puerta en la punta y el techo tostado, atado con sogas negras y piedras blancas."""
    m = Malla(4101)
    m.madera = ROBLE
    w, d = .78, .94
    pts = Q.contorno(w, d, .05, .08)
    L0 = pts[1][0] - pts[0][0]
    Q.muros(m, pts, [.52] + [.47] * 5 + [.52] + [.47] * 5, tono=LAJA, huecos={0: [("p", L0 / 2 - .115, 0, .23, .40, PUERTA)], 3: [("v", .10, .20, .12, .12, {"postigos": False})]})
    T = Q.techo_casco(m, .98, 1.14, .33, .90, "centeno", RUBIO, n=4.0, cumbre=.64, panza=.46, visera=((-90, .16, 8),), sem=1.0)
    for y in (-.30, .02, .33):
        Q.cruza(m, T, y, y * .62, y)
    Q.por_la_cumbrera(m, T)
    Q.salida_de_humo(m, T, -.06)
    C.pie(m, w, d, (("barril", (.49, -.40, 0)),))
    return C.cerrar(m, 1.0)


def chica_escudos():
    """La que lleva el color del reino: acostada, como en los dibujos 11 y 12, con las sogas teñidas y un escudo a cada lado de la puerta."""
    m = Malla(4102)
    m.madera = ROBLE
    w, d = .76, .98
    with Acostada(m, .03):                        # el oeste de la casa queda al frente
        pts = Q.contorno(w, d, .05, .08)
        Q.muros(m, pts, .48, tono=LAJA_PARDA, huecos={3: [("v", .10, .20, .12, .12, {"postigos": False})], 9: [("p", .173, 0, .23, .40, PUERTA)]})
        T = Q.techo_casco(m, .96, 1.15, .33, .88, "centeno", TOSTADO, n=4.0, cumbre=.66, panza=.46, visera=((180, .17, 14),), sem=2.0)
        for y, y1 in ((-.36, -.20), (.36, .20)):
            Q.cruza(m, T, y, y1, y, **REINO)
        for a, b in ((-.36, .08), (.36, -.08)):
            Q.cruza(m, T, a, b, a, peso=0, cuelga=0, **REINO)
        Q.por_la_cumbrera(m, T, **REINO)
        Q.salida_de_humo(m, T, .02)
    for x in (-.29, .29):
        Q.rodela(m, (x, .03 - w / 2 - .035, .27), (0, -1, .10), .095)
    C.pie(m, w + .16, d - .16, (("lena", (.46, -.46, 0), 0, .18, 4, .022),))
    return C.cerrar(m, 2.0)


def chica_turba():
    """De turba: las paredes gordas de tepes sobre un pie de piedra, el techo con el pasto seco y la corteza de abedul que asoma, y el frente de tablas."""
    m = Malla(4103)
    m.madera = ROBLE
    w, d = .72, .92
    T = Q.techo_lomo(m, 1.06, 1.08, .20, .88, "turba", TURBA, bombeo=.09, arco=.07, panza=.42, esp=.085, forro="abedul", sem=3.0)
    paredes_de_turba(m, w, d, .36)
    for y, fr in ((-d / 2, 1), (d / 2, -1)):
        o, dr = V((-fr * w / 2, y, 0)), V((fr, 0, 0))
        perfil = lambda x, y=y, fr=fr: T.perfil(fr * (x - w / 2), y) - .01
        m.muro(o, dr, w, .90, "tabla", [(w / 2 - .12, .0, .24, .40)] if fr > 0 else [], paso=.09, tono=ROBLE, corte=perfil)
        n = dr.cross(ARRIBA)
        for x in (.02, w / 2 - .155, w / 2 + .155, w - .02) if fr > 0 else (.02, w / 2, w - .02):
            m.viga(o + dr * x + n * .012, o + dr * x + n * .012 + ARRIBA * perfil(x), .034, .044, arriba=dr, tono=por(ROBLE, 1.2), caps=False)
        m.viga(o + n * .014 + ARRIBA * .455, o + dr * w + n * .014 + ARRIBA * .455, .036, .044, tono=por(ROBLE, 1.2), caps=False)
    C.puerta(m, V((-w / 2, -d / 2, 0)), V((1, 0, 0)), w / 2 - .12, 0, .24, .40, **PUERTA)
    y = -.54
    Q.tijeras(m, y, .74, .37, .845, x=0, sobra=.14, tono=PALO, tallada=True, s=.052)
    Q.salida_de_humo(m, T, .10, tapa=False)
    for _ in range(4 if malla.BAJO else 16):
        a, s = m.r.uniform(-.45, .45), m.r.uniform(-.9, .9)
        ob.yuyo(m, T.sobre(a, s)[0], m.r.uniform(.05, .09), 5)
    C.pie(m, w + .16, d, (("saco", (-.30, -.56, 0)),), yuyos=20)
    return C.cerrar(m, 3.0)


@pieza
def paredes_de_turba(m, w, d, z):
    """Los costados: una fila de piedras abajo y los tepes encima, más anchos en el pie."""
    for sg in (-1, 1):
        o, dr = V((sg * (w / 2 + .11), -sg * (d / 2 + .02), 0)), V((0, sg, 0))
        m.muro(o, dr, d + .04, .13, "lajas", tono=LAJA_PARDA)
        a, b = o - V((sg * .02, 0, 0)), o + dr * (d + .04) - V((sg * .02, 0, 0))
        u, k = m.r.uniform(0, 3), 3 if malla.BAJO else 8

        def f(i, j):
            p = a.lerp(b, i / k) + V((-sg * .07 * j / 2, 0, .12 + (z - .12) * j / 2))
            return p + V((sg * .012 * malla.ruido(p, 6, 2), 0, 0)), uvr("turba", u + d * i / k, .30 + .28 * (1 - j / 2)), por(TURBA, .80)
        m.grilla(f, k, 2, hacia=(sg, 0, .2))
        for y, e in ((-d / 2 - .02, -1), (d / 2 + .02, 1)):      # el corte de la pared, a los lados del frente
            x0, x1 = sg * (w / 2 - .02), sg * (w / 2 + .11)
            m.cara([V((x0, y, 0)), V((x1, y, 0)), V((x1, y, .13)), V((x0, y, .13))], [uvr("lajas", *q) for q in ((1, .5), (1.13, .5), (1.13, .37), (1, .37))], (0, e, 0), LAJA_PARDA)
            m.cara([V((x0, y, .13)), V((x1, y, .13)), V((x1 - sg * .08, y, z)), V((x0, y, z))], [uvr("turba", *q) for q in ((1, .6), (1.13, .6), (1.05, .36), (1, .36))], (0, e, 0), por(TURBA, .80))


def chica_bote():
    """La del pescador: un bote viejo dado vuelta sobre paredes de piedra. En las Shetland y las Orkney, islas de los vikingos, todavía se hace."""
    m = Malla(4104)
    m.madera = ROBLE
    pts = [(-.25, -.42), (.25, -.42), (.40, -.17), (.41, .17), (.25, .42), (-.25, .42), (-.41, .17), (-.40, -.17)]
    Q.muros(m, pts, .50, tono=LAJA_CLARA, huecos={0: [("p", .14, 0, .22, .39, PUERTA)], 2: [("v", .10, .20, .13, .12, {"abre": "izq"})]}, talud=.02)
    Q.casco(m, 1.16, 1.04, .47, .43, 6, (.98, .97, .95), arriba=True, afina=2.6, quilla=(.80, .66, .54), roda=.10, caida=2.8, remiendos=((1, 2), (-1, 4)))
    for y in (-.22, .24):                         # dos sogas y sus piedras: el bote no se vuela
        soga_del_bote(m, y)
    m.mancha((0, .30, .86), "hollin", .10, 0, .8)
    remos(m)
    C.pie(m, .80, .84, (("cajon", (-.42, -.42, 0), .11, .08, .3),))
    return C.cerrar(m, 4.0)


@pieza
def soga_del_bote(m, y, W=1.04, z=.47, alto=.43):
    k = 4 if malla.BAJO else 9
    w = W / 2 * (1 - abs(2 * y / 1.16) ** 2.6)
    h = alto * (1 - abs(2 * y / 1.16) ** 2.8 * .93)
    pts = []
    for i in range(-k, k + 1):
        p = abs(i) / k
        x = (w + .030) * math.sin(math.pi / 2 * p) ** .82 * (1 if i > 0 else -1)
        pts.append((V((x if i else 0, y, z + (h + .045) * (math.cos(math.pi / 2 * p) ** .86 if p < 1 else 0) - (.05 if p == 1 else 0))), V((math.sin(math.pi / 2 * p) * (1 if i > 0 else -1), 0, math.cos(math.pi / 2 * p) + .05)).normalized()))
    Q.soga(m, pts)
    for sg in (-1, 1):
        Q.piedra(m, (sg * (w + .035), y, z - .08), .050)


@pieza
def remos(m):
    """Dos remos y un ancla apoyados contra la pared del este."""
    for y in (-.02, .10):
        a, b = V((.55, y, .0)), V((.47, y + .30, .50))
        m.tubo(a, b, .010, .011, 5, tono=1.3)
        m.viga(a, a.lerp(b, .30), .012, .044, arriba=V((0, 1, .2)), reg="tabla", bisel=.1, tono=1.35)


# ---------- dos plantas ----------
def media_pieles():
    """La de los dibujos 21 y 22: acostada, el techo de pieles cosidas, claro y liso, con sogas negras que se abren desde la cumbrera y el tragaluz al frente."""
    m = Malla(4105)
    m.madera = ROBLE
    w, d = .90, 1.00
    with Acostada(m, .02):
        pts = Q.contorno(w, d, .05, .09)
        Q.muros(m, pts, .56, tono=LAJA, huecos={3: [("v", .10, .24, .13, .14, {"postigos": False})], 9: [("p", .02, 0, .25, .46, PUERTA), ("v", .42, .24, .12, .13, {"postigos": False})]}, sueltas=14)
        T = Q.techo_casco(m, 1.06, 1.16, .42, 1.12, "cuero", CUERO, n=4.4, cumbre=.68, arco=.03, panza=.42, esp=.040, canto="cuero", visera=((180, .12, 5),), sem=5.0, mechas=0, bulto=.020)
        for y, y1 in ((-.42, -.24), (-.13, -.08), (.15, .10), (.42, .24)):
            Q.cruza(m, T, y, y1, y, r=.015, peso=.056)
        for a, b in ((-.28, -.16),):
            Q.cruza(m, T, a, b, .02, r=.013, peso=0, cuelga=0)
        Q.por_la_cumbrera(m, T, .018)
        Q.salida_de_humo(m, T, .02, .16, .18)
        Q.tragaluz(m, T, T.angulo(.29, -1), .60)
    C.cueros(m, (.42, -.52, 0), (.60, -.30, 0), .32)
    C.pie(m, d, w, (("tocon", (-.52, -.50, 0)),))
    return C.cerrar(m, 5.0)


def media_escudos():
    """La que lleva el color del reino, hecha como la sede: la fila de escudos en el borde del techo, las sogas teñidas y los palos cruzados en la cumbrera."""
    m = Malla(4106)
    m.madera = ROBLE
    w, d = .80, 1.00
    pts = Q.contorno(w, d, .05, .09)
    L0 = pts[1][0] - pts[0][0]
    Q.muros(m, pts, [.62] + [.58] * 5 + [.62] + [.58] * 5, tono=LAJA_PARDA, huecos={0: [("p", L0 / 2 - .125, 0, .25, .46, PUERTA)], 3: [("v", .10, .24, .13, .14, {"postigos": False})]}, sueltas=14)
    T = Q.techo_casco(m, 1.00, 1.15, .45, 1.16, "centeno", RUBIO, n=4.0, cumbre=.68, panza=.42, visera=((-90, .16, 8),), sem=6.0)
    for y, y1, y2 in ((-.36, -.14, -.36), (-.36, .10, .0), (.0, -.14, .34), (.36, .22, .36)):
        Q.cruza(m, T, y, y1, y2, peso=0, cuelga=0, **REINO)
    Q.por_la_cumbrera(m, T, **REINO)
    Q.cruces(m, T, (-.30, -.10, .12, .31), t=.34, sobra=.15)
    Q.salida_de_humo(m, T, .01, .13, .12, tapa=False)
    for lado in (1, -1):
        Q.escudos_en_el_alero(m, T, (-.30, -.10, .10, .30), lado, .088)
    craneo(m, (0, -d / 2 - .055, .55))
    C.pie(m, w, d, (("barril", (.45, -.50, 0)), ("barril", (.36, -.55, 0), .045, .10)))
    return C.cerrar(m, 6.0)


@pieza
def craneo(m, c, s=.075):
    """El cráneo de un buey sobre la puerta: está en el dibujo de la sede."""
    c = V(c)
    t = (1.45, 1.38, 1.22)
    M = Matrix.Rotation(math.radians(78), 3, "X")
    m.torno(c + V((0, -.012, -s * .9)), [(s * .20, 0), (s * .30, s * .25), (s * .34, s * .9), (s * .52, s * 1.35), (s * .40, s * 1.75), (.002, s * 1.85)], 7, "lienzo", t)
    for sg in (-1, 1):
        a, b, d = c + V((sg * s * .40, -.01, s * .60)), c + V((sg * s * 1.15, -.02, s * .85)), c + V((sg * s * 1.45, -.03, s * 1.6))
        m.tubo(a, b, s * .15, s * .11, 6, reg="lienzo", tono=t, caps=(False, False))
        m.tubo(b, d, s * .11, s * .03, 6, reg="lienzo", tono=t, caps=(False, False))
        if not malla.BAJO:
            m.bloque(c + V((sg * s * .22, -.012 - s * .34, s * .35)), (s * .16, .010, s * .20), "hueco", 0, tono=1.0)


def combar(m, desde, manchas, D_, panza, arco, z0, zr):
    """Le da panza de barco a todo lo que se sumó desde ahí: los costados se afinan en las puntas y la cumbrera sube al medio."""
    def corre(p):
        q = min(1.2, abs(2 * p.y / D_)) ** 2
        return V((p.x * (1 - panza * q), p.y, p.z - arco * q * max(0.0, min(1.0, (p.z - z0) / (zr - z0)))))
    m.P[desde:] = [corre(p) for p in m.P[desde:]]
    m.manchas[manchas:] = [(corre(p), *q) for p, *q in m.manchas[manchas:]]


def media_tablillas():
    """La de los carpinteros de barcos: tablones embreados, tablilla de roble oscurecida con brea y los hastiales con cabezas de animal. Como las casas de
    Trelleborg: costados curvos y puntales por afuera."""
    m = Malla(4107)
    m.madera = por(ROBLE, .8)
    w, d, z0, z1, pend = .78, .89, .06, .60, 1.16
    a, b = len(m.P), len(m.manchas)
    Q.muros(m, [(-w / 2 - .03, -d / 2 - .03), (w / 2 + .03, -d / 2 - .03), (w / 2 + .03, 0), (w / 2 + .03, d / 2 + .03), (-w / 2 - .03, d / 2 + .03), (-w / 2 - .03, 0)], .09, tono=LAJA, talud=0, sueltas=6)
    S, E, N, W_ = C.lados(w, d)
    Q.pared_de_duelas(m, *S, z0, z1, [("p", w / 2 - .125, 0, .25, .45, {"arco": False, "tono": 1.3})])
    Q.pared_de_duelas(m, *E, z0, z1, [("v", .42, .24, .14, .14, {"abre": "arriba"})], postes=False)
    Q.pared_de_duelas(m, *N, z0, z1)
    Q.pared_de_duelas(m, *W_, z0, z1, postes=False)
    for o, dr, L in (S, N):
        C.hastial_tablas(m, o, dr, L, z1, pend, .62, hueco=(L / 2 - .065, .10, .13, .12) if o is S[0] else None)
    t = C.techo_duro(m, w, d, z1, pend, alero=.12, hastial=.08, tono=(.66, .50, .38), sem=7.3, faltan=.012)
    for sg in (-1, 1):                            # los puntales
        for y in (-.34, -.11, .11, .34):
            m.tubo((sg * (w / 2 + .14), y, 0), (sg * (w / 2 + .01), y, .50), .022, .020, 6, tono=por(ROBLE, m.r.uniform(1.0, 1.3)), caps=(False, False))
    ze = t.zr - pend * (w / 2 + .12)
    for f in (-1, 1):
        Q.tijeras(m, f * (d / 2 + .085), w + .24, ze, t.zr + .035, f, sobra=.15, tono=PALO, s=.066)
    combar(m, a, b, d, .11, .06, z1, t.zr)
    y = .16
    M = m.M
    from types import SimpleNamespace
    T = SimpleNamespace(cx=0, zc=lambda y_: t.zr + .03 - .06 * (2 * y_ / d) ** 2)
    Q.salida_de_humo(m, T, y, .14, .16)
    m.M = M
    C.pie(m, w + .10, d, (("lena", (-.46, -.40, 0), 1.57, .20, 4, .022),))
    return C.cerrar(m, 7.0)


# ---------- tres plantas ----------
def alta_salon():
    """El salón del jefe, la de los dibujos 31 a 34 vestida como la sede: el techo más grande, palos cruzados, sogas y escudos del reino, el porche con su
    tijera y la pared baja de piedra adelante."""
    m = Malla(4108)
    m.madera = ROBLE
    w, d, cy = .94, 1.08, .09
    pts = Q.contorno(w, d, .06, .10, 0, cy)
    L0 = pts[1][0] - pts[0][0]
    Q.muros(m, pts, .70, tono=LAJA, huecos={0: [("h", L0 / 2 - .14, 0, .28, .50)], 3: [("v", .10, .30, .14, .16, {"postigos": False})]}, sueltas=16)
    T = Q.techo_casco(m, 1.16, 1.22, .52, 1.42, "centeno", PAJIZO, n=4.0, cumbre=.70, arco=.07, panza=.42, esp=.085, sem=8.0, cy=cy)
    for y, y1, y2 in ((-.36, -.16, -.36), (-.36, .12, .06), (.06, -.16, .46), (.20, .30, .20), (.48, .34, .48)):
        Q.cruza(m, T, y, y1, y2, peso=0, cuelga=0, **REINO)
    Q.por_la_cumbrera(m, T, **REINO)
    Q.cruces(m, T, (-.24, -.04, .17, .38), t=.30, sobra=.18, r=.020)
    Q.salida_de_humo(m, T, .27, .13, .11, tapa=False)
    for lado in (1, -1):
        Q.escudos_en_el_alero(m, T, (-.26, -.05, .16, .37), lado, .098, .03)
    porche(m, cy - d / 2 + .02, -.625)
    Q.pirca(m, [(-.66, -.34), (-.65, -.66), (-.30, -.67)], .15)
    Q.pirca(m, [(.32, -.67), (.66, -.65), (.68, -.18)], .15)
    C.pie(m, w, d, (("barril", (.52, -.46, 0)), ("barril", (.43, -.53, 0), .050, .12)), 0, cy)
    return C.cerrar(m, 8.0)


@pieza
def porche(m, y1, y0, w=.44, z1=.50, zr=.86):
    """La entrada: dos paredes de tablas embreadas, techo de paja a dos aguas y las tablas cruzadas al frente."""
    d, cy = y1 - y0 + .16, (y0 + y1) / 2 + .08
    T = Q.techo_lomo(m, w + .16, d, z1 - .10, zr, "centeno", RUBIO, bombeo=.0, arco=.0, panza=.22, esp=.055, canto="corte", canto_tono=RUBIO, sem=3.3, cy=cy)
    yf = y0 + .06
    o, dr = V((-w / 2, yf, 0)), V((1, 0, 0))
    m.muro(o, dr, w, .9, "tabla", [(w / 2 - .125, 0, .25, .46)], paso=.10, tono=por(ROBLE, .85), corte=lambda x: T.perfil(x - w / 2, yf) - .005)
    C.puerta(m, o, dr, w / 2 - .125, 0, .25, .46, **PUERTA)
    for sg in (-1, 1):
        q = V((sg * w / 2, yf if sg > 0 else y1, 0))
        m.muro(q, V((0, sg, 0)), y1 - yf, z1 + .02, "tabla", tono=por(ROBLE, .75))
        m.tubo((sg * w / 2, yf, 0), (sg * w / 2, yf, z1), .028, .025, 7, tono=por(ROBLE, 1.3), caps=(False, False))
    Q.tijeras(m, y0 - .005, w + .14, z1 - .09, zr + .02, sobra=.13, ancho=.060, tono=PALO, s=.052)
    for sg in (-1, 1):
        Q.rodela(m, (sg * .175, yf - .035, .58 - .22), (0, -1, .05), .055)


def alta_naves():
    """La casa del culto y de los banquetes: una nave alta de tablones con techo de tablilla, y alrededor un pasillo bajo de paja. Dos techos, uno sobre otro,
    como se reconstruye la de Uppåkra."""
    m = Malla(4109)
    m.madera = por(ROBLE, .85)
    w, d = 1.08, 1.12
    pts = Q.contorno(w, d, .06, .10)
    L0 = pts[1][0] - pts[0][0]
    Q.muros(m, pts, [.54] + [.46] * 11, tono=LAJA_PARDA, huecos={0: [("p", L0 / 2 - .14, 0, .28, .47, PUERTA)], 3: [("v", .10, .17, .14, .13, {"postigos": False})]}, sueltas=16)
    T = Q.techo_casco(m, 1.30, 1.34, .34, 1.02, "centeno", TOSTADO, n=3.5, cumbre=.60, arco=.0, panza=.20, esp=.080, visera=((-90, .20, 9),), sem=9.0, hollin=0)
    for x in (-.28, .28):
        Q.baja_punta(m, T, x, 1, peso=.052)
    for y in (-.36, .0, .36):
        for lado in (1, -1):
            a = T.angulo(y, lado)
            q = Q.camino(T, [(a, 1.0), (a, .42)])
            nn = q[0][1]
            f = V((nn.x, nn.y, 0)).normalized()
            Q.soga(m, [(q[0][0] + f * .012 - ARRIBA * .05, f)] + q)
            Q.piedra(m, q[0][0] + f * .02 - ARRIBA * .08, .052)
    w2, d2, z0, z1, pend = .60, .84, .70, 1.10, 1.16
    a, b = len(m.P), len(m.manchas)
    S, E, N, W_ = C.lados(w2, d2)
    ven = lambda L, n: [("v", L * (i + .5) / n - .05, .20, .10, .10, {"postigos": False}) for i in range(n)]
    Q.pared_de_duelas(m, *S, z0, z1, ven(w2, 2))
    Q.pared_de_duelas(m, *E, z0, z1, ven(d2, 3), postes=False)
    Q.pared_de_duelas(m, *N, z0, z1)
    Q.pared_de_duelas(m, *W_, z0, z1, postes=False)
    for o, dr, L in (S, N):
        C.hastial_tablas(m, o, dr, L, z1, pend, .62)
    t = C.techo_duro(m, w2, d2, z1, pend, alero=.11, hastial=.09, tono=(1.55, 1.30, 1.04), sem=9.9, faltan=.01)
    ze = t.zr - pend * (w2 / 2 + .11)
    for f in (-1, 1):
        Q.tijeras(m, f * (d2 / 2 + .095), w2 + .22, ze, t.zr + .035, f, sobra=.16, tono=PALO, s=.072)
    combar(m, a, b, d2, .08, .05, z1, t.zr)
    m.mancha((0, .30, t.zr), "hollin", .12, 0, .8)
    C.pie(m, w, d, (("barril", (.58, -.50, 0)), ("saco", (-.52, -.60, 0))))
    return C.cerrar(m, 9.0)


CASAS = {f.__name__: f for f in (chica_sogas, chica_escudos, chica_turba, chica_bote, media_pieles, media_escudos, media_tablillas, alta_salon, alta_naves)}


# ---------- lo de alrededor ----------
@pieza
def cebada(m, x, y0, y1, h=.135):
    """Un surco de cebada madura."""
    n = round((y1 - y0) / (.034 if malla.BAJO else .026))
    for i in range(n):
        p = V((x + m.r.uniform(-.034, .034), y0 + (y1 - y0) * (i + .5) / n, .02))
        for k in range(2 if malla.BAJO else 3):
            a, l = m.r.uniform(0, 6.28), h * m.r.uniform(.8, 1.15)
            dd, lat = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0)) * (.013 if malla.BAJO else .008)
            q, u = p + dd * l * .22 + ARRIBA * l, m.r.uniform(.02, .4)
            t = por((1.16, .86, .46), m.r.uniform(.80, 1.15))
            for s in (1, -1):
                m.cara([p - lat, p + lat, q + lat * 1.3, q - lat * 1.3], [uvr("centeno", u, .30), uvr("centeno", u + .03, .30), uvr("centeno", u + .03, .16), uvr("centeno", u, .16)], dd * s, [por(t, .55)] * 2 + [t] * 2,
                       normales=[(ARRIBA + dd * .3).normalized()] * 4)


@etnia.cosa(4201)
def huerta(m):
    """El cultivo: cebada, que era el pan y la cerveza, y una hilera de repollos, con su pirca de piedra."""
    ob.huerta(m, (0, 0), .62, .50, 0, 4, 0)
    for k in range(3):
        cebada(m, -.62 / 2 + .62 * (k + .5) / 4, -.24, .24)
    for i in range(4 if malla.BAJO else 6):
        n = 4 if malla.BAJO else 6
        ob.repollo(m, V((.62 / 2 - .62 / 8, -.25 + .5 * (i + .5) / n, .03)), m.r.uniform(.036, .046))
    Q.pirca(m, [(-.14, -.32), (-.39, -.31), (-.39, .31), (.39, .31), (.39, -.31), (.16, -.32)], .10, .075, (.98, .96, .92))


@etnia.cosa(4202)
def mastil(m):
    ob.mastil(m, (0, 0, 0), D.MASTIL, .025)


@etnia.cosa(4203)
def bote(m):
    """Un bote de tingladillo, de los que iban a bordo del barco de Gokstad, en la tierra y con los remos adentro."""
    m.M = Matrix.Rotation(math.radians(78), 4, "Z")
    Q.casco(m, .84, .27, .19, .13, 4, (1.12, .92, .72), arriba=False, afina=2.2, quilla=(.95, .72, .52), roda=.10, caida=3.0)
    for y in (-.20, .02, .22):
        m.viga((-.105, y, .172), (.105, y, .172), .050, .012, reg="tabla", bisel=0, tono=1.3)
    m.grilla(lambda i, j: (V(((j - .5) * .19 * (1 - abs(i / 2 - 1) ** 2 * .7), (i / 4 - .5) * .72, .125 + .05 * abs(i / 2 - 1) ** 2)) if j in (0, 1) else V((0, 0, 0)), uvr("tabla", .2 + .2 * i, .02 + .1 * j), (.52, .44, .38)), 4, 1, hacia=ARRIBA)
    for x in (-.03, .04):
        m.tubo((x, -.30, .19), (x * .5, .34, .22), .009, .008, 5, tono=1.4)
    for y in (-.22, .22):                         # los caballetes
        m.viga((-.15, y, .045), (.15, y, .045), .045, .050, tono=1.0)
        for sg in (-1, 1):
            m.tubo((sg * .15, y, 0), (sg * .10, y, .13), .014, .012, 5, tono=1.1)


@etnia.cosa(4204)
def secadero(m):
    """El bacalao abierto, colgado de a pares para que lo seque el viento: así se guardaba y se vendía."""
    for x in (-.27, .27):
        for sg in (-1, 1):
            m.tubo((x, sg * .15, 0), (x, -sg * .03, .50), .015, .012, 6, tono=por(PALO, m.r.uniform(.8, 1.0)))
    for y, z in ((0, .44), (-.075, .25), (.075, .25)):
        m.tubo((-.34, y, z), (.34, y, z + m.r.uniform(-.01, .01)), .011, .010, 5, tono=por(PALO, .9))
        n = 5 if malla.BAJO else 7
        for i in range(n):
            x, l, t = -.25 + .50 * (i + .5) / n + m.r.uniform(-.01, .01), m.r.uniform(.13, .17), m.r.uniform(.95, 1.25)
            for sg in (-1, 1):
                pescado(m, V((x, y + sg * .014, z)), l, sg, (t * 1.25, t * 1.16, t * .98), .062 if malla.BAJO else .048)


def pescado(m, p, l, sg, t, w):
    k = [(0, .30), (.18, .62), (.55, 1.0), (.86, .72), (1.0, .30)] if not malla.BAJO else [(0, .35), (.6, 1.0), (1.0, .4)]
    for (a, wa), (b, wb) in zip(k, k[1:]):
        q = [p + V((s * w * e / 2, sg * .030 * f, -l * f)) for f, e, s in ((a, wa, -1), (a, wa, 1), (b, wb, 1), (b, wb, -1))]
        for s in (1, -1):
            m.cara(q, [uvr("lienzo", .1 + .1 * f, .1 + .2 * e) for f, e in ((0, a), (1, a), (1, b), (0, b))], (0, s, 0), por(t, 1 - .25 * a))


@etnia.cosa(4205)
def estela(m):
    """Una piedra parada con una serpiente tallada y pintada, como las que se levantaban por un muerto. Sin letras."""
    m.M = Matrix.Rotation(math.radians(-14), 4, "Z")
    k = [(-.14, 0), (-.155, .20), (-.13, .40), (-.07, .53), (.02, .56), (.09, .50), (.135, .36), (.15, .18), (.14, 0)]
    t = (1.28, 1.26, 1.22)
    for y, sg in ((-.040, -1), (.040, 1)):
        m.cara([V((x, y, z)) for x, z in k], [uvr("roca", 1.0 + x, .60 - z) for x, z in k], (0, sg, 0), t)
    for (a, za), (b, zb) in zip(k, k[1:]):
        m.cara([V((a, -.04, za)), V((b, -.04, zb)), V((b, .04, zb)), V((a, .04, za))], [uvr("roca", *q) for q in ((.1, .1), (.2, .1), (.2, .18), (.1, .18))], ((a + b) / 2, 0, (za + zb) / 2 - .2), por(t, .85))
    lazo = [(-.085, .06), (-.105, .20), (-.085, .36), (-.02, .46), (.06, .42), (.085, .29), (.05, .17), (-.02, .16), (-.045, .25), (.0, .33)]
    for a, b in zip(lazo, lazo[1:]):
        m.viga(V((a[0], -.045, a[1])), V((b[0], -.045, b[1])), .012, .026, arriba=V((b[1] - a[1], 0, a[0] - b[0])), reg="viga", bisel=0, tono=(1.15, .42, .30), caps=False)
    for i in range(5):
        a = 1.256 * i + .3
        m.roca((math.cos(a) * .17, math.sin(a) * .09, .012), m.r.uniform(.035, .055), .7, m.r.uniform(.8, 1.1))
    for i in range(4):
        ob.yuyo(m, (m.r.uniform(-.2, .2), m.r.choice((-.1, .1)), 0), .06, 5)


COSAS = {f.__name__: f for f in (huerta, mastil, bote, secadero, estela)}


def bandera(l=.86, h=.52):
    """La bandera del cuervo: un cuarto de círculo con flecos, como la de las monedas de York y las veletas de los barcos. Nace en el mástil y va hacia +X."""
    m = Malla(4301)
    nu, nv = 12, 6
    lw, lh = malla.ancho_reg("cuervo"), malla.alto_reg("cuervo")
    alto = lambda s: h * math.sqrt(max(0, 1 - (s * .97) ** 2.4))
    p = lambda s, t: V((l * s, 0, h * .5 - alto(s) * t))
    for lado in (1, -1):
        m.grilla(lambda i, j: (p(i / nu, j / nv) + V((0, -.001 * lado, 0)), uvr("cuervo", .01 + i / nu * (lw - .02), .012 + alto(i / nu) / h * j / nv * (lh - .024)), (1, 1, 1)), nu, nv, hacia=(0, -lado, 0))
        for i in range(nu):                       # el ribete de lana oscura y los flecos del borde curvo
            a, b = p(i / nu, 1), p((i + 1) / nu, 1)
            n = V(((b - a).z, 0, -(b - a).x)).normalized()
            n = n if n.x - n.z > 0 else -n
            o = V((0, -.002 * lado, 0))
            m.cara([a - n * .022 + o, b - n * .022 + o, b + n * .004 + o, a + n * .004 + o], [uvr("cuervo", *q) for q in ((.10, .004), (.16, .004), (.16, .012), (.10, .012))], (0, -lado, 0), (1, 1, 1))
            if i % 2:
                c = a.lerp(b, .5)
                e = (b - a).normalized() * .022
                m.cara([c - e + o, c + e + o, c + e * .5 + n * .075 + o, c - e * .5 + n * .075 + o], [uvr("cuervo", *q) for q in ((.40, .05), (.44, .05), (.44, .10), (.40, .10))], (0, -lado, 0), (1, 1, 1))
    m.A = [1.0] * len(m.P)
    return m


if __name__ == "__main__":
    import taller  # primero: es el que deja a mano el paquete armado
    import casas_obra
    etnia.sacar_pueblo(D, CASAS, COSAS, bandera(), obras=taller.con_casas("vikinga_pueblo", casas_obra, sys.modules[__name__], Q, C, ob))
