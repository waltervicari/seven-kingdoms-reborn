"""La obra y el derrumbe de la sede china: qué se arma primero, qué hay alrededor y qué cede cuando cae.

Lo general está en arte/armado/ (docs/obra-y-derrumbe.md; qué es cada nombre, en armado/taller.py, clase Obras) y lo de los edificios de estas etnias, en
../ayuda_obra.py. Lo corre sede.py. u al este, v al norte, z arriba, en casilleros desde el centro, con la sede derecha.
Primero la muralla con el pie de las cuatro torres, y el basamento; adentro, la terraza y el salón, un piso y su techo, y el otro; los faroles de las torres con
su techo en punta, los pabellones y la campana; al final los leones, los pendones y la bandera. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import ayuda_obra as A
from armado.piezas import TECHO

P = A.Plano(-22, ("lienzo", "zocalo", "patio"))
aca = P.aca

PARTES = ("fuste", "farol", "en_punta", "lienzo", "patio", "porton", "terraza", "zocalo", "escalera", "cuerpo", "columnas", "falda", "faldon_y_hastial", "cumbrera", "rampa_tallada", "campana", "pabellones", "dos_aguas", "mastil",
          "candil", "ofrendas")
JUNTAS = ("dragon", "guardian", "incensario", "pendon", "guirnalda", "tinaja", "canasto")

# las torres (fuste, farol): 0 la del suroeste, y en ronda. cuerpo y falda: 0 el piso de abajo del salón, 1 el de arriba
PLAN = {
    "patio": (.030, .060), "lienzo": (.050, .260), "zocalo": (.080, .260), ("fuste", 3): (.050, .360), ("fuste", 2): (.070, .390), ("fuste", 0): (.090, .420), ("fuste", 1): (.110, .440), "fuste": (.050, .440),
    "terraza": (.250, .360), "escalera": (.300, .380), "porton": (.240, .460), "rampa_tallada": (.360, .400), "columnas": (.350, .440), ("cuerpo", 0): (.340, .460), ("falda", 0): (.460, .560), ("cuerpo", 1): (.550, .610),
    ("falda", 1): (.610, .670), "cuerpo": (.340, .610), "falda": (.460, .670), "faldon_y_hastial": (.660, .730), "cumbrera": (.720, .760),
    "farol": (.440, .580), "en_punta": (.580, .720), "pabellones": (.340, .500), "dos_aguas": (.500, .640), "campana": (.480, .600),
    "guardian": (.820, .860), "incensario": (.780, .800), "pendon": (.870, .900), "guirnalda": (.880, .900), "mastil": (.900, .930), "*": (.860, .945),
}

# De dónde sale el humo cuando está dañado: los techos del salón
FOCOS = [(.288, -.407, 1.351, 1.0), (-.315, .021, 2.065, 1.0), (.226, .133, 2.461, .8)]
CORRAL = (2.25, 2.40)
LADO_SUELO = 5.2
TORRES = [(-1.335, -1.335), (1.335, -1.335), (1.335, 1.335), (-1.335, 1.335)]
SALON = (0, .44)     # el piso de la terraza, a .58; las paredes de abajo, de u -.82 a .82 y de v -.09 a .96


def torre(cuando, k, hacia, lejos=.22):
    return P.cede(cuando, TORRES[k], hacia, (.12, .85), .34, lejos), P.afloja(cuando + .45, *TORRES[k], 1.4, 2.8, .8)


RESTO = [P.saca(.60, (-1.6, -1.0), (-.45, .42), (.05, .75), (-1.9, 0), .14), P.saca(.75, (1.0, 1.6), (-.45, .42), (.05, .75), (1.9, 0), .14), P.saca(.70, (.35, 1.05), (-1.10, -.55), (.10, .60), (1.2, -.8), .14),
         P.afloja(.80, -.10, -1.40, .5, 2.4, .7), P.voltea(.12, "mastil", (-.16, 1.43), (.30, -1), .8, .45)]
GUIONES = [
    # el salón se viene abajo sobre el patio
    [P.saca(.04, (-1.10, 1.10), (-.30, .40), (.60, 1.18), (0, 1.3), .24), P.empuja(.10, 0, 1.8, 1.6), P.afloja(.50, *SALON, 1.6, 2.4, 1.8), *torre(.25, 0, (1, .3)), *torre(.45, 1, (-.3, 1)), *torre(.60, 3, (1, -.4)), *torre(.75, 2, (-1, -.3)), *RESTO, *P.final(.80, .48)],
    # se va para atrás, y se lleva las torres del norte
    [P.saca(.04, (-1.10, 1.10), (.45, 1.20), (.60, 1.18), (0, -.4), .24), P.empuja(.10, 0, -.9, 1.6), P.afloja(.45, 0, .7, 1.6, 2.6, 1.8), *torre(.20, 2, (-1, .2)), *torre(.35, 3, (.2, -1)), *torre(.55, 0, (.4, 1)), *torre(.75, 1, (-1, .3)), *RESTO, *P.final(.80, .48)],
]
BAJA = (.30, [*(P.saca(.10 + .15 * k, (u - .30, u + .30), (v - .30, v + .30), (.05, .90), (u * .7, v * .7), .22) for k, (u, v) in enumerate(TORRES)),
              P.saca(.30, (-1.2, 1.2), (-.45, .0), (.05, .60), (0, .4), .18), P.saca(.60, (.9, 1.45), (-1.1, 1.1), (.10, .45), (.6, 0), .18), P.saca(.75, (-1.45, -.9), (-1.1, 1.1), (.10, .45), (-.6, 0), .18), (.30, "suelta", dict(altura=.06, en=1.1))])


def turnos(ed):
    A.ordenar(ed, PLAN, (("zocalo", "terraza", "columnas", "cuerpo", "falda", "faldon_y_hastial", "cumbrera"), ("fuste", "farol", "en_punta"), ("pabellones", "dos_aguas", "campana"), "porton"))
    ed.apoyar()
    A.atrasadas(ed, PLAN)
    A.juntar(ed)
    c = aca(-.16, 1.43)                      # el remate del mástil, con su palo
    A.pegar(ed, lambda p: p.lo.z > 2.80 and p.largo < 1 and (p.c.xy - c.xy).length < .30)


def ajustar(ed):
    """De dónde viene cada cosa, y qué hace el daño."""
    ed.enteras(piso=lambda p: .58 if p.lo.z > .58 and A.es(p, "cuerpo", "columnas", "falda", "faldon_y_hastial") else 0.0)
    A.firme(ed, "lienzo", "fuste", "zocalo", "terraza", "porton", "escalera", "patio", "columnas", "mastil")
    A.se_cae(ed, lambda p: A.es(p, "falda", "faldon_y_hastial", "dos_aguas") and p.rango == TECHO, .18)
    # el techo de la torre de adelante se cae casi entero
    A.se_cae(ed, lambda p: p.parte == ("en_punta", 1), .60)
    for p in ed.piezas:
        if p.junta == "guardian":
            A.espera(p, .760, aca(0, -.40))
    ed.dano_en_orden()
    A.livianas(ed, .7, "fuste", "porton", "columnas", "farol", "escalera", "terraza", "cuerpo")


def alrededor(u):
    """Lo que hay en el terreno mientras se construye. Las banderas de las esquinas las pone el juego."""
    u.traza(3.84, banderas=False, turno=(0, .014), hasta=.110, grueso=2.2)
    u.tierra(P.tierra((-.75, -1.80, .15), (.70, -1.80, .14), (1.80, -.50, .14), (1.80, .60, .15), (.40, 1.78, .14), (-.60, 1.80, .14), (-1.80, .40, .14)), turno=(.014, .040), hasta=(.10, .20))
    u.pila_piedra(*aca(-1.05, -1.95).xy, P.g, (.08, .40), filas=(4, 1, 2), reg="ladrillo")
    u.pila_madera(*aca(1.90, .95).xy, P.g + math.pi / 2, (.34, .60), filas=(5, 3), turno=.050)
    u.pila_madera(*aca(-1.92, .85).xy, P.g + math.pi / 2, (.40, .66), r0=.036, filas=(4, 5), turno=.060, tablas=True)
    u.caballetes(*aca(.70, -.80).xy, P.g, turno=.100, sale=.440)
    u.herramientas(*aca(.75, -1.90).xy, .4, turno=.040, sale=.46)
    c = aca(*TORRES[1])
    u.andamio((c.x, c.y, .62, .62), 1.75, [("fuste", 1)], "SE", nivel=.58, paso=.62, sep=.15, giro=P.g, sale=.735, salvo=lambda p: p.turno > .73)
    c = aca(*SALON)
    u.andamio((c.x, c.y, 2.10, 1.60), 1.25, [("cuerpo", 0)], "E", nivel=.42, paso=.52, sep=.20, piso=.12, giro=P.g, sale=.455, salvo=lambda p: p.turno > .45)


TROZO, LOSA = (.44, .30, (.80, .55)), .50          # los techos, en pedazos más grandes: cada corte repite vértices, y el modelo tiene tope (6 MB)
SIN_REVES = ("chica", "fuste", "patio", "falda", "faldon_y_hastial", "en_punta", "dos_aguas")
GRUESO = {"lienzo": .10, "zocalo": .08, "*": .05}
