"""Lo que queda tirado en el mapa: el pergamino de un dios, enrollado de las dos puntas y con su lacre, y el tesoro, dos bolsas de cuero y las monedas que se
volcaron. Las monedas caen de verdad (la física de Blender, con la misma semilla siempre). arte/objetos/tirados.sh lo corre entero.

Deja frente3d/arte/objetos/tirados.glb (una malla «pergamino» y otra «monedas», con la oclusión en el color de los vértices) y .sk/objetos/tirados_*.png, que
a_webp.py convierte. Un casillero es 1 y una persona mide 0,85. En Blender, el sur es -Y. GPL-3.0-or-later. Parte de 7k-moderno."""
import math
import os
import pathlib

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector, noise

RAIZ = pathlib.Path(__file__).resolve().parents[2]
SALIDA, PNG = RAIZ / "frente3d/arte/objetos", RAIZ / ".sk/objetos"
LADO = 1024
RAYOS = 16 if os.environ.get("BORRADOR") else 64
AZAR = np.random.default_rng(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.engine = "CYCLES"
S.cycles.samples = RAYOS
S.render.threads_mode, S.render.threads = "FIXED", int(os.environ.get("HILOS", 8))


# ---------- materiales: de cada uno, su color, lo áspero, el metal y el relieve; se hornean uno por uno

MATERIALES = {}


class Mat:
    def __init__(self, nombre, metal=0.0):
        self.m = bpy.data.materials.new(nombre)
        self.m.use_nodes = True
        self.n, self.l = self.m.node_tree.nodes, self.m.node_tree.links
        self.b = self.n["Principled BSDF"]
        self.sale = self.n["Material Output"]
        self.donde = self.n.new("ShaderNodeTexCoord").outputs["Object"]
        self.metal, self.color, self.rugoso = metal, None, None
        self.blanco = self.n.new("ShaderNodeTexImage")
        MATERIALES[nombre] = self

    def ruido(self, escala, detalle=6, rugoso=.6, tuerce=0.0, estira=(1, 1, 1)):
        p = self.n.new("ShaderNodeMapping")
        p.inputs["Scale"].default_value = estira
        self.l.new(self.donde, p.inputs[0])
        t = self.n.new("ShaderNodeTexNoise")
        for k, v in (("Scale", escala), ("Detail", detalle), ("Roughness", rugoso), ("Distortion", tuerce)):
            t.inputs[k].default_value = v
        self.l.new(p.outputs[0], t.inputs["Vector"])
        return t.outputs["Fac"]

    def tonos(self, de, colores):
        r = self.n.new("ShaderNodeValToRGB")
        e = r.color_ramp.elements
        while len(e) < len(colores):
            e.new(.5)
        for q, (en, c) in zip(e, colores):
            c = c if isinstance(c, tuple) else (c, c, c)
            q.position, q.color = en, (*[((v / 255 + .055) / 1.055) ** 2.4 if v > 10 else v / 255 / 12.92 for v in c], 1)
        self.l.new(de, r.inputs[0])
        return r.outputs[0]

    def cuenta(self, op, a, b):
        q = self.n.new("ShaderNodeMath")
        q.operation = op
        for k, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                q.inputs[k].default_value = v
            else:
                self.l.new(v, q.inputs[k])
        return q.outputs[0]

    def por(self, a, b, cuanto=1.0):
        q = self.n.new("ShaderNodeMix")
        q.data_type, q.blend_type = "RGBA", "MULTIPLY"
        q.inputs["Factor"].default_value = cuanto
        self.l.new(a, q.inputs["A"])
        self.l.new(b, q.inputs["B"])
        return q.outputs["Result"]

    def atributo(self, nombre):
        q = self.n.new("ShaderNodeAttribute")
        q.attribute_name = nombre
        return q.outputs["Fac"]

    def bulto(self, alto, dist):
        q = self.n.new("ShaderNodeBump")
        q.inputs["Distance"].default_value = dist
        self.l.new(alto, q.inputs["Height"])
        self.l.new(q.outputs[0], self.b.inputs["Normal"])


def materiales():
    m = Mat("papel")
    c = m.tonos(m.ruido(7, 8, .62, .4), [(.28, (186, 146, 92)), (.44, (222, 194, 146)), (.60, (240, 221, 182)), (.78, (248, 236, 208))])
    c = m.por(c, m.tonos(m.ruido(60, 5, .7, 0, (.25, 1, 1)), [(.30, (206, 190, 164)), (.55, (255, 255, 255))]), .7)
    m.color = m.por(c, m.tonos(m.atributo("borde"), [(0, (255, 255, 255)), (.55, (226, 196, 148)), (1, (128, 84, 44))]))      # las orillas, tostadas
    m.rugoso = .82
    m.bulto(m.ruido(38, 8, .68), .004)

    m = Mat("lacre")
    m.color = m.tonos(m.ruido(14, 5), [(.30, (120, 6, 8)), (.60, (186, 18, 16)), (.80, (214, 40, 28))])
    m.rugoso = .30
    m.bulto(m.ruido(20, 3), .003)

    m = Mat("cinta")
    c = m.tonos(m.ruido(120, 3, .6, 0, (1, .08, .08)), [(.30, (92, 10, 16)), (.70, (158, 26, 30))])
    m.color = c
    m.rugoso = .55

    m = Mat("cuero")
    c = m.tonos(m.ruido(6, 8, .62, .5), [(.28, (74, 42, 22)), (.48, (122, 76, 40)), (.66, (160, 108, 62)), (.82, (188, 138, 88))])
    m.color = m.por(c, m.tonos(m.atributo("borde"), [(0, (255, 255, 255)), (1, (120, 100, 84))]))
    m.rugoso = .72
    m.bulto(m.ruido(46, 8, .7), .006)

    m = Mat("soga")
    m.color = m.tonos(m.ruido(60, 4), [(.30, (138, 100, 54)), (.70, (208, 170, 108))])
    m.rugoso = .85

    m = Mat("oro", 1.0)
    t = m.n.new("ShaderNodeTexImage")
    t.image = cunio()
    u = m.n.new("ShaderNodeUVMap")
    u.uv_map = "cunio"
    m.l.new(u.outputs[0], t.inputs[0])
    c = m.tonos(m.ruido(30, 6, .6), [(.28, (214, 134, 22)), (.52, (250, 182, 42)), (.76, (255, 208, 80))])
    m.color = m.por(c, m.tonos(t.outputs["Color"], [(0, (120, 66, 14)), (.35, (226, 196, 150)), (.8, (255, 255, 255))]))
    m.rugoso = .30
    m.bulto(t.outputs["Color"], .010)


def cunio():
    """El cuño: el canto alto, una gráfila de puntos y una corona de un lado; del otro, una cruz. Alto = claro."""
    n = 512
    y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1
    a = np.zeros((n, 2 * n), np.float32)
    for cara in (0, 1):
        r, ang = np.hypot(x, y), np.arctan2(y, x)
        h = np.full((n, n), .32)
        h = np.maximum(h, np.clip((r - .86) / .04, 0, 1) * .7 + .3)
        punto = np.hypot((r - .76) / .040, (np.mod(ang * 36 / (2 * np.pi), 1) - .5) / .30)
        h = np.maximum(h, .3 + .6 * np.clip(1.4 - punto, 0, 1))
        if cara == 0:
            borde = np.full_like(x, 9.0)
            pts = [(-.46, -.34), (.46, -.34), (.56, .38), (.24, .02), (0, .50), (-.24, .02), (-.56, .38)]
            dentro = np.zeros_like(x, bool)
            for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
                t = np.clip(((x - x1) * (x2 - x1) + (y - y1) * (y2 - y1)) / ((x2 - x1) ** 2 + (y2 - y1) ** 2), 0, 1)
                borde = np.minimum(borde, np.hypot(x - x1 - t * (x2 - x1), y - y1 - t * (y2 - y1)))
                if y1 != y2:
                    dentro ^= ((y1 > y) != (y2 > y)) & (x < (x2 - x1) * (y - y1) / (y2 - y1) + x1)
            h = np.maximum(h, np.where(dentro, .35 + .6 * np.clip(borde / .07, 0, 1), 0))
        else:
            d = np.minimum(np.maximum(np.abs(x) - (.07 + .16 * np.abs(y)), np.abs(y) - .52), np.maximum(np.abs(y) - (.07 + .16 * np.abs(x)), np.abs(x) - .52))
            h = np.maximum(h, .35 + .6 * np.clip(-d / .06, 0, 1) * (d < 0))
        a[:, cara * n:(cara + 1) * n] = h
    i = bpy.data.images.new("cunio", 2 * n, n, float_buffer=True, is_data=False)
    i.colorspace_settings.name = "Non-Color"
    i.pixels = np.dstack([a, a, a, np.ones_like(a)]).ravel()
    i.pack()
    return i


# ---------- mallas

def objeto(nombre, co, caras, mat, borde=None, liso=True):
    m = bpy.data.meshes.new(nombre)
    m.from_pydata([tuple(map(float, v)) for v in co], [], caras)
    m.update()
    m.polygons.foreach_set("use_smooth", np.full(len(m.polygons), liso))
    m.materials.append(MATERIALES[mat].m)
    a = m.attributes.new("borde", "FLOAT", "POINT")
    a.data.foreach_set("value", np.array(borde if borde is not None else np.zeros(len(co)), np.float32))
    m.uv_layers.new(name="UVMap")
    o = bpy.data.objects.new(nombre, m)
    S.collection.objects.link(o)
    return o


def grilla(f, c, vuelta_c=False, vuelta_f=False):
    """Las caras de una grilla de f filas por c columnas de vértices."""
    r = []
    for i in range(f if vuelta_f else f - 1):
        for k in range(c if vuelta_c else c - 1):
            a, b = i * c + k, i * c + (k + 1) % c
            r.append((a, b, ((i + 1) % f) * c + (k + 1) % c, ((i + 1) % f) * c + k))
    return r


def pergamino():
    """Una hoja enrollada de las dos puntas hasta que los rollos se tocan. El largo va por X."""
    R, paso, vueltas, largo, grueso = .088, .0150, 2.35, .86, .0062
    n = 58
    medio = []
    for k in range(n):                             # desde el centro del rollo izquierdo hasta que apoya
        q = k / (n - 1)
        a = -math.pi / 2 + (1 - q) * vueltas * 2 * math.pi * -1      # termina abajo; viene de adentro
        r = R - paso * (1 - q) * vueltas
        medio.append((-R + r * math.cos(a), R + r * math.sin(a), (1 - q) * vueltas))
    linea = medio + [(-p[0], p[1], p[2]) for p in medio[::-1]]
    P = np.array(linea)
    d = np.gradient(P[:, :2], axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    nor = np.stack([-d[:, 1], d[:, 0]], 1)
    lados = [P[:, :2] + nor * grueso / 2, P[::-1, :2] - nor[::-1] * grueso / 2]
    sec, giro = np.concatenate(lados), np.concatenate([P[:, 2], P[::-1, 2]])
    marcas = [-1, -.975, -.86, -.5, -.12, .12, .5, .86, .975, 1]
    co, borde = [], []
    for t in marcas:
        for k, (y, z) in enumerate(sec):
            izq = -1 if y < 0 else 1
            g = giro[k]
            # la orilla no es pareja: cada vuelta asoma un poco más o un poco menos, y está mordida
            x = t * largo / 2 + (abs(t) ** 6) * math.copysign(1, t) * (.020 * noise.noise(Vector((g * 1.1, izq * 3.1, math.copysign(5, t)))) + .010 * noise.noise(Vector((g * 7, izq * 9.7, t * 3))) - .010 * g * (izq * t > 0))
            ancho = 1 + .07 * t * izq                                # cada rollo, apenas más gordo en una punta
            yy, zz = izq * R + (y - izq * R) * ancho, R + (z - R) * ancho
            yy += .010 * math.sin(t * 2.2 + izq)
            co.append((x, yy, max(zz, .001) + .004 * noise.noise(Vector((x * 5, yy * 9, zz * 9)))))
            borde.append(max(0, (abs(t) - .86) / .14) ** 1.5)
    c = len(sec)
    caras = grilla(len(marcas), c, vuelta_c=True)
    m = c // 2                                     # las dos puntas del rollo, cerradas entre cara y cara de la hoja
    for i, al_reves in ((0, True), (len(marcas) - 1, False)):
        for k in range(m - 1):
            q = (i * c + k, i * c + k + 1, i * c + c - 2 - k, i * c + c - 1 - k)
            caras.append(q[::-1] if al_reves else q)
    hoja = objeto("hoja", co, caras, "papel", borde)
    arreglar(hoja)
    # la cinta, que abraza los dos rollos
    co = []
    vuelta = []
    for k in range(13):
        a = -math.pi / 2 - math.pi * k / 12
        vuelta.append((-R + math.cos(a), R, math.cos(a), math.sin(a)))
    borde_c = [(-R, R, math.cos(-math.pi / 2 - math.pi * k / 10), math.sin(-math.pi / 2 - math.pi * k / 10)) for k in range(11)]
    borde_c += [(0, R, 0, .93)] + [(R, R, math.cos(math.pi / 2 - math.pi * k / 10), math.sin(math.pi / 2 - math.pi * k / 10)) for k in range(11)]
    for r, x in ((R + .001, -.030), (R + .0085, -.027), (R + .0085, .027), (R + .001, .030)):
        for cy, cz, a, b in borde_c:
            co.append((x + .006 * b, cy + a * r, max(cz + b * r, .0005)))
    cinta = objeto("cinta", co, grilla(4, len(borde_c), vuelta_c=True), "cinta")
    arreglar(cinta)
    # el lacre: una gota aplastada, con el sello hundido
    co, n = [(0, 0, .016)], 28
    aros = [(.028, .016), (.046, .017), (.052, .027), (.064, .029), (.078, .021), (.084, .008), (.080, -.012)]
    for r, z in aros:
        for k in range(n):
            a = 2 * math.pi * k / n
            f = 1 + (.10 * noise.noise(Vector((math.cos(a) * 1.7, math.sin(a) * 1.7, 4.2))) + .05 * math.sin(3 * a + 1)) * max(0, (r - .046) / .035)
            co.append((r * f * math.cos(a), r * f * math.sin(a), z))
    caras = [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)] + [tuple(1 + v for v in q) for q in grilla(len(aros), n, vuelta_c=True)]
    lacre = objeto("lacre", [(x, y, z + 2 * R + .010) for x, y, z in co], caras, "lacre")
    arreglar(lacre)
    # una corona alzada adentro del sello
    co, caras = [], []
    pts = [(-.020, -.014), (.020, -.014), (.026, .016), (.011, .002), (0, .022), (-.011, .002), (-.026, .016)]
    for e, z in ((1, 0), (.82, .008)):
        co += [(x * e, y * e, z + 2 * R + .025) for x, y in pts]
    caras = grilla(2, 7, vuelta_c=True) + [(7, 8, 10), (8, 9, 10), (7, 10, 12), (10, 11, 12), (7, 12, 13)]
    corona = objeto("corona", co, caras, "lacre", liso=False)
    arreglar(corona)
    return [hoja, cinta, lacre, corona]


def arreglar(o):
    """Las caras, para afuera."""
    import bmesh
    b = bmesh.new()
    b.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.to_mesh(o.data)
    b.free()


def bolsa(nombre, perfil, pliegues, sem, chata=0.0):
    """Un saco torneado: panza lisa, y la boca fruncida. perfil: (radio, alto, cuánto se frunce)."""
    n = 30
    co, borde = [], []
    for j, (r, z, f) in enumerate(perfil):
        for k in range(n):
            a = 2 * math.pi * k / n
            q = r * (1 + f * math.cos(pliegues * a + sem) + .10 * noise.noise(Vector((math.cos(a) * 1.3 + sem, math.sin(a) * 1.3, z * 7))))
            co.append((q * math.cos(a), q * math.sin(a), z + .010 * noise.noise(Vector((q * 9, a, sem)))))
            borde.append(min(1, f * 2.2))
    caras = grilla(len(perfil), n, vuelta_c=True)
    co.append((0, 0, perfil[0][1]))
    borde.append(1)
    caras += [(len(co) - 1, (k + 1) % n, k) for k in range(n)]
    if perfil[-1][0] < .03:
        co.append((0, 0, perfil[-1][1]))
        borde.append(1)
        u = (len(perfil) - 1) * n
        caras += [(len(co) - 1, u + k, u + (k + 1) % n) for k in range(n)]
    o = objeto(nombre, co, caras, "cuero", borde)
    arreglar(o)
    return o


def aro(nombre, R, r, z, mat, n=22, c=7, onda=.0):
    co = []
    for k in range(n):
        a = 2 * math.pi * k / n
        for j in range(c):
            b = 2 * math.pi * j / c
            q = R + r * math.cos(b)
            co.append((q * math.cos(a), q * math.sin(a), z + r * math.sin(b) + onda * math.sin(3 * a)))
    o = objeto(nombre, co, grilla(n, c, True, True), mat)
    arreglar(o)
    return o


RADIO, GRUESO = .054, .0125


def moneda():
    """Una sola, con las dos caras acuñadas; las demás son copias y comparten su lugar en la textura."""
    n = 16
    co, caras = [], []
    aros = [(1, -.32), (1, .32), (.90, .5), (.90, -.5)]
    for r, z in aros:
        co += [(RADIO * r * math.cos(2 * math.pi * k / n), RADIO * r * math.sin(2 * math.pi * k / n), GRUESO * z) for k in range(n)]
    lado = lambda i, j: [(i * n + k, i * n + (k + 1) % n, j * n + (k + 1) % n, j * n + k) for k in range(n)]
    caras = lado(0, 1) + lado(1, 2) + lado(3, 0) + [tuple(2 * n + k for k in range(n)), tuple(3 * n + k for k in range(n))[::-1]]
    o = objeto("moneda", co, caras, "oro", liso=False)
    u = o.data.uv_layers.new(name="cunio")
    for p in o.data.polygons:
        for i in p.loop_indices:
            x, y, z = o.data.vertices[o.data.loops[i].vertex_index].co / RADIO
            cara = p.normal.z < -.1
            u.data[i].uv = ((x * .5 + .5 + cara) / 2 if abs(p.normal.z) > .1 else .5 * (.5 + .48 * x), y * .5 + .5) if abs(p.normal.z) > .1 else (.004, .5)
    return o


# ---------- las monedas, cayendo

def caer(una, parados, cuantas):
    """Deja caer copias de la moneda sobre el piso y contra las bolsas, y devuelve dónde quedó cada una."""
    v = bpy.context.view_layer
    bpy.ops.rigidbody.world_add()
    w = S.rigidbody_world
    w.substeps_per_frame, w.solver_iterations = 40, 40
    w.time_scale = 1.0
    piso = objeto("piso", [(-3, -3, -.05), (3, -3, -.05), (3, 3, -.05), (-3, 3, -.05), (-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)],
                  [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], "soga")

    def cuerpo(o, tipo, forma):
        v.objects.active = o
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.ops.rigidbody.object_add(type=tipo)
        q = o.rigid_body
        q.collision_shape, q.friction, q.restitution, q.use_margin, q.collision_margin = forma, .75, .05, True, .0008
        q.linear_damping, q.angular_damping = .15, .35

    cuerpo(piso, "PASSIVE", "BOX")
    for o in parados:
        cuerpo(o, "PASSIVE", "MESH")
    todas = []
    for k in range(cuantas):
        o = bpy.data.objects.new(f"m{k}", una.data)
        S.collection.objects.link(o)
        # un chorro que sale de la boca de la bolsa volcada, y algunas que ya habían rodado
        if k < cuantas * .80:
            p = (AZAR.normal(.03, .070), AZAR.normal(-.14, .055), .10 + .022 * k)
        else:
            a = AZAR.uniform(math.pi * 1.05, math.pi * 1.95)
            d = AZAR.uniform(.20, .30)
            p = (.03 + 1.15 * d * math.cos(a), -.10 + d * math.sin(a) * .8, .08)
        o.location, o.rotation_euler = p, Euler(AZAR.uniform(-.7, .7, 3))
        cuerpo(o, "ACTIVE", "CONVEX_HULL")
        todas.append(o)
    w.point_cache.frame_end = 320
    S.frame_end = 320
    for f in range(1, 321):
        S.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    r = [o.evaluated_get(dg).matrix_world.copy() for o in todas]
    for o in todas + [piso]:
        bpy.data.objects.remove(o)
    for o in parados:
        v.objects.active = o
        bpy.ops.rigidbody.object_remove()
    bpy.ops.rigidbody.world_remove()
    S.frame_set(1)
    return r


# ---------- hornear

def horno(objetos):
    """Todas las piezas, separadas entre sí, en un solo dibujo de LADO píxeles."""
    PNG.mkdir(parents=True, exist_ok=True)
    guardadas = [o.matrix_world.copy() for o in objetos]
    for k, o in enumerate(objetos):
        o.matrix_world = Matrix.Translation((k * 3.0, 0, 0)) @ Matrix.Scale({"moneda": 2.6, "lacre": 1.7, "corona": 1.7}.get(o.name, 1), 4)
        o.data.uv_layers.active = o.data.uv_layers["UVMap"]
        o.data.uv_layers["UVMap"].active_render = True
        o.select_set(True)
    v = bpy.context.view_layer
    v.objects.active = objetos[0]
    v.update()
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.004, area_weight=.2, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(rotate=True, margin=.006, margin_method="FRACTION")
    bpy.ops.object.mode_set(mode="OBJECT")
    S.render.bake.margin = 8
    S.render.bake.use_clear = True
    r = {}
    for que in ("color", "rugoso", "metal", "normal"):
        i = bpy.data.images.new(que, LADO, LADO, float_buffer=que != "color")
        i.colorspace_settings.name = "sRGB" if que == "color" else "Non-Color"
        for m in MATERIALES.values():
            m.blanco.image = i
            m.n.active = m.blanco
            m.blanco.select = True
            if que == "normal":
                m.l.new(m.b.outputs[0], m.sale.inputs[0])
                continue
            e = m.n.new("ShaderNodeEmission")
            if que == "color":
                m.l.new(m.color, e.inputs[0])
            else:
                g = m.rugoso if que == "rugoso" else m.metal
                e.inputs[0].default_value = (g, g, g, 1)
            m.l.new(e.outputs[0], m.sale.inputs[0])
        S.cycles.samples = 16
        bpy.ops.object.bake(type="NORMAL" if que == "normal" else "EMIT")
        r[que] = np.array(i.pixels[:], np.float32).reshape(LADO, LADO, 4)
    for m in MATERIALES.values():
        m.l.new(m.b.outputs[0], m.sale.inputs[0])
    junto = r["color"].copy()
    junto[..., :3] = np.dstack([np.ones((LADO, LADO)), r["rugoso"][..., 0], r["metal"][..., 0]])
    for nombre, a in (("color", r["color"]), ("normal", r["normal"]), ("orm", junto)):
        a[..., 3] = 1
        i = bpy.data.images.new(f"t_{nombre}", LADO, LADO)
        i.colorspace_settings.name = "Non-Color"
        i.pixels = a.ravel()
        i.filepath_raw, i.file_format = str(PNG / f"tirados_{nombre}.png"), "PNG"
        i.save()
    for o, w in zip(objetos, guardadas):
        o.matrix_world = w
    bpy.ops.object.select_all(action="DESELECT")


def juntar(nombre, piezas):
    """piezas: [(objeto, matriz)]. Una sola malla, con un solo material y la oclusión en el color de los vértices."""
    hechas = []
    for o, w in piezas:
        q = bpy.data.objects.new("pieza", o.data.copy())
        q.data.transform(w)
        S.collection.objects.link(q)
        hechas.append(q)
    bpy.ops.object.select_all(action="DESELECT")
    for q in hechas:
        q.select_set(True)
    bpy.context.view_layer.objects.active = hechas[0]
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = o.data.name = nombre
    for u in [u.name for u in o.data.uv_layers if u.name != "UVMap"]:
        o.data.uv_layers.remove(o.data.uv_layers[u])
    piso = objeto("piso", [(-3, -3, -.002), (3, -3, -.002), (3, 3, -.002), (-3, 3, -.002)], [(0, 1, 2, 3)], "soga")
    c = o.data.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    o.data.color_attributes.active_color = c
    S.world = S.world or bpy.data.worlds.new("m")
    S.world.light_settings.distance = .22
    S.cycles.samples = RAYOS * 4
    for q in S.objects:                            # las piezas sueltas y el otro modelo, que siguen en el medio, no tapan
        q.hide_render = q not in (o, piso)
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.bake(type="AO", target="VERTEX_COLORS")
    bpy.data.objects.remove(piso)
    a = np.zeros(len(c.data) * 4, np.float32)
    c.data.foreach_get("color", a)
    print(f"{nombre}: {sum(len(p.vertices) - 2 for p in o.data.polygons)} triángulos, mide {[round(v, 2) for v in o.dimensions]}, oclusión media {a.reshape(-1, 4)[:, 0].mean():.2f}", flush=True)
    m = bpy.data.materials.get("tirados") or bpy.data.materials.new("tirados")
    o.data.materials.clear()
    o.data.materials.append(m)
    for p in o.data.polygons:
        p.material_index = 0
    return o


materiales()
P = pergamino()
una = moneda()
parada = bolsa("parada", [(.075, .0, 0), (.125, .012, 0), (.158, .055, .01), (.164, .105, .02), (.146, .155, .03), (.108, .196, .06), (.062, .222, .11), (.040, .236, .13), (.050, .252, .16), (.076, .276, .20),
                          (.088, .290, .22), (.074, .284, .20), (.040, .252, .10), (.020, .240, .0)], 7, 1.0)
soga = aro("soga", .046, .0115, .235, "soga", onda=.003)
volcada = bolsa("volcada", [(.070, .0, 0), (.118, .012, 0), (.146, .055, .01), (.148, .110, .02), (.128, .165, .03), (.098, .205, .06), (.082, .232, .10), (.092, .256, .13), (.104, .272, .15),
                            (.094, .268, .14), (.074, .232, .09), (.086, .200, .05), (.105, .150, .02), (.070, .080, .0), (.020, .070, 0)], 6, 4.0)
atras = Matrix.Translation((-.13, .13, 0)) @ Matrix.Rotation(.4, 4, "Z")
echada = Matrix.Translation((.15, .15, .128)) @ Matrix.Rotation(-.42, 4, "Z") @ Matrix.Rotation(math.radians(99), 4, "X") @ Matrix.Translation((0, 0, -.10)) @ Matrix.Diagonal((1.06, .90, 1, 1))
parada.matrix_world, soga.matrix_world, volcada.matrix_world = atras, atras, echada
bpy.context.view_layer.update()
donde = caer(una, [parada, volcada], 62)
donde = [w for w in donde if abs(w.translation.x) < .46 and -.46 < w.translation.y < .40 and w.translation.z < .40]
print(len(donde), "monedas quedaron")
# el tesoro llena la boca de la que sigue parada: un puñado a mano, sobre un fondo que no se ve
arriba = [atras @ Matrix.Translation((.030 * math.cos(a), .030 * math.sin(a), .258 + .006 * k)) @ Euler((.5 * math.sin(a), -.5 * math.cos(a), a)).to_matrix().to_4x4() for k, a in enumerate((.3, 2.3, 4.4))]
horno(P + [una, parada, soga, volcada])
# el juego los gira 0,5: el pergamino queda, como en el 2D, de arriba a la izquierda a abajo a la derecha
en_diagonal = Matrix.Rotation(-.5 - math.radians(38), 4, "Z")
derechas = Matrix.Rotation(-.5, 4, "Z")
A = juntar("pergamino", [(o, en_diagonal) for o in P])
B = juntar("monedas", [(parada, derechas @ atras), (soga, derechas @ atras), (volcada, derechas @ echada)] + [(una, derechas @ w) for w in donde + arriba])
bpy.ops.object.select_all(action="DESELECT")
for o in (A, B):
    o.select_set(True)
SALIDA.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=str(SALIDA / "tirados.glb"), export_format="GLB", use_selection=True, export_yup=True, export_normals=True, export_tangents=False,
                          export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_materials="EXPORT", export_image_format="NONE", export_animations=False)
