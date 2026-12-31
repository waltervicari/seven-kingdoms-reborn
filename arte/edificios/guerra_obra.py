"""La obra y el derrumbe de la fábrica de guerra: qué se arma primero, qué hay alrededor y qué cede cuando cae. La usan también las de las diez etnias.

Lo general está en arte/armado/ (docs/obra-y-derrumbe.md; qué es cada nombre, en armado/taller.py, clase Obras). Lo corre guerra.py. El edificio se modela
derecho y queda girado -20 grados: aca() lleva un punto suyo al mapa. Primero los cuatro hornos, los de atrás antes: el pie de piedra, la jaula de hierro,
las polleras de escamas, el anillo y el cucurucho; entre ellos crece el cuerpo de tablas, piso por piso, y lo último son los cuernos.
Todo va por nombres de funciones y por lugar, nunca por número de pieza ni de torre. GPL-3.0-or-later. Parte de 7k-moderno.
"""
from armado.guion import afloja, cede, girado, saca, suelta
from armado.piezas import FALDON, POSTE, V, VIGA

aca = girado(-20, (.02, -.16))                         # GIRO y LUGAR de guerra.py

PARTES = ("pie_de_torre", "jaula", "polleras", "anillo", "cucurucho", "zocalo", "nave", "techo_nave", "piso_alto", "techo_alto", "ventana_larga", "casita_este", "casilla",
          "cuernos", "porche", "porton", "carbonera", "ruedas", "taller_al_frente", "al_pie")
JUNTAS = ("rama", "rueda_maciza", "barril", "cajon", "yuyo")

DE_TORRE = ("pie_de_torre", "jaula", "polleras", "anillo", "cucurucho")
PLAN = {
    "zocalo": (.035, .080), "pie_de_torre": (.060, .110), "jaula": (.115, .230), "polleras": (.235, .550), "anillo": (.545, .620), "cucurucho": (.620, .720),
    "nave": (.080, .260), "porche": (.270, .390), "techo_nave": (.300, .420), "piso_alto": (.330, .460), "porton": (.390, .420), "ventana_larga": (.460, .500),
    "casita_este": (.440, .550), "techo_alto": (.500, .620), "casilla": (.610, .710), "cuernos": (.745, .790),
    "carbonera": (.800, .850), "ruedas": (.830, .870), "taller_al_frente": (.860, .890), "al_pie": (.870, .930), "*": (.840, .900),
}

# De dónde sale el humo cuando está dañada: la cumbrera, el alero de la nave y el costado del oeste
FOCOS = [(-.39, -.04, 1.78, 1.0), (.19, -.57, 1.00, .9), (-.49, -.62, 1.15, .8)]
CORRAL = (1.72, 1.80)
FORRO = True
LOSA, MENUDO, DURA = .60, 3.4e-3, 3.6
SIN_REVES_LEJOS = ("jaula",)
SIN_REVES = ("polleras", "cucurucho")
PRENDIDOS = {"Banderin": ((.984, -.085, 2.55), True)}

