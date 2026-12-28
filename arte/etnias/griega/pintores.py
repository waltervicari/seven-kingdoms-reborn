"""Los materiales propios de lo griego: una función por franja de datos.py, con el mismo nombre. La semilla es de cada una y no se cambia: así, retocar
una no mueve las demás. arte/etnias/construir.sh griega texturas:teja repinta una sola. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import numpy as np

import pinturas as P
from datos import COBIJAS, HILADA
from lienzo import G, cuadricula, f32, material, mez, n01, rampa, rgb, ruido, suave, tam


@material(3301)
def teja(L):
    """Lo que más se ve del pueblo. En los dibujos del juego es a rayas: tostado claro, naranja y pardo rojizo, de cumbrera a alero. Acá sale de la teja
    lacónica de verdad: la cobija, seca y desteñida por el sol, más clara; la canal, donde corre el agua, más oscura."""
    h, w = tam("teja")
    Y, X = cuadricula(h, w)
    medio, fino, gde = ruido(h, w, 1.4), ruido(h, w, .8), ruido(h, w, 2.0)
    x = X * COBIJAS / w + .012 * medio
    col, dx = np.floor(x).astype(int) % COBIJAS, (x % 1) * 2 - 1
    y = Y / HILADA + G.uniform(-.14, .14, COBIJAS)[col]
    fil, dy = np.floor(y).astype(int) % 16, y % 1
    tapa = np.abs(dx) < .58
    lomo = np.sqrt(np.clip(1 - (dx / .60) ** 2, 0, 1))
    canal = -.30 * np.sqrt(np.clip(1 - ((np.abs(dx) - 1) / .44) ** 2, 0, 1))
    alt = (w / COBIJAS) * .26 * np.where(tapa, lomo, canal) + 4.0 * dy * np.where(tapa, 1, .7)
    ton = .62 * G.normal(0, .17, COBIJAS)[col] + G.normal(0, .15, (COBIJAS, 16))[col, fil] + .08 * medio + .05 * fino
    clara = rampa(.56 + ton, [(172, 84, 38), (212, 122, 60), (228, 152, 90), (238, 188, 134)])
    honda = rampa(.52 + ton, [(150, 66, 32), (194, 94, 46), (216, 118, 60), (232, 146, 86)])
    c = np.where(tapa[..., None], clara, honda)
    c *= np.where(tapa, .80 + .24 * lomo, .80)[..., None] * (1 - .42 * suave(.11, .0, dy))[..., None] * (1 + .10 * suave(.80, .97, dy))[..., None]
    c = mez(c, rgb(206, 196, 164) * (.85 + .15 * n01(fino))[..., None], suave(1.25, 1.9, ruido(h, w, 1.1) + .5 * gde) * np.where(tapa, .55, .2))      # líquenes secos
    L.poner("teja", c, alt + .4 * medio, .86, fuerza=.85, ao=.9, radio=6, filo=.08, mugre=.22)


@material(3302)
def cal(L):
    P.revoque(L, "cal", [(196, 186, 166), (226, 218, 202), (241, 236, 225), (251, 248, 241)], manchas=.35, grietas=.55, desconchado=(178, 134, 94), relieve=.8)


@material(3303)
def guarda(L):
    """Una greca seguida, parda sobre crema, entre dos filetes rojos."""
    h, w = tam("guarda")
    Y, X = cuadricula(h, w)
    dibujo = np.array([[1, 1, 1, 1, 1, 0], [1, 0, 0, 0, 1, 0], [1, 0, 1, 1, 1, 0], [1, 0, 0, 0, 0, 0], [1, 1, 1, 1, 1, 1]], f32)
    p, borde = 8, (h - 5 * 8) // 2
    n = round(w / (6 * p))
    i = np.clip(((Y - borde) / p).astype(int), 0, 4)
    k = np.minimum((X * n * 6 / w).astype(int), n * 6 - 1) % 6
    medio, fino = ruido(h, w, 1.4), ruido(h, w, .8)
    en = (Y >= borde) & (Y < borde + 5 * p)
    gasto = suave(1.0, 1.9, fino + .7 * medio)
    c = np.broadcast_to(rgb(226, 202, 160), (h, w, 3)) * (.97 + .06 * medio)[..., None]
    c = mez(c, rgb(70, 40, 28), dibujo[i, k] * en * (1 - .7 * gasto))
    c = mez(c, rgb(158, 62, 34), (np.abs(np.minimum(Y, h - 1 - Y) - 6) < 3.2) * (1 - .6 * gasto))
    L.poner("guarda", c, .6 * medio + .3 * fino, .85, fuerza=.6, ao=.6, radio=4)


@material(3304)
def insignia(L):
    """El fénix con las alas abiertas, el dios de los griegos en el juego. x va del mástil a la punta."""
    def dibujo(X, Y, w, h):
        def pluma(x0, y0, x1, y1, r0, r1):
            """Una gota entre dos puntos, en fracciones del alto."""
            ax, ay, bx, by = (q * h for q in (x0, y0, x1, y1))
            t = np.clip(((X - ax) * (bx - ax) + (Y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
            return suave(1.2, -1.2, np.hypot(X - ax - t * (bx - ax), Y - ay - t * (by - ay)) - h * (r0 + (r1 - r0) * t))
        c = .80                                   # el medio del pájaro
        q = [pluma(c, .36, c, .62, .062, .040), pluma(c, .36, c - .035, .21, .040, .030), pluma(c - .035, .20, c - .105, .215, .026, .004)]
        q += [pluma(c - .03, .185, c - .03 + .05 * k, .085 + .012 * abs(k), .010, .012) for k in (-.6, .3, 1.2)]                                    # la cresta
        for s in (-1, 1):
            q += [pluma(c + s * .05, .37, c + s * (.20 + .055 * k), .20 + .012 * k * k - .02 * k, .030, .020) for k in (3,)]                       # el borde del ala
            q += [pluma(c + s * (.10 + .062 * k), .335 - .018 * k, c + s * (.13 + .078 * k), .60 - .045 * k, .024, .013) for k in range(5)]         # las plumas
            q += [pluma(c + s * .02, .62, c + s * (.05 + .085 * k), .90 - .03 * k, .020, .024) for k in (1, 2)]                                    # la cola
        q.append(pluma(c, .62, c, .92, .022, .026))
        return np.clip(np.max(q, axis=0), 0, 1)
    P.tela(L, "insignia", dibujo)


@material(3305)
def ceramica(L):
    """Figuras negras sobre barro naranja: cuello y pie negros, lengüetas en el hombro y una greca en la panza."""
    h, w = tam("ceramica")
    Y, X = cuadricula(h, w)
    medio, fino = ruido(h, w, 1.4), ruido(h, w, .8)
    v = Y / h
    c = rampa(.55 + .12 * medio + .06 * fino, [(168, 84, 42), (204, 112, 58), (226, 142, 84)])
    n = round(w / 18)
    lengua = (np.abs((X * n / w) % 1 - .5) < .30) & (v > .24) & (v < .33)
    n = round(w / 36)
    a, b = (X * n / w) % 1, (v - .42) / .14
    onda = (np.abs(np.hypot((a - .5) * 1.0, (b - .5) * 1.1) - .30) < .10) & (b > 0) & (b < 1)
    negro = (v < .20) | lengua | onda | (np.abs(v - .37) < .012) | (np.abs(v - .60) < .014) | ((v > .66) & (v < .80)) | (v > .90)
    c = mez(c, rgb(38, 28, 26) * (1 + .10 * medio)[..., None], negro * (1 - .75 * suave(1.3, 2.0, fino + .6 * medio)))
    L.poner("ceramica", c, .8 * medio + .25 * np.sin(Y * 2 * math.pi / 9), .55, fuerza=.5, ao=.4, radio=4)


@material(3306)
def arcilla(L):
    h, w = tam("arcilla")
    Y, X = cuadricula(h, w)
    medio, fino, gde = ruido(h, w, 1.5), ruido(h, w, .8), ruido(h, w, 2.0)
    c = rampa(.54 + .13 * gde + .09 * medio + .05 * fino, [(158, 92, 56), (198, 130, 84), (222, 164, 116), (236, 194, 152)])
    c = mez(c, c * .80, suave(.8, 2.0, ruido(h, w, 1.6)) * .6)
    L.poner("arcilla", c, .8 * medio + .3 * fino + .35 * np.sin(Y * 2 * math.pi / 9 + .6 * gde), .88, fuerza=.6, ao=.8, radio=5, mugre=.2)


@material(3307)
def losas(L):
    P.bloques(L, "losas", [(172, 162, 140), (204, 194, 172), (224, 216, 196), (238, 232, 216)], alto=48, ancho=62, junta=(166, 148, 118), hondo=2.6, desparejo=.22, tono=.20)


@material(3308)
def marmol(L):
    h, w = tam("marmol")
    medio, fino, gde = ruido(h, w, 1.5), ruido(h, w, .8), ruido(h, w, 2.1)
    c = rampa(.60 + .13 * gde + .07 * medio + .03 * fino, [(178, 172, 158), (214, 208, 194), (236, 231, 219), (248, 245, 236)])
    c = mez(c, c * rgb(205, 186, 158), suave(.7, 2.0, ruido(h, w, 1.7, ax=.4, ay=3)) * .6)
    L.poner("marmol", c, .7 * medio + .3 * fino, .80, fuerza=.5, ao=.6, radio=5)
