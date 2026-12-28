"""La figura de Isis: la persona de isis_base.py, estilizada como en la lámina de 1997, puesta en vuelo y vestida. De acá salen la pose en que se modela todo, sus huesos, y la
falda, que se mide sobre las piernas: por eso se le adivinan la cadera y las rodillas. Lo usa isis.py.

Mira a -Y; su izquierda (_i) es +X; el origen queda en el pecho bajo. Nunca se guarda ni se muestra sin ropa. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import os
import pathlib
import sys

import numpy as np

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "personas"))
import esqueleto as E  # noqa: E402

sys.path.remove(str(AQUI.parent / "personas"))
import cielo as C  # noqa: E402
import isis_cara as Q  # noqa: E402
import thor_taller as TT  # noqa: E402
from cielo import M, curva, suave, unidad  # noqa: E402

A = lambda *v: np.array(v, float)
sin, cos, pi = np.sin, np.cos, math.pi
TALLA = 1.955
B = np.load(os.environ.get("ISIS_BASE", AQUI.parents[1] / ".sk/unidades/isis_base.npz"))
NOM = B["nombres"].tolist()
DEDOS = ("pulg", "indi", "mayo", "anul", "meni")
CAB = {n: np.array(a, float) for n, (a, b, p) in E.HUESOS.items()} | dict(zip(B["de_nudo"].tolist(), B["nudos"]))
OJO = np.array([B["ojo_V"][B["ojo_V"][:, 0] * s > 0] for s in (1, -1)])      # los dos ojos, y (x, z) de su centro: de ahí se miden el kohl y las cejas
OJO_XZ = np.abs((OJO.min(1) + OJO.max(1)) / 2).mean(0)[[0, 2]]
BOCA = float(B["boca"][0, 1])                                 # a qué alto se juntan los labios
PADRE = {n: p for n, (a, b, p) in E.HUESOS.items()} | {f"{d}{j}_{l}": f"{d}{j - 1}_{l}" if j > 1 else f"mano_{l}" for l in "di" for d in DEDOS for j in (1, 2, 3)}


def figura(P):
    """De la persona a la diosa, igual para el cuerpo y los huesos: piernas más largas, hombros y cintura de mujer, cuello largo y la cabeza algo más chica."""
    P = np.array(P, float)
    s, x, z = np.sign(P[..., 0]), np.abs(P[..., 0]), P[..., 2]
    brazo = suave(.125, .165, x) * (z > .50)
    hombro = np.maximum(suave(.045, .115, x) * suave(.60, .74, z), brazo)
    bulto = lambda c, a: np.exp(-((z - c) / a) ** 2)
    Q = P.copy()
    Q[..., 0] = P[..., 0] * (1 + (1 - brazo) * (-.09 * bulto(.645, .055) + .045 * bulto(.520, .055))) - s * .0115 * hombro
    Q[..., 2] = np.where(z < .56, .56 + (z - .56) * 1.085, z)
    k = suave(.845, .885, z) * (1 - brazo)
    c = A(0, -.012, .868)
    Q = Q + (c - Q) * (.075 * k)[..., None]
    Q[..., 2] += .011 * suave(.825, .880, z) * (1 - brazo)
    return Q


CAB = {n: figura(p) for n, p in CAB.items()}


def rot(e, g):
    e, a = unidad(A(*e)), math.radians(g)
    K = np.array([[0, -e[2], e[1]], [e[2], 0, -e[0]], [-e[1], e[0], 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


def marco(d0, p0, d1, p1):
    """El giro que lleva la dirección d0 a d1, y lo que miraba para p0, a p1."""
    f = lambda d, p: (lambda a, b: np.stack([a, b, np.cross(a, b)], 1))(unidad(d), unidad(p - unidad(d) * (unidad(d) @ p)))
    return f(np.asarray(d1, float), np.asarray(p1, float)) @ f(d0, p0).T


# ---------------------------------------------------------------- las posturas que se probaron (borradores: SILUETA=a, b, c o d). Quedó la d
PAL = {"d": E.PALMA, "i": E.PALMA * [-1, 1, 1]}
SILUETAS = {
    # de pie en el aire, como la lámina: la cadera cargada a un lado y una rodilla que asoma
    "a": dict(todo=(3, 0, 0), cadera=(0, 5, -3), columna=(-3, -2, 0), pecho=(-6, -5, 5), cuello=(2, 2, -3), cabeza=(8, 5, -9),
              muslo_i=(-20, 5, -4), pierna_i=(16, 6, -4), pie_i=(58, 3, 0), muslo_d=(3, -8, 3), pierna_d=(13, -6, 3), pie_d=(66, -3, 0)),
    # la misma, que avanza: el pecho adelante, las piernas largas hacia atrás, y una rodilla recogida
    "b": dict(todo=(8, 0, 0), cadera=(0, 10, -8), columna=(-6, -1, -2), pecho=(-13, -8, 8), cuello=(-8, 1, -2), cabeza=(-9, 5, -8),
              muslo_i=(-34, 1, -10), pierna_i=(30, 12, -8), pie_i=(74, 6, 0), muslo_d=(8, -4, 6), pierna_d=(26, 4, 4), pie_d=(76, 2, 0)),
    # la que quedó: como la lámina, con las dos piernas juntas, que se van para atrás en una sola curva. Con una rodilla recogida, la falda parecía dos caños
    "d": dict(todo=(7, 0, 0), cadera=(0, 9, -7), columna=(-5, -1, -1), pecho=(-12, -9, 6), cuello=(-7, 1, -1), cabeza=(-13, 2, 0),
              muslo_i=(-21, 9, -5), pierna_i=(21, 7, -5), pie_i=(92, 4, 0), muslo_d=(-9, -5, 1), pierna_d=(25, -6, -2), pie_d=(96, -3, 0)),
    # a medio camino de la del mapa: sentada en el aire, con las piernas de costado
    "c": dict(todo=(4, 0, 0), cadera=(-6, 6, -10), columna=(-6, -2, 4), pecho=(-9, -5, 10), cuello=(0, 2, -2), cabeza=(6, 5, -10),
              muslo_i=(-52, 8, -8), pierna_i=(38, 9, -8), pie_i=(80, 3, 0), muslo_d=(-26, -6, 2), pierna_d=(42, -4, 2), pie_d=(84, -3, 0)),
}
BRAZOS = {     # hacia dónde van el brazo, el antebrazo y la mano, y para dónde mira la palma. Distintos: la derecha ofrece, la izquierda se posa en el aire
    "i": ((1, -.10, -.52), (1, -.72, .10), (1, -.42, -.12), (.10, -.52, -.85)),
    "d": ((-1, -.26, -.22), (-1, -.78, .62), (-1, -.40, .34), (-.05, -.90, -.35)),
}
#        cuánto se dobla cada nudillo, y cuánto se abre el dedo (hacia el índice, positivo)
GESTO = {"i": dict(pulg=(6, 4, 8, -10), indi=(-16, 0, 4, 9), mayo=(-2, 10, 8, 1), anul=(5, 17, 13, -5), meni=(-12, 9, 8, -13)),
         "d": dict(pulg=(2, 6, 10, -14), indi=(-20, -4, 0, 6), mayo=(-2, 14, 12, 0), anul=(8, 20, 16, -3), meni=(0, 12, 10, -9))}


def posar(cual):
    q, R, H = SILUETAS[cual], {}, {}
    G = rot((1, 0, 0), q["todo"][0])
    gira = lambda g: rot((0, 0, 1), g[2]) @ rot((0, 1, 0), g[1]) @ rot((1, 0, 0), g[0])
    va = {n: G @ gira(g) for n, g in q.items() if n != "todo"}
    for l, L in (("i", 1), ("d", -1)):
        b, a, m, p = BRAZOS[l]
        d0 = unidad(CAB[f"mayo1_{l}"] - CAB[f"mano_{l}"])
        va[f"clavicula_{l}"] = va["pecho"] @ rot((0, 1, 0), -L * (3 + 9 * (l == "d")))
        va[f"brazo_{l}"] = marco(CAB[f"antebrazo_{l}"] - CAB[f"brazo_{l}"], A(0, 1, 0), b, A(0, .75, -.65))
        va[f"mano_{l}"] = marco(d0, PAL[l], m, p)
        e0 = CAB[f"mano_{l}"] - CAB[f"antebrazo_{l}"]
        # el antebrazo gira la mitad de lo que gira la palma: si no, la muñeca se estrangula
        va[f"antebrazo_{l}"] = marco(e0, PAL[l], a, unidad(np.asarray(p, float)) * .75 + unidad(marco(e0, PAL[l], a, va[f"brazo_{l}"] @ PAL[l]) @ PAL[l]) * .5)
        for d in DEDOS:
            eje = unidad(np.cross(d0, PAL[l])) if d != "pulg" else unidad(np.cross(CAB[f"pulg3_{l}"] - CAB[f"pulg1_{l}"], PAL[l] + d0 * .3))
            g = GESTO[l][d]
            previo = va[f"mano_{l}"]
            for j in (1, 2, 3):
                giro = rot(eje, g[j - 1]) @ (rot(PAL[l], (1 if l == "d" else -1) * g[3]) if j == 1 else np.eye(3))
                previo = va[f"{d}{j}_{l}"] = previo @ giro
    for n in CAB:
        p = PADRE[n]
        R[n] = va.get(n, R[p] if p else np.eye(3))
        H[n] = H[p] + R[p] @ (CAB[n] - CAB[p]) if p else CAB[n]
    return R, H


CUAL = os.environ.get("SILUETA", "d")
R, H = posar(CUAL)
CENTRO = A(0, .01, .66)
listo = lambda P: (np.asarray(P, float) - CENTRO) * TALLA
hueso_en = lambda n: listo(H[n])


def llevar(V, W):
    """De la persona parada (ya estilizada) a la pose, con los pesos de cada punto."""
    r = np.zeros_like(V)
    for j, n in enumerate(NOM):
        w = W[:, j:j + 1]
        if w.any():
            r += w * ((V - CAB[n]) @ R[n].T + H[n])
    return listo(r)


def rigido(n):
    """Lo que va pegado a un hueso, dicho sobre la persona parada y sin estilizar."""
    return lambda P: listo((figura(P) - CAB[n]) @ R[n].T + H[n])


# ---------------------------------------------------------------- el cuerpo
V0, T, UV, W, isla = (B[k] for k in ("V", "T", "UV", "W", "isla"))
W = W / W.sum(1, keepdims=True)
j_ = lambda *h: W[:, [i for i, n in enumerate(NOM) if n.rsplit("_", 1)[0].rstrip("123") in h]].sum(1)
z0, x0 = V0[:, 2], np.abs(V0[:, 0])
del_brazo = j_("brazo", "antebrazo", "mano", *DEDOS)
VR = figura(V0)
_N = M.normales(VR, T)
# las clavículas, el hombro, los tendones del cuello y los huesos de las manos: se exagera lo que ya tiene, sin ponerle músculos
_de = suave(.80, .82, z0) * suave(.868, .850, z0) * 1.5 + 1.25 * suave(.13, .17, x0) * (z0 > .5) + .5 * j_("mano", *DEDOS)
VR, _ = TT.esculpir(VR, T, _N, np.clip(_de, 0, 1.6) * .55, vueltas=22, tope=.006)
VP = llevar(VR, W)
NP = M.normales(VP, T)


def fina():
    """Lo que se ve del cuerpo, afinado dos veces y con la cara tallada: la piel del juego sale de acá. V en la pose; W, los pesos y, al final, dónde estaba en la persona parada."""
    F, U, I = Q.cuadros(T, UV, isla, B["caras"])
    z, m = z0[F], V0[F].mean(1)
    ve = ~((z.max(1) < .795) & (z.min(1) > .062) & (del_brazo[F].mean(1) < .3)) & (I >= 0)
    ve &= ~((m[:, 2] > .975) | (m[:, 2] > .885) & (m[:, 1] > -.012))      # debajo de la peluca
    F, U, I = F[ve], U[ve], I[ve]
    us, F = np.unique(F, return_inverse=True)
    F = F.reshape(-1, 4)
    X = np.concatenate([V0, VR - figura(V0), W], 1)[us]
    X, F, U, I, filo = Q.fondo(X, F, U, I, B["boca"])
    X, F, U, I, filo = Q.afinar(X, F, U, I, filo)
    t1, u1, i1 = Q.triangulos(F, U, I)
    n1 = len(X)                                              # la segunda vuelta deja primero, y ya en su lugar, los puntos de la primera
    X, F, U, I, filo = Q.afinar(X, F, U, I, filo)
    t, u, i = Q.triangulos(F, U, I)
    v0, mas, w = X[:, :3], X[:, 3:6], X[:, 6:]
    w = w / w.sum(1, keepdims=True)
    v0, parpado = Q.tallar(v0, t, i, B)
    V = llevar(figura(v0) + mas, w)
    g = dict(V=V, T=t, UV=u, W=np.concatenate([w, v0], 1), N=M.normales(V, t))
    return parpado, g, dict(V=V[:n1], T=t1, UV=u1, W=g["W"][:n1], N=g["N"][:n1])


PARPADO, FINA, MEDIA = fina()                                         # la grande, de la que se saca el relieve, y la de una sola vuelta, pareja, de la que sale la del juego


def cerca_de(P, k=5):
    """Los pesos y el lugar de los puntos del cuerpo más cercanos, para que lo que va encima se mueva igual. P en la persona parada."""
    r = np.zeros((len(P), W.shape[1]))
    for i in range(0, len(P), 400):
        d = np.linalg.norm(P[i:i + 400, None] - VR[None], axis=-1)
        j = np.argpartition(d, k, 1)[:, :k]
        w = 1 / (np.take_along_axis(d, j, 1) + 1e-3) ** 2
        r[i:i + 400] = (W[j] * (w / w.sum(1, keepdims=True))[..., None]).sum(1)
    return r


def apoyo(q, ang):
    """El radio de la envolvente convexa de esos puntos (n, 2), en esos ángulos."""
    h = (q @ np.stack([sin(ang), cos(ang)])).max(0)
    d = cos(ang[:, None] - ang[None])
    return np.min(np.where(d > .08, h[None] / np.maximum(d, .08), 9), 1)


def lisa(q, n):
    k = np.hanning(2 * n + 3)[1:-1]
    return np.array([np.convolve(np.pad(c, n, "reflect", reflect_type="odd"), k / k.sum(), "valid") for c in q.T]).T


def corpino(nu=60, nv=96, alto=.812, bajo=.545):
    """El cuerpo del vestido: tieso, de una pieza, va de un bulto al otro sin marcar nada. (nu, nv, 3) en la pose, y sus pesos."""
    ang = np.linspace(0, 2 * pi, nv, endpoint=False)          # 0 es atrás
    zs = np.linspace(alto, bajo, nu)
    tronco = (j_("brazo", "antebrazo", "mano", *DEDOS) < .20) & (np.abs(VR[:, 0]) < .135)
    r, c = [], []
    for z in zs:
        q = VR[tronco & (np.abs(VR[:, 2] - z) < .010)][:, :2]
        m = A(0, (q[:, 1].min() + q[:, 1].max()) / 2)
        r.append(apoyo(q - m, ang))
        c.append(m)
    r, c = lisa(np.array(r), 9), lisa(np.array(c), 9)
    r = r + .0075
    P = np.stack([c[:, :1] + sin(ang) * r, c[:, 1:] + cos(ang) * r, np.repeat(zs[:, None], nv, 1)], -1)
    w = cerca_de(P.reshape(-1, 3), 24)
    return llevar(P.reshape(-1, 3), w).reshape(P.shape), w.reshape(nu, nv, -1)


VC, WC = corpino()


# ---------------------------------------------------------------- la tela que cae
def _ejes(z):
    """A ese alto de la persona parada, por dónde van las dos piernas en la pose, y para dónde baja la falda."""
    f = lambda q: np.mean([llevar_en(q, l) for l in "id"], 0)
    a, b = f(z + .02), f(z - .02)
    return f(z), unidad(b - a)


def llevar_en(z, l):
    s = 1 if l == "i" else -1
    p = figura(A(s * np.interp(z, [.04, .295, .53, .60], [.110, .087, .064, .05]), np.interp(z, [.04, .295, .53, .6], [-.008, -.017, .002, .0]), z))
    k = [("cadera", suave(.48, .56, z)), (f"muslo_{l}", (1 - suave(.48, .56, z)) * suave(.27, .32, z)), (f"pierna_{l}", 1 - suave(.27, .32, z))]
    return listo(sum(w * (R[n] @ (p - CAB[n]) + H[n]) for n, w in k))


_azar = np.random.default_rng(23)
#         los paños grandes: a qué ángulo caen, a qué altura empiezan, qué ancho tienen y cuánto salen. Ninguno igual a otro, y casi todos para atrás, que es de donde tira el aire
PANIOS = [(g + _azar.uniform(-9, 9), _azar.uniform(.30, .58), _azar.uniform(8, 16), _azar.uniform(.034, .074)) for g in (4, 34, 58, 88, 116, 146, 212, 244, 268, 300, 328)]
FINOS = [(g + _azar.uniform(-7, 7), _azar.uniform(.30, .78), _azar.uniform(3.0, 6.5), _azar.uniform(.004, .017)) for g in range(0, 360, 13)]
RODILLA = .455                                               # a qué altura de la falda cae la rodilla que asoma
#         los pliegues que nacen de la rodilla de adelante y se abren hacia abajo: para qué lado, cuánto se abren y cuánto salen
RAYOS = [(-1, 88, .013), (-1, 52, .017), (-1, 21, .012), (1, 14, .010), (1, 44, .018), (1, 79, .012)]
PIERNAS, COLA = 78, 18                                       # filas: las que van por las piernas, y las que siguen


def falda(alto=.600, bajo=.085, nv=240):
    """La falda: una sola, larga y ceñida, que baja por las dos piernas juntas, se abre en los tobillos y termina en una cola corta que se va para atrás. Las piernas se doblan en la
    rodilla, pero la tela no: el eje es una curva larga y suave, y alrededor va la envolvente de las piernas, tensa también a lo largo. Por eso no se quiebra, y por eso nunca la
    cruza un pie. (filas, nv, 3); el ángulo 0 es atrás, y va hacia su izquierda."""
    piernas = (del_brazo < .1) & (z0 < .66)
    a = np.linspace(0, 2 * pi, nv, endpoint=False)
    medios = np.array([_ejes(z)[0] for z in np.linspace(alto, bajo, PIERNAS)])
    medios = lisa(lisa(medios, 17), 13)
    lar = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(medios, axis=0), axis=1))])
    medios = np.stack([np.interp(np.linspace(0, lar[-1], PIERNAS), lar, medios[:, k]) for k in range(3)], 1)
    t = unidad(np.gradient(medios, axis=0))
    l = unidad(A(1, 0, 0) - t * t[:, :1])
    h = np.cross(t, l)
    h = h * np.sign(h[:, 1:2])
    marcos = np.stack([l, h, t], 1)
    # cuánto sale la pierna a cada altura y ángulo: cada punto, en la rebanada que le toca
    q = VP[piernas]
    paso = lar[-1] / (PIERNAS - 1)
    radios = np.zeros((PIERNAS, nv))
    for i in range(PIERNAS):
        d = q - medios[i]
        k = np.abs(d @ t[i]) < paso * 1.6
        k &= np.linalg.norm(d, axis=1) < .75
        radios[i] = apoyo(np.stack([d[k] @ l[i], d[k] @ h[i]], 1), a)
    piel = radios
    vuelta_ = lambda r, n: lisa(np.concatenate([r[:, -n - 9:], r, r[:, :n + 9]], 1).T, n).T[:, n + 9:-n - 9]
    for _ in range(14):                                      # tensa: se alisa y se vuelve a apoyar, hasta que nada la quiebra
        radios = np.maximum(piel, vuelta_(lisa(radios, 11), 9))
    radios = vuelta_(lisa(radios, 7), 7)
    radios = radios + np.maximum(piel - radios, 0).max() * suave(.0, .30, np.linspace(0, 1, PIERNAS))[:, None]
    radios = np.maximum(radios, piel)
    atras = .5 + .5 * cos(a)
    P = np.zeros((PIERNAS + COLA, nv, 3))
    g = np.degrees(a)
    en_ = lambda d, an: np.exp(-(d / an) ** 2)
    for i in range(PIERNAS + COLA):
        j = min(i, PIERNAS - 1)
        (l_, h_, t_), c, r = marcos[j], medios[j], radios[j]
        s, mas = i / (PIERNAS - 1), max(i - PIERNAS + 1, 0) / COLA
        vuelo = suave(.44, 1.10, s)
        # hacia abajo se abre: apenas adelante, más a los costados y atrás
        rr = r + .009 + vuelo ** 1.6 * (.030 + .060 * atras + .016 * np.abs(sin(a))) + mas * (.026 + .056 * atras)
        # en la corva la tela queda floja, y hace una bolsa que cae en dos o tres arrugas blandas
        rr = rr + .020 * atras ** 2 * en_(s - RODILLA - .03, .16) + .007 * atras ** 2 * en_(s - .43, .10) * sin((s - .43) * 62 + .9 * sin(a))
        izq = en_(g - 92, 46)
        rr = rr + izq * suave(.42, 1.12, s) ** 1.6 * (.026 + .012 * cos((g - 78) / 34 * 2 * pi)) + izq * mas * .010
        for (g0, s0, an, sale), corre in [(q_, 15) for q_ in PANIOS] + [(q_, 9) for q_ in FINOS]:
            g1 = g0 - corre * sin(math.radians(g0)) * suave(.3, 1.1, s) + 3.5 * sin(s * 5 + g0)      # y se corren para atrás, sin ir derechos
            d = (g - g1 + 180) % 360 - 180
            k = suave(s0, s0 + .55, s)
            if k > 0:
                an = an * (.75 + .50 * k)                    # se abren hacia el ruedo
                rr = rr + sale * k * (en_(d, an) - .32 * en_(np.abs(d) - 1.55 * an, .6 * an))
        # los que nacen de la rodilla
        for lado, abre, sale in RAYOS:
            u = s - RODILLA
            if u > -.02:
                d = (g - (182 + lado * (6 + abre * (u / .5) ** .72 if u > 0 else 6)) + 180) % 360 - 180
                rr = rr + sale * suave(-.02, .10, u) * suave(.62, .28, u) * en_(d, 5.5 + 13 * max(u, 0))
        # lo que tira de la tela: arrugas que van de una cadera a la rodilla de adelante, y se pierden
        for u0, sube, sale in ((.17, .10, .0060), (.25, .13, .0072), (.33, .12, .0065)):
            x = (g - 178) / 90
            u = u0 + sube * x * .8 + .045 * x * x
            rr = rr + sale * en_(s - u, .022) * np.exp(-(x / .85) ** 4)
        largo = mas * (.062 + .100 * atras ** 1.5) * TALLA * .5 * 1.6
        baja = unidad(t_ * .75 + A(0, .45, -.55))
        P[i] = c + l_ * (sin(a) * rr)[:, None] + h_ * (cos(a) * rr)[:, None] + baja * np.broadcast_to(largo, a.shape)[:, None]
    return P
