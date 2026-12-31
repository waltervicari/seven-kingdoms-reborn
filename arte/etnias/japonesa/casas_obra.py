"""Cómo se arman y se caen las casas japonesas, y lo que tienen alrededor. Son datos: lo general está en arte/armado/casas.py, y qué es cada nombre, en su clase
Casas. Lo usa viviendas.py. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import ayuda_obra
import datos
from armado.piezas import ADORNO, FALDON, PARED, PIEDRA, POSTE, TECHO, VIGA

MADERA = (POSTE, VIGA, FALDON)

PARTES = ("plataforma", "pie_de_cantera", "escalones", "piedra_de_descalzarse", "cuerpo", "placa", "baranda", "irimoya", "dos_aguas", "cuatro_aguas", "techo_paja", "falda", "remate", "palos_cruzados", "cortina")
JUNTAS = ("barril", "fardos", "lena", "yuyo", "nobori", "aro", "mata_de_arroz", "cerco")

# La plataforma sobre sus pilotes o el pie de piedra; los postes y los paños blancos entre ellos; el techo del alero para arriba y su cumbrera; la baranda y lo de todos los días.
# Las paredes del granero son troncos sueltos con una placa atrás: los troncos caen de a uno
PLAN = {
    "pie_de_cantera": (.005, .22), "plataforma": (.02, .22), "escalones": (.18, .26), "piedra_de_descalzarse": (.18, .22), "cuerpo": (.30, .56, {MADERA: (.22, .48), ADORNO: (.56, .62)}), "placa": (.30, .56),
    "falda": (.54, .74), "irimoya": (.58, .84), "dos_aguas": (.58, .84), "cuatro_aguas": (.58, .84), "techo_paja": (.62, .84), "remate": (.82, .89), "palos_cruzados": (.86, .90), "baranda": (.84, .90),
    "*": (.88, .97, {PIEDRA: (.05, .40), TECHO: (.60, .80), PARED: (.40, .60), MADERA: (.30, .56)}),
}
SEGUNDOS = (4.6, 2.0)
TROZO = (.30, .20)
GRUESO = {"pie_de_cantera": .07, "escalones": .05, "*": .038}

TECHOS = ("irimoya", "dos_aguas", "cuatro_aguas", "techo_paja", "falda", "remate", "palos_cruzados")
CHIMENEAS = ()
PAREDES = ("cuerpo", "placa")
PISOS = ("baranda",)
ZOCALOS = ("plataforma", "pie_de_cantera", "escalones", "piedra_de_descalzarse")
CASAS = tuple(datos.TECHOS)
ASTAS = ("mastil",)


def ajustar(n, ed):
    if n == "mastil":
        ayuda_obra.mastil(ed)
