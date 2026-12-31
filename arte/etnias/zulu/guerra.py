"""La fábrica de guerra zulú, de 3x3 casilleros: los lugares, los cuatro hornos y el portón son del neutro (arte/edificios/guerra.py).

Las torres son hornos de barro, gordos abajo como hormigueros, con la faja del reino y un sombrero de paja en punta. El cuerpo es una casa de jefe en tres
pisos: una empalizada, una falda de paja ancha, el tambor de barro con sus escudos y la cúpula con la pollera del reino; arriba, una choza chica de la que salen
dos cuernos de vaca enormes. El portón es un túnel de paja con dos cueros por hojas. Semilla 1240, la del neutro. GPL-3.0-or-later. Parte de 7k-moderno.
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
from malla import ARRIBA, V, por  # noqa: E402
from mathutils import Matrix  # noqa: E402

N = E.neutro("guerra")
AN, V0, V1, ZN, AN2, W0, W1, ZW, ZR = N.AN, N.V0, N.V1, N.ZN, N.AN2, N.W0, N.W1, N.ZW, N.ZR
CU, CA, C0, C1, ZC, ZCR, PU, PA, P0, ZP, ZPR = N.CU, N.CA, N.C0, N.C1, N.ZC, N.ZCR, N.PU, N.PA, N.P0, N.ZP, N.ZPR
YM, WM = (V0 + V1) / 2, (W0 + W1) / 2
ESTILO = {"jaula": {"reg": "barro", "tono": .86, "forro": "barro", "barrotes": 6}, "pie": {"reg": "mampo", "tono": (.62, .52, .46)}}


def ovalo(f):
    """La parte se arma redonda y se estira: m.M queda con el centro y la escala que devuelve el decorador."""
    def con(m, x, y, a, b, *k, **q):
        M = m.M
        m.M = M @ Matrix.Translation((x, y, 0)) @ Matrix.Diagonal((a / b, 1, 1, 1))
        try:
            return f(m, b, *k, **q)
        finally:
            m.M = M
    return con


@ovalo
def cupula(m, b, z, h, cursos, reino=None, sem=1.0, pico=.3, n=26, desde=0.0, punta="nudo"):
    E.techo_paja(m, Z.Forma(b, h, 2.1, pico, (0, 0, z), 12, .012, sem), cursos, reino, punta, n=n, desde=desde)


@ovalo
def tambor(m, b, z0, z1, tono=por(Z.CAL, (.94, .86, .76))):
    E.torre_barro(m, (0, 0, 0), b + .02, b, z0, z1, tono)


@N.en_la_torre
def polleras(m, r, h):
    """El horno: un cono de barro áspero, con un labio sobre el fuego."""
    z0, _, z2, _ = N.alturas(h)
    m.torno((0, 0, z0 - .03), [(r * .9, 0), (r * 1.20, .015), (r * 1.24, .055), (r * 1.10, .095)], 18, "barro", por(BARRO, .84))
    E.torre_barro(m, (0, 0, 0), r * 1.08, r * .74, z0 + .05, z2 + .04, BARRO, .15)


@N.en_la_torre
def anillo(m, r, h):
    _, _, z0, z1 = N.alturas(h)
    E.torre_barro(m, (0, 0, 0), r * .72, r * .68, z0, z1 + .06, por(Z.CAL, (.94, .86, .76)))
    E.faja_reino(m, (0, 0, 0), r * .74, z0 + .02, z1 - .06, r * .71)
    a = N.AL_SUR + .30
    n = N.rueda(a)
    if h > 2.5:
        F.isihlangu(m, n * (r * .84) + ARRIBA * (z0 - .04), n + ARRIBA * .05, z1 - z0 + .02, .150, tiras=5, chico=True)


@N.en_la_torre
def cucurucho(m, r, h):
    """El sombrero de paja, en punta."""
    z = N.alturas(h)[3] - .02
    E.techo_paja(m, E.Cono(r * 1.24, h - z - .06, (0, 0, z), 8, 90 + h, .16), 4, varas=.011, mechas=.3, hollin=(.0, .30))


@N.en_el_cuerpo
def zocalo(m, **k):
    pass


@N.en_el_cuerpo
def nave(m):
    """La planta baja: una empalizada de troncos descortezados contra el barro."""
    b = (V1 - V0) / 2
    for i, (o, d, L) in enumerate(E.O.lados(2 * AN - .06, V1 - V0 - .06, 0, YM)):
        E.pared_barro(m, o, d, L, -.02, ZN + .04, por(BARRO, .70), talud=.02)
    libre = [(0, PU + PA - (-AN) + .03)]
    E.empalizada(m, [(-AN, V0 - .005, 0), (AN, V0 - .005, 0)], ZN - .02, .078, 0, (.30, .62), libre)
    E.empalizada(m, [(AN + .005, V0, 0), (AN + .005, V1, 0)], ZN - .02, .082, 0, (.30, .62))
    E.empalizada(m, [(AN, V1 + .005, 0), (-AN, V1 + .005, 0)], ZN - .02, .100, 0, (.30, .62))
    E.empalizada(m, [(-AN - .005, V1, 0), (-AN - .005, V0, 0)], ZN - .02, .090, 0, (.30, .62))


@N.en_el_cuerpo
def techo_nave(m):
    """La falda de paja ancha que cubre la planta baja."""
    cupula(m, 0, YM, AN + .150, .585, ZN - .07, .56, 3, None, 91.0, 0, desde=.36)


@N.en_el_cuerpo
def piso_alto(m):
    tambor(m, 0, WM, AN2 - .02, .285, 1.02, ZW + .06)


@N.en_el_cuerpo
def ventana_larga(m):
    """Los escudos del reino y, entre ellos, dos ventanas en arco, siguiendo la curva del muro."""
    en = lambda g, e=0.0: (V((math.sin(g) * (AN2 - .02 + e), WM - math.cos(g) * (.285 + e), 0)), V((math.sin(g) * .285, -math.cos(g) * (AN2 - .02), 0)).normalized())
    for g in (-.42, .30):
        p, n = en(g, .008)
        E.arco_paja(m, p, ARRIBA.cross(n), 0, .13, .24, 1.17, .030, .040)
    for g in (-.80, -.06, .66):
        p, n = en(g, .055)
        F.isihlangu(m, p + ARRIBA * 1.10, n + ARRIBA * .08, .38, .16, reg="piel" if g > 0 else "pinta", tiras=6, chico=True)


@N.en_el_cuerpo
def techo_alto(m):
    cupula(m, 0, WM, AN2 + .115, .405, ZW - .06, ZR - ZW + .10, 5, (.52, .80), 92.0, .25, 34)


@N.en_el_cuerpo
def casita_este(m):
    """Una choza chica contra el costado, por donde se suben las piezas."""
    c = V((AN2 + .10, .17, 0))
    E.torre_barro(m, c, .150, .140, .90, 1.36, BARRO)
    n = V((.86, -.5, 0)).normalized()
    E.arco_paja(m, c + n * .143, ARRIBA.cross(n), 0, .13, .24, 1.05, .030, .036)
    E.techo_paja(m, E.Cono(.215, .27, (c.x, c.y, 1.33), 7, 93.0, .16), 3, mechas=.2)


@N.en_el_cuerpo
def casilla(m):
    y = (C0 + C1) / 2
    E.torre_barro(m, (CU, y, 0), CA - .015, CA - .035, ZR - .16, ZC + .04, por(Z.CAL, (.94, .86, .76)))
    E.arco_paja(m, (CU, y - CA + .030, 0), (1, 0, 0), 0, .12, .20, ZR + .035, .028, .036)
    E.techo_paja(m, Z.Forma(CA + .065, ZCR - ZC + .08, 2.1, .4, (CU, y, ZC - .02), 8, .010, 94.0), 4, (.48, .84), "reino", n=20)


@N.en_el_cuerpo
def cuernos(m):
    """Los de una vaca nguni, enormes: salen de los costados de la choza de arriba y se abren en lira. Al pie, atados con la soga del reino."""
    y = (C0 + C1) / 2 - .02
    for s in (-1, 1):
        o, alto = V((CU + s * (CA - .04), y, ZC - .10)), 1.0 if s < 0 else .95
        pts = [(0, 0), (.10, .005), (.20, .04), (.29, .12), (.34, .23), (.345, .35), (.31, .47), (.27, .58), (.265, .70), (.29, .80)]
        q = [o + V((s * a * 1.08, -.03 * i / 9, b * alto * 1.06)) for i, (a, b) in enumerate(pts)]
        E.cuerno(m, q, (.074, .072, .069, .064, .057, .049, .040, .030, .019, .003))
        for i, w in ((1, .070), (4, .060)):
            e = (q[i + 1] - q[i - 1]).normalized().to_track_quat('Z', 'Y').to_matrix()
            m.torno(q[i], [(w * .8, -w * .55), (w * 1.18, -w * .5), (w * 1.18, w * .5), (w * .8, w * .55)], 10, "manto", F.REINO(), giro=e)
            for f in (-.55, .55):
                m.torno(q[i] + e @ V((0, 0, w * f)), [(w * .9, -.010), (w * 1.26, -.006), (w * 1.26, .006), (w * .9, .010)], 10, "lienzo", (.36, .28, .22), giro=e)


@N.en_el_cuerpo
def porche(m):
    """El túnel de paja, del tamaño de las máquinas."""
    E.tunel(m, (PU, P0 - .05, 0), (0, 1, 0), V0 - P0 + .20, 2 * PA + .10, ZPR - .04, tono=por(E.PAJA, .92), sogas=4)
    F.craneo(m, (PU, P0 - .13, ZPR + .03), (0, -1, .3), .17)


@N.en_el_cuerpo
def porton(m):
    """Lo oscuro de adentro y dos cueros por hojas, apenas corridos."""
    y, w = P0 + .10, PA - .02
    m.cara([V((PU + a * w, y + .16, b)) for a, b in ((-1, 0), (1, 0), (1, .92), (-1, .92))], [E.uvr("hueco", .1, .05)] * 4, (0, -1, 0), (.7, .6, .5))
    for s in (-1, 1):
        a, b = V((PU + s * w, y, .84)), V((PU + s * .05, y + .02, .88))
        c, d = V((PU + s * .11, y - .03, .06)), V((PU + s * w, y - .01, .04))
        E.cuero(m, *((d, c, b, a) if s < 0 else (c, d, a, b)), "piel" if s < 0 else "pinta", .02)
    m.tubo((PU - PA, y - .01, .86), (PU + PA, y - .01, .86), .026, .024, 7, tono=por(E.PALO, .8))


@E.pieza
def taller_al_frente(m):
    """Vasijas, un cesto, la piedra de moler y las lanzas recién hechas."""
    Z.vasija(m, (-.93, -.70, 0), .082, "imbiza")
    Z.vasija(m, (-1.09, -.62, 0), .064)
    Z.cesto(m, (-.87, -.90, 0), .078)
    c = V((.02, -1.24, 0))
    m.tubo(c, c + ARRIBA * .12, .068, .060, 9, tono=por(E.PALO, .95))
    m.bloque(c + ARRIBA * .145, (.150, .100, .055), "roca", .016, .35, jit=.006, tono=(.62, .56, .52))


E.cambiar(N, polleras, anillo, cucurucho, zocalo, nave, techo_nave, piso_alto, ventana_larga, techo_alto, casita_este, casilla, cuernos, porche, porton, taller_al_frente)

if __name__ == "__main__":
    obra = E.variante("guerra", ("vasija", "cesto", "craneo", "lanza", "cola", "arco_paja", "cuero", "isihlangu", "cuerno"), SIN_REVES=("jaula",))
    taller.sacar("zulu_guerra", lambda: N.armar(ESTILO), (1024, 1024), 4, salida=etnia.carpeta(D), obras=taller.con_obra({"guerra": obra}, sys.modules[__name__], N, E, F, Z, N.O, N.ob))
    taller.anotar(f"edificios/edificio8_etnia{D.RAZA}.tscn", N.LUGARES)
