"""El cuerpo de los dioses que tienen forma de hombre (gran_sanador.py, dominamentes.py): el de una persona realista de arte/personas (MakeHuman), agrandado y más ancho de
hombros y de brazos que cualquier hombre, con su cara, su piel de foto con poros y sus ojos. Corre adentro de arte/personas/blender.sh, que es lo que hace construir.sh.

    c = cuerpo_sabio.Cuerpo(ficha, alto=3.9, sube=-2.4, ancho=1.22, brazo=1.28)
    c.V, c.T, c.datos      # la malla de 26.000 triángulos, y de cada esquina, sus UV de MakeHuman
    c.pesos                # f(P) -> (huesos, pesos), para cualquier cosa que vaya con el cuerpo
    c.piel(retoque)        # la pintura para S.Parte
    c.HUESOS               # {nombre: (punto, padre)}

Nunca se guarda ni se muestra una imagen de un cuerpo sin ropa: de la cadera para abajo no sale nada (c.sin_cadera). GPL-3.0-or-later. Parte de 7k-moderno.
"""
import numpy as np

import taller_sabios as S                         # pone los caminos

import base  # noqa: E402
import cuerpo as C  # noqa: E402
import esqueleto as E  # noqa: E402
import malla as M  # noqa: E402
import piel as PI  # noqa: E402

DEL_CUERPO = ["cadera", "columna", "pecho", "cuello", "cabeza"] + [f"{h}_{l}" for l in "di" for h in ("clavicula", "brazo", "antebrazo", "mano", "dedos", "yemas", "pulgar", "muslo", "pierna", "pie", "punta")]


