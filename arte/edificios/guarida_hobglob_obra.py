"""Cómo se daña y se cae Broosken: los hongos de paja pierden manojos, se les quiebra el tronco y el sombrero se abre al caer. La paja arde.

Una guarida aparece siempre terminada: no lleva obra ni andamios. Lo general está en arte/armado/ (docs/obra-y-derrumbe.md; qué es cada nombre, en
armado/taller.py, clase Obras). Lo corre guarida_hobglob.py. x al este, y al norte, z arriba. GPL-3.0-or-later. Parte de 7k-moderno.
"""
from armado.guion import afloja, cede, suelta
from armado.piezas import GUARIDAS

PARTES = ("sombrero", "cuerpo", "entrada", "pie", "gajo")
JUNTAS = ("piedra", "bulbo", "atado")
SIN_GRIETAS = True
FRANJAS = {**GUARIDAS, "tabla": "teja"}                 # hojas secas: se sueltan de a manojos, como la paja de un techo
FONDO = {"piedra": .09}
GRUESO = {"*": .03}
MENUDO = (4e-4, (.34, .60))
TROZO = (.20, .125, (9, 9))                             # cada hoja, entera
COMO = {"gajo": {"tabla": "hueco"}}                     # lo oscuro de abajo de las hojas: se va con ellas
SIN_REVES = ("pie", "sombrero", "cuerpo")               # cada hoja ya se ve de los dos lados

PLAN = {"gajo": (.05, .30), "cuerpo": (.10, .40), "entrada": (.40, .45), "sombrero": (.45, .80), "pie": (.85, .90), "*": (.80, .85)}
ALTO, OESTE, ESTE = (-.34, .42), (-1.10, -.92), (.92, -.66)
FOCOS = [(.92, -.66, 2.10, 1.0), (-.34, .20, 2.92, .9), (-1.10, -.92, 1.95, .8)]
CORRAL, LADO_SUELO, DURA, APOYA = (2.15, 2.15), 5.2, 3.8, True

GUIONES = [
    # se quiebra el alto y cae entre los otros dos, que se abren
    [cede(.05, ALTO, (.2, -1), .62, (.05, 1.5), .25), afloja(.20, (*ALTO, 1.2), 2.4, 1.9), afloja(.75, (*ESTE, 1.4), 2.4, 1.3), afloja(1.0, (*OESTE, 1.2), 2.4, 1.2), suelta(1.25, .45, .8), suelta(2.0, .15, .5)],
    # primero el del oeste, después el del este, y al final el alto se quiebra y se les viene encima
    [cede(.05, OESTE, (-.5, -1), .47, (.05, .9), .22), afloja(.15, (*OESTE, .8), 2.4, 1.2), cede(.55, ESTE, (.3, -1), .58, (.05, .9), .22), afloja(.65, (*ESTE, .9), 2.4, 1.3), cede(1.00, ALTO, (-.3, -1), .62, (.05, 1.5), .25),
     afloja(1.10, (*ALTO, 1.4), 2.6, 1.9), suelta(1.65, .30, .7), suelta(2.3, .10, .4)],
]


def ajustar(ed):
    """Con el daño se le caen manojos del fleco y de la copa."""
    for p in ed.piezas:
        p.dano = 9.0
        if p.parte and p.parte[0] == "sombrero" and not p.junta:
            k = (p.cuerpo * .6180339) % 1                # el manojo entero a la vez
            if k < .30:
                p.dano = .10 + 1.9 * k
    ed.dano_en_orden()
