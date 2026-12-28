# Láminas de hojas para las copas: ramitas de roble, abedul, abeto y una hoja de helecho, horneadas de geometría.
# Uso: blender --background -t 4 --python hojas.py     Salida: hojas_color.png (2 x 2 láminas, alfa = recorte)
# La corteza la pinta corteza.py.
# 7k-moderno, GPL-3.0-or-later
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cocina import *

R = 512
RAMAS = 14


def hoja(contorno, doblez=.25, curva=.18):
    """Una hoja a lo largo de +X, de largo 1, partida por la nervadura. contorno: medio ancho en cada tramo."""
    c = np.asarray(contorno, float); n = len(c); t = np.linspace(0, 1, n)
    z = -curva * t ** 2
    v = np.concatenate([np.stack([t, c, z + doblez * c], -1), np.stack([t, 0 * t, z], -1), np.stack([t, -c, z + doblez * c], -1)])
    q = [[i, i + n, i + n + 1, i + 1] for i in range(n - 1)] + [[i + n, i + 2 * n, i + 2 * n + 1, i + n + 1] for i in range(n - 1)]
    nerv = np.concatenate([np.ones(n), np.full(n, 1.28), np.ones(n)])
    return v, np.array(q), nerv


ROBLE = np.array([.02, .05, .13, .10, .20, .15, .27, .20, .30, .21, .26, .16, .15, .02])
ABEDUL = np.array([.02, .16, .27, .30, .29, .25, .19, .13, .07, .01])


def poner_hojas(forma, base, rumbo, cabeceo, largo, col, giro):
    v0, q0, nerv = forma
    n, m = len(base), len(v0)
    v = np.repeat(v0[None], n, 0) * largo[:, None, None]
    cg, sg = np.cos(giro)[:, None], np.sin(giro)[:, None]
    v = np.stack([v[..., 0], v[..., 1] * cg - v[..., 2] * sg, v[..., 1] * sg + v[..., 2] * cg], -1)
    cc, sc = np.cos(cabeceo)[:, None], np.sin(cabeceo)[:, None]
    v = np.stack([v[..., 0] * cc - v[..., 2] * sc, v[..., 1], v[..., 0] * sc + v[..., 2] * cc], -1)
    cr, sr = np.cos(rumbo)[:, None], np.sin(rumbo)[:, None]
    v = np.stack([v[..., 0] * cr - v[..., 1] * sr, v[..., 0] * sr + v[..., 1] * cr, v[..., 2]], -1) + base[:, None]
    k = col[:, None] * nerv[None, :, None]
    q = (q0[None] + (np.arange(n) * m)[:, None, None]).reshape(-1, 4)
    return v.reshape(-1, 3), q, k.reshape(-1, 3)


def tallo(p, r0, r1, c):
    """Tubito de 5 lados por una línea de puntos."""
    p = np.asarray(p, float); n = len(p); d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True)
    a = np.cross(d, [0, 0, 1.]); a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-9; b = np.cross(d, a)
    r = np.linspace(r0, r1, n)[:, None]
    v = np.concatenate([p + (a * np.cos(g) + b * np.sin(g)) * r for g in np.arange(5) * 2 * np.pi / 5])
    q = [[j * n + i, j * n + i + 1, (j + 1) % 5 * n + i + 1, (j + 1) % 5 * n + i] for j in range(5) for i in range(n - 1)]
    return v, np.array(q), np.tile(c, (len(v), 1))


def ramita(r, forma, cuantas, largo, paleta, radio=.86):
    """Un manojo de hojas que llena un círculo, tupido al centro y con el borde irregular."""
    p = []
    puntas = []
    for i in range(RAMAS):
        a = i * 2.4 + r.uniform(-.3, .3); l = radio * r.uniform(.72, 1.0)
        t = np.linspace(0, 1, 6)[:, None]
        cu = np.array([np.cos(a), np.sin(a), 0]) * l * t + np.array([-np.sin(a), np.cos(a), 0]) * .16 * np.sin(t * 3) * r.uniform(-1, 1) + np.array([0, 0, .25]) * (1 - t) * .6
        p.append(tallo(cu, .013, .005, color("#5a4a34")))
        puntas.append(cu)
    n = cuantas
    ram = r.integers(0, RAMAS, n); t = r.uniform(.05, 1, n) ** .62
    base = np.array([puntas[k][min(int(u * 5), 5)] for k, u in zip(ram, t)]) + r.normal(0, .06, (n, 3)) * [1, 1, .6]
    afuera = np.arctan2(base[:, 1], base[:, 0])
    tono = np.array([color(c) for c in paleta])[r.integers(0, len(paleta), n)] * r.uniform(.78, 1.2, n)[:, None]
    p.append(poner_hojas(forma, base, afuera + r.normal(0, .85, n), r.normal(.12, .35, n), largo * r.uniform(.7, 1.15, n), tono, r.normal(0, .5, n)))
    return p


