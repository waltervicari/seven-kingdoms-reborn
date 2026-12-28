"""Lo que se le pone a una persona: ropa, armas, calzado, sombreros. Las herramientas para hacerlo y la pintura.

Una **Prenda** es una malla fina con sus UV propias (de 0 a 1, sin superponer) y la forma de pintarla. Los tres niveles del juego, el lugar en la textura, el
relieve, la oclusión y borrar lo que queda tapado los hace armar.py. Se la puede dar de tres maneras:

    Prenda("tunica", malla, pinta)                  # malla: dict de numpy (malla.py), o un objeto de Blender con UV
      pesos=None          se los copia al cuerpo que tiene debajo; "cabeza", "mano_d"... rígida a ese hueso; o los trae la malla (W, o grupos con nombres de huesos)
      tris=(3000, 900, 260)   triángulos de cerca, a la cámara de juego y de lejos; 0: en ese nivel no está
      dens=1.0            cuánta textura le toca, comparada con las demás
      metros=False        True: hecha en metros sobre la persona de MPFB, parada como viene (base.persona). Se la lleva sola al esqueleto común
      tapa=True           esconde (borra) lo que cubre de la piel y de las prendas que van antes en la lista
      borra=()            regiones enteras de piel que no quedan aunque asome algo: ("pie",) en un zapato, ("muslo", "pierna") en una calza (cuerpo.REGIONES)
      clase=0             0 siempre; 1, 2 o 3, sólo algunos: el 45, el 30 y el 25 % de la gente (gorros, remiendos)
    pinta: una función que recibe un Lienzo y le llena color, h, rug, metal, reino y tinte; o un dict de imágenes en las UV de la prenda
      {"color": , "normal": , "rug": , "metal": , "reino": }  (rutas o arrays con la fila 0 abajo; sólo color es obligatoria)

Medidas: la persona mide 1. 0,001 es un milímetro y medio. 7k-moderno. GPL-3.0-or-later.
"""
import pathlib

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import cuerpo as C
import esqueleto as E
import malla as M
from piel import lineal, srgb

H = {n: i for i, n in enumerate(E.HUESOS)}


class Prenda:
    def __init__(self, nombre, malla, pinta, pesos=None, tris=(1500, 450, 130), dens=1.0, tapa=True, clase=0, metros=False, imp=None, borra=()):
        self.nombre, self.malla, self.pinta, self.pesos, self.tris, self.dens, self.tapa, self.clase, self.metros, self.imp, self.borra = nombre, malla, pinta, pesos, tris, dens, tapa, clase, metros, imp, borra


# ---------------------------------------------------------------- pesos
def pesos_del_cuerpo(c, V, suavizar=0, T=None):
    """Los del punto más cercano del cuerpo. suavizar: vueltas de promedio entre vecinos, para telas sueltas."""
    m = c.malla
    bvh = BVHTree.FromPolygons(m["V"].tolist(), m["T"].tolist())
    W = np.zeros((len(V), len(H)))
    for i, p in enumerate(V):
        q, _, f, _ = bvh.find_nearest(Vector(p))
        a, b, d = m["V"][m["T"][f]]
        w = _bari(np.array(q), a, b, d)
        W[i] = w @ m["W"][m["T"][f]]
    for l in "di":                                              # la tela no cierra los dedos
        for h in (f"dedos_{l}", f"yemas_{l}", f"pulgar_{l}"):
            W[:, H[f"mano_{l}"]] += W[:, H[h]]
            W[:, H[h]] = 0
    return promediar(W, T, suavizar) if suavizar else W


def acompasar(lista, rigida):
    """La prenda de encima se mueve como la de abajo donde la toca: con los pesos sacados cada una por su lado del cuerpo, en el hombro y en el codo una le ganaba a la
    otra y la atravesaba. Lo que ya cuelga de los huesos de la falda no se toca. Lo chico y duro (`entera`: hebilla, bolsa, cuchillo) va de una pieza."""
    import nativo as N
    FALDA = [i for n, i in H.items() if n.startswith("falda")]
    abajo = []
    for q in lista:
        m = q.malla
        if isinstance(q.pesos, str) or rigida(m):
            continue
        if abajo:
            V, T, W = np.concatenate([x["V"] for x in abajo]), [], np.concatenate([x["W"] for x in abajo])
            n = 0
            for x in abajo:
                T.append(x["T"] + n)
                n += len(x["V"])
            T = np.concatenate(T)
            tri, w = N.Arbol(V, T).cercanos(m["V"])
            d = np.linalg.norm(m["V"] - np.einsum("ij,ijk->ik", w, V[T[tri]]), axis=1)
            k = M_suave(.034, .012, d) * (1 - np.clip(m["W"][:, FALDA].sum(1) * 2, 0, 1))
            m["W"] = promediar(m["W"] * (1 - k)[:, None] + np.einsum("ij,ijk->ik", w, W[T[tri]]) * k[:, None], m["T"], 2)
        if getattr(q, "entera", False):
            m["W"] = np.tile(m["W"].mean(0), (len(m["V"]), 1))
        if q.tapa and not getattr(q, "entera", False):
            abajo.append(m)


