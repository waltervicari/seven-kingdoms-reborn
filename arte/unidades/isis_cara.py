"""La cara de Isis, modelada: la malla de la base es gruesa (los labios tienen seis renglones, y el párpado, dos), así que acá se la afina con Catmull-Clark y sobre eso se tallan la
boca, el mentón, el pliegue del párpado y su borde. Todo son campos suaves, dichos sobre la persona parada y medidos desde sus propios ojos y su propia boca: nada tiene una costura.
Sólo numpy. Lo usa isis_cuerpo.py. GPL-3.0-or-later. Parte de 7k-moderno."""
import numpy as np

A = lambda *v: np.array(v, float)


def suave(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


campana = lambda x, a: np.exp(-(np.asarray(x, float) / a) ** 2)


def cuadros(T, UV, isla, caras):
    """Las caras de cuatro lados con sus UV y su isla, que en la base vienen por triángulo."""
    de = {tuple(sorted(t)): i for i, t in enumerate(T.tolist())}
    F, U, I = [], [], []
    for q in np.asarray(caras).tolist():
        ts = [i for i in (de.get(tuple(sorted(c))) for c in (q[:3], q[1:], (q[0], q[1], q[3]), (q[0], q[2], q[3]))) if i is not None]
        uv = {int(v): UV[i, k] for i in ts for k, v in enumerate(T[i])}
        if len(uv) == 4:
            F.append(q), U.append([uv[v] for v in q]), I.append(isla[ts[0]])
    return np.array(F), np.array(U), np.array(I)


def afinar(X, F, U, I, filo):
    """Una vuelta de Catmull-Clark: X son todas las cuentas de cada punto (lugar, pesos, lo que sea), que se suavizan igual. filo: los lados (a, b) que siguen vivos, y que no se
    corren ni con la malla de un lado ni con la del otro: el de los labios, donde se tocan."""
    n, m = len(X), len(F)
    lado = np.stack([F, np.roll(F, -1, 1)], -1).reshape(-1, 2)
    E, inv, son = np.unique(np.sort(lado, 1), axis=0, return_inverse=True, return_counts=True)
    inv = inv.reshape(m, 4)
    c = X[F].mean(1)
    medio = X[E].mean(1)
    s = np.zeros_like(medio)
    np.add.at(s, inv.ravel(), np.repeat(c, 4, 0))
    borde = son == 1
    if len(filo):
        borde |= np.isin(E[:, 0] * n + E[:, 1], np.sort(filo, 1) @ [n, 1])
    e = np.where(borde[:, None], medio, (medio * 2 + s) / 4)
    q, r, cu = np.zeros_like(X), np.zeros_like(X), np.zeros(n)
    np.add.at(q, F.ravel(), np.repeat(c, 4, 0))
    np.add.at(cu, F.ravel(), 1)
    gr = np.zeros(n)
    for k in (0, 1):
        np.add.at(r, E[:, k], medio)
        np.add.at(gr, E[:, k], 1)
    cu_, gr_ = np.maximum(cu, 1)[:, None], np.maximum(gr, 1)[:, None]
    v = (q / cu_ + 2 * r / gr_ + (gr_ - 3) * X) / gr_
    en = np.zeros(n, bool)
    en[E[borde].ravel()] = True
    b = np.zeros_like(X)
    for k in (0, 1):
        np.add.at(b, E[borde][:, k], X[E[borde][:, 1 - k]])
    v = np.where(en[:, None], X * .75 + b * .125, v)
    ie, ic = n + inv, n + len(E) + np.arange(m)
    ant = np.roll(ie, 1, 1)
    F2 = np.stack([F, ie, np.repeat(ic[:, None], 4, 1), ant], -1).reshape(-1, 4)
    um, uc = (U + np.roll(U, -1, 1)) / 2, np.repeat(U.mean(1, keepdims=True), 4, 1)
    U2 = np.stack([U, um, uc, np.roll(um, 1, 1)], 2).reshape(-1, 4, 2)
    if len(filo):
        k = n + np.searchsorted(E[:, 0] * n + E[:, 1], np.sort(filo, 1) @ [n, 1])
        filo = np.concatenate([np.stack([filo[:, 0], k], 1), np.stack([k, filo[:, 1]], 1)])
    return np.concatenate([v, e, c]), F2, U2, np.repeat(I, 4), filo


def triangulos(F, U, I):
    return np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]), np.concatenate([U[:, [0, 1, 2]], U[:, [0, 2, 3]]]), np.concatenate([I, I])


