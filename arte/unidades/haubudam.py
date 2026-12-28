"""Haubudam: un gigante de las nieves con dos cabezas, cuernos cortos, brazos de mono y una maza en cada mano, vestido con una piel manchada que le cruza el pecho desde el
hombro derecho. El cuerpo sale de una persona de MakeHuman (arte/personas) llevada a otras proporciones y vuelta a esculpir; las cabezas también. Mandan su lámina y su ícono.
Nunca se lo dibuja sin la piel puesta. GPL-3.0-or-later. Parte de 7k-moderno."""
import math
import pathlib
import sys

import bpy
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import escultura as S
import taller_unidad as T
import base  # noqa: E402  (arte/personas)
import cuerpo
import esqueleto as E
import malla as M
from bipedo import Bipedo
from fluido import acto
from escultura import Arcilla, Parte, celdas, fractal, giro, lomos, mezcla, paso_suave, ruido
from mathutils import Vector
from mathutils.bvhtree import BVHTree

v3 = lambda *a: np.array(a, float)
I = lambda p: np.asarray(p, float) * (-1, 1, 1)
# ---------------------------------------------------------------- medidas, del lado izquierdo (+X). El soldado mide 0,85; éste, parado derecho, 1,60 más los cuernos
CADERA, CINTURA, PECHO, NUCA = v3(0, 0, .72), v3(0, .01, .80), v3(0, .01, .93), v3(0, .02, 1.27)
CLAVICULA, HOMBRO, CODO, MUNECA = v3(.05, -.01, 1.20), v3(.305, .01, 1.155), v3(.425, .035, .86), v3(.480, -.045, .575)
MUSLO, RODILLA, TOBILLO = v3(.130, .0, .70), v3(.165, -.03, .385), v3(.175, .012, .080)
CABEZAS = {"d": v3(-.142, .0, 1.265), "i": v3(.142, .0, 1.265)}

HUESOS = {"cadera": (tuple(CADERA), None), "columna": (tuple(CINTURA), "cadera"), "pecho": (tuple(PECHO), "columna")}
for l, f in (("d", I), ("i", np.array)):
    HUESOS |= {f"cabeza_{l}": (tuple(CABEZAS[l]), "pecho"), f"clavicula_{l}": (tuple(f(CLAVICULA)), "pecho"), f"brazo_{l}": (tuple(f(HOMBRO)), f"clavicula_{l}"),
               f"antebrazo_{l}": (tuple(f(CODO)), f"brazo_{l}"), f"mano_{l}": (tuple(f(MUNECA)), f"antebrazo_{l}"),
               f"muslo_{l}": (tuple(f(MUSLO)), "cadera"), f"pierna_{l}": (tuple(f(RODILLA)), f"muslo_{l}"), f"pie_{l}": (tuple(f(TOBILLO)), f"pierna_{l}")}

# ---------------------------------------------------------------- la persona de la que sale
dos = lambda t, v: {"l-" + t: v, "r-" + t: v}
FICHA = dict(nombre="haubudam", origen=dict(caucasian=.55, african=.45), edad=.66, musculo=1.0, peso=.80, alto=.6, proporciones=.25, asimetria=.5,
             gesto=dict(cejas_abajo=1.0, comisuras_abajo=.6),
             rasgos={"head-square": .7, "forehead-scale-vert-decr": .7, "forehead-trans-backward": .7, "eyebrows-trans-forward": 1.0, "eyebrows-trans-down": .8, "eyebrows-angle-down": .8,
                     "nose-scale-horiz-incr": .9, "nose-width1-incr": .8, "nose-width3-incr": .7, "nose-flaring-incr": .9, "nose-compression-compress": .5, "nose-volume-incr": .5,
                     "mouth-scale-horiz-incr": 1.0, "mouth-lowerlip-volume-incr": .6, "chin-width-incr": 1.0, "chin-bones-incr": .8, "chin-prognathism-incr": .8, "chin-jaw-drop-incr": 1.0,
                     "neck-scale-horiz-incr": .8, "torso-muscle-pectoral-incr": .5, "torso-muscle-dorsi-incr": .8, "stomach-tone-decr": .6, "mouth-laugh-lines-in": .8,
                     **dos("cheek-bones-incr", .8), **dos("eye-bag-incr", .9), **dos("ear-shape-pointed", .9), **dos("ear-scale-incr", .5), **dos("ear-wing-incr", .8)})
C = cuerpo.hacer(FICHA)
bpy.ops.wm.read_factory_settings()                 # de acá en más es un Blender limpio: con lo que deja MPFB, escribir el .glb lo tiraba abajo
NOM = cuerpo.NOMBRES
ESC = 1.35


def _tramo(h, a, b, na, nb, gordo):
    """De un hueso de la persona al del gigante: gira lo justo, se estira a lo largo y engorda a lo ancho."""
    d, dn = b - a, nb - na
    u = E.unidad(d)
    g = np.broadcast_to(np.asarray(gordo, float), 3) * ESC
    if np.ndim(gordo):                             # el tronco: distinto de costado y de fondo
        L = np.diag([g[0], g[1], np.linalg.norm(dn) / np.linalg.norm(d)])
    else:
        L = cuerpo._giro(d, dn) @ (np.eye(3) * g[0] + np.outer(u, u) * (np.linalg.norm(dn) / np.linalg.norm(d) - g[0]))
    return L, na - L @ a


A = {"cadera": _tramo("cadera", E.CADERA, E.CINTURA, CADERA, CINTURA, (1.50, 1.45, 1)), "columna": _tramo("columna", E.CINTURA, E.PECHO, CINTURA, PECHO, (1.60, 1.50, 1)),
     "pecho": _tramo("pecho", E.PECHO, E.CUELLO, PECHO, NUCA, (1.62, 1.62, 1))}
L0 = np.eye(3) * .55                                # la cabeza de la persona queda enterrada entre los hombros
A["cuello"] = A["cabeza"] = (L0, v3(0, .02, 1.16) - L0 @ E.CABEZA)
MANO = {}
ABAJO = E.unidad(MUNECA - CODO)                     # del codo a la mano
_e = v3(-.10, -1, -.10)
_e = E.unidad(_e - (_e @ ABAJO) * ABAJO)            # por donde sale la maza
PUNO_I = MUNECA + ABAJO * .100
for l, f in (("i", np.array), ("d", I)):
    MANO[l] = f(PUNO_I), f(_e)
AFUERA = np.cross(ABAJO, _e)
AFUERA = AFUERA if AFUERA[0] > 0 else -AFUERA
for l, f in (("d", np.array), ("i", I)):            # esqueleto.py da el lado derecho
    n = I if l == "d" else np.array
    A[f"clavicula_{l}"] = _tramo("", f(E.CLAVICULA), f(E.HOMBRO), n(CLAVICULA), n(HOMBRO), 1.55)
    A[f"brazo_{l}"] = _tramo("", f(E.HOMBRO), f(E.CODO), n(HOMBRO), n(CODO), 1.52)
    A[f"antebrazo_{l}"] = _tramo("", f(E.CODO), f(E.MUNECA), n(CODO), n(MUNECA), 1.75)
    La, _ = A[f"antebrazo_{l}"]
    G = cuerpo._giro(f(E.MUNECA) - f(E.CODO), n(MUNECA) - n(CODO)) * ESC * 1.85
    # la mano de la persona se achica adentro de la muñeca: el puño se esculpe aparte, cerrado sobre el mango
    G = G * .30
    A[f"mano_{l}"] = Lm, tm = G, n(MUNECA) - G @ f(E.MUNECA)
    for h in ("dedos", "yemas", "pulgar"):
        A[f"{h}_{l}"] = A[f"mano_{l}"]
    A[f"muslo_{l}"] = _tramo("", f(E.MUSLO), f(E.RODILLA), n(MUSLO), n(RODILLA), 1.45)
    A[f"pierna_{l}"] = _tramo("", f(E.RODILLA), f(E.TOBILLO), n(RODILLA), n(TOBILLO), 1.55)
    Lp = np.diag([1.75, 1.55, 1.75]) * ESC
    A[f"pie_{l}"] = Lp, n(TOBILLO) - Lp @ f(E.TOBILLO)
    for a, b in ((f"punta_{l}", f"pie_{l}"), (f"falda_del_{l}", "cadera"), (f"falda_tra_{l}", "cadera")):
        A[a] = A[b]
