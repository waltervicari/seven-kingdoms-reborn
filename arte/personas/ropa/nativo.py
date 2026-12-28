"""El puente a tela.c: lo compila la primera vez (hace falta gcc, igual que para el juego) y lo llama. 7k-moderno. GPL-3.0-or-later."""
import ctypes
import hashlib
import subprocess

import numpy as np

from medidas import AQUI, TRABAJO

_fuente = AQUI / "tela.c"
_so = TRABAJO / f"tela-{hashlib.sha256(_fuente.read_bytes()).hexdigest()[:12]}.so"
if not _so.exists():
    TRABAJO.mkdir(parents=True, exist_ok=True)
    _tmp = _so.with_suffix(f".{hashlib.sha256(str(id(_so)).encode()).hexdigest()[:6]}")
    # sin instrucciones propias de cada procesador: en todas las PC da lo mismo
    subprocess.run(["cc", "-O2", "-shared", "-fPIC", "-ffp-contract=off", "-o", str(_tmp), str(_fuente), "-lm"], check=True)
    _tmp.replace(_so)
_c = ctypes.CDLL(str(_so))
D, I, F = (lambda a: np.ascontiguousarray(a, np.float64)), (lambda a: np.ascontiguousarray(a, np.int32)), (lambda a: np.ascontiguousarray(a, np.float32))
_d, _i, _f = ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_int), ctypes.POINTER(ctypes.c_float)
_p = lambda a: a.ctypes.data_as({np.dtype("f8"): _d, np.dtype("i4"): _i, np.dtype("f4"): _f}[a.dtype])
_n = ctypes.c_double


class Campo:
    """La distancia a todo lo que choca, en una grilla: negativa adentro."""

    def __init__(s, lo, hi, h=.006):
        s.o, s.h = D(lo), h
        s.n = I(np.ceil((np.asarray(hi) - s.o) / h) + 1)
        s.d = np.full(int(np.prod(s.n.astype(int))), 1e3, np.float32)

    def cuerpo(s, V, T, banda=.009):
        V, T = D(V), I(T)
        _c.distancia_a_malla(_p(V), _p(T), len(T), _p(s.o), _n(s.h), _p(s.n), _n(banda), 1, _p(s.d))
        return s

    def tela(s, V, T, banda=.022):
        V, T = D(V), I(T)
        _c.distancia_a_malla(_p(V), _p(T), len(T), _p(s.o), _n(s.h), _p(s.n), _n(banda), 0, _p(s.d))
        return s

    def copia(s):
        r = object.__new__(Campo)
        r.o, r.h, r.n, r.d = s.o, s.h, s.n, s.d.copy()
        return r

    def en(s, P):
        """Distancia y dirección en cada punto."""
        P = D(P)
        r, g = np.empty(len(P)), np.empty((len(P), 3))
        _c.campo_en(_p(s.d), _p(s.o), _n(s.h), _p(s.n), len(P), _p(P), _p(r), _p(g))
        return r, g


class _Caida(ctypes.Structure):
    _fields_ = [(k, ctypes.c_int) for k in ("n", "ne", "nb", "na", "pasos", "sub")] + [(k, _n) for k in ("dt", "g", "roce", "separa", "grosor", "frena", "frena_fin", "empuje", "viscosa")] + [
        ("x", _d), ("w", _d), ("e", _i), ("l0", _d), ("ce", _d), ("b", _i), ("kb", _d), ("cb", _d), ("sdf", _f), ("o", _d), ("h", _n), ("dim", _i), ("v0", _i), ("v1", _i),
        ("ai", _i), ("az", _d), ("al", _d), ("a0", _d), ("a1", _d), ("adentro", _d)]


def caer(x, w, e, l0, ce, b, kb, cb, campo, v0, v1, ai, az, al, a0, a1, adentro, pasos, sub, dt, g, roce, separa, grosor, frena, frena_fin, empuje, viscosa):
    a = dict(x=D(x).copy(), w=D(w), e=I(e), l0=D(l0), ce=D(ce), b=I(b), kb=D(kb), cb=D(cb), sdf=campo.d, o=campo.o, dim=campo.n, v0=I(v0), v1=I(v1), ai=I(ai), az=D(az), al=D(al), a0=D(a0), a1=D(a1), adentro=D(adentro))
    q = _Caida(n=len(w), ne=len(e), nb=len(b), na=len(ai), pasos=pasos, sub=sub, dt=dt, g=g, roce=roce, separa=separa, grosor=grosor, frena=frena, frena_fin=frena_fin, empuje=empuje, viscosa=viscosa, h=campo.h,
               **{k: _p(v) for k, v in a.items()})
    _c.caer(ctypes.byref(q))
    return a["x"]


