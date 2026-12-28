"""Pinta las telas, los escudos, los metales y lo chico (testas, sogas, hojas).
El color del reino va en el alfa; los dibujos, en lino crudo: cruces, ondas y puntos, como en el tapiz de Bayeux. Ni leones ni oro.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import numpy as np

from atlas import COMETA, REG
from lienzo import G, cuadricula, f32, material, mez, n01, rampa, rgb, ruido, suave, tam
from pintar_madera import _veta_ancha
from pintar_piedra import facetas


def _trama(h, w, p=3.0):
    Y, X = np.mgrid[0:h, 0:w].astype(f32)
    a, b = np.sin(X * 2 * math.pi / p), np.sin(Y * 2 * math.pi / p)
    return .5 * (a * (np.sin(Y * math.pi / p) > 0) + b * (np.sin(Y * math.pi / p) <= 0)), Y, X


CRUDO = rgb(210, 197, 166)      # lino sin teñir: el único otro color de las telas y los escudos
LANA = rgb(44, 32, 25)          # y el ribete, de lana parda casi negra. Es lo que recorta al reino amarillo contra la paja y el lino, y al pardo contra la madera


# ---------- los dibujos: distancia en píxeles, negativa adentro ----------
def _cruz(X, Y, r, a, abre=.35):
    """Cruz de brazos que se abren hacia la punta."""
    x, y = np.abs(X), np.abs(Y)
    brazo = lambda p, q: np.maximum(p - r, q - a - abre * np.maximum(p - a, 0))
    return np.minimum(brazo(x, y), brazo(y, x))


def _punto(X, Y, r):
    return np.hypot(X, Y) - r


def _tinta(d, borde=1.2):
    return suave(borde, -borde, d)


def _entre(d, a, b):
    """Una raya: donde la distancia está entre a y b."""
    return suave(a - 1, a + 1, d) * suave(b + 1, b - 1, d)


# ---------- telas ----------
def _tela(L, reg, dibujo=None, acostada=True, sucio=1.0, plie=1.0, todo_crudo=False, costuras=(), gasta=.55, ribete=None):
    """Lino teñido del color del reino con un dibujo en crudo (1 = crudo) y otro en lana oscura. acostada = lo que cuelga baja hacia +X."""
    h, w = tam(reg)
    tr, Y, X = _trama(h, w, 2.6)
    medio, gde = ruido(h, w, 1.5), ruido(h, w, 2.0)
    pli = ruido(h, w, 1.6, ax=5, ay=.5) if acostada else ruido(h, w, 1.7, ax=1.5)
    lum = .70 + .07 * pli * plie + .05 * medio + .05 * gde + .035 * tr
    alt = 1.9 * pli * plie + .5 * tr
    cr = np.ones((h, w), f32) if todo_crudo else np.zeros((h, w), f32) if dibujo is None else np.clip(dibujo * (1 - .7 * suave(.8, 1.8, ruido(h, w, .9) + .5 * medio)), 0, 1)
    gas = suave(.9, 2.0, ruido(h, w, 1.4)) * .5                                     # lamparones descoloridos
    c = mez(np.repeat(lum[..., None], 3, 2), CRUDO * (.36 + .86 * lum)[..., None], cr)
    c = mez(c, c * rgb(120, 108, 92), gas * (1 - cr) * min(1, 1.6 * gasta))                               # apagado, no rosado: abajo del tinte hay lino sucio
    c = mez(c, c * rgb(178, 168, 150), suave(.0, 1.7, gde + .5 * pli) * .55 * sucio)      # polvo y agua que bajó
    for y0 in costuras:
        cos = suave(1.6, .4, np.abs(Y - y0))
        c = mez(c, c * .62, cos * .8)
        alt += cos * 1.2
    m = np.zeros((h, w), f32) if todo_crudo else (1 - cr) * (1 - gas * gasta)
    if ribete is not None:
        c = mez(c, LANA * (.7 + .45 * lum)[..., None], ribete)
        m = m * (1 - ribete)
    L.poner(reg, c, alt + cr * .8, .95, masc=m, fuerza=.55, ao=.8, radio=4)


@material(1076)
def telas(L):
    # la bandera: x hacia el vuelo. Cruz en crudo cerca del asta, con su filete, y ribete doble: lana por fuera y crudo por dentro
    h, w = tam("tela")
    Y, X = cuadricula(h, w)
    x, y = X - 78, Y - h / 2 + 1.2 * ruido(h, w, 1.4)
    d = _cruz(x, y, 46, 9)
    for sx in (-1, 1):
        for sy in (-1, 1):
            d = np.minimum(d, _punto(x - sx * 30, y - sy * 30, 7))
    bo = np.minimum(np.minimum(Y, h - 1 - Y), w - 1 - X) + .8 * ruido(h, w, 1.4)
    _tela(L, "tela", np.maximum(_tinta(d), _entre(bo, 11, 16)), False, .6, ribete=np.maximum(_entre(d, 0, 4), _entre(bo, -9, 11)))
    # el estandarte, acostado: X baja. Cruz arriba, ondas y puntos al medio, liso abajo
    h, w = tam("pano")
    Y, X = cuadricula(h, w)
    X = X + 1.5 * ruido(h, w, 1.5)
    y = Y - h / 2
    bo = np.minimum(np.minimum(Y, h - 1 - Y), X)
    d = _cruz(X - 84, y, 50, 10)
    for x0 in (176, 262):
        d = np.minimum(d, np.abs(X - x0 - 8 * np.sin(Y / 160 * 2 * math.pi * 2)) - 7)
    for k in (-1, 0, 1):
        d = np.minimum(d, _punto(X - 219, y - 42 * k, 11))
    _tela(L, "pano", np.maximum(_entre(bo, 11, 15), _tinta(d)), ribete=np.maximum(_entre(bo, -9, 11), _entre(d, 0, 4)))
    # el toldo, a franjas que bajan con la caída, con una vuelta de lana en cada costura, a los lados y en el faldón; sin remiendos: de lejos parecían un parche
    h, w = tam("toldo")
    Y, X = cuadricula(h, w)
    d = np.abs(((Y + 1.2 * ruido(h, w, 1.5)) % 56) - 28) - 15
    bo = np.minimum(np.minimum(Y, h - 1 - Y), 352 - X)              # desde 352 es el faldón: obra.toldo()
    _tela(L, "toldo", suave(-1, 1, d), True, 1.2, costuras=(28, 84, 140, 196), ribete=np.maximum(_entre(d, -2.5, 2.5), _entre(bo, -99, 7)))
    _tela(L, "lienzo", None, False, 1.2, todo_crudo=True)


@material(1083)
def manto(L):
    """Las dos telas anchas, sin dibujo: la del reino y la cruda. Empalman consigo mismas en los dos ejes."""
    _tela(L, "manto", None, True, 1.0, 1.1, gasta=0)
    _tela(L, "lona", None, True, 1.4, 1.1, todo_crudo=True)


# ---------- escudos ----------
def _de_cometa(h, w):
    """El contorno de atlas.COMETA, acostado: distancia al borde en píxeles (positiva adentro), largo de 0 a 1 y ancho de -1 a 1."""
    Y, X = cuadricula(h, w)
    u, v = X / (w - 1), (Y - (h - 1) / 2) / (h / 2)
    media = np.interp(u[0], [a for a, _ in COMETA], [b for _, b in COMETA])[None]
    return np.minimum((media - np.abs(v)) * h / 2 * .92, X + 3), u, v


def _escudo(L, reg, crudo, d, tablas, oscuro=None):
    """Tablas forradas en cuero y pintadas: el reino, y en crudo (1) el dibujo. La pintura salta en los cantos y en los tajos."""
    h, w = tam(reg)
    a, t, raj, _ = _veta_ancha(h, w, 5, 5)
    Y, X = cuadricula(h, w)
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.4), ruido(h, w, 1.9)
    mad = rampa(t, [(66, 47, 32), (100, 74, 51), (130, 100, 72), (158, 127, 96)])
    jun = suave(2.2, .6, np.abs((Y + h / tablas / 2) % (h / tablas) - h / tablas / 2))
    lum = np.clip(.68 + .07 * gde + .05 * medio + .04 * fino, .2, .95)
    c = mez(np.repeat(lum[..., None], 3, 2), CRUDO * (.38 + .90 * lum)[..., None], crudo)
    m = 1 - crudo
    if oscuro is not None:
        c = mez(c, rgb(44, 31, 23), oscuro * .85)
        m = m * (1 - oscuro * .85)
    salta = np.clip(suave(1.05, 1.5, .7 * medio + .5 * ruido(h, w, 1.0, ax=4) + .8 * suave(16, 4, d)), 0, 1)
    taj = np.zeros((h, w), f32)
    for _ in range(max(2, int(h * w / 16000))):              # tajos de espada
        cx, cy, an, la = G.uniform(.05, .8) * w, G.uniform(.1, .9) * h, G.normal(.8, .5), G.uniform(14, 44)
        p, q = (X - cx) * math.cos(an) + (Y - cy) * math.sin(an), -(X - cx) * math.sin(an) + (Y - cy) * math.cos(an)
        taj = np.maximum(taj, suave(2.0, .5, np.abs(q)) * suave(la, la * .6, np.abs(p)))
    salta = np.maximum(salta, taj)
    c = mez(c, mad, salta * .9)
    m = m * (1 - salta * .95)
    c = c * (1 - .42 * jun)[..., None]
    c = mez(c, c * rgb(158, 136, 106), suave(.6, 1.05, X / w + .15 * medio) * .5)
    L.poner(reg, c, .5 * medio + .3 * fino - 2.2 * jun - 1.6 * salta - 3 * taj + .3 * a, .80, masc=np.clip(m, 0, 1), fuerza=.7, ao=.8, radio=5)


@material(1086)
def escudon(L):
    """El gigante del fuerte: cruz ondeada en crudo con cuatro puntos y un aro, sobre el color del reino."""
    h, w = tam("escudon")
    d, u, v = _de_cometa(h, w)
    X, Y = (u - .37) * w, v * h / 2
    r, a = np.hypot(X, Y), np.arctan2(Y, X)
    cr = _tinta(r - 48, 2)
    for k in range(4):
        b = (a - math.pi / 2 * k + math.pi) % (2 * math.pi) - math.pi
        dl, dp = r * np.cos(b), r * np.sin(b)
        cr = np.maximum(cr, suave(2, -2, np.abs(dp + 6 * np.sin(dl / 21)) - 12 - 14 * suave(32, 190, dl)) * (dl > 0))
        b = math.pi / 4 + math.pi / 2 * k
        cr = np.maximum(cr, _tinta(_punto(X - 100 * math.cos(b), Y - 88 * math.sin(b), 16), 2))
    cr = np.maximum(cr, suave(2, -2, np.abs(d - 20) - 6))
    _escudo(L, "escudon", cr * .96, d, 7, suave(2, -2, np.abs(r - 48) - 3))


@material(1079)
def escudos(L):
    # los de la guardia: uno partido por una onda, el otro con dos ondas y puntos
    h, w = tam("cometa")
    d, u, v = _de_cometa(h, w)
    o = v * h / 2 + 7 * np.sin(u * 20)
    _escudo(L, "cometa", np.maximum(_tinta(o), suave(1.5, -1.5, np.abs(d - 13) - 4)), d, 4, suave(2.5, 1, np.abs(o)))
    h, w = tam("cometa2")
    d, u, v = _de_cometa(h, w)
    X, Y = u * w, v * h / 2
    e = np.minimum(np.abs(X - 66 - 5 * np.sin(Y / 9)) - 7, np.abs(X - 140 - 5 * np.sin(Y / 9)) - 6)
    for x0, ys in ((103, (-32, 0, 32)), (32, (0,)), (178, (0,))):
        for y0 in ys:
            e = np.minimum(e, _punto(X - x0, Y - y0, 8))
    q = _tinta(e)
    _escudo(L, "cometa2", np.maximum(q, suave(1.5, -1.5, np.abs(d - 9) - 3)), d, 4, np.maximum(_entre(e, 0, 4), _entre(d, 12, 16)))
    # redondo: cuartelado reino / crudo, con tablas, borde de cuero y clavos
    cuero = rgb(82, 58, 38)
    _, _, w, h = REG["escudo"]
    R = w / 2
    Y, X = np.mgrid[0:h, 0:w].astype(f32) + .5 - R
    r, a = np.hypot(X, Y) / R, np.arctan2(Y, X)
    f, g = ruido(h, w, 1.0), ruido(h, w, 1.5)
    rei = suave(-.05, .05, np.sin((a + r * .9) * 2))
    lum = .70 + .07 * g + .05 * f
    jun = suave(1.4, .3, np.abs((X + R) % 28 - 14))
    c = mez(CRUDO * (.35 + .85 * lum)[..., None], np.repeat(lum[..., None], 3, 2), rei)
    ras = suave(1.0, 1.7, ruido(h, w, 1.0, ax=6) + .5 * suave(.6, .9, r))
    c = mez(c, rgb(112, 90, 66), ras * .8)
    bor = suave(.80, .83, r)
    c = mez(c, cuero * (.75 + .3 * lum)[..., None], bor)
    m = rei * (1 - ras * .8) * (1 - bor)
    cl = suave(3.6, 2.4, np.hypot((a % (math.pi / 8) - math.pi / 16) * r * R, r * R - .90 * R))
    c = mez(c, rgb(150, 142, 130), cl)
    c *= (1 - .4 * jun)[..., None]
    L.poner("escudo", c, 2 * bor + 2 * cl - 1.8 * jun + .5 * g - ras, .78 - .2 * cl, metal=cl * .5, masc=m, fuerza=.6, mugre=.2)


# ---------- metal ----------
@material(1087)
def acero(L):
    """Hojas de lanza y de hacha: hierro claro martillado, nervio oscuro al medio, filo afilado arriba y abajo y óxido en la unión (u = 0).
    Con poco metal: con más, refleja el cielo y parece piedra azul."""
    h, w = tam("acero")
    Y, X = cuadricula(h, w)
    v = np.abs(Y / (h - 1) * 2 - 1)
    fino, medio = ruido(h, w, .8), ruido(h, w, 1.3)
    mar = facetas(h, w, 26, .6, .13)                                         # los golpes del martillo
    ox = np.clip(suave(1.0, 2.1, ruido(h, w, 1.2) + .35 * fino + 1.6 * suave(120, 0, X) + .4 * suave(.45, .0, v)), 0, 1)
    ray = ruido(h, w, .7, ay=14) * .5 + ruido(h, w, 1.0, ay=8) * .5            # rayas de la piedra de afilar, atravesadas
    filo = suave(.70, .90, v)
    c = rampa(.38 + .06 * medio + .045 * mar + .07 * ray + .40 * filo - .26 * suave(.14, .0, v), [(58, 57, 56), (100, 99, 97), (142, 141, 138), (186, 185, 181), (238, 237, 233)])
    c = mez(c, rampa(.5 + .2 * medio, [(82, 48, 28), (124, 78, 46), (152, 108, 72)]), ox * .8)
    L.poner("acero", c, .60 * mar + .10 * fino + .25 * ray - 1.0 * ox, .42 + .42 * ox + .10 * n01(medio) - .06 * filo, metal=.30 * (1 - ox), fuerza=.9, ao=.6, radio=4)


@material(1085)
def chapa(L):
    """Chapa clavada, comida por el óxido, con sus remaches: la del portón de la lámina."""
    h, w = tam("chapa")
    Y, X = cuadricula(h, w)
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.4), ruido(h, w, 1.9)
    ox = np.clip(suave(-.9, 1.0, gde + .5 * fino), 0, 1)
    c = mez(rampa(.5 + .16 * medio, [(60, 56, 53), (98, 92, 86), (134, 127, 118)]), rampa(.5 + .18 * medio + .12 * fino, [(72, 44, 28), (114, 73, 45), (148, 102, 65), (172, 130, 90)]), ox * .85)
    c = mez(c, c * rgb(130, 108, 88), suave(.4, 1.8, ruido(h, w, 1.4, ax=.4, ay=6)) * .6)
    b = np.minimum(np.minimum(X, w - 1 - X), np.minimum(Y, h - 1 - Y))
    alt = 1.6 * medio + .8 * fino - 1.8 * ox * n01(fino) + 4 * suave(0, 3, b)
    for y in (22, h / 2, h - 23):
        for x in (22, w / 2, w - 23):
            q = np.hypot(X - x, Y - y)
            alt += 7 * np.sqrt(np.clip(1 - (q / 9) ** 2, 0, 1))
            c = mez(c, rgb(54, 36, 25), np.exp(-((q - 11) / 4) ** 2) * .5)
            c = mez(c, rgb(140, 128, 113), suave(7, 3, q) * .5)
    L.poner("chapa", c, alt, .72 + .2 * ox, metal=.30 * (1 - ox), fuerza=.8, ao=1, radio=5)


@material(1077)
def metales(L):
    h, w = tam("oro")
    z = ruido(h, w, 1.4)
    L.poner("oro", rampa(.5 + .2 * z, [(96, 66, 26), (160, 118, 50), (204, 162, 84), (232, 202, 134)]), z * .8, .42 + .14 * n01(z), metal=.6, fuerza=.4)
    h, w = tam("hierro")          # forjado, casi negro, con óxido
    z, f = facetas(h, w, 15, .6, .18), ruido(h, w, .8)
    ox = suave(-.1, 1.5, ruido(h, w, 1.5))
    c = mez(rampa(.42 + .05 * z + .05 * f, [(44, 42, 41), (76, 72, 69), (114, 109, 103)]), rgb(112, 70, 42) * (.8 + .3 * n01(f))[..., None], ox * .7)
    L.poner("hierro", c, 1.1 * z + .4 * f, .62 + .28 * ox, metal=.35 * (1 - ox), fuerza=.8, ao=.8, radio=4, filo=.2)


# ---------- lo chico ----------
@material(1088)
def cuerda(L):
    """Soga de cáñamo clara, de tres cabos retorcidos: u = a lo largo."""
    h, w = tam("cuerda")
    Y, X = cuadricula(h, w)
    s = (X / 21.33 + Y / 16) % 1                              # 24 vueltas justas a lo largo y 4 a lo ancho
    b = np.sqrt(np.clip(1 - (2 * s - 1) ** 2, 0, 1))
    hilo = np.sin((X / 21.33 - Y / 5.33) * 2 * math.pi) * .5
    c = rampa(.18 + .62 * b + .07 * hilo + .06 * ruido(h, w, 1.2), [(74, 58, 38), (134, 112, 78), (176, 154, 114), (208, 190, 152)])
    L.poner("cuerda", c, 4.5 * b + .6 * hilo, .94, fuerza=.7, ao=.8, radio=4)


@material(1078)
def chicos(L):
    _, _, w, h = REG["testa"]
    Y, X = np.mgrid[0:h, 0:w].astype(f32) - 80
    r = np.hypot(X + 5, Y - 3) + 2.4 * ruido(h, w, 1.8)
    a = np.arctan2(Y, X)
    ani = np.sin(r * 1.15)
    ray = np.zeros((h, w), f32)
    for _ in range(7):
        q = np.abs((a - G.uniform(-3.1, 3.1) + math.pi) % (2 * math.pi) - math.pi) * r
        ray = np.maximum(ray, suave(1.6, .3, q) * suave(8, 22, r) * G.uniform(.5, 1))
    c = rampa(.55 + .15 * ani + .08 * ruido(h, w, 1.3), [(82, 66, 48), (124, 104, 78), (160, 138, 106), (190, 168, 134)])
    c = mez(c, rgb(46, 34, 25), np.maximum(ray * .85, suave(66, 73, np.hypot(X, Y)) * .85))
    L.poner("testa", c, .8 * ani - 3 * ray, .9, fuerza=.6)
    _, _, w, h = REG["soga"]                  # mimbre
    Y, X = np.mgrid[0:h, 0:w].astype(f32)
    col = (X // 14).astype(int) % 2
    v = np.sin((Y + col * 5.5) * math.pi / 5.5) * .5 + .5
    b = np.sin((X % 14) * math.pi / 14)
    c = rampa(.2 + .5 * v * b + .10 * ruido(h, w, 1.2), [(48, 38, 28), (98, 80, 58), (142, 120, 90), (180, 158, 124)])
    L.poner("soga", c, 4 * v * b, .92, fuerza=.7)
    _, _, w, h = REG["hoja"]
    Y, X = np.mgrid[0:h, 0:w].astype(f32)
    ner = suave(1.6, .4, np.abs(((X + Y * .8) % 22) - 11)) * .5 + suave(1.6, .4, np.abs(((X - Y * .8) % 22) - 11)) * .5
    g = ruido(h, w, 1.5)
    c = rampa(.45 + .16 * g + .22 * ner + .15 * (1 - Y / h), [(38, 54, 22), (70, 94, 38), (104, 128, 56), (152, 164, 92)])
    L.poner("hoja", c, g + 1.5 * ner, .8, fuerza=.4)
    _, _, w, h = REG["tierra"]
    g, f = ruido(h, w, 1.1), ruido(h, w, .6)
    c = rampa(.45 + .18 * g + .08 * f, [(44, 32, 22), (70, 52, 36), (96, 73, 50), (124, 98, 70)])
    L.poner("tierra", c, 3 * g + f, .97, fuerza=.6)
    _, _, w, h = REG["hueco"]
    L.poner("hueco", rgb(13, 11, 10) * np.ones((h, w, 1), f32), np.zeros((h, w), f32), .95)
