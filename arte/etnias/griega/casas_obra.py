"""Cómo se arman y se caen las casas griegas, y lo que tienen alrededor. Son datos: lo general está en arte/armado/casas.py, y qué es cada nombre, en su clase
Casas. Lo usa viviendas.py. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import datos
from armado.piezas import ADORNO, FALDON, POSTE, VIGA, V

MADERA = (POSTE, VIGA, FALDON)

PARTES = ("base", "muros", "patio", "alas", "piramide", "tejadillo", "aguada", "cobijera", "fronton", "metopas", "parral", "al_pie")
JUNTAS = ("columna", "acrotera", "anfora", "tinaja", "banco", "arbolito", "racimo", "yuyo", "saco", "escalera_mano", "colgadura", "lona_ancha")

# El zócalo de piedra, las paredes encaladas, las columnas, las tejas del alero para arriba con sus cumbreras, y al final las ánforas y el banco
PLAN = {
    "base": (.005, .14), "muros": (.08, .50, {MADERA: (.42, .54), ADORNO: (.50, .60)}), "patio": (.10, .40), "columna": (.38, .50), "metopas": (.50, .56), "fronton": (.50, .64),
    "aguada": (.58, .84), "cobijera": (.82, .89), "alas": (.54, .66), "piramide": (.56, .70), "tejadillo": (.56, .70), "acrotera": (.88, .91), "parral": (.86, .93), "arbolito": (.90, .95), "*": (.88, .97),
}
SEGUNDOS = (4.6, 2.0)
TROZO = (.30, .20)
GRUESO = {"base": .06, "muros": .05, "*": .038}
COMO = {"acrotera": {"manto": "piedra"}, "metopas": {"manto": "piedra"}, "fronton": {"manto": "piedra"}}      # van pintadas en la piedra

TECHOS = ("aguada", "cobijera", "alas", "piramide", "tejadillo", "fronton", "metopas")
CHIMENEAS = ()
PAREDES = ("muros", "patio")
PISOS = ()
ZOCALOS = ("base",)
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
