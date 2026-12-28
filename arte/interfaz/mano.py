"""La mano de la reputación: el pulgar para arriba, y para abajo cuando en el último año bajó (REPU_UP y REPU_DW en el 2D). Es una mano de verdad: la de
MakeHuman (CC0), con los dedos cerrados por sus huesos, cortada en la muñeca, con un brazal de bronce, y alumbrada con las luces del
taller. arte/personas/blender.sh arte/interfaz/mano.py [marmol] [piel] [bronce]... Sale en .sk/interfaz. GPL-3.0-or-later. Parte de 7k-moderno."""
import math
import os
import pathlib
import sys

AQUI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI.parent / "personas"), str(AQUI.parent / "menus")]
import bpy                                        # noqa: E402
import numpy as np                                # noqa: E402
from mathutils import Matrix, Vector              # noqa: E402

import base                                       # noqa: E402
import taller                                     # noqa: E402

taller.SALIDA = AQUI.parents[1] / ".sk/interfaz"
quiero = sys.argv[sys.argv.index("--") + 1:] or ["marmol"]
LADO = 448                                        # píxeles; en la barra ocupa hasta 90, en 4K

# de cada dedo, cuánto dobla cada falange (grados), y cuánto se abre hacia el índice
CIERRA = {2: (62, 92, 50), 3: (66, 92, 52), 4: (69, 91, 52), 5: (73, 90, 48)}
# hacia dónde apunta cada falange del pulgar: (al pulgar, a los dedos, a la palma)
PULGAR = ((.80, .52, .30), (.97, .16, .16), (1.0, -.22, .02))


