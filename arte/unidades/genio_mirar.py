"""Mirar al genio mientras se lo esculpe, sin exportar nada: MIRAR=carpeta VISTAS=cara,todo... arte/unidades/construir.sh genio. Cada vista: la postura, desde dónde y hasta dónde.
GPL-3.0-or-later. Parte de 7k-moderno."""
import math
import os
import types

import bpy
import numpy as np
from mathutils import Matrix, Vector

# nombre: (movimiento, segundo, a qué mira, desde qué giro y alto en grados, casilleros de ancho)
VISTAS = {
    "cara": ("quieto-loop", 0, (0, -.30, 1.16), 14, 8, .72), "perfil": ("quieto-loop", 0, (0, -.20, 1.16), 78, 8, .80), "todo": ("quieto-loop", 0, (0, 0, .62), 28, 38, 2.7),
    "brazos": ("quieto-loop", 0, (0, -.35, .72), 6, 22, 1.3), "espalda": ("quieto-loop", 0, (0, 0, .75), 195, 30, 1.6), "suelta": ("atacar_1", .5, (0, -.35, .85), 30, 12, 1.7), "junta": ("atacar_1", .24, (0, -.35, .6), 40, 25, 1.9),
    "pecho": ("atacar_1", .5, (.12, -.33, .85), 10, 5, .5), "nuca": ("quieto-loop", 0, (0, 0, 1.05), 140, 30, .8),
    "faja": ("quieto-loop", 0, (0, -.3, .38), 20, 20, 1.2), "atras": ("quieto-loop", 0, (0, .9, .1), 150, 35, 1.9), "mano": ("atacar_1", .5, (.25, -.80, 1.18), 35, 5, .5), "bota": ("quieto-loop", 0, (.25, .35, .08), 130, 25, .95), "lado": ("quieto-loop", 0, (0, 0, .5), 90, 12, 1.9), "alza": ("atacar_1", .40, (0, -.35, .75), -35, 15, 1.7),
}


def mirar(C, partes, huesos, movimientos):
    sale = os.environ["MIRAR"]
    os.makedirs(sale, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="cycles")
    esc = bpy.context.scene
    esc.render.engine = "CYCLES"
    esc.cycles.samples, esc.cycles.use_denoising = 24, False
    esc.render.resolution_x, esc.render.resolution_y = 900, 900
    esc.view_settings.view_transform = "Standard"
    mundo = bpy.data.worlds.new("m")
    esc.world = mundo
    mundo.use_nodes = True
    mundo.node_tree.nodes["Background"].inputs[0].default_value = (.42, .50, .62, 1)
    mundo.node_tree.nodes["Background"].inputs[1].default_value = .55
    sol = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN"))
    sol.data.energy, sol.data.angle = 3.6, .03
    esc.collection.objects.link(sol)
    mat = bpy.data.materials.new("m")
    mat.use_nodes = True
    n, u = mat.node_tree.nodes, mat.node_tree.links
    b = n["Principled BSDF"]
    for que, a in (("tinte", "Base Color"), ("orm", None)):
        k = n.new("ShaderNodeAttribute")
        k.attribute_name = que
        if a:
            u.new(k.outputs[0], b.inputs[a])
        else:
            z = n.new("ShaderNodeSeparateColor")
            u.new(k.outputs[0], z.inputs[0])
            u.new(z.outputs[1], b.inputs["Roughness"])
            u.new(z.outputs[2], b.inputs["Metallic"])
    piezas = []
    for p in partes:
        cual = p.HV, p.HT, p.HN
        r = p.pinta(types.SimpleNamespace(P=p.HV, N=p.HN, cav=p.cav, ao=np.ones(len(p.HV)), dato=p.dato))
        N = p.HN
        if "alto" in r:
            e = .0012
            h0 = r["alto"](p.HV)
            g = np.stack([r["alto"](p.HV + np.eye(3)[j] * e) - h0 for j in range(3)], 1) / e
            N = C.M.unidad(N - (g - (g * N).sum(1, keepdims=True) * N))
        dado = lambda q, v: np.broadcast_to(np.asarray(r.get(q, v), float), len(p.HV))
        col = C.lineal(np.clip(r["color"], 0, 1))
        re = dado("reino", 0)[:, None]
        col = col * (1 - re) + re * np.array((.42, .020, .025)) * (.10 + 1.30 * (col @ (.3, .59, .11)))[:, None]
        for v, t, _, nn, hueso in C._copias(dict(V=p.HV, T=p.HT, UV=np.zeros((len(p.HT), 3, 2)), N=N), p):
            piezas.append((v, t, nn, col, np.stack([dado("ao", 1), dado("rug", .8), dado("metal", 0)], 1), C._pesos(hueso, v)))
        print("  ", p.nombre, len(p.HT), flush=True)
    for que in os.environ.get("VISTAS", "cara,todo,brazos,espalda").split(","):
        clip, seg, a, giro, alto, ancho = VISTAS[que]
        dura, f = movimientos[clip]
        pose = f(seg / dura, seg)
        M = {}
        for h, (cab, padre) in huesos.items():
            q, l, s = C._pose(pose.get(h))
            m = Matrix.Translation(Vector(cab)) @ Matrix.Translation(Vector(l)) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((*s, 1)) @ Matrix.Translation(-Vector(cab))
            M[h] = (M[padre] if padre else Matrix.Identity(4)) @ m
        obs = []
        for v, t, nn, col, orm, (hs, w) in piezas:
            V, N = np.zeros_like(v), np.zeros_like(v)
            for j, h in enumerate(hs):
                m = np.array(M[h])
                V += w[:, j:j + 1] * (v @ m[:3, :3].T + m[:3, 3])
                N += w[:, j:j + 1] * (nn @ m[:3, :3].T)
            me = bpy.data.meshes.new("x")
            me.vertices.add(len(V))
            me.vertices.foreach_set("co", V.astype(np.float32).ravel())
            me.loops.add(len(t) * 3)
            me.loops.foreach_set("vertex_index", np.ascontiguousarray(t).ravel())
            me.polygons.add(len(t))
            me.polygons.foreach_set("loop_start", np.arange(len(t)) * 3)
            me.update(calc_edges=True)
            me.polygons.foreach_set("use_smooth", np.ones(len(t), bool))
            me.normals_split_custom_set_from_vertices(C.M.unidad(N).tolist())
            for q, x in (("tinte", col), ("orm", orm)):
                me.color_attributes.new(q, "FLOAT_COLOR", "POINT").data.foreach_set("color", np.concatenate([x, np.ones((len(x), 1))], 1).astype(np.float32).ravel())
            me.materials.append(mat)
            o = bpy.data.objects.new("x", me)
            esc.collection.objects.link(o)
            obs.append(o)
        cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
        esc.collection.objects.link(cam)
        g, e = math.radians(giro), math.radians(alto)
        d = Vector((math.sin(g) * math.cos(e), -math.cos(g) * math.cos(e), math.sin(e)))
        cam.data.angle = math.radians(28)
        cam.location = Vector(a) + d * (ancho / 2 / math.tan(math.radians(14)))
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        sol.rotation_euler = (Vector((math.sin(g - .8) * .75, -math.cos(g - .8) * .75, .85))).to_track_quat("Z", "Y").to_euler()
        esc.camera = cam
        esc.render.filepath = os.path.join(sale, que + ".png")
        bpy.ops.render.render(write_still=True)
        for o in obs:
            bpy.data.meshes.remove(o.data)
        print("  foto:", que, flush=True)
