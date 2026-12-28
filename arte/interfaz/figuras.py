"""Las figuras de los botones de los paneles, talladas en piedra clara: una por orden que en el 2D tiene la suya (la corona de coronar, el camello de contratar una
caravana, el martillo de construir...). Dibujadas de nuevo con formas propias, mirando qué representa cada una en el 2D; nada sale de ahí.
Y los seis bienes, en color: ésos se pintan como lo que son.
Cada figura es un relieve: partes redondeadas, apoyadas a distinta altura, que alumbra la misma luz que a los botones (paneles.py). Cuatro píxeles por punto.
Corre en el Python de Blender: arte/interfaz/figuras.sh. GPL-3.0-or-later. Parte de 7k-moderno."""
import pathlib
import sys

import numpy as np

AQUI = pathlib.Path(__file__).parent
sys.path[:0] = [str(AQUI.parent / "normandos"), str(AQUI.parent / "unidades")]
from camello_cabeza import PERFIL      # noqa: E402
from lienzo import borrosa, f32, png, rampa, rgb, ruido, sembrar, suave      # noqa: E402

SALE = AQUI.parents[1] / ".sk/interfaz"
D = 4
W, H = 40, 34                  # la figura, en puntos; el archivo es eso más AIRE a cada lado
AIRE = 2
LUZ = np.array([-.52, -.62, .72]) / np.linalg.norm([.52, .62, .72])
PIEDRA = [(38, 30, 22), (92, 80, 64), (150, 136, 114), (203, 192, 170), (236, 229, 212), (255, 252, 243)]
Y, X = np.mgrid[0:(H + 2 * AIRE) * D, 0:(W + 2 * AIRE) * D].astype(f32)
X, Y = (X + .5) / D - AIRE, (Y + .5) / D - AIRE


# ---------- las formas: distancia al borde, positiva adentro

def palo(x1, y1, x2, y2, r1, r2=None):
    r2 = r1 if r2 is None else r2
    dx, dy = x2 - x1, y2 - y1
    t = np.clip(((X - x1) * dx + (Y - y1) * dy) / max(dx * dx + dy * dy, 1e-6), 0, 1)
    return r1 + (r2 - r1) * t - np.hypot(X - x1 - t * dx, Y - y1 - t * dy)


def bola(x, y, r, ry=None, giro=0.):
    ry = r if ry is None else ry
    c, s = np.cos(giro), np.sin(giro)
    u, v = (X - x) * c + (Y - y) * s, -(X - x) * s + (Y - y) * c
    k = np.hypot(u / r, v / ry)
    return np.minimum(k * (1 - k) / np.maximum(np.hypot(u / r ** 2, v / ry ** 2), 1e-4), (1 - k * .5) * min(r, ry))


def pol(*p):
    """Polígono, con los puntos en orden."""
    p = np.array(p, f32)
    d, adentro = np.full(X.shape, 1e9, f32), np.zeros(X.shape, bool)
    for (x1, y1), (x2, y2) in zip(p, np.roll(p, -1, 0)):
        d = np.minimum(d, -palo(x1, y1, x2, y2, 0.))
        cruza = (y1 > Y) != (y2 > Y)
        adentro ^= cruza & (X < (x2 - x1) * (Y - y1) / (y2 - y1 if y2 != y1 else 1e-6) + x1)
    return np.where(adentro, d, -d)


def caja(x, y, w, h, giro=0.):
    c, s = np.cos(giro) , np.sin(giro)
    return pol(*[(x + u * c - v * s, y + u * s + v * c) for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))])


def curva(puntos, r1, r2=None):
    """Un palo por una curva suave que pasa por esos puntos."""
    r2 = r1 if r2 is None else r2
    p = np.array([puntos[0], *puntos, puntos[-1]], f32)
    q = []
    for k in range(1, len(p) - 2):
        for t in np.linspace(0, 1, 7)[:-1]:
            q.append(.5 * (2 * p[k] + (p[k + 1] - p[k - 1]) * t + (2 * p[k - 1] - 5 * p[k] + 4 * p[k + 1] - p[k + 2]) * t ** 2 + (3 * p[k] - p[k - 1] - 3 * p[k + 1] + p[k + 2]) * t ** 3))
    q.append(p[-2])
    n = len(q) - 1
    return np.max([palo(*q[k], *q[k + 1], r1 + (r2 - r1) * k / n, r1 + (r2 - r1) * (k + 1) / n) for k in range(n)], 0)


