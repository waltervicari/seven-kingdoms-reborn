"""Hornea las texturas del soldado: normal desde la versión detallada, oclusión con Cycles, y color,
rugosidad, metal y máscara de reino pintados por código.

blender --background -t 4 --python hornear.py -- [--rapido] [--solo parte,parte]
Salida: frente3d/arte/normandos/soldado_{color,normal,orm,mascara}.png
7k-moderno. GPL-3.0-or-later.
"""
import multiprocessing
import pathlib
import struct
import sys
import time
import zlib

sys.dont_write_bytecode = True
AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

import bpy
import numpy as np

import malla as M
import pintura
from superficies import normal, unidad

RAIZ = AQUI.parents[2]
DEST = RAIZ / "frente3d/arte/normandos"
arg = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SS = 1 if "--rapido" in arg else 2          # sobremuestreo por lado
TAM = M.TAM
T0 = time.time()


def escribir_png(ruta, a):
    """a: alto x ancho x canales, 0..1, con la fila 0 abajo (como la UV)."""
    a = (np.clip(a, 0, 1)[::-1] * 255 + .5).astype(np.uint8)
    if a.ndim == 2:
        a = a[..., None]
    h, w, c = a.shape
    filas = np.empty((h, w * c + 1), np.uint8)
    # filtro "arriba": comprime mucho mejor que sin filtro
    x = a.reshape(h, -1).astype(np.int16)
    filas[:, 0] = 2
    filas[0, 1:] = x[0]
    filas[1:, 1:] = (x[1:] - x[:-1]) & 255
    tipo = {1: 0, 3: 2, 4: 6}[c]

    def trozo(n, d):
        return struct.pack(">I", len(d)) + n + d + struct.pack(">I", zlib.crc32(n + d))
    ruta.write_bytes(b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, tipo, 0, 0, 0))
                     + trozo(b"IDAT", zlib.compress(filas.tobytes(), 9)) + trozo(b"IEND", b""))


def difuminar(a, r):
    """Tres pasadas de promedio: casi gaussiano."""
    r = max(1, int(round(r)))
    for _ in range(3):
        for eje in (0, 1):
            b = np.concatenate([np.repeat(np.take(a, [0], eje), r + 1, eje), a, np.repeat(np.take(a, [-1], eje), r, eje)], eje)
            c = np.cumsum(b, eje, dtype=np.float64)
            n = a.shape[eje]
            a = (np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), eje) - np.take(c, np.arange(0, n), eje)) / (2 * r + 1)
    return a


def curvatura(P, N):
    """Positiva en filos, negativa en huecos; en 1/unidad."""
    k = 0
    for e in (0, 1):
        dp, dn = np.gradient(P, axis=e), np.gradient(N, axis=e)
        k = k + (dp * dn).sum(-1) / np.maximum((dp * dp).sum(-1), 1e-10)
    return k / 2


