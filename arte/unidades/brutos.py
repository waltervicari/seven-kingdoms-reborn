"""El taller de los monstruos con cuerpo de hombre: doink, droog, ick y karrotten.

El cuerpo sale de MakeHuman (arte/personas/cuerpo.py), con otras proporciones y otra cara; lo demás (orejas, colmillos, escamas, ropa, armas) se esculpe acá con
cuentas. Todo se hornea en texturas propias de 1024: la forma grande, y encima arrugas, poros, escamas o fibras de verdad en el relieve.

    import brutos as B
    b = B.Bruto("ick", dict(edad=.8, musculo=.5, rasgos={...}), esculpir=cara, proporciones={"cabeza": 1.5, "muslo": (.8, 1.1)}, alto=1.0)
    b.sumar(B.Pieza("cuerpo", b.piel(), pintar=piel, tris=(7000, 2100, 700), en=B.CUERPO))
    b.sumar(B.Pieza("daga", malla, pintar=hierro, tris=(...), en=(x, y, ancho, alto)))
    b.sacar({"quieto-loop": (3, quieto), ...}, paso=.7)

Unidades: adentro de un guion la persona de MakeHuman mide 1 y mira a -Y, y su derecha (_d) es -X; `sacar` lo lleva a casilleros. Los movimientos usan
arte/personas/pose.py, con el esqueleto ya cambiado: se importa recién cuando el cuerpo está hecho (b.pose).
Todo en numpy y sin Cycles: dos corridas dan los mismos archivos. 7k-moderno. GPL-3.0-or-later.
"""
import json
import os
import pathlib
import struct
import sys

sys.dont_write_bytecode = True
AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path[:0] = [str(AQUI), str(RAIZ / "arte/personas")]

import numpy as np  # noqa: E402
import esqueleto as E  # noqa: E402
import malla as M  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

BORRADOR = bool(os.environ.get("BORRADOR"))
SALIDA, PNG = RAIZ / "frente3d/arte/unidades", RAIZ / ".sk/unidades"
TAM, SS, FPS = 1024, 1 if BORRADOR else 2, 30
NIVELES = ("cerca", "juego", "lejos")
V3 = lambda *a: np.array(a, float)
unidad = M.unidad


# ---------------------------------------------------------------- ruido, en numpy y siempre igual
def _azar(i, j, k, s):
    n = (i.astype(np.int64) * 374761393 + j.astype(np.int64) * 668265263 + k.astype(np.int64) * 2147483647 + int(s) * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = ((n ^ (n >> 16)) * 2246822519) & 0xFFFFFFFF
    return ((n ^ (n >> 15)) & 0xFFFFFF) / 0xFFFFFF


def ruido(P, f, s=0):
    """De -1 a 1. f: vueltas por unidad (un número, o uno por eje)."""
    q = P * f + 100.0
    i = np.floor(q)
    t = q - i
    t = t * t * t * (t * (t * 6 - 15) + 10)
    i = i.astype(np.int64)
    r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                r = r + _azar(i[:, 0] + a, i[:, 1] + b, i[:, 2] + c, s) * (t[:, 0] if a else 1 - t[:, 0]) * (t[:, 1] if b else 1 - t[:, 1]) * (t[:, 2] if c else 1 - t[:, 2])
    return r * 2 - 1


def nubes(P, f, vueltas=4, s=0):
    r, k, t = 0, 1.0, 0
    for i in range(vueltas):
        r, t = r + ruido(P, np.asarray(f, float) * 2 ** i, s + i * 17) * k, t + k
        k *= .5
    return r / t


def celdas(P, f, s=0, desorden=.8):
    """Escamas, grietas, empedrado: (distancia al centro de su celda, distancia al borde, un número de 0 a 1 propio de la celda)."""
    q = P * f + 100.0
    i0 = np.floor(q).astype(np.int64)
    d1, d2, cual = np.full(len(P), 9.0), np.full(len(P), 9.0), np.zeros(len(P))
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for c in (-1, 0, 1):
                i = i0 + [a, b, c]
                h = [_azar(i[:, 0], i[:, 1], i[:, 2], s + k) for k in range(3)]
                d = np.sqrt(sum((i[:, k] + .5 + (h[k] - .5) * desorden - q[:, k]) ** 2 for k in range(3)))
                cerca = d < d1
                d2 = np.where(cerca, d1, np.minimum(d2, d))
                cual = np.where(cerca, h[0], cual)
                d1 = np.where(cerca, d, d1)
    return d1, d2 - d1, cual


def paso(a, b, x):
    """De 0 a 1 entre a y b, suave; al revés si b < a."""
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mezcla(a, b, k):
    k = np.asarray(k, float)
    k = k[:, None] if k.ndim == 1 else k
    return np.asarray(a, float) * (1 - k) + np.asarray(b, float) * k


def hexa(c):
    return np.array([int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)])


# ---------------------------------------------------------------- esculpir: todo recibe puntos y devuelve puntos, así los ojos siguen a la cara
def empujar(P, centro, radio, va, espejo=True):
    """Corre lo que está cerca de centro. radio: uno, o uno por eje."""
    P = P.copy()
    for s in (1, -1) if espejo and abs(centro[0]) > 1e-6 else (1,):
        k = np.exp(-(((P - np.array(centro) * [s, 1, 1]) / radio) ** 2).sum(1))
        P += k[:, None] * np.array(va, float) * [s, 1, 1]
    return P


def agrandar(P, centro, radio, cuanto, espejo=True):
    P = P.copy()
    for s in (1, -1) if espejo and abs(centro[0]) > 1e-6 else (1,):
        c = np.array(centro) * [s, 1, 1]
        k = np.exp(-(((P - c) / radio) ** 2).sum(1))
        P += k[:, None] * (P - c) * (np.asarray(cuanto, float) - 1)
    return P


