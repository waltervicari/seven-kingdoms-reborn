"""Broosken (HOBGLOB): un gigante sin cara, todo pelo, que camina bamboleándose y ataca tirándose encima. El pelo largo y pardo cae en mechones encimados que terminan
en punta, como en la lámina de la enciclopedia y en el dibujo del mapa; de adentro sólo asoman dos ojos rojos, las garras y los pies. Es del color de la paja de su
guarida. Cada mechón es una tira con su recorte: hay ocho dibujados. Lo corre construir.sh. 7k-moderno. GPL-3.0-or-later."""
import math
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bichos as B
from ritmo import Ritmo, curva as ritmo
from bichos import Masa, Mano, Parte, Pose, color, elipsoide, giro, mezcla, pasa, ruido, suave, tubo, unidad, v3

J = dict(_escala=1.3, cadera=v3(0, .030, .620), cintura=v3(0, .025, .720), pecho=v3(0, .010, .820), cuello=v3(0, -.040, 1.050), cabeza=v3(0, -.075, 1.100), coronilla=v3(0, -.085, 1.320),
         clavicula=v3(-.030, 0, 1.040), hombro=v3(-.225, .010, 1.020), codo=v3(-.375, .040, .840), muneca=v3(-.455, -.045, .660), nudillo=v3(-.478, -.085, .600),
         ingle=v3(-.105, .030, .600), rodilla=v3(-.135, -.030, .345), tobillo=v3(-.135, .035, .085), bola=v3(-.142, -.090, .030), punta=v3(-.146, -.170, .020))
HUESOS = B.articulaciones(J)
MD, MI = Mano(J, "d", (1, -.2, .2), .065), Mano(J, "i", (1, -.2, .2), .065)
OJOS = [v3(sg * .040, -.184, 1.190) for sg in (-1, 1)]


def lado(q, sg):
    return np.asarray(q, float) * [-sg, 1, 1]


def esculpir():
    m = Masa((-.66, -.36, -.008), (.66, .30, 1.36), .0052)
    p = "pelo"
    m.mas(tubo([v3(0, .035, .560), v3(0, .030, .680), v3(0, .015, .840), v3(0, .010, .960), v3(0, -.010, 1.040)], [.135, .165, .195, .185, .125], 20, (v3(0, 1, 0), .74)), "columna", p, .05)
    m.mas(elipsoide(v3(0, .050, .960), (.250, .125, .130)), "pecho", p, .06)
    m.mas(elipsoide(v3(0, .030, .610), (.165, .125, .090)), "cadera", p, .05)
    # la cabeza: un cono de pelo que sale de los hombros, sin cuello
    m.mas(tubo([v3(0, .010, 1.040), v3(0, -.045, 1.130), v3(0, -.075, 1.215), v3(0, -.070, 1.285)], [.135, .118, .096, .050], 14), "cabeza", p, .05)
    for o in OJOS:
        m.menos(elipsoide(o + [0, -.004, 0], (.028, .036, .022)), .012, "hueco")
        m.mas(tubo([o * [.3, 1, 1] + [0, -.006, .022], o + [0, -.002, .029], o * [1.8, .86, 1] + [0, 0, .020]], [.012, .016, .010], 8), "cabeza", p, .014)
    for l, sg in (("d", -1), ("i", 1)):
        h, c, u, n = (lado(J[x], sg) for x in ("hombro", "codo", "muneca", "nudillo"))
        m.mas(tubo([h * [.55, 1, 1], h, h * .5 + c * .5], [.100, .108, .090], 10), f"brazo_{l}", p, .05)
        m.mas(tubo([h * .5 + c * .5, c], [.090, .076], 5), f"brazo_{l}", p, .04)
        m.mas(tubo([c, c * .5 + u * .5, u], [.076, .070, .050], 8), f"antebrazo_{l}", p, .04)
        B.mano(m, MD if l == "d" else MI, (18, 26, 24), ancho=.078, gordo=.0150, dedos=.100, una=.046, pulgar=(48, 16), abre=16, dorso=.024, mat="cuero")
        i, k, t, b = (lado(J[x], sg) for x in ("ingle", "rodilla", "tobillo", "bola"))
        m.mas(tubo([i + [0, 0, .02], i * .5 + k * .5, k], [.112, .100, .082], 10), f"muslo_{l}", p, .05)
        m.mas(tubo([k, k * .5 + t * .5, t + [0, 0, .02]], [.082, .084, .070], 10), f"pierna_{l}", p, .04)
        B.pata_con_garras(m, J, l, (.090, .104, .098, .080), .0200, .040, abre=15, mat="cuero", talon=.050, alto=.036, k=.030)
    return m


# ---------------------------------------------------------------- los mechones
VARIANTES = 8


def placas():
    """Donde se dibujan los ocho mechones distintos: cada uno en su tira."""
    V, T, st = [], [], []
    for k in range(VARIANTES):
        n = len(V)
        V += [v3(k * .1 + x * .064, 0, -y * .20) for y in (0, 1) for x in (0, 1)]
        st += [[x, y, k] for y in (0, 1) for x in (0, 1)]
        T += [(n, n + 1, n + 3), (n, n + 3, n + 2)]
    V, T, st = np.array(V), np.array(T), np.array(st, float)
    return dict(V=V, T=T, N=np.tile(v3(0, -1, 0), (len(V), 1)), UV=V[T][:, :, [0, 2]], ST=st[T])


