"""Las casas del pueblo zulú y lo que hay alrededor.

En los dibujos del juego (ZU-1-1 a ZU-3-4) son tres cúpulas de paja crema, con las hiladas y las costillas bien marcadas y la punta negra de hollín: la chica,
sola; la mediana, más ancha, con un faldón de cañas casi blancas al pie; la grande, de dos cuerpos, con otra vuelta de cañas entre los dos. Ninguna lleva el
color del reino. La sede sí: en la punta, en la faja de sus dos pilares de barro y en las tiras de los escudos. Acá, una casa de cada tamaño lo lleva ahí mismo.
Una cúpula es igual de todos lados: lo que hace distinta a cada una (la pantalla de cañas, la segunda choza, el patio de piedra, las patas, los pilares)
va al frente y al este, que son los lados que se ven.

Frente al sur (-Y), centro de la base en el origen, un 11 % más grandes de lo que quedan (etnia.ESCALA). Al pie, hasta 1,16 de ancho; las altas, 1,38.
GPL-3.0-or-later. Parte de 7k-moderno.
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
import partes as Z  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, uvr  # noqa: E402

G = math.radians


def arco(r, a0, a1, n=8, c=(0, 0)):
    """Puntos de un arco, en grados: -90 es el frente y 0 el este."""
    return [(c[0] + r * math.cos(G(a0 + (a1 - a0) * i / n)), c[1] + r * math.sin(G(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def humea(m, F, fuerza=.9, r=.20):
    """Sin chimenea: el fuego está al medio de la casa y el humo se filtra por la punta."""
    m.mancha(F.sobre(0, 0, .02, True), "hollin", r, 0, fuerza)


# ---------- una planta ----------
def chica_colmena():
    """La de los dibujos 11 a 14: la cúpula sola."""
    m = Malla(4031)
    F = Z.Forma(.50, .82, 2.15, 0, (0, .03, 0), 9, sem=1.0)
    Z.paja(m, F, 8, Z.CREMA, (.15, .60))
    Z.varas(m, F, .010, hollin=(.10, .46))
    Z.nudo(m, F)
    Z.boca(m, F)
    humea(m, F)
    Z.pie(m, .53, ((Z.vasija, (.36, -.43, 0), .062, "ukhamba", 1.0, True), (Z.vasija, (.47, -.31, 0), .045), (Z.cesto, (-.40, -.40, 0), .068, 1.4)))
    return C.cerrar(m, 1.0, .012)


def chica_biombo():
    """Más baja, con el iguma: la pantalla de cañas que da reparo a la puerta. Adentro, el fuego de cocinar."""
    m = Malla(4032)
    F = Z.Forma(.44, .70, 2.3, 0, (-.07, .10, 0), 8, sem=2.0)
    Z.paja(m, F, 7, Z.MIEL)
    Z.varas(m, F, .010)
    Z.nudo(m, F)
    Z.boca(m, F, .22, .27, puerta="hueco")
    Z.biombo(m, arco(.47, -98, 28, 10, (.06, -.06)), .33)
    Z.vasija(m, (.31, -.19, 0), .060)
    Z.vasija(m, (.22, -.31, 0), .046, "ukhamba", 1.0, True)
    Z.pie(m, .46, yuyos=7, c=(-.07, .10))
    return C.cerrar(m, 2.0, .014)


def chica_gemelas():
    """Dos chozas pegadas, la de dormir y la de cocinar, y el canasto grande del grano."""
    m = Malla(4033)
    F = Z.Forma(.37, .72, 2.1, 0, (-.17, .14, 0), 8, sem=3.0)
    F2 = Z.Forma(.26, .47, 2.2, 0, (.29, -.17, 0), 6, .012, 3.6)
    Z.paja(m, F, 7, Z.TOSTADA)
    Z.varas(m, F, .010)
    Z.nudo(m, F)
    Z.boca(m, F, .20, .25)
    Z.paja(m, F2, 5, Z.CREMA, (.10, .55), .022)
    Z.varas(m, F2, .009)
    Z.nudo(m, F2)
    Z.boca(m, F2, .16, .20, puerta="hueco", grueso=.036)
    humea(m, F2, 1.0, .11)
    Z.cesto(m, (.38, .30, 0), .125, 1.55)
    Z.vasija(m, (-.44, -.27, 0), .055, "imbiza")
    Z.pie(m, .56, ((ob.lena, (-.47, .02, 0), 1.5, .16, 3, .016),), 7)
    return C.cerrar(m, 3.0, .012)


def chica_pico():
    """La que dice de quién es el pueblo. Es como las de la sede: en ojiva, con las costillas gruesas y la espiga del color del reino, y dos escudos a la puerta."""
    m = Malla(4034)
    F = Z.Forma(.50, .84, 2.0, .75, (0, .03, 0), 8, .018, 4.0)
    Z.paja(m, F, 8, Z.MIEL, (.02, .20))
    Z.varas(m, F, .018, Z.PALO_OSCURO, sale=.028)
    Z.faja(m, F, .24, .36, (1, 1, 1), 30, .016, .046, "cordones", 0, sogas=0)
    Z.nudo(m, F, "espiga", (1, 1, 1), "cordones")
    Z.boca(m, F)
    for sg in (-1, 1):
        Z.escudo(m, (sg * .235, -.555, .015), (sg * .38, -1, .46), .40, .18, -sg * .06)
    Z.pie(m, .53, ((Z.vasija, (.45, -.34, 0), .050),))
    return C.cerrar(m, 4.0, .012)


# ---------- dos plantas ----------
def media_faldon():
    """La de los dibujos 21 a 24: ancha, con el faldón de cañas claras al pie."""
    m = Malla(4035)
    F = Z.Forma(.54, .96, 2.25, 0, (0, .05, 0), 10, .016, 5.0)
    s = F.en_z(.25)
    Z.paja(m, F, 8, Z.MIEL, (.12, .58), hasta=s)
    Z.varas(m, F, .012, hasta=s)
    Z.faja(m, F, s - .015, 1.0, Z.CAL, 58, .015, .014, vuelo=.008, oscuras=.24)
    Z.nudo(m, F)
    Z.boca(m, F, .27, .37, sale=.07, marco=(.62, .46, .34))
    humea(m, F, 1.0, .24)
    Z.pie(m, .58, ((Z.vasija, (.36, -.50, 0), .066, "imbiza", 1.0, True), (Z.cesto, (-.38, -.48, 0), .070, 1.4)), 8)
    return C.cerrar(m, 5.0, .012)


def media_patio():
    """La casa atrás y, adelante, el patio con la pared baja y oscura de la sede y sus dos postes claros."""
    m = Malla(4036)
    F = Z.Forma(.44, .96, 2.1, .30, (-.04, .115, 0), 9, .016, 6.0)
    s = F.en_z(.17)
    Z.paja(m, F, 8, Z.CREMA, (.08, .42), hasta=s)
    Z.varas(m, F, .014, Z.PALO_OSCURO, hasta=s)
    Z.faja(m, F, s - .015, 1.0, (1.12, 1.05, .94), 46, .014, .014, vuelo=.006, oscuras=.22)
    Z.nudo(m, F)
    Z.boca(m, F, .24, .32, puerta="hueco")
    for a0, a1, n in ((-66, 34, 6), (-150, -114, 2)):
        Z.pirca(m, arco(.525, a0, a1, n, (0, .01)), .20)
    for a in (-109, -71):
        Z.poste_de_barro(m, (.525 * math.cos(G(a)), .01 + .525 * math.sin(G(a)), 0), .046, .27)
    Z.cesto(m, (.36, -.13, 0), .088, 1.6)
    Z.vasija(m, (.30, -.30, 0), .056, "imbiza")
    Z.vasija(m, (.20, -.36, 0), .044)
    Z.pie(m, .53, yuyos=8)
    return C.cerrar(m, 6.0, .012)


def media_escudos():
    """La casa de los escudos: en los cuarteles del rey se guardaban en alto, sobre horquetas, lejos de la humedad y de las ratas."""
    m = Malla(4037)
    z = .36
    F = Z.Forma(.45, .68, 2.2, .35, (0, 0, z), 8, .016, 7.0)
    Z.tarima(m, (0, 0, 0), .52, z, 7)
    Z.paja(m, F, 7, Z.TOSTADA, (.03, .28))
    Z.varas(m, F, .014, Z.PALO_OSCURO)
    Z.faja(m, F, .26, .39, (1, 1, 1), 28, .016, .046, "cordones", 0, sogas=0)
    Z.nudo(m, F, "espiga", (1, 1, 1), "cordones")
    Z.boca(m, F, .20, .25, sale=.02, umbral=False)
    O.escalera_mano(m, (.0, -.60, 0), (.0, -.50, z + .05), .15, 5, (1, 0, 0))
    for a, l in ((-62, .05), (-30, -.05), (2, .04), (-120, -.05), (-152, .05)):
        d = V((math.cos(G(a)), math.sin(G(a)), 0))
        Z.escudo(m, d * .515 + ARRIBA * (z + .02), d + ARRIBA * .30, .36, .165, l)
    Z.pie(m, .50, ((ob.lena, (.22, .10, 0), .6, .30, 4, .022), (Z.vasija, (-.20, .02, 0), .07, "imbiza"), (Z.vasija, (-.05, -.10, 0), .055)), 7)
    return C.cerrar(m, 7.0, .010)


# ---------- tres plantas ----------
def alta_cornisa():
    """La de los dibujos 31 a 34: un tambor ancho con su faldón, la cornisa de cañas claras y encima la cúpula, negra en la punta."""
    m = Malla(4038)
    F = Z.Forma(.645, 1.05, 2.7, 0, (0, .05, 0), 11, .016, 8.0)
    F2 = Z.Forma(.50, .62, 2.1, 0, (0, .06, .62), 9, .014, 8.8)
    s0, s1 = F.en_z(.66), F.en_z(.20)
    Z.paja(m, F, 4, Z.MIEL, (-1, -.5), desde=s0, hasta=s1, partes=3)
    Z.varas(m, F, .013, desde=s0, hasta=s1, hollin=(-1, -.5))
    Z.faja(m, F, s1 - .012, 1.0, Z.CAL, 66, .016, .014, vuelo=.008, oscuras=.24)
    Z.faja(m, F, F.en_z(.72), F.en_z(.57), (1.36, 1.33, 1.26), 58, .018, .046, oscuras=.14, sogas=1)
    Z.paja(m, F2, 6, Z.TOSTADA, (.14, .78), partes=3)
    Z.varas(m, F2, .013, hollin=(.10, .62))
    Z.nudo(m, F2)
    Z.boca(m, F, .29, .40, sale=.05, puerta="hueco", marco=(.56, .42, .32), grueso=.05)
    humea(m, F2, 1.0, .24)
    Z.pie(m, .68, ((Z.vasija, (.36, -.61, 0), .070, "imbiza", 1.0, True), (Z.vasija, (.50, -.52, 0), .052), (Z.cesto, (-.42, -.56, 0), .080, 1.5)), 9)
    return C.cerrar(m, 8.0, .012)


def alta_pilares():
    """La sede en chico: la casa grande en ojiva, una choza adelante, la pared oscura y los dos pilares de barro con su faja del reino."""
    m = Malla(4039)
    F = Z.Forma(.48, 1.20, 2.0, .80, (.02, .15, 0), 9, .018, 9.0)
    F2 = Z.Forma(.24, .52, 2.0, .7, (.30, -.38, 0), 6, .012, 9.7)
    Z.paja(m, F, 8, Z.MIEL, (.02, .24), partes=3)
    Z.varas(m, F, .019, Z.PALO_OSCURO, sale=.028)
    Z.nudo(m, F, "espiga", (1, 1, 1), "cordones")
    Z.boca(m, F, .24, .33, a=G(-108))
    Z.paja(m, F2, 5, Z.CREMA, (.03, .30), .022, partes=3)
    Z.varas(m, F2, .013, Z.PALO_OSCURO, sale=.024)
    Z.nudo(m, F2)
    Z.boca(m, F2, .15, .19, puerta="hueco", grueso=.034, sale=.03)
    Z.pilar(m, (-.50, .22, 0), .125, 1.50)
    Z.pilar(m, (.545, .02, 0), .115, 1.16)
    Z.pirca(m, arco(.60, -178, -122, 4), .20)
    Z.pirca(m, arco(.62, -30, -12, 1), .20)
    Z.poste_de_barro(m, (.60 * math.cos(G(-117)), .60 * math.sin(G(-117)), 0), .046, .27)
    Z.escudo(m, (-.47, -.44, .02), (-.35, -1, .30), .42, .19, .10)
    Z.vasija(m, (-.12, -.47, 0), .060, "imbiza")
    Z.vasija(m, (-.01, -.54, 0), .044)
    Z.pie(m, .62, yuyos=8)
    return C.cerrar(m, 9.0, .012)


CASAS = {f.__name__: f for f in (chica_colmena, chica_biombo, chica_gemelas, chica_pico, media_faldon, media_patio, media_escudos, alta_cornisa, alta_pilares)}


# ---------- lo de alrededor ----------
@pieza
def sorgo(m, p, h=.26):
    """Una planta: caña, hojas largas y la espiga parda, pesada."""
    p = V(p)
    q = p + V((m.r.uniform(-.018, .018), m.r.uniform(-.018, .018), h * m.r.uniform(.88, 1.08)))
    m.tubo(p, q, .0085, .0065, 5, "lienzo", (.62, .66, .34), caps=(False, False))
    n = 1 if malla.BAJO else 3
    for k in range(n):
        a = 2.4 * k + m.r.uniform(0, 1) + p.x * 7
        K.hoja(m, p.lerp(q, (.25 + .22 * k) if n > 1 else .40), (math.cos(a), math.sin(a), .9), h * m.r.uniform(.50, .64) * (1 if n > 1 else 1.2), .030 if n > 1 else .044, .80, por((.74, .92, .36), m.r.uniform(.8, 1.15)), 2)
    d = V((m.r.uniform(-.25, .25), m.r.uniform(-.25, .25), 1)).normalized()
    r, l, t = .023, .090, m.r.uniform(1.10, 1.45)
    if malla.BAJO:
        m.tubo(q - d * .008, q + d * l * .9, r, r * .45, 8, "grano", (t, t, t), caps=(False, True))
        return
    m.torno(q - d * .008, [(.006, 0), (r, l * .35), (r * .86, l * .70), (.002, l)], 6, "grano", (t, t, t), giro=ARRIBA.rotation_difference(d).to_matrix())


@pieza
def zapallo(m, p, r=.035):
    m.torno(p, [(r * .5, 0), (r, r * .55), (r * .82, r * 1.15), (.001, r * 1.30)] if not malla.BAJO else [(r * .8, 0), (r, r * .7), (.001, r * 1.30)], 8, "lienzo", por((1.02, .66, .26), m.r.uniform(.8, 1.1)))
    for k in range(1 if malla.BAJO else 3):
        a = 1.7 * k + m.r.uniform(0, 2)
        K.hoja(m, V(p) + ARRIBA * .012, (math.cos(a), math.sin(a), .5), .085, .060, .8, por(K.VERDE, m.r.uniform(.75, 1.05)), 2)


@etnia.cosa(4051)
def huerta(m):
    """El sorgo, que era el pan y la cerveza, con zapallos entre las hileras y un cerco de ramas contra las vacas."""
    for k in range(4):
        y = -.225 + .15 * k

        def lomo(i, j):
            x, q = -.37 + .74 * i / 6, j / (2 if malla.BAJO else 4)
            z = .030 * math.sin(math.pi * q) * (1 if 0 < i < 6 else .1)
            return V((x, y + .13 * (q - .5), z)), uvr("tierra", .02 + .38 * i / 6, .02 + .2 * q), (.95, .92, .88)
        m.grilla(lomo, 6, 2 if malla.BAJO else 4)
        n = 7
        for i in range(n):
            if m.r.random() < .06:
                continue
            sorgo(m, (-.33 + .66 * i / (n - 1) + m.r.uniform(-.015, .015), y + m.r.uniform(-.012, .012), .02), .27 if k else .24)
    for x, y in ((-.24, -.30), (.02, -.31), (.27, -.295), (-.10, .0), (.20, .15)):
        zapallo(m, (x, y, .012), m.r.uniform(.028, .040))
    Z.ramas(m, [(-.42, -.10), (-.42, .32), (.0, .345), (.42, .32), (.42, -.10)], .12, espinas=8)


@etnia.cosa(4052)
def mastil(m):
    """Un tronco derecho, calzado con piedras, y en la punta una cola de vaca."""
    for i in range(5):
        a = 2 * math.pi * i / 5
        m.roca((math.cos(a) * .058, math.sin(a) * .058, .010), .040, .8, m.r.uniform(.62, .9))
    m.tubo((0, 0, 0), (0, 0, D.MASTIL), .026, .018, 8, tono=(1.12, .90, .66), segs=3, combado=.008)
    for z in (D.MASTIL - .05, D.MASTIL - .44):
        O.atadura(m, V((0, 0, z - .05)), .020, 3)
    m.torno((0, 0, D.MASTIL - .035), [(.018, 0), (.044, .030), (.040, .075), (.016, .125), (.001, .150)], 9, "lienzo", (1.05, .92, .70))


@etnia.cosa(4053)
def corral(m):
    """El isibaya, el corazón del pueblo: un cerco redondo de ramas con dos vacas. El de verdad estaba en el medio y las casas lo rodeaban."""
    Z.ramas(m, arco(.325, -62, 242, 9), .17)
    Z.vaca(m, (.05, .12), 14, .29, "piel")
    Z.vaca(m, (-.05, -.10), 196, .27, "pinta", echada=True)
    for a in (-66, -114):
        m.tubo((.325 * math.cos(G(a)), .325 * math.sin(G(a)), 0), (.325 * math.cos(G(a)), .325 * math.sin(G(a)), .24), .020, .015, 7, tono=Z.PALO, caps=(False, True))


@etnia.cosa(4054)
def cueros(m):
    """Un cuero estaqueado al sol y un escudo a medio hacer, apoyado en su caballete."""
    n, c = 14, V((-.08, -.08, .016))
    borde = [c + V((math.cos(a) * .20 * (1 + .16 * math.cos(2 * a) + .10 * math.sin(4 * a)), math.sin(a) * .155 * (1 + .12 * math.sin(4 * a)), .006 * math.sin(3 * a))) for a in (2 * math.pi * i / n for i in range(n))]
    m.cara(borde, [uvr("piel", .30 + (p.x - c.x) * 1.05, .42 + (p.y - c.y) * 1.05) for p in borde], ARRIBA, (1.12, 1.08, 1.0))
    for p, q in zip(borde, borde[1:] + borde[:1]):
        m.cara([p, q, q - ARRIBA * .016, p - ARRIBA * .016], [uvr("piel", .1, .1)] * 4, (p + q) / 2 - c, (.6, .48, .38))
    for p in borde[::1 if not malla.BAJO else 3]:
        q = c + (p - c) * 1.10
        m.tubo((q.x, q.y, 0), (q.x + .004, q.y, .034), .007, .006, 4, tono=Z.PALO)
    for x in (-.02, .27):
        m.tubo((x, .24, 0), (x + .01, .20, .30), .014, .011, 6, tono=Z.PALO, caps=(False, True))
    m.tubo((-.05, .205, .285), (.31, .205, .285), .011, .010, 6, tono=Z.PALO)
    Z.escudo(m, (.06, .13, .01), (-.05, -1, .28), .34, .155, .0)
    Z.escudo(m, (.21, .13, .01), (.10, -1, .28), .33, .150, .05, palo=False)
    ob.tocon(m, (.24, -.12, 0), .042)


@etnia.cosa(4055)
def cerveza(m):
    """La cerveza de sorgo: la olla grande al fuego sobre tres piedras, las de servir con su tapa tejida, el canasto del grano y la piedra de moler."""
    c = V((-.05, .02, 0))
    for k in range(3):
        a = 2.0944 * k + .4
        m.roca(c + V((math.cos(a) * .075, math.sin(a) * .075, .018)), .036, .9, .60)
    if not malla.BAJO:
        for k in range(5):
            a = 1.2566 * k
            m.tubo(c + V((math.cos(a) * .17, math.sin(a) * .17, .012)), c + V((math.cos(a) * .03, math.sin(a) * .03, .020)), .013, .010, 5, tono=(.62, .48, .40))
    Z.vasija(m, c + ARRIBA * .040, .105, "imbiza")
    for x, y, r, t in ((.17, -.10, .060, True), (.09, -.19, .050, False), (.23, .02, .046, True), (-.21, -.14, .056, True)):
        Z.vasija(m, (x, y, 0), r, "ukhamba", 1.0, t)
    Z.cesto(m, (.15, .20, 0), .100, 1.5)
    m.roca((-.20, .16, .010), .075, .42, .92)
    m.roca((-.19, .15, .046), .026, .8, 1.10)


@etnia.cosa(4056)
def acacia(m):
    """La espinosa de copa chata del monte de KwaZulu: cojines de hoja menuda, uno por rama, a alturas parecidas."""
    h, t = .76, (.66, .54, .46)
    q = V((.02, .01, h * .46))
    m.tubo((0, 0, 0), q, .032, .022, 7, tono=t, caps=(False, False))
    n, nz = (8, 2) if malla.BAJO else (14, 4)
    for k in range(5):
        a, r = 2.399 * k, .04 if k == 0 else .215
        p = q + V((math.cos(a) * r, math.sin(a) * r, h * (.50 if k == 0 else .37) + m.r.uniform(-.03, .03)))
        m.tubo(q - ARRIBA * .02, p, .015, .008, 5, tono=t, caps=(False, False))
        b, g, sem, u, v = .142 * m.r.uniform(.85, 1.15), m.r.uniform(.88, 1.10), m.r.uniform(0, 90), m.r.uniform(.30, .95), .143

        def f(i, j):
            lo, z = 2 * math.pi * i / n, j / nz
            rr = b * math.sin(math.pi / 2 * z) * (1 + .26 * malla.ruido((math.cos(lo) * 1.6, math.sin(lo) * 1.6, 0), 1.0, sem) + (.10 if j == nz else 0) * math.sin(lo * 5 + sem))
            o = V((math.cos(lo) * rr, math.sin(lo) * rr, .050 * math.cos(math.pi / 2 * z) + .012 * malla.ruido((math.cos(lo) * rr * 20, math.sin(lo) * rr * 20, 1), 1.0, sem)))
            return p + o, uvr("follaje", u + o.x * .85, v + o.y * .70), por((1.0, 1.0, 1.0), g * (1.16 - .44 * z ** 2))
        m.grilla(f, n, nz, hacia=ARRIBA)
        m.cara([f(i, nz)[0] - ARRIBA * .004 for i in range(n)], [uvr("follaje", u, v)] * n, -ARRIBA, (.34, .36, .30))
        for i in range(8 if malla.BAJO else 22):          # hojas sueltas que rompen el borde
            lo, s = m.r.uniform(0, 6.28), m.r.uniform(.020, .034) * (1.5 if malla.BAJO else 1)
            d = V((math.cos(lo), math.sin(lo), 0))
            o = p + d * (b * m.r.uniform(.80, 1.10)) + ARRIBA * m.r.uniform(-.008, .030)
            e = V((-d.y, d.x, m.r.uniform(-.3, .3))) * s
            for sg in (1, -1):
                m.cara([o - e, o + d * s * 1.5 - ARRIBA * s * .3, o + e, o - d * s], [uvr("follaje", u + x, v + y) for x, y in ((-.03, 0), (0, .04), (.03, 0), (0, -.04))], ARRIBA * sg, por((1, 1, 1), g * m.r.uniform(.8, 1.2)), normales=[(ARRIBA + d * .4).normalized()] * 4)


@etnia.cosa(4057)
def aloe(m):
    """El áloe de las lomas (Aloe marlothii y ferox): un tronco vestido de hojas secas, la roseta de hojas gruesas y los candelabros de flores naranjas."""
    h = .30
    m.torno((0, 0, 0), [(.050, 0), (.066, h * .3), (.074, h * .75), (.040, h)], 9, "hierba", (.62, .50, .40))
    n = 9 if malla.BAJO else 17
    for k in range(n):
        a, sube = 2.399 * k, .20 + .95 * k / n
        K.hoja(m, (math.cos(a) * .02, math.sin(a) * .02, h - .015), (math.cos(a), math.sin(a), sube), .25 * m.r.uniform(.9, 1.1), .064, .10 if k < n * .6 else .0, por((.62, .80, .56), m.r.uniform(.85, 1.15)), 2)
    for k in range(3):
        a = 2.1 * k + .5
        p = V((math.cos(a) * .02, math.sin(a) * .02, h + .02))
        q = p + V((math.cos(a) * .060, math.sin(a) * .060, .20))
        m.tubo(p, q, .008, .007, 5, "lienzo", (.62, .56, .34), caps=(False, False))
        m.torno(q - ARRIBA * .01, [(.010, 0), (.019, .03), (.012, .085), (.001, .115)], 7, "grano", (1.70, 1.05, .42))


COSAS = {f.__name__: f for f in (huerta, mastil, corral, cueros, cerveza, acacia, aloe)}

if __name__ == "__main__":
    import taller  # primero: es el que deja a mano el paquete armado
    import casas_obra
    etnia.sacar_pueblo(D, CASAS, COSAS, ob.bandera(l=1.12, h=.45, reg="insignia"), obras=taller.con_casas("zulu_pueblo", casas_obra, sys.modules[__name__], Z, C, ob))
