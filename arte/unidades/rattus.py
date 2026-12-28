"""Rattus (LYW): un hombre rata, gris, encorvado, que corre casi en cuatro patas con una espada en cada mano. Chaleco y capa negros en jirones, faja de cuero rojizo,
bombacha oscura que tira a violeta y cola pelada. Mandan la lámina de la enciclopedia y el dibujo del mapa: el lomo echado, el hocico para adelante y los ojos naranjas.
Lo corre construir.sh. 7k-moderno. GPL-3.0-or-later."""
import math
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bichos as B
from fluido import acto, tiembla
from bichos import Masa, Mano, Parte, Pose, capsula, celdas, color, curva, elipsoide, giro, mezcla, pasa, ruido, suave, tubo, unidad, v3

J = dict(_escala=.92, cadera=v3(0, .050, .478), cintura=v3(0, .046, .538), pecho=v3(0, .026, .606), cuello=v3(0, -.040, .772), cabeza=v3(0, -.092, .828), coronilla=v3(0, -.110, .930),
         mandibula=v3(0, -.112, .842), clavicula=v3(-.018, -.012, .748), hombro=v3(-.126, -.002, .742), codo=v3(-.206, .052, .606), muneca=v3(-.232, -.058, .506), nudillo=v3(-.240, -.094, .464),
         ingle=v3(-.064, .050, .468), rodilla=v3(-.100, -.062, .322), tobillo=v3(-.098, .078, .172), bola=v3(-.104, -.012, .020), punta=v3(-.108, -.095, .012))
HUESOS = B.articulaciones(J)
MD, MI = Mano(J, "d", (1, 0, 0)), Mano(J, "i", (1, 0, 0))
HUESOS |= {"arma_d": (MD.puno, "mano_d"), "arma_i": (MI.puno, "mano_i"), "capa": (v3(0, .070, .745), "pecho"), "capa_baja": (v3(0, .125, .590), "capa")}
COLA = [v3(0, .110, .492), v3(0, .185, .445), v3(0, .260, .385), v3(0, .335, .320), v3(0, .405, .265), v3(0, .475, .235), v3(0, .545, .235), v3(0, .610, .262)]
for _i, _p in enumerate(COLA[:-1]):
    HUESOS[f"cola{_i}"] = (_p, f"cola{_i - 1}" if _i else "cadera")
F = "stomach-tone-incr torso-muscle-pectoral-incr torso-muscle-dorsi-incr".split()
FICHA = dict(nombre="rattus", origen=dict(caucasian=.6, african=.4), edad=.55, musculo=1.0, peso=.42, alto=.6, proporciones=.8,
             rasgos={**{k: .7 for k in F}, **{f"{l}-{r}": .9 for l in "lr" for r in ("upperarm-muscle-incr", "upperarm-shoulder-muscle-incr", "lowerarm-muscle-incr", "lowerleg-muscle-incr")}})
CAB = giro(x=12)


def cab(x, y, z):
    """Un punto de la cabeza: x a su izquierda, y para adelante, z para arriba, desde donde se une al cuello."""
    return J["cabeza"] + CAB @ v3(x, -y, z)


def lado(q, sg):
    return np.asarray(q, float) * [-sg, 1, 1]            # las articulaciones de J son las de la derecha, con x negativa


def en_chaleco(P):
    """Cuánto de cada punto lo tapa el chaleco: el tronco, de la faja a los hombros, con las sisas y el escote mordidos."""
    x, y, z = np.moveaxis(P, -1, 0)
    n = np.sin(x * 95 + 1.3) * .006 + np.sin(x * 210 + y * 160) * .004
    arriba = .752 + .010 * (y > 0) - .055 * np.exp(-(x / .034) ** 2) * (y < .0) + n
    k = suave(.520, .530, z) * suave(arriba + .003, arriba - .003, z)
    return k * suave(.108 + n * .6, .101 + n * .6, np.abs(x) + np.maximum(z - .69, 0) * .10)


