"""La torre de la ciencia egipcia, de 2x3: un observatorio redondo con el astrolabio arriba. La escalinata, el tambor, la esfera y sus aros son los de todos (arte/edificios/torre.py).

Mismos lugares y misma silueta que la neutra. Lo que cambia:
  las columnas   diez de papiro, pintadas
  las cornisas   dos golas en rueda, con las hojas de colores, en lugar de los faldones de laja; abajo queda una azotea que da la vuelta
  el tambor      de sillares encalados, con la guarda de lotos y la faja del reino
  la puerta      jambas pintadas y el sol en el dintel
  el remate      blanco en vez de negro, y la esfera es el sol, de oro
  a los lados    dos obeliscos de granito rosado con la punta dorada
Semillas 8870 en adelante. GPL-3.0-or-later. Parte de 7k-moderno.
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
from atlas import PX, REG  # noqa: E402
from compartido import ARENA  # noqa: E402
from malla import Malla, por  # noqa: E402

SEM = 8870
N = C.neutro("torre")
N.ob = types.SimpleNamespace(yuyo=ob.yuyo, cajon=ob.cajon, barril=lambda m, c, r, h: K.vasija(m, c, .18))
p, PISO, MURO1, COLUMNAS, CORNISA1, TAMBOR, REMATE, PUERTA = N.p, N.PISO, N.MURO1, N.COLUMNAS, N.CORNISA1, N.TAMBOR, N.REMATE, N.PUERTA
TRAJE = {**N.TRAJE,
         "escalones": ("roca", por(ARENA, 1.04)),
         "muro": ("roca", por(ARENA, .96)),
         "tambor": ("yeso", K.CAL),
         "remate": ("yeso", K.BLANCO),
         "peana": ("roca", (.62, .42, .32)),
         "esfera": ("orbe", (1.36, 1.02, .46)),
         "aros": ("bronce", por(C.ORO, 1.05)),
         "aro_oscuro": ("cobre", por(C.COBRE, .62))}


@N.en_el_eje
def puerta(m):
    """Jambas pintadas y un dintel claro con el sol."""
    for s in (-1, 1):
        a = s * (PUERTA + 2.6)
        N.gajo(m, [(MURO1 + .040, PISO), (MURO1 + .036, PISO + .590), (MURO1 - .07, PISO + .590)], a - 4.6, a + 4.6, "yeso", (1.10, .56, .40), canto=.007)
    z = PISO + .590
    N.gajo(m, [(MURO1 + .048, z), (MURO1 + .052, z + .120), (MURO1 - .02, z + .120)], -PUERTA - 9, PUERTA + 9, "yeso", K.BLANCO, canto=.008)
    Q.disco(m, p(MURO1 + .058, 0, z + .062), .040, (0, -1, 0), C.SOL, .016)


@N.en_el_eje
def columnata(m):
    """Diez columnas de papiro; la puerta queda entre dos."""
    for i in range(10):
        K.columna(m, p(COLUMNAS, 36 * (i + .5), PISO), CORNISA1 - PISO, .050)


@N.en_el_eje
def cornisa_baja(m):
    """La viga redonda, con la guarda de lotos."""
    z, r = CORNISA1, COLUMNAS
    N.rueda(m, [(r + .070, z), (r + .070, z + .100), (r - .02, z + .100)], 8, "yeso", K.BLANCO, desde=7, parejo=.03, corre=0, junta=.001, canto=.005)
    C.banda_redonda(m, r + .078, z + .008, r + .078, z + .094, "friso", .004, REG["friso"][3] / PX - .004, 1.04, 30, veces=2 * math.pi * r * 1.13 * .43 / .086 * .24)


@N.en_el_eje
def faldon(m):
    """Lo que cierra el primer piso: la gola en rueda y una azotea que da la vuelta."""
    C.gola_redonda(m, COLUMNAS + .074, CORNISA1 + .098, .165, .090, TAMBOR[0] - .02)


@N.en_el_eje
def guarda_del_tambor(m):
    """Abajo, el zócalo del reino; arriba, la guarda de lotos."""
    r, z0, z1 = TAMBOR
    N.hiladas(m, r + .004, CORNISA1 + .20, z0 + .004, 1, .30, "yeso", K.CAL)
    C.banda_redonda(m, r + .013, z0 - .085, r + .013, z0 + .040, "manto", tono=1.08, n=28)
    for z in (z0 - .098, z0 + .036):
        m.torno((0, 0, z), [(r, 0), (r + .022, .003), (r + .022, .015), (r, .018)], 28, "yeso", K.BLANCO)
    C.banda_redonda(m, r + .012, z1 - .070, r + .012, z1 + .004, "friso", .004, REG["friso"][3] / PX - .004, 1.04, 28, veces=2 * math.pi * r * 1.3)


@N.en_el_eje
def cornisa_alta(m):
    C.gola_redonda(m, TAMBOR[0] + .012, TAMBOR[2], .150, .110, REMATE[0] - .04)


@N.en_el_eje
def a_los_lados(m):
    """Los dos obeliscos de la entrada."""
    for a in (-44, 44):
        C.obelisco(m, p(.745, a, .10), .98, math.radians(a))      # más afuera, el contorno crece y el andamio de la obra lleva un anillo de más


ENTERAS = ("columna", "vasija", "anillos", "yuyo")


def armar():
    t = TRAJE
    m = Malla(SEM)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    N.escalinata(m, *t["escalones"]); van("escalones")
    N.muro_bajo(m, *t["muro"])
    puerta(m); van("muro y puerta")
    columnata(m); van("columnas")
    cornisa_baja(m)
    faldon(m); van("cornisa y faldón")
    N.tambor(m, *t["tambor"])
    guarda_del_tambor(m); van("tambor")
    N.cortinas(m, cuales=(-1, 0, 1)); van("cortinas")
    cornisa_alta(m)
    N.remate(m, *t["remate"], *t["disco"]); van("remate")
    N.pie_de_la_esfera(m, *t["peana"], *t["eje"], *t["aros"])
    N.esfera(m, *t["esfera"]); van("esfera")
    N.alfombra(m); van("alfombra")
    N.alrededor(m, *t["aros"], *t["escalones"])
    a_los_lados(m); van("alrededor")
    O.cerrar(m, 7, .010)
    g = Malla(SEM + 1)
    N.anillos(g, *t["aros"], *t["aro_oscuro"])
    g.hornear(32, suelo=False, suciedad=0)
    print("  " + ", ".join(cuenta) + f", anillos {g.tris}", flush=True)
    return {"torre": m, "gira_y_anillos": g}


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/torre_obra.py", juntas=(*ENTERAS, "obelisco"), partes={"guarda_del_tambor": (.560, .640), "a_los_lados": (.860, .890)},
                    SIN_REVES=("escalinata", "alfombra", "cornisa_baja", "cornisa_alta", "remate", "guarda_del_tambor"),
                    SIN_REVES_LEJOS=("faldon", "pie_de_la_esfera", "puerta"), MENUDO=2e-3)
    taller.sacar("egipcia_torre", armar, (1024, 1024), 7, lugares={"gira_y_anillos": (*N.EJE, N.CENTRO)}, salida=etnia.carpeta(D),
                 obras=taller.con_obra({"torre": obra}, sys.modules[__name__], C, K, Q, O, N, ob, N.ob))
