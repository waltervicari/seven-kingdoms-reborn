"""El ruido en volumen de las nubes de Thor y de su tornado: frente3d/arte/unidades/thor_ruido.png, 64 rebanadas de 64 x 64 en una hoja de 8 x 8, que Godot abre como textura de tres
dimensiones y se repite para los tres lados. Rojo, copos redondos (celdas y ruido); verde, el detalle que les come el borde; azul, un ruido suave.
Lo corre construir.sh thor_ruido. GPL-3.0-or-later. Parte de 7k-moderno."""
import pathlib
import sys

import numpy as np

RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "arte/normandos"))
import lienzo  # noqa: E402

N = 64
g = (np.stack(np.meshgrid(*[np.arange(N)] * 3, indexing="ij"), -1).reshape(-1, 3) + .5) / N


def celdas(f, sem):
    """Qué tan cerca está de un punto, uno por casillero de una grilla de f, que da la vuelta. 1 encima."""
    az = np.random.default_rng(sem).uniform(0, 1, (f, f, f, 3))
    q = g * f
    i = np.floor(q).astype(int)
    d = np.full(len(q), 9.0)
    for x in (-1, 0, 1):
        for y in (-1, 0, 1):
            for z in (-1, 0, 1):
                j = i + [x, y, z]
                k = j % f
                d = np.minimum(d, np.linalg.norm(j + az[k[:, 0], k[:, 1], k[:, 2]] - q, axis=1))
    return np.clip(1 - d, 0, 1)


def suave(f, sem):
    """Ruido de gradientes que da la vuelta, de -1 a 1."""
    v = np.random.default_rng(sem).normal(size=(f, f, f, 3))
    v /= np.linalg.norm(v, axis=-1, keepdims=True)
    q = g * f
    i = np.floor(q).astype(int)
    t = q - i
    s = t ** 3 * (t * (t * 6 - 15) + 10)
    r = 0
    for x in (0, 1):
        for y in (0, 1):
            for z in (0, 1):
                k = (i + [x, y, z]) % f
                r = r + np.prod(np.where([x, y, z], s, 1 - s), 1) * ((t - [x, y, z]) * v[k[:, 0], k[:, 1], k[:, 2]]).sum(1)
    return r * 1.55


entre = lambda a: (a - np.percentile(a, .5)) / (np.percentile(a, 99.5) - np.percentile(a, .5))
fbm = suave(4, 1) + .5 * suave(8, 2) + .25 * suave(16, 3)
copos = entre(.60 * celdas(4, 11) + .26 * celdas(8, 12) + .14 * celdas(16, 13)) * .72 + .28 * entre(fbm)
fino = entre(.55 * celdas(8, 21) + .30 * celdas(16, 22) + .15 * celdas(32, 23))
v = np.stack([entre(copos), fino, entre(suave(4, 31) + .5 * suave(8, 32) + .25 * suave(16, 33))], 1).reshape(N, N, N, 3)      # (z, y, x)
hoja = v.reshape(8, 8, N, N, 3).transpose(0, 2, 1, 3, 4).reshape(8 * N, 8 * N, 3)
sale = RAIZ / "frente3d/arte/unidades/thor_ruido.png"
lienzo.png(sale, hoja)
print("thor_ruido.png", sale.stat().st_size // 1024, "KB")
