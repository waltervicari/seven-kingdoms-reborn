"""La obra y el derrumbe de la fábrica: qué se arma primero, qué hay alrededor y qué cede cuando cae. La usan también las de las diez etnias.

Lo general está en arte/armado/ (docs/obra-y-derrumbe.md; qué es cada nombre, en armado/taller.py, clase Obras). Lo corre fabrica.py. El taller se modela
derecho y queda girado 24 grados: aca() lleva un punto suyo al mapa. Primero los muros de atrás y la torre, por hiladas; después el frente con las dos
chimeneas, las alas, el techo grande, el horno; la rueda dentada baja a sus apoyos cuando el patio todavía está abierto, y al final entran las herramientas.
Todo va por nombres de funciones y por lugar, nunca por número de pieza: cada etnia corta sus muros a su manera. GPL-3.0-or-later. Parte de 7k-moderno.
"""
from armado.guion import afloja, cede, girado, saca, suelta, voltea
from armado.piezas import FALDON, POSTE, V, VIGA

aca = girado(24, (.09, -.10))                          # GIRO y LUGAR de fabrica.py

PARTES = ("muro_frente", "muro_oeste", "muros_de_atras", "cornisa", "ventanas", "puerta", "chimenea_oeste", "chimenea_este", "torre", "armazon_del_techo", "techo_grande",
          "ala_oeste", "techo_oeste", "ala_este", "techo_este", "piso_del_patio", "apoyos_de_la_rueda", "artesa", "fragua", "fuelle", "pluma", "moldes", "horno", "alero",
          "mastiles", "carbon", "yunque", "lingotes", "umbral", "lenera", "al_pie")
JUNTAS = ("barril", "cajon", "yuyo")

PLAN = {
    "piso_del_patio": (.030, .050), "muros_de_atras": (.045, .270), "torre": (.055, .470), "muro_oeste": (.070, .260), "muro_frente": (.110, .280),
    "chimenea_oeste": (.130, .600), "chimenea_este": (.150, .560), "ventanas": (.180, .290), "puerta": (.150, .300), "cornisa": (.290, .400),
    "ala_este": (.250, .420), "ala_oeste": (.270, .430), "apoyos_de_la_rueda": (.300, .360), "artesa": (.360, .400), "fragua": (.420, .540),
    "armazon_del_techo": (.480, .540), "techo_oeste": (.450, .560), "techo_este": (.470, .600), "techo_grande": (.545, .720), "horno": (.440, .620), "alero": (.600, .700),
    "umbral": (.700, .720), "pluma": (.720, .760), "fuelle": (.750, .780), "moldes": (.770, .800), "mastiles": (.780, .820), "lenera": (.800, .840), "yunque": (.820, .845),
    "carbon": (.830, .860), "lingotes": (.850, .880), "al_pie": (.870, .930), "*": (.840, .900),
}

# De dónde sale el humo cuando está dañada: el techo grande, el del ala de la fragua y el del carbón
FOCOS = [(-.10, .20, 2.25, 1.0), (.72, .62, 1.45, .9), (-.78, .05, 1.30, .8)]
CORRAL = (1.72, 1.82)
FORRO = True
LOSA, MENUDO, DURA = .70, (4e-3, (.42, .30)), 3.2
SIN_REVES_LEJOS = ("chimenea_oeste", "chimenea_este", "torre")
SIN_REVES = ("piso_del_patio", "al_pie", "horno", "carbon", "techo_este", "techo_grande", "alero", "cornisa")
# la rueda gira en su propio nodo: baja a los apoyos y se cae con ellos
PRENDIDOS = {"gira_z_rueda": (tuple(aca(.02, -.33, .82)), "entero")}

