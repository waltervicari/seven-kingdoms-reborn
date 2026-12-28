"""Posar a uno que anda en dos patas: se dice dónde van la cadera, los pies, las manos y para dónde mira cada cosa, y salen los giros que pide taller_unidad.py.

    B = Bipedo(HUESOS)                       # {hueso: ((x, y, z), padre)}; mira a -Y y su derecha (_d) es -X
    q = B.pose()
    q.va("cadera", (0, .02, -.08), (12, 0, 0))              # cuánto se corre y cuánto gira, respecto de su padre
    q.pierna("d", (0, -.2, .05), punta=-15)                 # cuánto se corre el tobillo desde donde está parado, y cuánto baja (-) o sube la punta
    q.brazo("d", (-.3, -.4, .9), codo=(-1, .5, -.4), apunta=((0, -1, 0), (0, -1, .1)))      # dónde va la muñeca; hacia dónde el codo; qué lado de la mano, para dónde
    return q.sale()

Grados y casilleros. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import numpy as np
from mathutils import Matrix

from escultura import giro

_u = lambda v: np.asarray(v, float) / max(np.linalg.norm(v), 1e-12)


def _entre(a, b):
    """El giro más corto que lleva a hasta b."""
    a, b = _u(a), _u(b)
    v, c = np.cross(a, b), float(a @ b)
    if c < -.9999:
        o = _u(np.cross(a, (1, 0, 0) if abs(a[0]) < .9 else (0, 1, 0)))
        return 2 * np.outer(o, o) - np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c)


def _plano(d, n):
    d = _u(d)
    n = _u(n - (n @ d) * d)
    return np.stack([d, n, np.cross(d, n)], 1)


class Bipedo:
    def __init__(s, huesos):
        s.p0 = {n: np.array(p, float) for n, (p, _) in huesos.items()}
        s.padre = {n: q for n, (_, q) in huesos.items()}

    def pose(s):
        return Pose(s)


class Pose:
    def __init__(s, b):
        s.b, s.R, s.va_, s.suelto = b, {}, {}, {}

    # dónde está y cómo está girado un hueso, en el mundo
    def global_(s, h):
        if h is None:
            return np.eye(3), np.zeros(3)
        if h in s.suelto:
            return s.suelto[h]
        q = s.b.padre[h]
        R, p = s.global_(q)
        c = s.b.p0[h] - (s.b.p0[q] if q else 0)
        return R @ s.R.get(h, np.eye(3)), p + R @ (c + s.va_.get(h, 0))

    def donde(s, h, punto=None):
        """Dónde quedó ese hueso, o un punto que se modeló pegado a él."""
        R, p = s.global_(h)
        return p if punto is None else p + R @ (np.asarray(punto, float) - s.b.p0[h])

    def va(s, h, corre=(0, 0, 0), gira=(0, 0, 0)):
        s.va_[h], s.R[h] = np.asarray(corre, float), giro(*gira)

    def gira(s, h, x=0, y=0, z=0):
        s.R[h] = giro(x, y, z)

    def _de_mundo(s, h, R):
        s.R[h] = s.global_(s.b.padre[h])[0].T @ R

    def _dos(s, a, b, c, destino, polo, polo0):
        """a y b giran para que c llegue a destino, con la rodilla (o el codo) hacia polo. polo0: hacia dónde está en la pose de modelado."""
        A = s.donde(a)
        l1, l2 = np.linalg.norm(s.b.p0[b] - s.b.p0[a]), np.linalg.norm(s.b.p0[c] - s.b.p0[b])
        v = np.asarray(destino, float) - A
        d = min(np.linalg.norm(v), (l1 + l2) * .9985)
        t, polo = _u(v), np.asarray(polo, float)
        lado = _u(polo - (polo @ t) * t)
        x = (l1 * l1 + d * d - l2 * l2) / (2 * d)
        codo = A + t * x + lado * math.sqrt(max(l1 * l1 - x * x, 0))
        n = np.cross(t, lado)
        t0 = _u(s.b.p0[c] - s.b.p0[a])
        n0 = np.cross(t0, np.asarray(polo0, float))
        for h, u0, u1 in ((a, s.b.p0[b] - s.b.p0[a], codo - A), (b, s.b.p0[c] - s.b.p0[b], A + t * d - codo)):
            s._de_mundo(h, _plano(u1, n) @ _plano(u0, n0).T)

    def pierna(s, l, corre=(0, 0, 0), punta=0.0, abre=0.0, rodilla=(0, -1, 0)):
        """punta: grados, + levanta los dedos. abre: el pie hacia afuera."""
        f = -1 if l == "d" else 1
        z = f * abre
        r = np.array([rodilla[0] * f, *rodilla[1:]], float) + np.array([f * math.sin(math.radians(abre)), 0, 0])
        s._dos(f"muslo_{l}", f"pierna_{l}", f"pie_{l}", s.b.p0[f"pie_{l}"] + corre, r, (0, -1, 0))
        s._de_mundo(f"pie_{l}", giro(0, 0, z) @ giro(-punta, 0, 0))

    def brazo(s, l, donde, codo=None, apunta=None, mano=None):
        """donde: la muñeca, en el mundo. apunta = (dirección en la pose de modelado, dirección en el mundo[, otra, otra]). mano: giro respecto del antebrazo."""
        f = -1 if l == "d" else 1
        s._dos(f"brazo_{l}", f"antebrazo_{l}", f"mano_{l}", donde, codo if codo is not None else (f * .6, 1, -.3), (0, 1, 0))
        if apunta:
            R = s.global_(f"antebrazo_{l}")[0]
            R = _entre(R @ np.asarray(apunta[0], float), apunta[1]) @ R
            if len(apunta) > 2:                       # y otro lado de la mano, lo más parecido que se pueda
                e = _u(apunta[1])
                a, b = (np.asarray(q, float) for q in (R @ np.asarray(apunta[2], float), apunta[3]))
                a, b = a - (a @ e) * e, b - (b @ e) * e
                R = _entre(_u(a), _u(b)) @ R if _u(a) @ _u(b) > -.999 else (2 * np.outer(e, e) - np.eye(3)) @ R
            s._de_mundo(f"mano_{l}", R)
        elif mano:
            s.R[f"mano_{l}"] = giro(*mano)

    def solo(s, h, R, p):
        """Ese hueso va por su cuenta: su giro y su lugar en el mundo."""
        s.suelto[h] = np.asarray(R, float), np.asarray(p, float)

    def sale(s):
        r = {}
        for h, q in s.b.padre.items():
            R, p = s.global_(h)
            Rq, pq = s.global_(q)
            e = Matrix((Rq.T @ R).tolist()).to_euler("XYZ")
            va = Rq.T @ (p - pq) - (s.b.p0[h] - (s.b.p0[q] if q else 0))
            r[h] = tuple(math.degrees(g) for g in e), tuple(va)
        return r


def entre_poses(b, claves):
    """f(segundos) -> la pose, de una lista [(segundos, función que arma una Pose), ...]: cada una pasa a la siguiente con los giros del mundo, no hueso por hueso.
    El tercer dato, si está, es cómo acelera: "golpe" llega de una; "frena" sale de una y se va parando; si no, suave."""
    from mathutils import Quaternion
    listas = [(q[0], q[1](), q[2] if len(q) > 2 else "suave") for q in claves]
    dato = []
    for t, p, como in listas:
        loc = {}
        for h, q in b.padre.items():
            R, x = p.global_(h)
            Rq, xq = p.global_(q)
            loc[h] = Matrix((Rq.T @ R).tolist()).to_quaternion(), Rq.T @ (x - xq) - (b.p0[h] - (b.p0[q] if q else 0))
        dato.append((t, loc, como))

    def f(t):
        i = next((k for k in range(len(dato) - 1) if t <= dato[k + 1][0]), len(dato) - 2)
        (t0, a, _), (t1, c, como) = dato[i], dato[i + 1]
        x = min(max((t - t0) / (t1 - t0), 0), 1)
        x = {"golpe": x ** 2.2, "frena": 1 - (1 - x) ** 2, "parejo": x}.get(como, x * x * (3 - 2 * x))
        r = {}
        for h in b.padre:
            q0, q1 = a[h][0], c[h][0].copy()
            if q0.dot(q1) < 0:
                q1 = Quaternion((-q1.w, -q1.x, -q1.y, -q1.z))
            e = q0.slerp(q1, x).to_euler("XYZ")
            r[h] = tuple(math.degrees(g) for g in e), tuple(a[h][1] * (1 - x) + c[h][1] * x)
        return r
    return f


def desarmarse(b, pose, reposo, dura, azar, tarda=None, rebota=.25, hunde=0.0, desde=.75, empuja=.25):
    """f(fase, segundos): cada hueso se suelta de la pose y cae hasta su reposo = {hueso: (R, lugar)}, con un pique; al final, si se dice, el montón se hunde.
    tarda = {hueso: segundos hasta que se suelta}."""
    from mathutils import Quaternion
    ini = {h: pose.global_(h) for h in b.padre}
    q0 = {h: Matrix(ini[h][0].tolist()).to_quaternion() for h in ini}
    q1 = {h: Matrix(np.asarray(reposo[h][0]).tolist()).to_quaternion() for h in ini}
    tarda = tarda or {}
    vuelta = {h: Quaternion(tuple(azar.normal(size=3)), 0) for h in ini}

    def f(fase, t):
        q = Pose(b)
        for h in b.padre:
            p0, p1 = ini[h][1], np.asarray(reposo[h][1], float)
            cae = max(p0[2] - p1[2], .02)
            T = math.sqrt(cae / 3.2) * .8                # la gravedad que hace creíble a uno de este tamaño
            x = max(t - tarda.get(h, 0), 0) / T
            if x < 1:
                z = p0[2] - cae * x * x
            else:                                        # un pique, y se queda
                y = (x - 1) / .55
                z = p1[2] + cae * rebota * max(4 * y * (1 - y), 0) * .35 if y < 1 else p1[2]
            m = min(x / 1.35, 1)
            m = 1 - (1 - m) ** 1.6
            p = np.array([*(p0[:2] * (1 - m) + p1[:2] * m), z])
            a, c = q0[h], q1[h].copy()
            if a.dot(c) < 0:
                c = Quaternion((-c.w, -c.x, -c.y, -c.z))
            R = np.array(a.slerp(c, m).to_matrix())
            if hunde:
                p[2] -= hunde * max((fase - desde) / (1 - desde), 0) ** 1.5
            q.solo(h, R, p)
        return q.sale()
    return f