class Relieve:
    def __init__(s):
        s.z = np.zeros(X.shape, f32)
        s.m = np.full(X.shape, -9., f32)
        s.tintes = []          # (dónde, con qué colores, cuánto brilla) en vez de la piedra: los bienes

    def pon(s, d, alto=2., piso=0., ancho=None):
        """Una parte redondeada: sube "alto" puntos en "ancho" desde su borde, y arranca a "piso". Con piso, tapa a las de abajo y les hace sombra."""
        t = np.clip(d / (ancho or alto), 0, 1)
        s.z = np.where(d > 0, np.maximum(s.z, piso + alto * np.sqrt(1 - (1 - t) ** 2)), s.z)
        s.m = np.maximum(s.m, d)
        return s

    def cava(s, d, hondo=1.2, ancho=.6):
        s.z = s.z - hondo * suave(-ancho / 2, ancho / 2, d) * (s.z > 0)
        return s

    def cala(s, d):
        """Un agujero que pasa de lado a lado."""
        s.m = np.minimum(s.m, -d)
        s.z = np.where(d > 0, 0, s.z)
        return s

    def guardar(s, nombre):
        sembrar(9100 + sum(map(ord, nombre)))
        z = borrosa(np.maximum(s.z, 0), .22 * D) + (.010 if any(t[2] > .5 for t in s.tintes) else .035) * ruido(*X.shape, .9)      # un metal, liso
        gx, gy = (np.gradient(z, axis=e) * D for e in (1, 0))
        n = np.dstack([-gx, -gy, np.ones_like(gx) * 1.05])
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        k = np.clip((n * LUZ).sum(2), 0, 1)
        tapa = np.clip((borrosa(z, 1.0 * D) - z) * .55, 0, .5) + np.clip((np.roll(borrosa(z, .7 * D), (int(1.2 * D), int(1.0 * D)), (0, 1)) - z) * .30, 0, .45)      # rincones, y la sombra de lo más alto
        color = rampa(np.clip(.02 + 1.0 * k - tapa * 1.25 + .02 * ruido(*X.shape, 1.6), 0, 1), PIEDRA)
        for donde, colores, brilla in s.tintes:
            v = np.clip(.04 + .92 * k - tapa * 1.1 + .03 * ruido(*X.shape, 1.6), 0, 1)
            suyo = rampa(v, colores) + brilla * (np.clip(2 * n[..., 2] * (n * LUZ).sum(2) - LUZ[2], 0, 1) ** 14)[..., None]
            color = color + (suyo - color) * donde[..., None]
        a = suave(-.12, .14, s.m)
        filo = suave(-1.5, -.5, s.m)      # el contorno oscuro que la separa de la piedra del botón
        sale = np.roll(borrosa(suave(-.5, .1, s.m), .6 * D), (int(1.4 * D), int(1.1 * D)), (0, 1))
        base = np.clip(np.maximum(filo * .96, sale), 0, 1)
        t = a + base * (1 - a)
        c = (color * a[..., None] + rgb(30, 20, 11) * (base * (1 - a))[..., None]) / np.maximum(t, 1e-4)[..., None]
        SALE.mkdir(parents=True, exist_ok=True)
        c = np.where(t[..., None] > .004, c, rgb(40, 30, 20))
        foto = np.dstack([np.clip(c, 0, 1), t])
        png(SALE / f"figura_{nombre}.png", foto[:, 3 * D:-3 * D] if s.tintes else foto)      # un bien va en un cuadrado
        print("LISTA", nombre)


# ---------- piezas que se repiten

def hombre(r, x, y, h, brazos=((-.24, .52), (.24, .52)), pies=((-.16, 1.), (.16, 1.)), piso=0., cabeza=0.):
    """De pie en y (la planta), alto h. brazos y pies: a dónde llegan, en partes de h desde la coronilla."""
    t = y - h
    g = h / 30
    hombros, cadera = t + .27 * h, t + .56 * h
    for k, (a, b) in enumerate(pies):
        r.pon(curva([(x + (-.05 if k == 0 else .05) * h, cadera), (x + (a * .55 + (-.02 if k == 0 else .05)) * h, t + (.56 + (b - .56) * .5) * h), (x + a * h, t + (b - .03) * h)], 2.1 * g, 1.5 * g), 1.7 * g, piso)
        r.pon(palo(x + a * h, t + (b - .035) * h, x + (a + .06) * h, t + (b - .03) * h, 1.2 * g), 1.2 * g, piso)
    r.pon(pol((x - .13 * h, hombros - .03 * h), (x + .13 * h, hombros - .03 * h), (x + .085 * h, cadera + .05 * h), (x - .085 * h, cadera + .05 * h)) + .7 * g, 2.4 * g, piso)
    for k, (a, b) in enumerate(brazos):
        lado = -1 if k == 0 else 1
        xx, yy = x + lado * .125 * h, hombros + .01 * h
        cx, cy = (xx + x + a * h) / 2, (yy + t + b * h) / 2
        if abs(a) < .3:
            cx += lado * .05 * h
        r.pon(curva([(xx, yy), (cx, cy), (x + a * h, t + b * h)], 1.7 * g, 1.3 * g), 1.7 * g, piso + .8 * g)
    r.pon(bola(x + cabeza * h, t + .105 * h, .085 * h, .105 * h), 2.6 * g, piso + .6 * g)
    return r


def mano(r, x, y, giro, espejo=1, t=1., piso=0., abierta=.5, nudillos=True):
    """Una mano que sale de la manga en (x, y) y apunta hacia "giro"."""
    c, s = np.cos(giro), np.sin(giro)
    p = lambda u, v: (x + t * (u * c - v * espejo * s), y + t * (u * s + v * espejo * c))
    r.pon(palo(*p(-8, 0), *p(1, 0), 3.0 * t, 2.7 * t), 2.2 * t, piso)
    r.pon(bola(*p(4.6, 0), 4.9 * t, 3.9 * t, giro), 2.4 * t, piso + .2)
    for k, (v, l) in enumerate(((-2.8, 5.6), (-.95, 7.0), (.95, 6.8), (2.7, 5.4))):
        a = v * abierta * .16
        r.pon(palo(*p(7.4, v), *p(7.4 + l * np.cos(a), v + l * np.sin(a)), 1.12 * t, .88 * t), 1.15 * t, piso + 1.1)
    r.pon(curva([p(2.2, 3.2), p(5.2, 5.6), p(8.8, 6.0)], 1.3 * t, 1.0 * t), 1.3 * t, piso + 1.)
    return r


def barco(r, y=0.):
    r.pon(pol((3, 22 + y), (37, 22 + y), (33.5, 30 + y), (30, 32 + y), (8, 32 + y), (5, 29 + y)), 2.4)
    for k in (25, 28.2):
        r.cava(palo(5.5, k + y, 35, k + y, .35), .8)
    return r


