"""Cómo se daña y se cae Rattus: los dos conos de muelas ceden, y las brasas de adentro se hunden y quedan ardiendo entre los escombros.

Una guarida aparece siempre terminada: no lleva obra ni andamios. Lo general está en arte/armado/ (docs/obra-y-derrumbe.md; qué es cada nombre, en
armado/taller.py, clase Obras). Lo corre guarida_lyw.py. x al este, y al norte, z arriba. GPL-3.0-or-later. Parte de 7k-moderno.
"""
from armado.guion import afloja, saca, suelta
from armado.piezas import GUARIDAS

PARTES = ("cono", "media_luna", "pie")
JUNTAS = ("piedra", "alma")
FRANJAS = GUARIDAS
SON = {"alma": "tierra"}                              # el horno por dentro: no se rompe, se hunde
COMO = {"media_luna": {"brasa": "tierra"}}             # y el lecho de abajo se queda en su lugar
FONDO = {"piedra": .17}
SIN_REVES = ("pie",)

PLAN = {"alma": (.05, .05), "media_luna": (.10, .30), "cono": (.10, .80), "pie": (.85, .90), "*": (.80, .85)}
FOCOS = [(-.12, -.10, 2.25, 1.0), (1.08, -.52, 1.15, .8), (-.95, -1.00, .32, .7)]      # las tres bocas, que ya son de fuego
PRENDIDOS = {"Boca": ((-.12, -.10, 2.30), False), "MediaLuna": ((-.86, -1.02, .30), False)}
CORRAL, LADO_SUELO, DURA, APOYA = (2.10, 2.10), 5.2, 3.8, True

GRANDE, CHICO = (-.12, -.10), (1.08, -.52)


def hunde(cuando, dura, hacia, baja=2.02, angulo=.10):
    return cuando, "hunde", dict(parte="alma", baja=baja, dura=dura, hacia=hacia, angulo=angulo)


GUIONES = [
    # revienta la panza del grande, por delante, y se vuelca sobre la media luna; el chico se desarma atrás
    [saca(.05, (-.35, -1.05), (1.1, .7), (.35, 1.25), GRANDE, .30), afloja(.20, (-.3, -1.0, .8), 2.2), hunde(.35, 1.5, (-.3, -1)), suelta(1.20, .45, .8), suelta(1.9, .20, .5)],
    # cede primero el chico; se abre el costado del grande, y las hiladas se le van encima
    [saca(.05, (1.25, -.95), (.8, .6), (.25, .95), CHICO, .25), afloja(.10, (1.1, -.6, .6), 1.5, 1.0), saca(.55, (.80, -.10), (.6, 1.1), (.75, 1.7), GRANDE, .26), afloja(.70, (.8, -.1, 1.2), 2.0),
     hunde(.60, 1.5, (1, -.2)), suelta(1.45, .45, .7), suelta(2.0, .20, .5)],
]


def ajustar(ed):
    """Con el daño ruedan las muelas de arriba de cada cono, de a una."""
    for p in ed.piezas:
        p.dano = 9.0
        if p.junta == "piedra" and p.parte and p.parte[0] == "cono":
            medio, alto = ((-.12, -.10), 2.36) if p.parte[1] == 0 else ((1.08, -.52), 1.26)
            h = p.c.z / alto
            if h > .78 and p.azar < .55:
                p.dano = .12 + .62 * p.azar / .55
            elif h > .60 and p.azar < .16:
                p.dano = .10 + 1.6 * p.azar
    ed.dano_en_orden()
