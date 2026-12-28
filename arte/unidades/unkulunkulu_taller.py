"""Lo que encarnado.py no trae y uNkulunkulu necesita: pelo de verdad, mapas de 2048, y piezas propias (hojas, tiras, cuentas). Lo usa unkulunkulu.py.

- **Pelo corto** (Parte con pelo=): la misma malla repetida unas cuantas veces, cada vez un poco más afuera y más peinada; el sombreador deja en cada una sólo las puntas que
  llegan hasta ahí, según unkulunkulu_pelo_color.webp (rojo: hasta dónde llega cada pelo; verde: su tono). Sólo de cerca y, menos, a la cámara de juego.
- **Tiras** (Tiras): mechones recortados, para flecos, barba y colas. El azul de la misma textura tiene dos filas de cuatro mechones, con la raíz abajo: lacios y, encima, enrulados.
- En el color de cada vértice: rojo, a qué altura del pelo está (0, la piel); verde, el tono; azul, qué es: hasta 0,4 cuánto pelo tiene, 0,6 una hoja, 1 una tira.
- La segunda UV es el lugar en la textura del pelo.

Rehacerlo da los mismos archivos. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import os
import types

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import encarnado as C
import unkulunkulu_luces
from encarnado import M, T, Parte, bari, celdas, lineal, paso_suave, srgb

LADO = 1024 if C.BORRADOR else 2048
RAYOS = 10 if C.BORRADOR else 36
TOPES = (40000, 10000, 2500)
PELO_POR_CASILLERO = 1.7                       # cuántas veces entra la textura del pelo en un casillero
ESTILO = "unkulunkulu_tropa"


def tubo(pts, r, lados=6, cerrado=False):
    """El de encarnado.py, pero mirando siempre para afuera."""
    V, F, dato = C.tubo(pts, r, lados, cerrado=cerrado)
    p = np.repeat(np.asarray(pts, float), lados, 0)
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    return V, F if (n * (V[F] - p[F]).mean(1)).sum() > 0 else F[:, ::-1], dato


class Peluda(Parte):
    """Una Parte con pelo. pelo = lo largo, en casilleros, o f(P); peina(P, N) -> para dónde cae; capas = cuántas de cerca, a la cámara de juego y de lejos."""

    def __init__(s, *a, pelo=.02, peina=None, capas=(8, 2, 0), cae=.9, **k):
        super().__init__(*a, **k)
        s.pelo = pelo if callable(pelo) else (lambda P, q=pelo: np.full(len(P), q))
        s.peina = peina or (lambda P, N: np.broadcast_to(np.array((0, 0, -1.0)), P.shape))
        s.capas, s.cae = capas, cae


class Tiras:
    """Mechones recortados. de = la Parte de donde sacan el color, en la raíz. mechones = [(puntos (n, 3), para dónde es ancho (3,) o (n, 3), ancho, tono)]. hueso como en Parte.
    niveles = en cuántos está; a la cámara de juego queda uno de cada `cada`, más ancho. giro = cuánto se comba la luz a lo ancho."""

    def __init__(s, nombre, mechones, hueso, de, niveles=2, cada=2, espejo=None, giro=.55, copias=(), centro=None, rulos=0):
        s.nombre, s.mechones, s.hueso, s.de, s.niveles, s.cada, s.espejo, s.giro, s.copias = nombre, mechones, hueso, de, niveles, cada, espejo, giro, copias
        s.centro, s.rulos = centro, rulos         # rulos: los primeros tantos mechones van enrulados; los demás, lacios

    def mallas(s, nivel):
        ms = [(*m, i < s.rulos) for i, m in enumerate(s.mechones)]
        ms = ms if nivel == 0 else [(p, l, a * 1.5, t, q) for p, l, a, t, q in ms[::s.cada]]
        V, F, UV, U2, N, COL, n = [], [], [], [], [], [], 0
        de = s.de
        bvh = BVHTree.FromPolygons(de.V.tolist(), de.T.tolist())
        for i, (p, lado, ancho, tono, rulo) in enumerate(ms):
            p = np.asarray(p, float)
            if nivel:
                p = p[[0, len(p) // 2, -1]] if len(p) > 3 else p
            k = len(p)
            lado = M.unidad(np.broadcast_to(np.asarray(lado, float), p.shape))
            d = M.unidad(np.gradient(p, axis=0))
            lado = M.unidad(lado - d * (lado * d).sum(1, keepdims=True))
            nn = np.cross(d, lado)
            q, nq, f, _ = bvh.find_nearest(p[0])
            if (nn @ np.array(nq)).sum() < 0:
                nn = -nn
            w = bari(np.array(q)[None], *(de.V[de.T[f, j]][None] for j in range(3)))[0]
            uv = (w[:, None] * de.UV[f]).sum(0)
            t = np.linspace(0, 1, k)
            a = ancho * .5 * np.ones(k)
            V.append(np.concatenate([p - lado * a[:, None], p + lado * a[:, None]]))
            if s.centro is not None:           # la luz le da como al bulto entero, y no como a una hoja
                nn = M.unidad(.35 * nn + M.unidad(p - np.array(s.centro)))
            N.append(M.unidad(np.concatenate([nn - lado * s.giro, nn + lado * s.giro])))
            cual = (i * 7 + i // 3) % 4
            b = np.concatenate([np.stack([np.full(k, (cual + e) / 4), (.5 if rulo else 0) + .008 + .484 * t], 1) for e in (.03, .97)])
            tt = np.array([(j, j + k, j + k + 1) for j in range(k - 1)] + [(j, j + k + 1, j + 1) for j in range(k - 1)])
            F.append(tt + n)
            UV.append(np.broadcast_to(uv, (len(tt), 3, 2)))
            U2.append(b[tt])
            COL.append(np.stack([np.concatenate([t, t]), np.full(2 * k, tono), np.ones(2 * k)], 1))
            n += 2 * k
        return dict(V=np.concatenate(V), T=np.concatenate(F), UV=np.concatenate(UV), UV2=np.concatenate(U2), N=np.concatenate(N), COL=np.concatenate(COL))

    def cuantos(s, nivel):
        if nivel >= s.niveles:
            return 0
        return sum(2 * (len(p) - 1) if nivel == 0 else 2 * (min(len(p), 3) - 1) for p, *_ in s.mechones[::1 if nivel == 0 else s.cada]) * len(_lugares(s))


# ---------------------------------------------------------------- las texturas del pelo
def pelo_textura():
    L = 1024
    r = np.random.RandomState(11)
    y, x = (np.mgrid[0:L, 0:L] + .5) / L
    alto, tono, tira = np.zeros((L, L)), np.full((L, L), .5), np.zeros((L, L))
    n = 116
    gx, gy = np.meshgrid(np.arange(n), np.arange(n))
    cx, cy = ((g.ravel() + .5 + r.uniform(-.48, .48, n * n)) / n for g in (gx, gy))
    # mata: los pelos se juntan de a varios, y la mata es más alta en el medio
    m = 30
    mx, my = ((g.ravel() + .5 + r.uniform(-.45, .45, m * m)) / m for g in np.meshgrid(np.arange(m), np.arange(m)))
    dd = np.abs(cx[:, None] - mx[None]), np.abs(cy[:, None] - my[None])
    dm = np.sqrt(np.minimum(dd[0], 1 - dd[0]) ** 2 + np.minimum(dd[1], 1 - dd[1]) ** 2)
    cerca, cual = dm.min(1) * m, dm.argmin(1)
    alturas = np.clip(1.12 - .62 * cerca ** 1.3 + r.uniform(-.20, .12, n * n), .22, 1) * np.clip(.84 + .3 * r.uniform(size=m * m)[cual], 0, 1)
    tonos = np.clip(.5 + .30 * r.normal(size=n * n) * .6 + .28 * (r.uniform(size=m * m)[cual] - .5), 0, 1)
    R = .92 / n
    k = int(R * L) + 2
    for a, b, h, t in zip(cx, cy, alturas, tonos):
        i, j = int(a * L), int(b * L)
        ii, jj = np.arange(i - k, i + k + 1), np.arange(j - k, j + k + 1)
        X, Y = np.meshgrid((ii + .5) / L - a, (jj + .5) / L - b)
        v = h * np.clip(1.06 - np.sqrt(X * X + Y * Y) / R, 0, 1) ** .95
        s = np.ix_(jj % L, ii % L)
        gana = v > alto[s]
        alto[s] = np.where(gana, v, alto[s])
        tono[s] = np.where(gana, t, tono[s])
    x4, y2 = x * 4, y * 2                       # la mitad de abajo, los lacios; la de arriba, los enrulados
    for c in range(4):                          # finos y juntos en la raíz, y cada pelo termina donde puede
        for _ in range(60):
            u0 = r.uniform(.10, .90)
            u1 = .5 + (u0 - .5) * r.uniform(.15, .95) + r.uniform(-.06, .06)
            hasta, g, fase, nace = r.uniform(.45, 1.0), r.uniform(.009, .019), r.uniform(0, 6), .16 * r.uniform() ** 2
            t = y2 / hasta
            medio = u0 + (u1 - u0) * t ** 1.5 + .022 * np.sin(6 * y2 + fase)
            gordo = g * np.sqrt(np.clip(1 - t, 0, 1))
            w = np.clip((gordo - np.abs(x4 - c - medio)) / .010 + .5, 0, 1) * (t < 1) * np.clip((y2 - nace) / .05, 0, 1) * r.uniform(.62, 1)      # cada pelo, su tono
            tira = np.where(w > .3, w, np.maximum(tira, w))
    y3 = y2 - 1
    hondo = np.full((L, L), -9.0)
    for c in range(4):                          # los enrulados: tres ondas por mechón, que se cruzan y se cierran en la punta; lo que pasa por detrás, más oscuro
        for m_ in range(3):
            eje, giro, largo = .5 + (m_ - 1) * .23, r.uniform(0, 6.3), r.uniform(.78, 1.0)
            vueltas = (2.2, 3.1, 2.6, 3.5)[c] * r.uniform(.88, 1.12)
            for _ in range(30):
                corre, hasta, g = r.normal() * .28, largo * r.uniform(.80, 1.0), r.uniform(.006, .0135)
                f = np.clip(y3 / hasta, 0, 1)
                ancho = (.105 + .02 * r.normal()) * paso_suave(-.15, .25, y3)
                fase = giro + 2 * math.pi * vueltas * np.clip(y3, 0, 1) ** .9 + corre
                medio = eje + (.5 - eje) * .45 * f ** 2 + ancho * np.sin(fase) + r.normal() * .050 * (1 - .75 * f)
                z = .6 * np.cos(fase) + .5 * (m_ % 2) + .25 * r.normal()
                inclina = np.sqrt(1 + (ancho * np.cos(fase) * 2 * math.pi * vueltas * .5) ** 2)            # el pelo acostado no se afina
                w = np.clip((g * inclina * np.sqrt(1 - f) - np.abs(x4 - c - medio)) / (.009 * inclina) + .5, 0, 1) * (y3 > 0) * (y3 < hasta)
                v = w * np.clip(.74 + .20 * np.cos(fase + .6), 0, 1) * r.uniform(.60, 1.15)
                gana = (w > .4) & (z > hondo)
                tira = np.where(gana, np.clip(v, .30, 1), tira)
                hondo = np.where(gana, z, hondo)
    for c in range(4):
        tira[:, int(c * L / 4)] = tira[:, int((c + 1) * L / 4) - 1] = 0
    tira[[0, L // 2 - 1, L // 2, L - 1]] = 0
    C.guardar(T.RAIZ / ".sk/unidades/unkulunkulu_pelo_color.png", np.stack([alto, tono, tira], -1))


# ---------------------------------------------------------------- hornear, por puntos y no por cuadros enteros: a 2048 entra en un giga
def _puntos(uv, attr, L):
    lleno = np.full((L, L), -1, np.int32)
    todos, n = [], 0
    for q, a in zip(uv * L - .5, attr):
        x0, y0 = np.maximum(np.floor(q.min(0) - 1).astype(int), 0)
        x1, y1 = np.minimum(np.ceil(q.max(0) + 1).astype(int), L - 1)
        d = (q[1, 0] - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[2, 0] - q[0, 0]) * (q[1, 1] - q[0, 1])
        if abs(d) < 1e-9 or x1 < x0 or y1 < y0:
            continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        b1 = ((X - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[2, 0] - q[0, 0]) * (Y - q[0, 1])) / d
        b2 = ((q[1, 0] - q[0, 0]) * (Y - q[0, 1]) - (X - q[0, 0]) * (q[1, 1] - q[0, 1])) / d
        b0 = 1 - b1 - b2
        k = (b0 >= -1e-6) & (b1 >= -1e-6) & (b2 >= -1e-6)
        c = int(k.sum())
        if not c:
            continue
        lleno[Y[k], X[k]] = np.arange(n, n + c)
        todos.append((b0[k][:, None] * a[0] + b1[k][:, None] * a[1] + b2[k][:, None] * a[2]).astype(np.float32))
        n += c
    y, x = np.nonzero(lleno >= 0)
    return y, x, np.concatenate(todos)[lleno[y, x]].astype(np.float64)


def hornear(nombre, partes):
    L = LADO
    color, normal, orm, hay = np.zeros((L, L, 4), np.float32), np.zeros((L, L, 3), np.float32), np.zeros((L, L, 3), np.float32), np.zeros((L, L), bool)
    V, F, n = [], [], 0
    for p in partes:
        for v, t in p.puestas:
            V.append(v)
            F.append(t + n)
            n += len(v)
    todo = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(F).tolist())
    C.RAYOS = RAYOS
    for p in partes:
        t, s = C._marco(p)
        y, x, im = _puntos(p.UV, np.concatenate([p.V[p.T], p.N[p.T], t, s[..., None]], 2), L)
        P, N, Tg, sg = im[:, :3], M.unidad(im[:, 3:6]), im[:, 6:9], im[:, 9]
        bvh = BVHTree.FromPolygons(p.HV.tolist(), p.HT.tolist())
        lejos = min(np.linalg.norm(np.ptp(p.HV, 0)) * .05 + .004, .05, getattr(p, "lejos", 1))
        Q, cara = P.copy(), np.zeros(len(P), int)
        O = P + N * lejos
        for i in range(len(P)):
            sentido = Vector(-N[i])
            q, m, f, _ = bvh.ray_cast(Vector(O[i]), sentido, 2.5 * lejos)
            if f is None or m.dot(sentido) > 0:
                q, m, f, _ = bvh.find_nearest(Vector(P[i]))
            Q[i], cara[i] = q, f
        w = bari(Q, *(p.HV[p.HT[cara, j]] for j in range(3)))[..., None]
        de = lambda A: sum(w[:, j] * (A[p.HT[cara, j]] if A.ndim > 1 else A[p.HT[cara, j]][:, None]) for j in range(3))
        HN, cav = M.unidad(de(p.HN)), de(p.cav)[:, 0]
        paso = 3
        G = L // paso + 1
        g = np.full((G, G), -1)
        g[y // paso, x // paso] = np.arange(len(y))
        c = np.nonzero(g >= 0)
        ao = np.zeros((G, G, 1))
        ao[c[0], c[1], 0] = C._cielo(Q[g[c]], HN[g[c]], todo, .45, None)
        ao = M.muestra(M.rellenar(ao, g >= 0, 3), np.stack([(x + .5) / (paso * G), (y + .5) / (paso * G)], 1))[:, 0]
        dato = de(p.dato) if p.dato is not None else None
        r = None
        for k in range(0, len(P), 400000):         # de a pedazos: los ruidos piden mucha memoria
            z = slice(k, k + 400000)
            u = p.pinta(types.SimpleNamespace(P=Q[z], N=HN[z], cav=cav[z], ao=ao[z], dato=dato[z] if dato is not None else None))
            if "alto" in u:
                e = .0010
                f = u["alto"]
                h0 = f(Q[z])
                gr = np.stack([f(Q[z] + np.eye(3)[j] * e) - h0 for j in range(3)], 1) / e
                HN[z] = M.unidad(HN[z] - (gr - (gr * HN[z]).sum(1, keepdims=True) * HN[z]))
            m = len(Q[z])
            dado = lambda q, v: np.clip(np.broadcast_to(np.asarray(u.get(q, v), float), m), 0, 1)
            yy, xx = y[z], x[z]
            color[yy, xx, :3] = lineal(np.clip(u["color"], 0, 1))
            color[yy, xx, 3] = .5 + .5 * dado("reino", 0) - .5 * dado("brilla", 0)
            orm[yy, xx] = np.stack([dado("ao", ao[z]), dado("rug", .8), np.where(dado("metal", 0) > .02, .5 + .5 * dado("metal", 0), .5 * dado("piel", 0))], 1)
        normal[y, x] = M.a_tangente(HN, N, Tg, sg)
        hay[y, x] = True
        print(f"  {p.nombre}: {len(p.HT)} esculpidos, {len(P)} puntos", flush=True)
    for que, im in (("propio", color), ("normal", normal), ("orm", orm)):
        im = M.rellenar(im, hay, 10)
        im[~(np.abs(im).sum(-1) > 0)] = {"propio": (.06, .05, .04, .5), "normal": (0, 0, 1), "orm": (1, .8, 0)}[que]
        if que == "propio":
            im[..., :3] = srgb(im[..., :3])
        if que == "normal":
            im = M.unidad(im) * .5 + .5
        C.guardar(T.RAIZ / f".sk/unidades/{nombre}_{que}.png", im)


# ---------------------------------------------------------------- armarlo
def _con_pelo(m, p, nivel):
    """La malla de ese nivel con sus capas de pelo, su segunda UV y su color; y dónde estaba la raíz de cada punto, que es la que dice los huesos."""
    n = len(m["V"])
    U2 = np.zeros((len(m["T"]), 3, 2))
    hoja = getattr(p, "es_hoja", False)
    if not isinstance(p, Peluda):
        tono = getattr(p, "tono", None)
        return dict(m, UV2=U2, COL=np.column_stack([np.zeros(n), tono(m["V"]) if tono else np.full(n, .5), np.full(n, .6 if hoja else 0)]), R=m["V"])
    U2 = m["UV"] / p.densidad * PELO_POR_CASILLERO * getattr(p, "grano", 1)
    largo = p.pelo(m["V"])
    tupido = .4 * np.clip(largo / max(largo.max(), 1e-6), 0, 1)
    cae = M.unidad(p.peina(m["V"], m["N"]) + 1e-9)
    cae = cae - m["N"] * (cae * m["N"]).sum(1, keepdims=True)
    k = p.capas[nivel]
    V, F, UV, UV2, N, COL, R = [m["V"]], [m["T"]], [m["UV"]], [U2], [m["N"]], [np.column_stack([np.zeros(n), np.full(n, .5), tupido if k else 0 * tupido])], [m["V"]]
    sirve = (largo[m["T"]] > .0015).any(1)
    for i in range(1, k + 1):
        h = i / k
        V.append(m["V"] + (m["N"] * h * (1 - .30 * p.cae * h) + cae * p.cae * h ** 1.7) * largo[:, None])
        F.append(m["T"][sirve] + i * n)
        UV.append(m["UV"][sirve])
        UV2.append(U2[sirve])
        N.append(M.unidad(m["N"] + cae * .45 * h))
        COL.append(np.column_stack([np.full(n, h * .96), np.full(n, .5), tupido]))
        R.append(m["V"])
    return dict(V=np.concatenate(V), T=np.concatenate(F), UV=np.concatenate(UV), UV2=np.concatenate(UV2), N=np.concatenate(N), COL=np.concatenate(COL), R=np.concatenate(R))


def _lugares(p):
    """(hueso, giro, corrido, 1 o -1 si va dado vuelta) de cada vez que se pone la pieza. lugares = [(hueso o (el de un lado, el del otro), giro, corrido)] reemplaza al original."""
    r = []
    if getattr(p, "lugares", None):
        for h, g, va in p.lugares:
            for x, q in zip((1, -1), h if isinstance(h, tuple) else (h,)):
                r.append((q, np.asarray(g, float), np.asarray(va, float), x))
        return r
    for h, g, va in [(None, np.eye(3), np.zeros(3))] + [(h, np.asarray(g, float), np.asarray(va, float)) for h, g, va in getattr(p, "copias", ())]:
        r.append((h or p.hueso, g, va, 1))
        if p.espejo:
            r.append((h or p.espejo, g, va, -1))
    return r


def _objeto(ms, nivel, esq):
    V, F, UV, UV2, N, COL, W, n = [], [], [], [], [], [], {}, 0
    for m, p in ms:
        if not len(m["T"]):
            continue
        for hueso, g, va, x in _lugares(p):
            v, r, nn = ((m[q] @ g.T + (va if q != "N" else 0)) * (x, 1, 1) for q in ("V", "R", "N"))
            hs, w = C._pesos(hueso, r)
            for j, q in enumerate(hs):
                W.setdefault(q, []).append((n, w[:, j]))
            V.append(v)
            F.append(m["T"][:, ::x] + n)
            UV.append(m["UV"][:, ::x])
            UV2.append(m["UV2"][:, ::x])
            N.append(nn)
            COL.append(m["COL"])
            n += len(v)
    V, F, UV, UV2, N, COL = (np.concatenate(q) for q in (V, F, UV, UV2, N, COL))
    me = bpy.data.meshes.new(nivel)
    me.from_pydata(V.tolist(), [], F.tolist())
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", UV.astype(np.float32).ravel())
    me.uv_layers.new(name="Pelo").data.foreach_set("uv", UV2.astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(F), bool))
    me.normals_split_custom_set_from_vertices(N.tolist())
    c = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT")
    c.data.foreach_set("color", np.column_stack([COL, np.ones(len(V))]).astype(np.float32).ravel())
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


def sacar(nombre, partes, tiras, huesos, movimientos, paso, material=None, datos=None):
    """Como encarnado.sacar, con el pelo y las tiras contados adentro del presupuesto."""
    T.malla.limpiar()
    for p in partes:
        p.V, p.T = (np.asarray(p.baja[0], float), np.asarray(p.baja[1], int)) if p.baja else C._achicar(p.HV, p.HT, p.tris, p.cuida)
        p.N = M.normales(p.V, p.T)
    C._abrir(partes)
    for p in partes:
        e1, e2 = p.UV[:, 1] - p.UV[:, 0], p.UV[:, 2] - p.UV[:, 0]
        a3 = np.linalg.norm(np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]]), axis=1).sum()
        p.densidad = math.sqrt(np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]).sum() / a3)
    copias = lambda p: len(_lugares(p))
    niveles = [[dict(V=p.V, T=p.T, UV=p.UV, N=p.N) for p in partes]]
    for k in (1, 2):
        van = np.array([p.niveles > k for p in partes])
        hoy = [len(m["T"]) for m in niveles[-1]]
        base = np.array([len(m["T"]) ** .85 * v * p.base for m, v, p in zip(niveles[0], van, partes)])
        veces = np.array([copias(p) * (1 + (p.capas[k] if isinstance(p, Peluda) else 0)) for p in partes])
        tope = TOPES[k] * .99 - sum(t.cuantos(k) for t in tiras)
        pide = tope
        while True:
            f = pide / (base * veces).sum()
            for _ in range(40):
                n = np.minimum(np.maximum(base * f, [p.minimo * v * (2.2 if k == 1 else 1) for p, v in zip(partes, van)]), hoy) * van
                f *= pide / max((n * veces).sum(), 1)
            r = [M.reducir(m, int(q)) if v else dict(m, T=m["T"][:0], UV=m["UV"][:0]) for m, q, v in zip(niveles[-1], n, van)]
            son = sum(len(m["T"]) * v for m, v in zip(r, veces))
            if son <= tope or pide < tope * .5:
                break
            pide -= son - tope + 8
        niveles.append(r)
    esq = T._esqueleto({C.LUZ: ((0, 0, 0), None), **huesos})
    for k, nivel in enumerate(("cerca", "juego", "lejos")):
        ms = [(_con_pelo(m, p, k), p) for m, p in zip(niveles[k], partes)]
        for t in tiras:
            if k < t.niveles:
                m = t.mallas(k)
                ms.append((dict(m, R=m["V"]), t))
        n = _objeto(ms, nivel, esq)
        print(f"  {nivel}: {n} triángulos de {TOPES[k]}{'   OJO: se pasa' if n > TOPES[k] else ''}   " + ", ".join(f"{p.nombre} {len(q['T'])}" for q, p in ms), flush=True)
    for p in partes:
        p.puestas = [((p.V @ g.T + va) * (x, 1, 1), p.T[:, ::x]) for _, g, va, x in _lugares(p)]
    if not os.environ.get("MOVER"):
        hornear(nombre, partes)
    pelo_textura()
    unkulunkulu_luces.hacer()
    C._mover(esq, movimientos)
    T.SALIDA.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(T.SALIDA / f"{nombre}.glb"), export_format="GLB", export_yup=True, export_apply=False, export_normals=True, export_tangents=False,
                              export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_materials="EXPORT", export_image_format="NONE",
                              export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True, export_optimize_animation_size=True,
                              export_def_bones=False, export_all_influences=False, export_morph=False, export_extras=False)
    tres = (C.TRES % (nombre, nombre, nombre, "".join(f"shader_parameter/{k} = {v}\n" for k, v in (material or {}).items()) + "".join(f"metadata/{k} = {v}\n" for k, v in (datos or {}).items()), f"{paso:g}"))
    tres = tres.replace("carne_tropa", ESTILO).replace("load_steps=5", "load_steps=6").replace('\n[resource]\n', f'[ext_resource type="Texture2D" path="res://arte/unidades/{nombre}_pelo_color.webp" id="5"]\n\n[resource]\n', 1)
    tres = tres.replace('shader_parameter/atlas_orm = ExtResource("4")\n', 'shader_parameter/atlas_orm = ExtResource("4")\nshader_parameter/pelo = ExtResource("5")\n')
    (T.SALIDA / f"{nombre}.tres").write_text(tres)
    V = np.concatenate([v for p in partes for v, _ in p.puestas])
    print(f"{nombre}: {np.ptp(V, 0).round(2)} de ancho, largo y alto; {len(huesos) + 2} huesos, paso {paso:g}", flush=True)
