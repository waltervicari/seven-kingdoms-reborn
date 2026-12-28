"""El taller de los monstruos con cuerpo: se los esculpe grandes, se los pinta punto por punto y se los achica para el juego. Lo corre bichos.sh.

Un guion (pfith.py es el ejemplo) hace, en este orden:
    m = Masa(lo, hi, h)                     # la arcilla: un campo de distancias, donde lo que se suma se funde con lo que hay
    m.malla(V, T, W)                        #   el cuerpo de MakeHuman ya acomodado a las articulaciones de este bicho (humano())
    m.mas(capsula(...), hueso, "piel", k)   #   una forma más, de qué hueso es, de qué está hecha, y cuánto se funde
    Parte("cuerpo", m.sacar(), ...)         # la malla fina, cuántos triángulos en cada nivel, cómo se corta para la textura y quién la pinta
    sacar("pfith", partes, HUESOS, movimientos, paso)
Los movimientos se escriben con Pose: a dónde va cada mano y cada pie, y los codos y las rodillas se doblan solos.

Ejes: X al este, Z para arriba, **mira a -Y**; su derecha (_d) es -X. Un casillero es 1 y un soldado mide 0,85.
Deja en frente3d/arte/unidades/ NOMBRE.glb (mallas cerca, juego y lejos), NOMBRE.tres, y las texturas en .sk/unidades: propio (el color y el recorte), normal y orm
(oclusión, rugosidad, metal). 7k-moderno. GPL-3.0-or-later.
"""
import json
import math
import os
import pathlib
import pickle
import struct
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.dont_write_bytecode = True
AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path[:0] = [str(AQUI), str(RAIZ / "arte/personas"), str(RAIZ / "arte/personas/ropa")]

import bpy  # noqa: E402
import numpy as np  # noqa: E402

import base  # noqa: E402
import cuerpo as C  # noqa: E402
import esqueleto as E  # noqa: E402
import malla as M  # noqa: E402
import prendas as R  # noqa: E402
import nativo as N  # noqa: E402
import entrega  # noqa: E402, F401  (al cargarse cambia lo lento de malla.py por lo de tela.c)
import piel  # noqa: E402
from piel import guardar, lineal, srgb  # noqa: E402, F401

SALIDA = RAIZ / "frente3d/arte/unidades"
TRABAJO = RAIZ / ".sk/unidades"
BORRADOR = bool(os.environ.get("BORRADOR"))
LADO, FINO, FPS = 1024, 1 if BORRADOR else 2, 30
HILOS = 6
_t0 = time.time()
v3 = lambda *a: np.array(a, float)
unidad = M.unidad


def suave(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mezcla(a, b, t):
    t = np.asarray(t)[..., None] if np.ndim(t) and np.ndim(t) < max(np.ndim(a), np.ndim(b)) or np.ndim(t) == 1 else t
    return np.asarray(a) * (1 - t) + np.asarray(b) * t


def color(h):
    """«#8a7a5c» en luz lineal."""
    return lineal(np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]))


def ruido(P, escala, octavas=4, semilla=0):
    return N.ruido(P, escala, octavas, semilla).astype(float)


def celdas(P, escala, semilla=0, azar=.9):
    """Manchas de Voronoi: a cuánto está el centro más cercano, a cuánto el segundo, y un número de 0 a 1 por celda."""
    q = np.asarray(P, float) * escala
    i0 = np.floor(q).astype(np.int64)
    f1, f2, quien = np.full(len(q), 9.0), np.full(len(q), 9.0), np.zeros(len(q))

    def hh(i, s):
        n = (i[:, 0] * 374761393 + i[:, 1] * 668265263 + i[:, 2] * 2147483647 + (s + semilla * 7) * 144665) & 0x7FFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0x7FFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for c in (-1, 0, 1):
                i = i0 + [a, b, c]
                p = i + .5 + (np.stack([hh(i, 1), hh(i, 2), hh(i, 3)], 1) - .5) * azar
                d = np.linalg.norm(q - p, axis=1)
                k = d < f1
                f2 = np.where(k, f1, np.minimum(f2, d))
                quien = np.where(k, hh(i, 4), quien)
                f1 = np.where(k, d, f1)
    return f1, f2, quien


def giro(x=0, y=0, z=0):
    """Matriz: primero alrededor de X, después de Y, después de Z. En grados."""
    a, b, c = np.radians([x, y, z])
    X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return Z @ Y @ X


def curva(puntos, n):
    """n + 1 puntos sobre una curva suave que pasa por todos. Vale para listas de cualquier largo de fila."""
    q = np.asarray(puntos, float)
    q = q[:, None] if q.ndim == 1 else q
    x = np.linspace(0, len(q) - 1, n + 1)
    i = np.minimum(x.astype(int), len(q) - 2)
    f = (x - i)[:, None]
    a, b, c, d = q[np.maximum(i - 1, 0)], q[i], q[i + 1], q[np.minimum(i + 2, len(q) - 1)]
    return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3)


# ---------------------------------------------------------------- formas: (función de distancia, esquina de abajo, esquina de arriba)
def elipsoide(c, r, R=None):
    c, r = np.asarray(c, float), np.broadcast_to(np.asarray(r, float), 3)
    R = np.eye(3) if R is None else np.asarray(R, float)            # sus columnas son los ejes del bulto

    def f(P):
        q = (P - c) @ R
        k0, k1 = np.linalg.norm(q / r, axis=-1), np.linalg.norm(q / (r * r), axis=-1)
        return np.where(k0 < 1e-6, -r.min(), k0 * (k0 - 1) / np.maximum(k1, 1e-9))
    e = np.abs(R) @ r
    return f, c - e, c + e


def capsula(a, b, ra, rb=None):
    a, b, rb = np.asarray(a, float), np.asarray(b, float), ra if rb is None else rb
    ab, m = b - a, max(ra, rb)

    def f(P):
        t = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-12), 0, 1)
        return np.linalg.norm(P - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)
    return f, np.minimum(a, b) - m, np.maximum(a, b) + m


def tubo(puntos, radios, n=None, chato=None):
    """Un gusano por esos puntos. chato=(dirección, cuánto): aplastado en esa dirección (0,5: la mitad de grueso)."""
    n = n or 5 * (len(puntos) - 1)
    q, r = curva(puntos, n), np.maximum(curva(radios, n)[:, 0], 1e-4)
    A = np.eye(3)
    if chato:
        d = unidad(np.asarray(chato[0], float))
        A = np.eye(3) + np.outer(d, d) * (1 / chato[1] - 1)
    qa = q @ A

    def f(P):
        P = P @ A
        m = np.full(P.shape[:-1], 9.0)
        for a, b, ra, rb in zip(qa, qa[1:], r, r[1:]):
            ab = b - a
            t = np.clip(((P - a) @ ab) / max(ab @ ab, 1e-12), 0, 1)
            m = np.minimum(m, np.linalg.norm(P - a - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t))
        return m * (chato[1] if chato and chato[1] < 1 else 1)
    return f, (q - r[:, None]).min(0), (q + r[:, None]).max(0)


# ---------------------------------------------------------------- la arcilla
def _sueltas(T, nv):
    """De qué pedazo es cada triángulo: el número del primer triángulo que lo compone."""
    e = np.arange(nv)
    while True:
        m = e[T].min(1)
        n = e.copy()
        for k in range(3):
            np.minimum.at(n, T[:, k], m)
        n = n[n]
        if (n == e).all():
            break
        e = n
    _, primero, inv = np.unique(e[T[:, 0]], return_index=True, return_inverse=True)
    return primero[inv.ravel()]


