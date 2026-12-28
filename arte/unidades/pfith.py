"""Pfith (GITH): un hombre flaco y pálido, agazapado, con cabeza de calavera, cresta de surcos, una coraza de placas ocres en la espalda que le abraza el pecho con
garfios, y una lanza de hoja calada. Manda la lámina de la enciclopedia; la coraza ocre de placas redondas y la cresta rojiza, el dibujo del mapa.
Lo corre construir.sh. 7k-moderno. GPL-3.0-or-later."""
import math
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bichos as B
from ritmo import Ritmo, curva as ritmo
from bichos import Masa, Mano, Parte, Pose, capsula, celdas, color, curva, elipsoide, giro, mezcla, pasa, ruido, suave, tubo, unidad, v3

J = dict(_escala=.93, cadera=v3(0, .035, .500), cintura=v3(0, .035, .562), pecho=v3(0, .020, .632), cuello=v3(0, -.045, .800), cabeza=v3(0, -.088, .850), coronilla=v3(0, -.120, .985),
         mandibula=v3(0, -.100, .868), clavicula=v3(-.018, -.022, .772), hombro=v3(-.112, -.012, .768), codo=v3(-.192, .030, .628), muneca=v3(-.228, -.050, .515), nudillo=v3(-.236, -.062, .463),
         ingle=v3(-.058, .032, .488), rodilla=v3(-.092, -.062, .285), tobillo=v3(-.090, .048, .058), bola=v3(-.096, -.058, .018), punta=v3(-.100, -.130, .012))
HUESOS = B.articulaciones(J)
MD, MI = Mano(J, "d", (1, 0, 0)), Mano(J, "i", (1, 0, 0))
HUESOS["arma"] = (MD.puno, "mano_d")
LANZA = MD.indice                                    # para dónde sale la punta
FICHA = dict(nombre="pfith", origen=dict(caucasian=1), edad=.62, musculo=.72, peso=.08, alto=.7, proporciones=.75,
             rasgos={"stomach-tone-incr": .8, "torso-muscle-pectoral-incr": .3, "torso-scale-horiz-decr": .2, **{f"{l}-{r}": .6 for l in "lr" for r in ("lowerleg-muscle-incr", "lowerarm-muscle-incr", "upperleg-muscle-incr")}})
CAB = giro(x=8)                                      # la cabeza, apenas gacha


def cab(x, y, z):
    """Un punto de la cabeza: x a su izquierda, y para adelante, z para arriba, desde donde se une al cuello."""
    return J["cabeza"] + CAB @ v3(x, -y, z)


CONCHA = v3(0, .068, .690), v3(.128, .082, .170), giro(x=14)