def pinta_placa(L):
    u, v, k = L.st[:, 0], L.st[:, 1], np.round(L.st[:, 2]).astype(int)
    alto, luz, alfa = np.full(len(u), -.1), np.zeros(len(u)), np.zeros(len(u))
    for q in range(VARIANTES):
        az = np.random.default_rng(100 + q)
        e = k == q
        puntas = [(.5 + az.uniform(-.12, .12), .88 + .12 * az.uniform()), (az.uniform(.16, .36), az.uniform(.62, .86)), (az.uniform(.64, .84), az.uniform(.62, .86))]
        for i in range(30):
            x0 = .06 + .88 * (i + az.uniform(-.4, .4)) / 29
            a, largo = min(puntas, key=lambda p: abs(p[0] - x0) + az.uniform(0, .25))
            largo *= az.uniform(.80, 1.0)
            junta = az.uniform(.62, .95)
            x = x0 + (a - x0) * junta * suave(.15, 1.05, v[e] / largo) + .016 * np.sin(v[e] * az.uniform(5, 13) + az.uniform(0, 6))
            w = az.uniform(.026, .048) * (1 - suave(.45, 1.0, v[e] / largo) * .90)
            d = np.abs(u[e] - x) / w
            h = np.where((d < 1) & (v[e] < largo), np.sqrt(np.clip(1 - d * d, 0, 1)) + az.uniform(0, .8), -.1)
            sube = h > alto[e]
            alto[e] = np.where(sube, h, alto[e])
            luz[e] = np.where(sube, az.uniform(.55, 1.15), luz[e])
            alfa[e] = np.maximum(alfa[e], np.clip((1.15 - d) * 4, 0, 1) * (v[e] < largo))
    n = ruido(np.stack([u * .5 + k * 3, v * .06, k * 1.7], 1), 60, 3, 2)
    raiz, punta = color("#2a1c14"), color("#b3946c")
    c = mezcla(raiz, color("#6f5136"), suave(.0, .45, v))
    c = mezcla(c, punta, suave(.40, 1.0, v) * .75)
    L.color = c * (np.clip(luz, .5, 1.2) * (.55 + .55 * np.clip(alto, 0, 1.4) / 1.4) * (.75 + .5 * n))[:, None]
    L.h = np.clip(alto, 0, 1.8) * .0022
    L.rug = .62 + .12 * n
    L.alfa = alfa
    L.ao = np.clip(.45 + .55 * suave(0, .5, v), 0, 1)


def semillas(m, fino):
    """Dónde nace cada mechón, repartidos parejo, y en un orden que sirve también con menos: los primeros ya cubren todo."""
    V, T = fino["V"], fino["T"]
    az = np.random.default_rng(77)
    a = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
    k = az.choice(len(T), 16000, p=a / a.sum())
    r = az.uniform(size=(len(k), 2))
    r = np.where(r.sum(1, keepdims=True) > 1, 1 - r, r)
    w = np.stack([1 - r.sum(1), r[:, 0], r[:, 1]], 1)
    P = np.einsum("ij,ijk->ik", w, V[T[k]])
    Nn = unidad(np.einsum("ij,ijk->ik", w, fino["N"][T[k]]))
    ds = m.cerca_de(P, 4)
    ok = ds["pelo"] < ds.get("cuero", np.ones(len(P))) - .006
    ok &= P[:, 2] > .055
    ok &= np.min([np.linalg.norm((P - o) * [1, .6, 1.25], axis=1) for o in OJOS], 0) > .027
    ok &= ~((np.abs(P[:, 0]) < .040) & (P[:, 1] < -.10) & (np.abs(P[:, 2] - OJOS[0][2] + .004) < .030))       # el entrecejo
    P, Nn = P[ok], Nn[ok]
    # cada uno, lo más lejos posible de los que ya están; donde se ve más, más tupido
    denso = 1 + .55 * suave(1.03, 1.10, P[:, 2]) + .25 * suave(.9, 1.0, P[:, 2])
    d = np.full(len(P), 9.0)
    orden, i = [], 0
    for _ in range(1900):
        orden.append(i)
        d = np.minimum(d, np.linalg.norm(P - P[i], axis=1))
        i = int((d * denso).argmax())
    return P[orden], Nn[orden]