class Masa:
    def __init__(s, lo, hi, h):
        h = h * 1.6 if BORRADOR else h
        s.o, s.h = np.asarray(lo, float), h
        s.n = np.ceil((np.asarray(hi) - s.o) / h).astype(int) + 1          # x, y, z
        s.d = np.full(tuple(s.n[::-1]), 1.0, np.float32)
        s.formas, s.cuerpo = [], None

    def _caja(s, lo, hi, m):
        a = np.clip(np.floor((np.asarray(lo) - m - s.o) / s.h).astype(int), 0, s.n - 1)
        b = np.clip(np.ceil((np.asarray(hi) + m - s.o) / s.h).astype(int) + 1, 1, s.n)
        if (b <= a).any():
            return None, None
        ej = [s.o[k] + np.arange(a[k], b[k]) * s.h for k in range(3)]
        Z, Y, X = np.meshgrid(ej[2], ej[1], ej[0], indexing="ij")
        return tuple(slice(a[k], b[k]) for k in (2, 1, 0)), np.stack([X, Y, Z], -1)

    def malla(s, V, T, W, nombres, mat="piel"):
        """Un cuerpo ya hecho, con sus pesos por hueso."""
        m = R.tapar(dict(V=V, T=T, UV=np.zeros((len(T), 3, 2))))
        c = N.Campo(s.o, s.o + (s.n - 1) * s.h - s.h * .01, s.h)
        assert (np.array(c.n) == s.n).all(), (c.n, s.n)
        c.cuerpo(m["V"], m["T"])
        s.d = np.minimum(s.d, np.array(c.d, np.float32).reshape(s.d.shape))
        s.cuerpo = (N.Arbol(V, T), V, T, W, nombres, mat)

    def mas(s, forma, hueso, mat, k=.01):
        f, lo, hi = forma
        q, P = s._caja(lo, hi, k + .02)
        s.formas.append((f, lo, hi, hueso, mat))
        if q:
            a, b = s.d[q], f(P)
            w = np.maximum(k - np.abs(a - b), 0) / k if k > 0 else 0
            s.d[q] = np.minimum(a, b) - w * w * k / 4

    def menos(s, forma, k=.01, mat=None):
        """Saca. Con mat, lo de adentro del hueco es de otra cosa."""
        f, lo, hi = forma
        q, P = s._caja(lo, hi, k + .02)
        if q:
            a, b = s.d[q], -f(P)
            w = np.maximum(k - np.abs(a - b), 0) / k
            s.d[q] = np.maximum(a, b) + w * w * k / 4
        if mat:
            s.formas.append((lambda P: f(P) - .002, lo, hi, None, mat))

    def relieve(s, f, lo, hi):
        """Empuja la superficie para afuera f(punto) donde la haya."""
        q, P = s._caja(lo, hi, .0)
        if q:
            k = np.abs(s.d[q]) < .03
            a = s.d[q]
            a[k] -= f(P[k]).astype(np.float32)
            s.d[q] = a

    def en(s, P):
        c = object.__new__(N.Campo)
        c.o, c.h, c.n, c.d = N.D(s.o), s.h, N.I(s.n), N.F(s.d.reshape(-1))
        return c.en(P)

    def cerca_de(s, P, que):
        """{hueso o material: a cuánto está de P lo que es suyo}. que: 3, el hueso; 4, el material."""
        r = {}
        for q in s.formas:
            if q[que] is None:
                continue
            k = ((P > q[1] - .05) & (P < q[2] + .05)).all(1)
            if not k.any():
                continue
            d = r.setdefault(q[que], np.full(len(P), .2))
            d[k] = np.minimum(d[k], q[0](P[k]))
        if s.cuerpo and que == 4:
            A, V, T, W, nombres, mat = s.cuerpo
            t, w = A.cercanos(P)
            q = np.einsum("ij,ijk->ik", w, V[T[t]])
            d = np.linalg.norm(P - q, axis=1)
            r[mat] = np.minimum(r.get(mat, .2), d)
        return r

    def pesos(s, P, huesos, k=.012):
        """Con qué huesos se mueve cada punto: los de las formas que tiene más a mano y los del cuerpo."""
        nombres = list(huesos)
        W = np.zeros((len(P), len(nombres)))
        ds = s.cerca_de(P, 3)
        dc = np.full(len(P), 9.0)
        if s.cuerpo:
            A, V, T, Wc, nc, _ = s.cuerpo
            t, w = A.cercanos(P)
            q = np.einsum("ij,ijk->ik", w, V[T[t]])
            dc = np.linalg.norm(P - q, axis=1)
            wc = np.einsum("ij,ijk->ik", w, Wc[T[t]])
        mejor = np.minimum(dc, np.min(list(ds.values()), 0) if ds else 9.0)
        for h, d in ds.items():
            W[:, nombres.index(h)] += np.exp(-np.minimum((d - mejor) / k, 30) * 3)
        if s.cuerpo:
            e = np.exp(-np.minimum((dc - mejor) / k, 30) * 3)[:, None]
            for j, h in enumerate(nc):
                W[:, nombres.index(h)] += e[:, 0] * wc[:, j]
        return W / np.maximum(W.sum(1, keepdims=True), 1e-9)

    def sacar(s):
        """La superficie: un punto en cada celda por la que pasa, y una cara por cada lado que cruza."""
        d = s.d
        ad = d < 0
        nz, ny, nx = d.shape
        suma = np.zeros((nz - 1, ny - 1, nx - 1), np.int8)
        for z in (0, 1):
            for y in (0, 1):
                for x in (0, 1):
                    suma += ad[z:nz - 1 + z, y:ny - 1 + y, x:nx - 1 + x]
        act = np.argwhere((suma > 0) & (suma < 8))
        idx = np.full(suma.shape, -1, np.int64)
        idx[tuple(act.T)] = np.arange(len(act))
        ac, n = np.zeros((len(act), 3)), np.zeros(len(act))
        esq = [(z, y, x) for z in (0, 1) for y in (0, 1) for x in (0, 1)]
        val = [d[tuple((act + e).T)].astype(float) for e in esq]
        for i, a in enumerate(esq):
            for j, b in enumerate(esq):
                if j > i and sum(abs(p - q) for p, q in zip(a, b)) == 1:
                    k = (val[i] < 0) != (val[j] < 0)
                    t = np.where(k, val[i] / np.where(k, val[i] - val[j], 1), 0)[:, None]
                    ac += (np.array(a) + (np.array(b) - np.array(a)) * t) * k[:, None]
                    n += k
        V = (act + ac / n[:, None])[:, ::-1] * s.h + s.o
        Q = []
        for eje in range(3):                                   # 0 z, 1 y, 2 x
            u, v = [(1, 2), (2, 0), (0, 1)][eje]
            c0 = [slice(None)] * 3
            c1 = [slice(None)] * 3
            c0[eje], c1[eje] = slice(0, -1), slice(1, None)
            a, b = ad[tuple(c0)], ad[tuple(c1)]
            e = np.argwhere(a != b)
            k = (e[:, u] > 0) & (e[:, v] > 0) & (e[:, u] < d.shape[u] - 1) & (e[:, v] < d.shape[v] - 1)
            e = e[k]
            s_ = a[tuple(e.T)]
            du, dv = np.zeros(3, int), np.zeros(3, int)
            du[u], dv[v] = 1, 1
            q = np.stack([idx[tuple((e - du - dv).T)], idx[tuple((e - dv).T)], idx[tuple(e.T)], idx[tuple((e - du).T)]], 1)
            Q.append(np.where(s_[:, None], q[:, ::-1], q))
        Q = np.concatenate(Q)
        T = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
        nn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        vol = (V[T[:, 0]] * nn).sum()
        if vol < 0:
            T = T[:, ::-1]
        V = R.promediar(V, T, 2, cuanto=.35)
        c = _sueltas(T, len(V))                                      # sin migas ni burbujas de adentro
        n = np.bincount(c, minlength=len(T))
        nn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        vo = np.bincount(c, (V[T[:, 0]] * nn).sum(1), minlength=len(T))
        T = T[(n[c] > 400) & (vo[c] > 0)]
        us, inv = np.unique(T, return_inverse=True)
        Nn = unidad(R.promediar(M.normales(V, T), T, 5))            # sin los escaloncitos de la grilla
        return dict(V=V[us], T=inv.reshape(-1, 3), N=Nn[us])


