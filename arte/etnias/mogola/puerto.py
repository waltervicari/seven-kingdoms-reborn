"""El puerto mogol: la misma U de muelle, la torre en el agua y los dos fuegos del de todos (arte/edificios/puerto.py), en arenisca roja y mármol.

El muelle es un ghat de arenisca con las bocas del agua en arco de lóbulos y los bordes blancos; en las esquinas, torreones con la faja del reino y un bulbo de
mármol. La torre tiene los mismos dos cuerpos, de arcos de lóbulos entre columnas blancas, sus dos aros del reino con pétalos en el canto y, donde el neutro tiene el
piso de losas, la cúpula del reino. Mira al sur, y los otros tres son giros. Semillas 1320 a 1329. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import oficio as Q  # noqa: E402
import partes as T  # noqa: E402
import taller  # noqa: E402
from malla import ARRIBA, V, pieza, por, uvr  # noqa: E402
from oficio import MARMOL, OSCURA, ROJA, ROSADA, SOLADO, cerca, puesto  # noqa: E402

N = Q.neutro("puerto")
import obra as O  # noqa: E402

PIE, TORRE, HONDO = N.PIE, N.TORRE, -.24               # hasta dónde llega lo labrado; más abajo, en el agua, piedra lisa
PETALOS = (1.30, 1.95, 1.95)                           # sobre «talla»


# ---------- el muelle ----------
@pieza
def pared(m, o, d, L, hiladas=N.HILADAS, tono=ROJA, huecos=(), **k):
    """Una cara de arenisca con su línea de mármol; las bocas del agua, en arco de lóbulos."""
    alto, n = hiladas[-1], d.cross(ARRIBA)
    b = o + ARRIBA * HONDO
    m.muro(o + ARRIBA * PIE, d, L, HONDO - PIE, "arenisca", tono=por(tono, .6), paso=.5)
    m.muro(b, d, L, alto - HONDO, "arenisca", [(x - r, 0, 2 * r, z + r * 1.25 - HONDO) for x, r, z in huecos], tono=tono, paso=.25, fondo=N.ANCHO / 2 - .002)
    for x, r, z in huecos:
        T.arco(m, (b, d, L), x - r, 0, 2 * r, z + r * 1.25 - HONDO, .032, "arenisca", MARMOL, .012, umbral=False, lobulos=3)
    m.bloque(o + d * (L / 2) + n * .004 + ARRIBA * (alto - .030), (L, .026, .020), "arenisca", 0, Q.giro_de(d), tono=MARMOL, sin=("y+",))


@pieza
def tapas(m, a, b, n, ancho=N.ANCHO, z=N.MUELLE, tono=ROSADA, **k):
    """El piso del muelle: losas de arenisca entre dos bordes de mármol."""
    L, d = (b - a).length, (b - a).normalized()
    c = max(1, round(L / cerca(.24, .8)))
    for i in range(c):
        m.bloque(a + d * (L * (i + .5) / c) + ARRIBA * (z - .026), (L / c - .004, ancho - .040, .052), "arenisca", cerca(.006, 0), Q.giro_de(d), tono=por(ROSADA, m.r.uniform(.88, 1.10)), sin=("z-",))
    m.bloque(a + d * L / 2 + ARRIBA * (z - .036), (L, ancho - .05, .050), "arenisca", 0, Q.giro_de(d), tono=OSCURA, sin=("z-",))
    c = max(1, round(L / cerca(.46, 1.2)))
    for s in (-1, 1):
        for i in range(c):
            m.bloque(a + d * (L * (i + .5) / c) + n * (s * ancho * .47) + ARRIBA * (z - .020), (L / c - .003, .058, .052), "arenisca", cerca(.006, 0), Q.giro_de(d), tono=por(MARMOL, m.r.uniform(.90, 1.0)), sin=("z-",))


@pieza
def cubo(m, x, z, lado, alto, tono=ROJA, **k):
    """El torreón de la esquina: arenisca, la faja del reino, las cuatro puntas y un bulbo de mármol al medio."""
    p = N.S(x, z)
    with puesto(m, p.x, p.y):
        for o, d, L in O.lados(lado, lado):
            pared(m, o, d, L, (alto - .09,), tono)
        T.alero_piedra(m, lado, lado, alto - .085, .050, .024, tono=ROSADA, mensulas=0)
        T.pretil(m, lado, lado, alto - .085, .080, tono=MARMOL, piso=SOLADO, pomos=True)
        m.torno((0, 0, alto - .085), [(.115, 0), (.115, .060), (.100, .064)], 8, "arenisca", ROSADA, fase=math.pi / 8)
        Q.cupula(m, (0, 0, alto - .022), .100, 8, reg="arenisca", tono=MARMOL)


# ---------- la torre ----------
@pieza
def cuerpo(m, r, k, z0, z1, puerta, columna, tono=ROJA, filete=MARMOL, reg="arenisca"):
    """Un cuerpo de la torre: en cada paño un arco de lóbulos, y en cada quiebre una columna de mármol."""
    w, za = puerta
    for i, o, d, L, n in N.panos(r, k):
        h = za + w * 1.3 - z0
        lado = (o + ARRIBA * z0, d, L)
        m.muro(*lado, z1 - z0, "arenisca", [(L / 2 - w, 0, 2 * w, h)], tono=por(tono, m.r.uniform(.94, 1.08)), paso=.24, fondo=.07)
        T.arco(m, lado, L / 2 - w, 0, 2 * w, h, .022, "arenisca", MARMOL, .012, umbral=False, lobulos=2)
        T.columna(m, o + n * .006 + ARRIBA * z0, z1 - z0, columna * .62, tono=ROSADA)


@pieza
def aro(m, r0, r1, z, tablas, tono=.84, cae=.035, canto=.055):
    """El aro del reino: un toldo tenso en rueda, y en el canto la vuelta de pétalos de mármol."""
    k = cerca(tablas * 2 // 3, 14)
    p = lambda i, r, h: TORRE + V((math.cos(2 * math.pi * i / k), math.sin(2 * math.pi * i / k), 0)) * r + ARRIBA * h
    a = 2 * math.pi * r1 / k
    v = a * .105 / (canto + .012)
    for i in range(k):
        n = p(i + .5, 1, 0) - TORRE
        m.cara([p(i, r1, z + .012), p(i + 1, r1, z + .012), p(i + 1, r0, z + cae + .014), p(i, r0, z + cae + .014)], [uvr("manto", .2 + a * (i % 9) + x, .10 + y) for x, y in ((0, .12), (a, .12), (a, 0), (0, 0))], ARRIBA, por(Q.REINO, 1.0 if i % 2 else .88))
        m.cara([p(i, r1, z - canto), p(i + 1, r1, z - canto), p(i + 1, r1, z + .012), p(i, r1, z + .012)], [uvr("talla", v * i + x, y) for x, y in ((0, .103), (v, .103), (v, .002), (0, .002))], n, PETALOS)
        m.cara([p(i, r0 - .02, z - canto), p(i + 1, r0 - .02, z - canto), p(i + 1, r1, z - canto), p(i, r1, z - canto)], [uvr("arenisca", x, .1 + y) for x, y in ((0, 0), (a, 0), (a, .1), (0, .1))], -ARRIBA, por(ROSADA, .5))


@pieza
def techo(m, r, z, tono=ROSADA, reg="arenisca"):
    """La cúpula del reino sobre su tambor bajo."""
    m.torno((TORRE.x, TORRE.y, z - .045), [(r, 0), (r, .050), (r * .74, .052), (r * .74, .085), (r * .60, .087)], cerca(20, 14), "arenisca", ROSADA)
    Q.cupula(m, (TORRE.x, TORRE.y, z + .040), r * .62, 10, alto=1.20)


N.pared, N.tapas, N.cubo, N.cuerpo, N.aro, N.piso_de_arriba = pared, tapas, cubo, cuerpo, aro, techo
N.ojo_de_agua = lambda *a, **k: None                       # el arco ya viene en la pared

ENTERAS = (*getattr(N, "ENTERAS", ()), "cantaro", "columna", "cupula")
LUGARES = {}


def armar():
    m = Q.Arenisca(1320)
    cuenta, antes = [], 0
    N.ob.barril = lambda m, c, r, h, **k: T.cantaro(m, c, r * 1.12)

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    N.muelle(m, ROJA); van("muelle")
    N.rampa(m, (1.10, .72, .48))
    N.postes_de_tierra(m); van("rampa y postes")
    for q, s in (("Fuego1", -1), ("Fuego2", 1)):
        LUGARES[q] = N.pilar_del_fuego(m, s * N.FUEGO, N.BOCA, tono=ROJA)
    van("fuegos")
    N.torre(m, ROJA, ROSADA, ROSADA); van("torre")
    amarra = N.carga(m)
    proa = N.bote(m, -.79, .04, 173)
    N._soga(m, amarra, proa)
    N.rocas(m); van("bote y carga")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 6, .010)
    return {"mogola_puerto": m}


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/puerto_obra.py", juntas=(*ENTERAS, "arco", "torneado"), TROZO=(.40, .25), LOSA=.64, MENUDO=3.5e-3,
                   SIN_REVES=("muelle", "rocas", "rampa", "postes_de_tierra"), SIN_REVES_LEJOS=("muelle", "torre", "pilar_del_fuego"))
    taller.sacar("mogola_puerto", armar, (1024, 1024), 6, salida=etnia.carpeta(D),
                 obras=taller.con_obra({"mogola_puerto": obra}, sys.modules[__name__], N, Q, T, O, N.ob))
    taller.anotar("edificios/edificio9_etnia9.tscn", LUGARES)