class Cuerpo:
    def __init__(s, q, alto, sube, ancho=1.0, brazo=1.0, cabeza=1.0, pierna=1.0, marca=0.0):
        s.q, s.alto, s.sin_piernas = q, alto, False
        c = s.c = C.hacer(q)
        m = c.malla
        s._piel, s._rel = c.cara.piel()
        s._rug = np.asarray(c.cara.rugosidad(), float)[..., 1]
        foto = PI.imagen(base.uno(q.get("piel_imagen") or f"skins/{q['piel']}/{PI._foto(q['piel'])}"))[..., :3]
        lin, srgb = PI.lineal, PI.srgb
        tez = lin([int(q["tez"][i:i + 2], 16) / 255 for i in (1, 3, 5)])
        s._foto = srgb(lin(foto) * tez / PI._pecho(foto))
        # ------------ más ancho: cada tramo se ensancha alrededor de su propio eje
        s._a = {h: np.asarray(E.HUESOS[h][0], float) for h in DEL_CUERPO}
        s._hacer = {}
        for h in C.NOMBRES:
            L, t = np.eye(3), np.zeros(3)
            raiz = h.rsplit("_", 1)[0]
            lado = -1 if h.endswith("_d") else 1
            corre = np.array([lado * (ancho - 1) * .110, 0, 0])
            if raiz in ("columna", "pecho", "clavicula", "cadera"):
                k = ancho if raiz != "cadera" else 1 + (ancho - 1) * .35
                L = np.diag([k, 1 + (k - 1) * .6, 1])
            elif raiz in ("brazo", "antebrazo", "mano", "dedos", "yemas", "pulgar"):
                a, b = np.asarray(E.HUESOS[h][0], float), np.asarray(E.HUESOS[h][1], float)
                u = E.unidad(b - a)
                k = brazo if raiz in ("brazo", "antebrazo") else 1 + (brazo - 1) * .95
                L = np.outer(u, u) + (np.eye(3) - np.outer(u, u)) * k
                if raiz in ("mano", "dedos", "yemas", "pulgar"):      # la mano crece pareja, desde la muñeca
                    a = np.asarray(E.HUESOS["mano_" + h[-1]][0], float)
                    L = np.eye(3) * k
                t = a - L @ a + corre
            elif raiz in ("cabeza", "cuello", "pelo"):
                a = np.asarray(E.HUESOS["cuello"][0], float)
                L = np.eye(3) * cabeza
                t = a - L @ a
            elif raiz in ("muslo", "pierna"):
                a, b = np.asarray(E.HUESOS[h][0], float), np.asarray(E.HUESOS[h][1], float)
                u = E.unidad(b - a)
                L = np.outer(u, u) + (np.eye(3) - np.outer(u, u)) * pierna
                t = a - L @ a
            s._hacer[h] = (L, t)
        s.sube = np.array([0, 0, sube])
        s.W = m["W"]
        s.V = s.agrandar(marcar(m["V"], m["T"], m["W"], marca), m["W"])
        s.T, s.isla, s.region = m["T"], m["isla"], m["region"]
        s.datos = m["UV"]
        s.HUESOS = {}
        for h in DEL_CUERPO:
            padre = E.HUESOS[h][2]
            L, t = s._hacer[h]
            s.HUESOS[h] = (tuple((L @ s._a[h] + t) * alto + s.sube), padre if padre in DEL_CUERPO else None)
        ojos = c.ojos
        s.ojos = (s.agrandar(ojos["V"], ojos["W"]), ojos["T"], ojos["UV"])
        s._ojo = ojos["imagen"]
        from mathutils.kdtree import KDTree
        kd = KDTree(len(s.V))
        for i, p in enumerate(s.V):
            kd.insert(p, i)
        kd.balance()
        s._kd = kd

    def agrandar(s, V, W):
        """De la persona de altura 1 al dios, cada punto con los huesos que lo llevan."""
        r = np.zeros_like(V)
        for j, h in enumerate(C.NOMBRES):
            if W[:, j].any():
                L, t = s._hacer[h]
                r += W[:, j:j + 1] * (V @ L.T + t)
        return r * s.alto + s.sube

    def pesos(s, P, n=6):
        """Los del cuerpo más cercano, suavizados. Lo que va con dedos, capa o armas, con el que le sigue."""
        W = np.zeros((len(P), len(C.NOMBRES)))
        for i, p in enumerate(P):
            for _, k, d in s._kd.find_n(p, n):
                W[i] += s.W[k] / (d + .004 * s.alto)
        W /= W.sum(1, keepdims=True)
        j = [C.NOMBRES.index(h) for h in DEL_CUERPO]
        r = W[:, j]
        if s.sin_piernas:                         # lo que tiran los muslos, a la cadera
            k = [i for i, h in enumerate(DEL_CUERPO) if h.split("_")[0] in ("muslo", "pierna", "pie", "punta")]
            r[:, 0] += r[:, k].sum(1)
            q = [i for i in range(len(DEL_CUERPO)) if i not in k]
            return [DEL_CUERPO[i] for i in q], r[:, q]
        return DEL_CUERPO, r / np.maximum(r.sum(1, keepdims=True), 1e-9)

    def quedan(s, regiones, ademas=None):
        """La malla de esas regiones del cuerpo (cuerpo.REGIONES): (V, T, datos por esquina)."""
        k = np.isin(s.region, [C.REGIONES.index(r) for r in regiones])
        if ademas is not None:
            k &= ademas(s.V[s.T].mean(1))
        m = M.quedan(dict(V=s.V, T=s.T, UV=s.datos), k)
        return m["V"], m["T"], m["UV"]

    def piel(s, retoque=None, hondo=1.0, venas=0.0):
        """retoque(color lineal, P, N, cav, ao) -> color lineal."""
        def pinta(P, N, cav, ao, uv):
            cara = np.clip((P[:, 2] - s.sube[2]) / s.alto - .846, 0, .012) / .012 * (uv[:, 0] > .60)
            liso = PI.lineal(M.muestra(s._borrosa(), uv))                 # sin los lunares de la foto
            q = PI.lineal(M.muestra(s._foto, uv)) @ [.3, .5, .2] / np.maximum(liso @ [.3, .5, .2], 1e-3)
            col = liso * np.clip(q, .90, 1.15)[:, None] * (1 - cara)[:, None] + PI.lineal(M.muestra(np.asarray(s._piel, float), uv)) * cara[:, None]
            fino = np.clip(q - 1, -.18, .20)
            manchas = S.fractal(P / s.alto, 16, 3, 9)                    # la sangre no corre pareja: codos, hombros y pecho más rojos que el resto
            col = col * (1 + 1.15 * np.clip(cav, -.55, .45))[:, None] * (1 + np.stack([.10 * manchas, -.10 * manchas, -.12 * manchas], 1) * (1 - .6 * cara)[:, None])
            if retoque:
                col = retoque(col, P, N, cav, ao)
            rug = (.43 + .10 * S.fractal(P / s.alto, 40, 2, 4) + np.clip(-fino * .4, -.05, .12)) * (1 - cara) + M.muestra(s._rug[..., None], uv)[:, 0] * cara
            poros = S.fractal(P / s.alto, 330, 2, 3) * .00016 * s.alto
            return dict(color=PI.srgb(col), rug=rug, alto_px=fino * .0010 * s.alto * hondo + poros * hondo)
        return pinta

    def _borrosa(s):
        if not hasattr(s, "_b"):
            _, hay = M.raster(s.datos, np.zeros((len(s.datos), 3, 1)), s._foto.shape[1], s._foto.shape[0])
            k = hay[..., None].astype(float)          # sólo con piel: al lado del borde de cada pedazo la foto tiene otra cosa, y manchaba
            b = M.difuminar(k, 14)
            s._b = np.where(b > .02, M.difuminar(s._foto * k, 14) / np.maximum(b, .02), s._foto)
        return s._b

    def pinta_ojo(s, P, N, cav, ao, uv):
        return dict(color=M.muestra(s._ojo, uv)[:, :3], rug=.10, ao=1.0)

    def aro(s, hueso, f, gira=0.0, lejos=1.0, n=40, inclina=(0, 0, 0)):
        """La vuelta entera a ese tramo (0 en la articulación, 1 en la siguiente), apoyada sobre la piel: (puntos, para afuera)."""
        a = np.asarray(s.HUESOS[hueso][0], float)
        L, t = s._hacer[hueso]
        b = (L @ np.asarray(E.HUESOS[hueso][1], float) + t) * s.alto + s.sube
        u = S.unidad(b - a + np.asarray(inclina, float) * np.linalg.norm(b - a))
        return a + (b - a) * f, u


