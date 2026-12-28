"""El camello del mercado: la misma caravana del mapa (frente3d/arte/unidades/caravana.glb), echada. Se leen sus mallas y sus huesos, se doblan las patas como las dobla un
camello (la de adelante, apoyada en la rodilla y con la caña para atrás; la de atrás, con el corvejón en el piso y la caña para adelante) y la panza se aplasta contra el piso.
Usa las imágenes de la caravana, sin copiarlas: mercado_camello.tres. Si cambia la caravana, se rehace con el mercado. GPL-3.0-or-later. Parte de 7k-moderno."""
import json
import math
import pathlib
import struct

import bpy
import numpy as np
from mathutils import Matrix, Vector

DE = pathlib.Path(__file__).parents[2] / "frente3d/arte/unidades/caravana.glb"
MATERIAL = "mercado_camello"
ESCALA = .70                       # la de los puestos, y no la del mapa: entero ocuparía media plaza
PISO_RODILLA, PISO_CORVEJON = .055, .060
HUNDE = .010                       # cuánto se aplasta la panza
ADELANTE = .165                    # para que quede centrado en su lugar, con la cabeza afuera
MIRA = {"cuello": 3, "nuca": 6, "cabeza": 14}      # grados que gira para el lado de la plaza
LLEVA = {"d": (.040, .100, .045), "t": (.045, -.040, .050)}      # cuánto se corren las patas: para afuera, para atrás y para arriba. Dobladas, asoman al costado de la panza
CARGA = (.030, -9)                 # cuánto sube y cuánto se abre: se apoya en el piso
_TIPO = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
_hechos = {}


def _leer(nivel):
    """Lo de ese nivel, con las medidas de Blender: puntos, normales, uv, color, huesos, pesos, triángulos, y de cada hueso su lugar y de quién cuelga."""
    d = DE.read_bytes()
    n = struct.unpack("<I", d[12:16])[0]
    j, datos = json.loads(d[20:20 + n]), d[28 + n:]

    def ver(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        return np.frombuffer(datos, _TIPO[a["componentType"]], a["count"] * k, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, k)
    p = next(m for m in j["meshes"] if m["name"] == nivel)["primitives"][0]
    a = {k: ver(i) for k, i in p["attributes"].items()}
    de_pie = lambda v: np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1).astype(float)
    nodos, padre = j["nodes"], {}
    for i, q in enumerate(j["nodes"]):
        for h in q.get("children", []):
            padre[h] = i
    orden = j["skins"][0]["joints"]
    huesos = [(nodos[i]["name"], Vector(nodos[i].get("translation", (0, 0, 0))), nodos[padre[i]]["name"]) for i in orden]
    assert [h[0] for h in huesos[:2]] == ["raiz", "tronco"], huesos
    return (de_pie(a["POSITION"]), de_pie(a["NORMAL"]), a["TEXCOORD_0"].astype(float), a["COLOR_0"] / 65535.0, a["JOINTS_0"], a["WEIGHTS_0"].astype(float),
            ver(p["indices"]).reshape(-1, 3).astype(int), huesos)


def _pieza(P, T, en):
    """Los triángulos de la pieza suelta que pasa más cerca de ese punto."""
    _, junto = np.unique(P.round(5), axis=0, return_inverse=True)
    t, va = junto.ravel()[T], np.zeros(len(P), bool)
    va[junto.ravel()[np.linalg.norm(P - en, axis=1).argmin()]] = True
    while True:
        k = va[t].any(1)
        if va[t[k]].all():
            return k
        va[t[k]] = True