def mechones(m, P, Nn, cuantos, ancho, largo, tramos, UV4, semilla=5):
    """Las tiras: V, T, UV, N, W, tono y oclusión. UV4[k] = las cuatro puntas de cada placa en la textura (arriba izquierda, arriba derecha, abajo izquierda, abajo derecha)."""
    az = np.random.default_rng(semilla)
    azar = az.uniform(size=(len(P), 8))[:cuantos]
    P, Nn = P[:cuantos], Nn[:cuantos]
    x, y, z = P.T
    cabeza = suave(1.06, 1.13, z)
    brazo = suave(.25, .34, np.abs(x)) * suave(.60, .66, z)
    pierna = suave(.58, .48, z)
    # para abajo, y un poco para afuera; en la cabeza se abre desde la coronilla
    cae = np.stack([np.sign(x) * .10 + (azar[:, 0] - .5) * .42, (azar[:, 1] - .5) * .34, -np.ones(len(P))], 1)
    cae += Nn * np.array([1, 1, 0]) * (.30 + .5 * suave(.3, .9, Nn[:, 2]))[:, None]
    br = np.stack([np.sign(x) * .55, -.18 * np.ones(len(P)), -.85 * np.ones(len(P))], 1)
    cae = cae + br * brazo[:, None]
    # la cara queda abierta: a los lados de los ojos el pelo se corre para afuera
    cara = suave(.13, .05, np.min([np.linalg.norm((P - o) * [1, .7, 1], axis=1) for o in OJOS], 0)) * (Nn[:, 1] < .1)
    cae[:, 0] += np.sign(x) * cara * .55 * (z > 1.17)
    d = unidad(cae - Nn * ((cae * Nn).sum(1) * .92)[:, None])
    s = unidad(np.cross(d, Nn))
    n = np.cross(s, d)
    L = largo * (.165 + .035 * cabeza + .060 * brazo - .030 * pierna) * (.72 + .56 * azar[:, 2]) * (1 - .55 * cara)
    L = np.minimum(L, np.maximum((z - .012) / np.maximum(-d[:, 2], .3) * .98, .03))                      # no se meten en el suelo
    for o in OJOS:                                               # el que nace arriba de un ojo termina antes de taparlo
        k = (np.abs(P[:, 0] + d[:, 0] * .05 - o[0]) < .046 + .3 * ancho * .02) & (P[:, 1] < -.05) & (z > o[2] + .012)
        L = np.where(k, np.minimum(L, np.maximum((z - o[2] - .020) / np.maximum(-d[:, 2], .3) * .84, .022)), L)
    w = ancho * (.056 + .010 * (1 - cabeza)) * (.75 + .5 * azar[:, 3]) * (1 - .35 * cara)
    alza = .010 + .022 * azar[:, 4]
    for o in OJOS:                                               # y ninguno cruza por delante de un ojo
        for v in np.linspace(1, .15, 18):
            c = P + d * (L * v)[:, None] - v3(0, 0, .16) * (L * v * v)[:, None]
            k = (np.abs(c[:, 0] - o[0]) < .017 + w * .42) & (np.abs(c[:, 2] - o[2]) < .017) & (c[:, 1] < -.10)
            L = np.where(k, np.maximum(L * v * .93, .015), L)
    V, Nv, st, quien = [], [], [], []
    vs = np.linspace(0, 1, tramos + 1)
    for v in vs:
        baja = np.stack([np.zeros(len(P)), np.zeros(len(P)), -np.ones(len(P))], 1) * (L * .16 * v * v)[:, None]
        c = P - Nn * .004 + d * (L * v)[:, None] + n * (alza * math.sin(min(v * 1.5, 1) * math.pi / 2) + .004)[:, None] + baja * (z > .1)[:, None]
        c[:, 2] = np.maximum(c[:, 2], .006)
        for e in (-.5, .5):
            V.append(c + s * (e * w * (1 - .25 * v))[:, None])
            Nv.append(unidad(Nn * .75 + n * .35 + s * e * .55 + d * .20 * v + v3(0, 0, .10)))
            st.append(np.stack([np.full(len(P), e + .5), np.full(len(P), v)], 1))
    k, f = len(P), 2 * (tramos + 1)
    V, Nv, st = (np.stack(a, 1).reshape(-1, a[0].shape[1]) for a in (V, Nv, st))
    var = np.minimum((azar[:, 5] * VARIANTES).astype(int), VARIANTES - 1)
    espejo = azar[:, 6] > .5
    vv = np.repeat(var, f)
    a = np.where(np.repeat(espejo, f), 1 - st[:, 0], st[:, 0])[:, None]
    b = st[:, 1:2]
    q = UV4[vv]
    uv = (q[:, 0] * (1 - a) + q[:, 1] * a) * (1 - b) + (q[:, 2] * (1 - a) + q[:, 3] * a) * b
    T = []
    for i in range(tramos):
        o = np.arange(k) * f + 2 * i
        T += [np.stack([o, o + 1, o + 3], 1), np.stack([o, o + 3, o + 2], 1)]
    T = np.concatenate(T)
    # el tono: vetas grandes en el cuerpo, y cada mechón el suyo; por debajo, más oscuro
    vet = ruido(P * [1, 1, .5], 7, 3, 3)
    tono = (.50 + .72 * vet + .62 * (azar[:, 7] - .4)) * (1 + .22 * suave(-.2, .7, Nn[:, 2])) * (1 - .20 * suave(.5, .1, z)) * (1 - .35 * cara)
    r = dict(V=V, T=T, UV=uv[T], N=Nv, tono=np.repeat(np.clip(tono, .25, 1.6) / 2, f))
    raiz, punta = m.pesos(P, NOMBRES_, .05), m.pesos(V.reshape(k, f, 3)[:, -2:].mean(1), NOMBRES_, .05)
    r["W"] = np.concatenate([(raiz * (1 - .45 * v) + punta * .45 * v)[:, None] for v in np.repeat(vs, 2)], 1).reshape(-1, raiz.shape[1])
    return r


