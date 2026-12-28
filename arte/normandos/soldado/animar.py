"""Animaciones del soldado. Tiempos del contrato (docs/analisis/03, 5.1, y 10): la simulación va a 12 cuadros
por segundo; caminar son 6 cuadros y avanza 0,75 celdas por ciclo; el golpe de espada cae en el cuadro 5;
el tiro de ballesta sale en el 4; morir son 6 cuadros.

Los clips se muestrean a FPS y se escriben como claves. 7k-moderno. GPL-3.0-or-later.
"""
import numpy as np
from pose import COLA, CAB, Pose, curva, giro, cuerpo_rot, mezcla_rot, X, Y, Z
from superficies import suave, unidad

FPS = 48
VELOCIDAD = 1.5                    # celdas por segundo a speed 4
sen = lambda x: np.sin(2 * np.pi * x)
cos = lambda x: np.cos(2 * np.pi * x)


# ---------------------------------------------------------------- piezas comunes
def escudo_al_costado(P, vaiven=0.0, sube=0.0):
    """Escudo colgado del brazo izquierdo, mirando a la izquierda y algo adelante."""
    ho = P.punto("pecho", CAB["brazo_i"])
    Rc = giro(Z, np.degrees(np.arctan2(P.R["pecho"][1, 0], P.R["pecho"][0, 0])) * .6)
    pos = ho + Rc @ np.array([.085, -.075 - vaiven, -.215 + sube])
    P.escudo(pos, Rc @ np.array([.84, -.54, .08]), Rc @ np.array([.10, .06 + vaiven * .8, 1]))
    P.brazo_escudo(codo=Rc @ np.array([.30, .95, -.40]))


def brazo_colgando(P, l, adelante=0.0, afuera=14.0, flexion=22.0, cruza=.10):
    """Brazo suelto: ángulos desde la vertical, en ejes del pecho."""
    s = -1 if l == "d" else 1
    Rp = P.R["pecho"]
    P.hijo(f"brazo_{l}")
    d1 = Rp @ giro(X, -adelante) @ giro(Y, -s * afuera) @ np.array([0, 0, -1.0])
    lat = Rp @ X
    d2 = giro(lat, -flexion) @ d1
    d2 = unidad(d2 + Rp @ X * (-s) * cruza)
    from pose import _REP
    l1, l2 = _REP[f"brazo_{l}"][3:]
    mun = P.h[f"brazo_{l}"] + d1 * l1 + d2 * l2
    codo = unidad(d1 * l1 - unidad(d1 * l1 + d2 * l2) * np.dot(d1 * l1, unidad(d1 * l1 + d2 * l2)) + Rp @ Y * .01)
    P.brazo(l, mun, codo, palma=Rp @ np.array([-s * 1.0, .25, 0]))


APOYO = .48                        # fracción del ciclo con el pie en el suelo


def pie_marcha(p, largo=.75):
    """Trayectoria de un pie: p = 0 apoya. Devuelve (y, altura, alza del talón)."""
    y0 = -.152
    if p < APOYO:
        y = y0 + largo * p
        alza = curva(p, [(0, -13), (.055, 0), (.22, 0), (.36, 17), (APOYO, 50)])
        return y, 0.0, alza
    q = (p - APOYO) / (1 - APOYO)
    ye = y0 + largo * APOYO
    # sale con la velocidad del suelo y vuelve a entrar con ella: no hay tirón al apoyar
    vel = largo * (1 - APOYO)
    y = ((1 + 2 * q) * (1 - q) ** 2 * ye + q * (1 - q) ** 2 * vel + q * q * (3 - 2 * q) * y0 + q * q * (q - 1) * vel)
    z = curva(q, [(0, 0), (.22, .040), (.48, .078), (.76, .044), (1, 0)])
    alza = curva(q, [(0, 50), (.25, 56), (.55, 18), (.85, -15), (1, -13)])
    return y, max(z, 0), alza


def piernas_marcha(P, f, ancho=.052, largo=.75):
    for l, s, d in (("d", -1, 0), ("i", 1, .5)):
        y, z, al = pie_marcha((f + d) % 1, largo)
        P.pierna(l, (s * ancho, y, z), al, giro_pie=s * 5, rodilla=(s * .14, -1, .2))


def tronco_marcha(P, f, inclina=3, torso_giro=11, baja=0.0):
    # péndulo invertido: con el pie justo debajo la pierna está estirada y la cadera arriba; baja cuando los dos pies
    # están abiertos. Al revés se camina agachado.
    z = -.0165 - baja + (.0160 - baja * .4) * cos(2 * (f - .215))
    lado = .011 * sen(f + .0)
    P.tronco(pos=(-lado, .004 * cos(2 * f), z), cadera=(inclina * .55, 9 * cos(f + .02), 3.6 * sen(f + .02)),
             columna=(inclina * .3, -torso_giro * .8 * cos(f), -2.5 * sen(f)), pecho=(inclina * .25, -torso_giro * .9 * cos(f - .02), -2.2 * sen(f)),
             cabeza=(4 + 1.5 * cos(2 * f), 0, 0), mirada=.88)