def cerrar(V, T, lz):
    """La base trae los labios apenas separados: de un labio al otro no hay nada, y ese hueco se veía como una boca abierta. Se juntan sobre una misma curva, sin empujar nada para adelante.
    Devuelve V y la línea de la boca, (x, z) del medio para afuera."""
    e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
    u, c = np.unique(e, axis=0, return_counts=True)
    b = np.unique(u[c == 1])
    b = b[(np.abs(V[b, 2] - lz) < .005) & (V[b, 1] < -.065)]
    x = np.abs(V[b, 0])
    corte = np.linspace(0, x.max(), 7)
    linea = []
    for a in corte:
        k = np.abs(x - a) < .0016
        z = V[b[k], 2]
        linea.append((z.max() + z.min()) / 2 if k.any() else linea[-1])
    linea = np.polyval(np.polyfit(corte, linea, 3), corte)      # una curva sola: con los puntos de la base, la boca hacía olitas
    fondo_y = np.polyfit(np.concatenate([V[b, 0], -V[b, 0]]), np.tile(V[b, 1], 2), 4)
    # los dos labios terminan sobre la misma curva; lo de al lado acompaña
    va = np.stack([V[b, 0], np.polyval(fondo_y, V[b, 0]), np.interp(x, corte, linea)], 1) - V[b]
    V = V.copy()
    k = np.flatnonzero((np.abs(V[:, 2] - lz) < .012) & (np.abs(V[:, 0]) < .022) & (V[:, 1] < -.055))
    med, n = np.zeros(len(V)), np.zeros(len(V))
    for j in range(3):
        np.add.at(med, T[:, j], V[T][..., 2].mean(1)), np.add.at(n, T[:, j], 1)
    de_b = (med / np.maximum(n, 1))[b] > V[b, 2]              # de qué labio es cada punto del borde: por dónde están los triángulos que lo tocan
    de_k = V[k, 2] > np.interp(np.abs(V[k, 0]), corte, linea)
    k, de_k = k[~np.isin(k, b)], de_k[~np.isin(k, b)]
    for lado in (True, False):
        i, j = k[de_k == lado], de_b == lado
        d = np.linalg.norm(V[i][:, None] - V[b[j]][None], axis=-1)
        w = np.exp(-(d / .0016) ** 2) + 1e-12
        V[i] += (w[..., None] * va[j][None]).sum(1) / w.sum(1, keepdims=True) * np.exp(-(d.min(1) / .0030) ** 2)[:, None]
    V[b] += va
    return V, np.stack([corte, linea], 1)


def fondo(X, F, U, I, linea):
    """Los labios se dan vuelta para adentro, y se cruzan un milímetro más atrás: entre los dos nunca se ve el otro lado de la cabeza. X trae el lugar en las tres primeras."""
    lado = np.stack([F, np.roll(F, -1, 1)], -1).reshape(-1, 2)
    uv = np.stack([U, np.roll(U, -1, 1)], 2).reshape(-1, 2, 2)
    _, i, son = np.unique(np.sort(lado, 1), axis=0, return_index=True, return_counts=True)
    i = i[son == 1]
    V = X[:, :3]
    q = V[lado[i]].mean(1)
    i = i[(np.abs(q[:, 2] - linea[0, 1]) < .004) & (q[:, 1] < -.065)]
    e, u = lado[i], uv[i]
    us = np.unique(e)
    # de qué labio es: por dónde quedan los puntos de sus caras
    med, n = np.zeros(len(V)), np.zeros(len(V))
    for k in range(4):
        np.add.at(med, F[:, k], V[F][..., 2].mean(1)), np.add.at(n, F[:, k], 1)
    arriba = np.where(med[us] / n[us] > V[us, 2], 1, -1)
    punta = 1 - suave(.70, .97, np.abs(V[us, 0]) / np.abs(V[us, 0]).max())
    pasos, r = [us], [X]
    for atras, cruza in ((.0010, .0004), (.0042, .0014)):
        Y = X[us].copy()
        Y[:, 1] += atras
        Y[:, 2] -= arriba * cruza * punta
        Y[:, 0] *= 1 - .03 * atras / .004
        pasos.append(sum(map(len, r)) + np.arange(len(us)))
        r.append(Y)
    F_, U_ = [], []
    j = np.searchsorted(us, e)
    for a, b in zip(pasos, pasos[1:]):
        F_.append(np.stack([a[j[:, 1]], a[j[:, 0]], b[j[:, 0]], b[j[:, 1]]], 1))
        U_.append(np.stack([u[:, 1], u[:, 0], u[:, 0], u[:, 1]], 1))
    n = sum(map(len, F_))
    return np.concatenate(r), np.concatenate([F] + F_), np.concatenate([U] + U_), np.concatenate([I, np.full(n, I[np.isin(F, us).any(1)][0])]), e


def marcas(V, ojos, linea):
    """Los lugares de esta cara, de donde se mide todo lo demás: los ojos, la boca, la nariz y el mentón, en el corte del medio."""
    k = np.flatnonzero((np.abs(V[:, 0]) < .0011) & (V[:, 1] < -.055))
    z, y = V[k, 2], V[k, 1]
    b = linea[0, 1]
    en = lambda a, c: k[(z > b + a) & (z < b + c)]
    sale = lambda q: V[q[np.argmin(V[q, 1])]]
    return dict(ojo=ojos, boca=b, comisura=linea[-1, 0], nariz=sale(en(.012, .028)), labio_a=sale(en(.0010, .0085)), labio_b=sale(en(-.0060, -.0010)), menton=sale(en(-.024, -.012)), surco=V[(q := en(-.0135, -.0055))[np.argmax(V[q, 1])]])


