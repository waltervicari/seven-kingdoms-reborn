"""Curvas para que un golpe no se vea duro. Una pose se escribe como una lista de números y lugares con nombre (cuánto se agacha, dónde va la mano...), y acá se dice cuánto vale cada uno en
cada momento; con eso el guion arma la pose de nuevo en cada cuadro. Así los pies que pisan no resbalan, y la mano hace un arco en vez de ir de una pose a la otra.

    G = dict(baja=.06, inclina=20, mano=(-.5, -.2, .6))                                     # la guardia
    A = acto(.8, G, (.20, dict(inclina=-8, mano=(-.5, .3, 1.2))), (.417, dict(inclina=40, mano=(0, -.8, .9))), (.50, dict(mano=(.1, -.8, .6))), tarde=dict(cabeza=.03))
    v = A(t);  torso(v.baja, v.inclina)

Lo que una clave no nombra pasa de largo por ahí, sin frenar. Donde la curva va para el mismo lado en los dos tramos no se detiene: para que un golpe llegue con velocidad hay que poner otra clave
después, un poco más lejos. Donde da la vuelta, frena sola. No se pasa nunca de lo que dicen las claves: un rebote hay que escribirlo. 7k-moderno. GPL-3.0-or-later."""
from types import SimpleNamespace

import numpy as np


class Curva:
    def __init__(s, claves):
        claves = sorted(claves, key=lambda c: c[0])
        s.t = np.array([c[0] for c in claves], float)
        s.v = np.array([np.atleast_1d(np.asarray(c[1], float)) for c in claves])
        s.uno = np.ndim(claves[0][1]) == 0
        n, s.m = len(claves), np.zeros_like(s.v)
        assert (np.diff(s.t) > 1e-6).all(), "dos claves en el mismo momento"
        if n > 2:
            h = np.diff(s.t)[:, None]
            d = np.diff(s.v, axis=0) / h
            m = (d[:-1] * h[1:] + d[1:] * h[:-1]) / (h[:-1] + h[1:])
            tope = 3 * np.minimum(np.abs(d[:-1]), np.abs(d[1:]))
            s.m[1:-1] = np.where(d[:-1] * d[1:] > 0, np.sign(m) * np.minimum(np.abs(m), tope), 0)

    def __call__(s, t):
        if len(s.t) == 1 or t <= s.t[0]:
            r = s.v[0]
        elif t >= s.t[-1]:
            r = s.v[-1]
        else:
            i = int(np.searchsorted(s.t, t, side="right")) - 1
            h = s.t[i + 1] - s.t[i]
            x = (t - s.t[i]) / h
            r = (1 + 2 * x) * (1 - x) ** 2 * s.v[i] + x * (1 - x) ** 2 * h * s.m[i] + x * x * (3 - 2 * x) * s.v[i + 1] + x * x * (x - 1) * h * s.m[i + 1]
        return float(r[0]) if s.uno else r.copy()


def _s(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def acto(dura, guardia, *claves, tarde=None, vuelve=True):
    """f(segundos) -> los valores con nombre. Sale de la guardia y, si vuelve, termina en ella. tarde: {nombre: segundos que va detrás de los demás}, para lo que cuelga o acompaña."""
    c = {}
    for n, v in guardia.items():
        k = [(0.0, v)] + [(t, q[n]) for t, q in claves if n in q]
        if vuelve and k[-1][0] < dura - 1e-6:
            k.append((dura, v))
        c[n] = Curva(k)
    for t, q in claves:
        assert not set(q) - set(guardia), f"a los {t} s: {set(q) - set(guardia)} no está en la guardia"
    tarde = tarde or {}

    def f(t):
        r = {}
        for n, q in c.items():
            a = tarde.get(n, 0)
            r[n] = q(t - a * _s(t / .12) * (_s((dura - t) / .2) if vuelve else 1)) if a else q(t)
        return SimpleNamespace(**r)
    return f


def tiembla(t, desde, cuanto, veces=2.0, dura=.25):
    """Lo que queda vibrando después de un golpe seco: arranca de cero en «desde» y se apaga."""
    x = (t - desde) / dura
    return cuanto * np.sin(2 * np.pi * veces * x) * (1 - x) ** 2 if 0 < x < 1 else 0.0


def _cuat(R):
    k = np.array([1 + R[0, 0] - R[1, 1] - R[2, 2], 1 - R[0, 0] + R[1, 1] - R[2, 2], 1 - R[0, 0] - R[1, 1] + R[2, 2], 1 + np.trace(R)])
    j = int(k.argmax())
    q = [[k[0], R[0, 1] + R[1, 0], R[0, 2] + R[2, 0], R[2, 1] - R[1, 2]], [R[0, 1] + R[1, 0], k[1], R[1, 2] + R[2, 1], R[0, 2] - R[2, 0]],
         [R[0, 2] + R[2, 0], R[1, 2] + R[2, 1], k[2], R[1, 0] - R[0, 1]], [R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1], k[3]]][j]
    return np.array(q, float) / np.linalg.norm(q)


def entre(A, B, x):
    """De un giro a otro por el camino corto."""
    a, b = _cuat(np.asarray(A, float)), _cuat(np.asarray(B, float))
    c = a @ b
    a, c = (-a, -c) if c < 0 else (a, c)
    w = np.arccos(min(c, 1))
    q = a * (1 - x) + b * x if w < 1e-3 else (a * np.sin((1 - x) * w) + b * np.sin(x * w)) / np.sin(w)
    x, y, z, w = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def suelto(t0, desde, v, hasta, pica=.30, g=8.0):
    """Algo que se suelta a los t0 segundos: desde y hasta son (giro, lugar), v la velocidad que traía. Cae con esa gravedad (casilleros por segundo al cuadrado), pica dos veces y queda quieto."""
    R0, p0, R1, p1 = (np.asarray(q, float) for q in (*desde, *hasta))
    vz = float(np.clip(v[2], -2.0, 1.2))
    alto = max(p0[2] - p1[2], .01)
    T = (vz + np.sqrt(vz * vz + 2 * g * alto)) / g                      # cuándo toca
    llega = g * T - vz
    v1, v2 = llega * pica, llega * pica * pica
    a, b = 2 * v1 / g, 2 * v2 / g
    dura = T + a + b

    def f(t):
        x = t - t0
        if x < T:
            z = p0[2] + vz * x - g * x * x / 2
        elif x < T + a:
            z = p1[2] + v1 * (x - T) - g * (x - T) ** 2 / 2
        elif x < dura:
            z = p1[2] + v2 * (x - T - a) - g * (x - T - a) ** 2 / 2
        else:
            z = p1[2]
        m = min(x / dura, 1.0)
        # hasta tocar hace casi todo el camino; lo que falta, mientras pica
        k = 1 - (1 - m) ** 2
        e = np.array([*(p0[:2] + (p1[:2] - p0[:2]) * k), z])
        return entre(R0, R1, 1 - (1 - min(x / (T * 1.08), 1.0)) ** 1.6), e            # llega al suelo ya acostado: lo largo no se clava
    return f