for a, b in (("raiz", "cadera"), ("pelo", "cabeza"), ("capa", "pecho"), ("capa_baja", "cadera")):
    A[a] = A[b]
MIO = {"raiz": "cadera", "cuello": "pecho", "cabeza": "pecho", "pelo": "pecho", "capa": "pecho", "capa_baja": "cadera"}
for l in "di":
    MIO |= {f"dedos_{l}": f"mano_{l}", f"yemas_{l}": f"mano_{l}", f"pulgar_{l}": f"mano_{l}", f"punta_{l}": f"pie_{l}", f"falda_del_{l}": "cadera", f"falda_tra_{l}": "cadera"}

m0 = C.malla
V1 = np.zeros_like(m0["V"])
for j, h in enumerate(NOM):
    if m0["W"][:, j].any() and h in A:
        L, t = A[h]
        V1 += m0["W"][:, j:j + 1] * (m0["V"] @ L.T + t)
pies = m0["W"][:, [NOM.index(f"{h}_{l}") for h in ("pie", "punta") for l in "di"]].sum(1)
V1[:, 2] -= V1[:, 2].min() * np.clip(pies * 1.2, 0, 1)
for l in "di":
    HUESOS[f"maza_{l}"] = (tuple(MANO[l][0]), f"mano_{l}")
MIS = [h for h in HUESOS if not h.startswith(("cabeza", "maza"))]
W1 = np.zeros((len(V1), len(MIS)))
for j, h in enumerate(NOM):
    q = MIO.get(h, h)
    if q in MIS:
        W1[:, MIS.index(q)] += m0["W"][:, j]
W1 /= np.maximum(W1.sum(1, keepdims=True), 1e-9)
_cerca = BVHTree.FromPolygons(V1.tolist(), m0["T"].tolist())


def pesos(P):
    """Los del punto más cercano de la persona, suavizados: la malla nueva no tiene los mismos puntos."""
    W = np.zeros((len(P), len(MIS)))
    az = np.random.RandomState(2).normal(size=(9, 3)) * .022
    az[0] = 0
    for i, p in enumerate(P):
        for a in az:
            q, _, f, _ = _cerca.find_nearest(Vector(p + a))
            t = m0["T"][f]
            w = np.clip(S._en_triangulo(np.array(q), *V1[t]), 0, 1)
            W[i] += w @ W1[t] / max(w.sum(), 1e-9)
    for l, f in (("d", I), ("i", np.array)):       # el puño, de una pieza
        k = paso_suave(-.02, .03, (P - f(MUNECA)) @ f(ABAJO)) * (np.abs(P[:, 0]) > .36) * (P[:, 0] * f(v3(1, 0, 0))[0] > 0) * (P[:, 2] > .30)
        W *= (1 - k)[:, None]
        W[:, MIS.index(f"mano_{l}")] += k
    # el hombro y la cadera reparten entre los dos lados del medio; nada de una pierna en la otra
    for a in ("muslo", "pierna", "pie", "brazo", "antebrazo", "mano"):
        W[P[:, 0] > .03, MIS.index(f"{a}_d")] = 0
        W[P[:, 0] < -.03, MIS.index(f"{a}_i")] = 0
    return MIS, W / np.maximum(W.sum(1, keepdims=True), 1e-9)


# ---------------------------------------------------------------- esculpido
def puno(a, f):
    """Un puño que agarra: el dorso, cuatro dedos alrededor del mango y el pulgar cruzado."""
    g = np.array if f > 0 else I
    en = lambda w, d, e: g(PUNO_I + AFUERA * w + ABAJO * d + _e * e)
    a.curva([g(MUNECA - ABAJO * .05), en(.014, -.075, .0), en(.030, -.030, .0)], [.056, .058, .056], .035, tramos=8)
    a.bola(en(.034, -.012, .0), (.050, .086, .056), .025)
    for i, e in enumerate((-.066, -.024, .021, .064)):
        k = (.86, .96, 1.0, .94)[i]
        a.curva([en(.044, -.010, e * .92), en(.050, .036, e), en(.012, .064 * k, e), en(-.036, .046 * k, e), en(-.048, .004, e * .97), en(-.026, -.016, e * .97)], [.0225 * k, .0235 * k, .0225 * k, .0215 * k, .0200 * k, .0165 * k], .006, tramos=14)
    a.curva([en(.006, -.062, .052), en(-.034, -.044, .086), en(-.060, .002, .074), en(-.066, .030, .034)], [.030, .0260, .0225, .0175], .012, tramos=10)


def tronco():
    a = Arcilla((-.66, -.34, -.012), (.66, .32, 1.40), .0052)
    a.cuerpo(*S.cerrada(V1, m0["T"]))
    a.bola((0, .085, 1.195), (.245, .105, .105), .09)                                       # la joroba de los hombros
    a.bola((0, -.085, .885), (.165, .120, .130), .10)                                       # la panza
    for f in (1, -1):
        a.palo((f * .115, .045, 1.14), (f * .142, -.012, 1.315), .118, .098, .055)           # los dos pescuezos
        a.bola((f * .325, .010, 1.165), (.092, .094, .094), .09)                             # los hombros
        a.bola((f * .165, -.110, 1.085), (.115, .055, .078), .045)                           # los pechos
        a.bola((f * .455, .028, .745), (.070, .074, .115), .04)                              # los antebrazos, como jamones
        a.bola((f * .165, -.045, .400), (.058, .045, .055), .03).bola((f * .172, .050, .270), (.062, .058, .098), .04)

        puno(a, f)

    def piel(P):
        # pliegues donde dobla y arrugas gruesas de cuero
        r = .0042 * fractal(P, 9, 3, 3) - .0050 * paso_suave(.80, .97, lomos(P, (7, 7, 15), 2, 4)) * paso_suave(-.1, .3, ruido(P, 5, 7))
        d1, d2, _ = celdas(P, 32, 2)
        r -= .0012 * paso_suave(.16, .0, d2 - d1)
        # venas en brazos y pantorrillas
        lejos = (np.abs(P[:, 0]) > .33) | (P[:, 2] < .33)
        return r + .0040 * paso_suave(.90, .98, lomos(P, (8, 8, 4), 1, 9)) * lejos
    return a.relieve(piel)


TRONCO = tronco()

# la piel que lleva puesta: sobre una horma más pareja que el cuerpo, para que la pollera no se meta entre las piernas
HORMA = Arcilla((-.45, -.36, .36), (.45, .34, 1.40), .0060)
_ej = [np.arange(HORMA.n[k]) * HORMA.paso + HORMA.o[k] for k in range(3)]
_P = np.stack(np.meshgrid(*_ej, indexing="ij"), -1).reshape(-1, 3)
HORMA.F = TRONCO.mide(_P).reshape(HORMA.n).astype(np.float32)
HORMA.bola((0, -.005, .735), (.255, .205, .175), .10).bola((0, .0, .600), (.275, .195, .200), .10)
for f in (1, -1):
    HORMA.bola((f * .175, -.105, 1.085), (.110, .066, .090), .05)


