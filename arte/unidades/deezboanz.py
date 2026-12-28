"""Deezboanz: un esqueleto alto y agazapado, con un cuerno que le nace de la coronilla, los ojos rojos en el fondo de las cuencas, una lanza hecha de un colmillo y una
rodela de tablas con púa. Hueso viejo, de tumba: grietas, tierra en los huecos y restos de tendón seco en las coyunturas. Manda su lámina (y arte/unidades/original.py deezboanz).
GPL-3.0-or-later. Parte de 7k-moderno."""
import math

import numpy as np

import escultura as S
import taller_unidad as T
from bipedo import Bipedo, Pose
from escultura import Arcilla, Parte, celdas, fractal, giro, lomos, mezcla, paso_suave, ruido
from mathutils import Matrix, Quaternion
from ritmo import Ritmo

I = lambda p: np.asarray(p, float) * (-1, 1, 1)
# ---------------------------------------------------------------- medidas, del lado izquierdo (+X). El soldado mide 0,85; éste, parado derecho, 1,35 y el cuerno
CADERA, RODILLA, TOBILLO = (.082, .0, .70), (.092, -.018, .375), (.10, .012, .058)
HOMBRO, CODO, MUNECA = (.158, .0, 1.065), (.186, .012, .80), (.196, -.008, .552)
PUNO = (.183, -.008, .474)                       # el eje de lo que empuña, a lo largo de Y
NUCA, QUIJADA, OJO = (0, .012, 1.170), (0, .0, 1.206), (.0305, -.057, 1.238)

HUESOS = {"cadera": ((0, .02, .76), None), "columna": ((0, .03, .80), "cadera"), "pecho": ((0, .045, .92), "columna"), "cuello": ((0, .035, 1.09), "pecho"),
          "cabeza": (NUCA, "cuello"), "mandibula": (QUIJADA, "cabeza"), "brasa": (OJO, "cabeza")}
for l, f in (("d", I), ("i", np.array)):
    HUESOS |= {f"clavicula_{l}": (tuple(f((.02, -.03, 1.08))), "pecho"), f"brazo_{l}": (tuple(f(HOMBRO)), f"clavicula_{l}"), f"antebrazo_{l}": (tuple(f(CODO)), f"brazo_{l}"),
               f"mano_{l}": (tuple(f(MUNECA)), f"antebrazo_{l}"), f"muslo_{l}": (tuple(f(CADERA)), "cadera"), f"pierna_{l}": (tuple(f(RODILLA)), f"muslo_{l}"),
               f"pie_{l}": (tuple(f(TOBILLO)), f"pierna_{l}")}
HUESOS |= {"lanza": (tuple(I(PUNO)), "mano_d"), "escudo": (PUNO, "mano_i")}

COYUNTURAS = np.array([CADERA, RODILLA, TOBILLO, HOMBRO, CODO, MUNECA, (.045, .012, 1.205), (.02, .05, 1.085), (.0, .05, .90), (.045, .03, .79)])


# ---------------------------------------------------------------- de qué es
def hueso(P, N, cav, ao, claro=1.0):
    g, m = fractal(P, 11, 4, 1), fractal(P, 34, 4, 5)
    c = mezcla((.47, .45, .395), (.66, .635, .565), paso_suave(-.35, .4, g))
    c = mezcla(c, (.33, .265, .185), .70 * paso_suave(.0, .5, fractal(P, 10, 3, 21)))                  # manchas pardas de haber estado enterrado
    c = mezcla(c, (.80, .78, .71), .75 * paso_suave(.34, .66, cav))                                 # el lomo, gastado
    grieta = paso_suave(.955, .99, lomos(P, (15, 15, 9), 2, 11)) * paso_suave(-.2, .25, ruido(P, 9, 4))
    tierra = np.clip(paso_suave(.06, -.24, cav) * .85 + paso_suave(.62, .15, ao) * .9, 0, 1) * (.75 + .25 * m)
    c = mezcla(c, (.135, .095, .062), np.clip(tierra, 0, .93))
    c = mezcla(c, (.09, .065, .045), grieta * .9)
    # tendón seco, pegado en las coyunturas
    A = P * (np.sign(P[:, :1]) * [1, 0, 0] + [0, 1, 1])
    d = np.sqrt(((A[:, None] - COYUNTURAS) ** 2).sum(-1)).min(1)
    fibra = ruido(P, (95, 95, 22), 8)
    ten = paso_suave(.040, .016, d + .020 * fractal(P, 30, 3, 9))
    c = mezcla(c, mezcla((.235, .085, .055), (.42, .20, .13), paso_suave(-.4, .5, fibra)), ten * .70)
    rug = .74 - .16 * paso_suave(.34, .66, cav) + .15 * tierra - .2 * ten

    def alto(Q):
        poro = paso_suave(.42, .75, ruido(Q, 210, 2)) * paso_suave(-.1, .4, ruido(Q, 24, 6))
        gr = paso_suave(.955, .99, lomos(Q, (15, 15, 9), 2, 11)) * paso_suave(-.2, .25, ruido(Q, 9, 4))
        return -.0016 * poro - .0020 * gr + .0011 * fractal(Q, 80, 3, 3)
    return dict(color=np.clip(c * claro, 0, 1), rug=rug, alto=alto)


def craneo_(P, N, cav, ao):
    r = hueso(P, N, cav, ao)
    A = np.abs(P) * [1, 0, 0] + P * [0, 1, 1]
    # el cuerno: córneo, oscuro abajo y pulido en la punta
    q = paso_suave(1.335, 1.375, P[:, 2] + .012 * fractal(P, 30, 3, 2)) * (P[:, 1] > -.06)
    veta = ruido(P, (60, 60, 14), 3)
    c = mezcla(mezcla((.20, .165, .13), (.42, .36, .28), paso_suave(-.5, .6, veta)), (.74, .69, .60), paso_suave(1.42, 1.53, P[:, 2]))
    r["color"] = mezcla(r["color"], c * (.55 + .45 * ao[:, None]), q)
    r["rug"] = np.where(q > .5, .42, r["rug"])
    d = np.sqrt(((A - OJO) ** 2).sum(1))
    r["color"] = mezcla(r["color"], (.03, .015, .01), paso_suave(.036, .024, d) * .96)           # el fondo de la cuenca
    dientes = (P[:, 1] < -.05) & (P[:, 2] < 1.170)
    r["color"] = mezcla(r["color"], mezcla((.76, .67, .47), (.26, .16, .09), paso_suave(1.150, 1.172, P[:, 2])) * (.5 + .5 * ao[:, None]), (P[:, 1] < -.05) * paso_suave(1.182, 1.168, P[:, 2]))
    r["rug"] = np.where(dientes, .38, r["rug"])
    return r


def quijada_(P, N, cav, ao):
    r = hueso(P, N, cav, ao)
    dientes = (P[:, 1] < -.045) & (P[:, 2] > 1.146)
    r["color"] = mezcla(r["color"], mezcla((.74, .65, .45), (.24, .15, .08), paso_suave(1.160, 1.145, P[:, 2])) * (.5 + .5 * ao[:, None]), (P[:, 1] < -.045) * paso_suave(1.136, 1.147, P[:, 2]))
    r["rug"] = np.where(dientes, .38, r["rug"])
    return r


def ojo_(P, N, cav, ao):
    return dict(color=mezcla((1.0, .20, .05), (.80, .012, .0), paso_suave(-.004, .006, np.abs(P[:, 0] - OJO[0]) + np.abs(P[:, 2] - OJO[2]) - .004)), brilla=1.0, rug=.4)


