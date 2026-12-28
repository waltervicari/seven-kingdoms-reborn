"""La obra y el derrumbe de la sede normanda: qué se arma primero, dónde van los andamios y qué cede cuando cae.

Lo general está en arte/armado/ (docs/obra-y-derrumbe.md; qué es cada nombre, en armado/taller.py, clase Obras). Lo corre sede.py. x al este, y al norte, z
arriba, en casilleros desde el centro. El castillo se modela derecho y queda girado 26 grados: aca() lleva un punto del castillo derecho al mapa.
Primero la muralla y las cuatro torres, por hiladas; adentro, el cuerpo cuadrado del torreón y el salón; después los techos del reino, el torreón redondo
y las agujas; al final, el puente, el Dragón y el draco. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

from armado.piezas import FALDON, POSTE, TECHO, V

G = math.radians(-26)


def aca(u, v, z=0.0):
    return V((u * math.cos(G) - v * math.sin(G), u * math.sin(G) + v * math.cos(G), z))


PARTES = ("lienzo", "camino_de_ronda", "cinta", "torre_esquina", "porton", "puente", "cadenas", "paredes_salon", "techo_salon", "buhardilla", "aguja", "torreon_cuadrado", "torreon_redondo", "asta",
          "patio", "pie_del_muro", "afuera")
JUNTAS = ("dragon_del_porton", "veleta", "fogaril", "escudo_cometa", "barril", "yuyo", "antorcha")

# Atrás primero: así se ve subir lo de adentro
PLAN = {
    "patio": (.030, .045),
    ("lienzo", 2): (.050, .200), ("lienzo", 1): (.070, .250), ("lienzo", 3): (.070, .250), ("lienzo", 0): (.110, .300),
    ("camino_de_ronda", 2): (.300, .360), ("camino_de_ronda", 1): (.340, .400), ("camino_de_ronda", 3): (.340, .400), ("camino_de_ronda", 0): (.380, .450),
    ("torre_esquina", 3): (.055, .400), ("torre_esquina", 1): (.075, .470), ("torre_esquina", 2): (.085, .490), ("torre_esquina", 0): (.110, .560),
    "torreon_cuadrado": (.100, .440), "torreon_redondo": (.445, .690),
    "paredes_salon": (.180, .430), "techo_salon": (.500, .660, {TECHO: (.560, .720)}), "buhardilla": (.660, .740),
    "aguja": (.300, .790, {TECHO: (.720, .790)}),
    "porton": (.180, .330), "cinta": (.450, .530), "puente": (.780, .820), "cadenas": (.825, .845),
    "asta": (.880, .886), "pie_del_muro": (.700, .800), "*": (.850, .945),
}

# De dónde sale el humo cuando está dañado, y cuánto tizna: los dos faldones del techo grande y la aguja del oeste
FOCOS = [(*aca(.10, -.55, 1.40), 1.0), (*aca(.98, .30, 1.42), 1.0), (*aca(-.61, -.65, 2.10), .7)]
CORRAL = (2.25, 2.40)
LADO_SUELO = 5.2
ENTERAS = ("lienzo", "torre_esquina")
T = {k: aca(u, v) for k, (u, v) in {"s": (1.30, -1.30), "o": (-1.30, -1.30), "e": (1.30, 1.30), "n": (-1.30, 1.30), "medio": (.14, .53), "ao": (-.61, -.65), "ae": (1.05, -.65)}.items()}


def cede(cuando, cual, hacia, lejos=.22, r=.32, z=(.10, .62)):
    """Le saca el pie a una torre del lado de 'hacia': se vuelca para ahí."""
    c, h = T[cual], V((*hacia, 0)).normalized()
    m = c + h * r * .55
    return cuando, "revienta", dict(caja=((m.x - r * .8, m.y - r * .8, z[0]), (m.x + r * .8, m.y + r * .8, z[1])), desde=tuple(c - h * r), lejos=lejos)


def afloja(cuando, p, velocidad=2.2, alcance=1.0, hasta=.05, salvo=()):
    return cuando, "afloja", dict(donde=tuple(p), velocidad=velocidad, hasta=hasta, alcance=alcance, salvo=salvo)


MURO = ("lienzo",)
FINAL = [(1.35, "suelta", dict(altura=.62, en=.7, salvo=MURO)), (2.0, "suelta", dict(altura=.45, en=.6))]
# Tres maneras. En las tres, lo del dibujo: las torres se vuelcan, el salón se hunde al medio y la muralla queda como un cuenco
GUIONES = [
    # el torreón cae sobre el salón
    [cede(.0, "medio", aca(.9, -1).xy, .18, .36, (.20, .80)), afloja(.40, aca(.3, -.4, 1.2), 2.4, 1.2), cede(.25, "s", (-1, .35)), cede(.40, "o", (1, -.12)), cede(.55, "e", (-.35, -1)), cede(.70, "n", (.6, -1)),
     afloja(.55, T["ao"] + V((0, 0, 1.2)), 3, .7), afloja(.70, T["ae"] + V((0, 0, 1.2)), 3, .7), afloja(1.0, T["medio"] + V((0, 0, 1.9)), 3.2, 99, .04, MURO), *FINAL],
    # se va para atrás, y abre la muralla del norte
    [cede(.0, "medio", aca(-.5, 1).xy, .26, .40, (.25, .95)), afloja(.30, aca(.8, .2, 1.2), 2.6, 1.3), cede(.20, "n", (1, -.4)), cede(.35, "e", (-1, .3)), cede(.55, "o", (.3, 1)), cede(.70, "s", (-.2, 1)),
     afloja(.50, T["ae"] + V((0, 0, 1.2)), 3, .7), afloja(.65, T["ao"] + V((0, 0, 1.2)), 3, .7), afloja(1.0, T["medio"] + V((0, 0, 1.9)), 3.2, 99, .04, MURO), *FINAL],
    # se sienta sobre su propia huella
    [(.0, "revienta", dict(caja=((T["medio"].x - .45, T["medio"].y - .45, .10), (T["medio"].x + .45, T["medio"].y + .45, .62)), desde=tuple(T["medio"]), lejos=.14)), afloja(.10, T["medio"] + V((0, 0, .4)), 2.4, 2.8, .04, MURO),
     cede(.30, "e", (-1, -.4), .18), cede(.35, "o", (1, .4), .18), cede(.60, "n", (.35, -1), .18), cede(.70, "s", (-.35, 1), .18), *FINAL],
]


def _tramo(cuando, u, v, lejos=.26):
    c, b = aca(u, v), aca(0, 0)
    return cuando, "revienta", dict(caja=((c.x - .30, c.y - .30, 0), (c.x + .30, c.y + .30, .22)), desde=tuple(b + (c - b) * .8), lejos=lejos)


BAJA = (.30, [_tramo(.10, -.6, -1.38), _tramo(.25, 1.38, .4), _tramo(.40, 1.3, -1.3), _tramo(.55, -1.38, .3), _tramo(.70, .5, 1.38), _tramo(.85, .14, .3), (.30, "suelta", dict(altura=.06, en=1.1))])


def ajustar(ed):
    ed.enteras()
    # con el daño se caen también algunas almenas, y nunca lo que sostiene
    for p in ed.piezas:
        if not p.parte:
            continue
        if p.rango in (FALDON, POSTE) or p.parte[0] in ("lienzo", "porton", "torreon_cuadrado", "puente", "cadenas"):
            p.dano = 9.0
        if p.parte[0] == "camino_de_ronda" and p.lo.z > 1.09 and p.azar < .22:
            p.dano = .25 + 1.4 * p.azar
        if p.parte[0] == "torre_esquina" and p.lo.z > {0: 2.40, 1: 2.34, 2: 2.26, 3: 2.06}[p.parte[1]] and p.azar < .30:
            p.dano = .20 + .9 * p.azar
    ed.dano_en_orden()


def alrededor(u):
    """Lo que hay en el terreno mientras se construye. Las banderas de las esquinas las pone el juego."""
    m, r = u.m, u.r
    u.traza(3.84, banderas=False, turno=(0, .014), hasta=.110, grueso=2.2)
    u.tierra([(*aca(x, y).xy, q) for x, y, q in ((-.75, -1.72, .15), (.55, -1.70, .14), (1.72, -.55, .14), (1.70, .60, .15), (.40, 1.70, .14), (-.60, 1.72, .14), (-1.70, .50, .14), (-1.72, -.45, .13))], turno=(.014, .040), hasta=(.10, .20))
    a = math.radians(-26)
    u.pila_piedra(-1.62, -1.62, a, (.10, .46))
    u.pila_piedra(1.68, -1.55, a + .5, (.08, .42), filas=(3, 2, 3), reg="mampo")
    u.pila_piedra(*aca(-.85, -.30).xy, a, (.12, .44), filas=(3, 2, 2), turno=.055)
    u.pila_madera(-1.62, 1.52, math.radians(45), (.45, .72), turno=.050)
    u.pila_madera(1.66, 1.55, math.radians(-45), (.50, .74), r0=.036, filas=(4, 5), turno=.420, tablas=True)
    u.caballetes(*aca(-.80, .45).xy, a, turno=.430, sale=.790)
    u.herramientas(-1.25, -1.72, .4, turno=.040, sale=.46)
    # el andamio de la muralla del frente y el del este, y el del torreón, que se saca antes que el salón tenga techo
    largo = 2.24
    for l, k, x, y in (("S", 0, 0, -1.30), ("E", 1, 1.30, 0), ("O", 3, -1.30, 0)):
        c = aca(x, y)
        u.andamio((c.x, c.y, *((largo, .26) if l == "S" else (.26, largo))), 1.02, [("lienzo", k)], l, sep=.21, giro=a, sale=.555, salvo=lambda p: p.turno > .54)
    c = aca(.14, .53)
    u.andamio((c.x, c.y, .70, .70), 1.95, [("torreon_cuadrado", 0)], "SNO", sep=.20, piso=.02, giro=a, sale=.545, salvo=lambda p: p.turno > .50)
    g = aca(-.72, .60)
    u.poner_grua(g.x, g.y, 3.75, 1.35, aca(-.80, -.35), turno=.100, hacia=tuple(aca(.2, -1).xy))


GRUESO = {"lienzo": .10, "torre_esquina": .10, "torreon_cuadrado": .10, "torreon_redondo": .10, "*": .075}