def estrella(x, y, a, b, n=5, giro=-np.pi / 2):
    return pol(*[(x + (a if k % 2 == 0 else b) * np.cos(giro + k * np.pi / n), y + (a if k % 2 == 0 else b) * np.sin(giro + k * np.pi / n)) for k in range(2 * n)])


def espada(r, x1, y1, x2, y2, ancho=2.6, piso=0.):
    """Del pomo a la punta."""
    v = np.array([x2 - x1, y2 - y1], f32)
    l = np.hypot(*v)
    v /= l
    u = np.array([-v[1], v[0]])
    p = lambda a, b: tuple(np.array([x1, y1]) + v * a + u * b)
    r.pon(palo(*p(0, 0), *p(.28 * l, 0), .95), 1.1, piso)
    r.pon(bola(*p(0, 0), 1.9), 1.8, piso)
    r.pon(pol(p(.27 * l, -ancho * .8), p(.86 * l, -ancho * .62), p(l, 0), p(.86 * l, ancho * .62), p(.27 * l, ancho * .8)), 1.9, piso, ancho * .85)
    r.pon(palo(*p(.27 * l, -ancho * 2.1), *p(.27 * l, ancho * 2.1), 1.25), 1.6, piso + .5)
    return r


def lanza(r, x1, y1, x2, y2, piso=0.):
    v = np.array([x2 - x1, y2 - y1], f32)
    v /= np.hypot(*v)
    u = np.array([-v[1], v[0]])
    e = np.array([x2, y2])
    r.pon(palo(x1, y1, x2, y2, .85), 1., piso)
    r.pon(pol(tuple(e - v * 1.5), tuple(e + v * .8 + u * 1.9), tuple(e + v * 6), tuple(e + v * .8 - u * 1.9)), 1.4, piso + .3)
    return r


def ojo(r, x=20, y=17, t=1.):
    r.pon(pol(*[(x + t * 18 * np.cos(a), y - t * 9.5 * np.sin(a) * abs(np.sin(a)) ** .35) for a in np.linspace(0, 2 * np.pi, 41)[:-1]]), 2.4)
    r.cava(pol(*[(x + t * 14.4 * np.cos(a), y - t * 6.7 * np.sin(a) * abs(np.sin(a)) ** .35) for a in np.linspace(0, 2 * np.pi, 41)[:-1]]), 1.7, .8)
    r.pon(bola(x, y, 5.6 * t), 2.6, .7)
    r.cava(bola(x, y, 2.3 * t), 2.2, .7)
    return r


def moneda(r, x, y, t=3.4, piso=0.):
    r.pon(bola(x, y, t), 1.4, piso)
    r.cava(np.minimum(bola(x, y, t * .72), .5 - bola(x, y, t * .72)), .5, .3)
    return r


# ---------- las figuras

def corona(r):
    r.pon(pol((5, 27), (3, 9), (11.5, 17), (20, 4.5), (28.5, 17), (37, 9), (35, 27)), 1.9)
    r.pon(palo(6, 28, 34, 28, 2.7), 2.3, .5)
    for x, y in ((3, 8), (20, 4.2), (37, 8)):
        r.pon(bola(x, y, 2.6), 2.4, .6)
    for x in (11, 20, 29):
        r.cava(bola(x, 28, 1.2), 1.2)
    return r


def martillo(r):
    r.pon(palo(20, 14, 20, 32, 1.9, 2.2), 1.9)
    r.pon(pol((7, 4), (28, 4), (35, 9.5), (28, 14.5), (7, 14.5)), 2.8, .8)
    r.cava(palo(12, 4, 12, 15, .45), .9)
    return r


def bandera(r):
    r.pon(palo(7, 4, 7, 32, 1.6), 1.7, .4)
    r.pon(bola(7, 3.2, 2.4), 2.2, .6)
    r.pon(pol((8, 6), (14, 4.6), (20, 6.4), (27, 9), (36, 7), (32, 13.5), (36, 20.5), (27, 22), (20, 19.5), (14, 18), (8, 19.5)), 1.8)
    r.cava(curva([(15, 6), (16.5, 11), (15, 17)], .6), .8, 1.2)
    r.cava(curva([(25, 9), (26.5, 14), (25, 20)], .6), .8, 1.2)
    r.pon(bola(7, 32, 5, 1.8), 1.4)
    return r


def soldado(r):
    """Alerta y atacar: uno con su lanza y su escudo."""
    hombre(r, 18, 33, 31, brazos=((-.30, .40), (.20, .50)), pies=((-.20, 1.), (.17, 1.)))
    lanza(r, 8.5, 33, 8.5, 6.5, 1.4)
    r.pon(bola(26, 18.5, 6.6, 7.4), 2., 2.2)
    r.pon(bola(26, 18.5, 2.), 1.6, 4.)
    return r


def promueve(r):
    r.pon(estrella(20, 18, 17, 7.2), 4.4, 0, 7.)
    return r


def degrada(r):
    return espada(r, 5, 30, 35, 4, 2.9)


def medalla(r):
    r.pon(pol((10, 1), (30, 1), (27, 9), (20, 12), (13, 9)), 1.4)
    for x in (15.6, 24.4):
        r.cava(palo(x, 1, x + (20 - x) * .3, 10, .45), .8)
    r.pon(np.minimum(bola(20, 21.5, 12), 1e9), 1.6, .3, 1.8)
    r.cava(np.minimum(bola(20, 21.5, 9.9), .7 - bola(20, 21.5, 9.9)), .8, .4)
    r.pon(estrella(20, 21.8, 8.6, 3.7), 2.2, 1.6, 3.)
    return r


