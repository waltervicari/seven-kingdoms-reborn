"""Las texturas de lo que uNkulunkulu lleva alrededor y de su poder: unkulunkulu_luces_color (ocho dibujos en una hoja de 4 x 2: luciérnaga, jirón de luz, dos hojas, semilla con
su penacho, polvo de luz, chispa y tierra que salta) y unkulunkulu_venas_color (las raíces que se abren en el suelo: rojo, dónde hay; verde, cuándo les toca, del medio para
afuera; azul, el grosor). Las llama unkulunkulu_taller.py. Rehacerlo da los mismos archivos. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import numpy as np

import encarnado as C
from encarnado import T, fractal, lomos, mezcla, paso_suave

LADO = 256


def _cuadro():
    y, x = (np.mgrid[0:LADO, 0:LADO] + .5) / LADO * 2 - 1
    P = np.stack([x, y, 0 * x], -1)
    return x, y, np.hypot(x, y), P


def luces():
    x, y, r, P = _cuadro()
    a = np.arctan2(y, x)
    borde = paso_suave(1.0, .80, np.maximum(np.abs(x), np.abs(y)))
    que = []
    blanco = np.ones((LADO, LADO, 3))
    # luciérnaga: el cuerpito encendido, su halo desparejo y las alas apenas
    halo = np.exp(-(r * 2.6) ** 1.25) * (.80 + .55 * fractal(P, 2.2, 3, 1))
    cuerpo = np.exp(-((x / .075) ** 2 + ((y + .03) / .13) ** 2))
    alas = sum(np.exp(-(((x * math.cos(g) + (y - .10) * math.sin(g)) - .17) / .13) ** 2 - ((-x * math.sin(g) + (y - .10) * math.cos(g)) / .045) ** 2) for g in (.6, math.pi - .6))
    k = np.clip(.62 * halo + cuerpo + .20 * alas, 0, 1)
    que.append((mezcla(blanco * .80, blanco, np.clip(cuerpo, 0, 1)), k))
    # jirón de luz: humo fino, peinado
    q = P + .30 * np.stack([fractal(P, 1.6, 3, 5), fractal(P, 1.6, 3, 9), 0 * x], -1)
    h = np.clip(.5 + .9 * fractal(q * (1.0, .55, 1), 2.1, 5, 12), 0, 1) * paso_suave(1.0, .12, np.hypot(x * 1.15, y))
    que.append((blanco * np.clip(.55 + .6 * h, 0, 1)[..., None], np.clip(h * 1.25 - .08, 0, 1)))
    # hojas: una de frente y otra doblada
    for doblada in (0, 1):
        v = (y + .92) / 1.84
        eje = .10 * np.sin(v * 2.6) * (1 + doblada)
        w = .47 * np.clip(np.sin(np.pi * np.clip(v, 0, 1) ** .74), 0, 1) ** .9 * (1 + .03 * np.sin(v * 70))
        u = (x - eje) / np.maximum(w, 1e-3)
        if doblada:
            u = np.where(u > 0, u * 2.3, u)
        esta = paso_suave(1.02, .95, np.abs(u)) * (v > .02) * (v < .985)
        tallo = paso_suave(.045, .020, np.abs(x - eje)) * (v < .2) * (v > -.02)
        media = paso_suave(.10, .02, np.abs(u))
        nervio = paso_suave(.82, .98, np.abs(np.sin((v - .20 * np.abs(u)) * 24)))
        n = fractal(P, 3.5, 4, 3 + doblada)
        col = mezcla(mezcla((.20, .36, .09), (.46, .62, .18), np.clip(.45 + n + .25 * (u < 0), 0, 1)), (.62, .30, .34), .7 * paso_suave(.70, 1.0, v))
        col = mezcla(col, (.78, .85, .48), np.clip(.8 * media + .35 * nervio, 0, 1)) * (.80 + .25 * (1 - np.abs(u).clip(0, 1)))[..., None]
        que.append((col, np.clip(esta + tallo, 0, 1)))
    # semilla con penacho
    s = np.zeros_like(x)
    dado = np.random.RandomState(3)
    for i in range(34):
        g = math.pi / 2 + (i / 33 - .5) * 2.5 + dado.normal() * .03
        l_ = .62 * dado.uniform(.8, 1.1)
        c, z = math.cos(g), math.sin(g)
        t = np.clip((x * c + (y + .10) * z) / l_, 0, 1)
        d = np.hypot(x - c * l_ * t, y + .10 - z * l_ * t)
        s = np.maximum(s, np.exp(-(d / .010) ** 2) * (.55 + .45 * t))
        s = np.maximum(s, .9 * np.exp(-(np.hypot(x - c * l_, y + .10 - z * l_) / .028) ** 2))
    pepa = np.exp(-((x / .045) ** 2 + ((y + .52) / .15) ** 2) ** 1.5) + np.exp(-(x / .012) ** 2) * (y > -.45) * (y < -.08)
    s = s + .22 * np.exp(-(np.hypot(x, y - .12) / .42) ** 2)
    que.append((mezcla(blanco, np.array((.75, .55, .30)), np.clip(pepa, 0, 1)), np.clip(s + pepa, 0, 1)))
    # polvo de luz: motas sueltas de distinto tamaño
    m = np.zeros_like(x)
    for i in range(46):
        g, l_ = dado.uniform(0, 2 * math.pi), .85 * math.sqrt(dado.uniform())
        d = np.hypot(x - l_ * math.cos(g), y - l_ * math.sin(g)) / dado.uniform(.012, .042)
        m += (np.exp(-d ** 2) + .25 * np.exp(-d / 1.8)) * dado.uniform(.35, 1)
    que.append((blanco, np.clip(m, 0, 1)))
    # chispa: una estela con cabeza
    v = (y + .9) / 1.8
    ancho = .035 + .11 * np.clip(v, 0, 1) ** 3
    k = np.exp(-(x / ancho) ** 2) * np.clip(v, 0, 1) ** 1.8 * paso_suave(1.0, .90, v) * (.75 + .5 * fractal(P, (6, 2, 1), 3, 8))
    que.append((blanco, np.clip(1.3 * k + np.exp(-(np.hypot(x, y - .60) / .13) ** 2), 0, 1)))
    # tierra que salta: terrones y polvo
    t_ = np.zeros_like(x)
    for i in range(17):
        g, l_, g2 = dado.uniform(0, 6.3), .74 * dado.uniform() ** .7, .02 + .10 * dado.uniform() ** 2
        d = np.hypot(x - l_ * math.cos(g), y - l_ * math.sin(g)) / g2 + .55 * fractal(P + i, 7, 2, i % 7)
        t_ = np.maximum(t_, paso_suave(1.1, .8, d))
    polvo = np.clip(.5 + fractal(P, 2.4, 4, 21), 0, 1) * paso_suave(1.0, .1, r)
    col = mezcla((.52, .40, .27), mezcla((.17, .11, .07), (.40, .27, .16), np.clip(.5 + 1.3 * fractal(P, 9, 3, 4), 0, 1)), t_)
    que.append((col, np.clip(t_ + .62 * polvo, 0, 1)))
    filas = [np.concatenate([np.concatenate([np.clip(c, 0, 1), (k * borde)[..., None]], -1) for c, k in que[f * 4:f * 4 + 4]], 1) for f in (0, 1)]
    # la fila 0 de guardar() es la de abajo: así, en Godot, los cuatro primeros quedan arriba
    C.guardar(T.RAIZ / ".sk/unidades/unkulunkulu_luces_color.png", np.concatenate([filas[1], filas[0]], 0))


def venas():
    L = 512
    y, x = (np.mgrid[0:L, 0:L] + .5) / L * 2 - 1
    hay, cuando, gordo = np.zeros((L, L)), np.ones((L, L)), np.zeros((L, L))
    r = np.random.RandomState(8)

    def raiz(p, g, ancho, largo, desde, nivel):
        paso = .008
        for i in range(int(largo / paso)):
            f = i / (largo / paso)
            g += r.normal() * .16 + .04 * math.sin(i * .22 + nivel)
            p = p + paso * np.array((math.cos(g), math.sin(g)))
            w = ancho * (1 - f) ** .7 + .0050
            d0 = desde + i * paso
            if np.abs(p).max() > .97:
                return
            i0, i1 = [int(np.clip((q - 6 * w - .01 + 1) / 2 * L, 0, L)) for q in p], [int(np.clip((q + 6 * w + .02 + 1) / 2 * L, 0, L)) for q in p]
            s = np.s_[i0[1]:i1[1], i0[0]:i1[0]]
            d = np.hypot(x[s] - p[0], y[s] - p[1])
            v = np.clip(1.25 - d / w, 0, 1) + .30 * np.exp(-(d / (2.4 * w)) ** 2)
            gana = v > hay[s]
            cuando[s] = np.where(gana & (v > .03), np.minimum(d0, 1), cuando[s])
            gordo[s] = np.where(gana, w / .03, gordo[s])
            hay[s] = np.maximum(hay[s], v)
            if nivel < 3 and r.uniform() < (.050, .042, .030)[nivel]:
                raiz(p.copy(), g + r.choice((-1, 1)) * r.uniform(.45, 1.0), w * .68, largo * (1 - f) * r.uniform(.5, .85), d0, nivel + 1)
    for k in range(9):
        g = 2 * math.pi * (k + r.uniform(-.25, .25)) / 9
        raiz(np.array((math.cos(g), math.sin(g))) * .05, g, .026 * r.uniform(.75, 1.15), r.uniform(.62, .95), .05, 0)
    C.guardar(T.RAIZ / ".sk/unidades/unkulunkulu_venas_color.png", np.stack([np.clip(hay, 0, 1), cuando, np.clip(gordo, 0, 1)], -1))


def hacer():
    luces()
    venas()