def marcar(V, T, W, cuanto):
    """Los músculos, más marcados: lo que sale, sale más, y lo que se hunde, se hunde más. La cara, las manos y los pies quedan como estaban."""
    if not cuanto:
        return V
    ar = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    n = np.maximum(np.bincount(ar.ravel(), minlength=len(V)), 1)[:, None]
    medio = lambda x: np.stack([np.bincount(ar[:, 0], x[ar[:, 1], k], len(V)) + np.bincount(ar[:, 1], x[ar[:, 0], k], len(V)) for k in range(3)], 1) / n
    donde = W[:, [C.NOMBRES.index(h) for h in ("columna", "pecho", "clavicula_d", "clavicula_i", "brazo_d", "brazo_i", "antebrazo_d", "antebrazo_i", "muslo_d", "muslo_i", "pierna_d", "pierna_i")]].sum(1)
    N, r = M.normales(V, T), V
    for v in range(9):
        r = medio(r)
    sale = np.clip(((V - r) * N).sum(1), -.009, .008)
    for v in range(2):
        sale = medio(np.repeat(sale[:, None], 3, 1))[:, 0]
    return V + N * (sale * cuanto * donde)[:, None]


def anillo(V, T, centro, eje, n=48, lejos=1.0, margen=0.0):
    """Dónde corta un plano a esa malla, visto desde el centro: n puntos alrededor, a margen de la piel, y su dirección."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    bvh = T if isinstance(T, BVHTree) else BVHTree.FromPolygons(V.tolist(), T.tolist())
    e = S.unidad(np.asarray(eje, float))
    x = S.unidad(np.cross(e, [0, 1, 0] if abs(e[1]) < .9 else [1, 0, 0]))
    y = np.cross(e, x)
    P, D = [], []
    for a in np.linspace(0, 2 * np.pi, n, endpoint=False):
        d = x * np.cos(a) + y * np.sin(a)
        # de afuera para adentro, el primer golpe a una distancia razonable; y de adentro para afuera, que no agarra al otro brazo
        q = bvh.ray_cast(Vector(np.asarray(centro, float)), Vector(d), lejos)
        P.append(np.asarray(centro) + d * ((q[3] if q[0] is not None else 0) + margen))
        D.append(d)
    return np.array(P), np.array(D)
