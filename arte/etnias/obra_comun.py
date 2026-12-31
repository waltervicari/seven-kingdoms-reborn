"""Lo que comparten las obras de los fuertes y las sedes de las etnias: puntos del edificio derecho llevados al mapa, los pedidos más usados de un derrumbe, y las
armas gigantes, que esperan acostadas y se paran de a una. Los datos de cada edificio están en su NOMBRE_obra.py; cómo anda todo, en docs/obra-y-derrumbe.md.
x al este, y al norte, z arriba, en casilleros desde el centro. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

from armado.piezas import ALZA, TRAE, V


class Plano:
    """Un edificio que se modela derecho y queda girado: todos los lugares se dicen en el derecho."""

    def __init__(s, grados=0.0, muro=(), centro=(0.0, 0.0)):
        """muro = las partes que quedan en pie como un cuenco cuando lo demás ya cayó. centro = dónde está, en el mapa, el (0, 0) del derecho."""
        s.g, s.muro, s.centro = math.radians(grados), muro, V((*centro, 0))

    def gira(s, u, v, z=0.0):
        """Para dónde queda una dirección del derecho."""
        return V((u * math.cos(s.g) - v * math.sin(s.g), u * math.sin(s.g) + v * math.cos(s.g), z))

    def aca(s, u, v, z=0.0):
        return s.gira(u, v, z) + s.centro

    # ---------- los derrumbes
    def afloja(s, cuando, p, velocidad=2.4, alcance=1.0, hasta=.05, salvo=None):
        return cuando, "afloja", dict(donde=tuple(s.aca(*p)), velocidad=velocidad, hasta=hasta, alcance=alcance, salvo=s.muro if salvo is None else salvo)

    def saca(s, cuando, caja, z, desde, lejos=.22):
        """Le saca el pie a lo que está en caja = (u0, u1, v0, v1), para el lado contrario de 'desde'."""
        u0, u1, v0, v1 = caja
        e = [s.aca(u, v) for u in (u0, u1) for v in (v0, v1)]
        return cuando, "revienta", dict(caja=((min(p.x for p in e), min(p.y for p in e), z[0]), (max(p.x for p in e), max(p.y for p in e), z[1])), desde=tuple(s.aca(*desde)), lejos=lejos)

    def cede(s, cuando, donde, hacia, r=.30, z=(.05, .50), lejos=.20):
        """Le saca el pie a una torre (r = su medio lado) del lado de 'hacia': se vuelca para ahí."""
        c, h = s.aca(*donde[:2]), s.gira(*hacia).normalized()
        m = c + h * r * .60
        return cuando, "revienta", dict(caja=((m.x - r * .85, m.y - r * .85, z[0]), (m.x + r * .85, m.y + r * .85, z[1])), desde=tuple(c - h * r + V((0, 0, z[0]))), lejos=lejos)

    def empuja(s, cuando, p, hacia, fuerza=20, alcance=1.3, dura=.5):
        """Un soplo arriba, para el lado de 'hacia'."""
        return cuando, "empuja", dict(donde=tuple(s.aca(*p) - s.gira(*hacia).normalized() * .75), fuerza=fuerza, alcance=alcance, dura=dura)

    def sienta(s, cuando, caja, z, lejos=.14):
        u0, u1, v0, v1 = caja
        return s.saca(cuando, caja, z, ((u0 + u1) / 2, (v0 + v1) / 2), lejos)

    def tramo(s, cuando, u, v, z=(.0, .30), lejos=.27, r=.30):
        """Un pedazo del muro de una obra baja, para afuera."""
        c = s.aca(u, v)
        return cuando, "revienta", dict(caja=((c.x - r, c.y - r, z[0]), (c.x + r, c.y + r, z[1])), desde=tuple(c * .8), lejos=lejos)

    def voltea(s, cuando, parte, pie, hacia, dura=.7, angulo=.32):
        q, h = s.aca(*pie[:2]), s.gira(*hacia)
        return cuando, "voltea", dict(parte=parte, donde=(q.x, q.y), hacia=(h.x, h.y), dura=dura, angulo=angulo)


class Armas:
    """Las armas gigantes del muro del oeste. pies = dónde se clava cada una, de sur a norte; juntas = las funciones que las hacen."""

    def __init__(s, plano, pies, juntas, parte="armas"):
        s.p, s.pies, s.juntas, s.parte, n = plano, pies, juntas, parte, len(pies)
        s.hacia = [(1, .14 - .60 * i / (n - 1)) for i in range(n)]      # para adentro: para afuera caerían sobre el vecino

    def caen(s, orden, desde=.0, cada=.09):
        return [s.p.voltea(desde + cada * k, s.parte, s.pies[i], s.hacia[i]) for k, i in enumerate(orden)]

    def _pie(s, ed, p):
        q = [ed.m.P[i] for i in p.ids if ed.m.P[i].z < p.lo.z + .08]
        return sum(q, V((0, 0, 0))) / len(q)

    def cuales(s, ed):
        """{número: pieza}, de sur a norte."""
        ps = [p for p in ed.piezas if p.parte and p.parte[0] == s.parte and p.junta in s.juntas]
        assert len(ps) == len(s.pies), f"hay {len(ps)} armas y tendrían que ser {len(s.pies)}"
        atras = s.p.gira(0, 1)
        return dict(enumerate(sorted(ps, key=lambda p: s._pie(ed, p).dot(atras))))

    def turnos(s, ed, desde=.700, cada=.0225):
        """De a una y de norte a sur; las varas que las atan, cuando están las dos que juntan. Al final hay que llamar a ed.apoyar()."""
        quien = s.cuales(ed)
        va = lambda i: desde + cada * (len(quien) - 1 - i)
        for i, p in quien.items():
            p.turno, p.tarda = va(i), .030
        for p in ed.piezas:
            if p.parte and p.parte[0] == s.parte and not p.junta:
                cerca = sorted(quien, key=lambda i: (s.p.aca(*s.pies[i]) - V((p.c.x, p.c.y, 0))).length)
                p.turno = va(min(cerca[:2] if p.largo > .2 else cerca[:1])) + .034

    def esperan(s, ed, x=-1.50, desde=.640):
        """Acostadas a lo largo del muro, con la punta al sur y adentro de la huella; al pararlas, el pie va a su lugar."""
        quien = s.cuales(ed)
        for i, p in quien.items():
            pie, k = s._pie(ed, p), len(quien) - 1 - i
            punta = max((ed.m.P[j] for j in p.ids), key=lambda q: q.z)
            eje, largo = (punta - pie).normalized(), (punta - pie).length
            e, a = eje.rotation_difference(s.p.gira(0, -1, .01).normalized()).to_axis_angle()
            espera = s.p.aca(x - .10 * (k % 3), min(1.45, largo / 2), .07 + .15 * ((len(quien) - 1 - k) // 3))
            p.modo, p.dura, p.espera, p.pivote = ALZA, 1.9, desde + .004 * i, pie.copy()
            p.giro, p.desde = V(e) * a, espera - V((pie.x, pie.y, 0))
            p.hacia = s.p.gira(*s.hacia[i])


def escudo(ed, plano, parte, turno_espera=.800, corre=-.62):
    """El escudo gigante espera apoyado en el muro, del lado del portón, y lo corren hasta su lugar."""
    for p in ed.piezas:
        if (p.junta == parte or p.parte and p.parte[0] == parte) and p.junta:
            p.modo, p.dura, p.espera, p.desde, p.giro = TRAE, 1.6, turno_espera, plano.gira(corre, -.04) - V((0, 0, .03)), V((0, 0, 0))


def firmes(ed, partes, rangos=()):
    """Lo que sostiene, con el daño no se cae."""
    for p in ed.piezas:
        if p.rango in rangos or p.parte and p.parte[0] in partes:
            p.dano = 9.0


def faltan(ed, parte, cuantas=.35, desde=.18, mas=1.0, si=lambda p: True):
    """De esa parte, algunas piezas se pierden con el daño."""
    for p in ed.piezas:
        if p.parte and p.parte[0] == parte and p.azar < cuantas and si(p):
            p.dano = desde + mas * p.azar


def terreno(u, plano, lado, pilas=True):
    """Lo de siempre alrededor de una obra: la traza, la tierra de la zanja, las piedras, los troncos y los caballetes. lado = medio lado de la huella."""
    aca, L = plano.aca, lado
    u.traza(2 * L - .06 if L < 1.8 else 2 * L - .16, banderas=False, turno=(0, .014), hasta=.110, grueso=2.2)
    u.tierra([(*aca(x * L, y * L).xy, .13) for x, y in ((-.50, -.98), (.98, -.40), (.98, .47), (.27, .98), (-.47, .98))], turno=(.014, .035), hasta=(.10, .20))
    if pilas:
        u.pila_piedra(*aca(-.62 * L, -.98 * L).xy, plano.g, (.10, .42), filas=(4, 1, 2))
        u.pila_piedra(*aca(.75 * L, -.97 * L).xy, plano.g + .3, (.12, .56), filas=(3, 2, 2), reg="mampo")
        u.pila_madera(*aca(.97 * L, .62 * L).xy, plano.g + math.pi / 2, (.36, .60), filas=(4, 2), turno=.050)