def zona(P):
    """Negativo donde hay piel puesta: de la panza a medio muslo, y la tira que sube al hombro derecho."""
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    q = P.reshape(-1, 3)
    r = lambda fr, sem: fractal(q, fr, 2, sem).reshape(x.shape)
    arriba = z - (.985 - .20 * np.clip(x + .06, -.2, .3) + .012 * r(14, 3))
    an = np.arctan2(y, x)
    puntas = np.abs(((an * 3.6 + .55 * r(4, 6)) % 1) - .5) * 2
    abajo = (.500 + .085 * puntas + .030 * r(6, 8)) - z
    falda = np.maximum(np.maximum(arriba, abajo), np.abs(x) - np.interp(z, [.70, .82, .92], [.315, .268, .232]))          # los brazos quedan afuera
    centro = -.120 - .085 * np.clip((z - .95) / .30, 0, 1)
    tira = np.maximum(np.maximum(np.abs(x - centro) - (.066 + .010 * r(12, 5)), .90 - z), z - 1.36)
    return np.minimum(falda, tira)


def abrigo():
    a = Arcilla(HORMA.o, HORMA.o + (HORMA.n - 1) * HORMA.paso, .0060)
    a.paso, a.n = HORMA.paso, HORMA.n
    g = HORMA.F.reshape(-1)
    c = np.abs(g) < .05
    z = np.ones(len(g))
    z[c] = zona(_P[c])
    a.F = np.maximum(np.maximum(g - .017, -(g + .014)), z).reshape(HORMA.n).astype(np.float32)

    def pelo(P):
        cinto = np.exp(-((P[:, 2] - .812 - .012 * np.sin(P[:, 0] * 9)) / .020) ** 2)
        mechas = ruido(P + .010 * np.stack([ruido(P, 22, k) for k in (1, 2, 3)], 1), (62, 62, 15), 4)
        return .0040 * mechas + .0045 * fractal(P, 11, 2, 6) - .010 * cinto
    return a.relieve(pelo, .03)


def reves(P, N):
    """El lado de adentro de la piel, que no se ve."""
    return (HORMA.mide(P) < -.002) & (P[:, 2] > .64)


def tapado(P, N):
    """La carne que queda debajo."""
    z = zona(P)
    return (z < -.070) & (P[:, 2] > .62) & (np.abs(P[:, 0]) < .30)


def pesos_abrigo(P):
    hs, W = pesos(P)
    W = W.copy()
    k = paso_suave(.78, .56, P[:, 2])[:, None]
    B_ = np.zeros_like(W)
    d = paso_suave(.10, -.10, P[:, 0])
    u = .62 * paso_suave(.74, .52, P[:, 2])
    B_[:, hs.index("muslo_d")], B_[:, hs.index("muslo_i")], B_[:, hs.index("cadera")] = u * d, u * (1 - d), 1 - u
    for h in hs:                                   # ni los brazos ni las pantorrillas tiran de la ropa
        if h.startswith(("brazo", "antebrazo", "mano", "pierna", "pie")):
            W[:, hs.index(h)] = 0
    W[:, hs.index("columna")] += .002              # al que sólo le tocaba un brazo lo lleva el tronco: sin nadie, se quedaba clavado en el lugar
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
    return hs, W * (1 - k) + B_ * k


def _vuelta():
    """Por dónde pasa el cinto: alrededor de la piel, a la altura de la cintura."""
    r = []
    for t in np.linspace(0, 2 * math.pi, 40, endpoint=False):
        d = v3(math.cos(t), math.sin(t), 0)
        x = np.linspace(.08, .42, 340)
        P = d * x[:, None] + (0, 0, .812)
        P[:, 2] += .012 * np.sin(P[:, 0] * 9)
        g = HORMA.mide(P)
        r.append(P[np.argmax(g > .016)])
    return np.array(r)


VUELTA = _vuelta()


def cinto():
    a = Arcilla(VUELTA.min(0) - .06, VUELTA.max(0) + .06 - (0, 0, 0), .0040)
    p = np.concatenate([VUELTA, VUELTA[:2]])
    a.curva(p, [.0165] * len(p), tramos=len(p) * 2)
    n = VUELTA[np.argmin(VUELTA[:, 1] + .3 * np.abs(VUELTA[:, 0] - .06))]                         # el nudo, adelante
    a.bola(n + (0, -.012, 0), (.034, .026, .028), .008)
    return a.relieve(lambda P: .0036 * np.sin(np.arctan2(P[:, 1], P[:, 0]) * 44 + P[:, 2] * 230))


def cinto_(P, N, cav, ao):
    k = np.sin(np.arctan2(P[:, 1], P[:, 0]) * 44 + P[:, 2] * 230) * .5 + .5
    c = mezcla(mezcla((.085, .048, .030), (.36, .235, .140), k), (.05, .03, .02), .7 * paso_suave(.6, .2, ao))
    return dict(color=c * (.85 + .3 * paso_suave(-.4, .4, ruido(P, 70, 3)))[:, None], rug=.7, alto=lambda Q: .0007 * ruido(Q, 160, 2))


# ---------------------------------------------------------------- las cabezas
GRANDE = 1.80
CENTRO = v3(0, -.020, .900)
CABEZA = S.cerrada((m0["V"] - CENTRO) * (GRANDE * 1.06, GRANDE, GRANDE), m0["T"])       # la persona entera: cortada en el cuello quedaba abierta, y hueca
aqui = lambda x, y, z: (v3(x, y, z) - CENTRO) * (GRANDE * 1.06, GRANDE, GRANDE)          # de la persona a la cabeza del gigante
OJO = aqui(*(C.ojos["V"][C.ojos["V"][:, 0] > 0].mean(0)))
BOCA = aqui(0, -.079, .8865)


