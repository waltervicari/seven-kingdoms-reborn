"""El cuerpo de una persona, llevado al esqueleto común: malla con UV, pesos y regiones, todo en numpy. Corre adentro de blender.sh.

    c = cuerpo.hacer(base.leer("normanda")[0])
    c.malla        # V, T, UV (las de MakeHuman), N, W, y además region (por triángulo) e isla
    c.objeto()     # lo mismo como objeto de Blender, para vestirlo. Nunca se lo dibuja sin ropa

Altura 1 hasta la coronilla, mira a -Y, los brazos a 45 grados. La cara y la contextura son las de la ficha; largos de brazos y piernas, los de esqueleto.py.
Las piezas chicas de la cara (ojos y cejas) salen aparte: c.ojos, c.cejas. 7k-moderno. GPL-3.0-or-later.
"""
import bpy
import numpy as np

import base
import esqueleto as E
import malla as M

NOMBRES = list(E.HUESOS)
# de los huesos de MPFB («game_engine») a los nuestros
_DE = {"Root": {"cadera": 1}, "pelvis": {"cadera": 1}, "spine_01": {"columna": 1}, "spine_02": {"columna": .35, "pecho": .65}, "spine_03": {"pecho": 1}, "neck_01": {"cuello": 1}, "head": {"cabeza": 1}}
for _a, _b in (("r", "d"), ("l", "i")):
    _DE |= {f"clavicle_{_a}": {f"clavicula_{_b}": 1}, f"upperarm_{_a}": {f"brazo_{_b}": 1}, f"lowerarm_{_a}": {f"antebrazo_{_b}": 1}, f"hand_{_a}": {f"mano_{_b}": 1},
            f"thigh_{_a}": {f"muslo_{_b}": 1}, f"calf_{_a}": {f"pierna_{_b}": 1}, f"foot_{_a}": {f"pie_{_b}": 1}, f"ball_{_a}": {f"punta_{_b}": 1},
            f"thumb_01_{_a}": {f"mano_{_b}": .35, f"pulgar_{_b}": .65}, f"thumb_02_{_a}": {f"pulgar_{_b}": 1}, f"thumb_03_{_a}": {f"pulgar_{_b}": 1}}
    for _d in ("index", "middle", "ring", "pinky"):
        _DE |= {f"{_d}_01_{_a}": {f"dedos_{_b}": 1}, f"{_d}_02_{_a}": {f"yemas_{_b}": 1}, f"{_d}_03_{_a}": {f"yemas_{_b}": 1}}
# la articulación de donde sale y adonde va cada tramo: hueso nuestro -> (hueso de MPFB, hueso de MPFB que está en la otra punta)
_TRAMO = {"cadera": ("pelvis", "spine_01"), "columna": ("spine_01", "spine_03"), "pecho": ("spine_03", "neck_01"), "cuello": ("neck_01", "head"), "cabeza": ("head", None)}
for _a, _b in (("r", "d"), ("l", "i")):
    _TRAMO |= {f"clavicula_{_b}": (f"clavicle_{_a}", f"upperarm_{_a}"), f"brazo_{_b}": (f"upperarm_{_a}", f"lowerarm_{_a}"), f"antebrazo_{_b}": (f"lowerarm_{_a}", f"hand_{_a}"),
               f"mano_{_b}": (f"hand_{_a}", f"middle_01_{_a}"), f"muslo_{_b}": (f"thigh_{_a}", f"calf_{_a}"), f"pierna_{_b}": (f"calf_{_a}", f"foot_{_a}"), f"pie_{_b}": (f"foot_{_a}", f"ball_{_a}")}
_CON = {"dedos": "mano", "yemas": "mano", "pulgar": "mano", "punta": "pie"}
_FIN = {"cadera": E.CINTURA, "columna": E.PECHO, "pecho": E.CUELLO, "cuello": E.CABEZA}
# las islas de las UV de MakeHuman que quedan. El interior de la boca se tira
ISLAS = {"cuenca_d": (.010, .545, .079, .635), "cuenca_i": (.084, .545, .153, .635), "cabeza": (.64, .145, .996, .82), "cuerpo": (.005, .135, .755, .976),
         "mano_d": (.36, .010, .556, .199), "mano_i": (.568, .009, .765, .198), "pie_d": (.021, .008, .193, .171), "pie_i": (.196, .008, .368, .171)}
