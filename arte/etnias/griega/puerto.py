"""El puerto griego, de 3x3. El muelle, la rampa, los fuegos y el bote son los de todos (arte/edificios/puerto.py), en la piedra de acá.

Mismos lugares y misma silueta que el neutro, y el agua a la vista en los mismos sitios. Lo que cambia:
  la torre       un faro redondo de dos cuerpos con columnas dóricas; en lugar de los aros de tablas, dos techos de tejas del reino, y arriba la punta de bronce
  los pilares    del fuego, con la greca debajo del marco del reino
  los postes     de tierra, columnas pintadas del reino con su capitel
  los cubos      de las esquinas de atrás, dos columnas votivas con palmetas
  la carga       ánforas y tinajas
Es un modelo que se gira para los cuatro lados: la torre no tiene frente. Semillas 3390 en adelante. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys
import types

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import compartido as C  # noqa: E402
import fuerte as F  # noqa: E402
import obra as O  # noqa: E402
import objetos as ob  # noqa: E402
import partes as G  # noqa: E402
import taller  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por  # noqa: E402

SEM = 3390
N = C.neutro("puerto")
N.ob = types.SimpleNamespace(cajon=ob.cajon, saco=ob.saco, barril=lambda m, c, r, h, acostado=None: G.anfora(m, c, h * 1.25, acostada=acostado) if acostado or m.r.random() < .5 else G.tinaja(m, c, h * 1.05, tapa=True))
S, TORRE, R1, R2, Z1, Z2, Z3 = N.S, N.TORRE, N.R1, N.R2, N.Z1, N.Z2, N.Z3
EJE = (TORRE.x, TORRE.y)
MUELLE = (1.42, 1.34, 1.20)


def cuerpo(m, r, k, z0, z1, puerta, col, tono, abre=0.0):
    """Un cuerpo del faro: en cada paño una puerta alta con su dintel, y una columna en cada quiebre. abre = cuánto más ancho es el pie."""
    w, h = puerta
    for i, o, d, L, n in N.panos(r, k):
        desde = len(m.P)
        m.muro(o + ARRIBA * z0, d, L, z1 - z0, "cal", [(L / 2 - w, .012, 2 * w, h)], paso=.24, fondo=.075, u0=i * L, tono=por(tono, m.r.uniform(.96, 1.04)))
        m.bloque(o + d * (L / 2) + n * .006 + ARRIBA * (z0 + h + .034), (2 * w + .060, .050, .040), "marmol", .005, math.atan2(d.y, d.x), tono=por(C.MARMOL, 1.05), sin=("y+",))
        G.columna(m, o + n * .012 + ARRIBA * z0, col, z1 - z0, tono=por(C.MARMOL, m.r.uniform(1.0, 1.07)))
        for j in range(desde, len(m.P)) if abre else ():
            p = m.P[j]
            e = 1 + abre * max(0, 1 - (p.z - z0) / (z1 - z0))
            m.P[j] = V((TORRE.x + (p.x - TORRE.x) * e, TORRE.y + (p.y - TORRE.y) * e, p.z))


@pieza
def torre(m):
    """El faro: el pie en el agua, dos cuerpos de columnas y, en cada uno, su techo del reino."""
    N.pie_de_la_torre(m, por(C.CALIZA, .72))
    cuerpo(m, R1, N.LADOS1, Z1, Z2 - .055, (.062, .330), .033, G.BLANCA, .06)
    N.cornisa(m, R1, N.LADOS1, Z2 - .008, .040, .055, C.SILLAR)
    C.banda_redonda(m, R1 + .056, Z2 - .058, R1 + .056, Z2 - .010, "guarda", .008, .135, (1.15, 1.12, 1.05), 24, veces=2 * math.pi * R1 * .127 / .048, c=EJE)
    C.techo_redondo(m, R1 + .110, Z2 + .006, R2 - .02, Z2 + .135, 22, reino=True, c=EJE)
    cuerpo(m, R2, N.LADOS2, Z2 + .080, Z3 - .045, (.050, .260), .027, G.CREMA)
    N.cornisa(m, R2, N.LADOS2, Z3 - .002, .035, .050, C.SILLAR)
    C.techo_redondo(m, R2 + .085, Z3 + .012, .014, Z3 + .235, 13, reino=True, c=EJE)
    m.torno(TORRE + ARRIBA * (Z3 + .200), [(.085, -.045), (.078, -.018), (.046, .014), (.022, .034), (.040, .062), (.022, .092), (.0008, .165)], 9, "bronce", por(F.BATIDO, 1.6))


@pieza
def postes_de_tierra(m):
    """Los dos del paso: columnas del reino, con su capitel de mármol."""
    for s in (-1, 1):
        p = S(s * N.POSTE, N.FONDO - .035, N.MUELLE - .03)
        m.bloque(p + ARRIBA * .025, (.190, .190, .060), "marmol", .008, tono=C.MARMOL, sin=("z-",))
        m.torno(p, [(.074, .05), (.070, .16), (.058, .300)], 14, "viga", .95, x=1.0)
        m.torno(p + ARRIBA * .295, [(.058, 0), (.064, .010), (.094, .040), (.094, .046)], 14, "marmol", por(C.MARMOL, 1.05))
        m.bloque(p + ARRIBA * .360, (.195, .195, .040), "marmol", .006, tono=por(C.MARMOL, 1.08))
        F.palmeta(m, p + ARRIBA * .378, .120, (0, 1, 0))
        F.palmeta(m, p + ARRIBA * .378 - V((0, .012, 0)), .120, (0, -1, 0))


@pieza
def adornos(m):
    """La greca de los pilares del fuego, y las columnas votivas de las esquinas de atrás."""
    a = N.PILAR / 2 + .046
    for s in (-1, 1):
        c = S(s * N.FUEGO, N.BOCA)
        for o, d, L in O.lados(2 * a, 2 * a, c.x, c.y):
            C.greca(m, o, o + d * L, N.ALTO_PILAR - .165, .078, .002)
        p = S(s * N.LADO, N.FONDO - .055, N.CUBO_ATRAS - .06)
        m.bloque(p + ARRIBA * .045, (.190, .190, .090), "marmol", .008, tono=C.MARMOL, sin=("z-",))
        G.columna(m, p + ARRIBA * .085, .050, .360, tono=por(C.MARMOL, 1.05), acanalada=True)
        for n in ((0, -1, 0), (0, 1, 0)):
            F.palmeta(m, p + ARRIBA * .440 + V(n) * .006, .130, n)


ENTERAS = ("columna", "anfora", "tinaja", "palmeta", "techo_redondo", "bote", "brasero")
LUGARES = {}


def armar():
    m = Malla(SEM)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    N.muelle(m, MUELLE); van("muelle")
    N.rampa(m)
    postes_de_tierra(m); van("rampa y postes")
    LUGARES["Fuego1"] = N.pilar_del_fuego(m, -N.FUEGO, N.BOCA, tono=MUELLE)
    LUGARES["Fuego2"] = N.pilar_del_fuego(m, N.FUEGO, N.BOCA, tono=MUELLE); van("fuegos")
    adornos(m); van("adornos")
    torre(m); van("torre")
    amarra = N.carga(m)
    proa = N.bote(m, -.79, .04, 173)
    N._soga(m, amarra, proa)
    N.rocas(m); van("bote y carga")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 6, .010)
    return {"puerto": m}


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/puerto_obra.py", juntas=[n for n in ENTERAS if n != "techo_redondo"], partes={"adornos": (.700, .760)}, SIN_REVES=("torre", "pilar_del_fuego"), MENUDO=4e-3)
    taller.sacar("griega_puerto", armar, (1024, 1024), 6, salida=etnia.carpeta(D),
                 obras=taller.con_obra({"puerto": obra}, sys.modules[__name__], C, F, G, O, N, ob, N.ob))
    taller.anotar("edificios/edificio9_etnia3.tscn", LUGARES)
