"""El daño y el derrumbe de la guarida de los Wyrm: la gran serpiente. El cuello se quiebra, la cabeza cae entera y las vueltas se parten en tajadas de escamas; la de
afuera, medio enterrada, queda.
Una guarida aparece siempre terminada: el PLAN es lo mínimo. La corre guarida_wyrm.py; qué es cada nombre, en arte/armado/taller.py, clase Obras. GPL-3.0-or-later.
Parte de 7k-moderno.
"""
from armado.guion import afloja, cede, saca, suelta
from armado.piezas import GUARIDAS
from guaridas_caida import arraigar, danar, es

PARTES = ("serpiente", "viboras", "pozo", "boquita", "tallos", "cascotes", "gajo")
JUNTAS = ("la_cabeza", "cabeza", "cascote", "mata")
FRANJAS, COMO = GUARIDAS, {"boquita": {"oro": "hueco"}, "pozo": {"hueco": "tierra"}}
SON = {"la_cabeza": "cuero", "cabeza": "cuero"}
PLAN = {"gajo": (.05, .70), "*": (.70, .90)}

# Lo que arde adentro sale por la boquita, por el pozo y por donde nace el cuello
FOCOS = [(.92, -1.80, .22, 1.0), (.0, -.36, .50, .9), (.40, .20, 1.10, .8)]
CORRAL, LADO_SUELO = (2.05, 2.05), 5.2
APOYA = True
MENUDO = 1.6e-3
PRENDIDOS = {"Boquita": ((.55, .05, 1.35), False)}      # va con el cuello, que se cae siempre: la boquita, clavada en la tierra, no se mueve y no se apagaría

GUIONES = [
    # se quiebra la base del cuello y la cabeza se desploma adelante
    [saca(.0, (.62, .10), .62, (.55, 1.25), (.2, -.4), .20), afloja(.10, (.50, .20, 1.2), 2.6, 1.0), afloja(.90, (.0, -.36, .5), 2.2, 1.8), suelta(1.30, .45), suelta(1.9, .24, .7)],
    # se afloja desde la nuca: la cabeza cae para atrás del pozo y las vueltas se abren
    [saca(.0, (.20, .30), .60, (1.45, 2.05), (.5, -.3), .20), afloja(.35, (.40, .30, 1.4), 2.4, 1.2), saca(.55, (-.80, -.36), .60, (.25, .95), (0, -.36), .22), afloja(.85, (.0, -.36, .5), 2.4, 1.8), suelta(1.45, .45), suelta(2.0, .24, .7)],
]


def turnos(ed):
    arraigar(ed)


def ajustar(ed):
    """El daño: de a una saltan placas de escamas del lomo de las vueltas y se ve adentro. No sostienen nada, así que no van en orden; el cuello, que lleva la cabeza, aguanta."""
    danar(ed, lambda p: 0)
    for p in ed.piezas:
        if es(p, "gajo") and p.mat == "cuero" and .42 < p.c.z < 1.0 and p.n.z > .15 and p.azar < .40:
            p.dano = .14 + 1.2 * p.azar