# ---------------------------------------------------------------- el cuerpo de MakeHuman, acomodado a otro esqueleto
def humano(ficha, J, gordo={}, sin=("cabeza",)):
    """J: las articulaciones del bicho (cadera, cintura, pecho, cuello, cabeza y, de su lado derecho, clavicula, hombro, codo, muneca, nudillo, ingle, rodilla, tobillo,
    bola, punta). Cada tramo gira, se estira y engorda (gordo[hueso]) hasta ahí. sin: lo que no se usa. Devuelve V, T, W y los nombres de los huesos."""
    c = C.hacer(ficha)
    m = c.malla
    esc = J["_escala"]
    lado = lambda p, l: np.asarray(p, float) * ([1, 1, 1] if l == "d" else [-1, 1, 1])
    tr = {"cadera": (E.CADERA, E.CINTURA, "cadera", "cintura"), "columna": (E.CINTURA, E.PECHO, "cintura", "pecho"), "pecho": (E.PECHO, E.CUELLO, "pecho", "cuello"),
          "cuello": (E.CUELLO, E.CABEZA, "cuello", "cabeza"), "cabeza": (E.CABEZA, E.CORONILLA, "cabeza", "coronilla")}
    par = {"clavicula": (E.CLAVICULA, E.HOMBRO, "clavicula", "hombro"), "brazo": (E.HOMBRO, E.CODO, "hombro", "codo"), "antebrazo": (E.CODO, E.MUNECA, "codo", "muneca"),
           "mano": (E.MUNECA, E.NUDILLO, "muneca", "nudillo"), "muslo": (E.MUSLO, E.RODILLA, "ingle", "rodilla"), "pierna": (E.RODILLA, E.TOBILLO, "rodilla", "tobillo"),
           "pie": (E.TOBILLO, E.PUNTA, "tobillo", "bola"), "punta": (E.PUNTA, E.PUNTA_FIN, "bola", "punta")}
    A = {}
    for h, (a, b, x, y) in tr.items():
        A[h] = _tramo(a, b, J[x], J[y], gordo.get(h, 1) * esc)
    for l in "di":
        for h, (a, b, x, y) in par.items():
            A[f"{h}_{l}"] = _tramo(lado(a, l), lado(b, l), lado(J[x], l), lado(J[y], l), gordo.get(h, 1) * esc)
    de = {}
    for h in C.NOMBRES:
        b = h.rsplit("_", 1)[0]
        de[h] = f"mano_{h[-1]}" if b in ("dedos", "yemas", "pulgar") else h if h in A else "cadera"
    V = np.zeros_like(m["V"])
    for j, h in enumerate(C.NOMBRES):
        w = m["W"][:, j:j + 1]
        if w.any():
            L, t = A[de[h]]
            V += w * (m["V"] @ L.T + t)
    usa = ["cadera", "columna", "pecho", "cuello", "cabeza"] + [f"{h}_{l}" for l in "di" for h in ("clavicula", "brazo", "antebrazo", "mano", "muslo", "pierna", "pie", "punta")]
    W = np.zeros((len(V), len(usa)))
    for j, h in enumerate(C.NOMBRES):
        q = h.replace("yemas", "mano").replace("pulgar", "mano").replace("dedos", "mano")
        if m["W"][:, j].any():
            W[:, usa.index(q if q in usa else "cadera")] += m["W"][:, j]
    fuera = np.zeros(len(m["T"]), bool)
    for r in sin:
        fuera |= m["region"] == C.REGIONES.index(r)
    k = M.quedan(dict(V=V, T=m["T"], W=W), ~fuera)
    return k["V"], k["T"], k["W"], usa


def _tramo(a, b, x, y, g):
    a, b, x, y = (np.asarray(q, float) for q in (a, b, x, y))
    u = E.unidad(b - a)
    L = C._giro(b - a, y - x) @ (np.eye(3) * g + np.outer(u, u) * (np.linalg.norm(y - x) / np.linalg.norm(b - a) - g))
    return L, x - L @ a


# ---------------------------------------------------------------- las partes
class Parte:
    """malla: dict V, T (y N, W, UV si las trae). masa: de dónde salió, para los pesos y los materiales. hueso: rígida a ése. tris: cuántos en cada nivel (0: no está).
    cartas(P, N) -> un número por cara: por dónde se corta para la textura. pinta(L): ver Lienzo. dens: cuánta textura le toca; grande(P): qué islas llevan más. brilla: 1, luz propia.
    uv=True: la malla ya es la del juego y trae sus UV (en casilleros). lod: las mallas ya hechas de los otros niveles."""

    def __init__(s, nombre, malla, pinta, tris, masa=None, hueso=None, cartas=None, dens=1.0, brilla=0.0, imp=None, uv=False, liso=2, rayos=True, doble=False, grande=None):
        s.nombre, s.fina, s.pinta, s.tris, s.masa, s.hueso, s.cartas, s.dens, s.brilla, s.imp, s.uv, s.liso, s.rayos, s.doble, s.grande = nombre, malla, pinta, tris, masa, hueso, cartas, dens, brilla, imp, uv, liso, rayos, doble, grande
        s.fina.setdefault("N", M.normales(malla["V"], malla["T"]))


class Lienzo:
    """Lo que recibe quien pinta, un renglón por texel: P y N (de la malla fina), ao, filo (a favor: lomo; en contra: hueco), curva (lo mismo, más grande), mat (dict de
    0 a 1) y, si la parte trae UV propias, st. Llena color (lineal), h (relieve, en casilleros), rug, metal y alfa."""

    def __init__(s, P, Nn, **k):
        s.P, s.N = P, Nn
        s.__dict__.update(k)
        n = len(P)
        s.color, s.h, s.rug, s.metal, s.alfa = np.full((n, 3), .2), np.zeros(n), np.full(n, .7), np.zeros(n), np.ones(n)

    def pon(s, k, color=None, rug=None, metal=None):
        k = np.clip(np.broadcast_to(np.asarray(k, float), len(s.P)), 0, 1)
        if color is not None:
            s.color = s.color * (1 - k)[:, None] + np.asarray(color) * k[:, None]
        if rug is not None:
            s.rug = s.rug * (1 - k) + rug * k
        if metal is not None:
            s.metal = s.metal * (1 - k) + metal * k


def _achicar(m, meta, imp=None):
    """La malla fina a unos `meta` triángulos (Blender, juntando lados)."""
    ob = C.a_objeto("fina", dict(V=m["V"], T=m["T"], UV=np.zeros((len(m["T"]), 3, 2))))
    d = ob.modifiers.new("d", "DECIMATE")
    d.ratio = min(1.0, meta / len(m["T"]))
    if imp is not None:
        g = ob.vertex_groups.new(name="imp")
        for q in np.unique(np.round(imp, 2)):
            g.add(np.nonzero(np.round(imp, 2) == q)[0].tolist(), float(1 - .95 * q), "REPLACE")      # con cero, ese punto no se junta nunca
        d.vertex_group, d.vertex_group_factor = "imp", .3
    R._aplicar(ob)
    ob.data.calc_loop_triangles()
    V = np.array([v.co[:] for v in ob.data.vertices], float)
    T = np.array([t.vertices[:] for t in ob.data.loop_triangles], int)
    bpy.data.objects.remove(ob)
    return V, T


def _tapada(m, celda=.0075, gordo=.002):
    """La misma, sin las rendijas chicas (entre los dientes, entre los dedos y el asta): cada una es un agujero que no deja seguir juntando lados."""
    ob = C.a_objeto("x", dict(V=m["V"] + m["N"] * gordo, T=m["T"], UV=np.zeros((len(m["T"]), 3, 2))))
    r = ob.modifiers.new("r", "REMESH")
    r.mode, r.voxel_size = "VOXEL", celda
    R._aplicar(ob)
    g = C.de_objeto(ob)
    bpy.data.objects.remove(ob)
    return dict(V=g["V"] - M.normales(g["V"], g["T"]) * gordo, T=g["T"])


def _cortar(V, T, lab, liso, grande=None):
    """Etiquetas parejas (la de la mayoría de sus vecinas) y sin islitas; después, costuras y despliegue."""
    lados = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    cara = np.tile(np.arange(len(T)), 3)
    o = np.lexsort((np.sort(lados, 1)[:, 1], np.sort(lados, 1)[:, 0]))
    s = np.sort(lados, 1)[o]
    j = np.nonzero((s[1:] == s[:-1]).all(1))[0]
    f, g = cara[o[j]], cara[o[j + 1]]
    lab = np.unique(lab, return_inverse=True)[1]
    for _ in range(liso * 3):
        c = np.zeros((len(T), lab.max() + 1))
        np.add.at(c, (f, lab[g]), 1)
        np.add.at(c, (g, lab[f]), 1)
        c[np.arange(len(T)), lab] += 1.01
        lab = c.argmax(1)
    for _ in range(12):                                          # cada mancha suelta y chica pasa a la de al lado
        comp = np.arange(len(T))
        while True:
            n = comp.copy()
            k = lab[f] == lab[g]
            np.minimum.at(n, f[k], comp[g[k]])
            np.minimum.at(n, g[k], comp[f[k]])
            if (n == comp).all():
                break
            comp = n
        cu = np.bincount(comp, minlength=len(T))[comp]
        chica = cu < (14 if len(T) > 1500 else 5)
        k = lab[f] != lab[g]
        a = np.concatenate([f[k], g[k]])
        b = np.concatenate([g[k], f[k]])
        q = chica[a] & (cu[b] > cu[a])
        if not q.any():
            break
        lab = lab.copy()
        lab[a[q]] = lab[b[q]]
    me = bpy.data.meshes.new("x")
    me.from_pydata(V.tolist(), [], T.tolist())
    me.uv_layers.new(name="uv")
    ob = bpy.data.objects.new("x", me)
    bpy.context.scene.collection.objects.link(ob)
    k = lab[f] != lab[g]
    cose = {tuple(x) for x in s[j[k]].tolist()}
    for e in me.edges:
        e.use_seam = tuple(sorted(e.vertices[:])) in cose
    R._activo(ob)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=.01)
    bpy.ops.object.mode_set(mode="OBJECT")
    uv = np.zeros(len(me.loops) * 2)
    me.uv_layers.active.data.foreach_get("uv", uv)
    T2 = np.array([p.vertices[:] for p in me.polygons])
    bpy.data.objects.remove(ob)
    uv = uv.reshape(-1, 3, 2)
    # cada isla, a la escala de lo que cubre. La de Blender dejaba las de dos o tres triángulos gigantes, y se comían la textura
    _, inv = np.unique(np.concatenate([T2.reshape(-1, 1).astype(float), np.round(uv.reshape(-1, 2), 6)], 1), axis=0, return_inverse=True)
    comp = _sueltas(inv.reshape(-1, 3), inv.max() + 1)
    a3 = np.linalg.norm(np.cross(V[T2[:, 1]] - V[T2[:, 0]], V[T2[:, 2]] - V[T2[:, 0]]), axis=1) / 2
    a2 = np.abs((uv[:, 1, 0] - uv[:, 0, 0]) * (uv[:, 2, 1] - uv[:, 0, 1]) - (uv[:, 2, 0] - uv[:, 0, 0]) * (uv[:, 1, 1] - uv[:, 0, 1])) / 2
    esc = np.sqrt(np.bincount(comp, a3, minlength=len(T)) / np.maximum(np.bincount(comp, a2, minlength=len(T)), 1e-14))
    if grande:                                                   # la cara, con más textura que lo demás
        n = np.maximum(np.bincount(comp, minlength=len(T)), 1)[:, None]
        c = np.stack([np.bincount(comp, V[T2].mean(1)[:, k], minlength=len(T)) for k in range(3)], 1) / n
        esc = esc * np.where(grande(c), 1.4, 1.0)
    return T2, uv * np.minimum(esc[comp], 1e3)[:, None, None]