def esculpir():
    m = Masa((-.38, -.30, -.008), (.38, .66, 1.0), .0030)
    m.malla(*B.humano(FICHA, J, dict(cuello=1.12, muslo=.95, pierna=1.0, brazo=1.05, antebrazo=1.10, cadera=.88, columna=.92, pecho=1.02), sin=("cabeza", "mano", "pie")))
    az = np.random.default_rng(11)
    for l in "di":
        sg = -1 if l == "d" else 1
        B.mano(m, MD if l == "d" else MI, (62, 74, 42), una=.017, dedos=.064, gordo=.0088, pulgar=(35, 42), abre=5, mat="pellejo")
        B.pata_con_garras(m, J, l, (.066, .080, .076, .058), .0118, .024, abre=19, mat="pellejo", talon=.019, alto=.017, k=.013)
        m.mas(tubo([lado(J["tobillo"], sg) + [0, -.012, .030], lado(J["tobillo"], sg) + [0, .012, .004], lado(J["tobillo"], sg) + [0, .002, -.040]], [.020, .0195, .015], 8), f"pie_{l}", "piel", .016)      # el corvejón
        for i in range(5):                                      # pelo que se despega en el codo y en el corvejón
            for (a, h, d) in ((lado(J["codo"], sg) + [sg * az.uniform(-.010, .012), .006, az.uniform(-.045, .012)], f"antebrazo_{l}", v3(sg * .1, .75, -.55)),
                              (lado(J["tobillo"], sg) + [sg * az.uniform(-.010, .010), .008, az.uniform(-.040, .025)], f"pie_{l}", v3(0, .8, -.5))):
                e = unidad(d + az.uniform(-.2, .2, 3))
                m.mas(tubo([a, a + e * .018, a + e * .038 + [0, 0, -.006]], [.0090, .0060, .0008], 5), h, "piel", .006)
    # el cuello grueso, que sube desde la joroba
    m.mas(tubo([J["pecho"] + [0, .026, .115], J["cuello"] + [0, .022, .004], cab(0, -.030, .030), cab(0, .000, .040)], [.066, .058, .047, .040], 14), "cuello", "piel", .030)
    m.mas(elipsoide(v3(0, .040, .735), (.090, .045, .052)), "pecho", "piel", .04)
    for i in range(34):                                         # la melena del cuello y del lomo
        t = az.uniform(0, 1)
        g = az.uniform(-1.5, 1.5)
        c = J["cuello"] * (1 - t) + cab(0, -.025, .035) * t + [0, .024 * (1 - t), 0]
        r = .053 - .010 * t
        n = v3(math.sin(g), math.cos(g) * .75, math.cos(g) * .65)
        a, d = c + n * r, unidad(v3(math.sin(g) * .25, .72, -.62) + az.uniform(-.18, .18, 3))
        m.mas(tubo([a - d * .010, a + d * .016 + n * .003, a + d * az.uniform(.030, .046) + n * .001], [.0105, .0078, .0008], 5), "cuello", "piel", .006)
    # ---------------- la cabeza de rata
    H, MA = "cabeza", "mandibula"
    m.mas(elipsoide(cab(0, .006, .046), (.046, .060, .045)), H, "piel", .02)
    m.mas(tubo([cab(0, .026, .044), cab(0, .070, .036), cab(0, .112, .021), cab(0, .146, .009), cab(0, .158, .005)], [.042, .0345, .0265, .0180, .0125], 16, (v3(1, 0, 0), .96)), H, "piel", .016)
    m.mas(elipsoide(cab(0, .163, .013), (.0115, .0095, .0085)), H, "hocico", .003)
    for sg in (-1, 1):
        m.mas(elipsoide(cab(sg * .034, .012, .022), (.022, .036, .030)), H, "piel", .016)                     # el músculo de la quijada
        m.mas(tubo([cab(sg * .011, .152, .002), cab(sg * .0185, .128, .003), cab(sg * .024, .096, .008)], [.0085, .0110, .0075], 9), H, "piel", .008)      # el belfo
        m.mas(tubo([cab(sg * .007, .092, .051), cab(sg * .023, .074, .066), cab(sg * .042, .046, .075), cab(sg * .049, .014, .062)], [.0075, .0110, .0100, .006], 14), H, "piel", .008)      # el ceño
        m.mas(tubo([cab(sg * .020, .082, .036), cab(sg * .037, .058, .034), cab(sg * .047, .028, .040)], [.0055, .0080, .0065], 10), H, "piel", .008)
        m.menos(elipsoide(cab(sg * .0330, .066, .0525), (.0120, .0165, .0090), CAB @ giro(z=sg * 38, y=sg * 14)), .004, "hueco")
        m.menos(elipsoide(cab(sg * .0070, .170, .013), (.0032, .0060, .0040)), .002, "hueco")
        m.menos(tubo([cab(sg * .004, .160, -.004), cab(sg * .017, .140, -.008), cab(sg * .027, .100, -.006), cab(sg * .034, .068, .002)], [.0030, .0034, .0032, .0022], 14), .003, "hueco")     # la boca
        for i, (y, x) in enumerate(((.108, .022), (.120, .0200), (.132, .0165))):                              # las arrugas del hocico
            m.menos(tubo([cab(sg * (x - .008), y, .034 - i * .006), cab(sg * (x + .004), y - .006, .024 - i * .005)], [.0016, .0024], 4), .004)
        # la oreja: una pantalla redonda y fina, ahuecada
        O = CAB @ giro(x=-14, y=sg * 24, z=sg * 26)
        c = cab(sg * .049, -.016, .094)
        m.mas(elipsoide(c, (.0275, .0090, .0330), O), H, "oreja", .006)
        m.menos(elipsoide(c + O @ v3(0, -.0100, .002), (.0215, .0098, .0268), O), .003)
        m.mas(tubo([cab(sg * .032, -.010, .068), c + O @ v3(0, .002, -.024)], [.014, .010], 4), H, "piel", .010)
        if sg < 0:
            m.menos(elipsoide(c + O @ v3(-.024, 0, .016), (.010, .020, .007), O @ giro(y=30)), .002)            # mordida en alguna pelea
        for i in range(6):                                       # el pelo de la quijada
            a = cab(sg * (.046 + az.uniform(-.004, .004)), -.004 + i * .009 - .02, .002 + az.uniform(-.012, .022))
            e = unidad(CAB @ v3(sg * .35, .75, -.55) + az.uniform(-.15, .15, 3))
            m.mas(tubo([a, a + e * .016, a + e * .034], [.0100, .0065, .0008], 5), H, "piel", .007)
    m.mas(tubo([cab(0, .010, -.004), cab(0, .060, -.010), cab(0, .105, -.0145), cab(0, .136, -.0140)], [.026, .0205, .0145, .0085], 14, (v3(0, 0, 1), .80)), MA, "piel", .004)
    for sg in (-1, 1):                                           # los incisivos, largos y amarillos
        m.mas(tubo([cab(sg * .0046, .153, .000), cab(sg * .0048, .157, -.010), cab(sg * .0044, .152, -.021)], [.0048, .0044, .0026], 6), H, "diente", .001)
        m.mas(tubo([cab(sg * .0036, .136, -.010), cab(sg * .0036, .145, -.004), cab(sg * .0034, .146, .004)], [.0040, .0034, .0018], 5), MA, "diente", .001)
        m.mas(tubo([cab(sg * .0135, .142, -.002), cab(sg * .0140, .144, -.012)], [.0036, .0006], 4), H, "diente", .001)
    # ---------------- la cola, pelada y anillada
    r = [.0230, .0205, .0180, .0155, .0128, .0100, .0072, .0030]
    for i in range(7):
        q, rr = curva(COLA, 28)[i * 4:i * 4 + 5], curva(r, 28)[i * 4:i * 4 + 5, 0]
        m.mas(tubo(list(q), list(rr), 4), f"cola{i}", "cola", .003)
    m.mas(tubo([v3(0, .070, .505), COLA[0], COLA[1]], [.040, .032, .021], 8), "cadera", "piel", .020)
    # ---------------- la ropa: chaleco, faja y bombacha
    m.relieve(lambda P: en_chaleco(P) * (.0065 + .0035 * np.sin(P[..., 2] * 150 + np.sin(P[..., 0] * 60) * 2.2) * suave(.05, .0, P[..., 1] * 0 + np.abs(P[..., 2] - .60))), (-.17, -.14, .50), (.17, .20, .80))
    ce = v3(0, .046, .538)
    for k, (z, g, a) in enumerate(((.552, .0115, .0), (.534, .0125, .5), (.516, .0115, 1.1))):
        an = [ce * [0, 1, 0] + v3(math.sin(t) * .091, -math.cos(t) * .074, z + .005 * math.sin(t * 2 + a)) for t in np.linspace(0, 2 * math.pi, 17)]
        m.mas(tubo(an, [g] * 17, 40, (v3(0, 0, 1), 1.25)), "cadera", "faja", .004)
    for sg, x, z1 in ((1, .012, .452), (1, .034, .468)):                                      # las puntas de la faja, que cuelgan adelante
        m.mas(tubo([v3(sg * x * .8, -.032, .530), v3(sg * x, -.048, .500), v3(sg * (x + .004), -.052, z1)], [.0120, .0110, .0040], 10, (v3(0, 1, 0), .5)), "cadera", "faja", .003)
    m.mas(elipsoide(v3(0, .048, .490), (.086, .070, .050)), "cadera", "bombacha", .016)
    for l, sg in (("d", -1), ("i", 1)):
        i, k, t = (lado(J[x], sg) for x in ("ingle", "rodilla", "tobillo"))
        fin = k * .45 + t * .55
        m.mas(tubo([i + [sg * .002, 0, .010], i * .55 + k * .45 + [sg * .006, .010, 0], k + [sg * .004, -.004, .012]], [.068, .067, .055], 14), f"muslo_{l}", "bombacha", .022)
        m.mas(tubo([k + [sg * .004, -.002, .004], k * .7 + t * .3 + [sg * .004, .004, -.006], fin], [.054, .052, .043], 12), f"pierna_{l}", "bombacha", .022)
        e = unidad(t - k)
        a = unidad(np.cross(e, v3(1, 0, 0)))
        b = np.cross(e, a)
        for j in range(9):                                       # el ruedo, en jirones
            g = 2 * math.pi * (j + az.uniform(-.2, .2)) / 9
            n = a * math.cos(g) + b * math.sin(g)
            p = fin + n * .041
            m.mas(tubo([p - e * .012, p + e * .010 + n * .002, p + e * az.uniform(.026, .052) - n * .004], [.0150, .0110, .0010], 6), f"pierna_{l}", "bombacha", .006)
    m.relieve(pliegues, (-.24, -.17, .17), (.24, .20, .53))
    m.mas(tubo([v3(-.112, .040, .772), v3(-.066, .078, .776), v3(0, .092, .772), v3(.066, .078, .776), v3(.112, .040, .772)], [.007, .0095, .0100, .0095, .007], 20), "pecho", "cuero", .006)      # de donde cuelga la capa
    return m