def esculpir():
    m = Masa((-.36, -.28, -.008), (.36, .27, 1.03), .0029)
    m.malla(*B.humano(FICHA, J, dict(cuello=.80, muslo=.86, pierna=.88, brazo=.92, antebrazo=1.0, cadera=.86, columna=.90, pecho=.95), sin=("cabeza", "mano", "pie")))
    for l in "di":
        s = v3(1, 1, 1) if l == "d" else v3(-1, 1, 1)
        B.mano(m, MD if l == "d" else MI, (62, 72, 40) if l == "d" else (22, 30, 26), una=.018 if l == "d" else .026, dedos=.066, pulgar=(35, 40) if l == "d" else (45, 18), abre=4 if l == "d" else 13)
        B.pata_con_garras(m, J, l, (.075, .088, .084, .068), .0125, .026)
        m.mas(tubo([J["tobillo"] * s + [0, .012, .075], J["tobillo"] * s + [0, .020, .028], J["tobillo"] * s + [0, .026, -.026]], [.014, .016, .020], 6), f"pie_{l}", "piel", .018)      # el talón
        m.mas(elipsoide(J["rodilla"] * s + [0, -.018, .004], (.024, .018, .030)), f"pierna_{l}", "piel", .02)
        m.mas(elipsoide(J["codo"] * s + [0, .010, 0], (.015, .016, .018)), f"antebrazo_{l}", "piel", .015)
    m.mas(tubo([J["pecho"] + [0, .01, .11], J["cuello"] + [0, .012, 0], cab(0, -.012, .015)], [.050, .036, .034], 8), "cuello", "piel", .03)
    for l, sg in (("d", -1), ("i", 1)):                          # los tendones del cuello
        m.mas(tubo([J["clavicula"] * [-sg, 1, 1] + [0, -.012, .012], J["cuello"] + [sg * .026, -.022, .012], cab(sg * .030, .004, .030)], [.007, .008, .008], 8), "cuello", "piel", .010)

    for sg in (-1, 1):                                           # las costillas de abajo, que asoman bajo los garfios, y el hueso de la cadera
        for i in range(4):
            z = .648 - i * .017
            m.mas(tubo([v3(sg * .030, -.062 + i * .004, z + .010), v3(sg * .060, -.046 + i * .004, z - .002), v3(sg * .080, -.012, z + .010)], [.0025, .0052, .0045], 10), "pecho" if i < 2 else "columna", "piel", .008)
        m.mas(tubo([v3(sg * .052, -.034, .545), v3(sg * .076, -.004, .560), v3(sg * .072, .034, .562)], [.006, .010, .008], 10), "cadera", "piel", .016)

    # la coraza: un caparazón con cinco hileras de placas redondas y, de cada lado, garfios que le abrazan el pecho
    c, r, R = CONCHA
    m.mas(elipsoide(c, r, R), "pecho", "caparazon", .012)
    azar = np.random.default_rng(3)
    for fila, (z, n) in enumerate(((.80, 2), (.50, 3), (.14, 4), (-.22, 3), (-.56, 4), (-.84, 3))):
        for i in range(n):
            x = (i - (n - 1) / 2) / 2.05 * (1 - .35 * abs(z) ** 2) + azar.uniform(-.03, .03)
            y = math.sqrt(max(1 - x * x - z * z, .02))
            u = v3(x, y, z + azar.uniform(-.03, .03))
            p = c + R @ (u * r)
            nn = unidad(R @ (u / r))
            a = unidad(np.cross(nn, v3(1, 0, .01)))
            t = np.stack([np.cross(a, nn), a, nn], 1)
            k = azar.uniform(.92, 1.10)
            m.mas(elipsoide(p + nn * .002, (.0385 * k, .0355 * k, .0245), t @ giro(x=-11)), "pecho", "caparazon", .0015)
    for l, sg in (("d", -1), ("i", 1)):
        borde = [c + R @ (v3(sg * .93, .05, z) * r) for z in (.72, .35, -.05, -.45, -.8)]
        m.mas(tubo([v3(sg * .062, .020, .838), v3(sg * .108, .004, .815), borde[1] + [sg * .010, -.012, 0], borde[2] + [sg * .006, -.02, 0], borde[3] + [0, -.02, 0], borde[4]], [.016, .024, .021, .019, .016, .010], 25), "pecho", "caparazon", .014)
        m.mas(elipsoide(v3(sg * .122, .000, .792), (.036, .040, .026), giro(y=sg * 28)), "pecho", "caparazon", .010)       # la hombrera
        for i, (z0, z1, x1, y1) in enumerate(((.790, .742, .034, -.092), (.752, .700, .024, -.094), (.708, .655, .030, -.084), (.664, .618, .040, -.066))):
            q = [v3(sg * .118, .012, z0), v3(sg * .108, -.046, z0 - .006), v3(sg * (x1 + .040), y1 + .012, (z0 + z1) / 2), v3(sg * x1, y1 + .006, z1)]
            m.mas(tubo(q, [.017, .0135, .0095, .0012], 16), "pecho", "caparazon", .007)
    # ---------------- la calavera
    H = "cabeza"
    m.mas(elipsoide(cab(0, .002, .072), (.047, .060, .056), CAB @ giro(x=-30)), H, "craneo", .01)            # el casco, tirado para atrás y arriba
    m.mas(elipsoide(cab(0, -.022, .098), (.038, .044, .044), CAB @ giro(x=-35)), H, "craneo", .02)
    m.mas(elipsoide(cab(0, .040, .034), (.030, .034, .028)), H, "craneo", .016)
    m.mas(tubo([cab(0, .040, .050), cab(0, .064, .036), cab(0, .077, .022), cab(0, .078, .012)], [.024, .0245, .0225, .0175], 9, (v3(0, 1, 0), .92)), H, "craneo", .012)      # el hocico de hueso
    for sg in (-1, 1):
        m.mas(tubo([cab(sg * .010, .064, .072), cab(sg * .026, .058, .078), cab(sg * .043, .036, .074), cab(sg * .049, .010, .062)], [.007, .0095, .0085, .006], 12), H, "craneo", .007)     # la ceja
        m.mas(tubo([cab(sg * .018, .070, .030), cab(sg * .035, .050, .030), cab(sg * .046, .022, .036), cab(sg * .046, -.005, .046)], [.006, .0095, .009, .006], 12), H, "craneo", .008)     # el pómulo
        m.menos(elipsoide(cab(sg * .0265, .060, .053), (.0165, .022, .0145), CAB @ giro(z=sg * 24, y=sg * 14)), .005, "hueco")
        m.menos(elipsoide(cab(sg * .044, .012, .058), (.008, .020, .018)), .012)                              # la sien, hundida
        m.menos(elipsoide(cab(sg * .034, .044, .012), (.010, .016, .009)), .008)                              # debajo del pómulo
        m.menos(tubo([cab(sg * .0060, .092, .042), cab(sg * .0095, .093, .028)], [.0040, .0062], 3), .003, "hueco")          # la nariz
    m.mas(tubo([cab(0, .066, .070), cab(0, .082, .054), cab(0, .092, .043)], [.007, .0055, .002], 6), H, "craneo", .008)
    for i, a in enumerate((-40, -24, -8, 8, 24, 40)):                                                        # la cresta: surcos de adelante a la nuca
        g = math.radians(a)
        q = []
        for t in np.linspace(-.28, 1.15, 9):
            w = math.pi * t
            q.append(cab(math.sin(g) * .046 * math.sin(min(max(w, .35), 2.9)) ** .5, .036 * math.cos(w) - .010, .092 + math.cos(g) * .046 * math.sin(max(w, 0)) + min(t, 0) * .03 - .012 * (t > 1)))
        m.mas(tubo(q, [.004, .0075, .0088, .0092, .0095, .0092, .0085, .007, .003], 26), H, "cresta", .0032)
    m.mas(tubo([cab(0, .000, .012), cab(0, .040, .004), cab(0, .066, -.002)], [.024, .022, .012], 8, (v3(0, 0, 1), .6)), H, "hueco", .006)          # la garganta
    # los dientes de arriba, y la mandíbula, que se mueve aparte
    for i in range(-4, 5):
        g = i / 4.6
        x, y = .0225 * math.sin(g * 1.5), .0905 - .030 * abs(g) ** 2.2
        m.mas(capsula(cab(x * .98, y - .001, .014), cab(x, y, .004), .0042, .0034), H, "craneo", .002)            # la raíz, marcada en el hueso
        largo = .017 if abs(i) == 2 else .0105
        m.mas(tubo([cab(x, y, .004), cab(x * 1.03, y + .002, .004 - largo)], [.0036, .0010], 3), H, "diente", .001)
    MA = "mandibula"
    m.menos(elipsoide(cab(0, .062, -.010), (.016, .030, .008)), .003, "hueco")
    for sg in (-1, 1):
        m.mas(tubo([cab(sg * .041, .002, .034), cab(sg * .040, .010, .006), cab(sg * .032, .040, -.014), cab(sg * .018, .074, -.018), cab(0, .086, -.018)], [.010, .0125, .0120, .0110, .0118], 20), MA, "craneo", .005)
        m.mas(tubo([cab(sg * .014, .084, -.012), cab(sg * .0180, .096, .002), cab(sg * .0165, .098, .021)], [.0052, .0040, .0006], 7), MA, "diente", .001)          # los colmillos del ícono
        for x, y in ((.005, .091), (.0255, .070), (.031, .054)):
            m.mas(tubo([cab(sg * x, y, -.010), cab(sg * x, y + .002, .002)], [.0036, .0009], 3), MA, "diente", .001)
    m.mas(elipsoide(cab(0, .045, -.014), (.030, .040, .009)), MA, "hueco", .004)
    return m