# una foto de prueba
if os.environ.get("FOTO"):
    m = bpy.data.materials["tirados"]
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    for que, a in (("color", "Base Color"), ("orm", None), ("normal", "Normal")):
        t = n.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(str(PNG / f"tirados_{que}.png"))
        if que != "color":
            t.image.colorspace_settings.name = "Non-Color"
        if que == "orm":
            s = n.new("ShaderNodeSeparateColor")
            l.new(t.outputs[0], s.inputs[0])
            l.new(s.outputs[1], n["Principled BSDF"].inputs["Roughness"])
            l.new(s.outputs[2], n["Principled BSDF"].inputs["Metallic"])
        elif que == "normal":
            s = n.new("ShaderNodeNormalMap")
            l.new(t.outputs[0], s.inputs["Color"])
            l.new(s.outputs[0], n["Principled BSDF"].inputs["Normal"])
        else:
            l.new(t.outputs[0], n["Principled BSDF"].inputs[a])
    for o in list(S.objects):
        o.hide_render = o not in (A, B)
    objeto("pasto", [(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [(0, 1, 2, 3)], "soga")
    A.location.x, B.location.x = -.55, .55
    A.rotation_euler.z = B.rotation_euler.z = .5
    S.world.use_nodes = True
    S.world.node_tree.nodes["Background"].inputs[0].default_value = (.5, .6, .8, 1)
    q = bpy.data.lights.new("sol", "SUN")
    q.energy, q.angle = 4, .02
    q = bpy.data.objects.new("sol", q)
    q.rotation_euler = Vector((-.8, -.5, 1.3)).to_track_quat("Z", "Y").to_euler()
    S.collection.objects.link(q)
    c = bpy.data.cameras.new("c")
    c.lens = 80
    c = bpy.data.objects.new("c", c)
    c.location = (0, -3.2, 3.9)
    c.rotation_euler = (Vector((0, -.02, .08)) - c.location).to_track_quat("-Z", "Y").to_euler()
    S.collection.objects.link(c)
    S.camera = c
    S.cycles.samples = 64
    S.render.resolution_x, S.render.resolution_y = 1600, 800
    S.render.filepath = str(PNG / "foto.png")
    bpy.ops.render.render(write_still=True)
print("LISTO")
