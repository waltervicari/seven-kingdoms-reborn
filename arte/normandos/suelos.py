"""La tierra que se repite (suelo_color, suelo_normal), que usa la obra, y el pasto de la escena de revisión.
Los edificios no traen suelo propio: la tierra pisada la pone el terreno.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import lienzo as tx  # noqa: E402

SALIDA = tx.SALIDA
f32 = np.float32


def tierra(n=1024):
    """Tierra apisonada con piedritas, pajitas y huellas. Se repite. El alfa del color es el relieve."""
    G = tx.sembrar(1066)
    fino, medio, gde = tx.ruido(n, n, .9), tx.ruido(n, n, 1.5), tx.ruido(n, n, 2.0)
    alt = 2.6 * medio + .7 * fino + 3.0 * gde
    c = tx.rampa(.5 + .13 * gde + .10 * medio + .05 * fino, [(78, 59, 38), (104, 81, 53), (125, 100, 67), (150, 124, 88)])
    Y, X = np.mgrid[0:n, 0:n]
    for _ in range(1500):         # piedritas
        r = min(9, 1.6 + G.pareto(2.2) * 1.5)
        cx, cy = G.integers(0, n), G.integers(0, n)
        k = int(r * 1.6) + 2
        yy, xx = np.mgrid[-k:k + 1, -k:k + 1].astype(f32)
        a, e = G.uniform(0, 3.14), G.uniform(.6, 1)
        q = np.hypot(xx * math.cos(a) + yy * math.sin(a), (-xx * math.sin(a) + yy * math.cos(a)) / e) / r
        m = tx.suave(1.08, .82, q)
        iy, ix = (cy + yy.astype(int)) % n, (cx + xx.astype(int)) % n
        tono = tx.rampa(np.array([G.random()]), [(108, 96, 80), (140, 128, 108), (172, 160, 138)])[0]
        c[iy, ix] = tx.mez(c[iy, ix], tono * (1 + .12 * (1 - q[..., None])), m * .9)
        alt[iy, ix] += m * r * .55 * np.sqrt(np.clip(1 - q * q * .8, 0, 1))
    for _ in range(900):          # pajitas y ramitas
        cx, cy, a, l = G.uniform(0, n), G.uniform(0, n), G.uniform(0, 6.28), G.uniform(8, 26)
        t = np.arange(0, l, .5)
        x, y = (cx + t * math.cos(a)).astype(int) % n, (cy + t * math.sin(a)).astype(int) % n
        c[y, x] = c[y, x] * .3 + .7 * tx.rampa(np.array([G.random()]), [(112, 86, 48), (176, 144, 88), (206, 178, 118)])[0]
        alt[y, x] += 1.2
    h = np.clip(.5 + (alt - alt.mean()) / (alt.std() * 5), 0, 1)
    dx = (np.roll(alt, -1, 1) - np.roll(alt, 1, 1)) / 2
    dy = (np.roll(alt, -1, 0) - np.roll(alt, 1, 0)) / 2
    nor = np.dstack([-dx * .45, dy * .45, np.ones_like(alt)])
    nor /= np.linalg.norm(nor, axis=2, keepdims=True)
    ao = np.clip(1 - .10 * np.maximum(0, tx.borrosa(alt, 4, True) - alt), .5, 1)
    tx.png(SALIDA / "suelo_color.png", np.dstack([c * ao[..., None], .15 + .85 * h]))
    tx.png(SALIDA / "suelo_normal.png", nor * .5 + .5)


def pasto(n=512):
    """Pasto simple, sólo para el piso de la escena de revisión. El del juego es el del terreno."""
    G = tx.G
    c = tx.rampa(.45 + .16 * tx.ruido(n, n, 1.7), [(52, 66, 24), (78, 96, 36), (104, 120, 50)])
    for _ in range(16000):
        cx, cy, a, l = G.uniform(0, n), G.uniform(0, n), G.normal(-1.57, .7), G.uniform(5, 15)
        t = np.arange(0, l, .7)
        x, y = (cx + t * math.cos(a)).astype(int) % n, (cy + t * math.sin(a)).astype(int) % n
        k = tx.rampa(np.array([G.random()]), [(50, 66, 22), (88, 108, 40), (128, 140, 62), (152, 148, 80)])[0]
        c[y, x] = k * (.65 + .5 * (t / l))[:, None]
    tx.png(SALIDA / "revision_pasto_color.png", c)


if __name__ == "__main__":
    SALIDA.mkdir(parents=True, exist_ok=True)
    tierra()
    pasto()
    print("pintado: suelo")
