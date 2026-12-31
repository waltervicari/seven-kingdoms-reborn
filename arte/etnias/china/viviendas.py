"""Las casas del pueblo chino y lo que hay alrededor.

La silueta y los colores son los de los doce dibujos del juego (python3 arte/edificios/original.py --etnia china): teja parda y rojiza a rayas, paredes
blancas y columnas rojas. Las chicas, a dos aguas con la cumbrera a lo ancho; las medianas, con el faldón de puntas levantadas, la cumbrera con sus dos
cuernos y las limatesas claras; las altas, con dos techos y la banda blanca del balcón entre medio. El color del reino va donde lo lleva la sede: el
paño de la escalera y los pedestales de los leones; las casas del dibujo no tienen.
De la historia, la China de los Song, hacia el año 1000, salen las demás: la taberna con su armazón de cañas y telas y el techo con el hastial al frente
(los dos, en el rollo de Zhang Zeduan, de hacia 1100), el pórtico volcado adelante (el pabellón Moni, de 1052) y la torre con techo en cruz.
Ni muro redondeado ni puerta de luna: no están en ningún dibujo del juego y son de jardines posteriores.

Una planta chica_, dos media_, tres alta_. Se modelan un 11 % más grandes de lo que quedan (etnia.ESCALA). GPL-3.0-or-later. Parte de 7k-moderno.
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
import partes as S  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, uvr  # noqa: E402
from partes import CREMA, CRUDA, PARDA, PIEDRA, QUEMADA, ROJA, TEJA, puesto  # noqa: E402

BARRO, VERDE = (.30, .135, .065), (.36, .56, .40)            # vasijas: vidriado pardo, y el verde de Longquan


# ---------- una planta: 11 a 14 ----------
def chica_dibujo():
    """La del dibujo: techo largo a dos aguas, la puerta al medio y una ventana a cada lado."""
    m = Malla(6101)
    z, z1 = .06, .60
    S.zocalo(m, .96, .74, z)
    S.cuerpo(m, .82, .58, z, z1, ("vpv", "cv", "ccc", "cc"))
    S.dos_aguas(m, .51, .395, z1 - .035, .99, TEJA, (.40, .29, z1 - .02), sem=1.0)
    S.escalones(m, 0, -.37, z, .26, .08, 1)
    S.tinaja(m, (.41, -.42, 0), .060, .13, BARRO)
    S.tinaja(m, (.30, -.46, 0), .040, .085, BARRO, True)
    C.pie(m, .96, .76)
    return C.cerrar(m, 1.0)


@pieza
def mostrador(m, x0, x1, y, z):
    """La tabla de la tienda, con lo que se vende encima."""
    m.viga((x0, y, z), (x1, y, z), .11, .030, reg="tabla", tono=(1.30, 1.05, .80))
    for x in (x0 + .03, x1 - .03):
        m.viga((x, y, 0), (x, y, z), .08, .026, arriba=V((0, 1, 0)), bisel=0, reg="laca", tono=.8, caps=False)
    for i, (r, h, t) in enumerate(((.032, .06, VERDE), (.026, .075, BARRO), (.034, .045, VERDE), (.028, .07, BARRO))):
        S.tinaja(m, (x0 + .05 + (x1 - x0 - .10) * i / 3, y - .005, z + .015), r, h, t, i % 2 == 1)


@pieza
def armazon(m, w, y, z0, z1, hondo=.10):
    """El armazón de cañas atadas de las tabernas, más alto que el alero, con las telas del reino en ondas."""
    cana = (1.42, 1.18, .74)
    xs = (-w / 2, -w * .18, w * .18, w / 2)
    for k, x in enumerate(xs):
        m.tubo((x, y, 0), (x * .98, y, z1 + (.20 if k in (1, 2) else .04)), .016, .011, 6, tono=cana)
    for z in (z0, (z0 + z1) / 2 + .02, z1):
        m.tubo((-w / 2 - .03, y - .008, z), (w / 2 + .03, y - .008, z), .011, .011, 5, tono=cana)
    for sg in (-1, 1):                                      # el frontis: dos cañas que se juntan arriba
        m.tubo((sg * w * .30, y - .010, z1), (0, y - .010, z1 + .27), .011, .010, 5, tono=cana)
        m.tubo((sg * w / 2, y, z0), (sg * w / 2, y + hondo + .10, z0 + .02), .010, .010, 5, tono=cana)
    m.tubo((-w * .18, y - .008, z1 + .15), (w * .18, y - .008, z1 + .15), .010, .010, 5, tono=cana)


def chica_tienda():
    """La taberna: abierta al frente, con el armazón de cañas, las telas en ondas y la bandera. Lleva el color del reino."""
    m = Malla(6102)
    z, z1, cy = .05, .60, .10
    S.zocalo(m, .94, .72, z, cy=.03)
    S.cuerpo(m, .82, .48, z, z1, ("oho", "ov", "ccc", "cc"), cy=cy)
    with puesto(m, 0, cy):
        S.dos_aguas(m, .50, .345, z1 - .035, .95, PARDA, (.40, .24, z1 - .02), sem=2.0)
    mostrador(m, -.38, -.16, -.20, .24)
    armazon(m, .86, -.40, .56, .84)
    S.guirnalda(m, (-.43, -.415, .84), (.43, -.415, .84), .065, .080, n=3)
    S.guirnalda(m, (-.155, -.420, .99), (.155, -.420, .99), .040, .060, n=1)
    S.pendon(m, (.46, -.44, 0), 1.10, .13, .52, d=(.35, -1, 0))
    m.viga((.20, -.22, .13), (.40, -.22, .13), .09, .024, reg="tabla", tono=(1.2, .95, .72))          # un banco
    for x in (.22, .38):
        m.viga((x, -.22, 0), (x, -.22, .12), .06, .022, arriba=V((0, 1, 0)), bisel=0, tono=CRUDA, caps=False)
    S.tinaja(m, (-.47, .02, 0), .060, .14, BARRO, True)
    S.tinaja(m, (-.46, -.12, 0), .050, .12, BARRO, True)
    C.pie(m, .94, .84, yuyos=10)
    return C.cerrar(m, 2.0)


def chica_ala():
    """En escuadra: el cuerpo a lo ancho y un ala con el hastial al frente. En el rincón, el corral de cañas."""
    m = Malla(6103)
    z, z1, cy, x = .05, .57, .20, .21
    S.zocalo(m, .96, .52, z, cy=cy - .01)
    S.zocalo(m, .52, .42, z, cx=x, cy=-.25)
    S.cuerpo(m, .84, .40, z, z1, ("vpnn", "v", "ccc", "c"), cy=cy)
    S.cuerpo(m, .40, .40, z, z1, ("ch", "cv", "-", "c"), cx=x, cy=-.20)
    with puesto(m, 0, cy):
        S.dos_aguas(m, .51, .30, z1 - .035, .91, TEJA, (.41, .20, z1 - .02), sem=3.0)
    with puesto(m, x, -.13, 0, -90):                        # la cumbrera del ala corre de norte a sur, con su punta de afuera al sur
        S.dos_aguas(m, .375, .29, z1 - .035, .90, TEJA, (.27, .20, z1 - .02), sem=3.5, colas=(False, True))
    ob.cerco(m, [(-.46, -.08), (-.46, -.44), (-.06, -.44)], .17, .13, "zarzo")
    S.canasto(m, (-.28, -.26, 0), .055, .06)
    ob.gallina(m, (-.16, -.30, 0), 60)
    ob.gallina(m, (-.34, -.34, 0), 200, False, True)
    ob.lena(m, (.53, .18, 0), 0, .24, 3, .024)
    C.pie(m, .96, .92, yuyos=12)
    return C.cerrar(m, 3.0)


def chica_quiosco():
    """La casa de té: cuadrada, abierta al sur y al este, con el techo en punta y su bola."""
    m = Malla(6104)
    z, z1, w = .09, .62, .68
    S.zocalo(m, .92, .92, z)
    S.cuerpo(m, w, w, z, z1, ("nnn", "nnn", "vcv", "vcv"), friso=.05)
    for sg in (1, -1):                                      # las dos paredes del fondo, vistas por adentro
        o, d = (V((-w / 2, w / 2 - .012, 0)), V((1, 0, 0))) if sg > 0 else (V((-w / 2 + .012, -w / 2, 0)), V((0, 1, 0)))
        S.placa(m, lambda a, b, c=0.0, o=o, d=d: o + d * a + ARRIBA * b + d.cross(ARRIBA) * c, 0, w, z, z1, "revoque", (1.30, 1.20, 1.05))
    q = [V((a * w / 2, b * w / 2, z1 - .02)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for k in (0, 1):                                        # el piso de tablas
        m.cara([V((a * w / 2, w * (b / 2 - .5 + k / 2), z + .001)) for a, b in ((-1, 0), (1, 0), (1, 1), (-1, 1))], [uvr("tabla", .1 + a, .01 + b * w / 2) for a, b in ((0, 1), (w, 1), (w, 0), (0, 0))], ARRIBA, (1.15, .92, .72))
    m.cara(q, [uvr("tabla", *v) for v in ((.1, .02), (.7, .02), (.7, .4), (.1, .4))], -ARRIBA, (.42, .30, .24))
    S.baranda(m, [(-.11, -w / 2), (-w / 2, -w / 2)], z, .11)
    S.baranda(m, [(.11, -w / 2), (w / 2, -w / 2), (w / 2, w / 2)], z, .11)
    S.en_punta(m, .475, z1 - .035, 1.03, PARDA, sem=4.0)
    m.torno((0, .02, z), [(.03, 0), (.022, .12), (.12, .135), (.12, .155), (.001, .155)], 12, "laca", 1.1)      # la mesa redonda, la tetera y los bancos
    S.tinaja(m, (.0, .02, z + .155), .030, .045, VERDE, True)
    for a in (.4, 2.2, 3.9):
        m.torno((math.cos(a) * .19, .02 + math.sin(a) * .19, z), [(.035, 0), (.045, .035), (.035, .075), (.001, .075)], 8, "loza", VERDE)
    S.escalones(m, 0, -.46, z, .24, .12, 1)
    C.pie(m, .92, .92, (("saco", (.47, -.50, 0), .045),), yuyos=10)
    return C.cerrar(m, 4.0)


# ---------- dos plantas: 21 a 24 ----------
def media_leones():
    """La del dibujo: ancha y simétrica, con los cuernos en la cumbrera. Los leones y el paño de los escalones son los de la sede."""
    m = Malla(6105)
    z, z1, cy = .12, .68, .03
    S.zocalo(m, 1.02, .84, z, cy=cy)
    S.cuerpo(m, .86, .66, z, z1, ("vpv", "vv", "ccc", "vv"), cy=cy, friso=.05)
    with puesto(m, 0, cy):
        S.faldon_y_hastial(m, .482, .405, z1 - .035, .32, .23, .800, 1.13, TEJA, sem=5.0)
    S.escalones(m, 0, cy - .42, z, .30, .15, 2, alfombra=.20)
    for sg in (-1, 1):
        S.leon(m, sg * .27, cy - .50, -sg)
    C.pie(m, 1.02, .90, yuyos=12)
    return C.cerrar(m, 5.0)


def media_porche():
    """El cuerpo atrás y un pórtico adelante, con su hastial mirando al sur y cuatro columnas."""
    m = Malla(6106)
    z, z1, cy = .10, .67, .15
    S.zocalo(m, 1.00, .62, z, cy=cy)
    S.zocalo(m, .58, .42, z, cy=-.31)
    S.cuerpo(m, .86, .46, z, z1, ("vhv", "v", "ccc", "v"), cy=cy, friso=.05)
    with puesto(m, 0, cy):
        S.faldon_y_hastial(m, .485, .315, z1 - .035, .35, .18, .770, 1.06, PARDA, sem=6.0, h=.15)
    for x in (-.20, .20):                                   # el pórtico
        for y in (-.44, -.16):
            m.tubo((x, y, z), (x, y, z1 + .02), .023, .021, 8, reg="laca", tono=1.1, caps=(False, False))
            if not malla.BAJO:
                m.torno((x, y, z), [(.040, 0), (.040, .014), (.026, .030)], 8, "piedra", PIEDRA)
        m.viga((x, -.46, z1 - .005), (x, -.05, z1 - .005), .036, .050, reg="laca", tono=1.0)
    m.viga((-.23, -.44, z1 - .005), (.23, -.44, z1 - .005), .036, .055, reg="laca", tono=1.1)
    with puesto(m, 0, -.20, 0, -90):
        S.dos_aguas(m, .330, .275, z1 - .005, 1.01, TEJA, (.245, .20, z1 + .02), sem=6.5, colas=(False, True), h=.13)
    S.escalones(m, 0, -.52, z, .30, .07, 1)
    S.tinaja(m, (.40, -.30, 0), .075, .15, BARRO)
    S.tinaja(m, (-.38, -.28, 0), .065, .13, VERDE)
    C.pie(m, 1.0, .96, yuyos=12)
    return C.cerrar(m, 6.0)


def media_escalon():
    """Dos alturas: a la derecha, dos pisos; a la izquierda, uno, con su techo más abajo."""
    m = Malla(6107)
    z, z1, z2, x = .07, .56, 1.00, .17
    S.zocalo(m, 1.04, .80, z)
    S.cuerpo(m, .46, .56, z, z1, ("pv", "-", "cc", "c"), cx=-.24)
    S.cuerpo(m, .52, .66, z, z1 + .06, ("vv", "cv", "cc", "c"), cx=x)
    S.cuerpo(m, .52, .66, z1 + .06, z2, ("hh", "hhh", "cc", "vc"), cx=x, riel=.3)
    with puesto(m, -.26, 0):
        S.dos_aguas(m, .28, .375, z1 - .035, .86, PARDA, (.23, .28, z1 - .02), sem=7.0, colas=(True, False), h=.09)
    with puesto(m, x, 0):
        a, b = V((-.33, -.44, z1 + .02)), V((.33, -.44, z1 + .02))      # el alero entre los dos pisos, al sur
        f = S.agua(m, a, b, (-.30, -.33, z1 + .13), (.30, -.33, z1 + .13), TEJA, curva=.10, sem=7.7)
        S.filete(m, [f(0, .02), f(1, .02)], .020)
        S.faldon_y_hastial(m, .340, .410, z2 - .035, .19, .21, 1.12, 1.42, TEJA, sem=7.4, h=.15, punta=.070)
    S.escalones(m, -.35, -.40, z, .22, .08, 1)
    S.canasto(m, (.10, -.47, 0), .060, .07, lleno=(1.2, 1.2, 1.0))
    S.canasto(m, (.25, -.49, 0), .050, .06)
    C.pie(m, 1.04, .84, yuyos=12)
    return C.cerrar(m, 7.0)


# ---------- tres plantas: 31 a 34 ----------
def alta_balcon():
    """La del dibujo: dos techos, y entre medio la banda blanca del balcón, con el paño del reino colgado."""
    m = Malla(6108)
    z, z1, z2 = .13, .67, 1.32
    S.zocalo(m, 1.14, 1.00, z)
    S.cuerpo(m, .98, .80, z, z1, ("vvpvv", "vvv", "cccc", "vvv"), friso=.05)
    S.falda(m, .595, .515, z1 - .035, .44, .345, .820, TEJA, .080, .032, sem=8.0)
    S.balcon(m, .90, .71, .805, .150)
    S.cuerpo(m, .78, .59, .80, z2, ("hvvh", "vvv", "ccc", "vvv"), riel=.36, base=False)
    S.faldon_y_hastial(m, .480, .385, z2 - .035, .31, .21, 1.425, 1.72, TEJA, sem=8.5, h=.19)
    O.colgadura(m, V((0, -.367, .950)), V((1, 0, 0)), .28, .22, vara=False, rota=.04, onda=.008, tono=1.30)
    S.escalones(m, 0, -.50, z, .32, .14, 2, alfombra=.21)
    for sg in (-1, 1):
        S.leon(m, sg * .29, -.57, -sg)
    C.pie(m, 1.14, 1.06, yuyos=12)
    return C.cerrar(m, 8.0)


def alta_torre():
    """La torre: cuadrada, tres pisos que se achican, y arriba el techo en cruz, con un hastial a cada lado."""
    m = Malla(6109)
    z = .10
    S.zocalo(m, .98, .98, z)
    S.cuerpo(m, .78, .78, z, .58, ("vpv", "vvv", "ccc", "vvv"))
    S.falda(m, .505, .505, .545, .31, .31, .690, PARDA, .075, .030, sem=9.0, cierra=True)
    S.cuerpo(m, .60, .60, .67, 1.05, ("vhv", "vhv", "ccc", "vhv"), riel=.30, base=False)
    S.falda(m, .415, .415, 1.015, .24, .24, 1.150, PARDA, .070, .028, sem=9.3, cabios=False, cierra=True)
    S.cuerpo(m, .46, .46, 1.13, 1.47, ("hh", "hh", "cc", "hh"), base=False)
    S.falda(m, .335, .335, 1.435, .20, .20, 1.545, TEJA, .065, .026, sem=9.6, cola=.055, cabios=False)
    for g, s in ((0, 9.7), (90, 9.8)):
        with puesto(m, 0, 0, 0, g):
            S.dos_aguas(m, .265, .180, 1.540, 1.750, TEJA, (.20, .16, 1.51), sem=s, h=.085, sube=.012, punta=.0, curva=.14)
    S.bola(m, (0, 0, 1.795), .036)
    S.escalones(m, 0, -.49, z, .28, .12, 1)
    S.tinaja(m, (.46, -.55, 0), .070, .13, BARRO)
    C.pie(m, .98, 1.0, yuyos=12)
    return C.cerrar(m, 9.0)


CASAS = {f.__name__: f for f in (chica_dibujo, chica_tienda, chica_ala, chica_quiosco, media_leones, media_porche, media_escalon, alta_balcon, alta_torre)}


# ---------- lo de alrededor ----------
@pieza
def seto(m, x0, x1, y, alto=.135, ancho=.15, tono=(1.0, 1.0, 1.0)):
    """Una hilera de té podado a mano: matas redondas que se tocan."""
    n = max(2, round((x1 - x0) / .125))
    for k in range(n):
        c = V((x0 + (x1 - x0) * (k + .5) / n + m.r.uniform(-.008, .008), y + m.r.uniform(-.008, .008), .02))
        q, r, t = m.r.uniform(.88, 1.12), (x1 - x0) / n * .60, por(tono, m.r.uniform(.86, 1.16))
        na, nz = (6, 2) if malla.BAJO else (10, 4)
        u, v, s = m.r.uniform(.02, .60), m.r.uniform(.01, .30), m.r.uniform(0, 50)

        def f(i, j):
            an, e = 2 * math.pi * (i % na) / na, math.pi * .47 * j / nz
            d = V((math.cos(an) * math.cos(e), math.sin(an) * math.cos(e), math.sin(e)))
            g = 1 + .16 * malla.ruido(d, 2.4, s)
            return c + V((d.x * r * g, d.y * ancho / 2 * g, d.z * alto * q * g)), uvr("matas", u + .46 * i / na, v + .20 * (1 - j / nz)), por(t, .62 + .55 * d.z)
        m.grilla(f, na, nz, hacia=lambda p, c=c: V(p) - c)


@etnia.cosa(6201)
def huerta(m):
    """El cultivo: té en terrazas bajas, de 0,8 x 0,65, con el canasto de la cosecha."""
    for k in range(4):
        y = -.225 + .15 * k

        def f(i, j):
            t, q = i / 6, j / 3
            return V((-.37 + .74 * t, y + .13 * (q - .5) + .006 * malla.ruido((t * 5, y * 9, q), 1), .026 * math.sin(math.pi * q) ** .6)), uvr("tierra", .02 + .36 * t, .02 + .3 * q), (1.0, .95, .88)
        m.grilla(f, 6, 3)
        seto(m, -.36, .36 if k else .20, y)
    S.canasto(m, (.30, -.225, .02), .060, .075, lleno=(1.45, 1.40, 1.1))
    ob.cerco(m, [(-.40, -.31), (-.40, .30), (.40, .30)], .13, .17)


@etnia.cosa(6202)
def mastil(m):
    """El palo de la enseña, pintado, sobre un pie de piedra, con su punta de lanza."""
    h = D.MASTIL
    m.bloque((0, 0, .045), (.15, .15, .09), "piedra", .012, tono=PIEDRA, sin=("z-",))
    m.tubo((0, 0, .08), (0, 0, h), .025, .018, 8, reg="laca", tono=(1.1, 1.05, 1.0), segs=3, combado=.005)
    m.torno((0, 0, h - .01), [(.020, 0), (.034, .012), (.022, .028), (.014, .050), (.028, .080), (.018, .13), (.001, .19)], 8, "hierro", 1.6)
    for z in (h - .06, h - .40):
        m.torno((0, 0, z), [(.024, 0), (.028, .008), (.024, .016)], 8, "hierro", 1.4)


@etnia.cosa(6203)
def portal(m):
    """La puerta de las casas con cargo: dos postes que pasan de largo del dintel, con un capuchón negro de loza, y dos hojas bajas de barrotes."""
    a, h = .23, .62
    for sg in (-1, 1):
        m.bloque((sg * a, 0, .04), (.10, .10, .08), "piedra", .012, tono=PIEDRA, sin=("z-",))
        m.tubo((sg * a, 0, .06), (sg * a, 0, h), .026, .023, 8, reg="laca", tono=1.15, caps=(False, False))
        m.torno((sg * a, 0, h - .05), [(.033, 0), (.036, .05), (.024, .085), (.001, .10)], 8, "loza", (.045, .040, .042))
        m.viga((sg * a, .0, .30), (sg * a, .17, .02), .022, .024, reg="laca", tono=.9, caps=False)      # el puntal de atrás
        n = 2 if malla.BAJO else 5
        x0, x1 = sg * .015, sg * (a - .025)
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n
            m.viga((x, 0, .05), (x, 0, .36), .016, .014 if not malla.BAJO else .024, arriba=V((1, 0, 0)), bisel=0, reg="laca", tono=S.mad(m), caps=False)
        for z in (.07, .19, .35):
            m.viga((x0, 0, z), (x1, 0, z), .020, .026, bisel=0, reg="laca", tono=S.mad(m, ROJA, 1.1), caps=False)
    m.viga((-a - .09, 0, .47), (a + .09, 0, .47), .032, .050, reg="laca", tono=1.2)
    m.viga((-a - .02, 0, .395), (a + .02, 0, .395), .026, .030, reg="laca", tono=1.0)


@etnia.cosa(6204)
def carretilla(m):
    """La carretilla china: una rueda grande al medio, que lleva todo el peso, y la carga a los costados."""
    with puesto(m, 0, 0, 0, 24):
        ob.rueda(m, (.0, .06, .135), (1, 0, 0), .130)
        for sg in (-1, 1):
            m.viga((sg * .050, .24, .19), (sg * .115, -.32, .22), .022, .026, tono=CRUDA)
            m.viga((sg * .060, .22, .175), (sg * .185, .20, .175), .020, .020, tono=CRUDA)
            m.viga((sg * .125, .22, .195), (sg * .125, -.10, .200), .13, .016, reg="tabla", tono=(1.3, 1.05, .80))
            m.tubo((sg * .090, -.14, .205), (sg * .105, -.16, .0), .013, .012, 5, tono=CRUDA)
            for y in (.13, -.02):
                ob.saco(m, (sg * .130, y, .20), .062, 1.0)
            m.viga((sg * .034, .19, .20), (sg * .034, .19, .33), .016, .018, bisel=0, tono=CRUDA)
            m.viga((sg * .034, -.07, .20), (sg * .034, -.07, .33), .016, .018, bisel=0, tono=CRUDA)
            m.viga((sg * .034, .22, .32), (sg * .034, -.10, .32), .018, .018, bisel=0, tono=CRUDA)


@etnia.cosa(6205)
def vasijas(m):
    """La hornada recién sacada: tinajas pardas, y en el banco la loza verde."""
    for x, y, r, h, t in ((-.19, .13, .085, .19, BARRO), (-.02, .17, .075, .17, por(BARRO, .85)), (.13, .15, .080, .18, BARRO), (-.24, -.04, .060, .13, por(BARRO, 1.15))):
        S.tinaja(m, (x, y, 0), r, h, t)
    m.viga((-.12, -.12, .125), (.26, -.10, .125), .13, .022, reg="tabla", tono=(1.35, 1.08, .82))
    for x in (-.08, .22):
        m.viga((x, -.11, 0), (x, -.11, .115), .10, .022, arriba=V((0, 1, 0)), bisel=0, tono=CRUDA, caps=False)
    for i, (r, h) in enumerate(((.036, .055), (.026, .105), (.040, .035), (.028, .075))):
        S.tinaja(m, (-.075 + .095 * i, -.115 + .012 * (i % 2), .136), r, h, por(VERDE, 1 + .06 * (i % 2)), boca=(.95, .45, 1.0, .50)[i])
    ob.mecha(m, V((.05, .02, .01)), .10)


@etnia.cosa(6206)
def sauce_lloron(m):
    """Un sauce: tronco corto y torcido y las ramas que caen en cortina."""
    alto = .98
    q = V((.05, .03, alto * .52))
    m.tubo((0, 0, 0), (.0, .02, alto * .28), .050, .038, 8, tono=(.86, .74, .62), caps=(False, False))
    m.tubo((.0, .02, alto * .28), q, .038, .030, 8, tono=(.86, .74, .62), caps=(False, False))
    n = 15 if malla.BAJO else 34
    for k in range(n):
        a = 2.399 * k
        r = .02 + .35 * math.sqrt((k + .5) / n)
        t, s = m.r.uniform(.82, 1.18), 2 if malla.BAJO else 4
        d = V((math.cos(a), math.sin(a), 0))
        alza, cae = alto * (.44 - .30 * (r / .37) ** 2) * m.r.uniform(.92, 1.08), m.r.uniform(.34, .56)
        w, lat, u = (.135 if malla.BAJO else .085), V((-d.y, d.x, 0)), m.r.uniform(0, .5)
        o = q + ARRIBA * alza
        pts = [q + d * r * .25 + ARRIBA * alza * .8, o + d * r * .75, o + d * r - ARRIBA * cae * .40, o + d * (r + .02) - ARRIBA * cae]
        if malla.BAJO:
            pts = [pts[0].lerp(pts[1], .7), pts[2].lerp(pts[1], .3), pts[3]]
        f = len(pts) - 1
        nn = [(d + ARRIBA * (1.4 - 1.2 * i / f)).normalized() for i in range(f + 1)]
        for i in range(f):
            w0, w1 = (w * (.9, 1.0, .85, .25)[j if not malla.BAJO else (0, 1, 3)[j]] for j in (i, i + 1))
            p0, p1 = pts[i], pts[i + 1]
            u0, u1 = u + .5 * i / f, u + .5 * (i + 1) / f
            for sg in (1, -1):
                m.cara([p0 - lat * w0 / 2, p0 + lat * w0 / 2, p1 + lat * w1 / 2, p1 - lat * w1 / 2], [uvr("sauce", *v) for v in ((u0, .02), (u0, .02 + w0), (u1, .02 + w1), (u1, .02))], (d + ARRIBA * .4) * sg,
                       [por((1.05, 1.0, .80), t * (1.10 - .30 * (i + j) / f)) for j in (0, 0, 1, 1)], normales=[nn[i], nn[i], nn[i + 1], nn[i + 1]])


@etnia.cosa(6207)
def duraznero(m):
    """Un duraznero en flor."""
    K.arbol(m, h=.80, copa=(1.25, 1.15, 1.15), tronco=(.52, .42, .38), bolas=6 if malla.BAJO else 8, ancho=.26, hoja_=.060, reg="flor")


COSAS = {f.__name__: f for f in (huerta, mastil, portal, carretilla, vasijas, sauce_lloron, duraznero)}

if __name__ == "__main__":
    import taller  # primero: es el que deja a mano el paquete armado
    import casas_obra
    etnia.sacar_pueblo(D, CASAS, COSAS, S.bandera(), obras=taller.con_casas("china_pueblo", casas_obra, sys.modules[__name__], S, C, ob))
