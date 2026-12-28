"""Cómo se arman y se caen las casas normandas, y lo que tienen alrededor. Son datos: lo general está en arte/armado/casas.py, y qué es cada nombre, en su clase
Casas. Lo usa pueblo.py. Otra nación copia este archivo al lado de sus casas y le pone los nombres de sus funciones.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import casas
from armado.piezas import ADORNO, FALDON, PARED, POSTE, VIGA
from mathutils import Vector

V = Vector
MADERA = (POSTE, VIGA, FALDON)

PARTES = ("zocalo", "muros_de_piedra", "base_de_sillares", "pared", "pared_tablas", "travesano", "voladizo", "hastial", "hastial_tablas",
          "techo_paja", "techo_duro", "techo_tablones", "tablas_cruzadas", "chimenea", "buhardilla", "cobertizo", "galeria", "escalera_fuera", "porche",
          "alero_del_taller", "mostrador", "colmenas", "cueros", "bebedero", "heno", "viga_de_izar", "zarzo")
JUNTAS = ("ventana", "puerta", "arco", "barril", "cajon", "saco", "lena", "tocon", "gallina", "yuyo", "mata", "repollo", "rueda", "mata_de_lirios", "escudo_cometa", "estandarte", "toldo")

# Qué tramo de la obra lleva cada parte: el zócalo, todo el entramado parado, el barro entre los palos, las puertas y ventanas, el techo del alero para arriba, la
# chimenea, y al final lo de todos los días contra la pared
PLAN = {
    "zocalo": (.005, .13), "muros_de_piedra": (.005, .24, {ADORNO: (.60, .72)}), "base_de_sillares": (.005, .24),
    "pared": (.38, .60, {MADERA: (.10, .40), ADORNO: (.58, .72)}), "pared_tablas": (.38, .58), "travesano": (.36, .56), "voladizo": (.16, .36),
    "hastial": (.50, .62, {MADERA: (.34, .48), ADORNO: (.62, .72)}), "hastial_tablas": (.46, .60, {MADERA: (.40, .48), ADORNO: (.62, .72)}),
    "techo_paja": (.60, .85), "techo_duro": (.60, .85), "techo_tablones": (.58, .85), "tablas_cruzadas": (.84, .90),
    "buhardilla": (.62, .84), "cobertizo": (.72, .88), "porche": (.72, .88), "alero_del_taller": (.72, .88), "galeria": (.60, .74), "escalera_fuera": (.70, .82),
    "chimenea": (.80, .93),
    "*": (.88, .97),
}
SEGUNDOS = (4.6, 2.0)
TROZO = (.30, .20)
GRUESO = {"muros_de_piedra": .085, "base_de_sillares": .085, "zocalo": .06, "chimenea": .05, "*": .038}

# En qué pedazos se viene abajo
TECHOS = ("techo_paja", "techo_duro", "techo_tablones")
CHIMENEAS = ("chimenea",)
PAREDES = ("pared", "pared_tablas", "muros_de_piedra", "base_de_sillares", "hastial", "hastial_tablas")
PISOS = ("voladizo", "travesano")
ZOCALOS = ("zocalo",)
CASAS = tuple(casas.CASAS)
ASTAS = ("mastil",)


def ajustar(n, ed):
    if n == "mastil":                     # el palo se para y se tumba entero, con la bola y los aros
        palo = max(ed.piezas, key=lambda p: p.largo)
        fuera = V((.78, -.62, 0))
        c = dict(corre=V((.05, -.04, .035)), giro=V((0, 0, 1)).cross(fuera) * (math.pi / 2 - .02), seg=1.05, espera=.55, centro=V((0, 0, 0)), sube=-1.0, alto=.05)
        for p in ed.piezas:
            if p is palo or p.lo.z > .3:
                p.cae = dict(c)
                p.turno, p.dura, p.modo, p.pivote, p.desde, p.giro = palo.turno, palo.dura, palo.modo, palo.pivote, palo.desde, palo.giro