def malla(cierra=CIERRA, pulgar=PULGAR, vecinos=(4, 5), gordos=(1,)):
    """La mano derecha en su pose, como malla suelta: x a la derecha, y arriba, z hacia quien mira; el pulgar para arriba y el puño abajo a la izquierda."""
    q = dict(nombre="mano", origen=dict(caucasian=1.0), edad=.52, musculo=.72, peso=.42, rasgos={"r-hand-fingers-diameter-incr": .25}, piel="middleage_caucasian_male")
    b = base.persona(q, piel=None)
    rig = base.HumanService.add_builtin_rig(b, "default", import_weights=True)
    bpy.context.view_layer.update()
    P = rig.pose.bones
    en = lambda n: rig.matrix_world @ P[n].head
    fin = lambda n: rig.matrix_world @ P[n].tail
    muneca = en("wrist.R")
    a_los_dedos = ((en("finger2-1.R") + en("finger5-1.R")) / 2 - muneca).normalized()
    al_pulgar = (en("finger2-1.R") - en("finger5-1.R")).normalized()
    al_pulgar = (al_pulgar - a_los_dedos * al_pulgar.dot(a_los_dedos)).normalized()
    palma = a_los_dedos.cross(al_pulgar).normalized()
    if (en("finger1-2.R") - muneca).dot(palma) < 0:      # el pulgar está del lado de la palma
        palma = -palma

    def girar(n, eje, grados):
        p = P[n]
        h = p.head.copy()
        e = (rig.matrix_world.inverted().to_3x3() @ eje).normalized()
        p.matrix = Matrix.Translation(h) @ Matrix.Rotation(math.radians(grados), 4, e) @ Matrix.Translation(-h) @ p.matrix
        bpy.context.view_layer.update()

    for d, angulos in cierra.items():
        for k, g in enumerate(angulos):
            n = f"finger{d}-{k + 1}.R"
            girar(n, a_los_dedos.cross(palma).normalized(), g)
    # el meñique y el anular siguen a sus vecinos: sueltos se abren y asoman la punta para abajo
    for d in vecinos:
        for k in (1, 2, 3):
            n, v = f"finger{d}-{k}.R", f"finger{d - 1}-{k}.R"
            va, meta = (fin(n) - en(n)).normalized(), (fin(v) - en(v)).normalized()
            meta = (meta * (.75 if d == 5 else .5) + va * (.25 if d == 5 else .5) + al_pulgar * (.06 if d == 5 else 0)).normalized()
            girar(n, va.cross(meta).normalized(), math.degrees(va.angle(meta)))
    # el pulgar: cada falange, hacia donde tiene que apuntar
    for k, (a, b_, c) in enumerate(pulgar):
        n, meta = f"finger1-{k + 1}.R", al_pulgar * a + a_los_dedos * b_ + palma * c
        va, meta = (fin(n) - en(n)).normalized(), meta.normalized()
        girar(n, va.cross(meta).normalized(), math.degrees(va.angle(meta)))
    for n in ("wrist.R", "finger1-1.R", "finger1-2.R", "finger1-3.R", "finger2-1.R", "finger2-2.R", "finger2-3.R"):
        print("MANO", n, [round(float(v), 3) for v in np.array([a_los_dedos, al_pulgar, palma]) @ np.array(en(n) - muneca)], [round(float(v), 3) for v in np.array([a_los_dedos, al_pulgar, palma]) @ np.array(fin(n) - muneca)])
    ev = b.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = ev.to_mesh()
    co = np.array([b.matrix_world @ v.co for v in m.vertices])
    caras = [tuple(p.vertices) for p in m.polygons]
    # el pulgar, un 18 % más grueso, alrededor de sus huesos: a cincuenta píxeles, el de verdad se pierde
    todos = [(d, k) for d in gordos for k in (1, 2, 3)]
    lleva = {b.vertex_groups[f"finger{d}-{k}.R"].index: (d, k) for d, k in todos if f"finger{d}-{k}.R" in b.vertex_groups}
    huesos = {(d, k): (np.array(en(f"finger{d}-{k}.R")), np.array(fin(f"finger{d}-{k}.R"))) for d, k in todos}
    for v in b.data.vertices:
        if v.index < len(co):
            q, corre = co[v.index].copy(), np.zeros(3)
            for g in v.groups:
                if (k := lleva.get(g.group)):
                    h, f = huesos[k]
                    u = (f - h) / np.linalg.norm(f - h)
                    corre += ((q - h) - u * np.dot(q - h, u)) * g.weight * {1: .06, 2: .18, 3: .18}[k[1]]
            co[v.index] += corre
    # los ejes de la foto
    ejes = np.array([a_los_dedos, al_pulgar, palma])
    if np.linalg.det(ejes) < 0:                   # es una derecha vista de la palma: así queda como en el 2D
        pass
    r = (co - np.array(muneca)) @ ejes.T
    antebrazo = np.array(en("lowerarm02.R") - muneca) @ ejes.T
    largo = float(np.linalg.norm(np.array(fin("finger3-1.R") - muneca)))
    r, antebrazo = r / largo, antebrazo / largo
    grupos = {g.index for g in b.vertex_groups if any(g.name.startswith(k) for k in ("wrist.R", "finger", "metacarpal", "lowerarm02.R", "lowerarm01.R")) and g.name.endswith(".R")}
    de_la_mano = np.array([any(g.group in grupos and g.weight > .04 for g in v.groups) for v in b.data.vertices] + [False] * max(0, len(co) - len(b.data.vertices)))[:len(co)]
    vale = de_la_mano & (r[:, 0] > -.60) & (np.linalg.norm(r, axis=1) < 2.6)
    caras = [c for c in caras if all(vale[i] for i in c)]
    usados = sorted({i for c in caras for i in c})
    num = {v: i for i, v in enumerate(usados)}
    print("MANO", len(usados), "vértices; ancho", r[usados].min(0), r[usados].max(0), "antebrazo", antebrazo)
    return r[usados], [tuple(num[i] for i in c) for c in caras]


def material(nombre, armar):
    m = bpy.data.materials.new(nombre)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    armar(n, l, n["Principled BSDF"])
    return m


