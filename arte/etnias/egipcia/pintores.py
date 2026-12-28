"""Los materiales propios del pueblo egipcio: una función por franja de datos.py, con el mismo nombre. La semilla es de cada una y no se cambia: así,
retocar una no mueve las demás. arte/etnias/construir.sh egipcia texturas:gola repinta una sola.
Los colores son los que usaban ellos: cal, almagre, ocre, negro de humo, azul de cobre y verde de malaquita, siempre gastados por el sol.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import numpy as np

import pinturas as P
from datos import FILETE, HOJAS, TORO
from lienzo import G, cuadricula, f32, material, mez, n01, rampa, rgb, ruido, suave, tam

CAL, ROJO, OCRE, AZUL, VERDE, NEGRO = rgb(236, 222, 194), rgb(146, 62, 40), rgb(198, 150, 82), rgb(62, 100, 126), rgb(98, 128, 92), rgb(52, 42, 36)
BARRO = rgb(158, 126, 90)


def gastado(h, w, cuanto=1.0):
    """Dónde se perdió la pintura, de 0 a 1."""
    return np.clip(suave(1.0, 2.0, ruido(h, w, .9) + .7 * ruido(h, w, 1.6)) * cuanto, 0, 1)


@material(3801)
def yeso(L):
    P.revoque(L, "yeso", [(200, 176, 136), (224, 206, 170), (238, 224, 194), (247, 238, 215)], manchas=.40, grietas=.55, desconchado=(164, 130, 92), relieve=.9)


@material(3802)
def adobe(L):
    P.bloques(L, "adobe", [(136, 106, 74), (170, 138, 102), (194, 163, 126), (212, 186, 150)], alto=24, ancho=52, junta=(150, 122, 90), hondo=3.0, desparejo=.12, tono=.20)


@material(3803)
def azotea(L):
    """Barro pisado con paja picada, claro donde le da el sol y más pardo donde se junta el polvo."""
    h, w = tam("azotea")
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.5), ruido(h, w, 2.1)
    c = rampa(.54 + .15 * gde + .10 * medio + .04 * fino, [(150, 122, 82), (180, 150, 106), (200, 172, 126), (216, 192, 148)])
    paja = suave(1.7, 2.3, ruido(h, w, .55, ax=5, ay=.8)) + suave(1.8, 2.4, ruido(h, w, .55, ax=.8, ay=5))
    c = mez(c, rgb(232, 212, 160), np.clip(paja, 0, 1) * .55)
    remiendo = suave(1.35, 1.45, ruido(h, w, 2.0, corte=.004) + .05 * fino)
    c = mez(c, c * rgb(268, 262, 250), remiendo * .7)
    grieta = suave(.05, .0, np.abs(ruido(h, w, 1.5, corte=.006))) * suave(.2, 1.1, ruido(h, w, 1.9, corte=.002)) * .6
    c = mez(c, c * .55, grieta)
    L.poner("azotea", c, 1.4 * ruido(h, w, 1.5) + medio + .4 * fino + 1.2 * paja - 2.4 * grieta + 1.5 * remiendo, .95, fuerza=.7, ao=.8, radio=6, mugre=.20)


@material(3804)
def gola(L):
    """La cornisa de todo edificio egipcio: arriba un filete liso, después las hojas de palma paradas, y abajo el toro, que es un atado de cañas."""
    h, w = tam("gola")
    Y, X = cuadricula(h, w)
    medio, fino = ruido(h, w, 1.4), ruido(h, w, .8)
    n = 56                                          # hojas en los 2048 píxeles: 36 cada una, para que se cuenten desde lejos
    x = X * n / w
    k, dx = np.floor(x).astype(int) % n, (x % 1) * 2 - 1
    colores = np.array([ROJO, AZUL, OCRE, AZUL], f32)[k % 4]
    y = (Y - FILETE) / (HOJAS - FILETE)              # 0 arriba, 1 abajo
    borde = .74 - .30 * suave(.45, .0, y) ** 2       # cada hoja termina redonda arriba
    dentro = suave(.05, -.05, np.abs(dx) - borde) * (y > 0) * (y < 1)
    c = np.broadcast_to(CAL, (h, w, 3)) * (.96 + .05 * medio)[..., None]
    c = mez(c, colores * (1 + .10 * medio)[..., None], dentro * (1 - .55 * gastado(h, w)))
    c = mez(c, ROJO * (1 + .08 * medio)[..., None], (np.abs(Y - FILETE + 2) < 2.2) * .8)
    toro = Y >= HOJAS
    faja = (np.abs(((X + (Y - HOJAS) * 1.6) * 40 / w) % 1 - .5) < .13)
    c = np.where(toro[..., None], mez(OCRE * (1.05 + .10 * medio)[..., None], NEGRO, faja * .75), c)
    alt = 2.2 * dentro + 5 * np.sqrt(np.clip(1 - ((Y - HOJAS - 6) / 6.5) ** 2, 0, 1)) * toro + 2.0 * (Y < FILETE)
    L.poner("gola", c, alt + .5 * medio + .25 * fino, .88, fuerza=.7, ao=.7, radio=4, mugre=.12)


@material(3805)
def friso(L):
    """Lotos abiertos y pimpollos, uno sí y uno no, colgando de una raya: la guarda más usada en las casas de Tebas y de Amarna."""
    h, w = tam("friso")
    Y, X = cuadricula(h, w)
    medio, fino = ruido(h, w, 1.4), ruido(h, w, .8)
    n = 44
    x = X * n / w
    k, dx = np.floor(x).astype(int) % n, ((x % 1) - .5) * w / n           # píxeles desde el medio de cada flor
    abierta = k % 2 == 0
    y = (Y - 9) / 34                                                       # de 0, el tallo, a 1, la punta
    ancho = np.where(abierta, 3.0 + 15.5 * np.clip(y, 0, 1) ** .8, 8.5 * np.maximum(0, np.sin(math.pi * np.clip(y, 0, 1))) ** .8)
    flor = suave(1.0, -1.0, np.abs(dx) - ancho) * (y > 0) * (y < np.where(abierta, .92 - .10 * np.abs(np.sin(dx * .45)), 1))
    petalo = np.abs(np.sin(dx * np.where(abierta, .45, .3))) < .30
    c = OCRE * (1.04 + .10 * medio + .04 * fino)[..., None]
    c = mez(c, np.where(abierta[..., None], AZUL, ROJO) * (1 + .08 * medio)[..., None], flor)
    c = mez(c, CAL, flor * petalo * abierta * .75)
    raya = lambda y0, g: np.abs(Y - y0) < g
    c = mez(c, CAL, (raya(2.5, 2.6) | raya(h - 3.5, 3.4)) * 1.0)
    c = mez(c, ROJO, (raya(7, 1.8) | raya(h - 8.5, 1.8)) * 1.0)
    c = mez(c, CAL * (.92 + .05 * medio)[..., None], np.clip(.14 + gastado(h, w, .75), 0, 1))
    L.poner("friso", c, .8 * flor + .6 * medio + .3 * fino, .90, fuerza=.6, ao=.5, radio=4, mugre=.10)


@material(3806)
def almagre(L):
    """El zócalo: rojo oscuro hasta donde salpica la calle, con una raya negra y una blanca arriba. Abajo se peló y se ve el barro."""
    h, w = tam("almagre")
    Y, X = cuadricula(h, w)
    medio, fino, gde = ruido(h, w, 1.5), ruido(h, w, .8), ruido(h, w, 2.0)
    c = rampa(.52 + .16 * gde + .10 * medio + .05 * fino, [(84, 38, 28), (118, 52, 36), (142, 68, 46), (164, 88, 60)])
    onda = 1.2 * medio
    c = mez(c, CAL * (.95 + .05 * medio)[..., None], suave(3.4, 2.4, np.abs(Y + onda - 9)) * .9)
    c = mez(c, NEGRO, suave(3.4, 2.4, np.abs(Y + onda - 3)) * .9)
    pel = suave(1.25, 1.45, ruido(h, w, 1.7, corte=.005) + .9 * suave(.45 * h, h, Y))
    c = mez(c, BARRO * (1 + .12 * medio + .08 * fino)[..., None], pel * .9)
    L.poner("almagre", c, medio + .4 * fino - 3 * pel, .94, fuerza=.7, ao=.9, radio=5, mugre=.2)


@material(3807)
def estera(L):
    """Tejido de a tres: tiras de junco anchas, con dos guardas teñidas cerca de las puntas."""
    h, w = tam("estera")
    Y, X = cuadricula(h, w)
    medio, fino, gde = ruido(h, w, 1.4), ruido(h, w, .8), ruido(h, w, 2.0)
    p = 5.0
    i, j = np.floor(X / p).astype(int), np.floor(Y / p).astype(int)
    fx, fy = (X / p) % 1 - .5, (Y / p) % 1 - .5
    encima = ((i + j) % 4) < 2                       # sarga: cada tira pasa por arriba de dos
    lomo = np.where(encima, 1 - (2 * fy) ** 2, 1 - (2 * fx) ** 2)
    ton = np.where(encima, G.normal(0, .14, 64)[j % 64], G.normal(0, .14, 64)[i % 64])
    c = rampa(.54 + ton + .10 * medio + .08 * gde + .05 * fino, [(138, 104, 58), (178, 142, 86), (206, 172, 114), (226, 198, 146)])
    for a, b, q in ((26, 36, ROJO), (42, 47, NEGRO), (w - 36, w - 26, ROJO), (w - 47, w - 42, NEGRO)):
        c = mez(c, q * (1.15 + .1 * medio)[..., None], ((X > a) & (X < b)) * .75)
    c *= (.74 + .30 * lomo)[..., None]
    L.poner("estera", c, 1.5 * lomo + .4 * medio, .92, fuerza=.8, ao=1.0, radio=4, mugre=.25)


@material(3808)
def papiro(L):
    """Una columna que imita un atado de papiros: arriba la flor abierta, después cinco cintas y abajo los tallos."""
    h, w = tam("papiro")
    Y, X = cuadricula(h, w)
    medio, fino = ruido(h, w, 1.5), ruido(h, w, .8)
    n = 16
    dx = np.abs((X * n / w) % 1 - .5) * 2
    c = np.broadcast_to(CAL, (h, w, 3)) * (.97 + .05 * medio)[..., None]
    flor = Y < 44
    c = np.where(flor[..., None], mez(VERDE * (1.10 + .10 * medio)[..., None], ROJO, ((dx > .72) & (Y > 18)) * .85), c)
    c = mez(c, OCRE, (Y < 6) * 1.0)
    for q, col in enumerate((ROJO, CAL, AZUL, CAL, ROJO)):
        c = np.where(((Y >= 44 + 6 * q) & (Y < 50 + 6 * q))[..., None], col * (1 + .08 * medio)[..., None], c)
    tallos = Y >= 74
    c = np.where(tallos[..., None], mez(OCRE * (1.14 + .08 * medio)[..., None], VERDE * 1.05, suave(.30, .45, dx) * .85), c)
    c = np.where(((Y > 150) & (Y < 162))[..., None], ROJO * (1 + .08 * medio)[..., None], c)
    c = mez(c, CAL * .93, gastado(h, w, .7))
    alt = np.where(tallos, 2.5 * np.cos(dx * math.pi / 2), 0) + .6 * medio + .3 * fino
    L.poner("papiro", c, alt, .86, fuerza=.6, ao=.6, radio=4, mugre=.10)


@material(3809)
def estanque(L):
    """Agua quieta y verdosa, con hojas de loto y algunas flores azules y blancas."""
    h, w = tam("estanque")
    Y, X = cuadricula(h, w)
    medio, fino, gde = ruido(h, w, 1.6), ruido(h, w, .8), ruido(h, w, 2.1)
    c = rampa(.5 + .20 * gde + .10 * medio, [(26, 58, 62), (40, 82, 84), (62, 106, 102)])
    alt, rug = .5 * medio, np.full((h, w), .12, f32)
    puestas = []
    for _ in range(400):
        x, y, r = G.uniform(10, w - 10), G.uniform(10, h - 10), G.uniform(11, 21)
        if len(puestas) >= 26 or any(math.hypot(x - a, y - b) < (r + q) * .92 for a, b, q in puestas) or abs(x - w * .55) < 40 and abs(y - h * .5) < 52:
            continue
        puestas.append((x, y, r))
        d, a = np.hypot(X - x, Y - y), (np.arctan2(Y - y, X - x) - G.uniform(0, 6.28)) % (2 * math.pi)
        hoja = suave(1.2, -1.2, d - r) * (np.minimum(a, 2 * math.pi - a) > .22)
        verde = rampa(np.clip(.5 + .25 * G.normal() + .10 * medio + .2 * (np.abs(np.sin(a * 5)) < .16), 0, 1), [(62, 92, 44), (92, 124, 60), (128, 152, 82)])
        c, alt, rug = mez(c, verde * (.80 + .25 * suave(0, r, d))[..., None], hoja), alt + 2.0 * hoja, rug + (.62 - rug) * hoja
    L.poner("estanque", c, alt, rug, fuerza=.5, ao=.4, radio=4)


@material(3810)
def insignia(L):
    """La corona de Isis: el disco entre dos cuernos de vaca. x va del mástil a la punta."""
    def dibujo(X, Y, w, h):
        cx, cy = .74 * h, .47 * h
        disco = suave(1.5, -1.5, np.hypot(X - cx, Y - cy) - .165 * h)
        r, a = np.hypot(X - cx, Y - cy + .02 * h), np.arctan2(Y - cy + .02 * h, X - cx)      # a = pi / 2, para abajo
        lejos = np.abs((a - math.pi / 2 + math.pi) % (2 * math.pi) - math.pi)                 # desde abajo, hacia las dos puntas
        grueso = .070 * h * np.clip(1.12 - lejos / 2.45, 0, 1) ** .55
        radio = .27 * h + .055 * h * suave(1.2, 2.3, lejos)
        cuernos = suave(1.5, -1.5, np.abs(r - radio) - grueso) * (lejos < 2.45)
        base = suave(1.5, -1.5, np.maximum(np.abs(X - cx) - .15 * h, np.abs(Y - .845 * h) - .035 * h))
        cuello = suave(1.5, -1.5, np.maximum(np.abs(X - cx) - .055 * h, np.abs(Y - .78 * h) - .07 * h))
        rayas = np.maximum(suave(3.5, 2.0, np.abs(X - 1.42 * h)), suave(3.5, 2.0, np.abs(X - 1.54 * h)))
        return np.max([disco, cuernos, base, cuello, rayas], axis=0)
    P.tela(L, "insignia", dibujo)


@material(3811)
def datiles(L):
    h, w = tam("datiles")
    Y, X = cuadricula(h, w)
    medio, fino = ruido(h, w, 1.4), ruido(h, w, .8)
    c = np.broadcast_to(rgb(120, 78, 42), (h, w, 3)) * (.8 + .1 * medio)[..., None]
    alt = np.zeros((h, w), f32)
    for _ in range(620):
        x, y, a, r = G.uniform(0, w), G.uniform(0, h), G.uniform(0, math.pi), G.uniform(3.2, 4.6)
        dx, dy = X - x, Y - y
        d = np.hypot((dx * math.cos(a) + dy * math.sin(a)) / 1.7, -dx * math.sin(a) + dy * math.cos(a)) / r
        m = suave(1.0, .82, d)
        tono = rampa(np.full((1, 1), np.clip(.45 + .28 * G.normal(), 0, 1)), [(70, 34, 22), (110, 56, 32), (148, 86, 46), (182, 122, 66)])[0, 0]
        c, alt = mez(c, tono * (1.15 - .45 * np.clip(d, 0, 1))[..., None], m), alt * (1 - m) + m * (3 + 3 * np.sqrt(np.clip(1 - d * d, 0, 1)))
    L.poner("datiles", c, alt, .55, fuerza=.7, ao=.8, radio=4)


@material(3812)
def tronco(L):
    """u = a lo largo del tronco. Los nudos cortados de las hojas viejas, en rombos."""
    h, w = tam("tronco")
    Y, X = cuadricula(h, w)
    medio, fino = ruido(h, w, 1.4), ruido(h, w, .8)
    px, py = 20.0, h / 5
    j = np.floor(X / px).astype(int)
    y = (Y / py + .5 * (j % 2)) % 1 * 2 - 1
    x = (X / px) % 1
    escama = suave(.08, -.08, np.abs(y) - (.35 + .65 * x))
    ton = G.normal(0, .16, (32, 8))[j % 32, np.floor(Y / py + .5 * (j % 2)).astype(int) % 5]
    c = rampa(.5 + ton + .12 * medio + .06 * fino, [(88, 66, 46), (128, 100, 70), (162, 132, 96), (188, 160, 122)])
    c *= (.50 + .50 * escama * (.55 + .45 * x))[..., None]
    L.poner("tronco", c, 6 * escama * x + .8 * medio, .93, fuerza=.8, ao=1.0, radio=5, mugre=.2)


@material(3813)
def alfar(L):
    """La vasija de Amarna: barro rosado con guirnaldas de azul claro, y rayas negras y rojas."""
    h, w = tam("alfar")
    Y, X = cuadricula(h, w)
    medio, fino = ruido(h, w, 1.4), ruido(h, w, .8)
    v = Y / h
    c = rampa(.55 + .13 * medio + .05 * fino, [(168, 108, 72), (200, 142, 100), (220, 170, 128), (234, 194, 156)])
    n = round(w / 16)
    dx = np.abs((X * n / w) % 1 - .5) * 2
    petalos = lambda a, b: (v > a) & (v < b) & (dx < .9 * np.sqrt(np.clip((b - v) / (b - a), 0, 1)))
    azul = petalos(.16, .30) | petalos(.40, .56) | (np.abs(v - .66) < .018)
    c = mez(c, rgb(104, 140, 162) * (1 + .08 * medio)[..., None], azul * (1 - .7 * suave(1.3, 2.0, fino + .5 * medio)))
    c = mez(c, ROJO, (np.abs(v - .335) < .012) | (np.abs(v - .60) < .010))
    c = mez(c, NEGRO, (np.abs(v - .145) < .010) | (np.abs(v - .37) < .009) | (np.abs(v - .705) < .010))
    L.poner("alfar", c, .6 * medio + .3 * np.sin(Y * 2 * math.pi / 8), .82, fuerza=.5, ao=.4, radio=4)


@material(3814)
def cesta(L):
    h, w = tam("cesta")
    Y, X = cuadricula(h, w)
    medio, fino = ruido(h, w, 1.4), ruido(h, w, .8)
    p = 8.0
    j = np.floor(Y / p).astype(int)
    lomo = 1 - (2 * ((Y / p) % 1) - 1) ** 2
    puntada = np.abs(((X + 3 * (j % 2)) / 6) % 1 - .5) * 2
    c = rampa(.55 + .10 * medio + .06 * fino + .14 * puntada - .07, [(140, 104, 58), (182, 144, 86), (210, 176, 114), (230, 202, 148)])
    z = np.abs(((X / 48) % 1) * 2 - 1) * 5
    c = mez(c, ROJO * 1.1, ((np.floor(j - z).astype(int) % 8) == 2) * .8)
    c *= (.66 + .38 * lomo)[..., None]
    L.poner("cesta", c, 3 * lomo + .8 * puntada, .92, fuerza=.8, ao=1.0, radio=4)