def lanza():
    """Con el puño en el origen y la hoja hacia +Z."""
    m = Masa((-.055, -.035, -.50), (.055, .035, .67), .0021)
    az = np.random.default_rng(5)
    q = [v3(*(az.uniform(-.0035, .0035, 2)), z) for z in np.linspace(-.45, .48, 11)]
    q[5] = v3(0, 0, .015)
    m.mas(tubo(q, [.0098, .0100, .0096, .0102, .0100, .0098, .0098, .0096, .0098, .0094, .0088], 40), "arma", "madera", .004)
    m.mas(elipsoide(v3(.001, 0, -.465), (.019, .018, .021)), "arma", "madera", .008)
    for z in (.445, .457, .469):
        m.mas(tubo([v3(math.cos(a) * .0112, math.sin(a) * .0112, z + a * .0006) for a in np.linspace(0, 6.28, 9)], [.0034] * 9, 16), "arma", "atadura", .001)
    hoja = [(.0, .482), (.013, .502), (.0295, .542), (.024, .584), (.011, .630), (0, .662)]                  # la hoja, calada: dos filos que se juntan en la punta
    for sg in (-1, 1):
        m.mas(tubo([v3(sg * x, 0, z) for x, z in hoja], [.0090, .0080, .0076, .0074, .0066, .0012], 30, (v3(0, 1, 0), .52)), "arma", "acero", .004)
    m.mas(elipsoide(v3(0, 0, .545), (.022, .0020, .046)), "arma", "acero", .002)
    m.mas(capsula(v3(0, 0, .465), v3(0, 0, .502), .0100, .0075), "arma", "acero", .003)
    return m


# ---------------------------------------------------------------- la pintura
PIEL, VENA, SOMBRA, PIZARRA = color("#c9c5b4"), color("#5f6e84"), color("#6d5c50"), color("#333a45")
OCRE, OLIVA, HONDO, HUESO = color("#b98f45"), color("#6f6335"), color("#3a2c16"), color("#b5a878")


def pinta_cuerpo(L):
    P, z = L.P, L.P[:, 2]
    n1, n2, fino = ruido(P, 9, 4, 1), ruido(P, 34, 4, 2), ruido(P, 190, 3, 3)
    hueco, lomo = np.clip(-L.curva / 6, 0, 1), np.clip(L.curva / 5, 0, 1)
    # la piel: pálida, manchada, con venas azules y los rincones pardos
    f1, f2, _ = celdas(P + (ruido(P, 24, 3, 7)[:, None] - .5) * .03, 23, 1)
    vena = suave(.075, .0, f2 - f1) * suave(.40, .62, n1)
    c = mezcla(PIEL * 1.04, PIEL * [.52, .57, .63], suave(.36, .70, n1))
    c = mezcla(c, SOMBRA, np.clip(hueco * 1.0 + suave(.52, .8, n2) * .30 + (1 - L.ao) * .35, 0, 1))
    c = mezcla(c, VENA, vena * .72)
    c = mezcla(c, color("#8f7a62"), suave(.50, .74, ruido(P, 15, 4, 21)) * .45)
    c = c * (.86 + .28 * fino)[:, None] * (1 + .22 * lomo)[:, None]
    g1, g2, _ = celdas(P, 150, 2)
    L.h += (fino - .5) * .0011 + vena * .0016 - suave(.12, 0, g2 - g1) * .00035 + (n2 - .5) * .0030
    L.pon(1, c, .58 + .16 * n2)
    lejos = lambda a, b: np.minimum.reduce([np.linalg.norm(P - (J[a] * s + np.clip(((P - J[a] * s) @ ((J[b] - J[a]) * s)) / ((J[b] - J[a]) @ (J[b] - J[a])), 0, 1)[:, None] * (J[b] - J[a]) * s), axis=1) for s in (v3(1, 1, 1), v3(-1, 1, 1))])
    # de la rodilla al tobillo, el cuero oscuro de la lámina, cuarteado
    k = suave(.275, .245, z + (n2 - .5) * .035 + (n1 - .5) * .03) * suave(.050, .075, z + (n2 - .5) * .02)
    e1, e2, _ = celdas(P * [1, 1, .75], 62, 4)
    gr = suave(.10, 0, e2 - e1)
    L.pon(k, mezcla(PIZARRA * (.75 + .6 * n2[:, None]), PIZARRA * .35, gr * .8) * (1 + .9 * lomo)[:, None], .48)
    L.h -= k * gr * .0012
    # manos y pies, con los nudillos ásperos
    k = suave(.04, .02, z) + suave(.07, .03, np.minimum(np.linalg.norm(P - J["nudillo"], axis=1), np.linalg.norm(P - J["nudillo"] * [-1, 1, 1], axis=1)))
    L.pon(np.clip(k, 0, 1) * .55, mezcla(color("#b49f88"), color("#6a5647"), suave(.45, .75, n2)))
    # la coraza
    k = L.m("caparazon")
    r1, r2 = ruido(P * [1, 1, 2.2], 30, 5, 5), ruido(P, 120, 3, 6)
    cc = mezcla(OLIVA, OCRE, np.clip(.25 + suave(.35, .65, r1) * .6 + lomo * .55, 0, 1))
    cc = mezcla(cc, color("#e0c47c"), np.clip(L.filo / 1.4, 0, 1) * .7 * suave(.35, .6, r2))
    cc = mezcla(cc, HONDO, np.clip(hueco * 1.0 + np.clip(-L.filo / .7, 0, 1) * .9 + suave(.58, .8, r1) * .45 + (1 - L.ao) * .6, 0, 1))
    p1, p2, _ = celdas(P, 85, 8)
    L.pon(k, cc * (.78 + .44 * r2)[:, None], .46 + .22 * r1)
    L.h += k * ((r1 - .5) * .0045 - suave(.25, 0, p1) * .0010 + (r2 - .5) * .0012)
    # la calavera
    k = np.clip(L.m("craneo") + L.m("cresta"), 0, 1)
    f1, f2, _ = celdas(P + (n2[:, None] - .5) * .012, 40, 12)
    raja = suave(.035, 0, f2 - f1) * suave(.48, .6, n1)
    cc = mezcla(HUESO, color("#7c7040"), np.clip(suave(.35, .7, r1) * .6 + hueco * .6, 0, 1))
    cc = mezcla(cc, color("#2d2413"), np.clip((1 - L.ao) * .9 + raja * .8, 0, 1))
    cc = mezcla(cc, color("#ded2a6"), np.clip(L.filo / 1.2, 0, 1) * .6)
    L.pon(k, cc * (.84 + .32 * r2)[:, None], .50 + .18 * r1)
    L.h += k * ((r1 - .5) * .0016 - raja * .0014 + (r2 - .5) * .0008)
    k = L.m("cresta")
    cc = mezcla(color("#7d3a1f"), color("#b67a43"), np.clip(L.filo / 1.0, 0, 1))
    L.pon(k, mezcla(cc, color("#2a120a"), np.clip(-L.filo / .8 + (1 - L.ao) * .4, 0, 1)) * (.75 + .5 * r2)[:, None], .55)
    L.h += k * (ruido(P * [3, 1, 1], 70, 3, 9) - .5) * .0016
    L.pon(L.m("hueco"), color("#120906"), .75)
    L.pon(L.m("diente"), mezcla(color("#d9cfae"), color("#8a6f42"), suave(.45, .75, n2)), .34)
    L.pon(L.m("una"), mezcla(color("#d2c4a0"), color("#4d3a26"), suave(.3, .75, ruido(P, 60, 3, 8))) * (.8 + .4 * r2)[:, None], .36)
    # tierra en los pies
    k = suave(.075, 0, z + (n2 - .5) * .05) * .55
    L.pon(k, color("#4c3a27") * (.7 + .6 * n2)[:, None], .85)


