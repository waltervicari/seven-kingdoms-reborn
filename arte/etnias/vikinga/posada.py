"""La posada vikinga de 3x3: la casa, la terraza con sus bolas y sus carteles, la chimenea y todo lo de afuera en los mismos lugares que la neutra
(arte/edificios/posada.py). Lo que cambia es lo que se ve de lejos:
  la casa      abajo, troncos trabados sobre un zócalo de granito; arriba, tablas embreadas con sus vigas claras
  el techo     de turba sobre corteza de abedul, empinado, con palos cruzados a caballo de la cumbrera
  los hastiales dos tablas talladas que se cruzan y siguen, con cabeza de dragón, y una fila de escudos en el alero que da a la terraza
Se arma con las funciones del neutro: acá se cambian las que son otras, con el mismo nombre. Medidas en casilleros, frente al sur (-Y), Z arriba.
Semilla 4250. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import functools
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
from malla import ARRIBA, Malla, V, por  # noqa: E402

N = J.neutro("posada")
cerca = J.cerca
CU, CV, W2, D2, MEDIA, ZR = N.CU, N.CV, N.W2, N.D2, N.MEDIA, N.ZR
PIEDRA, VIGA, BREA = (.88, .90, .93), J.VIGA, J.BREA
Y0, Y1 = CV - D2 / 2 - .150, CV + D2 / 2 + .13


@N.en_la_posada
@N.con_talud
def muros_bajos(m, **k):
    """Troncos acostados, con las puntas cruzadas en las esquinas, sobre una hilada de granito. El hueco de la puerta y su luz, donde siempre."""
    alto, ancho = N.HOMBRO + N.PUERTA_W / 2, N.PUERTA_W
    for i, (o, d, L) in enumerate(N.paredes(N.W, N.D)):
        n = d.cross(ARRIBA)
        hueco = [(L / 2 - ancho / 2, 0, ancho, alto)] if i == 0 else []
        m.muro(o - n * .020, d, L, N.PB, "tablon", hueco, paso=.30, fondo=.15, tono=(.22, .18, .15), vacio=True)
        for x, z, w, h in hueco:
            q = ((0, 0), (1, 0), (1, 1), (0, 1))
            m.cara([o + d * (x + a * w) - n * .165 + ARRIBA * (z + b * h) for a, b in q], [malla.uvr("lona", .3 + a * w, .05 + (1 - b) * h * .9) for a, b in q], n, (2.0, 1.22, .46))
            for j in range(3):
                e = o + d * (L / 2) - n * (.140 - .058 * j) + ARRIBA * .030
                m.tabla(e - d * (w / 2 - .004), e + d * (w / 2 - .004), .054, .020, ARRIBA, por(VIGA, .9))
        filas = cerca(7, 5)
        h = (N.PB - .09) / filas
        for f in range(filas):
            z = .09 + h * (f + .5 + (.25 if i % 2 else -.15))              # trabados: un lado va media fila más arriba
            for a, b in J._libres(L, z - h / 2, z + h / 2, [(x - .10, a_, w + .20, alto_ + .06) for x, a_, w, alto_ in hueco]):
                a -= m.r.uniform(.05, .085) if a <= 0 else 0
                b += m.r.uniform(.05, .085) if b >= L else 0
                m.tubo(o + d * a - n * .010 + ARRIBA * z, o + d * b - n * .010 + ARRIBA * (z + m.r.uniform(-.004, .004)), h * .55, h * m.r.uniform(.48, .55), 8, tono=por(J.TRONCO, m.r.uniform(.84, 1.14)))
        k = max(2, round(L / .21))
        for j in range(k):
            x = L * (j + .5) / k
            if i or abs(x - L / 2) > ancho / 2 + .10:
                m.bloque(o + d * x + n * .012 + ARRIBA * .040, (L / k - .008, .12, .115 * m.r.uniform(.85, 1.1)), "roca", .018, math.atan2(d.y, d.x), jit=.008, tono=por(J.GRANITO, m.r.uniform(.85, 1.1)), sin=("z-", "y+"))


def esquinas(m, **k):
    """No hacen falta: son las puntas de los troncos."""


@N.en_la_posada
def techo(m, **k):
    """Tepes, con la misma caída que el neutro, y los palos que los aprietan."""
    ze = N.z_techo(MEDIA)
    pf = lambda t: N.z_techo(MEDIA * t) - (ZR + (ze - ZR) * t)
    for s in (-1, 1):
        a, b = (Y1, Y0) if s < 0 else (Y0, Y1)
        J.turba(m, (CU + s * MEDIA, a, ze), (CU + s * MEDIA, b, ze), (CU, a, ZR), (CU, b, ZR), esp=.095, sem=3.0 + s, panza=0, perfil=pf, tono=por(J.TURBA, 1.04 if s > 0 else .98))
    k = cerca(8, 3)
    for i in range(k):                                  # el lomo de la cumbrera
        a, b = (V((CU, Y0 - .01 + (Y1 - Y0 + .02) * j / k, ZR + .070)) for j in (i, i + 1))
        m.tubo(a, b + (b - a) * .03, .052, .050, 7, tono=por(VIGA, m.r.uniform(.72, .86)), caps=(i == 0, i == k - 1))
    for i in range(cerca(5, 3)):                        # los palos a caballo
        y = Y0 + .16 + (Y1 - Y0 - .32) * i / (cerca(5, 3) - 1)
        for s in (-1, 1):
            p = V((CU + s * MEDIA * .60, y + s * .02, N.z_techo(MEDIA * .60) + .235))
            c = V((CU, y + s * .016, ZR + .165))
            m.tubo(p, c + (c - p).normalized() * .14, .016, .019, 6, reg="tablon", tono=por(J.PALO, m.r.uniform(.9, 1.1)), caps=(False, True))


@N.en_la_posada
def armazon(m, **k):
    """Las correas que asoman por los hastiales y las tablas talladas que se cruzan, con su cabeza de dragón."""
    for du, a in ((.25, .050), (-.25, .050), (W2 / 2 - .02, .060), (-W2 / 2 + .02, .060)):
        z = N.z_techo(du) - .045
        m.viga((CU + du, Y0 + .02, z), (CU + du, Y1 - .02, z), a, a, tono=por(VIGA, m.r.uniform(.72, .9)), bisel=.16)
    for y, e in ((Y0, -1), (Y1, 1)):
        for i, s in enumerate((-1, 1)):
            yy = y + e * (.030 + .026 * i)
            n = cerca(4, 2)
            q = [V((CU + s * MEDIA * t, yy, N.z_techo(MEDIA * t) + .045)) for t in [1.06 - 1.06 * j / n for j in range(n + 1)]]
            q = [V((p.x, p.y, min(p.z, ZR + .06))) for p in q]
            for a, b in zip(q, q[1:]):
                m.viga(a, b + (b - a) * .04, .026, .100, reg="talla", bisel=0, tono=por(VIGA, m.r.uniform(.98, 1.08)), caps=False)
            d = (q[-1] - q[-2]).normalized()
            fin = q[-1] + d * .16
            m.viga(q[-1] - d * .02, fin, .026, .092, reg="talla", bisel=0, tono=por(VIGA, 1.05), caps=False)
            Q.cabeza(m, fin, d, (0, 1, 0), .074, .036, por(VIGA, 1.08))


@N.en_la_posada
def ventanucos(m, **k):
    _ventanucos(m, marco=por(VIGA, 1.05))
    o, d, L = N.paredes(W2, D2)[1]                      # y la fila de escudos, entre ventanuco y ventanuco
    for x in (.355, .645):
        Q.rodela(m, o + d * (x * L) + V((.050, 0, 1.24)), (1, 0, .20), .098)


_ventanucos = N.ventanucos
for f in (muros_bajos, esquinas, techo, armazon, ventanucos):
    setattr(N, f.__name__, f)
for nombre, k in {
    "puerta": dict(piedra=PIEDRA, tono=(1.55, 1.20, .84)), "cornisa": dict(piedra=por(PIEDRA, .95), madera=por(VIGA, .9)),
    "frente_alto": dict(tono=por(BREA, 1.25), cal=None, postes=VIGA, atras=BREA), "costados": dict(tono=por(BREA, 1.05)), "ventana_ataud": dict(marco=por(VIGA, 1.15), tablas=(.95, .74, .54)), "chimenea": dict(piedra=por(PIEDRA, 1.08)),
    "escalones": dict(piedra=por(PIEDRA, 1.12)), "arcadas": dict(reg="lajas", tono=(.90, .90, .90), piedra=PIEDRA, postes=VIGA), "piso_terraza": dict(borde=por(PIEDRA, 1.15)), "pilares": dict(piedra=PIEDRA),
    "barandas": dict(oscuro=por(VIGA, .85)), "cartel_del_frente": dict(marco=por(VIGA, 1.1)), "cartel_de_atras": dict(marco=por(VIGA, 1.1), palos=J.PALO), "sendero": dict(tono=(.95, .97, 1.0)), "palenque": dict(madera=por(VIGA, .8)),
}.items():
    setattr(N, nombre, functools.partial(getattr(N, nombre), **k))
N.Malla = lambda semilla=1: Malla(4250 if semilla == 1250 else semilla)
LUGARES = N.LUGARES
ENTERAS = (*getattr(N, "ENTERAS", ()), "rodela", "cabeza")


def armar():
    return N.armar()


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/posada_obra.py", juntas=ENTERAS, SIN_REVES=("sendero", "techo"))
    taller.sacar("vikinga_posada", armar, (1024, 1024), 5, salida=etnia.carpeta(D),
                 obras=taller.con_obra({"posada": obra}, sys.modules[__name__], N, J, J.F, Q, J.O, N.ob))
    taller.anotar("edificios/edificio3_etnia4.tscn", LUGARES)
