"""El daño y el derrumbe de la guarida de los Sauroid: tres hongos gigantes. Los sombreros se parten en tajadas, los troncos en duelas, y los colmillos y las garras,
por sus nudos.
Una guarida aparece siempre terminada: el PLAN es lo mínimo. La corre guarida_sauroid.py; qué es cada nombre, en arte/armado/taller.py, clase Obras. GPL-3.0-or-later.
Parte de 7k-moderno.
"""
from armado.guion import afloja, cede, saca, suelta
from armado.piezas import GUARIDAS
from guaridas_caida import arraigar, danar, es

PARTES = ("tronco", "copa", "colmillos", "garras", "alrededor", "gajo")
JUNTAS = ("cascote", "mata")
FRANJAS = GUARIDAS
COMO = {"gajo": {"veta": "madera"}, "garras": {"veta": "hueso"}}
PLAN = {"gajo": (.05, .70), "*": (.70, .90)}

# Arden los hongos: el de atrás, el del este y la hojarasca de adelante
FOCOS = [(-.52, -.10, 1.85, 1.0), (.86, -.28, 1.90, .9), (.14, -1.50, .30, .6)]
REVES = (.80, .73, .64)                               # por dentro, claro: oscuro, un casco caído parecía una tabla
CORRAL, LADO_SUELO = (2.05, 2.05), 5.2
APOYA = True
MENUDO = 1.6e-3
OESTE, ESTE, CHICO = (-.52, -.10), (.86, -.28), (.14, -1.08)

GUIONES = [
    # se quiebran los tres pies, uno tras otro, y los sombreros se abren al pegar
    [cede(.0, OESTE, (-1, -.4), .60, (.30, 1.15), .20), afloja(.35, (*OESTE, 1.7), 2.6, .9), cede(.30, ESTE, (.8, -.6), .60, (.30, 1.20), .20), afloja(.70, (*ESTE, 1.8), 2.6, .9), cede(.60, CHICO, (0, -1), .50, (.25, .95), .18), afloja(1.0, (*CHICO, 1.5), 2.6, .8),
     suelta(1.45, .50), suelta(2.0, .30, .6)],
    # los dos grandes se vuelcan para el fondo; el chico se sienta
    [cede(.0, ESTE, (-.2, 1), .66, (.25, 1.20), .22), cede(.20, OESTE, (.2, 1), .66, (.25, 1.15), .22), afloja(.10, (*CHICO, 1.2), 2.4, .8), afloja(1.0, (.1, .3, 1.5), 2.8, 1.5), suelta(1.55, .50), suelta(2.1, .30, .6)],
]


def turnos(ed):
    arraigar(ed)


def ajustar(ed):
    """El daño: a los sombreros se les caen tajadas del borde."""
    danar(ed, lambda p: .26 if es(p, "gajo") and p.lo.z > 1.05 else 0)
