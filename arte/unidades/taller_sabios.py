"""El taller de los dioses sabios (jing_nung.py, gran_sanador.py, dominamentes.py): lo esculpido, lo que se hace por fórmula y los cuerpos de MakeHuman, en un solo
mapa propio de 1024 y tres niveles (cerca, juego y lejos).

    import taller_sabios as S
    a = S.Arcilla((-.2, -.2, 0), (.2, .2, .5), .003)          # de dónde a dónde, y cuánto mide un granito
    a.palo((0, 0, .1), (0, 0, .4), .05, .03)                  # y bola, curva, caja, aro: con k= se funde con lo que ya había; con saca=True, lo saca
    S.Parte("cuerno", a, "cabeza", pinta, tris=300, espejo="cabeza")        # se achica, se le abre el mapa solo y se le hornea el detalle
    S.Lamina("pluma", (0, 660, 1024, 176), hacer, dibujo)                    # hacer(nivel) -> mallas con sus UV de 0 a 1 en ese rectángulo; dibujo(u, v) -> lo que se pinta
    S.sacar("jing_nung", partes, laminas, HUESOS, MOVIMIENTOS, paso=3.2)

pinta(P, N, cav, ao, datos) y dibujo(u, v) -> dict(color=(n, 3) en sRGB, rug=, metal=, alto=, alfa=): alto es el relieve fino, en casilleros; en pinta es una función de P.
Un movimiento es f(fase de 0 a 1, segundos) -> {hueso: matriz 4x4 que lleva de la pose de modelado a la del momento}: los huesos no cuelgan unos de otros, y los que no
dice se quedan. El hueso aaa_luz no mueve nada: dice cuánto se enciende el poder (x) y cuánto se deshizo el dios (z); lo lee sabios.gdshaderinc.
El modelo sale puesto como en el primer cuadro de «quieto», para que el mouse y la barra de vida lo encuentren donde se lo ve.
El color de cada vértice: oclusión, cuánta luz deja pasar, cuánto flamea y, en el alfa, 0 común, 0,35 brilla solo, 1 se tiñe del reino.
La arcilla y el reparto en pedazos son los de escultura.py (los monstruos de hueso, rama estilo/mo-huesos). Todo mira a -Y; su izquierda es +X; un casillero es 1.
Rehacerlo da los mismos archivos. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import os
import pathlib
import sys

sys.dont_write_bytecode = True
RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ / "arte/personas"), str(RAIZ / "arte/unidades")]

import bpy  # noqa: E402
import numpy as np  # noqa: E402
import pyopenvdb as vdb  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

import malla as M  # noqa: E402

BORRADOR = bool(os.environ.get("BORRADOR"))
LADO = 512 if BORRADOR else 1024
RAYOS = 10 if BORRADOR else 40
TOPES = (40000, 10000, 2500)
FPS = 30
LUZ = "aaa_luz"
NIVELES = ("cerca", "juego", "lejos")
SALIDA = RAIZ / "frente3d/arte/unidades"
unidad = M.unidad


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
    """tris = cuántos de cerca. nitido = cuánto más lugar del mapa que las demás. cortes = en cuántos pedazos se abre para el mapa. niveles = en cuáles está (1 cerca,
    2 a la cámara de juego, 3 de lejos). hueso = su nombre, o f(P) -> (nombres, pesos (n, k)). espejo = lo mismo, del otro lado. copias = [(hueso, giro 3x3, va)].
    calma = cuántas veces se emparejan sus lomos y huecos. zonas = (f(centros) -> número de zona, [cuánto lugar del mapa], [en cuántos pedazos]): la cara lleva más que la espalda, sin cortar la malla.
    mitad = es la mitad izquierda de algo parejo: se cierra sola en x = 0, y la otra sale de espejo.
    cera = (cuánta luz deja pasar, cuánto flamea, clase: 0 común, .35 brilla, 1 reino). arcilla = una Arcilla, o (V, T), o (V, T, datos por esquina)."""

    def __init__(s, nombre, arcilla, hueso, pinta, tris, espejo=None, nitido=1.0, cortes=3, niveles=3, minimo=12, copias=(), cuida=None, cera=(0, 0, 0), reparte=1.0, tapa=True, mitad=False, zonas=None, calma=0):
        s.nombre, s.hueso, s.pinta, s.tris, s.espejo, s.nitido, s.cortes, s.niveles, s.minimo, s.copias, s.cuida = nombre, hueso, pinta, tris, espejo, nitido, cortes, niveles, minimo, copias, cuida
        s.cera, s.reparte, s.tapa, s.mitad, s.zonas = cera, reparte, tapa, mitad, zonas
        q = arcilla.malla() if isinstance(arcilla, Arcilla) else arcilla
        s.HV, s.HT = np.asarray(q[0], float), np.asarray(q[1], int)
        s.HD = q[2] if len(q) > 2 else None
        s.CV, s.CT = s.HV, s.HT                           # con la tapa del medio, que se saca después de achicar
        if mitad:
            s.HV, s.HT = _sin_tapa(s.HV, s.HT)
        s.HN = _canto(s.HV, M.normales(s.HV, s.HT)) if mitad else M.normales(s.HV, s.HT)
        s.cav = _calmar(s.HT, _lomo_o_hueco(s.HV, s.HT, s.HN), calma)


def media(a):
    """La malla de media pieza: una Arcilla que empieza en x = -paso, cortada derecha en x = 0. Para Parte(..., mitad=True)."""
    V, T = a.malla()
    V[V[:, 0] < a.o[0] + 1.02 * a.paso, 0] = 0
    return V, T


def _sin_tapa(V, T):
    m = M.quedan(dict(V=V, T=T), ~(np.abs(V[T][:, :, 0]) < 1e-6).all(1))
    return m["V"], m["T"]


def _canto(V, N):
    N = N.copy()
    N[np.abs(V[:, 0]) < 1e-6, 0] = 0
    return unidad(N)


def _calmar(T, x, veces):
    """Lo mismo, emparejado con los vecinos: en una malla de cuadros, los vértices donde se juntan tres o cinco salen manchados."""
    ar = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    n = np.maximum(np.bincount(ar.ravel(), minlength=len(x)), 1)
    for _ in range(veces):
        x = (np.bincount(ar[:, 0], x[ar[:, 1]], len(x)) + np.bincount(ar[:, 1], x[ar[:, 0]], len(x))) / n
    return x


class Lamina:
    """Lo que se hace por fórmula, con su rectángulo (x, y, ancho, alto) del mapa de 1024. hacer(nivel) -> [dict(V, T, UV (m, 3, 2), hueso=, y si hace falta N, cera, ao)];
    dibujo(u, v) -> dict(color, rug, metal, alto (n), alfa), con mide = (ancho, alto) en casilleros, para el relieve."""

    def __init__(s, nombre, lugar, hacer, dibujo, mide):
        s.nombre, s.lugar, s.hacer, s.dibujo, s.mide = nombre, lugar, hacer, dibujo, mide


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
            g.add(np.nonzero(np.round(w, 1) == v)[0].tolist(), float(1 - .8 * v), "REPLACE")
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


def _abrir(partes, cuadro):
    """El lugar de cada parte en el mapa: se abren todas juntas y se acomodan en el cuadrado (x, y, lado) que les toca."""
    V, F, C, P, Z, n, c = [], [], [], [], [], 0, 0
    for i, p in enumerate(partes):
        if p.zonas:
            z = p.zonas[0](p.V[p.T].mean(1))
            q, h = np.zeros(len(p.T), int), 0
            for k, cortes in enumerate(p.zonas[2]):
                if (z == k).any():
                    q[z == k] = _pedazos(p.V, p.T[z == k], cortes) + h
                    h = q[z == k].max() + 1
            Z.append(np.array(p.zonas[1], float)[z])
        else:
            q = _pedazos(p.V, p.T, p.cortes)
            Z.append(np.full(len(q), p.nitido))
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
    de = {}
    for i, t in enumerate(F):
        for a in range(3):
            de.setdefault((min(t[a], t[a - 1]), max(t[a], t[a - 1])), set()).add(int(C[i]))
    for e in me.edges:
        e.use_seam = len(de[tuple(sorted(e.vertices))]) > 1
    lee = lambda: (lambda uv: (me.uv_layers[0].data.foreach_get("uv", uv), uv.reshape(-1, 3, 2))[1])(np.zeros(len(F) * 6))
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=.001)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")
    uv = lee() * np.concatenate(Z)[:, None, None]
    me.uv_layers[0].data.foreach_set("uv", uv.astype(np.float32).ravel())
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(udim_source="CLOSEST_UDIM", rotate=True, rotate_method="ANY", scale=True, margin_method="FRACTION", margin=.005, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    uv = lee()
    e1, e2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    print(f"  mapa: {c} pedazos, ocupan el {50 * np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]).sum():.0f} % de su cuadro", flush=True)
    uv = (uv * cuadro[2] + [cuadro[0], cuadro[1]]) / 1024
    for i, p in enumerate(partes):
        p.UV = uv[P == i].copy()
    bpy.data.objects.remove(ob)


# ---------------------------------------------------------------- hornear
def _marco(V, T, UV, N):
    """Las mismas tangentes que saca Godot."""
    me = bpy.data.meshes.new("t")
    me.from_pydata(V.tolist(), [], T.tolist())
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", UV.astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(T), bool))
    me.normals_split_custom_set_from_vertices(N.tolist())
    me.calc_tangents(uvmap="UVMap")
    t, s = np.zeros(len(T) * 9), np.zeros(len(T) * 3)
    me.loops.foreach_get("tangent", t)
    me.loops.foreach_get("bitangent_sign", s)
    bpy.data.meshes.remove(me)
    return t.reshape(-1, 3, 3), s.reshape(-1, 3)


def cielo(P, N, bvh, alcance=.35, rayos=None):
    """Cuánto cielo ve cada punto: 1, todo."""
    n = rayos or RAYOS
    i = np.arange(n) + .5
    z = 1 - i / n
    a = math.pi * (1 + 5 ** .5) * i
    q = np.sqrt(1 - z * z)
    ds = np.stack([q * np.cos(a), q * np.sin(a), z], 1)
    r, pesa = np.zeros(len(P)), z.sum()
    e = np.where(np.abs(N[:, 2:3]) < .9, np.array([[0, 0, 1.0]]), np.array([[1.0, 0, 0]]))
    X = unidad(np.cross(e, N))
    Y = np.cross(N, X)
    g = np.random.RandomState(3).uniform(0, 2 * math.pi, len(P))
    for i in range(len(P)):
        c, s = math.cos(g[i]), math.sin(g[i])
        D = (ds[:, :1] * c - ds[:, 1:2] * s) * X[i] + (ds[:, :1] * s + ds[:, 1:2] * c) * Y[i] + ds[:, 2:] * N[i]
        o = Vector(P[i] + N[i] * .006)
        v = 0
        for d, w in zip(D.tolist(), z):
            k = bvh.ray_cast(o, Vector(d), alcance)[3]
            if k is not None:
                v += w * (1 - (k / alcance) ** 2 * .8)
        r[i] = 1 - v / pesa
    return r


def _arbol(ms):
    V, F, n = [], [], 0
    for v, t in ms:
        V.append(v)
        F.append(t + n)
        n += len(v)
    return BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(F).tolist())


def _puestas(p, m):
    r = [(m["V"], m["T"])]
    if p.espejo:
        r.append((m["V"] * (-1, 1, 1), m["T"][:, ::-1]))
    for _, g, va in p.copias:
        r.append((m["V"] @ np.asarray(g).T + va, m["T"]))
    return r


def _poner_en(mapas, y, x, r, n, normal, ao, cuadro=None):
    dado = lambda q, v: np.broadcast_to(np.asarray(r.get(q, v), float), n)
    mapas["color"][y, x, :3] = np.clip(r["color"], 0, 1)
    mapas["color"][y, x, 3] = np.clip(dado("alfa", 1), 0, 1)
    mapas["normal"][y, x] = normal * .5 + .5
    mapas["orm"][y, x] = np.stack([np.clip(ao * dado("ao", 1), 0, 1), np.clip(dado("rug", .7), .04, 1), np.clip(dado("metal", 0), 0, 1)], 1)
    mapas["hay"][y, x] = True


def _hornear(nombre, partes, laminas):
    L = LADO
    mapas = dict(color=np.zeros((L, L, 4)), normal=np.zeros((L, L, 3)), orm=np.zeros((L, L, 3)), hay=np.zeros((L, L), bool))
    tapan = [q for p in partes if p.tapa for q in _puestas(p, p.niveles_[0])] + [(m["V"], m["T"]) for l in laminas for m in l.de_cerca if m.get("tapa", True)]
    todo = _arbol(tapan)
    for p in partes:
        m0 = p.niveles_[0]
        t, s = _marco(m0["V"], m0["T"], m0["UV"], m0["N"])
        im, k = M.raster(m0["UV"], np.concatenate([m0["V"][m0["T"]], m0["N"][m0["T"]], t, s[..., None]], 2), L)
        y, x = np.nonzero(k)
        im = im[y, x]
        P, N, Tg, sg = im[:, :3], unidad(im[:, 3:6]), im[:, 6:9], im[:, 9]
        bvh = BVHTree.FromPolygons(p.HV.tolist(), p.HT.tolist())
        lejos = np.linalg.norm(np.ptp(p.HV, 0)) * .04 + .004
        Q, f = P.copy(), np.zeros(len(P), int)
        for i, (o, d) in enumerate(zip((P + N * lejos).tolist(), (-N).tolist())):
            q, m, g, _ = bvh.ray_cast(Vector(o), Vector(d), 2.5 * lejos)
            if g is None or m.dot(Vector(d)) > 0:
                q, m, g, _ = bvh.find_nearest(Vector(P[i]))
            Q[i], f[i] = q, g
        A, B, C = (p.HV[p.HT[f, j]] for j in range(3))
        nn = np.cross(B - A, C - A)
        e = np.maximum((nn * nn).sum(1), 1e-20)
        u, v = (np.cross(C - B, Q - B) * nn).sum(1) / e, (np.cross(A - C, Q - C) * nn).sum(1) / e
        W = np.clip(np.stack([u, v, 1 - u - v], 1), 0, 1)
        W /= W.sum(1, keepdims=True)
        HN = unidad((p.HN[p.HT[f]] * W[..., None]).sum(1))
        cav = (p.cav[p.HT[f]] * W).sum(1)
        datos = (p.HD[f] * W[..., None]).sum(1) if p.HD is not None else None
        g = np.full((L // 2 + 1, L // 2 + 1), -1)         # el cielo, en uno de cada cuatro puntos; los demás, del vecino
        g[y // 2, x // 2] = np.arange(len(y))
        c = np.nonzero(g >= 0)
        ao = np.zeros((*g.shape, 1))
        ao[c[0], c[1], 0] = cielo(P[g[c]], N[g[c]], todo)      # desde la malla del juego, que es la que tapa: desde la esculpida salían puntos negros
        ao = M.muestra(M.rellenar(ao, g >= 0, 3), np.stack([(x + .5) / (2 * g.shape[1]), (y + .5) / (2 * g.shape[0])], 1))[:, 0]
        r = p.pinta(Q, HN, cav, ao, datos)
        if "alto" in r:
            e = .0015
            h0 = r["alto"](Q)
            gr = np.stack([r["alto"](Q + np.eye(3)[j] * e) - h0 for j in range(3)], 1) / e
            HN = unidad(HN - (gr - (gr * HN).sum(1, keepdims=True) * HN))
        if "alto_px" in r:                                # el relieve que viene de una foto: cuánto cambia de un punto del mapa al de al lado
            G = np.full((L, L, 4), np.nan)
            G[y, x, :3], G[y, x, 3] = Q, r["alto_px"]
            dx, dy = (np.nan_to_num((np.roll(G, -1, e) - np.roll(G, 1, e))[y, x] / 2) for e in (1, 0))
            for d in (dx, dy):
                d[np.linalg.norm(d[:, :3], axis=1) > .05] = 0
            a, b, ab = (dx[:, :3] ** 2).sum(1) + 1e-12, (dy[:, :3] ** 2).sum(1) + 1e-12, (dx[:, :3] * dy[:, :3]).sum(1)
            det = np.maximum(a * b - ab * ab, 1e-3 * a * b)
            gr = dx[:, :3] * ((b * dx[:, 3] - ab * dy[:, 3]) / det)[:, None] + dy[:, :3] * ((a * dy[:, 3] - ab * dx[:, 3]) / det)[:, None]
            gr *= np.minimum(1, 1.2 / np.maximum(np.linalg.norm(gr, axis=1), 1e-9))[:, None]
            HN = unidad(HN - (gr - (gr * HN).sum(1, keepdims=True) * HN))
        _poner_en(mapas, y, x, r, len(P), M.a_tangente(HN, N, Tg, sg), ao)
        print(f"  {p.nombre}: {len(p.HT)} esculpidos, {len(P)} puntos", flush=True)
    for l in laminas:
        x0, y0, an, al = (int(round(q * L / 1024)) for q in l.lugar)
        X, Y = np.meshgrid(np.arange(an), np.arange(al))
        r = l.dibujo((X.ravel() + .5) / an, (Y.ravel() + .5) / al)
        n = np.tile([0, 0, 1.0], (an * al, 1))
        if "alto" in r:
            gy, gx = np.gradient(np.asarray(r["alto"], float).reshape(al, an))
            n = unidad(np.stack([-gx.ravel() * an / l.mide[0], -gy.ravel() * al / l.mide[1], np.ones(an * al)], 1))
        _poner_en(mapas, Y.ravel() + y0, X.ravel() + x0, r, an * al, n, 1.0)
        if "alfa" in r:                                   # el color de lo que no se ve es el del vecino: si no, el borde sale sucio
            z = np.s_[y0:y0 + al, x0:x0 + an]
            ok = mapas["color"][z][..., 3] > .35
            mapas["color"][z] = np.concatenate([M.rellenar(mapas["color"][z][..., :3], ok, 24), mapas["color"][z][..., 3:]], 2)
    for que, vacio in (("color", (.3, .28, .25, 1)), ("normal", (.5, .5, 1)), ("orm", (1, .8, 0))):
        im = M.rellenar(mapas[que], mapas["hay"], 8)
        im[im.sum(-1) == 0] = vacio
        guardar(im, RAIZ / ".sk/unidades" / f"{nombre}_{que}.png")


def guardar(im, ruta):
    """PNG de 8 bits, siempre igual. im: fila 0 abajo."""
    import struct
    import zlib
    a = (np.clip(im, 0, 1)[::-1] * 255 + .5).astype(np.uint8)
    h, w, k = a.shape
    filas = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, -1)], 1)
    trozo = lambda n, d: struct.pack(">I", len(d)) + n + d + struct.pack(">I", zlib.crc32(n + d))
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {3: 2, 4: 6}[k], 0, 0, 0)) + trozo(b"IDAT", zlib.compress(filas.tobytes(), 1)) + trozo(b"IEND", b""))


# ---------------------------------------------------------------- matrices para los movimientos
def mover(x=0, y=0, z=0):
    m = np.eye(4)
    m[:3, 3] = x, y, z
    return m


def alrededor(p, R):
    """Girar R (3x3) alrededor del punto p."""
    m = np.eye(4)
    m[:3, :3] = R
    m[:3, 3] = np.asarray(p, float) - R @ np.asarray(p, float)
    return m


def pasa(f, *puntos):
    """Una curva suave por (f, valor), en orden; el valor puede ser un vector."""
    if f <= puntos[0][0]:
        return np.asarray(puntos[0][1], float)
    for (f0, a), (f1, b) in zip(puntos, puntos[1:]):
        if f <= f1:
            q = (f - f0) / (f1 - f0)
            return np.asarray(a, float) + (np.asarray(b, float) - np.asarray(a, float)) * q * q * (3 - 2 * q)
    return np.asarray(puntos[-1][1], float)


class Arbol:
    """Para lo que sí cuelga: {hueso: (punto, padre)}. pose({hueso: (gx, gy, gz)} o 3x3, y con va = {hueso: corrimiento}) -> las matrices que pide sacar()."""

    def __init__(s, huesos):
        s.h = huesos

    def pose(s, giros, va=None, raiz=None):
        va, r = va or {}, {}

        def de(h):
            if h not in r:
                p, padre = s.h[h][:2]
                g = giros.get(h)
                R = np.eye(3) if g is None else np.asarray(g, float) if np.ndim(g) == 2 else giro(*g)
                m = alrededor(p, R)
                if h in va:
                    m = mover(*va[h]) @ m
                r[h] = (de(padre) if padre else (np.eye(4) if raiz is None else raiz)) @ m
            return r[h]
        for h in s.h:
            de(h)
        return r


# ---------------------------------------------------------------- armarlo
TRES = '''[gd_resource type="ShaderMaterial" load_steps=5 format=3]

[ext_resource type="Shader" path="res://arte/unidades/sabios_tropa.gdshader" id="1"]
[ext_resource type="Texture2D" path="res://arte/unidades/%s_color.webp" id="2"]
[ext_resource type="Texture2D" path="res://arte/unidades/%s_normal.webp" id="3"]
[ext_resource type="Texture2D" path="res://arte/unidades/%s_orm.webp" id="4"]

[resource]
shader = ExtResource("1")
shader_parameter/propio = ExtResource("2")
shader_parameter/suyo_normal = ExtResource("3")
shader_parameter/suyo_orm = ExtResource("4")
%smetadata/sombra = "res://arte/unidades/sabios_sombra.gdshader"
metadata/paso = %s
'''


def _pesos(hueso, V):
    return hueso(V) if callable(hueso) else ([hueso], np.ones((len(V), 1)))


def _achicar_niveles(partes, laminas):
    """Cada nivel sale del anterior, sin mover el mapa ni inventar normales. Lo de fórmula ya viene hecho para cada uno; lo esculpido se reparte lo que queda."""
    veces = lambda p: 2 if p.espejo else 1 + len(p.copias)
    fijos = [sum(len(m["T"]) for l in laminas for m in l.mallas[k]) for k in range(3)]
    for p in partes:
        p.niveles_ = [dict(V=p.V, T=p.T, UV=p.UV, N=p.N)]
    for k in (1, 2):
        van = np.array([p.niveles > k for p in partes])
        hoy = np.array([len(p.niveles_[-1]["T"]) for p in partes])
        base = np.array([len(p.T) ** .85 * p.reparte for p in partes]) * van
        n_ = np.array([veces(p) for p in partes])
        pide = TOPES[k] * (.985, .985, .965)[k] - fijos[k]
        assert pide > 100, f"lo de fórmula ya se lleva {fijos[k]} triángulos de {TOPES[k]}"
        f = pide / max((base * n_).sum(), 1)
        for _ in range(30):
            n = np.minimum(np.maximum(base * f, [p.minimo * v for p, v in zip(partes, van)]), hoy) * van
            f *= pide / max((n * n_).sum(), 1)
        for p, q, v in zip(partes, n, van):
            m = p.niveles_[-1]
            p.niveles_.append(M.reducir(m, int(q)) if v else dict(m, T=m["T"][:0], UV=m["UV"][:0]))


def _juntar(partes, laminas, k):
    V, F, UV, N, C, W, n = [], [], [], [], [], [], 0
    huesos = {}

    def suma(v, t, uv, nn, hueso, cera, ao):
        nonlocal n
        if not len(t):
            return
        us, inv = np.unique(t, return_inverse=True)       # sin los vértices que nadie usa
        v, nn, ao = v[us], nn[us], np.broadcast_to(ao, len(v))[us]
        cera = np.broadcast_to(np.asarray(cera, float), (len(us), 3)) if np.ndim(cera) == 1 else np.asarray(cera, float)[us]
        hs, w = _pesos(hueso, v)
        for j, h in enumerate(hs):
            huesos.setdefault(h, []).append((n, np.asarray(w, float)[:, j]))
        V.append(v)
        F.append(inv.reshape(-1, 3) + n)
        UV.append(uv)
        N.append(nn)
        C.append(np.concatenate([ao[:, None], cera], 1))
        n += len(v)
    for p in partes:
        m = p.niveles_[k]
        suma(m["V"], m["T"], m["UV"], m["N"], p.hueso, p.cera, 1.0)
        if p.espejo:
            suma(m["V"] * (-1, 1, 1), m["T"][:, ::-1], m["UV"][:, ::-1], m["N"] * (-1, 1, 1), p.espejo, p.cera, 1.0)
        for h, g, va in p.copias:
            g = np.asarray(g, float)
            z = slice(None, None, -1 if np.linalg.det(g) < 0 else 1)      # una copia espejada se ve del otro lado
            suma(m["V"] @ g.T + va, m["T"][:, z], m["UV"][:, z], unidad(m["N"] @ g.T), h, p.cera, 1.0)
    for l in laminas:
        x0, y0, an, al = l.lugar
        for m in l.mallas[k]:
            uv = (np.clip(np.asarray(m["UV"], float), .5 / an, 1 - .5 / an) * [an, al] + [x0, y0]) / 1024
            suma(m["V"], m["T"], uv, m["N"], m["hueso"], m.get("cera", (0, 0, 0)), m["ao"])
    V, F, UV, N, C = (np.concatenate(q) for q in (V, F, UV, N, C))
    nombres = sorted(huesos)
    W = np.zeros((len(V), len(nombres)))
    for j, h in enumerate(nombres):
        for desde, w in huesos[h]:
            W[desde:desde + len(w), j] += w
    W = np.where(W >= np.sort(W, 1)[:, -min(4, W.shape[1])][:, None], W, 0)
    W = np.where(W > .004, W, 0)
    return dict(V=V, T=F, UV=UV, N=N, C=C, W=W / np.maximum(W.sum(1, keepdims=True), 1e-9), nombres=nombres)


def sacar(nombre, partes, laminas, huesos, movimientos, paso, cuadro=(0, 0, 1024), material=None):
    """huesos = {nombre: punto donde gira} o {nombre: (punto, padre)}. paso = casilleros que avanza en una vuelta de «caminar». cuadro = (x, y, lado) del mapa para lo esculpido.
    material = lo que cambia del sombreador."""
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    for l in laminas:
        l.mallas = [l.hacer(k) for k in range(3)]
        l.de_cerca = l.mallas[0]
        for m in (m for ms in l.mallas for m in ms):
            m["V"], m["T"], m["UV"] = np.asarray(m["V"], float), np.asarray(m["T"], int), np.asarray(m["UV"], float)
            if "N" not in m:
                m["N"] = M.normales(m["V"], m["T"])
    for p in partes:
        p.V, p.T = _achicar(p.CV, p.CT, p.tris, p.cuida)
        if p.mitad:
            p.V[np.abs(p.V[:, 0]) < 1e-4, 0] = 0
            p.V, p.T = _sin_tapa(p.V, p.T)
        p.N = _canto(p.V, M.normales(p.V, p.T)) if p.mitad else M.normales(p.V, p.T)
    _abrir(partes, cuadro)
    _achicar_niveles(partes, laminas)
    print("  de cerca y de juego:", ", ".join(f"{p.nombre} {len(p.T)}/{len(p.niveles_[1]['T'])}" for p in partes) + "; " + ", ".join(f"{l.nombre} {sum(len(m['T']) for m in l.mallas[0])}/{sum(len(m['T']) for m in l.mallas[1])}" for l in laminas), flush=True)
    todo = _arbol([q for p in partes if p.tapa for q in _puestas(p, p.niveles_[0])] + [(m["V"], m["T"]) for l in laminas for m in l.de_cerca if m.get("tapa", True)])
    for l in laminas:                                     # lo de fórmula lleva la oclusión en el vértice: el mismo dibujo se usa muchas veces
        for m in (m for ms in l.mallas for m in ms):
            if "ao" not in m:
                m["ao"] = np.clip(cielo(m["V"], m["N"], todo, .3, 16) * 1.1, 0, 1)
    _hornear(nombre, partes, laminas)
    puntos = {LUZ: np.zeros(3), **{h: np.asarray(p[0] if isinstance(p[0], (tuple, list, np.ndarray)) else p, float) for h, p in huesos.items()}}
    # ------------ el modelo se guarda en la pose del primer cuadro de «quieto»
    f0 = movimientos["quieto-loop"][1](0.0, 0.0)
    de0 = {h: np.asarray(f0.get(h, np.eye(4)), float) for h in puntos}
    de0[LUZ] = np.eye(4)
    esq = _esqueleto({h: de0[h][:3, :3] @ p + de0[h][:3, 3] for h, p in puntos.items()})
    for k, nivel in enumerate(NIVELES):
        m = _juntar(partes, laminas, k)
        D = np.stack([de0[h] for h in m["nombres"]])
        G = np.einsum("vh,hij->vij", m["W"], D)
        m["V"] = np.einsum("vij,vj->vi", G[:, :3, :3], m["V"]) + G[:, :3, 3]
        m["N"] = unidad(np.einsum("vij,vj->vi", G[:, :3, :3], m["N"]))
        _objeto(m, nivel, esq)
        n = len(m["T"])
        print(f"  {nivel}: {n} triángulos de {TOPES[k]}{'   OJO: se pasa' if n > TOPES[k] else ''}; {np.ptp(m['V'], 0).round(2)} de ancho, largo y alto, de z {m['V'][:, 2].min():.2f} a {m['V'][:, 2].max():.2f}", flush=True)
    _mover(esq, movimientos, puntos, de0)
    SALIDA.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(SALIDA / f"{nombre}.glb"), export_format="GLB", export_yup=True, export_apply=False, export_normals=True, export_tangents=False,
                              export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_materials="EXPORT", export_image_format="NONE",
                              export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True, export_optimize_animation_size=True,
                              export_def_bones=False, export_all_influences=False, export_morph=False, export_extras=False)
    (SALIDA / f"{nombre}.tres").write_text(TRES % (nombre, nombre, nombre, "".join(f"shader_parameter/{k} = {v}\n" for k, v in (material or {}).items()), f"{paso:g}"))
    print(f"{nombre}: {len(puntos)} huesos, paso {paso:g}", flush=True)


def _esqueleto(cabezas):
    dat = bpy.data.armatures.new("esqueleto")
    ob = bpy.data.objects.new("esqueleto", dat)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    for n, p in cabezas.items():
        eb = dat.edit_bones.new(n)
        eb.head, eb.tail, eb.roll = Vector(p), Vector(p) + Vector((0, .05, 0)), 0
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in ob.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return ob


def _mover(esq, movimientos, puntos, de0):
    bpy.context.scene.render.fps = FPS
    esq.animation_data_create()
    menos = {h: np.linalg.inv(m) for h, m in de0.items()}
    base = {h: de0[h][:3, :3] @ p + de0[h][:3, 3] for h, p in puntos.items()}
    for nombre, (dura, f) in movimientos.items():
        n = round(dura * FPS)
        assert abs(n / FPS - dura) < 1e-6, f"{nombre}: {dura} s no son cuadros enteros de un treintavo"
        poses = [f(i / n, i / FPS) for i in range(n + 1)]
        act = bpy.data.actions.new(nombre)
        act.use_fake_user = True
        for h in puntos:
            q, l, antes = np.zeros((n + 1, 4)), np.zeros((n + 1, 3)), None
            for i, p in enumerate(poses):
                assert not set(p) - set(puntos), f"{nombre}: no hay ningún hueso {set(p) - set(puntos)}"
                D = np.asarray(p.get(h, np.eye(4)), float) @ menos[h]
                g = Matrix(D[:3, :3].tolist()).to_quaternion()
                if antes and antes.dot(g) < 0:
                    g = -g
                antes = g
                q[i], l[i] = g, D[:3, :3] @ base[h] + D[:3, 3] - base[h]
            if nombre.endswith("-loop"):
                assert abs(q[0] @ q[-1]) > .9999 and np.abs(l[0] - l[-1]).max() < .004, f"{nombre}: {h} no termina donde empezó"
            for ruta, v in (("rotation_quaternion", q), ("location", l)):
                for c in range(v.shape[1]):
                    fc = act.fcurves.new(f'pose.bones["{h}"].{ruta}', index=c, action_group=h)
                    fc.keyframe_points.add(len(v))
                    fc.keyframe_points.foreach_set("co", np.stack([np.arange(len(v)), v[:, c]], 1).ravel())
                    fc.keyframe_points.foreach_set("interpolation", [1] * len(v))
                    fc.update()
        esq.animation_data.action = act
    esq.animation_data.action = None


def _objeto(m, nivel, esq):
    V, F = m["V"], m["T"]
    me = bpy.data.meshes.new(nivel)
    me.from_pydata(V.tolist(), [], F.tolist())
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", m["UV"].astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    me.normals_split_custom_set_from_vertices(m["N"].tolist())
    c = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
    c.data.foreach_set("color", np.clip(m["C"], 0, 1).astype(np.float32).ravel())
    me.color_attributes.active_color = c
    me.materials.append(bpy.data.materials.get("sabio") or bpy.data.materials.new("sabio"))
    ob = bpy.data.objects.new(nivel, me)
    bpy.context.collection.objects.link(ob)
    for h in esq.data.bones.keys():
        ob.vertex_groups.new(name=h)
    for j, h in enumerate(m["nombres"]):
        w = np.round(m["W"][:, j], 3)
        for x in np.unique(w[w > .004]):
            ob.vertex_groups[h].add(np.nonzero(w == x)[0].tolist(), float(x), "REPLACE")
    ob.parent = esq
    ob.modifiers.new("esqueleto", "ARMATURE").object = esq


# ---------------------------------------------------------------- formas por fórmula
def grilla(P, cierra=False):
    """P (n, k, 3): una superficie de n filas por k columnas. Devuelve (V, T, UV) con u a lo largo de las filas y v a lo ancho."""
    n, k = P.shape[:2]
    i = np.arange(n * k).reshape(n, k)
    a, b, c, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
    T = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    uv = np.stack(np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, k), indexing="ij"), -1).reshape(-1, 2)
    V = P.reshape(-1, 3)
    ok = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1) > 1e-10
    return V, T[ok], uv[T[ok]]


def cinta(eje, afuera, ancho, columnas=1, comba=0.0, u=(0, 1), v=(0, 1)):
    """Una lámina que sigue el eje (n, 3), con la cara para afuera (n, 3) y ese ancho en cada punto; comba = cuánto se levanta el medio, en anchos."""
    eje = np.asarray(eje, float)
    t = unidad(np.gradient(eje, axis=0))
    f = np.broadcast_to(np.asarray(afuera, float), eje.shape)
    f = unidad(f - t * (f * t).sum(1, keepdims=True))
    s = np.cross(t, f)
    a = np.broadcast_to(np.asarray(ancho, float), len(eje))[:, None]
    q = np.linspace(-.5, .5, columnas + 1)
    P = np.stack([eje + s * a * x + f * a * comba * (1 - 4 * x * x) for x in q], 1)
    V, T, UV = grilla(P)
    n = np.repeat(f, columnas + 1, 0) + np.repeat(s, columnas + 1, 0) * np.tile(q, len(eje))[:, None] * 1.2
    return dict(V=V, T=T, UV=UV * [u[1] - u[0], v[1] - v[0]] + [u[0], v[0]], N=unidad(n))


def gira_a(a, b, cuanto=1.0):
    """El giro más corto que lleva la dirección a hasta la b (3x3); cuanto = qué parte."""
    q = Vector(unidad(np.asarray(a, float))).rotation_difference(Vector(unidad(np.asarray(b, float))))
    from mathutils import Quaternion
    return np.array(Quaternion().slerp(q, cuanto).to_matrix())


def pluma(p, va, cara, largo, ancho, hueso, tramos=3, columnas=2, comba=.10, cae=.12, cera=(.85, .12, 0), u=(0, 1), v=(0, 1), **k):
    """Una pluma que nace en p y va para ese lado, con esa cara; comba = cuánto se ahueca a lo ancho; cae = cuánto se arquea la punta para el lado de atrás."""
    va, cara = unidad(np.asarray(va, float)), np.asarray(cara, float)
    q = np.linspace(0, 1, tramos + 1)[:, None]
    m = cinta(np.asarray(p, float) + va * largo * q - unidad(cara) * largo * cae * q ** 2, cara, ancho, columnas, comba, u, v)
    fl = np.repeat(q[:, 0], columnas + 1)
    return dict(m, hueso=hueso, cera=np.stack([cera[0] + 0 * fl, cera[1] * fl, cera[2] + 0 * fl], 1), **k)


def dibujo_pluma(punta=.86, barbas=70.0, abre=((.62, .25), (.40, -.30)), clara=(.93, .93, .96), oscura=(.52, .54, .60), sem=1, redonda=1.0):
    """El dibujo de una pluma: cañón, barbas inclinadas, uno o dos tajos donde se abrió, y la punta redonda. u a lo largo, v a lo ancho."""
    def d(u, v):
        y = (v - .5) * 2
        an = np.where(u < .10, .16 + .84 * paso_suave(.02, .10, u), 1.0) * np.where(u > punta, np.sqrt(np.clip(1 - ((u - punta) / (1.0 - punta) * .985) ** 2, 0, 1)) ** redonda, 1.0)
        an = an * np.where(y > 0, .97, .80) * (1 - .10 * u)
        f = u * barbas - np.abs(y) * 5.0
        barba = .5 + .5 * np.sin(f * 2 * math.pi)
        corte = np.zeros(len(u))
        for a, b in abre:
            corte = np.maximum(corte, np.clip(1 - np.abs(u - a - np.abs(y) * .10) / .013, 0, 1) * (np.sign(b) == np.sign(y)) * (np.abs(y) > abs(b)))
        borde = np.abs(y) / np.maximum(an, 1e-3) + .035 * ruido(np.stack([u * 40, y * 2, 0 * u], 1), 1.0, sem)
        alfa = np.clip((1 - borde) * 14, 0, 1) * (1 - corte)
        canon = np.exp(-(y / (.070 - .045 * u)) ** 2)
        c = mezcla(np.broadcast_to(np.asarray(clara, float), (len(u), 3)), oscura, np.clip(.50 * paso_suave(.35, .0, u) + .30 * np.abs(y) ** 2 + .16 * ruido(np.stack([u * 5, y * 1.2, 0 * u], 1), 1.0, sem + 3), 0, 1))
        c = c * (.94 + .06 * barba)[:, None]
        c = mezcla(c, [.97, .94, .86], .75 * canon)
        return dict(color=c, alfa=np.maximum(alfa, (canon > .5) * (u < punta)), alto=.012 * canon + .0016 * barba * (1 - canon) + .010 * (1 - np.clip(np.abs(y), 0, 1) ** 2), rug=.62 - .15 * canon)
    return d
