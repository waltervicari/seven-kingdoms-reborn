"""Dioses de carne: el cuerpo de una persona de MakeHuman puesto en su postura y vuelto arcilla, lo que se le esculpe encima, la ropa, y todo horneado en un mapa de
1024 con tres mallas (de cerca, a la cámara de juego y de lejos). Lo usan genio.py y unkulunkulu.py; corre con construir.sh.

    c = C.Carne(ficha); c.poner({"thigh_l": g, ...})            # la persona, en su postura; g = matriz de giro en los ejes del mundo, además de lo que giró su padre
    a = C.Arcilla(desde, hasta, paso); a.cuerpo(c.V, c.T)       # y bola, curva, caja, aro: con k= se funde con lo que ya había; con saca=True, lo saca
    partes = [C.Parte("cuerpo", a, pesos, pinta, tris=5000), ...]
    C.sacar("genio", partes, HUESOS, MOVIMIENTOS, paso=2.0)

pinta(d) -> dict(color=(n, 3) en sRGB, rug=, metal=, piel=, reino=, brilla=, alto=f). d.P y d.N, dónde está cada punto y hacia dónde mira; d.cav, si es lomo (+) o hueco (-);
d.ao, cuánto cielo ve; d.dato, lo que la parte le puso a cada vértice esculpido (dato=). alto(P) es el relieve más fino, en casilleros.
Mapas: NOMBRE_propio (color; alfa 0,5 normal, de ahí a 1 se tiñe del reino, de ahí a 0 brilla solo), NOMBRE_normal y NOMBRE_orm (oclusión, rugosidad, y en el azul:
0 nada, hasta 0,5 cuánto tiene de piel, de 0,5 a 1 de metal). El hueso aaa_luz no mueve nada: su lugar dice (x) cuánto brillan sus ojos y sus manos y (y) cuánto se blanquea.
La arcilla y el horneado son los de escultura.py, de los monstruos. Rehacerlo da los mismos archivos. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import os
import pathlib
import struct
import sys
import types
import zlib

import bpy
import numpy as np
import pyopenvdb as vdb
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import taller_unidad as T

sys.path.insert(0, str(T.RAIZ / "arte/personas"))
sys.modules.setdefault("malla_edificios", sys.modules.pop("malla"))          # la de los edificios se llama igual que la de las personas
import malla as M  # noqa: E402

BASE = pathlib.Path(os.environ.get("BASE_HUMANA", pathlib.Path.home() / ".local/share/7k-moderno/base-humana"))
BORRADOR = bool(os.environ.get("BORRADOR"))
LADO = 1024
SS = 1 if BORRADOR else 2                      # el color se calcula al doble y se promedia
RAYOS = 10 if BORRADOR else 40
TOPES = (40000, 10000, 2500)
LUZ = "aaa_luz"


def lineal(c):
    c = np.asarray(c, float)
    return np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92)


def srgb(c):
    c = np.clip(np.asarray(c, float), 0, 1)
    return np.where(c > .0031308, 1.055 * c ** (1 / 2.4) - .055, c * 12.92)


def imagen(ruta):
    """En sRGB, de 0 a 1, con la fila 0 abajo."""
    im = bpy.data.images.load(str(ruta), check_existing=False)
    im.colorspace_settings.name = "Non-Color"
    a = np.empty(len(im.pixels), np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(im.size[1], im.size[0], im.channels).astype(np.float64)
    bpy.data.images.remove(im)
    return a


def guardar(ruta, a):
    """PNG de 8 bits, sin nada que cambie de una vez a otra. a: fila 0 abajo."""
    a = (np.clip(a, 0, 1)[::-1] * 255 + .5).astype(np.uint8)
    h, w, k = a.shape
    filas = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, -1)], 1)
    trozo = lambda n, d: struct.pack(">I", len(d)) + n + d + struct.pack(">I", zlib.crc32(n + d))
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {3: 2, 4: 6}[k], 0, 0, 0)) + trozo(b"IDAT", zlib.compress(filas.tobytes(), 1)) + trozo(b"IEND", b""))


# ---------------------------------------------------------------- ruido
_azar = np.random.RandomState(7)
_PERM = np.concatenate([_azar.permutation(256)] * 3)
_GRAD = _azar.normal(size=(256, 3))
_GRAD /= np.linalg.norm(_GRAD, axis=1, keepdims=True)
_PUNTO = _azar.uniform(size=(256, 3))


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

    def cuerpo(s, V, F, k=0.0, ancho=6.0, infla=0.0):
        """Una malla cerrada (vértices y triángulos), hecha arcilla."""
        g = vdb.FloatGrid.createLevelSetFromPolygons(np.asarray(V, np.float64), triangles=np.asarray(F, np.uint32), transform=vdb.createLinearTransform(s.paso), halfWidth=ancho)
        off = np.round(s.o / s.paso).astype(int)
        s.o = off * s.paso
        A = np.zeros(s.n, np.float32)
        g.copyToArray(A, ijk=tuple(int(q) for q in off))
        A = A - (infla(np.stack(np.meshgrid(*[np.arange(n) * s.paso + o for n, o in zip(s.n, s.o)], indexing="ij"), -1)).astype(np.float32) if callable(infla) else infla)
        a = s.F
        h = np.maximum(k - np.abs(a - A), 0) / k if k > 0 else 0
        s.F = np.minimum(a, A) - h * h * k / 4
        return s

    def relieve(s, f, hasta=.02):
        """Abulta f(P) casilleros, sólo cerca de la superficie."""
        c = np.abs(s.F) < hasta
        s.F[c] -= f(np.argwhere(c) * s.paso + s.o).astype(np.float32)
        return s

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


def _sin_migas(V, F, minimo=60):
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
    q = M.quedan(dict(V=V, T=F), cuantos[r[F[:, 0]]] >= minimo)
    return q["V"], q["T"]


# ---------------------------------------------------------------- las partes
class Parte:
    """forma = Arcilla, o (V, T). tris = cuántos de cerca; baja = (V, T): la malla de cerca ya hecha, y no se achica. espejo = el hueso del otro lado (o la misma función): la
    misma pieza dada vuelta, con el mismo pedazo de mapa. copias = [(hueso, giro 3x3, corrido)]. nitido = cuánto más lugar del mapa que las demás. cortes = en cuántos
    pedazos se abre. niveles = en cuáles está (1 cerca, 2 a la cámara de juego, 3 de lejos). minimo = los triángulos que le quedan de lejos por lo menos. dato = (n, k), algo
    por cada vértice de la forma, para pintar. base = cuánto se la cuida al achicar.
    trozo = f(P) -> a qué pedazo del mapa va cada triángulo, en lugar de cortes."""

    def __init__(s, nombre, forma, hueso, pinta, tris=0, espejo=None, nitido=1.0, cortes=3, niveles=3, minimo=12, copias=(), cuida=None, dato=None, baja=None, base=1.0, trozo=None):
        s.nombre, s.hueso, s.pinta, s.tris, s.espejo, s.nitido, s.cortes, s.niveles, s.minimo, s.copias, s.cuida, s.dato, s.baja, s.base = \
            nombre, hueso, pinta, tris, espejo, nitido, cortes, niveles, minimo, copias, cuida, dato, baja, base
        s.trozo = trozo
        s.HV, s.HT = forma.malla() if isinstance(forma, Arcilla) else (np.asarray(forma[0], float), np.asarray(forma[1], int))
        s.HN = M.normales(s.HV, s.HT)
        s.cav = _lomo_o_hueco(s.HV, s.HT, s.HN)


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
    for _ in range(3):
        r = medio(r)
    return r[:, 0]


def _achicar(V, F, n, cuida=None):
    """Con el de Blender: junta vértices donde menos se nota."""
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
            g.add(np.nonzero(np.round(w, 1) == v)[0].tolist(), float(1 - v), "REPLACE")
        d.vertex_group, d.vertex_group_factor = "g", 1.0
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m2 = e.to_mesh()
    m2.calc_loop_triangles()
    r = np.array([v.co[:] for v in m2.vertices]), np.array([t.vertices[:] for t in m2.loop_triangles], int)
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    return r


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
        q = _pedazos(p.V, p.T, p.cortes) if p.trozo is None else np.unique(p.trozo(p.V[p.T].mean(1)), return_inverse=True)[1]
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
    n_ = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    a3 = np.linalg.norm(n_, axis=1)
    for vuelta in range(5):                            # el despliegue deja en casi nada algún rincón de lo que tiene agujeros o hondura (un bigote): ese pedazo se parte, y otra vez
        de = {}
        for i, t in enumerate(F):
            for a in range(3):
                de.setdefault((min(t[a], t[a - 1]), max(t[a], t[a - 1])), set()).add(int(C[i]))
        for e in me.edges:
            e.use_seam = len(de[tuple(sorted(e.vertices))]) > 1
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=.001)
        bpy.ops.uv.select_all(action="SELECT")
        bpy.ops.uv.average_islands_scale()
        bpy.ops.object.mode_set(mode="OBJECT")
        uv = np.zeros(len(F) * 6)
        me.uv_layers[0].data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 3, 2)
        e1, e2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
        a2 = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0])
        apretado = np.bincount(C, a3 * (a2 < .12 * a2.sum() / a3.sum() * a3), c) / np.maximum(np.bincount(C, a3, c), 1e-12)
        mal = np.nonzero((apretado > .06) & (np.bincount(C, minlength=c) > 12))[0]
        if not len(mal) or vuelta == 4:
            break
        for k in mal:
            s = np.nonzero(C == k)[0]
            q = _pedazos(V, F[s], 3)
            C[s] = np.where(q == 0, k, c + q - 1)
            c += q.max()
        print("  se parten: " + ", ".join(sorted({partes[P[C == k][0]].nombre for k in mal})), flush=True)
    uv = uv * np.array([p.nitido for p in partes])[P][:, None, None]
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
    e1, e2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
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


def bari(q, A, B, C):
    n = np.cross(B - A, C - A)
    e = np.maximum((n * n).sum(-1), 1e-20)
    u, v = (np.cross(C - B, q - B) * n).sum(-1) / e, (np.cross(A - C, q - C) * n).sum(-1) / e
    w = np.clip(np.stack([u, v, 1 - u - v], -1), 0, 1)
    return w / w.sum(-1, keepdims=True)


def cercanos(bvh, V, F, P):
    """El triángulo más cercano a cada punto, y sus tres pesos."""
    q, f = np.zeros((len(P), 3)), np.zeros(len(P), int)
    for i, p in enumerate(P.tolist()):
        a, _, k, _ = bvh.find_nearest(p)
        q[i], f[i] = a, k
    t = F[f]
    return f, bari(q, V[t[:, 0]], V[t[:, 1]], V[t[:, 2]])


def _hornear(nombre, partes):
    L = LADO * SS
    color, normal, orm, hay = np.zeros((L, L, 4), np.float32), np.zeros((L, L, 3), np.float32), np.zeros((L, L, 3), np.float32), np.zeros((L, L), bool)
    V, F, n = [], [], 0
    for p in partes:
        for v, t in p.puestas:
            V.append(v)
            F.append(t + n)
            n += len(v)
    todo = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(F).tolist())
    for p in partes:
        t, s = _marco(p)
        a = np.concatenate([p.V[p.T], p.N[p.T], t, s[..., None]], 2)
        im, k = M.raster(p.UV, a, L)
        y, x = np.nonzero(k)
        im = im[y, x]
        P, N, Tg, sg = im[:, :3], M.unidad(im[:, 3:6]), im[:, 6:9], im[:, 9]
        bvh = BVHTree.FromPolygons(p.HV.tolist(), p.HT.tolist())
        lejos = getattr(p, "lejos", min(np.linalg.norm(np.ptp(p.HV, 0)) * .05 + .004, .05))      # p.lejos: si al lado hay otra cosa suya que taparía (la oreja a la sien)
        Q, cara = P.copy(), np.zeros(len(P), int)
        O, S_ = (P + N * lejos).tolist(), (-N).tolist()
        for i in range(len(P)):
            q, m, f, _ = bvh.ray_cast(O[i], S_[i], 2.5 * lejos)
            if f is None or m.dot(Vector(S_[i])) > 0:
                q, m, f, _ = bvh.find_nearest(P[i])
            Q[i], cara[i] = q, f
        w = bari(Q, *(p.HV[p.HT[cara, j]] for j in range(3)))[..., None]
        de = lambda A: sum(w[:, j] * (A[p.HT[cara, j]] if A.ndim > 1 else A[p.HT[cara, j]][:, None]) for j in range(3))
        HN, cav = M.unidad(de(p.HN)), de(p.cav)[:, 0]
        paso = 2 * SS                                  # el cielo, en uno de cada tantos puntos; los demás, de los vecinos
        G = L // paso + 1
        g = np.full((G, G), -1)
        g[y // paso, x // paso] = np.arange(len(y))
        c = np.nonzero(g >= 0)
        ao = np.zeros((G, G, 1))
        ao[c[0], c[1], 0] = _cielo(Q[g[c]], HN[g[c]], todo, .45, None)
        ao = M.muestra(M.rellenar(ao, g >= 0, 3), np.stack([(x + .5) / (paso * G), (y + .5) / (paso * G)], 1))[:, 0]
        r = p.pinta(types.SimpleNamespace(P=Q, N=HN, cav=cav, ao=ao, dato=de(p.dato) if p.dato is not None else None))
        if "alto" in r:                                # el relieve más fino: cuánto cambia el alto para cada lado
            e = .0012
            h0 = r["alto"](Q)
            gr = np.stack([r["alto"](Q + np.eye(3)[j] * e) - h0 for j in range(3)], 1) / e
            HN = M.unidad(HN - (gr - (gr * HN).sum(1, keepdims=True) * HN))
        dado = lambda q, v: np.clip(np.broadcast_to(np.asarray(r.get(q, v), float), len(P)), 0, 1)
        color[y, x, :3] = lineal(np.clip(r["color"], 0, 1))
        color[y, x, 3] = .5 + .5 * dado("reino", 0) - .5 * dado("brilla", 0)
        normal[y, x] = M.a_tangente(HN, N, Tg, sg)
        orm[y, x] = np.stack([dado("ao", ao), dado("rug", .8), np.where(dado("metal", 0) > .02, .5 + .5 * dado("metal", 0), .5 * dado("piel", 0))], 1)
        hay |= k
        print(f"  {p.nombre}: {len(p.HT)} esculpidos, {len(P)} puntos", flush=True)
    for que, im in (("propio", color), ("normal", normal), ("orm", orm)):
        im = M.rellenar(im, hay, 10 * SS).astype(np.float64)
        im[~(np.abs(im).sum(-1) > 0)] = {"propio": (.06, .05, .04, .5), "normal": (0, 0, 1), "orm": (1, .8, 0)}[que]
        im = im.reshape(LADO, SS, LADO, SS, -1).mean((1, 3))
        if que == "propio":
            im[..., :3] = srgb(im[..., :3])
        if que == "normal":
            im = M.unidad(im) * .5 + .5
        guardar(T.RAIZ / f".sk/unidades/{nombre}_{que}.png", im)


# ---------------------------------------------------------------- moverse
def euler(x=0, y=0, z=0):
    return giro(x, y, z)


def eje(e, grados):
    e = np.asarray(e, float) / np.linalg.norm(e)
    return np.array(Matrix.Rotation(math.radians(grados), 3, Vector(e)))


def de_a(a, b):
    """El giro más corto que lleva la dirección a a la b."""
    return np.array(Vector(a).rotation_difference(Vector(b)).to_matrix())


def _marco2(d, h):
    d = M.unidad(np.asarray(d, float))
    h = M.unidad(h - d * (h @ d))
    return np.stack([d, h, np.cross(d, h)], 1)


class Brazo:
    """Dos tramos con bisagra. S, E, W: hombro, codo y muñeca en reposo. bisagra: si el brazo está derecho en reposo hay que decirla."""

    def __init__(s, S, E, W, bisagra=None):
        s.S, s.E, s.W = (np.asarray(q, float) for q in (S, E, W))
        s.d1, s.d2 = M.unidad(s.E - s.S), M.unidad(s.W - s.E)
        s.b = M.unidad(np.cross(s.d1, s.d2)) if bisagra is None else np.asarray(bisagra, float)
        s.l1, s.l2 = np.linalg.norm(s.E - s.S), np.linalg.norm(s.W - s.E)

    def a(s, hombro, muneca, polo):
        """(giro del brazo, giro del antebrazo), en los ejes del mundo, para que la muñeca llegue ahí con el codo hacia polo."""
        v = np.asarray(muneca, float) - hombro
        d = np.clip(np.linalg.norm(v), abs(s.l1 - s.l2) * 1.05, (s.l1 + s.l2) * .998)
        v = M.unidad(v)
        p = np.asarray(polo, float)
        p = M.unidad(p - v * (p @ v))
        c = (s.l1 ** 2 + d * d - s.l2 ** 2) / (2 * s.l1 * d)
        d1 = v * c + p * math.sqrt(max(0, 1 - c * c))
        d2 = M.unidad(v * d - d1 * s.l1)
        b = np.cross(p, v)
        return _marco2(d1, b) @ _marco2(s.d1, s.b).T, _marco2(d2, b) @ _marco2(s.d2, s.b).T


def _pose(p):
    """(grados | matriz) o (grados | matriz, corrido, talla)."""
    if p is None:
        return Matrix.Identity(3).to_quaternion(), (0, 0, 0), (1, 1, 1)
    if isinstance(p, np.ndarray) or not isinstance(p[0], (tuple, list, np.ndarray)):
        p = (p,)
    g = p[0] if isinstance(p[0], np.ndarray) else giro(*p[0])
    t = p[2] if len(p) > 2 else 1.0
    return Matrix(g).to_quaternion(), tuple(p[1]) if len(p) > 1 else (0, 0, 0), tuple(t) if isinstance(t, (tuple, list)) else (t,) * 3


def _mover(esq, movimientos):
    bpy.context.scene.render.fps = T.FPS
    esq.animation_data_create()
    nombres = [b.name for b in esq.data.bones]
    for nombre, (dura, f) in movimientos.items():
        n = round(dura * T.FPS)
        assert abs(n / T.FPS - dura) < 1e-6, f"{nombre}: {dura} s no son cuadros enteros de un treintavo"
        poses = [f(i / n, i / T.FPS) for i in range(n + 1)]
        act = bpy.data.actions.new(nombre)
        act.use_fake_user = True
        for h in nombres:
            antes, vals = None, []
            for p in poses:
                assert not set(p) - set(nombres), f"{nombre}: no hay ningún hueso {set(p) - set(nombres)}"
                q, l, t = _pose(p.get(h))
                q = -q if antes and antes.dot(q) < 0 else q
                antes = q
                vals.append((*q, *l, *t))
            v = np.array(vals)
            if nombre.endswith("-loop"):
                assert abs(v[0, :4] @ v[-1, :4]) > .9999 and np.abs(v[0, 4:] - v[-1, 4:]).max() < .004, f"{nombre}: {h} no termina donde empezó"
            for ruta, a, b, quieto in (("rotation_quaternion", 0, 4, None), ("location", 4, 7, 0), ("scale", 7, 10, 1)):
                if quieto is not None and np.abs(v[:, a:b] - quieto).max() < 1e-6:
                    continue
                for c in range(b - a):
                    fc = act.fcurves.new(f'pose.bones["{h}"].{ruta}', index=c, action_group=h)
                    fc.keyframe_points.add(len(v))
                    fc.keyframe_points.foreach_set("co", np.stack([np.arange(len(v)), v[:, a + c]], 1).ravel())
                    fc.keyframe_points.foreach_set("interpolation", [1] * len(v))
                    fc.update()
        esq.animation_data.action = act
    esq.animation_data.action = None


# ---------------------------------------------------------------- la persona
class Carne:
    """La persona de MakeHuman de esa ficha (base.py), subdividida: V, T, UV (por esquina), W por hueso de MPFB, y en marca["lips"], ["ears"]... qué puntos son de cada cosa."""

    def __init__(s, q):
        import hashlib
        import json
        import subprocess
        guion = T.RAIZ / "arte/unidades/persona_base.py"
        ficha = json.dumps(q, sort_keys=True)
        f = T.RAIZ / ".sk/unidades" / f"persona-{hashlib.sha256((ficha + guion.read_text()).encode()).hexdigest()[:16]}.npz"
        if not f.exists():                             # MakeHuman, en su propio Blender: el que lo tiene cargado se cae al exportar
            f.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run([str(T.RAIZ / "arte/personas/blender.sh"), str(guion), ficha, str(f)], check=True, stdout=subprocess.DEVNULL, env={k: v for k, v in os.environ.items() if not k.startswith("PYTHON")})
        d = np.load(f)
        s.q, s.V0, s.T, s.UV, s.W = q, d["V"], d["T"], d["UV"], d["W"]
        s.huesos = d["huesos"].tolist()
        s.padre = {h: p or None for h, p in zip(s.huesos, d["padres"].tolist())}
        s.r0 = dict(zip(s.huesos, d["cabezas"]))
        s.ojos0 = {"l": (d["ojo_l"][:3], d["ojo_l"][3]), "r": (d["ojo_r"][:3], d["ojo_r"][3])}
        s.marca = {h: d["marcas"][:, i] for i, h in enumerate(("lips", "ears", "fingernails", "nipple", "scalp"))}
        s.poner({})

    def poner(s, giros, talla=None, escala=1.0, corre=(0, 0, 0)):
        """giros: hueso -> matriz, en los ejes del mundo y además del giro del padre. talla: hueso -> cuánto más grande (lo heredan los que cuelgan de él)."""
        talla = talla or {}
        s.A = {}                                       # hueso -> (matriz, corrido): de reposo a la postura
        s.R = {}
        for h in s.huesos:                             # los padres van antes
            p = s.padre[h]
            Rp, Ap, tp, kp = s.R[p] if p else (np.eye(3), np.eye(3), np.zeros(3), 1.0)
            R = giros.get(h, np.eye(3)) @ Rp
            k = kp * talla.get(h, 1.0)
            A = R * k
            cab = Ap @ s.r0[h] + tp                    # dónde quedó la articulación
            s.R[h] = (R, A, cab - A @ s.r0[h], k)
        V = np.zeros_like(s.V0)
        for j, h in enumerate(s.huesos):
            w = s.W[:, j]
            c = w > 0
            _, A, t, _ = s.R[h]
            V[c] += w[c, None] * (s.V0[c] @ A.T + t)
        corre = np.asarray(corre, float)
        fin = lambda p: (np.asarray(p) + corre) * escala
        s.V = fin(V)
        s.art = {h: fin(s.R[h][1] @ s.r0[h] + s.R[h][2]) for h in s.huesos}
        _, A, t, k = s.R["head"]
        s.ojos = {l: (fin(A @ c + t), r * k * escala) for l, (c, r) in s.ojos0.items()}
        s.escala = escala
        s._bvh = None
        return s

    def deformar(s, f):
        """Lo que quedó en su postura, y sus articulaciones, por f(puntos) -> puntos."""
        s.V = f(s.V)
        s.art = {h: f(p[None])[0] for h, p in s.art.items()}
        s.ojos = {l: (f(p[None])[0], r) for l, (p, r) in s.ojos.items()}
        s._bvh = None
        return s

    def puno(s, g, l, mano, *grados):
        """Suma a los giros los de los cuatro dedos de esa mano, cerrándose; mano = cómo quedó girada, en el mundo."""
        for d in ("index", "middle", "ring", "pinky"):
            a, b, e = (s.r0[f"{d}_0{i}_{l}"] for i in (1, 2, 3))
            x = np.asarray(mano) @ np.cross(b - a, e - b)          # para donde ya se doblan
            for k, a in enumerate(grados, 1):
                g[f"{d}_0{k}_{l}"] = eje(x, a)

    def cerca(s, P):
        if s._bvh is None:
            s._bvh = BVHTree.FromPolygons(s.V.tolist(), s.T.tolist())
        return cercanos(s._bvh, s.V, s.T, P)

    def pesos(s, P, a_quien, vueltas=0, T=None):
        """(nombres, pesos) de cada punto: los de MakeHuman, sumados según a_quien: hueso de MPFB -> el nuestro."""
        f, w = s.cerca(P)
        W = (w[..., None] * s.W[s.T[f]]).sum(1)
        ns = sorted(set(a_quien.values()))
        r = np.zeros((len(P), len(ns)))
        for j, h in enumerate(s.huesos):
            r[:, ns.index(a_quien[h])] += W[:, j]
        return ns, r

    def foto(s, P, cual):
        """El color de esa piel de los paquetes en cada punto, en luz lineal, y las marcas (labios, orejas, uñas...)."""
        f, w = s.cerca(P)
        d = BASE / "blender-usuario/mpfb/data/skins" / cual
        nombre = next(l.split()[1].split("/")[-1] for l in open(sorted(d.glob("*.mhmat"))[0]) if l.startswith("diffuseTexture"))
        im = imagen(d / nombre)[..., :3]
        uv = (w[..., None] * s.UV[f]).sum(1)
        return lineal(M.muestra(im, uv)), {k: (w * v[s.T[f]]).sum(1) for k, v in s.marca.items()}


# ---------------------------------------------------------------- armarlo
TRES = '''[gd_resource type="ShaderMaterial" load_steps=5 format=3]

[ext_resource type="Shader" path="res://arte/unidades/carne_tropa.gdshader" id="1"]
[ext_resource type="Texture2D" path="res://arte/unidades/%s_propio.webp" id="2"]
[ext_resource type="Texture2D" path="res://arte/unidades/%s_normal.webp" id="3"]
[ext_resource type="Texture2D" path="res://arte/unidades/%s_orm.webp" id="4"]

[resource]
shader = ExtResource("1")
shader_parameter/atlas_color = ExtResource("2")
shader_parameter/propio = ExtResource("2")
shader_parameter/atlas_normal = ExtResource("3")
shader_parameter/atlas_orm = ExtResource("4")
%smetadata/paso = %s
'''


def _pesos(hueso, V):
    return hueso(V) if callable(hueso) else ([hueso], np.ones((len(V), 1)))


def sacar(nombre, partes, huesos, movimientos, paso, material=None, datos=None):
    """paso = casilleros que avanza en una vuelta de «caminar». material = lo que cambia del sombreador; datos = metadata para el juego. Los dos, ya escritos como en un .tres."""
    T.malla.limpiar()
    for p in partes:
        p.V, p.T = (np.asarray(p.baja[0], float), np.asarray(p.baja[1], int)) if p.baja else _achicar(p.HV, p.HT, p.tris, p.cuida)
        p.N = M.normales(p.V, p.T)
    _abrir(partes)
    cuenta = lambda p: (2 if p.espejo else 1) * (1 + len(p.copias))
    niveles = [[dict(V=p.V, T=p.T, UV=p.UV, N=p.N) for p in partes]]
    for k in (1, 2):                                   # cada nivel sale del anterior, sin mover el mapa ni inventar normales
        van = np.array([p.niveles > k for p in partes])
        hoy = [len(m["T"]) for m in niveles[-1]]
        base = np.array([len(m["T"]) ** .85 * v * p.base for m, v, p in zip(niveles[0], van, partes)])      # se reparte por la raíz: lo chico pierde menos
        veces = np.array([cuenta(p) for p in partes])
        pide = TOPES[k] * .985
        while True:
            f = pide / (base * veces).sum()
            for _ in range(40):
                n = np.minimum(np.maximum(base * f, [p.minimo * v for p, v in zip(partes, van)]), hoy) * van
                f *= pide / max((n * veces).sum(), 1)
            r = [M.reducir(m, int(q)) if v else dict(m, T=m["T"][:0], UV=m["UV"][:0]) for m, q, v in zip(niveles[-1], n, van)]
            son = sum(len(m["T"]) * v for m, v in zip(r, veces))
            if son <= TOPES[k] or pide < TOPES[k] * .5:
                break
            pide -= son - TOPES[k] + 8             # las costuras no dejaron bajar a alguna: que lo paguen las demás
        niveles.append(r)
    esq = T._esqueleto({LUZ: ((0, 0, 0), None), **huesos})
    for m, nivel, tope in zip(niveles, ("cerca", "juego", "lejos"), TOPES):
        n = _objeto(m, partes, nivel, esq)
        print(f"  {nivel}: {n} triángulos de {tope}{'   OJO: se pasa' if n > tope else ''}   " + ", ".join(f"{p.nombre} {len(q['T'])}" for p, q in zip(partes, m)), flush=True)
    for p in partes:                                   # donde queda cada copia, para la oclusión
        p.puestas = [(v, t) for v, t, *_ in _copias(dict(V=p.V, T=p.T, UV=p.UV, N=p.N), p)]
    _hornear(nombre, partes)
    _mover(esq, movimientos)
    T.SALIDA.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(T.SALIDA / f"{nombre}.glb"), export_format="GLB", export_yup=True, export_apply=False, export_normals=True, export_tangents=False,
                              export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_materials="EXPORT", export_image_format="NONE",
                              export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True, export_optimize_animation_size=True,
                              export_def_bones=False, export_all_influences=False, export_morph=False, export_extras=False)
    (T.SALIDA / f"{nombre}.tres").write_text(TRES % (nombre, nombre, nombre, "".join(f"shader_parameter/{k} = {v}\n" for k, v in (material or {}).items())
                                                    + "".join(f"metadata/{k} = {v}\n" for k, v in (datos or {}).items()), f"{paso:g}"))
    V = np.concatenate([v for p in partes for v, _ in p.puestas])
    print(f"{nombre}: {np.ptp(V, 0).round(2)} de ancho, largo y alto; {len(huesos) + 2} huesos, paso {paso:g}", flush=True)


def _copias(m, p):
    """La pieza donde está, su espejo, y sus copias con los suyos: (V, T, UV, N, hueso)."""
    r = []
    for h, g, va in [(None, np.eye(3), np.zeros(3))] + [(h, np.asarray(g, float), np.asarray(va, float)) for h, g, va in p.copias]:
        v, n = m["V"] @ g.T + va, m["N"] @ g.T
        r.append((v, m["T"], m["UV"], n, h[0] if isinstance(h, tuple) else h or p.hueso))
        if p.espejo:
            r.append((v * (-1, 1, 1), m["T"][:, ::-1], m["UV"][:, ::-1], n * (-1, 1, 1), h[1] if isinstance(h, tuple) else h or p.espejo))
    return r


def _objeto(ms, partes, nivel, esq):
    V, F, UV, N, W, n = [], [], [], [], {}, 0
    for m, p in zip(ms, partes):
        if not len(m["T"]):
            continue
        for v, t, uv, nn, hueso in _copias(m, p):
            hs, w = _pesos(hueso, v)
            for j, h in enumerate(hs):
                W.setdefault(h, []).append((n, w[:, j]))
            V.append(v)
            F.append(t + n)
            UV.append(uv)
            N.append(nn)
            n += len(v)
    V, F, UV, N = (np.concatenate(q) for q in (V, F, UV, N))
    me = bpy.data.meshes.new(nivel)
    me.from_pydata(V.tolist(), [], F.tolist())
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", UV.astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    me.normals_split_custom_set_from_vertices(N.tolist())
    c = me.color_attributes.new("Color", "BYTE_COLOR", "POINT")
    c.data.foreach_set("color", np.ones(len(V) * 4, np.float32))
    me.color_attributes.active_color = c
    me.materials.append(bpy.data.materials.get("carne") or bpy.data.materials.new("carne"))
    ob = bpy.data.objects.new(nivel, me)
    bpy.context.collection.objects.link(ob)
    for h in esq.data.bones.keys():
        ob.vertex_groups.new(name=h)
    for h, vs in W.items():
        assert h in ob.vertex_groups, f"no hay ningún hueso {h}"
        for desde, w in vs:
            w = np.round(w, 2)
            for x in np.unique(w[w > .004]):
                ob.vertex_groups[h].add((np.nonzero(w == x)[0] + desde).tolist(), float(x), "REPLACE")
    ob.parent = esq
    ob.modifiers.new("esqueleto", "ARMATURE").object = esq
    return len(F)


# ---------------------------------------------------------------- hojas
def hoja(f, nu, nv, grueso=0.0, atras=None):
    """Una grilla: f(u, v) -> puntos, con u y v de 0 a 1 (arrays). Devuelve (V, T, uv de cada vértice). Mira hacia du x dv."""
    u, v = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), indexing="ij")
    P = f(u.ravel(), v.ravel())
    i = (np.arange(nu)[:, None] * (nv + 1) + np.arange(nv)[None]).ravel()
    a, b, c, d = i, i + nv + 1, i + nv + 2, i + 1
    return P, np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)]), np.stack([u.ravel(), v.ravel()], 1)


def recorta(m, cuales):
    """Sólo los triángulos con el medio donde cuales(P) dice que sí: sin tapa, así la luz sigue de largo de una parte a la otra."""
    V, T = m.malla() if isinstance(m, Arcilla) else m
    q = M.quedan(dict(V=V, T=T), cuales(V[T].mean(1)))
    return q["V"], q["T"]


def orillas(m):
    """Los bordes de una malla abierta, cada uno como una vuelta de vértices, del más largo al más corto."""
    T_ = m[1]
    hay = {(int(a), int(b)) for t in T_ for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))}
    sigue = {b: a for a, b in hay if (b, a) not in hay}
    r = []
    while sigue:
        v = [min(sigue)]
        while v[-1] in sigue:
            v.append(sigue.pop(v[-1]))
        r.append(v[:-1])
    return sorted(r, key=len, reverse=True)


def emparejar(m, vueltas=14):
    """El borde de un recorte sale en escalones: los deja lisos. Antes saca los flecos que se tocan en un solo punto, que enredan la vuelta."""
    V, T_ = m
    while True:
        e = np.sort(np.concatenate([T_[:, [0, 1]], T_[:, [1, 2]], T_[:, [2, 0]]]), 1)
        u, n = np.unique(e, axis=0, return_counts=True)
        g = np.bincount(u[n == 1].ravel(), minlength=len(V))
        mal = (g[T_] > 2).any(1) | (g[T_] > 0).all(1)          # y los triángulos que cuelgan de la orilla
        if not mal.any():
            break
        T_ = T_[~mal]
    q = M.quedan(dict(V=V, T=T_), np.ones(len(T_), bool))
    V, T_ = _sin_migas(q["V"], q["T"], len(q["T"]) // 5)
    m, V = (V, T_), V.copy()
    for o in orillas(m):
        if len(o) > 12:
            for _ in range(vueltas):
                V[o] = (np.roll(V[o], 1, 0) + V[o] + np.roll(V[o], -1, 0)) / 3
    return V, m[1]


def tubo(pts, r, lados=6, cerrado=False, chato=1.0):
    """Un cordón por esos puntos, sin puntas. Devuelve (V, T, (a lo largo, alrededor) de cada vértice)."""
    p = np.asarray(pts, float)
    n = len(p)
    r = np.broadcast_to(np.asarray(r, float), n)
    d = np.gradient(p, axis=0) if not cerrado else np.roll(p, -1, 0) - np.roll(p, 1, 0)
    d = M.unidad(d)
    a = np.array((0, 0, 1.0)) if abs(d[0, 2]) < .8 else np.array((1.0, 0, 0))
    V, dato = [], []
    for i in range(n):
        a = M.unidad(a - d[i] * (a @ d[i]))
        b = np.cross(d[i], a)
        g = 2 * np.pi * np.arange(lados) / lados
        V.append(p[i] + r[i] * (np.cos(g)[:, None] * a + np.sin(g)[:, None] * b * chato))
        dato.append(np.stack([np.full(lados, i / max(n - 1, 1)), np.arange(lados) / lados], 1))
    V, T = np.concatenate(V), []
    for i in range(n if cerrado else n - 1):
        j = (i + 1) % n
        for k in range(lados):
            m = (k + 1) % lados
            T += [(i * lados + k, j * lados + k, j * lados + m), (i * lados + k, j * lados + m, i * lados + m)]
    return V, np.array(T), np.concatenate(dato)


def bola(c, r, n=24):
    """Una esfera cerrada."""
    V, T_, _ = hoja(lambda u, v: np.stack([np.sin(np.pi * v) * np.cos(2 * np.pi * u), np.sin(np.pi * v) * np.sin(2 * np.pi * u), -np.cos(np.pi * v)], 1), n, n // 2)
    _, uno, de = np.unique(np.round(V, 6) + 0.0, axis=0, return_index=True, return_inverse=True)
    T_ = de.reshape(-1)[T_]
    T_ = T_[(T_[:, 0] != T_[:, 1]) & (T_[:, 1] != T_[:, 2]) & (T_[:, 0] != T_[:, 2])]
    return np.asarray(c) + r * V[uno], T_
