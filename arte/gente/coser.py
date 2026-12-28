"""Viste una etnia: de etnias/NOMBRE.py saca NOMBRE.glb (los nueve aspectos, de cerca y de lejos) y sus cuatro texturas.

blender --background -t 4 --python coser.py -- NOMBRE [--rapido] [--solo soldado,minero]
--rapido: la mitad de fino, para probar formas; lo que se comitea va sin él. Las texturas quedan en PNG en .sk/gente, y a_webp.py las
convierte. Todo junto: construir.sh. El horno es el del soldado normando (arte/normandos/soldado/hornear.py), que no se puede
importar porque corre solo; acá trabaja con la lista de piezas que le den. 7k-moderno. GPL-3.0-or-later.
"""
import importlib
import multiprocessing
import sys
import time

import pathlib
sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import piezas as Z
import bpy
import numpy as np
from mathutils import Vector  # noqa: F401
import malla as M
import movimientos
import pintura
from superficies import normal, unidad

arg = sys.argv[sys.argv.index("--") + 1:]
NOMBRE = arg[0]
RAPIDO = "--rapido" in arg
SS = 1 if RAPIDO else 2
TAM, MARGEN = M.TAM, M.MARGEN
DEST, TRABAJO = Z.RAIZ / "frente3d/arte/gente", Z.RAIZ / ".sk/gente"
ASPECTOS = ("soldado", "general", "rey", "aldeano", "constructor", "minero", "obrero", "cientifico", "espia")
T0 = time.time()
decir = lambda *a: print("GENTE", NOMBRE, *a, f"{time.time() - T0:.0f} s", flush=True)


# ---------------------------------------------------------------- reparto de la textura
def repartir(lista):
    med = {p.nombre: M.medida(p) for p in lista}

    def probar(d):
        cajas = []
        for p in lista:
            an, al = med[p.nombre]
            cajas.append([p.nombre, max(8, int(an * d * p.dens)) + 2 * MARGEN, max(8, int(al * d * p.dens)) + 2 * MARGEN])
        cajas.sort(key=lambda c: (-c[2] - c[1] * .25, c[0]))
        cielo, r = np.zeros(TAM, int), {}
        for nom, an, al in cajas:
            if an > TAM:
                return None
            # el hueco más bajo donde entra
            pas = np.lib.stride_tricks.sliding_window_view(cielo, an)[::2]
            y = pas.max(1)
            gasto = y * an - pas.sum(1)
            i = int(np.lexsort((gasto, y))[0])
            if y[i] + al > TAM:
                return None
            x = i * 2
            cielo[x:x + an] = y[i] + al
            r[nom] = (x + MARGEN, int(y[i]) + MARGEN, an - 2 * MARGEN, al - 2 * MARGEN)
        return r
    d = 1100
    while d > 120:
        r = probar(d)
        if r:
            return r, d
        d = int(d * .97)
    raise SystemExit("no entra la textura")


def generar(lista, nivel, rects):
    """Junta piezas en una malla. nivel: "cerca", "lejos" u "horno" (lo de cerca y lo que sólo existe de lejos)."""
    vs, ns, uvs, ts, pesos, noms, clases, ocultas = [], [], [], [], [], [], [], []
    base = 0
    for q in lista:
        if q.solo and nivel != "horno" and q.solo != nivel:
            continue
        u, v = (q.ul, q.vl) if nivel == "lejos" else (q.u, q.v)
        u = np.array(u, float)
        trozos = [(u[u <= .5 + 1e-6], -1), (u[u >= .5 - 1e-6], 1)] if q.mitades else [(u, None)]      # el faldón con tajo del normando
        for us, lado, esp in [(a, b, e) for a, b in trozos for e in ((False, True) if q.espejo else (False,))]:
            P, N, uv, t, uu, vv = M.parche(q, us, v, rects[q.nombre], lado)
            w = q.pesos(P, uu, vv, lado)
            p2, n2, t2, w2 = P, N, t, w
            if esp:
                p2, n2, t2 = P * [-1, 1, 1], N * [-1, 1, 1], t[:, ::-1]
                w2 = {(k[:-2] + "_i" if k.endswith("_d") else k[:-2] + "_d" if k.endswith("_i") else k): x for k, x in w.items()}
            vs.append(p2), ns.append(n2), uvs.append(uv), ts.append(t2 + base), pesos.append((base, len(P), w2))
            clases.append(np.full(len(P), q.clase)), ocultas.append(np.full(len(P), not q.sombra))
            noms += [q.nombre + ("_i" if esp else "")] * len(t2)
            base += len(P)
    return dict(v=np.concatenate(vs), n=np.concatenate(ns), uv=np.concatenate(uvs), t=np.concatenate(ts), pesos=pesos, noms=np.array(noms),
                clase=np.concatenate(clases), sin_sombra=np.concatenate(ocultas))


