"""La obra y el derrumbe de la sede egipcia: qué se arma primero, qué hay alrededor y qué cede cuando cae.

Lo corre sede.py. Qué es cada nombre, en arte/armado/taller.py, clase Obras; lo que comparte con las otras, en arte/etnias/obra_comun.py.
Primero la plataforma; después las paredes en talud de las cuatro torres y de las salas, por hiladas; la nave, los techos de caña y la portada; al final los obeliscos,
las estatuas de Isis, los ocho mástiles y las pinturas. GPL-3.0-or-later. Parte de 7k-moderno.
"""
from armado.piezas import FALDON, POSTE
from obra_comun import Plano, faltan, firmes, terreno

MURO = ("tarima",)
P = Plano(-24, MURO, (-.27, -.10))
MAPA = Plano(-24)

PARTES = ("tarima", "torre", "separar", "sala", "rollos", "nave", "portada", "mural", "ofrendas", "arena")
JUNTAS = ("alado", "corona", "obelisco", "estatua", "mastil", "brasero", "talla", "vasija", "canasto", "tapete", "trampilla")

PLAN = {
    "tarima": (.030, .130), "torre": (.120, .560), ("separar", 0): (.110, .530), ("separar", 1): (.530, .580), "sala": (.130, .380), "nave": (.300, .500), "rollos": (.460, .600), "portada": (.200, .520),
    "alado": (.600, .605), "corona": (.610, .615), "obelisco": (.640, .690), "estatua": (.710, .760), "mastil": (.780, .860), "talla": (.870, .875), "mural": (.865, .900), "brasero": (.880, .890), "*": (.890, .945),
}
FOCOS = [(.20, -1.18, 2.10, 1.0), (-.75, -.75, 1.20, .9), (.10, -.15, 1.55, 1.0)]
CORRAL = (2.25, 2.40)
LADO_SUELO = 5.2

T = {"se": (.83, -.80), "ne": (.83, .80), "so": (-.85, -.62), "no": (-.85, .78)}
PALOS = [(1.20, s * v) for s in (-1, 1) for v in (.62, .93)] + [(-1.21, v0 + v) for v0 in (-.60, .78) for v in (-.16, .15)]


def palos(desde=.02):
    """Los mástiles son más altos que la sede: se acuestan a lo largo del frente y del fondo antes de que lleguen los escombros, y quedan bajos."""
    return [P.voltea(desde + .05 * k, "mastil", PALOS[i], (.05 if i < 4 else -.05, -1 if PALOS[i][1] > 0 else 1)) for k, i in enumerate((0, 5, 2, 7, 1, 4, 3, 6))]


OBELISCOS = [P.voltea(.75, "obelisco", (1.88, -.58), (-.25, -1)), P.voltea(.90, "obelisco", (1.88, .54), (-.25, 1))]
FINAL = [P.afloja(.80, (.2, 0, 1.2), 2.6, 3.0), (1.30, "suelta", dict(altura=.75, en=.6)), (1.85, "suelta", dict(altura=.30, en=.6))]


def torre(cuando, cual, hacia, lejos=.20):
    return P.cede(cuando, T[cual], hacia, .34, (.16, .95), lejos)


GUIONES = [
    # la torre del frente cae sobre la portada, y las otras una atrás de otra
    [torre(.04, "se", (-.25, 1), .24), P.empuja(.10, (*T["se"], 2.0), (-.2, 1), 20, 1.3), torre(.25, "so", (1, .35)), torre(.40, "ne", (-1, -.45)), torre(.55, "no", (.6, -1)), P.sienta(.50, (-.8, .5, -.34, .34), (.16, 1.0), .12),
     *palos(), *OBELISCOS, *FINAL],
    # las dos del frente se van para adentro y hunden la nave
    [torre(.04, "ne", (-1, -.35), .24), P.empuja(.10, (*T["ne"], 2.0), (-1, -.3), 20, 1.3), torre(.20, "se", (-1, .35), .22), P.sienta(.40, (-.8, .5, -.34, .34), (.16, 1.0), .12), torre(.50, "no", (1, -.5)), torre(.62, "so", (1, .5)),
     *palos(), *OBELISCOS, *FINAL],
    # se sientan las cuatro, cada una en su lugar
    [P.sienta(.05, (.55, 1.10, -1.2, -.4), (.16, .95), .13), P.sienta(.20, (-1.1, -.6, .4, 1.15), (.16, .95), .13), P.sienta(.35, (-1.1, -.6, -1.0, -.25), (.16, .95), .13), P.sienta(.45, (.55, 1.10, .4, 1.2), (.16, .95), .13),
     P.sienta(.55, (-.8, .5, -.34, .34), (.16, 1.0), .12), *palos(), *OBELISCOS, *FINAL],
]
BAJA = (.24, [P.tramo(.10, -.4, -1.2), P.tramo(.25, .9, -.8), P.tramo(.40, -.85, .9), P.tramo(.55, .8, .9), P.tramo(.70, -.9, -.6), (.30, "suelta", dict(altura=.10, en=1.1))])


def ajustar(ed):
    ed.enteras(piso=lambda p: .13 if p.lo.z > .11 else .02)
    firmes(ed, ("tarima", "torre", "sala", "nave", "portada"), (FALDON, POSTE))
    for p in ed.piezas:
        if p.junta in ("mastil", "obelisco", "estatua"):
            p.dano = 9.0
        if p.junta in ("mastil", "obelisco"):      # al desarmarla también se acuestan a lo largo, y no sobre el vecino
            p.hacia = P.gira(0, -1 if P.gira(0, 1).dot(p.c - P.centro) > 0 else 1)
    faltan(ed, "separar", .30, .18, 1.2, si=lambda p: p.lo.z > 2.05)
    faltan(ed, "torre", .24, .22, 1.4, si=lambda p: p.lo.z > 2.22)
    faltan(ed, "rollos", .34, .18, 1.0)
    ed.dano_en_orden()


def alrededor(u):
    terreno(u, MAPA, 2.0)
    u.caballetes(*MAPA.aca(1.62, .05).xy, MAPA.g + 1.57, turno=.150, sale=.600)
    for k, q in (("ne", 0), ("so", 1), ("no", 2)):
        c = P.aca(*T[k])
        u.andamio((c.x, c.y, .60, .84 if k == "ne" else .76), 2.10, [("torre", q)], "NE" if k == "ne" else "ON" if k == "no" else "OS", nivel=.50, paso=.42, sep=.13, piso=.12, giro=P.g, sale=.590, salvo=lambda p: p.turno > .57)


TROZO, LOSA = (.52, .34), .48
SIN_REVES = ("tarima", "portada", "rollos", "estatua", "obelisco")
GRUESO = {"*": .06}
PINTADO = {"azotea": "piedra", "manto": "revoque"}      # el piso de barro no se cae como un techo, y la faja del reino va pintada en la torre
COMO = {n: PINTADO for n in ("tarima", "torre", "separar", "sala", "nave", "portada")}
COMO["rollos"] = {"azotea": "madera"}
