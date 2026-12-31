"""La torre de la ciencia persa: los mismos pisos y la misma esfera que la de todos (arte/edificios/torre.py), hecha un observatorio de la meseta.

Las dos ruedas de piedra son acá ruedas de diez paños de barro, cada uno con su arco apuntado y su borde de rosetas; entre los de abajo, columnas finas de yeso. Las
lajas inclinadas y el borde de arriba son de ladrillo vidriado de turquesa, y sobre la cornisa de abajo van las almenas del reino. La esfera, los aros que giran, el
disco y la alfombra son los del neutro. Semillas 1280 a 1289. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import oficio as Q  # noqa: E402
import taller  # noqa: E402
from malla import V, por, uvr  # noqa: E402
from oficio import ADOBE, CLARO, F, S, cerca, puesto  # noqa: E402

N = Q.neutro("torre", PUERTA=12.5)
import obra as O  # noqa: E402

aca, PISO, COL, C1, REMATE = N.en_el_eje, N.PISO, N.COLUMNAS, N.CORNISA1, N.REMATE
R2, T0, T1 = N.TAMBOR
CRUDO = (1.04, .94, .82)
VIDRIO = (1.02, 1.02, 1.02)
LADO = 2 * math.tan(math.pi / 10)                      # el lado de un decágono, por su apotema


@aca
def piso_bajo(m):
    """Diez paños con su arco: el del sur es la puerta y los demás, nichos vidriados al fondo."""
    r = COL - .025
    w = r * LADO
    for i in range(10):
        with puesto(m, 0, 0, 0, 36 * i):
            o, d = V((-w / 2 - .002, -r, PISO - .02)), V((1, 0, 0))
            if i == 0:
                S.pared_arco(m, o, d, w + .004, C1 - PISO + .03, w / 2, .275, .66, ADOBE, fondo=.12, hs=.55, ribete="azulejo", ancho=.036)
            else:
                S.pared_arco(m, o, d, w + .004, C1 - PISO + .03, w / 2, .225, .62, ADOBE, fondo=.075, hs=.55, ribete="adobe", tono_ribete=CLARO, ancho=.030)
                for z in (0, .31):                               # el fondo vidriado, en dos chapas: la franja no da para el alto entero
                    m.cara([V((x, -r + .070, PISO - .02 + z + h)) for x, h in ((-.12, 0), (.12, 0), (.12, .31), (-.12, .31))], [uvr("vidriado", *q) for q in ((.05, .36), (.29, .36), (.29, .05), (.05, .05))], (0, -1, 0), (.80, .80, .80))


@aca
def columnata(m):
    """Las columnas finas de yeso, en las puntas del decágono."""
    for i in range(10):
        with puesto(m, 0, 0, 0, 36 * i + 18):
            S.columna(m, (0, -.655, PISO), C1 - PISO + .004, .020)


@aca
def cornisa_baja(m):
    """La viga de barro con el friso de rosetas, la cornisa y las almenas del reino."""
    z, r = C1, COL
    N.rueda(m, [(r + .062, z), (r + .066, z + .100), (r + .02, z + .100)], 12, "barro", CLARO, desde=7, parejo=.1)
    Q.aro_rosetas(m, 0, 0, r + .074, z + .092, .084, n=26)
    N.rueda(m, [(r + .055, z + .098), (r + .110, z + .118), (r + .150, z + .124), (r + .150, z + .170), (r + .02, z + .170)], 15, "barro", CLARO, desde=2, canto=.012)
    for i in range(10):
        with puesto(m, 0, 0, 0, 36 * i + 18):
            F.almena(m, V((0, -(r + .112), z + .166)), 0, .150, .125, .050, True)


@aca
def tambor(m):
    """El segundo piso: diez arcos; en los que miran al frente, menos el del medio, el paño del reino."""
    w = R2 * LADO
    for i, a in enumerate(N.VENTANAS):
        with puesto(m, 0, 0, 0, a):
            reino = i in (1, 9, 3, 7)
            S.pared_arco(m, V((-w / 2 - .002, -R2, T0 - .03)), V((1, 0, 0)), w + .004, T1 - T0 + .04, w / 2, .190, .345, ADOBE, fondo=.035 if reino else .07, hs=.52, fin="manto" if reino else "hueco",
                         tono_fin=S.REINO if reino else (.8, .75, .7), ribete="azulejo", ancho=.030)


@aca
def cornisa_alta(m):
    z, r = T1, R2
    Q.aro_rosetas(m, 0, 0, r + .034, z + .004, .080, n=24)
    N.rueda(m, [(r + .01, z - .002), (r + .050, z + .004), (r + .095, z + .045), (r + .112, z + .050), (r + .112, z + .088), (r - .02, z + .088)], 13, "barro", CLARO, desde=9, canto=.011)


ENTERAS = (*getattr(N, "ENTERAS", ()), "tinaja", "almena", "columna")


def armar():
    m = Q.Barro(1280)
    cuenta, antes = [], 0
    N.ob.barril = lambda m, c, r, h, *a, **k: S.tinaja(m, c, r * 1.15, True)      # el aceite, en una tinaja

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    N.escalinata(m, "adobe", CRUDO); van("escalones")
    piso_bajo(m); van("paños de abajo")
    columnata(m); van("columnas")
    cornisa_baja(m)
    N.faldon(m, COL + .070, C1 + .180, R2 - .01, T0 + .05, cerca(30, 20), "vidriado", VIDRIO); van("cornisa y faldón")
    tambor(m); van("tambor")
    cornisa_alta(m)
    N.faldon(m, R2 + .100, T1 + .084, REMATE[0] - .02, REMATE[1] + .040, 18, "barro", CLARO, filas=1)
    N.remate(m, "vidriado", VIDRIO, *N.TRAJE["disco"]); van("remate")
    N.pie_de_la_esfera(m, "barro", CLARO, *N.TRAJE["eje"], *N.TRAJE["aros"])
    N.esfera(m, *N.TRAJE["esfera"]); van("esfera")
    N.alfombra(m); van("alfombra")
    N.alrededor(m, *N.TRAJE["aros"], "adobe", CRUDO); van("alrededor")
    O.cerrar(m, 7, .010)
    g = N.Malla(1281)
    N.anillos(g, *N.TRAJE["aros"], *N.TRAJE["aro_oscuro"])
    g.hornear(32, suelo=False, suciedad=0)
    print("  " + ", ".join(cuenta) + f", anillos {g.tris}", flush=True)
    return {"persa_torre": m, "gira_y_anillos": g}


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/torre_obra.py", juntas=(*ENTERAS, "torneado"), es={"piso_bajo": "muro_bajo"}, TROZO=(.32, .20), LOSA=.55, MENUDO=1.6e-3,
                   SIN_REVES=("escalinata", "alfombra", "remate", "cornisa_baja", "cornisa_alta"), SIN_REVES_LEJOS=("tambor", "piso_bajo", "muro_bajo", "faldon"))
    taller.sacar("persa_torre", armar, (1024, 1024), 7, lugares={"gira_y_anillos": (*N.EJE, N.CENTRO)}, salida=etnia.carpeta(D),
                 obras=taller.con_obra({"persa_torre": obra}, sys.modules[__name__], N, Q, S, F, O, N.ob))