def oclusion(d, tam, muestras):
    """Oclusión ambiente con Cycles sobre la malla liviana en pose de modelado."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me = bpy.data.meshes.new("m")
    # las piezas que se turnan en el mismo lugar se corren a un costado: si no, se taparían entre ellas
    v = d["v"].copy()
    for i, aparte in enumerate(("yelmo_2", "yelmo_3", "escudo_lejos")):
        suyos = np.unique(d["t"][np.array(d["noms"]) == aparte])
        v[suyos] += [0, 1.2 + .5 * i, 0]
    me.from_pydata(v.tolist(), [], d["t"].tolist())
    lv = np.array([l.vertex_index for l in me.loops])
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", d["uv"][lv].astype(np.float32).ravel())
    me.shade_smooth()
    me.normals_split_custom_set_from_vertices(d["n"].tolist())
    me.calc_tangents()
    nl = len(me.loops)
    tan, sig, nor = np.empty(nl * 3, np.float32), np.empty(nl, np.float32), np.empty(nl * 3, np.float32)
    me.loops.foreach_get("tangent", tan)
    me.loops.foreach_get("bitangent_sign", sig)
    me.loops.foreach_get("normal", nor)
    ob = bpy.data.objects.new("m", me)
    bpy.context.collection.objects.link(ob)
    # una tapa que hace de suelo para que las piernas y el ruedo reciban sombra de contacto
    s = bpy.data.meshes.new("s")
    s.from_pydata([(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [], [(0, 1, 2, 3)])
    bpy.context.collection.objects.link(bpy.data.objects.new("s", s))
    im = bpy.data.images.new("ao", tam, tam, float_buffer=True)
    im.generated_color = (1, 1, 1, 1)
    ma = bpy.data.materials.new("m")
    ma.use_nodes = True
    no = ma.node_tree.nodes.new("ShaderNodeTexImage")
    no.image = im
    ma.node_tree.nodes.active = no
    me.materials.append(ma)
    esc = bpy.context.scene
    esc.render.engine = "CYCLES"
    esc.cycles.device = "CPU"
    esc.cycles.samples = muestras
    esc.world = bpy.data.worlds.new("w")
    esc.world.light_settings.distance = .22
    esc.render.bake.margin = 6
    esc.render.threads_mode = "FIXED"
    esc.render.threads = 4
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.bake(type="AO")
    px = np.empty(tam * tam * 4, np.float32)
    im.pixels.foreach_get(px)
    return px.reshape(tam, tam, 4)[..., 0], tan.reshape(-1, 3, 3), sig.reshape(-1, 3), nor.reshape(-1, 3, 3)


def rasterizar(uv, tris_attr, tam):
    """Interpola atributos por esquina (n, 3, c) sobre la textura. Devuelve la imagen y lo cubierto."""
    c = tris_attr.shape[2]
    out = np.zeros((tam, tam, c))
    hay = np.zeros((tam, tam), bool)
    for q, a in zip(uv * tam - .5, tris_attr):
        x0, y0 = np.floor(q.min(0) - 1).astype(int)
        x1, y1 = np.ceil(q.max(0) + 1).astype(int)
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, tam - 1), min(y1, tam - 1)
        X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        d = (q[1, 0] - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[2, 0] - q[0, 0]) * (q[1, 1] - q[0, 1])
        if abs(d) < 1e-9:
            continue
        b1 = ((X - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[2, 0] - q[0, 0]) * (Y - q[0, 1])) / d
        b2 = ((q[1, 0] - q[0, 0]) * (Y - q[0, 1]) - (X - q[0, 0]) * (q[1, 1] - q[0, 1])) / d
        b0 = 1 - b1 - b2
        dentro = (b0 >= -1e-6) & (b1 >= -1e-6) & (b2 >= -1e-6)
        # el margen lo cubren los triángulos vecinos extendidos apenas, sin pisar lo ya cubierto por dentro
        cerca = (b0 >= -.35) & (b1 >= -.35) & (b2 >= -.35) & ~hay[y0:y1 + 1, x0:x1 + 1] & ~dentro
        val = b0[..., None] * a[0] + b1[..., None] * a[1] + b2[..., None] * a[2]
        sub = out[y0:y1 + 1, x0:x1 + 1]
        sub[cerca & (np.abs(sub).sum(-1) == 0)] = val[cerca & (np.abs(sub).sum(-1) == 0)]
        sub[dentro] = val[dentro]
        hay[y0:y1 + 1, x0:x1 + 1] |= dentro
    return out, hay


def rellenar(a, hay, pasos):
    """Lo que la malla no cubre (la mitad vacía de los triángulos que cierran en punta) toma el valor vecino."""
    a, hay = a.copy(), hay.copy()
    extra = a.ndim - 2
    for _ in range(pasos):
        s, n = np.zeros_like(a), np.zeros(hay.shape)
        for eje, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
            h = np.roll(hay, d, eje)
            s += np.roll(a, d, eje) * h.reshape(h.shape + (1,) * extra)
            n += h
        nuevo = ~hay & (n > 0)
        a[nuevo] = (s / np.maximum(n, 1).reshape(n.shape + (1,) * extra))[nuevo]
        hay |= nuevo
        if hay.all():
            break
    return a


def reducir(a):
    if SS == 1:
        return a
    h, w = a.shape[:2]
    return a.reshape(h // SS, SS, w // SS, SS, *a.shape[2:]).mean((1, 3))


TODO = {}                                   # lo que comparten los procesos


def hornear_parte(nombre):
    parte = next(p for p in M.PARTES if p.nombre == nombre)
    rects, dens, ao, T, N, S, XYZ = (TODO[k] for k in ("rects", "dens", "ao", "T", "N", "S", "XYZ"))
    x, y, an, al = [k * SS for k in rects[parte.nombre]]
    mg = M.MARGEN * SS
    cols = np.arange(x - mg, x + an + mg)
    fils = np.arange(y - mg, y + al + mg)
    u1 = (cols + .5 - x) / an
    v1 = (fils + .5 - y) / al
    v0, vf = parte.v[0], parte.v[-1]
    U, V = np.meshgrid(u1 if parte.cerrado else np.clip(u1, 0, 1), np.clip(v0 + v1 * (vf - v0), 0, 1))
    sl = np.s_[fils[0]:fils[-1] + 1, cols[0]:cols[-1] + 1]
    U, V = M.corregir(parte, U, V, XYZ[sl])
    P = parte.sup(U, V, True)
    Nb = normal(parte.sup.base, U, V)
    L = pintura.Lienzo(P, U, V, parte.sup)
    paso_u = np.linalg.norm(np.diff(P, axis=1), axis=2)
    L.contorno = paso_u.sum(1, keepdims=True) / (cols[-1] - cols[0]) * an
    L.sup_largo = getattr(parte.sup, "largo", None) or np.linalg.norm(np.diff(P, axis=0), axis=2).sum(0).mean()
    relieve, pintar = pintura.PINTORES[parte.nombre]
    relieve(L)
    P2 = P + Nb * L.h[..., None]
    gu, gv = np.gradient(P2, axis=1), np.gradient(P2, axis=0)
    Nh = unidad(np.cross(gu, gv))
    # donde el rectángulo se satura en los bordes el gradiente es nulo: vale la normal de base
    malo = ~np.isfinite(Nh).all(-1) | (np.linalg.norm(np.cross(gu, gv), axis=-1) < 1e-14)
    Nh[malo] = Nb[malo]
    texel = 1 / (dens * parte.dens * SS)
    L.cv = np.clip(difuminar(curvatura(P2, Nh), SS) * .0032, -1, 1)
    r = max(2, int(.006 / texel))
    Pb = difuminar(P, r)
    L.cv_ancha = np.clip(((P - Pb) * Nb).sum(-1) / .0022, -1, 1)
    r3 = max(3, int(.016 / texel))
    L.cv_media = np.clip(((P - difuminar(P, r3)) * Nb).sum(-1) / .0085, -1, 1)
    L.ao = ao[sl]
    pintar(L)
    cav = np.clip(1 + .55 * np.minimum(L.cv, 0) + .30 * np.minimum(L.cv_ancha, 0), .25, 1)
    t, n_, s = T[sl], N[sl], S[sl]
    b = np.cross(n_, t) * s
    m = np.stack([unidad(t), unidad(b), unidad(n_)], -1)
    det = np.abs(np.linalg.det(m))
    m[det < 1e-3] = np.eye(3)
    ts = np.linalg.solve(m, Nh[..., None])[..., 0]
    ts[det < 1e-3] = [0, 0, 1]
    ts[..., 2] = np.maximum(ts[..., 2], .06)
    orm = np.stack([np.clip(L.ao * cav, 0, 1), np.clip(L.rug, .05, 1), np.clip(L.metal, 0, 1)], -1)
    masc = np.stack([L.reino, L.cota, L.tinte], -1)
    print(f"HORNO {parte.nombre} {an}x{al}, {time.time() - T0:.0f} s", flush=True)
    return sl, [x.astype(np.float32) for x in (np.clip(L.color, 0, 1), unidad(ts), orm, masc)]


def main():
    rects, dens = M.repartir()
    d = M.generar("horno", rects)
    # para hornear alcanza el lado derecho: el izquierdo usa la misma textura
    der = np.array([not n.endswith("_i") for n in d["noms"]])
    ao, tan, sig, nor = oclusion(d, 512, 24 if SS == 1 else 96)
    print(f"HORNO oclusión lista, {time.time() - T0:.0f} s", flush=True)
    G = TAM * SS
    # base tangente de la malla liviana en cada texel
    base = np.concatenate([tan, nor, sig[..., None], d["v"][d["t"]]], -1)[der]
    ref, hay = rasterizar(d["uv"][d["t"][der]], base, G)
    ref = rellenar(ref, hay, 40 * SS)
    k = G // 512
    ao = rellenar(ao, hay[::k, ::k] & hay[k - 1::k, k - 1::k], 24)
    ao = np.kron(difuminar(ao, 1), np.ones((G // 512, G // 512)))
    ao = difuminar(ao, G // 512)
    T, N, S, XYZ = ref[..., :3], ref[..., 3:6], np.where(ref[..., 6:7] >= 0, 1.0, -1.0), ref[..., 7:10]
    print(f"HORNO base tangente lista, {time.time() - T0:.0f} s", flush=True)
    color = np.zeros((G, G, 3)) + [.3, .28, .25]
    nmap = np.zeros((G, G, 3)) + [0, 0, 1.0]
    orm = np.zeros((G, G, 3)) + [1, .8, 0]
    masc = np.zeros((G, G, 3))
    solo = arg[arg.index("--solo") + 1].split(",") if "--solo" in arg else None
    TODO.update(rects=rects, dens=dens, ao=ao, T=T, N=N, S=S, XYZ=XYZ)
    nombres = [p.nombre for p in M.PARTES if not solo or p.nombre in solo]
    # cuatro procesos: las partes no dependen una de otra. Las más grandes primero, para que terminen parejos
    nombres.sort(key=lambda n: -rects[n][2] * rects[n][3])
    with multiprocessing.get_context("fork").Pool(4) as grupo:
        for sl, (c, n, o, k) in grupo.imap_unordered(hornear_parte, nombres, chunksize=1):
            color[sl], nmap[sl], orm[sl], masc[sl] = c, n, o, k
    nr = reducir(nmap)
    # al promediar normales parte del relieve se pierde: se devuelve como rugosidad
    largo = np.linalg.norm(nr, axis=-1)
    orm = reducir(orm)
    orm[..., 1] = np.clip(np.sqrt(orm[..., 1] ** 2 + .35 * (1 - largo)), 0, 1)
    DEST.mkdir(parents=True, exist_ok=True)
    escribir_png(DEST / "soldado_color.png", reducir(color))
    escribir_png(DEST / "soldado_normal.png", unidad(nr) * .5 + .5)
    escribir_png(DEST / "soldado_orm.png", orm)
    escribir_png(DEST / "soldado_mascara.png", reducir(masc))
    print(f"HORNO listo, {time.time() - T0:.0f} s", flush=True)


main()