def malla(nombre, d, esq=None):
    me = bpy.data.meshes.new(nombre)
    me.from_pydata(d["v"].tolist(), [], d["t"].tolist())
    lv = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", lv)
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", d["uv"][lv].astype(np.float32).ravel())
    if esq:
        # segunda UV: la clase de pieza, en octavos, y si se puede sacar de la sombra (el glTF da vuelta la V)
        me.uv_layers.new(name="Clase").data.foreach_set("uv", np.stack([d["clase"][lv] / 8.0, 1.0 - d["sin_sombra"][lv]], -1).astype(np.float32).ravel())
    me.shade_smooth()
    me.normals_split_custom_set_from_vertices(d["n"].tolist())
    ob = bpy.data.objects.new(nombre, me)
    bpy.context.collection.objects.link(ob)
    if not esq:
        return ob
    ma = bpy.data.materials.get(NOMBRE) or bpy.data.materials.new(NOMBRE)
    ma.use_backface_culling = False
    me.materials.append(ma)
    nom = list(Z.HUESOS)
    W = np.zeros((len(d["v"]), len(nom)))
    for base, n, w in d["pesos"]:
        for h, x in w.items():
            W[base:base + n, nom.index(h)] += x
    orden = np.argsort(-W, axis=1)
    for f in range(4, W.shape[1]):                          # como mucho cuatro huesos por vértice, y que sumen uno
        W[np.arange(len(W)), orden[:, f]] = 0
    W[W < .004] = 0
    W /= W.sum(1, keepdims=True)
    for j, h in enumerate(nom):
        vg = ob.vertex_groups.new(name=h)
        for x in np.unique(W[:, j][W[:, j] > 0]):
            vg.add(np.nonzero(W[:, j] == x)[0].tolist(), float(x), "REPLACE")
    ob.parent = esq
    ob.modifiers.new("esqueleto", "ARMATURE").object = esq
    return ob


# ---------------------------------------------------------------- horno
def difuminar(a, r):
    r = max(1, int(round(r)))
    for _ in range(3):
        for eje in (0, 1):
            b = np.concatenate([np.repeat(np.take(a, [0], eje), r + 1, eje), a, np.repeat(np.take(a, [-1], eje), r, eje)], eje)
            c = np.cumsum(b, eje, dtype=np.float64)
            n = a.shape[eje]
            a = (np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), eje) - np.take(c, np.arange(0, n), eje)) / (2 * r + 1)
    return a


def curvatura(P, N):
    k = 0
    for e in (0, 1):
        dp, dn = np.gradient(P, axis=e), np.gradient(N, axis=e)
        k = k + (dp * dn).sum(-1) / np.maximum((dp * dp).sum(-1), 1e-10)
    return k / 2


