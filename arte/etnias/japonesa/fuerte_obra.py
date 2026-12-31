"""La obra y el derrumbe del fuerte japonés: qué se arma primero, qué hay alrededor y qué cede cuando cae.

Lo general está en arte/armado/ (docs/obra-y-derrumbe.md; qué es cada nombre, en armado/taller.py, clase Obras) y lo de todos los fuertes, en ../ayuda_obra.py.
Lo corre fuerte.py. u al este, v al norte, z arriba, en casilleros desde el centro, con el fuerte derecho.
Primero el pie de piedra calzada en seco, el de la torre y los macizos de la puerta; después los muros blancos y la torre, piso por piso, cada uno con su techo;
la torrecita y el cuerpo de la puerta; al final el puesto del general, las armas, el tate, las telas y la bandera. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import ayuda_obra as A
from armado.piezas import TECHO, V

P = A.Plano(14, ("recinto", "patio"))
aca = P.aca

PARTES = ("recinto", "muro", "tejadillo", "patio", "macizos", "hojas", "umbral", "pie_de_torre", "cuerpo_blanco", "falda", "irimoya", "dos_aguas", "techo_viejo", "mirador", "escalera", "cordon",
          "puesto_del_general", "mastil", "pino", "armas", "paños_muro", "aros", "afuera")
JUNTAS = ("naginata", "jumonji", "yari", "tachi", "kanabo", "tate", "shachihoko", "nobori", "brasero", "barril", "flecha", "oni")

# cuerpo_blanco: 0 la puerta, 1 a 3 la torre, 4 la torrecita. falda: 0 a 2 la torre, 3 la torrecita. irimoya: 0 y 1. dos_aguas: 0 la puerta, 1 y 2 los hastiales
PLAN = {
    "recinto": (.030, .240), "pie_de_torre": (.050, .330), "macizos": (.070, .330), "patio": (.200, .260), "muro": (.260, .400), "tejadillo": (.390, .470),
    ("cuerpo_blanco", 1): (.330, .420), ("falda", 0): (.420, .480), ("cuerpo_blanco", 2): (.450, .520), ("falda", 1): (.520, .570), ("cuerpo_blanco", 3): (.550, .600), ("falda", 2): (.600, .640), ("irimoya", 0): (.630, .680),
    ("dos_aguas", 1): (.500, .560), ("dos_aguas", 2): (.580, .620), "techo_viejo": (.630, .660), "mirador": (.620, .670),
    ("cuerpo_blanco", 0): (.410, .480), ("dos_aguas", 0): (.480, .560), ("cuerpo_blanco", 4): (.360, .430), ("falda", 3): (.430, .480), ("irimoya", 1): (.480, .530),
    "cuerpo_blanco": (.40, .60), "falda": (.43, .64), "irimoya": (.48, .68), "dos_aguas": (.48, .62),
    "hojas": (.560, .600), "umbral": (.580, .610), "escalera": (.560, .620), "puesto_del_general": (.630, .690), "pino": (.660, .690), "shachihoko": (.690, .700),
    "armas": (.700, .880), "paños_muro": (.885, .905), "cordon": (.870, .890), "aros": (.880, .900), "tate": (.880, .884), "brasero": (.850, .870), "nobori": (.900, .940), "mastil": (.900, .930), "*": (.890, .945),
}

# De dónde sale el humo cuando está dañado: el techo de la puerta y dos de la torre
FOCOS = [(.726, -.968, 1.20, 1.0), (.331, .284, 1.76, 1.0), (.445, .570, 2.37, .8)]
CORRAL = (1.75, 1.85)
armas = A.Armas(P, ("naginata", "jumonji", "yari", "tachi", "kanabo"), [(-1.31, v) for v in (-.63, -.40, -.14, .12, .40, .68, .97)])
T = (.55, .565)      # la torre: su pie llega a z .80; el cuerpo de abajo, medio lado .52
PUERTA = [P.afloja(.45, .30, -.98, .85, 2.4, .8), P.afloja(.65, -.80, .79, .7, 2.4, .7), P.saca(.80, (-.35, .0), (-1.30, -.78), (.30, .72), (-.6, -1.5), .16), P.saca(.90, (.58, .95), (-1.30, -.78), (.30, .72), (1.2, -1.5), .16)]
MUROS = [P.saca(.75, (-1.2, -.85), (-.9, .9), (.36, .80), (-2.5, 0), .16), P.saca(.95, (-1.0, .0), (.85, 1.2), (.36, .80), (-.5, 2.5), .16), P.saca(1.05, (.85, 1.2), (-1.0, -.2), (.36, .80), (2.5, -.6), .16)]
PIE = P.saca(1.00, (-.30, 1.40), (-.30, 1.40), (.44, .82), T, .10)


def sueltos(mastil, tate):
    return [P.voltea(mastil, "mastil", (-.23, .66), (.35, -1), .8, .45), P.voltea(tate, "tate", (.95, -1.42), (-1, .30), .7, .40)]


GUIONES = [
    # la torre se viene abajo sobre el patio
    [P.saca(.04, (-.05, .75), (-.05, .75), (.70, 1.22), (1.15, 1.20), .26), P.empuja(.10, 1.3, 1.3, 1.9), P.afloja(.60, *T, 1.7, 2.6, 1.5), *armas.voltear((0, 6, 2, 4, 1, 5, 3)), *sueltos(.10, .55), *PUERTA, *MUROS, PIE, *P.final(.86)],
    # se va sobre la puerta
    [P.saca(.04, (-.05, 1.15), (-.05, .55), (.70, 1.22), (T[0], 1.20), .24), P.empuja(.08, .75, 1.6, 1.9, 22, 1.4), P.afloja(.70, .55, .2, 1.6, 2.8, 1.6), *armas.voltear((6, 3, 5, 1, 4, 0, 2)), *sueltos(.12, .30), *PUERTA, *MUROS, PIE, *P.final(.86)],
    # se sienta sobre su propio pie
    [P.saca(.05, (-.05, 1.15), (-.05, 1.15), (.80, 1.22), T, .13), P.afloja(.14, *T, 1.0, 2.8, 2.0, .04), *armas.voltear((3, 1, 5, 0, 4, 2, 6)), *sueltos(.15, .60), *PUERTA, *MUROS, PIE, *P.final(.86)],
]
BAJA = (.30, [P.saca(.08, (-.35, .1), (-1.32, -.76), (.10, .70), (-.1, -.8), .24), P.saca(.25, (.52, .95), (-1.32, -.76), (.10, .70), (.75, -.8), .24), P.saca(.40, (-.30, 1.40), (-.30, .1), (.10, .82), (.55, .6), .24),
              P.saca(.55, (.80, 1.40), (.1, 1.4), (.10, .82), (.55, .6), .22), P.saca(.70, (-1.32, -.95), (-.6, .6), (.05, .40), (0, 0), .20), (.30, "suelta", dict(altura=.12, en=1.1))])


def turnos(ed):
    A.ordenar(ed, PLAN, (("pie_de_torre", "cuerpo_blanco", "falda", "irimoya", "dos_aguas", "mirador", "techo_viejo", "macizos"), ("recinto", "muro", "tejadillo"), "escalera", "puesto_del_general"))
    armas.turnos(ed, .700, .880)
    ed.apoyar()
    A.atrasadas(ed, PLAN)


def ajustar(ed):
    """De dónde viene cada cosa, y qué hace el daño."""
    ed.enteras(piso=lambda p: .30 if p.lo.z > .30 else 0.0)
    armas.ajustar(ed)
    A.firme(ed, "recinto", "macizos", "pie_de_torre", "patio", "mastil", "escalera")
    A.se_cae(ed, lambda p: A.es(p, "tejadillo"), .25)
    A.se_cae(ed, lambda p: A.es(p, "falda", "dos_aguas", "irimoya", "techo_viejo") and p.rango == TECHO, .20)
    for p in ed.piezas:
        if p.junta == "tate":
            A.espera(p, .800, aca(-.62, -.04))
        if A.es(p, "mastil") and p.largo > 2:
            p.hacia = aca(.35, -1)
    ed.dano_en_orden()


def alrededor(u):
    """Lo que hay en el terreno mientras se construye. Las banderas de las esquinas las pone el juego."""
    u.traza(2.94, banderas=False, turno=(0, .014), hasta=.110, grueso=2.2)
    u.tierra(P.tierra((-.75, -1.55, .13), (1.52, -.60, .14), (1.55, .70, .13), (.40, 1.55, .13), (-.70, 1.52, .14)), turno=(.014, .035), hasta=(.10, .20))
    u.pila_piedra(*aca(-.90, -1.60).xy, P.g, (.06, .30), filas=(4, 1, 2), reg="roca")
    u.pila_piedra(*aca(1.05, -1.60).xy, P.g + .3, (.08, .32), filas=(3, 2, 2), reg="roca")
    u.pila_madera(*aca(1.58, .30).xy, P.g + math.pi / 2, (.34, .60), filas=(4, 3), turno=.050)
    u.caballetes(*aca(-.55, -.45).xy, P.g, turno=.290, sale=.620)
    c = aca(0, 0)
    u.andamio((c.x, c.y, 2.34, 2.34), .66, [("recinto", 0)], "SE", nivel=.30, paso=.60, sep=.22, giro=P.g, sale=.480, salvo=lambda p: p.turno > .47)
    c = aca(*T)
    u.andamio((c.x, c.y, 1.04, 1.02), 1.50, [("cuerpo_blanco", 1)], "SO", nivel=.40, paso=.52, sep=.30, piso=.30, giro=P.g, sale=.430, salvo=lambda p: p.turno > .42)


TROZO, LOSA = (.36, .24, (.60, .40)), .42          # los techos, en paños más grandes: con los otros pasaba de 6 MB en el disco
SIN_REVES = ("patio", "falda", "irimoya", "dos_aguas", "tejadillo", "techo_viejo")
GRUESO = {"recinto": .10, "macizos": .10, "pie_de_torre": .10, "*": .045}
