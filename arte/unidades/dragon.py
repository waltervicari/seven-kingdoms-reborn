"""El dragón de los normandos. El dibujo del mapa: cuerpo macizo, ancas redondas, garras que cuelgan, el cuello estirado y el hocico de pico, dos cuernos largos para atrás,
placas en el lomo y púas en la cola del color del reino, y alas de murciélago de un ocre que con la luz atrás se prende. La lámina: cabeza grande, cuero partido en escamas,
púas altas en la cola y la bola de fuego que sale de la boca.

El cuerpo y la cabeza se funden por separado (la cabeza, con el doble de detalle) sobre cielo.py. La piel: cada escama nace en un punto propio, repartidos con la distancia que
pide cada zona (grandes en el lomo, chicas en los pliegues, la cara y los dedos), estirada para donde crece y encimada sobre la que sigue. Un hueso que no mueve nada, «a_fuego»,
lleva en su corrimiento cuánto fuego tiene en la garganta: lo lee dragon.gdshaderinc. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import os
import sys
import types

import cielo as C
import numpy as np
from cielo import Cadena, Piel, bola, cano, celdas, curva, espejo, grilla, mez, rgb, ruido, suave
from mathutils.kdtree import KDTree

A = np.array
C.LADO = 2048
V3 = lambda *a: A(a, float)

# ---------------------------------------------------------------- la cabeza, en sus ejes: y = 0 en la nuca, y para adelante es negativo
NUCA, CAB, BAJA = A((0, -.985, .925)), 1.36, math.radians(7)
_R = A([[1, 0, 0], [0, math.cos(BAJA), -math.sin(BAJA)], [0, math.sin(BAJA), math.cos(BAJA)]])


def en_cara(p):
    """De los ejes de la cabeza a los del modelo; si trae radios, también."""
    p = A(p, float)
    q = NUCA + (p[..., :3] @ _R.T) * CAB
    return np.concatenate([q, p[..., 3:] * CAB], -1)


def de_cara(P):
    return ((P - NUCA) @ _R) / CAB


H = lambda pts: [tuple(float(x) for x in en_cara(p)) for p in pts]
OJO_ = A((.0865, -.147, .035))
OJO = en_cara(OJO_)

# ---------------------------------------------------------------- el esqueleto
HUESOS = {
    "a_fuego": ((0, 0, 0), None),
    "cadera": ((0, .34, .42), None), "pecho": ((0, -.02, .46), "cadera"),
    "cuello_1": ((0, -.42, .58), "pecho"), "cuello_2": ((0, -.62, .74), "cuello_1"), "cuello_3": ((0, -.82, .86), "cuello_2"),
    "cabeza": (tuple(NUCA), "cuello_3"), "mandibula": (tuple(float(x) for x in en_cara((0, -.045, -.045))), "cabeza"),
    "cola_1": ((0, .62, .42), "cadera"), "cola_2": ((0, .84, .38), "cola_1"), "cola_3": ((0, 1.05, .34), "cola_2"), "cola_4": ((0, 1.26, .315), "cola_3"), "cola_5": ((0, 1.47, .315), "cola_4")}
S, E_, W = A((.16, -.19, .67)), A((.60, .08, .84)), A((1.04, -.28, .96))
DEDOS = [((1.52, -.40, 1.02), (2.02, -.10, .90)), ((1.52, .02, .96), (1.88, .56, .78)), ((1.32, .30, .90), (1.46, .92, .70)), ((1.04, .32, .86), (.94, .98, .64))]
CADERA = A((.13, .50, .56))
for k, (h, p, de) in enumerate([("ala", S, "pecho"), ("ante", E_, "ala"), ("mano", W, "ante")] + [(f"dedo{i}", W, "mano") for i in range(1, 5)]
                               + [(f"punta{i}", DEDOS[i - 1][0], f"dedo{i}") for i in range(1, 5)]
                               + [("brazo", (.19, -.30, .42), "pecho"), ("codo", (.30, -.19, .20), "brazo"), ("garra", (.300, -.40, .05), "codo"),
                                  ("muslo", (.18, .38, .38), "cadera"), ("pierna", (.31, .20, .16), "muslo"), ("pata", (.285, .50, .01), "pierna")]):
    for l, sx in (("i", 1), ("d", -1)):
        HUESOS[f"{h}_{l}"] = ((p[0] * sx, p[1], p[2]), de if de in ("pecho", "cadera") else f"{de}_{l}")

# ---------------------------------------------------------------- los miembros: x, y, z, medio ancho, medio alto
TORSO = Cadena("torso", [(0, .74, .43, .125, .125), (0, .58, .435, .205, .20), (0, .38, .425, .250, .240), (0, .16, .43, .228, .222), (0, -.10, .445, .285, .315), (0, -.28, .495, .290, .330),
                         (0, -.44, .57, .222, .250), (0, -.54, .64, .155, .165)], [(0, "cola_1"), (.16, "cadera"), (.46, "pecho"), (.93, "cuello_1")], .12, n=44, lados=30)
CUELLO = Cadena("cuello", [(0, -.30, .51, .21, .25), (0, -.46, .62, .176, .205), (0, -.62, .735, .146, .164), (0, -.80, .845, .128, .140), (0, -.94, .905, .122, .124), (0, -1.03, .925, .100, .098)],
                [(0, "pecho"), (.16, "cuello_1"), (.40, "cuello_2"), (.66, "cuello_3"), (.90, "cabeza")], .13, n=34, lados=26)
COLA = Cadena("cola", [(0, .52, .43, .18, .185), (0, .72, .41, .142, .146), (0, .95, .36, .104, .106), (0, 1.18, .325, .072, .074), (0, 1.42, .31, .044, .046), (0, 1.62, .325, .024, .025), (0, 1.76, .345, .009, .010)],
              [(0, "cadera"), (.08, "cola_1"), (.26, "cola_2"), (.43, "cola_3"), (.60, "cola_4"), (.78, "cola_5")], .10, n=50, lados=22)
BRAZO = Cadena("brazo_i", [(.13, -.30, .50, .13, .14), (.225, -.29, .37, .108, .122), (.30, -.19, .215, .072, .078), (.304, -.29, .13, .074, .072), (.300, -.40, .055, .050, .046)],
               [(0, "pecho"), (.17, "brazo_i"), (.52, "codo_i"), (.95, "garra_i")], .07, n=30, arriba=(1, 0, 0))
MUSLO = Cadena("muslo_i", [(.13, .42, .44, .15, .17), (.225, .35, .32, .138, .185), (.295, .24, .19, .094, .114), (.302, .33, .10, .068, .074), (.288, .48, .025, .048, .050), (.285, .49, -.05, .044, .042)],
               [(0, "cadera"), (.16, "muslo_i"), (.43, "pierna_i"), (.80, "pata_i")], .07, n=34, arriba=(1, 0, 0))
ALA = Cadena("ala_i", [(.09, -.17, .60, .105, .105), (.21, -.165, .70, .082, .094), (.40, -.02, .785, .056, .066), (*E_, .043, .046), (.80, -.09, .905, .046, .042), (*W, .032, .030)],
             [(0, "pecho"), (.14, "ala_i"), (.60, "ante_i"), (.98, "mano_i")], .06, n=40, lados=18, arriba=(0, 0, 1))


def dedos(c, para, largo, r, hueso, abre, baja=.35):
    """Los dedos de una pata: cada uno sale del medio, se arquea con sus nudillos y termina en una uña (que va aparte). El último, para atrás."""
    ds, unas = [], []
    for k, (g, l) in enumerate(abre):
        a = math.radians(g + para)
        d = A((math.sin(a), -math.cos(a), 0))
        p = [c + d * largo * l * f + A((0, 0, z)) for f, z in ((.10, 0), (.34, .026), (.56, .018), (.80, .010 - baja * .05), (1.0, -.026 - baja * .06))]
        ds.append(Cadena(f"{hueso}{k}", [(*q, w, w * .95) for q, w in zip(p, (r, r * 1.04, r * .80, r * .92, r * .55))], [(0, f"{hueso}_i")], n=18, lados=12))
        q = [p[3] * .25 + p[4] * .75, p[4] + d * .034 + A((0, 0, .008)), p[4] + d * .078 + A((0, 0, -.026)), p[4] + d * .100 + A((0, 0, -.090))]
        unas.append([(*x, w, w * 1.35) for x, w in zip(q, (r * .60, r * .66, r * .42, .001))])
    return ds, unas


GARRA, UNAS_G = dedos(A((.300, -.42, .032)), 0, .150, .034, "garra", ((-40, .95), (-4, 1.08), (32, .95), (150, .55)))
PATA, UNAS_P = dedos(A((.285, .465, -.075)), 0, .180, .040, "pata", ((-36, .95), (0, 1.06), (36, .95), (165, .55)))
CADENAS = [TORSO, CUELLO, COLA] + [x for c in [BRAZO, MUSLO, ALA] + GARRA + PATA for x in (c, c.espejo())]
NOMBRES = [c.nombre for c in CADENAS]
CUAL = {n: i for i, n in enumerate(NOMBRES)}
FINO = [i for i, n in enumerate(NOMBRES) if n.startswith(("garra", "pata"))]
MUSCULOS = espejo([
    bola((.190, .39, .37), (.118, .235, .195), (24, 0, 0)), bola((.215, .30, .30), (.112, .170, .175), (-10, 0, 0)), bola((.262, .25, .235), (.080, .110, .120), (-25, 0, 0)), bola((.300, .275, .145), (.062, .080, .072)),      # el anca, el muslo y la pantorrilla
    bola((.170, -.25, .58), (.112, .215, .150), (-24, 0, 0)), bola((.200, -.29, .47), (.112, .140, .165), (0, 0, 0)), bola((.250, -.28, .35), (.090, .105, .140), (10, 0, 0)), bola((.302, -.245, .165), (.064, .080, .062)),     # el hombro y el brazo
    bola((.115, -.10, .665), (.082, .215, .072), (0, 0, 12)), bola((.10, -.34, .40), (.105, .150, .115), (-30, 0, 0)), bola((.30, -.09, .775), (.055, .13, .070), (0, 0, -35)),
    bola((.70, .00, .872), (.040, .10, .036), (0, 0, 42)), bola((.085, .56, .50), (.085, .16, .075)), bola((.095, -.62, .74), (.060, .16, .075), (-38, 0, 0))]) \
    + [bola((0, -.37, .455), (.150, .17, .165)), bola((0, .02, .37), (.205, .30, .195))] \
    + espejo([bola((.300, -.42, .032), (.056, .064, .040)), bola((.285, .465, -.075), (.064, .078, .044))])

CARA = Cadena("cara", H([(0, .055, .000, .080, .080), (0, -.05, .034, .112, .098), (0, -.14, .034, .099, .080), (0, -.24, .012, .072, .058), (0, -.35, -.008, .060, .045), (0, -.45, -.024, .050, .038),
                         (0, -.508, -.046, .033, .031), (0, -.545, -.078, .010, .018)]), [(0, "cabeza")], n=44, lados=32, cuadrado=2.8)
QUIJADA = Cadena("quijada", H([(0, .02, -.060, .092, .056), (0, -.11, -.094, .086, .044), (0, -.24, -.120, .062, .034), (0, -.36, -.135, .049, .029), (0, -.455, -.136, .030, .022), (0, -.485, -.128, .012, .012)]),
                 [(0, "cabeza"), (.14, "mandibula")], .09, n=36, lados=24, cuadrado=2.5)
CARAS = [CARA, QUIJADA]
G_ = lambda c, r, giro=(0, 0, 0): bola(en_cara(c), A(r) * CAB, (giro[0] - math.degrees(-BAJA), giro[1], giro[2]))
RASGOS = espejo([
    G_((.080, .005, -.030), (.040, .080, .062)), G_((.078, -.115, .083), (.027, .115, .021), (13, 0, 15)), G_((.088, -.070, .004), (.028, .075, .024), (-6, 0, 0)),      # la mandíbula, la ceja y el pómulo
    G_((.064, -.225, .000), (.017, .075, .017), (12, 0, 12)), G_((.030, -.440, .004), (.017, .052, .012), (4, 0, 14)), G_((.052, .040, .055), (.036, .055, .040)),
    cano(H([(.092, -.06, -.030, .013, .015), (.082, -.14, -.038, .014, .014), (.066, -.25, -.040, .013, .013), (.054, -.36, -.051, .012, .012), (.040, -.45, -.062, .012, .012), (.018, -.515, -.082, .009, .010)]), 22, 9),
    cano(H([(.088, -.06, -.066, .012, .012), (.077, -.14, -.078, .012, .012), (.058, -.25, -.098, .011, .011), (.046, -.36, -.113, .010, .010), (.024, -.452, -.120, .010, .010)]), 22, 9),
    # los párpados: dos rollos alrededor del ojo
    cano(H([(.089, -.106, .052, .008, .008), (.1035, -.126, .058, .011, .011), (.1025, -.158, .049, .012, .011), (.086, -.192, .026, .009, .008)]), 12, 8),
    cano(H([(.089, -.104, .046, .007, .007), (.101, -.126, .020, .008, .008), (.098, -.160, .012, .008, .008), (.085, -.192, .022, .007, .006)]), 12, 8)]) \
    + [G_((0, -.31, .044), (.017, .165, .019), (9, 0, 0)), G_((0, -.425, -.158), (.026, .048, .018)), G_((0, -.10, .098), (.030, .10, .022), (4, 0, 0))]


# ---------------------------------------------------------------- por dónde va del cuerpo, de la nuca a la punta de la cola: uno solo para que placas y escamas sigan de largo
EJE = np.concatenate([curva(CUELLO.pts, 60)[4:58][::-1], curva(TORSO.pts, 60)[::-1][16:], curva(COLA.pts, 60)[13:]])
EJE_D = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(EJE[:, :3], axis=0), axis=1))])
FIN = EJE_D[-1]
D_PECHO, D_COLA = (float(EJE_D[np.abs(EJE[:, 1] - y).argmin()]) for y in (-.45, .72))


def columna(P):
    """(cuánto va, a qué ángulo: 0 el lomo, 180 la panza) de cada punto respecto de la columna."""
    d, a = [], []
    t = C.unidad(np.gradient(EJE[:, :3], axis=0))
    u = C.unidad(np.cross(t, A((1., 0, 0))))
    u *= np.sign(u[:, 2:] + 1e-9)
    for i in range(0, len(P), 20000):
        p = P[i:i + 20000]
        k = ((p[:, None] - EJE[None, :, :3]) ** 2).sum(-1).argmin(1)
        v = p - EJE[k, :3]
        d.append(EJE_D[k] + (v * t[k]).sum(1))
        a.append(np.degrees(np.arctan2(np.abs(v[:, 0]) / EJE[k, 3], (v * u[k]).sum(1) / EJE[k, 4])))
    return np.concatenate(d), np.concatenate(a)


class Dragon(C.Escultura):
    """Con 2048 de lado, un cuerpo son dos millones de texeles: por tandas, y sólo lo que la pintura usa."""

    @staticmethod
    def _puntos(cadenas, P, N, filo, uv=None):
        base = C.Escultura._puntos
        if not cadenas or len(P) < 60000:
            q = base(cadenas, P, N, filo, uv)
        else:
            q = types.SimpleNamespace(P=P, N=N, uv=uv, t=np.empty(len(P)), a=np.empty(len(P)), cual=np.empty(len(P), int), W=None)
            for i in range(0, len(P), 50000):
                b = base(cadenas, P[i:i + 50000], None, filo)
                q.t[i:i + 50000], q.a[i:i + 50000], q.cual[i:i + 50000] = b.t, b.a, b.cual
        if cadenas:
            T = np.stack([c.t for c in cadenas])
            haci = A([-1 if c.nombre in ("torso", "cuello", "cara", "quijada") else 1 for c in cadenas])      # las escamas crecen para la cola y para la punta de las patas
            q.tan = T[q.cual, np.clip((q.t * 79).round().astype(int), 0, 79)] * haci[q.cual, None]
        return q


# ---------------------------------------------------------------- las escamas
def tamano(q, cara):
    """La distancia entre escamas en cada punto, en casilleros."""
    P = q.P
    if cara:
        p = de_cara(P)
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        r = mez(.0165, .0125, suave(-.18, -.40, y))
        r = mez(r, .0310, suave(.075, .020, x) * suave(.015, .050, z) * suave(-.47, -.42, y))                       # la frente y el caballete
        r = mez(r, .0210, suave(-.09, -.03, y) * suave(.05, .08, x))                         # el cachete
        d = np.linalg.norm(p - OJO_ * np.stack([np.sign(p[:, 0]), np.ones(len(p)), np.ones(len(p))], 1), axis=1)
        return mez(r, .0068, suave(.058, .034, d)) * CAB / 1.36
    d, ang = columna(P)
    tronco = mez(mez(.0265, .050, suave(.10, .75, d)), mez(.050, .016, suave(D_COLA - .25, FIN - .1, d)), suave(D_COLA - .3, D_COLA, d))
    r = tronco * mez(1.0, .56, suave(30, 92, ang))
    n = q.cual
    fino = np.isin(n, FINO)
    brazo, pierna, ala = (np.isin(n, [CUAL[f"{h}_i"], CUAL[f"{h}_d"]]) for h in ("brazo", "muslo", "ala"))
    r = np.where(brazo, mez(.031, .0165, suave(.05, .75, q.t)), r)
    r = np.where(pierna, mez(.034, .0165, suave(.10, .72, q.t)), r)
    r = np.where(ala, mez(.028, .0125, suave(.05, .75, q.t)), r)
    r = np.where(fino, mez(.0165, .0115, q.t), r)
    # entre las chicas, de a manchones, algunas más grandes: parejas parecían un empedrado
    r = r * np.where(fino, 1, .86 + .34 * suave(.05, .75, ruido(P, .075, 95, 2)))
    # los pliegues: la axila, la ingle, el codo y la rodilla de atrás
    for c, k in (((.16, -.16, .42), .10), ((.15, .20, .36), .10), ((.15, .58, .34), .09), ((.31, -.155, .20), .05), ((.31, .185, .16), .05), ((.20, -.05, .70), .08)):
        r *= 1 - .42 * np.exp(-(((np.abs(P[:, 0]) - c[0]) ** 2 + (P[:, 1] - c[1]) ** 2 + (P[:, 2] - c[2]) ** 2) / k ** 2))
    return r


class Escamas:
    """Dónde nace cada una: tan cerca de las otras como lo pide su zona."""

    def __init__(s, cadenas, V, t, filo, cara, sem=5):
        g = np.random.default_rng(sem)
        a = np.linalg.norm(np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]]), axis=1)
        n = 170000 if not C.BORRADOR else 70000
        i = np.searchsorted(np.cumsum(a) / a.sum(), g.random(n))
        u, v = np.sqrt(g.random(n)), g.random(n)
        P = V[t[i, 0]] * (1 - u)[:, None] + V[t[i, 1]] * (u * (1 - v))[:, None] + V[t[i, 2]] * (u * v)[:, None]
        q = Dragon._puntos(cadenas, P, None, filo)
        r = tamano(q, cara)
        paso = .02
        caja, van = {}, []
        Pl, rl = P.tolist(), r.tolist()
        for k in range(n):
            x, y, z = Pl[k]
            m = rl[k] * .80
            c = int(m / paso) + 1
            i, j, l = int(x // paso), int(y // paso), int(z // paso)
            choca = False
            for di in range(-c, c + 1):
                for dj in range(-c, c + 1):
                    for dl in range(-c, c + 1):
                        for o in caja.get((i + di, j + dj, l + dl), ()):
                            p = Pl[o]
                            if (p[0] - x) ** 2 + (p[1] - y) ** 2 + (p[2] - z) ** 2 < m * m:
                                choca = True
                                break
                        if choca: break
                    if choca: break
                if choca: break
            if not choca:
                caja.setdefault((i, j, l), []).append(k)
                van.append(k)
        s.P, s.r, s.tan = P[van], r[van], q.tan[van]
        s.arbol = KDTree(len(van))
        for k, p in enumerate(s.P):
            s.arbol.insert(p, k)
        s.arbol.balance()
        s.azar = g.random((len(van), 4))
        print(f"  escamas: {len(van)}", flush=True)

    def en(s, P, estira=1.62):
        """De cada punto: cuánto le falta al borde (0 a 1), por dónde va de la escama (-1 donde nace, 1 en la punta), a qué distancia de su medio de costado, de qué tamaño es y cuál."""
        n, K = len(P), 9
        I = np.zeros((n, K), np.int32)
        f = s.arbol.find_n
        for k, p in enumerate(P.tolist()):
            I[k] = [x[1] for x in f(p, K)]
        F1, F2, yo = np.full(n, 9.0), np.full(n, 9.0), np.zeros(n, np.int32)
        for k in range(K):
            i = I[:, k]
            v = P - s.P[i]
            l = (v * s.tan[i]).sum(1)
            c2 = np.maximum((v * v).sum(1) - l * l, 0)
            w = np.sqrt(c2 * (1 + .55 * np.clip(l / s.r[i], -.3, 1)) + (l / estira) ** 2) / s.r[i]                # afinada en la punta, como una teja
            m = w < F1
            F2 = np.where(m, F1, np.minimum(F2, w))
            yo = np.where(m, i, yo)
            F1 = np.where(m, w, F1)
        v = P - s.P[yo]
        l = (v * s.tan[yo]).sum(1) / s.r[yo]
        c = np.sqrt(np.maximum((v * v).sum(1) / s.r[yo] ** 2 - l * l, 0))
        return np.clip((F2 - F1) * 1.9, 0, 1), l, c, s.r[yo], yo


def relieve(esc, P, quilla=1.0):
    """El alto de la escama y sus números: una teja apenas abombada, más alta en la punta, con su nervio, sus anillos y sus rayitas."""
    borde, l, c, r, yo = esc.en(P)
    az = esc.azar[yo]
    lomo = 1 - (1 - np.clip(borde / .55, 0, 1)) ** 2.6
    sube = .46 + .50 * np.clip(l, -.85, .85)                                                       # nace debajo de la de atrás y la punta queda en el aire
    alto = r * .25 * lomo * sube
    alto += r * .055 * quilla * np.exp(-(c / .11) ** 2) * suave(-.55, .15, l) * suave(.0, .3, borde) * suave(.018, .034, r)
    alto += r * .012 * np.sin(borde * 21 + az[:, 0] * 6) * suave(.05, .2, borde) * suave(.95, .6, borde)
    alto += r * .10 * ((P - esc.P[yo]) / r[:, None] * (az[:, 1:4] - .5)).sum(1) * lomo                     # ninguna está puesta igual que la de al lado
    return borde, l, c, r, az, alto


# ---------------------------------------------------------------- lo esculpido que no sale de fundir
def talla(q):
    """Costillas, tendones, los pliegues del cuello y del cuero. La piel fina va en el relieve."""
    P, r = q.P, np.zeros(len(q.P))
    t = q.cual == CUAL["torso"]
    r += t * .0065 * np.sin(P[:, 1] * 62 + P[:, 2] * 16) * suave(-.22, -.08, P[:, 1]) * suave(.26, .12, P[:, 1]) * suave(.68, .58, P[:, 2]) * suave(.24, .36, P[:, 2])
    d, ang = columna(P)
    c = np.isin(q.cual, [CUAL["cuello"], CUAL["torso"]]) * suave(D_PECHO + .16, D_PECHO - .12, d)
    r -= c * .0060 * np.abs(np.sin(d * 27 + ang * .012)) ** 5 * suave(35, 80, ang) * suave(150, 120, ang)
    r += c * .010 * np.exp(-((ang - 62) / 16) ** 2)                                                        # el tendón del costado
    ala = np.isin(q.cual, [CUAL["ala_i"], CUAL["ala_d"]])
    r += ala * .006 * np.abs(np.cos(np.radians(q.a) * 1.5)) ** 4 * suave(0, .2, q.t)
    return r + .009 * ruido(P, .17, 3) * ~np.isin(q.cual, FINO) + .003 * ruido(P, .05, 4)


def talla_cara(q):
    p = de_cara(q.P)
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    r = -.040 * np.exp(-(((x - OJO_[0] - .012) / .026) ** 2 + ((y - OJO_[1]) / .027) ** 2 + ((z - OJO_[2]) / .018) ** 2))
    r -= .024 * np.exp(-(((x - .036 + (y + .455) * .3) / .008) ** 2 + ((y + .455) / .024) ** 2 + ((z - .013) / .007) ** 2))                   # las narinas
    arriba, abajo = (q.cual == 0) & (np.abs(q.a) > 128), (q.cual == 1) & (np.abs(q.a) < 52)
    r -= (arriba * suave(128, 160, np.abs(q.a)) + abajo * suave(52, 25, np.abs(q.a))) * .017 * suave(-.03, -.10, y) * suave(-.52, -.44, y)      # el hueco de la boca
    r -= .008 * np.exp(-((y + .27 + .5 * (z - .02)) / .022) ** 2) * suave(.035, .055, x)                                    # hundido delante del ojo
    r += .0045 * np.sin(y * 95) * np.exp(-((x - .012) / .022) ** 2) * suave(.02, .04, z) * suave(-.46, -.40, y) * suave(-.20, -.26, y)      # el caballete, a escalones
    r += .0035 * np.sin(y * 70 + z * 60) * suave(-.02, -.06, y) * (z < -.03) * suave(.03, .05, x) * suave(-.2, -.1, y)
    return (r + .0035 * ruido(p, .06, 3)) * 1.0


# ---------------------------------------------------------------- las pinturas
TIZNE, LOMO, FLANCO, ROSA, PANZA, ASTA = rgb(32, 27, 26), rgb(66, 50, 42), rgb(126, 96, 74), rgb(150, 100, 80), rgb(202, 168, 122), rgb(206, 184, 148)
ESC = {}


def _tinta(c, borde, l, r, az, P, claro=1.0):
    """Cada escama, su color: más clara y gastada donde asoma, sucia donde nace, y ninguna igual a otra."""
    c = c * (.82 + .36 * az[:, :1])
    c = mez(c, c * [1.12, .98, .78], suave(.55, 1, az[:, 1]) * .55)
    c = mez(c, c * [.86, .95, 1.08], suave(.45, 0, az[:, 2]) * .5)
    c = mez(c, c * .62, suave(-.05, -.75, l) * .55)
    c = mez(c, ASTA, np.clip(suave(.10, .75, l) * suave(.62, .12, borde) * suave(.04, .14, borde) * .42 * claro + suave(.2, .75, ruido(P, .055, 71, 2)) * suave(.3, .8, borde) * .16, 0, 1))
    c = c * (1 + .13 * ruido(P, .012, 41) + .08 * ruido(P, .005, 42))[:, None]
    return mez(rgb(40, 22, 19), c, .10 + .90 * suave(.0, mez(.05, .15, suave(-.3, .5, l)), borde))      # la sombra de la que está encima, sólo del lado de la punta


def cuero(q):
    P = q.P
    borde, l, cc, r, az, alto = relieve(ESC["cuerpo"], P)
    d, ang = columna(P)
    n = q.cual
    tronco = np.isin(n, [CUAL["torso"], CUAL["cuello"], CUAL["cola"]])
    cola = suave(D_COLA - .1, D_COLA + .25, d) * tronco
    fino = np.isin(n, FINO)
    lejos = np.where(tronco, 0, q.t) * np.isin(n, [CUAL[f"{h}_{s}"] for h in ("brazo", "muslo", "ala") for s in "id"]) + fino
    # el color grande: lomo oscuro con franjas que bajan, flancos tostados, rosado en lo que se dobla y claro abajo
    v = ruido(P, .34, 21, 3)
    alto_ = np.where(tronco, ang, 70 + 40 * suave(.0, .5, q.t))
    c = mez(LOMO, FLANCO, suave(20, 78, alto_ + 26 * v))
    c = mez(c, ROSA, suave(.05, .75, ruido(P, .26, 25, 3)) * .60 * suave(35, 80, alto_))
    franja = suave(.15, .75, np.sin(d * 21 + 2.2 * ruido(P, .22, 26, 2) + 1.2 * v)) * suave(118, 50, ang) * tronco
    c = mez(c, TIZNE, franja * .62)
    c = mez(c, LOMO * .9, np.clip(suave(.35, .95, lejos) * .75, 0, 1))                                       # patas y muñecas, ahumadas
    c = mez(c, TIZNE, suave(FIN - .55, FIN, d) * tronco * .7)
    c = _tinta(c, borde, l, r, az, P)
    # la panza: placas atravesadas que se enciman, como las de una serpiente
    ancho = mez(mez(.052, .092, suave(0, D_PECHO + .1, d)), .040, suave(D_COLA - .4, FIN - .2, d))
    tabla = np.linspace(-.3, FIN + .4, 900)
    w = mez(mez(.052, .092, suave(0, D_PECHO + .1, tabla)), .040, suave(D_COLA - .4, FIN - .2, tabla))
    fase = np.interp(d + .010 * ruido(P, .12, 33) - .020 * suave(180, 120, ang), tabla, np.concatenate([[0], np.cumsum((1 / w[1:] + 1 / w[:-1]) / 2 * np.diff(tabla))]))
    b, cual = fase % 1, np.floor(fase)
    suyo = ruido(np.stack([cual * 1.7, cual * 0, cual * 0], 1), 1.0, 55)
    # sólo donde manda el tronco: en el nacimiento de una pata se pierde
    panza = suave(118, 128, ang + 5 * ruido(P, .05, 34) + 6 * suyo) * tronco * suave(FIN - .25, FIN - .6, d)
    placa = suave(0, .10, b) * suave(1.0, .96, b)
    pz = ancho * (.13 * placa * (.45 + .55 * b) + .0022 * ruido(np.stack([P[:, 0] * 5, d * .8, P[:, 2] * 5], 1), .10, 35, 3) * placa) - .0035 * np.exp(-((ang - 180) / 3.2) ** 2)
    cp = mez(PANZA, rgb(150, 104, 74), suave(.45, .02, b) * .75) * (.90 + .20 * suyo)[:, None]
    cp = mez(cp, rgb(116, 74, 54), suave(.1, .8, ruido(P, .16, 36, 3)) * .45 + .35 * suave(140, 122, ang))
    cp = mez(cp, ASTA * 1.05, suave(.72, .95, b) * .55) * (1 + .13 * ruido(np.stack([P[:, 0] * 4, d * .7, P[:, 2] * 4], 1), .10, 37, 3) + .05 * ruido(P, .011, 38))[:, None]
    cp = mez(rgb(50, 22, 16), cp, .08 + .92 * placa)
    c, alto = mez(c, cp, panza), mez(alto, pz, panza)
    alto = alto + .0009 * ruido(P, .009, 5) + .0005 * ruido(P, .004, 6)
    rug = mez(.62 - .20 * suave(.1, .7, borde) + .10 * az[:, 3], .46 + .10 * ruido(P, .02, 39), panza)
    rug = mez(.90, rug, suave(.02, .18, mez(borde, placa, panza)))
    # por debajo del cuello y del pecho, entre placa y placa, se le ve el fuego subir
    brasa = panza * (1 - suave(.0, .16, b) * suave(1.0, .93, b)) * suave(D_PECHO + .42, D_PECHO + .1, d) + .55 * panza * suave(D_PECHO + .30, D_PECHO - .1, d) * suave(150, 180, ang) * suave(.1, .9, ruido(P, .05, 81, 2) + .4)
    lomo = suave(17, 9, ang) * tronco * suave(FIN - .1, FIN - .5, d) * .85
    return Piel(c, alto, rug=np.clip(rug, .2, .95), reino=lomo * suave(.05, .25, borde), brilla=.49 * np.clip(brasa, 0, 1), pasa=0)


def rostro(q):
    P = q.P
    p = de_cara(P)
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    borde, l, cc, r, az, alto = relieve(ESC["cabeza"], P, 1.6)
    alto = alto * 1.35
    v = ruido(P, .16, 21, 3)
    c = mez(FLANCO * 1.02, ROSA, suave(-.2, .6, v) * .7)
    c = mez(c, LOMO, suave(.030, .085, z + .02 * v) * .80 * suave(-.40, -.20, y) + .55 * suave(-.02, .05, y))
    c = mez(c, PANZA * .95, (q.cual == 1) * suave(120, 160, np.abs(q.a)) * .85)
    d = np.linalg.norm(p - OJO_ * np.stack([np.sign(p[:, 0]), np.ones(len(p)), np.ones(len(p))], 1), axis=1)
    c = mez(c, TIZNE, np.clip(suave(.060, .026, d) * .92, 0, 1))
    c = mez(c, TIZNE, suave(.0, .05, .045 - np.abs(z + .02 - (y + .15) * -.25) - .3 * np.abs(y + .22)) * .5)      # del ojo para adelante, una mancha
    c = mez(c, TIZNE, np.clip(suave(-.37, -.56, y + .05 * v) * .58, 0, 1))                                      # el hocico, tiznado de tanto fuego
    c = _tinta(c, borde, l, r, az, P, 1.15)
    # los labios: lisos y de cuerno
    s = np.interp(-y, [.06, .14, .25, .36, .45, .515], [-.033, -.041, -.043, -.054, -.065, -.085])
    i = np.interp(-y, [.06, .14, .25, .36, .452], [-.064, -.076, -.096, -.111, -.118])
    labio = np.clip(np.exp(-((z - s + .004) / .0085) ** 2) * (q.cual == 0) + np.exp(-((z - i - .002) / .0075) ** 2) * (q.cual == 1), 0, 1) * suave(.02, -.06, y + .06) * (x > .012)
    c = mez(c, mez(rgb(120, 84, 66), rgb(70, 48, 42), suave(-.1, .6, ruido(P, .03, 51))) * (1 + .15 * np.sin(y * 420))[:, None], labio * .85)
    alto = alto * (1 - .8 * labio) + labio * .0016 * np.sin(y * 420)
    a = np.abs(q.a)
    dentro = np.clip((q.cual == 0) * suave(132, 150, a) + (q.cual == 1) * suave(48, 30, a), 0, 1) * suave(-.045, -.075, y) * suave(-.525, -.50, y)
    carne = mez(rgb(142, 44, 38), rgb(62, 14, 14), np.clip(suave(-.30, -.08, y) + .3 * ruido(P, .03, 52), 0, 1))
    carne = mez(carne, rgb(196, 110, 96), .35 * suave(.3, .9, ruido(P, .012, 53)))
    c = mez(c, carne, dentro)
    alto = mez(alto, .0035 * np.sin(y * 130) * suave(.045, .02, x), dentro)
    nariz = np.exp(-(((x - .036 + (y + .455) * .3) / .010) ** 2 + ((y + .455) / .025) ** 2 + ((z - .014) / .009) ** 2))
    c = mez(c, rgb(24, 12, 10), np.clip(nariz * 1.5, 0, 1))
    alto = alto + .0006 * ruido(P, .006, 5)
    rug = mez(.60 - .22 * suave(.1, .7, borde) + .08 * az[:, 3], .88, suave(.15, .02, borde))
    rug = mez(mez(rug, .34, labio), .22, dentro)
    brasa = np.clip(dentro * (.45 + .55 * suave(-.34, -.10, y)) + .8 * np.clip(nariz * 1.6 - .5, 0, 1), 0, 1)
    return Piel(c, alto, rug=np.clip(rug, .15, .95), brilla=.49 * brasa, pasa=.0)


def ojo(q):
    """Brasa con la pupila de una sola raya, el iris en fibras y el borde casi negro."""
    s = np.sign(q.P[:, 0])
    u = C.unidad(q.P - A([OJO * [k or 1, 1, 1] for k in s]))
    fuera = C.unidad(V3(.86, -.50, .10))
    m = u * np.stack([s, np.ones(len(s)), np.ones(len(s))], 1)
    eje1 = C.unidad(np.cross((0, 0, 1.), fuera))
    a, b = m @ eje1, m @ np.cross(fuera, eje1)
    r, g = np.hypot(a, b), np.arctan2(b, a)
    fibra = ruido(np.stack([np.cos(g) * 9, np.sin(g) * 9, r * 2.5], 1), 1.0, 61, 2)
    c = mez(rgb(255, 214, 84), rgb(226, 84, 10), suave(.10, .62, r + .10 * fibra))
    c = mez(c, rgb(70, 12, 4), suave(.60, .86, r)) * (1 + .25 * fibra)[:, None]
    pupila = suave(.15, .08, np.abs(a) / (.30 + .9 * np.sqrt(np.clip(1 - (b / .74) ** 2, 0, 1))))
    c = mez(c, rgb(8, 3, 2), pupila)
    return Piel(np.clip(c, 0, 1), rug=.07, brilla=(.5 + .5 * suave(.80, .30, r)) * (1 - pupila) * (r < .9))


# ---------------------------------------------------------------- las piezas sueltas: cuernos, púas, placas, uñas y dientes, de a muchas en un solo pedazo de mapa
class Monton:
    """Todas las de una clase, con la UV de cada una a lo largo de su forma. A la pintura le llega q.u (0 raíz, 1 punta), q.v (alrededor) y q.k, cuál es."""

    def __init__(s):
        s.V, s.T, s.W, s.uv, s.isla, s.prop, s.n = [], [], [], [], [], [], 0

    def pone(s, V, t, uv, pesos, largo, ancho):
        k = len(s.prop)
        s.V.append(V), s.T.append(t + s.n), s.isla.append(np.full(len(t), k))
        s.W.append((len(V), pesos))
        s.uv.append(uv * [largo / ancho, 1] + [k * 100 + 1, 0])
        s.prop.append(largo / ancho)
        s.n += len(V)

    def asta(s, pts, pesos, n=9, l=8, los_dos=True, arriba=(0, 0, 1), cuadrado=2.0, forma=None):
        largo = float(np.linalg.norm(np.diff(A(pts, float)[:, :3], axis=0), axis=1).sum())
        ancho = max(2.6 * max(max(p[3], p[4]) for p in pts), 1e-3)
        for sx in ((1, -1) if los_dos else (1,)):
            V, t = cano(pts, n, l, arriba, cuadrado, forma)
            V, t = V * [sx, 1, 1], t if sx > 0 else t[:, ::-1]
            s.pone(V, t, C._esquinas(C.lateral(n, l), t), {(h[:-2] + "_d" if sx < 0 and h.endswith("_i") else h): k for h, k in pesos.items()}, largo, ancho * 2)

    def va(s, e, nombre, pintar, **mas):
        n = s.n
        W = {}
        i = 0
        for m, pesos in s.W:
            for h, w in pesos.items():
                W.setdefault(h, np.zeros(n))[i:i + m] = w
            i += m
        prop = A(s.prop)

        def con(q):
            k = np.clip(np.floor(q.uv[:, 0] / 100).astype(int), 0, len(prop) - 1)
            q.k, q.u, q.v = k, np.clip((q.uv[:, 0] - k * 100 - 1) / prop[k], 0, 1), q.uv[:, 1]
            return pintar(q)
        e.parte(nombre, np.concatenate(s.V), np.concatenate(s.T), W, con, uv=np.concatenate(s.uv), **mas)
        e.partes[-1].islas = np.concatenate(s.isla)


def asta(raiz=(58, 44, 38), punta=(208, 186, 150), reino=0.0, anillos=16, brillo=.34):
    """Cuerno: anillos de crecer abajo, estrías a lo largo, astillado y sucio donde nace y pulido en la punta. Con reino, teñido, y pelado donde roza."""
    def f(q):
        t, g = q.u, q.v * 2 * math.pi
        sem = q.k * 3.71
        veta = ruido(np.stack([t * 3 + sem, np.cos(g) * 5, np.sin(g) * 5], 1), 1.0, 6, 3)
        fina = ruido(np.stack([t * 5 + sem, np.cos(g) * 17, np.sin(g) * 17], 1), 1.0, 7, 2)
        fa = (t + .012 * veta) * anillos
        an = np.abs((fa % 1) - .5) * 2
        an = an ** 2 * suave(.80, .25, t)
        c = mez(rgb(*raiz), rgb(*punta), suave(.10, .95, t + .16 * veta))
        c = c * (1 + .26 * fina + .16 * veta - .30 * (1 - an) * suave(.75, .2, t))[:, None]
        roto = np.clip(suave(.38, .80, ruido(np.stack([t * 4 + sem, np.cos(g) * 7, np.sin(g) * 7], 1), 1.0, 8, 3) + .30 * t) + suave(.55, .9, fina) * .16, 0, 1)
        tine = 0
        if reino:
            c = np.clip(c * 1.05, 0, 1)
            tine = reino * (1 - .80 * roto) * suave(1.0, .86, t)
            c = mez(c * (.62 + .50 * suave(0, .8, t) + .16 * an * suave(.8, .2, t))[:, None], ASTA * (.62 + .3 * fina)[:, None], roto * .7)
        c = mez(c, rgb(38, 26, 22), suave(.10, .0, t) * .8)
        return Piel(np.clip(c, 0, 1), .0042 * an + .0022 * fina - .0012 * roto, rug=np.clip(brillo + .16 * (1 - t) + .14 * fina + .16 * roto, .12, .9), reino=tine)
    return f


def placa(q):
    """La del lomo: un escudo con su nervio, anillos que siguen el borde, y el color del reino gastado hasta el hueso en los filos."""
    u, v = q.u, q.v * 2 - 1
    filo = np.maximum(np.abs(v), suave(.55, 1.0, u) * u)
    fa = (filo + .05 * ruido(q.P, .05, 91)) * 5.5
    an = np.abs(fa % 1 - .5) * 2
    raya = ruido(np.stack([u * 2.5 + q.k, v * 11, q.k * 1.0], 1), 1.0, 92, 3)
    ner = np.exp(-(v / .13) ** 2)
    c = mez(rgb(116, 96, 82), rgb(188, 168, 140), np.clip(.35 + .4 * raya + .35 * an * .6, 0, 1)) * (.55 + .50 * suave(0, .8, u))[:, None]
    roto = np.clip(suave(.86, .99, filo + .10 * raya) + suave(.42, .75, ruido(q.P, .034, 93, 3)) * .8 + .35 * ner * suave(.1, .6, raya), 0, 1)
    c = mez(c, ASTA * (.80 + .22 * raya)[:, None], roto * .85)
    c = mez(c, rgb(30, 22, 20), suave(.16, .0, u) * .8)
    return Piel(np.clip(c, 0, 1), .0040 * ner + .0022 * an + .0018 * raya - .0014 * roto, rug=np.clip(.44 + .14 * raya + .18 * roto, .15, .9), reino=.93 * (1 - .88 * roto))


def diente(q):
    c = mez(rgb(120, 82, 48), rgb(238, 226, 196), suave(.05, .55, q.u + .1 * ruido(q.P, .02, 3)))
    return Piel(c * (1 + .08 * np.sin(q.v * 60))[:, None], .0006 * np.sin(q.v * 60), rug=.24)


def lengua(q):
    c = mez(rgb(92, 20, 20), rgb(170, 58, 50), suave(0, .6, q.u)) * (1 + .15 * ruido(q.P, .008, 3))[:, None]
    return Piel(c, .0016 * ruido(q.P, .008, 3) - .003 * np.exp(-((q.v % 1 - .5) / .04) ** 2) * 0, rug=.24, brilla=.40 * suave(.7, 0, q.u))


def nudillo(q):
    f, i = celdas(q.P, .017, 6)
    c = mez(rgb(112, 80, 62), rgb(66, 47, 40), np.clip(i * .7 + .4 * q.u, 0, 1)) * (.45 + .55 * suave(0, .3, f))[:, None]
    c = mez(c, ASTA, .30 * suave(.6, 1, f))
    return Piel(c * (1 + .1 * ruido(q.P, .006, 9))[:, None], .0026 * suave(0, .6, f), rug=.62 - .16 * f)


# ---------------------------------------------------------------- las alas
def venas(largo, ancho, sem, de=((0, 1), (1, -1)), n=11):
    """El dibujo de las venas de una tela, en una imagen (u para abajo, v para el costado): salen de cada hueso, se abren en horqueta y se afinan hacia el borde."""
    g = np.random.default_rng(sem)
    alto, an = 640, max(int(640 * ancho / largo), 96)
    im = np.zeros((alto, an))
    pasos = [(A((u + g.uniform(-.02, .02), v0)), A((g.uniform(.7, 1.1), s * g.uniform(.45, .9))), g.uniform(.0060, .0095), 0) for v0, s in de for u in np.linspace(.04, .86, n)]
    while pasos:
        p, d, w, nivel = pasos.pop()
        p = p * [largo, ancho]
        d = C.unidad(d)
        va = g.uniform(.25, .55) * largo * (.62 ** nivel)
        while va > 0 and w > .0012:
            giro = g.normal(0, .10) + (.03 if d[1] > 0 else -.03) * -1
            d = A((d[0] * math.cos(giro) - d[1] * math.sin(giro), d[0] * math.sin(giro) + d[1] * math.cos(giro)))
            p = p + d * .006
            if not (0 <= p[0] < largo and 0 <= p[1] < ancho):
                break
            y, x, k = p[0] / largo * alto, p[1] / ancho * an, w / largo * alto
            i0, i1, j0, j1 = max(int(y - k * 2), 0), int(y + k * 2) + 2, max(int(x - k * 2), 0), int(x + k * 2) + 2
            Y, X = np.ogrid[i0:min(i1, alto), j0:min(j1, an)]
            im[i0:i1, j0:j1] = np.maximum(im[i0:i1, j0:j1], suave(1.25, .25, np.hypot(Y - y, X - x) / k) * min(1, .35 + w / .008))
            w *= .994
            va -= .006
            if nivel < 3 and g.random() < .055:
                a = g.choice((-1, 1)) * g.uniform(.45, .9)
                pasos.append((p / [largo, ancho], A((d[0] * math.cos(a) - d[1] * math.sin(a), d[0] * math.sin(a) + d[1] * math.cos(a))), w * .66, nivel + 1))
    return im


def leer(im, u, v):
    y, x = np.clip(u, 0, 1) * (im.shape[0] - 1.001), np.clip(v, 0, 1) * (im.shape[1] - 1.001)
    i, j = y.astype(int), x.astype(int)
    f, g = y - i, x - j
    return (im[i, j] * (1 - g) + im[i, j + 1] * g) * (1 - f) + (im[i + 1, j] * (1 - g) + im[i + 1, j + 1] * g) * f


def membrana(raya, dibujo, sem, borde=True, tajos=5):
    """La tela del ala. raya(u, v) = a qué distancia queda el hueso más cercano. Fina en el medio, comida y rasgada en el filo."""
    g = np.random.default_rng(100 + sem)
    cortes = [(g.uniform(.08, .92), g.uniform(.03, .15) if k else .19, g.uniform(.008, .020)) for k in range(tajos)]
    hoyos = [(g.uniform(.62, .88), g.uniform(.25, .75), g.uniform(.006, .013)) for _ in range(1 if sem in (0, 2) else 2 if sem == 3 else 0)] if borde else []

    def f(q):
        u, v = q.uv[:, 0], q.uv[:, 1]
        P = q.P
        ven = leer(dibujo, u, v)
        cerca = suave(.17, .0, raya(u, v))
        man = ruido(P, .26, 15 + sem, 3)
        fr = lambda a, b, s, o=2: ruido(np.stack([u * a, v * b, v * 0 + s + sem * 5], 1), 1.0, 14, o)
        pliegue = fr(1.2, 13, 9)                                    # arrugas que corren con los dedos
        arruga = fr(9, 5, 3, 3)
        f1, id1 = celdas(np.stack([u * 1.0, v * .55, v * 0 + sem], 1), .016, 12)
        c = mez(rgb(164, 112, 64), rgb(96, 62, 44), suave(-.50, .50, man + .7 * pliegue))
        c = mez(c, rgb(110, 40, 28), suave(.50, .0, u) * .55 + .30 * suave(.1, .8, ruido(P, .15, 25 + sem, 2)))
        c = mez(c, rgb(62, 46, 38), np.clip(cerca * .92, 0, 1))
        filo = suave(.80, 1.0, u) * borde
        c = mez(c, rgb(66, 44, 36), filo * .75)
        c = mez(c, rgb(70, 22, 18), np.clip(ven * 1.25, 0, 1) * .88)
        c = mez(c, rgb(196, 150, 98), suave(.45, .8, ruido(P, .06, 17 + sem, 3)) * .22)      # cicatrices claras
        c = c * (.90 + .20 * suave(0, .4, f1) + .10 * pliegue + .10 * arruga + .07 * ruido(P, .008, 16))[:, None]
        rec = np.ones(len(u))
        if borde:
            fl = 1 - .012 - .020 * (.5 + .5 * fr(0, 9, 31)) - .012 * (.5 + .5 * fr(0, 41, 32))
            for v0, hondo, an in cortes:
                w = an * (.6 + .8 * suave(1 - hondo, 1, u)) * suave(1 - hondo * 1.05, 1 - hondo * .4, u)
                tuerce = .012 * np.sin(u * 60 + v0 * 40)
                c = mez(c, rgb(58, 34, 28), suave(w + .030, w + .004, np.abs(v - v0 - tuerce)) * suave(1 - hondo * 1.15, 1 - hondo * .9, u) * .7)
                fl = np.where(np.abs(v - v0 - tuerce) < w, np.minimum(fl, 1 - hondo), fl)
                rec = np.minimum(rec, np.where(u > 1 - hondo * 1.1, .5 + (np.abs(v - v0 - tuerce) - w) * 60, 1))
            rec = np.minimum(rec, np.where(rec < 1, np.maximum(rec, .5 + (fl - u) * 60 * 0 + rec * 0), 1))
            liso = 1 - .012 - .020 * (.5 + .5 * fr(0, 9, 31)) - .012 * (.5 + .5 * fr(0, 41, 32))
            rec = np.minimum(rec, .5 + (liso - u) * 60)
            for u0, v0, r0 in hoyos:
                d = np.hypot((u - u0) * 1.0, (v - v0) * .55) + .006 * ruido(np.stack([u * 60, v * 34, v * 0], 1), 1.0, 77)
                rec = np.minimum(rec, .5 + (d - r0) * 60)
                c = mez(c, rgb(58, 34, 28), suave(r0 + .022, r0, d) * .8)
        pasa = np.clip(.92 - .62 * cerca - .55 * np.clip(ven, 0, 1) - .45 * filo - .12 * suave(0, .5, pliegue), .04, 1)
        alto = .0042 * pliegue * suave(0, .25, u) + .0050 * np.clip(ven, 0, 1) + .0016 * arruga + .0011 * suave(0, .4, f1) + .004 * cerca
        return Piel(np.clip(c, 0, 1), alto, rug=np.clip(.58 + .10 * arruga - .10 * np.clip(ven, 0, 1), .3, .9), pasa=pasa, recorte=np.clip(rec, 0, 1))
    return f


def alas(e, dedo):
    ejes = [curva([W, *d], 40) for d in DEDOS]
    por = lambda c, x: A([np.interp(np.clip(x, 0, 1) * 39, np.arange(40), c[:, k]) for k in range(3)]).T
    brazo = curva([W, W * .5 + E_ * .5 + A((0, -.03, .02)), E_, A((.40, -.02, .78)), S], 40)
    hojas = [("tela1", .333, .105), ("tela2", .333, .105), ("tela3", .333, .105), ("tela4", .38, .175), ("tela5", .20, .06)]
    anchos = [(1.05, .62), (1.05, .62), (1.05, .60), (.95, 1.0), (.25, 1.0)]

    def poner(k, P, n, m, pesos, raya, cuantas=11):
        V, t, uv = grilla(P.reshape(n, m, 3))
        dib = venas(*anchos[k], 40 + k, n=cuantas)
        for l, sx in (("i", 1), ("d", -1)):
            e.parte(f"tela{k + 1}", V * [sx, 1, 1], t if sx < 0 else t[:, ::-1], {f"{h}_{l}" if h not in ("pecho", "cadera") else h: w for h, w in pesos.items()}, membrana(raya, dib, k, k < 4, 5 if k < 3 else 8),
                    uv=uv * .985 + .0075, hoja=hojas[k], sombra=False, cuida=1.1)

    def malla(n, m):
        U, X = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, m), indexing="ij")
        return U.ravel(), X.ravel()
    n, m = 16, 15
    u, v = malla(n, m)
    seg = suave(.34, .66, u)
    for k in range(3):                                      # entre dedo y dedo: el borde de atrás, comido en arco, y la tela con pliegues que salen de la muñeca
        uu = u * (1 - .30 * np.sin(math.pi * v) ** .75)
        P = por(ejes[k], uu) * (1 - v)[:, None] + por(ejes[k + 1], uu) * v[:, None]
        P[:, 2] += (.075 * np.sin(math.pi * v) * np.sin(math.pi * np.minimum(u, .8)) - .012 * np.sin(math.pi * v)
                    + .012 * np.sin(v * math.pi * 6 + k) * np.sin(math.pi * v) * suave(.1, .8, u) + .010 * np.sin(v * math.pi * 11 + 2 * k) * np.sin(math.pi * v) * suave(.5, 1, u))
        poner(k, P, n, m, {f"dedo{k + 1}": (1 - v) * (1 - seg), f"punta{k + 1}": (1 - v) * seg, f"dedo{k + 2}": v * (1 - seg), f"punta{k + 2}": v * seg}, lambda a, b: np.minimum(b, 1 - b))
    n, m = 15, 21                                           # del último dedo al costado del cuerpo, colgada del brazo
    u, v = malla(n, m)
    seg = suave(.34, .66, u)
    pun = por(ejes[3], u)
    recta = W * (1 - u)[:, None] + A(DEDOS[3][1]) * u[:, None]
    arr, aba = por(brazo, v), A(DEDOS[3][1]) * (1 - v)[:, None] + CADERA * v[:, None]
    aba = aba + (arr - aba) * (.32 * np.sin(math.pi * v) ** .75)[:, None]
    P = arr * (1 - u)[:, None] + aba * u[:, None] + (pun - recta) * ((1 - v) ** 2)[:, None]
    P[:, 2] += .085 * np.sin(math.pi * v) * np.sin(math.pi * u * .8) + .014 * np.sin(v * math.pi * 7) * np.sin(math.pi * v) * suave(.1, .8, u) + .010 * np.sin(v * math.pi * 15) * np.sin(math.pi * v) * suave(.5, 1, u)
    kv = (1 - v) ** 1.3
    del_dedo = kv * mez(1.0, .25 + .75 * u, suave(0, .30, v))         # en el filo, lo mismo que la tela de al lado
    arm = lambda a, b: suave(a, b, v)
    ante, ala, pecho = arm(0, .10) * (1 - arm(.42, .60)), arm(.42, .60) * (1 - arm(.90, 1)), arm(.90, 1)
    cad = u * v ** 2
    resto = np.clip(1 - del_dedo - cad, 0, 1)
    poner(3, P, n, m, {"dedo4": del_dedo * (1 - seg), "punta4": del_dedo * seg, "ante": resto * ante, "ala": resto * ala, "pecho": resto * pecho, "cadera": cad,
                       "mano": resto * (1 - ante - ala - pecho)}, lambda a, b: np.minimum(np.minimum(b * 1.2, 1.2 - b), a * .9), 8)
    n, m = 7, 15                                            # la de adelante, del hombro a la muñeca
    u, v = malla(n, m)
    filo = (S + A((0, .01, 0))) * v[:, None] + W * (1 - v)[:, None]
    P = por(brazo, v) * (1 - u)[:, None] + (filo + A((0, .10, .02)) * np.sin(math.pi * v)[:, None]) * u[:, None]
    r = lambda w: w.reshape(n, m)[::-1].ravel()
    poner(4, P.reshape(n, m, 3)[::-1], n, m, {k: r(w) for k, w in {"ante": 1 - suave(.35, .65, v), "ala": suave(.35, .65, v) * (1 - suave(.92, 1, v)), "pecho": suave(.92, 1, v)}.items()}, lambda a, b: 1 - a, 3)
    # los dedos, con sus nudillos, y las uñas de la muñeca
    for k, c in enumerate(DEDOS):
        q = curva([W, *c], 13)
        rad = np.interp(np.linspace(0, 1, 13), [0, .10, .25, .44, .50, .56, .74, .78, .82, 1], [.033, .024, .019, .017, .0245, .016, .012, .0165, .011, .003])
        nn, l = 21, 7
        V, t = cano([(*p, x * .85, x * 1.1) for p, x in zip(q, rad)], nn, l)
        w = C.lateral(nn, l)[:, 0]
        s2 = suave(.38, .62, w)
        for ld, sx in (("i", 1), ("d", -1)):
            tt = t if sx > 0 else t[:, ::-1]
            dedo.pone(V * [sx, 1, 1], tt, C._esquinas(C.lateral(nn, l), tt), {f"dedo{k + 1}_{ld}": 1 - s2, f"punta{k + 1}_{ld}": s2}, 1.3, .11)


# ---------------------------------------------------------------- armarlo
BOCA, GARGANTA, NARIZ = (en_cara(p) for p in ((0, -.44, -.095), (0, -.10, -.045), (.037, -.482, .016)))


def armar():
    e = Dragon("dragon", 5)
    e.cuerpo("cuerpo", CADENAS, MUSCULOS, grano=.0072, alisa=9, tris=12200, pintar=cuero, talla=talla, denso=1.0, cuida=lambda q: 1 + 1.5 * suave(-.55, -.80, q.P[:, 1]))
    e.cuerpo("cabeza", CARAS, RASGOS, grano=.0048, alisa=3, tris=5400, pintar=rostro, talla=talla_cara, denso=1.75, cuida=lambda q: 3 + 5 * suave(.12, .05, np.linalg.norm(np.abs(q.P * [1, 0, 0]) + q.P * [0, 1, 1] - OJO, axis=1)))
    for p, cara in ((e.partes[0], False), (e.partes[1], True)):
        ESC[p.nombre] = None if os.environ.get("MIRAR") else Escamas(p.cadenas, *p.grande, p.filo, cara)
    piel = e.partes[0].grande
    bvh = C.BVHTree.FromPolygons(piel[0].tolist(), piel[1].tolist())
    cuerno, hueso, chicos, puas, escudos, osteo, unas, dientes, dedo = (Monton() for _ in range(9))
    cab = {"cabeza": 1}
    # los dos cuernos del reino y la corona de los de hueso: detrás de la mandíbula, sobre el ojo, en el hocico y en el mentón
    cuerno.asta(H([(.046, .030, .070, .032, .034), (.066, .100, .125, .030, .033), (.090, .215, .172, .024, .027), (.112, .345, .192, .016, .018), (.124, .450, .222, .009, .009), (.126, .510, .252, .001, .001)]), cab, 20, 12)
    cuerno.asta(H([(.086, .030, .050, .021, .023), (.115, .100, .070, .017, .018), (.145, .200, .084, .010, .011), (.158, .270, .108, .001, .001)]), cab, 12, 9)
    for x, y, z, l, s in ((.100, .012, .000, .185, .019), (.100, -.004, -.050, .125, .015), (.086, -.035, -.092, .085, .012)):
        hueso.asta(H([(x, y, z, s, s), (x + l * .28, y + l * .38, z - .004, s * .85, s * .85), (x + l * .42, y + l * .78, z + .004, s * .5, s * .5), (x + l * .44, y + l * 1.08, z + .022, .001, .001)]), cab, 9, 8)
    hueso.asta(H([(.084, -.165, .080, .012, .013), (.096, -.115, .110, .011, .012), (.106, -.045, .130, .007, .008), (.111, .015, .134, .001, .001)]), cab, 8, 7)
    hueso.asta(H([(.090, -.085, .092, .010, .011), (.108, -.035, .110, .008, .009), (.120, .020, .114, .001, .001)]), cab, 7, 7)
    chicos.asta(H([(0, -.405, .022, .012, .022), (0, -.392, .062, .008, .015), (0, -.360, .088, .001, .001)]), cab, 6, 6, los_dos=False)
    chicos.asta(H([(0, -.330, .038, .010, .018), (0, -.316, .064, .006, .011), (0, -.290, .082, .001, .001)]), cab, 6, 6, los_dos=False)
    for y, l in ((-.43, .044), (-.30, .024), (-.13, .034)):
        zq = float(np.interp(-y, [.10, .24, .36, .455], [-.128, -.146, -.158, -.156]))
        xq = float(np.interp(-y, [.10, .24, .36, .455], [.052, .040, .030, .018]))
        chicos.asta(H([(xq, y, zq + .006, .010, .010), (xq * 1.12, y + l * .35, zq - l * .55, .007, .007), (xq * 1.1, y + l * .95, zq - l * .85, .001, .001)]), {"mandibula": 1} if y < -.12 else {"mandibula": .7, "cabeza": .3}, 6, 6)
    # los dientes: cuatro colmillos, y entre ellos los chicos, desparejos
    g = np.random.default_rng(3)
    arr = [(-.500, .052, 1), (-.462, .034, 0), (-.425, .070, 1), (-.385, .030, 0), (-.350, .036, 0), (-.313, .044, 0), (-.278, .030, 0), (-.243, .036, 0), (-.210, .026, 0), (-.180, .028, 0), (-.150, .020, 0)]
    aba = [(-.462, .058, 1), (-.425, .030, 0), (-.392, .040, 0), (-.356, .030, 0), (-.320, .036, 0), (-.285, .028, 0), (-.250, .032, 0), (-.215, .024, 0), (-.182, .024, 0)]
    for sx in (1, -1):
        for fila, h, d in ((arr, "cabeza", -1), (aba, "mandibula", 1)):
            for y, l, grande in fila:
                if h == "cabeza":
                    x, z = np.interp(-y, [.14, .25, .36, .45, .515], [.076, .060, .048, .037, .016]), np.interp(-y, [.14, .25, .36, .45, .515], [-.044, -.046, -.057, -.068, -.086])
                else:
                    x, z = np.interp(-y, [.14, .25, .36, .47], [.069, .051, .038, .015]), np.interp(-y, [.14, .25, .36, .452], [-.072, -.092, -.107, -.113])
                l, r = l * g.uniform(.85, 1.15), .0062 + .0036 * grande
                sale = 1.05 if grande else 1.0
                dientes.asta(H([(x * sx * .97, y, z - d * .010, r, r * 1.15), (x * sx * sale, y - .004, z + d * l * .45, r * .82, r * .95), (x * sx * (sale - .02), y + .012 * (1 + grande), z + d * l, .0006, .0006)]),
                                                       {h: 1}, 5, 5, los_dos=False, arriba=(0, 1, 0))
    V, t = cano(H([(0, -.03, -.088, .034, .016), (0, -.14, -.090, .034, .013), (0, -.26, -.104, .025, .010), (0, -.36, -.112, .016, .008), (0, -.415, -.106, .003, .003)]), 14, 10, cuadrado=2.4)
    mon = Monton()
    mon.pone(V, t, C._esquinas(C.lateral(14, 10), t), {"mandibula": 1}, .5, .2)
    mon.va(e, "lengua", lengua, denso=.6, hasta=1)
    for sx in (1, -1):
        V, t = bola(OJO * [sx, 1, 1], A((.0225, .0270, .0235)) * CAB, n=8)
        e.parte("ojo", V, t, {"cabeza": 1}, ojo, denso=3.4, cuida=6)

    # el lomo: escudos encimados del color del reino, y a los costados dos hileras de huesitos; en la cola, púas de a dos
    en = lambda x: A([np.interp(x, EJE_D, EJE[:, k]) for k in range(5)])

    def marco(x):
        c, c2 = en(x), en(min(x + .02, FIN))
        ade = C.unidad(c2[:3] - c[:3])
        arr_ = C.unidad(np.cross(ade, (1, 0, 0)))
        return c, ade, arr_ if arr_[2] > 0 else -arr_

    def pesos(p):
        q = e._puntos([TORSO, CUELLO, COLA], p[None], None, 5.0)
        return {h: float(w[0]) for h, w in q.W.items() if w[0] > .02}

    def afuera(c, d):
        """Hasta dónde llega la piel para ese lado: con los músculos, más lejos que el caño."""
        p = bvh.ray_cast(C.Vector(c + d * .6), C.Vector(-d), .62)[0]
        return A(p) if p is not None else c + d * .1
    x, k = .045, 0
    while x < FIN - .06:
        c, ade, arr_ = marco(x)
        f = x / FIN
        cola = float(suave(D_COLA - .30, D_COLA + .05, x))
        base = afuera(c[:3], arr_)
        w = pesos(base)
        if cola < .5:
            an, largo, sube = .066 + .062 * math.sin(math.pi * min(x / (D_COLA * .98), 1)) ** .9, .135 + .04 * math.sin(math.pi * min(x / D_COLA, 1)), .040 + .034 * math.sin(math.pi * min(x / D_COLA, 1))
            nu, nv = 8, 9
            U, X = np.meshgrid(np.linspace(0, 1, nu), np.linspace(-1, 1, nv), indexing="ij")
            forma = np.where(U < .3, .80 + .20 * suave(0, .3, U), 1.0) * (1 - np.clip((U - .30) / .70, 0, 1) ** 1.9) ** .62
            xx = X * forma * an
            caida = .5 * xx ** 2 / max(c[3], .06)                                     # abraza el lomo
            alto = .012 + sube * (1 - np.abs(X) ** 1.3) ** 1.5 * (.35 + .65 * suave(0, .8, U)) + sube * .75 * U ** 1.7
            Pp = base + xx[..., None] * A((1., 0, 0)) + (U * largo - largo * .30)[..., None] * ade + (alto - caida - .010 - .02 * (1 - U) ** 4)[..., None] * arr_
            V, t, uv = grilla(Pp)
            bajo = Pp - arr_ * .016 - (X * .10 * an * forma)[..., None] * A((1., 0, 0)) - (.05 * largo * U)[..., None] * ade          # el canto, para que se le vea el grueso
            V2, t2, _ = grilla(bajo)
            nm = nu * nv
            idx = np.arange(nm).reshape(nu, nv)
            orla = np.concatenate([idx[:, 0], idx[-1, 1:], idx[::-1, -1][1:]])
            canto = np.concatenate([[(a, b, b + nm), (a, b + nm, a + nm)] for a, b in zip(orla[:-1], orla[1:])])
            VV, tt = np.concatenate([V, V2]), np.concatenate([t, canto])
            n0 = np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]]).sum(0)
            if n0 @ arr_ < 0:
                tt = tt[:, ::-1]
            us, inv = np.unique(tt, return_inverse=True)
            uu = np.concatenate([uv, uv * [1, .96] + [0, .02]])[us]
            escudos.pone(VV[us], inv.reshape(-1, 3), uu[inv.reshape(-1, 3)], w, largo, 2 * an)
            for ang, r in ((38, .024), (62, .018)):                                   # los huesitos de los costados
                if x < .12 or x > D_COLA - .05 or (k % 2 and ang == 62):
                    continue
                d = C.unidad(arr_ * math.cos(math.radians(ang)) + A((math.sin(math.radians(ang)), 0, 0)))
                p = afuera(c[:3], d)
                if p[0] > .30 or bvh.find_nearest(C.Vector(p))[3] > .01 or (abs(p[1] + .15) < .13 and ang > 40):
                    continue
                r *= 1.25 if ang == 38 else 1
                osteo.asta([(*(p - d * r * .5 - ade * r), r * 1.05, r * .7), (*(p + d * r * .55 + ade * r * .1), r * .82, r * .55), (*(p + d * r * 1.15 + ade * r * 1.8), .001, .001)], pesos(p), 5, 6, arriba=tuple(d))
            x += largo * .62
        else:
            q = float(suave(D_COLA, FIN, x))
            alto = (.225 - .125 * q) * (1.0 if k % 2 else .80)
            for sx in (1, -1):
                lado = A((sx, 0, 0))
                b2 = afuera(c[:3], C.unidad(arr_ + lado * .55))
                af = C.unidad(arr_ + lado * .42 + ade * .55)
                pts = [(*(b2 - af * .02 - ade * .01), .020 - .010 * q, .046 - .020 * q), (*(b2 + af * alto * .38), .015 - .007 * q, .034 - .014 * q), (*(b2 + af * alto * .75 + ade * alto * .12), .008 - .003 * q, .018 - .007 * q),
                       (*(b2 + af * alto + ade * alto * .32), .001, .001)]
                puas.asta(pts, w, 8, 7, los_dos=False, arriba=tuple(ade), cuadrado=1.7)
            x += .128 - .045 * q
        k += 1
    puas.asta([(0, 1.70, .335, .013, .013), (0, 1.80, .352, .020, .016), (0, 1.90, .380, .010, .009), (0, 1.99, .425, .001, .001)], {"cola_5": 1}, 9, 8, los_dos=False)
    for us, h in ((UNAS_G, "garra"), (UNAS_P, "pata")):
        for u in us:
            unas.asta(u, {f"{h}_i": 1}, 8, 7)
    unas.asta([(*W, .026, .026), (*(W + A((.03, -.070, .040))), .020, .021), (*(W + A((.035, -.145, .034))), .011, .012), (*(W + A((.03, -.195, -.012))), .001, .001)], {"mano_i": 1}, 10, 8)
    unas.asta([(*(W + A((.01, .01, .02))), .015, .015), (*(W + A((.05, .00, .070))), .011, .011), (*(W + A((.07, -.03, .110))), .001, .001)], {"mano_i": 1}, 8, 7)
    alas(e, dedo)
    cuerno.va(e, "cuerno", asta(reino=.92, raiz=(84, 70, 62)), denso=1.3, cuida=4)
    puas.va(e, "pua", asta(reino=.92, raiz=(96, 82, 74), anillos=9), denso=.85, cuida=2.2)
    escudos.va(e, "placa", placa, denso=.95, cuida=1.5)
    hueso.va(e, "hueso", asta(), denso=1.3, cuida=3)
    osteo.va(e, "huesito", asta(raiz=(70, 54, 46), punta=(176, 150, 118), anillos=5, brillo=.44), denso=.7, hasta=1, cuida=.8)
    chicos.va(e, "chico", asta(), denso=1.1, hasta=1, cuida=1.5)
    unas.va(e, "uña", asta(raiz=(44, 34, 30), punta=(222, 204, 170), anillos=7, brillo=.24), denso=.95, hasta=1, cuida=2)
    dientes.va(e, "diente", diente, denso=.9, hasta=1, cuida=1.2, sombra=False)      # sin la sombra de la boca: abierta, se veían negros
    dedo.va(e, "dedo", nudillo, denso=.55, cuida=1.5)
    return e


# ---------------------------------------------------------------- los movimientos
def los_dos(p):
    """Lo que hace la izquierda, también la derecha en espejo."""
    r = {}
    for h, v in p.items():
        r[h] = v
        if h.endswith("_i"):
            g, va = v if isinstance(v[0], tuple) else (v, None)
            g = (g[0], -g[1], -g[2])
            r[h[:-2] + "_d"] = (g, (-va[0], va[1], va[2])) if va else g
    return r


TAU = 2 * math.pi
sen = lambda f, corre=0.0: math.sin(TAU * (f - corre))


def aleteo(f, fuerza=1.0, base=0.0, pliega=1.0):
    """Baja abierta y con las puntas atrasadas; sube plegada, con la muñeca para arriba. f = 0: arriba de todo."""
    # baja en más de la mitad del tiempo
    x = f % 1
    g = x / .56 * .5 if x < .56 else .5 + (x - .56) / .44 * .5
    alto = math.cos(TAU * g)
    vel = math.sin(TAU * g)                              # > 0, bajando
    sube = max(-vel, 0) ** 1.3 * pliega
    atras = math.cos(TAU * (g - .10))
    p = {"ala_i": (-6 * vel * fuerza, -(base + 40 * alto * fuerza), -14 * sube), "ante_i": (0, -(9 * atras * fuerza - 34 * sube * .55), 30 * sube), "mano_i": (0, -(-7 * vel * fuerza + 16 * alto * .4 * fuerza), -34 * sube)}
    for k in range(1, 5):
        p[f"dedo{k}_i"] = (0, -(-6 * vel) * fuerza, (12 * (k - 1) - 8) * -.9 * sube)
        p[f"punta{k}_i"] = (6 * vel * fuerza * (k - 1) / 3, -(-15 * vel) * fuerza, 0)
    return p


def cuerpo(f, sube, cola=1.0, cuello=1.0):
    r = {"cadera": ((-3 * sen(f, .30), 0, 0), (0, 0, sube * -math.cos(TAU * (f - .06)))), "pecho": (2.5 * sen(f, .22), 0, 0),
         "cuello_1": (3.5 * cuello * sen(f, .28), 0, 0), "cuello_2": (3 * cuello * sen(f, .36), 0, 0), "cuello_3": (-3 * cuello * sen(f, .30), 0, 0), "cabeza": (-4 * cuello * sen(f, .36), 0, 0),
         "brazo_i": (5 * sen(f, .35), 0, 0), "codo_i": (6 * sen(f, .42), 0, 0), "garra_i": (12 + 6 * sen(f, .5), 0, 0),
         "muslo_i": (4 * sen(f, .40), 0, 0), "pierna_i": (6 * sen(f, .48), 0, 0), "pata_i": (16 + 6 * sen(f, .56), 0, 0)}
    for k in range(1, 6):
        r[f"cola_{k}"] = (4.5 * cola * sen(f, .32 + .10 * k), 0, 0)
    return r


def quieto(f, t):
    p = {**aleteo(2 * f, .82, 8, .9), **cuerpo(2 * f, .045)}
    p["cadera"] = ((-9 - 2 * sen(2 * f, .3), 0, 0), p["cadera"][1])        # quieto en el aire va más parado
    p["a_fuego"] = ((0, 0, 0), (0, .05 + .05 * sen(2 * f), 0))
    p["cuello_1"] = (p["cuello_1"][0] + 6, 0, 5 * sen(f))
    p["cuello_2"] = (p["cuello_2"][0] + 4, 0, 6 * sen(f, .06))
    p["cabeza"] = (p["cabeza"][0] + 4, 0, 8 * sen(f, .12))
    p["mandibula"] = (-11 + 3 * sen(2 * f, .2), 0, 0)
    for k in range(1, 6):
        p[f"cola_{k}"] = (p[f"cola_{k}"][0] - 3, 0, 9 * sen(f, .09 * k))
    return los_dos(p)


def caminar(f, t):
    p = {**aleteo(f, 1.0, 4), **cuerpo(f, .055)}
    p["mandibula"] = (-13, 0, 0)
    p["muslo_i"] = (p["muslo_i"][0] + 26, 0, 0)                        # las patas, llevadas para atrás
    p["pierna_i"] = (p["pierna_i"][0] + 10, 0, 0)
    p["pata_i"] = (44 + 5 * sen(f, .56), 0, 0)
    p["brazo_i"] = (p["brazo_i"][0] + 22, 0, 0)
    p["garra_i"] = (30 + 5 * sen(f, .5), 0, 0)
    for k in range(1, 6):
        p[f"cola_{k}"] = (p[f"cola_{k}"][0], 0, 3 * sen(f, .12 * k))
    return los_dos(p)


def atacar(f, t):
    """Se encoge con la cabeza para atrás, toma aire, y a los 0,33 s la suelta para adelante con la boca abierta. Después vuelve."""
    q = C.T.pasa
    junta = q(t, (0, 0), (.20, 1), (.33, -1), (.55, -.85), (1.0, 0))
    boca = q(t, (0, -11), (.22, -8), (.31, 24), (.58, 26), (.80, -9), (1.0, -11))
    p = {**aleteo(q(t, (0, 0), (.20, .02), (.36, .46), (.60, .70), (1.0, 1.0)), 1.0 + .22 * q(t, (0, 0), (.20, 1), (.45, 1), (.85, 0)), 6), **cuerpo(t, .02)}
    p["cadera"] = ((-24 * max(junta, 0) - 7 * min(junta, 0) - 3, 0, 0), (0, .24 * max(junta, 0) + .27 * min(junta, 0), .12 * max(junta, 0) + .06 * min(junta, 0)))      # se para en el aire y se tira encima
    p["pecho"] = (-8 * junta, 0, 0)
    ata, va = max(junta, 0), max(-junta, 0)            # encogido, y estirado con la cabeza apenas para abajo: el blanco está en el suelo
    p["cuello_1"], p["cuello_2"], p["cuello_3"] = (-24 * ata + 17 * va, 0, 0), (-20 * ata + 13 * va, 0, 0), (8 * ata - 3 * va, 0, 0)
    p["cabeza"] = (30 * ata - 12 * va, 0, 0)
    p["mandibula"] = (boca, 0, 0)
    p["a_fuego"] = ((0, 0, 0), (0, q(t, (0, .06), (.27, 1), (.55, .95), (.95, .06)), 0))
    for k in range(1, 6):
        p[f"cola_{k}"] = (11 * q(t - .035 * k, (0, 0), (.20, 1), (.33, -1), (.55, -.6), (.80, 0)), 0, 0)                  # el latigazo le llega tarde a la punta
    p["brazo_i"], p["codo_i"] = (26 * junta, 0, 0), (-20 * junta, 0, 0)
    p["muslo_i"], p["pierna_i"], p["pata_i"] = (14 * junta, 0, 0), (-12 * junta, 0, 0), (16 + 14 * junta, 0, 0)
    return los_dos(p)


def morir(f, t):
    """Se deshace en el aire, de las puntas para adentro (lo hace el sombreador): él se arquea, abre las alas y se deja ir para arriba."""
    q = suave(0, 1, f)
    p = {**aleteo(.04 + .16 * float(q), 1.0, 14), **cuerpo(0, 0)}
    p["cadera"] = ((-20 * q, 0, 0), (0, 0, .28 * float(q)))
    p["cuello_1"], p["cuello_2"], p["cabeza"] = (-16 * q, 0, 0), (-16 * q, 0, 0), (-14 * q, 0, 0)
    p["mandibula"] = (18 * q - 11, 0, 0)
    for k in range(1, 6):
        p[f"cola_{k}"] = (-8 * q, 0, 0)
    return los_dos({h: tuple(float(x) for x in v) if not isinstance(v[0], tuple) else (tuple(float(x) for x in v[0]), v[1]) for h, v in p.items()})


DATOS = "metadata/boca = Vector3(%.4f, %.4f, %.4f)\nmetadata/garganta = Vector3(%.4f, %.4f, %.4f)\nmetadata/nariz = Vector3(%.4f, %.4f, %.4f)\n" % tuple(
    float(x) for p in (BOCA, GARGANTA, NARIZ) for x in (p[0], p[2], -p[1]))
if __name__ == "__main__":
    e = armar()
    if os.environ.get("MIRAR"):
        eval(os.environ.get("CORTE", "None"))
        C.mirar(e, os.environ["MIRAR"], float(os.environ.get("ANCHO", 4.2)), eval(os.environ.get("DESDE", "((25, 35), (90, 5), (180, 50))")))
        sys.exit()
    e.propio_entero = True                                  # los tajos del ala necesitan todo su detalle
    e.sacar(HUESOS, {"quieto-loop": (3.0, quieto), "caminar-loop": (1.0, caminar), "atacar_1": (1.0, atacar), "morir": (1.8, morir)}, paso=2.4, sombreador="dragon", datos=DATOS)