def colmillo_(P, N, cav, ao):
    """La lanza: marfil viejo, con vetas a lo largo, la canaleta oscura, y el mango envuelto en tripa."""
    x, y, z = P[:, 0] + PUNO[0], P[:, 1] - PUNO[1], P[:, 2] - PUNO[2]
    ang = np.arctan2(z, x)
    veta = ruido(np.stack([np.cos(ang) * 5, y * 7, np.sin(ang) * 5], 1), 2.4, 2)
    c = mezcla((.64, .52, .34), (.86, .79, .62), paso_suave(-.5, .5, veta))
    c = mezcla(c, (.90, .87, .78), paso_suave(-.45, -.74, y))
    c = mezcla(c, (.40, .27, .15), .6 * paso_suave(-.22, -.05, y + .06 * fractal(P, 18, 3)))
    c = mezcla(c, (.16, .10, .06), np.clip(paso_suave(.20, -.05, cav) + paso_suave(.55, .2, ao) * .7, 0, .9))
    c = mezcla(c, (.20, .035, .02), .75 * paso_suave(.12, .5, fractal(P * (1, .5, 1), 16, 4, 6)) * paso_suave(-.35, -.6, y))      # sangre seca
    mango = (y > -.042) & (y < .065)
    vuelta = np.sin(y * 420 + ang)
    c = np.where(mango[:, None], mezcla((.10, .06, .04), (.30, .19, .12), paso_suave(-.6, .7, vuelta)), c)
    return dict(color=c, rug=np.where(mango, .8, .40), alto=lambda Q: .0006 * ruido(Q, (90, 9, 90), 3) + .0012 * np.sin((Q[:, 1] - PUNO[1]) * 420) * ((Q[:, 1] > -.05) & (Q[:, 1] < .057)))


DISCO, RADIO = .246, .205                        # a qué X va la rodela, y cuánto mide


def rodela_(P, N, cav, ao):
    x, y, z = P[:, 0] - DISCO, P[:, 1] - PUNO[1], P[:, 2] - PUNO[2]
    r = np.hypot(y, z)
    tabla = np.floor(y / .058 + .5)
    tono = _azar_de(tabla)
    veta = ruido(P * (1, 1, .16) + np.stack([tabla * .3, tabla * 0, tabla * .7], 1), 75, 3) * .6 + ruido(P * (1, 1, .1), 190, 5) * .4
    c = mezcla((.17, .085, .045), (.40, .225, .12), np.clip(.5 + .7 * veta + .25 * tono, 0, 1))
    junta = paso_suave(.0045, .0015, np.abs((y / .058 + .5) % 1 - .5 - .5 + 1 * (((y / .058 + .5) % 1) < .5)) * .058)
    c = mezcla(c, (.035, .02, .012), junta * .95)
    borde = r > RADIO - .022
    ang = np.arctan2(z, y)
    trenza = np.sin(ang * 46 + x * 260) * .5 + .5
    c = np.where(borde[:, None], mezcla((.055, .032, .02), (.215, .125, .07), trenza * (.6 + .4 * veta)), c)
    metal = (r < .046) & (x > 0)
    oxido = paso_suave(-.15, .4, fractal(P, 38, 4, 7))
    c = np.where(metal[:, None], mezcla((.56, .55, .53), (.23, .12, .065), oxido * .75), c)
    c = mezcla(c, (.05, .035, .025), np.clip(paso_suave(.7, .25, ao) * .7 + paso_suave(.1, -.1, cav) * .6, 0, .9))
    return dict(color=c, rug=np.where(metal, .42 + .35 * oxido, .78), metal=np.where(metal, .85 - .7 * oxido, 0),
                alto=lambda Q: .0009 * ruido(Q * (1, 1, .16), 75, 3) * (np.hypot(Q[:, 1] - PUNO[1], Q[:, 2] - PUNO[2]) < RADIO - .022))


def _azar_de(n):
    return np.modf(np.abs(np.sin(n * 12.9898 + 4.1) * 43758.5453))[0] * 2 - 1


# ---------------------------------------------------------------- las piezas
def cuarteado(a, c=.0028):
    return a.relieve(lambda P: c * .55 * fractal(P, 26, 3, 2) - c * paso_suave(.95, .995, lomos(P, (13, 13, 8), 2, 11)))


def craneo():
    a = Arcilla((-.095, -.135, 1.135), (.095, .165, 1.575), .0021)
    a.bola((0, .022, 1.272), (.073, .090, .074)).bola((0, -.028, 1.285), (.060, .052, .052), .03)
    a.bola((0, -.062, 1.200), (.033, .036, .032), .022)                                              # donde van los dientes
    for f in (1, -1):
        a.curva([(f * .066, -.040, 1.258), (f * .046, -.079, 1.268), (f * .022, -.088, 1.259), (0, -.083, 1.252)], [.009, .0125, .0125, .009], .012)      # el ceño, fruncido
        a.bola((f * .047, -.064, 1.215), (.021, .017, .014), .016)
        a.curva([(f * .050, -.058, 1.214), (f * .073, -.026, 1.218), (f * .075, .006, 1.224), (f * .066, .030, 1.226)], [.011, .0068, .006, .008], .007, chato=((1, 0, 0), .7))
        a.palo((f * .034, -.082, 1.176), (f * .040, -.066, 1.212), .009, .010, .012)
        a.bola((f * .055, .03, 1.206), (.013, .020, .024), .014)
    a.palo((0, -.086, 1.250), (0, -.101, 1.226), .0085, .0062, .008)
    for f in (1, -1):
        a.bola((f * .032, -.092, 1.2385), (.0240, .046, .0195), .006, giro(0, f * 20, 0), saca=True)         # las cuencas, caídas para afuera
        a.bola((f * .0075, -.108, 1.2045), (.0072, .032, .0150), .003, giro(0, f * 16, 0), saca=True)
        a.bola((f * .094, -.026, 1.246), (.026, .036, .030), .022, saca=True)
        a.bola((f * .040, -.070, 1.196), (.010, .010, .010), .008, saca=True)
    azar = np.random.RandomState(5)
    for i in range(12):
        t = (i - 5.5) / 5.5 * 1.28
        c = np.array((.0335 * math.sin(t), -.058 - .0335 * math.cos(t), 0))
        l, g = azar.uniform(.021, .028) + (.012 if i in (3, 8) else 0), .0046 if i not in (3, 8) else .0052
        if i == 6:
            l *= .45                                                                                # uno roto
        e = np.array((math.sin(t), -math.cos(t), 0))
        a.curva([(*(c - e * .002)[:2], 1.184), (*(c + e * .003)[:2], 1.176), (*(c + e * .001)[:2], 1.180 - l)], [g * .9, g, g * .42], .002)
    # el cuerno
    p = [(0, .004, 1.325), (0, .016, 1.375), (0, .044, 1.440), (0, .086, 1.500), (0, .140, 1.545)]
    a.curva(p, [.040, .029, .0215, .0125, .002], .020, tramos=16)

    def surcos(P):
        t = np.clip((P[:, 2] - 1.345) / .19, 0, 1)
        an = np.arctan2(P[:, 0], P[:, 1] - np.interp(P[:, 2], [q[2] for q in p], [q[1] for q in p]))
        return paso_suave(1.342, 1.372, P[:, 2]) * (.0016 * np.sin(P[:, 2] * 420 + .8 * np.sin(an)) + .0014 * np.sin(an * 7 + 3 * ruido(P, 9))) * (1 - t * .8)
    a.relieve(surcos)
    return cuarteado(a, .0020)