# ---------------------------------------------------------------- mallas sueltas: dict(V, T, UV) con las UV de 0 a 1
def grilla(P, cierra_u=False, dentro=False):
    """De una grilla de puntos (filas, columnas, 3). cierra_u: la última columna se une con la primera. dentro: del revés."""
    f, c = P.shape[:2]
    q = np.concatenate([P, P[:, :1]], 1) if cierra_u else P
    cc = q.shape[1]
    idx = np.arange(f)[:, None] * c + (np.arange(cc) % c)
    uv = np.stack(np.meshgrid(np.arange(cc) / (cc - 1), np.arange(f) / (f - 1)), -1)
    a, b, d, e = (idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1])
    ua, ub, ud, ue = (uv[:-1, :-1], uv[:-1, 1:], uv[1:, 1:], uv[1:, :-1])
    T = np.concatenate([np.stack([a, b, d], -1).reshape(-1, 3), np.stack([a, d, e], -1).reshape(-1, 3)])
    UV = np.concatenate([np.stack([ua, ub, ud], -2).reshape(-1, 3, 2), np.stack([ua, ud, ue], -2).reshape(-1, 3, 2)])
    if dentro:
        T, UV = T[:, ::-1], UV[:, ::-1]
    m = dict(V=P.reshape(-1, 3).astype(float), T=T, UV=UV)
    d = m["V"][m["T"]]
    ok = np.linalg.norm(np.cross(d[:, 1] - d[:, 0], d[:, 2] - d[:, 0]), axis=1) > 1e-12
    return dict(m, T=T[ok], UV=UV[ok])


def tela(P, grueso=.004, cierra_u=False):
    """Una lámina con sus dos caras (el sombreador no dibuja el revés); las dos usan la misma parte de la textura."""
    g = grilla(P, cierra_u)
    n = M.normales(g["V"], g["T"])
    r = dict(V=np.concatenate([g["V"] + n * grueso / 2, g["V"] - n * grueso / 2]), T=np.concatenate([g["T"], g["T"][:, ::-1] + len(g["V"])]), UV=np.concatenate([g["UV"], g["UV"][:, ::-1]]))
    r["pinta"] = np.arange(len(r["T"])) < len(g["T"])            # el revés no se pinta: usa lo del derecho
    r["N"] = np.concatenate([n, -n])
    return r


def tubo(eje, radios, lados=10, tapas=True, achata=1.0, arriba=(0, 0, 1), forma=None):
    """Un caño por esos puntos. radios: uno por punto. achata: cuánto mide para el lado de `arriba`, contra el otro. forma(angulo, i) multiplica el radio."""
    eje = np.asarray(eje, float)
    n = len(eje)
    radios = np.broadcast_to(np.asarray(radios, float), (n,))
    d = unidad(np.gradient(eje, axis=0))
    a = np.asarray(arriba, float)
    marcos = []
    for i in range(n):
        u = a - d[i] * (a @ d[i])
        if np.linalg.norm(u) < 1e-3:
            u = np.cross(d[i], [1, 0, 0]) if abs(d[i][0]) < .9 else np.cross(d[i], [0, 1, 0])
        a = unidad(u)
        marcos.append((np.cross(a, d[i]), a))
    th = np.arange(lados) / lados * 2 * np.pi
    P = np.array([[eje[i] + (x * np.cos(t) + y * np.sin(t) * achata) * radios[i] * (forma(t, i) if forma else 1) for t in th] for i, (x, y) in enumerate(marcos)])
    if tapas:
        P = np.concatenate([np.repeat(eje[:1, None], lados, 1), P, np.repeat(eje[-1:, None], lados, 1)])
    m = grilla(P, True)
    q = m["V"][m["T"]]
    if np.einsum("ij,ij->i", q[:, 0] - eje.mean(0), np.cross(q[:, 1] - eje.mean(0), q[:, 2] - eje.mean(0))).sum() < 0:
        m = dict(m, T=m["T"][:, ::-1], UV=m["UV"][:, ::-1])      # que mire para afuera
    return m


def curva(puntos, n):
    """n puntos por una curva suave que pasa por esos."""
    p = np.asarray(puntos, float)
    k = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    m = np.gradient(p, k, axis=0) if len(p) > 2 else np.repeat((p[1:] - p[:1]) / k[-1], 2, 0)
    t = np.linspace(0, k[-1], n)
    i = np.clip(np.searchsorted(k, t, side="right") - 1, 0, len(p) - 2)
    h = (k[i + 1] - k[i])[:, None]
    x = ((t - k[i]) / h[:, 0])[:, None]
    return (1 + 2 * x) * (1 - x) ** 2 * p[i] + x * (1 - x) ** 2 * h * m[i] + x * x * (3 - 2 * x) * p[i + 1] + x * x * (x - 1) * h * m[i + 1]


def garra(base, punta, sube, r, lados=7, n=6):
    """Una uña, un colmillo o un cuerno: de base a punta, arqueado para `sube`."""
    base, punta, sube = (np.asarray(q, float) for q in (base, punta, sube))
    t = np.linspace(0, 1, n)
    eje = base + (punta - base) * t[:, None] + sube * (4 * t * (1 - t))[:, None]
    return tubo(eje, r * (1 - t) ** .75 + r * .03, lados)


def bola(c, r, lados=16, filas=10, frente=(0, -1, 0)):
    """El ojo: la v va del frente (0) a atrás (1)."""
    f = unidad(np.asarray(frente, float))
    x = unidad(np.cross(f, [0, 0, 1]))
    z = np.cross(x, f)
    fi, th = np.linspace(0, np.pi, filas), np.arange(lados) / lados * 2 * np.pi
    P = np.array([[np.asarray(c) + r * (f * np.cos(a) + (x * np.cos(t) + z * np.sin(t)) * np.sin(a)) for t in th] for a in fi])
    m = grilla(P, True)
    n = np.cross(m["V"][m["T"][:, 1]] - m["V"][m["T"][:, 0]], m["V"][m["T"][:, 2]] - m["V"][m["T"][:, 0]])
    if ((m["V"][m["T"]].mean(1) - c) * n).sum() < 0:
        m = dict(m, T=m["T"][:, ::-1], UV=m["UV"][:, ::-1])
    return m


def juntar(*ms):
    """Varias en una, cada una con sus UV."""
    ms = [dict(m, N=m.get("N", M.normales(m["V"], m["T"]))) for m in ms]
    return dict(M.juntar(ms), pinta=np.concatenate([m.get("pinta", np.ones(len(m["T"]), bool)) for m in ms]))


def en_cuadro(m, x, y, w, h):
    """Las UV de esa malla, llevadas a una parte del cuadro de su pieza (de 0 a 1)."""
    return dict(m, UV=m["UV"] * [w, h] + [x, y])


def espejar(m):
    """Del lado derecho al izquierdo, con las mismas UV. Los pesos, si trae, cambian de lado."""
    r = dict(m, V=m["V"] * [-1, 1, 1], T=m["T"][:, ::-1], UV=m["UV"][:, ::-1])
    if "N" in m:
        r["N"] = m["N"] * [-1, 1, 1]
    if "W" in m:
        r["W"] = m["W"][:, _otro_lado()]
    return r


