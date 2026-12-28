"""Arma el soldado en Blender: mallas cerca y lejos, esqueleto, pesos y animaciones, y exporta el .glb.

blender --background -t 4 --python construir.py -- [--sin-animar] [--salida RUTA]
7k-moderno. GPL-3.0-or-later.
"""
import pathlib
import sys

sys.dont_write_bytecode = True
AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import bpy
import numpy as np
from mathutils import Vector

import malla as M

RAIZ = AQUI.parents[2]
arg = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SALIDA = pathlib.Path(arg[arg.index("--salida") + 1]) if "--salida" in arg else RAIZ / "frente3d/arte/normandos/soldado.glb"

PRUEBA = {"tela": (.10, .16, .50, 0, .9), "tela2": (.12, .18, .52, 0, .9), "cota": (.42, .43, .45, .8, .45), "acero": (.62, .63, .65, 1, .3),
          "cuero": (.26, .15, .08, 0, .6), "cabeza": (.55, .38, .29, 0, .6), "calza": (.33, .27, .20, 0, .9), "madera": (.35, .22, .12, 0, .7),
          "vaina": (.2, .1, .06, 0, .5), "escudo": (.10, .16, .50, 0, .6)}


def esqueleto():
    dat = bpy.data.armatures.new("esqueleto")
    ob = bpy.data.objects.new("esqueleto", dat)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (a, b, padre) in M.HUESOS.items():
        eb = dat.edit_bones.new(n)
        eb.head, eb.tail = Vector(a), Vector(b)
        d = np.array(b, float) - np.array(a, float)
        eb.align_roll(Vector((0, -1, 0)) if abs(d[1]) < .8 * np.linalg.norm(d) else Vector((0, 0, 1)))
        if padre:
            eb.parent = dat.edit_bones[padre]
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in ob.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return ob


def malla(nombre, d, esq, un_material):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(d["v"].tolist(), [], d["t"].tolist())
    me.validate()
    capa = me.uv_layers.new(name="UVMap")
    lv = np.array([l.vertex_index for l in me.loops])
    capa.data.foreach_set("uv", d["uv"][lv].astype(np.float32).ravel())
    # segunda UV: la clase de pieza (malla.Parte), en octavos, y si se puede sacar de la sombra (el glTF da vuelta la V)
    clase = np.stack([d["clase"][lv] / 8.0, 1.0 - d["sin_sombra"][lv]], -1)
    me.uv_layers.new(name="Clase").data.foreach_set("uv", clase.astype(np.float32).ravel())
    me.shade_smooth()
    me.normals_split_custom_set_from_vertices(d["n"].tolist())
    ob = bpy.data.objects.new(nombre, me)
    bpy.context.collection.objects.link(ob)
    if un_material:
        ma = bpy.data.materials.new("soldado") if "soldado" not in bpy.data.materials else bpy.data.materials["soldado"]
        ma.use_backface_culling = False
        me.materials.append(ma)
    else:
        idx = {}
        for m in d["mats"]:
            if m not in idx:
                idx[m] = len(idx)
                ma = bpy.data.materials.get("p_" + m) or bpy.data.materials.new("p_" + m)
                ma.use_nodes = True
                b = ma.node_tree.nodes["Principled BSDF"]
                r, g, bb, me_, ru = PRUEBA[m]
                b.inputs["Base Color"].default_value = (r, g, bb, 1)
                b.inputs["Metallic"].default_value = me_
                b.inputs["Roughness"].default_value = ru
                me.materials.append(ma)
        me.polygons.foreach_set("material_index", [idx[m] for m in d["mats"]])
    for h in M.HUESOS:
        ob.vertex_groups.new(name=h)
    W = np.zeros((len(d["v"]), len(M.HUESOS)))
    nom = list(M.HUESOS)
    for base, n, w in d["pesos"]:
        for h, x in w.items():
            W[base:base + n, nom.index(h)] += x
    # como mucho cuatro huesos por vértice, y que sumen uno
    orden = np.argsort(-W, axis=1)
    for f in range(4, W.shape[1]):
        W[np.arange(len(W)), orden[:, f]] = 0
    W[W < .004] = 0
    W /= W.sum(1, keepdims=True)
    for j, h in enumerate(nom):
        vg = ob.vertex_groups[h]
        for i in np.nonzero(W[:, j])[0]:
            vg.add([int(i)], float(W[i, j]), "REPLACE")
    ob.parent = esq
    mod = ob.modifiers.new("esqueleto", "ARMATURE")
    mod.object = esq
    return ob


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    un = "--partes" not in arg
    rects, dens = M.repartir()
    esq = esqueleto()
    for nivel in ("cerca", "lejos"):
        d = M.generar(nivel, rects)
        ob = malla(nivel, d, esq, un)
        print(f"SOLDADO {nivel}: {len(d['t'])} triángulos, {len(ob.data.vertices)} vértices, {len(M.HUESOS)} huesos, {dens} texeles por unidad")
    if "--sin-animar" not in arg:
        import animar
        animar.todas(esq)
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(SALIDA), export_format="GLB", export_animations="--sin-animar" not in arg, export_tangents=True,
                              export_yup=True, export_apply=False, export_animation_mode="ACTIONS", export_force_sampling=True,
                              export_optimize_animation_size=True, export_def_bones=False, export_all_influences=False,
                              export_image_format="NONE" if un else "AUTO")
    print("SOLDADO escrito", SALIDA, SALIDA.stat().st_size // 1024, "KB")


main()
