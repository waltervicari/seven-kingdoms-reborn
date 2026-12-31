"""Las casas del pueblo mogol y lo que hay alrededor. Las aldeas del norte de la India en el siglo XVII: cal, madera parda y teja de campo, y en las
casas del que tiene plata, la arenisca y el templete de los palacios. La silueta de cada una, de las doce del mapa (I_TOWN.RES): arriba de cada función
dice de cuál. Las piezas, en partes.py.

Frente al sur (-Y), centro de la base en el origen, un 11 % más grande de lo que queda (etnia.ESCALA). De alero a alero, hasta 1,16 (la alta, 1,38).
La cara del este se ve tanto como el frente. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import casas as C  # noqa: E402
import comunes as K  # noqa: E402
import malla  # noqa: E402
import objetos as ob  # noqa: E402
import obra as O  # noqa: E402
import partes as T  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, uvr  # noqa: E402


def nueva(semilla):
    m = Malla(semilla)
    m.madera = T.MARCO
    return m


def terminar(m, w, d, sem, cosas=(), cx=0.0, cy=0.0, yuyos=9):
    C.pie(m, w, d, cosas, cx, cy, yuyos)
    return C.cerrar(m, sem, .014)


# ---------- una planta ----------
def chica_tejas():
    """11 y 12 del mapa: el hastial al frente, la puerta negra y el lomo claro de la cumbrera al medio."""
    m = nueva(3911)
    w, d = .80, .86
    te = T.dos_aguas(m, w, d, .50, .90, "y", arco=.045, alero=.10, hastial=.09)
    T.muros(m, w, d, 0, te.alto, sur=[("p", .28, 0, .24, .36), ("h", .335, .61, .13, .09)], este=[("v", .30, .21, .20, .17)])
    T.pie_rojo(m, w, d, puertas=[("s", .24, .57)])
    T.losa(m, 0, -.50, 0, .34, .12, .04, tono=T.PALIDA)
    T.cantaros(m, .33, -.49)
    return terminar(m, w, d, 1.0)


def chica_ala():
    """13 y 14: la cumbrera de costado, la ventana con su marco pardo, y el alero de adelante, más bajo y más claro."""
    m = nueva(3912)
    w, d, cy = .94, .62, .13
    te = T.dos_aguas(m, w, d, .62, .90, arco=.060, alero=.05, cy=cy)
    T.muros(m, w, d, 0, te.alto, sur=[("p", .16, .05, .23, .36), ("v", .56, .20, .24, .17)], este=[("v", .20, .22, .18, .16)], cy=cy)
    T.losa(m, 0, -.31, 0, .98, .28, .05, tono=T.PALIDA)
    T.faldon(m, w, d, .61, .26, .14, "s", cy=cy, arco=.03, tono=(.36, .315, .275))
    for x in (-.43, -.15, .15, .43):
        m.viga((x, -.40, .04), (x, -.40, .44), .036, .036, tono=C.mad(m))
        if not malla.BAJO:
            m.viga((x - .07, -.40, .422), (x + .07, -.40, .422), .034, .030, tono=C.mad(m))
    m.viga((-.47, -.40, .452), (.47, -.40, .452), .036, .034, tono=C.mad(m))
    T.pie_rojo(m, w, d, cy=cy, puertas=[("s", .12, .43)])
    T.cantaro(m, (.33, -.27, .05), .05)
    T.cantaro(m, (.22, -.24, .05), .042)
    return terminar(m, w, d, 2.0, cy=cy)


def chica_bangla():
    """La de techo arqueado, de Bengala: la cumbrera y los aleros bajan en las puntas, con los bordes de cal."""
    m = nueva(3913)
    w, d = .92, .74
    te = T.dos_aguas(m, w, d, .64, .84, arco=.17, panza=.45, alero=.085, hastial=.08, cal=True, remates=3)
    T.losa(m, 0, 0, 0, w + .12, d + .12, .06, tono=T.PALIDA)
    T.muros(m, w, d, .06, te.alto, T.CREMA, sur=[("a", .335, 0, .25, .42), ("v", .08, .17, .16, .17), ("v", .68, .17, .16, .17)], este=[("v", .28, .19, .18, .18)])
    T.pie_rojo(m, w, d, .06, puertas=[("s", .30, .62)])
    T.escalones(m, 0, -.43, 1, .30, .035, .07)
    T.catre(m, (.30, -.52, 0), .30, .15, .08, .05)
    return terminar(m, w, d, 3.0)


def chica_tienda():
    """La del color del reino: un puesto del bazar. El techo de cuatro aguas con panza, el toldo y las alfombras, que en la sede son los cuadrados rojos del borde."""
    m = nueva(3914)
    w, d, cy = .86, .74, .12
    te = T.cuatro_aguas(m, w, d, .54, .92, arco=.12, panza=.5, alero=.09, cy=cy)
    T.muros(m, w, d, 0, te.alto, sur=[("h", .15, .15, .56, .33)], este=[("v", .24, .20, .20, .17)], cy=cy, fondo=.10)
    y = cy - d / 2
    for x in (-.30, 0, .28):
        m.viga((x, y - .005, .14), (x, y - .005, .50), .040, .036, tono=C.mad(m))
    m.viga((-.36, y - .010, .50), (.36, y - .010, .50), .046, .044, tono=C.mad(m))
    T.losa(m, 0, y - .06, 0, .72, .15, .15, "tabla", (1.05, .84, .62))      # el mostrador
    T.pie_rojo(m, w, d, cy=cy, puertas=[("s", .07, .79)])
    T.toldo(m, (-.42, y, .545), (.42, y, .545), (-.44, y - .30, .40), (.44, y - .30, .40), palos=0)
    T.alfombra(m, (-.17, y - .055, .15), .26, .16, .0)
    for x in (.05, .17, .27):                                              # rollos de tela
        m.torno((x, y - .11, .178), [(.004, 0), (.028, .002), (.028, .10), (.004, .102)], 8, "lienzo", ((1.3, 1.2, 1.0), (.55, .66, .72), (1.1, .86, .60))[round(x * 9) % 3], giro=C.Matrix.Rotation(-math.pi / 2, 3, "X"))
    T.alfombra(m, (.0, y - .29, 0), .40, .22, .08)
    O.colgadura(m, V((w / 2 + .004, cy + .20, .47)), V((0, 1, 0)), .20, .36, reg="alfombra", onda=.006, rota=.0, tono=1.15)
    return terminar(m, w, d, 4.0, cy=cy, yuyos=7)


# ---------- dos plantas ----------
def media_tejado():
    """23 y 24: ancha, el techo grande y dos ventanas de marco pardo. Al este, el colgadizo de la cocina: el humo sale entre las tejas."""
    m = nueva(3915)
    w, d, cx = .80, .84, -.11
    te = T.dos_aguas(m, w, d, .74, .96, arco=.055, alero=.09, hastial=.05, cx=cx, tono=T.TEJA_PARDA)
    T.muros(m, w, d, 0, te.alto, sur=[("v", .07, .23, .26, .21), ("p", .45, 0, .24, .44)], este=[("v", .32, .78, .20, .16)], cx=cx)
    x = cx + w / 2
    T.faldon(m, w, .62, .60, .24, .15, "e", cx=cx, cy=-.02, tono=T.TEJA_VIEJA)
    T.muros(m, .20, .56, 0, lambda x_, y_: .60 - .15 * (x_ - x) / .24, sur=[("h", .05, 0, .11, .30)], este=[("v", .18, .16, .18, .14)], cx=x + .10, cy=-.02, sin="o")
    T.pie_rojo(m, w, d, cx=cx, puertas=[("s", .41, .73), ("e", .12, .70)])
    T.pie_rojo(m, .20, .56, cx=x + .10, cy=-.02, puertas=[("s", 0, .19)])
    m.mancha((x + .02, .16, .66), "hollin", .13, 0, .9)
    T.losa(m, .175, -.49, 0, .32, .11, .04, tono=T.PALIDA)
    T.cantaros(m, -.42, -.50)
    return terminar(m, w, d, 5.0, cx=cx)


def media_haveli():
    """La del color del reino: abajo, arcos de arenisca y una azotea con la banda de la cornisa de la sede; atrás, el cuarto alto con su techo arqueado."""
    m = nueva(3916)
    w, d, z = .98, .95, .60
    T.losa(m, 0, 0, 0, w + .08, d + .08, .06, tono=T.ARENISCA)
    T.muros(m, w, d, .06, z, sur=[("a", .35, 0, .28, .40), ("a", .08, .13, .17, .25), ("a", .73, .13, .17, .25)], este=[("a", .16, .13, .17, .25), ("a", .60, .13, .17, .25)])
    T.alero_piedra(m, w, d, z - .02, .085, .045)
    T.pretil(m, w, d, z, .10, "seo")
    a, f, cy = .90, .46, .22
    te = T.dos_aguas(m, a, f, 1.02, .86, arco=.12, panza=.35, alero=.09, hastial=.08, cy=cy, remates=1)
    T.muros(m, a, f, z, te.alto, T.CREMA, sur=[("p", .33, 0, .24, .33), ("v", .08, .13, .15, .15), ("v", .67, .13, .15, .15)], este=[("v", .14, .13, .17, .15)], cy=cy)
    T.alfombra(m, (-.20, -.24, z), .34, .22, .12)
    T.alfombra(m, (.24, -.22, z), .22, .15, 1.45)
    T.cantaro(m, (.40, -.36, z), .045)
    T.escalones(m, 0, -d / 2 - .04, 1, .34, .035, .07)
    return terminar(m, w, d, 6.0)


def media_mellizas():
    """Jor-bangla, dos techos arqueados pegados, el de atrás más alto: de los dibujos 31 a 34, que llevan un techo delante de otro."""
    m = nueva(3917)
    w = .96
    T.losa(m, 0, -.01, 0, w + .10, 1.02, .06, tono=T.PALIDA)
    a, b = (.44, -.235), (.44, .225)
    ta = T.dos_aguas(m, w, a[0], .56, .92, arco=.15, panza=.45, alero=.075, hastial=.070, cy=a[1], cal=True, remates=1)
    tb = T.dos_aguas(m, w, b[0], 1.03, .92, arco=.15, panza=.45, alero=.075, hastial=.070, cy=b[1], cal=True, remates=3)
    T.muros(m, w, a[0], .06, ta.alto, sur=[("a", .08, 0, .22, .37), ("a", .37, 0, .22, .37), ("a", .66, 0, .22, .37)], este=[("a", .12, .12, .18, .27)], cy=a[1], sin="n")
    T.muros(m, w, b[0], .06, tb.alto, T.CREMA, sur=[("v", .14, .70, .18, .13), ("v", .39, .70, .18, .13), ("v", .64, .70, .18, .13)], este=[("v", .13, .16, .19, .17), ("v", .13, .70, .19, .16)], oeste=[("v", .13, .70, .19, .16)], cy=b[1])
    T.pie_rojo(m, w, b[0], .06, cy=b[1], puertas=[("s", 0, w)])
    for x in (0, .29):
        T.columna(m, (x, a[1] - a[0] / 2 - .018, .06), .30, .019)
    T.escalones(m, 0, -.52, 1, .34, .035, .06)
    return terminar(m, w, .98, 7.0)


# ---------- tres plantas ----------
def alta_faldon():
    """31 y 32: un techo por piso. Al este, el balcón cubierto."""
    m = nueva(3918)
    w, d = 1.02, .94
    T.losa(m, 0, 0, 0, w + .06, d + .06, .05, tono=T.PALIDA)
    T.muros(m, w, d, .05, .66, sur=[("p", .20, 0, .26, .42), ("v", .62, .20, .22, .18)], este=[("v", .16, .20, .20, .18), ("v", .60, .20, .20, .18)])
    T.pie_rojo(m, w, d, .05, puertas=[("s", .16, .50)])
    a, f = .90, .80
    T.faldon(m, a, f, .77, .18, .15, "seno", tono=T.TEJA_PARDA)
    te = T.dos_aguas(m, a, f, 1.34, .84, arco=.075, alero=.08, hastial=.10, remates=2)
    T.muros(m, a, f, .66, te.alto, sur=[("v", .10, .21, .28, .20), ("v", .52, .21, .28, .20)], este=[("h", .28, .22, .24, .28)])
    T.balcon(m, C.lados(a, f)[1], .40, .88, .30, .34, .13)
    T.cantaros(m, .44, -.55)
    return terminar(m, w, d, 8.0)


def alta_chhatri():
    """33 y 34: la ele, con el cuerpo de atrás más alto; y arriba, el templete de la sede. La casa del señor del pueblo, con el color del reino."""
    m = nueva(3919)
    T.losa(m, -.05, 0, 0, 1.16, 1.08, .06, tono=T.ARENISCA)
    # el ala del oeste, con su techo de teja y el hastial al frente
    wa, da, xa = .50, .98, -.33
    ta = T.dos_aguas(m, wa, da, .84, 1.0, "y", arco=.06, alero=.07, hastial=.07, cx=xa)
    T.muros(m, wa, da, .06, ta.alto, sur=[("a", .15, .08, .20, .32), ("v", .14, .56, .22, .18)], cx=xa)
    T.pie_rojo(m, wa, da, .06, cx=xa)
    # el patio de adelante, con la banda en la cornisa
    wb, xb, z1 = .56, .20, .62
    T.muros(m, wb, .98, .06, z1, sur=[("a", .16, 0, .25, .42)], este=[("a", .12, .14, .18, .26), ("a", .60, .14, .18, .26)], cx=xb, sin="o")
    T.alero_piedra(m, wb, .98, z1 - .02, .08, .045, "se", cx=xb)
    T.pretil(m, wb, .98, z1, .10, "se", cx=xb)
    # la torre
    wt, dt, yt, z2 = .56, .62, .18, 1.34
    T.muros(m, wt, dt, z1, z2, T.CREMA, sur=[("a", .17, 0, .22, .36), ("v", .08, .47, .15, .15), ("v", .33, .47, .15, .15)], este=[("h", .19, .20, .24, .30)], cx=xb, cy=yt)
    T.balcon(m, C.lados(wt, dt, xb, yt)[1], .31, z1 + .18, .30, .36, .12, tela="alfombra")
    T.alero_piedra(m, wt, dt, z2 - .02, .08, .045, cx=xb, cy=yt)
    T.pretil(m, wt, dt, z2, .09, cx=xb, cy=yt)
    T.templete(m, (xb, yt, z2), .30, .25, .175)
    T.alfombra(m, (xb + .02, -.31, z1), .30, .20, .1)
    T.escalones(m, xb, -.54, 1, .32, .035, .06)
    return terminar(m, 1.1, .98, 9.0, cx=-.05, yuyos=8)


CASAS = {f.__name__: f for f in (chica_tejas, chica_ala, chica_bangla, chica_tienda, media_tejado, media_haveli, media_mellizas, alta_faldon, alta_chhatri)}


# ---------- lo de alrededor ----------
@pieza
def algodon(m, p, h):
    """Una mata de algodón: hojas anchas y cuatro o cinco capullos abiertos."""
    p, g = V(p), m.r.uniform(.85, 1.15)
    for i in range(3 if malla.BAJO else 6):
        a = 2.2 * i + m.r.uniform(-.3, .3)
        d, lat = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        s = h * (.62 if malla.BAJO else .46)
        q = p + d * h * .22 + ARRIBA * h * m.r.uniform(.30, .75)
        e, w, u = d * s * .75 + ARRIBA * s * .30, lat * s * .55, m.r.uniform(.02, .16)
        m.cara([q - e * .5, q + w, q + e, q - w], [uvr("hoja", u, .3), uvr("hoja", u + .08, .16), uvr("hoja", u + .04, .04), uvr("hoja", u, .16)], ARRIBA, (.70 * g, .92 * g, .42 * g), normales=[(ARRIBA + d * .5).normalized()] * 4)
    for i in range(3 if malla.BAJO else 5):
        a, r = 2.399 * i + m.r.uniform(-.4, .4), h * (.12 + .10 * i)
        c, s = p + V((math.cos(a) * r, math.sin(a) * r, h * m.r.uniform(.72, 1.0))), m.r.uniform(.017, .022) * (1.25 if malla.BAJO else 1)
        for sg in (-1, 1):                               # dos hojitas cruzadas en techito: se ve blanco desde cualquier lado
            m.cara([c + V((-s, 0, 0)), c + V((0, sg * s, -s * .5)), c + V((s, 0, 0)), c + V((0, 0, s))], [uvr("lienzo", *k) for k in ((.05, .05), (.10, .05), (.10, .10), (.05, .10))], V((0, sg, 1)), (1.85, 1.82, 1.74), normales=[(ARRIBA + V((0, sg * .5, 0))).normalized()] * 4)


@etnia.cosa(3921)
def huerta(m):
    """El algodonal, de 0,8 x 0,65: la tela de la India vestía a medio mundo. Con una tapia baja de barro encalado."""
    ob.huerta(m, (0, 0), .66, .50, 0, 4, 0)
    for s in range(4):
        x = -.33 + .66 * (s + .5) / 4
        for i in range(5):
            algodon(m, (x + .012 * math.sin(i * 2.1 + s), -.25 + .5 * (i + .5) / 5, .025), .105)
    for (o, dr, L), corta in zip(C.lados(.78, .62), (.26, 0, 0, 0)):
        for a, b in (((0, L / 2 - corta / 2), (L / 2 + corta / 2, L)) if corta else ((0, L),)):
            c = o + dr * ((a + b) / 2)
            m.bloque(c + ARRIBA * .042, (b - a + .034, .036, .084), "revoque", .012, math.atan2(dr.y, dr.x), tono=(1.52, 1.40, 1.20), sin=("z-",))


@etnia.cosa(3922)
def mastil(m):
    """Un palo alto sobre dos escalones de arenisca, con el cantarito y la punta de los estandartes mogoles."""
    T.losa(m, 0, 0, 0, .20, .20, .035, tono=T.PALIDA)
    T.losa(m, 0, 0, .035, .13, .13, .035, tono=T.PALIDA)
    h = D.MASTIL
    m.tubo((0, 0, .06), (0, 0, h), .024, .017, 8, tono=(1.10, .80, .56), segs=3, combado=.005)
    T.remate(m, (0, 0, h - .01), .19, (1.2, 1.1, 1.0), "piedra")
    for z in (h - .05, h - .46):
        m.torno((0, 0, z), [(.022, 0), (.027, .010), (.022, .020)], 8, "cuerda", 1.1)


@etnia.cosa(3923)
def palanquin(m):
    """Palki: la litera laqueada en que viaja el que manda, apoyada en sus patas, con el palo arqueado y el techito bangla."""
    m.madera = T.MARCO
    l, w, z, h = .36, .20, .07, .20
    T.losa(m, 0, 0, z, l, w, .030, "laca", 1.1)
    for x in (-1, 1):
        for y in (-1, 1):
            m.viga((x * (l / 2 - .015), y * (w / 2 - .015), 0), (x * (l / 2 - .015), y * (w / 2 - .015), z + h), .022, .022, reg="viga", tono=(.90, .50, .36))
    for (o, dr, L) in C.lados(l - .02, w - .02):
        a = o + ARRIBA * (z + .03)
        m.cara([a, a + dr * L, a + dr * L + ARRIBA * .065, a + ARRIBA * .065], [uvr("laca", *p) for p in ((.0, .143), (min(L, .5), .143), (min(L, .5), .003), (.0, .003))], dr.cross(ARRIBA), (1.25, 1.25, 1.25))
        m.cara([p + ARRIBA * .066 - dr.cross(ARRIBA) * .010 for p in (a, a + dr * L, a + dr * L + ARRIBA * (h - .096), a + ARRIBA * (h - .096))], [uvr("hueco", .1, .05)] * 4, dr.cross(ARRIBA), (.8, .7, .6))
    for y, s in ((-w / 2 + .004, 1), (w / 2 - .004, -1)):                     # las cortinas, corridas a los costados
        for x in (-1, 1):
            O.colgadura(m, V((x * (l / 2 - .065), y, z + h)), V((s, 0, 0)), .085, h - .05, reg="dosel", onda=.007, vara=False, rota=.0, tono=1.1, sale=.0)
    M = m.M
    for y in (1, -1):
        m.M = M @ C.Matrix.Rotation(0 if y > 0 else math.pi, 4, "Z")
        T.sombrerito(m, l + .08, w / 2 + .05, z + h - .035, .10, (1.52, 1.40, 1.20), reg="revoque")
    m.M = M
    pts = [(-.40, 0, .235), (-.24, 0, .30), (-.10, 0, .405), (.10, 0, .405), (.24, 0, .30), (.40, 0, .235)]
    for a, b in zip(pts, pts[1:]):
        m.tubo(a, b, .015, .015, 7, reg="viga", tono=(1.05, .66, .44))


@etnia.cosa(3924)
def alfarero(m):
    """El rincón del alfarero: la rueda de piedra con una pieza empezada, y los cántaros secándose en fila."""
    m.torno((-.15, -.10, .0), [(.030, 0), (.030, .045), (.115, .045), (.115, .075), (.020, .078)], 14, "revoque", (1.12, .92, .74))
    m.torno((-.15, -.10, .076), [(.030, 0), (.040, .030), (.026, .060), (.034, .075)], 9, "revoque", (.72, .50, .36))
    m.viga((-.20, -.02, .08), (-.02, .10, .11), .010, .010, tono=1.2)
    for k in range(3):
        for i in range(4 - k):
            T.cantaro(m, (-.16 + .115 * (i + k * .5) + .10, .14 - .012 * k, .092 * k), .054)
    for x, y, r in ((.10, -.10, .042), (.20, -.04, .050), (.21, -.17, .036), (.02, -.19, .034)):
        T.cantaro(m, (x, y, 0), r, (1.20, .70, .46))


@etnia.cosa(3925)
def catre(m):
    """La cama de soga al fresco, con el agua a mano y la pipa."""
    T.catre(m, (0, .02, 0), .42, .22, .12, .14, manta=True)
    T.cantaro(m, (.27, -.10, 0), .055)
    T.cantaro(m, (-.10, -.19, 0), .030, (.95, .62, .44))
    m.torno((-.10, -.19, .045), [(.008, 0), (.007, .11), (.020, .125), (.026, .150), (.018, .158)], 7, "viga", T.MARCO)
    m.tubo((-.10, -.19, .075), (.02, -.15, .10), .006, .005, 5, tono=1.0)


@etnia.cosa(3926)
def banano(m):
    """Tres troncos de hojas envueltas y las hojas anchas, rotas por el viento."""
    for i, (x, y, h, n) in enumerate(((0, 0, .50, 6), (.10, .07, .36, 4), (-.09, .06, .30, 4))):
        q = V((x * 1.5, y * 1.5, h))
        m.tubo((x, y, 0), q, .034, .020, 8, reg="platano", tono=(1.25, 1.10, .80), caps=(False, False))
        for k in range(n):
            a = 2.399 * k + i * 1.3
            T.hoja_ancha(m, q - ARRIBA * .02, (math.cos(a), math.sin(a), 1.25 - .8 * k / n), m.r.uniform(.36, .44) * (.75 + .5 * h), .135, .85, por((.80, .80, .78), m.r.uniform(.82, 1.12)))


@etnia.cosa(3927)
def mango(m):
    """El árbol del patio: copa redonda, cerrada y oscura."""
    K.arbol(m, h=.80, copa=(.62, .74, .36), bolas=7 if malla.BAJO else 11, ancho=.27, hoja_=.060)


COSAS = {f.__name__: f for f in (huerta, mastil, palanquin, alfarero, catre, banano, mango)}

if __name__ == "__main__":
    import taller  # primero: es el que deja a mano el paquete armado
    import casas_obra
    etnia.sacar_pueblo(D, CASAS, COSAS, T.pendon(), obras=taller.con_casas("mogola_pueblo", casas_obra, sys.modules[__name__], T, C, O, ob, K))