def _area(q):
    return np.abs((q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 2, 0] - q[:, 0, 0]) * (q[:, 1, 1] - q[:, 0, 1])).sum() / 2


def _acomodar(uvs):
    """Todas las islas de todas las partes en un cuadrado, sin cambiarles la escala entre ellas."""
    T = np.arange(sum(len(u) for u in uvs) * 3).reshape(-1, 3)
    U = np.concatenate(uvs)
    llave = np.concatenate([np.repeat(np.arange(len(uvs)), [len(u) * 3 for u in uvs])[:, None], np.round(U.reshape(-1, 2), 6)], 1)
    _, inv = np.unique(llave, axis=0, return_inverse=True)
    inv = inv.ravel()
    P = np.zeros((inv.max() + 1, 3))
    P[inv, :2] = U.reshape(-1, 2)
    P[inv, 2] = np.repeat(np.arange(len(uvs)), [len(u) * 3 for u in uvs])
    me = bpy.data.meshes.new("x")
    F = inv[T]
    bien = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])
    me.from_pydata(P.tolist(), [], F[bien].tolist())
    assert len(me.polygons) == bien.sum()
    me.uv_layers.new(name="uv").data.foreach_set("uv", U[bien].reshape(-1))
    ob = bpy.data.objects.new("x", me)
    bpy.context.scene.collection.objects.link(ob)
    R._activo(ob)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, rotate_method="CARDINAL", scale=True, margin_method="FRACTION", margin=.005, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    uv = np.zeros(len(me.loops) * 2)
    me.uv_layers.active.data.foreach_get("uv", uv)
    bpy.data.objects.remove(ob)
    r = np.zeros_like(U)
    r[bien] = uv.reshape(-1, 3, 2)
    cortes = np.cumsum([len(u) for u in uvs])[:-1]
    return np.split(r, cortes)


def _de_a_pedazos(f, *aa, de=60000):
    """f(pedazo de cada uno), en varios hilos: numpy y tela.c los dejan correr. Da lo mismo que de una vez."""
    n = len(aa[0])
    with ThreadPoolExecutor(HILOS) as h:
        return list(h.map(lambda i: f(*[None if a is None else a[i:i + de] for a in aa]), range(0, max(n, 1), de)))


def _curvatura(m, vueltas):
    n = m["N"]
    V = R.promediar(m["V"], m["T"], vueltas, cuanto=.7)
    return ((m["V"] - V) * n).sum(1)


def hornear(nombre, partes):
    H, W = LADO * FINO, LADO * FINO
    arbol = piel.arbol([dict(V=p.fina["V"], T=p.fina["T"]) for p in partes if p.rayos])
    dirs = piel._direcciones(24 if BORRADOR else 72)
    col, hh, rug, met, occ, alfa = np.zeros((H, W, 3)), np.zeros((H, W)), np.zeros((H, W)), np.zeros((H, W)), np.ones((H, W)), np.ones((H, W))
    nor = np.zeros((H, W, 3))
    nor[..., 2] = 1
    hay = np.zeros((H, W), bool)
    paso_u = np.ones((H, W, 2))
    for p, m in [(p, m) for p in partes for m in p.mallas]:
        f = p.fina
        t, s = M.tangentes(m["V"], m["T"], m["UV"], m["N"])
        extra = [m["ST"]] if "ST" in m else []
        a = np.concatenate([m["V"][m["T"]], m["N"][m["T"]], t, s[..., None]] + extra, 2)
        im, ve = M.raster(m["UV"], a, W, H)
        q = im[ve]
        P, Nb, tt, ss = q[:, :3], unidad(q[:, 3:6]), q[:, 6:9], np.sign(q[:, 9])
        # del punto de la malla del juego al de la fina
        fa = N.Arbol(f["V"], f["T"])
        tr, w = (np.concatenate(x) for x in zip(*_de_a_pedazos(fa.cercanos, P)))
        if "ao" not in f:
            cielo = lambda s: np.concatenate(_de_a_pedazos(lambda a, b: arbol.cielo(a, b, dirs, .30, .003), f["V"], f["N"] * s, de=15000))
            f["ao"] = np.maximum(cielo(1), cielo(-1)) if p.doble else cielo(1)
            f["c1"], f["c2"] = (_curvatura(f, 3), _curvatura(f, 25)) if not p.uv else (np.zeros(len(f["V"])),) * 2
        lee = lambda x: np.einsum("ij,ij...->i...", w, x[f["T"][tr]])
        Pf, Nf = (P, Nb) if p.uv else (lee(f["V"]), unidad(lee(f["N"])))
        if getattr(p, "mueve", None):                          # hecha en su propio lugar: se pinta ahí
            Pf, Nf0 = (Pf - p.mueve[1]) @ p.mueve[0], Nf @ p.mueve[0]
        else:
            Nf0 = Nf

        def pintar(P_, N_, ao, c1, c2, st):
            mats = {}
            if p.masa:
                ds = p.masa.cerca_de(P_, 4)
                mejor = np.min(list(ds.values()), 0)
                e = {k: np.exp(-np.minimum((d - mejor) / .0013, 30)) for k, d in ds.items()}
                tot = sum(e.values())
                mats = {k: x / tot for k, x in e.items()}
            L = Lienzo(P_, N_, ao=ao, filo=c1 * 1000, curva=c2 * 1000, mat=mats, st=st)
            L.m = lambda k: L.mat.get(k, np.zeros(len(P_)))
            p.pinta(L)
            return L.color, L.h, L.rug, L.metal, L.alfa, L.ao
        L = Lienzo(Pf[:1], Nf0[:1])
        L.color, L.h, L.rug, L.metal, L.alfa, L.ao = (np.concatenate(x) for x in zip(*_de_a_pedazos(pintar, Pf, Nf0, lee(f["ao"]), lee(f["c1"]), lee(f["c2"]), q[:, 10:] if extra else None)))
        col[ve], hh[ve], rug[ve], met[ve], alfa[ve] = np.clip(L.color, 0, 1), L.h, L.rug, L.metal, L.alfa
        occ[ve] = np.clip(L.ao, 0, 1)
        nor[ve] = M.a_tangente(Nf, Nb, tt, ss)
        # cuánto mide un texel, para pasar el relieve a pendiente
        uvm = m["UV"] * [W, H]
        aw = np.linalg.norm(np.cross(m["V"][m["T"][:, 1]] - m["V"][m["T"][:, 0]], m["V"][m["T"][:, 2]] - m["V"][m["T"][:, 0]]), axis=1).sum() / 2
        paso_u[ve] = math.sqrt(aw / max(_area(uvm), 1e-9))
        peor = np.abs(np.cross(uvm[:, 1] - uvm[:, 0], uvm[:, 2] - uvm[:, 0])).max() / 2 / (W * H)
        assert p.uv or peor < .004, f"{p.nombre}: un triángulo solo ocupa el {peor:.0%} de la textura"
        choca = (hay & ve).sum()
        hay |= ve
        print(f"  {p.nombre}: {ve.sum() / ve.size:.0%} de la textura, un texel del juego = {math.sqrt(aw / max(_area(uvm), 1e-9)) * FINO:.4f}{f', {choca} encimados' if choca > 40 * FINO else ''}   ({time.time() - _t0:.0f} s)", flush=True)
    todo = np.concatenate([col, hh[..., None], rug[..., None], met[..., None], occ[..., None], alfa[..., None]], 2)
    todo = M.rellenar(todo, hay, 10 * FINO)
    nor = M.rellenar(nor, hay, 10 * FINO)
    h = todo[..., 3]
    gx, gy = np.zeros_like(h), np.zeros_like(h)
    gx[:, 1:-1], gy[1:-1] = (h[:, 2:] - h[:, :-2]) / 2, (h[2:] - h[:-2]) / 2
    gx, gy = np.clip(gx / paso_u[..., 0], -1.6, 1.6) * hay, np.clip(gy / paso_u[..., 1], -1.6, 1.6) * hay
    nor = unidad(nor) / np.maximum(unidad(nor)[..., 2:], .15)
    nor[..., 0] -= gx
    nor[..., 1] -= gy
    nor = unidad(nor)
    # lo hondo del relieve también es más oscuro
    hondo = np.clip((N.difuminar(h.astype(np.float32), 4 * FINO) - h) / np.maximum(paso_u[..., 0] * 5, 1e-9), 0, 1) * hay
    todo[..., 6] *= 1 - .55 * hondo
    chico = lambda a: a.reshape(LADO, FINO, LADO, FINO, -1).mean((1, 3))
    todo, nor = chico(todo), unidad(chico(nor))
    guardar(TRABAJO / f"{nombre}_propio.png", np.concatenate([srgb(todo[..., :3]), todo[..., 7:]], 2))
    guardar(TRABAJO / f"{nombre}_normal.png", nor * .5 + .5)
    guardar(TRABAJO / f"{nombre}_orm.png", np.stack([todo[..., 6], np.clip(todo[..., 4], .05, 1), todo[..., 5]], 2))


