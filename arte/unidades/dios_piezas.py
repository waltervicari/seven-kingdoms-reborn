"""Lo que comparten los dioses hechos con textura propia (kukulcan.py, isis.py): superficies por fórmula, sus dibujos y el modelo de tres niveles.

    o = D.Cosa("kukulcan")
    o.carta("cuerpo", 0, 448, 1024, 176, (3.6, 1.2), pinta)      # un rectángulo de la textura de 1024, lo que mide de verdad y quién lo pinta
    o.superficie(f, 60, 16, "cuerpo", hueso)                      # f(s, t) -> puntos, s y t de 0 a 1; la carta entera, de lado a lado
    o.pluma(...)                                                  # una pluma suelta
    D.sacar(o, armar, HUESOS, movimientos, paso)                  # armar(o) se llama tres veces: o.nivel 0 de cerca, 1 a la cámara de juego, 2 de lejos

La forma gruesa la hace la malla; escamas, barbas de pluma y teselas son relieve calculado en la misma cuenta que las pinta, así que las tres mallas usan
los mismos dibujos. Deja NOMBRE_color (el alfa: 0 se tiñe del reino, 0,5 no), NOMBRE_normal y NOMBRE_propio (oclusión, rugosidad, metal, y en el alfa: 0 no
hay nada, 0,5 macizo, 1 brilla solo). El color de cada vértice multiplica por dos, y su alfa es la oclusión, como en los edificios (tintes.gdshaderinc).
El hueso AAA_LUZ no mueve nada: dice cuánto brilla (x) y cuánto se deshizo (z) en cada momento; lo lee dios_sol.gdshaderinc. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import struct
import zlib

import bpy
import numpy as np
from mathutils import Euler, Vector
from mathutils.bvhtree import BVHTree

import taller_unidad as T

N = 1024
AIRE = 2                                          # texeles de borde que se pintan de más en cada carta
LUZ = "aaa_luz"
NIVELES = ("cerca", "juego", "lejos")
TOPES = (40000, 10000, 2500)
unidad = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def suave(a, b, x):
    q = np.clip((x - a) / (b - a), 0, 1)
    return q * q * (3 - 2 * q)


def mezcla(a, b, k):
    k = np.asarray(k)[..., None]
    return np.asarray(a, float) * (1 - k) + np.asarray(b, float) * k


def tabla(s, *puntos):
    """Una curva suave (monótona a trozos) por (s, valor)."""
    x, y = np.array(puntos, float).T
    s = np.clip(s, x[0], x[-1])
    i = np.clip(np.searchsorted(x, s, side="right") - 1, 0, len(x) - 2)
    d = np.diff(y) / np.diff(x)
    m = np.concatenate([[d[0]], np.where(d[:-1] * d[1:] > 0, 2 * d[:-1] * d[1:] / np.where(d[:-1] + d[1:] == 0, 1, d[:-1] + d[1:]), 0), [d[-1]]])
    h = x[i + 1] - x[i]
    q = (s - x[i]) / h
    return y[i] * (1 + 2 * q) * (1 - q) ** 2 + h * m[i] * q * (1 - q) ** 2 + y[i + 1] * q * q * (3 - 2 * q) + h * m[i + 1] * q * q * (q - 1)


# ---------- azar repetible
def dado(i, j, s=0):
    h = (np.asarray(i).astype(np.int64) * 374761393 + np.asarray(j).astype(np.int64) * 668265263 + s * 982451653) & 0x7fffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0x7fffffff
    return ((h ^ (h >> 16)) & 0xffff) / 65535.0


def ruido(x, y, s=0, n=4):
    r, a, tot = 0, .5, 0
    for k in range(n):
        u, v = x * 2 ** k, y * 2 ** k
        i, j = np.floor(u), np.floor(v)
        fx, fy = u - i, v - j
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        q = (dado(i, j, s + k) * (1 - fx) + dado(i + 1, j, s + k) * fx) * (1 - fy) + (dado(i, j + 1, s + k) * (1 - fx) + dado(i + 1, j + 1, s + k) * fx) * fy
        r, tot, a = r + a * q, tot + a, a / 2
    return r / tot


# ---------- dibujos: devuelven (altura de 0 a 1, un número al azar por pieza, qué tan adentro está, a lo largo)
def escamas(x, y, largo=1.7, ancho=.62, punta=1.6, ciclo=None):
    """Encimadas como tejas, una por unidad en y y en x: la punta libre mira a +x. ciclo = cuántas entran en y antes de repetirse."""
    alto, cual, dentro, va = (np.zeros_like(x) for _ in range(4))
    for d in (0, 1, 2):                                        # la de más adelante tapa a la de atrás
        i = np.floor(x) - d
        q = (x - i) / largo
        yy = y - .5 * np.mod(i, 2)
        j = np.round(yy)
        a = np.abs(yy - j) / ancho
        borde = 1 - np.clip(q, 0, 1.2) ** (punta * 2) - a ** 2
        ok = (q >= 0) & (borde > 0)
        h = (.25 + .75 * np.clip(q, 0, 1)) * np.sqrt(np.clip(borde, 0, 1)) ** .55 - .12 * a ** 2
        jj = np.mod(j, ciclo) if ciclo else j
        alto, cual, dentro, va = np.where(ok, h, alto), np.where(ok, dado(i, jj, 5), cual), np.where(ok, borde, dentro), np.where(ok, q, va)
    return np.clip(alto, 0, 1), cual, dentro, va


def teselas(x, y, s=3, junta=.09):
    """Mosaico de piedritas, una por unidad. Devuelve (altura, azar, junta de 0 a 1)."""
    i0, j0 = np.floor(x), np.floor(y)
    d1, d2, cual = np.full_like(x, 9.), np.full_like(x, 9.), np.zeros_like(x)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            i, j = i0 + a, j0 + b
            px, py = i + .5 + (dado(i, j, s) - .5) * .62, j + .5 + (dado(i, j, s + 1) - .5) * .62
            d = np.maximum(np.abs(x - px), np.abs(y - py)) * .6 + np.hypot(x - px, y - py) * .4
            menor = d < d1
            d2 = np.where(menor, d1, np.minimum(d2, d))
            cual = np.where(menor, dado(i, j, s + 2), cual)
            d1 = np.where(menor, d, d1)
    k = suave(junta * .4, junta * 1.7, d2 - d1)
    return k * (.8 + .2 * cual), cual, 1 - k


def pluma_dibujo(S, Q, barbas=52, largo_punta=.42):
    """Una pluma con el cañón a lo largo de S; Q de -1 a 1 de lado a lado. Devuelve (claro, altura, hay)."""
    a = np.abs(Q)
    v = S * barbas - a * barbas * .16
    hebra = .5 + .5 * np.cos(2 * np.pi * v)
    grupo = ruido(v / 5 + (Q > 0) * 40, a * 1.5, 11, 3)
    fino = ruido(v * 1.5, a * 5 + (Q > 0) * 9, 12, 2)
    can = np.exp(-(Q / .055) ** 2)
    claro = .74 + .17 * hebra + .50 * (grupo - .5) + .22 * (fino - .5) + .16 * can - .10 * a
    borde = 1 - .55 * suave(.55, .95, grupo) * suave(.30, 1.0, a) - .14 * hebra * suave(.6, 1, a)       # las barbas que se abren
    punta = np.clip((1 - S) / largo_punta, 0, 1) ** .62
    base = np.clip(.16 + 1.6 * np.clip(S, 0, 1) ** .75, 0, 1)
    hay = a < np.minimum(punta, base) * borde
    return claro * (1 - .15 * can), .5 * hebra * (1 - a) + 1.5 * can + .7 * (1 - a), hay


def liso(S, Q, color, **k):
    return dict(color=np.broadcast_to(np.asarray(color, float), S.shape + (3,)), **k)


# ---------- la cosa
class Cosa:
    def __init__(s, nombre, semilla=1):
        s.nombre, s.cartas, s.nivel, s.r = nombre, {}, 0, np.random.default_rng(semilla)
        s.semilla = semilla
        s.nueva()

    def nueva(s):
        s.P, s.Nn, s.UV, s.C, s.W, s.T, s.dos, s.base = [], [], [], [], [], [], [], 0
        s.r = np.random.default_rng(s.semilla)

    def carta(s, nombre, x, y, w, h, mide, pinta):
        """Un rectángulo de la textura (en píxeles, y hacia abajo), cuánto mide de verdad, y pinta(S, T) -> dict(color sRGB, alto en casilleros, rug, metal, reino, luz, hay, oc)."""
        assert x + w <= N and y + h <= N, nombre
        for otra, (a, b, c, d, *_ ) in s.cartas.items():
            assert x >= a + c or a >= x + w or y >= b + d or b >= y + h, f"{nombre} pisa a {otra}"
        s.cartas[nombre] = (x, y, w, h, mide, pinta)

    def uv(s, carta, S, Q):
        x, y, w, h, *_ = s.cartas[carta]
        return np.stack([(x + AIRE + S * (w - 2 * AIRE)) / N, (y + AIRE + Q * (h - 2 * AIRE)) / N], -1)

    def malla(s, P, Nn, UV, T, hueso, tono=(1, 1, 1), reino=False, dos=False, S=None, Q=None):
        """Lo que sale de cualquier otro lado: puntos, normales, uv y triángulos. hueso = un nombre, un dict, una lista de dicts o f(P, S, Q) -> lista de dicts."""
        P = np.asarray(P, float).reshape(-1, 3)
        n = len(P)
        W = hueso(P, S, Q) if callable(hueso) else hueso if isinstance(hueso, list) else [({hueso: 1.0} if isinstance(hueso, str) else hueso)] * n
        assert len(W) == n
        s.P.append(P)
        s.Nn.append(unidad(np.asarray(Nn, float).reshape(-1, 3)))
        s.UV.append(np.asarray(UV, float).reshape(-1, 2))
        s.C.append(np.concatenate([np.broadcast_to(np.asarray(tono, float), (n, 3)), np.broadcast_to(np.asarray(reino, float).reshape(-1, 1), (n, 1))], 1))
        s.dos.append(np.full(n, dos))
        s.W += W
        s.T.append(np.asarray(T, int).reshape(-1, 3) + s.base)
        s.base += n

    def superficie(s, f, nu, nv, carta, hueso, en=(0, 1, 0, 1), us=None, afuera=None, **k):
        """f(S, Q) -> puntos. en = qué parte de la carta usa. us = los cortes a lo largo, si no son parejos. afuera = un punto o f(P): para dónde miran las caras."""
        su = np.linspace(0, 1, nu + 1) if us is None else np.asarray(us, float)
        S, Q = np.meshgrid(su, np.linspace(0, 1, nv + 1), indexing="ij")
        P = f(S, Q)
        e = 1.5e-3
        a, b = f(np.clip(S + e, 0, 1), Q) - f(np.clip(S - e, 0, 1), Q), f(S, np.clip(Q + e, 0, 1)) - f(S, np.clip(Q - e, 0, 1))
        Nn = unidad(np.cross(a, b))
        malas = np.linalg.norm(np.cross(a, b), axis=-1) < 1e-10
        if malas.any():
            Nn[malas] = 0
            vec = sum(np.roll(Nn, d, x) for d in (-1, 1) for x in (0, 1))
            Nn[malas] = unidad(vec[malas])
        m = len(su)
        i = (np.arange(m - 1)[:, None] * (nv + 1) + np.arange(nv)[None]).ravel()
        q = np.stack([i, i + nv + 1, i + nv + 2, i, i + nv + 2, i + 1], 1).reshape(-1, 3)
        F = P.reshape(-1, 3)
        medio = F.mean(0) if afuera is None else np.asarray(afuera(F) if callable(afuera) else afuera)
        if np.sum(Nn.reshape(-1, 3) * (F - medio)) < 0:
            Nn, q = -Nn, q[:, ::-1]
        area = np.linalg.norm(np.cross(F[q[:, 1]] - F[q[:, 0]], F[q[:, 2]] - F[q[:, 0]]), axis=1)
        q = q[area > 1e-9]
        s.malla(F, Nn, s.uv(carta, en[0] + S * (en[1] - en[0]), en[2] + Q * (en[3] - en[2])), q, hueso, S=S.ravel(), Q=Q.ravel(), **k)

    def tubo(s, puntos, radios, nu, nv, carta, hueso, en=(0, 1, 0, 1), chato=1.0, arriba=(0, 0, 1), **k):
        """Un tubo por una curva. radios: uno por punto. Q = 0 es abajo y da la vuelta."""
        c = np.asarray(puntos, float)
        x = np.linspace(0, 1, len(c))
        eje = lambda u: np.stack([tabla(u, *zip(x, c[:, j])) for j in range(3)], -1)
        rad = lambda u: tabla(u, *zip(x, radios))

        def f(S, Q):
            t = unidad(eje(np.clip(S + .01, 0, 1)) - eje(np.clip(S - .01, 0, 1)))
            l = unidad(np.cross(t, np.asarray(arriba, float)))
            h = np.cross(l, t)
            g = 2 * np.pi * Q
            return eje(S) + (l * np.sin(g)[..., None] - h * np.cos(g)[..., None] * chato) * rad(S)[..., None]
        s.superficie(f, nu, nv, carta, hueso, en, afuera=lambda F: np.repeat(eje(np.linspace(0, 1, nu + 1)), nv + 1, 0), **k)

    def pluma(s, raiz, va, cara, largo, ancho, carta, hueso, tonos=((1, 1, 1),), reino=0, curva=.0, tramos=4, techo=.18, lado=0.0, punta=1.0):
        """Una pluma suelta: nace en raiz, va para allá y su cara mira a cara. curva = cuánto se dobla hacia atrás de la cara (en largos); lado = cuánto se tuerce de costado.
        tonos = por cuánto se multiplica el dibujo, de la raíz a la punta. reino = desde qué parte del largo (1: nada; 0: entera), si es que se tiñe. techo = cuán a dos aguas es."""
        raiz, va, cara = (np.asarray(q, float) for q in (raiz, va, cara))
        va = unidad(va)
        cara = unidad(cara - va * (cara @ va))
        l = np.cross(va, cara)
        u = np.linspace(0, 1, tramos + 1)
        centro = raiz + np.outer(u, va) * largo - np.outer(u ** 2, cara) * curva * largo + np.outer(u ** 2, l) * lado * largo
        t = unidad(np.gradient(centro, axis=0))
        ll = unidad(np.cross(t, cara))
        nn = np.cross(ll, t)
        cols = (-1, 0, 1) if techo and s.nivel == 0 else (-1, 1)
        P, NN, UV, C = [], [], [], []
        tn = np.asarray(tonos, float) ** 2.2                       # se dicen como se ven, y el sombreador multiplica en luz lineal
        for q in cols:
            P.append(centro + ll * q * ancho / 2 - nn * abs(q) * techo * ancho / 2)
            NN.append(nn + ll * q * .35)
            UV.append(s.uv(carta, u, np.full_like(u, .5 + q / 2)))
            C.append(np.stack([np.interp(u * (len(tn) - 1), range(len(tn)), tn[:, j]) for j in range(3)], 1) if len(tn) > 1 else np.repeat(tn, len(u), 0))
        m, c = len(u), len(cols)
        P, NN, UV, C = (np.stack(q, 1).reshape(m * c, -1) for q in (P, NN, UV, C))
        i = (np.arange(m - 1)[:, None] * c + np.arange(c - 1)[None]).ravel()
        F = np.stack([i, i + c, i + c + 1, i, i + c + 1, i + 1], 1).reshape(-1, 3)
        W = hueso(P, np.repeat(u, c), None) if callable(hueso) else hueso
        s.malla(P, NN, UV, F[:, ::-1], W, tono=C, reino=np.repeat(u, c) >= reino if reino is not None and reino < 1 else False, dos=True)

    def triangulos(s):
        return sum(len(t) for t in s.T)

    # ---------- la oclusión y el objeto de Blender
    def _objeto(s, nombre, esq, rayos):
        P, Nn, UV, C, Tr, dos = (np.concatenate(q) for q in (s.P, s.Nn, s.UV, s.C, s.T, s.dos))
        arbol = BVHTree.FromPolygons([Vector(p) for p in P], Tr.tolist())
        g = np.random.default_rng(7)
        z = np.sqrt(1 - (np.arange(rayos) + .5) / rayos)
        a = np.arange(rayos) * 2.39996
        rad = np.sqrt(1 - z * z)
        oc = np.zeros(len(P))
        for i in range(len(P)):
            n = Nn[i]
            t = unidad(np.cross(n, (0, 0, 1) if abs(n[2]) < .9 else (1, 0, 0)))
            b = np.cross(n, t)
            k = a + g.random() * 6.28
            d = t * (rad * np.cos(k))[:, None] + b * (rad * np.sin(k))[:, None] + n * z[:, None]
            de = Vector(P[i] + n * .012)
            for v in d:
                h = arbol.ray_cast(de, Vector(v), .55)[3]
                oc[i] += 1 if h is None else min(1, h / .55) ** .8
        oc = np.clip(oc / rayos, 0, 1)
        oc = np.where(dos, .25 + .75 * oc, oc)
        me = bpy.data.meshes.new(nombre)
        me.from_pydata([tuple(p) for p in P], [], Tr.tolist())
        idx = Tr.ravel()
        uv = UV[idx].copy()
        uv[:, 1] = 1 - uv[:, 1]
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv.astype(np.float32).ravel())
        me.uv_layers.new(name="Propio").data.foreach_set("uv", uv.astype(np.float32).ravel())
        col = me.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="POINT")
        k = np.empty((len(P), 4), np.float32)
        k[:, :3] = np.clip(C[:, :3] * .5, 0, 1)
        k[:, 3] = oc * .45 + C[:, 3] * .55
        col.data.foreach_set("color", k.ravel())
        me.color_attributes.active_color = col
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        assert not me.validate(clean_customdata=False), f"{nombre}: malla con caras repetidas"
        me.normals_split_custom_set_from_vertices([tuple(q) for q in Nn])
        m = bpy.data.materials.get("dios") or bpy.data.materials.new("dios")
        me.materials.append(m)
        ob = bpy.data.objects.new(nombre, me)
        bpy.context.collection.objects.link(ob)
        por = {}
        for i, w in enumerate(s.W):
            w = sorted(((v, h) for h, v in w.items() if v > .004), reverse=True)[:4]
            tot = sum(v for v, _ in w)
            for v, h in w:
                por.setdefault((h, round(v / tot, 3)), []).append(i)
        for h in esq.data.bones.keys():
            ob.vertex_groups.new(name=h)
        for (h, v), ids in por.items():
            ob.vertex_groups[h].add(ids, v, "REPLACE")
        ob.parent = esq
        ob.modifiers.new("esqueleto", "ARMATURE").object = esq

    # ---------- las texturas
    def pintar(s):
        color, normal, propio = np.zeros((N, N, 4)), np.zeros((N, N, 3)), np.zeros((N, N, 4))
        color[..., :3], color[..., 3], normal[:], propio[:] = .3, .5, (.5, .5, 1), (1, .8, 0, .5)
        for nombre, (x, y, w, h, mide, pinta) in s.cartas.items():
            Q, S = np.meshgrid((np.arange(h) + .5 - AIRE) / (h - 2 * AIRE), (np.arange(w) + .5 - AIRE) / (w - 2 * AIRE), indexing="ij")
            d = pinta(S, Q)
            uno = lambda k, v: np.broadcast_to(np.asarray(d.get(k, v), float), S.shape)
            z = slice(y, y + h), slice(x, x + w)
            alto = uno("alto", 0)
            gx = np.gradient(alto, axis=1) * (w - 2 * AIRE) / mide[0]
            gy = np.gradient(alto, axis=0) * (h - 2 * AIRE) / mide[1]
            n = np.stack([-gx, gy, np.ones_like(gx)], -1)
            if "normal" in d:                      # la cara ya trae el suyo
                n[..., :2] += d["normal"][..., :2] / np.maximum(d["normal"][..., 2:], .2)
            n = unidad(n)
            normal[z] = n * .5 + .5
            color[z] = np.concatenate([np.clip(d["color"], 0, 1), (.5 - .5 * uno("reino", 0))[..., None]], -1)
            hay = uno("hay", 1) > .5
            color[..., 3][z] = np.where(uno("pinta", 0) > .5, 1.0, color[..., 3][z])      # la que se tiñe donde lo dice el vértice
            propio[z] = np.stack([np.clip(uno("oc", 1), 0, 1), np.clip(uno("rug", .7), .05, 1), np.clip(uno("metal", 0), 0, 1), np.where(hay, .5 + .5 * np.clip(uno("luz", 0), 0, 1), 0)], -1)
        T.lienzo.SALIDA.mkdir(parents=True, exist_ok=True)
        for que, a in (("color", color), ("normal", normal), ("propio", propio)):
            guardar(T.lienzo.SALIDA / f"{s.nombre}_{que}.png", a)


def guardar(ruta, a):
    """PNG de 8 bits, sin pasar por Blender: siempre los mismos bytes."""
    q = np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)
    h, w, c = q.shape
    filas = np.concatenate([np.zeros((h, 1), np.uint8), q.reshape(h, w * c)], 1).tobytes()
    parte = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
    ruta.write_bytes(b"\x89PNG\r\n\x1a\n" + parte(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {3: 2, 4: 6}[c], 0, 0, 0)) + parte(b"IDAT", zlib.compress(filas, 6)) + parte(b"IEND", b""))


# ---------- huesos y movimiento
def cadena(huesos, donde):
    """Para lo que se dobla a lo largo: hueso i manda alrededor de s = donde[i], y entre uno y otro se reparten. Devuelve f(P, S, Q)."""
    def f(P, S, Q):
        r = []
        for u in S:
            i = int(np.clip(np.searchsorted(donde, u) - 1, 0, len(donde) - 2))
            q = float(suave(donde[i], donde[i + 1], u))
            r.append({huesos[i]: 1 - q, huesos[i + 1]: q} if huesos[i] != huesos[i + 1] else {huesos[i]: 1.0})
        return r
    return f


def _pose(p):
    giro, va, talla = (0, 0, 0), (0, 0, 0), (1, 1, 1)
    if p is not None:
        if isinstance(p[0], (tuple, list)):
            giro, va, talla = (*p, talla)[:3] if len(p) == 2 else p
        else:
            giro = p
    if not isinstance(talla, (tuple, list)):
        talla = (talla,) * 3
    return Euler([math.radians(g) for g in giro], "XYZ").to_quaternion(), Vector(va), Vector(talla)


def _mover(esq, movimientos):
    bpy.context.scene.render.fps = T.FPS
    esq.animation_data_create()
    nombres = [b.name for b in esq.data.bones]
    for nombre, (dura, f) in movimientos.items():
        n = round(dura * T.FPS)
        assert abs(n / T.FPS - dura) < 1e-6, f"{nombre}: {dura} s no son cuadros enteros de un treintavo"
        poses = [f(i / n, i / T.FPS) for i in range(n + 1)]
        act = bpy.data.actions.new(nombre)
        act.use_fake_user = True
        for p in poses:
            assert not set(p) - set(nombres), f"{nombre}: no hay ningún hueso {set(p) - set(nombres)}"
        for h in nombres:
            q = [_pose(p.get(h)) for p in poses]
            if nombre.endswith("-loop"):
                assert abs(q[0][0].dot(q[-1][0])) > .9999 and (q[0][1] - q[-1][1]).length < .004, f"{nombre}: {h} no termina donde empezó"
            giros = []
            for g, _, _ in q:
                giros.append(-g if giros and giros[-1].dot(g) < 0 else g)
            for ruta, vals, reposo in (("rotation_quaternion", np.array(giros), None), ("location", np.array([x[1] for x in q]), 0), ("scale", np.array([x[2] for x in q]), 1)):
                if reposo is not None and np.abs(vals - reposo).max() < 1e-6:
                    continue
                for c in range(vals.shape[1]):
                    fc = act.fcurves.new(f'pose.bones["{h}"].{ruta}', index=c, action_group=h)
                    fc.keyframe_points.add(len(vals))
                    fc.keyframe_points.foreach_set("co", np.stack([np.arange(len(vals)), vals[:, c]], 1).ravel())
                    fc.keyframe_points.foreach_set("interpolation", [1] * len(vals))
                    fc.update()
        esq.animation_data.action = act
    esq.animation_data.action = None


TRES = '''[gd_resource type="ShaderMaterial" load_steps=5 format=3]

[ext_resource type="Shader" path="res://arte/unidades/dios_sol_tropa.gdshader" id="1"]
[ext_resource type="Texture2D" path="res://arte/unidades/{0}_color.webp" id="2"]
[ext_resource type="Texture2D" path="res://arte/unidades/{0}_normal.webp" id="3"]
[ext_resource type="Texture2D" path="res://arte/unidades/{0}_propio.webp" id="4"]

[resource]
shader = ExtResource("1")
shader_parameter/atlas_color = ExtResource("2")
shader_parameter/atlas_normal = ExtResource("3")
shader_parameter/propio = ExtResource("4")
{1}metadata/paso = {2:g}
'''


def sacar(o, armar, huesos, movimientos, paso, rayos=48, **parametros):
    """parametros = los del sombreador (dios_sol.gdshaderinc) que cambian, ya escritos como en un .tres."""
    import os
    rayos = 8 if os.environ.get("BORRADOR") else rayos
    T.malla.limpiar()
    esq = T._esqueleto({LUZ: ((0, 0, 0), None), **huesos})
    for k, nivel in enumerate(NIVELES):
        o.nivel = k
        o.nueva()
        armar(o)
        n = o.triangulos()
        P = np.concatenate(o.P)
        print(f"{o.nombre}, {nivel}: {n} triángulos de {TOPES[k]}{'   OJO: se pasa' if n > TOPES[k] else ''}; mide {np.round(np.ptp(P, 0), 2)}, de {np.round(P.min(0), 2)} a {np.round(P.max(0), 2)}", flush=True)
        o._objeto(nivel, esq, rayos)
    _mover(esq, movimientos)
    T.SALIDA.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(T.SALIDA / f"{o.nombre}.glb"), export_format="GLB", export_yup=True, export_apply=False, export_normals=True, export_tangents=False,
                              export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_materials="EXPORT", export_image_format="NONE",
                              export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True, export_optimize_animation_size=True,
                              export_def_bones=False, export_all_influences=False, export_morph=False, export_extras=False)
    o.pintar()
    (T.SALIDA / f"{o.nombre}.tres").write_text(TRES.format(o.nombre, "".join(f"shader_parameter/{k} = {v}\n" for k, v in parametros.items()), paso))
