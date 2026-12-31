"""La fábrica zulú, de 3x3 casilleros: los lugares y lo que trabaja son del neutro (arte/edificios/fabrica.py); la arquitectura, de la gente de la sede.

La torre es un tambor de barro con una cúpula de paja alta y dos polleras del color del reino; las alas, dos chozas. Las chimeneas son pilares de barro, ásperos arriba
como un hormiguero, con la faja del reino. Los muros son de barro volcado, con lomo de paja; la puerta y las ventanas, arcos con burlete; los aleros, cueros de
vaca tendidos entre palos. Semilla 1210, la del neutro. GPL-3.0-or-later. Parte de 7k-moderno.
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
from edif import BARRO, F, Z  # noqa: E402
from malla import ARRIBA, V, por  # noqa: E402
from mathutils import Matrix  # noqa: E402

N = E.neutro("fabrica")
U0, U1, V0, V1, GR, MURO_Z = N.U0, N.U1, N.V0, N.V1, N.GR, N.MURO_Z
C = V(((N.TU0 + N.TU1) / 2, (N.TV0 + N.TV1) / 2, 0))
R_T = .400                         # el tambor de la torre
T_Z = 1.76                         # hasta dónde llega su pared
ALA_Z = 1.02
N.mamposteria = E.muralla(N.PIEDRA)
N.CORNISA, N.VIEJA = (1.0, .84, .66), (.86, .70, .56)


@N.en_el_taller
def muro_frente(m):
    L = N.CHE[0] - .20 - N.SUR.x
    E.pared_barro(m, N.SUR, (1, 0, 0), L, -.02, MURO_Z, por(BARRO, 1.10), talud=.06)
    E.pared_barro(m, (N.SUR.x + L, V0 + GR, 0), (-1, 0, 0), L, .0, MURO_Z, por(BARRO, .85), talud=0)


@N.en_el_taller
def muro_oeste(m):
    f = -.16
    E.pared_barro(m, (U0, V1, 0), (0, -1, 0), V1 - N.CHO[1] - .20, -.02, MURO_Z, BARRO, talud=.05)
    E.pared_barro(m, (U0 + GR, N.CHO[1] + .20, 0), (0, 1, 0), f - N.CHO[1] - .20, .0, MURO_Z, por(BARRO, .8), talud=0)


@N.en_el_taller
def muros_de_atras(m):
    ve = N.CHE[1] + .20
    E.pared_barro(m, (U1, ve, 0), (0, 1, 0), V1 - ve, -.02, MURO_Z, BARRO, talud=.05)
    E.pared_barro(m, (U1 - GR, .15, 0), (0, -1, 0), .15 - ve, .0, MURO_Z, por(BARRO, .8), talud=0)
    E.pared_barro(m, (U1, V1, 0), (-1, 0, 0), U1 - U0, -.02, MURO_Z, BARRO, talud=.05)


@N.en_el_taller
def cornisa(m):
    """El lomo de paja que cuida el barro de la lluvia."""
    y, x, z = V0 + GR / 2, U0 + GR / 2, MURO_Z - .01
    ve = N.CHE[1] + .20
    E.lomo(m, (N.SUR.x - .02, y, z), (N.CHE[0] - .19, y, z), .100, 6)
    E.lomo(m, (x, -.12, z), (x, N.CHO[1] + .18, z), .100, 2)
    E.lomo(m, (U1 - GR / 2, ve - .02, z), (U1 - GR / 2, .14, z), .100, 3)


@N.en_el_taller
def ventanas(m):
    for x in N.VENTANAS:
        E.arco_paja(m, (0, V0 - .016, 0), (1, 0, 0), x, .125, .190, N.V_Z - .09, .040, .050)


@N.en_el_taller
def puerta(m):
    E.arco_paja(m, (0, V0 - .040, 0), (1, 0, 0), N.P_X, .30, .50, 0, .068, .11)
    if not malla.BAJO:
        F.craneo(m, (N.P_X, V0 - .085, .66), (0, -1, .15), .115)


def _chimenea(m, c, alto, s0, s1, flejes):
    desde = len(m.P)
    E.chimenea_barro(m, (*c, 0), alto, s0 + .030, s1 + .035)
    N.tizne(m, desde, (*c, alto), .26, .85, .8)
    m.mancha(V((*c, alto)), "hollin", .42, 0, .9)


@N.en_el_taller
def torre(m):
    """El tambor de barro, con cuatro ventanas y una faja de cañas."""
    E.pared_barro(m, (N.TU0, N.TV0, 0), (1, 0, 0), N.TU1 - N.TU0, -.02, 1.12, por(BARRO, 1.02), talud=0)
    E.torre_barro(m, C, R_T + .015, R_T - .030, -.02, T_Z, por(Z.CAL, (.94, .86, .76)))
    m.torno(C + ARRIBA * 1.30, [(R_T - .03, 0), (R_T + .030, .012), (R_T + .030, .050), (R_T - .03, .065)], 24, "lienzo", (1.30, 1.18, .98))
    for a in (-122, -58, 0, 90, 180):
        a = math.radians(a)
        n = V((math.cos(a), math.sin(a), 0))
        E.arco_paja(m, C + n * (R_T - .018), ARRIBA.cross(n), 0, .110, .22, 1.40, .030, .034)


@N.en_el_taller
def armazon_del_techo(m):
    """Las puntas de las varas que asoman por debajo del alero."""
    for i in range(6 if malla.BAJO else 14):
        a = 2 * math.pi * (i + .5) / (6 if malla.BAJO else 14)
        n = V((math.cos(a), math.sin(a), 0))
        m.tubo(C + n * (R_T - .06) + ARRIBA * (T_Z - .035), C + n * (R_T + .13) + ARRIBA * (T_Z - .055), .016, .012, 5, tono=por(E.PALO, .8))


@N.en_el_taller
def techo_grande(m):
    """Lo que se reconoce de lejos: la cúpula alta, con la pollera ancha del reino."""
    Fo = Z.Forma(R_T + .165, .80, 2.05, .55, C + ARRIBA * (T_Z - .06), 12, .012, 61.0)
    E.techo_paja(m, Fo, 7, (.54, .77), "reino", n=34)


def _choza(m, x, y, a, b, z, h, sem, faja=None):
    """Una choza ovalada: la misma cúpula, achatada de costado."""
    M = m.M
    m.M = M @ Matrix.Translation((x, y, 0)) @ Matrix.Diagonal((a / b, 1, 1, 1))
    E.techo_paja(m, Z.Forma(b, h, 2.15, .35, (0, 0, z), 10, .012, sem), 6, faja)
    m.M = M


@N.en_el_taller
def ala_oeste(m):
    """La choza del carbón y la arcilla."""
    L = N.TU0 - U0 - GR
    E.pared_barro(m, (U0 + GR, -.13, 0), (1, 0, 0), L, N.PISO, ALA_Z + .02, por(BARRO, .92), talud=.02)
    E.arco_paja(m, (U0 + GR, -.145, 0), (1, 0, 0), L * .52, .24, .56, N.PISO, .050, .07)
    E.pared_barro(m, (U0 + .02, V1 - .06, MURO_Z - .04), (0, -1, 0), V1 - .02, 0, ALA_Z - MURO_Z + .06, por(BARRO, .95), talud=0)


@N.en_el_taller
def techo_oeste(m):
    _choza(m, (U0 + N.TU0) / 2 - .04, .37, .47, .60, ALA_Z - .06, .62, 62.0)


@N.en_el_taller
def ala_este(m):
    """La choza de la fragua."""
    E.pared_barro(m, (N.TU1, .15, 0), (1, 0, 0), U1 - N.TU1, -.02, ALA_Z + .14, por(BARRO, .95), talud=0)
    m.mancha((N.TU1 + .44, .15, 1.0), "hollin", .34, 0, .95)


@N.en_el_taller
def techo_este(m):
    _choza(m, (N.TU1 + U1) / 2 + .03, .50, .49, .50, ALA_Z + .02, .66, 63.0)


_horno = N.horno


def horno(m):
    """El mismo horno, de barro alisado, sin flejes."""
    z, N.zuncho = N.zuncho, lambda *a, **k: None
    with E.otras_franjas(N, {"ladrillo": "barro", "mampo": "barro"}):
        r = _horno(m)
    N.zuncho = z
    return r


@N.en_el_taller
def alero(m, x):
    """Un cuero de vaca tendido entre dos palos y el muro."""
    y = V0 - .27
    for s in (-1, 1):
        E.poste(m, (x + s * .215, y + .02, -.02), (x + s * .225, y - .005, .47), .021)
        E.O.atadura(m, (x + s * .222, y, .435), .024, 2)
    E.cuero(m, (x - .235, y - .02, .43), (x + .235, y - .02, .43), (x + .225, V0 - .02, .585), (x - .225, V0 - .02, .585), "piel" if x < 0 else "pinta", .035)


@N.en_el_taller
def mastiles(m):
    for x, y, a, b in ((U0 + GR + .02, V1 - .02, .80, 2.06), (N.TU1 + .235, V1 + .01, .80, 2.60)):
        t = len(m.T)
        E.F.palo_claro(m, V((x, y, a)), V((x + .010, y, b)), .026, .018, por(F.TRONCO, 1.05), .04, 7, 2)
        E.cola(m, (x + .010, y, b - .14), ARRIBA, .026)
        E.faja_reino(m, (x + .006, y, 0), .032, b - .34, b - .18, bordes=True)
        E.entero(m, t)


@N.en_el_taller
def yunque(m):
    """La piedra de moler sobre un tocón, y dos iklwa recién hechas contra el muro."""
    c = V((-.10, -1.33, 0))
    m.tubo(c, c + ARRIBA * .13, .076, .068, 10, tono=por(E.PALO, .95))
    m.bloque(c + ARRIBA * .155, (.150, .100, .055), "roca", .016, .3, jit=.006, tono=(.62, .56, .52))
    for i in range(2):
        F.lanza(m, (.205 + .05 * i, -1.07, 0), "iklwa", .46, .17, .044, (-.05 + .08 * i, .34), .2)


@N.en_el_taller
def toneles(m):
    Z.vasija(m, (.225, -1.245, 0), .080, "imbiza")
    Z.vasija(m, (-.62, -1.25, 0), .062)
    Z.cesto(m, (-.47, -1.30, 0), .068)


@N.en_el_taller
def loza(m):
    """Las vasijas recién sacadas del horno."""
    for x, y, r in ((-1.170, -.095, .054), (-1.160, -.200, .038)):
        Z.vasija(m, (x, y, 0), r, tono=1.25)


ENTERAS = N.ENTERAS + ("vasija", "cesto", "craneo", "lanza", "cola")
E.cambiar(N, muro_frente, muro_oeste, muros_de_atras, cornisa, ventanas, puerta, _chimenea, torre, armazon_del_techo, techo_grande, ala_oeste, techo_oeste, ala_este, techo_este, horno, alero, mastiles, yunque, toneles, loza)

if __name__ == "__main__":
    obra = E.variante("fabrica", (*ENTERAS, "arco_paja", "cuero"), partes={"toneles": (.850, .880), "loza": (.880, .900)}, MENUDO=(3.5e-3, (.36, .26)))
    taller.sacar("zulu_fabrica", N.armar, (1024, 1024), 4, lugares={"gira_z_rueda": tuple(N.BASE @ N.RUEDA)}, salida=etnia.carpeta(D), obras=taller.con_obra({"fabrica": obra}, sys.modules[__name__], N, E, F, Z, E.O, N.ob))
    taller.anotar(f"edificios/edificio2_etnia{D.RAZA}.tscn", N.LUGARES)
