"""La obra y el derrumbe de la sede japonesa: qué se arma primero, qué hay alrededor y qué cede cuando cae.

Lo general está en arte/armado/ (docs/obra-y-derrumbe.md; qué es cada nombre, en armado/taller.py, clase Obras) y lo de los edificios de estas etnias, en
../ayuda_obra.py. Lo corre sede.py. u al este, v al norte, z arriba, en casilleros desde el centro, con la sede derecha.
Primero el pie de piedra calzada en seco, con las esquinas trabadas; arriba, la torre piso por piso, cada uno con su techo; los hastiales y los dos depósitos de los
costados; al final la mano con la esfera y la bandera. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import ayuda_obra as A
from armado.piezas import TECHO

P = A.Plano(-28, ("ishigaki", "esquina"))
aca = P.aca

PARTES = ("ishigaki", "esquina", "piedra", "borde", "baranda", "escalera", "aros", "cordon", "cuerpo_blanco", "falda", "irimoya", "dos_aguas", "panza", "ventanas_del_hastial", "deposito", "pie_de_cantera", "mastil", "alrededor")
JUNTAS = ("shachihoko", "cara_del_dios", "mano", "brasero", "barril", "fardos", "oni")

# cuerpo_blanco: los cinco pisos. falda: 0 a 3, sus techos; 4, la del de arriba. dos_aguas: 0 el hastial grande del frente, 1 y 2 los chicos; los otros, los depósitos
PLAN = {
    "ishigaki": (.030, .300), "esquina": (.030, .310), "piedra": (.030, .310), "borde": (.300, .350), "escalera": (.290, .360),
    ("cuerpo_blanco", 0): (.340, .420), ("falda", 0): (.420, .490), ("cuerpo_blanco", 1): (.500, .540), ("falda", 1): (.540, .580), ("cuerpo_blanco", 2): (.560, .600), ("falda", 2): (.600, .640),
    ("cuerpo_blanco", 3): (.630, .660), ("falda", 3): (.660, .690), ("cuerpo_blanco", 4): (.685, .710), ("falda", 4): (.710, .740), "cuerpo_blanco": (.340, .710), "falda": (.420, .740), "irimoya": (.735, .770), "shachihoko": (.775, .790),
    ("dos_aguas", 0): (.490, .530), "dos_aguas": (.700, .760), "panza": (.720, .760), "ventanas_del_hastial": (.740, .760), "cara_del_dios": (.780, .790),
    "pie_de_cantera": (.080, .140), "deposito": (.300, .460), "baranda": (.780, .820), "aros": (.840, .870), "cordon": (.830, .860), "mano": (.860, .870), "mastil": (.900, .930), "*": (.870, .945),
}

# De dónde sale el humo cuando está dañado: tres techos de la torre
FOCOS = [(-1.169, -.537, 1.324, 1.0), (.059, -.783, 2.311, .8), (-.562, -.503, 1.926, 1.0)]
CORRAL = (2.25, 2.40)
LADO_SUELO = 5.2
T = (0, -.02)        # el pie de piedra llega a .74 y ahí empieza la torre: medio lado, .9


def lado(cuando, u, v, lejos=.20):
    """Un tramo del pie de piedra que se abre."""
    return P.saca(cuando, (u - .45, u + .45), (v - .45, v + .45), (.10, .74), (u * .4, v * .4), lejos)


RESTO = [P.afloja(.40, 1.55, .33, .4, 2.4, .8), P.saca(.55, (1.25, 1.90), (-.3, .95), (.05, .50), (1.55, .33), .10), P.afloja(.60, -1.60, -.22, .4, 2.4, .7), P.saca(.70, (-1.95, -1.25), (-.85, .4), (.05, .50), (-1.60, -.22), .10),
         P.voltea(.12, "mastil", (-1.22, 1.22), (1, -.7), .8, .45), P.afloja(.50, *T, 2.6, 2.4, 1.4)]
GUIONES = [
    # la torre se vuelca para el frente y se desarma en el aire
    [P.saca(.04, (-1.0, 1.0), (-1.0, -.15), (.80, 1.20), (0, .8), .24), P.empuja(.10, 0, 1.5, 2.2, 20, 1.6), P.afloja(.45, *T, 1.5, 2.6, 2.0), *RESTO, lado(.70, 1.1, -1.1), lado(.85, -1.1, -1.1), lado(1.0, 1.2, .3), *P.final(1.10, .84)],
    # para el lado del oeste
    [P.saca(.04, (-1.0, -.15), (-1.0, 1.0), (.80, 1.20), (.8, 0), .24), P.empuja(.10, 1.5, 0, 2.2, 20, 1.6), P.afloja(.45, -.3, 0, 1.5, 2.6, 2.0), *RESTO, lado(.65, -1.1, .9), lado(.80, -1.1, -1.1), lado(1.0, .2, -1.2), *P.final(1.10, .84)],
    # se sienta sobre su pie, un piso adentro del otro
    [P.saca(.05, (-1.0, 1.0), (-1.0, 1.0), (.80, 1.15), T, .13), P.afloja(.14, *T, 1.0, 2.6, 2.8, .04), *RESTO, lado(.70, -1.1, -1.1, .16), lado(.90, 1.1, .9, .16), *P.final(1.10, .84)],
]
BAJA = (.30, [lado(.10 + .15 * k, u, v, .26) for k, (u, v) in enumerate(((.1, -1.2), (1.2, .2), (-1.2, .3), (1.1, -1.1), (-1.1, -1.1), (.0, 1.2)))] + [(.30, "suelta", dict(altura=.10, en=1.1))])


def turnos(ed):
    A.ordenar(ed, PLAN, (("ishigaki", "esquina", "piedra", "borde"), ("cuerpo_blanco", "falda", "irimoya", "dos_aguas", "panza", "ventanas_del_hastial"), ("deposito", "pie_de_cantera")))
    # el techo de un depósito va con su depósito, no con la torre
    for p in ed.piezas:
        if A.es(p, "dos_aguas") and p.hi.z < 1.0:
            p.turno = .460 + .10 * (p.lo.z - .5) / .45
    ed.apoyar()
    A.atrasadas(ed, PLAN)
    A.juntar(ed)


def ajustar(ed):
    """De dónde viene cada cosa, y qué hace el daño."""
    ed.enteras(piso=lambda p: .74 if p.lo.z > .74 else 0.0)
    A.firme(ed, "ishigaki", "esquina", "piedra", "borde", "escalera", "pie_de_cantera", "mastil")
    A.se_cae(ed, lambda p: A.es(p, "falda", "irimoya", "dos_aguas") and p.rango == TECHO and p.lo.z > 1.0, .18)
    # el depósito del este pierde medio techo
    A.se_cae(ed, lambda p: A.es(p, "dos_aguas") and p.lo.z < 1.0 and aca(1, 0).dot(p.c) > 1.0, .55)
    for p in ed.piezas:
        if p.junta == "mano":
            A.espera(p, .790, aca(.55, -.10))
    ed.dano_en_orden()
    A.livianas(ed, .65, "esquina", "cuerpo_blanco", "escalera", "borde", "cordon", "baranda")


def alrededor(u):
    """Lo que hay en el terreno mientras se construye. Las banderas de las esquinas las pone el juego."""
    u.traza(3.84, banderas=False, turno=(0, .014), hasta=.110, grueso=2.2)
    u.tierra(P.tierra((-1.10, -1.80, .15), (.70, -1.85, .14), (1.80, -.70, .14), (.60, 1.75, .14), (-.80, 1.75, .14), (-1.80, .90, .14)), turno=(.014, .040), hasta=(.10, .20))
    u.pila_piedra(*aca(-1.35, -1.85).xy, P.g, (.06, .30), filas=(4, 1, 2), reg="roca")
    u.pila_piedra(*aca(1.70, -1.30).xy, P.g + .4, (.08, .32), filas=(3, 2, 3), reg="roca")
    u.pila_madera(*aca(1.75, 1.45).xy, P.g, (.34, .60), filas=(5, 3), turno=.050)
    u.pila_madera(*aca(-1.75, 1.10).xy, P.g + math.pi / 2, (.42, .68), r0=.036, filas=(4, 5), turno=.060, tablas=True)
    u.caballetes(*aca(.95, -1.80).xy, P.g, turno=.290, sale=.700)
    u.herramientas(*aca(.35, -1.95).xy, .4, turno=.040, sale=.46)
    c = aca(*T)
    u.andamio((c.x, c.y, 2.86, 2.86), .62, [("ishigaki", 0)], "SE", nivel=.40, paso=.80, sep=.12, giro=P.g, sale=.480, salvo=lambda p: p.turno > .47)
    u.andamio((c.x, c.y, 2.04, 2.04), 1.55, [("cuerpo_blanco", 0)], "O", nivel=.56, paso=.72, sep=.34, piso=.74, giro=P.g, sale=.430, salvo=lambda p: p.turno > .42)


TROZO, LOSA = (.40, .26), .44
SIN_REVES = ("chica", "cordon", "borde", "falda", "irimoya", "dos_aguas", "panza")
GRUESO = {"ishigaki": .10, "esquina": .10, "piedra": .10, "*": .045}
