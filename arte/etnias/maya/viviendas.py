"""Las casas del pueblo maya y lo que hay alrededor.

La silueta y los colores son los de los doce dibujos del juego (python3 arte/edificios/original.py --etnia maya): casa redonda de palos parados con un
techo de palma hinchado, a vetas claras y casi negras, y el alero grueso y claro; las medianas, con el techo ancho de punta chata, dos orejas pardas y un
boquete oscuro; las altas, con dos techos, uno encima del otro, y la pared de palos en el medio.
De la historia salen las demás: la casa de puntas redondas encalada (la del campo de Yucatán, igual en las figuras de Uxmal), la de punta aguda con su
olla, el granero de varas sobre horcones, las dos casas de una familia sobre una misma terraza y la casa de un señor en lo alto de un basamento escalonado.
Ningún dibujo de casa lleva el color del reino: está donde lo lleva la sede, en las cornisas de las terrazas y en la punta del techo, y en la manta tejida.

Una planta chica_, dos media_, tres alta_. Se modelan un 11 % más grandes de lo que quedan (etnia.ESCALA). GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import casas as C  # noqa: E402
import malla  # noqa: E402
import objetos as ob  # noqa: E402
import partes as Y  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, uvr  # noqa: E402
from partes import CAL, CREMA, DORADA, GRIS, MIEL, PALO, PALO_OSCURO, PIEDRA, SASCAB, VIEJA, frente, puesto  # noqa: E402

ENCALADO = (1.40, 1.36, 1.26)


# ---------- una planta: 11 a 14 ----------
def chica_redonda():
    """La del dibujo: redonda, de palos, con el techo hinchado y la olla en la punta."""
    m = Malla(2301)
    R, h, z1, zr = .37, .09, .68, 1.13
    Y.terraza(m, .485, .485, .485, h, canto=.04, reg="mampo", tono=GRIS, tapa=por(SASCAB, .9), canto_tono=PIEDRA)
    Y.pared(m, R, R, R, h, z1, postes=9)
    Y.puerta(m, 0, -R - .006, h, .20, .42, hoja="der")
    Y.techo_palma(m, .47, .47, .47, .60, zr, tono=CREMA, panza=.46, sem=1.0)
    Y.olla_punta(m, (0, 0, zr))
    m.mancha((0, 0, zr + .05), "hollin", .12, 0, .6)
    Y.olla(m, -.40, -.33, .045)
    Y.lena(m, .49, .06, 4, 3, .20)
    Y.piedras_al_pie(m, .50, .50, .50, 14)
    Y.pie(m, .52, .52, .52)
    return C.cerrar(m, 1.0)


def chica_absidal():
    """La casa del campo de Yucatán: puntas redondas, palos embarrados y encalados, y la cumbrera larga."""
    m = Malla(2302)
    h, z1, zr = .13, .69, 1.17
    Y.terraza(m, .53, .44, .16, h, tono=PIEDRA)
    Y.escalera(m, 0, -.44, h, .28, .10, 2, alfardas=False)
    Y.pared(m, .41, .305, .28, h, z1, "embarro", ENCALADO, sombra=.70)
    Y.puerta(m, 0, -.311, h, .21, .42, cortina="petate")
    Y.techo_palma(m, .475, .385, .34, .63, zr, .20, tono=DORADA, panza=.28, corona=.16, sem=2.0)
    Y.cumbrera(m, -.27, .27, zr - .005, .052)
    m.mancha((.27, 0, zr + .02), "hollin", .13, 0, .6)
    Y.metate(m, .27, -.385, 20, h)
    Y.olla(m, .39, -.35, .046, h)
    Y.pie(m, .57, .48, .16, 10)
    return C.cerrar(m, 2.0)


def chica_telar():
    """La del color del reino: cuadrada, el techo en punta aguda, la cornisa y la punta pintadas, y la sombra de manta donde se teje y se vende."""
    m = Malla(2303)
    h, z1, zr = .15, .68, 1.30
    Y.terraza(m, .50, .50, .06, h, canto=.075, reino=True, tono=PIEDRA)
    with puesto(m, 0, .06):
        Y.pared(m, .345, .335, .09, h, z1, postes=8, libre=((.5, .10),))
        Y.puerta(m, 0, -.341, h, .22, .42)
        Y.techo_palma(m, .455, .445, .15, .60, zr, tono=MIEL, panza=.10, corona=.15, sem=3.0)
        Y.olla_punta(m, (0, 0, zr), reino=True)
    m.mancha((0, .06, zr + .05), "hollin", .12, 0, .5)
    for x in (-.40, .40):
        m.tubo((x, -.49, h - .01), (x, -.49, .47), .017, .014, 7, tono=PALO, segs=2, combado=.004)
    m.tubo((-.44, -.49, .465), (.44, -.49, .465), .012, .012, 6, tono=PALO)
    Y.tela(m, (-.40, -.32, .575), (.40, -.32, .575), (.41, -.525, .462), (-.41, -.525, .462), comba=.035, nu=7)
    Y.canasto(m, -.27, -.43, .060, .07, h)
    Y.olla(m, .30, -.42, .050, h)
    Y.pie(m, .57, .56, .06, 9)
    return C.cerrar(m, 3.0)


@pieza
def jaula(m, A, B, z0, z1):
    """El granero: maíz a la vista entre varas separadas."""
    for (o, d, L) in C.lados(2 * A, 2 * B):
        n = d.cross(ARRIBA)
        q = [o + d * a + ARRIBA * b for a, b in ((0, z0), (L, z0), (L, z1), (0, z1))]
        u = m.r.uniform(.01, max(.011, .85 - L))
        m.cara(q, [uvr("mazorcas", u + a, b) for a, b in ((0, .48), (L, .48), (L, .02), (0, .02))], n, [(1.25, 1.18, 1.05)] * 2 + [(.55, .50, .45)] * 2)
        k = round(L / (.15 if malla.BAJO else .075))
        for i in range(k + 1):
            p = o + d * (L * i / k) + n * .010
            m.tubo(p + ARRIBA * (z0 - .03), p + ARRIBA * z1, .0135, .012, 5, tono=por(PALO, m.r.uniform(.75, 1.2)), caps=(False, False))
        for z in (z0 + .02, (z0 + z1) / 2 - .02):
            m.tubo(o - d * .03 + n * .026 + ARRIBA * z, o + d * (L + .03) + n * .026 + ARRIBA * z, .015, .013, 6, tono=por(PALO, .9))


def chica_troje():
    """El granero de la familia: una jaula de varas llena de mazorcas, sobre horcones, para que no suban la humedad ni los ratones."""
    m = Malla(2304)
    z0, z1, zr = .30, .70, 1.17
    for x in (-.31, 0, .31):
        for y in (-.22, .22):
            m.tubo((x, y, 0), (x + m.r.uniform(-.01, .01), y, z0 + .02), .034, .030, 8, tono=por(PALO_OSCURO, 1.2), segs=2, combado=.005)
            m.torno((x, y, z0 - .085), [(.036, 0), (.064, .010), (.060, .024), (.034, .030)], 9, "piedra", (.86, .84, .80))
    for y in (-.22, .22):
        m.tubo((-.40, y, z0 - .025), (.40, y, z0 - .025), .024, .024, 7, tono=PALO)
    m.bloque((0, 0, z0 - .006), (.76, .56, .030), "tabla", .004, tono=(.60, .50, .42))
    jaula(m, .335, .235, z0 + .01, z1)
    m.cara([(x * .30, y * .20, .012) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("tierra", *q) for q in ((.02, .02), (.4, .02), (.4, .30), (.02, .30))], ARRIBA, (.50, .45, .40))
    Y.techo_palma(m, .455, .365, .08, .625, zr, .20, tono=VIEJA, panza=.12, oscuras=.16, corona=.12, sem=4.0)
    Y.cumbrera(m, -.25, .25, zr - .010, .048, cruces=4)
    a, b = V((.05, -.47, 0)), V((.02, -.262, z0 + .06))          # la escalera: un tronco con muescas
    m.viga(a, b, .075, .042, arriba=(0, -1, .5), tono=por(PALO, 1.15), bisel=.25)
    for i in range(4):
        m.bloque(a.lerp(b, (i + .7) / 4.4) + V((0, -.022, .012)), (.080, .030, .016), "viga", 0, tono=1.35)
    Y.canasto(m, -.26, -.42, .070, .085)
    Y.canasto(m, -.38, -.30, .052, .065)
    Y.olla(m, .33, -.40, .048)
    Y.pie(m, .42, .32, .05, 12)
    return C.cerrar(m, 4.0)


# ---------- dos plantas: 21 a 24 ----------
def media_orejas():
    """La del dibujo: ancha y redonda, la punta chata con sus dos orejas, el boquete del humo y el pie de piedra alto."""
    m = Malla(2305)
    R, h, z1, zr = .40, .20, .80, 1.29
    Y.terraza(m, .54, .54, .54, h, talud=.03, canto=.05, reg="mampo", tono=por(GRIS, 1.1), tapa=SASCAB, canto_tono=PIEDRA)
    Y.escalera(m, 0, -.51, h, .24, .09, 2, alfardas=False)
    Y.pared(m, R, R, R, h, z1, postes=11)
    Y.puerta(m, 0, -R - .006, h, .22, .42, hoja="izq")
    t = Y.techo_palma(m, .485, .485, .485, .735, zr, .13, tono=por(CREMA, (1.05, .98, .86)), panza=.62, corona=.34, vetas=.19, sem=5.0)
    Y.cumbrera(m, -.17, .17, zr + .005, .062, tono=(.62, .56, .34), cruces=3)
    for s in (-1, 1):
        Y.oreja(m, (s * .175, 0, zr - .005), (s * .50, -.05, 1), .21, .072)
    Y.boquete(m, t, frente(t.L, .26), .60, .20)
    p, _ = t.sobre(frente(t.L, .26), .55, .10)
    m.mancha(p, "hollin", .15, 0, .8)
    Y.olla(m, -.40, -.30, .055, h)
    Y.piedras_al_pie(m, .56, .56, .56, 15)
    Y.pie(m, .58, .58, .58)
    return C.cerrar(m, 5.0)


def media_solar():
    """El solar de una familia: la casa grande y la cocina abierta sobre la misma terraza, que lleva la cornisa pintada."""
    m = Malla(2306)
    h, z1, zr = .21, .82, 1.36
    Y.terraza(m, .54, .54, .06, h, canto=.080, reino=True, tono=PIEDRA, sueltas=12)
    Y.escalera(m, .18, -.53, h, .24, .10, 3, alfardas=False)
    with puesto(m, .0, .155):
        Y.pared(m, .395, .265, .25, h, z1, "embarro", ENCALADO, sombra=.70)
        Y.puerta(m, .14, -.271, h, .21, .44, cortina="manta")
        Y.techo_palma(m, .478, .345, .32, .75, zr, .20, tono=DORADA, panza=.26, corona=.14, sem=6.0)
        Y.cumbrera(m, -.27, .27, zr - .005, .056, reino=True, cruces=6)
    with puesto(m, -.29, -.265):                          # la cocina: horcones, media pared de varas y el fogón de tres piedras
        Y.pared(m, .175, .175, .175, h, .56, postes=6, sin=((.46, .84),), libre=())
        for k in range(3):
            m.roca(V((.02 + .05 * math.cos(2.1 * k), -.02 + .05 * math.sin(2.1 * k), h + .015)), .028, .8, .55)
        Y.olla(m, .02, -.02, .040, h + .025, tono=Y.HUMO)
        Y.techo_palma(m, .225, .225, .225, .52, .86, tono=VIEJA, panza=.30, vetas=.15, corona=.2, esp=.055, pisos=3, sem=6.5)
        Y.olla_punta(m, (0, 0, .86), .046)
        m.mancha((0, 0, .90), "hollin", .13, 0, .85)
    Y.metate(m, .36, -.32, -30, h)
    Y.olla(m, .45, -.44, .050, h)
    Y.pie(m, .58, .58, .06, 9)
    return C.cerrar(m, 6.0)


def media_linterna():
    """La casa del consejo: larga, de piedra encalada y tres puertas, y el techo en dos pisos, con el de arriba levantado para que salga el humo."""
    m = Malla(2307)
    h, z1 = .17, .78
    Y.terraza(m, .54, .50, .05, h, tono=PIEDRA)
    Y.escalera(m, 0, -.49, h, .34, .11, 2, alfardas=False)
    Y.pared(m, .43, .355, .03, h, z1, "embarro", por(ENCALADO, (1.04, 1.02, .98)), sombra=.72)
    for x in (-.27, 0, .27):
        Y.puerta(m, x, -.361, h, .160, .40, tono=(.86, .66, .50), cortina="petate" if x < 0 else None)
    Y.puerta(m, .436, .0, h, .17, .40, 90, tono=(.86, .66, .50))
    Y.techo_palma(m, .485, .42, .10, .72, 1.10, .14, tono=CREMA, panza=.16, corona=0, pisos=3, hasta=.36, sem=7.0)
    Y.pared(m, .235, .135, .03, .92, 1.12, tono=(.80, .70, .60), sombra=.4)
    Y.techo_palma(m, .335, .225, .08, 1.075, 1.40, .19, tono=MIEL, panza=.10, vetas=.15, corona=.16, pisos=3, esp=.060, sem=7.4)
    Y.cumbrera(m, -.235, .235, 1.395, .048, cruces=4)
    m.mancha((.30, 0, 1.10), "hollin", .15, 0, .8)
    Y.olla(m, -.46, -.42, .055, h)
    Y.olla(m, .46, -.43, .046, h)
    Y.pie(m, .58, .54, .05, 11)
    return C.cerrar(m, 7.0)


# ---------- tres plantas: 31 a 34 ----------
def alta_dos_techos():
    """La del dibujo: el techo de abajo, una pared de palos con su ventana, y arriba otro techo con las orejas."""
    m = Malla(2308)
    h, z1, zr = .25, .80, 1.78
    Y.terraza(m, .615, .615, .615, h, talud=.03, canto=.05, reg="mampo", tono=por(GRIS, 1.1), tapa=SASCAB, canto_tono=PIEDRA)
    Y.escalera(m, 0, -.585, h, .26, .08, 3, alfardas=False)
    Y.pared(m, .495, .495, .495, h, z1, postes=13)
    Y.puerta(m, 0, -.501, h, .23, .42, hoja="der")
    Y.techo_palma(m, .595, .595, .595, .745, 1.12, tono=por(CREMA, (1.05, .98, .86)), panza=.45, corona=0, hasta=.50, vetas=.19, pisos=3, flecos=.75, sem=8.0)
    Y.pared(m, .355, .355, .355, .92, 1.36, tono=por(Y.PALOS, 1.05), sombra=.62, postes=9, libre=((.5, .10),))
    Y.puerta(m, 0, -.361, .985, .24, .24, tono=(1.15, .98, .80))
    t = Y.techo_palma(m, .46, .46, .46, 1.285, zr, .11, tono=por(DORADA, .96), panza=.56, corona=.32, flecos=.75, sem=8.5)
    Y.cumbrera(m, -.15, .15, zr + .005, .058, tono=(.62, .56, .34), cruces=3)
    for s in (-1, 1):
        Y.oreja(m, (s * .155, 0, zr - .005), (s * .50, -.05, 1), .20, .068)
    Y.boquete(m, t, frente(t.L, .22), .60, .18)
    p, _ = t.sobre(frente(t.L, .22), .55, .10)
    m.mancha(p, "hollin", .15, 0, .8)
    Y.olla(m, -.46, -.36, .058, h)
    Y.piedras_al_pie(m, .635, .635, .635, 17)
    Y.pie(m, .65, .65, .65)
    return C.cerrar(m, 8.0)


def alta_basamento():
    """La casa del señor, en lo alto de un basamento de tres terrazas con la escalera al medio, como la sede: las tres cornisas y la punta, del color del reino."""
    m = Malla(2309)
    z = 0.0
    for k, (A, B, h, cy) in enumerate(((.62, .60, .22, .04), (.525, .475, .21, .01), (.43, .365, .20, -.01))):
        Y.terraza(m, A, B, .05, h, z, talud=.045, canto=.085, reino=True, tono=PIEDRA, sueltas=9 - 2 * k, cy=cy)
        z += h
    Y.escalera(m, 0, -.375, z, .24, .315, 9)
    with puesto(m, 0, .0):
        Y.pared(m, .325, .265, .03, z, 1.19, "embarro", por(ENCALADO, 1.04), sombra=.74)
        Y.puerta(m, 0, -.271, z, .20, .41, tono=(.86, .66, .50), cortina="manta")
        Y.puerta(m, .331, .0, z, .17, .39, 90, tono=(.86, .66, .50))
        Y.techo_palma(m, .405, .345, .12, 1.125, 1.76, .10, tono=MIEL, panza=.12, corona=.12, sem=9.0)
        Y.cumbrera(m, -.16, .16, 1.755, .058, reino=True, cruces=6)
        m.mancha((.14, 0, 1.78), "hollin", .12, 0, .5)
    for s in (-1, 1):
        Y.olla(m, s * .36, -.315, .042, z)
        Y.olla(m, s * .55, -.50, .060, .22)
    Y.pie(m, .66, .64, .05, 11, cy=.04)
    return C.cerrar(m, 9.0)


CASAS = {f.__name__: f for f in (chica_redonda, chica_absidal, chica_telar, chica_troje, media_orejas, media_solar, media_linterna, alta_dos_techos, alta_basamento)}


# ---------- lo de alrededor ----------
@pieza
def maiz(m, p, h):
    """Una mata de maíz: la caña, las hojas que caen y la mazorca. El tono es de maíz hecho, entre verde y dorado."""
    p = V(p)
    q = p + V((m.r.uniform(-.02, .02), m.r.uniform(-.02, .02), h))
    m.tubo(p, q, .009, .006, 5, tono=(.80, .86, .42), caps=(False, False))
    a0 = m.r.uniform(0, 6.28)
    for k in range(5 if malla.BAJO else 6):
        t, a = (.18 + .72 * k / 5 if not malla.BAJO else .22 + .18 * k), a0 + math.pi * k + m.r.uniform(-.5, .5)
        o = p.lerp(q, t)
        d, lat = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        l, w, g = h * m.r.uniform(.36, .52), .013 if not malla.BAJO else .026, m.r.uniform(.70, 1.15)
        e, f = o + d * l * .45 + ARRIBA * l * .32, o + d * l + ARRIBA * l * m.r.uniform(-.25, .05)
        u, nn = m.r.uniform(.02, .3), (ARRIBA + d * .3).normalized()
        c = por((1.15, 1.08, .42), g)
        for s in (1, -1):
            m.cara([o, e + lat * w, f, e - lat * w], [uvr("hoja", u, .05), uvr("hoja", u + .08, .10), uvr("hoja", u + .16, .05), uvr("hoja", u + .08, .01)], ARRIBA * s, [por(c, .7), c, por(c, 1.2), c], normales=[nn] * 4)
    if m.r.random() < .7:
        o = p.lerp(q, .50)
        d = V((math.cos(a0 + 1), math.sin(a0 + 1), 0))
        m.tubo(o, o + d * .028 + ARRIBA * .070, .011, .006, 5, reg="arcilla", tono=(1.7, 1.35, .45))
    for k in range(2 if malla.BAJO else 4):                    # la espiga
        a = a0 + 1.6 * k
        f = q + V((math.cos(a) * .028, math.sin(a) * .028, .055))
        for s in (1, -1):
            lat = V((-math.sin(a), math.cos(a), 0)) * .006
            m.cara([q - lat, q + lat, f], [uvr("palma", .1, .5), uvr("palma", .12, .5), uvr("palma", .11, .6)], V((math.cos(a), math.sin(a), .4)) * s, (1.35, 1.10, .62))


@pieza
def calabaza(m, p, r):
    """Hojas grandes que se arrastran y el fruto."""
    p = V(p)
    for k in range(3 if malla.BAJO else 6):
        a = 2.4 * k + m.r.uniform(-.4, .4)
        d, lat, l = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0)), r * m.r.uniform(.9, 1.3) * (1.25 if malla.BAJO else 1)
        o, u = p + d * r * .3 + ARRIBA * .018, m.r.uniform(.02, .3)
        m.cara([o, o + d * l * .5 + lat * l * .48 + ARRIBA * .020, o + d * l + ARRIBA * .008, o + d * l * .5 - lat * l * .48 + ARRIBA * .016], [uvr("hoja", u + a_, b_) for a_, b_ in ((0, .07), (.05, .13), (.10, .07), (.05, .01))], ARRIBA, por((.44, .62, .30), m.r.uniform(.75, 1.2)))
    if m.r.random() < .65:
        c = p + V((m.r.uniform(-.03, .03), m.r.uniform(-.03, .03), .010))
        m.torno(c, [(.012, 0), (.028, .012), (.030, .026), (.018, .040), (.004, .042)], 9, "arcilla", (1.45, .98, .42))


@etnia.cosa(2331)
def huerta(m):
    """La milpa: maíz en montones, frijol que le trepa y calabaza entre las matas, y su albarrada de piedra suelta."""
    m.cara([V((x * .37, y * .29, .006)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("tierra", *q) for q in ((.02, .02), (.40, .02), (.40, .33), (.02, .33))], ARRIBA, (.95, .88, .80))
    for i in range(5):
        for j in range(4):
            p = V((-.29 + .145 * i + (.035 if j % 2 else -.035) + m.r.uniform(-.012, .012), -.215 + .145 * j + m.r.uniform(-.012, .012), .0))
            m.torno(p, [(.062, .0), (.020, .032)] if malla.BAJO else [(.060, .0), (.048, .020), (.018, .032), (.001, .033)], 7, "tierra", m.r.uniform(.95, 1.2))
            if (i * 3 + j * 5) % 4 == 3:
                calabaza(m, p + ARRIBA * .02, .070)
            else:
                for e in range(2):                             # de lejos, una mata por montón
                    q, h = p + V((.018 * (1 - 2 * e), m.r.uniform(-.012, .012), .022)), m.r.uniform(.28, .37)
                    if malla.BAJO and e:
                        m.r.random()
                    else:
                        maiz(m, q, h)
    pts = [(-.12, -.325), (-.40, -.325), (-.41, .32), (.40, .325), (.405, -.32), (.10, -.325)]
    for a, b in zip(pts, pts[1:]):
        a, b = V((*a, 0)), V((*b, 0))
        L, x = (b - a).length, 0.0
        while x < L:
            w, encima = m.r.uniform(.075, .110) * (1.35 if malla.BAJO else 1), m.r.random() < .55
            m.roca(a.lerp(b, min(1, (x + w / 2) / L)) + ARRIBA * .012, w * .56, .72, m.r.uniform(.82, 1.12))
            if encima and not malla.BAJO:
                m.roca(a.lerp(b, min(1, (x + w * .9) / L)) + ARRIBA * .058, w * .46, .66, m.r.uniform(.86, 1.16))
            x += w


@etnia.cosa(2332)
def mastil(m):
    """El asta, clavada en un altar redondo y con un penacho de plumas verdes en la punta."""
    h = D.MASTIL
    m.torno((0, 0, 0), [(.095, 0), (.100, .045), (.085, .055), (.001, .056)], 12, "revoque", (1.0, .95, .86))
    m.tubo((0, 0, .02), (0, 0, h), .025, .018, 8, tono=(1.10, .84, .62), segs=3, combado=.006)
    for z in (h - .05, h - .24, h - .44):
        m.torno((0, 0, z), [(.022, -.012), (.029, 0), (.022, .012)], 8, "cuerda", (.90, .72, .48))
    m.torno((0, 0, h - .02), [(.020, 0), (.040, .018), (.036, .042), (.014, .056)], 9, "arcilla", (.80, .55, .42))
    k = 6 if malla.BAJO else 11
    for i in range(k):
        a = 2 * math.pi * i / k
        d, lat = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        o = V((0, 0, h + .02))
        e, f = o + d * .045 + ARRIBA * .095, o + d * m.r.uniform(.10, .13) + ARRIBA * m.r.uniform(.14, .19)
        w, u = .016 if not malla.BAJO else .024, m.r.uniform(.02, .3)
        for s in (1, -1):
            m.cara([o, e + lat * w, f, e - lat * w], [uvr("hoja", u, .05), uvr("hoja", u + .08, .10), uvr("hoja", u + .16, .05), uvr("hoja", u + .08, .01)], (d - ARRIBA * .3) * s, por((.16, .78, .42), m.r.uniform(.75, 1.25)), normales=[(d + ARRIBA * .4).normalized()] * 4)


@etnia.cosa(2333)
def chultun(m):
    """La cisterna: una plaza redonda y encalada que junta la lluvia, el brocal de una sola piedra con su tapa corrida, y los cántaros."""
    n = 12 if malla.BAJO else 20
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p, q = (V((math.cos(x) * .235, math.sin(x) * .235, .036)) for x in (a, b))
        c = V((0, 0, .012))
        m.cara([c, p, q], [uvr("revoque", .5 + x.x, .24 + x.y) for x in (c, p, q)], ARRIBA, (1.30, 1.25, 1.12))
        m.cara([p, q, V((q.x * 1.07, q.y * 1.07, 0)), V((p.x * 1.07, p.y * 1.07, 0))], [uvr("mampo", i * .12, .1), uvr("mampo", i * .12 + .12, .1), uvr("mampo", i * .12 + .12, .15), uvr("mampo", i * .12, .15)], p, (1.2, 1.15, 1.05))
    m.torno((0, 0, .01), [(.105, 0), (.110, .075), (.100, .090), (.062, .090), (.058, .02)], 14, "revoque", (.86, .80, .70))
    m.cara([(math.cos(.7854 * i) * .060, math.sin(.7854 * i) * .060, .060) for i in range(8)], [uvr("hueco", .1 + .02 * math.cos(.7854 * i), .05 + .02 * math.sin(.7854 * i)) for i in range(8)], ARRIBA, (.8, .8, .8))
    G = malla.Matrix.Rotation(.42, 3, "Y")
    m.torno((.125, .02, .055), [(.001, 0), (.078, .0), (.080, .020), (.001, .022)], 12, "revoque", (.80, .75, .66), giro=G)
    m.tubo((-.02, -.10, .10), (-.10, -.21, .045), .006, .006, 4, reg="cuerda", caps=(False, False))
    Y.olla(m, -.15, -.17, .066, .02)
    Y.olla(m, -.235, -.06, .052, .02)
    Y.olla(m, .10, -.205, .058, .02, tono=(.72, .56, .46))
    for x, y in ((.24, .13), (-.20, .20), (.05, .27)):
        ob.yuyo(m, (x, y, 0), .07, 5)


@etnia.cosa(2334)
def colmenar(m):
    """Las colmenas de la abeja sin aguijón: troncos huecos tapados con un disco de piedra, apilados en caballete bajo un techito de palma."""
    for x in (-.21, .21):
        for sg in (-1, 1):
            m.tubo((x, sg * .17, 0), (x, -sg * .015, .50), .017, .013, 6, tono=PALO, caps=(False, False))
    n = 0
    for z, ys in ((.075, (-.105, -.035, .035, .105)), (.145, (-.070, 0, .070)), (.215, (-.035, .035))):
        for y in ys:
            r, t = m.r.uniform(.031, .035), m.r.uniform(1.15, 1.6)
            e = m.r.uniform(-.012, .012)
            m.tubo((-.175 + e, y, z), (.175 + e, y, z), r, r, 9, tono=(t, t * .82, t * .66), caps=(False, False))
            for sg in (-1, 1):
                m.torno((e + sg * .172, y, z), [(.001, .012), (r * .82, .012), (r * .86, 0)], 9, "piedra", (1.0, .95, .86), giro=malla.Matrix.Rotation(sg * math.pi / 2, 3, "Y"))
            n += 1
    for y in (-.15, .15):
        m.tubo((-.20, y, .035), (.20, y, .035), .016, .016, 6, tono=PALO)
    Y.techo_palma(m, .265, .135, .03, .425, .56, .22, tono=VIEJA, panza=.10, relieve=.014, vetas=.12, corona=0, pisos=2, esp=.045, oscuras=.2, sem=3.3)
    Y.cumbrera(m, -.26, .26, .545, .044, cruces=4)
    Y.olla(m, .10, -.245, .042)
    ob.yuyo(m, (-.27, .05, 0), .07, 5)


@etnia.cosa(2335)
def estela(m):
    """La estela con sus glifos y, adelante, el altar redondo con una ofrenda."""
    w, g, h = .185, .075, .54
    m.bloque((0, .07, .020), (.36, .24, .040), "sillar", .010, tono=(1.10, 1.05, .95), sin=("z-",))
    with puesto(m, 0, .09, .035, -4):
        q = [(-w / 2, 0), (w / 2, 0), (w / 2 * 1.04, h * .86), (w / 2 * .62, h), (-w / 2 * .72, h * .985), (-w / 2 * 1.02, h * .84)]
        lx, lz = Y.ancho_reg("glifos") - .02, Y.alto_reg("glifos") - .02
        for y, sg in ((-g / 2, -1), (g / 2, 1)):
            m.cara([(x, y, z) for x, z in q], [uvr("glifos", .01 + (x / w + .52) * lx * .96, .01 + (1 - z / h) * lz) for x, z in q], (0, sg, 0), (1.12, 1.06, .96))
        for (xa, za), (xb, zb) in zip(q, q[1:] + q[:1]):
            m.cara([(xa, -g / 2, za), (xb, -g / 2, zb), (xb, g / 2, zb), (xa, g / 2, za)], [uvr("piedra", .3 + p, t) for p, t in ((0, .02), (.12, .02), (.12, .10), (0, .10))], ((xa + xb), 0, (za + zb) - h), (.92, .88, .80))
    m.torno((0, -.145, 0), [(.105, 0), (.112, .055), (.100, .072), (.001, .073)], 14, "sillar", (1.02, .98, .88))
    m.torno((0, -.145, .072), [(.024, 0), (.050, .018), (.054, .026), (.040, .022), (.001, .016)], 10, "arcilla", (.66, .52, .44))
    m.mancha((0, -.145, .12), "hollin", .06, 0, .5)
    for x, y in ((-.17, -.10), (.19, .02), (-.16, .20)):
        ob.yuyo(m, (x, y, 0), .07, 5)


@etnia.cosa(2341)
def guano(m):
    """La palma de los techos: tronco flaco y hojas en abanico, plegadas."""
    h = .80
    c = V((.03, .02, h))
    m.tubo((0, 0, 0), c * .55 + V((.004, 0, 0)), .036, .028, 8, tono=(.98, .88, .76), caps=(False, False))
    m.tubo(c * .55 + V((.004, 0, 0)), c, .028, .032, 8, tono=(.98, .88, .76), caps=(False, False))
    n, k = (13, 4) if malla.BAJO else (19, 9)
    for i in range(n):
        a = 2.399 * i
        sube = 1.25 - 2.05 * i / n
        d = V((math.cos(a), math.sin(a), sube)).normalized()
        q = c + d * m.r.uniform(.10, .17)
        m.tubo(c, q, .007, .005, 4, tono=(.66, .82, .36), caps=(False, False))
        lat = d.cross(ARRIBA).normalized()
        nn = lat.cross(d).normalized()
        R, t = m.r.uniform(.20, .25), por((.34, .46, .22), m.r.uniform(.60, 1.25) * (.62 if i > n * .8 else 1))
        t = por(t, (1.7, 1.15, .9)) if i > n * .86 else t
        for j in range(k):
            b0, b1 = (math.radians(-104 + 208 * e / k) for e in (j, j + 1))
            bm = (b0 + b1) / 2
            f = lambda b, r, e=0.0: q + (d * math.cos(b) + lat * math.sin(b)) * r + nn * e - ARRIBA * (.55 * r * r / R * (1 + .5 * abs(math.sin(b))))
            u = .02 + .3 * j / k
            pts = [q, f(b0, R * .60), f(bm, R * m.r.uniform(.92, 1.08), .012), f(b1, R * .60)]
            for s in (1, -1):
                m.cara(pts, [uvr("hoja", u, .07), uvr("hoja", u + .05, .02), uvr("hoja", u + .10, .07), uvr("hoja", u + .05, .12)], nn * s, [por(t, .60), t, por(t, 1.25), por(t, .82)], normales=[(nn + ARRIBA * .5).normalized()] * 4)


@etnia.cosa(2342)
def ramon(m):
    """El ramón, el árbol que se dejaba crecer al lado de las casas: copa redonda, apretada y oscura."""
    q, corazon = V((.03, -.02, .40)), V((.03, -.02, .58))
    m.tubo((0, 0, 0), q, .044, .030, 8, tono=(.90, .84, .76), segs=2, combado=.010, caps=(False, False))
    for k in range(3):
        a = 2.1 * k + .5
        m.tubo(q - ARRIBA * .06, q + V((math.cos(a) * .12, math.sin(a) * .12, .12)), .020, .010, 5, tono=(.90, .84, .76), caps=(False, False))
    m.torno(corazon - ARRIBA * .13, [(.06, 0), (.15, .06), (.165, .14), (.11, .23), (.01, .27)], 11, "hoja", (.16, .24, .10))
    n = 420
    azar = [[m.r.random() for _ in range(5)] for _ in range(n)]
    for k in range(0, n, 4 if malla.BAJO else 1):
        z = 1 - 1.72 * (k + azar[k][0]) / n
        a, c = 2.399 * k + azar[k][1], math.sqrt(max(0, 1 - z * z))
        d = V((math.cos(a) * c, math.sin(a) * c, z))
        bulto = 1 + .52 * malla.ruido(d, 1.9, 4) + .16 * malla.ruido(d, 4.2, 6)      # la copa, a manchones
        o = corazon + V((d.x * .275, d.y * .255, d.z * .215)) * (bulto * (.86 + .22 * azar[k][2]))
        e = (d.orthogonal() * math.cos(azar[k][3] * 6.28) + d.cross(d.orthogonal()) * math.sin(azar[k][3] * 6.28)).normalized()
        l = .060 if malla.BAJO else .034
        f, u = (d.cross(e) + d * .4).normalized() * l * .62, .02 + .3 * azar[k][4]
        t = por((.34, .50, .20), (.55 + .30 * (z + .72) / 1.72 + .45 * azar[k][4]) * (.80 + .8 * (bulto - .95)))
        m.cara([o - e * l, o - f, o + e * l, o + f], [uvr("hoja", u + x, y) for x, y in ((0, .07), (.04, .01), (.08, .07), (.04, .13))], d, t, normales=[(d + ARRIBA * .3).normalized()] * 4)


COSAS = {f.__name__: f for f in (huerta, mastil, chultun, colmenar, estela, guano, ramon)}

if __name__ == "__main__":
    import taller  # primero: es el que deja a mano el paquete armado
    import casas_obra
    etnia.sacar_pueblo(D, CASAS, COSAS, ob.bandera(l=1.10, h=.44, reg="insignia", cola=.0), obras=taller.con_casas("maya_pueblo", casas_obra, sys.modules[__name__], Y, C, ob))