REGIONES = ["cabeza", "cuello", "torso", "cadera", "brazo", "antebrazo", "mano", "muslo", "pierna", "pie"]


def isla_de(uv, p):
    """A qué isla pertenece cada triángulo, por dónde caen sus UV y dónde está (el brazo izquierdo se mete en los rectángulos de la cabeza y de la cuenca del ojo). -1: el interior de la boca."""
    medio, z = uv.mean(1), p.mean(1)[:, 2]
    r = np.full(len(uv), -1)
    for i, (n, (x0, y0, x1, y1)) in enumerate(ISLAS.items()):
        k = (r < 0) & (medio[:, 0] > x0) & (medio[:, 0] < x1) & (medio[:, 1] > y0) & (medio[:, 1] < y1)
        r[k & (z > {"cabeza": .80, "cuenca_d": .86, "cuenca_i": .86}.get(n, -1))] = i
    return r


def _giro(a, b):
    """El giro más corto que lleva la dirección a a la b."""
    a, b = E.unidad(a), E.unidad(b)
    v, c = np.cross(a, b), float(a @ b)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c)


class Cuerpo:
    def de_metros(self, V):
        """Algo hecho sobre la persona de MPFB, en metros y en su postura, llevado a esta: cada punto se mueve con lo más cercano del cuerpo. Devuelve (V, pesos)."""
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        m = self.malla
        bvh = BVHTree.FromPolygons(m["metros"].tolist(), m["T"].tolist())
        W = np.zeros((len(V), len(NOMBRES)))
        for i, p in enumerate(V):
            q, _, f, _ = bvh.find_nearest(Vector(p))
            t = m["T"][f]
            a, b, c = m["metros"][t]
            n = np.cross(b - a, c - a)
            k = max(n @ n, 1e-18)
            q = np.array(q)
            w = np.clip([np.dot(np.cross(c - b, q - b), n) / k, np.dot(np.cross(a - c, q - c), n) / k, 0], 0, 1)
            w[2] = max(0, 1 - w[0] - w[1])
            W[i] = (w / w.sum()) @ m["W"][t]
        return self.llevar(np.asarray(V, float), W), W

    def objeto(self, nombre="cuerpo", regiones=None):
        m = self.malla if regiones is None else M.quedan(self.malla, np.isin(self.malla["region"], [REGIONES.index(r) for r in regiones]))
        return a_objeto(nombre, m)


def a_objeto(nombre, m, pesos=False):
    """Una malla de numpy, como objeto de Blender con sus UV (y sus grupos de vértices, si se piden)."""
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(m["V"].tolist(), [], m["T"].tolist())
    me.uv_layers.new(name="uv").data.foreach_set("uv", m["UV"].reshape(-1))
    ob = bpy.data.objects.new(nombre, me)
    bpy.context.scene.collection.objects.link(ob)
    if pesos:
        for j, h in enumerate(NOMBRES):
            v = np.nonzero(m["W"][:, j] > .003)[0]
            if len(v):
                g = ob.vertex_groups.new(name=h)
                for i in v:
                    g.add([int(i)], float(m["W"][i, j]), "REPLACE")
    return ob


