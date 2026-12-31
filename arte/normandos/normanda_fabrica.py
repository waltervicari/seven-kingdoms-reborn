"""La fábrica normanda de 3x3: el patio, la rueda, el horno, la fragua, las dos chimeneas y todo lo de afuera en los mismos lugares que la neutra
(arte/edificios/fabrica.py), hecha por la gente de sus casas, su sede y su fuerte. Lo que cambia es lo que se ve de lejos:
  la torre        sillares abajo y, arriba, un piso de barro encalado y madera, con techo de tablilla del reino a dos aguas, empinado, y su buhardilla
  los muros       caliza clara y tosca, con losas de sillar encima
  las alas        techos gruesos de paja
  las chimeneas   de caliza labrada, con sus bandas pintadas
  los tinglados   dos porchecitos de madera con techo de tablilla
Se arma con las funciones del neutro: acá se cambian las que son otras, con el mismo nombre. Usa sólo el atlas de base. Medidas en casilleros, frente al
sur (-Y), Z arriba. Semilla 1211. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).parent), str(pathlib.Path(__file__).parents[1] / "edificios")]
import casas as C  # noqa: E402
import fabrica as N  # noqa: E402
import malla  # noqa: E402
import normanda_comunes as J  # noqa: E402
import obra as O  # noqa: E402
import taller  # noqa: E402
from malla import ARRIBA, Malla, V, por  # noqa: E402

cerca = J.cerca
U0, U1, V0, V1, GR, TU0, TU1, TV0, TV1 = N.U0, N.U1, N.V0, N.V1, N.GR, N.TU0, N.TU1, N.TV0, N.TV1
N.PIEDRA, N.PIEDRA_CHIMENEA, N.CORNISA, N.VIEJA = (.96, .88, .76), (1.46, 1.38, 1.24), (1.34, 1.27, 1.14), (.86, .72, .58)
ZW, ZR = 1.90, 2.53                           # donde terminan los muros de la torre, y la cumbrera


@N.en_el_taller
def torre(m):
    """Sillares hasta la moldura; de ahí para arriba, barro encalado metido entre maderas."""
    for k, (o, d, L) in enumerate(O.lados(TU1 - TU0, TV1 - TV0, (TU0 + TU1) / 2, (TV0 + TV1) / 2)):
        zm = N.ZOCALO_TORRE
        frente = k in (0, 2)
        if k == 0:
            N.mamposteria(m, o, d, L, [-.02, .60, .76, .92, 1.08, 1.22, zm], por(N.PIEDRA, .96), tapado=[(-.1, -.1, 1, .7)], ancho=(.15, .28))
        if k == 2:
            N.mamposteria(m, o, d, L, [-.02, .26, .52, .80, 1.08, zm], N.PIEDRA, ancho=(.17, .30))
        if frente:
            O.cordon(m, o, d, L, zm, .050, .050, 4, 1.12)
        else:
            O.sillares(m, o, d, L, .95 if k == 3 else 1.15, zm + .02, k * 1.7 + .4, paso=.24, tono=J.SILLAR)
        huecos = {0: [("v", L * .5 - .06, .14, .12, .20, {"abre": "izq"})], 2: [("v", L * .5 - .06, .14, .12, .20, {"abre": "der"})]}.get(k, [])
        C.pared(m, o, d, L, zm + .02, ZW, huecos, C.CAL, "aspas", n=4 if k == 0 else 3)
        if frente:
            m.mancha(o + d * L * .5 + ARRIBA * 1.74, "hollin", .20, 0, .7)
    for x, sx in ((TU0, -1), (TU1, 1)):                          # las cadenas de sillar de las esquinas
        J.esquina(m, x, TV0, .62, N.ZOCALO_TORRE - .02, sx, -1)
        J.esquina(m, x, TV1, 0, N.ZOCALO_TORRE - .02, sx, 1)
    m.mancha((TU0 + .25, TV0, .95), "hollin", .34, 0, .75)
    m.mancha((TU1 - .10, TV0, 1.05), "hollin", .30, 0, .85)


@N.en_el_taller
def armazon_del_techo(m):
    """Los tornapuntas del alero."""
    for x in (TU0 + .02, TU1 - .02):
        for s, y in ((-1, TV0), (1, TV1)):
            m.viga((x, y + s * .010, ZW - .28), (x, y + s * .095, ZW - .10), .036, .042, arriba=(0, s, 0), tono=C.mad(m), caps=False)


@N.en_el_taller
def techo_grande(m):
    """Lo que se reconoce de lejos: el agua del reino, de tablilla, volcada a la cámara. La de atrás, sin pintar."""
    with J.puesto(m, (TU0 + TU1) / 2, (TV0 + TV1) / 2):
        J.dos_aguas(m, TU1 - TU0, TV1 - TV0, ZW, ZR, alero=.135, hastial=.145, sem=2.15, hund=.035, cierres=(1, 1))
        with J.puesto(m, 0, 0, 0, -90):                          # la buhardilla mira al frente
            C.buhardilla(m, .405, 0, 1.955, w=.22, h=.135, pend=1.05, fondo=.30, techo="tablilla", tono=J.PLATA, hueco=(.060, .025, .10, .09))


@N.en_el_taller
def techo_oeste(m):
    """Paja, que cae contra el pretil."""
    x0, x1, y0, y1, za, zb = N.AO
    J.paja(m, (x0, y1, za), (x0, y0, za), (x1, y1, zb), (x1, y0, zb), sem=2.0)


@N.en_el_taller
def ala_este(m):
    """El frente de la fragua: caliza abajo y, arriba, barro encalado entre maderas."""
    o, L = V((TU1, .15, 0)), U1 - TU1
    N.mamposteria(m, o, (1, 0, 0), L, [-.02, .60, .75, .86], N.PIEDRA, tapado=[(-.1, -.1, 1, .7), (.25, .6, .38, .42)], ancho=(.14, .26))
    C.pared(m, o, V((1, 0, 0)), L, .86, 1.22, (), C.CAL, "aspas", n=3)
    for y in (.13, V1 - .02):
        z = N.AE[4] + (y - N.AE[2]) * (N.AE[5] - N.AE[4]) / (N.AE[3] - N.AE[2])
        m.viga((N.AE[0], y, z - .055), (N.AE[1] - .04, y, z - .055), .050, .046, tono=C.mad(m))
    m.mancha((TU1 + .44, .15, 1.0), "hollin", .26, 0, .7)


@N.en_el_taller
def techo_este(m):
    x0, x1, y0, y1, za, zb = N.AE
    J.paja(m, (x0, y0, za - .03), (x1, y0, za - .03), (x0, y1, zb - .03), (x1, y1, zb - .03), tono=por(C.DORADA, .92), sem=5.0)


@N.en_el_taller
def alero(m, x):
    """El tinglado a cada lado de la puerta: tablilla sobre dos postes de madera con sus tornapuntas."""
    y0, y1 = V0 - .285, V0 - .035
    for s in (-1, 1):
        m.bloque((x + s * .175, y0 + .055, .020), (.080, .080, .075), "sillar", .010, tono=J.SILLAR, jit=.003, sin=("z-",))
        m.viga((x + s * .175, y0 + .055, .050), (x + s * .175, y0 + .055, .350), .046, .046, arriba=(0, -1, 0), tono=C.mad(m))
        m.viga((x + s * .165, y0 + .055, .270), (x + s * .085, y0 + .055, .350), .030, .030, arriba=(0, -1, 0), tono=C.mad(m), caps=False)
        m.viga((x + s * .175, y0 + .055, .372), (x + s * .175, y1, .450), .034, .036, tono=C.mad(m), caps=False)
    m.viga((x - .225, y0 + .055, .368), (x + .225, y0 + .055, .368), .048, .044, tono=C.mad(m))
    m.tejado((x - .245, y0, .385), (x + .245, y0, .385), (x - .245, y1, .520), (x + .245, y1, .520), J.PLATA, None, None, u=1.2 + x, grueso=.020, faltan=.02, suelto=1.4)
    for s in (-1, 1):
        m.viga((x + s * .245, y0 - .005, .383), (x + s * .245, y1, .518), .020, .040, tono=C.mad(m, 1.2), bisel=.15)


for f in (torre, armazon_del_techo, techo_grande, techo_oeste, ala_este, techo_este, alero):
    setattr(N, f.__name__, f)


def _malla(semilla):
    m = Malla(1211)
    m.madera = C.PARDA
    return m


N.Malla = _malla
ENTERAS, LUGARES = N.ENTERAS, N.LUGARES


def armar():
    return N.armar()


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(pathlib.Path(N.__file__).with_name("fabrica_obra.py"), juntas=ENTERAS, MENUDO=(5e-3, (.44, .32)),
                   SIN_REVES=("piso_del_patio", "al_pie", "horno", "carbon", "techo_este", "techo_oeste", "techo_grande", "chimenea_oeste", "chimenea_este", "alero", "cornisa", "ventanas", "puerta", "ala_este"))
    taller.sacar("normanda_fabrica", armar, (1024, 1024), 4, lugares={"gira_z_rueda": tuple(N.BASE @ N.RUEDA)},
                 obras=taller.con_obra({"fabrica": obra}, sys.modules[__name__], N, J, C, O, N.ob))
    taller.anotar("edificios/edificio2_etnia1.tscn", LUGARES)
