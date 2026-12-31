"""El daño y el derrumbe de la guarida de los Karrotten: un peñasco. Se raja en lajas gruesas, y los ojos, que son bochas enteras, ruedan.
Una guarida aparece siempre terminada: el PLAN es lo mínimo. La corre guarida_karrotten.py; qué es cada nombre, en arte/armado/taller.py, clase Obras. GPL-3.0-or-later.
Parte de 7k-moderno.
"""
from armado.guion import afloja, cede, saca, suelta
from guaridas_caida import arraigar, danar

PARTES = ("penon", "ojos", "al_pie", "sueltas", "gajo")
GAJOS = ("gajo",)
JUNTAS = ("ojo", "huevo", "cascote", "mata")
PLAN = {"gajo": (.05, .60), "*": (.60, .90)}

# Es todo roca: ni humo ni fuego
FOCOS = []
REVES = (.98, .76, .58)                               # por dentro, claro: oscuro, un casco caído parecía una tabla
CORRAL, LADO_SUELO = (2.05, 2.05), 5.2
APOYA = True
GRUESO = {"gajo": .20, "*": .075}
MENUDO = 1.6e-3
EJE = (0, -.34)

GUIONES = [
    # se abre adelante y se desliza sobre sus propios ojos
    [cede(.0, EJE, (.2, -1), 1.05, (.05, .95), .20), afloja(.20, (0, -.9, 1.0), 2.4, 1.6), afloja(.70, (0, -.3, 2.4), 2.6, 1.6), suelta(1.15, .70), suelta(1.8, .30, .6)],
    # se raja del lado del este y la punta se vuelca para atrás
    [cede(.0, EJE, (.7, 1), 1.15, (.05, 1.15), .22), afloja(.60, (.2, 0, 1.6), 2.4, 1.6), suelta(1.30, .75), suelta(2.0, .30, .6)],
]


def turnos(ed):
    arraigar(ed)


def ajustar(ed):
    """El daño: de a uno se sueltan los ojos y ruedan; quedan los dos de la punta. No sostienen nada, así que no van en orden."""
    danar(ed, lambda p: 0)
    for p in ed.piezas:
        if p.junta == "ojo" and p.c.z < 2.9:
            p.dano = .16 + .46 * p.azar
