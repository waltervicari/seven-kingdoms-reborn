"""La obra y el derrumbe de la posada: qué se arma primero, qué hay alrededor y qué cede cuando cae. La usan también las de las diez etnias.

Lo general está en arte/armado/ (docs/obra-y-derrumbe.md; qué es cada nombre, en armado/taller.py, clase Obras). Lo corre posada.py. La casa se modela
derecha y queda girada -27 grados: aca() lleva un punto suyo al mapa. Primero la planta baja de piedra y los arcos de la terraza, con la chimenea subiendo al
costado; después el piso de tablas, el armazón y los tablones curvos del techo; los carteles, las mesas y el farol, cuando ya hay a quién atender.
Todo va por nombres de funciones y por lugar, nunca por número de pieza. GPL-3.0-or-later. Parte de 7k-moderno.
"""
from armado.guion import afloja, cede, girado, saca, suelta
from armado.piezas import FALDON, POSTE, V, VIGA

aca = girado(-27, (.07, -.23))                         # GIRO y LUGAR de posada.py

PARTES = ("muros_bajos", "esquinas", "puerta", "cornisa", "frente_alto", "costados", "ventana_ataud", "ventanucos", "armazon", "techo", "chimenea", "escalones", "arcadas",
          "piso_terraza", "pilares", "barandas", "cartel_del_frente", "cartel_de_atras", "mesas", "mesa_de_afuera", "toneles", "palenque", "farol", "sendero", "al_pie")
JUNTAS = ("mesa_redonda", "barril", "yuyo")

PLAN = {
    "muros_bajos": (.045, .230), "esquinas": (.050, .240), "arcadas": (.100, .270), "puerta": (.150, .260), "cornisa": (.250, .300), "chimenea": (.130, .620),
    "escalones": (.230, .340), "costados": (.300, .420), "frente_alto": (.310, .430), "piso_terraza": (.290, .360), "ventana_ataud": (.430, .490), "ventanucos": (.420, .480),
    "pilares": (.360, .430), "armazon": (.450, .520), "techo": (.530, .690), "barandas": (.470, .550), "cartel_del_frente": (.710, .760), "cartel_de_atras": (.730, .775),
    "farol": (.780, .795), "palenque": (.790, .825), "mesas": (.810, .850), "mesa_de_afuera": (.840, .870), "toneles": (.860, .890), "sendero": (.860, .910), "al_pie": (.880, .930),
    "*": (.840, .900),
}

# De dónde sale el humo cuando está dañada: el lomo del techo, el piso de la terraza y la ventana del frente
FOCOS = [(*aca(-.35, .0, 2.16), 1.0), (*aca(.33, .12, .76), .7), (*aca(-.55, -.62, 1.50), .9)]
CORRAL = (1.72, 1.80)
FORRO = DE_A_PARES = True
LOSA, MENUDO = .42, 6e-4
SIN_REVES = ("sendero",)
PRENDIDOS = {"Banderin": ((-.020, .300, 2.020), True), "Farol": ((-.469, -.769, .535), False), "LuzDeAdentro": ((.300, -.572, .460), False), "Humo": ((-.097, .136, 2.72), False)}

CASA, TERRAZA = aca(-.55, -.02), aca(.34, .08)
h = aca.hacia
GUIONES = [
    # la casa se vuelca sobre la terraza
    [cede(.0, CASA, h(1, -.15), .55, (.08, .66), .20), saca(.20, TERRAZA, (.75, .75), (.05, .60), aca(-.1, 0), .16), afloja(.55, aca(-.40, 0, 1.3), 2.4, 1.0), afloja(.85, aca(-.2, 0, 1.9), 2.6, 1.4),
     suelta(1.30, .55), suelta(1.9, .36, .6)],
    # cede el frente: se sienta sobre su propia puerta y el techo se abre en dos
    [cede(.0, CASA, h(-.1, -1), .52, (.08, .66), .16), afloja(.30, aca(-.55, -.2, 1.0), 2.4, 1.1), saca(.55, TERRAZA, (.75, .75), (.05, .60), lejos=.14), afloja(.75, aca(-.55, 0, 2.1), 2.8, 1.2),
     suelta(1.20, .55), suelta(1.8, .36, .6)],
]
BAJA = (.27, [saca(.10, aca(-.55, -.60), .5, (0, .5), aca(-.55, 0)), saca(.25, aca(.75, .1), .45, (0, .5), aca(.3, .1)), saca(.40, aca(-1.08, .1), .45, (0, .5), aca(-.5, .1)),
              saca(.55, aca(-.5, .55), .5, (0, .5), aca(-.5, 0)), suelta(.30, .10, 1.0)])


def ajustar(ed):
    """De dónde viene cada cosa, y qué hace el daño."""
    ed.enteras()
    for p in ed.piezas:
        if p.junta or p.parte and (p.rango in (FALDON, POSTE, VIGA) and p.parte[0] != "techo" or p.parte[0] in ("muros_bajos", "esquinas", "arcadas", "escalones", "pilares", "chimenea", "farol")):
            p.dano = 9.0
        if p.parte and p.parte[0] == "techo" and p.azar < .20 and p.dano > 1 and p.largo < .8:      # algún tablón se suelta
            p.dano = .14 + 2.2 * p.azar
        if p.parte and p.parte[0] == "chimenea" and p.lo.z > 2.35 and p.azar < .35:
            p.dano = .16 + 1.2 * p.azar
        if p.hi.z - p.lo.z > .8:                                                                    # al desarmarla, lo largo cae para el medio
            p.hacia = V((-p.c.x, -p.c.y, 0)).normalized()
    ed.dano_en_orden()


def alrededor(u):
    """Lo que hay en el terreno mientras se construye. Las banderas de las esquinas las pone el juego."""
    u.traza(2.94, banderas=False, turno=(0, .014), hasta=.110, grueso=2.2)
    u.tierra([(1.48, -.90, .14), (-1.46, .55, .14), (.15, 1.42, .14), (1.42, .85, .13), (-1.44, -.55, .13)], turno=(.010, .035), hasta=(.10, .22))
    u.pila_piedra(-1.32, -1.34, .15, (.08, .36), filas=(4, 2, 2))
    u.pila_piedra(1.30, 1.32, -.4, (.12, .56), filas=(3, 2, 2), reg="mampo")
    u.pila_madera(-1.28, 1.36, .10, (.28, .48), largo=.55, filas=(4, 2), turno=.035)
    u.pila_madera(1.20, -1.36, .05, (.46, .68), filas=(4, 4), turno=.240, tablas=True)
    u.caballetes(.35, -1.36, .20, turno=.250, sale=.700)
    u.herramientas(-.62, -1.38, .4, turno=.045, sale=.800)
    c = aca(-.55, -.02)
    u.andamio((c.x, c.y, 1.0, 1.08), 1.75, [("frente_alto", 0), ("costados", 0), ("muros_bajos", 0)], "SO", sep=.22, giro=aca.giro, sale=.700, salvo=lambda p: p.turno > .69)
