"""El taller de los seres vivos que no son gente: cuerpo esculpido y remallado, escamas de verdad en la textura y movimientos escritos hueso por hueso.

    import criatura as K
    b = K.Bicho("wyrm", escala=1.0)          # escala: casilleros que mide una unidad del taller (la altura de una persona de arte/personas)
    b.esculpir([malla, malla...], voxel)      # piezas cerradas que se funden en una sola piel
    b.sumar(malla, clase, W)                  # lo duro que va aparte: cuernos, garras, un arma. Con sus UV
    b.sacar(huesos, movimientos, pesos, isla, pinta, tris=(12000, 3500, 1200), paso=...)

Todo mira a -Y; su izquierda es +X. Un movimiento es una función (fase 0 a 1, segundos) -> {hueso: matriz 4x4 que lleva de la pose de modelado a la del momento}: los huesos
no cuelgan unos de otros, así una cola sigue una curva sin acumular errores. El modelo que sale está parado como en el primer cuadro de «quieto», para que el mouse y la barra de vida
lo encuentren donde se lo ve.
Deja NOMBRE.glb (cerca, juego y lejos), NOMBRE.tres y, en .sk/unidades, los tres mapas de 1024 que a_webp.py convierte. Corre adentro de arte/personas/blender.sh.
7k-moderno. GPL-3.0-or-later.
"""
import ctypes
import hashlib
import json
import os
import pathlib
import struct
import subprocess
import sys

sys.dont_write_bytecode = True
RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ / "arte/personas"), str(RAIZ / "arte/personas/ropa"), str(RAIZ / "arte/unidades")]

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils.kdtree import KDTree  # noqa: E402

import base  # noqa: E402,F401
import entrega  # noqa: E402,F401      (al cargarse, cambia las cuentas lentas de malla.py por las de tela.c)
import glb  # noqa: E402
import malla as M  # noqa: E402
import nativo as N  # noqa: E402
import piel  # noqa: E402

BORRADOR = bool(os.environ.get("BORRADOR"))
SALIDA, TRABAJO = RAIZ / "frente3d/arte/unidades", RAIZ / ".sk/unidades"
FPS = 30
unidad = M.unidad
_quedan = M.quedan


def _quedan_con_imp(m, cuales):
    """malla.quedan no sabe achicar «imp», y sin eso M.reducir se cae cuando tiene que terminar con la cuenta lenta."""
    r = _quedan(m, cuales)
    if "imp" in m:
        r["imp"] = m["imp"][np.unique(m["T"][cuales])]
    return r


M.quedan = _quedan_con_imp