def cabeza(cual):
    a = Arcilla((-.170, -.200, -.120), (.170, .165, .310), .0029)
    a.cuerpo(*CABEZA)
    a.pone(lambda P: np.interp(P[..., 2], [-.118, -.052], [.070, .112]) - np.hypot(P[..., 0], P[..., 1] - .005), (-.2, -.2, -.125), (.2, .2, -.062), .02, saca=True)          # sin los hombros
    a.palo((0, .010, -.095), (0, .0, -.010), .092, .080, .03)
    f_ = np.array
    # el ceño: una visera de carne y hueso
    for f in (1, -1):
        a.curva([(f * .078, OJO[1] + .024, OJO[2] + .030), (f * .046, OJO[1] - .006, OJO[2] + .036), (f * .017, OJO[1] - .016, OJO[2] + .021), (0, OJO[1] - .019, OJO[2] + .016)], [.012, .0155, .0145, .012], .018)
        a.bola((f * .055, OJO[1] + .004, OJO[2] - .040), (.024, .020, .017), .018)
    alto = .024 if cual == "d" else .0150
    ancho = .045
    a.bola(BOCA + (0, .012, -.004), (ancho, .050, alto), .010, saca=True)
    for f in (1, -1):                              # las comisuras, para abajo
        a.bola(BOCA + (f * ancho * .92, .016, -.010), (.013, .030, .012), .008, saca=True)
    # los labios, arremangados
    for s_, z in ((1, alto + .001), (-1, -alto - .006)):
        a.curva([BOCA + (f * ancho * 1.04, .018, -.010 + z * .15) for f in (-1,)] + [BOCA + (-.026, -.004, z * .9 - .004), BOCA + (0, -.010, z - .004), BOCA + (.026, -.004, z * .9 - .004)] + [BOCA + (ancho * 1.04, .018, -.010 + z * .15)],
                [.006, .0085, .0095, .0085, .006], .006)
    az = np.random.RandomState(3 if cual == "d" else 8)
    for arriba in (True, False):                   # dientes: gastados, torcidos, y los colmillos de abajo que asoman
        n = 9 if arriba else 10
        for i in range(n):
            t = (i - (n - 1) / 2) / ((n - 1) / 2) * 1.12
            c = BOCA + (.036 * math.sin(t), .034 - .034 * math.cos(t), (alto - .002 if arriba else -alto - .001))
            l, g = az.uniform(.014, .020), az.uniform(.0052, .0064)
            colm = (not arriba) and i in (1, n - 2)
            if colm:
                l, g = .040, .0075
            if az.uniform() < .12 and not colm:
                l *= .4
            d = -1 if arriba else 1
            c = c + (az.uniform(-.0015, .0015), -.010 if colm else 0, 0)
            a.curva([c - (0, 0, d * .010), c + (0, -.001, d * l * .45), c + (.002 * np.sign(t) * colm, -.003 * colm, d * l)], [g, g, g * (.25 if colm else .62)], .0015, tramos=6)
    a.bola(BOCA + (0, .034, -alto - .002), (.026, .030, .009), .006)          # la lengua
    # cuernos: cortos, de la coronilla a los costados. Al de la izquierda le falta la punta de uno
    for f in (1, -1):
        p = [(f * .044, .012, .128), (f * .070, .012, .165), (f * .082, .006, .205), (f * .074, -.006, .245)]
        rs = [.0270, .0200, .0125, .0020]
        if cual == "i" and f == 1:
            p, rs = p[:3], [.0270, .0200, .0150]
        a.curva(p, rs, .012, tramos=12)
        a.aro(p[0], np.array(p[1]) - np.array(p[0]), .024, .0075, .010)
    a.bola((0, -.045, .090), (.050, .040, .030), .03)

    def cuero(P):
        cu = P[:, 2] > .150
        cara = P[:, 1] < -.03
        r = .0030 * fractal(P, 16, 3, 5 if cual == "d" else 15)
        frente = paso_suave(.045, .07, P[:, 2]) * paso_suave(.13, .10, P[:, 2]) * cara
        r += .0022 * np.sin(P[:, 2] * 420 + 3 * ruido(P, 14, 2)) * frente                              # las arrugas de la frente
        r -= .0034 * paso_suave(.84, .97, lomos(P, (13, 13, 20), 2, 6)) * ~cu
        d1, d2, _ = celdas(P, 62, 4)
        r -= .0014 * paso_suave(.14, .0, d2 - d1) * ~cu
        ve = paso_suave(.62, .8, ruido(P, 34, 11))                                                    # verrugas
        r += .0050 * ve * ~cu * (np.abs(P[:, 2] - BOCA[2]) > .03)
        return r + .0024 * np.sin(np.linalg.norm(P - (0, .012, .06), axis=1) * 560) * cu
    a.relieve(cuero)
    if cual == "i":                                # un tajo viejo que le cruza la cara
        a.curva([(-.020, -.135, .095), (.012, -.128, .055), (.030, -.120, .020), (.052, -.098, -.020)], [.0015, .0034, .0034, .0015], .003, saca=True, tramos=8)
    return a


PUESTA = {"d": (giro(6, 4, -13), CABEZAS["d"] + (-.004, -.052, .118)), "i": (giro(4, -5, 15), CABEZAS["i"] + (.006, -.044, .112))}
GIRADA = {"d": giro(6, 4, -13), "i": giro(4, -5, 15)}


def puesta(l):
    V, F = cabeza(l).malla()
    R, p = PUESTA[l]
    return V @ R.T + p, F


# ---------------------------------------------------------------- de qué es
def carne(P, cav, ao, sem=0, semilla_rojo=None):
    """Piel gruesa, curtida por el frío: gris rosada, manchada, roja donde pega el viento, con mugre en los pliegues."""
    g, m = fractal(P, 6, 4, 1 + sem), fractal(P, 22, 4, 5 + sem)
    c = mezcla((.415, .305, .255), (.615, .480, .405), paso_suave(-.40, .45, g + .35 * m))
    c = mezcla(c, (.345, .255, .235), .55 * paso_suave(.10, .5, fractal(P, 4, 3, 12 + sem)))
    d1, d2, q = celdas(P, 32, 2)
    c = c * (.93 + .14 * q[:, None])
    c = mezcla(c, (.70, .565, .485), .35 * paso_suave(.12, .5, cav))
    hueco = np.clip(paso_suave(-.08, -.42, cav) * .32 + paso_suave(.55, .12, ao) * .75, 0, .9)
    c = mezcla(c, (.150, .082, .062), hueco)
    peca = paso_suave(.55, .75, ruido(P, 58, 9))
    c = mezcla(c, (.30, .185, .145), .22 * peca)
    rug = .60 + .12 * m - .10 * paso_suave(.1, .4, cav)

    def alto(Q):
        e1, e2, _ = celdas(Q, 150, 6)
        return -.0008 * paso_suave(.16, .0, e2 - e1) + .0009 * fractal(Q, 70, 3, 2) - .0008 * paso_suave(.86, .97, lomos(Q, 34, 2, 5))
    return dict(color=c, rug=rug, alto=alto)


def cuerpo_(P, N, cav, ao):
    r = carne(P, cav, ao)
    c = r["color"]
    x = np.abs(P[:, 0])
    # rodillas, codos y nudillos, colorados y con callo; la mugre de los pies para arriba
    for q, rad in ((RODILLA + (0, -.05, .0), .075), (CODO + (0, .05, 0), .075), (np.abs(MANO["i"][0]), .070)):
        d = np.linalg.norm(np.stack([x, P[:, 1], P[:, 2]], 1) - q, axis=1)
        c = mezcla(c, (.50, .235, .185), .45 * paso_suave(rad, rad * .4, d + .02 * fractal(P, 20, 2, 3)))
    barro = paso_suave(.24, .02, P[:, 2] + .07 * fractal(P, 9, 3, 8))
    c = mezcla(c, (.145, .105, .075), .78 * barro)
    # vello: rayas finas en antebrazos, hombros y pantorrillas
    vello = paso_suave(.15, .6, ruido(P, (120, 120, 26), 7)) * paso_suave(-.1, .35, fractal(P, 7, 2, 14)) * (((x > .36) & (P[:, 2] > .62)) | (P[:, 2] < .36) & (P[:, 2] > .09) | (P[:, 1] > .06) & (P[:, 2] > 1.0))
    c = mezcla(c, (.115, .075, .055), .55 * vello)
    una = (P[:, 2] < .045) & (P[:, 1] < -.215) & (N[:, 2] > .35)
    c = mezcla(c, (.17, .13, .09), .85 * una)
    r["color"], r["rug"] = c, r["rug"] + .2 * barro
    return r


