"""Las casas del pueblo japonés y lo que hay alrededor.

La silueta y los colores son los de los doce dibujos del juego (python3 arte/edificios/original.py --etnia japonesa): teja gris a rayas, paredes crema
entre postes de madera clara y una franja oscura bajo el alero. Las chicas, sobre pilotes rojizos; las medianas, anchas, con el escalón a media altura
del techo, el triángulo negro en la punta y la escalera al medio; las altas, sobre un pie de piedra clara, con dos techos y un hastial al frente.
De la historia salen las demás: la casa de campo de paja con los palos cruzados en la cumbrera, el granero de troncos sobre pilotes altos (como el de
Nara, del siglo VIII), la tienda con su cortina y la casa partida en cuerpo y ala. El caballete va a lo ancho: al frente se ve el alero largo, y el
hastial queda al este. Ningún dibujo de casa lleva el color del reino: está donde lo lleva la sede, en la escalera, los aros del pie y las telas.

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
import partes as J  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, uvr  # noqa: E402
from partes import CENIZA, CREMA, CAL, MIEL, OSCURA, PIEDRA, PIZARRA, PLATA, TAPIAL, TOSTADA, puesto  # noqa: E402


@pieza
def piedra_de_descalzarse(m, x, y, w=.20):
    m.bloque((x, y, .035), (w, .11, .07), "sillar", .018, m.r.uniform(-.06, .06), jit=.010, tono=(1.10, 1.10, 1.06), sin=("z-",))


@pieza
def fardos(m, x, y, giro=0.0, n=3):
    """Fardos de arroz: paja tejida y atada, dos abajo y uno encima."""
    with puesto(m, x, y, 0, giro):
        r = .050
        for k in range(n):
            a = (-r * 1.02, r * 1.02, 0)[k % 3]
            z = r + (r * 1.75 if k == 2 else 0)
            m.tubo((a, -.10 + m.r.uniform(-.01, .01), z), (a, .10, z), r, r * .98, 10, reg="estera", tono=m.r.uniform(1.15, 1.4))


# ---------- una planta: 11 a 14 ----------
def chica_galeria():
    """La del dibujo: sobre pilotes, con baranda, los barrotes sobre la cal y el techo de faldón."""
    m = Malla(7101)
    z, z1, cy = .17, .62, .02
    J.plataforma(m, .96, .92, z, cy=-.03)
    J.cuerpo(m, .76, .72, z, z1, ("vpv", "vv", "cc", "vv"), cy=cy, riel=.50)
    with puesto(m, 0, cy):
        J.irimoya(m, .50, .455, z1 - .035, .32, .20, .745, 1.03, CENIZA, sem=1.0)
    J.baranda(m, [(-.16, -.465), (-.46, -.465), (-.46, .40)], z)
    J.baranda(m, [(.16, -.465), (.46, -.465), (.46, .40)], z)
    piedra_de_descalzarse(m, .0, -.55)
    C.pie(m, .96, .92, (("barril", (-.40, -.57, 0), .042, .10),))
    return C.cerrar(m, 1.0)


def chica_tienda():
    """La del color del reino: dos aguas, un tejadillo bajo al frente, y la cortina y la bandera larga de la tienda."""
    m = Malla(7102)
    w, d, z, z1, cy = .88, .58, .06, .67, .12
    J.plataforma(m, .96, .92, z, cy=-.02, nx=2, ny=2, hondo=.05)
    J.cuerpo(m, w, d, z, z1, ("php", "ac", "cc", "ca"), cy=cy, friso=.12, tono=TOSTADA, cal=CREMA)
    with puesto(m, 0, cy):
        J.dos_aguas(m, .515, .40, z1 - .050, 1.0, PIZARRA, (w / 2, d / 2, z1 - .01), sem=2.0)
    yf, zf = -.42, .435
    J.agua(m, (-.49, yf - .05, zf), (.49, yf - .05, zf), (-.49, cy - d / 2, .570), (.49, cy - d / 2, .570), PIZARRA, curva=.10, sem=2.5)
    for x in (-.43, .0, .43):
        m.viga((x, yf, z), (x, yf, zf + .01), .034, .034, bisel=.16, reg="cepillada", tono=J.mad(m, TOSTADA), caps=False)
    m.viga((-.48, yf, zf - .010), (.48, yf, zf - .010), .036, .040, bisel=.16, reg="cepillada", tono=J.mad(m, TOSTADA))
    J.cortina(m, (-.215, yf - .030, zf - .012), (1, 0, 0), .40, .18)
    J.nobori(m, (.49, yf - .06, 0), .98, .16, .64, d=(-.94, -.34, 0))
    fardos(m, .24, -.34, 78)
    C.pie(m, .96, .92, (("barril", (-.40, -.30, .06), .045, .11),), yuyos=9)
    return C.cerrar(m, 2.0)


@pieza
def palos_cruzados(m, z, L, n=4, abre=.17, tono=(1.10, .98, .84)):
    """Los que montan la cumbrera de paja para que no se la lleve el viento, sobre su tapa de corteza."""
    for sg in (-1, 1):
        m.cara([V(p) for p in ((-L / 2, 0, z + .045), (L / 2, 0, z + .045), (L / 2 + .02, sg * .13, z - .070), (-L / 2 - .02, sg * .13, z - .070))], [uvr("piso", *q) for q in ((.1, .01), (.1 + L, .01), (.1 + L, .20), (.1, .20))], (0, sg, 1), (.44, .40, .37))
        m.cara([V(p) for p in ((sg * L / 2, 0, z + .045), (sg * (L / 2 + .02), .13, z - .070), (sg * (L / 2 + .02), -.13, z - .070))], [uvr("piso", .1, .1)] * 3, (sg, 0, 0), (.30, .27, .25))
    for i in range(n):
        x = L * ((i + .5) / n - .5) * .92
        for sg in (-1, 1):
            e = sg * .012
            m.viga((x + e, -sg * abre, z + .050 - abre * .95), (x + e, sg * abre * .52, z + .050 + abre * .46), .028, .030, arriba=(1, 0, 0), bisel=.2, tono=J.mad(m, tono, 1.15))
    m.tubo((-L / 2 - .05, 0, z + .062), (L / 2 + .05, 0, z + .062), .020, .018, 7, tono=J.mad(m, tono, 1.2))


def chica_paja():
    """La casa de campo: arriba, paja vieja y gris con la cumbrera de corteza y sus palos cruzados; abajo, un faldón de teja que da toda la vuelta. El humo
    del fogón sale por la punta."""
    m = Malla(7103)
    w, d, z1 = .80, .74, .52
    m.madera = (1.0, .84, .66)
    J.cuerpo(m, w, d, 0, z1, ("tpsc", "cv", "cc", "tc"), cal=TAPIAL, tono=TOSTADA, tabla=(.80, .66, .52), riel=.50)
    J.plataforma(m, .30, .16, .11, cx=.19, cy=-.45, nx=2, ny=2, hondo=.03, grueso=.03)
    J.falda(m, .50, .465, z1 - .040, .33, .30, .615, CENIZA, sem=3.0)
    with puesto(m, giro=90):
        t = C.techo_paja(m, .50, .56, .575, 1.10, alero=.115, hund=.018, tono=(.80, .88, 1.04), sem=7.3, cola=(.62, .62), esp=.085)
    palos_cruzados(m, t.sobre(0, 0) + .012, .44)
    m.mancha((.26, 0, t.zr + .10), "hollin", .13, 0, .55)
    fardos(m, -.40, -.48, 6, 2)
    C.pie(m, w, d, (("lena", (.48, .12, 0), 0, .24, 4, .022),))
    return C.cerrar(m, 3.0)


def chica_granero():
    """El granero: troncos en cruz, sin ventanas, sobre pilotes altos para que no suban los ratones."""
    m = Malla(7104)
    w, d, z, z1 = .68, .56, .36, .74
    J.plataforma(m, .84, .72, z, nx=3, ny=3, pilote=.056, hondo=.10)
    n = 5
    for k, (o, dr, L) in enumerate(C.lados(w, d)):
        f = dr.cross(ARRIBA)
        for i in range(n):
            zz = z + (z1 - z) * (i + .5) / n
            huecos = [(0, L)] if k else [(0, L * .32), (L * .68, L)]
            for a, b in huecos:
                pasa = .045
                m.viga(o + dr * (a - pasa * (a == 0)) + ARRIBA * zz, o + dr * (b + pasa * (b == L)) + ARRIBA * zz, (z1 - z) / n * .74, (z1 - z) / n * .74, arriba=ARRIBA + f, bisel=0, reg="cepillada", tono=J.mad(m, (1.12, .82, .56)))
        J.placa(m, lambda a, b, c=0.0: o + dr * a + ARRIBA * b + f * c, 0, L, z, z1, "piso", OSCURA, -.012)
    o, dr, L = C.lados(w, d)[0]
    m.viga((-.055, -d / 2 - .012, z), (-.055, -d / 2 - .012, z1), .10, .022, arriba=(0, -1, 0), bisel=.1, reg="piso", tono=TOSTADA)
    m.viga((.055, -d / 2 - .012, z), (.055, -d / 2 - .012, z1), .10, .022, arriba=(0, -1, 0), bisel=.1, reg="piso", tono=por(TOSTADA, .9))
    J.cuatro_aguas(m, .515, .445, z1 - .030, 1.095, PLATA, sem=4.0)
    J.escalones(m, .0, -.37, z, .17, .20, 5, tono=MIEL)
    fardos(m, .33, -.44, 80)
    C.pie(m, .86, .74, (("lena", (-.34, -.45, 0), 1.5, .20, 3, .024),))
    return C.cerrar(m, 4.0)


# ---------- dos plantas: 21 a 24 ----------
def media_escalinata():
    """La del dibujo: ancha, techo de faldón con el escalón a media altura y la escalera al medio. Los escalones, del color del reino, como los de la sede."""
    m = Malla(7105)
    z, z1, cy = .24, .74, .03
    J.plataforma(m, 1.04, .96, z, cy=-.03, nx=4, ny=3, pilote=.050)
    J.cuerpo(m, .86, .76, z, z1, ("svpvs", "svv", "ccc", "vvc"), cy=cy, friso=.06, riel=.50)
    with puesto(m, 0, cy):
        J.irimoya(m, .512, .485, z1 - .035, .39, .225, .880, 1.235, CENIZA, sem=5.0, escalon=.042, placa=.14)
    J.escalones(m, .0, -.50, z, .28, .22, 4, reino=1.0)
    J.baranda(m, [(-.19, -.485), (-.495, -.485), (-.495, .42)], z)
    J.baranda(m, [(.19, -.485), (.495, -.485), (.495, .42)], z)
    C.pie(m, 1.04, .96, (("barril", (.42, -.58, 0), .045, .11),))
    return C.cerrar(m, 5.0)


def media_ala():
    """Cuerpo y ala: el ala sale al frente con su hastial, y al costado queda la galería."""
    m = Malla(7106)
    z, z1 = .15, .67
    J.plataforma(m, 1.04, 1.00, z, nx=4, ny=4, lleno=True)
    J.cuerpo(m, .88, .46, z, z1, ("cpss", "vv", "ccc", "cv"), cy=.20, friso=.06, riel=.50)
    with puesto(m, 0, .20):
        J.irimoya(m, .53, .335, z1 - .030, .41, .17, .765, 1.10, PIZARRA, sem=6.0, placa=.14)
    with puesto(m, -.225, -.20):
        J.cuerpo(m, .42, .48, z, z1 - .03, ("hh", "s", "", "cc"), friso=.06)
        with puesto(m, 0, .02, 0, -90):
            J.dos_aguas(m, .325, .275, z1 - .070, .965, PIZARRA, (.25, .21, z1 - .04), sem=6.5, reg="revoque", onis=(False, True))
    m.mancha((.36, .20, 1.10), "hollin", .10, 0, .4)
    J.baranda(m, [(.26, -.475), (.495, -.475), (.495, .0)], z)
    piedra_de_descalzarse(m, .12, -.56)
    C.pie(m, 1.04, 1.0, (("lena", (.56, .24, 0), 0, .24, 3, .024),))
    return C.cerrar(m, 6.0)


def media_dos_pisos():
    """La de la calle: abajo barrotes y puerta, un faldón de teja, y arriba el depósito, bajo y con una sola ventana larga."""
    m = Malla(7107)
    w, d, z, z1 = .90, .78, .07, .54
    J.plataforma(m, .98, .88, z, nx=2, ny=2, hondo=.04)
    J.cuerpo(m, w, d, z, z1, ("hhpt", "aa", "aaa", "aa"), friso=.08, tono=TOSTADA, cal=CAL)
    J.falda(m, .53, .49, z1 - .030, .36, .28, .690, CENIZA, sem=7.0)
    J.cuerpo(m, .75, .59, .66, 1.05, ("chhc", "cc", "ccc", "cc"), tono=TOSTADA, cal=CAL, friso=.05)
    J.dos_aguas(m, .47, .385, 1.015, 1.30, CENIZA, (.375, .295, 1.04), sem=7.5, tono_pared=CAL, placa=.14)
    fardos(m, -.36, -.50, 84)
    C.pie(m, .98, .88, (("barril", (.44, -.50, 0), .05, .12), ("barril", (.33, -.53, 0), .042, .10)))
    return C.cerrar(m, 7.0)


# ---------- tres plantas: 31 a 34 ----------
def alta_solar():
    """La del dibujo: pie de piedra clara, galería angosta, faldón con un hastial al frente, y arriba el piso blanco de dos ventanas. El color del reino,
    como en la sede: la escalera y los dos aros del pie."""
    m = Malla(7108)
    h, z1 = .27, .69
    J.pie_de_cantera(m, 1.10, 1.00, h)
    J.cuerpo(m, .94, .84, h, z1, ("ssps", "vvv", "ccc", "vvv"), friso=.06, riel=.50)
    J.baranda(m, [(-.20, -.47), (-.52, -.47), (-.52, .47)], h, .09)
    J.baranda(m, [(.20, -.47), (.52, -.47), (.52, .47)], h, .09)
    J.falda(m, .635, .570, z1 - .040, .36, .30, .850, CENIZA, sem=8.0, punta=.035)
    J.cuerpo(m, .74, .62, .82, 1.25, ("cvcvc", "cvvc", "ccc", "cvvc"), cal=CAL, friso=.05, riel=.50)
    with puesto(m, 0, -.40, 0, -90):                         # el hastial del frente, que muere en la pared de arriba
        J.dos_aguas(m, .155, .225, .730, .970, CENIZA, (.10, .18, .730), sem=8.4, reg="revoque", tono_pared=CREMA, placa=.11, cabios=False, onis=(False, True))
    J.irimoya(m, .495, .425, 1.215, .325, .19, 1.340, 1.66, CENIZA, sem=8.7, placa=.14)
    J.escalones(m, .0, -.50, h, .26, .20, 4, reino=1.0, costado=por(PIEDRA, 1.1))
    for x in (-.36, .36):
        J.aro(m, (x, -.540, .130), (0, -1, .22), .078)
    C.pie(m, 1.20, 1.10, yuyos=10)
    return C.cerrar(m, 8.0)


def alta_torre():
    """La torre: tres techos cada vez más chicos sobre un pie de piedra alto, paredes de cal con tablas abajo, y el hastial de arriba al frente."""
    m = Malla(7109)
    J.pie_de_cantera(m, .90, .86, .34, .09, hiladas=4)
    J.cuerpo(m, .80, .76, .34, .76, ("tpt", "aaa", "aaa", "aaa"), cal=CAL, tono=TOSTADA, tabla=TOSTADA, riel=.50)
    J.falda(m, .54, .52, .72, .31, .29, .875, PIZARRA, sem=9.0, punta=.032)
    J.cuerpo(m, .64, .60, .85, 1.22, ("cvc", "cvc", "ccc", "cvc"), cal=CAL, tono=TOSTADA, riel=.46, friso=.05)
    J.falda(m, .435, .415, 1.185, .23, .21, 1.310, PIZARRA, sem=9.3, punta=.030)
    J.cuerpo(m, .47, .43, 1.29, 1.61, ("hhh", "hhh", "chc", "hhh"), cal=CAL, tono=TOSTADA, friso=.05)
    with puesto(m, giro=-90):
        J.irimoya(m, .335, .345, 1.575, .21, .16, 1.670, 1.94, PIZARRA, sem=9.6, sale=.05, punta=.030, placa=.13)
    J.escalones(m, .0, -.43, .34, .20, .24, 5, tono=(1.2, 1.2, 1.18), reg="cantera", costado=PIEDRA)
    C.pie(m, 1.04, 1.0, (("lena", (.56, .18, 0), 0, .22, 3, .024),), yuyos=10)
    return C.cerrar(m, 9.0)


CASAS = {f.__name__: f for f in (chica_galeria, chica_tienda, chica_paja, chica_granero, media_escalinata, media_ala, media_dos_pisos, alta_solar, alta_torre)}


# ---------- lo de alrededor ----------
@etnia.cosa(7201)
def huerta(m):
    """El arrozal: agua quieta entre bordes de barro, y el arroz en hileras."""
    w, d = .78, .62
    m.cara([V((x * w / 2, y * d / 2, .022)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("arrozal", .428 + x * .42, .339 - y * .33) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], ARRIBA, (1.25, 1.3, 1.35))
    for o, dr, L in (*C.lados(w, d), (V((-.03, -d / 2, 0)), V((.10, 1, 0)).normalized(), d)):
        n, u = dr.cross(ARRIBA), 3 if malla.BAJO else 8

        def borde(i, j):
            a, q = -.03 + (L + .06) * i / u, j / 3
            e = .012 * malla.ruido((a * 7, q, L), 1, o.x)
            return o + dr * a + n * ((q - .5) * .105 + e) + ARRIBA * (.052 * math.sin(math.pi * q) ** .6 * (1 + .25 * malla.ruido((a * 5, 1, L), 1, o.y)) - .004), uvr("tierra", .02 + .36 * i / u, .02 + .30 * q), (1.2, 1.14, 1.0)
        m.grilla(borde, u, 3)
    filas, matas = (6, 9) if malla.BAJO else (7, 13)
    for i in range(filas):
        for k in range(matas):
            x, y = w * ((k + .5) / matas - .5) * .93 + m.r.uniform(-.008, .008), d * ((i + .5) / filas - .5) * .88 + m.r.uniform(-.008, .008)
            if abs(x + .03 - (y + d / 2) * .10) < .045:
                continue
            mata_de_arroz(m, V((x, y, .016)), m.r.uniform(.105, .140))


@pieza
def mata_de_arroz(m, p, h):
    g = m.r.uniform(.85, 1.2)
    for k in range(3 if malla.BAJO else 6):
        a = 2.1 * k + m.r.uniform(-.3, .3)
        d = V((math.cos(a), math.sin(a), 0))
        lat, punta = V((-d.y, d.x, 0)) * h * (.30 if malla.BAJO else .13), p + d * h * .38 + ARRIBA * h * m.r.uniform(.85, 1.15)
        u = m.r.uniform(.02, .4)
        for s in (1, -1):
            m.cara([p - lat, p + lat, punta][::s], [uvr("hoja", u, .12), uvr("hoja", u + .04, .12), uvr("hoja", u + .02, .02)][::s], d * s, ([(.80 * g, .98 * g, .36 * g)] * 2 + [(1.25 * g, 1.40 * g, .52 * g)])[::s], normales=[(ARRIBA + d * .3).normalized()] * 3)


@etnia.cosa(7202)
def mastil(m):
    ob.mastil(m, (0, 0, 0), D.MASTIL, .025)


@etnia.cosa(7203)
def santuario(m):
    """El santuario del pueblo: un pórtico de troncos sin pintar y, atrás, la casita del dios del lugar sobre unas piedras."""
    t = (1.04, .86, .66)
    y = -.17
    for sg in (-1, 1):
        m.tubo((sg * .165, y, 0), (sg * .150, y, .47), .020, .017, 8, reg="cepillada", tono=J.mad(m, t))
        m.bloque((sg * .165, y, .02), (.065, .065, .04), "sillar", .012, jit=.004, tono=por(PIEDRA, .75), sin=("z-",))
    m.viga((-.205, y, .375), (.205, y, .375), .022, .028, bisel=.12, reg="cepillada", tono=J.mad(m, t))
    for a, b in (((-.255, y, .497), (0, y, .480)), ((0, y, .480), (.255, y, .497))):
        m.viga(a, b, .036, .036, bisel=.14, reg="cepillada", tono=por(t, 1.12))
    for i in range(4):                                     # la soga de paja de arroz
        x = -.14 + .28 * i / 4
        f = lambda q: V((q, y - .022, .345 - .035 * math.cos(q / .14 * math.pi / 2)))
        m.tubo(f(x), f(x + .07), .012, n=6, reg="estera", tono=1.5, caps=(False, False))
    J.pie_de_cantera(m, .30, .26, .10, .016, cy=.13, tono=por(PIEDRA, .72), hiladas=1)
    with puesto(m, 0, .13):
        J.cuerpo(m, .17, .14, .11, .30, ("h", "t", "t", "t"), poste=.018, solera=.022)
        with puesto(m, 0, -.02, 0, 0):
            J.dos_aguas(m, .135, .135, .275, .385, PIZARRA, (.086, .072, .29), sem=3.0, reg="piso", tono_pared=TOSTADA, placa=.06, cabios=False, bordes=False, onis=(False, False))
    for q in ((-.24, .05), (.24, .15), (-.20, .25)):
        ob.yuyo(m, (*q, 0), .07, 5)


@etnia.cosa(7204)
def farol(m):
    """Farol de piedra, con la caja de la luz y su sombrero, al reparo de un cerco de cañas."""
    t, n = (.76, .75, .71), 10 if malla.BAJO else 6         # de lejos torno() usa la mitad más uno
    m.torno((0, 0, 0), [(.115, 0), (.110, .035), (.070, .055), (.042, .07)], n, "sillar", t)
    m.torno((0, 0, .06), [(.040, 0), (.036, .08), (.046, .095), (.036, .11), (.040, .19)], 10, "sillar", t)
    m.torno((0, 0, .24), [(.040, 0), (.095, .030), (.095, .052), (.030, .054)], n, "sillar", t)
    m.torno((0, 0, .29), [(.060, 0), (.060, .085)], n, "sillar", por(t, .92))
    for a in range(6):
        if a % 2 == 0:
            an = math.pi / 6 + a * math.pi / 3
            f = V((math.cos(an), math.sin(an), 0))
            d = V((-f.y, f.x, 0))
            m.cara([f * .0535 + d * q + ARRIBA * z for q, z in ((-.016, .305), (.016, .305), (.016, .355), (-.016, .355))], [uvr("hueco", .1, .05)] * 4, f)
    m.torno((0, 0, .372), [(.118, .006), (.122, .020), (.070, .050), (.028, .075), (.022, .080)], n, "sillar", por(t, 1.06))
    m.torno((0, 0, .448), [(.024, 0), (.032, .020), (.022, .042), (.002, .062)], 8, "sillar", t)
    J.cerco(m, [(-.27, -.02), (-.24, .20), (.24, .21)])
    for a, r in ((.6, .15), (2.4, .17), (4.3, .14)):
        m.roca((math.cos(a) * r, math.sin(a) * r, .008), .042, .6, 1.0)
        ob.yuyo(m, (math.cos(a + .7) * r, math.sin(a + .7) * r, 0), .08, 5)


@etnia.cosa(7205)
def secadero(m):
    """El arroz cortado, colgado a secar en cañas: tres pisos de gavillas dobladas."""
    cana = (1.35, 1.18, .70)
    for x in (-.27, .27):
        for sg in (-1, 1):
            m.tubo((x, sg * .13, 0), (x, -sg * .025, .47), .013, .010, 6, tono=J.mad(m, cana), caps=(False, True))
    for i, z in enumerate((.42, .29, .16)):
        y = (.42 - z) * .30
        for sg in (-1, 1) if i else (0,):
            m.tubo((-.33, sg * y, z), (.33, sg * y, z), .010, .009, 6, tono=J.mad(m, cana))
            n = 6 if malla.BAJO else 11
            for k in range(n):
                x = -.25 + .50 * (k + .5) / n
                a, l, t = .50 / n * .56, m.r.uniform(.105, .130), m.r.uniform(1.25, 1.65)
                for s in (-1, 1):
                    if sg and s != sg:
                        continue
                    f = V((0, s, 0))
                    q = [V((x - a * .8, sg * y, z + .016)), V((x + a * .8, sg * y, z + .016)), V((x + a * 1.1, sg * y + s * .040, z - l)), V((x - a * 1.1, sg * y + s * .034, z - l * .94))]
                    u = m.r.uniform(0, 4)
                    m.cara(q, [uvr("paja", u, .22), uvr("paja", u + .07, .22), uvr("paja", u + .08, .36), uvr("paja", u, .36)], f + ARRIBA * .3, [(t, t * .94, t * .72)] * 2 + [(t * .7, t * .64, t * .46)] * 2)
    fardos(m, .08, -.22, 86, 2)


@etnia.cosa(7206, .0)
def pino(m):
    """Pino negro: el tronco torcido y la copa en pisos chatos, como nubes."""
    tr = (.66, .54, .48)
    pts = [V((0, 0, 0)), V((.055, .02, .22)), V((-.03, .0, .44)), V((.02, -.02, .70))]
    for a, b, r in zip(pts, pts[1:], (.038, .030, .022)):
        m.tubo(a, b, r, r * .78, 8, tono=tr, caps=(False, False))
    for c, r, desde in ((V((.18, -.06, .36)), .150, pts[1]), (V((-.19, .04, .48)), .165, pts[2]), (V((.14, .11, .60)), .150, pts[2]), (V((-.02, -.04, .74)), .185, pts[3])):
        m.tubo(desde, c, .016, .010, 5, tono=tr, caps=(False, False))
        mata_de_pino(m, c, r)


@pieza
def mata_de_pino(m, c, r):
    n, sem, u = 7 if malla.BAJO else 14, m.r.uniform(0, 50), m.r.uniform(.02, .10)
    perf = [(1.0, -.08), (.86, .24), (.45, .40), (.02, .45)] if malla.BAJO else [(.92, -.13), (1.02, .02), (.90, .20), (.62, .35), (.30, .43), (.02, .45)]

    def f(i, j):
        a, (q, z) = 2 * math.pi * (i % n) / n, perf[j]
        q *= 1 + .26 * malla.ruido((math.cos(a) * 1.3, math.sin(a) * 1.3, z), 1.2, sem)
        x, y = math.cos(a) * q, math.sin(a) * q
        t = .46 + .52 * max(0, z) / .45
        return c + V((x * r, y * r, z * r * (1 + .3 * malla.ruido((x, y, 3), 2.2, sem)))), uvr("pinocha", .29 + u + x * .25, .24 + y * .22), (.86 * t, .84 * t, .66 * t)
    m.grilla(f, n, len(perf) - 1, hacia=lambda p: V((p[0] - c.x, p[1] - c.y, .06)))
    m.cara([f(i, 0)[0] for i in range(n)], [uvr("pinocha", .35 + .2 * math.cos(i), .24 + .2 * math.sin(i)) for i in range(n)], (0, 0, -1), (.35, .36, .33))
    for i in range(9 if malla.BAJO else 34):                 # las puntas que se salen: rompen el borde redondo
        a = 2.39996 * i
        q = .97 if i % 3 or malla.BAJO else .6
        d, s = V((math.cos(a), math.sin(a), 0)), r * (.30 if malla.BAJO else .17)
        b = c + d * r * q * .88 + ARRIBA * r * (.10 if q > .9 else .36)
        lat, e = V((-d.y, d.x, 0)) * s * .55, b + d * s * m.r.uniform(.9, 1.3) + ARRIBA * s * m.r.uniform(.05, .45)
        v = m.r.uniform(.05, .30)
        for sg in (1, -1):
            m.cara([b - lat, e, b + lat][::sg], [uvr("pinocha", v, .05), uvr("pinocha", v + .05, .12), uvr("pinocha", v, .18)][::sg], ARRIBA * sg, (.74, .73, .58) if sg > 0 else (.36, .36, .29), normales=[(ARRIBA + d * .6).normalized()] * 3)


@etnia.cosa(7207, .0)
def bambu_mata(m):
    """Mata de bambú: cañas verdes, altas y apenas vencidas, con las hojas en ramos arriba."""
    n, ramos = (6, 8) if malla.BAJO else (9, 15)
    for k in range(n):
        a, r = 2.39996 * k + .4, .115 * math.sqrt((k + .5) / 9)
        p = V((math.cos(a) * r, math.sin(a) * r, 0))
        h = m.r.uniform(.78, 1.04)
        q = p + V((math.cos(a) * (r * .9 + .03), math.sin(a) * (r * .9 + .03), h))
        t = m.r.uniform(.85, 1.15)
        m.tubo(p, q, .015, .008, 7, reg="cepillada", tono=(.50 * t, .80 * t, .30 * t), caps=(False, False))
        azar = [(m.r.uniform(0, 6.28), m.r.uniform(.42, 1.04), m.r.uniform(.7, 1.15), m.r.uniform(.75, 1.2)) for _ in range(15)]
        for b, f, l, g in azar[:ramos]:
            c, d = p.lerp(q, f), V((math.cos(b), math.sin(b), 0))
            largo, lat = l * (.18 if malla.BAJO else .15), V((-d.y, d.x, 0)) * (.028 if malla.BAJO else .020)
            e, z = c + d * largo * .40 + ARRIBA * .025, c + d * largo - ARRIBA * .045
            u = m.r.uniform(.02, .40)
            for s in (1, -1):
                m.cara([c, e - lat, z, e + lat][::s], [uvr("hoja", u + x, y) for x, y in ((0, .07), (.05, .01), (.12, .07), (.05, .13))][::s], ARRIBA * s, por((.46, .74, .27), g * (1 if s > 0 else .6)), normales=[(ARRIBA + d * .4).normalized()] * 4)


COSAS = {f.__name__: f for f in (huerta, mastil, santuario, farol, secadero, pino, bambu_mata)}

if __name__ == "__main__":
    import taller  # primero: es el que deja a mano el paquete armado
    import casas_obra
    etnia.sacar_pueblo(D, CASAS, COSAS, ob.bandera(l=1.12, h=.45, reg="insignia", cola=.10), obras=taller.con_casas("japonesa_pueblo", casas_obra, sys.modules[__name__], J, C, ob))