def suave(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def rgb(*c):
    """De como se lo ve (sRGB, 0 a 1) a luz lineal, que es como se pinta."""
    c = np.asarray(c, float)
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def a_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


def curva(k, *claves):
    """Interpola suave (Catmull-Rom de paso variable) por claves (posición, valor o vector) en cada k."""
    x = np.array([c[0] for c in claves], float)
    y = np.array([np.atleast_1d(np.asarray(c[1], float)) for c in claves])
    m = np.zeros_like(y)
    m[1:-1] = (y[2:] - y[:-2]) / (x[2:] - x[:-2])[:, None]
    m[0], m[-1] = (y[1] - y[0]) / (x[1] - x[0]), (y[-1] - y[-2]) / (x[-1] - x[-2])
    k = np.clip(np.asarray(k, float), x[0], x[-1])
    i = np.clip(np.searchsorted(x, k, side="right") - 1, 0, len(x) - 2)
    h = (x[i + 1] - x[i])
    t = (k - x[i]) / h
    t, h = t[..., None], h[..., None]
    r = (1 + 2 * t) * (1 - t) ** 2 * y[i] + t * (1 - t) ** 2 * h * m[i] + t * t * (3 - 2 * t) * y[i + 1] + t * t * (t - 1) * h * m[i + 1]
    return r[..., 0] if r.shape[-1] == 1 else r


# ---------------------------------------------------------------- formas
def tubo(centro, radios, lados=24, arriba=(0, 0, 1), punta=(True, True), exp=2.0):
    """Una piel cerrada alrededor de una línea. centro (n, 3); radios (n,) o (n, 2): ancho y alto; arriba: hacia dónde va el alto, (3,) o (n, 3). exp: 2, una elipse; más, un cajón
    redondeado. UV: u alrededor (la costura, abajo), v a lo largo, en proporción."""
    C = np.asarray(centro, float)
    n = len(C)
    r = np.asarray(radios, float)
    r = np.stack([r, r], 1) if r.ndim == 1 else r
    t = unidad(np.gradient(C, axis=0))
    up = np.broadcast_to(np.asarray(arriba, float), C.shape)
    up = unidad(up - t * (up * t).sum(1, keepdims=True))
    lado = np.cross(t, up)
    a = np.linspace(0, 2 * np.pi, lados + 1)[:-1] - np.pi / 2
    ca, sa = np.cos(a), np.sin(a)
    k = (np.abs(ca) ** exp + np.abs(sa) ** exp) ** (-1 / exp)
    V = (C[:, None] + lado[:, None] * (ca * k)[None, :, None] * r[:, None, :1] + up[:, None] * (sa * k)[None, :, None] * r[:, None, 1:]).reshape(-1, 3)
    largo = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    vuelta = max(2 * np.pi * r.mean(1).max(), 1e-6)
    T, UV = [], []
    for i in range(n - 1):
        for j in range(lados):
            j2 = (j + 1) % lados
            p, q, s, u = i * lados + j, i * lados + j2, (i + 1) * lados + j2, (i + 1) * lados + j
            a0, a1, v0, v1 = j / lados * vuelta, (j + 1) / lados * vuelta, largo[i], largo[i + 1]
            T += [(p, q, s), (p, s, u)]
            UV += [((a0, v0), (a1, v0), (a1, v1)), ((a0, v0), (a1, v1), (a0, v1))]
    V = list(V)
    for si, i, vv in ((punta[0], 0, largo[0]), (punta[1], n - 1, largo[-1])):
        if not si:
            continue
        c = len(V)
        V.append(C[i])
        for j in range(lados):
            j2 = (j + 1) % lados
            p, q = i * lados + j, i * lados + j2
            a0, a1 = j / lados * vuelta, (j + 1) / lados * vuelta
            e = r[i].mean() * (-1 if i == 0 else 1)
            T.append((q, p, c) if i == 0 else (p, q, c))
            UV.append(((a1, vv), (a0, vv), ((a0 + a1) / 2, vv + e)) if i == 0 else ((a0, vv), (a1, vv), ((a0 + a1) / 2, vv + e)))
    V, T, UV = np.array(V), np.array(T), np.array(UV, float)
    # que mire para afuera
    a_, b_, c_ = (V[T[:, k]] for k in range(3))
    if (np.cross(a_, b_) * c_).sum() < 0:
        T, UV = T[:, ::-1], UV[:, ::-1]
    return dict(V=V, T=T.copy(), UV=UV.copy())


def cono(desde, hasta, r, comba=(0, 0, 0), tramos=6, lados=7, afina=1.0, chato=1.0, arriba=(0, 0, 1)):
    """Una púa, una garra o un cuerno liso: de una base de radio r a una punta, con la panza corrida."""
    s = np.linspace(0, 1, tramos + 1)
    a, b = np.asarray(desde, float), np.asarray(hasta, float)
    C = a + (b - a) * s[:, None] + np.asarray(comba, float) * (4 * s * (1 - s))[:, None]
    R = r * np.maximum((1 - s) ** afina, .04)
    return tubo(C, np.stack([R * chato, R], 1), lados, arriba)


def elipsoide(c, r, giro=None, n=20):
    s = np.linspace(0, np.pi, n)
    C = np.stack([0 * s, 0 * s, -np.cos(s)], 1)
    m = tubo(C, np.maximum(np.sin(s), .02), n, (0, 1, 0))
    V = m["V"] * np.asarray(r, float)
    m["V"] = (V if giro is None else V @ np.asarray(giro).T) + np.asarray(c, float)
    return m


def hoja(silueta, grueso, lugar=(0, 0, 0), medio=None):
    """Una chapa con lomo al medio: silueta (x, z), en orden y vista entera desde `medio`; ahí es más gruesa."""
    q = np.array(silueta, float)
    n = len(q)
    cen = q.mean(0) if medio is None else np.array(medio, float)
    V = [(x, 0, z) for x, z in q] + [(cen[0], grueso, cen[1]), (cen[0], -grueso, cen[1])]
    T, UV = [], []
    for i in range(n):
        j = (i + 1) % n
        T += [(i, j, n), (j, i, n + 1)]
        UV += [(q[i], q[j], cen), (q[j] + [.6, 0], q[i] + [.6, 0], cen + [.6, 0])]
    V, T, UV = np.array(V, float), np.array(T), np.array(UV, float)
    if np.cross(q[1] - q[0], cen - q[0]) > 0:
        T, UV = T[:, ::-1].copy(), UV[:, ::-1].copy()
    return dict(V=V + np.asarray(lugar, float), T=T, UV=UV)


def espejo(m):
    r = dict(m, V=m["V"] * [-1, 1, 1], T=m["T"][:, ::-1].copy())
    if "UV" in m:
        r["UV"] = m["UV"][:, ::-1].copy()
    return r


def _objeto(m, nombre="x"):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(m["V"].tolist(), [], m["T"].tolist())
    ob = bpy.data.objects.new(nombre, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _leer(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    me = ob.evaluated_get(dg).to_mesh()
    me.calc_loop_triangles()
    V = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", V)
    T = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", T)
    return dict(V=V.reshape(-1, 3).astype(float), T=T.reshape(-1, 3).astype(int))


def fundir(piezas, voxel, vueltas=3, fuerza=.5):
    """Varias piezas cerradas, en una sola piel."""
    ob = _objeto(M.juntar([dict(V=p["V"], T=p["T"]) for p in piezas]))
    r = ob.modifiers.new("r", "REMESH")
    r.mode, r.voxel_size, r.adaptivity = "VOXEL", voxel, 0
    if vueltas:
        s = ob.modifiers.new("s", "SMOOTH")
        s.iterations, s.factor = vueltas, fuerza
    m = _leer(ob)
    bpy.data.objects.remove(ob)
    # lo que haya quedado encerrado adentro sobra: sólo el pedazo más grande
    q = _pedazos(m["T"], len(m["V"]))
    m = M.quedan(m, q == np.bincount(q).argmax())
    m["N"] = M.normales(m["V"], m["T"])
    return m


def _pedazos(T, n, grupo=None):
    """Número de pedazo conectado de cada triángulo; con grupo, sólo se conectan los del mismo."""
    padre = np.arange(len(T))
    lados = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
    quien = np.tile(np.arange(len(T)), 3)
    k = lados[:, 0].astype(np.int64) * n + lados[:, 1]
    o = np.argsort(k, kind="stable")
    ig = k[o][1:] == k[o][:-1]
    a, b = quien[o][:-1][ig], quien[o][1:][ig]
    if grupo is not None:
        z = grupo[a] == grupo[b]
        a, b = a[z], b[z]
    while True:                                       # se va pasando el menor
        m = np.minimum(padre[a], padre[b])
        antes = padre.copy()
        np.minimum.at(padre, a, m)
        np.minimum.at(padre, b, m)
        padre = padre[padre]
        if (padre == antes).all():
            break
    return np.unique(padre, return_inverse=True)[1]


def _vecinos(T, n):
    lados = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
    quien = np.tile(np.arange(len(T)), 3)
    k = lados[:, 0].astype(np.int64) * n + lados[:, 1]
    o = np.argsort(k, kind="stable")
    ig = k[o][1:] == k[o][:-1]
    return quien[o][:-1][ig], quien[o][1:][ig]


def _aliviar_c():
    """La cuenta de tela.c para sacar triángulos cuida el dibujo del molde de una tela, que acá todavía no hay: se compila la misma sin ese renglón."""
    c = (RAIZ / "arte/personas/ropa/tela.c").read_text()
    sin = "if (g < 1e-9) mal = 1;"
    assert c.count(sin) == 1
    c = c.replace(sin, "(void)g;")
    so = TRABAJO / f"aliviar-{hashlib.sha256(c.encode()).hexdigest()[:12]}.so"
    if not so.exists():
        TRABAJO.mkdir(parents=True, exist_ok=True)
        so.with_suffix(".c").write_text(c)
        subprocess.run(["cc", "-O2", "-shared", "-fPIC", "-ffp-contract=off", "-o", str(so), str(so.with_suffix(".c")), "-lm"], check=True)
    return ctypes.CDLL(str(so)).aliviar


def aliviar(m, tris, imp=None):
    """La piel fina, con menos triángulos (sin UV todavía). imp: por vértice, cuántos triángulos por unidad de piel le tocan, comparado con lo común (1)."""
    r = dict(V=m["V"], T=m["T"], imp=np.ones(len(m["V"])) if imp is None else np.asarray(imp, float))
    esc = np.ptp(m["V"], 0).max()
    while len(r["T"]) > tris:                         # de a poco: la cuenta arrastra lo que ya sacó, y de un tirón tarda muchísimo más
        n = len(r["V"])
        P, T, st = N.D(r["V"] / esc), N.I(r["T"]).copy(), N.D(np.zeros((n, 2)))
        E_, isla, fijo, peso = T.copy(), N.I(np.zeros(1)), N.I(np.zeros(n)), N.D(r["imp"] ** 2)
        meta = max(int(tris), int(len(T) / 2.2))
        k = _aliviar_c()(n, N._p(P), len(T), N._p(T), N._p(E_), N._p(isla), N._p(st), N._p(fijo), N._p(peso), meta)
        us, inv = np.unique(T[:k], return_inverse=True)
        r = dict(V=r["V"][us], T=inv.reshape(-1, 3), imp=r["imp"][us])
        if k > meta:
            break
    return dict(V=r["V"], T=r["T"])


def desplegar(m, isla, margen=.006):
    """UV de la piel: cada isla (un número por triángulo) se abre sola. Lo suelto y chico se lo queda la de al lado."""
    T, n = m["T"], len(m["V"])
    isla = np.asarray(isla, int).copy()
    a, b = _vecinos(T, n)
    for _ in range(4):                                # los bordes, sin dientes
        voto = {}
        for x, y in ((a, b), (b, a)):
            for i, g in zip(x, isla[y]):
                voto.setdefault(int(i), []).append(int(g))
        nuevo = isla.copy()
        for i, gs in voto.items():
            for g in set(gs):
                if gs.count(g) >= 2 and g != isla[i]:
                    nuevo[i] = g
        isla = nuevo
    for _ in range(12):
        p = _pedazos(T, n, isla)
        c = np.bincount(p)
        chico = c[p] < 60
        if not chico.any():
            break
        for x, y in ((a, b), (b, a)):
            k = chico[x] & ~chico[y]
            isla[x[k]] = isla[y[k]]
    ob = _objeto(m)
    me = ob.data
    me.polygons.foreach_set("material_index", np.zeros(len(T), np.int32))
    corta = isla[a] != isla[b]
    lados = {}
    for i, j in zip(a[corta], b[corta]):
        e = set(T[i]) & set(T[j])
        lados[tuple(sorted(e))] = 1
    for e in me.edges:
        e.use_seam = tuple(sorted(e.vertices)) in lados
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    me.uv_layers.new(name="uv")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=.001)
    bpy.ops.uv.minimize_stretch(iterations=60)
    bpy.ops.object.mode_set(mode="OBJECT")
    uv = np.zeros(len(me.loops) * 2)
    me.uv_layers.active.data.foreach_get("uv", uv)
    vi = np.array([p.vertices[:] for p in me.polygons])
    assert (vi == T).all()
    bpy.data.objects.remove(ob)
    p = _pedazos(T, n, isla)
    UV = uv.reshape(-1, 3, 2)
    for k in range(p.max() + 1):
        q = p == k
        e = _estira(m["V"][T[q]], UV[q])
        lo, hi = np.percentile(e, (5, 95))
        if q.sum() > 40 and hi / max(lo, 1e-9) > 2.5:
            print(f"BICHO   isla {isla[q][0]}: {q.sum()} triángulos en {m['V'][T[q]].mean((0, 1)).round(2)}, la escala varía {hi / max(lo, 1e-9):.1f} veces", flush=True)
    return dict(m, UV=UV), p


def _estira(P, UV):
    """Cuánta textura le toca a cada triángulo (el largo, no el área), comparado con el del medio."""
    a3 = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1)
    a2 = np.abs(np.linalg.det(np.stack([UV[:, 1] - UV[:, 0], UV[:, 2] - UV[:, 0]], 1)))
    e = np.sqrt(a2 / np.maximum(a3, 1e-15))
    return e / max(np.median(e), 1e-12)


def acomodar(m, isla, lado, dens, margen=3):
    """Mete todas las islas en un cuadrado, cada una a su escala (dens: por isla, cuánto detalle le toca). Devuelve las UV y cuántos texeles hay por unidad."""
    T, UV, V = m["T"], m["UV"], m["V"]
    hojas = []
    for k in np.unique(isla):
        q = UV[isla == k].copy()
        P = V[T[isla == k]]
        a3 = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1).sum()
        d = np.linalg.det(np.stack([q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]], 1))
        a2 = max(np.abs(d).sum(), 1e-12)
        q = q * np.sqrt(a3 / a2) * dens[k]
        p = q.reshape(-1, 2)
        # acostada sobre su lado más largo
        p0 = p - p.mean(0)
        w, e = np.linalg.eigh(p0.T @ p0)
        R = np.stack([e[:, 1], [-e[1, 1], e[0, 1]]], 1)
        q = q @ R
        hojas.append([k, q, q.reshape(-1, 2).min(0), q.reshape(-1, 2).max(0)])
    hojas.sort(key=lambda h: (-(h[3] - h[2])[1], h[0]))
    paso = 4                                          # se prueba de a cuatro texeles
    n = lado // paso

    def cabe(esc):
        lleno = np.zeros((n, n), bool)
        res = {}
        for k, q, lo, hi in hojas:
            mejor = None
            for gira in (0, 1):
                w = (q - lo) * esc
                if gira:
                    w = np.stack([(hi - lo)[1] * esc - w[..., 1], w[..., 0]], -1)
                tam = np.ceil((w.reshape(-1, 2).max(0) + 2 * margen) / paso).astype(int)
                if (tam > n).any():
                    continue
                _, qu = N.triangulos((w + margen) / paso, np.zeros((len(w), 3, 1)), tam[0], tam[1])
                f = qu >= 0
                i = np.concatenate([w.reshape(-1, 2), w.mean(1), ((w + np.roll(w, 1, 1)) / 2).reshape(-1, 2)])
                i = ((i + margen) / paso).astype(int)
                f[np.clip(i[:, 1], 0, tam[1] - 1), np.clip(i[:, 0], 0, tam[0] - 1)] = True
                g = f.copy()
                g[1:] |= f[:-1]; g[:-1] |= f[1:]; g[:, 1:] |= f[:, :-1]; g[:, :-1] |= f[:, 1:]
                c = np.fft.irfft2(np.fft.rfft2(lleno, (2 * n, 2 * n)) * np.conj(np.fft.rfft2(g, (2 * n, 2 * n))), (2 * n, 2 * n))
                libre = c[:n - tam[1] + 1, :n - tam[0] + 1] < .5
                if not libre.any():
                    continue
                y, x = np.nonzero(libre)
                j = np.lexsort((x, y))[0]
                if mejor is None or y[j] + tam[1] < mejor[0]:
                    mejor = (y[j] + tam[1], y[j], x[j], g, w, tam)
            if mejor is None:
                return None
            _, y, x, g, w, tam = mejor
            lleno[y:y + tam[1], x:x + tam[0]] |= g
            res[k] = (w + margen + np.array([x, y]) * paso) / lado
        return res
    lo_, hi_, res = 50.0, 4000.0, None
    for _ in range(11):
        e = np.sqrt(lo_ * hi_)
        r = cabe(e)
        if r:
            lo_, res = e, r
        else:
            hi_ = e
    sale = np.zeros_like(UV)
    for k in res:
        sale[isla == k] = res[k]
    return sale, lo_


