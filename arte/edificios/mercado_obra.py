"""La obra y el derrumbe del mercado: qué se arma primero, qué hay alrededor y qué cede cuando cae. Lo usan también los de las diez etnias.

Lo general está en arte/armado/ (docs/obra-y-derrumbe.md; qué es cada nombre, en armado/taller.py, clase Obras). Lo corre mercado.py. Acá no se levanta un
edificio, se arma una feria: se plantan los palos, se tiran las sogas a sus estacas, se tienden los dos toldos y recién ahí llegan los puestos, las tinajas
y la mercadería; el carro y el camello, al final. Cuando cae, se tumban los palos y los toldos bajan encima de todo.
Lo que mueve el viento, el carro, los toneles y el camello van en sus propios nodos: ver PRENDIDOS. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

from armado.guion import saca, suelta, voltea
from armado.piezas import CAE, POSTE, V, VIGA

PARTES = ("palo", "gancho", "sogas", "tirante", "toldo_vela", "ribete_vela", "toldo_punta", "ribete_punta", "remiendos", "collar", "puesto_comida", "puesto_oficios", "entre_puestos",
          "tendal", "alfombra_suelo", "balanza")
JUNTAS = ("pano_cosido", "ribete", "estaca", "nudo", "pano", "tonel", "pez", "cajon", "tinaja", "anfora", "cesta", "pan", "queso", "genero", "rollo", "jarra", "olla", "cuenco", "bolsa", "fardo",
          "jaula", "rueda", "rollo_de_soga", "mazo", "brasero")

PLAN = {
    "palo": (.050, .200), "gancho": (.205, .215), "sogas": (.220, .370), "tirante": (.370, .385),
    "toldo_vela": (.400, .500), "ribete_vela": (.500, .520), "toldo_punta": (.500, .600), "ribete_punta": (.600, .620), "collar": (.600, .615), "remiendos": (.620, .640),
    "alfombra_suelo": (.630, .640), "puesto_comida": (.640, .780), "puesto_oficios": (.660, .800), "tendal": (.700, .750), "entre_puestos": (.780, .840), "balanza": (.830, .860), "*": (.770, .900),
}

# De dónde sale el humo cuando está dañado: la vela, el toldo en punta y el puesto de comida
FOCOS = [(-.62, .85, 1.16, 1.0), (.80, .80, 1.30, 1.0), (-.90, .80, .35, .7)]
CORRAL = (1.68, 1.72)
FORRO = True
LOSA, MENUDO = .42, 3e-4
# lo que cuelga y mueve el viento se despliega con su toldo y baja con él; lo suelto llega al final, y el derrumbe no lo mueve
PRENDIDOS = {"volado": ((-.560, .403, 1.040), True), "genero_1": ((.036, 1.189, .855), True), "genero_2": ((-.166, 1.140, .842), True), "bandera_punta": ((.765, 1.001, 1.810), True),
             "Brasero": ((1.17, .41, .20), False), "toneles": (.860, "suelto"), "carro": (.890, "suelto"), "camello": (.930, "suelto")}

PUESTO = ("collar", "gancho")      # lo que se va con el palo
ADELANTE, ATRAS, GANCHO, PUNTA, ESTE = (-1.24, .57), (-1.02, 1.42), (.22, 1.25), (.76, 1.0), (1.45, .64)      # los pies de los palos: PALOS, en mercado.py
GUIONES = [
    # la feria se tumba para adelante: ceden las estacas del fondo
    [voltea(.0, "palo", PUNTA, (-.35, -1), .80, con=PUESTO), voltea(.15, "palo", GANCHO, (-.75, -1), .80, con=PUESTO), voltea(.35, "palo", ATRAS, (.35, -1), .75), voltea(.45, "palo", ADELANTE, (1, .25), .70),
     voltea(.55, "palo", ESTE, (-1, -.2), .70), saca(.70, (-.80, .865), (.7, .5), (.05, .40), lejos=.20), saca(.85, (.70, .835), (.7, .5), (.05, .40), lejos=.20), suelta(.55, .60, .7), suelta(1.30, .16, .8)],
    # se viene de costado, para el oeste
    [voltea(.0, "palo", ESTE, (-1, .1), .70), voltea(.10, "palo", PUNTA, (-1, -.15), .80, con=PUESTO), voltea(.30, "palo", GANCHO, (-1, -.25), .80, con=PUESTO), voltea(.50, "palo", ADELANTE, (.6, 1), .70),
     voltea(.60, "palo", ATRAS, (1, -.45), .75), saca(.80, (-.80, .865), (.7, .5), (.05, .40), lejos=.20), saca(.95, (.70, .835), (.7, .5), (.05, .40), lejos=.20), suelta(.60, .60, .7), suelta(1.35, .16, .8)],
]
# Recién empezado hay cuatro palos plantados y sogas
BAJA = (.36, [voltea(.0, "palo", PUNTA, (-.5, -1), .75, con=PUESTO), voltea(.15, "palo", GANCHO, (-1, -.6), .75, con=PUESTO), voltea(.30, "palo", ATRAS, (1, -.6), .70), voltea(.40, "palo", ADELANTE, (1, .4), .70), voltea(.45, "palo", ESTE, (-1, -.2), .70),
              suelta(.50, .05, .8)])


def ajustar(ed):
    """De dónde viene cada cosa, y qué hace el daño."""
    ed.enteras(acuesta=lambda p: ((-p.c.x, -p.c.y), 1.35) if p.parte and p.parte[0] == "palo" else None)
    for p in ed.piezas:
        if p.parte and p.parte[0] in ("palo", "gancho", "sogas", "tirante", "toldo_vela", "toldo_punta", "ribete_vela", "ribete_punta", "collar") or p.rango in (POSTE, VIGA):
            p.dano = 9.0
        q = p.junta
        if q and q not in ("pano_cosido", "ribete", "estaca", "nudo"):      # la mercadería llega cargada, desde la plaza, y no brota
            f = V((-p.c.x * .3, -1, 0)).normalized()
            p.desde, p.giro = f * ed.r.uniform(.24, .34) + V((0, 0, ed.r.uniform(.05, .14))), V((0, 0, ed.r.uniform(-.4, .4)))
            if q in ("pan", "queso", "rollo", "cesta", "jarra", "cuenco", "olla") and p.azar < .5:
                p.dano = .15 + .9 * p.azar
    ed.dano_en_orden()


def alrededor(u):
    """Lo que hay en el terreno mientras se arma. Las banderas de las esquinas las pone el juego. El suelo es de arena: ni zanjas ni montones de tierra."""
    m, r = u.m, u.r
    u.traza(2.94, banderas=False, turno=(0, .014), hasta=.110, grueso=2.2)
    u.pila_madera(-.10, .10, .15, (.10, .26), largo=1.1, filas=(4, 2), r0=.034, turno=.020)      # los palos, antes de pararlos
    u.herramientas(.60, .20, .4, turno=.030, sale=.700)
    u.caballetes(-.40, -.75, .20, turno=.040, sale=.760)
    # los toldos, enrollados y atados en el medio de la plaza, hasta que los tienden
    for k, (x, y, a, reg, hasta) in enumerate(((.10, -.32, .25, "manto", .43), (.32, -.55, -.15, "lona", .53), (-.32, -.42, .05, "manto", .57))):
        d, c = V((math.cos(a), math.sin(a), 0)), V((x, y, .062))

        def rollo():
            m.tubo(c - d * .36, c + d * .36, .060, .056, 9, reg=reg, tono=r.uniform(.85, 1.0))
            for e in (-.24, .24):
                m.tubo(c + d * (e - .012), c + d * (e + .012), .064, .064, 9, reg="soga", tono=1.6, caps=(False, False))
        u.pieza(rollo, .030 + .008 * k, hasta, CAE, (0, 0, .2), (0, 0, .4), .55, pivote=c, mat="tela")
    for k, (x, y, h) in enumerate(((.95, -.30, .12), (1.12, -.38, .10), (1.02, -.52, .11), (-1.05, -.62, .12), (-1.18, -.48, .10))):      # bolsas que esperan su puesto
        u.pieza(lambda: m.torno(V((x, y, 0)), [(.070, 0), (.085, h * .4), (.070, h * .8), (.030, h), (.040, h + .03)], 9, "lona", r.uniform(.8, 1.0)), .300 + .012 * k, .740 + .02 * k, CAE, (0, 0, .15), (.1, 0, .4), .5,
                pivote=V((x, y, 0)))
