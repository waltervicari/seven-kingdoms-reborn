"""La torre de la ciencia griega, de 2x3: un templo redondo con el astrolabio arriba. La escalinata, el tambor, la esfera y sus aros son los de todos (arte/edificios/torre.py).

Mismos lugares y misma silueta que la neutra. Lo que cambia:
  las columnas   diez dóricas de mármol, acanaladas, con la greca corrida en la cornisa
  los techos     el de abajo, de tejas en rueda; el de arriba, de tejas del reino; los dos con palmetas en el borde
  el tambor      de sillares encalados, con medias columnas entre las ventanas del reino
  el remate      de mármol en vez de negro, y la esfera y los aros, de bronce
  a los lados    dos hermes, que cuidan la entrada
Semillas 3370 en adelante. GPL-3.0-or-later. Parte de 7k-moderno.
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
from compartido import TEJA, cerca  # noqa: E402
from malla import ARRIBA, Malla, V, por  # noqa: E402

SEM = 3370
N = C.neutro("torre")
N.ob = types.SimpleNamespace(yuyo=ob.yuyo, cajon=ob.cajon, barril=lambda m, c, r, h: G.anfora(m, c, .19))
p, PISO, MURO1, COLUMNAS, CORNISA1, TAMBOR, REMATE, PUERTA = N.p, N.PISO, N.MURO1, N.COLUMNAS, N.CORNISA1, N.TAMBOR, N.REMATE, N.PUERTA
TRAJE = {**N.TRAJE,
         "escalones": ("losas", por(C.SILLAR, .98)),
         "muro": ("losas", por(C.CALIZA, .98)),
         "tambor": ("cal", G.BLANCA),
         "remate": ("marmol", por(C.MARMOL, 1.02)),
         "peana": ("marmol", C.MARMOL),
         "esfera": ("orbe", (1.10, .92, .66)),
         "aros": ("bronce", por(F.BATIDO, 1.35)),
         "aro_oscuro": ("bronce", por(F.BATIDO, .42))}


@N.en_el_eje
def puerta(m):
    """Jambas y dintel de mármol, con un campo del reino arriba."""
    for s in (-1, 1):
        z = PISO
        for al in (.21, .18, .20):
            a = s * (PUERTA + 3.2)
            N.gajo(m, [(MURO1 + .042, z + .002), (MURO1 + .042, z + al - .002), (MURO1 - .07, z + al - .002)], a - 5, a + 5, "marmol", C.MARMOL, junta=.002)
            z += al
    N.gajo(m, [(MURO1 + .05, z), (MURO1 + .085, z + .10), (MURO1 - .02, z + .10)], -PUERTA - 11, PUERTA + 11, "marmol", por(C.MARMOL, 1.08), canto=.010)


@N.en_el_eje
def columnata(m):
    """Diez columnas dóricas; la puerta queda entre dos."""
    for i in range(10):
        G.columna(m, p(COLUMNAS, 36 * (i + .5), PISO), .056, CORNISA1 - PISO, tono=por(C.MARMOL, m.r.uniform(1.0, 1.08)), acanalada=True)


@N.en_el_eje
def cornisa_baja(m):
    """La viga redonda, con la greca corrida y una faja del reino, y la cornisa que vuela."""
    z, r = CORNISA1, COLUMNAS
    N.rueda(m, [(r + .070, z), (r + .072, z + .125), (r + .02, z + .125)], 10, "losas", C.SILLAR, desde=7, parejo=.05, corre=.001, junta=.002)
    C.banda_redonda(m, r + .080, z + .012, r + .080, z + .106, "guarda", .008, .135, (1.15, 1.12, 1.05), 30, veces=2 * math.pi * r * 1.13 * .127 / .094)
    N.rueda(m, [(r + .070, z + .122), (r + .105, z + .128), (r + .130, z + .150), (r + .130, z + .176), (r + .02, z + .176)], 12, "losas", por(C.SILLAR, 1.08), desde=2, parejo=.05, corre=.002, canto=.008)


@N.en_el_eje
def faldon(m):
    """El techo de abajo: tejas en rueda contra el tambor, con palmetas en el borde."""
    C.techo_redondo(m, COLUMNAS + .135, CORNISA1 + .188, TAMBOR[0] - .01, TAMBOR[1] + .055, 34, TEJA, palmetas=cerca(10, 10))


@N.en_el_eje
def guarda_del_tambor(m):
    """Medias columnas entre ventana y ventana, y la faja del reino debajo de la cornisa."""
    r, _, z1 = TAMBOR
    for i in range(10):
        G.columna(m, p(r + .006, 36 * (i + .5) - N.GIRO, TAMBOR[1] + .050), .026, z1 - .055 - TAMBOR[1] - .050, tono=por(C.MARMOL, 1.05))
    C.banda_redonda(m, r + .010, z1 - .056, r + .010, z1 + .004, "manto", tono=1.05, n=28)


@N.en_el_eje
def cornisa_alta(m):
    """La cornisa de mármol y, arriba, el techo de tejas del reino, con sus palmetas."""
    z, r = TAMBOR[2], TAMBOR[0]
    N.rueda(m, [(r + .012, z - .002), (r + .045, z + .004), (r + .075, z + .024), (r + .075, z + .048), (r - .02, z + .048)], 11, "losas", por(C.SILLAR, 1.08), desde=9, parejo=.05, corre=.002, canto=.007)
    C.techo_redondo(m, r + .150, z + .052, REMATE[0] - .02, REMATE[1] + .085, 32, reino=True, palmetas=cerca(10, 10))


@N.en_el_eje
def a_los_lados(m):
    """Los dos hermes de la entrada."""
    for a in (-44, 44):
        q = p(.730, a, 0)
        with F.puesto(m, 0, 0, .10):          # más afuera, el contorno crece y el andamio de la obra lleva un anillo de más
            F.herma(m, q.x, q.y, a)


ENTERAS = ("columna", "palmeta", "techo_redondo", "anillos", "herma", "anfora", "yuyo")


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

    def turnos(ed, los_de_todos):
        """La tapa negra de abajo de los techos en rueda llega cuando arriba ya está el remate: antes se veía como un disco en medio de la obra."""
        los_de_todos(ed)
        for p in ed.piezas:
            if p.mat == "hueco" and p.parte and p.parte[0] in ("faldon", "cornisa_alta"):
                p.turno = .790
    obra = Variante(etnia.RAIZ / "arte/edificios/torre_obra.py", juntas=[n for n in ENTERAS if n != "techo_redondo"], partes={"guarda_del_tambor": (.560, .640), "a_los_lados": (.860, .890)},
                    SIN_REVES=("escalinata", "alfombra", "cornisa_baja", "cornisa_alta", "faldon", "guarda_del_tambor"), MENUDO=1.2e-3, turnos=turnos)
    taller.sacar("griega_torre", armar, (1024, 1024), 7, lugares={"gira_y_anillos": (*N.EJE, N.CENTRO)}, salida=etnia.carpeta(D),
                 obras=taller.con_obra({"torre": obra}, sys.modules[__name__], C, F, G, O, N, ob, N.ob))
