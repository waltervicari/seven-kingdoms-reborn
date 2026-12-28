"""Esculpir un monstruo: arcilla (un volumen en numpy, que se une, se saca y se raspa), su malla de cerca, a la cámara de juego y de lejos, y todo el detalle horneado
en un solo mapa de 1024. Con los huesos y los movimientos de taller_unidad.py.

    import escultura as S
    a = S.Arcilla((-.2, -.2, 0), (.2, .2, .5), .003)          # de dónde a dónde, y cuánto mide un granito
    a.palo((0, 0, .1), (0, 0, .4), .05, .03)                  # y bola, curva, caja, aro: con k= se funde con lo que ya había; con saca=True, lo saca
    a.relieve(lambda p: .004 * S.fractal(p, 40), .02)         # abulta la superficie
    partes = [S.Parte("femur", a, "muslo_d", pinta, tris=300, espejo="muslo_i"), ...]
    S.sacar("deezboanz", partes, HUESOS, MOVIMIENTOS, paso=.9)

pinta(P, N, cav, ao) -> dict(color=(n, 3) en sRGB, rug=, metal=, brilla=, ao=, alto=f): dónde está cada punto de la superficie, hacia dónde mira, si es lomo (+) o hueco (-)
y cuánto cielo ve. alto(P) es el relieve más fino, en casilleros: sale en el mapa de normales. Lo que brilla (los ojos) da luz propia.
hueso = un nombre, o f(P) -> (nombres, pesos (n, k)) para lo que se dobla. espejo = el hueso del otro lado: la misma pieza dada vuelta, con el mismo pedazo de mapa.
Rehacerlo da los mismos archivos. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import os
import sys

import bpy
import numpy as np
import pyopenvdb as vdb
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import taller_unidad as T

sys.path.insert(0, str(T.RAIZ / "arte/personas"))
sys.modules.setdefault("malla_edificios", sys.modules.pop("malla"))          # la de los edificios se llama igual que la de las personas
import malla as M  # noqa: E402

BORRADOR = bool(os.environ.get("BORRADOR"))
LADO = 512 if BORRADOR else 1024
RAYOS = 10 if BORRADOR else 48
TOPES = (12000, 3500, 1200)


# ---------------------------------------------------------------- ruido
_azar = np.random.RandomState(7)
_PERM = np.concatenate([_azar.permutation(256)] * 3)
_GRAD = _azar.normal(size=(256, 3))
_GRAD /= np.linalg.norm(_GRAD, axis=1, keepdims=True)
_PUNTO = _azar.uniform(size=(256, 3))


def cerrada(V, F):
    """Con los agujeros tapados, para hacerla arcilla."""
    import bmesh
    b = bmesh.new()
    vs = [b.verts.new(v) for v in V]
    for t in F:
        try:
            b.faces.new([vs[i] for i in t])
        except ValueError:
            pass
    bmesh.ops.holes_fill(b, edges=[e for e in b.edges if e.is_boundary], sides=0)
    bmesh.ops.triangulate(b, faces=b.faces)
    b.verts.index_update()
    r = np.array([v.co[:] for v in b.verts]), np.array([[v.index for v in f.verts] for f in b.faces], int)
    b.free()
    return r


def ruido(p, frec=1.0, sem=0):
    """De -1 a 1, suave. frec = manchas por casillero; puede ser (x, y, z), para vetas."""
    q = np.asarray(p, np.float64) * frec + np.array([17.3, 5.1, 9.7]) * (sem + 1)
    i = np.floor(q).astype(np.int64)
    f = q - i
    u = f * f * f * (f * (f * 6 - 15) + 10)
    i &= 255
    r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                g = _GRAD[_PERM[_PERM[_PERM[(i[..., 0] + dx) & 255] + ((i[..., 1] + dy) & 255)] + ((i[..., 2] + dz) & 255)]]
                d = g[..., 0] * (f[..., 0] - dx) + g[..., 1] * (f[..., 1] - dy) + g[..., 2] * (f[..., 2] - dz)
                w = (u[..., 0] if dx else 1 - u[..., 0]) * (u[..., 1] if dy else 1 - u[..., 1]) * (u[..., 2] if dz else 1 - u[..., 2])
                r = r + d * w
    return r * 1.6


def fractal(p, frec=1.0, octavas=4, sem=0, gana=.5):
    r, a, s = 0, 1.0, 0
    for o in range(octavas):
        r = r + a * ruido(p, np.asarray(frec) * 2.03 ** o, sem + 3 * o)
        s += a
        a *= gana
    return r / s


def lomos(p, frec=1.0, octavas=4, sem=0):
    """Crestas filosas, de 0 a 1: grietas y arrugas."""
    r, a, s = 0, 1.0, 0
    for o in range(octavas):
        r = r + a * (1 - np.abs(ruido(p, np.asarray(frec) * 2.1 ** o, sem + 5 * o)))
        s += a
        a *= .5
    return r / s


def celdas(p, frec=1.0, sem=0):
    """(distancia al centro de celda más cercano, al segundo, un número por celda). F2 - F1 cerca de 0 = la junta entre dos."""
    q = np.asarray(p, np.float64) * frec + np.array([3.7, 11.9, 7.3]) * (sem + 1)
    i = np.floor(q).astype(np.int64)
    f = q - i
    d1, d2, quien = np.full(q.shape[:-1], 9.0), np.full(q.shape[:-1], 9.0), np.zeros(q.shape[:-1])
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                h = _PERM[_PERM[_PERM[(i[..., 0] + dx) & 255] + ((i[..., 1] + dy) & 255)] + ((i[..., 2] + dz) & 255)]
                d = np.sqrt((((_PUNTO[h] + (dx, dy, dz)) - f) ** 2).sum(-1))
                c = d < d1
                d2 = np.where(c, d1, np.minimum(d2, d))
                quien = np.where(c, h / 255.0, quien)
                d1 = np.where(c, d, d1)
    return d1, d2, quien


def paso_suave(a, b, x):
    q = np.clip((x - a) / (b - a), 0, 1)
    return q * q * (3 - 2 * q)


def mezcla(a, b, q):
    """a y b: colores o números; q de 0 a 1 por punto."""
    q = np.asarray(q)[..., None]
    return np.asarray(a) * (1 - q) + np.asarray(b) * q


# ---------------------------------------------------------------- arcilla
def giro(x=0, y=0, z=0):
    """Matriz de girar esos grados alrededor de X, después de Y y después de Z."""
    x, y, z = np.radians((x, y, z))
    cx, sx, cy, sy, cz, sz = np.cos(x), np.sin(x), np.cos(y), np.sin(y), np.cos(z), np.sin(z)
    return np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])


def suave(pts, n):
    """Una curva por esos puntos (Catmull-Rom), en n tramos. Sirve igual para los radios."""
    p = np.asarray(pts, float)
    uno = p.ndim == 1
    p = p[:, None] if uno else p
    q = np.concatenate([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    t = np.linspace(0, len(p) - 1, n + 1)
    i = np.minimum(t.astype(int), len(p) - 2)
    f = (t - i)[:, None]
    a, b, c, d = q[i], q[i + 1], q[i + 2], q[i + 3]
    r = .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f * f + (3 * b - a - 3 * c + d) * f ** 3)
    return r[:, 0] if uno else r


class Arcilla:
    def __init__(s, desde, hasta, paso):
        s.paso = paso * (1.6 if BORRADOR else 1)
        s.o = np.array(desde, float)
        s.n = np.ceil((np.array(hasta, float) - s.o) / s.paso).astype(int) + 1
        s.F = np.full(s.n, 1.0, np.float32)

    def _bloque(s, lo, hi, margen):
        a = np.clip(np.floor((np.asarray(lo) - margen - s.o) / s.paso).astype(int), 0, s.n - 1)
        b = np.clip(np.ceil((np.asarray(hi) + margen - s.o) / s.paso).astype(int) + 1, 1, s.n)
        if (b <= a).any():
            return None, None
        ej = [(np.arange(a[k], b[k]) * s.paso + s.o[k]) for k in range(3)]
        return tuple(slice(a[k], b[k]) for k in range(3)), np.stack(np.meshgrid(*ej, indexing="ij"), -1)

    def pone(s, f, lo, hi, k=0.0, saca=False):
        """f(P) -> distancia (negativa adentro). lo, hi: la caja donde está. k: en cuánto se funde."""
        d, P = s._bloque(lo, hi, k + 3 * s.paso)
        if d is None:
            return s
        a, b = s.F[d], f(P).astype(np.float32)
        if saca:
            b = -b
        h = np.maximum(k - np.abs(a - b), 0) / k if k > 0 else 0
        s.F[d] = np.maximum(a, b) + h * h * k / 4 if saca else np.minimum(a, b) - h * h * k / 4
        return s

    def bola(s, c, r, k=0.0, g=None, saca=False):
        c, r = np.asarray(c, float), np.broadcast_to(np.asarray(r, float), 3)
        R = np.eye(3) if g is None else g

        def f(P):
            q = (P - c) @ R
            k0 = np.sqrt(((q / r) ** 2).sum(-1))
            k1 = np.sqrt(((q / (r * r)) ** 2).sum(-1))
            return k0 * (k0 - 1) / np.maximum(k1, 1e-9)
        e = r.max()
        return s.pone(f, c - e, c + e, k, saca)

    def palo(s, a, b, ra, rb=None, k=0.0, saca=False, chato=None):
        """De a hasta b. chato = (dirección, factor): su grueso para ese lado."""
        return s.curva([a, b], [ra, ra if rb is None else rb], k, saca, chato, 1)

    def curva(s, pts, radios, k=0.0, saca=False, chato=None, tramos=None):
        n = tramos or 5 * (len(pts) - 1)
        p = suave(pts, n) if n > 1 else np.asarray(pts, float)
        r = np.maximum(suave(np.asarray(radios, float), n) if n > 1 else np.asarray(radios, float), 1e-4)

        def f(P):
            m = None
            for i in range(len(p) - 1):
                e = p[i + 1] - p[i]
                v = P - p[i]
                t = np.clip((v @ e) / max(e @ e, 1e-12), 0, 1)
                v = v - t[..., None] * e
                if chato:
                    u = np.asarray(chato[0], float)
                    u = u / np.linalg.norm(u)
                    v = v + ((v @ u) * (1 / chato[1] - 1))[..., None] * u
                d = np.sqrt((v * v).sum(-1)) - (r[i] + (r[i + 1] - r[i]) * t)
                if chato and chato[1] < 1:
                    d = d * max(chato[1], .5)
                m = d if m is None else np.minimum(m, d)
            return m
        R = r.max() * max(1, chato[1] if chato else 1)
        return s.pone(f, p.min(0) - R, p.max(0) + R, k, saca)

    def caja(s, c, medio, redondo=.002, k=0.0, g=None, saca=False):
        c, h = np.asarray(c, float), np.asarray(medio, float) - redondo
        R = np.eye(3) if g is None else g

        def f(P):
            q = np.abs((P - c) @ R) - h
            return np.sqrt((np.maximum(q, 0) ** 2).sum(-1)) + np.minimum(q.max(-1), 0) - redondo
        e = np.linalg.norm(medio)
        return s.pone(f, c - e, c + e, k, saca)

    def aro(s, c, eje, R, r, k=0.0, saca=False):
        c, u = np.asarray(c, float), np.asarray(eje, float) / np.linalg.norm(eje)

        def f(P):
            v = P - c
            z = v @ u
            return np.sqrt((np.sqrt(np.maximum((v * v).sum(-1) - z * z, 0)) - R) ** 2 + z * z) - r
        return s.pone(f, c - R - r, c + R + r, k, saca)

    def cuerpo(s, V, F, k=0.0):
        """Una malla cerrada (vértices y triángulos), hecha arcilla."""
        g = vdb.FloatGrid.createLevelSetFromPolygons(np.asarray(V, np.float64), triangles=np.asarray(F, np.uint32), transform=vdb.createLinearTransform(s.paso), halfWidth=6.0)
        off = np.round(s.o / s.paso).astype(int)
        s.o = off * s.paso
        A = np.zeros(s.n, np.float32)
        g.copyToArray(A, ijk=tuple(int(q) for q in off))
        a = s.F
        h = np.maximum(k - np.abs(a - A), 0) / k if k > 0 else 0
        s.F = np.minimum(a, A) - h * h * k / 4
        return s

    def relieve(s, f, hasta=.02):
        """Abulta f(P) casilleros, sólo cerca de la superficie."""
        c = np.abs(s.F) < hasta
        s.F[c] -= f(np.argwhere(c) * s.paso + s.o).astype(np.float32)
        return s

    def mide(s, P):
        """La distancia a la superficie en esos puntos (negativa adentro)."""
        q = np.clip((np.asarray(P) - s.o) / s.paso, 0, s.n - 1.001)
        i = q.astype(int)
        f = q - i
        r = 0
        for d in range(8):
            e = np.array([d & 1, d >> 1 & 1, d >> 2])
            r = r + s.F[tuple((i + e).T)] * np.prod(np.where(e, f, 1 - f), 1)
        return r

    def malla(s):
        F = s.F.copy()
        for k in range(3):                        # nada queda abierto en los bordes
            for e in (0, -1):
                np.moveaxis(F, k, 0)[e] = np.maximum(np.moveaxis(F, k, 0)[e], s.paso)
        g = vdb.FloatGrid(1.0)
        g.copyFromArray(F)
        p, q = g.convertToQuads(0.0)
        V, q = np.asarray(p, float) * s.paso + s.o, np.asarray(q, int)
        t = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
        a, b, c = (V[t[:, k]] for k in range(3))
        if (np.cross(a, b) * c).sum() < 0:
            t = t[:, ::-1]
        return _sin_migas(V, t)


def _sin_migas(V, F, minimo=.015):
    """Sin los pedacitos sueltos que deja el relieve."""
    r = np.arange(len(V))
    while True:
        m = np.minimum.reduceat(r[F].ravel(), np.arange(0, F.size, 3))
        n = r.copy()
        for k in range(3):
            np.minimum.at(n, F[:, k], m)
        n = n[n]
        if (n == r).all():
            break
        r = n
    cuantos = np.bincount(r[F[:, 0]], minlength=len(V))
    q = M.quedan(dict(V=V, T=F), cuantos[r[F[:, 0]]] >= minimo * cuantos.max())
    return q["V"], q["T"]


# ---------------------------------------------------------------- las partes
class Parte:
    """tris = cuántos de cerca. nitido = cuánto más lugar del mapa que las demás. cortes = en cuántos pedazos se abre para el mapa. niveles = en cuáles está (1 cerca,
    2 a la cámara de juego, 3 de lejos). minimo = cuántos triángulos le quedan de lejos por lo menos. peso = cuánto más que las demás conserva a la cámara de juego y de lejos.
    aparte = lo que lleva en la mano: no les hace sombra a las demás (se mueve, y la del otro lado no lo tiene).
    lejos = otra arcilla más simple, o una malla ya hecha (vértices, triángulos), si ésta tiene calados que no dejan bajar; lejos_desde = 2 si también es para la cámara de juego.
    borra(medios, normales) -> qué triángulos no se ven nunca (la piel tapada, el revés de la ropa) y se sacan después de achicar.
    medio = es media pieza, cortada en x = 0, y la otra mitad es el espejo: el borde se queda en el medio y no se ve la unión. tuerce(V) -> V: lo último, después del espejo.
    liso = cuántas veces se la alisa antes de achicarla: el detalle queda en el relieve, y la malla del juego sale pareja."""

    def __init__(s, nombre, arcilla, hueso, pinta, tris, espejo=None, nitido=1.0, cortes=3, niveles=3, minimo=12, copias=(), cuida=None, peso=1.0, aparte=False, lejos=None, lejos_desde=3, borra=None, liso=0):
        s.nombre, s.hueso, s.pinta, s.tris, s.espejo, s.nitido, s.cortes, s.niveles, s.minimo, s.copias, s.cuida, s.peso, s.aparte, s.lejos_desde, s.borra, s.liso = \
            nombre, hueso, pinta, tris, espejo, nitido, cortes, niveles, minimo, copias, cuida, peso, aparte, lejos_desde, borra, liso
        s.medio, s.tuerce = False, None
        s.LV, s.LT = lejos.malla() if isinstance(lejos, Arcilla) else lejos or (None, None)
        s.HV, s.HT = arcilla.malla() if isinstance(arcilla, Arcilla) else arcilla
        s.HV = _alisar(s.HV, s.HT)
        s.HN = M.normales(s.HV, s.HT)
        s.cav = _lomo_o_hueco(s.HV, s.HT, s.HN)


def _alisar(V, F, veces=2):
    """Le saca los escalones de los granitos sin achicarla (Taubin)."""
    ar = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    n = np.maximum(np.bincount(ar.ravel(), minlength=len(V)), 1)[:, None]
    for _ in range(veces):
        for k in (.5, -.52):
            m = np.stack([np.bincount(ar[:, 0], V[ar[:, 1], q], len(V)) + np.bincount(ar[:, 1], V[ar[:, 0], q], len(V)) for q in range(3)], 1) / n
            V = V + (m - V) * k
    return V


def _lomo_o_hueco(V, F, N):
    """Más de 0 en los lomos, menos en los huecos: cuánto se aparta cada punto del medio de sus vecinos, visto de cerca y de más lejos."""
    ar = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    n = np.maximum(np.bincount(ar.ravel(), minlength=len(V)), 1)[:, None]
    lado = np.median(np.linalg.norm(V[ar[:, 0]] - V[ar[:, 1]], axis=1))

    def medio(x):
        r = np.stack([np.bincount(ar[:, 0], x[ar[:, 1], k], len(V)) + np.bincount(ar[:, 1], x[ar[:, 0], k], len(V)) for k in range(x.shape[1])], 1)
        return r / n
    s, r = V, 0
    for v in range(1, 25):
        s = medio(s)
        if v in (4, 24):
            r = r + ((V - s) * N).sum(1) / (lado * v ** .5)
    r = r[:, None]
    for _ in range(10):
        r = medio(r)
    return r[:, 0]


def _achicar(V, F, n, cuida=None):
    """Con el de Blender: junta vértices donde menos se nota."""
    if len(F) <= n:
        return V, F
    me = bpy.data.meshes.new("x")
    me.from_pydata(V.tolist(), [], F.tolist())
    ob = bpy.data.objects.new("x", me)
    bpy.context.collection.objects.link(ob)
    d = ob.modifiers.new("d", "DECIMATE")
    d.ratio = min(1, n / len(F))
    d.use_collapse_triangulate = True
    if cuida is not None:                          # donde vale más, saca menos
        w = np.clip(cuida(V), 0, 1)
        g = ob.vertex_groups.new(name="g")
        for v in np.unique(np.round(w, 1)):
            g.add(np.nonzero(np.round(w, 1) == v)[0].tolist(), float(1 - .8 * v), "REPLACE")
        d.vertex_group, d.vertex_group_factor = "g", 1.0
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m2 = e.to_mesh()
    m2.calc_loop_triangles()
    r = np.array([v.co[:] for v in m2.vertices]), np.array([t.vertices[:] for t in m2.loop_triangles], int)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return r


def _en_triangulo(q, A, B, C):
    n = np.cross(B - A, C - A)
    e = max(n @ n, 1e-24)
    u, v = np.cross(C - B, q - B) @ n / e, np.cross(A - C, q - C) @ n / e
    return np.array([u, v, 1 - u - v])


def _de_lejos(p, n):
    """Achicar sin cuidar las costuras del mapa, que con tan pocos triángulos no dejan bajar: cada triángulo nuevo toma el lugar del pedazo que le queda más cerca."""
    V, F = _achicar(p.V, p.T, n) if p.LV is None else _achicar(p.LV, p.LT, n)
    todo = BVHTree.FromPolygons(p.V.tolist(), p.T.tolist())
    arbol = {c: (np.nonzero(p.C == c)[0], BVHTree.FromPolygons(p.V.tolist(), p.T[p.C == c].tolist())) for c in np.unique(p.C)}
    N = np.zeros_like(V)
    for i, v in enumerate(V):
        q, _, f, _ = todo.find_nearest(Vector(v))
        N[i] = _en_triangulo(np.array(q), *p.V[p.T[f]]) @ p.N[p.T[f]]
    UV = np.zeros((len(F), 3, 2))
    nf = M.unidad(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]))
    for i, t in enumerate(F):
        medio, mejor = V[t].mean(0), None
        for c, (ids, a) in arbol.items():          # el que está cerca y mira para el mismo lado
            q, m, f, d = a.find_nearest(Vector(medio))
            d = d + .02 * (1 - nf[i] @ np.array(m))
            if mejor is None or d < mejor[0]:
                mejor = d, c
        ids, a = arbol[mejor[1]]
        for k in range(3):
            q, _, f, _ = a.find_nearest(Vector(V[t[k]]))
            f = ids[f]
            UV[i, k] = _en_triangulo(np.array(q), *p.V[p.T[f]]) @ p.UV[f]
    return dict(V=V, T=F, UV=UV, N=M.unidad(N))


def _al_medio(V, F, N):
    """El borde de una media pieza, justo en x = 0 y mirando sin torcerse: se toca con su espejo."""
    ar = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    u, n = np.unique(ar, axis=0, return_counts=True)
    i = np.unique(u[n == 1])
    i = i[np.abs(V[i, 0]) < .012]
    V, N = V.copy(), N.copy()
    V[i, 0] = N[i, 0] = 0
    return V, M.unidad(N)


def cinta(pts, normales, ancho, grueso):
    """Una tira chata de pocos triángulos, con cara de los dos lados: una costilla de lejos."""
    p, n = np.asarray(pts, float), M.unidad(np.asarray(normales, float))
    d = M.unidad(np.gradient(p, axis=0))
    b = np.cross(d, n)
    V = np.concatenate([p + b * ancho + n * 0, p + n * grueso, p - b * ancho, p - n * grueso])
    k, F = len(p), []
    for i in range(k - 1):
        for a in range(4):
            c = (a + 1) % 4
            F += [(a * k + i, c * k + i, a * k + i + 1), (c * k + i, c * k + i + 1, a * k + i + 1)]
    F = np.array(F)
    fuera = np.cross(V[F[0, 1]] - V[F[0, 0]], V[F[0, 2]] - V[F[0, 0]]) @ (V[F[0]].mean(0) - p[:2].mean(0))
    return V, F if fuera > 0 else F[:, ::-1]


def juntas(ms):
    V, F, n = [], [], 0
    for v, f in ms:
        V.append(v)
        F.append(f + n)
        n += len(v)
    return np.concatenate(V), np.concatenate(F)


def _pedazos(V, F, k):
    """A qué pedazo va cada triángulo: k por cada parte suelta, mirando cada uno para su lado (pedazos conexos, ninguno que dé la vuelta)."""
    import heapq
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    ar = np.linalg.norm(n, axis=1)
    n = n / np.maximum(ar, 1e-15)[:, None]
    lados = {}
    for i, t in enumerate(F):
        for a in range(3):
            lados.setdefault((min(t[a], t[a - 1]), max(t[a], t[a - 1])), []).append(i)
    vec = [[] for _ in F]
    for v in lados.values():
        for x in v:
            vec[x] += [y for y in v if y != x]
    suelta = np.full(len(F), -1)
    cual = np.full(len(F), -1)
    hay = 0
    for i in range(len(F)):
        if suelta[i] >= 0:
            continue
        cola, ids = [i], [i]
        suelta[i] = i
        while cola:
            for y in vec[cola.pop()]:
                if suelta[y] < 0:
                    suelta[y] = i
                    cola.append(y)
                    ids.append(y)
        ids = np.array(ids)
        # las direcciones de arranque: la más distinta de las que ya hay
        dirs = [n[ids[np.argmax(ar[ids])]]]
        while len(dirs) < min(k, len(ids)):
            dirs.append(n[ids[np.argmin(np.max(n[ids] @ np.array(dirs).T, 1) - 1e-3 * ar[ids] / ar[ids].max())]])
        dirs = np.array(dirs)
        for vuelta in range(7):
            cual[ids] = -1
            cola = []
            tomadas = set()
            for j, d in enumerate(dirs):
                orden = ids[np.argsort(-(n[ids] @ d) - 1e-6 * ar[ids], kind="stable")]
                q = next((x for x in orden if x not in tomadas), None)
                if q is not None:
                    tomadas.add(q)
                    heapq.heappush(cola, (0.0, int(q), j))
            while cola:
                c, x, j = heapq.heappop(cola)
                if cual[x] >= 0:
                    continue
                cual[x] = hay + j
                for y in vec[x]:
                    if cual[y] < 0:
                        heapq.heappush(cola, (float(1 - n[y] @ dirs[j]) + .02 * c, int(y), j))
            nuevas = np.array([(n[ids] * ar[ids, None])[cual[ids] == hay + j].sum(0) if (cual[ids] == hay + j).any() else dirs[j] for j in range(len(dirs))])
            dirs = M.unidad(nuevas)
        hay += len(dirs)
    return cual


def _abrir(partes):
    """El lugar de cada parte en el mapa: se abren todas juntas y se acomodan en el cuadrado."""
    V, F, C, P, n, c = [], [], [], [], 0, 0
    for i, p in enumerate(partes):
        q = _pedazos(p.V, p.T, p.cortes)
        V.append(p.V)
        F.append(p.T + n)
        C.append(q + c)
        P.append(np.full(len(q), i))
        n += len(p.V)
        c += q.max() + 1
    V, F, C, P = (np.concatenate(q) for q in (V, F, C, P))
    me = bpy.data.meshes.new("mapa")
    me.from_pydata(V.tolist(), [], F.tolist())
    me.uv_layers.new(name="UVMap")
    ob = bpy.data.objects.new("mapa", me)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    lados = {}
    for i, t in enumerate(F):
        for a in range(3):
            lados.setdefault((min(t[a], t[a - 1]), max(t[a], t[a - 1])), []).append(i)
    area = .5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
    for vuelta in range(5):
        for e in me.edges:
            e.use_seam = len({int(C[i]) for i in lados[tuple(sorted(e.vertices))]}) > 1
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=.001)
        bpy.ops.object.mode_set(mode="OBJECT")
        uv = np.zeros(len(F) * 6)
        me.uv_layers[0].data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 3, 2)
        e1, e2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
        suya = .5 * np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0])
        k = np.sqrt(np.bincount(C, area) / np.maximum(np.bincount(C, suya), 1e-12))
        # el pedazo que se abrió mal, con lugares apretados donde no entra el dibujo, se corta otra vez
        mal = np.bincount(C, area * (np.sqrt(suya / np.maximum(area, 1e-12)) * k[C] < .45)) / np.maximum(np.bincount(C, area), 1e-12)
        cuales = [q for q in np.nonzero(mal > .05)[0] if (C == q).sum() > 6]
        if not cuales or vuelta == 4:
            break
        for q in cuales:
            ids = np.nonzero(C == q)[0]
            s = _pedazos(V, F[ids], 3)
            C[ids] = np.where(s == s[0], q, s + C.max() + 1)
        C = np.unique(C, return_inverse=True)[1]
    c = C.max() + 1
    uv = uv * (k[C] * np.array([p.nitido for p in partes])[P])[:, None, None]
    me.uv_layers[0].data.foreach_set("uv", uv.astype(np.float32).ravel())
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(udim_source="CLOSEST_UDIM", rotate=True, rotate_method="ANY", scale=True, margin_method="FRACTION", margin=.0035, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    uv = np.zeros(len(F) * 6)
    me.uv_layers[0].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 3, 2)
    for i, p in enumerate(partes):
        p.UV = uv[P == i].copy()
        p.C = C[P == i].copy()
    e1, e2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    k = np.sqrt(.5 * np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / np.maximum(area, 1e-12))
    for i, p in enumerate(partes):                 # donde un pedazo se abrió mal, el dibujo sale estirado
        q = k[P == i] / np.average(k[P == i], weights=area[P == i])
        if (mal := area[P == i][q < .4].sum() / area[P == i].sum()) > .02:
            print(f"  OJO, {p.nombre}: el {100 * mal:.0f} % tiene menos de la mitad del detalle; más cortes, o más liso")
    print(f"  mapa: {c} pedazos, ocupan el {50 * np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]).sum():.0f} %", flush=True)
    bpy.data.objects.remove(ob)


# ---------------------------------------------------------------- hornear
def _marco(p):
    """La malla de Blender de una parte, para sacarle las mismas tangentes que Godot."""
    me = bpy.data.meshes.new("t")
    me.from_pydata(p.V.tolist(), [], p.T.tolist())
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", p.UV.astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(p.T), bool))
    me.normals_split_custom_set_from_vertices(p.N.tolist())
    me.calc_tangents(uvmap="UVMap")
    t = np.zeros(len(p.T) * 9)
    s = np.zeros(len(p.T) * 3)
    me.loops.foreach_get("tangent", t)
    me.loops.foreach_get("bitangent_sign", s)
    bpy.data.meshes.remove(me)
    return t.reshape(-1, 3, 3), s.reshape(-1, 3)


def _esfera(n):
    i = np.arange(n) + .5
    z = 1 - i / n                                 # media esfera, más cerca del cenit
    a = math.pi * (1 + 5 ** .5) * i
    r = np.sqrt(1 - z * z)
    return np.stack([r * np.cos(a), r * np.sin(a), z], 1)


def _cielo(P, N, bvh, alcance, piso):
    """Cuánto cielo ve cada punto: 1, todo."""
    ds = _esfera(RAYOS)
    r = np.zeros(len(P))
    pesa = ds[:, 2].sum()
    a = np.where(np.abs(N[:, 2:3]) < .9, np.array([[0, 0, 1.0]]), np.array([[1.0, 0, 0]]))
    X = M.unidad(np.cross(a, N))
    Y = np.cross(N, X)
    gira = np.random.RandomState(3).uniform(0, 2 * math.pi, len(P))
    for i in range(len(P)):
        c, s = math.cos(gira[i]), math.sin(gira[i])
        D = (ds[:, :1] * c - ds[:, 1:2] * s) * X[i] + (ds[:, :1] * s + ds[:, 1:2] * c) * Y[i] + ds[:, 2:] * N[i]
        o = Vector(P[i] + N[i] * .006)
        v = 0
        for d, w in zip(D, ds[:, 2]):
            q = bvh.ray_cast(o, Vector(d), alcance)[3]
            if q is not None:
                v += w * (1 - (q / alcance) ** 2 * .8)
            elif d[2] < -.05 and piso is not None and (o.z - piso) / -d[2] < alcance:
                v += w * .5
        r[i] = 1 - v / pesa
    return r


def _hornear(nombre, partes, piso, cartas=None):
    L = LADO
    color, normal, orm, hay = np.zeros((L, L, 4)), np.zeros((L, L, 3)), np.zeros((L, L, 3)), np.zeros((L, L), bool)
    # lo que tapa a los demás: todas las partes de cerca, donde están
    def arbol(cuales):
        V, F, n = [], [], 0
        for p in cuales:
            for v, t, _ in p.puestas:
                V.append(v)
                F.append(t + n)
                n += len(v)
        return BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(F).tolist())
    todo = arbol([p for p in partes if not p.aparte])
    for p in partes:
        t, s = _marco(p)
        a = np.concatenate([p.V[p.T], p.N[p.T], t, s[..., None]], 2)
        im, k = M.raster(p.UV, a, L)
        y, x = np.nonzero(k)
        encima = int((hay & k).sum())
        propio = int(M.raster(p.UV, np.ones((len(p.T), 3, 1)), L)[1].sum())
        e1, e2 = p.UV[:, 1] - p.UV[:, 0], p.UV[:, 2] - p.UV[:, 0]
        doble = .5 * np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]).sum() * L * L / max(propio, 1)
        im = im[y, x]
        P, N, Tg, sg = im[:, :3], M.unidad(im[:, 3:6]), im[:, 6:9], im[:, 9]
        bvh = BVHTree.FromPolygons(p.HV.tolist(), p.HT.tolist())
        lejos = np.linalg.norm(np.ptp(p.HV, 0)) * .06 + .004
        Q, HN, cav = P.copy(), N.copy(), np.zeros(len(P))
        for i in range(len(P)):
            d = Vector(-N[i])
            for h in (.25 * lejos, lejos):         # primero de cerca: de más lejos, abajo de un labio se empieza del otro lado
                q, m, f, _ = bvh.ray_cast(Vector(P[i] + N[i] * h), d, 2.2 * h)
                if f is not None and m.dot(d) < 0:
                    break
            else:
                q, m, f, _ = bvh.find_nearest(Vector(P[i]))
            ia, ib, ic = p.HT[f]
            q = np.array(q)
            A, B, C = p.HV[ia], p.HV[ib], p.HV[ic]
            nn = np.cross(B - A, C - A)
            e = max(nn @ nn, 1e-20)
            u, v = np.cross(C - B, q - B) @ nn / e, np.cross(A - C, q - C) @ nn / e
            w = 1 - u - v
            Q[i], HN[i], cav[i] = q, u * p.HN[ia] + v * p.HN[ib] + w * p.HN[ic], u * p.cav[ia] + v * p.cav[ib] + w * p.cav[ic]
        HN = M.unidad(HN)
        # el cielo, en uno de cada cuatro puntos; los demás, del vecino
        g = np.full((L // 2 + 1, L // 2 + 1), -1)
        g[y // 2, x // 2] = np.arange(len(y))
        c = np.nonzero(g >= 0)
        ids = g[c]
        ao = np.zeros((*g.shape, 1))
        ao[c[0], c[1], 0] = _cielo(Q[ids], HN[ids], arbol([p]) if p.aparte else todo, .35, None if p.aparte else piso)
        ao = M.muestra(M.rellenar(ao, g >= 0, 3), np.stack([(x + .5) / (2 * g.shape[1]), (y + .5) / (2 * g.shape[0])], 1))[:, 0]
        r = p.pinta(Q, HN, cav, ao)
        if "alto" in r:                            # el relieve más fino: cuánto cambia el alto para cada lado
            e = .0012
            h0 = r["alto"](Q)
            gr = np.stack([r["alto"](Q + np.eye(3)[k] * e) - h0 for k in range(3)], 1) / e
            HN = M.unidad(HN - (gr - (gr * HN).sum(1, keepdims=True) * HN))
        ao = np.broadcast_to(r.get("ao", ao), len(P))
        dado = lambda q, v: np.broadcast_to(np.asarray(r.get(q, v), float), len(P))
        color[y, x, :3] = np.clip(r["color"], 0, 1)
        color[y, x, 3] = np.clip(dado("alfa", 1), 0, 1) if "alfa" in r else 1 - np.clip(dado("brilla", 0), 0, 1)
        normal[y, x] = M.a_tangente(HN, N, Tg, sg) * .5 + .5
        orm[y, x] = np.stack([np.clip(ao, 0, 1), np.clip(dado("rug", .8), 0, 1), np.clip(dado("metal", 0), 0, 1)], 1)
        hay |= k
        print(f"  {p.nombre}: {len(p.HT)} esculpidos, {len(P)} puntos, {encima} sobre otra parte, {doble:.2f} veces su lugar; lomos y huecos de {np.percentile(cav, 5):.2f} a {np.percentile(cav, 95):.2f}, cielo desde {np.percentile(ao, 5):.2f}", flush=True)
    for que, im in (("color", color), ("normal", normal), ("orm", orm)):
        vacio = {"color": (.3, .28, .25, 1), "normal": (.5, .5, 1), "orm": (1, .8, 0)}[que]
        if cartas and que == "color":
            vacio = cartas.get("fondo", vacio)          # de lejos, un triángulo grande puede pisar un hueco del mapa
        im = M.rellenar(im, hay, 10)
        im[im.sum(-1) == 0] = vacio
        if cartas:
            im[:cartas["dibujo"][que].shape[0]] = cartas["dibujo"][que]
        _guardar(im, f"{nombre}_{que}")


def _guardar(im, nombre):
    h, w = im.shape[:2]
    if im.shape[2] == 3:
        im = np.concatenate([im, np.ones((h, w, 1))], 2)
    b = bpy.data.images.new(nombre, w, h, alpha=True, float_buffer=False)
    b.alpha_mode = "CHANNEL_PACKED"
    b.pixels.foreach_set(im.astype(np.float32).ravel())
    d = T.RAIZ / ".sk/unidades"
    d.mkdir(parents=True, exist_ok=True)
    b.filepath_raw = str(d / f"{nombre}.png")
    b.file_format = "PNG"
    b.save()
    bpy.data.images.remove(b)


# ---------------------------------------------------------------- armarlo
TRES = '''[gd_resource type="ShaderMaterial" load_steps=5 format=3]

[ext_resource type="Shader" path="res://arte/unidades/%s_tropa.gdshader" id="1"]
[ext_resource type="Texture2D" path="res://arte/unidades/%s_color.webp" id="2"]
[ext_resource type="Texture2D" path="res://arte/unidades/%s_normal.webp" id="3"]
[ext_resource type="Texture2D" path="res://arte/unidades/%s_orm.webp" id="4"]

[resource]
shader = ExtResource("1")
shader_parameter/propio = ExtResource("2")
shader_parameter/suyo_normal = ExtResource("3")
shader_parameter/suyo_orm = ExtResource("4")
%smetadata/paso = %s
'''


def _pesos(hueso, V):
    if callable(hueso):
        return hueso(V)
    return [hueso], np.ones((len(V), 1))


def sacar(nombre, partes, huesos, movimientos, paso, piso=0.0, material=None, escala=1.0, sombreador="monstruo", cartas=None):
    """paso = casilleros que avanza en una vuelta de «caminar». material = lo que cambia del sombreador (brillo de los ojos, piel...).
    escala = cuánto más grande sale todo de lo que se modeló, con sus huesos y sus pasos. sombreador = el nombre del material, sin «_tropa.gdshader».
    cartas = mechones recortados, para el sombreador que los sepa: dict(dibujo={"color", "normal", "orm"}: la tira de abajo del mapa, (alto, LADO, canales); niveles=[malla o None, tres
    veces], con V, T, UV, N y C, el tono de cada vértice; hueso=como el de una Parte). En el color del vértice, el alfa dice qué es carta (0,2) y qué no (0,45)."""
    T.malla.limpiar()
    material = material or {}
    # de cerca
    for p in partes:
        p.V, p.T = _achicar(_alisar(p.HV, p.HT, p.liso) if p.liso else p.HV, p.HT, p.tris, p.cuida)
        p.N = M.normales(p.V, p.T)
        if p.medio:
            p.V, p.N = _al_medio(p.V, p.T, p.N)
        if p.borra:
            q = M.quedan(dict(V=p.V, T=p.T, N=p.N), ~p.borra(p.V[p.T].mean(1), M.unidad(np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]]))))
            p.V, p.T, p.N = q["V"], q["T"], q["N"]
    _abrir(partes)
    tira = cartas["dibujo"]["color"].shape[0] / LADO if cartas else 0
    for p in partes if cartas else ():
        p.UV[..., 1] = tira + p.UV[..., 1] * (1 - tira)
    suyas = [len(q["T"]) if q else 0 for q in cartas["niveles"]] if cartas else (0, 0, 0)
    # cada nivel sale del anterior, sin mover el mapa ni inventar normales
    cuenta = lambda p: 2 if p.espejo else 1 + len(p.copias)
    niveles = [[dict(V=p.V, T=p.T, UV=p.UV, N=p.N) for p in partes]]
    for k in (1, 2):
        van = [p.niveles > k for p in partes]
        hoy = [len(m["T"]) for m in niveles[-1]]
        pide = (TOPES[k] - suyas[k]) * (.985 if k == 1 else .95)
        # se reparte por la raíz: lo chico pierde menos
        base = np.array([len(m["T"]) ** .8 * p.peso * v for m, p, v in zip(niveles[0], partes, van)])
        veces = np.array([cuenta(p) for p in partes])
        f = pide / (base * veces).sum()
        for _ in range(20):
            n = np.minimum(np.maximum(base * f, [p.minimo * v for p, v in zip(partes, van)]), hoy) * van
            f *= pide / max((n * veces).sum(), 1)
        sale = [(M.reducir(m, int(q)) if k == 1 and p.lejos_desde > 2 else _de_lejos(p, int(q))) if v else None for p, m, q, v in zip(partes, niveles[-1], n, van)]
        for p, m in zip(partes, sale):
            if m and p.medio:
                m["V"], m["N"] = _al_medio(m["V"], m["T"], m["N"])
        niveles.append([s if s else niveles[-1][i] for i, s in enumerate(sale)])
        niveles[-1] = [m if v else dict(m, T=m["T"][:0], UV=m["UV"][:0]) for m, v in zip(niveles[-1], van)]
    if n is not None:
        print("  de lejos, pedidos y hechos: " + ", ".join(f"{p.nombre} {int(a)}/{len(m['T'])}" for p, a, m in zip(partes, n, niveles[2])))
    esq = T._esqueleto({h: (tuple(np.array(p) * escala), q) for h, (p, q) in huesos.items()})
    P = []
    for k, (m, nivel, tope) in enumerate(zip(niveles, ("cerca", "juego", "lejos"), TOPES)):
        n = _objeto(m, partes, nivel, esq, escala, cartas and (cartas["niveles"][k], cartas["hueso"]))
        P.append(n)
        print(f"  {nivel}: {n} triángulos de {tope}{'   OJO: se pasa' if n > tope else ''}", flush=True)
    for p in partes:                              # donde queda cada copia, para la oclusión
        p.puestas = [(p.V, p.T, None)]
        if p.espejo:
            p.puestas.append((p.V * (-1, 1, 1), p.T[:, ::-1], None))
        for _, g, va in p.copias:
            p.puestas.append((p.V @ np.asarray(g).T + va, p.T, None))
    _hornear(nombre, partes, piso, cartas)
    a_escala = lambda f: lambda *a: {h: (g, tuple(np.array(va) * escala)) for h, (g, va) in f(*a).items()}
    T._mover(esq, {n: (dura, f if escala == 1 else a_escala(f)) for n, (dura, f) in movimientos.items()})
    T.SALIDA.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(T.SALIDA / f"{nombre}.glb"), export_format="GLB", export_yup=True, export_apply=False, export_normals=True, export_tangents=False,
                              export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_materials="EXPORT", export_image_format="NONE",
                              export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True, export_optimize_animation_size=True,
                              export_def_bones=False, export_all_influences=False, export_morph=False, export_extras=False)
    (T.SALIDA / f"{nombre}.tres").write_text(TRES % (sombreador, nombre, nombre, nombre, "".join(f"shader_parameter/{k} = {v}\n" for k, v in material.items()), f"{paso * escala:g}"))
    V = escala * np.concatenate([v for p in partes for v, _, _ in p.puestas])
    print(f"{nombre}: {np.ptp(V, 0).round(2)} de ancho, largo y alto; {len(huesos) + 1} huesos, paso {paso:g}", flush=True)


def _objeto(ms, partes, nivel, esq, escala, cartas=None):
    V, F, UV, N, W, n = [], [], [], [], {}, 0

    def suma(v, t, uv, nn, hueso, donde):
        nonlocal n
        if not len(t):
            return
        hs, w = _pesos(hueso, donde)
        for j, h in enumerate(hs):
            W.setdefault(h, []).append((n, w[:, j]))
        V.append(v)
        F.append(t + n)
        UV.append(uv)
        N.append(nn)
        n += len(v)
    for m, p in zip(ms, partes):
        tuerce = p.tuerce or (lambda v: v)
        suma(tuerce(m["V"]), m["T"], m["UV"], m["N"], p.hueso, m["V"])
        if p.espejo:
            suma(tuerce(m["V"] * (-1, 1, 1)), m["T"][:, ::-1], m["UV"][:, ::-1], m["N"] * (-1, 1, 1), p.espejo, m["V"] * (-1, 1, 1))
        for h, g, va in p.copias:
            g = np.asarray(g)
            v = m["V"] @ g.T + va
            suma(v, m["T"], m["UV"], m["N"] @ g.T, h, v)
    tinta = None
    if cartas:
        tinta = np.tile([.5, .5, .5, .45], (n, 1))
        if cartas[0]:
            q = cartas[0]
            suma(q["V"], q["T"], q["UV"], q["N"], cartas[1], q.get("raiz", q["V"]))
            tinta = np.concatenate([tinta, np.column_stack([np.clip(q["C"] * .5, 0, 1), np.full(len(q["V"]), .2)])])
    V, F, UV, N = (np.concatenate(q) for q in (V, F, UV, N))
    me = bpy.data.meshes.new(nivel)
    me.from_pydata((V * escala).tolist(), [], F.tolist())
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", UV.astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    me.normals_split_custom_set_from_vertices(N.tolist())
    c = me.color_attributes.new("Color", "BYTE_COLOR" if tinta is None else "FLOAT_COLOR", "POINT")
    c.data.foreach_set("color", np.ones(len(V) * 4, np.float32) if tinta is None else tinta.astype(np.float32).ravel())
    me.color_attributes.active_color = c
    me.materials.append(bpy.data.materials.get("monstruo") or bpy.data.materials.new("monstruo"))
    ob = bpy.data.objects.new(nivel, me)
    bpy.context.collection.objects.link(ob)
    for h in esq.data.bones.keys():
        ob.vertex_groups.new(name=h)
    for h, vs in W.items():
        for desde, w in vs:
            w = np.round(w, 3)
            for x in np.unique(w[w > .004]):
                ob.vertex_groups[h].add((np.nonzero(w == x)[0] + desde).tolist(), float(x), "REPLACE")
    ob.parent = esq
    ob.modifiers.new("esqueleto", "ARMATURE").object = esq
    return len(F)