def _bari(p, a, b, c):
    n = np.cross(b - a, c - a)
    k = max(n @ n, 1e-18)
    u, v = np.dot(np.cross(c - b, p - b), n) / k, np.dot(np.cross(a - c, p - c), n) / k
    w = np.clip([u, v, 1 - u - v], 0, 1)
    return w / w.sum()


def promediar(A, T, vueltas, fijos=None, cuanto=.5):
    """Suaviza lo que vale en cada vértice con lo de sus vecinos."""
    e = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0)
    n = np.zeros(len(A))
    np.add.at(n, e.ravel(), 1)
    for _ in range(vueltas):
        s = np.zeros_like(A)
        np.add.at(s, e[:, 0], A[e[:, 1]])
        np.add.at(s, e[:, 1], A[e[:, 0]])
        r = A + (s / np.maximum(n, 1)[:, None] - A) * cuanto
        A = r if fijos is None else np.where(fijos[:, None], A, r)
    return A


def pesos_de_falda(V, W, alta=.585, baja=.500, pierna=(.30, .05), cruza=.05):
    """De la cintura para abajo la tela suelta deja al muslo y sigue a los huesos de la falda; bien abajo, en parte, a la pantorrilla.
    cruza: hasta dónde se mezclan los dos lados. Un paño angosto que cuelga adelante quiere .17: con .05, cada borde se iba con su pierna y al pelear se abría como un abanico."""
    W = W.copy()
    x, y, z = V.T
    w = M_suave(alta, baja, z)
    izq, del_ = M_suave(-cruza, cruza, x), M_suave(.045, -.045, y)
    W *= (1 - w)[:, None]
    k = w * M_suave(pierna[0], pierna[1], z) * .65
    for l, a in (("d", 1 - izq), ("i", izq)):
        W[:, H[f"falda_del_{l}"]] += (w - k) * a * del_
        W[:, H[f"falda_tra_{l}"]] += (w - k) * a * (1 - del_)
        W[:, H[f"pierna_{l}"]] += k * a
    return W


def M_suave(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- formas
def segunda_piel(c, regiones, grosor=.004, suave=3, z=None, donde=None):
    """Ropa ajustada: la piel de esas regiones, un poco más afuera. Con las UV de MakeHuman. z = (desde, hasta) recorta en altura."""
    m = c.malla
    k = np.isin(m["region"], [C.REGIONES.index(r) for r in regiones])
    cz = m["V"][m["T"]].mean(1)
    if z:
        k &= (cz[:, 2] > z[0]) & (cz[:, 2] < z[1])
    if donde is not None:
        k &= donde(cz)
    r = M.quedan({q: m[q] for q in ("V", "T", "UV", "N", "W")}, k)
    V = promediar(r["V"], r["T"], suave) if suave else r["V"]
    r["V"] = V + M.normales(V, r["T"]) * grosor
    r["N"] = M.normales(r["V"], r["T"])
    r["UV"] = _a_su_caja(r["UV"])
    return r


def _a_su_caja(uv):
    lo, hi = uv.reshape(-1, 2).min(0), uv.reshape(-1, 2).max(0)
    return (uv - lo) / (hi - lo).max()


def limpiar_escena():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)


def _activo(ob):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def desplegar(ob, margen=.012, girar=False):
    """UV por las costuras marcadas, todas a la misma escala, acomodadas en 0..1."""
    _activo(ob)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=margen)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=girar, margin=margen)
    bpy.ops.object.mode_set(mode="OBJECT")


def desplegar_solo(ob, angulo=66, margen=.012):
    """Para piezas duras o hechas con vóxeles: las costuras las elige Blender."""
    _activo(ob)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=np.radians(angulo), island_margin=margen)
    bpy.ops.object.mode_set(mode="OBJECT")


def envolver(c, regiones, grosor=.007, voxel=.005, suave=6, z=None):
    """Como segunda_piel, pero de una sola pieza lisa: junta los dedos. Para zapatos, botas y guantes."""
    m = segunda_piel(c, regiones, grosor, 1, z)
    ob = C.a_objeto("envuelto", tapar(m))                       # cerrada, para que el remallado sepa qué es adentro
    r = ob.modifiers.new("r", "REMESH")
    r.mode, r.voxel_size, r.use_smooth_shade = "VOXEL", voxel, True
    s = ob.modifiers.new("s", "SMOOTH")
    s.iterations, s.factor = suave, .5
    _aplicar(ob)
    return ob


