"""Las casas del pueblo egipcio y lo que hay alrededor.

En los dibujos del juego (EG-1-1 a EG-3-4) son cajas de pared crema con el techo plano, más oscuro, adentro de un borde claro; zócalo rojo; una mancha ocre
debajo del techo; la puerta parda al medio y, de costado, una ventana ancha y negra con barrotes blancos. Las de dos plantas son más anchas, con dos ventanas
de barrotes; las de tres, dos cuerpos: uno bajo adelante o al costado, y otro alto. Acá cada una guarda eso y cambia lo que lleva arriba, que es lo que se ve:
el tomavientos, la escalera y las esteras, los graneros, el toldo del reino, la sala alta con sus barrotes, la terraza de columnas, la torre.
El color del reino, donde lo lleva la sede: la banda de abajo de la cornisa, y la tela entre palos blancos, como sus banderas.

Frente al sur (-Y), centro de la base en el origen, un 11 % más grandes de lo que quedan (etnia.ESCALA). De alero a alero, hasta 1,16 x 1,16; la alta, 1,38.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import math  # noqa: E402

import casas as C  # noqa: E402
import malla  # noqa: E402
import objetos as ob  # noqa: E402
import obra as O  # noqa: E402
import partes as E  # noqa: E402
from malla import ARRIBA, Malla, V, por, uvr  # noqa: E402

GOLA = .14                      # lo que sube la cornisa por encima de la pared
AZOTEA = .038                   # y a qué altura queda el piso


# ---------- una planta ----------
def chica_barrotes():
    """La de los dibujos 11 a 14: la caja sola, con la puerta al frente y los barrotes al este. Arriba, el tomavientos y los dátiles al sol."""
    m = Malla(3831)
    w, d, z = .96, .88, .56
    E.cuerpo(m, w, d, 0, z, E.CAL, sur=[("p", .37, 0, .22, .39)], este=[("r", .22, .20, .44, .19)], norte=[("v", .40, .32, .12, .08)], oeste=[("v", .36, .30, .12, .09)])
    a = z + AZOTEA
    E.tomavientos(m, -.23, .20, a, .28, .32, .25)
    E.tapete(m, .20, -.16, a, .40, .30, .05, "datiles")
    E.trampilla(m, .27, .22, a)
    E.vasija(m, (-.33, -.28, a), .15)
    E.vasija(m, (-.22, -.31, a), .12, "yeso", E.TERRACOTA)
    E.al_pie(m, w, d, ((E.vasija, (.40, -.52, 0), .19, "yeso", E.TERRACOTA), (E.canasto, (-.36, -.53, 0), .055)))
    return C.cerrar(m, 1.0, .012)


def chica_escalera():
    """La más humilde: pretil de barro, las puntas de los troncos a la vista, una escalera maciza al este y media azotea a la sombra de las esteras."""
    m = Malla(3832)
    w, d, z, cx = .80, .92, .54, -.115
    E.cuerpo(m, w, d, 0, z, E.CREMA, sur=[("p", .13, 0, .21, .38), ("r", .45, .20, .24, .16)], oeste=[("v", .50, .30, .12, .09)], cx=cx, banda=None, corona="barro", piso=E.PISO_VIEJO)
    E.escalera(m, cx + w / 2 - .02, -.38, .33, z + .03, .19, 7)
    a = z + .034
    E.sombra(m, cx - .28, cx + .28, -.02, .34, a, .33)
    E.tapete(m, cx - .02, .15, a, .40, .24)
    E.vasija(m, (cx - .27, -.32, a), .15, "yeso", E.TERRACOTA)
    E.canasto(m, (cx + .02, -.30, a), .060)
    E.vasija(m, (cx + .24, -.33, a), .11)
    E.al_pie(m, w, d, ((E.vasija, (-.46, -.54, 0), .16), (E.canasto, (-.10, -.55, 0), .05)), cx=cx)
    return C.cerrar(m, 2.0, .014)


def chica_silos():
    """La casa atrás y adelante el patio con su tapia de adobe: tres graneros redondos y el horno de pan, como en los barrios de Amarna."""
    m = Malla(3833)
    w, d, z, cy = .98, .50, .52, .235
    s = cy - d / 2
    E.cuerpo(m, w, d, 0, z, E.CREMA, sur=[("p", .36, 0, .20, .37), ("v", .12, .30, .12, .09)], este=[("r", .12, .20, .26, .16)], oeste=[("v", .18, .30, .12, .09)], cy=cy, piso=E.PISO)
    a = z + AZOTEA
    E.ropa(m, .22, cy + .03, a, .38, .15, .06)
    E.trampilla(m, -.08, cy + .03, a)
    E.vasija(m, (-.36, cy - .10, a), .14)
    E.vasija(m, (-.35, cy + .07, a), .12, "yeso", E.TERRACOTA)
    x, y = w / 2 - .03, -.50
    E.tapia(m, [(-x, s), (-x, y), (x, y), (x, s)], .20, hueco=(1, .36, .58))
    E.silo(m, (.315, -.13, 0), .135, .43, E.CAL, giro=-.5)
    E.silo(m, (.33, -.375, 0), .115, .35, E.CREMA, giro=-.9)
    E.silo(m, (-.335, -.14, 0), .125, .40, E.CREMA, giro=.5)
    E.horno(m, (-.31, -.375, 0), .075, .14)
    E.vasija(m, (-.17, -.10, 0), .13)
    E.al_pie(m, w, .96, ((E.vasija, (.13, -.555, 0), .14),))
    return C.cerrar(m, 3.0, .014)


def chica_toldo():
    """La que dice de quién es el pueblo: la banda del reino debajo de la cornisa y, sobre la azotea, su tela entre cuatro palos blancos."""
    m = Malla(3834)
    w, d, z = .98, .84, .54
    E.cuerpo(m, w, d, 0, z, E.CAL, sur=[("p", .20, 0, .22, .38), ("r", .56, .19, .30, .17)], este=[("r", .22, .19, .38, .17)], oeste=[("v", .36, .28, .12, .09)], banda="manto")
    a = z + AZOTEA
    E.sombra(m, -.02, .38, -.27, .27, a, .34, "manto")
    E.tapete(m, .18, .02, a, .34, .44)
    E.catre(m, .20, .02, a, .05)
    E.vasija(m, (-.36, .26, a), .13)
    E.trampilla(m, -.28, -.16, a)
    E.canasto(m, (.10, -.05, a), .055)
    E.al_pie(m, w, d, ((E.vasija, (-.40, -.50, 0), .19), (E.vasija, (-.29, -.51, 0), .14, "yeso", E.TERRACOTA)))
    return C.cerrar(m, 4.0, .012)


# ---------- dos plantas ----------
def media_sala():
    """La de los dibujos 21 a 24, ancha, con dos ventanitas al frente y dos rejas al este; y al medio la sala alta, que toma la luz por arriba de los techos."""
    m = Malla(3835)
    w, d, z, zs = 1.08, 1.04, .56, .90
    E.cuerpo(m, w, d, 0, z, E.CAL, sur=[("p", .42, 0, .25, .40), ("v", .15, .31, .14, .09), ("v", .79, .31, .14, .09)], este=[("r", .12, .20, .34, .18), ("r", .58, .20, .34, .18)], banda="friso",
             norte=[("v", .30, .31, .14, .09)], oeste=[("r", .34, .20, .36, .18)])
    a = z + AZOTEA
    E.cuerpo(m, .60, .54, a, zs, E.CREMA, sur=[("r", .15, .07, .30, .15)], este=[("r", .12, .07, .30, .15)], oeste=[("r", .12, .07, .30, .15)], cx=-.05, cy=.10, zocalo=0, banda=None, talud=.02)
    b = zs + AZOTEA
    E.trampilla(m, -.18, .22, b)
    E.vasija(m, (.10, .24, b), .13)
    E.tapete(m, .02, .04, b, .34, .20)
    E.tapete(m, -.16, -.34, a, .38, .20, .03)
    E.vasija(m, (.38, .32, a), .15, "yeso", E.TERRACOTA)
    E.vasija(m, (.40, .19, a), .13)
    E.canasto(m, (.24, -.36, a), .060)
    E.al_pie(m, w, d, ((E.vasija, (.44, -.59, 0), .18), (E.vasija, (-.44, -.59, 0), .15, "yeso", E.TERRACOTA)))
    return C.cerrar(m, 5.0, .014)


def media_portico():
    """La del que manda en el pueblo: abajo, la entrada entre dos columnas de papiro; arriba, el cuarto alto y la terraza con la tela del reino."""
    m = Malla(3836)
    w, d, z, z2, f = 1.06, 1.02, .54, 1.00, .20
    x, y = w / 2, d / 2
    # el cuerpo entero lleva la cornisa; el frente va aparte, con la galería metida entre dos trozos de pared
    E.cuerpo(m, w, d, 0, z, E.CAL, este=[("r", .32, .19, .46, .18)], norte=[("v", .40, .30, .14, .09)], oeste=[("v", .50, .30, .14, .09)], banda="manto", lados="eno", talud=0)
    p = .13                                         # el ancho de esos dos trozos
    for a in (-x, x - p):
        m.muro(V((a, -y, 0)), V((1, 0, 0)), p, z, "yeso", tono=E.CAL)
        m.muro(V((a - .004, -y - .008, 0)), V((1, 0, 0)), p + .008, .15, "almagre", v0=.004, tono=E.ALMAGRE)
    m.muro(V((-x + p, -y, z - .13)), V((1, 0, 0)), w - 2 * p, .13, "yeso", tono=E.CAL)
    m.cara([(-x + p, -y, z - .13), (x - p, -y, z - .13), (x - p, -y + f, z - .13), (-x + p, -y + f, z - .13)], [uvr("tabla", *q) for q in ((0, .01), (.8, .01), (.8, .2), (0, .2))], -ARRIBA, (.5, .42, .34))
    m.muro(V((-x - .008, -y - .008, z - .089)), V((1, 0, 0)), w + .016, .085, "manto", paso=.20, tono=(1.02,) * 3)
    for a, s in ((-x + p, 1), (x - p, -1)):
        m.muro(V((a, -y + (f if s > 0 else 0), 0)) if s < 0 else V((a, -y, 0)), V((0, 1, 0)), f, z - .13, "yeso", tono=por(E.CAL, .9)) if s > 0 else m.muro(V((a, -y + f, 0)), V((0, -1, 0)), f, z - .13, "yeso", tono=por(E.CAL, .9))
    o = V((-x + p, -y + f, 0))
    hs = [("p", .28, 0, .24, .37), ("v", .09, .25, .11, .09), ("v", .60, .25, .11, .09)]
    m.muro(o, V((1, 0, 0)), w - 2 * p, z - .13, "yeso", [h[1:5] for h in hs], tono=E.CREMA)
    E.puerta(m, o, V((1, 0, 0)), *hs[0][1:5], umbral=False)
    for h in hs[1:]:
        E.ventanita(m, o, V((1, 0, 0)), *h[1:5])
    m.bloque((0, -y + f / 2 - .015, .022), (w - 2 * p + .04, f + .05, .044), "yeso", .006, tono=por(E.CREMA, 1.04), sin=("z-",))
    for s in (-1, 1):
        E.columna(m, (s * .17, -y + .045, .040), z - .13 - .040, .031)
    E.gola(m, w, d, z, tono=E.CAL)
    a = z + AZOTEA
    E.cuerpo(m, .92, .44, a, z2, E.CREMA, sur=[("p", .12, 0, .19, .33, {"umbral": False}), ("r", .42, .12, .34, .17)], este=[("r", .09, .12, .24, .17)], oeste=[("v", .16, .22, .13, .09)], cy=.24, zocalo=.09, banda="manto", talud=.02)
    b = z2 + AZOTEA
    E.tomavientos(m, .22, .25, b, .24, .28, .20)
    E.vasija(m, (-.32, .30, b), .14)
    E.tapete(m, -.14, .22, b, .30, .22, .08)
    E.sombra(m, -.01, .40, -.41, -.09, a, .30, "manto", cae=.05)
    E.tapete(m, .19, -.26, a, .34, .24)
    E.vasija(m, (-.40, -.38, a), .14)
    E.canasto(m, (-.27, -.40, a), .055)
    E.al_pie(m, w, d, ((E.vasija, (.45, -.57, 0), .18), (E.vasija, (-.45, -.57, 0), .16, "yeso", E.TERRACOTA)))
    return C.cerrar(m, 6.0, .012)


def media_escalones():
    """La de los dibujos 33 y 34, pero de dos pisos: el ala baja al oeste y el cuerpo alto al este, y la terraza techada con esteras."""
    m = Malla(3837)
    d, z1, z2, wa, wb = .98, .52, .96, .56, .54
    xa, xb = -.27, .27
    E.cuerpo(m, wa, d, 0, z1, E.CREMA, sur=[("p", .17, 0, .22, .38)], norte=[("v", .2, .3, .13, .09)], oeste=[("r", .28, .20, .40, .17)], cx=xa, corona="barro", banda=None, lados="sno", talud=.02, piso=E.PISO_VIEJO)
    E.cuerpo(m, wb, d - .06, 0, z2, E.CAL, sur=[("r", .13, .22, .28, .17), ("v", .11, .62, .12, .10), ("v", .31, .62, .12, .10)], este=[("r", .16, .58, .44, .18), ("v", .22, .28, .13, .09), ("v", .56, .28, .13, .09)],
             norte=[("v", .2, .6, .13, .09)], oeste=[("p", .54, .57, .17, .27, {"umbral": False})], cx=xb, cy=.02)
    a, b = z1 + .034, z2 + AZOTEA
    E.sombra(m, xa - .20, xa + .19, -.02, .38, a, .33)
    E.tapete(m, xa, .18, a, .30, .28)
    E.vasija(m, (xa - .17, -.36, a), .15)
    E.vasija(m, (xa - .06, -.38, a), .12, "yeso", E.TERRACOTA)
    E.catre(m, xa + .10, -.24, a, .1)
    E.tomavientos(m, xb, .26, b, .24, .28, .22)
    E.trampilla(m, xb + .07, -.05, b)
    E.canasto(m, (xb - .12, -.28, b), .060)
    E.al_pie(m, 1.08, d, ((E.vasija, (.44, -.55, 0), .18), (E.canasto, (.33, -.55, 0), .05)))
    return C.cerrar(m, 7.0, .014)


# ---------- tres plantas ----------
def alta_torre():
    """La de los dibujos 33 y 34: el ala con su reja y al lado la torre, con la banda ocre a media altura y otra reja arriba. Lleva el color del reino, como
    las cuatro torres de la sede."""
    m = Malla(3838)
    d, z1, z2, wa, wb = 1.02, .62, 1.36, .64, .62
    xa, xb = -.31, .31
    E.cuerpo(m, wa, d - .04, 0, z1, E.CREMA, sur=[("r", .12, .25, .40, .19)], norte=[("v", .25, .38, .14, .09)], oeste=[("r", .28, .25, .44, .19)], cx=xa, cy=.02, lados="sno", talud=.02, banda="friso")
    q = E.cuerpo(m, wb, d, 0, .72, E.CAL, sur=[("p", .18, 0, .25, .44)], este=[("r", .30, .26, .42, .19)], norte=[("v", .25, .42, .14, .09)], cx=xb, banda="ocre", corona=None, talud=.02)
    q = E.cuerpo(m, *q, .72, z2, E.CAL, sur=[("r", .12, .24, .34, .19)], este=[("r", .20, .24, .52, .19)], norte=[("v", .22, .30, .14, .09)], oeste=[("p", .54, -.03, .17, .27, {"umbral": False}), ("v", .20, .30, .13, .09)],
                 cx=xb, zocalo=0, banda="manto", talud=.03)
    a, b = z1 + AZOTEA, z2 + AZOTEA
    E.sombra(m, xb - .19, xb + .19, -.30, .16, b, .30, "manto")
    E.tapete(m, xb, -.06, b, .30, .36)
    E.vasija(m, (xb - .17, .34, b), .14)
    E.trampilla(m, xb + .10, .33, b)
    E.tapete(m, xa, -.24, a, .40, .28, .05, "datiles")
    E.vasija(m, (xa - .21, .36, a), .16)
    E.vasija(m, (xa - .08, .38, a), .13, "yeso", E.TERRACOTA)
    E.catre(m, xa + .02, .16, a, 1.5)
    E.canasto(m, (xa - .20, .04, a), .060)
    E.al_pie(m, 1.26, d, ((E.vasija, (-.48, -.56, 0), .20), (E.vasija, (-.36, -.57, 0), .16, "yeso", E.TERRACOTA), (E.canasto, (.56, -.57, 0), .055)))
    return C.cerrar(m, 8.0, .014)


def alta_tebas():
    """La de los dibujos 31 y 32, un cuerpo bajo adelante y otro alto atrás. Arriba, como en la casa pintada en la tumba de Djehutynefer, están los graneros y
    la cocina: en la ciudad no sobraba lugar."""
    m = Malla(3839)
    w, d, z1, z2, z3 = 1.06, 1.10, .60, 1.04, 1.44
    E.cuerpo(m, w, d, 0, z1, E.CAL, sur=[("p", .40, 0, .26, .43), ("v", .15, .34, .14, .10), ("v", .77, .34, .14, .10)], este=[("r", .14, .24, .38, .19), ("r", .62, .24, .36, .19)], norte=[("v", .4, .36, .14, .09)],
             oeste=[("r", .34, .24, .40, .19)], talud=.025, banda="friso")
    a, cy = z1 + AZOTEA, .20
    E.cuerpo(m, .98, .62, a, z2, E.CREMA, sur=[("v", .17, .19, .15, .11), ("p", .42, 0, .17, .29, {"umbral": False}), ("v", .67, .19, .15, .11)], este=[("r", .12, .13, .36, .17)], oeste=[("r", .14, .13, .34, .17)],
             norte=[("v", .3, .2, .14, .10)], cy=cy, zocalo=.09, banda="ocre", talud=.02)
    b = z2 + AZOTEA
    E.cuerpo(m, .48, .50, b, z3, E.CAL, sur=[("r", .10, .12, .26, .15)], este=[("v", .18, .16, .14, .10)], oeste=[("p", .14, 0, .16, .27, {"umbral": False})], cx=.20, cy=cy, zocalo=0, banda=None, talud=.02)
    E.silo(m, (-.34, cy + .11, b), .105, .32, E.CAL, giro=.2)
    E.silo(m, (-.13, cy + .13, b), .095, .29, E.CREMA, giro=0)
    E.silo(m, (-.35, cy - .13, b), .095, .28, E.CREMA, giro=.4)
    E.horno(m, (-.16, cy - .15, b), .065, .11)
    c = z3 + AZOTEA
    E.trampilla(m, .13, cy + .08, c)
    E.vasija(m, (.30, cy - .12, c), .14)
    for s in (-1, 1):                               # la glorieta de la terraza, con dos columnas
        E.columna(m, (s * .30, -.455, a), .30, .024)
    m.viga((-.40, -.455, a + .314), (.40, -.455, a + .314), .040, .034, tono=(1.10, .56, .40))
    m.viga((-.40, -.125, a + .345), (.40, -.125, a + .345), .030, .030, tono=E.MADERA)
    for k in range(2):
        e, u = -.38 + .38 * k, .01
        f = lambda i, j, z_=0.0: (V((e + .39 * i / 2, -.50 + .39 * j / 2, a + .345 + .040 * j / 2 + z_ + .005 * k - .010 * math.sin(math.pi * i / 2))), uvr("estera", u + .39 * i / 2 + .4 * k, .01 + .39 * (1 - j / 2)), (1.20, 1.14, 1.02))
        m.grilla(f, 2, 2, hacia=ARRIBA)
        m.grilla(lambda i, j: (f(i, j, -.006)[0], f(i, j)[1], (.62, .56, .48)), 2, 2, hacia=-ARRIBA)
    E.vasija(m, (.43, -.32, a), .15)
    E.vasija(m, (-.44, -.42, a), .13)
    E.al_pie(m, w, d, ((E.vasija, (.44, -.62, 0), .20, "yeso", E.TERRACOTA), (E.vasija, (-.44, -.62, 0), .17)))
    return C.cerrar(m, 9.0, .014)


CASAS = {f.__name__: f for f in (chica_barrotes, chica_escalera, chica_silos, chica_toldo, media_sala, media_portico, media_escalones, alta_torre, alta_tebas)}


# ---------- lo de alrededor ----------
@malla.pieza
def lechuga(m, p, h, abre=.42, tono=(.66, .96, .32), ancho=.46):
    """La lechuga alta de Egipto, que se ata para arriba. abre = cuánto se echa para afuera cada hoja, y ancho, lo que mide."""
    n = 4 if malla.BAJO else 6
    f, u, g = m.r.uniform(0, 6), m.r.uniform(.02, .3), m.r.uniform(.85, 1.15)
    for i in range(n):
        a = f + 2 * math.pi * i / n
        d, lat = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        e, w = d * h * abre + ARRIBA * h * (1 if abre < .9 else .45), h * ancho * (1 if malla.BAJO else .65)
        m.cara([p, p + d * h * abre * .7 + ARRIBA * h * .5 + lat * w, p + e, p + d * h * abre * .7 + ARRIBA * h * .5 - lat * w], [uvr("hoja", u, .13), uvr("hoja", u + .08, .07), uvr("hoja", u + .04, .01), uvr("hoja", u, .07)],
               d + ARRIBA * .6, [por(tono, g * k) for k in (.55, .95, 1.35, .95)], normales=[(ARRIBA + d * .5).normalized()] * 4)


@etnia.cosa(3841)
def huerta(m):
    """El cultivo del juego: la huerta en cuadros, cada uno con su borde de barro para que no se vaya el agua, y la acequia al medio."""
    w, l, nx, ny, ca = .78, .62, 4, 3, .07
    px, py = (w - ca) / nx, l / ny
    m.cara([(-w / 2, -l / 2, .012), (w / 2, -l / 2, .012), (w / 2, l / 2, .012), (-w / 2, l / 2, .012)], [uvr("tierra", *q) for q in ((.01, .33), (.40, .33), (.40, .01), (.01, .01))], ARRIBA, (.62, .56, .50))
    m.cara([(-ca / 2, -l / 2, .020), (ca / 2, -l / 2, .020), (ca / 2, l / 2, .020), (-ca / 2, l / 2, .020)], [uvr("estanque", *q) for q in ((.24, .62), (.31, .62), (.31, .02), (.24, .02))], ARRIBA, (1.2, 1.2, 1.2))

    def borde(a, b, g=.030, h=.032):
        a, b = V((*a, .008)), V((*b, .008))
        d = (b - a).normalized()
        n, L, u = d.cross(ARRIBA), (b - a).length, m.r.uniform(0, 3)
        nu, nv = (1, 2) if malla.BAJO else (max(2, round(L / .09)), 4)
        m.grilla(lambda i, j: (a + d * (L * i / nu) + n * ((.5 - j / nv) * g * 1.5 + .004 * malla.ruido((i * 1.7, u, 1))) + ARRIBA * (math.sin(math.pi * j / nv) * h * (1 + .25 * malla.ruido((i * 1.3, u, 2)))),
                               uvr("azotea", u + L * i / nu, .1 + .06 * j / nv), (.82, .72, .60)), nu, nv, hacia=ARRIBA)
    lx = [-w / 2 + px * k for k in range(nx // 2 + 1)] + [ca / 2 + px * k for k in range(nx // 2 + 1)]
    for x in lx:
        borde((x, -l / 2), (x, l / 2))
    for k in range(ny + 1):
        y = -l / 2 + py * k
        borde((-w / 2, y), (-ca / 2, y))
        borde((ca / 2, y), (w / 2, y))
    for i in range(nx):
        for j in range(ny):
            x0, y0 = -w / 2 + px * i + (ca if i >= nx // 2 else 0), -l / 2 + py * j
            q = (i * 2 + j) % 3
            for a in range(2):
                for b in range(3 if q else 2):
                    p = V((x0 + px * (a + .5) / 2 + m.r.uniform(-.008, .008), y0 + py * (b + .5) / (3 if q else 2) + m.r.uniform(-.008, .008), .012))
                    if q == 0:                       # melones: rastreros y anchos
                        lechuga(m, p, .055, 1.0, (.60, .74, .30))
                    elif q == 1:
                        lechuga(m, p, m.r.uniform(.085, .105))
                    else:                            # cebollas: hojas finas y paradas
                        lechuga(m, p, m.r.uniform(.080, .100), .18, (.56, .80, .42), .22)


@etnia.cosa(3842)
def mastil(m):
    """El palo blanco de la sede, con sus ataduras oscuras y la punta de cobre."""
    h, r = D.MASTIL, .026
    m.bloque((0, 0, .035), (.17, .17, .07), "yeso", .010, .3, tono=E.BLANCO, sin=("z-",))
    m.torno((0, 0, .05), [(r * 1.15, 0), (r, h * .4), (r * .82, h - .12)], 10, "yeso", (1.36, 1.33, 1.26))
    for z in (.34, .40, h * .52, h * .55, h - .50, h - .13):
        m.torno((0, 0, z), [(r * 1.05, 0), (r * 1.30, .010), (r * 1.30, .026), (r * 1.05, .036)], 8, "viga", (.52, .40, .32))
    m.torno((0, 0, h - .08), [(r * .84, 0), (r * 1.05, .02), (r * .80, .06), (.001, .17)], 8, "oro", (1.1, .82, .60))


@etnia.cosa(3843)
def estanque_loto(m):
    """El estanque del jardín, como el que pintaron para Nebamun: borde claro, lotos y una mata de papiro en cada punta."""
    w, l, g, h = .54, .40, .045, .055
    q = [(-w / 2, -l / 2), (w / 2, -l / 2), (w / 2, l / 2), (-w / 2, l / 2)]
    for i in range(4):
        a, b = V((*q[i], 0)), V((*q[(i + 1) % 4], 0))
        d, L = (b - a).normalized(), (b - a).length
        n = 1 if malla.BAJO else 4
        for k in range(n):
            c = a + d * (L * (k + .5) / n) + ARRIBA * (h / 2)
            m.bloque(c, (L / n + (g if n == 1 else (g / 2 if k in (0, 3) else -.004)), g * m.r.uniform(1.0, 1.15), h * m.r.uniform(.94, 1.08)), "yeso", .008, math.atan2(d.y, d.x), tono=por(E.BLANCO, m.r.uniform(.88, 1.0)), sin=("z-",), jit=.003)
    m.cara([(x * .98, y * .98, .030) for x, y in q], [uvr("estanque", *e) for e in ((.02, .41), (.55, .41), (.55, .02), (.02, .02))], ARRIBA, (.95, .92, .86))
    for x, y, azul in ((-.10, .05, 1), (.05, -.08, 0), (.13, .07, 1), (-.02, .11, 0), (.18, -.06, 0)):
        p, t = V((x, y, .030)), ((.80, .95, 1.45) if azul else (1.55, 1.48, 1.40))
        for vuelta, (n, e) in enumerate(((6, .75), (5, .35))[:1 if malla.BAJO else 2]):
            for k in range(n):
                a = 2 * math.pi * k / n + vuelta * .5
                d, lat = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
                m.cara([p + ARRIBA * .010, p + d * .020 + lat * .010 + ARRIBA * .022, p + d * (.040 * e + .010) + ARRIBA * .046, p + d * .020 - lat * .010 + ARRIBA * .022], [uvr("lienzo", *u) for u in ((.1, .1), (.13, .13), (.1, .16), (.07, .13))],
                       ARRIBA + d * .4, t)
    for x, y in ((-.21, .14), (.21, .145)):
        papiro(m, V((x, y, .02)))
    E.vasija(m, (.24, -.27, 0), .15)


@malla.pieza
def papiro(m, c, h=.42, varas=8):
    """Tallos derechos, cada uno con su plumero."""
    for k in range(5 if malla.BAJO else varas):
        a, r = m.r.uniform(0, 6.28), .055 * math.sqrt(m.r.random())
        p = c + V((math.cos(a) * r, math.sin(a) * r, 0))
        q = p + V((math.cos(a) * r * 1.1, math.sin(a) * r * 1.1, h * m.r.uniform(.70, 1.08)))
        m.tubo(p, q, .007, .005, 4, tono=(.58, .74, .34), caps=(False, False))
        n = 5 if malla.BAJO else 9
        for i in range(n):
            b = 2 * math.pi * i / n + a
            d, lat = V((math.cos(b), math.sin(b), 0)), V((-math.sin(b), math.cos(b), 0))
            g = m.r.uniform(.8, 1.2)
            m.cara([q, q + d * .040 + ARRIBA * .040 + lat * .012, q + d * .085 + ARRIBA * .012, q + d * .040 + ARRIBA * .040 - lat * .012], [uvr("hoja", *u) for u in ((.1, .02), (.14, .05), (.1, .12), (.06, .05))],
                   ARRIBA + d * .2, por((.54, .64, .32), g), normales=[(ARRIBA + d * .4).normalized()] * 4)


@etnia.cosa(3844)
def cigonal(m):
    """El shaduf, con que se sube el agua del canal: dos pilares de barro, la pértiga con su bola de barro de un lado y el balde del otro."""
    for s in (-1, 1):
        m.torno((.02, s * .085, 0), [(.052, 0), (.046, .16), (.036, .32), (.030, .40)], 9, "adobe", E.BARRO)
    m.tubo((.02, -.12, .395), (.02, .12, .395), .013, n=6, tono=E.PALO)
    a, b = V((.24, 0, .24)), V((-.30, 0, .66))      # la pértiga, con el contrapeso abajo
    m.tubo(a, b, .016, .009, 7, tono=E.PALO, caps=(True, True))
    m.roca(a + V((.01, 0, -.06)), .062, 1.0, 1.0, reg="piedra")
    for k in range(3 if not malla.BAJO else 1):
        m.torno(a + V((-.012 + .012 * k, 0, -.045)), [(.030, 0), (.034, .012), (.030, .024)], 7, "cuerda", 1.0)
    m.tubo(b, V((-.30, 0, .10)), .006, .006, 4, reg="cuerda", caps=(False, False))
    m.torno((-.30, 0, .035), [(.020, 0), (.042, .028), (.045, .062), (.036, .062), (.030, .03)], 9, "cesta", (1.0, .92, .82))
    # la pileta de donde sale el agua y la acequia que la lleva
    for x, y, u, v in ((-.30, -.085, .20, .035), (-.30, .085, .20, .035), (-.395, 0, .035, .20), (-.205, 0, .035, .20)):
        m.bloque((x, y, .022), (u, v, .044), "adobe", .009, tono=por(E.BARRO, m.r.uniform(.92, 1.06)), sin=("z-",))
    m.cara([(-.385, -.075, .022), (-.215, -.075, .022), (-.215, .075, .022), (-.385, .075, .022)], [uvr("estanque", *q) for q in ((.28, .36), (.42, .36), (.42, .26), (.28, .26))], ARRIBA, (1.15, 1.15, 1.15))
    E.vasija(m, (.12, -.20, 0), .17)
    E.vasija(m, (.24, -.15, 0), .14, "yeso", E.TERRACOTA)
    for x, y in ((.10, .17), (-.16, .16), (-.42, -.12)):
        ob.yuyo(m, (x, y, 0), .07, 5)


@etnia.cosa(3845)
def ladrillar(m):
    """Donde se hacen los ladrillos, como en la tumba de Rejmira: el barro con paja, el molde y las hileras secándose al sol."""
    m.cara([(-.30, -.22, .006), (.30, -.22, .006), (.30, .22, .006), (-.30, .22, .006)], [uvr("azotea", *q) for q in ((1, .46), (1.6, .46), (1.6, .02), (1, .02))], ARRIBA, (.86, .78, .68))
    for i in range(3):
        for j in range(5):
            if (i, j) == (2, 4):
                continue
            q = m.r.uniform(.80, 1.20)
            m.bloque((-.24 + .125 * i + m.r.uniform(-.005, .005), -.17 + .080 * j + m.r.uniform(-.005, .005), .024), (.092, .050, .036), "piedra", .006, m.r.uniform(-.06, .06), tono=por((.92, .72, .52), q), sin=("z-",))
    for k in range(3):                               # los secos, apilados
        for i in range(3 - (k == 2)):
            for j in range(2):
                m.bloque((.17 + .056 * i + .01 * k, .10 + .104 * j, .025 + .040 * k), (.050, .094, .037), "piedra", .005, m.r.uniform(-.05, .05), tono=por((1.10, .92, .70), m.r.uniform(.86, 1.12)), sin=("z-",))
    m.torno((.20, -.10, 0), [(.110, 0), (.095, .035), (.055, .070), (.001, .082)], 11, "azotea", (.60, .48, .38))      # el barro mojado
    for a, b in (((.01, .135, .045), (.115, .135, .045)), ((.01, .195, .045), (.115, .195, .045)), ((.012, .13, .045), (.012, .20, .045)), ((.113, .13, .045), (.113, .20, .045))):
        m.viga(a, b, .012, .045, bisel=.1, tono=E.PALO)
    E.vasija(m, (.30, -.19, 0), .15)
    E.canasto(m, (.06, -.20, 0), .055, "estera")


@etnia.cosa(3851)
def palmera(m):
    """La datilera: tronco de nudos, copa redonda y los racimos anaranjados colgando."""
    h = .98
    pts = [V((.0, 0, 0)), V((.03, .01, h * .34)), V((.045, .015, h * .70)), V((.04, .01, h))]
    n = 6 if malla.BAJO else 10
    for (a, b), (r0, r1) in zip(zip(pts, pts[1:]), ((.050, .038), (.038, .036), (.036, .050))):
        m.tubo(a, b, r0, r1, n, reg="tronco", tono=(1.12, 1.02, .90), caps=(False, False))
    c = pts[-1]
    hojas = 15 if malla.BAJO else 24
    for k in range(hojas):
        a, t = 2.399 * k, k / hojas
        sube = 1.25 - 1.55 * t
        E.penca(m, c + ARRIBA * (.015 - .03 * t), (math.cos(a), math.sin(a), sube), .41 * m.r.uniform(.88, 1.08), por((.46, .54, .26) if t < .84 else (.86, .70, .38), m.r.uniform(.85, 1.12)), .30 + .42 * t)
    for k in range(3 if malla.BAJO else 5):
        a = 2.399 * k + .7
        d = V((math.cos(a), math.sin(a), 0))
        if not malla.BAJO:
            m.tubo(c - ARRIBA * .01, c + d * .085 - ARRIBA * .02, .006, .005, 4, tono=(1.3, .95, .45), caps=(False, False))
        m.torno(c + d * .095 - ARRIBA * .145, [(.008, 0), (.034, .035), (.036, .075), (.010, .125)], 8, "datiles", (1.35, 1.10, .85))


@etnia.cosa(3852)
def sicomoro(m):
    """El árbol de sombra de los patios: tronco corto y grueso, y la copa ancha, baja y oscura."""
    q, pts = V((.015, 0, .24)), []
    m.tubo((0, 0, 0), q, .058, .042, 9, tono=(1.10, .98, .84), segs=2, combado=.010, caps=(False, False))
    for k in range(7):
        a, r = 2.399 * k + .4, .06 + .125 * math.sqrt(k / 6)
        p = q + V((math.cos(a) * r, math.sin(a) * r, .30 - .10 * k / 6))
        m.tubo(q - ARRIBA * .03, p, .024, .010, 6, tono=(1.10, .98, .84), caps=(False, False))
        pts.append((p, .125 + .02 * m.r.random()))
    for c, r in pts:
        g = m.r.uniform(.85, 1.12)
        for z, lo, gi, le, t in [(m.r.uniform(-.55, 1), m.r.uniform(0, 6.28), m.r.uniform(0, 6.28), m.r.uniform(.72, 1.05), m.r.uniform(.78, 1.22)) for _ in range(150)][:20 if malla.BAJO else 150]:
            d = V((math.sqrt(1 - z * z) * math.cos(lo), math.sqrt(1 - z * z) * math.sin(lo), z))
            o = d.orthogonal()
            e = (o * math.cos(gi) + d.cross(o) * math.sin(gi)).normalized()
            s = .062 if malla.BAJO else .024
            f = (d.cross(e) + d * .4).normalized() * s
            p, u = c + V((d.x, d.y, d.z * .75)) * (r * le), m.r.uniform(.02, .40)
            m.cara([p - e * s, p - f, p + e * s, p + f], [uvr("hoja", u + a, b) for a, b in ((0, .07), (.03, .01), (.06, .07), (.03, .13))], d + ARRIBA * .3, por((.34, .48, .22), g * t * (.62 + .30 * (z + 1))),
                   normales=[(d + ARRIBA * .35).normalized()] * 4)


COSAS = {f.__name__: f for f in (huerta, mastil, estanque_loto, cigonal, ladrillar, palmera, sicomoro)}

if __name__ == "__main__":
    import taller  # primero: es el que deja a mano el paquete armado
    import casas_obra
    etnia.sacar_pueblo(D, CASAS, COSAS, ob.bandera(l=1.05, h=.42, reg="insignia", cola=.10), obras=taller.con_casas("egipcia_pueblo", casas_obra, sys.modules[__name__], E, C, O, ob))
