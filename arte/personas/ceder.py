"""La falda cede al muslo: que al levantar la pierna no la atraviesen el muslo, la piel ni el pantalón. Lo llama armar.py con cada aspecto, sin que la ropa pida nada.

La tela de la cintura para abajo cuelga de cuatro huesos (adelante y atrás, de cada lado) y se reparte entre los dos lados. Con una pierna arriba, lo del medio quedaba a mitad de
camino entre las dos y el costado se quedaba con los de atrás: por ahí salía el muslo. Acá no se agranda la ropa ni se tocan huesos o movimientos: se cambia, punto por punto, cuánto
sigue a cada pierna, y sólo donde hace falta. Dos números por punto:
    a   de 0 a 1, cuánto de lo que llevan los huesos de la falda pasa al muslo de ese lado
    s   de -1 a 1, cuánto pasa de la pierna derecha a la izquierda (o al revés)
Se prueban todos los pares en los cuadros de los movimientos de ese aspecto, con sus golpes, encadenados y en diagonal, y sus cuatro caídas; gana el que menos se deja atravesar cambiando
menos, parecido al de sus vecinos. Lo que va encima (delantal, remiendo, bolsa) arranca con lo que resultó abajo, así siguen juntos. 7k-moderno. GPL-3.0-or-later."""
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import esqueleto as E
import revisar as V_

N = V_.N

H = {n: i for i, n in enumerate(E.HUESOS)}
CAPA = [i for n, i in H.items() if n.startswith("capa")]
FALDA = [i for n, i in H.items() if n.startswith("falda")]
PIERNAS = ("falda_del", "falda_tra", "muslo", "pierna")
A_, S_ = np.array([0, .33, .67, 1.0]), np.array([-1, -.7, -.35, 0, .35, .7, 1.0])
PARES = np.array([(a, s) for a in A_ for s in S_])
TENDIDO = 6                                                       # el último cuadro de cada caída vale por tantos: así queda 7 segundos en el suelo
AIRE, HONDO = .0025, .05                                          # cuánto tiene que quedar por fuera, y lo más hondo que se cuenta
CUESTA = np.array([.10, .16]) * AIRE ** 2                         # cambiar algo sin necesidad
VECINOS = 14 * AIRE ** 2                                          # y ser distinto de lo que tiene alrededor
SUAVE, MIDE = .026, np.array([1, 1, .45])                         # hasta dónde llega lo que está alrededor; de arriba abajo, más


def clips(maneras):
    """Los de revisar.clips_de, y además los golpes encadenados y los que van en diagonal. {nombre: cada cuántos cuadros}"""
    import movimientos as MV
    r = {}
    for b, n in V_.clips_de(maneras).items():
        r[n] = 40 if b.startswith("quieto") else 12 if b.startswith("guardia") else 3
    for n in MV.CLIPS:
        b, _, m = n.partition("__")
        if (b.startswith("sigue_") or b.endswith("_l")) and not m:
            r[next((x for x in (f"{b}__{q}" for q in maneras) if x in MV.CLIPS), n)] = 5
    return r


def pasar(W, a, s):
    """Los pesos W con ese a y ese s, punto por punto (o uno para todos)."""
    W = W.copy()
    a, s = np.broadcast_to(a, len(W)), np.broadcast_to(s, len(W))
    for h in PIERNAS:
        d, i = W[:, H[h + "_d"]].copy(), W[:, H[h + "_i"]].copy()
        x = d * np.clip(s, 0, 1) - i * np.clip(-s, 0, 1)
        W[:, H[h + "_d"]], W[:, H[h + "_i"]] = d - x, i + x
    for l in "di":
        for h in ("falda_del_", "falda_tra_"):
            x = W[:, H[h + l]] * a
            W[:, H[h + l]] -= x
            W[:, H["muslo_" + l]] += x
    return W


def cuatro(W):
    """Como llegan al juego: los cuatro huesos que más pesan (glb.py)."""
    h = np.argsort(-W, 1, kind="stable")[:, :4]
    r = np.zeros_like(W)
    np.put_along_axis(r, h, np.take_along_axis(W, h, 1), 1)
    r[r < .01] = 0
    return r / r.sum(1, keepdims=True)


