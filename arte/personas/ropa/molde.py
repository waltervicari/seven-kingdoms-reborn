"""Corta, cose y deja caer una prenda, como un sastre: paños planos, costuras y el peso de la tela.

Un paño se dibuja plano y en metros. De ese dibujo salen las tres cosas que tienen que coincidir: cuánta tela hay (la simulación no la
estira), dónde va la trama y las costuras, y las coordenadas de la textura. Los tres pasos:

    p = Prenda("tunica", [adelante, atras], costuras=[("adelante", "hombro_d", "atras", "hombro_d"), ...])
    p.cortar(paso=.013)
    p.caer(cuerpo, encima_de=[camisa], aprieta=[(dónde, altura, .012, .8, 1.6)])

Da siempre lo mismo para la misma entrada. 7k-moderno. GPL-3.0-or-later.
"""
import numpy as np

from medidas import unidad


def largo(p):
    return np.linalg.norm(np.diff(p, axis=0), axis=1).sum()


def repartir(p, n):
    """n + 1 puntos a la misma distancia sobre la línea quebrada p."""
    p = np.asarray(p, float)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    t = np.linspace(0, s[-1], n + 1)
    return np.stack([np.interp(t, s, p[:, k]) for k in range(p.shape[1])], 1)


def dentro(poli, q):
    """Qué puntos de q caen adentro del polígono."""
    a, b = poli, np.roll(poli, -1, 0)
    r = np.zeros(len(q), bool)
    for (x0, y0), (x1, y1) in zip(a, b):
        if y0 != y1:
            c = (y0 > q[:, 1]) != (y1 > q[:, 1])
            r ^= c & (q[:, 0] < (x1 - x0) * (q[:, 1] - y0) / (y1 - y0) + x0)
    return r


def distancia(q, segs, bloque=20000):
    """De cada punto de q (n, 2) al más cercano de los segmentos (m, 2, 2). Devuelve la distancia y a cuánto de recorrido de la lista queda."""
    if not len(segs):
        return np.full(len(q), 9.0), np.zeros(len(q))
    a, d = segs[:, 0], segs[:, 1] - segs[:, 0]
    l2 = np.maximum((d * d).sum(1), 1e-14)
    s0 = np.concatenate([[0], np.cumsum(np.sqrt(l2))[:-1]])
    R, S = np.empty(len(q)), np.empty(len(q))
    for i in range(0, len(q), bloque):
        w = q[i:i + bloque, None] - a
        t = np.clip((w * d).sum(-1) / l2, 0, 1)
        e = np.linalg.norm(w - t[..., None] * d, axis=-1)
        k = e.argmin(1)
        f = np.arange(len(k))
        R[i:i + bloque], S[i:i + bloque] = e[f, k], s0[k] + t[f, k] * np.sqrt(l2[k])
    return R, S


class Pano:
    """lados: nombre -> línea quebrada en el plano (metros). orden: cómo se recorren en sentido contrario al reloj, visto de afuera;
    con "-" adelante, al revés. poner: del plano al lugar donde arranca, alrededor del cuerpo."""

    def __init__(s, nombre, lados, orden, poner, pincel=None, dens=1.0):
        s.nombre, s.lados, s.orden, s.poner, s.pincel, s.dens = nombre, {k: np.asarray(v, float) for k, v in lados.items()}, orden, poner, pincel, dens


