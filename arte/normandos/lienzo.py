"""Herramientas para pintar materiales con numpy: ruido que se repite, relieve -> normal y oclusión, y el lienzo del atlas.

Las usan los pintores (pintar_*.py), mapa.py y suelos.py. Cada material se esculpe primero como relieve en píxeles y del relieve salen
la normal, la oclusión, los filos gastados y la mugre de los huecos: así todo coincide. No usa imágenes de nadie.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import struct
import zlib

import numpy as np

from atlas import ALTO, ANCHO, REG

SALIDA = pathlib.Path(__file__).parents[2] / ".sk/normandos"
f32 = np.float32


class _Azar:
    """El generador de turno. Cada material arranca del suyo (sembrar): retocar uno no cambia los demás."""

    def __init__(s):
        s.g = np.random.default_rng(1066)

    def __getattr__(s, n):
        return getattr(s.g, n)


G = _Azar()
TODOS = {}          # material -> (semilla, función)


def sembrar(n):
    G.g = np.random.default_rng(n)
    return G


def material(semilla):
    """Anota un pintor. La semilla es suya para siempre: no se usa el orden, así sumar o sacar uno no repinta los otros."""
    def deco(f):
        assert semilla not in [q for q, _ in TODOS.values()], f"semilla repetida: {f.__name__}"
        TODOS[f.__name__] = (semilla, f)
        return f
    return deco


def tam(reg):
    return REG[reg][3], REG[reg][2]


def cuadricula(h, w):
    Y, X = np.mgrid[0:h, 0:w].astype(f32)
    return Y, X


def ruido(h, w, beta=1.6, ax=1.0, ay=1.0, corte=0.0):
    """Ruido que se repite en los dos ejes. ax > 1 lo estira en horizontal, ay > 1 en vertical. Desvío 1."""
    fy = np.fft.fftfreq(h)[:, None] * ay
    fx = np.fft.rfftfreq(w)[None, :] * ax
    k = np.sqrt(fx * fx + fy * fy)
    k[0, 0] = 1
    a = np.where(k > corte, k ** -beta, 0)
    a[0, 0] = 0
    z = np.fft.irfft2(np.fft.rfft2(G.standard_normal((h, w))) * a, s=(h, w))
    return (z / z.std()).astype(f32)


def borrosa(a, s, rep_y=False):
    """Desenfoque gaussiano que respeta la repetición horizontal."""
    p = 0 if rep_y else int(s * 3) + 1
    b = np.pad(a, ((p, p), (0, 0)), "reflect") if p else a
    fy = np.fft.fftfreq(b.shape[0])[:, None]
    fx = np.fft.rfftfreq(b.shape[1])[None, :]
    z = np.fft.irfft2(np.fft.rfft2(b) * np.exp(-2 * (math.pi * s) ** 2 * (fx * fx + fy * fy)), s=b.shape)
    return (z[p:p + a.shape[0]] if p else z).astype(f32)


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mez(a, b, t):
    """Mezcla de colores o imágenes; t de h x w."""
    a, b = np.asarray(a, f32), np.asarray(b, f32)
    return a + (b - a) * t[..., None]


def rgb(*c):
    return np.array(c, f32) / 255


def rampa(x, cs):
    """x de 0 a 1 sobre una lista de colores 0-255."""
    cs = np.array(cs, f32) / 255
    x = np.clip(x, 0, 1) * (len(cs) - 1)
    i = np.minimum(x.astype(int), len(cs) - 2)
    return cs[i] + (cs[i + 1] - cs[i]) * (x - i)[..., None]


def n01(z, k=0.28):
    return np.clip(0.5 + z * k, 0, 1)


def convexo(alt, r, rep_y=False):
    """Cuánto sobresale cada punto de lo que lo rodea: filos arriba de 0, huecos abajo."""
    return alt - borrosa(alt, r, rep_y)


class Lienzo:
    def __init__(s, ancho=ANCHO, alto=ALTO):
        s.col = np.zeros((alto, ancho, 3), f32)
        s.mas = np.zeros((alto, ancho), f32)
        s.nor = np.zeros((alto, ancho, 3), f32)
        s.orm = np.zeros((alto, ancho, 3), f32)

    def poner(s, reg, col, alt, rug, metal=0.0, masc=0.0, fuerza=1.0, ao=1.0, radio=6, rep_y=False, filo=0.0, mugre=0.0):
        """alt está en pixeles: la normal es su pendiente real por 'fuerza'. 'filo' aclara los cantos y 'mugre' oscurece los huecos."""
        x, y, w, h = REG[reg]
        z = (slice(y, y + h), slice(x, x + w))
        dx = (np.roll(alt, -1, 1) - np.roll(alt, 1, 1)) / 2
        dy = (np.roll(alt, -1, 0) - np.roll(alt, 1, 0)) / 2 if rep_y else np.gradient(alt, axis=0)
        n = np.dstack([-dx * fuerza, dy * fuerza, np.ones_like(alt)])
        s.nor[z] = n / np.linalg.norm(n, axis=2, keepdims=True)
        hueco = sum(p * np.maximum(0, borrosa(alt, r, rep_y) - alt) / r for r, p in ((radio * .4, .55), (radio, .8), (radio * 3, .6)))
        oc = np.clip(1 - 1.3 * ao * hueco, .10, 1)
        if filo:
            col = col * (1 + filo * np.clip(convexo(alt, 2.2, rep_y) / 1.6, 0, 1))[..., None]
        if mugre:
            col = col * (1 - mugre * np.clip(1.25 * hueco, 0, 1))[..., None]
        s.col[z] = np.clip(col, 0, 1)
        s.orm[z] = np.dstack([oc, np.clip(rug, 0.05, 1) * np.ones_like(alt), np.ones_like(alt) * metal])
        s.mas[z] = masc
        return oc

    def gastar(s, reg, queda):
        """Cuánta pintura del reino le queda (0 a 1) a lo que el modelo marca como pintado. Se guarda en negativo; ver alfa()."""
        x, y, w, h = REG[reg]
        s.mas[y:y + h, x:x + w] = np.clip(queda, 0, 1) - 1

    def alfa(s):
        """Alfa del atlas: de 0 a 0,5 lo que se tiñe siempre (telas y escudos, 0 = entero); de 0,5 a 1, cuánta pintura le queda a lo pintado."""
        return 1 - np.where(s.mas < 0, -s.mas * .5, np.where(s.mas > .02, .5 + .5 * s.mas, 0))


def png(ruta, a):
    a = (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
    h, w, n = a.shape
    datos = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, w * n)], 1).tobytes()
    par = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    ruta.write_bytes(b"\x89PNG\r\n\x1a\n" + par(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {3: 2, 4: 6}[n], 0, 0, 0))
                     + par(b"IDAT", zlib.compress(datos, 1)) + par(b"IEND", b""))
