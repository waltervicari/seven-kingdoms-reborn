"""El taller de los dioses que vuelan (dragon.py, thor.py, fenix.py): se esculpen, no se arman con piezas. Un cuerpo son caños y bolas que se funden en una sola
superficie (remallado de Blender); de ahí salen la malla del juego, sus tres niveles y, punto por punto de su propio mapa, la piel: escamas, arrugas, plumas.

    import cielo as C

    torso = C.Cadena("torso", [(x, y, z, medio ancho, medio alto), ...], [(0, "cadera"), (.5, "pecho")])     # el eje de un miembro, y qué hueso manda desde dónde
    e = C.Escultura("dragon")
    e.cuerpo("cuerpo", [torso, cuello, ...], extra=[C.bola(...)], grano=.009, tris=8000, pintar=piel)        # se funden
    e.parte("cuerno", V, T, pesos={"cabeza": 1}, tris=300, pintar=asta)                                      # suelto: se deja como viene
    e.sacar(HUESOS, MOVIMIENTOS, paso=1.2)

pintar(q) recibe los puntos (q.P, q.N, q.t y q.a: por dónde va del miembro y a qué ángulo, 0 arriba; q.cual: en qué miembro; q.uv) y devuelve C.Piel(color, alto, ...).
El alto, en casilleros, se vuelve relieve. Ejes: X a su izquierda, Y para atrás, Z arriba. Es el mismo esqueleto y los mismos movimientos de taller_unidad.py.

Deja NOMBRE.glb con las mallas cerca, juego y lejos, y cuatro mapas: color (alfa = tela del reino, como los atlas), normal, orm, y propio (rojo, lo que brilla solo; verde, lo
que deja pasar la luz; azul, el recorte de las plumas). Los lee dios.gdshaderinc. Todo sale de números con semilla: rehacerlo da lo mismo. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import importlib.util
import math
import os
import types

import taller_unidad as T

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import lienzo

_spec = importlib.util.spec_from_file_location("malla_personas", T.RAIZ / "arte/personas/malla.py")
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)                          # la de las personas: normales, reducir(), raster()... (arte/normandos tiene otra malla.py)

BORRADOR = bool(os.environ.get("BORRADOR"))
LADO = 1024
TOPES = (40000, 10000, 2500)
A = np.array
unidad = M.unidad


# ---------------------------------------------------------------- cuentas
def suave(a, b, x):
    x = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def mez(a, b, k):
    k = np.asarray(k, float)
    a, b = np.asarray(a, float), np.asarray(b, float)
    if k.ndim and 3 in (a.shape[-1:] + b.shape[-1:]) and k.shape[-1] != 3:      # colores
        k = k[..., None]
    return a + (b - a) * k


def rgb(*c):
    """De 0 a 255, como se ve."""
    return A(c, float) / 255


def _azar3(i, sem):
    """Tres números de 0 a 1 por cada casillero entero (n, 3)."""
    i = i.astype(np.int64)
    h = (i[..., 0] * 73856093 ^ i[..., 1] * 19349663 ^ i[..., 2] * 83492791 ^ (sem * 2654435761 & 0x7FFFFFFF)) & 0x7FFFFFFF
    r = []
    for k in (1103515245, 1664525, 22695477):
        h = (h * k + 12345) & 0x7FFFFFFF
        h ^= h >> 13
        r.append((h & 0xFFFFF) / 0xFFFFF)
    return np.stack(r, -1)


def ruido(P, esc, sem=0, oct=1):
    """Ruido suave en el espacio, de -1 a 1. esc = lo que mide una mancha, en casilleros."""
    P = np.atleast_2d(P)
    tot, amp, suma = 0, 1.0, 0
    for o in range(oct):
        q = P / esc * 2 ** o + 100.37
        i = np.floor(q)
        f = q - i
        f = f * f * (3 - 2 * f)
        r = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = np.abs(1 - dx - f[:, 0]) * np.abs(1 - dy - f[:, 1]) * np.abs(1 - dz - f[:, 2])
                    r = r + w * _azar3(i + [dx, dy, dz], sem + o)[..., 0]
        tot, suma, amp = tot + (r * 2 - 1) * amp, suma + amp, amp * .5
    return tot / suma


def celdas(P, esc, sem=0, desorden=.85):
    """Cuero de lagarto: a qué distancia está el borde de su escama (0 en la grieta, hasta 1 en el medio) y un número de 0 a 1 que es suyo."""
    r0, r1 = [], []
    for s in range(0, len(P), 60000):
        q = P[s:s + 60000] / esc + 50.13
        i = np.floor(q)
        d1, d2, de = np.full(len(q), 9.0), np.full(len(q), 9.0), np.zeros(len(q))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    j = i + [dx, dy, dz]
                    a = _azar3(j, sem)
                    d = np.linalg.norm(j + .5 + (a - .5) * desorden - q, axis=1)
                    k = d < d1
                    d2 = np.where(k, d1, np.minimum(d2, d))
                    de = np.where(k, a[:, 2] * .73 + a[:, 0] * .27, de)
                    d1 = np.where(k, d, d1)
        r0.append(np.clip((d2 - d1) * 1.6, 0, 1))
        r1.append(de)
    return np.concatenate(r0), np.concatenate(r1)


def curva(q, n):
    """Catmull-Rom por esos puntos (de cualquier cantidad de números), en n lugares parejos en el parámetro."""
    q = A(q, float)
    x = np.linspace(0, len(q) - 1, n)
    i = np.minimum(x.astype(int), len(q) - 2)
    f = (x - i)[:, None]
    a, b, c, d = q[np.maximum(i - 1, 0)], q[i], q[i + 1], q[np.minimum(i + 2, len(q) - 1)]
    return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)


# ---------------------------------------------------------------- formas: (V, T) cerradas
def _marco(C, arriba):
    t = unidad(np.gradient(C, axis=0))
    l = np.cross(np.broadcast_to(A(arriba, float), t.shape), t)
    malos = np.linalg.norm(l, axis=1) < .05
    if malos.any():
        l[malos] = np.cross(np.broadcast_to(A((0, 1, .01)), t.shape), t)[malos]
    l = unidad(l)
    for k in range(1, len(l)):                        # que no pegue media vuelta
        if l[k] @ l[k - 1] < 0:
            l[k] = -l[k]
    return t, l, np.cross(t, l)


def cano(pts, n=24, lados=14, arriba=(0, 0, 1), cuadrado=2.0, forma=None):
    """Un caño cerrado: pts = (x, y, z, medio ancho, medio alto). forma(t, ángulo) = por cuánto se multiplica el radio."""
    q = curva(pts, n)
    C, w, h = q[:, :3], np.maximum(q[:, 3], 1e-4), np.maximum(q[:, 4], 1e-4)
    _, l, u = _marco(C, arriba)
    g = np.linspace(0, 2 * math.pi, lados, endpoint=False)
    s, k = np.sin(g), np.cos(g)
    e = 2 / cuadrado
    s, k = np.sign(s) * np.abs(s) ** e, np.sign(k) * np.abs(k) ** e
    f = np.ones((n, lados)) if forma is None else A([[forma(i / (n - 1), math.degrees(x)) for x in g] for i in range(n)])
    V = C[:, None] + l[:, None] * (w[:, None] * s * f)[..., None] + u[:, None] * (h[:, None] * k * f)[..., None]
    V = np.concatenate([V.reshape(-1, 3), C[:1], C[-1:]])
    t = []
    for i in range(n - 1):
        for j in range(lados):
            a, b, c, d = i * lados + j, i * lados + (j + 1) % lados, (i + 1) * lados + (j + 1) % lados, (i + 1) * lados + j
            t += [(a, c, b), (a, d, c)]
    for j in range(lados):
        t += [(n * lados, j, (j + 1) % lados), (n * lados + 1, (n - 1) * lados + (j + 1) % lados, (n - 1) * lados + j)]
    return _afuera(V, A(t))


def bola(c, r, giro=(0, 0, 0), n=12):
    """Una bola estirada: r = (x, y, z), giro en grados."""
    from mathutils import Euler
    pts = [(0, 0, math.cos(math.pi * i / n), max(math.sin(math.pi * i / n), 1e-3), max(math.sin(math.pi * i / n), 1e-3)) for i in range(n + 1)]
    V, t = cano(pts, n + 1, 2 * n, arriba=(0, 1, 0))
    R = np.array(Euler([math.radians(g) for g in giro]).to_matrix())
    return _afuera((V * A(np.broadcast_to(r, 3), float)) @ R.T + A(c, float), t)


def _afuera(V, t):
    v = np.einsum("ij,ij->i", V[t[:, 0]], np.cross(V[t[:, 1]], V[t[:, 2]])).sum()
    return V, (t if v > 0 else t[:, ::-1])


def espejo(f):
    """Una forma (o una lista), con la del otro lado."""
    if isinstance(f, list):
        return f + [espejo(x)[1] for x in f]
    V, t = f
    return [f, (V * [-1, 1, 1], t[:, ::-1])]


def grilla(P):
    """Una lámina de (n, m, 3) puntos: V, T y sus UV de 0 a 1."""
    n, m = P.shape[:2]
    i = np.arange(n * m).reshape(n, m)
    a, b, c, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel()
    uv = np.stack(np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m), indexing="ij"), -1).reshape(-1, 2)
    return P.reshape(-1, 3), np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)]), uv


def lateral(n, lados):
    """Las UV de un caño hecho con cano(n, lados): u de la raíz a la punta, v alrededor."""
    i = np.arange(n * lados)
    return np.concatenate([np.stack([(i // lados) / (n - 1), (i % lados) / lados], 1), [[0, 0], [1, 0]]])


def _esquinas(uv, t):
    """De una por vértice a una por esquina, sin que la última vuelta de un caño cruce todo el dibujo."""
    r = uv[t].copy()
    v = r[..., 1]
    n = len(uv)
    if n > 2 and (uv[-2:] == [[0, 0], [1, 0]]).all():        # un caño: las dos puntas
        tapa = t >= n - 2
        v[(~tapa) & (np.where(tapa, -9, v).max(1, keepdims=True) - v > .5)] += 1
        otras = np.where(tapa, 0, v).sum(1) / np.maximum((~tapa).sum(1), 1)
        v[tapa] = np.broadcast_to(otras[:, None], v.shape)[tapa]
        r[..., 0] = np.where(tapa & (r[..., 0] < .5), -.02, r[..., 0])
    return r


def juntar(fs):
    V, t, n = [], [], 0
    for v, k in fs:
        V.append(v)
        t.append(k + n)
        n += len(v)
    return np.concatenate(V), np.concatenate(t)


# ---------------------------------------------------------------- los miembros
class Cadena:
    """El eje de un miembro. huesos = [(desde qué parte, cuál), ...]; blando = cuánto dura el paso de uno a otro."""

    def __init__(s, nombre, pts, huesos, blando=.10, n=36, lados=20, cuadrado=2.0, arriba=(0, 0, 1), forma=None):
        s.nombre, s.pts, s.huesos, s.blando = nombre, pts, huesos, blando
        s.eje = curva(pts, 80)
        s.t, s.l, s.u = _marco(s.eje[:, :3], arriba)
        s.malla = cano(pts, n, lados, arriba, cuadrado, forma)

    def espejo(s):
        r = object.__new__(Cadena)
        r.__dict__.update(s.__dict__)
        otro = lambda h: h[:-2] + ("_d" if h.endswith("_i") else "_i") if h[-2:] in ("_i", "_d") else h
        r.nombre, r.huesos = otro(s.nombre), [(t, otro(h)) for t, h in s.huesos]
        k = [-1, 1, 1]
        r.eje = s.eje * [-1, 1, 1, 1, 1]
        r.t, r.l, r.u = s.t * k, s.l * k, s.u * k
        r.malla = (s.malla[0] * k, s.malla[1][:, ::-1])
        return r

    def donde(s, P):
        """Por cada punto: a cuántos radios está del eje, por dónde va (0 a 1) y a qué ángulo (0 arriba, 90 su lado izquierdo, 180 abajo)."""
        dn, tt, an = [], [], []
        E, r = s.eje[:, :3], np.maximum(s.eje[:, 3:], .012)
        for i in range(0, len(P), 40000):
            p = P[i:i + 40000]
            d = ((p[:, None] - E[None]) ** 2).sum(-1)
            # en radios: si no, una pata gorda le gana a la fina que le nace al lado
            k = (d / (r.mean(1) ** 2)[None]).argmin(1)
            v = p - E[k]
            x, z, y = (v * s.l[k]).sum(1) / r[k, 0], (v * s.u[k]).sum(1) / r[k, 1], (v * s.t[k]).sum(1)
            largo = np.linalg.norm(E[np.minimum(k + 1, 79)] - E[np.maximum(k - 1, 0)], axis=1) / np.maximum(np.minimum(k + 1, 79) - np.maximum(k - 1, 0), 1)
            pasa = np.maximum(np.abs(y) - largo, 0) / r[k].mean(1)      # lo que queda adelante o atrás de ese tramo, o más allá de la punta
            dn.append(np.sqrt(x * x + z * z + pasa ** 2))
            tt.append(np.clip((k + np.clip(y / np.maximum(largo, 1e-6), -.5, .5)) / 79, 0, 1))
            an.append(np.degrees(np.arctan2(x, z)))
        return np.concatenate(dn), np.concatenate(tt), np.concatenate(an)

    def pesos(s, t):
        r = {}
        for i, (t0, h) in enumerate(s.huesos):
            w = np.ones(len(t)) if i == 0 else suave(t0 - s.blando, t0 + s.blando, t)
            if i + 1 < len(s.huesos):
                t1 = s.huesos[i + 1][0]
                w = w - np.minimum(suave(t1 - s.blando, t1 + s.blando, t), w)
            r[h] = r.get(h, 0) + w
        return r


class Piel(types.SimpleNamespace):
    """Lo que devuelve pintar: color (n, 3) de 0 a 1 como se ve; alto (n) en casilleros; rug, metal, reino, brilla, pasa (la luz) y recorte, de 0 a 1."""

    def __init__(s, color, alto=0.0, rug=.7, metal=0.0, reino=0.0, brilla=0.0, pasa=0.0, recorte=1.0):
        super().__init__(color=color, alto=alto, rug=rug, metal=metal, reino=reino, brilla=brilla, pasa=pasa, recorte=recorte)


# ---------------------------------------------------------------- de Blender a numpy y al revés
def _objeto(nombre, V, t):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(V.tolist(), [], t.tolist())
    ob = bpy.data.objects.new(nombre, me)
    bpy.context.collection.objects.link(ob)
    return ob


def _leer(ob):
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = e.to_mesh()
    me.calc_loop_triangles()
    V, t = np.empty(len(me.vertices) * 3), np.empty(len(me.loop_triangles) * 3, np.int32)
    me.vertices.foreach_get("co", V)
    me.loop_triangles.foreach_get("vertices", t)
    e.to_mesh_clear()
    return V.reshape(-1, 3), t.reshape(-1, 3).astype(int)


def fundir(formas, grano, alisa=4):
    """Todas las formas en una sola superficie."""
    ob = _objeto("fundir", *juntar(formas))
    r = ob.modifiers.new("r", "REMESH")
    r.mode, r.voxel_size, r.adaptivity = "VOXEL", grano, 0
    if alisa:
        a = ob.modifiers.new("a", "SMOOTH")
        a.factor, a.iterations = .5, alisa
    V, t = _leer(ob)
    bpy.data.objects.remove(ob)
    # sólo el pedazo grande: el remallado deja burbujas adentro
    rot = np.arange(len(V))
    while True:
        m = np.minimum.reduce(rot[t], axis=1)
        nuevo = rot.copy()
        np.minimum.at(nuevo, t.ravel(), np.repeat(m, 3))
        nuevo = nuevo[nuevo]
        if (nuevo == rot).all():
            break
        rot = nuevo
    q, c = np.unique(rot[t[:, 0]], return_counts=True)
    k = np.isin(rot[t[:, 0]], q[c > c.max() * .3])
    us, inv = np.unique(t[k], return_inverse=True)
    return V[us], inv.reshape(-1, 3)


def achicar(V, t, tris):
    if len(t) <= tris:
        return V, t
    ob = _objeto("achicar", V, t)
    d = ob.modifiers.new("d", "DECIMATE")
    d.ratio, d.use_collapse_triangulate = tris / len(t), True
    r = _leer(ob)
    bpy.data.objects.remove(ob)
    return r


# ---------------------------------------------------------------- la escultura
class Escultura:
    def __init__(s, nombre, sem=1):
        s.nombre, s.sem, s.partes = nombre, sem, []
        T.malla.limpiar()

    def cuerpo(s, nombre, cadenas, extra=(), grano=.009, tris=6000, pintar=None, alisa=4, talla=None, denso=1.0, filo=5.0, cuida=None):
        """Se funde todo. talla(q) = cuánto sale o entra cada punto de la malla grande. filo = qué tan de golpe se pasa de los pesos de un miembro a los de otro."""
        V, t = fundir([c.malla for c in cadenas] + list(extra), grano * (1.5 if BORRADOR else 1), alisa)
        if talla:
            N = M.normales(V, t)
            q = s._puntos(cadenas, V, N, filo)
            V = V + N * talla(q)[:, None]
        v, k = achicar(V, t, tris)
        s.partes.append(types.SimpleNamespace(nombre=nombre, grande=(V, t), V=v, T=k, uv=None, cadenas=cadenas, filo=filo, pesos=None, pintar=pintar, denso=denso, hoja=None, cuida=cuida, sombra=True, hasta=2))
        print(f"  {nombre}: {len(t)} triángulos esculpidos, {len(k)} en el juego", flush=True)

    def parte(s, nombre, V, t, pesos, pintar, uv=None, cadenas=None, denso=1.0, hoja=None, cuida=None, sombra=True, tris=None, filo=5.0, hasta=2):
        """Como viene. pesos = {hueso: número o (n)}, o None con cadenas. uv = las suyas (0 a 1): las recibe pintar en q.uv. hoja = (nombre, ancho, alto): varias partes que
        comparten el mismo pedazo de mapa, en las UV que traen. hasta = en qué niveles está: 0, sólo de cerca; 1, también a la cámara de juego; 2, siempre."""
        G = (V, t)
        if tris and len(t) > tris:
            V, t = achicar(V, t, tris)
        if uv is not None and np.ndim(uv) == 2:
            uv = _esquinas(uv, t)
        s.partes.append(types.SimpleNamespace(nombre=nombre, grande=G, V=V, T=t, uv=uv, cadenas=cadenas, filo=filo, pesos=pesos, pintar=pintar, denso=denso, hoja=hoja, cuida=cuida, sombra=sombra, hasta=hasta))

    @staticmethod
    def _puntos(cadenas, P, N, filo, uv=None):
        q = types.SimpleNamespace(P=P, N=N, uv=uv, t=np.zeros(len(P)), a=np.zeros(len(P)), cual=np.zeros(len(P), int), dn=None, W={}, de={})
        if cadenas:
            D = [c.donde(P) for c in cadenas]
            dn = np.stack([d[0] for d in D], 1)
            q.cual = dn.argmin(1)
            i = np.arange(len(P))
            q.t, q.a = np.stack([d[1] for d in D], 1)[i, q.cual], np.stack([d[2] for d in D], 1)[i, q.cual]
            k = np.exp(-filo * (dn - dn.min(1, keepdims=True)))
            k[k < .03] = 0
            k /= k.sum(1, keepdims=True)
            q.dn, q.de = dn, {c.nombre: k[:, j] for j, c in enumerate(cadenas)}
            q.donde = {c.nombre: (D[j][1], D[j][2]) for j, c in enumerate(cadenas)}
            for j, c in enumerate(cadenas):
                for h, w in c.pesos(D[j][1]).items():
                    q.W[h] = q.W.get(h, 0) + w * k[:, j]
        return q

    # ------------ las UV: cada parte por su lado, a la misma escala por su «denso», y acomodadas juntas
    def _desplegar(s, m, de):
        hojas = {}
        for p in s.partes:
            if p.hoja:
                hojas.setdefault(p.hoja[0], p.hoja)
        alto = 0.0
        s.lugar, x, fila = {}, 0.0, 0.0
        for n, w, h in hojas.values():               # abajo, en renglones
            if x + w > 1.0001:
                x, alto, fila = 0.0, alto + fila, 0.0
            s.lugar[n] = (x, alto, w, h)
            x, fila = x + w, max(fila, h)
        alto += fila
        ob = _objeto("uv", m["V"], m["T"])
        me = ob.data
        me.uv_layers.new(name="UVMap")
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        sueltas = np.array([s.partes[i].hoja is None for i in de])
        UV = np.zeros((len(m["T"]), 3, 2))
        if sueltas.any():
            s.grupo_uv = 1000 * (de + 1)
            fundidas = np.array([s.partes[i].hoja is None and s.partes[i].uv is None for i in de])
            if fundidas.any():
                s._costuras(me, m, de)
                me.polygons.foreach_set("select", fundidas)
                bpy.ops.object.mode_set(mode="EDIT")
                bpy.ops.mesh.select_mode(type="FACE")
                bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0)
                bpy.ops.object.mode_set(mode="OBJECT")
            uv = np.empty(len(me.loops) * 2)
            me.uv_layers[0].data.foreach_get("uv", uv)
            uv = uv.reshape(-1, 3, 2)
            P = m["V"][m["T"]]
            area3 = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2
            for i, p in enumerate(s.partes):             # todas a la misma escala, por su «denso»
                c = de == i
                if p.hoja:
                    uv[c] = 0
                    continue
                if hasattr(p, "islas"):                    # las suyas, ya desplegadas
                    uv[c] = p.uv
                    s.grupo_uv = getattr(s, "grupo_uv", 1000 * (de + 1))
                    s.grupo_uv[c] = 1000 * (i + 1) + p.islas
                elif p.uv is not None:                   # u y v miden lo que miden en el espacio
                    q, e = p.uv, P[c]
                    for eje in (0, 1):
                        d = np.abs(q[:, [1, 2, 0]] - q)
                        k = d[..., eje] > 3 * d[..., 1 - eje]
                        l = np.linalg.norm(e[:, [1, 2, 0]] - e, axis=-1)
                        q = q.copy()
                        q[..., eje] *= (l[k].sum() / max(d[..., eje][k].sum(), 1e-9)) if k.any() else 1
                    uv[c] = q
            q = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
            a2 = np.abs(q[0][:, 0] * q[1][:, 1] - q[0][:, 1] * q[1][:, 0]) / 2
            for g in np.unique(s.grupo_uv):              # el desplegado le da a cada isla su tamaño: se emparejan
                c = s.grupo_uv == g
                if a2[c].sum() > 0:
                    uv[c] *= math.sqrt(area3[c].sum() / a2[c].sum()) * np.median([s.partes[i].denso for i in de[c]]) * (float(np.median(s.partes[de[c][0]].densos[s.partes[de[c][0]].islas == g % 1000])) if hasattr(s.partes[de[c][0]], "densos") else 1)
            uv *= .2                                     # que entre holgado antes de acomodar
            me.uv_layers[0].data.foreach_set("uv", uv.astype(np.float32).ravel())
            me.polygons.foreach_set("select", sueltas)
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.uv.select_all(action="SELECT")
            bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=.0025, shape_method="CONCAVE" if not BORRADOR else "AABB")
            bpy.ops.object.mode_set(mode="OBJECT")
            uv = np.empty(len(me.loops) * 2)
            me.uv_layers[0].data.foreach_get("uv", uv)
            UV = uv.reshape(-1, 3, 2).copy()
            piso = UV[sueltas].reshape(-1, 2).min(0)
            tope = UV[sueltas].reshape(-1, 2).max(0) - piso
            UV = (UV - piso + .0015) / (tope + .003) * [1, 1 - alto] + [0, alto]
        for i, p in enumerate(s.partes):
            if p.hoja:
                x, y, w, h = s.lugar[p.hoja[0]]
                UV[de == i] = p.uv * [w, h] + [x, y]
        bpy.data.objects.remove(ob)
        return UV

    def _costuras(s, me, m, de):
        """Cada miembro se abre por debajo y se corta donde nace del otro: queda una piel por miembro, casi sin estirar."""
        s.grupo_uv = np.array([1000 * (i + 1) for i in de])
        corte = set()
        for i, p in enumerate(s.partes):
            if p.uv is not None or p.hoja:
                continue
            c = np.nonzero(de == i)[0]
            tri = m["T"][c]
            if not p.cadenas:
                continue
            q = s._puntos(p.cadenas, m["V"][tri].mean(1), None, p.filo)
            lados = {}
            for k, t in enumerate(tri.tolist()):
                for a, b in ((0, 1), (1, 2), (2, 0)):
                    lados.setdefault((min(t[a], t[b]), max(t[a], t[b])), []).append(k)
            pares = np.array([v for v in lados.values() if len(v) == 2])
            cual = q.cual.copy()
            for _ in range(14):                              # sin pedacitos sueltos: gana la mayoría de sus vecinas
                votos = np.zeros((len(cual), len(p.cadenas)))
                votos[np.arange(len(cual)), cual] += 1.1
                np.add.at(votos, (pares[:, 0], cual[pares[:, 1]]), 1)
                np.add.at(votos, (pares[:, 1], cual[pares[:, 0]]), 1)
                cual = votos.argmax(1)
            for _ in range(6):                               # y los pedazos chicos que quedan, a la vecina con más borde en común
                junto = pares[cual[pares[:, 0]] == cual[pares[:, 1]]]
                rot = np.arange(len(cual))
                while True:
                    n = rot.copy()
                    np.minimum.at(n, junto[:, 0], rot[junto[:, 1]])
                    np.minimum.at(n, junto[:, 1], rot[junto[:, 0]])
                    n = n[n]
                    if (n == rot).all():
                        break
                    rot = n
                _, inv, cuenta = np.unique(rot, return_inverse=True, return_counts=True)
                chico = cuenta[inv] < 40
                if not chico.any():
                    break
                votos = np.zeros((len(cual), len(p.cadenas)))
                for x, y in ((0, 1), (1, 0)):
                    k = chico[pares[:, x]] & (rot[pares[:, x]] != rot[pares[:, y]])
                    np.add.at(votos, (rot[pares[k, x]], cual[pares[k, y]]), 1)
                hay = chico & (votos[rot].sum(1) > 0)
                cual = np.where(hay, votos[rot].argmax(1), cual)
            # el lado de cada cara, respecto de su miembro
            D = [x.donde(m["V"][tri].mean(1))[2] for x in p.cadenas]
            ang = np.stack(D, 1)[np.arange(len(cual)), cual]
            for (a, b), v in lados.items():
                if len(v) == 1 or cual[v[0]] != cual[v[1]] or (ang[v[0]] > 0) != (ang[v[1]] > 0) and abs(ang[v[0]]) > 90 and abs(ang[v[1]]) > 90:
                    corte.add((a, b))
            s.grupo_uv[c] += cual
        k = np.empty(len(me.edges) * 2, np.int32)
        me.edges.foreach_get("vertices", k)
        me.edges.foreach_set("use_seam", [(min(a, b), max(a, b)) in corte for a, b in k.reshape(-1, 2).tolist()])

    def _hornear(s, m, de):
        """Los cuatro mapas, con todo calculado en cada texel sobre la escultura grande."""
        n = LADO // 2 if BORRADOR else LADO
        tn, sg = M.tangentes(m["V"], m["T"], m["UV"], m["N"])
        area = lambda a, b: np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / 2 if a.shape[1] == 2 else np.linalg.norm(np.cross(a, b), axis=1) / 2
        lad = lambda q: (q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
        au, av = area(*lad(m["UV"])), area(*lad(m["V"][m["T"]]))
        for nom in dict.fromkeys(p.nombre for p in s.partes):
            c = np.isin(de, [i for i, p in enumerate(s.partes) if p.nombre == nom])
            if au[c].sum() > .02:
                print(f"  mapa: {nom}, {math.sqrt(au[c].sum() / av[c].sum()) * n:.0f} texeles por casillero, {au[c].sum():.0%} del lugar", flush=True)
        color, nor, orm, pro = np.full((n, n, 4), .5), np.zeros((n, n, 3)) + [0, 0, 1], np.zeros((n, n, 3)) + [1, .8, 0], np.zeros((n, n, 3)) + [0, 0, 1]
        color[..., 3] = 1
        hay = np.zeros((n, n), bool)
        opaco = BVHTree.FromPolygons(*(lambda j: (j[0].tolist(), j[1].tolist()))(juntar([(p.V, p.T) for p in s.partes if p.sombra])))
        vistas = set()
        for i, p in enumerate(s.partes):
            if p.hoja:
                if p.hoja[0] in vistas:
                    continue
                vistas.add(p.hoja[0])
            c = de == i
            tri = m["T"][c]
            uvp = p.uv if p.uv is not None else np.zeros((c.sum(), 3, 2))
            at = np.concatenate([m["V"][tri], m["N"][tri], tn[c], sg[c][..., None], uvp], -1)
            r, h = M.raster(m["UV"][c], at, n)
            h &= ~hay
            if not h.any():
                continue
            y, x = np.nonzero(h)
            r = r[h]
            P0, N0 = r[:, :3], unidad(r[:, 3:6])
            if len(p.grande[1]) > len(p.T):
                Vg, tg = p.grande
                Ng = M.normales(Vg, tg)
                bvh = BVHTree.FromPolygons(Vg.tolist(), tg.tolist())
                P, N = np.empty_like(P0), np.empty_like(P0)
                for k in range(len(P0)):
                    q, _, f, _ = bvh.find_nearest(P0[k])
                    P[k] = q
                    a, b, d = Vg[tg[f]]
                    A_ = np.cross(b - a, d - a)
                    g = max(A_ @ A_, 1e-20)
                    w = np.cross(b - a, P[k] - a) @ A_ / g, np.cross(d - b, P[k] - b) @ A_ / g
                    N[k] = Ng[tg[f]].T @ (w[1], 1 - w[0] - w[1], w[0])
                N = unidad(N)
            else:
                P, N = P0, N0
            q = s._puntos(p.cadenas, P, N, p.filo, r[:, 10:12] if p.uv is not None else None)
            z = p.pintar(q)
            lle = lambda v, k=None: np.broadcast_to(np.asarray(v, float), (len(P),) if k is None else (len(P), k))
            # del alto al relieve, medido en casilleros y no en texeles
            H, PM = np.zeros((n, n)), np.zeros((n, n, 3))
            H[h], PM[h] = lle(z.alto), P0
            grad, cav = _pendiente(H, PM, h)
            nm = unidad(N - grad)
            nor[h] = M.a_tangente(nm, N0, r[:, 6:9], np.where(r[:, 9] >= 0, 1.0, -1.0))
            ao = _oclusion(P0, N0, opaco, 10 if BORRADOR else 28, x, y) if p.sombra else 1.0
            color[h, :3], color[h, 3] = np.clip(lle(z.color, 3), 0, 1), np.clip(.53 * (1 - lle(z.reino)), 0, 1)
            orm[h] = np.stack([np.clip(ao * cav, 0, 1), lle(z.rug), lle(z.metal)], 1)
            pro[h] = np.stack([lle(z.brilla), lle(z.pasa), lle(z.recorte)], 1)
            hay |= h
        for a in (color, nor, orm, pro):
            rec = pro[..., 2].copy() if a is pro else None
            a[:] = M.rellenar(a, hay, 8)
            if rec is not None:
                a[..., 2] = np.where(hay, rec, a[..., 2])
        nor = unidad(nor) * .5 + .5
        sale = T.RAIZ / ".sk/unidades"
        sale.mkdir(parents=True, exist_ok=True)
        if not getattr(s, "propio_entero", False):              # con plumas, el recorte necesita todo su detalle
            pro = pro.reshape(n // 2, 2, n // 2, 2, 3).mean((1, 3))
        for que, a in (("color", color), ("normal", nor), ("orm", orm), ("propio", pro)):
            lienzo.png(sale / f"{s.nombre}_{que}.png", a[::-1])

    def sacar(s, huesos, movimientos, paso=1.0, sombreador="dios", bordes=1.2, topes=TOPES, datos="", mirar=None):
        """bordes: cuánto se cuidan las costuras al achicar. datos = renglones de más para el .tres."""
        nombres = ["raiz"] + list(huesos)
        ms, de = [], []
        for i, p in enumerate(s.partes):
            q = s._puntos(p.cadenas, p.V, M.normales(p.V, p.T), p.filo)
            W = np.zeros((len(p.V), len(nombres)))
            for h, w in (p.pesos or q.W).items():
                W[:, nombres.index(h)] += w
            W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
            imp = np.ones(len(p.V)) * (1.0 if p.cuida is None else p.cuida(q) if callable(p.cuida) else p.cuida)
            ms.append(dict(V=p.V, T=p.T, N=M.normales(p.V, p.T), W=W, ao=imp))
            de += [i] * len(p.T)
        de = np.array(de)
        m = M.juntar(ms)
        imp = m.pop("ao")
        m["UV"] = s._desplegar(m, de)
        s._hornear(m, de)
        niveles = [M.quedan(m, np.array([getattr(s.partes[i], "desde", 0) == 0 for i in de]))]
        for k, tope in enumerate(topes[1:], 1):
            va = np.array([s.partes[i].hasta >= k >= getattr(s.partes[i], "desde", 0) for i in de])
            q = M.quedan(m | {"ao": imp}, va)
            niveles.append(M.reducir({x: y for x, y in q.items() if x != "ao"}, tope - 10, imp=q["ao"], borde=bordes))
        T.malla.limpiar()
        esq = T._esqueleto(huesos)
        for nivel, q in zip(("cerca", "juego", "lejos"), niveles):
            _al_juego(nivel, q, nombres, esq)
        T._mover(esq, movimientos)
        T.SALIDA.mkdir(parents=True, exist_ok=True)
        bpy.ops.export_scene.gltf(filepath=str(T.SALIDA / f"{s.nombre}.glb"), export_format="GLB", export_yup=True, export_apply=False, export_normals=True, export_tangents=False,
                                  export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_materials="EXPORT", export_image_format="NONE", export_animations=True,
                                  export_animation_mode="ACTIONS", export_force_sampling=True, export_optimize_animation_size=True, export_def_bones=False, export_all_influences=False,
                                  export_morph=False, export_extras=False)
        (T.SALIDA / f"{s.nombre}.tres").write_text(TRES.format(n=s.nombre, s=sombreador, paso=f"{paso:g}", datos=datos))
        lados = np.ptp(m["V"], axis=0)
        print(f"{s.nombre}: {lados[0]:.2f} de ancho, {lados[1]:.2f} de largo, {lados[2]:.2f} de alto (de {m['V'][:, 2].min():.2f} a {m['V'][:, 2].max():.2f}); {len(nombres)} huesos")
        for nom in dict.fromkeys(p.nombre for p in s.partes):
            print(f"    {nom}: {sum(len(p.T) for p in s.partes if p.nombre == nom)}", end="")
        print()
        for nivel, q, tope in zip(("cerca", "juego", "lejos"), niveles, topes):
            print(f"  {nivel}: {len(q['T'])} triángulos de {tope}{'   OJO: se pasa' if len(q['T']) > tope else ''}", flush=True)


def _pendiente(H, P, hay):
    """La subida del relieve en el espacio, y cuánto se oscurece lo hondo."""
    def dif(a, eje):
        m = np.moveaxis(a, eje, 0)
        k = np.moveaxis(hay, eje, 0)
        r, n = np.zeros_like(m), np.zeros(k.shape)
        ok = (k[1:] & k[:-1])
        d = (m[1:] - m[:-1]) * (ok[..., None] if m.ndim == 3 else ok)
        r[:-1] += d
        r[1:] += d
        n[:-1] += ok
        n[1:] += ok
        n = np.maximum(n, 1)
        return np.moveaxis(r / (n[..., None] if m.ndim == 3 else n), 0, eje)
    hu, hv, pu, pv = dif(H, 1)[hay], dif(H, 0)[hay], dif(P, 1)[hay], dif(P, 0)[hay]
    largo = np.maximum(np.linalg.norm(pu, axis=1), np.linalg.norm(pv, axis=1))
    # en una costura el vecino es otra parte del cuerpo
    corta = np.median(largo) * 6
    a, b, c = (pu * pu).sum(1), (pu * pv).sum(1), (pv * pv).sum(1)
    det = a * c - b * b
    ok = (det > 1e-14) & (largo < corta) & (det > a * c * .02)
    g = ((hu * c - hv * b)[:, None] * pu + (hv * a - hu * b)[:, None] * pv) / np.where(ok, det, 1)[:, None]
    g = np.where(ok[:, None], g, 0)
    l = np.linalg.norm(g, axis=1, keepdims=True)
    g = g / np.maximum(l, 1e-9) * np.minimum(l, 1.6)
    # hondo: lo que está por debajo del promedio de alrededor
    f = hay.astype(float)
    med = M.difuminar((H * f)[..., None], 3)[..., 0] / np.maximum(M.difuminar(f[..., None], 3)[..., 0], 1e-3)
    d = (H - med)[hay]
    esc = max(np.percentile(np.abs(d), 95), 1e-6)
    return g, np.clip(1 + .45 * np.clip(d / esc, -1.4, 0), .3, 1)


def _oclusion(P, N, bvh, rayos, x, y, lejos=.55):
    """Cuánto cielo ve cada punto: uno de cada cuatro por lado, y lo demás se interpola."""
    g = (x // 4) * 100003 + y // 4
    _, pr, inv = np.unique(g, return_index=True, return_inverse=True)
    i = np.arange(rayos) + .5
    z, a = 1 - i / rayos, i * 2.39996
    D = np.stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z], 1)
    r = np.empty(len(pr))
    for k, j in enumerate(pr):
        n = N[j]
        t = unidad(np.cross(n, (1, 0, 0) if abs(n[0]) < .7 else (0, 1, 0)))
        d = D[:, :1] * t + D[:, 1:2] * np.cross(n, t) + D[:, 2:] * n
        o = Vector(P[j] + n * .006)
        s = 0.0
        for q, w in zip(d, z):
            h = bvh.ray_cast(o, Vector(q), lejos)[3]
            s += w * (1.0 if h is None else (h / lejos) ** .7)
        r[k] = s
    r /= z.sum()
    # alisado entre vecinos de la grilla de a cuatro
    X, Y = x[pr] // 4, y[pr] // 4
    G, F = np.zeros((Y.max() + 2, X.max() + 2)), np.zeros((Y.max() + 2, X.max() + 2))
    G[Y, X], F[Y, X] = r, 1
    S = M.difuminar(G[..., None], 1)[..., 0] / np.maximum(M.difuminar(F[..., None], 1)[..., 0], 1e-3)
    fx, fy = np.clip((x + .5) / 4 - .5, 0, None), np.clip((y + .5) / 4 - .5, 0, None)
    i0, j0 = fx.astype(int), fy.astype(int)
    tot, w = 0, 0
    for di in (0, 1):
        for dj in (0, 1):
            ii, jj = np.minimum(i0 + di, F.shape[1] - 1), np.minimum(j0 + dj, F.shape[0] - 1)
            k = np.abs(1 - di - (fx - i0)) * np.abs(1 - dj - (fy - j0)) * F[jj, ii]
            tot, w = tot + k * S[jj, ii], w + k
    return np.where(w > 0, tot / np.maximum(w, 1e-6), r[inv])


def _al_juego(nivel, m, nombres, esq):
    ob = _objeto(nivel, m["V"], m["T"])
    me = ob.data
    me.uv_layers.new(name="UVMap")
    me.uv_layers[0].data.foreach_set("uv", (m["UV"] + [0, 6]).astype(np.float32).ravel())      # corrida: así «probar unidades» sabe que lee el mapa suyo
    c = me.color_attributes.new("Color", "BYTE_COLOR", "POINT")
    me.color_attributes.active_color = c
    c.data.foreach_set("color", np.tile([.5, .5, .5, .4], len(me.vertices)))
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.normals_split_custom_set_from_vertices([tuple(n) for n in unidad(m["N"])])
    me.materials.append(bpy.data.materials.get("dios") or bpy.data.materials.new("dios"))
    for h in nombres:
        ob.vertex_groups.new(name=h)
    W = m["W"]
    orden = np.argsort(-W, 1, kind="stable")[:, :4]
    por = {}
    for i, o in enumerate(orden):
        w = W[i, o]
        w = np.where(w < .02, 0, w)
        w /= w.sum()
        for h, v in zip(o, w):
            if v > 0:
                por.setdefault((int(h), round(float(v), 3)), []).append(i)
    for (h, v), ids in por.items():
        ob.vertex_groups[h].add(ids, v, "REPLACE")
    ob.parent = esq
    ob.modifiers.new("esqueleto", "ARMATURE").object = esq


TRES = '''[gd_resource type="ShaderMaterial" load_steps=6 format=3]

[ext_resource type="Shader" path="res://arte/unidades/{s}_tropa.gdshader" id="1"]
[ext_resource type="Texture2D" path="res://arte/unidades/{n}_color.webp" id="2"]
[ext_resource type="Texture2D" path="res://arte/unidades/{n}_normal.webp" id="3"]
[ext_resource type="Texture2D" path="res://arte/unidades/{n}_orm.webp" id="4"]
[ext_resource type="Texture2D" path="res://arte/unidades/{n}_propio.webp" id="5"]

[resource]
shader = ExtResource("1")
shader_parameter/suyo_color = ExtResource("2")
shader_parameter/suyo_normal = ExtResource("3")
shader_parameter/suyo_orm = ExtResource("4")
shader_parameter/propio = ExtResource("5")
{datos}metadata/sombra = "res://arte/unidades/dios_sombra.gdshader"
metadata/paso = {paso}
'''


# ---------------------------------------------------------------- mirar la forma, en gris y sin pasar por el juego
def mirar(s, ruta, ancho=3.6, desde=((25, 35), (90, 5), (180, 50))):
    """Una foto de la escultura en gris por cada (giro, inclinación), para corregir la forma en segundos."""
    esc = bpy.context.scene
    esc.render.engine = "BLENDER_WORKBENCH"
    esc.display.shading.light, esc.display.shading.show_cavity = "MATCAP", True
    esc.display.shading.show_backface_culling = False
    obs = [_objeto(p.nombre, *p.grande) for p in s.partes]
    for ob in obs:
        ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    esc.collection.objects.link(cam)
    esc.camera, cam.data.type, cam.data.ortho_scale = cam, "ORTHO", ancho
    esc.render.resolution_x, esc.render.resolution_y = 900, 700
    medio = Vector((0, 0, float(np.mean([p.V[:, 2].mean() for p in s.partes]))))
    for i, (g, inc) in enumerate(desde):
        a, b = math.radians(g), math.radians(inc)
        d = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))
        cam.location = medio + d * 8
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        esc.render.filepath = f"{ruta}_{i}.png"
        bpy.ops.render.render(write_still=True)
    for ob in obs + [cam]:
        bpy.data.objects.remove(ob)
