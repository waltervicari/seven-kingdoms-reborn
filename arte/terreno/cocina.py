# Hornea texturas en mosaico a partir de geometría real (briznas, piedras, hojas) con Cycles en Blender 4.2.
# Devuelve color, normal, altura y oclusión como arreglos de numpy. Lo usan suelo.py y hojas.py.
# 7k-moderno, GPL-3.0-or-later
import os, struct, sys, tempfile
import bpy
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import *


def leer_exr(ruta):
    """EXR multicapa sin comprimir, 32 bits: {canal: arreglo}."""
    b = open(ruta, "rb").read()
    p, canales = 8, []
    while b[p]:
        q = b.index(b"\0", p); nombre = b[p:q].decode(); p = q + 1
        q = b.index(b"\0", p); p = q + 1
        tam, = struct.unpack_from("<I", b, p); p += 4
        d = b[p:p + tam]; p += tam
        if nombre == "channels":
            c = 0
            while d[c]:
                e = d.index(b"\0", c); canales.append((d[c:e].decode(), struct.unpack_from("<I", d, e + 1)[0])); c = e + 17
        elif nombre == "dataWindow":
            x0, y0, x1, y1 = struct.unpack("<iiii", d); w, h = x1 - x0 + 1, y1 - y0 + 1
    tabla = struct.unpack_from(f"<{h}Q", b, p + 1)
    sal = {n: np.empty((h, w), np.float32) for n, _ in canales}
    for o in tabla:
        y, _ = struct.unpack_from("<iI", b, o); o += 8
        for n, t in canales:
            tipo, ancho = {0: ("<u4", 4), 1: ("<f2", 2), 2: ("<f4", 4)}[t]
            sal[n][y - y0] = np.frombuffer(b, tipo, w, o); o += w * ancho
    return sal


def limpiar():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def malla(nombre, v, caras, col):
    """Malla con color por vértice. caras: arreglo (n, 3) o (n, 4)."""
    m = bpy.data.meshes.new(nombre)
    v, caras = np.asarray(v, np.float32), np.asarray(caras, np.int32)
    k = caras.shape[1]
    m.vertices.add(len(v)); m.vertices.foreach_set("co", v.ravel())
    m.loops.add(caras.size); m.loops.foreach_set("vertex_index", caras.ravel())
    m.polygons.add(len(caras)); m.polygons.foreach_set("loop_start", np.arange(len(caras), dtype=np.int32) * k)
    m.polygons.foreach_set("use_smooth", np.ones(len(caras), bool))
    a = m.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.c_[col, np.ones(len(v))].astype(np.float32).ravel())
    m.update(calc_edges=True)
    o = bpy.data.objects.new(nombre, m)
    bpy.context.collection.objects.link(o)
    m.materials.append(material())
    return o


def material():
    m = bpy.data.materials.get("horno")
    if not m:
        m = bpy.data.materials.new("horno")
        m.use_nodes = True
        n = m.node_tree.nodes; n.clear()
        c = n.new("ShaderNodeVertexColor"); c.layer_name = "Col"
        d = n.new("ShaderNodeBsdfDiffuse"); s = n.new("ShaderNodeOutputMaterial")
        m.node_tree.links.new(c.outputs[0], d.inputs[0]); m.node_tree.links.new(d.outputs[0], s.inputs[0])
    return m


def hornear(res, lado, muestras=24, alcance=.25, alto=None, transparente=False):
    """Cámara ortográfica desde arriba sobre [-lado/2, lado/2]²."""
    e = bpy.context.scene
    e.render.engine = "CYCLES"
    e.cycles.device, e.cycles.samples, e.cycles.use_denoising = "CPU", muestras, False
    e.cycles.use_adaptive_sampling, e.cycles.seed = False, 7
    e.cycles.pixel_filter_type, e.cycles.filter_width = "GAUSSIAN", 1.2
    e.cycles.max_bounces = 0
    e.render.threads_mode, e.render.threads = "FIXED", 4
    e.render.resolution_x, e.render.resolution_y = res, int(res * (alto or lado) / lado)
    e.render.film_transparent = True
    mundo = bpy.data.worlds.new("m"); e.world = mundo
    mundo.light_settings.distance = alcance
    c = bpy.data.cameras.new("c"); c.type, c.ortho_scale, c.clip_end = "ORTHO", max(lado, alto or lado), 50
    o = bpy.data.objects.new("c", c); o.location = (0, 0, 10); e.collection.objects.link(o); e.camera = o
    v = bpy.context.view_layer
    v.use_pass_combined = v.use_pass_diffuse_color = v.use_pass_normal = v.use_pass_position = v.use_pass_ambient_occlusion = True
    f = e.render.image_settings
    f.file_format, f.color_depth, f.exr_codec = "OPEN_EXR_MULTILAYER", "32", "NONE"
    with tempfile.TemporaryDirectory() as t:
        e.render.filepath = t + "/h.exr"
        bpy.ops.render.render(write_still=True)
        c = leer_exr(t + "/h.exr")
    p = lambda pase, comp: np.stack([c[f"{v.name}.{pase}.{k}"] for k in comp], -1).astype(np.float64)
    alfa = c[f"{v.name}.Combined.A"].astype(np.float64)
    return {"color": p("DiffCol", "RGB"), "normal": p("Normal", "XYZ"), "z": p("Position", "Z")[..., 0],
            "ao": p("AO", "R")[..., 0], "alfa": alfa}