def cabeza_(l):
    R, p = PUESTA[l]

    def pinta(P, N, cav, ao):
        Q = (P - p) @ R
        r = carne(P, cav, ao, 0 if l == "d" else 3)
        c = r["color"]
        an = np.stack([np.abs(Q[:, 0]), Q[:, 1], Q[:, 2]], 1)
        roja = np.maximum(paso_suave(.045, .012, np.linalg.norm((an - aqui(.004, -.092, .912)) * (1, .7, 1), axis=1)), paso_suave(.045, .015, np.linalg.norm(an - (.062, -.085, .005), axis=1)) * .7)
        c = mezcla(c, (.56, .285, .225), .42 * roja)                                                   # nariz y pómulos quemados por el frío
        c = mezcla(c, (.10, .055, .050), .70 * paso_suave(.032, .018, np.linalg.norm(an - OJO, axis=1)))           # ojeras
        # la boca por dentro, los labios y los dientes
        b = np.linalg.norm((Q - BOCA - (0, .006, -.002)) / (.054, .060, .032 if l == "d" else .024), axis=1)
        c = mezcla(c, (.33, .12, .105), .85 * paso_suave(1.28, 1.02, b) * (Q[:, 1] < -.05))
        dentro = paso_suave(1.02, .88, b)
        t_ = np.sqrt((Q[:, 0] / .036) ** 2 + ((Q[:, 1] - BOCA[1] - .034) / .034) ** 2)
        diente = (np.abs(t_ - 1) < .34) & (b < 1.10) & (Q[:, 1] < BOCA[1] + .034) & (np.abs(Q[:, 2] - BOCA[2]) < .036)
        c = mezcla(c, (.115, .018, .016), dentro)
        lengua = (np.linalg.norm((Q - BOCA - (0, .034, -(.026 if l == "d" else .017))) / (.030, .034, .013), axis=1) < 1.05)
        c = np.where(lengua[:, None], np.array((.42, .13, .12)), c)
        c = np.where(diente[:, None], mezcla((.70, .61, .42), (.33, .20, .10), paso_suave(.010, .030, np.abs(Q[:, 2] - BOCA[2]) + .012 * ruido(P, 60, 3))), c)
        # los cuernos
        d = np.min([np.linalg.norm(an - np.array(q), axis=1) for q in S.suave([(.044, .012, .128), (.070, .012, .165), (.082, .006, .205), (.074, -.006, .245)], 12)], 0)
        k = paso_suave(.034, .029, d + .004 * ruido(P, 40, 3)) * paso_suave(.118, .132, Q[:, 2])
        c = mezcla(c, mezcla(mezcla((.085, .062, .050), (.24, .175, .125), paso_suave(-.5, .6, ruido(P, (50, 50, 16), 3))), (.50, .42, .32), paso_suave(.215, .25, Q[:, 2])), k)
        if l == "i":
            d = np.min([np.linalg.norm(Q - np.array(q), axis=1) for q in S.suave([(-.020, -.135, .095), (.012, -.128, .055), (.030, -.120, .020), (.052, -.098, -.020)], 24)], 0)
            c = mezcla(c, (.70, .43, .37), .75 * paso_suave(.010, .004, d))
        r["color"], r["rug"] = c * (.62 + .38 * ao[:, None]), np.where(diente | lengua, .28, np.where(k > .5, .45, r["rug"] - .10 * roja))
        return r
    return pinta


def ojos_(P, N, cav, ao):
    c, rug = None, .12
    d = np.full(len(P), 999.0)
    for l in "di":
        R, p = PUESTA[l]
        for f in (1, -1):
            e = R @ (OJO * (f, 1, 1) + (0, -.0050, 0)) + p
            mira = R @ E.unidad((f * .03, -1, -.06))
            v = P - e
            n = np.linalg.norm(v, axis=1)
            d = np.minimum(d, np.where(n < .03, np.degrees(np.arccos(np.clip((v @ mira) / np.maximum(n, 1e-9), -1, 1))), 9e9))
    c = mezcla((.50, .37, .25), (.40, .13, .09), .8 * paso_suave(.8, .95, lomos(P, 60, 2)))
    c = mezcla(c, (.62, .37, .09), paso_suave(42, 36, d))
    c = mezcla(c, (.22, .08, .02), paso_suave(28, 40, d) * (d < 43))
    c = mezcla(c, (.012, .008, .006), paso_suave(18, 13, d))
    return dict(color=c, rug=rug, brilla=.10 * (d < 38) * (d > 14))


def ojos():
    ms = []
    for l in "di":
        R, p = PUESTA[l]
        for f in (1, -1):
            e = OJO * (f, 1, 1) + (0, -.0050, 0)
            V, F = Arcilla(e - .024, e + .024, .0022).bola(e, .0160).malla()
            ms.append((V @ R.T + p, F))
    return S.juntas(ms)


def pesos_ojos(P):
    return ["cabeza_d", "cabeza_i"], np.stack([P[:, 0] < 0, P[:, 0] >= 0], 1).astype(float)


def abrigo_(P, N, cav, ao):
    """Piel de un gato grande de la nieve, mal curtida: manchas oscuras en rosetas sobre pelo pardo verdoso, y un cinto de soga de cuero."""
    mecha = ruido(P + .010 * np.stack([ruido(P, 22, k) for k in (1, 2, 3)], 1), (62, 62, 15), 4)
    fina = ruido(P, (190, 190, 34), 6)
    c = mezcla((.235, .185, .085), (.460, .375, .205), np.clip(.5 + .55 * mecha + .30 * fina, 0, 1))
    c = mezcla(c, (.150, .135, .070), .6 * paso_suave(-.1, .4, fractal(P, 4, 3, 7)))
    Q = P + .016 * np.stack([ruido(P, 16, k) for k in (5, 6, 7)], 1)
    d1, d2, q = celdas(Q * (1, 1, .72), 15, 9)
    mancha = paso_suave(.50, .42, d1) * np.maximum(paso_suave(.20, .30, d1), q > .55)
    c = mezcla(c, (.040, .028, .018), .92 * mancha * (.75 + .25 * np.clip(fina + .5, 0, 1)))
    c = mezcla(c, (.62, .55, .42), .35 * paso_suave(.15, .6, fina) * paso_suave(.1, .4, cav))
    borde = paso_suave(-.020, -.002, zona(P))
    c = mezcla(c, (.29, .185, .120), .85 * borde * (np.abs(P[:, 2] - .60) > .0))
    cinto = np.exp(-((P[:, 2] - .812 - .012 * np.sin(P[:, 0] * 9)) / .020) ** 2)
    c = mezcla(c, (.05, .035, .022), .8 * cinto)
    c = mezcla(c, (.045, .032, .022), np.clip(paso_suave(.65, .2, ao) * .75 + paso_suave(-.02, -.25, cav) * .5, 0, .9))
    return dict(color=c, rug=.88, alto=lambda Q: .0016 * ruido(Q, (190, 190, 34), 6))


# ---------------------------------------------------------------- las mazas
LARGO = .66
PUNO, EJE = MANO["i"]
EJE = E.unidad(EJE)
_a = E.unidad(np.cross(EJE, (0, 0, 1)))
MARCO = np.stack([_a, np.cross(EJE, _a), EJE], 1)              # de la maza (a lo largo de Z, el puño en 0) a la mano
PUAS = [(.40, .3), (.44, 2.3), (.42, 4.4), (.50, 1.3), (.51, 3.4), (.49, 5.5)]


def maza():
    a = Arcilla((-.125, -.125, -.125), (.125, .125, LARGO + .02), .0036)
    a.curva([(0, 0, -.10), (0, 0, .10), (.006, 0, .30), (0, .004, .50), (0, 0, .56)], [.023, .025, .040, .068, .072], tramos=20)
    a.bola((0, 0, -.100), (.033, .033, .022), .008)

    def tallada(P):
        an, r = np.arctan2(P[:, 1], P[:, 0]), np.hypot(P[:, 0], P[:, 1])
        k = paso_suave(.10, .28, P[:, 2])
        return k * (.0075 * np.abs(np.cos(an * 4 + P[:, 2] * 1.5)) - .005) + (.0026 * ruido(P, (42, 42, 5), 3) - .0045 * paso_suave(.86, .98, lomos(P, (16, 16, 3.2), 2, 5))) * (P[:, 2] > .06)
    a.relieve(tallada, .03)
    for z, r, g in ((.300, .0425, .0085), (.540, .0750, .0110)):                                    # los zunchos
        a.pone(lambda P, z=z, r=r, g=g: np.maximum(np.abs(P[..., 2] - z) - g * 1.5, np.abs(np.hypot(P[..., 0], P[..., 1]) - r) - g * .55) - .001, (-.1, -.1, z - .02), (.1, .1, z + .02), .002)
    for z, t in PUAS:
        d = v3(math.cos(t), math.sin(t), .12)
        r = float(np.interp(z, [.3, .5], [.040, .068]))
        a.curva([d * (r - .01, r - .01, 0) + (0, 0, z), d * (r + .020, r + .020, 0) + (0, 0, z + .004), d * (r + .052, r + .052, 0) + (0, 0, z + .014)], [.0125, .0100, .0016], .003, tramos=6)
    return a


def maza_():
    V, F = maza().malla()
    return V @ MARCO.T + PUNO, F