# ---------------------------------------------------------------- clips
def quieto(t, T):
    f = t / T
    resp = sen(2 * f)                                    # dos respiraciones por vuelta
    peso = curva(f, [(0, -1), (.40, -1), (.55, 1), (.88, 1)], 1)
    P = Pose()
    P.tronco(pos=(.017 * peso, .004, -.010 - .003 * abs(peso)), cadera=(1, -3 * peso, 2.4 * peso), columna=(1.0 + .5 * resp, 1 * peso, -1.6 * peso),
             pecho=(-1.5 - 1.3 * resp, 2 * peso, -1.2 * peso), cabeza=(3 - .6 * resp, curva(f, [(0, -8), (.25, -10), (.42, 16), (.62, 14), (.80, -6)], 1), 0))
    P.hombro("d", 1.4 * resp)
    P.hombro("i", 1.4 * resp)
    P.pierna("d", (-.066, .012, 0), 0, -12)
    P.pierna("i", (.070, -.022, 0), 0, 15)
    brazo_colgando(P, "d", 4 + 1.0 * sen(2 * f + .1), 17 + .8 * resp, 26)
    escudo_al_costado(P, .004 * resp, .003 * resp)
    P.espada_en_mano(False)
    P.faldas()
    P.vaina(True, (1.2 * peso, 0))
    return P


def quieto_2(t, T):
    """Descansa con el escudo plantado delante y las dos manos en el borde de arriba."""
    f = t / T
    resp = sen(2 * f)
    peso = curva(f, [(0, 1), (.35, 1), (.5, -.6), (.85, -.6)], 1)
    P = Pose()
    P.tronco(pos=(.014 * peso, .010, -.012 - .003 * abs(peso)), cadera=(3, -2 * peso, 2.2 * peso), columna=(3 + .5 * resp, 0, -1.6 * peso),
             pecho=(3 - 1.2 * resp, 1.5 * peso, -1.0 * peso), cabeza=(6 - .6 * resp, curva(f, [(0, 14), (.22, 17), (.40, -12), (.62, -16), (.82, 6)], 1), 0))
    P.hombro("d", 1.2 * resp, 9)
    P.hombro("i", 1.2 * resp, 9)
    P.pierna("d", (-.074, .020, 0), 0, -16)
    P.pierna("i", (.078, .006, 0), 0, 18)
    P.escudo((.020, -.205, .357), (.03, -1, .10), (.02, .13, 1))
    borde = lambda x: P.h["escudo"] + P.R["escudo"] @ np.array([x, -.016, .236 - x * x * 1.6])
    P.brazo_mango("d", borde(-.050), (-.80, .35, -.45), (1, .10, .05))
    P.brazo_mango("i", borde(.056), (.80, .35, -.45), (-1, .10, .05))
    P.espada_en_mano(False)
    P.faldas()
    P.vaina(True, (1.0 * peso, 0))
    return P


def quieto_3(t, T):
    """Espera con el puño en la cadera, cargado en la otra pierna y mirando para el otro lado."""
    f = t / T
    resp = sen(2 * f + .3)
    peso = curva(f, [(0, 1), (.45, 1), (.6, .2), (.9, .2)], 1)
    P = Pose()
    P.tronco(pos=(-.022 * peso, .004, -.011 - .004 * peso), cadera=(0, 5 * peso, -3.2 * peso), columna=(.5 + .5 * resp, -2 * peso, 2.4 * peso),
             pecho=(-2.5 - 1.3 * resp, -3 * peso, 1.6 * peso), cabeza=(2 - .6 * resp, curva(f, [(0, 22), (.30, 25), (.48, -4), (.66, -8), (.86, 16)], 1), 2))
    P.hombro("d", 5 + 1.4 * resp)
    P.hombro("i", 1.4 * resp)
    P.pierna("d", (-.060, .016, 0), 0, -8)
    P.pierna("i", (.088, -.038, 0), 0, 24)
    P.brazo("d", P.punto("cadera", (-.142, -.028, .560)), np.array([-1, .42, -.05]), palma=np.array([.9, -.3, .4]))
    escudo_al_costado(P, .004 * resp, .003 * resp)
    P.espada_en_mano(False)
    P.faldas()
    P.vaina(True, (1.2 * peso, 0))
    return P


