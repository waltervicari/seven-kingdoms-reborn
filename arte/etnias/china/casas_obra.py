"""Cómo se arman y se caen las casas chinas, y lo que tienen alrededor. Son datos: lo general está en arte/armado/casas.py, y qué es cada nombre, en su clase
Casas. Lo usa viviendas.py. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import ayuda_obra
import datos
from armado.piezas import ADORNO, FALDON, PARED, PIEDRA, POSTE, TECHO, VIGA

MADERA = (POSTE, VIGA, FALDON)

PARTES = ("zocalo", "escalones", "cuerpo", "baranda", "balcon", "dos_aguas", "faldon_y_hastial", "en_punta", "falda", "cumbrera", "bola", "mostrador", "armazon", "guirnalda")
JUNTAS = ("tinaja", "canasto", "leon", "gallina", "saco", "lena", "yuyo", "pendon", "rueda")

# El zócalo de piedra, los postes, el ladrillo y la cal; las puertas; el techo de teja del alero para arriba, su cumbrera; y al final los leones, las tinajas y las guirnaldas
PLAN = {
    "zocalo": (.005, .13), "escalones": (.10, .15), "cuerpo": (.24, .54, {MADERA: (.14, .46), ADORNO: (.54, .60)}), "baranda": (.80, .85), "balcon": (.50, .60),
    "falda": (.52, .74), "dos_aguas": (.56, .84), "faldon_y_hastial": (.58, .84), "en_punta": (.56, .84), "cumbrera": (.84, .89), "bola": (.88, .90),
    "mostrador": (.86, .93), "armazon": (.84, .92),
    "*": (.88, .97, {PIEDRA: (.10, .45), TECHO: (.60, .80), PARED: (.40, .60)}),
}
SEGUNDOS = (4.6, 2.0)
TROZO = (.30, .20)
GRUESO = {"zocalo": .06, "escalones": .06, "*": .038}

TECHOS = ("dos_aguas", "faldon_y_hastial", "en_punta", "falda", "cumbrera", "bola")
CHIMENEAS = ()
PAREDES = ("cuerpo",)
PISOS = ("balcon", "baranda")
ZOCALOS = ("zocalo", "escalones")
CASAS = tuple(datos.TECHOS)
ASTAS = ("mastil",)


def ajustar(n, ed):
    if n == "mastil":
        ayuda_obra.mastil(ed)
