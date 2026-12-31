"""Cómo se daña y se cae Deezboanz: el cuerpo de piedra musgosa se raja en lajones, las costillas se vuelcan y la calavera rueda entera, con los ojos prendidos hasta
que toca el suelo.

Una guarida aparece siempre terminada: no lleva obra ni andamios. Lo general está en arte/armado/ (docs/obra-y-derrumbe.md; qué es cada nombre, en
armado/taller.py, clase Obras). Lo corre guarida_skeleton.py. x al este, y al norte, z arriba. GPL-3.0-or-later. Parte de 7k-moderno.
"""
from armado.guion import afloja, saca, suelta, voltea
from armado.piezas import GUARIDAS

PARTES = ("manto", "chorreado", "arbol", "falda", "pie", "gajo")
JUNTAS = ("calavera", "costilla", "piedra", "chica", "cuerno")
GAJOS = ("gajo",)
FRANJAS = GUARIDAS
COMO = {"gajo": {"cesped": "barro"}}                    # el musgo que chorreó está en altura: se cae con la piedra
SON = {"calavera": "hueso", "costilla": "hueso"}
FONDO = {"piedra": .14}
GRUESO = {"gajo": .13, "*": .08}
REVES = (.62, .60, .50)
SIN_REVES = ("pie", "falda")
SIN_REVES_LEJOS = ("gajo",)

PLAN = {"gajo": (.05, .50), "falda": (.50, .55), "costilla": (.55, .70), "calavera": (.75, .80), "arbol": (.30, .70), "pie": (.85, .90), "*": (.55, .70)}
FOCOS = [(-1.02, -.48, 2.25, 1.0), (-1.05, -.52, 1.45, .8), (-1.12, -.62, .35, .7)]      # arde el árbol: ni el hueso ni la piedra
CORRAL, LADO_SUELO, DURA, APOYA = (2.15, 2.15), 5.2, 4.0, True
CUERPO, ARBOL = (.27, -.10), (-1.12, -.62)
_OJO = {"OjoIzquierdo": (-.35, -1.0, 2.6), "OjoDerecho": (.16, -1.2, 2.6)}
PRENDIDOS = {n: (p, True) for n, p in _OJO.items()}      # la luz de los ojos cae con la calavera

GUIONES = [
    # cede el pecho: la calavera se viene para adelante y rueda por el frente; atrás se abren las costillas y el árbol se tumba al oeste
    [saca(.05, (.05, -1.05), (1.7, .8), (.10, 1.30), CUERPO, .22), afloja(.15, (0, -1.0, 1.0), 2.4), voltea(1.05, "arbol", ARBOL, (-.35, -1), .85, con=("arbol",)), suelta(1.15, .55, .9), suelta(2.0, .25, .5)],
    # se raja por el este y se sienta: la calavera baja derecha sobre los lajones y queda de costado
    [saca(.05, (1.10, -.10), (.9, 1.7), (.15, 1.40), CUERPO, .22), afloja(.15, (1.1, -.1, .8), 1.8), saca(.60, (-.60, .20), (.8, 1.2), (.20, 1.10), CUERPO, .18), voltea(.80, "arbol", ARBOL, (.45, -1), .85, con=("arbol",)),
     suelta(1.25, .55, .9), suelta(2.0, .25, .5)],
]


def ajustar(ed):
    """Con el daño se descascara: lajones y lenguas de musgo de arriba, y las ramas finas. La calavera y las costillas aguantan hasta el final."""
    for p in ed.piezas:
        p.dano = 9.0
        q = p.parte and p.parte[0]
        if q == "gajo" and p.c.z > .5 and p.azar < .22:
            p.dano = .10 + 2.4 * p.azar
        elif q == "arbol" and p.c.z > 1.9 and p.azar < .35:
            p.dano = .12 + 1.5 * p.azar
        elif p.junta == "costilla" and p.azar < .20:
            p.dano = .16
    ed.dano_en_orden()