def caminar(t, T):
    f = t / T
    P = Pose()
    tronco_marcha(P, f)
    piernas_marcha(P, f)
    va = -cos(f - .03)                                    # brazo derecho contra pierna derecha: 1 adelante, -1 atrás
    brazo_colgando(P, "d", -3 + 24 * va, 15 - 2 * va, 32 + 11 * va, cruza=.13 + .09 * va)
    escudo_al_costado(P, .022 * cos(f), .010 * cos(2 * f - .45) + .012)
    P.espada_en_mano(False)
    P.faldas()
    P.vaina(True, (-9 * cos(f + .5 - .10) - 6 - 3 * cos(2 * f), 3 * sen(f)))
    return P


# ---------------------------------------------------------------- en guardia, con la espada en la mano
G_PIES = {"d": (-.088, .100, 0), "i": (.078, -.092, 0)}
G_PUNO, G_HOJA, G_CODO = np.array([-.222, -.135, .600]), np.array([-.22, -.30, .93]), np.array([-.55, .55, -.75])
G_ESC, G_CARA, G_ALTO = np.array([.060, -.225, .585]), np.array([.30, -1, .06]), np.array([.05, .10, 1])


def guardia_base(P, yaw=-22, puno=G_PUNO, hoja=G_HOJA, codo=G_CODO, esc=G_ESC, cara=G_CARA, alto=G_ALTO):
    P.brazo_mango("d", puno, codo, hoja)
    P.espada_en_mano(True)
    P.escudo(esc, cara, alto)
    P.brazo_escudo(codo=codo_escudo(P))


def codo_escudo(P):
    """El codo va siempre del lado de adentro del escudo: atrás de la cara y hacia abajo."""
    c = P.R["escudo"] @ np.array([0, 1.0, 0])                # hacia el cuerpo
    return unidad(c * .9 + np.array([.10, .25, -.95]))


def guardia(t, T):
    f = t / T
    r = sen(f)
    P = Pose()
    P.tronco(pos=(.004 * sen(f + .2), -.004 * r, -.036 - .005 * cos(f)), cadera=(3, -20 + 1.5 * r, 0), columna=(3, -2, 0), pecho=(3 - 1.2 * r, -3, 0),
             cabeza=(5, 3 * sen(f + .3), 0), mirada=.95)
    P.hombro("d", 1.2 * r)
    for l in "di":
        P.pierna(l, G_PIES[l], 0, -28 if l == "d" else 8, rodilla=((-.45, -1, .1) if l == "d" else (.12, -1, .1)))
    guardia_base(P, puno=G_PUNO + [0, .003 * r, .008 * sen(f + .12)], hoja=G_HOJA + [.03 * r, 0, .05 * sen(f + .15)],
                 esc=G_ESC + [0, 0, .006 * sen(f + .08)])
    P.faldas()
    P.vaina(False, (1.5 * r, 0))
    return P


def guardia_2(t, T):
    """Guardia alta: el escudo arriba y la espada lista por encima del hombro."""
    f = t / T
    r = sen(f)
    P = Pose()
    P.tronco(pos=(-.004 * sen(f + .2), .004 * r, -.046 - .005 * cos(f)), cadera=(5, -26 + 1.5 * r, 0), columna=(4, -6, 0), pecho=(4 - 1.2 * r, -8, 0),
             cabeza=(7, 4 * sen(f + .1), 0), mirada=.95)
    P.hombro("d", 12 + 1.2 * r)
    for l in "di":
        P.pierna(l, G_PIES[l], 0, -28 if l == "d" else 8, rodilla=((-.45, -1, .1) if l == "d" else (.12, -1, .1)))
    guardia_base(P, puno=np.array([-.250, .010, .835 + .008 * sen(f + .12)]), hoja=np.array([.02 + .04 * r, .62, .80]), codo=np.array([-.95, .15, -.30]),
                 esc=np.array([.040, -.238, .640 + .006 * sen(f + .08)]), cara=np.array([.16, -1, .10]), alto=np.array([.03, .12, 1]))
    P.faldas()
    P.vaina(False, (1.5 * r, 0))
    return P


def avanzar(t, T):
    """Marcha hacia la pelea: el escudo por delante y la espada desnuda recostada en el hombro, lejos del de al lado."""
    f = t / T
    P = Pose()
    tronco_marcha(P, f, 6, 6, .010)
    piernas_marcha(P, f)
    b = np.array([0, 0, P.h["cadera"][2] - .492 + .036])
    # el puño delante de la clavícula y la hoja hacia atrás y arriba, apoyada; se mece con el paso
    P.brazo_mango("d", np.array([-.205, -.128, .628]) + b + [.004 * sen(f), .010 * cos(f), .008 * cos(2 * f - .4)],
                  np.array([-.70, .35, -.65]), np.array([.02 + .03 * sen(f), .70 + .03 * cos(2 * f), .70]))
    P.espada_en_mano(True, inclina=0)
    P.escudo(G_ESC + b + [.030, .012 - .008 * cos(f), -.030 + .008 * cos(2 * f - .45)], G_CARA + [.25, 0, 0], G_ALTO + [0, .04 * cos(2 * f), 0])
    P.brazo_escudo(codo=codo_escudo(P))
    P.faldas()
    P.vaina(False, (-9 * cos(f + .4) - 6, 3 * sen(f)))
    return P


