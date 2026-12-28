"""El holgh: un gigante sin cabeza. Torso desnudo color bronce viejo, el cuello cortado con un aro de oro torcido alrededor del agujero, brazos con mangas grises y piel en el antebrazo,
guantes y rodilleras de cuero, el faldellín mitad de tela pardo rojiza y mitad de piel gris, el cinto dorado y abultado, la capa hecha jirones y una espada ancha. De su lámina, su ícono y su
dibujo del mapa de 1997. 7k-moderno. GPL-3.0-or-later."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import numpy as np

import criatura as K
import cuerpo
import esqueleto as E
import malla as M
import nativo as N
import pose as _pose
import prendas
from ritmo import Ritmo, Tela, arma_suelta, manos_sueltas
from criatura import curva, elipsoide, rgb, suave, tubo, unidad

_pose._TRONCO[:, 1:] += .016                             # es más ancho que una persona: los brazos lo saben
import movimientos as MV  # noqa: E402
from pose import CAB, giro, mezcla_rot  # noqa: E402

X, Y, Z = np.eye(3)
b = K.Bicho("holgh", escala=1.38)
dos = lambda t, v: {"l-" + t: v, "r-" + t: v}
FICHA = dict(nombre="holgh", origen=dict(caucasian=1), edad=.60, musculo=1.0, peso=.62, proporciones=.8,
             rasgos={"torso-vshape-incr": 1.0, "torso-muscle-pectoral-incr": 1.0, "torso-muscle-dorsi-incr": 1.0, "stomach-tone-incr": 1.0, **dos("upperarm-muscle-incr", 1.0), **dos("upperarm-shoulder-muscle-incr", 1.0),
                     **dos("lowerarm-muscle-incr", 1.0), **dos("lowerleg-muscle-incr", .9)})
c = cuerpo.hacer(FICHA)
h = c.malla
H = {n: i for i, n in enumerate(cuerpo.NOMBRES)}
V, W = h["V"].copy(), h["W"]
de = lambda *q: sum(W[:, H[f"{x}_{l}"]] for x in q for l in "di")
V += h["N"] * (.0120 * de("clavicula", "brazo") + .0090 * de("antebrazo") + .0060 * (W[:, H["pecho"]] + W[:, H["columna"]]) + .0060 * de("pierna"))[:, None]
for l, s in (("d", 1), ("i", -1)):
    w = sum(W[:, H[f"{q}_{l}"]] for q in ("mano", "dedos", "yemas", "pulgar"))
    V += (V - E.MANGO * [s, 1, 1]) * (.24 * w)[:, None]
    w = sum(W[:, H[f"{q}_{l}"]] for q in ("pie", "punta"))
    V += (V - np.array([CAB[f"pie_{l}"][0], CAB[f"pie_{l}"][1], 0])) * (.16 * w)[:, None]
h = dict(h, V=V)
CORTE = .872
CUELLO, RC = np.array([0, -.014, CORTE]), np.array([.0560, .0530])      # el muñón
cz = V[h["T"]].mean(1)[:, 2]
queda = (h["region"] != cuerpo.REGIONES.index("cabeza")) & ~((h["region"] == cuerpo.REGIONES.index("cuello")) & (cz > .845)) & (cz < .90)
torso = prendas.tapar(M.quedan({k: h[k] for k in ("V", "T", "UV", "W")}, queda))
bulto = [tubo([(0, .004, .780), (0, -.002, .815), (0, -.010, .845), CUELLO - [0, 0, .004], CUELLO], [(.074, .060), (.070, .060), (.0585, .0550), RC, RC * .97], 36, (0, -1, 0))]
for s in (-1, 1):
    bulto += [elipsoide((.118 * s, .010, .815), (.040, .042, .044), None, 16), elipsoide((.060 * s, .030, .848), (.052, .030, .024), giro(Y, 24 * s), 16)]      # hombros y trapecios
fina = b.esculpir([torso] + bulto, .0036, 4)

# el agujero del cuello
P = fina["V"]
d = np.hypot(P[:, 0] / (RC[0] * .86), (P[:, 1] - CUELLO[1]) / (RC[1] * .86))
arriba = (P[:, 2] > CORTE - .030) & (d < 1)
P[arriba, 2] -= .075 * np.sqrt(1 - d[arriba] ** 4)
fina["N"] = M.normales(P, fina["T"])
_af = N.Arbol(fina["V"], fina["T"])


def afuera(p, d_):
    """La piel desde un punto de adentro, para ese lado."""
    r = _af.ray_cast(list(map(float, p)), list(map(float, unidad(np.asarray(d_, float)))))[0]
    return None if r is None else np.array(r)


def pano(F, grosor):
    """Una tela gruesa y cerrada: F (filas, columnas, 3) es la cara de afuera; el revés va del otro lado. UV por el largo de los hilos."""
    n, m_ = F.shape[:2]
    du, dv = np.gradient(F, axis=1), np.gradient(F, axis=0)
    nn = unidad(np.cross(du, dv))
    s = np.concatenate([np.zeros((n, 1)), np.cumsum(np.linalg.norm(np.diff(F, axis=1), axis=2), 1)], 1)
    s = s - s[:, m_ // 2:m_ // 2 + 1]
    t = np.concatenate([np.zeros((1, m_)), np.cumsum(np.linalg.norm(np.diff(F, axis=0), axis=2), 0)], 0)
    g = np.broadcast_to(np.asarray(grosor, float), (n, m_))[..., None]
    A, B = F + nn * g / 2, F - nn * g / 2
    V_ = np.concatenate([A.reshape(-1, 3), B.reshape(-1, 3)])
    i = np.arange(n * m_).reshape(n, m_)
    a, b_, c_, d_ = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()
    T = np.concatenate([np.stack([a, b_, c_], 1), np.stack([a, c_, d_], 1)])
    st = np.stack([s.ravel(), t.ravel()], 1)
    corre = np.ptp(s) + .05
    UV = [st[T], st[T[:, ::-1]] * [-1, 1] + [corre, 0]]
    Ts = [T, T[:, ::-1] + n * m_]
    borde = np.concatenate([i[0, :], i[1:, -1], i[-1, -2::-1], i[-2:0:-1, 0]])      # el canto
    sig = np.roll(borde, -1)
    pe = np.linalg.norm(V_[sig] - V_[borde], axis=1)
    x = np.concatenate([[0], np.cumsum(pe)])
    gr = float(np.mean(grosor))
    base = np.array([s.min(), t.max() + .02])
    for j, (p, r) in enumerate(zip(borde, sig)):
        k = n * m_
        Ts.append(np.array([(r, p, p + k), (r, p + k, r + k)]))
        u0, u1 = base + [x[j] * .30, 0], base + [x[j + 1] * .30, 0]
        UV.append(np.array([(u1, u0, u0 + [0, gr]), (u1, u0 + [0, gr], u1 + [0, gr])]))
    col = np.tile(np.arange(m_ - 1), n - 1) >= (m_ - 1) // 2      # cada cara, en dos mitades: entran mejor en la textura
    parte = np.concatenate([col, col, 2 + col, 2 + col, np.full(2 * len(borde), 4)]).astype(int)
    return dict(V=V_, T=np.concatenate(Ts), UV=np.concatenate(UV), parte=parte)


def manga(ejes, radios, grosor, lados=20, arriba=(0, 1, 0)):
    """Un caño corto con espesor, abierto en las dos puntas: puños, rodilleras."""
    C, r = np.array(ejes, float), np.array(radios, float)
    u = lambda a, b: a + (b - a) * min(.003 / max(np.linalg.norm(C[-1] - C[-2]), 1e-6), .4)      # un anillo pegado al borde, para que el canto se vea filoso
    C, r = np.concatenate([C[:-1], [u(C[-1], C[-2])], C[-1:]]), np.concatenate([r[:-1], [u(r[-1], r[-2])], r[-1:]])
    dentro = np.maximum(r - grosor, .004)
    # la oreja del borde no puede girar en el aire: el marco del caño sale del eje, no de la línea que va y vuelve
    eje = unidad(C[-1] - C[0])
    x = unidad(np.cross(eje, arriba))
    y = np.cross(eje, x)
    a = np.linspace(0, 2 * np.pi, lados + 1)
    lado = x * np.cos(a)[:, None] + y * np.sin(a)[:, None]
    F = np.stack([C2 + lado * q for C2, q in zip(np.concatenate([C, C[::-1], C[:1]]), np.concatenate([r, dentro[::-1], r[:1]]))])
    n, m_ = len(F), lados
    i = np.arange((n - 1) * m_).reshape(n - 1, m_)
    T, UV = [], []
    v = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(F[:, 0], axis=0), axis=1))])
    vuelta = 2 * np.pi * r.mean()
    for j in range(n - 1):
        for k in range(m_):
            p, q, s, t = i[j, k], i[j, (k + 1) % m_], i[(j + 1) % (n - 1), (k + 1) % m_], i[(j + 1) % (n - 1), k]
            u0, u1 = k / m_ * vuelta, (k + 1) / m_ * vuelta
            T += [(p, q, s), (p, s, t)]
            UV += [((u0, v[j]), (u1, v[j]), (u1, v[j + 1])), ((u0, v[j]), (u1, v[j + 1]), (u0, v[j + 1]))]
    V, T, UV = F[:-1, :-1].reshape(-1, 3), np.array(T), np.array(UV)
    c0 = V.mean(0)
    a_, b_, c_ = (V[T[:, k]] - c0 for k in range(3))
    if (np.cross(a_, b_) * c_).sum() < 0:
        T, UV = T[:, ::-1].copy(), UV[:, ::-1].copy()
    return dict(V=V, T=T, UV=UV)


# ---------------------------------------------------------------- lo que lleva puesto
HOMBRE = ["cadera", "columna", "pecho", "cuello", "cabeza", "capa", "capa_baja"] + [f"{q}_{l}" for l in "di" for q in ("clavicula", "brazo", "antebrazo", "mano", "dedos", "yemas", "pulgar", "muslo", "pierna", "pie", "punta", "falda_del", "falda_tra")]
HUESOS = {n: E.HUESOS[n][0] for n in HOMBRE} | {"espada": E.ORIGEN["espada"]}
NOM = list(HUESOS)
de_h = np.array([H[n] for n in NOM])


def pesos(V):
    W_, _ = K.pesos_cercanos(h, V)
    r = W_[:, de_h]
    r[:, NOM.index("pecho")] += r[:, NOM.index("cuello")] + r[:, NOM.index("cabeza")]
    r[:, NOM.index("cuello")] = r[:, NOM.index("cabeza")] = 0
    return r / np.maximum(r.sum(1, keepdims=True), 1e-9)


# el aro de oro, torcido, y la medalla
an = np.linspace(0, 2 * np.pi, 31)
aro = np.stack([(RC[0] + .004) * np.cos(an), CUELLO[1] + (RC[1] + .004) * np.sin(an), CUELLO[2] + .001 + .007 * np.sin(an)], 1)
b.sumar(tubo(aro, .0135 * (1 + .10 * np.cos(an * 10)), 8, (0, 0, 1), (False, False)), 1, {"pecho": 1}, 1.5, tris=(1, .30, .09))


def delante(x, z):
    return np.array(_af.ray_cast([x, -.5, z], [0, 1, 0])[0])


m = delante(0, .800)
b.sumar(tubo([m + [0, .004, 0], m + [0, -.004, .001], m + [0, -.0075, .002], m + [0, -.0080, .002]], [.0215, .0225, .0165, .004], 16, (0, 0, 1)), 1, {"pecho": 1}, 1.6, tris=(1, .35, 0))
for s in (-1, 1):
    pts = []
    for q in np.linspace(0, 1, 7):
        x, z = s * (.036 * (1 - q) + .012 * q), (CORTE - .012) * (1 - q) + (m[2] + .015) * q
        pts.append(delante(x, z) + [0, -.0030, 0])
    b.sumar(tubo(pts, [.0036] * 7, 5, (0, 0, 1)), 1, {"pecho": 1}, .9, tris=(1, .5, 0))
# el muñón de la columna, en el fondo del agujero
b.sumar(elipsoide(CUELLO + [0, RC[1] * .30, -.048], (.0125, .0135, .026), None, 9), 2, {"pecho": 1}, 1.4, tris=(1, .5, 0))

# el faldellín: por afuera de las dos piernas, con pliegues que se abren para abajo y el ruedo comido
AR, AB = .612, .330
az = np.random.default_rng(3)
nv, nu = 9, 44
A = np.linspace(0, 2 * np.pi, nu + 1)                      # 0, atrás; pi, adelante
corte = np.interp(A, np.linspace(0, 2 * np.pi, 29), np.concatenate([(q := az.uniform(0, 1, 28)), q[:1]])) * .042 + .020 * (np.arange(nu + 1) % 2) * (np.arange(nu + 1) < nu)
sin_brazos = fina["V"][np.abs(fina["V"][:, 0]) < .185 - .10 * suave(.60, .70, fina["V"][:, 2])]
F = np.zeros((nv, nu + 1, 3))
for i in range(nv):
    t = i / (nv - 1)
    z = AR + (AB - AR) * t
    q = sin_brazos[np.abs(sin_brazos[:, 2] - max(z, .40)) < .014]
    dirs = np.stack([np.sin(A), np.cos(A)], 1)
    r = (q[:, :2] @ dirs.T).max(0)                          # lo que hay que rodear, como un hilo tirante
    pl = np.sin(A * 13 + 1.2 * np.sin(A * 3)) * .55 + np.sin(A * 21 + 2) * .35
    r = r + .012 + .038 * t ** 1.3 + .0125 * suave(.05, .8, t) * pl
    F[i] = np.stack([r * dirs[:, 0], r * dirs[:, 1], z + corte * t ** 3], 1)
F[:, -1] = F[:, 0]


def de_falda(V):
    W_ = np.zeros((len(V), len(H)))
    W_[:, H["cadera"]] = 1
    return prendas.pesos_de_falda(V, W_)[:, de_h]


b.sumar(pano(F, np.linspace(.009, .007, nv)[:, None] * np.ones(nu + 1)), 3, de_falda, (1.0, 1.0, .35, .35, .5), tris=(1, .28, .09))
# el cinto, de oro y abultado
an = np.linspace(0, 2 * np.pi, 37)
cinto = []
for a_ in an[:-1]:
    d_ = np.array([np.sin(a_), np.cos(a_)])
    q = sin_brazos[np.abs(sin_brazos[:, 2] - .615) < .012]
    cinto.append([*(d_ * ((q[:, :2] @ d_).max() + .009)), .615 + .004 * np.sin(a_ * 5)])
cinto = np.array(cinto + cinto[:1])
gordo = .0225 * (1 + .16 * np.abs(np.sin(an * 7.0)) ** .6 + .05 * np.sin(an * 3))
gordo[-1] = gordo[0]
b.sumar(tubo(cinto, np.stack([gordo * .85, gordo * 1.12], 1), 8, (0, 0, 1), (False, False)), 1, {"cadera": .8, "columna": .2}, 1.1, tris=(1, .30, .09))

for l, s in (("d", -1), ("i", 1)):
    ro, to = CAB[f"pierna_{l}"], CAB[f"pie_{l}"]
    eje = unidad(to - ro)
    ce = lambda k: ro + eje * k + [0, .006, 0]

    def ancho(o, e, z, n=16):
        """Cuánto mide el miembro ahí: el más ancho de los rayos."""
        u = unidad(np.cross(e, [0, 1, .01]))
        w = np.cross(e, u)
        rs = []
        for g in np.linspace(0, 2 * np.pi, n, endpoint=False):
            d_ = u * np.cos(g) + w * np.sin(g)
            r = afuera(o, d_)
            if r is not None:
                rs.append(np.linalg.norm(r - o))
        rs = np.array(rs)
        return float(np.percentile(rs[rs < .075], 85))
    # la rodillera de cuero, que se abre como la vuelta de una bota
    ks = (-.040, -.020, .010, .045, .078)
    rr = [ancho(ce(k), eje, k) for k in ks]
    b.sumar(manga([ce(k) for k in ks], [rr[0] + .007, rr[1] + .010, rr[2] + .013, rr[2] + .024, rr[2] + .036], .005, 18), 4, {f"muslo_{l}": .30, f"pierna_{l}": .70}, .9, tris=(1, .28, .09))
    # el puño del guante
    co, mu = CAB[f"antebrazo_{l}"], CAB[f"mano_{l}"]
    ej = unidad(mu - co)
    cm = lambda k: mu + ej * k
    w0 = ancho(cm(-.012), ej, 0)
    b.sumar(manga([cm(k) for k in (.014, -.004, -.026, -.050, -.066)], [w0 + .003, w0 + .006, w0 + .011, w0 + .019, w0 + .024], .0045, 15, (0, 0, 1)), 4, {f"antebrazo_{l}": .75, f"mano_{l}": .25}, .9, tris=(1, .28, .09))


# la capa: nace en los hombros, y el rollo de piel que la sostiene
hu = np.linspace(-1, 1, 27)
arr = np.stack([np.interp(np.abs(hu), (0, .25, .60, 1), (0, .052, .118, .118)) * np.sign(hu), np.interp(np.abs(hu), (0, .25, .60, .8, 1), (.075, .070, .030, -.015, -.058)), np.interp(np.abs(hu), (0, .25, .60, .8, 1), (.862, .862, .858, .856, .832))], 1)


def despegar(P, aire):
    t, w = _af.cercanos(P)
    q = np.einsum("ij,ijk->ik", w, fina["V"][fina["T"][t]])
    n = unidad(np.einsum("ij,ijk->ik", w, fina["N"][fina["T"][t]]))
    s = ((P - q) * n).sum(1)
    return P + n * np.maximum(aire - s, 0)[:, None]


arr = despegar(arr, .010)
nv = 12
jir = np.interp(hu, np.linspace(-1, 1, 17), az.uniform(.0, 1, 17)) * .10 + .05 * (np.arange(27) % 2)
F = np.zeros((nv, 27, 3))
for i, v in enumerate(np.linspace(0, 1, nv) ** 1.15):
    x = hu * (.142 + .120 * v)
    pl = np.sin(hu * 11 + 1.0) * .6 + np.sin(hu * 19 + 3 * hu ** 2) * .35
    esp = np.stack([x, .100 + .030 * np.sin(np.pi * v * .6) + .030 * v - .034 * np.abs(hu) ** 2 * (1 - v) + .024 * suave(0, .7, v) * pl, .850 - (.600 - jir * v ** 2) * v], 1)
    k = suave(.0, .20, v)
    F[i] = arr * (1 - k) + esp * k
    F[i] = despegar(F[i], .012 if v < .75 else .0)
b.sumar(pano(F, .0075), 5, lambda V: _capa(V), (.95, .95, .40, .40, .5), tris=(1, .28, .09))
b.sumar(tubo(arr[1:-1] + [0, 0, .004], .0215 * (1 + .18 * np.sin(np.arange(25) * 2.1)) * np.interp(np.abs(hu[1:-1]), (0, .8, 1), (1, 1, .55)), 7, (0, 0, 1)), 6, lambda V: _capa(V), 1.1, tris=(1, .45, .30))


def _capa(V):
    r = np.zeros((len(V), len(NOM)))
    I = NOM.index
    a, b2 = suave(.850, .740, V[:, 2]), suave(.66, .40, V[:, 2])
    lado = suave(.045, .105, np.abs(V[:, 0])) * (1 - a) * .75
    for l, s in (("d", -1), ("i", 1)):
        r[:, I(f"clavicula_{l}")] = lado * (V[:, 0] * s > 0)
    r[:, I("pecho")] = (1 - a) - lado
    r[:, I("capa")], r[:, I("capa_baja")] = a * (1 - b2), a * b2
    return r


# la espada: ancha, con la guarda blanca de su lámina
O = E.ORIGEN["espada"]
filo = [(.026, .050), (.027, .30), (.033, .46), (.030, .56), (.016, .640), (-.004, .700), (-.018, .630), (-.026, .54), (-.026, .30), (-.026, .050)]
b.sumar(K.hoja(filo, .0070, O, (.002, .36)), 7, {"espada": 1}, 1.1, tris=(1, 1, 1), suelta=True)
b.sumar(tubo([O + [x, 0, .046 + .010 * abs(x / .085) ** 2] for x in np.linspace(-.085, .085, 7)], [(.010, .013), (.0125, .012), (.012, .011), (.013, .013), (.012, .011), (.0125, .012), (.010, .013)], 8, (0, 0, 1), exp=3), 8, {"espada": 1}, 1.0, tris=(1, .5, .25), suelta=True)
b.sumar(tubo([O + [0, 0, z] for z in (-.088, -.080, -.066, -.056, -.050, .0, .040)], [.006, .016, .017, .010, .0115, .0125, .0115], 9, (0, 1, 0)), 9, {"espada": 1}, .9, tris=(1, .4, .25), suelta=True)


# ---------------------------------------------------------------- la piel en la textura
def isla(P, n):
    nom = np.array(NOM)[pesos(P).argmax(1)]
    es = lambda *k: np.isin(nom, k)
    g = 0 + (n[:, 1] > 0).astype(int)
    k = (P[:, 2] > CORTE - .10) & (np.hypot(P[:, 0], P[:, 1] - CUELLO[1]) < RC.max() * .83) & (P[:, 2] < CORTE - .002)
    k &= ((P - CUELLO) * n)[:, :2].sum(1) < .001                    # las paredes del agujero miran para adentro
    g[k] = 9
    for i, l in enumerate("di"):
        sg = -1 if l == "d" else 1
        k = es(f"brazo_{l}", f"antebrazo_{l}", f"clavicula_{l}") & (P[:, 0] * sg > .118)
        g[k] = 40 + 10 * i + (n[k, 1] > 0)
        k = es(f"mano_{l}", f"dedos_{l}", f"yemas_{l}", f"pulgar_{l}")
        g[k] = 42 + 10 * i + (n[k] @ (E.PALMA * [-sg, 1, 1]) > 0)
        k = es(f"muslo_{l}", f"pierna_{l}") & (P[:, 2] < .50)
        g[k] = 44 + 10 * i + (n[k, 1] > 0)
        k = es(f"pie_{l}", f"punta_{l}")
        g[k] = 46 + 10 * i + (n[k, 2] < -.2)
    return g


def importa(V):
    r = 1 + 1.6 * suave(.255, .285, np.abs(V[:, 0])) * (V[:, 2] > .4)
    r = np.maximum(r, 1 + 1.2 * suave(.07, .04, V[:, 2]))
    r = np.maximum(r, 1 + 1.0 * suave(.840, .860, V[:, 2]) * (np.abs(V[:, 0]) < .07))
    return np.where((V[:, 2] > .37) & (V[:, 2] < .58) & (np.abs(V[:, 0]) < .19), .45, r)      # tapado por el faldellín


def detalle(P):
    r = np.where((P[:, 2] > .37) & (P[:, 2] < .56) & (np.abs(P[:, 0]) < .2), .45, 1.0)
    return np.where((P[:, 2] > .66) & (np.abs(P[:, 0]) < .13), 1.2, r)


BRONCE, SOMBRA, ROJO = rgb(.555, .335, .230), rgb(.235, .120, .085), rgb(.47, .205, .145)


def pinta(L):
    P, n = L.P, L.N
    k = L.clase == 0
    m = lambda x, y, q: x * (1 - np.asarray(q)[:, None]) + y * np.asarray(q)[:, None]
    gran, med, chi, fin_ = L.ruido(9, 3, 3), L.ruido(30, 4, 5), L.ruido(110, 4, 9), L.ruido(330, 2, 13)
    x = np.abs(P[:, 0])
    # ------ la piel: poros, venas, vetas y cicatrices
    vena = suave(.045, .010, np.abs(L.ruido(17, 3, 33, (1, 1, .55)) - .5)) * suave(.45, .62, L.ruido(6, 2, 35)) * (1 - .5 * suave(.60, .70, P[:, 2]) * (x < .1))
    mancha = suave(.50, .72, L.ruido(22, 4, 41))
    col = m(BRONCE, SOMBRA, np.clip(.15 + .65 * suave(.62, .30, gran) + .35 * (.5 - med), 0, .8))
    col = m(col, ROJO, .45 * mancha)
    col = col * (.80 + .36 * chi)[:, None] * (.92 + .16 * fin_)[:, None]
    col = m(col, SOMBRA * .8, .35 * vena)
    luz = suave(-.2, .8, n[:, 2])                          # lo de arriba, curtido por el sol, más claro: el pecho del dibujo del mapa
    col = m(col, rgb(.76, .51, .34), .42 * luz * suave(.55, .75, P[:, 2]) * (x < .16))
    hh = (chi - .5) * .0011 + (fin_ - .5) * .0007 + vena * .0016 + (med - .5) * .0022
    for (p0, p1, p2) in (((.075, -.08, .790), (.030, -.10, .745), (-.015, -.10, .705)), ((-.060, -.09, .690), (-.030, -.1, .672), (.004, -.1, .668)), ((-.10, .08, .80), (-.02, .10, .72), (.06, .09, .66)), ((.09, -.05, .720), (.082, -.07, .690), (.070, -.08, .655))):
        q = np.array([p0, p1, p2])
        t = np.linspace(0, 1, 40)[:, None]
        cu = (1 - t) ** 2 * q[0] + 2 * t * (1 - t) * q[1] + t * t * q[2]
        dd = np.full(len(P), 9.0)
        cerca = k & (np.sign(n[:, 1]) == np.sign(q[1, 1])) & (x < .16) & (P[:, 2] > .6)
        z = np.nonzero(cerca)[0]
        e = ((P[z][:, None, [0, 2]] - cu[None][:, :, [0, 2]]) ** 2).sum(-1)
        dd[z] = np.sqrt(e.min(1))
        lar = np.zeros(len(P)); lar[z] = e.argmin(1) / 39
        cic = suave(.0036, .0010, dd + .0024 * np.abs(chi - .5) * 2) * suave(-.02, .15, lar) * suave(1.02, .85, lar)
        hh = hh + .0009 * cic - .0008 * suave(.0085, .0040, dd) * (1 - cic)
        col = m(col, rgb(.78, .52, .42), .50 * cic)
        col = m(col, rgb(.36, .12, .09), .40 * suave(.013, .006, dd) * (1 - cic))
    rug = .60 - .10 * luz + .22 * (chi - .5)
    # ------ el cuello: la carne viva del borde, y el agujero negro
    r = np.hypot(P[:, 0] / RC[0], (P[:, 1] - CUELLO[1]) / RC[1])
    pozo = suave(.90, .80, r) * suave(CORTE - .110, CORTE - .090, P[:, 2]) * k
    hondo = suave(CORTE - .004, CORTE - .055, P[:, 2]) * pozo
    borde = suave(1.45, .95, r) * suave(CORTE - .055, CORTE - .010, P[:, 2]) * (1 - pozo) * k
    col = m(col, rgb(.40, .10, .075) * (.6 + .8 * med)[:, None], .70 * borde)
    col = np.where((pozo > .5)[:, None], m(np.tile(rgb(.34, .045, .035), (len(P), 1)) * (.5 + med)[:, None], np.tile(rgb(.035, .010, .010), (len(P), 1)), hondo), col)
    rug = np.where(pozo > .5, .30, rug)
    hh = hh + borde * (med - .5) * .006 + pozo * (med - .5) * .008
    # ------ las mangas grises hasta el codo, la piel de animal en el antebrazo y el cuero del guante
    fuera = np.zeros(len(P)); ante = np.zeros(len(P)); mano = np.zeros(len(P))
    pelo_d = np.zeros((len(P), 3)); pelo_d[:, 2] = 1
    for s in (-1, 1):
        ho, co, mu = (q * [-s, 1, 1] for q in (E.HOMBRO, E.CODO, E.MUNECA))
        e1, e2 = unidad(co - ho), unidad(mu - co)
        l_ = P[:, 0] * s > .06
        t1 = (P - ho) @ e1
        t2 = (P - co) @ e2
        L2 = np.linalg.norm(mu - co)
        fuera = np.where(l_ & (x > .10) & (P[:, 2] > .45), np.maximum(fuera, suave(.030, .036, t1 + .010 * (med - .5) + .010 * n[:, 2])), fuera)
        ante = np.where(l_ & (P[:, 0] * s > .14) & (P[:, 2] > .45), np.maximum(ante, suave(.010, .018, t2 + .014 * (med - .5)) * (t2 < L2 - .02)), ante)
        mano = np.where(l_ & (P[:, 0] * s > .2) & (P[:, 2] > .45), np.maximum(mano, (t2 > L2 - .045) * 1.0), mano)
        pelo_d[l_ & (x > .10)] = e2
    fuera, ante, mano = fuera * k, ante * k * (1 - mano), mano * k
    arr_ = suave(.0, .42, np.abs(L.ruido(26, 3, 61, (1.6, 1.6, .7)) - .5) * 2)
    tela = rgb(.235, .235, .225) * (.55 + .55 * arr_ + .35 * (chi - .5))[:, None]
    col = m(col, tela, fuera * (1 - ante) * (1 - mano))
    hh = np.where((fuera > .5) & (ante < .5) & (mano < .5), arr_ * .0046 + (fin_ - .5) * .0008, hh)
    rug = np.where((fuera > .5) & (mano < .5), .84, rug)

    def pelambre(dire, claro, oscuro, sem=0, largo=.10):
        """Mechones: ruido estirado a lo largo del pelo."""
        d_ = np.broadcast_to(np.asarray(dire, float), P.shape)
        a = (P * d_).sum(1, keepdims=True)
        Q = P - d_ * a * (1 - largo)
        Q = Q + .010 * (np.stack([L.ruido(20, 2, 70 + sem), L.ruido(20, 2, 71 + sem), L.ruido(20, 2, 72 + sem)], 1) - .5)
        h1, h2 = N.ruido(Q, 95, 3, 73 + sem), N.ruido(Q, 260, 2, 74 + sem)
        mech = suave(.25, .75, .62 * h1 + .38 * h2)
        c_ = oscuro + (claro - oscuro) * np.clip(.15 + .95 * mech * (.6 + .8 * med), 0, 1)[:, None]
        return c_, mech
    cp, mp = pelambre(pelo_d, rgb(.62, .59, .52), rgb(.16, .145, .125), 0)
    col = m(col, cp, ante)
    hh = np.where(ante > .5, mp * .0070, hh)
    rug = np.where(ante > .5, .92, rug)
    cu_ = rgb(.38, .205, .125) * (.55 + .55 * med + .45 * (chi - .5))[:, None]
    grieta = suave(.06, .0, np.abs(L.ruido(60, 3, 81) - .5))
    col = m(col, m(cu_, rgb(.12, .06, .04), .5 * grieta), mano)
    hh = np.where(mano > .5, -.0016 * grieta + (chi - .5) * .0016, hh)
    rug = np.where(mano > .5, .55, rug)
    # los pies, embarrados
    col = m(col, rgb(.24, .17, .11), np.clip(suave(.20, .0, P[:, 2]) * (.25 + .75 * med), 0, .75) * k)
    hueco = suave(.85, .25, L.ao)
    col = col * (1 - .52 * hueco[:, None] * np.array([.80, 1, 1.05]))
    L.color, L.h, L.rug = np.where(k[:, None], col, L.color), np.where(k, hh, 0), np.where(k, np.clip(rug, .2, .95), L.rug)
    tapa = 1 - .45 * hueco[:, None]
    # ------ el oro
    q = L.clase == 1
    v = L.ruido(48, 4, 91)
    ang = np.arctan2(P[:, 0], -(P[:, 1] - CUELLO[1]))
    giro_ = np.sin(ang * 26 + (P[:, 2] - CORTE) * 420) * (P[:, 2] > .84)
    fru = np.sin(np.arctan2(P[:, 0], -P[:, 1]) * 28 + 6 * med) * (P[:, 2] < .66)
    L.color[q] = m(np.tile(rgb(.76, .55, .20), (q.sum(), 1)), np.tile(rgb(.30, .18, .07), (q.sum(), 1)), np.clip(1.5 * (v[q] - .42), 0, .8)) * (.78 + .24 * (giro_ + fru))[q][:, None] * tapa[q]
    L.h[q] = (.0022 * giro_ + .0026 * fru + (v - .5) * .0026)[q]
    dm = np.linalg.norm(P - m_centro, axis=1)
    med_ = q & (dm < .030) & (n[:, 1] < -.2)
    f = np.maximum(suave(.0020, .0008, np.abs(dm - .0135)), suave(.0065, .0045, dm))
    L.h[med_] += .0022 * f[med_]
    L.color[med_] = m(L.color[med_], np.tile(rgb(.42, .05, .04), (med_.sum(), 1)), .9 * suave(.0062, .0048, dm[med_]))
    L.rug[q], L.metal[q] = .30 + .30 * v[q], .72
    q = L.clase == 2
    L.color[q] = m(np.tile(rgb(.80, .70, .52), (q.sum(), 1)), np.tile(rgb(.40, .10, .07), (q.sum(), 1)), np.clip(1.6 * (med[q] - .35), 0, .9))
    L.h[q], L.rug[q] = (chi[q] - .5) * .004, .45
    # ------ el faldellín: a su derecha, tela gruesa pardo rojiza; a su izquierda, piel gris. Y por detrás, al revés
    q = L.clase == 3
    pard = suave(.012, -.012, P[:, 0] * np.where(P[:, 1] < 0, 1, -1) + .010 * (med - .5))
    baja = suave(.44, .33, P[:, 2])
    surco = suave(.30, .70, L.ruido(46, 4, 101, (1, 1, .10)))
    hebra = L.ruido(300, 2, 103, (1, 1, .25))
    ct = m(np.tile(rgb(.50, .225, .165), (len(P), 1)), np.tile(rgb(.23, .085, .065), (len(P), 1)), 1 - surco) * (.75 + .5 * hebra)[:, None]
    ct = m(ct, rgb(.68, .42, .30), .35 * suave(.62, .85, surco) * (1 - baja))
    cg, mg = pelambre((0, 0, 1), rgb(.52, .50, .455), rgb(.115, .105, .095), 10)
    cf = m(cg, ct, pard)
    cf = m(cf, rgb(.20, .14, .09), .60 * baja * (.3 + med))
    L.color[q] = (cf * tapa)[q]
    L.h[q] = np.where(pard > .5, surco * .0068 + (hebra - .5) * .0012, mg * .0080)[q]
    L.rug[q] = .90
    # ------ el cuero de las rodilleras y los puños
    q = L.clase == 4
    L.color[q] = (m(rgb(.47, .245, .145) * (.55 + .55 * med + .45 * (chi - .5))[:, None], rgb(.12, .06, .04), .55 * grieta) * tapa)[q]
    L.h[q], L.rug[q] = (-.0012 * grieta + (chi - .5) * .0014 + (med - .5) * .0010)[q], .50
    # ------ la capa: arriba, piel color paja; abajo, tela roja oscura y gastada, con el ruedo deshilachado
    q = L.clase == 5
    cap = suave(.660, .760, P[:, 2] + .11 * (med - .5) + .035 * (gran - .5))
    cy, my = pelambre((0, .12, .99), rgb(.76, .60, .36), rgb(.27, .165, .085), 20)
    cr = m(np.tile(rgb(.42, .115, .080), (len(P), 1)), np.tile(rgb(.19, .070, .050), (len(P), 1)), 1 - surco) * (.70 + .6 * hebra)[:, None]
    cr = m(cr, rgb(.60, .45, .25), .62 * suave(.44, .28, P[:, 2] + .10 * (med - .5)))
    cr = m(cr, rgb(.16, .11, .07), .50 * suave(.60, .75, L.ruido(13, 3, 107)))
    L.color[q] = (m(cr, cy, cap) * tapa)[q]
    L.h[q] = np.where(cap > .5, my * .0085, surco * .0058 + (hebra - .5) * .0014)[q]
    L.rug[q] = .92
    q = L.clase == 6
    cy, my = pelambre((.2, .55, -.80), rgb(.82, .67, .42), rgb(.30, .19, .10), 30)
    L.color[q], L.h[q], L.rug[q] = (cy * tapa)[q], my[q] * .0095, .92
    # ------ la espada
    v = L.ruido(55, 5, 41)
    q = L.clase == 7
    L.color[q] = rgb(.54, .53, .51) * (.62 + .55 * v[q])[:, None]
    L.color[q] = np.where((v[q] < .38)[:, None], L.color[q] * .62 + rgb(.36, .20, .11) * .22, L.color[q])
    xx = P[q, 0] - O[0]
    L.color[q] = m(L.color[q], np.tile(rgb(.82, .83, .85), (q.sum(), 1)), .8 * suave(.0185, .0235, np.abs(xx)))
    L.h[q] = -.0022 * suave(.0075, .0045, np.abs(xx)) * suave(.56, .50, P[q, 2] - O[2]) + (v[q] - .5) * .0010
    L.rug[q], L.metal[q] = .33 + .28 * v[q], .48
    q = L.clase == 8
    L.color[q], L.rug[q], L.metal[q], L.h[q] = rgb(.80, .79, .74) * (.65 + .5 * v[q])[:, None], .35, .5, (v[q] - .5) * .0018
    q = L.clase == 9
    f = np.sin((P[q, 2] * 2 * np.pi / .0105) + np.arctan2(P[q, 1], P[q, 0] - O[0]))
    L.color[q], L.h[q], L.rug[q] = rgb(.24, .13, .08) * (.7 + .3 * f + .4 * (v[q] - .5))[:, None], .0013 * f, .65


m_centro = m + [0, -.0078, .002]


# ---------------------------------------------------------------- los movimientos: los de las personas, con otro peso
onda = lambda f, k=0.0: np.sin(2 * np.pi * (f + k))


def cerrar(P_, vuelo=2.0, lado=0.0, acostado=0.0, tirada=None):
    for d_ in (P_.R, P_.h, P_.esc):
        d_.pop("escudo", None)
    for d_ in (P_.R, P_.h):
        d_.pop("capa", None), d_.pop("capa_baja", None)
    P_.capa(vuelo, lado, acostado)
    if vuelo > 25:                                        # volando, la punta sigue subiendo
        P_.hijo("capa_baja", R_abs=P_.R["capa"] @ giro(X, vuelo * .35) @ giro(Y, lado * .5))
    # la capa se dobla contra el suelo, no lo atraviesa
    for n, q in (("capa", (0, .125, .560)), ("capa_baja", (0, .165, .240))):
        base_ = P_.R[n]
        for g in range(0, int(150 - 125 * acostado), 5):
            P_.R[n] = giro(P_.R["pecho"] @ X, g) @ base_
            if P_.punto(n, q)[2] > .022:
                break
        if n == "capa":
            P_.hijo("capa_baja", R_abs=giro(P_.R["pecho"] @ X, g * .6) @ P_.R["capa_baja"])
    P_.cerrar()
    r = K.de_pose(P_, HOMBRE + ["espada"])
    if tirada:
        R, lugar, k = tirada
        D = r["espada"]
        r["espada"] = K.matriz(mezcla_rot(D[:3, :3], R, k), O, (D[:3, :3] @ O + D[:3, 3]) * (1 - k) + np.array(lugar) * k + [0, 0, .24 * np.sin(np.pi * k)])
    return r


def quieto(f, t):
    p = MV.lleva("arma", 1)(f * 4, 4)
    r = onda(2 * f, .1)
    p.brazo_mango("d", p.punto("pecho", np.array([-.262, -.115, .578]) + [.003 * r, 0, .005 * r]), (-.75, .55, -.45), (-.32, -.92, -.16 + .03 * onda(f)))
    p.espada_en_mano(True, inclina=0)
    MV.brazo_colgando(p, "i", 7 + 2 * r, 17 + r, 26 + 3 * onda(f, .2), cruza=.02)
    p.mano("i", .55 + .12 * onda(f, .4))
    return cerrar(p, 5 + 2.5 * onda(f, .3), 2.5 * onda(f, .1))


def caminar(f, t):
    p = MV.lleva("arma", "anda")(f, 1)
    a = onda(f, .25)
    p.brazo_mango("d", p.punto("pecho", (-.258, -.118 + .050 * a, .592 - .010 * abs(a))), (-.75, .55, -.45), (-.26, -.92, -.10 + .22 * a))
    p.espada_en_mano(True, inclina=0)
    return cerrar(p, 21 + 6 * onda(2 * f, .1), 6 * onda(f, .15))


# la pelea, como en 1997. Las dos primeras claves de cada cosa son la guardia: todo sale de ahí y vuelve ahí
_M, _H, _F = np.array([-.245, -.235, .600]), np.array([.16, -.86, .42]), np.array([-.2, -.4, -1])
_PD, _PI = np.array([-.130, .085, 0]), np.array([.115, -.085, 0])
_IZQ = np.array([.215, -.235, .615])
_TELAS = {}


def _de_pie(P, pos, inclina, tuerce, pd=(0, 0, 0), ad=0.0, pi=(0, 0, 0), ai=0.0, ladea=0.0, hombro=(2, 4, 2, 4)):
    P.tronco(pos=pos, cadera=(inclina * .32, tuerce * .36, ladea * .4), columna=(inclina * .33, tuerce * .30, ladea * .3), pecho=(inclina * .35, tuerce * .34, ladea * .3), cabeza=(0, 0, 0), mirada=.8)
    P.hombro("d", *hombro[:2]), P.hombro("i", *hombro[2:])
    P.pierna("d", _PD + pd, ad, -30, rodilla=(-.5, -1, .1))
    P.pierna("i", _PI + pi, ai, 14, rodilla=(.3, -1, .1))


def _armas(P, puno, hoja, filo, izq, codo=(-.8, .5, -.3), codo_i=(.8, .4, -.4), palma=(-.6, .1, -.6), abre=.5):
    P.brazo_mango("d", puno, codo, hoja)
    z = P.espada_en_mano(True, inclina=0)
    f = np.asarray(filo, float)
    x = unidad(f - z * (f @ z))
    P.R["espada"] = np.stack([x, np.cross(z, x), z], 1)
    P.brazo("i", izq, codo_i, palma=palma)
    P.mano("i", abre)


def _viste(nombre, cuerpo, dura, lado=lambda t: 0.0, espaldas=False, **k):
    """El cuerpo, y la capa que lo sigue por su cuenta."""
    def f(f_, t):
        if nombre not in _TELAS:
            _TELAS[nombre] = Tela(cuerpo, dura, _pose, **k)
        P = cuerpo(t)
        e = float(suave(.18, .50, t)) if espaldas else 0.0
        P.faldas(1.0, e)
        _TELAS[nombre](P, t, lado(t), e)
        P.cerrar()
        return K.de_pose(P, HOMBRE + ["espada"])
    f.__doc__ = cuerpo.__doc__
    return dura, f


def _guardia(t):
    """Medio agachado y de costado, la espada adelante a la altura de la cintura y la otra mano abierta."""
    f = t / 1.6
    r = onda(f)
    P = _pose.Pose()
    _de_pie(P, (.010 * r, .012 * np.cos(2 * np.pi * f) - .012, -.060 - .008 * r), 15 + 2 * r, -20 + 1.5 * onda(f, .1))
    _armas(P, _M + [0, -.004 * r, .010 * onda(f, -.1)], _H + [.02 * r, 0, .05 * onda(f, -.12)], _F, _IZQ + [0, .006 * r, .010 * onda(f, .1)], abre=.5 + .08 * r)
    return P


def _estocada(t):
    """Lleva la espada baja y atrás, con la otra mano adelante; pasa el peso y la tira de abajo hacia adelante hasta quedar estirado, con la hoja a la altura de la cintura."""
    g = 5 / 12
    t = t if t < .60 else .60 + (t - .60) * .35 / (.8333 - .60)
    c = Ritmo(t)
    P = _pose.Pose()
    _de_pie(P, c((0, (0, 0, -.060)), (.20, (0, .075, -.085)), (g, (0, -.050, -.140)), (.49, (0, -.070, -.160)), (.62, (0, -.064, -.155)), (.95, (0, 0, -.060))),
            c((0, 15), (.20, 4), (g, 22), (.50, 30), (.64, 28), (.95, 15)), c((0, -20), (.22, -62), (g, 26), (.50, 38), (.64, 34), (.95, -20)),
            ad=c((0, 0), (.20, 0), (g, 36), (.50, 42), (.66, 38), (.88, 0), (.95, 0)),
            pi=c((0, (0, 0, 0)), (.16, (0, 0, .015)), (.28, (0, -.065, .055)), (.375, (0, -.125, 0)), (.66, (0, -.125, 0)), (.78, (0, -.06, .03)), (.90, (0, 0, 0)), (.95, (0, 0, 0))), ai=c((0, 0), (.16, 0), (.28, -14), (.385, 0), (.95, 0)),
            hombro=(2, c((0, 4), (.22, -14), (g, 22), (.50, 26), (.95, 4)), 2, c((0, 4), (.22, 20), (g, -8), (.95, 4))))
    _armas(P, c((0, _M), (.10, (-.310, -.060, .540)), (.22, (-.330, .185, .560)), (.31, (-.300, -.080, .490)), (g, (-.085, -.275, .500)), (.50, (-.030, -.310, .490)), (.64, (-.035, -.298, .485)), (.80, (-.16, -.36, .60)), (.95, _M)),
           c((0, _H), (.10, (-.30, -.55, -.20)), (.22, (-.42, .80, -.42)), (.29, (-.60, .20, -.62)), (.35, (-.45, -.75, -.42)), (g, (.02, -1, -.30)), (.50, (.16, -1, -.27)), (.64, (.14, -1, -.27)), (.95, _H)),
           c((0, _F), (.22, (-.3, -.3, -1)), (.35, (.8, -.6, -.3)), (g, (.9, 0, -.4)), (.64, (.8, 0, -.6)), (.95, _F)),
           c((0, _IZQ), (.21, (.120, -.430, .690)), (.31, (.240, -.270, .640)), (g, (.330, .010, .610)), (.52, (.345, .090, .650)), (.66, (.330, .060, .640)), (.95, _IZQ)), codo=c((0, (-.8, .5, -.3)), (.22, (-.7, .5, .4)), (g, (-.7, .2, -.6)), (.95, (-.8, .5, -.3))))
    return P


def _mandoble(t):
    """La levanta bien atrás por encima del hombro, con el otro brazo cruzado, y la descarga con todo el cuerpo hasta el suelo; la capa le cae sobre la espalda."""
    g = 7 / 12
    t = t if t < .72 else .72 + (t - .72) * .43 / (1.0 - .72)
    c = Ritmo(t)
    P = _pose.Pose()
    _de_pie(P, c((0, (0, 0, -.060)), (.12, (0, .015, -.080)), (.36, (0, .070, .000)), (.44, (0, .040, -.010)), (g, (0, -.090, -.155)), (.67, (0, -.105, -.195)), (.82, (0, -.097, -.185)), (1.15, (0, 0, -.060))),
            c((0, 15), (.12, 19), (.37, -26), (.45, -16), (g, 46), (.68, 72), (.84, 67), (1.15, 15)), c((0, -20), (.38, -58), (.46, -38), (g, 16), (.68, 28), (.84, 25), (1.15, -20)),
            ad=c((0, 0), (.20, 0), (.38, 12), (g, 38), (.68, 44), (.84, 40), (1.06, 0), (1.15, 0)),
            pi=c((0, (0, 0, 0)), (.20, (0, 0, .01)), (.36, (0, -.03, .085)), (.51, (0, -.125, 0)), (.84, (0, -.125, 0)), (.96, (0, -.06, .03)), (1.08, (0, 0, 0)), (1.15, (0, 0, 0))), ai=c((0, 0), (.20, 6), (.37, -14), (.52, 0), (1.15, 0)),
            hombro=(c((0, 2), (.37, 26), (g, 6), (1.15, 2)), c((0, 4), (.37, -10), (g, 22), (1.15, 4)), 2, c((0, 4), (.36, 18), (g, 0), (1.15, 4))))
    _armas(P, c((0, _M), (.12, (-.290, -.230, .720)), (.26, (-.300, .000, .960)), (.38, (-.225, .120, 1.085)), (.46, (-.170, -.080, 1.110)), (.52, (-.110, -.300, .900)), (g, (-.070, -.285, .520)), (.66, (-.020, -.275, .400)), (.84, (-.022, -.272, .405)), (1.0, (-.15, -.33, .52)), (1.15, _M)),
           c((0, _H), (.12, (-.10, -.35, .95)), (.26, (-.20, .55, .85)), (.38, (-.05, .95, -.15)), (.46, (-.02, .60, .80)), (.52, (.02, -.65, .70)), (g, (.05, -1, -.34)), (.66, (.10, -1, -.40)), (.84, (.10, -1, -.39)), (1.15, _H)),
           c((0, _F), (.12, (-.2, -.9, -.3)), (.26, (0, -.7, .7)), (.38, (0, .2, 1)), (.46, (0, -.7, .7)), (.53, (0, -.8, -.6)), (g, (0, 0, -1)), (.84, (0, .3, -1)), (1.15, _F)),
           c((0, _IZQ), (.20, (.170, -.330, .760)), (.37, (.030, -.310, .840)), (.47, (.120, -.330, .780)), (g, (.310, -.120, .560)), (.68, (.340, -.020, .540)), (.86, (.330, -.04, .54)), (1.15, _IZQ)),
           codo=c((0, (-.8, .5, -.3)), (.36, (-.9, .1, .4)), (g, (-.7, .2, -.5)), (1.15, (-.8, .5, -.3))))
    return P


def _golpeado(t):
    """Recibe con el pecho, pesado: se le van los hombros para atrás y la espada baja; el pie de atrás aguanta."""
    c = Ritmo(t)
    k, z = c((0, 0), (.09, 1), (.25, .42), (.38, -.10), (.5, 0)), c((0, 0), (.14, 1), (.29, .3), (.42, -.12), (.5, 0))
    P = _pose.Pose()
    _de_pie(P, (0, .055 * k, -.060 - .035 * c((0, 0), (.18, 1), (.5, 0))), 15 - 30 * k, -20 - 16 * k, pi=(0, 0, .015 * max(k, 0)), ai=-12 * max(k, 0), ladea=6 * k)
    _armas(P, _M + np.array([-.045, .055, -.015]) * z, _H + np.array([-.30, .05, -.35]) * z, _F, _IZQ + np.array([.05, .03, .16]) * z, abre=.5 - .3 * max(z, 0))
    return P


def _de_cara(t):
    """De atrás: se arquea, cae de rodillas y se va de frente; la espada le resbala de la mano y la capa lo tapa."""
    c = Ritmo(t)
    baja = CAB["cadera"][2]
    P = _pose.Pose()
    P.tronco(pos=c((0, (0, 0, -.060)), (.12, (0, -.055, -.040)), (.36, (0, -.125, -.215)), (.48, (0, -.15, -.235)), (.64, (0, -.22, -baja + .168)), (.73, (0, -.22, -baja + .182)), (.84, (0, -.22, -baja + .168)), (1.1, (0, -.22, -baja + .166))),
             cadera=(c((0, 5), (.12, -10), (.36, 12), (.50, 38), (.64, 90), (.74, 85), (.86, 88), (1.1, 88)), c((0, -7), (.6, 10), (1.1, 10)), 0), columna=(c((0, 5), (.12, -16), (.38, 8), (.52, 16), (.66, 0), (1.1, 1)), c((0, -6), (.6, 0), (1.1, 0)), 0),
             pecho=(c((0, 5), (.13, -20), (.38, 10), (.52, 14), (.66, -4), (.80, 0), (1.1, 0)), c((0, -7), (.6, 0), (1.1, 0)), 0), cabeza=(80, 0, 0), mirada=.3)
    P.hombro("d", 8), P.hombro("i", 8)
    P.pierna("d", _PD + c((0, (0, 0, 0)), (.20, (0, 0, .01)), (.40, (0, .10, .03)), (.64, (-.01, .27, .085)), (1.1, (-.01, .28, .080))), c((0, 0), (.20, 30), (.40, 82), (.64, 126), (1.1, 128)), -14, rodilla=(-.25, -1, -.5))
    P.pierna("i", _PI + c((0, (0, 0, 0)), (.08, (0, 0, .02)), (.21, (0, -.03, 0)), (.34, (0, .11, .06)), (.47, (0, .26, .04)), (.66, (.02, .40, .085)), (1.1, (.02, .41, .080))), c((0, 0), (.21, 6), (.34, 62), (.47, 92), (.66, 128), (1.1, 130)), 12, rodilla=(.25, -1, -.5))
    k = c((0, 0), (.14, 1), (1.1, 1))
    _armas(P, _M + np.array([-.06, .06, .12]) * k, _H + np.array([-.35, .0, -.2]) * k, _F, _IZQ + np.array([.07, .05, .20]) * k)
    hd, hi = P.punto("pecho", CAB["brazo_d"]), P.punto("pecho", CAB["brazo_i"])
    manos_sueltas(_pose, P, t, .14, .32, hd + c((0, (-.20, -.18, .10)), (.18, (-.22, -.18, .16)), (.38, (-.12, -.28, -.16)), (.64, (-.23, -.12, -.09)), (1.1, (-.24, -.11, -.09))),
                  hi + c((0, (.20, -.18, .10)), (.18, (.22, -.18, .16)), (.40, (.10, -.28, -.18)), (.66, (.13, -.25, -.09)), (1.1, (.13, -.24, -.09))), palma=(0, -.2, -1), polo=(1, .2, .6), piso=.060)
    arma_suelta(P, np.eye(3), t, .17, .56, (-.40, -.52, .020), (.42, -1, 0), (-1, -.42, 0), alto=.06)
    return P


def _de_espaldas(t):
    """Da un paso atrás que no lo aguanta, gira y cae de espaldas con los brazos abiertos; la espada se le va de la mano."""
    c = Ritmo(t)
    baja = CAB["cadera"][2]
    P = _pose.Pose()
    P.tronco(pos=c((0, (0, 0, -.060)), (.13, (.01, .07, -.030)), (.32, (.03, .17, -.150)), (.55, (.05, .29, -baja + .116)), (.65, (.05, .30, -baja + .136)), (.77, (.05, .30, -baja + .114)), (1.1, (.05, .30, -baja + .112))),
             cadera=(c((0, 5), (.13, -12), (.34, -32), (.55, -88), (.65, -80), (.78, -84), (1.1, -83)), c((0, -7), (.20, 14), (.55, 22), (1.1, 24)), 0), columna=(c((0, 5), (.14, -14), (.55, 5), (.67, 1), (.80, 4), (1.1, 4)), c((0, -6), (.3, 0), (1.1, 0)), c((0, 0), (.55, 7), (1.1, 7))),
             pecho=(c((0, 5), (.14, -18), (.40, 6), (.55, 3), (.67, -2), (.82, 3), (1.1, 3)), c((0, -7), (.3, 0), (1.1, 0)), 0), cabeza=(-80, 0, 0), mirada=.3)
    P.hombro("d", 8), P.hombro("i", 8)
    # el pie izquierdo da el paso atrás; el derecho queda y la pierna se estira
    P.pierna("d", _PD + c((0, (0, 0, 0)), (.24, (0, 0, 0)), (.40, (-.01, -.14, .03)), (.58, (-.03, -.29, .03)), (.68, (-.05, -.30, 0)), (1.1, (-.05, -.30, 0))), c((0, 0), (.24, 0), (.44, -18), (.68, -34), (.86, -40), (1.1, -40)), -26, rodilla=(-.5, -.5, 1))
    P.pierna("i", _PI + c((0, (0, 0, 0)), (.10, (0, .06, .06)), (.21, (.01, .22, 0)), (.32, (.02, .20, .03)), (.50, (.05, -.08, .14)), (.66, (.06, -.17, 0)), (1.1, (.06, -.17, 0))), c((0, 0), (.10, 14), (.21, 0), (.34, 20), (.50, -30), (.68, -56), (1.1, -60)), 22, rodilla=(.4, -.5, 1))
    k = c((0, 0), (.14, 1), (1.1, 1))
    _armas(P, _M + np.array([-.08, .04, .16]) * k, _H + np.array([-.5, .2, .1]) * k, _F, _IZQ + np.array([.08, .02, .24]) * k)
    hd, hi = P.punto("pecho", CAB["brazo_d"]), P.punto("pecho", CAB["brazo_i"])
    manos_sueltas(_pose, P, t, .12, .28, hd + c((0, (-.20, -.18, .10)), (.18, (-.24, -.16, .18)), (.38, (-.25, -.08, .24)), (.58, (-.30, .12, -.09)), (.67, (-.30, .12, -.05)), (.80, (-.30, .13, -.09)), (1.1, (-.30, .13, -.09))),
                  hi + c((0, (.20, -.18, .10)), (.20, (.22, -.18, .20)), (.40, (.25, -.12, .22)), (.62, (.30, -.10, -.09)), (.71, (.30, -.10, -.05)), (.84, (.30, -.11, -.09)), (1.1, (.30, -.11, -.09))), piso=.055)
    arma_suelta(P, np.eye(3), t, .16, .60, (-.46, .02, .020), (-.75, -1, 0), (-1, .75, 0), alto=.12)
    return P


if __name__ == "__main__":
    b.sacar(HUESOS, {"quieto-loop": (4, quieto), "caminar-loop": (1, caminar), "guardia-loop": _viste("guardia", _guardia, 1.6, gira=True, calma=0),
                     "atacar_1": _viste("estocada", _estocada, .8333333, lado=lambda t: 9 * np.sin(2 * np.pi * t / .8333333)), "atacar_2": _viste("mandoble", _mandoble, 1.0, lado=lambda t: 6 * np.sin(2 * np.pi * t)),
                     "golpeado": _viste("golpeado", _golpeado, .5, calma=.2), "morir": _viste("de espaldas", _de_espaldas, 1.0, calma=0, espaldas=True), "morir_2": _viste("de cara", _de_cara, 1.1, calma=0, peso=11)}, pesos, isla, pinta,
            paso=.75 * b.escala, imp=importa, dens=detalle)
