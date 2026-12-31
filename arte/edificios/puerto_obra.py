"""La obra y el derrumbe del puerto: qué se arma primero, qué hay alrededor y qué cede cuando cae. La usan también los de las diez etnias.

Lo general está en arte/armado/ (docs/obra-y-derrumbe.md; qué es cada nombre, en armado/taller.py, clase Obras). Lo corre puerto.py. Todo se hace desde la
orilla, que está al norte, y avanza hacia la boca: primero se clavan los pilotes de madera, de a uno y mar adentro; entre ellos sube la piedra del muelle,
la torre se levanta en el medio con su andamio parado en el agua, y las piedras vienen en una balsa. Al caer, todo se va al fondo: PISO es el pie de los
muros, y AGUA, donde salpica. Vale igual girado para los cuatro lados.
Todo va por nombres de funciones y por lugar, nunca por número de pieza. GPL-3.0-or-later. Parte de 7k-moderno.
"""
from armado.guion import afloja, cede, saca, suelta
from armado.piezas import CAE, FALDON, POSTE, V, VIGA

PARTES = ("muelle", "rampa", "postes_de_tierra", "pilar_del_fuego", "torre", "carga", "rocas")
JUNTAS = ("bote", "brasero", "barril", "cajon", "saco")
PISO, AGUA = -.87, -.12

PLAN = {
    "rocas": (.020, .050), "rampa": (.045, .090), "muelle": (.080, .580), "postes_de_tierra": (.230, .280), "torre": (.280, .720), "pilar_del_fuego": (.560, .700),
    "brasero": (.740, .770), "carga": (.780, .880), "bote": (.900, .902), "*": (.800, .900),
}

# De dónde sale el humo cuando está dañado: la torre y los dos muelles
FOCOS = [(0, -.36, .86, 1.0), (-1.235, .25, .36, .9), (1.235, -.45, .36, .9)]
CORRAL = (1.52, 1.52)
FORRO = True
LOSA, MENUDO, DURA = .60, 3.5e-3, 3.4
SIN_REVES_LEJOS = ("muelle", "torre")
SIN_REVES = ("pilar_del_fuego", "carga", "postes_de_tierra")
TORRE, LADO, ATRAS = (0, -.07), 1.235, 1.075      # como en puerto.py, con el norte para arriba

hondo = (-.20, .20)
GUIONES = [
    # la torre se vuelca hacia la boca, y los muelles se van al agua desde la punta
    [cede(.0, TORRE, (.12, -1), .44, (-.15, .32), .16), saca(.25, (LADO, -.75), (.35, .45), hondo, (LADO - .3, -.75), .12), saca(.45, (-LADO, -.45), (.35, .45), hondo, (-LADO + .3, -.45), .12), saca(.60, (LADO, .15), (.35, .45), hondo, (LADO - .3, .15), .12),
     afloja(.55, (*TORRE, .65), 2.6, .8), saca(.75, (-LADO, .45), (.35, .45), hondo, (-LADO + .3, .45), .12), saca(.90, (0, ATRAS), (.6, .35), hondo, (0, ATRAS - .3), .12), suelta(.90, -.05, .9), suelta(1.6, -.60, .8)],
    # cede el lado de tierra: la torre cae para el fondo del muelle, y lo último en irse son los braseros
    [saca(.0, (-.5, ATRAS), (.6, .35), hondo, (-.5, ATRAS - .3), .12), cede(.10, TORRE, (-.35, 1), .44, (-.15, .32), .16), saca(.35, (.6, ATRAS), (.6, .35), hondo, (.6, ATRAS - .3), .12), saca(.50, (-LADO, .30), (.35, .45), hondo, (-LADO + .3, .30), .12),
     afloja(.60, (*TORRE, .65), 2.6, .8), saca(.70, (LADO, .10), (.35, .45), hondo, (LADO - .3, .10), .12), saca(.90, (-LADO, -.65), (.35, .45), hondo, (-LADO + .3, -.65), .12), suelta(1.0, -.05, .9), suelta(1.7, -.60, .8)],
]
BAJA = (.27, [saca(.10, (LADO, .6), (.4, .6), (-.6, .35), (LADO - .3, .6), .14), saca(.30, (-LADO, .6), (.4, .6), (-.6, .35), (-LADO + .3, .6), .14), saca(.45, (0, ATRAS), (.8, .4), (-.6, .35), (0, ATRAS - .3), .14), suelta(.30, -.60, 1.0)])


def mar_adentro(y):
    """De 0, en la orilla, a 1, en la boca."""
    return max(0.0, min(1.0, (1.30 - y) / 2.60))