def de_objeto(ob):
    """Al revés: la malla de un objeto de Blender, con sus modificadores aplicados. Si tiene grupos con nombres de huesos, son sus pesos."""
    dg = bpy.context.evaluated_depsgraph_get()
    e = ob.evaluated_get(dg)
    me = e.to_mesh(preserve_all_data_layers=True, depsgraph=dg)
    me.calc_loop_triangles()
    mw = np.array(ob.matrix_world)
    V = np.array([v.co[:] for v in me.vertices], float) @ mw[:3, :3].T + mw[:3, 3]
    T = np.array([t.vertices[:] for t in me.loop_triangles], int).reshape(-1, 3)
    li = np.array([t.loops[:] for t in me.loop_triangles], int).reshape(-1, 3)
    m = dict(V=V, T=T)
    if me.uv_layers.active:
        uv = np.zeros(len(me.loops) * 2)
        me.uv_layers.active.data.foreach_get("uv", uv)
        m["UV"] = uv.reshape(-1, 2)[li]
    m["N"] = M.normales(V, T)
    m["mat"] = np.array([t.material_index for t in me.loop_triangles], int)
    gs = {g.index: NOMBRES.index(g.name) for g in ob.vertex_groups if g.name in NOMBRES}
    if gs:
        W = np.zeros((len(V), len(NOMBRES)))
        for i, v in enumerate(me.vertices):
            for g in v.groups:
                if g.group in gs:
                    W[i, gs[g.group]] = g.weight
        m["W"] = W / np.maximum(W.sum(1, keepdims=True), 1e-9)
    e.to_mesh_clear()
    return m


