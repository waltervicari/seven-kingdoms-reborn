"""La obra y el derrumbe del fuerte griego: qué se arma primero, qué hay alrededor y qué cede cuando cae.

Lo corre fuerte.py. Qué es cada nombre, en arte/armado/taller.py, clase Obras; lo que comparte con los otros fuertes, en arte/etnias/obra_comun.py.
Primero la muralla de bloques poligonales y la torre; después el templo, columna por columna, la puerta con sus leones y el pabellón del altar; al final las armas,
el trofeo y los escudos. Éste no está girado entero: cada parte tiene su giro. GPL-3.0-or-later. Parte de 7k-moderno.
"""
from armado.piezas import FALDON, POSTE, TECHO, V
from obra_comun import Armas, Plano, escudo, faltan, firmes, terreno

MURO = ("lienzo", "muralla")
P = Plano(0, MURO)

PARTES = ("muralla", "lienzo", "almenas", "peñas", "patio", "macizo", "remate_puerta", "leones", "hojas_puerta", "torre", "techo_torre", "remates_torre", "mastil", "peplo", "templo", "techo_templo",
          "pabellon", "armas", "paños_muro", "escudo_gigante", "escudos_guardia", "trofeo", "adentro", "afuera", "flechas")
JUNTAS = ("dory", "labrys", "xiphos", "kopis", "aspis", "casco", "herma", "olivo", "follaje", "antorcha", "brasero", "tinaja", "anfora", "palmeta", "yuyo")

PLAN = {
    "peñas": (.018, .045), "patio": (.030, .065), "lienzo": (.045, .290), "muralla": (.060, .310), "almenas": (.315, .420),
    "torre": (.080, .540), "mastil": (.545, .555), "techo_torre": (.560, .670), "remates_torre": (.670, .690), "peplo": (.880, .885),
    "macizo": (.150, .430), "remate_puerta": (.430, .490), "leones": (.490, .510), "hojas_puerta": (.660, .690),
    "templo": (.240, .540), "techo_templo": (.550, .690), "pabellon": (.470, .570, {TECHO: (.580, .650)}),
    "armas": (.700, .880), "trofeo": (.820, .880), "escudo_gigante": (.875, .885), "paños_muro": (.890, .905), "escudos_guardia": (.890, .910), "*": (.890, .945),
}
FOCOS = [(.70, .56, 2.08, 1.0), (-.35, .10, 1.26, 1.0), (.90, -.36, .80, .8)]
CORRAL = (1.75, 1.85)


def _pie(s):
    """Al borde del muro del oeste, que va de NO a SO: fuerte.armas."""
    d = V((.27, -2.25, 0)).normalized()
    q = V((-1.25, 1.05, 0)) + d * s + d.cross(V((0, 0, 1))) * .175
    return q.x, q.y


ARMAS = Armas(P, [_pie(s) for s in (1.92, 1.62, 1.34, 1.02, .74, .42, .14)], ("dory", "labrys", "xiphos", "kopis"))
T, S = (.70, .66), (-.26, .22)
SUELTOS = [P.afloja(.40, (*S, .8), 2.6, .9), P.afloja(.60, (.90, -.36, .6), 3.0, .6), P.afloja(.75, (.29, -1.20, 1.2), 2.8, .7), P.tramo(.45, -1.1, -.2, (.05, .5)), P.tramo(.60, .55, 1.22, (.05, .5)), P.tramo(.80, 1.3, -.5, (.05, .5)),
           (1.25, "suelta", dict(altura=.62, en=.6)), (1.75, "suelta", dict(altura=.36, en=.6))]
GUIONES = [
    # la torre cae sobre el templo
    [P.cede(.04, T, (-1, -.25), .36, (.10, .70), .24), P.empuja(.10, (*T, 1.8), (-1, -.25), 22, 1.4), P.afloja(.80, (*T, 1.6), 3.0, 1.7), *ARMAS.caen((0, 4, 2, 6, 1, 5, 3)), *SUELTOS],
    # cae para adelante, sobre el pabellón y la puerta
    [P.cede(.04, T, (-.15, -1), .36, (.10, .70), .24), P.empuja(.10, (*T, 1.8), (-.15, -1), 22, 1.4), P.afloja(.80, (*T, 1.6), 3.0, 1.7), *ARMAS.caen((6, 2, 4, 0, 5, 3, 1)), *SUELTOS],
    # se sienta sobre su propia huella
    [P.sienta(.05, (.34, 1.06, .30, 1.02), (.10, .75)), P.afloja(.14, (*T, .6), 2.8, 2.2, .04), *ARMAS.caen((2, 0, 5, 3, 6, 1, 4)), *SUELTOS],
]
BAJA = (.29, [P.tramo(.10, -.5, -1.2), P.tramo(.25, 1.25, -.4), P.tramo(.40, -1.1, .2), P.tramo(.55, .4, 1.22), P.tramo(.70, .7, .6), (.30, "suelta", dict(altura=.18, en=1.1))])


def turnos(ed):
    ARMAS.turnos(ed, .700, .0225)
    ed.apoyar()


def ajustar(ed):
    ed.enteras(piso=lambda p: .20 if p.lo.z > .20 else 0.0)
    ARMAS.esperan(ed)
    escudo(ed, P, "escudo_gigante")
    firmes(ed, ("lienzo", "muralla", "torre", "macizo", "remate_puerta", "leones", "hojas_puerta", "templo", "peñas", "patio", "trofeo"), (FALDON, POSTE))
    faltan(ed, "almenas", .28)
    faltan(ed, "techo_torre", .45, .16, .9)
    faltan(ed, "techo_templo", .38, .18, 1.0, si=lambda p: p.rango == TECHO)
    ed.dano_en_orden()


def alrededor(u):
    terreno(u, P, 1.5)
    u.caballetes(.35, -.70, .2, turno=.200, sale=.440)
    u.andamio((.06, .06, 2.62, 2.50), .74, [("lienzo", k) for k in range(7)], "SENO", nivel=.32, paso=.60, sep=.12, sale=.420, salvo=lambda p: p.turno > .40)


TROZO, LOSA = (.36, .24), .42
SIN_REVES = ("patio", "peñas")
GRUESO = {"lienzo": .10, "torre": .10, "macizo": .10, "*": .06}
COMO = {"techo_torre": {"manto": "teja"}, "pabellon": {"manto": "teja"}, "palmeta": {"manto": "piedra"}, **{n: {"manto": "piedra"} for n in ("torre", "macizo", "remate_puerta", "leones", "templo", "techo_templo")}}
