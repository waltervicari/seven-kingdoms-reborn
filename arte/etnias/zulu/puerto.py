"""El puerto zulú, de 3x3 casilleros: la U de muelle, los fuegos y la torre están donde el neutro (arte/edificios/puerto.py); la arquitectura, de la gente de la sede.

El muelle es de piedra parda con el piso de troncos atravesados y atados. Los cubos de las esquinas son bastiones redondos de empalizada; la torre, un tambor de
barro con la falda de paja y la pollera del reino, y encima una cúpula como la de sus casas. Los fuegos arden en ollas negras sobre pilares de barro con la faja
del reino. Mira al sur, como el neutro. Semilla 1260. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys
import types

sys.path[:0] = [str(pathlib.Path(__file__).parents[1]), str(pathlib.Path(__file__).parent / "modulos")]
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import edif as E  # noqa: E402
import malla  # noqa: E402
import taller  # noqa: E402
from edif import BARRO, F, Z  # noqa: E402
from malla import ARRIBA, V, pieza, por  # noqa: E402

N = E.neutro("puerto")
S, PIE, MUELLE, FONDO, Z2, Z3 = N.S, N.PIE, N.MUELLE, N.FONDO, N.Z2, N.Z3
PIEDRA = (.92, .70, .54)                 # la piedra colorada de su tierra
CAL = por(Z.CAL, (.96, .88, .78))


@pieza
def tapas(m, a, b, n, ancho=.27, z=MUELLE, tono=None, largo=(0, 0)):
    """El piso: troncos atravesados, uno al lado del otro, y dos largos encima que los aprietan."""
    L, d = (b - a).length, (b - a).normalized()
    w = ancho / 2 + .040
    k = max(2, round(L / (.115 if malla.BAJO else .072)))
    r = L / k * .56
    for i in range(k):
        c = a + d * (L * (i + .5) / k) + ARRIBA * (z - r + m.r.uniform(-.004, .004))
        s, l = m.r.choice((-1, 1)), m.r.uniform(.94, 1.10)
        F.palo_claro(m, c - n * (w * l * s), c + n * (w * m.r.uniform(.94, 1.08) * s), r, r * .92, por(F.NUEVO if m.r.random() < .15 else F.TRONCO, m.r.uniform(.80, 1.10)), .015, 5 if malla.BAJO else 6, 1)
    for s in (-1, 1):
        q = n * (s * ancho * .43) + ARRIBA * (z + .012)
        m.tubo(a + q, b + q, .018, .017, 6, tono=por(E.PALO, .72), segs=max(1, round(L / .6)), combado=.004)
        for i in range(0 if malla.BAJO else round(L / .30)):
            m.torno(a + d * (L * (i + .5) / max(1, round(L / .30))) + q, [(.018, -.020), (.027, -.012), (.027, .012), (.018, .020)], 7, "cuerda", (.72, .54, .36), giro=d.to_track_quat('Z', 'Y').to_matrix())


@pieza
def cubo(m, x, z, lado, alto, tono=None, hueco=0):
    """Un bastión redondo de troncos clavados en el agua, lleno de tierra, con una olla o un cráneo arriba."""
    c, r, k = S(x, z), lado / 2 + .005, 10 if malla.BAJO else 17
    for i in range(k):
        a = 2 * math.pi * i / k
        p = c + V((math.cos(a) * r, math.sin(a) * r, 0))
        g = math.pi * r / k * 1.12
        F.palo_claro(m, p + ARRIBA * -.45, p + ARRIBA * (alto + m.r.uniform(-.02, .05)), g, g * .90, por(F.NUEVO if m.r.random() < .2 else F.TRONCO, m.r.uniform(.82, 1.10)), .055, 6, 2)
    m.torno(c + ARRIBA * (alto - .11), [(r, 0), (r * .5, .035), (.001, .045)], 12, "barro", por(BARRO, .8))
    for h in (.13, alto - .10):
        m.torno(c + ARRIBA * h, [(r + .020, -.018), (r + .042, -.010), (r + .042, .010), (r + .020, .018)], k, "cuerda", (.72, .54, .36))
    if z > 0:
        E.poste(m, c + ARRIBA * (alto - .10), c + ARRIBA * (alto + .16), .024)
        F.craneo(m, c + V((0, -.03, alto + .17)), (0, -1, .3), .125)
    else:
        Z.vasija(m, c + ARRIBA * (alto - .075), .090, "imbiza")


@pieza
def postes_de_tierra(m):
    """Los dos postes que marcan el paso, forrados con la soga del reino y con su cola de vaca."""
    for s in (-1, 1):
        p = S(s * N.POSTE, FONDO - .035)
        F.palo_claro(m, p + ARRIBA * (MUELLE - .06), p + ARRIBA * .70, .066, .056, por(F.TRONCO, 1.0), .04, 8, 2)
        E.faja_reino(m, p, .070, .40, .58, .066)
        E.cola(m, p + ARRIBA * .665, ARRIBA, .034)


@pieza
def pilar_del_fuego(m, x, z):
    """El pilar de barro con la faja del reino y, arriba, la olla negra donde arde el fuego."""
    c, alto, r0 = S(x, z), N.ALTO_PILAR - .045, N.PILAR / 2
    m.torno(c + ARRIBA * PIE, [(r0 + .06, 0), (r0 + .055, -PIE - .06), (r0 + .02, -PIE + .035)], 14, "mampo", por(PIEDRA, .8))
    E.torre_barro(m, c, r0 + .010, r0 - .025, -.02, alto, CAL, n=18)
    E.faja_reino(m, c, r0 + .006, .20, .36, r0 - .006)
    r, q = .158, c + ARRIBA * alto
    m.torno(q, [(r * .60, 0), (r * .95, .040), (r * 1.10, .095), (r * 1.02, .150), (r * .92, .165), (r * .98, .185), (r * .88, .185), (r * .80, .130), (.001, .110)], 16, "olla", (1.2, 1.1, 1.0))
    N._lena(m, q + ARRIBA * .125, r)
    m.mancha(q + ARRIBA * .19, "hollin", .22, 0, .8)
    return q + ARRIBA * .150


@pieza
def torre(m):
    """El tambor de barro sobre su pie de piedra, con la falda de paja, y encima la casa redonda del que mira el mar."""
    T = N.TORRE
    m.torno(T + ARRIBA * PIE, [(.56, 0), (.545, -PIE - .08), (.52, -PIE + .02), (.40, -PIE + .055)], 22, "mampo", por(PIEDRA, .85))
    for i in range(8 if malla.BAJO else 14):
        a = 2 * math.pi * i / (8 if malla.BAJO else 14)
        m.roca(T + V((math.cos(a) * .52, math.sin(a) * .52, -.05)), m.r.uniform(.055, .085), .75, m.r.uniform(.55, .8))
    E.torre_barro(m, T, .445, .400, .0, Z2 + .06, CAL, n=26)
    for i in range(6):
        a = -math.pi / 2 + 2 * math.pi * i / 6
        n = V((math.cos(a), math.sin(a), 0))
        E.arco_paja(m, T + n * .425, ARRIBA.cross(n), 0, .16, .29, .06, .042, .060)
    Fo = E.Cono(.590, .74, T + ARRIBA * (Z2 - .13), 12, 97.0, .10)
    E.techo_paja(m, Fo, 3, (.80, .935), desde=Fo.en_z(.27), tapa=False, n=34)
    m.torno(T + ARRIBA * (Z2 - .09), [(.555, 0), (.36, .13)], 18, "hueco", (.9, .8, .7))
    E.torre_barro(m, T, .310, .290, Z2 + .05, Z3 - .10, CAL, n=20)
    for i in range(6):
        a = -math.pi / 2 + 2 * math.pi * i / 6
        n = V((math.cos(a), math.sin(a), 0))
        E.arco_paja(m, T + n * .296, ARRIBA.cross(n), 0, .115, .20, Z2 + .135, .030, .036)
    E.techo_paja(m, Z.Forma(.400, .36, 2.1, .4, T + ARRIBA * (Z3 - .16), 10, .012, 98.0), 5, (.52, .80), "reino", n=28)


_bote = N.bote


def bote(m, x, z, giro):
    return _bote(m, x, z, giro, .58, .175, (.92, .70, .50))


def _barril(m, c, r=.055, h=.13, acostado=None, tono=None):
    Z.vasija(m, c, r * 1.05, "imbiza" if r > .058 else "ukhamba")


def _cajon(m, c, l=.13, h=.1, giro=0.0, abierto=False):
    Z.cesto(m, c, l * .52)


N.ob = types.SimpleNamespace(**{**vars(N.ob), "barril": _barril, "cajon": _cajon})
_pared, _ojo, _rampa = N.pared, N.ojo_de_agua, N.rampa


def pared(m, o, d, L, hiladas=N.HILADAS, tono=None, huecos=(), **k):
    _pared(m, o, d, L, hiladas, PIEDRA, huecos, **k)


def ojo_de_agua(m, o, d, x, r, z, hondo, tono=None):
    _ojo(m, o, d, x, r, z, hondo, por(PIEDRA, 1.15))


def rampa(m):
    _rampa(m, (1.14, .94, .72))


E.cambiar(N, tapas, cubo, postes_de_tierra, pilar_del_fuego, torre, bote, pared, ojo_de_agua, rampa)

if __name__ == "__main__":
    obra = E.variante("puerto", ("vasija", "cesto", "craneo", "lanza", "cola", "arco_paja", "cuero", "isihlangu", "cuerno"), SIN_REVES=("muelle",))
    taller.sacar("zulu_puerto", N.armar, (1024, 1024), 6, salida=etnia.carpeta(D), obras=taller.con_obra({"puerto": obra}, sys.modules[__name__], N, E, F, Z, N.O, N.ob))
    taller.anotar(f"edificios/edificio9_etnia{D.RAZA}.tscn", N.LUGARES)
