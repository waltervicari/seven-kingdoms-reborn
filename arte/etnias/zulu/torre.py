"""La torre de la ciencia zulú, de 2x3: un tambor de barro con dos faldas de paja, una por piso, cada una con su pollera del color del reino.

Los pisos, las ventanas, la esfera y lo que gira son del neutro (arte/edificios/torre.py). Las columnas son troncos descortezados; los escalones, de barro
apisonado; arriba, un burlete de paja abraza el parche de un tambor de cuero, y de ahí sale la esfera de cobre con sus aros de latón. Entre las ventanas cuelgan
escudos. Semilla 1230, la del neutro. GPL-3.0-or-later. Parte de 7k-moderno.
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
from edif import BARRO, F, Z  # noqa: E402
from malla import ARRIBA, V, por, uvr  # noqa: E402

N = E.neutro("torre")
p, fuera, PISO, Z1 = N.p, N.fuera, N.PISO, N.CORNISA1
R2, RA = .535, .56                      # el segundo piso y el burlete de arriba
N.TRAJE.update(esfera=("orbe", (1.30, .74, .42)), aros=("bronce", (1.25, 1.12, .84)), peana=("barro", (.62, .46, .36)), eje=("viga", (.62, .44, .32)))


@N.en_el_eje
def escalinata(m, reg, tono, escalones=N.ESCALONES):
    for i, (r, z) in enumerate(escalones):
        t = por(BARRO, (.72, .86, 1.0)[i])
        E.torre_barro(m, (0, 0, 0), r - .03, r - .035, z - .13, z, t, n=28)


@N.en_el_eje
def muro_bajo(m, reg, tono):
    E.torre_barro(m, (0, 0, 0), N.MURO1, N.MURO1 - .015, PISO - .02, Z1 + .16, por(Z.CAL, (.92, .84, .74)))


@N.en_el_eje
def puerta(m, reg, tono):
    E.arco_paja(m, (0, -N.MURO1 - .004, 0), (1, 0, 0), 0, .27, .52, PISO, .062, .10)


@N.en_el_eje
def columnata(m, reg, tono, cuantas=10):
    """Troncos claros, cada uno con su atadura."""
    for i in range(cuantas):
        a = 360 * (i + .5) / cuantas
        q = p(N.COLUMNAS, a, PISO)
        F.palo_claro(m, q - ARRIBA * .02, p(N.COLUMNAS - .005, a + m.r.uniform(-1, 1), Z1 + .14), .046, .040, por(F.TRONCO, m.r.uniform(.88, 1.10)), .02, 7, 2)
        E.O.atadura(m, q + ARRIBA * (Z1 - PISO - .10), .046, 3)
        m.torno(q, [(.075, -.01), (.070, .025), (.044, .045)], 8, "barro", por(BARRO, .8))


@N.en_el_eje
def cornisa_baja(m, reg, tono):
    """La falda de paja del primer piso, abierta sobre los troncos."""
    Fo = E.Cono(.835, 1.13, (0, 0, Z1 - .02), 14, 71.0, .10)
    E.techo_paja(m, Fo, 3, (.835, .945), desde=Fo.en_z(.415), tapa=False, n=44)
    m.torno((0, 0, Z1 + .03), [(.80, 0), (.45, .16)], 20, "hueco", (.9, .8, .7))


def faldon(*a, **k):
    """Las faldas de paja van en las cornisas."""


@N.en_el_eje
def tambor(m, reg, tono):
    """El segundo piso, de barro claro, con sus ventanas en arco y tres escudos al frente."""
    E.torre_barro(m, (0, 0, 0), R2 + .005, R2 - .010, N.TAMBOR[1] - .06, N.TAMBOR[2] + .10, por(Z.CAL, (.96, .88, .78)))
    for a in N.VENTANAS:
        E.arco_paja(m, p(R2 - .008, a, 0), ARRIBA.cross(fuera(a)), 0, .125, .235, N.VANO[0], .032, .036)


@N.en_el_eje
def cortinas(m):
    for a in (-18 - N.GIRO, 18 - N.GIRO, 54 - N.GIRO, -54 - N.GIRO):
        F.isihlangu(m, p(R2 + .045, a, N.VANO[0] - .055), (fuera(a) + ARRIBA * .06), .34, .135, reg="piel" if a % 4 else "pinta", tiras=5, chico=True)


@N.en_el_eje
def cornisa_alta(m, reg, tono):
    Fo = E.Cono(.745, .92, (0, 0, N.TAMBOR[2] - .055), 12, 72.0, .10)
    E.techo_paja(m, Fo, 3, (.82, .94), desde=Fo.en_z(.27), tapa=False, n=38)
    m.torno((0, 0, N.TAMBOR[2] - .01), [(.71, 0), (.48, .13)], 20, "hueco", (.9, .8, .7))


@N.en_el_eje
def remate(m, reg, tono, disco, tono_disco):
    """El parche de cuero, tirante, y el burlete de paja que lo aprieta."""
    z, k = N.REMATE[2] - .052, 24
    desde = len(m.T)
    nv, r = (4 if malla.BAJO else 8), .062
    c = z + .005

    def f(i, j):
        a, b = 2 * math.pi * i / k, 2 * math.pi * j / nv - .9
        g = r * (1 + (.10 if i % 2 else -.02))
        q = RA + g * math.cos(b)
        return V((q * math.cos(a), q * math.sin(a), c + g * math.sin(b))), uvr("hierba", .5 + j * .05, .02 + .28 * (i % 2)), por(por(E.PAJA, .95), .62 + .42 * max(0, math.sin(b)))
    m.grilla(f, k, nv, hacia=lambda q: V((q[0], q[1], 0)) * (1 - RA / max(.01, math.hypot(q[0], q[1]))) + ARRIBA * (q[2] - c))
    for i in range(0 if malla.BAJO else 12):
        a = 360 * i / 12
        F.vueltas(m, p(RA, a, c), ARRIBA.cross(fuera(a)), r * 1.06, 2)
    # Las puntas de las varas, abiertas sobre el burlete. Le dan al techo el ancho de las polleras: con el borde más angosto que ellas, a la obra que se
    # hace sola (guiones/obra_sola.gd) le sale un segundo andamio y se pasa de triángulos
    for i in range(12):
        a = 30 * i + 8
        m.tubo(p(RA - .05, a, z + .030), p(.820, a, z + .165), .021, .006, 4 if malla.BAJO else 5, tono=por(E.PALO, 1.15), caps=(False, False))
    E.pedazos(m, desde, lambda q: int((math.atan2(q.y, q.x) / math.tau + .5) * 12) % 12)         # cada gajo con su atadura y su vara: solas, no las sostenía nadie
    m.cara([p(RA - .03, 360 * i / 16, z) for i in range(16)], [uvr("piel", .27 + .22 * math.cos(i * math.pi / 8), .26 + .22 * math.sin(i * math.pi / 8)) for i in range(16)], ARRIBA, (1.15, 1.06, .94))


_alfombra = N.alfombra


def alfombra(m):
    """La estera del reino, con el borde de cuero claro."""
    _alfombra(m, ribete="lienzo", tono_ribete=(1.30, 1.18, .98))


@N.en_el_eje
def alrededor(m, aros, tono_aros, piedra, tono_piedra):
    """Un aro sin montar contra los escalones, las vasijas y un cesto."""
    a = -61
    M = m.M
    m.M = M @ N.Matrix.Translation(p(.985, a, .155) - fuera(a) * .045)
    N.aro(m, (fuera(a) * .90 + ARRIBA * .42).normalized(), .145, .036, .030, aros, por(tono_aros, .85), 36)
    m.M = M
    Z.vasija(m, p(.94, -84, 0), .066, "imbiza")
    Z.cesto(m, p(.97, -98, 0), .058)
    Z.vasija(m, p(.94, 60, 0), .052)
    for a, r, k in ((29, .95, .045), (36, 1.0, .028), (-26, .92, .026), (-110, .92, .040), (96, .93, .036), (128, .94, .05)):
        m.roca(p(r, a, k * .1), k, .7, .55)
    for a, r in ((27, .97), (33, .93), (40, .96), (-34, .92), (-115, .92), (84, .92), (92, .95), (100, .92)):
        N.ob.yuyo(m, p(r, a, 0), m.r.uniform(.05, .11), 5)


E.cambiar(N, escalinata, muro_bajo, puerta, columnata, cornisa_baja, faldon, tambor, cortinas, cornisa_alta, remate, alfombra, alrededor)

if __name__ == "__main__":
    obra = E.variante("torre", ("vasija", "cesto", "craneo", "lanza", "cola", "arco_paja", "cuero", "isihlangu", "cuerno"))
    taller.sacar("zulu_torre", N.armar, (1024, 1024), 7, lugares={"gira_y_anillos": (*N.EJE, N.CENTRO)}, salida=etnia.carpeta(D), obras=taller.con_obra({"torre": obra}, sys.modules[__name__], N, E, F, Z, N.O, N.ob))
