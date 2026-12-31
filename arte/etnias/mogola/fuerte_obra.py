"""La obra y el derrumbe del fuerte mogol: qué se arma primero, qué hay alrededor y qué cede cuando cae.

Lo corre fuerte.py. Qué es cada nombre, en arte/armado/taller.py, clase Obras; lo que comparte con los otros fuertes, en arte/etnias/obra_comun.py.
Primero la muralla doble de arenisca y las torres del portón; después el pabellón, piso por piso y columna por columna, y las cúpulas, enteras; al final la tienda,
las armas, el escudo y los elefantes. GPL-3.0-or-later. Parte de 7k-moderno.
"""
from armado.piezas import FALDON, POSTE
from obra_comun import Armas, Plano, escudo, faltan, firmes, terreno

MURO = ("muralla",)
P = Plano(14, MURO)

PARTES = ("muralla", "almena", "patio", "torre", "templete", "puerta", "columnata", "baranda", "pabellon", "mastil", "carpa", "toldo", "armas", "usado", "alrededor")
JUNTAS = ("lanza", "maza", "talwar", "ankus", "katar", "dhal", "elefante", "timbal", "cupula", "pilar", "alfombra", "cantaro", "escalera_mano", "yuyo")

PLAN = {
    "patio": (.030, .065), "muralla": (.045, .330), "almena": (.330, .470), "torre": (.090, .470), "puerta": (.150, .490), "templete": (.480, .560), "cupula": (.560, .640), "timbal": (.880, .890),
    "pabellon": (.090, .600), ("columnata", 0): (.330, .450), ("columnata", 1): (.460, .560), "baranda": (.600, .640), "mastil": (.660, .670), "toldo": (.672, .680), "carpa": (.660, .695),
    "armas": (.700, .880), "dhal": (.870, .880), "elefante": (.905, .930), "*": (.890, .945),
}
FOCOS = [(-.26, -1.16, 1.0, .8), (-.17, .26, 1.0, 1.0), (.42, .28, 1.35, 1.0)]
CORRAL = (1.75, 1.85)

_A = 1.12 + .125
ARMAS = Armas(P, [(-_A - .01, -.46), (-_A, -.16), (-_A, .06), (-_A - .02, .36), (-_A, .68), (-_A, .90)], ("lanza", "maza", "talwar", "ankus", "katar"))
T, G = (.17, .34), (-.13, -1.01)
SUELTOS = [P.tramo(.45, -1.0, .0, (.05, .60)), P.tramo(.60, 1.0, -.2, (.05, .60)), P.tramo(.75, .0, 1.0, (.05, .60)), P.cede(.40, (G[0] - .405, G[1]), (.4, 1), .24), P.cede(.60, (G[0] + .405, G[1]), (-.4, 1), .24),
           P.afloja(.80, (G[0], -.95, .9), 2.8, .6), (1.25, "suelta", dict(altura=.62, en=.6)), (1.75, "suelta", dict(altura=.36, en=.6))]
GUIONES = [
    # el pabellón se vuelca para adelante, piso sobre piso
    [P.saca(.04, (-.36, .70, -.10, .34), (.05, .58), (.17, .70), .22), P.empuja(.10, (*T, 1.3), (-.2, -1), 20, 1.3), P.afloja(.60, (.28, .38, 1.2), 3.0, 1.4), *ARMAS.caen((0, 4, 2, 5, 1, 3)), *SUELTOS],
    # cede una fila de columnas y se va para el lado de las armas
    [P.saca(.04, (-.36, .17, -.10, .78), (.10, .92), (.55, .34), .22), P.empuja(.10, (.30, .40, 1.3), (-1, -.1), 20, 1.3), P.afloja(.60, (.28, .38, 1.2), 3.0, 1.4), *ARMAS.caen((5, 2, 4, 0, 3, 1)), *SUELTOS],
    # se sienta sobre su propia huella
    [P.sienta(.05, (-.36, .70, -.08, .76), (.05, .60)), P.afloja(.14, (*T, .5), 2.6, 2.0, .04), *ARMAS.caen((2, 0, 5, 3, 1, 4)), *SUELTOS],
]
BAJA = (.31, [P.tramo(.10, -.7, -1.0), P.tramo(.25, 1.05, .2), P.tramo(.40, -1.05, .2), P.tramo(.55, .2, 1.05), P.tramo(.70, .3, .1), (.30, "suelta", dict(altura=.16, en=1.1))])


def turnos(ed):
    ARMAS.turnos(ed, .705, .026)
    ed.apoyar()


def ajustar(ed):
    ed.enteras(piso=lambda p: .58 if p.lo.z > .60 and p.parte and p.parte[0] in ("columnata", "baranda", "pabellon") else .05)
    ARMAS.esperan(ed)
    escudo(ed, P, "dhal")
    firmes(ed, ("muralla", "patio", "torre", "puerta", "pabellon", "columnata", "templete"), (FALDON, POSTE))
    faltan(ed, "almena", .26, .16, 1.3)
    faltan(ed, "baranda", .40, .20, .9)
    ed.dano_en_orden()


def alrededor(u):
    terreno(u, P, 1.5)
    u.caballetes(*P.aca(-.55, -.30).xy, P.g, turno=.200, sale=.640)
    c = P.aca(0, 0)
    u.andamio((c.x, c.y, 2.36, 2.36), .74, [("muralla", 0)], "EO", nivel=.32, paso=.60, sep=.12, giro=P.g, sale=.420, salvo=lambda p: p.turno > .40)
    c = P.aca(*T)
    u.andamio((c.x, c.y, 1.06, .86), 1.30, [("pabellon", 0), ("columnata", 0), ("columnata", 1)], "SNO", nivel=.42, paso=.50, sep=.13, piso=.05, giro=P.g, sale=.600, salvo=lambda p: p.turno > .57)


TROZO, LOSA = (.36, .24), .42
SIN_REVES = ("patio",)
GRUESO = {"muralla": .10, "torre": .08, "pabellon": .08, "*": .06}
COMO = {"cupula": {"manto": "piedra"}, "puerta": {"manto": "piedra"}, "elefante": {"manto": "piedra"}}