TORRE, OESTE, ESTE = aca(-.03, .49), aca(-.91, -.775), aca(.93, -.775)
MASTIL_OESTE, MASTIL_ESTE = aca(-.905, .69), aca(.595, .78)
h = aca.hacia
GUIONES = [
    # la torre se vuelca sobre el patio y arrastra las alas; las chimeneas se quiebran hacia adentro
    [cede(.0, TORRE, h(-.15, -1), .42, (.10, .70), .20), cede(.30, OESTE, h(.55, 1), .24, (.12, .60), .16), cede(.55, ESTE, h(-1, .55), .24, (.12, .60), .16),
     afloja(.60, aca(-.03, .15, 1.6), 2.4, 1.0), afloja(.95, (*OESTE.xy, 1.7), 2.6, .8), afloja(1.15, (*ESTE.xy, 1.5), 2.6, .8), voltea(.75, "mastiles", MASTIL_ESTE, h(-.5, -1)), voltea(1.0, "mastiles", MASTIL_OESTE, h(1, -.4)), suelta(1.35, .62), suelta(1.95, .40, .6)],
    # se sienta: cede el medio, el techo grande baja entero sobre la fragua y las chimeneas caen una para cada fondo
    [saca(.0, TORRE, (.62, .56), (.10, .60), lejos=.14), afloja(.10, (*TORRE.xy, .5), 2.2, 1.3), cede(.20, ESTE, h(-.25, 1), .24, (.12, .60), .16), cede(.45, OESTE, h(1, .25), .24, (.12, .60), .16),
     afloja(.85, (*ESTE.xy, 1.5), 2.6, .8), afloja(1.10, (*OESTE.xy, 1.7), 2.6, .8), suelta(1.30, .62), suelta(1.90, .40, .6)],
]
# La obra recién empezada: el muro se cae por tramos
BAJA = (.28, [saca(.10, aca(-.4, -.80), .5, (0, .30), aca(-.4, -.4), .24), saca(.25, aca(1.08, .3), .5, (0, .5), aca(.6, .3), .24), saca(.40, aca(-1.03, .3), .5, (0, .5), aca(-.6, .3), .24),
              saca(.55, aca(0, .80), .5, (0, .5), aca(0, .3), .24), suelta(.30, .10, 1.0)])


def ajustar(ed):
    """De dónde viene cada cosa, y qué hace el daño."""
    ed.enteras()
    for p in ed.piezas:
        if not p.parte:
            continue
        if p.rango in (FALDON, POSTE, VIGA) or p.parte[0] in ("muro_frente", "muro_oeste", "muros_de_atras", "horno", "pluma", "apoyos_de_la_rueda", "chimenea_oeste", "chimenea_este", "armazon_del_techo"):
            p.dano = 9.0
        if p.parte[0] in ("chimenea_oeste", "chimenea_este") and p.hi.z > 2.05 and p.hi.z - p.lo.z < .6 and p.azar < .30:      # a las chimeneas se les cae parte de la boca
            p.dano = .16 + 1.3 * p.azar
        if p.parte[0] in ("mastiles", "pluma") and p.hi.z - p.lo.z > .8:                             # al desarmarla, lo largo cae para el medio
            p.hacia = V((-p.c.x, -p.c.y, 0)).normalized()
    ed.dano_en_orden()


def alrededor(u):
    """Lo que hay en el terreno mientras se construye. Las banderas de las esquinas las pone el juego."""
    u.traza(2.94, banderas=False, turno=(0, .014), hasta=.110, grueso=2.2)
    u.tierra([(1.50, -.70, .14), (-.45, -1.45, .14), (.75, -1.42, .13), (-1.45, 1.05, .14), (.95, 1.40, .14), (1.42, .75, .13)], turno=(.010, .035), hasta=(.12, .24))
    u.pila_piedra(-1.30, -1.32, .15, (.10, .48), filas=(4, 2, 3))
    u.pila_piedra(1.36, -1.28, -.5, (.10, .42), filas=(3, 2, 2), reg="mampo")
    u.pila_madera(-1.38, 1.36, .10, (.28, .54), largo=.55, filas=(4, 2), turno=.040)
    u.pila_madera(.28, -1.36, .42, (.46, .70), filas=(4, 3), turno=.300, tablas=True)
    u.caballetes(-.42, -1.32, .40, turno=.310, sale=.700)
    u.herramientas(.98, -1.36, .4, turno=.040, sale=.800)
    c = aca(-.03, .485)
    u.andamio((c.x, c.y, .78, .73), 2.05, ("torre", 0), "N", nivel=.60, paso=.50, sep=.19, giro=aca.giro, sale=.545, salvo=lambda p: p.turno > .54)