def ruido(n, escala, detalle=6, rugoso=.6, tuerce=0.0):
    c = n.new("ShaderNodeTexCoord")
    t = n.new("ShaderNodeTexNoise")
    t.inputs["Scale"].default_value, t.inputs["Detail"].default_value, t.inputs["Roughness"].default_value, t.inputs["Distortion"].default_value = escala, detalle, rugoso, tuerce
    n.id_data.links.new(c.outputs["Object"], t.inputs["Vector"])
    return t.outputs["Fac"]


def tonos(n, de, colores):
    r = n.new("ShaderNodeValToRGB")
    e = r.color_ramp.elements
    while len(e) < len(colores):
        e.new(.5)
    for q, (en, c) in zip(e, colores):
        q.position, q.color = en, (*[((v / 255 + .055) / 1.055) ** 2.4 if v > 10 else v / 255 / 12.92 for v in c], 1)
    n.id_data.links.new(de, r.inputs[0])
    return r.outputs[0]


def bulto(n, b, alto, fuerza, dist=.02):
    q = n.new("ShaderNodeBump")
    q.inputs["Strength"].default_value, q.inputs["Distance"].default_value = fuerza, dist
    n.id_data.links.new(alto, q.inputs["Height"])
    n.id_data.links.new(q.outputs[0], b.inputs["Normal"])


def por_hueco(n, color, oscuro, k=.9):
    """Los pliegues, más oscuros: donde se juntan los dedos."""
    ao = n.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value, ao.samples = .26, 24
    r = n.new("ShaderNodeMapRange")
    r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = .18, .82
    n.id_data.links.new(ao.outputs["AO"], r.inputs[0])
    m = n.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.inputs["A"].default_value = (*oscuro, 1)
    n.id_data.links.new(r.outputs[0], m.inputs["Factor"])
    n.id_data.links.new(color, m.inputs["B"])
    return m.outputs["Result"]