def turnos(ed):
    """El muelle avanza desde tierra: en cada lugar, del agua para arriba."""
    a, b = PLAN["muelle"]
    for p in ed.piezas:
        if p.parte and p.parte[0] == "muelle":
            p.turno = a + (b - a) * (.80 * mar_adentro(p.c.y) + .20 * max(0, min(1, (p.lo.z + .85) / 1.25))) + .004 * p.azar
    ed.apoyar()


def ajustar(ed):
    """De dónde viene cada cosa, y qué hace el daño."""
    ed.enteras()
    for p in ed.piezas:
        if p.junta or p.parte and (p.rango in (FALDON, POSTE, VIGA) or p.parte[0] in ("rampa", "postes_de_tierra", "pilar_del_fuego", "rocas") or p.hi.z < .20):
            p.dano = 9.0
        if p.junta == "bote":                   # llega remando desde la boca
            p.desde, p.giro = V((0, -.45, 0)), V((0, 0, .3))
        if p.hi.z < .02 and p.parte and p.parte[0] in ("muelle", "torre", "pilar_del_fuego"):      # lo de abajo del agua baja derecho a su lugar
            p.desde, p.giro = V((0, 0, .22)), V((0, 0, 0))
    ed.dano_en_orden()


def alrededor(u):
    """Lo que hay en el agua mientras se construye: los pilotes, la pasarela, la balsa de las piedras y el andamio de la torre. Las banderas las pone el juego."""
    m, r = u.m, u.r

    def pilote(x, y, sale):
        t = .012 + .40 * mar_adentro(y)
        a, b = V((x, y, -.80)), V((x + r.uniform(-.015, .015), y + r.uniform(-.015, .015), .43 + r.uniform(-.03, .05)))
        u.pieza(lambda: m.tubo(a, b, .030, .027, 7, tono=r.uniform(.80, 1.05)), t, sale, CAE, (0, 0, .35), (0, 0, 0), .8, pivote=a, hacia=(0, 1, 0))
        u.pieza(lambda: m.tubo(b - V((0, 0, .10)), b - V((0, 0, .05)), .034, n=7, reg="soga", tono=1.6, caps=(False, False)), t + .012, sale, CAE, (0, 0, .2), (0, 0, 0), .4)
        return b, t

    def pasarela(q, sale):
        for (a, ta), (b, tb) in zip(q, q[1:]):
            z = V((0, 0, .065))
            u.pieza(lambda: m.viga(a - z, b - z, .034, .030, tono=r.uniform(.9, 1.2), bisel=.15), max(ta, tb) + .014, sale, CAE, (0, 0, .2), (0, 0, .15), .55)
    # las dos hileras largas, del lado de adentro, y la del fondo
    for s in (-1, 1):
        q = [pilote(s * (LADO - .24), y, .905 - .02 * k) for k, y in enumerate((.72, .30, -.12, -.54, -.84))]
        pasarela(q, .880)
    pasarela([pilote(x, ATRAS - .235, .900) for x in (-.78, -.40, .40, .78)], .875)
    # la balsa, entre la torre y la boca
    c = V((-.42, -.78, AGUA))
    for k in range(6):
        y = c.y + (k - 2.5) * .062
        u.pieza(lambda: m.tubo(V((c.x - .24, y, AGUA + .008)), V((c.x + .24 + r.uniform(-.02, .02), y, AGUA + .008)), .032, .030, 7, tono=r.uniform(.85, 1.1)), .055, .800, CAE, (0, -.4, 0), (0, 0, 0), .9, pivote=c)
    for x in (-.15, .15):
        u.pieza(lambda: m.viga(V((c.x + x, c.y - .19, AGUA + .050)), V((c.x + x, c.y + .19, AGUA + .050)), .030, .022, tono=.9, bisel=.12), .056, .800, CAE, (0, -.4, 0), (0, 0, 0), .9, pivote=c)
    for k in range(10):
        i, j, z = (k % 6) % 3, (k % 6) // 3, k // 6
        q = V((c.x + (i - 1) * .13 + .06 * z, c.y + (j - .5) * .12, AGUA + .100 + .078 * z))
        u.pieza(lambda: m.bloque(q, (.118, .098, .076), "sillar", .012, r.uniform(-.08, .08), jit=.005, tono=r.uniform(.95, 1.2)), .062 + .002 * k, .640 - .050 * k, CAE, (0, 0, .25), (0, 0, .2), .5, mat="piedra")
    u.andamio((*TORRE, .92, .92), 1.10, ("torre", 0), "EO", nivel=.62, sep=.13, piso=-.28, sale=.760, salvo=lambda p: p.turno > .75)