def quijada():
    a = Arcilla((-.085, -.125, 1.09), (.085, .035, 1.235), .0021)
    a.curva([(-.060, -.008, 1.142), (-.047, -.052, 1.132), (-.022, -.086, 1.125), (0, -.094, 1.122), (.022, -.086, 1.125), (.047, -.052, 1.132), (.060, -.008, 1.142)],
            [.0105, .0112, .0118, .0128, .0118, .0112, .0105], tramos=18, chato=((0, 0, 1), 1.3))
    a.bola((0, -.099, 1.115), (.020, .010, .013), .012)
    for f in (1, -1):
        a.curva([(f * .060, -.008, 1.142), (f * .063, .008, 1.165), (f * .062, .006, 1.208)], [.0115, .0105, .0075], .008, chato=((1, 0, 0), .6))
        a.curva([(f * .062, -.004, 1.170), (f * .061, -.020, 1.205)], [.009, .0045], .006, chato=((1, 0, 0), .6))
    azar = np.random.RandomState(9)
    for i in range(12):
        t = (i - 5.5) / 5.5 * 1.25
        c, e = np.array((.0305 * math.sin(t), -.057 - .0305 * math.cos(t))), np.array((math.sin(t), -math.cos(t)))
        l = azar.uniform(.023, .030) + (.010 if i in (2, 9) else 0)
        a.curva([(*c, 1.133), (*(c + e * .002), 1.142), (*(c - e * .001), 1.140 + l)], [.0044, .0046, .0018], .002)
    return cuarteado(a, .0018)


def ojo():
    return Arcilla((OJO[0] - .018, OJO[1] - .018, OJO[2] - .018), (OJO[0] + .018, OJO[1] + .018, OJO[2] + .018), .0014).bola(OJO, .0092)


def vertebra(a, c, atras, r, lomo, ala):
    """c: el medio del cuerpo; atras: cuánto y hacia dónde la púa."""
    c = np.asarray(c, float)
    a.palo(c - (0, 0, r * .52), c + (0, 0, r * .52), r, r, .003, chato=((0, 1, 0), .85))
    a.aro(c, (0, 0, 1), r * 1.02, r * .16, .004, saca=True)
    a.curva([c + (0, r * .8, 0), c + (0, r * .8 + lomo * .55, atras * .4), c + (0, r * .8 + lomo, atras)], [r * .5, r * .34, r * .27], .006, chato=((1, 0, 0), .75))
    for f in (1, -1):
        a.palo(c + (f * r * .5, r * .7, 0), c + (f * ala, r * 1.3, r * .3), r * .40, r * .24, .006)


COSTILLAS = [(1.082, .070, .052), (1.060, .094, .068), (1.034, .110, .076), (1.006, .120, .080), (.978, .125, .081), (.950, .125, .079), (.922, .119, .074), (.896, .108, .064)]


def lomo_y(z):
    return float(np.interp(z, [.76, .84, .92, 1.00, 1.08, 1.17], [.036, .030, .046, .062, .052, .018]))


def torax():
    a = Arcilla((-.150, -.115, .815), (.150, .145, 1.125), .0025)
    zs = [z + .006 for z, _, _ in COSTILLAS]
    for z in zs:
        vertebra(a, (0, lomo_y(z), z), -.020, .0185, .040, .034)
    for i, (z, w, fondo) in enumerate(COSTILLAS):
        y = lomo_y(z)
        for f in (1, -1):
            if i == 5 and f == -1:                # una costilla rota
                a.curva([(f * .014, y, z), (f * w * .55, y + .034, z + .004), (f * w * .97, y - .012, z - .014), (f * w * 1.02, -.012, z - .028)], [.0085, .0085, .0082, .0045], .004, tramos=10, chato=((0, 0, 1), 1.35))
                continue
            cae = .022 + .006 * i
            pts = [(f * .014, y, z), (f * w * .55, y + .034, z + .004), (f * w * .97, y - .012, z - cae * .55), (f * w, -.018, z - cae), (f * w * .74, -fondo * .86, z - cae * 1.45)]
            rs = [.0085, .0085, .0082, .0080, .0074]
            if i < 6:
                pts.append((f * .016, -.080 - .012 * (i / 5), max(z - cae * 1.45 + .010 * (i - 1), .958 - .002 * i) if i else z - .030))
                rs.append(.0068)
            else:
                pts[-1] = (f * w * .62, -fondo * .84, z - cae * 1.3)
                rs[-1] = .0045
            a.curva(pts, rs, .004, tramos=18, chato=((0, 0, 1), 1.35))
    a.curva([(0, -.070, 1.076), (0, -.083, 1.035), (0, -.092, .990), (0, -.093, .950)], [.0175, .0125, .0145, .0100], .008, chato=((0, 1, 0), .55))
    a.curva([(0, -.093, .952), (0, -.090, .925)], [.008, .0035], .004, chato=((0, 1, 0), .6))
    return cuarteado(a, .0018)


def cuello():
    a = Arcilla((-.05, -.03, 1.085), (.05, .095, 1.195), .0021)
    for z in (1.108, 1.130, 1.152, 1.174):
        vertebra(a, (0, lomo_y(z), z), -.008, .0155, .024, .026)
    return cuarteado(a, .0016)


def lumbares():
    a = Arcilla((-.065, -.02, .775), (.065, .115, .905), .0023)
    for z in (.805, .840, .874):
        vertebra(a, (0, lomo_y(z), z), -.004, .0225, .036, .044)
    return cuarteado(a, .0018)


def pelvis():
    a = Arcilla((-.135, -.075, .625), (.135, .105, .860), .0025)
    a.curva([(0, .040, .792), (0, .058, .752), (0, .062, .706), (0, .046, .674)], [.030, .024, .014, .006], chato=((0, 1, 0), .65))
    for f in (1, -1):
        a.bola((f * .072, .014, .790), (.054, .013, .052), .014, giro(-12, f * 14, f * 38))                             # el ala
        a.curva([(f * .030, .058, .808), (f * .062, .046, .838), (f * .102, .000, .832), (f * .114, -.034, .800)], [.010, .0105, .0105, .0085], .010)      # la cresta
        a.curva([(f * .100, -.024, .790), (f * .088, -.012, .745), (f * .078, -.004, .712)], [.012, .018, .024], .014)
        a.curva([(f * .078, -.004, .705), (f * .052, -.032, .708), (f * .010, -.040, .706)], [.018, .0105, .0125], .010)
        a.curva([(f * .078, .012, .700), (f * .062, .026, .664), (f * .048, .012, .640), (f * .028, -.018, .668), (f * .012, -.038, .698)], [.017, .0135, .0135, .0085, .0100], .008)
        a.curva([(f * .026, .056, .770), (f * .060, .036, .752), (f * .080, .012, .724)], [.016, .013, .017], .012)
        a.bola((f * .088, -.036, .800), (.030, .026, .032), .02, saca=True)
        a.bola((f * .102, .000, .700), .0215, .004, saca=True)
    return cuarteado(a)


def omoplato():
    a = Arcilla((.005, -.075, .950), (.195, .110, 1.115), .0023)
    a.curva([(.016, -.074, 1.078), (.055, -.082, 1.088), (.105, -.052, 1.098), (.150, -.012, 1.092)], [.0115, .0082, .0080, .0098], chato=((0, 0, 1), .85))
    g = giro(-10, 0, 24)
    a.bola((.098, .078, 1.020), (.036, .0085, .056), 0, g).bola((.088, .076, .985), (.022, .0075, .034), .012, g)
    a.curva([(.066, .088, 1.040), (.105, .084, 1.062), (.142, .050, 1.090), (.156, .008, 1.095)], [.006, .0088, .0088, .0112], .006)
    a.bola((.132, .032, 1.064), (.017, .016, .020), .012).bola((.150, .006, 1.066), (.015, .018, .020), .010, saca=True)
    a.curva([(.122, .035, 1.080), (.132, -.004, 1.080)], [.008, .0068], .006)
    return cuarteado(a, .0018)