# ---------- piezas. Todas devuelven (vértices, caras, colores)
def juntar(piezas):
    v, c, k, n = [], [], [], 0
    for a, b, d in piezas:
        v.append(a); c.append(b + n); k.append(d); n += len(a)
    return np.vstack(v), np.vstack(c), np.vstack(k)


def briznas(r, x, y, z, largo, ancho, rumbo, caida, base, punta, tramos=3):
    """Hojas de pasto arqueadas. caida: 0 parada, 1 acostada."""
    n = len(x)
    t = np.linspace(0, 1, tramos + 1)
    dx, dy = np.cos(rumbo), np.sin(rumbo)
    verts, cols = [], []
    ang = np.pi / 2 - caida[:, None] * np.pi / 2 * (.45 + .75 * t[None, :])
    paso = largo[:, None] / tramos
    h = np.concatenate([np.zeros((n, 1)), np.cumsum(np.cos(ang[:, 1:]) * paso, 1)], 1)
    a = np.concatenate([np.zeros((n, 1)), np.cumsum(np.sin(ang[:, 1:]) * paso, 1)], 1)
    for i, u in enumerate(t):
        w = ancho * (1 - u ** 2.2) * .5 + ancho * .04
        for s in (-1, 1):
            verts.append(np.stack([x + dx * h[:, i] - dy * w * s, y + dy * h[:, i] + dx * w * s, z + a[:, i] + w * .25 * (s > 0)], -1))
            cols.append(mezclar(base, punta, u))
    v = np.stack(verts, 1).reshape(-1, 3); k = np.stack(cols, 1).reshape(-1, 3)
    q = np.array([[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(tramos)])
    c = (q[None] + (np.arange(n) * 2 * (tramos + 1))[:, None, None]).reshape(-1, 4)
    return v, c, k


def ico(sub):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1)
    o = bpy.context.object
    v = np.array([p.co for p in o.data.vertices]); c = np.array([p.vertices for p in o.data.polygons])
    bpy.data.objects.remove(o, do_unlink=True)
    return v, c


def guijarros(r, x, y, z, radio, col, sub=2, chato=(.45, .8), rugoso=.22, cortes=5, filo=(.55, .95), estira=1.):
    """Piedritas redondeadas, cada una distinta. Triángulos repetidos como cuadriláteros para poder juntar."""
    v0, c0 = ico(sub)
    n, m = len(x), len(v0)
    esc = np.stack([r.uniform(.75, 1.25, n) * estira, r.uniform(.7, 1.1, n), r.uniform(*chato, n)], -1) * radio[:, None]
    def dirs():
        d = r.normal(size=(n, 3)); return d / np.linalg.norm(d, axis=1, keepdims=True)
    v = np.repeat(v0[None], n, 0)
    for _ in range(cortes):                               # cortes planos: les sacan lo de pelotita
        d = dirs(); lim = r.uniform(*filo, n)
        s = np.einsum("nmk,nk->nm", v, d) - lim[:, None]
        v -= np.maximum(s, 0)[..., None] * d[:, None] * .85
    d = dirs(); v += (np.sin(np.einsum("nmk,nk->nm", v, d) * 4 + r.uniform(0, 6, n)[:, None]) * rugoso * .3)[..., None] * v
    v *= esc[:, None]
    a = r.uniform(0, 2 * np.pi, n) if estira == 1 else r.normal(size=(n,)) * .22; ca, sa = np.cos(a)[:, None], np.sin(a)[:, None]
    v = np.stack([v[..., 0] * ca - v[..., 1] * sa + x[:, None], v[..., 0] * sa + v[..., 1] * ca + y[:, None], v[..., 2] + z[:, None]], -1)
    k = np.repeat(col[:, None], m, 1) * r.uniform(.92, 1.08, (n, m, 1))
    c = (c0[None] + (np.arange(n) * m)[:, None, None]).reshape(-1, 3)
    return v.reshape(-1, 3), np.c_[c, c[:, 2]], k.reshape(-1, 3)


def piso(altura, col, lado, res=512):
    """Terreno base desde una altura en mosaico; se extiende un margen a cada lado."""
    n = altura.shape[0]; p = n // res; m = res // 16
    i = np.arange(-m, res + m + 1)
    a, c = altura[::p, ::p][np.ix_(i % res, i % res)], col[::p, ::p][np.ix_(i % res, i % res)]
    e = (i / res - .5) * lado
    X, Y = np.meshgrid(e, -e)
    k = len(i); g = np.arange(k * k).reshape(k, k)
    q = np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 4)
    return np.stack([X, Y, a], -1).reshape(-1, 3), q, c.reshape(-1, 3)


def enmosaicar(r, n, lado, margen):
    """Puntos al azar y sus copias del otro lado del borde. Devuelve x, y e índice del original."""
    x, y, i = r.uniform(-lado / 2, lado / 2, n), r.uniform(-lado / 2, lado / 2, n), np.arange(n)
    X, Y, I = [x], [y], [i]
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            if dx or dy:
                a, b = x + dx * lado, y + dy * lado
                m = (np.abs(a) < lado / 2 + margen) & (np.abs(b) < lado / 2 + margen)
                X.append(a[m]); Y.append(b[m]); I.append(i[m])
    return np.concatenate(X), np.concatenate(Y), np.concatenate(I)