NOMBRES_ = ["raiz"] + list(HUESOS)


def pinta_cuerpo(L):
    P, z = L.P, L.P[:, 2]
    n, n3 = ruido(P, 14, 4, 1), ruido(P, 120, 3, 2)
    d = np.stack([np.sign(P[:, 0]) * .15 + 0 * z, 0 * z, -np.ones(len(z))], 1)
    pelo, pelo2 = B.pelaje(P, d, 300, .07, 4), B.pelaje(P, d, 90, .10, 6)
    c = mezcla(color("#271a12"), color("#6b4d33"), np.clip(.15 + pelo * .5 + pelo2 * .5 + (n - .5), 0, 1))
    L.pon(1, c * (.45 + .6 * pelo)[:, None], .74)
    L.h += (pelo - .5) * .004 + (pelo2 - .5) * .010
    k = L.m("cuero")
    f1, f2, _ = B.celdas(P, 70, 5)
    a = suave(.14, 0, f2 - f1)
    L.pon(k, mezcla(color("#4b382c"), color("#1a1210"), np.clip(a * .7 + suave(.5, .8, n), 0, 1)) * (.7 + .6 * n3)[:, None], .52)
    L.h += k * (-(pelo - .5) * .004 - (pelo2 - .5) * .010 - a * .0016 + (n3 - .5) * .0012)
    L.pon(L.m("una"), mezcla(color("#8c7a5e"), color("#1d1612"), suave(.3, .65, ruido(P, 30, 3, 8))), .33)
    cerca = np.min([np.linalg.norm(P - o, axis=1) for o in OJOS], 0)
    L.pon(suave(.045, .025, cerca), color("#0d0705"), .7)
    L.pon(suave(.10, 0, z + (n - .5) * .08) * .5, color("#47351f"), .85)


def pinta_ojo(L):
    d = np.min([np.linalg.norm(L.P - (o + [0, -.0165, .002]), axis=1) for o in OJOS], 0)
    L.pon(1, mezcla(mezcla(color("#8c0d04"), color("#ee1c08"), suave(.0145, .0100, d)), color("#ff7a2a"), suave(.0068, .0025, d)), .15)


def ojos():
    V, T, Nv = [], [], []
    for o in OJOS:
        c, r, n = o + [0, -.004, 0], .0128, len(V)
        for i in range(5):
            for j in range(10):
                a, b = math.pi / 2 * i / 4, 2 * math.pi * j / 10
                e = v3(math.sin(a) * math.cos(b), -math.cos(a), math.sin(a) * math.sin(b) * .8)
                V.append(c + r * e)
                Nv.append(unidad(e))
        for i in range(4):
            for j in range(10):
                q = [n + i * 10 + j, n + i * 10 + (j + 1) % 10, n + i * 10 + 10 + (j + 1) % 10, n + i * 10 + 10 + j]
                T += [(q[0], q[2], q[1])] * (i > 0) + [(q[0], q[3], q[2])]
    V, T, Nv = np.array(V), np.array(T), np.array(Nv)
    us, inv = np.unique(T, return_inverse=True)
    V, Nv, T = V[us], Nv[us], inv.reshape(-1, 3)
    if (np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]) * Nv[T[:, 0]]).sum() < 0:
        T = T[:, ::-1]
    return dict(V=V, T=T, N=Nv, UV=V[T][:, :, [0, 2]])


# ---------------------------------------------------------------- los movimientos
BOLA = {l: J["bola"] * (v3(1, 1, 1) if l == "d" else v3(-1, 1, 1)) for l in "di"}


def tronco(p, baja, lean, tuerce=0, ladea=0, y=0, x=0, cabeza=None):
    p.corre("cadera", x, y, -baja)
    p.gira("cadera", lean * .35, ladea, tuerce * .4)
    p.gira("columna", lean * .30, -ladea * .7, tuerce * .3)
    p.gira("pecho", lean * .35, -ladea * .5, tuerce * .3)
    k = lean * .8 if cabeza is None else cabeza
    p.gira("cuello", -k * .5)
    p.gira("cabeza", -k * .5)


def quieto(f, t):
    p, w = Pose(HUESOS), 2 * math.pi * f
    a, b = math.sin(2 * w), math.sin(2 * w + .8)
    tronco(p, .030 + .008 * a, 13 + 2 * b, 4 * math.sin(w), 2.5 * math.sin(w), .01, .018 * math.sin(w), cabeza=8)
    p.gira("cabeza", -3 + 2 * a, 3 * math.sin(w), pasa(f, (0, 0), (.15, 20), (.40, 22), (.58, -18), (.85, -20), (1, 0)))
    for l, s in (("d", 1), ("i", -1)):
        p.gira(f"clavicula_{l}", 0, s * (3 * b), 0)
        p.brazo(l, (-s * (.375 + .012 * b), -.110 + .012 * math.sin(w) * s, .555 + .010 * a), (-.6, 1, -.1))
        p.gira(f"mano_{l}", -8 + 4 * b, s * 14, 0)
    p.pata("d", BOLA["d"] + [-.02, .040, 0], 0, abre=16)
    p.pata("i", BOLA["i"] + [.02, -.040, 0], 0, abre=12)
    return p