# ---------------------------------------------------------------- el archivo
_eje = lambda v: np.stack([v[..., 0], v[..., 2], -v[..., 1]], -1)


def _vertices(m):
    t, s = M.tangentes(m["V"], m["T"], m["UV"], m["N"])
    n = len(m["T"]) * 3
    k = np.concatenate([m["T"].reshape(n, 1).astype(float), np.round(m["UV"].reshape(n, 2), 5), s.reshape(n, 1)], 1)
    _, pr, inv = np.unique(k, axis=0, return_index=True, return_inverse=True)
    v = m["T"].reshape(n)[pr]
    W = m["W"][v]
    h = np.argsort(-W, 1, kind="stable")[:, :4]
    w = np.take_along_axis(W, h, 1)
    w = np.where(w < .01, 0, w)
    w = w / w.sum(1, keepdims=True)
    uv = m["UV"].reshape(n, 2)[pr]
    c = np.zeros((len(v), 4))
    c[:, 0], c[:, 1] = m["brilla"][v], m["tono"][v]
    return dict(POSITION=_eje(m["V"][v]), NORMAL=_eje(unidad(m["N"][v])), TANGENT=np.concatenate([_eje(t.reshape(n, 3)[pr]), s.reshape(n, 1)[pr]], 1),
                TEXCOORD_0=np.stack([uv[:, 0], 1 - uv[:, 1]], 1), COLOR_0=c, JOINTS_0=np.where(w > 0, h, 0), WEIGHTS_0=w), inv.reshape(-1, 3)


def escribir(ruta, mallas, huesos, clips):
    """huesos: nombre -> (punto, padre). clips: nombre -> [(cuaterniones xyzw, corrimientos) por cuadro]. Byte por byte igual cada vez."""
    bin_, vistas, acc = bytearray(), [], []

    def poner(a, tipo, comp, destino=None, lim=False):
        a = np.ascontiguousarray(a, {5126: np.float32, 5121: np.uint8, 5125: np.uint32}[comp])
        while len(bin_) % 4:
            bin_.append(0)
        vistas.append({"buffer": 0, "byteOffset": len(bin_), "byteLength": a.nbytes} | ({"target": destino} if destino else {}))
        bin_.extend(a.tobytes())
        q = {"bufferView": len(vistas) - 1, "componentType": comp, "count": len(a), "type": tipo}
        if lim:
            b = a.reshape(len(a), -1)
            q |= {"min": b.min(0).tolist(), "max": b.max(0).tolist()}
        acc.append(q)
        return len(acc) - 1
    nom = list(huesos)
    cab = {n: _eje(np.asarray(huesos[n][0], float)) for n in nom}
    J = {"asset": {"version": "2.0", "generator": "7k-moderno arte/unidades/bichos.py"}, "materials": [{"name": "bicho"}], "meshes": [], "nodes": [], "scene": 0}
    for n in nom:
        p = huesos[n][1]
        hijos = [nom.index(h) for h in nom if huesos[h][1] == n]
        J["nodes"].append({"name": n, "translation": np.round(cab[n] - (cab[p] if p else 0), 7).tolist()} | ({"children": hijos} if hijos else {}))
    inv = np.tile(np.eye(4), (len(nom), 1, 1))
    inv[:, 3, :3] = [-cab[n] for n in nom]
    J["skins"] = [{"joints": list(range(len(nom))), "skeleton": 0, "inverseBindMatrices": poner(inv.reshape(-1, 16), "MAT4", 5126)}]
    raices = [0]
    for nombre, m in mallas.items():
        a, idx = _vertices(m)
        at = {k: poner(v, {2: "VEC2", 3: "VEC3", 4: "VEC4"}[v.shape[1]], 5121 if k == "JOINTS_0" else 5126, 34962, k == "POSITION") for k, v in a.items()}
        J["meshes"].append({"name": nombre, "primitives": [{"attributes": at, "indices": poner(idx.reshape(-1), "SCALAR", 5125, 34963), "material": 0}]})
        J["nodes"].append({"name": nombre, "mesh": len(J["meshes"]) - 1, "skin": 0})
        raices.append(len(J["nodes"]) - 1)
    J["scenes"] = [{"nodes": raices}]
    J["animations"] = []
    for nombre, cuadros in clips.items():
        tiempo = poner(np.arange(len(cuadros)) / FPS, "SCALAR", 5126, lim=True)
        an = {"name": nombre, "samplers": [], "channels": []}
        for i, n in enumerate(nom):
            q = np.array([c[0][i] for c in cuadros])
            for k in range(1, len(q)):
                if q[k] @ q[k - 1] < 0:
                    q[k] = -q[k]
            q = np.stack([q[:, 0], q[:, 2], -q[:, 1], q[:, 3]], 1)
            d = _eje(np.array([c[1][i] for c in cuadros]))
            base_ = np.asarray(J["nodes"][i]["translation"])
            for ruta_, val, tipo in (("rotation", q, "VEC4"), ("translation", d + base_, "VEC3")):
                if ruta_ == "translation" and np.abs(d).max() < 1e-6:
                    continue
                an["samplers"].append({"input": tiempo, "output": poner(val, tipo, 5126), "interpolation": "LINEAR"})
                an["channels"].append({"sampler": len(an["samplers"]) - 1, "target": {"node": i, "path": ruta_}})
        J["animations"].append(an)
    while len(bin_) % 4:
        bin_.append(0)
    J |= {"buffers": [{"byteLength": len(bin_)}], "bufferViews": vistas, "accessors": acc}
    j = json.dumps(J, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    ruta.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(bin_)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(bin_), b"BIN\0") + bytes(bin_))


# ---------------------------------------------------------------- moverse
def _cuat(R_):
    from mathutils import Matrix
    q = Matrix(R_.tolist()).to_quaternion()
    return np.array([q.x, q.y, q.z, q.w])


def _marco(u, n):
    u = unidad(u)
    n = unidad(n - u * (n @ u))
    return np.stack([u, n, np.cross(u, n)], 1)


