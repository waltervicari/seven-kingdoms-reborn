"""El daño y el derrumbe de la guarida de los Droog: torres de cuero de víbora plisado. Se desarman por fuelles, en cascos de cuero duro; las raíces, en leños, y los
tapones de ladrillo caen enteros.
Una guarida aparece siempre terminada: el PLAN es lo mínimo. La corre guarida_droog.py; qué es cada nombre, en arte/armado/taller.py, clase Obras. GPL-3.0-or-later.
Parte de 7k-moderno.
"""
from armado.guion import afloja, cede, saca, suelta
from armado.piezas import GUARIDAS
from guaridas_caida import arraigar, danar, es

PARTES = ("torres", "raices", "entrada", "ladrillos", "sueltos", "gajo")
JUNTAS = ("tapon", "cascote", "mata")
FRANJAS, COMO = GUARIDAS, {"gajo": {"veta": "madera"}}
SON = {"tapon": "piedra"}
PLAN = {"gajo": (.05, .60), "*": (.60, .90)}

# El cuero y las varas arden: la torre verde, la de la derecha y la entrada
FOCOS = [(-.92, -.80, 2.30, 1.0), (1.20, -.30, 2.55, .9), (-1.36, -1.52, .52, .7)]
CORRAL, LADO_SUELO = (2.05, 2.05), 5.2
APOYA = True
MENUDO = 1.6e-3
VERDE, FONDO_, DERECHA, MEDIO, BLANCA = (-.92, -.86), (-.12, .12), (1.20, -.30), (.12, -.56), (1.14, -1.20)

GUIONES = [
    # se sientan una tras otra, de izquierda a derecha
    [cede(.0, VERDE, (.6, .4), .60, (.05, .80), .18), afloja(.25, (*VERDE, 1.4), 2.6, .9), cede(.35, FONDO_, (-.2, 1), .46, (.05, .80), .18), afloja(.60, (*FONDO_, 1.8), 2.6, .8), cede(.60, MEDIO, (0, -1), .44, (.05, .6), .16),
     cede(.75, DERECHA, (-1, .5), .58, (.05, .80), .18), afloja(1.00, (*DERECHA, 1.6), 2.6, .9), cede(.95, BLANCA, (-1, -.2), .60, (.05, .6), .16), suelta(1.55, .55), suelta(2.1, .32, .6)],
    # las dos altas se vuelcan hacia el fondo y las de adelante, hacia el medio
    [cede(.0, FONDO_, (-.3, 1), .50, (.05, 1.0), .22), cede(.12, DERECHA, (-.4, 1), .62, (.05, 1.0), .22), cede(.45, VERDE, (1, .2), .66, (.05, .85), .20), cede(.55, BLANCA, (-.8, .6), .64, (.05, .6), .18), cede(.65, MEDIO, (0, 1), .46, (.05, .6), .18),
     afloja(.95, (.5, .2, 2.0), 2.8, 1.8), afloja(1.15, (-.6, -.7, 1.6), 2.8, 1.2), suelta(1.65, .55), suelta(2.2, .32, .6)],
]


def turnos(ed):
    arraigar(ed)


def ajustar(ed):
    """El daño: se le caen pedazos de cuero de arriba, y los ladrillos sueltos."""
    danar(ed, lambda p: .30 if es(p, "gajo") and p.lo.z > 1.25 else .30 if es(p, "ladrillos") and p.mat == "piedra" else 0, ("tapon", "cascote", "entrada"))