def marmol(n, l, b):
    c = tonos(n, ruido(n, 2.2, 9, .62, 1.4), [(.30, (150, 142, 124)), (.44, (206, 199, 182)), (.56, (236, 231, 219)), (.72, (250, 247, 240))])
    l.new(por_hueco(n, c, (.070, .048, .028)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .36
    b.inputs["Subsurface Weight"].default_value, b.inputs["Subsurface Scale"].default_value = .12, .06
    b.inputs["Subsurface Radius"].default_value = (1, .8, .55)
    bulto(n, b, ruido(n, 26, 8, .7), .16)


def piel(n, l, b):
    c = tonos(n, ruido(n, 3.4, 8, .6, .5), [(.30, (158, 92, 62)), (.48, (204, 138, 98)), (.62, (226, 166, 124)), (.78, (238, 188, 150))])
    l.new(por_hueco(n, c, (.075, .018, .008)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .46
    b.inputs["Subsurface Weight"].default_value, b.inputs["Subsurface Scale"].default_value = .22, .10
    b.inputs["Subsurface Radius"].default_value = (1, .35, .2)
    bulto(n, b, ruido(n, 34, 8, .7), .22)


def bronce(n, l, b):
    c = tonos(n, ruido(n, 4.0, 9, .65, .8), [(.28, (92, 46, 14)), (.46, (176, 112, 38)), (.62, (232, 178, 84)), (.80, (255, 226, 150))])
    l.new(por_hueco(n, c, (.020, .010, .003)), b.inputs["Base Color"])
    b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = 1.0, .30
    bulto(n, b, ruido(n, 18, 8, .7), .20)


def objeto(nombre, co, caras, mat, lisas=2):
    m = bpy.data.meshes.new(nombre)
    m.from_pydata([tuple(v) for v in co], [], caras)
    m.update()
    for p in m.polygons:
        p.use_smooth = True
    m.materials.append(mat)
    o = bpy.data.objects.new(nombre, m)
    bpy.context.scene.collection.objects.link(o)
    if lisas:
        s = o.modifiers.new("lisa", "SUBSURF")
        s.levels = s.render_levels = lisas
    return o


def torneado(perfil, eje_de, eje_a, rad, vueltas=48, onda=None):
    """Un perfil [(a lo largo 0..1, radio)] girado alrededor de la muñeca; rad: los dos semiejes y sus direcciones."""
    d = eje_a - eje_de
    u, v = rad
    co, caras = [], []
    for i, (t, r) in enumerate(perfil):
        for k in range(vueltas):
            a = 2 * math.pi * k / vueltas
            q = r + (onda(t, a) if onda else 0)
            co.append(eje_de + d * t + (u * math.cos(a) + v * math.sin(a)) * q)
    for i in range(len(perfil) - 1):
        for k in range(vueltas):
            j = (k + 1) % vueltas
            caras.append((i * vueltas + k, i * vueltas + j, (i + 1) * vueltas + j, (i + 1) * vueltas + k))
    return co, caras


def foto(co, caras, cual, abajo, nombre):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    T = {"marmol": marmol, "piel": piel, "bronce": bronce}[cual]
    giro = math.radians(24)                       # el puño, abajo a la izquierda, y el pulgar casi derecho
    R = np.array([[math.cos(giro), -math.sin(giro), 0], [math.sin(giro), math.cos(giro), 0], [0, 0, 1]])
    lado = np.radians(float(os.environ.get('LADO', -38)))                         # apenas de costado, para que se vea el grueso del puño
    G = np.array([[math.cos(lado), 0, math.sin(lado)], [0, 1, 0], [-math.sin(lado), 0, math.cos(lado)]])
    X = np.radians(-4)
    H = np.array([[1, 0, 0], [0, math.cos(X), -math.sin(X)], [0, math.sin(X), math.cos(X)]])
    M = H @ G @ R
    if abajo:                                     # la otra mano, con el pulgar para abajo
        M = np.diag([1, -1, 1]) @ M
        caras = [c[::-1] for c in caras]
    objeto("mano", co @ M.T, caras, material("mano", T))
    # el brazal, alrededor de la muñeca: tapa el corte
    m = np.array(co)
    corte = m[(m[:, 0] > -.62) & (m[:, 0] < -.40)]
    c0 = corte.mean(0)
    ry, rz = np.ptp(corte[:, 1]) / 2, np.ptp(corte[:, 2]) / 2
    u, v = np.array([0, 1, 0]) * ry, np.array([0, 0, 1]) * rz
    punta, cola = np.array([-.22, c0[1], c0[2]]), np.array([-1.15, c0[1] - .03, c0[2]])
    ar = torneado([(0, .90), (0, 1.12), (.025, 1.24), (.07, 1.27), (.105, 1.17), (.13, 1.12), (.17, 1.13), (.20, 1.20), (.235, 1.20), (.265, 1.13), (.33, 1.15), (.40, 1.18), (.43, 1.27), (.475, 1.31), (.52, 1.27),
                   (.54, 1.15), (.54, .1)], punta, cola, (u, v))
    objeto("brazalete", np.array(ar[0]) @ M.T, [c[::-1] for c in ar[1]] if abajo else ar[1], material("brazalete", bronce if cual != "bronce" else marmol), 2)
    todo = np.concatenate([co @ M.T, np.array(ar[0]) @ M.T])
    a, z = todo.min(0), todo.max(0)
    medio, mide = (a + z) / 2, max(z[0] - a[0], z[1] - a[1]) * 1.14
    # un piso que sólo recibe la sombra, apenas atrás
    me = bpy.data.meshes.new("piso")
    k = 20
    me.from_pydata([(-k, -k, a[2] - .02), (k, -k, a[2] - .02), (k, k, a[2] - .02), (-k, k, a[2] - .02)], [], [(0, 1, 2, 3)])
    f = bpy.data.objects.new("piso", me)
    f.is_shadow_catcher = True
    s.collection.objects.link(f)
    # dos soles: el de costado modela la mano, y otro más alto echa la sombra, que si no saldría del cuadro
    for n, hacia, recibe in (("sol", (-.62, .80, 1.55), ["mano", "brazalete"]), ("sol_sombra", (-.62, .80, 3.4), ["piso"])):
        luz = bpy.data.lights.new(n, "SUN")
        luz.energy, luz.angle, luz.color = 3.6, math.radians(7), (1.0, .93, .82)
        o = bpy.data.objects.new(n, luz)
        o.rotation_euler = Vector(hacia).to_track_quat("Z", "Y").to_euler()
        s.collection.objects.link(o)
        o.light_linking.receiver_collection = bpy.data.collections.new(n)
        for q in recibe:
            o.light_linking.receiver_collection.objects.link(bpy.data.objects[q])
    taller._mundo(s, .75)
    c = bpy.data.cameras.new("camara")
    c.type, c.ortho_scale, c.clip_end = "ORTHO", mide, 100
    v_ = bpy.data.objects.new("camara", c)
    v_.location = (medio[0] + .03 * mide, medio[1] - .03 * mide, 50)
    s.collection.objects.link(v_)
    s.camera = v_
    r = s.render
    r.engine, r.resolution_x, r.resolution_y, r.film_transparent = "CYCLES", LADO, LADO, True
    r.threads_mode, r.threads = "FIXED", int(os.environ.get("HILOS", 8))
    s.cycles.samples, s.cycles.use_denoising, s.cycles.seed = (32 if taller.BORRADOR else 256), True, 7
    s.cycles.max_bounces, s.cycles.sample_clamp_indirect = 6, 4
    s.view_settings.view_transform, s.view_settings.look, s.view_settings.exposure = "Filmic", "Medium High Contrast", .15
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"
    taller.SALIDA.mkdir(parents=True, exist_ok=True)
    r.filepath = str(taller.SALIDA / f"{nombre}.png")
    bpy.ops.render.render(write_still=True)
    contorno(r.filepath)
    print("LISTA", nombre)


def contorno(ruta):
    """Un borde oscuro y suave alrededor, también del lado de la luz: ahí la piel es casi del color de la piedra."""
    i = bpy.data.images.load(ruta, check_existing=False)
    i.alpha_mode = "CHANNEL_PACKED"
    p = np.array(i.pixels[:], np.float32).reshape(LADO, LADO, 4)
    solido = np.clip((p[..., 3] - .75) * 4, 0, 1)      # la mano, sin la sombra que echa
    a = solido.copy()
    for _ in range(6):
        q = np.pad(a, 1)
        a = np.maximum.reduce([a, q[2:, 1:-1], q[:-2, 1:-1], q[1:-1, 2:], q[1:-1, :-2], *(.93 * d for d in (q[2:, 2:], q[:-2, 2:], q[2:, :-2], q[:-2, :-2]))])
    for _ in range(10):
        q = np.pad(a, 1, mode="edge")
        a = (q[2:, 1:-1] + q[:-2, 1:-1] + q[1:-1, 2:] + q[1:-1, :-2] + 2 * q[1:-1, 1:-1]) / 6
    a = a * .78
    va = p[..., 3] + a * (1 - p[..., 3])
    p[..., :3] = (p[..., :3] * p[..., 3:] + np.array([.10, .055, .03]) * (a * (1 - p[..., 3]))[..., None]) / np.maximum(va, 1e-4)[..., None]
    p[..., 3] = va
    i.pixels = p.ravel()
    i.filepath_raw, i.file_format = ruta, "PNG"
    i.save()


if __name__ == "__main__":
    co, caras = malla()
    for cual in quiero:
        solo = len(quiero) == 1
        for abajo in (False, True):
            foto(co, caras, cual, abajo, ("mano_abajo" if abajo else "mano") if solo else f"prueba_mano_{cual}{'_abajo' if abajo else ''}")
