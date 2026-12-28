"""Arma las cabezas de una etnia, cubiertas, para mirarlas en Godot con la luz de la partida.

    arte/personas/blender.sh arte/personas/mirar.py normanda china      # deja .sk/caras/ETNIA.glb, una cabeza por persona
    ./sk godot revision_caras --nombre x --tamano 1500x1000 -- --etnias=normanda --vistas=frente,tres,arriba

Sólo la cabeza, el cuello y una cubierta lisa sobre los hombros: el cuerpo se borra de la malla y de la textura antes de guardar nada.
7k-moderno. GPL-3.0-or-later.
"""
import pathlib
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bpy
import numpy as np

import base
import cara

SALE = base.RAIZ / ".sk/caras"


def busto(c, x=0.0):
    """La cabeza vestida, en un nudo con el nombre de la persona. El origen queda entre los ojos."""
    raiz = bpy.data.objects.new(c.q["nombre"], None)
    bpy.context.scene.collection.objects.link(raiz)
    color, normal = c.piel()
    rugosa = c.rugosidad()
    # la piel: sólo de la clavícula para arriba
    z0, y0, x0 = c.p0[:, 2], c.p0[:, 1], np.abs(c.p0[:, 0])
    cuello = z0 - .35 * (y0 + .06)                        # el borde de la cubierta baja adelante
    caras = [(f, u) for f, u in zip(c.caras, c.cuv) if cuello[list(f)].max() > 1.375 and x0[list(f)].max() < .12]
    usados = sorted({i for f, _ in caras for i in f})
    lugar = {i: k for k, i in enumerate(usados)}
    # las esquinas comparten vértice, así la normal es continua
    o = cara.objeto("piel", c.p[usados] - c.ojo, [[lugar[i] for i in f] for f, _ in caras], np.concatenate([u for _, u in caras]),
                    cara.material("piel", cara.imagen("piel_" + c.q["nombre"], color), cara.imagen("normal_" + c.q["nombre"], normal, False), .55, rugosa=cara.imagen("rugosa_" + c.q["nombre"], rugosa, False)),
                    c.n[usados])
    piezas = [o]
    # la cubierta: los hombros, inflados un centímetro y medio, y nada más
    tela = [f for f in c.caras if cuello[list(f)].min() < 1.408 and z0[list(f)].max() > 1.20 and x0[list(f)].min() < .27]
    us = sorted({i for f in tela for i in f})
    lu = {i: k for k, i in enumerate(us)}
    v = c.p[us] + c.n[us] * (.002 + .014 * np.clip((1.415 - cuello[us]) / .035, 0, 1))[:, None]
    v[:, 0], v[:, 2] = np.clip(v[:, 0], -.27, .27), np.maximum(v[:, 2], 1.21 * c.ojo[2] / 1.545)      # cortada derecha, no en dientes
    piezas.append(cara.objeto("tela", v - c.ojo, [[lu[i] for i in f] for f in tela], None, cara.material("tela", (.15, .13, .105), aspero=.95)))
    livianos = c.pelo("juego")
    for i, p in enumerate(livianos):
        p.name = f"liviano{i}_{p.name}"
    for p in [c.ojos(), *c.pelo(), *livianos]:
        bpy.context.view_layer.update()
        p.data.transform(p.matrix_world)
        p.data.transform(__import__("mathutils").Matrix.Translation([-float(k) for k in c.ojo]))
        p.parent = None
        p.matrix_world.identity()
        piezas.append(p)
    for p in piezas:
        for m in list(p.modifiers):
            p.modifiers.remove(m)
        p.name = p.name.split(".")[0]
        p.parent = raiz
    raiz["ojo"] = float(c.ojo[2])
    raiz["alto"] = float(c.p[c.grupos["body"], 2].max())
    n = lambda k: sum(len(f.vertices) - 2 for p in piezas if p.name.startswith(k) for f in p.data.polygons)
    m = lambda k: sum(len(f.vertices) - 2 for p in piezas if p.name.startswith("liviano") and k in p.name for f in p.data.polygons)
    print("BUSTO", c.q["nombre"], "alto", round(raiz["alto"], 3), "triángulos: piel", n("piel"), "ojos", n("ojos"), "pelo", n("pelo"), "adornos", n("adorno"), "| liviano: pelo", m("pelo"), "adornos", m("adorno"),
          "SE PASA DE 1.500" if n("pelo") > 1500 else "", "SE PASA DE 350" if m("pelo") > 350 else "", flush=True)
    bpy.data.objects.remove(c.b)
    raiz.name = c.q["nombre"]
    return raiz


def guardar(nombre, raices):
    SALE.mkdir(parents=True, exist_ok=True)
    for o in list(bpy.data.objects):
        if o not in raices and o.parent not in raices:
            bpy.data.objects.remove(o)
    bpy.ops.export_scene.gltf(filepath=str(SALE / (nombre + ".glb")), export_format="GLB", export_yup=True, export_extras=True, export_image_format="WEBP", export_image_quality=93, export_apply=False)
    print("GUARDADO", SALE / (nombre + ".glb"), flush=True)


def limpio():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    bpy.data.orphans_purge(do_recursive=True)


if __name__ == "__main__":
    for e in sys.argv[sys.argv.index("--") + 1:]:                 # china, o china:1 para una sola (0 joven, 1 adulto, 2 mayor), que sale en china_1.glb
        limpio()
        e, _, k = e.partition(":")
        guardar(e + "_" * bool(k) + k, [busto(cara.Cabeza(q)) for i, q in enumerate(base.leer(e)) if k in ("", str(i))])
