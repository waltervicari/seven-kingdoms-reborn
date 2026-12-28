"""Superficies paramétricas por secciones: la base de todo el modelo del soldado.

Cada parte del cuerpo o del equipo es una superficie P(u, v) sobre un rectángulo. De la misma
definición salen tres cosas, y por eso siempre coinciden:
  - la malla liviana (se muestrea en pocos nudos),
  - la versión detallada (se muestrea en cada texel, con pliegues y anillos de cota),
  - la UV (el rectángulo mismo) y los pesos del esqueleto.

Ejes de Blender: X = izquierda del soldado, -Y = adelante, Z = arriba. Alto total: 1.
7k-moderno. GPL-3.0-or-later. Sólo usa numpy.
"""
import numpy as np


# ---------------------------------------------------------------- interpolación
def pchip(xk, yk, x):
    """Cúbica monótona por tramos: pasa por las claves sin sobrepasarlas. yk puede tener columnas."""
    xk = np.asarray(xk, float)
    yk = np.asarray(yk, float)
    plano = yk.ndim == 1
    if plano:
        yk = yk[:, None]
    h = np.diff(xk)[:, None]
    d = np.diff(yk, axis=0) / h
    m = np.zeros_like(yk)
    if len(xk) == 2:
        m[:] = d
    else:
        a, b = d[:-1], d[1:]
        w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
        with np.errstate(divide="ignore", invalid="ignore"):
            arm = (w1 + w2) / (w1 / a + w2 / b)
        m[1:-1] = np.where(a * b > 0, arm, 0)
        m[0], m[-1] = d[0], d[-1]
    x = np.asarray(x, float)
    s = np.clip(x, xk[0], xk[-1])
    i = np.clip(np.searchsorted(xk, s, side="right") - 1, 0, len(xk) - 2)
    hh = (xk[i + 1] - xk[i])[..., None]
    t = ((s - xk[i])[..., None]) / hh
    y = ((1 + 2 * t) * (1 - t) ** 2 * yk[i] + t * (1 - t) ** 2 * hh * m[i]
         + t * t * (3 - 2 * t) * yk[i + 1] + t * t * (t - 1) * hh * m[i + 1])
    return y[..., 0] if plano else y


def suave(a, b, x):
    """Escalón suave entre a y b (acepta a > b)."""
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def campana(x, s):
    return np.exp(-(x / s) ** 2)


def unidad(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


# ---------------------------------------------------------------- ruido
def _hash(i, j, k):
    n = (i.astype(np.int64) * 374761393 + j.astype(np.int64) * 668265263 + k.astype(np.int64) * 2147483647) & 0x7FFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0x7FFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def ruido(p, escala, semilla=0):
    """Ruido de valor 3D en 0..1, continuo entre partes porque depende de la posición."""
    q = np.asarray(p, float) * escala + 100.0 + semilla * 17.31
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * f * (f * (f * 6 - 15) + 10)
    x, y, z = i[..., 0], i[..., 1], i[..., 2]
    fx, fy, fz = f[..., 0], f[..., 1], f[..., 2]
    r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (fx if dx else 1 - fx) * (fy if dy else 1 - fy) * (fz if dz else 1 - fz)
                r = r + w * _hash(x + dx, y + dy, z + dz)
    return r


def fbm(p, escala, octavas=4, semilla=0):
    r, a, t = 0, 1.0, 0
    for o in range(octavas):
        r = r + a * ruido(p, escala * 2 ** o, semilla + o)
        t += a
        a *= 0.5
    return r / t


# ---------------------------------------------------------------- superficies
class Tubo:
    """Sección superelíptica que recorre una línea central con marco propio en cada clave.

    claves: lista de dicts con c (centro), a (medio ancho sobre e1), f (medio espesor hacia -e2),
    b (hacia +e2), n (exponente: 2 elipse, más alto más cuadrado), y opcionales e1, e2, zs (corre en z
    los costados respecto de adelante y atrás; zb corre en z la parte de atrás).
    u = 0 sobre +e2 (atrás), 0,25 sobre -e1, 0,5 sobre -e2 (adelante), 0,75 sobre +e1.
    """

    def __init__(self, claves, e1=(1, 0, 0), e2=(0, 1, 0), pliegues=None, giro=0.0, v=None):
        filas = []
        for k in claves:
            filas.append([*k["c"], k["a"], k["f"], k.get("b", k["f"]), k.get("n", 2.0), k.get("zs", 0.0),
                          *k.get("e1", e1), *k.get("e2", e2), k.get("zb", 0.0)])
        self.t = np.array(filas, float)
        # v según el largo recorrido por la superficie, para que el texel mida parecido en todos lados
        ds = np.sqrt((np.diff(self.t[:, :3], axis=0) ** 2).sum(1) + np.diff(self.t[:, 3:6], axis=0).mean(1) ** 2
                     + np.diff(self.t[:, 7]) ** 2 * .5)
        self.largo = ds.sum()
        self.vk = np.concatenate([[0], np.cumsum(np.maximum(ds, 1e-5))])
        self.vk /= self.vk[-1]
        if v is not None:
            self.vk = np.array(v, float)
        self.pliegues = pliegues
        self.giro = giro

    def base(self, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        r = pchip(self.vk, self.t, v)
        th = 2 * np.pi * (u + self.giro)
        s, c = -np.sin(th), np.cos(th)
        a, f, b, n = r[..., 3], r[..., 4], r[..., 5], r[..., 6]
        prof = np.where(c > 0, b, f)
        rad = (np.abs(s / a) ** n + np.abs(c / prof) ** n) ** (-1 / n)
        e1, e2 = unidad(r[..., 8:11]), unidad(r[..., 11:14])
        p = r[..., :3] + (rad * s)[..., None] * e1 + (rad * c)[..., None] * e2
        p[..., 2] += r[..., 7] * s * s + r[..., 14] * suave(-.35, .75, c)
        return p

    def __call__(self, u, v, detalle=True):
        p = self.base(u, v)
        if self.pliegues is not None:
            h = self.pliegues(np.broadcast_to(u, p.shape[:-1]), np.broadcast_to(v, p.shape[:-1]), p, detalle)
            p = p + normal(self.base, u, v) * h[..., None]
        return p


class Lamina:
    """Superficie abierta dada por una función directa (u, v) -> xyz."""

    def __init__(self, fn, pliegues=None):
        self.base = fn
        self.pliegues = pliegues

    def __call__(self, u, v, detalle=True):
        p = self.base(u, v)
        if self.pliegues is not None:
            h = self.pliegues(np.broadcast_to(u, p.shape[:-1]), np.broadcast_to(v, p.shape[:-1]), p, detalle)
            p = p + normal(self.base, u, v) * h[..., None]
        return p


def normal(fn, u, v, e=1e-3):
    """Normal exterior: dP/du x dP/dv."""
    u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
    v0, v1 = np.clip(v - e, 0, 1), np.clip(v + e, 0, 1)
    du = fn(u + e, v) - fn(u - e, v)
    dv = fn(u, v1) - fn(u, v0)
    return unidad(np.cross(du, dv))