PASO = 1.10


def caminar(f, t):
    p, w = Pose(HUESOS), 2 * math.pi * f
    # pesado: se hamaca de un lado al otro y revolea los brazos
    tronco(p, .062 + .026 * math.cos(2 * w + .5), 19 + 3 * math.cos(2 * w), 14 * math.cos(w), 6 * math.sin(w), .02, .030 * math.sin(w), cabeza=14)
    p.gira("cabeza", -7 + 3 * math.cos(2 * w + 1), -4 * math.sin(w), -8 * math.cos(w))
    for l, de in (("d", 0), ("i", .5)):
        y, z, q = B.pisada(f + de + .30, PASO, .135, .56)
        if q is None:
            k = y / (PASO * .56) + .5
            pie, punta = pasa(k, (0, -20), (.16, 0), (.62, 4), (1, 38)), pasa(k, (0, -18), (.14, 0), (1, 0))
        else:
            pie, punta = pasa(q, (0, 38), (.35, 50), (.8, -6), (1, -20)), pasa(q, (0, 0), (.3, 45), (.8, -8), (1, -18))
        p.pata(l, BOLA[l] * [.92, 0, 1] + [0, y + .02, z], pie, punta, abre=10)
    for l, s, fa in (("d", 1, 0), ("i", -1, math.pi)):
        a = math.cos(w + fa)
        sube = max(-a, 0) ** 1.3
        p.gira(f"clavicula_{l}", 0, s * (6 * sube), -s * 10 * a)
        p.brazo(l, (-s * (.400 + .05 * abs(a)), -.060 + .215 * a - .08 * sube, .600 + .20 * sube + .05 * max(a, 0)), (-.7, 1, .1))
        p.gira(f"mano_{l}", -14 - 24 * a, s * 10, 0)
    return p


def guardia(f, t):
    p = Pose(HUESOS)
    pose_guardia(p, math.sin(2 * math.pi * f))
    return p


def pose_guardia(p, a=0.0):
    tronco(p, .090 + .010 * a, 27 + 2 * a, 0, 0, .03, 0, cabeza=26)
    for l, s in (("d", 1), ("i", -1)):
        p.brazo(l, (-s * .420, -.290, .800 + .02 * a + (.05 if l == "d" else 0)), (-.9, .5, -.2))
        p.gira(f"mano_{l}", -50, s * 6, 0)
    p.pata("d", BOLA["d"] + [-.04, .130, 0], 6, 0, abre=24)
    p.pata("i", BOLA["i"] + [.02, -.100, 0], 0, abre=10)


SALTA = .19                                         # cuándo deja el suelo
CAE = .73                                           # y cuándo apoya las manos


def _espalda(p, total, tuerce=0.0, ladea=0.0, mira=.80, cabeza=0.0, gira=0.0):
    """Repartido por la espalda entera; la cabeza deshace lo que hace falta para mirar adelante."""
    p.gira("cadera", total * .44, ladea, tuerce * .4)
    p.gira("columna", total * .27, -ladea * .5, tuerce * .3)
    p.gira("pecho", total * .29, -ladea * .4, tuerce * .3)
    p.gira("cuello", -total * mira * .5 + cabeza * .5, 0, -tuerce * .4 + gira * .4)
    p.gira("cabeza", -total * mira * .5 + cabeza * .5, 0, -tuerce * .4 + gira * .6)


