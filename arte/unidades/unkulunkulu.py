"""uNkulunkulu, el Más Viejo de los Viejos de los zulúes, de quien brotó todo: un anciano gordo de barba blanca, de rodillas en un escudo de cuero de vaca que vuela (ZU_GOD, 1998, y su lámina).

De los originales: la capucha de leopardo con sus dos orejas, la capa corta de leopardo con ribete del reino, abierta adelante, y el taparrabo; la panza al aire; los brazos
abiertos con enredaderas que le brotan de los puños; el escudo largo (isihlangu), pardo y negro, con sus dos hileras de tajos trenzados y las puntas del palo del color del
reino. De la lámina, las muñequeras oscuras, las zarzas negras y moradas que le crecen alrededor con sus capullos, y la luz que le cae de arriba (la pone el sombreador). De los
zulúes, los collares y el ribete de cuentas. El pelo, las tiras y los mapas de 2048 son de unkulunkulu_taller.py. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import encarnado as C
import unkulunkulu_taller as T
from encarnado import Arcilla, Brazo, Parte, celdas, eje, euler, fractal, hoja, lomos, mezcla, paso_suave, suave
from unkulunkulu_taller import Peluda, Tiras

S = lambda f: math.sin(2 * math.pi * f)
dos = lambda t, v: {"l-" + t: v, "r-" + t: v}
E = 1.24

FICHA = dict(nombre="unkulunkulu", origen=dict(african=1), edad=.88, musculo=.72, peso=1.0, alto=.45, proporciones=.35,
             rasgos={"stomach-pregnant-incr": .85, "stomach-tone-decr": .4, "measure-shoulder-dist-incr": .5, "torso-muscle-pectoral-incr": .5, "neck-scale-horiz-incr": .4, "head-round": .3, "head-age-incr": 1.0, "mouth-laugh-lines-in": .8, "neck-double-incr": .5, "head-scale-horiz-incr": .3,
                     "nose-width3-incr": .7, "nose-volume-incr": .4, "nose-scale-horiz-incr": .4, "forehead-nubian-incr": .4, "head-fat-incr": .4,
                     **dos("cheek-bones-incr", .7), **dos("eye-bag-incr", .6), **dos("upperarm-muscle-incr", .8), **dos("upperarm-fat-incr", .7), **dos("lowerarm-muscle-incr", .9), **dos("lowerarm-fat-incr", .5), **dos("hand-scale-incr", .35)},
             gesto=dict(cejas_abajo=.35), asimetria=.35)
MP = {"r": "d", "l": "i"}


def cuerpo():
    c = C.Carne(FICHA)
    g, talla = {}, {"neck_01": 1.06, "head": 1.10}
    a = 30
    for l, x in (("l", 1), ("r", -1)):
        lado = (math.cos(math.radians(a)), x * math.sin(math.radians(a)), 0)
        g[f"thigh_{l}"], g[f"calf_{l}"], g[f"foot_{l}"] = euler(z=a * x) @ euler(-52), eje(lado, 139), eje(lado, 62)
    g["spine_01"], g["spine_02"], g["neck_01"], g["head"] = euler(1), euler(3), euler(6), euler(-6)
    c.poner(g, talla)
    for l, x in (("l", 1), ("r", -1)):                    # los brazos abiertos, apenas para adelante
        b = Brazo(c.r0[f"upperarm_{l}"], c.r0[f"lowerarm_{l}"], c.r0[f"hand_{l}"])
        ho = c.art[f"upperarm_{l}"]
        r1, r2 = b.a(ho, ho + np.array((.46 * x, -.26, -.06)), (.15 * x, .55, -.6))
        g[f"upperarm_{l}"], g[f"lowerarm_{l}"] = r1 @ c.R[f"clavicle_{l}"][0].T, r2 @ r1.T
        c.puno(g, l, r2, 62, 78, 40)
        g[f"thumb_02_{l}"] = eje(np.asarray(r2) @ np.cross(c.r0[f"thumb_02_{l}"] - c.r0[f"thumb_01_{l}"], c.r0[f"thumb_03_{l}"] - c.r0[f"thumb_02_{l}"]), 30)
    c.poner(g, talla)
    cad, piso = c.art["pelvis"], c.V[:, 2].min()
    c.poner(g, talla, E, (-cad[0], -cad[1] - .02, -piso + .015))

    def ancho(P):
        k = 1 - paso_suave(.98, 1.12, P[:, 2] / E * 1.24)
        dentro = paso_suave(.62, .30, np.abs(P[:, 0]))
        return np.stack([P[:, 0] * (1 + .13 * k * dentro), P[:, 1], P[:, 2]], 1)
    return c.deformar(ancho)


c = cuerpo()
A = c.art
if __name__ == "__main__" and C.BORRADOR:
    print("  juntas", {k: v.round(2).tolist() for k, v in A.items() if k in ("pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head", "upperarm_l", "lowerarm_l", "hand_l", "middle_01_l", "middle_03_l", "calf_l", "foot_l", "ball_l")})
    print("  caja", c.V.min(0).round(2), c.V.max(0).round(2), "ojos", {k: (v[0].round(3).tolist(), round(float(v[1]), 3)) for k, v in c.ojos.items()})
    for n, k in (("cara", c.W[:, c.huesos.index("head")] > .9), ("labios", c.marca["lips"] > .5), ("oreja", (c.marca["ears"] > .5) & (c.V[:, 0] > 0))):
        print("  ", n, c.V[k].min(0).round(3), c.V[k].max(0).round(3))
    for z in np.arange(.2, 1.3, .1):
        f = c.V[(np.abs(c.V[:, 2] - z) < .02) & (c.W[:, [c.huesos.index(h) for h in ("spine_01", "spine_02", "spine_03", "pelvis")]].sum(1) > .8)]
        if len(f):
            print("  a la altura", round(z, 2), "x", f[:, 0].max().round(2), "y", f[:, 1].min().round(2), f[:, 1].max().round(2))


# ---------------------------------------------------------------- el cuerpo
ALTO0 = c.V0[:, 2]
RODILLA, INGLE = c.r0["calf_l"][2], c.r0["thigh_l"][2]


def en_reposo(P):
    f, w = c.cerca(P)
    return (w * ALTO0[c.T[f]]).sum(1)


def es_pierna(P):
    f, w = c.cerca(P)
    j = [c.huesos.index(h) for h in c.huesos if h.startswith(("thigh", "calf", "foot", "ball", "pelvis", "Root"))]
    return (w * c.W[c.T[f]][..., j].sum(2)).sum(1) > .5


NUCA = np.array((0, -.10, 1.06))
a = Arcilla((-1.04, -.66, -.01), (1.04, .52, 1.16), .0038)
a.cuerpo(c.V, c.T)
a.bola((0, -.150, .545), (.318, .268, .222), k=.13)                                         # la panza
for x in (-1, 1):
    a.bola((.110 * x, -.215, .800), (.115, .060, .070), k=.05)                              # el pecho, caído
for l in "lr":                                          # los puños cerrados alrededor del tallo
    a.bola((A[f"middle_02_{l}"] + A[f"middle_01_{l}"] + A[f"hand_{l}"]) / 3, .036, k=.02)
a.bola((0, -.428, .515), .017, k=.02, saca=True)                                              # el ombligo
a.relieve(lambda P: .003 * fractal(P, 9, 3) - .0035 * paso_suave(.80, .97, lomos(P, (2.4, 2.4, 9), 1, 4)) * paso_suave(.30, .20, np.abs(P[:, 0])) * paso_suave(.56, .66, P[:, 2]), .015)
vm = a.malla()
_m = vm[0][vm[1]].mean(1)
_z0 = en_reposo(_m)
_pierna = es_pierna(_m)
sirve = (_z0 < INGLE - .10 * (INGLE - RODILLA)) | (~_pierna & (_m[:, 2] > .44))              # lo que tapa el taparrabo no está
sirve &= _m[:, 2] < 1.115 + .35 * np.maximum(_m[:, 1] + .10, 0)
_q = C.M.quedan(dict(V=vm[0], T=vm[1]), sirve)
cuerpo_ = (_q["V"], _q["T"])

h = Arcilla((-.17, -.40, 1.00), (.17, .08, 1.47), .0022)
h.cuerpo(c.V, c.T)
for x in (-1, 1):
    h.curva([(.012 * x, -.278, 1.274), (.045 * x, -.282, 1.284), (.085 * x, -.245, 1.278)], [.008, .011, .006], k=.018)
    h.curva([(.026 * x, -.300, 1.200), (.054 * x, -.284, 1.172), (.064 * x, -.262, 1.130)], [.003, .005, .003], k=.009, saca=True)
    for k in range(3):                                # patas de gallo
        h.curva([(.076 * x, -.236, 1.254 - .002 * k), (.096 * x, -.205, 1.268 - .016 * k)], [.0015, .003], k=.005, saca=True)
for z, w in ((1.305, .05), (1.322, .056), (1.340, .05)):
    h.curva([(-w, -.262, z - .004), (0, -.284, z), (w, -.262, z - .004)], [.003, .0065, .003], k=.008, saca=True)
for x in (-1, 1):
    h.curva([(.034 * x, -.284, 1.232), (.056 * x, -.272, 1.222), (.076 * x, -.248, 1.232)], [.002, .0045, .002], k=.007, saca=True)      # las bolsas de los ojos
    h.curva([(.078 * x, -.240, 1.200), (.090 * x, -.215, 1.160), (.092 * x, -.200, 1.125)], [.003, .008, .004], k=.016, saca=True)      # y las mejillas hundidas
cabeza_ = C.recorta(h, lambda P: (P[:, 2] > 1.085 + .35 * np.maximum(P[:, 1] + .10, 0)) & (P[:, 2] < 1.400))

PARDO, HONDO, CLARO = (C.lineal(q) for q in ((.255, .150, .098), (.110, .060, .042), (.415, .262, .175)))


def piel(d):
    """Vieja, oscura y aceitada: rojiza en los pliegues, más clara donde le da el sol, con poros, venas, manchas y arrugas."""
    P, N = d.P, d.N
    f, m = c.foto(P, "old_african_male")
    luz = f @ (.3, .59, .11)
    rel = np.clip(luz / np.median(luz), .30, 1.9) ** .75
    col = mezcla(PARDO, CLARO, np.clip(.22 + .85 * fractal(P, 5, 4, 3) + .16 * np.clip(d.cav, 0, 1), 0, .75)) * rel[:, None]
    col = mezcla(col, C.lineal((.36, .16, .105)), .35 * paso_suave(.05, .55, fractal(P, 9, 3, 31)))          # la sangre, más cerca acá que allá
    col = mezcla(col, HONDO, .48 * paso_suave(.05, 1.3, -d.cav))
    col = mezcla(col, C.lineal((.33, .15, .12)), .65 * np.clip(m["lips"], 0, 1))
    col = mezcla(col, C.lineal((.66, .50, .39)), .85 * np.clip(m["fingernails"], 0, 1))
    lunar = paso_suave(.30, .16, celdas(P, 30, 21)[0]) * (celdas(P, 30, 21)[2] > .80)
    col = mezcla(col, HONDO * .7, .22 * lunar * (P[:, 2] > .55))
    planta = paso_suave(.2, .7, N[:, 1]) * (P[:, 1] > .25) * (P[:, 2] < .25)                   # la planta de los pies, más clara
    col = mezcla(col, C.lineal((.55, .38, .28)), .6 * planta)
    polvo = paso_suave(.17, .03, P[:, 2]) * (.55 + .8 * fractal(P, 24, 3, 8))
    col = mezcla(col, C.lineal((.46, .34, .24)), np.clip(.55 * polvo, 0, .6))
    vena = paso_suave(.955, .995, lomos(P, (13, 13, 9), 1, 9)) * paso_suave(.30, .45, np.abs(P[:, 0]))      # las de los brazos
    aceite = np.clip(.5 + 1.1 * fractal(P, 7, 3, 12), 0, 1)

    def alto(Q):
        d1, d2, _ = celdas(Q, 190)
        ar = paso_suave(.84, .97, lomos(Q, (22, 22, 58), 2, 7))
        fina = paso_suave(.80, .96, lomos(Q, (70, 70, 120), 2, 17))
        brazo = paso_suave(.28, .42, np.abs(Q[:, 0]))                                             # en los brazos la piel está más tirante
        panza = np.exp(-(((Q - PANZA) / (.34, .30, .24)) ** 2).sum(1))
        return .00022 * paso_suave(0, .35, d2 - d1) + .0005 * fractal(Q, 55, 2, 5) - .0017 * ar * (1 - .72 * np.maximum(brazo, panza)) - .0005 * fina + .0008 * paso_suave(.94, .995, lomos(Q, (13, 13, 9), 1, 9)) * paso_suave(.30, .45, np.abs(Q[:, 0]))
    return dict(color=C.srgb(col * (1 - .12 * vena[:, None])), rug=np.clip(.56 - .17 * aceite + .08 * fractal(P, 60, 2, 3) + .16 * paso_suave(0, 1.2, -d.cav) + .2 * np.clip(polvo, 0, 1), .30, .9), piel=.9, alto=alto)


A_QUIEN = {h_: "dios" for h_ in c.huesos} | {"spine_02": "lomo", "spine_03": "pecho", "neck_01": "cuello", "head": "cabeza"}
for l, s in MP.items():
    A_QUIEN |= {f"clavicle_{l}": "pecho", f"upperarm_{l}": f"brazo_{s}", f"lowerarm_{l}": f"antebrazo_{s}", f"hand_{l}": f"mano_{s}"}
    A_QUIEN |= {h_: f"mano_{s}" for h_ in c.huesos if h_.endswith("_" + l) and h_.startswith(("index", "middle", "ring", "pinky", "thumb"))}
PANZA = np.array((0, -.24, .55))


def con_el_cuerpo(P):
    ns, W = c.pesos(P, A_QUIEN)
    k = .8 * np.exp(-(((P - PANZA) / (.26, .20, .15)) ** 2).sum(1)) * (1 - sum(W[:, i] for i, n in enumerate(ns) if n.startswith(("brazo", "antebrazo", "mano"))))
    return ns + ["panza"], np.concatenate([W * (1 - k)[:, None], k[:, None]], 1)


# ---------------------------------------------------------------- leopardo
def leopardo(P, d, frec=13.0, oscuro=0.0):
    """Rosetas partidas en dos o tres manchas, con el medio más tostado, sobre un oro que se aclara en los bordes. El pelo lo ponen las capas del taller."""
    q = P + .013 * np.stack([fractal(P, 20, 3, i) for i in range(3)], -1)
    d1, d2, n = celdas(q, frec, 3)
    ang = fractal(P, frec * 2.4, 2, 6)
    aro = paso_suave(.13, .22, d1) * paso_suave(.44, .34, d1 + .13 * ang) * paso_suave(-.16, -.02, ang + .16 * n)
    chica = celdas(q, frec * 1.9, 8)
    punto = paso_suave(.24, .14, chica[0]) * paso_suave(.42, .50, d1)
    pelo = lomos(P, (170, 170, 30), 2, 2)
    v = fractal(P, 4, 3, 9)
    base = mezcla((.68, .43, .155), (.86, .665, .37), np.clip(.45 + 1.2 * v, 0, 1))
    base = mezcla(base, (.50, .27, .085), .75 * paso_suave(.26, .10, d1))
    base = mezcla(base, (.42, .24, .10), .28 * paso_suave(.1, .5, fractal(P, 15, 3, 13)))
    col = mezcla(base, mezcla((.045, .028, .018), (.13, .075, .04), paso_suave(-.2, .5, fractal(P, 60, 2, 4))), np.clip(aro + punto, 0, 1) * .97)
    return col * (.70 + .40 * pelo)[:, None] * (1 - oscuro), pelo


pelito = lambda Q: .0011 * lomos(Q, (170, 170, 30), 2, 2)
ABAJO = lambda P, N: np.stack([.35 * P[:, 0] + .12 * np.sin(P[:, 2] * 40 + P[:, 0] * 25), .5 * (P[:, 1] + .10), np.full(len(P), -1.0)], 1)


def radio(P):                                         # hasta dónde llega la capa para cada lado: larga atrás, redonda adelante, y abierta en el medio del pecho
    g = np.degrees(np.arctan2(np.abs(P[..., 0]), -(P[..., 1] + .06)))      # 0 adelante, 180 atrás
    r = np.interp(g, (0, 16, 30, 50, 75, 100, 135, 180), (.0, .16, .33, .375, .335, .36, .56, .68))
    return r + .010 * np.sin(np.radians(g) * 14)


v_ = Arcilla((-.66, -.52, .30), (.66, .40, 1.18), .0052)
caida = lambda P: np.linalg.norm(P - NUCA, axis=-1) / np.maximum(radio(P), .05)
v_.cuerpo(vm[0], vm[1], ancho=26, infla=lambda P: .022 + (.010 + .040 * paso_suave(.0, .12, P[..., 1])) * paso_suave(.35, 1.0, caida(P)) + .014 * paso_suave(.45, 1.0, caida(P)) * np.sin(7 * np.arctan2(P[..., 0], P[..., 1] + .06) + .8))
corte = lambda k: C.emparejar(C.recorta(v_, lambda P: (caida(P) < k) & (P[:, 2] < 1.075 + .04 * k) & (P[:, 2] > .40) & (np.abs(P[:, 0]) < .60 * k)))
capa, _adentro = corte(1.0), corte(.970)                      # el ribete va un poco adentro: así no queda una rendija entre los dos


def alisa(p, n, vueltas=12):
    """Esa vuelta de puntos, sin escalones y en n partes iguales."""
    for _ in range(vueltas):
        p = (np.roll(p, 1, 0) + p + np.roll(p, -1, 0)) / 3
    q = np.concatenate([p, p[:1]])
    l_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    return np.stack([np.interp(np.linspace(0, l_[-1], n + 1)[:-1], l_, q[:, k]) for k in range(3)], 1)


_borde = alisa((_adentro[0] + .011 * C.M.normales(*_adentro))[C.orillas(_adentro)[0]], 220, 16)


# ---------------------------------------------------------------- cuentas
def cuentas(eje_, r, filas, largo=.0185, lados=30):
    """Un cordón forrado de cuentas de vidrio: la pieza esculpida, con (cuál a lo largo, qué fila, la forma de cada una) para pintarla."""
    p = np.concatenate([eje_, eje_[:1]])
    n = max(int(np.linalg.norm(np.diff(p, axis=0), axis=1).sum() / largo), 8)
    p = alisa(eje_, n * 5, 0)
    V, F, uv = T.tubo(p, r, lados, cerrado=True)
    k = np.repeat(np.arange(n * 5), lados)
    a = uv[:, 1] * filas
    s = k / 5 + .5 * (np.floor(a) % 2)
    bulto = np.sqrt(np.clip(1 - (2 * (s % 1) - 1) ** 2 * .92 - (2 * (a % 1) - 1) ** 2 * .75, 0, 1))
    V = V + C.M.normales(V, F) * (r * .30 * (bulto - .7))[:, None]
    return (V, F), np.stack([k / 5.0, np.floor(a), bulto], 1)


def alrededor(r, alto, desde=1.115):
    """Una vuelta al cuello a esa distancia, apoyada en lo que haya abajo."""
    vv = [vm[0], capa[0]]
    b = C.BVHTree.FromPolygons(np.concatenate(vv).tolist(), np.concatenate([vm[1], capa[1] + len(vm[0])]).tolist())
    ps = []
    for g in np.linspace(0, 2 * np.pi, 180, endpoint=False):
        x, y = r * 1.12 * math.sin(g), -.115 - r * math.cos(g)
        q = b.ray_cast((x, y, desde), (0, 0, -1))[0]
        ps.append(q[:] if q else (x, y, ps[-1][2] if ps else 1.0))
    ps = np.array(ps)
    ps[:, 2] = np.maximum.reduce([np.roll(ps[:, 2], k) for k in (-2, -1, 0, 1, 2)]) + alto
    return alisa(ps, 180, 60)


ribete, ribete_dato = cuentas(_borde, .0235, 6)
ribete_baja = T.tubo(_borde[::2], .0240, 6, cerrado=True)
_vueltas = [alrededor(r_, .016 + .004 * k) for k, r_ in enumerate((.172, .196, .220))]
_hechas = [cuentas(v, g, 5, .0140, 24) for v, g in zip(_vueltas, (.0118, .0124, .0130))]


def junta(ms):
    n, V, F = 0, [], []
    for v, f, *_ in ms:
        V.append(v)
        F.append(f + n)
        n += len(v)
    return np.concatenate(V), np.concatenate(F)


collares = junta([h_[0] for h_ in _hechas])
collares_dato = np.concatenate([np.column_stack([h_[1], np.full(len(h_[1]), k)]) for k, h_ in enumerate(_hechas)])
collares_baja = junta([T.tubo(v[::4], g * 1.02, 5, cerrado=True) for v, g in zip(_vueltas, (.0118, .0124, .0130))])
collares_trozo = np.concatenate([(np.arange(45 * 10) // 2 // 5) // 8 + 10 * k + 100 * ((np.arange(45 * 10) // 2) % 5 > 2) for k in range(3)])

BLANCO, NEGRO, ROJO = (.90, .87, .79), (.055, .05, .055), (.62, .075, .045)


def vidrio(bulto, col, reino):
    """Cada cuenta, brillosa en el lomo y oscura en la junta."""
    return dict(color=np.asarray(col) * (.28 + .80 * paso_suave(.10, .85, bulto))[:, None], reino=reino * paso_suave(.15, .5, bulto), rug=.62 - .42 * paso_suave(.3, .9, bulto))


def cuentas_ribete(d):
    k, f, b = np.floor(d.dato[:, 0] + .5), np.round(d.dato[:, 1]), np.clip(d.dato[:, 2], 0, 1)
    zig = np.abs((k + 2 * f) % 14 - 7)
    blanca, negra = zig < 1.6, zig > 6.1
    v = .50 + .07 * np.sin(k * 7.3 + f * 3.1)
    col = np.where(blanca[:, None], BLANCO, np.where(negra[:, None], NEGRO, np.stack([v, v, v], 1)))
    return vidrio(b, col, 1.0 * ~(blanca | negra)) | dict(ao=.4 + .6 * d.ao)


def cuentas_collar(d):
    k, f, b, cual = np.floor(d.dato[:, 0] + .5), np.round(d.dato[:, 1]), np.clip(d.dato[:, 2], 0, 1), np.round(d.dato[:, 3])
    m = k % 24
    v = .50 + .07 * np.sin(k * 5.3 + f * 3.1)
    reino = np.where(cual == 0, m >= 18, np.where(cual == 1, m < 9, (m >= 6) & (m < 16)))
    otra = np.where(cual[:, None] == 0, np.where((m < 4)[:, None], NEGRO, BLANCO), np.where(cual[:, None] == 1, np.where((m < 13)[:, None], BLANCO, np.where((m < 20)[:, None], ROJO, BLANCO)), np.where(((m < 2) | (m > 19))[:, None], ROJO, BLANCO)))
    return vidrio(b, np.where(reino[:, None], np.stack([v, v, v], 1), otra), 1.0 * reino) | dict(ao=.4 + .6 * d.ao)




BORDE_M, BORDE_N = _borde, np.gradient(_borde, axis=0)


def trozo_borde(P):                                   # abierto a lo largo, y en ocho tramos
    q = P[:, None] - BORDE_M[None]
    i = (q ** 2).sum(2).argmin(1)
    lado = np.cross(BORDE_N[i], BORDE_M[i] - NUCA)
    return i // 28 + 100 * ((q[np.arange(len(P)), i] * lado).sum(1) > 0)


def capa_(d):
    col, pelo = leopardo(d.P, d)
    return dict(color=col, rug=.78, alto=pelito)


def largo_capa(P):                                    # lo que mide el pelo: corto en los hombros, largo atrás, y nada debajo del ribete
    q = caida(P)
    return (.020 + .014 * paso_suave(.35, .9, q)) * paso_suave(1.0, .93, q)


def pano(d):
    k = .5 + .5 * np.sin(np.arctan2(d.P[:, 1], d.P[:, 0]) * 150 + d.P[:, 2] * 160)
    v = .28 + .18 * k + .05 * d.cav + .06 * fractal(d.P, 30, 3)
    return dict(color=np.stack([v, v, v], 1), rug=.8, reino=1, ao=.5 + .5 * d.ao, alto=lambda Q: .0012 * np.sin(np.arctan2(Q[:, 1], Q[:, 0]) * 150 + Q[:, 2] * 160))


# el taparrabo: el mismo cuero, con flecos
t_ = Arcilla((-.62, -.62, .02), (.62, .36, .66), .0050)
t_.cuerpo(c.V, c.T, ancho=16, infla=lambda P: .026 + .010 * np.sin(np.arctan2(P[..., 0], P[..., 1]) * 9) * paso_suave(.42, .25, P[..., 2]))
_tm = t_.malla()
_c = _tm[0][_tm[1]].mean(1)
_f0 = en_reposo(_c)
_k = (_f0 > INGLE - (.60 + .06 * np.sin(np.arctan2(_c[:, 0], _c[:, 1]) * 23)) * (INGLE - RODILLA)) & (_c[:, 2] < .46 + .10 * (_c[:, 1] + .1)) & (np.abs(_c[:, 0]) < .5) & es_pierna(_c)
_q = C.M.quedan(dict(V=_tm[0], T=_tm[1]), _k)
taparrabo = (_q["V"], _q["T"])


def taparrabo_(d):
    col, pelo = leopardo(d.P, d, 16)
    return dict(color=col, rug=.74, alto=pelito)


ci = Arcilla((-.40, -.42, .30), (.40, .26, .56), .0036)


def en_cinto(P):                                      # el cinto, debajo de la panza
    k = np.sqrt((P[..., 0] / .325) ** 2 + ((P[..., 1] + .10) / .255) ** 2)
    a_, z = (k - 1) * .28, P[..., 2] - .432 - .12 * (P[..., 1] + .10)
    return (np.sqrt((a_ / .024) ** 2 + (z / .030) ** 2) - 1) * .024


ci.pone(en_cinto, (-.39, -.41, .32), (.39, .24, .54))


def _grilla(P):
    """Las cuentas del cinto, en hileras: (cuál alrededor, qué hilera, cuánto le falta para la junta)."""
    a_ = np.arctan2(P[:, 0], -(P[:, 1] + .10)) / (2 * np.pi) * 168
    z = (P[:, 2] - .432 - .12 * (P[:, 1] + .10)) / .0108 + .5
    a_ = a_ + .5 * (np.floor(z) % 2)
    return np.floor(a_), np.floor(z), np.sqrt(np.clip(1 - (2 * (a_ % 1) - 1) ** 2 * .85 - (2 * (z % 1) - 1) ** 2 * .85, 0, 1))


def cinto_(d):
    a_, z, b2 = _grilla(d.P)
    rombo = np.abs(a_ % 14 - 7) + 1.6 * np.abs(z)
    blanca, roja = (rombo < 4.6) & (rombo > 2.4), rombo <= 2.4
    v = .50 + .07 * np.sin(a_ * 5.3 + z * 3.1)
    col = np.where(blanca[:, None], BLANCO, np.where(roja[:, None], NEGRO, np.stack([v, v, v], 1)))
    return vidrio(b2, col, 1.0 * ~(blanca | roja)) | dict(ao=.4 + .6 * d.ao, alto=lambda Q: .0040 * _grilla(Q)[2])


# ---------------------------------------------------------------- la cabeza
g_ = Arcilla((-.24, -.36, .98), (.24, .16, 1.60), .0030)
g_.cuerpo(c.V, c.T, ancho=14, infla=.020)
g_.bola((0, -.095, 1.33), (.142, .165, .135), k=.03)
for x in (-1, 1):
    g_.curva([(.080 * x, -.095, 1.415), (.108 * x, -.088, 1.475), (.120 * x, -.082, 1.515)], [.040, .036, .016], k=.02, chato=((.25 * x, -1, .1), .42))       # las orejas del leopardo
    g_.curva([(.084 * x, -.122, 1.425), (.108 * x, -.114, 1.470), (.118 * x, -.106, 1.500)], [.020, .021, .008], k=.008, chato=((.25 * x, -1, .1), .5), saca=True)
g_.curva([(0, -.262, 1.345), (0, -.235, 1.420), (0, -.13, 1.470)], [.016, .024, .02], k=.03)       # el lomo del hocico, sobre la frente


def en_capucha(P):
    frente = 1.322 + .10 * np.abs(P[:, 0]) - .9 * np.maximum(P[:, 1] + .215, 0)               # sobre la frente, y baja por delante de las orejas hasta la nuca
    return (P[:, 2] > np.maximum(frente, 1.02)) & (P[:, 2] > 1.03)


gorro = C.emparejar(C.recorta(g_, en_capucha), 8)


def gorro_(d):
    col, pelo = leopardo(d.P, d, 21)
    P = np.abs(d.P[:, 0])
    adentro = paso_suave(.030, .012, np.hypot((P - .106) / 1.1, (d.P[:, 2] - 1.468) / 1.5)) * (d.N[:, 1] < -.3)
    return dict(color=mezcla(col, (.42, .27, .20), adentro), rug=.72, alto=pelito)


def largo_gorro(P):                                   # corto en la frente y en las orejas, más largo atrás
    return (.015 + .009 * paso_suave(-.20, .02, P[:, 1])) * (1 - .55 * paso_suave(1.44, 1.49, P[:, 2])) * paso_suave(.0, .035, P[:, 2] - (1.322 + .10 * np.abs(P[:, 0]) - .9 * np.maximum(P[:, 1] + .215, 0)) + .012)


def peina_gorro(P, N):                                # para atrás desde el hocico, y para abajo en la nuca
    return np.stack([.6 * P[:, 0], np.full(len(P), .8), -.35 - 1.1 * paso_suave(-.05, .05, P[:, 1])], 1)


# la barba: rulos blancos, cada uno un tirabuzón que se cierra en la punta
b_ = Arcilla((-.20, -.50, .74), (.20, .02, 1.32), .0023)
for x in (-1, 1):
    b_.curva([(.116 * x, -.150, 1.200), (.112 * x, -.200, 1.130), (.074 * x, -.262, 1.085), (.022 * x, -.290, 1.060)], [.014, .026, .036, .040], k=.02)
MECHAS = []                                           # por dónde va cada rulo: las tiras los siguen


def rulo(p0, va, largo_, r, vueltas, fase, gordo, k=.0035):
    """Un tirabuzón de p0 para va, de ese largo; r, lo ancho del rulo."""
    va = C.M.unidad(np.asarray(va, float))
    e1 = C.M.unidad(np.cross(va, (0, 1.0, .1)))
    e2 = np.cross(va, e1)
    n = int(5 * vueltas) + 3
    s_ = np.linspace(0, 1, n)
    rr = r * paso_suave(0, .25, s_) * (1 - .35 * s_)
    p = np.asarray(p0) + va * (largo_ * s_)[:, None] + e1 * (rr * np.cos(fase + 2 * np.pi * vueltas * s_))[:, None] + e2 * (rr * np.sin(fase + 2 * np.pi * vueltas * s_))[:, None]
    b_.curva(p, gordo * (.55 + .75 * np.sin(np.pi * np.clip(s_ * .85 + .12, 0, 1))) * (1 - .75 * s_ ** 4), k=k, tramos=2 * n)
    MECHAS.append(p)


for x in (-1, 1):
    for k in range(4):                                # el bigote, en mechones que se enroscan para los costados
        u = k / 3
        b_.curva([((.002 + .034 * u) * x, -.318 + .010 * u, 1.182 - .004 * u), ((.026 + .030 * u) * x, -.328 + .018 * u, 1.168 - .008 * u), ((.048 + .032 * u) * x, -.320 + .020 * u, 1.130 - .006 * u),
                  ((.054 + .036 * u) * x, -.312 + .018 * u, 1.100 - .010 * (k % 2))], [.008, .0125, .0090, .002], k=0)
    for k in range(6):                                # y las cejas, de a pelos, tupidas
        u = k / 5
        b_.curva([((.014 + .060 * u) * x, -.289 + .030 * u ** 2, 1.280 + .010 * math.sin(3 * u)), ((.034 + .074 * u) * x, -.300 + .046 * u ** 2, 1.297 + .002 * math.sin(3 * u))], [.0045, .0018], k=.003)
b_.curva([(0, -.295, 1.090), (0, -.306, 1.030), (.004, -.312, .960), (.010, -.314, .900)], [.046, .054, .040, .012], k=.02)
b_.curva([(0, -.307, 1.108), (0, -.313, 1.095)], [.018, .016], k=.01)
_dado = np.random.RandomState(5)
for capa_n, (cuantos, corre, baja_, acorta) in enumerate(((22, .000, .030, 1.0), (19, .013, .004, .84), (15, .024, -.020, .62))):      # tres capas, de adentro para afuera, cada una más corta
    for k in range(cuantos):
        u = -1 + 2 * (k + .5 + _dado.uniform(-.25, .25)) / cuantos
        g_u = u * 1.42
        cae = ((.235 + .07 * _dado.uniform()) * (1 - .60 * u * u)) * acorta
        p0 = np.array((.110 * math.sin(g_u), -.148 - .155 * math.cos(g_u) - corre, 1.082 + .115 * u * u - baja_))
        rulo(p0, (-.16 * u, -.10 + .05 * capa_n, -1), cae, .0135 + .005 * _dado.uniform(), 1.5 + 1.3 * cae / .25, _dado.uniform(0, 6.3), .0125 + .002 * _dado.uniform(), .0015)


def hebra(P, fino=1.0):
    """Los pelos caen para abajo, ondeando con el mechón."""
    q = P + .010 * np.stack([np.sin(P[..., 2] * 60 + 20 * P[..., 0]), np.cos(P[..., 2] * 52 + 24 * P[..., 0]), 0 * P[..., 0]], -1)
    return lomos(q, (165 * fino, 165 * fino, 9), 2, 2)


b_.relieve(lambda P: .0034 * (hebra(P, .62) - .72), .012)


def barba_(d):
    f = hebra(d.P)
    raiz = paso_suave(1.05, 1.16, d.P[:, 2]) * paso_suave(-.25, -.17, d.P[:, 1])               # en las patillas todavía queda gris
    col = mezcla((.170, .148, .135), (.86, .84, .80), np.clip(-.16 + .80 * f ** 2 + .62 * np.clip(d.cav, -1, .5) + .75 * (d.ao - .45), 0, 1))
    col = np.maximum(col, np.array((.30, .28, .265)) * (paso_suave(1.05, 1.09, d.P[:, 2]) * paso_suave(-.24, -.27, d.P[:, 1]))[:, None])      # el bigote y las cejas no tienen fondo oscuro
    col = np.maximum(col, (.47, .445, .42))                                                   # de acá sacan su color los mechones: uno que naciera en un hueco salía negro entero
    return dict(color=mezcla(col, col * (.80, .78, .77), raiz), rug=.50, piel=.35, alto=lambda Q: .0022 * hebra(Q))


def ojo(d):
    """Castaño muy oscuro, con el aro celeste que les sale a los viejos, y la vena en el blanco."""
    o, _ = c.ojos["l"]
    k = np.linalg.norm(np.cross(C.M.unidad(d.P - o), C.M.unidad(np.array((-.04, -1, -.10)))), axis=1)
    rayos = .5 + .5 * fractal(d.P, 260, 2, 4)
    iris = mezcla(mezcla((.12, .055, .025), (.34, .17, .07), np.clip(rayos * 1.2 - .1, 0, 1)), (.42, .50, .55), .75 * paso_suave(.36, .47, k))
    blanco = mezcla((.74, .67, .57), (.50, .22, .16), .55 * paso_suave(.75, .97, lomos(d.P, 90, 2, 6)) + .3 * paso_suave(.75, 1, k))
    return dict(color=mezcla(mezcla(blanco, iris, paso_suave(.53, .47, k)), (.012, .010, .010), paso_suave(.23, .18, k)), rug=.05, brilla=.10 * paso_suave(.52, .46, k) * (k > .2), alto=lambda Q: 0 * Q[:, 0])


# las muñequeras: cuero negro cruzado
def munequera():
    w_ = Arcilla((.50, -.50, .74), (.96, -.05, 1.06), .0040)
    e1, e2 = A["lowerarm_l"], A["hand_l"]
    u_ = C.M.unidad(e2 - e1)
    largo = np.linalg.norm(e2 - e1)
    t = lambda P: ((P - e1) @ u_) / largo
    w_.cuerpo(c.V, c.T, ancho=8, infla=lambda P: .013 + .006 * np.abs(np.sin(t(P) * 26)))
    return C.emparejar(C.recorta(w_, lambda P: (t(P) > .42) & (t(P) < .93)), 5), t


muneq, _t = munequera()


def cuero(d):
    k = np.abs(np.sin(_t(np.stack([np.abs(d.P[:, 0]), d.P[:, 1], d.P[:, 2]], 1)) * 26))
    return dict(color=mezcla((.075, .055, .042), (.27, .19, .13), np.clip(.55 * k + .4 * fractal(d.P, 20, 3), 0, 1)), rug=.55, alto=lambda Q: .0012 * fractal(Q, 60, 2))


# ---------------------------------------------------------------- el escudo
LARGO, ANCHO, GRUESO = 1.30, .66, .034                         # las mitades: de punta a punta mide 2,6 y de lado a lado 1,3


def perfil(u):                                        # lo ancho a lo largo, de -1 a 1: una hoja
    return ANCHO * np.maximum(1 - np.abs(u) ** 2.15, 0) ** .80


def fondo(x, y):
    """Lo alto del cuero en cada lugar: abarquillado, y más alto en las puntas."""
    u = np.clip(y / LARGO, -1, 1)
    return -.005 + .150 * np.clip(np.abs(x) / ANCHO, 0, 1.2) ** 2.4 + .22 * np.abs(u) ** 2.6 + .010 * np.sin(y * 5 + x * 3) * np.clip(np.abs(x) / ANCHO, 0, 1)


def cara(arriba, nu, nv):
    def f(u, v):
        s = -1 + 2 * (.5 - .5 * np.cos(np.pi * u) * (1 - .25 * np.sin(np.pi * u) ** 2))
        y = -s * LARGO * .9995
        x = (2 * v - 1 if arriba else 1 - 2 * v) * perfil(s)
        return np.stack([x, y, fondo(x, y) - (0 if arriba else GRUESO * np.clip(perfil(s) / .12, 0, 1))], 1)
    V, T, _ = hoja(f, nu, nv)
    return V, T


def ruido_fino(P):
    d1, _, n = celdas(P, 46, 12)
    return np.where(d1 < .42, n, .5)


def gasto(P):
    """Dónde el cuero perdió el pelo: el borde, a los lados de los tajos, donde apoya las rodillas y algún manchón. 1, pelado."""
    al_borde = perfil(P[:, 1] / LARGO) - np.abs(P[:, 0])
    v = fractal(P, 7, 4, 41)
    r = paso_suave(.075, .02, al_borde + .07 * v)
    for x in (-1, 1):
        r = np.maximum(r, .8 * paso_suave(.145, .06, np.hypot(P[:, 0] - .27 * x, P[:, 1] + .33) + .10 * v))
    return np.maximum(r, .85 * paso_suave(.30, .42, fractal(P, 4.5, 4, 77)))


def vaca(P):
    """Un overo de los nguni: castaño quemado y negro, con el blanco salpicado en el borde de cada mancha, y pocas manchas blancas."""
    q = np.stack([P[:, 0], P[:, 1] * .75, np.zeros(len(P))], 1) + .06 * np.stack([fractal(P, 6, 4, i) for i in (0, 1, 1)], -1)
    m1, m2 = fractal(q, 2.1, 3, 11), fractal(q, 1.7, 3, 23)
    grano = ruido_fino(P)
    negro = paso_suave(-.02, .02, m1 - .02 + .10 * (grano - .5))
    crema = paso_suave(-.02, .02, m2 - .235 + .34 * (grano - .5))
    pelo = lomos(P, (130, 24, 60), 2, 2)
    col = mezcla((.340, .150, .066), (.560, .285, .135), np.clip(.5 + 1.2 * fractal(P, 5, 4), 0, 1))
    col = mezcla(col, (.20, .085, .04), .6 * paso_suave(.10, .0, np.abs(m1 - .02)))                       # más quemado contra el negro
    col = mezcla(mezcla(col, mezcla((.050, .037, .032), (.140, .092, .070), paso_suave(-.1, .5, fractal(P, 11, 3, 5))), negro), (.80, .71, .57), crema)
    return col * (.66 + .48 * pelo)[:, None]


def tajos(P):
    """Las dos hileras de tajos por donde se trenza la tira que sujeta el palo (amagabelo)."""
    x, y = np.abs(P[:, 0]), P[:, 1]
    largo = (np.abs(y) < 1.02)
    f = (y * 9.5) % 1 - .5
    tira = paso_suave(.046, .040, np.abs(x - .098)) * paso_suave(.27, .23, np.abs(f)) * largo
    borde = paso_suave(.060, .054, np.abs(x - .098)) * paso_suave(.38, .34, np.abs(f)) * largo
    return tira, borde


def escudo(d):
    P = d.P
    tira, borde = tajos(P)
    pelado = gasto(P)
    cuero_ = mezcla((.27, .155, .085), (.50, .335, .205), np.clip(.5 + 1.1 * fractal(P, 9, 4, 6), 0, 1))
    raya = paso_suave(.965, .995, lomos(P, (9, 5, 9), 2, 15)) * paso_suave(-.1, .3, fractal(P, 3, 2, 4))      # rayones viejos
    col = mezcla(vaca(P), cuero_, np.clip(pelado * 1.15, 0, 1))
    col = mezcla(col, (.56, .43, .30), .6 * raya)
    al_borde = perfil(P[:, 1] / LARGO) - np.abs(P[:, 0])
    col = mezcla(col, (.12, .075, .05), .75 * paso_suave(.030, .012, al_borde))
    col = mezcla(col, (.040, .026, .019), borde)
    v = .42 + .12 * fractal(P, 26, 3, 5) + .10 * lomos(P, (30, 160, 30), 2, 5)
    col = mezcla(col, np.stack([v, v, v], 1), tira)
    mugre = np.exp(-(np.hypot((np.abs(P[:, 0]) - .20) / .26, (P[:, 1] + .02) / .42)) ** 2)      # el polvo donde se arrodilla
    col = mezcla(col, (.36, .26, .17), .22 * mugre)

    def alto(Q):
        a_, b2 = tajos(Q)
        return .0010 * lomos(Q, (130, 24, 60), 2, 2) + .012 * a_ - .005 * b2 * (1 - a_) - .0016 * paso_suave(.965, .995, lomos(Q, (9, 5, 9), 2, 15)) + .0012 * fractal(Q, 34, 3, 2) + .0010 * a_ * lomos(Q, (30, 160, 30), 2, 5)
    return dict(color=col, reino=tira, rug=np.clip(.74 - .20 * pelado - .16 * tira, .3, .9), alto=alto)


def largo_vaca(P):
    return .030 * (1 - gasto(P)) * paso_suave(.02, .09, perfil(P[:, 1] / LARGO) - np.abs(P[:, 0]))


def escudo_abajo(d):
    """Por abajo, el cuero sin pelo, curtido."""
    P = d.P
    tira, _ = tajos(P)
    v = fractal(P, 5, 4, 2)
    col = mezcla((.33, .20, .12), (.50, .34, .21), np.clip(.5 + v, 0, 1))
    return dict(color=mezcla(col, (.44, .44, .44), tira), reino=tira, rug=.7, alto=lambda Q: .0015 * fractal(Q, 40, 3) + .008 * tajos(Q)[0])


_canto = lambda n: np.stack([np.concatenate([perfil(np.cos(np.linspace(0, np.pi, n))), -perfil(np.cos(np.linspace(np.pi, 2 * np.pi, n)))[1:-1]]),
                             np.concatenate([LARGO * np.cos(np.linspace(0, np.pi, n)), LARGO * np.cos(np.linspace(np.pi, 2 * np.pi, n))[1:-1]])], 1)


_medio_canto = lambda n: (lambda p: np.column_stack([p, fondo(p[:, 0], p[:, 1]) - GRUESO / 2]))(_canto(n))


def canto_cosido():
    """El borde doblado y cosido con tiento: una vuelta cada seis centésimas, cada una un poco distinta, con algún tramo gastado."""
    p = alisa(_medio_canto(400), 1500, 0)
    s_ = np.linspace(0, 1, 1500, endpoint=False)
    V, F, uv = T.tubo(p, .0245, 20, cerrado=True)
    k, a_ = np.repeat(np.arange(1500), 20), uv[:, 1]
    puntadas = 104
    f_ = (s_[k] * puntadas + .55 * np.sin(2 * np.pi * a_)) % 1
    n_ = np.floor(s_[k] * puntadas + .55 * np.sin(2 * np.pi * a_)) % puntadas
    tiento = np.sqrt(np.clip(1 - ((f_ - .5) / .27) ** 2, 0, 1)) * (.8 + .35 * np.sin(n_ * 5.1))
    V = V + C.M.normales(V, F) * (.0085 * tiento + .004 * fractal(V, 30, 3, 9))[:, None]
    return (V, F), np.stack([tiento, n_], 1)


canto_, canto_dato = canto_cosido()
_pb = alisa(_medio_canto(400), 100, 0)
canto_baja = T.tubo(_pb, .027, 6, cerrado=True)
canto_trozo = (np.arange(1200) // 2 // 6) // 10 + 100 * ((np.arange(1200) // 2) % 6 > 2)


def cuerito(d):
    t_, n_ = np.clip(d.dato[:, 0], 0, 1), np.round(d.dato[:, 1])
    abajo = mezcla((.070, .043, .028), (.20, .125, .075), np.clip(.5 + 1.2 * fractal(d.P, 22, 3, 2), 0, 1))
    arriba_ = mezcla((.235, .140, .078), (.47, .32, .19), np.clip(.45 + .3 * np.sin(n_ * 3.7) + .5 * fractal(d.P, 40, 3, 3), 0, 1))
    return dict(color=mezcla(abajo, arriba_, paso_suave(.15, .6, t_)) * (.7 + .3 * t_)[:, None], rug=.72 - .22 * t_, alto=lambda Q: .0009 * fractal(Q, 90, 2, 5))


# el palo, por abajo del cuero, que sale por las dos puntas: forrado del reino, con un penacho de cola de leopardo
ZP = float(fondo(np.array([0.0]), np.array([LARGO]))[0])
pa = Arcilla((-.09, .96, -.08), (.09, 1.80, .50), .0036)
pa.curva([(0, .98, float(fondo(np.array([0.]), np.array([.98]))[0]) - .070), (0, 1.16, float(fondo(np.array([0.]), np.array([1.16]))[0]) - .068), (0, 1.32, ZP - .030), (0, 1.46, ZP + .035), (0, 1.56, ZP + .065)], [.026, .032, .034, .033, .030])
for y_, z_ in ((1.36, -.012), (1.56, .065)):
    pa.bola((0, y_, ZP + z_), (.046, .022, .046), k=.006)
pa.curva([(0, 1.57, ZP + .068), (0, 1.63, ZP + .085), (0, 1.70, ZP + .110), (0, 1.78, ZP + .150)], [.028, .044, .034, .004])
pa.relieve(lambda P: np.where(P[:, 1] > 1.58, .008 * (lomos(P, (70, 12, 70), 2, 1) - .6), .0045 * np.sin(P[:, 1] * 210)), .012)


def palo(d):
    """Vara de madera, forrada con tela del reino y sujeta con alambre de bronce; en la punta, la cola de un leopardo."""
    y = d.P[:, 1]
    pen = y > 1.582
    k = .5 + .5 * np.sin(y * 210)
    v = (.26 + .24 * k) * (.85 + .5 * fractal(d.P, 30, 3, 2))
    col, _ = leopardo(d.P, d, 22)
    arr = (np.abs(y - 1.36) < .024) | (np.abs(y - 1.56) < .024)
    hilo = .5 + .5 * np.sin(y * 900)
    bronce = mezcla((.30, .17, .06), (.88, .62, .27), np.clip(.25 + .7 * hilo * d.ao, 0, 1))
    col = np.where(pen[:, None], col, np.where(arr[:, None], bronce, np.stack([v, v, v], 1)))
    return dict(color=col, reino=1.0 * ~(pen | arr), metal=.8 * arr, rug=np.where(arr, .34, .74), alto=lambda Q: .0012 * np.sin(Q[:, 1] * 900) * (np.abs(np.abs(Q[:, 1] - 1.46) - .10) < .024))


# ---------------------------------------------------------------- las zarzas
class Zarza:
    """Un manojo de tallos: curvas = [(puntos, radios, hueso raíz)]. Da la pieza esculpida, la de la malla, y en qué tallo y a qué altura está cada punto."""

    def __init__(s, curvas, lados=6, tramo=.042, tuerto=.03):
        s.ejes, alta, baja, dato, trozos = [], [], [], [], []
        r = np.random.RandomState(29)
        for i, (pts, rad) in enumerate(curvas):
            largo = np.linalg.norm(np.diff(suave(pts, 60), axis=0), axis=1).sum()
            n = max(int(largo / tramo), 6)
            tuerce = lambda q: q + tuerto * np.stack([fractal(q + 3.1 * i, 6.5, 2, k) for k in range(3)], 1) * (np.sin(np.pi * np.linspace(0, 1, len(q))) ** .5)[:, None]
            p, g = tuerce(suave(pts, n)), np.maximum(suave(np.asarray(rad, float), n), .0022)
            s.ejes.append((p, np.linspace(0, 1, n + 1)))
            baja.append(T.tubo(p, g * 1.03, lados))
            anillo = np.arange(n * lados * 2) // 2
            trozos.append(1000 * i + 10 * (anillo // lados // 9) + (anillo % lados >= lados // 2))
            m = n * 7
            p, g = tuerce(suave(pts, m)), np.maximum(suave(np.asarray(rad, float), m), .0022)
            V, F, uv = T.tubo(p, g, 22)
            k = np.repeat(np.arange(m + 1), 22)
            a_, z = 2 * np.pi * uv[:, 1], k / m * largo
            cuerda = np.abs(np.sin(1.5 * a_ + z * 38 + i))                          # dos tallos trenzados que se volvieron uno
            nudos = r.uniform(0, largo, int(largo / .13) + 1)
            nudo = np.exp(-((z[:, None] - nudos[None]) / .012) ** 2).max(1)
            V = V + C.M.normales(V, F) * (g[k] * (.30 * cuerda - .16 + .42 * nudo + .30 * fractal(V, 46, 3, 6)))[:, None]
            alta.append((V, F))
            dato.append(np.stack([np.full(len(V), i), k / m, cuerda, nudo], 1))
        s.HV = junta(alta)
        s.baja, s.dato, s.trozo = junta(baja), np.concatenate(dato), np.concatenate(trozos)

    def donde(s, P):
        """(tallo, a qué altura) de cada punto."""
        mejor, cual, t = np.full(len(P), 9e9), np.zeros(len(P), int), np.zeros(len(P))
        for i, (p, u) in enumerate(s.ejes):
            d = ((P[:, None] - p[None]) ** 2).sum(2)
            k = d.argmin(1)
            m = d[np.arange(len(P)), k]
            c_ = m < mejor
            mejor, cual, t = np.where(c_, m, mejor), np.where(c_, i, cual), np.where(c_, u[k], t)
        return cual, t

    def en(s, i, t):
        """(lugar, para dónde va) a esa altura del tallo i."""
        p, u = s.ejes[i]
        q = np.array([np.interp(t, u, p[:, k]) for k in range(3)])
        q2 = np.array([np.interp(min(t + .03, 1), u, p[:, k]) - np.interp(max(t - .03, 0), u, p[:, k]) for k in range(3)])
        return q, C.M.unidad(q2)


def marco(hacia, arriba, talla, giro=0.0):
    """La matriz que pone una pieza hecha a lo largo de +Y, con el lomo para +Z, mirando para ahí."""
    y = C.M.unidad(np.asarray(hacia, float))
    z = np.asarray(arriba, float) - y * (np.asarray(arriba, float) @ y)
    z = C.M.unidad(z)
    return np.stack([np.cross(y, z), y, z], 1) @ euler(y=giro) * talla


PUNO = {l: (A[f"middle_01_{l}"] + A[f"middle_03_{l}"]) / 2 for l in "lr"}
W_ = PUNO["l"]
_en = lambda pts: [tuple(np.array(p) + W_) for p in pts]
TALLOS = [(_en([(0, 0, -.02), (.012, -.012, .10), (.080, -.045, .20), (.070, -.100, .32), (-.030, -.100, .40), (-.085, -.035, .365), (-.050, .010, .300), (.004, -.010, .305)]), [.021, .021, .019, .016, .013, .010, .007, .003]),
          (_en([(0, 0, .02), (.015, .010, -.10), (.080, .035, -.19), (.080, .075, -.31), (-.010, .085, -.38), (-.065, .040, -.345), (-.045, .015, -.290)]), [.021, .019, .016, .013, .010, .007, .003]),
          (_en([(.012, -.012, .07), (.10, .03, .12), (.18, .05, .20), (.235, .02, .30), (.215, -.04, .365), (.165, -.035, .345)]), [.014, .013, .011, .009, .006, .003]),
          (_en([(.018, .012, -.08), (-.04, .05, -.15), (-.115, .045, -.20), (-.150, .01, -.275), (-.125, -.02, -.32)]), [.011, .010, .008, .006, .003])]
manos = Zarza(TALLOS)
CERCO = [([(-.42, .30, .02), (-.66, .42, .06), (-.80, .58, .24), (-.74, .74, .52), (-.56, .82, .78), (-.36, .80, .90), (-.26, .72, .80), (-.33, .66, .70)], [.034, .038, .034, .029, .023, .017, .011, .004]),
         ([(.40, .42, .00), (.62, .56, .08), (.74, .74, .30), (.62, .88, .56), (.40, .94, .70), (.28, .88, .60), (.36, .82, .50)], [.032, .036, .031, .025, .018, .011, .004]),
         ([(.02, .98, .06), (-.10, 1.12, .20), (-.04, 1.16, .46), (.12, 1.08, .74), (.14, .96, .98), (.02, .90, 1.08), (-.08, .92, .98), (-.02, .95, .90)], [.030, .033, .030, .026, .020, .014, .009, .004]),
         ([(-.50, -.10, .00), (-.68, -.26, .10), (-.62, -.52, .24), (-.50, -.80, .27), (-.34, -.98, .33), (-.24, -1.02, .46), (-.32, -.96, .53)], [.028, .032, .028, .023, .017, .011, .004]),
         ([(.52, .02, .00), (.70, -.12, .10), (.66, -.36, .27), (.56, -.58, .33), (.46, -.66, .47), (.52, -.60, .56), (.58, -.56, .50)], [.026, .030, .026, .020, .014, .009, .004]),
         ([(.20, .30, -.03), (.26, .24, -.16), (.18, .10, -.30), (.24, -.04, -.44), (.16, -.10, -.56)], [.026, .024, .018, .011, .003]),       # y las raíces, colgando
         ([(-.18, -.30, -.03), (-.26, -.34, -.15), (-.16, -.44, -.28), (-.24, -.52, -.38)], [.023, .020, .013, .003]),
         ([(.05, .60, -.02), (-.05, .66, -.14), (.06, .74, -.27), (-.02, .84, -.36)], [.022, .019, .012, .003]),
         ([(-.74, .74, .52), (-.86, .72, .64), (-.92, .60, .76), (-.84, .52, .82), (-.79, .57, .75)], [.018, .015, .011, .007, .003]),       # ramas que salen de las otras
         ([(-.04, 1.16, .46), (-.20, 1.20, .58), (-.30, 1.10, .70), (-.24, 1.02, .74)], [.017, .013, .009, .003]),
         ([(.62, .88, .56), (.74, .92, .70), (.72, .84, .84), (.64, .80, .80)], [.016, .012, .008, .003])]
cerco = Zarza(CERCO, tramo=.052)
MADRE = {8: (0, .42), 9: (2, .40), 10: (1, .48)}         # de cuál sale cada rama, y a qué altura


def zarza(d):
    """Casi negra, con el lomo encerado, morada en unos lados y verde en otros; más tierna para la punta. Entre las vueltas le corre una luz."""
    t, cuerda, nudo = np.clip(d.dato[:, 1], 0, 1), np.clip(d.dato[:, 2], 0, 1), np.clip(d.dato[:, 3], 0, 1)
    v = np.clip(.5 + 1.3 * fractal(d.P, 7, 3, 14), 0, 1)
    vieja = mezcla((.085, .058, .072), (.080, .100, .055), v)
    lomo_ = mezcla((.330, .200, .265), (.270, .330, .165), v)
    joven = mezcla((.46, .20, .34), (.36, .52, .17), v)
    col = mezcla(vieja, lomo_, paso_suave(.25, .95, cuerda))
    col = mezcla(col, joven, .70 * paso_suave(.62, 1.0, t))
    col = mezcla(col, (.33, .22, .20), .5 * nudo)
    grieta = paso_suave(.20, .04, cuerda) * paso_suave(-.05, .25, fractal(d.P, 5, 2, 33))
    luz_ = mezcla((.55, .30, 1.0), (.35, 1.0, .45), v)
    col = mezcla(col, luz_, .85 * grieta)
    return dict(color=col * (.75 + .4 * fractal(d.P, 60, 2, 5))[:, None], rug=.58 + .20 * (1 - cuerda) + .1 * fractal(d.P, 20, 2, 3), piel=.30, brilla=.42 * grieta, alto=lambda Q: .0011 * fractal(Q, 120, 2, 8))


def lamina(nu, nv):
    """Una hoja de un casillero de largo, a lo largo de +Y, abarquillada y con la punta caída."""
    def f(u, v):
        x = (2 * v - 1) * .24 * np.sin(np.pi * np.clip(u * .96 + .04, 0, 1) ** .72) ** .85
        return np.stack([x, u, .10 * np.abs(x) / .24 * (1 - .4 * u) + .22 * u - .50 * u ** 2.4 + .012 * np.sin(u * 22) * np.abs(x) / .24], 1)
    V, T_, uv = hoja(f, nu, nv)
    return (V, T_[:, ::-1] if np.cross(V[T_[0, 1]] - V[T_[0, 0]], V[T_[0, 2]] - V[T_[0, 0]])[2] < 0 else T_), uv


_ho, _ho_uv = lamina(48, 24)
_hb, _ = lamina(4, 4)


def verde(d):
    u, w = d.dato[:, 0], np.abs(2 * d.dato[:, 1] - 1)
    media = paso_suave(.10, .02, w)
    nervio = paso_suave(.80, .97, np.abs(np.sin((u - .34 * w) * 21))) * (1 - media)
    v = np.clip(.5 + 1.2 * fractal(d.P, 5, 3, 2), 0, 1)
    col = mezcla(mezcla((.050, .115, .040), (.135, .265, .065), v), (.40, .13, .26), .62 * paso_suave(.62, 1.0, u) + .35 * paso_suave(.75, 1.0, w))
    col = mezcla(col, (.48, .60, .27), .75 * media + .38 * nervio)
    return dict(color=col, rug=.38 + .15 * v, piel=.45, ao=np.ones(len(u)), alto=lambda Q: .010 * paso_suave(.10, .02, np.abs(Q[:, 0]) / .24) + .004 * np.abs(np.sin((Q[:, 1] - .34 * np.abs(Q[:, 0]) / .24) * 21)))


def capullo_(nu, nv, detalle=True):
    """Un capullo de un casillero de largo: cuatro pétalos cerrados, retorcidos, que se abren apenas en la punta."""
    def f(u, v):
        a_ = 2 * np.pi * v
        r = .185 * np.sin(np.pi * np.clip(u, 0, 1) ** .62) ** .8 * (1 - .15 * u) + .010
        p = np.abs(np.cos(2 * a_ + 3.4 * u)) if detalle else .7
        r = r * (.80 + .28 * p ** .5)
        return np.stack([r * np.cos(a_), u + .02 * p, r * np.sin(a_) + .16 * u * u], 1)
    V, T_, uv = hoja(f, nu, nv)
    m = V[T_].mean(1)
    n_ = np.cross(V[T_[:, 1]] - V[T_[:, 0]], V[T_[:, 2]] - V[T_[:, 0]])
    if (n_ * (m - (0, .5, .05))).sum() < 0:
        T_ = T_[:, ::-1]
    return (V, T_), uv


_ca, _ca_uv = capullo_(60, 48)
_cb, _ = capullo_(6, 8, False)


def petalo(base, medio_, punta, luz_):
    def f(d):
        u, a_ = d.dato[:, 0], 2 * np.pi * d.dato[:, 1]
        p = np.abs(np.cos(2 * a_ + 3.4 * u))
        junta_ = paso_suave(.34, .04, p)
        col = mezcla(mezcla(base, medio_, paso_suave(.10, .45, u)), punta, paso_suave(.55, 1.0, u))
        col = mezcla(col, col * .55, .7 * paso_suave(.5, .95, np.abs(np.sin(a_ * 14 + 9 * u))) * (1 - junta_))
        enc = paso_suave(.25, .8, u) * junta_ + .55 * paso_suave(.80, 1.0, u)
        return dict(color=mezcla(col, luz_, np.clip(enc, 0, 1)), rug=.34, piel=.45, brilla=.80 * np.clip(enc, 0, 1), ao=np.ones(len(u)))
    return f


# dónde va cada cosa
_sale = np.random.RandomState(41)


def brotes(z, lista):
    """[(tallo, altura, talla, vuelta en grados)] -> (lugar, matriz)"""
    r = []
    for i, t, talla, g in lista:
        q, d = z.en(i, t)
        al = C.M.unidad(np.cross(d, (0, 0, 1.0)) + 1e-6)
        lado_ = C.eje(d, g) @ al
        r.append((q, marco(lado_ * .85 + d * .55 + np.array((0, 0, .18)), np.array((0, 0, 1.0)) + .4 * lado_, talla)))
    return r


def puntas(z, lista):
    r = []
    for i, talla, abre in lista:
        q, d = z.en(i, .985)
        r.append((q, marco(d + np.array((0, 0, abre)), (0.1, .2, 1.0), talla)))
    return r


def con_zarza(z, huesos_):
    """Los huesos de cada punto: huesos_(tallo) -> [(altura, hueso)], de la raíz a la punta."""
    def f(P):
        cual, t = z.donde(P)
        ns = sorted({h for i in range(len(z.ejes)) for _, h in huesos_(i)})
        W = np.zeros((len(P), len(ns)))
        for i in np.unique(cual):
            m, lista = cual == i, huesos_(i)
            a_ = np.array([x for x, _ in lista])
            for k, (_, h) in enumerate(lista):
                W[m, ns.index(h)] += np.interp(t[m], a_, np.eye(len(a_))[k])
        return ns, W
    return f


# ---------------------------------------------------------------- los huesos
j = lambda n: tuple(A[n])
HUESOS = {"escudo": ((0, 0, .15), None), "dios": ((0, -.02, .35), "escudo"), "lomo": (j("spine_02"), "dios"), "pecho": (j("spine_03"), "lomo"), "panza": (tuple(PANZA), "lomo"),
          "cuello": (j("neck_01"), "pecho"), "cabeza": (j("head"), "cuello"), "barba": ((0, -.27, 1.08), "cabeza"), "barba_2": ((0, -.32, .95), "barba"),
          "capa_1": ((0, .10, .93), "pecho"), "capa_2": ((0, .30, .72), "capa_1")}
for l, n in MP.items():
    x = 1 if l == "l" else -1
    HUESOS |= {f"brazo_{n}": (j(f"upperarm_{l}"), "pecho"), f"antebrazo_{n}": (j(f"lowerarm_{l}"), f"brazo_{n}"), f"mano_{n}": (j(f"hand_{l}"), f"antebrazo_{n}")}
    for h_, de_, p_ in ((f"brote_{n}", f"mano_{n}", (0, 0, .10)), (f"brote_{n}2", f"brote_{n}", (.070, -.100, .32)), (f"raiz_{n}", f"mano_{n}", (0, 0, -.10)), (f"raiz_{n}2", f"raiz_{n}", (.080, .075, -.31))):
        HUESOS |= {h_: (tuple((PUNO["l"] + p_) * (x, 1, 1)), de_)}
ALTOS = {i: (.22, .60) for i in range(5)}
for i in range(5):
    HUESOS |= {f"zarza_{i}a": (tuple(cerco.en(i, ALTOS[i][0])[0]), "escudo"), f"zarza_{i}b": (tuple(cerco.en(i, ALTOS[i][1])[0]), f"zarza_{i}a")}
for i in range(5, 8):
    HUESOS |= {f"zarza_{i}a": (tuple(cerco.en(i, .15)[0]), "escudo")}


def huesos_cerco(i):
    if i in MADRE:
        return [(0, f"zarza_{MADRE[i][0]}a"), (1, f"zarza_{MADRE[i][0]}b")]
    if i > 4:
        return [(0, "escudo"), (.12, "escudo"), (.45, f"zarza_{i}a")]
    a_, b2 = ALTOS[i]
    return [(0, "escudo"), (a_ - .08, "escudo"), (a_ + .10, f"zarza_{i}a"), (b2 - .08, f"zarza_{i}a"), (b2 + .14, f"zarza_{i}b")]


def huesos_mano(n):
    def f(i):
        if i in (0, 2):
            return [(0, f"mano_{n}"), (.10, f"mano_{n}"), (.32, f"brote_{n}"), (.45, f"brote_{n}"), (.70, f"brote_{n}2")] if i == 0 else [(0, f"brote_{n}"), (1, f"brote_{n}2")]
        return [(0, f"mano_{n}"), (.10, f"mano_{n}"), (.32, f"raiz_{n}"), (.45, f"raiz_{n}"), (.70, f"raiz_{n}2")] if i == 1 else [(0, f"raiz_{n}"), (1, f"raiz_{n}2")]
    return f


en_cerco, en_mano = con_zarza(cerco, huesos_cerco), {n: con_zarza(manos, huesos_mano(n)) for n in "di"}
en_mano_d = lambda P: en_mano["d"](P * (-1, 1, 1))


def pega(z, f, q):
    """Una pieza chica entera con los huesos del lugar de donde sale, así no se estira."""
    ns, W = f(np.asarray(q, float)[None])
    return lambda P: (ns, np.repeat(W, len(P), 0))


HOJAS_MANO = brotes(manos, [(0, .22, .115, 20), (0, .36, .125, 200), (0, .50, .130, 330), (0, .64, .115, 150), (1, .26, .115, 200), (1, .42, .125, 20), (1, .58, .115, 170), (2, .34, .110, 60), (2, .62, .115, 240), (3, .50, .100, 90)])
HOJAS_CERCO = brotes(cerco, [(0, .30, .19, 40), (0, .42, .20, 210), (0, .55, .19, 330), (0, .68, .17, 160), (1, .32, .19, 140), (1, .47, .19, 320), (1, .62, .17, 60), (2, .30, .20, 0), (2, .45, .20, 180), (2, .58, .18, 60), (2, .72, .16, 250),
                             (3, .30, .17, 150), (3, .44, .18, 330), (3, .58, .17, 200), (3, .72, .15, 20), (4, .32, .17, 30), (4, .50, .17, 210), (4, .66, .15, 100), (8, .45, .15, 60), (8, .75, .13, 220), (9, .55, .14, 100), (10, .55, .13, 20)])
ROSAS_MANO, ROSAS_CERCO = puntas(manos, [(0, .105, .4), (2, .120, .6)]), puntas(cerco, [(0, .19, .5), (2, .20, .5), (4, .15, .7), (9, .15, .5)])
VERDES_MANO, VERDES_CERCO = puntas(manos, [(1, .105, -.3), (3, .085, -.4)]), puntas(cerco, [(1, .18, .5), (3, .16, .6), (8, .15, .5), (10, .13, .5)])


def en_todos(en_la_mano, en_el_cerco):
    """Las copias de una pieza: en los dos puños y en el cerco."""
    return [((pega(manos, en_mano["i"], q), pega(manos, en_mano["d"], q)), g, q) for q, g in en_la_mano] + [(pega(cerco, en_cerco, q), g, q) for q, g in en_el_cerco]


def con_la_barba(P):
    k = paso_suave(1.10, .97, P[:, 2]) * paso_suave(-.14, -.20, P[:, 1])
    q = paso_suave(1.00, .85, P[:, 2]) * k
    return ["cabeza", "barba", "barba_2"], np.stack([1 - k, k - q, q], 1)


def con_la_cabeza(P):                                 # la capucha: arriba con la cabeza, y en la nuca con lo que tenga abajo
    ns, W = con_el_cuerpo(P)
    k = paso_suave(1.10, 1.20, P[:, 2])[:, None]
    return ns, W * (1 - k) + k * np.eye(len(ns))[ns.index("cabeza")]


def con_la_capa(P):                                   # atrás cuelga sola, y llega tarde
    ns, W = con_el_cuerpo(P)
    atras = paso_suave(.02, .16, P[:, 1]) * paso_suave(.34, .12, np.abs(P[:, 0]) - .10 * paso_suave(.9, .6, P[:, 2]))
    a_ = atras * paso_suave(.96, .82, P[:, 2])
    b2 = a_ * paso_suave(.78, .58, P[:, 2])
    return ns + ["capa_1", "capa_2"], np.concatenate([W * (1 - a_)[:, None], (a_ - b2)[:, None], b2[:, None]], 1)


# ---------------------------------------------------------------- las partes. La de lejos no lleva pelo ni tiras: es la de la sombra y la de los tapados
_e1, _e2 = cara(True, 150, 90), cara(False, 90, 60)


def parte(*a, lejos=None, hoja_=False, clase=Parte, **k):
    p = clase(*a, **k)
    if lejos:
        p.lejos = lejos
    p.es_hoja = hoja_
    return p


P_BARBA = Parte("barba", b_, con_la_barba, barba_, tris=1900, nitido=1.1, cortes=10, minimo=110)
P_GORRO = parte("gorro", gorro, con_la_cabeza, gorro_, tris=460, nitido=1.25, cortes=4, minimo=70, clase=Peluda, pelo=largo_gorro, peina=peina_gorro, capas=(8, 2, 0))
P_CAPA = parte("capa", capa, con_la_capa, capa_, tris=700, nitido=1.0, cortes=4, minimo=90, clase=Peluda, pelo=largo_capa, peina=ABAJO, capas=(7, 2, 0))
P_TAPA = parte("taparrabo", taparrabo, "dios", taparrabo_, tris=430, cortes=5, nitido=.9, minimo=60, clase=Peluda, pelo=.015, peina=ABAJO, capas=(5, 1, 0))
P_ESCUDO = parte("escudo", _e1, "escudo", escudo, baja=cara(True, 30, 10), cortes=1, nitido=.95, trozo=lambda P: 1 * (P[:, 1] > 0) + 2 * (P[:, 0] > 0), minimo=90, clase=Peluda, pelo=largo_vaca,
                 peina=lambda P, N: np.stack([.6 * np.sign(P[:, 0]) + .3 * np.sin(P[:, 1] * 5), np.where(P[:, 1] > .2, 1.0, -1.0), 0 * P[:, 0]], 1), capas=(6, 1, 0), cae=1.3)
P_ESCUDO.grano = .50                                  # el pelo de la vaca, más grueso que el del leopardo: el escudo es grande
P_PALO = Parte("palo", pa, "escudo", palo, tris=260, cortes=3, nitido=.9, minimo=24, copias=[("escudo", euler(z=180), (0, 0, 0))])
PARTES = [
    Parte("cuerpo", cuerpo_, con_el_cuerpo, piel, tris=2600, cortes=8, nitido=.9, minimo=360),
    Parte("cabeza", cabeza_, con_el_cuerpo, piel, tris=2450, nitido=1.9, cortes=4, minimo=110, cuida=lambda P: .8 * (P[:, 1] < -.2)),
    Parte("ojo", C.bola(*c.ojos["l"], n=20), "cabeza", ojo, tris=130, espejo="cabeza", nitido=2.2, cortes=2, minimo=8, niveles=2),
    P_BARBA, P_GORRO, P_CAPA, P_TAPA,
    parte("ribete", ribete, con_la_capa, cuentas_ribete, baja=ribete_baja[:2], trozo=trozo_borde, nitido=1.3, minimo=130, base=.8, dato=ribete_dato, lejos=.012),
    parte("collares", collares, con_el_cuerpo, cuentas_collar, baja=collares_baja, trozo=lambda P: collares_trozo, nitido=1.25, minimo=130, niveles=2, base=.8, dato=collares_dato, lejos=.007),
    Parte("cinto", ci, "dios", cinto_, tris=340, cortes=3, nitido=.6, minimo=30),
    Parte("munequera", muneq, "antebrazo_i", cuero, tris=230, espejo="antebrazo_d", nitido=.8, minimo=14),
    P_ESCUDO,
    Parte("reves", _e2, "escudo", escudo_abajo, baja=cara(False, 20, 8), cortes=1, trozo=lambda P: 1 * (P[:, 1] > 0), nitido=.45, minimo=44),
    parte("canto", canto_, "escudo", cuerito, baja=canto_baja[:2], trozo=lambda P: canto_trozo, nitido=.75, minimo=120, base=.7, dato=canto_dato, lejos=.014),
    P_PALO,
    parte("cerco", cerco.HV, en_cerco, zarza, baja=cerco.baja, trozo=lambda P: cerco.trozo, nitido=.75, minimo=230, dato=cerco.dato, lejos=.016),
    parte("manos", manos.HV, en_mano["i"], zarza, baja=manos.baja, trozo=lambda P: manos.trozo, nitido=.75, minimo=70, espejo=en_mano_d, dato=manos.dato, lejos=.010),
    parte("hoja", _ho, "mano_i", verde, baja=_hb, trozo=lambda P: 0 * P[:, 0], nitido=.16, minimo=4, dato=_ho_uv, hoja_=True),
    parte("rosa", _ca, "mano_i", petalo((.10, .13, .055), (.52, .10, .28), (.92, .46, .66), (1.0, .62, .82)), baja=_cb, trozo=lambda P: 1 * (P[:, 0] > 0), nitido=.13, minimo=12, dato=_ca_uv, lejos=.05, hoja_=True),
    parte("celeste", _ca, "mano_i", petalo((.08, .14, .06), (.12, .40, .36), (.42, .74, .62), (.62, 1.0, .85)), baja=_cb, trozo=lambda P: 1 * (P[:, 0] > 0), nitido=.13, minimo=12, dato=_ca_uv, lejos=.05, hoja_=True),
]
COLGADAS = {"hoja": (HOJAS_MANO, HOJAS_CERCO), "rosa": (ROSAS_MANO, ROSAS_CERCO), "celeste": (VERDES_MANO, VERDES_CERCO)}
for p_ in PARTES:                                     # estas tres son una sola pieza, copiada en cada lugar; la primera copia ocupa el del original
    if p_.nombre in COLGADAS:
        p_.lugares = en_todos(*COLGADAS[p_.nombre])


# ---------------------------------------------------------------- los flecos y los mechones sueltos
def flecos(m, n, largo, ancho, cae, salvo=None, sem=3, adentro=.0, cuantas=1):
    """Mechones que cuelgan de las orillas más largas de esa pieza."""
    r = np.random.RandomState(sem)
    vueltas = [alisa(m[0][q], 400, 2) for q in C.orillas(m)[:cuantas]]
    medidas = [np.linalg.norm(np.roll(q, -1, 0) - q, axis=1).sum() for q in vueltas]
    o = [alisa(q, max(int(n * l_ / sum(medidas)), 8), 0) for q, l_ in zip(vueltas, medidas)]
    d = np.concatenate([C.M.unidad(np.roll(q, -1, 0) - np.roll(q, 1, 0)) for q in o])
    o = np.concatenate(o)
    n = len(o)
    ms = []
    for i in range(n):
        if salvo is not None and salvo(o[i]):
            continue
        va = C.M.unidad(cae(o[i]) + r.normal(size=3) * .22)
        l_ = largo * r.uniform(.65, 1.25)
        s_ = np.linspace(0, 1, 4)[:, None]
        p = o[i] - va * adentro + va * l_ * s_ + np.array((0, 0, -.35 * l_)) * s_ ** 2
        ms.append((p, d[i], ancho * r.uniform(.8, 1.25), r.uniform(.35, .65)))
    return ms


afuera = lambda c0, k: lambda p: C.M.unidad(np.array(((p[0] - c0[0]) * k, (p[1] - c0[1]) * k, -.55)))
_r = np.random.RandomState(17)


def mechon_barba():
    """Primero los enrulados (la barba, en hileras de abajo para arriba, como tejas), y después los lacios (bigote y cejas). Devuelve los mechones y cuántos son enrulados."""
    ms = []
    b2 = C.BVHTree.FromPolygons(P_BARBA.HV.tolist(), P_BARBA.HT.tolist())

    def desde(g, z, y0=-.17):
        va = np.array((math.sin(g), -math.cos(g), 0))
        q = b2.ray_cast((np.array((0, y0, z)) + va * .5).tolist(), (-va).tolist())[0]
        return (None if q is None else np.array(q)), va

    def rulo_(p0, va, largo_, ancho, tono, sale):
        t_ = np.linspace(0, 1, 6)[:, None]
        lado = C.M.unidad(np.cross((0, 0, 1.0), va))
        curva = _r.uniform(-1, 1)
        ms.append((p0 + va * (.002 + .020 * np.sin(2.4 * t_) * sale) + np.array((0, 0, -largo_)) * t_ + lado * largo_ * (.16 * curva * np.sin(2.6 * t_) + .06 * _r.normal() * t_), lado + va * .30 * _r.normal(), ancho * _r.uniform(.85, 1.2), tono))

    for h, z in enumerate(np.linspace(.905, 1.125, 11)):
        k_ = h / 10
        cuantos = int(8 + 9 * k_)
        for k in range(cuantos):
            g = ((k + .5 + .5 * (h % 2) + _r.uniform(-.3, .3)) / cuantos * 2 - 1) * (1.0 + .45 * k_)
            q, va = desde(g, z + _r.uniform(-.008, .008))
            if q is not None:
                rulo_(q, va, .090 + .034 * _r.uniform(), .054, .50 + .26 * _r.uniform(-1, 1), 1)
    for k in range(16):                               # la mosca: del labio de abajo al mentón
        q, va = desde(.62 * _r.uniform(-1, 1), 1.156 - .032 * k / 15)
        if q is not None:
            rulo_(q, va, .062 + .020 * _r.uniform(), .040, .58 + .22 * _r.uniform(-1, 1), .5)
    for x in (-1, 1):                                 # las patillas, hasta la capucha
        for k in range(20):
            u = (k + .5) / 20
            g = x * (1.62 - .62 * _r.uniform() * u)
            q, va = desde(g, 1.215 - .115 * u, -.14)
            if q is not None:
                rulo_(q, va, .060 + .020 * _r.uniform(), .038, .42 + .22 * _r.uniform(-1, 1), .6)
    rulos = len(ms)
    for x in (-1, 1):                                 # el bigote, que cae para los costados
        for k in range(22):
            u = k / 21
            p0 = np.array(((.002 + .042 * u) * x, -.335 + .017 * u, 1.187 - .010 * u + .006 * _r.uniform(-1, 1)))
            t_ = np.linspace(0, 1, 6)[:, None]
            va = np.array(((.024 + .046 * u) * x, -.004 + .030 * u, -.074 - .020 * _r.uniform())) + _r.normal(size=3) * .005
            ms.append((p0 + va * t_ + np.array(((.004 + .010 * u) * x, -.014, .022)) * np.sin(np.pi * t_), (.3 * x, .1, 1.0), .028, .66 + .24 * _r.uniform(-1, 1)))
    for x in (-1, 1):                                 # las cejas: pelos acostados sobre el hueso, peinados para afuera, y alguno que se escapa
        for k in range(64):
            u = k / 63
            p0 = np.array(((.010 + .074 * u) * x, -.2925 + .036 * u ** 2, 1.283 + .010 * math.sin(3 * u) + .0065 * _r.uniform(-1, 1)))
            va = C.M.unidad(np.array((1.0 * x, -.18 + .55 * u, .42 - .75 * u + .30 * _r.normal()))) * (.021 + .013 * u) * _r.uniform(.75, 1.25)
            t_ = np.linspace(0, 1, 3)[:, None]
            ms.append((p0 + va * t_ + np.array((0, -.004, -.004)) * t_ ** 2, (-.1 * x, -.45, 1.0), .0042, .52 + .24 * _r.uniform(-1, 1)))
    return ms, rulos


def cola(y0, z0):                                     # la cola de leopardo de la punta del palo
    ms = []
    for i in range(34):
        g, s0 = 2.4 * i, i / 34
        ab = np.array((math.cos(g), 0, math.sin(g)))
        p0 = np.array((0, y0 + .15 * s0, z0 + .058 * s0)) + ab * .036 * math.sin(math.pi * (.25 + .7 * s0))
        s_ = np.linspace(0, 1, 4)[:, None]
        ms.append((p0 + (ab * .034 + np.array((0, .105, .030))) * s_ + ab * -.018 * s_ ** 2, np.cross(ab, (0, 1, .3)), .044, _r.uniform(.35, .65)))
    return ms


_barba, _rulos = mechon_barba()
TIRAS = [
    Tiras("barba", _barba, con_la_barba, P_BARBA, cada=3, centro=(0, -.17, 1.12), rulos=_rulos),
    Tiras("gorro", flecos(gorro, 74, .030, .036, lambda p: np.array((p[0] * 2.2, -.75 if p[1] < -.1 else .1, -1.0)), sem=21, adentro=.012), con_la_cabeza, P_GORRO, cada=3),
    Tiras("capa", flecos(capa, 100, .060, .050, afuera((0, -.06), 1.2), adentro=.012), con_la_capa, P_CAPA, cada=3),
    Tiras("taparrabo", flecos(taparrabo, 130, .050, .046, afuera((0, -.05), .8), salvo=lambda p: p[2] > .36, sem=9, adentro=.010, cuantas=3), "dios", P_TAPA, cada=3),
    Tiras("cola", cola(1.60, ZP + .080), "escudo", P_PALO, cada=2, copias=P_PALO.copias),
]

# ---------------------------------------------------------------- los movimientos
BR = {n: Brazo(A[f"upperarm_{l}"], A[f"lowerarm_{l}"], A[f"hand_{l}"]) for l, n in MP.items()}
ABIERTO = {n: BR[n].W for n in "di"}


def brazos(ds, di, manos_=((0, 0, 0), (0, 0, 0)), codo=(.15, .55, -.6)):
    """Adónde va cada muñeca, contado sobre el pecho en reposo."""
    r = {}
    for n, x, m, g in (("d", -1, ds, manos_[0]), ("i", 1, di, manos_[1])):
        r1, r2 = BR[n].a(BR[n].S, m, (codo[0] * x, codo[1], codo[2]))
        r |= {f"brazo_{n}": r1, f"antebrazo_{n}": r1.T @ r2, f"mano_{n}": g}
    return r


def plantas(f, fuerza=1.0, veces=1):
    """Todo lo que crece se mece como en el agua, cada tallo a destiempo, y la punta después que la base."""
    o = lambda k, a_: a_ * fuerza * (.75 * S(veces * f - k) + .25 * S(2 * veces * f - 1.7 * k))
    r = {}
    for n, k in (("i", 0.0), ("d", .37)):
        r |= {f"brote_{n}": (o(k, 6), o(k + .2, 5), o(k + .4, 9)), f"brote_{n}2": (o(k + .16, 8), o(k + .36, 7), o(k + .56, 14)),
              f"raiz_{n}": (o(k + .5, 7), o(k + .7, 5), o(k + .1, 8)), f"raiz_{n}2": (o(k + .66, 9), o(k + .86, 7), o(k + .26, 13))}
    for i in range(5):
        k = .23 * i + .07 * i * i
        r |= {f"zarza_{i}a": (o(k, 2.4), o(k + .22, 2.8), o(k + .1, 2.0)), f"zarza_{i}b": (o(k + .17, 5), o(k + .39, 5.5), o(k + .27, 7))}
    for i in range(5, 8):
        r |= {f"zarza_{i}a": (o(.3 * i, 7), o(.3 * i + .25, 7), 0)}
    return r


def quieto(f, t):
    """Ocho segundos: respira hondo dos veces, se le va el peso de una rodilla a la otra, y mira a un lado, al otro, y a la luz que le cae."""
    ai = .85 * S(2 * f) + .15 * S(4 * f + .1)
    tarde = lambda k: .85 * S(2 * f - k) + .15 * S(4 * f + .1 - 2 * k)
    m = lambda n, k: ABIERTO[n] + (0, .015 * S(f + k) + .012 * S(2 * f + k), .030 * S(f + k + .2) + .024 * S(2 * f - .12 + .3 * k))
    al_cielo = claves(f, (0, (0,)), (.55, (0,)), (.68, (1,)), (.80, (1,)), (.95, (0,)))[0]
    mira = claves(f, (0, (0,)), (.10, (13,)), (.24, (13,)), (.38, (-15,)), (.52, (-15,)), (.66, (0,)))[0]
    peso = S(f + .15)
    return plantas(f, 1.0, 2) | brazos(m("d", .1), m("i", .0), ((3 * tarde(.2), 0, 4 * S(f)), (3 * tarde(.25), 0, 4 * S(f + .3)))) | {
        "escudo": ((1.0 * S(f + .2) + .5 * S(2 * f), 1.5 * peso, .8 * S(f + .4)), (0, 0, .020 * S(2 * f + .1))), "dios": (0, -1.0 * peso, 0), "panza": ((0, 0, 0), (0, -.012 * ai, .003 * tarde(.1)), 1 + .036 * ai),
        "pecho": (-1.9 * ai - 3 * al_cielo, .8 * peso, 0), "lomo": (.7 * ai, 0, 1.4 * S(f + .3) + .08 * mira),
        "cabeza": (-17 + 1.4 * tarde(.10) - 11 * al_cielo, 1.6 * S(f - .1), .70 * mira), "cuello": (-3 * al_cielo, 0, .30 * mira),
        "barba": (13 + 2.2 * tarde(.18) + 9 * al_cielo, 0, 1.6 * S(2 * f - .3)), "barba_2": (5 + 3.0 * tarde(.30) + 4 * al_cielo, 0, 3.0 * S(2 * f - .42)), "capa_1": (-1.4 * tarde(.15), 0, .8 * S(f - .2)), "capa_2": (-2.4 * tarde(.28), 0, 1.6 * S(f - .32))}


def caminar(f, t):
    """Se echa adelante, y todo lo que cuelga se le va para atrás."""
    m = lambda n, k: ABIERTO[n] + (0, .07 + .014 * S(2 * f + k), .03 + .03 * S(2 * f + k))
    r = plantas(f, 1.0, 2)
    for i, (x, z) in enumerate(((-9, 4), (-9, -4), (-11, 0), (-5, 3), (-5, -3))):
        a_, b2 = r[f"zarza_{i}a"], r[f"zarza_{i}b"]
        r[f"zarza_{i}a"], r[f"zarza_{i}b"] = (a_[0] + x, a_[1], a_[2] + z), (b2[0] + 1.3 * x, b2[1], b2[2] + z)
    for i in range(5, 8):
        a_ = r[f"zarza_{i}a"]
        r[f"zarza_{i}a"] = (a_[0] + 24, a_[1], 0)
    return r | brazos(m("d", .15), m("i", .0)) | {
        "escudo": ((6 + 1.4 * S(f), 2.6 * S(f + .25), 0), (0, 0, .024 * S(2 * f))), "dios": (2, -1.2 * S(f + .15), 0), "panza": ((0, 0, 0), (0, 0, .011 * S(2 * f - .2)), 1 + .016 * S(2 * f - .2)), "pecho": (3 + 1.0 * S(2 * f), 0, 0),
        "cabeza": (-15 - 1.2 * S(2 * f), 0, 3 * S(f)), "barba": (18 + 4 * S(2 * f - .1), 0, 3 * S(f)), "barba_2": (9 + 6 * S(2 * f - .24), 0, 5 * S(f - .12)),
        "capa_1": (9 + 3 * S(2 * f - .15), 0, 2 * S(f - .1)), "capa_2": (11 + 7 * S(2 * f - .32), 0, 4 * S(f - .22))}


def claves(t, *ks):
    """Curva suave por (segundo, valores), que se detiene en cada una."""
    ks = [(a_, np.asarray(b2, float)) for a_, b2 in ks]
    if t <= ks[0][0]:
        return ks[0][1]
    for (a_, x), (b2, y) in zip(ks, ks[1:]):
        if t <= b2:
            q = (t - a_) / (b2 - a_)
            return x + (y - x) * q * q * (3 - 2 * q)
    return ks[-1][1]


def atacar(f, t):
    """Junta: los puños arriba y atrás, el pecho abierto a la luz. Y a los 0,50 s los vuelca adelante y abajo, como quien siembra; el cuerpo sigue de largo y vuelve."""
    p = {}
    for n, x in (("d", -1), ("i", 1)):
        p[n] = claves(t, (0, ABIERTO[n]), (.26, (.60 * x, -.08, 1.34)), (.34, (.58 * x, -.04, 1.38)), (.49, (.36 * x, -.60, .76)), (.60, (.33 * x, -.60, .70)), (.80, ABIERTO[n]))
    g_ = lambda s_: claves(s_, (0, (0, -17)), (.28, (-13, -22)), (.35, (-14, -24)), (.50, (24, -26)), (.60, (26, -25)), (.80, (0, -17)))
    incl, cab = g_(t)
    tarde = [incl - g_(max(t - k, 0))[0] for k in (.05, .10, .16)]                             # lo que cuelga llega después
    luz = float(claves(t, (.04, (0,)), (.40, (.85,)), (.50, (1,)), (.62, (.7,)), (.80, (0,)))[0])
    r = plantas(f, 1.0, 1)
    abre = float(claves(t, (0, (0,)), (.34, (1,)), (.52, (-1.1,)), (.80, (0,)))[0])
    for n, x in (("i", 1), ("d", -1)):
        for h_, k in ((f"brote_{n}", 1), (f"brote_{n}2", 2), (f"raiz_{n}", -1), (f"raiz_{n}2", -1.6)):
            r[h_] = (r[h_][0] + 13 * abre * k, r[h_][1], r[h_][2] + 9 * abre * x)
    for i in range(5):
        for h_, k in ((f"zarza_{i}a", 5), (f"zarza_{i}b", 9)):
            r[h_] = (r[h_][0] + k * abre, r[h_][1], r[h_][2])
    return r | brazos(p["d"], p["i"]) | {
        "aaa_luz": ((0, 0, 0), (luz, 0, 0)), "escudo": ((-.30 * incl, 0, 0), (0, 0, .03 * abre)), "lomo": (incl * .45, 0, 0), "pecho": (incl * .55, 0, 0), "cabeza": (cab, 0, 0), "panza": ((0, 0, 0), (0, 0, -.0006 * tarde[0]), 1 + .07 * max(0, -incl / 14)),
        "barba": (13 - incl * .35 - .35 * tarde[1], 0, 0), "barba_2": (5 - .45 * tarde[2], 0, 0), "capa_1": (-.25 * tarde[1], 0, 0), "capa_2": (-.40 * tarde[2], 0, 0)}


def morir(f, t):
    """Abre los brazos a la luz, ella lo llena, y se deshace en hojas de abajo para arriba. Al final no queda nada: la bolita y las semillas las pone el juego."""
    k = float(claves(t, (0, (0,)), (.20, (1,)))[0])
    va = float(claves(t, (.12, (0,)), (.70, (1,)))[0])
    s = float(claves(t, (.30, (1,)), (.72, (.40,)), (.80, (.002,)))[0])
    m = lambda n, x: ABIERTO[n] + np.array((-.05 * x, .10, .34)) * k
    return plantas(f, 1.6, 1) | brazos(m("d", -1), m("i", 1)) | {"aaa_luz": ((0, 0, 0), (k, va, .75 * k)), "escudo": ((-5 * k, 0, 22 * va), (0, 0, .85 * (1 - s)), (s, s, s)), "cabeza": (-17 - 18 * k, 0, 0), "pecho": (-9 * k, 0, 0), "barba": (13 + 12 * k, 0, 0), "barba_2": (5, 0, 0),
                                                                 "capa_1": (6 * k, 0, 0), "capa_2": (8 * k, 0, 0)}


if __name__ == "__main__":
    T.sacar("unkulunkulu", PARTES, TIRAS, HUESOS, {"quieto-loop": (8, quieto), "caminar-loop": (2, caminar), "atacar_1": (.8, atacar), "morir": (1.1, morir)}, paso=3.0,
            material={"brillo": "Vector3(1.6, 1.6, 1.6)", "se_va": "Color(0.82, 1, 0.62, 1)"})
