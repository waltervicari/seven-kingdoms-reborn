"""Cómo se daña y se cae Haubudam: las carpas de ramas se deshacen, la nieve se desprende de a montones y los garrotes de gigante se tumban. El manto de nieve del suelo
queda donde está, y arden las carpas: la nieve no.

Una guarida aparece siempre terminada: no lleva obra ni andamios. Lo general está en arte/armado/ (docs/obra-y-derrumbe.md; qué es cada nombre, en
armado/taller.py, clase Obras). Lo corre guarida_giantet.py. x al este, y al norte, z arriba. GPL-3.0-or-later. Parte de 7k-moderno.
"""
from armado.guion import afloja, saca, suelta, voltea
from armado.piezas import GUARIDAS

PARTES = ("carpa", "rama", "garrote", "tocon", "pie", "nieve", "huellas", "charco")
JUNTAS = ("copo", "cuerno", "atado", "piedra")
SIN_GRIETAS = True
FRANJAS = {**GUARIDAS, "tabla": "teja"}                 # las ramas de pino caen de a manojos
SUELO = {"nieve": "tierra", "liquido": "tierra"}
COMO = {"nieve": SUELO, "huellas": SUELO, "charco": SUELO, "garrote": {"revoque": "hueso", "tabla": "cuero"}}
FONDO = {"piedra": .08}
MENUDO = (1e-3, (.46, .40))
SIN_REVES = ("pie", "rama", "carpa", "nieve", "huellas", "charco")

PLAN = {"nieve": (.05, .05), "huellas": (.06, .06), "charco": (.06, .06), "carpa": (.20, .60), "rama": (.30, .70), "garrote": (.10, .60), "tocon": (.10, .60), "pie": (.85, .90), "*": (.70, .85)}
GRANDE, CHICA, PALO_O, PALO_E = (-.14, .12), (.34, -.92), (-.98, .02), (.98, -.06)
FOCOS = [(-.10, -.20, 2.10, 1.0), (.34, -1.00, 1.32, .9), (-.45, .10, 1.20, .8)]
CORRAL, LADO_SUELO, DURA, APOYA = (2.15, 2.15), 5.2, 3.8, True
LLEVA = ("garrote",)

GUIONES = [
    # la carpa grande se abre por delante; los garrotes se tumban para afuera, uno después del otro
    [saca(.05, (-.14, -.45), (1.3, .5), (.05, .9), GRANDE, .22), afloja(.15, (-.1, -.3, 1.0), 2.4, 1.7), voltea(.55, "garrote", PALO_O, (-.25, -1), .85, .36, LLEVA), afloja(.70, (*CHICA, .8), 2.4, 1.2),
     voltea(.95, "garrote", PALO_E, (.15, 1), .85, .36, LLEVA), suelta(1.30, .40, .8), suelta(2.0, .14, .5)],
    # el garrote del este le cae encima a la carpa chica, y la grande se sienta
    [voltea(.05, "garrote", PALO_E, (-.45, -1), .80, .40, LLEVA), afloja(.60, (*CHICA, 1.0), 2.6, 1.2), saca(.80, (.40, .10), (.6, 1.1), (.05, 1.0), GRANDE, .20), afloja(.90, (.2, .1, 1.0), 2.4, 1.8),
     voltea(1.10, "garrote", PALO_O, (-.15, 1), .85, .36, LLEVA), suelta(1.50, .40, .8), suelta(2.1, .14, .5)],
]


def ajustar(ed):
    """Con el daño se desprende la nieve de los techos y se van manojos de ramas."""
    for p in ed.piezas:
        p.dano = 9.0
        k = (p.cuerpo * .6180339) % 1
        if p.junta == "copo" and p.c.z > .35 and p.parte and p.parte[0] == "carpa" and p.azar < .60:
            p.dano = .25 + .9 * p.azar
        elif p.parte and p.parte[0] == "rama" and p.c.z > .3 and k < .26:
            p.dano = .10 + 2.0 * k
    ed.dano_en_orden()
