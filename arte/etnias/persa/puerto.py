"""El puerto persa: la misma U de muelle, la torre en el agua y los dos fuegos del de todos (arte/edificios/puerto.py), en adobe.

El muelle es de ladrillo crudo, con las bocas del agua en arco apuntado y dos hileras de turquesa en los bordes de arriba. La torre tiene los mismos dos cuerpos, de
paños de barro con nichos bordeados de rosetas y columnitas de yeso, sus dos aros del reino y, donde el neutro tiene el piso de losas, una cúpula baja de turquesa.
Mira al sur, y los otros tres son giros. Semillas 1310 a 1319. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import oficio as Q  # noqa: E402
import taller  # noqa: E402
from malla import ARRIBA, V, pieza, por, uvr  # noqa: E402
from oficio import ADOBE, CLARO, S, cerca, puesto  # noqa: E402

N = Q.neutro("puerto")
import obra as O  # noqa: E402

CRUDO = (1.04, .94, .82)
PIE, TORRE, HONDO = N.PIE, N.TORRE, -.24               # hasta dónde llega el ladrillo; más abajo, en el agua, barro liso


# ---------- el muelle ----------
@pieza
def pared(m, o, d, L, hiladas=N.HILADAS, tono=ADOBE, huecos=(), **k):
    """Una cara de ladrillo crudo; las bocas del agua, en arco apuntado con su borde de turquesa."""
    alto = hiladas[-1]
    m.muro(o + ARRIBA * PIE, d, L, HONDO - PIE, "barro", tono=por(tono, .6), paso=.5)
    xs = [0.0] + [(a[0] + b[0]) / 2 for a, b in zip(sorted(huecos), sorted(huecos)[1:])] + [L]
    for (a, b), (x, r, z) in zip(zip(xs, xs[1:]), sorted(huecos)):
        S.pared_arco(m, o + d * a + ARRIBA * HONDO, d, b - a, alto - HONDO, x - a, 2 * r, z + r * 1.35 - HONDO, tono, reg="adobe", fondo=N.ANCHO / 2 - .001, hs=.60, ribete="azulejo", ancho=.034)
    if not huecos:
        m.muro(o + ARRIBA * HONDO, d, L, alto - HONDO, "adobe", tono=tono, paso=.25)


@pieza
def tapas(m, a, b, n, ancho=N.ANCHO, z=N.MUELLE, tono=ADOBE, **k):
    """El piso del muelle, de barro apisonado, con una hilera de turquesa en cada borde."""
    L, d = (b - a).length, (b - a).normalized()
    c = max(1, round(L / cerca(.45, 1.2)))
    for i in range(c):
        m.bloque(a + d * (L * (i + .5) / c) + ARRIBA * (z - .026), (L / c + .001, ancho + .045, .052), "barro", cerca(.010, 0), Q.giro_de(d), tono=por(CLARO, m.r.uniform(.96, 1.05)), sin=("z-",))
    for s in (-1, 1):
        e = n * (s * ancho * .44) + ARRIBA * (z + .004)
        S.lomo(m, a + e, b + e, .046, cerca(.118, .30))


@pieza
def cubo(m, x, z, lado, alto, tono=ADOBE, **k):
    """El cubo de la esquina: adobe, el friso de rosetas y el borde hundido con las cuatro puntas del reino."""
    p = N.S(x, z)
    with puesto(m, p.x, p.y):
        for o, d, L in O.lados(lado, lado):
            pared(m, o, d, L, (alto - .04,), tono)
        S.friso(m, lado, lado, alto - .030, .085, 0, 0, .010, tono=1.08)
        S.coronar(m, lado + .03, lado + .03, alto, .05, .070, CLARO)
        S.piso(m, lado - .09, lado - .09, alto - .045, por(S.PISO, 1.2))
        for a in (-1, 1):
            for b in (-1, 1):
                for w, h, zz in ((.105, .045, .020), (.062, .045, .062)):
                    m.bloque((a * (lado / 2 - .040), b * (lado / 2 - .040), alto + zz), (w, w, h), "pintado", cerca(.006, 0), tono=por(S.REINO, m.r.uniform(.94, 1.05)), sin=("z-",))


# ---------- la torre ----------
@pieza
def cuerpo(m, r, k, z0, z1, puerta, columna, tono=ADOBE, filete=CLARO, reg="barro"):
    """Un cuerpo de la torre: en cada paño un nicho en arco con su borde de rosetas, y en cada quiebre una columnita de yeso."""
    w, za = puerta
    for i, o, d, L, n in N.panos(r, k):
        S.pared_arco(m, o + ARRIBA * z0, d, L, z1 - z0, L / 2, 2 * w, za + w * 1.35 - z0, por(tono, m.r.uniform(.96, 1.05)), fondo=.065, hs=.58, ribete="azulejo", ancho=.024)
        c, h = o + n * .004, z1 - z0
        q = [(columna, 0), (columna * .85, .03), (columna * .62, .05), (columna * .55, h * .82), (columna * .95, h * .90), (columna * .95, h)]
        m.torno(c + ARRIBA * z0, q if cerca(1, 0) else q[::5], 8, "yeso", S.YESO)


@pieza
def aro(m, r0, r1, z, tablas, tono=.84, cae=.035, canto=.055):
    """El aro del reino, de barro pintado, que cae un poco para afuera; por debajo, el friso de rosetas."""
    k = cerca(tablas // 2, 12)
    p = lambda i, r, h: TORRE + V((math.cos(2 * math.pi * i / k), math.sin(2 * math.pi * i / k), 0)) * r + ARRIBA * h
    for i in range(k):
        t = por(S.REINO, m.r.uniform(.92, 1.06))
        n, a = p(i + .5, 1, 0) - TORRE, 2 * math.pi * r1 / k
        u = m.r.uniform(.02, .60 - a if a < .5 else .1)
        m.cara([p(i, r1, z + .012), p(i + 1, r1, z + .012), p(i + 1, r0, z + cae + .012), p(i, r0, z + cae + .012)], [uvr("pintado", u + x, .05 + y) for x, y in ((0, .1), (a, .1), (a, 0), (0, 0))], ARRIBA, t)
        m.cara([p(i, r1, z - canto), p(i + 1, r1, z - canto), p(i + 1, r1, z + .012), p(i, r1, z + .012)], [uvr("pintado", u + x, .20 + y) for x, y in ((0, .07), (a, .07), (a, 0), (0, 0))], n, por(t, .95))
        m.cara([p(i, r0 - .02, z - canto), p(i + 1, r0 - .02, z - canto), p(i + 1, r1, z - canto), p(i, r1, z - canto)], [uvr("barro", x, .1 + y) for x, y in ((0, 0), (a, 0), (a, .1), (0, .1))], -ARRIBA, por(CLARO, .5))


@pieza
def techo(m, r, z, tono=CLARO, reg="barro"):
    """La cúpula baja de turquesa, con su borde de barro."""
    m.torno((TORRE.x, TORRE.y, z - .045), [(r, 0), (r, .050), (r * .80, .052)], cerca(24, 14), "barro", CLARO)
    S.cupula(m, (TORRE.x, TORRE.y, z - .002), r * .84, .235, ojo=False, n=cerca(24, 16))


@pieza
def rosetas_del_fuego(m, x, z):
    """El friso de rosetas de los dos pilares de la boca, debajo del marco del reino."""
    p = N.S(x, z)
    S.friso(m, N.PILAR, N.PILAR, N.ALTO_PILAR - .095, .085, p.x, p.y, .010, tono=1.08)


N.pared, N.tapas, N.cubo, N.cuerpo, N.aro, N.piso_de_arriba = pared, tapas, cubo, cuerpo, aro, techo
N.ojo_de_agua = lambda *a, **k: None                       # el arco ya viene en la pared

ENTERAS = (*getattr(N, "ENTERAS", ()), "tinaja", "cupula")
LUGARES = {}


def armar():
    m = Q.Barro(1310)
    cuenta, antes = [], 0
    N.ob.barril = lambda m, c, r, h, **k: S.tinaja(m, c, r * .98, r < .0565)

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    N.muelle(m, ADOBE); van("muelle")
    N.rampa(m, por(S.ALAMO, 1.0))
    N.postes_de_tierra(m); van("rampa y postes")
    for q, s in (("Fuego1", -1), ("Fuego2", 1)):
        LUGARES[q] = N.pilar_del_fuego(m, s * N.FUEGO, N.BOCA, tono=ADOBE)
        rosetas_del_fuego(m, s * N.FUEGO, N.BOCA)
    van("fuegos")
    N.torre(m, ADOBE, CLARO, CLARO); van("torre")
    amarra = N.carga(m)
    proa = N.bote(m, -.79, .04, 173)
    N._soga(m, amarra, proa)
    N.rocas(m); van("bote y carga")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 6, .010)
    return {"persa_puerto": m}


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/puerto_obra.py", juntas=(*ENTERAS, "torneado"), es={"rosetas_del_fuego": "pilar_del_fuego"}, TROZO=(.40, .25), LOSA=.64, MENUDO=3.5e-3,
                   SIN_REVES=("muelle", "torre", "rocas", "rampa", "postes_de_tierra"), SIN_REVES_LEJOS=("muelle", "torre", "pilar_del_fuego"))
    taller.sacar("persa_puerto", armar, (1024, 1024), 6, salida=etnia.carpeta(D),
                 obras=taller.con_obra({"persa_puerto": obra}, sys.modules[__name__], N, Q, S, Q.F, O, N.ob))
    taller.anotar("edificios/edificio9_etnia5.tscn", LUGARES)