def cuatro_parejo(W):
    """Cuatro huesos por punto, pero sin saltos: a todos se les saca lo del quinto. Cortando de golpe, dos puntos vecinos se quedan con huesos distintos y el remiendo se hunde en su tela."""
    r = np.clip(W - np.partition(W, -5, 1)[:, -5:-4], 0, None)
    s = r.sum(1, keepdims=True)
    return np.where(s > .02, r / np.maximum(s, 1e-9), cuatro(W))


def adentro(m, V, arbol, P):
    """Cuánto está cada punto adentro de esa malla: positivo, adentro."""
    cual, w = arbol.cercanos(P)
    t = V[m["T"][cual]]
    q = np.einsum("ij,ijk->ik", w, t)
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    d, f = np.linalg.norm(P - q, axis=1), ((P - q) * n).sum(1)
    libre = ((w < 1e-3) & m["borde"][cual]).any(1)                 # lo más cercano es un borde abierto (la cintura del pantalón, el ruedo): ahí no hay adentro
    return np.where((f < -.35 * d) & (d < .06) & ~libre, d, -d)   # y al lado de uno, o lejos, no se sabe de qué lado está: tampoco cuenta


def bordes(T):
    """Por triángulo, si el lado opuesto a cada punta es un borde abierto."""
    l = np.sort(np.stack([T[:, [1, 2]], T[:, [2, 0]], T[:, [0, 1]]], 1), 2)
    _, cual, n = np.unique(l.reshape(-1, 2), axis=0, return_inverse=True, return_counts=True)
    return (n[cual.ravel()] == 1).reshape(-1, 3)


def parejo(V, W, radio, veces=1):
    """Lo que está cerca se mueve igual aunque sea otra vuelta de la misma tela: el promedio de los pesos en una bola de ese radio."""
    from mathutils.kdtree import KDTree
    k = KDTree(len(V))
    for i, p in enumerate(V):
        k.insert(p, i)
    k.balance()
    de = []
    for p in V:
        c = k.find_range(p, radio)
        w = np.array([(1 - (x[2] / radio) ** 2) ** 2 for x in c])
        de.append(([x[1] for x in c], w / w.sum()))
    for _ in range(veces):
        W = np.array([w @ W[i] for i, w in de])
    return W


def suave(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def _posar(W, V, D):
    A = (W @ D[:, :3, :].reshape(len(D), 12)).reshape(-1, 3, 4)
    return np.einsum("ikl,il->ik", A[:, :, :3], V) + A[:, :, 3]


def _lados(T):
    return np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0)


def ceder(lista, cuerpo, maneras, rapido=False, decir=print):
    colg = [q for q in lista if not isinstance(q.pesos, str) and not V_.rigida(q.malla)]
    if not any(q.malla["W"][:, FALDA].sum(1).max() > .3 for q in colg):
        return
    cada = clips(maneras)
    V_.preparar(cada)
    Ds = []
    for n, c in cada.items():
        t = [D for _, D in V_.cuadros(n, c * (2 if rapido else 1))]
        Ds += [(D, 1) for D in t[:-1]] + [(t[-1], TENDIDO if n.startswith("morir") else 1)]
    piernas = cuerpo["T"][(cuerpo["V"][cuerpo["T"]][:, :, 2].max(1) < .64) & (cuerpo["W"][cuerpo["T"]].mean(1)[:, V_.BRAZOS].sum(1) < .3)]
    abajo = [dict(V=cuerpo["V"], T=piernas, borde=bordes(piernas), W=cuatro(cuerpo["W"]))]
    hilos = ThreadPoolExecutor(6)
    for q in colg:
        m = q.malla
        V, T, W = m["V"], m["T"], m["W"]
        cae = W[:, FALDA].sum(1)
        if W[:, CAPA].sum(1).max() > .2:                           # las capas cuelgan de la espalda: no son falda
            cae = cae * 0
        u, entera = np.zeros((len(V), 2)), getattr(q, "entera", False)
        # lo que ya cedió abajo
        for x in abajo[1:]:
            if x["u"].any() and W[:, CAPA].sum(1).max() <= .2:
                cual, w = x["quieto"].cercanos(V)
                t = x["T"][cual]
                d = np.linalg.norm(V - np.einsum("ij,ijk->ik", w, x["V"][t]), axis=1)
                k = np.clip((.045 - d) / .025, 0, 1)[:, None]
                u = np.where(k > 0, u * (1 - k) + np.einsum("ij,ijk->ik", w, x["u"][t]) * k, u)
        pegada = _pegada(V, abajo[1:]) if cae.max() > .05 and not entera else None
        if pegada is not None:                                     # un remiendo, una solapa, las puntas de la faja: son de la tela que tienen abajo
            m["W"], sale = pegada
            m["V"] = V = V + sale
        elif cae.max() > .05 and not entera and len(V) > 60:
            u = _resolver(q, V, T, W, cae, u, abajo, Ds, hilos, decir)
        if u.any() and pegada is None:
            m["W"] = pasar(W, u[:, 0], u[:, 1])
            if not entera and cae.max() > .05:                     # las dos vueltas de un paño cruzado, con los mismos pesos: si no, la de abajo asoma
                m["W"] = parejo(V, m["W"], .014)
            if entera:
                m["W"] = np.tile(m["W"].mean(0), (len(V), 1))
        if u.any() or pegada is not None:
            m["W"] = cuatro_parejo(m["W"])
        if getattr(q, "junta", None):                                # entre qué alturas, con qué radio y cuántas veces
            z0, z1, radio, veces = q.junta
            k = suave((V[:, 2] - z0) / .12) * (1 - suave((V[:, 2] - z1) / .10))
            m["W"] = m["W"] + (parejo(V, m["W"], radio, veces) - m["W"]) * k[:, None]
        if q.tapa and not q.clase and not entera:
            Tf = T[~m["canto"]] if "canto" in m and not m["canto"].all() else T
            Tf = Tf[(m["W"][Tf].mean(1)[:, V_.BRAZOS].sum(1) < .3) & (V[Tf][:, :, 2].min(1) < .66)]      # lo que rodea a las piernas: ni mangas ni pulseras
            if len(Tf) > 20:
                abajo.append(dict(V=V, T=Tf, borde=bordes(Tf), todo=m["W"], W=cuatro(m["W"]), u=u, quieto=N.Arbol(V, Tf)))