# ---------------------------------------------------------------- la piel, texel por texel
class Lienzo:
    """Lo que hay en cada texel cubierto, en una fila larga: P (lugar), N (normal de la piel fina), clase, ao; y lo que la pintura llena: h (relieve, en unidades), color (lineal),
    rug, metal. Sirve ruido(escala) y escamas(...)."""

    def ruido(s, escala, octavas=4, semilla=0, estira=(1, 1, 1)):
        return N.ruido(s.P * np.asarray(estira, float), escala, octavas, semilla)

    def sobre(s, k, color):
        """Pinta encima, con k de 0 a 1."""
        k = np.asarray(k, float)[:, None]
        s.color = s.color * (1 - k) + np.asarray(color) * k


def escamas(P, C, D, A, R, k=7, largo=1.25, filo=.16, chanfle=.55):
    """Escamas que se montan como tejas. C: el centro de cada una; D: hacia dónde apunta su borde suelto; A: su normal; R: medio ancho. Devuelve por punto: la altura
    (0 a 1), cuál escama es, y dónde cae en ella (a lo largo y a lo ancho, de -1 a 1)."""
    kd = KDTree(len(C))
    for i, c in enumerate(C):
        kd.insert(c, i)
    kd.balance()
    cerca = np.array([[j for _, j, _ in kd.find_n(p, k)] for p in P.tolist()], int)
    L = np.cross(A, D)
    d = P[:, None] - C[cerca]
    a = (d * D[cerca]).sum(-1) / (R[cerca] * largo)
    b = (d * L[cerca]).sum(-1) / R[cerca]
    # la silueta: ancha arriba y en punta redonda abajo
    r = np.sqrt(np.clip(np.where(a > 0, a * a, a * a * .55) + b * b * (1 + .35 * a), 0, None))
    dentro = suave(1.06, 1.06 - filo, r)
    alto = dentro * (.45 + .55 * np.clip((a + 1) / 2, 0, 1)) - chanfle * .30 * b * b * dentro
    # la de arriba del cuerpo tapa a la que sigue: cuanto más atrás cae el punto en una escama, más arriba está ella
    m = np.where(dentro > .02, alto, -1)
    g = m.argmax(1)
    f = np.arange(len(P))
    return np.clip(m[f, g], 0, 1), cerca[f, g], a[f, g], b[f, g]