def humero():
    a = Arcilla((.120, -.045, .770), (.235, .050, 1.105), .0023)
    a.bola((.157, .0, 1.064), (.0215, .0205, .0215)).bola((.174, -.004, 1.056), (.0135, .0165, .0200), .010)
    a.curva([(.166, .0, 1.048), (.171, .002, .990), (.180, .008, .900), (.186, .011, .822)], [.0190, .0135, .0118, .0145], .010, tramos=12)
    a.palo((.164, .010, .806), (.210, .010, .808), .0135, .0125, .012).bola((.158, .012, .820), (.009, .010, .013), .008)
    a.bola((.186, .026, .816), (.011, .010, .010), .006, saca=True)
    return cuarteado(a)


def antebrazo():
    a = Arcilla((.145, -.050, .530), (.240, .055, .835), .0022)
    a.curva([(.178, .026, .822), (.176, .024, .792), (.172, .022, .700), (.176, .004, .575)], [.0125, .0135, .0088, .0068], tramos=12)             # cúbito
    a.bola((.180, .006, .790), (.010, .010, .010), .008)
    a.curva([(.202, .004, .790), (.204, .004, .765), (.212, -.004, .680), (.204, -.010, .575)], [.0128, .0082, .0090, .0145], tramos=12)
    a.bola((.200, -.009, .566), (.017, .015, .011), .008)
    return cuarteado(a, .0020)


def mano():
    a = Arcilla((.140, -.070, .425), (.235, .060, .565), .0019)
    a.bola((.198, -.018, .546), (.011, .012, .010)).bola((.198, .004, .545), (.011, .012, .010), .003).bola((.199, -.009, .533), (.010, .020, .009), .004)
    for i, y in enumerate((-.040, -.018, .004, .025)):
        o = (.004, 0, .001, .006)[i]
        a.curva([(.200, -.009 + (y + .008) * .55, .530), (.207, y, .500 + o * .5)], [.0066, .0076], .003, tramos=4)
        a.bola((.208, y, .496 + o * .5), .0088, .002)
        a.palo((.208, y, .493 + o * .5), (.200, y - .001, .456 + o), .0066, .0072, .002)
        a.palo((.199, y - .001, .452 + o), (.174, y, .446 + o), .0070, .0062, .002)
        a.palo((.171, y, .447 + o), (.160, y + .001, .466 + o), .0062, .0028, .002)
    a.curva([(.196, -.030, .530), (.180, -.050, .505), (.166, -.040, .486), (.160, -.022, .492)], [.0072, .0076, .0066, .0030], .002, tramos=8)
    return cuarteado(a, .0014)


def femur():
    a = Arcilla((.040, -.060, .335), (.150, .050, .745), .0024)
    a.bola((.086, .0, .700), .0215).palo((.088, 0, .698), (.114, .002, .688), .0145, .0165, .006).bola((.120, .004, .698), (.0145, .0175, .0220), .010)
    a.curva([(.116, .002, .680), (.111, -.010, .590), (.102, -.022, .490), (.094, -.018, .405)], [.0190, .0150, .0140, .0175], .010, tramos=14)
    for f in (1, -1):
        a.bola((.092 + f * .0165, -.008, .386), (.0165, .0235, .0195), .008)
    a.bola((.093, -.046, .392), (.0150, .0085, .0165), .003)
    return cuarteado(a)


def tibia():
    a = Arcilla((.045, -.060, .035), (.150, .050, .395), .0024)
    a.bola((.092, -.008, .353), (.0310, .0225, .0125)).curva([(.092, -.012, .345), (.092, -.018, .290), (.093, -.012, .190), (.094, .004, .092)], [.0220, .0150, .0120, .0145], .010, tramos=12)
    a.bola((.093, -.032, .325), (.009, .008, .015), .010)
    a.bola((.092, .008, .074), (.0185, .0175, .0135), .008).bola((.079, .008, .062), (.0085, .0115, .0140), .006)
    a.curva([(.122, .004, .345), (.124, .010, .240), (.119, .014, .130), (.115, .014, .062)], [.0110, .0068, .0066, .0098], .003, tramos=10)
    return cuarteado(a)


def pie():
    a = Arcilla((.040, -.170, -.006), (.175, .070, .085), .0021)
    a.bola((.098, .010, .050), (.0195, .0235, .0155)).curva([(.099, .012, .034), (.100, .048, .022)], [.0165, .0185], .010)
    a.bola((.090, -.020, .042), (.0175, .0170, .0140), .006).bola((.112, -.020, .034), (.0150, .0180, .0125), .006).bola((.098, -.040, .037), (.0220, .0120, .0125), .006)
    for i in range(5):
        x0, x1 = .080 + i * .0098, .066 + i * .0185
        y1, r = (-.092, -.100, -.096, -.088, -.076)[i], (.0098, .0074, .0070, .0068, .0070)[i]
        a.curva([(x0, -.046, .034), ((x0 + x1) / 2, (y1 - .046) / 2, .028), (x1, y1, .013)], [r * .9, r * .8, r * 1.1], .002, tramos=6)
        l = (.050, .048, .044, .040, .034)[i]
        a.curva([(x1, y1, .013), (x1 + .002 * (i - 1), y1 - l * .45, .020), (x1 + .003 * (i - 1), y1 - l * .8, .012), (x1 + .003 * (i - 1), y1 - l * 1.12, .003)], [r * 1.0, r * .78, r * .72, r * .25], .001, tramos=8)
    return cuarteado(a, .0016)


def lanza():
    x, y, z = I(PUNO)
    a = Arcilla((x - .072, y - .80, z - .072), (x + .072, y + .125, z + .072), .0029)
    a.palo((x, y - .06, z), (x, y + .075, z), .0135)
    a.bola((x, y + .092, z), .0245, .006)
    n = 14
    t = np.linspace(0, 1, n)
    a.curva([(x + .010 * math.sin(q * 5) * q, y - .055 - .725 * q, z + .020 * q * q) for q in t], [.0555 * (1 - q) ** .82 + .0022 for q in t], .004, tramos=26)
    a.aro((x, y - .058, z), (0, 1, 0), .050, .0125, .006).bola((x, y - .040, z), (.052, .016, .052), .008)

    def canaleta(P):
        q = np.clip((y - .055 - P[:, 1]) / .725, 0, 1)
        an = np.arctan2(P[:, 2] - z, P[:, 0] - x)
        s = np.sin(an * 2 + q * 17)
        return ((-.0075 * paso_suave(.55, 1, s) + .0016 * np.sin(an * 9 + q * 17 + 2 * ruido(P, 10))) * (1 - q) ** .7 - .003 * paso_suave(.93, .99, lomos(P, (9, 4, 9), 2, 3))) * (P[:, 1] < y - .078)
    return a.relieve(canaleta)


