"""Cómo se arman y se caen las casas mayas, y lo que tienen alrededor. Son datos: lo general está en arte/armado/casas.py, y qué es cada nombre, en su clase
Casas. Lo usa viviendas.py. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import datos
from armado.piezas import ADORNO, FALDON, POSTE, VIGA, V

MADERA = (POSTE, VIGA, FALDON)

PARTES = ("terraza", "escalera", "pared", "jaula", "techo_palma", "cumbrera", "oreja", "boquete", "tela", "piedras_al_pie", "pie")
JUNTAS = ("puerta", "olla", "canasto", "metate", "lena", "olla_punta", "yuyo")

# La terraza de piedra, los horcones, la pared de palos o de embarro, las puertas, el techo de palma del alero para arriba, y las cosas de todos los días
PLAN = {
    "terraza": (.005, .22), "escalera": (.18, .26), "pared": (.32, .54, {MADERA: (.24, .46), ADORNO: (.52, .58)}), "jaula": (.34, .54, {MADERA: (.26, .50)}),
    "techo_palma": (.54, .82), "cumbrera": (.82, .88), "oreja": (.84, .89), "boquete": (.80, .87), "tela": (.88, .94), "piedras_al_pie": (.20, .30),
    "*": (.88, .97),
}
SEGUNDOS = (4.6, 2.0)
TROZO = (.30, .20)
GRUESO = {"terraza": .08, "escalera": .06, "*": .038}

TECHOS = ("techo_palma", "cumbrera", "oreja", "boquete")
CHIMENEAS = ()
PAREDES = ("pared", "jaula")
PISOS = ()
ZOCALOS = ("terraza", "escalera")
CASAS = tuple(datos.TECHOS)
ASTAS = ("mastil",)


def ajustar(n, ed):
    if n == "mastil":                     # el palo se para y se tumba entero, con el penacho y las sogas
        palo = max(ed.piezas, key=lambda p: p.largo)
        fuera = V((.78, -.62, 0))
        c = dict(corre=V((.05, -.04, .035)), giro=V((0, 0, 1)).cross(fuera) * (math.pi / 2 - .02), seg=1.05, espera=.55, centro=V((0, 0, 0)), sube=-1.0, alto=.05)
        for p in ed.piezas:
            if p is palo or p.lo.z > .3:
                p.cae = dict(c)
                p.turno, p.dura, p.modo, p.pivote, p.desde, p.giro = palo.turno, palo.dura, palo.modo, palo.pivote, palo.desde, palo.giro