def tapar(m):
    """Cierra cada agujero con un abanico desde su medio."""
    T = m["T"]
    lados = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    hay = {tuple(e) for e in lados}
    sigue = {b: a for a, b in hay if (b, a) not in hay}           # al revés que la cara que tiene al lado
    V, nuevos = list(m["V"]), []
    while sigue:
        a = min(sigue)
        vuelta = [a]
        while sigue.get(vuelta[-1]) is not None:
            vuelta.append(sigue.pop(vuelta[-1]))
            if vuelta[-1] == a:
                break
        V.append(np.mean([m["V"][i] for i in vuelta], 0))
        nuevos += [(x, y, len(V) - 1) for x, y in zip(vuelta, vuelta[1:])]
    return dict(V=np.array(V), T=np.concatenate([T, np.array(nuevos, int).reshape(-1, 3)]), UV=np.concatenate([m["UV"], np.zeros((len(nuevos), 3, 2))]))


def _aplicar(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
    ob.modifiers.clear()
    ob.data = me
    return ob


def aro(sup, z, alto, grosor=.004, lados=72, cae=0.0, centro=(0, 0), redondo=.3, hasta=.4):
    """Un cinto: rodea lo que haya (mallas) a esa altura. cae: cuánto baja adelante. Con UV de 0 a 1 a lo largo y a lo ancho."""
    bvh = _arbol(sup)
    perfil = np.array([(-.5, 0), (-.5, .7), (-.5 + redondo * .25, 1), (.5 - redondo * .25, 1), (.5, .7), (.5, 0)])
    a = np.arange(lados + 1) / lados * 2 * np.pi
    R = []
    for t in a[:-1]:
        d = np.array([np.sin(t), np.cos(t), 0])                  # empieza atrás
        zz = z - cae * (1 - np.cos(t)) / 2 * 1.0
        r = [0.02]
        for dz in (-.4, 0, .4):
            h = bvh.ray_cast(Vector((centro[0], centro[1], zz + dz * alto) + d * hasta), Vector(-d), hasta)
            r.append(hasta - h[3] if h[0] is not None else 0)
        R.append((max(r), zz))
    R = np.array(R + R[:1])
    r = np.convolve(np.concatenate([R[-4:-1, 0], R[:, 0], R[1:4, 0]]), [.1, .2, .4, .2, .1], "same")[3:-3]
    r = np.maximum(r, R[:, 0] * .5 + r * .5)
    p = np.array([[[centro[0] + np.sin(t) * (r[i] + e * grosor), centro[1] + np.cos(t) * (r[i] + e * grosor), R[i, 1] + y * alto] for y, e in perfil] for i, t in enumerate(a)])
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p[:, 2], axis=0), axis=1))])
    w = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(perfil * [alto, grosor], axis=0), axis=1))])
    return _tira(p, L / L[-1], w / L[-1], lambda V: np.stack([V[:, 0] * 0 + centro[0], V[:, 1] * 0 + centro[1], V[:, 2]], 1))


def _tira(p, u, v, afuera=None):
    """Una grilla de puntos (n, k, 3) con sus UV. La primera y la última fila se cosen si son iguales."""
    n, k = p.shape[:2]
    cose = np.allclose(p[0], p[-1])
    V = p[:-1].reshape(-1, 3) if cose else p.reshape(-1, 3)
    T, UV = [], []
    for i in range(n - 1):
        for j in range(k - 1):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            ix = [(a % (n - 1) if cose else a) * k + b for a, b in q]
            uv = [(u[a], v[b]) for a, b in q]
            for t in ((0, 1, 2), (0, 2, 3)):
                T.append([ix[x] for x in t])
                UV.append([uv[x] for x in t])
    m = dict(V=V, T=np.array(T), UV=np.array(UV, float))
    m["N"] = M.normales(m["V"], m["T"])
    if afuera is not None and ((V - afuera(V)) * m["N"]).sum() < 0:           # que mire para afuera
        m["T"], m["UV"] = m["T"][:, ::-1], m["UV"][:, ::-1]
        m["N"] = -m["N"]
    return m


def _arbol(sup):
    ms = [s if isinstance(s, dict) else s.malla for s in (sup if isinstance(sup, (list, tuple)) else [sup])]
    m = M.juntar([{"V": x["V"], "T": x["T"]} for x in ms])
    return BVHTree.FromPolygons(m["V"].tolist(), m["T"].tolist())


# ---------------------------------------------------------------- túnicas: tela que cae de verdad
def recordada(f):
    """La simulación de tela tarda un minuto: lo que dio queda en .sk/personas/telas mientras no cambien el cuerpo, las medidas ni cómo se hace."""
    def g(c, *a, **k):
        import hashlib
        import inspect
        import pickle
        h = hashlib.sha256("".join(inspect.getsource(x) for x in (f, caer, _arrugas_de_manga, _trama, pesos_de_falda, pesos_del_cuerpo, desplegar)).encode() + c.malla["V"].round(6).tobytes() + c.region_cara.tobytes() + repr((a, sorted((n, v) for n, v in k.items() if n != "debajo"))).encode())
        for d in k.get("debajo", ()):
            h.update((d if isinstance(d, dict) else d.malla)["V"].round(6).tobytes())
        ruta = pathlib.Path(__file__).resolve().parents[2] / ".sk/personas/telas" / (h.hexdigest()[:20] + ".pickle")
        if not ruta.exists():
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.write_bytes(pickle.dumps(f(c, *a, **k)))
        return pickle.loads(ruta.read_bytes())
    return g