def _otro_lado():
    n = list(E.HUESOS)
    return [n.index(h[:-2] + ("_i" if h.endswith("_d") else "_d")) if h[-2:] in ("_d", "_i") else i for i, h in enumerate(n)]


def girar(m, R, c):
    """Una malla girada alrededor de c."""
    r = dict(m, V=(m["V"] - c) @ np.asarray(R).T + c)
    if "N" in m:
        r["N"] = m["N"] @ np.asarray(R).T
    return r


def _medios(X, T, cuales, t):
    """Un punto nuevo por cada lado distinto (pares de vértices), a t de camino entre los dos."""
    par = np.sort(cuales, 1)
    unicos, inv = np.unique(par, axis=0, return_inverse=True)
    a, b = X[unicos[:, 0]], X[unicos[:, 1]]
    k = t(a, b)[:, None]
    return a * (1 - k) + b * k, inv.reshape(-1) + len(X), np.where(par[:, 0] == cuales[:, 0], k[inv.reshape(-1), 0], 1 - k[inv.reshape(-1), 0])


def _partir(X, T, UV):
    """Cada triángulo, en cuatro."""
    n = len(T)
    nuevos, i, _ = _medios(X, T, np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), lambda a, b: np.full(len(a), .5))
    ab, bc, ca = i[:n], i[n:2 * n], i[2 * n:]
    u = [(UV[:, k] + UV[:, (k + 1) % 3]) / 2 for k in range(3)]
    TT = np.concatenate([np.stack(q, 1) for q in ((T[:, 0], ab, ca), (ab, T[:, 1], bc), (ca, bc, T[:, 2]), (ab, bc, ca))])
    UU = np.concatenate([np.stack(q, 1) for q in ((UV[:, 0], u[0], u[2]), (u[0], UV[:, 1], u[1]), (u[2], u[1], UV[:, 2]), (u[0], u[1], u[2]))])
    return np.concatenate([X, nuevos]), TT, UU


def _recortar(X, T, UV):
    """Se queda con lo que tiene la última columna positiva, cortando los triángulos por donde vale cero."""
    s = X[T, -1] > 0
    r_T, r_U = [T[s.all(1)]], [UV[s.all(1)]]
    for cuantos in (1, 2):
        k = s.sum(1) == cuantos
        if not k.any():
            continue
        solo = (s if cuantos == 1 else ~s)[k].argmax(1)
        ii = np.arange(k.sum())
        g = [T[k][ii, (solo + q) % 3] for q in range(3)]
        w = [UV[k][ii, (solo + q) % 3] for q in range(3)]
        corte = lambda a, b: np.clip(a[:, -1] / np.where(np.abs(a[:, -1] - b[:, -1]) < 1e-12, 1, a[:, -1] - b[:, -1]), .02, .98)
        n = len(ii)
        nuevos, i, t = _medios(X, T, np.concatenate([np.stack([g[0], g[1]], 1), np.stack([g[0], g[2]], 1)]), corte)
        X = np.concatenate([X, nuevos])
        p, q = i[:n], i[n:]
        up, uq = w[0] + (w[1] - w[0]) * t[:n, None], w[0] + (w[2] - w[0]) * t[n:, None]
        if cuantos == 1:
            r_T.append(np.stack([g[0], p, q], 1)), r_U.append(np.stack([w[0], up, uq], 1))
        else:
            r_T += [np.stack([p, g[1], g[2]], 1), np.stack([p, g[2], q], 1)]
            r_U += [np.stack([up, w[1], w[2]], 1), np.stack([up, w[2], uq], 1)]
    return X, np.concatenate(r_T), np.concatenate(r_U)


def juntar_lados(m):
    """Lo del lado derecho y su espejo, con las mismas UV y los pesos cambiados de lado."""
    e = espejar(m)
    r = juntar(m, e)
    if "W" in m:
        r["W"] = np.concatenate([m["W"], e["W"]])
    n = m.get("pinta", np.ones(len(m["T"]), bool))
    return dict(r, pinta=np.concatenate([n, np.zeros(len(n), bool)]))


# ---------------------------------------------------------------- dónde va cada cosa en la textura de 1024 (x, y, ancho, alto), con y desde abajo
CUERPO, CABEZA, MANO, PIE = (4, 4, 598, 673), (608, 4, 350, 663), (4, 688, 190, 182), (200, 688, 172, 163)
_ISLA = {"cabeza": ((.6405, .1480, .9945, .8190), CABEZA), "cuerpo": ((.0085, .1375, .7525, .9745), CUERPO), "mano_d": ((.3605, .0115, .5545, .1975), MANO), "mano_i": ((.5695, .0105, .7635, .1965), MANO),
         "pie_d": ((.0225, .0095, .1915, .1695), PIE), "pie_i": ((.1975, .0095, .3665, .1695), PIE), "cuenca_d": ((.0115, .5465, .0775, .6335), (962, 4, 30, 40)), "cuenca_i": ((.0855, .5465, .1515, .6335), (962, 4, 30, 40))}
_ESPEJO = ("mano_i", "pie_i", "cuenca_i")


class Pieza:
    """Una malla fina con sus UV, cómo se pinta y cuántos triángulos le tocan en cada nivel (0: en ése no va).
    en: su rectángulo en la textura; None, si las UV ya son las de la textura entera. rayos: si hace sombra en los rincones de las demás."""
    def __init__(s, nombre, malla, pintar, tris, en=None, hueso=None, cuida=None, rayos=True):
        s.nombre, s.m, s.pintar, s.tris, s.rayos, s.cuida = nombre, dict(malla), pintar, tris, rayos, cuida
        if "N" not in s.m:
            s.m["N"] = M.normales(s.m["V"], s.m["T"])
        if hueso:
            s.m["W"] = np.zeros((len(s.m["V"]), len(E.HUESOS)))
            s.m["W"][:, list(E.HUESOS).index(hueso)] = 1
        if en:
            x, y, w, h = en
            s.m["uv0"] = s.m["UV"]
            s.m["UV"] = (s.m["UV"] * [w, h] + [x, y]) / TAM


class Lienzo:
    """Lo que recibe el que pinta: por cada texel P (el punto), N, V0 (el mismo punto en la persona de MakeHuman, si es del cuerpo), ao (0 a 1), lomo (> 0 en lo que
    sobresale, < 0 en los pliegues), uv (de 0 a 1 en su cuadro), foto (la piel de MakeHuman). Tiene que dejar color, y si quiere alto (relieve), rug, metal y pasa."""
    def __init__(s, n):
        s.color, s.alto, s.rug, s.metal, s.pasa = np.full((n, 3), .5), np.zeros(n), np.full(n, .62), np.zeros(n), np.zeros(n)


