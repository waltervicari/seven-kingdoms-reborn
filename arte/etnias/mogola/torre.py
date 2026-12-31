"""La torre de la ciencia mogola: los mismos pisos y la misma esfera que la de todos (arte/edificios/torre.py), hecha un pabellón de Agra.

Las dos ruedas de piedra son acá ruedas de diez paños de arenisca, cada uno con su arco de lóbulos en mármol; los de abajo, con celosía al fondo, y entre ellos,
columnas de loto. La cornisa es un alero de losas con la faja del reino, y sobre ella van diez bulbos de mármol; el borde de arriba es blanco, con pétalos. La esfera,
los aros que giran, el disco y la alfombra son los del neutro. Semillas 1290 a 1299. GPL-3.0-or-later. Parte de 7k-moderno.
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
from malla import V, pieza, por, terna, uvr  # noqa: E402
from oficio import MARMOL, OSCURA, ROJA, ROSADA, cerca, puesto  # noqa: E402

N = Q.neutro("torre", PUERTA=12.5)
import obra as O  # noqa: E402

aca, PISO, COL, C1, REMATE = N.en_el_eje, N.PISO, N.COLUMNAS, N.CORNISA1, N.REMATE
R2, T0, T1 = N.TAMBOR
LADO = 2 * math.tan(math.pi / 10)                      # el lado de un decágono, por su apotema
PETALOS = (1.30, 1.95, 1.95)                           # sobre «talla»


@pieza
def aro_franja(m, r, z0, z1, reg, tono, alto, n=30):
    """Una franja de la etnia alrededor de la torre. alto = lo que mide en el atlas."""
    n = cerca(n, 20)
    w = 2 * math.pi * r / n * alto / (z1 - z0)
    for i in range(n):
        a, b = (360 * (i + e) / n for e in (0, 1))
        m.cara([N.p(r, a, z0), N.p(r, b, z0), N.p(r, b, z1), N.p(r, a, z1)], [uvr(reg, *q) for q in ((i * w, alto - .002), (i * w + w, alto - .002), (i * w + w, .002), (i * w, .002))], N.fuera((a + b) / 2), terna(tono))


@pieza
def toldo(m, r1, r0, z0, z1, z2):
    """El paño del reino tendido sobre el alero, en rueda: cuelga un poco en el canto y sube hacia la torre, un gajo más claro y otro más oscuro."""
    n = cerca(30, 20)
    w = 2 * math.pi * r1 / n
    for i in range(n):
        a, b = 360 * i / n, 360 * (i + 1) / n
        u, t = .2 + w * (i % 9), por(Q.REINO, 1.0 if i % 2 else .84)
        for q, v0, v1, nor in (((N.p(r1 - .002, a, z1), N.p(r1 - .002, b, z1), N.p(r0, b, z2), N.p(r0, a, z2)), .13, 0, V((0, 0, 1))), ((N.p(r1, a, z0), N.p(r1, b, z0), N.p(r1 - .002, b, z1), N.p(r1 - .002, a, z1)), .18, .13, N.fuera((a + b) / 2))):
            m.cara(list(q), [uvr("manto", x, .05 + y) for x, y in ((u, v0), (u + w, v0), (u + w, v1), (u, v1))], nor, t)


def pano(m, r, z0, z1, aw, ah, pie, fin, tono_fin, uv, lobulos, hondo=.07, marco=.030):
    """Un lado del decágono: la pared con su hueco, lo que hay al fondo y el arco de mármol. pie = a qué alto empieza el hueco."""
    w = r * LADO
    lado = (V((-w / 2 - .002, -r, z0)), V((1, 0, 0)), w + .004)
    x = lado[2] / 2 - aw / 2
    m.muro(*lado, z1 - z0, "arenisca", [(x, pie, aw, ah)], tono=por(ROJA, m.r.uniform(.94, 1.06)), paso=.2, fondo=hondo, vacio=True)
    q = [V((a, -r + hondo - .004, z0 + pie + b)) for a, b in ((-aw / 2, 0), (aw / 2, 0), (aw / 2, ah), (-aw / 2, ah))]
    m.cara(q, [uvr(fin, *p) for p in uv], (0, -1, 0), tono_fin)
    T.arco(m, lado, x, pie, aw, ah, marco, "arenisca", MARMOL, .014, umbral=False, lobulos=lobulos)


@aca
def piso_bajo(m):
    """Diez paños con su arco: el del sur es la puerta y los demás, ventanas de piedra calada."""
    for i in range(10):
        with puesto(m, 0, 0, 0, 36 * i):
            if i == 0:
                pano(m, COL - .025, PISO - .02, C1 + .01, .275, .66, 0, "hueco", (.8, .75, .7), ((.1, .05),) * 4, 4, .12)
            else:
                pano(m, COL - .025, PISO - .02, C1 + .01, .225, .42, .22, "celosia", (1.1, 1.1, 1.1), ((.02, .42), (.23, .42), (.23, .02), (.02, .02)), 3)
                r = COL - .025
                m.bloque((0, -r - .006, PISO + .190), (.30, .040, .022), "arenisca", .004, tono=MARMOL, sin=("y+",))


@aca
def columnata(m):
    """Las columnas de loto, en las puntas del decágono."""
    for i in range(10):
        with puesto(m, 0, 0, 0, 36 * i + 18):
            T.columna(m, (0, -.655, PISO), C1 - PISO + .012, .024, tono=ROSADA)


@aca
def cornisa_baja(m):
    """El alero de losas cubierto con el paño del reino, que es lo que se ve desde arriba, y los diez bulbos blancos. El alero no pasa de .775 del eje: si no, la obra lleva un segundo andamio entero alrededor."""
    z, r = C1, COL
    N.rueda(m, [(r + .058, z), (r + .062, z + .105), (r + .02, z + .105)], 12, "arenisca", ROSADA, desde=7, parejo=.1)
    N.rueda(m, [(r + .060, z + .100), (r + .150, z + .080), (r + .152, z + .100), (r + .060, z + .150), (r + .02, z + .150)], 20, "arenisca", ROSADA, desde=2, parejo=.05, canto=.006, junta=.003)
    toldo(m, r + .160, r + .046, z + .070, z + .112, z + .176)
    for i in range(10):
        with puesto(m, 0, 0, 0, 36 * i + 18):
            m.bloque((0, -(r + .075), z + .186), (.080, .080, .062), "arenisca", .006, tono=ROJA, sin=("z-",))
            Q.cupula(m, (0, -(r + .075), z + .216), .050, 8, reg="arenisca", tono=MARMOL)


@aca
def tambor(m):
    """El segundo piso: diez arcos; en los que miran al frente, menos el del medio, el paño del reino."""
    for i, a in enumerate(N.VENTANAS):
        with puesto(m, 0, 0, 0, a):
            reino = i in (1, 9, 3, 7)
            f = (.1 + .3 * i) % 2.2
            pano(m, R2, T0 - .03, T1 + .01, .190, .300, .055, "manto" if reino else "hueco", Q.REINO if reino else (.8, .75, .7), ((f, .4), (f + .19, .4), (f + .19, .1), (f, .1)) if reino else ((.1, .05),) * 4, 3, .035 if reino else .07, .026)


@aca
def cornisa_alta(m):
    """La cornisa que vuela, con su vuelta de pétalos."""
    z, r = T1, R2
    N.rueda(m, [(r + .01, z - .002), (r + .050, z + .004), (r + .112, z + .040), (r + .112, z + .088), (r - .02, z + .088)], 14, "arenisca", ROSADA, desde=9, parejo=.1, canto=.008)
    aro_franja(m, REMATE[0] + .004, REMATE[1] + .040, REMATE[2] - .018, "talla", PETALOS, .105)


ENTERAS = (*getattr(N, "ENTERAS", ()), "cantaro", "columna", "cupula", "aro_franja")


def armar():
    m = Q.Arenisca(1290)
    cuenta, antes = [], 0
    N.ob.barril = lambda m, c, r, h, *a, **k: T.cantaro(m, c, r * 1.2)            # el aceite, en un cántaro

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    N.escalinata(m, "arenisca", ROSADA); van("escalones")
    piso_bajo(m); van("paños de abajo")
    columnata(m); van("columnas")
    cornisa_baja(m)
    N.faldon(m, COL + .040, C1 + .178, R2 - .01, T0 + .05, cerca(24, 20), "arenisca", ROJA); van("cornisa y faldón")
    tambor(m); van("tambor")
    cornisa_alta(m)
    N.faldon(m, R2 + .100, T1 + .084, REMATE[0] - .02, REMATE[1] + .040, 18, "arenisca", ROJA, filas=1)
    N.remate(m, "arenisca", MARMOL, *N.TRAJE["disco"]); van("remate")
    N.pie_de_la_esfera(m, "arenisca", MARMOL, *N.TRAJE["eje"], *N.TRAJE["aros"])
    N.esfera(m, *N.TRAJE["esfera"]); van("esfera")
    N.alfombra(m); van("alfombra")
    N.alrededor(m, *N.TRAJE["aros"], "arenisca", OSCURA); van("alrededor")
    O.cerrar(m, 7, .010)
    g = N.Malla(1291)
    N.anillos(g, *N.TRAJE["aros"], *N.TRAJE["aro_oscuro"])
    g.hornear(32, suelo=False, suciedad=0)
    print("  " + ", ".join(cuenta) + f", anillos {g.tris}", flush=True)
    return {"mogola_torre": m, "gira_y_anillos": g}


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/torre_obra.py", juntas=(*ENTERAS, "arco", "torneado"), es={"piso_bajo": "muro_bajo"}, SIN_REVES=("escalinata", "alfombra", "remate", "cornisa_baja", "cornisa_alta"))
    taller.sacar("mogola_torre", armar, (1024, 1024), 7, lugares={"gira_y_anillos": (*N.EJE, N.CENTRO)}, salida=etnia.carpeta(D),
                 obras=taller.con_obra({"mogola_torre": obra}, sys.modules[__name__], N, Q, T, O, N.ob))
