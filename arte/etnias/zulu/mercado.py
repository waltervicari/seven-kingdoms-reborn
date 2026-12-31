"""El mercado zulú, de 3x3 casilleros: la plaza, los puestos, el gancho, el carro y el camello son los del neutro (arte/edificios/mercado.py).

El toldo de la izquierda sigue siendo una vela tendida, del color del reino, pero las franjas crudas son cueros de vaca cosidos; el de la derecha es un techo redondo de
paja en punta, sobre troncos descortezados, con la pollera del reino. En lugar de los toneles hay ollas negras de cerveza y cestos, y en el suelo, un cuero.
Semilla 1220, la del neutro. GPL-3.0-or-later. Parte de 7k-moderno.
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
from edif import F, Z  # noqa: E402
from malla import ARRIBA, V, alto_reg, ancho_reg, pieza, por, uvr  # noqa: E402

N = E.neutro("mercado")
P, C = N.P, V((N.PICO.x, N.PICO.y, 0))
R, ZE, ZP = .72, .98, 1.72                  # el techo de paja: su alero y su punta
for _n, _q in list(N.PUNTAS_B.items()):     # las sogas se atan al alero
    _d = V((_q.x - C.x, _q.y - C.y, 0)).normalized()
    N.PUNTAS_B[_n] = C + _d * (R - .05) + ARRIBA * (ZE + .02)
N.BANDAS_A[:] = [(0, .12, "manto"), (.12, .31, "piel"), (.31, .56, "manto"), (.56, .75, "pinta"), (.75, 1, "manto")]
_cosido = N.pano_cosido


@pieza
def pano_cosido(m, f, us, v0, v1, nv, reg, ancho, largo, atraviesa):
    """Los cueros van cosidos de a tres, a lo ancho: cada uno con sus manchas."""
    if reg not in ("piel", "pinta"):
        return _cosido(m, f, us, v0, v1, nv, reg, ancho, largo, atraviesa)
    lw, lh, k = ancho_reg(reg) - .03, alto_reg(reg) - .03, 3
    n = len(us) - 1
    for q in range(k):
        a, b = n * q // k, n * (q + 1) // k
        da, r = q % 2, "piel" if (q + (reg == "pinta")) % 2 else "pinta"
        lw, lh = min(.50, ancho_reg(r) - .03), min(.26, alto_reg(r) - .03)
        u0, w0 = m.r.uniform(.01, max(.011, ancho_reg(r) - lw - .015)), m.r.uniform(.01, max(.011, alto_reg(r) - lh - .015))
        ini, fin = us[a], us[b]
        N.tela(m, lambda u, v: f(u, v) + ARRIBA * (.003 + .002 * da), us[a:b + 1], N.rango(v0 - .006, v1 + .006, nv), r,
               lambda u, v: (u0 + lw * (u - ini) / (fin - ini), w0 + lh * min(1, max(0, (v - v0) / (v1 - v0)))), lambda u, v: por((1.0, .95, .88), N._sol(f(u, v), 1.02)))


@pieza
def toldo_punta(m):
    """El techo redondo de paja, sobre cuatro troncos."""
    for x, s in ((.32, -1.36), (1.22, -1.38), (1.20, -.60), (.40, -.56)):
        F.palo_claro(m, P(x, s, -.03), P(x, s, ZE + .14), .036, .030, por(F.TRONCO, m.r.uniform(.92, 1.08)), .02, 7, 2)
    E.techo_paja(m, E.Cono(R, ZP - ZE, C + ARRIBA * ZE, 12, 99.0, .16), 6, (.58, .80), "reino", n=40, mechas=.5)


def ribete_punta(m):
    """La paja no lleva ribete."""


def remiendos(m):
    """Los del neutro van sobre el toldo que acá es de paja."""


def collar(m):
    """La punta ya va atada."""


@pieza
def tonel(m, x, s, r=.2, h=.34, dentro=None):
    """Una olla negra de cerveza, de boca ancha, o un cesto si trae pescado."""
    c = P(x, s)
    peces = dentro == "peces"
    reg, t = ("cesto", (1.05, .92, .72)) if peces else ("olla", por((1.15, 1.02, .92), m.r.uniform(.9, 1.1)))
    m.torno(c, [(r * .58, 0), (r * .90, h * .18), (r, h * .45), (r * .94, h * .72), (r * .76, h * .92), (r * .74, h)], 16, reg, t)
    m.torno(c + ARRIBA * h, [(r * .74, 0), (r * .66, .004), (r * .60, -.05)], 16, reg, por(t, .55))
    if dentro is None:
        m.torno(c + ARRIBA * (h - .006), [(r * .80, 0), (r * .78, .020), (r * .30, .050), (.001, .062)], 14, "cesto", (1.10, .96, .74))
    elif peces:
        for i in range(8):
            a = 2.4 * i + m.r.uniform(-.3, .3)
            N.pez(m, c + V((math.cos(a) * r * (.12 + .05 * i), math.sin(a) * r * (.12 + .05 * i), h - .010 + .010 * (i % 3))), .5 + m.r.uniform(-.7, .7) + math.pi * (i % 2), r * .85)
    elif dentro == "agua":
        m.cara([c + V((r * .67 * math.cos(6.2832 * i / 10), r * .67 * math.sin(6.2832 * i / 10), h - .024)) for i in range(10)], [uvr("lienzo", .16 + .05 * math.cos(6.2832 * i / 10), .16 + .05 * math.sin(6.2832 * i / 10)) for i in range(10)], ARRIBA, (1.15, .92, .72))
    else:
        N.monton(m, c + ARRIBA * (h - .024), r * .66, .085, "granos", dentro, .7 if dentro in (N.MANZANA, N.ACEITUNA) else 1.7)


@pieza
def alfombra_suelo(m, x, s, w, d, giro, tono=1.0):
    """Un cuero tendido en el suelo."""
    with N.en(m, x, s, giro):
        E.cuero(m, (-w / 2, -d / 2, .014), (w / 2, -d / 2, .014), (w / 2, d / 2, .014), (-w / 2, d / 2, .014), "pinta", .004)


E.cambiar(N, pano_cosido, toldo_punta, ribete_punta, remiendos, collar, tonel, alfombra_suelo)

if __name__ == "__main__":
    obra = E.variante("mercado", ("vasija", "cesto", "craneo", "lanza", "cola", "arco_paja", "cuero", "isihlangu", "cuerno"), ajustar=E.quietas)
    # el techo redondo tiene sus cuatro palos: primero se suelta, si no sale para arriba, y después se tumban para donde va todo
    PIES = [P(.32, -1.36), P(1.22, -1.38), P(1.20, -.60), P(.40, -.56)]
    for g, h in zip(obra.GUIONES, ((-.35, -1), (-1, -.15))):
        g += [(.0, "afloja", dict(donde=(*C.xy, ZE + .3), velocidad=4, hasta=.03, alcance=1.0, salvo=())), *((.15 + .10 * k, "voltea", dict(parte="toldo_punta", donde=tuple(q.xy), hacia=h, dura=.75, angulo=.36)) for k, q in enumerate(PIES))]
        g.sort(key=lambda q: q[0])
    taller.sacar("zulu_mercado", N.armar, (1024, 1024), N.SEM, salida=etnia.carpeta(D), extras=lambda: (N.al_viento(), N.camello("juego")), extras_lejos=lambda: N.camello("lejos"),
                 lugares={n: (x, -s) for n, (x, s, _) in N.SUELTOS.items()}, obras=taller.con_obra({"mercado": obra}, sys.modules[__name__], N, E, F, Z, N.O, N.plaza))
    N.anotar_variantes(f"edificios/edificio4_etnia{D.RAZA}.tscn")
