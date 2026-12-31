"""Cómo se daña y se cae Pfith: la punta de acero se tumba entera con su mango, los cueros se sueltan de los techos y las chozas de piedra negra se abren.

Una guarida aparece siempre terminada: no lleva obra ni andamios. Lo general está en arte/armado/ (docs/obra-y-derrumbe.md; qué es cada nombre, en
armado/taller.py, clase Obras). Lo corre guarida_gith.py. x al este, y al norte, z arriba. GPL-3.0-or-later. Parte de 7k-moderno.
"""
from armado.guion import afloja, saca, suelta, voltea
from armado.piezas import GUARIDAS

PARTES = ("choza", "techo", "costura", "fauces", "lanza", "calce", "panal", "pie_", "gajo", "orilla")
JUNTAS = ("piedra", "entero", "cuerno", "atado", "cinta")
GAJOS = ("gajo",)
FRANJAS = GUARIDAS
COMO = {"costura": {"cuerda": "hueco"}}                 # la costura salta: se va cuando el cuero se mueve
FONDO = {"piedra": .10}
GRUESO = {"gajo": .045, "*": .05}
REVES = (.95, .70, .32)
MENUDO = 1.2e-3
SIN_REVES = ("pie_", "orilla", "techo")
SIN_REVES_LEJOS = ("gajo", "panal")

PLAN = {"choza": (.05, .40), "fauces": (.40, .45), "techo": (.60, .70), "gajo": (.45, .60), "orilla": (.50, .60), "costura": (.61, .62), "calce": (.05, .10), "lanza": (.10, .50), "panal": (.72, .76), "pie_": (.85, .90), "*": (.70, .80)}
LANZA = (.06, -.22)
FOCOS = [(-1.0, -.78, 1.12, 1.0), (.92, -.95, 1.10, .9), (1.16, .24, 1.12, .8)]      # las cumbreras, que son de madera
CORRAL, LADO_SUELO, DURA, APOYA = (2.15, 2.15), 5.2, 3.8, True
LLEVA = ("lanza",)

GUIONES = [
    # la punta de acero se tumba sobre la choza del sudoeste; las otras se van abriendo
    [voltea(.05, "lanza", LANZA, (-1, -.75), .95, .42, LLEVA), afloja(.85, (-1.0, -.74, 1.0), 2.4, 1.2), saca(.90, (.92, -1.25), (1.0, .6), (.0, .5), (.92, -.8), .20), afloja(.95, (.92, -.92, .6), 2.2, 1.2),
     afloja(1.10, (0, .5, 1.0), 2.0), suelta(1.55, .40, .8), suelta(2.1, .14, .5)],
    # ceden las chozas del este, y la punta cae para ese lado
    [saca(.05, (1.25, -.95), (.8, .9), (.0, .55), (.8, -.8), .22), afloja(.10, (1.1, -.9, .5), 2.0, 1.2), afloja(.45, (1.16, .26, .6), 2.0, 1.2), voltea(.55, "lanza", LANZA, (1, .80), .95, .42, LLEVA),
     afloja(1.10, (-.9, 0, .8), 2.2), suelta(1.60, .40, .8), suelta(2.1, .14, .5)],
]


def ajustar(ed):
    """Con el daño se vuelan paños de cuero, primero los de encima, y se caen dientes y piedras de las paredes."""
    for p in ed.piezas:
        p.dano = 9.0
        q = p.parte and p.parte[0]
        if q == "gajo" and p.mat == "cuero" and (p.cuerpo * .6180339) % 1 < .32:
            p.dano = .12 + 1.6 * ((p.cuerpo * .6180339) % 1)
        elif q == "fauces" and p.azar < .3:
            p.dano = .2 + p.azar
    ed.dano_en_orden()
