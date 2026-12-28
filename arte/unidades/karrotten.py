"""Karrotten: un cuerpo de fibras secas con placas de piedra clara en la cara, los hombros y la cadera, y en lugar de brazos dos látigos de nudos que estira hasta
tres casilleros. Manda su dibujo de 1997 (original.py karrotten). Se arma con brutos.py. 7k-moderno. GPL-3.0-or-later."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import brutos as B
import numpy as np
from fluido import acto, tiembla
from brutos import V3, mezcla, nubes, paso, unidad

ALTO = 1.47                            # casilleros
NUDOS = 10                             # huesos de cada látigo


def cara(P, b):
    """Una máscara: frente alta y lisa, cejas rectas, nariz larga, pómulos y quijada de aristas, boca apretada; casi sin orejas."""
    x = np.abs(P[:, 0])
    k = np.clip((x - .037) / .012, 0, 1) * paso(-.040, -.030, P[:, 1]) * paso(.900, .912, P[:, 2]) * paso(.965, .950, P[:, 2])
    P = P + np.stack([-np.sign(P[:, 0]) * np.maximum(x - .040, 0) * .78 * k, .004 * k, 0 * k], 1)
    P = B.empujar(P, (0, -.094, .951), (.034, .018, .007), (0, -.012, -.002))
    P = B.empujar(P, (.018, -.082, .938), (.011, .012, .008), (0, .009, 0))
    P = B.empujar(P, (0, -.108, .922), (.007, .018, .018), (0, -.007, -.002))
    P = B.empujar(P, (.031, -.070, .925), (.010, .016, .009), (.008, -.007, .003))
    P = B.empujar(P, (.029, -.072, .901), (.011, .016, .012), (-.007, .007, 0))
    P = B.empujar(P, (0, -.080, .872), (.017, .022, .012), (0, -.011, -.006))
    P = B.empujar(P, (.033, -.045, .884), (.012, .022, .012), (.006, 0, -.002))
    return B.empujar(P, (0, -.030, .996), (.034, .045, .020), (0, .010, .012))


_dir = unidad(V3(-.42, .02, -.91))
LARGO = .66                            # del hombro a la punta, en reposo
U = np.array([0, .13, .27, .40, .51, .61, .70, .79, .88, .955])


def _nudo(i):
    def p(b, i=i):
        return b.hueso("brazo_d") + V3(.010, 0, .004) + _dir * LARGO * U[i]
    return p


huesos = {}
for l, s in (("d", 1), ("i", -1)):
    for i in range(NUDOS):
        huesos[f"latigo{i}_{l}"] = ((lambda b, i=i, s=s: _nudo(i)(b) * [s, 1, 1]), (lambda b, i=i, s=s: (_nudo(i)(b) + _dir * .05) * [s, 1, 1]), f"latigo{i - 1}_{l}" if i else f"clavicula_{l}")

b = B.Bruto("karrotten", dict(edad=.5, musculo=.95, peso=.30, alto=.8, gesto={"cejas_abajo": 1.0, "comisuras_abajo": 1.0, "labios_apretados": .6, "entrecierra": .5}, asimetria=.5), esculpir=cara, alto=ALTO,
            proporciones={"cabeza": .96, "cuello": (1.0, 1.05, 1.05), "pecho": (1.04, 1.26, 1.22), "columna": (1.10, .86, .90), "cadera": (1.05, .84, .88), "clavicula": (1.26, 1.3, 1.3), "muslo": (1.10, .98, 1.02), "pierna": (1.12, .92, .96), "pie": 1.0},
            huesos=huesos)
_V, _v0, _T, H = b.m["V"], b.m["V0"], b.m["T"], b.hueso
medio = lambda k: k[_T].mean(1)
S0 = B.E.HUESOS["latigo0_d"][0]
HO = abs(H("brazo_d")[0])


# ---------------------------------------------------------------- los látigos
def latigo():
    """Un músculo enorme en el hombro y, para abajo, nudos cada vez más chicos hasta una punta de aguijón."""
    n, lados = 150, 26
    t = np.linspace(0, 1, n)
    base = np.interp(t, [0, .05, .14, .26, .34, .42, .55, .70, .85, .96, 1], [.034, .058, .066, .050, .036, .033, .027, .021, .015, .008, .001])
    fase = np.interp(t, [0, .30, .42, .54, .65, .75, .84, .92, 1], np.arange(9))
    nudo = (-.42 * np.abs(np.cos(np.pi * fase)) ** 3.0 + .16 * np.abs(np.sin(np.pi * fase))) * paso(.21, .30, t)
    r = base * (1 + nudo)
    eje = S0 + _dir * (LARGO * t)[:, None] + V3(0, .012, 0) * np.sin(t * 3)[:, None]
    x = unidad(np.cross(_dir, [0, 1, 0]))
    y = np.cross(x, _dir)
    th = np.arange(lados) / lados * 2 * np.pi
    P = np.zeros((n, lados, 3))
    for i in range(n):
        # fibras gruesas que bajan torciéndose
        f = 1 + .13 * np.sin(4 * th + t[i] * 7) * paso(0, .10, t[i]) + .05 * np.sin(9 * th - t[i] * 14 + 1)
        P[i] = eje[i] + r[i] * f[:, None] * (np.cos(th)[:, None] * x + np.sin(th)[:, None] * y)
    m = B.grilla(P, True)
    q = m["V"][m["T"]]
    if (np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) * (q.mean(1) - eje.repeat(lados, 0)[m["T"][:, 0]])).sum() < 0:
        m = dict(m, T=m["T"][:, ::-1], UV=m["UV"][:, ::-1])
    W, N = np.zeros((len(m["V"]), len(B.E.HUESOS))), list(B.E.HUESOS)
    u = np.repeat(t, lados)
    j = np.clip(np.searchsorted(U, u, side="right") - 1, 0, NUDOS - 2)
    f = np.clip((u - U[j]) / (U[j + 1] - U[j]), 0, 1)
    f = f * f * (3 - 2 * f)
    a = np.array([N.index(f"latigo{i}_d") for i in range(NUDOS)])
    W[np.arange(len(u)), a[j]], W[np.arange(len(u)), a[j + 1]] = 1 - f, f
    return B.juntar_lados(dict(m, W=W, N=M_n(m)))


def M_n(m):
    return B.M.normales(m["V"], m["T"])


def hombrera():
    """Costras de piedra sobre el arranque del látigo: tres, encimadas."""
    ms = []
    x = unidad(np.cross(_dir, [0, 1, 0]))                 # para adentro
    fuera = -x if x[0] > 0 else x
    y = np.cross(fuera, _dir)
    for k, (t0, t1, r, abre) in enumerate(((-.075, .085, .070, 1.55), (.055, .150, .080, 1.30), (.125, .235, .073, 1.05))):
        P = np.zeros((8, 14, 3))
        for i, a in enumerate(np.linspace(0, 1, 8)):
            t = t0 + (t1 - t0) * a
            fi = np.linspace(-abre, abre, 14) * (1 - .35 * abs(2 * a - 1) ** 2.5)
            rr = r * (1 + .10 * np.sin(np.pi * a)) * (1 if k or a > .45 else .55 + a) + .006 * np.sin(fi * 5 + k * 2) + .004 * np.sin(a * 9 + fi * 3)
            rr = rr * (1 - .20 * (fi / abre) ** 4)            # los bordes se cierran sobre la carne
            c = S0 + _dir * LARGO * t
            P[i] = c + (np.cos(fi)[:, None] * fuera + np.sin(fi)[:, None] * y) * rr[:, None]
        m = B.tela(P[:, ::-1], .010)
        W = np.zeros((len(m["V"]), len(B.E.HUESOS)))
        N = list(B.E.HUESOS)
        W[:, N.index("latigo0_d" if k < 2 else "latigo1_d")] = 1
        ms.append(dict(B.en_cuadro(m, k / 3, 0, .325, 1), W=W))
    m = B.juntar(*ms)
    m["W"] = np.concatenate([q["W"] for q in ms])
    return B.juntar_lados(m)


def capa_de_la_cadera():
    """Una capa más de fibra en la cadera, de la cintura a la ingle: ahí no hay más que tendón y hueso. Se pinta igual que el resto del cuerpo."""
    x, y, z = np.abs(_V[:, 0]), _V[:, 1] - H("cadera")[1], _V[:, 2]
    zi = H("muslo_d")[2]
    fi = np.arctan2(_V[:, 0], -y)
    arriba = zi + .040 + .050 * paso(.03, .10, x) + .010 * np.sin(fi * 5) + .006 * np.sin(fi * 13 + 1)
    abajo = zi - .058 + .012 * np.sin(fi * 7 + 2) + .008 * np.sin(fi * 17) - .070 * paso(.080, .112, x)
    return b.cascara(np.minimum(arriba - z, z - abajo), .007, 14, onda=lambda P: nubes(P, 22, 4, 60) * .008, donde=b.region("torso", "cadera", "muslo"), grueso=.013)


def puas():
    """Astillas en la espalda y los codos de las rodillas."""
    ms, N = [], list(B.E.HUESOS)
    ys = _V[(np.abs(_V[:, 0]) < .012)]
    for i, (z, l) in enumerate(((-.010, .040), (-.050, .055), (-.095, .060), (-.140, .050), (-.185, .038))):
        zz = H("cuello")[2] - .02 + z
        q = ys[np.abs(ys[:, 2] - zz) < .015]
        p = np.array([0, q[:, 1].max(), zz])
        ms.append((B.garra(p - [0, .012, 0], p + [0, l * .75, l * .70], (0, .004, -.006), .0125, 7, 6), "pecho"))
    for s in (-1, 1):
        r = H("pierna_i" if s > 0 else "pierna_d")
        q = _V[(np.linalg.norm((_V - r)[:, [0, 2]], axis=1) < .02) & (_V[:, 1] < r[1])]
        p = np.array([r[0], q[:, 1].min(), r[2] + .012])
        ms.append((B.garra(p + [0, .014, -.004], p + [0, -.022, .046], (0, -.012, 0), .017, 7, 5), "pierna_i" if s > 0 else "pierna_d"))
    m = B.juntar(*[q for q, _ in ms])
    W = np.zeros((len(m["V"]), len(N)))
    i = 0
    for q, h in ms:
        W[i:i + len(q["V"]), N.index(h)] = 1
        i += len(q["V"])
    return dict(m, W=W)


# ---------------------------------------------------------------- la superficie
def fibras(L, a_lo_largo, cuanto=1.0, s=0):
    """Tendones secos: haces que corren a lo largo de cada parte. a_lo_largo: dirección (n, 3) o (3,)."""
    d = np.broadcast_to(np.asarray(a_lo_largo, float), L.P.shape)
    p = L.P - d * (L.P * d).sum(1)[:, None] * .90
    p = p + .004 * np.stack([nubes(L.P, 14, 3, s + i) for i in range(3)], 1)
    g = 1 - np.abs(nubes(p, 46, 2, s + 4)) * 2.2
    f = 1 - np.abs(nubes(p, 120, 2, s + 5)) * 2.0
    n = nubes(L.P, 9, 4, s + 6)
    haz = np.clip(.65 * g + .35 * f, 0, 1)
    c = mezcla((.46, .28, .19), (.81, .61, .44), paso(.10, .75, haz + .25 * n))
    c = mezcla(c, (.52, .24, .16), .40 * paso(.0, .45, nubes(L.P, 7, 3, s + 7)))
    hondo = paso(.24, -.02, haz)
    c = mezcla(c, (.15, .08, .06), .75 * hondo)
    L.color, L.alto = c, (.0052 * g + .0018 * f) * cuanto
    L.rug = .58 + .20 * hondo - .10 * f
    L.pasa = np.full(len(L.P), .35)
    return haz


def piedra(L, s=0, f=22, claro=(.82, .64, .46)):
    """Costra clara, picada y con grietas que se abren y se pierden, como el huevo de su guarida."""
    P = L.P + .016 * np.stack([nubes(L.P, 15, 4, s + i) for i in range(3)], 1)
    _, borde, cual = B.celdas(P, f, s + 3, 1.0)
    n, g = nubes(L.P, 12, 5, s + 4), nubes(L.P, 85, 3, s + 5)
    c = mezcla(claro, (.60, .43, .31), paso(-.20, .45, n)) * (.94 + .12 * cual + .10 * g)[:, None]
    ancho = .11 * paso(-.12, .35, nubes(L.P, 10, 3, s + 9)) + .004
    grieta = paso(ancho, ancho * .25, borde) * paso(.004, .03, ancho)
    poro = paso(.40, .62, nubes(L.P, 60, 2, s + 8))
    c = mezcla(c, (.17, .10, .07), np.clip(.85 * grieta + .45 * poro, 0, 1))
    c = mezcla(c, (.92, .78, .60), .55 * paso(.0005, .004, L.lomo))
    return c * (1 - .38 * paso(.7, .2, L.ao))[:, None], .0042 * n + .0010 * g - .0030 * grieta - .0016 * poro, .74 - .10 * n


def piel(L):
    P, V, N = L.P, L.V0, L.N
    torso = paso(.60, .66, V[:, 2])
    # por dónde corren las fibras: el pecho, de la axila al esternón; la cintura y las piernas, para abajo
    pecho = torso * paso(.86, .84, V[:, 2])
    d = np.zeros_like(P)
    d[:, 2] = 1
    lado = np.sign(P[:, 0])
    dp = unidad(np.stack([lado * .85, np.zeros(len(P)), .18 + 2.2 * (P[:, 2] - H("pecho")[2] - .12)], 1))
    k = (pecho * paso(.0, .03, np.abs(P[:, 0])))[:, None]
    fibras(L, unidad(d * (1 - k) + dp * k + 1e-6), 1.0, 0)
    cf, af, rf = L.color, L.alto, L.rug
    # oscuro en la cintura y las pantorrillas, claro arriba
    osc = np.clip(.62 * paso(.78, .68, V[:, 2]) * paso(.50, .58, V[:, 2]) + .50 * paso(.27, .12, V[:, 2]), 0, 1)
    # la ingle también, en vetas que se pierden por el muslo; en el hueso de la cadera asoma la piedra
    veta = nubes(P * [1, 1, .22], 30, 3, 90)
    ingle = paso(.36, .47, V[:, 2] + .085 * veta) * paso(.60, .56, V[:, 2])
    osc = np.maximum(osc, .85 * ingle)
    cresta = paso(.05, .40, 9 * (np.abs(P[:, 0]) - .080) + .9 * nubes(P, 13, 4, 82)) * paso(.60, .57, V[:, 2]) * paso(.40, .47, V[:, 2])
    cf = mezcla(cf, cf * [.50, .44, .42], osc)
    cf = cf * (1 - .42 * paso(.72, .2, L.ao) - .20 * paso(0, -.004, L.lomo))[:, None]
    cp, ap, rp = piedra(L, 20, 20)
    cabeza = paso(.858, .872, V[:, 2] - .25 * (V[:, 1] + .02)) * (np.abs(V[:, 0]) < .08)
    pies = paso(.050, .030, V[:, 2])
    mancha = paso(.12, .42, nubes(P, 9, 4, 33) + .22 * paso(-.001, .004, L.lomo)) * (1 - osc)
    q = np.clip(np.maximum.reduce([cabeza, .8 * pies, .85 * mancha, .95 * cresta]), 0, 1)
    L.color, L.alto, L.rug = mezcla(cf, cp, q), af * (1 - q) + ap * q * (1 - .45 * cabeza), rf * (1 - q) + rp * q
    L.pasa = .35 * (1 - q)
    ojo = np.exp(-(((np.stack([np.abs(V[:, 0]), V[:, 1], V[:, 2]], 1) - [.017, -.080, .938]) / [.013, .03, .0075]) ** 2).sum(1))
    boca = np.exp(-(((V - [0, -.088, .8935]) / [.024, .02, .0022]) ** 2).sum(1))
    # las junturas de la máscara: una por el medio de la frente, y del ojo a la quijada
    j1 = np.exp(-(V[:, 0] / .0014) ** 2) * paso(.952, .962, V[:, 2])
    j2 = np.exp(-((np.abs(V[:, 0]) - .024 - .10 * np.maximum(.925 - V[:, 2], 0)) / .0014) ** 2) * paso(.928, .922, V[:, 2]) * paso(.874, .884, V[:, 2]) * (V[:, 1] < -.05)
    j = np.clip(j1 + j2, 0, 1)
    L.color = mezcla(L.color, (.05, .03, .025), np.clip(.92 * ojo + .9 * boca + .85 * j, 0, 1))
    L.alto -= .0030 * j + .003 * boca


def latigo_(L):
    haz = fibras(L, _dir, .8, 40)
    c, a, r = L.color, L.alto, L.rug
    v = L.uv[:, 1]
    cp, ap, rp = piedra(L, 50, 26)
    fase = np.interp(v, [0, .30, .42, .54, .65, .75, .84, .92, 1], np.arange(9))
    comba = np.abs(np.sin(np.pi * fase)) ** 1.5 * (v > .30) + .6 * (v <= .30)
    q = np.clip(paso(.55, .90, comba + .45 * nubes(L.P, 12, 3, 61)) * paso(1.0, .90, v), 0, 1) * .85
    c = mezcla(c, cp, q)
    c = mezcla(c, (.13, .06, .045), .80 * paso(.35, .05, comba) * (v > .30))
    c = mezcla(c, (.17, .09, .065), .85 * paso(.90, .96, v))
    L.color, L.alto, L.rug, L.pasa = c, a * (1 - q) + ap * q, r * (1 - q) + rp * q, .35 * (1 - q)


def costra(L):
    L.color, L.alto, L.rug = piedra(L, 70, 17, (.84, .67, .50))


def pua(L):
    B.hueso(L, (.86, .76, .60), (.30, .18, .12), s=13)


def ojos(L):
    v = L.uv[:, 1]
    L.color = mezcla((.95, .80, .40), (.07, .03, .02), paso(.09, .13, v))
    L.color = mezcla(L.color, (.02, .01, .01), paso(.045, .030, v))
    L.rug, L.ao = np.full(len(v), .12), np.maximum(L.ao, .7)


sin_brazo = b.region("antebrazo", "mano") | (b.region("brazo") & (np.abs(medio(_v0[:, 0])) > .150))
b.sumar(B.Pieza("cuerpo", b.piel(sin_brazo), piel, (5200, 1500, 560), cuida=lambda V: 1 + 1.6 * (V[:, 2] > H("cabeza")[2]) - .4 * (V[:, 2] < .04)),
        B.Pieza("latigos", latigo(), latigo_, (3600, 1100, 380), (608, 690, 210, 330)),
        B.Pieza("hombreras", hombrera(), costra, (760, 260, 90), (380, 690, 220, 110)),
        B.Pieza("cadera", capa_de_la_cadera(), piel, (1100, 330, 120), (380, 806, 220, 210)),
        B.Pieza("puas", puas(), pua, (380, 120, 40), (824, 690, 60, 80)))
for s, c in zip((-1, 1), b.ojos):
    b.sumar(B.Pieza("ojo", B.bola(c + [0, .0004, 0], b.ojo_r * 1.03, 12, 8, frente=(s * .05, -1, 0)), ojos, (90, 24, 0), (962, 60, 40, 40), hueso="cabeza", rayos=False))

# ---------------------------------------------------------------- cómo se mueve
Q = b.pose
CAB, giro, curva = Q.CAB, Q.giro, Q.curva
sen, cos = (lambda x: np.sin(2 * np.pi * x)), (lambda x: np.cos(2 * np.pi * x))
Xm = abs(CAB["muslo_d"][0])
K = _V[:, 2].max() / ALTO
PASO = .92


def latigazo(P, l, puntos, estira=1.0, fino=1.0):
    """El látigo sigue una curva: del hombro, por esos puntos (corridos desde el hombro). estira: cuántas veces su largo; si la curva es más corta, sigue derecho."""
    s = 1 if l == "d" else -1
    h = P.punto(f"clavicula_{l}", CAB[f"latigo0_{l}"])
    pts = np.concatenate([[h], h + np.asarray(puntos, float)])
    c = B.curva(pts, 90)
    a = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
    en = U * LARGO * estira
    p = np.stack([np.interp(en, a, c[:, i]) for i in range(3)], 1)
    fin_ = unidad(c[-1] - c[-3])
    pasa = np.maximum(en - a[-1], 0)[:, None]
    p = p + fin_ * pasa
    d = unidad(np.gradient(p, en, axis=0))
    R = np.eye(3)
    antes = _dir * [s, 1, 1]
    for i in range(NUDOS):
        v = np.cross(antes, d[i])                       # el giro más corto del tramo anterior a éste: así no se retuerce
        n = np.linalg.norm(v)
        if n > 1e-7:
            R = giro(v / n, np.degrees(np.arctan2(n, antes @ d[i]))) @ R
        antes = d[i]
        P.suelto(f"latigo{i}_{l}", p[i], R, 1 - (1 - fino) * min((i + .5) / 3, 1))
    for h in ("brazo", "antebrazo", "mano"):            # los de persona no mueven nada, pero pose.py los espera
        P.hijo(f"{h}_{l}")
    return P


def espejo(q, l):
    return np.asarray(q, float) * ([1, 1, 1] if l == "d" else [-1, 1, 1])


def quieto(t, T):
    """Tieso como una estatua, salvo los látigos, que se mueven solos y enroscan la punta."""
    f = t / T
    r = sen(f)
    P = Q.Pose()
    P.tronco(pos=(.008 * sen(f), .004, -.012 - .003 * r), cadera=(3, -6, 1.5 * sen(f)), columna=(3 + r, 2, 0), pecho=(4 - 2 * r, 2, -sen(f)), cabeza=(6, curva(f, [(0, -6), (.30, -8), (.42, 20), (.70, 22), (.84, -4)], 1), 2 * sen(f)), mirada=.95)
    for l, s, o in (("d", -1, 0), ("i", 1, .37)):
        P.hombro(l, 2 * r, 2)
        P.pierna(l, (s * (Xm + .012), -.030 if l == "d" else .030, 0), 0, s * 14, rodilla=(s * .25, -1, .1))
        a, c = sen(f + o), sen(2 * f + o + .2)
        latigazo(P, l, [espejo(q, l) for q in ((-.075, -.010, -.13), (-.105 - .012 * a, -.045 + .02 * c, -.30), (-.095 + .02 * c, -.075 + .05 * a, -.45), (-.075 + .05 * a, -.130 + .05 * c, -.54), (-.045 + .07 * c, -.175 + .05 * a, -.52 + .03 * a))])
    P.faldas()
    return P


def pie(f, largo, alto):
    f %= 1
    A = .57
    if f < A:
        return largo * (f / A - .5) * A / .57, 0.0, curva(f, [(0, -20), (.06, 0), (.33, 5), (A, 50)])
    q = (f - A) / (1 - A)
    s = q * q * (3 - 2 * q)
    return largo * (.5 - s), alto * np.sin(np.pi * q) ** 1.1, curva(q, [(0, 50), (.4, 34), (.85, -20), (1, -20)])


def caminar(t, T):
    """Zancadas largas y encorvado; los látigos van de atrás para adelante con una onda que les corre hasta la punta."""
    f = t / T
    P = Q.Pose()
    P.tronco(pos=(-.020 * sen(f - .03), .020, -.050 + .024 * cos(2 * (f - .31))), cadera=(8, 13 * cos(f), 5 * sen(f)), columna=(12 + 2 * cos(2 * f), -12 * cos(f), -4 * sen(f)), pecho=(15 - 2 * cos(2 * f), -14 * cos(f - .03), -4 * sen(f)),
             cabeza=(4 + 2 * cos(2 * f), 3 * cos(f), 2 * sen(f)), mirada=.93)
    largo = PASO * K * .57
    for l, s, d in (("d", -1, 0), ("i", 1, .5)):
        y, z, al = pie(f + d, largo, .085)
        P.hombro(l, 3 * cos(2 * f), 14 * -cos(f + d))
        P.pierna(l, (s * (Xm * .55), y + .010, z), al, s * 6, rodilla=(s * .15, -1, .2))
        v = [cos(f + d - .04 - .09 * i) for i in range(5)]             # +1: atrás
        latigazo(P, l, [espejo(q, l) for q in ((-.085, .055 * v[0], -.125), (-.130, .125 * v[1] - .01, -.27), (-.120, .215 * v[2] - .03, -.39), (-.085, .300 * v[3] - .05, -.45), (-.045, .370 * v[4] - .06, -.46))])
    P.faldas()
    return P


# ---- la pelea. Cada látigo, por ocho puntos: lo, los que van con el hombro (corridos desde ahí); en, los que se quedan en un lugar del suelo, para enroscarse en el otro; cual, de 0 a 1, cuál manda.
# Todo dicho para el derecho; el izquierdo se espeja, y al enroscarse va un poco más arriba para no cruzarse con aquél
_f = lambda *q: np.array(q, float).ravel()



def _dobla(q):
    """Los ocho puntos de un látigo, dichos como cuánto se dobla cada tramo respecto del anterior y cuánto mide. Es lo que se mezcla entre pose y pose: mezclando los puntos, cuando una curva pasa a otra
    enroscada para el otro lado el látigo se encoge en el medio y la punta se da vuelta de golpe."""
    v = np.diff(np.concatenate([[[0, 0, 0]], np.asarray(q, float).reshape(-1, 3)]), axis=0)
    F, r = np.eye(3), []                                       # F: por dónde viene el látigo; su -y es para adelante
    for x in v:
        a = F.T @ unidad(x)
        e = np.cross((0, -1, 0), a)
        n = np.linalg.norm(e)
        g = np.arctan2(n, -a[1])
        e = e / n if n > 1e-9 else np.array((1., 0, 0))
        F = F @ giro(e, np.degrees(g))
        r.append([*(e * g), np.linalg.norm(x)])
    return np.array(r).ravel()


def _estira(c):
    """Al revés: de los dobleces a los puntos."""
    F, p, r = np.eye(3), np.zeros(3), []
    for x in np.asarray(c).reshape(-1, 4):
        g = np.linalg.norm(x[:3])
        if g > 1e-9:
            F = F @ giro(x[:3] / g, np.degrees(g))
        p = p - F[:, 1] * x[3]
        r.append(p)
    return np.array(r)


def _acto(T, G_, *claves, **k):
    d = lambda c: {n: _dobla(v) if n in ("lo", "li") else v for n, v in c.items()}
    return acto(T, d(G_), *[(t, d(c)) for t, c in claves], **k)


ALERTA = _f((-.080, -.020, -.095), (-.135, -.075, -.190), (-.150, -.165, -.255), (-.130, -.255, -.262), (-.105, -.322, -.212), (-.092, -.345, -.135), (-.100, -.325, -.065), (-.118, -.285, -.030))
JUNTA = _f((-.045, -.080, -.085), (-.060, -.150, -.180), (-.065, -.200, -.285), (-.055, -.255, -.375), (-.040, -.335, -.435), (-.030, -.430, -.450), (-.030, -.515, -.420), (-.040, -.575, -.360))
ATRAS = _f((-.090, .060, .085), (-.145, .165, .165), (-.160, .285, .185), (-.150, .395, .135), (-.135, .475, .045), (-.125, .505, -.055), (-.135, .490, -.140), (-.150, .450, -.190))
ARRIBA = _f((-.045, .015, .125), (-.055, .045, .265), (-.055, .115, .390), (-.045, .225, .465), (-.035, .345, .465), (-.030, .440, .395), (-.035, .485, .300), (-.045, .480, .215))
CHASCA = _f((-.045, -.115, .080), (-.055, -.235, .150), (-.060, -.355, .205), (-.060, -.460, .260), (-.055, -.530, .335), (-.050, -.545, .425), (-.050, -.510, .500), (-.050, -.440, .540))
LLEGA = _f((-.170, -.270, .740), (-.200, -.400, .705), (-.205, -.530, .675), (-.190, -.650, .655), (-.160, -.745, .640), (-.135, -.805, .630), (-.112, -.850, .625), (-.080, -.880, .620))
ENROSCA = _f((-.170, -.290, .730), (-.195, -.450, .685), (-.185, -.620, .650), (-.145, -.760, .625), (-.085, -.905, .610), (.045, -.925, .598), (.128, -.830, .585), (.090, -.705, .570))
SUELTA = _f((-.105, -.110, -.070), (-.180, -.230, -.130), (-.215, -.365, -.165), (-.205, -.490, -.200), (-.170, -.585, -.260), (-.130, -.640, -.335), (-.110, -.640, -.410), (-.120, -.590, -.460))
# más abajo hacia la punta: el que pelea se agacha, y si no le caen en el sombrero y no en el pecho
BAJAN = np.stack([np.zeros(8), np.zeros(8), -.17 * np.clip(np.arange(1, 9) / 5, 0, 1)], 1).ravel()
LLEGA, ENROSCA = LLEGA + BAJAN, ENROSCA + BAJAN
G = dict(pos=(0, .010, -.050), cadera=(9, -6, 0), columna=(9, 0, 0), pecho=(9, 2, 0), cabeza=(4, 0, 0), hd=(2, 4), hi=(2, 4), pd=(-(Xm + .030), .075, 0), ad=0, pi=(Xm + .030, -.085, 0), ai=0,
         lo=ALERTA, en=LLEGA, cual=0.0, li=ALERTA, ei=LLEGA, ciz=0.0)


def pelea(v, mueve=None):
    """mueve(l, i, punto): un agregado a cada punto de los látigos."""
    P = Q.Pose()
    P.tronco(pos=v.pos, cadera=v.cadera, columna=v.columna, pecho=v.pecho, cabeza=v.cabeza, mirada=.92)
    P.hombro("d", *v.hd), P.hombro("i", *v.hi)
    P.pierna("d", v.pd, v.ad, -17, rodilla=(-.35, -1, .1))
    P.pierna("i", v.pi, v.ai, 15, rodilla=(.30, -1, .1))
    for l, lo, en, k in (("d", v.lo, v.en, v.cual), ("i", v.li, v.ei, v.ciz)):
        h = P.punto(f"clavicula_{l}", CAB[f"latigo0_{l}"])
        en = en.reshape(-1, 3) + [0, 0, 0 if l == "d" else .040] - espejo(h, l)
        q = np.array([espejo(a, l) for a in (_estira(lo * (1 - k) + _dobla(en) * k) if k else _estira(lo))])
        if mueve:
            q = q + np.array([espejo(mueve(l, i), l) for i in range(8)])
        largo = np.linalg.norm(np.diff(B.curva(np.concatenate([[h], h + q]), 90), axis=0), axis=1).sum()
        e = max(largo / LARGO, .97)                         # se estira lo que haga falta, y ahí se afina
        latigazo(P, l, q, e, max(e, 1) ** -.55)
    P.faldas()
    return P


def guardia(t, T):
    """Encorvado, con los dos látigos levantados como dos víboras: la onda les corre hasta la punta."""
    f = t / T
    v = _acto(1, G)(0)
    a, b = sen(f), 1 - cos(f)                                 # valen cero al empezar: de ahí salen los golpes
    v.pos = v.pos + V3(.014 * a, -.008 * b, -.006 * sen(2 * f) - .004 * b)
    v.cadera = v.cadera + V3(1.5 * sen(2 * f), 4 * a, 1.5 * a)
    v.pecho = v.pecho + V3(-2 * sen(2 * f), 5 * a, 0)
    v.cabeza = v.cabeza + V3(2 * sen(2 * f), -4 * a, 3 * a)

    def onda(l, i):
        c, x = (0 if l == "d" else .37) - .07 * i, .011 * i
        return V3(x * (sen(f + c) - sen(c)), .7 * x * (sen(2 * f + c) - sen(c)), .8 * x * (sen(f + c + .25) - sen(c + .25)))
    return pelea(v, onda)


# Junta los látigos adelante, los echa atrás arqueándose entero, y los descarga por encima de la cabeza: a los 0,583 s le llegan a los costados, se le enroscan en el pecho, aprietan y tiran.
# En 1997 se estiran derechos el doble de lo que hace falta; acá el que recibe está a un casillero, y lo pasaban de largo
_descarga = _acto(31 / 30, G,
                 (.17, dict(pos=(0, -.005, -.105), cadera=(17, -4, 0), columna=(18, 0, 0), pecho=(20, 2, 0), cabeza=(16, 0, 0), hd=(-3, 12), hi=(-3, 12), lo=JUNTA, li=JUNTA)),
                 (.36, dict(pos=(0, .085, -.060), cadera=(-13, -2, 0), columna=(-17, 0, 0), pecho=(-20, 0, 0), cabeza=(-6, 0, 0), hd=(16, -16), hi=(16, -16), lo=ATRAS, li=ATRAS, pi=(Xm + .030, -.070, .020), ai=-8, pd=(-(Xm + .035), .115, 0))),
                 (.455, dict(pos=(0, .055, -.030), cadera=(-12, 0, 0), columna=(-15, 0, 0), pecho=(-15, 0, 0), cabeza=(-4, 0, 0), hd=(24, -4), hi=(24, -4), lo=ARRIBA, li=ARRIBA, cual=0.0, ciz=0.0, pi=(Xm + .032, -.130, .055), ai=-12)),
                 (.525, dict(pos=(0, -.030, -.045), cadera=(8, 1, 0), columna=(1, 0, 0), pecho=(4, 0, 0), hd=(16, 14), hi=(16, 14), lo=CHASCA, li=CHASCA, pi=(Xm + .034, -.200, .020), ai=-6, cual=.12, ciz=.08)),
                 (.5833, dict(pos=(0, -.105, -.085), cadera=(22, 2, 0), columna=(14, 0, 0), pecho=(17, 0, 0), cabeza=(6, 0, 0), hd=(4, 26), hi=(4, 26), lo=SUELTA, li=SUELTA, cual=1.0, ciz=1.0, en=LLEGA, ei=LLEGA, pi=(Xm + .034, -.215, 0), ai=0, pd=(-(Xm + .035), .130, 0), ad=34)),
                 (.68, dict(pos=(0, -.112, -.092), cadera=(24, 2, 0), columna=(15, 0, 0), pecho=(18, 0, 0), cual=1.0, ciz=1.0, en=ENROSCA, ei=ENROSCA)),
                 (.76, dict(pos=(0, -.040, -.088), cadera=(9, 0, 0), columna=(3, 0, 0), pecho=(4, 0, 0), cabeza=(8, 0, 0), hd=(6, 12), hi=(6, 12), cual=1.0, ciz=1.0, en=ENROSCA + np.tile([0, .035, .015], 8), ei=ENROSCA + np.tile([0, .035, .015], 8), pi=(Xm + .034, -.215, 0), ad=26, pd=(-(Xm + .035), .130, 0))),
                 (.88, dict(pos=(0, .015, -.065), cadera=(7, -3, 0), columna=(6, 0, 0), pecho=(6, 1, 0), hd=(3, 6), hi=(3, 6), lo=SUELTA, li=SUELTA, cual=0.0, ciz=0.0, pi=(Xm + .032, -.150, .030), ai=-6, ad=8)),
                 tarde=dict(cabeza=.02))

# El otro golpe: uno solo, el derecho, de costado y a la altura de la cintura, con todo el cuerpo girando detrás. Se le enrosca y lo suelta de un tirón
LADO = _f((-.115, .045, .015), (-.225, .120, .020), (-.330, .215, .005), (-.405, .325, -.020), (-.440, .440, -.045), (-.430, .545, -.070), (-.385, .620, -.090), (-.320, .655, -.105))
VIENE = _f((-.120, -.075, .010), (-.250, -.140, .010), (-.385, -.180, .005), (-.520, -.180, -.005), (-.640, -.130, -.020), (-.735, -.040, -.035), (-.785, .065, -.050), (-.790, .170, -.060))
CRUZA = _f((-.135, -.270, .700), (-.215, -.395, .655), (-.265, -.520, .625), (-.270, -.640, .605), (-.235, -.740, .592), (-.180, -.815, .585), (-.130, -.855, .580), (-.075, -.880, .578))
VUELTA = _f((-.130, -.290, .690), (-.190, -.450, .640), (-.195, -.620, .605), (-.150, -.765, .585), (-.085, -.905, .570), (.045, -.925, .562), (.128, -.830, .556), (.090, -.705, .552))
CRUZA, VUELTA = CRUZA + BAJAN * .6, VUELTA + BAJAN * .6
AFUERA = _f((-.100, .000, -.070), (-.190, .040, -.130), (-.270, .110, -.160), (-.330, .200, -.160), (-.360, .300, -.130), (-.355, .390, -.080), (-.315, .450, -.030), (-.260, .475, .000))
_revolea = _acto(31 / 30, G,
                (.15, dict(pos=(-.010, .015, -.090), cadera=(13, -12, 0), columna=(12, -8, 0), pecho=(12, -10, 0), lo=ALERTA * np.tile([1.2, .5, 1.1], 8))),
                (.38, dict(pos=(-.025, .070, -.085), cadera=(2, -28, -3), columna=(-2, -18, 0), pecho=(-3, -26, -4), cabeza=(4, 0, -4), hd=(8, -18), hi=(4, 14), lo=LADO, li=ALERTA * np.tile([.6, 1.1, .7], 8), pi=(Xm + .030, -.110, .040), ai=-8)),
                (.49, dict(pos=(-.005, .010, -.080), cadera=(9, -8, 0), columna=(4, -5, 0), pecho=(5, -8, 0), hd=(8, 4), lo=VIENE, cual=.05, pi=(Xm + .034, -.185, .015), ai=-4)),
                (.5833, dict(pos=(.020, -.080, -.095), cadera=(19, 16, 3), columna=(12, 10, 0), pecho=(14, 18, 4), cabeza=(8, 0, 5), hd=(4, 26), hi=(4, -14), lo=VIENE, cual=1.0, en=CRUZA, li=AFUERA, pi=(Xm + .034, -.200, 0), ai=0, pd=(-(Xm + .035), .115, 0), ad=30)),
                (.66, dict(pos=(.024, -.088, -.100), cadera=(20, 22, 3), columna=(13, 13, 0), pecho=(15, 23, 5), hd=(4, 28), cual=1.0, en=VUELTA)),
                (.76, dict(pos=(-.005, -.010, -.085), cadera=(8, -4, 0), columna=(4, -4, 0), pecho=(4, -8, -3), hd=(8, 4), hi=(2, 2), cual=1.0, en=VUELTA + np.tile([-.012, .030, .015], 8), pi=(Xm + .034, -.200, 0), ad=16)),
                (.88, dict(pos=(-.008, .018, -.065), cadera=(8, -10, 0), columna=(7, -4, 0), pecho=(7, -6, 0), lo=SUELTA * np.tile([1.3, .8, .9], 8), cual=0.0, pi=(Xm + .032, -.140, .028), ai=-5, ad=4)),
                tarde=dict(cabeza=.02, li=.04))


def atacar(t, T):
    return pelea(_descarga(t))


def atacar_2(t, T):
    return pelea(_revolea(t))


# Le dan: se quiebra para atrás como una rama verde, y los látigos se le van para adelante solos
_golpe = _acto(.5, G,
              (.09, dict(pos=(-.010, .060, -.045), cadera=(-7, 6, -3), columna=(-14, 6, -3), pecho=(-18, 8, -4), cabeza=(-20, 14, -8), hd=(10, 14), hi=(12, 10), pd=(-(Xm + .035), .110, .025), ad=8, lo=ALERTA * np.tile([1.3, 1.15, .75], 8), li=ALERTA * np.tile([1.5, 1.05, .55], 8))),
              (.20, dict(pos=(-.006, .060, -.085), cadera=(4, 2, -1), columna=(4, 2, 0), pecho=(6, 4, 0), cabeza=(2, 6, -2), pd=(-(Xm + .035), .150, 0), ad=0, lo=ALERTA * np.tile([1.1, .85, 1.1], 8), li=ALERTA * np.tile([1.1, .8, 1.15], 8))),
              (.36, dict(pos=(0, .025, -.062), pd=(-(Xm + .032), .105, .022), ad=6)),
              tarde=dict(cabeza=.02, lo=.03, li=.045))


def golpeado(t, T):
    return pelea(_golpe(t))


# ---- las caídas
def tirado(v, t, piso):
    """piso: de 0 a 1, cuánto está acostado: la ropa deja de colgar."""
    P = Q.Pose()
    P.tronco(pos=v.pos, cadera=v.cadera, columna=v.columna, pecho=v.pecho, cabeza=v.cabeza, mirada=.85)
    P.hombro("d", *v.hd), P.hombro("i", *v.hi)
    P.pierna("d", v.pd, v.ad, v.gd, rodilla=v.rd)
    P.pierna("i", v.pi, v.ai, v.gi, rodilla=v.ri)
    for l, lo in (("d", v.lo), ("i", v.li)):
        h = P.punto(f"clavicula_{l}", CAB[f"latigo0_{l}"])
        q = np.array([espejo(a, l) for a in _estira(lo)])
        for i in range(8):                                 # el suelo los para; más finos hacia la punta
            q[i][2] = max(q[i][2], .034 - .0026 * i + tiembla(t, .60 + .012 * i, .030 * i / 8, 1.0, .22) - h[2])
        latigazo(P, l, q)
    P.faldas(.5, piso)
    return P


BAJA = CAB["cadera"][2]
M_ = {k: G[k] for k in ("pos", "cadera", "columna", "pecho", "cabeza", "hd", "hi", "pd", "ad", "pi", "ai", "lo", "li")} | dict(gd=-17, rd=(-.35, -1, .1), gi=15, ri=(.30, -1, .1))
VUELA = _f((-.110, -.060, .050), (-.225, -.105, .110), (-.335, -.140, .125), (-.425, -.185, .085), (-.480, -.250, .015), (-.490, -.325, -.055), (-.465, -.390, -.110), (-.430, -.430, -.140))
SIGUE = _f((-.115, -.040, .065), (-.220, -.080, .155), (-.325, -.105, .235), (-.430, -.100, .280), (-.525, -.065, .280), (-.595, -.005, .235), (-.625, .065, .170), (-.620, .125, .110))
TENDIDO = _f((-.115, .050, -.060), (-.225, .105, -.10), (-.320, .080, -.10), (-.385, -.005, -.10), (-.445, -.090, -.10), (-.525, -.130, -.10), (-.600, -.100, -.10), (-.630, -.030, -.10))
TENDIDO_I = _f((-.110, .075, -.060), (-.200, .165, -.10), (-.255, .270, -.10), (-.350, .335, -.10), (-.460, .320, -.10), (-.545, .255, -.10), (-.555, .165, -.10), (-.495, .120, -.10))
# De frente, como en 1997: se quiebra para atrás, los látigos le quedan en el aire, cae sentado y de ahí de espaldas
_espaldas = _acto(1.0, M_,
                 (.11, dict(pos=(.005, .075, -.035), cadera=(-14, 2, 3), columna=(-17, 0, 3), pecho=(-21, 4, 3), cabeza=(-40, 6, 6), hd=(14, 10), hi=(14, 10), lo=VUELA, li=VUELA, pi=(Xm + .035, -.080, .030), ai=-14)),
                 (.26, dict(pos=(.012, .165, -.155), cadera=(-34, 4, 5), columna=(-9, 0, 3), pecho=(-7, 4, 2), cabeza=(-46, 8, 8), lo=SIGUE, li=SIGUE, pi=(Xm + .045, -.175, .110), ai=-34, pd=(-(Xm + .040), .100, 0), ad=22)),
                 (.42, dict(pos=(.018, .235, -BAJA + .130), cadera=(-58, 6, 6), columna=(4, 0, 2), pecho=(9, 2, 2), cabeza=(-50, 8, 8), lo=SIGUE * np.tile([1, .7, 1.15], 8), li=SIGUE * np.tile([.9, .8, 1.25], 8), pd=(-(Xm + .055), -.080, .020), ad=-8, rd=(-.4, -.8, .8), pi=(Xm + .060, -.260, .170), ai=-46, ri=(.4, -.8, .8))),
                 (.55, dict(pos=(.020, .265, -BAJA + .082), cadera=(-86, 8, 6), columna=(-3, 0, 2), pecho=(-2, 0, 2), cabeza=(-96, 14, 10), hd=(8, 0), hi=(8, 0), lo=TENDIDO * np.tile([1, 1, -1.2], 8), li=TENDIDO_I * np.tile([1, 1, -2.0], 8), pd=(-(Xm + .080), -.190, .080), ad=-34, gd=-26, rd=(-.6, -.4, 1), pi=(Xm + .085, -.290, .150), ai=-52, gi=26, ri=(.7, -.6, .8))),
                 (.63, dict(pos=(.020, .267, -BAJA + .098), cadera=(-82, 8, 6), pecho=(2, 0, 2), cabeza=(-80, 20, 12))),
                 (.74, dict(pos=(.020, .268, -BAJA + .080), cadera=(-86, 8, 6), pecho=(-1, 0, 2), cabeza=(-92, 28, 14), lo=TENDIDO, li=TENDIDO_I, pd=(-(Xm + .100), -.230, 0), ad=-40, pi=(Xm + .115, -.310, .030), ai=-40)),
                 (.88, dict(pi=(Xm + .125, -.315, 0), ai=-34, cabeza=(-92, 36, 14))),
                 vuelve=False, tarde=dict(cabeza=.03, lo=.02, li=.045))
_G1, _G2 = _f((-.10, -.05, -.09), (-.17, -.07, -.15), (-.23, -.07, -.19), (-.28, -.04, -.22), (-.32, .02, -.24), (-.36, .08, -.24), (-.39, .14, -.24), (-.41, .19, -.24)), _f((-.10, -.04, -.045), (-.18, -.09, -.1), (-.24, -.16, -.1), (-.27, -.25, -.1), (-.26, -.34, -.1), (-.21, -.40, -.1), (-.14, -.42, -.1), (-.08, -.40, -.1))
# Por detrás: se quiebra, cae de rodillas, se dobla y da de cara contra el suelo
_boca = _acto(1.0, M_,
             (.11, dict(pos=(0, -.030, -.045), cadera=(-6, -4, 0), columna=(-18, 0, 0), pecho=(-24, 0, 0), cabeza=(-34, 0, 0), hd=(14, -10), hi=(14, -10), lo=ATRAS * np.tile([1.3, .8, .7], 8), li=ATRAS * np.tile([1.5, .7, .8], 8), ad=16)),
             (.32, dict(pos=(.010, -.040, -BAJA + .300), cadera=(14, 4, 0), columna=(12, 0, 2), pecho=(12, 0, 0), cabeza=(24, 0, 0), hd=(4, 0), hi=(4, 0), lo=_G1, li=_G1, pd=(-(Xm + .030), .190, .020), ad=68, rd=(-.2, -1, 0), pi=(Xm + .040, .160, .020), ai=66, ri=(.3, -1, 0))),
             (.44, dict(pos=(.018, -.065, -BAJA + .262), cadera=(38, 8, 0), columna=(22, 0, 3), pecho=(22, 0, 0), cabeza=(60, 0, 0), pd=(-(Xm + .038), .330, .100), ad=78, pi=(Xm + .060, .300, .110), ai=76)),
             (.60, dict(pos=(.030, -.125, -BAJA + .108), cadera=(83, 14, 0), columna=(4, 0, 6), pecho=(-2, 0, 0), cabeza=(74, 26, 0), lo=_G2 * np.tile([1, 1, -.4], 8), li=_G2 * np.tile([.9, .8, -1.2], 8), pd=(-(Xm + .050), .570, .110), ad=84, rd=(-.2, -.2, -.5), pi=(Xm + .090, .545, .130), ai=84, ri=(.3, -.2, -.5))),
             (.68, dict(pos=(.030, -.128, -BAJA + .122), cadera=(80, 14, 0), pecho=(-6, 0, 0), cabeza=(66, 32, 0))),
             (.80, dict(pos=(.030, -.130, -BAJA + .102), cadera=(86, 16, 0), columna=(2, 0, 6), pecho=(-4, 0, 0), cabeza=(80, 38, 0), lo=_G2, li=_G2 * np.tile([1, .7, 1], 8), pd=(-(Xm + .050), .590, .020), ad=86, pi=(Xm + .110, .545, .020), ai=86)),
             vuelve=False, tarde=dict(cabeza=.03, lo=.03, li=.05))


def morir(t, T):
    return tirado(_espaldas(t), t, float(Q.suave(.24, .52, t)))


def morir_2(t, T):
    return tirado(_boca(t), t, float(Q.suave(.36, .62, t)))


if __name__ == "__main__":
    b.sacar({"quieto-loop": (4.0, quieto), "guardia-loop": (1.6, guardia), "caminar-loop": (.7, caminar), "atacar_1": (31 / 30, atacar), "atacar_2": (31 / 30, atacar_2), "golpeado": (.5, golpeado),
             "morir": (1.0, morir), "morir_2": (1.0, morir_2)}, paso=PASO, mete=(.15, .09, .07))