def rodela():
    x, y, z = DISCO, PUNO[1], PUNO[2]
    a = Arcilla((.165, y - .235, z - .235), (.375, y + .235, z + .235), .0032)

    def disco(P):
        r = np.hypot(P[..., 1] - y, P[..., 2] - z)
        h = x + .022 * (1 - (r / RADIO) ** 2)
        q = np.stack([np.abs(P[..., 0] - h) - .0085, r - RADIO], -1)
        return np.sqrt((np.maximum(q, 0) ** 2).sum(-1)) + np.minimum(q.max(-1), 0)
    a.pone(disco, (x - .03, y - RADIO, z - RADIO), (x + .05, y + RADIO, z + RADIO))

    def tablas(P):
        q = P[:, 1] - y
        r = np.hypot(q, P[:, 2] - z)
        u = np.abs((q / .058 + .5) % 1 - .0)
        d = np.minimum(u, 1 - u) * .058
        return (-.0065 * paso_suave(.0050, .0, d) + .0030 * _azar_de(np.floor(q / .058 + .5)) + .0012 * ruido(P * (1, 1, .15), 60, 3)) * (r < RADIO - .02)
    a.relieve(tablas)
    a.aro((x, y, z), (1, 0, 0), RADIO - .006, .0175, .003)
    a.relieve(lambda P: .0026 * np.sin(np.arctan2(P[:, 2] - z, P[:, 1] - y) * 46 + P[:, 0] * 260) * (np.hypot(P[:, 1] - y, P[:, 2] - z) > RADIO - .026))
    a.bola((x + .022, y, z), (.020, .046, .046), .003).curva([(x + .030, y, z), (x + .062, y, z), (x + .108, y, z)], [.026, .0165, .002], .012, tramos=8)
    for i in range(6):
        t = i / 6 * 2 * math.pi
        a.bola((x + .0325, y + .037 * math.cos(t), z + .037 * math.sin(t)), .0055, .001)
    # un pedazo que le sacaron de un hachazo
    a.caja((x, y - .165, z + .165), (.05, .030, .008), .002, .002, giro(-48, 0, 0), saca=True)
    # el travesaño que agarra la mano, y sus dos topes
    a.palo((PUNO[0], y - .075, z), (PUNO[0], y + .075, z), .0098)
    for f in (1, -1):
        a.palo((PUNO[0], y + f * .072, z), (x + .012, y + f * .076, z), .0110, .0135, .005)
    return a


def torax_lejos():
    """Con tan pocos triángulos el tórax esculpido se cerraba como una coraza: cinco pares de costillas de cinta, el espinazo y el esternón."""
    ms = [S.cinta([(0, lomo_y(z) + .008, z) for z in (.885, .985, 1.09)], [(0, 1, 0)] * 3, .024, .020), S.cinta([(0, -.068, 1.078), (0, -.094, .945)], [(0, -1, 0)] * 2, .017, .010)]
    for i in (0, 2, 3, 5, 7):
        z, w, fondo = COSTILLAS[i]
        cae = .022 + .006 * i
        for f in (1, -1):
            p = [(f * .012, lomo_y(z), z), (f * w * .80, .062, z - .004), (f * w, -.018, z - cae), (f * .020 if i < 6 else f * w * .62, -.082, z - cae * 1.4)]
            ms.append(S.cinta(p, [(f * .2, 1, 0), (f, .8, 0), (f, -.1, 0), (f * .5, -1, 0)], .0125, .007))
    return S.juntas(ms)


def rodela_lisa():
    x, y, z = DISCO, PUNO[1], PUNO[2]
    a = Arcilla((.165, y - .235, z - .235), (.375, y + .235, z + .235), .005)
    a.palo((x - .006, y, z), (x + .020, y, z), RADIO - .012, RADIO - .040).aro((x, y, z), (1, 0, 0), RADIO - .008, .017, .01)
    a.pone(lambda P: np.maximum(np.abs(P[..., 0] - x - .004) - .016, np.hypot(P[..., 1] - y, P[..., 2] - z) - RADIO), (x - .03, y - RADIO, z - RADIO), (x + .03, y + RADIO, z + RADIO), saca=False)
    a.pone(lambda P: P[..., 0] - x + .016, (.17, y - .23, z - .23), (x - .010, y + .23, z + .23), saca=True)
    a.pone(lambda P: x + .024 - P[..., 0], (x + .012, y - .23, z - .23), (.37, y + .23, z + .23), saca=True)
    return a.curva([(x + .02, y, z), (x + .062, y, z), (x + .108, y, z)], [.046, .0165, .002], tramos=8)


PARTES = [
    Parte("craneo", craneo(), "cabeza", craneo_, 1800, nitido=1.75, cortes=7, minimo=130),
    Parte("quijada", quijada(), "mandibula", quijada_, 560, nitido=1.6, cortes=6, minimo=34),
    Parte("ojo", ojo(), "brasa", ojo_, 60, espejo="brasa", nitido=.9, cortes=2, minimo=8),
    Parte("torax", torax(), "pecho", hueso, 2200, nitido=1.0, cortes=9, minimo=200, lejos=torax_lejos()),
    Parte("cuello", cuello(), "cuello", hueso, 330, nitido=1.0, cortes=5, minimo=18),
    Parte("lumbares", lumbares(), "columna", hueso, 330, cortes=5, minimo=24),
    Parte("pelvis", pelvis(), "cadera", hueso, 760, cortes=5, minimo=50),
    Parte("omoplato", omoplato(), "clavicula_i", hueso, 330, "clavicula_d", cortes=6, minimo=22),
    Parte("humero", humero(), "brazo_i", hueso, 230, "brazo_d", minimo=16),
    Parte("antebrazo", antebrazo(), "antebrazo_i", hueso, 280, "antebrazo_d", minimo=20),
    Parte("mano", mano(), "mano_i", hueso, 520, "mano_d", cortes=5, minimo=22),
    Parte("femur", femur(), "muslo_i", hueso, 270, "muslo_d", minimo=18),
    Parte("tibia", tibia(), "pierna_i", hueso, 270, "pierna_d", minimo=20),
    Parte("pie", pie(), "pie_i", hueso, 420, "pie_d", cortes=4, minimo=22),
    Parte("lanza", lanza(), "lanza", colmillo_, 420, nitido=1.0, minimo=40, aparte=True, peso=1.2),
    Parte("rodela", rodela(), "escudo", rodela_, 760, nitido=1.0, cortes=3, minimo=70, aparte=True, peso=1.5, lejos=rodela_lisa(), lejos_desde=2)]

# ---------------------------------------------------------------- cómo se mueve
B = Bipedo(HUESOS)
PASO, APOYO = 1.0, .60
_s = lambda x: math.sin(2 * math.pi * x)
_c = lambda x: math.cos(2 * math.pi * x)


def agazapado(q, baja=.105, inclina=20, mira=-32, tuerce=0, y=.03, x=0, cabeza=(0, 0)):
    """El tronco: doblado para adelante, la cabeza adelantada y la vista al frente."""
    q.va("cadera", (x, y, -baja), (inclina * .55, 0, tuerce * .4))
    q.gira("columna", inclina * .30, 0, tuerce * .3)
    q.gira("pecho", inclina * .55, 0, tuerce * .6)
    q.gira("cuello", inclina * .55, 0, -tuerce * .4 + cabeza[0] * .4)
    q.gira("cabeza", mira - inclina * .30, cabeza[1], -tuerce * .8 + cabeza[0] * .6)


def armado(q, der, punta, izq, cara, codo_d=(-1, .7, -.1), codo_i=(1, .8, -.2)):
    q.brazo("d", der, codo_d, ((0, -1, 0), punta, (0, 0, 1), (.25, 0, 1)))
    q.brazo("i", izq, codo_i, ((1, 0, 0), cara, (0, 0, 1), (0, 0, 1)))


