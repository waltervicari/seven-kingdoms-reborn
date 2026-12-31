"""Cómo se arman y se caen las casas zulúes, y lo que tienen alrededor. Son datos: lo general está en arte/armado/casas.py, y qué es cada nombre, en su clase
Casas. Lo usa viviendas.py. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import ayuda_obra
import datos
from armado.piezas import PIEDRA, TECHO

PARTES = ("varas", "paja", "faja", "nudo", "boca", "tarima", "pilar", "pirca", "poste_de_barro", "biombo", "ramas", "pie")
JUNTAS = ("vasija", "cesto", "escudo", "vaca", "lena", "yuyo", "tocon", "sorgo", "zapallo")

# Primero el canasto de varas, plantado en ronda y atado arriba; después la paja, curso por curso desde el suelo, y el nudo que la cierra; la puerta, y lo demás
PLAN = {
    "tarima": (.005, .20), "varas": (.04, .40), "faja": (.36, .56), "pilar": (.05, .45), "paja": (.42, .84), "nudo": (.84, .89), "boca": (.80, .88), "pirca": (.10, .34), "poste_de_barro": (.20, .32), "biombo": (.86, .93), "ramas": (.10, .60),
    "*": (.88, .97, {PIEDRA: (.05, .40), TECHO: (.60, .80)}),
}
SEGUNDOS = (4.6, 2.0)
TROZO = (.30, .20)
GRUESO = {"faja": .03, "pilar": .07, "pirca": .06, "*": .038}

TECHOS = ("paja", "nudo")
CHIMENEAS = ()
PAREDES = ("varas", "faja", "pilar")
PISOS = ("tarima",)
ZOCALOS = ("pirca",)
CASAS = tuple(datos.TECHOS)
ASTAS = ("mastil",)


def ajustar(n, ed):
    ayuda_obra.aros(ed)
    if n == "mastil":
        ayuda_obra.mastil(ed)
