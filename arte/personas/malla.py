"""Mallas en numpy para las personas: triángulos con UV por esquina, normales, achicar sin mover las UV, y llevar cosas a una textura.

Una malla es un dict: V (n, 3), T (m, 3) triángulos, UV (m, 3, 2) por esquina, W (n, huesos) pesos y N (n, 3) normales suaves. 7k-moderno. GPL-3.0-or-later.
"""
import heapq

import numpy as np


def unidad(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def normales(V, T):
    """Suaves, por área."""
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    r = np.zeros_like(V)
    for k in range(3):
        np.add.at(r, T[:, k], n)
    return unidad(r)


def quedan(m, cuales):
    """La malla con esos triángulos y sin los vértices que sobran."""
    T = m["T"][cuales]
    usados, inv = np.unique(T, return_inverse=True)
    r = dict(m, T=inv.reshape(-1, 3))
    if "UV" in m:
        r["UV"] = m["UV"][cuales]
    for k in ("V", "W", "N", "ao", "metros", "otros"):
        if k in m:
            r[k] = m[k][usados]
    return r


def juntar(ms):
    r, n = {}, 0
    T = []
    for m in ms:
        T.append(m["T"] + n)
        n += len(m["V"])
    r["T"] = np.concatenate(T)
    for k in ("V", "W", "N", "UV", "ao", "otros"):
        if all(k in m for m in ms):
            r[k] = np.concatenate([m[k] for m in ms])
    return r


def reducir(m, objetivo, imp=None, borde=4.0, aplanar=None):
    """Achica a unos `objetivo` triángulos juntando vértices de a pares, siempre sobre uno que ya estaba: las UV, las normales y los pesos no se inventan, así
    que la misma textura sirve para todos los niveles. Las costuras de las UV y los bordes sólo se acortan a lo largo. imp: por vértice, cuánto se lo cuida."""
    V, T0 = m["V"], m["T"]
    if len(T0) <= objetivo:
        return m
    imp = np.ones(len(V)) if imp is None else np.asarray(imp, float)
    # una esquina por cada (vértice, uv) distinta
    ll = np.concatenate([T0.reshape(-1, 1).astype(float), np.round(m["UV"].reshape(-1, 2), 5)], 1)
    esq, E = np.unique(ll, axis=0, return_inverse=True)
    E = E.reshape(-1, 3)
    de = esq[:, 0].astype(int)                                   # esquina -> vértice
    uv = np.zeros((len(esq), 2))
    uv[E.ravel()] = m["UV"].reshape(-1, 2)
    F = [list(t) for t in E]
    caras = [set() for _ in V]
    for i, t in enumerate(F):
        for e in t:
            caras[de[e]].add(i)
    # cuádricas: el plano de cada cara, y un plano parado en cada borde o costura
    Q = np.zeros((len(V), 10))
    a, b, c = (V[T0[:, k]] for k in range(3))
    n = np.cross(b - a, c - a)
    ar = np.linalg.norm(n, axis=1)
    n = n / np.maximum(ar, 1e-15)[:, None]
    esc = max(np.ptp(V, 0).max(), 1e-9)

    def cuad(n, d, w):
        x, y, z = n[:, 0], n[:, 1], n[:, 2]
        return np.stack([x * x, x * y, x * z, x * d, y * y, y * z, y * d, z * z, z * d, d * d], 1) * w[:, None]
    q = cuad(n, -(n * a).sum(1), ar)
    for k in range(3):
        np.add.at(Q, T0[:, k], q)
    lados = {}
    for i, t in enumerate(F):
        for k in range(3):
            lados.setdefault((min(t[k], t[k - 2]), max(t[k], t[k - 2])), []).append((i, k))
    sueltos = [v[0] for v in lados.values() if len(v) == 1]
    if sueltos:
        i, k = np.array(sueltos).T
        p0, p1 = V[T0[i, k]], V[T0[i, k - 2]]
        e = p1 - p0
        le = np.linalg.norm(e, axis=1)
        nn = unidad(np.cross(e, n[i]))
        q = cuad(nn, -(nn * p0).sum(1), le * le * borde)
        np.add.at(Q, T0[i, k], q)
        np.add.at(Q, T0[i, k - 2], q)
    Q *= imp[:, None]

    def costo(u, v):
        q = Q[u] + Q[v]
        x, y, z = V[v]
        g = q[0] * x * x + 2 * q[1] * x * y + 2 * q[2] * x * z + 2 * q[3] * x + q[4] * y * y + 2 * q[5] * y * z + 2 * q[6] * y + q[7] * z * z + 2 * q[8] * z + q[9]
        d = V[u] - V[v]
        return max(g, 0) + 1e-7 * esc * esc * float(d @ d) * (imp[u] + imp[v])

    vivo = np.ones(len(V), bool)
    marca = np.zeros(len(V), int)
    cola = []

    def vecinos(u):
        r = set()
        for f in caras[u]:
            r.update(int(de[e]) for e in F[f])
        r.discard(u)
        return r

    def anotar(u):
        for v in sorted(vecinos(u)):
            for x, y in ((u, v), (v, u)):
                heapq.heappush(cola, (costo(x, y), x, y, marca[x], marca[y]))
    for u in range(len(V)):
        for v in sorted(vecinos(u)):
            heapq.heappush(cola, (costo(u, v), u, v, 0, 0))
    quedan_ = len(F)
    muerta = np.zeros(len(F), bool)
    while quedan_ > objetivo and cola:
        _, u, v, mu, mv = heapq.heappop(cola)
        if not (vivo[u] and vivo[v]) or marca[u] != mu or marca[v] != mv:
            continue
        # cada esquina de u tiene que tener la suya en v, unidas por un lado: si no, se rompe una costura
        a_quien, comunes = {}, 0
        for f in caras[u]:
            t = F[f]
            eu = next(e for e in t if de[e] == u)
            ev = next((e for e in t if de[e] == v), None)
            a_quien.setdefault(eu, None)
            if ev is not None:
                comunes += 1
                if a_quien[eu] not in (None, ev):
                    comunes = -99
                a_quien[eu] = ev
        if comunes < 1 or None in a_quien.values():
            continue
        if comunes == 1 and len(vecinos(u) & vecinos(v)) > 1 or comunes == 2 and len(vecinos(u) & vecinos(v)) > 2:
            continue
        if comunes == 2 and len(a_quien) == 1:                  # de un borde no se sale hacia adentro
            fs = [f for f in caras[u]]
            borde_u = any(len(lados_de(F, caras, de, u, w)) == 1 for w in vecinos(u))
            if borde_u:
                continue
        mal = False
        for f in caras[u]:
            vs = [int(de[e]) for e in F[f]]
            if v in vs:
                continue
            p = [V[x] for x in vs]
            q_ = [V[v] if x == u else V[x] for x in vs]
            n0, n1 = np.cross(p[1] - p[0], p[2] - p[0]), np.cross(q_[1] - q_[0], q_[2] - q_[0])
            l0, l1 = np.sqrt(n0 @ n0), np.sqrt(n1 @ n1)
            if l1 < 1e-12 or n0 @ n1 < .25 * l0 * l1:
                mal = True
                break
        if mal:
            continue
        for f in list(caras[u]):
            t = F[f]
            if any(de[e] == v for e in t):
                muerta[f] = True
                quedan_ -= 1
                for e in t:
                    caras[de[e]].discard(f)
            else:
                F[f] = [a_quien[e] if de[e] == u else e for e in t]
                caras[v].add(f)
        caras[u].clear()
        vivo[u] = False
        Q[v] += Q[u]
        marca[v] += 1
        anotar(v)
    E = np.array([t for i, t in enumerate(F) if not muerta[i]])
    r = dict(m, T=de[E], UV=uv[E])
    return quedan(r, np.ones(len(E), bool))


def lados_de(F, caras, de, u, w):
    return [f for f in caras[u] if any(de[e] == w for e in F[f])]


# ---------------------------------------------------------------- texturas
def raster(uv, attr, ancho, alto=None):
    """Lleva lo que vale en cada esquina (m, 3, k) a los texeles que cubre su triángulo en las UV. v = 0 es abajo, y la fila 0 es la de abajo."""
    alto = alto or ancho
    out, hay = np.zeros((alto, ancho, attr.shape[2]), np.float64), np.zeros((alto, ancho), bool)
    for q, a in zip(uv * [ancho, alto] - .5, attr):
        x0, y0 = np.maximum(np.floor(q.min(0) - 1).astype(int), 0)
        x1, y1 = np.minimum(np.ceil(q.max(0) + 1).astype(int), [ancho - 1, alto - 1])
        d = (q[1, 0] - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[2, 0] - q[0, 0]) * (q[1, 1] - q[0, 1])
        if abs(d) < 1e-9 or x1 < x0 or y1 < y0:
            continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        b1 = ((X - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[2, 0] - q[0, 0]) * (Y - q[0, 1])) / d
        b2 = ((q[1, 0] - q[0, 0]) * (Y - q[0, 1]) - (X - q[0, 0]) * (q[1, 1] - q[0, 1])) / d
        b0 = 1 - b1 - b2
        k = (b0 >= -1e-6) & (b1 >= -1e-6) & (b2 >= -1e-6)
        out[y0:y1 + 1, x0:x1 + 1][k] = (b0[..., None] * a[0] + b1[..., None] * a[1] + b2[..., None] * a[2])[k]
        hay[y0:y1 + 1, x0:x1 + 1] |= k
    return out, hay


def rellenar(a, hay, pasos):
    """Lo que la malla no cubre toma el valor vecino, hasta tantos texeles."""
    a, hay = a.copy(), hay.copy()
    h, w = hay.shape
    for _ in range(int(pasos)):
        cerca = np.zeros_like(hay)
        cerca[1:] |= hay[:-1]
        cerca[:-1] |= hay[1:]
        cerca[:, 1:] |= hay[:, :-1]
        cerca[:, :-1] |= hay[:, 1:]
        y, x = np.nonzero(cerca & ~hay)
        if not len(y):
            break
        s, n = np.zeros((len(y), a.shape[2])), np.zeros(len(y))
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            q, r = np.clip(y + dy, 0, h - 1), np.clip(x + dx, 0, w - 1)
            k = hay[q, r]
            s += a[q, r] * k[:, None]
            n += k
        a[y, x] = s / n[:, None]
        hay[y, x] = True
    return a


def tangentes(V, T, UV, N):
    """Por esquina, como las arma Godot (mikktspace, casi): tangente y signo."""
    a, b, c = (V[T[:, k]] for k in range(3))
    u = UV
    e1, e2, d1, d2 = b - a, c - a, u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]
    r = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    s = np.where(r >= 0, 1.0, -1.0)
    t = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) * s[:, None]
    # se suavizan entre las caras que comparten vértice y UV, y miran para el mismo lado
    ll = np.concatenate([T.reshape(-1, 1).astype(float), np.round(u.reshape(-1, 2), 5), np.repeat(s, 3)[:, None]], 1)
    _, g = np.unique(ll, axis=0, return_inverse=True)
    g = g.ravel()
    ac = np.zeros((g.max() + 1, 3))
    np.add.at(ac, g, np.repeat(unidad(t), 3, 0))
    t = ac[g].reshape(-1, 3, 3)
    n = N[T]
    t = unidad(t - n * (t * n).sum(-1, keepdims=True))
    return t, np.repeat(s, 3).reshape(-1, 3)