def madera_(P, N, cav, ao):
    Q = (P - PUNO) @ MARCO
    r, an, z = np.hypot(Q[:, 0], Q[:, 1]), np.arctan2(Q[:, 1], Q[:, 0]), Q[:, 2]
    veta = ruido(np.stack([np.cos(an) * 1.6, np.sin(an) * 1.6, z * 2.0], 1), 5, 3) * .6 + ruido(Q, (120, 120, 9), 5) * .5
    c = mezcla((.155, .080, .050), (.390, .225, .145), np.clip(.5 + .75 * veta, 0, 1))
    c = mezcla(c, (.56, .42, .29), .5 * paso_suave(.20, .5, cav))
    c = mezcla(c, (.040, .025, .018), np.clip(paso_suave(.04, -.2, cav) * .9 + paso_suave(.6, .2, ao) * .5, 0, .92))
    c = mezcla(c, (.62, .50, .34), .85 * paso_suave(.5595, .563, z) * paso_suave(-.4, .5, np.sin(r * 700)) * (N @ EJE > .5))                      # los anillos del corte
    tira = (z < .075) & (z > -.088)
    c = np.where(tira[:, None], mezcla((.09, .052, .032), (.34, .22, .135), paso_suave(-.6, .7, np.sin(z * 330 + an))), c)
    base_ = np.interp(z, [.1, .3, .5, .56], [.025, .040, .068, .072])
    pua = (r > base_ + .012) & (z > .37) & (z < .535)
    c = np.where(pua[:, None], mezcla((.46, .37, .25), (.82, .76, .64), paso_suave(.07, .115, r)), c)
    fierro = ((np.abs(z - .300) < .0135) | (np.abs(z - .540) < .0170)) & (N @ EJE < .8) & ~pua
    ox = paso_suave(-.1, .45, fractal(P, 32, 4, 7))
    c = np.where(fierro[:, None], mezcla((.40, .33, .22), (.17, .085, .045), ox * .8), c)
    c = mezcla(c, (.17, .022, .014), .75 * paso_suave(.10, .45, fractal(P, 13, 4, 16)) * paso_suave(.42, .52, z) * ~fierro)
    return dict(color=c, rug=np.where(fierro, .46 + .3 * ox, np.where(pua, .45, .78)), metal=np.where(fierro, .8 - .65 * ox, 0), alto=lambda X: .0010 * ruido((X - PUNO) @ MARCO, (120, 120, 9), 5))


cara = lambda l: (lambda V: paso_suave(-.02, -.09, ((V - PUESTA[l][1]) @ PUESTA[l][0])[:, 1]) * .7 + .3)
PARTES = [
    Parte("cuerpo", TRONCO, pesos, cuerpo_, 5120, cortes=9, minimo=340, borra=tapado, peso=1.1, liso=5),
    Parte("cabeza_d", puesta("d"), "cabeza_d", cabeza_("d"), 1900, nitido=1.75, cortes=6, minimo=90, cuida=cara("d"), liso=2),
    Parte("cabeza_i", puesta("i"), "cabeza_i", cabeza_("i"), 1900, nitido=1.75, cortes=6, minimo=90, cuida=cara("i"), liso=2),
    Parte("ojos", ojos(), pesos_ojos, ojos_, 200, nitido=1.5, cortes=2, minimo=0, niveles=2),
    Parte("abrigo", abrigo(), pesos_abrigo, abrigo_, 2050, cortes=9, minimo=150, borra=reves, liso=14),
    Parte("cinto", cinto(), pesos_abrigo, cinto_, 520, liso=5, cortes=8, minimo=40),
    Parte("maza", maza_(), "maza_i", madera_, 620, espejo="maza_d", cortes=3, minimo=36, aparte=True)]

# ---------------------------------------------------------------- cómo se mueve
B = Bipedo(HUESOS)
PASO, APOYO = 1.15, .62
_s = lambda x: math.sin(2 * math.pi * x)
_c = lambda x: math.cos(2 * math.pi * x)
ED, EI = MANO["d"][1], MANO["i"][1]
ARRIBA = v3(0, 0, 1)


def torso(q, baja=.05, inclina=14, tuerce=0, x=0, y=.02, ladea=0, cd=(0, 0, 0), ci=(0, 0, 0)):
    q.va("cadera", (x, y, -baja), (inclina * .35, ladea * .5, tuerce * .35))
    q.gira("columna", inclina * .35, ladea * .3, tuerce * .3)
    q.gira("pecho", inclina * .55, ladea * .3, tuerce * .6)
    for l, c in (("d", cd), ("i", ci)):
        q.gira(f"cabeza_{l}", c[0] - inclina * .95, c[1], c[2] - tuerce * .8)


def mano(q, l, donde, punta, codo=None, lomo=None):
    """punta: hacia dónde apunta la maza."""
    f = -1 if l == "d" else 1
    e = ED if l == "d" else EI
    q.brazo(l, donde, (f * .8, 1, -.1) if codo is None else codo, (e, punta))


def pies(q, d=(-.03, .07, 0), i=(.03, -.09, 0), pd=0, pi=0):
    q.pierna("d", d, pd, 20, (.35, -1, 0))
    q.pierna("i", i, pi, 14, (.32, -1, 0))


def quieto(f, t):
    q = B.pose()
    r = _s(f)
    torso(q, .055 + .010 * r, 15 + 2.2 * r, 4 * _s(f + .2), x=.014 * _s(f + .1),
          cd=(3 * _s(f + .4), 3 * r, 16 * max(0, _s(f + .1)) ** 2 - 6 * max(0, -_s(f + .1))), ci=(4 * _s(2 * f + .3), -3 * r, -18 * max(0, _s(f + .55)) ** 2 + 5 * max(0, -_s(f + .55))))
    q.gira("clavicula_d", 0, 4 * r, 0)
    q.gira("clavicula_i", 0, -4 * r, 0)
    pies(q)
    mano(q, "d", (-.500, -.155 + .008 * r, .600 + .016 * r), (-.10, -1, -.42 + .05 * r))
    mano(q, "i", (.470, -.230 - .008 * r, .665 + .020 * _s(f + .1)), (-.12, -1, .30 + .08 * r))
    return q.sale()


def caminar(f, t):
    q = B.pose()
    torso(q, .075 + .024 * _c(2 * f + .12), 21 + 3 * _s(2 * f), 13 * _s(f + .05), x=.030 * _s(f + .30), ladea=3.5 * _s(f + .3), cd=(5 * _s(f), 0, 4 * _s(f)), ci=(5 * _s(f + .4), 0, 4 * _s(f + .2)))
    for l, g in (("d", f), ("i", f + .5)):
        a, z = T.pisada(g, PASO, .13, APOYO)
        p = float(np.interp(g % 1, [0, .10, .42, .62, .74, .90, 1.0], [15, 0, 0, -30, -24, 12, 15]))
        q.pierna(l, ((-1 if l == "d" else 1) * .012, a - .01, z + max(-p, 0) * .0019), p, 14, (.30, -1, 0))
    b = _s(f + .05)
    mano(q, "d", (-.485, -.110 + .270 * b, .625 + .050 * abs(b)), (-.05 + .05 * b, -1, -.28 - .22 * b))
    mano(q, "i", (.485, -.110 - .270 * b, .625 + .050 * abs(b)), (.05 + .05 * b, -1, -.28 + .22 * b))
    return q.sale()


# ---- la pelea. Las manos, los codos y los pies, como los piden mano() y pies(); ed, ei: hacia dónde apunta cada maza
G = dict(baja=.085, inclina=20, tuerce=-6, x=.010, y=.010, ladea=0, cd=(0, 0, 0), ci=(0, 0, 0), sube=0,
         md=(-.500, -.270, .760), ed=(.10, -.80, .60), kd=(-.8, 1, -.1), mi=(.520, -.150, .900), ei=(-.10, -.45, .90), ki=(.8, 1, -.1),
         pd=(-.045, .130, 0), ad=0, pi=(.045, -.130, 0), ai=0)


