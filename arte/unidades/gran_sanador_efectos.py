"""Las dos texturas de los efectos del Gran Sanador: arte/unidades/construir.sh gran_sanador_efectos (un minuto). Siempre salen iguales.
  gran_sanador_efectos_nube_propio.webp   1024: cuatro bocanadas. R y G, hacia dónde mira la superficie; B, cuánto humo hay para atravesar; A, cuánto tapa
  gran_sanador_efectos_luz_propio.webp   1024: cuatro dibujos. Arriba a la izquierda, una mota de polvo de luz; a la derecha, la estrella de 1997; abajo, una hebra de luz y una pluma
Las usan sombreadores/gran_sanador_nube.gdshader y gran_sanador_brillo.gdshader. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import numpy as np

import taller_sabios as S


def paso(a, b, x):
    q = np.clip((x - a) / (b - a), 0, 1)
    return q * q * (3 - 2 * q)


def _dado(sem):
    return np.random.RandomState(sem).uniform(-1, 1, (33, 33, 33))


def ruido3(p, sem):
    t = _dado(sem)
    i = np.floor(p).astype(int)
    f = p - i
    f = f * f * f * (f * (f * 6 - 15) + 10)
    r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (f[..., 0] if a else 1 - f[..., 0]) * (f[..., 1] if b else 1 - f[..., 1]) * (f[..., 2] if c else 1 - f[..., 2])
                r = r + w * t[(i[..., 0] + a) % 33, (i[..., 1] + b) % 33, (i[..., 2] + c) % 33]
    return r


def frac(p, sem, oct_=4):
    return sum(.5 ** o * ruido3(p * 2.03 ** o, sem + o) for o in range(oct_)) / 1.6


def bocanada(sem, n=256, hondo=96):
    """Un pedazo de cúmulo: esferas apiladas, comidas por el ruido, atravesado de adelante para atrás."""
    g = np.random.RandomState(sem)
    e = np.linspace(-1, 1, n, dtype=np.float32)
    x, y = np.meshgrid(e * .92, -e * .92)
    zs = np.linspace(1, -1, hondo)
    bolas = [(0, 0, 0, .46)]
    for k in range(26):
        a, b = g.uniform(0, 2 * np.pi), g.uniform(-1, 1)
        r = g.uniform(.13, .30)
        d = (.62 - r) * g.uniform(.75, 1.08)
        q = np.sqrt(1 - b * b)
        bolas.append((np.cos(a) * q * d, np.sin(a) * q * d * .9, b * d, r))
    capa = np.zeros((n, n))                        # cuánto humo se lleva juntado
    frente, peso = np.zeros((n, n)), np.zeros((n, n))
    for z in zs:
        d = np.full((n, n), 9.0, np.float32)
        for bx, by, bz, r in bolas:
            q = np.sqrt((x - bx) ** 2 + (y - by) ** 2 + (z - bz) ** 2) - r
            k = .07
            h = np.maximum(k - np.abs(d - q), 0) / k
            d = np.minimum(d, q) - h * h * k / 4
        P = np.stack([x, y, np.full_like(x, z)], -1) + 5
        d = d + .20 * frac(P * 3.2, sem * 7 + 1) + .07 * frac(P * 11, sem * 7 + 9, 3)
        den = np.clip((.05 - d) / .30, 0, 1) ** 1.6 * 13 * 2 / hondo
        deja = np.exp(-capa * 1.6)
        frente += z * den * deja
        peso += den * deja
        capa += den
    alto = np.where(peso > 1e-4, frente / np.maximum(peso, 1e-4), -.6)
    tapa = 1 - np.exp(-capa * 1.25)
    alto = alto * paso(0, .25, tapa) - .6 * (1 - paso(0, .25, tapa))
    for _ in range(5):
        alto = (alto + np.roll(alto, 1, 0) + np.roll(alto, -1, 0) + np.roll(alto, 1, 1) + np.roll(alto, -1, 1)) / 5
    gy, gx = np.gradient(alto, 2 / n)
    N = np.stack([-gx, gy, np.full_like(gx, 1.15)], -1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    borde = paso(1.0, .62, np.sqrt(x * x + y * y) / .92)
    return np.stack([N[..., 0] * .5 + .5, N[..., 1] * .5 + .5, np.clip(capa / 2.6, 0, 1), tapa * borde], -1)


def grande(a, n):
    """Al tamaño del mapa, con una curva cúbica por eje."""
    for eje in (0, 1):
        m = a.shape[eje]
        x = np.clip((np.arange(n) + .5) * m / n - .5, 0, m - 1)
        i = np.floor(x).astype(int)
        f = (x - i).reshape((-1, 1, 1) if eje == 0 else (1, -1, 1))
        q = [np.take(a, np.clip(i + k, 0, m - 1), eje) for k in (-1, 0, 1, 2)]
        a = .5 * (2 * q[1] + (q[2] - q[0]) * f + (2 * q[0] - 5 * q[1] + 4 * q[2] - q[3]) * f * f + (3 * q[1] - q[0] - 3 * q[2] + q[3]) * f ** 3)
    return np.clip(a, 0, 1)


def luces(n=512):
    e = (np.arange(n) + .5) / n * 2 - 1
    x, y = np.meshgrid(e, -e)
    r, a = np.hypot(x, y), np.arctan2(y, x)
    P = np.stack([x * 3 + 7, y * 3 + 7, 0 * x + 4], -1)
    marco = paso(1.0, .82, r)
    # la mota: un núcleo, un halo comido por el ruido y unas rayitas de destello
    h = frac(P, 3)
    rayos = np.clip(.5 + .5 * ruido3(np.stack([np.cos(a) * 3.2 + 9, np.sin(a) * 3.2 + 9, r * .6], -1), 40), 0, 1) ** 2
    mota = 1.0 * np.exp(-(r / .10) ** 2) + .42 * np.exp(-(r / .30) ** 1.6) * (.72 + .5 * h) + .20 * rayos * np.exp(-(r / .42) ** 2)
    # la de cuatro puntas de su dibujo, con el filo blando y las puntas que se deshacen
    def punta(u, v, largo, fino):
        w = fino * np.clip(1 - np.abs(u) / largo, 0, 1) ** 1.7 + 1e-3
        return np.exp(-(v / w) ** 2) * np.clip(1 - np.abs(u) / largo, 0, 1) ** .8
    c, s = np.cos(np.pi / 4), np.sin(np.pi / 4)
    estrella = punta(y, x, .95, .085) + punta(x, y, .66, .085) + .35 * punta(x * c + y * s, x * s - y * c, .34, .07) + .35 * punta(x * c - y * s, x * s + y * c, .34, .07) + .55 * np.exp(-(r / .13) ** 2) + .22 * np.exp(-(r / .36) ** 1.7) * (.8 + .5 * h)
    # una hebra de luz, como seda en el agua: varias fibras que se juntan en las puntas
    hebra = np.zeros((n, n))
    for k in range(9):
        q = (k - 4) / 4
        eje = .30 * np.sin(x * 2.6 + .5) * (1 - x * x) + q * .17 * np.cos(x * 1.9 + q * 2.2) * (1 - x * x) ** .7 + .02 * np.sin(x * 9 + k)
        hebra += np.exp(-((y - eje) / (.012 + .020 * (1 - np.abs(q)))) ** 2) * (.35 + .65 * np.exp(-q * q * 2)) * (.6 + .4 * np.sin(x * 5 + k * 1.7))
    vela = .30 * np.sin(x * 2.6 + .5) * (1 - x * x)
    hebra = (.62 * hebra + .30 * np.exp(-((y - vela) / .15) ** 2)) * paso(1, .35, np.abs(x)) ** 1.3 * (.75 + .4 * h)
    # la pluma, curvada
    u = (x + .92) / 1.84
    eje = -.16 + .42 * (u - .5) ** 2 * 1.3
    v = (y - eje) / .27
    an = (.05 + .95 * paso(.09, .34, u) ** .7) * np.sqrt(np.clip(1 - (np.clip((u - .55) / .45, 0, 1)) ** 2, 0, 1)) * np.where(v > 0, 1.0, .72)
    f = u * 60 - np.abs(v) * 7 + .8 * h
    barba = .5 + .5 * np.sin(f * 2 * np.pi)
    en = np.clip((an - np.abs(v) - .05 * barba) * 14, 0, 1) * (u > 0) * (u < 1)
    corte = np.clip(1 - np.abs(u - .52 - np.abs(v) * .10) / .012, 0, 1) * (v < -.25)
    canon = np.exp(-(v / .055) ** 2) * (u > .01) * (u < .96)
    pl_a = np.maximum(en * (1 - corte), canon * paso(.5, .8, canon))
    pl_c = np.clip(.76 + .09 * barba * en + .22 * canon - .20 * paso(.35, 0, u) + .12 * paso(.7, 1, np.abs(v) / np.maximum(an, .02)), 0, 1)
    f3 = lambda k: np.stack([np.ones_like(k)] * 3 + [np.clip(k * marco, 0, 1)], -1)
    pluma = np.stack([pl_c, pl_c, np.clip(pl_c * 1.02, 0, 1), pl_a], -1)
    return np.concatenate([np.concatenate([f3(mota), f3(estrella)], 1), np.concatenate([f3(hebra), pluma], 1)], 0)


if __name__ == "__main__":
    b = [grande(bocanada(s), 512) for s in (2, 5, 8, 11)]
    for nombre, a in (("nube", np.concatenate([np.concatenate(b[:2], 1), np.concatenate(b[2:], 1)], 0)), ("luz", luces())):
        S.guardar(a[::-1], S.RAIZ / ".sk/unidades" / f"gran_sanador_efectos_{nombre}_propio.png")
