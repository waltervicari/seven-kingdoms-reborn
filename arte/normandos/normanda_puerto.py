"""El puerto normando de 3x3: la U del muelle con sus arcos, la torre en el medio, los dos fuegos de la boca, el bote y la carga en los mismos lugares que el
neutro (arte/edificios/puerto.py). Lo que cambia es lo que se ve de lejos:
  el muelle   de caliza clara; las esquinas de atrás, con almenas, y un escudo de cometa en cada pilar del fuego
  la torre    abajo, sillares claros con sus arcos; arriba, barro encalado entre maderas; una falda de tablilla del reino y un cucurucho de paja
Se arma con las funciones del neutro: acá se cambian las que son otras, con el mismo nombre. Usa sólo el atlas de base. Los puntos, con S(este, sur,
alto). Semilla 1265. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).parent), str(pathlib.Path(__file__).parents[1] / "edificios")]
import casas as C  # noqa: E402
import malla  # noqa: E402
import normanda_comunes as J  # noqa: E402
import obra as O  # noqa: E402
import puerto as N  # noqa: E402
import taller  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, ruido, uvr  # noqa: E402

cerca, S, TORRE = J.cerca, N.S, N.TORRE
Z2, Z3, R1, R2 = N.Z2, N.Z3, N.R1, N.R2
CLARO = (1.30, 1.22, 1.08)                    # los sillares de la torre
_cubo, _pilar, _pie, _cuerpo, _cornisa = N.cubo, N.pilar_del_fuego, N.pie_de_la_torre, N.cuerpo, N.cornisa


@pieza
def cubo(m, x, z, lado, alto, tono=N.CLARA, hueco=.17):
    """El de siempre; los de atrás, con una almena en cada punta."""
    _cubo(m, x, z, lado, alto, tono, hueco)
    if z < 0:
        q = lado / 2 - .055
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.bloque(S(x, z) + V((sx * q, sy * q, alto + .045)), (.135, .135, .115), "sillar", .014, 0, jit=.005, tono=por(J.SILLAR, m.r.uniform(1.02, 1.22)), sin=("z-",))
                m.bloque(S(x, z) + V((sx * q, sy * q, alto + .112)), (.160, .160, .030), "sillar", .010, 0, jit=.004, tono=por(J.SILLAR, 1.28), sin=("z-",))


def pilar_del_fuego(m, x, z, **k):
    punta = _pilar(m, x, z, **k)
    O.escudo_cometa(m, S(x, z + N.PILAR / 2 + .055, .23), V((0, -1, .10)), .33, "cometa" if x < 0 else "cometa2")
    return punta


def pie_de_la_torre(m, tono=None, **k):
    _pie(m, (.78, .72, .63), **k)


@pieza
def cuerpo(m, r, k, z0, z1, puerta, columna, *a, **q):
    """Abajo, los arcos de piedra del neutro, en sillar claro. Arriba, barro encalado, con un poste en cada quiebre y una ventana en un paño sí y otro no."""
    if r > .4:
        return _cuerpo(m, r, k, z0, z1, puerta, columna, CLARO, por(J.SILLAR, 1.26))
    w, za = puerta
    piso = z0 + .165                                    # lo de más abajo queda dentro de la falda de tablilla
    for i, o, d, L, n in N.panos(r, k):
        hay = i % 2 == 0
        m.muro(o + ARRIBA * z0, d, L, z1 + .03 - z0, "revoque", [(L / 2 - w * .8, piso - z0 + .05, 1.6 * w, za + w * .6 - piso - .05)] if hay else (), paso=.24, fondo=.05, u0=i * L, tono=por(C.CAL, m.r.uniform(.95, 1.03)))
        m.viga(o + ARRIBA * z0, o + ARRIBA * (z1 + .02), .046, .050, arriba=n, tono=C.mad(m, 1.05), bisel=.12, caps=False)
        q = lambda x, z, e=.008: o + d * x + ARRIBA * z + n * e
        if hay:
            for s in (-1, 1):
                m.viga(q(L / 2 + s * w * .95, piso), q(L / 2 + s * w * .95, z1), .026, .030, arriba=n, tono=C.mad(m), bisel=0, caps=False)
            for z in (piso + .04, za + w * .75):
                m.viga(q(L / 2 - w * 1.15, z, .012), q(L / 2 + w * 1.15, z, .012), .032, .028, tono=C.mad(m), bisel=0)
        else:
            m.viga(q(.02, piso), q(L - .02, z1 - .02), .024, .034, tono=C.mad(m, .95), bisel=0, caps=False, oculta=-n)
            if not malla.BAJO:
                m.viga(q(L - .02, piso, .016), q(.02, z1 - .02, .016), .024, .034, tono=C.mad(m, .95), bisel=0, caps=False, oculta=-n)


def cornisa(m, r, k, z, sale=.05, alto=.05, tono=None):
    _cornisa(m, r, k, z, sale, alto, por(J.SILLAR, 1.18))


@pieza
def aro(m, r0, r1, z, tablas, *a, **k):
    """Abajo, la falda de tablilla del reino; arriba, el cucurucho de paja."""
    if r0 > R2 + .02:
        k, c = 12, math.cos(math.pi / 12)
        q = lambda r, i, h: TORRE + V((math.cos(-math.pi / 2 + 2 * math.pi * (i - .5) / k), math.sin(-math.pi / 2 + 2 * math.pi * (i - .5) / k), 0)) * (r / c) + ARRIBA * h
        for i in range(k):
            m.tejado(q(R1 + .100, i, z - .060), q(R1 + .100, i + 1, z - .060), q(R2 - .01, i, z + .165), q(R2 - .01, i + 1, z + .165), (1.12, 1.06, 1.02), lambda p: 0, lambda f, x: True, u=(1.2 + .43 * i) % 7, grueso=.018, faltan=.010, suelto=1.2)
            O.cumbrera_tablas(m, q(R1 + .100, i, z - .046), q(R2 - .01, i, z + .175), .017, 1.25)
        return
    rr, z0, zz, nu, nv = R2 + .065, z - .050, z + .520, cerca(30, 14), cerca(8, 4)
    largo = math.hypot(rr, zz - z0)

    def f(i, j):
        g, t = 2 * math.pi * i / nu, j / nv
        e = .060 * (.8 if j == nv else 1) * min(1, .25 + t) + .010 * ruido((3 * math.cos(g), 3 * math.sin(g), t * 2), 1.7, 3.0)
        rad = V((math.cos(g), math.sin(g), 0))
        return TORRE + rad * (rr * t + e * .75) + ARRIBA * (zz + (z0 - zz) * t - .050 * math.sin(math.pi * t) + e * .5), uvr("paja", .2 + rr * g * .8, .02 + largo * t), por(C.DORADA, 1 + .14 * ruido((4 * rad.x, 4 * rad.y, t), 1.6, 5.0))
    fuera = lambda p: V((p[0] - TORRE.x, p[1] - TORRE.y, 0)).normalized()
    m.grilla(f, nu, nv, hacia=lambda p: fuera(p) + ARRIBA * .7)
    m.grilla(lambda i, j: (f(i, nv)[0] if j == 0 else TORRE + V((math.cos(6.28319 * i / nu), math.sin(6.28319 * i / nu), 0)) * (rr - .02) + ARRIBA * (z0 - .015), uvr("corte", (.1 + rr * 6.28319 * i / nu) % 1.6, .01 + .15 * j), por(C.DORADA, 1.0 - .35 * j)), nu, 1, hacia=fuera)
    m.torno(TORRE, [(rr - .02, z0 - .015), (R2 - .03, z0 + .02)], 14, "viga", (.35, .28, .22))


@pieza
def piso_de_arriba(m, r, z, *a, **k):
    """El remate del cucurucho: un moño de paja atado y su espigón."""
    m.torno(TORRE + ARRIBA * (Z3 + .420), [(.062, .045), (.044, .100), (.050, .118), (.030, .170), (.012, .185)], 9, "soga", C.DORADA)
    m.torno(TORRE + ARRIBA * (Z3 + .590), [(.018, 0), (.014, .03), (.028, .050), (.026, .066), (.009, .080), (.0008, .17)], 7, "hierro", (1.9, 1.95, 2.0))


for f in (cubo, pilar_del_fuego, pie_de_la_torre, cuerpo, cornisa, aro, piso_de_arriba):
    setattr(N, f.__name__, f)


def _malla(semilla=1):
    m = Malla(1265 if semilla == 1260 else semilla)
    m.madera = C.PARDA
    return m


N.Malla = _malla
LUGARES = N.LUGARES
ENTERAS = (*getattr(N, "ENTERAS", ()), "escudo_cometa")


def armar():
    return N.armar()


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(pathlib.Path(N.__file__).with_name("puerto_obra.py"), juntas=ENTERAS, MENUDO=(3.2e-3, (.40, .30)), SIN_REVES=("muelle",))
    taller.sacar("normanda_puerto", armar, (1024, 1024), 6,
                 obras=taller.con_obra({"puerto": obra}, sys.modules[__name__], N, J, C, O, N.ob))
    taller.anotar("edificios/edificio9_etnia1.tscn", LUGARES)