def _a_tramo(P, a, b):
    ab = b - a
    t = np.clip((P - a) @ ab / (ab @ ab), 0, 1)
    return np.linalg.norm(P - a - t[..., None] * ab, axis=-1)


def pliegues(P):
    """Las arrugas de la bombacha: a lo largo de la pierna, y más hondas donde se junta tela, en la rodilla y en el ruedo."""
    q = P.reshape(-1, 3)
    r = np.zeros(len(q))
    for sg in (-1, 1):
        i, k, t = (lado(J[x], sg) for x in ("ingle", "rodilla", "tobillo"))
        for a, b in ((i, k), (k, k * .45 + t * .55)):
            e = unidad(b - a)
            n = q - a - ((q - a) @ e)[:, None] * e
            d = np.linalg.norm(n, axis=1)
            g = np.arctan2(n @ v3(1, 0, 0), n @ np.cross(e, v3(1, 0, 0)))
            w = ((q - a) @ e) / np.linalg.norm(b - a)
            o = np.sin(g * 8 + 5 * ruido(q, 14, 2, 4) + sg) * .6 + np.sin(g * 5 + w * 5 + 6 * ruido(q, 19, 2, 8)) * .7
            r = np.where((w > -.1) & (w < 1.1) & (d < .1) & (d > .02), np.maximum(r, 0) * 0 + o * .0062, r)
    r += np.sin(q[:, 2] * 190 + 7 * ruido(q, 16, 2, 5)) * .0030 * np.exp(-((q[:, 2] - .325) / .035) ** 2)
    return (r * suave(.19, .24, q[:, 2]) * suave(.515, .47, q[:, 2])).reshape(P.shape[:-1])


def espada():
    """El puño en el origen, la hoja hacia +Z, el filo hacia X."""
    m = Masa((-.055, -.055, -.10), (.055, .055, .63), .0019)
    m.mas(tubo([v3(0, 0, -.062), v3(0, 0, 0), v3(0, 0, .052)], [.0092, .0104, .0092], 10), "a", "puno", .003)
    m.mas(elipsoide(v3(0, 0, -.076), (.0155, .0140, .0165)), "a", "bronce", .004)
    m.mas(elipsoide(v3(0, 0, .057), (.041, .036, .0062)), "a", "bronce", .003)                                  # la guarda, un disco, como en la lámina
    m.mas(elipsoide(v3(0, 0, .066), (.0195, .012, .013)), "a", "bronce", .004)
    m.mas(tubo([v3(0, 0, .060), v3(0, 0, .25), v3(0, 0, .45), v3(0, 0, .560), v3(0, 0, .606)], [.0180, .0168, .0150, .0118, .0010], 30, (v3(0, 1, 0), .30)), "a", "hoja", .002)
    for sg in (-1, 1):
        m.menos(tubo([v3(0, sg * .0074, .075), v3(0, sg * .0068, .26), v3(0, sg * .0058, .42)], [.0036, .0034, .0012], 10), .002)      # la canaleta
    return m


# ---------------------------------------------------------------- la pintura
GRIS, CLARO, NEGRO, PELADO = color("#6d6b69"), color("#a9a49c"), color("#242225"), color("#8d7468")
TELA, VIOLETA, FAJA = color("#1b1a1d"), color("#30233a"), color("#5e2317")