@recordada
def tunica(c, ruedo=.30, cuello=.858, manga=.97, holgura=.012, cinto=.600, vuelo=.55, sub=1, cuadros=32, semilla=3, manga_ancha=0.0, debajo=()):
    """Una túnica cortada sobre el cuerpo y dejada caer con la simulación de tela de Blender: los pliegues salen solos.
    ruedo, cuello: alturas donde termina. manga: hasta dónde, del hombro (0) al codo (,5) y la muñeca (1). cinto: a qué altura la aprieta (None, suelta).
    vuelo: cuánta tela de más lleva la falda. debajo: prendas sobre las que cae. Devuelve la malla, con «hilo» (la trama de la tela) y «largo» (0 arriba, 1 en el ruedo)."""
    corte = .575
    V, Q, reg = c.malla["V"], c.caras, c.region_cara
    cz = V[Q].mean(1)
    es = lambda *r: np.isin(reg, [C.REGIONES.index(x) for x in r])
    brazo = es("brazo", "antebrazo")
    t = np.zeros(len(Q))
    for s in (-1, 1):
        ho, co, mu = (p * [-s, 1, 1] for p in (E.HOMBRO, E.CODO, E.MUNECA))
        lado = cz[:, 0] * s > 0
        for a, b, x in ((ho, co, 0), (co, mu, .5)):
            k = np.clip(((cz - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1.2) * .5
            t[lado] = np.where(k > 0, x + k, t)[lado]
    k = (es("torso", "cadera", "cuello") & (cz[:, 2] > corte) & (cz[:, 2] < cuello)) | (brazo & (t < manga))
    Q = Q[k]
    us, inv = np.unique(Q, return_inverse=True)
    V, Q = V[us].copy(), inv.reshape(-1, 4)
    T = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
    # ------------ los bordes, derechos
    lados = np.sort(np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], Q[:, [3, 0]]]), 1)
    e, n = np.unique(lados, axis=0, return_counts=True)
    b = np.zeros(len(V), bool)
    b[e[n == 1].ravel()] = True
    abajo = b & (V[:, 2] < corte + .03) & (np.abs(V[:, 0]) < .125)
    V[abajo, 2] = corte
    arriba = b & (V[:, 2] > cuello - .03) & (np.abs(V[:, 0]) < .09)
    W = pesos_del_cuerpo(c, V)
    V = promediar(V, T, 40, fijos=b & ~arriba, cuanto=.5)        # la malla del cuerpo se amontona en el pecho: ahí la tela haría un nudo
    N = M.normales(V, T)
    bv = _arbol(c.malla)
    for i, p in enumerate(V):                                   # y al alisarla se mete adentro: afuera otra vez
        q, n, _, _ = bv.find_nearest(Vector(p))
        V[i] = p + np.array(n) * max(0, -np.dot(p - np.array(q), n))
    en_brazo = W[:, [H[f"{x}_{l}"] for x in ("brazo", "antebrazo", "mano") for l in "di"]].sum(1)
    V = V + N * (holgura + manga_ancha * M_suave(.3, 1, en_brazo))[:, None]
    # ------------ la falda: de la cadera al ruedo, abriéndose
    fila = np.nonzero(abajo)[0]
    ce = V[fila].mean(0)
    fila = fila[np.argsort(np.arctan2(V[fila, 0] - ce[0], V[fila, 1] - ce[1]))]
    nf, na = len(fila), max(int(round((corte - ruedo) / .020)), 3)
    ds = V[fila] - ce
    anillos, caras, ant = [], [], fila
    piernas = c.malla["V"][np.isin(np.arange(len(c.malla["V"])), c.malla["T"][np.isin(c.malla["region"], [C.REGIONES.index(x) for x in ("muslo", "cadera", "pierna")])])]
    for j in range(1, na + 1):
        z = corte - (corte - ruedo) * j / na
        cerca = piernas[np.abs(piernas[:, 2] - z) < .012]
        ancho = max(np.abs(cerca[:, 0]).max() + .014, 0) if len(cerca) else 0
        f = 1 + vuelo * (j / na) ** .8 * .62
        p = ce + ds * f
        p[:, 0] = ce[0] + ds[:, 0] * max(f, ancho / np.abs(ds[:, 0]).max())
        p[:, 2] = z
        anillos.append(p)
        nu = len(V) + (j - 1) * nf + np.arange(nf)
        caras += [[ant[i], ant[(i + 1) % nf], nu[(i + 1) % nf], nu[i]] for i in range(nf)]
        ant = nu
    n0 = len(Q)
    V = np.concatenate([V] + anillos)
    Q = np.concatenate([Q, np.array(caras)])
    # que las caras miren para el mismo lado
    n_ = np.cross(V[Q[n0:, 1]] - V[Q[n0:, 0]], V[Q[n0:, 3]] - V[Q[n0:, 0]])
    if ((V[Q[n0:]].mean(1) - ce) * n_ * [1, 1, 0]).sum() < 0:
        Q[n0:] = Q[n0:, ::-1]
    # ------------ el despliegue: adelante y atrás de la falda, del cuerpo y de cada manga
    me = bpy.data.meshes.new("tunica")
    me.from_pydata(V.tolist(), [], Q.tolist())
    ob = bpy.data.objects.new("tunica", me)
    bpy.context.scene.collection.objects.link(ob)
    cq = V[Q].mean(1)
    nq = M.unidad(np.cross(V[Q[:, 1]] - V[Q[:, 0]], V[Q[:, 3]] - V[Q[:, 0]]))
    eb = np.concatenate([en_brazo, np.zeros(len(V) - len(en_brazo))])[Q].mean(1)
    parte = np.where(eb > .5, np.where(cq[:, 0] < 0, 1, 2), 0)
    frente = np.where(parte > 0, nq[:, 1] < 0, np.where(cq[:, 2] < .80, cq[:, 1] < ce[1], nq[:, 1] < .15))
    et = parte * 2 + frente
    et = np.where((parte == 0) & (np.arange(len(Q)) >= n0), 10 + frente, et)
    de = {}
    for i, q in enumerate(Q):
        for a in range(4):
            de.setdefault((min(q[a], q[a - 1]), max(q[a], q[a - 1])), []).append(et[i])
    for ed in me.edges:
        ed.use_seam = len(set(de[tuple(sorted(ed.vertices[:]))])) > 1
    desplegar(ob)
    # ------------ y cae
    m = ob.modifiers.new("s", "SUBSURF")
    m.levels = m.render_levels = sub
    _aplicar(ob)
    V2 = np.array([v.co[:] for v in ob.data.vertices])
    bv = _arbol([c.malla] + list(debajo))
    fijo = np.zeros(len(V2))
    if cinto:
        en = np.exp(-((V2[:, 2] - cinto) / .007) ** 2) * (np.abs(V2[:, 0]) < .13)
        for i in np.nonzero(en > .05)[0]:
            p, nn, _, d = bv.find_nearest(Vector(V2[i]))
            V2[i] = V2[i] * (1 - en[i]) + (np.array(p) + np.array(nn) * .0045) * en[i]
        fijo = np.maximum(fijo, (en > .6) * 1.0)
    fijo = np.maximum(fijo, .55 * M_suave(cuello - .035, cuello - .005, V2[:, 2]))
    en_manga = np.abs(V2[:, 0]) - .13                           # las mangas se arrugan a mano: ajustadas, la simulación las corre
    fijo = np.maximum(fijo, M_suave(.0, .05, en_manga))
    fin = np.abs((V2 - E.HOMBRO * [-1, 1, 1]) @ E.unidad((E.MUNECA - E.HOMBRO) * [-1, 1, 1])) * (V2[:, 0] > .13), np.abs((V2 - E.HOMBRO) @ E.unidad(E.MUNECA - E.HOMBRO)) * (V2[:, 0] < -.13)
    for f in fin:                                              # el puño de la manga no se corre
        fijo = np.maximum(fijo, .9 * (f > f.max() - .012) * (f > 0))
    rng = np.random.default_rng(semilla)
    V2 += rng.normal(0, .0006, V2.shape) * (fijo < .5)[:, None]
    ob.data.vertices.foreach_set("co", V2.ravel())
    k = ~np.isin(c.malla["region"], [C.REGIONES.index(x) for x in ("mano", "cabeza", "pie")])
    liviano = M.reducir(M.quedan({q: c.malla[q] for q in ("V", "T", "UV", "N", "W")}, k), 3000)
    caer(ob, [liviano] + list(debajo), fijo, cuadros)
    r = C.de_objeto(ob)
    r["V"] = despegar(c, r["V"], .0035)
    r["V"] = r["V"] + r["N"] * _arrugas_de_manga(r["V"], r["N"], manga)[:, None]
    r["N"] = M.normales(r["V"], r["T"])
    r["hilo"], r["largo"] = _trama(r, ce), M_suave(cuello, ruedo, r["V"][:, 2])
    W = pesos_del_cuerpo(c, r["V"], 4, r["T"])
    r["W"] = pesos_de_falda(r["V"], W)
    bpy.data.objects.remove(ob)
    return r


