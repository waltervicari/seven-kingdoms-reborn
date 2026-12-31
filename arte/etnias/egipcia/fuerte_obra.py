"""La obra y el derrumbe del fuerte egipcio: qué se arma primero, qué hay alrededor y qué cede cuando cae.

Lo corre fuerte.py. Qué es cada nombre, en arte/armado/taller.py, clase Obras; lo que comparte con los otros fuertes, en arte/etnias/obra_comun.py.
Primero el foso y los muros de ladrillo crudo, por hiladas; después las torres, el portón y el migdol con sus balcones; las almenas encaladas de abajo para arriba, y
al final el toldo del vigía, las armas y los escudos. GPL-3.0-or-later. Parte de 7k-moderno.
"""
from armado.piezas import FALDON, POSTE
from obra_comun import Armas, Plano, escudo, faltan, firmes, terreno

MURO = ("lienzo", "foso")
P = Plano(13, MURO)

PARTES = ("lienzo", "torreon", "fila", "patio", "foso", "torre_porton", "puerta", "puente", "cuerpo_torre", "balcon", "anexo", "postes_toldo", "toldo_vigia", "mastil", "armas", "escudos_del_muro",
          "pertrechos", "alrededor")
JUNTAS = ("lanza", "hacha", "khopesh", "maza", "escudo_chico", "escudo_gigante", "brasero", "vasija", "canasto", "escalera_mano", "ala", "yuyo", "tapete")

PLAN = {
    "foso": (.018, .085), "patio": (.030, .060), "lienzo": (.050, .280), "torreon": (.070, .420), "torre_porton": (.090, .470), "puerta": (.300, .490), "fila": (.400, .640),
    "cuerpo_torre": (.110, .560), "anexo": (.250, .480), "balcon": (.585, .660), "postes_toldo": (.650, .665), "mastil": (.670, .680), "toldo_vigia": (.685, .695), "puente": (.660, .690),
    "armas": (.700, .880), "escudo_gigante": (.875, .885), "escudos_del_muro": (.890, .915), "pertrechos": (.890, .930), "*": (.890, .945),
}
FOCOS = [(.11, .25, 2.25, 1.0), (-.80, .10, .75, .9), (.75, .20, 1.05, 1.0)]
CORRAL = (1.75, 1.85)

_A = .97 + .085 + .055
ARMAS = Armas(P, [(-_A, -.46), (-_A, -.18), (-_A, .10), (-_A, .44), (-_A, .74)], ("lanza", "hacha", "khopesh", "maza"))
T, E, G = (.06, .27), .86, (.03, -.985)
SUELTOS = [P.afloja(.50, (.56, .29, .6), 2.8, .7), P.tramo(.40, -.95, .0, (.05, .45)), P.tramo(.60, .95, .3, (.05, .45)), P.tramo(.80, .1, .95, (.05, .45)),
           (1.25, "suelta", dict(altura=.62, en=.6)), (1.75, "suelta", dict(altura=.36, en=.6))]
GUIONES = [
    # el migdol cae para adelante, sobre el portón
    [P.cede(.04, T, (0, -1), .42, (.05, .62), .24), P.empuja(.10, (*T, 1.6), (0, -1), 22, 1.4), P.afloja(.80, (*T, 1.4), 3.0, 1.7), *ARMAS.caen((0, 3, 1, 4, 2)),
     P.cede(.40, (G[0] - .355, G[1]), (.4, 1), .26), P.cede(.55, (G[0] + .355, G[1]), (-.4, 1), .26), P.cede(.35, (-E, -E), (1, .6), .27), P.cede(.60, (E, -E), (-1, .6), .27), P.cede(.75, (E, E), (-1, -.5), .27),
     P.cede(.90, (-E, E), (.8, -1), .27), *SUELTOS],
    # cae al patio, del lado de las armas
    [P.cede(.04, T, (-1, 0), .44, (.05, .62), .24), P.empuja(.10, (*T, 1.6), (-1, 0), 22, 1.4), P.afloja(.80, (*T, 1.4), 3.0, 1.7), *ARMAS.caen((4, 1, 3, 0, 2)),
     P.cede(.30, (E, E), (-1, -.4), .27), P.cede(.45, (G[0] + .355, G[1]), (-.2, 1), .26), P.cede(.60, (G[0] - .355, G[1]), (.2, 1), .26), P.cede(.50, (E, -E), (-1, .8), .27), P.cede(.70, (-E, -E), (.6, 1), .27),
     P.cede(.85, (-E, E), (1, -.6), .27), *SUELTOS],
    # se sienta sobre su propia huella
    [P.sienta(.05, (-.40, .52, -.14, .68), (.05, .70)), P.afloja(.14, (*T, .5), 2.8, 2.2, .04), *ARMAS.caen((2, 0, 4, 1, 3)),
     P.cede(.35, (-E, E), (.8, -1), .27), P.cede(.45, (G[0] - .355, G[1]), (.3, 1), .26), P.cede(.55, (E, -E), (-1, .6), .27), P.cede(.65, (G[0] + .355, G[1]), (-.3, 1), .26), P.cede(.75, (-E, -E), (1, .8), .27),
     P.cede(.85, (E, E), (-.8, -1), .27), *SUELTOS],
]
BAJA = (.28, [P.tramo(.10, -.5, -.95), P.tramo(.25, .95, .2), P.tramo(.40, -.95, .2), P.tramo(.55, .2, .95), P.tramo(.70, .06, .1), (.30, "suelta", dict(altura=.14, en=1.1))])


def turnos(ed):
    ARMAS.turnos(ed, .705, .031)
    ed.apoyar()


def ajustar(ed):
    ed.enteras(piso=lambda p: .03)
    ARMAS.esperan(ed)
    escudo(ed, P, "escudo_gigante")
    firmes(ed, ("lienzo", "torreon", "foso", "patio", "torre_porton", "puerta", "puente", "cuerpo_torre", "anexo", "postes_toldo"), (FALDON, POSTE))
    faltan(ed, "fila", .28, .16, 1.2)
    faltan(ed, "balcon", .25, .20, 1.2, si=lambda p: p.junta is None)
    ed.dano_en_orden()


def alrededor(u):
    terreno(u, P, 1.5)
    u.caballetes(*P.aca(-.55, -.35).xy, P.g, turno=.200, sale=.640)
    c = P.aca(*T)
    u.andamio((c.x, c.y, .92, .84), 1.72, [("cuerpo_torre", 0)], "SNO", nivel=.42, paso=.46, sep=.12, piso=.03, giro=P.g, sale=.585, salvo=lambda p: p.turno > .57)


TROZO, LOSA = (.52, .34), .46
SIN_REVES = ("patio", "foso", "postes_toldo", "anexo", "puerta")
GRUESO = {"lienzo": .10, "torreon": .09, "torre_porton": .09, "cuerpo_torre": .10, "anexo": .08, "*": .06}
PISOS = {"azotea": "piedra", "manto": "revoque"}      # el piso de barro del adarve no se cae como un techo; y la faja del reino va pintada en el muro
COMO = {n: PISOS for n in ("lienzo", "torreon", "patio", "foso", "torre_porton", "puerta", "cuerpo_torre", "anexo")}