def a_tangente(nmundo, n, t, s):
    """Normales del mundo a las del marco (t, b, n) de la malla del juego."""
    n, t = unidad(n), unidad(t - n * (t * n).sum(-1, keepdims=True))
    b = np.cross(n, t) * np.where(s >= 0, 1.0, -1.0)[..., None]
    r = np.stack([(nmundo * t).sum(-1), (nmundo * b).sum(-1), (nmundo * n).sum(-1)], -1)
    r[..., 2] = np.maximum(r[..., 2], .05)
    return unidad(r)


def difuminar(a, r):
    """Promedio de caja tres veces: casi una campana."""
    r = int(r)
    if r < 1:
        return a
    for _ in range(3):
        for eje in (0, 1):
            a = np.moveaxis(a, eje, 0)
            n = a.shape[0]
            p = np.concatenate([np.repeat(a[:1], r + 1, 0), a, np.repeat(a[-1:], r, 0)]).cumsum(0)
            a = np.moveaxis((p[2 * r + 1:2 * r + 1 + n] - p[:n]) / (2 * r + 1), 0, eje)
    return a


def muestra(im, uv):
    """Lee una imagen (fila 0 abajo) en esas UV, con los cuatro vecinos."""
    h, w = im.shape[:2]
    x, y = np.clip(uv[..., 0] * w - .5, 0, w - 1.001), np.clip(uv[..., 1] * h - .5, 0, h - 1.001)
    i, j = x.astype(int), y.astype(int)
    fx, fy = (x - i)[..., None], (y - j)[..., None]
    i1, j1 = np.minimum(i + 1, w - 1), np.minimum(j + 1, h - 1)
    return (im[j, i] * (1 - fx) + im[j, i1] * fx) * (1 - fy) + (im[j1, i] * (1 - fx) + im[j1, i1] * fx) * fy