class Bruto:
    def __init__(b, nombre, ficha, esculpir=None, proporciones=None, alto=1.0, huesos=None):
        import cuerpo as C
        b.nombre, b.alto, b.piezas = nombre, alto, []
        b.ficha = dict(nombre=nombre, origen=dict(caucasian=1.0), edad=.5, musculo=.6, peso=.5, rasgos={}) | ficha
        c = C.hacer(b.ficha)
        b.ISLAS, b.REGIONES = list(C.ISLAS), C.REGIONES
        m = c.malla
        V0 = m["V"].copy()
        ojos = []
        for s in (-1, 1):
            q = c.ojos["V"][c.ojos["V"][:, 0] * s > 0]
            ojos.append((q.min(0) + q.max(0)) / 2)
        b.ojo_r = float(np.ptp(q[:, 0]) / 2)
        b.ojos = np.array(ojos)
        V = V0
        if esculpir:
            V = esculpir(V, b)
            b.ojos = esculpir(b.ojos, b)
        b.m = dict(V=V, T=m["T"], UV0=m["UV"], W=m["W"], V0=V0, region=m["region"], isla=m["isla"])
        b._proporcionar(proporciones or {}, huesos or {})
        b.m["N"] = M.normales(b.m["V"], b.m["T"])
        b._pose = None

    def _proporcionar(b, prop, extra):
        """Cada hueso con su largo y su grueso; las articulaciones se corren con lo que cuelga de ellas. prop[hueso sin lado] = k, o (largo, grueso), o (largo, ancho, fondo)."""
        H = {n: (np.array(a, float), np.array(c, float), p) for n, (a, c, p) in E.HUESOS.items()}
        L, nuevo = {}, {}
        for n, (a, c, p) in H.items():
            k = prop.get(n, prop.get(n.rsplit("_", 1)[0] if n[-2:] in ("_d", "_i") else n))
            if k is None:
                L[n] = L[p] if p and n.split("_")[0] in ("dedos", "yemas", "pulgar", "punta", "pelo", "capa", "falda", "vaina") else np.eye(3)
            elif np.isscalar(k):
                L[n] = np.eye(3) * k
            else:
                u = E.unidad(c - a)
                x = unidad(np.array([1.0, 0, 0]) - u * u[0]) if abs(u[0]) < .95 else unidad(np.array([0, 0, 1.0]) - u * u[2])
                y = np.cross(u, x)
                an, fo = (k[1], k[1]) if len(k) == 2 else k[1:]
                L[n] = np.outer(u, u) * k[0] + np.outer(x, x) * an + np.outer(y, y) * fo
            nuevo[n] = nuevo[p] + L[p] @ (a - H[p][0]) if p else a
        lleva = lambda V, W: sum(W[:, j:j + 1] * ((V - H[n][0]) @ L[n].T + nuevo[n]) for j, n in enumerate(H) if W[:, j].any())
        V = lleva(b.m["V"], b.m["W"])
        baja = V3(0, 0, V[:, 2].min())
        b.m["V"] = V - baja
        cab = list(H).index("cabeza")
        Wo = np.zeros((2, len(H)))
        Wo[:, cab] = 1
        b.ojos = lleva(b.ojos, Wo) - baja
        b.ojo_r *= L["cabeza"][0, 0]
        E.HUESOS.clear()
        for n, (a, c, p) in H.items():
            q = nuevo[n] - (baja if p else 0)
            E.HUESOS[n] = (q, q + L[n] @ (c - a), p)
        km, kp = L["mano_d"][0, 0], L["pie_d"][0, 0]
        muneca = E.HUESOS["mano_d"][0]
        E.MANGO, E.MUNECA, E.TALON = muneca + km * (E.MANGO - E.MUNECA), muneca, E.TALON * kp
        E.ORIGEN["espada"] = E.MANGO.copy()
        E.HUESOS["espada"] = (E.MANGO.copy(), E.MANGO + [0, 0, .1], "raiz")
        for n, (a, c, p) in extra.items():
            E.HUESOS[n] = (np.asarray(a(b) if callable(a) else a, float), np.asarray(c(b) if callable(c) else c, float), p)
        b.m["W"] = np.pad(b.m["W"], ((0, 0), (0, len(E.HUESOS) - b.m["W"].shape[1])))
        E.LARGO_BRAZO = float(np.linalg.norm(E.HUESOS["antebrazo_d"][0] - E.HUESOS["brazo_d"][0]) + np.linalg.norm(muneca - E.HUESOS["antebrazo_d"][0]))

    # ------------ el cuerpo
    def hueso(b, n):
        return E.HUESOS[n][0].copy()

    def region(b, *cuales):
        return np.isin(b.m["region"], [b.REGIONES.index(c) for c in cuales])

    def piel(b, borra=None):
        """El cuerpo, sin los triángulos de borra (una máscara): lo que tapa la ropa. Las UV ya son las de la textura."""
        m = b.m
        uv = np.zeros_like(m["UV0"])
        for i, n in enumerate(b.ISLAS):
            k = m["isla"] == i
            (x0, y0, x1, y1), (x, y, w, h) = _ISLA[n]
            u = m["UV0"][k]
            a = (x1 - u[..., 0]) if n in _ESPEJO else u[..., 0] - x0
            uv[k] = np.stack([x + a / (x1 - x0) * w, y + (u[..., 1] - y0) / (y1 - y0) * h], -1) / TAM
        q = np.ones(len(m["T"]), bool) if borra is None else ~borra
        r = M.quedan(dict(V=m["V"], T=m["T"], UV=uv, N=m["N"], W=m["W"], otros=m["V0"]), q)
        r["uv0"] = m["UV0"][q]
        return r

    def arbol(b):
        if not hasattr(b, "_bvh"):
            b._bvh = BVHTree.FromPolygons(b.m["V"].tolist(), b.m["T"].tolist())
        return b._bvh

    def cerca_de(b, P):
        """Por punto, los pesos de lo más cercano del cuerpo, y a qué distancia está."""
        W, d = np.zeros((len(P), len(E.HUESOS))), np.zeros(len(P))
        for i, p in enumerate(P):
            q, _, f, d[i] = b.arbol().find_nearest(Vector(p))
            t = b.m["T"][f]
            k = 1 / np.maximum(np.linalg.norm(b.m["V"][t] - np.array(q), axis=1), 1e-5)
            W[i] = (k / k.sum()) @ b.m["W"][t]
        return W, d

    def contorno(b, centro, normal, desde=(0, -1, 0), n=40, aire=.006, tope=.30, suave=2, cuales=("torso", "cadera", "cuello")):
        """La vuelta que da una correa: el corte del cuerpo por ese plano, visto desde el centro, sin meterse en los huecos."""
        if not hasattr(b, "_torso") or b._torso[0] != cuales:
            b._torso = (cuales, BVHTree.FromPolygons(b.m["V"].tolist(), b.m["T"][b.region(*cuales)].tolist()))
        nn = unidad(np.asarray(normal, float))
        x = unidad(np.asarray(desde, float) - nn * (np.asarray(desde, float) @ nn))
        y = np.cross(nn, x)
        th = np.arange(n) / n * 2 * np.pi
        r = np.zeros(n)
        for i, t in enumerate(th):
            v = x * np.cos(t) + y * np.sin(t)
            h = b._torso[1].ray_cast(Vector(np.asarray(centro) + v * tope), Vector(-v), tope)
            r[i] = tope - h[3] if h[0] is not None else np.nan
        k = np.isnan(r)
        r[k] = np.interp(np.flatnonzero(k), np.flatnonzero(~k), r[~k], period=n) if k.any() else r[k]
        for _ in range(suave):
            r = np.maximum(r, (np.roll(r, 1) + np.roll(r, -1)) / 2)
        return np.asarray(centro) + (x * np.cos(th)[:, None] + y * np.sin(th)[:, None]) * (r + aire)[:, None]

    def cascara(b, campo, aire, alisa=6, onda=None, grueso=.012, donde=None, fino=False):
        """Una prenda ceñida: la parte del cuerpo donde campo (un número por vértice) es positivo, cortada justo por el cero, despegada de la piel y alisada, con su canto.
        donde: una máscara de triángulos. fino: parte cada triángulo en cuatro. Las UV, en un cuadro de 0 a 1."""
        ok = np.ones(len(b.m["T"]), bool) if donde is None else donde
        T = b.m["T"][ok]
        X = np.concatenate([b.m["V"], b.m["N"], b.m["V0"], b.m["W"], np.asarray(campo, float)[:, None]], 1)
        UV = b.m["UV0"][ok]
        for _ in range(int(fino)):
            X, T, UV = _partir(X, T, UV)
        X, T, UV = _recortar(X, T, UV)
        us, inv = np.unique(T, return_inverse=True)
        X, T = X[us], inv.reshape(-1, 3)
        V0 = X[:, 6:9]
        V, N0, W = X[:, :3], unidad(X[:, 3:6]), X[:, 9:-1]
        lados = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
        hay = {tuple(q) for q in lados.tolist()}
        borde = np.array([q for q in lados.tolist() if (q[1], q[0]) not in hay])
        ida = np.concatenate([lados, lados[:, ::-1]])
        orilla = np.zeros(len(V), bool)
        orilla[borde.ravel()] = True
        ida = np.concatenate([ida[~orilla[ida[:, 0]]], borde, borde[:, ::-1]])      # la orilla se alisa a lo largo, no hacia adentro
        cuenta = np.bincount(ida[:, 0], minlength=len(V))
        P = V + N0 * aire
        for _ in range(alisa):
            s = np.zeros_like(P)
            np.add.at(s, ida[:, 0], P[ida[:, 1]])
            P = P * .4 + s / np.maximum(cuenta, 1)[:, None] * .6
            d = ((P - V) * N0).sum(1)
            P += N0 * np.maximum(aire - d, 0)[:, None]
        if onda is not None:
            P += N0 * onda(P)[:, None]
        lo, hi = UV.reshape(-1, 2).min(0), UV.reshape(-1, 2).max(0)
        UV = (UV - lo) / (hi - lo) * .97 + .015
        N = M.normales(P, T)
        N[orilla] = N0[orilla]                       # en la orilla quedan triángulos finitos, y su normal no dice nada
        # el canto: el borde se dobla para adentro, así no parece papel
        ub, ib = np.unique(borde, return_inverse=True)
        n = len(V)
        ib = ib.reshape(-1, 2) + n
        uvv = np.zeros((n, 2))
        uvv[T.ravel()] = UV.reshape(-1, 2)
        f = np.concatenate([np.stack([borde[:, 1], borde[:, 0], ib[:, 0]], 1), np.stack([borde[:, 1], ib[:, 0], ib[:, 1]], 1)])
        uvs = np.concatenate([uvv + .004, uvv[ub] + .009])          # aparte de lo de afuera: así, al achicar la malla, la orilla sólo se acorta a lo largo y no se llena de dientes
        return dict(V=np.concatenate([P, P[ub] - N[ub] * grueso]), T=np.concatenate([T, f]), UV=np.concatenate([UV, uvs[f]]), W=np.concatenate([W, W[ub]]), N=np.concatenate([N, N[ub]]), pinta=np.arange(len(T) + len(f)) < len(T), otros=np.concatenate([V0, V0[ub]]))

    # ------------ la pose: arte/personas/pose.py sobre este esqueleto
    @property
    def pose(b):
        if b._pose is None:
            import pose as Q
            k = b.region("torso", "cadera")
            p = b.m["V"][np.unique(b.m["T"][k])]
            zs = np.linspace(p[:, 2].min() + .01, b.hueso("cuello")[2] - .02, 8)
            filas = []
            for z in zs:
                q = p[(np.abs(p[:, 2] - z) < .03) & (np.abs(p[:, 0]) < abs(b.hueso("brazo_d")[0]) * .95)]
                filas.append((z, np.abs(q[:, 0]).max() * .95, np.ptp(q[:, 1]) / 2 * .95) if len(q) else (z, .1, .08))
            Q._TRONCO = np.array(filas)
            Q._CENTRO_Y = float((p[:, 1].min() + p[:, 1].max()) / 2)
            b._pose = Q
        return b._pose

    def sumar(b, *piezas):
        b.piezas += piezas

    # ------------ texturas
    def _hornear(b):
        G = TAM * SS
        todo = [q.m for q in b.piezas if q.rayos]
        bvh = BVHTree.FromPolygons(np.concatenate([m["V"] for m in todo]).tolist(), np.concatenate([m["T"] + n for m, n in zip(todo, np.cumsum([0] + [len(m["V"]) for m in todo]))]).tolist())
        import piel as PI
        col, alto_, rug = np.full((G, G, 3), .35), None, np.full((G, G), .7)
        met, pas, ocl = np.zeros((G, G)), np.zeros((G, G)), np.ones((G, G))
        nor = np.zeros((G, G, 3))
        nor[..., 2] = 1
        lleno = np.zeros((G, G), bool)
        for q in b.piezas:
            m = q.m
            ao = PI.oclusion(m["V"], m["N"], bvh, 12 if BORRADOR else 40, .30, .003)
            # cuánto sobresale cada punto respecto de sus vecinos, en dos tamaños
            T = m["T"]
            la = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
            la = np.concatenate([la, la[:, ::-1]])
            cu = np.maximum(np.bincount(la[:, 0], minlength=len(m["V"])), 1)
            P, lomo = m["V"], 0
            for i in range(6):
                s = np.zeros_like(P)
                np.add.at(s, la[:, 0], P[la[:, 1]])
                P = s / cu[:, None]
            lomo = ((m["V"] - P) * m["N"]).sum(1)
            pinta = m.get("pinta", np.ones(len(T), bool))
            T, uv, uv0 = T[pinta], m["UV"][pinta], m.get("uv0", m["UV"])[pinta]
            attr = np.concatenate([m["V"][T], m["N"][T], m.get("otros", m["V"])[T], ao[T][..., None], lomo[T][..., None], uv0], -1)
            lo, hi = np.floor(uv.reshape(-1, 2).min(0) * G).astype(int) - 14 * SS, np.ceil(uv.reshape(-1, 2).max(0) * G).astype(int) + 14 * SS
            lo, hi = np.maximum(lo, 0), np.minimum(hi, G)
            w, h = hi - lo
            f = uv * G - lo
            A, hay = M.raster(f / [w, h], attr, w, h)
            borde = 10 * SS
            A = M.rellenar(A, hay, borde)
            cerca = M.rellenar(np.where(hay, 1.0, 0)[..., None], hay, borde)[..., 0] > 0
            L = Lienzo(int(cerca.sum()))
            a = A[cerca]
            L.P, L.N, L.V0, L.ao, L.lomo, L.uv = a[:, :3], unidad(a[:, 3:6]), a[:, 6:9], a[:, 9], a[:, 10], a[:, 11:13]
            L.b = b
            q.pintar(L)
            # ------------ el relieve pintado inclina la normal: la pendiente, sobre la superficie de verdad
            H = np.zeros((h, w))
            H[cerca] = L.alto
            H = np.where(cerca, H, 0)
            Pim = A[..., :3]
            Pu, Pv, hu, hv = np.gradient(Pim, axis=1), np.gradient(Pim, axis=0), np.gradient(H, axis=1), np.gradient(H, axis=0)
            Nim = unidad(A[..., 3:6])
            cr = np.cross(Pu, Pv)
            det = (Nim * cr).sum(-1)
            tipico = np.median(np.abs(det[hay]))
            det = np.where(np.abs(det) < tipico * .15, np.where(det < 0, -1, 1) * tipico * .15, det)
            g = (hu[..., None] * np.cross(Pv, Nim) + hv[..., None] * np.cross(Nim, Pu)) / det[..., None]
            adentro = cerca & np.roll(cerca, 1, 0) & np.roll(cerca, -1, 0) & np.roll(cerca, 1, 1) & np.roll(cerca, -1, 1)
            g = np.where(adentro[..., None], g, 0)
            gl = np.linalg.norm(g, axis=-1, keepdims=True)
            g = g * np.minimum(1, 1.3 / np.maximum(gl, 1e-9))
            Nn = unidad(Nim - g)
            # ------------ contra la malla de cerca
            c = q.niveles[0]
            t, s = M.tangentes(c["V"], c["T"], c["UV"], c["N"])
            # el derecho y el revés de una tela van al mismo lugar: en cada texel vale el que mira como la malla fina
            ad = np.cross(c["UV"][:, 1] - c["UV"][:, 0], c["UV"][:, 2] - c["UV"][:, 0]) > 0
            K, mejor = np.zeros((h, w, 7)), np.full((h, w), -9.0)
            for lado in (ad, ~ad):
                if lado.any():
                    k, hk = M.raster((c["UV"][lado] * G - lo) / [w, h], np.concatenate([c["N"][c["T"]], t, s[..., None]], -1)[lado], w, h)
                    k = M.rellenar(k, hk, borde + 4)
                    va = np.where(np.linalg.norm(k[..., :3], axis=-1) > .1, (k[..., :3] * Nim).sum(-1), -5)
                    K, mejor = np.where((va > mejor)[..., None], k, K), np.maximum(va, mejor)
            nt = M.a_tangente(Nn, K[..., :3], K[..., 3:6], K[..., 6])
            nt[np.linalg.norm(K[..., :3], axis=-1) < .1] = [0, 0, 1]
            # ------------ a la textura: lo propio pisa siempre; el borde de aire, sólo donde no hay nadie
            sl = np.s_[lo[1]:hi[1], lo[0]:hi[0]]
            pone = hay | (cerca & ~lleno[sl])
            tmp = np.zeros((h, w))
            for destino, v in ((rug, L.rug), (met, L.metal), (pas, L.pasa), (ocl, np.clip(L.ao, 0, 1))):
                tmp[cerca] = v
                destino[sl][pone] = tmp[pone]
            t3 = np.zeros((h, w, 3))
            t3[cerca] = np.clip(L.color, 0, 1)
            col[sl][pone], nor[sl][pone] = t3[pone], nt[pone]
            lleno[sl] |= hay
            print(f"  {q.nombre}: {len(m['T'])} -> {' / '.join(str(len(n['T'])) if n else '0' for n in q.niveles)}", flush=True)
        red = lambda a: a.reshape(TAM, SS, TAM, SS, -1).mean((1, 3))
        nr = red(nor)
        r = red(rug[..., None])[..., 0]
        r = np.clip(np.sqrt(r ** 2 + .30 * np.clip(1 - np.linalg.norm(nr, axis=-1), 0, 1)), .12, 1)      # el relieve que se pierde al achicar vuelve como aspereza
        PNG.mkdir(parents=True, exist_ok=True)
        color = PI.srgb(red(PI.lineal(col)))
        PI.guardar(PNG / f"{b.nombre}_propio.png", np.concatenate([color, red(met[..., None])], -1))
        PI.guardar(PNG / f"{b.nombre}_normal.png", unidad(nr) * .5 + .5)
        PI.guardar(PNG / f"{b.nombre}_orm.png", np.stack([red(ocl[..., None])[..., 0], r, red(pas[..., None])[..., 0]], -1))

    def _reducir(b):
        for q in b.piezas:
            m = {k: q.m[k] for k in ("V", "T", "UV", "N", "W")}
            assert m["W"].shape[1] == len(E.HUESOS) and np.allclose(m["W"].sum(1), 1, atol=.02), f"{q.nombre}: faltan pesos"
            q.niveles = []
            for n in q.tris:
                imp = q.cuida(m["V"]) if q.cuida and n else None
                m = M.reducir(m, n, imp) if n else m
                q.niveles.append(m if n else None)

    # ------------ el archivo
    def sacar(b, movimientos, paso=.75, mete=None, trasluz=None):
        """movimientos: {nombre: (segundos, f)}, con f(segundos, duración) -> pose.Pose. Los segundos, en treintavos. paso: casilleros por vuelta de «caminar»."""
        import glb
        b._reducir()
        b._hornear()
        S = b.alto / b.m["V"][:, 2].max()
        N = list(E.HUESOS)
        G = lambda v: np.stack([v[..., 0], v[..., 2], -v[..., 1]], -1)
        bin_, vistas, acc = bytearray(), [], []

        def poner(a, tipo, comp, destino=None, norma=False, rango=False):
            d = {5126: np.float32, 5121: np.uint8, 5125: np.uint32}[comp]
            a = np.ascontiguousarray(a, d)
            while len(bin_) % 4:
                bin_.append(0)
            vistas.append({"buffer": 0, "byteOffset": len(bin_), "byteLength": a.nbytes} | ({"target": destino} if destino else {}))
            bin_.extend(a.tobytes())
            acc.append({"bufferView": len(vistas) - 1, "componentType": comp, "count": len(a), "type": tipo} | ({"normalized": True} if norma else {})
                       | ({"min": np.atleast_2d(a.min(0)).reshape(-1).tolist(), "max": np.atleast_2d(a.max(0)).reshape(-1).tolist()} if rango else {}))
            return len(acc) - 1
        cab = {n: G(E.HUESOS[n][0] * S) for n in N}
        J = {"asset": {"version": "2.0", "generator": "7k-moderno arte/unidades/brutos.py"}, "materials": [{"name": b.nombre}], "meshes": [], "nodes": [], "scene": 0, "animations": []}
        for n in N:
            p = E.HUESOS[n][2]
            hijos = [N.index(h) for h in N if E.HUESOS[h][2] == n]
            J["nodes"].append({"name": n, "translation": np.round(cab[n] - (cab[p] if p else 0), 7).tolist()} | ({"children": hijos} if hijos else {}))
        inv = np.tile(np.eye(4), (len(N), 1, 1))
        for i, n in enumerate(N):
            inv[i, 3, :3] = -cab[n]
        J["skins"] = [{"joints": list(range(len(N))), "skeleton": 0, "inverseBindMatrices": poner(inv.reshape(-1, 16), "MAT4", 5126)}]
        raices, dice = [0], []
        for k, nivel in enumerate(NIVELES):
            ms = [q.niveles[k] for q in b.piezas if q.niveles[k]]
            m = M.juntar(ms)
            m["V"] = m["V"] * S
            dice.append(len(m["T"]))
            a, idx = glb._vertices(m)
            del a["TEXCOORD_1"]
            at = {c: poner(v, {2: "VEC2", 3: "VEC3", 4: "VEC4"}[v.shape[1]], 5121 if c == "JOINTS_0" else 5126, 34962, rango=c == "POSITION") for c, v in a.items()}
            at["COLOR_0"] = poner(np.full((len(a["POSITION"]), 4), 255), "VEC4", 5121, 34962, norma=True)
            J["meshes"].append({"name": nivel, "primitives": [{"attributes": at, "indices": poner(idx.reshape(-1), "SCALAR", 5125, 34963), "material": 0}]})
            J["nodes"].append({"name": nivel, "mesh": k, "skin": 0})
            raices.append(len(J["nodes"]) - 1)
        J["scenes"] = [{"nodes": raices}]
        C4 = np.eye(4)
        C4[:3, :3] = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]
        for nombre, (T, fn) in movimientos.items():
            n = round(T * FPS)
            assert abs(n / FPS - T) < 1e-6, f"{nombre}: {T} s no son treintavos enteros"
            loop = nombre.endswith("-loop")
            D = []
            for i in range(n + 1):
                P = fn((i % n if loop else i) / FPS, T).cerrar()
                D.append({h: P.matriz(h) for h in N})
            tiempos = poner(np.arange(n + 1) / FPS, "SCALAR", 5126, rango=True)
            an = {"name": nombre, "samplers": [], "channels": []}
            for j, h in enumerate(N):
                p, filas, antes = E.HUESOS[h][2], [], None
                for d in D:
                    # del marco de modelado al del hueso: en reposo los huesos no giran, así que alcanza con correr el origen
                    def nodo(x):
                        r = d[x].copy()
                        r[:3, 3] = d[x][:3, :3] @ E.HUESOS[x][0] + d[x][:3, 3]
                        return r
                    l = (np.linalg.inv(nodo(p)) if p else np.eye(4)) @ nodo(h)
                    l = C4 @ l @ C4.T
                    esca = np.linalg.norm(l[:3, :3], axis=0)
                    qn = _cuaternion(l[:3, :3] / esca)
                    if antes is not None and antes @ qn < 0:
                        qn = -qn
                    antes = qn
                    filas.append(np.concatenate([qn, l[:3, 3] * S, esca]))
                filas = np.array(filas)
                reposo = cab[h] - (cab[p] if p else 0)
                for ruta, v, r0 in (("rotation", filas[:, :4], [0, 0, 0, 1]), ("translation", filas[:, 4:7], reposo), ("scale", filas[:, 7:], [1, 1, 1])):
                    if np.abs(v - r0).max() < 1e-5:
                        continue
                    an["samplers"].append({"input": tiempos, "output": poner(v, "VEC4" if ruta == "rotation" else "VEC3", 5126), "interpolation": "LINEAR"})
                    an["channels"].append({"sampler": len(an["samplers"]) - 1, "target": {"node": j, "path": ruta}})
            J["animations"].append(an)
        while len(bin_) % 4:
            bin_.append(0)
        J |= {"buffers": [{"byteLength": len(bin_)}], "bufferViews": vistas, "accessors": acc}
        j = json.dumps(J, separators=(",", ":")).encode()
        j += b" " * (-len(j) % 4)
        SALIDA.mkdir(parents=True, exist_ok=True)
        (SALIDA / f"{b.nombre}.glb").write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(bin_)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(bin_), b"BIN\0") + bytes(bin_))
        extra = "".join(f"shader_parameter/{k} = Vector3({', '.join(f'{x:g}' for x in v)})\n" for k, v in (("mete", mete), ("trasluz", trasluz)) if v)
        (SALIDA / f"{b.nombre}.tres").write_text(_TRES % (b.nombre, b.nombre, b.nombre, extra, f"{paso:g}"))
        V = np.concatenate([q.niveles[0]["V"] for q in b.piezas]) * S
        an, la, al = np.ptp(V, 0)
        print(f"{b.nombre}: {an:.2f} de ancho, {la:.2f} de fondo y {al:.2f} de alto (desde {V[:, 2].min():.3f}); {len(N)} huesos; triángulos {' / '.join(map(str, dice))}", flush=True)
        for n, tope in zip(dice, (12000, 3500, 1200)):
            assert n <= tope or BORRADOR, f"se pasa de triángulos: {n} de {tope}"


