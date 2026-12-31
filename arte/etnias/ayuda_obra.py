"""Lo que se repite en la obra y el derrumbe de los fuertes y las sedes de las etnias (NOMBRE/fuerte_obra.py y sede_obra.py): llevar un lugar del edificio
derecho al mapa, los pedidos más comunes del derrumbe, y las armas gigantes contra el muro, que esperan acostadas, las paran de a una y caen para adentro.

Lo general está en arte/armado/ (docs/obra-y-derrumbe.md). u al este, v al norte, z arriba, con el edificio derecho; girado queda en x, y. GPL-3.0-or-later.
Parte de 7k-moderno.
"""
import math

from armado.piezas import ALZA, FALDON, POSTE, TRAE, V


class Plano:
    """Un edificio que se modela derecho y queda girado: giro, en grados."""

    def __init__(s, giro=0, muro=()):
        s.g, s.muro = math.radians(giro), tuple(muro)      # muro: las partes que quedan en pie como un cuenco

    def aca(s, u, v, z=0.0):
        return V((u * math.cos(s.g) - v * math.sin(s.g), u * math.sin(s.g) + v * math.cos(s.g), z))

    def tierra(s, *puntos):
        return [(*s.aca(u, v).xy, q) for u, v, q in puntos]

    def foco(s, u, v, z, peso=1.0):
        return (*s.aca(u, v, z), peso)

    def afloja(s, cuando, u, v, z, velocidad=2.4, alcance=1.0, hasta=.05, salvo=None):
        return cuando, "afloja", dict(donde=tuple(s.aca(u, v, z)), velocidad=velocidad, hasta=hasta, alcance=alcance, salvo=s.muro if salvo is None else salvo)

    def saca(s, cuando, u, v, z, desde, lejos=.24):
        """Le saca el pie a lo que está entre u=(de, a), v=(de, a) y z=(de, a), para el lado contrario de 'desde'."""
        e = [s.aca(a, b) for a in u for b in v]
        return cuando, "revienta", dict(caja=((min(p.x for p in e), min(p.y for p in e), z[0]), (max(p.x for p in e), max(p.y for p in e), z[1])), desde=tuple(s.aca(*desde)), lejos=lejos)

    def empuja(s, cuando, u, v, z, fuerza=20, alcance=1.3, dura=.5):
        return cuando, "empuja", dict(donde=tuple(s.aca(u, v, z)), fuerza=fuerza, alcance=alcance, dura=dura)

    def voltea(s, cuando, parte, donde, hacia, dura=.7, angulo=.34):
        p, h = s.aca(*donde), s.aca(*hacia)
        return cuando, "voltea", dict(parte=parte, donde=(p.x, p.y), hacia=(h.x, h.y), dura=dura, angulo=angulo)

    def cede(s, cuando, donde, hacia, z=(.10, .62), r=.32, lejos=.22):
        """Le saca el pie a una torre del lado de 'hacia': se vuelca para ahí. donde, hacia = (u, v), el segundo como dirección."""
        c, h = s.aca(*donde), s.aca(*hacia).normalized()
        m = c + h * r * .55
        return cuando, "revienta", dict(caja=((m.x - r * .8, m.y - r * .8, z[0]), (m.x + r * .8, m.y + r * .8, z[1])), desde=tuple(c - h * r), lejos=lejos)

    def ronda(s, cuando, radio, angulos, z, cada=.12, lejos=.22, ancho=.34):
        """Un cerco redondo se cae por tramos, para adentro: angulos, en grados desde el este, en el orden en que ceden."""
        r = []
        for k, a in enumerate(angulos):
            x, y = math.cos(math.radians(a)), math.sin(math.radians(a))
            r.append(s.saca(cuando + cada * k, (x * radio - ancho, x * radio + ancho), (y * radio - ancho, y * radio + ancho), z, (x * (radio + 1.4), y * (radio + 1.4)), lejos))
        return r

    def final(s, alto=.66, bajo=.42):
        return [(1.25, "suelta", dict(altura=alto, en=.6)), (1.8, "suelta", dict(altura=bajo, en=.6, salvo=s.muro))]