class Pose:
    """Una pose del esqueleto. Los giros son en los ejes del modelo y se suman a los del padre; brazo() y pata() ponen la mano y el pie donde se les dice.
    Primero la cadera y el tronco, después brazos y patas."""

    def __init__(s, huesos):
        s.h = {"raiz": (np.zeros(3), None)} | {n: (np.asarray(p, float), q or "raiz") for n, (p, q) in huesos.items() if n != "raiz"}
        s.R, s.va = {}, {}                                      # giro propio de cada uno, y corrimiento

    def gira(s, hueso, x=0, y=0, z=0):
        s.R[hueso] = giro(x, y, z)
        return s

    def corre(s, hueso, *d):
        s.va[hueso] = np.array(d, float)
        return s

    def G(s, h):
        """Su giro en el mundo."""
        r = np.eye(3)
        while h:
            r = s.R.get(h, np.eye(3)) @ r
            h = s.h[h][1]
        return r

    def p(s, h, punto=None):
        """Dónde quedó un punto (en la pose de modelado) que se mueve con ese hueso; si no se dice cuál, su articulación."""
        q = s.h[h][0] if punto is None else np.asarray(punto, float)
        while h:
            o, padre = s.h[h]
            q = s.R.get(h, np.eye(3)) @ (q - o) + o + s.va.get(h, 0)
            h = padre
        return q

    def mundo(s, h, G):
        """Que su giro en el mundo sea ése."""
        padre = s.h[h][1]
        s.R[h] = (s.G(padre).T if padre else np.eye(3)) @ G

    def dos(s, h1, h2, fin, destino, polo):
        """Dobla h1 y h2 para que «fin» (un hueso que cuelga de h2, o un punto) llegue a destino, con la articulación del medio hacia polo."""
        a0, b0 = s.h[h1][0], s.h[h2][0]
        c0 = s.h[fin][0] if isinstance(fin, str) else np.asarray(fin, float)
        a = s.p(h1)
        l1, l2 = np.linalg.norm(b0 - a0), np.linalg.norm(c0 - b0)
        d = np.asarray(destino, float) - a
        L = np.clip(np.linalg.norm(d), abs(l1 - l2) * 1.02 + 1e-4, (l1 + l2) * .999)
        u = unidad(d)
        polo = np.asarray(polo, float)
        q = unidad(polo - u * (polo @ u))
        x = (l1 * l1 - l2 * l2 + L * L) / (2 * L)
        b = a + u * x + q * math.sqrt(max(l1 * l1 - x * x, 0))
        c = a + u * L
        n0 = np.cross(b0 - a0, c0 - b0)
        n1 = np.cross(b - a, c - b)
        s.mundo(h1, _marco(b - a, n1) @ _marco(b0 - a0, n0).T)
        s.mundo(h2, _marco(c - b, n1) @ _marco(c0 - b0, n0).T)

    def brazo(s, l, destino, codo=(0, 1, -.4)):
        polo = np.asarray(codo, float) * ([1, 1, 1] if l == "d" else [-1, 1, 1])
        s.dos(f"brazo_{l}", f"antebrazo_{l}", f"mano_{l}", destino, polo)
        return s

    def pata(s, l, bola, pie=0, punta=None, abre=0, rodilla=(0, -1, 0)):
        """bola: dónde pisa la articulación de los dedos. pie: grados que se levanta el talón (positivo) o la punta; punta: los de los dedos, en el mundo. abre: hacia afuera."""
        sg = 1 if l == "d" else -1
        G = giro(z=-sg * abre) @ giro(x=pie)
        o, b = s.h[f"pie_{l}"][0], s.h[f"punta_{l}"][0]
        tob = np.asarray(bola, float) - G @ (b - o)
        s.dos(f"muslo_{l}", f"pierna_{l}", f"pie_{l}", tob, np.asarray(rodilla, float) * [sg, 1, 1] + [-sg * math.sin(math.radians(abre)), 0, 0])
        s.mundo(f"pie_{l}", G)
        s.mundo(f"punta_{l}", giro(z=-sg * abre) @ giro(x=pie * 0 if punta is None else punta))
        return s

    def empuna(s, l, eje0, eje, dorso0, dorso):
        """La mano, girada para que lo que en la pose de modelado apuntaba a eje0 apunte a eje, y lo que miraba a dorso0 mire lo más posible a dorso."""
        s.mundo(f"mano_{l}", _marco(np.asarray(eje, float), np.asarray(dorso, float)) @ _marco(np.asarray(eje0, float), np.asarray(dorso0, float)).T)
        return s

    def datos(s):
        return [_cuat(s.R.get(n, np.eye(3))) for n in s.h], [s.va.get(n, np.zeros(3)) for n in s.h]


def pisada(f, paso, alto, apoyo=.6):
    """Dónde va un pie en su ciclo, respecto de abajo de la cadera: (dy, dz, por dónde va en el aire o None). Apoyado, retrocede lo que avanza el cuerpo."""
    f %= 1
    largo = paso * apoyo
    if f < apoyo:
        return largo * (f / apoyo - .5), 0.0, None
    q = (f - apoyo) / (1 - apoyo)
    return largo * (.5 - q * q * (3 - 2 * q)), alto * math.sin(math.pi * q) ** 1.1, q


def pasa(f, *puntos):
    """Una curva suave por (f, valor); el valor puede ser un número o una terna."""
    if f <= puntos[0][0]:
        return np.asarray(puntos[0][1], float) if np.ndim(puntos[0][1]) else puntos[0][1]
    for (f0, a), (f1, b) in zip(puntos, puntos[1:]):
        if f <= f1:
            q = (f - f0) / (f1 - f0)
            q = q * q * (3 - 2 * q)
            return np.asarray(a, float) * (1 - q) + np.asarray(b, float) * q
    return np.asarray(puntos[-1][1], float) if np.ndim(puntos[-1][1]) else puntos[-1][1]


# ---------------------------------------------------------------- todo junto
TRES = '''[gd_resource type="ShaderMaterial" load_steps=5 format=3]

[ext_resource type="Shader" path="res://arte/unidades/%(s)s.gdshader" id="1"]
[ext_resource type="Texture2D" path="res://arte/unidades/%(n)s_propio.webp" id="2"]
[ext_resource type="Texture2D" path="res://arte/unidades/%(n)s_normal.webp" id="3"]
[ext_resource type="Texture2D" path="res://arte/unidades/%(n)s_orm.webp" id="4"]

[resource]
shader = ExtResource("1")
shader_parameter/propio = ExtResource("2")
shader_parameter/propio_normal = ExtResource("3")
shader_parameter/propio_orm = ExtResource("4")
shader_parameter/mete = Vector3(%(mete)s)
metadata/paso = %(paso)g
'''
NIVELES = ("cerca", "juego", "lejos")
TOPES = (12000, 3500, 1200)