def pelea(v):
    q = B.pose()
    torso(q, v.baja, v.inclina, v.tuerce, v.x, v.y, v.ladea, v.cd, v.ci)
    q.gira("clavicula_d", 0, v.sube, 0)
    q.gira("clavicula_i", 0, -v.sube, 0)
    pies(q, v.pd, v.pi, v.ad, v.ai)
    mano(q, "d", v.md, v.ed, v.kd)
    mano(q, "i", v.mi, v.ei, v.ki)
    return q


def guardia(f, t):
    """Con las dos mazas levantadas, pasa el peso de una pierna a la otra; cada cabeza mira por su cuenta."""
    v = acto(1, G)(0)
    a, b, c = _s(f), 1 - _c(f), _s(2 * f)                    # las tres valen cero al empezar: de ahí salen los golpes
    v.baja += .014 * b * .5 + .010 * c
    v.x += .040 * a
    v.y -= .012 * b
    v.ladea += 3.0 * a
    v.inclina += 2.0 * c
    v.tuerce += 5 * a
    v.sube = 3 * c
    v.cd = (3 * c, 3 * a, 7 * b * .5 - 5 * a)
    v.ci = (-3 * a, -3 * a, -8 * b * .5 + 4 * c)
    v.md = v3(*v.md) + v3(.025 * a, -.020 * b, .030 * a + .012 * c)
    v.ed = v3(*v.ed) + v3(.05 * a, 0, .16 * a)
    v.mi = v3(*v.mi) + v3(.025 * a, .015 * b, -.030 * a + .012 * c)
    v.ei = v3(*v.ei) + v3(0, -.10 * b, .10 * a)
    return pelea(v).sale()


# El revés de 1997: abre los dos brazos, el pecho para afuera, y la maza derecha barre de costado a costado a la altura del pecho mientras la izquierda se va para arriba. Toca a los 0,333 s
_uno = acto(.8, G,
            (.08, dict(baja=.098, inclina=17)),
            (.18, dict(baja=.050, inclina=-9, tuerce=-38, y=.090, x=-.040, ladea=-4, sube=8, cd=(-7, 0, -4), ci=(-4, 0, -8), md=(-.640, .200, 1.150), ed=(-.45, .55, .80), kd=(-.7, .7, -.6), mi=(.560, -.230, 1.060), ei=(.25, -.55, 1), ki=(.9, .5, -.6), pi=(.045, -.150, .060), ai=12)),
            (.25, dict(baja=.070, inclina=4, tuerce=-16, y=.020, x=.000, md=(-.560, -.200, 1.080), ed=(-.80, -.10, .62), kd=(-1, .4, -.2), pi=(.050, -.235, .030), ai=8)),
            (.3333, dict(baja=.125, inclina=27, tuerce=33, y=-.110, x=.050, ladea=5, sube=2, cd=(9, 0, 4), ci=(7, 0, 0), md=(-.120, -.600, .790), ed=(-.05, -1, -.16), kd=(-1, .1, .3), mi=(.540, .030, 1.180), ei=(.40, .30, 1), ki=(.9, .6, -.4), pi=(.050, -.250, 0), ai=0, pd=(-.050, .165, .058), ad=-22)),
            (.41, dict(baja=.145, inclina=30, tuerce=50, y=-.130, x=.062, ladea=7, cd=(12, 0, 0), ci=(8, 0, -4), md=(.120, -.530, .790), ed=(.90, -.75, -.14), kd=(-1, .1, .3), mi=(.520, .130, 1.240), ei=(.35, .60, .9), pi=(.050, -.250, 0), pd=(-.050, .165, .066), ad=-25)),
            (.52, dict(baja=.120, inclina=25, tuerce=36, y=-.090, x=.045, md=(-.080, -.470, .770), ed=(.70, -.85, .0), pi=(.050, -.250, 0), pd=(-.048, .150, .034), ad=-14)),
            (.66, dict(baja=.092, tuerce=8, y=-.020, md=(-.380, -.330, .760), ed=(.25, -1, .30), pi=(.047, -.175, .040), ai=6)),
            tarde=dict(cd=.03, ci=.045, mi=.02, ei=.03, ed=.012))

# El segundo: la izquierda, que había quedado arriba, pasa por encima de las cabezas y aplasta, con todo el cuerpo sobre la pierna de adelante; la derecha se le va para atrás
_dos = acto(.9, G,
            (.08, dict(baja=.100, inclina=18)),
            (.19, dict(baja=.018, inclina=-14, tuerce=30, y=.100, x=-.020, ladea=4, sube=12, cd=(-10, 0, 0), ci=(-12, 0, 0), mi=(.330, .110, 1.560), ei=(.05, .80, .75), ki=(.9, .3, .3), md=(-.520, -.330, .800), ed=(-.10, -1, .15), pi=(.045, -.110, .070), ai=16)),
            (.26, dict(baja=.050, inclina=10, tuerce=12, y=.010, x=.015, mi=(.275, -.450, 1.330), ei=(.02, -.75, .85), pi=(.050, -.250, .040), ai=10)),
            (.3333, dict(baja=.175, inclina=42, tuerce=-20, y=-.135, x=.060, ladea=-3, sube=0, cd=(14, 0, 0), ci=(16, 0, 0), mi=(.140, -.620, .700), ei=(-.05, -1, -.38), ki=(1, .2, .3), md=(-.560, .060, .700), ed=(-.30, -.10, -1), kd=(-.9, .9, .1), pi=(.050, -.280, 0), ai=0, pd=(-.050, .180, .074), ad=-28)),
            (.40, dict(baja=.205, inclina=50, tuerce=-28, y=-.140, x=.066, cd=(20, 0, 4), ci=(22, 0, -4), mi=(.090, -.560, .520), ei=(-.10, -1, -.62), md=(-.560, .170, .720), ed=(-.35, .35, -1), pi=(.050, -.280, 0), pd=(-.050, .180, .078), ad=-30)),
            (.47, dict(baja=.188, inclina=46, mi=(.100, -.565, .560), ei=(-.10, -1, -.50))),
            (.56, dict(baja=.180, inclina=43, tuerce=-24, y=-.120, mi=(.130, -.560, .560), ei=(-.10, -1, -.45), md=(-.550, .080, .700), pi=(.050, -.280, 0), pd=(-.050, .172, .058), ad=-22)),
            (.74, dict(baja=.110, inclina=28, tuerce=-12, y=-.030, x=.030, mi=(.440, -.330, .780), ei=(-.12, -.95, .35), md=(-.520, -.160, .720), ed=(-.05, -.95, .10), pi=(.047, -.190, .045), ai=8)),
            tarde=dict(cd=.03, ci=.02, md=.03, ed=.04, ei=.012))

# Le dan: es grande, y no lo mueve casi nada; se le van las cabezas, levanta los codos y da medio paso atrás
_golpe = acto(.5, G,
              (.10, dict(baja=.060, inclina=1, tuerce=14, y=.080, x=-.020, ladea=-5, sube=8, cd=(-20, -9, 14), ci=(-12, -6, 20), md=(-.560, -.160, .860), ed=(-.25, -.6, .9), mi=(.590, -.050, 1.000), ei=(.15, -.25, 1), pd=(-.055, .170, .030), ad=8)),
              (.22, dict(baja=.115, inclina=13, tuerce=8, y=.075, ladea=-2, cd=(-4, -3, 6), ci=(-8, 4, 6), pd=(-.060, .215, 0), ad=0)),
              (.38, dict(baja=.100, inclina=20, y=.035, cd=(4, 0, 0), ci=(3, 0, 0), pd=(-.050, .165, .030), ad=8)),
              tarde=dict(cd=.01, ci=.045, ei=.03, ed=.02))


