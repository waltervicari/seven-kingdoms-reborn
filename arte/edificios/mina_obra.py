"""La obra y el derrumbe de la mina: qué se arma primero, qué hay alrededor y qué cede cuando cae. La usan también las de las diez etnias.

Lo general está en arte/armado/ (docs/obra-y-derrumbe.md; qué es cada nombre, en armado/taller.py, clase Obras). Lo corre mina.py. x al este, y al norte, z
arriba, en casilleros desde el centro. El cerro se levanta a pala: la loma oscura del corazón crece por tandas y los bloques la van tapando de abajo para
arriba; la boca se entiba cuando la roca le llega al dintel. Después la vía, la vagoneta, el cartel con el paño y las herramientas.
Todo va por nombres de funciones y por lugar, nunca por número de pieza: cada etnia corta el cerro en otros bloques. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

from mathutils.bvhtree import BVHTree

from armado.piezas import CRECE, PIEDRA, POSTE, TRAE, V, VIGA

PARTES = ("penasco", "derrumbe", "yuyos", "boca", "costados_boca", "techo_boca", "chapa_reino", "cartel", "pano_cartel", "durmientes", "rieles", "vagoneta", "carga",
          "entrada_chica", "canastos", "herramientas", "puntales")
JUNTAS = ("bloque", "cascote", "corazon", "canasto", "rueda_hierro", "pico", "pala", "farol", "yuyo")
SON = {"corazon": "tierra"}
FONDO = {"bloque": .20}

FORRO = True

PLAN = {
    "corazon": (.395, .395), "penasco": (.045, .560), "boca": (.100, .200), "costados_boca": (.200, .260), "entrada_chica": (.130, .270), "techo_boca": (.320, .390),
    "puntales": (.390, .420), "derrumbe": (.500, .590), "durmientes": (.580, .640), "rieles": (.640, .690), "vagoneta": (.690, .760), "carga": (.765, .790),
    "cartel": (.620, .740), "pano_cartel": (.800, .820), "chapa_reino": (.780, .800), "canastos": (.810, .850), "herramientas": (.845, .870), "yuyos": (.880, .930),
    "*": (.850, .900),
}
LOMAS = (.45, .020), (.90, .150), (1.40, .255)      # hasta qué alto llega la loma en cada tanda, y con qué avance


# De dónde sale el humo cuando está dañada: la boca, la entrada chica y la grieta
FOCOS = [(.74, -.56, 1.16, 1.0), (-1.25, -.20, .68, .8), (-.68, -.70, .52, .7)]
CORRAL = (1.70, 1.72)


def afloja(cuando, donde, velocidad=2.4, alcance=1.2, hasta=.05):
    return cuando, "afloja", dict(donde=donde, velocidad=velocidad, hasta=hasta, alcance=alcance)


def hunde(cuando, dura, hacia, baja=1.75, angulo=.16):
    return cuando, "hunde", dict(parte="corazon", baja=baja, dura=dura, hacia=hacia, angulo=angulo)


def saca(cuando, caja, desde, lejos=.22):
    return cuando, "revienta", dict(caja=caja, desde=desde, lejos=lejos)


def voltea(cuando, donde, hacia, dura=.75):
    return cuando, "voltea", dict(parte="cartel", donde=donde, hacia=hacia, dura=dura, angulo=.36)


OESTE, ESTE = (-.02, -.85), (1.29, -.55)              # los pies de los dos palos del cartel
GUIONES = [
    # cede el socavón, y el cerro se viene para adelante sobre la boca
    [saca(.05, ((.30, -.85, .10), (1.15, -.30, 1.0)), (.6, .2)), afloja(.15, (.75, -.5, 1.0), 2.2, 9), hunde(.35, 1.7, (.3, -1)), voltea(1.35, OESTE, (.15, 1)), (1.5, "suelta", dict(altura=.35, en=.8))],
    # se abre por la grieta de la izquierda, y se hunde hacia ese lado
    [saca(.05, ((-1.0, -.7, .15), (-.35, -.1, .9)), (-.5, .4)), afloja(.15, (-.6, -.2, .8), 2.2, 9), hunde(.35, 1.7, (-1, -.3)), voltea(1.25, OESTE, (-.55, 1)), voltea(1.80, ESTE, (-.70, 1), .65), (1.5, "suelta", dict(altura=.35, en=.8))],
]
# La obra recién empezada: ruedan los bloques que había contra la loma, y los marcos de la boca
BAJA = (.30, [saca(.08, ((-1.5, -.9, .1), (-.5, -.1, 1.2)), (-.4, .3), .20), saca(.25, ((.3, -.9, .1), (1.2, -.2, 1.2)), (.6, .2), .20), (.35, "suelta", dict(altura=.10, en=1.0))])


def turnos(ed):
    """Los bloques, a medida que sube la loma: ninguno llega antes de que haya tierra detrás."""
    for p in ed.piezas:
        if p.junta == "bloque":
            p.turno = .045 + .245 * max(0, p.c.z) + .010 * p.azar
    ed.apoyar()


def ajustar(ed):
    """De dónde viene cada cosa, y qué hace el daño."""
    ed.enteras(salvo=lambda p: p.junta == "corazon")
    r = ed.r
    for p in ed.piezas:
        if p.junta == "bloque":                 # rodando desde afuera, y para arriba
            f = V((p.n.x, p.n.y, 0)) if p.n.length > .5 and abs(p.n.z) < .9 else V((p.c.x, p.c.y, 0))
            f = f.normalized() if f.length > .05 else V((0, -1, 0))
            p.modo, p.dura = TRAE, .80
            p.desde, p.giro = f * r.uniform(.22, .34) + V((0, 0, r.uniform(.04, .12))), V([r.uniform(-.3, .3) for _ in range(3)])
            p.dano = .15 + 2.4 * p.azar if p.azar < .16 and p.c.z > .55 and p.area < .16 else 9.0
        elif p.rango in (POSTE, VIGA, PIEDRA) or p.junta or p.parte and p.parte[0] in ("rieles", "durmientes", "vagoneta", "carga", "cartel", "boca"):
            p.dano = 9.0
        if p.parte and p.parte[0] == "cartel" and p.hi.z - p.lo.z > 1 and p.c.x > .6:      # al desarmarla, el palo del este cae a lo largo del frente
            p.hacia = V((-1, -.35, 0)).normalized()
        elif p.parte and p.parte[0] == "cartel" and p.hi.z - p.lo.z > 1:                    # y el del oeste, para el otro lado y al sesgo: que entre en la huella
            p.hacia = V((1, .30, 0)).normalized()
    ed.dano_en_orden()


def alrededor(u):
    """Lo que hay en el terreno mientras se construye. Las banderas de las esquinas las pone el juego."""
    u.traza(2.94, banderas=False, turno=(0, .014), hasta=.110, grueso=2.2)
    lomas(u, "corazon", LOMAS)
    u.tierra([(1.52, -.95, .15), (-1.52, -1.05, .15), (-.95, -1.50, .13), (1.50, 1.30, .14), (-1.45, 1.35, .14)], turno=(.010, .035), hasta=(.30, .56))
    u.pila_piedra(-.15, -1.52, .05, (.10, .50), filas=(4, 1, 2), reg="roca")
    u.pila_madera(.75, -1.50, .04, (.11, .38), filas=(4, 2), turno=.040)
    u.pila_madera(-.62, -1.30, .30, (.56, .76), filas=(3, 2), turno=.42, tablas=True)
    u.caballetes(.55, -1.18, -.15, turno=.075, sale=.560)
    u.herramientas(-1.15, -1.18, .4, turno=.050, sale=.800)


def lomas(u, junta, tandas, paso=.17):
    """La loma de tierra que crece por tandas debajo de los bloques: lo que ocupa el corazón del cerro, macizo y hasta cada una de esas alturas. Donde abajo hay un
    hueco (el socavón) no se echa tierra. Cada tanda se va cuando la tapó la que sigue, y la última, cuando llega el corazón."""
    from malla import uvr
    ps, m = [p for p in u.ed.piezas if p.junta == junta], u.ed.m
    arbol = BVHTree.FromPolygons([tuple(q) for q in m.P], [m.T[t] for p in ps for t in p.tris], all_triangles=True)
    fin = min(p.turno for p in ps)
    n = round(3.2 / paso)
    alto = {}
    for i in range(n + 1):
        for j in range(n + 1):
            x, y, z, cruza = -1.6 + i * paso, -1.6 + j * paso, 3.0, []
            while len(cruza) < 12:
                q = arbol.ray_cast((x, y, z), (0, 0, -1))
                if q[0] is None:
                    break
                cruza.append(q[0].z)
                z = q[0].z - .002
            if cruza and cruza[-1] > .12:              # abajo, hueco
                cruza = []
            alto[i, j] = 0 if not cruza else cruza[-2] if len(cruza) > 1 and len(cruza) % 2 == 0 else cruza[0]
    onda = lambda x, y: .07 * math.sin(x * 5 + 1) * math.cos(y * 4.3) + .03 * math.sin(x * 13 + y * 9)
    espejo = lambda x: .004 + .292 * abs((x / .30) % 2 - 1)
    for k, (hasta, turno) in enumerate(tandas):
        z = {q: min(h * .97, max(.05, hasta + onda(*q) - .22 * math.hypot(q[0] * paso - 1.6, q[1] * paso - 1.55))) for q, h in alto.items() if h > .05}
        for _ in range(9):                             # tierra echada a pala: no se para derecha
            z = {(i, j): min([h] + [z.get((i + a, j + b), 0.0) + 1.5 * paso for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]) for (i, j), h in z.items()}

        def f():
            num = {}

            def punto(q):
                if q not in num:
                    i, j = q
                    v = lambda a, b: z.get((a, b), 0.0)
                    nn = V((v(i - 1, j) - v(i + 1, j), v(i, j - 1) - v(i, j + 1), 2 * paso)).normalized()
                    x, y = -1.6 + i * paso, -1.6 + j * paso
                    c = 1.0 + .22 * onda(x * 2, y * 3) / .1 * .5
                    num[q] = u.m.vert((x, y, z.get(q, -.03)), nn, uvr("tierra", espejo(x * .9 + 5), espejo((y + v(i, j) * .6) * .9 + 5)), (c * .74, c * .80, c * .86))
                return num[q]
            for i in range(n):
                for j in range(n):
                    e = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                    if sum(q in z for q in e) > 1:
                        a, b, c, d = map(punto, e)
                        u.m.tri(a, b, c)
                        u.m.tri(a, c, d)
        u.pieza(f, turno, (tandas[k + 1][1] if k + 1 < len(tandas) else fin) + .035, CRECE, dura=.95, pivote=(0, 0, 0), mat="tierra")