def torre(r, x, y, w, h, piso=0.):
    r.pon(caja(x, y - h / 2, w, h), 1.7, piso)
    r.pon(caja(x, y - h, w + 3, 4.6), 1.5, piso + .7)
    for k in (-1, 0, 1):
        r.pon(caja(x + k * (w + .2) / 2.6, y - h - 3.4, 2.9, 3.6), 1.3, piso + .7)
    r.cala(np.maximum(caja(x, y - 2.6, 4.2, 5.4), bola(x, y - 5.6, 2.1)))
    return r


def al_fuerte(r):
    torre(r, 29, 33, 14, 21)
    hombre(r, 9, 33, 25, brazos=((-.24, .50), (.34, .40)), pies=((-.24, .98), (.20, 1.)))
    return r


def descubierto(r):
    """Dejar de espiar: el ojo tachado."""
    ojo(r)
    for a, b in (((6, 4), (34, 30)), ((34, 4), (6, 30))):
        r.pon(palo(*a, *b, 1.9), 1.9, 2.6)
    return r


def corre(r):
    """Pasarse sin avisar: se va corriendo."""
    return hombre(r, 20, 33, 31, brazos=((-.38, .44), (.36, .30)), pies=((-.42, .84), (.26, 1.)), cabeza=.04)


def saluda(r):
    """Pasarse avisando: los brazos en alto."""
    return hombre(r, 20, 33, 29, brazos=((-.36, -.06), (.36, -.06)), pies=((-.15, 1.), (.15, 1.)))


def desembarca(r):
    r.pon(palo(3, 32, 37, 22, 1.8), 1.7)
    r.pon(pol((30, 2), (38, 2), (38, 21), (32, 23)), 1.7)
    for y in (7, 12, 17):
        r.cava(palo(30, y, 38, y, .4), .8)
    hombre(r, 15, 27, 25, brazos=((-.34, .46), (.32, .40)), pies=((-.26, 1.03), (.25, .90)), piso=.8)
    return r


def zarpa(r):
    barco(r)
    r.pon(palo(20, 2, 20, 23, 1.1), 1.2)
    r.pon(pol((8, 4), (32, 4), (34.5, 11), (32, 19), (8, 19), (10.5, 11)), 2.2, .6, 3.4)
    return r


def astillero(r):
    """Construir un barco: el casco, alto de proa, y el martillo encima."""
    r.pon(pol((2, 18), (9, 21), (31, 21), (38.5, 15.5), (35, 25), (29.5, 32), (10, 32), (5, 27)), 3.4)
    r.cava(curva([(5, 24.6), (14, 26.2), (27, 26.2), (35, 22.6)], .55), 1.1)
    r.pon(palo(13, 17.4, 23.6, 8.4, 1.7, 1.5), 1.8, .8)
    r.pon(caja(24.6, 8.2, 13.2, 6.8, .86), 2.8, 1.6)
    return r


def yunque(r):
    r.pon(pol((3, 19), (37, 17), (30, 23), (25, 25), (25, 28), (31, 32.5), (10, 32.5), (15, 28), (15, 25), (8, 24)), 2.2)
    r.pon(palo(20, 8, 37, 3, 1.4), 1.5, .5)
    r.pon(caja(15.5, 9.2, 13, 9, -.28), 2.4, 1.)
    return r


def camello(r):
    """El bactriano de la caravana: la cabeza sale de la misma tabla que la suya, bastante más grande para que se lea en un botón."""
    largo, nuca, ojo = 10.0, 28.6, 7.4
    en = lambda x, z: (nuca + largo * x, ojo + largo * (.10 * (x - .5) - z))
    for a, b, c, piso in ((8.6, 6.8, 7.2, 0.), (24.6, 25.8, 25.2, 0.), (11.8, 11.4, 12.2, .8), (21.2, 20.6, 20.8, .8)):      # las de atrás, y las de adelante encima
        r.pon(curva([(a, 18.5), (b, 25.4), (c, 31.8)], 2.5 if a < 15 else 2.1, 1.0), 1.5, piso)
        r.pon(palo(b + .1, 25.4, b + .2, 25.8, 1.45), 1.5, piso + .1)      # la rodilla
        r.pon(palo(c, 32.3, c + 1.3, 32.5, 1.05, .9), 1.2, piso + .2)
    r.pon(bola(16.4, 17.2, 10.8, 5.3), 3., .6)
    r.pon(curva([(11.4, 14.0), (10.8, 10.4), (10.2, 7.6)], 4.6, 1.9), 2.6, .9).pon(curva([(20.0, 14.0), (20.2, 9.8), (19.7, 6.8)], 4.4, 1.8), 2.6, .9)
    r.pon(curva([(23.5, 17.0), (28.0, 19.6), (31.4, 17.4), (32.0, 12.6), (31.4, 8.6)], 3.7, 2.5), 2.5, .8)
    r.pon(pol(*[en(x, a) for x, a, *_ in PERFIL], *[en(x, b) for x, _, b, *_ in PERFIL[::-1]]) + .45, 1.9, 1.5)
    r.pon(bola(*en(.89, -.065), 1.35, 1.5), 1.5, 1.6)                 # el labio, que no termina en punta
    r.pon(palo(*en(.20, .12), *en(.05, .33), 1.0, .55), 1., 2.2)      # la oreja
    r.pon(bola(*en(.22, .17), 1.5, .95), 1., 1.9)                     # el copete
    r.pon(curva([(30.6, 12.4), (30.6, 17.2), (28.6, 20.4)], 1.0, .5), 1., 2.)      # la melena de la garganta
    r.cava(bola(*en(.50, .02), .60, .46), 1.3).cava(palo(*en(.985, -.10), *en(.76, -.075), .16), .8).cava(palo(*en(.85, .03), *en(.93, -.01), .18), .7)
    r.pon(curva([(6.4, 14.6), (4.6, 18.4), (4.9, 22.6)], .8), .8, .3).pon(bola(4.9, 23.6, 1.0, 1.5), .9, .3)
    return r