def pinta_lanza(L):
    P = L.P
    a = np.arctan2(P[:, 1], P[:, 0])
    veta = ruido(np.stack([np.cos(a) * .010, np.sin(a) * .010, P[:, 2] * .05], 1), 330, 4, 1)
    n = ruido(P, 45, 4, 2)
    L.pon(1, mezcla(color("#3b2416"), color("#8a5f38"), suave(.3, .72, veta)) * (.7 + .6 * n)[:, None], .72)
    L.h += (veta - .5) * .0022
    L.pon(suave(.045, .02, np.abs(P[:, 2])) * .5, color("#2b1a10"), .5)                  # de tanto agarrarla
    k = L.m("atadura")
    L.pon(k, color("#6e5a3a") * (.6 + .8 * n)[:, None], .85)
    k = L.m("acero")
    ray = ruido(P * [1, 1, .15], 260, 3, 3)
    c = mezcla(color("#9aa3ab"), color("#dfe6ea"), np.clip(L.filo / .8 + .3 * ray, 0, 1))
    c = mezcla(c, color("#5a4a3a"), np.clip(suave(.58, .75, n) * .55 + (1 - L.ao) * .5, 0, 1))
    L.pon(k, c, .30 + .25 * n + .1 * ray, .92)
    L.h += k * (ray - .5) * .0006


def pinta_ojo(L):
    d = np.linalg.norm((L.P - np.where(L.P[:, :1] < 0, cab(-.0250, .0560, .0525), cab(.0250, .0560, .0525))) * [1, 0, 1], axis=1)
    L.pon(1, mezcla(mezcla(color("#b01005"), color("#e8260a"), suave(.0068, .0045, d)), color("#ff8a30"), suave(.0030, .0008, d)), .2)


def ojos():
    V, T = [], []
    for sg in (-1, 1):
        c, r = cab(sg * .0250, .0475, .0525), .0082
        n = len(V)
        for i in range(7):
            for j in range(10):
                a, b = math.pi * i / 6, 2 * math.pi * j / 10
                V.append(c + r * v3(math.sin(a) * math.cos(b), -math.cos(a), math.sin(a) * math.sin(b)))
        for i in range(6):
            for j in range(10):
                q = [n + i * 10 + j, n + i * 10 + (j + 1) % 10, n + i * 10 + 10 + (j + 1) % 10, n + i * 10 + 10 + j]
                T += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
    V, T = np.array(V), np.array(T)
    a, b, c = (V[T[:, k]] for k in range(3))
    k = np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1e-9
    k &= (V[T].mean(1) - J["cabeza"]) @ (CAB @ v3(0, -1, 0)) > .042
    T = T[k]
    us, inv = np.unique(T, return_inverse=True)
    V, T = V[us], inv.reshape(-1, 3)
    c = np.where(V[:, :1] < 0, cab(-.0250, .0475, .0525), cab(.0250, .0475, .0525))
    nn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    if (nn * (V[T].mean(1) - c[T].mean(1))).sum() < 0:
        T = T[:, ::-1]
    return dict(V=V, T=T, N=unidad(V - c), UV=V[T][:, :, [0, 2]], W=None)


# ---------------------------------------------------------------- los movimientos
R0 = MD.puno
D0 = -MD.palma                                       # el dorso de la mano
BOLA = {l: J["bola"] * (v3(1, 1, 1) if l == "d" else v3(-1, 1, 1)) for l in "di"}


def arma(p, puno, eje, dorso, codo=(-.4, 1, -.5)):
    """La mano derecha, para que el puño quede en ese punto con la lanza hacia eje."""
    for _ in range(2):
        eje = unidad(np.asarray(eje, float))
        G = B._marco(eje, np.asarray(dorso, float)) @ B._marco(LANZA, D0).T
        p.brazo("d", np.asarray(puno, float) - G @ (MD.puno - J["muneca"]), codo)
        p.mundo("mano_d", G)
    return p


def otra(p, punto, eje, dorso, codo=(-.4, 1, -.5)):
    """La izquierda, agarrada del asta."""
    G = B._marco(unidad(np.asarray(eje, float)), np.asarray(dorso, float)) @ B._marco(MI.indice, -MI.palma).T
    p.brazo("i", np.asarray(punto, float) - G @ (MI.puno - MI.m), codo)
    p.mundo("mano_i", G)


def tronco(p, baja, lean, tuerce=0, ladea=0, y=0, x=0, cabeza=None):
    p.corre("cadera", x, y, -baja)
    p.gira("cadera", lean * .35, ladea, tuerce * .4)
    p.gira("columna", lean * .30, -ladea * .6, tuerce * .3)
    p.gira("pecho", lean * .35, -ladea * .4, tuerce * .3)
    k = lean * .85 if cabeza is None else cabeza
    p.gira("cuello", -k * .45)
    p.gira("cabeza", -k * .55)