class Armas:
    """Las armas gigantes, atadas contra el muro del oeste. juntas = las funciones que hacen una; pies = dónde va el pie de cada una, (u, v), de sur a norte."""

    def __init__(s, plano, juntas, pies, parte="armas"):
        s.plano, s.juntas, s.pies, s.parte = plano, tuple(juntas), list(pies), parte

    def _hacia(s, k):
        u, v = s.pies[k]
        return 1.0, -.38 * v - .05

    def voltear(s, orden, desde=0.0, cada=.10):
        """Una detrás de la otra, para adentro: para afuera caerían sobre el vecino."""
        assert sorted(orden) == list(range(len(s.pies))), orden
        return [s.plano.voltea(desde + cada * k, s.parte, s.pies[i], s._hacia(i), .7, .32) for k, i in enumerate(orden)]

    def quien(s, ed):
        ps = [p for p in ed.piezas if p.parte and p.parte[0] == s.parte and p.junta in s.juntas]
        assert len(ps) == len(s.pies), f"tenían que ser {len(s.pies)} armas y son {len(ps)}"
        r = {}
        for p in ps:
            q = pie(ed, p)
            r[min(range(len(s.pies)), key=lambda i: (s.plano.aca(*s.pies[i]) - V((q.x, q.y, 0))).length)] = p
        assert len(r) == len(ps), "dos armas con el mismo pie"
        return r

    def turnos(s, ed, desde, hasta):
        """De a una y de norte a sur; lo que las ata, cuando están las dos que junta."""
        quien, n = s.quien(ed), len(s.pies)
        cada = (hasta - desde) / (n + 1)
        va = lambda i: desde + cada * (n - 1 - i)
        for i, p in quien.items():
            p.turno, p.tarda = va(i), min(.030, cada * 1.3)
        for p in ed.piezas:
            if p.parte and p.parte[0] == s.parte and p.junta not in s.juntas:
                cerca = sorted(quien, key=lambda i: (s.plano.aca(*s.pies[i]) - V((p.c.x, p.c.y, 0))).length)
                p.turno = va(min(cerca[:2] if p.largo > .2 else cerca[:1])) + .034
        s.desde = desde

    def ajustar(s, ed, u=-1.50, largo_max=1.45):
        """Esperan acostadas a lo largo del muro, con la punta al sur; al pararlas, el pie va a su lugar."""
        n = len(s.pies)
        for i, p in s.quien(ed).items():
            q, k = pie(ed, p), n - 1 - i
            punta = max((ed.m.P[j] for j in p.ids), key=lambda e: e.z)
            eje, largo = (punta - q).normalized(), (punta - q).length
            e, a = eje.rotation_difference(s.plano.aca(0, -1, .01).normalized()).to_axis_angle()
            espera = s.plano.aca(u - .10 * (k % 3), min(largo_max, largo / 2), .07 + .17 * ((n - 1 - k) // 3))
            p.modo, p.dura, p.espera, p.pivote = ALZA, 1.9, s.desde - .060 + .004 * i, q.copy()
            p.giro, p.desde = V(e) * a, espera - V((q.x, q.y, 0))
            p.hacia = s.plano.aca(*s._hacia(i))


def pie(ed, p):
    q = [ed.m.P[i] for i in p.ids if ed.m.P[i].z < p.lo.z + .08]
    return sum(q, V((0, 0, 0))) / len(q)


def es(p, *nombres):
    return bool(p.parte and p.parte[0] in nombres or p.junta in nombres)


def firme(ed, *partes):
    """Lo que con el daño no se cae nunca: lo que sostiene, y esas partes."""
    for p in ed.piezas:
        if p.rango in (FALDON, POSTE) or p.parte and p.parte[0] in partes:
            p.dano = 9.0


def se_cae(ed, cuales, parte_de, desde=.20, hasta=.60):
    """Con el daño falta una parte (de 0 a 1) de lo que cuales(p) diga."""
    for p in ed.piezas:
        if cuales(p) and p.azar < parte_de:
            p.dano = desde + (hasta - desde) * p.azar / parte_de


def espera(p, desde, corre, dura=1.6):
    """Un objeto grande que espera a la vista, parado a un costado, y lo llevan a su lugar."""
    p.modo, p.dura, p.espera, p.desde, p.giro = TRAE, dura, desde, V(corre), V((0, 0, 0))


def unir(ed, *partes, hasta=.12):
    """Un techo que en el modelo no llega a tocar su pared (a más de un centésimo) se agarraba de cualquier cosa y se armaba al final: lo que quedó suelto
    adentro de una de esas partes se une a lo más cercano de ella que sí llega al piso. partes = nombres, o tuplas de nombres que van juntos."""
    for n in partes:
        n = (n,) if isinstance(n, str) else n
        ps = [p for p in ed.piezas if p.parte and p.parte[0] in n and p.mat not in ("hueco", "planta")]
        suyas, grupos, visto = {p.id for p in ps}, [], set()
        for p in ps:
            if p.id in visto:
                continue
            g, cola = [], [p.id]
            while cola:
                k = cola.pop()
                if k not in visto:
                    visto.add(k)
                    g.append(k)
                    cola += [v for v in ed.toca[k] if v in suyas and v not in visto]
            grupos.append(g)
        grupos.sort(key=lambda g: min(ed.piezas[k].lo.z for k in g))
        for i, g in enumerate(grupos[1:], 1):
            otros = [k for h in grupos[:i] for k in h]
            lejos = lambda a, b: sum(max(a.lo[e] - b.hi[e], b.lo[e] - a.hi[e], 0) ** 2 for e in range(3)) ** .5
            for d, a, b in sorted((lejos(ed.piezas[a], ed.piezas[b]), a, b) for a in g for b in otros)[:3]:
                if d < hasta:
                    ed.toca[a][b] = ed.toca[b][a] = .011


def ordenar(ed, plan, juntas=(), huecos=None):
    """El plan de nuevo, con las partes ya unidas. huecos = {parte: la que la tapa}: al desarmar, la oscuridad de adentro se va .15 antes de su turno
    (PZ_FORRO, en el sombreador), así que va después de ese techo; si no, queda un cuadrado negro arriba de todo."""
    unir(ed, *juntas)
    ed.ordenar(plan)
    for parte, techo in (huecos or {}).items():
        t = min(.94, max(p.turno for p in ed.piezas if es(p, techo) and p.mat != "hueco") + .14)
        for p in ed.piezas:
            if p.mat == "hueco" and es(p, parte):
                p.turno = max(p.turno, t)


def atrasadas(ed, plan):
    """Para mirar al ajustar: qué partes quedaron más de .05 después de su tramo."""
    r = {}
    for p in ed.piezas:
        k = p.parte if p.parte in plan else p.parte[0] if p.parte else p.junta
        t = plan.get(k, plan["*"])
        fin = max([t[1]] + [b for _, b in (t[2].values() if len(t) > 2 else ())])
        if p.turno > fin + .05 and p.mat != "hueco":
            r.setdefault(k, []).append(round(p.turno, 2))
    print("  ATRASADAS:", {k: (len(v), min(v), max(v)) for k, v in r.items()}, flush=True)


def nombrar(ed, cual, parte):
    """Lo que hizo una función que recibe dos mallas queda sin nombre: Marcas no lo ve. Antes de ordenar()."""
    for p in ed.piezas:
        if p.parte is None and not p.junta and cual(p):
            p.parte = (parte, 0)


def suelo(ps):
    """Lo que es terreno (una loma, el patio, el espino amontonado): crece, no se cae y se hunde al final. Como objeto entero, no le tapan los bordes:
    a una lámina en ronda le ponían un abanico de lado a lado, que se veía como un disco oscuro sobre el patio."""
    for p in ps:
        p.mat, p.junta = "tierra", p.junta or "suelo"


def aros(ed):
    """Un aro de varas acostado: lo mismo, que no le tapen el medio."""
    for p in ed.piezas:
        if not p.junta and p.mat == "madera" and len(p.tris) >= 40 and min(p.tam.x, p.tam.y) > .25 and p.tam.z < .12 and p.area < .30 * p.tam.x * p.tam.y:
            p.junta = "aro"


def polar(a, r):
    return r * math.cos(math.radians(a)), r * math.sin(math.radians(a))


def mastil(ed):
    """El palo de la bandera de un pueblo: se para y se tumba entero, con todo lo que lleva arriba. El pie de piedra queda."""
    palo = max(ed.piezas, key=lambda p: p.largo)
    fuera = V((.78, -.62, 0))
    for p in ed.piezas:
        if p is palo or p.lo.z > .3:
            p.cae = dict(corre=V((.05, -.04, .035)), giro=V((0, 0, 1)).cross(fuera) * (math.pi / 2 - .02), seg=1.05, espera=.55, centro=V((0, 0, 0)), sube=-1.0, alto=.05)
            p.turno, p.dura, p.modo, p.pivote, p.desde, p.giro = palo.turno, palo.dura, palo.modo, palo.pivote, palo.desde, palo.giro


def juntar(ed, tejas=(.40, .30), minimo=5e-4):
    """Los cuerpos del derrumbe de nuevo, sin lo que suelo() volvió tierra (si no, el piso se iba volando con una laja), y más grandes (tejas: ancho y alto del pedazo de techo que cae junto): con techos de muchas tejas es lo que más pesa en la
    placa. Al final de turnos()."""
    from armado import derrumbe
    derrumbe.agrupar(ed, minimo, tejas)
    print(f"  cuerpos: {len(ed.cuerpos)} de {len(ed.piezas)} piezas", flush=True)


def pegar(ed, cual):
    """Lo chico que cual(p) diga cae con lo más cercano que no lo sea. La simulación empieza dormida, y al remate de un mástil, que no toca bien a nada, no lo despertaba
    nadie: quedaba en el aire. Después de juntar()."""
    chicas = [p for p in ed.piezas if p.cuerpo >= 0 and cual(p)]
    otras = [p for p in ed.piezas if p.cuerpo >= 0 and not cual(p) and p.mat != "tierra"]
    assert chicas, "pegar(): no hay ninguna"
    print("  pegadas:", [(p.parte, tuple(round(v, 2) for v in p.c)) for p in chicas][:12], flush=True)
    for p in chicas:
        p.cuerpo = min(otras, key=lambda q: sum(max(p.lo[e] - q.hi[e], q.lo[e] - p.hi[e], 0) ** 2 for e in range(3))).cuerpo
    num = {k: i for i, k in enumerate(sorted({p.cuerpo for p in ed.piezas if p.cuerpo >= 0}))}
    ed.cuerpos = [[] for _ in num]
    for p in ed.piezas:
        if p.cuerpo >= 0:
            p.cuerpo = num[p.cuerpo]
            ed.cuerpos[p.cuerpo].append(p)


def livianas(ed, cuanto=.5, *partes):
    """A la mitad más chica de las varas y piedras de esas partes no se le agregan los lados de adentro: sueltas miden pocos centésimos y no se ve, y pesan en
    el disco igual que las grandes. Al final de ajustar(), y con "chica" en SIN_REVES."""
    ps = sorted((p for p in ed.piezas if not p.hoja and not p.junta and p.mat in ("piedra", "madera", "teja") and (not partes or es(p, *partes))), key=lambda p: p.area)
    for p in ps[:int(len(ps) * cuanto)]:
        p.parte = ("chica", 0)
