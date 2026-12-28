"""La obra y el derrumbe del fuerte normando: qué se arma primero, dónde van los andamios y qué cede cuando cae.

Lo general está en arte/armado/ (y explicado en docs/obra-y-derrumbe.md; qué es cada nombre de acá, en armado/taller.py, clase Obras). Acá sólo está lo
propio de este edificio. Lo corre fuerte.py. x al este, y al norte, z arriba, en casilleros desde el centro. La cámara mira desde el sur.

Cómo se levantaba un castillo hacia el 1050, contado en orden: el replanteo con estacas y soga; la zanja; el cimiento; el muro por hiladas, con su andamio;
la torre y su grúa; el portón, con el arco sobre una cimbra; las casetas, postes, vigas, tablas y techo; las armas gigantes, izadas de a una; las hojas,
los escudos, las telas y la bandera. En una partida, con un constructor, son 400 pasos: 33 segundos a velocidad normal, así que un centésimo de avance es
un tercio de segundo.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

from armado.piezas import ALZA, CAE, CRECE, FALDON, POSTE, TECHO, TRAE, V
from armado.utileria import QUEDA

PARTES = ("muralla", "coronamiento", "pie_del_muro", "remiendo", "patio_y_mota", "pie_torre", "muros_torre", "esquinas_torre", "parapeto_torre", "puntales_torre",
          "tapa_torre", "balcones", "estandartes", "escalera_torre", "caseta", "arco_porton", "hojas", "postes_porton", "armas", "franja_del_reino", "escudos_guardia",
          "patio", "lenera", "barriles", "umbral", "asta")
JUNTAS = ("lanza", "hacha_gigante", "escudo_gigante", "escudo_cometa", "barril", "yuyo", "antorcha")

# Qué tramo del avance lleva cada parte. Se enciman: son varias cuadrillas. La muralla, las armas y lo que lleva la grúa se acomodan después, en turnos()
PLAN = {
    "patio_y_mota": (.035, .060),
    "muralla": (.060, .330), "coronamiento": (.300, .385), "remiendo": (.385, .425), "pie_del_muro": (.40, .52),
    "pie_torre": (.095, .125), "muros_torre": (.115, .470), "esquinas_torre": (.120, .475), "parapeto_torre": (.470, .550),
    "escalera_torre": (.480, .540), "puntales_torre": (.555, .600), "tapa_torre": (.600, .690), "balcones": (.560, .645, {TECHO: (.652, .720)}),
    "arco_porton": (.170, .385),
    ("caseta", 2): (.230, .445, {TECHO: (.452, .545)}), ("caseta", 0): (.480, .658, {TECHO: (.665, .755)}), ("caseta", 1): (.520, .705, {TECHO: (.712, .800)}),
    "armas": (.555, .835), "postes_porton": (.800, .880), "hojas": (.878, .915), "escudo_gigante": (.862, .866),
    "franja_del_reino": (.842, .872), "estandartes": (.850, .866), "escudos_guardia": (.868, .884), "patio": (.700, .780), "asta": (.950, .956),
    "*": (.885, .948),
}

# La grúa, en el patio, entre las dos casetas del oeste: desde ahí llega a la torre, a las armas y a lo que le traen adelante
GRUA, ALTO_GRUA, BRAZO = V((-.80, -.10, 0)), 2.75, 1.72
CARGA = .046             # avance que le lleva dejar una carga: segundo y medio. Lo que falta hasta el turno de la que sigue es para volver, y tiene que
                         # haber: sin eso el brazo aparecía de vuelta en la pila, media vuelta en dos cuadros
PIEDRAS = (.132, 5, .073)      # desde cuándo sube los sillares grandes de la torre, cuántos viajes hace, y cada cuánto: después van las armas
PILA_GRUA = V((-1.31, -1.10, 0))

# De dónde sale el humo cuando está dañado, y cuánto tizna: los tres techos de tablillas
FOCOS = [(-.50, -.50, 1.24, 1.0), (.91, -.08, 1.47, 1.0), (-.75, .33, 1.70, .9)]

# Tres maneras de caer. En las tres se vuelcan las armas gigantes, una detrás de la otra y para adentro (para afuera, la punta caería sobre el vecino), las
# casetas se desarman, y el muro queda en pie hasta el final, como un cuenco. La torre está en (.12, .19), apoyada en la loma, a .37 del piso; mide .9 de
# lado al pie y 2,6 de alto
# Las armas gigantes, de norte a sur, que es como se paran: así ninguna pasa por donde ya hay otra. El pie de cada una
ARMAS = {"a": (-1.16, .95), "b": (-1.33, .70), "c": (-1.38, .42), "hacha": (-1.45, .14), "d": (-1.42, -.13), "e": (-1.42, -.36), "f": (-1.30, -.63)}
# Cuándo las lleva la grúa: de a dos las que van una al lado de la otra, que cuelgan juntas del gancho. "izquierda": la lanza de ese lado del portón
SE_IZAN = {"a": .505, "b": .505, "c": .581, "hacha": .581, "d": .657, "e": .657, "f": .733, "izquierda": .809}
# Cómo esperan adelante del fuerte, acostadas en su armero, con el hierro al oeste: dónde está el pie (x, y, z), y desde cuándo. El hacha chica y la lanza del
# portón las traen después, cuando hay lugar
ESPERAN = {"a": (1.62, -1.42, .60, .430), "b": (1.68, -1.52, .48, .426), "c": (1.72, -1.42, .36, .422), "d": (1.60, -1.52, .24, .418), "e": (1.60, -1.42, .12, .414),
           "hacha": (1.66, -1.64, .52, .434), "f": (.90, -1.64, .40, .650), "izquierda": (1.50, -1.42, .36, .680)}
CORRAL = (1.70, 1.85)
CASETA_O, CASETA_S, CASETA_E = ((-1.02, .06, 0), (-.50, .60, .40)), ((-.76, -.76, 0), (-.24, -.24, .36)), ((.66, -.33, 0), (1.16, .17, .40))


# El muro no se afloja con lo demás: se parte donde le pega algo, y al final suelta la última hilada. Queda como un cuenco
MURO = ("muralla", "coronamiento", "remiendo")


def vuelca(cuando, cual, hacia, dura=.7, angulo=.32):
    return cuando, "voltea", dict(parte="armas", donde=ARMAS[cual], hacia=hacia, dura=dura, angulo=angulo)


def poste(cuando, cual, hacia, dura=.6, angulo=.34):      # las dos lanzas del portón: 0, la de la izquierda; 1, la del escudo
    return cuando, "voltea", dict(parte="postes_porton", donde=((.09, -1.40), (1.07, -.90))[cual], hacia=hacia, dura=dura, angulo=angulo)


def escudo(cuando, hacia=(-.80, -.60)):        # de costado, a lo largo del frente
    return cuando, "voltea", dict(parte="escudo_gigante", donde=(1.30, -1.05), hacia=hacia, dura=.45, angulo=.40)


def se_afloja(cuando, donde, velocidad=2.0, alcance=1.1, hasta=.05):
    return cuando, "afloja", dict(donde=donde, velocidad=velocidad, hasta=hasta, alcance=alcance, salvo=MURO)


# Menos donde le caen encima las armas: ahí se abre. Si aguantara, quedarían cruzadas arriba con el cabo un casillero afuera, sobre el vecino
AL_OESTE = [(.62, "afloja", dict(donde=(-1.32, .10, .95), velocidad=3.0, hasta=.02, alcance=.85)), (1.0, "corta", dict(caja=((-1.6, -.62, .34), (-1.0, .78, 1.4))))]
FRENTE = (-.894, -.447)       # a lo largo del portón
GUIONES = [
    # la torre se vuelca sobre el portón. Las armas barren la mitad de atrás y el frente
    [vuelca(.0, "f", (1, -.10)), vuelca(.10, "a", (1, -.02)), vuelca(.18, "e", (.90, -.45)), vuelca(.28, "hacha", (.86, -.52)), vuelca(.38, "b", (.97, .25)), vuelca(.46, "d", (.88, -.48)),
     vuelca(.56, "c", (.92, .38)),
     (.06, "revienta", dict(caja=((-.50, -.45, .35), (.78, .12, .88)), desde=(.12, .60, 0), lejos=.30)),
     se_afloja(.30, (-.50, -.50, .3)), se_afloja(.40, (-.75, .33, .4), alcance=1.3), se_afloja(.45, (.91, -.08, .3), alcance=1.2),
     poste(.45, 1, FRENTE, .7, .50), escudo(.75), poste(.62, 0, (-.80, .55)), *AL_OESTE,
     (.50, "revienta", dict(caja=CASETA_O, desde=(-.40, .33, 0), lejos=.14)),
     se_afloja(.75, (.12, -.55, 1.25), 2.8, 99),
     (1.15, "suelta", dict(altura=.36, en=.6, salvo=MURO)), (1.7, "suelta", dict(altura=.70, en=.5))],
    # cede por atrás: la torre se va de espaldas y abre el muro del norte. Las armas cruzan todo el frente
    [vuelca(.0, "hacha", (.90, -.44)), vuelca(.12, "d", (.90, -.40)), vuelca(.22, "c", (.88, -.47)), vuelca(.32, "f", (1, -.10)), vuelca(.42, "b", (.86, -.50)), vuelca(.50, "e", (.95, -.25)),
     vuelca(.60, "a", (.96, -.28)),
     (.04, "revienta", dict(caja=((-.50, .26, .35), (.78, .84, .92)), desde=(.12, -.25, 0), lejos=.30)),
     se_afloja(.15, (.12, -.22, .50), 9.0, .60, .08),
     (.05, "empuja", dict(donde=(.12, -.80, 2.1), fuerza=26, alcance=1.7, dura=.5)),
     se_afloja(.25, (-.50, -.50, .3)), se_afloja(.42, (-.75, .33, .4), alcance=1.3), se_afloja(.60, (.91, -.08, .3), alcance=1.2),
     (.62, "empuja", dict(donde=(1.75, -.10, 1.5), fuerza=16, alcance=1.25, dura=.45)),       # la caseta del este, para adentro
     poste(.55, 1, FRENTE, .7, .50), escudo(.90), poste(.75, 0, (-.80, .55)), *AL_OESTE,
     (.55, "revienta", dict(caja=CASETA_O, desde=(-.40, .33, 0), lejos=.14)),
     se_afloja(.75, (.12, .90, 1.25), 2.8, 99),
     (1.15, "suelta", dict(altura=.36, en=.6, salvo=MURO)), (1.7, "suelta", dict(altura=.70, en=.5))],
    # se sienta sobre su propia huella: el pie cede parejo y la torre baja derecha, deshaciéndose desde abajo. Las armas, en abanico
    [vuelca(.0, "c", (.93, -.36)), vuelca(.12, "e", (1, .05)), vuelca(.20, "a", (.98, -.16)), vuelca(.30, "f", (.96, -.25)), vuelca(.40, "hacha", (.90, -.44)), vuelca(.52, "b", (1, .05)),
     vuelca(.62, "d", (.97, -.2)),
     (.05, "revienta", dict(caja=((-.50, -.45, .35), (.78, .84, .72)), desde=(.12, .19, 0), lejos=.14)),
     se_afloja(.16, (.12, .19, .40), 2.6, 2.4, .04),
     se_afloja(.20, (-.50, -.50, .3)), se_afloja(.35, (-.75, .33, .4), alcance=1.3), se_afloja(.45, (.91, -.08, .3), alcance=1.2),
     poste(.40, 1, FRENTE, .7, .50), escudo(.65), poste(.62, 0, (-.85, .45)), *AL_OESTE,
     (1.05, "suelta", dict(altura=.36, en=.6, salvo=MURO)), (1.7, "suelta", dict(altura=.70, en=.5))],
]

# Y la obra que no pasó de los cimientos y el muro: no hay torre que se vuelque. El muro se abre por tramos, salteados, y el pie de la torre se desparrama
BAJA = (.42, [
    (.10, "revienta", dict(caja=((-1.42, -.62, 0), (-.90, -.05, .20)), desde=(-.2, -.1, 0), lejos=.30)),
    (.24, "revienta", dict(caja=((-.50, -.45, .35), (.30, .12, .80)), desde=(.30, .45, 0), lejos=.30)),
    (.34, "revienta", dict(caja=((-.10, -1.42, 0), (.52, -.85, .20)), desde=(.1, -.2, 0), lejos=.26)),
    (.46, "revienta", dict(caja=((-.85, .75, 0), (-.20, 1.42, .20)), desde=(-.2, .2, 0), lejos=.28)),
    (.60, "revienta", dict(caja=((.90, -.35, 0), (1.45, .30, .20)), desde=(.2, 0, 0), lejos=.28)),
    (.75, "revienta", dict(caja=((.20, .30, .35), (.80, .84, .80)), desde=(-.10, .1, 0), lejos=.28)),
    (.95, "revienta", dict(caja=((.25, .80, 0), (.85, 1.42, .20)), desde=(.1, .1, 0), lejos=.24)),
    (.30, "suelta", dict(altura=.06, en=1.1))])


def turnos(ed):
    """La muralla, de atrás para adelante por los dos lados a la vez, hilada por hilada; las armas, de a una, y lo que las ata, después; y los sillares que
    sube la grúa, en su turno."""
    de = lambda n: [p for p in ed.piezas if p.parte and p.parte[0] == n]
    for n, (t0, t1), alto in (("muralla", (.060, .330), .155), ("coronamiento", (.300, .385), 9)):
        # la primera, el cimiento, es la más ancha: va más despacio
        ps = sorted(de(n), key=lambda p: (max(0, math.floor((p.c.z + .02) / alto)), abs(math.atan2(p.c.x, p.c.y))))
        peso = [max(.02, p.area) ** .5 * (1.5 if p.c.z < alto and n == "muralla" else 1) for p in ps]
        tot, va = sum(peso), 0
        for p, w in zip(ps, peso):
            p.turno = t0 + (t1 - t0) * va / tot
            va += w
    quien = palos(ed)
    for n, p in quien.items():
        p.turno, p.tarda = SE_IZAN.get(n, .800), CARGA if n in SE_IZAN else .018
    orden = list(ARMAS)
    pie = lambda n: V((quien[n].c.x, quien[n].c.y, 0))
    for p in de("armas") + de("postes_porton"):
        if p.junta:
            continue
        cerca = sorted(quien, key=lambda n: min((V((p.c.x, p.c.y, 0)) - q).length for q in (pie(n), V((*ARMAS[n], 0)) if n in ARMAS else pie(n))))
        if p.largo > .25:         # una vara va de una a la que sigue: cuando están las dos
            i = max(orden.index(n) for n in cerca[:2])
            p.turno = SE_IZAN[orden[i]] + CARGA + .004 + .003 * (p.c.z > .9)
        else:
            p.turno = quien[cerca[0]].turno + quien[cerca[0]].tarda + .002 * p.azar
    ed.apoyar()
    # los sillares más grandes de lo alto de la torre: en cada viaje, uno y lo que tenga al lado a esa altura
    ed.cargas = []
    torre = [p for p in ed.piezas if p.parte and p.parte[0] in ("esquinas_torre", "parapeto_torre") and p.mat == "piedra"]      # son bloques enteros; el resto, caras
    grandes = [p for p in torre if p.area > .03 and p.c.y < .45]       # la esquina de atrás no se ve
    ya = 0.0
    for k in range(PIEDRAS[1]):
        t = PIEDRAS[0] + PIEDRAS[2] * k
        uno = min((p for p in grandes if not p.tarda and p.c.z > ya - .02), key=lambda p: abs(p.turno - t - CARGA))
        ya = uno.c.z
        ps = [p for p in torre if not p.tarda and (p is uno or (p.c - uno.c).length < .30 and abs(p.c.z - uno.c.z) < .05 and abs(p.turno - uno.turno) < .02)]
        for p in ps:
            p.turno, p.tarda = t, CARGA
        ed.cargas.append((t, ps))
    # la tapa de la torre: las tablas, de un lado al otro; después los listones y las piedras que la aprietan. Lo oscuro de abajo se va, al desarmarla,
    # .15 antes de su turno (PZ_FORRO): junto con ellas
    tablas = sorted((p for p in de("tapa_torre") if p.mat == "madera" and p.eje.y ** 2 > .7), key=lambda p: (p.c.x, p.c.y))
    ed.apoyar()
    for k, p in enumerate(tablas):
        p.turno = .602 + .056 * k / len(tablas)
    for p in de("tapa_torre"):
        if p not in tablas:
            p.turno = .658 + .15 if p.mat == "hueco" else .668 if p.mat == "madera" else .682
    for p in de("parapeto_torre"):       # ídem, lo oscuro de adentro de la torre: con las almenas
        if p.mat == "hueco":
            p.turno = .520 + .15
    for t, ps in ed.cargas:       # si algo de lo que las sostiene llegó tarde, van juntas igual
        tarde = max(p.turno for p in ps)
        if tarde > t + CARGA / 2:
            print(f"  OJO, la carga de {t:.3f} espera hasta {tarde:.3f}", flush=True)
        for p in ps:
            p.turno = t


def palos(ed):
    """Las siete armas y las dos lanzas del portón, por su nombre."""
    r = {}
    for p in ed.piezas:
        if p.junta in ("lanza", "hacha_gigante"):
            if p.parte[0] == "armas":
                abajo = [ed.m.P[i] for i in p.ids if ed.m.P[i].z < .1]
                q = sum(abajo, V((0, 0, 0))) / len(abajo)
                r[min(ARMAS, key=lambda n: math.hypot(q.x - ARMAS[n][0], q.y - ARMAS[n][1]))] = p
            else:
                r["izquierda" if p.c.x < .5 else "derecha"] = p
    assert len(r) == 9, sorted(r)
    return r


# Al vender, o si atacan la obra, cada una se tumba para adentro o a lo largo del frente: para afuera, la punta caería tres casilleros sobre el vecino
SE_TUMBAN = {"a": (1, -.35), "b": (.95, -.45), "c": (.88, -.55), "hacha": (.90, -.45), "d": (.95, -.35), "e": (.97, -.22), "f": (1, .12), "izquierda": (-.42, .90), "derecha": (-.97, -.22)}


def ajustar(ed):
    """De dónde viene cada cosa, y qué hace el daño."""
    ed.enteras(acuesta=lambda p: {0: ((.10, -1), 1.0), 1: ((1, -.12), 1.2), 2: ((-.62, -.78), .75)}.get(p.parte[1]) if p.parte and p.parte[0] == "caseta" else None,
               sale=lambda p: (.12, .19) if p.parte and p.parte[0] in ("balcones", "puntales_torre", "estandartes") else None)
    P = ed.m.P
    for p in ed.piezas:
        if p.mat == "tierra":
            p.dura = 2.6
        elif p.parte and p.parte[0] in ("armas", "postes_porton") and not p.junta and p.mat == "madera" and p.largo < .25:
            p.modo, p.dura, p.pivote = CRECE, .5, p.c.copy()        # las vueltas de soga
    # los sillares de la torre, desde su pila, que es la que se gasta
    n = len(ed.cargas)
    for k, (t, ps) in enumerate(ed.cargas):
        q = n - 1 - k                          # la primera que se va es la de arriba
        lugar = PILA_GRUA + V(((q % 2 - .5) * .24, (q // 2 % 2 - .5) * .24, .02 + .17 * (q // 4)))
        lo = V([min(p.lo[e] for p in ps) for e in range(3)])
        hi = V([max(p.hi[e] for p in ps) for e in range(3)])
        ed.izar(ps, t, CARGA, lugar + V((0, 0, hi.z - lo.z)), (0, 0, .5 * (k % 3 - 1)), espera=.030 + .004 * q / n)
    # las armas: se las agarra más arriba de la mitad, y con el hierro al oeste. Al pararse giran en un solo plano, el que mira a la cámara
    for n, p in palos(ed).items():
        abajo, arriba = ([P[i] for i in p.ids if si(P[i].z)] for si in (lambda z: z < p.lo.z + .08, lambda z: z > p.hi.z - .08))
        pie, punta = (sum(q, V((0, 0, 0))) / len(q) for q in (abajo, arriba))
        p.hacia = V((*SE_TUMBAN[n], 0))
        eje = punta - pie
        largo = eje.length
        eje.normalize()
        if n == "derecha":                     # ésta la paran entre varios: espera acostada, a lo largo del portón
            p.modo, p.dura, p.espera = ALZA, 1.7, .700
            p.pivote = pie.copy()
            p.giro = eje.rotation_difference(V((-.905, -.425, .035)).normalized()).to_axis_angle()
            p.giro = V(p.giro[0]) * p.giro[1]
            p.desde = V((0, 0, .06))
            continue
        toma = largo * (.64 if p.junta == "lanza" else .66)
        x, y, z, desde = ESPERAN[n]
        gancho = pie + eje * toma
        acostada = V((-1, 0, 0))
        eje_g, ang = eje.rotation_difference(acostada).to_axis_angle()
        ed.izar([p], p.turno, CARGA, V((x - toma, y, z)), V(eje_g) * ang, gancho=gancho, dura=3.1, viaje=gancho.z + .16, espera=desde)
    danar(ed)
    # el escudo espera apoyado contra el portón, y lo llevan a su lugar
    for p in ed.piezas:
        if p.junta == "escudo_gigante":
            p.modo, p.dura, p.espera = TRAE, 1.6, .760
            p.desde, p.giro = V((-.62, -.44, 0)), V((0, 0, 0))


def muro():
    """La línea de afuera de la muralla, de punta a punta: s, de 0 a 1 -> (punto, afuera)."""
    import fuerte
    c, L = fuerte.remuestrear(fuerte.curva(fuerte.RUTA), .13)

    def en(s):
        x = min(max(s, 0), 1) * (len(c) - 1)
        i = min(int(x), len(c) - 2)
        a, b = c[max(i - 1, 0)], c[min(i + 2, len(c) - 1)]
        d = (b - a).normalized()
        return c[i].lerp(c[i + 1], x - i), V((d.y, -d.x, 0))
    return en, L, fuerte


# El daño que se ve desde lejos: un pedazo de coronamiento que falta (x, y, radio) con cuánta vida, y las dos armas de las puntas, que se inclinan: ahí no hay
# otra con que chocar. Hacia dónde, cuánto (en radianes), con cuánta vida
MORDIDAS = [(-.45, -1.16, .20, .56), (1.16, .42, .20, .46), (-1.10, -.62, .18, .30), (.28, 1.18, .20, .38)]
LADEADAS = {"f": ((.22, -1), .19, .52), "a": ((-.10, 1), .13, .33)}


def lajas(ed):
    """Las piedras del coronamiento, enteras: cada una quedó en varios pedazos, que comparten las puntas."""
    donde, padre = {}, {}

    def raiz(a):
        while padre[a] != a:
            a = padre[a]
        return a
    ps = [p for p in ed.piezas if p.parte and p.parte[0] == "coronamiento"]
    for p in ps:
        padre[p.id] = p.id
        for i in p.ids:
            k = tuple(round(e / 2e-4) for e in ed.m.P[i])
            if k in donde:
                padre[raiz(p.id)] = raiz(donde[k])
            donde[k] = p.id
    r = {}
    for p in ps:
        r.setdefault(raiz(p.id), []).append(p)
    return list(r.values())


def danar(ed):
    for ps in lajas(ed):
        c = sum((p.c for p in ps), V((0, 0, 0))) / len(ps)
        for x, y, radio, vida in MORDIDAS:
            if math.hypot(c.x - x, c.y - y) < radio:
                for p in ps:
                    p.dano = vida + .03 * ps[0].azar
                break
        else:
            for p in ps:
                p.dano = 9.0
    for p in ed.piezas:
        if p.rango in (FALDON, POSTE):         # el entablado de un techo es uno solo: lo que falta son tejas
            p.dano = 9.0
        elif p.parte and p.parte[0] in ("muralla", "arco_porton"):
            p.dano = 9.0
        elif p.parte and p.parte[0] == "parapeto_torre" and p.c.z > 2.36 and p.c.x < 0 and p.c.y < .1:
            p.dano = .40 + .1 * p.azar         # la almena de la esquina que mira a la cámara
    ed.dano_en_orden()
    quien = palos(ed)
    for n, (hacia, cuanto, vida) in LADEADAS.items():
        q = quien[n]
        eje = V((0, 0, 1)).cross(V((*hacia, 0)).normalized()) * cuanto
        for p in ed.piezas:
            if not p.parte or p.parte[0] != "armas":
                continue
            if p is q:
                p.ladea = (vida, eje)
            elif not p.junta and min(quien, key=lambda m: math.hypot(quien[m].c.x - p.c.x, quien[m].c.y - p.c.y)) == n and p.largo < .25:
                p.ladea = (vida, eje)
            elif not p.junta and p.largo > .25 and sorted(quien, key=lambda m: math.hypot(quien[m].c.x - p.c.x, quien[m].c.y - p.c.y)).index(n) < 2:
                p.dano = vida + .02 + .02 * (p.c.z > .9)        # la vara que la ataba a la de al lado


def alrededor(u):
    """Lo que hay en el terreno mientras se construye. Las banderas de las esquinas las pone el juego."""
    m, r = u.m, u.r
    en, largo, fuerte = muro()
    vuelta = lambda q: abs(math.atan2(q.x, q.y)) / math.pi          # 0 atrás, 1 adelante: el orden en que se cava y se levanta el muro
    soga = lambda a, b, cae=.012, g=.0105: (m.tubo(a, (a + b) / 2 - V((0, 0, cae)), g, n=4, reg="soga", tono=2.2, caps=(False, False)),
                                            m.tubo((a + b) / 2 - V((0, 0, cae)), b, g, n=4, reg="soga", tono=2.2, caps=(False, False)))
    z = lambda q, h: V((q.x, q.y, h))
    palo = lambda q, alto, g=.019, tono=1.35: m.tubo(z(q, -.02), z(q + V((r.uniform(-.01, .01), r.uniform(-.01, .01), 0)), alto), g, g * .85, 6, tono=tono, punta=.02)

    # ---------- el replanteo: el cuadrado, la ronda del muro y el pie de la torre, con estacas y soga; y al medio, la soga con que se trazó la ronda
    u.traza(2.84, banderas=False, turno=(0, .012), hasta=.105, grueso=2.2)
    n = 13
    pts = [en(i / n)[0] - en(i / n)[1] * .13 for i in range(n + 1)]
    for i, q in enumerate(pts):
        t = .008 + .012 * vuelta(q)
        u.pieza(lambda: palo(q, .20), t, .050 + .030 * vuelta(q), ALZA, (0, 0, .02), (r.uniform(-1.2, 1.2), r.uniform(-.8, .8), 0), .45, pivote=q)
        if i < n:
            b = pts[i + 1]
            u.pieza(lambda: soga(z(q, .15), z(b, .15)), t + .006, .046 + .030 * vuelta(q), CRECE, dura=.5, pivote=z(q, .15))
    medio = V((0, 0, 0))
    u.pieza(lambda: palo(medio, .34, .024), .004, .034, ALZA, (0, 0, .02), (1.2, 0, 0), .5, pivote=medio)
    u.pieza(lambda: soga(z(medio, .24), z(pts[9], .17), .03), .010, .032, CRECE, dura=.7, pivote=z(medio, .24))
    c, s = math.cos(math.radians(16)) * .52, math.sin(math.radians(16)) * .52
    torre = [V((.12 + a * c - b * s, .19 + a * s + b * c, 0)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for k, q in enumerate(torre):          # arriba de la loma, cuando está hecha
        b = torre[(k + 1) % 4]
        u.pieza(lambda: m.tubo(z(q, .33), z(q, .56), .014, .012, 6, tono=1.2, punta=.02), .066 + .002 * k, .100 + .006 * k, CAE, (0, 0, .15), (.2, .1, 0), .4, pivote=z(q, .37))
        u.pieza(lambda: soga(z(q, .52), z(b, .52)), .070 + .002 * k, .098 + .006 * k, CRECE, dura=.4, pivote=z(q, .52))

    # ---------- la tierra de la zanja, con sus palas, y los canastos en que la llevan a la loma
    u.tierra([(-1.02, -1.22, .15), (-.55, -1.38, .13), (1.33, -.55, .13), (1.36, .30, .14), (.85, 1.22, .14), (-.35, 1.40, .13), (-1.36, .55, .14), (-1.38, -.35, .13)], turno=(.012, .036), hasta=(.10, .18))

    def pala(q, a):
        m.tubo(q + V((0, 0, .02)), q + V((math.cos(a) * .07, math.sin(a) * .07, .30)), .008, .008, 5, tono=1.4)
        m.viga(q + V((-.01, 0, -.02)), q + V((math.cos(a) * .015, math.sin(a) * .015, .07)), .055, .012, reg="hierro", bisel=0, tono=1.5)
    for k, (x, y) in enumerate(((-.62, -1.36), (1.32, -.50), (-1.33, .50), (.80, 1.18), (.15, -1.05))):
        q = V((x, y, .06 if k < 4 else 0))
        u.pieza(lambda: pala(q, k * 1.9), .016 + .003 * k, .120 + .008 * k, CAE, (0, 0, .15), (.3, 0, .5), .5, pivote=q)
    for k, (x, y) in enumerate(((-.55, -.62), (-.40, -.74), (.62, -.48), (-.70, .62), (.78, .42))):
        q = V((x, y, 0))
        u.pieza(lambda: (m.torno(q, [(.045, 0), (.062, .04), (.066, .075)], 9, "soga", 1.3), u.monton(q + V((0, 0, .062)), .060, .040)), .030 + .002 * k, .068 + .006 * k,
                CAE, (0, 0, .15), (.2, .2, 0), .5, pivote=q)

    # ---------- piedra: la chica, en dos pilas; la grande, en la de la grúa (son los mismos sillares de la torre). Cal y mortero
    u.pila_piedra(1.18, 1.20, math.radians(-45), (.10, .38))
    u.pila_piedra(1.19, -1.24, math.radians(42), (.07, .37), filas=(3, 2, 3), reg="mampo")
    u.pila_piedra(.52, -.55, math.radians(12), (.12, .40), filas=(3, 2, 2), turno=.050)

    def batea():
        for a, b in (((-.13, -.075), (.13, -.075)), ((.13, -.075), (.13, .075)), ((.13, .075), (-.13, .075)), ((-.13, .075), (-.13, -.075))):
            m.viga(V((-.62 + a[0], -1.47 + a[1], .035)), V((-.62 + b[0], -1.47 + b[1], .035)), .018, .07, reg="tabla", tono=1.1, bisel=0)
        m.bloque(V((-.62, -1.47, .03)), (.25, .14, .03), "revoque", .004, tono=1.25, sin=("z-",))
    u.pieza(batea, .040, .404, CAE, (0, 0, .16), (0, 0, .3), .5)
    u.pieza(lambda: (u.monton((-.33, -1.47, 0), .115, .085, 1.35, "revoque", .45), u.monton((-.24, -1.45, 0), .07, .04, 1.3, "revoque", .45)), .042, .385, CRECE, dura=.7, pivote=(-.33, -1.47, 0), mat="piedra")
    u.herramientas(-.02, -1.47, .4, turno=.036, sale=.406)

    # ---------- el piso: tierra pisada, mientras se trabaja. Cada paño repite el dibujo espejado del de al lado: no se ven las costuras
    def pano(q, i, j, tono):
        """q = sus cuatro puntas, en ronda."""
        x, y, w, h = fuerte.REG["tierra"]
        g, k = (w - 6) / fuerte.PX, (h - 6) / fuerte.PX
        us = [(.006 + g * ((a + i) % 2), .006 + k * ((b + j) % 2)) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
        m.cara(q, [fuerte.uvr("tierra", *e) for e in us], (0, 0, 1), (tono * .96, tono, tono * 1.02))
    P = lambda rad, a, h, c=(0, 0): V((c[0] + rad * math.cos(a), c[1] + rad * math.sin(a), h + r.uniform(0, .004)))
    n = 16
    for j, (r0, r1) in enumerate(((.74, .90), (.90, 1.06))):
        aros = [[P(q, math.tau * i / n, .106) for i in range(n)] for q in (r0, r1)]
        for i in range(n):
            medio = (aros[0][i] + aros[1][(i + 1) % n]) / 2
            u.pieza(lambda: pano([aros[0][i], aros[1][i], aros[1][(i + 1) % n], aros[0][(i + 1) % n]], i, j, 1.05 + r.uniform(-.05, .05)), .062 + .006 * vuelta(medio) + .002 * j, .70 + .12 * r.random(),
                    CRECE, dura=.6, pivote=medio, mat="tierra", dano=QUEDA)
    # y arriba de la loma, adentro de la torre
    aros = [[P(q, math.tau * i / 8, .438, fuerte.TORRE) for i in range(8)] for q in (.24, .70)]
    centro = P(0, 0, .438, fuerte.TORRE)
    for i in range(8):
        k = (i + 1) % 8
        u.pieza(lambda: (pano([aros[0][i], aros[1][i], aros[1][k], aros[0][k]], i, 0, 1.0), pano([centro, aros[0][i], (aros[0][i] + aros[0][k]) / 2, aros[0][k]], i, 1, 1.0)), .064 + .001 * i, .50 + .01 * i,
                CRECE, dura=.6, pivote=aros[1][i].lerp(aros[1][k], .5), mat="tierra", dano=QUEDA)

    # el muro tiene dos caras de piedra, y en el medio se rellena con cascote y mortero: sube con las hiladas, y lo tapa el coronamiento
    n = 20
    for h, t0 in ((.10, .118), (.30, .186), (.50, .250), (.68, .300)):
        for i in range(n):
            (q, a), (q2, a2) = en(i / n), en((i + 1) / n)

            def cascote():
                alto = [[r.uniform(-.022, .030) for _ in range(3)] for _ in range(5)]
                gx, gy = (4, 2) if not fuerte.malla.BAJO else (1, 1)

                def f(x, y):
                    x, y = x * 4 // gx, y * 2 // gy
                    b = (q - a * .055).lerp(q2 - a2 * .055, x / 4) - a.lerp(a2, x / 4) * .15 * y / 2
                    return z(b, h + alto[x][y]), fuerte.uvr("mampo", .1 + (i % 5) * .5 + x * .08, .05 + y * .07), (.78, .74, .68)
                m.grilla(f, gx, gy, hacia=(0, 0, 1))
            u.pieza(cascote, t0 + .030 * vuelta((q + q2) / 2), .392 + .003 * r.random(), TRAE, (0, 0, -.12), dura=.6, mat="piedra")

    # ---------- madera: troncos atrás a la izquierda; tablas atrás a la derecha; y en el patio, el caballete del serrucho y las tablillas de los techos
    u.pila_madera(-1.19, 1.19, math.radians(45), (.22, .62), turno=.045)
    u.pila_madera(1.20, 1.20, math.radians(-45), (.42, .74), r0=.036, filas=(4, 5), turno=.385, tablas=True)
    u.caballetes(.55, -.52, math.radians(8), turno=.415, sale=.790)
    for k in range(9):
        a, b = k % 3, k // 3
        x, y = .16 + .10 * a, -.62 + .02 * a
        u.pieza(lambda: [m.viga(V((x - .035 + r.uniform(-.006, .006), y, .015 + .06 * b + .014 * i)), V((x + .035, y + r.uniform(-.006, .006), .015 + .06 * b + .014 * i)), .10, .011, reg="pintura", bisel=0, tono=r.uniform(.8, 1.2), x=1.0) for i in range(4)],
                .425 + .002 * k, .47 + .30 * (8 - k) / 8, CAE, (0, 0, .2), (0, 0, .3), .5)

    # ---------- el andamio del muro: postes afuera, travesaños metidos en la piedra y dos pisos que suben con las hiladas
    sale = lambda q: .372 + .028 * vuelta(q) + r.uniform(0, .004)
    n = 18
    pie = [(en(.012 + .976 * i / n)) for i in range(n + 1)]
    pos = [q + a * .155 for q, a in pie]
    hila = lambda q, h: .126 + (.330 - .126) * min(1, (math.floor((h + .02) / .155) - 1 + .85 * vuelta(q)) / 5)      # cuándo llega el muro a esa altura, ahí
    for i, (q, a) in enumerate(pie):
        p = pos[i]
        alto = r.uniform(.93, 1.06)
        t = hila(q, .20)
        d = V((-a.y, a.x, 0))
        poste = u.pieza(lambda: m.tubo(z(p, -.02), z(p + d * r.uniform(-.02, .02), alto), .019, .015, 6, tono=r.uniform(1.0, 1.25)), t, sale(q), ALZA, (0, 0, .03), a * 1.38 * (1 if i % 2 else -1), 1.0, pivote=z(p, 0), hacia=d * (1 if i % 2 else -1))
        for h, c in ((.36, .42), (.66, .70)):
            u.pieza(lambda: m.viga(z(q - a * .05, h), z(p + a * .045, h), .022, .022, tono=r.uniform(.9, 1.1), bisel=.15), hila(q, h) - .010, sale(q), TRAE, a * .16 - V((0, 0, .25)), (0, 0, .3), .6)
            u.pieza(lambda: m.tubo(z(p, h - .026), z(p, h + .016), .025, n=7, reg="soga", tono=1.5, caps=(False, False)), hila(q, h) - .006, sale(q), CRECE, dura=.4, sigue=poste)
    for i in range(n):
        (q, a), (q2, a2) = pie[i], pie[i + 1]
        p, p2 = pos[i], pos[i + 1]
        d = (p2 - p).normalized() * .05
        for h in (.36, .66):
            t = hila((q + q2) / 2, h) - .003
            for e in (.35, .78):
                A, B = z(q.lerp(p, e), h + .019), z(q2.lerp(p2, e), h + .019)
                u.pieza(lambda: m.viga(A - d * r.uniform(.4, 1.3), B + d * r.uniform(.4, 1.3), .058, .015, reg="tabla", tono=r.uniform(1.05, 1.45), bisel=.12), t + .002 * (e > .5), sale(q), TRAE, a * .12 - V((0, 0, .34)), (0, 0, r.uniform(-.5, .5)), .7)
        if i % 3 != 1:
            u.pieza(lambda: m.viga(z(p + a * .02, .04), z(p2 + a2 * .02, .62), .016, .022, tono=1.0, bisel=.1), hila(q, .36) + .004, sale(q), TRAE, a * .15 - V((0, 0, .02)), (.2, .2, 0), .6)
    for i in (3, 9, 14):
        (q, a), p = pie[i], pos[i]
        d = V((-a.y, a.x, 0))
        u.escalera(z(p + a * .10 + d * .05, 0), z(p + a * .015 + d * .16, .44), hila(q, .36) + .006, sale(q))
    # lo que tienen a mano los de arriba: piedras y un balde
    for i in range(1, n, 2):
        q, p = pie[i][0].lerp(pie[i + 1][0], .5), pos[i].lerp(pos[i + 1], .5)
        for h in (.36, .66):
            t = hila(q, h) + .004
            u.pieza(lambda: m.bloque(z(q.lerp(p, .62), h + .027 + .035), (.10, .075, .068), "mampo", .011, r.uniform(0, 3), jit=.005, tono=r.uniform(.9, 1.1)), t, t + .036, TRAE, V((0, 0, -.33)), (0, 0, .4), .7, mat="piedra", dano=QUEDA)

    # ---------- la torre: su andamio, de los dos lados que se ven, y la grúa
    u.andamio((.12, .19, .92, .92), 1.95, [("pie_torre", 0), ("muros_torre", 0)], "SO", sep=.23, piso=.38, giro=math.radians(16), sale=.545, salvo=lambda p: p.turno > .47)
    u.poner_grua(*GRUA.xy, ALTO_GRUA, BRAZO, PILA_GRUA, turno=.088, gancho=True, hacia=(1, .16))

    # ---------- el portón: la cimbra, que sostiene el arco hasta que está la clave, y la plataforma de los que lo hacen
    d, a, L, p = fuerte._porton()
    luz = L - 2 * fuerte.PIL
    R, zi, x0 = luz / 2 - .022, fuerte.ZI, L / 2
    arco = lambda k, c, rr=R: p(x0 - math.cos(math.pi * k / 8) * rr, zi + math.sin(math.pi * k / 8) * rr, c)
    t0 = .236
    for k, x in enumerate((fuerte.PIL + .035, L - fuerte.PIL - .035)):
        for c in (-.09, .09):
            q = p(x, 0, c)
            u.pieza(lambda: m.tubo(q, p(x, zi - .02, c), .020, .018, 6, tono=1.15), t0 + .002 * k, .392 + .003 * k, ALZA, (0, 0, .03), a * 1.3, .9, pivote=q)
        u.pieza(lambda: m.viga(p(x, zi - .012, -.13), p(x, zi - .012, .13), .04, .03, tono=1.0), t0 + .006 + .002 * k, .391, TRAE, a * .3 - V((0, 0, .3)), (0, 0, .3), .7)
    for c in (-.09, .09):                      # las dos cerchas, con sus rayos
        def cercha():
            for k in range(8):
                m.viga(arco(k, c), arco(k + 1, c), .030, .045, tono=1.2, bisel=.1, caps=False)
            m.viga(arco(0, c), arco(8, c), .030, .045, tono=1.1, bisel=.1)
            for k in (2, 4, 6):
                m.viga(p(x0, zi, c), arco(k, c), .022, .030, tono=1.1, bisel=.1, caps=False)
        u.pieza(cercha, t0 + .012 + (.004 if c > 0 else 0), .389, TRAE, a * .45 - V((0, 0, .55)), (0, 0, .2), 1.0)
    for k in range(9):                         # y las tablas en que se apoyan las dovelas
        q, h = arco(k * 8 / 9 + .15, -.13, R + .016), arco(k * 8 / 9 + .15, .13, R + .016)
        u.pieza(lambda: m.viga(q, h, .070, .012, arriba=(q - p(x0, zi, -.13)).normalized(), reg="tabla", tono=r.uniform(1.1, 1.5), bisel=.1), t0 + .020 + .0014 * abs(k - 4) * -1 + .006, .386, TRAE, a * .4 - V((0, 0, .4)), (0, 0, .3), .7)
    for k, x in enumerate((.10, L - .10)):
        def burro():
            for c in (.24, .44):
                m.tubo(p(x + .10 * (c > .3) - .05, 0, c), p(x, .56, c + (.02 if c < .3 else -.02)), .018, .016, 6, tono=1.1)
            m.viga(p(x, .565, .20), p(x, .565, .48), .035, .035, tono=1.0, bisel=.15)
            m.viga(p(x, .22, .24), p(x, .40, .44), .016, .02, tono=1.0, bisel=0)
        u.pieza(burro, .186 + .004 * k, .398 + .003 * k, ALZA, (0, 0, .02), a * 1.2, .9, pivote=p(x, 0, .34))
    for k in range(4):
        u.pieza(lambda: m.viga(p(.0 + r.uniform(-.03, .03), .592, .235 + .068 * k), p(L + r.uniform(-.03, .03), .592, .235 + .068 * k), .060, .016, reg="tabla", tono=r.uniform(1.0, 1.4), bisel=.12), .194 + .002 * k, .394, TRAE, a * .2 - V((0, 0, .5)), (0, 0, .3), .8)
    u.escalera(p(L * .5, 0, .60), p(L * .72, .60, .47), .204, .396)

    # ---------- el armero: dos bastidores en que esperan, acostadas, las armas gigantes
    for k, x in enumerate((-.86, .94)):
        def bastidor():
            for y in (-1.355, -1.585):
                m.tubo(V((x, y, -.02)), V((x, y, .74)), .024, .020, 6, tono=1.05)
            for y, h in ((-1.42, .60), (-1.52, .48), (-1.42, .36), (-1.52, .24), (-1.42, .12)):
                m.viga(V((x, y - .055, h - .068)), V((x, y + .055, h - .068)), .034, .024, tono=1.1, bisel=.1)
            m.viga(V((x, -1.70, .445)), V((x, -1.33, .445)), .034, .030, tono=.95, bisel=.1)
            m.viga(V((x, -1.74, .0)), V((x, -1.60, .44)), .026, .030, tono=.95, bisel=.1)
            m.viga(V((x, -1.36, .05)), V((x, -1.58, .70)), .018, .024, tono=.95, bisel=0)
        u.pieza(bastidor, .407 + .003 * k, .884 + .002 * k, ALZA, (0, 0, .02), (0, 1.3 * (1 if k else -1), 0), 1.0, pivote=(x, -1.47, 0))
    # y los puntales que sostienen a cada arma hasta que está atada
    for n, (x, y) in ARMAS.items():
        t = SE_IZAN[n] + CARGA * .92
        hacia = V((x, y, 0)).normalized()
        b = V((x, y, 0)) + V((-hacia.y, hacia.x, 0)) * .16 - hacia * .02
        if abs(b.x) < 1.6:
            u.pieza(lambda: m.tubo(z(b + hacia * .10, 0), V((x, y, .92)) + hacia * .05, .015, .013, 5, tono=1.2), t, t + CARGA * 1.5, ALZA, (0, 0, .02), hacia.cross(V((0, 0, 1))) * -.7, .7, pivote=z(b, 0))


GRUESO = {"muralla": .095, "arco_porton": .14, "*": .075}