def quieto(f, t):
    p, w = Pose(HUESOS), 2 * math.pi * f
    a, b = math.sin(w), math.sin(w + .9)
    tronco(p, .040 + .004 * a, 20 + 1.6 * b, 5 * math.sin(w), 0, .015, .008 * math.sin(w))
    p.gira("cabeza", -10 + 2 * a, 0, pasa(f, (0, 0), (.12, 22), (.38, 24), (.52, -18), (.80, -20), (1, 0)))
    p.gira("mandibula", 1 + 3 * b)
    p.gira("clavicula_d", 0, 2 * b, 0).gira("clavicula_i", 0, -2 * b, 0)
    arma(p, (-.245, -.135, .47 + .006 * b), (.10, -.55, .85), (-1, -.2, 0))
    p.brazo("i", (.250 + .006 * a, -.115, .43 + .008 * b), (-.5, 1, -.2))
    p.gira("mano_i", -14 + 8 * a, 6 * b, 8)
    p.pata("d", BOLA["d"] + [-.030, .055, 0], 0, abre=22)
    p.pata("i", BOLA["i"] + [.020, -.065, 0], 0, abre=12)
    return p


PASO = .98


def caminar(f, t):
    p, w = Pose(HUESOS), 2 * math.pi * f
    # agazapado, a trancos largos, con la lanza baja
    tronco(p, .095 + .018 * math.cos(2 * w + .4), 40 + 3 * math.cos(2 * w), 15 * math.cos(w), 4 * math.sin(w), .02, .010 * math.sin(w), cabeza=34 + 3 * math.cos(2 * w + .8))
    p.gira("mandibula", 4 + 3 * math.sin(2 * w))
    for l, de in (("d", 0), ("i", .5)):
        y, z, q = B.pisada(f + de + .30, PASO, .125, .52)
        if q is None:
            k = (y / (PASO * .52)) + .5
            pie, punta = pasa(k, (0, -16), (.14, 0), (.62, 6), (1, 48)), pasa(k, (0, -14), (.12, 0), (1, 0))
            z += .055 * (max(pie, 0) / 48) ** 1.4 * .10
        else:
            pie, punta = pasa(q, (0, 48), (.35, 62), (.75, 4), (1, -16)), pasa(q, (0, 0), (.3, 55), (.8, -8), (1, -14))
        p.pata(l, BOLA[l] * [.80, 0, 1] + [0, y + .015, z], pie, punta, abre=9)
    a = math.cos(w)
    arma(p, (-.235, -.150 + .11 * a, .33 + .03 * a), (.05, -1, .22 - .10 * a), (-1, 0, .2))
    p.brazo("i", (.235, -.165 - .14 * a, .42 - .05 * a), (-.6, 1, .1))
    p.gira("mano_i", -10 - 22 * a, 0, 12)
    return p


def pose_guardia(p, t=0.0):
    a = math.sin(2 * math.pi * t)
    tronco(p, .060 + .005 * a, 26 + 2 * a, -14, 0, .02)
    p.gira("mandibula", 12 + 3 * a)
    arma(p, (-.215, .005, .50 + .006 * a), (.12, -1, .05), (-1, 0, .2), (-.5, 1, .2))
    p.brazo("i", (.175, -.255, .56 + .008 * a), (-.7, .6, -.6))
    p.gira("mano_i", -35, 0, 10)
    p.pata("d", BOLA["d"] + [-.02, .125, 0], 4, 0, abre=34)
    p.pata("i", BOLA["i"] + [.01, -.095, 0], 0, abre=8)


def guardia(f, t):
    p = Pose(HUESOS)
    pose_guardia(p, f)
    return p


def _mezcla(A, C, k):
    """De un giro a otro, por el camino corto."""
    from mathutils import Matrix
    return np.array(Matrix(A.tolist()).to_quaternion().slerp(Matrix(C.tolist()).to_quaternion(), float(np.clip(k, 0, 1))).to_matrix())


def _izquierda(p, junta, asta, eje, suelta, giro_suelta):
    """La izquierda va de estar suelta a agarrar el asta sin que la muñeca pegue un salto. junta: 0 suelta, 1 agarrada."""
    if junta < .999:
        p.brazo("i", suelta, (-.7, .6, -.5))
        p.gira("mano_i", *giro_suelta)
        Gs, ms = p.G("mano_i"), p.p("mano_i")
    if junta <= .001:
        return
    G = B._marco(unidad(np.asarray(eje, float)), v3(1, 0, .1)) @ B._marco(MI.indice, -MI.palma).T
    m = np.asarray(asta, float) - G @ (MI.puno - MI.m)
    if junta < .999:
        G, m = _mezcla(Gs, G, junta), ms * (1 - junta) + m * junta
    p.brazo("i", m, v3(-.7, .6, -.5) * (1 - junta) + v3(-1, .2, .1) * junta)
    p.mundo("mano_i", G)


SUELTA, GIRO_SUELTA = v3(.175, -.255, .56), (-35, 0, 10)