# ---- las caídas: la cadera, y cada hueso con sus tres giros
def tirado(v):
    q = B.pose()
    q.va("cadera", v.va, v.cadera)
    q.gira("columna", *v.columna)
    q.gira("pecho", *v.pecho)
    q.gira("cabeza_d", *v.cd)
    q.gira("cabeza_i", *v.ci)
    q.pierna("d", v.pd, v.ad, v.bd, v.rd)
    q.pierna("i", v.pi, v.ai, v.bi, v.ri)
    mano(q, "d", v.md, v.ed, v.kd)
    mano(q, "i", v.mi, v.ei, v.ki)
    return q


M_ = dict(va=(.010, .010, -.085), cadera=(7, 0, -2.1), columna=(7, 0, -1.8), pecho=(11, 0, -3.6), cd=(-19, 0, 4.8), ci=(-19, 0, 4.8), **{k: G[k] for k in ("md", "ed", "kd", "mi", "ei", "ki", "pd", "ad", "pi", "ai")},
          bd=20, rd=(.35, -1, 0), bi=14, ri=(.32, -1, 0))
# De frente, como en 1997: se le abren los brazos, busca pie para atrás, no lo encuentra, y se va entero de espaldas. Es alto: tarda en caer y el suelo lo hace rebotar
_espaldas = acto(1.0, M_,
                 (.106, dict(va=(-.01, .080, -.045), cadera=(-9, 3, 4), columna=(-9, 0, 3), pecho=(-13, 0, 5), cd=(-22, -8, 10), ci=(-26, 8, -8), md=(-.720, -.050, 1.080), ed=(-1, -.35, .45), kd=(-.4, .8, -.6), mi=(.730, .020, 1.160), ei=(1, -.30, .55), ki=(.4, .8, -.6),
                             pd=(-.050, .190, .070), ad=14)),
                 (.246, dict(va=(-.01, .170, -.110), cadera=(-20, 4, 7), columna=(-8, 0, 2), pecho=(-9, 0, 4), cd=(-6, -4, 8), ci=(-2, 6, -6), md=(-.760, .210, 1.080), ed=(-1, .15, .50), mi=(.760, .260, 1.130), ei=(1, .10, .55), pd=(-.070, .290, 0), ad=0, pi=(.060, -.200, .080), ai=26)),
                 (.422, dict(va=(0, .300, -.370), cadera=(-46, 5, 8), columna=(0, 0, 1), pecho=(4, 0, 4), cd=(18, 0, 10), ci=(24, 0, -8), md=(-.760, .560, .640), ed=(-1, .05, .40), kd=(-.3, .4, -1), mi=(.750, .600, .720), ei=(1, 0, .50), ki=(.3, .4, -1),
                             pd=(-.080, .170, .010), ad=10, rd=(.6, -1, .4), pi=(.090, -.260, .190), ai=38, bi=24, ri=(.6, -1, .5))),
                 (.563, dict(va=(0, .325, -.530), cadera=(-85, 4, 8), columna=(-3, 0, 0), pecho=(0, 0, 3), cd=(-15, -8, 18), ci=(-12, 8, -16), md=(-.690, .680, .150), ed=(-1, -.05, .0), kd=(-.3, .5, -.6), mi=(.680, .760, .155), ei=(.97, -.20, .0), ki=(.3, .5, -.6),
                             pd=(-.100, .000, .060), ad=26, bd=40, rd=(.8, -.7, .6), pi=(.120, -.260, .200), ai=52, bi=34, ri=(.8, -.6, .45))),
                 (.642, dict(va=(0, .328, -.500), cadera=(-81, 4, 8), pecho=(3, 0, 3), cd=(2, -9, 20), ci=(6, 8, -18), md=(-.690, .680, .195), mi=(.680, .760, .215))),
                 (.739, dict(va=(0, .330, -.530), cadera=(-85, 4, 8), pecho=(0, 0, 3), cd=(-13, -10, 26), ci=(-10, 8, -24), md=(-.690, .680, .150), mi=(.680, .760, .150), pd=(-.120, -.110, .012), ad=18, bd=48, rd=(.9, -.5, .6), pi=(.140, -.270, .030), ai=36, bi=40, ri=(1, -.2, .35))),
                 (.880, dict(pi=(.150, -.260, .010), ai=30, cd=(-13, -10, 32), ci=(-10, 8, -30))),
                 vuelve=False, tarde=dict(cd=.03, ci=.05, md=.02, mi=.03))
# Por detrás: el golpe lo arquea, da un paso para no caerse, se le doblan las rodillas y se viene abajo de cara
_boca = acto(1.0, M_,
             (.106, dict(va=(.01, -.070, -.060), cadera=(-3, 0, 4), columna=(-12, 0, 0), pecho=(-18, 0, -4), cd=(-26, -6, 6), ci=(-30, 6, -6), md=(-.700, .080, .980), ed=(-1, -.2, .5), kd=(-.5, .8, -.5), mi=(.710, .050, 1.050), ei=(1, -.2, .55), ki=(.5, .8, -.5), pd=(-.045, .080, .060), ad=-14)),
             (.246, dict(va=(.01, -.160, -.170), cadera=(12, -3, 2), columna=(4, 0, 0), pecho=(6, 0, 0), cd=(-14, -2, 4), ci=(-18, 2, -4), md=(-.680, -.330, .860), ed=(-.8, -.8, .25), mi=(.680, -.360, .930), ei=(.8, -.8, .3), pd=(-.050, -.090, 0), ad=0, pi=(.050, -.100, .055), ai=-22)),
             (.405, dict(va=(.02, -.210, -.385), cadera=(34, -4, 2), columna=(10, 0, 0), pecho=(14, 0, 0), cd=(-26, 0, 4), ci=(-22, 0, -4), md=(-.660, -.700, .420), ed=(-.6, -1, .0), kd=(-.8, .4, .7), mi=(.650, -.740, .500), ei=(.6, -1, .05), ki=(.8, .4, .7),
                         pd=(-.060, .120, .110), ad=-50, rd=(.4, -1, -.3), pi=(.060, .150, .115), ai=-52, ri=(.4, -1, -.3))),
             (.581, dict(va=(.02, -.180, -.470), cadera=(83, -3, 0), columna=(2, 0, 0), pecho=(0, 0, 0), cd=(-10, 0, 22), ci=(-6, 0, -26), md=(-.640, -.880, .110), ed=(-.55, -1, 0), kd=(-.8, .3, .8), mi=(.600, -.930, .115), ei=(.7, -1, 0), ki=(.8, .3, .8),
                         pd=(-.110, .470, .110), ad=-82, rd=(.5, -.6, -1), pi=(.130, .440, .120), ai=-84, ri=(.6, -.5, -1))),
             (.669, dict(va=(.02, -.180, -.440), cadera=(80, -3, 0), pecho=(-4, 0, 0), cd=(-22, 0, 26), ci=(-18, 0, -30), md=(-.640, -.880, .150), mi=(.600, -.930, .160))),
             (.774, dict(va=(.02, -.180, -.470), cadera=(83, -3, 0), pecho=(0, 0, 0), cd=(-9, 0, 30), ci=(-5, 0, -36), md=(-.640, -.880, .108), mi=(.600, -.930, .108), pd=(-.130, .480, .100), pi=(.150, .450, .105))),
             vuelve=False, tarde=dict(cd=.03, ci=.05, md=.02, mi=.03))

de = lambda a, pone=pelea: lambda f, t: pone(a(t)).sale()
S.sacar("haubudam", PARTES, HUESOS, {"quieto-loop": (3.0, quieto), "guardia-loop": (1.8, guardia), "caminar-loop": (1.2, caminar), "atacar_1": (.8, de(_uno)), "atacar_2": (.9, de(_dos)), "golpeado": (.5, de(_golpe)),
                                     "morir": (1.0, de(_espaldas, tirado)), "morir_2": (1.0, de(_boca, tirado))}, paso=PASO, escala=1.06, material={"brillo": .8, "carne": "Vector3(0.10, 0.035, 0.022)"})
