"""Las casas del pueblo esqueleto y lo que hay alrededor. Es un pueblo de barro entero, para que se vea en el juego desde el primer día: se cambia pieza
por pieza, mirando la hoja del original (python3 arte/edificios/original.py --etnia esqueleto).

Una casa es una función que junta partes, y cada parte (paredes, techo, puerta) es otra, con la malla primero: así salen la obra y las variantes. El nombre
dice el tamaño: chica_ una planta, media_ dos, alta_ tres. Frente al sur (-Y), centro de la base en el origen, y se modela un 11 % más grande de lo que
queda (etnia.ESCALA). De alero a alero, hasta 1,16 x 1,16 (la alta, 1,38). La cara del este se ve tanto como el frente.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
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
from malla import ARRIBA, Malla, V  # noqa: E402

CLARO, PARDO, ROJIZO = (1.30, 1.26, 1.18), (1.06, .98, .88), (1.18, .92, .74)      # tonos: multiplican a la franja, de 0 a 2
JUNCO, JUNCO_VIEJO = (1.45, 1.34, 1.08), (1.12, 1.02, .84)


def vigas_que_asoman(m, w, d, z, n=4):
    """Las puntas de los troncos que sostienen un techo plano."""
    for k in range(n):
        x = -w / 2 + w * (k + .5) / n
        m.tubo((x, -d / 2 - .06, z), (x, -d / 2 + .02, z), .018, .018, 6, tono=m.r.uniform(.8, 1.1), caps=(True, False))


# ---------- una planta ----------
def chica_barro():
    m = Malla(3101)
    w, d, z = .86, .80, .62
    K.paredes(m, w, d, 0, z, "barro", CLARO, sur=[("p", .30, 0, .24, .42)], este=[("v", .32, .26, .13, .14, {"postigos": False})], talud=.03)
    vigas_que_asoman(m, w - .1, d - .02, z - .05)
    K.azotea(m, w - .06, d - .06, z, "barro", CLARO, alto=.09)
    C.pie(m, w, d, (("saco", (-.36, -.50, 0)),))
    return C.cerrar(m, 1.0)


def chica_toldo():
    """La que lleva el color del reino."""
    m = Malla(3102)
    w, d, z = .84, .74, .60
    K.paredes(m, w, d, 0, z, "adobe", PARDO, sur=[("p", .12, 0, .22, .40), ("v", .50, .24, .18, .16, {"postigos": False})], talud=.02)
    K.azotea(m, w - .04, d - .04, z, "adobe", PARDO, alto=.07, puntas=4)
    O.toldo(m, ((-.40, -d / 2 + .01, .56), (.40, -d / 2 + .01, .56)), ((-.42, -d / 2 - .20, .43), (.42, -d / 2 - .20, .43)))
    C.pie(m, w, d, (("cajon", (.34, -.50, 0)),))
    return C.cerrar(m, 2.0)


def chica_choza():
    m = Malla(3103)
    m.torno((0, 0, 0), [(.40, 0), (.41, .20), (.39, .40)], 14, "barro", ROJIZO)
    C.puerta(m, V((-.11, -.41, 0)), V((1, 0, 0)), 0, 0, .22, .36)
    K.cupula(m, (0, 0, .34), .52, .56, "junco", JUNCO, "choza")
    C.pie(m, .8, .8, (("barril", (.44, -.34, 0)),))
    return C.cerrar(m, 3.0)


def chica_junco():
    m = Malla(3104)
    w, d, z, p = .80, .84, .50, .95
    K.paredes(m, w, d, 0, z, "barro", ROJIZO, sur=[("p", .28, 0, .24, .40)], este=[("v", .34, .22, .14, .14)])
    K.hastial_liso(m, w, d, z, p, "barro", ROJIZO)
    K.dos_aguas(m, w, d, z, p, "junco", JUNCO_VIEJO, esp=.07, hund=.04)
    C.pie(m, w, d)
    return C.cerrar(m, 4.0)


# ---------- dos plantas ----------
def media_dos():
    m = Malla(3105)
    w, d, z = .92, .84, .58
    K.paredes(m, w, d, 0, z, "adobe", PARDO, sur=[("p", .16, 0, .24, .42), ("v", .58, .24, .14, .15)], este=[("v", .34, .24, .14, .15)], talud=.02)
    K.azotea(m, w - .04, d - .04, z, "adobe", PARDO, alto=.06)
    K.paredes(m, .62, .56, z, z + .48, "barro", CLARO, sur=[("p", .20, 0, .20, .34)], este=[("v", .20, .16, .13, .14)], cx=-.08, cy=.10)
    K.azotea(m, .60, .54, z + .48, "barro", CLARO, alto=.07, puntas=3, cx=-.08, cy=.10)
    O.colgadura(m, V((.02, -d / 2 - .01, z - .02)), V((1, 0, 0)), .22, .34)
    C.pie(m, w, d, (("lena", (.38, -.50, 0)),))
    return C.cerrar(m, 5.0)


def media_junco():
    m = Malla(3106)
    w, d, z, p = .84, .84, .96, .90
    K.paredes(m, w, d, 0, z, "barro", CLARO, sur=[("p", .30, 0, .24, .42), ("v", .16, .60, .14, .16), ("v", .54, .60, .14, .16)], este=[("v", .34, .58, .15, .16)], talud=.03)
    m.viga((-w / 2, -d / 2 - .012, .50), (w / 2, -d / 2 - .012, .50), .05, .045)
    K.cuatro_aguas(m, w - .05, d - .05, z, p, "junco", JUNCO, esp=.06)
    C.pie(m, w, d)
    return C.cerrar(m, 6.0)


# ---------- tres plantas ----------
def alta_torre():
    m = Malla(3107)
    w, d = 1.02, .94
    K.paredes(m, w, d, 0, .56, "adobe", ROJIZO, sur=[("p", .38, 0, .26, .44)], este=[("v", .24, .24, .14, .15), ("v", .60, .24, .14, .15)], talud=.02)
    K.azotea(m, w - .04, d - .04, .56, "adobe", ROJIZO, alto=.06)
    K.paredes(m, .78, .72, .56, 1.08, "barro", CLARO, sur=[("v", .14, .18, .15, .17), ("v", .48, .18, .15, .17)], este=[("v", .28, .18, .15, .17)], cy=.05, talud=.02)
    K.azotea(m, .74, .68, 1.08, "barro", CLARO, alto=.06, cy=.05)
    K.paredes(m, .48, .44, 1.08, 1.56, "barro", CLARO, sur=[("v", .16, .18, .16, .18)], este=[("v", .14, .18, .15, .17)], cy=.12)
    K.azotea(m, .50, .46, 1.56, "barro", CLARO, alto=.08, puntas=3, cy=.12)
    O.colgadura(m, V((-.11, -.31, 1.04)), V((1, 0, 0)), .22, .40)
    C.pie(m, w, d, (("barril", (.46, -.52, 0)), ("saco", (-.44, -.54, 0))))
    return C.cerrar(m, 7.0)


CASAS = {f.__name__: f for f in (chica_barro, chica_toldo, chica_choza, chica_junco, media_dos, media_junco, alta_torre)}


# ---------- lo de alrededor ----------
@etnia.cosa(3201)
def huerta(m):
    """El cultivo del juego, de 0,8 x 0,65."""
    ob.huerta(m, (0, 0), .70, .54, 0, 4, 5 if malla.BAJO else 7)
    ob.cerco(m, [(-.38, -.30), (-.38, .30), (.38, .30), (.38, -.30)])


@etnia.cosa(3202)
def mastil(m):
    ob.mastil(m, (0, 0, 0), D.MASTIL, .025)


@etnia.cosa(3203)
def pozo(m):
    ob.pozo(m, (0, 0))


@etnia.cosa(3204)
def tinajas(m):
    for x, y, r in ((-.10, .03, .085), (.09, .07, .07), (.03, -.10, .06)):
        m.torno((x, y, 0), [(r * .55, 0), (r, r * .9), (r * .95, r * 1.7), (r * .55, r * 2.3), (r * .70, r * 2.5)], 10, "barro", (1.10, .76, .54))


COSAS = {f.__name__: f for f in (huerta, mastil, pozo, tinajas)}      # las plantas propias van acá también: ver K.palmera y K.cana

if __name__ == "__main__":
    etnia.sacar_pueblo(D, CASAS, COSAS, ob.bandera(l=1.12, h=.45, reg="insignia"))