# ---------------------------------------------------------------- golpes: 7 cuadros de cadencia (5 de ataque y 2 de vuelta)
GOLPE = .355                       # segundo en que la hoja llega al blanco: cuadro 5 de 5


def _golpe(t, T, k):
    """Mecánica común: k trae las curvas de cada cosa."""
    P = Pose()
    c = lambda n: curva(t, k[n])
    P.tronco(pos=c("pelvis"), cadera=(c("inclina") * .45, c("yaw_cad"), 0), columna=(c("inclina") * .3, c("yaw_tor") * .45, c("ladea") * .5),
             pecho=(c("inclina") * .25, c("yaw_tor") * .55, c("ladea") * .5), cabeza=(6 + .3 * c("inclina"), c("mira"), 0), mirada=.86)
    P.hombro("d", c("hombro"), c("hombro") * .4)
    pi, al = c("pie_i"), c("alza_i")
    P.pierna("i", pi, al, 8, rodilla=(.12, -1, .1))
    P.pierna("d", G_PIES["d"], c("alza_d"), -28 + c("gira_d"), rodilla=(-.42, -1, .1))
    guardia_base(P, puno=c("puno"), hoja=c("hoja"), codo=c("codo"), esc=c("esc"), cara=c("cara"), alto=c("alto"))
    P.faldas()
    P.vaina(False, (c("vuelo"), 0))
    return P


def _con_guardia(T, **k):
    """Completa cada curva para que empiece y termine en la guardia."""
    g = dict(pelvis=(0, 0, -.041), inclina=9, yaw_cad=-20, yaw_tor=-5, ladea=0, mira=0, hombro=0, pie_i=G_PIES["i"], alza_i=0, alza_d=0, gira_d=0,
             puno=G_PUNO, hoja=G_HOJA, codo=G_CODO, esc=G_ESC, cara=G_CARA, alto=G_ALTO, vuelo=0)
    return {n: [(0, v), *k.get(n, []), (T, v)] for n, v in g.items()}


def atacar_1(t, T):
    """Tajo de arriba abajo, del hombro derecho a la cadera izquierda, con paso adelante."""
    return _golpe(t, T, _con_guardia(
        T,
        pelvis=[(.10, (-.012, .018, -.030)), (.19, (-.016, .020, -.026)), (.28, (.0, -.045, -.050)), (GOLPE, (.010, -.082, -.078)), (.43, (.012, -.080, -.082))],
        inclina=[(.10, 1), (.19, -5), (.28, 8), (GOLPE, 25), (.43, 29)],
        yaw_cad=[(.10, -30), (.19, -36), (.28, -12), (GOLPE, 10), (.43, 14)],
        yaw_tor=[(.10, -18), (.19, -30), (.28, -6), (GOLPE, 20), (.43, 27)],
        ladea=[(.19, -7), (GOLPE, 8), (.43, 9)],
        hombro=[(.19, 14), (.28, 14), (GOLPE, 2)],
        pie_i=[(.14, (.078, -.092, .004)), (.21, (.080, -.150, .040)), (.285, (.082, -.205, 0)), (.44, (.082, -.205, 0)), (.51, (.080, -.150, .020))],
        alza_i=[(.14, 6), (.21, -10), (.285, 0), (.44, 0), (.51, 8)],
        alza_d=[(.19, 0), (.28, 22), (GOLPE, 34), (.43, 34)],
        gira_d=[(.19, 0), (GOLPE, 14), (.43, 14)],
        puno=[(.09, (-.235, .000, .720)), (.19, (-.165, .070, .930)), (.265, (-.140, -.110, .940)), (.315, (-.080, -.270, .800)), (GOLPE, (-.015, -.315, .600)), (.40, (.060, -.265, .450)), (.46, (.050, -.210, .430))],
        hoja=[(.09, (-.30, -.05, .95)), (.19, (.05, .86, .50)), (.265, (-.16, .25, .95)), (.315, (-.10, -.72, .68)), (GOLPE, (.10, -.98, -.10)), (.40, (.45, -.62, -.64)), (.46, (.42, -.72, -.55))],
        codo=[(.19, (-.80, -.10, .45)), (.265, (-.85, -.2, .2)), (GOLPE, (-.80, .3, -.5))],
        esc=[(.12, (.085, -.240, .600)), (.20, (.110, -.235, .610)), (GOLPE, (.235, -.150, .550)), (.43, (.240, -.130, .540))],
        cara=[(.19, (.45, -1, .05)), (GOLPE, (.95, -.55, .05)), (.43, (1, -.45, .0))],
        alto=[(.19, (.0, .05, 1)), (GOLPE, (.22, .20, 1)), (.43, (.25, .22, 1))],
        vuelo=[(.20, 6), (GOLPE, -14), (.44, -6)]))