def patrulla(r):
    for x, p in ((29, 0.), (20, .9), (11, 1.8)):
        hombre(r, x, 33 - (29 - x) * .04, 25, brazos=((-.18, .50), (.20, .36)), pies=((-.18, .98), (.19, 1.)), piso=p)
        lanza(r, x + 5.4, 26, x + 5.4, 6, p + .8)
    return r


def telescopio(r):
    r.pon(palo(20, 16, 11, 32, 1.4), 1.4).pon(palo(20, 16, 29, 32, 1.4), 1.4).pon(palo(20, 16, 20, 32.6, 1.4), 1.4, .4)
    r.pon(palo(6, 19.5, 18, 14, 2.6), 2.2, .8)
    r.pon(palo(16, 15, 28, 9.4, 3.5), 2.8, 1.2)
    r.pon(palo(27, 9.8, 34.6, 6.4, 4.5), 3.2, 1.6)
    return r


def salen(r):
    """Movilizar: uno que sale, y la flecha de para dónde."""
    hombre(r, 12, 33.4, 32, brazos=((-.26, .50), (.26, .44)), pies=((-.24, .97), (.22, 1.)))
    r.pon(pol((22, 13.4), (29, 13.4), (29, 7.6), (39, 17.4), (29, 27.2), (29, 21.4), (22, 21.4)), 2.8, .3)
    return r


def invoca(r):
    hombre(r, 20, 33, 25, brazos=((-.40, .02), (.40, .02)), pies=((-.12, 1.), (.12, 1.)))
    for a in (-1.15, -.6, 0, .6, 1.15):
        x, y = 20 + 13 * np.sin(a), 13 - 9 * np.cos(a)
        if abs(a) != .6:
            r.pon(palo(x, y, 20 + 17.5 * np.sin(a), 13 - 12 * np.cos(a), .9), 1.)
    return r


def regala(r):
    """Subvención: la mano abierta con las monedas."""
    r.pon(curva([(0, 27), (9, 25.5), (20, 28.5), (31, 26), (38, 21.5)], 3.4, 1.5), 2.4)
    r.pon(palo(12, 24.5, 22, 23.6, 2., 1.5), 1.6, .9)
    r.pon(bola(14, 28, 8, 4.4), 2.4, .2)
    for x, y in ((16, 15), (26, 13), (21, 5.4)):
        moneda(r, x, y, 4.2, .4)
    return r


def cobra(r):
    """Cobrar impuestos: la bolsa atada, llena, y lo que ya se juntó al pie."""
    r.pon(np.maximum(bola(17, 23, 14, 10.6), pol((11, 15), (23, 15), (21, 9), (13, 9))), 5.4, 0, 8.)
    r.pon(pol((9.4, 2.4), (14, 4.6), (17, 2.), (20, 4.6), (24.6, 2.4), (21.4, 10), (12.6, 10)), 2.2, .6)
    r.pon(palo(11.6, 10.6, 22.4, 10.6, 1.7), 1.7, 2.6)
    for x, y, p in ((33, 29.6, 1.), (33, 25.6, 1.8), (33, 21.6, 2.6)):
        r.pon(bola(x, y, 6.6, 3.5), 1.6, p + 2.)
    return r


def recluta(r):
    """El que se alista, y la mesa."""
    hombre(r, 8.5, 33, 28, brazos=((-.24, .52), (.32, .42)), pies=((-.15, 1.), (.15, 1.)))
    hombre(r, 31.5, 33, 28, brazos=((-.32, .42), (.24, .52)), pies=((-.15, 1.), (.15, 1.)))
    r.pon(caja(20, 20.4, 15, 3.6), 1.4, 1.4)
    r.pon(palo(15, 22, 14, 32.4, 1.2), 1.2, .6).pon(palo(25, 22, 26, 32.4, 1.2), 1.2, .6)
    return r


def entrena(r):
    hombre(r, 9.5, 33, 31, brazos=((-.24, .52), (.52, .24)), pies=((-.18, 1.), (.17, 1.)))
    for x, p in ((36, 0.), (30.4, .5), (24.6, 1.)):
        hombre(r, x, 33, 17.5, brazos=((-.18, .52), (.18, .52)), pies=((-.12, 1.), (.12, 1.)), piso=p)
    return r


def toma(r):
    """Tomar el edificio: la llave."""
    r.pon(bola(9.5, 17, 8.4), 2.4)
    r.cala(bola(9.5, 17, 4.))
    r.pon(palo(17, 17, 36, 17, 1.9), 2.)
    r.pon(caja(33.6, 21.6, 3.8, 8.4), 1.7).pon(caja(27, 20.8, 3.4, 6.6), 1.7)
    r.pon(palo(18.6, 13.4, 18.6, 20.6, 1.2), 1.3, .5)
    return r


def cambia(r):
    """Cambiar de producción: las flechas en ronda."""
    for a in (0, np.pi):
        c = lambda t, d=12.: (20 + d * np.cos(a + t), 17 + d * np.sin(a + t))
        r.pon(curva([c(t) for t in np.linspace(-2.75, -.75, 6)], 2.5), 2.1)
        r.pon(pol(c(-.95, 18.2), c(-.95, 5.8), c(-.05, 12.4)), 2.1, .5)
    return r


def puñal(r):
    espada(r, 6, 4, 34, 31, 2.4)
    return r


