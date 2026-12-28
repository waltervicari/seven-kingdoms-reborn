"""Los materiales propios del pueblo zulú: una función por franja de datos.py, con el mismo nombre. La semilla es de cada una y no se cambia: así, retocar
una no mueve las demás. arte/etnias/construir.sh zulu texturas:hierba repinta una sola.
Los colores salen de los dibujos del juego: paja crema y miel con las juntas pardas y anaranjadas, cañas casi blancas, barro claro, cueros a manchas.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import numpy as np

import pinturas as P
from lienzo import G, cuadricula, f32, material, mez, n01, rampa, rgb, ruido, suave, tam


@material(4001)
def hierba(L):
    """Paja larga peinada para abajo. Sin capas dibujadas: cada curso del techo toma un pedazo."""
    h, w = tam("hierba")
    # todo sin lo que cambia despacio (corte): si no, cada curso salía de otro color
    pelo, fibra, gruesa = ruido(h, w, .30, ay=26, corte=.05), ruido(h, w, .60, ay=20, corte=.03), ruido(h, w, 1.0, ay=16, corte=.014)
    mechon, medio, gde = ruido(h, w, 1.5, ay=4.5, corte=.008), ruido(h, w, 1.5, corte=.006), ruido(h, w, 2.0)
    c = rampa(.60 + .09 * pelo + .10 * fibra + .055 * gruesa + .045 * mechon + .035 * gde, [(150, 106, 60), (196, 152, 96), (222, 185, 130), (238, 211, 164), (250, 234, 198)])
    c = mez(c, c * rgb(184, 150, 112), suave(1.4, 2.6, -gruesa - .5 * fibra) * .7)
    suelta = suave(1.9, 2.5, ruido(h, w, .55, ax=1.6, ay=7))                # alguna hebra cruzada y clara
    c = mez(c, rgb(250, 236, 200), suelta * .4)
    L.poner("hierba", c, .7 * pelo + 1.1 * fibra + 1.1 * gruesa + 1.2 * mechon + 1.0 * suelta, .95, fuerza=.80, ao=.7, radio=6, filo=.08, mugre=.16)


@material(4002)
def canas(L):
    """Cañas partidas y peladas, una al lado de la otra; algunas más grises, y rendijas negras."""
    h, w = tam("canas")
    Y, X = cuadricula(h, w)
    n = 230
    medio, fino, gde = ruido(h, w, 1.5, ay=3), ruido(h, w, .8, ay=9), ruido(h, w, 2.0)
    x = X * n / w + .10 * ruido(h, w, 1.9, ay=3)
    k, dx = np.floor(x).astype(int) % n, (x % 1) * 2 - 1
    gordo = G.uniform(.74, .97, n)[k]
    lomo = np.sqrt(np.clip(1 - (dx / gordo) ** 2, 0, 1))
    c = rampa(.60 + G.normal(0, .17, n)[k] + .08 * medio + .06 * fino + .05 * gde, [(150, 122, 86), (196, 174, 138), (222, 206, 176), (240, 230, 208)])
    c *= (.50 + .54 * lomo)[..., None]
    c = mez(c, np.broadcast_to(rgb(70, 54, 42), c.shape), suave(.08, .0, lomo))
    L.poner("canas", c, 3.4 * lomo + .4 * fino, .95, fuerza=.80, ao=1.0, radio=5, mugre=.25)


@material(4003)
def mimbre(L):
    """Varas finas tejidas entre estacas, pardas."""
    h, w = tam("mimbre")
    Y, X = cuadricula(h, w)
    medio, fino = ruido(h, w, 1.5), ruido(h, w, .8, ax=6)
    est, fila = w / 64, h / 20
    y = Y / fila + .10 * medio
    j, dy = np.floor(y).astype(int), (y % 1) * 2 - 1
    onda = np.cos(math.pi * (X / est + (j % 2)))
    lomo = np.sqrt(np.clip(1 - (dy / .92) ** 2, 0, 1))
    c = rampa(.52 + G.normal(0, .15, 64)[j % 64] + .10 * medio + .07 * fino, [(58, 36, 22), (112, 74, 46), (156, 112, 72), (192, 152, 106)])
    c *= (.46 + .34 * lomo + .22 * n01(onda, .5))[..., None]
    L.poner("mimbre", c, 3.2 * lomo + 3.0 * onda * lomo + .4 * fino, .90, fuerza=.85, ao=1.1, radio=5, mugre=.3)


@material(4004)
def barro(L):
    P.revoque(L, "barro", [(142, 112, 82), (184, 152, 116), (212, 184, 146), (232, 212, 180)], manchas=.7, grietas=.9, desconchado=(176, 142, 106), relieve=1.8)


def _cuero(L, reg, fondo, mancha, borde):
    """Pelo corto con manchones, y pecas donde termina cada uno: así son las nguni."""
    h, w = tam(reg)
    pelo, medio, fino = ruido(h, w, .8, ax=1.0, ay=4), ruido(h, w, 1.5), ruido(h, w, .9)
    z = ruido(h, w, 2.1, corte=.004) + .10 * medio
    adentro = suave(.22, .32, z)
    pecas = suave(1.15, 1.45, ruido(h, w, .95, corte=.028)) * suave(-.50, .24, z)
    c = np.broadcast_to(rgb(*fondo), (h, w, 3)) * (1 + .05 * pelo + .05 * medio)[..., None]
    m = np.broadcast_to(rgb(*mancha), (h, w, 3)) * (1 + .12 * pelo + .10 * medio)[..., None]
    c = mez(c, rgb(*borde) * (1 + .1 * pelo)[..., None], np.clip(pecas, 0, 1))
    L.poner(reg, mez(c, m, adentro), .7 * pelo + .4 * medio, .85, fuerza=.5, ao=.6, radio=4)


@material(4005)
def piel(L):
    _cuero(L, "piel", (236, 224, 204), (106, 64, 42), (134, 88, 60))


@material(4006)
def pinta(L):
    _cuero(L, "pinta", (232, 226, 214), (40, 33, 30), (66, 54, 48))


@material(4007)
def adarga(L):
    """El isihlangu: un cuero entero de vaca, con dos hileras de tajos por donde pasan las tiras que lo atan al palo. En la sede del juego esas tiras
    llevan el color del reino."""
    h, w = tam("adarga")
    Y, X = cuadricula(h, w)
    pelo, medio, z = ruido(h, w, .8, ax=4), ruido(h, w, 1.5), ruido(h, w, 2.1, corte=.004)
    c = rampa(.70 + .10 * medio + .06 * pelo, [(150, 128, 100), (206, 192, 166), (236, 226, 206)])
    c = mez(c, rgb(74, 52, 38) * (1 + .12 * pelo)[..., None], suave(.75, 1.0, z) * .88)
    pecas = suave(1.3, 1.6, ruido(h, w, .95, corte=.03)) * suave(-.1, .7, z)
    c = mez(c, rgb(92, 66, 48), np.clip(pecas, 0, 1) * .7)
    masc = np.zeros((h, w), f32)
    paso = 30
    for y0 in (h * .5 - 30, h * .5 + 30):
        dx, dy = np.abs((X - 60) % paso - paso / 2), np.abs(Y + 1.5 * medio - y0)
        t = suave(10, 8, dx) * suave(17, 14, dy) * (X > 62) * (X < w - 74)
        masc = np.maximum(masc, t)
        som = suave(14, 9, dx) * suave(21, 15, dy) * (X > 62) * (X < w - 74) * (1 - t)
        c = mez(c, c * .35, som)
    c = mez(c, np.repeat((.56 + .05 * medio)[..., None], 3, 2), masc)
    palo = suave(7, 5, np.abs(Y - h * .5 + 1.5 * medio))
    c = mez(c, rgb(104, 72, 46) * (1 + .15 * pelo)[..., None], palo * (1 - masc))
    L.poner("adarga", c, .6 * pelo + .8 * medio + 3.0 * masc + 3.0 * palo, .82, masc=masc, fuerza=.6, ao=.7, radio=5)


@material(4008)
def insignia(L):
    """La bandera: el escudo de pie, con sus dos hileras de tajos, y una lanza corta de cada lado. x va del mástil a la punta."""
    def dibujo(X, Y, w, h):
        cx, cy = .30 * w, .50 * h
        dx, dy = X - cx, (Y - cy) / (.42 * h)
        medio = 34 * np.sqrt(np.clip(1 - np.abs(dy) ** 1.9, 0, 1))
        esc = suave(1.5, -1.5, np.abs(dx) - medio) * (np.abs(dy) < 1)
        tajos = suave(4.6, 3.2, np.abs((Y - 3) % 13 - 6.5)) * suave(5.6, 4.2, np.abs(np.abs(dx) - 11.5)) * (np.abs(dy) < .74)
        r = esc * (1 - tajos)
        for sg in (-1, 1):
            x = dx - sg * 60
            asta = suave(3.0, 1.8, np.abs(x)) * (np.abs(dy) < .96)
            t = (dy + 1.0) / .52                                       # la hoja, ancha y larga: es la lanza corta, para clavar
            hoja = suave(1.2, -1.2, np.abs(x) - 9.5 * np.maximum(0, np.sin(math.pi * np.clip(t, 0, 1))) ** .8) * (t > 0) * (t < 1)
            r = np.maximum(r, np.maximum(asta, hoja))
        return r
    P.tela(L, "insignia", dibujo)


@material(4009)
def olla(L):
    """Barro quemado con hierba y bruñido con sebo hasta quedar negro; una faja de granitos (amasumpa) en el hombro."""
    h, w = tam("olla")
    Y, X = cuadricula(h, w)
    medio, fino = ruido(h, w, 1.6, ax=3), ruido(h, w, .8)
    c = rampa(.50 + .16 * medio + .04 * fino, [(30, 25, 23), (54, 44, 38), (82, 66, 54), (116, 88, 66)])
    fx, fy = X % 11 - 5.5, (Y + 5.5 * (np.floor(X / 11) % 2)) % 11 - 5.5
    faja = (Y > 34) & (Y < 78) & (np.abs((X % 128) - 64) < 58 - np.abs(Y - 56))
    grano = suave(4.2, 1.5, np.hypot(fx, fy)) * faja
    c = mez(c, rgb(128, 104, 84), grano * .6)
    L.poner("olla", c, 3.0 * grano + .3 * medio, .42 + .06 * n01(medio), fuerza=.8, ao=.6, radio=4)


@material(4010)
def cesto(L):
    """Hoja de palma cosida en espiral, con un dibujo de rombos teñido de pardo."""
    h, w = tam("cesto")
    Y, X = cuadricula(h, w)
    medio, fino = ruido(h, w, 1.5), ruido(h, w, .8)
    p = 8.0
    j, dy = np.floor(Y / p).astype(int), (Y / p % 1) * 2 - 1
    lomo = np.sqrt(np.clip(1 - dy ** 2, 0, 1))
    punt = .5 + .5 * np.sin(X * 2 * math.pi / 5.0 + j * 1.4)
    c = rampa(.60 + G.normal(0, .08, 64)[j % 64] + .10 * medio + .05 * fino, [(142, 102, 58), (188, 148, 94), (218, 186, 132), (236, 214, 170)])
    q = np.abs((X % 112) / 56 - 1) + np.abs(((j * p + p / 2) % 68) / 34 - 1)
    c = mez(c, rgb(84, 50, 32) * (1 + .1 * medio)[..., None], suave(1.02, .90, np.abs(q - .62) / .20) * (np.abs(j - 9) < 4.6) * .85)
    c *= (.58 + .34 * lomo + .12 * punt * lomo)[..., None]
    L.poner("cesto", c, 2.8 * lomo + .8 * punt * lomo, .88, fuerza=.8, ao=.9, radio=4, mugre=.2)


@material(4011)
def grano(L):
    """La espiga del sorgo: granos redondos y apretados, pardos y rojizos."""
    h, w = tam("grano")
    Y, X = cuadricula(h, w)
    p = 5.0
    j = np.floor(Y / p).astype(int)
    fx, fy = (X + (j % 2) * p / 2) % p - p / 2, Y % p - p / 2
    k = np.floor((X + (j % 2) * p / 2) / p).astype(int)
    lomo = np.sqrt(np.clip(1 - (np.hypot(fx, fy) / (p * .52)) ** 2, 0, 1))
    ton = G.normal(0, .20, (64, 64))[j % 64, k % 64]
    c = rampa(.52 + ton + .08 * ruido(h, w, 1.5), [(74, 46, 28), (122, 80, 46), (160, 112, 68), (196, 152, 104)])
    c *= (.40 + .68 * lomo)[..., None]
    L.poner("grano", c, 2.2 * lomo, .80, fuerza=.9, ao=1.0, radio=4)


@material(4012)
def follaje(L):
    """Hojitas menudas en racimos, con la sombra de adentro."""
    h, w = tam("follaje")
    racimo, medio, fino = ruido(h, w, .9, corte=.022), ruido(h, w, 1.5), ruido(h, w, .55, corte=.07)
    z = .8 * racimo + .7 * fino
    c = rampa(.46 + .20 * z + .06 * medio, [(24, 34, 12), (50, 68, 22), (84, 106, 36), (124, 142, 56), (166, 174, 86)])
    L.poner("follaje", c, 2.6 * racimo + 1.6 * fino, .90, fuerza=.8, ao=1.0, radio=5, mugre=.3)


@material(4013)
def cordones(L):
    """Cordones de hierba trenzada, teñidos: van enteros del color del reino, con la rendija entre uno y otro en pardo."""
    h, w = tam("cordones")
    Y, X = cuadricula(h, w)
    n = 128
    medio, fino = ruido(h, w, 1.5), ruido(h, w, .8, ay=5)
    k, dx = np.floor(X * n / w).astype(int) % n, (X * n / w % 1) * 2 - 1
    lomo = np.sqrt(np.clip(1 - (dx / .96) ** 2, 0, 1))
    torcido = .5 + .5 * np.sin((Y / 9 + dx * .6) * 2 * math.pi)
    lum = (.60 + G.normal(0, .06, n)[k] + .05 * medio + .04 * fino) * (.52 + .40 * lomo + .16 * torcido * lomo)
    m = suave(.05, .22, lomo) * (1 - .7 * suave(1.7, 2.3, ruido(h, w, 1.2, ay=4)))
    c = mez(np.broadcast_to(rgb(96, 66, 42), (h, w, 3)) * (.7 + .4 * lomo)[..., None], np.repeat(lum[..., None], 3, 2), m)
    L.poner("cordones", c, 3.6 * lomo + 1.2 * torcido * lomo + .3 * fino, .92, masc=m, fuerza=.8, ao=.9, radio=4)
