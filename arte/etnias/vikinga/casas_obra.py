"""Cómo se arman y se caen las casas vikingas, y lo que tienen alrededor. Son datos: lo general está en arte/armado/casas.py, y qué es cada nombre, en su clase
Casas. Lo usa viviendas.py. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import ayuda_obra
import datos
from armado.piezas import ADORNO, FALDON, PARED, PIEDRA, POSTE, TECHO, VIGA

MADERA = (POSTE, VIGA, FALDON)

PARTES = ("muros", "paredes_de_turba", "pared_de_duelas", "hastial_tablas", "techo_casco", "techo_lomo", "techo_duro", "casco", "cruza", "soga_del_bote", "por_la_cumbrera", "baja_punta", "cruces", "tijeras", "salida_de_humo", "tragaluz",
          "escudos_en_el_alero", "remos", "pirca", "pie")
JUNTAS = ("puerta", "rodela", "craneo", "barril", "cajon", "saco", "lena", "tocon", "yuyo", "repollo")

# Las paredes de piedra, de turba o de tablones; el techo del alero para arriba; las sogas con sus piedras y los palos cruzados que lo sujetan; los escudos y lo demás
PLAN = {
    "muros": (.005, .34, {ADORNO: (.60, .70)}), "paredes_de_turba": (.005, .30), "pared_de_duelas": (.26, .50, {MADERA: (.20, .42), ADORNO: (.60, .70)}), "hastial_tablas": (.42, .54),
    "techo_casco": (.40, .74), "techo_lomo": (.40, .74), "casco": (.46, .72), "techo_duro": (.54, .78),
    "cruza": (.76, .86), "soga_del_bote": (.76, .86), "por_la_cumbrera": (.80, .86), "baja_punta": (.80, .87), "cruces": (.80, .87), "tijeras": (.74, .84), "salida_de_humo": (.80, .86), "tragaluz": (.78, .84),
    "escudos_en_el_alero": (.88, .94), "pirca": (.10, .28),
    "*": (.88, .97, {PIEDRA: (.05, .30), TECHO: (.60, .80), PARED: (.40, .60), MADERA: (.40, .62)}),
}
SEGUNDOS = (4.6, 2.0)
TROZO = (.30, .20)
GRUESO = {"muros": .085, "paredes_de_turba": .10, "pirca": .06, "*": .038}

TECHOS = ("techo_casco", "techo_lomo", "techo_duro", "casco", "cruza", "por_la_cumbrera", "salida_de_humo", "tragaluz")
CHIMENEAS = ()
PAREDES = ("muros", "paredes_de_turba", "pared_de_duelas", "hastial_tablas")
PISOS = ()
ZOCALOS = ("pirca",)
CASAS = tuple(datos.TECHOS)
ASTAS = ("mastil",)


def ajustar(n, ed):
    if n == "mastil":
        ayuda_obra.mastil(ed)