def hacer(q, cabelleras=None):
    """cabelleras: {aspecto: lo que cambia de la ficha (peinado, barba_forma, bigote)}, para el que no lleva el pelo de todos los días: el rey, el sabio."""
    c = Cuerpo()
    c.cara = None
    if "tez" in q:                                              # las fichas de cara.py traen la cabeza hecha: su forma, su piel, su pelo y sus ojos
        c.cara = base.modulo("cara.py").Cabeza(q)
        b = c.cara.b
    else:
        b = base.persona(q, piel=None)
    rig = base.HumanService.add_builtin_rig(b, "game_engine")
    alto = base.metros(b)
    me = b.data
    if c.cara:
        V = np.array(c.cara.p, float)
    elif me.shape_keys:
        k = b.shape_key_add(name="todo", from_mix=True)
        V = np.array([v.co[:] for v in k.data], float)
    else:
        V = np.array([v.co[:] for v in me.vertices], float)
    hs = {x.name: np.array(x.head_local, float) for x in rig.data.bones}
    grupos = {g.index: g.name for g in b.vertex_groups}
    n = len(V)
    W, dentro = np.zeros((n, len(NOMBRES))), np.zeros(n, bool)
    for i, v in enumerate(me.vertices):
        for g in v.groups:
            nom = grupos[g.group]
            if nom == "body":
                dentro[i] = True
            for h, k in _DE.get(nom, {}).items():
                W[i, NOMBRES.index(h)] += g.weight * k
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    c.q, c.alto = q, alto
    # ------------ cada tramo se lleva al del esqueleto común: gira lo justo, y se estira a lo largo sin engordar
    A, desvio = {}, {}
    for h, (x, y) in _TRAMO.items():
        p0, c0 = hs[x], np.asarray(E.HUESOS[h][0], float)
        L = b_ = np.eye(3) / alto
        if y:
            d, dc = hs[y] - p0, (np.asarray(E.HUESOS[h][1], float) if h not in _FIN else _FIN[h]) - c0
            u = E.unidad(d)
            L = _giro(d, dc) @ (np.eye(3) / alto + np.outer(u, u) * (np.linalg.norm(dc) / np.linalg.norm(d) - 1 / alto))
        A[h] = (L, c0 - L @ p0)
        desvio[h] = np.linalg.norm(p0 / alto - c0)
    c.desvio = desvio

    def llevar(V, W):
        r = np.zeros_like(V)
        for j, h in enumerate(NOMBRES):
            if W[:, j].any():
                base_h = h.rsplit("_", 1)[0]
                de = f"{_CON[base_h]}_{h[-1]}" if base_h in _CON else h
                L, t = A[de]
                r += W[:, j:j + 1] * (V @ L.T + t)
        return r
    V1 = llevar(V, W)
    # las suelas quedan a la altura que dé el tobillo: se baja o sube el pie entero para que pise z = 0
    pies = W[:, [NOMBRES.index(f"{h}_{l}") for h in ("pie", "punta") for l in "di"]].sum(1)
    z0 = V1[dentro][:, 2].min()
    V1[:, 2] -= z0 * np.clip(pies * 1.2, 0, 1)
    c.coronilla = V1[dentro][:, 2].max()
    # ------------ triángulos con su uv, y a qué isla y región pertenecen
    me.calc_loop_triangles()
    uv = np.zeros(len(me.loops) * 2)
    me.uv_layers.active.data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    T = np.array([t.vertices[:] for t in me.loop_triangles], int)
    UV = uv[np.array([t.loops[:] for t in me.loop_triangles], int)]
    ok = dentro[T].all(1)
    T, UV = T[ok], UV[ok]
    isla = isla_de(UV, V1[T])
    T, UV, isla = T[isla >= 0], UV[isla >= 0], isla[isla >= 0]
    N = M.normales(V1, T)
    m = dict(V=V1, T=T, UV=UV, N=N, W=W, metros=V)
    m = M.quedan(m, np.ones(len(T), bool))
    m["isla"] = isla
    Wt = m["W"][m["T"]].mean(1)
    suma = lambda *h: sum(Wt[:, NOMBRES.index(x)] for x in h)
    z = m["V"][m["T"]].mean(1)[:, 2]
    r = np.stack([suma("cabeza"), suma("cuello"), suma("pecho", "columna", "clavicula_d", "clavicula_i"), suma("cadera"), suma("brazo_d", "brazo_i"), suma("antebrazo_d", "antebrazo_i"),
                  suma("mano_d", "mano_i", "dedos_d", "dedos_i", "yemas_d", "yemas_i", "pulgar_d", "pulgar_i"), suma("muslo_d", "muslo_i"), suma("pierna_d", "pierna_i"),
                  suma("pie_d", "pie_i", "punta_d", "punta_i")], 1).argmax(1)
    r[(r == REGIONES.index("muslo")) & (z > .475)] = REGIONES.index("cadera")          # la ingle es de la cadera: nunca queda
    r[(r == REGIONES.index("torso")) & (z < .580)] = REGIONES.index("cadera")
    r[np.isin(isla, [list(ISLAS).index(k) for k in ("cabeza", "cuenca_d", "cuenca_i")])] = REGIONES.index("cabeza")
    c.malla = m | {"region": r}
    # las caras de cuatro lados, que para cortar tela sirven más
    us = np.unique(T)
    de = {tuple(sorted(t)): i for i, t in enumerate(T.tolist())}
    c.caras, c.region_cara = [], []
    for f in me.polygons:
        v = list(f.vertices)
        i = de.get(tuple(sorted(v[:3])), de.get(tuple(sorted((v[0], v[1], v[-1])))))
        if len(v) == 4 and i is not None:
            c.caras.append(np.searchsorted(us, v))
            c.region_cara.append(r[i])
    c.caras, c.region_cara = np.array(c.caras), np.array(c.region_cara)
    c.llevar = llevar
    c.cabeza = A["cabeza"]
    # ------------ lo suelto de la cara: va rígido con la cabeza
    c.ojos = _pieza(b, "eyes/low-poly/*.mhclo", "Eyes", A["cabeza"], c.cara and c.cara.ojos())
    c.cejas = None if c.cara else _pieza(b, f"eyebrows/{q.get('cejas', 'eyebrow001')}/*.mhclo", "Eyebrows", A["cabeza"])
    c.pelos, c.adornos = _pelos(q, b, c)
    c.pelos_juego = _pelos(q, b, c, "juego")[0] if c.cara else []          # el mismo peinado con menos mechones y más anchos
    c.suyos = {None: (len(c.pelos), len(c.pelos_juego))}                     # cuáles son de quién: los de todos y, después, los de cada cabellera, que van a la misma textura
    for a, x in (cabelleras or {}).items() if c.cara else ():
        c.cara.q = q | x
        lejos = _pelos(c.cara.q, b, c, "juego")[0]
        cerca = _pelos(c.cara.q, b, c)[0]
        c.suyos[a] = (slice(len(c.pelos), len(c.pelos) + len(cerca)), slice(len(c.pelos_juego), len(c.pelos_juego) + len(lejos)))
        c.pelos, c.pelos_juego = c.pelos + cerca, c.pelos_juego + lejos
        c.cara.q = q
    c.suyos[None] = tuple(slice(0, k) for k in c.suyos[None])
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    return c