OESTE, SUR, ESTE, NORTE, MEDIO = aca(-.90, -.42), aca(.69, -.42), aca(.88, .40), aca(-.99, .42), aca(-.05, .10)      # los cuatro hornos, como en TORRES, y la nave
h = aca.hacia
GUIONES = [
    # los dos hornos altos se vuelcan sobre la nave, que se abre para adelante
    [cede(.0, NORTE, h(1, -.25), .30, (.05, .60)), cede(.25, ESTE, h(-1, -.35), .30, (.05, .60)), saca(.35, aca(-.05, -.30), (.9, .35), (.10, .60), aca(-.05, .2), .16), cede(.60, OESTE, h(.8, .6), .25, (.05, .50)),
     cede(.80, SUR, h(-.8, .6), .25, (.05, .50)), afloja(.65, (*NORTE.xy, 1.9), 2.6, .9), afloja(.90, (*ESTE.xy, 2.0), 2.6, .9), afloja(1.05, (*MEDIO.xy, 1.6), 2.6, 1.3), suelta(1.40, .60), suelta(2.0, .38, .6)],
    # se hunde la nave al medio, con la casilla y los cuernos, y los hornos caen a lo largo del frente y del fondo
    [saca(.0, MEDIO, (.95, .75), (.08, .70), lejos=.16), afloja(.15, (*MEDIO.xy, 1.2), 2.4, 1.2), cede(.35, ESTE, h(-.5, 1), .30, (.05, .60), .18), cede(.50, OESTE, h(1, -.3), .25, (.05, .50), .18),
     cede(.70, NORTE, h(.4, -1), .30, (.05, .60), .18), cede(.85, SUR, h(-1, -.2), .25, (.05, .50), .18), afloja(1.05, (*ESTE.xy, 2.0), 2.6, .9), afloja(1.25, (*NORTE.xy, 1.9), 2.6, .9), suelta(1.45, .60), suelta(2.0, .38, .6)],
]
BAJA = (.28, [cede(.10, NORTE, h(-.3, 1), .25, (.02, .5)), cede(.25, SUR, h(.4, -1), .25, (.02, .5)), saca(.35, aca(0, -.42), (.8, .3), (.0, .7), aca(0, 0)), cede(.45, ESTE, h(1, .2), .25, (.02, .5)),
              cede(.60, OESTE, h(-1, -.2), .25, (.02, .5)), suelta(.35, .10, 1.0)])


def turnos(ed):
    """Los hornos, de a uno: los de atrás van adelantados y los del frente, atrasados. Cada pieza es del que tiene más cerca."""
    corre = ((NORTE, -.030), (ESTE, -.012), (OESTE, .008), (SUR, .026))
    for p in ed.piezas:
        if p.parte and p.parte[0] in DE_TORRE:
            p.turno += min(corre, key=lambda q: (q[0].xy - p.c.xy).length)[1]
    ed.apoyar()


def ajustar(ed):
    """De dónde viene cada cosa, y qué hace el daño."""
    ed.enteras()
    for p in ed.piezas:
        if p.junta or p.parte and (p.rango in (FALDON, POSTE, VIGA) or p.parte[0] in ("pie_de_torre", "jaula", "zocalo", "cuernos", "porton")):
            p.dano = 9.0
        if p.parte and p.parte[0] == "polleras" and p.azar < .10 and p.c.z > .9:                  # escamas que se vuelan
            p.dano = .12 + 5.5 * p.azar
        if p.hi.z - p.lo.z > .8:                                                                  # al desarmarla, lo largo cae para el medio
            p.hacia = V((-p.c.x, -p.c.y, 0)).normalized()
    ed.dano_en_orden()


def alrededor(u):
    """Lo que hay en el terreno mientras se construye. Las banderas de las esquinas las pone el juego."""
    u.traza(2.94, banderas=False, turno=(0, .014), hasta=.110, grueso=2.2)
    u.tierra([(1.48, -.95, .14), (-1.48, -.60, .14), (-.30, 1.42, .14), (.55, -1.46, .13), (1.46, .95, .14), (-1.42, .95, .13)], turno=(.010, .035), hasta=(.10, .22))
    u.pila_piedra(-1.32, -1.34, .15, (.06, .34), filas=(4, 2, 2), reg="mampo")
    u.pila_madera(1.18, -1.36, -.10, (.12, .40), largo=.55, filas=(4, 3), turno=.035)
    u.pila_madera(-1.30, 1.36, .10, (.42, .68), filas=(4, 4), turno=.240, tablas=True)
    u.caballetes(.10, -1.36, -.30, turno=.080, sale=.780)
    u.herramientas(-.62, -1.38, .4, turno=.045, sale=.780)
    c = aca(0, .02)
    u.andamio((c.x, c.y, 1.0, .88), 1.75, ("piso_alto", 0), "SN", sep=.20, giro=aca.giro, sale=.600, salvo=lambda p: p.turno > .56)
