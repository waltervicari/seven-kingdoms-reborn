"""Los materiales propios de lo mogol: una función por franja de datos.py, con el mismo nombre. La semilla es de cada una y no se cambia: así, retocar
una no mueve las demás. arte/etnias/construir.sh mogola texturas:khaprail repinta una sola. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import numpy as np

import datos
import pinturas as P
from lienzo import G, cuadricula, f32, material, mez, n01, rampa, rgb, ruido, suave, tam

# El techo de los dibujos del mapa, medido casa por casa: pardo casi negro, pardo, gris, y unas pocas tejas rosadas y claras. Acá, más claro: lo baja el tono de partes.py
TEJAS = [((92, 84, 70), .24), ((116, 98, 74), .22), ((132, 116, 92), .16), ((126, 122, 114), .16), ((196, 138, 110), .11), ((204, 178, 158), .06), ((88, 92, 68), .04)]


@material(3901)
def khaprail(L):
    """Teja de campo (khaprail): canales chatas y tapas redondas torcidas a mano sobre el muslo, cocidas en pila: cada una salió de otro color."""
    h, w = tam("khaprail")
    n, filas = datos.COLUMNAS, datos.HILADAS
    Y, X = cuadricula(h, w)
    medio, fino, gde = ruido(h, w, 1.4), ruido(h, w, .8), ruido(h, w, 2.0)
    x = X * n / w + .03 * medio
    col, dx = np.floor(x).astype(int) % n, (x % 1) * 2 - 1
    y = Y * filas / h + .03 * medio
    fil, dy = np.clip(np.floor(y).astype(int), 0, filas - 1), y % 1
    tapa = np.abs(dx) < .62
    lomo = np.sqrt(np.clip(1 - (dx / .64) ** 2, 0, 1))
    canal = -.55 * np.sqrt(np.clip(1 - ((np.abs(dx) - 1) / .40) ** 2, 0, 1))
    alt = 32 * .30 * np.where(tapa, lomo, canal) + 4.5 * dy * np.where(tapa, 1, .6)
    cs, ps = np.array([c for c, _ in TEJAS], f32) / 255, np.array([p for _, p in TEJAS])
    cual = G.choice(len(TEJAS), (2, n, filas), p=ps / ps.sum())
    c = cs[np.where(tapa, cual[0][col, fil], cual[1][np.floor(x + .5).astype(int) % n, fil])]
    ton = G.normal(0, .10, (2, n, filas))
    c = c * (1 + np.where(tapa, ton[0][col, fil], ton[1][np.floor(x + .5).astype(int) % n, fil]) + .07 * medio + .05 * fino)[..., None]
    c = c * np.where(tapa, .76 + .32 * lomo, .68)[..., None] * (1 - .50 * suave(.12, .0, dy))[..., None] * (1 + .12 * suave(.80, .97, dy))[..., None]
    c = mez(c, rgb(74, 78, 52) * (.8 + .3 * n01(fino))[..., None], suave(1.0, 2.0, gde + .5 * medio + .5 * (1 - lomo)) * .55)
    L.poner("khaprail", c, alt + .5 * medio, .88, fuerza=.85, ao=1.0, radio=6, filo=.10, mugre=.30)


@material(3902)
def arenisca(L):
    P.bloques(L, "arenisca", [(142, 92, 74), (176, 120, 98), (198, 146, 122), (216, 176, 152)], alto=56, ancho=150, junta=(158, 112, 92), hondo=1.8, canto=3.0, desparejo=.03, tono=.15)


def _ondas(X, paso):
    """De -1 a 1 adentro de cada módulo de "paso" píxeles."""
    return ((X / paso) % 1) * 2 - 1


@material(3903)
def guarda(L):
    """El pie de la pared, pintado con tierra roja, y arriba una hilera de triángulos blancos hechos con el dedo, como los mandana de Rajastán."""
    h, w = tam("guarda")
    Y, X = cuadricula(h, w)
    medio, fino, gde = ruido(h, w, 1.5), ruido(h, w, .8), ruido(h, w, 2.0)
    c = rampa(.55 + .16 * gde + .12 * medio, [(112, 56, 40), (146, 78, 54), (168, 98, 70)]) * (1 + .04 * fino)[..., None]
    Yt, dx = Y + 1.0 * medio, _ondas(X + 1.6 * medio, 32)
    raya = suave(3.4, 2.4, np.abs(Yt - 5)) + suave(2.2, 1.4, np.abs(Yt - 32))
    dibujo = suave(1.0, -1.0, np.abs(Yt - 12 - 14 * np.abs(dx)) - 1.8) + suave(3.4, 2.2, np.hypot(dx * 16, Yt - 26))
    blanco = np.clip(raya + dibujo, 0, 1) * (1 - .75 * suave(.5, 1.6, gde + .6 * fino))
    c = mez(c, rgb(226, 214, 196) * (1 + .04 * fino)[..., None], blanco)
    c = mez(c, rgb(120, 92, 70), suave(h * .62, h, Y + 7 * medio) * .55)                   # el barro que salpica la lluvia
    L.poner("guarda", c, 1.2 * medio + 1.4 * blanco, .94, fuerza=.6, ao=.8, radio=4, mugre=.2)


@material(3904)
def talla(L):
    h, w = tam("talla")
    Y, X = cuadricula(h, w)
    medio, fino = ruido(h, w, 1.5), ruido(h, w, .8)
    dx = _ondas(X, 32)
    petalo = suave(.0, .22, 1 - np.abs(dx) ** 2.2 - np.clip((Y - 9) / (h - 16), 0, 1) ** 2.4) * suave(6, 9, Y)
    nervio = suave(.10, .0, np.abs(dx)) * petalo
    lista = suave(5, 4, Y) + suave(h - 6, h - 5, Y)
    alt = 5.0 * petalo - 2.0 * nervio + 5 * np.clip(lista, 0, 1) + .6 * medio
    c = rampa(.42 + .30 * petalo + .28 * np.clip(lista, 0, 1) + .08 * medio, [(120, 74, 58), (166, 112, 90), (196, 146, 122), (218, 180, 158)]) * (1 + .04 * fino)[..., None]
    L.poner("talla", c, alt, .90, fuerza=.7, ao=1.0, radio=5, filo=.10, mugre=.25)


@material(3905)
def banda(L):
    """La banda de la cornisa, estuco pintado: lisa, con dos filetes claros y una flor cada tanto."""
    def dibujo(X, Y, w, h):
        dx, dy = _ondas(X, 64) * 32, Y - h / 2
        a = np.arctan2(dy, dx)
        r = np.hypot(dx, dy)
        flor = suave(1, -1, r - (5.2 + 2.6 * np.cos(6 * a)))
        return np.clip(suave(1.6, .8, np.abs(Y - 5)) + suave(1.6, .8, np.abs(Y - h + 6)) + flor, 0, 1)
    P.tela(L, "banda", dibujo, ribete=0, claridad=.76)


def _sol(X, Y, cx, cy, r, puntas=16):
    """Shamsa: el sol de los libros y las puertas mogolas. Disco, anillo y rayos."""
    d, a = np.hypot(X - cx, Y - cy) / r, np.arctan2(Y - cy, X - cx)
    rayo = np.abs(((a / (2 * math.pi) * puntas) % 1) * 2 - 1)
    s = suave(.04, -.04, d - (.66 + .34 * (1 - rayo))) * suave(.58, .62, d)
    return np.maximum(s, suave(.46, .42, d) * (1 - .9 * suave(.20, .16, np.abs(d - .27) * 4)))


@material(3906)
def insignia(L):
    """La bandera: x va del mástil a la punta. Un sol de rayos (shamsa), sin leones ni letras."""
    P.tela(L, "insignia", lambda X, Y, w, h: _sol(X, Y, .27 * w, .5 * h, .33 * h))


@material(3907)
def alfombra(L):
    """Borde con flores, campo liso y un medallón. Los flecos van en las dos puntas."""
    def dibujo(X, Y, w, h):
        b = np.minimum(np.minimum(X - 8, w - 9 - X), np.minimum(Y, h - 1 - Y))
        filetes = suave(2.0, 1.0, np.abs(b - 12)) + suave(2.0, 1.0, np.abs(b - 34))
        paso = 22
        lado = np.where(np.minimum(Y, h - Y) < np.minimum(X, w - X), X, Y)
        flores = suave(5.4, 4.0, np.hypot(_ondas(lado, paso) * paso / 2, b - 23))
        dx, dy = (X - w / 2) / (w * .23), (Y - h / 2) / (h * .26)
        a, r = np.arctan2(dy, dx), np.hypot(dx, dy)
        med = suave(.05, -.05, np.abs(r - (.82 + .12 * np.cos(8 * a))) - .05) + suave(.05, -.05, r - (.34 + .10 * np.cos(8 * a)))
        flecos = (np.minimum(X, w - 1 - X) < 8) * 1.0
        return np.clip(filetes + flores + med + flecos, 0, 1)
    P.tela(L, "alfombra", dibujo, ribete=0, claridad=.66)


@material(3908)
def dosel(L):
    """La tela de los toldos: lisa, con florcitas sueltas y un borde claro abajo."""
    def dibujo(X, Y, w, h):
        fila = np.floor(X / 40)
        dx, dy = _ondas(X, 40) * 20, _ondas(Y + (fila % 2) * 24, 48) * 24
        flor = suave(1, -1, np.hypot(dx, dy) - (3.6 + 1.8 * np.cos(5 * np.arctan2(dy, dx))))
        return np.clip(flor * (X < w - 44) + suave(4, 3, np.abs(X - w + 34)), 0, 1)
    P.tela(L, "dosel", dibujo, ribete=5, claridad=.72)


@material(3909)
def celosia(L):
    """Jali: estrellas y seis lados caladas en la piedra."""
    h, w = tam("celosia")
    Y, X = cuadricula(h, w)
    medio, fino = ruido(h, w, 1.5), ruido(h, w, .8)
    p = 32.0
    d = np.full((h, w), 1e9, f32)
    for k in range(3):                      # tres familias de listones a 60 grados
        a = math.pi * k / 3 + math.pi / 6
        s = (X * math.cos(a) + Y * math.sin(a)) / p
        d = np.minimum(d, np.abs((s % 1) - .5) * p)
    piedra = suave(4.6, 3.6, d)
    piedra = np.maximum(piedra, suave(9, 10, np.maximum(np.abs(X - w / 2) - w / 2, np.abs(Y - h / 2) - h / 2) + 14))
    c = mez(rgb(26, 20, 17) * (1 + .1 * medio)[..., None], rampa(.62 + .10 * medio, [(150, 104, 84), (190, 142, 118), (216, 178, 156)]) * (1 + .04 * fino)[..., None], piedra)
    L.poner("celosia", c, 7 * piedra + .5 * medio, .92, fuerza=.7, ao=.8, radio=5, filo=.08)


@material(3910)
def platano(L):
    """Dos hojas de banano: ancha, con el nervio claro, las venas de costado y los tajos que le hace el viento."""
    h, w = tam("platano")
    Y, X = cuadricula(h, w)
    H = h / 2
    medio, fino = ruido(h, w, 1.5), ruido(h, w, .9, ax=.4, ay=1.0)
    s = ((Y % H) / H) * 2 - 1
    venas = np.sin((X + 26 * np.abs(s) + 3 * medio) * 2 * math.pi / 9.0)
    c = rampa(.55 + .10 * medio + .07 * venas + .06 * fino - .10 * np.abs(s), [(48, 78, 28), (84, 124, 42), (124, 164, 62), (166, 196, 92)])
    c = mez(c, rgb(196, 204, 128), suave(.085, .04, np.abs(s)))
    c = mez(c, rgb(150, 122, 66), suave(.80, 1.0, np.abs(s) + .10 * medio) * .7)
    L.poner("platano", c, 1.2 * venas + 5 * suave(.12, .0, np.abs(s)) + .5 * medio, .62, fuerza=.6, ao=.6, radio=4)


@material(3911)
def laca(L):
    """Madera laqueada en pardo rojizo, con guías claras: el palanquín y las puertas buenas."""
    h, w = tam("laca")
    Y, X = cuadricula(h, w)
    medio, fino, gde = ruido(h, w, 1.5, ax=.5, ay=3), ruido(h, w, .8), ruido(h, w, 2.0)
    c = rampa(.5 + .16 * gde + .10 * medio, [(70, 34, 24), (104, 52, 34), (134, 74, 48)]) * (1 + .04 * fino)[..., None]
    dx, dy = _ondas(X, 64) * 32, _ondas(Y, 64) * 32
    r, a = np.hypot(dx, dy), np.arctan2(dy, dx)
    flor = suave(1, -1, r - (8 + 5 * np.cos(8 * a))) + suave(1.6, .6, np.abs(np.maximum(np.abs(dx), np.abs(dy)) - 27))
    c = mez(c, rgb(206, 178, 138), np.clip(flor, 0, 1) * (1 - .6 * suave(.4, 1.6, gde + .5 * fino)))
    L.poner("laca", c, 1.5 * np.clip(flor, 0, 1) + .6 * medio, .55, fuerza=.6, ao=.7, radio=4)