def _con_buena_rienda(q):
    """La rienda del nivel de juego viene sin algunos puntos y, doblada, queda como una cinta: va la de cerca, que son treinta triángulos."""
    a, b, punto = q[:7], _leer("cerca")[:7], (.1525, -.4906, .7926)
    k, d = _pieza(a[0], a[6], (.144, -.5608, .7988)), _pieza(b[0], b[6], punto)
    assert k.sum() < 80 and d.sum() < 200, (k.sum(), d.sum())
    print(f"  rienda: {k.sum()} triángulos, y ahora {d.sum()}")
    return (*(np.concatenate([x, y]) for x, y in zip(a[:6], b[:6])), np.concatenate([a[6][~k], b[6][d] + len(a[0])]), q[7])


def _doblar(P, N, J, W, M):
    """Con cuaterniones dobles: sumando matrices, una rodilla doblada a 140 grados queda chata como una hoja."""
    q = np.array([m.to_quaternion() for m in M])                                    # w, x, y, z
    t = np.array([m.to_translation() for m in M])
    q[(q @ q[0]) < 0] *= -1

    def por(a, b):
        w = a[..., :1] * b[..., :1] - (a[..., 1:] * b[..., 1:]).sum(-1, keepdims=True)
        return np.concatenate([w, a[..., :1] * b[..., 1:] + b[..., :1] * a[..., 1:] + np.cross(a[..., 1:], b[..., 1:])], -1)
    d = por(np.concatenate([np.zeros((len(t), 1)), t], 1), q) / 2
    mayor = np.take_along_axis(J, W.argmax(1)[:, None], 1)[:, 0]
    signo = np.where((q[J] * q[mayor][:, None]).sum(-1) < 0, -1, 1) * W
    a, b = (q[J] * signo[..., None]).sum(1), (d[J] * signo[..., None]).sum(1)
    largo = np.linalg.norm(a, axis=1, keepdims=True)
    a, b = a / largo, b / largo
    gira = lambda v: v + 2 * np.cross(a[:, 1:], np.cross(a[:, 1:], v) + a[:, :1] * v)
    lleva = 2 * por(b, a * [1, -1, -1, -1])[:, 1:]
    return gira(P) + lleva, gira(N)


