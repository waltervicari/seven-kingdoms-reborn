"""Las alas de Isis, armadas como las de un ave: un filo cubierto de plumitas en varias filas, y de ahí las remeras (diez primarias en la mano, doce secundarias en el antebrazo), las coberteras grandes,
una por remera, y las medianas y las chicas, que son filas enteras recortadas. Nacen detrás de los hombros y pasan por detrás de los brazos: así los brazos quedan libres para el
gesto, como en la lámina. Cada pluma tiene su largo, su giro y su tono, sacados de números con semilla. Lo usa isis.py. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import numpy as np

import cielo as C
from cielo import M, curva, suave, unidad
from isis_cuerpo import TALLA, A, rigido

lomo = rigido("pecho")


def linea(L):
    """Por dónde va el hueso del ala, del hombro a la punta de la mano, y dónde se dobla: (puntos, [codo, muñeca, dedo])."""
    b = lomo(A(L * .040, .058, .775))
    s = 1.0 if L > 0 else .985                               # no son iguales: una va un poco más alta y más cerrada
    e = b + A(L * .36, .20, .42 + .03 * (L < 0)) * TALLA / 2.0 * s
    m = e + A(L * .62, .05, .24 + .05 * (L < 0)) * TALLA / 2.0 * s
    d = m + A(L * .40, .12, .02) * TALLA / 2.0
    return b, e, m, d


class Ala:
    def __init__(s, L):
        s.L, s.l = L, "i" if L > 0 else "d"
        s.b, s.e, s.m, s.d = linea(L)
        p = np.array([s.b, s.b * .45 + s.e * .55 + A(0, -.01, .05), s.e + A(0, 0, .02), s.e * .5 + s.m * .5 + A(0, -.03, .035), s.m, s.m * .5 + s.d * .5 + A(0, 0, .02), s.d])
        s.eje = curva(p, 121)
        lar = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(s.eje, axis=0), axis=1))])
        s.u = lar / lar[-1]
        s.largo = lar[-1]
        s.u_e, s.u_m = (s.u[np.linalg.norm(s.eje - q, axis=1).argmin()] for q in (s.e, s.m))

    def en(s, u):
        u = np.clip(u, 0, 1)
        return np.stack([np.interp(u, s.u, s.eje[:, k]) for k in range(3)], -1)

    def tan(s, u):
        return unidad(s.en(np.asarray(u) + .02) - s.en(np.asarray(u) - .02))

    def va(s, u):
        """Hacia dónde apunta la pluma que nace ahí: las del hombro, para atrás y para abajo; las de la mano se abren en abanico hasta seguir la línea del ala."""
        u = np.asarray(u, float)
        t = [0, .25, .50, s.u_m, .82, .92, 1.0]
        f = lambda v: np.interp(u, t, v)
        return unidad(np.stack([s.L * f([.05, .15, .30, .50, .76, .92, 1.02]), f([.12, .13, .15, .19, .23, .21, .16]), f([-.97, -.94, -.88, -.77, -.52, -.24, .04])], -1))

    def arriba(s, u):
        """La cara de afuera del ala."""
        n = np.cross(s.tan(u), s.va(u)) * -s.L
        n = np.asarray(n)
        n = n - s.va(u) * (n * s.va(u)).sum(-1, keepdims=True)
        return unidad(n)

    def pesos(s, u, q):
        """u: dónde nace; q (n): cuánto se alejó del hueso, de 0 a 1. El hueso del ala, el manojo de plumas de ese tramo y sus puntas."""
        k1 = suave(s.u_e - .07, s.u_e + .07, u)
        k2 = suave(s.u_m - .05, s.u_m + .05, u)
        tr = [(1 - k1), k1 * (1 - k2), k2]
        q = np.asarray(q, float)
        a, b, c = np.clip(1 - 2.4 * q, 0, 1), 1 - np.abs(np.clip(q * 2.0 - .85, -1, 1)), np.clip(2 * q - .85, 0, 1)
        tot = a + b + c
        r = {}
        for i, k in enumerate(tr):
            for h, w in (("ala", a), ("plumas", b), ("puntas", c)):
                r[f"{h}{i + 1}_{s.l}"] = np.broadcast_to(k * w / tot, np.broadcast(k * w, q).shape).astype(float)
        return r


def largo_remera(a, u):
    return np.interp(u, [0, .10, .35, a.u_m, .80, .90, 1.0], [.40, .50, .60, .72, .885, .94, .765]) * TALLA / 2.0


COMBA, CAE = .09, .10


def arco(u, a, d, recta=False):
    """Cuánto se arquean todas las capas del ala a esa distancia del hueso, para que cada fila se apoye en la de abajo y ninguna la atraviese. recta: la de lejos, de una sola tabla."""
    l = largo_remera(a, u)
    x = np.clip(np.asarray(d, float) / l, 0, 1)
    return (-.018 * x if recta else COMBA * np.sin(np.pi * x) * .55 - CAE * x ** 2.2 + .55 * CAE * x ** 5) * l


def pluma(a, u, largo, ancho, sube=0.0, gira=0.0, comba=.10, cae=.10, barre=0.0, filas=5, cols=3, techo=.14, tuerce=0.0, abajo=False, de=0.0, apoyada=False):
    """Una pluma suelta: (V, T, uv (raíz a punta, filo de adelante a filo de atrás), pesos). Se arquea para abajo y se le levanta la punta, como cuando la lleva el aire."""
    va, up, t = a.va(u), a.arriba(u), a.tan(u)
    ro = lambda v, e, g: v * math.cos(g) + np.cross(e, v) * math.sin(g) + e * (e @ v) * (1 - math.cos(g))
    va = ro(va, up, gira)
    x = np.linspace(0, 1, filas)
    lado = unidad(np.cross(up, va)) * a.L                                      # hacia el filo de atrás de la pluma
    lado = -lado if lado @ t > 0 else lado
    c = a.en(u) + up * sube + va * de + np.outer(x, va) * largo + np.outer(comba * np.sin(np.pi * x) * .55 - cae * x ** 2.2 + .55 * cae * x ** 5, up) * largo + np.outer(x ** 2, lado) * barre * largo
    if apoyada:                                                                 # la cobertera: apoyada en las remeras, con la raíz hundida bajo la fila de arriba
        c = a.en(u) + np.outer(sube * suave(.0, .35, x) + arco(u, a, x * largo), up) + np.outer(x, va) * largo
    d = unidad(np.gradient(c, axis=0))
    P = np.zeros((filas, cols, 3))
    for i in range(filas):
        l = unidad(lado - d[i] * (lado @ d[i]))
        n = np.cross(d[i], l)
        n = n * np.sign(n @ up)
        g = tuerce * (1 - .5 * x[i])
        l, n = l * math.cos(g) + n * math.sin(g), n * math.cos(g) - l * math.sin(g)
        s = np.linspace(-1, 1, cols)
        P[i] = c[i] + np.outer(s, l) * ancho / 2 - np.outer(np.abs(s) ** 1.6, n) * techo * ancho / 2
    V, T, uv = C.grilla(P)
    if (np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]).sum(0) @ up) * (-1 if abajo else 1) < 0:
        T = T[:, ::-1]
    return V, T, uv, a.pesos(u, np.repeat(x, cols) * largo / largo_remera(a, u))


def fila(a, u0, u1, de, largo, sube, nu, nv=2, abajo=False, recta=False):
    """Una fila de coberteras chicas, en una sola lámina apoyada sobre las de abajo. largo y de (a cuánto del hueso nace): funciones de u. (V, T, uv (a lo largo del ala, raíz a punta), pesos)."""
    us, x = np.linspace(u0, u1, nu + 1), np.linspace(0, 1, nv + 1)
    P = np.zeros((nu + 1, nv + 1, 3))
    Q = np.zeros((nu + 1, nv + 1))
    for i, u in enumerate(us):
        va, up = a.va(u), a.arriba(u)
        l = largo(u)
        P[i] = a.en(u) + va * de(u) + np.outer(x, va) * l + np.outer(sube(u) * (1 - .30 * x) + arco(u, a, de(u) + x * l, recta), up)
        Q[i] = (de(u) + x * l) / largo_remera(a, u)
    V, T, uv = C.grilla(P)
    up = a.arriba((u0 + u1) / 2)
    if (np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]).sum(0) @ up) * (-1 if abajo else 1) < 0:
        T = T[:, ::-1]
    W = {}
    for i, u in enumerate(us):
        for h, w in a.pesos(u, Q[i]).items():
            W.setdefault(h, np.zeros((nu + 1, nv + 1)))[i] = w
    return V, T, uv, {h: w.ravel() for h, w in W.items()}


def borde(a, nu, vs, recta=False):
    """El filo de adelante: una sola lámina que da la vuelta, de la cara de adelante a la de atrás, afinada como el ala de un ave. vs: de -1 (donde termina adelante) a 1 (atrás); 0
    es el filo. (V, T, uv (a lo largo del ala, del filo hacia las plumas), pesos)."""
    us, vs = np.linspace(.004, .996, nu + 1), np.asarray(vs, float)
    P, Q = np.zeros((nu + 1, len(vs), 3)), np.zeros((nu + 1, len(vs)))
    x = np.abs(vs)
    for i, u in enumerate(us):
        va, up, c = a.va(u), a.arriba(u), a.en(u)
        ade = unidad(-va - a.tan(u) * (-va @ a.tan(u)))
        r = np.interp(u, [0, .05, .30, a.u_m, .85, 1.0], [.030, .034, .025, .021, .016, .007]) * TALLA / 2.0
        l = largo_remera(a, u) * .250
        alto = np.sign(vs) * (r * 1.75 * np.sqrt(np.clip(x, 0, 1)) * (1 - x) ** 1.1 + (.040 - .006 * x) * suave(0, .35, x) * (1 - .30 * suave(.8, 1, u)) * (1.5 if recta else 1))
        P[i] = c + np.outer(1 - suave(0, .55, x), ade) * r * 1.1 + np.outer(x * l, va) + np.outer(alto + arco(u, a, x * l, recta) * suave(.1, .6, x), up)
        Q[i] = x * l / largo_remera(a, u)
    V, T, _ = C.grilla(P)
    uv = np.stack([np.repeat(us, len(vs)), np.tile(x, nu + 1)], 1)
    m = P.mean(1)
    if (np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]) * (V[T].mean(1) - np.repeat(m, len(vs), 0)[T].mean(1))).sum() < 0:
        T = T[:, ::-1]
    W = {}
    for i, u in enumerate(us):
        for h, w in a.pesos(u, Q[i]).items():
            W.setdefault(h, np.zeros((nu + 1, len(vs))))[i] = w
    return V, T, uv, {h: w.ravel() for h, w in W.items()}


HUESOS = {}
for _L in (1, -1):
    _a, _l = Ala(_L), "i" if _L > 0 else "d"
    HUESOS |= {f"ala1_{_l}": (tuple(_a.b), "pecho"), f"ala2_{_l}": (tuple(_a.e), f"ala1_{_l}"), f"ala3_{_l}": (tuple(_a.m), f"ala2_{_l}")}
    for _i, _u in ((1, .18), (2, (_a.u_e + _a.u_m) / 2), (3, .90)):
        _p, _v = _a.en(_u), _a.va(_u)
        HUESOS |= {f"plumas{_i}_{_l}": (tuple(_p + _v * .12), f"ala{_i}_{_l}"), f"puntas{_i}_{_l}": (tuple(_p + _v * largo_remera(_a, _u) * .52), f"plumas{_i}_{_l}")}
