"""Droog: el lagarto grande de hocico largo y cuernos, con coraza de cuero, brazales y grebas de escamas claras, capa rota hasta los tobillos y un hacha de media
luna casi tan alta como él. Manda su dibujo de 1997 (original.py droog). Se arma con brutos.py. 7k-moderno. GPL-3.0-or-later."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import brutos as B
from ritmo import Ritmo, Tela, arma_suelta, manos_sueltas
import numpy as np
from brutos import V3, mezcla, nubes, paso, unidad

ALTO = 1.20                            # casilleros hasta la coronilla de la persona, que no se ve: con su cuello y sus cuernos llega a 1,45
G = lambda q: np.array(q, float)
b = B.Bruto("droog", dict(edad=.45, musculo=.98, peso=.62, alto=.7), alto=ALTO,
            proporciones={"cabeza": .8, "cuello": (.9, 1.5, 1.5), "pecho": (1.04, 1.20, 1.16), "columna": (1.0, 1.02, 1.08), "cadera": (1, 1.05, 1.08), "clavicula": (1.16, 1.3, 1.25),
                          "brazo": (1.06, 1.22, 1.22), "antebrazo": (1.12, 1.24, 1.24), "mano": 1.36, "muslo": (1.0, 1.16, 1.20), "pierna": (1.02, 1.18, 1.22), "pie": 1.48},
            huesos={"mandibula": (lambda b: b.hueso("cabeza") + [0, -.045, .062], lambda b: b.hueso("cabeza") + [0, -.20, .05], "cabeza"),
                    "capa_cola": (lambda b: b.hueso("capa_baja") * [1, 1, .55], lambda b: b.hueso("capa_baja") * [1, 1.1, .2], "capa_baja")})
_V, _v0, _T = b.m["V"], b.m["V0"], b.m["T"]
medio = lambda k: k[_T].mean(1)
H = b.hueso
CU, CB = H("cuello"), H("cabeza")
HO = abs(H("brazo_d")[0])

# ---------------------------------------------------------------- la cabeza: anillos a lo largo del cuello, el cráneo y el hocico, y después se esculpe
C0 = CB + V3(0, 0, .055)               # el centro del cráneo


def _anillos(eje, an, arriba, abajo, lados, forma=None):
    """Un caño de sección despareja: medio ancho, y cuánto hay para arriba y para abajo del eje."""
    n = len(eje)
    d = unidad(np.gradient(eje, axis=0))
    th = np.arange(lados) / lados * 2 * np.pi - np.pi / 2                  # la costura, abajo
    P = np.zeros((n, lados, 3))
    for i in range(n):
        s = unidad(np.cross(d[i], [1.0, 0, 0]))                              # para arriba en el hocico, para atrás en el cuello
        c, q = np.cos(th), np.sin(th)
        c = np.sign(c) * np.abs(c) ** .86
        P[i] = eje[i] + np.outer(c * an[i], [1, 0, 0]) + np.outer(np.where(q > 0, q * arriba[i], q * abajo[i]), s)
    return P


def _malla(P):
    m = B.grilla(P, True)
    q = m["V"][m["T"]]
    c = P.mean(1)
    k = np.linalg.norm(q.mean(1)[:, None] - c[None], axis=2).argmin(1)
    if (np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) * (q.mean(1) - c[k])).sum() < 0:
        m = dict(m, T=m["T"][:, ::-1], UV=m["UV"][:, ::-1])
    return m


# de la base del cuello a la punta del hocico: (y, z respecto del cráneo, medio ancho, arriba, abajo)
PERFIL = np.array([(.050, -.150, .076, .058, .060), (.046, -.110, .064, .054, .058), (.040, -.070, .055, .050, .056), (.030, -.030, .052, .046, .054), (.008, .004, .054, .040, .050), (-.024, .014, .057, .038, .036),
                   (-.056, .010, .053, .036, .020), (-.088, .000, .043, .030, .014), (-.120, -.008, .034, .022, .012), (-.152, -.012, .029, .019, .012), (-.180, -.010, .029, .024, .013), (-.200, -.008, .025, .024, .012), (-.212, -.008, .013, .012, .006), (-.215, -.008, .001, .001, .001)])


def cabeza():
    t = np.linspace(0, len(PERFIL) - 1, 104)
    q = np.stack([np.interp(t, np.arange(len(PERFIL)), PERFIL[:, i]) for i in range(5)], 1)
    for _ in range(3):
        q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
    P = _anillos(np.stack([np.zeros(len(q)), C0[1] + q[:, 0], C0[2] + q[:, 1]], 1), q[:, 2], q[:, 3], q[:, 4], 64)
    m = _malla(P)
    V, c = m["V"], C0
    e = B.empujar
    V = e(V, c + [.036, -.050, .034], (.018, .034, .014), (.010, -.004, .020))       # las cejas: dos crestas que tapan los ojos
    V = e(V, c + [.026, -.090, .020], (.012, .030, .010), (.002, 0, .008))
    V = e(V, c + [.050, -.056, .016], (.014, .016, .010), (-.014, 0, 0))             # la cuenca
    V = e(V, c + [.052, -.030, -.012], (.018, .030, .018), (.014, 0, 0))             # la quijada
    V = e(V, c + [0, -.070, .036], (.012, .040, .012), (0, 0, -.009))                # el canal entre los ojos
    V = e(V, c + [.034, -.100, -.004], (.012, .030, .008), (-.010, 0, 0))
    V = e(V, c + [.014, -.190, .016], (.012, .016, .010), (.007, -.002, .012))       # las narinas, para arriba
    V = e(V, c + [.016, -.202, .016], (.0055, .007, .006), (-.004, .012, -.004))
    V = e(V, c + [.030, -.148, -.012], (.010, .010, .010), (.006, 0, -.002))         # el labio, ondulado como el de un cocodrilo
    V = e(V, c + [.036, -.112, -.010], (.010, .010, .008), (-.003, 0, .006))
    V = e(V, c + [.040, -.080, -.012], (.010, .012, .010), (.006, 0, -.004))
    m["V"] = V
    W = np.zeros((len(V), len(B.E.HUESOS)))
    N = list(B.E.HUESOS)
    k = paso(C0[2] - .070, C0[2] - .010, V[:, 2] - .4 * (V[:, 1] - C0[1])) ** 1.0
    k = np.where(V[:, 1] < C0[1] - .03, 1, k)
    p = paso(CU[2] + .035, CU[2] - .035, V[:, 2])
    W[:, N.index("cabeza")], W[:, N.index("pecho")], W[:, N.index("cuello")] = k, (1 - k) * p, (1 - k) * (1 - p)
    return dict(m, W=W)


def quijada():
    q = np.array([(-.030, -.034, .040, .010, .020), (-.050, -.034, .044, .010, .024), (-.080, -.030, .037, .009, .020), (-.112, -.029, .029, .008, .015), (-.144, -.030, .025, .008, .013), (-.172, -.028, .024, .008, .013), (-.190, -.026, .017, .007, .009), (-.198, -.026, .001, .001, .001)])
    t = np.linspace(0, len(q) - 1, 40)
    q = np.stack([np.interp(t, np.arange(len(q)), q[:, i]) for i in range(5)], 1)
    q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
    return _malla(_anillos(np.stack([np.zeros(len(q)), C0[1] + q[:, 0], C0[2] + q[:, 1]], 1), q[:, 2], q[:, 3], q[:, 4], 32))


def dientes(de_arriba):
    ms = []
    azar = np.random.RandomState(4)
    for s in (-1, 1):
        for i, y in enumerate(np.linspace(-.070, -.194, 9 if de_arriba else 8)):
            if de_arriba:
                x = np.interp(-y, [.07, .10, .14, .18, .20], [.040, .034, .029, .024, .014])
                l = (.020 if i in (3, 7) else .012) * azar.uniform(.8, 1.15)
                a = C0 + [s * x, y, -.010]
                ms.append(B.garra(a, a + [s * .003, -.002, -l], (s * .002, 0, 0), .0036, 5, 4))
            else:
                x = np.interp(-y, [.07, .10, .14, .18, .20], [.037, .030, .024, .020, .010])
                l = (.021 if i in (5, 6) else .011) * azar.uniform(.8, 1.15)
                a = C0 + [s * x, y + .004, -.026]
                ms.append(B.garra(a, a + [s * .005, -.002, l], (s * .002, 0, 0), .0034, 5, 4))
    return B.juntar(*ms)


def cuernos():
    """Los dos de atrás, el de la nariz y una cresta de púas por el cuello."""
    ms = []
    for s in (-1, 1):
        a = C0 + [s * .034, -.004, .030]
        ms.append(B.garra(a, a + [s * .020, .060, .078], (s * .012, .012, -.010), .0165, 9, 9))
        a = C0 + [s * .050, -.020, .006]
        ms.append(B.garra(a, a + [s * .026, .036, .020], (0, .004, -.004), .0095, 7, 6))
    a = C0 + [0, -.186, .010]
    ms.append(B.garra(a, a + [0, -.012, .040], (0, -.006, 0), .0100, 8, 6))
    for i, (y, z) in enumerate(((.034, .036), (.060, .008), (.080, -.028), (.094, -.066))):
        a = C0 + [0, y - .012, z - .006]
        ms.append(B.garra(a, a + [0, .034, .018 - .006 * i], (0, .002, .003), .010, 6, 5))
    return B.juntar(*ms)


# ---------------------------------------------------------------- las garras
def garras(manos=True):
    """Una en cada dedo: la punta es lo más lejano de la malla de MakeHuman, y las demás, lo que sigue sin estar al lado."""
    ms, k = [], (_v0[:, 0] < 0) & ((np.abs(_v0[:, 0]) > .28) if manos else (_v0[:, 2] < .05))
    usa = np.zeros(len(_V), bool)
    usa[np.unique(_T)] = True
    k &= usa
    V0, V, W = _v0[k], _V[k], b.m["W"][k]
    N = list(B.E.HUESOS)
    quedan = np.ones(len(V0), bool)
    dirs = V0 @ unidad(V3(-.12, -.42, -.75)) if manos else -V0[:, 1] - .35 * np.maximum(-V0[:, 0] - .10, 0)
    for i in range(4 if manos else 5):
        j = int(np.argmax(np.where(quedan, dirs, -9)))
        p, w = V[j], W[j]
        quedan &= np.linalg.norm(V0 - V0[j], axis=1) > (.0135 if manos else .0125)
        d = unidad(V3(-.02, -.55, -.80)) if manos else unidad(V3(-.05, -1, -.10))
        l = .034 if manos else .034 - .003 * i
        g = B.garra(p - d * .010 + ([0, 0, .002] if not manos else [0, 0, 0]), p + d * l + ([0, 0, 0] if manos else [0, 0, -.006]), (-.004, -.004, .002) if manos else (0, 0, .008), .0068 if manos else .0072, 6, 5)
        g["W"] = np.repeat(w[None], len(g["V"]), 0)
        ms.append(g)
    if manos:
        j = int(np.argmin(np.linalg.norm(V0 - (G(B.E.PULGAR_FIN) + [.004, -.012, -.010]), axis=1)))
        d = unidad(V3(.25, -.8, -.5))
        g = B.garra(V[j] - d * .008, V[j] + d * .030, (.002, -.003, .002), .0070, 6, 5)
        g["W"] = np.repeat(W[j][None], len(g["V"]), 0)
        ms.append(g)
    m = B.juntar(*ms)
    m["W"] = np.concatenate([q["W"] for q in ms])
    return B.juntar_lados(m)


# ---------------------------------------------------------------- lo que lleva puesto
def coraza():
    """Cuero moldeado sobre el pecho y la espalda, hasta la ingle."""
    x, z = np.abs(_V[:, 0]), _V[:, 2]
    in_z = H("muslo_d")[2] - .030
    ruedo = in_z + .75 * np.maximum(x - .045, 0) + .004 * np.sin(x * 200)
    campo = np.minimum.reduce([z - ruedo, HO * .93 + .10 * paso(CU[2] - .10, CU[2] - .01, z) - x, CU[2] + .010 - z])
    return b.cascara(campo, .0100, 2, onda=lambda P: nubes(P, 16, 3, 40) * .0035, donde=b.region("torso", "cadera", "cuello", "brazo", "muslo"), grueso=.014)


def brazal(que, a, c, aire=.010):
    """De un tramo del brazo o la pierna derechos: de la fracción a a la c entre sus dos articulaciones."""
    p, q = {"antebrazo": (H("antebrazo_d"), H("mano_d")), "pierna": (H("pierna_d"), H("pie_d"))}[que]
    d = q - p
    t = (_V - p) @ d / (d @ d)
    campo = np.minimum(t - a - (.05 * np.sin(np.arctan2(_V[:, 0] - p[0], _V[:, 1] - p[1])) if que == "pierna" else 0), c - t) * np.linalg.norm(d)
    r = {"antebrazo": ("brazo", "antebrazo", "mano"), "pierna": ("muslo", "pierna", "pie")}[que]
    return B.juntar_lados(b.cascara(np.where(_V[:, 0] < 0, campo, -1), aire, 5, donde=b.region(*r), fino=True, grueso=.012))


def capa():
    """Del cuello a los talones: pasa por arriba de los hombros y cae por detrás de los brazos, en pliegues; el ruedo, a jirones."""
    f, c = 34, 44
    t = np.linspace(0, 1, f)
    z_ho = H("brazo_d")[2]
    yc = CU[1]
    zz = np.interp(t, [0, .05, .11, .19, 1], [CU[2] + .034, CU[2] + .020, z_ho + .060, z_ho - .030, .085])
    ax = np.interp(t, [0, .05, .11, .19, .5, 1], [.076, .110, HO + .012, HO + .064, HO + .052, HO + .085])
    ay = np.interp(t, [0, .05, .11, .19, .35, 1], [.076, .100, .118, .150, .165, .225])
    fm = np.radians(np.interp(t, [0, .08, .15, .24, 1], [152, 128, 104, 84, 80]))
    u = np.linspace(-1, 1, c)
    P = np.zeros((f, c, 3))
    for i in range(f):
        fi = u * fm[i]
        k = paso(.10, .75, t[i])
        pl = (np.sin(u * 15 + 1.5 * np.sin(u * 4)) * .7 + np.sin(u * 27 + 2) * .3) * (.006 + .030 * k)
        P[i, :, 0] = np.sin(fi) * (ax[i] + pl)
        P[i, :, 1] = yc + np.cos(fi) * (ay[i] + pl)
        P[i, :, 2] = zz[i]
    # jirones: el ruedo sube y baja, y dos tajos largos
    ruedo = .030 * np.sin(u * 9 + 1) + .022 * np.sin(u * 23) + .020 * np.sin(u * 41 + 2) + .16 * np.exp(-((u - .34) / .035) ** 2) + .11 * np.exp(-((u + .46) / .030) ** 2)
    P[..., 2] += np.maximum(ruedo, -.05)[None] * (np.linspace(0, 1, f)[:, None] ** 3)
    # que no se meta en la espalda
    m = B.tela(P[:, ::-1], .005)
    V = m["V"]
    for i, p in enumerate(V):
        q, n, _, d = b.arbol().find_nearest(p.tolist())
        d_ = (p - G(q)) @ G(n)
        if d_ < .028 and np.linalg.norm(p - G(q)) < .06:
            V[i] = p + G(n) * (.028 - d_)
    W, N = b.cerca_de(V)[0], list(B.E.HUESOS)
    tt = np.interp(V[:, 2], zz[::-1], t[::-1])
    a0, a1, a2 = paso(.10, .30, tt)[:, None], paso(.38, .62, tt)[:, None], paso(.62, .88, tt)[:, None]
    e = lambda n: np.eye(len(N))[N.index(n)][None]
    torso = np.zeros_like(W)
    for n in ("pecho", "clavicula_d", "clavicula_i", "cuello"):
        torso[:, N.index(n)] = W[:, N.index(n)]
    for l in "di":
        torso[:, N.index(f"clavicula_{l}")] += W[:, N.index(f"brazo_{l}")] * .8
        torso[:, N.index("pecho")] += W[:, N.index(f"brazo_{l}")] * .2
    torso[:, N.index("pecho")] += 1 - torso.sum(1)
    W = torso * (1 - a0) + a0 * (e("capa") * (1 - a1) + a1 * (e("capa_baja") * (1 - a2) + a2 * e("capa_cola")))
    return dict(m, W=W)


def cuello_de_la_capa():
    """El cuello parado, como un plato alrededor de la garganta."""
    th = np.radians(np.linspace(-150, 150, 40))
    P = np.zeros((6, 40, 3))
    for i, r in enumerate(np.linspace(0, 1, 6)):
        a = .076 + .060 * r + .004 * np.sin(th * 7) * r
        P[i] = np.stack([np.sin(th) * a * 1.12, CU[1] + .004 + np.cos(th) * a, np.full(40, CU[2] + .036 + .030 * r ** 1.6 + .006 * np.sin(th * 5) * r)], 1)
    m = B.tela(P[:, ::-1], .007)
    return m


# ---------------------------------------------------------------- el hacha: mira para +x, el mango va por z
O = B.E.ORIGEN["espada"]
LARGA, ABAJO = .52, .46


def hacha():
    z = np.linspace(-ABAJO, LARGA, 14)
    mango = B.tubo(np.stack([O[0] + .004 * np.sin(z * 9), np.full(14, O[1]), O[2] + z], 1), np.linspace(.0135, .0155, 14), 9)
    ata = [B.tubo(np.stack([np.full(9, O[0]), np.full(9, O[1]), O[2] + np.linspace(a, c, 9)], 1), [.0155, .0195, .018, .020, .018, .020, .018, .0195, .0155], 9) for a, c in ((-.07, .02), (LARGA - .30, LARGA - .24), (-ABAJO, -ABAJO + .03))]
    # la media luna: v de punta a punta del filo, u del mango al filo
    zc = LARGA - .10
    s = np.linspace(-1, 1, 25)
    filo = np.stack([.232 - .108 * s ** 2 - .040 * s ** 4 + .012 * s, zc + .215 * s + .030 * s ** 3], 1)
    lomo = np.stack([.014 + .070 * np.abs(s) ** 1.7, zc + np.sign(s) * (.040 * np.minimum(np.abs(s) / .35, 1) + .148 * np.clip((np.abs(s) - .35) / .65, 0, 1) ** 1.1)], 1)
    caras = []
    for lado in (1, -1):
        P = np.zeros((9, 25, 3))
        for i, r in enumerate(np.linspace(0, 1, 9)):
            q = lomo + (filo - lomo) * r
            g = .013 * (1 - r) ** .6 * (1 - .75 * np.abs(s) ** 3) + .0006
            P[i] = np.stack([O[0] + q[:, 0], O[1] + lado * g, O[2] + q[:, 1]], 1)
        caras.append(P)
    a = B.grilla(caras[0])
    if M_vol(a, [0, 1, 0]) < 0:
        a = dict(a, T=a["T"][:, ::-1], UV=a["UV"][:, ::-1])
    c = B.grilla(caras[1])
    if M_vol(c, [0, -1, 0]) < 0:
        c = dict(c, T=c["T"][:, ::-1], UV=c["UV"][:, ::-1])
    canto = [B.tela(np.stack([caras[0][0], caras[1][0]]), .0008)]
    media = B.juntar(B.en_cuadro(a, 0, 0, .49, 1), B.en_cuadro(c, .51, 0, .49, 1), B.en_cuadro(canto[0], .495, 0, .01, 1))
    # el ojo del hacha y el martillo de atrás
    cubo = B.tubo(np.stack([np.full(7, O[0]), np.full(7, O[1]), O[2] + zc + np.linspace(-.062, .062, 7)], 1), [.021, .025, .023, .023, .023, .025, .021], 10)
    mart = B.tubo(np.stack([O[0] - np.array([.005, .030, .046, .050, .072, .076]), np.full(6, O[1]), np.full(6, O[2] + zc)], 1), [.022, .019, .021, .027, .029, .024], 8)
    return mango, B.juntar(*ata), media, B.juntar(B.en_cuadro(cubo, 0, 0, .5, 1), B.en_cuadro(mart, .5, 0, .5, 1))


def M_vol(m, d):
    q = m["V"][m["T"]]
    return (np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) @ np.array(d, float)).sum()


# ---------------------------------------------------------------- las pieles
def escamas(L, grande, chica, f1=36, f2=70, s=0):
    """Cuero de cocodrilo: placas grandes donde grande = 1 y chicas en lo demás. Devuelve (centro de la escama 0-1, surco 0-1, número)."""
    P = L.P + .004 * np.stack([nubes(L.P, 20, 2, s + i) for i in range(3)], 1)
    _, b1, c1 = B.celdas(P, f1, s + 5, .62)
    _, b2, c2 = B.celdas(P, f2, s + 6, .70)
    k = np.clip(grande, 0, 1)
    borde = b1 * k + b2 * (1 - k)
    alto = (paso(0, .34, b1) * .0052) * k + (paso(0, .36, b2) * .0024) * (1 - k)
    return paso(.05, .55, borde), paso(.10, .02, borde), c1 * k + c2 * (1 - k), alto


def _cuero_de_lagarto(L, grande, vientre, s=0):
    P = L.P
    lomo_, surco, cual, alto = escamas(L, grande, None, s=s)
    n1, n2 = nubes(P, 6, 4, s + 1), nubes(P, 40, 3, s + 2)
    base = mezcla((.44, .47, .17), (.19, .25, .11), paso(-.30, .35, n1 + .3 * n2))
    base = mezcla(base, (.36, .32, .14), .5 * paso(.1, .5, nubes(P, 11, 3, s + 9)))
    base = mezcla(base, (.68, .64, .40), .75 * vientre)
    base = base * (.80 + .42 * cual)[:, None]
    base = mezcla(base, (.72, .72, .50), .34 * lomo_ * paso(.3, .9, L.ao))
    base = mezcla(base, (.055, .06, .035), .80 * surco)
    base = base * (1 - .45 * paso(.72, .18, L.ao) - .25 * paso(0, -.004, L.lomo))[:, None]
    L.color = base
    L.alto = alto + .0008 * n2
    L.rug = .46 + .22 * surco + .08 * n2
    L.pasa = np.full(len(P), .12)


def piel(L):
    P, V = L.P, L.V0
    atras = paso(-.3, .6, L.N[:, 1])
    brazo = paso(.12, .16, np.abs(V[:, 0]))
    grande = np.clip(.25 + .75 * np.maximum(atras, .8 * paso(-.2, .5, np.abs(L.N[:, 0]))), 0, 1) * paso(.285, .265, np.abs(V[:, 0])) * paso(.06, .09, V[:, 2])
    dentro = paso(.2, -.5, L.N[:, 1] * .6 + np.sign(P[:, 0]) * L.N[:, 0]) * .55
    _cuero_de_lagarto(L, grande, dentro, 0)
    barro = paso(.10, 0, P[:, 2] + .03 * nubes(P, 30, 2, 5))
    L.color = mezcla(L.color, (.34, .26, .18), .55 * barro)


def craneo(L):
    q = L.P - C0
    arriba = paso(-.1, .7, L.N[:, 2])
    garganta = paso(.1, -.6, L.N[:, 2]) * paso(.03, -.02, q[:, 1] + .4 * q[:, 2])
    hocico = paso(-.06, -.11, q[:, 1])
    cuello = paso(-.02, -.06, q[:, 2])
    _cuero_de_lagarto(L, np.clip(.85 * cuello * paso(-.2, .4, L.N[:, 1]) + .35 * arriba * (1 - hocico), 0, 1), garganta, 3)
    n = nubes(L.P, 70, 3, 31)
    ojo = np.exp(-(((np.stack([np.abs(q[:, 0]), q[:, 1], q[:, 2]], 1) - [.050, -.056, .016]) / [.02, .015, .010]) ** 2).sum(1))
    L.color = mezcla(L.color, (.05, .045, .02), .85 * np.clip(ojo * 1.3, 0, 1))
    nar = np.exp(-(((np.stack([np.abs(q[:, 0]), q[:, 1], q[:, 2]], 1) - [.0165, -.198, .018]) / [.0060, .008, .0055]) ** 2).sum(1))
    L.color = mezcla(L.color, (.03, .02, .015), np.clip(nar * 1.5, 0, 1))
    L.alto -= .004 * nar
    # la boca: el borde del labio, rosado y con el paladar oscuro
    boca = paso(-.0085, -.013, q[:, 2]) * paso(-.045, -.060, q[:, 1]) * paso(-.2, -.6, L.N[:, 2])
    L.color = mezcla(L.color, (.34, .10, .09), .9 * boca)
    L.alto -= .0025 * boca
    L.alto += .0016 * np.sin(q[:, 1] * 330) * hocico * arriba * paso(.2, .8, np.abs(L.N[:, 0]))


def quijada_(L):
    q = L.P - C0
    _cuero_de_lagarto(L, np.zeros(len(q)), paso(.3, -.4, L.N[:, 2]) * .8, 3)
    adentro = paso(.45, .75, L.N[:, 2])
    L.color = mezcla(L.color, (.38, .11, .10), .92 * adentro)
    L.alto, L.rug = L.alto * (1 - adentro), L.rug * (1 - .5 * adentro)


def ojos(L):
    v, u = L.uv[:, 1], L.uv[:, 0] * 2 * np.pi
    L.color = mezcla((.85, .62, .10), (.78, .30, .03), paso(.10, .30, v))
    x, z = v * np.cos(u), v * np.sin(u)
    L.color = mezcla(L.color, (.01, .01, .01), paso(.050, .035, np.abs(x)) * paso(.26, .22, np.abs(z)))
    L.color = mezcla(L.color, (.10, .05, .02), paso(.30, .36, v))
    L.rug, L.ao = np.full(len(v), .10), np.maximum(L.ao, .75)


def diente(L):
    B.hueso(L, (.86, .80, .62), (.50, .38, .20), s=13)


def cuerno(L):
    B.hueso(L, (.62, .55, .40), (.15, .12, .07), s=14)
    v = L.uv[:, 1]
    L.alto += .0012 * np.sin(v * 70) * paso(.8, .3, v)


def una(L):
    B.hueso(L, (.70, .64, .48), (.14, .10, .07), s=15)


def coraza_(L):
    B.cuero(L, (.47, .27, .20), (.17, .085, .06), 42, 6)
    P = L.P
    n = nubes(P, 10, 4, 44)
    L.color = mezcla(L.color, (.60, .40, .30), .45 * paso(.05, .5, n) * paso(-.002, .003, L.lomo))
    L.color = L.color * (1 - .40 * paso(0, -.004, L.lomo))[:, None]
    # nervios repujados y el ribete
    z = P[:, 2] - H("columna")[2]
    for z0 in (.0, .055, .110):
        k = paso(.0060, .002, np.abs(z - z0 - .10 * np.abs(P[:, 0]) + .01 * n))
        L.alto -= .0022 * k
        L.color = L.color * (1 - .35 * k)[:, None]
    k = paso(.0055, .002, np.abs(P[:, 0]))
    L.alto -= .003 * k
    L.color = L.color * (1 - .45 * k)[:, None]


def placas(L):
    """Los brazales y las grebas: escamas de metal claro, en hileras que se tapan una a la otra."""
    P = L.P
    F = 46
    v = np.where(np.abs(P[:, 0]) > .17, (np.abs(P[:, 0]) * .72 - P[:, 2] * .69), -P[:, 2]) * F
    ang = np.where(np.abs(P[:, 0]) > .17, np.arctan2(L.N[:, 1], (np.abs(P[:, 0]) > 0) * (L.N[:, 2] + L.N[:, 0] * np.sign(P[:, 0]))), np.arctan2(L.N[:, 1], L.N[:, 0])) * 2.6
    fila = np.floor(v)
    a = ang + .5 * (fila % 2)
    x, y = a - np.floor(a) - .5, v - fila
    filo = y - (.62 + .38 * np.sqrt(np.clip(1 - (2 * x) ** 2, 0, 1)))
    alto = np.where(filo < 0, y, y - 1)
    B.hierro(L, .74, .20, 16)
    azar = B._azar(np.floor(a).astype(np.int64), fila.astype(np.int64), np.zeros(len(a), np.int64), 4)
    L.color = L.color * (.80 + .30 * azar)[:, None]
    borde = paso(.12, .0, np.abs(filo))
    L.color = mezcla(L.color, (.10, .085, .07), .72 * borde)
    L.alto = .0028 * alto - .002 * borde + L.alto
    L.metal, L.rug = L.metal * .62 * (1 - .6 * borde), L.rug + .10


def capa_(L):
    P = L.P
    n, g = nubes(P * [1, 1, .35], 13, 4, 50), nubes(P, 60, 3, 51)
    fibra = nubes(P * [3.0, 3.0, .35], 60, 3, 52)
    v = L.uv[:, 1]
    L.color = mezcla((.62, .37, .27), (.38, .19, .14), paso(-.35, .35, n)) * (1 + .13 * fibra + .10 * g)[:, None]
    L.color = mezcla(L.color, (.72, .52, .36), .45 * paso(.05, .5, nubes(P * [1, 1, .5], 9, 3, 54)))
    L.color = L.color * (.72 + .28 * paso(-.006, .006, L.lomo))[:, None]
    L.color = mezcla(L.color, (.15, .10, .075), .75 * paso(.72, 1.0, v + .20 * n))
    L.alto, L.rug = .0007 * fibra + .003 * n, np.full(len(v), .90)
    L.pasa = np.full(len(v), .5)


def mango_(L):
    L.P = (L.P - O) @ R0 + O
    B.madera(L, (.30, .20, .13), (.09, .06, .04), 2, 9)
    L.rug -= .2 * paso(.12, .06, np.abs(L.P[:, 2] - O[2]))


def ata_(L):
    h = np.sin((L.uv[:, 1] * 22 + L.uv[:, 0]) * 2 * np.pi)
    L.color = mezcla((.46, .28, .20), (.15, .08, .06), np.clip(.45 - .4 * h + nubes(L.P, 90, 2, 12) * .4, 0, 1))
    L.alto, L.rug = h * .0012, np.full(len(h), .8)


def luna(L):
    L.P = (L.P - O) @ R0 + O
    B.hierro(L, .84, .12, 10)
    r = L.uv[:, 1]
    filo = paso(.74, .80, r)
    raya = nubes(L.P * [1, 1, 6], 40, 2, 21)
    L.color = mezcla(L.color, (.95, .95, .95), .8 * filo * paso(-.6, .1, raya))
    L.metal = L.metal * .55
    L.rug = (L.rug + .10) * (1 - filo) + (.26 + .10 * raya) * filo
    g = nubes(L.P, 34, 3, 11)
    # el grabado: una media luna fina, y las marcas del martillo
    k = paso(.018, .006, np.abs(r - .56)) + paso(.018, .006, np.abs(r - .62))
    L.alto = .0030 * g * (1 - filo) - .0020 * k - .003 * paso(.72, .76, r) * paso(.80, .76, r)
    L.color = L.color * (1 - .45 * np.clip(k, 0, 1))[:, None]
    sangre = paso(.32, .60, nubes(L.P, 9, 4, 23)) * paso(.45, .9, r)
    L.color, L.metal = mezcla(L.color, (.20, .035, .025), .62 * sangre), L.metal * (1 - .7 * sangre)


def fierro(L):
    B.hierro(L, .50, .45, 18)


H0 = unidad(V3(-.45, -.10, .89))
_x = unidad(np.array([-1.0, 0, 0]) - H0 * -H0[0])
R0 = np.stack([_x, np.cross(H0, _x), H0], 1)                        # en la pose de modelado, el filo mira para afuera
mango, ata, media, cubo = (B.girar(m, R0, O) for m in hacha())

tapa = b.region("cabeza") | (b.region("cuello") & (medio(_V[:, 2]) > CU[2] + .02))
tapa |= b.region("torso", "cadera") & (medio(_V[:, 2]) > H("muslo_d")[2] + .03) & (medio(_V[:, 2]) < CU[2] - .03) & (medio(np.abs(_V[:, 0])) < HO * .86)
EN_T = (380, 690, 230, 200)
b.sumar(B.Pieza("cuerpo", b.piel(tapa), piel, (2650, 770, 290), cuida=lambda V: 1 - .35 * (np.abs(V[:, 0]) > abs(H("mano_d")[0])) - .3 * (V[:, 2] < .04)),
        B.Pieza("cabeza", cabeza(), craneo, (2000, 600, 230), B.CABEZA, cuida=lambda V: 1 + 1.5 * (V[:, 1] < C0[1] - .02)),
        B.Pieza("quijada", quijada(), quijada_, (420, 120, 40), (612, 690, 120, 110), hueso="mandibula"),
        B.Pieza("dientes", dientes(True), diente, (270, 50, 0), (612, 806, 30, 40), hueso="cabeza"),
        B.Pieza("dientes de abajo", dientes(False), diente, (240, 50, 0), (646, 806, 30, 40), hueso="mandibula"),
        B.Pieza("cuernos", cuernos(), cuerno, (420, 130, 50), (680, 806, 52, 84), hueso="cabeza"),
        B.Pieza("garras", garras(True), una, (330, 120, 0), (612, 850, 30, 40)),
        B.Pieza("garras de los pies", garras(False), una, (330, 120, 0), (646, 850, 30, 40)),
        B.Pieza("coraza", coraza(), coraza_, (1200, 340, 150), EN_T),
        B.Pieza("brazales", brazal("antebrazo", .10, .93), placas, (560, 150, 60), (738, 690, 100, 200)),
        B.Pieza("grebas", brazal("pierna", .06, .90, .011), placas, (640, 180, 80), (844, 690, 100, 200)),
        B.Pieza("capa", capa(), capa_, (1300, 380, 170), (380, 894, 400, 126)),
        B.Pieza("cuello", cuello_de_la_capa(), capa_, (360, 100, 30), (784, 988, 160, 32), hueso="pecho"),
        B.Pieza("mango", mango, mango_, (200, 60, 20), (950, 690, 30, 200), hueso="espada"),
        B.Pieza("ataduras", ata, ata_, (240, 40, 0), (984, 690, 36, 100), hueso="espada"),
        B.Pieza("media luna", media, luna, (420, 130, 50), (784, 894, 236, 90), hueso="espada"),
        B.Pieza("cubo", cubo, fierro, (240, 70, 20), (984, 796, 36, 90), hueso="espada"))
for s in (-1, 1):
    b.sumar(B.Pieza("ojo", B.bola(C0 + [s * .0405, -.056, .0165], .0112, 12, 8, frente=(s * .95, -.45, .10)), ojos, (90, 24, 0), (962, 4 + 60, 40, 40), hueso="cabeza", rayos=False))

# ---------------------------------------------------------------- cómo se mueve
Q = b.pose
CAB, giro, curva = Q.CAB, Q.giro, Q.curva
sen, cos = (lambda x: np.sin(2 * np.pi * x)), (lambda x: np.cos(2 * np.pi * x))
BRAZO = float(B.E.LARGO_BRAZO)
Xm = abs(CAB["muslo_d"][0])
K = _V[:, 2].max() / ALTO
PASO = .95


def arma(P, filo=None, inclina=0):
    """El hacha en la mano derecha; filo: para dónde mira la media luna."""
    z = P.espada_en_mano(True, inclina=inclina)
    if filo is not None:
        f = np.asarray(filo, float)
        x = unidad(f - z * (f @ z))
        P.R["espada"] = np.stack([x, np.cross(z, x), z], 1)
    P.R["espada"] = P.R["espada"] @ R0.T
    return z


def segunda(P, a, codo=(.8, .4, -.3)):
    """La mano izquierda agarra el mango, a esa distancia de la derecha."""
    z = P.R["espada"] @ R0 @ V3(0, 0, 1)
    P.brazo_mango("i", P.h["espada"] + z * a, codo, z)


def fin(P, vuelo=0.0, lado=0.0, cola=None, boca=0.0, caida=0.0):
    P.faldas(1.0, caida)
    P.capa(vuelo, lado, caida)
    P.hijo("capa_cola", giro(Q.X, vuelo * .6 if cola is None else cola))
    P.hijo("mandibula", giro(Q.X, boca))
    return P


def quieto(t, T):
    """Erguido y pesado, con el hacha cruzada; respira por la boca, y la cabeza va de lado a lado."""
    f = t / T
    r = sen(2 * f)
    P = Q.Pose()
    P.tronco(pos=(.014 * sen(f), .006, -.022 - .004 * r), cadera=(5, -8 + 2 * sen(f), 2 * sen(f)), columna=(5 + r, 2, 0), pecho=(8 - 2 * r, 2, -1.5 * sen(f)), cabeza=(6 + 2 * r, curva(f, [(0, -16), (.22, -20), (.40, 18), (.68, 22), (.85, -4)], 1), 3 * sen(f)), mirada=.94)
    for l, s in (("d", -1), ("i", 1)):
        P.hombro(l, 2 + 2.5 * r, 3)
        P.pierna(l, (s * (Xm + .035), -.030 if l == "d" else .035, 0), 0, s * 20, rodilla=(s * .35, -1, .1))
    P.brazo_mango("d", (-.300, -.150, .505 + .005 * r), (-.8, .5, -.3), (.42 + .02 * sen(f), -.80, -.18))
    arma(P, (0, -.4, -1))
    P.brazo("i", P.punto("pecho", CAB["brazo_i"]) + [.110, -.060 + .010 * sen(f), -BRAZO * .88], (.7, .6, .1), palma=(-1, .1, 0))
    P.mano("i", .42 + .16 * r)
    return fin(P, 3 + 1.5 * r, 2 * sen(f), 2 * r, 9 + 5 * r)


def pie(f, largo, alto):
    f %= 1
    A = .56
    if f < A:
        return largo * (f / A - .5) * A / .56, 0.0, curva(f, [(0, -16), (.06, 0), (.33, 5), (A, 48)])
    q = (f - A) / (1 - A)
    s = q * q * (3 - 2 * q)
    return largo * (.5 - s), alto * np.sin(np.pi * q) ** 1.1, curva(q, [(0, 48), (.4, 34), (.85, -16), (1, -16)])


def caminar(t, T):
    """A trancos largos, echado hacia adelante, con la capa detrás."""
    f = t / T
    P = Q.Pose()
    P.tronco(pos=(-.022 * sen(f - .03), .030, -.058 + .024 * cos(2 * (f - .32))), cadera=(14, 11 * cos(f), 5 * sen(f)), columna=(10 + 2 * cos(2 * f), -9 * cos(f), -4 * sen(f)), pecho=(12 - 2 * cos(2 * f), -11 * cos(f - .03), -4 * sen(f)),
             cabeza=(4 + 3 * cos(2 * (f - .12)), 3 * cos(f), 3 * sen(f)), mirada=.94)
    largo = PASO * K * .56
    for l, s, d in (("d", -1, 0), ("i", 1, .5)):
        y, z, al = pie(f + d, largo, .095)
        P.hombro(l, 3 + 3 * cos(2 * f), 10 * -cos(f + d))
        P.pierna(l, (s * (Xm + .012), y + .012, z), al, s * 10, rodilla=(s * .28, -1, .2))
    v = -cos(f - .04)
    P.brazo_mango("d", P.punto("pecho", CAB["brazo_d"]) + V3(-.120, -.085 - .110 * v, -.290 + .035 * abs(v)), (-.9, .5, .1), (.18, -1, .02 + .26 * sen(f + .05)))
    arma(P, (0, -.3, -1))
    P.brazo("i", P.punto("pecho", CAB["brazo_i"]) + V3(.100, -.040 + .170 * v, -.310 + .055 * abs(v)), (.9, .5, .15), palma=(-1, .3, 0))
    P.mano("i", .55)
    return fin(P, 24 + 7 * cos(2 * (f - .2)), 4 * sen(f - .1), 14 + 10 * cos(2 * (f - .35)), 12 + 4 * cos(2 * f))


# ---------------------------------------------------------------- la pelea, como en 1997
GOLPE = .50                                                      # cuando la simulación saca la vida
_M, _H = V3(-.165, -.290, .640), V3(-.36, -.40, .84)             # la guardia: el hacha con las dos manos, cruzada delante del pecho y con la hoja arriba
_F = V3(.2, -1, -.2)
_PD, _PI = V3(-(Xm + .055), .085, 0), V3(Xm + .045, -.075, 0)
_TELAS = {}
LARGO = 26 / 30


def _torso(P, pos, inclina, tuerce=0.0, cab=6.0, gira=0.0, mirada=.90, ladea=0.0, curvo=(.30, .33, .37)):
    P.tronco(pos=pos, cadera=(inclina * curvo[0], tuerce * .34, ladea * .4), columna=(inclina * curvo[1], tuerce * .30, ladea * .3), pecho=(inclina * curvo[2], tuerce * .36, ladea * .3), cabeza=(cab, gira, 0), mirada=mirada)


def _dos_manos(P, puno, hoja, filo, sube=0.0, baja=-.215, codo_d=(-.8, .45, -.3), codo_i=(.8, .40, -.3)):
    for l in "di":
        P.hombro(l, 3 + sube, 8)
    P.brazo_mango("d", puno, codo_d, hoja)
    arma(P, filo)
    segunda(P, baja, codo_i)


def _viste(nombre, cuerpo, dura, gira=False, ladea=None, calma=.22, espaldas=False, aire=5.5, peso=6.0):
    """El movimiento entero: el cuerpo, y la capa que lo sigue por su cuenta."""
    def f(t, T):
        if nombre not in _TELAS:
            _TELAS[nombre] = Tela(cuerpo, dura, Q, ("capa", "capa_baja", "capa_cola"), gira=gira, calma=calma, aire=aire, peso=peso)
        P = cuerpo(t)
        e = float(Q.suave(.16, .46, t)) if espaldas else 0.0
        P.faldas(1.0, e)
        _TELAS[nombre](P, t, ladea(t) if ladea else 0.0, e)
        return P
    f.__doc__ = cuerpo.__doc__
    return dura, f


def _guardia(t):
    """Plantado, con las rodillas flojas; el peso va y viene y el hacha respira con él."""
    f = t / 1.6
    r = sen(f)
    P = Q.Pose()
    _torso(P, (.012 * sen(f), .010 + .010 * (cos(f) - 1), -.075 - .010 * r), 30 + 2.5 * r, -12, 4 + r, -4 + 2 * sen(f))
    P.pierna("d", _PD, 0, -26, rodilla=(-.5, -1, .1))
    P.pierna("i", _PI, 0, 14, rodilla=(.35, -1, .1))
    _dos_manos(P, _M + V3(.004 * sen(f + .1), -.004 * r, .009 * sen(f - .08)), _H + V3(.02 * r, .03 * sen(f - .1), 0), _F)
    P.hijo("mandibula", giro(Q.X, 11 + 5 * r))
    return P


def _de_arriba(t):
    """El hachazo de pie: se yergue en puntas con el hacha colgando a la espalda, y la baja hasta el suelo con todo el peso, dando el paso."""
    t = t if t < .62 else .62 + (t - .62) * .38 / (LARGO - .62)      # la simulación vuelve a atacar a los 0,83 s
    c, g = Ritmo(t), GOLPE
    P = Q.Pose()
    _torso(P, c((0, (0, .010, -.075)), (.10, (0, .030, -.095)), (.30, (0, .055, .030)), (.38, (0, .025, .015)), (g, (0, -.090, -.105)), (.57, (0, -.105, -.135)), (.72, (0, -.095, -.125)), (1.0, (0, .010, -.075))),
           c((0, 30), (.10, 35), (.31, -36), (.38, -26), (g, 58), (.59, 84), (.74, 78), (1.0, 30)), c((0, -12), (.30, -6), (g, 4), (.72, 4), (1.0, -12)), c((0, 4), (.31, -10), (g, 14), (.60, 26), (1.0, 4)), c((0, -4), (.3, 0), (1.0, -4)))
    P.pierna("d", _PD, c((0, 0), (.12, 0), (.30, 24), (.40, 26), (g, 38), (.60, 42), (.74, 38), (.95, 0), (1.0, 0)), -26, rodilla=(-.5, -1, .1))
    P.pierna("i", c((0, _PI), (.14, _PI), (.30, _PI + [0, -.02, .055]), (.43, _PI + [0, -.125, 0]), (.76, _PI + [0, -.125, 0]), (.86, _PI + [0, -.06, .03]), (.96, _PI), (1.0, _PI)), c((0, 0), (.16, 10), (.31, -14), (.43, 0), (1.0, 0)), 14, rodilla=(.35, -1, .1))
    _dos_manos(P, c((0, _M), (.10, (-.150, -.300, .760)), (.20, (-.110, -.170, 1.060)), (.31, (-.060, .060, 1.170)), (.39, (-.045, -.060, 1.200)), (.45, (-.035, -.340, .960)), (g, (-.030, -.420, .600)), (.57, (-.020, -.390, .420)), (.74, (-.020, -.380, .425)), (.88, (-.12, -.33, .53)), (1.0, _M)),
               c((0, _H), (.10, (-.20, -.30, .92)), (.20, (-.05, .45, .90)), (.31, (.02, .95, -.28)), (.39, (.02, .80, .55)), (.45, (0, -.62, .78)), (g, (0, -1, -.16)), (.57, (0, -1, -.52)), (.74, (0, -1, -.51)), (.88, (-.22, -.95, .25)), (1.0, _H)),
               c((0, _F), (.20, (0, -.9, .4)), (.31, (0, .3, 1)), (.39, (0, -.6, .8)), (.45, (0, -.8, -.6)), (g, (0, .2, -1)), (.74, (0, .6, -1)), (1.0, _F)), c((0, 0), (.30, 22), (g, 6), (1.0, 0)))
    P.hijo("mandibula", giro(Q.X, c((0, 11), (.28, 14), (.42, 36), (.60, 34), (1.0, 11))))
    return P


def _salto(t):
    """El otro: se agazapa con el hacha atrás, salta arqueado y la descarga cayendo hecho un ovillo, con la capa inflada encima."""
    t = t if t < .62 else .62 + (t - .62) * .38 / (LARGO - .62)      # la simulación vuelve a atacar a los 0,83 s
    c, g = Ritmo(t), GOLPE
    P = Q.Pose()
    _torso(P, c((0, (0, .010, -.075)), (.13, (-.01, .050, -.190)), (.24, (0, .030, .040)), (.33, (0, -.020, .135)), (.41, (0, -.070, .050)), (g, (.0, -.110, -.200)), (.58, (.0, -.105, -.300)), (.74, (.0, -.100, -.285)), (1.0, (0, .010, -.075))),
           c((0, 30), (.13, 58), (.25, -16), (.33, -42), (.40, -10), (g, 62), (.59, 96), (.76, 90), (1.0, 30)), c((0, -12), (.13, -34), (.33, -22), (g, 8), (.60, 14), (.76, 12), (1.0, -12)), c((0, 4), (.13, 10), (.33, -22), (g, 16), (.60, 34), (1.0, 4)), c((0, -4), (.3, 0), (1.0, -4)))
    P.pierna("d", c((0, _PD), (.20, _PD), (.33, _PD + [-.01, .10, .215]), (.42, _PD + [-.01, .10, .13]), (.51, _PD + [-.015, .055, 0]), (.76, _PD + [-.015, .055, 0]), (.88, _PD + [0, .03, .025]), (.97, _PD), (1.0, _PD)),
             c((0, 0), (.13, 12), (.22, 50), (.33, 66), (.42, 60), (.52, 50), (.76, 48), (.95, 0), (1.0, 0)), -26, rodilla=(-.55, -1, -.1))
    P.pierna("i", c((0, _PI), (.20, _PI), (.33, _PI + [.01, -.030, .240]), (.42, _PI + [.01, -.10, .13]), (.50, _PI + [.01, -.125, 0]), (.76, _PI + [.01, -.125, 0]), (.88, _PI + [0, -.06, .03]), (.97, _PI), (1.0, _PI)),
             c((0, 0), (.13, 6), (.22, 40), (.33, 52), (.42, 16), (.50, 6), (.60, 22), (.76, 20), (.95, 0), (1.0, 0)), 14, rodilla=(.50, -1, .0))
    _dos_manos(P, c((0, _M), (.13, (-.270, -.060, .510)), (.23, (-.200, -.040, .960)), (.33, (-.075, .070, 1.250)), (.40, (-.045, -.120, 1.230)), (.45, (-.030, -.370, .930)), (g, (-.020, -.430, .520)), (.57, (-.010, -.390, .315)), (.75, (-.010, -.380, .315)), (.88, (-.12, -.33, .48)), (1.0, _M)),
               c((0, _H), (.13, (-.42, .72, .55)), (.23, (-.25, .90, .40)), (.33, (.0, .90, -.45)), (.40, (.02, .72, .68)), (.45, (0, -.70, .70)), (g, (0, -1, -.14)), (.57, (0, -1, -.27)), (.75, (0, -1, -.27)), (.88, (-.22, -.95, .30)), (1.0, _H)),
               c((0, _F), (.13, (-.5, -.5, .8)), (.23, (0, -.4, 1)), (.33, (0, .4, 1)), (.40, (0, -.7, .7)), (.45, (0, -.8, -.6)), (g, (0, .2, -1)), (.75, (0, .4, -1)), (1.0, _F)), c((0, 0), (.33, 22), (g, 6), (1.0, 0)))
    P.hijo("mandibula", giro(Q.X, c((0, 11), (.13, 5), (.34, 38), (.60, 32), (1.0, 11))))
    return P


def _golpeado(t):
    """Encaja: el pecho se le hunde para atrás y afirma el pie; el hacha llega después."""
    c = Ritmo(t)
    k, z = c((0, 0), (.09, 1), (.25, .42), (.38, -.10), (.5, 0)), c((0, 0), (.14, 1), (.29, .3), (.42, -.12), (.5, 0))
    P = Q.Pose()
    _torso(P, (.0, .010 + .050 * k, -.075 - .045 * c((0, 0), (.18, 1), (.5, 0))), 30 - 34 * k, -12 - 12 * k, 4 - 22 * z, -4 + 20 * z, ladea=7 * k)
    P.pierna("d", _PD, 0, -26, rodilla=(-.5, -1, .1))
    P.pierna("i", _PI + [0, 0, .015 * max(k, 0)], -12 * max(k, 0), 14, rodilla=(.35, -1, .1))
    _dos_manos(P, _M + V3(-.02, .045, .035) * z, _H + V3(-.15, .35, 0) * z, _F)
    P.hijo("mandibula", giro(Q.X, 11 + 24 * max(z, 0)))
    return P


def _morir(t):
    """El golpe lo endereza, se le abren los brazos, se le va el hacha y se desploma de espaldas sobre la capa; el lomo pica y los brazos llegan después."""
    c = Ritmo(t)
    baja = CAB["cadera"][2]
    P = Q.Pose()
    P.tronco(pos=c((0, (0, .010, -.075)), (.12, (.01, .06, -.03)), (.30, (.02, .13, -.17)), (.50, (.04, .24, -baja + .112)), (.60, (.04, .25, -baja + .134)), (.72, (.04, .25, -baja + .110)), (1.0, (.04, .25, -baja + .108))),
             cadera=(c((0, 9), (.12, -12), (.30, -36), (.50, -88), (.60, -80), (.74, -84), (1.0, -83)), c((0, -4), (.14, 10), (.50, 18), (1.0, 20)), 0), columna=(c((0, 10), (.12, -16), (.50, 6), (.62, 2), (.76, 5), (1.0, 5)), c((0, -4), (.3, 0), (1.0, 0)), c((0, 0), (.50, 8), (1.0, 8))),
             pecho=(c((0, 11), (.12, -20), (.36, 6), (.50, 4), (.62, -2), (.78, 4), (1.0, 4)), c((0, -4), (.3, 0), (1.0, 0)), 0), cabeza=(c((0, 4), (.13, -42), (.34, -48), (.52, -84), (.64, -56), (.80, -66), (1.0, -66)), c((0, -4), (.52, 26), (1.0, 46)), 0), mirada=.85)
    P.hombro("d", 8), P.hombro("i", 8)
    P.pierna("d", c((0, _PD), (.20, _PD + [0, -.02, 0]), (.34, _PD + [0, -.14, .02]), (.52, _PD + [-.02, -.25, .03]), (.62, _PD + [-.045, -.265, 0]), (1.0, _PD + [-.045, -.265, 0])), c((0, 0), (.34, -10), (.62, -34), (.8, -40), (1.0, -40)), -24, rodilla=(-.5, -.5, 1))
    P.pierna("i", c((0, _PI), (.10, _PI + [0, 0, .02]), (.28, _PI + [.01, -.10, .14]), (.46, _PI + [.04, -.20, .17]), (.62, _PI + [.055, -.205, 0]), (1.0, _PI + [.055, -.205, 0])), c((0, 0), (.28, -26), (.62, -58), (1.0, -62)), 24, rodilla=(.4, -.4, 1))
    k = c((0, 0), (.12, 1), (1.0, 1))
    _dos_manos(P, _M + V3(-.05, .02, .10) * k, _H + V3(-.1, .3, 0) * k, _F)
    hd, hi = P.punto("pecho", CAB["brazo_d"]), P.punto("pecho", CAB["brazo_i"])
    manos_sueltas(Q, P, t, .07, .20, hd + c((0, (-.16, -.18, .10)), (.16, (-.20, -.18, .20)), (.34, (-.24, -.10, .27)), (.54, (-.32, .10, -.12)), (.62, (-.32, .10, -.07)), (.74, (-.32, .11, -.12)), (1.0, (-.32, .11, -.12))),
            hi + c((0, (.10, -.18, .05)), (.18, (.20, -.18, .20)), (.36, (.24, -.14, .24)), (.57, (.31, -.10, -.12)), (.66, (.31, -.10, -.08)), (.79, (.31, -.10, -.12)), (1.0, (.31, -.10, -.12))))
    arma_suelta(P, R0, t, .10, .56, (-.50, -.30, .026), (.75, -1, 0), (-1, -.75, 0))
    P.hijo("mandibula", giro(Q.X, c((0, 11), (.12, 36), (.6, 30), (1.0, 22))))
    return P


def _de_cara(t):
    """De atrás: se arquea, se le doblan las rodillas y se va de boca, con la capa cayéndole encima."""
    c = Ritmo(t)
    baja = CAB["cadera"][2]
    P = Q.Pose()
    P.tronco(pos=c((0, (0, .010, -.075)), (.11, (0, -.05, -.05)), (.34, (0, -.12, -.215)), (.44, (0, -.15, -.235)), (.60, (0, -.22, -baja + .160)), (.69, (0, -.22, -baja + .175)), (.80, (0, -.22, -baja + .160)), (1.1, (0, -.22, -baja + .158))),
             cadera=(c((0, 9), (.11, -8), (.34, 14), (.46, 38), (.60, 90), (.70, 84), (.82, 88), (1.1, 88)), c((0, -4), (.6, -12), (1.1, -12)), 0), columna=(c((0, 10), (.11, -16), (.36, 8), (.50, 16), (.62, 0), (1.1, 1)), c((0, -4), (.6, 0), (1.1, 0)), 0),
             pecho=(c((0, 11), (.12, -20), (.36, 10), (.50, 14), (.62, -4), (.76, 0), (1.1, 0)), c((0, -4), (.6, 0), (1.1, 0)), 0), cabeza=(c((0, 4), (.13, -36), (.42, 30), (.60, 40), (.72, 56), (1.1, 54)), c((0, -4), (.45, -10), (.72, -46), (1.1, -50)), 0), mirada=.85)
    P.hombro("d", 8), P.hombro("i", 8)
    P.pierna("d", c((0, _PD), (.18, _PD + [0, 0, .01]), (.38, _PD + [0, .10, .03]), (.60, _PD + [-.01, .27, .085]), (1.1, _PD + [-.01, .28, .080])), c((0, 0), (.18, 30), (.38, 82), (.60, 128), (1.1, 130)), -14, rodilla=(-.25, -1, -.5))
    P.pierna("i", c((0, _PI), (.08, _PI + [0, 0, .02]), (.20, _PI + [0, -.03, 0]), (.32, _PI + [0, .11, .06]), (.44, _PI + [0, .26, .04]), (.62, _PI + [.02, .40, .085]), (1.1, _PI + [.02, .41, .080])), c((0, 0), (.20, 6), (.32, 62), (.44, 92), (.62, 130), (1.1, 132)), 12, rodilla=(.25, -1, -.5))
    k = c((0, 0), (.13, 1), (1.1, 1))
    _dos_manos(P, _M + V3(-.03, -.02, .08) * k, _H + V3(0, -.3, -.3) * k, _F)
    hd, hi = P.punto("pecho", CAB["brazo_d"]), P.punto("pecho", CAB["brazo_i"])
    manos_sueltas(Q, P, t, .10, .26, hd + c((0, (-.14, -.18, .10)), (.16, (-.20, -.20, .18)), (.36, (-.10, -.28, -.16)), (.60, (-.17, -.20, -.10)), (1.1, (-.18, -.19, -.10))),
            hi + c((0, (.10, -.18, .05)), (.18, (.20, -.20, .16)), (.38, (.12, -.26, -.18)), (.62, (.26, -.02, -.10)), (1.1, (.27, .0, -.10))), palma=(0, -.2, -1), polo=(1, .2, .6), piso=.105)
    arma_suelta(P, R0, t, .13, .52, (-.20, -.80, .026), (.80, -1, 0), (-1, -.80, 0), alto=.06)
    P.hijo("mandibula", giro(Q.X, c((0, 11), (.12, 38), (.6, 26), (1.1, 20))))
    return P


PELEA = {"guardia-loop": _viste("guardia", _guardia, 1.6, gira=True, calma=0), "atacar_1": _viste("de arriba", _de_arriba, LARGO, ladea=lambda t: 5 * np.sin(2 * np.pi * t / LARGO) ** 2),
         "atacar_2": _viste("salto", _salto, LARGO, aire=9), "golpeado": _viste("golpeado", _golpeado, .5, calma=.2), "morir": _viste("morir", _morir, 1.0, calma=0, espaldas=True), "morir_2": _viste("de cara", _de_cara, 1.1, calma=0, peso=11)}


if __name__ == "__main__":
    b.sacar({"quieto-loop": (3.6, quieto), "caminar-loop": (.7, caminar), **PELEA}, paso=PASO, mete=(.12, .13, .06))
