"""Los jeroglíficos de Isis y la hoja de luces de su poder: dieciséis dibujos suaves de 256, hechos por fórmula. Los usan isis.py (el panel de la falda y el
cinturón) y frente3d/guiones/poder_isis.gd (isis_luz_color.webp). GPL-3.0-or-later. Parte de 7k-moderno.

    R la forma, G el halo que la rodea, B un grano para que nada se vea parejo.
    0 mota   1 destello   2 polvo   3 humo de oro   4 a 13 jeroglíficos (GLIFOS)   14 pluma   15 corona de rayos

Los signos son los que acompañan a Isis: el trono de su nombre, el anj, el nudo tyet, el ojo, la pluma, el sol, el agua, el loto, el djed y el uas. No dicen nada.
"""
import numpy as np

import dios_piezas as D
from dios_piezas import ruido, suave

L = 256
GLIFOS = ("trono", "anj", "tyet", "ojo", "maat", "sol", "agua", "loto", "djed", "uas")


# ---------- distancias: negativas adentro. El cuadro va de -1 a 1, con y para arriba
def raya(x, y, *p, g=.09):
    """Un trazo por esos puntos, de grueso g."""
    d = np.full(x.shape, 9.)
    for (ax, ay), (bx, by) in zip(p, p[1:]):
        dx, dy = bx - ax, by - ay
        h = np.clip(((x - ax) * dx + (y - ay) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
        d = np.minimum(d, np.hypot(x - ax - h * dx, y - ay - h * dy))
    return d - g


def arco(x, y, cx, cy, rx, ry, a0=0, a1=360, g=.09, n=28):
    a = np.radians(np.linspace(a0, a1, n))
    return raya(x, y, *zip(cx + rx * np.cos(a), cy + ry * np.sin(a)), g=g)


def lleno(x, y, *p):
    """Un polígono lleno."""
    d, adentro = np.full(x.shape, 9.), np.zeros(x.shape, bool)
    for (ax, ay), (bx, by) in zip(p, p[1:] + p[:1]):
        d = np.minimum(d, raya(x, y, (ax, ay), (bx, by), g=0))
        cruza = (ay > y) != (by > y)
        adentro ^= cruza & (x < (bx - ax) * (y - ay) / (by - ay if by != ay else 1e-9) + ax)
    return np.where(adentro, -d, d)


def disco(x, y, cx, cy, r):
    return np.hypot(x - cx, y - cy) - r


junta = lambda *d: np.minimum.reduce(d)


def signo(cual, x, y):
    if cual == "trono":
        return np.maximum(lleno(x, y, (-.55, -.85), (.60, -.85), (.60, -.05), (.02, -.05), (.02, .85), (-.55, .85)), -lleno(x, y, (.08, -.66), (.42, -.66), (.42, -.25), (.08, -.25)))
    if cual == "anj":
        return junta(arco(x, y, 0, .50, .27, .36, g=.085), raya(x, y, (0, .12), (0, -.88), g=.095), raya(x, y, (-.50, .06), (.50, .06), g=.095))
    if cual == "tyet":
        return junta(arco(x, y, 0, .52, .27, .32, g=.085), raya(x, y, (0, .20), (-.13, -.88), g=.07), raya(x, y, (0, .20), (.13, -.88), g=.07), arco(x, y, -.30, -.08, .30, .24, 70, 200, g=.08),
                     arco(x, y, .30, -.08, .30, .24, -20, 110, g=.08), raya(x, y, (-.58, -.16), (-.40, -.62), g=.07), raya(x, y, (.58, -.16), (.40, -.62), g=.07), raya(x, y, (-.18, .14), (.18, .14), g=.09))
    if cual == "ojo":
        return junta(arco(x, y, 0, -.18, .78, .52, 18, 162, g=.055), arco(x, y, 0, .42, .78, .42, 200, 340, g=.055), disco(x, y, -.02, .13, .20), arco(x, y, -.04, .20, .90, .50, 25, 150, g=.065),
                     raya(x, y, (-.18, -.02), (-.26, -.72), g=.055), raya(x, y, (.10, -.02), (.42, -.42), (.68, -.52), (.74, -.36), (.62, -.28), g=.050))
    if cual == "maat":
        a = np.linspace(0, 1, 14)
        izq = [(-.20 - .16 * np.sin(np.pi * q), -.90 + 1.65 * q) for q in a]
        der = [(.02 + .34 * np.sin(np.pi * q * .9) + .30 * q ** 3, .82 - 1.72 * q if q > .2 else .88 - 1.9 * q) for q in a]
        d = lleno(x, y, *izq, (.08, .90), *der)
        return np.maximum(d, -raya(x, y, (-.10, -.75), (.02, .55), g=.025))
    if cual == "sol":
        return junta(arco(x, y, 0, 0, .62, .62, g=.09, n=48), disco(x, y, 0, 0, .20))
    if cual == "agua":
        z = [(-.85 + 1.7 * i / 12, .11 * (-1) ** i) for i in range(13)]
        return junta(*(raya(x, y, *((a, b + dy) for a, b in z), g=.06) for dy in (-.42, 0, .42)))
    if cual == "loto":
        d = raya(x, y, (0, -.92), (.04, -.45), (0, -.12), g=.05)
        for a, l, w in ((0, .92, .17), (32, .86, .15), (-32, .86, .15), (62, .74, .13), (-62, .74, .13)):
            r = np.radians(a)
            u, v = (y + .12) * np.cos(r) + x * np.sin(r), x * np.cos(r) - (y + .12) * np.sin(r)
            q = np.clip(u / l, 0, 1)
            d = np.minimum(d, np.maximum(np.abs(v) - w * np.sin(np.pi * q ** .8), np.maximum(-u, u - l)))
        return d
    if cual == "djed":
        return junta(lleno(x, y, (-.30, -.92), (.30, -.92), (.15, .05), (.15, .90), (-.15, .90), (-.15, .05)), *(raya(x, y, (-.40, h), (.40, h), g=.060) for h in (.18, .40, .62, .84)))
    if cual == "uas":
        return junta(raya(x, y, (.06, -.62), (.06, .58), g=.055), raya(x, y, (.06, -.62), (-.12, -.92), g=.05), raya(x, y, (.06, -.62), (.24, -.92), g=.05),
                     raya(x, y, (.10, .55), (-.12, .78), (-.50, .50), g=.075), raya(x, y, (-.02, .78), (.24, .95), g=.055))
    raise KeyError(cual)


def cobertura(cual, x, y, filo=.03):
    return suave(filo, -filo, signo(cual, x, y))


def cuadros():
    e = (np.arange(L) + .5) / L * 2 - 1
    x, y = np.meshgrid(e, -e)
    r, a = np.hypot(x, y), np.arctan2(y, x)
    fin = suave(1.0, .80, np.maximum(np.abs(x), np.abs(y)))
    grano = ruido(x * 7 + 9, y * 7 + 9, 3, 4)
    s = []
    s.append((np.exp(-(r / .15) ** 2), np.exp(-(r / .42) ** 1.6)))
    # un destello de lente: la aguja se afina sola, no es un rombo
    aguja = lambda u, v, l, g: np.exp(-(np.abs(v) / (g * (1 - np.clip(np.abs(u) / l, 0, .97)))) ** 1.4) * np.clip(1 - np.abs(u) / l, 0, 1) ** 1.8
    q = np.radians(38)
    s.append((np.clip(aguja(y, x, .98, .030) + .72 * aguja(x, y, .80, .026) + .22 * aguja(x * np.cos(q) + y * np.sin(q), y * np.cos(q) - x * np.sin(q), .5, .03) + .20 * aguja(x * np.cos(q) - y * np.sin(q), y * np.cos(q) + x * np.sin(q), .42, .03) + 1.2 * np.exp(-(r / .085) ** 2), 0, 1),
              .85 * np.exp(-(r / .30) ** 1.3)))
    g = np.random.default_rng(41)
    p = np.zeros((L, L))
    for _ in range(80):
        d, b = g.random() ** .6 * .82, g.random() * 6.283
        t = .010 + .022 * g.random() ** 3
        p = np.maximum(p, np.exp(-(np.hypot(x - d * np.cos(b), y - d * np.sin(b)) / t) ** 1.7) * g.uniform(.35, 1) * (1 - .5 * d))
    s.append((p, .30 * np.exp(-(r / .55) ** 2) * (.5 + grano)))
    humo = ruido(x * 2.2 + 3 + .8 * ruido(x * 3 + 5, y * 3, 8), y * 2.2 + 7, 6, 5)
    s.append((np.zeros((L, L)), np.clip((humo - .18) * 1.6, 0, 1) * np.exp(-(r / .52) ** 2.4)))
    for n in GLIFOS:
        d = signo(n, x * 1.32, y * 1.32) / 1.32
        s.append((suave(.012, -.030, d) * (.82 + .3 * grano), .62 * np.exp(-np.clip(d, 0, 9) / .085)))
    t = (y + .92) / 1.84
    w = .24 * np.clip(t, 0, 1) ** .45 * np.clip(1.22 * (1 - t), 0, 1) ** .55
    xx = x - .10 * np.sin(t * 2.2) + .05
    barba = .74 + .26 * np.cos((t * 34 - np.abs(xx) * 24) * 2 * np.pi * .5)
    f = suave(w, w - .035, np.abs(xx)) * (t > 0) * (t < 1) * barba
    s.append((np.maximum(f, np.exp(-(xx / .014) ** 2) * (t > 0) * (t < .92)), .45 * np.exp(-np.clip(np.abs(xx) - w, 0, 9) / .10) * suave(0, .15, t) * suave(1, .85, t)))
    gajos = ruido(a / (2 * np.pi) * 22 + 60, r * .8, 12, 3)
    gajos = gajos * suave(np.pi, np.pi - .4, np.abs(a)) + ruido(np.where(a > 0, a - 2 * np.pi, a) / (2 * np.pi) * 22 + 60, r * .8, 12, 3) * (1 - suave(np.pi, np.pi - .4, np.abs(a)))
    s.append((suave(.42, .85, gajos) * np.exp(-(r / .55) ** 2) * suave(.10, .30, r), .9 * np.exp(-(r / .38) ** 1.3)))
    return [np.stack([np.clip(q, 0, 1) * fin, np.clip(h, 0, 1) * fin, grano], -1) for q, h in s]


def pintar(ruta):
    c = cuadros()
    D.guardar(ruta, np.concatenate([np.concatenate(c[f * 4:f * 4 + 4], 1) for f in range(4)], 0))
