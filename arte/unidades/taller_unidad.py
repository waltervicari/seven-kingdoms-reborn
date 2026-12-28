"""El taller de lo que se mueve y no es gente: armas, barcos, monstruos y dioses. Con esto un guion de arte/unidades/ hace una cosa entera:

    import taller_unidad as T
    from malla import V, uvr                     # y obra, objetos...: las piezas y los materiales de los edificios (arte/normandos)

    HUESOS = {"chasis": ((0, 0, .2), None), "rueda_d": ((-.3, 0, .16), "chasis")}      # dónde gira cada parte, y de cuál cuelga

    def armar(m):                                # se llama dos veces: de cerca y, con malla.BAJO, de lejos
        with m.en("chasis"):                     # todo lo que se modele acá adentro se mueve con ese hueso
            m.viga(...)
        with m.en("rueda_d"):
            ...

    def caminar(f, t):                           # f: por dónde va, de 0 a 1; t: segundos. Devuelve {hueso: (grados x, y, z)} o {hueso: (grados, (dx, dy, dz))}
        return {"rueda_d": (360 * f, 0, 0)}

    T.sacar("catapulta", armar, HUESOS, {"quieto-loop": (2, quieto), "caminar-loop": (1, caminar), "atacar_1": (.8, atacar), "morir": (.8, morir)}, paso=1.0)

Ejes: X al este, Y al norte, Z para arriba; **mira al sur (-Y)**, así que su izquierda es +X. Un casillero es 1 y una persona mide 0,85.
Deja en frente3d/arte/unidades/ NOMBRE.glb (mallas cerca y lejos, esqueleto y movimientos), NOMBRE.tres, el .import, y NOMBRE_propio.png en .sk/unidades, que
a_webp.py convierte. Lo corre construir.sh. Qué tiene que cumplir: LEEME.md. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import contextlib
import importlib
import math
import pathlib
import sys

sys.dont_write_bytecode = True
AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path[:0] = [str(AQUI), str(RAIZ / "arte/normandos")]

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

import atlas  # noqa: E402
import lienzo  # noqa: E402
import malla  # noqa: E402
import mapa  # noqa: E402

lienzo.SALIDA = RAIZ / ".sk/unidades"            # lo de los edificios queda aparte
SALIDA = RAIZ / "frente3d/arte/unidades"
FPS = 30
TOPES = {True: (6000, 1500), False: (3000, 750)}      # si es grande: triángulos de cerca y de lejos. Los mismos de probar_unidades.gd
GRANDE = 1.1                                      # lo es si su lado más largo pasa de esto
_familia = None


def familia(nombre):
    """El atlas chico que comparten varias cosas, con lo que al de los edificios le falta (pelo, escamas, velas): atlas_NOMBRE.py. Hay que llamarla antes de modelar."""
    global _familia
    f = importlib.import_module(f"atlas_{nombre}")
    atlas.sumar(nombre, f.FRANJAS, *f.LADOS)
    _familia = nombre
    return f


class Cuerpo(malla.Malla):
    """Una Malla de los edificios en la que cada vértice sabe con qué hueso se mueve."""

    def __init__(s, semilla=1):
        super().__init__(semilla)
        s.W, s.hueso = [], None

    @contextlib.contextmanager
    def en(s, hueso):
        """hueso = su nombre, para una parte rígida; o f(punto) -> {hueso: peso}, para lo que se dobla (hasta cuatro)."""
        antes, s.hueso = s.hueso, hueso
        yield s
        s.hueso = antes

    def vert(s, *a, **k):
        assert s.hueso, "falta decir de qué hueso es: with m.en(...)"
        i = super().vert(*a, **k)
        s.W.append(s.hueso(s.P[i]) if callable(s.hueso) else {s.hueso: 1.0})
        return i

    def pegar(s, otra, M=None):
        super().pegar(otra, M)
        s.W += getattr(otra, "W", None) or [{s.hueso: 1.0}] * len(otra.P)


# ---------- para que se mueva ----------
def pisada(f, paso, alto, apoyo=.62):
    """Dónde va un pie, respecto de cuando está quieto: (dy, dz). f = por dónde va ese pie en su ciclo. Apoyado, retrocede justo lo que avanza el cuerpo:
    así no patina. Adelante es -Y."""
    f %= 1
    largo = paso * apoyo
    if f < apoyo:
        return largo * (f / apoyo - .5), 0.0
    q = (f - apoyo) / (1 - apoyo)
    s = q * q * (3 - 2 * q)
    return largo * (.5 - s), alto * math.sin(math.pi * q) ** 1.2


def plegar(a, b, c, destino, para=0.0):
    """Los grados de una pata de dos tramos para que su punta llegue a destino. a, b, c = (y, z) de la cadera, la rodilla y el pie, en la pose de modelado; para =
    los grados que ya giró el cuerpo. Devuelve (grados del tramo de arriba, grados del de abajo), alrededor de X. Se pliega para donde ya está plegada."""
    l1, l2 = math.dist(a, b), math.dist(b, c)
    ang = lambda p, q: math.atan2(q[1] - p[1], q[0] - p[0])
    d = min(math.dist(a, destino), (l1 + l2) * .9995)
    lado = 1 if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) < 0 else -1
    alfa = math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
    arriba = ang(a, destino) + lado * alfa
    codo = a[0] + l1 * math.cos(arriba), a[1] + l1 * math.sin(arriba)
    g1 = math.degrees(arriba - ang(a, b))
    g2 = math.degrees(ang(codo, destino) - ang(b, c))
    vuelta = lambda g: (g + 180) % 360 - 180
    return vuelta(g1 - para), vuelta(g2 - g1)


def pasa(f, *puntos):
    """Una curva suave por (f, valor), en orden. Para los movimientos que no se repiten."""
    if f <= puntos[0][0]:
        return puntos[0][1]
    for (f0, a), (f1, b) in zip(puntos, puntos[1:]):
        if f <= f1:
            q = (f - f0) / (f1 - f0)
            return a + (b - a) * q * q * (3 - 2 * q)
    return puntos[-1][1]


# ---------- armarlo ----------
def _esqueleto(huesos):
    """Todos los huesos apuntan igual, así girar en X, Y o Z es girar en los ejes del modelo, estén donde estén."""
    dat = bpy.data.armatures.new("esqueleto")
    ob = bpy.data.objects.new("esqueleto", dat)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (p, padre) in {"raiz": ((0, 0, 0), None), **huesos}.items():
        eb = dat.edit_bones.new(n)
        eb.head, eb.tail, eb.roll = Vector(p), Vector(p) + Vector((0, .05, 0)), 0
        if n != "raiz":
            eb.parent = dat.edit_bones[padre or "raiz"]
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in ob.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return ob


def _mover(esq, movimientos):
    bpy.context.scene.render.fps = FPS
    esq.animation_data_create()
    nombres = [b.name for b in esq.data.bones]
    for nombre, (dura, f) in movimientos.items():
        n = round(dura * FPS)
        assert abs(n / FPS - dura) < 1e-6, f"{nombre}: {dura} s no son cuadros enteros de un treintavo"
        poses = [f(i / n, i / FPS) for i in range(n + 1)]
        if nombre.endswith("-loop"):
            for h in nombres:
                a, b = (_pose(p.get(h)) for p in (poses[0], poses[-1]))
                assert abs(a[0].dot(b[0])) > .9999 and (a[1] - b[1]).length < .004, f"{nombre}: {h} no termina donde empezó; lo que gira, vueltas enteras"
        act = bpy.data.actions.new(nombre)
        act.use_fake_user = True
        for h in nombres:
            antes, giros, lugares = None, [], []
            for p in poses:
                assert not set(p) - set(nombres), f"{nombre}: no hay ningún hueso {set(p) - set(nombres)}"
                q, l = _pose(p.get(h))
                if antes and antes.dot(q) < 0:
                    q = -q
                antes = q
                giros.append(q)
                lugares.append(l)
            for ruta, vals in (("rotation_quaternion", np.array(giros)), ("location", np.array(lugares))):
                if ruta == "location" and np.abs(vals).max() < 1e-6:
                    continue
                for c in range(vals.shape[1]):
                    fc = act.fcurves.new(f'pose.bones["{h}"].{ruta}', index=c, action_group=h)
                    fc.keyframe_points.add(len(vals))
                    fc.keyframe_points.foreach_set("co", np.stack([np.arange(len(vals)), vals[:, c]], 1).ravel())
                    fc.keyframe_points.foreach_set("interpolation", [1] * len(vals))
                    fc.update()
        esq.animation_data.action = act
    esq.animation_data.action = None


def _pose(p):
    if p is None:
        return Euler((0, 0, 0)).to_quaternion(), Vector((0, 0, 0))
    giro, va = p if isinstance(p[0], (tuple, list)) else (p, (0, 0, 0))
    return Euler([math.radians(g) for g in giro], "XYZ").to_quaternion(), Vector(va)


def _objeto(m, nivel, nombre, esq):
    ob = m.objeto(nivel, nombre)
    me = ob.data
    # un solo material: lo que lleva una franja suya queda con la V corrida, y así lo separa el sombreador
    idx = np.array(m.T, dtype=np.int32).ravel()
    me.uv_layers["UVMap"].data.foreach_set("uv", np.array(m.UV, dtype=np.float32)[idx].ravel())
    me.polygons.foreach_set("material_index", np.zeros(len(me.polygons), np.int32))
    while len(me.materials) > 1:
        me.materials.pop()
    por_peso = {}
    for i, w in enumerate(m.W):
        w = sorted(((v, h) for h, v in w.items() if v > .004), reverse=True)[:4]
        suma = sum(v for v, _ in w)
        for v, h in w:
            por_peso.setdefault((h, round(v / suma, 3)), []).append(i)
    for h in esq.data.bones.keys():
        ob.vertex_groups.new(name=h)
    for (h, v), ids in por_peso.items():
        assert h in ob.vertex_groups, f"no hay ningún hueso {h}"
        ob.vertex_groups[h].add(ids, v, "REPLACE")
    ob.parent = esq
    ob.modifiers.new("esqueleto", "ARMATURE").object = esq


TRES = '''[gd_resource type="ShaderMaterial" load_steps=%d format=3]

[ext_resource type="Shader" path="res://arte/unidades/unidad_tropa.gdshader" id="1"]
[ext_resource type="Texture2D" path="res://arte/normandos/normando_color.webp" id="2"]
[ext_resource type="Texture2D" path="res://arte/normandos/normando_normal.webp" id="3"]
[ext_resource type="Texture2D" path="res://arte/normandos/normando_orm.webp" id="4"]
[ext_resource type="Texture2D" path="res://arte/unidades/%s_propio.webp" id="5"]
%s
[resource]
shader = ExtResource("1")
shader_parameter/atlas_color = ExtResource("2")
shader_parameter/atlas_normal = ExtResource("3")
shader_parameter/atlas_orm = ExtResource("4")
shader_parameter/propio = ExtResource("5")
%smetadata/paso = %s
'''


def sacar(nombre, armar, huesos, movimientos, paso=.75, lado=512, sem=1, tuerce=.004, suciedad=1.0, barro=.20, rayos=32, piso=True):
    """paso = cuántos casilleros avanza en una vuelta de «caminar»: si no coincide, patina. lado = del mapa propio, en píxeles. tuerce = cuánto se deforma todo, para
    que nada quede a escuadra (0 si algo gira y se le nota). suciedad y barro = cuánta mugre lleva al pie y hasta qué altura. piso = False para lo que flota o vuela."""
    niveles = []
    for bajo in (False, True):
        malla.limpiar()
        malla.BAJO = bajo
        m = Cuerpo(sem)
        armar(m)
        if tuerce:
            m.deformar(tuerce, 3, sem)
        m.hornear(rayos, suelo=piso, suciedad=suciedad, alto_suciedad=barro, sem=sem)
        niveles.append(m)
    malla.BAJO = False
    mapa.poner([([niveles[0]], 1.0), ([niveles[1]], .5)], nombre, (lado, lado), sem, rayos, piso=piso)
    malla.limpiar()
    esq = _esqueleto(huesos)
    for nivel, m in zip(("cerca", "lejos"), niveles):
        _objeto(m, nivel, nombre, esq)
    _mover(esq, movimientos)
    SALIDA.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(SALIDA / f"{nombre}.glb"), export_format="GLB", export_yup=True, export_apply=False, export_normals=True, export_tangents=False,
                              export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_materials="EXPORT", export_image_format="NONE",
                              export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True, export_optimize_animation_size=True,
                              export_def_bones=False, export_all_influences=False, export_morph=False, export_extras=False)
    suyo = [f'[ext_resource type="Texture2D" path="res://arte/unidades/{_familia}_{q}.webp" id="{6 + i}"]\n' for i, q in enumerate(("color", "normal", "orm"))] if _familia else []
    (SALIDA / f"{nombre}.tres").write_text(TRES % (6 + len(suyo), nombre, "".join(suyo),
                                                   "".join(f'shader_parameter/suyo_{q} = ExtResource("{6 + i}")\n' for i, q in enumerate(("color", "normal", "orm")) if suyo), f"{paso:g}"))
    P = np.array([tuple(p) for p in niveles[0].P])
    lados = P.max(0) - P.min(0)
    print(f"{nombre}: {lados[0]:.2f} de ancho, {lados[1]:.2f} de largo y {lados[2]:.2f} de alto; {len(huesos) + 1} huesos")
    for m, tope, nivel in zip(niveles, TOPES[bool(lados.max() > GRANDE)], ("cerca", "lejos")):
        print(f"  {nivel}: {m.tris} triángulos de {tope}{'   OJO: se pasa' if m.tris > tope else ''}", flush=True)
