"""El mercado maya, de 3x3 casilleros: la plaza, los puestos, el gancho, el carro y el camello son los del neutro (arte/edificios/mercado.py).

El toldo de la izquierda sigue siendo una vela tendida, del color del reino, pero con las franjas de grecas de sus mantas; el de la derecha es una palapa redonda de
palma sobre horcones, con la olla en la punta y la guarda del reino debajo del alero. En lugar de los toneles hay tinajas de barro y canastos; las piedras
verdes del cajón son jade. Semilla 1220, la del neutro. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).parents[1]), str(pathlib.Path(__file__).parent / "modulos")]
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import edif as E  # noqa: E402
import malla  # noqa: E402
import taller  # noqa: E402
from edif import F, PALO, Y  # noqa: E402
from malla import ARRIBA, V, alto_reg, ancho_reg, pieza, por, uvr  # noqa: E402

N = E.neutro("mercado")
P, C = N.P, V((N.PICO.x, N.PICO.y, 0))
R, ZE, ZP = .70, 1.00, 1.70                 # la palapa: su alero y su punta
for _n, _q in list(N.PUNTAS_B.items()):     # las sogas se atan al alero
    _d = V((_q.x - C.x, _q.y - C.y, 0)).normalized()
    N.PUNTAS_B[_n] = C + _d * (R - .05) + ARRIBA * (ZE + .02)
N.BANDAS_A[:] = [(0, .12, "manto"), (.12, .30, "greca"), (.30, .57, "manto"), (.57, .75, "greca"), (.75, 1, "manto")]
_cosido = N.pano_cosido


@pieza
def pano_cosido(m, f, us, v0, v1, nv, reg, ancho, largo, atraviesa):
    if reg != "greca":
        return _cosido(m, f, us, v0, v1, nv, reg, ancho, largo, atraviesa)
    al = alto_reg("greca") - .008
    N.tela(m, lambda u, v: f(u, v) + ARRIBA * .0025, us, N.rango(v0 - .004, v1 + .004, nv), reg, lambda u, v: (.01 + min(ancho, ancho_reg("greca") - .02) * u, .004 + al * min(1, max(0, (v - v0) / (v1 - v0)))), lambda u, v: N._sol(f(u, v), 1.12))


@pieza
def toldo_punta(m):
    """La palapa redonda."""
    for x, s in ((.32, -1.36), (1.22, -1.38), (1.20, -.60), (.40, -.56)):
        q = P(x, s)
        E.horcon(m, q, ZE + .13, .030)
    with Y.puesto(m, C.x, C.y, 0):
        Y.techo_palma(m, R, R, R, ZE, ZP, 0, tono=Y.DORADA, panza=.14, corona=.12, vetas=.18, oscuras=.30, pisos=4, flecos=.6, sem=88.0)
        Y.olla_punta(m, (0, 0, ZP), .058, reino=True)


@pieza
def ribete_punta(m):
    """La guarda del reino, colgada del alero."""
    P0 = E.ronda(R - .085, 20, C)
    F.faja(m, P0, P0, ZE - .150, ZE + .010, "greca", 1.12)
    P1 = list(reversed(P0))
    n = len(P1)
    for i in range(n):                              # el revés
        a, b = P1[i], P1[(i + 1) % n]
        q = [a + ARRIBA * (ZE - .15), b + ARRIBA * (ZE - .15), b + ARRIBA * (ZE + .01), a + ARRIBA * (ZE + .01)]
        q = [v + (C - v).normalized() * .004 - ARRIBA * (C - v).normalized().z * .004 for v in q]
        m.cara(q, [uvr("lona", .1, .1), uvr("lona", .3, .1), uvr("lona", .3, .2), uvr("lona", .1, .2)], C - (a + b) / 2, (.55, .48, .40))


def remiendos(m):
    """Los del neutro van sobre el toldo que acá es de palma."""


def collar(m):
    """La punta de la palapa ya tiene su olla."""


@pieza
def tonel(m, x, s, r=.2, h=.34, dentro=None):
    """Una tinaja de barro de boca ancha o, si trae pescado, un canasto."""
    c = P(x, s)
    if dentro == "peces":
        Y.canasto(m, x, -s, r, h * .72)
        for i in range(8):
            a = 2.4 * i + m.r.uniform(-.3, .3)
            N.pez(m, c + V((math.cos(a) * r * (.15 + .05 * i), math.sin(a) * r * (.15 + .05 * i), h * .68 + .010 * (i % 3))), .5 + m.r.uniform(-.7, .7) + math.pi * (i % 2), r * .9)
        return
    t = por((1.0, .76, .60), m.r.uniform(.88, 1.10))
    m.torno(c, [(r * .50, 0), (r * .82, h * .18), (r, h * .46), (r * .90, h * .72), (r * .68, h * .86), (r * .66, h * .92), (r * .80, h)], 16, "arcilla", t)
    m.torno(c + ARRIBA * h, [(r * .80, 0), (r * .70, .004), (r * .60, -.05)], 16, "arcilla", por(t, .6))
    if dentro is None:
        m.torno(c + ARRIBA * (h - .004), [(r * .84, 0), (r * .84, .022), (r * .20, .040), (r * .16, .075), (.001, .080)], 14, "arcilla", por(t, 1.12))
    elif dentro == "agua":
        z, q = c + ARRIBA * (h - .030), lambda i, j: (r * .34 * j * math.cos(6.2832 * i / 12), r * .34 * j * math.sin(6.2832 * i / 12))
        m.grilla(lambda i, j: (z + V((*q(i, j), 0)), uvr("liquido", .16 + q(i, j)[0] * .4, .16 + q(i, j)[1] * .4), por((.98, 1.0, 1.16), (1.25, 1.05, .42)[j])), 12, 2, hacia=ARRIBA)
    else:
        N.monton(m, c + ARRIBA * (h - .030), r * .70, .085, "granos", dentro, .7 if dentro in (N.MANZANA, N.ACEITUNA) else 1.7)


@pieza
def alfombra_suelo(m, x, s, w, d, giro, tono=1.0):
    """Un petate tendido."""
    lw, lh = min(w, ancho_reg("petate") - .02), min(d, alto_reg("petate") - .02)
    with N.en(m, x, s, giro):
        m.grilla(lambda i, j: (V(((i / 6 - .5) * w, (j / 3 - .5) * d, .010 + .010 * N.ruido((i * .6, j * .7, 1), 1.3, x))), uvr("petate", .01 + lw * i / 6, .01 + lh * j / 3), (1.1, 1.0, .84)), 6, 3, hacia=ARRIBA)


E.cambiar(N, pano_cosido, toldo_punta, ribete_punta, remiendos, collar, tonel, alfombra_suelo)

if __name__ == "__main__":
    obra = E.variante("mercado", ("olla", "canasto", "punta_pedernal", "collar", "mascaron"), ajustar=E.quietas)
    # el techo redondo tiene sus cuatro palos: primero se suelta, si no sale para arriba, y después se tumban para donde va todo
    PIES = [P(.32, -1.36), P(1.22, -1.38), P(1.20, -.60), P(.40, -.56)]
    for g, h in zip(obra.GUIONES, ((-.35, -1), (-1, -.15))):
        g += [(.0, "afloja", dict(donde=(*C.xy, ZE + .3), velocidad=4, hasta=.03, alcance=1.0, salvo=())), *((.15 + .10 * k, "voltea", dict(parte="toldo_punta", donde=tuple(q.xy), hacia=h, dura=.75, angulo=.36)) for k, q in enumerate(PIES))]
        g.sort(key=lambda q: q[0])
    taller.sacar("maya_mercado", N.armar, (1024, 1024), N.SEM, salida=etnia.carpeta(D), extras=lambda: (N.al_viento(), N.camello("juego")), extras_lejos=lambda: N.camello("lejos"),
                 lugares={n: (x, -s) for n, (x, s, _) in N.SUELTOS.items()}, obras=taller.con_obra({"mercado": obra}, sys.modules[__name__], N, E, F, Y, N.O, N.plaza))
    N.anotar_variantes(f"edificios/edificio4_etnia{D.RAZA}.tscn")
