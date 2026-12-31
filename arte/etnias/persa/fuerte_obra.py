"""La obra y el derrumbe del fuerte persa: qué se arma primero, qué hay alrededor y qué cede cuando cae.

Lo corre fuerte.py. Qué es cada nombre, en arte/armado/taller.py, clase Obras; lo que comparte con los otros fuertes, en arte/etnias/obra_comun.py.
Primero los muros de adobe, las torres redondas y la terraza; después la torre de sillares, el portón y el cuartel; al final las columnas de toros y su paño, las
armas y los estandartes. GPL-3.0-or-later. Parte de 7k-moderno.
"""
from armado.piezas import FALDON, PARED, PIEDRA, POSTE, VIGA
from obra_comun import Armas, Plano, escudo, faltan, firmes, terreno

MURO = ("lienzo", "torreon")
P = Plano(13, MURO)

PARTES = ("muralla", "lienzo", "antepecho", "torreon", "patio", "macizo", "hojas", "guardia", "terraza", "escalinata", "cuerpo_torre", "remate_torre", "columnas", "baldaquino_marco", "baldaquino",
          "mastil", "cuartel", "sombra", "altar", "armas", "tapices", "pertrechos", "remiendo", "flechas", "alrededor")
JUNTAS = ("lanza", "lanza_dada_vuelta", "sagaris", "arco", "carcaj", "toros", "tinaja", "arquero", "leon", "spara", "estandarte", "antorcha", "escalera_mano", "alfombra", "tapiz", "yuyo")

PLAN = {
    "patio": (.030, .060), "lienzo": (.045, .270), "torreon": (.060, .400), "muralla": (.250, .320), "antepecho": (.300, .420),
    "terraza": (.080, .240), "escalinata": (.240, .310), "cuerpo_torre": (.250, .500), "remate_torre": (.500, .580),
    "macizo": (.150, .460), "vidriado": (.460, .490), "hojas": (.660, .690), "guardia": (.700, .740), "cuartel": (.330, .560),
    "columnas": (.585, .630), "toros": (.600, .640), "baldaquino_marco": (.640, .660), "baldaquino": (.665, .680), "mastil": (.690, .700),
    "sombra": (.600, .660), "altar": (.480, .560), "armas": (.700, .880), "tapices": (.885, .900), "spara": (.875, .880), "estandarte": (.900, .925),
    "remiendo": (.930, .945), "*": (.890, .945),
}
FOCOS = [(.11, .25, 2.30, 1.0), (-.80, .10, .75, 1.0), (.75, .20, .70, .8)]
CORRAL = (1.75, 1.85)

_A = 1.10 + .060 + .060
ARMAS = Armas(P, [(-_A - .04, -.56), (-_A, -.36), (-_A, -.16), (-_A - .06, .08), (-_A, .35), (-_A, .56), (-_A, .76), (-_A, .94)], ("lanza", "lanza_dada_vuelta", "sagaris", "arco", "carcaj"))
T = (.06, .24)
E = .985
SUELTOS = [P.voltea(.95, "spara", (.90, -1.505), (-.10, 1)), P.afloja(.45, (.70, .05, .5), 2.6, .8), P.afloja(.55, (-.65, .30, .5), 3.0, .6), P.afloja(.75, (.13, -1.05, .9), 2.8, .7), (1.25, "suelta", dict(altura=.62, en=.6)),
           (1.75, "suelta", dict(altura=.36, en=.6))]
GUIONES = [
    # la torre cae para adelante, sobre el portón
    [P.saca(.04, (-.42, .54, -.30, .30), (.44, .84), (.06, .62)), P.empuja(.10, (*T, 1.7), (0, -1)), P.afloja(.75, (*T, 1.5), 3.0, 1.6), *ARMAS.caen((0, 5, 2, 7, 4, 1, 6, 3)),
     P.cede(.35, (-E, -E), (1, .5), .26), P.cede(.55, (E, -E), (-.6, 1), .26), P.cede(.70, (E, E), (-1, -.5), .26), P.cede(.85, (-E, E), (.5, -1), .26), *SUELTOS],
    # la torre cae hacia el toldo y las armas
    [P.saca(.04, (-.42, .10, -.24, .72), (.44, .84), (.50, .24)), P.empuja(.10, (*T, 1.7), (-1, .15)), P.afloja(.75, (*T, 1.5), 3.0, 1.6), *ARMAS.caen((7, 3, 5, 1, 6, 0, 4, 2)),
     P.cede(.30, (E, E), (-1, -.4), .26), P.cede(.45, (E, -E), (-1, .4), .26), P.cede(.65, (-E, -E), (1, .4), .26), P.cede(.80, (-E, E), (1, -.6), .26), *SUELTOS],
    # se sienta sobre su propia terraza
    [P.sienta(.05, (-.42, .54, -.24, .72), (.10, .70)), P.afloja(.14, (*T, .6), 2.6, 2.2, .04), *ARMAS.caen((3, 6, 1, 7, 4, 0, 5, 2)),
     P.cede(.40, (-E, E), (.5, -1), .26), P.cede(.50, (E, -E), (-1, .5), .26), P.cede(.65, (-E, -E), (.4, 1), .26), P.cede(.75, (E, E), (-1, -.5), .26), *SUELTOS],
]
BAJA = (.27, [P.tramo(.10, -.4, -1.1), P.tramo(.25, 1.1, .2), P.tramo(.40, -1.1, .2), P.tramo(.55, .2, 1.1), P.tramo(.70, .8, -.9), (.30, "suelta", dict(altura=.14, en=1.1))])


def turnos(ed):
    ARMAS.turnos(ed, .700, .0195)
    ed.apoyar()


def ajustar(ed):
    ed.enteras(piso=lambda p: .42 if p.lo.z > .42 else .06)
    ARMAS.esperan(ed)
    escudo(ed, P, "spara")
    firmes(ed, ("lienzo", "torreon", "terraza", "escalinata", "patio", "macizo", "hojas", "cuerpo_torre", "columnas", "muralla", "altar"), (FALDON, POSTE))
    faltan(ed, "antepecho", .30)
    faltan(ed, "remate_torre", .30, si=lambda p: p.lo.z > 1.59)
    faltan(ed, "cuartel", .22, .20, 1.4, si=lambda p: p.lo.z > .46)
    ed.dano_en_orden()


def alrededor(u):
    terreno(u, P, 1.5)
    u.caballetes(*P.aca(.45, -.72).xy, P.g, turno=.330, sale=.640)
    c = P.aca(0, 0)
    u.andamio((c.x, c.y, 2.32, 2.32), .74, [("lienzo", k) for k in range(4)], "SEO", nivel=.32, paso=.60, sep=.16, giro=P.g, sale=.420, salvo=lambda p: p.turno > .40)
    c = P.aca(*T)
    u.andamio((c.x, c.y, .74, .74), 1.06, [("cuerpo_torre", 0)], "SEN", nivel=.48, paso=.42, sep=.14, piso=.42, giro=P.g, sale=.600, salvo=lambda p: p.turno > .56)


TROZO, LOSA = (.42, .28), .42
SIN_REVES = ("patio", "terraza", "columnas", "altar", "cuartel")
GRUESO = {"lienzo": .10, "torreon": .10, "cuerpo_torre": .10, "macizo": .08, "*": .06}
COMO = {"spara": {"pintado": "madera"}}