def pinta_cuerpo(L):
    P, z = L.P, L.P[:, 2]
    n1, n2, n3 = ruido(P, 11, 4, 1), ruido(P, 40, 4, 2), ruido(P, 170, 3, 3)
    hueco, lomo = np.clip(-L.curva / 6, 0, 1), np.clip(L.curva / 5, 0, 1)
    filo, grieta = np.clip(L.filo / 1.2, 0, 1), np.clip(-L.filo / .9, 0, 1)
    # hacia dónde va el pelo: en la cabeza y el lomo, para atrás; en los brazos, a la mano; abajo, al pie
    d = np.where((z > .80)[:, None], v3(0, 1, -.35), v3(0, .45, -1))
    for sg in (-1, 1):
        for a, b in (("hombro", "codo"), ("codo", "muneca")):
            k = suave(.075, .045, _a_tramo(P, lado(J[a], sg), lado(J[b], sg)))[:, None] * (np.abs(P[:, :1]) > .12)
            d = d * (1 - k) + unidad(lado(J[b], sg) - lado(J[a], sg)) * k
    pelo, pelo2 = B.pelaje(P, d, 260, .10, 4), B.pelaje(P, d, 95, .16, 9)
    c = mezcla(GRIS * .45, CLARO * .92, np.clip(.04 + .58 * suave(.3, .72, n1) + .35 * lomo, 0, 1))
    c = mezcla(c, NEGRO, np.clip(hueco * .9 + (1 - L.ao) * .65 + suave(.58, .8, n2) * .30 + suave(.02, .12, P[:, 1] + (n1 - .5) * .1) * suave(.62, .72, z) * .35, 0, 1))
    c = c * (.10 + 1.10 * pelo + .62 * pelo2)[:, None]
    L.pon(1, c, .62 + .16 * (1 - pelo))
    L.h += (pelo - .5) * .0034 + (pelo2 - .5) * .0042
    # la cara: el hocico más claro y pelado, y negro alrededor de los ojos
    y = (J["cabeza"] - P) @ (CAB @ v3(0, 1, 0))
    k = suave(.085, .150, y) * suave(.80, .82, z)
    L.pon(k * .6, mezcla(color("#8f8177"), color("#5c4c46"), n2) * (.8 + .4 * n3)[:, None], .55)
    for sg in (-1, 1):
        L.pon(suave(.026, .012, np.linalg.norm(P - cab(sg * .035, .066, .0525), axis=1)) * .85, color("#1a1412"), .5)
    # lo pelado: manos, pies, cola y el lado de adentro de las orejas
    f1, f2, _ = celdas(P, 115, 5)
    esc = suave(.16, .0, f2 - f1)
    for q, base in (("pellejo", PELADO * .85), ("cola", color("#94766c"))):
        k = L.m(q)
        cc = mezcla(base * 1.12, color("#4a3832"), np.clip(esc * .55 + hueco * .5 + suave(.5, .8, n2) * .45, 0, 1)) * (.8 + .4 * n3)[:, None]
        if q == "cola":                                          # los anillos
            s = np.interp(P[:, 1], [p[1] for p in COLA], np.arange(8.0))
            an = np.abs(((s * 13 + (n2 - .5) * .5) % 1) - .5) * 2
            cc = cc * (.55 + .5 * suave(.0, .35, an))[:, None]
            L.h += k * (suave(.0, .4, an) - 1) * .0016
        L.h += k * (-esc * .0010 + (n3 - .5) * .0008 - (pelo - .5) * .0034 - (pelo2 - .5) * .0042)
        L.pon(k, cc, .50 + .15 * n2)
    k = L.m("oreja")
    adentro = suave(-.1, .5, -(L.N @ (CAB @ v3(0, 1, 0))))
    L.pon(k, mezcla(color("#3f3a39"), color("#6e4d46"), adentro) * (.75 + .5 * n2)[:, None], .55)
    L.h -= k * ((pelo - .5) * .0026 + (pelo2 - .5) * .0036)
    # chaleco: cuero negro, gastado en los lomos
    k = en_chaleco(P) * (1 - np.clip(L.m("faja") + L.m("bombacha"), 0, 1))
    e1, e2, _ = celdas(P, 75, 6)
    cu = suave(.09, 0, e2 - e1)
    cc = mezcla(TELA * (.7 + .7 * n2[:, None]), color("#4a4440"), np.clip(filo * .7 + lomo * .25, 0, 1) * suave(.35, .6, n3))
    L.pon(k, cc * (1 - .5 * cu)[:, None], .46 + .2 * n2)
    L.h += k * (-(pelo - .5) * .0034 - (pelo2 - .5) * .0042 - cu * .0010 + (n2 - .5) * .003)
    # bombacha: paño oscuro que tira a violeta, con mugre abajo
    k = L.m("bombacha")
    tr = np.sin(P[:, 0] * 900 + P[:, 1] * 500) * np.sin(z * 1000) * .5 + .5
    cc = mezcla(TELA * 1.1, VIOLETA, suave(.38, .70, n1))
    cc = mezcla(cc, color("#4a3d52"), np.clip(lomo * .40 + filo * .3, 0, 1)) * (.62 + .45 * tr * suave(.2, .6, n3) + .35 * n3)[:, None]
    cc = mezcla(cc, color("#4c3d2d"), suave(.33, .23, z + (n2 - .5) * .08) * .6)
    L.pon(k, cc * (1 - .55 * hueco)[:, None], .86)
    L.h += k * (-(pelo - .5) * .0034 - (pelo2 - .5) * .0042 + (tr - .5) * .0005 + (n2 - .5) * .002)
    L.pon(L.m("cuero"), mezcla(TELA, color("#4a4440"), filo * suave(.35, .6, n3)) * (.7 + .6 * n2)[:, None], .5)
    k = L.m("faja")
    cc = mezcla(FAJA, color("#a0482c"), np.clip(filo + lomo * .4, 0, 1) * .8)
    L.pon(k, mezcla(cc, color("#1f0d0a"), np.clip(grieta + suave(.5, .75, n2) * .6 + (1 - L.ao) * .5, 0, 1)) * (.7 + .6 * n3)[:, None], .58)
    L.h += k * (-(pelo - .5) * .0034 - (pelo2 - .5) * .0042 + (n3 - .5) * .0016)
    L.pon(L.m("hueco"), color("#160a08"), .6)
    L.pon(L.m("hocico"), color("#2a1d1c") * (.8 + .5 * n3)[:, None], .28)
    L.pon(L.m("diente"), mezcla(color("#d8b45c"), color("#8a5a22"), suave(.4, .75, n2)), .30)
    L.pon(L.m("una"), mezcla(color("#b7a68a"), color("#2f241c"), suave(.3, .7, n2)), .34)
    L.pon(suave(.09, 0, z + (n2 - .5) * .06) * .5, color("#4a3826") * (.7 + .6 * n2)[:, None], .85)


def pinta_espada(L):
    P, z = L.P, L.P[:, 2]
    n, f = ruido(P, 40, 4, 1), ruido(P * [1, 1, .10], 330, 3, 2)
    k = L.m("hoja")
    c = mezcla(color("#a39a8c"), color("#e6e2d8"), np.clip(.35 * f + suave(.45, 1.2, L.filo) * .9 + suave(.010, .016, np.abs(P[:, 0])) * .5, 0, 1))
    c = mezcla(c, color("#5a3a22"), np.clip(suave(.5, .72, n) * .70 + (1 - L.ao) * .6, 0, 1))                    # el óxido: la hoja parda de la lámina
    L.pon(k, c, .32 + .28 * n, .58)
    L.h += k * ((f - .5) * .0006 - suave(.6, .75, n) * .0006)
    k = L.m("bronce")
    c = mezcla(color("#7a4e24"), color("#c98d49"), np.clip(L.filo / 1.0 + .3 * f, 0, 1))
    L.pon(k, mezcla(c, color("#2e2416"), np.clip(suave(.5, .75, n) * .6 + (1 - L.ao) * .6, 0, 1)), .38 + .2 * n, .85)
    k = L.m("puno")
    a = (np.arctan2(P[:, 1], P[:, 0]) / (2 * math.pi) + z * 75) % 1
    L.pon(k, color("#33211a") * (.5 + .9 * suave(0, .4, np.abs(a - .5) * 2))[:, None], .6)
    L.h -= k * suave(.3, 0, np.abs(a - .5) * 2) * .0016


def capa_en(u, v):
    """La capa, de hombro a hombro y hasta la cadera, en jirones. u: de la derecha a la izquierda; v: de arriba abajo."""
    az = RUEDO
    x = (u - .5) * 2
    corte = np.interp(u, np.linspace(0, 1, len(az)), az)
    v = v * corte
    ancho = .108 + .058 * v
    fr = .012 * math.sin(u * 25 + 1.0) * v ** .7 + .006 * math.sin(u * 47 + v * 5)
    y = .096 + .068 * v ** .8 - .070 * abs(x) ** 2.4 * (1 - .45 * v) + fr
    z = .776 - .012 * abs(x) ** 2 - .330 * v
    return v3(ancho * x * (1 + .04 * math.sin(v * 9)), y, z)


_az = np.random.default_rng(21)
RUEDO = [(.78 + .22 * _az.uniform() if i % 2 else .50 + .30 * _az.uniform()) for i in range(21)]