def atacar(f, t):
    """Como en 1997: se encoge apenas y salta enseguida; vuela estirado, con las zarpas abiertas, medio segundo; cae en cuatro patas delante del otro y, levantándose, le cruza el zarpazo
    a los 1,0 s. Después salta atrás a su lugar."""
    t = Ritmo(t)((0, 0), (.16, SALTA), (.56, CAE), (.86, .90), (1.0, 1.0), (1.12, 1.11), (46 / 30, 1.53))      # vuela menos y está más en el suelo, que es donde lo tenía 1997 casi todo el ataque
    p, c = Pose(HUESOS), Ritmo(t)
    p.corre("cadera", c((0, 0), (.45, .02), (.84, -.02), (1.0, .03), (1.16, .04), (1.53, 0)), c((0, .03), (.10, .10), (SALTA, -.04), (.45, -.15), (CAE, -.28), (.86, -.36), (1.0, -.45), (1.09, -.47), (1.17, -.45), (1.34, -.16), (1.46, .03), (1.53, .03)),
            c((0, -.090), (.10, -.235), (SALTA, .0), (.30, .170), (.44, .235), (.58, .170), (CAE, -.015), (.80, -.155), (.88, -.250), (1.0, -.110), (1.11, -.045), (1.20, -.120), (1.32, -.030), (1.45, -.135), (1.53, -.090)))
    total = c((0, 27), (.10, 50), (SALTA, 42), (.34, 74), (.52, 92), (CAE, 112), (.88, 82), (1.0, 44), (1.10, 12), (1.22, 34), (1.36, 22), (1.53, 27))
    _espalda(p, total, c((0, 0), (.40, -7), (.80, 14), (.88, 18), (1.0, 26), (1.10, 34), (1.30, 6), (1.53, 0)), c((0, 0), (.35, 6), (.60, -5), (.88, 3), (1.53, 0)), c((0, .96), (.44, .72), (CAE, .60), (1.0, .85), (1.53, .96)),
             cabeza=c((0, 0), (.80, 0), (1.0, -10), (1.12, -34), (1.30, 0), (1.53, 0)), gira=0)
    # la derecha va adelantada en el vuelo, y es la que pega
    d = c((0, (-.420, -.290, .850)), (.10, (-.480, .10, .640)), (.22, (-.480, -.52, 1.30)), (.40, (-.430, -.96, 1.28)), (.56, (-.460, -.98, .94)), (CAE, (-.340, -.80, .180)), (.82, (-.350, -.79, .150)), (.90, (-.480, -.71, .330)),
          (.95, (-.420, -.90, .560)), (1.0, (-.110, -1.12, .780)), (1.06, (.160, -1.04, .98)), (1.16, (.140, -.90, 1.06)), (1.32, (-.300, -.58, .92)), (1.53, (-.420, -.290, .850)))
    i = c((0, (.420, -.290, .800)), (.10, (.470, .14, .620)), (.22, (.600, -.34, 1.45)), (.40, (.640, -.72, 1.54)), (.56, (.580, -.88, 1.08)), (CAE + .03, (.360, -.77, .175)), (.82, (.360, -.75, .150)), (.95, (.360, -.75, .150)), (1.04, (.420, -.69, .36)),
          (1.16, (.520, -.70, .86)), (1.32, (.460, -.44, .84)), (1.53, (.420, -.290, .800)))
    p.brazo("d", d, c((0, (-.9, .5, -.2)), (.40, (-1, .1, .5)), (.90, (-1, .5, .3)), (1.0, (-1, .1, -.2)), (1.53, (-.9, .5, -.2))))
    p.brazo("i", i, c((0, (-.9, .5, -.2)), (.40, (-1, .1, .5)), (.90, (-1, .5, .3)), (1.53, (-.9, .5, -.2))))
    p.gira("mano_d", c((0, -50), (.12, -10), (.30, -78), (.55, -66), (CAE, -12), (.82, -6), (.92, 24), (1.0, -34), (1.08, -62), (1.53, -50)), 6, c((0, 0), (.90, 0), (1.0, 20), (1.2, 0), (1.53, 0)))
    p.gira("mano_i", c((0, -50), (.12, -10), (.30, -78), (.55, -66), (CAE, -12), (.95, -6), (1.10, -60), (1.53, -50)), -6, 0)
    pd = c((0, (-.04, .130, 0)), (.14, (-.04, .130, 0)), (SALTA + .02, (-.04, .15, .03)), (.34, (-.06, .42, .46)), (.52, (-.09, .50, .74)), (CAE, (-.08, .18, .46)), (.86, (-.10, -.16, .0)), (1.20, (-.10, -.16, 0)), (1.33, (-.07, .05, .10)), (1.44, (-.04, .130, 0)), (1.53, (-.04, .130, 0)))
    pi = c((0, (.02, -.100, 0)), (.12, (.02, -.100, 0)), (SALTA, (.02, -.06, .03)), (.34, (.06, .33, .34)), (.52, (.12, .47, .60)), (CAE, (.10, .10, .34)), (.83, (.10, -.36, .0)), (1.14, (.10, -.36, 0)), (1.26, (.06, -.22, .09)), (1.38, (.02, -.100, 0)), (1.53, (.02, -.100, 0)))
    gd = c((0, 6), (.10, 10), (SALTA, 52), (.34, 78), (.52, 96), (CAE, 58), (.86, 30), (1.0, 34), (1.12, 24), (1.20, 40), (1.33, 26), (1.45, 4), (1.53, 6))
    gi = c((0, 0), (.10, 4), (SALTA, 48), (.34, 74), (.52, 92), (CAE, 46), (.83, 12), (1.0, 6), (1.14, 14), (1.26, 34), (1.38, 0), (1.53, 0))
    aire = c((0, 0), (SALTA, 0), (.32, 1), (.56, 1), (.80, 0), (1.53, 0))
    p.pata("d", BOLA["d"] + pd, gd, 88 * aire, abre=c((0, 24), (.4, 12), (.9, 26), (1.53, 24)), rodilla=(-.35, -1, -.2))
    p.pata("i", BOLA["i"] + pi, gi, 84 * aire, abre=c((0, 10), (.4, 10), (.9, 24), (1.53, 10)), rodilla=(-.35, -1, -.2))
    return p


