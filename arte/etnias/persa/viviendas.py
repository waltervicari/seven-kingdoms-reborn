"""Las casas del pueblo persa y lo que hay alrededor. De dónde sale cada parte, en partes.py.

Una casa es una función que junta partes. El nombre dice el tamaño: chica_ una planta, media_ dos, alta_ tres. Frente al sur (-Y), centro de la base en el
origen, y se modela un 11 % más grande de lo que queda (etnia.ESCALA). De alero a alero, hasta 1,16 x 1,16 (la alta, 1,38). La cara del este se ve tanto
como el frente. GPL-3.0-or-later. Parte de 7k-moderno.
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
import partes as Q  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, ruido, uvr  # noqa: E402
from partes import ALAMO, ARENA, CLARA, CRUDO, PIEDRA, PISO, REINO, ROSADA, TOSTADA, YESO  # noqa: E402

ESTE = V((0, 1, 0))
SUR = V((1, 0, 0))
YV = {"marco": "yeso"}


# ---------- una planta: PE-1-1 a PE-1-4 ----------
def chica_lucera():
    """La del dibujo, tal cual: un cubo con el techo hundido, el pozo de luz al medio, la fila de vigas y la puerta corrida a un costado."""
    m = Malla(3601)
    w, d, z = .94, .90, .78
    a, b = Q.muros(m, w, d, 0, z, CLARA, sur=[("p", .50, 0, .24, .42, {"abierta": .7})], este=[("v", .24, .24, .11, .17), ("v", .58, .24, .11, .17)], talud=.022)
    Q.cajon(m, a, b, z, .17, CLARA, .075, luz=(-.02, .03, .42, .38, .08))
    S, E, N, W = C.lados(w - .03, d - .03)
    Q.cabezas(m, S, (.12, .30, .48, .66, .82), .52)
    Q.cabezas(m, E, (.14, .34, .54, .74), .52)
    Q.canalon(m, W, .30, .60)
    O.escalera_mano(m, (.06, -.02, .56), (.17, .06, .92), .085, 6)
    Q.tinaja(m, (-.29, -.27, .61), .045)
    Q.tinaja(m, (-.20, -.31, .61), .034, True)
    m.mancha((-.02, .03, .72), "hollin", .12, 0, .5)
    C.pie(m, w, d, (("saco", (.38, -.52, 0)),), yuyos=9)
    Q.tinaja(m, (-.36, -.52, 0), .058)
    return C.cerrar(m, 1.0, suciedad=.6)


def chica_almenas():
    """La que lleva el color del reino, donde lo lleva la sede: las almenas en escalera, con el friso vidriado abajo."""
    m = Malla(3602)
    w, d, z = .92, .86, .66
    a, b = Q.muros(m, w, d, 0, z, CLARA, sur=[("p", .33, 0, .25, .40, YV), ("v", .09, .20, .10, .17, YV), ("v", .72, .20, .10, .17, YV)], este=[("v", .16, .18, .10, .19, YV), ("v", .38, .18, .10, .19, YV), ("v", .60, .18, .10, .19, YV)])
    Q.cajon(m, a, b, z, .10, CLARA, borde="manto", tono_borde=REINO)
    Q.friso(m, a, b, z - .035, .125)
    Q.almenas(m, a, b, z, (5, 5), h=.14, faltan=(7,))
    Q.alfombra(m, (-.10, .06, z - .10), .44, .28, .12)
    Q.tinaja(m, (.24, .22, z - .10), .045, True)
    Q.canalon(m, C.lados(w, d)[3], .60, z - .10)
    C.pie(m, w, d, yuyos=9)
    Q.tinaja(m, (.40, -.49, 0), .050, True)
    return C.cerrar(m, 2.0, suciedad=.6)


def chica_cupula():
    """Cuarto cuadrado con su cúpula de ladrillo crudo, que se hace sin una sola viga: donde no hay árboles, se techa así. La puerta, en un portal de arco."""
    m = Malla(3603)
    w, z, cy = .90, .50, .06
    a, b = Q.muros(m, w, w, 0, z, ROSADA, este=[("v", .40, .20, .11, .16)], cy=cy)
    Q.cajon(m, a, b, z, .05, ROSADA, .055, cy=cy, piso_tono=TOSTADA, vidriado=False)      # la cúpula ya lo dice
    Q.cupula(m, (0, cy, z - .05), .355, .47)
    Q.almenas(m, a, b, z, (3, 3), h=.12, ancho=.16, cy=cy, reino=False, esquinas=True)
    y = cy - w / 2 - .10
    Q.pared_arco(m, V((-.23, y, 0)), SUR, .46, .66, .23, .27, .50, ROSADA, ribete="adobe")
    for s, dr in ((-1, V((0, -1, 0))), (1, V((0, 1, 0)))):
        m.muro(V((.23 * s, y if s > 0 else y + .16, 0)), dr, .16, .66, "barro", tono=ROSADA)
    m.muro(V((.23, y + .16, .40)), V((-1, 0, 0)), .46, .26, "barro", tono=ROSADA)
    Q.piso(m, .46, .16, .66, por(ROSADA, 1.05), 0, y + .08)
    m.viga((-.13, y + .055, .37), (.13, y + .055, .37), .04, .05, tono=por(ALAMO, .7), caps=False)
    for x in (-.075, .075):
        m.viga((x, y + .07, 0), (x, y + .07, .35), .125, .02, arriba=V((0, -1, 0)), reg="tabla", tono=Q.NOGAL, caps=False)
    m.bloque((0, y - .03, .016), (.36, .13, .05), "yeso", .010, .03, tono=PIEDRA, jit=.005, sin=("z-",))
    C.pie(m, w, w, (("lena", (.49, .28, 0), 0, .22, 3, .022),), 0, cy, yuyos=9)
    Q.tinaja(m, (-.34, -.47, 0), .055)
    Q.tinaja(m, (-.25, -.50, 0), .040)
    return C.cerrar(m, 3.0, suciedad=.6)


def chica_bovedas():
    """El taller de los tejedores: tres bóvedas de cañón, una al lado de la otra, y los tapices colgados al sol."""
    m = Malla(3604)
    w, d, z = .96, .88, .42
    Q.muros(m, w, d, 0, z, ARENA, sur=[("p", .36, 0, .24, .39, {"abierta": 1.0}), ("v", .10, .16, .12, .13)], este=[("p", .50, 0, .22, .36), ("v", .18, .16, .12, .13)], talud=.0)
    Q.piso(m, w - .02, d - .02, z, TOSTADA)
    for k in range(3):
        Q.boveda(m, -.315 + .315 * k, -d / 2 + .004, d / 2 - .004, .318, z - .01, (.33, .36, .32)[k], por(CRUDO, (1.02, .94, 1.0)[k]), frente=ARENA, sem=k)
        Q.lomo(m, (-.315 + .315 * k, -d / 2 + .01, z + (.33, .36, .32)[k] * .985), (-.315 + .315 * k, d / 2 - .01, z + (.33, .36, .32)[k] * .985))
    m.tubo((.24, -.50, .37), (.47, -.50, .38), .012, n=6, tono=ALAMO)
    for x in (.26, .45):
        m.tubo((x, -.42, .375), (x, -.53, .375), .010, n=5, tono=ALAMO)
    Q.tapiz(m, (.355, -.505, .385), SUR, .19, .30, "tapete", .010, .03)
    Q.rollo(m, (-.45, -.49, .034), (-.23, -.51, .034))
    Q.rollo(m, (-.42, -.485, .090), (-.24, -.50, .090), .026)
    C.pie(m, w, d, yuyos=9)
    return C.cerrar(m, 4.0, suciedad=.6)


# ---------- dos plantas: PE-2-1 a PE-2-4 ----------
def media_terraza():
    """Lo de los dibujos de dos plantas: un cajón adentro de otro. El de arriba, con las almenas del reino y el friso; se sube por afuera."""
    m = Malla(3605)
    cx, w, d, z = -.065, .94, .98, .70
    a, b = Q.muros(m, w, d, 0, z, CLARA, sur=[("p", .20, 0, .24, .42, {"abierta": .5}), ("p", .62, 0, .20, .40)], este=[("v", .12, .20, .10, .15)], cx=cx)
    Q.cajon(m, a, b, z, .10, CLARA, cx=cx)
    S, E, N, W = C.lados(w - .02, d - .02, cx)
    Q.cabezas(m, S, (.10, .28, .46, .64, .82), .53)
    zz = 1.20
    a, b = Q.muros(m, .64, .56, z - .10, zz, CLARA, sur=[("p", .12, .0, .19, .36, YV), ("v", .42, .10, .11, .19, YV)], este=[("v", .12, .10, .11, .19, YV), ("v", .33, .10, .11, .19, YV)], cx=-.17, cy=.15)
    Q.cajon(m, a, b, zz, .10, CLARA, .055, -.17, .15, borde="manto", tono_borde=REINO)
    Q.friso(m, a, b, zz - .03, .115, -.17, .15)
    Q.almenas(m, a, b, zz, (4, 4), h=.13, cx=-.17, cy=.15, ancho=.13)
    Q.escalera(m, cx + w / 2 + .058, -.46, .26, 0, z - .04, .125, 9, reino=True)
    Q.sombra(m, (.17, -.36, 1.02), (.38, -.36, 1.00), (.155, .20, 1.10), (.38, .22, 1.06), (((.17, -.36, 1.02), .60), ((.38, -.36, 1.00), .60), ((.38, .22, 1.06), .60)))
    Q.alfombra(m, (-.22, -.30, z - .10), .34, .21, -.05)
    Q.tinaja(m, (.30, .38, z - .10), .05, True)
    Q.tinaja(m, (.21, .41, z - .10), .036)
    Q.canalon(m, N, .60, z - .10, .10)
    C.pie(m, w, d, (("saco", (-.50, -.54, 0)),), cx, 0, yuyos=9)
    return C.cerrar(m, 5.0, suciedad=.6)


def media_patio():
    """Una casa de patio: el estanque y el granado adentro, y al fondo la galería de columnas donde se vive en verano."""
    m = Malla(3606)
    t, z, f = ARENA, .52, .30               # f = la mitad del ancho del patio
    for s in (-1, 1):                       # las dos alas, bajas
        k = dict(este=[("v", .16, .24, .10, .15), ("v", .44, .24, .10, .15)]) if s > 0 else dict(oeste=[("v", .20, .24, .10, .15)])
        k["oeste" if s > 0 else "este"] = [("p", .24, 0, .18, .34, {"umbral": False})]
        a, b = Q.muros(m, .26, .74, 0, z, t, cx=.43 * s, cy=-.17, sin="n", talud=.006, **k)
        Q.cajon(m, a, b, z, .07, t, .045, .43 * s, -.17)
        Q.cabezas(m, C.lados(.26, .74, .43 * s, -.17)[0], (.07, .19), .40, sale=.035)
    zz = .96                                # el cuerpo del fondo
    a, b = Q.muros(m, 1.12, .36, 0, zz, t, este=[("v", .13, .54, .10, .20)], oeste=[("v", .13, .54, .10, .20)], sur=[("p", .46, 0, .20, .38, {"marco": "yeso", "umbral": False}), ("v", .16, .66, .11, .17), ("v", .505, .66, .11, .17), ("v", .85, .66, .11, .17)], cy=.38)
    Q.cajon(m, a, b, zz, .10, t, .06, cy=.38, luz=(.0, .38, .24, .17, .06))
    m.bloque((0, .125, .530), (f * 2 + .02, .17, .050), "barro", .010, tono=por(t, 1.08))      # la galería, sobre columnas
    for k in range(5):
        x = -.24 + .12 * k
        m.tubo((x, .015, .490), (x, .15, .490), .016, .016, 6, tono=ALAMO, caps=(True, False))
    for x in (-.22, 0, .22):
        Q.columna(m, (x, .055, .01), .47, madera=True)
    h = .30                                 # la tapia del frente, el piso y el estanque
    o = V((-f, -.54, 0))
    m.muro(o, SUR, f * 2, h, "barro", [(.20, 0, .20, .28)], tono=t, fondo=.05)
    m.muro(V((f, -.49, 0)), -SUR, f * 2, h, "barro", tono=por(t, .9))
    Q.puerta(m, o, SUR, .20, 0, .20, .28)
    m.bloque((0, -.515, h + .012), (f * 2, .075, .045), "barro", .012, tono=por(t, 1.10), sin=("z-",))
    m.cara([V((x, y, .012)) for x, y in ((-f, -.51), (f, -.51), (f, .21), (-f, .21))], [uvr("yeso", *p) for p in ((.01, .41), (.70, .41), (.70, .01), (.01, .01))], ARRIBA, (.98, .90, .77))
    estanque_(m, -.02, -.20, .26, .22)
    granado_(m, (-.20, -.38, 0), .36, .095, 34, .050)
    C.pie(m, 1.12, 1.12, yuyos=9)
    Q.tinaja(m, (-.40, -.60, 0), .05)
    Q.tinaja(m, (.23, -.38, .01), .036, True)
    return C.cerrar(m, 6.0, suciedad=.6)


@pieza
def estanque_(m, cx, cy, w, d, z=.045, g=.040):
    """Agua en una pileta de piedra."""
    for x, y, a, b in ((0, -1, w + 2 * g, g), (0, 1, w + 2 * g, g), (-1, 0, g, d), (1, 0, g, d)):
        m.bloque((cx + x * (w + g) / 2, cy + y * (d + g) / 2, z / 2), (a, b, z), "yeso", .007, tono=por(PIEDRA, m.r.uniform(.96, 1.08)), sin=("z-",))
    m.cara([V((cx + x * w / 2, cy + y * d / 2, z - .016)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("agua", *p) for p in ((.01, .01 + min(.4, d)), (.01 + min(.4, w), .01 + min(.4, d)), (.01 + min(.4, w), .01), (.01, .01))], ARRIBA, (1.25, 1.25, 1.25))


def media_iwan():
    """La sala abierta de arco, el iwán: una bóveda grande que sale al frente entre dos alas bajas, con la pared de adelante más alta, como en Ctesifonte."""
    m = Malla(3607)
    w, d, z = 1.08, .98, .72
    for s in (-1, 1):
        a, b = Q.muros(m, .33, .84, 0, z, ROSADA, cx=.375 * s, cy=.05, talud=.0, sin="s" + ("o" if s > 0 else "e"),
                       **{"este" if s > 0 else "oeste": [("p", .30, 0, .21, .38), ("v", .10, .22, .10, .16), ("v", .62, .22, .10, .16)]})
        Q.cajon(m, a, b, z, .09, ROSADA, .05, .375 * s, .05)
    Q.cabezas(m, C.lados(1.08, .84, 0, .05)[1], (.12, .28, .44, .60, .74), .56)
    Q.boveda(m, 0, -.36, .47, .46, .44, .50, por(CRUDO, 1.0), hs=.08, sem=3, ojo=False)
    m.muro(V((.21, .47, 0)), V((-1, 0, 0)), .42, .46, "barro", tono=ROSADA)
    H, y, g = 1.06, -.45, .10                # la pared de adelante
    Q.pared_arco(m, V((-w / 2, y, 0)), SUR, w, H, w / 2, .42, .80, ROSADA, fondo=.32, hs=.40, fin="barro", tono_fin=(.52, .45, .37), ribete="azulejo", tono_ribete=1.12, ancho=.065)
    m.muro(V((w / 2, y, 0)), ESTE, g, H, "barro", tono=ROSADA)
    m.muro(V((-w / 2, y + g, 0)), -ESTE, g, H, "barro", tono=ROSADA)
    m.muro(V((w / 2, y + g, z - .1)), V((-1, 0, 0)), w, H - z + .1, "barro", tono=ROSADA)
    Q.piso(m, w + .02, g + .02, H, por(ROSADA, 1.06), 0, y + g / 2)
    Q.lomo(m, (-w / 2 - .01, y + g - .012, H + .004), (w / 2 + .01, y + g - .012, H + .004), .046)      # atrás de las almenas, y otra por el lomo de la bóveda
    Q.lomo(m, (0, y + g + .02, .44 + .50 * .985), (0, .46, .44 + .50 * .985))
    Q.almenas_en_fila(m, (-w / 2 + .06, y + .04, H - .005), (w / 2 - .06, y + .04, H - .005), 7, .13, .13, faltan=(5,))
    for x in (.11, .24, .84, .97):           # los nichos ciegos, en dos filas
        for zz, h in ((.12, .30), (.56, .26)):
            nicho(m, V((-w / 2 + x, y, zz)), SUR, .085, h)
    Q.puerta(m, V((-.21, y + .325, 0)), SUR, .11, 0, .20, .38, marco="yeso", umbral=False)
    m.bloque((0, y - .02, .016), (.50, .16, .05), "yeso", .010, tono=por(YESO, .92), sin=("z-",))
    m.cara([V((x, y_, .010)) for x, y_ in ((-.21, y), (.21, y), (.21, y + .33), (-.21, y + .33))], [uvr("barro", *q) for q in ((.2, .4), (.62, .4), (.62, .07), (.2, .07))], ARRIBA, TOSTADA)
    Q.alfombra(m, (0, y + .14, .012), .19, .28, 0)
    C.pie(m, w, d, yuyos=9)
    Q.tinaja(m, (.44, -.52, 0), .052, True)
    Q.tinaja(m, (-.46, -.53, 0), .058)
    return C.cerrar(m, 7.0, suciedad=.6)


def zocalo(m, w, d, cy, p):
    m.bloque((0, cy - .02, p / 2), (w + .10, d + .10, p), "barro", .014, tono=por(CLARA, 1.04), sin=("z-",))
    for i in range(3):
        m.bloque((0, cy - d / 2 - .07 - .05 * (2 - i) / 2 - .02, p * (i + .5) / 3.4), (.44, .10 + .05 * (2 - i), p * (i + 1) / 3.4), "yeso", .008, tono=por(YESO, .96), sin=("z-", "y+"))


def pilastras(m, w, y0, y1, fr, p, zc):
    for s in (-1, 1):                          # las pilastras blancas de los costados y las dos del frente
        for y in (fr + .06, fr + .28, fr + .48, y1 - .05):
            m.bloque((s * (w / 2 - .012), y, p + (zc - p) / 2), (.05, .065, zc - p), "yeso", .008, tono=por(YESO, m.r.uniform(.95, 1.04)), sin=("z-", "z+"))
        m.bloque((s * (w / 2 - .06), y0 + .09, p + (zc - p) / 2), (.12, .16, zc - p), "yeso", .010, tono=por(YESO, .98), sin=("z-", "z+"))


@pieza
def nicho(m, o, d, w, h):
    """Un arco ciego, apenas hundido: una mancha de sombra con forma de arco."""
    n = d.cross(ARRIBA)
    q = [(-w / 2, 0), *[(x, z) for x, z in Q._arco(0, w, h, .6, 4 if malla.BAJO else 8)], (w / 2, 0)]
    for f, baja, t in ((.003, 0, (.44, .36, .28)), (.006, .84, (.86, .72, .58))):          # la sombra de arriba y el fondo
        m.cara([o + d * (x * (.86 if baja else 1)) + ARRIBA * (z * (baja or 1)) + n * f for x, z in q], [uvr("barro", .3 + x, .4 - z) for x, z in q], n, t)
    m.mancha(o + ARRIBA * -.01, "chorro", w * .5, .12, .3)


# ---------- tres plantas: PE-3-1 a PE-3-4 ----------
def alta_columnas():
    """La casa del que manda, hecha como la sede: escalinata, cuatro columnas de bola blanca, el friso, y las almenas del reino en los dos cuerpos."""
    m = Malla(3608)
    p, w, d, cy = .13, 1.14, 1.02, .08
    zocalo(m, w, d, cy, p)
    z, zc = 1.24, .96
    y1, y0 = cy + d / 2, cy - d / 2            # el cuerpo cerrado, atrás; el pórtico, adelante
    fr = y0 + .25
    a, b = Q.muros(m, w - .04, y1 - fr, p, z - .16, CLARA, sur=[("p", .41, 0, .28, .52, YV), ("v", .12, .26, .12, .24, YV), ("v", .86, .26, .12, .24, YV)],
                   este=[("v", .13, .22, .10, .42, {"reja": False}), ("v", .33, .22, .10, .42, {"reja": False}), ("v", .53, .22, .10, .42, {"reja": False})],
                   oeste=[("v", .13, .22, .10, .42, {"reja": False}), ("v", .33, .22, .10, .42, {"reja": False}), ("v", .53, .22, .10, .42, {"reja": False})], cy=(y1 + fr) / 2, talud=0)
    pilastras(m, w, y0, y1, fr, p, zc)
    for x in (-.315, -.105, .105, .315):
        Q.columna(m, (x, y0 + .08, p), zc - p)
    a, b = Q.muros(m, w, d, zc, z, CLARA, cy=cy, talud=0)
    m.cara([V((x, y, zc)) for x, y in ((-w / 2, y0), (w / 2, y0), (w / 2, fr + .02), (-w / 2, fr + .02))], [uvr("tabla", *q) for q in ((0, .02), (1.1, .02), (1.1, .25), (0, .25))], (0, 0, -1), (.5, .4, .3))
    Q.cajon(m, w, d, z, .10, CLARA, .065, cy=cy, borde="manto", tono_borde=REINO)
    Q.friso(m, w, d, z - .05, .15, cy=cy)
    Q.almenas(m, w, d, z, (6, 6), h=.14, cy=cy)
    zz = 1.46                                  # el cuerpo de arriba
    a, b = Q.muros(m, .56, .50, z - .10, zz, CLARA, sur=[("v", .10, .12, .10, .14, YV), ("v", .36, .12, .10, .14, YV)], este=[("v", .19, .12, .11, .14, YV)], cy=cy + .10)
    Q.cajon(m, a, b, zz, .08, CLARA, .055, cy=cy + .10, borde="manto", tono_borde=REINO)
    Q.friso(m, a, b, zz - .02, .10, cy=cy + .10)
    Q.almenas(m, a, b, zz, (4, 4), h=.12, cy=cy + .10, ancho=.12)
    C.pie(m, w + .1, d + .1, cy=cy - .02, yuyos=8)
    return C.cerrar(m, 8.0, amp=.012, suciedad=.5)


def alta_viento():
    """La alta de los dibujos: un prisma liso con la fila de ventanas negras. El cajón que asoma al medio del techo es acá una torre de viento, que baja el
    aire fresco a las piezas."""
    m = Malla(3609)
    w, d, z = 1.02, .96, 1.36
    ven = lambda L: [("v", L * (k + .5) / 4 - .05, .76, .10, .22) for k in range(4)]
    a, b = Q.muros(m, w, d, 0, z, CLARA, sur=[("p", .17, 0, .22, .42, {"abierta": .6}), ("p", .64, 0, .22, .42), *ven(w)], este=[("v", .18, .22, .10, .16), ("v", .66, .22, .10, .16), *ven(d)], oeste=ven(d), talud=.03)
    Q.cajon(m, a, b, z, .14, CLARA, .075)
    S, E, N, W = C.lados(w - .03, d - .03)
    for s, n in ((S, 6), (E, 5)):
        Q.cabezas(m, s, [s[2] * (k + .5) / n for k in range(n)], .60)
    Q.canalon(m, E, .80, 1.22)
    Q.canalon(m, W, .24, 1.22)
    torre_de_viento(m, -.06, .08, z - .14)
    Q.alfombra(m, (.26, -.18, z - .14), .20, .32, .06)
    Q.tapiz(m, V((-.20, -b / 2 - .006, z)), SUR, .21, .34, "tapete")
    Q.tinaja(m, (.31, .30, z - .14), .042)
    C.pie(m, w, d, (("lena", (.55, -.10, 0), 0, .22, 4, .022),), yuyos=9)
    Q.tinaja(m, (0, -.54, 0), .056)
    return C.cerrar(m, 9.0, suciedad=.6)


@pieza
def torre_de_viento(m, x, y, z, w=.34, h=.70):
    """El cajón de abajo, la caña, y arriba las bocas entre pilares de yeso, abiertas a los cuatro vientos."""
    a, b = Q.muros(m, w + .12, w + .10, z, z + .15, CLARA, cx=x, cy=y, talud=.012)
    Q.piso(m, a, b, z + .15, por(CLARA, 1.02), x, y)
    zb, zt = z + h * .55, z + h - .07
    Q.muros(m, w, w, z + .15, zb, CLARA, cx=x, cy=y, talud=0)
    m.bloque((x, y, zb + .012), (w + .035, w + .035, .026), "barro", .008, tono=por(CLARA, 1.06))
    m.bloque((x, y, (zb + zt) / 2), (w - .08, w - .08, zt - zb), "piedra", 0, tono=(.16, .13, .11), sin=("z-", "z+"))
    n = 4
    for o, dr, L in C.lados(w, w, x, y):
        for k in range(n):
            q = o + dr * (L * k / n + (.022 if k == 0 else .012)) - dr.cross(ARRIBA) * .022
            m.bloque(q + ARRIBA * ((zb + zt) / 2), (.044 if k == 0 else .034, .044, zt - zb), "yeso", .005, math.atan2(dr.y, dr.x), tono=por(YESO, m.r.uniform(.95, 1.04)), sin=("z-", "z+"))
    m.bloque((x, y, zt + .035), (w + .05, w + .05, .070), "barro", .012, tono=por(CLARA, 1.05))
    Q.tejuelas(m, w + .05, w + .05, zt + .070, .062, x, y)
    Q.friso(m, w + .05, w + .05, zt + .062, .052, x, y, .006)
    for s in (-1, 1):                        # los palos que quedan de andamio
        m.tubo((x - w / 2 - .09, y + .08 * s, zb - .05), (x + w / 2 + .09, y + .08 * s, zb - .05), .011, n=5, tono=ALAMO)


CASAS = {f.__name__: f for f in (chica_lucera, chica_almenas, chica_cupula, chica_bovedas, media_terraza, media_patio, media_iwan, alta_columnas, alta_viento)}


# ---------- lo de alrededor ----------
HOJA = (.56, .70, .28)


@etnia.cosa(3701)
def huerta(m):
    """Azafrán, en canteros partidos por la acequia, con su tapia de barro. De 0,8 x 0,65."""
    for s in (-1, 1):
        for k in range(3):
            y = -.20 + .20 * k

            def f(i, j):
                t, q = i / 5, j / 3
                return V((s * (.055 + .275 * t), y + .16 * (q - .5), .032 * math.sin(math.pi * q) ** .7 * (1 if 0 < i < 5 else .2))), uvr("tierra", .02 + .27 * t, .02 + .3 * q), (1.0, .90, .80)
            m.grilla(f, 5, 3)
            for i in range(5):
                for j in range(2):
                    azafran(m, V((s * (.085 + .052 * i) + m.r.uniform(-.010, .010), y - .035 + .070 * j + m.r.uniform(-.010, .010), .026)))
    m.cara([V((x, y, .014)) for x, y in ((-.030, -.33), (.030, -.33), (.030, .33), (-.030, .33))], [uvr("agua", *p) for p in ((.1, .40), (.16, .40), (.16, .01), (.1, .01))], ARRIBA, (1.3, 1.3, 1.3))
    for s in (-1, 1):
        for k in range(1 if malla.BAJO else 5):
            n = 1 if malla.BAJO else 5
            m.bloque((s * .040, -.33 + .66 * (k + .5) / n, .012), (.024, .66 / n - .004, .030), "yeso", .005, tono=por(PIEDRA, m.r.uniform(.85, 1.1)), sin=("z-",))
        m.bloque((s * .375, 0, .055), (.050, .70, .11), "barro", .014, tono=por(ARENA, m.r.uniform(.94, 1.0)), sin=("z-",))
        for y, x0 in ((.325, .215), (-.325, .215)):
            m.bloque((s * x0, y, .055), (.31, .050, .11), "barro", .014, tono=por(ARENA, m.r.uniform(.94, 1.0)), sin=("z-",))


@pieza
def azafran(m, p):
    """Tres pétalos lilas y unas hojas finas."""
    if m.r.random() < .06:
        return
    k, t, a0 = 2 if malla.BAJO else 3, m.r.uniform(.85, 1.15), m.r.uniform(0, 6)
    h, w = (.052, .036) if malla.BAJO else (.050, .017)
    for i in range(k):
        a = a0 + (math.pi / 2 if malla.BAJO else 2.094) * i
        d, l = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        c0, c1 = por((.72, .46, 1.02), t * .8), por((.98, .68, 1.34), t)
        if malla.BAJO:
            q = [p - l * w * .3, p + l * w * .3, p + l * w + ARRIBA * h, p - l * w + ARRIBA * h]
        else:
            q = [p + ARRIBA * .008, p + d * w * .7 + l * w + ARRIBA * h * .7, p + d * w * 1.5 + ARRIBA * h, p + d * w * .7 - l * w + ARRIBA * h * .7]
        for s in (1, -1):
            m.cara(q, [uvr("lienzo", .10 + .05 * i, .1), uvr("lienzo", .14 + .05 * i, .1), uvr("lienzo", .14 + .05 * i, .14), uvr("lienzo", .10 + .05 * i, .14)], d * s + ARRIBA * .2, [c0, c1, c1, c1] if not malla.BAJO else [c0, c0, c1, c1],
                   normales=[(ARRIBA + d * .3).normalized()] * 4)
    ob.yuyo(m, p, .05, 4) if not malla.BAJO else None


@etnia.cosa(3702)
def mastil(m):
    ob.mastil(m, (0, 0, 0), D.MASTIL, .025)


@etnia.cosa(3703)
def altar(m):
    """El altar del fuego que está en todas las láminas: blanco, con su escalerita y las brasas arriba."""
    t = (1.05, 1.02, .95)
    z = 0.0
    for w, h in ((.34, .09), (.27, .08), (.20, .17), (.25, .05), (.29, .05)):
        m.bloque((.04, 0, z + h / 2), (w, w, h), "yeso", .010, tono=por(t, m.r.uniform(.95, 1.05)), sin=("z-",))
        z += h
    n = 5
    for i in range(n):
        h = .34 * (i + 1) / n
        m.bloque((-.27 + .046 * i, 0, h / 2), (.050, .13, h), "yeso", .007, tono=por(t, m.r.uniform(.96, 1.06)), sin=("z-", "x+"))
    c = V((.04, 0, z))
    m.torno(c, [(.075, 0), (.115, .035), (.120, .060), (.100, .055), (.080, .030), (.001, .026)], 14, "hierro", 1.1)
    for k in range(7 if malla.BAJO else 12):
        a, r = 2.399 * k, .070 * math.sqrt(k / 12)
        m.tinte = V((2.0, .70, .20) if k % 3 else (.45, .40, .38))
        m.roca(c + V((math.cos(a) * r, math.sin(a) * r, .050 + .012 * (k % 3))), .022, .8, 1.0)
    m.tinte = V((1, 1, 1))
    m.mancha(c + ARRIBA * .06, "hollin", .13, 0, .7)
    ob.lena(m, (.05, .27, 0), .3, .18, 3, .018)


@etnia.cosa(3704)
def estanque(m):
    """Una pileta de piedra con su canal, como las de los jardines de Pasargada."""
    estanque_(m, .02, 0, .34, .24, .065, .050)
    for s in (-1, 1):
        m.bloque((.02 + s * .042, -.255, .022), (.030, .17, .048), "yeso", .006, tono=por(PIEDRA, m.r.uniform(.92, 1.06)), sin=("z-",))
    m.cara([V((x, y, .026)) for x, y in ((-.010, -.34), (.050, -.34), (.050, -.17), (-.010, -.17))], [uvr("agua", *p) for p in ((.1, .3), (.16, .3), (.16, .13), (.1, .13))], ARRIBA, (1.3, 1.3, 1.3))
    Q.tinaja(m, (-.23, .16, 0), .058, True)
    Q.tinaja(m, (-.29, .06, 0), .045)
    Q.tinaja(m, (.29, -.12, 0), .040)
    ob.yuyo(m, (.25, .20, 0), .10, 6)


@etnia.cosa(3705)
def telar(m):
    """El telar de pie, con un tapiz a medio hacer."""
    for s in (-1, 1):
        m.viga((s * .22, .03, 0), (s * .22, .06, .56), .040, .040, arriba=V((0, 1, 0)), tono=por(ALAMO, .85))
        m.viga((s * .22, .24, 0), (s * .22, .06, .44), .030, .030, arriba=V((1, 0, 0)), tono=por(ALAMO, .75), caps=False)
    m.tubo((-.26, .055, .53), (.26, .055, .53), .022, n=8, tono=por(ALAMO, .9))
    m.tubo((-.26, .030, .09), (.26, .030, .09), .022, n=8, tono=por(ALAMO, .9))
    p = lambda x, f: V((x, .012 + .024 * f, .09 + .44 * f))
    for s in (1, -1):
        e = V((0, -.004 * s, 0))
        m.cara([p(-.18, .02) + e, p(.18, .02) + e, p(.18, .55) + e, p(-.18, .55) + e], [uvr("tapete", .35 - .34 * f, .01 + .41 * x) for x, f in ((0, 0), (1, 0), (1, 1), (0, 1))], (0, -s, .05), (1.2, 1.2, 1.2))
        m.cara([p(-.18, .55) + e, p(.18, .55) + e, p(.18, .97) + e, p(-.18, .97) + e], [uvr("lona", .1 + .3 * x, .3 - .2 * f) for x, f in ((0, 0), (1, 0), (1, 1), (0, 1))], (0, -s, .05), (1.05, 1.02, .92))
    m.viga((-.20, .002, .335), (.20, .002, .335), .016, .022, tono=ALAMO, caps=False)
    m.viga((-.16, -.17, .075), (.16, -.17, .075), .10, .022, reg="tabla", tono=(1.2, .95, .72))
    for x in (-.12, .12):
        m.viga((x, -.17, 0), (x, -.17, .07), .022, .08, arriba=V((0, 1, 0)), bisel=0, tono=por(ALAMO, .7))
    for x, y, t in ((.27, -.12, (.50, .62, .95)), (.33, -.06, (1.15, .70, .42)), (.25, -.03, (1.25, 1.15, .90))):
        m.torno((x, y, 0), [(.012, 0), (.032, .015), (.034, .035), (.018, .058), (.001, .060)], 8, "lienzo", t)


# ---------- plantas ----------
@pieza
def granado_(m, c, h, r, n, l, fruta=0, copas=((0, 0, 0, 1.0),)):
    """Un granado: varios troncos finos desde el suelo, la copa en montones desparejos de hojas chicas y, si lleva, las granadas. copas = (x, y, z, talla) de
    cada montón, en radios. Las hojas tienen una sola cara, que mira para arriba: la cámara nunca baja de ahí."""
    c = V(c)
    o = c + ARRIBA * (h - r)
    total = sum(q[3] ** 2 for q in copas)
    for i, (x, y, z, talla) in enumerate(copas):
        p, R = o + V((x, y, z)) * r, r * talla
        m.tubo(c + V((x, y, 0)) * r * .18, p - ARRIBA * R * .3, .020, .012, 6, tono=(.70, .58, .48), caps=(False, False))
        m.torno(p - ARRIBA * R * .66, [(R * .30, 0), (R * .80, R * .55), (.004, R * 1.38)], 8, "hoja", por(HOJA, .40))
        k_ = max(1, round(n * talla ** 2 / total)) * 4
        azar = [[m.r.random() for _ in range(5)] for _ in range(k_)]
        for k in range(0, k_, 4 if malla.BAJO else 1):
            q = azar[k]
            w, a = 1 - 1.55 * (k + .5) / k_, 2.399 * k
            s = math.sqrt(max(0, 1 - w * w))
            d = V((math.cos(a) * s, math.sin(a) * s, w))
            e = p + V((d.x, d.y, d.z * .84)) * (R * (.78 + .34 * q[0]))
            L = l * (1.0 if malla.BAJO else .58) * (.75 + .5 * q[1])
            f = (d.orthogonal() * math.cos(6.28 * q[2]) + d.cross(d.orthogonal()) * math.sin(6.28 * q[2])).normalized()
            g = d.cross(f)
            u, t = .02 + .36 * q[3], por(HOJA, (.52 + .56 * q[4]) * (.78 + .30 * w))
            nn = (d + ARRIBA * .5).normalized()
            m.cara([e - f * L, e - g * L * .55 - nn * L * .2, e + f * L, e + g * L * .55 - nn * L * .2], [uvr("hoja", u + i_, j) for i_, j in ((0, .07), (.03, .01), (.06, .07), (.03, .13))], nn, t, normales=[nn] * 4)
    for k in range(fruta):
        x, y, z, talla = copas[k % len(copas)]
        a, w = 2.399 * k + .4, m.r.uniform(-.45, .35)
        s = math.sqrt(1 - w * w)
        p = o + V((x, y, z)) * r + V((math.cos(a) * s, math.sin(a) * s, w * .84)) * (r * talla * 1.0)
        if malla.BAJO:
            e, nn = V((-math.sin(a), math.cos(a), 0)), V((math.cos(a), math.sin(a), .8)).normalized()
            g = nn.cross(e)
            m.cara([p + e * i * .025 + g * j * .025 for i, j in ((-1, 0), (0, -1), (1, 0), (0, 1))], [uvr("lienzo", .1, .1)] * 4, nn, (.66, .10, .07))
        else:
            m.torno(p - ARRIBA * .024, [(.004, 0), (.020, .010), (.022, .027), (.008, .042), (.013, .050)], 8, "lienzo", (.66, .10, .07))


@etnia.cosa(3706)
def granado(m):
    granado_(m, (0, 0, 0), .74, .19, 112, .058, 8, ((-.45, -.20, -.15, .92), (.62, .10, -.45, .80), (.05, .50, .35, .85)))


@etnia.cosa(3707)
def cipres(m):
    """El ciprés de los relieves de Persépolis: una llama oscura, ancha abajo y con la punta fina."""
    h, r = 1.22, .165
    m.torno((0, 0, .08), [(r * .40, 0), (r * .74, .16), (r * .66, .42), (r * .36, .78), (.004, 1.06)], 11, "hoja", (.24, .33, .21))
    m.tubo((0, 0, 0), (0, 0, .26), .028, .018, 6, tono=(.62, .52, .46), caps=(False, False))
    n = 560
    azar = [[m.r.random() for _ in range(4)] for _ in range(n)]
    for k in range(0, n, 4 if malla.BAJO else 1):
        t = (k + azar[k][0]) / n
        a, R = 2.399 * k + 1.6 * azar[k][3], r * (.42 + 3.0 * t if t < .16 else .90 * ((1 - t) / .84) ** .80) * (.70 + .46 * azar[k][1])
        d = V((math.cos(a), math.sin(a), .55)).normalized()
        o = V((math.cos(a) * R * .8, math.sin(a) * R * .8, .07 + (h - .09) * t))
        L, w = (.130, .064) if malla.BAJO else (.060 + .045 * azar[k][2], .021)
        e, f = (ARRIBA + V((d.x, d.y, 0)) * .35).normalized() * L, V((-d.y, d.x, 0)).normalized() * w
        u, tt = .02 + .36 * azar[k][2], por((.33, .44, .28), .60 + .42 * azar[k][3] + .22 * t)
        m.cara([o - e * .4, o - f, o + e, o + f], [uvr("hoja", u + p, q) for p, q in ((0, .07), (.03, .01), (.06, .07), (.03, .13))], d, tt, normales=[(d + ARRIBA * .25).normalized()] * 4)


COSAS = {f.__name__: f for f in (huerta, mastil, altar, estanque, telar, granado, cipres)}

if __name__ == "__main__":
    import taller  # primero: es el que deja a mano el paquete armado
    import casas_obra
    etnia.sacar_pueblo(D, CASAS, COSAS, ob.bandera(l=1.08, h=.434, reg="insignia", cola=.0), obras=taller.con_casas("persa_pueblo", casas_obra, sys.modules[__name__], Q, C, O, ob, K))
