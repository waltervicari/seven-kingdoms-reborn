"""Pinta las dos texturas que usan la obra y el derrumbe de todos los edificios, en frente3d/arte/obra/:

  grietas.png   se repite. R: red de grietas con ramas; G: manchas grandes, para que no se agriete todo parejo
  copos.png     2 x 2 copos de polvo o humo. RG: hacia dónde mira la superficie; B: qué tan afuera está; A: cuánto tapa

Uso: blender --background --python arte/armado/texturas_obra.py. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "terreno"))
from comun import guardar_png  # noqa: E402

SALIDA = pathlib.Path(__file__).parents[2] / "frente3d/arte/obra"
G = np.random.default_rng(77)


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ruido(n, exp=1.8, corte=0):
    """Ruido que se repite, de media 0 y desvío 1. exp: más alto, más grueso."""
    f = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None, :]) * n
    e = np.where(f > corte, 1 / np.maximum(f, 1) ** exp, 0)
    e[0, 0] = 0
    r = np.fft.ifft2(np.fft.fft2(G.standard_normal((n, n))) * e).real
    return r / r.std()


def celdas(n, k, dx, dy):
    """Distancia al borde entre las dos celdas más cercanas de un Voronoi que se repite."""
    p = G.random((k, 2)) * n
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    x, y = x + dx, y + dy
    d1, d2 = np.full((n, n), 1e9), np.full((n, n), 1e9)
    for cx, cy in p:
        ex, ey = np.abs(x - cx) % n, np.abs(y - cy) % n
        d = np.hypot(np.minimum(ex, n - ex), np.minimum(ey, n - ey))
        d2 = np.where(d < d1, d1, np.minimum(d2, d))
        d1 = np.minimum(d1, d)
    return d2 - d1


def grietas(n=512):
    dx, dy = ruido(n, 1.7) * 13, ruido(n, 1.7) * 13
    gruesa = celdas(n, 11, dx, dy)
    fina = celdas(n, 46, dx * .7, dy * .7)
    ancho = 1.5 + 1.3 * suave(-.6, 1.4, ruido(n, 2.0))
    r = suave(ancho * 1.7, ancho * .35, gruesa)
    corta = suave(.1, .9, ruido(n, 2.0))         # las ramas finas aparecen de a tramos
    r = np.maximum(r * suave(-1.1, -.2, ruido(n, 2.1)), .8 * suave(1.9, .4, fina) * corta)
    m = np.clip(.5 + .22 * ruido(n, 2.2) + .10 * ruido(n, 1.3), 0, 1)
    return np.dstack([r, m, np.zeros_like(r)])


def ruido3(n, nz, exp):
    """Lo mismo, en un cubo de nz capas."""
    e = np.fft.fftfreq(n)[None, :, None] * n, np.fft.fftfreq(n)[None, None, :] * n, np.fft.fftfreq(nz)[:, None, None] * nz
    f = np.sqrt(e[0] ** 2 + e[1] ** 2 + e[2] ** 2)
    a = 1 / np.maximum(f, 1) ** exp
    a[0, 0, 0] = 0
    r = np.fft.ifftn(np.fft.fftn(G.standard_normal((nz, n, n))) * a).real
    return (r / r.std()).astype(np.float32)


def copo(n=256, nz=80, hondo=3.2):
    """Una bocanada de verdad: un volumen de polvo deshilachado, mirado de frente. Lo que se guarda no depende de dónde esté el sol, así
    cada copo puede salir girado: hacia dónde mira la superficie que se alcanza a ver, qué tan metida está, y cuánto tapa. No pasa de 0,86
    del centro: el cartel (nubes.gd) termina ahí."""
    y, x = (np.mgrid[0:n, 0:n].astype(np.float32) + .5) / n * 2 - 1
    x, y = x[None], y[None]
    z = ((np.arange(nz, dtype=np.float32) + .5) / nz * 2 - 1)[:, None, None]
    # el aire lo revuelve: remolinos grandes, y al final hilos
    X, Y, Z = (q + .085 * ruido3(n, nz, 2.7) + .020 * ruido3(n, nz, 2.1) for q in (x, y, z))
    d = np.zeros((nz, n, n), np.float32)
    for cuantos, lejos, chico, grande in ((6, .28, .34, .46), (14, .52, .20, .32), (14, .60, .12, .20)):
        for k in range(cuantos):
            a, b = 6.283 * (k + G.uniform(0, .8)) / cuantos, G.uniform(-.7, .7)
            q = lejos * G.uniform(.35, 1.08)
            r = G.uniform(chico, grande)
            e = 1 - ((X - np.cos(a) * q) ** 2 + (Y - np.sin(a) * q) ** 2 + (Z - b * .5) ** 2) / r ** 2
            d = np.maximum(d, np.clip(e, 0, 1) ** 1.3 * min(1, .35 + r * 2.2))
    d *= np.clip(.75 + .30 * ruido3(n, nz, 2.0), .15, 1.3) * np.clip((.86 - np.hypot(x, y)) / .12, 0, 1)
    paso = 2 / nz * hondo
    pasa = np.exp(-np.cumsum(d, 0) * paso)                       # lo que se ve a través de las capas de adelante
    antes = np.concatenate([np.ones((1, n, n), np.float32), pasa[:-1]], 0)
    peso = antes * (1 - np.exp(-d * paso))
    tapa = 1 - pasa[-1]
    f = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None, :]) * n
    borra = lambda q, s: np.fft.ifft2(np.fft.fft2(q) * np.exp(-(f * s) ** 2)).real
    # a qué altura está lo que se ve; donde no hay casi nada, la de alrededor
    h = borra(-(peso * z).sum(0), .032) / np.maximum(borra(tapa, .032), .08)
    h = .75 * h + .60 * borra(tapa, .045)
    gy, gx = (.42 * q for q in np.gradient(h, 2 / n))
    k = 1 / np.sqrt(1 + gx ** 2 + gy ** 2)
    hueco = np.clip(.55 + 1.3 * (h - borra(h, .09)), 0, 1)
    return np.dstack([.5 - gx * .5 * k, .5 + gy * .5 * k, hueco, np.clip(tapa * 1.08 - .01, 0, 1)])


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    guardar_png(SALIDA / "grietas.png", grietas())
    c = [copo() for _ in range(4)]
    t = np.concatenate([np.concatenate(c[:2], 1), np.concatenate(c[2:], 1)], 0)
    guardar_png(SALIDA / "copos.png", t)
    print("pintado: grietas y copos")


main()