def atacar_2(t, T):
    """Revés a media altura: carga del lado izquierdo, detrás del escudo, y barre hacia la derecha."""
    return _golpe(t, T, _con_guardia(
        T,
        pelvis=[(.10, (.008, .014, -.044)), (.18, (.012, .016, -.048)), (.27, (.006, -.040, -.060)), (GOLPE, (-.006, -.070, -.070)), (.43, (-.012, -.066, -.066))],
        inclina=[(.10, 10), (.18, 12), (.27, 14), (GOLPE, 13), (.43, 10)],
        yaw_cad=[(.10, -8), (.18, 4), (.27, -6), (GOLPE, -26), (.43, -34)],
        yaw_tor=[(.10, 16), (.18, 32), (.27, 12), (GOLPE, -18), (.43, -34)],
        ladea=[(.18, 5), (GOLPE, -5), (.43, -7)],
        hombro=[(.18, 6), (GOLPE, 5)],
        pie_i=[(.13, (.078, -.092, .004)), (.20, (.080, -.140, .032)), (.27, (.082, -.178, 0)), (.45, (.082, -.178, 0)), (.52, (.080, -.135, .018))],
        alza_i=[(.13, 6), (.20, -8), (.27, 0), (.45, 0), (.52, 8)],
        alza_d=[(.18, 14), (.27, 24), (GOLPE, 18), (.43, 12)],
        puno=[(.09, (-.060, -.220, .640)), (.18, (.085, -.170, .690)), (.25, (.075, -.235, .700)), (.305, (-.030, -.330, .690)), (GOLPE, (-.165, -.320, .680)), (.41, (-.310, -.140, .690)), (.47, (-.300, -.080, .650))],
        hoja=[(.09, (.25, -.35, .90)), (.18, (.72, .60, .35)), (.25, (.90, .10, .22)), (.305, (.62, -.78, .06)), (GOLPE, (-.18, -.98, .02)), (.41, (-.95, -.15, .15)), (.47, (-.88, -.02, .45))],
        codo=[(.18, (-.70, -.35, .10)), (.25, (-.6, -.5, .3)), (GOLPE, (-.75, .2, -.5))],
        esc=[(.10, (.110, -.210, .590)), (.18, (.175, -.215, .590)), (.27, (.205, -.205, .575)), (GOLPE, (.225, -.175, .560)), (.43, (.190, -.190, .570))],
        cara=[(.18, (.80, -.75, .05)), (.27, (.95, -.60, .05)), (GOLPE, (.85, -.70, .05))],
        alto=[(.18, (.10, .10, 1)), (GOLPE, (.12, .12, 1))],
        vuelo=[(.18, -6), (GOLPE, 10), (.44, 5)]))


def cubrirse(t, T):
    """El golpe del otro llega en 0,13: el escudo sube a tiempo, lo recibe, cede y vuelve."""
    return _golpe(t, T, _con_guardia(
        T,
        pelvis=[(.11, (.0, -.006, -.058)), (.17, (.0, .026, -.070)), (.28, (0, .012, -.055))],
        inclina=[(.11, 13), (.17, 6), (.28, 9)],
        yaw_cad=[(.11, -26), (.17, -30)],
        yaw_tor=[(.11, -12), (.17, -20), (.28, -10)],
        hombro=[(.11, 4)],
        puno=[(.12, (-.245, -.040, .610)), (.19, (-.250, .010, .590)), (.32, (-.235, -.090, .600))],
        hoja=[(.12, (-.30, -.10, .95)), (.19, (-.42, .20, .88))],
        esc=[(.11, (.018, -.262, .690)), (.16, (.030, -.205, .668)), (.27, (.046, -.226, .640))],
        cara=[(.11, (.10, -1, .22)), (.16, (.22, -1, .36)), (.27, (.24, -1, .16))],
        alto=[(.11, (.02, .20, 1)), (.16, (.10, .34, 1))],
        vuelo=[(.12, 4), (.20, -8)]))


