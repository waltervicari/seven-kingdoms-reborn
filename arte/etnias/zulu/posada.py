"""La posada zulú, de 3x3 casilleros: la casa alta y la terraza son del neutro (arte/edificios/posada.py); la arquitectura, de la gente de la sede.

La casa es una cúpula de paja enorme, con la pollera del reino, sobre un tambor de barro y una falda de paja que da sombra a la puerta. La terraza es de barro
apisonado sobre arcos; la baranda, de cañas teñidas del color del reino; y en lugar de las bolas blancas hay dos vasijas grandes sobre pilares. Adentro y afuera, ollas de
cerveza. Semilla 1250, la del neutro. GPL-3.0-or-later. Parte de 7k-moderno.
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
from malla import ARRIBA, V, por  # noqa: E402

N = E.neutro("posada")
CU, CV, PB, ZR = N.CU, N.CV, N.PB, N.ZR
TU0, TU1, TV0, TV1, TZ, PIL = N.TU0, N.TU1, N.TV0, N.TV1, N.TZ, N.PIL
R1, R2 = .505, .450                 # el tambor de abajo y el de arriba
CAL = por(Z.CAL, (.96, .88, .78))
C = V((CU, CV, 0))


def en(g, r):
    """Un punto del muro redondo, a g radianes del frente hacia el este, y para dónde mira."""
    n = V((math.sin(g), -math.cos(g), 0))
    return C + n * r, n


@N.en_la_posada
def muros_bajos(m):
    E.torre_barro(m, C, R1 + .035, R1, -.02, PB + .12, CAL, n=26)


def esquinas(m):
    """Un muro redondo no las tiene."""


@N.en_la_posada
def puerta(m):
    """El arco de paja gorda, con el cráneo encima."""
    p, n = en(0, R1 + .042)
    E.arco_paja(m, p, (1, 0, 0), 0, .34, .56, 0, .080, .13)
    F.craneo(m, p + n * .10 + ARRIBA * .70, n + ARRIBA * .25, .150)


@N.en_la_posada
def cornisa(m):
    """La falda de paja que da sombra a la puerta."""
    Fo = E.Cono(.655, .88, (CU, CV, PB - .03), 12, 86.0, .10)
    E.techo_paja(m, Fo, 3, None, desde=Fo.en_z(.27), tapa=False)
    m.torno(C + ARRIBA * (PB + .01), [(.62, 0), (.42, .15)], 20, "hueco", (.9, .8, .7))


@N.en_la_posada
def frente_alto(m):
    E.torre_barro(m, C, R2 + .012, R2 - .008, PB + .10, 1.62, CAL, n=26)
    m.torno(C + ARRIBA * 1.125, [(R2 - .02, 0), (R2 + .022, .008), (R2 + .022, .034), (R2 - .02, .045)], 24, "barro", (.42, .30, .23))


def costados(m):
    """Va con el frente: es un solo tambor."""


@N.en_la_posada
def ventana_ataud(m):
    """La ventana grande, entre dos escudos."""
    p, n = en(0, R2 + .018)
    E.arco_paja(m, p, (1, 0, 0), 0, .21, .30, 1.165, .045, .060)
    for g in (-.52, .52):
        p, n = en(g, R2 + .050)
        F.isihlangu(m, p + ARRIBA * 1.10, n + ARRIBA * .06, .40, .165, reg="piel" if g < 0 else "pinta", tiras=6, chico=True)


@N.en_la_posada
def ventanucos(m):
    for g in (1.10, 1.62, 2.14):
        p, n = en(g, R2 + .014)
        E.arco_paja(m, p, ARRIBA.cross(n), 0, .125, .24, 1.19, .032, .042)


@N.en_la_posada
def armazon(m):
    """Las puntas de las varas, debajo del alero."""
    k = 8 if malla.BAJO else 16
    for i in range(k):
        p, n = en(2 * math.pi * (i + .5) / k, R2 - .04)
        m.tubo(p + ARRIBA * 1.50, p + n * .19 + ARRIBA * 1.475, .016, .012, 5, tono=por(E.PALO, .8))


@N.en_la_posada
def techo(m):
    """La cúpula alta, con la pollera del reino."""
    E.techo_paja(m, Z.Forma(.655, ZR - 1.43, 2.15, .45, (CU, CV, 1.45), 14, .014, 87.0), 7, (.62, .81), "reino", n=38)


@N.en_la_posada
def chimenea(m):
    """Un caño de barro áspero que asoma por la paja, con la faja del reino. Devuelve la boca."""
    c = V((CU + .235, CV + .27, 0))
    E.torre_barro(m, c, .125, .098, 1.40, 2.70, por(Z.CAL, (.90, .86, .80)), .45, .070, 14)
    E.faja_reino(m, c, .116, 2.24, 2.42)
    m.torno(c + ARRIBA * 1.98, [(.17, 0), (.155, .05), (.11, .09)], 12, "hierba", por(E.PAJA, .8))
    m.mancha(c + ARRIBA * 2.70, "hollin", .17, 0, .9)
    return m.M @ (c + ARRIBA * 2.72)


_escalones, _arcadas, _piso = N.escalones, N.arcadas, N.piso_terraza


def escalones(m):
    _escalones(m, piedra=por(BARRO, 1.02), reg="barro")


def arcadas(m):
    _arcadas(m, reg="barro", tono=por(BARRO, 1.0), piedra=(.86, .66, .48), postes=por(E.PALO, .9))


def piso_terraza(m):
    _piso(m, tono=(1.24, .98, .72), borde=(1.16, 1.0, .80))


@N.en_la_posada
def pilares(m):
    """En lugar de las bolas: dos vasijas grandes y claras sobre pilares de barro."""
    for v in (TV0 + PIL / 2 - .02, TV1 - PIL / 2 + .02):
        c = V((TU1 - PIL / 2 + .02, v, TZ))
        E.torre_barro(m, c, .088, .074, -.01, .33, CAL, n=12)
        E.faja_reino(m, c, .088, .15, .25)
        m.torno(c + ARRIBA * .325, [(.05, 0), (.092, .006), (.094, .030), (.05, .038)], 12, "barro", por(BARRO, .8))
        Z.vasija(m, c + ARRIBA * .355, .112, tono=2.1)


@N.en_la_posada
def barandas(m):
    """Cañas atadas: al sur y al norte, teñidas del color del reino entre dos palos claros; al este, al natural."""
    M = m.M
    m.M = M @ N.Matrix.Translation((0, 0, TZ))
    u0, u1 = TU0 + .02, TU1 - PIL + .02
    for v in (TV0 + .040, TV1 - .040):
        Z.biombo(m, [(u0, v), ((u0 + u1) / 2, v), (u1, v)], .20, F.REINO(), .046, F.CORDONES(), 0)
        for z, r in ((.030, .020), (.205, .026)):
            F.palo_claro(m, V((u0 - .03, v, z)), V((u1 + .01, v, z)), r, r * .9, por(F.NUEVO, 1.0), .02, 6, 2)
    u = TU1 - .050
    for a, b in ((TV0 + PIL, N.SUBE[0] - .02), (N.SUBE[1] + .02, TV1 - PIL)):
        Z.biombo(m, [(u, a), (u, (a + b) / 2), (u, b)], .19, varas_=1)
        for y in (a, b):
            E.poste(m, (u, y, 0), (u, y, .26), .024)
    m.M = M


_cartel = N.cartel


def cartel(m, c, a, b, n, w, h, marco=None, fondo=None):
    a, b, n, c = V(a), V(b), V(n), V(c)
    if w > .5:                      # el del frente va por delante de la falda de paja, sobre dos varas que salen del muro
        c = c + n * .090
        for s in (-1, 1):
            q = c + a * s * (w / 2 - .07) - b * h * .30
            m.tubo(q - n * .010, q - n * .010 + V((0, .30, .02)), .018, .018, 6, tono=por(E.PALO, .9))
    _cartel(m, c, a, b, n, w, h, (1.22, 1.0, .74), fondo)


def _barril(m, c, r=.055, h=.13, acostado=None, tono=None):
    """Donde el neutro tiene barriles, acá hay ollas de cerveza y cestos."""
    if m.r.random() < .3 and r < .08:
        Z.cesto(m, c, r * .95)
    else:
        Z.vasija(m, c, r * 1.02, "imbiza" if r > .072 else "ukhamba")


N.ob = types.SimpleNamespace(**{**vars(N.ob), "barril": _barril})


@N.en_la_posada
def farol(m):
    """Una antorcha clavada a la derecha de la puerta. Devuelve la punta."""
    p = V((CU + .33, CV - R1 - .13, 0))
    E.poste(m, p, p + ARRIBA * .44, .022)
    m.torno(p + ARRIBA * .42, [(.022, 0), (.040, .020), (.046, .075), (.030, .085), (.001, .080)], 9, "hierba", (.42, .32, .24))
    F.vueltas(m, p + ARRIBA * .445, ARRIBA, .040, 2)
    return m.M @ (p + ARRIBA * .50)


E.cambiar(N, muros_bajos, esquinas, puerta, cornisa, frente_alto, costados, ventana_ataud, ventanucos, armazon, techo, chimenea, escalones, arcadas, piso_terraza, pilares, barandas, cartel, farol)

if __name__ == "__main__":
    obra = E.variante("posada", ("vasija", "cesto", "craneo", "lanza", "cola", "arco_paja", "cuero", "isihlangu", "cuerno"), partes={"chimenea": (.440, .530)})      # parada en el tambor, antes que el techo: después, la paja esperaba a tenerla para apoyarse
    taller.sacar("zulu_posada", N.armar, (1024, 1024), 5, salida=etnia.carpeta(D), obras=taller.con_obra({"posada": obra}, sys.modules[__name__], N, E, F, Z, N.O, N.ob))
    taller.anotar(f"edificios/edificio3_etnia{D.RAZA}.tscn", N.LUGARES)
