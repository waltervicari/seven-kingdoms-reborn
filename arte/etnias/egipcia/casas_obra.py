"""Cómo se arman y se caen las casas egipcias, y lo que tienen alrededor. Son datos: lo general está en arte/armado/casas.py, y qué es cada nombre, en su clase
Casas. Lo usa viviendas.py. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import datos
from armado.piezas import ADORNO, FALDON, POSTE, VIGA, V

MADERA = (POSTE, VIGA, FALDON)

PARTES = ("cuerpo", "piso_de", "gola", "troncos", "escalera", "tapia", "al_pie")
JUNTAS = ("puerta", "ventanita", "tomavientos", "silo", "horno", "tapete", "ropa", "catre", "vasija", "canasto", "trampilla", "sombra", "columna", "yuyo")

# Las paredes de adobe encalado, las columnas, los troncos del techo, la azotea de barro con su cornisa, y al final los toldos, los silos y las vasijas
PLAN = {
    "cuerpo": (.01, .58, {MADERA: (.52, .60), ADORNO: (.62, .72)}), "tapia": (.10, .30), "escalera": (.30, .56), "columna": (.46, .56), "puerta": (.58, .64), "ventanita": (.58, .66),
    "troncos": (.60, .68), "piso_de": (.68, .78), "gola": (.76, .85), "trampilla": (.84, .86), "tomavientos": (.84, .88), "silo": (.82, .89), "horno": (.86, .89), "sombra": (.88, .92), "*": (.90, .97),
}
SEGUNDOS = (4.6, 2.0)
TROZO = (.36, .24)
GRUESO = {"cuerpo": .06, "*": .042}
COMO = {"cuerpo": {"manto": "revoque", "azotea": "piedra"}, "piso_de": {"azotea": "piedra"}, "gola": {"azotea": "piedra", "manto": "revoque"}}      # barro apisonado, no tejas

TECHOS = ("piso_de", "gola", "troncos")
CHIMENEAS = ()
PAREDES = ("cuerpo", "tapia")
PISOS = ()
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
