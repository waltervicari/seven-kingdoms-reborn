"""Cómo se daña y se cae Rokken: ruedan peñascos, se cierra la cueva y los cerros se desmoronan sobre el patio. Es todo roca: no arde.

Una guarida aparece siempre terminada: no lleva obra ni andamios. Lo general está en arte/armado/ (docs/obra-y-derrumbe.md; qué es cada nombre, en
armado/taller.py, clase Obras). Lo corre guarida_rockman.py. x al este, y al norte, z arriba. GPL-3.0-or-later. Parte de 7k-moderno.
"""
from armado.guion import afloja, saca, suelta
from armado.piezas import GUARIDAS

PARTES = ("cerros", "cueva", "parapeto", "pie")
JUNTAS = ("piedra", "fondo")
FRANJAS = GUARIDAS
SON = {"fondo": "tierra"}                              # la loma de abajo se hunde, y los peñascos se le vienen encima
FONDO = {"piedra": .16}
SIN_REVES = ("pie",)

PLAN = {"fondo": (.05, .05), "cerros": (.10, .70), "cueva": (.40, .75), "parapeto": (.60, .80), "pie": (.85, .90), "*": (.80, .85)}
FOCOS = []
CORRAL, LADO_SUELO, DURA, APOYA = (2.12, 2.12), 5.2, 4.0, True
CUEVA, OESTE = (.62, .22), (-.95, .65)


def hunde(cuando, dura, hacia, baja=2.80, angulo=.10):
    return cuando, "hunde", dict(parte="fondo", baja=baja, dura=dura, hacia=hacia, angulo=angulo)


GUIONES = [
    # se cierra la cueva y el cerro del este se derrama sobre el patio; el otro lo sigue
    [saca(.05, (.62, -.45), (1.1, .7), (1.1, 2.0), CUEVA, .24), afloja(.15, (.62, -.4, 1.8), 2.2), hunde(.35, 1.7, (.1, -1)), suelta(1.35, .60, .9), suelta(2.1, .25, .5)],
    # se raja el cerro del oeste y se abre para afuera; la cueva aguanta un momento y se hunde
    [saca(.05, (-1.25, .10), (.9, .8), (.3, 1.6), OESTE, .24), afloja(.15, (-1.2, .3, 1.2), 1.6), hunde(.60, 1.7, (-1, -.2)), suelta(1.60, .60, .8), suelta(2.3, .25, .5)],
]


def ajustar(ed):
    """Con el daño ruedan los peñascos de arriba, de a uno; después, los que ésos tapaban."""
    van = {}
    for p in ed.piezas:
        p.dano = 9.0
    for vuelta in range(2):
        for p in ed.piezas:
            arriba = [k for k in ed.toca[p.id] if ed.piezas[k].junta == "piedra" and ed.piezas[k].c.z > p.c.z + .05]
            if p.junta == "piedra" and p.c.z > .7 and p.id not in van and p.azar < .75 and all(k in van and van[k] > .15 for k in arriba):
                van[p.id] = (.30 + .42 * p.azar if not vuelta else min([.45] + [van[k] for k in arriba]) - .05 - .10 * p.azar)
    for k, dano in van.items():
        ed.piezas[k].dano = dano
    ed.dano_en_orden()
