"""El puerto maya, de 3x3 casilleros: la U de muelle, los fuegos y la torre están donde el neutro (arte/edificios/puerto.py); la arquitectura, de la gente de la sede.

La torre es un templo sobre el agua, como el faro de Tulum: un basamento de dos cuerpos en talud, la cornisa del reino y, arriba, el templete con sus puertas,
el faldón de friso y la cresta. Los cubos de las esquinas son pirámides chicas; los fuegos arden en incensarios de barro sobre pilares con la faja del reino; en lugar
del bote hay una canoa hecha de un tronco, y de carga, ollas y canastos. Mira al sur, como el neutro. Semilla 1260. GPL-3.0-or-later. Parte de 7k-moderno.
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
from edif import CALIZA, CLARA, CREMA, F, PALO, PARDA, Y  # noqa: E402
from malla import ARRIBA, V, pieza, por  # noqa: E402

N = E.neutro("puerto")
S, PIE, MUELLE, FONDO = N.S, N.PIE, N.MUELLE, N.FONDO
TX, TY = N.TORRE.x, N.TORRE.y
TONO = por(PARDA, 1.08)


@pieza
def tapas(m, a, b, n, ancho=.27, z=MUELLE, tono=None, largo=(0, 0)):
    """El piso del muelle: losas parejas de caliza y, a los dos bordes, el cordón claro que sale."""
    L, d = (b - a).length, (b - a).normalized()
    g, k = math.atan2(d.y, d.x), max(1, round(L / .36))
    for i in range(k):
        c = a + d * (L * (i + .5) / k) + ARRIBA * (z - .030)
        m.bloque(c, (L / k - .004, ancho * .74, .056), "sillar", .008, g, (m.r.uniform(-.008, .008), m.r.uniform(-.008, .008)), por(CALIZA, m.r.uniform(.84, 1.0)), jit=.003, sin=("z-",))
        for s in (-1, 1):
            m.bloque(c + n * (s * ancho * .455) + ARRIBA * .006, (L / k - .003, ancho * .22, .074), "sillar", .010, g, jit=.003, tono=por(CLARA, m.r.uniform(.98, 1.14)), sin=("z-",))


@pieza
def cubo(m, x, z, lado, alto, tono=None, hueco=0):
    """La pirámide chica de cada esquina: dos cuerpos en talud y un altar arriba."""
    a, c = lado / 2, S(x, z)
    E.cuerpos(m, c.x, c.y, [(a + .045, a + .045, PIE, .235, .045, "lajas", "sillar"), (a - .040, a - .040, .280, alto - .070, .040, "lajas", "cenefa")], .030, metidas=.045)
    m.bloque(c + ARRIBA * (alto + .010), (.150, .150, .080), "sillar", .010, jit=.003, tono=por(CLARA, 1.10), sin=("z-",))
    Y.olla(m, c.x, c.y, .046, alto + .048)


@pieza
def postes_de_tierra(m):
    """Los dos postes del reino que marcan el paso, con su collar de plumas."""
    for s in (-1, 1):
        p = S(s * N.POSTE, FONDO - .035)
        m.bloque(p + ARRIBA * (MUELLE + .045), (.19, .19, .10), "sillar", .012, jit=.004, tono=CLARA, sin=("z-",))
        E.asta_de_plumas(m, p + ARRIBA * (MUELLE + .08), p + ARRIBA * .70, .050, .20)
        for z in (.44, .56):
            m.torno(p + ARRIBA * z, [(.046, 0), (.060, .004), (.060, .024), (.046, .028)], 10, "sillar", por(CLARA, 1.1))


@pieza
def pilar_del_fuego(m, x, z):
    """El pilar de la boca, con la faja de friso del reino, y el incensario grande donde arde el fuego."""
    a, c, alto = N.PILAR / 2, S(x, z), N.ALTO_PILAR - .045
    E.cuerpos(m, c.x, c.y, [(a + .030, a + .030, PIE, .150, .035, "lajas", "sillar")], .015, tapa=False, metidas=0)
    P = F._rect(c.x, c.y, a, a)
    F.faja(m, P, F._rect(c.x, c.y, a - .010, a - .010), .185, alto - .045, "greca", 1.10)
    F.losa(m, F._rect(c.x, c.y, a + .035, a + .035), alto - .045, .045, "sillar", CLARA, por(CALIZA, 1.05))
    r, q = .158, c + ARRIBA * alto
    m.torno(q, [(r * .62, 0), (r * .46, .020), (r * .44, .045), (r * .90, .100), (r * 1.10, .165), (r * 1.16, .190), (r * 1.0, .192), (r * .84, .130), (.001, .110)], 16, "arcilla", (.86, .56, .42))
    for i in range(0 if malla.BAJO else 9):
        g = 2 * math.pi * i / 9
        m.torno(q + V((math.cos(g) * r * 1.0, math.sin(g) * r * 1.0, .110)), [(.018, 0), (.001, .026)], 5, "arcilla", (1.0, .76, .60))
    N._lena(m, q + ARRIBA * .125, r)
    m.mancha(q + ARRIBA * .19, "hollin", .22, 0, .8)
    return q + ARRIBA * .150


@pieza
def torre(m):
    """El templo del agua."""
    z2, z3 = N.Z2, N.Z3
    a = .435
    E.cuerpos(m, TX, TY, [(a + .050, a + .050, PIE, .175, .045, "lajas", "sillar"), (a - .015, a - .015, .220, z2 - .075, .062, "lajas", "cenefa")], .035, metidas=.060)
    for o, d, L in E.O.lados(2 * a - .06, 2 * a - .06, TX, TY):
        E.vano(m, o, d, L / 2 - .075, .245, .15, .245, .030, None, 0 if malla.BAJO else 2)
    b, h = .285, z3 - .155
    for i, (o, d, L) in enumerate(E.O.lados(2 * b, 2 * b, TX, TY)):
        P = [(L * q - .050, .02, .10, .24) for q in ((.24, .76) if i % 2 else (.18, .5, .82))]
        m.muro(o + ARRIBA * (z2 - .015), d, L, h - z2 + .02, "estuco", P, paso=.2, fondo=.06, tono=por(CREMA, 1.08))
        for x, z, w, q in P:
            E.vano(m, o + ARRIBA * (z2 - .015), d, x, z, w, q, .020)
    E.friso_y_cresta(m, TX, TY, b, b, h, .185, .055, .56)


_bote = N.bote


def bote(m, x, z, giro):
    """La canoa, larga y angosta."""
    return _bote(m, x, z, giro, .66, .165, (.80, .60, .44))


def _barril(m, c, r=.055, h=.13, acostado=None, tono=None):
    M = m.M
    m.M = M @ N.Matrix.Translation((0, 0, c[2]))
    Y.olla(m, c[0], c[1], r * 1.02)
    m.M = M


def _cajon(m, c, l=.13, h=.1, giro=0.0, abierto=False):
    M = m.M
    m.M = M @ N.Matrix.Translation((0, 0, c[2]))
    Y.canasto(m, c[0], c[1], l * .50, h * .8, lleno="mazorcas")
    m.M = M


N.ob = types.SimpleNamespace(**{**vars(N.ob), "barril": _barril, "cajon": _cajon})
_pared, _rampa = N.pared, N.rampa


def pared(m, o, d, L, hiladas=N.HILADAS, tono=None, huecos=(), **k):
    _pared(m, o, d, L, hiladas, TONO, huecos, **k)


_ojo = N.ojo_de_agua


def ojo_de_agua(m, o, d, x, r, z, hondo, tono=None):
    _ojo(m, o, d, x, r, z, hondo, por(CLARA, .95))


def rampa(m):
    _rampa(m, por(PALO, 1.05))


E.cambiar(N, tapas, cubo, postes_de_tierra, pilar_del_fuego, torre, bote, pared, ojo_de_agua, rampa)

if __name__ == "__main__":
    obra = E.variante("puerto", ("olla", "canasto", "punta_pedernal", "collar", "mascaron"), MENUDO=3.0e-3, SIN_REVES=("muelle",))
    taller.sacar("maya_puerto", N.armar, (1024, 1024), 6, salida=etnia.carpeta(D), obras=taller.con_obra({"puerto": obra}, sys.modules[__name__], N, E, F, Y, N.O, N.ob))
    taller.anotar(f"edificios/edificio9_etnia{D.RAZA}.tscn", N.LUGARES)
