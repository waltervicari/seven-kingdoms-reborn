"""Un dibujo en gris de un atuendo, para probar formas sin pintarlo ni armarlo: medio minuto. Nunca el cuerpo: sólo la ropa, la cabeza y las manos.

    arte/personas/blender.sh arte/personas/ropa/mirar.py normanda soldado /ruta/absoluta.png [--giros=20,200] [--inclina=12] [--persona=zulu:0]

--persona: sobre otro cuerpo, para ver si el molde le queda. Cómo se ve de verdad se juzga en el juego: ./sk godot revision_gente. 7k-moderno. GPL-3.0-or-later."""
import math
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(pathlib.Path(__file__).resolve().parents[1])]

import bpy
import numpy as np


def _ob(nombre, V, T, color, rug=.9, liso=True):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(np.asarray(V).tolist(), [], np.asarray(T).tolist())
    if liso:
        me.shade_smooth()
    ma = bpy.data.materials.new(nombre)
    ma.use_nodes = True
    b = ma.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (*color, 1), rug
    me.materials.append(ma)
    o = bpy.data.objects.new(nombre, me)
    bpy.context.scene.collection.objects.link(o)
    return o


COLORES = [(.42, .33, .22), (.10, .16, .42), (.35, .35, .37), (.55, .48, .36), (.18, .10, .05), (.35, .08, .06), (.2, .3, .15)]


def dibujar(ruta, cuerpo, mallas, giros=(20, 200), inclina=12, ancho=620, alto=900, muestras=24, mira=None, zoom=1.0):
    """mallas: lista de (V, T)."""
    esc = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    n = len(giros)
    gr = []
    c = cuerpo
    t = c.tri("cabeza", "cuello", "mano")
    partes = [(c.V, t, (.62, .42, .32))] + [(V, T, COLORES[i % len(COLORES)]) for i, (V, T) in enumerate(mallas)]
    for i, g in enumerate(giros):
        e = bpy.data.objects.new("e", None)
        esc.collection.objects.link(e)
        e.rotation_euler = (0, 0, math.radians(g))
        e.location = ((i - (n - 1) / 2) * 1.25, 0, 0)
        for V, T, col in partes:
            _ob("p", V, T, col).parent = e
        gr.append(e)
    esc.render.engine, esc.cycles.device, esc.cycles.samples, esc.cycles.use_denoising = "CYCLES", "CPU", muestras, True
    esc.cycles.seed = 1
    esc.render.resolution_x, esc.render.resolution_y = ancho * n, alto
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    esc.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = max(1.25 * n, 1.95 * ancho * n / alto) / zoom
    z = c.alto * .5 if mira is None else mira
    a = math.radians(inclina)
    cam.location = (0, -6 * math.cos(a), z + 6 * math.sin(a))
    cam.rotation_euler = (math.radians(90) - a, 0, 0)
    esc.camera = cam
    sol = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN"))
    esc.collection.objects.link(sol)
    sol.data.energy, sol.data.angle, sol.rotation_euler = 3.4, .06, (math.radians(48), 0, math.radians(-40))
    w = bpy.data.worlds.new("w")
    esc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.6, .66, .75, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = .55
    esc.view_settings.view_transform = "AgX"
    esc.render.filepath = str(ruta)
    bpy.ops.render.render(write_still=True)


def main():
    import base
    import cuerpo as C
    import entrega
    import medidas
    a = sys.argv[sys.argv.index("--") + 1:]
    o = dict(q[2:].split("=", 1) for q in a if q.startswith("--"))
    etnia, aspecto, salida = [q for q in a if not q.startswith("--")]
    mod = base.modulo(f"ropa/{etnia}.py")
    v = mod.ASPECTOS[aspecto]
    de, n = o.get("persona", f"{etnia if etnia != 'muestrario' else 'normanda'}:{v.get('persona', 0)}").split(":")
    c = C.hacer(base.leer(de)[int(n)])
    mallas = []

    def juntar(prendas, c, *_, **__):
        for p in prendas:
            q = entrega.con_canto(p)
            mallas.append((q["V"], q["inv"][q["tri"]]))
            print("PERSONAS", p.nombre, len(p.st), "puntos")
        return []
    mod.entregar_todo = juntar
    v["prendas"](c)
    dibujar(salida, medidas.de(c), mallas, tuple(float(x) for x in o.get("giros", "20,200").split(",")), float(o.get("inclina", 12)))


if __name__ == "__main__":
    main()
