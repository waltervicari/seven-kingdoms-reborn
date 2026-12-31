"""Cómo se daña y se cae Doink: los huevos de barro se cuartean y se desploman en cascos con sus escamas; los lisos se quiebran como cáscaras, y ruedan los leños
del cerco, que es lo único que arde.

Una guarida aparece siempre terminada: no lleva obra ni andamios. Lo general está en arte/armado/ (docs/obra-y-derrumbe.md; qué es cada nombre, en
armado/taller.py, clase Obras). Lo corre guarida_gremjerm.py. x al este, y al norte, z arriba. GPL-3.0-or-later. Parte de 7k-moderno.
"""
from armado.guion import afloja, cede, suelta
from armado.piezas import GUARIDAS

PARTES = ("huevo", "escamas", "boca", "roto", "cerco", "suelo_de_barro", "gajo")
JUNTAS = ("tronco", "piedra", "cascara", "cuerno")
GAJOS = ("gajo",)
FRANJAS = GUARIDAS
SON = {"cascara": "hueso"}
FONDO = {"piedra": .07}
GRUESO = {"gajo": .055, "*": .03}
REVES = (1.02, .80, .58)                               # por dentro, barro claro: oscuro, un casco caído parecía una tabla
MENUDO = 1.6e-3                                        # las escamas van con el casco que cubren
SIN_REVES = ("escamas", "suelo_de_barro", "cerco", "boca")
SIN_REVES_LEJOS = ("gajo",)

PLAN = {"gajo": (.05, .50), "escamas": (.52, .70), "boca": (.70, .75), "roto": (.10, .50), "cerco": (.80, .84), "suelo_de_barro": (.85, .90), "*": (.70, .80)}
GRANDE, PARDO, ROTO, CHICO, SUR = (.02, .02), (.96, .36), (1.42, -.22), (-.84, .30), (-.42, -1.02)
FOCOS = [(-1.25, -1.33, .34, 1.0), (1.60, -1.25, .34, .9), (-1.88, -.35, .34, .8)]      # los leños: ni el barro ni la cáscara
CORRAL, LADO_SUELO, DURA, APOYA = (2.15, 2.15), 5.2, 3.8, True

GUIONES = [
    # el grande se quiebra al pie y se desploma para adelante, sobre los chicos; los del fondo lo siguen
    [cede(.05, GRANDE, (-.25, -1), .60, (.10, 1.0), .22), afloja(.20, (0, -.5, .8), 2.4), cede(.70, PARDO, (.2, -1), .42, (.10, .9), .20), suelta(1.30, .50, .9), suelta(2.0, .15, .5)],
    # empieza por los lisos del este y va pasando al resto
    [cede(.05, ROTO, (1, -.4), .47, (.05, .7), .20), afloja(.10, (1.3, 0, .6), 1.6), cede(.45, PARDO, (.6, -.8), .42, (.10, 1.0), .22), cede(.95, GRANDE, (.5, -1), .60, (.10, 1.1), .20), suelta(1.65, .50, .9), suelta(2.3, .15, .5)],
]


def ajustar(ed):
    """Con el daño se descascaran: cascos enteros con sus escamas, de arriba, y algún leño suelto."""
    van = {}
    for p in ed.piezas:
        if p.mat in ("barro", "hueso") and p.parte and p.parte[0] in ("gajo", "roto") and p.c.z > .55 and p.azar < .20:
            van[p.cuerpo] = .10 + 2.7 * p.azar
        elif p.junta == "tronco" and p.c.z > .25 and p.azar < .4:
            van[p.cuerpo] = .15 + p.azar
    for p in ed.piezas:
        p.dano = van.get(p.cuerpo, 9.0)
    ed.dano_en_orden()
