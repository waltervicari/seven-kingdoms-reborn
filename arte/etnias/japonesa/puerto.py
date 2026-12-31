"""El puerto japonés, de 3x3: el muelle en U, los fuegos, la carga y el bote son los de todas las naciones (arte/edificios/puerto.py).
  la torre           una torre de vigía cuadrada: yeso entre postes, el balcón del reino, el piso alto blanco del castillo y el techo de faldón y hastial en
                     teja del reino, con los caballetes grises
  la entrada         los dos postes del reino son un torii, con los dos travesaños del mismo color y el lomo oscuro
  el muelle          piedra gris, con el piso de tablones
Es un solo modelo que se gira para los cuatro lados. Lo que no está acá sale del neutro, que se carga como N. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import importlib.util
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D_ = etnia.abrir(__file__)
import fabrica as B  # noqa: E402     la carpeta de la etnia va primero en sys.path
import fuerte as F  # noqa: E402
import malla  # noqa: E402
import obra as O  # noqa: E402
import partes as J  # noqa: E402
import taller  # noqa: E402
from fabrica import AHUMADA, BLANCO, DEL_REINO, GRIS  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, terna, uvr  # noqa: E402
from partes import PIEDRA, mad, puesto  # noqa: E402

_de = importlib.util.spec_from_file_location("puerto_neutro", etnia.RAIZ / "arte/edificios/puerto.py")      # con otro nombre: este archivo también se llama puerto
N = importlib.util.module_from_spec(_de)
_de.loader.exec_module(N)
P, TORRE, Z1, Z2, Z3 = N.S, N.TORRE, N.Z1, N.Z2, N.Z3

MUELLE = (1.16, 1.17, 1.16)                   # la piedra del muelle: gris
TABLON = (1.10, .92, .74)
M1, M2 = .365, .275                           # medio lado de cada piso


@pieza
def tapas(m, a, b, n, ancho=N.ANCHO, z=N.MUELLE, tono=None, largo=None):
    """El piso del muelle, de tablones atravesados sobre la piedra, con un borde más oscuro."""
    L, d = (b - a).length, (b - a).normalized()
    q = lambda x, c, h=0.0: a + d * x + n * (ancho * c) + ARRIBA * (z + h)
    m.cara([q(0, -.48, -.040), q(L, -.48, -.040), q(L, .48, -.040), q(0, .48, -.040)], [uvr("hueco", .1, .05)] * 4, ARRIBA)
    k = max(2, round(L / (.20 if malla.BAJO else .115)))
    for i in range(k):
        x, e = L * (i + .5) / k, m.r.uniform(-.004, .003)
        m.tabla(q(x, -.56 + m.r.uniform(-.02, .02), e - .013), q(x, .56 + m.r.uniform(-.02, .02), e - .013), L / k - .006, .026, ARRIBA, por(TABLON, m.r.uniform(.80, 1.12)))


N.tapas = tapas                               # la llama N.muelle


@pieza
def torre(m):
    """La torre de vigía: cuadrada, en dos pisos."""
    N.pie_de_la_torre(m, por(PIEDRA, .52), .500)
    with puesto(m, TORRE.x, TORRE.y):
        for o, d, L in O.lados(2 * M1 + .03, 2 * M1 + .03):
            F.ishigaki(m, o, d, L, .200, 1, .030, z=Z1 - .06, ancho=(.15, .28), borde=0)
        J.cuerpo(m, 2 * M1, 2 * M1, .190, Z2, ("cpc", "cvc", "cpc", "cvc"), cal=BLANCO, tono=AHUMADA, tabla=por(AHUMADA, 1.6), poste=.044, riel=.40)
        s, k = M1 + .115, 5 if malla.BAJO else 9      # el balcón del reino, de tablas, con su canto y la baranda baja
        for i in range(k):
            y = -s + 2 * s * (i + .5) / k
            m.tabla((-s, y, Z2 + .012), (s, y, Z2 + .012), 2 * s / k - .004, .022, ARRIBA, 1.0 * m.r.uniform(.92, 1.08), x=1.0)
        for o, d, L in O.lados(2 * s, 2 * s):
            m.viga(o - d * .015 + ARRIBA * (Z2 - .020), o + d * (L + .015) + ARRIBA * (Z2 - .020), .036, .060, tono=1.0 * m.r.uniform(.92, 1.06), x=1.0, bisel=.12)
            m.viga(o + ARRIBA * (Z2 - .066), o + d * L + ARRIBA * (Z2 - .066), .050, .034, reg="cepillada", bisel=0, tono=AHUMADA)
            for q in (.0, .5):
                m.viga(o + d * L * q + ARRIBA * Z2, o + d * L * q + ARRIBA * (Z2 + .135), .026, .026, arriba=d, reg="cepillada", bisel=0, tono=AHUMADA)
            m.viga(o - d * .03 + ARRIBA * (Z2 + .125), o + d * (L + .03) + ARRIBA * (Z2 + .125), .026, .024, reg="cepillada", bisel=0, tono=por(AHUMADA, 1.2))
        v = [(.28, .22), (.72, .22)]
        F.cuerpo_blanco(m, 2 * M2, 2 * M2, Z2 + .010, Z3 + .060, (v, [(.5, .30)], v, [(.5, .30)]), zocalo=.34, hv=.50)
        with B.tejas_del_reino():
            J.irimoya(m, M2 + .215, M2 + .195, Z3, M2 + .015, .195, Z3 + .125, 1.500, DEL_REINO, sale=.050, escalon=.024, punta=.034, sem=11.0, tabla=por(AHUMADA, 1.5), placa=.115, cabios=False)
    m.mancha(TORRE + V((0, -M1, Z2 - .10)), "chorro", .05, .28, .6)


@pieza
def postes_de_tierra(m):
    """El torii de la entrada, del color del reino: los dos postes, el travesaño de abajo y el de arriba, curvo, con su lomo oscuro."""
    y, x0, zt = N.FONDO - .035, N.POSTE, 1.060
    for s in (-1, 1):
        q = P(s * x0, y)
        m.tubo(q + ARRIBA * (N.MUELLE - .03), q - V((s * .028, 0, 0)) + ARRIBA * (zt - .05), .066, .056, 10, tono=.95, x=1.0, caps=(False, False))
        m.torno(q + ARRIBA * (N.MUELLE - .03), [(.076, 0), (.080, .020), (.078, .115), (.066, .120)], 11, "cepillada", por(AHUMADA, .8))
    m.viga(P(-x0 - .10, y, zt - .220), P(x0 + .10, y, zt - .220), .044, .062, tono=.95, x=1.0, bisel=.12)
    m.viga(P(0, y, zt - .200), P(0, y, zt - .03), .060, .034, arriba=V((0, -1, 0)), tono=1.0, x=1.0, bisel=0, caps=False)
    pts = [(-x0 - .230, .060), (-x0 - .02, .006), (0, -.006), (x0 + .02, .006), (x0 + .230, .060)]
    for (a, b), (c, e) in zip(pts, pts[1:]):
        m.viga(P(a, y, zt + b), P(c, y, zt + e), .082, .072, tono=1.0, x=1.0, bisel=.10)
        m.viga(P(a - (.015 if a < -x0 else 0), y, zt + b + .050), P(c + (.015 if c > x0 else 0), y, zt + e + .050), .116, .030, reg="cepillada", tono=por(AHUMADA, .9), bisel=0)


@pieza
def faroles_de_piedra(m):
    """Uno en cada esquina del fondo, con su techito."""
    for s in (-1, 1):
        c = P(s * N.LADO, N.FONDO - .055, N.CUBO_ATRAS - .06)
        m.torno(c, [(.075, 0), (.070, .035), (.034, .060), (.030, .170), (.066, .195), (.066, .215)], 9, "roca", por(PIEDRA, .85))
        m.bloque(c + ARRIBA * .255, (.090, .090, .085), "lona", 0, tono=(1.9, 1.5, .9), sin=("z-", "z+"))
        for a in (-1, 1):
            for b in (-1, 1):
                m.viga(c + V((a * .043, b * .043, .210)), c + V((a * .043, b * .043, .300)), .022, .022, reg="roca", bisel=0, tono=por(PIEDRA, .8), caps=False)
        m.torno(c + ARRIBA * .295, [(.118, .018), (.112, 0), (.060, .046), (.020, .066), (.026, .088), (.001, .112)], 6, "roca", por(PIEDRA, .75))


@pieza
def barriles_de_sake(m):
    """Los barriles forrados de estera, apilados sobre el muelle del oeste, y fardos de arroz en el del este."""
    z = N.MUELLE + .002
    r, h = .062, .115
    for x, y, e in ((-N.LADO - .055, .30, 0), (-N.LADO + .070, .31, 0), (-N.LADO + .006, .305, h)):
        c = P(x, y, z + e)
        m.torno(c, [(r * .90, 0), (r * 1.02, h * .22), (r * 1.02, h * .78), (r * .92, h), (.001, h + .003)], 11, "estera", 1.45)
        for q in (.20, .80):
            m.torno(c + ARRIBA * h * q, [(r, -.008), (r * 1.10, 0), (r, .008)], 9, "cuerda", .95)
        m.torno(c + ARRIBA * h * .36, [(r * 1.025, 0), (r * 1.045, .002), (r * 1.045, h * .28), (r * 1.025, h * .285)], 11, "manto", 1.15)
    G = V((0, 1, 0)).to_track_quat("Z", "Y").to_matrix()
    for x, e in ((-.075, 0), (.065, 0), (-.005, .108)):
        c = P(N.LADO + x, -.56, z + .062 + e)
        m.torno(c, [(.001, 0), (.058, .010), (.064, .030), (.064, .190), (.058, .210), (.001, .220)], 10, "estera", m.r.uniform(1.3, 1.6), giro=G)
        for q in (.05, .11, .17) if not malla.BAJO else (.11,):
            m.torno(c + V((0, q, 0)), [(.062, -.007), (.070, 0), (.062, .007)], 8, "cuerda", .85, giro=G)


ENTERAS = (*getattr(N, "ENTERAS", ()), "oni")


def armar():
    m = Malla(1260)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    N.muelle(m, MUELLE); van("muelle")
    N.rampa(m)
    postes_de_tierra(m); van("rampa y torii")
    N.LUGARES["Fuego1"] = N.pilar_del_fuego(m, -N.FUEGO, N.BOCA, tono=MUELLE)
    N.LUGARES["Fuego2"] = N.pilar_del_fuego(m, N.FUEGO, N.BOCA, tono=MUELLE); van("fuegos")
    torre(m); van("torre")
    faroles_de_piedra(m)
    barriles_de_sake(m); van("faroles y barriles")
    amarra = N.carga(m)
    N._soga(m, amarra, N.bote(m, -.79, .04, 173))
    N.rocas(m); van("bote y carga")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 6, .010)
    B.revisar_huella({"puerto": m})
    return {"puerto": m}


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/puerto_obra.py", juntas=ENTERAS, partes={"faroles_de_piedra": (.865, .885), "barriles_de_sake": (.870, .892)}, MENUDO=(4e-3, (.50, .36)))
    taller.sacar("japonesa_puerto", armar, (1024, 1024), 6, salida=etnia.carpeta(D_),
                 obras=taller.con_obra({"puerto": obra}, sys.modules[__name__], N, B, F, J, O, N.ob))
    for n, q in N.LUGARES.items():
        print("  lugar", n, *(round(e, 3) for e in taller.godot(q)))
    taller.anotar("edificios/edificio9_etnia7.tscn", N.LUGARES)
