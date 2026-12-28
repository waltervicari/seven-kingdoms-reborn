"""De la prenda grande a la del juego: alivia la malla, le da canto a los bordes, reparte la textura y la hornea.

La malla liviana y la grande comparten el plano del molde: un punto del paño es el mismo punto en las dos. Por eso no hace falta tirar rayos
de una a otra, y no hay manchas donde dos telas se tocan. Lo que se hornea es la diferencia: los pliegues chicos, la trama, las costuras.
Textura de cada atuendo, en 2.048: color (sRGB), normal (Y para arriba), orm (oclusión, rugosidad, metal) y máscara (R = color del reino,
G = piel, B = tela que cambia de tinte). 7k-moderno. GPL-3.0-or-later.
"""
import bpy
import numpy as np

import nativo as N
from medidas import suave, unidad

MARGEN = 5


def normales(P, tri, n=None):
    """Por punto, pesadas por superficie."""
    a, b, c = (P[tri[:, k]] for k in range(3))
    f = np.cross(b - a, c - a)
    return unidad(np.stack([np.bincount(tri.ravel(), np.repeat(f[:, k], 3), n or len(P)) for k in range(3)], 1))


# ---------------------------------------------------------------- lo que no se ve
def tapar(prendas, rayos=40, margen=.05):
    """Saca de cada prenda lo que las otras tapan del todo, dejando margen (en metros) más allá de lo que se ve: al moverse asoma un poco más."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    k = np.arange(rayos) + .5
    fi, z = np.pi * (1 + 5 ** .5) * k, 1 - k / rayos
    dirs = np.stack([np.cos(fi) * np.sqrt(1 - z * z), np.sin(fi) * np.sqrt(1 - z * z), z], 1)
    mallas = [p.cerrada() for p in prendas]
    for i, p in enumerate(prendas):
        otras = [m for j, m in enumerate(mallas) if j != i]
        if not otras or p.hueso:
            continue
        V = np.concatenate([m[0] for m in otras])
        n0 = np.cumsum([0] + [len(m[0]) for m in otras])
        arbol = BVHTree.FromPolygons(V.tolist(), np.concatenate([m[1] + n0[j] for j, m in enumerate(otras)]).tolist())
        P, t = mallas[i]
        nn = normales(P, t)
        ve = np.zeros(len(P), bool)
        for v in range(len(P)):
            n = nn[v]
            a = unidad(np.cross(n, (0, 0, 1) if abs(n[2]) < .9 else (1, 0, 0)))
            R = np.stack([a, np.cross(n, a), n])
            o = Vector(P[v] + n * .002)
            for d in (dirs @ R):
                if arbol.ray_cast(o, Vector(d), 1.2)[0] is None:
                    ve[v] = True
                    break
        if ve.all():
            continue
        # lo que está a menos de «margen» de algo que se ve, se queda
        ar = np.unique(np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1), axis=0)
        la = np.linalg.norm(P[ar[:, 0]] - P[ar[:, 1]], axis=1)
        d = np.where(ve, 0, 9.0)
        for _ in range(int(margen / .006)):
            e = d.copy()
            np.minimum.at(e, ar[:, 0], d[ar[:, 1]] + la), np.minimum.at(e, ar[:, 1], d[ar[:, 0]] + la)
            if (e == d).all():
                break
            d = e
        us, inv = np.unique(p.une, return_inverse=True)
        p.tri = p.tri[(d[inv] < margen)[p.tri].any(1)]


# ---------------------------------------------------------------- la malla liviana
def liviana(p, meta, canto=True):
    """Malla de unos `meta` triángulos: dict con st, isla, P, N, tri. Los puntos son de los de la grande: su lugar en el molde es exacto."""
    us, inv = np.unique(p.une, return_inverse=True)
    n = len(us)
    P = p.P[us]
    esq, tri = p.tri, inv[p.tri]
    Nn = normales(P, tri, n)
    # las líneas que no se pueden cruzar: costuras y bordes
    lin = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    eq = np.concatenate([esq[:, [0, 1]], esq[:, [1, 2]], esq[:, [2, 0]]])
    clave = np.sort(lin, 1) @ np.array([n, 1])
    ce = np.sort(eq, 1) @ np.array([len(p.st), 1])
    o = np.argsort(clave, kind="stable")
    k, ini, cu = np.unique(clave[o], return_index=True, return_counts=True)
    solo = cu == 1
    cose = ~solo & (ce[o[ini]] != ce[o[np.minimum(ini + 1, len(o) - 1)]])
    rasgo = np.stack([k // n, k % n], 1)[solo | cose]
    es_borde = np.concatenate([np.ones(solo.sum(), bool), np.zeros(cose.sum(), bool)])[np.argsort(np.concatenate([np.nonzero(solo)[0], np.nonzero(cose)[0]]), kind="stable")]
    g = np.bincount(rasgo.ravel(), minlength=n)
    fijo = np.where(g == 0, 0, np.where(g == 2, 1, 2))
    # donde se juntan un borde y una costura, y en las esquinas marcadas, el punto no se mueve
    b = np.bincount(rasgo[es_borde].ravel(), minlength=n)
    fijo[(g == 2) & (b == 1)] = 2
    vec = [[] for _ in range(n)]
    for i, j in rasgo:
        vec[i].append(j), vec[j].append(i)
    for i in np.nonzero(fijo == 1)[0]:
        a, c = unidad(P[vec[i][0]] - P[i]), unidad(P[vec[i][1]] - P[i])
        if a @ c > -.6:
            fijo[i] = 2
    if meta < len(tri):
        tri, esq = N.aliviar(P, tri, esq, p.isla[us], p.st, fijo, np.ones(n), meta)
    r = dict(st=p.st, isla=p.isla, P=P[inv], N=Nn[inv], tri=esq, une=inv)
    propios = len(esq)                          # los que siguen son el canto: repiten textura y no cuentan para hornear
    if canto and p.dobladillo:
        _canto(p, r, tri)
    usa, k = np.unique(r["tri"], return_inverse=True)
    r = {q: (k.reshape(-1, 3) if q == "tri" else v[usa]) for q, v in r.items()}
    r["propios"] = propios
    return r


def _canto(p, r, tri):
    """El espesor de la tela en los bordes libres: el canto y un poco de revés, con la misma textura doblada para adentro."""
    esq, P, Nn = r["tri"], r["P"], r["N"]
    lados = np.concatenate([np.stack([esq[:, i], esq[:, (i + 1) % 3], np.arange(len(esq)), np.full(len(esq), (i + 2) % 3)], 1) for i in range(3)])
    w = r["une"][lados[:, :2]]
    clave = np.sort(w, 1) @ np.array([len(P), 1])
    k, i, cu = np.unique(clave, return_index=True, return_counts=True)
    bordes = lados[np.sort(i[cu == 1])]
    if not len(bordes):
        return
    # hacia dónde es «adentro» del paño en cada punto del borde: en el molde y en el cuerpo
    ide = {}
    for a, b, t, f in bordes:
        da = r["st"][b] - r["st"][a]
        ns = unidad(np.array([-da[1], da[0]]))
        nP = unidad(np.cross(Nn[a] + Nn[b], P[b] - P[a]))
        for v in (a, b):
            q = ide.setdefault(int(v), [np.zeros(2), np.zeros(3)])
            q[0] += ns
            q[1] += nP
    m = len(P)
    orden = {v: j for j, v in enumerate(ide)}
    st, isla, Pn, Nm, une = [], [], [], [], []
    for v, (ns, nP) in ide.items():
        ns, nP = unidad(ns), unidad(nP)
        for hacia, adentro, giro in ((.35, .0015, .35), (1.0, .0015, -.5), (1.0, p.dobladillo, -1.0)):
            st.append(r["st"][v] + ns * (adentro if adentro > .002 else .001)), isla.append(r["isla"][v])
            Pn.append(P[v] - Nn[v] * p.grueso * hacia + nP * (adentro if adentro > .002 else -.0004)), Nm.append(unidad(Nn[v] * giro - nP * (1 - abs(giro)))), une.append(-1)
    tr = []
    for a, b, t, f in bordes:
        a, b = int(a), int(b)
        A, B = [a] + [m + 3 * orden[a] + j for j in range(3)], [b] + [m + 3 * orden[b] + j for j in range(3)]
        for j in (0, 2) if p.grueso < .003 else (0, 1, 2):
            tr += [(B[j], A[j], A[j + 1]), (B[j], A[j + 1], B[j + 1])]
    r["st"], r["isla"], r["P"], r["N"] = np.concatenate([r["st"], st]), np.concatenate([r["isla"], isla]), np.concatenate([P, Pn]), np.concatenate([Nn, Nm])
    r["une"] = np.concatenate([r["une"], np.arange(len(une)) + r["une"].max() + 1])
    r["tri"] = np.concatenate([esq, tr]).astype(np.int64)


# ---------------------------------------------------------------- reparto de la textura
class Hoja:
    """Un paño en la textura: qué parte del molde, dónde va y si está acostado."""

    def __init__(s, p, k):
        s.prenda, s.k, s.pano = p, k, p.panos[k]
        q = p.st[p.tri[p.isla[p.tri[:, 0]] == k]]
        s.vacia = not len(q)
        if s.vacia:
            return
        s.q, s.lo, s.hi = q, q.reshape(-1, 2).min(0), q.reshape(-1, 2).max(0)
        s.dens, s.giro, s.x, s.y = s.pano.dens, 0, 0, 0

    def medida(s, d):
        w, h = np.ceil((s.hi - s.lo) * d * s.dens).astype(int) + 2 * MARGEN
        return int(w), int(h)

    def silueta(s, d, paso):
        """Qué casilleros ocupa, de a `paso` píxeles, con su margen."""
        w, h = s.medida(d)
        W, H = w // paso + 2, h // paso + 2
        uv = ((s.q - s.lo) * d * s.dens + MARGEN) / paso
        im, qu = N.triangulos(uv, np.zeros((len(uv), 3, 1)), W, H)
        m = qu >= 0
        # los triángulos finos que no pisan el centro de un casillero también ocupan
        i = np.concatenate([(uv.reshape(-1, 2)), uv.mean(1), (uv[:, 0] + uv[:, 1]) / 2, (uv[:, 1] + uv[:, 2]) / 2, (uv[:, 2] + uv[:, 0]) / 2]).astype(int)
        m[np.clip(i[:, 1], 0, H - 1), np.clip(i[:, 0], 0, W - 1)] = True
        for _ in range(1):
            m = m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)
        return m

    def a_pixel(s, st, d):
        q = (st - s.lo) * d * s.dens + MARGEN
        if s.giro:
            w, h = s.medida(d)
            q = np.stack([h - q[..., 1], q[..., 0]], -1)
        return q + [s.x, s.y]


def repartir(hojas, tam, paso=8):
    """La densidad más alta con la que entran todos, y dónde va cada uno. Prueba cada paño derecho y acostado, por su silueta y no por su caja."""
    n = tam // paso
    orden = sorted(hojas, key=lambda h: -np.prod(h.medida(1000)))

    def probar(d):
        lleno = np.zeros((n, n), np.float32)
        F0 = None
        res = []
        for h in orden:
            m0, mejor = h.silueta(d, paso), None
            F0 = np.fft.rfft2(lleno, (2 * n, 2 * n))
            for g in (0, 1):
                m = m0.T[:, ::-1] if g else m0
                if m.shape[0] > n or m.shape[1] > n:
                    continue
                c = np.fft.irfft2(F0 * np.conj(np.fft.rfft2(m, (2 * n, 2 * n))), (2 * n, 2 * n))[:n - m.shape[0] + 1, :n - m.shape[1] + 1]
                y, x = np.nonzero(c < .5)
                if len(y):
                    j = np.lexsort((x, np.maximum(y + m.shape[0], x + m.shape[1])))[0]
                    q = (max(y[j] + m.shape[0], x[j] + m.shape[1]), g, x[j], y[j], m)
                    mejor = q if mejor is None or q[0] < mejor[0] else mejor
            if mejor is None:
                return None
            _, g, x, y, m = mejor
            lleno[y:y + m.shape[0], x:x + m.shape[1]] += m
            res.append((g, x * paso, y * paso))
        return res, lleno.mean()
    a, b, r = 150.0, 3000.0, None
    while b / a > 1.02:
        d = (a * b) ** .5
        q = probar(d)
        if q:
            a, r = d, (q, d)
        else:
            b = d
    if r is None:
        raise SystemExit("la ropa no entra en la textura")
    for h, (g, x, y) in zip(orden, r[0][0]):
        h.giro, h.x, h.y = g, x, y
    return r[1], r[0][1]


# ---------------------------------------------------------------- hornear
class Lienzo:
    """Lo que un pincel recibe de un paño, píxel por píxel (H, W). Todo en metros:
    s, t: el lugar en el molde. p, n: el lugar y la normal en el cuerpo. borde, borde_s: distancia al borde libre y recorrido por él;
    costura, costura_s: a la costura. hueco: de -1 (fondo de un pliegue) a 1 (lomo), a tres escalas (.fino, .medio, .ancho). ao: cuánto cielo ve.
    Lo que el pincel completa: h (relieve, en metros), color (sRGB), rug, metal, reino, tinte."""

    def ruido(s, escala, octavas=4, semilla=0, estira=(1, 1)):
        return N.ruido(np.stack([s.s * estira[0], s.t * estira[1]], -1) + [s.semilla * 3.7, 0], escala, octavas, semilla)

    def ruido3(s, escala, octavas=4, semilla=0):
        return N.ruido(s.p, escala, octavas, semilla)

    def poner(s, m, color=None, rug=None, metal=None, reino=None, tinte=None):
        m = np.asarray(m, np.float32)
        if color is not None:
            c = np.asarray(color, np.float32)
            s.color = s.color * (1 - m[..., None]) + c * m[..., None]
        for n, x in (("rug", rug), ("metal", metal), ("reino", reino), ("tinte", tinte)):
            if x is not None:
                setattr(s, n, getattr(s, n) * (1 - m) + np.asarray(x, np.float32) * m)


def rellenar(a, hay, pasos):
    a, hay = a.copy(), hay.copy()
    for _ in range(pasos):
        s, n = np.zeros_like(a), np.zeros(hay.shape, np.float32)
        for eje, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
            h = np.roll(hay, d, eje)
            s += np.roll(a, d, eje) * h[..., None]
            n += h
        nuevo = ~hay & (n > 0)
        if not nuevo.any():
            break
        a[nuevo] = s[nuevo] / n[nuevo][:, None]
        hay |= nuevo
    return a


def oclusion(prendas, hojas, d, tam, cuerpo, muestras=48, lejos=.30):
    """Cuánto cielo ve cada punto, con todo puesto. Cycles sobre la malla grande."""
    esc = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    im = bpy.data.images.new("ao", tam, tam, float_buffer=True)
    im.generated_color = (1, 1, 1, 1)
    ma = bpy.data.materials.new("m")
    ma.use_nodes = True
    no = ma.node_tree.nodes.new("ShaderNodeTexImage")
    no.image = im
    ma.node_tree.nodes.active = no
    esc.render.engine, esc.cycles.device, esc.cycles.samples, esc.cycles.seed = "CYCLES", "CPU", muestras, 1
    esc.world = bpy.data.worlds.new("w")
    esc.world.light_settings.distance = lejos
    esc.render.bake.margin, esc.render.bake.use_clear = 1, False
    P, uv, t, n = [], [], [], 0
    for h in hojas:
        p = h.prenda
        tr = p.tri[p.isla[p.tri[:, 0]] == h.k]
        us, inv = np.unique(tr, return_inverse=True)
        P.append(p.P[us]), uv.append(h.a_pixel(p.st[us], d) / (tam * h.escala)), t.append(inv.reshape(-1, 3) + n)
        n += len(us)
    ob = _malla("ropa", np.concatenate(P), np.concatenate(t), np.concatenate(uv))
    ob.data.materials.append(ma)
    if cuerpo is not None:
        _malla("cuerpo", cuerpo.V, cuerpo.tri_piel)
    _malla("suelo", np.array([(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], float), np.array([(0, 1, 2), (0, 2, 3)]))
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.bake(type="AO")
    px = np.empty(tam * tam * 4, np.float32)
    im.pixels.foreach_get(px)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    return px.reshape(tam, tam, 4)[..., 0]


def _malla(nombre, P, tri, uv=None, nor=None):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(np.asarray(P).tolist(), [], np.asarray(tri).tolist())
    if uv is not None:
        lv = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", lv)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.asarray(uv)[lv].astype(np.float32).ravel())
    me.shade_smooth()
    if nor is not None:
        me.normals_split_custom_set_from_vertices(np.asarray(nor).tolist())
    o = bpy.data.objects.new(nombre, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def _campo_del_pano(h, d, atributos, W, H):
    """Lleva algo que se sabe en los puntos de la malla grande a cada píxel del paño (derecho, sin acostar)."""
    p = h.prenda
    tr = p.tri[p.isla[p.tri[:, 0]] == h.k]
    uv = (p.st[tr] - h.lo) * d * h.dens + MARGEN
    im, qu = N.triangulos(uv, np.concatenate([a[tr] for a in atributos], -1), W, H)
    return im, qu >= 0


def pintar(hoja, d, ao, ref):
    """El paño entero, con la malla liviana de referencia (ref: tangente, normal y signo por píxel). Devuelve color, normal, orm y máscara."""
    h, p = hoja, hoja.prenda
    W, H = h.medida(d)
    L = Lienzo()
    L.semilla, L.prenda, L.pano, L.texel = h.semilla, p, h.pano, 1 / (d * h.dens)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    L.s, L.t = (x + .5 - MARGEN) * L.texel + h.lo[0], (y + .5 - MARGEN) * L.texel + h.lo[1]
    im, hay = _campo_del_pano(h, d, [p.P], W, H)
    # la malla se simuló de a `paso`; se la alisa a esa escala para que no se vean las facetas. Afuera se sigue el plano, así el borde no se encoge
    P = rellenar(im, hay, 4 * MARGEN)
    ancho = p.paso / L.texel * .55 * getattr(p, "alisa", 1.0)
    if ancho > 1:
        lleno = hay.astype(np.float32)
        P1, _ = N.difuminar(P, ancho, lleno + 1e-4)
        S1, _ = N.difuminar(np.stack([L.s, L.t], -1), ancho, lleno + 1e-4)
        # lo que el promedio corre los puntos junto al borde se devuelve con la pendiente
        gx, gy = np.gradient(P1, axis=1) / L.texel, np.gradient(P1, axis=0) / L.texel
        P = P1 + gx * (L.s - S1[..., 0])[..., None] + gy * (L.t - S1[..., 1])[..., None]
    L.p, L.hay = P, hay

    def nor(Q):
        return unidad(np.cross(np.gradient(Q, axis=1), np.gradient(Q, axis=0)))
    L.n = nor(P)
    st = p.st
    seg = lambda q: st[q][(p.isla[q[:, 0]] == h.k)] if len(q) else np.zeros((0, 2, 2))
    L.borde, L.borde_s = N.a_segmentos(np.stack([L.s, L.t], -1), seg(p.libre), .20)
    L.costura, L.costura_s = N.a_segmentos(np.stack([L.s, L.t], -1), seg(p.costura), .20)

    class hueco:
        pass
    for nombre, r in (("fino", .004), ("medio", .012), ("ancho", .035)):
        px = max(1, r / L.texel / 1.6)
        Q, _ = N.difuminar(P, px, hay.astype(np.float32) + 1e-4)
        setattr(hueco, nombre, np.clip(((P - Q) * L.n).sum(-1) / (r * .16), -1, 1))
    L.hueco = hueco
    L.ao = ao
    f = (H, W)
    L.h, L.rug, L.metal, L.reino, L.tinte = np.zeros(f, np.float32), np.full(f, .9, np.float32), *(np.zeros(f, np.float32) for _ in range(3))
    L.color = np.full(f + (3,), .5, np.float32)
    (h.pano.pincel or p.pincel)(L)
    Nd = nor(P + L.n * L.h[..., None])
    # al espacio de la malla liviana
    T, Nl, S = ref[..., :3], ref[..., 3:6], np.where(ref[..., 6:7] >= 0, 1.0, -1.0)
    B = np.cross(Nl, T) * S
    m = np.stack([T, B, Nl], -1)
    det = np.abs(np.linalg.det(m))
    m[det < .05] = np.eye(3)
    ts = np.linalg.solve(m, Nd[..., None])[..., 0]
    ts[det < .05] = [0, 0, 1]
    ts[..., 2] = np.maximum(ts[..., 2], .15)
    ts = unidad(ts)
    # los huecos del relieve fino también se oscurecen
    lap = L.h - N.difuminar(L.h, max(1, .003 / L.texel))
    cav = np.clip(1 + .5 * np.clip(lap / .0008, -1, 0), .4, 1)
    orm = np.stack([np.clip(L.ao * cav, 0, 1), np.clip(L.rug, .05, 1), np.clip(L.metal, 0, 1)], -1)
    ma = np.stack([L.reino, np.zeros(f, np.float32), L.tinte], -1)
    return [np.nan_to_num(k).astype(np.float32) for k in (np.clip(L.color, 0, 1), ts * .5 + .5, orm, np.clip(ma, 0, 1))]


def juntar(livianas, hojas, d, tam):
    """Las mallas livianas de un atuendo en una sola, con su lugar en la textura (0 a 1, V para arriba)."""
    P, nn, uv, tri, de, propio, n = [], [], [], [], [], [], 0
    por = {(id(h.prenda), h.k): h for h in hojas}
    for i, (p, r) in enumerate(livianas):
        u = np.zeros((len(r["P"]), 2))
        for k in np.unique(r["isla"]):
            m = r["isla"] == k
            u[m] = por[id(p), int(k)].a_pixel(r["st"][m], d) / tam
        P.append(r["P"]), nn.append(r["N"]), uv.append(u), tri.append(r["tri"] + n), de.append(np.full(len(r["P"]), i))
        propio.append(np.arange(len(r["tri"])) < r["propios"])
        n += len(r["P"])
    return dict(propio=np.concatenate(propio), P=np.concatenate(P), N=np.concatenate(nn), uv=np.concatenate(uv), tri=np.concatenate(tri), de=np.concatenate(de))


def tangentes(m):
    """Como las calcula Blender (mikktspace), que es como las va a leer el juego: por esquina, tangente, normal y signo."""
    o = _malla("t", m["P"], m["tri"], m["uv"], m["N"])
    me = o.data
    me.calc_tangents()
    n = len(me.loops)
    a, b, c = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32), np.empty(n, np.float32)
    me.loops.foreach_get("tangent", a), me.loops.foreach_get("normal", b), me.loops.foreach_get("bitangent_sign", c)
    bpy.data.objects.remove(o)
    return np.concatenate([a.reshape(-1, 3, 3), b.reshape(-1, 3, 3), c.reshape(-1, 3, 1)], -1)


def hornear(prendas, livianas, cuerpo, tam=2048, muestras=48, decir=print):
    """prendas: ya caídas y tapadas. livianas: sus mallas de cerca, con las que se calcula la diferencia. Devuelve (texturas, hojas, densidad)."""
    hojas = [h for p in prendas for h in (Hoja(p, k) for k in range(len(p.panos))) if not h.vacia]
    for i, h in enumerate(hojas):
        h.semilla, h.escala = i, 1
    d, lleno = repartir(hojas, tam)
    decir(f"{len(hojas)} paños, {d:.0f} píxeles por metro, {lleno * 100:.0f} % ocupado")
    e = 2 if tam > 1024 else 1
    for h in hojas:
        h.escala = e
    ao = oclusion(prendas, hojas, d, tam // e, cuerpo, muestras)
    decir("oclusión")
    m = juntar(livianas, hojas, d, tam)
    tg = tangentes(m)
    ref, qu = N.triangulos((m["uv"][m["tri"]] * tam)[m["propio"]], tg[m["propio"]], tam, tam)
    col, nor, orm, mas = [np.zeros((tam, tam, 3), np.float32) + v for v in ((.3, .27, .24), (.5, .5, 1), (1, .85, 0), (0, 0, 0))]
    hecho = np.zeros((tam, tam), bool)
    for h in hojas:
        W, H = h.medida(d)
        w, hh = (H, W) if h.giro else (W, H)
        sl = np.s_[h.y:h.y + hh, h.x:h.x + w]
        recorta = [a[sl] for a in (ref, np.kron(ao, np.ones((e, e), np.float32))[..., None], qu[..., None])]
        dh, dw = hh - recorta[0].shape[0], w - recorta[0].shape[1]
        recorta = [np.pad(a, ((0, dh), (0, dw), (0, 0)), mode="edge") for a in recorta]
        if h.giro:                                                      # al derecho del molde: x = t, y = s
            recorta = [a[:, ::-1].transpose(1, 0, 2) for a in recorta]
        r, a, q = recorta
        # sólo cuentan los triángulos de este paño: los vecinos pueden asomar en la caja
        mia = q[..., 0] >= 0
        im, hay = _campo_del_pano(h, d, [h.prenda.P], W, H)
        mia &= hay
        r = rellenar(r, mia, 60)
        r[..., :3], r[..., 3:6] = unidad(r[..., :3]), unidad(r[..., 3:6])
        a = rellenar(a, hay & (np.arange(W) > 0), 3 * MARGEN)[..., 0]
        a = N.difuminar(a, 1.5)
        t4 = pintar(h, d, a, r)
        ancho = N.difuminar(hay.astype(np.float32), MARGEN - 1) > 1e-4
        if h.giro:
            t4, ancho = [k.transpose(1, 0, 2)[:, ::-1] for k in t4], ancho.T[:, ::-1]
        ancho = ancho[:hh - dh, :w - dw]
        for dst, k in zip((col, nor, orm, mas), t4):
            dst[sl][ancho] = k[:hh - dh, :w - dw][ancho]
        hecho[sl] |= ancho
    decir("pintura")
    return dict(color=col, normal=nor, orm=orm, mascara=mas), hojas, d