def abeto(r):
    """Rama de abeto vista de arriba: eje de abajo (y=-1) hacia arriba, con ramillas cargadas de agujas."""
    p, eje = [], np.array([[.03 * np.sin(t * 3), -.98 + 1.93 * t, .12 - .12 * t] for t in np.linspace(0, 1, 10)])
    p.append(tallo(eje, .022, .006, color("#5b4630")))
    ejes = [(eje, 0.)]
    for i in range(15):
        t = .05 + i / 15 * .9; o = eje[int(t * 9)] * (1 - t * 9 % 1) + eje[min(int(t * 9) + 1, 9)] * (t * 9 % 1)
        for s in (-1, 1):
            l = .78 * (1 - t) ** .75 * r.uniform(.8, 1.1) + .07
            a = np.pi / 2 - s * r.uniform(.85, 1.05)
            u = np.linspace(0, 1, 7)[:, None]
            c = o + np.array([np.cos(a), np.sin(a), 0]) * l * u + np.array([0, .10, -.10]) * u ** 2
            p.append(tallo(c, .010, .004, color("#5b4630"))); ejes.append((c, 1.))
    x, y, z, rum, tono = [], [], [], [], []
    for c, _ in ejes:
        l = np.linalg.norm(np.diff(c, axis=0), axis=1).sum(); n = int(l * 330)
        u = r.uniform(0, 1, n) * (len(c) - 1.001); i = u.astype(int); q = c[i] + (c[i + 1] - c[i]) * (u - i)[:, None]
        d = np.arctan2(*(c[-1] - c[0])[[1, 0]]); lado = r.choice([-1, 1], n)
        x.append(q[:, 0]); y.append(q[:, 1]); z.append(q[:, 2] + r.uniform(-.01, .03, n)); rum.append(d + lado * r.uniform(.45, 1.15, n)); tono.append(u / len(c))
    x, y, z, rum, tono = map(np.concatenate, (x, y, z, rum, tono)); n = len(x)
    b = np.array([color(c) for c in ("#2f5236", "#3b6340", "#27452f", "#4b7444")])[r.integers(0, 4, n)] * r.uniform(.8, 1.2, n)[:, None] * (.8 + .55 * tono)[:, None]
    p.append(briznas(r, x, y, z, r.uniform(.055, .085, n), np.full(n, .0125), rum, r.uniform(.75, 1, n), b * .8, b * 1.15, 1))
    return p


def helecho(r):
    p, t = [], np.linspace(0, 1, 12)
    eje = np.stack([.10 * np.sin(t * 2.2), -.97 + 1.9 * t, .1 * np.sin(t * 3)], -1)
    p.append(tallo(eje, .012, .003, color("#6d7a3a")))
    for i in range(18):                                           # con aire entre una pínula y otra: si no, de lejos es una hoja maciza
        u = .07 + i / 18 * .91; o = np.array([np.interp(u, t, eje[:, k]) for k in range(3)])
        for s in (-1, 1):
            l = .52 * np.sin(np.pi * min(u * .82 + .16, 1)) ** 1.2 * r.uniform(.9, 1.08) + .02
            c = o + np.array([s * np.cos(.42), np.sin(.42), 0]) * l * np.linspace(0, 1, 5)[:, None]
            n = max(int(l * 34), 3); w = np.linspace(.03, .97, n)
            q = np.array([[np.interp(v, np.linspace(0, 1, 5), c[:, k]) for k in range(3)] for v in w])
            d = np.arctan2(np.sin(.42), s * np.cos(.42))
            for g in (-1, 1):
                k = np.tile(color("#6b9440"), (n, 1)) * r.uniform(.8, 1.2, n)[:, None] * (.8 + .4 * u)
                p.append(briznas(r, q[:, 0], q[:, 1], q[:, 2] + .01, .056 * (1 - w * .80) + .008, np.full(n, .024), np.full(n, d + g * 1.05), np.full(n, .95), k * .85, k, 2))
    return p


def lamina(piezas):
    limpiar()
    malla("l", *juntar(piezas))
    h = hornear(R, 2.0, 32, .30)
    a = np.clip(h["alfa"], 0, 1)
    ao = np.clip(h["ao"] / np.maximum(a, .05) / np.percentile(h["ao"][a > .9], 95), 0, 1)
    k = h["color"] / np.maximum(a, .05)[..., None] * mezclar(.40, 1, ao)[..., None]
    # el color se extiende por debajo del recorte para que los mipmaps no traigan bordes negros
    for s in (2, 6, 18, 60):
        w = desenfocar(a, s); f = desenfocar(k * a[..., None], s) / np.maximum(w, 1e-4)[..., None]
        m = np.clip((w - .02) * 8, 0, 1) * (a < .5)
        k = np.where((m > .5)[..., None] & (k.sum(-1, keepdims=True) < 1e-3), f, k)
    k = np.where(k.sum(-1, keepdims=True) < 1e-3, h["color"][a > .9].mean(0), k)
    return k, suave(.25, .75, a)


def guardar_laminas(nombre, L):
    """Cuatro láminas en una imagen de 2 x 2: arriba, la de copa ancha y la de hoja chica; abajo, la rama de conífera y la fronda."""
    c = np.concatenate([np.concatenate([L[0][0], L[1][0]], 1), np.concatenate([L[2][0], L[3][0]], 1)])
    a = np.concatenate([np.concatenate([L[0][1], L[1][1]], 1), np.concatenate([L[2][1], L[3][1]], 1)])
    guardar_png(HORNO / f"{nombre}.png", np.concatenate([a_srgb(c), a[..., None]], -1))


if __name__ == "__main__":
    r = azar(77)
    guardar_laminas("hojas_color", [lamina(ramita(r, hoja(ROBLE), 330, .20, ("#4d7a2a", "#5d8a30", "#3f6a26", "#7d9a3c"))),
                                    lamina(ramita(r, hoja(ABEDUL, .2), 430, .145, ("#7ca03a", "#93b04a", "#698f34", "#b0b050"))),
                                    lamina(abeto(r)), lamina(helecho(r))])
    print("hojas listas")
