"""Cómo se arman y se caen las casas mogolas, y lo que tienen alrededor. Son datos: lo general está en arte/armado/casas.py, y qué es cada nombre, en su clase
Casas. Lo usa viviendas.py. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import datos
from armado.piezas import ADORNO, FALDON, POSTE, VIGA, V

MADERA = (POSTE, VIGA, FALDON)

PARTES = ("losa", "escalones", "muros", "pie_rojo", "pano", "cumbrera", "dos_aguas", "cuatro_aguas", "faldon", "alero_piedra", "pretil", "templete", "balcon")
JUNTAS = ("arco", "columna", "remate", "cupula", "sombrerito", "toldo", "alfombra", "cantaro", "catre", "colgadura", "saco", "yuyo")

# El piso de arenisca, las paredes, las columnas y los arcos, las tejas del alero para arriba, los balcones y las cúpulas, y al final los cántaros y las alfombras
PLAN = {
    "losa": (.005, .10), "escalones": (.10, .16), "muros": (.08, .52, {MADERA: (.44, .54), ADORNO: (.52, .60)}), "pie_rojo": (.52, .58), "columna": (.36, .46), "arco": (.48, .58),
    "alero_piedra": (.56, .66), "dos_aguas": (.54, .64), "cuatro_aguas": (.54, .64), "faldon": (.54, .64), "pano": (.58, .84), "cumbrera": (.83, .89), "remate": (.88, .91), "pretil": (.70, .82),
    "balcon": (.66, .82), "templete": (.76, .88), "cupula": (.84, .89), "sombrerito": (.80, .86), "*": (.88, .97),
}
SEGUNDOS = (4.6, 2.0)
TROZO = (.30, .20)
GRUESO = {"losa": .06, "muros": .05, "*": .038}

TECHOS = ("pano", "cumbrera", "dos_aguas", "cuatro_aguas", "faldon", "templete")
CHIMENEAS = ()
PAREDES = ("muros", "pie_rojo", "pretil", "alero_piedra")
PISOS = ("balcon",)
ZOCALOS = ("losa", "escalones")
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
