"""Las partículas del Fénix, pintadas con cuentas: ocho lenguas de fuego, cuatro brasas y cuatro copos de ceniza, ocho plumitas y ocho bocanadas, en una hoja de 8 por 4 cuadros de 128.
Rojo, cuánto calor; verde, en qué orden se consume (lo que tiene menos se va primero); azul, el dibujo de adentro; alfa, la forma, siempre blanda y sin llegar al borde del cuadro.
La lee sombreadores/fenix_brote.gdshader. Sale .sk/unidades/fenix_brotes_color.png. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import cielo as C
import lienzo
import numpy as np
import taller_unidad as T
from cielo import ruido, suave

L = 128


def _cuadro():
    y, x = np.mgrid[0:L, 0:L]
    return ((x + .5) / L * 2 - 1).ravel(), (1 - (y + .5) / L * 2).ravel()      # x a la derecha, y para arriba, de -1 a 1


def _r(x, y, esc, sem, oct=3):
    return ruido(np.stack([x, y, x * 0 + sem * 3.7], 1), esc, sem, oct)


def lengua(k):
    x, y = _cuadro()
    v = np.maximum((y + .86) / 1.70, 0)                                    # 0 abajo, 1 en la punta
    x = x + (.26 * np.sin(v * 3.4 + k * 1.9) + .20 * _r(x * .4, y - k, .8, k)) * v ** 1.2
    n = _r(x * 2.6, y * .9, .30, 20 + k, 5)
    w = .34 * suave(-.10, .42, v) * (1 - suave(.24, 1.0, v) ** .8) + .02                 # fina abajo también: si no, es una gota
    otra = .5 * w * suave(.2, .5, v)
    d = np.minimum(np.abs(x) / w, np.abs(x - .22 * np.sin(k * 2.1 + 1) * suave(.15, .7, v)) / np.maximum(otra, .02) + .35 * v)
    a = suave(1.12, .42, d + .95 * n * (.25 + v)) * suave(-.03, .12, v) * suave(1.0, .80, v)
    calor = np.clip(a * .92 - .60 * v + .55 * n, 0, 1)
    return calor, np.clip(.62 - .45 * v + .45 * n, 0, 1), .5 + .5 * n, a


def brasa(k):
    x, y = _cuadro()
    n = _r(x, y, .30, 40 + k, 3)
    d = np.hypot(x * (1 + .5 * (k % 2)), y * (1.3 - .4 * (k % 2))) * (1 + .55 * n)
    nucleo, halo = suave(.24, .08, d), np.clip(1 - np.hypot(x, y) / .92, 0, 1) ** 3.2
    return np.clip(nucleo + .35 * halo, 0, 1), np.clip(.5 + .5 * n, 0, 1), nucleo, np.clip(nucleo + .42 * halo, 0, 1)


def copo(k):
    x, y = _cuadro()
    n, m = _r(x, y, .42, 50 + k, 4), _r(x * 3, y, .3, 60 + k, 2)
    d = np.hypot(x * (1.0 + .7 * (k % 2)), y * (1.2 + .3 * k / 3)) * (1 + .9 * n)
    a = suave(.62, .46, d)
    return a * suave(.30, .60, d) * suave(.0, .5, n), np.clip(.5 + .6 * n, 0, 1), np.clip(.45 + .4 * m, 0, 1), a


def plumita(k):
    x, y = _cuadro()
    v = (y + .90) / 1.80
    x = x - (.34 if k % 2 else -.30) * (v - .5) ** 2 * (1 + .3 * k / 7) + .06
    w = .34 * suave(-.02, .22, v) * (1 - suave(.45, 1.0, v) ** 1.5) * (.8 + .06 * k)
    lado = np.abs(x)
    s = v * 26 - lado * 13
    filo = np.abs(s % 1 - .5) * 2
    azar = C._azar3(np.stack([np.floor(s / 2.2), np.sign(x), x * 0], 1), 70 + k)[:, 0]
    canon = suave(.035, .012, lado) * suave(0, .04, v) * suave(1, .94, v)
    a = np.clip(suave(w, w - .07, lado + .16 * azar ** 3) * suave(0, .05, v) + canon, 0, 1)
    n = _r(x, y, .25, 80 + k, 3)
    return suave(.55, 1.0, v + .1 * n) * a, np.clip(1 - v + .22 * n, 0, 1), np.clip(.35 + .5 * (1 - filo) * .7 + .4 * canon, 0, 1), a


def bocanada(k):
    x, y = _cuadro()
    n, m = _r(x, y, .55, 90 + k, 5), _r(x + 5, y, .8, 100 + k, 3)
    d = np.hypot(x, y)
    a = np.clip(suave(.95, .10, d + .34 * m) * (.62 + .75 * n), 0, 1) * suave(.98, .70, d)
    return np.clip(a * 1.2 - .25, 0, 1), np.clip(.5 + .7 * n, 0, 1), np.clip(.5 + .5 * _r(x + .12, y + .12, .55, 90 + k, 5), 0, 1), a


def pintar():
    hoja = np.zeros((4 * L, 8 * L, 4))
    for f, van in enumerate(([lengua] * 8, [brasa] * 4 + [copo] * 4, [plumita] * 8, [bocanada] * 8)):
        for k, que in enumerate(van):
            hoja[f * L:(f + 1) * L, k * L:(k + 1) * L] = np.clip(np.stack(que(k % 4 if f == 1 else k), 1), 0, 1).reshape(L, L, 4)
    sale = T.RAIZ / ".sk/unidades"
    sale.mkdir(parents=True, exist_ok=True)
    lienzo.png(sale / "fenix_brotes_color.png", hoja)