def pinta_capa(L):
    P = L.P
    n, n3 = ruido(P, 30, 4, 1), ruido(P, 210, 3, 2)
    u, v = L.st[:, 0], L.st[:, 1]
    hilo = np.sin(u * 620) * np.sin(v * 800) * .5 + .5
    fr = np.sin(u * 25 + 1.0) * .6 + np.sin(u * 47 + v * 5) * .4
    c = mezcla(TELA * .75, color("#3b383c"), np.clip(.30 + .35 * fr + (n - .5) * 1.2, 0, 1)) * (.7 + .35 * hilo + .3 * n3)[:, None]
    c = mezcla(c, color("#54483c"), suave(.72, 1.0, v + (n - .5) * .5) * .55)
    L.pon(1, c, .88)
    L.h += (hilo - .5) * .0006 + (n - .5) * .004 + fr * .001
    L.ao = L.ao * (.55 + .45 * suave(-.9, .3, fr))


def pinta_ojo(L):
    d = np.minimum(np.linalg.norm((L.P - cab(-.0345, .0735, .0520)), axis=1), np.linalg.norm((L.P - cab(.0345, .0735, .0520)), axis=1))
    L.pon(1, mezcla(mezcla(color("#a31805"), color("#f0560c"), suave(.0095, .0060, d)), color("#ffb03c"), suave(.0045, .0015, d)), .15)


# ---------------------------------------------------------------- los movimientos
BOLA = {l: J["bola"] * (v3(1, 1, 1) if l == "d" else v3(-1, 1, 1)) for l in "di"}
MANO = {"d": MD, "i": MI}


def esp(p, l, puno, eje, dorso, codo=(-.4, 1, -.3)):
    """La espada de la mano l; todo dicho como para la derecha si es la izquierda: x se espeja."""
    q, s = MANO[l], v3(1, 1, 1) if l == "d" else v3(-1, 1, 1)
    B.empunar(p, q, q.indice, -q.palma, np.asarray(puno, float) * s, np.asarray(eje, float) * s, np.asarray(dorso, float) * s, codo)


def tronco(p, baja, lean, tuerce=0, ladea=0, y=0, x=0, cabeza=None, vuela=0):
    p.corre("cadera", x, y, -baja)
    p.gira("cadera", lean * .42, ladea, tuerce * .4)
    p.gira("columna", lean * .28, -ladea * .6, tuerce * .3)
    p.gira("pecho", lean * .30, -ladea * .4, tuerce * .3)
    k = lean * .9 if cabeza is None else cabeza
    p.gira("cuello", -k * .5)
    p.gira("cabeza", -k * .5)
    p.gira("capa", vuela)
    p.gira("capa_baja", vuela * .8)


def cola(p, alto, onda, fase, lado_=0.0):
    """alto: grados de más en la base; onda: cuánto serpentea."""
    for i in range(7):
        p.gira(f"cola{i}", alto * (.45 if i == 0 else .10), 0, onda * math.sin(fase - i * .8) * (.5 + .12 * i) + lado_ * .2)


def quieto(f, t):
    p, w = Pose(HUESOS), 2 * math.pi * f
    a, b = math.sin(2 * w), math.sin(2 * w + .9)
    tronco(p, .030 + .004 * a, 22 + 2 * b, 6 * math.sin(w), 0, .01, .007 * math.sin(w), vuela=2 * b)
    # olfatea: mira a un lado, al otro, y sacude el hocico
    olf = 3.0 * math.sin(2 * math.pi * t * 5) * suave(.10, .16, f) * suave(.34, .28, f) + 3.0 * math.sin(2 * math.pi * t * 5) * suave(.62, .68, f) * suave(.86, .80, f)
    p.gira("cabeza", -10 + 2 * a + olf, 0, pasa(f, (0, 0), (.10, 26), (.34, 28), (.46, 4), (.60, -24), (.86, -26), (1, 0)))
    p.gira("mandibula", 3 + 2 * b)
    esp(p, "d", (-.250, -.115, .455 + .006 * b), (-.10, -.62, .80), (-1, -.15, .1))
    esp(p, "i", (-.262, -.080, .470 + .006 * b), (-.30, -.45, .85), (-1, -.10, .1))
    p.pata("d", BOLA["d"] + [-.022, .060, 0], 0, abre=18)
    p.pata("i", BOLA["i"] + [.018, -.060, 0], 0, abre=10)
    cola(p, 4 + 3 * a, 11, w)
    return p


PASO = 1.30


def caminar(f, t):
    p, w = Pose(HUESOS), 2 * math.pi * f
    # corre echado, el lomo casi horizontal
    tronco(p, .070 + .024 * math.cos(2 * w + .3), 62 + 4 * math.cos(2 * w), 13 * math.cos(w), 3 * math.sin(w), .03, .008 * math.sin(w), cabeza=60 + 4 * math.cos(2 * w + .8), vuela=-14 - 9 * math.sin(2 * w))
    p.gira("mandibula", 7 + 4 * math.sin(2 * w))
    for l, de in (("d", 0), ("i", .5)):
        y, z, q = B.pisada(f + de + .30, PASO, .150, .40)
        if q is None:
            k = y / (PASO * .40) + .5
            pie, punta = pasa(k, (0, -14), (.2, 0), (.6, 8), (1, 34)), pasa(k, (0, -10), (.15, 0), (1, 0))
        else:
            pie, punta = pasa(q, (0, 34), (.35, 58), (.75, 0), (1, -14)), pasa(q, (0, 0), (.3, 62), (.8, 0), (1, -10))
        p.pata(l, BOLA[l] * [.80, 0, 1] + [0, y + .02, z], pie, punta, abre=7)
    a = math.cos(w)
    esp(p, "d", (-.235, -.150 + .12 * a, .345 + .025 * a), (-.18, -1, .02 - .16 * a), (-1, 0, .3), (-.6, .8, .3))
    esp(p, "i", (-.235, -.150 - .12 * a, .345 - .025 * a), (-.18, -1, .02 + .16 * a), (-1, 0, .3), (-.6, .8, .3))
    cola(p, 16 + 8 * math.sin(2 * w), 10, 2 * w)
    return p


# Lo que se mueve al pelear, con nombre. Las manos, los pies y las direcciones, como los piden esp() y pata(); pd, pi: cuánto corre cada pie desde donde se modeló
G = dict(baja=.066, lean=40, tuerce=-10, ladea=0, y=.020, x=0, cabeza=36, gira=0, vuela=-4, jeta=12,
         md=(-.250, -.010, .520), ed=(.05, -1, .30), dd=(-1, 0, .2), cd=(-.5, .9, .2),
         mi=(-.205, -.215, .560), ei=(.25, -.75, .55), di=(-1, -.3, .1), ci=(-.7, .7, -.2),
         pd=(-.02, .130, 0), ad=6, td=0, pi=(.01, -.095, 0), ai=0, ti=0, cola=10, barre=0)


def pelea(v, f=0.0, onda=14.0):
    """La pose que dicen esos números. f: por dónde va la onda de la cola."""
    p = Pose(HUESOS)
    tronco(p, v.baja, v.lean, v.tuerce, v.ladea, v.y, v.x, cabeza=v.cabeza, vuela=v.vuela)
    p.gira("cabeza", -v.cabeza * .5, 0, v.gira - v.tuerce * .55)
    p.gira("mandibula", v.jeta)
    esp(p, "d", v.md, unidad(v.ed), v.dd, v.cd)
    esp(p, "i", v.mi, unidad(v.ei), v.di, v.ci)
    p.pata("d", BOLA["d"] + v.pd, v.ad, v.td, abre=26)
    p.pata("i", BOLA["i"] + v.pi, v.ai, v.ti, abre=8)
    cola(p, v.cola, onda, 2 * math.pi * f, v.barre)
    return p


