"""La posada maya, de 3x3 casilleros: la casa alta y la terraza son del neutro (arte/edificios/posada.py); la arquitectura, de la gente de la sede.

La casa es una vivienda grande sobre un basamento: abajo, lajas en talud y la puerta de arco falso con su mascarón; arriba, estuco con una guarda de grecas y el
techo de palma enorme, con la tela del reino en la cumbrera. La terraza lleva una baranda baja de friso pintado y, en lugar de las bolas, dos estelas con la cara del
monstruo de la montaña. Semilla 1250, la del neutro. GPL-3.0-or-later. Parte de 7k-moderno.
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
import obra as O  # noqa: E402
import taller  # noqa: E402
from edif import CALIZA, CLARA, CREMA, F, PALO, PARDA, Y  # noqa: E402
from malla import ARRIBA, V, por, uvr  # noqa: E402

N = E.neutro("posada")
CU, CV, W, FO, PB, W2, D2, ZR, MEDIA = N.CU, N.CV, N.W, N.D, N.PB, N.W2, N.D2, N.ZR, N.MEDIA
TU0, TU1, TV0, TV1, TZ, PIL = N.TU0, N.TU1, N.TV0, N.TV1, N.TZ, N.PIL
ALERO = 1.56
PISO_ALTO = PB + .10


@N.en_la_posada
def muros_bajos(m):
    """El basamento: dos cuerpos de lajas en talud, el de abajo con la cornisa del reino."""
    a, b = W / 2, FO / 2
    E.cuerpos(m, CU, CV, [(a + .075, b + .075, -.02, .40, .050, "lajas", "cenefa"), (a + .035, b + .035, .45, PB - .03, .060, "lajas", "sillar")], .030, metidas=.055)


def esquinas(m):
    """Las esquinas metidas ya están en el basamento."""


@N.en_la_posada
def puerta(m):
    """El arco falso, con la estera corrida, y arriba el mascarón."""
    v = CV - FO / 2 - .070
    E.vano(m, (0, v, 0), (1, 0, 0), CU - .17, 0, .34, .62, .075, "petate", 3)
    for i, (w, f) in enumerate(((.46, .15), (.40, .08))):
        m.bloque((CU, v - f / 2 - .02, .035 + .05 * i), (w, f, .07), "sillar", .012, jit=.004, tono=por(CLARA, 1 - .06 * i), sin=("z-", "y+"))


@N.en_la_posada
def cornisa(m):
    """La guarda de grecas que separa los pisos."""
    P = F._rect(CU, CV, W2 / 2 + .010, D2 / 2 + .010)
    F.faja(m, P, P, PB + .02, PB + .17, "greca", 1.08)


@N.en_la_posada
def frente_alto(m):
    P = F._rect(CU, CV, W2 / 2, D2 / 2)
    F.faja(m, P, P, PB + .16, 1.30, "estuco", por(CREMA, 1.08))
    F.faja(m, P, P, 1.30, ALERO + .10, "estuco", por(CREMA, 1.02))
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        E.horcon(m, (CU + sx * (W2 / 2 + .02), CV + sy * (D2 / 2 + .02), PB + .02), ALERO - PB + .06, .036)


def costados(m):
    """Van con el frente: es una sola faja."""


@N.en_la_posada
def ventana_ataud(m):
    """La ventana grande, en arco falso, con la tela del reino."""
    E.vano(m, (0, CV - D2 / 2 - .004, 0), (1, 0, 0), CU - .13, 1.05, .26, .47, .045, "manta", 3)


@N.en_la_posada
def ventanucos(m):
    u = CU + W2 / 2 + .004
    for x in (.21, .50, .79):
        E.vano(m, (u, CV - D2 / 2, 0), (0, 1, 0), x * D2 - .065, 1.08, .13, .30, .030, "petate" if x == .5 else None)


@N.en_la_posada
def armazon(m):
    """Las varas que asoman por debajo de la palma."""
    for v in (-1, 1):
        m.tubo((CU - MEDIA + .06, CV + v * (D2 / 2 + .02), ALERO + .05), (CU + MEDIA - .06, CV + v * (D2 / 2 + .02), ALERO + .05), .030, .028, 7, tono=por(PALO, .8))
    for u in (-1, 1):
        m.tubo((CU + u * (W2 / 2 + .02), CV - D2 / 2 - .10, ALERO + .03), (CU + u * (W2 / 2 + .02), CV + D2 / 2 + .10, ALERO + .03), .030, .028, 7, tono=por(PALO, .8))


@N.en_la_posada
def techo(m):
    """La palma, alta y ancha, con la cumbrera hacia el fondo, como la del neutro."""
    E.palma(m, CU, CV, D2 / 2 + .165, MEDIA + .04, ALERO, ZR + .02, 90, r=.16, sem=85.0, flecos=.5, pisos=4, cruces=5, reino=True)


@N.en_la_posada
def chimenea(m):
    """Una torrecita de estuco, con el friso del reino bajo la boca. Devuelve la boca."""
    u, v, a = CU + .235, CV + .27, .125
    P = lambda q: F._rect(u, v, q, q)
    F.faja(m, P(a), P(a), .1, 1.62, "embarro", por(CREMA, .8))
    F.faja(m, P(a), P(a), 1.60, 2.10, "estuco", por(CREMA, 1.05))
    F.losa(m, P(a + .034), 2.08, .045, "sillar", CLARA, por(CALIZA, 1.05))
    F.faja(m, P(a + .020), P(a + .002), 2.125, 2.42, "friso", 1.12)
    F.losa(m, P(a + .040), 2.42, .050, "sillar", CLARA, por(CALIZA, 1.05))
    for o, d, L in E.O.lados(2 * a + .03, 2 * a + .03, u, v):
        n = d.cross(ARRIBA)
        m.bloque(o + d * (L / 2 + .035) - n * .035 + ARRIBA * 2.58, (L - .07, .070, .22), "sillar", .012, math.atan2(d.y, d.x), jit=.004, tono=por(CLARA, m.r.uniform(.72, .90)), sin=("z-",))
    m.cara([V((u + s * .078, v + e * .078, 2.60)) for s, e in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [E.uvr("hueco", .1, .05)] * 4, ARRIBA)
    m.mancha((u, v, 2.70), "hollin", .17, 0, .9)
    return m.M @ V((u, v, 2.72))


_escalones, _piso = N.escalones, N.piso_terraza


def escalones(m):
    _escalones(m, piedra=por(CLARA, .96))


@N.en_la_posada
def arcadas(m):
    """La galería de abajo, con la luz de adentro: los dos vanos se cierran por hiladas, cada una más salida que la de abajo, como toda bóveda maya."""
    reg, tono = "embarro", (1.14, 1.06, .94)
    z0, z1 = 3 * N.ALZA, TZ - .045
    S, E_, Q, _ = O.lados(TU1 - TU0, TV1 - TV0, (TU0 + TU1) / 2, (TV0 + TV1) / 2)
    corta, ar = N.SUBE[0] - TV0, N.ADENTRO
    for (o, d, _), a, b, c, w, arr in ((S, 0, TU1 - TU0, .385, .44, .400), (E_, 0, corta, .215, .25, .460), (E_, N.SUBE[1] - TV0, TV1 - TV0, 0, 0, 0), (Q, 0, TU1 - TU0, 0, 0, 0)):
        n, g = d.cross(ARRIBA), math.atan2(d.y, d.x)
        p = lambda x, z, e=0.0: o + d * x + ARRIBA * z + n * e
        if not w:
            pie = -.02 if d is Q[1] else z0
            m.muro(p(a, pie), d, b - a, z1 - pie, reg, paso=.3, tono=tono)
            continue
        r, hh, k = w / 2, .058, 3
        luz = [r, r * .74, r * .48, r * .22]                    # media luz de cada hilada; la de más arriba es la losa que tapa
        techo = arr + hh * k
        for x0, x1, zb in ((a, c - r, z0), (c + r, b, z0), (c - r, c + r, techo)):
            q = [(x0, zb), (x1, zb), (x1, z1), (x0, z1)]
            m.cara([p(*e) for e in q], [uvr(reg, .3 + x, .02 + z1 - z) for x, z in q], n, tono)
        for i in range(k):
            z = arr + hh * (i + .5)
            for s in (-1, 1):
                l = luz[i + 1]
                an = r - l + .075
                m.bloque(p(c + s * (l + an / 2), z, -.012), (an, .092, hh * .97), "sillar", .008, g, jit=.003, tono=por(CLARA, m.r.uniform(.90, 1.10)))
        m.bloque(p(c, techo + .020, -.006), (r * 1.1, .100, .044), "sillar", .009, g, jit=.003, tono=por(CLARA, 1.10))
        for s in (-1, 1):                                       # las jambas
            for i in range(3):
                h = (arr - z0) / 3
                m.bloque(p(c + s * (r + (.040 if i % 2 else .030)), z0 + h * (i + .5), .002), (.080 if i % 2 else .060, .078, h * .97), "sillar", .010, g, jit=.004, tono=por(CLARA, m.r.uniform(.86, 1.06)))
    q = [(TU0, TV0 + .02), (TU1 - .02, TV0 + .02), (TU1 - .02, N.SUBE[0]), (TU0, N.SUBE[0])]
    m.cara([V((u, v, z0 + .004)) for u, v in q], [uvr("tabla", .1 + u, .02 + (v - TV0) * .8) for u, v in q], ARRIBA, por(ar, .55))
    m.cara([V((u, N.SUBE[0], z)) for u, z in ((TU0, z0), (TU1 - .02, z0), (TU1 - .02, z1), (TU0, z1))], [uvr("revoque", .3 + e, f) for e, f in ((0, .38), (.7, .38), (.7, .02), (0, .02))], V((0, -1, 0)), ar)
    m.cara([V((TU0 + .002, v, z)) for v, z in ((TV0 + .02, z0), (N.SUBE[0], z0), (N.SUBE[0], z1), (TV0 + .02, z1))], [uvr("revoque", 1.3 + e, f) for e, f in ((0, .38), (.4, .38), (.4, .02), (0, .02))], V((1, 0, 0)), por(ar, .85))


def piso_terraza(m):
    _piso(m, tono=(1.34, 1.10, .84), borde=CLARA)


@N.en_la_posada
def pilares(m):
    """En lugar de las bolas: dos estelas blancas con el mascarón y su remate de almena."""
    for v in (TV0 + PIL / 2 - .02, TV1 - PIL / 2 + .02):
        u = TU1 - PIL / 2 + .02
        m.bloque((u, v, TZ + .030), (.200, .200, .060), "sillar", .012, jit=.004, tono=CLARA, sin=("z-",))
        m.bloque((u, v, TZ + .215), (.150, .150, .320), "sillar", .010, jit=.003, tono=por(CLARA, 1.10), sin=("z-",))
        E.mascaron(m, (u, v - .072, TZ + .080), (0, -1, 0), .072, .27)
        E.mascaron(m, (u + .072, v, TZ + .080), (1, 0, 0), .072, .27)
        for w, z, h in ((.225, .375, .050), (.165, .420, .045), (.095, .465, .050)):
            m.bloque((u, v, TZ + z + h / 2), (w, w, h), "sillar", .009, jit=.003, tono=por(CLARA, 1.18), sin=("z-",))


@N.en_la_posada
def barandas(m):
    """Al sur y al norte, un murete con el friso del reino entre piedra clara; al este, dientes en escalera a los lados de la subida."""
    u0, u1 = TU0 + .02, TU1 - PIL + .02
    for v in (TV0 + .040, TV1 - .040):
        c, a = (u0 + u1) / 2, (u1 - u0) / 2
        P = F._rect(c, v, a, .030)
        F.faja(m, P, P, TZ + .010, TZ + .200, "greca", 1.08)
        F.losa(m, F._rect(c, v, a + .010, .048), TZ + .195, .042, "sillar", CLARA, por(CALIZA, 1.08))
    u = TU1 - .050
    for a, b in ((TV0 + PIL + .02, N.SUBE[0] - .01), (N.SUBE[1] + .01, TV1 - PIL - .02)):
        k = max(1, round((b - a) / .13))
        for i in range(k):
            y, w = a + (b - a) * (i + .5) / k, (b - a) / k
            m.bloque((u, y, TZ + .060), (.080, w * .96, .120), "sillar", .010, jit=.003, tono=por(CLARA, m.r.uniform(.94, 1.08)), sin=("z-",))
            m.bloque((u, y, TZ + .160), (.074, w * .48, .085), "sillar", .010, jit=.003, tono=por(CLARA, m.r.uniform(.98, 1.12)), sin=("z-",))


_cartel = N.cartel


def cartel(m, c, a, b, n, w, h, marco=None, fondo=None):
    _cartel(m, c, a, b, n, w, h, (1.30, 1.02, .74), fondo)


def _barril(m, c, r=.055, h=.13, acostado=None, tono=None):
    """Donde el neutro tiene barriles, acá hay ollas y canastos."""
    q = m.M
    m.M = q @ N.Matrix.Translation((0, 0, c[2]))
    if m.r.random() < .3 and r < .08:
        Y.canasto(m, c[0], c[1], r, h * .62)
    else:
        Y.olla(m, c[0], c[1], r * 1.02)
    m.M = q


N.ob = types.SimpleNamespace(**{**vars(N.ob), "barril": _barril})


@N.en_la_posada
def farol(m):
    """Un brasero de barro sobre un pie de piedra, a la derecha de la puerta. Devuelve de dónde sale la llama."""
    p = V((CU + .315, CV - FO / 2 - .15, 0))
    E.columna(m, p, .40, .042, tambores=3)
    return m.M @ F.incensario(m, p + ARRIBA * .40)


E.cambiar(N, muros_bajos, esquinas, puerta, cornisa, frente_alto, costados, ventana_ataud, ventanucos, armazon, techo, chimenea, escalones, arcadas, piso_terraza, pilares, barandas, cartel, farol)
N.z_techo = lambda du: ZR - .72 * min(1, abs(du) / MEDIA)

if __name__ == "__main__":
    obra = E.variante("posada", ("olla", "canasto", "punta_pedernal", "collar", "mascaron"))
    taller.sacar("maya_posada", N.armar, (1024, 1024), 5, salida=etnia.carpeta(D), obras=taller.con_obra({"posada": obra}, sys.modules[__name__], N, E, F, Y, N.O, N.ob))
    taller.anotar(f"edificios/edificio3_etnia{D.RAZA}.tscn", N.LUGARES)
