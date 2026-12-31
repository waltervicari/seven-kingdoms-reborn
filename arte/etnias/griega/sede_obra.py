"""La obra y el derrumbe de la sede griega: qué se arma primero, qué hay alrededor y qué cede cuando cae.

Lo corre sede.py. Qué es cada nombre, en arte/armado/taller.py, clase Obras; lo que comparte con las otras, en arte/etnias/obra_comun.py.
Primero las gradas; después las columnas, que se paran enteras, y la sala del dios; la viga, los dos tramos del techo con sus frontones, los pórticos y, al final,
el altar, el fénix y los canteros. GPL-3.0-or-later. Parte de 7k-moderno.
"""
from armado.piezas import FALDON, POSTE, TECHO
from obra_comun import Plano, faltan, firmes, terreno

MURO = ("basamento",)
P = Plano(-22, MURO, (.02, .16))
MAPA = Plano(-22)

PARTES = ("basamento", "columnas", "sala", "entablamento", "techo", "agua", "cresta", "faja", "timpano", "mastil", "portico", "pabellon", "cantero", "altar", "flancos", "alrededor")
JUNTAS = ("columna", "fenix_tallado", "rezador", "palmeta", "fuente", "fenix_de_bronce", "tripode", "herma", "arbol", "anfora", "yuyo")

PLAN = {
    "basamento": (.030, .170), "columnas": (.180, .400), "sala": (.170, .390), "entablamento": (.410, .520), "techo": (.525, .580), "timpano": (.530, .560), "faja": (.540, .600), "agua": (.590, .760),
    "cresta": (.760, .780), "fenix_tallado": (.620, .625), "rezador": (.630, .660), "palmeta": (.785, .800), "mastil": (.810, .820),
    "portico": (.420, .660), "pabellon": (.500, .700), "altar": (.600, .700), "fenix_de_bronce": (.720, .725), "fuente": (.700, .705), "herma": (.710, .715), "flancos": (.800, .840), "cantero": (.800, .870),
    "*": (.880, .945),
}
FOCOS = [(.45, -.25, 1.95, 1.0), (-.60, -.30, 1.95, 1.0), (.40, .55, 2.25, .8)]
CORRAL = (2.25, 2.40)
LADO_SUELO = 5.2

A, L = .76, .95              # las filas de columnas, desde el medio
OTROS = [P.afloja(.55, (-1.62, .1, .5), 2.6, .8), P.afloja(.65, (1.20, -1.2, .5), 2.6, .9), P.afloja(.75, (1.25, .1, .5), 2.6, .7), P.afloja(.85, (-.3, -1.7, .4), 2.6, .6),
         (1.30, "suelta", dict(altura=.80, en=.6)), (1.85, "suelta", dict(altura=.10, en=.6))]
GUIONES = [
    # ceden las columnas del frente y el techo se viene para adelante, tramo por tramo
    [P.saca(.04, (-.90, .90, -1.05, -.62), (.45, 1.20), (0, -.2), .20), P.afloja(.12, (0, -.9, 1.5), 1.9, 2.6), P.saca(.55, (-.60, .60, -.60, .10), (.45, 1.1), (0, .4), .16), P.empuja(.50, (0, .3, 1.8), (0, -1), 14, 1.4),
     P.saca(.85, (-.90, .90, .60, 1.0), (.45, 1.1), (0, .3), .16), *OTROS],
    # cede la fila del oeste y todo se acuesta para ese lado
    [P.saca(.04, (-.92, -.60, -1.0, 1.0), (.45, 1.20), (0, 0), .20), P.afloja(.15, (-.8, 0, 1.5), 2.0, 2.6), P.empuja(.12, (.1, 0, 1.8), (-1, 0), 18, 1.5), P.saca(.60, (-.55, .55, -.55, .70), (.45, 1.1), (.6, 0), .16),
     P.saca(.75, (.60, .92, -1.0, 1.0), (.45, 1.2), (1.1, 0), .14), *OTROS],
    # se hunde al medio: primero la sala, y las columnas de afuera caen para adentro
    [P.sienta(.04, (-.58, .58, -.66, .78), (.42, 1.25), .12), P.afloja(.10, (0, 0, 1.4), 2.2, 2.6, .04), P.saca(.40, (.60, .92, -1.0, 1.0), (.45, 1.2), (1.2, 0), .16), P.saca(.50, (-.92, -.60, -1.0, 1.0), (.45, 1.2), (-1.2, 0), .16),
     P.saca(.60, (-.9, .9, -1.05, -.75), (.45, 1.2), (0, -1.4), .16), P.saca(.70, (-.9, .9, .75, 1.05), (.45, 1.2), (0, 1.4), .16), *OTROS],
]
BAJA = (.24, [P.tramo(.10, -.7, -1.1), P.tramo(.25, .85, .2), P.tramo(.40, -.85, .3), P.tramo(.55, .3, 1.0), (.30, "suelta", dict(altura=.05, en=1.1))])


def ajustar(ed):
    ed.enteras(piso=lambda p: .38 if p.lo.z > .37 else .06 if p.lo.z > .05 else 0.0)
    firmes(ed, ("basamento", "columnas", "sala", "entablamento", "techo", "timpano", "faja", "altar"), (FALDON, POSTE))
    faltan(ed, "agua", .36, .16, 1.1)
    faltan(ed, "portico", .18, .22, 1.2, si=lambda p: p.rango == TECHO)
    for p in ed.piezas:
        if p.mat == "hueco":      # el cielo raso oscuro, cuando el techo ya lo tapa
            p.turno = max(p.turno, .715)
    ed.dano_en_orden()


def alrededor(u):
    terreno(u, MAPA, 2.0)
    u.caballetes(*MAPA.aca(-.15, -1.68).xy, MAPA.g, turno=.200, sale=.580)
    c = P.aca(0, 0)
    u.andamio((c.x, c.y, 1.90, 2.30), 1.62, [("columnas", 0), ("entablamento", 0)], "EON", nivel=.50, paso=.52, sep=.14, giro=P.g, sale=.590, salvo=lambda p: p.turno > .57)


TROZO, LOSA = (.48, .32), .46
SIN_REVES = ("columnas", "cantero", "portico", "flancos")
GRUESO = {"sala": .08, "entablamento": .08, "*": .06}
COMO = {n: {"manto": "piedra", "guarda": "piedra"} for n in ("timpano", "faja", "entablamento", "palmeta", "portico")}
COMO["pabellon"] = {"manto": "teja"}
