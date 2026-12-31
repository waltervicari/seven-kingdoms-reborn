"""El daño y el derrumbe de la guarida de los Holgh. La corre guarida_holgh.py; qué es cada nombre, en arte/armado/taller.py, clase Obras.

Una guarida aparece siempre terminada: no hay obra que mirar, y el PLAN es lo mínimo. Es una torre de sillares: cae como cayó siempre una torre, piedra por piedra,
y el árbol que le creció adentro, sin muro que lo sostenga, se parte en leños. GPL-3.0-or-later. Parte de 7k-moderno.
"""
from armado.guion import afloja, cede, girado, saca, suelta
from armado.piezas import V
from guaridas_caida import arraigar, es, nada_cuelga

aca = girado(41, (.27, -.72))                          # GIRO y CENTRO de guarida_holgh.py. La reja mira a -u; la puerta, a -v

PARTES = ("muros", "coronamiento", "reja", "ventanas", "puerta", "palos", "arbol", "otro_arbol", "piedras", "gajo")
JUNTAS = ("cascote", "mata")
COMO = {"gajo": {"veta": "madera"}, "palos": {"revoque": "madera"}, "reja": {"revoque": "madera"}, "coronamiento": {"tierra": "hueco"}}
PLAN = {"muros": (.05, .45), "coronamiento": (.45, .60), "*": (.60, .90)}

# El fuego, en lo que arde: el árbol seco de adentro, la puerta de tablas y el otro árbol
FOCOS = [(.12, -.62, 2.62, 1.0), (*aca(.34, -.72, .72), .8), (-1.08, -1.0, 1.05, .7)]
CORRAL, LADO_SUELO = (2.05, 2.05), 5.2
APOYA = True
LOSA, MENUDO = .42, (1.6e-3, (.36, .26))
SIN_REVES = ("ventanas", "piedras")
h = aca.hacia

GUIONES = [
    # cede la boca de la reja: se sienta sobre su esquina, y el coronamiento se abre
    [cede(.0, aca(0, 0), h(-1, -.3), .82, (.05, .85), .20), afloja(.25, aca(-.4, -.2, 1.0), 2.4, 1.5), afloja(.80, aca(0, 0, 2.2), 2.6, 1.4), suelta(1.25, .60), suelta(1.9, .36, .6)],
    # le falta el pie de atrás: se vuelca entera para el norte, sobre el claro
    [cede(.0, aca(0, 0), (0, 1), 1.20, (.05, 1.05), .24), afloja(1.25, (.27, -.10, 1.6), 2.8, 1.8), suelta(1.75, .60), suelta(2.3, .36, .6)],
]


def turnos(ed):
    for p in ed.piezas:                                # la argamasa que cierra por atrás las ménsulas es un solo paño de lado a lado, y no se ve: no cae entero
        if es(p, "coronamiento") and p.mat == "piedra" and p.largo > 1 and p.fino < .02:
            p.mat = "hueco"
    arraigar(ed)


def ajustar(ed):
    """Lo que se pierde con el daño: almenas y piedras de arriba, ramas y tablas de la puerta."""
    ed.enteras()
    for p in ed.piezas:
        n = p.parte and p.parte[0]
        if p.junta or n in ("ventanas", "reja", "palos", "piedras"):
            p.dano = 9.0
        elif n == "coronamiento" and p.lo.z > 2.55 and p.mat == "piedra" and p.azar < .40:
            p.dano = .14 + 1.1 * p.azar
        elif n == "gajo" and p.lo.z > 3.0 and p.azar < .35:
            p.dano = .20 + .9 * p.azar
        if p.hi.z - p.lo.z > .8:
            p.hacia = V((-p.c.x, -p.c.y, 0)).normalized()
    nada_cuelga(ed)