def lanzazo(f, t):
    """Se recoge sobre la pata de atrás, con la lanza a la altura de la cadera y la otra mano adelante; salta de las piernas y clava con el brazo entero. Toca a los 0,42 s."""
    # la simulación vuelve a atacar a los 0,67 s: la vuelta tiene que haber terminado
    t = t if t < .50 else .50 + (t - .50) * .43 / .20
    p, c = Pose(HUESOS), Ritmo(t)
    g = 5 / 12
    va = c((0, 0), (.20, .085), (g, -.200), (.48, -.225), (.62, -.215), (.93, 0))
    p.corre("cadera", 0, .02 + va, -c((0, .060), (.19, .115), (.30, .070), (g, .080), (.50, .100), (.66, .090), (.93, .060)))
    p.gira("cadera", c((0, 9), (.20, 4), (g, 16), (.49, 20), (.65, 18), (.93, 9)), 0, c((0, -6), (.20, -20), (g, 16), (.49, 20), (.65, 18), (.93, -6)))
    p.gira("columna", c((0, 8), (.21, -1), (g, 9), (.50, 13), (.66, 12), (.93, 8)), 0, c((0, -4), (.21, -16), (g, 12), (.50, 16), (.66, 15), (.93, -4)))
    p.gira("pecho", c((0, 9), (.23, -2), (g, 10), (.51, 15), (.68, 13), (.93, 9)), 0, c((0, -4), (.23, -22), (g, 16), (.51, 22), (.68, 20), (.93, -4)))
    p.gira("cuello", c((0, -9), (.23, 1), (g, -16), (.53, -12), (.93, -9)), 0, c((0, 0), (.23, 24), (g, -18), (.53, -22), (.70, -20), (.93, 0)))
    p.gira("cabeza", c((0, -11), (.23, 0), (g, -20), (.53, -13), (.93, -11)), 0, c((0, 0), (.23, 30), (g, -20), (.53, -26), (.70, -24), (.93, 0)))
    p.gira("mandibula", c((0, 12), (.20, 4), (g, 36), (.60, 30), (.93, 12)))
    p.gira("clavicula_d", 0, 0, c((0, 0), (.22, -12), (g, 16), (.50, 18), (.93, 0)))
    arma(p, c((0, (-.215, .005, .50)), (.11, (-.235, .125, .520)), (.22, (-.215, .245, .580)), (.31, (-.180, .060, .600)), (g, (-.090, -.570, .640)), (.48, (-.085, -.625, .625)), (.60, (-.090, -.590, .575)), (.76, (-.160, -.260, .52)), (.93, (-.215, .005, .50))),
         c((0, (.12, -1, .05)), (.22, (.17, -1, -.03)), (g, (.03, -1, -.02)), (.50, (.03, -1, -.06)), (.66, (.05, -1, -.10)), (.93, (.12, -1, .05))), (-1, 0, .2), c((0, (-.5, 1, .2)), (.22, (-.7, .8, .4)), (g, (-.7, .3, -.2)), (.93, (-.5, 1, .2))))
    p.brazo("i", c((0, SUELTA), (.21, (.150, -.400, .720)), (.32, (.250, -.260, .720)), (g, (.330, .060, .640)), (.52, (.330, .120, .690)), (.70, (.300, .040, .640)), (.93, SUELTA)), (-.7, .6, -.6))
    p.gira("mano_i", c((0, -35), (.21, -62), (g, 10), (.54, 24), (.93, -35)), 0, 10)
    p.pata("d", BOLA["d"] + [-.02, .125, 0], c((0, 4), (.20, 0), (.30, 14), (g, 44), (.50, 48), (.66, 44), (.93, 4)), 0, abre=34)
    p.pata("i", BOLA["i"] + c((0, (.01, -.095, 0)), (.16, (.01, -.080, .010)), (.27, (.01, -.150, .075)), (.385, (.01, -.330, 0)), (.64, (.01, -.330, 0)), (.75, (.01, -.24, .045)), (.88, (.01, -.105, 0)), (.93, (.01, -.095, 0))),
           c((0, 0), (.16, 0), (.27, -20), (.39, 0), (.64, 0), (.74, 16), (.88, 0), (.93, 0)), abre=8)
    return p


def _asta(a, yaw=0.0):
    a = math.radians(a)
    return v3(yaw * max(math.cos(a), 0), -math.cos(a), math.sin(a))


def hachazo(f, t):
    """La levanta con las dos manos y la lleva bien atrás por encima de la cabeza, arqueado y en puntas; la baja de un tirón con todo el cuerpo. A los 0,50 s cruza al otro y sigue hasta el suelo."""
    t = t if t < .60 else .60 + (t - .60) * .50 / .20
    p, c = Pose(HUESOS), Ritmo(t)
    g = .50
    p.corre("cadera", 0, c((0, .02), (.14, .0), (.33, -.050), (.42, -.055), (g, .000), (.58, .030), (.78, .025), (1.1, .02)), -c((0, .060), (.13, .085), (.31, .000), (.40, .005), (g, .085), (.59, .135), (.78, .125), (1.1, .060)))
    p.gira("cadera", c((0, 9), (.13, 12), (.32, -17), (g, 24), (.59, 36), (.78, 34), (1.1, 9)), 0, c((0, -6), (.30, 0), (1.1, -6)))
    p.gira("columna", c((0, 8), (.13, 9), (.34, -16), (g, 21), (.60, 32), (.78, 30), (1.1, 8)), 0, c((0, -4), (.30, 0), (g, 3), (1.1, -4)))
    p.gira("pecho", c((0, 9), (.13, 8), (.36, -25), (g, 17), (.60, 29), (.80, 27), (1.1, 9)), 0, c((0, -4), (.30, 0), (g, 3), (1.1, -4)))
    p.gira("cuello", c((0, -9), (.34, 11), (.44, 4), (g, -14), (.62, -8), (1.1, -9)))
    p.gira("cabeza", c((0, -11), (.34, 14), (.44, 0), (g, -24), (.62, -12), (1.1, -11)))
    p.gira("mandibula", c((0, 12), (.30, 34), (g, 36), (.70, 14), (1.1, 12)))
    a = c((0, 3), (.12, 62), (.24, 142), (.36, 206), (.43, 132), (g, -6), (.57, -36), (.80, -34), (1.1, 3))
    eje = _asta(a, .12 * c((0, 1), (.15, 0), (.85, 0), (1.1, 1)))
    puno = c((0, (-.215, .005, .50)), (.12, (-.140, -.240, .730)), (.24, (-.060, -.060, 1.000)), (.35, (-.045, .070, 1.045)), (.43, (-.045, -.190, 1.020)), (g, (-.045, -.470, .640)), (.57, (-.045, -.440, .385)), (.80, (-.050, -.430, .375)), (.95, (-.150, -.200, .44)), (1.1, (-.215, .005, .50)))
    arma(p, puno, eje, (-1, 0, .15), c((0, (-.5, 1, .2)), (.20, (-1, .2, .1)), (.85, (-1, .2, .1)), (1.1, (-.5, 1, .2))))
    e = unidad(np.asarray(eje, float))
    _izquierda(p, c((0, 0), (.13, 1), (.82, 1), (1.0, 0), (1.1, 0)), puno - e * .15, e, SUELTA, GIRO_SUELTA)
    p.pata("d", BOLA["d"] + [-.02, .125, 0], c((0, 4), (.13, 0), (.32, 24), (.42, 24), (g, 16), (.58, 26), (.80, 24), (1.1, 4)), 0, abre=30)
    p.pata("i", BOLA["i"] + c((0, (.01, -.095, 0)), (.20, (.02, -.095, 0)), (.33, (.03, -.115, .055)), (.45, (.03, -.170, 0)), (.86, (.03, -.170, 0)), (.96, (.02, -.13, .025)), (1.06, (.01, -.095, 0)), (1.1, (.01, -.095, 0))), c((0, 0), (.20, 6), (.33, -8), (.45, 0), (1.1, 0)), abre=10)
    return p


