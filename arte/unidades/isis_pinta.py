"""Las pinturas de Isis: la piel, la pluma, la tela, las cuentas, el oro y el asta. Cada una recibe los puntos de su parte y devuelve C.Piel; ver cielo.py. Las usa isis.py.
Todo sale de números con semilla. GPL-3.0-or-later. Parte de 7k-moderno."""
import types

import numpy as np

import cielo as C
import isis_cuerpo as K
from cielo import M, Piel, celdas, mez, rgb, ruido, suave

A = np.array
TAU = 2 * np.pi
AIRE = 1.10                                                      # cuánto más alta es la lámina de una fila de plumas que su dibujo
ORO, ORO_HONDO, ORO_CLARO = rgb(226, 164, 66), rgb(96, 52, 18), rgb(255, 214, 132)
LAPIS, TURQUESA, CORNALINA, HUESO, LINO = rgb(26, 50, 128), rgb(44, 150, 146), rgb(172, 52, 28), rgb(232, 214, 178), rgb(222, 194, 134)
fino_de = lambda im, por: (lambda l: np.clip((l - M.difuminar(l, max(im.shape[0] // 340, 2))) * por, -1, 1))((np.asarray(im, float)[..., :3] @ A([.3, .5, .2]))[..., None])
COLOR, FOTO, RUG = (np.asarray(K.B[k], float) for k in ("piel_color", "foto", "piel_rug"))
NORMAL = np.asarray(K.B["piel_normal"], float)
_medio = lambda im: np.median(im[(im.sum(-1) > .3)], axis=0)
LABIOS = np.asarray(K.B["labios"], float)[..., None]              # de la base: qué parte de la piel es labio
SUAVE = M.difuminar(COLOR, 5)
CARA_FINA, CUERPO_FINO = fino_de(COLOR, 5), fino_de(FOTO, 9)
TEZ = rgb(224, 176, 136)


CODO = np.asarray(K.E.HUESOS["antebrazo_i"][0], float)
NUDILLOS = [np.abs(q) * [1, 0, 1] + [0, q[1], 0] for n_, q in zip(K.B["de_nudo"].tolist(), K.B["nudos"]) if n_.endswith("_i") and n_[4] in "12" and np.isfinite(q).all()]


def tri(x):
    return np.abs((x % 1) - .5) * 2


# ---------------------------------------------------------------- la piel
def piel(datos):
    """datos: por punto de la malla fina, dónde estaba en la persona parada (V0). La piel de una mujer: la foto de la base, clara y tibia, con sangre en las mejillas, los nudillos y
    los codos, poros, y un polvo de oro apenas en los pómulos, los hombros y el dorso de las manos."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    V, T, V0 = datos["V"], datos["T"], datos["V0"]
    arbol = BVHTree.FromPolygons(V.tolist(), T.tolist())
    UNAS = unas()

    def f(q):
        uv, P = q.uv, q.P
        p = np.empty_like(P)
        for i, v in enumerate(P):
            t = T[arbol.find_nearest(Vector(v))[2]]
            a, b, c = V[t]
            n = np.cross(b - a, c - a)
            g = max(n @ n, 1e-20)
            w0, w1 = np.cross(b - a, v - a) @ n / g, np.cross(c - b, v - b) @ n / g
            p[i] = V0[t[0]] * w1 + V0[t[1]] * (1 - w0 - w1) + V0[t[2]] * w0
        x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
        k = suave(.846, .866, z) * (uv[:, 0] > .60)
        cara = M.muestra(COLOR, uv)
        # la piel de la foto, más pareja, salvo donde el dibujo importa: los ojos y la boca
        deja = np.exp(-(((x - K.OJO_XZ[0]) / .019) ** 2 + ((z - K.OJO_XZ[1]) / .011) ** 2)) + np.exp(-((x / .019) ** 2 + ((z - K.BOCA) / .009) ** 2)) + np.exp(-((x / .012) ** 2 + ((z - K.BOCA - .0175) / .008) ** 2))
        cara = mez(cara, M.muestra(SUAVE, uv), .70 * suave(.55, .20, deja))
        cuerpo = M.muestra(FOTO, uv)
        l = cuerpo @ A([.3, .5, .2])
        cuerpo = TEZ * np.clip(l / np.median(l[k < .5]) if (k < .5).any() else 1, .55, 1.18)[:, None] ** .55
        c = mez(cuerpo, cara, k)
        foto = mez(M.muestra(CUERPO_FINO, uv)[:, 0] * (1 - .7 * suave(.78, .84, z) * suave(.075, .055, x)), M.muestra(CARA_FINA, uv)[:, 0], k)
        m1, m2, m3 = ruido(P, .30, 3, 2), ruido(P, .07, 5, 3), ruido(P, .016, 7, 2)
        # la sangre no va pareja por debajo: manchas grandes rosadas y verdosas, que casi no se ven y son lo que hace que no parezca plástico
        c = c * (1 + .035 * m1 + .030 * m2 + .02 * m3)[:, None]
        c = mez(c, c * rgb(255, 232, 222), .4 * suave(-.1, .7, ruido(P, .11, 9, 2)))
        c = mez(c, c * rgb(238, 246, 226), .4 * suave(.0, .7, ruido(P, .13, 11, 2)))
        lejos = np.linalg.norm(p - [0, 0, .80], axis=1)
        codo = np.exp(-(((x - CODO[0]) / .020) ** 2 + ((z - CODO[2]) / .024) ** 2)) * suave(CODO[1] - .004, CODO[1] + .012, y)      # la punta del codo, atrás
        hombro = np.exp(-(((x - .125) / .030) ** 2 + ((z - .815) / .026) ** 2)) * suave(.02, -.03, y)
        nudillo = suave(.335, .372, lejos) * suave(.62, .55, z) + .6 * suave(.05, .02, z) + 1.1 * codo + .75 * hombro
        for n_ in NUDILLOS:
            nudillo = np.maximum(nudillo, 1.25 * np.exp(-((np.stack([x, y, z], 1) - n_) ** 2).sum(1) / .0052 ** 2))
        c = mez(c, c * rgb(255, 196, 176), .42 * np.clip(nudillo, 0, 1.2) * suave(-.9, .3, m2))
        # el sol del Nilo: el lomo del antebrazo y los hombros, un punto más tostados que la cara de adentro del brazo
        lomo = (1 - k) * suave(.10, .16, x) * suave(-.6, .6, m1 + 1.4 * q.N[:, 2])
        c = mez(c, c * rgb(238, 206, 178), .34 * lomo)
        # algún lunar, y pecas de sol muy sueltas en hombros y brazos
        for esc, lim, cu, sem_ in ((.018, .975, .60, 83), (.0075, .86, .18, 85)):
            e_, i_ = celdas(P, esc, sem_)
            r_ = 1 - e_                                      # 0 en el medio de cada celda
            c = mez(c, c * rgb(150, 96, 70), cu * (i_ > lim) * suave(.10, .05, r_) * (1 - k) * suave(.09, .12, x))
        mejilla = k * np.exp(-(((x - .034) / .013) ** 2 + ((z - K.BOCA - .0165) / .011) ** 2)) * (y < -.04)
        c = mez(c, c * rgb(255, 204, 186), .30 * mejilla)
        # el kohl: el borde entero del ojo, la cola larga hacia la sien, y sobre el párpado una sombra de malaquita. Se mide desde el centro del ojo
        ex, ez = x - K.OJO_XZ[0], z - K.OJO_XZ[1]
        cara_ = k * (y < -.02)
        B_ = K.PARPADO                                        # los bordes de los dos párpados, medidos en la malla: el kohl los sigue
        (x0_, _), (x1, z1) = B_["lagrimal"], B_["sien"]
        arr, aba = np.interp(ex, B_["x"], B_["arriba"]), np.interp(ex, B_["x"], B_["abajo"])
        f_ = (ex - x0_) / (x1 - x0_)
        dentro = suave(-.10, .04, f_) * suave(1.10, .98, f_)
        parp = suave(-.02, .22, f_) * suave(1.30, .85, f_) * suave(.0002, .0010, ez - arr) * suave(.0052, .0022, ez - arr) * cara_
        c = mez(c, rgb(40, 92, 88) * (.88 + .2 * m3)[:, None], .40 * parp)
        gordo = np.interp(f_, [0, .35, .8, 1], [.00035, .0008, .00125, .00125])
        c = mez(c, rgb(9, 7, 9), .95 * dentro * suave(1.25, .70, np.abs(ez - arr - gordo * .4) / gordo) * cara_)
        c = mez(c, rgb(12, 9, 10), .86 * dentro * suave(1.3, .6, np.abs(ez - aba + .00015) / np.interp(f_, [0, .5, 1], [.0003, .00045, .0008])) * cara_)
        a, b, g0, g1 = (x1 - .0016, z1 + .0004), (x1 + .0095, z1 + .0030), .00155, .00085      # y la cola, hacia la sien
        t = np.clip(((ex - a[0]) * (b[0] - a[0]) + (ez - a[1]) * (b[1] - a[1])) / ((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2), 0, 1)
        d = np.hypot(ex - a[0] - t * (b[0] - a[0]), ez - a[1] - t * (b[1] - a[1]) + .0005 * np.sin(np.pi * t)) / (g0 + (g1 - g0) * t)
        c = mez(c, rgb(9, 7, 9), .94 * suave(1.35, .60, d) * cara_)
        # las cejas, negras y largas, pintadas como en las estatuas, con su pelo
        cx = np.interp(ex, [-.0118, -.0060, 0, .0070, .0140, .0245], [.0113, .0127, .0142, .0151, .0140, .0094]) - .0006
        an = np.interp(ex, [-.0122, -.0100, -.0020, .0090, .0180, .0250], [.0006, .0016, .0022, .0021, .0015, .0007])
        pelo = .92 + .12 * ruido(np.stack([x * 1500 - z * 900, z * 260, 0 * x], 1), 1.0, 77, 2)
        c = mez(c, rgb(14, 10, 11), .95 * k * suave(1.55, .35, np.abs(ez - cx) / an) * suave(-.0132, -.0070, ex) * pelo * (y < -.03) * (np.abs(ex - .0064) < .0188))
        # la vena de la muñeca, el hueco de la clavícula
        rv = ruido(P * [1, 1, 1], .085, 15, 2)
        vena = suave(.055, .012, np.abs(rv)) * suave(.20, .26, x) * (1 - k) * suave(-.5, .3, m1)
        c = mez(c, c * rgb(196, 208, 222), .26 * vena)
        # polvo de oro: motas, y sólo donde ya brilla
        sitio = .9 * k * np.exp(-(((x - .036) / .011) ** 2 + ((z - K.BOCA - .028) / .0055) ** 2)) + .75 * suave(.815, .838, z) * suave(.10, .125, x) * suave(.165, .14, x) + .8 * suave(.335, .36, lejos) * suave(.64, .58, z)
        e, i = celdas(P, .0052, 81)
        mota = (i > .62) * suave(.35, .85, e) * np.clip(sitio, 0, 1) * suave(-.55, .35, m2)
        c = mez(c, rgb(246, 198, 112), .62 * mota + .13 * np.clip(sitio, 0, 1))
        # los poros: finos, y sólo donde se ven en una persona, la nariz y las mejillas; en el cuello casi nada. Antes eran celdas grandes y parecía cuero
        poro = np.clip(ruido(P, .0024, 73, 2), -1, 1) * (.10 + .9 * k * np.exp(-((x / .036) ** 2 + ((z - K.BOCA - .0165) / .024) ** 2)))
        labio = k * suave(.25, .75, M.muestra(LABIOS, uv)[:, 0])      # el labio es el de la malla, no una mancha puesta a ojo: por eso nunca queda corrido
        l_ = np.clip(c @ A([.3, .5, .2]), 1e-3, 1)
        zl = z - np.interp(x, K.B["boca"][:, 0], K.B["boca"][:, 1])
        # la mancha de la base sube y baja más que el labio modelado, y lo hacía ver hinchado: se la recorta a su medida (7 mm arriba, con su arco, y 9 abajo)
        ancho = np.sqrt(np.clip(1 - (x / (K.B["boca"][-1, 0] + .0006)) ** 2, 0, 1))
        arriba_ = (.0043 - .0008 * np.exp(-(x / .0022) ** 2)) * ancho ** 1.25
        labio = labio * suave(.0005, -.0005, zl - arriba_) * suave(-.0006, .0006, zl + .0054 * ancho)
        surcos = ruido(np.stack([x * 1, z * .22, 0 * x], 1), .0013, 91, 2)
        quiero = .455 + .055 * suave(-.0004, -.0022, zl) * suave(-.0068, -.0034, zl) - .035 * suave(0, .0028, zl) + .022 * surcos
        c = mez(c, quiero[:, None] * rgb(255, 152, 128) / (rgb(255, 152, 128) @ A([.3, .5, .2])), .55 * labio)
        c = c * (1 - .62 * np.exp(-(zl / .00050) ** 2) * suave(.0165, .0125, x) * k * (y < -.05))[:, None]
        comisura = np.exp(-(((x - K.B["boca"][-1, 0]) / .0022) ** 2 + (zl / .0014) ** 2)) * k * (y < -.05)
        c = c * (1 - .22 * comisura)[:, None]
        palma = suave(.300, .335, lejos) * suave(.64, .58, z)      # en las manos, los poros se veían como un tejido
        alto = .00005 * foto * (1 - .85 * palma) + .00009 * poro + .00005 * m3 + .00035 * suave(.10, .0, np.abs(rv)) * suave(.20, .26, x) * (1 - k) * suave(-.5, .3, m1) * (1 - palma) + .00006 * surcos * labio
        rug = mez(.52 + .10 * m1 + .09 * m2 + .06 * foto + .10 * codo - .05 * hombro, np.clip(M.muestra(RUG[..., None], uv)[:, 0] * .92 + .02, .22, .75), k) + .05 * poro - .02 * labio
        c = mez(c, c * 1.07 + .012, k)
        for punta, eje, lado, lomo, ancho in UNAS:            # las uñas: rosadas, con su media luna, y el borde de piel alrededor
            d = p - punta
            cerca = np.flatnonzero((d ** 2).sum(1) < .00035)
            if len(cerca):
                d = d[cerca]
                s, t, n = d @ eje + .0062, d @ lado, d @ lomo
                r = (np.abs(s / .0066) ** 2.6 + np.abs(t / (ancho * .74)) ** 2.6) ** (1 / 2.6)
                de = n > -.0006
                u_, piel_ = suave(1.02, .90, r) * de, suave(1.40, 1.05, r) * suave(.94, 1.04, r) * de
                c[cerca] = mez(c[cerca], c[cerca] * rgb(206, 158, 140), .55 * piel_)
                c[cerca] = mez(c[cerca], mez(rgb(232, 176, 156), rgb(248, 218, 200), np.maximum(suave(-.0030, -.0052, s), suave(.0046, .0056, s))), .90 * u_)
                alto[cerca] += .0011 * u_ - .0009 * piel_
                rug[cerca] = mez(rug[cerca], .24, u_)
        # los pies: sus uñas, y unas sandalias de oro, con la tira entre los dos primeros dedos y otra que cruza el empeine
        pie = np.flatnonzero(z < .075)
        oro = np.zeros(len(z))
        if len(pie):
            a_, b_, c_ = x[pie], y[pie], z[pie]
            for px, py, an in DEDOS_PIE:
                r = (np.abs((b_ - py - .0052 * (an / .0060) ** .5) / (an * .62)) ** 2.8 + np.abs((a_ - px) / (an * .60)) ** 2.8) ** (1 / 2.8)
                de = c_ > .0062
                u_, piel_ = suave(1.05, .88, r) * de, suave(1.45, 1.05, r) * suave(.92, 1.05, r) * de
                c[pie] = mez(c[pie], c[pie] * rgb(196, 146, 128), .60 * piel_)
                c[pie] = mez(c[pie], rgb(240, 200, 180), .85 * u_)
                alto[pie] += .0009 * u_ - .0007 * piel_
                rug[pie] = mez(rug[pie], .26, u_)
            d = np.full(len(pie), 9.0)
            for tira in SANDALIA:
                for (x0, y0), (x1, y1) in zip(tira[:-1], tira[1:]):
                    t = np.clip(((a_ - x0) * (x1 - x0) + (b_ - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1)
                    d = np.minimum(d, np.hypot(a_ - x0 - t * (x1 - x0), b_ - y0 - t * (y1 - y0)))
            d = np.where(c_ > .006, d, 9.0)
            suela = suave(.0052, .0040, c_) * suave(-.1000, -.0950, b_)
            o_ = np.maximum(suave(.0026, .0022, d), suela)
            c[pie] = c[pie] * (1 - .40 * suave(.0044, .0026, d) * (1 - o_))[:, None]
            c[pie] = mez(c[pie], ORO * (.80 + .35 * suave(.0022, .0006, d))[:, None], o_)
            alto[pie] += .0016 * np.sqrt(np.clip(1 - (d / .0026) ** 2, 0, 1)) + .0010 * suela
            rug[pie] = mez(rug[pie], .34, o_)
            oro[pie] = o_
        return Piel(np.clip(c, 0, 1), alto, rug=rug, metal=.9 * oro, pasa=.12 + .5 * suave(.875, .915, z) * suave(.044, .052, x) * k + .10 * suave(.345, .375, lejos) * suave(.62, .56, z))
    return f


# en la persona parada, medido sobre la planta del pie: la punta de cada dedo y su medio ancho; y por dónde van las tiras de la sandalia
DEDOS_PIE = [(.0952, -.1194, .0075), (.1073, -.1194, .0043), (.1155, -.1149, .0042), (.1251, -.1074, .0041), (.1315, -.0971, .0038)]
SANDALIA = [[(.1026, -.0985), (.1035, -.0850), (.0985, -.0700), (.0905, -.0560), (.0890, -.0480)], [(.1035, -.0850), (.1130, -.0730), (.1270, -.0620), (.1385, -.0550)], [(.0900, -.0420), (.1050, -.0400), (.1200, -.0390), (.1380, -.0400)]]


def unas():
    """Dónde va cada uña, en la persona parada: (punta del dedo, para dónde apunta, el costado, el lomo, medio ancho)."""
    V, W, r = K.B["V"], K.B["W"], []
    nudo = dict(zip(K.B["de_nudo"].tolist(), K.B["nudos"]))
    for l in "di":
        d0 = K.unidad(nudo[f"mayo1_{l}"] - np.array(K.E.HUESOS[f"mano_{l}"][0]))
        for d in K.DEDOS:
            q = V[W[:, K.NOM.index(f"{d}3_{l}")] > .6]
            eje = K.unidad(nudo[f"{d}3_{l}"] - nudo[f"{d}2_{l}"])
            lado = K.unidad(np.cross(d0, K.PAL[l])) if d != "pulg" else K.unidad(np.cross(nudo[f"pulg3_{l}"] - nudo[f"pulg1_{l}"], K.PAL[l] + d0 * .3))
            lado = K.unidad(lado - eje * (lado @ eje))
            c = q.mean(0)
            punta = c + eje * ((q - c) @ eje).max()
            r.append((punta, eje, lado, -np.cross(lado, eje), np.ptp((q - c) @ lado) / 2))
    return r


def ojo(q):
    """El ojo pintado, con el destello puesto en el dibujo: de cerca y de lejos lo tiene siempre, y es lo que lo pone vivo. brilla = .3 es ese destello (isis.gdshaderinc)."""
    c = M.muestra(np.asarray(K.B["ojo_im"], float), q.uv)
    r = K.R["cabeza"].T
    p = (q.P - K.rigido("cabeza")(K.OJO.mean((0, 1)))) @ r.T / K.TALLA / .925      # donde estaría en la persona parada
    lado = np.sign(p[:, 0])
    m = K.OJO.mean((0, 1))
    x, z = p[:, 0] + m[0] - lado * (K.OJO_XZ[0] - .0004) , p[:, 2] + m[2] - K.OJO_XZ[1]
    brillo = suave(.0014, .0008, np.hypot(x + .0017, (z - .0024) * 1.1)) + .45 * suave(.0009, .0004, np.hypot(x - .0020, z + .0018))
    c = c * (1 - .42 * suave(.0008, .0052, z))[:, None]      # la sombra del párpado sobre el globo
    return Piel(np.clip(c * 1.10, 0, 1), rug=.06, brilla=.3 * np.clip(brillo, 0, 1))


# ---------------------------------------------------------------- las plumas: se dibujan barba por barba, una vez, y se leen
def _pluma(sem, raiz, medio, punta, L=1024, W=192, ancho_ade=.42, romo=.30, cortes=5, moteado=0.0, barras=0.0, reino=0.0, orla=None, redonda=.115, cano=1.0, afila=2.4, punta_reino=0.0):
    """Una pluma entera, (L, W): color, alfa y alto. La punta va en la última fila; el filo de adelante, a la izquierda. ancho_ade: dónde corre el raquis."""
    az = np.random.default_rng(sem)
    u, v = np.linspace(0, 1, L)[:, None], np.linspace(0, 1, W)[None]
    raq = ancho_ade + .035 * np.sin(u * 2.6 + sem)
    s = np.where(v < raq, (v - raq) / raq, (v - raq) / (1 - raq))                # -1 el filo de adelante, 1 el de atrás
    lado = np.abs(s)
    # la barba sale del raquis en diagonal hacia la punta: cada una es una línea de u + lado·k
    b = u - lado * np.where(s < 0, .055, .085) - .02 * lado ** 2
    nb = 330
    n = b * nb
    i = np.floor(n)
    az_ = C._azar3(np.stack([i, np.sign(s), i * 0 + sem], -1), sem)
    # el filo: cada barba termina donde quiere, y cada tanto se separan y queda una abertura
    borde = .972 - .008 * az_[..., 0] - .016 * np.sin(b * 23 + sem) ** 2
    punta_ = 1 - romo * .16 - redonda * lado ** afila - .003 * az_[..., 1]
    raiz_ = suave(-.01, .06, u) * .55 + .45 * suave(.04, .22, u)
    tapa = (lado < borde * raiz_) & (u < punta_)
    hondo = np.zeros((L, W))
    for k in range(cortes):
        b0, de, sg, an = az.uniform(.34, .90), az.uniform(.45, .8), az.choice([-1, 1]), az.uniform(.0030, .0075)
        d = np.abs(b - b0 - .010 * np.sin(lado * 7 + k))
        abre = an * suave(de, 1.0, lado)
        tapa &= ~((np.sign(s) == sg) & (lado > de) & (d < abre))
        hondo = np.maximum(hondo, (np.sign(s) == sg) * suave(de - .3, de, lado) * suave(.012, .0, d))
    hebra = 1 - np.abs((n % 1) - .5) * 2
    manojo = C.ruido(np.stack([b * 26, np.sign(s) * 3, 0 * b + sem], -1).reshape(-1, 3), 1.0, sem, 3).reshape(L, W)
    gr = C.ruido(np.stack([np.broadcast_to(u * 9, b.shape), np.broadcast_to(v * 2, b.shape), 0 * b + sem], -1).reshape(-1, 3), 1.0, sem + 5, 3).reshape(L, W)
    t = np.clip(u + .10 * manojo + .05 * gr, 0, 1)
    c = mez(mez(raiz, medio, suave(.02, .42, t)), punta, suave(.46, .97, t + .06 * lado))
    # las barbas, finas e inclinadas, que salen del cañón: unas pocas juntas hacen un hilo que se alcanza a ver
    hilo = C.ruido(np.stack([b * 210, np.sign(s) * 3 + lado * .8, 0 * b + sem], -1).reshape(-1, 3), 1.0, sem + 9, 2).reshape(L, W)
    c = c * (1 + .14 * hilo * suave(.04, .25, lado))[..., None]
    if punta_reino:                                          # la punta, del color del reino
        bp = u + .035 * manojo + .02 * hilo - .07 * (1 - lado)      # por dónde cambia; ahí se oscurece, como en las plumas de verdad
        pr = punta_reino * suave(.655, .672, bp)
        c = mez(c, rgb(150, 150, 150) * ((1 + .20 * hilo - .22 * suave(.80, 1.0, t)) * (.34 + .66 * suave(.668, .74, bp)))[..., None], pr)
    if barras:
        c = mez(c, c * .52, barras * suave(.15, .75, np.sin((b * 11 + .10 * manojo) * TAU)) * suave(.05, .3, lado))
    if moteado:
        c = mez(c, c * rgb(150, 112, 84), moteado * suave(.10, .55, manojo + gr * .5))
    if orla is not None:
        canto = np.clip(np.maximum(suave(.70, .97, lado), suave(.055, .0, punta_ - u)), 0, 1)
        c = mez(c, orla, .85 * canto)
    c = c * (.80 + .20 * hebra + .13 * manojo + .05 * az_[..., 2])[..., None]
    c = c * (1 - .22 * hondo)[..., None]
    # el filo de adelante, más oscuro, y un velo de luz junto al raquis
    c = c * (1 - .18 * suave(.55, 1, -s))[..., None]
    grueso = (.017 * (1 - .80 * u) + .0028) * cano
    r = np.abs(v - raq) / grueso
    caño = np.sqrt(np.clip(1 - r ** 2, 0, 1)) * (u < punta_ - .02)
    hueso = mez(rgb(196, 176, 138) if cano == 1 else c * .92, c * .86, suave(.10, .70, u))
    c = mez(c * (1 - .20 * suave(2.4, 1.0, r))[..., None], hueso * (.70 + .40 * np.clip(1 - np.abs(r - .2), 0, 1))[..., None], suave(1.05, .85, r) * (u < punta_ - .02))
    alto = .0045 * caño + .0004 * hebra * suave(0, .1, lado) + .0008 * hilo * suave(.04, .25, lado) - .004 * lado ** 2 + .0007 * manojo - .0014 * hondo
    c = M.rellenar(np.clip(c, 0, 1), tapa, 14)
    return c, tapa.astype(float), alto, np.broadcast_to(np.maximum(reino * suave(.02, .20, u), pr if punta_reino else 0) * (1 - suave(1.3, .9, r) * (cano == 1)), (L, W))


def _achica(a, n=2):
    return a.reshape(a.shape[0] // n, n, a.shape[1] // n, n, -1).mean((1, 3))


def pluma(sem, *tonos, rug=.66, pasa=.55, **k):
    g = {}

    def f(q):
        if not g:
            c, t, h, r = _pluma(sem, *tonos, **k)
            g["c"], g["h"] = _achica(np.concatenate([c, t[..., None]], -1)), _achica(np.stack([h, r], -1))
        uv = np.stack([q.uv[:, 1], q.uv[:, 0]], 1)
        c, h = M.muestra(g["c"], uv), M.muestra(g["h"], uv)
        return Piel(c[:, :3], h[:, 0], rug=rug, pasa=pasa, recorte=c[:, 3], reino=h[:, 1])
    return f


def hilera(sem, n, tonos, rug=.60, pasa=.35, capas=2, encima=.62, sombra=.42, desparejo=0.0, **k):
    """Una fila de coberteras en una sola lámina: u corre a lo largo del ala, v de la raíz a la punta. Dos vueltas de plumas, la de adelante más corta, cada una con su tamaño y su giro."""
    g = {}

    def f(q):
        if not g:
            az = np.random.default_rng(sem)
            H, W = 320, 2048
            Z, col, tap, alt, rei = np.full((H, W), -1.0), np.zeros((H, W, 3)), np.zeros((H, W)), np.zeros((H, W)), np.zeros((H, W))
            modelos = [_pluma(sem * 31 + j, *tonos[j % len(tonos)], L=384, W=160, ancho_ade=.47, romo=.75, cortes=2, cano=.7, **k) for j in range(6)]
            Y, X = np.mgrid[0:H, 0:W]
            y, x = Y / (H - 1), X / (W - 1)
            for capa in range(capas):
                for j in range(-1, n + 1):
                    c, t, h, r = modelos[int(az.integers(6))]
                    cx, lar, an, gi = (j + .5 + .5 * (capa % 2) + az.uniform(-.10, .10) * (1 + 3 * desparejo)) / n, (1 - .22 * desparejo * az.random()) * (1 - (1 - encima) * capa / max(capas - 1, 1)) * az.uniform(.88, .995), az.uniform(1.45, 1.85) / n * (1 + .25 * desparejo), az.uniform(-.10, .10) * (1 + 4 * desparejo)
                    v_ = (x - cx - gi * y / n * 1.4) / an + .5
                    u_ = y / lar
                    ok = (v_ > 0) & (v_ < 1) & (u_ >= 0) & (u_ < 1)
                    uv = np.stack([v_[ok], u_[ok] * .97 + .03], 1)
                    cc, aa, hh, rr = M.muestra(c, uv), M.muestra(t[..., None], uv)[:, 0], M.muestra(h[..., None], uv)[:, 0], M.muestra(r[..., None], uv)[:, 0]
                    z = capa * 2 + desparejo * az.uniform(-1.2, 1.2) + (j % 2) * .5 + .3 * (1 - np.abs(v_[ok] - .5) * 2) + az.uniform(0, .2)
                    gana = (aa > .5) & (z > Z[ok])
                    ii, jj = Y[ok][gana], X[ok][gana]
                    tono = az.uniform(.84, 1.12)
                    Z[ii, jj], col[ii, jj], tap[ii, jj], alt[ii, jj], rei[ii, jj] = z[gana], cc[gana] * tono, 1, hh[gana] * .8 + capa * .006 * 2 / capas + .004 * (1 - np.abs(v_[ok][gana] - .5) * 2), rr[gana]
            med = M.difuminar((np.where(Z > 0, Z, 0))[..., None], 9)[..., 0]
            col = col * (1 - sombra * suave(.05, .9, med - np.where(Z > 0, Z, 0)))[..., None]      # la de abajo queda a la sombra de la que la tapa
            col = M.rellenar(np.clip(col, 0, 1), tap > 0, 10)
            g["c"], g["h"] = np.concatenate([col, tap[..., None]], -1), np.stack([alt, rei], -1)
        uv = q.uv * [1, AIRE]
        c, h = M.muestra(g["c"], uv), M.muestra(g["h"], uv)
        return Piel(c[:, :3], h[:, 0], rug=rug, pasa=pasa, recorte=c[:, 3] * suave(.968, .940, uv[:, 1]), reino=h[:, 1])
    return f


FILAS = [(-.16, .36, 66, (0, 0, 1)), (-.03, .40, 60, (0, 1, 1)), (.10, .45, 54, (1, 1, 3)), (.23, .48, 48, (1, 3, 3)), (.36, .49, 43, (3, 3, 2)), (.50, .47, 36, (4,))]      # la última, entera del color del reino: el límite es el borde de cada pluma


def cobijas(sem=9, filas=FILAS, fondo=0.0):
    """Las plumitas del filo del ala, en seis filas encimadas: chiquitas y claras en el filo, cada vez más largas, del oro al bronce, y las últimas ya del color del reino. Cada una con su
    tamaño, su giro y su tono; el borde es blando y la sombra apenas está, que es lo que las hace pluma y no teja. v va del filo hacia atrás.
    filas: dónde nace cada una, cuánto mide, cuántas hay, y qué tonos le tocan (4 es el del reino). fondo: si lo de abajo es del reino."""
    g = {}

    def f(q):
        if not g:
            az = np.random.default_rng(sem)
            H, W = 384, 4096
            cubre = np.zeros((H, W)); cubre[:int(H * .72)] = 1
            col, tap, alt, rei = np.full((H, W, 3), .55) * (rgb(255, 214, 150) if not fondo else 1), np.zeros((H, W)), np.zeros((H, W)), np.full((H, W), fondo)
            tap[:int(H * .72)] = 1
            oros = [(rgb(176, 122, 52), rgb(208, 154, 72), rgb(228, 182, 100)), (rgb(162, 108, 42), rgb(196, 138, 58), rgb(218, 166, 82)), (rgb(136, 84, 32), rgb(172, 112, 44), rgb(198, 138, 62)), (rgb(148, 96, 36), rgb(184, 124, 50), rgb(208, 150, 70))]
            gris = (rgb(96, 96, 96), rgb(150, 150, 150), rgb(196, 196, 196))
            k = dict(L=320, W=128, ancho_ade=.47, romo=.05, cano=.55 if fondo else .40)
            MOD = [[_pluma(sem * 17 + 7 * i + j, *t, cortes=0, redonda=(.50, .62, .42)[j], afila=(1.7, 1.5, 1.9)[j], reino=i == 4, **k) for j in range(3)] for i, t in enumerate(oros + [gris])]
            y, x = (np.arange(H) + .5) / H, (np.arange(W) + .5) / W
            for r in range(len(filas) - 1, -1, -1):          # primero las de abajo
                nace, mide, n, cuales = filas[r]
                orden = az.permutation(np.arange(-1, n + 1))
                for j in orden:
                    c, t, h, re = MOD[cuales[int(az.integers(len(cuales)))]][int(az.integers(3))]
                    cx, de, lar, an, gi = (j + .5 * (r % 2) + az.uniform(-.28, .28)) / n, nace + az.uniform(-.035, .035), mide * az.uniform(.78, 1.14), az.uniform(*((1.7, 2.25) if fondo else (1.35, 2.0))) / n, az.uniform(-.55, .55) / n
                    y0, y1, x0, x1 = max(int(de * H), 0), min(int((de + lar) * H) + 1, H), max(int((cx - an) * W), 0), min(int((cx + an) * W) + 1, W)
                    if y1 <= y0 or x1 <= x0:
                        continue
                    Y, X = np.meshgrid(y[y0:y1], x[x0:x1], indexing="ij")
                    u_, v_ = (Y - de) / lar, (X - cx - gi * (Y - de) / lar) / an + .5
                    ok = (u_ > 0) & (u_ < 1) & (v_ > 0) & (v_ < 1)
                    uv = np.stack([np.clip(v_, 0, 1).ravel(), np.clip(u_, 0, 1).ravel() * .97 + .03], 1)
                    m = lambda a: M.muestra(np.asarray(a, float).reshape(320, 128, -1), uv).reshape(*Y.shape, -1)
                    aa = m(t)[..., 0] * ok
                    lado = np.abs(v_ - .5) * 2
                    aa = aa * suave(1.0, .84, lado) * suave(1.0, .90, u_)      # el borde, blando pero de una pluma: con más mezcla se veían manchas
                    s = (slice(y0, y1), slice(x0, x1))
                    luz = az.uniform(*((.86, 1.12) if fondo else (.94, 1.05))) * (.74 + .29 * suave(.20, .85, u_)) * (1 - .10 * suave(.70, .98, lado))
                    col[s] = mez(col[s], m(c) * luz[..., None], aa)
                    rei[s] = rei[s] * (1 - aa) + m(re)[..., 0] * aa
                    alt[s] = alt[s] * (1 - aa) + (m(h)[..., 0] * (.55 if fondo else .32) + .0010 * (1 - lado ** 2)) * aa
                    tap[s] = np.maximum(tap[s], aa)
                    cubre[s] = cubre[s] * (1 - aa) + aa
            # en la punta, que es blanda, el color y el reino valen lo que la pluma, sin mezcla con el fondo: quedaba una rayita blanca
            w_ = np.maximum(cubre, .05)
            col = np.clip((col - np.array((rgb(255, 214, 150) if not fondo else np.ones(3)) * .55) * (1 - w_)[..., None]) / w_[..., None], 0, 1)
            rei = np.clip((rei - fondo * (1 - w_)) / w_, 0, 1)
            tap = np.where(tap > .35, 1.0, tap)
            g["c"], g["h"] = np.concatenate([M.rellenar(np.clip(col, 0, 1), tap > .3, 8), tap[..., None]], -1), np.stack([alt, rei], -1)
        uv = q.uv * [1, AIRE]
        c, h = M.muestra(g["c"], uv), M.muestra(g["h"], uv)
        return Piel(c[:, :3], h[:, 0], rug=.74, pasa=.22, recorte=c[:, 3] * suave(.968, .940, uv[:, 1]), reino=h[:, 1])      # termina antes que la lámina: su borde se veía como un hilo blanco
    return f


# ---------------------------------------------------------------- el oro, las cuentas y la tela
def _oro(c, P, hundido=0.0, raya=True):
    """Oro usado: mugre en lo hondo, el lomo pulido, y rayitas."""
    g, gr = ruido(P, .06, 45, 3), ruido(P, .012, 46, 2)
    r = suave(.60, .9, ruido(P * [1, .15, 1], .006, 43)) if raya else 0
    c = c * (.88 + .10 * g + .07 * gr + .10 * r)[:, None]
    c = mez(c, ORO_HONDO * .8, .78 * hundido)
    return c, np.clip(.27 + .07 * g + .05 * gr + .34 * hundido - .04 * r, .14, .9), 1.0 - .55 * hundido


def oro(q):
    c, r, m = _oro(np.broadcast_to(ORO, q.P.shape), q.P)
    return Piel(c, .0010 * ruido(q.P, .02, 41, 2), rug=r, metal=m)


def cuentas(filas, ancho_cuenta, suelo=LINO * .35):
    """Filas de cuentas: filas = [(desde, hasta, color, cuántas, forma)] en v (0 a 1); u corre a lo largo. forma: b bola, c canuto, g gota."""
    def f(q):
        u, v = q.uv[:, 0], q.uv[:, 1]
        n = len(u)
        c, alto, rug, metal, rec = np.broadcast_to(suelo, (n, 3)).copy(), np.zeros(n), np.full(n, .8), np.zeros(n), np.ones(n)
        for k, (a, b, col, cu, forma) in enumerate(filas):
            en = (v >= a) & (v < b)
            if not en.any():
                continue
            y = (v[en] - a) / (b - a) * 2 - 1
            x = u[en] * cu + .5 * (k % 2)
            i = np.floor(x)
            az = C._azar3(np.stack([i, 0 * i + k, 0 * i], 1), 17)
            x = ((x % 1) - .5) * 2 + .08 * (az[:, 0] - .5)
            y = y + .12 * (az[:, 1] - .5)
            if forma == "b":
                h = np.sqrt(np.clip(1 - (x / .94) ** 2 - (y / .94) ** 2, 0, 1))
            elif forma == "c":
                h = np.sqrt(np.clip(1 - (x / .90) ** 2, 0, 1)) * suave(1.0, .90, np.abs(y))
            else:                                           # la gota, con la panza para afuera
                an = np.where(y < .35, .30 + .62 * (y + 1) / 1.35, .92 * np.sqrt(np.clip(1 - ((y - .35) / .62) ** 2, 0, 1)))
                h = np.sqrt(np.clip(1 - (x / np.maximum(an, .02)) ** 2, 0, 1)) * (an > .03) * (y < .97)
                rec[en] = np.where(y > .34, np.clip(h / .30, 0, 1), 1)      # arriba, engaste de oro; abajo, cada gota suelta
            hay = suave(.02, .22, h)
            es = np.allclose(col, ORO)
            tono = (.80 + .40 * az[:, 2])[:, None] * np.asarray(col)
            tono = tono * (.62 + .45 * h)[:, None] * (1 + .10 * ruido(q.P[en], .010, 47, 2))[:, None]
            c[en] = mez(c[en], tono, hay)
            alto[en] = h * ancho_cuenta / (1.0 if forma != "c" else 1.3)
            rug[en] = np.where(hay > .5, .28 if es else .24, .85)
            metal[en] = hay * (1.0 if es else 0)
        rec[(v < filas[0][0]) | (v > filas[-1][1])] = 0
        return Piel(c, alto, rug=rug, metal=metal, recorte=rec)
    return f


def _escamas(u, v, nu, nv):
    """Plumas de oro encimadas, en ladrillo: (alto, canto, número de cada una, por dónde de la pluma). v baja hacia la punta."""
    alto, canto, quien, donde = np.zeros(len(u)), np.zeros(len(u)), np.zeros(len(u)), np.zeros(len(u))
    puesto = np.zeros(len(u), bool)
    base = np.floor(v * nv)
    for d in (-1, 0):                                        # la de arriba tapa a la de abajo
        r = base + d
        y = v * nv - r                                       # 0 en su raíz, y llega hasta casi 2
        x = u * nu + .5 * (r % 2)
        i = np.floor(x)
        x = ((x % 1) - .5) * 2
        largo = 1.98 - .95 * np.abs(x) ** 2.4
        en = (y < largo) & ~puesto
        alto[en] = (.35 + .65 * (y / largo))[en]
        canto[en], quien[en], donde[en] = (y / largo)[en], ((i * 7.31 + r * 3.17) % 1)[en], x[en]
        puesto |= en
    return alto, canto, quien, donde


def corpino(q):
    """Dos alas de oro que la abrazan, hechas de plumas repujadas, con hilos de lapislázuli y cornalina."""
    u, v = q.uv[:, 1], q.uv[:, 0]
    # de atrás para adelante las recorre la misma lámina: se piensa desde la escama más alta
    h, canto, quien, x = _escamas(u, v, 22, 9)
    raq = suave(.12, .03, np.abs(x)) * suave(.95, .8, canto)
    barba = tri(canto * 7 - np.abs(x) * 2.0)
    filo = suave(.82, .97, canto)
    fila = np.floor(v * 9 - canto * 1.5 + .5)
    c = np.broadcast_to(ORO, (len(u), 3)) * (.80 + .30 * quien)[:, None]
    c, rug, metal = _oro(c, q.P, np.clip(.75 * suave(.30, .05, canto) + .28 * (1 - barba) * suave(.2, .5, canto), 0, 1))
    esmalte = (fila % 4 == 2) * suave(.40, .55, canto) * suave(.92, .82, canto) * suave(.72, .55, np.abs(x))
    c = mez(c, np.where((quien > .5)[:, None], LAPIS * 1.5, TURQUESA) * (.7 + .5 * barba)[:, None], esmalte)
    return Piel(c, .0085 * canto + .0016 * barba * (1 - filo) + .0030 * raq + .002 * filo, rug=mez(rug, .22, esmalte), metal=metal * (1 - esmalte))


def vestido(datos):
    """Lino dorado, plisado a la uña, con la malla de cuentas de la cadera a la rodilla y su orla. datos: cuánto miden el largo y la vuelta, por fila."""
    def f(q):
        u, v = q.uv[:, 0], q.uv[:, 1]
        P = q.P
        g, gr, tr = ruido(P, .16, 51, 3), ruido(P, .035, 52, 2), ruido(P, .006, 53)
        # el plisado: tablas finas que no son todas iguales y se juntan o se abren
        rv = np.stack([np.cos(v * TAU) * 1.6, np.sin(v * TAU) * 1.6, 0 * v], 1)
        x = v * 118 + 2.6 * ruido(rv * 2.0, 1.0, 54, 2) + 1.1 * ruido(rv * 6.0 + np.stack([0 * u, 0 * u, u * 1.5], 1), 1.0, 56, 2)
        junta = .5 + .5 * ruido(rv * 5.0 + np.stack([0 * u, 0 * u, u * 2.2], 1), 1.0, 57, 2)      # hay lugares donde el plisado se abre y casi se pierde, y otros donde se aprieta
        rodilla = np.exp(-((v - .5) / .13) ** 2 - ((u - .37) / .09) ** 2)                         # y sobre la rodilla la tela, tirante, lo borra
        i = np.floor(x)
        fr = x % 1
        pl = np.where(fr < .72, fr / .72, (1 - fr) / .28)
        az = C._azar3(np.stack([i, 0 * i, 0 * i], 1), 55)
        c = mez(rgb(214, 160, 76), rgb(255, 220, 140), .40 + (.16 + .40 * junta) * pl * (1 - .7 * rodilla)) * (.95 + .04 * az[:, 0] + .03 * g + .02 * gr + .03 * tr)[:, None]
        ho = M.muestra(datos["pliegue"], np.stack([v, u], 1))[:, 0]
        c = c * (1 + .17 * np.clip(ho, 0, 1) - .34 * np.clip(-ho, 0, 1))[:, None]
        alto, rug, metal = .0040 * pl * (.25 + .75 * az[:, 1]) * (.25 + .85 * junta) * (1 - .75 * rodilla) + .0004 * tr, .60 - .06 * pl + .03 * gr, .20 + .16 * pl
        # la malla de cuentas, sobre todo eso
        N = 22
        l = u * datos["largo"] / datos["vuelta"] * N * .62
        por = datos["largo"] / datos["vuelta"] * N * .62
        fin = round(.345 * por * 2) / 2                      # termina justo en una hilera de nudos, y de cada nudo cuelga una gota
        hay = suave(.045, .055, u) * (l < fin + .10)
        a, b = v * N + l, v * N - l
        da, db = np.abs(((a + .5) % 1) - .5), np.abs(((b + .5) % 1) - .5)
        d, corre = np.minimum(da, db), np.where(da < db, b, a)
        an = .088
        seg = (corre * 3) % 1
        canuto = np.sqrt(np.clip(1 - (d / an) ** 2, 0, 1)) * suave(0, .10, seg) * suave(1, .90, seg)
        nudo = np.hypot(da, db)
        bola = np.sqrt(np.clip(1 - (nudo / .17) ** 2, 0, 1))
        k_ = (np.floor(corre * 3) % 3).astype(int)
        cc = A([ORO, TURQUESA * 1.05, ORO])[k_] * (.85 + .3 * canuto)[:, None]
        mt = A([1.0, 0.0, 1.0])[k_]
        es_b = bola > .05
        cor = (np.floor(a + .5) + np.floor(b + .5)) % 4 == 0
        cc = np.where(es_b[:, None], np.where(cor[:, None], CORNALINA * 1.15, LAPIS * 1.5) * (.7 + .5 * bola)[:, None], cc)
        mt = np.where(es_b, 0, mt)
        t = np.maximum(suave(.05, .3, canuto), suave(.05, .25, bola)) * hay
        gx, gy = ((v * N - .5 + fin + .5) % 1 - .5) * 2, (l - fin - .16) / .46
        ga = np.where((gy > 0) & (gy < 1), .30 * np.sqrt(np.clip(gy, 0, 1)) * np.sqrt(np.clip(1 - np.clip((gy - .62) / .38, 0, 1) ** 2, 0, 1)), 0)
        gota = np.sqrt(np.clip(1 - (gx / np.maximum(ga, .01)) ** 2, 0, 1)) * (ga > .02)
        cc, mt = np.where((gota > 0)[:, None], TURQUESA * 1.1 * (.7 + .5 * gota)[:, None], cc), np.where(gota > 0, 0, mt)
        t = np.maximum(t, suave(.05, .3, gota))
        sombra = suave(.24, .06, d) * hay * (1 - t)
        c = mez(c * (1 - .48 * sombra)[:, None], cc, t)
        alto = alto + (.011 * np.maximum(canuto, 1.35 * bola)) * hay + .011 * gota
        rug, metal = mez(rug, .27, t), mez(metal, mt, t)
        # sobre la orla, una guarda ancha de plumas tejidas en oro, azul y turquesa: el vestido de Isis lleva plumas, y corta las tablas
        h, canto_, quien, x_ = _escamas(v, (u - .785) / .118, 34, 2)
        en = suave(.785, .790, u) * suave(.905, .900, u)
        cp = np.where((quien > .66)[:, None], TURQUESA * 1.05, np.where((quien > .33)[:, None], LAPIS * 1.5, ORO * 1.02))
        borde_ = np.clip(suave(.70, .84, canto_) + suave(.10, .04, np.abs(x_)) * suave(.95, .8, canto_), 0, 1)
        cp = mez(cp * (.80 + .22 * tri(canto_ * 6 - np.abs(x_) * 2))[:, None], ORO_CLARO * .92, borde_)
        dibujo = en * suave(.0, .25, canto_) * .86
        c, alto, rug, metal = mez(c, cp, dibujo), alto + .0022 * en * canto_, mez(rug, .50, dibujo), mez(metal, .15 + .7 * borde_, dibujo)
        # la orla: dos galones de oro con una hilera de lotos en el medio
        for a_, b_ in ((.905, .922), (.968, .992)):
            gal = suave(a_, a_ + .002, u) * suave(b_, b_ - .002, u)
            tr_ = tri(v * 260 + np.sin(u * 900) * .2)
            c, alto, rug, metal = mez(c, ORO * (.62 + .45 * tr_)[:, None], gal), alto + .004 * gal * (.6 + .4 * tr_), mez(rug, .34, gal), mez(metal, .95, gal)
        fr_ = suave(.924, .926, u) * suave(.966, .964, u)
        x, y = ((v * 58) % 1 - .5) * 2, (u - .945) / .021
        loto = suave(.10, 0, np.maximum(np.abs(np.abs(x) - .42 * (1 - y)) - .16 * (1 - .4 * y), np.abs(y) - .82))
        base = np.where((np.floor(v * 58) % 2 == 0)[:, None], LAPIS * 1.25, TURQUESA * .85)
        c = mez(c, mez(base * (.8 + .2 * tr)[:, None], HUESO, loto), fr_)
        alto, metal, rug = alto + .0025 * loto * fr_, metal * (1 - fr_), mez(rug, .58, fr_)
        return Piel(c, alto, rug=rug, metal=metal, pasa=.22 * (1 - t))
    return f


def panio(reino=1.0, claro=False, nu=1.0):
    """La faja y sus puntas: paño del color del reino, con galón y flecos. claro: las colas de lino."""
    def f(q):
        u, v = q.uv[:, 0], q.uv[:, 1]
        g, gr, tr = ruido(q.P, .12, 61, 3), ruido(q.P, .025, 62, 2), ruido(q.P, .006, 63)
        x = v * 9 + .4 * ruido(np.stack([u * 6 * nu, v * 4, 0 * u], 1), 1.0, 64, 2)
        pl = tri(x)
        base = rgb(246, 220, 156) if claro else rgb(150, 150, 150)
        c = base * ((.82 + .14 * pl if claro else .72 + .26 * pl) + .08 * g + .06 * gr + .05 * tr)[:, None]
        canto = np.minimum(v, 1 - v)
        gal = np.maximum(suave(.115, .10, canto) * suave(.025, .035, canto), suave(.885, .893, u) * suave(.945, .937, u) * (not claro or 1))
        tr_ = tri(u * 70 * nu) if claro is None else tri((u * 60 * nu + v * 12))
        c = mez(c, ORO * (.60 + .5 * tr_)[:, None], gal)
        fleco = suave(.945, .952, u)
        hebra = tri(v * 34 + .4 * np.sin(u * 60 + v * 40))
        c = mez(c, ORO * (.45 + .6 * hebra)[:, None], fleco)
        rec = np.where((u > .955) & (hebra < .32), 0, 1)
        m = np.clip(gal + fleco * .7, 0, 1)
        return Piel(c, .006 * pl + .003 * gal * (.5 + .5 * tr_) + .003 * hebra * fleco, rug=.70 - .30 * m, metal=.9 * m, reino=reino * (1 - m), pasa=.35 * (1 - m), recorte=rec)
    return f


def cinturon(q):
    """Oro con una hilera de medallones: el loto, el ojo de vidrio azul."""
    u, v = q.uv[:, 0], q.uv[:, 1]
    n = 18
    x, y = ((u * n) % 1 - .5) * 2, (v - .5) * 2
    d = np.hypot(x * .92, y * 1.15)
    par = np.floor(u * n) % 2
    piedra = suave(.60, .54, d)
    aro = suave(.09, .03, np.abs(d - .70))
    perla = suave(.55, .30, np.hypot(tri(u * n * 7) - 0, (np.abs(y) - .86) * 6))
    hondo = suave(.70, .80, d) * suave(.78, .70, np.abs(y))
    c, r, m = _oro(np.broadcast_to(ORO, (len(u), 3)), q.P, .8 * hondo * (1 - aro))
    c = mez(c, np.where((par > 0)[:, None], CORNALINA * 1.1, LAPIS * 1.5) * (.6 + .6 * np.sqrt(np.clip(1 - (d / .6) ** 2, 0, 1)))[:, None], piedra)
    return Piel(c, .012 * piedra * np.sqrt(np.clip(1 - (d / .62) ** 2, 0, 1)) + .008 * aro + .008 * perla, rug=mez(r, .14, piedra), metal=m * (1 - piedra))


def cuerno(q):
    """De asta de verdad: vetas largas, anillos de crecer en la raíz, grietas y roces claros en el lomo; un casquillo de oro en cada punta."""
    u, v = q.uv[:, 0], q.uv[:, 1]
    g, gr = ruido(q.P, .10, 71, 3), ruido(q.P, .010, 72, 2)
    a = v * TAU
    veta = ruido(np.stack([np.cos(a) * 3.2, np.sin(a) * 3.2, u * 2.2], 1), .55, 74, 3)
    fina = ruido(np.stack([np.cos(a) * 9, np.sin(a) * 9, u * 5], 1), .60, 76, 2)
    an = tri(u * 30 + .35 * g + .15 * veta) * suave(.62, .10, u)
    t = np.clip(suave(.02, .52, u + .10 * g) + .22 * veta, 0, 1)
    c = mez(mez(rgb(104, 64, 34), rgb(190, 142, 86), suave(0, .5, t)), rgb(240, 216, 170), suave(.45, 1, t)) * (.92 + .10 * fina + .05 * gr - .12 * (1 - an) * suave(.62, .10, u))[:, None]
    raja = suave(.07, .0, np.abs(veta)) * suave(-.1, .5, g)
    c = c * (1 - .30 * raja)[:, None]
    c = mez(c, rgb(250, 232, 196), .28 * suave(.25, .8, fina) * suave(.2, .6, u))      # los roces
    punta = suave(.800, .806, u)
    filo = suave(.018, .008, np.abs(u - .812)) + suave(.010, .004, np.abs(u - .842))
    co, ro, mo = _oro(np.broadcast_to(ORO, (len(u), 3)), q.P, .5 * suave(.010, .0, np.abs(u - .830)))
    c = mez(c, co, punta)
    return Piel(c, .0011 * an * suave(.02, .16, u) + .0007 * fina * (1 - punta) - .0007 * raja * (1 - punta) + .0035 * punta + .003 * np.clip(filo, 0, 1), rug=mez(.56 + .05 * fina, ro, punta), metal=mo * punta, pasa=.06 * (1 - punta))


def sol(centro):
    """El disco: de oro pulido, abombado, con sus rayos repujados y un cerco de cuentas. El color va tal cual: isis.gdshaderinc lo enciende."""
    def f(q):
        p = (q.P - centro) / (.0425 * K.TALLA)
        r, a = np.hypot(p[:, 0], p[:, 2]), np.arctan2(p[:, 0], p[:, 2])
        n = ruido(np.stack([p[:, 0], 0 * r, p[:, 2]], 1), .42, 75, 3)
        mar = ruido(q.P * [1, .3, 1], .011, 78, 2)                 # el martillado, apenas
        # veinticuatro rayos repujados, uno largo y uno corto, que salen de un botón
        u = a * 24 / TAU
        largo = np.where(np.floor(u + .5) % 2 == 0, .74, .56)
        dx = np.abs(((u + .5) % 1) - .5) * 2
        ray = suave(1.0, .25, dx / np.maximum(.72 * (1 - (r / largo) ** 1.6), .02)) * suave(.20, .25, r) * (r < largo)
        boton = np.sqrt(np.clip(1 - (r / .21) ** 2, 0, 1))
        cerco = suave(.815, .84, r)
        c = mez(mez(rgb(232, 160, 62), rgb(255, 204, 100), suave(.80, .1, r)), rgb(255, 236, 170), np.clip(ray + .8 * suave(.0, .5, boton), 0, 1)) * (1 + .05 * n + .05 * mar)[:, None]
        c = c * (1 - .22 * suave(.45, .05, np.abs(dx - .72)) * suave(.25, .35, r) * (1 - ray) * (r < .78))[:, None]
        cuenta = np.sqrt(np.clip(1 - (tri(a * 40 / TAU) / .9) ** 2 - ((r - .905) / .055) ** 2, 0, 1))
        oro_ = mez(rgb(176, 108, 36), rgb(255, 214, 124), np.clip(.35 + .65 * cuenta + .5 * suave(.95, .985, r) + .4 * suave(.858, .84, r), 0, 1))
        c = mez(c * (1 - .45 * suave(.77, .82, r))[:, None], oro_, cerco)
        return Piel(np.clip(c, 0, 1), .004 * cuenta * cerco + (.0060 * ray + .0050 * boton + .0008 * mar) * (1 - cerco), rug=.24 + .05 * n, metal=1.0, brilla=1.0)
    return f


def modio(q):
    """La corona baja de la que salen los cuernos: un cerco de cobras, cada una con su sol."""
    u, v = q.uv[:, 0], q.uv[:, 1]
    n = 16
    x, y = ((u * n) % 1 - .5) * 2, v
    cuerpo = suave(.12, 0, np.abs(x) - (.24 + .34 * np.exp(-((y - .50) / .18) ** 2)) * (y < .74))
    disco = suave(.24, .19, np.hypot(x * .9, (y - .84) * 1.8))
    filo = suave(.10, .06, y) + suave(.95, .98, y)
    h = np.clip(cuerpo + disco, 0, 1)
    c, r, m = _oro(np.broadcast_to(ORO, (len(u), 3)), q.P, .85 * (1 - h) * (1 - np.clip(filo, 0, 1)))
    c = mez(c, CORNALINA * 1.2, disco)
    c = mez(c, TURQUESA, .9 * cuerpo * suave(.34, .20, np.abs(x)) * suave(.30, .38, y) * suave(.64, .56, y))
    return Piel(c, .009 * h + .008 * np.clip(filo, 0, 1), rug=r, metal=m * (1 - disco))


def vincha(q):
    u, v = q.uv[:, 0], q.uv[:, 1]
    n = 30
    x, y = ((u * n) % 1 - .5) * 2, (v - .5) * 2
    d = np.maximum(np.abs(x) * .95, np.abs(y) * 1.35)
    p = suave(.80, .70, d)
    c, r, m = _oro(np.broadcast_to(ORO, (len(u), 3)), q.P, .7 * suave(.70, .80, d) * suave(.95, .88, d))
    k = (np.floor(u * n) % 3).astype(int)
    c = mez(c, A([LAPIS * 1.5, TURQUESA, CORNALINA * 1.1])[k] * (.8 + .3 * (1 - np.abs(y)))[:, None], p)
    return Piel(c, .005 * p + .006 * suave(.88, .96, d), rug=mez(r, .20, p), metal=m * (1 - p))


def brazalete(q):
    u, v = q.uv[:, 0], q.uv[:, 1]
    y = (v - .5) * 2
    med = suave(.62, .56, np.abs(y))
    x = tri(u * 26 + .5 * (v * 6 // 1 % 2))
    c, r, m = _oro(np.broadcast_to(ORO, (len(u), 3)), q.P, .7 * suave(.50, .60, np.abs(y)) * suave(.74, .64, np.abs(y)))
    k = (np.floor(u * 26) % 4).astype(int)
    p = med * suave(.12, .30, x)
    c = mez(c, A([LAPIS * 1.5, TURQUESA, ORO, CORNALINA * 1.1])[k], p * (k != 2))
    return Piel(c, .004 * p + .005 * suave(.66, .84, np.abs(y)), rug=mez(r, .20, p * (k != 2)), metal=m * (1 - p * (k != 2)))


def trenza(sem, tonos):
    """Tres cabos que se cruzan, con sus hebras, y algún pelo que se escapa."""
    def f(q):
        u, v = q.uv[:, 0], q.uv[:, 1]
        x = (v - .5) * 2
        f_ = u * 13
        alto, tono, sale = np.zeros(len(u)), np.zeros(len(u)), np.zeros(len(u))
        for k in range(3):
            a = (f_ + k / 3) * TAU
            c0, pasa = .42 * np.sin(a), np.cos(a * 2 + .6 * k)
            d = np.abs(x - c0) / .40
            h = np.sqrt(np.clip(1 - d ** 2, 0, 1)) * (.75 + .25 * pasa) + .001 * k
            dir_ = (x - c0) * 14 + u * 60 * np.sign(np.cos(a)) * .5
            heb = ruido(np.stack([dir_ * 2.2, u * 9 + k * 7, 0 * u + sem], 1), .55, 90 + sem, 2)
            en = h > alto
            alto, tono, sale = np.where(en, h, alto), np.where(en, .5 + .5 * heb, tono), np.where(en, heb, sale)
        pelo = suave(.045, .02, np.abs(np.abs(x) - .86 - .10 * np.sin(u * 47 + np.sign(x) * 2 + sem))) * (ruido(np.stack([u * 24, np.sign(x), 0 * u], 1), 1.0, 93) > .05)
        t = np.clip(.62 * tono + .45 * alto - .05, 0, 1)
        c = mez(mez(tonos[0], tonos[1], suave(.1, .5, t)), tonos[2], suave(.55, 1, t)) * (.45 + .65 * alto)[:, None]
        c = np.where((alto > .08)[:, None], c, tonos[1])
        return Piel(c, .016 * alto + .0016 * sale, rug=.50, pasa=.05, recorte=np.where((alto > .12) | (pelo > .5), 1, 0))
    return f


def casco_pelo(tonos):
    """El pelo pegado a la cabeza, peinado desde la raya del medio."""
    def f(q):
        u, v = q.uv[:, 0], q.uv[:, 1]
        h = ruido(np.stack([v * 190, u * 3.0, 0 * u], 1), 1.0, 95, 3)
        m = ruido(np.stack([v * 46, u * 2.0, 0 * u], 1), 1.0, 96, 2)
        t = np.clip(.5 + .42 * h + .30 * m, 0, 1)
        c = mez(mez(tonos[0], tonos[1], suave(.1, .55, t)), tonos[2], suave(.62, 1, t)) * (.72 + .25 * m)[:, None]
        return Piel(c, .0035 * h + .006 * m, rug=.46, pasa=.03)
    return f


def flequillo(tonos):
    """Una franja entera de pelo lacio: hebras finas de la vincha a las cejas, sin huecos, y abajo las puntas, cada manojo con su largo."""
    def f(q):
        u, v = q.uv[:, 0], q.uv[:, 1]
        heb = ruido(np.stack([v * 74 + .5 * np.sin(u * 3 + v * 9), u * 1.2, 0 * u], 1), 1.0, 97, 3)
        man = ruido(np.stack([v * 13, u * .7, 0 * u], 1), 1.0, 98, 2)
        t = np.clip(.46 + .46 * heb + .24 * man, 0, 1)
        c = mez(mez(tonos[0], tonos[1], suave(.1, .55, t)), tonos[2], suave(.55, 1, t)) * (.70 + .30 * suave(0, .35, u))[:, None]
        n = v * 17
        i, x = np.floor(n), np.abs((n % 1) - .5) * 2         # cada manojo termina en una punta blanda, a su altura
        az = C._azar3(np.stack([i, 0 * i, 0 * i], 1), 99)
        fin = .985 - .07 * az[:, 0] - .055 * x ** 2.2 - .045 * np.abs(ruido(np.stack([v * 74, 0 * u, 0 * u], 1), 1.0, 97, 2))
        return Piel(c, .0030 * heb + .0040 * man, rug=.46, pasa=.03, recorte=(u < fin).astype(float))
    return f