def _pegada(V, abajo, cerca=.0085):
    """Los pesos de lo que tiene abajo y cuánto separarla, si está toda apoyada ahí."""
    d, W, Q = np.full(len(V), np.inf), None, None
    for x in abajo:
        cual, w = x["quieto"].cercanos(V)
        t = x["T"][cual]
        q = np.einsum("ij,ijk->ik", w, x["V"][t])
        e = np.linalg.norm(V - q, axis=1)
        Wx, k = np.einsum("ij,ijk->ik", w, x["todo"][t]), (e < d)[:, None]
        W, Q, d = (Wx, q, e) if W is None else (np.where(k, Wx, W), np.where(k, q, Q), np.minimum(d, e))
    if W is None or np.percentile(d, 90) >= cerca:
        return None
    return W, (V - Q) / np.maximum(d, 1e-6)[:, None] * .0020 * np.clip(d / .001, 0, 1)[:, None]      # y un pelo más afuera


def _resolver(q, V, T, W, cae, u0, abajo, Ds, hilos, decir):
    mira = np.nonzero(cae > .02)[0]
    lados = _lados(T)
    quieto = [adentro(x, x["V"], x.get("quieto") or N.Arbol(x["V"], x["T"]), V[mira]) for x in abajo]
    pide = [np.minimum(AIRE, np.clip(-d, 0, None) * .5) for d in quieto]           # lo que ya nace pegado, que siga pegado
    vale = [d < .002 for d in quieto]                                              # y lo que ya nace adentro (el dobladillo, lo que cuelga por dentro) no se mira
    P0, W0 = V[mira], W[mira]

    def choques(cuales, pares):
        """En todos los cuadros, la suma de lo hondo al cuadrado y lo más hondo sin contar el aire: (puntos, pares) cada una."""
        Ws = [cuatro_parejo(pasar(W0[cuales], *(pares[j] if pares.ndim == 2 else pares[:, j].T))) for j in range(len(pares) if pares.ndim == 2 else pares.shape[1])]

        def uno(que):
            D, cuenta = que
            r = np.zeros((len(cuales), len(Ws)))
            P = np.concatenate([_posar(w, P0[cuales], D) for w in Ws])
            for x, p, v in zip(abajo, pide, vale):
                pos = _posar(x["W"], x["V"], D)
                a = adentro(x, pos, N.Arbol(pos, x["T"]), P).reshape(len(Ws), -1).T
                r = np.maximum(r, np.clip(a + p[cuales][:, None], 0, HONDO) * v[cuales][:, None])
            return r, cuenta
        s, x = 0, 0
        for i in range(0, len(Ds), 24):
            for r, cuenta in hilos.map(uno, Ds[i:i + 24]):
                s, x = s + r ** 2 * cuenta, np.maximum(x, r)
        return s, x
    todos = np.arange(len(mira))
    antes, mas = (x[:, 0] for x in choques(todos, u0[mira][:, None, :]))
    if (mas > AIRE + .001).sum() < 4:
        return u0
    # los que chocan y lo que los rodea; de cada tres puntos, uno: lo demás sale de los vecinos
    toca = np.zeros(len(V), bool)
    toca[mira[mas > AIRE]] = True
    for _ in range(7):
        k = toca[lados].any(1)
        toca[lados[k].ravel()] = True
    prueba = np.nonzero(toca[mira] & ((mira % 3 == 0) | (mas > 3 * AIRE) & (mira % 2 == 0)))[0]
    # de la rodilla para abajo, menos: el muslo no llega ahí. Y donde casi no cuelga, tampoco
    freno = (np.clip(cae / .10, 0, 1) * (.45 + .55 * suave((V[:, 2] - .20) / .14)))[:, None]
    f = freno[mira[prueba]][:, None]
    tabla = choques(prueba, u0[mira[prueba]][:, None] * (1 - f) + PARES[None] * f)[0]
    # el cambio es un campo parejo en el lugar, no en la tela: las dos vueltas de un paño cruzado se mueven a la par y no se retuerce ningún borde
    Q, peso = V[mira[prueba]], 1 + np.minimum(tabla.max(1) / AIRE ** 2, 60) / 20
    def nucleo(P):
        g = np.exp(-((P[:, None] - Q[None]) ** 2 * MIDE).sum(2) / (2 * SUAVE ** 2)) * peso + 1e-12
        lejos = np.exp(-np.sqrt(((P[:, None] - Q[None]) ** 2).sum(2)).min(1) ** 2 / (2 * (1.6 * SUAVE) ** 2))
        return g / g.sum(1, keepdims=True), lejos[:, None]
    G, _ = nucleo(Q)
    uq = u0[mira[prueba]].copy()
    for vuelta in range(60):
        media = G @ uq
        c = tabla + ((PARES[None] - media[:, None]) ** 2 * VECINOS * (1 + vuelta / 6)).sum(2) + (np.abs(PARES[None] - u0[mira[prueba]][:, None]) ** 2 * CUESTA).sum(2)
        w = np.exp(-(c - c.min(1, keepdims=True)) / (1.5 * AIRE ** 2))
        uq = uq * .5 + .5 * (w @ PARES) / w.sum(1, keepdims=True)
    G, k = nucleo(V)
    k = k * freno
    u = u0 * (1 - k) + (G @ uq) * k
    # cuánto de ese cambio, zona por zona: lo que deje menos atravesado ahí
    pasos, L = np.array([0, .2, .4, .6, .8, 1]), V[mira]
    des = choques(todos, np.stack([(u0 + (u - u0) * x)[mira] for x in pasos], 1))[0]
    def cerca(P, X, ancho):
        r = np.empty((len(P),) + X.shape[1:])
        for i in range(0, len(P), 500):
            g = np.exp(-((P[i:i + 500, None] - L[None]) ** 2 * MIDE).sum(2) / (2 * ancho ** 2)) + 1e-12
            r[i:i + 500] = g @ X / g.sum(1).reshape((-1,) + (1,) * (X.ndim - 1))
        return r
    c = cerca(L, des, SUAVE)
    cual = pasos[(c + AIRE ** 2 * .02 * np.arange(len(pasos))).argmin(1)]
    paso = cerca(V, cual[:, None], SUAVE * .6)
    u = u0 + (u - u0) * paso
    despues, mas2 = (x[:, 0] for x in choques(todos, u[mira][:, None, :]))
    mejora = despues.sum() < antes.sum()
    n = lambda x: f"{int((x > AIRE + .002).sum())}/{int((x > AIRE + .008).sum())}"
    decir(f"{q.nombre} cede: puntos atravesados por más de 3 y de 14 mm, {n(mas)} -> {n(mas2)} de {len(mira)}; todo sumado, {antes.sum() * 1e4:.0f} -> {despues.sum() * 1e4:.0f} en {len(Ds)} cuadros; de cada cambio quedó el {100 * cual.mean():.0f} %"
          + ("" if mejora else "; queda como estaba"))
    return u if mejora else u0