def cancela(r):
    r.pon(palo(8, 5, 32, 29, 3.), 2.4).pon(palo(32, 5, 8, 29, 3.), 2.4, .4)
    return r


def llave(r):
    """Pedir reparación: la llave de tuercas."""
    r.pon(palo(11, 25, 29, 9, 2.7), 2.2)
    for x, y, a in ((8.6, 27, 2.415), (31.4, 7, -.727)):
        c, s = np.cos(a), np.sin(a)
        r.pon(bola(x, y, 6.6), 2.4)
        r.cala(caja(x + 4.2 * c, y + 4.2 * s, 7.4, 4.4, a))
    return r


def bomba(r):
    """Demoler, como en el 2D."""
    r.pon(bola(18, 21, 12), 6.5)
    r.pon(caja(26, 11.6, 6.6, 4.4, .72), 1.7, .8)
    r.pon(curva([(27.6, 10), (31, 5.6), (36, 5.4)], 1.0), 1.1)
    r.pon(estrella(36.4, 5, 3.6, 1.4, 4), 1.2, .5)
    return r


def monedas(r):
    """Vender."""
    for k, (x, n) in enumerate(((11, 4), (28, 6))):
        for j in range(n):
            r.pon(bola(x, 30 - j * 3.6, 8.6, 3.5), 1.5, j * .9)
        r.cava(np.minimum(bola(x, 30 - (n - 1) * 3.6, 6.2, 2.2), .45 - bola(x, 30 - (n - 1) * 3.6, 6.2, 2.2)), .6, .3)
    return r


def cura(r):
    mano(r, 7, 8, .72, 1, .92, .6, .9)
    mano(r, 33, 8, np.pi - .72, -1, .92, .6, .9)
    r.pon(estrella(20, 26.6, 7.2, 2.8, 4), 2.2, 1.)
    return r


def anima(r):
    """Más combate: la espada con sus rayos."""
    espada(r, 20, 32, 20, 3, 2.7, .6)
    for a, b in (((9, 9), (4, 6)), ((8.6, 16), (2.6, 16)), ((31, 9), (36, 6)), ((31.4, 16), (37.4, 16))):
        r.pon(palo(*a, *b, 1.4, .9), 1.4)
    return r


def mente(r):
    r.pon(np.maximum(bola(18, 13.5, 12.4, 11.6), pol((10, 20), (27, 18), (29, 21), (26.4, 23), (27, 27.6), (21, 28), (21, 33), (9, 33))), 3.4)
    r.pon(pol((28.6, 13), (32.4, 19.4), (28, 20)), 1.4, .6)
    for k in range(3):
        a = np.linspace(.3 + k, 3.9 + k, 6)
        r.cava(curva([(17.5 + (7.4 - 2.5 * k) * np.cos(t), 12.6 + (6.8 - 2.3 * k) * np.sin(t)) for t in a], .6), 1.1, .6)
    return r


def nube(r):
    r.pon(np.max([bola(11, 12, 7), bola(20, 9, 8), bola(29, 12, 7), palo(10, 15, 30, 15, 3.4)], 0), 3.2)
    return r


def lluvia(r):
    nube(r)
    for x, y in ((9, 22), (17, 24), (25, 22), (33, 24)):
        r.pon(palo(x, y, x - 3, y + 7, 1., 1.3), 1.3)
    return r


def tornado(r):
    for k, (x, y, w) in enumerate(((20, 5, 16), (21.4, 11, 12.4), (20, 16.6, 9), (17.6, 21.8, 6.2), (17, 26.6, 3.8), (19, 31, 2.))):
        r.pon(bola(x, y, w, 3.5 - k * .22), 1.9, (5 - k) * .5)
    return r


def esfinge(r):
    """El poder egipcio: gente."""
    for x, p in ((8, 0.), (32, 0.), (20, 1.)):
        hombre(r, x, 33, 28 if x == 20 else 25, brazos=((-.24, .52), (.24, .52)), pies=((-.14, 1.), (.14, 1.)), piso=p)
    return r


def elefante(r):
    """El poder mogol."""
    r.pon(bola(20, 13, 10, 10.6), 3.2, .4)
    r.pon(bola(6.8, 13, 6.4, 9.4), 1.7).pon(bola(33.2, 13, 6.4, 9.4), 1.7)
    r.pon(curva([(20, 15), (20.4, 23), (19, 29), (24, 32), (27.4, 29)], 3.8, 1.6), 2.4, 1.6)
    for l in (-1, 1):
        r.pon(curva([(20 + l * 5.4, 21), (20 + l * 8, 27), (20 + l * 12, 28)], 1.6, .7), 1.4, 1.2)
        r.cava(bola(20 + l * 5, 11.5, 1.2), 1.6)
    return r


def escudo(r):
    """El poder zulú: el escudo de cuero y las lanzas."""
    lanza(r, 5, 31, 32, 5.5)
    lanza(r, 35, 31, 8, 5.5)
    r.pon(bola(20, 17.5, 9.4, 16), 2.4, 1.4)
    r.pon(palo(20, 3, 20, 32, .8), 1., 3.4)
    for y in (9, 13.2, 17.4, 21.6, 25.8):
        for x in (15.6, 24.4):
            r.cava(palo(x - 1.5, y, x + 1.5, y, .8), 1., .5)
    return r


def pico(r):
    r.pon(palo(20, 8, 20, 32, 1.8, 2.1), 1.9)
    r.pon(np.minimum(bola(20, 21, 19, 18), -bola(20, 25, 21, 16.6)), 2., .8)
    r.z = np.where((Y > 17) & (np.abs(X - 20) > 2.4), 0, r.z)
    r.m = np.where((Y > 17) & (np.abs(X - 20) > 2.4), np.minimum(r.m, 17 - Y), r.m)
    return r


