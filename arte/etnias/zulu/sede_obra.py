"""La obra y el derrumbe de la sede zulú: qué se arma primero, qué hay alrededor y qué cede cuando cae.

Lo general está en arte/armado/ (docs/obra-y-derrumbe.md; qué es cada nombre, en armado/taller.py, clase Obras) y lo de los edificios de estas etnias, en
../ayuda_obra.py. Lo corre sede.py. u al este, v al norte, z arriba, en casilleros desde el centro, con la sede derecha.
Sin andamios de tablas ni grúa: el muro de piedra seca, laja por laja; los dos hormigueros de barro, por tandas; de cada choza, primero el canasto de varas y
después la paja, y la de arriba cuando está la de abajo; al final las raíces, el altar y los escudos gigantes. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import ayuda_obra as A
from armado.piezas import TECHO

P = A.Plano(0, ("muralla", "cara_de_adentro", "piso"))
aca = P.aca

PARTES = ("muralla", "cara_de_adentro", "losas", "jambas", "piso", "paja", "varas", "aros", "boca", "nudo", "espiga", "torre", "collar", "canaveral", "altar", "ofrendas", "pie")
JUNTAS = ("raiz", "isihlangu", "vasija", "cesto", "mata")

# paja, varas y aros: 0 la choza grande; 1 y 2, las chicas; el resto, el segundo cuerpo de la grande
PLAN = {
    "piso": (.020, .040), "muralla": (.040, .300), "cara_de_adentro": (.040, .300), "losas": (.300, .370), "jambas": (.300, .370), "torre": (.100, .440), "collar": (.560, .640),
    ("varas", 0): (.220, .370), ("paja", 0): (.370, .520), ("aros", 0): (.520, .550), ("varas", 1): (.260, .390), ("varas", 2): (.300, .420), ("paja", 1): (.420, .600), ("paja", 2): (.450, .630), "nudo": (.630, .660), "boca": (.640, .680),
    "varas": (.520, .580), "paja": (.580, .700), "aros": (.700, .720), "espiga": (.720, .750), "canaveral": (.640, .740), "raiz": (.750, .820), "altar": (.780, .820), "isihlangu": (.850, .880), "*": (.860, .945),
}

# De dónde sale el humo cuando está dañado: el techo de la choza grande y los de las chicas
FOCOS = [(.376, -.367, 1.213, 1.0), (-.870, -.350, .766, 1.0), (.950, -1.313, .706, .9)]
CORRAL = (2.25, 2.40)
LADO_SUELO = 5.2
GRANDE, CHICAS = (.48, .22), ((-1.07, -.10), (.72, -1.12))      # la grande, medio lado .95 al pie; las chicas, .5
TORRES = ((-.76, .74), (1.44, -.50))
MURO = (("O", (-1.9, -.1)), ("NO", (-1.35, 1.2)), ("N", (0, 1.65)), ("NE", (1.35, 1.2)), ("E", (1.9, -.1)), ("SE", (1.3, -1.4)), ("SO", (-1.3, -1.4)))


def choza(cuando, donde, r=.55, z=.45, lejos=.12):
    (u, v) = donde
    return P.saca(cuando, (u - r, u + r), (v - r, v + r), (.03, z), donde, lejos), P.afloja(cuando + .10, u, v, .5, 2.4, r + .3)


def muros(cuando, orden, lejos=.20, cada=.12):
    """El muro se desmorona por tramos, para afuera y para adentro."""
    d = dict(MURO)
    return [P.saca(cuando + cada * k, (d[n][0] - .32, d[n][0] + .32), (d[n][1] - .32, d[n][1] + .32), (.12, .85), (d[n][0] * (1.3 if k % 2 else .7), d[n][1] * (1.3 if k % 2 else .7)), lejos) for k, n in enumerate(orden)]


def escudos(cuando):
    return P.voltea(cuando, "isihlangu", (-1.80, -.98), (1, .4), .7, .40), P.voltea(cuando + .15, "isihlangu", (.90, -2.05), (-.2, 1), .7, .40)


GUIONES = [
    # la choza grande se hunde y los hormigueros se le vienen encima
    [*choza(.04, GRANDE, 1.0, .60, .16), P.afloja(.45, *GRANDE, 1.5, 2.6, 1.4), P.cede(.10, TORRES[0], (1, -.6), (.15, .80), .30), P.cede(.35, TORRES[1], (-1, .5), (.15, .80), .30), P.afloja(.80, *TORRES[0], 1.9, 3, .9), P.afloja(.95, *TORRES[1], 1.6, 3, .9),
     *choza(.55, CHICAS[0]), *choza(.75, CHICAS[1]), *escudos(.40), *muros(.60, ("NO", "E", "SO", "N", "SE", "O", "NE")), *P.final(.45, .28)],
    # los hormigueros para afuera, y las chozas de adelante para atrás
    [P.cede(.04, TORRES[1], (-.6, -1), (.15, .80), .30), P.cede(.20, TORRES[0], (.3, -1), (.15, .80), .30), P.afloja(.60, *TORRES[1], 1.6, 3, .9), P.afloja(.75, *TORRES[0], 1.9, 3, .9), *choza(.25, CHICAS[1]), *choza(.40, CHICAS[0]),
     *choza(.55, GRANDE, 1.0, .60, .16), P.afloja(.80, *GRANDE, 1.5, 2.6, 1.4), *escudos(.15), *muros(.50, ("SE", "O", "NE", "SO", "N", "E", "NO")), *P.final(.45, .28)],
]
BAJA = (.30, [*muros(.10, ("SO", "E", "N", "O", "SE", "NE", "NO"), .24), P.cede(.20, TORRES[0], (1, -.5), (.10, .70), .30), P.cede(.45, TORRES[1], (-1, .5), (.10, .70), .30), *choza(.35, GRANDE, 1.0, .9, .12), (.30, "suelta", dict(altura=.10, en=1.1))])


def turnos(ed):
    A.suelo([p for p in ed.piezas if A.es(p, "piso")])
    A.aros(ed)
    A.ordenar(ed, PLAN, (("paja", "varas", "aros", "nudo", "espiga"), ("torre", "collar"), ("muralla", "cara_de_adentro", "losas")))
    ed.apoyar()
    A.atrasadas(ed, PLAN)
    A.juntar(ed, (.24, .17), 3e-4)


def ajustar(ed):
    """De dónde viene cada cosa, y qué hace el daño."""
    ed.enteras()
    A.firme(ed, "muralla", "cara_de_adentro", "jambas", "varas", "torre")
    # la choza grande pierde un pedazo de arriba, y el muro, unas lajas
    A.se_cae(ed, lambda p: A.es(p, "paja") and p.rango == TECHO and p.lo.z > 1.0 and p.c.y < GRANDE[1] + .1, .55)
    A.se_cae(ed, lambda p: A.es(p, "paja") and p.rango == TECHO, .16)
    A.se_cae(ed, lambda p: A.es(p, "losas"), .25)
    for p in ed.piezas:
        if p.junta == "isihlangu":
            A.espera(p, .790, (-.10, -.45, 0) if p.c.x < 0 else (-.70, -.10, 0))
    ed.dano_en_orden()
    A.livianas(ed, .6, "muralla", "cara_de_adentro", "losas")


def alrededor(u):
    """Lo que hay en el terreno mientras se construye. Las banderas de las esquinas las pone el juego."""
    u.traza(3.84, banderas=False, turno=(0, .014), hasta=.110, grueso=2.2)
    m, r = u.m, u.r
    u.tierra([(-1.75, -1.55, .14), (-.25, -1.90, .13), (1.75, -1.45, .13), (1.70, 1.40, .14), (-1.60, 1.45, .13)], turno=(.014, .040), hasta=(.10, .20))
    u.pila_piedra(-.95, -2.02, .1, (.05, .28), filas=(4, 1, 2), reg="roca")
    u.pila_piedra(2.02, .85, 1.4, (.05, .28), filas=(3, 2, 3), reg="roca")
    u.pila_madera(-1.95, .85, math.radians(80), (.20, .42), r0=.020, filas=(7, 3), turno=.040)
    u.pila_madera(.55, 1.98, math.radians(4), (.24, .50), r0=.020, filas=(7, 3), turno=.050)
    for k in range(8):                       # la hierba para los techos, en atados
        q = A.V((-.35 + .17 * (k % 4), -1.98 + .02 * (k % 2), .040 + .065 * (k // 4)))
        d = A.V((.02, .17, 0))
        u.pieza(lambda: m.viga(q - d, q + d, .14, .065, reg="paja", tono=r.uniform(.8, 1.1), bisel=.3), .300 + .003 * k, .42 + .030 * (7 - k), 0, (0, 0, .2), (0, 0, .2), .5, mat="planta")


TROZO, LOSA = (.36, .24), .42
SIN_REVES = ("chica", "cara_de_adentro", "piso", "paja")
GRUESO = {"muralla": .10, "cara_de_adentro": .10, "torre": .08, "collar": .03, "*": .05}
