"""Los movimientos de las personas realistas, todos en un archivo: frente3d/arte/personas/movimientos.glb.

Mismos nombres, tiempos y maneras que los de la gente vieja (arte/gente/movimientos.py), con el esqueleto de esqueleto.py. Andar y esperar se hicieron
de nuevo; pelear, defenderse y morir están en pelea.py. Cada variante se llama "movimiento__manera"; una persona dice
sus maneras en orden (ropa/ETNIA.py) y para cada movimiento usa la primera que lo tenga, o el común. Ejemplo: la maya es ("arma", "suelto").

  Cómo anda y espera   arma (en la mano, colgando), escudo_arma, asta (parada al costado), escudo_asta, escudo_largo_asta (el escudo se ve de frente), libre (sin nada en las manos),
                       hombro (la herramienta al hombro derecho), carga (tablas al izquierdo), rollo (leyendo)
  Cómo pelea           (nada: con escudo), suelto (sin escudo), dos (el asta con las dos manos), sable (espada a dos manos), lanza (escudo, y la lanza en una mano, de punta)
  Tiro                 (nada: ballesta), arco, jabalina
  Los oficios          tablon (tablas al hombro izquierdo, en el hueso del escudo, y el martillo en la derecha; a veces las para en el suelo), tenazas (en la izquierda, y el mazo en la
                       derecha), pico (pelea a dos manos con cabo largo: va después de hombro), martillo (pelea a una mano: el golpe cae a plomo), y ballesta_oficio y arco_oficio
                       (tiran sin nada en el hueso del escudo; la flecha, en el de la vaina). Después de pico y de martillo va siempre suelto. Cuál con cuál: ropa/herramientas.py

Caminar tiene además tres edades: caminar_joven, caminar (el adulto) y caminar_mayor, que tropa.gd reparte por la cara de cada uno. Cómo se pasa de un movimiento
a otro, cómo se arranca, se frena y se dobla lo hace frente3d/guiones/gestos.gd. Lo que cuelga (faldas, capa, pelo) se pone acá donde iría y arrastre() lo hace
llegar tarde: vale para todos los movimientos, y no hay que pedirlo.

Tiempos del contrato (docs/analisis/03, 5.1, y 10): la simulación va a 12 cuadros por segundo; un ciclo de andar son 6 y avanza 0,75 casilleros
(Tropa.DE_EDAD), y acá dura el doble; el golpe cae a los 0,355 s; el tiro sale en el cuadro 4; morir son 6 cuadros de caída.

arte/personas/construir.sh movimientos. Con python solo, revisa que el pie apoyado no patine y que nada se estire de más; para probar
sin construir, borrador_mov.py, y para medir lo que se ve en la partida, medir_andar.py. GPL-3.0-or-later.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import numpy as np
import esqueleto as E
from esqueleto import unidad
from pose import _REP, CAB, COLA, PADRE, Pose, X, Y, Z, cuadro, cuerpo_rot, curva, giro, mezcla_rot, suave

RAIZ = pathlib.Path(__file__).resolve().parents[2]
SALIDA = RAIZ / "frente3d/arte/personas/movimientos.glb"
FPS = 30                                                        # los cuadros de la textura de la tropa: ni uno de más
sen = lambda x: np.sin(2 * np.pi * x)
cos = lambda x: np.cos(2 * np.pi * x)
V = lambda *a: np.array(a, float)


# ---------------------------------------------------------------- piezas comunes
def escudo_al_costado(P, vaiven=0.0, sube=0.0):
    """Escudo colgado del brazo izquierdo, mirando a la izquierda y algo adelante."""
    ho = P.punto("pecho", CAB["brazo_i"])
    Rc = giro(Z, np.degrees(np.arctan2(P.R["pecho"][1, 0], P.R["pecho"][0, 0])) * .6)
    pos = ho + Rc @ np.array([.088, -.075 - vaiven, -.212 + sube])
    P.escudo(pos, Rc @ np.array([.84, -.54, .08]), Rc @ np.array([.10, .06 + vaiven * .8, 1]))
    P.brazo_escudo(codo=Rc @ np.array([.30, .95, -.40]))


def escudo_largo(P, vaiven=0.0, sube=0.0):
    """El escudo largo de los zulúes: por delante del hombro y la pierna izquierdos y con la cara adelante, como en su dibujo del mapa."""
    ho = P.punto("pecho", CAB["brazo_i"])
    Rc = giro(Z, np.degrees(np.arctan2(P.R["pecho"][1, 0], P.R["pecho"][0, 0])) * .6)
    P.escudo(ho + Rc @ np.array([.068, -.158 - vaiven, -.205 + sube]), Rc @ np.array([.46, -.88, .10]), Rc @ np.array([.05, .09 + vaiven * .5, 1]))
    P.brazo_escudo(codo=Rc @ np.array([.55, .80, -.45]))


def brazo_colgando(P, l, adelante=0.0, afuera=9.0, flexion=18.0, cruza=.06, muneca=0.0):
    """Brazo suelto, en ejes del pecho: adelante y afuera desde la vertical, cuánto dobla el codo, y cuánto se quiebra la muñeca (positivo: la mano queda atrás)."""
    s = -1 if l == "d" else 1
    Rp = P.R["pecho"]
    P.hijo(f"brazo_{l}")
    d1 = Rp @ giro(X, -adelante) @ giro(Y, -s * afuera) @ np.array([0, 0, -1.0])
    lat = Rp @ X
    d2 = giro(lat, -flexion) @ d1
    d2 = unidad(d2 + Rp @ X * (-s) * cruza)
    l1, l2 = _REP[f"brazo_{l}"][3:]
    mun = P.h[f"brazo_{l}"] + d1 * l1 + d2 * l2
    v = unidad(d1 * l1 + d2 * l2)
    codo = unidad(d1 * l1 - v * np.dot(d1 * l1, v) + Rp @ Y * .01)
    P.brazo(l, mun, codo, palma=Rp @ np.array([-s * 1.0, .30, 0]), quiebre=muneca)


def pulso(f, cuando, ancho):
    """Un gesto que va y vuelve una vez por vuelta: 1 en ese momento, 0 lejos."""
    d = abs((f - cuando + .5) % 1 - .5) / ancho
    return float(np.cos(d * np.pi / 2) ** 2) if d < 1 else 0.0


# ---------------------------------------------------------------- andar
# Como camina una persona: el pie apoya más de la mitad del ciclo, entra con el talón y la rodilla casi estirada, rueda y sale por los dedos; la cadera
# sube cuando pasa sobre el pie apoyado y baja cuando los dos están abiertos, se corre hacia ese pie y cae del lado que va en el aire. El pecho gira al
# revés que la cadera, los brazos van contra las piernas y la cabeza queda quieta.
APOYO = .585                       # qué parte del ciclo está el pie en el suelo
# Cada edad, a su modo (Tropa.caminan; la edad la da la cara, y el paso va también en tropa.gd). El joven da el paso largo, rebota y suelta los brazos; el mayor va
# más corto, las rodillas algo dobladas, el tronco adelante y los pies cerca del suelo
_EDAD = dict(paso=.75, rebote=1.0, brazos=1.0, gira=1.0, alza=1.0, inclina=0.0, ancho=.040, baja=0.0, cabeza=0.0)
ADULTO = _EDAD
JOVEN = {**_EDAD, **dict(paso=.80, rebote=1.25, brazos=1.22, gira=1.15, alza=1.20, inclina=-.8, ancho=.036)}
MAYOR = {**_EDAD, **dict(paso=.67, rebote=.70, brazos=.62, gira=.72, alza=.78, inclina=5.0, ancho=.050, baja=.007, cabeza=3.0)}


def pie_marcha(p, largo=.75, alza=1.0):
    """Un pie a lo largo del ciclo; p = 0, apoya el talón. Devuelve (y, altura de la suela, alza del talón)."""
    y0 = -.267 * largo                                          # dónde apoya el talón, respecto de la cadera
    k = largo / .75
    if p < APOYO:
        return y0 + largo * p, 0.0, curva(p, [(0, -21 * k), (.035, -12 * k), (.085, 0), (.27, 0), (.36, 5), (.47, 24 * k), (APOYO, 54 * k)])
    q = (p - APOYO) / (1 - APOYO)
    ye, vel = y0 + largo * APOYO, largo * (1 - APOYO)
    # sale con la velocidad del suelo y vuelve a entrar con ella: no hay tirón al apoyar
    y = (1 + 2 * q) * (1 - q) ** 2 * ye + q * (1 - q) ** 2 * vel + q * q * (3 - 2 * q) * y0 + q * q * (q - 1) * vel * .8
    return y, max(curva(q, [(0, 0), (.16, .012), (.42, .040 * alza), (.66, .032 * alza), (.88, .010), (1, 0)]), 0), curva(q, [(0, 54 * k), (.13, 60 * k), (.36, 38 * k), (.60, 6), (.84, -17 * k), (1, -21 * k)])


def piernas_marcha(P, f, ancho=.040, largo=.75, alza=1.0):
    for l, s, d in (("d", -1, 0), ("i", 1, .5)):
        y, z, al = pie_marcha((f + d) % 1, largo, alza)
        P.pierna(l, (s * ancho, y, z), al, giro_pie=s * 6, rodilla=(s * .10, -1, .2))


def tronco_marcha(P, f, inclina=4.0, torso_giro=11, baja=0.0, e=ADULTO):
    """La cadera se corre sobre el pie que apoya, gira con la pierna que va y cae del lado que está en el aire; la cintura, el pecho y los hombros van al revés y
    cada uno un poco después que el de abajo; la cabeza queda quieta."""
    inclina, baja, g, b = inclina + e["inclina"], baja + e["baja"], e["gira"], e["rebote"]
    torso_giro = torso_giro * g
    P.tronco(pos=(-.014 * sen(f - .03), .005 * cos(2 * (f - .10)), -.0265 - baja + (.0125 * b - baja * .4) * cos(2 * (f - .295)) + min(0, 1 - b) * .004),
             cadera=(inclina * .5 + 1.4 * cos(2 * (f - .06)), 7.5 * g * cos(f), 4.6 * g * sen(f - .02)),
             columna=(inclina * .3 - .7 * cos(2 * (f - .10)), -torso_giro * .75 * cos(f - .035), -3.4 * g * sen(f - .035)),
             pecho=(inclina * .2 - 1.3 * b * cos(2 * (f - .13)), -torso_giro * .90 * cos(f - .065), -2.8 * g * sen(f - .06)),
             cabeza=(5 + e["cabeza"] + 1.2 * cos(2 * (f - .17)), 1.5 * cos(f), .8 * sen(f - .1)), mirada=.90)
    for l in "di":
        P.hombro(l, 2.0 * b * cos(2 * (f - .11)), 5 * e["brazos"] * vaiven(f - .02, l))


def vaiven(f, l):
    """Del brazo: 1 adelante, -1 atrás. Va contra la pierna de su lado, apenas después."""
    return -cos(f - .035) * (1 if l == "d" else -1)


def brazo_marcha(P, f, l, cuanto=1.0, muneca=1.0):
    """Suelto de verdad: el codo llega después que el hombro y la mano después que el codo; adelante dobla y cruza un poco, atrás se estira sin trabarse."""
    v, codo, mano = vaiven(f - .02, l), vaiven(f - .10, l), vaiven(f - .19, l)
    brazo_colgando(P, l, (-3 + 21 * v) * cuanto, 11 - 2 * v, 27 + (13 * codo + 3 * cos(2 * (f - .16))) * cuanto, cruza=.10 + .10 * codo, muneca=-(2 + 13 * mano * cuanto) * muneca)


def caminar(t, T, e=ADULTO):
    f = t / T
    P = Pose()
    tronco_marcha(P, f, e=e)
    piernas_marcha(P, f, e["ancho"], e["paso"], e["alza"])
    brazo_marcha(P, f, "d", e["brazos"])
    escudo_al_costado(P, .024 * e["brazos"] * cos(f - .06), .009 * e["rebote"] * cos(2 * f - .52) + .010)
    P.espada_en_mano(False)
    P.faldas()
    P.capa(10 + 3 * cos(2 * (f - .2)), 3 * sen(f - .1))
    P.vaina(True, (-9 * cos(f + .4) - 6 - 3 * cos(2 * f), 3 * sen(f)))
    return P


# ---------------------------------------------------------------- esperar
def respira(f, cuantas=2, tarde=0.0):
    """El aire entra más rápido de lo que sale. Dos por vuelta: con el ritmo de Gestos.espera, una cada tres o cuatro segundos."""
    return (sen(cuantas * (f - tarde)) + .28 * sen(2 * cuantas * (f - tarde) + .08)) / 1.1


def parado(f, peso, resp, mira, gira=0.0, inc=0.0):
    """De pie, con el peso en una pierna: -1 en la derecha, 1 en la izquierda. La cadera se corre hacia ésa y sube de ese lado, los hombros van al
    revés y la otra rodilla afloja. El pecho acompaña a la mirada, y nadie está del todo quieto: se hamaca apenas sobre los pies."""
    P = Pose()
    a = abs(peso)
    hx, hy = .0022 * sen(3 * f + .1) + .0014 * sen(5 * f), .0026 * sen(2 * f + .3) + .0016 * sen(3 * f + .6)
    P.tronco(pos=(.026 * peso + hx, .004 + hy, -.0085 - .0045 * a + .0010 * resp), cadera=(1.5 + inc, gira - 3 * peso + .06 * mira[0], -4.4 * peso), columna=(-1.0 + .5 * resp - 90 * hy, 1.5 * peso + .10 * mira[0], 3.6 * peso - 70 * hx),
             pecho=(-1.5 - 1.7 * resp, 2.5 * peso + .13 * mira[0], 2.6 * peso), cabeza=(4 - .6 * resp + inc + 1.2 * sen(f + .2), mira[0], mira[1] + .05 * mira[0]), mirada=.93)
    for l in "di":
        P.hombro(l, 2.3 * resp - (1.6 if (l == "i") == (peso > 0) else 0) * a, -1.2 * resp)
    d, i = max(-peso, 0), max(peso, 0)                          # cuánto carga cada una
    P.pierna("d", (-.066 + .012 * d, .010 - .030 * i, 0), 3 * i, -13 - 5 * i, rodilla=(-.24, -1, .1))
    P.pierna("i", (.070 - .012 * i, -.012 - .030 * d, 0), 3 * d, 15 + 5 * d, rodilla=(.26, -1, .1))
    return P


def _fin_parado(P, peso):
    P.espada_en_mano(False)
    P.faldas()
    P.capa(1.5, 1.2 * peso)
    P.vaina(True, (1.2 * peso, 0))
    return P


def brazo_quieto(P, l, f, peso=0.0, gesto=0.0):
    """Cuelga con su propio peso: el codo apenas doblado, la mano floja, y se mueve lo que lo mueven el pecho y la cadera, un poco tarde. gesto: lo levanta apenas."""
    s, t = (1, 0) if l == "d" else (-1, .21)
    r = respira(f, tarde=.06 + t * .1)
    brazo_colgando(P, l, 1 + 1.3 * r - 2.2 * peso * s + 1.4 * sen(3 * f + t) + 5 * gesto, 8.5 + .9 * r + 1.2 * peso * s, 15 + 12 * t + 2.0 * sen(f + t) + 1.6 * r + 14 * gesto, cruza=.10,
                   muneca=-(5 + 2.5 * sen(2 * f + t + .2) + 8 * gesto))


def quieto(t, T):
    f = t / T
    r = respira(f)
    peso = curva(f, [(0, -1), (.40, -.90), (.56, .8), (.86, .9)], 1)
    P = parado(f, peso, r, (curva(f, [(0, -8), (.13, -18), (.27, -16), (.40, 13), (.52, 24), (.64, 19), (.80, -2)], 1), 1.5 * sen(f)))
    brazo_quieto(P, "d", f, peso)
    escudo_al_costado(P, .004 * r, .004 * r + .014 * pulso(f, .70, .07))      # y se acomoda la correa
    return _fin_parado(P, peso)


def quieto_2(t, T):
    """Descansa con el escudo plantado delante y las dos manos en el borde de arriba."""
    f = t / T
    r = respira(f)
    peso = curva(f, [(0, .9), (.35, .9), (.5, -.6), (.85, -.6)], 1)
    P = parado(f, peso, r, (curva(f, [(0, 15), (.22, 20), (.40, -14), (.62, -20), (.82, 6)], 1), 0), inc=2)
    P.hombro("d", 1.2 * r, 9)
    P.hombro("i", 1.2 * r, 9)
    P.escudo((.016, -.205, .420), (.03, -1, .10), (.02, .13, 1))
    borde = lambda x: P.h["escudo"] + P.R["escudo"] @ np.array([x, -.016, .236 - x * x * 1.6])
    P.brazo_mango("d", borde(-.046), (-.80, .35, -.45), (1, .10, .05))
    P.brazo_mango("i", borde(.050), (.80, .35, -.45), (-1, .10, .05))
    return _fin_parado(P, peso)


def quieto_3(t, T):
    """Espera con el puño en la cadera, cargado en la otra pierna y mirando para el otro lado."""
    f = t / T
    r = respira(f, tarde=.15)
    peso = curva(f, [(0, 1), (.45, 1), (.6, .3), (.9, .3)], 1)
    P = parado(f, peso, r, (curva(f, [(0, 20), (.30, 26), (.48, -4), (.66, -14), (.86, 12)], 1), 2))
    P.hombro("d", 4 + 1.4 * r)
    en_cadera(P, "d")
    escudo_al_costado(P, .004 * r, .003 * r)
    return _fin_parado(P, peso)


# ---------------------------------------------------------------- en guardia, con la espada en la mano
G_PIES = {"d": (-.070, .115, 0), "i": (.062, -.106, 0)}
G_PUNO, G_HOJA, G_CODO = np.array([-.199, -.144, .675]), np.array([-.22, -.30, .93]), np.array([-.55, .55, -.75])
G_ESC, G_CARA, G_ALTO = np.array([.052, -.246, .662]), np.array([.30, -1, .10]), np.array([.05, .16, 1])


def guardia_base(P, yaw=-22, puno=G_PUNO, hoja=G_HOJA, codo=G_CODO, esc=G_ESC, cara=G_CARA, alto=G_ALTO):
    P.brazo_mango("d", puno, codo, hoja)
    P.espada_en_mano(True)
    P.escudo(esc, cara, alto)
    P.brazo_escudo(codo=codo_escudo(P))


def codo_escudo(P):
    """El codo va del lado de adentro del escudo, hacia abajo y despegado de las costillas."""
    c = P.R["escudo"] @ np.array([0, 1.0, 0])                # hacia el cuerpo
    return unidad(c * .35 + np.array([.75, .10, -.85]))


def avanzar(t, T):
    """Marcha hacia la pelea: el escudo por delante y la espada desnuda recostada en el hombro, lejos del de al lado."""
    f = t / T
    P = Pose()
    tronco_marcha(P, f, 7, 6, .010)
    piernas_marcha(P, f)
    b = np.array([0, 0, P.h["cadera"][2] - CAB["cadera"][2] + .042])
    # el puño delante de la clavícula y la hoja hacia atrás y arriba, apoyada; se mece con el paso
    P.brazo_mango("d", np.array([-.183, -.137, .702]) + b + [.004 * sen(f), .010 * cos(f), .008 * cos(2 * f - .4)],
                  np.array([-.70, .35, -.65]), np.array([.02 + .03 * sen(f), .70 + .03 * cos(2 * f), .70]))
    P.espada_en_mano(True, inclina=0)
    P.escudo(G_ESC + b + [.030, .012 - .008 * cos(f), -.030 + .008 * cos(2 * f - .45)], G_CARA + [.25, 0, 0], G_ALTO + [0, .04 * cos(2 * f), 0])
    P.brazo_escudo(codo=codo_escudo(P))
    P.faldas()
    P.vaina(False, (-9 * cos(f + .4) - 6, 3 * sen(f)))
    return P


# ---------------------------------------------------------------- ballesta: 11 cuadros de cadencia, el tiro sale en el 4
TIRO = .27
BALLESTA = 1.15                    # algo más grande que la real: a la cámara de juego dice que éste no es un espadachín


def tirar(t, T):
    P = Pose()
    k = lambda *c: curva(t, c)
    apunta = k((0, 0), (.13, .92), (.19, 1), (TIRO, 1), (.40, .92), (.54, 0), (T, 0))
    carga = k((0, 0), (.50, 0), (.60, 1), (.80, 1), (.90, 0), (T, 0))
    culata = k((0, 0), (TIRO, 0), (TIRO + .035, 1), (.44, 0), (T, 0))
    P.tronco(pos=(0, .006 - .010 * apunta + .014 * culata, -.036 - .014 * carga), cadera=(2 + 8 * carga, -26, 0), columna=(2 + 5 * carga - 4 * culata, -8 * apunta, 0),
             pecho=(1 + 5 * carga - 5 * culata, -8 * apunta, 0), cabeza=(4 + 18 * carga + 3 * apunta, 2, -7 * apunta), mirada=.9)
    P.hombro("d", 6 * apunta, 6 * apunta)
    P.hombro("i", 3 * apunta, 10 * apunta)
    P.pierna("d", (-.064, .098, .000), 0, -34, rodilla=(-.5, -1, .1))
    P.pierna("i", (.058, -.092, .000), 0, 6, rodilla=(.10, -1, .1))
    # el arma: baja sobre el pecho, o al hombro
    o_b, o_a = np.array([-.013, -.240, .640]), np.array([-.062, -.215, .868])
    d_b, d_a = unidad(np.array([.34, -.88, -.30 - .35 * carga])), np.array([.03, -1, .0])
    ade = unidad(d_b * (1 - apunta) + d_a * apunta + np.array([0, 0, .10 * culata]))
    o = o_b * (1 - apunta) + o_a * apunta - ade * .022 * culata + np.array([0, -.045, -.03]) * carga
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
    b = P.punto("pecho", (.000, .135, .699))
    P.escudo(b, P.R["pecho"] @ np.array([0, 1, .10]), P.R["pecho"] @ np.array([.22, -.10, 1]))
    P.faldas()
    P.vaina(True, (2 * culata, 0))
    return P


# ---------------------------------------------------------------- las maneras: qué cambia en los brazos según lo que lleva
def sin_escudo(P):
    for d in (P.R, P.h, P.esc):
        d.pop("escudo", None)


def pecho(P, *p):
    return P.punto("pecho", p)


def colgado(P, l, f, anda, hacia=None):
    """Suelto al costado; andando, contra la pierna de su lado. hacia: la dirección de lo que lleva."""
    g = pulso(f, .70, .07) if hacia is not None else pulso(f, .30, .06) * .5
    if anda:
        brazo_marcha(P, f, l, anda if hacia is None else anda * .55, 1 if hacia is None else 0)
    else:
        brazo_quieto(P, l, f, gesto=g)
    if hacia is not None:                                       # lo que lleva pesa: el brazo no se estira del todo, y parado cada tanto lo levanta y lo acomoda
        P.brazo_mango(l, P.mango(l) + V(-.012 if l == "d" else .012, .006 if anda else -.004, .036 + (0 if anda else .016 * g)), P.R["pecho"] @ V(-.30 if l == "d" else .30, 1, -.35), P.R["cadera"] @ V(*hacia), nudillos=P.R["pecho"] @ V(0, .42, -1))


def en_cadera(P, l):
    s = -1 if l == "d" else 1
    palma = P.R["cadera"] @ V(-s * 1.0, .05, .05)
    P.brazo(l, P.punto("cadera", (s * .140, .022, .612)), V(s, .42, -.05), palma=palma)
    # los dedos van para adelante, sobre el cinto: si siguieran al antebrazo, se clavarían en la panza
    rd, rs = _REP[f"mano_{l}"]
    P.R[f"mano_{l}"] = cuadro(P.R["cadera"] @ unidad(V(-s * .10, -1, -.42)), palma) @ cuadro(rd, np.cross(rs, rd) * (1 if l == "d" else -1)).T
    P.mano(l, .55)


def lee(P, f, anda):
    """El rollo abierto delante del pecho; parado, lo tiene con las dos manos."""
    pos = pecho(P, .010, -.242, .702 + .004 * sen(2 * f))
    R = P.escudo(pos, P.R["pecho"] @ V(0, .34, .94), P.R["pecho"] @ V(0, -.94, .34))
    P.brazo_mango("i", pos + R @ V(-.098, .012, -.040), V(.60, .30, -.75), P.R["pecho"] @ V(-.25, -.5, .8))
    if anda:
        colgado(P, "d", f, True)
    else:
        P.brazo_mango("d", pos + R @ V(.098, .012, -.040), V(-.60, .30, -.75), P.R["pecho"] @ V(.25, -.5, .8))
    P.espada_en_mano(False)


def de_plano(P):
    """Colgando, la hoja va acostada: es como se la ve desde arriba."""
    P.R["espada"] = P.R["espada"] @ giro(Z, 90)


def lleva(manera, cual, e=ADULTO):
    """cual: 1, 2 o 3 (esperando) o "anda". e: la edad, para andar."""
    anda = e["brazos"] if cual == "anda" else 0
    base = (lambda t, T: caminar(t, T, e)) if anda else quieto_3 if cual == 2 else quieto

    def fn(t, T):
        f = t / T
        P = base(t, T)
        P.vaina(manera == "libre", (-9 * cos(f + .4) - 6 if anda else 0, 0))
        escudo = manera.startswith("escudo")
        g = 0 if anda else pulso(f, .70, .07)                      # se acomoda lo que lleva
        bote = .007 * e["rebote"] * cos(2 * f - .52) if anda else .003 * respira(f, tarde=.05) + .016 * g
        if manera.startswith("escudo_largo"):
            escudo_largo(P, .012 * cos(f - .1) if anda else .002 * sen(f), bote)
        if not escudo:
            sin_escudo(P)
            if manera != "carga":
                if cual == 2:
                    en_cadera(P, "i")
                else:
                    colgado(P, "i", f, anda)
        if manera.endswith("arma"):
            if cual == 3:
                P.brazo_mango("d", pecho(P, -.168, -.159, .714), V(-.70, .35, -.65), P.R["pecho"] @ V(-.16, .72, .68))
            else:
                colgado(P, "d", f, anda, (-.12, -.80, -.58))
            P.espada_en_mano(True, inclina=0)
            if cual != 3:
                de_plano(P)
        elif manera.endswith("asta"):
            y = .026 * e["brazos"] * cos(f - .12) if anda else .004 * sen(f + .1) - .012 * g
            P.brazo_mango("d", pecho(P, -.186, -.128 + y, .675 + bote), V(-.62, .55, -.60), V(-.05, .03 + 1.4 * y, 1))
            P.espada_en_mano(True, inclina=0)
            if cual == 3 and not escudo:
                P.brazo_mango("i", pecho(P, -.129, -.183, .773), V(.55, -.30, -.70), V(.3, 0, 1))
        elif manera == "hombro":
            P.brazo_mango("d", pecho(P, -.178, -.141, .706 + bote), V(-.70, .35, -.65), P.R["pecho"] @ V(-.20 + .03 * sen(f - .1), .70, .68 + (.05 * cos(2 * f - .6) if anda else .04 * g)))
            P.espada_en_mano(True, inclina=0)
        elif manera == "carga":
            P.brazo("i", pecho(P, .146, -.159, .846 + bote), V(.75, -.10, -.65), palma=V(-.25, -.1, 1))
            colgado(P, "d", f, anda, (-.12, -.80, -.58))
            P.espada_en_mano(True, inclina=0)
        elif manera == "rollo":
            lee(P, f, anda)
        else:                                                    # libre
            if cual == 3:                                        # las manos juntas adelante
                P.brazo("d", pecho(P, -.042, -.137, .621), V(-.75, .45, -.4), palma=V(.6, .7, 0))
                P.brazo("i", pecho(P, .039, -.151, .629), V(.75, .45, -.4), palma=V(-.6, .7, 0))
            elif cual != 2:
                colgado(P, "d", f, anda)
            P.espada_en_mano(False)
        P.faldas()
        P.capa(10 + 3 * cos(2 * (f - .2)), 3 * sen(f - .1)) if anda else P.capa(1.5)
        return P
    return fn


def reposo(t, T):
    """No es una pose: por cada hueso, dónde está su articulación y qué clase es, para que el sombreador sepa cómo mezclarlo (arte/normandos/huesos.gdshaderinc). La
    clase va en el tamaño: 1 el cuerpo, 2 lo rígido que lleva, 3 lo que cuelga, 4 la pierna derecha con su falda, 5 la izquierda; y sumado, cuánto acompaña a la
    cabeza cuando se da vuelta (0 a .9)."""
    return CLASE


_arriba = {"cabeza": 1.0, "pelo": .95, "cuello": .82, "columna": .30, "capa": .55, "capa_baja": .35, "cadera": 0, "raiz": 0, "vaina": 0, "vaina_mango": 0}
CLASE = {}
for _h in E.HUESOS:
    _pierna = _h.split("_")[0] in ("muslo", "pierna", "pie", "punta", "falda")
    _c = (4 if _h.endswith("_d") else 5) if _pierna else 2 if _h in E.ORIGEN else 3 if _h in ("capa", "capa_baja", "pelo") else 1
    CLASE[_h] = np.block([[np.eye(3) * (_c + .9 * (0 if _pierna else _arriba.get(_h, .64))), CAB[_h][:, None]], [np.zeros((1, 3)), np.ones((1, 1))]])


# ---------------------------------------------------------------- pelear
def suelto(base):
    """Sin escudo: el brazo izquierdo queda en guardia, donde lo tendría."""
    def fn(t, T):
        P = base(t, T)
        sin_escudo(P)
        return P
    return fn


def _por_afuera(P, d, i, hacia=(-.62, -1, .10), izq=.15, aire=.026, tope=.20):
    """El asta pasa por delante de la coraza y no por adentro: corre la mano derecha hacia adelante y afuera, y la izquierda apenas, lo justo para que
    ni el palo ni el puño se metan en el tronco (pose._TRONCO). Siempre para el mismo lado, así de un cuadro al otro no salta. Se probaron cinco rumbos."""
    va = P.R["pecho"] @ unidad(V(*hacia))
    u = np.linspace(-.35, 1.1, 17)[:, None]
    s = np.linspace(0, tope, 41)
    h = [max(P._hondo((d + va * x) * (1 - u) + (i + va * x * izq) * u, aire)[0].max(), P._hondo(d + va * x + V(0, .012, 0), aire + .016)[0].max()) for x in s]
    k = next((j for j, x in enumerate(h) if x <= 0), len(s) - 1)
    x = s[k] if not k or h[k] > 0 else s[k - 1] + (s[k] - s[k - 1]) * h[k - 1] / (h[k - 1] - h[k])
    return d + va * x, i + va * x * izq


def _dos(base, der, izq, codo_d=(-.60, .60, -.50), codo_i=(.60, .10, -.80), al_pecho=False, afuera=True):
    """El asta con las dos manos: dónde va cada una; la punta sale del lado de la izquierda. afuera: que no atraviese la coraza (en la guardia alta va por encima del hombro)."""
    def fn(t, T):
        P = base(t, T)
        sin_escudo(P)
        d, i = (np.asarray(q(t, T) if callable(q) else q, float) for q in (der, izq))
        if al_pecho:
            d, i = P.punto("pecho", d), P.punto("pecho", i)
        if afuera:
            d, i = _por_afuera(P, d, i)
        P.brazo_mango("d", d, V(*codo_d), i - d)
        P.espada_en_mano(True, inclina=0)
        P.brazo_mango("i", P.mango("d") + unidad(i - d) * np.linalg.norm(i - d), V(*codo_i), i - d)
        return P
    return fn


def _sable(base, puno, hoja, al_pecho=False, abre=.062):
    """Las dos manos en el mango, una abajo de la otra. abre: a qué distancia."""
    def fn(t, T):
        P = base(t, T)
        sin_escudo(P)
        p, h = (np.asarray(q(t, T) if callable(q) else q, float) for q in (puno, hoja))
        if al_pecho:
            p, h = P.punto("pecho", p), P.R["pecho"] @ h
        P.brazo_mango("d", p, V(-.75, .30, -.55), h)
        z = P.espada_en_mano(True, inclina=0)
        P.brazo_mango("i", P.mango("d") - z * abre, V(.75, .25, -.60), z)
        return P
    return fn


def _lanza(base, mano, punta, codo=(-.80, .35, -.50), al_pecho=False, escudo=None):
    """Escudo, y la lanza en la derecha, de punta: dónde va el puño y para dónde apunta. El resto del cuerpo, el de base. escudo: por dónde va, si no es donde lo pone base."""
    def fn(t, T):
        P = base(t, T)
        if escudo:
            P.escudo(*(q(t, T) for q in escudo))
            P.brazo_escudo(codo=codo_escudo(P))
        m, h, c = (np.asarray(q(t, T) if callable(q) else q, float) for q in (mano, punta, codo))
        if al_pecho:
            m = P.punto("pecho", m)
        P.brazo_mango("d", m, c, h)
        P.espada_en_mano(True, inclina=0)
        return P
    return fn


# marchar hacia la pelea. Las guardias, los golpes, las defensas y las caídas de cada manera están en pelea.py
AVANZAN = {
    "suelto": suelto(avanzar),
    "dos": _dos(avanzar, (-.143, -.041, .665), (.042, -.223, .792), al_pecho=True),
    "sable": _sable(avanzar, (-.088, -.174, .665), (-.10, .35, .93), al_pecho=True),
    "pico": _sable(avanzar, (-.108, -.176, .690), (-.30, .16, .94), al_pecho=True, abre=.112),
    "lanza": _lanza(avanzar, (-.190, -.110, .690), lambda t, T: V(-.02 + .02 * sen(t / T), -.42, .90), al_pecho=True),
}


SUELTA_ARCO = .44                  # la flecha persa y la egipcia salen en el cuadro 6


def arco(t, T):
    P = Pose()
    k = lambda *c: curva(t, c)
    a = k((0, 0), (.13, .9), (.20, 1), (.62, 1), (.80, 0), (T, 0))
    tensa = k((0, 0), (.14, 0), (.36, 1), (SUELTA_ARCO, 1), (SUELTA_ARCO + .035, .82), (.62, .6), (T, 0))
    P.tronco(pos=(0, .004 - .010 * a, -.034), cadera=(2, -30 - 18 * a, 0), columna=(1, -13 * a, 0), pecho=(-1 - 2 * a, -15 * a, 0), cabeza=(3, -4 * a, -6 * a), mirada=.95)
    P.hombro("d", 8 * a, -4 * a)
    P.hombro("i", 5 * a, 6 * a)
    P.pierna("d", (-.055, .113, .000), 0, -58, rodilla=(-.8, -1, .1))
    P.pierna("i", (.041, -.110, .000), 0, -6, rodilla=(.05, -1, .1))
    o = V(.150, -.200, .590) * (1 - a) + V(.040, -.335, .868) * a              # bajo, al costado: más adentro, la punta de abajo se mete en la falda
    ade = unidad(V(.25, -.90, -.35) * (1 - a) + V(-.02, -1, .03) * a)
    arr = V(-.16 - .30 * (1 - a), 0, 1)
    arr = unidad(arr - ade * np.dot(arr, ade))
    R = np.stack([np.cross(-ade, arr), -ade, arr], 1)
    P.brazo_mango("i", o, V(.45, .25, -.80), arr)
    o = P.mango("i")
    P.suelto("ballesta", o, R, 1.10)
    cuerda = o - ade * .150 + V(0, 0, .010)
    cara = pecho(P, -.042, -.085, .885)
    m = cuerda * (1 - tensa) + cara * tensa
    if t < .13:                                                # la mano sube con la flecha
        m = m * (t / .13) + pecho(P, -.129, -.130, .675) * (1 - t / .13) + P.R["pecho"] @ V(-.02, -.075, 0) * np.sin(np.pi * t / .13)
    if t > .62:
        b = float(suave(.62, .85, t))
        m = m * (1 - b) + pecho(P, -.129, -.130, .675) * b
        m = m + P.R["pecho"] @ V(-.02, -.075, 0) * np.sin(np.pi * b)             # y no por adentro de la coraza
    P.brazo_mango("d", m, V(-.80, .60, .15), V(.20, -.25, .95))
    m = P.mango("d")
    if .05 < t < SUELTA_ARCO:
        d = unidad(o - m)
        e = unidad(np.cross(d, Z))
        P.suelto("escudo", m + d * .12, np.stack([e, -d, np.cross(e, -d)], 1))
    P.espada_en_mano(False)
    P.faldas()
    P.vaina(True, (0, 0))
    return P


# ---------------------------------------------------------------- los oficios: lo que cargan. Cómo se defienden con la herramienta: pelea.py, PICO y MARTILLO
LARGO_TABLA = .495                                              # medio largo de los tablones (ropa/herramientas.py): parados, apoyan en el suelo


def _marco(z, x):
    z = unidad(z)
    x = unidad(x - z * np.dot(x, z))
    return np.stack([x, np.cross(z, x), z], 1)


def oficio(manera, cual, e=ADULTO):
    """tablon y tenazas. cual: 1, 2 o 3 (esperando) o "anda". e: la edad, para andar."""
    anda = e["brazos"] if cual == "anda" else 0
    base = (lambda t, T: caminar(t, T, e)) if anda else quieto_3 if cual == 2 else quieto

    def fn(t, T):
        f = t / T
        P = base(t, T)
        P.vaina(False, (-9 * cos(f + .4) - 6 if anda else 0, 0))
        sin_escudo(P)
        bote = .006 * e["rebote"] * cos(2 * f - .4) if anda else .002 * sen(2 * f)
        Rp = P.R["pecho"]
        if manera == "tablon":
            if cual == 2:                                       # paradas a su izquierda, con la mano arriba del canto
                x, y = .245, -.075
                P.suelto("escudo", V(x, y, LARGO_TABLA + .001), _marco(V(.02, .03, 1), V(.35, 1, 0)))
                P.brazo_mango("i", V(x + .002, y - .052, .755), V(.80, .45, -.60), V(.02, .03, 1))
                P.mano("i", .74)
            else:                                               # de plano sobre el hombro, un poco levantadas adelante; la mano las sujeta por abajo
                o = pecho(P, .124, -.012, .852 + bote * .6)
                R = _marco(Rp @ V(.10, -1, .16 + .02 * (sen(2 * f) if anda else 0)), Rp @ V(-1, -.10, .10))          # el origen es la cara de abajo, la que apoya
                P.suelto("escudo", o, R)
                P.brazo_mango("i", o + R[:, 2] * .150 - R[:, 0] * .036 + R[:, 1] * .004, V(.85, -.10, -.55), R[:, 2])
                P.mano("i", .72)
        else:
            if cual == 2:                                       # se mira la pieza: las tenazas levantadas delante de la panza
                P.brazo_mango("i", pecho(P, .120, -.165, .655 + bote), V(.65, .40, -.65), Rp @ V(-.42, -.74, .34))
            else:
                colgado(P, "i", f, anda, (.10, -.88, -.46))
            z = P.R["mano_i"] @ _REP["mano_i"][1]
            P.suelto("escudo", P.mango("i") + z * .004, _marco(z, P.R["cadera"] @ V(1, .0, .0)))
        if cual == 3:                                           # el martillo, al hombro derecho
            P.brazo_mango("d", pecho(P, -.168, -.159, .714), V(-.70, .35, -.65), Rp @ V(-.16, .72, .68))
        elif cual == 2 and manera == "tablon":
            en_cadera(P, "d")
        else:
            colgado(P, "d", f, anda, (-.12, -.80, -.58))
        P.espada_en_mano(not (cual == 2 and manera == "tablon"), inclina=0)
        if cual != 3:
            de_plano(P)
        P.faldas()
        P.capa(10 + 3 * cos(2 * (f - .2)), 3 * sen(f - .1)) if anda else P.capa(1.5)
        return P
    return fn


def _tira_el_oficio(base, flecha):
    """Ballesta o arco, con lo que cargaba en el suelo: el hueso del escudo queda escondido, y la flecha va en el de la vaina."""
    def fn(t, T):
        P = base(t, T)
        P.vaina(False)
        if flecha and "escudo" in P.R:
            P.suelto("vaina_mango", P.h["escudo"], P.R["escudo"], P.esc["escudo"])
        sin_escudo(P)
        return P
    return fn


def _lanza_el_oficio(base):
    """La jabalina, con las manos libres: la que tira va en el hueso de la ballesta, y su herramienta y lo que cargaba quedan escondidos hasta que termina."""
    def fn(t, T):
        P = base(t, T)
        P.vaina(False)
        P.suelto("ballesta", P.h["espada"], P.R["espada"], P.esc["espada"])
        P.espada_en_mano(False)
        sin_escudo(P)
        P.mano("i", .55)
        return P
    return fn


# ---------------------------------------------------------------- la lista
CLIPS = {
    "quieto-loop": (quieto, 4.0),
    "quieto_2-loop": (quieto_2, 6.0),
    "quieto_3-loop": (quieto_3, 5.0),
    "caminar-loop": (caminar, 1.0),                             # el doble de lo que tarda en la partida: así hay treinta cuadros por ciclo, y el pie no se corre entre uno y otro
    "avanzar-loop": (avanzar, 1.0),
    "ballesta": (tirar, 11 / 12),
    "reposo": (reposo, 1 / FPS),
}
EDADES = {"caminar_joven": JOVEN, "caminar_mayor": MAYOR}
for _n, _e in EDADES.items():
    CLIPS[f"{_n}-loop"] = ((lambda e: lambda t, T: caminar(t, T, e))(_e), 1.0)
for _m in ("arma", "escudo_arma", "asta", "escudo_asta", "escudo_largo_asta", "libre", "hombro", "carga", "rollo"):
    for _c, _n, _T in ((1, "quieto", 4.0), (2, "quieto_2", 4.0), (3, "quieto_3", 4.0), ("anda", "caminar", 1.0)):
        CLIPS[f"{_n}__{_m}-loop"] = (lleva(_m, _c), _T)
    for _n, _e in EDADES.items():
        CLIPS[f"{_n}__{_m}-loop"] = (lleva(_m, "anda", _e), 1.0)
for _m, _fn in AVANZAN.items():
    CLIPS[f"avanzar__{_m}-loop"] = (_fn, 1.0)
import pelea

CLIPS.update(pelea.clips())
CLIPS["ballesta__arco"] = (arco, 11 / 12)
CLIPS.update(pelea.tiros(tirar, arco, 11 / 12))

for _m in ("tablon", "tenazas"):
    for _c, _n, _T in ((1, "quieto", 4.0), (2, "quieto_2", 4.0), (3, "quieto_3", 4.0), ("anda", "caminar", 1.0)):
        CLIPS[f"{_n}__{_m}-loop"] = (oficio(_m, _c), _T)
    for _n, _e in EDADES.items():
        CLIPS[f"{_n}__{_m}-loop"] = (oficio(_m, "anda", _e), 1.0)
for _n in ("ballesta", "ballesta_2", "ballesta_3"):
    for _m, _f in (("ballesta_oficio", False), ("arco_oficio", True)):
        CLIPS[f"{_n}__{_m}"] = (_tira_el_oficio(CLIPS[_n + "__arco" if _f else _n][0], _f), 11 / 12)
    CLIPS[f"{_n}__jabalina_oficio"] = (_lanza_el_oficio(CLIPS[_n + "__jabalina"][0]), 11 / 12)


# ---------------------------------------------------------------- escritura
# Lo que cuelga llega tarde: cada hueso de tela o de pelo es un péndulo que persigue a donde lo pone la pose, se pasa y se asienta. Va horneado: en la partida no
# cuesta nada, y vale para todos los movimientos, también los de pelear y caer. hueso: (qué tan firme, en radianes por segundo; cuánto se frena, 1 es sin
# rebote; cuántos grados puede quedar lejos)
CUELGAN = {"capa": (15, .42, 22), "capa_baja": (11, .34, 32), "pelo": (15, .34, 34), "falda_del_d": (24, .62, 9), "falda_del_i": (24, .62, 9), "falda_tra_d": (20, .52, 13), "falda_tra_i": (20, .52, 13)}
PASOS = 6                                                       # por cuadro
SE_ACOMODA = 8                                                  # cuadros antes del golpe en los que lo que cuelga va a donde lo tiene ese golpe


def arrastre(Ps, dt, ciclo, entra=None, sale_en=None, anota=None):
    """dt: los segundos de verdad entre dos cuadros. entra: cómo viene cada hueso, {hueso: (dónde está su punta, a qué velocidad)}; sale_en, dónde tiene que terminar: así un golpe
    sigue a otro sin que la capa salte. anota = (cuadro, diccionario): deja ahí cómo iba en ese cuadro."""
    n = len(Ps)
    for h, (w, z, tope) in CUELGAN.items():
        eje = COLA[h] - CAB[h]
        if h == "capa_baja":                                    # sigue a la de arriba, que ya se movió
            for P in Ps:
                P.h[h] = P.punto("capa", CAB[h])
        cabeza = np.array([P.h[h] for P in Ps])
        quiere = np.array([P.h[h] + P.R[h] @ eje for P in Ps])
        largo = np.linalg.norm(eje)
        x, v, sale = quiere[0].copy(), np.zeros(3), quiere.copy()
        if entra:
            x, v = cabeza[0] + entra[h][0], entra[h][1].copy()
        va = np.zeros((n, 3))
        for k in range(n * 3 if ciclo else n):                  # lo que se repite, tres vueltas: a la tercera ya es siempre igual
            i, a = k % n, (k - 1) % n if ciclo else max(k - 1, 0)
            if entra and k == 0:
                sale[0], va[0] = x, v
                continue
            R = Ps[i].R["cadera"]
            lado = R[:, 1] * (1 if "tra" in h else -1)          # hacia afuera de la pierna: la falda se despega para ese lado, y para el otro la empuja el muslo
            ac = float(suave(.62, .20, R[2, 2])) if h.startswith("falda_del") else 0.0      # acostado, la tela no hace carpa sobre las piernas: se vence y se abre a los costados
            peso = V(0, 0, -.055) * ac + R[:, 0] * (.035 * ac * (-1 if h.endswith("_d") else 1))
            for s in range(1, PASOS + 1):
                q, c = (quiere[a] + (quiere[i] - quiere[a]) * s / PASOS) + peso, (cabeza[a] + (cabeza[i] - cabeza[a]) * s / PASOS)
                v = v + ((q - x) * w * w - v * 2 * z * w) * dt / PASOS
                x = x + v * dt / PASOS
                if h.startswith("falda"):
                    m = float((x - q) @ lado)
                    if m < 0:
                        x, v = x - lado * m, v - lado * min(float(v @ lado), 0)
                d, e = unidad(x - c), unidad(q - c)
                g = np.degrees(np.arccos(np.clip(d @ e, -1, 1)))
                if g > tope:
                    d = unidad(e + (d - e) * tope / g)
                    v = v * .8
                x = c + d * largo
                if x[2] < min(.012, c[2] - 1e-9):                          # el suelo: se dobla para atrás, no lo atraviesa
                    dz = max((min(.012, c[2]) - c[2]) / largo, -1)
                    hz = d[:2] + V(0, .05)
                    x = c + largo * np.r_[hz / max(np.linalg.norm(hz), 1e-6) * np.sqrt(max(1 - dz * dz, 0)), dz]
                    v[2] = max(v[2], 0) * .3
            sale[i], va[i] = x, v
        if sale_en:
            falta = cabeza[-1] + sale_en[h][0] - sale[-1]
            sale = sale + np.array([falta * float(suave(n - 1 - SE_ACOMODA, n - 1, i)) for i in range(n)])
        if anota:
            i, f = int(anota[0]), anota[0] % 1
            anota[1][h] = ((sale[i] - cabeza[i]) * (1 - f) + (sale[i + 1] - cabeza[i + 1]) * f, va[i] * (1 - f) + va[i + 1] * f)
        for P, c, q, p in zip(Ps, cabeza, quiere, sale):
            a, b = unidad(q - c), unidad(p - c)
            e = np.cross(a, b)
            if np.linalg.norm(e) > 1e-6:
                P.R[h] = giro(e, np.degrees(np.arctan2(np.linalg.norm(e), a @ b))) @ P.R[h]


def de_verdad(nombre):
    """A qué velocidad se ve ese movimiento en la partida: caminar es un ciclo cada medio segundo, y esperar va despacio (Gestos.poner)."""
    return 2.0 if nombre.startswith(("caminar", "avanzar")) else .62 if nombre.startswith("quieto") else 1.0


_del_golpe = {}


def _cuelga_en(golpe):
    """Cómo están la capa, el pelo y las faldas en el impacto de ese "atacar"."""
    if golpe not in _del_golpe:
        fn, T = CLIPS[golpe]
        r = {}
        arrastre([fn(min(i / FPS, T), T).cerrar() for i in range(14)], 1 / FPS, False, anota=(pelea.GOLPE * FPS, r))
        _del_golpe[golpe] = r
    return _del_golpe[golpe]


def matrices(fn, T, ciclo, ritmo=1.0, nombre=""):
    """Por cuadro, {hueso: 4x4}: de la pose de modelado a la animada. ritmo: de_verdad(nombre). nombre: hace falta en los "sigue_12", que van de un golpe a otro."""
    n = int(round(T * FPS))
    if fn is reposo:
        return [CLASE] * (n + 1)
    Ps = [fn(i / FPS if ciclo else min(i / FPS, T), T).cerrar() for i in range(n if ciclo else n + 1)]
    de = [_cuelga_en(f"atacar_{q}{nombre[8:]}") for q in nombre[6:8]] if nombre.startswith("sigue_") else (None, None)
    arrastre(Ps, 1 / FPS / ritmo, ciclo, *de)
    r = [{h: P.matriz(h) for h in E.HUESOS} for P in Ps]
    return r + r[:1] if ciclo else r


_DIR_ANCHO = {"d": np.cross(E.DIR_MANO, E.PALMA), "i": np.cross(E.DIR_MANO * [-1, 1, 1], E.PALMA * [-1, 1, 1])}


def esqueleto():
    """El de esqueleto.py, como objeto de Blender."""
    import bpy
    from mathutils import Vector
    dat = bpy.data.armatures.new("esqueleto")
    ob = bpy.data.objects.new("esqueleto", dat)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (a, b, padre) in E.HUESOS.items():
        eb = dat.edit_bones.new(n)
        eb.head, eb.tail = Vector(a), Vector(b)
        d = np.array(b, float) - np.array(a, float)
        # la de los dedos, a lo ancho de la mano: por ahí se juntan (Pose._dedos)
        eb.align_roll(Vector(np.cross(d, _DIR_ANCHO[n[-1]])) if n[:5] in ("dedos", "yemas") else Vector((0, -1, 0)) if abs(d[1]) < .8 * np.linalg.norm(d) else Vector((0, 0, 1)))
        if padre:
            eb.parent = dat.edit_bones[padre]
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in ob.pose.bones:
        pb.rotation_mode = "QUATERNION"
    return ob


def de_uno(nombre):
    fn, T = CLIPS[nombre]
    return matrices(fn, T, nombre.endswith("-loop"), de_verdad(nombre), nombre)


def animar(esq):
    import multiprocessing

    import bpy
    from mathutils import Matrix
    bpy.context.scene.render.fps = FPS
    esq.animation_data_create()
    rest = {b.name: np.array(b.matrix_local) for b in esq.data.bones}
    irest = {n: np.linalg.inv(m) for n, m in rest.items()}
    orden = [b.name for b in esq.data.bones]
    with multiprocessing.get_context("fork").Pool(min(8, multiprocessing.cpu_count())) as hilos:
        todos = dict(zip(CLIPS, hilos.map(de_uno, CLIPS, chunksize=1)))
    for nombre, ps in todos.items():
        act = bpy.data.actions.new(nombre)
        act.use_fake_user = True
        for b in orden:
            p, ant = PADRE[b], None
            filas = []
            for D in ps:
                m = irest[b] @ (np.linalg.inv(D[p]) if p else np.eye(4)) @ D[b] @ rest[b]
                loc, rot, esca = Matrix(m.tolist()).decompose()
                rot = np.array(rot)
                if ant is not None and np.dot(ant, rot) < 0:
                    rot = -rot
                ant = rot
                filas.append(np.concatenate([rot, loc, esca]))
            filas = np.array(filas)
            for ruta, a, n, fijo in (("rotation_quaternion", 0, 4, None), ("location", 4, 3, 0), ("scale", 7, 3, 1)):
                v = filas[:, a:a + n]
                if fijo is not None and np.abs(v - fijo).max() < 1e-5:
                    continue
                for c in range(n):
                    fc = act.fcurves.new(f'pose.bones["{b}"].{ruta}', index=c, action_group=b)
                    fc.keyframe_points.add(len(v))
                    fc.keyframe_points.foreach_set("co", np.stack([np.arange(len(v)), v[:, c]], 1).ravel())
                    fc.keyframe_points.foreach_set("interpolation", [1] * len(v))
                    fc.update()
        esq.animation_data.action = act
    esq.animation_data.action = None


def main():
    import bpy
    arg = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    salida = pathlib.Path(arg[arg.index("--salida") + 1]) if "--salida" in arg else SALIDA
    filas = sum(int(np.ceil(T * FPS - .01)) + 2 for _, T in CLIPS.values())
    if filas >= 16384:                                           # Tropa.VUELTA: más no entran en el número que recibe la placa
        sys.exit(f"Error: {filas} cuadros entre todos los movimientos, y entran 16383. Acortar o sacar alguno")
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    esq = esqueleto()
    # sin una malla no hay piel, y sin piel el .glb no dice cómo es la pose de modelado
    me = bpy.data.meshes.new("nada")
    n = len(E.HUESOS)
    me.from_pydata([(i * .001, 0, 0) for i in range(n + 2)], [], [(i, i + 1, i + 2) for i in range(n)])
    ob = bpy.data.objects.new("nada", me)
    bpy.context.collection.objects.link(ob)
    for i, h in enumerate(E.HUESOS):
        ob.vertex_groups.new(name=h).add([i] if i else [0, n, n + 1], 1.0, "REPLACE")
    ob.parent = esq
    ob.modifiers.new("esqueleto", "ARMATURE").object = esq
    animar(esq)
    salida.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(salida), export_format="GLB", export_animations=True, export_yup=True, export_animation_mode="ACTIONS", export_force_sampling=False,
                              export_optimize_animation_size=True, export_def_bones=False, export_materials="NONE", export_normals=False, export_texcoords=False)
    print("PERSONAS movimientos:", len(CLIPS), "en", salida.stat().st_size // 1024, "KB")


def revisar():
    """Cuánto se corre respecto del suelo el punto de la suela que apoya, y qué se estira de más."""
    for nombre, paso in (("caminar-loop", .75), ("caminar_joven-loop", JOVEN["paso"]), ("caminar_mayor-loop", MAYOR["paso"]), ("avanzar-loop", .75)):
        fn, T = CLIPS[nombre]
        for l, d in (("d", 0), ("i", .5)):
            for que, a, b, punto in (("talón", .0, .08, (0, E.TALON, -CAB["pie_d"][2])), ("dedos", .09, APOYO - .01, None)):
                r = []
                for p in np.linspace(a, b, 20):
                    P = fn(((p + d) % 1) * T, T)
                    q = P.punto(f"pie_{l}", CAB[f"pie_{l}"] + punto if punto else CAB[f"punta_{l}"] * [1, 1, 0])
                    r.append(q - [0, paso * p, 0])
                print(f"{nombre} pie {l}, {que}: patina {np.ptp(np.array(r), 0).round(4)[:2]}, altura {np.array(r)[:, 2].min():.4f} a {np.array(r)[:, 2].max():.4f}")
        print(f"{nombre}: la pierna llega al {max(fn(p * T, T).estira for p in np.linspace(0, .999, 60)) * 100:.1f} % de su largo")
    peor = {}
    for n, (fn, T) in CLIPS.items():
        for i in range(9 if fn is not reposo else 0):
            P = fn(T * i / 8 * .999, T).cerrar()
            for l in "di":
                peor[n] = max(peor.get(n, 0), np.linalg.norm(P.h[f"mano_{l}"] - P.h[f"brazo_{l}"]) / E.LARGO_BRAZO)
    print(len(peor), "movimientos; los brazos más estirados:", sorted(((round(float(v), 3), k) for k, v in peor.items()), reverse=True)[:12])


if __name__ == "__main__":
    if "bpy" in sys.modules or "--background" in sys.argv:
        main()
    else:
        revisar()
