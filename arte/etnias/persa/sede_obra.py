"""La obra y el derrumbe de la sede persa: qué se arma primero, qué hay alrededor y qué cede cuando cae.

Lo corre sede.py. Qué es cada nombre, en arte/armado/taller.py, clase Obras; lo que comparte con las otras, en arte/etnias/obra_comun.py.
Primero la plataforma y sus escaleras; después las paredes de las alas y los pilares; las columnas del pórtico, la nave con su sol calado, las almenas del reino y, al
final, los altares del fuego y las ofrendas. GPL-3.0-or-later. Parte de 7k-moderno.
"""
from armado.piezas import FALDON, POSTE
from obra_comun import Plano, faltan, firmes, terreno

MURO = ("plataforma", "escalera_frente", "escalera_este")
P = Plano(-26, MURO)

PARTES = ("plataforma", "escalera_frente", "escalera_este", "pedestal", "pano", "remate", "almenas", "frente_ala", "techo_ala", "pilar", "punta_de_pilar", "nave", "abanico", "remate_atras", "portico", "techo_nave",
          "ofrendas", "alrededor")
JUNTAS = ("columna", "sanador", "roseta", "disco", "cipres", "tinaja", "rollo", "alfombra", "leon", "arquero", "colgadura", "yuyo")

PLAN = {
    "plataforma": (.030, .180), "escalera_frente": (.170, .270), "escalera_este": (.170, .260), "pano": (.180, .450), "frente_ala": (.190, .430), "portico": (.250, .420), "columna": (.390, .460),
    "pilar": (.200, .520), "punta_de_pilar": (.520, .580), "remate": (.450, .510), "techo_ala": (.500, .570), "nave": (.470, .640), "abanico": (.600, .660), "disco": (.670, .675), "remate_atras": (.600, .660),
    "techo_nave": (.650, .720), "almenas": (.580, .780), "pedestal": (.700, .830), "sanador": (.790, .800), "roseta": (.800, .850), "leon": (.830, .840), "arquero": (.820, .830), "colgadura": (.850, .860), "*": (.880, .945),
}
FOCOS = [(.50, .44, 2.25, 1.0), (1.01, -.16, 2.0, 1.0), (-.41, .22, 2.25, 1.0)]
CORRAL = (2.25, 2.40)
LADO_SUELO = 5.2

ALTARES = [P.cede(.70, (-1.40, -1.18), (.5, 1), .16, (.05, .5), .16), P.cede(.85, (1.13, -1.31), (-.4, 1), .16, (.05, .5), .16)]
FINAL = [(1.35, "suelta", dict(altura=.92, en=.6)), (1.90, "suelta", dict(altura=.56, en=.6))]
GUIONES = [
    # ceden las columnas del pórtico y el frente de la nave se viene por la escalera
    [P.saca(.04, (-.96, .88, -.72, -.30), (.55, 1.55), (0, .3), .22), P.empuja(.10, (0, -.3, 2.1), (0, -1), 20, 1.4), P.afloja(.30, (0, -.4, 1.8), 2.2, 2.6), P.saca(.55, (.80, 1.20, -.6, 1.2), (.55, 1.2), (0, .3), .16),
     P.saca(.70, (-1.26, -.88, -.6, 1.2), (.55, 1.2), (0, .3), .16), P.saca(.80, (-1.2, 1.1, 1.0, 1.25), (.55, 1.2), (0, 1.9), .16), *ALTARES, *FINAL],
    # cede el ala del este, y arrastra la nave
    [P.saca(.04, (.60, 1.20, -.62, 1.20), (.55, 1.35), (-.2, .3), .20), P.empuja(.12, (.2, .3, 2.0), (1, 0), 18, 1.5), P.afloja(.30, (1.0, .3, 1.7), 2.0, 2.8), P.saca(.60, (-.95, .7, -.70, -.35), (.55, 1.4), (0, .6), .16),
     P.saca(.80, (-1.26, -.70, -.6, 1.2), (.55, 1.2), (-1.9, .3), .16), *ALTARES, *FINAL],
    # se hunde sobre su plataforma
    [P.sienta(.05, (-.90, .82, -.60, 1.0), (.55, 1.50), .14), P.afloja(.10, (0, .3, 1.4), 2.2, 2.6, .04), P.saca(.45, (.98, 1.20, -.6, 1.2), (.55, 1.3), (1.9, .3), .16), P.saca(.55, (-1.26, -1.05, -.6, 1.2), (.55, 1.3), (-1.9, .3), .16),
     P.saca(.65, (-1.2, 1.1, 1.0, 1.25), (.55, 1.3), (0, 1.9), .16), *ALTARES, *FINAL],
]
BAJA = (.28, [P.tramo(.10, -.7, -.95), P.tramo(.25, 1.36, .2), P.tramo(.40, -1.42, .3), P.tramo(.55, .2, 1.34), (.30, "suelta", dict(altura=.12, en=1.1))])


def ajustar(ed):
    ed.enteras(piso=lambda p: .50 if p.lo.z > .48 else .04)
    firmes(ed, ("plataforma", "escalera_frente", "escalera_este", "pano", "frente_ala", "pilar", "punta_de_pilar", "pedestal", "nave", "portico", "abanico"), (FALDON, POSTE))
    faltan(ed, "almenas", .30, .16, 1.2)
    faltan(ed, "techo_nave", .30, .22, 1.0)
    faltan(ed, "remate", .16, .25, 1.4)
    ed.dano_en_orden()


def alrededor(u):
    terreno(u, P, 2.0)
    c = P.aca(-.04, .29)
    u.andamio((c.x, c.y, 2.32, 1.74), 1.70, [("pano", k) for k in range(3)], "EON", nivel=.44, paso=.50, sep=.16, piso=.50, giro=P.g, sale=.570, salvo=lambda p: p.turno > .55)


TROZO, LOSA = (.54, .36), .48
SIN_REVES = ("plataforma", "pedestal", "escalera_frente", "escalera_este", "abanico", "punta_de_pilar")
GRUESO = {"pano": .09, "*": .07}
COMO = {n: {"pintado": "piedra", "azulejo": "piedra", "vidriado": "piedra", "manto": "revoque"} for n in ("almenas", "remate", "nave", "escalera_frente", "abanico", "remate_atras")}