def quieto(f, t):
    q = B.pose()
    r = _s(f)
    agazapado(q, .130 + .010 * r, 27 + 2.0 * r, -36 - 1.5 * r, tuerce=4 * _s(f + .15), x=.012 * _s(f + .1), cabeza=(15 * max(0, _s(f)) ** 3 - 17 * max(0, -_s(f)) ** 3, 5 * _s(2 * f + .2)))
    q.gira("mandibula", 3 + 9 * max(0, _s(3 * f)) ** 2 + 2 * r)
    q.gira("clavicula_d", 0, 3 * r, 0)
    q.gira("clavicula_i", 0, -3 * r, 0)
    q.pierna("d", (-.045, .11, 0), 0, 24, (.35, -1, 0))
    q.pierna("i", (.050, -.10, 0), 0, 14, (.30, -1, 0))
    armado(q, (-.335, -.055 + .010 * r, .615 + .012 * r), (.05, -1, -.30 + .05 * r), (.265, -.290, .720 + .014 * _s(f + .1)), (.50, -1, .12 + .03 * r))
    return q.sale()


def caminar(f, t):
    q = B.pose()
    agazapado(q, .118 + .022 * _c(2 * f + .1), 27 + 2 * _s(2 * f), -36, tuerce=11 * _s(f + .05), x=.020 * _s(f + .30), cabeza=(6 * _s(f), 4 * _s(f + .25)))
    q.gira("mandibula", 5 + 4 * _s(2 * f + .2))
    for l, g in (("d", f), ("i", f + .5)):
        a, z = T.pisada(g, PASO, .13, APOYO)
        k = g % 1
        # apoya el talón, rueda, se va en punta y vuelve con los dedos arriba
        p = np.interp(k, [0, .10, .40, .60, .72, .90, 1.0], [16, 0, 0, -34, -30, 14, 16])
        q.pierna(l, ((-1 if l == "d" else 1) * .012, a - .02, z + max(-p, 0) * .0012), p, 12, (.28, -1, 0))
    b = _s(f + .05)
    armado(q, (-.330 - .02 * b, -.06 + .15 * b, .600 + .02 * _c(2 * f)), (.06 + .04 * b, -1, -.22 - .10 * b), (.285, -.270 + .055 * b, .690 + .02 * _s(2 * f)), (.60 - .12 * b, -1, .10))
    return q.sale()


def _pisa(q, l, corre, punta=0.0, abre=0.0, rodilla=(0, -1, 0)):
    """La pierna, pero en puntas de pie el tobillo sube: los dedos no se entierran."""
    a = math.radians(max(-punta, 0))
    q.pierna(l, np.asarray(corre, float) + [0, 0, .164 * math.sin(a) - .058 * (1 - math.cos(a))], punta, abre, rodilla)


def _guardia():
    q = B.pose()
    agazapado(q, .130, 27, -36)
    q.gira("mandibula", 3)
    _pisa(q, "d", (-.045, .11, 0), 0, 24, (.35, -1, 0))
    _pisa(q, "i", (.050, -.10, 0), 0, 14, (.30, -1, 0))
    armado(q, (-.335, -.055, .615), (.05, -1, -.30), (.265, -.290, .720), (.50, -1, .12))
    return q


def guardia(f, t):
    """Listo para saltar: rebota en las rodillas, con la punta de la lanza buscando el hueco y la quijada castañeteando."""
    q = B.pose()
    r, l = _s(2 * f), _s(f)
    agazapado(q, .130 + .014 * (1 - _c(2 * f)), 27 + 2 * r, -36 - 2 * r, tuerce=5 * l, x=.016 * l, cabeza=(6 * l, 4 * l))
    q.gira("mandibula", 3 + 11 * max(0, _s(4 * f)) * max(0, l))
    _pisa(q, "d", (-.045, .11, 0), 0, 24, (.35, -1, 0))
    _pisa(q, "i", (.050, -.10, 0), 0, 14, (.30, -1, 0))
    armado(q, (-.335 - .008 * l, -.055 + .035 * r, .615 + .018 * r), (.05 + .06 * l, -1, -.30 + .09 * _s(f + .1) - .09 * _s(.1)), (.265, -.290 - .02 * r, .720 + .016 * r), (.50, -1, .12))
    return q.sale()


PEGA = .50


def estocada(f, t):
    """La de 1997: baja la lanza atrás mientras la rodela tapa, se yergue y se tira a fondo, con una pierna estirada atrás y el brazo de la rodela abierto de contrapeso. Toca a los 0,50 s."""
    c = Ritmo(t)
    q = B.pose()
    va = c((0, 0), (.24, -.075), (PEGA, .190), (.56, .215), (.72, .200), (1.1, 0))                 # cuánto adelanta la cadera
    q.va("cadera", (c((0, 0), (.24, -.025), (PEGA, .01), (1.1, 0)), .03 - va, -c((0, .130), (.22, .165), (.34, .080), (PEGA, .205), (.57, .235), (.74, .222), (1.1, .130))),
         (c((0, 15), (.24, 3), (PEGA, 38), (.57, 43), (.74, 40), (1.1, 15)), 0, c((0, 0), (.24, -20), (PEGA, 17), (.57, 21), (.74, 20), (1.1, 0))))
    # la cintura empieza un poco después que la cadera, y el pecho después que la cintura
    q.gira("columna", c((0, 8), (.26, -2), (PEGA, 13), (.58, 17), (.76, 16), (1.1, 8)), 0, c((0, 0), (.26, -14), (PEGA, 11), (.58, 14), (.76, 13), (1.1, 0)))
    q.gira("pecho", c((0, 15), (.28, 0), (PEGA, 21), (.58, 26), (.78, 23), (1.1, 15)), c((0, 0), (.28, -5), (PEGA, 5), (1.1, 0)), c((0, 0), (.28, -26), (PEGA, 20), (.58, 25), (.78, 23), (1.1, 0)))
    inclina = c((0, 38), (.27, 2), (PEGA, 72), (.58, 86), (.76, 79), (1.1, 38))
    tuerce = c((0, 0), (.27, -60), (PEGA, 48), (.58, 60), (.76, 56), (1.1, 0))
    q.gira("cuello", c((0, 15), (.27, 6), (PEGA, 0), (.60, -8), (.78, -6), (1.1, 15)), 0, -tuerce * .45)
    q.gira("cabeza", -inclina * .82 + c((0, -11), (.27, -6), (PEGA, 2), (.60, 12), (.78, 8), (1.1, -11)), 0, -tuerce * .50)          # mira adonde pega; al frenar el cuerpo, cabecea
    q.gira("mandibula", c((0, 3), (.22, 10), (PEGA, 38), (.60, 30), (.80, 12), (1.1, 3)))
    q.gira("clavicula_d", 0, 0, c((0, 0), (.27, -14), (PEGA, 18), (.60, 20), (1.1, 0)))
    # el pie de adelante se levanta, cae un instante antes que la punta y vuelve empujando; el de atrás empuja en puntas
    _pisa(q, "d", (-.045, c((0, .11), (.80, .11), (1.1, .11)), 0), -c((0, 0), (.24, 0), (.36, 12), (PEGA, 44), (.58, 50), (.76, 48), (1.1, 0)), 24, (.30, -1, 0))
    _pisa(q, "i", (.050, c((0, -.10), (.20, -.085), (.32, -.16), (.46, -.445), (.78, -.445), (.88, -.36), (1.02, -.12), (1.1, -.10)), c((0, 0), (.20, .012), (.34, .115), (.46, 0), (.78, 0), (.90, .055), (1.03, 0), (1.1, 0))),
             c((0, 0), (.24, 6), (.38, 24), (.47, 0), (.78, 0), (.88, -14), (1.05, 0), (1.1, 0)), 14, (.30, -1, 0))
    der = c((0, (-.335, -.055, .615)), (.14, (-.385, .130, .640)), (.27, (-.400, .270, .760)), (.36, (-.340, .130, .735)), (.43, (-.225, -.200, .765)), (PEGA, (-.105, -.590, .770)), (.57, (-.095, -.650, .740)), (.72, (-.110, -.620, .670)),
            (.90, (-.270, -.330, .625)), (1.1, (-.335, -.055, .615)))
    punta = c((0, (.05, -1, -.30)), (.14, (.10, -1, -.52)), (.27, (.16, -1, -.62)), (.36, (.12, -1, -.42)), (.43, (.06, -1, -.16)), (PEGA, (.03, -1, -.06)), (.57, (.03, -1, -.09)), (.72, (.04, -1, -.22)), (.90, (.05, -1, -.36)), (1.1, (.05, -1, -.30)))
    izq = c((0, (.265, -.290, .720)), (.24, (.150, -.400, .800)), (.36, (.260, -.300, .830)), (PEGA, (.470, .010, .930)), (.60, (.490, .110, .960)), (.76, (.470, .070, .900)), (.94, (.360, -.200, .760)), (1.1, (.265, -.290, .720)))
    cara = c((0, (.50, -1, .12)), (.24, (.10, -1, .16)), (.36, (.5, -.9, .2)), (PEGA, (1, -.25, .35)), (.60, (1, -.05, .45)), (.76, (1, -.15, .3)), (1.1, (.50, -1, .12)))
    q.brazo("d", der, c((0, (-1, .7, -.1)), (.27, (-1, .8, .3)), (PEGA, (-1, .2, .1)), (.72, (-1, .3, 0)), (1.1, (-1, .7, -.1))), ((0, -1, 0), punta, (0, 0, 1), (.25, 0, 1)))
    q.brazo("i", izq, c((0, (1, .8, -.2)), (.24, (1, .6, -.3)), (PEGA, (.6, .6, -.6)), (1.1, (1, .8, -.2))), ((1, 0, 0), cara, (0, 0, 1), (0, .15, 1)))
    return q.sale()


