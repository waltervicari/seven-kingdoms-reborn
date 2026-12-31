"""El mercado vikingo de 3x3: la plaza, los puestos, la caravana, el carro y los toneles en los mismos lugares que el neutro (arte/edificios/mercado.py). Lo que
cambia es lo que se ve de lejos:
  la vela     una tienda de barco, como la del fuerte y las de Gokstad: a dos aguas, a rayas de la cumbrera al suelo, con las tablas del hastial cruzadas y
              talladas en cabeza de animal
  la punta    las rayas bajan del palo, como en una vela, y arriba lleva una cabeza de dragón
  los palos   con la punta tallada, y un escudo redondo en los de afuera
Se arma con las funciones del neutro: acá se cambian las que son otras, con el mismo nombre. Medidas en casilleros, frente al sur (-Y), Z arriba.
Semilla 4220. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).parents[1]), str(pathlib.Path(__file__).parent / "comun")]
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import naves as J  # noqa: E402    antes que el neutro
import malla  # noqa: E402
import partes as Q  # noqa: E402
import taller  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por  # noqa: E402

N = J.neutro("mercado")
P, rango, cerca = N.P, N.rango, J.cerca
N.PUNTAS_A = {"bl": P(-1.03, -1.42, .98), "br": P(.15, -1.235, 1.02), "fr": P(-.375, -.325, .90), "fl": P(-1.275, -.555, .98)}
CUMBRE = .74                                  # cuánto sube la cumbrera de la tienda por encima de sus puntas
N.VIEJA = (.80, .72, .64)


def sup_a(u, v):
    """La tienda de la izquierda: dos aguas de lona tirante, con la cumbrera de este a oeste. u, de una punta a la otra; v, del fondo (0) al frente (1)."""
    A = N.PUNTAS_A
    q = A["bl"].lerp(A["br"], u).lerp(A["fl"].lerp(A["fr"], u), v)
    t, su = abs(2 * v - 1), math.sin(math.pi * u)
    h = CUMBRE * (1 - t) - .045 * math.sin(math.pi * t) - .030 * su * (1 - t)      # la lona afloja a media caída, y la vara se vence
    h += .010 * math.sin(u * 34 + 4 * t) * math.sin(math.pi * t) + .020 * math.sin(u * 5) * t
    return q + ARRIBA * h


N.sup_a = sup_a
RAYAS = [(i / 9, (i + 1) / 9, "manto" if i % 2 == 0 else "lona") for i in range(9)]


def toldo_vela(m):
    n = cerca(16, 8)
    for a, b, reg in RAYAS:
        N.pano_cosido(m, lambda s, t: sup_a(t, s), rango(0, 1, n), a, b, cerca(3, 2), reg, 1.95 if reg == "manto" else 1.55, (b - a) * 1.15, True)


def toldo_punta(m):
    nt, nr = cerca(5, 3), cerca(14, 6)
    for k in range(5):
        f = N.sup_b(k)
        for a, b, reg in ((0, .5, "manto"), (.5, 1, "lona")):
            N.pano_cosido(m, lambda s, t: f(t, s), rango(.045, 1, nr), a, b, nt, reg, .78, .33, True)


@pieza
def tijeras(m):
    """Las tablas de los dos hastiales de la tienda, cruzadas arriba y talladas; y la vara de la cumbrera."""
    for u, fuera in ((-.012, -1), (1.012, 1)):
        c = sup_a(u, .5)
        for k, v in enumerate((0, 1)):
            a = sup_a(u, v)
            lado = (sup_a(u, 1) - sup_a(u, 0)).cross(ARRIBA).normalized()
            lado = lado if lado.x * fuera > 0 else -lado
            o = lado * (.018 + .024 * k)
            a = V((a.x, a.y, a.z)) - ARRIBA * .02
            d = (c + ARRIBA * .02 - a).normalized()
            fin = c + ARRIBA * .02 + d * .17
            m.viga(a - d * .06 + o, fin + o, .024, .066, reg="talla", bisel=0, tono=por(J.VIGA, m.r.uniform(.96, 1.08)))
            Q.cabeza(m, fin + o, d, lado, .055, .030, por(J.VIGA, 1.08))
    m.tubo(sup_a(-.05, .5) - ARRIBA * .010, sup_a(1.05, .5) - ARRIBA * .010, .022, .020, 7, tono=por(J.VIGA, .95))


def ribete_vela(m):
    n = cerca(18, 8)
    for f in (lambda t, e: sup_a(t, 1 - e), lambda t, e: sup_a(1 - e, t), lambda t, e: sup_a(e, t), lambda t, e: sup_a(t, e)):
        N.ribete(m, *N._borde(f, n))
    tijeras(m)


@pieza
def collar(m):
    """Donde el palo levanta la tela, una vuelta de soga; y arriba, la cabeza de dragón que mira al sur."""
    a, b, r = N.PALOS["punta"]
    m.torno(N.PICO - ARRIBA * .055, [(r * 1.9, 0), (r * 1.75, .02), (r * 1.45, .045), (r * 1.02, .06)], 10, "cuerda", 1.0)
    N.nudo(m, N.PICO + ARRIBA * .035, ARRIBA, r * 1.0, 3)
    J.dragon(m, b - ARRIBA * .02, (-.35, -1, 0), [(.0, .0, .040, .036), (.0, .08, .046, .036), (.030, .15, .050, .034)], .072, segs=5, franja="talla", tono=por(J.VIGA, 1.05))


_palo = N.palo


@pieza
def palo(m, cual):
    """Los mismos palos; los de las puntas de los toldos terminan en una cabeza tallada, y los de afuera llevan un escudo."""
    _palo(m, cual)
    a, b, r = N.PALOS[cual]
    fuera = {"adelante": V((-.6, -.8, 0)), "atras": V((-1, .1, 0)), "este": V((.7, -.7, 0))}.get(cual)
    if fuera:
        lado = fuera.cross(ARRIBA).normalized()
        Q.cabeza(m, b - ARRIBA * .02, ARRIBA + fuera * .25, lado, .058, .040, por(J.VIGA, 1.0))
        if cual != "atras":
            frente = V((-.25 if cual == "adelante" else .25, -1, .12)).normalized()
            Q.rodela(m, N.en_palo(cual, .72) + V((frente.x, frente.y, 0)) * (r + .022), frente, .115)


for f in (toldo_vela, toldo_punta, ribete_vela, collar, palo):
    setattr(N, f.__name__, f)
N.Malla = lambda semilla=1: Malla(4220 if semilla == 1220 else semilla)
ENTERAS = (*N.ENTERAS, "tijeras", "rodela", "cabeza")


def armar():
    return N.armar()


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/mercado_obra.py", juntas=ENTERAS, partes={"tijeras": (.385, .400), "sogas": (.600, .650)})
    taller.sacar("vikinga_mercado", armar, (1024, 1024), N.SEM, salida=etnia.carpeta(D), extras=lambda: (N.al_viento(), N.camello("juego")), extras_lejos=lambda: N.camello("lejos"),
                 lugares={n: (x, -s) for n, (x, s, _) in N.SUELTOS.items()},
                 obras=taller.con_obra({"mercado": obra}, sys.modules[__name__], N, J, J.F, Q, J.O, N.plaza))
    N.anotar_variantes("edificios/edificio4_etnia4.tscn")