def engranaje(r):
    for k in range(10):
        a = k * np.pi / 5
        r.pon(caja(20 + 13.4 * np.cos(a), 17 + 13.4 * np.sin(a), 5.4, 5., a), 1.8)
    r.pon(bola(20, 17, 12.8), 2.2)
    r.cala(bola(20, 17, 4.4))
    r.cava(np.minimum(bola(20, 17, 9.4), .8 - bola(20, 17, 9.4)), .8, .4)
    return r


# ---------- los bienes, en color: lo que se saca de una mina y lo que se hace con eso

BARRO = [(34, 10, 4), (98, 36, 14), (168, 76, 30), (222, 136, 70), (252, 208, 142)]
TIERRA = [(26, 16, 10), (84, 50, 30), (140, 92, 58), (190, 140, 96), (232, 200, 160)]
MALAQUITA = [(4, 34, 22), (12, 92, 56), (34, 158, 92), (98, 212, 138), (204, 250, 214)]
HIERRO = [(12, 13, 17), (48, 52, 60), (94, 100, 112), (152, 160, 174), (226, 232, 242)]
COBRE = [(40, 10, 4), (124, 42, 18), (202, 88, 40), (246, 150, 84), (255, 228, 188)]
ACERO = [(14, 16, 26), (52, 58, 82), (100, 110, 142), (160, 172, 202), (236, 242, 252)]


def todo(r, colores, brilla=0.):
    r.tintes.append((np.ones(X.shape, f32), colores, brilla))
    return r


def torneado(r, d, x, ancho, alto=5., piso=0.):
    """Algo redondo visto de costado: sube hacia su eje."""
    z = piso + alto * np.sqrt(np.clip(1 - ((X - x) / ancho) ** 2, 0, 1))
    r.z = np.where(d > 0, np.maximum(r.z, z), r.z)
    r.m = np.maximum(r.m, d)
    return r


def piedras(r, puntas):
    """Pedazos de mineral, con sus caras planas."""
    for piso, alto, puntos, (cx, cy) in puntas:
        d = pol(*puntos)
        cara = np.full(X.shape, 1e9, f32)
        for (x1, y1), (x2, y2) in zip(puntos, puntos[1:] + puntos[:1]):      # una pirámide despuntada: cada lado, una cara
            l = np.hypot(x2 - x1, y2 - y1)
            borde = np.abs((X - x1) * (y2 - y1) - (Y - y1) * (x2 - x1)) / l
            cara = np.minimum(cara, borde / max(abs((cx - x1) * (y2 - y1) - (cy - y1) * (x2 - x1)) / l, .5))
        r.z = np.where(d > 0, np.maximum(r.z, piso + alto * np.minimum(cara, .72)), r.z)
        r.m = np.maximum(r.m, d)
    return r


def arcilla(r):
    """Terrones: bollos desparejos, uno arriba de los otros."""
    r.pon(bola(12, 23, 9.4, 9., .2), 6., 0, 8.).pon(bola(27, 24, 10., 8.4, -.2), 6., .4, 8.).pon(bola(19.4, 12, 10.4, 8.8, -.3), 6.5, 2., 8.)
    r.z += .55 * borrosa(ruido(*X.shape, 1.8), .5 * D) * (r.z > 0)
    return todo(r, BARRO, .16)


MENA = [(0., 8., [(4, 23), (9, 10), (18, 4), (25, 12), (23, 26), (12, 31)], (15, 15)), (1., 8., [(20, 15), (27, 6), (35, 14), (36, 25), (27, 30), (19, 26)], (28, 17)),
        (4., 5.5, [(10, 26), (17, 21), (26, 24), (27, 31.4), (15, 33)], (18, 27))]


def mena_de_cobre(r):
    piedras(r, MENA)
    todo(r, TIERRA)
    veta = np.max([bola(24, 12, 7.4, 5.4, .8), bola(33, 21, 4.6, 7.), bola(12, 17, 4.4, 6.6, .5), bola(20, 27.4, 5.6, 3.6)], 0) + 1.3 * borrosa(ruido(*X.shape, 1.4), .3 * D)
    r.tintes.append((suave(-.3, .5, veta), MALAQUITA, .22))
    return r


def mena_de_hierro(r):
    piedras(r, [(p, a * 1.15, [(40 - x, y) for x, y in l], (40 - cx, cy)) for p, a, l, (cx, cy) in MENA])
    return todo(r, HIERRO, .55)


def vasija(r):
    """La arcilla hecha: un cántaro de gajos."""
    torneado(r, bola(20, 20.5, 14.4, 12.8), 20, 15.4, 8.)
    torneado(r, caja(20, 7., 13, 5.), 20, 7.4, 4.6, 2.)
    r.pon(bola(20, 4.4, 8.2, 2.9), 1.6, 5.4)
    for u in (-.82, -.46, 0, .46, .82):
        r.cava(curva([(20 + 6 * u, 9), (20 + 14.6 * u, 20.5), (20 + 8 * u, 32.4)], .55), 1.2, .9)
    todo(r, BARRO, .20)
    r.tintes.append((suave(-.2, .3, bola(20, 4.3, 5.9, 1.6)), [(16, 5, 2)] * 5, 0.))
    return r


def copa(r):
    """El cobre hecho: un vaso alto y lustroso."""
    torneado(r, np.maximum(pol((8.4, 6.5), (31.6, 6.5), (30, 29.6), (10, 29.6)), bola(20, 29.4, 10.2, 3.6)), 20, 12, 8.)
    r.pon(bola(20, 6.4, 11.8, 4.2), 1.2, 7.4)
    todo(r, COBRE, 1.1)
    r.tintes.append((suave(-.2, .3, bola(20, 6.4, 10., 3.)) * (.5 + .5 * suave(28, 12, X)), [(58, 18, 6)] * 5, 0.))
    return r


