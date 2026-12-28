"""El wyrm: torso de hombre dorado y escamoso, cuernos anillados que terminan en horqueta, orejas de púas, barba de espinas, y de la cintura para abajo una serpiente. Lleva la lanza de
moharra ancha con media luna de su lámina de 1997, y pega también con la cola, por encima de la cabeza. 7k-moderno. GPL-3.0-or-later."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import numpy as np
from fluido import acto, suelto

import criatura as K
import cuerpo
import esqueleto as E
import malla as M
import nativo as N
import prendas
from criatura import cono, curva, elipsoide, espejo, rgb, suave, tubo, unidad
from pose import CAB, Pose, giro, mezcla_rot

X, Y, Z = np.eye(3)
b = K.Bicho("wyrm", escala=1.10)
dos = lambda t, v: {"l-" + t: v, "r-" + t: v}
FICHA = dict(nombre="wyrm", origen=dict(caucasian=1), edad=.62, musculo=.95, peso=.36, proporciones=.75, gesto=dict(cejas_abajo=1.0, comisuras_abajo=.7, labios_apretados=.3, entrecierra=.35),
             rasgos={"nose-hump-incr": .7, "nose-point-down": .5, "chin-prominent-incr": .8, "chin-height-incr": .3, "chin-width-decr": .4, "head-scale-horiz-decr": .3, "torso-vshape-incr": .7,
                     "stomach-tone-incr": .8, **dos("cheek-bones-incr", .9), **dos("cheek-volume-decr", .9), **dos("upperarm-muscle-incr", .5)})

# ---------------------------------------------------------------- el hombre, de la cintura para arriba
c = cuerpo.hacer(FICHA)
h = c.malla
H = {n: i for i, n in enumerate(cuerpo.NOMBRES)}
ESTIRA = 1.30                                             # la cabeza, un poco más grande que la de una persona: manda en la silueta


def agrandar(V, W):
    """La cabeza y las manos, más grandes. Las manos, alrededor de lo que empuñan."""
    V = V.copy()
    V += (V - [0, -.015, .895]) * ((ESTIRA - 1) * W[:, H["cabeza"]])[:, None]
    for l, s in (("d", 1), ("i", -1)):
        w = sum(W[:, H[f"{q}_{l}"]] for q in ("mano", "dedos", "yemas", "pulgar"))
        V += (V - E.MANGO * [s, 1, 1]) * (.24 * w)[:, None]
    return V


def engrosar(m):
    """Más carne: los brazos y los hombros, sobre todo, y el ancho del pecho."""
    V, W = m["V"].copy(), m["W"]
    br = sum(W[:, H[f"{q}_{l}"]] * k for l in "di" for q, k in (("clavicula", .7), ("brazo", 1.0), ("antebrazo", .8)))
    V += m["N"] * (.0085 * br + .0040 * (W[:, H["pecho"]] + W[:, H["columna"]]))[:, None]
    return dict(m, V=V)


h = engrosar(h)
h["V"] = agrandar(h["V"], h["W"])
queda = ~np.isin(h["region"], [cuerpo.REGIONES.index(r) for r in ("cadera", "muslo", "pierna", "pie")])
torso = prendas.tapar(M.quedan({k: h[k] for k in ("V", "T", "UV", "W")}, queda))
TALLE = [np.abs(h["V"][(np.abs(h["V"][:, 2] - z) < .012) & (np.abs(h["V"][:, 0]) < .15)]) for z in (.60, .63)]
print("BICHO la cintura:", [(q[:, 0].max().round(3), q[:, 1].max().round(3)) for q in TALLE], flush=True)
ojos = []
Vo = agrandar(c.ojos["V"], c.ojos["W"])
for s in (-1, 1):
    q = Vo[Vo[:, 0] * s > 0]
    ojos.append(((q.min(0) + q.max(0)) / 2, np.ptp(q[:, 0]) / 2))
cab = lambda x, y, z: np.array([0, -.015, .895]) + (np.array([x, y, z]) - [0, -.015, .895]) * ESTIRA

# ---------------------------------------------------------------- la serpiente: una línea, y cuánto se dobla en cada punto
LARGO, ARRIBA = 2.35, np.array([0, .004, .612])
fino = np.linspace(0, LARGO, 236)
radio = lambda s: curva(s, (0, .086), (.12, .086), (.30, .092), (.60, .101), (.90, .097), (1.3, .079), (1.7, .055), (2.05, .031), (LARGO, .009))
RECTO = .30


def linea(teta, fi, ancla=None):
    """La línea del cuerpo, si a cada distancia de la cintura baja con ese ángulo (0, para abajo; 90, para atrás; 180, para arriba) y se abre esos grados al costado. Apoya en el suelo."""
    te, f = np.radians(teta), np.radians(fi)
    t = np.stack([-np.sin(f) * np.sin(te), np.cos(f) * np.sin(te), -np.cos(te)], 1)
    P = np.concatenate([[[0, 0, 0]], np.cumsum((t[1:] + t[:-1]) / 2 * np.diff(fino)[:, None], 0)])
    P[:, 2] -= (P[:, 2] - radio(fino) * .97).min()
    return P if ancla is None else P + np.append((ancla - P[ANCLA])[:2], 0)


ANCLA = int(np.searchsorted(fino, .95))                   # el pedazo que queda clavado en el suelo mientras pelea
reposo_teta = lambda s, r=RECTO: 90 * suave(r - .10, r + .34, s)
for _ in range(20):                                       # hasta que la cintura quede a la altura de la del hombre
    P0 = linea(reposo_teta(fino, RECTO), fino * 0)
    RECTO += (ARRIBA[2] - P0[0, 2]) * .8
TETA0 = reposo_teta(fino, RECTO)
P0 = P0 + [0, ARRIBA[1], 0]
NUDOS = np.array([0, .10, .20, .29, .37, .45, .53, .62, .73, .87, 1.02, 1.18, 1.36, 1.55, 1.75, 1.95, 2.15])
iN = np.searchsorted(fino, NUDOS - 1e-9)
COLA = [f"cola_{i}" for i in range(len(NUDOS))]

anillo = 1 + .045 * np.abs(np.sin(np.pi * fino / .088)) ** .7 * suave(.02, .18, fino) - .02
ra = np.stack([radio(fino) * anillo, radio(fino) * anillo], 1)
ra[:, 0] *= 1 + .16 * suave(.24, 0, fino)
ra[:, 1] *= 1 - .10 * suave(.24, 0, fino)
dorso = np.stack([0 * fino, np.cos(np.radians(TETA0)), np.sin(np.radians(TETA0))], 1)
serpiente = tubo(P0, ra, 40, dorso)
alma = tubo([(0, .000, .74), (0, .002, .70), (0, .003, .66), (0, .004, .62), (0, .004, .58), (0, .004, .54)], [(.070, .050), (.086, .062), (.0945, .072), (.0985, .0775), (.099, .080), (.090, .076)], 40, (0, 1, 0))
hueso = []
for s in (-1, 1):
    # el entrecejo, los pómulos y la mandíbula: de una cara de hombre a una de bicho. Y las vértebras, que se marcan
    hueso += [tubo([cab(.004 * s, -.079, .9415), cab(.014 * s, -.0815, .9450), cab(.027 * s, -.074, .9510), cab(.037 * s, -.056, .9530)], [.0050, .0066, .0062, .0030], 10),
              tubo([cab(.022 * s, -.071, .9190), cab(.033 * s, -.057, .9225), cab(.040 * s, -.032, .9260)], [.0035, .0058, .0035], 9),
              elipsoide(cab(.021 * s, .012, .992), (.021, .022, .017), None, 12), elipsoide((.128 * s, .004, .812), (.030, .034, .036), None, 14),
              elipsoide((.060 * s, .020, .850), (.046, .024, .020), giro(Y, 24 * s), 14)]
for i in range(11):
    z = .600 + .0235 * i
    y = h["V"][(np.abs(h["V"][:, 2] - z) < .010) & (np.abs(h["V"][:, 0]) < .02)][:, 1].max()
    hueso.append(elipsoide((0, y - .001, z), (.0085, .0085, .0100), None, 9))
fina = b.esculpir([torso, alma, serpiente] + hueso, .0036, 4)


# ---------------------------------------------------------------- lo duro
def membrana(o, a, c, n=5):
    """La piel tirante entre dos púas: finita, de los dos lados, y con el borde comido."""
    t = np.linspace(0, 1, n)[:, None]
    fuera = (o + (a - o) * .80) * (1 - t) + (o + (c - o) * .80) * t
    fuera = fuera + (o - fuera) * (.42 * np.sin(np.pi * t))
    nn = unidad(np.cross(a - o, c - o))
    V = np.concatenate([[o + nn * .0015, o - nn * .0015], fuera])
    T, UV = [], []
    for i in range(n - 1):
        p, q = 2 + i, 3 + i
        T += [(0, p, q), (1, q, p)]
        x = [((fuera[j] - o) @ unidad(a - o), (fuera[j] - o) @ unidad(np.cross(nn, a - o))) for j in (i, i + 1)]
        UV += [((0, 0), x[0], x[1]), ((.3, 0), (x[1][0] + .3, x[1][1]), (x[0][0] + .3, x[0][1]))]
    return dict(V=V, T=np.array(T), UV=np.array(UV))


_ah = N.Arbol(torso["V"], torso["T"])


def piel_h(p):
    """El punto de la piel más cercano."""
    t, w = _ah.cercanos(np.array([p]))
    return w[0] @ torso["V"][torso["T"][t[0]]]


for s in (-1, 1):
    # el cuerno: grueso y anillado, echado para atrás, y tres puntas
    t = np.linspace(0, 1, 15)
    C = cab(.022 * s, .012, .992) + np.stack([s * curva(t, (0, 0), (.4, .024), (1, .056)), curva(t, (0, -.004), (.35, .060), (.7, .140), (1, .226)), curva(t, (0, .004), (.35, .078), (.7, .140), (1, .240))], 1)
    r = curva(t, (0, .0195), (.5, .0145), (.85, .0095), (1, .0020)) * (1 + .13 * (np.arange(15) % 2))
    b.sumar(tubo(C, r, 9), 1, {"cabeza": 1}, tris=(1, .5, .22))
    for i, (d, l) in enumerate((((.028 * s, .010, .115), .0072), ((-.012 * s, .085, .055), .0062))):
        a = C[[10, 11][i]]
        b.sumar(cono(a, a + d, l, (0, .012, -.006), 5, 6), 1, {"cabeza": 1}, tris=(1, .6, .35))
    # las orejas de púas
    q = h["V"][(h["W"][:, H["cabeza"]] > .9) & (h["V"][:, 2] > cab(0, 0, .915)[2]) & (h["V"][:, 1] > cab(0, -.03, 0)[1])]
    o = q[(q[:, 0] * s).argmax()] - [.013 * s, 0, 0]
    puas = [o + np.array(d) * [s, 1, 1] for d in ((.060, .058, .100), (.082, .112, .042), (.058, .078, -.030))]
    for i in (0, 1):
        b.sumar(membrana(o, puas[i], puas[i + 1]), 8, {"cabeza": 1}, tris=(1, 1, 0))
    for d, l, w in (((.060, .058, .100), .0125, 1.0), ((.082, .112, .042), .0135, 1.0), ((.058, .078, -.030), .0100, 1.0)):
        b.sumar(cono(o, o + np.array(d) * [s, 1, 1], l, (.006 * s, 0, .010), 5, 7, .85, .45, (0, -.5, .3)), 2, {"cabeza": 1}, tris=(1, .55, .35))
    # las espinas de la barba
    for i, (x, y, z, l) in enumerate(((.006, -.0830, .8800, .078), (.0165, -.076, .8845, .066), (.026, -.064, .8895, .050))):
        a = cab(x * s, y, z)
        a = piel_h(a)
        b.sumar(cono(a + [0, .006, .004], a + [.012 * s, -.024 - .004 * i, -l], .0066, (0, -.016, 0), 6, 6, .8), 3, {"cabeza": 1}, tris=(1, .6, 0 if i == 2 else .4))
    # las del antebrazo, cinco, y tres en el brazo
    codo, mun, hom = (np.array(p) * [-s, 1, 1] for p in (E.CODO, E.MUNECA, E.HOMBRO))
    lado = "i" if s > 0 else "d"
    eje = unidad(mun - codo)
    afuera = unidad(np.array([s * .55, .80, .30]) - eje * (np.array([s * .55, .80, .30]) @ eje))
    for i, k in enumerate((.04, .24, .44, .64, .84)):
        a = codo + (mun - codo) * k + afuera * .017
        b.sumar(cono(a, a + afuera * (.066 - .007 * i) - eje * .030, .0074, afuera * .004 + eje * .010, 5, 6, .8), 1, {f"antebrazo_{lado}": 1}, tris=(1, .6, 0 if i % 2 else .4))
    eje = unidad(codo - hom)
    afuera = unidad(np.array([s * .60, .72, .34]) - eje * (np.array([s * .60, .72, .34]) @ eje))
    for i, k in enumerate((.42, .60, .78)):
        a = hom + (codo - hom) * k + afuera * .024
        b.sumar(cono(a, a + afuera * .044 - eje * .024, .0068, eje * .008, 4, 6, .8), 1, {f"brazo_{lado}": 1}, tris=(1, .6, 0))
    # ojos hundidos
    p, r = ojos[(s + 1) // 2]
    b.sumar(elipsoide(p, (r * 1.0,) * 3, None, 9), 4, {"cabeza": 1}, 2.0, tris=(1, .5, 0))
    # garras: en la yema de cada dedo
    yem, W = h["V"], h["W"]
    m = (W[:, H[f"yemas_{lado}"]] > .5) | (W[:, H[f"pulgar_{lado}"]] > .6)
    puntas = []
    nud, dm = CAB[f"dedos_{lado}"], unidad(np.array(E.YEMA - E.NUDILLO) * [-s, 1, 1])
    Q = yem[(W[:, H[f"yemas_{lado}"]] > .5)]
    eje = E.EJE_MANGO * [-s, 1, 1]                      # del meñique al índice
    a = (Q - nud) @ eje
    corte = np.linspace(a.min(), a.max(), 5)
    for i in range(4):
        q = Q[(a >= corte[i]) & (a <= corte[i + 1])]
        pu = q[((q - nud) @ dm).argsort()[-14:]].mean(0)
        puntas.append((pu, dm, f"yemas_{lado}"))
    Q = yem[W[:, H[f"pulgar_{lado}"]] > .6]
    dp = unidad(CAB[f"pulgar_{lado}"] * 0 + (E.PULGAR_FIN - E.PULGAR) * [-s, 1, 1])
    puntas.append((Q[(Q @ dp).argsort()[-14:]].mean(0), dp, f"pulgar_{lado}"))
    palma = E.PALMA * [-s, 1, 1]
    for pu, d, hu in puntas:
        b.sumar(cono(pu - d * .008, pu + d * .030 + palma * .010, .0066, -palma * .004, 4, 6, .8), 5, {hu: 1}, tris=(1, .6, 0))
# las espinas de la punta de la cola
for s, d, l, x in ((1.86, .3, .075, 0), (2.02, .5, .080, .3), (2.02, .5, .080, -.3), (2.16, .9, .085, .15), (2.22, 1.0, .085, -.25)):
    i = int(np.searchsorted(fino, s))
    a = P0[i] + [0, 0, radio(s) * .6]
    k = min(range(len(NUDOS)), key=lambda j: abs(NUDOS[j] - s))
    b.sumar(cono(a, a + unidad(np.array([x, d, 1.0 - .5 * d])) * l, .0085, (0, .012, -.006), 5, 6, .8), 1, {COLA[k]: 1}, tris=(1, .6, .4))

# la lanza: se modela con el puño en su origen, hacia +Z
O = E.ORIGEN["espada"]
FIN, PUNTA = -.62, .66
b.sumar(tubo([O + [0, 0, z] for z in np.linspace(FIN, PUNTA, 9)], [.0105] * 9, 7, (0, 1, 0)), 6, {"espada": 1}, .55, tris=(1, .5, .35), suelta=True)


moharra = [(0, .675), (.030, .735), (.058, .800), (.046, .862), (.022, .935), (0, .990), (-.022, .935), (-.046, .862), (-.058, .800), (-.030, .735)]
b.sumar(K.hoja(moharra, .013, O), 7, {"espada": 1}, 1.1, tris=(1, 1, 1), suelta=True)
ar = np.linspace(-1, 1, 11)
luna = [(.118 * a, .655 + .062 * abs(a) ** 1.7 + .021 * (1 - abs(a) ** 1.5)) for a in ar] + [(.118 * a, .655 + .062 * abs(a) ** 1.7 - .021 * (1 - abs(a) ** 1.5)) for a in ar[-2:0:-1]]
for lado in (0, 1):                                      # dos medias: con el medio de cada una adentro suyo
    k = [p for p in luna if (p[0] >= -1e-6 if lado else p[0] <= 1e-6)]
    k = sorted(k, key=lambda p: np.arctan2(p[1] - .668, p[0] - (.045 if lado else -.045)))
    b.sumar(K.hoja(k, .010, O), 7, {"espada": 1}, 1.0, tris=(1, .8, .6), suelta=True)
b.sumar(tubo([O + [0, 0, z] for z in (.612, .625, .660, .690)], [.0125, .0165, .0165, .0110], 8, (0, 1, 0)), 7, {"espada": 1}, .8, tris=(1, .6, 0), suelta=True)

# ---------------------------------------------------------------- quién mueve a quién
HOMBRE = ["cadera", "columna", "pecho", "cuello", "cabeza"] + [f"{q}_{l}" for l in "di" for q in ("clavicula", "brazo", "antebrazo", "mano", "dedos", "yemas", "pulgar")]
HUESOS = {n: E.HUESOS[n][0] for n in HOMBRE} | {n: P0[i] for n, i in zip(COLA, iN)} | {"espada": O}
NOM = list(HUESOS)
de_h = np.array([H.get(n, -1) for n in NOM])
kd = N.Arbol(np.concatenate([P0, P0 + [1e-5, 0, 0]]), np.stack([np.arange(len(fino) - 1), np.arange(1, len(fino)), np.arange(len(fino) - 1) + len(fino)], 1))


def donde(V):
    """A qué distancia de la cintura, a lo largo de la serpiente, queda cada punto, y a qué ángulo del lomo (0, el lomo; 180, la panza)."""
    t, w = kd.cercanos(V)
    s = fino[np.minimum(t, len(fino) - 1)] + (w[:, 1]) * (fino[1] - fino[0])
    C = np.stack([np.interp(s, fino, P0[:, j]) for j in range(3)], 1)
    te = np.radians(np.interp(s, fino, TETA0))
    d = V - C
    return s, np.degrees(np.arctan2(d[:, 0], d[:, 1] * np.cos(te) + d[:, 2] * np.sin(te)))


def pesos(V):
    W, _ = K.pesos_cercanos(h, V)
    r = np.where(de_h >= 0, W[:, np.maximum(de_h, 0)], 0)
    r[:, 0] += 1 - r.sum(1)
    s, _ = donde(V)
    cola = np.zeros((len(V), len(NUDOS)))
    j = np.clip(np.searchsorted(NUDOS, s, side="right") - 1, 0, len(NUDOS) - 2)
    t = np.clip((s - NUDOS[j]) / (NUDOS[j + 1] - NUDOS[j]), 0, 1)
    f = np.arange(len(V))
    cola[f, j], cola[f, j + 1] = 1 - t, t
    k = suave(.670, .560, V[:, 2]) * (np.abs(V[:, 0]) < .16)
    k = np.where((np.abs(V[:, 0]) < .16) & (V[:, 1] > .16), 1, k)
    r *= (1 - k)[:, None]
    r[:, NOM.index("cola_0"):NOM.index("cola_0") + len(NUDOS)] += cola * k[:, None]
    return r / r.sum(1, keepdims=True)


def isla(P, n):
    W = pesos(P)
    g = np.zeros(len(P), int)
    q = W.argmax(1)
    s, a = donde(P)
    nom = np.array(NOM)[q]
    es = lambda *k: np.isin(nom, k)
    g[:] = 0 + (n[:, 1] > 0)                                                    # el tronco, adelante y atrás
    k = es(*COLA)
    g[k] = 10 + (np.abs(a[k]) > 90) + 2 * np.digitize(s[k], (.36, .95, 1.55))
    k = es("cabeza", "cuello") & (P[:, 2] > .878)
    g[k] = np.where(P[k, 1] < .012 * ESTIRA, 30, 31)
    for i, l in enumerate("di"):
        sg = -1 if l == "d" else 1
        k = es(f"brazo_{l}", f"antebrazo_{l}", f"clavicula_{l}") & (P[:, 0] * sg > .098)
        g[k] = 40 + 4 * i + (n[k, 1] > 0)
        k = es(f"mano_{l}", f"dedos_{l}", f"yemas_{l}", f"pulgar_{l}")
        g[k] = 42 + 4 * i + (n[k] @ (E.PALMA * [-sg, 1, 1]) > 0)
    return g


def importa(V):
    r = 1 + 5 * suave(.880, .905, V[:, 2]) * (np.abs(V[:, 0]) < .09) * np.where(V[:, 1] < .0, 1, .4)
    r = np.maximum(r, 1 + 4 * suave(.255, .285, np.abs(V[:, 0])))
    return np.maximum(r, 1 + 1.2 * suave(.095, .125, np.abs(V[:, 0])))


def detalle(P):
    r = np.ones(len(P))
    r[(P[:, 2] > .878) & (np.abs(P[:, 0]) < .1)] = 1.7
    r[P[:, 1] > .2] = .82
    return r


# ---------------------------------------------------------------- la piel
ORO, NARANJA, PARDO, AMARILLO = rgb(.80, .54, .17), rgb(.80, .37, .08), rgb(.27, .11, .05), rgb(.86, .62, .20)


def pinta(L):
    az = np.random.default_rng(7)
    k = L.clase == 0
    P, n = L.P, L.N
    s, a = donde(P)
    centro = (np.abs(P[:, 0]) < .16)
    gran, med, chi = L.ruido(9, 3, 3), L.ruido(30, 3, 5), L.ruido(120, 3, 9)
    baja = np.where((P[:, 1] > .16) & centro, 1, suave(.70, .60, P[:, 2] + .06 * (med - .5)) * centro) * k      # 1: es serpiente
    cara = suave(.876, .900, P[:, 2]) * (np.abs(P[:, 0]) < .1)
    antebrazo, brazo = np.zeros(len(P)), np.zeros(len(P))
    for sg in (-1, 1):
        co, mu, ho = (q * [-sg, 1, 1] for q in (E.CODO, E.MUNECA, E.HOMBRO))
        e = mu - co
        q = (P - co) @ e / (e @ e)
        antebrazo = np.maximum(antebrazo, suave(-.18, .06, q) * suave(1.05, .86, q) * (np.linalg.norm(P - co - np.clip(q, 0, 1)[:, None] * e, axis=1) < .07))
        brazo = np.maximum(brazo, suave(.105, .135, P[:, 0] * sg))
    # ------ dónde nace cada escama y para dónde se echa. La serpiente, en hileras corridas; el hombre, sembradas, más chicas hacia la cara y las manos
    C, D, A, R = [], [], [], []
    v, j = .06, 0
    while v < LARGO - .02:
        r = float(radio(v))
        paso = max(.0135, .036 * r / .09 + .004)
        cu = max(int(round(2 * np.pi * r / (paso * 1.28))), 7)
        te = np.radians(np.interp(v, fino, TETA0))
        cen = np.array([np.interp(v, fino, P0[:, q]) for q in range(3)])
        for i in range(cu):
            al = 2 * np.pi * (i + .5 * (j % 2)) / cu
            d = X * np.sin(al) + np.array([0, np.cos(te), np.sin(te)]) * np.cos(al)
            C.append(cen + d * r), D.append([0, np.sin(te), -np.cos(te)]), A.append(d), R.append(paso * .74)
        v += paso * .92
        j += 1
    C, D, A, R = (np.array(q) for q in (C, D, A, R))
    t, w = N.Arbol(L.fina["V"], L.fina["T"]).cercanos(C)
    C = np.einsum("ij,ijk->ik", w, L.fina["V"][L.fina["T"][t]])
    def tam(p):
        r = curva(p[:, 2], (.55, .030), (.70, .0265), (.80, .0225), (.87, .0140), (.905, .0088), (.95, .0100), (1.0, .0170), (1.1, .0180))
        x = np.abs(p[:, 0])
        return np.where(x > .115, curva(x, (.115, .0215), (.20, .0190), (.27, .0150), (.30, .0095), (.40, .0080)), r)
    Cg, Ag, Rg = K.sembrar(L.fina, tam, 11, lambda p: ((p[:, 1] < .16) & ((p[:, 2] > P0[0, 2] - .055) | (np.abs(p[:, 0]) > .15))).astype(float))
    x = np.abs(Cg[:, 0])
    va = np.where((x > .115)[:, None], np.stack([np.sign(Cg[:, 0]) * .62, -.25 - 0 * x, -.75 + 0 * x], 1), np.where((Cg[:, 2] > .885)[:, None], np.stack([.6 * np.sign(Cg[:, 0]), .8 + 0 * x, .1 + 0 * x], 1), np.array([0, .0, -1.0])))
    Dg = unidad(va - Ag * (va * Ag).sum(1, keepdims=True))
    C, D, A, R = np.concatenate([C, Cg]), np.concatenate([D, Dg]), np.concatenate([A, Ag]), np.concatenate([R, Rg * .86])
    z = np.nonzero(k)[0]
    al, cual, la, lb = K.escamas(P[z], C, D, A, R)
    mia, otra = az.random(len(C)), az.random(len(C))
    tono, tinte, alto, filo, costado, medida = (np.zeros(len(P)) for _ in range(6))
    tono[z], tinte[z], alto[z], filo[z], costado[z], medida[z] = mia[cual], otra[cual], al, np.clip(la, -1, 1), np.clip(lb, -1, 1), R[cual]
    # la panza: escudos anchos que suben por el vientre y se angostan hasta el esternón
    ab = suave(112, 122, np.abs(a) + 4 * (med - .5)) * np.where(P[:, 1] > .1, 1, suave(.60, .56, P[:, 2]))
    ancho = curva(P[:, 2], (.54, .072), (.62, .060), (.70, .043), (.775, .016), (.80, .0))
    sube = suave(1.0, .90, np.abs(P[:, 0]) / np.maximum(ancho, 1e-3) + .10 * (med - .5)) * suave(.0, -.35, n[:, 1]) * (P[:, 2] > .55) * (P[:, 2] < .80) * (P[:, 1] < .05) * centro
    panza = np.maximum(ab, sube) * k
    v = np.where(P[:, 2] > P0[0, 2] - .02, P0[0, 2] - P[:, 2], s)
    fs = (v / .0400) % 1
    escudo = suave(0, .12, fs) * (1 - .50 * fs)
    raya = suave(.16, .02, np.minimum(fs, 1 - fs))
    lomo = np.where(baja > .5, suave(75, 15, np.abs(a) + 30 * (gran - .5)), suave(-.1, .8, n[:, 1] + .5 * (gran - .5)) * .9)
    banda = suave(.40, .62, .5 + .5 * np.sin(2 * np.pi * s / .200) + .5 * (med - .5)) * suave(105, 60, np.abs(a)) * (P[:, 1] > .02)
    liso = np.clip(cara * suave(.945, .965, P[:, 2] - .05 * np.abs(med - .5)) * .30 + cara * .12 + .30 * suave(.40, .62, med) * suave(.78, .85, P[:, 2]) * (1 - cara) * (1 - brazo), 0, .9) * k
    # ------ el relieve
    grueso = .165 * medida
    quilla = suave(.30, .0, np.abs(costado)) * suave(-.9, .1, filo) * alto
    estria = L.ruido(260, 2, 77, (1, 1, .35))
    he = (alto + .22 * (1 - costado ** 2) * alto + .20 * quilla + .10 * (estria - .5) * alto) * grueso * (1 - liso)
    L.h = np.where(k, np.where(panza > .5, escudo * .0046, he) + (chi - .5) * .0007 + (med - .5) * .0016 + (gran - .5) * .004, 0)
    # ------ el color: oro arriba, naranja abajo, y todo más oscuro hacia el lomo; cada escama con su tono, y el filo gastado y claro
    m = lambda x, y, q: x * (1 - q[:, None]) + y * q[:, None]
    base_ = m(ORO, NARANJA, np.clip(.85 * suave(.80, .60, P[:, 2]) * centro + .9 * (P[:, 1] > .16) * centro + .25 * brazo + .5 * (tinte - .5), 0, 1))
    base_ = m(base_, PARDO, np.clip(.62 * lomo * (1 - cara) + .50 * banda * baja, 0, .85))
    base_ = m(base_, PARDO * .8, np.clip(antebrazo * (.30 + .60 * suave(.35, .6, med)), 0, .85))
    col = base_ * (.48 + .74 * tono)[:, None] * (.80 + .40 * estria)[:, None]
    col = col * (.16 + .84 * alto ** 1.3)[:, None] * (1 + .22 * quilla)[:, None] + rgb(.94, .74, .36) * (.20 * suave(.45, .95, filo) * alto * (1 - .6 * lomo))[:, None]
    piel_ = ORO * (.72 + .50 * med)[:, None]
    col = m(col, piel_, liso * .85)
    pc = m(AMARILLO, NARANJA, np.clip(.55 * suave(.35, .75, fs) + .5 * (med - .4), 0, 1)) * (.62 + .40 * escudo + .22 * (gran - .5))[:, None]
    col = m(col, m(pc, PARDO * .55, raya * .75), panza)
    # la mugre del suelo, abajo
    col = m(col, rgb(.27, .20, .13), np.clip(suave(.10, .0, P[:, 2]) * (.30 + .5 * med), 0, .6) * k)
    # la cara: cejas y cuencas oscuras
    for p, r in ojos:
        d = np.linalg.norm((P - p - [0, 0, .003]) * [1, .7, 1.15], axis=1)
        col = m(col, rgb(.13, .055, .03), .86 * suave(.031, .014, d) * cara)
        d = np.abs(P[:, 2] - (p[2] + .0150 + .42 * (np.abs(P[:, 0]) - .012))) + 4 * np.maximum(np.abs(P[:, 0] - p[0]) - .021, 0)
        col = m(col, rgb(.07, .04, .03), .9 * suave(.0085, .0035, d) * cara * (P[:, 1] < -.05))
    # una cresta oscura del entrecejo a la nuca, y vetas en los pómulos
    cresta = suave(.020, .006, np.abs(P[:, 0]) + .012 * (med - .5)) * suave(cab(0, 0, .945)[2], cab(0, 0, .962)[2], P[:, 2])
    veta = suave(.50, .72, L.ruido(42, 3, 51, (1.6, .6, 1))) * suave(cab(0, 0, .945)[2], cab(0, 0, .93)[2], P[:, 2])
    col = m(col, PARDO * .7, np.clip(.75 * cresta + .55 * veta, 0, .8) * cara)
    boca = suave(.0045, .0015, np.abs(P[:, 2] - cab(0, 0, .9020)[2] + .25 * np.abs(P[:, 0]))) * (np.abs(P[:, 0]) < .024) * (P[:, 1] < -.075) * cara
    col = m(col, rgb(.12, .04, .03), .8 * boca)
    hueco = suave(.80, .25, L.ao)
    col = col * (1 - .50 * hueco[:, None] * np.array([.75, 1, 1.12]))
    L.color = np.where(k[:, None], col, L.color)
    L.rug = np.where(k, np.clip(.56 - .24 * alto * (1 - liso) - .10 * liso + .20 * (chi - .5) + .15 * (1 - tono), .2, .9), L.rug)
    L.metal = np.where(k, (.22 + .16 * (1 - baja)) * (1 - panza) * (1 - .5 * lomo), 0)
    # ------ lo duro
    v = L.ruido(60, 4, 21, (1, 1, .25))
    for cl, claro, oscur, rug in ((1, rgb(.50, .37, .24), rgb(.14, .085, .05), .55), (2, rgb(.80, .58, .26), rgb(.36, .17, .07), .42), (8, rgb(.55, .20, .08), rgb(.22, .07, .04), .5), (3, rgb(.74, .58, .42), rgb(.26, .13, .08), .5), (5, rgb(.20, .14, .09), rgb(.05, .035, .03), .32)):
        q = L.clase == cl
        t = np.clip(v[q] * 1.5 - .3, 0, 1)[:, None]
        L.color[q] = claro * t + oscur * (1 - t)
        L.rug[q] = rug
        L.h[q] = (v[q] - .5) * .003
    q = (L.clase == 1) & (P[:, 2] > .99) & (np.linalg.norm(P[:, :2], axis=1) < .24)          # los anillos del cuerno
    f = np.sin(P[q] @ unidad(np.array([0, .62, .78])) * 2 * np.pi / .0115)
    L.h[q] += .0011 * f
    L.color[q] *= (.80 + .25 * f)[:, None]
    # ojos verdes, con la pupila parada
    for p, r in ojos:
        q = (L.clase == 4) & (np.linalg.norm(P - p, axis=1) < r * 1.5)
        d = (P[q] - p) / r
        ang = np.hypot(d[:, 0], d[:, 2] + .06)
        L.color[q] = np.where((ang < .62)[:, None], rgb(.38, .72, .16), rgb(.62, .52, .24)) * (1.0 - .5 * suave(.4, .62, ang) * (ang < .62))[:, None]
        L.color[q] = np.where(((np.abs(d[:, 0]) < .14 * np.sqrt(np.clip(1 - (d[:, 2] / .55) ** 2, 0, 1))))[:, None], rgb(.02, .02, .02), L.color[q])
        L.rug[q] = .10
    q = L.clase == 6
    v = L.ruido(90, 4, 31, (1, 1, .08))
    L.color[q] = rgb(.20, .15, .10) * (.55 + .9 * v[q])[:, None]
    L.h[q], L.rug[q] = (v[q] - .5) * .003, .7
    q = L.clase == 7
    v = L.ruido(55, 5, 41, (1, 1, 1))
    L.color[q] = rgb(.64, .63, .60) * (.70 + .5 * v[q])[:, None]
    L.color[q] = np.where((v[q] < .36)[:, None], L.color[q] * .72 + rgb(.40, .24, .13) * .2, L.color[q])
    L.rug[q], L.metal[q], L.h[q] = .30 + .22 * v[q], .48, (v[q] - .5) * .0012


# ---------------------------------------------------------------- los movimientos
def armar(teta, fi, ancla=None, corre=(0, 0), cadera=(0, 0, 0), columna=(0, 0, 0), pecho=(0, 0, 0), cabeza=(0, 0, 0), lanza=None, libre=None, puno=.42, mirada=.75):
    """teta, fi: el cuerpo de serpiente, por punto. lanza = (dónde va el puño, hacia dónde el codo, hacia dónde la hoja); libre = (la muñeca izquierda, el codo): lugares en la pose de
    modelado, que siguen al pecho; las direcciones, del mundo."""
    L = linea(teta, fi, ancla) + [corre[0], corre[1], 0]
    r = {}
    for n, i in zip(COLA, iN):
        R = giro(Z, fi[i]) @ giro(X, teta[i] - TETA0[i])
        r[n] = K.matriz(R, P0[i], L[i])
    p = Pose()
    Rc = giro(Z, cadera[1]) @ giro(X, cadera[0]) @ giro(Y, cadera[2])
    p.tronco(L[0] - (CAB["cadera"] + Rc @ (P0[0] - CAB["cadera"])), cadera, columna, pecho, cabeza, mirada)
    en = lambda q: p.punto("pecho", q)
    p.hombro("d", 4), p.hombro("i", 4)
    q, codo, hoja = lanza
    p.brazo_mango("d", en(q), codo, unidad(np.array(hoja, float)))
    p.espada_en_mano(inclina=0)
    p.brazo("i", en(libre[0]), libre[1], palma=libre[2] if len(libre) > 2 else None)
    p.mano("i", puno)
    p.cerrar()
    return K.de_pose(p, HOMBRE + ["espada"]) | r


onda = lambda f, k=0.0: np.sin(2 * np.pi * (f + k))
s = fino
# quieto: erguido, con la cola recogida a un costado
FI = 95 * suave(.45, 1.25, s) - 150 * suave(1.25, 2.1, s)
TE = TETA0 + 10 * suave(1.95, LARGO, s)
CODO_D, CODO_I = (-.55, .8, -.5), (.50, .85, -.45)
LANZA_Q = ((-.215, -.150, .640), CODO_D, (.10, -.42, .90))
LIBRE_Q = ((.232, -.100, .548), CODO_I)


def postura(f, k=1.0):
    te = TE + k * (3 * onda(f) * suave(0, .1, s) * suave(.5, .2, s) + 10 * suave(1.7, LARGO, s) * (.5 - .5 * np.cos(4 * np.pi * f)))
    fi = FI + k * (5 * onda(f, .1) * suave(.9, 1.4, s) + 16 * suave(1.6, LARGO, s) * np.sin(2 * np.pi * (2 * f) - 2.2 * s))
    return te, fi


def quieto(f, t):
    te, fi = postura(f)
    r = onda(2 * f)
    q = np.array(LANZA_Q[0]) + [0, 0, .004 * r]
    li = np.array(LIBRE_Q[0]) + [.006 * r, -.012 * onda(f, .3), .008 * r]
    return armar(te, fi, REP, cadera=(3 + 1.5 * onda(f), 2 * onda(f, .2), 0), columna=(-1.2 * r, 0, 0), pecho=(-2.0 * r - 3, 3 * onda(f, .25), 0),
                 cabeza=(6 + 2 * onda(f, .4), 14 * onda(f, .15), 3 * onda(f)), lanza=(q, CODO_D, (.10, -.42 + .03 * onda(f), .90)), libre=(li, CODO_I), puno=.42 + .12 * onda(f, .5))


REP = None
te_, fi_ = postura(0)
q_ = linea(te_, fi_)
REP = (q_ - [q_[0, 0], q_[0, 1], 0])[ANCLA] + [0, 0, 0]        # la cintura, sobre el centro del casillero

PASO = .90


def caminar(f, t):
    """La cola sigue la huella del cuerpo: lo que está apoyado no resbala."""
    amp = 50 * suave(.30, .85, s) * suave(LARGO + .5, 1.6, s)
    fi = amp * np.sin(2 * np.pi * (f - (s - .5) * .84 / PASO))
    te = 90 * suave(.04, RECTO + .34, s) + 9 * suave(1.9, LARGO, s) + 14 * np.sin(2 * np.pi * (f - s / .9)) * suave(.85, 1.2, s) * suave(2.3, 1.9, s) * 0 + 7 * onda(2 * f) * suave(.45, .1, s)
    L = linea(te, fi)
    a, c = onda(f), onda(f, .25)
    # el brazo de la lanza va de abajo adelante hacia arriba, y vuelve, como en el original
    q = np.array([-.225 + .02 * c, -.135 - .075 * a, .640 + .045 * a])
    d = (.05 + .10 * c, -.88, .22 + .42 * a)
    li = np.array([.232, -.060 + .125 * a, .575 - .02 * c])
    return armar(te, fi, None, corre=(.045 * onda(f, -.10) - 0 * L[0, 0], -.02 * onda(2 * f)), cadera=(13 + 3 * onda(2 * f, .1), 11 * c, 4 * a), columna=(2, -5 * c, 0), pecho=(4, -14 * c, -3 * a),
                 cabeza=(4, 0, 2 * a), lanza=(q, CODO_D, d), libre=(li, CODO_I), puno=.35, mirada=.9)


# ---- la pelea. El cuerpo de serpiente va entero como dos listas de ángulos (te, cuánto baja; fi, cuánto se abre), una por punto; suelta: 0, clavado en la vuelta que apoya; 1, la cintura va a «corre»
TE0, FI0 = postura(0)
CINTURA, CUELLO, PUNTA = suave(.60, .05, s), suave(.05, .4, s) * suave(1.0, .6, s), suave(1.6, LARGO, s)
G = dict(te=TE0, fi=FI0, corre=(0, 0), suelta=0, cadera=(5, -8, 0), columna=(-2, -2, 0), pecho=(-4, -8, 0), cabeza=(6, 12, 0), q=(-.225, -.125, .660), codo=(-.75, .6, -.35), d=(.10, -.66, .72),
         li=(.240, -.160, .640), ci=CODO_I, puno=.30)


def pelea(v, **k):
    ancla = REP if v.suelta < 1 else None
    corre = v.corre
    if 0 < v.suelta < 1:                                  # del clavado al suelto: la cintura va de un lugar al otro
        corre = linea(v.te, v.fi, REP)[0, :2] * (1 - v.suelta) + np.array(v.corre) * v.suelta
        ancla = None
    return armar(v.te, v.fi, ancla, corre=corre, cadera=v.cadera, columna=v.columna, pecho=v.pecho, cabeza=v.cabeza, lanza=(v.q, v.codo, v.d), libre=(v.li, v.ci), puno=v.puno, mirada=k.get("mirada", .92))


def guardia(f, t):
    """Se balancea como una cobra: el cuerpo ondula de un lado al otro, la cabeza se queda quieta mirando, y la punta de la cola tiembla."""
    v = acto(1, G)(0)
    a, b = onda(f), 1 - np.cos(2 * np.pi * f)                # valen cero al empezar: de ahí salen los golpes
    v.te = v.te + CINTURA * (-5 * b + 3 * onda(2 * f)) + 16 * PUNTA * (.5 - .5 * np.cos(8 * np.pi * f))
    v.fi = v.fi + 10 * a * suave(.1, .8, s) + 9 * PUNTA * (np.sin(6 * np.pi * f - 2.2 * s) - np.sin(-2.2 * s))
    v.cadera = v.cadera + np.array([2 * b, 7 * a, 5 * a])
    v.columna = v.columna + np.array([-1.5 * b, 2 * a, -3 * a])
    v.pecho = v.pecho + np.array([-1.5 * b, 3 * a, -4 * a])
    v.cabeza = v.cabeza + np.array([b, -11 * a, 2 * a])
    v.q = v.q + np.array([.010 * a, -.012 * b, .010 * onda(2 * f)])
    v.d = v.d + np.array([.05 * a, 0, -.05 * b])
    v.li = v.li + np.array([.008 * a, -.016 * b, .012 * a])
    return pelea(v)


# La estocada: se levanta sobre la cola echándose atrás, y se tira entero, con la cola que se estira detrás. La lanza va pegada al costado, no con el brazo estirado: así la punta entra en el otro y no
# sale por la espalda. Toca a los 0,417 s
_lanza = acto(23 / 30, G,
              (.09, dict(te=TE0 + 10 * CINTURA, cadera=(10, -14, 0), q=(-.225, -.060, .690), d=(.10, -.86, .40))),
              (.25, dict(te=TE0 - 27 * CINTURA + 15 * CUELLO, fi=FI0 * 1.06, cadera=(-12, -22, 0), columna=(-7, -8, 0), pecho=(-10, -26, 0), cabeza=(4, 8, 0), q=(-.220, .105, .800), codo=(-.8, .6, .1), d=(.10, -.99, .06), li=(.215, -.275, .790), puno=.1)),
              (.32, dict(te=TE0 - 16 * CINTURA + 10 * CUELLO, cadera=(-2, -18, 0), pecho=(-6, -22, 0), q=(-.220, .110, .790))),
              (.4167, dict(te=TE0 + 25 * CINTURA - 4 * CUELLO - 6 * PUNTA, fi=FI0 * .80, cadera=(15, 5, 0), columna=(4, 6, 0), pecho=(2, 18, 0), cabeza=(8, -8, 0), q=(-.215, .020, .735), codo=(-.8, .6, -.2), d=(.13, -.99, -.10), li=(.275, .080, .690), puno=.5)),
              (.48, dict(te=TE0 + 33 * CINTURA - 5 * CUELLO, fi=FI0 * .74, cadera=(19, 8, 0), columna=(5, 8, 0), pecho=(3, 23, 0), q=(-.210, -.015, .725), d=(.14, -.98, -.15), li=(.270, .115, .670))),
              (.60, dict(te=TE0 + 19 * CINTURA, fi=FI0 * .88, cadera=(15, 0, 0), pecho=(0, 8, 0), q=(-.215, -.085, .700), d=(.12, -.94, .15))),
              tarde=dict(cabeza=.02, li=.025, fi=.03))

# El coletazo, como un alacrán: baja el pecho hasta casi el suelo, la cola se le levanta por atrás y se enrosca arriba, espera, y se descarga por encima de su cabeza sobre el que tiene adelante. A los 0,5 s
AGACHA = 90 * suave(-.22, .16, s)
CARGA = AGACHA + 100 * suave(.18, .70, s) + 40 * suave(.70, 1.25, s) - 95 * suave(1.35, 2.2, s)
CAE = AGACHA + 96 * suave(.12, .55, s) + 84 * suave(.55, 1.15, s) + 10 * suave(1.2, LARGO, s)
PASA = AGACHA + 98 * suave(.12, .55, s) + 92 * suave(.52, 1.10, s) + 32 * suave(1.2, LARGO, s)
LADO, LADO_C = -14 * suave(.10, .5, s) + 22 * suave(1.2, 1.9, s), -14 * suave(.10, .5, s)
_alacran = acto(1.0, G,
                (.08, dict(te=TE0 + 14 * CINTURA + 14 * PUNTA, suelta=0, cadera=(16, -4, 0), d=(-.12, -.72, .60))),
                (.17, dict(d=(-.62, -.62, .20), q=(-.240, -.140, .800))),
                (.27, dict(te=CARGA - 12 * suave(.3, .9, s), fi=LADO, corre=(0, .020), suelta=1, cadera=(44, 0, 0), columna=(6, 0, 0), pecho=(4, 0, 0), cabeza=(4, 0, 0), q=(-.255, -.125, .800), d=(-.90, -.25, .12), li=(.290, -.090, .710), puno=0)),
                (.37, dict(te=CARGA - 24 * suave(1.0, 1.9, s), fi=LADO, corre=(0, .055), cadera=(40, 0, 0), pecho=(2, 0, 0), q=(-.270, -.070, .780), codo=(-.8, .5, -.1), d=(-.96, .06, .14))),
                (.50, dict(te=CAE, fi=LADO_C, corre=(0, -.120), cadera=(60, 0, 0), columna=(10, 0, 0), pecho=(8, 0, 0), cabeza=(-4, 0, 0), q=(-.275, -.050, .760), d=(-.94, .22, .14), li=(.300, -.060, .690))),
                (.56, dict(te=PASA, corre=(0, -.140), cadera=(63, 0, 0))),
                (.63, dict(te=PASA - 5 * suave(1.0, LARGO, s), fi=LADO_C, corre=(0, -.130), cadera=(60, 0, 0), pecho=(8, 0, 0), li=(.300, -.060, .690), suelta=1)),
                (.73, dict(d=(-.90, -.20, .16))),
                (.80, dict(te=(TE0 + 14 * CINTURA) * .55 + CARGA * .45, fi=FI0 * .45, corre=(0, -.030), suelta=.6, cadera=(32, -2, 0), columna=(4, 0, 0), pecho=(2, -2, 0), q=(-.250, -.115, .770), d=(-.72, -.52, .24))),
                (.90, dict(d=(-.25, -.70, .55))),
                tarde=dict(cabeza=.02, li=.02, q=.015))

# Le dan: se le va el pecho para atrás y la cola se le sacude
_golpe = acto(.5, G,
              (.09, dict(te=TE0 - 20 * CINTURA + 10 * CUELLO + 24 * PUNTA, cadera=(-10, 6, 5), columna=(-9, 4, 3), pecho=(-15, 8, 4), cabeza=(-20, 16, 8), q=(-.265, -.090, .760), d=(-.25, -.45, .90), li=(.290, -.180, .780), puno=0)),
              (.21, dict(te=TE0 + 9 * CINTURA, cadera=(12, -4, -2), columna=(3, 0, 0), pecho=(4, -6, 0), cabeza=(10, 6, 0), q=(-.230, -.120, .670), d=(.05, -.60, .78), li=(.245, -.120, .620))),
              tarde=dict(cabeza=.02, te=.015, li=.02))


def atacar_1(f, t):
    return pelea(_lanza(t))


def atacar_2(f, t):
    return pelea(_alacran(t), mirada=1.0)


def golpeado(f, t):
    return pelea(_golpe(t))


# ---- las caídas
def _cola_inquieta(v, t):
    v.te = v.te + 24 * PUNTA * onda(2.4 * t) * suave(.05, .2, t) * suave(.95, .60, t)
    return v


def tirado(a, t0, reposo):
    """Hasta t0 la lanza va en la mano; después, sola hasta el suelo."""
    arma = lambda t: (lambda D: (D[:3, :3], D[:3, :3] @ O + D[:3, 3]))(np.asarray(pelea(_cola_inquieta(a(t), t), mirada=.7)["espada"]))
    x0, m, x1 = arma(t0 - .015), arma(t0), arma(t0 + .015)
    va = suelto(t0, m, (x1[1] - x0[1]) / .03, reposo, g=7.0)

    def f(_, t):
        r = pelea(_cola_inquieta(a(t), t), mirada=.7)
        if t > t0:
            R, h = va(t)
            r["espada"] = K.matriz(R, O, h)
        return r
    return f


def acostada(donde, hacia):
    z = unidad(np.array([*hacia, 0.0]))
    return np.stack([np.cross([0, 0, 1.0], z), [0, 0, 1.0], z], 1), np.array(donde, float)


# De frente, como en 1997: se quiebra para atrás con los brazos abiertos y cae de espaldas sobre su propia cola, doblado. La lanza queda al lado
DOBLA = TE0 * suave(.3, .9, s) - 60 * suave(.45, .05, s)
SOBRE = 90 - 172 * suave(.72, .20, s)
_espaldas = acto(1.0, G,
                 (.12, dict(te=TE0 - 34 * CINTURA + 14 * CUELLO, cadera=(-22, 4, 3), columna=(-15, 0, 2), pecho=(-20, 6, 2), cabeza=(-34, 8, 5), q=(-.310, -.120, .880), codo=(-.8, .5, .2), d=(-.45, -.35, .90), li=(.320, -.130, .900), ci=(.8, .5, .2), puno=0)),
                 (.28, dict(te=DOBLA, cadera=(-48, 6, 5), columna=(-15, 0, 3), pecho=(-16, 4, 2), cabeza=(-40, 10, 6), q=(-.330, -.080, .930), d=(-.75, -.10, .75), li=(.340, -.110, .960))),
                 (.47, dict(te=SOBRE, fi=FI0 * 1.10, cadera=(-86, 8, 6), columna=(-14, 0, 3), pecho=(-16, 0, 2), cabeza=(-52, 16, 8), q=(-.330, .010, .900), li=(.340, .010, .930))),
                 (.55, dict(te=SOBRE + 10 * CINTURA, cadera=(-80, 8, 6), pecho=(-10, 0, 2), cabeza=(-42, 24, 9))),
                 (.66, dict(te=SOBRE, cadera=(-87, 8, 6), pecho=(-16, 0, 2), cabeza=(-54, 34, 10), q=(-.330, .040, .900), li=(.335, .045, .920), puno=.35)),
                 vuelve=False, tarde=dict(cabeza=.025, li=.03, q=.015))
# Por detrás: se quiebra, se dobla y da de cara; la cola queda estirada detrás
LARGA = 90 * suave(-.34, .03, s)
_boca = acto(1.0, G,
             (.10, dict(te=TE0 + 12 * CINTURA, cadera=(-8, -2, 0), columna=(-14, 0, 0), pecho=(-20, 0, 0), cabeza=(-26, 0, 0), q=(-.300, .060, .800), d=(-.40, -.50, .75), li=(.310, .050, .800), puno=0)),
             (.27, dict(te=TE0 + 42 * CINTURA, cadera=(34, 8, 4), columna=(8, 0, 2), pecho=(4, 0, 0), cabeza=(0, 4, 0), q=(-.260, -.200, .800), d=(-.35, -.90, .25), li=(.260, -.240, .820))),
             (.46, dict(te=LARGA, fi=FI0 * .86, cadera=(84, 16, 8), columna=(4, 4, 2), pecho=(-4, 4, 2), cabeza=(40, 20, 0), codo=(-.8, .2, .4), q=(-.310, -.100, .940), li=(.300, -.090, .960), ci=(.8, .2, .5))),
             (.54, dict(cadera=(80, 17, 9), pecho=(-10, 4, 2), cabeza=(28, 26, 0))),
             (.65, dict(te=LARGA, cadera=(85, 18, 9), pecho=(-5, 4, 2), cabeza=(44, 34, 0), q=(-.310, -.080, .930), puno=.35)),
             vuelve=False, tarde=dict(cabeza=.025, li=.025))
morir = tirado(_espaldas, .20, acostada((-.52, .25, .020), (-.52, -.85)))
morir_2 = tirado(_boca, .28, acostada((-.46, -.42, .020), (-.35, -.94)))


if __name__ == "__main__":
    b.sacar(HUESOS, {"quieto-loop": (4, quieto), "guardia-loop": (1.6, guardia), "caminar-loop": (1, caminar), "atacar_1": (23 / 30, atacar_1), "atacar_2": (1.0, atacar_2),
                     "golpeado": (.5, golpeado), "morir": (1, morir), "morir_2": (1, morir_2)}, pesos, isla, pinta,
            paso=PASO * b.escala, imp=importa, dens=detalle, duro=(1, .65, .48))