def golpeado(t, T):
    """No llegó a cubrirse: la cabeza y el pecho ceden, un paso corto atrás y vuelve a ponerse en guardia."""
    return _golpe(t, T, _con_guardia(
        T,
        pelvis=[(.07, (.012, .034, -.052)), (.15, (.016, .058, -.066)), (.27, (.008, .036, -.056))],
        inclina=[(.06, -7), (.13, -11), (.25, 14)],
        yaw_cad=[(.07, -6), (.15, -2), (.28, -14)],
        yaw_tor=[(.06, 18), (.13, 30), (.26, 10)],
        ladea=[(.06, 9), (.13, 13), (.26, 4)],
        mira=[(.06, 22), (.13, 30), (.26, 8)],
        pie_i=[(.05, (.078, -.092, .004)), (.11, (.080, -.052, .026)), (.17, (.082, -.020, 0)), (.27, (.082, -.020, 0)), (.34, (.080, -.058, .020))],
        alza_i=[(.05, 8), (.11, -6), (.17, 0), (.27, 0), (.34, 6)],
        alza_d=[(.13, -4), (.24, 0)],
        puno=[(.08, (-.285, -.070, .560)), (.16, (-.300, -.020, .520)), (.28, (-.250, -.110, .570))],
        hoja=[(.08, (-.62, -.30, .72)), (.16, (-.80, -.35, .45)), (.28, (-.40, -.32, .84))],
        esc=[(.07, (.130, -.170, .560)), (.15, (.165, -.120, .530)), (.28, (.100, -.190, .565))],
        cara=[(.07, (.70, -.80, .10)), (.15, (.92, -.55, .15)), (.28, (.55, -.90, .05))],
        alto=[(.15, (.24, .12, 1))],
        vuelo=[(.10, 14), (.22, -10)]))


# ---------------------------------------------------------------- ballesta: 11 cuadros de cadencia, el tiro sale en el 4
TIRO = .27
BALLESTA = 1.42                    # más grande que la real: a la cámara de juego es lo único que dice que éste no es un espadachín


def tirar(t, T):
    P = Pose()
    k = lambda *c: curva(t, c)
    apunta = k((0, 0), (.13, .92), (.19, 1), (TIRO, 1), (.40, .92), (.54, 0), (T, 0))
    carga = k((0, 0), (.50, 0), (.60, 1), (.80, 1), (.90, 0), (T, 0))
    culata = k((0, 0), (TIRO, 0), (TIRO + .035, 1), (.44, 0), (T, 0))
    P.tronco(pos=(0, .006 - .010 * apunta + .014 * culata, -.030 - .012 * carga), cadera=(2 + 8 * carga, -26, 0), columna=(2 + 5 * carga - 4 * culata, -8 * apunta, 0),
             pecho=(1 + 5 * carga - 5 * culata, -8 * apunta, 0), cabeza=(4 + 18 * carga + 3 * apunta, 2, -7 * apunta), mirada=.9)
    P.hombro("d", 6 * apunta, 6 * apunta)
    P.hombro("i", 3 * apunta, 10 * apunta)
    P.pierna("d", (-.082, .085, 0), 0, -34, rodilla=(-.5, -1, .1))
    P.pierna("i", (.074, -.080, 0), 0, 6, rodilla=(.10, -1, .1))
    # el arma: baja sobre el pecho, o al hombro
    o_b, o_a = np.array([-.015, -.205, .560]), np.array([-.078, -.232, .772])
    d_b, d_a = unidad(np.array([.34, -.88, -.30 - .35 * carga])), np.array([.03, -1, .0])
    ade = unidad(d_b * (1 - apunta) + d_a * apunta + np.array([0, 0, .10 * culata]))
    o = o_b * (1 - apunta) + o_a * apunta - ade * .022 * culata + np.array([0, .02, -.02]) * carga
    arr = unidad(np.array([-.25 * (1 - apunta), 0, 1]) - ade * np.dot([-.25 * (1 - apunta), 0, 1], ade))
    R = np.stack([np.cross(-ade, arr), -ade, arr], 1)
    P.suelto("ballesta", o, R, BALLESTA)
    q = lambda *v: o + R @ np.array(v, float)
    tira = k((0, 0), (.58, 0), (.76, 1), (T, 1))                 # la mano lleva la cuerda hacia atrás
    gatillo, en_cuerda = q(0, .052, -.030), q(-.012, -.105 + .105 * tira, .034)
    P.brazo_mango("d", gatillo * (1 - carga) + en_cuerda * carga, unidad(np.array([-.85, .45, -.35 + .2 * apunta])),
                  unidad(R @ np.array([.10 + .5 * carga, -.35, 1 - .6 * carga])))
    P.brazo_mango("i", q(0, -.092, -.028), (.55, .15, -.85), unidad(R @ np.array([.75, -.45, .45])))
    P.espada_en_mano(False)
    # el escudo, a la espalda
    b = P.punto("pecho", (.0, .150, .625))
    P.escudo(b, P.R["pecho"] @ np.array([0, 1, .10]), P.R["pecho"] @ np.array([.22, -.10, 1]))
    P.faldas()
    P.vaina(True, (2 * culata, 0))
    return P


