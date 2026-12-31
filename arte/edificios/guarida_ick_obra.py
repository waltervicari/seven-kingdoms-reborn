"""El daño y el derrumbe de la guarida de los Ick: las cabezas de piedra se parten en lajas, los sombreros de fieltro caen enteros con sus plumas, y las vasijas se hacen
tiestos.
Una guarida aparece siempre terminada: el PLAN es lo mínimo. La corre guarida_ick.py; qué es cada nombre, en arte/armado/taller.py, clase Obras. GPL-3.0-or-later.
Parte de 7k-moderno.
"""
from armado.guion import afloja, cede, saca, suelta
from guaridas_caida import arraigar, danar, es

PARTES = ("cabeza", "puerta", "vasija", "gajo")
GAJOS = ("gajo",)
JUNTAS = ("ventana", "sombrero", "pluma", "cascote", "mata")
SON = {"ventana": "piedra", "sombrero": "cuero", "pluma": "cuero"}
PLAN = {"gajo": (.05, .60), "*": (.60, .90)}

# Arden los sombreros y lo de adentro, por la puerta
FOCOS = [(.20, -.60, 2.50, 1.0), (-1.02, -1.32, 1.60, .8), (.14, -1.18, .45, .7)]
CORRAL, LADO_SUELO = (2.05, 2.05), 5.2
APOYA = True
GRUESO = {"gajo": .075, "*": .05}
MENUDO = 1.2e-3
PRENDIDOS = {"Ventanas": ((.30, -1.62, 1.15), False), "Ventanita": ((-.92, -1.98, .72), False)}
GRANDE, CHICA = (.24, -.62), (-1.02, -1.34)

GUIONES = [
    # a la grande le cede la boca y se sienta adelante; el sombrero la tapa. La chica se vuelca sobre ella
    [cede(.0, GRANDE, (0, -1), .62, (.05, .90), .20), afloja(.25, (*GRANDE, 1.2), 2.6, 1.2), cede(.50, CHICA, (1, .3), .42, (.05, .60), .18), afloja(.75, (*CHICA, .7), 2.4, .8), suelta(1.25, .50), suelta(1.8, .28, .6)],
    # la grande se vuelca para el fondo y pierde el sombrero; la chica se hunde sola
    [cede(.0, GRANDE, (.2, 1), .66, (.05, 1.05), .22), afloja(.85, (.24, -.3, 1.4), 2.6, 1.2), cede(.60, CHICA, (-.2, 1), .42, (.05, .60), .18), afloja(.90, (*CHICA, .7), 2.4, .8), suelta(1.45, .50), suelta(2.0, .28, .6)],
]


def turnos(ed):
    arraigar(ed)


def ajustar(ed):
    """El daño: se descascaran las cabezas, se parte alguna vasija y vuela una pluma."""
    danar(ed, lambda p: .5 if p.junta == "pluma" else .12 if es(p, "gajo") and p.c.z > .35 else 0, ("sombrero", "ventana", "cascote", "puerta"))
