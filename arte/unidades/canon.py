"""El cañón. El dibujo del mapa y la lámina: un caño gordo de hierro claro, rajado y abollado, con dos aros del color del reino, montado entre dos tablones recortados como
una quijada abierta con colmillos; dos ruedas macizas con púas, y atrás dos varas curvas, de las que se lo tira. No lleva gente.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import armas as A
from armas import ARRIBA, V, X, atado, clavo, domo, llamarada, madero, malla, onda, pieza, pintada, pua, rodar, rueda, sale, silueta, tubo_de_hierro, uvr, volumen

T = A.T

R, EJE = .205, .020
RUEDAS = {"rueda_1": -.345, "rueda_2": .345}
CULATA, BOCA = V((0, .335, .345)), V((0, -.540, .640))
MUNON = (-.010, .455)                                              # donde el caño apoya en los tablones (y, z)
PASO = 2 * math.pi * R
# un tablón, de adelante a atrás (y, z): arriba, el labio; en el medio, la boca abierta; abajo, la quijada
TABLON = [(-.600, .505), (-.590, .420), (-.470, .392), (-.425, .335), (-.470, .285), (-.605, .272), (-.585, .185), (-.380, .118), (.160, .100), (.345, .165), (.360, .262), (.215, .330), (.060, .372), (-.130, .478), (-.330, .528)]

HUESOS = {"chasis": ((0, EJE, R), None), "cano": ((0, *MUNON), "chasis"), "lado_i": ((.150, .10, .12), "chasis"), "lado_d": ((-.150, .10, .12), "chasis"),
          "fogonazo": (tuple(BOCA - (BOCA - CULATA) * .06), "cano"), "fogonazo_2": (tuple(BOCA - (BOCA - CULATA) * .06), "cano"),
          **{n: ((x, EJE, R), "raiz") for n, x in RUEDAS.items()}}
A.ESCONDIDOS |= {"fogonazo", "fogonazo_2"}
A.LUZ |= A.ESCONDIDOS


@pieza
def cureña(m):
    for h, s in (("lado_i", 1), ("lado_d", -1)):
        with m.en(h):
            x = s * .160
            silueta(m, x, TABLON, .068, "tablon", (1.16, .90, .68), borde=1.25)
            for y, z, d in ((-.600, .262, (0, -1, -.10)), (-.560, .238, (0, -1, -.35)), (-.470, .240, (0, -.55, 1)), (-.520, .262, (0, -.35, 1))) if not malla.BAJO else ((-.600, .235, (0, -1, -.15)), (-.500, .270, (0, -.5, 1))):
                pua(m, (x, y, z), d, .095, .021)                                             # los colmillos de la quijada
            pua(m, (x, -.585, .425), (0, -.45, -1), .078, .019)
            for y, z in ((.020, .392), (.115, .358), (.215, .332), (.310, .290)) if not malla.BAJO else ((.050, .380), (.260, .312)):
                pua(m, (x, y, z), (0, .42, 1), .098, .020)                                   # y las púas del lomo
            for y, z in ((-.300, .440), (-.300, .200), (.080, .210), (.250, .230), (-.120, .180)):
                clavo(m, (x + s * .034, y, z), (s, 0, 0), .015, 1.5)
            domo(m, (x + s * .032, *MUNON), X * s, .040, .7, 1.2)
            # el labio de arriba, con su chapa, y una faja pintada en el costado
            A.zuncho(m, (x, -.600, .498), (x, -.330, .522), .28, .068, .030, .150, reg="hierro", tono=1.3)
            m.viga((x + s * .036, -.360, .335), (x + s * .036, .260, .200), .012, .060, arriba=(0, .2, 1), reg="pintado", tono=1.05, x=1.0, bisel=0)
            # las varas de atrás: de la cureña al suelo, curvas
            f = volumen(m, [((s * .150, .215, .262), .027, .027, .027), ((s * .152, .345, .232), .026, .026, .026), ((s * .150, .450, .130), .025, .025, .025), ((s * .115, .560, .060), .024, .024, .024),
                            ((s * .098, .690, .030), .023, .023, .023), ((s * .098, .760, .030), .022, .022, .022)], 9, 6, "madero", (.92, .82, .72))
            p = lambda u: f(u, 0)[0].lerp(f(u, 180)[0], .5)
            for u in (.12, .88):
                q, d = p(u), (p(min(1, u + .04)) - p(u - .04)).normalized()
                atado(m, q - d * .1, q + d * .1, .5, .026, 3, .010)
    with m.en("chasis"):
        m.tubo((-.455, EJE, R), (.455, EJE, R), .032, n=8, reg="madero", tono=.85)
        for y, z, p in ((-.300, .165, True), (.240, .180, True), (-.050, .150, False)):
            (pintada if p else madero)(m, (-.205, y, z), (.205, y, z), .062, .062)
        m.bloque((0, .200, .262), (.250, .110, .060), "madero", .010, inclina=(-.33, 0), tono=.9)        # la cuña que levanta la culata


@pieza
def cano(m):
    eje = BOCA - CULATA
    d = eje.normalized()
    p = lambda f: CULATA + eje * f
    G = d.to_track_quat("Z", "Y").to_matrix()
    with m.en("cano"):
        tubo_de_hierro(m, CULATA, BOCA, [(-.075, .012), (-.070, .040), (-.045, .088), (-.005, .124), (.05, .137), (.15, .138), (.155, .147), (.185, .147), (.19, .134), (.45, .119), (.78, .106), (.80, .113), (.82, .106), (.90, .110), (.965, .128), (1.0, .126)],
                       18, tono=lambda f: 1.38)
        m.torno(CULATA - eje * .075, [(.030, .004), (.018, -.012), (.026, -.030), (.018, -.048), (.001, -.055)], 8, "fundido", 1.2, giro=G)
        A._vuelta(m, BOCA, G, [(.126, 0), (.078, -.002)], 9 if malla.BAJO else 18, "fundido", (1.6, 1.56, 1.5), None)
        tubo_de_hierro(m, BOCA - eje * .16, BOCA, [(0, .074), (1, .078)], 12, reg="hueco", tono=1.4, adentro=True)
        n, u, v = 8 if malla.BAJO else 12, X, d.cross(X)
        m.cara([BOCA - eje * .15 + (u * math.cos(6.283 * i / n) + v * math.sin(6.283 * i / n)) * .080 for i in range(n)], [uvr("hueco", .1, .05)] * n, d, (1, 1, 1))
        for f, r in ((.30, .131), (.655, .114)):                                             # los dos aros del reino, anchos, con sus remaches
            tubo_de_hierro(m, p(f - .038), p(f + .038), [(0, r), (.02, r + .013), (.98, r + .012), (1, r - .002)], 18, reg="pintado", tono=1.18, x=1.0)
            for i in range(8 if not malla.BAJO else 0):
                w = u * math.cos(.785 * i + .39) + v * math.sin(.785 * i + .39)
                clavo(m, p(f) + w * (r + .012), w, .012, 1.7)
        # el oído, con su tapita, y las asas
        q = p(.10) + (ARRIBA - d * ARRIBA.dot(d)).normalized() * .134
        m.torno(q, [(.022, -.008), (.022, .012), (.012, .016), (.010, .004)], 7, "hierro", 1.4)
        m.tubo((-.185, *MUNON), (.185, *MUNON), .034, n=8, reg="hierro", tono=1.2)
        m.mancha(BOCA - eje * .02 + ARRIBA * .08, "hollin", .12, 0, .9)
        m.mancha(q, "hollin", .06, 0, .8)
    e = BOCA - eje * .06
    with m.en("fogonazo"):
        llamarada(m, e, d, .78, .20, 7, abre=.30)
    with m.en("fogonazo_2"):
        llamarada(m, e, d, .42, .24, 8, abre=1.15)


def armar(m):
    cureña(m)
    cano(m)
    for n, x in RUEDAS.items():
        with m.en(n):
            rueda(m, (x, EJE, R), R, .175, 9, .061, mazas=(-1 if x < 0 else 1,), maza=.40)


# ---------- cómo se mueve ----------
def quieto(f, t):
    return {"chasis": (.12 * onda(f), 0, 0)}


def caminar(f, t):
    return rodar(f, *RUEDAS) | {"chasis": ((.9 * onda(2 * f) + .4 * onda(3 * f), .5 * onda(f, .15) + .3 * onda(3 * f), 0), (0, 0, .004 * onda(4 * f))), "cano": (.35 * onda(3 * f, .2), 0, 0)}


def atacar(f, t):
    """A los 0,08 s sale la bala: fogonazo, el cañón entero salta para atrás rodando, y vuelve. El humo lo pone tiros3d.gd: transparente de verdad."""
    va = T.pasa(t, (.06, 0), (.15, 1), (.24, 1.05), (1.15, 0))
    cabecea = T.pasa(t, (.06, 0), (.14, 1), (.26, -.35), (.38, .12), (.50, 0))
    r = {"raiz": ((0, 0, 0), (0, .125 * va, 0)), "chasis": (4.5 * cabecea, 0, 0), "cano": (3.5 * cabecea, 0, 0)} | {n: (-math.degrees(.125 * va / R), 0, 0) for n in RUEDAS}
    r["fogonazo"] = ((0, 60 * t, 0), (0, 0, 0), sale(t, .05, .25, 1.1))
    r["fogonazo_2"] = ((0, -90 * t, 0), (0, 0, 0), sale(t, .05, .20, 1.0))
    return r


def morir(f, t):
    """Se parte la cureña: cada tablón cae para su lado, el caño se clava de boca y las ruedas se abren."""
    a, b, c = T.pasa(t, (0, 0), (.40, 1), (.52, .90), (.62, 1)), T.pasa(t, (.12, 0), (.70, 1), (.84, .94), (.95, 1)), T.pasa(t, (.05, 0), (1.35, 1))
    acuesta = T.pasa(t, (.40, 0), (1.10, 1), (1.25, .94), (1.40, 1))
    return {"chasis": ((0, 0, 0), (0, 0, -.060 * a)), "cano": ((-3 * a + 24 * a, 9 * b, 12 * b), (.02 * b, -.06 * a, -.215 * a)),
            "lado_i": ((6 * a, 62 * b, 10 * b), (.07 * b, .02 * b, .02 * b)), "lado_d": ((-5 * a, -66 * b, -8 * b), (-.06 * b, -.03 * b, .02 * b)),
            "rueda_2": ((160 * c, 82 * acuesta, 24 * c), (.30 * c, -.20 * c, -.060 * acuesta)), "rueda_1": ((-90 * c, -80 * acuesta, 20 * c), (-.28 * c, .16 * c, -.060 * acuesta))}


T.sacar("canon", armar, HUESOS, {"quieto-loop": (3, quieto), "caminar-loop": (1, caminar), "atacar_1": (1.2, atacar), "morir": (1.7, morir)}, paso=PASO, sem=18, **A.SACAR)
