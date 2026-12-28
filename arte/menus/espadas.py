"""Las seis espadas de los menús. Cada una con su hoja, su guarda, su puño y su pomo, y en el mismo lugar que la del original (SWRD-1, de I_IF.RES).
De cada una salen dos imágenes: la espada con su sombra, y su normal con el halo en el azul, para que el brillo la recorra al pasar el mouse.
Con un número después de los dos puntos, sólo ésa: construir.sh espadas:3. GPL-3.0-or-later. Parte de 7k-moderno."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from taller import *                              # noqa: E402,F403
from pintar_piedra import facetas                 # noqa: E402

ANCHO, MEDIO = 295, 36                            # de cada imagen, en puntos: 295 x 72, con el eje de la hoja al medio
ACERO = [(40, 41, 44), (92, 94, 98), (142, 145, 150), (190, 193, 197), (236, 238, 240)]
ORO = [(66, 30, 8), (140, 78, 20), (212, 138, 42), (246, 190, 84), (255, 228, 150)]
BRONCE = [(48, 26, 12), (104, 58, 26), (164, 100, 48), (206, 146, 82), (240, 200, 144)]
PLATA = [(58, 58, 60), (118, 118, 120), (172, 172, 172), (212, 211, 207), (244, 243, 238)]
CUERO = [(24, 12, 9), (54, 28, 20), (90, 50, 36), (128, 78, 56), (168, 114, 86)]
HUESO = [(74, 54, 32), (134, 108, 72), (190, 166, 124), (222, 204, 168), (242, 230, 204)]
MADERA = [(22, 12, 9), (46, 26, 19), (76, 45, 32), (108, 68, 48), (142, 96, 68)]


class Espada(Pieza):
    def __init__(s, n, uy=MEDIO):
        super().__init__(0, -uy, ANCHO, uy, 7100 + n)
        s.fino, s.medio, s.grande = s.r(.8), s.r(1.4), s.r(2.0)
        s.largo = s.r(.55, ax=22) * .55 + s.r(1.0, ax=16) * .45      # rayas a lo largo
        s.cruza = s.r(.6, ay=18) * .5 + s.r(.9, ay=10) * .5          # y de la piedra de afilar, atravesadas
        s.golpes = facetas(s.h, s.w, 30, .6, .13)

    def tono(s, colores, k=0.0, medio=.06, fino=.035):
        return rampa(.5 + k + .06 * s.grande + medio * s.medio + fino * s.fino, colores)

    # ----- la hoja
    def hoja(s, x1, x2, r, punta, perfil, base=4.2, desde=0.0, oscura=0.0, extra=0.0, rayado=.016):
        """De x1 a la punta en x2, con r de medio ancho. perfil(v, d) da la altura, de 0 a 1; v va de -1 a 1 de filo a filo."""
        X, Y = s.X, s.Y
        cae = np.clip((X - (x2 - punta)) / punta, 0, 1)
        mitad = r * (1 - cae ** 1.12) - .10 * np.abs(s.r(1.2)) * suave(.8, 1.6, s.r(1.5)) * 1.6
        mellas = suave(2.35, 3.1, s.r(.9, ay=.3)) * 1.1
        d = np.minimum(np.minimum(mitad - mellas - np.abs(Y), X - x1), x2 - .25 - X)
        if desde:                                 # los hombros de la hoja, redondeados
            d = np.minimum(d, caja(X, Y, x1, -r, x2 + 40, r, desde))
        v = np.clip(Y / np.maximum(mitad, .2), -1, 1)
        alto = perfil(v, np.clip(mitad - np.abs(Y), 0, None))
        z = base + alto + extra + .040 * s.golpes / U + .003 * s.cruza + .006 * s.largo + .06 * s.grande
        k = .13 - oscura + rayado * s.cruza + .022 * s.largo + .008 * s.golpes
        k = k + .05 * s.medio + .14 * suave(1.7, .2, np.clip(mitad - np.abs(Y), 0, None)) - .10 * suave(x1 + 26, x1, X)
        c = rampa(.5 + k + .05 * s.grande, ACERO)
        ox = suave(1.7, 2.6, s.r(1.35) + .7 * suave(x1 + 22, x1, X) + .25 * suave(.6, 1, np.abs(v)))
        c = mez(c, rampa(.5 + .2 * s.fino, [(70, 42, 26), (112, 72, 46), (150, 108, 76)]), ox * .55)
        rayon = suave(2.5, 3.3, s.r(.7, ax=14)) + suave(2.7, 3.5, s.r(.7, ay=9))      # rayones sueltos
        c = c * (1 - .30 * np.clip(rayon, 0, 1))[..., None]
        s.capa(d, z, c, .24 + .10 * n01(s.medio) + .05 * n01(s.largo) + .05 * n01(s.grande) - .05 * suave(1.6, .2, mitad - np.abs(Y)) + .4 * ox, .96 * (1 - .8 * ox))
        s.v, s.dhoja = v, d
        return d

    # ----- puños
    def tubo(s, x1, x2, r, z, color, rug, met=0.0, panza=0.0, alto=None, bulto=0.0):
        t = np.clip((s.X - x1) / (x2 - x1), 0, 1)
        rr = r * (1 + panza * np.sin(t * math.pi))
        d = np.minimum(rr - np.abs(s.Y), np.minimum(s.X - x1, x2 - s.X))
        q = np.sqrt(np.clip(1 - (s.Y / rr) ** 2, 0, 1))
        return s.capa(d, z + (alto or r) * q + bulto, color, rug, met)

    def bola(s, x, y, r, z, color, rug, met, chata=1.0, extra=0.0):
        d = circulo(s.X, s.Y, x, y, r)
        return s.capa(d, z + r * chata * np.sqrt(np.clip(1 - ((r - d) / r) ** 2, 0, 1)) + extra, color, rug, met)

    def gema(s, x, y, rx, ry, z, tono=(140, 10, 10)):
        q = np.hypot((s.X - x) / rx, (s.Y - y) / ry)
        c = rgb(*tono) * (.55 + .9 * np.clip(.5 - (s.X - x) / rx * .3 - (s.Y - y) / ry * .5, 0, 1))[..., None]
        s.capa((1 - q) * min(rx, ry), z + 1.6 * np.sqrt(np.clip(1 - q * q, 0, 1)), c, .05, 0.0, luz=.035 * suave(1, 0, q))


def uno(s):
    """Guarda en medialuna de oro torcido, puño de madera y pomo de disco con anillos."""
    def perfil(v, d):
        canales = sum(np.exp(-(((np.abs(v) - c) / .045) ** 2)) for c in (.56,))
        return 1.9 * redondo(d, 3.2) - .50 * canales * suave(196, 168, s.X) + .35 * (1 - v * v)
    s.hoja(66, 278, 12.0, 19, perfil, extra=.05)
    s.capa(caja(s.X, s.Y, 58, -10.4, 67.5, 10.4, .8), 5.6 + .9 * redondo(caja(s.X, s.Y, 58, -10.4, 67.5, 10.4, .8), 1.2), s.tono(ACERO, -.12) * rgb(238, 240, 255), .42, .8)
    veta = np.sin(s.Y * 2.6 + 1.4 * s.r(1.8) + s.X * .05) * .5 + .5 * s.r(.9, ax=9)
    s.tubo(22, 57, 4.6, 4.0, s.tono(MADERA, .06 + .10 * veta) * rgb(255, 224, 232), .44, panza=.16, bulto=.10 * veta - .5 * suave(.55, .25, np.abs((s.X - 40) % 12 - 6)) * 0)
    for x in (27.5, 51.5):
        s.tubo(x - 1.0, x + 1.0, 5.3, 4.6, s.tono(ORO, .04), .28, 1.0)
    d, a, v = cinta(s.X, s.Y, [(69.5, -24.5, .7), (63.5, -20.5, 1.7), (57.6, -11, 2.4), (55.0, 0, 2.9), (57.6, 11, 2.4), (63.5, 20.5, 1.7), (69.5, 24.5, .7)], 90)
    soga = np.cos(a * 2.05 + v * 1.9)
    s.capa(d, 7.0 + 3.0 * np.sqrt(np.clip(1 - v * v, 0, 1)) + .55 * soga * redondo(d, 1.2), s.tono(ORO, .05 + .08 * soga), .27, 1.0)
    for y in (-24.8, 24.8):
        s.bola(70, y, 1.9, 7.6, s.tono(ORO, .1), .24, 1.0)
    r = np.hypot(s.X - 17.2, s.Y)
    ondas = .75 * np.cos(np.clip(r, 0, 8.2) * 2 * math.pi / 3.1)
    s.capa(8.2 - r, 6.2 + 1.2 * redondo(8.2 - r, 1.4) + ondas, s.tono(ORO, .03 + .10 * ondas), .28, 1.0)
    s.bola(17.2, 0, 2.3, 8.0, s.tono(ORO, .12), .20, 1.0)


def dos(s):
    """Hoja forjada en capas, guarda recta de plata picada, puño de cuero trenzado y pomo de barrilito."""
    s.hoja(67, 279, 12.0, 21, lambda v, d: 2.0 * redondo(d, 2.6) + .20 * (1 - v * v) - .32 * np.exp(-((np.abs(v) - .74) / .03) ** 2))
    capas = np.sin(s.Y * 3.4 + 2.6 * s.r(1.9) + 1.2 * np.sin(s.X * .22)) * suave(.72, .62, np.abs(s.v))
    m = (s.dhoja > 0)
    s.col = np.where(m[..., None], np.clip(s.col * (1 + .085 * capas)[..., None], 0, 1), s.col)
    s.rug = np.where(m, s.rug + .05 * capas, s.rug)
    # las tiras de cuero, cruzadas en rombo
    x, y = s.X - 26, np.arcsin(np.clip(s.Y / 6.6, -1, 1)) * 5.2
    a, b = (x + y) / 5.4, (x - y) / 5.4
    ta, tb = np.abs(a - np.round(a)) * 2, np.abs(b - np.round(b)) * 2
    arriba = (np.round(a) + np.round(b)) % 2 > .5
    trenza = np.where(arriba, np.sqrt(np.clip(1 - ta ** 2.4, 0, 1)), np.sqrt(np.clip(1 - tb ** 2.4, 0, 1)) * .75)
    s.tubo(25, 59, 6.6, 3.2, s.tono(CUERO, .02 + .22 * (trenza - .6)) * rgb(255, 214, 196), .50 + .1 * n01(s.fino), bulto=1.15 * trenza)
    pic = facetas(s.h, s.w, 7, .9, .5) / U
    d = caja(s.X, s.Y, 58.4, -19.6, 66.4, 19.6, 1.8)
    s.capa(d, 6.4 + 2.5 * redondo(d, 2.8) + .55 * pic, s.tono(PLATA, .02 + .10 * pic), .34, .9)
    for x1, x2, y1, y2, z in ((12.4, 26.4, -8.3, 8.3, 5.0),):
        d = caja(s.X, s.Y, x1, y1, x2, y2, 4.0)
        canal = np.exp(-((np.abs(s.X - 19.4) - 4.0) / .55) ** 2)
        s.capa(d, z + 4.4 * redondo(d, 5.0) - .7 * canal + .25 * pic, s.tono(PLATA, .05 - .20 * canal), .28, .95)


def tres(s):
    """La de bronce: guarda de dos hojas con sus nervios, puño de anillos y pomo de brote."""
    s.hoja(62, 281, 11.7, 23, lambda v, d: 3.0 * (1 - np.abs(v) ** 1.05) + .35 * redondo(d, 1.0), extra=-.4)
    anillos = np.abs(np.cos((s.X - 24) * math.pi / 3.75)) ** .6
    s.tubo(23, 56, 4.7, 4.0, s.tono(BRONCE, .0 + .22 * (anillos - .6)), .36, .85, panza=.10, bulto=1.0 * anillos)
    for lado in (-1, 1):
        d, a, v = cinta(s.X, s.Y, [(56.0, 0, 4.4), (55.6, lado * 5, 5.0), (57.4, lado * 12, 4.7), (61.8, lado * 19, 3.0), (68.8, lado * 26, .35)], 80)
        nervios = np.abs(np.sin(a * .95 - np.abs(v) * 2.4))
        lomo = np.exp(-(v / .13) ** 2)
        s.capa(d, 7.4 + 2.4 * (1 - np.abs(v) ** 1.6) + .55 * nervios * (1 - np.abs(v)) + .7 * lomo + .4 * redondo(d, .8), s.tono(BRONCE, .02 + .14 * (nervios - .6) + .16 * lomo), .33, .9)
        d, a, v = cinta(s.X, s.Y, [(24.5, lado * 1.5, 1.2), (19.5, lado * 4.2, 2.1), (15.6, lado * 6.6, 1.5), (17.8, lado * 8.6, .3)], 40)
        s.capa(d, 7.0 + 2.2 * np.sqrt(np.clip(1 - v * v, 0, 1)), s.tono(BRONCE, .06), .32, .9)
    d, a, v = cinta(s.X, s.Y, [(25.5, 0, 2.6), (20.5, 0, 3.5), (14.5, 0, 2.8), (8.6, 0, .3)], 40)
    s.capa(d, 7.6 + 2.8 * np.sqrt(np.clip(1 - v * v, 0, 1)), s.tono(BRONCE, .08), .30, .9)
    s.gema(57.4, 0, 2.5, 3.1, 10.4)


def cuatro(s):
    """La más simple: puño de hueso, y pomo y guarda de hierro forjado."""
    HIERRO = [(18, 11, 9), (38, 23, 18), (64, 40, 30), (94, 63, 48), (132, 96, 76)]
    s.hoja(69, 279, 11.9, 20, lambda v, d: 2.4 * suave(0, 5.2, d) ** .8, oscura=.07, rayado=.028)
    grietas = suave(.05, 0, np.abs(s.r(1.5, ax=10, corte=.007))) * suave(.2, 1.1, s.medio)
    s.tubo(21, 54, 5.2, 4.2, s.tono(HUESO, .08 - .30 * grietas + .07 * s.largo - .18 * suave(6, 0, np.minimum(s.X - 21, 54 - s.X)), .07), .34 + .2 * grietas, panza=-.08, bulto=-.35 * grietas)
    for x in (30, 45):                            # los clavos que lo sujetan
        s.bola(x, 0, 1.25, 8.8, s.tono(HIERRO, .1), .4, .7, .5)
    for d, z, r in ((poligonos(s.X, s.Y, [[(53, -7.0), (58, -10.8), (58, 10.8), (53, 7.0)]]), 5.4, 1.4), (caja(s.X, s.Y, 57, -11.3, 69.4, 11.3, 1.0), 6.4, 1.8)):
        s.capa(d, z + 1.9 * redondo(d, r) + 1.5 * s.golpes / U * .22, s.tono(HIERRO, .02 + .012 * s.golpes), .52, .55)
    for y in (-7.4, 7.4):
        s.bola(63.2, y, 1.5, 8.2, s.tono(HIERRO, .16), .38, .7, .7)
    r = np.hypot(s.X - 16.2, s.Y)
    s.capa(7.4 - r, 6.0 + 2.2 * redondo(7.4 - r, 2.2) - .8 * np.exp(-((r - 4.6) / .5) ** 2) + 1.2 * s.golpes / U * .2, s.tono(HIERRO, .04 + .012 * s.golpes), .50, .55)
    s.bola(16.2, 0, 2.0, 8.0, s.tono(HIERRO, .14), .40, .7, .7)


def cinco(s):
    """La de las alas: oro y marfil, con la piedra roja, puño negro y pomo de garra."""
    s.hoja(66, 282, 12.1, 24, lambda v, d: 2.8 * (1 - np.abs(v) ** 1.15) + .5 * redondo(d, 1.0), oscura=.04)
    cadena = np.sin((s.X + s.Y * .9) * 2.4)
    s.tubo(16.5, 51, 3.9, 4.4, s.tono([(8, 8, 8), (18, 18, 17), (34, 34, 32), (60, 60, 56), (96, 96, 90)], .04 + .10 * cadena), .32, .2, panza=.10, bulto=.42 * cadena)
    for x in (22, 46.5):
        s.tubo(x - .9, x + .9, 4.7, 5.0, s.tono(ORO, .05), .26, 1.0)
    d, a, v = cinta(s.X, s.Y, [(20.5, 1.4, 2.4), (16.6, 1.0, 3.6), (13.8, -2.8, 2.9), (15.6, -7.0, 1.7), (20.2, -8.6, .3)], 60)
    s.capa(d, 7.2 + 3.0 * np.sqrt(np.clip(1 - v * v, 0, 1)), s.tono(HUESO, .04 + .16 * v + .05 * s.largo), .28, .0)
    for lado in (-1, 1):
        # el ala: tres plumas de oro que se abren
        for k, (x, y, g, q) in enumerate(((68.6, 27.6, 3.2, 8.2), (64.4, 20.0, 2.8, 7.4), (69.4, 16.2, 2.5, 6.8))):
            d, a, v = cinta(s.X, s.Y, [(58.5, lado * 1.5, 2.6), (57.6 + k * .7, lado * (y * .36), g + .4), (59.2 + k * 1.2, lado * (y * .70), g), (x, lado * y, .25)], 60)
            barbas = np.abs(np.sin(a * 1.5 + np.abs(v) * 2.2))
            s.capa(d, q + 2.2 * (1 - np.abs(v) ** 1.7) + .45 * barbas * (1 - np.abs(v)) + .7 * np.exp(-(v / .14) ** 2), s.tono(ORO, .02 + .12 * (barbas - .6)), .28, 1.0)
        # y el cuerno de marfil, hacia el puño
        d, a, v = cinta(s.X, s.Y, [(57.5, lado * 3.0, 3.0), (54.0, lado * 6.0, 2.7), (51.0, lado * 8.4, 1.7), (48.0, lado * 12.4, .25)], 50)
        s.capa(d, 8.0 + 2.6 * np.sqrt(np.clip(1 - v * v, 0, 1)), s.tono(HUESO, .10 - .26 * suave(9, 0, a)), .30)
    r = np.hypot((s.X - 60.3) / 1.0, s.Y / 1.18)
    s.capa(5.3 - r, 10.4 + 1.7 * redondo(5.3 - r, 1.7), s.tono(ORO, .10), .24, 1.0)
    s.gema(60.3, 0, 3.3, 3.9, 11.6, (176, 22, 6))


def seis(s):
    """La corta: pomo de flor de oro, puño rojo atado con alambre y guarda de plata en medialuna."""
    s.hoja(92, 253, 9.6, 17, lambda v, d: 2.0 * redondo(d, 3.6) + .4 * (1 - np.abs(v)), base=4.0)
    x, y = s.X - 57, np.arcsin(np.clip(s.Y / 5.0, -1, 1)) * 3.6
    a = np.abs(((x + y) / 3.1 + .5) % 1 - .5) * 2
    b = np.abs(((x - y) / 3.1 + .5) % 1 - .5) * 2
    hilo = np.maximum(suave(.42, .12, a), suave(.42, .12, b))
    c = np.where(hilo[..., None] > .5, s.tono(ORO, .02), s.tono([(30, 4, 4), (72, 10, 9), (122, 22, 18), (166, 48, 36), (204, 96, 74)], .02))
    s.tubo(56, 84, 4.9, 3.8, c, np.where(hilo > .5, .3, .5), np.where(hilo > .5, 1.0, 0.0), panza=.08, bulto=.85 * hilo)
    for x1, x2, r in ((53.4, 57.4, 4.3), (82.8, 86.2, 4.0), (86.0, 89.6, 5.2)):
        s.tubo(x1, x2, r, 4.6, s.tono(PLATA, .04), .26, .95)
    d, a, v = cinta(s.X, s.Y, [(95.6, -16.4, .3), (91.6, -13.0, 1.5), (89.4, -6.5, 2.3), (88.9, 0, 2.7), (89.4, 6.5, 2.3), (91.6, 13.0, 1.5), (95.6, 16.4, .3)], 80)
    s.capa(d, 7.2 + 2.6 * np.sqrt(np.clip(1 - v * v, 0, 1)) - .5 * np.exp(-((np.abs(v) - .45) / .12) ** 2), s.tono(PLATA, .08), .24, .95)
    ang, r = np.arctan2(s.Y, s.X - 48.6), np.hypot(s.X - 48.6, s.Y)
    petalo = np.abs(np.cos(ang * 4))
    borde = 4.4 + 2.2 * petalo ** .7
    s.capa(borde - r, 6.6 + 2.0 * redondo(borde - r, 1.8) - .9 * (1 - petalo) * suave(1.5, 4.5, r), s.tono(ORO, .02 + .14 * (petalo - .6)), .28, 1.0)
    s.bola(48.6, 0, 2.3, 7.6, s.tono(ORO, .16), .2, 1.0)


quiero = [a for a in sys.argv[sys.argv.index("--") + 1:] if a.isdigit()]
for n, hacer in enumerate((uno, dos, tres, cuatro, cinco, seis), 1):
    if quiero and str(n) not in quiero:
        continue
    s = Espada(n)
    hacer(s)
    s.gastar(filo=.45, mugre=.70, radio=.9, tono=(255, 250, 238))
    foto(s, f"espada{n}", muestras=128, sol=3.6, mundo=1.05)
    a = s.normal() * .5 + .5
    a[..., 2] = np.clip(borrosa((s.d > 0).astype(f32), 2.0 * U), 0, 1)
    guardar(f"espada{n}_normal", a)
