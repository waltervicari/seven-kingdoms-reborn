"""La mina de 3x3 celdas, de todas las naciones: un cerro de roca veteada con la boca, los rieles, la vagoneta y el cartel del reino al pie.

El lugar y la medida de cada parte salen de MINE (I_FIRM.RES) y el carácter, de la lámina de la enciclopedia: roca oscura en capas finas y torcidas,
una grieta que deja ver un resplandor, dos palos con anillos, vagonetas de tabla más anchas arriba, canastos de duelas y bochas de mineral.

El cerro es roca partida, no piedras apiladas. Las capas se curvan alrededor de un eje que pasa por la derecha, a media altura (un pliegue): quedan
paradas y volcadas a la izquierda, como las losas del dibujo, y las negras, más blandas, se comieron: son las grietas entre una y otra. Dos familias de
fracturas las cortan en bloques, cada uno una pieza suelta que apoya en la de abajo y en el corazón del cerro, con una rendija entre uno y otro. Cada bloque
se esculpe como un campo de distancias (planos, escalones de cada capa, golpes), se pasa a malla y se simplifica dos veces: de cerca y de lejos es la misma
forma. El corazón es de roca oscura: si el cerro se cae, eso es lo que queda, y no una cáscara hueca.
Los puntos se dan como en la ficha, con S(este, sur, alto). Semillas 1200 a 1209. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import random
import sys

sys.path[:0] = [str(pathlib.Path(__file__).parents[1] / "normandos"), str(pathlib.Path(__file__).parent)]
import bmesh  # noqa: E402
import bpy  # noqa: E402
import bultos  # noqa: E402
import malla  # noqa: E402
import numpy as np  # noqa: E402
import obra as O  # noqa: E402
import objetos as ob  # noqa: E402
import taller  # noqa: E402
from atlas import PX, REG  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, ruido, terna, uvr  # noqa: E402
from mapa import fbm  # noqa: E402
from mathutils import Matrix  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402


def S(x, z, h=0.0):
    """Un punto con las medidas de la ficha: al este, al sur y alto."""
    return V((x, -z, h))


# ---------- lugares ----------
CARTEL = S(-.02, .85), S(1.29, .55)           # los pies de los dos postes
BOCA = S(.42, .78), S(1.00, .48)              # las dos jambas
EJE = [(-1.20, .02), (-1.03, .34), (-.70, .69), (-.36, .98), (.02, 1.09), (.45, 1.075), (.79, .95), (.89, .76), (.73, .52), (.60, .25), (.44, -.08)]      # el medio de la vía
TROCHA = .115                                 # del medio de la vía a cada riel
PARDA = (.80, .53, .34)                      # tablas pardas, más oscuras que la roca clara
VIEJA = (.20, .120, .064)                     # y las embreadas de la entrada chica: a la distancia de juego, un techo tan claro como la tierra se pierde
HIERRO = .95


# ---------- el cerro ----------
# Cada masa es el casco convexo de sus puntos (este, sur, alto). Juntas dan la silueta; las capas y las fracturas las parten
MASAS = {
    "cerro": [(-.86, .22, -.06), (-.78, .10, .95), (-.56, -1.06, -.06), (-.05, -1.38, -.06), (.72, -1.36, -.06), (1.24, -.98, -.06), (1.34, -.35, -.06), (1.22, .12, -.06), (.90, .26, -.06), (.42, .36, -.06),
              (.56, -.26, 2.30), (.14, -.20, 2.20), (.94, -.46, 1.88), (-.32, -.32, 1.92), (.30, -.88, 1.60), (1.12, -.26, 1.30), (-.36, .06, 1.36), (.20, .14, 1.54), (.72, .14, 1.46), (-.40, -.85, 1.25)],
    "medio": [(-.68, .42, -.06), (-.52, .30, .55), (-.27, .71, -.06), (.27, .69, -.06), (.37, .30, -.06), (.30, -.10, -.06), (-.44, -.10, -.06),
              (-.14, .45, .92), (.21, .43, 1.00), (.02, .10, 1.36), (-.30, .26, .90), (.27, .12, 1.30), (-.2, .61, .42), (.2, .60, .5)],
    "hombro": [(-1.42, .10, -.06), (-1.44, -.66, -.06), (-1.06, -1.18, -.06), (-.50, -1.06, -.06), (-.42, .20, -.06), (-.62, .45, -.06), (-1.00, .38, -.06),
               (-.50, -.14, 1.66), (-.90, -.24, 1.56), (-.56, .18, 1.22), (-1.26, -.30, 1.16), (-1.10, .18, .82), (-.60, -.78, 1.22), (-1.20, -.72, .82), (-.85, .22, 1.02), (-.26, -.22, 1.70), (-.28, -.75, 1.30)],
    "flanco": [(1.04, .42, -.06), (1.38, .32, -.06), (1.45, -.40, -.06), (1.22, -1.00, -.06), (.88, -.30, -.06),
               (1.10, .18, 1.00), (1.31, .02, .84), (1.20, -.44, 1.14), (1.00, -.20, 1.28), (1.36, -.32, .80)],
}
# El eje del pliegue: por dónde pasa y para dónde corre (al norte, apenas al este y subiendo). A la derecha y a media altura: así las losas quedan
# paradas y volcadas a la izquierda, como en el dibujo. Más abajo, las de arriba se acostaban y parecían una manta doblada
CENTRO, RUMBO = S(2.30, 0, .25), V((.20, 1, .07)).normalized()
E1 = (V((1, 0, 0)) - RUMBO * RUMBO.x).normalized()
E2 = RUMBO.cross(E1) * (1 if RUMBO.cross(E1).z > 0 else -1)
# Las capas, de adentro hacia afuera: hasta qué distancia del eje llega cada una, su tono y cuánto resiste: las duras sobresalen y las blandas se comieron
CLARA, MEDIA, PIZARRA, OCRE = (1.06, .95, .88), (.78, .69, .64), (.27, .26, .265), (.92, .78, .66)
CAPAS = [(.70, None, 0), (1.00, MEDIA, .00), (1.14, PIZARRA, -.09), (1.42, OCRE, .02), (1.55, PIZARRA, -.08), (1.88, CLARA, .03), (2.00, PIZARRA, -.10), (2.26, MEDIA, .01),
         (2.38, PIZARRA, -.09), (2.70, CLARA, .04), (2.82, PIZARRA, -.10), (3.08, OCRE, .00), (3.20, PIZARRA, -.08), (4.00, MEDIA, .02)]
HONDO, CORTE = .34, .19          # hasta dónde se cuenta lo que pesa cada bloque al partir el cerro, y dónde terminan todos: más adentro, el corazón
RENDIJA = .0045                  # de cada lado: entre dos bloques quedan 0,009, y el taller de la obra toma por apoyo lo que está a menos de 0,012


def _planos(pts):
    """Las caras del casco convexo de unos puntos: normales y distancias."""
    bm = bmesh.new()
    for p in pts:
        bm.verts.new(S(*p))
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bm.normal_update()
    c = sum((v.co for v in bm.verts), V((0, 0, 0))) / len(bm.verts)
    n, d = [], []
    for f in bm.faces:
        k = f.normal if f.normal.dot(f.calc_center_median() - c) > 0 else -f.normal
        n.append(tuple(k))
        d.append(k.dot(f.verts[0].co))
    bm.free()
    return np.array(n), np.array(d)


def _boca():
    """El marco de la boca: el medio al ras del suelo, a lo ancho (de izquierda a derecha), hacia afuera y el ancho entre jambas."""
    a, b = BOCA
    e = (b - a).normalized()
    return (a + b) / 2, e, e.cross(ARRIBA), (b - a).length


def _capa(P):
    """A qué distancia del eje del pliegue está cada punto: dice en qué capa cae. Con ondas: ninguna capa es pareja."""
    q = P - np.array(CENTRO)
    a = q @ np.array(RUMBO)
    q = q - a[..., None] * np.array(RUMBO)
    vuelta = np.arctan2(q @ np.array(E2), q @ np.array(E1))          # lo que queda más abajo que el eje sigue de largo, sin saltar de media vuelta
    return np.sqrt((q * q).sum(-1)) + .060 * fbm(P, 1.5, 3, 2) + .012 * fbm(P, 5.0, 5, 2), a, np.where(vuelta < -1.2, vuelta + 2 * math.pi, vuelta)


def _suaviza(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _a_la_via(x, sur):
    """Cuánto falta, en el piso, hasta el medio de la vía."""
    r = np.full(x.shape, 9.0)
    q = [(p.x, -p.y) for p in _via(3)[0]]
    for (a, b), (c, d) in zip(q, q[1:]):
        t = np.clip(((x - a) * (c - a) + (sur - b) * (d - b)) / ((c - a) ** 2 + (d - b) ** 2), 0, 1)
        r = np.minimum(r, np.hypot(x - a - t * (c - a), sur - b - t * (d - b)))
    return r


def _huecos(P):
    """Lo que tiene que quedar libre de roca (menos adentro): el socavón, el techito, la entrada chica y por donde pasa la vagoneta."""
    caja = lambda *q: np.max(q, axis=0)
    c, d, n, w = _boca()
    q = P - np.array(c)
    u, v = q @ np.array(d), q @ np.array(n)
    x, sur, z = P[..., 0], -P[..., 1], P[..., 2]
    return np.min([caja(np.abs(u) - w / 2 - .100, z - 1.085, -v - 1.02, v - 1.0),
                   caja(np.abs(u) - w / 2 - .185, z - 1.16 - .1 * (-v - .4), -v - .60, v - 1.0),
                   caja(np.abs(x + 1.27) - .31, -.27 - sur, sur - 1.0, z - .84 - .55 * np.minimum(0, .02 - sur)),
                   caja(_a_la_via(x, sur) - .225 - .060 * _suaviza(.12, .26, z), z - .60, -.30 - sur)], axis=0)


def _grieta(P, cerrada=0.0):
    """La fractura casi parada que separa el hombro de la izquierda (menos adentro). Se cierra para arriba y para el fondo: con cerrada, ahí no hay nada."""
    x, sur, z = P[..., 0], -P[..., 1], P[..., 2]
    medio = x + .545 - .30 * z + .035 * np.sin(z * 6.0 + 1) + .02 * np.sin(z * 14 + 2)
    abre = _suaviza(1.40, .25, z) * _suaviza(-.20, .28, sur)
    ancho = .105 * abre + .004 - cerrada * (abre < .12)
    return np.maximum(np.maximum(np.abs(medio) - ancho, -.16 - sur), z - 1.32)


def _cerro(P, planos, s, macizo=False):
    """Distancia a la piel del cerro (menos adentro), con los huecos ya sacados y, si no es macizo, también la grieta."""
    if macizo:                                        # adentro no hay piso: el corazón llega hasta la tierra
        planos = [(n[n[:, 2] > -.9], d[n[:, 2] > -.9]) for n, d in planos]
    e = np.min([(P @ n.T - d).max(-1) for n, d in planos], axis=0) + .045 * fbm(P, 2.1, 8, 3)
    e = np.maximum(e, -_huecos(P))
    return e if macizo else np.maximum(e, -_grieta(P))


def _malla(F, o, h):
    """Del campo a la malla: un punto por cubo que cruza la piel, y un cuadrado por arista cruzada."""
    s = F < 0
    n = tuple(k - 1 for k in F.shape)
    esq = [s[i:n[0] + i, j:n[1] + j, k:n[2] + k] for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    act = np.any(esq, 0) & ~np.all(esq, 0)
    P, W = np.zeros((*n, 3)), np.zeros(n)
    for eje in range(3):
        o1, o2 = [e for e in range(3) if e != eje]
        for i in (0, 1):
            for j in (0, 1):
                a = [0, 0, 0]
                a[o1], a[o2] = i, j
                b = a[:]
                b[eje] = 1
                fa, fb = (F[tuple(slice(q[e], n[e] + q[e]) for e in range(3))] for q in (a, b))
                cr = (fa < 0) != (fb < 0)
                t = np.where(cr, fa / np.where(cr, fa - fb, 1), 0)
                for e in range(3):
                    P[..., e] += cr * (a[e] + (t if e == eje else 0))
                W += cr
    idx = np.full(n, -1)
    idx[act] = np.arange(act.sum())
    pts = (np.argwhere(act) + P[act] / W[act][:, None]) * h + o
    caras = []
    for eje in range(3):
        o1, o2 = (eje + 1) % 3, (eje + 2) % 3
        m0, m1 = [slice(None)] * 3, [slice(None)] * 3
        m0[eje], m1[eje] = slice(0, -1), slice(1, None)
        a, b = s[tuple(m0)], s[tuple(m1)]
        c = np.argwhere(a != b)
        c = c[(c[:, o1] > 0) & (c[:, o2] > 0) & (c[:, o1] < F.shape[o1] - 1) & (c[:, o2] < F.shape[o2] - 1)]
        u, v = np.eye(3, dtype=int)[o1], np.eye(3, dtype=int)[o2]
        q = np.stack([idx[tuple((c - d).T)] for d in (u + v, v, 0 * u, u)], 1)
        q[~a[tuple(c.T)]] = q[~a[tuple(c.T)]][:, ::-1]
        caras.append(q)
    q = np.concatenate(caras)
    return pts, np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])


def _pedazos(P, T):
    """Las partes sueltas de una malla."""
    r = np.arange(len(P))
    while True:
        m = np.minimum.reduce([r[T[:, 0]], r[T[:, 1]], r[T[:, 2]]])
        q = r.copy()
        for k in range(3):
            np.minimum.at(q, T[:, k], m)
        q = q[q]
        if (q == r).all():
            break
        r = q
    for k in np.unique(r[T[:, 0]]):
        yield _limpia(P, T[r[T[:, 0]] == k])


def _limpia(P, T):
    u, i = np.unique(T, return_inverse=True)
    return P[u], i.reshape(-1, 3)


def _areas(P, T):
    n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]) / 2
    a = np.linalg.norm(n, axis=1)
    return n / np.maximum(a, 1e-12)[:, None], a


def _simplificar(P, T, cuantos, tapado=None):
    """Junta triángulos hasta dejar esa cantidad, primero los que menos cambian la forma. tapado = los puntos que no se ven: se gastan antes."""
    if len(T) <= cuantos:
        return P, T
    me = bpy.data.meshes.new("t")
    me.from_pydata(P.tolist(), [], T.tolist())
    o = bpy.data.objects.new("t", me)
    bpy.context.scene.collection.objects.link(o)
    d = o.modifiers.new("d", "DECIMATE")
    d.ratio = cuantos / len(T)
    d.use_collapse_triangulate = True
    if tapado is not None:
        g = o.vertex_groups.new(name="v")
        g.add(np.nonzero(tapado)[0].tolist(), 1.0, "REPLACE")
        g.add(np.nonzero(~tapado)[0].tolist(), .4, "REPLACE")
        d.vertex_group, d.vertex_group_factor = "v", .002
    g = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    r = g.to_mesh()
    Q, U = np.empty(len(r.vertices) * 3), np.empty(len(r.polygons) * 3, int)
    r.vertices.foreach_get("co", Q)
    assert all(len(p.vertices) == 3 for p in r.polygons)
    r.polygons.foreach_get("vertices", U)
    g.to_mesh_clear()
    bpy.data.objects.remove(o)
    bpy.data.meshes.remove(me)
    return _limpia(Q.reshape(-1, 3), U.reshape(-1, 3))


def _ver(piezas, en="PT", puntos=1, borde=2):
    """Saca de cada bloque lo que tapan los otros: lo de adentro de las rendijas no se ve nunca. Anota en cada uno qué caras se
    ven ("ve") y cuánto pesan para la cámara de juego ("area"). en = de qué malla; puntos = cuántos se prueban por cara; borde = cuántas vueltas más se dejan."""
    todos, T, b = [], [], 0
    for q in piezas:
        todos += q[en[0]].tolist()
        T += (q[en[1]] + b).tolist()
        b += len(q[en[0]])
    arbol = BVHTree.FromPolygons(todos, T)
    k = 26
    f = (np.arange(k) + .5) * math.pi * (1 + 5 ** .5)
    z = 1 - 2 * (np.arange(k) + .5) / k
    D = [V(p) for p in np.stack([np.cos(f) * np.sqrt(1 - z * z), np.sin(f) * np.sqrt(1 - z * z), z], 1) if p[2] > -.12]
    for q in piezas:
        P, T = q[en[0]], q[en[1]]
        n, a = _areas(P, T)
        c = [P[T].mean(1)]
        c += [np.einsum("ijk,j->ik", P[T], np.roll((.70, .15, .15), k)) for k in range(puntos - 1)]
        ve = np.zeros(len(T), bool)
        for i in range(len(T)):
            m = V(n[i])
            ve[i] = any(d.dot(m) > .05 and arbol.ray_cast(V(k[i] + n[i] * .003), d, 3.0)[0] is None for k in c for d in D)
        for _ in range(borde):                   # y un borde alrededor, que se mete en la rendija
            v = np.zeros(len(P), bool)
            v[T[ve]] = True
            ve = v[T].any(1)
        q["ve"] = ve
        # lo que mira a la cámara de juego vale más que lo de atrás, que sólo se ve girando el mapa
        q["area"] = float((a[ve] * np.clip(.30 + .9 * (n[ve] @ np.array((0, -.64, .77))), .16, 1)).sum())


def _fracturas(P, w, t):
    """Las dos familias de fracturas no son paralelas ni planas, pero son de los dos bloques que separan: se corre la medida, no el bloque."""
    return w + .10 * fbm(P, 1.3, 41, 2) + .10 * (t - 1.6), t + .055 * fbm(P, 1.2, 43, 2) + .05 * (w - .3)


def _partir(r, planos):
    """Dónde cae cada fractura. Los bloques que al borde del cerro quedarían chicos se juntan con el de al lado: no hay astillas."""
    h = .05
    G = np.stack(np.meshgrid(*[np.arange(x, y, h) for x, y in ((-1.55, 1.6), (-1.05, 1.5), (-.03, 2.25))], indexing="ij"), -1).reshape(-1, 3)
    s, w, t = _capa(G)
    e = _cerro(G, planos, s)
    G, s, w, t = (q[(e < .01) & (e > -HONDO)] for q in (G, s, w, t))
    jw, jt = _fracturas(G, w, t)
    sale = []
    for k, ((s0, _, _), (s1, _, _)) in enumerate(zip(CAPAS, CAPAS[1:])):
        gr = max(.8, min(1.25, (s1 - s0) / .22))                       # las capas gruesas se parten en bloques más grandes
        capa = (s >= s0) & (s < s1)
        a = -1.10 + r.uniform(0, .35)
        while a < 1.7:
            b = a + r.uniform(.46, .80) * gr
            fila = capa & (jw >= a) & (jw < b)
            cortes = [-.30 + r.uniform(0, .2)]
            while cortes[-1] < 3.75:
                cortes.append(cortes[-1] + r.uniform(.50, .92) * gr / ((s0 + s1) / 2))
            v = [float(((jt >= x) & (jt < y) & fila).sum()) * h ** 3 for x, y in zip(cortes, cortes[1:])]
            while len(v) > 1:
                i = min((q for q in range(len(v)) if v[q] > 0), key=lambda q: v[q], default=None)
                if i is None or v[i] > .011:
                    break
                j = min((q for q in (i - 1, i + 1) if 0 <= q < len(v)), key=lambda q: v[q] if v[q] > 0 else 99)
                if v[j] == 0:
                    break
                x = max(i, j)
                v[x - 1:x + 1] = [v[i] + v[j]]
                del cortes[x]
            sale += [((k, a, b, x, y), q) for x, y, q in zip(cortes, cortes[1:], v) if q > .0009]
            a = b
    return sale


def _firmes(piezas):
    """Saca los pedazos que no tocan a ningún otro ni al suelo: al construir y al caer, quedarían en el aire."""
    todos = [BVHTree.FromPolygons(*(e.tolist() for e in q["cerca"])) for q in piezas]
    caja = [(q["cerca"][0].min(0) - .012, q["cerca"][0].max(0) + .012) for q in piezas]

    def toca(i, j):
        if (caja[i][0] > caja[j][1]).any() or (caja[j][0] > caja[i][1]).any():
            return False
        return any(todos[b].find_nearest(V(p), .011)[0] is not None for a, b in ((i, j), (j, i)) for p in piezas[a]["cerca"][0])
    firmes = {i for i, c in enumerate(caja) if c[0][2] < .02}
    nuevos = set(firmes)
    while nuevos:
        nuevos = {i for i in range(len(piezas)) if i not in firmes and any(toca(i, j) for j in nuevos)}
        firmes |= nuevos
    return [q for i, q in enumerate(piezas) if i in firmes]


SEMILLA = 1201                   # de los bloques del cerro: elegida mirando la silueta
ROCA = {}                        # se esculpe una sola vez: de ahí salen la de cerca y la de lejos


def _esculpir(cerca=17500, lejos=10000):
    """Los bloques del cerro. Cada uno: su malla de cerca, la de lejos, su capa y su tono."""
    if ROCA:
        return ROCA
    planos = [_planos(p) for p in MASAS.values()]
    c, a, e1, e2 = (np.array(q) for q in (CENTRO, RUMBO, E1, E2))
    h = .024 if malla.BORRADOR else .020
    piezas = []
    for (k, w, w1, t, t1), _ in _partir(random.Random(SEMILLA), planos):
        s0, (s1, tono, dura) = CAPAS[k][0], CAPAS[k + 1]
        rm = (s0 + s1) / 2
        r = random.Random(f"{SEMILLA} {k} {w:.4f} {t:.4f}")               # cada bloque, su azar: tocar uno no cambia los demás
        az = [r.random() for _ in range(9)]
        g = np.stack(np.meshgrid(np.linspace(s0, s1, 4), np.linspace(t, t1, 7), np.linspace(w, w1, 6), indexing="ij"), -1).reshape(-1, 3)
        Q = c + a * g[:, 2:] + (e1 * np.cos(g[:, 1:2]) + e2 * np.sin(g[:, 1:2])) * g[:, :1]
        lo = np.maximum(Q.min(0) - .16, (-1.6, -1.2, -.09))
        hi = Q.max(0) + .16
        n = np.maximum(4, np.ceil((hi - lo) / h).astype(int) + 1)
        G = np.stack(np.meshgrid(*[lo[i] + np.arange(n[i]) * h for i in range(3)], indexing="ij"), -1)
        s, ww, tt = _capa(G)
        e = _cerro(G, planos, s)
        # los escalones de la capa: cada lámina se comió distinto. Van sobre lo que corta las capas, no a lo largo de ellas
        y = (s - s0) / .036 + .4 * fbm(G, 3.0, 11, 2)
        i = np.floor(y)
        paso = _suaviza(.62, 1.0, y - i)
        hz = lambda j: (np.sin(j * 127.1 + k * 311.7) * 43758.5453) % 1
        lamina = (hz(i) * (1 - paso) + hz(i + 1) * paso - .5) * .036
        gol = .010 * fbm(G, 3.2, 21 + k, 3) + .008 * fbm(G, 11, 31, 2)
        piel = e - dura - (az[0] - .5) * .060 - lamina - gol
        m = Q[np.abs(_cerro(Q, planos, _capa(Q)[0])).argmin()]
        tu = np.array((az[1] - .5, az[2] - .5, az[3] - .5)) * .30          # la cara de afuera, volcada para cualquier lado
        piel = piel + (G - m) @ tu
        jw, jt = _fracturas(G, ww, tt)
        ds = np.abs(s - rm) - (s1 - s0) / 2
        dt = (np.abs(jt - (t + t1) / 2) - (t1 - t) / 2) * s
        dw = np.abs(jw - (w + w1) / 2) - (w1 - w) / 2
        lados_ = np.maximum(np.maximum(ds, dt), dw) + RENDIJA
        ch = .010 + .016 * az[4]                                            # canto gastado: donde dos caras se juntan afuera, un chanfle
        F = np.maximum(np.maximum(piel, lados_), (piel + lados_) * .7071 + ch * .7071)
        # y los golpes: planos que le sacaron las puntas de afuera. Son los que hacen que parezca partida y no una bolsa
        Q = Q[(np.abs(_cerro(Q, planos, _capa(Q)[0]) + .06) < .10)]
        if len(Q) > 3:
            sale = np.array([_cerro(m + d, planos, _capa(m + d)[0]) - _cerro(m - d, planos, _capa(m - d)[0]) for d in np.eye(3) * .04])
            sale /= np.linalg.norm(sale) + 1e-9
            for _ in range(6):
                d = sale + np.array([r.gauss(0, .44) for _ in range(3)])
                d /= np.linalg.norm(d)
                F = np.maximum(F, G @ d - (Q @ d).max() + r.uniform(.014, .070))
        F = np.maximum(np.maximum(F, -(_cerro(G, planos, s, True) + CORTE)), .008 - _huecos(G))
        for q in ((0,), (-1,), (slice(None), 0), (slice(None), -1), (slice(None), slice(None), 0), (slice(None), slice(None), -1)):
            F[q] = np.maximum(F[q], .004)
        if (F < 0).sum() < 14:
            continue
        P, T = _malla(F, lo, h)
        trozos = sorted(_pedazos(P, T), key=lambda q: -len(q[1]))
        for P, T in trozos[:2]:
            tam = sorted(P.max(0) - P.min(0))
            if len(T) < .15 * len(trozos[0][1]) or tam[1] < .10 or tam[0] < .04 or P[:, 2].max() < .03:
                continue
            q = r.uniform(.95, 1.20)
            piezas.append(dict(P=P, T=T, k=k, tono=por(tono, (q * r.uniform(.97, 1.04), q, q * r.uniform(.95, 1.03))), s=(s0, s1), az=az))
    for q in piezas:
        q["P"], q["T"] = _simplificar(q["P"], q["T"], 700)
    _ver(piezas)
    piezas = [q for q in piezas if q["ve"].sum() > 5 and q["area"] > .004]
    suma = sum(q["area"] ** .75 for q in piezas)
    for q in piezas:
        P, T = _limpia(q["P"], q["T"][q["ve"]])
        q["cerca"] = _simplificar(P, T, max(34, int(cerca * q["area"] ** .75 / suma)))
        # de lejos se simplifica el bloque entero y recién después se le saca lo tapado: con tan pocos triángulos, un borde abierto se achicaba
        tapado = np.ones(len(q["P"]), bool)
        tapado[q["T"][q["ve"]]] = False
        q["p"], q["t"] = _simplificar(q["P"], q["T"], max(26, int(lejos * q["area"] ** .75 / suma)), tapado)
    piezas = _firmes(piezas)
    _ver(piezas, "pt", 4, 0)
    for q in piezas:
        q["lejos"] = _limpia(q["p"], q["t"][q["ve"]])
    ROCA["bloques"] = piezas
    print(f"  cerro: {len(piezas)} bloques, {sum(len(q['cerca'][1]) for q in piezas)} y {sum(len(q['lejos'][1]) for q in piezas)} triángulos", flush=True)
    return ROCA


def _normales(P, T, angulo=38):
    """Una normal por esquina: promedia sólo las caras vecinas que forman poco ángulo, así las aristas quedan vivas."""
    n, a = _areas(P, T)
    vec = [[] for _ in P]
    for i, t in enumerate(T):
        for v in t:
            vec[v].append(i)
    lim, N = math.cos(math.radians(angulo)), np.zeros((len(T), 3, 3))
    for i, t in enumerate(T):
        for j, v in enumerate(t):
            w = np.array(vec[v])
            w = w[n[w] @ n[i] > lim]
            N[i, j] = (n[w] * a[w, None]).sum(0)
    return N / np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9), n


def _umbria(p):
    """La roca que queda justo detrás del cartel, vista con la cámara de juego, es más oscura: contra ella se recorta el paño, también el amarillo."""
    x, sube = p[0], .643 * p[2] + .766 * p[1]
    return 1 - .26 * float(_suaviza(-.50, -.10, x) * _suaviza(.20, .42, sube) * _suaviza(1.25, .95, sube))


def bloque(m, q):
    """Un bloque del cerro: en lo que corta las capas, la franja «veta» acostada con ellas y corrida igual en toda la capa; a lo largo, «roca»."""
    P, T = q["lejos" if malla.BAJO else "cerca"]
    N, n = _normales(P, T)
    s, w, t = _capa(P)
    cen = P[T].mean(1)
    rad = cen - np.array(CENTRO)
    rad = rad - (rad @ np.array(RUMBO))[:, None] * np.array(RUMBO)
    rad /= np.linalg.norm(rad, axis=1, keepdims=True)
    tan = np.cross(np.array(RUMBO), rad)
    area, propia = _areas(P, T)[1][:, None], n
    n = n * area
    for _ in range(3):                                # con la normal de las vecinas: si no, el cambio de una franja a otra queda a triángulos
        v = np.zeros(P.shape)
        for j in range(3):
            np.add.at(v, T[:, j], n)
        n = v[T].sum(1)
        n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9) * area
    n = n / area

    def hacia(n, corte):
        ns, na, nt = (n * rad).sum(1), n @ np.array(RUMBO), (n * tan).sum(1)
        return np.where(np.abs(ns) > corte, np.where(ns > 0, 4, 5), np.where(np.abs(na) > np.abs(nt), np.where(na > 0, 0, 1), np.where(nt > 0, 2, 3)))
    lado = hacia(n, .78)
    ejes = np.stack([propia @ np.array(RUMBO), -(propia @ np.array(RUMBO)), (propia * tan).sum(1), -(propia * tan).sum(1), (propia * rad).sum(1), -(propia * rad).sum(1)])
    lado = np.where(ejes[lado, np.arange(len(T))] < .45, hacia(propia, .70), lado)          # si ahí el dibujo quedaría estirado, manda la suya
    s0, s1 = q["s"]
    az = q["az"]
    espejo = az[8] < .5
    va, ra = REG["veta"][2] / PX, REG["veta"][3] / PX
    arco = t * (s0 + s1) / 2
    for c in range(6):
        ts = np.nonzero(lado == c)[0]
        if not len(ts):
            continue
        vs = np.unique(T[ts])
        a, b = {0: (arco, s), 1: (arco, s), 2: (w, s), 3: (w, s), 4: (arco * 1.7, w), 5: (arco * 1.7, w)}[c]
        a0, b0 = a[vs].min(), b[vs].min()
        la, lb = a[vs].max() - a0, b[vs].max() - b0
        # en la cara de la losa, «roca» más chica que lo normal: a su tamaño quedaba borrosa, y con las hebras de «veta» la losa parecía un tronco
        reg, W, H = ("veta", va, ra) if c < 4 else ("roca", REG["roca"][2] / PX, REG["roca"][3] / PX)
        ea, eb = min(1, (W - .02) / max(la, 1e-6)), min(1, (H - .02) / max(lb, 1e-6))
        ua = .01 + (az[5] if c % 2 else az[6]) * max(0, W - .02 - la * ea)
        if c < 4:                                        # la misma altura de la franja en toda la capa: los hilos siguen de un bloque al otro
            hz = math.sin(q["k"] * 57.3 + 1.1) * .5 + .5
            vb = .012 + hz * max(0, H - .024 - (s1 - s0) - .10) + max(0, b0 - s0 + .05) * (1 if eb == 1 else 0)
            vb = min(vb, H - .010 - lb * eb)
        else:
            vb = .01 + az[7] * max(0, H - .02 - lb * eb)
        tono = q["tono"] if c < 4 else por(q["tono"], (.78, .72, .68))
        hechos = {}
        for i in ts:
            ids = []
            for j in range(3):
                v = T[i, j]
                clave = (v, *(np.round(N[i, j] * 12).astype(int)))
                if clave not in hechos:
                    hechos[clave] = m.vert(P[v], N[i, j], uvr(reg, ua + (a0 + la - a[v] if espejo else a[v] - a0) * ea, vb + (b[v] - b0) * eb), por(tono, _umbria(P[v])))
                ids.append(hechos[clave])
            m.tri(*ids)


@pieza
def penasco(m):
    for q in _esculpir()["bloques"]:
        bloque(m, q)


@pieza
def corazon(m):
    """Lo de adentro del cerro, de roca oscura: es donde apoyan los bloques, lo que se ve por la grieta y lo que queda si el cerro se cae."""
    planos = [_planos(p) for p in MASAS.values()]
    h = .055
    G = np.stack(np.meshgrid(*[np.arange(a, b, h) for a, b in ((-1.6, 1.65), (-1.0, 1.6), (-.12, 2.2))], indexing="ij"), -1)
    F = _cerro(G, planos, None, True)
    F = np.maximum(F + CORTE + .016, -np.maximum(_grieta(G, 9), -F - .42))      # la grieta termina adentro, en roca: hasta el suelo se veía el pasto
    F[:, :, 0] = .02
    P, T = _malla(F, np.array((-1.6, -1.0, -.12)), h)
    todo = len(T)
    for P, T in _pedazos(P, T):                       # el socavón y la grieta lo parten en dos; las migas no van
        if len(T) > .06 * todo:
            P, T = _simplificar(P, T, max(40, int((230 if malla.BAJO else 460) * len(T) / todo)))
            N, n = _normales(P, T)
            u0, v0 = m.r.uniform(.2, 1.2), .02
            for i, t in enumerate(T):
                e = 0 if abs(n[i][0]) < .7 else 1
                m.cara([P[j] for j in t], [uvr("roca", u0 + P[j][e] * .5 + .8, v0 + (2.3 - P[j][2]) * .27) for j in t], n[i], (.20, .175, .155), normales=[V(q) for q in N[i]])


# ---------- piedras sueltas ----------
def cascote(m, c, r, tono=1.0, reg="veta", achata=.72, puntos=11, giro=None):
    """Un pedazo de roca partida: el casco de unos puntos al azar, de caras planas y cantos vivos. Queda apoyado en c."""
    k = max(7, puntos - 3) if malla.BAJO else puntos
    az = random.Random(m.r.random())
    pts = []
    for i in range(puntos):
        z = 1 - 2 * (i + .5) / puntos
        f = i * 2.39996 + az.uniform(-.5, .5)
        q = V((math.cos(f) * math.sqrt(1 - z * z), math.sin(f) * math.sqrt(1 - z * z), z)) * az.uniform(.78, 1.12)
        pts.append(q)
    R = Matrix.Rotation(az.uniform(0, 6.28), 3, 'Z') @ Matrix.Rotation(az.uniform(-.35, .35), 3, 'X') @ Matrix.Diagonal((az.uniform(.95, 1.35), az.uniform(.75, 1.0), achata * az.uniform(.8, 1.15)))
    if giro is not None:
        R = giro @ R
    pts = [R @ p * r for p in pts[:k]]
    z0 = min(p.z for p in pts)
    bm = bmesh.new()
    for p in pts:
        bm.verts.new(p)
    bmesh.ops.convex_hull(bm, input=bm.verts)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.verts.index_update()
    W, H = REG[reg][2] / PX, REG[reg][3] / PX
    u0, v0 = az.uniform(r * 1.6, max(r * 1.61, W - r * 1.6)), az.uniform(min(H / 2, r * 1.5), max(H / 2, H - r * 1.5))
    t = por(terna(tono), az.uniform(.86, 1.14))
    c = V(c) - ARRIBA * z0
    for f in sorted(bm.faces, key=lambda f: tuple(round(e, 5) for e in f.calc_center_median())):
        q = [v.co.copy() for v in f.verts]
        n = (q[1] - q[0]).cross(q[2] - q[0])
        n = n if n.dot(f.calc_center_median()) > 0 else -n
        if n.normalized().z < -.6 and z0 + f.calc_center_median().z < r * .3 and m.M == Matrix.Identity(4) and c.z < .05:
            continue                                          # la cara que apoya en la tierra
        a = n.normalized().cross(ARRIBA if abs(n.normalized().z) < .8 else V((1, 0, 0))).normalized()
        b = n.normalized().cross(a)
        m.cara([p + c for p in q], [uvr(reg, min(W - .004, max(.004, u0 + p.dot(a))), min(H - .004, max(.004, v0 + p.dot(b)))) for p in q], n, t)
    bm.free()


DERRUMBE = [      # este, sur, radio, tono, cuánto de chata: lo que se cayó del cerro. Lo grande quedó contra la pared y lo chico rodó
    (-1.32, .56, .120, 0, .7), (-.42, .60, .085, 1, .8), (-.49, .49, .050, 0, .8), (-1.17, .66, .060, 2, .7), (-1.48, .44, .055, 1, .7), (1.46, .42, .090, 0, .8), (1.50, .16, .055, 2, .7),
    (1.47, .64, .055, 1, .8), (-.36, .80, .040, 2, .8), (.12, .77, .050, 0, .8), (-1.46, .68, .045, 0, .8), (1.49, -.22, .085, 0, .6), (1.45, -.72, .14, 0, .6), (1.22, -1.18, .16, 2, .55),
    (.85, -1.46, .09, 0, .6), (.45, -1.46, .13, 0, .55), (-.30, -1.46, .15, 1, .6), (-.72, -1.42, .10, 2, .7), (-1.12, -1.30, .16, 0, .55), (-1.50, -.86, .12, 2, .6), (-1.53, -.42, .050, 0, .7),
    (1.33, 1.18, .042, 0, .8), (.70, 1.32, .032, 2, .8), (-.18, 1.36, .040, 0, .8), (1.05, 1.24, .028, 1, .8), (-1.49, .80, .034, 2, .8), (1.02, -1.40, .06, 0, .8), (.10, -1.52, .05, 2, .8), (-.38, 1.38, .026, 1, .8)]


@pieza
def derrumbe(m):
    for i, (x, z, r, t, ch) in enumerate(DERRUMBE):
        m.sembrar(f"cascote{i}")
        if malla.BAJO and r < .035:
            continue
        cascote(m, S(x, z, -r * .10), r, (CLARA, PIZARRA, MEDIA)[t], "veta" if r > .045 else "roca", ch, 14 if r > .08 else 9)


@pieza
def yuyos(m):
    for x, z, k, h in ((-1.42, .32, 4, .10), (-.36, .74, 3, .08), (1.42, .27, 5, .11), (1.42, -.05, 4, .11), (-1.46, -.10, 5, .12), (-1.30, -.95, 5, .12), (.65, -1.46, 5, .12), (.10, -1.46, 4, .10), (1.38, -.95, 4, .11), (-.72, -1.30, 4, .11)):
        for _ in range(k):
            ob.yuyo(m, S(x + m.r.uniform(-.09, .09), z + m.r.uniform(-.06, .06)), h * m.r.uniform(.7, 1.2), 5)


# ---------- la boca ----------
def _en_boca(u, z, prof=0.0):
    """Un punto de la boca: a lo ancho desde el medio, alto y para adentro."""
    c, e, n, _ = _boca()
    return c + e * u - n * prof + ARRIBA * z


@pieza
def boca(m):
    """El entibado: marcos de troncos escuadrados que se meten en el cerro, cada uno con su dintel apoyado en los postes."""
    _, e, n, w = _boca()
    p = _en_boca
    for prof, ancho, alto, g, inc in ((0, w / 2, .90, .100, .02), (.42, w / 2 + .01, .97, .085, .0), (.70, w / 2 - .02, .90, .075, .01), (.93, w / 2 - .03, .86, .070, .0)):
        for s in (-1, 1):
            m.viga(p(s * (ancho + inc), -.04, prof), p(s * ancho, alto, prof), g, g * .95, arriba=n, tono=m.r.uniform(.80, 1.05), segs=2, combado=.006, bisel=.2)
        vuelo = .15 if prof == 0 else .06
        m.viga(p(-ancho - vuelo, alto + g * .55 + .002, prof), p(ancho + vuelo, alto + g * .55 - .004, prof), g * 1.05, g * 1.1, tono=m.r.uniform(.85, 1.05), segs=2, combado=.005, bisel=.2)
    for s in (-1, 1):                              # cuñas y tornapuntas del primer marco
        m.viga(p(s * (w / 2 - .055), .70, .0), p(s * (w / 2 - .20), .893, .0), .040, .045, arriba=n, tono=.95, bisel=.15)
    m.cara([p(-w / 2 - .02, -.02, .985), p(w / 2 + .02, -.02, .985), p(w / 2 + .02, 1.02, .985), p(-w / 2 - .02, 1.02, .985)], [uvr("hueco", .1, .05)] * 4, n, (.6, .6, .6))


@pieza
def costados_boca(m):
    """Las tablas de los dos costados, acostadas contra los postes por afuera, hasta la roca."""
    _, e, n, w = _boca()
    for s in (-1, 1):
        z = .02
        while z < .84:
            a = m.r.uniform(.095, .135)
            g = m.r.uniform(-.012, .012)
            if not (s < 0 and .60 < z < .66):
                m.tabla(_en_boca(s * (w / 2 + .085 - .018 * z), z + a / 2, -.045 + m.r.uniform(-.02, .02)), _en_boca(s * (w / 2 + .084 - .018 * z), z + a / 2 + g, .50), a - .006, .020, e * s, por(PARDA, m.r.uniform(.72, .98)), rota=.03 if m.r.random() < .3 else 0)
            z += a


@pieza
def techo_boca(m):
    """El techito: tablas anchas y torcidas que bajan hacia el frente, con dos palos y piedras para que no se vuelen. Las pares apoyan en los dos primeros
    dinteles y las impares, montadas sobre ellas."""
    _, e, n, w = _boca()
    p = _en_boca
    x = w / 2 + .135
    z = lambda prof: 1.0125 + .0510 * prof / .42            # el filo de arriba de esos dos dinteles
    g, k = .024, 8
    for i in range(k):
        u = -x + 2 * x * (i + .5) / k
        a, b = -.046 + m.r.uniform(0, .016), .50 + m.r.uniform(-.03, .05)
        sube = g / 2 + (g if i % 2 else 0) + m.r.uniform(0, .002)
        m.tabla(p(u + m.r.uniform(-.008, .008), z(b) + sube, b), p(u + m.r.uniform(-.010, .010), z(a) + sube, a), 2 * x / k * (1.14 if i % 2 else 1.0), g, ARRIBA + n * .1, por(PARDA, m.r.uniform(.86, 1.18)), rota=.04 if i in (2, 5) else 0, segs=2, comba=.002)
    for prof, q in ((-.01, .02), (.30, -.03)):
        m.tubo(p(-x - .02, z(prof - q) + 2 * g + .017, prof - q), p(x + .03, z(prof + q) + 2 * g + .015, prof + q), .017, .014, 6, combado=.004, tono=1.0)
    for u, prof, r in ((-.24, .12, .040), (.20, .19, .046), (.05, .06, .030)):
        cascote(m, p(u, z(prof) + 1.3 * g, prof), r, MEDIA, "roca", .7, 9)


@pieza
def chapa_reino(m):
    """La tabla del color del reino, clavada en la cara del dintel entre dos listones."""
    _, e, n, w = _boca()
    a, b = _en_boca(-.265, .967, -.0635), _en_boca(.265, .962, -.0635)
    m.tabla(a, b, .135, .018, n, 1.25, x=1.0)
    for s, q in ((-1, a), (1, b)):
        m.viga(q + e * s * .017 + n * .005 - ARRIBA * .082, q + e * s * .017 + n * .005 + ARRIBA * .082, .030, .028, arriba=n, tono=.62, bisel=.15)


# ---------- el cartel ----------
ALTO_CARTEL = 2.42, 2.28


@pieza
def cartel(m):
    """Dos postes altos clavados en la tierra, calzados con piedras, y el marco, atado por delante."""
    a, b = CARTEL
    d = (b - a).normalized()
    n = d.cross(ARRIBA)
    ha, hb = ALTO_CARTEL
    for q, h in ((a, ha), (b, hb)):
        m.viga(q - ARRIBA * .06, q + ARRIBA * h + d * m.r.uniform(-.015, .015), .088, .084, arriba=n, tono=m.r.uniform(.62, .74), segs=3, combado=.010, bisel=.2, afinar=.90)
        for i in range(4):
            g = m.r.uniform(0, 1) + i * 1.6
            cascote(m, q + V((math.cos(g), math.sin(g), 0)) * .092 - ARRIBA * .012, m.r.uniform(.036, .050), MEDIA, "roca", .8, 8)
    for za, zb in ((ha - .12, hb - .12), (ha - .76, hb - .76)):
        m.viga(a - d * .12 + n * .077 + ARRIBA * za, b + d * .12 + n * .077 + ARRIBA * zb, .064, .078, tono=m.r.uniform(.66, .80), segs=3, combado=.007, bisel=.2)
        e = (b + ARRIBA * zb - a - ARRIBA * za).normalized()
        G = e.to_track_quat('Z', 'Y').to_matrix()
        for q, z in ((a, za), (b, zb)):            # la atadura, de soga clara: vueltas a los dos lados del poste, y cruzada por delante
            for s in (-1, 1):
                for k in range(1 if malla.BAJO else 2):
                    m.torno(q + n * .077 + ARRIBA * z + e * s * (.062 + .021 * k), [(.050, -.010), (.057, -.005), (.057, .005), (.050, .010)], 9, "cuerda", m.r.uniform(.66, .82), giro=G)
            for sg in (-1, 1) if not malla.BAJO else ():
                u, v = d * .050, ARRIBA * .046
                m.tubo(q + n * .118 + ARRIBA * z - u - v * sg, q + n * .118 + ARRIBA * z + u + v * sg, .010, n=6, reg="cuerda", tono=.76)


@pieza
def pano_cartel(m):
    """El paño del reino, tirante en el marco: atado arriba y abajo con soga, con las arrugas que salen de cada atadura y una panza al medio."""
    a, b = CARTEL
    d = (b - a).normalized()
    n = d.cross(ARRIBA)
    ha, hb = ALTO_CARTEL
    L = (b - a).length
    x0, x1 = .070, L - .070
    nu, nv = (12, 4) if malla.BAJO else (30, 9)
    lazos = 8
    lw, lh = REG["manto"][2] / PX, REG["manto"][3] / PX
    u0, sem = [m.r.uniform(.02, lw - .60) for _ in range(2)], m.r.uniform(0, 40)

    def f(i, j, lado=0):
        s, q = i / nu, j / nv                       # q: 0 arriba, 1 abajo
        x = x0 + (x1 - x0) * s
        fr = abs(((s * lazos) % 1) - .5) * 2        # 1 en la atadura, 0 entre dos
        cae = .022 * (1 - fr) ** 1.5
        arr = ha + (hb - ha) * x / L - .185 - cae * (1 - q) - q * (.51 - cae)
        pan = math.sin(math.pi * q) * math.sin(math.pi * min(1, s * 1.02))
        plie = .010 * math.cos(2 * math.pi * s * lazos) * (abs(1 - 2 * q) ** 1.6) + .012 * ruido((x * 3.2, q * 1.6, sem), 1.0, 2) + .005 * ruido((x * 9, q * 4, sem), 1.0, 4)
        fuera = .062 + .030 * pan + plie - .007 * max(0, 1 - abs(s - .5) * 28)
        k = (1.0 + 7.0 * plie - .10 * (1 - q) ** 6 + .05 * pan) * (.80 if i * 2 == nu else 1)
        return a + d * x + ARRIBA * arr + n * fuera, uvr("manto", u0[lado] + .53 * q, .02 + (x1 - x0) * (s - .5 * lado)), (k, k, k)
    mitad = nu // 2                                  # dos anchos de tela, cosidos al medio
    for lado in (0, 1):
        m.grilla(lambda i, j: f(i + lado * mitad, j, lado), mitad, nv, hacia=n)
        e = 1 if malla.BAJO else 3
        fila = lambda j: round(j * nv / (nv if malla.BAJO else 4))
        m.grilla(lambda i, j: (lambda p, uv, c: (p - n * .005, uv, por(c, .72)))(*f(i * e + lado * mitad, fila(j), lado)), mitad // e, nv if malla.BAJO else 4, hacia=-n)
    if malla.BAJO:
        return
    for i in range(lazos + 1):                      # los lazos: del ojal al palo del marco
        for q, sube in ((0, 1), (1, -1)):
            p = f(min(nu - .4, max(.4, i / lazos * nu)), q * nv)[0]
            m.tubo(p + ARRIBA * sube * -.012 + n * .004, p + ARRIBA * sube * .050 + n * .058, .0065, n=5, reg="cuerda", tono=1.0)


# ---------- la vía ----------
def _via(n=6):
    q = [S(x, z) for x, z in EJE]
    q = [q[0] * 2 - q[1]] + q + [q[-1] * 2 - q[-2]]
    r = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        for k in range(n):
            t = k / n
            r.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    r.append(q[-2])
    L = [0.0]
    for a, b in zip(r, r[1:]):
        L.append(L[-1] + (b - a).length)
    return r, L


def _lugar_via(x, via=[]):
    """El punto de la vía a esa distancia del principio, y para dónde corre."""
    if not via:
        via.extend(_via(12))
    r, L = via
    x = min(max(x, 0), L[-1] - 1e-6)
    k = max(0, next(i for i in range(1, len(L)) if L[i] >= x) - 1)
    p = r[k].lerp(r[k + 1], (x - L[k]) / (L[k + 1] - L[k]))
    a, b = r[max(0, k - 1)], r[min(len(r) - 1, k + 2)]
    return p, (b - a).normalized(), L[-1]


DURMIENTE, RIEL = .030, .040


@pieza
def durmientes(m):
    """Troncos hachados a lo ancho de la vía, cada uno como cayó."""
    T = _lugar_via(0)[2]
    x = .06
    while x < T - .02:
        p, t, _ = _lugar_via(x)
        w = V((-t.y, t.x, 0))
        g = m.r.uniform(-.06, .06)
        e = (w + t * g).normalized()
        la = m.r.uniform(.165, .195)
        m.viga(p - e * la + ARRIBA * .012, p + e * (la + m.r.uniform(-.02, .02)) + ARRIBA * .012, m.r.uniform(.050, .066), DURMIENTE + .012, tono=m.r.uniform(.60, .92), bisel=.22)
        x += m.r.uniform(.105, .135)


@pieza
def rieles(m):
    """Barras de hierro lustradas por las ruedas: lo más claro de la mina. Van en tramos, a tope, clavadas a los durmientes."""
    T = _lugar_via(0)[2]
    z0, z1 = DURMIENTE + .003, DURMIENTE + .003 + RIEL
    a = .024
    for s in (-1, 1):
        x = .0
        while x < T - .05:
            x1 = min(T, x + m.r.uniform(.42, .60))
            if T - x1 < .2:
                x1 = T
            k = max(1, round((x1 - x) / (.11 if malla.BAJO else .055)))
            u0, tono = m.r.uniform(.02, .60), m.r.uniform(2.7, 3.1)
            filas = [[] for _ in range(4 if malla.BAJO else 6)]
            for i in range(k + 1):
                p, t, _ = _lugar_via(x + .003 + (x1 - x - .006) * i / k)
                w = V((-t.y, t.x, 0))
                c = p + w * s * TROCHA
                perfil = [(-a, z0), (-a, z1), (a, z1), (a, z0)] if malla.BAJO else [(-a, z0), (-a, z1 - .006), (-a + .006, z1), (a - .006, z1), (a, z1 - .006), (a, z0)]
                for f, (q, z) in zip(filas, perfil):
                    f.append(c + w * q + ARRIBA * z)
            lar = (x1 - x) / k
            for j in range(len(filas) - 1):
                arriba_ = abs(filas[j][0].z - filas[j + 1][0].z) < .001
                for i in range(k):
                    q = [filas[j][i], filas[j][i + 1], filas[j + 1][i + 1], filas[j + 1][i]]
                    n = (q[1] - q[0]).cross(q[3] - q[0]).normalized()
                    cen = _lugar_via(x + lar * (i + .5))[0]
                    fuera = ARRIBA if arriba_ else (q[0] + q[2]) / 2 - V((0, 0, .02)) - (cen + V((-_lugar_via(x + lar * (i + .5))[1].y, _lugar_via(x + lar * (i + .5))[1].x, 0)) * s * TROCHA)
                    n = n if n.dot(fuera) > 0 else -n
                    v = .075 + .012 * j
                    m.cara(q, [uvr("acero", u0 + lar * i, v), uvr("acero", u0 + lar * (i + 1), v), uvr("acero", u0 + lar * (i + 1), v + .034), uvr("acero", u0 + lar * i, v + .034)], n, terna(tono * (1 if arriba_ else .55)))
            for p, t in ((_lugar_via(x + .003)[:2], -1), (_lugar_via(x1 - .003)[:2], 1)) if not malla.BAJO else ():
                w = V((-p[1].y, p[1].x, 0))
                c = p[0] + w * s * TROCHA
                m.cara([c + w * q + ARRIBA * z for q, z in ((-a, z0), (a, z0), (a, z1 - .006), (-a, z1 - .006))], [uvr("acero", .1, .1), uvr("acero", .13, .1), uvr("acero", .13, .07), uvr("acero", .1, .07)], p[1] * t, terna(.7))
            x = x1


# ---------- la vagoneta ----------
@pieza
def rueda_hierro(m, c, eje, r=.072):
    """Rueda de hierro con rayos, como las de la lámina."""
    c, eje = V(c), V(eje).normalized()
    R = eje.to_track_quat('Z', 'Y').to_matrix()
    if malla.BAJO:
        m.torno(c, [(.012, .014), (r * .74, .010), (r, .012), (r, -.012), (r * .74, -.010), (.012, -.014)], 14, "hierro", 1.0, giro=R)
        return
    m.torno(c, [(r * .76, -.013), (r * .98, -.015), (r, -.012), (r, .012), (r * .98, .015), (r * .76, .013), (r * .76, -.013)], 14, "hierro", HIERRO, giro=R)
    m.torno(c, [(.004, -.024), (.020, -.022), (.022, .022), (.004, .026)], 8, "hierro", 1.1, giro=R)
    for i in range(6):
        d = R @ V((math.cos(i * math.pi / 3 + .2), math.sin(i * math.pi / 3 + .2), 0))
        m.viga(c + d * .021, c + d * r * .765, .011, .014, arriba=eje, bisel=0, caps=False, reg="hierro", tono=1.0)


VAGONETA = .735           # a qué distancia del principio de la vía está


@pieza
def vagoneta(m):
    """La caja de tablas, más ancha arriba que abajo, sobre dos ejes de hierro, con sus esquineros y el borde gastado."""
    p, t, _ = _lugar_via(VAGONETA)
    w = V((-t.y, t.x, 0))
    piso = DURMIENTE + .003 + RIEL
    r = .072
    for s in (-1, 1):
        c = p + t * s * .135 + ARRIBA * (piso + r + .001)
        m.tubo(c - w * (TROCHA - .026), c + w * (TROCHA - .026), .013, n=6, reg="hierro", tono=.9)
        for q in (-1, 1):
            rueda_hierro(m, c + w * q * TROCHA, w * q, r)
    z0 = piso + r + .018
    for q in (-1, 1):
        m.viga(p + w * q * .062 - t * .215 + ARRIBA * (z0 + .020), p + w * q * .062 + t * .215 + ARRIBA * (z0 + .020), .040, .038, tono=.75, bisel=.15)
    zb, za = z0 + .044, z0 + .335                    # el piso de la caja y el borde de arriba
    abajo, arriba_ = (.185, .112), (.285, .205)
    esq = lambda f, a, b: p + t * a * (abajo[0] + (arriba_[0] - abajo[0]) * f) + w * b * (abajo[1] + (arriba_[1] - abajo[1]) * f) + ARRIBA * (zb + (za - zb) * f)
    m.cara([esq(.10, a, b) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("tabla", .1, .05), uvr("tabla", .4, .05), uvr("tabla", .4, .25), uvr("tabla", .1, .25)], ARRIBA, (.5, .45, .4))
    for (a0, b0), (a1, b1) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
        n = ((t * (a0 + a1) + w * (b0 + b1)) - ARRIBA * .7).normalized()
        k = 3
        for i in range(k):
            f = (i + .5) / k
            u, v = esq(f, a0, b0), esq(f, a1, b1)
            e = (v - u).normalized()
            m.tabla(u + e * .010, v - e * .010, (za - zb) / k / .86 - .004, .018, n, por((1.22, .92, .62), m.r.uniform(.84, 1.10)), segs=1, dorso=True)
    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):            # los esquineros, por afuera
        o = (t * a + w * b).normalized() * .020
        m.viga(esq(-.05, a, b) + o, esq(1.04, a, b) + o, .036, .034, arriba=t * a + w * b, tono=.72, bisel=.2)
    for (a0, b0), (a1, b1) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):      # y el borde de arriba
        u, v = esq(1.0, a0, b0), esq(1.0, a1, b1)
        e = (v - u).normalized()
        m.viga(u + e * .034 + ARRIBA * .016, v - e * .034 + ARRIBA * .016, .036, .026, tono=m.r.uniform(1.15, 1.4), bisel=.2)
    for s in (-1, 1):                                          # los ganchos
        q = p + t * s * .222 + ARRIBA * (z0 + .020)
        m.viga(q - w * .085, q + w * .085, .014, .030, reg="hierro", bisel=0, tono=1.0)
        m.viga(q + t * s * .008, q + t * s * .055, .020, .014, reg="hierro", bisel=0, tono=1.1)


@pieza
def carga(m):
    """Mineral recién picado, en montón, asomando por arriba del borde."""
    p, t, _ = _lugar_via(VAGONETA)
    w = V((-t.y, t.x, 0))
    z = DURMIENTE + RIEL + .072 + .044 + .175

    def monton(i, j):                               # lo menudo, abajo: por entre los pedazos no se ve el piso de la caja
        a, b = i / 4 * 2 - 1, j / 3 * 2 - 1
        return p + t * a * .235 + w * b * .158 + ARRIBA * (z - .035 + .060 * (1 - a * a) * (1 - b * b) + m.r.uniform(-.008, .008)), uvr("mena", .1 + .5 * i / 4, .02 + .2 * j / 3), (.95, .94, .92)
    m.grilla(monton, 4, 3)
    for a, b, h, r in ((-.18, -.09, .000, .080), (-.17, .08, .000, .078), (-.03, -.10, .005, .082), (-.02, .10, .010, .080), (.12, -.09, .005, .078), (.13, .09, .000, .080), (.215, .0, .000, .066), (-.24, .0, .000, .060),
                       (-.12, .0, .085, .084), (.05, .02, .095, .090), (.15, -.02, .070, .066), (-.03, -.05, .165, .062), (.06, .05, .180, .050)):
        cascote(m, p + t * a + w * b + ARRIBA * (z + h), r, (1.6, 1.58, 1.55), "mena", .85, 11)


# ---------- la entrada chica ----------
@pieza
def entrada_chica(m):
    """Por donde salen los rieles, a la izquierda: dos postes, un dintel y un techo de tablas que baja hacia el frente."""
    x0, x1, zf, za = -1.45, -1.06, .22, -.16
    for x in (x0, x1):
        m.viga(S(x, zf, -.04), S(x, zf, .50), .058, .056, arriba=V((0, 1, 0)), tono=m.r.uniform(.75, .95), segs=2, combado=.004)
    m.viga(S(x0 - .06, zf, .532), S(x1 + .06, zf, .528), .058, .060, tono=.85, bisel=.2)
    m.viga(S(x0 - .05, za, .690), S(x1 + .05, za, .694), .050, .054, tono=.75, bisel=.2)
    for x in (x0, x1):
        m.viga(S(x, za, -.04), S(x, za, .662), .052, .050, arriba=V((0, 1, 0)), tono=.7)
    k = 6
    for i in range(k):
        x = x0 - .05 + (x1 - x0 + .10) * (i + .5) / k
        s = .008 if i % 2 else 0
        m.tabla(S(x + m.r.uniform(-.01, .01), za - .08 + m.r.uniform(-.03, .02), .760 + s), S(x + m.r.uniform(-.012, .012), zf + .13 + m.r.uniform(-.03, .04), .531 + s), (x1 - x0 + .10) / k * (1.08 if i % 2 else .98), .022, S(0, .5, 1), por(VIEJA, m.r.uniform(.80, 1.15)), rota=.03 if i == 3 else 0)
    m.tubo(S(x0 - .08, .12, .634), S(x1 + .07, .10, .646), .014, .012, 6, combado=.004, tono=1.0)
    cascote(m, S(-1.28, .02, .672), .036, MEDIA, "roca", .7, 9)
    for x, s in ((x0, -1), (x1, 1)):
        z = .03
        while z < .46:
            a = m.r.uniform(.10, .14)
            m.tabla(S(x + s * .038, zf + .03, z + a / 2), S(x + s * .037, za - .02, z + a / 2 + m.r.uniform(-.01, .01)), a - .006, .016, V((s, 0, 0)), por(PARDA, m.r.uniform(.66, .92)))
            z += a
    m.cara([S(x0, za - .03, -.02), S(x1, za - .03, -.02), S(x1, za - .03, .68), S(x0, za - .03, .68)], [uvr("hueco", .1, .05)] * 4, S(0, 1), (.7, .7, .7))


# ---------- lo que se usa ----------
@pieza
def canasto(m, c, r=.085, h=.135, carga_=5):
    """Canasto de duelas, más ancho arriba, con dos aros y lleno de mineral: los de la lámina."""
    c = V(c)
    k = 7 if malla.BAJO else 13
    for i in range(k):
        a0, a1 = 2 * math.pi * (i + .03) / k, 2 * math.pi * (i + .97) / k
        t = m.r.uniform(.62, .95)
        alto = h + (m.r.uniform(-.004, .010) if not malla.BAJO else 0)
        q = [c + V((math.cos(a) * rr, math.sin(a) * rr, z)) for a, rr, z in ((a0, r * .74, 0), (a1, r * .74, 0), (a1, r, alto), (a0, r, alto))]
        d = V((math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), -.2))
        u, v = m.r.uniform(.1, 3), m.r.randrange(10) * 22 / PX + .004
        uv = [uvr("tabla", u, v), uvr("tabla", u, v + .036), uvr("tabla", u + h, v + .036), uvr("tabla", u + h, v)]
        m.cara(q, uv, d, (t * 1.05, t * .88, t * .74))
        m.cara([e - d.normalized() * .010 for e in q], uv, -d, (t * .5, t * .45, t * .4))
    for z in (.22, .76):
        rr = r * (.74 + .26 * z)
        m.torno(c + ARRIBA * h * z, [(rr, -.010), (rr + .006, -.007), (rr + .007, .007), (rr + .002, .010)], 13, "hierro", .9)      # 13 siempre: de lejos torno() los deja en 7, como las duelas
    for i in range(carga_):
        a = 2.4 * i + .4
        rr = 0 if i == carga_ - 1 else r * .46
        cascote(m, c + V((math.cos(a) * rr, math.sin(a) * rr, h * (.62 if rr else .92))), r * (.42 if rr else .46), (1.8, 1.77, 1.72), "mena", .9, 10)


@pieza
def canastos(m):
    canasto(m, S(1.17, .80), .092, .150)
    canasto(m, S(1.30, .98), .080, .125)
    for x, z, r in ((1.12, 1.00, .044), (1.40, .83, .036), (1.20, 1.10, .030)):
        cascote(m, S(x, z, -.004), r, (1.7, 1.67, 1.62), "mena", .85, 10)


@pieza
def pico(m, pie, arriba, plano, luz=.19):
    """Un pico: cabo de fresno y hierro curvo de dos puntas. plano = para dónde apunta una de las puntas."""
    pie, arriba = V(pie), V(arriba)
    e = (arriba - pie).normalized()
    m.tubo(pie, arriba, .0135, .0115, 7, tono=1.45, segs=2, combado=.004)
    a = V(plano) - e * e.dot(V(plano))
    a.normalize()
    b = e.cross(a)
    c = arriba - e * .035
    m.bloque(c, (.040, .034, .044), "hierro", .005, base=Matrix((a, b, e)).transposed().to_4x4(), tono=1.25)
    for s in (-1, 1):
        q = [c + a * s * .019, c + a * s * luz * .55 - e * .014, c + a * s * luz - e * .062]
        m.viga(q[0], q[1], .024, .030, arriba=e, reg="acero", tono=1.05, bisel=.15, afinar=.82, caps=False)
        m.viga(q[1], q[2], .020, .025, arriba=e, reg="acero", tono=1.30, bisel=.15, afinar=.25)


@pieza
def pala(m, pie, arriba, cara):
    pie, arriba = V(pie), V(arriba)
    e = (arriba - pie).normalized()
    n = V(cara) - e * e.dot(V(cara))
    n.normalize()
    a = e.cross(n)
    m.tubo(pie + e * .150, arriba, .011, .010, 6, tono=1.4, segs=2, combado=.004)
    for s in (1, -1):
        m.cara([pie + n * .006 * s - a * .030, pie + n * .006 * s + a * .030, pie + e * .09 + n * .006 * s + a * .052, pie + e * .155 + n * .006 * s + a * .042, pie + e * .155 + n * .006 * s - a * .042, pie + e * .09 + n * .006 * s - a * .052],
               [uvr("acero", .2 + y, .10 + x) for x, y in ((-.03, 0), (.03, 0), (.05, .09), (.04, .155), (-.04, .155), (-.05, .09))], n * s, terna(.95))


@pieza
def herramientas(m):
    """Un pico y una pala contra la roca, y otro pico contra la jamba, al lado de los canastos."""
    pico(m, S(.17, .895, .002), S(.20, .745, .470), (1, .3, .1))
    pala(m, S(.285, .90, .0), S(.275, .765, .44), (.2, -1, .3))
    pico(m, S(1.15, .615, .002), S(1.085, .475, .455), (.8, .5, .1))


@pieza
def farol(m):
    """El farol de la boca, colgado de un gancho en el poste. Devuelve dónde va la llama."""
    _, e, n, w = _boca()
    p = _en_boca(-w / 2 + .01, .80, -.048)
    q = p + n * .115 + ARRIBA * .012
    m.viga(p, q, .013, .016, reg="hierro", bisel=0, tono=.9)
    m.viga(p - ARRIBA * .075, p + n * .062 + ARRIBA * .002, .010, .012, reg="hierro", bisel=0, tono=.9, caps=False)
    c = q - n * .010 - ARRIBA * .215
    m.tubo(c + ARRIBA * .172, q - n * .010 - ARRIBA * .006, .004, n=4, reg="hierro", tono=.9)
    m.torno(c, [(.012, -.012), (.045, -.007), (.045, .012), (.035, .014)], 8, "hierro", 1.0)
    m.torno(c + ARRIBA * .108, [(.050, 0), (.047, .012), (.022, .042), (.012, .064), (.0005, .068)], 8, "hierro", 1.0)
    for i in range(4):
        a = math.pi * (i + .5) / 2
        d = V((math.cos(a), math.sin(a), 0)) * .039
        m.viga(c + d + ARRIBA * .010, c + d + ARRIBA * .112, .008, .008, reg="hierro", bisel=0, tono=.95, caps=False)
    return c + ARRIBA * .012


def _recostar(pie, hacia, largo, r):
    """La punta de un palo parado en "pie" que se vuelca hacia ese lado hasta tocar la roca, sin meterse en ella."""
    P, T = [], []
    for q in _esculpir()["bloques"]:
        T += (q["cerca"][1] + len(P)).tolist()
        P += q["cerca"][0].tolist()
    roca, hacia = BVHTree.FromPolygons(P, T), V(hacia).normalized()
    punta = lambda a: pie + (hacia * math.sin(a) + ARRIBA * math.cos(a)) * largo
    a = 0.0
    while a < .8 and all((q := pie.lerp(punta(a), k / 20), roca.find_nearest(q)[3] > r - (r - .026) * k / 20 + .002)[1] for k in range(2, 21)):
        a += .004
    return punta(a - .004)


@pieza
def puntales(m):
    """Los dos palos con anillos de la lámina, a los dos lados de la grieta: plantados en la tierra y recostados contra la losa."""
    for a, d, largo, k in ((S(-.725, .30), S(-.10, -1), 1.42, 7), (S(-.30, .66), S(-.12, -1), 1.32, 6)):
        b = _recostar(a, d, largo, .032)
        m.tubo(a - ARRIBA * .03, b, .032, .026, 8, tono=1.10, segs=3, combado=.004)
        e = (b - a).normalized()
        L = (b - a).length
        for i in range(k):
            m.torno(a + e * L * (i + .7) / (k + .3), [(.031, -.017), (.037, -.013), (.037, .013), (.030, .017)], 8, "hierro", .75, giro=e.to_track_quat('Z', 'Y').to_matrix())


# Para la obra y el derrumbe (JUNTAS, en docs/obra-y-derrumbe.md): las funciones que arman una sola cosa. Sin esto, el taller toma cada bloque del cerro por una
# pared y lo corta en hiladas: 5.000 piezas en vez de 400. El corazón, además, no se cae: es el montículo que queda en el lugar
ENTERAS = ("bloque", "cascote", "corazon", "canasto", "rueda_hierro", "pico", "pala", "farol", "yuyo")
LUGARES = {}


def armar():
    m = Malla(1200)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    corazon(m)
    penasco(m); van("cerro")
    derrumbe(m)
    yuyos(m); van("derrumbe y yuyos")
    boca(m)
    costados_boca(m)
    techo_boca(m)
    chapa_reino(m); van("boca")
    cartel(m)
    pano_cartel(m); van("cartel")
    durmientes(m)
    rieles(m); van("vía")
    vagoneta(m)
    carga(m); van("vagoneta")
    entrada_chica(m); van("entrada chica")
    canastos(m); van("canastos")
    herramientas(m)
    llama = farol(m)
    puntales(m); van("herramientas, farol y puntales")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 4, .010)
    bultos.revisar(m)
    LUGARES.update({"Llama": llama})
    return {"mina": m}


if __name__ == "__main__":
    import mina_obra
    taller.sacar("mina", armar, (1024, 1024), 4, salida=taller.COMUNES, obras=taller.con_obra({"mina": mina_obra}, sys.modules[__name__], O, ob))
    taller.anotar("edificios/edificio6.tscn", LUGARES)
