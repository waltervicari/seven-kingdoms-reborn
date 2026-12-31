"""El puerto egipcio, de 3x3. El muelle, la rampa y los fuegos son los de todos (arte/edificios/puerto.py), en arenisca.

Mismos lugares y misma silueta que el neutro, y el agua a la vista en los mismos sitios. Lo que cambia:
  la torre       redonda, en talud, con columnas de papiro; en cada piso, la faja del reino, la gola pintada en rueda y el ruedo del reino en la azotea; arriba, un
                 obelisco que hace de señal
  los pilares    del fuego, con la guarda de lotos debajo del marco del reino
  los postes     de tierra, dos papiros del reino con el capullo dorado
  los cubos      de las esquinas de atrás, dos obeliscos chicos
  la carga       vasijas y canastos; y el bote, de papiro, con las puntas levantadas
Es un modelo que se gira para los cuatro lados: la torre no tiene frente. Semillas 8890 en adelante. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys
import types

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import compartido as C  # noqa: E402
import obra as O  # noqa: E402
import objetos as ob  # noqa: E402
import partes as K  # noqa: E402
import sede as Q  # noqa: E402
import taller  # noqa: E402
from compartido import ARENA, cerca  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por  # noqa: E402

SEM = 8890
N = C.neutro("puerto")
N.ob = types.SimpleNamespace(cajon=ob.cajon, saco=ob.saco, barril=lambda m, c, r, h, acostado=None: K.vasija(m, c, h * 1.15, *(("yeso", K.TERRACOTA) if m.r.random() < .4 else ()), **({"acostada": acostado} if acostado else {})))
S, TORRE, R1, R2, Z1, Z2, Z3 = N.S, N.TORRE, N.R1, N.R2, N.Z1, N.Z2, N.Z3
EJE = (TORRE.x, TORRE.y)
MUELLE = (1.36, 1.10, .78)


def cuerpo(m, r, k, z0, z1, puerta, col, reg, tono, abre=0.0):
    """Un cuerpo de la torre: en cada paño una puerta alta con su dintel blanco, y una columna de papiro en cada quiebre. abre = cuánto más ancho es el pie."""
    w, h = puerta
    for i, o, d, L, n in N.panos(r, k):
        desde = len(m.P)
        m.muro(o + ARRIBA * z0, d, L, z1 - z0, reg, [(L / 2 - w, .012, 2 * w, h)], paso=.24, fondo=.075, u0=i * L, tono=por(tono, m.r.uniform(.96, 1.04)))
        m.bloque(o + d * (L / 2) + n * .006 + ARRIBA * (z0 + h + .032), (2 * w + .056, .050, .040), "yeso", .005, math.atan2(d.y, d.x), tono=K.BLANCO, sin=("y+",))
        K.columna(m, o + n * .014 + ARRIBA * z0, z1 - z0, col)
        for j in range(desde, len(m.P)) if abre else ():
            p = m.P[j]
            e = 1 + abre * max(0, 1 - (p.z - z0) / (z1 - z0))
            m.P[j] = V((TORRE.x + (p.x - TORRE.x) * e, TORRE.y + (p.y - TORRE.y) * e, p.z))


def aro(m, r, z, fondo):
    """La faja del reino, la gola y, adentro, el ruedo del reino sobre la azotea."""
    C.banda_redonda(m, r + .044, z - .075, r + .040, z + .004, "manto", tono=1.05, n=26, c=EJE)
    m.torno(TORRE + ARRIBA * (z - .090), [(r, 0), (r + .052, .003), (r + .052, .017), (r, .020)], 24, "yeso", K.BLANCO)
    C.gola_redonda(m, r + .036, z, .100, .058, fondo, EJE, 26)
    C.piso_redondo(m, r + .052, r - .055, z + .096, "manto", 1.05, EJE)


@pieza
def torre(m):
    """El pie en el agua, dos cuerpos de columnas y, en cada uno, su aro del reino."""
    N.pie_de_la_torre(m, por(ARENA, .60))
    cuerpo(m, R1, N.LADOS1, Z1, Z2 - .080, (.060, .310), .029, "adobe", C.CRUDO, .09)
    aro(m, R1, Z2 - .010, R2 - .02)
    cuerpo(m, R2, N.LADOS2, Z2 + .078, Z3 - .080, (.048, .235), .024, "yeso", K.CAL)
    aro(m, R2, Z3 - .010, .0)
    C.obelisco(m, TORRE + ARRIBA * (Z3 + .080), .400, .3, .058)


@pieza
def postes_de_tierra(m):
    """Los dos del paso: papiros del reino, con el capullo dorado."""
    for s in (-1, 1):
        p = S(s * N.POSTE, N.FONDO - .035, N.MUELLE - .03)
        m.torno(p, [(.098, 0), (.098, .050), (.080, .062)], 14, "yeso", K.BLANCO)
        m.torno(p, [(.060, .055), (.076, .110), (.066, .290)], 14, "viga", .95, x=1.0)
        for z in (.275, .300):
            m.torno(p + ARRIBA * z, [(.062, 0), (.076, .003), (.076, .017), (.062, .020)], 12, "yeso", K.BLANCO if z < .29 else Q.TINTA["azul"])
        m.torno(p + ARRIBA * .318, [(.058, 0), (.088, .040), (.084, .085), (.050, .140), (.002, .185)], 12, "bronce", por(C.ORO, 1.1))


@pieza
def bote(m, x, z, giro, largo=.56, tono=(1.46, 1.22, .72)):
    """El bote de papiro: atados de juncos, con la proa y la popa levantadas. Devuelve la punta de la proa."""
    g = math.radians(giro)
    d, l = V((math.sin(g), -math.cos(g), 0)), V((math.cos(g), math.sin(g), 0))
    k, o = cerca(9, 5), S(x, z, N.AGUA)
    q = lambda t, a: o + d * (largo * (t - .5)) + l * (a * max(.10, 1 - abs(2 * t - 1) ** 2.2)) + ARRIBA * (.018 + abs(a) * .35 + .150 * abs(2 * t - 1) ** 3.2)
    for a, r in ((-.066, .026), (-.024, .028), (.024, .028), (.066, .026)):
        for i in range(k):
            f = lambda t: r * (.45 + .55 * max(0, 1 - abs(2 * t - 1) ** 3))
            m.tubo(q(i / k, a), q((i + 1) / k, a), f(i / k), f((i + 1) / k), 6, "cuerda", por(tono, m.r.uniform(.92, 1.08)), caps=(i == 0, i == k - 1))
    for t in (.07, .24, .76, .93):                     # las ataduras
        w = .090 if .2 < t < .8 else .034
        m.viga(q(t, 0) - l * w + ARRIBA * .024, q(t, 0) + l * w + ARRIBA * .024, .020, .016, reg="cuerda", tono=.70, bisel=0)
    m.tabla(q(.42, 0) - l * .075 + ARRIBA * .055, q(.42, 0) + l * .075 + ARRIBA * .055, .055, .012, ARRIBA, 1.25)
    m.tubo(q(.25, .02) + ARRIBA * .055, q(.80, .035) + ARRIBA * .055, .007, .006, 6, tono=1.25)
    return q(.97, 0) + ARRIBA * .015


@pieza
def adornos(m):
    """La guarda de los pilares del fuego, los obeliscos de atrás y los canastos."""
    a = N.PILAR / 2 + .046
    for s in (-1, 1):
        c = S(s * N.FUEGO, N.BOCA)
        for o, d, L in O.lados(2 * a, 2 * a, c.x, c.y):
            C.friso(m, o, o + d * L, N.ALTO_PILAR - .170, .002, .082)
        C.obelisco(m, S(s * N.LADO, N.FONDO - .055, N.CUBO_ATRAS - .045), .62, 0, .056)
    K.canasto(m, S(-N.LADO + .06, -.13, N.MUELLE), .052)
    K.canasto(m, S(.60, N.FONDO + .02, N.MUELLE), .056)


ENTERAS = ("columna", "vasija", "canasto", "obelisco", "bote", "brasero")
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
    proa = bote(m, -.79, .04, 173)
    N._soga(m, amarra, proa)
    N.rocas(m); van("bote y carga")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 6, .010)
    return {"puerto": m}


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/puerto_obra.py", juntas=ENTERAS, partes={"adornos": (.700, .760)}, SIN_REVES=("torre", "pilar_del_fuego"), MENUDO=4e-3)
    taller.sacar("egipcia_puerto", armar, (1024, 1024), 6, salida=etnia.carpeta(D),
                 obras=taller.con_obra({"puerto": obra}, sys.modules[__name__], C, K, Q, O, N, ob, N.ob))
    taller.anotar("edificios/edificio9_etnia8.tscn", LUGARES)