def despegar(c, V, cuanto=.003):
    """Lo que quedó metido en el cuerpo, o casi, sale hasta esa distancia de la piel."""
    bv, V = _arbol(c.malla), np.array(V)
    for i, p in enumerate(V):
        q, n, _, _ = bv.find_nearest(Vector(p))
        V[i] = p + np.array(n) * max(0, cuanto - np.dot(p - np.array(q), n))
    return V


def _arrugas_de_manga(V, N, manga):
    """Aros torcidos que se juntan en el codo y sobre el puño, más hondos del lado de adentro."""
    r = np.zeros(len(V))
    for s in (-1, 1):
        a, b, c = (p * [-s, 1, 1] for p in (E.HOMBRO, E.CODO, E.MUNECA))
        k = V[:, 0] * s > .125
        la, lb = np.linalg.norm(b - a), np.linalg.norm(c - b)
        t = np.where((V - b) @ E.unidad(c - a) > 0, la + (V - b) @ E.unidad(c - b), (V - a) @ E.unidad(b - a))
        ang = np.arctan2(N @ E.unidad(np.cross(c - a, [0, 1, 0])), N[:, 1])
        corre = ruido(np.stack([ang * .8 + s * 3, t * 14, t * 0], -1), 2) - .5
        fase = t / .021 + 1.1 * np.sin(ang + s) + 2.6 * corre
        fuerza = .35 + 1.0 * np.exp(-((t - la) / .040) ** 2) + .9 * np.exp(-((t - (la + lb) * manga) / .035) ** 2)
        adentro = .55 + .45 * np.cos(ang + .6)
        x = np.abs(np.sin(np.pi * fase / 2)) ** 1.6
        r += k * .0062 * fuerza * adentro * (x - .5) * M_suave(.135, .165, V[:, 0] * s)
    return r


