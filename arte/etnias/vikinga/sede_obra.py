"""La obra y el derrumbe de la sede vikinga: qué se arma primero, qué hay alrededor y qué cede cuando cae.

Lo general está en arte/armado/ (docs/obra-y-derrumbe.md; qué es cada nombre, en armado/taller.py, clase Obras) y lo de los edificios de estas etnias, en
../ayuda_obra.py. Lo corre sede.py. u al este, v al norte, z arriba, en casilleros desde el centro, con la sede derecha.
Primero los postes y los tablones del salón; las tres chozas del costado; la paja, del alero para arriba, con sus palos y sus sogas; las tijeras y los pilares
del frente; al final los escudos, el martillo y la bandera. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import ayuda_obra as A
from armado.piezas import TECHO

P = A.Plano(-26, ("cerca",))
aca = P.aca

PARTES = ("frente", "costados", "techo_paja", "varas", "sogas", "puntas", "pilar", "tijera", "muros", "techo_casco", "cruza", "baja_punta", "tragaluz", "fogon", "mastil", "cerca", "alrededor")
JUNTAS = ("chivo", "escudo", "martillo", "lena", "barril")

PLAN = {
    "costados": (.040, .340), "frente": (.200, .420), "pilar": (.400, .480), "techo_paja": (.420, .680), "varas": (.670, .720), "sogas": (.720, .770), "puntas": (.710, .750), "tijera": (.680, .730),
    "muros": (.250, .400), "techo_casco": (.400, .600), "cruza": (.600, .660), "baja_punta": (.640, .670), "tragaluz": (.600, .640), "cerca": (.660, .800), "fogon": (.800, .830),
    "chivo": (.780, .820), "escudo": (.830, .900), "martillo": (.860, .864), "mastil": (.900, .930), "*": (.880, .945),
}

# De dónde sale el humo cuando está dañado: los dos faldones del salón
FOCOS = [(.113, -1.168, 1.558, 1.0), (.789, .116, 1.468, 1.0), (-.558, -.507, 1.542, .8)]
CORRAL = (2.25, 2.40)
LADO_SUELO = 5.2
S = .17              # el eje del salón: las paredes, en u -.43 y .77, y de v -1.43 a 1.30
CHOZAS = ((1.45, -.65), (1.45, .25), (-1.26, -.52))


def pared(cuando, este, v=(-1.6, 1.4), lejos=.24):
    return P.saca(cuando, (.66, .92) if este else (-.58, -.32), v, (.06, .95), (S, 0), lejos)


def choza(cuando, k):
    u, v = CHOZAS[k]
    return P.afloja(cuando, u, v, .4, 2.4, .7), P.saca(cuando + .10, (u - .5, u + .5), (v - .5, v + .5), (.0, .32), (u, v), .10)


# el tímpano del fondo es un solo paño de tablas: se le saca el pie, o queda apoyado en el montón
RESTO = [P.saca(.42, (-.55, .90), (1.12, 1.45), (.0, .75), (S, .2), .26), P.empuja(.50, S, 2.0, 1.6, 14, 1.1), P.saca(.60, (-.85, -.20), (-2.0, -1.45), (.0, .80), (.4, -1.4), .20), P.voltea(.10, "mastil", (-.13, 1.50), (.35, -1), .8, .45)]
GUIONES = [
    # cede la pared del este, y el salón se acuesta para ahí
    [pared(.04, True), P.afloja(.35, S, -.4, 1.5, 2.4, 1.6), pared(.55, False, lejos=.18), *choza(.60, 0), *choza(.80, 1), *choza(.95, 2), *RESTO, *P.final(.50, .30)],
    # se hunde de adelante para atrás
    [P.saca(.04, (-.60, .95), (-1.75, -.80), (.02, .95), (S, .4), .26), P.afloja(.30, S, -1.2, 1.4, 1.8, 3.2), pared(.60, False, (-.8, 1.4), .18), pared(.80, True, (-.8, 1.4), .18), *choza(.50, 2), *choza(.65, 0), *choza(.95, 1), *RESTO, *P.final(.50, .30)],
    # se sienta: las dos paredes a la vez
    [pared(.05, True, lejos=.14), pared(.12, False, lejos=.14), P.afloja(.20, S, 0, .8, 2.6, 2.4, .04), *choza(.55, 1), *choza(.70, 2), *choza(.85, 0), *RESTO, *P.final(.50, .30)],
]
BAJA = (.30, [pared(.10, True, lejos=.22), pared(.30, False, lejos=.22), P.saca(.55, (-.40, .74), (1.1, 1.45), (.05, 1.0), (S, 0), .22), P.saca(.70, (-.40, .74), (-1.6, -1.2), (.05, 1.0), (S, 0), .22), (.30, "suelta", dict(altura=.06, en=1.1))])


def turnos(ed):
    A.ordenar(ed, PLAN, (("costados", "frente", "techo_paja", "varas", "sogas", "puntas", "tijera", "pilar"), "muros", "techo_casco"))
    ed.apoyar()
    A.atrasadas(ed, PLAN)


def ajustar(ed):
    """De dónde viene cada cosa, y qué hace el daño."""
    ed.enteras()
    A.firme(ed, "costados", "frente", "pilar", "muros", "tijera", "mastil", "cerca")
    A.se_cae(ed, lambda p: A.es(p, "techo_paja", "techo_casco") and p.rango == TECHO, .22)
    A.se_cae(ed, lambda p: p.junta == "escudo", .35)
    for p in ed.piezas:
        if p.junta == "martillo":
            A.espera(p, .800, aca(-.75, .10))
    ed.dano_en_orden()


def alrededor(u):
    """Lo que hay en el terreno mientras se construye. Las banderas de las esquinas las pone el juego."""
    u.traza(3.84, banderas=False, turno=(0, .014), hasta=.110, grueso=2.2)
    u.tierra(P.tierra((-.90, -1.75, .14), (.95, -1.72, .13), (1.75, -1.30, .13), (-1.75, .50, .13), (.40, 1.72, .14)), turno=(.014, .040), hasta=(.10, .20))
    u.pila_madera(*aca(-1.40, .90).xy, P.g + math.pi / 2, (.05, .30), filas=(5, 3), turno=.030)
    u.pila_madera(*aca(1.40, 1.35).xy, P.g, (.08, .33), r0=.036, filas=(4, 5), turno=.045, tablas=True)
    u.pila_madera(*aca(.35, -1.82).xy, P.g, (.28, .46), r0=.022, filas=(7, 3), turno=.060)
    u.caballetes(*aca(-1.05, .35).xy, P.g, turno=.050, sale=.390)
    u.herramientas(*aca(1.10, -1.60).xy, .4, turno=.040, sale=.60)
    c = aca(S, -.06)
    u.andamio((c.x, c.y, 1.62, 3.12), 1.20, [("costados", 0)], "O", nivel=.46, paso=.62, sep=.15, giro=P.g, sale=.700, salvo=lambda p: p.turno > .69)


TROZO, LOSA = (.36, .24), .42
SIN_REVES = ("techo_paja", "techo_casco")
GRUESO = {"cerca": .08, "*": .05}