def oclusion(vestidos, rects, tam, muestras):
    """Cada pieza recibe la sombra del primer aspecto que la usa: se hornea vestida, con todo lo demás de ese aspecto puesto."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    im = bpy.data.images.new("ao", tam, tam, float_buffer=True)
    im.generated_color = (1, 1, 1, 1)
    ma = bpy.data.materials.new("m")
    ma.use_nodes = True
    no = ma.node_tree.nodes.new("ShaderNodeTexImage")
    no.image = im
    ma.node_tree.nodes.active = no
    esc = bpy.context.scene
    esc.render.engine, esc.cycles.device, esc.cycles.samples = "CYCLES", "CPU", muestras
    esc.world = bpy.data.worlds.new("w")
    esc.world.light_settings.distance = .22
    esc.render.bake.margin, esc.render.bake.use_clear = 1, False
    esc.render.threads_mode, esc.render.threads = "FIXED", 4
    suelo = bpy.data.meshes.new("s")
    suelo.from_pydata([(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [], [(0, 1, 2, 3)])
    bpy.context.collection.objects.link(bpy.data.objects.new("s", suelo))
    hechas = set()
    for lista in vestidos:
        nuevas = [q for q in lista if q.nombre not in hechas]
        if not nuevas:
            continue
        hechas |= {q.nombre for q in nuevas}
        resto = [q for q in lista if q not in nuevas]
        obs = [malla("nuevas", generar(nuevas, "horno", rects))]
        obs[0].data.materials.append(ma)
        if resto:
            obs.append(malla("resto", generar(resto, "horno", rects)))
        bpy.ops.object.select_all(action="DESELECT")
        bpy.context.view_layer.objects.active = obs[0]
        obs[0].select_set(True)
        bpy.ops.object.bake(type="AO")
        for o in obs:
            bpy.data.objects.remove(o)
    px = np.empty(tam * tam * 4, np.float32)
    im.pixels.foreach_get(px)
    return px.reshape(tam, tam, 4)[..., 0]


def tangentes(d):
    ob = malla("t", d)
    me = ob.data
    me.calc_tangents()
    nl = len(me.loops)
    tan, sig, nor = np.empty(nl * 3, np.float32), np.empty(nl, np.float32), np.empty(nl * 3, np.float32)
    me.loops.foreach_get("tangent", tan), me.loops.foreach_get("bitangent_sign", sig), me.loops.foreach_get("normal", nor)
    return tan.reshape(-1, 3, 3), sig.reshape(-1, 3), nor.reshape(-1, 3, 3)


def rasterizar(uv, attr, tam):
    out, hay = np.zeros((tam, tam, attr.shape[2])), np.zeros((tam, tam), bool)
    for q, a in zip(uv * tam - .5, attr):
        x0, y0 = np.maximum(np.floor(q.min(0) - 1).astype(int), 0)
        x1, y1 = np.minimum(np.ceil(q.max(0) + 1).astype(int), tam - 1)
        X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        d = (q[1, 0] - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[2, 0] - q[0, 0]) * (q[1, 1] - q[0, 1])
        if abs(d) < 1e-9:
            continue
        b1 = ((X - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[2, 0] - q[0, 0]) * (Y - q[0, 1])) / d
        b2 = ((q[1, 0] - q[0, 0]) * (Y - q[0, 1]) - (X - q[0, 0]) * (q[1, 1] - q[0, 1])) / d
        b0 = 1 - b1 - b2
        dentro = (b0 >= -1e-6) & (b1 >= -1e-6) & (b2 >= -1e-6)
        out[y0:y1 + 1, x0:x1 + 1][dentro] = (b0[..., None] * a[0] + b1[..., None] * a[1] + b2[..., None] * a[2])[dentro]
        hay[y0:y1 + 1, x0:x1 + 1] |= dentro
    return out, hay


def rellenar(a, hay, pasos):
    """Lo que la malla no cubre toma el valor vecino."""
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


TODO = {}                                   # lo que comparten los procesos


def hornear_pieza(i):
    q = TODO["lista"][i]
    rects, dens, ao = (TODO[k] for k in ("rects", "dens", "ao"))
    x, y, an, al = [k * SS for k in rects[q.nombre]]
    mg = MARGEN * SS
    cols, fils = np.arange(x - mg, x + an + mg), np.arange(y - mg, y + al + mg)
    u1, v1 = (cols + .5 - x) / an, (fils + .5 - y) / al
    v0, vf = q.v[0], q.v[-1]
    U, V = np.meshgrid(u1 if q.cerrado else np.clip(u1, 0, 1), np.clip(v0 + v1 * (vf - v0), 0, 1))
    sl = np.s_[fils[0]:fils[-1] + 1, cols[0]:cols[-1] + 1]
    # lo que la malla no cubre (la mitad vacía de los triángulos que cierran en punta, el margen) toma el valor de al lado: de esta pieza
    ref = rellenar(TODO["ref"][sl], TODO["hay"][sl], max(U.shape))
    T, N, S, XYZ = ref[..., :3], ref[..., 3:6], np.where(ref[..., 6:7] >= 0, 1.0, -1.0), ref[..., 7:10]
    U, V = M.corregir(q, U, V, XYZ)
    P = q.sup(U, V, True)
    Nb = normal(q.sup.base, U, V)
    L = pintura.Lienzo(P, U, V, q.sup)
    L.contorno = np.linalg.norm(np.diff(P, axis=1), axis=2).sum(1, keepdims=True) / (cols[-1] - cols[0]) * an
    L.sup_largo = getattr(q.sup, "largo", None) or np.linalg.norm(np.diff(P, axis=0), axis=2).sum(0).mean()
    relieve, pintar = q.pincel
    with np.errstate(all="ignore"):
        relieve(L)
        P2 = P + Nb * L.h[..., None]
        gu, gv = np.gradient(P2, axis=1), np.gradient(P2, axis=0)
        cr = np.cross(gu, gv)
        Nh = unidad(cr)
        malo = ~np.isfinite(Nh).all(-1) | (np.linalg.norm(cr, axis=-1) < 1e-14)
        Nh[malo] = Nb[malo]
        texel = 1 / (dens * q.dens * SS)
        L.cv = np.clip(difuminar(curvatura(P2, Nh), SS) * .0032, -1, 1)
        L.cv_ancha = np.clip(((P - difuminar(P, max(2, int(.006 / texel)))) * Nb).sum(-1) / .0022, -1, 1)
        L.cv_media = np.clip(((P - difuminar(P, max(3, int(.016 / texel)))) * Nb).sum(-1) / .0085, -1, 1)
        L.ao = ao[sl]
        pintar(L)
    cav = np.clip(1 + .55 * np.minimum(L.cv, 0) + .30 * np.minimum(L.cv_ancha, 0), .25, 1)
    t, n_, s = T, N, S
    m = np.stack([unidad(t), unidad(np.cross(n_, t) * s), unidad(n_)], -1)
    det = np.abs(np.linalg.det(m))
    m[det < 1e-3] = np.eye(3)
    ts = np.linalg.solve(m, Nh[..., None])[..., 0]
    ts[det < 1e-3] = [0, 0, 1]
    ts[..., 2] = np.maximum(ts[..., 2], .06)
    orm = np.stack([np.clip(L.ao * cav, 0, 1), np.clip(L.rug, .05, 1), np.clip(L.metal, 0, 1)], -1)
    masc = np.stack([np.clip(k, 0, 1) for k in (L.reino, L.cota, L.tinte)], -1)
    return sl, [np.nan_to_num(k).astype(np.float32) for k in (np.clip(L.color, 0, 1), unidad(ts), orm, masc)]


def reducir(a):
    h, w = a.shape[:2]
    return a if SS == 1 else a.reshape(h // SS, SS, w // SS, SS, *a.shape[2:]).mean((1, 3))


def escribir_png(ruta, a):
    import struct
    import zlib
    a = (np.clip(a, 0, 1)[::-1] * 255 + .5).astype(np.uint8)
    h, w, _ = a.shape
    x = a.reshape(h, -1)
    filas = np.concatenate([np.zeros((h, 1), np.uint8), x], 1)
    trozo = lambda n, d: struct.pack(">I", len(d)) + n + d + struct.pack(">I", zlib.crc32(n + d))
    ruta.write_bytes(b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + trozo(b"IDAT", zlib.compress(filas.tobytes(), 1)) + trozo(b"IEND", b""))


def pintar_todo(lista, vestidos, rects, dens):
    ao = oclusion(vestidos, rects, 512, 24 if RAPIDO else 64)
    decir("oclusión")
    d = generar(lista, "horno", rects)
    der = np.array([not n.endswith("_i") for n in d["noms"]])                  # el lado izquierdo usa la misma textura
    tan, sig, nor = tangentes(d)
    G = TAM * SS
    ref, hay = rasterizar(d["uv"][d["t"][der]], np.concatenate([tan, nor, sig[..., None], d["v"][d["t"]]], -1)[der], G)
    k = G // 512
    ao = rellenar(ao, hay[::k, ::k] & hay[k - 1::k, k - 1::k], 24)
    ao = difuminar(np.kron(difuminar(ao, 1), np.ones((k, k))), k)
    TODO.update(lista=lista, rects=rects, dens=dens, ao=ao, ref=ref, hay=hay)
    color, nmap = np.zeros((G, G, 3)) + [.3, .28, .25], np.zeros((G, G, 3)) + [0, 0, 1.0]
    orm, masc = np.zeros((G, G, 3)) + [1, .8, 0], np.zeros((G, G, 3))
    orden = sorted(range(len(lista)), key=lambda i: -rects[lista[i].nombre][2] * rects[lista[i].nombre][3])
    with multiprocessing.get_context("fork").Pool(4) as grupo:
        for sl, (c, n, o, m) in grupo.imap(hornear_pieza, orden, chunksize=1):
            color[sl], nmap[sl], orm[sl], masc[sl] = c, n, o, m
    nr = reducir(nmap)
    largo = np.linalg.norm(nr, axis=-1)
    orm = reducir(orm)
    orm[..., 1] = np.clip(np.sqrt(orm[..., 1] ** 2 + .35 * (1 - largo)), 0, 1)      # el relieve que se pierde al promediar vuelve como rugosidad
    TRABAJO.mkdir(parents=True, exist_ok=True)
    for n, a in (("color", reducir(color)), ("normal", unidad(nr) * .5 + .5), ("orm", orm), ("mascara", reducir(masc))):
        escribir_png(TRABAJO / f"{NOMBRE}_{n}.png", a)
    decir("texturas")


# ---------------------------------------------------------------- el material, con lo que cambia de una etnia a otra
def material(etnia):
    v3 = lambda c: "Vector3(%s)" % ", ".join(f"{x:.4g}" for x in c)
    lineal = lambda c: [((x + .055) / 1.055) ** 2.4 if x > .04045 else x / 12.92 for x in c]
    pelos = [lineal(c) for c in etnia.PELO]
    pelos = [pelos[i % len(pelos)] for i in range(4)]
    a, b = etnia.TEZ
    lineas = ["[gd_resource type=\"ShaderMaterial\" load_steps=6 format=3]", "", "[ext_resource type=\"Shader\" path=\"res://arte/gente/gente_tropa.gdshader\" id=\"1\"]"]
    lineas += [f"[ext_resource type=\"Texture2D\" path=\"res://arte/gente/{NOMBRE}_{t}.webp\" id=\"{i}\"]" for i, t in enumerate(("color", "normal", "orm", "mascara"), 2)]
    lineas += ["", "[resource]", "shader = ExtResource(\"1\")"]
    lineas += [f"shader_parameter/tex_{t} = ExtResource(\"{i}\")" for i, t in enumerate(("color", "normal", "orm", "mascara"), 2)]
    lineas += ["shader_parameter/relieve = 1.0", f"shader_parameter/tez_clara = {v3(a)}", f"shader_parameter/tez_oscura = {v3(b)}"]
    lineas += [f"shader_parameter/pelo_{i + 1} = {v3(p)}" for i, p in enumerate(pelos)]
    lineas += [f"shader_parameter/con_barba = {etnia.CON_BARBA}", f"shader_parameter/con_bigote = {etnia.CON_BIGOTE}"]
    lineas += ["metadata/maneras = {" + ", ".join(f"\"{a}\": [{', '.join(chr(34) + m + chr(34) for m in v[0])}]" for a, v in etnia.ASPECTOS.items()) + "}", ""]
    (DEST / f"{NOMBRE}.tres").write_text("\n".join(lineas))


def aplanar(x):
    for q in x:
        if isinstance(q, (list, tuple)):
            yield from aplanar(q)
        elif q is not None:
            yield q


def main():
    etnia = importlib.import_module("etnias." + NOMBRE)
    solo = arg[arg.index("--solo") + 1].split(",") if "--solo" in arg else None
    vestidos, por_nombre, lista = {}, {}, []
    for a, (_, piezas) in etnia.ASPECTOS.items():
        if a not in ASPECTOS:
            raise SystemExit(f"{NOMBRE}: no hay un aspecto {a}")
        plano = list(aplanar(piezas))
        for p in plano:
            if por_nombre.setdefault(p.nombre, p) is not p:
                raise SystemExit(f"{NOMBRE}, {a}: hay dos piezas distintas que se llaman {p.nombre}: dale otro nombre a una, o usá la misma")
            if p not in lista:
                lista.append(p)
        vestidos[a] = plano
    if solo:
        vestidos = {a: p for a, p in vestidos.items() if a in solo}
        lista = [p for p in lista if any(p in v for v in vestidos.values())]
    rects, dens = repartir(lista)
    decir(f"{len(lista)} piezas, {dens} texeles por unidad")
    DEST.mkdir(parents=True, exist_ok=True)
    if "--sin-pintar" not in arg:
        pintar_todo(lista, list(vestidos.values()), rects, dens)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    esq = movimientos.esqueleto()
    for a, p in vestidos.items():
        n = []
        for nivel in ("cerca", "lejos"):
            d = generar(p, nivel, rects)
            malla(f"{a}_{nivel}", d, esq)
            n.append(len(d["t"]))
        decir(f"{a}: {n[0]} triángulos de cerca y {n[1]} de lejos")
    bpy.ops.export_scene.gltf(filepath=str(DEST / f"{NOMBRE}.glb"), export_format="GLB", export_animations=False, export_tangents=False, export_yup=True, export_apply=False, export_def_bones=False,
                              export_all_influences=False, export_image_format="NONE")
    material(etnia)
    decir("listo", (DEST / f"{NOMBRE}.glb").stat().st_size // 1024, "KB")


main()
