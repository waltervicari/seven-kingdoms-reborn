"""El puerto vikingo de 3x3: la U del muelle con sus pasos de agua, la torre en el medio, los dos fuegos de la boca, el bote y la carga en los mismos lugares que
el neutro (arte/edificios/puerto.py). Lo que cambia es lo que se ve de lejos:
  el muelle   de madera: pilotes, troncos acostados y piso de tablas atravesadas; el agua pasa por vanos derechos
  la boca     una roda de barco con cabeza de dragón en cada esquina, mirando al agua
  la torre    pie de granito, tablas embreadas con vigas, una falda de tejuela y un techo en punta del reino, como las iglesias de madera
Se arma con las funciones del neutro: acá se cambian las que son otras, con el mismo nombre. Los puntos, con S(este, sur, alto). Semilla 4260.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).parents[1]), str(pathlib.Path(__file__).parent / "comun")]
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import naves as J  # noqa: E402    antes que el neutro
import malla  # noqa: E402
import obra as O  # noqa: E402
import partes as Q  # noqa: E402
import taller  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, uvr  # noqa: E402
from mathutils import Matrix  # noqa: E402

N = J.neutro("puerto")
cerca, S, TORRE = J.cerca, N.S, N.TORRE
PIE, MUELLE, ANCHO, HILADAS, Z1, Z2, Z3, R1, R2 = N.PIE, N.MUELLE, N.ANCHO, N.HILADAS, N.Z1, N.Z2, N.Z3, N.R1, N.R2
PILOTE, PISO = (.92, .80, .68), (1.42, 1.22, .98)           # los pilotes, mojados; el piso, gastado y gris claro
CUELLO = [(-.06, -.10, .165, .095), (.020, .06, .155, .092), (.050, .23, .140, .084), (.030, .39, .122, .074), (.080, .49, .104, .064)]


# ---------- el muelle ----------
@pieza
def pared(m, o, d, L, hiladas=HILADAS, tono=None, huecos=(), ancho=None, prof=.038, tosca=0):
    """Una cara de troncos acostados entre pilotes, con lo oscuro detrás. huecos = [(medio, radio, arranque)]: por ahí pasa el agua."""
    n = d.cross(ARRIBA)
    alto, dentro = hiladas[-1], n * -.022
    xs = sorted({0.0, L} | {q for c, r, _ in huecos for q in (c - r, c + r)})
    for a, b in zip(xs, xs[1:]):
        h = next((h for h in huecos if abs((a + b) / 2 - h[0]) < h[1]), None)
        z0 = h[2] + h[1] if h else PIE
        m.cara([o + d * p + dentro + ARRIBA * z for p, z in ((a, z0), (b, z0), (b, alto), (a, alto))], [uvr("tabla", .3 + p, min(.45, (alto - z) * .5 + .01)) for p, z in ((a, z0), (b, z0), (b, alto), (a, alto))], n, (.34, .28, .24))
        k = max(1, round((alto - (z0 if h else -.26)) / .125))
        desde = z0 if h else -.26
        for i in range(k):
            r = (alto - desde) / k * .53
            z = desde + (alto - desde) * (i + .5) / k
            m.tubo(o + d * (a - .01) - n * .020 + ARRIBA * z, o + d * (b + .01) - n * .020 + ARRIBA * z, r, r * m.r.uniform(.92, 1.0), 7, tono=por(J.TRONCO, m.r.uniform(.70, .98) * (1 if z > 0 else .72)), caps=(False, False))
    pil = {.03, L - .03, *(q for c, r, _ in huecos for q in (c - r - .025, c + r + .025))} if L > .30 else set()
    for x in sorted(pil):
        m.tubo(o + d * x + n * .012 + ARRIBA * PIE, o + d * x + n * .008 + ARRIBA * (alto + .02), .036, .032, 7, tono=por(PILOTE, m.r.uniform(.75, 1.05)), caps=(False, True))


@pieza
def ojo_de_agua(m, o, d, x, r, z, hondo, tono=None):
    """El paso del agua: un dintel de cada lado, y las paredes y el techo de adentro."""
    n = d.cross(ARRIBA)
    p = lambda a, c, h: o + d * (x + a) - n * c + ARRIBA * h
    for c in (-.004, hondo + .004):
        m.viga(p(-r - .06, c, z + r), p(r + .06, c, z + r), .050, .058, tono=por(J.VIGA, m.r.uniform(.7, .9)), bisel=.15)
    for s in (-1, 1):
        m.cara([p(s * r, 0, PIE), p(s * r, hondo, PIE), p(s * r, hondo, z + r), p(s * r, 0, z + r)], [uvr("tabla", .5 + a, b) for a, b in ((0, .4), (hondo, .4), (hondo, .02), (0, .02))], -d * s, (.34, .28, .24))
    m.cara([p(-r, 0, z + r), p(r, 0, z + r), p(r, hondo, z + r), p(-r, hondo, z + r)], [uvr("tabla", .5 + a, b) for a, b in ((0, .02), (2 * r, .02), (2 * r, .02 + hondo), (0, .02 + hondo))], -ARRIBA, (.28, .24, .20))


@pieza
def tapas(m, a, b, n, ancho=ANCHO, z=MUELLE, tono=None, largo=None):
    """El piso: tablas atravesadas, gastadas, cada una de un largo, sobre dos tirantes."""
    L, d = (b - a).length, (b - a).normalized()
    p = lambda x, c: a + d * x + n * (ancho * c) + ARRIBA * (z - .036)
    m.cara([p(0, -.5), p(L, -.5), p(L, .5), p(0, .5)], [uvr("hueco", .1, .05)] * 4, ARRIBA)
    k = max(2, round(L / cerca(.088, .15)))
    for i in range(k):
        x, w = L * (i + .5) / k, ancho / 2 + .040
        g = d * m.r.uniform(-.006, .006)
        e = ARRIBA * (z - .010 + m.r.uniform(-.004, .003))
        m.tabla(a + d * x - n * w * m.r.uniform(.94, 1.03) - g + e, a + d * x + n * w * m.r.uniform(.94, 1.03) + g + e, L / k - .005, .022, ARRIBA, por(PISO, m.r.uniform(.78, 1.12)))


@pieza
def cubo(m, x, z, lado, alto, tono=None, hueco=.17):
    """Las esquinas: un cajón de troncos trabados, lleno de piedra, con su piso de tablas y cuatro pilotes. En las de la boca, la roda con el dragón."""
    M = m.M
    m.M = M @ Matrix.Translation(S(x, z))
    for o, d, L in O.lados(lado, lado):
        pared(m, o, d, L, (*HILADAS[:-1], alto - .045), huecos=())
    tapas(m, V((-lado / 2, 0, 0)), V((lado / 2, 0, 0)), V((0, 1, 0)), lado - .04, alto - .005)
    q = lado / 2 - .004
    boca = z > 0
    for sx in (-1, 1):
        for sy in (-1, 1):
            h = alto + (.07 if not (boca and sy < 0) else .03)
            m.tubo((sx * q, sy * q, PIE), (sx * q, sy * q, h), .046, .042, 8, tono=por(PILOTE, m.r.uniform(.85, 1.1)), caps=(False, True))
    if boca:
        lejos = 1 if x > 0 else -1                       # miran un poco para afuera: de frente justo, desde la cámara no se veían
        J.dragon(m, (-lejos * .06, -lado * .02, alto + .06), (lejos * .75, -.66, 0), CUELLO, .165, segs=8, franja="talla", tono=por(J.VIGA, 1.12))
        m.viga((-.13, -lado * .04, alto + .012), (.13, -lado * .04, alto + .012), .13, .040, tono=por(J.VIGA, .9))
    m.M = M


_pilar, _bote, _pie = N.pilar_del_fuego, N.bote, N.pie_de_la_torre


def pilar_del_fuego(m, x, z, **k):
    """El neutro, que ya sale de troncos, con un escudo del lado del agua."""
    punta = _pilar(m, x, z, **k)
    Q.rodela(m, S(x, z + N.PILAR / 2 + .040, .24), (0, -1, .12), .105)
    return punta


def pie_de_la_torre(m, tono=None, **k):
    _pie(m, (.52, .54, .57), **k)


# ---------- la torre ----------
@pieza
def cuerpo(m, r, k, z0, z1, puerta, columna, *a, **q):
    """Un piso de tablas embreadas de pie, con un poste en cada quiebre; en un paño sí y otro no, la abertura, y en los demás, vigas cruzadas."""
    w, za = puerta
    bajo = r > .4
    piso = z0 if bajo else z0 + .150                    # el de arriba arranca dentro de la falda de tejuela
    for i, o, d, L, n in N.panos(r, k):
        hay = i % 2 == 0
        J.duelas(m, o, d, L, z0, z1 + .03, [(L / 2 - w * .85, piso + .03, 1.7 * w, za + w * .7 - piso - .03)] if hay else (), por(J.BREA, 1.05), ancho=.062, soleras=False)
        if not hay and not malla.BAJO:
            J.aspa(m, o + d * .02, d, L - .04, piso + .04, z1 - .03)
        m.tubo(o + ARRIBA * (z0 - .02), o + ARRIBA * (z1 + .02), columna, columna * .9, 8, tono=por(J.VIGA, m.r.uniform(.90, 1.08)), caps=(False, False))


def _falda(m, r0, z0, r1, z1, k, u, tono):
    c = math.cos(math.pi / k)
    q = lambda r, i, z: TORRE + V((math.cos(-math.pi / 2 + 2 * math.pi * (i - .5) / k), math.sin(-math.pi / 2 + 2 * math.pi * (i - .5) / k), 0)) * (r / c) + ARRIBA * z
    for i in range(k):
        m.tejado(q(r0, i, z0), q(r0, i + 1, z0), q(r1, i, z1), q(r1, i + 1, z1), tono, lambda p: 0, (lambda f, x: True) if tono is J.REINO else None, u=(u + .37 * i) % 7, grueso=.016, faltan=.010, suelto=1.1)
        O.cumbrera_tablas(m, q(r0, i, z0 + .012), q(r1, i, z1 + .010), .017, .95)


@pieza
def cornisa(m, r, k, z, sale=.05, alto=.05, tono=None):
    """La solera tallada donde apoya cada techo."""
    for i, o, d, L, n in N.panos(r + sale * .6, k):
        m.viga(o - d * .01 + ARRIBA * (z - alto * .7), o + d * (L + .01) + ARRIBA * (z - alto * .7), .050, .060, reg="talla", bisel=0, tono=por(J.VIGA, m.r.uniform(.92, 1.05)), caps=False)


@pieza
def aro(m, r0, r1, z, tablas, *a, **k):
    """Abajo, una falda de tejuela; arriba, el techo en punta, pintado del reino."""
    if r0 > R2 + .02:
        _falda(m, R1 + .085, z - .060, R2 - .01, z + .165, 10, 1.2, J.TEJUELA)
    else:
        _falda(m, R2 + .070, z - .035, .012, z + .500, 10, 4.4, J.REINO)


@pieza
def piso_de_arriba(m, r, z, *a, **k):
    """El remate tallado de la punta, y la sombra de abajo del alero."""
    m.torno(TORRE + ARRIBA * (Z3 + .470), [(.036, 0), (.030, .03), (.016, .055), (.030, .085), (.022, .115), (.0008, .20)], 8, "viga", por(J.VIGA, 1.1))
    for i, o, dd, L, n in N.panos(R2 + .055, 10):
        m.cara([o + ARRIBA * (Z3 - .030), o + dd * L + ARRIBA * (Z3 - .030), TORRE + ARRIBA * (Z3 - .030)], [uvr("hueco", .1, .05)] * 3, -ARRIBA)


# ---------- lo de todos los días ----------
def bote(m, x, z, giro, *a, **k):
    """El bote de remos, con la proa tallada."""
    punta = _bote(m, x, z, giro, *a, tono=(.86, .62, .44), **k)
    e = V((punta.x - S(x, z).x, punta.y - S(x, z).y, 0)).normalized()
    m.viga(punta - e * .03 - ARRIBA * .03, punta + e * .012 + ARRIBA * .075, .022, .030, arriba=e, tono=por(J.VIGA, 1.1), bisel=0)
    Q.cabeza(m, punta + e * .010 + ARRIBA * .070, (e * .6 + ARRIBA * .8).normalized(), e.cross(ARRIBA), .032, .022, por(J.VIGA, 1.2))
    return punta


for f in (pared, ojo_de_agua, tapas, cubo, pilar_del_fuego, pie_de_la_torre, cuerpo, cornisa, aro, piso_de_arriba, bote):
    setattr(N, f.__name__, f)
N.Malla = lambda semilla=1: Malla(4260 if semilla == 1260 else semilla)
LUGARES = N.LUGARES
ENTERAS = (*getattr(N, "ENTERAS", ()), "rodela", "cabeza", "dragon")


def armar():
    return N.armar()


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/puerto_obra.py", juntas=ENTERAS, MENUDO=(3.2e-3, (.40, .30)))
    taller.sacar("vikinga_puerto", armar, (1024, 1024), 6, salida=etnia.carpeta(D),
                 obras=taller.con_obra({"puerto": obra}, sys.modules[__name__], N, J, J.F, Q, O, N.ob))
    taller.anotar("edificios/edificio9_etnia4.tscn", LUGARES)