_TRES = '''[gd_resource type="ShaderMaterial" load_steps=5 format=3]

[ext_resource type="Shader" path="res://arte/unidades/bruto_tropa.gdshader" id="1"]
[ext_resource type="Texture2D" path="res://arte/unidades/%s_propio.webp" id="2"]
[ext_resource type="Texture2D" path="res://arte/unidades/%s_normal.webp" id="3"]
[ext_resource type="Texture2D" path="res://arte/unidades/%s_orm.webp" id="4"]

[resource]
shader = ExtResource("1")
shader_parameter/propio = ExtResource("2")
shader_parameter/normal = ExtResource("3")
shader_parameter/orm = ExtResource("4")
%smetadata/paso = %s
'''


def _cuaternion(R):
    """(x, y, z, w), el que más lejos está de dividir por cero."""
    t = [R[0, 0] - R[1, 1] - R[2, 2], R[1, 1] - R[0, 0] - R[2, 2], R[2, 2] - R[0, 0] - R[1, 1], np.trace(R)]
    i = int(np.argmax(t))
    s = np.sqrt(max(1 + t[i], 1e-12)) * 2
    q = [[s / 4, (R[0, 1] + R[1, 0]) / s, (R[0, 2] + R[2, 0]) / s, (R[2, 1] - R[1, 2]) / s], [(R[0, 1] + R[1, 0]) / s, s / 4, (R[1, 2] + R[2, 1]) / s, (R[0, 2] - R[2, 0]) / s],
         [(R[0, 2] + R[2, 0]) / s, (R[1, 2] + R[2, 1]) / s, s / 4, (R[1, 0] - R[0, 1]) / s], [(R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s, s / 4]][i]
    return np.array(q) / np.linalg.norm(q)


# ---------------------------------------------------------------- lo que se repite al pintar
def foto_de(piel):
    """La piel de MakeHuman (fila 0 abajo) y, aparte, lo fino: arrugas, poros y venas, sacados de su claroscuro."""
    import base
    import piel as PI
    f = PI.imagen(base.uno(f"skins/{piel}/{PI._foto(piel)}"))[..., :3]
    luz = PI.lineal(f) @ [.3, .5, .2]
    k = f.shape[0] / 2048
    fino = luz / np.maximum(M.difuminar(luz, 4 * k), 1e-3) - 1
    medio = M.difuminar(luz, 2 * k) / np.maximum(M.difuminar(luz, 22 * k), 1e-3) - 1
    return dict(color=f, luz=luz, fino=np.clip(fino, -.5, .4)[..., None], medio=np.clip(medio, -.5, .4)[..., None])


def de_foto(F, L):
    """(color, fino, medio) de la foto en cada texel del cuerpo."""
    return M.muestra(F["color"], L.uv), M.muestra(F["fino"], L.uv)[:, 0], M.muestra(F["medio"], L.uv)[:, 0]


def cuero(L, claro=(.42, .26, .16), oscuro=(.16, .09, .055), f=60, s=0):
    P = L.P
    a, borde, id_ = celdas(P, f * 2.2, s)
    n = nubes(P, f * .25, 4, s + 3)
    L.color = mezcla(claro, oscuro, np.clip(.45 + n * .8 - L.lomo * 60, 0, 1)) * (.86 + .28 * paso(.02, .30, borde))[:, None]
    L.alto = -.0007 * paso(.22, 0, borde) + n * .0012
    L.rug = .62 - .10 * n


def madera(L, claro=(.40, .27, .17), oscuro=(.17, .10, .065), eje=2, s=0):
    f = np.full(3, 90.0)
    f[eje] = 7
    v = nubes(L.P, f, 3, s)
    L.color = mezcla(claro, oscuro, paso(-.35, .45, v))
    L.alto, L.rug = -v * .0012, .74 + .1 * v


def hierro(L, tono=.60, oxido=.35, s=0):
    n, g = nubes(L.P, 26, 4, s), nubes(L.P, 150, 2, s + 5)
    k = np.clip(paso(.05, .55, n + (.5 - L.ao) * .8) * oxido * 2, 0, 1)
    L.color = mezcla(np.array([tono, tono * 1.01, tono * 1.03]) * (.93 + .14 * g)[:, None], (.27, .15, .09), k)
    L.metal, L.rug = 1 - .8 * k, .36 + .35 * k + .08 * g
    L.alto = g * .0004 + n * .0008


def lienzo_basto(L, color, hilos=(60, 40), sucio=.5, s=0):
    """Tela gruesa: trama en las UV, mugre y desgaste abajo."""
    u = L.uv * np.array(hilos)
    t = np.sin(u[:, 0] * 2 * np.pi) * .5 + np.sin(u[:, 1] * 2 * np.pi) * .5
    n = nubes(L.P, 22, 4, s)
    L.color = np.asarray(color, float) * (1 + .05 * t + .22 * n)[:, None] * (.62 + .38 * paso(-.003, .003, L.lomo))[:, None]
    L.color = mezcla(L.color, (.24, .18, .12), sucio * np.clip(n * 1.2 + .25, 0, 1) * .8)
    L.alto, L.rug = t * .00012 + n * .0012, np.full(len(t), .88)


def hueso(L, claro=(.80, .72, .56), oscuro=(.33, .22, .13), v=None, s=0):
    """Colmillos, uñas y cuernos: sucios en la base, pulidos en la punta. v: de 0, la base, a 1."""
    v = L.uv[:, 1] if v is None else v
    n = nubes(L.P, 60, 3, s)
    L.color = mezcla(oscuro, claro, np.clip(paso(.0, .75, v) + n * .35, 0, 1))
    L.rug, L.pasa, L.alto = .42 + .15 * n, .25 * v, n * .0006
