"""La obra y el derrumbe de la torre de la ciencia: qué se arma primero, qué hay alrededor y qué cede cuando cae. La usan también las de las diez etnias.

Lo general está en arte/armado/ (docs/obra-y-derrumbe.md; qué es cada nombre, en armado/taller.py, clase Obras). Lo corre torre.py. Mide 2 x 3 y está parada
en la mitad del sur: cuando se vuelca, es para el fondo, a lo largo, y la otra vez se sienta sobre sus escalones. Se levanta por hiladas, en redondo; la
esfera sube cuando el remate está puesto, y los aros bajan a su eje y recién giran cuando se termina.
Todo va por nombres de funciones y por lugar, nunca por número de pieza. GPL-3.0-or-later. Parte de 7k-moderno.
"""
from armado.guion import afloja, cede, saca, suelta
from armado.piezas import V

EJE = (-.03, -.66)                                     # el de torre.py
PARTES = ("escalinata", "muro_bajo", "puerta", "columnata", "cornisa_baja", "faldon", "tambor", "cortinas", "cornisa_alta", "remate", "pie_de_la_esfera", "alfombra", "alrededor")
JUNTAS = ("esfera", "cajon", "barril", "aro", "yuyo")

PLAN = {
    "escalinata": (.040, .140), "muro_bajo": (.130, .300), "puerta": (.140, .270), "columnata": (.200, .350), "cornisa_baja": (.350, .440), "faldon": (.440, .500),
    "tambor": (.480, .620), "cornisa_alta": (.620, .680), "remate": (.710, .780), "pie_de_la_esfera": (.780, .805), "esfera": (.815, .820),
    "cortinas": (.850, .865), "alfombra": (.870, .880), "alrededor": (.870, .930), "*": (.840, .900),
}

# De dónde sale el humo cuando está dañada: el borde del remate, una ventana del tambor y el lado del fondo
FOCOS = [(-.20, -.84, 2.12, 1.0), (.02, -1.20, 1.54, .9), (.18, -.50, 2.12, .8)]
CORRAL = (1.20, 1.68)
FORRO = True
LOSA, MENUDO, DURA = .60, 1.5e-3, 3.8
SIN_REVES = ("escalinata", "alfombra", "cornisa_alta")
SIN_REVES_LEJOS = ("remate", "cornisa_baja", "pie_de_la_esfera", "puerta")
# los aros giran en su propio nodo: bajan a la esfera y se caen con ella
PRENDIDOS = {"Banderin": ((.800, -.300, 1.200), True), "gira_y_anillos": ((*EJE, 2.92), "entero")}

GUIONES = [
    # se vuelca para el fondo, a lo largo de la huella, y se quiebra en el tambor
    [cede(.0, EJE, (.05, 1), .52, (.28, .95), .18), afloja(.70, (*EJE, 1.50), 2.6, .9), afloja(.95, (*EJE, 2.3), 2.8, 1.2), suelta(1.30, .52), suelta(1.90, .36, .6)],
    # se sienta: cede el piso de abajo y todo baja derecho sobre los escalones
    [saca(.0, EJE, 1.15, (.32, .95), lejos=.08), afloja(.12, (*EJE, .80), 2.2, .8), afloja(.55, (*EJE, 1.60), 2.4, .9), afloja(.90, (*EJE, 2.4), 2.6, 1.0), suelta(1.30, .52), suelta(1.90, .36, .6)],
]
BAJA = (.27, [cede(.10, EJE, (-1, .3), .55, (.05, .9), .20), cede(.35, EJE, (1, .2), .55, (.05, .9), .20), cede(.55, EJE, (0, -1), .55, (.05, .9), .16), suelta(.35, .16, 1.0)])


def turnos(ed):
    """El faldón de arriba, el que cierra contra el remate, va con su piso."""
    for p in ed.piezas:
        if p.parte and p.parte[0] == "faldon" and p.c.z > 1.75:
            p.turno += .220
    ed.apoyar()


def ajustar(ed):
    """De dónde viene cada cosa, y qué hace el daño."""
    ed.enteras()
    for p in ed.piezas:
        if p.junta or p.parte and p.parte[0] in ("escalinata", "muro_bajo", "columnata", "puerta", "pie_de_la_esfera", "alfombra"):
            p.dano = 9.0
        if p.parte and p.parte[0] in ("faldon", "cornisa_alta") and p.azar < .28:                  # lajas de los faldones
            p.dano = .14 + 1.5 * p.azar
        if p.hi.z - p.lo.z > .7:
            p.hacia = V((0, 1, 0))
    ed.dano_en_orden()


def alrededor(u):
    """Lo que hay en el terreno mientras se construye. Las banderas de las esquinas las pone el juego."""
    u.traza((1.94, 2.94), banderas=False, turno=(0, .014), hasta=.110, grueso=2.2)
    u.tierra([(.72, .55, .15), (-.70, .75, .14), (.30, 1.25, .14)], turno=(.010, .035), hasta=(.12, .24))
    u.pila_piedra(-.62, 1.18, .10, (.08, .56), filas=(4, 2, 3))
    u.pila_piedra(.66, .98, -.3, (.10, .66), filas=(3, 2, 2), reg="mampo")
    u.pila_madera(.05, .72, .05, (.14, .44), filas=(4, 2), turno=.035)
    u.caballetes(-.55, .52, .30, turno=.060, sale=.640)
    u.herramientas(.62, .42, .4, turno=.045, sale=.840)
    u.andamio((*EJE, 1.12, 1.12), 2.05, [("muro_bajo", 0), ("tambor", 0), ("columnata", 0)], "NE", nivel=.65, paso=.60, sep=.36, sale=.740, salvo=lambda p: p.turno > .73)
