"""La obra y el derrumbe del fuerte maya: qué se arma primero, qué hay alrededor y qué cede cuando cae.

Lo general está en arte/armado/ (docs/obra-y-derrumbe.md; qué es cada nombre, en armado/taller.py, clase Obras). Lo corre fuerte.py. x al este, y al norte, z
arriba, en casilleros desde el centro. El fuerte se modela derecho y queda girado: aca() lleva un punto del fuerte derecho al mapa.
Sin grúa ni rueda, que no usaban: andamios de palos atados, las piedras a hombro, y las armas gigantes, paradas entre varios desde donde esperan acostadas.
Primero la plataforma, el muro y los cuerpos de la pirámide; después la escalinata, el templete y su crestería, el portón, la empalizada y los techos
de palma; al final las armas, las mantas y la bandera. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

from armado.piezas import ALZA, CAE, FALDON, POSTE, TECHO, TRAE, V

G = math.radians(-12)


def aca(u, v, z=0.0):
    return V((u * math.cos(G) - v * math.sin(G), u * math.sin(G) + v * math.cos(G), z))


PARTES = ("plataforma", "muralla", "almenas", "empalizada", "portada", "hojas", "postes_porton", "basamento", "bordes", "escalinata", "mascarones", "templete", "cresteria",
          "guardia", "techo_guardia", "mirador", "sombra", "armas", "franja_del_reino", "escudos", "afuera", "pie_del_muro", "matas", "asta")
JUNTAS = ("garrote", "macuahuitl", "lanza", "escudo", "incensario", "olla", "canasto", "lena", "yuyo", "olla_punta", "collar")

PLAN = {
    "plataforma": (.030, .100), "muralla": (.085, .310), "almenas": (.315, .360), "empalizada": (.370, .500),
    "basamento": (.110, .410), "bordes": (.330, .440), "escalinata": (.300, .470), "mascarones": (.440, .470), "templete": (.450, .580), "cresteria": (.575, .660),
    "portada": (.230, .440), "hojas": (.690, .720), "guardia": (.400, .500), "techo_guardia": (.500, .600),
    "mirador": (.500, .620, {TECHO: (.620, .700)}), "sombra": (.640, .690),
    "armas": (.700, .880), "postes_porton": (.840, .870), "franja_del_reino": (.885, .900), "escudos": (.880, .910), "asta": (.950, .956),
    "*": (.890, .945),
}

# De dónde sale el humo cuando está dañado: los dos techos de palma y la sombra de mantas
FOCOS = [(-.73, -.45, .95, 1.0), (.76, -.02, 1.42, 1.0), (-.68, .41, .98, .8)]
CORRAL = (1.75, 1.85)
MURO = ("muralla", "plataforma")
TORRE = aca(-.04, .29)


def afloja(cuando, p, velocidad=2.2, alcance=1.0, hasta=.05, salvo=MURO):
    return cuando, "afloja", dict(donde=tuple(p), velocidad=velocidad, hasta=hasta, alcance=alcance, salvo=salvo)


def saca(cuando, u0, u1, v0, v1, z, desde, lejos=.24):
    """Le saca el pie a lo que está entre esas líneas, para el lado contrario de 'desde'."""
    e = [aca(u, v) for u in (u0, u1) for v in (v0, v1)]
    return cuando, "revienta", dict(caja=((min(p.x for p in e), min(p.y for p in e), z[0]), (max(p.x for p in e), max(p.y for p in e), z[1])), desde=tuple(aca(*desde)), lejos=lejos)


PIES = (-.62, -.38, -.12, .12, .38, .64, .86)      # las armas, de sur a norte: fuerte.ARMAS


def armas(orden, desde=.0, cada=.10):
    """Una detrás de la otra, para adentro: para afuera caerían sobre el vecino."""
    r = []
    for k, i in enumerate(orden):
        q, h = aca(-1.305, PIES[i]), aca(1, (.10, .0, .05, -.10, -.25, -.35, -.45)[i])
        r.append((desde + cada * k, "voltea", dict(parte="armas", donde=(q.x, q.y), hacia=(h.x, h.y), dura=.7, angulo=.32)))
    return r


def _postes(a, b):
    h, i = aca(.9, .25), aca(-.95, .10)
    p, q = aca(-.245, -1.345), aca(.835, -1.345)
    return [(a, "voltea", dict(parte="postes_porton", donde=(p.x, p.y), hacia=(-h.x, -h.y + .5), dura=.6, angulo=.36)), (b, "voltea", dict(parte="postes_porton", donde=(q.x, q.y), hacia=(i.x, i.y), dura=.7, angulo=.45))]


TECHOS = [afloja(.30, aca(-.62, -.59, .5), 2.4, .8), afloja(.45, aca(.73, .20, .5), 2.4, .8), (.62, "afloja", dict(donde=tuple(aca(-1.18, .1, .7)), velocidad=3.0, hasta=.02, alcance=.8))]
FINAL = [(1.25, "suelta", dict(altura=.66, en=.6)), (1.8, "suelta", dict(altura=.42, en=.6, salvo=MURO))]
GUIONES = [
    # el templete se viene abajo por la escalinata, sobre el portón
    [saca(.04, -.50, .42, -.30, .12, (.55, 1.05), (-.04, .60)), saca(.16, -.40, .32, -.12, .20, (1.0, 1.36), (-.04, .60), .18), (.10, "empuja", dict(donde=tuple(aca(-.04, 1.1, 1.8)), fuerza=20, alcance=1.3, dura=.5)),
     afloja(.55, TORRE + V((0, 0, 1.4)), 2.6, 1.6), *armas((0, 6, 2, 4, 1, 5, 3)), *_postes(.35, .55), *TECHOS, *FINAL],
    # se va para atrás, sobre la empalizada
    [saca(.04, -.50, .42, .42, .90, (.10, .90), (-.04, .10)), (.05, "empuja", dict(donde=tuple(aca(-.04, -.55, 1.8)), fuerza=22, alcance=1.4, dura=.5)), afloja(.25, TORRE + V((0, -.2, .6)), 4, .7),
     afloja(.70, TORRE + V((0, .3, 1.2)), 2.8, 1.8), *armas((6, 3, 5, 1, 4, 0, 2)), *_postes(.50, .35), *TECHOS, *FINAL],
    # se sienta sobre su propia huella
    [saca(.05, -.60, .52, -.25, .82, (.10, .60), (-.04, .29), .14), afloja(.14, TORRE + V((0, 0, .5)), 2.8, 2.2, .04), *armas((3, 1, 5, 0, 4, 2, 6)), *_postes(.40, .60), *TECHOS, *FINAL],
]
BAJA = (.30, [saca(.08, -1.35, -.95, -.6, .1, (.10, .40), (0, 0), .28), saca(.25, -.55, -.05, -.35, .1, (.10, .60), (0, .3), .26), saca(.40, .95, 1.35, -.3, .4, (.10, .40), (0, 0), .28),
              saca(.55, -.4, .3, .95, 1.35, (.10, .40), (0, 0), .28), saca(.70, .1, .55, .2, .8, (.10, .60), (-.04, .3), .26), (.30, "suelta", dict(altura=.16, en=1.1))])


def palos(ed):
    """Las siete armas gigantes, de sur a norte."""
    ps = [p for p in ed.piezas if p.parte and p.parte[0] == "armas" and p.junta in ("garrote", "macuahuitl", "lanza")]
    r = {min(range(7), key=lambda i: (aca(-1.305, PIES[i]) - V((_pie(ed, p).x, _pie(ed, p).y, 0))).length): p for p in ps}
    assert len(ps) == len(r) == 7, len(ps)
    return r


def _pie(ed, p):
    q = [ed.m.P[i] for i in p.ids if ed.m.P[i].z < p.lo.z + .08]
    return sum(q, V((0, 0, 0))) / len(q)


CADA = .0225


def turnos(ed):
    """Las armas, de a una y de norte a sur; las varas que las atan, cuando están las dos que juntan."""
    quien = palos(ed)
    va = lambda i: .700 + CADA * (6 - i)
    for i, p in quien.items():
        p.turno, p.tarda = va(i), .030
    for p in ed.piezas:
        if p.parte and p.parte[0] == "armas" and not p.junta:
            cerca = sorted(quien, key=lambda i: (aca(-1.305, PIES[i]) - V((p.c.x, p.c.y, 0))).length)
            p.turno = va(min(cerca[:2] if p.largo > .2 else cerca[:1])) + .034
    ed.apoyar()


def ajustar(ed):
    """De dónde viene cada cosa, y qué hace el daño."""
    ed.enteras(piso=lambda p: .11 if p.lo.z > .11 else 0.0)
    for i, p in palos(ed).items():
        # espera acostada a lo largo del muro, con la punta al sur y toda adentro de la huella; al pararla, el pie va a su lugar
        pie, k = _pie(ed, p), 6 - i
        punta = max((ed.m.P[j] for j in p.ids), key=lambda q: q.z)
        eje = (punta - pie).normalized()
        largo = (punta - pie).length
        e, a = eje.rotation_difference(aca(0, -1, .01).normalized()).to_axis_angle()
        espera = aca(-1.50 - .10 * (k % 3), min(1.45, largo / 2), .07 + .17 * ((6 - k) // 3))
        p.modo, p.dura, p.espera, p.pivote = ALZA, 1.9, .640 + .004 * i, pie.copy()
        p.giro, p.desde = V(e) * a, espera - V((pie.x, pie.y, 0))
        p.hacia = aca(1, (.10, .0, .05, -.10, -.25, -.35, -.45)[i])
    for p in ed.piezas:
        n = p.parte[0] if p.parte else ""
        if n == "escudos" and p.junta and p.hi.z - p.lo.z > .5:      # el gigante espera apoyado en el muro
            p.modo, p.dura, p.espera, p.desde, p.giro = TRAE, 1.6, .800, aca(-.62, -.04) - V((0, 0, .05)), V((0, 0, 0))
        if p.rango in (FALDON, POSTE) or n in ("muralla", "plataforma", "basamento", "escalinata", "portada", "hojas"):
            p.dano = 9.0
        if n in ("cresteria", "almenas", "bordes") and p.azar < .40:      # lo que en el dibujo del fuerte dañado falta: lo alto de la crestería y alguna almena
            p.dano = .18 + 1.05 * p.azar
        if n == "techo_guardia" and p.azar < .55:                         # y el techo de la guardia, medio quemado
            p.dano = .20 + .75 * p.azar
        if n == "empalizada" and p.junta is None and p.azar > .93:
            p.dano = .45
    ed.dano_en_orden()


def alrededor(u):
    """Lo que hay en el terreno mientras se construye. Las banderas de las esquinas las pone el juego."""
    m, r = u.m, u.r
    u.traza(2.94, banderas=False, turno=(0, .014), hasta=.110, grueso=2.2)
    u.tierra([(*aca(x, y).xy, q) for x, y, q in ((-.75, -1.55, .13), (1.55, -.60, .13), (1.55, .70, .14), (.40, 1.55, .13), (-.70, 1.55, .13))], turno=(.014, .035), hasta=(.10, .20))
    u.pila_piedra(*aca(-.95, -1.58).xy, G, (.10, .42), filas=(4, 1, 2))
    u.pila_piedra(*aca(1.15, -1.55).xy, G + .3, (.12, .56), filas=(3, 2, 2), reg="mampo")
    u.pila_madera(*aca(1.52, .95).xy, G + math.pi / 2, (.36, .60), filas=(4, 2), turno=.050)
    u.caballetes(*aca(.55, -.72).xy, G, turno=.330, sale=.640)
    for k in range(6):                       # las hojas de palma para los techos, en atados
        q = aca(-.62 + .16 * (k % 3), -1.60 + .02 * (k % 2), .035 + .055 * (k // 3))
        d = aca(.02, .15)
        u.pieza(lambda: m.viga(q - d, q + d, .13, .055, reg="palma", tono=r.uniform(.8, 1.1), bisel=.3), .440 + .003 * k, .50 + .034 * (5 - k), CAE, (0, 0, .2), (0, 0, .2), .5, mat="planta")
    c = aca(0, 0)
    u.andamio((c.x, c.y, 2.36, 2.36), .72, [("muralla", 0)], "SE", nivel=.32, paso=.60, sep=.17, giro=G, sale=.350, salvo=lambda p: p.turno > .33)
    u.andamio((TORRE.x, TORRE.y, .98, .92), 1.42, [("basamento", 0)], "OE", nivel=.42, paso=.50, sep=.15, piso=.11, giro=math.radians(-20), sale=.500, salvo=lambda p: p.turno > .49)


TROZO, LOSA = (.36, .24), .42
SIN_REVES = ("techo_guardia", "plataforma")
GRUESO = {"muralla": .10, "basamento": .10, "plataforma": .10, "templete": .07, "*": .06}