def _trama(m, ce):
    """Dos coordenadas a lo largo de los hilos, en unidades del mundo: alrededor y a lo largo del cuerpo, o de la manga."""
    V = m["V"]
    r = np.stack([np.arctan2(V[:, 0] - ce[0], ce[1] - V[:, 1]) * .13, V[:, 2]], 1)
    for s in (-1, 1):
        a, b = E.HOMBRO * [-s, 1, 1], E.MUNECA * [-s, 1, 1]
        u = E.unidad(b - a)
        k = (V[:, 0] * s > .135)
        d = V - a
        e1 = E.unidad(np.cross(u, [0, 1, 0]))
        r[k] = np.stack([np.arctan2(d @ np.cross(u, e1), d @ e1) * .045, d @ u], 1)[k]
    return r


def caer(ob, choca, fijo, cuadros=45, peso=.30, dobla=.08, estira=22, roce=6, separa=.0035, gravedad=1.0, consigo=False):
    """Simulación de tela. fijo: por vértice, 0 suelto, 1 clavado. Blender la calcula siempre igual con los mismos hilos."""
    esc = bpy.context.scene
    chocan = []
    for i, m in enumerate(choca):
        o = C.a_objeto(f"choca{i}", {k: (m if isinstance(m, dict) else m.malla)[k] for k in ("V", "T", "UV")})
        o.modifiers.new("choca", "COLLISION")
        o.collision.thickness_outer, o.collision.cloth_friction = .004, roce
        chocan.append(o)
    g = ob.vertex_groups.new(name="fijo")
    for i in np.nonzero(fijo > .001)[0]:
        g.add([int(i)], float(fijo[i]), "REPLACE")
    md = ob.modifiers.new("tela", "CLOTH")
    s = md.settings
    s.quality, s.mass = 7, peso
    s.tension_stiffness = s.compression_stiffness = estira
    s.shear_stiffness, s.bending_stiffness = estira * .4, dobla
    s.tension_damping = s.compression_damping = 8
    s.bending_damping, s.air_damping = .8, 1.5
    s.vertex_group_mass, s.pin_stiffness = "fijo", 1.0
    s.effector_weights.gravity = gravedad
    k = md.collision_settings
    k.collision_quality, k.distance_min, k.use_self_collision, k.self_distance_min = 3, separa, consigo, .003
    esc.frame_start, esc.frame_end = 1, cuadros
    md.point_cache.frame_start, md.point_cache.frame_end = 1, cuadros
    for f in range(1, cuadros + 1):
        esc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    e = ob.evaluated_get(dg)
    P = np.array([v.co[:] for v in e.data.vertices])
    ob.modifiers.clear()
    ob.vertex_groups.clear()
    ob.data.vertices.foreach_set("co", P.ravel())
    ob.data.update()
    esc.frame_set(1)
    for o in chocan:
        bpy.data.objects.remove(o)
    return ob


# ---------------------------------------------------------------- pintura
class Lienzo:
    """Lo que sabe la pintura de cada punto de una prenda, y donde deja lo que pinta. Todo son arrays de (alto, ancho) o (alto, ancho, k).
    Trae: P (posición con la persona parada), N, uv, ao (0 a 1), cv (positivo en los lomos, negativo en los valles), hilo, largo y lo que tuviera la malla por
    vértice en m["zonas"] = {"nombre": valores}. Se llena: color (sRGB), h (relieve, en unidades del mundo), rug, metal, reino (0 a 1: color del reino) y tinte."""

    def __init__(self, **k):
        self.__dict__.update(k)
        f = self.P.shape[:2]
        self.color, self.h, self.rug, self.metal, self.reino, self.tinte = np.zeros(f + (3,)) + .5, np.zeros(f), np.full(f, .85), np.zeros(f), np.zeros(f), np.zeros(f)

    def ruido(self, escala, semilla=0, vueltas=4):
        """Manchas de 0 a 1; escala: cuántas entran en 1."""
        return ruido(self.P * escala + semilla * 17.13, vueltas)

    def ensuciar(self, color=(.20, .16, .11), hasta=.12, cuanto=.55):
        """Barro y polvo abajo, y más en los lomos."""
        k = M_suave(hasta, 0, self.P[..., 2]) * cuanto * (.5 + self.ruido(28, 5))
        k = np.clip(k + .12 * np.clip(self.cv, 0, 1) * M_suave(.45, .1, self.P[..., 2]), 0, .9)[..., None]
        self.color = self.color * (1 - k) + np.array(color) * k
        self.reino = self.reino * (1 - k[..., 0] * .7)