def triangulos(uv, attr, W, H):
    """Pinta triángulos (m, 3, 2) en píxeles con lo que cada esquina lleve (m, 3, k). Devuelve la imagen y qué triángulo hay en cada píxel."""
    uv, attr = D(uv), F(attr)
    k, W, H = attr.shape[2], int(W), int(H)
    out, quien = np.zeros((H, W, k), np.float32), np.full((H, W), -1, np.int32)
    _c.triangulos(_p(uv), _p(attr), len(uv), k, W, H, _p(out), _p(quien))
    return out, quien


def a_segmentos(q, segs, tope=9.0):
    """De cada punto de q (..., 2) al más cercano de los segmentos (m, 2, 2): la distancia, y a cuánto del comienzo de la lista."""
    f = q.shape[:-1]
    q = F(q.reshape(-1, 2))
    d, s = np.empty(len(q), np.float32), np.empty(len(q), np.float32)
    segs = D(segs).reshape(-1, 2, 2)
    s0 = D(np.concatenate([[0], np.cumsum(np.linalg.norm(segs[:, 1] - segs[:, 0], axis=1))]))
    _c.a_segmentos(_p(q), ctypes.c_long(len(q)), _p(segs), _p(s0), len(segs), ctypes.c_float(tope), _p(d), _p(s))
    return d.reshape(f), s.reshape(f)


def aliviar(P, tri, esq, isla, st, fijo, peso, meta):
    tri, esq = I(tri).copy(), I(esq).copy()
    P, st, fijo, peso, isla = D(P), D(st), I(fijo), D(peso), I(isla)
    k = _c.aliviar(len(P), _p(P), len(tri), _p(tri), _p(esq), _p(isla), _p(st), _p(fijo), _p(peso), int(meta))
    return tri[:k], esq[:k]


def ruido(q, escala, octavas=4, semilla=0):
    """Ruido suave de 0 a 1 en cada punto de q (..., 2 o 3)."""
    k = q.shape[-1]
    a = F(q.reshape(-1, k))
    r = np.empty(len(a), np.float32)
    _c.ruido(_p(a), ctypes.c_long(len(a)), k, _n(escala), octavas, semilla, _p(r))
    return r.reshape(q.shape[:-1])


def difuminar(im, r, peso=None):
    """Campana de radio r (en píxeles) sobre im (H, W[, k]); peso: cuánto vale cada píxel. Devuelve la imagen, y el peso si se lo dieron."""
    H, W = im.shape[:2]
    a = F(im.reshape(H, W, -1)).copy()
    w = np.ones((H, W), np.float32) if peso is None else F(peso).copy()
    _c.difuminar(_p(a), _p(w), H, W, a.shape[2], max(1, int(round(r))))
    a = a.reshape(im.shape)
    return a if peso is None else (a, w)


_c.arbol_nuevo.restype = ctypes.c_void_p
_c.arbol_borrar.argtypes = [ctypes.c_void_p]


class Arbol:
    """Triángulos ordenados para tirar rayos y buscar el más cercano. Tiene también ray_cast y find_nearest, como el BVHTree de Blender."""

    def __init__(s, V, T):
        s.V, s.T, s._b = D(V), I(T), None
        s._a = ctypes.c_void_p(_c.arbol_nuevo(_p(s.V), _p(s.T), len(s.T)))

    def __del__(s):
        _c.arbol_borrar(s._a)

    def cielo(s, P, N, dirs, lejos, sale):
        P, N, dirs = D(P), D(N), D(dirs)
        r = np.empty(len(P))
        _c.cielo(s._a, _p(P), _p(N), len(P), _p(dirs), len(dirs), _n(lejos), _n(sale), _p(r))
        return r

    def cercanos(s, P):
        """Qué triángulo, y cuánto pesa cada una de sus puntas."""
        P = D(P)
        k, b = np.empty(len(P), np.int32), np.empty((len(P), 3))
        _c.cercanos(s._a, _p(P), len(P), _p(k), _p(b))
        return k, b

    def _blender(s):
        if s._b is None:
            from mathutils.bvhtree import BVHTree
            s._b = BVHTree.FromPolygons(s.V.tolist(), s.T.tolist())
        return s._b

    def ray_cast(s, *a):
        return s._blender().ray_cast(*a)

    def find_nearest(s, *a):
        return s._blender().find_nearest(*a)