def _pelos(q, b, c, nivel="cerca"):
    """El peinado y la barba, [(nombre, malla, imagen RGBA)], y los adornos de la cabeza, [(nombre, malla, {color, rug, metal})], que son de un color y van con la ropa.
    De cara.Cabeza si la ficha es de las suyas (tiene "tez"); si no, los de los paquetes."""
    if c.cara:
        obs = c.cara.pelo(nivel)
    else:
        obs = []
        for patron, clase in ((q.get("pelo") and f"hair/{q['pelo']}/*.mhclo", "Hair"), (q.get("barba") and f"clothes/{q['barba']}/*.mhclo", "Clothes")):
            if patron:
                previos = set(bpy.data.objects)
                base.HumanService.add_mhclo_asset(base.uno(patron), b, asset_type=clase, subdiv_levels=0)
                obs += [o for o in bpy.data.objects if o not in previos and o.type == "MESH"]
    r, adornos = [], []
    for o in obs:
        o.modifiers.clear()
        o.vertex_groups.clear()
        m = de_objeto(o)
        m["V"] = m["V"] @ c.cabeza[0].T + c.cabeza[1]
        m["N"] = M.normales(m["V"], m["T"])
        # lo que cuelga por la nuca se queda atrás; lo de adelante va con la cabeza
        k = np.clip((.90 - m["V"][:, 2]) / .07, 0, 1) * (m["V"][:, 1] > .0)
        m["W"] = np.zeros((len(m["V"]), len(NOMBRES)))
        m["W"][:, NOMBRES.index("cabeza")], m["W"][:, NOMBRES.index("pelo")] = 1 - k, k
        mt = o.data.materials[0] if o.data.materials else None
        im = next((n.image for n in mt.node_tree.nodes if n.type == "TEX_IMAGE" and n.image and "ormal" not in n.image.name and not n.image.name.endswith("_n")), None) if mt and mt.node_tree else None
        a = None
        if im:
            a = np.empty(len(im.pixels), np.float32)
            im.pixels.foreach_get(a)
            a = a.reshape(im.size[1], im.size[0], im.channels).astype(np.float64)
        if a is None or not mt.name.startswith("pelo_") and c.cara:
            p = mt.node_tree.nodes["Principled BSDF"].inputs
            adornos.append((o.name, m, dict(color=np.array(p["Base Color"].default_value[:3]), rug=p["Roughness"].default_value, metal=p["Metallic"].default_value)))
        else:
            r.append((mt.name, m, a))
    return r, adornos


def _pieza(b, patron, clase, a, ob=None):
    antes = set(bpy.data.objects)
    if ob is None:
        base.HumanService.add_mhclo_asset(base.uno(patron), b, asset_type=clase, subdiv_levels=0)
        ob = next(o for o in bpy.data.objects if o not in antes and o.type == "MESH")
    ob.modifiers.clear()
    ob.vertex_groups.clear()
    m = de_objeto(ob)
    m["V"] = m["V"] @ a[0].T + a[1]
    m["N"] = M.normales(m["V"], m["T"])
    m["W"] = np.zeros((len(m["V"]), len(NOMBRES)))
    m["W"][:, NOMBRES.index("cabeza")] = 1
    im = next((nd.image for mt in ob.data.materials if mt and mt.node_tree for nd in mt.node_tree.nodes if nd.type == "TEX_IMAGE" and nd.image), None)
    if im:
        p = np.empty(len(im.pixels), np.float32)
        im.pixels.foreach_get(p)
        m["imagen"] = p.reshape(im.size[1], im.size[0], im.channels).astype(float)
    return m