def ruido(p, vueltas=4):
    s, a, t = 0, .5, 0
    for i in range(vueltas):
        s, t = s + a * _valor(p * 2 ** i + i * 5.3), t + a
        a *= .5
    return s / t


def _valor(p):
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * (3 - 2 * f)

    def az(x, y, z):
        h = (x * 374761393 + y * 668265263 + z * 2147483647) & 0xffffffff
        h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
        return ((h ^ (h >> 16)) & 0xffff) / 65535
    r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                r = r + w * az(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz)
    return r


def pano(L, color, reino=False, trama=.0030, basto=.6, gasta=.5):
    """Lana o lino tejido. color en sRGB; con reino=True se tiñe con el del reino y color dice sólo lo claro u oscuro. trama: ancho del hilo."""
    c = lineal(color)
    a, b = L.hilo[..., 0] / trama, L.hilo[..., 1] / trama
    corre = ruido(np.stack([a * .11, b * .11, a * 0 + 3], -1), 3) - .5
    urd, tra = np.sin(np.pi * (a + corre * 2)), np.sin(np.pi * (b + corre * 2))
    tej = np.where((np.floor(a) + np.floor(b)) % 2 < 1, np.abs(urd), np.abs(tra)) ** .6
    hebra = ruido(np.stack([a * .35, b * .05, a * 0], -1), 2) * .5 + ruido(np.stack([a * .05, b * .35, a * 0 + 9], -1), 2) * .5
    mancha = L.ruido(9, 1)
    v = (1 + .30 * basto * (tej - .6)) * (1 + .55 * basto * (hebra - .5)) * (1 + .34 * (mancha - .5))
    v = v * (1 + .20 * gasta * np.clip(L.cv, 0, 1)) * (1 - .22 * np.clip(-L.cv, 0, 1))
    L.color = srgb(np.clip(c * v[..., None], 0, 1))
    L.h = L.h + trama * .22 * basto * tej + .0009 * (hebra - .5)
    L.rug = np.clip(.88 + .08 * (hebra - .5) - .06 * np.clip(L.cv, 0, 1) * gasta, .5, 1)
    L.reino = np.ones_like(L.h) if reino is True else np.zeros_like(L.h) + float(reino)
    L.tinte = 1 - L.reino


def cuero(L, color=(.26, .16, .09), viejo=.6):
    c = lineal(color)
    g = L.ruido(260, 3, 3)
    m = L.ruido(22, 4)
    v = (1 + .5 * (m - .5) * viejo) * (1 + .35 * (g - .5)) * (1 + .7 * viejo * np.clip(L.cv, 0, 1)) * (1 - .35 * np.clip(-L.cv, 0, 1))
    L.color = srgb(np.clip(c * v[..., None], 0, 1))
    L.h = L.h + .0007 * (g - .5) + .0010 * (m - .5) * viejo
    L.rug = np.clip(.60 + .25 * (m - .5) - .14 * np.clip(L.cv, 0, 1), .3, .95)
    L.reino = L.tinte = np.zeros_like(L.h)


def zona(L, donde, otra):
    """Pinta otra cosa donde diga la máscara (0 a 1), encima de lo que ya estaba."""
    a = {k: getattr(L, k).copy() for k in ("color", "h", "rug", "metal", "reino", "tinte")}
    L.h = np.zeros_like(L.h)
    otra(L)
    k = np.clip(donde, 0, 1)
    for q, v in a.items():
        w = k[..., None] if v.ndim == 3 else k
        setattr(L, q, v * (1 - w) + getattr(L, q) * w)


# ---------------------------------------------------------------- piezas duras: armas y escudos
def tubo(eje, radios, lados=10, chato=1.0, tapas=True):
    """Un tubo a lo largo de una línea de puntos. radios: uno por punto. chato: cuánto mide para el costado de X lo que mide en Y. Para mangos, astas y pomos."""
    eje, radios = np.asarray(eje, float), np.broadcast_to(radios, (len(eje),)).astype(float)
    t = M.unidad(np.gradient(eje, axis=0))
    ref = np.where(np.abs(t[:, 2:3]) < .9, [[0, 0, 1.0]], [[0, 1.0, 0]])
    a = M.unidad(np.cross(ref, t))
    b = np.cross(t, a)
    f = np.arange(lados + 1) / lados * 2 * np.pi
    p = eje[:, None] + (np.cos(f)[None, :, None] * a[:, None] * chato + np.sin(f)[None, :, None] * b[:, None]) * radios[:, None, None]
    if tapas:
        p = np.concatenate([np.repeat(eje[:1, None], lados + 1, 1), p, np.repeat(eje[-1:, None], lados + 1, 1)])
    p = p.transpose(1, 0, 2)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p[0], axis=0), axis=1))])
    c = np.pi * 2 * radios.max()
    r = _tira(p, f / (2 * np.pi) * c / max(c, L[-1]), L / max(c, L[-1]), lambda V: eje[np.linalg.norm(V[:, None] - eje, axis=2).argmin(1)])
    return _soldar(r)


