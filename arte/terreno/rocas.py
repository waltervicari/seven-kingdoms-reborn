# Peñascos, cantos rodados y el mineral de hierro. Cada bloque es una caja cortada con planos al azar, con desgaste, y se calcula por rayos
# cuánta luz le llega a cada vértice. Las mallas quedan cerradas. El acantilado lo hace acantilado.py.
# Uso: blender --background -t 4 --python rocas.py     Salida: rocas.glb     7k-moderno, GPL-3.0-or-later
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree
from cocina import guijarros
from comun import *
from glb import *



def cubo(n):
    """Cubo de lado 2 con cada cara en n x n: da aristas y caras planas, que es lo que tiene un bloque de caliza."""
    e = np.linspace(-1, 1, n + 1); puntos, caras = {}, []
    for eje in range(3):
        for signo in (-1, 1):
            g = [[0] * (n + 1) for _ in e]
            for i, a in enumerate(e):
                for j, b in enumerate(e):
                    p = [0., 0., 0.]; p[eje] = signo; p[(eje + 1) % 3] = a; p[(eje + 2) % 3] = b
                    g[i][j] = puntos.setdefault(tuple(np.round(p, 6)), len(puntos))
            for i in range(n):
                for j in range(n):
                    a, b, c, d = g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]
                    caras += ([[a, b, c], [a, c, d]] if signo > 0 else [[a, c, b], [a, d, c]])
    return np.array(list(puntos)), np.array(caras)


CUBO = {2: cubo(3), 3: cubo(5)}


def giro3(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c[1], 0, s[1]], [0, 1, 0], [-s[1], 0, c[1]]]) @ np.array([[c[2], -s[2], 0], [s[2], c[2], 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, c[0], -s[0]], [0, s[0], c[0]]])


def bloque(r, centro, medio, giro, sub=2, cuadrado=12., cortes=11, filo=(.74, 1.0), desgaste=.026):
    v, c = CUBO[sub]
    v = v / (np.abs(v) ** cuadrado).sum(1, keepdims=True) ** (1 / cuadrado)       # mata un poco las aristas
    for _ in range(cortes):
        d = r.normal(size=3); d /= np.linalg.norm(d); alcance = np.abs(d).sum() * .80
        v = v - np.maximum(v @ d - alcance * r.uniform(*filo), 0)[:, None] * d
    v = v * medio
    s = Vector(r.uniform(-50, 50, 3))
    k = float(np.mean(medio))
    g = np.array([noise.fractal(Vector(p) * 5 + s, .7, 2.1, 3) * .6 + noise.noise(Vector((p[0] * 4, p[1] * 26, p[2] * 4)) + s) * .5 for p in v])
    n = v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-9)
    v = v + n * (g * desgaste * min(k / .2, 1.3))[:, None]
    return v @ giro3(np.asarray(giro)).T + centro, c


def armar(bloques, suelo=None, fondo=None, angulo=30):
    v, c, k = [], [], 0
    for a, b in bloques:
        v.append(a); c.append(b + k); k += len(a)
    v, c = np.vstack(v), np.vstack(c)
    fn = np.cross(v[c[:, 1]] - v[c[:, 0]], v[c[:, 2]] - v[c[:, 0]]); area = np.linalg.norm(fn, axis=1, keepdims=True); fu = fn / (area + 1e-12)
    vecinas = [[] for _ in v]
    for i, t in enumerate(c):
        for q in t: vecinas[q].append(i)
    # normal por esquina: promedia sólo las caras que forman poco ángulo, así los filos quedan vivos
    lim = np.cos(np.radians(angulo)); cn = np.zeros((len(c), 3, 3))
    for i, t in enumerate(c):
        for j, q in enumerate(t):
            w = np.array(vecinas[q]); w = w[fu[w] @ fu[i] > lim]; cn[i, j] = fn[w].sum(0)
    cn /= np.linalg.norm(cn, axis=2, keepdims=True) + 1e-12
    clave = np.c_[c.ravel(), np.round(cn.reshape(-1, 3) * 40).astype(int)]
    u, ini, inv = np.unique(clave, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1, 3)
    P, N = v[u[:, 0]], cn.reshape(-1, 3)[ini]
    ao = oclusion(v, c, P, N, suelo, fondo)
    ve = np.ones(len(c), bool)                       # malla cerrada: sin caras borradas no hay huecos ni bordes de cáscara
    if suelo is not None: ve &= P[inv][:, :, 1].max(1) > suelo - .30
    usados, nuevo = np.unique(inv[ve], return_inverse=True)
    P, N, ao = P[usados], N[usados], ao[usados]
    h = (P[:, 1] - P[:, 1].min()) / np.ptp(P[:, 1])
    return {"roca": Malla().poner(P, N, P[:, [0, 1]], np.stack([ao, np.full(len(P), .5), h, np.ones(len(P))], -1), nuevo.reshape(-1, 3))}