class Prenda:
    """Lo que sale de acá, y también de fundas.py. Todo lo demás (horno.py, vestir.py) trabaja con esto:
    st (n, 2): dónde está cada punto en su paño, en metros; isla (n): qué paño; P (n, 3): dónde queda en el cuerpo; tri (m, 3);
    une (n): los puntos cosidos entre sí comparten número; libre: segmentos de borde sin coser (pares de puntos); costura: los cosidos."""

    def __init__(s, nombre, panos, costuras=(), pincel=None, **mas):
        s.nombre, s.panos, s.costuras, s.pincel = nombre, panos, list(costuras), pincel
        s.dobladillo = .012                     # cuánto se dobla el canto para adentro en los bordes libres; 0, sin canto
        s.grueso = .004
        s.pesa, s.suaviza, s.falda = "ropa", 4, ()   # con qué se mueve: entrega.pesos
        s.triangulos = None                     # (cerca, juego, lejos); si no, según su superficie
        s.dens, s.clase, s.importa = 1.0, 0, 1.0
        s.borra = ()                            # regiones de piel que no deja nunca (cuerpo.REGIONES), aunque al moverse asomaran
        s.__dict__.update(mas)

    # ---------------------------------------------------------------- cortar
    def cortar(s, paso=.013):
        import bpy  # noqa: F401
        from mathutils.geometry import delaunay_2d_cdt
        s.paso = paso
        idx = {p.nombre: p for p in s.panos}
        cuantos = {}
        for a, la, b, lb in s.costuras:
            n = max(1, round((largo(idx[a].lados[la]) + largo(idx[b].lados[lb])) / 2 / paso))
            cuantos[a, la] = cuantos[b, lb] = n
        st, isla, tri, libre, donde = [], [], [], [], {}
        n0 = 0
        for k, p in enumerate(s.panos):
            pts, segs = [], []
            for q in p.orden:
                l = q.lstrip("-")
                n = cuantos.get((p.nombre, l)) or max(1, round(largo(p.lados[l]) / paso))
                r = repartir(p.lados[l], n)
                ids = []
                for x in r:
                    for i in ([0, len(pts) - 1] if pts else []):
                        if np.linalg.norm(pts[i] - x) < 1e-7:
                            ids.append(i)
                            break
                    else:
                        # al recorrer un lado al revés los puntos se agregan igual en su orden propio; el anillo se arma después
                        ids.append(len(pts))
                        pts.append(x)
                donde[p.nombre, l] = np.array(ids) + n0
                segs.append(ids if q[0] != "-" else ids[::-1])
            pts = np.array(pts)
            # puntos repetidos entre lados (las esquinas) que no quedaron pegados al agregarlos
            rep = np.arange(len(pts))
            for i in range(len(pts)):
                j = np.nonzero(np.linalg.norm(pts[:i] - pts[i], axis=1) < 1e-7)[0]
                if len(j):
                    rep[i] = rep[j[0]]
            aro = [rep[i] for g in segs for i in g[:-1]]
            aro = [a for a, b in zip(aro, aro[1:] + aro[:1]) if a != b]
            contorno = pts[aro]
            area = .5 * np.sum(contorno[:, 0] * np.roll(contorno[:, 1], -1) - np.roll(contorno[:, 0], -1) * contorno[:, 1])
            if area < 0:
                raise SystemExit(f"{s.nombre}, {p.nombre}: el orden de los lados va al revés")
            # adentro, una cuadrícula a lo largo de la trama y la urdimbre: en esos dos sentidos la tela no cede, y al sesgo sí
            lo, hi = contorno.min(0), contorno.max(0)
            ejes = [(np.arange(np.floor(lo[i] / paso), np.ceil(hi[i] / paso) + 1) + .5) * paso for i in (0, 1)]
            g = np.stack(np.meshgrid(*ejes), -1).reshape(-1, 2)
            d, _ = distancia(g, np.stack([contorno, np.roll(contorno, -1, 0)], 1))
            g = g[dentro(contorno, g) & (d > paso * .58)]
            todos = np.concatenate([pts, g])
            v2, _, f2, ov, _, _ = delaunay_2d_cdt([tuple(x) for x in todos], [], [aro], 1, 1e-9)
            malos = [tuple(v2[i]) for i, o in enumerate(ov) if not o]
            if malos:
                raise SystemExit(f"{s.nombre}, {p.nombre}: el contorno se cruza en {malos[:4]}")
            de = np.array([o[0] for o in ov])
            f2 = np.array([[de[i] for i in f] for f in f2])
            f2 = rep_ext(rep, len(todos))[f2]
            a, b, c = (todos[f2[:, i]] for i in range(3))
            gira = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
            f2[gira < 0] = f2[gira < 0][:, ::-1]
            f2 = f2[np.abs(gira) > 1e-9]
            for kk in list(donde):
                if kk[0] == p.nombre:
                    donde[kk] = rep_ext(rep, len(todos))[donde[kk] - n0] + n0
            cosidos = {l for a, la, b, lb in s.costuras for x, l in ((a, la), (b, lb)) if x == p.nombre}
            for q in p.orden:
                l = q.lstrip("-")
                if l not in cosidos:
                    i = donde[p.nombre, l]
                    i = i if q[0] != "-" else i[::-1]
                    libre += list(zip(i[:-1], i[1:]))
            st.append(todos), isla.append(np.full(len(todos), k)), tri.append(f2 + n0)
            n0 += len(todos)
        s.st, s.isla, s.tri, s.libre = np.concatenate(st), np.concatenate(isla), np.concatenate(tri), np.array(libre, int).reshape(-1, 2)
        s.donde = donde
        # lo cosido
        une = np.arange(n0)

        def raiz(i):
            while une[i] != i:
                i = une[i]
            return i
        pares, cos = [], []
        for a, la, b, lb in s.costuras:
            i, j = donde[a, la], donde[b, lb]
            pares += list(zip(i, j))
            cos += list(zip(i[:-1], i[1:])) + list(zip(j[:-1], j[1:]))
            for x, y in zip(i, j):
                x, y = raiz(x), raiz(y)
                une[max(x, y)] = min(x, y)
        s.une = np.array([raiz(i) for i in range(n0)])
        s.pares, s.costura = np.array(pares, int).reshape(-1, 2), np.array(cos, int).reshape(-1, 2)
        # los puntos que no usa nadie (esquinas repetidas) se sacan
        usa = np.zeros(n0, bool)
        usa[s.tri] = True
        nuevo = np.cumsum(usa) - 1
        s.st, s.isla = s.st[usa], s.isla[usa]
        s.tri, s.libre, s.pares, s.costura = nuevo[s.tri], nuevo[s.libre], nuevo[s.pares], nuevo[s.costura]
        s.donde = {k: nuevo[v] for k, v in s.donde.items()}
        s.une = nuevo[s.une[usa]]
        s.P = np.concatenate([p.poner(s.st[s.isla == k]) for k, p in enumerate(s.panos)])
        return s

    # ---------------------------------------------------------------- caer
    def malla_fisica(s):
        """La malla con las costuras cerradas y lo que la tela quiere medir: aristas, dobleces y masa, sacados del molde."""
        us, inv = np.unique(s.une, return_inverse=True)
        t = inv[s.tri]
        q = s.st[s.tri]
        a, b, c = q[:, 0], q[:, 1], q[:, 2]
        area = np.abs((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])) / 2
        n = len(us)
        masa = np.bincount(t.ravel(), np.repeat(area / 3, 3), n)
        lados = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
        mide = np.concatenate([np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1), np.linalg.norm(a - c, axis=1)])
        cot = lambda u, v: (u * v).sum(1) / np.maximum(np.abs(u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]), 1e-9)
        # en cada triángulo y arista: la cotangente de cada punta y el punto de enfrente
        cot0 = np.concatenate([cot(b - a, c - a), cot(c - b, a - b), cot(a - c, b - c)])
        cot1 = np.concatenate([cot(a - b, c - b), cot(b - c, a - c), cot(c - a, b - a)])
        frente, ar = np.concatenate([t[:, 2], t[:, 0], t[:, 1]]), np.tile(area, 3)
        da = lados[:, 0] > lados[:, 1]
        lados = np.where(da[:, None], lados[:, ::-1], lados)
        cot0, cot1 = np.where(da, cot1, cot0), np.where(da, cot0, cot1)
        clave = lados[:, 0].astype(np.int64) * n + lados[:, 1]
        o = np.argsort(clave, kind="stable")
        k, ini, cu = np.unique(clave[o], return_index=True, return_counts=True)
        e = np.stack([k // n, k % n], 1)
        l0 = np.add.reduceat(mide[o], ini) / cu
        rumbo = np.concatenate([b - a, c - b, a - c])
        sesgo = (2 * rumbo[:, 0] * rumbo[:, 1] / np.maximum((rumbo ** 2).sum(1), 1e-12)) ** 2
        sesgo = np.where(cu == 2, np.add.reduceat(sesgo[o], ini) / cu, 0)         # los bordes van con dobladillo: no ceden
        i, j = o[ini[cu == 2]], o[ini[cu == 2] + 1]
        dob = np.concatenate([lados[i], frente[i][:, None], frente[j][:, None]], 1)
        kb = np.stack([cot1[i] + cot1[j], cot0[i] + cot0[j], -cot0[i] - cot1[i], -cot0[j] - cot1[j]], 1)
        return dict(us=us, inv=inv, t=t, masa=masa, e=e, l0=l0, dob=dob, kb=kb, area=ar[i] + ar[j], n=n, sesgo=sesgo)

    def caer(s, cuerpo, encima_de=(), aprieta=(), segundos=2.6, sub=22, peso=.35, dobla=2e-5, estira=1e-7, cede=.05, viscosa=.06, separa=.006, roce=.45, grosor=.009, frena=1.2, frena_fin=9.0, empuje=.0015, gravedad=9.81, fija=None, plancha=2):
        """La tela cae sobre el cuerpo y sobre las prendas de encima_de, ya caídas. cede: cuánto se estira al sesgo (cuero, .002; malla de hierro, .5).
        aprieta: lista de aros (peso por punto 0 o 1, altura a la que se llevan o None, hasta qué distancia del cuerpo, cuándo empieza y cuándo termina, y si se quiere a cuánto se frunce: .8).
        peso, en kg/m2, y dobla (cuánto se resiste a doblarse): lino .18 y 6e-6, lana .4 y 3e-5, cuero 1 y 4e-4, malla de hierro 8 y 1e-5 (no se resiste: cae pesada)."""
        import nativo
        f = s.malla_fisica()
        c = cuerpo.campo()
        if encima_de:
            c = c.copia()
            for q in encima_de:
                c.tela(*q.cerrada())
        w = 1 / np.maximum(f["masa"] * peso, 1e-9)
        if fija is not None:
            w[np.maximum.reduceat(fija[np.argsort(f["inv"], kind="stable")], np.concatenate([[0], np.cumsum(np.bincount(f["inv"]))[:-1]])) > .5] = 0
        # los vecinos hasta el segundo anillo no chocan entre sí
        n, e = f["n"], f["e"]
        d = np.concatenate([e, e[:, ::-1]])
        d = d[np.lexsort((d[:, 1], d[:, 0]))]
        ini = np.searchsorted(d[:, 0], np.arange(n + 1))
        v0, v1 = [0], []
        for i in range(n):
            v = d[ini[i]:ini[i + 1], 1]
            r = np.unique(np.concatenate([v] + [d[ini[k]:ini[k + 1], 1] for k in v]))
            v1.append(r), v0.append(v0[-1] + len(r))
        x = s.P[f["us"]]
        dist, _ = c.en(x)
        ai, az, al, a0, a1, ad = [np.zeros(0)] * 6
        l0 = f["l0"].copy()
        for pw, z, lim, t0, t1, *frunce in aprieta:
            i = np.unique(f["inv"][pw > .5])
            if frunce:                                                # como un elástico cosido: la tela que sobra se reparte en pliegues, arriba y abajo
                en = np.isin(f["e"], i).all(1)
                l0[en] *= frunce[0]
            ai, al, a0, a1 = np.r_[ai, i], np.r_[al, np.full(len(i), lim)], np.r_[a0, np.full(len(i), t0)], np.r_[a1, np.full(len(i), t1)]
            az, ad = np.r_[az, np.full(len(i), -1.0) if z is None else z + s.st[f["us"][i], 1] - s.st[f["us"][i], 1].mean()], np.r_[ad, np.full(len(i), .11)]
        fps = 60
        x = nativo.caer(x, w, e, l0, estira + cede * f["sesgo"], f["dob"], f["kb"], f["area"] / (3 * dobla), c, np.array(v0), np.concatenate(v1), ai, az, al, a0, a1, ad,
                        pasos=int(segundos * fps), sub=sub, dt=1 / fps, g=gravedad, roce=roce, separa=separa, grosor=grosor, frena=frena, frena_fin=frena_fin, empuje=empuje, viscosa=viscosa)
        # una pasada de plancha: saca el temblor de un punto a otro y deja los pliegues
        for _ in range(plancha):
            g = np.stack([np.bincount(e.ravel(), x[e[:, ::-1].ravel(), k], n) for k in range(3)], 1) / np.bincount(e.ravel(), minlength=n)[:, None]
            borde = np.unique(f["inv"][s.libre]) if len(s.libre) else []
            g[borde] = x[borde]
            x = x + .5 * (g - x) * (w > 0)[:, None]
        d, g = c.en(x)
        x = x + g * (np.clip(separa - d, 0, .02) * (w > 0))[:, None]
        s.P = x[f["inv"]]
        s.capa = c
        return s

    def pegar(s):
        """Cierra las costuras: los puntos cosidos pasan a ser el mismo."""
        n = np.bincount(s.une, minlength=len(s.P))
        Q = np.stack([np.bincount(s.une, s.P[:, k], len(s.P)) for k in range(3)], 1) / np.maximum(n, 1)[:, None]
        s.P = Q[s.une]

    def cerrada(s):
        """La malla con las costuras pegadas: puntos y triángulos."""
        us, inv = np.unique(s.une, return_inverse=True)
        return s.P[us], inv[s.tri]


def rep_ext(rep, n):
    return np.concatenate([rep, np.arange(len(rep), n)])
