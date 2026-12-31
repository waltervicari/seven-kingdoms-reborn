"""La posada normanda de 3x3: la casa, la terraza con sus bolas y sus carteles, la chimenea y todo lo de afuera en los mismos lugares que la neutra
(arte/edificios/posada.py). Lo que cambia es lo que se ve de lejos:
  la casa      abajo, caliza clara; arriba, barro encalado partido por la madera, como las casas del pueblo, con riostras en aspa
  el techo     de paja gruesa y dorada, empinado, con lirios plantados en la cumbrera
  la terraza   de sillares claros
Se arma con las funciones del neutro: acá se cambian las que son otras, con el mismo nombre. Usa sólo el atlas de base. Medidas en casilleros, frente al
sur (-Y), Z arriba. Semilla 1251. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import functools
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).parent), str(pathlib.Path(__file__).parents[1] / "edificios")]
import casas as C  # noqa: E402
import malla  # noqa: E402
import normanda_comunes as J  # noqa: E402
import obra as O  # noqa: E402
import posada as N  # noqa: E402
import taller  # noqa: E402
from malla import ARRIBA, Malla, V, por  # noqa: E402

cerca = J.cerca
CU, CV, W2, D2, ZR = N.CU, N.CV, N.W2, N.D2, N.ZR
Z0, ZW = N.PB + .085, 1.665                    # de dónde a dónde va el entramado del piso alto; arriba, el hastial
PEND = (2.225 - ZW) / (W2 / 2)
MADERA = (.98, .80, .62)


@N.en_la_posada
def frente_alto(m, **k):
    """El frente y el fondo: cal y madera, con riostras en aspa en las puntas, y el hastial encima. La ventana grande tapa el medio."""
    for i in (0, 2):
        o, d, L = N.paredes(W2, D2)[i]
        C.pared(m, o, d, L, Z0, ZW, (), C.CAL, "aspas", n=4)
        C.hastial(m, o, d, L, ZW - .01, PEND, C.CAL, estilo=1)


@N.en_la_posada
def costados(m, **k):
    for i in (1, 3):
        o, d, L = N.paredes(W2, D2)[i]
        C.pared(m, o, d, L, Z0, ZW, (), C.CAL, "aspas", n=6 if i == 1 else 4)


@N.en_la_posada
def armazon(m, **k):
    """Las puntas de la cumbrera y de las soleras, que asoman por los hastiales con su tornapunta."""
    for e in (-1, 1):
        y0, y1 = CV + e * (D2 / 2 - .03), CV + e * (D2 / 2 + .110)
        for du, z in ((0, 2.15), (W2 / 2 - .03, ZW - .005), (-W2 / 2 + .03, ZW - .005)):
            m.viga((CU + du, y0, z), (CU + du, y1, z), .062, .066, tono=C.mad(m), bisel=.16)
            m.viga((CU + du, y0 + e * .03, z - .15), (CU + du, y1 - e * .02, z - .025), .036, .040, tono=C.mad(m), caps=False)


@N.en_la_posada
def techo(m, **k):
    with J.puesto(m, CU, CV):
        C.techo_paja(m, W2, D2, ZW - .02, PEND, alero=.115, hastial=.125, hund=.040, tono=C.DORADA, sem=2.6, esp=.095, nuevo=.12, lirios=cerca(9, 4))


for f in (frente_alto, costados, armazon, techo):
    setattr(N, f.__name__, f)
CLARA = (1.86, 1.72, 1.46)
for nombre, k in {
    "muros_bajos": dict(reg="mampo", tono=(1.22, 1.15, 1.02), piedra=CLARA), "esquinas": dict(tono=(1.80, 1.66, 1.42)), "puerta": dict(piedra=por(J.SILLAR, 1.15)), "cornisa": dict(piedra=por(J.SILLAR, 1.08), madera=MADERA),
    "ventana_ataud": dict(marco=(1.20, .96, .72)), "ventanucos": dict(marco=(1.20, .96, .72)), "chimenea": dict(piedra=(1.72, 1.58, 1.34)), "escalones": dict(piedra=por(J.SILLAR, 1.12)),
    "arcadas": dict(reg="mampo", tono=(1.26, 1.19, 1.06), piedra=(1.66, 1.53, 1.30), postes=MADERA), "piso_terraza": dict(borde=por(J.SILLAR, 1.12)), "pilares": dict(piedra=(1.66, 1.53, 1.30)), "barandas": dict(oscuro=MADERA),
    "sendero": dict(tono=(1.15, 1.07, .95)),
}.items():
    setattr(N, nombre, functools.partial(getattr(N, nombre), **k))


def _malla(semilla=1):
    m = Malla(1251 if semilla == 1250 else semilla)
    m.madera = C.PARDA
    return m


N.Malla = _malla
LUGARES = N.LUGARES
ENTERAS = getattr(N, "ENTERAS", ())


def armar():
    return N.armar()


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(pathlib.Path(N.__file__).with_name("posada_obra.py"), juntas=ENTERAS, MENUDO=(1.8e-3, (.36, .26)), SIN_REVES=("sendero", "techo"))
    taller.sacar("normanda_posada", armar, (1024, 1024), 5,
                 obras=taller.con_obra({"posada": obra}, sys.modules[__name__], N, J, C, O, N.ob))
    taller.anotar("edificios/edificio3_etnia1.tscn", LUGARES)