def golpeado(f, t):
    """Se dobla para atrás con el golpe, se cubre con el brazo suelto y vuelve."""
    p, c = Pose(HUESOS), Ritmo(t)
    k, z = c((0, 0), (.09, 1), (.24, .45), (.37, -.10), (.5, 0)), c((0, 0), (.13, 1), (.28, .3), (.41, -.12), (.5, 0))
    tronco(p, .060 + .055 * c((0, 0), (.16, 1), (.5, 0)), 26 - 40 * k, -14 - 20 * k, 7 * k, .02 + .075 * k, cabeza=20)
    p.gira("cuello", -9 - 26 * z, 8 * z, 0).gira("cabeza", -11 - 22 * z, 10 * z, 12 * z)
    p.gira("mandibula", 12 + 26 * max(z, 0))
    arma(p, v3(-.215, .005, .50) + v3(-.09, .06, .12) * z, v3(.12, -1, .05) + v3(-.25, 0, .55) * z, (-1, 0, .2), (-.5, 1, .2))
    p.brazo("i", SUELTA + v3(-.03, .02, .22) * z, (-.7, .6, -.6))
    p.gira("mano_i", -35 - 30 * z, 0, 10)
    p.pata("d", BOLA["d"] + [-.02, .125, 0], 4 - 4 * max(k, 0), 0, abre=34)
    p.pata("i", BOLA["i"] + [.01, -.095, .022 * max(k, 0)], -14 * max(k, 0), abre=8)
    return p


def morir(f, t):
    """El golpe lo dobla para atrás, cae de espaldas en medio segundo y se afloja: los brazos y la cabeza llegan después que el lomo."""
    p, c = Pose(HUESOS), Ritmo(t)
    T_ = (0, .10, .24, .40, .50, .60, 1.0)
    k = lambda *v: ritmo(t, list(zip(T_, v)))
    p.corre("cadera", k(0, .01, .02, .03, .03, .03, .03), k(.02, .07, .13, .19, .20, .20, .20), -k(.06, .05, .17, .355, .395, .380, .395))
    p.gira("cadera", k(9, -14, -42, -78, -93, -88, -90), k(0, 3, 6, 8, 6, 6, 6), k(-6, 4, 12, 16, 16, 16, 16))
    p.gira("columna", k(8, -12, -10, 4, 6, 0, 1))
    p.gira("pecho", k(9, -16, -10, 6, 8, -2, 0), 0, k(-4, -12, -8, 0, 0, 0, 0))
    p.gira("cuello", c((0, -9), (.14, 20), (.36, 30), (.52, 0), (.62, 6), (.80, -2), (1, -2)))
    p.gira("cabeza", c((0, -11), (.14, 22), (.36, 26), (.54, -2), (.66, 6), (.84, -6), (1, -6)), 0, c((0, 0), (.24, 8), (.52, 30), (.80, 47), (1, 48)))
    p.gira("mandibula", k(12, 36, 38, 30, 36, 28, 26))
    p.brazo("i", c((0, SUELTA), (.12, (.30, -.24, .86)), (.28, (.36, -.10, .92)), (.44, (.39, .24, .50)), (.56, (.375, .46, .045)), (.66, (.370, .46, .075)), (.78, (.37, .47, .037)), (1, (.37, .47, .040))), c((0, (-.7, .6, -.6)), (.16, (-.7, .3, .2)), (.40, (-.6, -.2, .8)), (1, (-.6, -.2, .8))))
    p.gira("mano_i", c((0, -35), (.14, 40), (.36, 50), (.56, -20), (.68, 6), (.84, -5), (1, -5)))
    arma(p, c((0, (-.215, .005, .50)), (.12, (-.34, -.10, .72)), (.28, (-.39, .02, .70)), (.44, (-.38, .20, .26)), (.55, (-.350, .26, .036)), (.65, (-.350, .26, .058)), (.76, (-.350, .26, .032)), (1, (-.350, .26, .030))),
         c((0, (.12, -1, .05)), (.13, (-.2, -.8, .6)), (.28, (-.5, -.5, .75)), (.46, (-.75, -.6, .22)), (.56, (-.72, -.70, .02)), (1, (-.72, -.70, 0))), k((-1, 0, .2), (-1, 0, .3), (-.4, .4, .8), (0, .2, 1), (0, .1, 1), (0, .1, 1), (0, .1, 1)), c((0, (-.5, 1, .2)), (.16, (-.7, .4, .5)), (.40, (-.7, -.2, .7)), (1, (-.7, -.2, .7))))
    p.pata("d", BOLA["d"] + k((-.02, .125, 0), (-.03, .06, .0), (-.04, -.09, .08), (-.06, -.18, .15), (-.07, -.197, .117), (-.07, -.20, .107), (-.075, -.207, .100)), k(4, 0, -30, -55, -72, -76, -78), k(0, 0, -20, -45, -60, -62, -64), abre=k(34, 30, 30, 34, 40, 42, 42), rodilla=(-.35, -.4, 1))
    p.pata("i", BOLA["i"] + k((.01, -.095, 0), (.02, -.10, .05), (.04, -.18, .26), (.06, -.14, .32), (.07, -.07, .08), (.07, -.06, .0), (.07, -.06, .0)), k(0, -20, -40, -30, -6, 0, 0), k(0, -10, -30, -20, 0, 0, 0), abre=k(8, 12, 16, 20, 20, 20, 20), rodilla=(-.25, -.2, 1))
    return p