# ---------------------------------------------------------------- morir: 6 cuadros de caída y medio segundo para asentarse
def morir(t, T):
    P = Pose()
    k = lambda *c: curva(t, c)
    ac = float(suave(.30, .52, t))                               # acostado
    pos = k((0, (0, 0, -.041)), (.08, (.0, .020, -.050)), (.20, (.004, .045, -.150)), (.34, (.010, .085, -.290)), (.47, (.016, .125, -.388)), (.54, (.018, .130, -.402)), (.62, (.018, .130, -.390)), (.72, (.018, .130, -.400)), (T, (.018, .130, -.400)))
    inc = k((0, 4), (.08, -14), (.20, -20), (.34, -46), (.47, -80), (.54, -87), (T, -87))
    P.tronco(pos=pos, cadera=(inc, k((0, -20), (.2, -10), (.5, 10), (T, 10)), k((0, 0), (.3, -6), (.55, -5), (T, -5))),
             columna=k((0, (2, -2, 0)), (.08, (-9, 8, 0)), (.22, (10, 4, 2)), (.40, (14, 2, 2)), (.54, (1, 1, 0)), (T, (0, 1, 0))),
             pecho=k((0, (3, -3, 0)), (.08, (-12, 12, 0)), (.22, (12, 6, 3)), (.40, (16, 2, 2)), (.54, (-1, 1, 0)), (.64, (2, 1, 0)), (T, (0, 1, 0))),
             cabeza=(0, 0, 0), mirada=0)
    # la cabeza: latigazo atrás con el golpe, cae sobre el pecho, y queda ladeada en el suelo
    Rc = cuerpo_rot(*k((0, (4, 10, 0)), (.08, (-26, -6, 0)), (.22, (22, 4, 6)), (.42, (30, 8, 4)), (.55, (-12, 14, 6)), (.66, (4, 22, 8)), (T, (-2, 30, 10))))
    P.R["cuello"] = P.R["pecho"] @ mezcla_rot(np.eye(3), Rc, .45)
    P.h["cabeza"] = P.h["cuello"] + P.R["cuello"] @ (CAB["cabeza"] - CAB["cuello"])
    P.R["cabeza"] = P.R["pecho"] @ Rc
    P.pierna("d", k((0, G_PIES["d"]), (.10, (-.090, .070, 0)), (.30, (-.100, -.030, 0)), (.52, (-.112, -.190, 0)), (.66, (-.122, -.232, 0)), (T, (-.124, -.236, 0))),
             k((0, 0), (.20, 14), (.34, 6), (.52, -8), (T, -6)), k((0, -28), (T, -34)), rodilla=k((0, (-.45, -1, .1)), (.34, (-.5, -.7, .8)), (T, (-.62, -.1, 1))))
    P.pierna("i", k((0, G_PIES["i"]), (.12, (.080, -.100, 0)), (.30, (.086, -.150, 0)), (.46, (.090, -.225, .035)), (.56, (.094, -.268, .010)), (T, (.096, -.275, 0))),
             k((0, 0), (.20, 6), (.34, -20), (.52, -58), (.66, -50), (T, -54)), k((0, 8), (.5, 18), (T, 24)), rodilla=k((0, (.12, -1, .1)), (.34, (.2, -.8, .7)), (T, (.45, -.1, 1))))
    # la mano derecha se abre y la espada queda tirada al costado
    puno = k((0, G_PUNO), (.08, (-.275, -.060, .680)), (.20, (-.300, -.030, .560)), (.36, (-.310, .120, .300)), (.50, (-.300, .250, .062)), (.60, (-.300, .262, .050)), (T, (-.300, .262, .050)))
    hoja = k((0, G_HOJA), (.08, (-.60, -.20, .75)), (.20, (-.75, -.30, .50)), (.36, (-.85, -.40, .20)), (.50, (-.80, -.60, -.02)), (T, (-.78, -.62, -.01)))
    P.brazo_mango("d", puno, k((0, G_CODO), (.2, (-.4, .9, -.2)), (.5, (-.4, .5, -.4)), (T, (-.4, .5, -.4))), hoja)
    P.espada_en_mano(True)
    # el escudo cae plano a la izquierda, con el brazo todavía en la correa
    P.escudo(k((0, G_ESC), (.08, (.160, -.190, .600)), (.22, (.245, -.060, .470)), (.38, (.285, .090, .240)), (.50, (.300, .200, .075)), (.57, (.302, .205, .092)), (.66, (.302, .205, .062)), (T, (.302, .205, .062))),
             k((0, G_CARA), (.10, (.75, -.8, .2)), (.24, (.95, -.30, .40)), (.40, (.60, -.12, .9)), (.51, (.14, -.03, 1)), (.57, (.22, .0, 1)), (.66, (.10, 0, 1)), (T, (.10, 0, 1))),
             k((0, G_ALTO), (.12, (.1, .2, 1)), (.26, (.0, .55, .9)), (.42, (.1, 1, .3)), (.52, (.16, 1, 0)), (T, (.18, 1, 0))))
    P.brazo_escudo(codo=k((0, (.75, .35, -.65)), (.3, (.8, .4, .0)), (.5, (.7, -.3, .5)), (T, (.7, -.3, .5))))
    P.faldas(acostado=ac)
    P.vaina(False, (k((0, 0), (.15, -10), (.35, 30), (.52, 62), (T, 60)), 0))
    return P