def sacar(nombre, partes, huesos, movimientos, paso, mete=(.17, .10, .08), sombreador="bicho_tropa"):
    """partes: una función que las arma. movimientos: {"quieto-loop": (segundos, f)}, con f(fase, segundos) -> Pose. MOVER=1 en el entorno: sólo rehace los movimientos,
    con las mallas de la última vez. mete: cuánta luz se mete en la carne, por color."""
    huesos = {"raiz": ((0, 0, 0), None)} | {n: (p, q or "raiz") for n, (p, q) in huesos.items()}
    nom = list(huesos)
    clips = {}
    for c, (dura, f) in movimientos.items():
        n = round(dura * FPS)
        assert abs(n / FPS - dura) < 1e-6, f"{c}: {dura} s no son treintavos enteros"
        clips[c] = [f(i / n, i / FPS).datos() for i in range(n + 1)]
        if c.endswith("-loop"):
            a, b = clips[c][0], clips[c][-1]
            d = max(1 - abs(x @ y) for x, y in zip(a[0], b[0])), max(np.linalg.norm(x - y) for x, y in zip(a[1], b[1]))
            assert d[0] < 1e-4 and d[1] < .004, f"{c}: no termina donde empezó {d}"
    guardada = TRABAJO / f"{nombre}.pickle"
    if os.environ.get("MOVER"):
        escribir(SALIDA / f"{nombre}.glb", pickle.loads(guardada.read_bytes()), huesos, clips)
        return
    partes = partes()
    for p in partes:
        f, p.mallas = p.fina, []
        for i in (0, 2):                                       # el de lejos sale también de la fina, con su lugarcito en la textura: achicando el otro, las costuras le comían las piernas
            if not p.tris[i] or p.uv and i:
                continue
            if p.uv:                                           # ya es la del juego
                g = {k: f[k] for k in ("V", "T", "UV", "N", "ST") if k in f}
            else:
                V, T = _achicar(f, p.tris[i], None if p.imp is None else p.imp(f["V"], f["N"]))
                if len(T) > p.tris[i] * 1.04:
                    q = _tapada(f)
                    V, T = _achicar(q, p.tris[i], None if p.imp is None else p.imp(q["V"], None))
                Nn = M.normales(V, T)
                lab = p.cartas(V[T].mean(1), unidad(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]))) if p.cartas else np.zeros(len(T), int)
                T, UV = _cortar(V, T, np.asarray(lab), p.liso, None if i else p.grande)
                tr, w = N.Arbol(f["V"], f["T"]).cercanos(V)
                nf = unidad(np.einsum("ij,ijk->ik", w, f["N"][f["T"][tr]]))
                g = dict(V=V, T=T, UV=UV, N=unidad(nf + Nn * .5))
            a3 = np.linalg.norm(np.cross(g["V"][g["T"][:, 1]] - g["V"][g["T"][:, 0]], g["V"][g["T"][:, 2]] - g["V"][g["T"][:, 0]]), axis=1).sum() / 2
            g["UV"] = g["UV"] * math.sqrt(a3 / max(_area(g["UV"]), 1e-12)) * math.sqrt(p.dens * (.08 if i else 1))
            if p.uv and "pesos" in f:
                g["W"] = np.zeros((len(g["V"]), len(nom)))
                for x, w in enumerate(f["pesos"]):
                    for h, y in w.items():
                        g["W"][x, nom.index(h)] = y
            elif p.hueso:
                g["W"] = np.zeros((len(g["V"]), len(nom)))
                g["W"][:, nom.index(p.hueso)] = 1
            else:
                g["W"] = R.promediar(p.masa.pesos(g["V"], huesos), g["T"], 0 if i else 2)
            g["brilla"] = np.full(len(g["V"]), float(p.brilla))
            p.mallas.append(g)
    todas = [m for p in partes for m in p.mallas]
    for m, u in zip(todas, _acomodar([m["UV"] for m in todas])):
        m["UV"] = u
    hornear(nombre, partes)
    mallas = {}
    for i, nivel in enumerate(NIVELES):
        ms = []
        for p in partes:
            if not p.tris[i]:
                continue
            g = p.mallas[0]
            if getattr(p, "crece", None):                       # lo que se siembra sobre el cuerpo, con las placas de la textura: el pelo
                g = p.crece(g, i) | {"brilla": None}
                g["brilla"] = np.zeros(len(g["V"]))
            elif i and getattr(p, "lod", None):
                g = p.lod(g, i)
            elif i == 2 and not p.uv:
                g = p.mallas[1]
            elif i:
                g = M.reducir({k: g[k] for k in ("V", "T", "UV", "N", "W")} | {"ao": g["brilla"]}, p.tris[i], None if p.imp is None else 1 + 6 * p.imp(g["V"], g["N"]))
                g["brilla"] = g["ao"]
            ms.append(dict(g))
        x = M.juntar([{k: g[k] for k in ("V", "T", "UV", "N", "W")} for g in ms])
        x["brilla"] = np.concatenate([g["brilla"] for g in ms])
        x["tono"] = np.concatenate([g.get("tono", np.full(len(g["V"]), .5)) for g in ms])
        mallas[nivel] = x
        P = x["V"]
        print(f"{nombre}, {nivel}: {len(x['T'])} triángulos de {TOPES[i]}{'   OJO: se pasa' if len(x['T']) > TOPES[i] else ''}; "
              f"{np.ptp(P[:, 0]):.2f} de ancho, {np.ptp(P[:, 1]):.2f} de largo, de {P[:, 2].min():.3f} a {P[:, 2].max():.2f} de alto", flush=True)
    SALIDA.mkdir(parents=True, exist_ok=True)
    guardada.write_bytes(pickle.dumps(mallas))
    escribir(SALIDA / f"{nombre}.glb", mallas, huesos, clips)
    (SALIDA / f"{nombre}.tres").write_text(TRES % dict(n=nombre, s=sombreador, mete=", ".join(f"{x:g}" for x in mete), paso=paso))


def empunar(p, q, eje0, h0, puno, eje, dorso, codo=(-.4, 1, -.5)):
    """Pone la mano q (Mano) con el puño en ese punto y lo que empuña, que en la pose de modelado iba hacia eje0, hacia eje. dorso: para dónde mira el dorso."""
    G = _marco(unidad(np.asarray(eje, float)), np.asarray(dorso, float)) @ _marco(np.asarray(eje0, float), np.asarray(h0, float)).T
    p.brazo(q.l, np.asarray(puno, float) - G @ (q.puno - q.m), codo)
    p.mundo(f"mano_{q.l}", G)


