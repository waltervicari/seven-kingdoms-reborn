"""Los saltos de un cuadro en los brazos. Cuando la muñeca pasa por la línea del hombro, o la mano cambia de agarrar a estar abierta, la cuenta del brazo puede dar otra solución igual de buena y
muy distinta: el codo cae del otro lado, el antebrazo queda dado vuelta. Acá ese cambio se reparte en los cuadros de alrededor, sin mover ni el hombro ni la muñeca ni lo que lleva en la mano.
Lo usa mover.py al final, con los movimientos ya hechos. 7k-moderno. GPL-3.0-or-later."""
import numpy as np

SALTO = 26                       # grados de un cuadro al otro, de más respecto de los de al lado
ANCHO = 2.0                      # en cuántos cuadros se reparte
MANO = ("mano", "dedos", "yemas", "pulgar", "arma", "maza")      # arma_d y maza_i van en la mano de ese lado
ARMAS = ("espada", "arma")


def _u(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def _giros(eje, a):
    """(n, 3), (n,) en radianes -> (n, 3, 3)."""
    e = _u(eje)
    K = np.zeros((len(a), 3, 3))
    K[:, 0, 1], K[:, 0, 2], K[:, 1, 2] = -e[:, 2], e[:, 1], -e[:, 0]
    K -= np.swapaxes(K, 1, 2)
    return np.eye(3) + np.sin(a)[:, None, None] * K + (1 - np.cos(a))[:, None, None] * K @ K


def _lleva(a, b):
    """El giro más corto que lleva a hasta b."""
    c = np.cross(a, b)
    s = np.linalg.norm(c)
    if s < 1e-9:
        return np.eye(3)
    return _giros(c[None], np.array([np.arctan2(s, a @ b)]))[0]


def _peso(paso):
    """Dónde hay que repartir: 1 alrededor de cada salto, 0 lejos."""
    n = len(paso) + 1
    p = np.abs(np.degrees(paso))
    al = np.maximum(np.concatenate([[0], p[:-1]]), np.concatenate([p[1:], [0]]))
    w = np.zeros(n)
    x = np.arange(n)
    for f in np.flatnonzero((p > SALTO) & (p > 1.8 * al + 8) | (p > 95)):
        w = np.maximum(w, np.clip(1.6 - np.abs(x - (f + .5)) / (ANCHO * 1.7), 0, 1))
    return w


def _pasa(a):
    k = np.arange(-7, 8)
    g = np.exp(-.5 * (k / ANCHO) ** 2)
    g /= g.sum()
    a = a.reshape(len(a), -1)
    b = np.concatenate([2 * a[:1] - a[7:0:-1], a, 2 * a[-1:] - a[-2:-9:-1]])       # así el primer cuadro y el último quedan como estaban
    return np.stack([np.convolve(b[:, i], g, "valid") for i in range(b.shape[1])], 1)


def _angulo(eje, v):
    """Cuánto falta girar v alrededor de su eje en cada cuadro para que no salte."""
    t = [0.0]
    for f in range(1, len(v)):
        a = _lleva(eje[f - 1], eje[f]) @ v[f - 1]
        t.append(np.arctan2(np.cross(a, v[f]) @ eje[f], a @ v[f]))
    w = _peso(np.array(t[1:]))
    if not w.any():
        return None
    t = np.cumsum(t)
    return w * (_pasa(t)[:, 0] - t)


def _cuat(R):
    from mathutils import Matrix
    q = np.array([Matrix(m.tolist()).to_quaternion() for m in R])
    for i in range(1, len(q)):
        if q[i] @ q[i - 1] < 0:
            q[i] = -q[i]
    return q


def _de_cuat(q):
    from mathutils import Quaternion
    return np.array([np.array(Quaternion(x.tolist()).normalized().to_matrix()) for x in q])


def _gira(D, h, C, p):
    """El hueso h, girado C alrededor del punto p, los dos por cuadro."""
    m = D[h]
    m[:, :3, 3] = np.einsum("nij,nj->ni", C, m[:, :3, 3] - p) + p
    m[:, :3, :3] = C @ m[:, :3, :3]


def _muneca(D, de, b, a, m, mano):
    """La mano que no lleva el arma: si el antebrazo pega un barrido de un cuadro, es la muñeca la que va a los tirones. Se le suaviza el camino, visto desde el pecho, y se acomodan los dos huesos."""
    S, E, W = de(b, b), de(b, a), de(m, m)
    v = _u(W - E)
    w = _peso(np.arccos(np.clip((v[1:] * v[:-1]).sum(1), -1, 1)))
    if not w.any():
        return
    R = D["pecho"][:, :3, :3]
    q = np.einsum("nji,nj->ni", R, W - S)
    W2 = S + np.einsum("nij,nj->ni", R, q + w[:, None] * (_pasa(q) - q))
    l1, l2 = np.linalg.norm(E - S, axis=1), np.linalg.norm(W - E, axis=1)
    d = np.clip(np.linalg.norm(W2 - S, axis=1), np.abs(l1 - l2) * 1.05 + .01, (l1 + l2) * .995)
    eje = _u(W2 - S)
    W2 = S + eje * d[:, None]
    c = np.einsum("nji,nj->ni", R, _u(E - S))
    c = np.einsum("nij,nj->ni", R, c + w[:, None] * (_pasa(c) - c))      # para dónde apunta el codo, también de a poco
    c = _u(c - eje * (c * eje).sum(1, keepdims=True))
    x = (d ** 2 + l1 ** 2 - l2 ** 2) / (2 * d)
    E2 = S + eje * x[:, None] + c * np.sqrt(np.maximum(l1 ** 2 - x ** 2, 0))[:, None]
    for f in np.flatnonzero(w):
        for h, G, p, q_ in ((b, _lleva(_u(E[f] - S[f]), _u(E2[f] - S[f])), S[f], S[f]), (a, _lleva(v[f], _u(W2[f] - E2[f])), E[f], E2[f])):
            M = D[h][f]
            M[:3, 3] = G @ (M[:3, 3] - p) + q_
            M[:3, :3] = G @ M[:3, :3]
        for h in mano:
            D[h][f, :3, 3] += W2[f] - W[f]


def _derecha(M):
    """El giro que hay en una matriz que además estira."""
    a, _, b = np.linalg.svd(M)
    return a @ b


def _latigos(D, cab):
    """Los de Karrotten. Cada cuadro se orienta por su cuenta desde el hombro, y cuando la curva da la vuelta el látigo entero gira de golpe sobre sí mismo. Acá sigue al del cuadro anterior: gira todo
    por igual, así no se retuerce entre un tramo y el que sigue. Si el movimiento termina como empezó, lo que sobra se reparte por todo el camino."""
    for l in "di":
        hs = [h for h in (f"latigo{i}_{l}" for i in range(99)) if h in D]
        if len(hs) < 2:
            continue
        R = np.stack([_derecha(D[h][:, :3, :3]) for h in hs])                 # tramo, cuadro
        eje = _u(np.array([cab[hs[min(i, len(hs) - 2) + 1]] - cab[hs[min(i, len(hs) - 2)]] for i in range(len(hs))]))
        d = _u(np.einsum("hnij,hj->hni", R, eje))
        t = np.zeros(R.shape[1])
        for f in range(1, len(t)):
            sc = np.zeros(2)
            for h in range(len(hs)):
                M = _lleva(d[h, f - 1], d[h, f]) @ R[h, f - 1] @ R[h, f].T
                g = np.arctan2(np.array([M[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1]]) @ d[h, f], np.trace(M) - 1)
                sc += (np.sin(g), np.cos(g))
            t[f] = t[f - 1] + np.arctan2(*sc)
        if max(np.abs(D[h][-1] - D[h][0]).max() for h in hs) < .02:
            t -= (t[-1] - 2 * np.pi * np.round(t[-1] / (2 * np.pi))) * np.linspace(0, 1, len(t))
        for h, e in zip(hs, d):
            _gira(D, h, _giros(e, t), D[h][:, :3, :3] @ cab[h] + D[h][:, :3, 3])


def alisar(D, cab):
    """D: {hueso: (cuadros, 4, 4)}; cab: dónde está cada hueso en la pose de modelado. Devuelve lo mismo, sin los saltos."""
    D = {h: m.copy() for h, m in D.items()}
    _latigos(D, cab)
    de = lambda h, k: np.einsum("nij,j->ni", D[h][:, :3, :3], cab[k]) + D[h][:, :3, 3]

    def suave(hs, h, p):
        R = D[h][:, :3, :3] / np.cbrt(np.abs(np.linalg.det(D[h][:, :3, :3])))[:, None, None]
        paso = np.arccos(np.clip((np.einsum("nij,nij->n", R[1:], R[:-1]) - 1) / 2, -1, 1))
        w = _peso(paso)
        if w.any():
            q = _cuat(R)
            C = _de_cuat(_u(q * (1 - w[:, None]) + _pasa(q) * w[:, None])) @ np.swapaxes(R, 1, 2)
            for x in hs:
                _gira(D, x, C, p)
    for l in "di":
        b, a, m = f"brazo_{l}", f"antebrazo_{l}", f"mano_{l}"
        if not {b, a, m} <= set(D):
            continue
        if l == "i":
            _muneca(D, de, b, a, m, [h for h in D if h.endswith("_i") and h[:-2] in MANO])
        S, E, W = de(b, b), de(b, a), de(m, m)
        eje = _u(W - S)
        v = E - S
        v = _u(v - eje * (v * eje).sum(1, keepdims=True))
        g = _angulo(eje, v)                                          # el codo
        if g is not None:
            for h in (b, a):
                _gira(D, h, _giros(eje, g), S)
        E = de(b, a)
        for h, o, eje in ((b, S, _u(E - S)), (a, E, _u(W - E))):     # cada hueso sobre sí mismo
            v = D[h][:, :3, 0] - eje * (D[h][:, :3, 0] * eje).sum(1, keepdims=True)
            if np.linalg.norm(v, axis=1).min() < .3:
                v = D[h][:, :3, 1] - eje * (D[h][:, :3, 1] * eje).sum(1, keepdims=True)
            g = _angulo(eje, _u(v))
            if g is not None:
                _gira(D, h, _giros(eje, g), o)
        suave([h for h in D if h.endswith("_" + l) and h[:-2] in MANO], m, W)
        for h, con in (("dedos_", ("dedos_", "yemas_")), ("yemas_", ("yemas_",)), ("pulgar_", ("pulgar_",))):      # y los dedos, al abrir o cerrar
            if h + l in D:
                suave([x + l for x in con if x + l in D], h + l, de(h + l, h + l))
    for h in ARMAS:
        if h in D:
            suave([h], h, de(h, h))
    return D