def guardia(f, t):
    """Agazapado, con el peso que va de una pata a la otra y las dos puntas que buscan por dónde entrar."""
    w = 2 * math.pi * f
    a, b = math.sin(w), 1 - math.cos(w)                  # las dos valen cero al empezar: de ahí salen los golpes
    v = acto(1, G)(0)
    v.baja += .010 * math.sin(2 * w)
    v.y -= .018 * a
    v.x += .012 * a
    v.lean += 2.5 * a
    v.tuerce += 5 * b
    v.cabeza += 2 * a
    v.gira += 4 * math.sin(2 * w)
    v.jeta += 5 * b
    v.md = v3(*v.md) + v3(.006 * a, -.030 * b, .012 * math.sin(2 * w))
    v.ed = v3(*v.ed) + v3(.05 * a, 0, -.06 * b)
    v.mi = v3(*v.mi) + v3(0, .016 * b, .016 * a)
    v.ei = v3(*v.ei) + v3(.06 * a, 0, .10 * b)
    v.cola += 3 * b
    return pelea(v, f, 16)


# La estocada de 1997: se encoge con la derecha atrás y abajo, y la clava saltando adelante mientras la izquierda sube. Toca a los 0,417 s
_clava = acto(.7, G,
              (.10, dict(jeta=6, ai=5)),
              (.20, dict(baja=.122, lean=14, tuerce=-46, y=.112, cabeza=12, vuela=5, md=(-.215, .235, .500), ed=(.10, -1, .06), mi=(-.200, -.235, .650), ei=(.12, -.80, .62), pi=(.01, -.070, .012), ai=-8, ti=-8, ad=0, cola=-4, barre=14)),
              (.30, dict(baja=.104, lean=30, tuerce=-30, y=.045, cabeza=26, jeta=20, vuela=-10, md=(-.180, .060, .500), ed=(.06, -1, .04), mi=(-.235, -.190, .760), ei=(.02, -.30, 1), pi=(.01, -.160, .062), ai=-4, ti=-4, ad=20, cola=8)),
              (.4167, dict(baja=.074, lean=54, tuerce=36, y=-.150, cabeza=46, jeta=36, vuela=-30, md=(-.080, -.530, .560), ed=(.03, -1, .02), mi=(-.265, .000, .860), ei=(-.10, .35, 1), pi=(.01, -.235, 0), ai=0, ti=0, ad=46, cola=26, barre=-10)),
              (.47, dict(baja=.084, lean=57, tuerce=42, y=-.166, cabeza=48, jeta=30, vuela=-24, md=(-.066, -.560, .575), ed=(.02, -1, .06), mi=(-.270, .040, .850), ei=(-.12, .45, 1), pi=(.01, -.235, 0), ad=48, cola=24)),
              (.58, dict(baja=.080, lean=47, tuerce=10, y=-.030, cabeza=40, vuela=-4, md=(-.190, -.180, .560), ed=(.04, -1, .22), mi=(-.235, -.110, .740), ei=(.05, -.40, 1), pi=(.01, -.170, .030), ad=24)),
              tarde=dict(cabeza=.02, vuela=.035, cola=.05, barre=.05, mi=.015, ei=.02))

# La otra espada: la izquierda, que quedó arriba, baja cruzada de su hombro a la cadera del otro, y la derecha se recoge para la que viene
_tajo = acto(.7, G,
             (.10, dict(jeta=6)),
             (.21, dict(baja=.040, lean=16, tuerce=40, ladea=4, y=.064, cabeza=16, vuela=4, mi=(-.235, .060, .900), ei=(-.20, .75, .75), ci=(-1, .5, -.1), md=(-.235, -.185, .520), ed=(.06, -1, .16), pd=(-.02, .130, 0), ad=14, pi=(.01, -.070, .020), ai=-10, ti=-10, cola=-4, barre=-14)),
             (.32, dict(baja=.052, lean=30, tuerce=18, ladea=2, y=.000, cabeza=28, jeta=26, vuela=-8, mi=(-.200, -.190, .930), ei=(-.12, -.25, 1), md=(-.250, -.060, .520), pi=(.01, -.170, .055), ai=-4, ti=-4, ad=26, cola=8)),
             (.4167, dict(baja=.098, lean=54, tuerce=-36, ladea=-5, y=-.150, cabeza=46, jeta=36, vuela=-30, mi=(-.040, -.490, .640), ei=(.12, -1, .06), di=(-.8, -.2, .6), ci=(-.8, .6, .2), md=(-.250, .150, .520), ed=(.10, -1, .10), pi=(.01, -.225, 0), ai=0, ti=0, ad=44, cola=26, barre=12)),
             (.48, dict(baja=.112, lean=58, tuerce=-46, ladea=-6, y=-.160, cabeza=50, jeta=28, vuela=-24, mi=(.075, -.390, .450), ei=(.62, -.85, -.30), di=(-.8, -.2, .6), md=(-.245, .190, .515), pi=(.01, -.225, 0), ad=46, cola=24)),
             (.59, dict(baja=.088, lean=48, tuerce=-26, y=-.030, cabeza=40, vuela=-4, mi=(-.100, -.270, .470), ei=(.50, -.85, .10), pi=(.01, -.160, .028), ad=24)),
             tarde=dict(cabeza=.02, vuela=.035, cola=.05, barre=.05, md=.02))


def atacar(f, t):
    return pelea(_clava(t), t * 1.4)


def atacar_2(f, t):
    return pelea(_tajo(t), t * 1.4)


# Le dan: la cabeza y los hombros se le van para atrás, retrocede una pata y vuelve a agazaparse
_golpe = acto(.5, G,
              (.09, dict(baja=.066, lean=-4, tuerce=24, ladea=10, y=.125, cabeza=-22, gira=-16, jeta=40, vuela=10, md=(-.330, .040, .600), ed=(-.35, -.8, .55), mi=(-.310, -.120, .730), ei=(-.35, -.35, .9), pd=(-.03, .170, .030), ad=14, cola=28, barre=20)),
              (.18, dict(baja=.120, lean=20, tuerce=12, ladea=6, y=.110, cabeza=10, gira=-10, jeta=30, vuela=2, md=(-.300, .050, .520), mi=(-.270, -.150, .640), pd=(-.03, .215, 0), ad=6, cola=16)),
              (.34, dict(baja=.088, lean=38, tuerce=-4, ladea=1, y=.050, cabeza=34, jeta=20, pd=(-.02, .175, .022), ad=10)),
              tarde=dict(cabeza=.02, gira=.02, vuela=.04, cola=.04, barre=.04))