def echado(nivel):
    """(puntos, normales, uv, color, triángulos), con la cabeza para el este y apoyado en el piso."""
    if nivel in _hechos:
        return _hechos[nivel]
    P, N, UV, C, J, W, T, huesos = _con_buena_rienda(_leer(nivel)) if nivel == "juego" else _leer(nivel)
    quieto = {}
    for n, t, de in huesos:
        quieto[n] = (quieto[de] if de in quieto else Vector()) + t
    # lo que es apenas de la pata (la lana del pecho, las borlas) se queda con el cuerpo: si no, sube con el muslo y asoma por el cuello
    nombres = [h[0] for h in huesos]
    de_pata = np.isin(J, [i for i, n in enumerate(nombres) if n[:4] in ("pata", "cana", "pie_")])
    era = (W * de_pata).sum(1)
    k = np.clip((era - .55) / .40, 0, 1)
    va = k * k * (3 - 2 * k)
    W = np.where(de_pata, W * (va / np.maximum(era, 1e-9))[:, None], W)
    J, W = np.c_[J, np.full(len(J), nombres.index("tronco"))], np.c_[W, 1 - W.sum(1)]
    # cuánto baja: hasta que la panza se aplaste un poco
    del_tronco = (W * (J == nombres.index("tronco"))).sum(1) > .95
    baja = np.percentile(P[del_tronco, 2], 1) + HUNDE
    x = lambda g: Matrix.Rotation(math.radians(g), 3, 'X')
    pose = {n: Matrix.Rotation(math.radians(g), 3, 'Z') for n, g in MIRA.items()}
    for l in "id":
        # el ángulo de la pata, para que la articulación del medio toque el piso
        for p, cana, toca, para in (("d", 88, PISO_RODILLA, -1), ("t", -84, PISO_CORVEJON, 1)):
            de = quieto[f"pata_{p}{l}"].z - baja + LLEVA[p][2]
            v = next(t for n, t, _ in huesos if n == f"cana_{p}{l}")
            g = para * next(k for k in range(0, 100) if de + (x(para * k) @ v).z >= toca or k == 99)
            pose[f"pata_{p}{l}"] = x(g)
            pose[f"cana_{p}{l}"] = x(-g) @ Matrix.Rotation(math.radians(7 if (p == "d") == (l == "i") else -7), 3, 'Z') @ x(cana)      # al lado de lo de arriba, y no adentro
            pose[f"pie_{p}{l}"] = x(80 if p == "d" else 84)
    for n, s in (("carga_i", 1), ("carga_d", -1)):
        pose[n] = Matrix.Rotation(math.radians(CARGA[1] * s), 3, 'Y')
    M = {}
    for n, t, de in huesos:
        t = t - Vector((0, 0, baja)) if n == "tronco" else t + Vector((0, 0, CARGA[0])) if n.startswith("carga") \
            else t + Vector((math.copysign(LLEVA[n[5]][0], t.x), *LLEVA[n[5]][1:])) if n.startswith("pata") else t
        M[n] = (M[de] if de in M else Matrix()) @ Matrix.Translation(t) @ pose.get(n, Matrix.Identity(3)).to_4x4()
    P, N = _doblar(P, N, J, W, [M[n] @ Matrix.Translation(-quieto[n]) for n in nombres])
    # lo que quedó abajo del piso se aplasta, y se abre un poco: el peso
    b = np.clip(-P[:, 2], 0, None)
    P[:, 0] *= 1 + np.clip(b, 0, .1) * .6
    P[:, 2] = np.where(P[:, 2] < 0, .002 * np.exp(-b * 20), P[:, 2])
    P = np.stack([-P[:, 1] - ADELANTE, P[:, 0], P[:, 2]], 1) * ESCALA       # miraba al sur
    N = np.stack([-N[:, 1], N[:, 0], N[:, 2]], 1)
    N /= np.linalg.norm(N, axis=1)[:, None]
    # lo que no se ve nunca: las caras aplastadas contra el piso
    T = T[~(P[T, 2] < .004).all(1)]
    usa, T = np.unique(T, return_inverse=True)
    r = P[usa], N[usa], UV[usa], C[usa], T.reshape(-1, 3)
    print(f"  camello echado, {nivel}: {len(r[4])} triángulos, baja {baja:.3f}, de {r[0].min(0).round(3)} a {r[0].max(0).round(3)}", flush=True)
    _hechos[nivel] = r
    return r


class Bulto:
    """Lo que piden las cuentas de mercado.py: sus puntos y sus triángulos, girado."""
    def __init__(s, nivel, giro):
        G = Matrix.Rotation(math.radians(giro), 3, 'Z')
        P, *_, T = echado(nivel)
        s.P, s.T = [G @ Vector(p) for p in P], [tuple(int(i) for i in t) for t in T]


def poner(nombre, nivel, lugar, giro):
    """El objeto de Blender, listo para exportar."""
    P, N, UV, C, T = echado(nivel)
    G = np.array(Matrix.Rotation(math.radians(giro), 3, 'Z'))
    me = bpy.data.meshes.new(nombre)
    me.from_pydata((P @ G.T).tolist(), [], T.tolist())
    capa = me.uv_layers.new(name="UVMap")
    uv = np.stack([UV[:, 0], 1 - UV[:, 1]], 1).astype(np.float32)
    capa.data.foreach_set("uv", uv[T.ravel()].ravel())
    col = me.color_attributes.new("Color", 'FLOAT_COLOR', 'POINT')
    col.data.foreach_set("color", C.astype(np.float32).ravel())
    me.color_attributes.active_color = col
    me.normals_split_custom_set_from_vertices((N @ G.T).tolist())
    me.materials.append(bpy.data.materials.get(MATERIAL) or bpy.data.materials.new(MATERIAL))
    o = bpy.data.objects.new(nombre, me)
    o.location = (*lugar, 0)
    bpy.context.scene.collection.objects.link(o)
    return o