def golpeado(f, t):
    """Le dan en el pecho: se le va el tronco para atrás, se le sacuden la cabeza y los brazos, y vuelve a afirmarse."""
    c = Ritmo(t)
    q = B.pose()
    k = c((0, 0), (.09, 1), (.22, .55), (.36, -.12), (.5, 0))
    z = c((0, 0), (.13, 1), (.27, .2), (.40, -.18), (.5, 0))                # lo suelto, más tarde
    agazapado(q, .130 + .045 * c((0, 0), (.16, 1), (.5, 0)), 27 - 34 * k, -36 + 20 * k, tuerce=-20 * k, y=.03 + .075 * k)
    q.gira("cuello", (27 - 34 * k) * .55 - 24 * z, 9 * z, 6 * z)
    q.gira("mandibula", 3 + 34 * max(z, 0))
    _pisa(q, "d", (-.045, .11, 0), 0, 24, (.35, -1, 0))
    _pisa(q, "i", (.050, -.10, .03 * max(k, 0)), 16 * max(k, 0), 14, (.30, -1, 0))
    armado(q, (-.335 - .10 * z, -.055 - .03 * z, .615 + .13 * z), (.05 - .2 * z, -1, -.30 + .5 * z), (.265 + .13 * z, -.290 + .06 * z, .720 + .15 * z), (.50 + .3 * z, -1, .12 + .5 * z))
    return q.sale()


_ALTO = {"cabeza": .052, "clavicula": .078, "mandibula": .040, "mano": .026, "muslo": .029, "pecho": .020, "pie": .015}      # lo que sobresale para abajo de cada uno, echado
_mas = lambda h: _ALTO.get(h.rsplit("_", 1)[0] if h[-2:] in ("_d", "_i") else h, 0)


def _monton():
    """Dónde queda cada hueso: un montón, tirado para adelante."""
    az = np.random.RandomState(11)
    r = {}

    def deja(h, medio, donde, R):
        r[h] = R, np.asarray(donde, float) + [0, 0, _mas(h)] - R @ (np.asarray(medio, float) - B.p0[h])
    acostado = lambda yaw, rueda=0, cabecea=88: giro(0, 0, yaw) @ giro(cabecea, 0, 0) @ giro(0, 0, rueda)
    deja("cadera", (0, .02, .745), (.02, .16, .085), acostado(24, 15, 62))
    deja("columna", (0, .04, .84), (-.03, .06, .045), acostado(-38, 20))
    deja("pecho", (0, 0, .98), (.02, -.10, .085), acostado(12, 14, 84))
    deja("cuello", (0, .03, 1.14), (-.10, -.24, .03), acostado(60))
    deja("cabeza", (0, .0, 1.255), (.15, -.36, .078), giro(0, 0, -34) @ giro(24, 0, 0) @ giro(0, 32, 0))
    deja("mandibula", (0, -.05, 1.14), (-.02, -.42, .022), giro(0, 0, 40) @ giro(170, 0, 0))
    for l, f in (("d", -1), ("i", 1)):
        w = I if l == "d" else np.array
        deja(f"clavicula_{l}", w((.09, .04, 1.04)), (f * .17, -.02 - .05 * f, .03), acostado(f * 50 + 20))
        deja(f"brazo_{l}", w((.175, 0, .93)), (f * .24, -.17 + .05 * f, .025), acostado(f * 64 + az.uniform(-20, 20)))
        deja(f"antebrazo_{l}", w((.19, 0, .68)), (f * .30, -.30 - .04 * f, .022), acostado(f * 18 + az.uniform(-20, 20)))
        deja(f"mano_{l}", w((.19, 0, .49)), (f * .34, -.46, .028), acostado(f * 30))
        deja(f"muslo_{l}", w((.10, 0, .54)), (f * .17, .22 + .05 * f, .026), acostado(f * 58 + az.uniform(-15, 15)))
        deja(f"pierna_{l}", w((.10, 0, .21)), (f * .28, .30, .026), acostado(-f * 22))
        deja(f"pie_{l}", w((.105, -.04, .03)), (f * .16, .42 + .03 * f, .030), giro(0, 0, f * 40) @ giro(0, f * 40, 0))
    deja("lanza", (-PUNO[0], -.35, PUNO[2]), (-.33, -.28, .050), giro(0, 0, -28) @ giro(3.5, 40, 0))
    deja("escudo", (DISCO, PUNO[1], PUNO[2]), (.36, -.12, .045), giro(0, 0, 20) @ giro(0, -84, 0))
    R, p = r["cabeza"]
    r["brasa"] = R, p + R @ (np.array(OJO) + (0, .040, 0) - B.p0["cabeza"])          # se apagan
    return r


