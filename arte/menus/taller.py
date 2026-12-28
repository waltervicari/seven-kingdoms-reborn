"""El taller de los menús: cada pieza se esculpe como un relieve con numpy, y de ese relieve salen los filos gastados y la mugre de los huecos. Después
Cycles la alumbra desde arriba a la izquierda, siempre con las mismas luces, y sale una imagen a la medida de una pantalla de 4K.

Las medidas son los puntos de 800 x 600 del original, así cada pieza cae donde estaba la vieja. x a la derecha, y para abajo, z hacia quien mira.
Usa el ruido y las mezclas de arte/normandos/lienzo.py. No usa imágenes de nadie. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import os
import pathlib
import sys

import bpy
import numpy as np

AQUI = pathlib.Path(__file__).parent
sys.path[:0] = [str(AQUI), str(AQUI.parent / "normandos")]
from lienzo import G, borrosa, f32, mez, n01, png, rampa, rgb, ruido, sembrar, suave      # noqa: E402

U = 3.6                        # píxeles por punto: 2160 / 600
SALIDA = AQUI.parents[1] / ".sk/menus"
BORRADOR = bool(os.environ.get("BORRADOR"))


def lineal(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4).astype(f32)


# ---------- distancias: positivas adentro, en puntos

def circulo(X, Y, x, y, r):
    return r - np.hypot(X - x, Y - y)


def caja(X, Y, x1, y1, x2, y2, r=0.0):
    qx = np.abs(X - (x1 + x2) / 2) - (x2 - x1) / 2 + r
    qy = np.abs(Y - (y1 + y2) / 2) - (y2 - y1) / 2 + r
    return r - np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - np.minimum(np.maximum(qx, qy), 0)


def poligonos(X, Y, contornos, margen=6.0):
    """Distancia con signo a uno o más contornos cerrados, con sus huecos (par e impar)."""
    p = np.concatenate([np.stack([np.asarray(c, f32), np.roll(np.asarray(c, f32), -1, 0)], 1) for c in contornos])
    x1, y1 = p.min((0, 1)) - margen
    x2, y2 = p.max((0, 1)) + margen
    d = np.full(X.shape, -1e3, f32)
    ix = np.flatnonzero((X[0] >= x1) & (X[0] <= x2))
    iy = np.flatnonzero((Y[:, 0] >= y1) & (Y[:, 0] <= y2))
    if not len(ix) or not len(iy):
        return d
    z = (slice(iy[0], iy[-1] + 1), slice(ix[0], ix[-1] + 1))
    x, y = X[z], Y[z]
    mejor, adentro = np.full(x.shape, 1e9, f32), np.zeros(x.shape, bool)
    for (ax, ay), (bx, by) in p:
        ex, ey = bx - ax, by - ay
        t = np.clip(((x - ax) * ex + (y - ay) * ey) / max(ex * ex + ey * ey, 1e-9), 0, 1)
        mejor = np.minimum(mejor, (x - ax - t * ex) ** 2 + (y - ay - t * ey) ** 2)
        if ay != by:
            adentro ^= ((ay > y) != (by > y)) & (x < (by - y) * (ax - bx) / (by - ay) + bx)
    d[z] = np.sqrt(mejor) * np.where(adentro, 1, -1)
    return d


def tierra_firme(tierras, x, y):
    """Lo mismo que poligonos(), punto por punto: las longitudes y latitudes de una bola no van en filas y columnas. tierras: [[(latitud, longitud)...]...]"""
    d = np.full(x.shape, -99.0, f32)
    for t in tierras:
        mejor, adentro = np.full(x.shape, 1e9, f32), np.zeros(x.shape, bool)
        for (ay, ax), (by, bx) in zip(t, t[1:] + t[:1]):
            ex, ey = bx - ax, by - ay
            k = np.clip(((x - ax) * ex + (y - ay) * ey) / max(ex * ex + ey * ey, 1e-9), 0, 1)
            mejor = np.minimum(mejor, (x - ax - k * ex) ** 2 + (y - ay - k * ey) ** 2)
            if ay != by:
                adentro ^= ((ay > y) != (by > y)) & (x < (by - y) * (ax - bx) / (by - ay) + bx)
        d = np.maximum(d, np.sqrt(mejor) * np.where(adentro, 1, -1))
    return d


def curva(puntos, n=60):
    """Una curva suave que pasa por esos puntos (Catmull-Rom): [(x, y, ...)] -> n filas."""
    p = np.asarray(puntos, float)
    p = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    t = np.linspace(0, len(p) - 3 - 1e-6, n)
    k = t.astype(int)
    f = (t - k)[:, None]
    a, b, c, d = p[k], p[k + 1], p[k + 2], p[k + 3]
    return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)


def cinta(X, Y, puntos, n=60):
    """Una cinta de ancho variable: puntos (x, y, medio ancho). Devuelve la distancia al borde, cuánto se avanzó a lo largo (en puntos) y el lado
    (-1 a 1, de un borde al otro)."""
    c = curva(puntos, n)
    largo = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))])
    d, s, v = np.full(X.shape, -1e3, f32), np.zeros(X.shape, f32), np.zeros(X.shape, f32)
    for k in range(n - 1):
        (ax, ay, ra), (bx, by, rb) = c[k], c[k + 1]
        ex, ey = bx - ax, by - ay
        l2 = max(ex * ex + ey * ey, 1e-9)
        t = np.clip(((X - ax) * ex + (Y - ay) * ey) / l2, 0, 1)
        px, py = X - ax - t * ex, Y - ay - t * ey
        r = ra + (rb - ra) * t
        q = np.hypot(px, py)
        m = r - q > d
        d[m] = (r - q)[m]
        s[m] = (largo[k] + t * math.sqrt(l2))[m]
        v[m] = (np.sign(ex * py - ey * px) * q / np.maximum(r, 1e-6))[m]
    return d, s, v


def redondo(d, r):
    """El canto redondeado de algo que sube r puntos en r: 0 en el borde, 1 adentro."""
    t = np.clip(d / r, 0, 1)
    return np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1))


# ---------- la pieza

class Pieza:
    """Un pedazo de x1, y1 a x2, y2, en puntos. Se le ponen capas: gana la más alta."""

    def __init__(s, x1, y1, x2, y2, semilla, u=U):
        s.x1, s.y1, s.u = x1, y1, u
        s.w, s.h = round((x2 - x1) * u), round((y2 - y1) * u)
        s.Y, s.X = np.mgrid[0:s.h, 0:s.w].astype(f32)
        s.X, s.Y = x1 + (s.X + .5) / u, y1 + (s.Y + .5) / u
        s.d = np.full((s.h, s.w), -1e3, f32)      # al borde de todo lo que hay
        s.z = np.full((s.h, s.w), -1e3, f32)
        s.col = np.zeros((s.h, s.w, 3), f32)
        s.rug, s.met, s.luz = np.full((s.h, s.w), .6, f32), np.zeros((s.h, s.w), f32), np.zeros((s.h, s.w), f32)
        sembrar(semilla)

    def r(s, beta=1.6, ax=1.0, ay=1.0, corte=0.0):
        """Ruido del tamaño de la pieza. corte: nada más grande que 1 / corte puntos."""
        return ruido(s.h, s.w, beta, ax, ay, corte / s.u)

    def banda(s, mide, ancho=.35):
        """Ruido con manchas de un solo tamaño, en puntos."""
        fy, fx = np.fft.fftfreq(s.h)[:, None] * s.u, np.fft.rfftfreq(s.w)[None, :] * s.u
        k = np.log(np.maximum(np.hypot(fx, fy), 1e-9) * mide)
        z = np.fft.irfft2(np.fft.rfft2(G.standard_normal((s.h, s.w))) * np.exp(-(k / ancho) ** 2 / 2), s=(s.h, s.w))
        return (z / z.std()).astype(f32)

    def planos(s, paso, tilt, caida=.34):
        """Roca partida: planos inclinados al azar, uno por cada paso puntos; se cortan en aristas. Más lisa que facetas(), que hace bultos."""
        nx, ny = int(s.w / s.u / paso) + 6, int(s.h / s.u / paso) + 6
        dato = np.stack([G.uniform(-.45, .45, (ny, nx)), G.uniform(-.45, .45, (ny, nx)), *G.normal(0, tilt, (2, ny, nx)), G.uniform(-.09, .09, (ny, nx))]).astype(f32)
        x = (s.X - s.x1) / paso + 2.5 + .10 * s.r(1.7)
        y = (s.Y - s.Y[0, 0]) / paso + 2.5 + .10 * s.r(1.7)
        i, j = np.floor(x).astype(int), np.floor(y).astype(int)
        a = np.full(x.shape, -1e9, f32)
        for dj in range(-2, 3):
            for di in range(-2, 3):
                ii, jj = np.clip(i + di, 0, nx - 1), np.clip(j + dj, 0, ny - 1)
                cx, cy, gx, gy, c = dato[:, jj, ii]
                px, py = x - ii - .5 - cx, y - jj - .5 - cy
                a = np.maximum(a, c + gx * px + gy * py - caida * (px * px + py * py))
        return (a - a.mean()) * paso

    def capa(s, d, z, col, rug, met=0.0, luz=0.0):
        m = (d > 0) & (z > s.z)
        s.d = np.maximum(s.d, d)
        s.z = np.where(m, z, s.z)
        s.col = np.where(m[..., None], col, s.col)
        s.rug, s.met, s.luz = (np.where(m, nuevo, viejo).astype(f32) for nuevo, viejo in ((rug, s.rug), (met, s.met), (luz, s.luz)))
        return m

    def gastar(s, filo=.5, mugre=.6, radio=1.2, tono=(255, 246, 226)):
        """Los cantos que sobresalen quedan pulidos, y los huecos juntan mugre. radio, en puntos."""
        z = np.where(s.d > 0, s.z, 0)
        for r in (radio * .5, radio * 1.6):
            c = np.clip((z - borrosa(z, r * s.u)) / (r * .55), -1, 1)
            s.col = mez(s.col, np.minimum(s.col * 1.7, 1) * rgb(*tono), np.clip(c, 0, 1) * filo * .5)
            s.col = s.col * (1 - np.clip(-c, 0, 1) * mugre * .75)[..., None]
            s.rug = np.clip(s.rug + np.clip(-c, 0, 1) * mugre * .3 - np.clip(c, 0, 1) * filo * .12, .06, 1)

    def normal(s):
        gy, gx = np.gradient(np.where(s.d > -.5, s.z, 0) * s.u)
        n = np.dstack([-gx, gy, np.ones_like(gx)])
        return n / np.linalg.norm(n, axis=2, keepdims=True)


# ---------- la foto

def imagen(nombre, a):
    h, w = a.shape[:2]
    p = np.ones((h, w, 4), f32)
    p[..., :3] = a if a.ndim == 3 else a[..., None]
    i = bpy.data.images.new(nombre, w, h, float_buffer=True, is_data=True)
    i.pixels.foreach_set(p[::-1].ravel())
    i.pack()
    return i


def _malla(p, cada, x0, y0):
    """El relieve como malla. El borde no va por los cuadraditos: esos vértices se corren hasta el contorno."""
    X, Y, Z, D = p.X[::cada, ::cada], p.Y[::cada, ::cada], p.z[::cada, ::cada].copy(), p.d[::cada, ::cada]
    h, w = X.shape
    paso = cada / p.u
    entera = D.min() > 0
    if not entera:
        gy, gx = np.gradient(D, paso)
        g = np.maximum(np.hypot(gx, gy), .5)
        afuera = D <= 0
        cerca = afuera & (D > -1.6 * paso)
        X, Y = np.where(cerca, X - gx / g ** 2 * D, X), np.where(cerca, Y - gy / g ** 2 * D, Y)
        # la altura del borde, la del vecino de adentro más bajo
        q = np.where(afuera, 1e9, Z)
        for _ in range(2):
            q = np.where(q < 1e8, q, np.minimum.reduce([np.roll(q, n, e) for n in (-1, 1) for e in (0, 1)]))
        Z = np.where(cerca, np.where(q < 1e8, q, 0), Z)
        vale = ~afuera | cerca
    else:
        vale = np.ones_like(D, bool)
    k = np.arange(h * w).reshape(h, w)
    caras = np.stack([k[1:, :-1], k[1:, 1:], k[:-1, 1:], k[:-1, :-1]], -1).reshape(-1, 4)
    caras = caras[vale.ravel()[caras].all(1)]
    usados, caras = np.unique(caras, return_inverse=True)
    caras = caras.reshape(-1, 4)
    v = np.stack([X.ravel()[usados] - x0, y0 - Y.ravel()[usados], Z.ravel()[usados]], -1).astype(f32)
    m = bpy.data.meshes.new("pieza")
    m.vertices.add(len(v))
    m.vertices.foreach_set("co", v.ravel())
    m.loops.add(caras.size)
    m.loops.foreach_set("vertex_index", caras.ravel().astype(np.int32))
    m.polygons.add(len(caras))
    m.polygons.foreach_set("loop_start", np.arange(0, caras.size, 4, dtype=np.int32))
    m.polygons.foreach_set("use_smooth", np.ones(len(caras), bool))
    m.update()
    return m


def _mundo(escena, fuerza):
    """Lo que reflejan los metales: una ventana ancha arriba a la izquierda, otra angosta a la derecha y el piso tibio abajo."""
    h, w = 256, 512
    az, el = np.meshgrid((np.arange(w) + .5) / w * 2 * math.pi - math.pi, math.pi / 2 - (np.arange(h) + .5) / h * math.pi)
    x, y, z = np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)
    x = -x                     # cómo lee Blender una imagen equirectangular
    y = -y
    def ventana(d, r, blando):
        d = np.array(d) / np.linalg.norm(d)
        return suave(r + blando, r, np.degrees(np.arccos(np.clip(x * d[0] + y * d[1] + z * d[2], -1, 1))))
    c = np.zeros((h, w, 3)) + (.17 + .13 * np.clip(y, -1, 1) + .10 * np.clip(z, 0, 1))[..., None] * np.array([.92, .97, 1.06])
    c += (ventana((-.45, .75, .62), 17, 22) * 2.1)[..., None] * np.array([1.0, .95, .86])
    c += (ventana((.75, .35, .55), 7, 12) * 1.0)[..., None] * np.array([1.0, .90, .74])
    c += (ventana((.1, -.85, .30), 24, 26) * .20)[..., None] * np.array([1.0, .72, .45])
    c += (ventana((-.10, .22, 1), 12, 34) * .34)[..., None] * np.array([1.0, .98, .95])      # de frente: lo que ve un metal plano
    m = bpy.data.worlds.new("mundo")
    m.use_nodes = True
    n = m.node_tree.nodes
    e = n.new("ShaderNodeTexEnvironment")
    e.image = imagen("mundo", c.astype(f32))
    n["Background"].inputs[1].default_value = fuerza
    m.node_tree.links.new(e.outputs[0], n["Background"].inputs[0])
    escena.world = m


def foto(p, nombre, sombra=True, cada=1, muestras=96, sol=3.2, mundo=1.0, exposicion=0.0, fino=None, piso=0.0, contraste=None):
    """Alumbra la pieza y la guarda en .sk/menus/NOMBRE.png. sombra: la que echa sobre lo que tenga abajo, a la altura piso, va en el alfa.
    fino: un relieve más chico que la malla, en puntos."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    ancho, alto = p.w / p.u, p.h / p.u
    x0, y0 = p.x1 + ancho / 2, p.y1 + alto / 2
    o = bpy.data.objects.new("pieza", _malla(p, cada, x0, y0))
    s.collection.objects.link(o)
    mat = bpy.data.materials.new("pieza")
    mat.use_nodes = True
    n, l = mat.node_tree.nodes, mat.node_tree.links
    b = n["Principled BSDF"]
    g = n.new("ShaderNodeNewGeometry")
    a01 = n.new("ShaderNodeMapping")
    a01.inputs["Location"].default_value = (.5, .5, 0)
    a01.inputs["Scale"].default_value = (1 / ancho, 1 / alto, 0)
    l.new(g.outputs["Position"], a01.inputs[0])
    def tex(que, a):
        t = n.new("ShaderNodeTexImage")
        t.image, t.extension, t.interpolation = imagen(que, a.astype(f32)), "EXTEND", "Linear"
        l.new(a01.outputs[0], t.inputs[0])
        return t.outputs[0]
    l.new(tex("color", lineal(p.col)), b.inputs["Base Color"])
    l.new(tex("rugoso", p.rug), b.inputs["Roughness"])
    l.new(tex("metal", p.met), b.inputs["Metallic"])
    if p.luz.max() > 0:
        l.new(tex("color2", lineal(p.col)), b.inputs["Emission Color"])
        l.new(tex("luz", p.luz), b.inputs["Emission Strength"])
    if fino is not None:
        t = n.new("ShaderNodeBump")
        t.inputs["Distance"].default_value = 1.0
        l.new(tex("fino", fino), t.inputs["Height"])
        l.new(t.outputs[0], b.inputs["Normal"])
    o.data.materials.append(mat)
    if sombra:
        me = bpy.data.meshes.new("piso")
        q = max(ancho, alto) * 2
        me.from_pydata([(-q, -q, piso), (q, -q, piso), (q, q, piso), (-q, q, piso)], [], [(0, 1, 2, 3)])
        f = bpy.data.objects.new("piso", me)
        f.is_shadow_catcher = True
        s.collection.objects.link(f)
    luz = bpy.data.lights.new("sol", "SUN")
    luz.energy, luz.angle, luz.color = sol, math.radians(9), (1.0, .93, .82)
    k = bpy.data.objects.new("sol", luz)
    d = np.array([-.55, .80, .95])
    k.rotation_euler = __import__("mathutils").Vector(d).to_track_quat("Z", "Y").to_euler()
    s.collection.objects.link(k)
    _mundo(s, mundo)
    c = bpy.data.cameras.new("camara")
    c.type, c.ortho_scale, c.clip_end = "ORTHO", max(ancho, alto) * (1 if sombra else 1 - 2.5 * cada / p.w), 1000
    v = bpy.data.objects.new("camara", c)
    v.location = (0, 0, 500)
    s.collection.objects.link(v)
    s.camera = v
    r = s.render
    r.engine, r.resolution_x, r.resolution_y, r.film_transparent = "CYCLES", p.w, p.h, sombra or p.d.min() <= 0
    r.threads_mode, r.threads = "FIXED", int(os.environ.get("HILOS", 8))
    s.cycles.samples, s.cycles.use_denoising, s.cycles.seed = (16 if BORRADOR else muestras), True, 7
    s.cycles.max_bounces, s.cycles.pixel_filter_type, s.cycles.filter_width = 4, "BLACKMAN_HARRIS", 1.3
    s.cycles.sample_clamp_indirect = 4
    s.view_settings.view_transform, s.view_settings.look = "Filmic", contraste or "Medium High Contrast"
    s.view_settings.exposure = exposicion
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA" if r.film_transparent else "RGB"
    SALIDA.mkdir(parents=True, exist_ok=True)
    r.filepath = str(SALIDA / f"{nombre}.png")
    bpy.ops.render.render(write_still=True)
    print("LISTA", nombre, p.w, p.h)


def guardar(nombre, a):
    """Un mapa sin alumbrar: la normal, una máscara."""
    SALIDA.mkdir(parents=True, exist_ok=True)
    png(SALIDA / f"{nombre}.png", a if a.ndim == 3 else np.repeat(a[..., None], 3, 2))
