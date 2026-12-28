"""La mano del cursor: la del 2D (un guante claro con la pulsera azul, que señala arriba a la izquierda), hecha con la mano de verdad de mano.py enguantada. De
cada color, una foto; qué dice cada uno lo sabe frente3d/guiones/interfaz/cursor.gd. Todas salen recortadas igual y con la punta del índice en el mismo píxel:
PUNTA, que cursor.gd repite. arte/personas/blender.sh arte/interfaz/cursor.py [normal propio ajeno enlace detona]. Sale en .sk/interfaz. GPL-3.0-or-later.
Parte de 7k-moderno."""
import math
import os
import pathlib
import sys

AQUI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent / "personas"), str(AQUI.parent / "menus")]
import bpy                                        # noqa: E402
import numpy as np                                # noqa: E402
from mathutils import Vector                      # noqa: E402

import mano as M                                  # noqa: E402
import taller                                     # noqa: E402

LADO = 512                                        # píxeles; en pantalla ocupa de 25 a 74
PUNTA = 20                                        # dónde queda la punta del índice, de cada borde
# del guante: lo hondo, la sombra, el medio y la luz
COLORES = {"normal": ((34, 36, 48), (104, 108, 124), (166, 170, 184), (226, 229, 238)),
           "propio": ((92, 90, 96), (206, 205, 204), (244, 242, 236), (255, 255, 255)),
           "ajeno": ((66, 2, 2), (158, 12, 8), (220, 34, 18), (255, 120, 74)),
           "enlace": ((8, 14, 78), (30, 52, 172), (62, 98, 232), (156, 186, 255)),
           "detona": ((4, 44, 8), (18, 116, 26), (44, 184, 48), (150, 244, 130))}
quiero = sys.argv[sys.argv.index("--") + 1:] or list(COLORES)
de = lambda n, si: float(os.environ.get(n, si))
CIERRA = {2: (-8, -14, -14), 3: (74, 98, 58), 4: (78, 98, 58), 5: (60, 70, 40)}
PULGAR = ((.80, .58, .22), (.56, .82, .14), (.34, .94, .06))


def cuero(tonos):
    entre = lambda i, j, k: tuple(a + (b - a) * k for a, b in zip(tonos[i], tonos[j]))

    def armar(n, l, b):
        c = M.tonos(n, M.ruido(n, 2.0, 6, .55, .6), [(.25, entre(1, 2, .55)), (.50, tonos[2]), (.78, entre(2, 3, .30))])
        l.new(M.por_hueco(n, c, [((v / 255 + .055) / 1.055) ** 2.4 for v in tonos[0]]), b.inputs["Base Color"])
        b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = .34, .12
        b.inputs["Coat Weight"].default_value, b.inputs["Coat Roughness"].default_value = .35, .18
    return armar


