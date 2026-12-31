"""La torre de la ciencia maya, de 2x3: un observatorio redondo, como el Caracol de Chichén Itzá, sobre una plataforma de tres cuerpos en talud.

Los pisos, las ventanas, la esfera y lo que gira son del neutro (arte/edificios/torre.py). La cornisa de abajo es un faldón con el friso pintado del color del
reino, entre dos losas blancas; la de arriba, una corona de almenas en escalera. La escalera lleva las alfardas del reino. La esfera es de jade y los aros, de piedra
grabada con los glifos del calendario. Semilla 1230, la del neutro. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).parents[1]), str(pathlib.Path(__file__).parent / "modulos")]
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import edif as E  # noqa: E402
import malla  # noqa: E402
import taller  # noqa: E402
from edif import CALIZA, CLARA, CREMA, F, PARDA, Y  # noqa: E402
from malla import ARRIBA, V, por  # noqa: E402

N = E.neutro("torre")
p, fuera, PISO, Z1 = N.p, N.fuera, N.PISO, N.CORNISA1
N.MURO1, N.COLUMNAS = .455, .545
LADOS = [.715, .665, .615]             # media planta de los tres cuerpos: con las esquinas metidas, no salen de los escalones del neutro
N.TRAJE.update(esfera=("orbe", (.42, 1.12, .80)), aros=("glifos", (1.42, 1.24, .92)), aro_oscuro=("obsidiana", (.55, .55, .62)), peana=("sillar", por(CLARA, .9)), eje=("sillar", por(PARDA, .9)), remate=("sillar", CLARA), disco=("cuadrante", (.62, .92, .84)))


def aro_(m, r0, z0, r1, z1, reg, tono, n=20):
    F.faja(m, E.ronda(r0, n), E.ronda(r1, n), z0, z1, reg, tono, sombra=.9)


def losa(m, r, z, h, tono=CLARA, n=20):
    F.losa(m, E.ronda(r, n), z, h, "sillar", tono, por(CALIZA, 1.05))


@N.en_el_eje
def escalinata(m, reg, tono, escalones=()):
    c = [(LADOS[0], -.02, .070, .030, "sillar"), (LADOS[1], .100, .172, .028, "sillar"), (LADOS[2], .200, .268, .032, "cenefa")]
    E.cuerpos(m, 0, 0, [(a, a, z0, z1, h, "lajas", canto) for a, z0, z1, h, canto in c], .030, metidas=.09)


@N.en_el_eje
def muro_bajo(m, reg, tono):
    """Lajas abajo y estuco arriba, con una moldura en el medio."""
    r = N.MURO1
    aro_(m, r + .025, PISO - .02, r, .70, "lajas", PARDA)
    losa(m, r + .028, .70, .040)
    aro_(m, r, .74, r, Z1 + .01, "estuco", por(CREMA, 1.05))


@N.en_el_eje
def puerta(m, reg, tono):
    """El arco falso, con su estera."""
    E.vano(m, (0, -N.MURO1 - .012, 0), (1, 0, 0), -.125, PISO, .25, .60, .050, "petate", 3)


@N.en_el_eje
def columnata(m, reg, tono, cuantas=10):
    for i in range(cuantas):
        E.columna(m, p(N.COLUMNAS, 360 * (i + .5) / cuantas, PISO), Z1 - PISO, .050, tambores=3 if malla.BAJO else 4)


@N.en_el_eje
def cornisa_baja(m, reg, tono):
    """Losa blanca, el friso del reino en faldón y otra losa más chica."""
    losa(m, .725, Z1, .062, por(CLARA, 1.05))
    aro_(m, .715, Z1 + .062, .590, Z1 + .275, "friso", 1.12, 14)
    losa(m, .612, Z1 + .270, .045, por(CLARA, 1.05))


def faldon(*a, **k):
    """Los faldones van en las cornisas."""


@N.en_el_eje
def tambor(m, reg, tono):
    r, z0, z1 = N.TAMBOR
    aro_(m, r + .020, z0, r, N.VANO[0] - .03, "lajas", PARDA)
    aro_(m, r, N.VANO[0] - .03, r, z1 + .01, "estuco", por(CREMA, 1.08))
    b, h = .155, N.VANO[1] - N.VANO[0]
    for a in N.VENTANAS:
        E.vano(m, p(r * .995, a, 0), ARRIBA.cross(fuera(a)), -b / 2, N.VANO[0], b, h, .018)


@N.en_el_eje
def cornisa_alta(m, reg, tono):
    losa(m, N.TAMBOR[0] + .085, N.TAMBOR[2], .046)
    aro_(m, N.TAMBOR[0] + .075, N.TAMBOR[2] + .046, N.TAMBOR[0] + .020, N.REMATE[1] + .08, "greca", 1.08)


_remate = N.remate


@N.en_el_eje
def almenas(m):
    """Dientes en escalera alrededor del borde."""
    for i in range(10):
        a = 36 * (i + .5)
        for w, z, h in ((.155, 0, .060), (.080, .060, .060)):
            m.bloque(p(N.REMATE[0] - .055, a, N.REMATE[2] + z + h / 2), (w, .075, h), "sillar", .008, math.radians(a), jit=.003, tono=por(CLARA, m.r.uniform(.95, 1.10)), sin=("z-",))


def remate(m, *a):
    _remate(m, *a)
    almenas(m)


@N.en_el_eje
def alfombra(m, reg="", tono=1, ribete="", tono_ribete=1, escalones=()):
    Y.escalera(m, 0, -LADOS[2] + .03, PISO, .30, .28, 5, reino=True, tono=por(CALIZA, 1.05))


@N.en_el_eje
def alrededor(m, aros, tono_aros, piedra, tono_piedra):
    """Un aro sin montar, apoyado en la plataforma; ollas, un canasto y yuyos."""
    a = -61                                 # donde el del neutro: más al sur se sale de la huella
    c, M = p(.985, a, .155) - fuera(a) * .045, m.M
    m.M = M @ N.Matrix.Translation(c)
    N.aro(m, (fuera(a) * .90 + ARRIBA * .42).normalized(), .145, .040, .032, aros, por(tono_aros, .9), 36)
    m.M = M
    Y.olla(m, *p(.90, -86, 0).xy, .062)
    Y.canasto(m, *p(.93, -98, 0).xy, .062, .070)
    Y.olla(m, *p(.90, 62, 0).xy, .050)
    for a, r, k in ((29, .95, .040), (36, 1.0, .028), (-26, .91, .026), (96, .88, .036), (128, .98, .045)):
        m.roca(p(r, a, k * .1), k, .7, .62)
    for a, r in ((33, .96), (40, .98), (-34, .92), (84, .88), (92, .90), (100, .88), (-107, .90)):
        N.ob.yuyo(m, p(r, a, 0), m.r.uniform(.05, .11), 5)


E.cambiar(N, escalinata, muro_bajo, puerta, columnata, cornisa_baja, faldon, tambor, cornisa_alta, remate, alfombra, alrededor)

if __name__ == "__main__":
    obra = E.variante("torre", ("olla", "canasto", "punta_pedernal", "collar", "mascaron"), partes={"almenas": (.780, .800)},
                      COMO={"cortinas": {"manto": "madera"}}, SIN_REVES=("escalinata", "alfombra", "remate"))        # la torre es toda de piedra, y las llamas necesitan algo de madera de qué agarrarse
    taller.sacar("maya_torre", N.armar, (1024, 1024), 7, lugares={"gira_y_anillos": (*N.EJE, N.CENTRO)}, salida=etnia.carpeta(D), obras=taller.con_obra({"torre": obra}, sys.modules[__name__], N, E, F, Y, N.O, N.ob))
