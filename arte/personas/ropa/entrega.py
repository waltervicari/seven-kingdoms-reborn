"""El puente entre el sastre y armar.py: toma una prenda ya caída (molde.Prenda o fundas) y arma la prendas.Prenda que va al juego.

Hace cuatro cosas: le da canto a los bordes, acomoda los paños en la textura, le pone los pesos del esqueleto, y le pasa al pincel el lienzo
con lo que sabe del molde (el hilo, los bordes y las costuras). 7k-moderno. GPL-3.0-or-later.
"""
import numpy as np

import cuerpo as C
import esqueleto as E
import malla as M
import nativo as N
import prendas as R
from medidas import METRO, de, suave, unidad

MARGEN = .010                                       # entre paños, en metros de tela


def normales(P, tri, n=None):
    a, b, c = (P[tri[:, k]] for k in range(3))
    f = np.cross(b - a, c - a)
    return unidad(np.stack([np.bincount(tri.ravel(), np.repeat(f[:, k], 3), n or len(P)) for k in range(3)], 1))


# ---------------------------------------------------------------- lo mismo que hace armar.py, más rápido
def _apurar():
    """Las mallas de la ropa son diez veces más finas que las del cuerpo: con las cuentas en Python, vestir a uno tardaba cinco minutos.
    Reemplaza, para todo lo que arma armar.py y también para la piel y el pelo, malla.reducir, malla.raster y la oclusión de piel.py por las de tela.c."""
    import piel

    despacio = M.reducir

    def reducir(m, objetivo, imp=None, borde=4.0, aplanar=None):
        V, T = m["V"], m["T"]
        if len(T) <= objetivo:
            return m
        ll = np.concatenate([T.reshape(-1, 1).astype(float), np.round(m["UV"].reshape(-1, 2), 6)], 1)
        esq, F_ = np.unique(ll, axis=0, return_inverse=True)
        F_ = F_.reshape(-1, 3)
        uv = np.zeros((len(esq), 2))
        uv[F_.ravel()] = m["UV"].reshape(-1, 2)
        n = len(V)
        lin = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
        ce = np.sort(np.concatenate([F_[:, [0, 1]], F_[:, [1, 2]], F_[:, [2, 0]]]), 1) @ np.array([len(esq), 1])
        clave = np.sort(lin, 1).astype(np.int64) @ np.array([n, 1])
        o = np.argsort(clave, kind="stable")
        k, ini, cu = np.unique(clave[o], return_index=True, return_counts=True)
        solo = cu == 1
        cose = ~solo & (ce[o[ini]] != ce[o[np.minimum(ini + 1, len(o) - 1)]])
        g = np.bincount(np.stack([k // n, k % n], 1)[solo | cose].ravel(), minlength=n)
        b = np.bincount(np.stack([k // n, k % n], 1)[solo].ravel(), minlength=n)
        # 0, libre; 1, en una costura o un borde; 2, donde se cruzan: no se mueve
        fijo = np.where(g == 0, 0, np.where((g == 2) & (b != 1), 1, 2))
        esc = max(np.ptp(V, 0).max(), 1e-9)
        giro = np.linalg.det(np.stack([uv[F_[:, 1]] - uv[F_[:, 0]], uv[F_[:, 2]] - uv[F_[:, 0]]], 1))
        espejado = np.median(giro) < 0
        T2, E2 = N.aliviar(V / esc, T, F_, np.zeros(1), uv * ([-1, 1] if espejado else [1, 1]), fijo, np.ones(n) if imp is None else imp, objetivo)
        r = M.quedan(dict(m, T=T2, UV=uv[E2]) | ({} if imp is None else {"imp": np.asarray(imp, float)[np.unique(T2)]}), np.ones(len(T2), bool))
        if len(T2) > objetivo:                                         # las esquinas que no mueve no lo dejaron llegar: lo que falta, como siempre
            r = despacio(r, objetivo, r.get("imp"), borde)
        r.pop("imp", None)
        return r

    def raster(uv, attr, ancho, alto=None):
        alto = alto or ancho
        im, quien = N.triangulos(uv * [ancho, alto], attr, ancho, alto)
        return im.astype(np.float64), quien >= 0

    def arbol(ms):
        m = M.juntar([{"V": x["V"], "T": x["T"]} for x in ms])
        return N.Arbol(m["V"], m["T"])

    antes = piel.oclusion

    def oclusion(P, Nn, bvh, rayos=48, lejos=.35, sale=.002):
        return bvh.cielo(P, Nn, piel._direcciones(rayos), lejos, sale) if isinstance(bvh, N.Arbol) else antes(P, Nn, bvh, rayos, lejos, sale)
    M.reducir, M.raster, piel.arbol, piel.oclusion = reducir, raster, arbol, oclusion


if getattr(M.reducir, "__module__", "") == "malla":
    _apurar()


# ---------------------------------------------------------------- el canto
def con_canto(p):
    """La tela sigue un poco más allá del borde y se dobla para adentro: así tiene espesor y, desde abajo, revés. En la textura es la continuación del paño."""
    us, inv = np.unique(p.une, return_inverse=True)
    V, st, isla, tri = p.P[us], p.st, p.isla, p.tri
    r = dict(V=V, inv=inv, st=st, isla=isla, tri=tri)
    if not len(p.libre) or not p.dobladillo:
        return r
    Nn = normales(V, inv[tri], len(us))[inv]
    ide = {}
    for a, b in p.libre:                             # los bordes van en el sentido del contorno: la tela queda a la izquierda
        ds, dP = st[b] - st[a], p.P[b] - p.P[a]
        ns, nP = np.array([-ds[1], ds[0]]), np.cross(Nn[a] + Nn[b], dP)
        for v in (a, b):
            q = ide.setdefault(int(v), [np.zeros(2), np.zeros(3)])
            q[0] += unidad(ns)
            q[1] += unidad(nP)
    orden = {v: j for j, v in enumerate(ide)}
    m, mv = len(st), len(V)
    # los que comparten punto (el borde que cruza una costura) comparten también el canto
    junta = {}
    st2, isla2, V2, inv2 = [], [], [], []
    for v, (ns, nP) in ide.items():
        ns, nP = unidad(ns), unidad(nP)
        w = int(inv[v])
        nuevo = w not in junta
        if nuevo:
            junta[w] = mv + len(V2)
        for j, (afuera, hondo, sube) in enumerate(((p.grueso, 1.0, .0), (p.grueso + p.dobladillo, 1.25, p.dobladillo))):
            st2.append(st[v] - ns * afuera), isla2.append(isla[v]), inv2.append(junta[w] + j)
            if nuevo:
                V2.append(V[w] - Nn[v] * p.grueso * hondo + nP * sube)
    tr = []
    for a, b in p.libre:
        A, B = [a] + [m + 2 * orden[int(a)] + j for j in range(2)], [b] + [m + 2 * orden[int(b)] + j for j in range(2)]
        for j in range(2):
            tr += [(B[j], A[j], A[j + 1]), (B[j], A[j + 1], B[j + 1])]
    return dict(V=np.concatenate([V, V2]), inv=np.concatenate([inv, inv2]).astype(int), st=np.concatenate([st, st2]), isla=np.concatenate([isla, isla2]), tri=np.concatenate([tri, tr]).astype(int))


# ---------------------------------------------------------------- los paños en la textura
def acomodar(st, isla, tri, dens):
    """Pone los paños uno al lado del otro ocupando poco, derechos o acostados, por su silueta y no por su caja. Devuelve por paño (giro, dx, dy, escala)."""
    hojas = []
    for k in np.unique(isla[tri[:, 0]]):
        q = st[tri[isla[tri[:, 0]] == k]] * dens[k]
        hojas.append((k, q, q.reshape(-1, 2).min(0), q.reshape(-1, 2).max(0)))
    if len(hojas) == 1:
        k, q, lo, hi = hojas[0]
        return {k: (0, *(-lo), dens[k])}
    hojas.sort(key=lambda h: (-np.prod(h[3] - h[2]), h[0]))
    total = sum(np.prod(h[3] - h[2]) for h in hojas)
    paso = max(np.sqrt(total) / 90, .004)
    mejor = None
    for forma in (.6, .8, 1.0, 1.25, 1.6):              # qué tan ancha sale la hoja
        W = int(np.sqrt(total * forma) / paso) + 2
        n = 512
        lleno, res, alto, bien = np.zeros((n, n), np.float32), {}, 0, True
        for k, q, lo, hi in hojas:
            w, h = ((hi - lo + 2 * MARGEN) / paso).astype(int) + 2
            uv = (q - lo + MARGEN) / paso
            _, qu = N.triangulos(uv, np.zeros((len(uv), 3, 1)), w, h)
            m = qu >= 0
            i = np.concatenate([uv.reshape(-1, 2), uv.mean(1), (uv + np.roll(uv, 1, 1)).reshape(-1, 2) / 2]).astype(int)
            m[np.clip(i[:, 1], 0, h - 1), np.clip(i[:, 0], 0, w - 1)] = True
            m = m | np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1)
            F0, op = np.fft.rfft2(lleno, (2 * n, 2 * n)), None
            for g in (0, 1):
                mm = m.T[:, ::-1] if g else m
                if mm.shape[1] > W or mm.shape[0] > n:
                    continue
                c = np.fft.irfft2(F0 * np.conj(np.fft.rfft2(mm.astype(np.float32), (2 * n, 2 * n))), (2 * n, 2 * n))[:n - mm.shape[0] + 1, :W - mm.shape[1] + 1]
                y, x = np.nonzero(c < .5)
                if len(y):
                    j = np.lexsort((x, y + mm.shape[0]))[0]
                    if op is None or y[j] + mm.shape[0] < op[0]:
                        op = (y[j] + mm.shape[0], g, x[j], y[j], mm)
            if op is None:
                bien = False
                break
            t, g, x, y, mm = op
            lleno[y:y + mm.shape[0], x:x + mm.shape[1]] += mm
            alto = max(alto, t)
            # del paño al lugar: derecho, (s, t) - lo; acostado, (H - t, s)
            res[k] = (g, x * paso + (MARGEN - lo[0] if not g else mm.shape[1] * paso - MARGEN + lo[1]), y * paso + (MARGEN - lo[1] if not g else MARGEN - lo[0]), dens[k])
        if bien and (mejor is None or alto * W < mejor[0]):
            mejor = (alto * W, res)
    return mejor[1]


def ubicar(st, donde):
    g, dx, dy, e = donde
    q = st * e
    return (np.stack([-q[..., 1], q[..., 0]], -1) if g else q) + [dx, dy]


# ---------------------------------------------------------------- pesos
H = {n: i for i, n in enumerate(E.HUESOS)}


def pesos(p, c, V, T):
    """Los del cuerpo que tiene debajo, suavizados; de la cintura para abajo, lo suelto sigue a los huesos de la falda. p.pesa: "ropa", "falda", "faldellin", "capa", "espalda", "manto", "capucha" o un hueso."""
    if p.pesa in H:
        W = np.zeros((len(V), len(H)))
        W[:, H[p.pesa]] = 1
        return W
    if not hasattr(c, "_arbol"):
        c._arbol = N.Arbol(c.malla["V"], c.malla["T"])
    cual, w = c._arbol.cercanos(V)
    W = np.einsum("ij,ijk->ik", w, c.malla["W"][c.malla["T"][cual]])
    for l in "di":                                              # la tela no cierra los dedos
        for h in ("dedos", "yemas", "pulgar"):
            W[:, H[f"mano_{l}"]] += W[:, H[f"{h}_{l}"]]
            W[:, H[f"{h}_{l}"]] = 0
    if p.suaviza:
        W = R.promediar(W, T, p.suaviza)
    x, y, z = V.T
    if p.pesa in ("falda", "faldellin"):
        W = R.pesos_de_falda(V, W, *p.falda, cruza=getattr(p, "cruza", .05))
        if p.pesa == "faldellin":                      # corta y ceñida, la lleva el muslo: colgada sólo de los huesos de la falda, en un paso largo la pierna la atravesaba
            medio = {"del": suave(.040, .070, np.abs(V[:, 0])) if hasattr(p, "cruza") else 1, "tra": 1}        # con `cruza`, lo del medio va con el paño que le cuelga encima
            for l in "di":
                for h, k in (("del", .72), ("tra", .30)):
                    x = W[:, H[f"falda_{h}_{l}"]] * k * medio[h]
                    W[:, H[f"falda_{h}_{l}"]] -= x
                    W[:, H[f"muslo_{l}"]] += x
    elif p.pesa == "manto":                           # una capa ancha, sobre una túnica larga: las hojas de adelante van con la falda, como la túnica; la espalda, como una capa
        W = _de_la_espalda(R.pesos_de_falda(V, W, *p.falda), V, .72)
    elif p.pesa == "capa":
        W = _de_la_espalda(W, V, .72)
    elif p.pesa == "espalda":                         # una capa apoyada en la espalda y en la falda, como la de los persas (persa._entregar): colgada sólo de sus huesos, al echarse adelante en un golpe la atravesaban la espalda y la faja
        W = R.pesos_de_falda(V, W, .585, .500, (.38, .12))
        bajo, medio = suave(.82, .74, z), suave(.70, .62, z)
        for l in "" if getattr(p, "con_brazos", False) else "di":      # los brazos no la arrastran, salvo que los tape
            for h in ("brazo", "antebrazo", "mano"):
                m = W[:, H[f"{h}_{l}"]] * (bajo if h == "brazo" else 1)
                W[:, H[f"{h}_{l}"]] -= m
                W[:, H["pecho"]] += m * (1 - medio)
                W[:, H["columna"]] += m * medio
        b = .30 * suave(.50, .30, z)
        W *= (1 - b)[:, None]
        W[:, H["capa_baja"]] += b                     # el vuelo, abajo
    elif p.pesa == "capucha":                         # de los hombros sólo toma el pecho y algo de los brazos: la esclavina no se abre al moverlos
        for l in "di":
            for h in ("antebrazo", "mano"):
                W[:, H[f"brazo_{l}"]] += W[:, H[f"{h}_{l}"]]
                W[:, H[f"{h}_{l}"]] = 0
            k = W[:, H[f"brazo_{l}"]] * .45
            W[:, H[f"brazo_{l}"]] -= k
            W[:, H["pecho"]] += k
    return W


def _de_la_espalda(W, V, desde):
    k = suave(desde + .06, desde - .06, V[:, 2])[:, None] * suave(-.01, .03, V[:, 1])[:, None]
    b = suave(.60, .50, V[:, 2])[:, None]
    W = W * (1 - k)
    W[:, H["capa"]:H["capa"] + 1] += k * (1 - b)
    W[:, H["capa_baja"]:H["capa_baja"] + 1] += k * b
    return W


# ---------------------------------------------------------------- la prenda para armar.py
class Lienzo:
    """Lo que un pincel (telas.py) recibe, píxel por píxel, en metros:
    s, t: el lugar en el molde, o sea a lo largo de los hilos. p, n: el lugar y la normal en el cuerpo. pano: el nombre del paño; islas y cual, para distinguirlos.
    borde, borde_s: distancia al borde libre y recorrido por él; costura, costura_s: a la costura. hueco.fino, .medio, .ancho: de -1 (fondo de un pliegue) a 1 (lomo). ao: cuánto cielo ve.
    Lo que el pincel completa: h (relieve, en metros), color (sRGB), rug, metal, reino, tinte."""

    def ruido(s, escala, octavas=4, semilla=0, estira=(1, 1)):
        return N.ruido(np.stack([(s.s + s.cual * 3.7) * estira[0], s.t * estira[1]], -1), escala, octavas, semilla)

    def ruido3(s, escala, octavas=4, semilla=0):
        return N.ruido(s.p, escala, octavas, semilla)

    def en(s, pano):
        """1 en ese paño, 0 en los demás."""
        return (s.cual == s.islas.index(pano)).astype(np.float32) if pano in s.islas else np.zeros(s.s.shape, np.float32)

    def poner(s, m, color=None, rug=None, metal=None, reino=None, tinte=None):
        m = np.asarray(m, np.float32)
        if color is not None:
            s.color = s.color * (1 - m[..., None]) + np.asarray(color, np.float32) * m[..., None]
        for n, x in (("rug", rug), ("metal", metal), ("reino", reino), ("tinte", tinte)):
            if x is not None:
                setattr(s, n, getattr(s, n) * (1 - m) + np.asarray(x, np.float32) * m)


def _pintor(p, q, uv, esc, nombres):
    """Lo que armar.py llama con su lienzo: arma el de acá, pinta y le devuelve el resultado."""
    st, isla, tri = q["st"], q["isla"], q["tri"]
    pinceles = {i: (x.pincel or p.pincel) for i, x in enumerate(p.panos)}

    def pinta(L):
        alto, ancho = L.uv.shape[:2]
        # de las UV de la prenda a los píxeles de este rectángulo: una cuenta lineal, que se saca de donde hay malla (el margen trae valores repetidos)
        a, b = _recta(L.uv[..., 0])
        c_, d = _recta(L.uv[..., 1].T)
        aP = lambda x: np.stack([(x[..., 0] - b) / a + .5, (x[..., 1] - d) / c_ + .5], -1)
        esq = aP(uv[tri])
        im, quien = N.triangulos(esq, np.concatenate([st[tri], q["V"][q["inv"][tri]]], -1), ancho, alto)
        hay = quien >= 0
        K = Lienzo()
        cual = np.where(hay, isla[tri[:, 0]][np.maximum(quien, 0)], 0).astype(np.float32)
        lleno = M.rellenar(np.concatenate([im, cual[..., None]], -1), hay, 14)
        K.s, K.t, K.p, K.cual = lleno[..., 0], lleno[..., 1], lleno[..., 2:5], np.round(lleno[..., 5])
        K.islas, K.prenda = nombres, p
        K.ao = np.clip(L.ao, 0, 1).astype(np.float32)
        K.texel = abs(a) * esc
        # la malla se simuló de a p.paso: se la alisa a esa escala, para que en los lomos y en los huecos no se vean las facetas
        K.p, _ = N.difuminar(K.p, max(1, p.paso * .5 / K.texel), hay.astype(np.float32) + 1e-4)
        K.n, _ = N.difuminar(L.N.astype(np.float32), max(1, p.paso * .4 / K.texel), hay.astype(np.float32) + 1e-4)
        K.n = unidad(K.n)
        f = (alto, ancho)
        K.borde, K.borde_s, K.costura, K.costura_s = (np.full(f, .2, np.float32) for _ in range(4))
        P0 = p.st
        for i in range(len(nombres)):
            m = K.cual == i
            if not m.any():
                continue
            w = np.stack([K.s[m], K.t[m]], -1)
            for k, seg in (("borde", p.libre), ("costura", p.costura)):
                seg = seg[p.isla[seg[:, 0]] == i] if len(seg) else seg
                if len(seg):
                    x, y = N.a_segmentos(w, P0[seg], .20)
                    getattr(K, k)[m], getattr(K, k + "_s")[m] = x, y

        class hueco:
            pass
        peso = hay.astype(np.float32) + 1e-4
        for nombre, r in (("fino", .005), ("medio", .014), ("ancho", .040)):
            Q, _ = N.difuminar(K.p, max(1, r / K.texel / 1.6), peso)
            setattr(hueco, nombre, np.clip(((K.p - Q) * K.n).sum(-1) / (r * .16), -1, 1).astype(np.float32))
        K.hueco = hueco
        K.h, K.rug, K.metal, K.reino, K.tinte = np.zeros(f, np.float32), np.full(f, .9, np.float32), *(np.zeros(f, np.float32) for _ in range(3))
        K.color = np.full(f + (3,), .5, np.float32)
        campos = ("h", "color", "rug", "metal", "reino", "tinte")
        listo = {k: getattr(K, k).copy() for k in campos}
        for pin in dict.fromkeys(pinceles.values()):                 # cada pincel pinta todo, y de cada paño queda el suyo
            for k in campos:
                setattr(K, k, listo[k].copy() * 0 + (.9 if k == "rug" else .5 if k == "color" else 0))
            pin(K)
            m = np.isin(K.cual, [i for i, x in pinceles.items() if x is pin])
            for k in campos:
                v = np.nan_to_num(np.asarray(getattr(K, k)))
                listo[k][m] = np.broadcast_to(v, listo[k].shape)[m]
        L.color, L.rug, L.metal, L.reino, L.tinte = np.clip(listo["color"], 0, 1).astype(float), listo["rug"].astype(float), listo["metal"].astype(float), listo["reino"].astype(float), listo["tinte"].astype(float)
        L.h = listo["h"].astype(float) / METRO
        # los huecos del relieve fino se oscurecen
        lap = K.h * 0 + listo["h"] - N.difuminar(listo["h"], max(1, .004 / K.texel))
        L.ao = L.ao * np.clip(1 + .55 * np.clip(lap / .0010, -1, 0), .35, 1)
    return pinta


def _recta(u):
    """Pendiente y comienzo de una coordenada que crece parejo por columnas."""
    d = np.diff(u, axis=1)
    d = np.where(np.isfinite(d), d, 0)
    a = np.median(d[d > 1e-7])                                             # donde hay malla, que es casi todo, el paso es siempre el mismo
    m = np.abs(d - a) < .02 * a
    return a, np.median((u[:, :-1] - a * np.arange(u.shape[1] - 1))[m])


def entregar(p, c, tris=None, dens=None, clase=None, tapa=True, **mas):
    """Una prenda para la lista de armar.py. tris: triángulos de cerca, a la cámara de juego y de lejos."""
    q = con_canto(p)
    nombres = [x.nombre for x in p.panos]
    donde = acomodar(q["st"], q["isla"], q["tri"], [x.dens for x in p.panos])
    uv = np.zeros((len(q["st"]), 2))
    for k, d in donde.items():
        m = q["isla"] == k
        uv[m] = ubicar(q["st"][m], d)
    esc = max((uv[q["tri"]].reshape(-1, 2).max(0)).max(), 1e-6)            # cuántos metros son 1 de UV
    uv = uv / esc
    V, T = q["V"] / METRO, q["inv"][q["tri"]]
    m = dict(V=V, T=T, UV=uv[q["tri"]], N=normales(V, T, len(V)))
    m["W"] = pesos(p, c, V, T)
    m["canto"] = np.arange(len(T)) >= len(p.tri)                              # el dobladillo: de cerca da espesor; con pocos triángulos, asoma en picos
    area = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1).sum() / 2
    if tris is None:
        tris = p.triangulos or (int(300 + 3400 * area), int(90 + 900 * area), int(24 + 240 * area))
    r = R.Prenda(p.nombre, m, _pintor(p, q, uv, esc, nombres), None, tris, dens or p.dens, tapa, p.clase if clase is None else clase, borra=p.borra, **mas)
    r.entera = getattr(p, "entera", False)
    return r


def entregar_todo(prendas, c, total=(6000, 1700, 460), **de_una):
    """Todas las de alguien, de adentro para afuera, con los triángulos repartidos: total es lo que le toca a la ropa de cerca, a la cámara de juego y de lejos
    (el resto, hasta los límites de probar_gente.gd, es de la piel y el pelo). Cada una lleva según lo que se ve de ella y su `importa` (1; la cabeza y las armas, 2).
    La que tiene `niveles=2` no va de lejos; `niveles=4`, va siempre, por chica que sea (un detalle que ahí sólo le saca triángulos a lo demás); con 1, sólo de cerca."""
    r = [entregar(p, c, **de_una.get(p.nombre, {})) for p in prendas]
    # lo que se ve: la superficie que no tapan las que van encima
    peso = []
    for i, (p, q) in enumerate(zip(prendas, r)):
        m = q.malla
        a = np.linalg.norm(np.cross(m["V"][m["T"][:, 1]] - m["V"][m["T"][:, 0]], m["V"][m["T"][:, 2]] - m["V"][m["T"][:, 0]]), axis=1) / 2
        ve = 1.0
        encima = [x.malla for x in r[i + 1:] if x.tapa]
        if encima:
            arbol = N.Arbol(*(lambda j: (j["V"], j["T"]))(M.juntar([{"V": x["V"], "T": x["T"]} for x in encima])))
            k = np.linspace(0, len(m["T"]) - 1, min(500, len(m["T"]))).astype(int)
            cen, nor = m["V"][m["T"][k]].mean(1), unidad(m["N"][m["T"][k]].mean(1))
            ve = float(((arbol.cielo(cen, nor, np.array([[0, 0, 1.0], [.6, 0, .8], [-.6, 0, .8], [0, .6, .8], [0, -.6, .8]]), .10, .001) > .6) * a[k]).sum() / a[k].sum())
        peso.append((a.sum() * max(ve, .02), getattr(p, "importa", 1.0)))
    S = np.array([x for x, _ in peso])
    w = np.array([x ** .62 * i for x, i in peso])                        # las chicas llevan más de lo que les toca por superficie: tienen más forma
    for n, t in enumerate(total):
        va = np.array([getattr(p, "niveles", 3) for p in prendas])
        esta = (np.ones(len(r), bool) if n == 0 else S > (.0016 if n == 1 else .006)) & (n < va) | (va > 3)
        cuota = t * w * esta / (w * esta).sum()
        for q, x in zip(r, cuota):
            q.tris = tuple(list(q.tris[:n]) + [int(round(x / 2) * 2)] + list(q.tris[n + 1:]))
    return r