def golpeado(f, t):
    return pelea(_golpe(t), t)


def tirado(v, t):
    p = Pose(HUESOS)
    p.corre("cadera", *v.va)
    p.gira("cadera", *v.cadera)
    p.gira("columna", *v.columna)
    p.gira("pecho", *v.pecho)
    p.gira("cuello", v.cuello)
    p.gira("cabeza", *v.cara)
    p.gira("mandibula", v.jeta)
    p.gira("capa", v.capa).gira("capa_baja", v.baja)
    for l, m, e, d, c in (("d", v.md, v.ed, v.dd, v.cd), ("i", v.mi, v.ei, v.di, v.ci)):
        esp(p, l, m, unidad(e), d, c)
    p.pata("d", BOLA["d"] + v.pd, v.ad, v.td, abre=v.abd, rodilla=v.rd)
    p.pata("i", BOLA["i"] + v.pi, v.ai, v.ti, abre=v.abi, rodilla=v.ri)
    for i in range(7):
        p.gira(f"cola{i}", v.cola * (.9 if i < 4 else -.5) + tiembla(t, .56, 5, 1.5, .35) * (i / 6), 0, v.barre)
    p.mundo("cola0", giro(x=v.cola0[0], z=v.cola0[1]))
    for i in range(7):                                    # el suelo la sostiene
        a, b, r = p.p(f"cola{i}"), p.p(f"cola{i}", COLA[i + 1]), .022 - .002 * i
        if b[2] < r:
            d, largo = b - a, np.linalg.norm(b - a)
            z = np.clip(r - a[2], -largo * .95, largo * .95)
            h = unidad(v3(d[0], d[1], 0)) * math.sqrt(largo ** 2 - z ** 2)
            p.mundo(f"cola{i}", B._marco(v3(h[0], h[1], z), v3(0, 0, 1)) @ B._marco(d, v3(0, 0, 1)).T @ p.G(f"cola{i}"))
    return p


M_ = dict(va=(0, .020, -.066), cadera=(17, 0, -4), columna=(11, 0, -3), pecho=(12, 0, -3), cuello=-18, cara=(-18, 0, 5), jeta=12, capa=-4, baja=-3,
          md=G["md"], ed=G["ed"], dd=G["dd"], cd=G["cd"], mi=G["mi"], ei=G["ei"], di=G["di"], ci=G["ci"],
          pd=G["pd"], ad=6, td=0, abd=26, rd=(0, -1, 0), pi=G["pi"], ai=0, ti=0, abi=8, ri=(0, -1, 0), cola=1, barre=0, cola0=(18, 0))


_A = dict(dd=(0, 0, 1), cd=(-.7, .4, .5), di=(0, 0, 1), ci=(-.7, .4, .5))
# De frente, como en 1997: el golpe lo endereza, da un paso atrás que no lo sostiene, cae sentado y de ahí de espaldas, medio de costado, con las patas por el aire
_espaldas = acto(1.0, M_,
                 (.10, dict(va=(.01, .100, -.030), cadera=(-14, 4, 8), columna=(-8, 0, 4), pecho=(-12, 0, 6), cuello=6, cara=(18, 4, -10), jeta=40, capa=10, baja=8, md=(-.350, .040, .800), ed=(-.55, -.25, .85), dd=(-1, -.1, .1),
                             mi=(-.340, -.060, .860), ei=(-.6, .15, .85), pi=(.01, -.060, .030), ai=-10, cola=20, barre=10, cola0=(34, 4))),
                 (.24, dict(va=(.02, .190, -.150), cadera=(-34, 8, 12), columna=(-6, 0, 4), pecho=(-2, 0, 4), cuello=2, cara=(4, 6, -12), md=(-.380, .180, .720), ed=(-.85, .10, .55), mi=(-.350, .130, .760), ei=(-.8, .35, .5),
                             pd=(-.03, .190, 0), ad=16, pi=(.02, -.150, .130), ai=-24, ti=-20, cola0=(10, 10), cola=8)),
                 (.40, dict(va=(.03, .290, -.372), cadera=(-52, 14, 16), columna=(10, 0, 2), pecho=(14, 0, 2), cuello=-14, cara=(-20, 4, -8), jeta=26, capa=-6, baja=-4, md=(-.400, .420, .360), ed=(-1, .10, .22), mi=(-.370, .400, .420), ei=(-1, .35, .2),
                             pd=(-.03, .060, .060), ad=-10, td=-10, abd=30, rd=(-.4, -.6, 1), pi=(.05, -.200, .240), ai=-40, ti=-40, abi=16, ri=(-.3, -.5, 1), cola=-6, cola0=(-14, 24))),
                 (.52, dict(va=(.03, .320, -.388), cadera=(-88, 16, 18), columna=(-10, 0, 2), pecho=(-12, 0, 2), cuello=-8, cara=(-14, 0, -16), jeta=34, capa=0, baja=0, md=(-.420, .560, .045), ed=(-1, .06, .0), dd=_A["dd"], cd=_A["cd"], mi=(-.400, .560, .050), ei=(-1, .30, .0), di=_A["di"], ci=_A["ci"],
                             pd=(-.03, -.070, .130), ad=-34, td=-30, pi=(.07, -.250, .300), ai=-50, ti=-54, barre=8, cola0=(-6, 40))),
                 (.60, dict(va=(.03, .325, -.376), cadera=(-84, 18, 18), pecho=(-6, 0, 2), cuello=-20, cara=(-24, 0, -20), md=(-.420, .565, .075), mi=(-.400, .565, .085))),
                 (.72, dict(va=(.03, .330, -.388), cadera=(-88, 18, 18), pecho=(-11, 0, 2), cuello=-12, cara=(-18, 0, -26), jeta=22, md=(-.420, .570, .036), mi=(-.400, .570, .040), pd=(-.05, -.090, .012), ad=-6, td=-4, abd=44, rd=(-.9, -.3, .6), pi=(.08, -.230, .060), ai=-24, ti=-30, abi=30, ri=(-.9, -.4, .5), cola0=(-8, 46))),
                 (.86, dict(pi=(.09, -.215, .012), ai=-6, ti=-4, abi=36, jeta=16, cara=(-18, 0, -30))),
                 vuelve=False, tarde=dict(cuello=.02, cara=.03, capa=.03, cola0=.04))