def hoja(origen, largo=.42, ancho=.024, grueso=.0032, desde=.028, punta=.12):
    """Una hoja recta de dos filos hacia +Z, con el lomo hacia los costados: el filo mira a X."""
    z = np.concatenate([[desde], np.linspace(desde, largo * (1 - punta), 8)[1:], largo * (1 - punta * np.array([.6, .3, .1, 0]))])
    w = np.interp(z, [desde, largo * (1 - punta), largo * (1 - punta * .6), largo * (1 - punta * .3), largo], [ancho / 2, ancho * .40, ancho * .33, ancho * .20, .0006])
    g = grueso * np.clip(w / (ancho / 2) * 1.4, .1, 1)
    f = [(1, 0), (.45, .8), (0, .62), (-.45, .8), (-1, 0), (-.45, -.8), (0, -.62), (.45, -.8), (1, 0)]
    p = np.array([[[x * w[i], y * g[i], z[i]] for i in range(len(z))] for x, y in f]) + origen
    u = np.linspace(0, ancho * 2.1, len(f)) / largo
    return _tira(p, u, (z - desde) / largo, lambda V: V * [0, 0, 1] + np.asarray(origen) * [1, 1, 0])


def plancha(centro, contorno, comba=.03, grueso=.006, anillos=7):
    """Un escudo: contorno en el plano (n, 2) = (x, z) alrededor del centro, abombado hacia -Y. El lado de atrás es la misma forma, corrida."""
    c = np.asarray(contorno, float)
    n = len(c)
    k = np.linspace(0, 1, anillos)
    r = np.linalg.norm(c, axis=1).max()

    def cara(dy, da_vuelta):
        V = [[0, -comba + dy, 0]] + [[c[i, 0] * s, -comba * (1 - (np.linalg.norm(c[i]) * s / r) ** 2) + dy, c[i, 1] * s] for s in k[1:] for i in range(n)]
        T = [[0, 1 + i, 1 + (i + 1) % n] for i in range(n)]
        for a in range(anillos - 2):
            for i in range(n):
                p, q = 1 + a * n + i, 1 + a * n + (i + 1) % n
                T += [[p, p + n, q + n], [p, q + n, q]]
        V, T = np.array(V), np.array(T)
        if (np.cross(V[T[0, 1]] - V[T[0, 0]], V[T[0, 2]] - V[T[0, 0]])[1] > 0) != da_vuelta:
            T = T[:, ::-1]
        uv = V[:, [0, 2]] / (4.2 * r) + [.75 if da_vuelta else .25, .25]
        return dict(V=V + centro, T=T, UV=uv[T])
    m = M.juntar([cara(0, False), cara(grueso, True)])
    m["N"] = M.normales(m["V"], m["T"])
    return m


def _soldar(m):
    """Junta los vértices que están en el mismo lugar (las UV siguen siendo de cada triángulo) y tira los triángulos que quedaron en nada."""
    _, pr, inv = np.unique(np.round(m["V"], 6), axis=0, return_index=True, return_inverse=True)
    T = inv.ravel()[m["T"]]
    k = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 2] != T[:, 0])
    r = dict(V=m["V"][pr], T=T[k], UV=m["UV"][k])
    r["N"] = M.normales(r["V"], r["T"])
    return r


def metal(L, color=(.62, .62, .62), usado=.5):
    c = lineal(color)
    g, m = L.ruido(300, 3, 2), L.ruido(30, 4)
    L.color = srgb(np.clip(c * ((1 + .25 * (m - .5)) * (1 - .5 * usado * np.clip(-L.cv, 0, 1)))[..., None], 0, 1))
    L.h = L.h + .0003 * (g - .5) + .0009 * (m - .5) * usado
    L.rug = np.clip(.30 + .35 * usado * m + .15 * (g - .5) - .08 * np.clip(L.cv, 0, 1), .12, .9)
    L.metal = np.ones_like(L.h)
    L.reino = L.tinte = np.zeros_like(L.h)


def madera(L, color=(.42, .29, .17)):
    v = ruido(np.stack([L.P[..., 0] * 160, L.P[..., 1] * 160, L.P[..., 2] * 9], -1), 3)
    L.color = srgb(np.clip(lineal(color) * (.65 + .7 * v)[..., None], 0, 1))
    L.h = L.h + .0008 * (v - .5)
    L.rug = np.full_like(L.h, .72)
    L.metal = L.reino = L.tinte = np.zeros_like(L.h)