def morir_2(f, t):
    """Le dieron de atrás: se arquea, da un paso que no lo aguanta, cae de rodillas y de ahí de cara, con la concha para arriba y la lanza debajo de la mano."""
    p, c = Pose(HUESOS), Ritmo(t)
    p.corre("cadera", c((0, 0), (.5, .02), (1.1, .02)), c((0, .02), (.12, -.05), (.34, -.13), (.58, -.23), (1.1, -.24)), -c((0, .060), (.10, .045), (.34, .245), (.44, .262), (.60, .382), (.68, .366), (.80, .376), (1.1, .376)))
    p.gira("cadera", c((0, 9), (.10, -8), (.34, 12), (.46, 34), (.60, 88), (.70, 84), (.84, 87), (1.1, 87)), 0, c((0, -6), (.5, 8), (1.1, 8)))
    p.gira("columna", c((0, 8), (.10, -14), (.36, 4), (.50, 16), (.62, 2), (1.1, 2)))
    p.gira("pecho", c((0, 9), (.11, -20), (.36, 8), (.50, 18), (.63, -4), (.76, 1), (1.1, 1)), 0, c((0, -4), (.5, 6), (1.1, 6)))
    p.gira("cuello", c((0, -9), (.13, -34), (.40, 10), (.58, -30), (.68, -13), (1.1, -16)))
    p.gira("cabeza", c((0, -11), (.13, -36), (.42, 16), (.58, -32), (.70, -26), (1.1, -28)), 0, c((0, 0), (.45, 10), (.70, 52), (1.1, 56)))
    p.gira("mandibula", c((0, 12), (.12, 38), (.6, 26), (1.1, 22)))
    arma(p, c((0, (-.215, .005, .50)), (.13, (-.33, -.10, .72)), (.32, (-.31, -.36, .46)), (.52, (-.31, -.66, .14)), (.62, (-.31, -.70, .036)), (.70, (-.31, -.70, .050)), (.80, (-.31, -.70, .034)), (1.1, (-.31, -.70, .032))),
         c((0, (.12, -1, .05)), (.13, (-.2, -.9, .5)), (.34, (-.1, -1, .12)), (.62, (.22, -1, 0)), (1.1, (.22, -1, 0))), c((0, (-1, 0, .2)), (.40, (-.8, 0, .6)), (.62, (-.1, 0, 1)), (1.1, (-.1, 0, 1))), (-.8, .3, .5))
    p.brazo("i", c((0, SUELTA), (.13, (.32, -.22, .80)), (.34, (.24, -.46, .40)), (.48, (.24, -.58, .10)), (.62, (.30, -.56, .095)), (1.1, (.32, -.53, .088))), (-.8, .4, .6))
    p.gira("mano_i", c((0, -35), (.13, 20), (.46, -70), (.64, -30), (1.1, -14)))
    # las rodillas tocan a los 0,40 y las patas quedan estiradas atrás, con el empeine contra el suelo
    p.pata("d", BOLA["d"] + c((0, (-.02, .125, 0)), (.20, (-.02, .125, .01)), (.40, (-.02, .230, .070)), (.62, (-.04, .330, .035)), (1.1, (-.04, .335, .030))), c((0, 4), (.20, 40), (.40, 100), (.62, 140), (1.1, 142)), c((0, 0), (.20, 0), (.40, 90), (.62, 150), (1.1, 152)), abre=c((0, 34), (.5, 14), (1.1, 14)), rodilla=(-.25, -1, -.35))
    p.pata("i", BOLA["i"] + c((0, (.01, -.095, 0)), (.08, (.01, -.10, .02)), (.20, (.01, -.13, .0)), (.32, (.02, .02, .085)), (.44, (.02, .180, .060)), (.64, (.05, .30, .035)), (1.1, (.05, .305, .030))), c((0, 0), (.20, 6), (.32, 70), (.44, 104), (.64, 140), (1.1, 142)), c((0, 0), (.20, 0), (.32, 60), (.44, 96), (.64, 150), (1.1, 152)), abre=c((0, 8), (.5, 14), (1.1, 18)), rodilla=(-.25, -1, -.35))
    return p


MOVIMIENTOS = {"quieto-loop": (4.0, quieto), "guardia-loop": (1.4, guardia), "caminar-loop": (.8, caminar), "atacar_1": (.7, lanzazo), "atacar_2": (.8, hachazo), "golpeado": (.5, golpeado),
               "morir": (1.0, morir), "morir_2": (1.1, morir_2)}


def importa(V, N):
    return np.clip(.25 + .75 * (V[:, 2] > .86) + .5 * (np.abs(V[:, 0]) > .2) * (V[:, 2] < .54) + .4 * (V[:, 2] < .06), 0, 1)


def partes():
    m = esculpir()
    fino = m.sacar()
    print("arcilla:", len(fino["T"]), "triángulos", flush=True)
    cresta = lambda P: P[:, 2] > 9
    concha = lambda P: (m.cerca_de(P, 4).get("caparazon", np.ones(len(P))) < .004) & (P[:, 1] > .045)
    cuerpo = Parte("cuerpo", fino, pinta_cuerpo, (10300, 2950, 1000), masa=m, cartas=B.cartas_de(J, HUESOS, [(concha, "concha")]), imp=importa, grande=lambda P: P[:, 2] > .85)
    q = lanza()
    f = q.sacar()
    G = B._marco(LANZA, D0) @ B._marco(v3(0, 0, 1), v3(0, 1, 0)).T
    f["V"], f["N"] = f["V"] @ G.T + MD.puno, f["N"] @ G.T
    arma_ = Parte("lanza", f, pinta_lanza, (1300, 430, 150), masa=q, hueso="arma", cartas=lambda P, N: ((N @ G)[:, 1] > 0) * 1, dens=.8)
    arma_.mueve = (G, MD.puno)
    o = ojos()
    ojo = Parte("ojos", o, pinta_ojo, (len(o["T"]), 40, 20), hueso="cabeza", uv=True, dens=1.5, brilla=1.0, rayos=False)
    return [cuerpo, arma_, ojo]


if __name__ == "__main__":
    B.sacar("pfith", partes, HUESOS, MOVIMIENTOS, PASO, mete=(.22, .13, .11))