def medidas(m, r):
    """Cuánto queda cada labio detrás de la recta que va de la nariz al mentón, y otras cuentas, en milímetros de una mujer de 1,65."""
    n, c, mm = m["nariz"], m["menton"], 1650
    atras = lambda p: (p[1] - np.interp(p[2], [c[2], n[2]], [c[1], n[1]])) * mm
    print(f"   la cara: labio de arriba {atras(m['labio_a']):.1f} mm detrás de la recta nariz-mentón (lo común, 2 a 5), el de abajo {atras(m['labio_b']):.1f} (1 a 3); boca {2 * m['comisura'] * mm:.0f} mm (46 a 54); "
          f"entre pupilas {2 * m['ojo'][0] * mm:.0f} (58 a 64); surco del mentón {(m['surco'][1] - m['menton'][1]) * mm:.1f}; {r}", flush=True)


def borde_ojo(V, T, isla, c):
    """El borde de los párpados de ese ojo, donde se tocan la piel de la cara y la de la cuenca: (x hacia la sien, z), desde el centro del ojo; el de arriba y el de abajo."""
    s = np.sign(c[0])
    j = np.intersect1d(T[isla <= 1], T[isla == 2])
    q = V[j[(V[j, 0] * s > 0)]] - c
    q[:, 0] *= s
    q = q[np.linalg.norm(q, axis=1) < .012]
    d = lambda k: (lambda e: e[np.argsort(e[:, 0])][:, [0, 2]])(np.concatenate([q[k], q[[q[:, 0].argmin(), q[:, 0].argmax()]]]))
    medio = np.interp(q[:, 0], [q[:, 0].min(), q[:, 0].max()], [q[q[:, 0].argmin(), 2], q[q[:, 0].argmax(), 2]])
    return d(q[:, 2] > medio), d(q[:, 2] <= medio)


def tallar(V, T, isla, B):
    """Lo que la base no trae, sobre la malla fina: el pliegue del párpado de arriba, con su gordito encima"""
    V = V.copy()
    o = np.array([B["ojo_V"][B["ojo_V"][:, 0] * s > 0] for s in (1, -1)])
    cs = (o.min(1) + o.max(1)) / 2
    abre, bordes = [], []
    for c in cs:
        s = np.sign(c[0])
        a, b = borde_ojo(V, T, isla, c)
        q = V - c
        x, y, z = q[:, 0] * s, q[:, 1], q[:, 2]
        x0, x1 = a[0, 0], a[-1, 0]
        f = (x - x0) / (x1 - x0)
        va = suave(.0, .25, f) * suave(1.08, .80, f) * (y < 0) * (np.abs(z) < .02) * (np.linalg.norm(q, axis=1) > .0066)
        zp = np.interp(x, a[:, 0], a[:, 1]) + np.interp(f, [0, .3, .65, 1, 1.2], [.0011, .0021, .0022, .0014, .0009])
        V[:, 1] += va * (.0011 * campana(z - zp, .00075) - .00045 * campana(z - zp - .0019, .0011))
        bordes.append((a, b))
        abre.append(((x1 - x0) * 1650, (np.interp(0, a[:, 0], a[:, 1]) - np.interp(0, b[:, 0], b[:, 1])) * 1650))
    # entre labio y labio quedaba una ranura, más ancha en las comisuras: se aprieta contra la línea de la boca, y lo que sobra se va de a poco
    x, l = np.abs(V[:, 0]), B["boca"]
    u = V[:, 2] - np.interp(x, l[:, 0], l[:, 1])
    g = np.interp(x, [0, .006, .010, l[-1, 0], l[-1, 0] + .0022], [.00055, .0008, .0012, .0011, 0]) * (V[:, 1] < -.062)
    h = np.abs(u)
    V[:, 2] += np.sign(u) * (np.maximum(h - g * np.exp(-(np.maximum(h - g, 0) / .0026) ** 2), 0) - h) * (h < .012)
    m = marcas(V, np.abs(cs).mean(0), B["boca"])
    medidas(m, "ojo de %.0f por %.0f mm (27 a 31 por 9 a 11)" % tuple(np.mean(abre, 0)))
    x = np.linspace(-.0095, .0105, 41)                       # los dos ojos, promediados: a esta distancia del centro, hacia la sien, a qué alto va cada borde
    par = lambda i: np.mean([np.interp(x, q[i][:, 0], q[i][:, 1]) for q in bordes], 0)
    puntas = np.mean([[q[0][0], q[0][-1]] for q in bordes], 0)
    return V, dict(x=x, arriba=par(0), abajo=par(1), lagrimal=puntas[0], sien=puntas[1])
