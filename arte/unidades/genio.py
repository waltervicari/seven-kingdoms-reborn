"""El genio de los mogoles, el espíritu de los vientos del desierto: un ogro verde y enorme, de rodillas en su alfombra voladora (IN_GOD, 1998, y su lámina).

De los originales: la piel verde oliva y curtida, los colmillos de abajo que le suben por la cara, los ojos violetas, las cejas negras y juntas, las orejas largas en punta con
argollas gruesas de oro, el rodete negro con su anillo, la barbita, el torso desnudo y los brazos cruzados; la faja blanca, las bombachas del color del reino y las botas grises;
la alfombra anaranjada con guarda y centro del reino, enrollada adelante, con una borla en cada punta. Suyo de acá: los brazaletes, las cicatrices y los flecos.
MIRAR=carpeta [VISTAS=...] adelante de construir.sh saca fotos de lo esculpido, ya pintado y en su postura, y no exporta nada.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import os
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from mathutils import Vector
from mathutils.bvhtree import BVHTree

import encarnado as C
from encarnado import Arcilla, Brazo, Parte, celdas, eje, euler, fractal, giro, hoja, lomos, mezcla, paso_suave, ruido, suave

C.LADO = 1024 if C.BORRADOR else 2048                 # el doble que los demás; con ese tamaño, un punto por punto
C.SS = 1
C.TRES = C.TRES.replace("carne_tropa", "genio_tropa").replace("load_steps=5", "load_steps=6").replace('\n[resource]', '[ext_resource type="Texture2D" path="res://arte/unidades/genio_detalle.webp" id="5"]\n\n[resource]').replace(
    "%smetadata", 'shader_parameter/detalle = ExtResource("5")\n%smetadata')

S = lambda f: math.sin(2 * math.pi * f)


def tubo(*q, **k):
    """El de encarnado, dado vuelta: aquél deja las caras mirando para adentro, y de los aros, los flecos y el ribete se veía la pared del fondo, negra."""
    V, T_, dato = C.tubo(*q, **k)
    return V, T_[:, ::-1], dato


dos = lambda t, v: {"l-" + t: v, "r-" + t: v}
E = 1.24                                              # casilleros por metro de los suyos

# ---------------------------------------------------------------- el cuerpo
FICHA = dict(nombre="genio", origen=dict(caucasian=.55, african=.45), edad=.62, musculo=1.0, peso=.92, alto=.55, proporciones=.35,
             rasgos={"stomach-pregnant-incr": .30, "torso-muscle-pectoral-incr": .7, "torso-muscle-dorsi-incr": .8, "measure-shoulder-dist-incr": .7, "neck-scale-horiz-incr": 1.0, "neck-scale-depth-incr": .8,
                     "head-square": .8, "head-scale-horiz-incr": .5, "forehead-nubian-incr": .6, "forehead-trans-backward": .7, "chin-width-incr": 1.0, "chin-prognathism-incr": .9, "chin-jaw-drop-incr": .5, "chin-bones-incr": .8,
                     "nose-scale-horiz-incr": 1.0, "nose-width1-incr": .8, "nose-width2-incr": 1.0, "nose-width3-incr": 1.0, "nose-flaring-incr": 1.0, "nose-hump-incr": .7, "nose-point-down": .3, "nose-volume-incr": .8,
                     "mouth-scale-horiz-incr": .9, "mouth-lowerlip-volume-incr": .8, "mouth-angles-down": .6, "head-age-incr": .5,
                     "eyebrows-trans-down": .7, "eyebrows-angle-down": .8, **dos("cheek-bones-incr", .9), **dos("eye-scale-decr", .1), **dos("eye-bag-incr", .5), **dos("ear-shape-pointed", 1.0), **dos("ear-scale-incr", .6),
                     **dos("upperarm-muscle-incr", .9), **dos("upperarm-shoulder-muscle-incr", .9), **dos("lowerarm-muscle-incr", .9), **dos("hand-scale-incr", .7)},
             gesto=dict(cejas_abajo=.7), asimetria=.4)
MP = {"r": "d", "l": "i"}


def cuerpo():
    c = C.Carne(FICHA)
    g = {}
    for l, x in (("l", 1), ("r", -1)):
        g[f"thigh_{l}"] = euler(z=20 * x) @ euler(-66)
        g[f"calf_{l}"] = eje((math.cos(math.radians(20)), x * math.sin(math.radians(20)), 0), 152)
        g[f"foot_{l}"] = eje((math.cos(math.radians(20)), x * math.sin(math.radians(20)), 0), 70)
    g["spine_01"], g["spine_02"], g["neck_01"], g["head"] = euler(4), euler(6), euler(4), euler(-6)
    talla = {"neck_01": 1.12, "head": 1.10}
    c.poner(g, talla)
    for l, x in (("l", 1), ("r", -1)):                    # los brazos, a mitad de camino entre cruzados y estirados
        b = Brazo(c.r0[f"upperarm_{l}"], c.r0[f"lowerarm_{l}"], c.r0[f"hand_{l}"])
        ho = c.art[f"upperarm_{l}"]
        r1, r2 = b.a(ho, ho + np.array((.06 * x, -.40, -.26)), (.8 * x, .35, -.6))
        Rp = c.R[f"clavicle_{l}"][0]
        g[f"upperarm_{l}"] = r1 @ Rp.T
        g[f"lowerarm_{l}"] = r2 @ r1.T
        c.puno(g, l, r2, 20, 26, 14)
        v = {d: r2 @ (c.r0[f"{d}_02_{l}"] - c.r0[f"{d}_01_{l}"]) for d in ("index", "middle", "ring", "pinky")}
        al_indice = r2 @ (c.r0[f"index_01_{l}"] - c.r0[f"pinky_01_{l}"])
        for d, a in (("index", 9), ("middle", 2), ("ring", -5), ("pinky", -13)):         # y separados, así no se pegan
            g[f"{d}_01_{l}"] = eje(np.cross(v[d], al_indice), a) @ g[f"{d}_01_{l}"]
    c.poner(g, talla)
    piso = c.V[:, 2].min()
    cad = c.art["pelvis"]
    c.poner(g, talla, E, (-cad[0], -cad[1] - .02, -piso + .02))

    def ancho(P):                                         # el original es mucho más ancho que cualquier hombre: de los hombros para abajo, se ensancha
        k = 1 - paso_suave(.76, .88, P[:, 2] / E)
        return np.stack([P[:, 0] * (1 + .27 * k), -.04 + (P[:, 1] + .04) * (1 + .20 * k * paso_suave(-.40, -.15, P[:, 1])), P[:, 2]], 1)
    return c.deformar(ancho)


c = cuerpo()
A = c.art
OJO = c.ojos["l"][0]
LADOS = (("l", 1), ("r", -1))


def plano(P):                                         # de qué lado queda: más de 0, la cabeza
    return (P - (0, -.17, 1.0)) @ (0, -.5, .87)


def cerca_de(P, pts, n=20, ejes=(0, 1, 2)):
    """(distancia a la curva suave que pasa por esos puntos, por dónde va de 0 a 1). ejes=(0, 2): mirando de frente."""
    p = suave(np.asarray(pts, float), n)
    Q = np.asarray(P)[..., ejes]
    m, t = np.full(Q.shape[:-1], 9.0), np.zeros(Q.shape[:-1])
    for i in range(n):
        e = p[i + 1] - p[i]
        v = Q - p[i]
        q = np.clip((v @ e) / (e @ e), 0, 1)
        d = np.sqrt(((v - q[..., None] * e) ** 2).sum(-1))
        k = d < m
        m, t = np.where(k, d, m), np.where(k, (i + q) / n, t)
    return m, t


def raya(P, pts, w, ejes=(0, 1, 2), afina=.15):
    """Un surco o un cordón por esa curva: 1 en el medio, y se pierde en las puntas."""
    d, t = cerca_de(P, pts, 6 * (len(pts) - 1), ejes)
    return np.exp(-(d / w) ** 2) * paso_suave(-.001, afina, t) * paso_suave(1.001, 1 - afina, t)


c.cerca(np.zeros((1, 3)))
_piel = c._bvh


def pega(eje_, dir_, lejos=.17):
    """El punto de la piel que se ve yendo del eje de un miembro para ese lado."""
    d = C.M.unidad(np.asarray(dir_, float))
    q = _piel.ray_cast(Vector(np.asarray(eje_) + d * lejos), Vector(-d), lejos * 1.2)[0]
    return np.array(q) if q is not None else np.asarray(eje_) + d * .06


class Tramo:
    """Un miembro: el eje de una articulación a la otra, para decir «a tanto del largo y para ese lado»."""

    def __init__(s, a, b, x):
        s.a, s.b, s.x = np.asarray(a, float), np.asarray(b, float), x
        s.largo = np.linalg.norm(s.b - s.a)
        s.e = (s.b - s.a) / s.largo
        s.f = C.M.unidad(np.array((0, -1.0, .3)) - s.e * (np.array((0, -1.0, .3)) @ s.e))      # adelante
        s.o = np.cross(s.e, s.f) * x                  # y afuera

    def __call__(s, t, g):                            # g: grados desde adelante, hacia afuera
        g = math.radians(g)
        return pega(s.a + (s.b - s.a) * t, s.f * math.cos(g) + s.o * math.sin(g))

    def va(s, P):
        """(a tanto del largo, a cuánto del eje, el ángulo) de cada punto."""
        v = P - s.a
        x, y = v @ s.f, v @ s.o
        return (v @ s.e) / s.largo, np.hypot(x, y), np.arctan2(y, x)


SUP = {l: Tramo(A[f"upperarm_{l}"], A[f"lowerarm_{l}"], x) for l, x in LADOS}
INF = {l: Tramo(A[f"lowerarm_{l}"], A[f"hand_{l}"], x) for l, x in LADOS}

# ---------- la cabeza
h = Arcilla((-.34, -.50, .86), (.34, .06, 1.44), .0021)
h.cuerpo(c.V, c.T)
OREJA = [(.126, -.190, 1.160), (.172, -.160, 1.235), (.222, -.122, 1.310), (.268, -.090, 1.392)]
for x in (-1, 1):
    q = lambda pts: [(a * x, b, d) for a, b, d in pts]
    h.curva(q([(.014, -.374, 1.200), (.052, -.378, 1.210), (.094, -.344, 1.228)]), [.012, .018, .010], k=.022)      # el arco de las cejas, pesado
    d = (.34 * x, -.94, .05)
    h.curva(q(OREJA), [.044, .041, .025, .0050], k=.024, chato=(d, .30))                    # las orejas, finas
    h.curva(q([(.146, -.216, 1.175), (.186, -.186, 1.245), (.226, -.146, 1.306), (.254, -.118, 1.352)]), [.020, .026, .014, .003], k=.007, chato=(d, .42), saca=True)      # ahuecadas, con su borde
    h.curva(q([(.128, -.212, 1.150), (.158, -.205, 1.180), (.176, -.188, 1.222)]), [.010, .009, .004], k=.010)       # el pliegue de adentro
    h.bola((.140 * x, -.203, 1.112), (.013, .019, .026), k=.018)                            # el lóbulo, de donde cuelga el aro
    h.bola((.046 * x, -.374, 1.044), (.023, .020, .018), k=.018)                            # la encía que levantan los colmillos
    h.curva(q([(.030, -.404, 1.108), (.064, -.378, 1.082), (.079, -.348, 1.030)]), [.004, .0060, .003], k=.012, saca=True)      # el surco de la nariz a la boca
    h.bola((.094 * x, -.235, 1.040), (.036, .055, .042), k=.035)                            # las quijadas
    h.bola((.032 * x, -.392, 1.108), (.021, .023, .017), k=.011)                            # las aletas de la nariz
    h.bola((.021 * x, -.407, 1.090), (.0105, .013, .008), k=.005, saca=True)                # y los agujeros
    h.bola((.064 * x, -.345, 1.140), (.030, .024, .018), k=.018)                            # los pómulos
    h.curva(q([(.022, -.352, 1.160), (.050, -.372, 1.149), (.080, -.350, 1.156)]), [.003, .006, .003], k=.012)       # la bolsa del ojo
h.bola((0, -.404, 1.118), (.020, .022, .020), k=.018)                                      # la punta, ancha y chata
h.bola((0, -.352, 1.005), (.062, .042, .030), k=.03)                                       # el mentón
h.curva([(-.056, -.376, 1.046), (0, -.402, 1.042), (.056, -.376, 1.046)], [.010, .0165, .010], k=.016)      # el labio de abajo, que sobresale
h.curva([(-.066, -.366, 1.062), (0, -.406, 1.065), (.066, -.366, 1.062)], [.002, .0045, .002], k=.008, saca=True)        # y la boca
FRENTE = [([(-.080, 1.262), (-.036, 1.270), (.004, 1.264), (.040, 1.271), (.078, 1.258)], 1), ([(-.072, 1.283), (-.020, 1.290), (.020, 1.286), (.066, 1.288)], .9), ([(-.058, 1.307), (-.010, 1.309), (.052, 1.304)], .65), ([(-.070, 1.300), (-.045, 1.303)], .5), ([(.030, 1.322), (.058, 1.318)], .45)]
CEJA = [[(.011 * x, 1.190), (.040 * x, 1.203), (.075 * x, 1.221), (.112 * x, 1.247)] for x in (-1, 1)]


def cara_alto(P):
    """Lo que se le esculpe a la cara mirándola de frente: las arrugas de la frente, el ceño, las patas de gallo."""
    f = paso_suave(-.16, -.24, P[..., 1])
    r = sum(-.0036 * w * (.75 + .5 * ruido(P, 45, 6)) * raya(P, q, .0036, (0, 2), .3) + .0014 * w * raya(P, [(a, b + .010) for a, b in q], .007, (0, 2), .3) for q, w in FRENTE)
    for x in (-1, 1):
        r = r - (.0040 + .0008 * x) * raya(P, [(.007 * x, 1.180), (.013 * x, 1.205), (.012 * x + .002, 1.232 + .006 * x)], .0040, (0, 2), .4)
        for a in (-1, 0, 1):
            r = r - .0028 * raya(P, [(.088 * x, 1.178 + .006 * a), (.120 * x, 1.180 + .020 * a)], .0030, (0, 2))
        r = r - .0030 * raya(P, [(.028 * x, 1.146), (.056 * x, 1.139), (.088 * x, 1.150)], .0034, (0, 2))
    r = r - .0040 * raya(P, [(-.038, 1.128), (0, 1.146), (.038, 1.128)], .0032, (0, 2)) - .0030 * raya(P, [(-.030, 1.146), (0, 1.160), (.030, 1.146)], .0030, (0, 2))
    return r * f


def ceja(P):
    """Cuánto de ceja, pelo por pelo: nacen paradas en el entrecejo y se van acostando para la sien, y el borde es el de los pelos que se escapan."""
    u, z = np.abs(P[..., 0]), P[..., 2]
    q = suave([(a, b, 0) for a, b in CEJA[1]], 24)
    t = np.interp(u, q[:, 0], np.linspace(0, 1, 25))
    d = z - np.interp(u, q[:, 0], q[:, 1])
    gordo = np.interp(t, (0, .12, .45, .8, 1), (.0100, .0140, .0135, .0085, .0020))
    acuesta = np.interp(t, (0, .25, 1), (.35, 1.5, 2.6))                        # cuánto corre para afuera por cada tanto que sube
    v = (u - acuesta * d) / np.sqrt(1 + acuesta ** 2)                           # el mismo pelo, el mismo número
    lado = np.sign(P[..., 0])
    pelo_ = ruido(np.stack([v * 330 + lado * 9, d * 22, 0 * d], -1), 1.0, 3)
    largo = ruido(np.stack([v * 150 + lado * 5, 0 * d, 0 * d], -1), 1.0, 8)
    dentro = 1 - np.abs(d + .0010) / (gordo * (1.05 + .50 * largo))
    fin = paso_suave(-.004, .003, u - .006) * paso_suave(1.0, .97, t + .04 * largo)
    return paso_suave(-.02, .34, dentro + .34 * pelo_) * fin * (P[..., 1] < -.24)


h.relieve(lambda P: cara_alto(P) + .0042 * ceja(P) + .0010 * fractal(P, 34, 3, 2), .012)
cabeza_ = C.recorta(h, lambda P: plano(P) > -.012)
H0, MAS = np.array((0, -.20, 1.14)), .20                     # y la cabeza entera, un quinto más grande: en los originales es la de un gigante


def agranda(P):
    return H0 + (P - H0) * (1 + MAS * paso_suave(-.09, .05, plano(P)))[:, None]


def chica(P):                                         # al revés: dónde estaba, para pintar
    q = P
    for _ in range(4):
        q = H0 + (P - H0) / (1 + MAS * paso_suave(-.09, .05, plano(q)))[:, None]
    return q


crece = lambda m: (agranda(m[0]), m[1])
cabeza_ = crece(cabeza_)
c.deformar(agranda)
c.ojos = {l: (p, r * (1 + MAS)) for l, (p, r) in c.ojos.items()}

# ---------- el torso y los brazos
PECHO_F = [[(.020 * x, .752), (.085 * x, .716), (.165 * x, .712), (.232 * x, .752), (.262 * x, .815)] for x in (-1, 1)]
SURCOS = []                                           # entre músculo y músculo: (curva, hondo, ancho)
for l, x in LADOS:
    s_, i_ = SUP[l], INF[l]
    SURCOS += [([s_(-.02, 38), s_(.20, 30), s_(.40, 42), s_(.56, 72)], .0105, .011),      # el deltoides, por adelante
               ([s_(.02, 165), s_(.24, 150), s_(.42, 125), s_(.57, 82)], .0095, .011),       # y por atrás
               ([s_(.56, 78), s_(.72, 84), s_(.92, 80)], .0070, .010),                             # entre el bíceps y el tríceps
               ([s_(.45, -40), s_(.70, -52), s_(.95, -48)], .0060, .010),
               ([i_(.02, 40), i_(.30, 55), i_(.60, 62)], .0062, .009), ([i_(.05, 100), i_(.35, 110), i_(.70, 112)], .0055, .009), ([i_(.08, -30), i_(.35, -20), i_(.75, -8)], .0045, .008)]
CARA_CICATRIZ = [(-.108, 1.262), (-.090, 1.215), (-.092, 1.160), (-.070, 1.112)]


def musculos(P):
    """Lo que se le esculpe al torso: de frente, de atrás, y a lo largo de los brazos."""
    x, y, z = np.abs(P[..., 0]), P[..., 1], P[..., 2]
    fr, at = paso_suave(-.14, -.20, y) * (z < .97) * paso_suave(.34, .28, x), paso_suave(-.05, .0, y) * paso_suave(.36, .30, x)
    r = np.zeros(len(P))
    q = np.nonzero(fr > 0)[0]
    Q, f = P[q], fr[q]
    m = np.stack([np.abs(Q[:, 0]), Q[:, 1], Q[:, 2]], 1)
    r[q] += f * (-.015 * raya(m, PECHO_F[1], .013, (0, 2), .1) - .009 * raya(Q, [(0, .93), (0, .85), (0, .735)], .012, (0, 2), .3) + .006 * np.exp(-(((m[:, 0] - .13) / .09) ** 2 + ((m[:, 2] - .765) / .04) ** 2))
                 - .006 * raya(Q, [(0, .70), (0, .60), (0, .53)], .013, (0, 2), .3)
                 - .012 * np.exp(-((Q[:, 0] / .013) ** 2 + ((Q[:, 2] - .515) / .017) ** 2)) + .004 * np.exp(-((np.hypot(Q[:, 0] / .030, (Q[:, 2] - .515) / .032) - 1) / .35) ** 2)      # el ombligo
                 - .0055 * raya(Q, [(-.23, .640), (-.10, .626), (.10, .630), (.23, .645)], .010, (0, 2), .3) - .0045 * raya(Q, [(-.20, .470), (0, .452), (.20, .470)], .010, (0, 2), .3)
                 - .007 * raya(m, [(.02, .935), (.12, .925), (.24, .915)], .011, (0, 2), .3)                             # la clavícula
                 - .006 * raya(m, [(.27, .70), (.255, .62), (.23, .55)], .014, (0, 2), .3))
    q = np.nonzero(at > 0)[0]
    Q, f = P[q], at[q]
    m = np.stack([np.abs(Q[:, 0]), Q[:, 1], Q[:, 2]], 1)
    r[q] += f * (-.016 * raya(Q, [(0, .96), (0, .75), (0, .60), (0, .44)], .017, (0, 2), .12)
                 + .010 * np.exp(-(((m[:, 0] - .055) / .026) ** 2 + ((m[:, 2] - .60) / .16) ** 2))                         # los dos cordones de la espalda
                 - .010 * raya(m, [(.075, .92), (.105, .82), (.180, .735), (.260, .735)], .013, (0, 2), .15)             # el omóplato
                 + .008 * np.exp(-(((m[:, 0] - .165) / .060) ** 2 + ((m[:, 2] - .845) / .055) ** 2))
                 - .008 * raya(m, [(.02, .70), (.09, .62), (.17, .50)], .016, (0, 2), .2)
                 - .008 * raya(m, [(.13, .56), (.22, .535), (.31, .55)], .010, (0, 2), .3) - .007 * raya(m, [(.12, .485), (.22, .465), (.31, .48)], .010, (0, 2), .3))      # los rollos
    q = np.nonzero(x > .20)[0]
    for pts, hondo, w in SURCOS:
        p_ = np.asarray(pts)
        k = q[((P[q] > p_.min(0) - .05) & (P[q] < p_.max(0) + .05)).all(1)]
        r[k] -= hondo * raya(P[k], pts, w)
    return r


a = Arcilla((-.62, -.70, .30), (.62, .26, 1.24), .0034)
a.cuerpo(c.V, c.T)
a.bola((0, -.165, .53), (.285, .235, .185), k=.10)                                         # la panza
for l, x in LADOS:
    a.bola((.122 * x, -.250, .800), (.135, .072, .085), k=.030)                             # el pecho
    a.bola((.16 * x, .03, .85), (.14, .06, .11), k=.05)                                     # y los hombros por atrás
    a.bola(SUP[l](.18, 80) - .055 * C.M.unidad(SUP[l](.18, 80) - SUP[l].a - .18 * (SUP[l].b - SUP[l].a)), (.085, .085, .085), k=.04)      # el deltoides
    a.curva([A["neck_01"] + (.05 * x, .05, .02), (.16 * x, -.06, .985), (.27 * x, -.09, .955)], [.050, .052, .030], k=.05)      # el trapecio
a.relieve(musculos, .02)
a.relieve(lambda P: .0012 * fractal(P, 22, 3), .01)


def de_mano(P):
    """Más de 0, del lado de la mano: se corta en la muñeca, y la juntura queda abajo del brazalete."""
    r = np.full(P.shape[:-1], -9.0)
    for l, x in LADOS:
        k = (P[..., 0] * x > .02) & (P[..., 1] < -.50)
        r = np.where(k, (P - (A[f"hand_{l}"] - INF[l].e * .030)) @ INF[l].e, r)
    return r


torso = C.recorta(a, lambda P: (P[:, 2] > .36) & (plano(chica(P)) < .060) & (de_mano(P) < 0))

_piel = BVHTree.FromPolygons(torso[0].tolist(), torso[1].tolist())      # de acá en más se apoya en lo esculpido
VENAS = []
for l, x in LADOS:
    s_, i_ = SUP[l], INF[l]
    VENAS += [[s_(.50, 5), s_(.62, 18), s_(.80, 6), s_(.98, 14)], [i_(.05, 14), i_(.25, 30), i_(.45, 16), i_(.72, 34)], [i_(.25, 30), i_(.42, 52), i_(.60, 46), i_(.80, 70)], [i_(.15, 92), i_(.40, 76), i_(.66, 90)],
              [s_(.12, 62), s_(.30, 70), s_(.44, 60)]]
CICATRICES = [([pega((.10, -.2, .86), (.1, -1, 0), .3), pega((.14, -.2, .80), (.1, -1, 0), .3), pega((.20, -.2, .765), (.1, -1, 0), .3)], .0055),
              ([pega((-.15, -.2, .60), (-.2, -1, 0), .3), pega((-.11, -.2, .565), (-.1, -1, 0), .3), pega((-.02, -.2, .555), (0, -1, 0), .3)], .0050),
              ([SUP["r"](.24, 60), SUP["r"](.34, 78), SUP["r"](.40, 98)], .0050), ([SUP["r"](.20, 72), SUP["r"](.30, 90), SUP["r"](.36, 108)], .0045),
              ([INF["l"](.22, 60), INF["l"](.40, 50), INF["l"](.52, 64)], .0042),
              ([pega((.10, 0, .84), (.1, 1, 0), .3), pega((.0, 0, .765), (0, 1, 0), .3), pega((-.10, 0, .70), (-.1, 1, 0), .3)], .0060),
              ([pega((.16, 0, .80), (.1, 1, 0), .3), pega((.08, 0, .71), (0, 1, 0), .3), pega((0, 0, .665), (-.1, 1, 0), .3)], .0050)]

# ---------- las manos: una arcilla fina para la izquierda, y la otra es ésa dada vuelta
DEDOS = ("index", "middle", "ring", "pinky")
m_ = Arcilla((.10, -.92, .33), (.58, -.52, .70), .0019)
m_.cuerpo(c.V, c.T, infla=.0022)
_W, _d0 = np.array(A["hand_l"]), C.M.unidad(A["middle_01_l"] - A["hand_l"])
_lado = C.M.unidad(np.cross(_d0, np.cross(A["index_01_l"] - A["pinky_01_l"], _d0)))      # del meñique al índice
_curva = A["middle_03_l"] - A["middle_01_l"]
_palma = C.M.unidad(np.cross(_d0, _lado))
_palma = _palma * np.sign(_curva @ _palma)            # para donde se cierran los dedos
NUDOS = [np.array(A[f"{d}_0{i}_l"]) for d in DEDOS for i in (1, 2, 3)] + [np.array(A[f"thumb_0{i}_l"]) for i in (2, 3)]
for i, q in enumerate(NUDOS):                         # nudillos gruesos
    m_.bola(q - _palma * (.008 if i % 3 == 0 and i < 12 else .002), (.0180 if i % 3 == 0 and i < 12 else .0160), k=.010)
for d in DEDOS:                                       # los tendones del dorso
    q = np.array(A[f"{d}_01_l"])
    m_.curva([_W + .30 * (q - _W) - _palma * .016, _W + .65 * (q - _W) - _palma * .017, q - _palma * .014], [.004, .006, .008], k=.012)
m_.bola((A["thumb_01_l"] + A["thumb_02_l"]) / 2 + _palma * .010, .027, k=.02)              # el pulpejo
m_.relieve(lambda P: .0009 * fractal(P, 40, 3), .008)
mano_ = C.recorta(m_, lambda P: ((P - (_W - INF["l"].e * .030)) @ INF["l"].e > -.022) & (np.linalg.norm(P - _W, axis=1) < .36))

VERDE, OLIVA, OCRE, SOMBRA, ROJO = (C.lineal(q) for q in ((.450, .515, .235), (.250, .315, .135), (.64, .57, .28), (.13, .125, .055), (.42, .20, .11)))


def cuero_vivo(Q, fino=1.0):
    """El grano de la piel curtida, en casilleros de alto: placas chicas, arrugas cruzadas y alguna verruga."""
    d1, d2, _ = celdas(Q + .010 * np.stack([ruido(Q, 30, i) for i in range(3)], -1), (95, 95, 120))
    r = .00075 * paso_suave(0, .30, d2 - d1)
    r = r - .0013 * paso_suave(.90, .985, lomos(Q, (30, 30, 62), 2, 7)) - .0009 * paso_suave(.90, .985, lomos(Q, (62, 62, 30), 2, 9)) + .0009 * fractal(Q, 55, 2, 5)
    d1, _, q = celdas(Q, 21, 5)
    return fino * .8 * r + .0022 * paso_suave(.24, .06, d1) * (q > .84)


def venas(Q):
    r = np.zeros(len(Q))
    for v in VENAS:
        p_ = np.asarray(v)
        k = np.nonzero(((Q > p_.min(0) - .03) & (Q < p_.max(0) + .03)).all(1))[0]
        if len(k):
            r[k] = np.maximum(r[k], raya(Q[k] + .006 * np.stack([ruido(Q[k], 22, i) for i in range(3)], -1), v, .0062, afina=.12))
    return r


def cicatrices(Q, q_=None):
    """(el cordón, los puntos con que se la cosieron)"""
    r, pt = np.zeros(len(Q)), np.zeros(len(Q))
    for pts, w in CICATRICES:
        p_ = np.asarray(pts)
        k = np.nonzero(((Q > p_.min(0) - .04) & (Q < p_.max(0) + .04)).all(1))[0]
        if len(k):
            d, t = cerca_de(Q[k] + .004 * np.stack([ruido(Q[k], 40, i) for i in range(3)], -1), pts, 14)
            borde = paso_suave(0, .06, t) * paso_suave(1, .94, t)
            r[k] = np.maximum(r[k], np.exp(-(d / (w * (.6 + .4 * np.sin(t * 40) ** 2))) ** 2) * borde)
            pt[k] = np.maximum(pt[k], (np.abs((t * 9) % 1 - .5) < .10) * paso_suave(w * 3.4, w * 2.6, d) * borde)
    if q_ is not None:
        r = np.maximum(r, raya(q_, CARA_CICATRIZ, .0050, (0, 2), .08) * (q_[:, 1] < -.2))
    return r, pt


def piel(d):
    N = d.N
    f, m = c.foto(d.P, "middleage_caucasian_male")
    P = chica(d.P)
    lib = (plano(P) > 0) & (P[:, 2] > .88)                                     # la cabeza; las manos, adelante, también pasan del plano
    luz = f @ (.3, .59, .11)
    rel = np.clip(luz / np.median(luz), .3, 1.6) ** .8
    rojo = f[:, 0] / np.maximum(f[:, 1], 1e-4)
    rojo = np.clip((rojo / np.median(rojo) - 1.08) * 2.2, 0, 1)
    man, man2 = fractal(P, 6, 4, 3), fractal(P, 19, 4, 13)
    lomo = paso_suave(-.3, .6, N[:, 2] + N[:, 1] * .7)                         # la espalda y los hombros, más curtidos
    col = mezcla(VERDE, OLIVA, np.clip(.44 + 1.1 * man + .65 * man2 + .40 * lomo, 0, 1))
    claro = paso_suave(.2, 1, -N[:, 1]) * paso_suave(1.02, .84, P[:, 2] + .05 * man2) * paso_suave(.36, .20, np.abs(P[:, 0]) + .04 * man)
    col = mezcla(col, OCRE, np.clip(.42 * claro + .30 * paso_suave(.15, .6, fractal(P, 11, 3, 21)) + .30 * paso_suave(.3, 1.6, d.cav), 0, .7))      # ocre en lo que asoma, como en su lámina
    pin = paso_suave(.40, .62, fractal(P, 46, 3, 8) + .30 * man + .12 * lomo)      # manchas como de sapo, más en la espalda
    col = mezcla(col, SOMBRA, .50 * pin * (.45 + .55 * lomo))
    ore = np.clip(m["ears"] + paso_suave(.12, .16, np.abs(P[:, 0])) * lib, 0, 1)
    fina = paso_suave(.140, .185, np.abs(P[:, 0])) * lib * (P[:, 2] > 1.12)
    nariz = np.exp(-(((P[:, 0]) / .036) ** 2 + ((P[:, 2] - 1.105) / .03) ** 2)) * (P[:, 1] < -.36)
    nudo = sum(np.exp(-(((d.P * (np.sign(d.P[:, :1]) * (1, 0, 0) + (0, 1, 1)) - q) / .017) ** 2).sum(1)) for q in NUDOS) if (np.abs(P[:, 1]) > .55).any() else 0
    col = mezcla(col, ROJO, np.clip(.40 * rojo + .42 * fina + .34 * nariz + .30 * np.clip(nudo, 0, 1), 0, .75))
    col = col * rel[:, None]
    # la barba al ras: el mentón, las quijadas y arriba del labio
    ras = lib * (P[:, 1] < -.20) * np.clip(paso_suave(1.050, 1.015, P[:, 2]) + 1.2 * np.exp(-((P[:, 2] - 1.078) / .009) ** 2 - (P[:, 0] / .042) ** 4) * (P[:, 1] < -.36), 0, 1)
    ras = ras * paso_suave(-.45, .25, ruido(P, 210, 5) + .5 * ruido(P, 24, 6))
    col = mezcla(col, C.lineal((.055, .055, .035)), .62 * ras)
    lab = np.clip(m["lips"] + 1.0 * lib * raya(P, [(-.056, 1.045), (0, 1.041), (.056, 1.045)], .0085, (0, 2), .1) * (P[:, 1] < -.36), 0, 1)
    col = mezcla(col, C.lineal((.29, .22, .13)) * (1 + .35 * lomos(P, (170, 40, 30), 1, 2)[:, None]), .50 * lab)
    pez = m["nipple"]
    col = mezcla(col, C.lineal((.30, .235, .115)) * (1 - .4 * paso_suave(.75, 1, pez))[:, None], .75 * paso_suave(.25, .75, pez + .25 * ruido(P, 90, 4)))
    una = paso_suave(.35, .75, m["fingernails"])
    col = mezcla(col, C.lineal((.46, .38, .20)) * (1 - .35 * lomos(P, 60, 2, 3))[:, None], una)
    ojera = sum(np.exp(-(((P - (.050 * x, -.344, 1.172)) / (.036, .05, .024)) ** 2).sum(1)) for x in (-1, 1))
    col = mezcla(col, SOMBRA * .55 + ROJO * .06, .78 * np.clip(ojera, 0, 1))
    # la mugre se mete en lo hondo, y lo que roza queda gastado
    col = mezcla(col, col * (.42, .37, .31), paso_suave(.05, 1.1, -d.cav)) * (1 + .24 * paso_suave(.2, 1.5, d.cav))[:, None]
    ve = venas(d.P)
    col = mezcla(col, col * (.62, .78, .80), .60 * ve)
    veo = paso_suave(.86, .95, lomos(P, 17, 2, 12)) * fina
    col = mezcla(col, ROJO * .7, .60 * veo)
    ci, pt = cicatrices(d.P, np.where(lib[:, None], P, 9))
    col = mezcla(col, C.lineal((.60, .46, .33)), .72 * ci)
    col = mezcla(col, C.lineal((.24, .13, .09)), .55 * pt * (1 - ci))
    ce = ceja(P) * lib
    pelos = lomos(np.stack([np.abs(P[:, 0]) - 1.3 * P[:, 2], P[:, 1], .1 * P[:, 2]], 1), (190, 40, 40), 2, 4)
    col = mezcla(col, mezcla((.012, .010, .009), (.085, .068, .052), pelos ** 3), np.clip(ce, 0, 1) * .96)
    grasa = lib * (P[:, 1] < -.30) * paso_suave(1.09, 1.13, P[:, 2])           # la frente y la nariz, con algo de brillo

    def alto(Q):
        q = chica(Q)
        r = cuero_vivo(Q, .75) if not len(Q) or plano(q).mean() < 0 else cuero_vivo(q, .55) + .0010 * fractal(q, 130, 2, 31)
        c_, p_ = cicatrices(Q, np.where((plano(q) > 0)[:, None], q, 9))
        r = r + .0036 * venas(Q) + .0030 * c_ - .0016 * p_
        k = ceja(q) * (plano(q) > 0)
        r = r + .0035 * k * lomos(np.stack([np.abs(q[:, 0]) - 1.3 * q[:, 2], q[:, 1], .1 * q[:, 2]], 1), (190, 40, 40), 2, 4)
        if (np.abs(Q[:, 1]) > .55).any():                                       # las arrugas de los nudillos, a lo ancho del dedo
            M_ = Q * np.where(Q[:, :1] < 0, (-1, 1, 1), (1, 1, 1))
            for n_ in NUDOS:
                v = M_ - n_
                g = np.exp(-((v / .015) ** 2).sum(1)) * (v @ _palma < .004)
                r = r - .0016 * g * paso_suave(.3, .9, np.abs(np.sin((v @ _d0) * 420 + 1.2 * ruido(M_, 60, 2))))
        return r
    rug = .57 + .16 * man2 - .12 * grasa - .16 * lab + .14 * paso_suave(0, 1.2, -d.cav) + .06 * lomo - .10 * ci - .30 * una - .10 * ojera + .06 * pin
    return dict(color=C.srgb(col), rug=np.where(ce > .5, .55, rug), piel=np.where(ce > .5, 0, .78 * (1 - .8 * una) + .22 * fina), alto=alto)


A_QUIEN = {h: "genio" for h in c.huesos} | {"spine_02": "lomo", "spine_03": "pecho", "neck_01": "cuello", "head": "cabeza"}
for l, s in MP.items():
    A_QUIEN |= {f"clavicle_{l}": "pecho", f"upperarm_{l}": f"brazo_{s}", f"lowerarm_{l}": f"antebrazo_{s}", f"hand_{l}": f"mano_{s}"}
    A_QUIEN |= {f"{d}_0{i}_{l}": f"dedos_{s}" if i == 1 else f"puntas_{s}" for d in DEDOS for i in (1, 2, 3)} | {f"thumb_0{i}_{l}": f"pulgar_{s}" for i in (1, 2, 3)}
PANZA = np.array((0, -.22, .55))


def piel_mano(d):
    """Las manos se abren y se mueven: que no lleven pegada la sombra de cuando estaban cerradas."""
    return piel(d) | dict(ao=.55 + .45 * d.ao)


def con_el_cuerpo(P):
    ns, W = c.pesos(P, A_QUIEN)
    k = .75 * np.exp(-(((P - PANZA) / (.26, .20, .15)) ** 2).sum(1)) * (1 - sum(W[:, i] for i, n in enumerate(ns) if n.startswith(("brazo", "antebrazo", "mano", "dedos", "puntas", "pulgar"))))
    return ns + ["panza"], np.concatenate([W * (1 - k)[:, None], k[:, None]], 1)


_pt = {}


def con_el_torso(P):
    """Lo mismo, emparejado: donde el pecho o la axila casi tocan el brazo, los pesos saltaban de uno a otro y al levantarlo se rasgaba."""
    if not _pt:
        V, T_ = torso
        ns, W = con_el_cuerpo(V)
        ar = np.concatenate([T_[:, [0, 1]], T_[:, [1, 2]], T_[:, [2, 0]]])
        ar = np.concatenate([ar, ar[:, ::-1]])
        n = np.maximum(np.bincount(ar[:, 0], minlength=len(V)), 1)[:, None]
        for _ in range(150):
            W = np.stack([np.bincount(ar[:, 0], W[ar[:, 1], k], len(V)) if W[:, k].any() else W[:, k] for k in range(W.shape[1])], 1) / np.where(W.any(0), n, 1)
        _pt.update(ns=ns, W=W / W.sum(1, keepdims=True))
    f, w = C.cercanos(_piel, *torso, P)
    return _pt["ns"], (w[..., None] * _pt["W"][torso[1][f]]).sum(1)


def con_la_cabeza(P):
    """Las orejas, aparte: se mueven solas."""
    ns, W = con_el_cuerpo(P)
    q = chica(P)
    k = [paso_suave(.140, .200, q[:, 0] * x) * paso_suave(1.10, 1.18, q[:, 2]) for x in (1, -1)]
    return ns + ["oreja_i", "oreja_d"], np.concatenate([W * (1 - k[0] - k[1])[:, None], k[0][:, None], k[1][:, None]], 1)


# ---------------------------------------------------------------- los brazaletes: la misma piel, inflada y cortada
def brazalete(tr, t0, t1, grueso, paso=.0021):
    """Un aro macizo que calza en el brazo. Devuelve la malla y con qué pintarlo."""
    p0, p1 = tr.a + (tr.b - tr.a) * t0, tr.a + (tr.b - tr.a) * t1
    mitad = (t1 - t0) / 2 * tr.largo
    v = lambda P: ((P - (p0 + p1) / 2) @ tr.e) / mitad                        # de -1 a 1, a lo largo
    b = Arcilla(np.minimum(p0, p1) - .115, np.maximum(p0, p1) + .115, paso)
    b.cuerpo(c.V, c.T, infla=grueso)

    def labrado(P):
        t, g = np.abs(v(P)), tr.va(P)[2]
        r = .0060 * paso_suave(.74, .80, t) * paso_suave(1.0, .95, t) + .0030 * np.exp(-((t - .66) / .05) ** 2) * (.6 + .4 * np.sin(g * 44))
        u = ((g * 8 / (2 * np.pi)) % 1 - .5) * 2
        return r + .0050 * np.sqrt(np.clip(1 - (u / .42) ** 2 - (t / .40) ** 2, 0, 1)) + .0018 * np.exp(-((np.hypot(u / .60, t / .56) - 1) / .12) ** 2)
    b.relieve(labrado, .012)
    q = np.argwhere(np.ones(b.F.shape, bool)).reshape(*b.F.shape, 3) * b.paso + b.o
    b.F = np.maximum(b.F, ((np.abs(v(q)) - 1) * mitad).astype(np.float32))
    m = b.malla()
    return C.recorta(m, lambda P: np.linalg.norm(np.cross(P - p0, tr.e), axis=1) < .13)


def alhaja(tr, t0, t1):
    def pinta(d):
        t = np.abs((tr.va(d.P)[0] - (t0 + t1) / 2) * 2 / (t1 - t0))
        g = tr.va(d.P)[2] * 8 / (2 * np.pi)
        u = ((g % 1) - .5) * 2
        gema = ((u / .42) ** 2 + (t / .40) ** 2 < .96)
        roja = np.floor(g) % 2 == 0
        viejo = paso_suave(.1, 1.4, -d.cav)
        col = mezcla(mezcla((.86, .60, .22), (.95, .74, .36), np.clip(.5 + fractal(d.P, 30, 3), 0, 1)), (.24, .14, .05), .8 * viejo)
        piedra = np.where(roja[:, None], (.50, .03, .05), (.03, .36, .38)) * (.7 + .6 * paso_suave(.4, -.4, u * .7 + t))[:, None]
        return dict(color=np.where(gema[:, None], piedra, col), rug=np.where(gema, .10, .30 + .10 * fractal(d.P, 60, 3) + .25 * viejo), metal=1.0 * ~gema, alto=lambda Q: .0006 * fractal(Q, 120, 2, 4) * 1.0)
    return pinta


PUNO, ALTO_ = (.735, .950), (.61, .70)
puno_ = brazalete(INF["l"], *PUNO, .0065)
del_brazo = brazalete(SUP["l"], *ALTO_, .0065)


# ---------------------------------------------------------------- lo demás de la cabeza
NEGRO = (.030, .027, .025)
p = Arcilla((-.13, -.46, .84), (.13, .34, 1.66), .0020)
COPETE = [(0, -.150, 1.375), (0, -.142, 1.435), (0, -.090, 1.512), (0, .025, 1.556), (0, .150, 1.525), (0, .245, 1.435)]
_cc = suave(COPETE, 40)
_ct = C.M.unidad(np.gradient(_cc, axis=0))
_cr = suave([.028, .020, .034, .044, .034, .010], 40)
p.curva(COPETE, [.030, .022, .032, .036, .024, .002])
_az = np.random.RandomState(11)
for k in range(26):                                   # el rodete, de a mechones
    g0, r0, largo = 2 * np.pi * (k + .5 * _az.uniform()) / 26, .72 + .48 * _az.uniform(), int(40 * (.78 + .22 * _az.uniform()))
    i = np.linspace(1, largo, 7).astype(int)
    g = g0 + .5 * np.linspace(0, 1, 7) + .15 * _az.uniform(-1, 1, 7)
    b_ = np.cross(_ct[i], (1, 0, 0))
    pts = _cc[i] + (_cr[i] * r0)[:, None] * (np.cos(g)[:, None] * (1, 0, 0) + np.sin(g)[:, None] * b_)
    p.curva(pts, np.interp(np.linspace(0, 1, 7), (0, .15, .5, .85, 1), (.006, .0075, .0090, .0055, .0010)), k=.0022)
for x in (-.017, .017):                               # la barbita: un cuerpo tupido, para que no se vea el mentón entre medio
    p.curva([(1.5 * x, -.388, 1.026), (1.5 * x, -.394, .985), (x, -.396, .940), (.4 * x, -.396, .895)], [.020, .024, .019, .004], k=.010)
for k in range(23):                                   # y encima, mechones que nacen en todo el mentón, ondean y cada uno termina donde quiere
    u, w = (k - 11) / 11, (k * 7 % 5) / 4
    y0 = -.408 + .050 * u * u + .034 * w
    fin = np.array((.022 * u + .012 * _az.uniform(-1, 1), y0 - .012 + .012 * _az.uniform(-1, 1), .872 + .052 * abs(u) + .040 * _az.uniform()))
    o = .0045 * _az.uniform(-1, 1)
    p.curva([(.046 * u, y0 + .012, 1.024), (.045 * u + o, y0 - .006, .992), (.034 * u - o, y0 - .012, .950), (.027 * u + o, y0 - .013, .915), fin], [.0050, .0072, .0068, .0048, .0008], k=.0050)


def hebras(P, sem=2):
    """El pelo corre a lo largo del rodete; en la barbita, para abajo."""
    r = lomos(P, (230, 90, 16), 2, sem)
    q = np.nonzero(P[:, 2] > 1.38)[0]
    for a_ in range(0, len(q), 20000):
        i = q[a_:a_ + 20000]
        v = P[i][:, None] - _cc[None]
        k = (v ** 2).sum(2).argmin(1)
        v = v[np.arange(len(i)), k]
        g = np.arctan2(v[:, 0], v[:, 2] * _ct[k, 1] - v[:, 1] * _ct[k, 2]) + .012 * k
        s = (v * _ct[k]).sum(1) + k * .02
        r[i] = lomos(np.stack([np.cos(g) * .045, np.sin(g) * .045, s], 1), (270, 270, 7), 2, sem)
    return r


p = crece(p.malla())


def pelo(d):
    P = chica(d.P)
    k = hebras(P)
    raiz = paso_suave(1.40, 1.38, P[:, 2]) * (P[:, 2] > 1.2)
    return dict(color=mezcla(mezcla(NEGRO, (.23, .19, .155), k ** 3) * (1 - .72 * paso_suave(0, 1.2, -d.cav))[:, None], OLIVA ** .45, .3 * raiz), rug=.70 - .20 * k, alto=lambda Q: .0017 * hebras(chica(Q)))


def del_pelo(P):
    P = chica(P)
    k1 = paso_suave(1.40, 1.47, P[:, 2]) * (P[:, 2] > 1.38)
    k2 = k1 * paso_suave(-.05, .08, P[:, 1])
    b = (P[:, 2] < 1.2) * paso_suave(1.0, .93, P[:, 2])
    return ["cabeza", "copete", "copete_2", "barba"], np.stack([1 - k1 - b, k1 - k2, k2, b], 1)


t = np.linspace(0, 2 * np.pi, 41)[:-1]
_ej = C.M.unidad(np.array(COPETE[1]) - COPETE[0])
_u1 = np.array((1.0, 0, 0))
_u2 = np.cross(_ej, _u1)
anillo_ = [tubo(np.array((0, -.1465, z)) + .0370 * (np.cos(t)[:, None] * _u1 + np.sin(t)[:, None] * _u2), g * (1 + .12 * np.cos(t * w)), 10, cerrado=True) for z, g, w in ((1.396, .0058, 0), (1.408, .0082, 16), (1.420, .0058, 0))]
anillo_ = (np.concatenate([q[0] for q in anillo_]), np.concatenate([q[1] + 400 * i for i, q in enumerate(anillo_)]))

q = Arcilla((.02, -.48, 1.00), (.115, -.33, 1.215), .0014)
COLM = [(.046, -.378, 1.032), (.064, -.424, 1.056), (.079, -.432, 1.104), (.077, -.414, 1.172)]
q.curva(COLM, [.0165, .0155, .0110, .0010])
colmillo = crece(q.malla())


def marfil(d):
    P = chica(d.P)
    t = paso_suave(1.045, 1.12, P[:, 2])
    v = lomos(P, (150, 150, 10), 2, 1)
    col = mezcla(mezcla((.42, .29, .13), (.86, .79, .60), t), (.38, .26, .13), .45 * v ** 5)
    col = mezcla(col, (.93, .90, .80), .6 * paso_suave(1.135, 1.165, P[:, 2]))
    return dict(color=col * (.88 + .22 * fractal(P, 60, 3, 4))[:, None], rug=.34 + .25 * (1 - t), piel=.35, alto=lambda Q: .0010 * lomos(chica(Q), (150, 150, 10), 2, 1) + .0005 * fractal(Q, 90, 2))


def ojo(d):
    """El blanco amarillento con venitas, y el iris violeta de su lámina."""
    o, r = c.ojos["l"]
    v = C.M.unidad(d.P - o)
    mira = C.M.unidad(np.array((-.03, -1, -.10)))
    k = np.linalg.norm(np.cross(v, mira), axis=1)
    g = np.arctan2(v[:, 2] - mira[2], v[:, 0] - mira[0])
    iris = paso_suave(.53, .48, k)
    fibra = .5 + .5 * np.sin(g * 34 + 3 * np.sin(k * 24))
    col = mezcla((.90, .86, .72), (.60, .20, .12), .45 * paso_suave(.90, .97, lomos(v, 3.4, 3, 3)) + .38 * paso_suave(.62, 1, k)) * (1 - .45 * paso_suave(.10, .55, v[:, 2]))[:, None]
    dentro = mezcla(mezcla((.98, .50, .95), (.48, .08, .66), paso_suave(.17, .40, k)), (.10, .01, .16), paso_suave(.40, .49, k)) * (.70 + .45 * fibra)[:, None]
    col = mezcla(mezcla(col, dentro, iris), (.006, .003, .008), paso_suave(.205, .175, k))
    luz = paso_suave(.085, .055, np.hypot(v[:, 0] - mira[0] + .16, v[:, 2] - mira[2] - .17))
    col = mezcla(col, (1, .97, 1), luz)
    return dict(color=col, rug=.07, brilla=np.maximum(.50 * iris * paso_suave(.17, .21, k), .5 * luz), ao=np.clip(d.ao * 1.6, .55, 1))


t = np.linspace(0, 2 * np.pi, 37)[:-1]
aro_c = np.array((.143, -.206, 1.060))
aro_ = tubo(aro_c + np.stack([.012 * np.sin(t), .034 * np.sin(t), .043 * np.cos(t)], 1), .0095 - .0035 * paso_suave(.2, 1, np.cos(t)), 10, cerrado=True)


def oro(d):
    v = paso_suave(.1, 1.2, -d.cav)
    return dict(color=mezcla(mezcla((.86, .60, .22), (.96, .76, .38), np.clip(.5 + fractal(d.P, 40, 3), 0, 1)), (.30, .17, .06), .7 * v), rug=.27 + .12 * fractal(d.P, 70, 3) + .2 * v, metal=1, ao=.95, alto=lambda Q: .0005 * fractal(Q, 110, 2, 4))


# ---------------------------------------------------------------- la ropa
ALTO0 = c.V0[:, 2]
RODILLA, TOBILLO = c.r0["calf_l"][2], c.r0["foot_l"][2]


def en_reposo(P):
    f, w = c.cerca(P)
    return (w * ALTO0[c.T[f]]).sum(1)


CAD, ROD = np.array(A["thigh_l"]), np.array(A["calf_l"])
_e = C.M.unidad(ROD - CAD)
_u = C.M.unidad(np.cross(_e, (0, 0, 1)))
_w = np.cross(_u, _e)


def asiento(P):
    v = np.stack([np.abs(P[..., 0]), P[..., 1], P[..., 2]], -1) - CAD
    return paso_suave(.17, .02, v @ _e) * paso_suave(-.02, .08, P[..., 1])


def pliegue(P):
    """Tela floja sobre el muslo: caen del costado de la cadera y se juntan en la rodilla; atrás, contra la pantorrilla, se amontonan."""
    v = np.stack([np.abs(P[..., 0]), P[..., 1], P[..., 2]], -1) - CAD
    t_, g = v @ _e, np.arctan2(v @ _u, v @ _w)
    q = np.stack([np.cos(g), np.sin(g), t_ * 1.1 + .35 * np.sin(g + .5)], -1) + .16 * np.stack([fractal(P, 4, 2, i) for i in range(3)], -1)
    r = .62 * lomos(q, (1.9, 1.9, 2.6), 2, 1) ** 2 + .38 * lomos(q, (3.4, 3.4, 5.5), 1, 6) ** 2
    k = asiento(P)                                    # en la cola, donde nace el muslo, los pliegues cruzan de lado a lado: si no, salían todos de un punto
    return r * (1 - k) + k * (.20 + .60 * lomos(np.stack([P[..., 0] * .5, P[..., 1] * .5, P[..., 2] + .9 * P[..., 0] ** 2], -1) + .02 * np.stack([fractal(P, 4, 2, i) for i in range(3)], -1), (4, 4, 13), 2, 3) ** 2)


PANT, PIE = np.array(A["calf_l"]), np.array(A["foot_l"])
_pe = (PIE - PANT) / np.linalg.norm(PIE - PANT)
CORTE = .30                                           # a qué altura de la pantorrilla se frunce el pantalón, adentro del puño de la bota


def en_pantorrilla(P):
    """(a tanto del largo, de la rodilla al tobillo; a cuánto del eje)"""
    v = np.stack([np.abs(P[..., 0]), P[..., 1], P[..., 2]], -1) - PANT
    t_ = v @ _pe
    return t_ / np.linalg.norm(PIE - PANT), np.sqrt(np.maximum((v * v).sum(-1) - t_ * t_, 0))


def suelta(P):
    """Cuánto se despega la tela: nada en la cintura ni donde se frunce."""
    t_, r_ = en_pantorrilla(P)
    return paso_suave(.44, .35, P[..., 2]) * (1 - paso_suave(CORTE - .20, CORTE - .02, t_) * paso_suave(.165, .125, r_))


b = Arcilla((-.02, -.80, -.02), (.78, .52, .56), .0052)
b.cuerpo(c.V, c.T, ancho=14, infla=lambda P: .010 + (.012 + .052 * pliegue(P)) * suelta(P))
def media(m, cual):
    return C.recorta(m, lambda P: (P[:, 0] > 0) & cual(P))
r_ = b.malla()
bombacha = C.emparejar(C.recorta(r_, lambda P: (P[:, 0] > -.007) & ~((en_pantorrilla(P)[0] > CORTE + .02) & (en_pantorrilla(P)[1] < .16) & (en_reposo(P) < RODILLA)) & (P[:, 2] < .44) & (P[:, 1] > -.80) & ~((P[:, 1] < -.52) & (P[:, 2] > .35))))
# la bota: caña con arrugas que se amontonan en el tobillo, suela con su canto, puntera para arriba y un puño de cuero vuelto que muerde el pantalón
BOLA, PUNTA = np.array(A["ball_l"]), None
_suela = C.M.unidad(np.cross(BOLA - PIE, np.cross(PIE - PANT, BOLA - PIE)))      # para donde mira el empeine o la planta
_suela = _suela * (1 if _suela @ _pe > 0 else -1)                                # la planta: del lado al que apunta la pierna
_pd = C.M.unidad(BOLA - PIE)


def arrugas(P):
    t_, r_ = en_pantorrilla(P)
    q = t_ * 30 + 1.3 * np.sin(6 * P[..., 0] * 7) + 2.2 * fractal(P, 7, 2, 5)
    return np.abs(np.sin(q)) ** .7 * paso_suave(.45, .85, t_) * paso_suave(1.22, 1.0, t_)


b2 = Arcilla((-.02, -.60, -.02), (.62, .60, .42), .0036)
b2.cuerpo(c.V, c.T, ancho=12, infla=lambda P: .015 + .012 * paso_suave(.95, .45, en_pantorrilla(P)[0]))
b2.curva([PIE + .04 * _pd + .010 * _suela, PIE + .5 * (BOLA - PIE), BOLA, BOLA + .055 * _pd - .004 * _suela, BOLA + .105 * _pd - .030 * _suela, BOLA + .125 * _pd - .080 * _suela], [.046, .052, .050, .036, .020, .004], k=.030)
_tal = PIE - .045 * _pd + .030 * _suela
b2.curva([_tal, PIE + .02 * _pd + .042 * _suela], [.040, .036], k=.022)                                            # el talón
b2.relieve(lambda P: .0095 * arrugas(P) - .0040, .02)


def en_suela(P):
    """A qué altura del pie, desde la planta: 0 en la planta, y para adentro crece."""
    v = np.stack([np.abs(P[..., 0]), P[..., 1], P[..., 2]], -1) - PIE
    return .046 - v @ _suela, v @ _pd


def _canto(P):
    h_, l_ = en_suela(P)
    return np.exp(-((h_ - .012) / .0055) ** 2) * paso_suave(-.09, -.05, l_) * paso_suave(.24, .16, l_)


b2.relieve(lambda P: .0060 * _canto(P), .014)
_pt_ = Tramo(PANT, PIE, 1)
b2 = b2.malla()
bota = C.emparejar(C.recorta(b2, lambda P: (P[:, 0] > 0) & (en_pantorrilla(P)[0] > CORTE - .03) & (en_pantorrilla(P)[1] < .22)))
cu = Arcilla(PANT + _pe * .22 * np.linalg.norm(PIE - PANT) - .20, PANT + _pe * .46 * np.linalg.norm(PIE - PANT) + .20, .0034)
cu.cuerpo(c.V, c.T, ancho=22, infla=lambda P: .027 + .010 * paso_suave(.44, .28, en_pantorrilla(P)[0]))
_cg = np.argwhere(np.ones(cu.F.shape, bool)).reshape(*cu.F.shape, 3) * cu.paso + cu.o
_ct_, _cr_ = en_pantorrilla(_cg)
_cl = np.linalg.norm(PIE - PANT)
cu.F = np.maximum(np.maximum(cu.F, (np.abs(_ct_ - .345 - .012 * np.sin(5 * _cg[..., 0] * 7)) - .062) * _cl), _cr_ - .20).astype(np.float32)
cu.relieve(lambda P: .0040 * np.exp(-((np.abs(en_pantorrilla(P)[0] - .345) - .050) / .006) ** 2) + .0012 * fractal(P, 20, 2), .012)
puno_bota = C.recorta(cu.malla(), lambda P: P[:, 0] > 0)


def cuero_vuelto(d):
    """El puño de la bota: cuero claro, con un galón de oro en cada canto."""
    t_ = en_pantorrilla(d.P)[0]
    filo = np.exp(-((np.abs(t_ - .345) - .050) / .0075) ** 2)
    g = _pt_.va(np.stack([np.abs(d.P[:, 0]), d.P[:, 1], d.P[:, 2]], 1))[2]
    rombo = (np.abs(((g * 12 / (2 * np.pi)) % 1) - .5) * 1.1 + np.abs(t_ - .345) / .060) < .42
    col = mezcla((.24, .15, .085), (.40, .26, .15), np.clip(.5 + .8 * fractal(d.P, 12, 3) + .4 * d.cav, 0, 1))
    oro_ = np.maximum(filo, 1.0 * rombo)
    return dict(color=mezcla(col, np.array((.84, .60, .24)) * (1 - .5 * paso_suave(.1, 1.2, -d.cav))[:, None], oro_), rug=.62 - .30 * oro_, metal=.9 * (oro_ > .5), alto=lambda Q: .0008 * fractal(Q, 90, 2))


def tela(d):
    """Seda brocada: el hilo, el brillo en los lomos del pliegue, y flores de oro en fila que siguen la pierna."""
    P = d.P
    k = pliegue(P)
    v_ = np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1) - CAD
    u, w = np.arctan2(v_ @ _u, v_ @ _w) * 7 / np.pi, (v_ @ _e) * 13.0
    k_ = asiento(P) > .5
    u, w = np.where(k_, P[:, 0] * 13, u), np.where(k_, (P[:, 2] + .25 * P[:, 1]) * 13, w)
    fila = np.floor(w)
    fu, fw = (u + .5 * (fila % 2)) % 1 - .5, w % 1 - .5
    g, r = np.arctan2(fw, fu * 1.3), np.hypot(fu * 1.3, fw)
    flor = paso_suave(.02, -.02, r - .26 * (.68 + .32 * np.cos(5 * g))) * (r > .07)
    tallo = paso_suave(.035, .015, np.abs(fu - .10 * np.sin(fw * 7))) * (fw < -.16) * (fw > -.44)
    v = np.clip(.31 + .34 * (k - .42) + .10 * d.cav + .05 * fractal(P, 4, 3) + .03 * fractal(P, 40, 2, 3), .07, .85)
    col, z0 = np.stack([v, v, v], 1), en_reposo(P)
    tp, rp = en_pantorrilla(P)
    puno = (tp > CORTE - .085) & (rp < .17) & (z0 < RODILLA)                   # lo que se frunce adentro del puño de la bota, liso
    bordado = ~puno & (np.maximum(flor, .8 * tallo) > .5)
    col = np.where(bordado[:, None], np.array((.80, .57, .22)) * (.75 + .5 * np.clip(k, 0, 1))[:, None], col)
    return dict(color=col, rug=np.where(bordado, .40, .50 + .08 * fractal(P, 24, 2)), metal=.75 * bordado, reino=1.0 * ~bordado,
                alto=lambda Q: .0011 * lomos(Q, (26, 9, 26), 2, 8) + .0009 * fractal(Q, 38, 2, 4))


def cuero(d):
    """Cuero negro gastado: pardo donde roza, con brillo de grasa en los lomos; la costura del empeine, y la suela, clara."""
    v = fractal(d.P, 12, 4)
    h_, l_ = en_suela(d.P)
    es_suela = paso_suave(.017, .013, h_ + .003 * v) * paso_suave(-.09, -.05, l_)
    puntada = np.exp(-((h_ - .024) / .0022) ** 2) * (np.sin(l_ * 420) > -.1) * paso_suave(-.05, -.02, l_) * paso_suave(.20, .16, l_)
    costura = np.exp(-(d.P[:, 0] - PIE[0] - (l_ * _pd[0])) ** 2 / .0016 ** 2) * (h_ > .03) * paso_suave(.02, .05, l_)
    gasto = np.clip(paso_suave(.15, 1.2, d.cav) + .5 * paso_suave(.25, .6, v), 0, 1)
    col = mezcla((.115, .088, .068), (.235, .175, .130), np.clip(.45 + .7 * v, 0, 1))
    col = mezcla(col, (.43, .31, .21), .70 * gasto) * (1 - .55 * paso_suave(.05, 1.1, -d.cav))[:, None]
    col = mezcla(col, np.array((.40, .29, .18)) * (.8 + .5 * v)[:, None], es_suela)
    col = mezcla(mezcla(col, (.62, .50, .32), .8 * puntada), (.03, .025, .02), .7 * costura)
    return dict(color=col, rug=np.clip(.46 + .14 * v + .10 * gasto + .30 * es_suela, 0, 1), alto=lambda Q: .0007 * fractal(Q, 90, 2) - .0016 * paso_suave(.90, .97, lomos(Q, (22, 22, 40), 2, 2)) * .35)


# la faja: cinco vueltas de lienzo, una encima de la otra, con su nudo y las dos puntas que caen
ZF = lambda P: .418 + .06 * (P[..., 1] + .10)                      # apenas caída adelante
giro_f = lambda P: np.arctan2(P[..., 0], -(P[..., 1] + .10))
VUELTAS = [(-.052, .9, .7, .000), (-.026, -1.0, 2.0, .010), (.000, .8, 3.6, .016), (.026, -.9, 5.1, .010), (.050, .7, .2, .001)]
f_ = Arcilla((-.46, -.50, .26), (.46, .26, .56), .0030)


_cu_g, _cu_z = np.linspace(-np.pi, np.pi, 97), np.linspace(-.075, .075, 7)
_cuerpo = BVHTree.FromPolygons(c.V.tolist(), c.T.tolist())


def _cintura():
    """A cuánto del eje está la piel, para cada lado y cada alto: así la faja ciñe, y atrás no queda en el aire."""
    R = np.zeros((97, 7))
    for i, g_ in enumerate(_cu_g):
        d_ = np.array((math.sin(g_), -math.cos(g_), 0))
        for k_, z_ in enumerate(_cu_z):
            p_ = np.array((0, -.10, 0)) + d_ * .60
            p_[2] = ZF(np.array((.27 * d_[0], -.10 + .27 * d_[1], 0))) + z_
            for bv in (_cuerpo, _piel):
                q_ = bv.ray_cast(Vector(p_), Vector(-d_), .58)[3]
                if q_ is not None and .60 - q_ < .42:
                    R[i, k_] = max(R[i, k_], .60 - q_)
    R[-1] = R[0]
    R = np.maximum(R, .7 * np.median(R))
    for _ in range(6):                                # el lienzo no copia cada hueco: los salva
        m_ = R.copy()
        m_[:-1] = np.maximum(m_[:-1], .25 * R[np.r_[95, 0:95]] + .5 * R[:-1] + .25 * R[np.r_[1:96, 0]])
        m_[-1] = m_[0]
        m_[:, 1:-1] = np.maximum(m_[:, 1:-1], .25 * R[:, :-2] + .5 * R[:, 1:-1] + .25 * R[:, 2:])
        R = m_
    return R + .006


_CIN = _cintura()
print("cintura:", _CIN.min(0).round(3), _CIN.max(0).round(3))


def _radio(g_, z):
    a_, b_ = (g_ + np.pi) / (2 * np.pi) * 96, np.clip((z + .075) / .025, 0, 5.999)
    i, k_ = np.clip(a_.astype(int), 0, 95), b_.astype(int)
    u, v = a_ - i, b_ - k_
    return (_CIN[i, k_] * (1 - u) + _CIN[i + 1, k_] * u) * (1 - v) + (_CIN[i, k_ + 1] * (1 - u) + _CIN[i + 1, k_ + 1] * u) * v


def _aro(P):                                          # a cuánto de la cintura, y a qué alto
    z = P[..., 2] - ZF(P)
    return np.hypot(P[..., 0], P[..., 1] + .10) - _radio(giro_f(P), z), z


def en_faja(P):
    a_, z = _aro(P)
    g = giro_f(P)
    m = None
    for z0, inc, fase, sale in VUELTAS:
        q = (np.sqrt(((a_ - sale - .004 * np.sin(g * 3 + fase * 2)) / .026) ** 2 + ((z - z0 - .009 * inc * np.sin(g + fase)) / .0225) ** 2) - 1) * .0225
        m = q if m is None else np.minimum(m, q) - np.maximum(.004 - np.abs(m - q), 0) ** 2 / .016
    return m


f_.pone(en_faja, (-.45, -.48, .28), (.45, .25, .55))
_ng = .43
NUDO = np.array((math.sin(_ng), -math.cos(_ng), 0)) * (float(_radio(np.array([_ng]), np.array([0.0]))[0]) + .022) + (0, -.10, .405)
f_.bola(NUDO, (.046, .034, .040), k=.010)
f_.curva([NUDO + (-.03, -.012, .034), NUDO + (.012, -.034, .006), NUDO + (.030, -.012, -.036)], [.012, .017, .012], k=.004)
vuelta = lambda P: np.sin((P[..., 2] - ZF(P)) * 460 + 2.5 * np.sin(giro_f(P) * 3 + .6) + 4 * fractal(P, 5, 2))
f_.relieve(lambda P: .0024 * vuelta(P) + .002 * fractal(P, 16, 2), .008)


def _punta(x0, dx, largo, sem):
    """Una punta de la faja, que cae sobre el muslo: ancha abajo, con sus pliegues."""
    def f(u, v):
        s, w = u, (v - .5) * 2
        an = .026 + .030 * s ** .7
        x = NUDO[0] + x0 + dx * s + w * an
        y = NUDO[1] - .022 - .085 * np.sin(np.minimum(s, 1) * 1.45) - .010 * np.cos(w * 7 + sem + s * 2) * (.3 + s)
        z = NUDO[2] - .010 - largo * s ** 1.25 + .012 * np.sin(w * 2 + sem) * s
        return np.stack([x, y, z], 1)
    V, T_, uv = hoja(f, 26, 12)
    N_ = C.M.normales(V, T_)
    n = len(V)                                        # las dos caras, y el canto queda cerrado
    B = V - N_ * .006
    nu, nv = 27, 13
    bor = [i * nv for i in range(nu)] + [(nu - 1) * nv + k for k in range(1, nv)] + [i * nv + nv - 1 for i in range(nu - 2, -1, -1)] + list(range(nv - 2, 0, -1))
    ca = []
    for i_, k in zip(bor, bor[1:] + bor[:1]):
        ca += [(i_, i_ + n, k), (k, i_ + n, k + n)]
    ca = np.array(ca)
    v0, t0 = np.concatenate([V, B]), ca[0]
    fuera = np.cross(v0[t0[1]] - v0[t0[0]], v0[t0[2]] - v0[t0[0]]) @ (v0[t0[0]] - V.mean(0))
    return v0, np.concatenate([T_, T_[:, ::-1] + n, ca if fuera > 0 else ca[:, ::-1]]), np.concatenate([uv, uv])


_ps = [_punta(-.008, -.035, .235, .3), _punta(.022, .060, .195, 2.1)]
puntas_ = (np.concatenate([q[0] for q in _ps]), np.concatenate([_ps[0][1], _ps[1][1] + len(_ps[0][0])]), np.concatenate([q[2] for q in _ps]))
if np.cross(puntas_[0][puntas_[1][0, 1]] - puntas_[0][puntas_[1][0, 0]], puntas_[0][puntas_[1][0, 2]] - puntas_[0][puntas_[1][0, 0]])[1] > 0:      # que miren para adelante
    puntas_ = (puntas_[0], puntas_[1][:, ::-1], puntas_[2])


def lienzo(d):
    v = .5 + .5 * vuelta(d.P)
    col = mezcla((.52, .46, .38), (.90, .86, .77), np.clip(.30 + .45 * v + .30 * d.cav + .35 * fractal(d.P, 9, 3), 0, 1))
    col = mezcla(col, (.36, .29, .20), .55 * paso_suave(.2, 1.6, -d.cav))
    zz = d.P[:, 2] - ZF(d.P)
    borde = np.zeros(len(zz))
    for z0, inc, fase, sale in VUELTAS[1:4:2]:
        borde = np.maximum(borde, np.exp(-((np.abs(zz - z0 - .009 * inc * np.sin(giro_f(d.P) + fase)) - .012) / .0022) ** 2))
    borde = borde * (np.linalg.norm(d.P - NUDO, axis=1) > .06)
    return dict(color=mezcla(col, (.74, .52, .20), .85 * borde), rug=.80 - .35 * borde, metal=.7 * (borde > .6), alto=lambda Q: .0011 * vuelta(Q) + .0006 * fractal(Q, 70, 2))


def lienzo_punta(d):
    s, w = d.dato[:, 0], np.abs(d.dato[:, 1] - .5) * 2
    col = mezcla((.56, .50, .41), (.91, .87, .78), np.clip(.55 + .35 * d.cav + .4 * fractal(d.P, 12, 3), 0, 1))
    oro_ = np.maximum(np.maximum(np.exp(-((s - .74) / .012) ** 2), np.exp(-((s - .93) / .012) ** 2)), np.exp(-((w - .90) / .05) ** 2) * (s > .1))
    rombo = (np.abs(((d.dato[:, 1] * 4) % 1) - .5) * .9 + np.abs(s - .835) / .075 < .5)
    reino = 1.0 * (rombo & (oro_ < .5))
    col = np.where(rombo[:, None], (.42, .42, .42), mezcla(col, (.76, .54, .21), .9 * oro_))
    flecos = paso_suave(.955, .965, s)
    col = mezcla(col, np.array((.80, .60, .28)) * (.6 + .4 * np.sin(d.dato[:, 1] * 160))[:, None], flecos)
    return dict(color=col, rug=.78 - .35 * oro_, metal=.7 * (oro_ > .5), reino=reino, alto=lambda Q: .0008 * fractal(Q, 60, 2))


# ---------------------------------------------------------------- la alfombra
ANCHO, GRUESO, ATRAS, ADELANTE = .74, .030, 1.36, -.90
_y = np.linspace(ATRAS, ADELANTE, 90)
_z = -.012 - .030 * np.exp(-((_y + .10) / .55) ** 2) + .045 * paso_suave(.45, 1.36, _y) * np.sin((_y - .45) * 5.2) + .05 * paso_suave(1.0, 1.36, _y)
_g = np.radians(np.linspace(-90, -90 + 465, 170))[1:]
_r = np.interp(np.linspace(0, 1, 169), (0, .2, 1), (.225, .205, .095))
CENTRO = (ADELANTE, _z[-1] + .225)
_p = np.concatenate([np.stack([_y, _z], 1), np.stack([CENTRO[0] - _r * np.cos(_g), CENTRO[1] + _r * np.sin(_g)], 1)])
_l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(_p, axis=0), axis=1))])
LARGO = _l[-1]
_n = np.gradient(_p, axis=0)
_n = C.M.unidad(np.stack([_n[:, 1], -_n[:, 0]], 1))            # para arriba, y en el rollo para adentro


def en_alfombra(s, x, sube=0.0):
    """s: lo andado desde atrás, en casilleros; x: hacia su izquierda."""
    y, z, ny, nz = (np.interp(s, _l, q) for q in (_p[:, 0], _p[:, 1], _n[:, 0], _n[:, 1]))
    onda = .022 * (np.abs(x) / ANCHO) ** 3 * np.sin(s * 7) * paso_suave(LARGO - 1.3, LARGO - 1.9, s)
    return np.stack([x, y + ny * sube, z + nz * sube + onda], -1)


def _pano(nu, nv, cara):
    s_ = lambda u: np.interp(u, (0, .42, 1), (0, _l[89], LARGO)) if nu < 100 else u * LARGO
    lado = (lambda u, v: en_alfombra(s_(u), v * ANCHO)) if cara else (lambda u, v: en_alfombra(s_(u), (1 - v) * ANCHO, -GRUESO))
    V, T, uv = hoja(lado, nu, nv)
    return V, T, np.stack([s_(uv[:, 0]), (uv[:, 1] if cara else 1 - uv[:, 1]) * ANCHO], 1)


LANA, CREMA, ORO, VINO = (.62, .31, .13), (.86, .74, .52), (.80, .56, .20), (.30, .09, .06)


def dibujo(s, x):
    """La alfombra mogola: ribete del reino, guarda anaranjada de palmetas y tallos, y un campo del reino con su medallón. Devuelve color, cuánto del reino y alto."""
    x = np.abs(x)
    a = np.minimum(ANCHO - x, np.minimum(s, LARGO - s))      # a cuánto del borde
    por_largo = (ANCHO - x) > np.minimum(s, LARGO - s)
    t = np.where(por_largo, x, s)                                       # a lo largo de la guarda
    col, reino, alto = np.tile(np.array(LANA), (len(s), 1)), np.zeros(len(s)), np.zeros(len(s))

    def pinta(k, c, r=0.0):
        nonlocal col, reino, alto
        k = np.clip(k, 0, 1)
        col, reino = mezcla(col, c, k), reino * (1 - k) + r * k
        alto = alto * (1 - k) + k
    raya = lambda c0, w: paso_suave(w + .0035, w - .0015, np.abs(a - c0))
    # la guarda
    w = (a - .165) / .095
    P_ = .215
    f = (t / P_) % 1 - .5
    q = np.floor(t / P_) % 2 * 2 - 1
    tallo = np.abs(w - .62 * np.sin(2 * np.pi * t / (2 * P_)))
    pinta(paso_suave(.13, .06, tallo), ORO)
    for dx, dw, R, petalos in ((0, -.42, .040, 8), (.5, .42, .030, 6)):
        u, v = ((f - dx + .5) % 1 - .5) * P_, (w - dw * q * (1 if dx == 0 else -1)) * .095
        r, g = np.hypot(u, v), np.arctan2(v, u)
        pinta(paso_suave(.004, -.002, r - R * (.80 + .20 * np.cos(petalos * g))), CREMA)
        pinta(paso_suave(.004, -.002, r - R * .66 * (.75 + .25 * np.cos(petalos * g))), VINO)
        pinta(paso_suave(.003, -.001, r - R * .26), ORO)
    for dx in (.25, .75):                                                # hojas
        u, v = ((f - dx + .5) % 1 - .5) * P_, (w + .55 * q * np.sin(2 * np.pi * dx)) * .095
        u, v = u * .8 + v * .6, -u * .6 + v * .8
        pinta(paso_suave(1.1, .8, np.hypot(u / .028, v / .010)), (.33, .36, .16))
    # las rayas que la encierran
    pinta(raya(.052, .010), CREMA)
    pinta(raya(.052, .005) * (np.sin(t * 150) > 0), VINO)
    pinta(raya(.280, .011), CREMA)
    pinta(raya(.280, .006) * (np.sin(t * 150) > 0), VINO)
    pinta(paso_suave(.040, .037, a), (.42, .42, .42), 1.0)
    # el campo
    campo = paso_suave(.292, .296, a)
    pinta(campo, (.33, .33, .33), 1.0)
    y0 = _l[89] * .60
    u, v = s - y0, x
    r = np.hypot(u / 1.55, v)
    g = np.arctan2(v, u / 1.55)
    med = r - .27 * (1 + .10 * np.cos(8 * g))
    pinta(campo * paso_suave(.004, -.002, med), ORO)
    pinta(campo * paso_suave(.004, -.002, med + .016), LANA)
    pinta(campo * paso_suave(.10, .02, np.abs(r - .15 - .035 * np.cos(8 * g)) / .10) * (r < .24), CREMA)
    pinta(campo * paso_suave(.003, -.001, r - .085 * (.8 + .2 * np.cos(8 * g))), VINO)
    # y tallos finos en lo que queda
    z = np.abs(np.sin(s * 21 + 1.6 * np.sin(x * 24)) * np.sin(x * 26 + 1.6 * np.sin(s * 19)))
    pinta(campo * (med > .03) * paso_suave(.10, .03, z) * .8, ORO)
    e = (np.floor(s * 11) + np.floor(x * 11))
    fl = np.hypot((s * 11) % 1 - .5, (x * 11) % 1 - .5) * (1 + .25 * np.cos(5 * np.arctan2((x * 11) % 1 - .5, (s * 11) % 1 - .5)))
    pinta(campo * (med > .05) * (e % 3 == 0) * paso_suave(.32, .22, fl), CREMA)
    return col, reino, alto


def alfombra(d):
    s, x = d.dato[:, 0], d.dato[:, 1]
    K = 230.0                                         # nudos por casillero: el dibujo va de a nudos, como en un tapiz de verdad
    s1, x1 = (np.floor(s * K) + .5) / K, (np.floor(x * K) + .5) / K
    c0, r0, _ = dibujo(s, x)
    c1, r1, al = dibujo(s1, x1)
    col, reino = c0 * .4 + c1 * .6, r0 * .4 + r1 * .6
    nudo = ruido(np.stack([s1 * K, x1 * K, 0 * s1], 1), .73, 4)
    abrash = fractal(np.stack([s * 6, x * .5, 0 * s], 1), 1.0, 3, 6)              # las partidas de lana teñidas en días distintos: franjas a lo ancho
    viejo = fractal(d.P, 3, 4, 2)
    gasto = paso_suave(.25, .60, fractal(d.P, 7, 4, 9)) * paso_suave(.75, .35, np.hypot(d.P[:, 0], d.P[:, 1] - .1))      # pisada en el medio
    col = col * np.clip(1 + .16 * nudo + .22 * viejo + .20 * abrash, .45, 1.35)[:, None]
    col = mezcla(col, col * .55 + .16, .35 * gasto)

    def alto(Q):
        return .0008 * ruido(Q, 260, 3) + .0014 * fractal(Q, 40, 2)
    return dict(color=col, reino=reino, rug=.90 - .08 * gasto, alto=alto)


def reves(d):
    """Por abajo, y en el rollo, que es lo que se ve: listas anaranjadas de telar."""
    s, x = d.dato[:, 0], np.abs(d.dato[:, 1])
    b = np.minimum(ANCHO - x, np.minimum(s, LARGO - s))
    f = (s * 9) % 1
    col = mezcla(LANA, (.50, .22, .09), paso_suave(.40, .46, np.abs(f - .5)))
    dientes = np.abs(((x * 16) % 1) - .5) * 2
    col = mezcla(col, CREMA, .85 * (np.abs(f - .5) < .16 * dientes))
    col = mezcla(col, VINO, .8 * (np.abs(f - .5) < .16 * dientes - .07))
    k = paso_suave(.075, .070, b)
    col = mezcla(col, (.40, .40, .40), k)
    col = mezcla(col, ORO, paso_suave(.009, .005, np.abs(b - .082)))
    col = col * np.clip(1 + .16 * np.sin(s * 260) + .15 * fractal(d.P, 5, 3), .5, 1.3)[:, None]
    return dict(color=col, reino=k, rug=.9, alto=lambda Q: .0008 * np.sin(Q[:, 0] * 300))


def con_la_alfombra(P):
    """La tela ondea: cada franja de atrás y de adelante con su hueso, los cantos con los suyos, y el rollo entero, con uno."""
    x, y = P[:, 0], P[:, 1]
    k = [("tapiz_3", 1.36), ("tapiz_2", 1.02), ("tapiz_1", .68), ("alfombra", .30), ("alfombra", -.60), ("rollo", -.90)]
    ns = ["tapiz_3", "tapiz_2", "tapiz_1", "alfombra", "rollo", "canto_i", "canto_d", "canto_ai", "canto_ad"]
    W = np.zeros((len(P), 9))
    ys = [q[1] for q in k][::-1]
    for i, (n, _) in enumerate(k):
        W[:, ns.index(n)] += np.interp(y, ys, np.eye(len(k))[i][::-1])
    W[P[:, 1] < -.60, 3] = np.minimum(W[P[:, 1] < -.60, 3], 1)
    for i, lado in enumerate((1, -1)):
        orilla = paso_suave(.40, .74, x * lado)
        for q, donde, ancho in ((5 + i, .22, .52), (7 + i, .98, .42)):
            w = orilla * np.clip(1 - np.abs(y - donde) / ancho, 0, 1) * .8
            W *= (1 - w)[:, None]
            W[:, q] += w
    return ns, W


def ribete_():
    s = np.concatenate([np.zeros(12), np.linspace(0, LARGO, 260), np.full(8, LARGO)])
    x = np.concatenate([np.linspace(0, ANCHO, 13)[:-1], np.full(260, ANCHO), np.linspace(ANCHO, 0, 9)[1:]])
    return en_alfombra(s, x, -GRUESO / 2), s


_rp, _rs = ribete_()
cual = np.unique(np.concatenate([[0, 6, 12], np.linspace(12, 12 + 110, 16).astype(int), np.linspace(122, 271, 42).astype(int), [279]]))
ribete = tubo(_rp, .021, 10)
ribete_baja = tubo(_rp[cual], .021, 5)


def cordon(d):
    f = .5 + .5 * np.sin(d.dato[:, 0] * 900 + d.dato[:, 1] * 2 * np.pi * 2)
    v = .20 + .30 * f
    return dict(color=np.stack([v, v, v], 1), rug=.55, reino=1)


bo = Arcilla((-.075, -.075, -.36), (.075, .075, .05), .0021)
bo.bola((0, 0, -.022), (.028, .028, .026))
bo.aro((0, 0, -.050), (0, 0, 1), .021, .0065, k=.004)
bo.curva([(0, 0, -.055), (0, 0, -.085), (0, 0, -.18), (0, 0, -.32)], [.020, .040, .048, .018], k=.006)
_hilos = lambda P: np.abs(np.sin(np.arctan2(P[..., 1], P[..., 0]) * 8 + 5 * P[..., 2] + 1.5 * fractal(P, 12, 2)))
bo.relieve(lambda P: (.012 * _hilos(P) ** .6 - .006) * paso_suave(-.06, -.09, P[:, 2]), .016)
bo.relieve(lambda P: .003 * np.abs(np.sin(np.arctan2(P[:, 1], P[:, 0]) * 5)) * (P[:, 2] > -.045), .01)
BORLA_G = euler(72)                                  # las de atrás, colgadas hacia afuera y para atrás


def borla(d):
    P = (d.P - BORLA_P) @ BORLA_G
    gorro = P[:, 2] > -.062
    a_ = np.arctan2(P[:, 1], P[:, 0])
    k = np.abs(np.sin(a_ * 30 + 14 * P[:, 2] + 3 * fractal(P, 20, 2)))
    v = (.16 + .32 * k) * (.55 + .6 * _hilos(P)) + .10 * paso_suave(-.25, -.31, P[:, 2])
    return dict(color=np.where(gorro[:, None], np.array((.88, .62, .23)) * (1 - .5 * paso_suave(.1, 1, -d.cav))[:, None], np.stack([v, v, v], 1)), rug=np.where(gorro, .28, .55), metal=1.0 * gorro, reino=1.0 * ~gorro,
                alto=lambda Q: .0010 * np.abs(np.sin(np.arctan2(((Q - BORLA_P) @ BORLA_G)[:, 1], ((Q - BORLA_P) @ BORLA_G)[:, 0]) * 30)))


BORLA_P = en_alfombra(np.array([.0]), np.array([ANCHO]))[0] + (.01, .01, -.01)
bm = bo.malla()
borla_m = (bm[0] @ BORLA_G.T + BORLA_P, bm[1])
FRENTE_P = np.array((ANCHO + .012, CENTRO[0] - .215, CENTRO[1] + .05))
_gf = euler(8) @ BORLA_G.T

# los flecos de atrás: un mechoncito atado, repetido
_fz = np.linspace(0, 1, 8)


def _fleco(lados, tramos):
    z = np.linspace(0, 1, tramos)
    r = np.interp(z, (0, .10, .18, .26, .7, 1), (.0095, .0125, .0065, .0125, .0145, .004))
    return tubo(np.stack([.004 * np.sin(z * 5), .175 * z - .01, -.055 * z ** 2 - .006 * np.sin(z * 3)], 1), r, lados)


_f1, _f2 = _fleco(12, 22), _fleco(4, 4)
FLECO_P = en_alfombra(np.zeros(1), np.zeros(1), -GRUESO / 2)[0]
_az = np.random.RandomState(5)
FLECOS = []
for k in range(25):
    x = .018 + (ANCHO - .05) * (k + .25 * _az.uniform(-1, 1)) / 24.0
    g = euler(_az.uniform(-9, 9), _az.uniform(-180, 180) * 0, _az.uniform(-9, 9) - 6 * x) * _az.uniform(.86, 1.12)
    FLECOS.append((g, en_alfombra(np.zeros(1), np.array([x]), -GRUESO / 2)[0] - FLECO_P))


def fleco(d):
    s = d.dato[:, 0]
    v = .5 + .5 * np.sin(d.dato[:, 1] * 2 * np.pi * 5 + 9 * s)
    nudo = np.exp(-((s - .18) / .035) ** 2)
    col = mezcla((.56, .46, .30), (.90, .82, .64), np.clip(.25 + .6 * v, 0, 1)) * (1.04 - .40 * nudo)[:, None]
    return dict(color=col, rug=.85, ao=.9 - .3 * nudo, alto=lambda Q: 0 * Q[:, 0])


# ---------------------------------------------------------------- los huesos
j = lambda n: tuple(A[n])
_q = lambda x, y, z: tuple(agranda(np.array([(x, y, z)], float))[0])
HUESOS = {
    "alfombra": ((0, 0, .30), None), "tapiz_1": ((0, .68, 0), "alfombra"), "tapiz_2": ((0, 1.02, 0), "tapiz_1"), "tapiz_3": ((0, 1.36, 0), "tapiz_2"),
    "rollo": ((0, ADELANTE + .1, 0), "alfombra"), "flecos": (tuple(FLECO_P), "tapiz_3"),
    "genio": ((0, -.02, .25), "alfombra"), "lomo": (j("spine_02"), "genio"), "pecho": (j("spine_03"), "lomo"), "panza": (tuple(PANZA), "lomo"),
    "cuello": (j("neck_01"), "pecho"), "cabeza": (j("head"), "cuello"), "copete": (_q(0, -.14, 1.42), "cabeza"), "copete_2": (_q(0, .03, 1.56), "copete"), "barba": (_q(0, -.38, .995), "cabeza"),
    "borla_ti": (tuple(BORLA_P), "tapiz_3"), "borla_td": (tuple(BORLA_P * (-1, 1, 1)), "tapiz_3"), "borla_di": (tuple(FRENTE_P), "rollo"), "borla_dd": (tuple(FRENTE_P * (-1, 1, 1)), "rollo"),
    "puntas_faja": (tuple(NUDO), "genio"),
}
for x, n in ((1, "i"), (-1, "d")):
    HUESOS |= {f"canto_{n}": ((.40 * x, .25, 0), "alfombra"), f"canto_a{n}": ((.40 * x, .95, 0), "tapiz_1"), f"oreja_{n}": (_q(.140 * x, -.185, 1.18), "cabeza"), f"aro_{n}": (_q(.143 * x, -.206, 1.100), "cabeza")}
for l, n in MP.items():
    HUESOS |= {f"brazo_{n}": (j(f"upperarm_{l}"), "pecho"), f"antebrazo_{n}": (j(f"lowerarm_{l}"), f"brazo_{n}"), f"mano_{n}": (j(f"hand_{l}"), f"antebrazo_{n}"), f"dedos_{n}": (tuple((A[f"middle_01_{l}"] + A[f"ring_01_{l}"]) / 2), f"mano_{n}"),
               f"puntas_{n}": (tuple((A[f"middle_02_{l}"] + A[f"ring_02_{l}"]) / 2), f"dedos_{n}"), f"pulgar_{n}": (j(f"thumb_01_{l}"), f"mano_{n}")}


def trozo(P):                                         # la alfombra, en tramos de menos de un casillero
    s = _l[((P[:, None, 1:] - _p[None]) ** 2).sum(2).argmin(1)]
    return np.floor(s / LARGO * 4.999) + 10 * ((s < .05) & (P[:, 0] < ANCHO - .05)) + 20 * ((s > LARGO - .05) & (P[:, 0] < ANCHO - .05))


def trozo_r(P):                                       # el ribete, además, abierto a lo largo
    q = P[:, None, 1:] - _p[None]
    i = (q ** 2).sum(2).argmin(1)
    return trozo(P) + 100 * ((q[np.arange(len(P)), i] * _n[i]).sum(1) > -GRUESO / 2)


# de lejos, también para la sombra: con la mano gruesa se manchaba la de cerca, y el rollo se abría
PARTES = [
    Parte("torso", torso, con_el_torso, piel, tris=7600, nitido=1.05, cortes=6, minimo=380),
    Parte("cabeza", cabeza_, con_la_cabeza, piel, tris=8800, nitido=2.0, cortes=5, minimo=330, base=1.35, cuida=lambda P: np.maximum(.75 * (P[:, 1] < -.27), .85 * (np.abs(P[:, 0]) > .165))),
    Parte("mano", mano_, con_el_cuerpo, piel_mano, tris=1700, espejo=con_el_cuerpo, nitido=1.5, cortes=4, minimo=200, base=1.1),
    Parte("pelo", p, del_pelo, pelo, tris=2500, nitido=1.6, minimo=80, cortes=4),
    Parte("anillo", crece(anillo_), "cabeza", oro, tris=300, cortes=2, niveles=2, minimo=60),
    Parte("colmillo", colmillo, "cabeza", marfil, tris=190, espejo="cabeza", nitido=1.8, cortes=2, minimo=12),
    Parte("ojo", C.bola(*c.ojos["l"]), "cabeza", ojo, tris=220, espejo="cabeza", nitido=2.6, cortes=2, minimo=10, niveles=2),
    Parte("aro", crece(aro_), "aro_i", oro, tris=300, espejo="aro_d", cortes=2, nitido=1.2, minimo=24),
    Parte("puno", puno_, "antebrazo_i", alhaja(INF["l"], *PUNO), tris=600, espejo="antebrazo_d", cortes=5, nitido=1.3, minimo=40),
    Parte("brazal", del_brazo, "brazo_i", alhaja(SUP["l"], *ALTO_), tris=450, espejo="brazo_d", cortes=5, nitido=1.2, minimo=30),
    Parte("bombacha", bombacha, "genio", tela, tris=1600, espejo="genio", cortes=4, minimo=70),
    Parte("bota", bota, "genio", cuero, tris=640, espejo="genio", nitido=1.1, cortes=4, minimo=20),
    Parte("puno_bota", puno_bota, "genio", cuero_vuelto, tris=260, espejo="genio", nitido=1.0, cortes=4, minimo=16),
    Parte("faja", f_, "genio", lienzo, tris=1400, cortes=5, nitido=.9, minimo=60),
    Parte("puntas", puntas_[:2], "puntas_faja", lienzo_punta, tris=400, cortes=2, nitido=.9, dato=puntas_[2], minimo=30),
]
for q in PARTES[:3]:                                  # se hornean desde cerca: si no, la sien agarraba la oreja y un dedo, el de al lado
    q.lejos = .020
_arriba, _abajo = _pano(190, 70, True), _pano(150, 40, False)
_b1, _b2 = _pano(74, 8, True), _pano(74, 4, False)
PARTES += [
    Parte("alfombra", _arriba[:2], con_la_alfombra, alfombra, espejo=con_la_alfombra, dato=_arriba[2], baja=_b1[:2], trozo=trozo, nitido=.95, minimo=100),
    Parte("reves", _abajo[:2], con_la_alfombra, reves, espejo=con_la_alfombra, dato=_abajo[2], baja=_b2[:2], trozo=trozo, nitido=.85, minimo=84),
    Parte("ribete", ribete[:2], con_la_alfombra, cordon, espejo=con_la_alfombra, dato=ribete[2], baja=ribete_baja[:2], trozo=trozo_r, nitido=.5, minimo=40, base=.6, niveles=2),
    Parte("borla", borla_m, "borla_ti", borla, tris=220, espejo="borla_td", copias=[(("borla_di", "borla_dd"), _gf, FRENTE_P - _gf @ BORLA_P)], nitido=.9, cortes=3, minimo=16),
    Parte("fleco", (_f1[0] + FLECO_P + FLECOS[0][1], _f1[1]), "flecos", fleco, dato=_f1[2], baja=(_f2[0] + FLECO_P + FLECOS[0][1], _f2[1]), espejo="flecos", nitido=.8, cortes=2, minimo=8, niveles=2, base=.5,
          copias=[("flecos", g, FLECO_P + v - g @ (FLECO_P + FLECOS[0][1])) for g, v in FLECOS[1:]]),
]

# ---------------------------------------------------------------- los movimientos
BR = {n: Brazo(A[f"upperarm_{l}"], A[f"lowerarm_{l}"], A[f"hand_{l}"]) for l, n in MP.items()}
_dir = {"i": _d0, "d": _d0 * (-1, 1, 1)}
_pal = {"i": _palma, "d": _palma * (-1, 1, 1)}


def _marco(d, p_):
    d = C.M.unidad(np.asarray(d, float))
    p_ = C.M.unidad(np.asarray(p_, float) - d * (np.asarray(p_, float) @ d))
    return np.stack([d, p_, np.cross(d, p_)], 1)


# cada mano: dónde va la muñeca, para dónde apuntan los dedos y mira la palma, para dónde el codo, y cuánto se cierran dedos, puntas y pulgar
CRUZADO = {"d": np.array(((.015, -.500, .735), (.93, .02, -.10), (.05, 1, -.25), (-.85, -.15, -.55), (10, 14, 6))),
           "i": np.array(((-.030, -.452, .625), (-.95, -.06, .06), (-.05, 1, .10), (.85, -.10, -.60), (-6, 0, -10)))}


def brazos(d, i):
    r = {}
    for n, k in (("d", d), ("i", i)):
        r1, r2 = BR[n].a(BR[n].S, k[0], k[3])
        r3 = _marco(k[1], k[2]) @ _marco(_dir[n], _pal[n]).T
        ej = np.cross(_dir[n], _pal[n])
        r |= {f"brazo_{n}": r1, f"antebrazo_{n}": r1.T @ r2, f"mano_{n}": r2.T @ r3, f"dedos_{n}": eje(ej, k[4][0]), f"puntas_{n}": eje(ej, k[4][1]), f"pulgar_{n}": eje(ej, k[4][2])}
    return r


def mueve(k, muneca=(0, 0, 0), dedos=0.0):
    k = k.copy()
    k[0] += muneca
    k[4] += (dedos, dedos, dedos * .4)
    return k


def tapiz(f, fuerza=1.0, veces=1):
    """La tela: una onda que corre de adelante para atrás, y cada cosa que cuelga llega más tarde."""
    o = lambda k, a: a * fuerza * S(veces * f - k)
    r = {"tapiz_1": ((o(.10, 3.4), 0, 0), (0, 0, o(0, .014))), "tapiz_2": ((o(.28, 7.5), o(.1, 2.2), 0), (0, 0, o(.18, .020))), "tapiz_3": ((o(.46, 12), o(.3, 4.5), 0), (0, 0, o(.36, .024))),
         "flecos": (o(.66, 17), 0, 0), "rollo": ((o(.7, 2.5), 0, 0), (0, 0, o(.6, .012))), "puntas_faja": (-1.5 + o(.35, 2.5), o(.5, 3), 0)}
    for i, n in enumerate("id"):
        x = 1 - 2 * i
        r[f"canto_{n}"] = ((0, o(.12 + .20 * i, 6) * x, 0), (0, 0, o(.08 + .20 * i, .022)))
        r[f"canto_a{n}"] = ((0, o(.34 + .20 * i, 9) * x, 0), (0, 0, o(.30 + .20 * i, .030)))
    for i, b in enumerate(("borla_ti", "borla_td", "borla_di", "borla_dd")):
        r[b] = (o(.62 + .07 * i, 18 if i < 2 else 11), o(.5 + .11 * i, 9), 0)
    return r


def colgantes(f, cab=0.0, veces=1, fuerza=1.0):
    """Aros, orejas y barba, atrasados respecto de la cabeza."""
    o = lambda k, a: a * fuerza * S(veces * f - k)
    r = {"barba": (o(.30, 4) - cab, 0, o(.22, 3))}
    for i, n in enumerate("id"):
        x = 1 - 2 * i
        r[f"aro_{n}"] = (o(.30 + .06 * i, 9) - cab, o(.42 + .1 * i, 6), 0)
        tic = math.exp(-((f - .62 - .035 * i) / .022) ** 2) if veces == 1 else 0       # de vez en cuando se le sacude una oreja
        r[f"oreja_{n}"] = (o(.12, 2.5), (o(.2, 2) + 9 * tic) * x, (o(.1 + .5 * i, 3) - 11 * tic) * x)
    return r


def quieto(f, t):
    r = tapiz(f, .8, 1)
    ai, at_ = S(f), S(f - .09)                         # una respiración honda por vuelta; los brazos, que van apoyados, llegan después
    m = (0, -.012 * at_, .010 * at_)
    tam = max(0.0, S(2 * f + .1)) ** 3                    # y los dedos, que tamborilean
    return r | colgantes(f) | brazos(mueve(CRUZADO["d"], m, 7 * tam), mueve(CRUZADO["i"], m)) | {
        "alfombra": ((1.2 * S(f + .2), 1.0 * S(f + .45), 0), (0, 0, .024 * S(f + .1))), "genio": ((-.7 * S(f + .1), -.6 * S(f + .35), 0),), "panza": ((0, 0, 0), (0, -.013 * ai, 0), 1 + .045 * ai), "pecho": ((-1.8 * ai, 0, 0), (0, 0, 0), 1 + .010 * ai), "lomo": (.6 * ai, 0, 0),
        "cabeza": (-9 + 1.8 * at_, 0, 9 * S(f - .15) + 3 * S(2 * f)), "cuello": (0, 0, 4 * S(f - .12)), "copete": (4 * S(f - .1), 0, 3 * S(f - .25)), "copete_2": (9 * S(f - .22), 6 * S(f - .1), 0)}


def caminar(f, t):
    r = tapiz(f, 1.5, 2)
    m = (0, 0, .006 * S(2 * f - .2))
    return r | colgantes(f, -10, 2, 1.2) | brazos(mueve(CRUZADO["d"], m), mueve(CRUZADO["i"], m)) | {
        "puntas_faja": (-4 + 5 * S(2 * f - .3), 4 * S(2 * f - .5), 0), "flecos": (-7 + 20 * S(2 * f - .66), 0, 0),
        "alfombra": ((7 + 1.5 * S(f), 2.2 * S(f + .25), 0), (0, 0, .025 * S(2 * f))), "genio": (2 - 1.0 * S(f), -1.4 * S(f + .15), 0), "panza": ((0, 0, 0), (0, 0, .010 * S(2 * f - .2)), 1 + .018 * S(2 * f - .2)), "pecho": (3 + 1.0 * S(2 * f), 0, 0),
        "cabeza": (-15 - 1.0 * S(2 * f), 0, 3 * S(f)), "copete": (-22 + 5 * S(2 * f), 0, 4 * S(f)), "copete_2": (-18 + 14 * S(2 * f - .15), 7 * S(f), 0)}


def claves(t, *ks):
    """Curva suave por (segundo, valores), que se detiene en cada una."""
    ks = [(a, np.asarray(b, float)) for a, b in ks]
    if t <= ks[0][0]:
        return ks[0][1]
    for (a, x), (b, y) in zip(ks, ks[1:]):
        if t <= b:
            q = (t - a) / (b - a)
            return x + (y - x) * q * q * (3 - 2 * q)
    return ks[-1][1]


def _gesto(x, *q):
    """Una mano de cada lado: lo mismo, dado vuelta."""
    return np.array([np.array(k, float) * ((x, 1, 1) if i < 4 else 1) for i, k in enumerate(q)])


ABRE = lambda x: _gesto(x, (.27, -.62, .66), (.35, -.90, -.1), (-.7, 0, -.7), (.9, .2, -.5), (-12, -10, -14))
JUNTA = lambda x: _gesto(x, (.37, -.74, .45), (.15, -.85, -.50), (-.75, 0, .55), (.95, .1, -.2), (-4, 4, -8))
ALZA = lambda x: _gesto(x, (.15, -.67, .84), (.05, -.60, .80), (-.65, -.1, .75), (.9, .2, -.5), (18, 22, 10))
SUELTA = lambda x: _gesto(x, (.25, -.76, 1.12), (.25, -.50, .83), (-.15, -.92, -.2), (.9, .25, -.35), (-20, -16, -20))
SIGUE = lambda x: _gesto(x, (.30, -.76, 1.07), (.32, -.75, .55), (-.15, -.6, -.75), (.9, .25, -.35), (-10, -6, -14))


def atacar(f, t):
    """Se inclina, junta el aire del suelo con los dos brazos, lo levanta y a los 0,50 s lo suelta delante de la cara, con las manos abiertas."""
    r = tapiz(f, 1.6, 2)
    m = lambda n, x, a: claves(t, (0, CRUZADO[n]), (.11 + a, ABRE(x)), (.24, JUNTA(x)), (.40, ALZA(x)), (.50, SUELTA(x)), (.60, SIGUE(x)), (.80, CRUZADO[n]))
    incl, cab = claves(t, (0, (0, -9)), (.24, (17, -18)), (.50, (-10, -7)), (.60, (-6, -8)), (.80, (0, -9)))
    luz = float(claves(t, (.10, (0,)), (.40, (.7,)), (.50, (1,)), (.62, (.8,)), (.80, (0,)))[0])
    tarde = float(claves(t, (0, (0,)), (.30, (17,)), (.58, (-12,)), (.80, (0,)))[0])
    return r | brazos(m("d", -1, 0), m("i", 1, .015)) | {
        "aaa_luz": ((0, 0, 0), (luz, 0, 0)), "alfombra": ((incl * .35, 0, 0), (0, 0, -.004 * incl)), "lomo": (incl * .45, 0, 0), "pecho": ((incl * .55, 0, 0), (0, 0, 0), 1 + .03 * luz), "cabeza": (cab, 0, 0), "panza": ((0, 0, 0), (0, 0, 0), 1 + .05 * luz),
        "copete": (-tarde * .9, 0, 0), "copete_2": (-tarde * 1.6, 0, 0), "barba": (-tarde, 0, 0), "aro_i": (-tarde * 1.3, 0, 0), "aro_d": (-tarde * 1.3, 0, 0), "oreja_i": (0, 10 * luz, -7 * luz), "oreja_d": (0, -10 * luz, 7 * luz)}


def morir(f, t):
    """Abre los brazos, y el humo se lo lleva: gira, se deshace de abajo para arriba y se achica hasta que no queda nada."""
    r = tapiz(f, 2.0, 2)
    k = float(claves(t, (0, (0,)), (.18, (1,)))[0])
    s = float(claves(t, (.26, (1,)), (.58, (.002,)))[0])
    va = float(claves(t, (.06, (0,)), (.50, (1,)))[0])                       # cuánto se deshizo ya
    m = lambda n, x: CRUZADO[n] * (1 - k) + _gesto(x, (.52, -.46, 1.02), (.80, -.35, .55), (0, -.9, .3), (.6, .5, -.7), (-16, -14, -18)) * k
    return r | brazos(m("d", -1), m("i", 1)) | {"aaa_luz": ((0, 0, 0), (k, -va, .55 * k)), "alfombra": ((0, 0, 300 * (1 - s) ** 1.4), (0, 0, .25 * (1 - s)), (s,) * 3), "pecho": (-10 * k, 0, 0), "cabeza": (-9 - 8 * k, 0, 0)}


MOVIMIENTOS = {"quieto-loop": (4, quieto), "caminar-loop": (2, caminar), "atacar_1": (.8, atacar), "morir": (1.1, morir)}

if __name__ == "__main__":
    if os.environ.get("MIRAR"):
        import genio_mirar
        genio_mirar.mirar(C, PARTES, HUESOS, MOVIMIENTOS)
    else:
        C.sacar("genio", PARTES, HUESOS, MOVIMIENTOS, paso=3.0, material={"brillo": "Vector3(1.5, 1.1, 1.6)", "se_va": "Color(0.62, 0.52, 0.40, 1)"})