def golpeado(f, t):
    """Pesa: el golpe le hunde el pecho y le vuelve la cabeza, pero los pies no se le mueven."""
    p, c = Pose(HUESOS), Ritmo(t)
    k, z = c((0, 0), (.10, 1), (.25, .45), (.39, -.10), (.5, 0)), c((0, 0), (.14, 1), (.29, .3), (.42, -.12), (.5, 0))
    tronco(p, .090 + .045 * c((0, 0), (.17, 1), (.5, 0)), 27 - 26 * k, 16 * k, 6 * k, .03 + .075 * k, 0, cabeza=26)
    p.gira("cuello", -13 - 16 * z, 0, 12 * z).gira("cabeza", -13 - 14 * z, 10 * z, 18 * z)
    for l, s in (("d", 1), ("i", -1)):
        p.brazo(l, v3(-s * .420, -.290, .800 + (.05 if l == "d" else 0)) + v3(-s * .10, .05, .14 if l == "d" else .06) * z, (-.9, .5, -.2))
        p.gira(f"mano_{l}", -50 + 26 * z, s * 6, 0)
    p.pata("d", BOLA["d"] + [-.04, .130, 0], 6 - 5 * max(k, 0), 0, abre=24)
    p.pata("i", BOLA["i"] + [.02, -.100, .015 * max(k, 0)], -8 * max(k, 0), abre=10)
    return p


def morir(f, t):
    """Se tambalea para atrás, se le van las patas y se desploma de espaldas, un poco de costado; los brazos caen después y pican."""
    p, c = Pose(HUESOS), Ritmo(t)
    T_ = (0, .12, .26, .42, .54, .64, 1.0)
    k = lambda *v: ritmo(t, list(zip(T_, v)))
    p.corre("cadera", k(0, .02, .07, .10, .11, .11, .11), k(.03, .08, .12, .15, .16, .16, .16), -k(.09, .06, .20, .40, .455, .438, .452))
    p.gira("cadera", k(9, -10, -34, -66, -84, -78, -82), k(0, 8, 14, 16, 14, 14, 14), k(0, 6, 18, 26, 30, 30, 30))
    p.gira("columna", k(8, -12, -10, 4, 6, 0, 2), k(0, 4, 6, 2, 0, 0, 0))
    p.gira("pecho", k(9, -14, -8, 6, 6, -2, 0), 0, k(0, -8, -8, 0, 4, 4, 4))
    p.gira("cuello", c((0, -13), (.16, 16), (.38, 20), (.56, -8), (.68, 4), (.84, -2), (1, -2)))
    p.gira("cabeza", c((0, -13), (.17, 18), (.40, 18), (.58, -14), (.70, 2), (.86, -4), (1, -4)), 0, c((0, 0), (.30, 8), (.60, 26), (.84, 30), (1, 30)))
    p.brazo("d", c((0, (-.42, -.29, .85)), (.14, (-.54, -.26, 1.10)), (.32, (-.60, -.02, 1.10)), (.48, (-.63, .34, .52)), (.60, (-.62, .46, .128)), (.70, (-.62, .46, .165)), (.82, (-.62, .46, .124)), (1, (-.62, .46, .122))), c((0, (-.9, .5, -.2)), (.16, (-.7, .4, .5)), (.40, (-.4, .2, .9)), (1, (-.4, .2, .9))))
    p.brazo("i", c((0, (.42, -.29, .80)), (.14, (.54, -.30, 1.00)), (.32, (.62, -.14, .94)), (.48, (.61, .06, .42)), (.58, (.56, .08, .100)), (.67, (.56, .08, .130)), (.78, (.56, .08, .098)), (1, (.56, .08, .096))), c((0, (-.9, .5, -.2)), (.16, (-.4, .3, .5)), (.40, (.4, .1, .9)), (1, (.4, .1, .9))))
    p.gira("mano_d", k(-50, -44, -30, 0, 30, 18, 26)).gira("mano_i", k(-50, -50, -30, 0, 20, 8, 16))
    p.pata("d", BOLA["d"] + k((-.04, .13, 0), (-.04, .08, .0), (-.03, -.08, .13), (-.04, -.24, .25), (-.05, -.32, .16), (-.05, -.32, .12), (-.05, -.32, .12)), k(6, 0, -30, -58, -74, -76, -78), k(0, 0, -20, -48, -62, -66, -68), abre=k(24, 20, 22, 30, 34, 34, 34), rodilla=(-.35, -.3, 1))
    p.pata("i", BOLA["i"] + k((.02, -.10, 0), (.03, -.12, .05), (.05, -.23, .22), (.08, -.26, .25), (.10, -.20, .02), (.10, -.20, .0), (.10, -.20, .0)), k(0, -14, -36, -26, -2, 0, 0), k(0, -10, -24, -14, 0, 0, 0), abre=k(10, 12, 16, 20, 24, 24, 24), rodilla=(-.3, -.2, 1))
    return p