def liso(tonos, aspero=.3):
    def armar(n, l, b):
        c = M.tonos(n, M.ruido(n, 5, 4), [(.3, tonos[0]), (.7, tonos[1])])
        l.new(M.por_hueco(n, c, (.004, .006, .05)), b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = aspero
        b.inputs["Coat Weight"].default_value = .5
    return armar


def foto(co, caras, cual):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    # de la mano (dedos, pulgar, palma) a la foto: los dedos arriba, el dorso para acá y el pulgar a la izquierda
    B = np.array([[0, -1, 0], [1, 0, 0], [0, 0, -1]], float)
    g, v, h = math.radians(de("GIRO", 36)), math.radians(de("VUELTA", 38)), math.radians(de("CABECEA", 6))
    Ry = np.array([[math.cos(v), 0, math.sin(v)], [0, 1, 0], [-math.sin(v), 0, math.cos(v)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(h), -math.sin(h)], [0, math.sin(h), math.cos(h)]])
    Rz = np.array([[math.cos(g), -math.sin(g), 0], [math.sin(g), math.cos(g), 0], [0, 0, 1]])
    A = Rz @ Rx @ Ry @ B
    guante = M.objeto("mano", co @ A.T, caras, M.material("mano", cuero(COLORES[cual])), 1)
    q = guante.modifiers.new("grueso", "DISPLACE")                 # es un guante: más gordo que la mano, y sin uñas
    q.strength, q.mid_level = de("GRUESO", .022), 0
    q = guante.modifiers.new("alisa", "SMOOTH")
    q.factor, q.iterations = .5, 10
    q = guante.modifiers.new("fina", "SUBSURF")
    q.levels = q.render_levels = 1
    m = np.array(co)
    corte = m[(m[:, 0] > -.40) & (m[:, 0] < -.10)]
    c0 = corte.mean(0)
    r = max(np.ptp(corte[:, 1]), np.ptp(corte[:, 2])) / 2
    u, w = np.array([0, 1, 0]) * r, np.array([0, 0, 1]) * r * .86
    p1, p2 = np.array([-.10, c0[1], c0[2]]), np.array([-1.10, c0[1], c0[2]])
    cordon = []
    for medio, gordo in ((.075, .085), (.205, .085)):               # la pulsera: dos vueltas de cordón azul
        cordon += [(medio + gordo * math.sin(a), 1.12 + .20 * math.cos(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, 9)]
    a1 = M.torneado(cordon, p1, p2, (u, w))
    M.objeto("pulsera", np.array(a1[0]) @ A.T, a1[1], M.material("pulsera", liso(((8, 26, 150), (40, 84, 236)))), 1)
    # el puño, que se abre y termina en punta de un lado
    pico = lambda t, a: max(0, t - .35) * (.16 * math.cos(5 * a) + .10 * math.sin(2 * a + 1))
    a2 = M.torneado([(.20, 1.0), (.27, 1.10), (.36, 1.13), (.50, 1.22), (.66, 1.40), (.80, 1.64), (.86, 1.74), (.87, 1.66), (.78, 1.46), (.60, 1.18), (.45, 1.0), (.45, .02)], p1, p2, (u, w), onda=pico)
    M.objeto("puno", np.array(a2[0]) @ A.T, a2[1], M.material("puno", cuero(COLORES[cual])), 1)
    dg = bpy.context.evaluated_depsgraph_get()
    todo = []
    for o in bpy.data.objects:
        e = o.evaluated_get(dg)
        todo.append(np.array([tuple(x.co) for x in e.to_mesh().vertices]))
    punta = todo[[o.name for o in bpy.data.objects].index("mano")]
    dedo = punta[np.argmax(punta @ np.array([-1, 1, 0]))]            # lo que más asoma hacia arriba a la izquierda
    todo = np.concatenate(todo)
    mide = max(todo[:, 0].max() - dedo[0], dedo[1] - todo[:, 1].min())
    mide *= LADO / (LADO - PUNTA - 14)
    for n, hacia, fuerza, abre, color in (("sol", (-.75, 1.0, 1.25), 4.2, 10, (1, .97, .92)), ("contra", (1.2, -.5, .5), 1.1, 20, (.70, .80, 1.0))):
        luz = bpy.data.lights.new(n, "SUN")
        luz.energy, luz.angle, luz.color = fuerza, math.radians(abre), color
        o = bpy.data.objects.new(n, luz)
        o.rotation_euler = Vector(hacia).to_track_quat("Z", "Y").to_euler()
        s.collection.objects.link(o)
    taller._mundo(s, .45)
    c = bpy.data.cameras.new("camara")
    c.type, c.ortho_scale, c.clip_end = "ORTHO", mide, 100
    v_ = bpy.data.objects.new("camara", c)
    por = mide / LADO
    v_.location = (dedo[0] - PUNTA * por + mide / 2, dedo[1] + PUNTA * por - mide / 2, 50)
    s.collection.objects.link(v_)
    s.camera = v_
    r = s.render
    r.engine, r.resolution_x, r.resolution_y, r.film_transparent = "CYCLES", LADO, LADO, True
    r.threads_mode, r.threads = "FIXED", int(os.environ.get("HILOS", 8))
    s.cycles.samples, s.cycles.use_denoising, s.cycles.seed = (32 if os.environ.get("BORRADOR") else 256), True, 7
    s.view_settings.view_transform, s.view_settings.look = "Filmic", "Medium High Contrast"
    s.view_settings.exposure = .25
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"
    r.filepath = str(taller.SALIDA / f"{os.environ.get('NOMBRE', 'cursor')}_{cual}.png")
    bpy.ops.render.render(write_still=True)
    contorno(r.filepath)
    print("LISTA", cual, "punta", PUNTA)


def contorno(ruta, ancho=9):
    """Un filo oscuro parejo por fuera: a 720 es apenas más de medio píxel, y alcanza para que la mano clara se lea sobre la nieve."""
    i = bpy.data.images.load(ruta, check_existing=False)
    i.alpha_mode = "CHANNEL_PACKED"
    p = np.array(i.pixels[:], np.float32).reshape(LADO, LADO, 4)
    a = p[..., 3].copy()
    y, x = np.mgrid[-ancho - 1:ancho + 2, -ancho - 1:ancho + 2]
    bocado = np.clip(ancho + .5 - np.hypot(x, y), 0, 1)
    b = np.zeros_like(a)
    q = np.pad(a, ancho + 1)
    for dy in range(2 * ancho + 3):
        for dx in range(2 * ancho + 3):
            if bocado[dy, dx] > 0:
                b = np.maximum(b, q[dy:dy + LADO, dx:dx + LADO] * bocado[dy, dx])
    va = a + b * .92 * (1 - a)
    p[..., :3] = (p[..., :3] * a[..., None] + np.array([.045, .035, .05]) * (b * .92 * (1 - a))[..., None]) / np.maximum(va, 1e-4)[..., None]
    p[..., 3] = va
    i.pixels = p.ravel()
    i.filepath_raw, i.file_format = ruta, "PNG"
    i.save()


taller.SALIDA = AQUI.parents[1] / ".sk/interfaz"
taller.SALIDA.mkdir(parents=True, exist_ok=True)
co, caras = M.malla(CIERRA, PULGAR, vecinos=(4,), gordos=(1,))
for cual in quiero:
    foto(co, caras, cual)
