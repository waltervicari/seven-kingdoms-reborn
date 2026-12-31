"""Cómo se arman y se caen las casas persas, y lo que tienen alrededor. Son datos: lo general está en arte/armado/casas.py, y qué es cada nombre, en su clase
Casas. Lo usa viviendas.py. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import datos
from armado.piezas import ADORNO, FALDON, POSTE, VIGA, V

MADERA = (POSTE, VIGA, FALDON)

PARTES = ("muros", "coronar", "piso", "tejuelas", "lomo", "lucera", "cabezas", "canalon", "friso", "almenas", "almenas_en_fila", "pared_arco", "nicho", "aro", "boveda", "cupula", "torre_de_viento", "escalera", "zocalo", "pilastras")
JUNTAS = ("almena", "puerta", "columna", "tapiz", "alfombra", "rollo", "sombra", "tinaja", "saco", "lena", "yuyo", "escalera_mano", "estanque_")

# Las paredes de adobe, los palos del techo, la azotea de barro o las bóvedas de ladrillo, el pretil, las almenas, y al final las tinajas y las alfombras
PLAN = {
    "zocalo": (.0, .10), "pilastras": (.30, .50),      # de la casa de columnas: sin el zócalo no arranca nada
    "muros": (.01, .50, {MADERA: (.44, .52), ADORNO: (.50, .60)}), "pared_arco": (.10, .60), "nicho": (.20, .55), "escalera": (.30, .56), "columna": (.40, .50), "cabezas": (.52, .58),
    "piso": (.56, .66), "torre_de_viento": (.62, .80), "boveda": (.54, .82), "cupula": (.54, .84), "lucera": (.66, .74), "coronar": (.66, .76), "tejuelas": (.76, .82), "friso": (.76, .84), "aro": (.60, .68),
    "almenas": (.80, .89), "almenas_en_fila": (.80, .89), "lomo": (.84, .89), "canalon": (.86, .89), "*": (.88, .97),
}
SEGUNDOS = (4.6, 2.0)
TROZO = (.30, .20)
GRUESO = {"muros": .06, "boveda": .05, "cupula": .05, "*": .038}
COMO = {n: {"manto": "revoque"} for n in ("almena", "almenas", "coronar", "muros")}      # la faja del reino va pintada en el barro

TECHOS = ("piso", "boveda", "cupula", "lomo", "lucera", "coronar", "almenas", "almenas_en_fila")
CHIMENEAS = ("torre_de_viento",)
PAREDES = ("muros", "pared_arco", "nicho", "aro", "friso", "tejuelas")
PISOS = ("cabezas",)
ZOCALOS = ()
CASAS = tuple(datos.TECHOS)
ASTAS = ("mastil",)


def ajustar(n, ed):
    if n == "mastil":                     # el palo se para y se tumba entero, con la bola, los aros y las sogas
        palo = max(ed.piezas, key=lambda p: p.largo)
        fuera = V((.78, -.62, 0))
        c = dict(corre=V((.05, -.04, .035)), giro=V((0, 0, 1)).cross(fuera) * (math.pi / 2 - .02), seg=1.05, espera=.55, centro=V((0, 0, 0)), sube=-1.0, alto=.05)
        for p in ed.piezas:
            if p is palo or p.lo.z > .3:
                p.cae = dict(c)
                p.turno, p.dura, p.modo, p.pivote, p.desde, p.giro = palo.turno, palo.dura, palo.modo, palo.pivote, palo.desde, palo.giro