# Por detrás: las patas se le aflojan para adelante, cae de rodillas y de ahí de costado, con el hocico en el pasto
_boca = acto(1.0, M_,
             (.10, dict(va=(.01, -.030, -.070), cadera=(-6, 4, 8), columna=(-12, 0, 2), pecho=(-16, 0, -6), cuello=16, cara=(20, 0, 4), jeta=38, capa=8, baja=8, md=(-.340, -.020, .640), ed=(-.45, -.5, .75), mi=(-.340, -.020, .720), ei=(-.6, -.2, .8), cola=16, cola0=(34, 4))),
             (.24, dict(va=(.02, -.030, -.200), cadera=(16, 14, 14), columna=(12, 0, 2), pecho=(10, 0, -6), cuello=-8, cara=(4, 0, 8), capa=-16, baja=-12, md=(-.330, -.180, .460), ed=(-.8, -.6, .4), dd=(-.4, 0, .8), mi=(-.340, -.110, .540), ei=(-.8, -.35, .5), di=(-.4, 0, .8),
                         pd=(-.03, .120, .010), ad=34, td=10, abd=20, pi=(.02, .000, .020), ai=30, ti=10, abi=12, cola=6, cola0=(16, 6))),
             (.38, dict(va=(.03, -.050, -.300), cadera=(46, 38, 20), columna=(16, 0, 0), pecho=(14, 0, 0), cuello=-18, cara=(-16, 8, 10), jeta=26, capa=-24, baja=-24, md=(-.320, -.300, .170), ed=(-.85, -.6, .05), dd=_A["dd"], cd=(-.7, .4, .6), mi=(-.270, -.300, .280), ei=(-.7, -.7, .1), di=_A["di"], ci=(-.7, .3, .7),
                         pd=(-.02, .200, .030), ad=64, td=50, abd=14, rd=(-.3, -1, -.3), pi=(.03, .160, .050), ai=60, ti=46, abi=16, ri=(-.4, -1, -.1), cola=-6, cola0=(2, 10))),
             (.52, dict(va=(.04, -.080, -.366), cadera=(70, 62, 26), columna=(8, 0, 0), pecho=(8, 0, 4), cuello=-12, cara=(-16, 10, 12), capa=-4, baja=-2, md=(-.300, -.390, .040), ed=(-.80, -.62, 0), mi=(-.170, -.420, .045), ei=(-.5, -.85, 0),
                         pd=(0, .280, .045), ad=84, td=80, abd=8, pi=(.04, .240, .055), ai=80, ti=76, abi=22, cola=-9, cola0=(10, 16))),
             (.62, dict(va=(.04, -.080, -.352), cadera=(67, 60, 26), pecho=(11, 0, 4), cuello=-5, cara=(-6, 12, 12), md=(-.300, -.390, .060), mi=(-.170, -.420, .070), cola=-6)),
             (.74, dict(va=(.04, -.080, -.366), cadera=(70, 62, 26), pecho=(9, 0, 4), cuello=-9, cara=(-10, 12, 12), jeta=20, md=(-.300, -.390, .034), mi=(-.170, -.420, .038), pd=(0, .290, .040), pi=(.04, .250, .045), cola=-9)),
             vuelve=False, tarde=dict(cuello=.02, cara=.03, capa=.03, cola=.05, cola0=.04))


def morir(f, t):
    return tirado(_espaldas(t), t)


def morir_2(f, t):
    return tirado(_boca(t), t)


MOVIMIENTOS = {"quieto-loop": (4.0, quieto), "guardia-loop": (1.2, guardia), "caminar-loop": (.6, caminar), "atacar_1": (.7, atacar), "atacar_2": (.7, atacar_2), "golpeado": (.5, golpeado),
               "morir": (1.0, morir), "morir_2": (1.0, morir_2)}


def importa(V, N):
    cara = suave(.13, .10, np.linalg.norm(V - cab(0, .055, .04), axis=1))
    return np.clip(.25 + .75 * cara + .5 * (np.abs(V[:, 0]) > .2) * (V[:, 2] < .54) + .4 * (V[:, 2] < .06) + .35 * (V[:, 1] > .2), 0, 1)


def ojos():
    V, T = [], []
    for sg in (-1, 1):
        c, r, n = cab(sg * .0335, .0635, .0512), .0080, len(V)
        for i in range(7):
            for j in range(10):
                a, b = math.pi * i / 6, 2 * math.pi * j / 10
                V.append(c + CAB @ giro(z=sg * 38) @ (r * v3(math.sin(a) * math.cos(b), -math.cos(a), math.sin(a) * math.sin(b))))
        for i in range(3):
            for j in range(10):
                q = [n + i * 10 + j, n + i * 10 + (j + 1) % 10, n + i * 10 + 10 + (j + 1) % 10, n + i * 10 + 10 + j]
                T += [(q[0], q[2], q[1])] * (i > 0) + [(q[0], q[3], q[2])]
    V, T = np.array(V), np.array(T)
    us, inv = np.unique(T, return_inverse=True)
    V, T = V[us], inv.reshape(-1, 3)
    c = np.where(V[:, :1] < 0, cab(-.0335, .0635, .0522), cab(.0335, .0635, .0522))
    nn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    if (nn * (V[T].mean(1) - c[T].mean(1))).sum() < 0:
        T = T[:, ::-1]
    return dict(V=V, T=T, N=unidad(V - c), UV=V[T][:, :, [0, 2]])


def partes():
    m = esculpir()
    fino = m.sacar()
    print("arcilla:", len(fino["T"]), "triángulos", flush=True)
    es = lambda q: (lambda P: m.cerca_de(P, 4).get(q, np.ones(len(P))) < .004)
    cola_ = lambda P: P[:, 1] > .165
    r = [Parte("cuerpo", fino, pinta_cuerpo, (8900, 2420, 820), masa=m, imp=importa, grande=lambda P: (P[:, 2] > .80) & (P[:, 1] < .0),
               cartas=B.cartas_de(J, HUESOS, [(lambda P: es("oreja")(P) & (P[:, 0] < 0), "oreja"), (lambda P: es("oreja")(P) & (P[:, 0] > 0), "oreja"), (lambda P: cola_(P) & (P[:, 0] < 0), "cola"), (lambda P: cola_(P) & (P[:, 0] >= 0), "cola")]))]
    q = espada()
    f = q.sacar()
    for l, tr in (("d", (920, 290, 90)), ("i", (920, 290, 90))):
        G = B._marco(MANO[l].indice, -MANO[l].palma) @ B._marco(v3(0, 0, 1), v3(1, 0, 0)).T
        g = dict(V=f["V"] @ G.T + MANO[l].puno, T=f["T"], N=f["N"] @ G.T)
        e = Parte("espada_" + l, g, pinta_espada, tr, masa=q, hueso="arma_" + l, cartas=lambda P, N, G=G: ((N @ G)[:, 1] > 0) * 1, dens=.7)
        e.mueve = (G, MANO[l].puno)
        r.append(e)

    def pesos(p, v):
        a = float(suave(.02, .22, v))
        b = float(suave(.35, .75, v))
        return {"pecho": 1 - a, "capa": a * (1 - b), "capa_baja": a * b}
    c, lod = B.pano(capa_en, 20, 14, pesos)
    k = Parte("capa", c, pinta_capa, (len(c["T"]), 280, 60), uv=True, dens=.55, doble=True)
    k.lod = lod
    o = ojos()
    r += [k, Parte("ojos", o, pinta_ojo, (len(o["T"]), 40, 20), hueso="cabeza", uv=True, dens=1.5, brilla=1.0, rayos=False)]
    return r


if __name__ == "__main__":
    B.sacar("rattus", partes, HUESOS, MOVIMIENTOS, PASO)