def guijarros(P, C, R, k=5):
    """Escamas sueltas y redondas, como piedritas. Devuelve la altura, cuál es y a qué distancia del borde queda."""
    kd = KDTree(len(C))
    for i, c in enumerate(C):
        kd.insert(c, i)
    kd.balance()
    q = [kd.find_n(p, k) for p in P.tolist()]
    j = np.array([[x[1] for x in f] for f in q], int)
    d = np.array([[x[2] for x in f] for f in q]) / R[j]
    o = np.argsort(d, 1)
    f = np.arange(len(P))
    d1, d2, cu = d[f, o[:, 0]], d[f, o[:, 1]], j[f, o[:, 0]]
    borde = np.clip((d2 - d1) / 1.0, 0, 1)
    return suave(.02, .45, borde) * (1 - .45 * np.clip(d1, 0, 1.2) ** 2), cu, borde


def sembrar(m, r, semilla=1, donde=None):
    """Puntos parejos sobre una piel, separados unas `r` (número, o función de los puntos). Devuelve los lugares y sus normales."""
    az = np.random.default_rng(semilla)
    P = m["V"][m["T"]]
    ar = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2
    rr = r(P.mean(1)) if callable(r) else np.full(len(P), float(r))
    if donde is not None:
        ar = ar * donde(P.mean(1))
    dens = ar / (rr * rr * .8)
    cu = np.minimum(az.poisson(dens * 7), 400)
    t = np.repeat(np.arange(len(P)), cu)
    u, v = az.random(len(t)), az.random(len(t))
    z = u + v > 1
    u[z], v[z] = 1 - u[z], 1 - v[z]
    Q = P[t, 0] + (P[t, 1] - P[t, 0]) * u[:, None] + (P[t, 2] - P[t, 0]) * v[:, None]
    n = m["N"][m["T"][t]].mean(1)
    rq = rr[t]
    o = az.permutation(len(Q))
    Q, n, rq = Q[o], n[o], rq[o]
    celda = rq.max()
    caja, queda = {}, []
    for i, (p, ri) in enumerate(zip(Q.tolist(), rq.tolist())):
        c = tuple(int(np.floor(x / celda)) for x in p)
        mal = False
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for j in caja.get((c[0] + dx, c[1] + dy, c[2] + dz), ()):
                        q = Q[j]
                        if (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2 < (ri * .92) ** 2:
                            mal = True
                            break
                    if mal: break
                if mal: break
            if mal: break
        if not mal:
            caja.setdefault(c, []).append(i)
            queda.append(i)
    print(f"BICHO   {len(queda)} semillas de {len(Q)}; con |x| > 0,15: {(np.abs(Q[queda][:, 0]) > .15).sum()} de {(np.abs(Q[:, 0]) > .15).sum()}", flush=True)
    return Q[queda], unidad(n[queda]), rq[queda]


def _derivar(im, isla):
    """Diferencias de una imagen (H, W, k) hacia la derecha y hacia arriba, sin salirse de la isla."""
    r = []
    for eje in (1, 0):
        ad, at = np.roll(im, -1, eje), np.roll(im, 1, eje)
        ia, it = np.roll(isla, -1, eje) == isla, np.roll(isla, 1, eje) == isla
        ia, it = ia & (isla >= 0), it & (isla >= 0)
        n = ia.astype(float) + it
        g = np.where(ia[..., None], ad - im, 0) + np.where(it[..., None], im - at, 0)
        r.append(g / np.maximum(n, 1)[..., None])
    return r


def _png(ruta, a):
    """a: (H, W, 3) de 0 a 1, con la fila 0 abajo, tal como va a quedar escrito."""
    h, w = a.shape[:2]
    im = bpy.data.images.new("x", w, h, alpha=False, float_buffer=False)
    im.colorspace_settings.name = "Non-Color"
    p = np.ones((h, w, 4), np.float32)
    p[..., :3] = np.clip(a, 0, 1)
    im.pixels.foreach_set(p.ravel())
    im.filepath_raw, im.file_format = str(ruta), "PNG"
    im.save()
    bpy.data.images.remove(im)


# ---------------------------------------------------------------- el bicho
class Bicho:
    def __init__(s, nombre, escala=1.0):
        s.nombre, s.escala, s.duro = nombre, escala, []
        for ob in list(bpy.data.objects):
            bpy.data.objects.remove(ob)

    def esculpir(s, piezas, voxel=.0036, vueltas=3, fuerza=.5):
        s.fina = fundir(piezas, voxel * (1.6 if BORRADOR else 1), vueltas, fuerza)
        print(f"BICHO la piel fina: {len(s.fina['T'])} triángulos", flush=True)
        return s.fina

    def sumar(s, m, clase, W, dens=1.0, tris=(1, 1, 1), suelta=False):
        """W: {hueso: peso}, igual para toda la pieza, o una función de los puntos. tris: qué parte de sus triángulos queda en cada nivel (0: no va). suelta: lejos del cuerpo (un arma), no le hace oclusión."""
        s.duro.append(dict(m=m, clase=clase, W=W, dens=dens, tris=tris, suelta=suelta))

    def sacar(s, huesos, movimientos, pesos, isla, pinta, tris=(12000, 3500, 1200), lado=1024, paso=.75, imp=None, dens=None, duro=(1, 1, 1), metadatos=""):
        """huesos: {nombre: dónde gira}. pesos(P) -> (n, huesos). isla(P, N) -> número por triángulo. pinta(L). imp(P): cuánto se cuida la forma; dens(P): cuánta textura.
        duro: por nivel, por cuánto se multiplica lo que pide cada pieza dura en su «tris»."""
        nombres = list(huesos)
        ide = {h: i for i, h in enumerate(nombres)}

        def peso_de(W, V):
            if callable(W):
                W = W(V)
                if not isinstance(W, dict):
                    return W
            r = np.zeros((len(V), len(nombres)))
            for h, v in W.items():
                r[:, ide[h]] = v
            return r
        n_duro = sum(len(d["m"]["T"]) for d in s.duro)
        cuerpo = aliviar(s.fina, tris[0] - n_duro, imp(s.fina["V"]) if imp else None)
        cN = M.normales(cuerpo["V"], cuerpo["T"])
        cuerpo, isl = desplegar(cuerpo, isla(cuerpo["V"][cuerpo["T"]].mean(1), unidad(cN[cuerpo["T"]].mean(1))))
        cuerpo["W"] = pesos(cuerpo["V"])
        # las normales, las de la piel fina: así la malla liviana sombrea como la grande
        arb = N.Arbol(s.fina["V"], s.fina["T"])
        tri, w = arb.cercanos(cuerpo["V"])
        cuerpo["N"] = unidad(np.einsum("ij,ijk->ik", w, s.fina["N"][s.fina["T"][tri]]))
        partes, clases, islas, denses, n_i = [cuerpo], [np.zeros(len(cuerpo["T"]), int)], [isl], [], isl.max() + 1
        cen = cuerpo["V"][cuerpo["T"]].mean(1)
        dc = dens(cen) if dens else np.ones(len(cen))
        denses += [float(np.median(dc[isl == k])) for k in range(n_i)]
        for d in s.duro:
            m = dict(d["m"])
            m["W"] = peso_de(d["W"], m["V"])
            m["N"] = M.normales(m["V"], m["T"])
            partes.append(m)
            clases.append(np.full(len(m["T"]), d["clase"]))
            parte = d["m"].get("parte")               # una tela con dos caras: el revés puede llevar menos detalle (dens, una por parte)
            m.pop("parte", None)
            p = _pedazos(m["T"], len(m["V"]), parte)
            islas.append(p + n_i)
            n_i += p.max() + 1
            denses += [d["dens"][parte[np.argmax(p == k)]] if isinstance(d["dens"], (list, tuple)) else d["dens"] for k in range(p.max() + 1)]
        todo = M.juntar([{k: p[k] for k in ("V", "T", "UV", "N", "W")} for p in partes])
        clase, isl = np.concatenate(clases), np.concatenate(islas)
        todo["UV"], esc = acomodar(todo, isl, lado, denses)
        giro = np.linalg.det(np.stack([todo["UV"][:, 1] - todo["UV"][:, 0], todo["UV"][:, 2] - todo["UV"][:, 0]], 1))
        cubre = np.abs(giro).sum() / 2
        print(f"BICHO {n_i} islas, {esc / s.escala:.0f} texeles por casillero, el {cubre * 100:.0f} % de la textura", flush=True)
        s._hornear(todo, clase, isl, arb, pinta, lado)
        # ---- los tres niveles
        niveles = {}
        k0 = 0
        rangos = []
        for p in partes:
            rangos.append((k0, k0 + len(p["T"])))
            k0 += len(p["T"])
        for j, nivel in enumerate(("cerca", "juego", "lejos")):
            ms = []
            for d, (a, b) in zip(s.duro, rangos[1:]):          # primero lo duro; la piel se queda con lo que sobra
                f = d["tris"][j] * duro[j]
                if not f:
                    continue
                k = np.zeros(len(todo["T"]), bool)
                k[a:b] = True
                q = M.quedan(todo, k)
                ms.append(M.reducir(q, max(int((b - a) * f), 8)) if f < 1 else q)
            gasta = sum(len(q["T"]) for q in ms)
            k = np.zeros(len(todo["T"]), bool)
            k[:rangos[0][1]] = True
            q = M.quedan(todo, k)
            ms.insert(0, M.reducir(q, tris[j] - gasta, imp(q["V"]) if imp else None) if j else q)
            print(f"BICHO   {nivel}: la piel, {len(ms[0]['T'])}, y lo duro, {gasta}", flush=True)
            niveles[nivel] = M.juntar(ms)
        # ---- la pose de modelado pasa a ser el primer cuadro de «quieto»
        cab = np.array([huesos[h] for h in nombres], float)
        quieto = movimientos["quieto-loop"][1](0.0, 0.0)
        D0 = np.array([quieto[h] for h in nombres])
        inv0 = np.linalg.inv(D0)
        cab0 = np.einsum("bij,bj->bi", D0[:, :3, :3], cab) + D0[:, :3, 3]
        for m in niveles.values():
            W = m["W"]
            B = np.einsum("vb,bij->vij", W, D0)
            m["V"] = np.einsum("vij,vj->vi", B[:, :3, :3], m["V"]) + B[:, :3, 3]
            m["N"] = unidad(np.einsum("vij,vj->vi", B[:, :3, :3], m["N"]))
            m["V"] = m["V"] * s.escala
        clips = {}
        for n, (dura, f) in movimientos.items():
            c = round(dura * FPS)
            assert abs(c / FPS - dura) < 1e-6, f"{n}: {dura} s no son treintavos enteros"
            D = np.array([[p[h] for h in nombres] for p in (f(i / c, i / FPS) for i in range(c + 1))])
            if n.endswith("-loop"):
                assert np.abs(D[0] - D[-1]).max() < 2e-3, f"{n}: no termina donde empezó ({nombres[np.abs(D[0] - D[-1]).max((1, 2)).argmax()]})"
                D[-1] = D[0]
            clips[n] = D @ inv0
            m = niveles["juego"]                      # cuánto se mete en el suelo, o vuela
            z = np.array([(np.einsum("vb,bij,vj->vi", m["W"], clips[n][i][:, :3, :3], m["V"] / s.escala)[:, 2] + m["W"] @ clips[n][i][:, 2, 3]) for i in range(0, c + 1, 2)]) * s.escala
            q = np.unravel_index(z.argmin(), z.shape)
            print(f"BICHO   {n}: lo más bajo, de {z.min():.3f} (cuadro {2 * q[0]}, {nombres[m['W'][q[1]].argmax()]}) a {z.min(1).max():.3f}", flush=True)
        SALIDA.mkdir(parents=True, exist_ok=True)
        _glb(SALIDA / f"{s.nombre}.glb", niveles, nombres, cab0 * s.escala, clips, s.escala)
        (SALIDA / f"{s.nombre}.tres").write_text(TRES.format(n=s.nombre, paso=f"{paso:g}", mas=metadatos))
        V = niveles["cerca"]["V"]
        print(f"BICHO {s.nombre}: {np.ptp(V[:, 0]):.2f} de ancho, {np.ptp(V[:, 1]):.2f} de largo, {V[:, 2].min():.3f} a {V[:, 2].max():.2f} de alto; {len(nombres)} huesos; "
              + ", ".join(f"{k} {len(m['T'])}" for k, m in niveles.items()), flush=True)

    def _hornear(s, m, clase, isla, arb, pinta, lado):
        g = lado if BORRADOR else lado * 2
        T = m["T"]
        t, sg = M.tangentes(m["V"], T, m["UV"], m["N"])
        q, quien = N.triangulos(m["UV"] * g, np.concatenate([m["V"][T], m["N"][T], t], 2), g, g)
        hay = quien >= 0
        L = Lienzo()
        L.P, L.n, tt = q[hay][:, :3].astype(float), unidad(q[hay][:, 3:6].astype(float)), q[hay][:, 6:9].astype(float)
        L.clase, isl = clase[quien[hay]], np.where(hay, isla[np.maximum(quien, 0)], -1)
        L.parte = isl[hay]
        L.uv = np.stack(np.nonzero(hay)[::-1], 1) / g
        # la piel: la normal de la escultura
        L.N = L.n.copy()
        k = L.clase == 0
        tri, w = arb.cercanos(L.P[k])
        f = s.fina
        L.N[k] = unidad(np.einsum("ij,ijk->ik", w, f["N"][f["T"][tri]]))
        L.P[k] = np.einsum("ij,ijk->ik", w, f["V"][f["T"][tri]])
        # la oclusión, con lo duro puesto; lo suelto, sólo consigo mismo
        junto = M.juntar([dict(V=f["V"], T=f["T"])] + [dict(V=d["m"]["V"], T=d["m"]["T"]) for d in s.duro if not d["suelta"]])
        cielo = N.Arbol(junto["V"], junto["T"])
        rayos = 24 if BORRADOR else 96
        paso = 2 if BORRADOR else 3                   # uno de cada tantos texeles: después se difumina
        y, x = np.nonzero(hay)
        ralo = (y % paso == 0) & (x % paso == 0)
        ao = np.zeros((g, g), np.float32)
        pz = np.zeros((g, g), np.float32)
        ao[y[ralo], x[ralo]] = cielo.cielo(L.P[ralo] + L.N[ralo] * .0015, L.N[ralo], piel._direcciones(rayos), .45, .003)
        pz[y[ralo], x[ralo]] = 1
        a2, _ = N.difuminar(ao, paso, pz)
        L.ao = np.clip(a2[hay], 0, 1)
        n = len(L.P)
        L.h, L.color, L.rug, L.metal = np.zeros(n), np.full((n, 3), .5), np.full(n, .6), np.zeros(n)
        L.escala, L.fina = s.escala, f
        pinta(L)
        # el relieve, a la normal
        im = np.zeros((g, g, 4))
        im[hay] = np.concatenate([L.P, L.h[:, None]], 1)
        du, dv = (d[hay] for d in _derivar(im, isl))
        a, b = du[:, :3], dv[:, :3]
        E_, F_, G_ = (a * a).sum(1), (a * b).sum(1), (b * b).sum(1)
        det = np.maximum(E_ * G_ - F_ * F_, 1e-16 * np.maximum(E_ * G_, 1e-30))
        det = np.where(E_ * G_ < 1e-20, 1, np.maximum(det, .02 * E_ * G_))
        c1, c2 = (du[:, 3] * G_ - dv[:, 3] * F_) / det, (dv[:, 3] * E_ - du[:, 3] * F_) / det
        gr = a * c1[:, None] + b * c2[:, None]
        l = np.linalg.norm(gr, axis=1, keepdims=True)
        gr *= np.minimum(1, 1.6 / np.maximum(l, 1e-9))
        nm = unidad(L.N - gr)
        nt = M.a_tangente(nm, L.n, tt, np.repeat(sg[:, :1], 3, 1)[:, 0][quien[hay]])
        col, nor, orm = np.zeros((g, g, 3)), np.zeros((g, g, 3)), np.zeros((g, g, 3))
        nor[...] = (0, 0, 1)
        col[hay], nor[hay], orm[hay] = L.color, nt, np.stack([L.ao, L.rug, L.metal], 1)
        # a la medida, y con margen para los niveles chicos
        if g != lado:
            p = hay.reshape(lado, 2, lado, 2).sum((1, 3))
            baja = lambda a: (np.where(hay[..., None], a, 0).reshape(lado, 2, lado, 2, 3).sum((1, 3)) / np.maximum(p, 1)[..., None])
            col, nor, orm, hay = baja(col), baja(nor), baja(orm), p > 0
        rell = lambda a: M.rellenar(a, hay, 12)
        medio = lambda a: np.where(np.any(rell(np.repeat(hay[..., None], 3, 2) * 1.0) > 0, -1)[..., None], rell(a), a[hay].mean(0))
        TRABAJO.mkdir(parents=True, exist_ok=True)
        _png(TRABAJO / f"{s.nombre}_propio.png", a_srgb(medio(col)))
        _png(TRABAJO / f"{s.nombre}_normal.png", unidad(medio(nor)) * .5 + .5)
        _png(TRABAJO / f"{s.nombre}_orm.png", medio(orm))


TRES = '''[gd_resource type="ShaderMaterial" load_steps=5 format=3]

[ext_resource type="Shader" path="res://arte/unidades/criatura_tropa.gdshader" id="1"]
[ext_resource type="Texture2D" path="res://arte/unidades/{n}_propio.webp" id="2"]
[ext_resource type="Texture2D" path="res://arte/unidades/{n}_normal.webp" id="3"]
[ext_resource type="Texture2D" path="res://arte/unidades/{n}_orm.webp" id="4"]

[resource]
shader = ExtResource("1")
shader_parameter/propio = ExtResource("2")
shader_parameter/suyo_normal = ExtResource("3")
shader_parameter/suyo_orm = ExtResource("4")
{mas}metadata/paso = {paso}
'''


def _cuaternion(R):
    """(n, 3, 3) -> (n, 4) x y z w, sin saltos de signo entre uno y el que sigue."""
    q = np.empty((len(R), 4))
    for i, m in enumerate(R):
        k = np.array([1 + m[0, 0] + m[1, 1] + m[2, 2], 1 + m[0, 0] - m[1, 1] - m[2, 2], 1 - m[0, 0] + m[1, 1] - m[2, 2], 1 - m[0, 0] - m[1, 1] + m[2, 2]])
        j = int(k.argmax())
        r = np.sqrt(max(k[j], 1e-12)) * 2
        q[i] = [((m[2, 1] - m[1, 2]) / r, (m[0, 2] - m[2, 0]) / r, (m[1, 0] - m[0, 1]) / r, r / 4),
                (r / 4, (m[0, 1] + m[1, 0]) / r, (m[0, 2] + m[2, 0]) / r, (m[2, 1] - m[1, 2]) / r),
                ((m[0, 1] + m[1, 0]) / r, r / 4, (m[1, 2] + m[2, 1]) / r, (m[0, 2] - m[2, 0]) / r),
                ((m[0, 2] + m[2, 0]) / r, (m[1, 2] + m[2, 1]) / r, r / 4, (m[1, 0] - m[0, 1]) / r)][j]
        if i and q[i] @ q[i - 1] < 0:
            q[i] = -q[i]
    return q / np.linalg.norm(q, axis=1, keepdims=True)


def _glb(ruta, mallas, nombres, cab, clips, escala):
    """El .glb, byte por byte igual cada vez. clips: nombre -> (cuadros, huesos, 4, 4), cada una de la pose de modelado a la del momento, en unidades del taller."""
    C = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)          # de Blender a Godot
    bin_, vistas, acc = bytearray(), [], []

    def poner(a, tipo, comp, destino=None, lim=False):
        a = np.ascontiguousarray(a, {5126: np.float32, 5121: np.uint8, 5125: np.uint32}[comp])
        while len(bin_) % 4:
            bin_.append(0)
        vistas.append({"buffer": 0, "byteOffset": len(bin_), "byteLength": a.nbytes} | ({"target": destino} if destino else {}))
        bin_.extend(a.tobytes())
        acc.append({"bufferView": len(vistas) - 1, "componentType": comp, "count": len(a), "type": tipo}
                   | ({"min": a.reshape(len(a), -1).min(0).tolist(), "max": a.reshape(len(a), -1).max(0).tolist()} if lim else {}))
        return len(acc) - 1
    J = {"asset": {"version": "2.0", "generator": "7k-moderno arte/unidades/criatura.py"}, "materials": [{"name": "piel"}], "meshes": [], "scene": 0, "animations": []}
    c = cab @ C.T
    J["nodes"] = [{"name": "raiz", "children": list(range(1, len(nombres) + 1))}] + [{"name": n, "translation": np.round(c[i], 7).tolist()} for i, n in enumerate(nombres)]
    inv = np.tile(np.eye(4), (len(nombres) + 1, 1, 1))
    inv[1:, 3, :3] = -c
    J["skins"] = [{"joints": list(range(len(nombres) + 1)), "skeleton": 0, "inverseBindMatrices": poner(inv.reshape(-1, 16), "MAT4", 5126)}]
    raices = [0]
    for nombre, m in mallas.items():
        a, idx = glb._vertices(dict(m, W=np.concatenate([np.zeros((len(m["V"]), 1)), m["W"]], 1)))
        a.pop("TEXCOORD_1")
        a["COLOR_0"] = np.ones((len(a["POSITION"]), 4))
        at = {k: poner(v, {2: "VEC2", 3: "VEC3", 4: "VEC4"}[v.shape[1]], 5121 if k == "JOINTS_0" else 5126, 34962, k == "POSITION") for k, v in a.items()}
        J["meshes"].append({"name": nombre, "primitives": [{"attributes": at, "indices": poner(idx.reshape(-1), "SCALAR", 5125, 34963), "material": 0}]})
        J["nodes"].append({"name": nombre, "mesh": len(J["meshes"]) - 1, "skin": 0})
        raices.append(len(J["nodes"]) - 1)
    for n, D in clips.items():
        t = poner(np.arange(len(D)) / FPS, "SCALAR", 5126, None, True)
        A = {"name": n, "samplers": [], "channels": []}
        for i in range(len(nombres)):
            R = C @ D[:, i, :3, :3] @ C.T
            u, _, v = np.linalg.svd(R)
            R = u @ v
            lugar = np.einsum("fij,j->fi", D[:, i, :3, :3], cab[i]) + D[:, i, :3, 3] * escala
            for ruta_, val, tipo in (("rotation", _cuaternion(R), "VEC4"), ("translation", lugar @ C.T, "VEC3")):
                A["samplers"].append({"input": t, "output": poner(val, tipo, 5126), "interpolation": "LINEAR"})
                A["channels"].append({"sampler": len(A["samplers"]) - 1, "target": {"node": i + 1, "path": ruta_}})
        J["animations"].append(A)
    J["scenes"] = [{"nodes": raices}]
    while len(bin_) % 4:
        bin_.append(0)
    J |= {"buffers": [{"byteLength": len(bin_)}], "bufferViews": vistas, "accessors": acc}
    j = json.dumps(J, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    ruta.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(bin_)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(bin_), b"BIN\0") + bytes(bin_))


# ---------------------------------------------------------------- para moverlo
def matriz(R, desde, hasta):
    """Lleva el punto `desde` de la pose de modelado a `hasta`, girado."""
    m = np.eye(4)
    m[:3, :3] = R
    m[:3, 3] = np.asarray(hasta, float) - R @ np.asarray(desde, float)
    return m


def de_pose(p, huesos):
    """Las matrices de una pose.Pose cerrada, para esos huesos."""
    return {h: p.matriz(h) for h in huesos}


def pesos_cercanos(origen, V):
    """Los pesos de la malla `origen` (V, T, W), en el punto más cercano a cada uno de V. Y a qué distancia."""
    t, w = N.Arbol(origen["V"], origen["T"]).cercanos(V)
    tr = origen["T"][t]
    return np.einsum("ij,ijk->ik", w, origen["W"][tr]), np.linalg.norm(V - np.einsum("ij,ijk->ik", w, origen["V"][tr]), axis=1)