def oclusion(v, c, P, N, suelo, fondo, rayos=36):
    v = [Vector(p) for p in v]; f = [tuple(map(int, t)) for t in c]
    def plano(q):
        k = len(v); v.extend(Vector(p) for p in q); f.extend([(k, k + 1, k + 2), (k, k + 2, k + 3)])
    if suelo is not None: plano(((-9, suelo, -9), (9, suelo, -9), (9, suelo, 9), (-9, suelo, 9)))
    if fondo is not None: plano(((-9, -9, fondo), (9, -9, fondo), (9, 9, fondo), (-9, 9, fondo)))
    b = BVHTree.FromPolygons(v, f)
    k = np.arange(rayos) + .5; fi = np.arccos(1 - 2 * k / rayos); t = np.pi * (1 + 5 ** .5) * k
    D = np.stack([np.cos(t) * np.sin(fi), np.cos(fi), np.sin(t) * np.sin(fi)], -1)
    r = np.zeros(len(P))
    for i, (p, n) in enumerate(zip(P, N)):
        w = D @ n; s = w > .05; o = Vector(p + n * .008)
        r[i] = sum(q for d, q in zip(D[s], w[s]) if b.ray_cast(o, Vector(d), .7)[0] is None) / w[s].sum()
    return np.clip(r ** .8, 0, 1)


def penasco(s):
    """Bloque caído del acantilado: pocos planos grandes, medio enterrado y recostado; no una papa ni un cubo."""
    r = azar(800 + s)
    medio = np.array([[.40, .25, .30], [.34, .30, .27], [.46, .20, .30], [.30, .24, .34]][s])
    b = [bloque(r, np.array([0, .13, 0]), medio, r.normal(0, [.22, .6, .26]), 3, 4.5, 15, (.60, .94), .034)]
    if s != 1: b.append(bloque(r, np.array([.33, .04, .14]), np.array([.19, .13, .16]), r.normal(0, .5, 3), 2, 4., 13, (.62, .95)))
    if s == 2: b.append(bloque(r, np.array([-.34, .02, .20]), np.array([.14, .10, .12]), r.normal(0, .5, 3), 2, 4., 13, (.62, .95)))
    return armar(b, suelo=0)


def canto(s):
    """Canto rodado: esfera aplanada con algunos cortes, de normales suaves."""
    r = azar(900 + s)
    v, c, _ = guijarros(r, np.zeros(1), np.zeros(1), np.zeros(1), np.array([.11]), np.ones((1, 3)), 3 if s < 2 else 2, (.45, .7), .3, 4, (.6, .95))
    v = v[:, [0, 2, 1]] * [1, 1, -1] + [0, .025, 0]; c = c[:, :3]
    n = np.zeros_like(v); f = np.cross(v[c[:, 1]] - v[c[:, 0]], v[c[:, 2]] - v[c[:, 0]])
    for k in range(3): np.add.at(n, c[:, k], f)
    ao = np.clip(.45 + 5 * v[:, 1], .3, 1)
    return {"roca": Malla().poner(v, n, v[:, :2], np.stack([ao, 0 * ao + .5, ao, 0 * ao + 1], -1), c)}


def lasca(s):
    """Escombro del pie del acantilado: astillas de caliza chatas y con filo, de pocos triángulos."""
    r = azar(860 + s); medio = np.array([[.15, .055, .10], [.11, .075, .09], [.17, .045, .07], [.09, .06, .11]][s])
    b = [bloque(r, np.array([0, .03, 0]), medio, r.normal(0, [.30, .8, .30]), 2, 6., 9, (.62, .95), .012)]
    if s % 2 == 0: b.append(bloque(r, np.array([.13, .015, .08]), medio * r.uniform(.45, .6), r.normal(0, .5, 3), 2, 6., 7, (.62, .95), .008))
    return armar(b, suelo=0)


def mena(s):
    """Mineral de hierro que asoma: lajas finas y altas, una detrás de la otra y todas echadas para el mismo lado, como una veta que sale de la tierra. La
    silueta tiene que ser otra que la de un peñasco, que es una sola piedra ancha y baja: ésta es una cresta con puntas."""
    r = azar(940 + s); b = []
    n, echada, pico = [8, 7, 8][s], r.uniform(.34, .46), [.42, .60, .30][s]
    for k in range(n):
        t = k / (n - 1); alto = .15 + .20 * np.exp(-((t - pico) / .32) ** 2) * r.uniform(.80, 1.15) - (.05 if k % 2 else 0)
        centro = np.array([(t - .5) * .72, alto * .34, (.085 if k % 2 else -.05) + r.uniform(-.03, .03)])
        medio = np.array([.050 + .080 * alto, alto * .66, .105 + .26 * alto]) * r.uniform(.88, 1.14, 3)
        b.append(bloque(r, centro, medio, [r.uniform(-.16, .16), r.uniform(-.30, .30), -echada + r.uniform(-.12, .12)], 2, 9., 9, (.44, .84), .012))
    for k in range(3):          # pedazos partidos al pie
        t = k * 2.1 + r.uniform(0, 1.2)
        b.append(bloque(r, np.array([.34 * np.cos(t), .025, .24 * np.sin(t)]), r.uniform(.04, .075, 3), r.normal(0, .6, 3), 2, 6., 8, (.5, .9), .008))
    return armar(b, suelo=0)


guardar_glb(SALIDA / "rocas.glb", {**{f"lasca_{s}": lasca(s) for s in range(4)}, **{f"piedra_{s}": penasco(s) for s in range(4)},
                                   **{f"canto_{s}": canto(s) for s in range(5)}, **{f"mena_{s}": mena(s) for s in range(3)}})