def pano(f, nu, nv, pesos, grosor=.004, escala=1.0):
    """Una tela suelta de dos caras: f(u, v) -> punto, con u y v de 0 a 1 (v baja). pesos(P, v) -> {hueso: peso} por punto. Devuelve la malla para Parte(uv=True)
    y su lod: de lejos, la mitad de los cuadros."""
    us, vs = np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1)
    G = np.array([[f(u, v) for v in vs] for u in us], float)
    du, dv = np.gradient(G, axis=0), np.gradient(G, axis=1)
    n = unidad(np.cross(dv, du))
    V = np.concatenate([(G + n * grosor / 2).reshape(-1, 3), (G - n * grosor / 2).reshape(-1, 3)])
    Nn = np.concatenate([n.reshape(-1, 3), -n.reshape(-1, 3)])
    lu = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=0), axis=2).mean(1))])
    lv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G, axis=1), axis=2).mean(0))])
    k = (nu + 1) * (nv + 1)
    U, Q = np.meshgrid(lu, lv, indexing="ij")
    uvv = np.concatenate([np.stack([U.ravel(), -Q.ravel()], 1), np.stack([U.ravel() + lu[-1] * 1.05, -Q.ravel()], 1)])
    st = np.concatenate([np.stack(np.meshgrid(us, vs, indexing="ij"), -1).reshape(-1, 2)] * 2)
    st = np.concatenate([st, np.repeat([[0.0], [1.0]], k, 0)], 1)

    def caras(pu, pv):
        i = lambda a, b: a * (nv + 1) + b
        T = []
        for a in range(0, nu, pu):
            for b in range(0, nv, pv):
                q = i(a, b), i(min(a + pu, nu), b), i(min(a + pu, nu), min(b + pv, nv)), i(a, min(b + pv, nv))
                T += [(q[0], q[2], q[1]), (q[0], q[3], q[2]), (q[0] + k, q[1] + k, q[2] + k), (q[0] + k, q[2] + k, q[3] + k)]
        return np.array(T)
    T = caras(1, 1)
    c = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    al = (c * Nn[T[:, 0]]).sum() < 0
    if al:
        T = T[:, ::-1]
    m = dict(V=V, T=T, N=Nn, UV=uvv[T], ST=st[T], pesos=[pesos(p, v) for p, v in zip(V, st[:, 1])])

    def lod(g, i):
        T2 = caras(2, 2) if i == 1 else caras(max(2, nu // 4), max(2, nv // 3))
        T2 = T2[:, ::-1] if al else T2
        de = np.zeros((len(g["V"]), 2))
        de[g["T"].ravel()] = g["UV"].reshape(-1, 2)
        r = M.quedan(dict(V=g["V"], T=T2, UV=de[T2], N=g["N"], W=g["W"], ao=g["brilla"]), np.ones(len(T2), bool))
        r["brilla"] = r["ao"]
        return r
    return m, lod


def pelaje(P, d, fino=520, largo=.10, semilla=0):
    """Pelo corto peinado hacia d (por punto): cuánto sobresale cada hebra, de 0 a 1."""
    d = unidad(np.broadcast_to(np.asarray(d, float), P.shape))
    onda = (ruido(P, 38, 3, semilla + 50) - .5)[:, None] * .012
    q = P + np.cross(d, v3(.3, .5, .8)) * onda
    q = q - d * ((q * d).sum(1) * (1 - largo))[:, None]
    return ruido(q, fino, 3, semilla)


# ---------------------------------------------------------------- lo que comparten los que tienen cuerpo de hombre
def articulaciones(J):
    """HUESOS para sacar(), de las articulaciones de su lado derecho. Los nombres son los de las personas: así la partida les pone la mancha de contacto en los pies."""
    espejo = lambda p: np.asarray(p, float) * [-1, 1, 1]
    r = {"cadera": (J["cadera"], None), "columna": (J["cintura"], "cadera"), "pecho": (J["pecho"], "columna"), "cuello": (J["cuello"], "pecho"), "cabeza": (J["cabeza"], "cuello")}
    if "mandibula" in J:
        r["mandibula"] = (J["mandibula"], "cabeza")
    for l, f in (("d", lambda p: np.asarray(p, float)), ("i", espejo)):
        r |= {f"clavicula_{l}": (f(J["clavicula"]), "pecho"), f"brazo_{l}": (f(J["hombro"]), f"clavicula_{l}"), f"antebrazo_{l}": (f(J["codo"]), f"brazo_{l}"), f"mano_{l}": (f(J["muneca"]), f"antebrazo_{l}"),
              f"muslo_{l}": (f(J["ingle"]), "cadera"), f"pierna_{l}": (f(J["rodilla"]), f"muslo_{l}"), f"pie_{l}": (f(J["tobillo"]), f"pierna_{l}"), f"punta_{l}": (f(J["bola"]), f"pie_{l}")}
    return r


class Mano:
    """El lugar de una mano: d, hacia los nudillos; palma, para dónde mira; indice, del meñique al índice (por ahí sale lo que empuña). puno = el medio de lo que empuña."""

    def __init__(s, J, l, palma, largo=.05, hondo=.017):
        k = v3(1, 1, 1) if l == "d" else v3(-1, 1, 1)
        s.l, s.m = l, J["muneca"] * k
        s.d = unidad(J["nudillo"] * k - s.m)
        p = np.asarray(palma, float) * k
        s.palma = unidad(p - s.d * (p @ s.d))
        s.indice = np.cross(s.palma, s.d) * (-1 if l == "d" else 1)
        s.largo = largo
        s.puno = s.m + s.d * largo * 1.02 + s.palma * hondo


def mano(m, q, cierra, ancho=.046, gordo=.0085, dedos=.062, una=.022, n=4, mat="piel", mat_una="una", abre=10, pulgar=(35, 25), dorso=.0135):
    """Una mano con garras, de n dedos y pulgar. cierra: grados que dobla cada falange (tres). Todo se mueve con mano_L."""
    h = f"mano_{q.l}"
    c = q.m + q.d * q.largo * .55
    m.mas(elipsoide(c, (ancho * .56, q.largo * .72, dorso), np.stack([q.indice, q.d, q.palma], 1)), h, mat, .012)
    m.mas(capsula(q.m - q.d * .012, q.m + q.d * .02, .0145, .015), h, mat, .012)
    for i in range(n):
        x = (i / (n - 1) - .5)
        largo = dedos * (1 - .55 * abs(x - .08) ** 1.5 - (.16 if i == 0 else 0))          # i = 0: el meñique
        p = q.m + q.d * q.largo * (1 - .12 * abs(x)) + q.indice * x * ancho
        d = unidad(q.d + q.indice * math.tan(math.radians(abre)) * x * 2)
        pal = unidad(q.palma - d * (q.palma @ d))
        pts, ang = [p - d * .012, p], 0
        for j, (a, tr) in enumerate(zip(cierra, (.42, .33, .25))):
            ang += math.radians(a)
            p = p + (d * math.cos(ang) + pal * math.sin(ang)) * largo * tr
            pts.append(p)
            m.mas(elipsoide(pts[-2], gordo * 1.12), h, mat, .004)
        for a, b, r0, r1 in zip(pts, pts[1:], (1.05, .98, .90, .82), (.98, .90, .82, .70)):
            m.mas(capsula(a, b, gordo * r0, gordo * r1), h, mat, .003)
        if una:
            ang += .35
            e = p + (d * math.cos(ang) + pal * math.sin(ang)) * una * .6
            e2 = e + (d * math.cos(ang + .5) + pal * math.sin(ang + .5)) * una * .5
            m.mas(tubo([p - (p - pts[-2]) * .15, e, e2], [gordo * .68, gordo * .45, .0008], 6), h, mat_una, .0015)
    p = q.m + q.d * q.largo * .30 + q.indice * ancho * .50 + q.palma * .004
    d = unidad(q.d * math.cos(math.radians(pulgar[0])) + q.indice * math.sin(math.radians(pulgar[0])) + q.palma * .35)
    pal = unidad(q.palma * .8 - q.indice * .75 - d * ((q.palma * .8 - q.indice * .75) @ d))
    pts, ang = [p - d * .008, p], 0
    for a, tr in zip((pulgar[1], pulgar[1] * 1.2), (.42, .34)):
        ang += math.radians(a)
        p = p + (d * math.cos(ang) + pal * math.sin(ang)) * dedos * tr
        pts.append(p)
    for a, b, r0 in zip(pts, pts[1:], (1.35, 1.15, 1.0)):
        m.mas(capsula(a, b, gordo * r0, gordo * r0 * .88), h, mat, .005)
    if una:
        e = p + (d * math.cos(ang + .3) + pal * math.sin(ang + .3)) * una
        m.mas(tubo([p, (p + e) / 2 + d * .001, e], [gordo * .7, gordo * .5, .0008], 5), h, mat_una, .0015)


def pata_con_garras(m, J, l, dedos, gordo, una, abre=17, mat="piel", mat_una="una", alto=.022, talon=.026, k=.016):
    """El pie: del tobillo a la bola, y los dedos separados con sus garras. dedos: cuánto mide cada uno, de adentro para afuera."""
    s = v3(1, 1, 1) if l == "d" else v3(-1, 1, 1)
    t, b, p = (J[x] * s for x in ("tobillo", "bola", "punta"))
    d = unidad((p - b) * [1, 1, 0])
    fuera = v3(-1, 0, 0) if l == "d" else v3(1, 0, 0)
    n = len(dedos)
    for i, largo in enumerate(dedos):
        x = i / (n - 1) - .5
        a = math.radians(abre) * x * 2
        e = unidad(d * math.cos(a) + fuera * math.sin(a))
        o = b + fuera * x * gordo * 2.0 * n * .9 - d * abs(x) * .018
        o = v3(o[0], o[1], gordo * 1.05)
        m.mas(tubo([t * .55 + b * .45 + fuera * x * gordo * 1.2, o + [0, 0, gordo * .7], o + d * .01], [gordo * 1.1, gordo * 1.15, gordo * 1.1], 6), f"pie_{l}", mat, k)
        q = [o, o + e * largo * .4 + [0, 0, gordo * .75], o + e * largo * .78 + [0, 0, gordo * .15], o + e * largo + [0, 0, -gordo * .12]]
        m.mas(tubo(q, [gordo * 1.1, gordo * 1.12, gordo * .98, gordo * .8], 9), f"punta_{l}", mat, .006)
        m.mas(elipsoide(q[1], gordo * 1.2), f"punta_{l}", mat, .006)
        g = [q[3] - e * .003 + [0, 0, gordo * .1], q[3] + e * una * .5 + [0, 0, gordo * .25], q[3] + e * una + [0, 0, -gordo * .75]]
        m.mas(tubo(g, [gordo * .72, gordo * .52, .0008], 6), f"punta_{l}", mat_una, .0015)
    m.mas(tubo([t + [0, 0, .012], t * .5 + b * .5 + [0, 0, alto * .35], b + [0, 0, .004]], [talon, alto, alto * .75], 6), f"pie_{l}", mat, k)


def cartas_de(J, huesos, otras=()):
    """Por dónde se corta un cuerpo de hombre para desplegarlo: cada parte en dos mitades. otras: [(f(P) -> bool, nombre)], lo que va aparte, antes que lo demás."""
    def tramo(P, a, b):
        ab = b - a
        t = np.clip((P - a) @ ab / (ab @ ab), 0, 1)
        q = P - a - t[:, None] * ab
        return np.linalg.norm(q, axis=1), q
    def f(P, Nn):
        ds, mitad = [], []
        def suma(q, k, peso=1.0):
            ds.append(q[0] * peso)
            mitad.append(k)
        cen = lambda q: q[1]
        q = tramo(P, J["cadera"], J["cuello"])
        suma(q, Nn[:, 1] < 0, .62)
        q = tramo(P, J["cabeza"], J["coronilla"])
        suma(q, P[:, 0] < 0, .72)
        for l in "di":
            s = v3(1, 1, 1) if l == "d" else v3(-1, 1, 1)
            for a, b in (("hombro", "muneca"), ("muneca", "nudillo"), ("ingle", "tobillo"), ("bola", "punta")):
                if a == "hombro":
                    q1, q2 = tramo(P, J["hombro"] * s, J["codo"] * s), tramo(P, J["codo"] * s, J["muneca"] * s)
                    k = q1[0] < q2[0]
                    q = np.where(k, q1[0], q2[0]), np.where(k[:, None], q1[1], q2[1])
                    suma(q, q[1][:, 0] * s[0] < 0)
                elif a == "ingle":
                    q1, q2 = tramo(P, J["ingle"] * s, J["rodilla"] * s), tramo(P, J["rodilla"] * s, J["tobillo"] * s)
                    k = q1[0] < q2[0]
                    q = np.where(k, q1[0], q2[0]), np.where(k[:, None], q1[1], q2[1])
                    suma(q, q[1][:, 0] * s[0] < 0)
                elif a == "bola":
                    q1, q2 = tramo(P, J["tobillo"] * s, J["bola"] * s), tramo(P, J["bola"] * s, J["punta"] * s)
                    suma((np.minimum(q1[0], q2[0]), None), Nn[:, 2] > -.35)
                else:
                    d = unidad(J["nudillo"] - J["muneca"]) * s
                    c = J["nudillo"] * s + d * .02
                    q = tramo(P, J["muneca"] * s + d * .012, c + d * .03)
                    suma(q, Nn[:, 0] * s[0] < 0, .8)
        ds = np.array(ds)
        r = ds.argmin(0)
        lab = r * 2 + np.array(mitad)[r, np.arange(len(P))]
        for i, (g, _) in enumerate(otras):
            lab = np.where(g(P), 100 + i, lab)
        return lab
    return f
