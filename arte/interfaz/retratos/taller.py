"""El taller de los retratos del panel: lo que cualquiera de ellos necesita para esculpirse, tener pelo, cuero o metal, y sacarse la foto con las mismas luces, sin fondo.
El fondo rojo y el filete dorado se los pone marco.py, igual para todos. Cómo se suma otro: LEEME.md.

La arcilla es la de arte/unidades/escultura.py. x para donde mira, y a los costados (la cámara está del lado de -y), z para arriba; la foto mide «alto» de esas medidas.
Usa sólo el procesador y siempre los mismos azares: rehacerlo da la misma foto, salvo un escalón de 255 en algún punto, que pone el quitagrano. BORRADOR=1, chica y con grano. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import os
import pathlib
import sys

import bpy
import numpy as np

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
sys.path.insert(0, str(RAIZ / "arte/unidades"))
import taller_unidad as T  # noqa: E402

T.familia("pelaje")
import escultura as S  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.kdtree import KDTree  # noqa: E402

BORRADOR = bool(os.environ.get("BORRADOR"))
ANCHO, ALTO = 46 * 16, 38 * 16          # la proporción de los íconos de 1997
bpy.ops.wm.read_factory_settings(use_empty=True)
arcilla = S.Arcilla


# ---------- materiales
def _material(nombre):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes["Principled BSDF"]


def _pone(b, **q):
    for k, v in q.items():
        b.inputs[k.replace("_", " ")].default_value = v


def _relieve(m, b, textura, hondo, escala=1.0):
    n, l = m.node_tree.nodes, m.node_tree.links
    r = n.new("ShaderNodeBump")
    r.inputs["Distance"].default_value = hondo
    l.new(textura.outputs[0], r.inputs["Height"])
    l.new(r.outputs[0], b.inputs["Normal"])


def _coordenadas(m, textura):
    c = m.node_tree.nodes.new("ShaderNodeTexCoord")
    m.node_tree.links.new(c.outputs["Object"], textura.inputs["Vector"])


def piel(nombre):
    """El color sale de la malla (atributo «tinta»)."""
    m, n, l, b = _material(nombre)
    a = n.new("ShaderNodeAttribute")
    a.attribute_name = "tinta"
    l.new(a.outputs["Color"], b.inputs["Base Color"])
    _pone(b, Roughness=.55, Subsurface_Weight=.12, Subsurface_Scale=.01)
    t = n.new("ShaderNodeTexNoise")
    _pone(t, Scale=190.0, Detail=5.0)
    _coordenadas(m, t)
    _relieve(m, b, t, .0022)
    return m


def liso(nombre, color):
    """De un color, para mirar la forma sola."""
    m, n, l, b = _material(nombre)
    _pone(b, Base_Color=(*color, 1), Roughness=.75)
    return m


def cuero(nombre, color):
    m, n, l, b = _material(nombre)
    _pone(b, Base_Color=(*color, 1), Roughness=.38, Coat_Weight=.25, Coat_Roughness=.3)
    t = n.new("ShaderNodeTexNoise")
    _pone(t, Scale=120.0, Detail=6.0)
    _coordenadas(m, t)
    _relieve(m, b, t, .0015)
    return m


def metal(nombre, color, aspero):
    m, n, l, b = _material(nombre)
    _pone(b, Base_Color=(*color, 1), Roughness=aspero, Metallic=1.0)
    return m


def tela(nombre, color, hilos):
    m, n, l, b = _material(nombre)
    _pone(b, Roughness=.9, Sheen_Weight=.25)
    t = n.new("ShaderNodeTexWave")
    t.bands_direction = "DIAGONAL"
    _pone(t, Scale=hilos / 6.0, Distortion=2.5, Detail=3.0)
    _coordenadas(m, t)
    _relieve(m, b, t, .0022)
    r = n.new("ShaderNodeMix")
    r.data_type = "RGBA"
    r.inputs[6].default_value, r.inputs[7].default_value = (*(c * .62 for c in color), 1), (*color, 1)
    s = n.new("ShaderNodeTexNoise")
    _pone(s, Scale=16.0, Detail=6.0)
    _coordenadas(m, s)
    l.new(s.outputs[0], r.inputs[0])
    l.new(r.outputs[2], b.inputs["Base Color"])
    return m


# ---------- formas
def _suma(nombre, dato, material):
    o = bpy.data.objects.new(nombre, dato)
    bpy.context.scene.collection.objects.link(o)
    dato.materials.append(material)
    return o


def _normales(V, F):
    n = np.zeros_like(V)
    c = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for k in range(3):
        np.add.at(n, F[:, k], c)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def malla(nombre, V, F, material, color=None):
    d = bpy.data.meshes.new(nombre)
    d.from_pydata(V.tolist(), [], np.asarray(F).tolist())
    d.shade_smooth()
    if color:
        a = d.color_attributes.new("tinta", "FLOAT_COLOR", "POINT")
        c = np.clip(color(V, _normales(V, F)), 0, 1)
        a.data.foreach_set("color", np.concatenate([c, np.ones((len(c), 1))], 1).astype(np.float32).ravel())
    return _suma(nombre, d, material)


def hasta_la_piel(a, desde, hacia, aire):
    """Desde adentro de la arcilla y para ese lado, hasta salir y quedar a «aire» de ella."""
    p, d = np.array(desde, float), np.asarray(hacia, float)
    d = d / np.linalg.norm(d, axis=-1, keepdims=True)
    for _ in range(160):
        q = a.mide(p) - aire
        p = p + d * np.where(q < 0, np.clip(-q, .0004, .02), 0)[:, None]
    return p


def apoyar(a, puntos, hacia, aire):
    """Desde afuera, hasta tocar la arcilla."""
    p, d = np.array(puntos, float), np.array(hacia, float) / np.linalg.norm(hacia)
    for _ in range(240):
        q = a.mide(p) - aire
        p = p + d * np.where(q > 0, np.clip(q, .0004, .01), 0)[:, None]
    return p


def _afuera(a, p):
    e = .006
    g = np.stack([a.mide(p + np.eye(3)[k] * e) - a.mide(p - np.eye(3)[k] * e) for k in range(3)], 1)
    return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)


def correa(nombre, puntos, ancho, grueso, material, a, cerrada=False):
    """Una tira de ese ancho, apoyada en la arcilla, con los cantos redondeados."""
    p = np.asarray(puntos, float)
    if cerrada:
        for _ in range(6):                          # sin los escalones de la arcilla
            p = (np.roll(p, 1, 0) + 2 * p + np.roll(p, -1, 0)) / 4
        t = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    else:
        p = S.suave(p, 40)
        t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    n = _afuera(a, p)
    n -= (n * t).sum(1, keepdims=True) * t
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    b = np.cross(t, n)
    borde = [(-.5, -.5), (-.5, .2), (-.42, .5), (-.36, .36), (.36, .36), (.42, .5), (.5, .2), (.5, -.5)]     # con el pespunte hundido entre los cantos
    k, m = len(borde), len(p)
    V = np.concatenate([p + b * (u * ancho) + n * (v * grueso * 2) for u, v in borde]).reshape(k, m, 3).transpose(1, 0, 2).reshape(-1, 3)
    F = []
    for i in range(m if cerrada else m - 1):
        for j in range(k):
            q = [i * k + j, i * k + (j + 1) % k, (i + 1) % m * k + (j + 1) % k, (i + 1) % m * k + j]
            F += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
    return malla(nombre, V, np.array(F), material)


def soga(nombre, puntos, r, material, cerrada=False):
    """Tres cabos retorcidos."""
    p = np.asarray(puntos, float)
    if cerrada:
        p = np.concatenate([p, p[:1]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    m = max(int(s[-1] / (r * .55)), 8)
    u = np.linspace(0, s[-1], m)
    p = np.stack([np.interp(u, s, p[:, k]) for k in range(3)], 1)
    t = np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    a = np.cross(t, (.31, .22, .92))
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    b = np.cross(t, a)
    d = bpy.data.curves.new(nombre, "CURVE")
    d.dimensions, d.bevel_depth, d.bevel_resolution = "3D", r * .56, 2
    for k in range(3):
        g = u / (r * 1.7) + k * 2 * math.pi / 3
        q = p + r * .50 * (np.cos(g)[:, None] * a + np.sin(g)[:, None] * b)
        c = d.splines.new("POLY")
        c.points.add(m - 1)
        c.points.foreach_set("co", np.concatenate([q, np.ones((m, 1))], 1).ravel())
    return _suma(nombre, d, material)


def aro(nombre, c, eje, R, r, material):
    bpy.ops.mesh.primitive_torus_add(location=c, rotation=Vector(eje).to_track_quat("Z", "Y").to_euler(), major_radius=R, minor_radius=r, major_segments=40, minor_segments=14)
    o = bpy.context.object
    o.name = nombre
    o.data.shade_smooth()
    o.data.materials.append(material)
    return o


def ojo(nombre, c, r, mira, iris=(.085, .032, .012)):
    """Pardo muy oscuro, con la pupila acostada de los animales que pastan, y mojado."""
    m, n, l, b = _material(nombre)
    bpy.ops.mesh.primitive_uv_sphere_add(location=c, radius=r, segments=48, ring_count=32, rotation=Vector(mira).to_track_quat("Z", "Y").to_euler())
    o = bpy.context.object
    o.name = nombre
    o.data.shade_smooth()
    o.data.materials.append(m)
    q = np.array([v.co[:] for v in o.data.vertices]) / r
    d = np.hypot(q[:, 0], q[:, 1])
    k = S.paso_suave(.78, .70, d) * (q[:, 2] > 0)
    color = S.mezcla((.16, .10, .075), iris, k)
    color = S.mezcla(color, (.004, .003, .003), k * S.paso_suave(.42, .30, np.hypot(q[:, 0], q[:, 1] * 1.6)))
    a = o.data.color_attributes.new("tinta", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.concatenate([color, np.ones((len(color), 1))], 1).astype(np.float32).ravel())
    t = n.new("ShaderNodeAttribute")
    t.attribute_name = "tinta"
    l.new(t.outputs["Color"], b.inputs["Base Color"])
    _pone(b, Roughness=.12, Coat_Weight=1.0, Coat_Roughness=.02)
    return o


# ---------- pelo
def _hebras(nombre, P, color, r):
    """P: (hebras, puntos, 3)."""
    n, k = P.shape[:2]
    d = bpy.data.hair_curves.new(nombre)
    d.add_curves([k] * n)
    d.position_data.foreach_set("vector", P.astype(np.float32).ravel())
    a = d.attributes.new("radius", "FLOAT", "POINT")
    fino = np.linspace(1, 0, k) ** .6
    a.data.foreach_set("value", (np.repeat(r, k).reshape(n, k) * (.12 + .88 * fino)).astype(np.float32).ravel())
    a = d.attributes.new("tono", "FLOAT_COLOR", "CURVE")
    a.data.foreach_set("color", np.concatenate([np.clip(color, 0, 1), np.ones((n, 1))], 1).astype(np.float32).ravel())
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    t, l = m.node_tree.nodes, m.node_tree.links
    h = t.new("ShaderNodeBsdfHairPrincipled")
    h.parametrization = "COLOR"
    _pone(h, Roughness=.55, Radial_Roughness=.75, Random_Roughness=.2)
    c = t.new("ShaderNodeAttribute")
    c.attribute_name = "tono"
    l.new(c.outputs["Color"], h.inputs["Color"])
    l.new(h.outputs[0], t["Material Output"].inputs["Surface"])
    return _suma(nombre, d, m)


def pelo(nombre, V, F, como, cuantos, r, puntos=7, mechones=9000, junto=.045):
    """Hebras repartidas parejo. como(P, N, azar) -> hacia dónde caen, largo, cuánto se paran, color (lineal), cuánto se enrulan y cuánto se juntan en mechones (0 a 1);
    y, si se quiere, uno más: cuánto se desvía cada mechón de su vecino (1 si no se dice). Donde el pelo es largo, poco: si no, los mechones se cruzan y parece un tejido.
    Cada mechón tiene su guía, su largo, su tono y su rulo, al azar: con ondas de ruido parejo, el pelo salía peinado como una alfombra."""
    z = np.random.RandomState(11)
    if BORRADOR:
        cuantos, r = cuantos // 3, r * 1.7
    a, b, c = (V[F[:, k]] for k in range(3))
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    i = np.searchsorted(np.cumsum(area) / area.sum(), z.uniform(size=cuantos)).clip(0, len(F) - 1)
    u, v = z.uniform(size=(2, cuantos))
    da = u + v > 1
    u, v = np.where(da, 1 - u, u)[:, None], np.where(da, 1 - v, v)[:, None]
    P = a[i] * (1 - u - v) + b[i] * u + c[i] * v
    q = _normales(V, F)
    N = q[F[i, 0]] * (1 - u - v) + q[F[i, 1]] * u + q[F[i, 2]] * v
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    cae, largo, para, color, rulo, junta, *gira = como(P, N, z)
    gira = gira[0] if gira else 1.0
    guia = z.choice(cuantos, mechones, replace=False)
    arbol = KDTree(mechones)
    for k, g in enumerate(guia):
        arbol.insert(P[g], k)
    arbol.balance()
    de = np.array([arbol.find(p)[1] for p in P])                 # el mechón de cada hebra
    suyo = z.normal(size=(mechones, 4))[de]
    largo = largo * np.clip(1 + .30 * suyo[:, 0] * junta, .35, 1.8)
    color = color * np.clip(1 + .16 * suyo[:, 1] * junta, .55, 1.5)[:, None]
    t = cae - (cae * N).sum(1, keepdims=True) * N
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-6)
    lado = np.cross(N, t)
    tuerce = .34 * S.fractal(P, 4.5, 2, 5) + .10 * suyo[:, 2] * junta + .13 * z.normal(size=cuantos)
    tuerce = tuerce * gira
    t = t + lado * tuerce[:, None]
    t /= np.linalg.norm(t, axis=1, keepdims=True)
    suelta = np.minimum(np.linalg.norm(cae, axis=1), 2)[:, None]
    abajo = cae / np.maximum(np.linalg.norm(cae, axis=1, keepdims=True), 1e-6)
    s = np.linspace(0, 1, puntos)
    fase, vueltas = 3 * suyo[:, 3] + .5 * z.normal(size=cuantos), 6 + 2 * suyo[:, 0]
    H = np.empty((cuantos, puntos, 3))
    for k, w in enumerate(s):
        onda = (np.sin(fase + vueltas * w) - np.sin(fase)) * rulo * .22
        H[:, k] = P - N * .001 + largo[:, None] * (t * w * (1 - .25 * w) + N * para[:, None] * (w - .55 * w * w) * 1.6 + abajo * (.18 * suelta * w * w) + lado * onda[:, None])
    cerca = np.linalg.norm(P - P[guia][de], axis=1)
    fuerza = junta * z.uniform(.5, 1, cuantos) * S.paso_suave(junto, junto * .45, cerca)
    H += (H[guia][de] - H) * (fuerza[:, None] * s[None] ** 1.2 * .85)[..., None]
    return _hebras(nombre, H, color, np.full(cuantos, r) * z.uniform(.7, 1.3, cuantos))


def pestanas(nombre, raiz, hacia, largo, color, cuantas=70):
    z = np.random.RandomState(3)
    p = raiz[z.randint(0, len(raiz), cuantas)] + z.normal(size=(cuantas, 3)) * .0008
    d = np.array(hacia, float) / np.linalg.norm(hacia) + z.normal(size=(cuantas, 3)) * .16
    s = np.linspace(0, 1, 6)[None, :, None]
    H = p[:, None] + largo * z.uniform(.6, 1.1, (cuantas, 1, 1)) * (d[:, None] * s + np.array([0, 0, .55]) * s ** 2)
    return _hebras(nombre, H, np.repeat(np.array(color)[None] * .5, cuantas, 0), np.full(cuantas, .0014))


# ---------- la foto
def _luz(nombre, donde, mira, fuerza, lado, color):
    d = bpy.data.lights.new(nombre, "AREA")
    d.energy, d.size, d.color = fuerza, lado, color
    o = bpy.data.objects.new(nombre, d)
    bpy.context.scene.collection.objects.link(o)
    o.location = donde
    o.rotation_euler = (Vector(mira) - Vector(donde)).to_track_quat("-Z", "Y").to_euler()


def foto(nombre, mira, alto, de_frente=25, de_arriba=4, lejos=6.0, chispa=None):
    """alto = lo que entra de arriba a abajo. de_frente = grados que la cámara se corre del costado hacia la cara. chispa = (punto, normal) del ojo que se ve: ahí brilla una luz chica."""
    e = bpy.context.scene
    a, b = math.radians(de_frente), math.radians(de_arriba)
    adelante = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))      # del modelo a la cámara
    derecha, m = Vector((math.cos(a), math.sin(a), 0)), Vector(mira)
    arriba = adelante.cross(derecha)
    d = bpy.data.cameras.new("camara")
    c = bpy.data.objects.new("camara", d)
    e.collection.objects.link(c)
    e.camera = c
    c.location = m + adelante * lejos
    c.rotation_euler = adelante.to_track_quat("Z", "Y").to_euler()
    d.sensor_fit, d.sensor_height, d.lens = "VERTICAL", 24, 24 * lejos / alto
    en = lambda x, y, z: m + derecha * x + arriba * y + adelante * z
    _luz("sol", en(-.9, 2.1, 2.5), m, 160, .9, (1, .90, .76))              # de arriba y de frente, un poco de atrás de la cabeza, como en los íconos
    _luz("cara", en(2.4, .5, 2.4), m, 34, 1.8, (1, .86, .72))
    _luz("filo", en(1.7, 1.9, -2.2), m, 75, .8, (1, .82, .60))            # el contorno, que lo despega del fondo oscuro
    _luz("filo2", en(-2.3, 1.2, -1.8), m, 40, .9, (1, .55, .40))
    if chispa:
        p, n = Vector(chispa[0]), Vector(chispa[1]).normalized()
        _luz("chispa", p + (n * (2 * n.dot(adelante)) - adelante) * 2.0, p, 5, .30, (1, .95, .88))
    w = bpy.data.worlds.new("cielo")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (.50, .42, .40, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = .32
    e.world = w
    r = e.render
    r.engine, r.film_transparent = "CYCLES", True
    r.resolution_x, r.resolution_y, r.resolution_percentage = ANCHO, ALTO, 100
    q = e.cycles
    q.device, q.seed, q.samples, q.use_denoising = "CPU", 1, 48 if BORRADOR else 512, True
    q.use_adaptive_sampling = False
    e.view_settings.view_transform, e.view_settings.look = "AgX", "AgX - Medium High Contrast"
    r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.color_depth = "PNG", "RGBA", "8"
    r.filepath = str(RAIZ / f".sk/retratos/{nombre}.png")
    bpy.ops.render.render(write_still=True)
    print("LISTA", nombre)
