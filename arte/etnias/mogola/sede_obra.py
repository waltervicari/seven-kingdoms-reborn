"""La obra y el derrumbe de la sede mogola: qué se arma primero, qué hay alrededor y qué cede cuando cae.

Lo corre sede.py. Qué es cada nombre, en arte/armado/taller.py, clase Obras; lo que comparte con las otras, en arte/etnias/obra_comun.py.
Primero la plataforma; después el cubo con sus cuatro arcos y, a la vez, los alminares, anillo por anillo; el tambor y la cúpula grande, las cuatro cupulitas y los faroles,
que suben enteros; al final los azulejos, los genios y las alfombras. GPL-3.0-or-later. Parte de 7k-moderno.
"""
from armado.piezas import FALDON, POSTE
from malla import uvr
from obra_comun import Plano, faltan, firmes, terreno

MURO = ("plataforma",)
P = Plano(-26, MURO)

PARTES = ("plataforma", "escalera", "cuerpo", "alero_piedra", "pretil", "cupula", "base_de_farol", "pie", "tambores", "ofrendas", "alrededor")
JUNTAS = ("cabeza", "farol", "aguja", "genio", "azulejo", "lampara", "alfombra", "bandeja", "cantaro", "yuyo")

PLAN = {
    "plataforma": (.030, .170), "escalera": (.170, .230), "cuerpo": (.170, .460), "alero_piedra": (.460, .500), "pretil": (.500, .550), "cupula": (.550, .720), "aguja": (.725, .730), "base_de_farol": (.690, .705),
    "farol": (.710, .760), "pie": (.170, .200), "tambores": (.200, .640), "cabeza": (.650, .720), "azulejo": (.780, .820), "genio": (.820, .850), "lampara": (.840, .870), "alfombra": (.880, .905), "*": (.890, .945),
}
FOCOS = [(.03, -.69, 2.35, 1.0), (1.06, .11, 1.20, .9), (.55, -1.60, 2.0, .8)]
CORRAL = (2.25, 2.40)
LADO_SUELO = 5.2

E = 1.20
FINAL = [P.afloja(.80, (0, 0, 1.6), 2.4, 2.6), (1.35, "suelta", dict(altura=.85, en=.6)), (1.90, "suelta", dict(altura=.50, en=.6))]


def alminar(cuando, u, v, hacia, lejos=.16):
    """Le saca dos anillos: se quiebra ahí y cae para ese lado."""
    return P.cede(cuando, (u * E, v * E), hacia, .16, (.60, 1.15), lejos)


GUIONES = [
    # ceden los pies del arco del frente: la cúpula se vuelca para adelante y los alminares, cruzados
    [P.saca(.04, (-.92, .92, -.92, -.30), (.46, 1.30), (0, .6), .18), P.empuja(.12, (0, 0, 2.2), (0, -1), 16, 1.4), P.afloja(.35, (0, -.6, 1.6), 2.2, 2.0), alminar(.20, 1, -1, (-1, .10)), alminar(.45, -1, -1, (.35, 1)), alminar(.60, 1, 1, (-1, -.4)),
     alminar(.75, -1, 1, (1, -.2)), P.saca(.70, (-.92, .92, .30, .92), (.46, 1.3), (0, 1.6), .16), *FINAL],
    # cede la pared del este
    [P.saca(.04, (.30, .92, -.92, .92), (.46, 1.30), (-.6, 0), .18), P.empuja(.12, (0, 0, 2.2), (1, 0), 16, 1.4), P.afloja(.35, (.6, 0, 1.6), 2.2, 2.0), alminar(.25, 1, 1, (-.3, -1)), alminar(.40, 1, -1, (-1, .5)), alminar(.60, -1, -1, (1, .3)),
     alminar(.70, -1, 1, (.8, -1)), P.saca(.70, (-.92, -.30, -.92, .92), (.46, 1.3), (-1.6, 0), .16), *FINAL],
    # la cúpula se hunde adentro del cubo
    [P.afloja(.04, (0, 0, 1.9), 2.4, 1.1, .03), P.sienta(.30, (-.92, .92, -.92, .92), (.46, 1.10), .12), P.afloja(.35, (0, 0, 1.2), 2.4, 2.0, .04), alminar(.45, -1, -1, (1, .5)), alminar(.55, 1, 1, (-1, -.5)), alminar(.65, 1, -1, (-.5, 1)),
     alminar(.80, -1, 1, (.5, -1)), *FINAL],
]
BAJA = (.27, [P.tramo(.10, -.8, -1.42), P.tramo(.25, 1.42, .3), P.tramo(.40, -1.42, .3), P.tramo(.55, .3, 1.42), P.tramo(.70, .3, -.8), (.30, "suelta", dict(altura=.12, en=1.1))])


def ajustar(ed):
    canto = ed._canto
    # los cantos de la arenisca, de arenisca: sobre la piedra gris, el tono que la hace crema da verde
    ed._canto = lambda largo, alto, p: [uvr("arenisca", 3 * p.azar + i * min(largo, 1.2), .03 + j * min(alto, .4)) for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))] if ed._es_suyo(p.ids[0]) else canto(largo, alto, p)
    ed.enteras(piso=lambda p: .42 if p.lo.z > .40 else .04)
    firmes(ed, ("plataforma", "escalera", "cuerpo", "cupula", "pie", "tambores", "base_de_farol"), (FALDON, POSTE))
    for p in ed.piezas:
        if p.junta in ("cabeza", "aguja"):
            p.dano = 9.0
        if p.junta == "farol":
            p.dano = .30 + .5 * p.azar
    faltan(ed, "pretil", .28, .18, 1.2, si=lambda p: p.lo.z > 1.62)
    faltan(ed, "alero_piedra", .22, .24, 1.4)
    ed.dano_en_orden()


def alrededor(u):
    terreno(u, P, 2.0)
    c = P.aca(0, 0)
    u.andamio((c.x, c.y, 1.72, 1.72), 1.66, [("cuerpo", 0)], "SEN", nivel=.44, paso=.44, sep=.13, piso=.42, giro=P.g, sale=.760, salvo=lambda p: p.turno > .74)


TROZO, LOSA = (.54, .36), .48
SIN_REVES = ("plataforma", "farol", "cabeza", "escalera", "pretil", "pie", "base_de_farol")
GRUESO = {"cuerpo": .09, "cupula": .08, "*": .06}
COMO = {n: {"manto": "piedra"} for n in ("pretil", "alero_piedra", "cuerpo", "farol", "cabeza", "cupula")}
