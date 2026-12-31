"""La obra y el derrumbe de la sede maya: qué se arma primero, qué hay alrededor y qué cede cuando cae.

Lo corre sede.py. Qué es cada nombre, en arte/armado/taller.py, clase Obras; lo que comparte con las otras, en arte/etnias/obra_comun.py.
Primero el cuerpo de abajo de la pirámide y las dos plataformas, laja por laja; después los otros cuerpos y las escaleras; los templetes, las serpientes y la cresta, y al
final los plumeros, el asta y las ofrendas. GPL-3.0-or-later. Parte de 7k-moderno.
"""
from armado.piezas import FALDON, POSTE
from obra_comun import Plano, faltan, firmes, terreno

MURO = ()
P = Plano(-22, MURO)

PARTES = ("cuerpo", "cornisa", "tapa", "escalera", "macizo", "lomo", "capilla", "plumeros", "cresta", "ofrendas", "yuyos")
JUNTAS = ("cabeza", "brasero", "mastil", "olla", "canasto", "mata")

PLAN = {
    ("cuerpo", 0): (.030, .200), ("cornisa", 0): (.200, .250), ("cuerpo", 1): (.250, .360), ("cornisa", 1): (.360, .410), ("cuerpo", 2): (.410, .490), ("cornisa", 2): (.490, .540),
    ("cuerpo", 3): (.080, .260), ("cornisa", 3): (.260, .310), ("cuerpo", 4): (.100, .280), ("cornisa", 4): (.280, .330), "tapa": (.300, .560),
    ("escalera", 0): (.260, .600), ("escalera", 1): (.320, .450), ("escalera", 2): (.340, .470), "macizo": (.300, .450), "brasero": (.700, .720),
    ("capilla", 0): (.570, .700), ("capilla", 1): (.480, .620), ("capilla", 2): (.500, .640), "lomo": (.640, .700), "cabeza": (.720, .740), "cresta": (.720, .810), "plumeros": (.830, .860), "mastil": (.870, .880),
    "ofrendas": (.890, .930), "*": (.900, .945),
}
FOCOS = [(-.03, .25, 2.70, 1.0), (1.21, -.53, 1.37, 1.0), (-1.30, .65, 1.47, .9)]
CORRAL = (2.25, 2.40)
LADO_SUELO = 5.2

C = (-.12, .20)                # el medio de la pirámide
LADOS = [P.afloja(.45, (1.30, -.05, 1.1), 2.6, .9), P.afloja(.60, (-1.44, .15, 1.2), 2.6, .8), P.sienta(.55, (1.0, 1.7, -.6, .4), (.15, .80), .12), P.sienta(.70, (-1.8, -1.15, -.4, .6), (.15, .90), .12)]
FINAL = [P.afloja(.70, (*C, 1.2), 2.2, 2.4), (1.20, "suelta", dict(altura=1.0, en=.5)), (1.65, "suelta", dict(altura=.55, en=.5)), (2.15, "suelta", dict(altura=.12, en=.5))]
GUIONES = [
    # cede el frente: el templete baja por la escalera
    [P.saca(.04, (-.75, .50, -.90, -.35), (.35, 1.50), (C[0], .5), .20), P.empuja(.15, (*C, 2.3), (0, -1), 20, 1.3), P.afloja(.30, (C[0], -.4, 1.6), 2.2, 2.0), P.sienta(.75, (-.95, .75, -.5, 1.0), (.10, 1.0), .14), *LADOS, *FINAL],
    # se abre del lado del este
    [P.saca(.04, (.25, .90, -.6, 1.1), (.35, 1.50), (-.6, .2), .20), P.empuja(.15, (*C, 2.3), (1, -.2), 20, 1.3), P.afloja(.30, (.5, .2, 1.6), 2.2, 2.0), P.sienta(.75, (-.95, .6, -.7, 1.0), (.10, 1.0), .14), *LADOS, *FINAL],
    # se hunde al medio, cuerpo adentro de cuerpo
    [P.afloja(.04, (*C, 2.2), 2.4, 1.2, .03), P.sienta(.20, (-.85, .62, -.55, .95), (.95, 1.55), .12), P.sienta(.50, (-1.1, .86, -.80, 1.2), (.10, .90), .13), P.afloja(.40, (*C, 1.0), 2.4, 2.4, .04), *LADOS, *FINAL],
]
BAJA = (.24, [P.tramo(.10, -.5, -.85), P.tramo(.25, .90, .3), P.tramo(.40, -1.1, .3), P.tramo(.55, 0, 1.2), P.tramo(.70, 1.32, -.8), (.30, "suelta", dict(altura=.12, en=1.1))])


def ajustar(ed):
    ed.enteras()
    firmes(ed, ("cuerpo", "escalera", "macizo", "tapa", "lomo"), (FALDON, POSTE))
    faltan(ed, "cresta", .40, .16, 1.0)
    faltan(ed, "cornisa", .22, .20, 1.4)
    faltan(ed, "capilla", .20, .22, 1.4, si=lambda p: p.lo.z > 2.30)
    ed.dano_en_orden()


def alrededor(u):
    terreno(u, P, 2.0)
    c = P.aca(*C)
    u.andamio((c.x, c.y, 1.72, 1.80), 1.48, [("cuerpo", 1)], "EON", nivel=.48, paso=.50, sep=.18, piso=.0, giro=P.g, sale=.560, salvo=lambda p: p.turno > .54)


TROZO, LOSA = (.48, .32), .46
SIN_REVES = ("tapa", "macizo", "lomo")
GRUESO = {"cuerpo": .10, "*": .06}
COMO = {n: {"manto": "revoque", "cenefa": "revoque"} for n in ("cornisa", "capilla", "cresta")}
