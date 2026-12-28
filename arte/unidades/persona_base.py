"""La persona de MakeHuman de una ficha, subdividida, en un .npz: lo que encarnado.Carne lee. Corre en arte/personas/blender.sh persona_base.py FICHA.json SALIDA.npz.
GPL-3.0-or-later. Parte de 7k-moderno."""
import json
import pathlib
import sys

import bpy
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "personas"))
import base  # noqa: E402

ficha, sale = sys.argv[-2:]
b = base.persona(json.loads(ficha), piel=None)
rig = base.HumanService.add_builtin_rig(b, "game_engine")
for m in b.modifiers:
    m.show_viewport = False
P = np.array([v.co[:] for v in b.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices])
g = [x.name for x in b.vertex_groups]
G = np.zeros((len(P), len(g)))
for v in b.data.vertices:
    for x in v.groups:
        G[v.index, x.group] = x.weight
huesos = [x.name for x in rig.data.bones]
ojos = [np.append(P[G[:, g.index(f"joint-{l}-eye")] > 0].mean(0), np.ptp(P[G[:, g.index(f"helper-{l}-eye")] > 0][:, 0]) / 2) for l in "lr"]
cuerpo = G[:, g.index("body")] > 0
uv = np.zeros(len(b.data.loops) * 2)
b.data.uv_layers[0].data.foreach_get("uv", uv)
uv = uv.reshape(-1, 2)
caras = [f for f in b.data.polygons if all(cuerpo[i] for i in f.vertices)]
us = np.nonzero(cuerpo)[0]
nuevo = np.full(len(P), -1)
nuevo[us] = np.arange(len(us))
me = bpy.data.meshes.new("carne")
me.from_pydata(P[us].tolist(), [], [[int(nuevo[i]) for i in f.vertices] for f in caras])
me.uv_layers.new(name="uv").data.foreach_set("uv", np.concatenate([uv[f.loop_start:f.loop_start + f.loop_total] for f in caras]).ravel())
ob = bpy.data.objects.new("carne", me)
bpy.context.collection.objects.link(ob)
guarda = huesos + ["lips", "ears", "fingernails", "nipple", "scalp"]
for h in guarda:
    q = ob.vertex_groups.new(name=h)
    col = G[us, g.index(h)] if h in g else np.zeros(len(us))
    for i in np.nonzero(col > 0)[0]:
        q.add([int(i)], float(col[i]), "REPLACE")
ob.modifiers.new("s", "SUBSURF").levels = 1
dg = bpy.context.evaluated_depsgraph_get()
m = ob.evaluated_get(dg).to_mesh(preserve_all_data_layers=True, depsgraph=dg)
m.calc_loop_triangles()
uv = np.zeros(len(m.loops) * 2)
m.uv_layers[0].data.foreach_get("uv", uv)
W = np.zeros((len(m.vertices), len(guarda)))
for v in m.vertices:
    for x in v.groups:
        W[v.index, x.group] = x.weight
n = len(huesos)
np.savez(sale, V=np.array([v.co[:] for v in m.vertices]), T=np.array([t.vertices[:] for t in m.loop_triangles], int), UV=uv.reshape(-1, 2)[np.array([t.loops[:] for t in m.loop_triangles], int)],
         W=W[:, :n] / np.maximum(W[:, :n].sum(1, keepdims=True), 1e-9), marcas=W[:, n:], huesos=np.array(huesos), padres=np.array([x.parent.name if x.parent else "" for x in rig.data.bones]),
         cabezas=np.array([x.head_local[:] for x in rig.data.bones]), ojo_l=ojos[0], ojo_r=ojos[1])