CLIPS = {
    "quieto-loop": (quieto, 4.0),
    "quieto_2-loop": (quieto_2, 6.0),
    "quieto_3-loop": (quieto_3, 5.0),
    "caminar-loop": (caminar, .5),
    "guardia-loop": (guardia, 2.0),
    "guardia_2-loop": (guardia_2, 1.75),
    "avanzar-loop": (avanzar, .5),
    "atacar_1": (atacar_1, 7 / 12),
    "atacar_2": (atacar_2, 7 / 12),
    "cubrirse": (cubrirse, 5 / 12),
    "golpeado": (golpeado, 5 / 12),
    "ballesta": (tirar, 11 / 12),
    "morir": (morir, 1.0),
}


# ---------------------------------------------------------------- escritura
def muestrear(fn, T, ciclo):
    n = int(round(T * FPS))
    ps = []
    for i in range(n + 1):
        t = (i % n) / FPS if ciclo else i / FPS
        ps.append(fn(t, T).cerrar())
    return ps


def todas(esq):
    import bpy
    from mathutils import Matrix
    from pose import PADRE
    esc = bpy.context.scene
    esc.render.fps = FPS
    esq.animation_data_create()
    rest = {b.name: np.array(b.matrix_local) for b in esq.data.bones}
    orden = [b.name for b in esq.data.bones]
    for nombre, (fn, T) in CLIPS.items():
        ps = muestrear(fn, T, nombre.endswith("-loop"))
        act = bpy.data.actions.new(nombre)
        act.use_fake_user = True
        dato = {b: [] for b in orden}
        for P in ps:
            D = {b: P.matriz(b) for b in orden}
            for b in orden:
                p = PADRE[b]
                Dp = D[p] if p else np.eye(4)
                m = np.linalg.inv(rest[b]) @ np.linalg.inv(Dp) @ D[b] @ rest[b]
                loc, rot, esca = Matrix(m.tolist()).decompose()
                dato[b].append((loc, rot, esca))
        for b in orden:
            q0 = None
            for ruta, k, n in (("rotation_quaternion", 1, 4), ("location", 0, 3), ("scale", 2, 3)):
                vals = []
                for x in dato[b]:
                    v = np.array(x[k])
                    if k == 1:
                        if q0 is not None and np.dot(q0, v) < 0:
                            v = -v
                        q0 = v
                    vals.append(v)
                vals = np.array(vals)
                if k != 1 and np.abs(vals - (0 if k == 0 else 1)).max() < 1e-5:
                    continue
                for c in range(n):
                    fc = act.fcurves.new(f'pose.bones["{b}"].{ruta}', index=c, action_group=b)
                    fc.keyframe_points.add(len(vals))
                    co = np.stack([np.arange(len(vals)), vals[:, c]], 1).ravel()
                    fc.keyframe_points.foreach_set("co", co)
                    fc.keyframe_points.foreach_set("interpolation", [1] * len(vals))
                    fc.update()
        esq.animation_data.action = act
        print(f"SOLDADO clip {nombre}: {T:.3f} s, {len(ps)} claves")
    esq.animation_data.action = None


def deslizamiento():
    """Cuánto se mueve respecto del suelo la base de los dedos del pie apoyado, en centésimas de celda."""
    for nombre, (fn, T) in CLIPS.items():
        if nombre not in ("caminar-loop", "avanzar-loop"):
            continue
        for l, d in (("d", 0), ("i", .5)):
            r = []
            for p in np.linspace(.06, APOYO - .01, 20):
                P = fn(((p + d) % 1) * T, T)
                q = P.punto(f"pie_{l}", CAB[f"punta_{l}"] * [1, 1, 0])          # el punto de la suela donde pivotea
                q[1] -= VELOCIDAD * (p * T)
                r.append(q)
            r = np.array(r)
            est = max(fn(p * T, T).estira for p in np.linspace(0, .999, 40))
            print(f"{nombre} estira {est:.3f} pie {l}: desliza {np.ptp(r[:, 1]) * 100:.2f} en y, {np.ptp(r[:, 0]) * 100:.2f} en x; altura {np.ptp(r[:, 2]) * 100:.2f}")


if __name__ == "__main__":
    deslizamiento()
