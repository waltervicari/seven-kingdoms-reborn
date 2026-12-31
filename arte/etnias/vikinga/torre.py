"""La torre de ciencia vikinga de 2x3: la escalinata, la puerta, la rueda de columnas, el segundo piso con sus ventanas, la esfera y los aros que giran en los
mismos lugares que la neutra (arte/edificios/torre.py). Lo que cambia es lo que se ve de lejos:
  el cuerpo   troncos de pie abajo, postes tallados en lugar de columnas y tablas embreadas arriba, como las iglesias de madera
  los techos  dos faldas de tejuela muy empinadas, una sobre la otra; la de arriba, pintada del reino
  arriba      cuatro dragones miran para afuera, debajo de la esfera
Se arma con las funciones del neutro: acá se cambian las que son otras, con el mismo nombre. Medidas en casilleros, frente al sur (-Y), Z arriba.
Semilla 4230. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).parents[1]), str(pathlib.Path(__file__).parent / "comun")]
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import naves as J  # noqa: E402    antes que el neutro
import malla  # noqa: E402
import obra as O  # noqa: E402
import partes as Q  # noqa: E402
import taller  # noqa: E402
from malla import ARRIBA, Malla, por  # noqa: E402

N = J.neutro("torre")
cerca, p, fuera = J.cerca, N.p, N.fuera
MURO1, COLUMNAS, CORNISA1, PISO, TAMBOR, VANO, REMATE, PUERTA = N.MURO1, N.COLUMNAS, N.CORNISA1, N.PISO, N.TAMBOR, N.VANO, N.REMATE, N.PUERTA
CUELLO = [(-.05, .0, .110, .062), (.055, .035, .105, .060), (.115, .125, .092, .056), (.125, .215, .082, .052), (.165, .270, .070, .046)]


@N.en_el_eje
def muro_bajo(m, *a):
    """Troncos de pie, uno al lado del otro; encima de la puerta, tablas."""
    m.torno((0, 0, 0), [(MURO1 - .060, PISO - .02), (MURO1 - .060, CORNISA1)], 16, "hueco", .8)
    k = cerca(22, 15)
    for i in range(k):
        g = PUERTA + (360 - 2 * PUERTA) * (i + .5) / k
        r = math.radians((360 - 2 * PUERTA) / k) * MURO1 * .53
        m.tubo(p(MURO1 - .035, g, PISO - .01), p(MURO1 - .035 + m.r.uniform(-.004, .004), g, CORNISA1 + .02), r, r * .94, 8, tono=por(J.TRONCO, m.r.uniform(.72, 1.0)), caps=(False, False))
    for i in range(3):
        g = PUERTA * 2 * (i - 1) / 3
        m.tabla(p(MURO1 + .004, g, PISO + .58), p(MURO1 + .004, g, CORNISA1 + .02), .088, .022, fuera(g), por(J.BREA, m.r.uniform(.9, 1.2)))


@N.en_el_eje
def puerta(m, *a):
    """Dos jambas talladas de una pieza y un dintel ancho, con las puntas en cabeza de dragón."""
    for s in (-1, 1):
        g = s * (PUERTA + 2.0)
        m.viga(p(MURO1 + .030, g, PISO), p(MURO1 + .030, g, PISO + .62), .060, .085, arriba=p(1, g + 90, 0), reg="talla", bisel=0, tono=por(J.VIGA, 1.12), caps=False)
    a, b = p(MURO1 + .055, -PUERTA - 7, PISO + .655), p(MURO1 + .055, PUERTA + 7, PISO + .655)
    m.viga(a, b, .050, .100, reg="talla", bisel=0, tono=por(J.VIGA, 1.12))
    for q, r in ((a, b), (b, a)):
        Q.cabeza(m, q, (q - r).normalized(), fuera(0), .048, .040, por(J.VIGA, 1.15))


@N.en_el_eje
def columnata(m, *a, cuantas=10):
    """Postes cuadrados y tallados sobre su piedra, con dos tornapuntas cada uno; un escudo en los dos de la puerta."""
    for i in range(cuantas):
        g = 360 * (i + .5) / cuantas
        t, lado = por(J.VIGA, m.r.uniform(.95, 1.15)), p(1, g + 90, 0)
        m.bloque(p(COLUMNAS, g, PISO + .035), (.155, .155, .078), "roca", .016, math.radians(g), jit=.006, tono=por(J.GRANITO, m.r.uniform(.85, 1.1)), sin=("z-",))
        m.viga(p(COLUMNAS, g, PISO + .07), p(COLUMNAS, g, CORNISA1 + .02), .088, .088, arriba=fuera(g), reg="talla", bisel=0, tono=t, caps=False)
        for z, w in ((PISO + .11, .112), (CORNISA1 - .19, .112)):
            m.bloque(p(COLUMNAS, g, z), (w, w, .036), "viga", .008, math.radians(g), tono=por(t, .85))
        for s in (-1, 1) if not malla.BAJO else ():
            c = p(COLUMNAS, g, CORNISA1 - .15)
            m.viga(c + lado * s * .03, c + lado * s * .125 + ARRIBA * .15, .036, .044, arriba=fuera(g), tono=por(t, .8), bisel=0, caps=False)
    for s in (-1, 1):
        Q.rodela(m, p(COLUMNAS + .062, 18 * s, .74), fuera(18 * s) + ARRIBA * .15, .098)


@N.en_el_eje
def cornisa_baja(m, *a):
    """La viga redonda que apoya en los postes, tallada."""
    k = 10
    for i in range(k):
        g0, g1 = 36 * (i - .5), 36 * (i + .5)
        m.viga(p(COLUMNAS + .010, g0 - 1, CORNISA1 + .040), p(COLUMNAS + .010, g1 + 1, CORNISA1 + .040), .090, .092, reg="talla", bisel=0, tono=por(J.VIGA, m.r.uniform(.90, 1.05)), caps=False)


def falda(m, r0, z0, r1, z1, desde, tono, u):
    """Diez faldones de tejuela en rueda, con una tabla en cada quiebre."""
    reino, c = tono is J.REINO, math.cos(math.pi / 10)
    a, b = r0 / c, r1 / c
    for i in range(10):
        g0, g1 = desde + 36 * (i - .5), desde + 36 * (i + .5)
        m.tejado(p(a, g0, z0), p(a, g1, z0), p(b, g0, z1), p(b, g1, z1), tono, lambda q: 0, (lambda f, x: True) if reino else None, u=(u + .37 * i) % 7, grueso=.018, faltan=.012, suelto=1.1)
        O.cumbrera_tablas(m, p(a, g0, z0 + .014), p(b, g0, z1 + .012), .020, .95)


@N.en_el_eje
def faldon(m, r0, z0, r1, z1, cuantas, reg, tono, filas=2, **k):
    """Abajo, tejuela gris que cubre la rueda de postes; arriba, la pintada."""
    if filas == 2:
        falda(m, .800, CORNISA1 + .030, TAMBOR[0] - .01, VANO[0] - .040, 0, J.TEJUELA, 1.0)
    else:
        falda(m, .705, TAMBOR[2] + .005, REMATE[0] - .02, REMATE[1] + .050, N.VENTANAS[0], J.REINO, 3.0)


@N.en_el_eje
def tambor(m, *a):
    """El segundo piso, de tablas embreadas de pie, con sus diez ventanas."""
    r, z0, z1 = TAMBOR
    z0, (v0, v1) = z0 - .02, VANO
    m.torno((0, 0, 0), [(r - .085, z0), (r - .085, z1)], 18, "hueco", .8)
    q = cerca(2, 1)
    paso = 18 / q
    w = 2 * r * math.tan(math.radians(paso / 2)) * 1.03
    for a in N.VENTANAS:
        for i in range(2 * q):
            g = a - 9 + paso * (i + .5)
            for za, zb in ((z0, v0), (v1, z1 + .03)) if i < q else ((z0, z1 + .03),):
                m.tabla(p(r, g, za), p(r, g, zb), w, .022, fuera(g), por(J.BREA, m.r.uniform(.85, 1.35)))
        e = p(1, a + 90, 0)
        for s in (-1, 1):
            c = fuera(a) * (r + .014) + e * s * .095
            m.viga(c + ARRIBA * (v0 - .02), c + ARRIBA * (v1 + .02), .030, .040, arriba=e, tono=por(J.VIGA, m.r.uniform(.95, 1.15)), bisel=0, caps=False)
        for z in (v0 - .012, v1 + .012):
            c = fuera(a) * (r + .020) + ARRIBA * z
            m.viga(c - e * .118, c + e * .118, .042, .036, tono=por(J.VIGA, m.r.uniform(.95, 1.15)), bisel=0)


@N.en_el_eje
def cornisa_alta(m, *a):
    """Las cuatro rodas con cabeza de dragón, que salen de abajo del borde."""
    for g in (45, 135, 225, 315):
        g -= N.GIRO
        J.dragon(m, p(REMATE[0] + .020, g, REMATE[1] + .040), fuera(g), CUELLO, .125, segs=8, franja="talla", tono=por(J.VIGA, 1.08))


for f in (muro_bajo, puerta, columnata, cornisa_baja, faldon, tambor, cornisa_alta):
    setattr(N, f.__name__, f)
N.Malla = lambda semilla=1: Malla({1230: 4230, 1231: 4231}.get(semilla, semilla))
ENTERAS = (*getattr(N, "ENTERAS", ()), "rodela", "cabeza", "dragon")
TRAJE = {**N.TRAJE, "escalones": ("roca", por(J.GRANITO, .95)), "remate": ("tablon", (.40, .30, .22)), "peana": ("roca", (.30, .30, .32))}


def armar():
    return N.armar(TRAJE)


def turnos(ed, comun):
    """Lo de arriba se apoya en la sombra de adentro del tambor, que no cuenta como apoyo, y esperaba a las cortinas: llegaba todo junto. Acá va por tramos."""
    comun(ed)
    van = {"cornisa_alta": (.625, .680), "faldon": (.660, .725), "remate": (.720, .785), "pie_de_la_esfera": (.788, .808)}
    for n, (a, b) in van.items():
        ps = [p for p in ed.piezas if p.parte and p.parte[0] == n and (n != "faldon" or p.c.z > 1.75)]
        z0, z1 = min(p.c.z for p in ps), max(p.c.z for p in ps)
        for p in ps:
            p.turno = b if p.mat == "hueco" else a + (b - a) * (.75 * (p.c.z - z0) / max(.01, z1 - z0) + .25 * p.azar)
    for p in ed.piezas:
        if p.junta == "esfera":
            p.turno = .815


def ajustar(ed, comun):
    comun(ed)
    for p in ed.piezas:                                 # las cabezas de dragón no se caen con el daño: van con la torre
        if p.junta == "dragon":
            p.dano = 9.0
    ed.dano_en_orden()


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/torre_obra.py", juntas=ENTERAS, turnos=turnos, ajustar=ajustar)
    taller.sacar("vikinga_torre", armar, (1024, 1024), 7, lugares={"gira_y_anillos": (*N.EJE, N.CENTRO)}, salida=etnia.carpeta(D),
                 obras=taller.con_obra({"torre": obra}, sys.modules[__name__], N, J, J.F, Q, O, N.ob))