def _tendido():
    """Y así queda si le dieron de atrás: de cara, más estirado."""
    r = {}

    def deja(h, medio, donde, R):
        r[h] = R, np.asarray(donde, float) + [0, 0, _mas(h)] - R @ (np.asarray(medio, float) - B.p0[h])
    acostado = lambda yaw, rueda=0, cabecea=88: giro(0, 0, yaw) @ giro(cabecea, 0, 0) @ giro(0, 0, rueda)
    deja("cadera", (0, .02, .745), (.0, -.10, .085), acostado(-14, -10, 78))
    deja("columna", (0, .04, .84), (.02, -.24, .045), acostado(20, 10))
    deja("pecho", (0, 0, .98), (.0, -.42, .092), acostado(-8, 6, 92))
    deja("cuello", (0, .03, 1.14), (.05, -.62, .03), acostado(-40))
    deja("cabeza", (0, .0, 1.255), (-.12, -.80, .078), giro(0, 0, 58) @ giro(30, 0, 0) @ giro(0, -28, 0))
    deja("mandibula", (0, -.05, 1.14), (.08, -.86, .022), giro(0, 0, -30) @ giro(170, 0, 0))
    for l, f in (("d", -1), ("i", 1)):
        w = I if l == "d" else np.array
        deja(f"clavicula_{l}", w((.09, .04, 1.04)), (f * .16, -.44 + .04 * f, .035), acostado(f * 40 - 10))
        deja(f"brazo_{l}", w((.175, 0, .93)), (f * .25, -.58 - .04 * f, .025), acostado(f * 48))
        deja(f"antebrazo_{l}", w((.19, 0, .68)), (f * .33, -.80 + .05 * f, .022), acostado(f * 10))
        deja(f"mano_{l}", w((.19, 0, .49)), (f * .30, -1.0, .028), acostado(-f * 20))
        deja(f"muslo_{l}", w((.10, 0, .54)), (f * .12, .05 + .03 * f, .030), acostado(-f * 14))
        deja(f"pierna_{l}", w((.10, 0, .21)), (f * .17, .36 - .04 * f, .026), acostado(f * 12))
        deja(f"pie_{l}", w((.105, -.04, .03)), (f * .21, .55, .030), giro(0, 0, f * 25) @ giro(0, f * 50, 0))
    deja("lanza", (-PUNO[0], -.35, PUNO[2]), (-.42, -.72, .050), giro(0, 0, 16) @ giro(3.5, 40, 0))
    deja("escudo", (DISCO, PUNO[1], PUNO[2]), (.44, -.62, .045), giro(0, 0, -30) @ giro(0, -84, 0))
    R, p = r["cabeza"]
    r["brasa"] = R, p + R @ (np.array(OJO) + (0, .040, 0) - B.p0["cabeza"])
    return r


_PUNTAS = {f"{h}_{l}": np.array(B.p0[f"{k}_{l}"]) - B.p0[f"{h}_{l}"] for h, k in (("muslo", "pierna"), ("pierna", "pie"), ("brazo", "antebrazo"), ("antebrazo", "mano"), ("clavicula", "brazo")) for l in "di"}
_PUNTAS |= {"cabeza": np.array([0, -.08, .10]), **{f"mano_{l}": np.array([0, 0, -.13]) for l in "di"}}
_ROZA = .030


def _se_desarma(cuerpo, reposo, tarda, azar):
    """cuerpo(t) lo mueve entero mientras le quedan huesos juntos; cada uno se suelta en su momento con la velocidad que traía, cae, pica una o dos veces y se queda."""
    G, D = 9.0, 1 / 60
    dato = {}
    for h in B.padre:
        t0 = tarda.get(h, .2)
        (R0, p0), (_, pa) = cuerpo(t0).global_(h), cuerpo(max(t0 - D, 0)).global_(h)
        v = (p0 - pa) / D if t0 > D else np.zeros(3)
        R1, p1 = np.asarray(reposo[h][0], float), np.asarray(reposo[h][1], float)
        vz = float(np.clip(v[2], -1.6, .35))
        cae = max(p0[2] - p1[2], .01)
        T1 = (vz + math.sqrt(vz * vz + 2 * G * cae)) / G                      # cuándo toca
        rebote = [(T1, .24 * (vz * vz + 2 * G * cae) ** .5 * azar.uniform(.6, 1.1))]
        for _ in range(2):
            T2, w = rebote[-1]
            rebote.append((T2 + 2 * w / G, w * .4))
        a, c = (Matrix(R.tolist()).to_quaternion() for R in (R0, R1))
        if a.dot(c) < 0:
            c = Quaternion((-c.w, -c.x, -c.y, -c.z))
        dato[h] = t0, p0, p1, vz, rebote, a, c

    def f(fase, t):
        q, junto = Pose(B), cuerpo(t)
        for h, (t0, p0, p1, vz, rebote, a, c) in dato.items():
            x = t - t0
            if x <= 0:
                q.solo(h, *junto.global_(h))
                continue
            T1, fin_ = rebote[0][0], rebote[2][0]
            z = p0[2] + vz * x - G * x * x / 2 if x < T1 else p1[2]
            for (Ta, w), (Tb, _) in zip(rebote, rebote[1:]):
                if Ta <= x < Tb:
                    z = p1[2] + w * (x - Ta) - G * (x - Ta) ** 2 / 2
            m = min(x / fin_, 1)
            m = 1 - (1 - m) ** 2.2                                        # se va frenando hasta el último pique
            p = np.array([*(p0[:2] * (1 - m) + p1[:2] * m), z])
            R = np.array(a.slerp(c, m).to_matrix())
            if h in _PUNTAS:                                              # mientras rueda, ninguna punta por debajo del pasto
                p[2] += max(_ROZA - min(p[2], p[2] + (R @ _PUNTAS[h])[2]), 0) * min(3 * (1 - m), 1)
            q.solo(h, R, p)
        return q.sale()
    return f


_EN_ORDEN = {"mandibula": .10, "escudo": .13, "lanza": .15, "cabeza": .26, "brasa": .26, "cuello": .30, "pecho": .36, "columna": .37, "cadera": .38}
_EN_ORDEN |= {f"{h}_{l}": t + (.04 if l == "i" else 0) for h, t in (("mano", .20), ("antebrazo", .24), ("brazo", .29), ("clavicula", .34), ("muslo", .36), ("pierna", .33), ("pie", .31)) for l in "di"}


def _se_afloja(atras):
    """Lo que hace el cuerpo antes de desarmarse: acusa el golpe y se le doblan las rodillas."""
    s = 1 if atras else -1

    def cuerpo(t):
        c = Ritmo(t)
        q = B.pose()
        k, baja = c((0, 0), (.10, 1), (.30, .5 if atras else 1.5), (.5, .4 if atras else 2.0)), c((0, .130), (.10, .10), (.22, .24), (.40, .46), (.5, .50))
        agazapado(q, baja, 27 - s * 38 * k, -36 + s * 14 * k, tuerce=14 * k, y=.03 + s * .085 * k)
        q.gira("cuello", 15 - s * 34 * c((0, 0), (.13, 1), (.34, -.5), (.5, -.4)), 0, 10 * k)
        q.gira("mandibula", c((0, 3), (.10, 40), (.5, 20)))
        _pisa(q, "d", (-.045, .11, 0), -c((0, 0), (.18, 0), (.42, 50), (.5, 55)), 24, (.45, -1, 0))
        _pisa(q, "i", (.050, -.10, 0), -c((0, 0), (.18, 0), (.42, 34), (.5, 40)), 14, (.55, -1, 0))
        z = c((0, 0), (.13, 1), (.30, .5), (.5, 0))
        armado(q, (-.335 - .10 * z, -.055 - .06 * z, .615 + .20 * z - (baja - .13) * .8), (.05 - .2 * z, -1, -.30 + .7 * z), (.265 + .16 * z, -.290 - .02 * z, .720 + .22 * z - (baja - .13) * .8), (.50, -1, .12 + .8 * z))
        return q
    return cuerpo


_cae = _se_desarma(_se_afloja(True), _monton(), _EN_ORDEN, np.random.RandomState(4))
_cae_2 = _se_desarma(_se_afloja(False), _tendido(), _EN_ORDEN, np.random.RandomState(7))

MOVIMIENTOS = {"quieto-loop": (2.4, quieto), "guardia-loop": (1.6, guardia), "caminar-loop": (1.0, caminar), "atacar_1": (1.1, estocada), "golpeado": (.5, golpeado), "morir": (1.4, _cae), "morir_2": (1.4, _cae_2)}
S.sacar("deezboanz", PARTES, HUESOS, MOVIMIENTOS, paso=PASO, material={"brillo": 3.0})