def jarro(r):
    """El hierro hecho: un jarro recto, con su asa y dos aros."""
    r.pon(np.minimum(bola(27, 19.6, 9.6, 9.4), -bola(27, 19.6, 5.6, 5.6)), 2.6)
    torneado(r, caja(14.6, 19, 23, 25.6), 14.6, 12.4, 8.)
    for y in (12, 27.4):
        r.pon(palo(3.8, y, 25.4, y, 1.3), 1.2, 6.6)
    r.pon(bola(14.6, 6.2, 12.2, 4.2), 1.6, 7.)
    todo(r, ACERO, .75)
    r.tintes.append((suave(-.2, .3, bola(14.6, 6.2, 9.9, 2.7)), [(18, 20, 30)] * 5, 0.))
    return r


# ---------- lo que va sobre el mapa: al lado de la flecha del mouse, y en el nudo de un enlace. A 26 puntos, así que gruesas

def ataca(r):
    """Dos espadas cruzadas."""
    espada(r, 5, 31.4, 35, 2.6, 3.4)
    espada(r, 35, 31.4, 5, 2.6, 3.4, 1.6)
    return r


def vigila(r):
    """El ojo del espía, para su insignia: con la pupila negra, que se vea a 17 puntos."""
    r.pon(pol(*[(20 + 18.6 * np.cos(a), 17 - 11.4 * np.sin(a) * abs(np.sin(a)) ** .35) for a in np.linspace(0, 2 * np.pi, 41)[:-1]]), 2.4)
    r.cava(pol(*[(20 + 14.6 * np.cos(a), 17 - 8. * np.sin(a) * abs(np.sin(a)) ** .35) for a in np.linspace(0, 2 * np.pi, 41)[:-1]]), 2.0, .8)
    r.pon(bola(20, 17, 6.8), 2.8, .7)
    r.cala(bola(20, 17, 3.2))
    return r


def entra(r):
    """Una casa con su puerta, y la flecha que va para adentro."""
    r.pon(caja(24, 24, 23, 18.6), 2.2)
    r.cala(np.maximum(caja(24, 27.6, 9.6, 12), bola(24, 21.6, 4.8)))
    r.pon(pol((8, 16.6), (24, 1.6), (40, 16.6)), 2.6, 1.2)
    r.pon(pol((0, 22.6), (10.4, 22.6), (10.4, 17.4), (22.4, 26), (10.4, 34), (10.4, 29.4), (0, 29.4)), 2.8, 2.4)
    return r


def mueve(r):
    """La flecha que baja al suelo, y el lugar."""
    r.pon(np.minimum(bola(20, 27, 16.4, 6.4), -bola(20, 27, 11.4, 3.4)), 1.7)
    r.pon(pol((15.4, 1), (24.6, 1), (24.6, 13), (32, 13), (20, 27.4), (8, 13), (15.4, 13)), 3., 1.6)
    return r


def prohibido(r):
    aro = np.minimum(bola(20, 17, 15.6), -bola(20, 17, 10.4))
    r.pon(palo(11.4, 8.4, 28.6, 25.6, 2.6), 2.2).pon(aro, 2.4, .4)
    return r


def _eslabon(r, x, y, giro, piso):
    c, s = np.cos(giro), np.sin(giro)
    u, v = (X - x) * c + (Y - y) * s, -(X - x) * s + (Y - y) * c
    d = np.hypot(u - np.clip(u, -4.6, 4.6), v)
    r.pon(2.5 - np.abs(d - 5.2), 2.3, piso)


def enlace(r):
    """Dos eslabones: la mitad de uno pasa por arriba del otro."""
    _eslabon(r, 13.2, 22.2, -.62, 0.)
    _eslabon(r, 26.8, 11.8, -.62, 1.3)
    return r


def cortado(r):
    """La cadena abierta: cada eslabón por su lado."""
    _eslabon(r, 11., 23.4, -.62, 0.)
    _eslabon(r, 29., 10.6, -.62, 0.)
    for a, b in (((12., 3.4), (15.6, 10.)), ((28., 30.6), (24.4, 24.))):
        r.pon(palo(*a, *b, 1.6), 1.6)
    return r


FIGURAS = dict(corona=corona, martillo=martillo, bandera=bandera, soldado=soldado, estrella=promueve, espada=degrada, medalla=medalla, al_fuerte=al_fuerte, tachado=descubierto, corre=corre,
               saluda=saluda, desembarca=desembarca, zarpa=zarpa, astillero=astillero, yunque=yunque, camello=camello, patrulla=patrulla, telescopio=telescopio, salen=salen,
               invoca=invoca, regala=regala, cobra=cobra, recluta=recluta, entrena=entrena, toma=toma, cambia=cambia, punal=puñal, cancela=cancela, llave=llave, bomba=bomba,
               monedas=monedas, cura=cura, anima=anima, mente=mente, lluvia=lluvia, tornado=tornado, gente=esfinge, elefante=elefante, escudo=escudo, pico=pico, engranaje=engranaje, ojo=ojo,
               ataca=ataca, vigila=vigila, entra=entra, mueve=mueve, prohibido=prohibido, enlace=enlace, cortado=cortado,
               bien_1=arcilla, bien_2=mena_de_cobre, bien_3=mena_de_hierro, bien_4=vasija, bien_5=copa, bien_6=jarro)
pide = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
for nombre, f in FIGURAS.items():
    if not pide or nombre in pide:
        f(Relieve()).guardar(nombre)