def morir_2(f, t):
    """De atrás: se arquea, cae sobre las rodillas y las manos, los brazos no aguantan el peso y se aplasta de cara."""
    p, c = Pose(HUESOS), Ritmo(t)
    p.corre("cadera", c((0, 0), (.6, -.02), (1.2, -.03)), c((0, .03), (.12, -.05), (.36, -.12), (.62, -.20), (1.2, -.21)), -c((0, .090), (.10, .070), (.36, .290), (.48, .315), (.64, .418), (.72, .400), (.84, .414), (1.2, .414)))
    p.gira("cadera", c((0, 9), (.11, -8), (.36, 22), (.48, 48), (.64, 88), (.74, 84), (.88, 87), (1.2, 87)), c((0, 0), (.7, -4), (1.2, -4)), c((0, 0), (.5, -10), (1.2, -10)))
    p.gira("columna", c((0, 8), (.11, -12), (.38, 10), (.52, 14), (.66, 2), (1.2, 3)))
    p.gira("pecho", c((0, 9), (.12, -18), (.38, 12), (.52, 12), (.66, -3), (.80, 1), (1.2, 1)), 0, c((0, 0), (.6, -8), (1.2, -8)))
    p.gira("cuello", c((0, -13), (.14, -30), (.42, -6), (.62, -38), (.74, -26), (1.2, -28)))
    p.gira("cabeza", c((0, -13), (.14, -28), (.42, -4), (.62, -38), (.76, -20), (1.2, -22)), 0, c((0, 0), (.50, -6), (.78, -40), (1.2, -44)))
    p.brazo("d", c((0, (-.42, -.29, .85)), (.13, (-.54, -.22, 1.05)), (.34, (-.44, -.62, .42)), (.46, (-.42, -.72, .160)), (.66, (-.56, -.70, .165)), (1.2, (-.58, -.68, .150))), c((0, (-.9, .5, -.2)), (.46, (-1, .3, .6)), (1.2, (-1, .1, .5))))
    p.brazo("i", c((0, (.42, -.29, .80)), (.13, (.54, -.18, .96)), (.36, (.42, -.54, .44)), (.50, (.40, -.64, .160)), (.68, (.50, -.40, .155)), (1.2, (.51, -.34, .145))), c((0, (-.9, .5, -.2)), (.48, (-1, .4, .6)), (1.2, (-1, .3, .4))))
    p.gira("mano_d", c((0, -50), (.13, -20), (.46, -76), (.66, -26), (1.2, -20))).gira("mano_i", c((0, -50), (.13, -20), (.50, -76), (.68, -20), (1.2, -14)))
    p.pata("d", BOLA["d"] + c((0, (-.04, .13, 0)), (.20, (-.04, .14, .02)), (.42, (-.05, .30, .09)), (.66, (-.08, .47, .050)), (1.2, (-.08, .48, .045))), c((0, 6), (.20, 44), (.42, 104), (.66, 138), (1.2, 140)), c((0, 0), (.20, 0), (.42, 92), (.66, 148), (1.2, 150)), abre=c((0, 24), (.6, 18), (1.2, 18)), rodilla=(-.25, -1, -.35))
    p.pata("i", BOLA["i"] + c((0, (.02, -.10, 0)), (.08, (.02, -.11, .02)), (.20, (.02, -.14, 0)), (.34, (.03, .04, .12)), (.48, (.04, .24, .09)), (.68, (.07, .40, .050)), (1.2, (.07, .41, .045))), c((0, 0), (.20, 6), (.34, 74), (.48, 106), (.68, 138), (1.2, 140)), c((0, 0), (.20, 0), (.34, 64), (.48, 98), (.68, 148), (1.2, 150)), abre=c((0, 10), (.6, 18), (1.2, 22)), rodilla=(-.25, -1, -.35))
    return p


MOVIMIENTOS = {"quieto-loop": (5.0, quieto), "guardia-loop": (1.6, guardia), "caminar-loop": (1.0, caminar), "atacar_1": (46 / 30, atacar), "golpeado": (.5, golpeado), "morir": (1.0, morir), "morir_2": (1.2, morir_2)}


def partes():
    m = esculpir()
    fino = m.sacar()
    print("arcilla:", len(fino["T"]), "triángulos", flush=True)
    P, Nn = semillas(m, fino)
    # las raíces se oscurecen con lo que las tapa: se mira la arcilla sola, que alcanza
    importa = lambda V, N: np.clip(.1 + .7 * (np.abs(V[:, 0]) > .43) * (V[:, 2] < .70) + .6 * (V[:, 2] < .07), 0, 1)
    cuerpo = Parte("cuerpo", fino, pinta_cuerpo, (3000, 1060, 520), masa=m, imp=importa, cartas=B.cartas_de(J, HUESOS), dens=.55)
    pl = placas()
    pelo = Parte("mechones", pl, pinta_placa, (len(pl["T"]), 2, 2), uv=True, dens=4.5, rayos=False, hueso="raiz")

    def crece(g, nivel):
        uv = np.zeros((len(g["V"]), 2))
        uv[g["T"].ravel()] = g["UV"].reshape(-1, 2)
        return mechones(m, P, Nn, *((1470, 1.0, 1.0, 3), (590, 1.55, 1.10, 2), (160, 2.7, 1.30, 2))[nivel], uv.reshape(VARIANTES, 4, 2))
    pelo.crece = crece
    o = ojos()
    return [cuerpo, pelo, Parte("ojos", o, pinta_ojo, (len(o["T"]), 40, 20), hueso="cabeza", uv=True, dens=1.2, brilla=1.0, rayos=False)]


if __name__ == "__main__":
    B.sacar("broosken", partes, HUESOS, MOVIMIENTOS, PASO, sombreador="bicho_pelo_tropa")
