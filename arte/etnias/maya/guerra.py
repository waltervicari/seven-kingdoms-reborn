"""La fábrica de guerra maya, de 3x3 casilleros: los lugares, los cuatro hornos y el portón son del neutro (arte/edificios/guerra.py).

Las torres son redondas, de lajas y estuco, con el fuego entre pilares de piedra, la faja de friso del color del reino y un sombrero de palma. El cuerpo es un
palacio: la planta baja en talud con el faldón pintado, el piso alto con sus arcos falsos y su techo de palma y, a caballo de la cumbrera, un templete. De ahí, en
lugar de los cuernos, suben dos serpientes emplumadas. El portón va bajo una palapa. Semilla 1240, la del neutro. GPL-3.0-or-later. Parte de 7k-moderno.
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
from edif import CALIZA, CLARA, CREMA, F, PALO, PARDA, Y  # noqa: E402
from malla import ARRIBA, V, por  # noqa: E402

N = E.neutro("guerra")
AN, V0, V1, ZN, AN2, W0, W1, ZW, ZR = N.AN, N.V0, N.V1, N.ZN, N.AN2, N.W0, N.W1, N.ZW, N.ZR
CU, CA, C0, C1, ZC, ZCR, PU, PA, P0, ZP, ZPR = N.CU, N.CA, N.C0, N.C1, N.ZC, N.ZCR, N.PU, N.PA, N.P0, N.ZP, N.ZPR
ESTILO = {"jaula": {"reg": "sillar", "tono": 1.22, "forro": "embarro", "barrotes": 7}}


def aro_(m, r0, z0, r1, z1, reg, tono, n=14):
    F.faja(m, E.ronda(r0, n), E.ronda(r1, n), z0, z1, reg, tono, sombra=.88)


def losa(m, r, z, h, n=14, tono=CLARA):
    F.losa(m, E.ronda(r, n), z, h, "sillar", tono, por(CALIZA, 1.05))


@N.en_la_torre
def polleras(m, r, h):
    """El fuste: una losa que vuela sobre el fuego, lajas en talud y otra moldura."""
    z0, _, z2, _ = N.alturas(h)
    losa(m, r * 1.22, z0 - .02, .065)
    aro_(m, r * 1.06, z0 + .045, r * .84, z2 - .03, "lajas", PARDA)
    losa(m, r * .97, z2 - .03, .045)


@N.en_la_torre
def anillo(m, r, h):
    """La faja del reino: el friso pintado, entre dos losas blancas, y una ventana hacia la cámara."""
    _, _, z0, z1 = N.alturas(h)
    aro_(m, r * .82, z0 + .015, r * .78, z1 - .02, "friso", 1.12, 12)
    losa(m, r * .92, z1 - .025, .040)
    aro_(m, r * .74, z1 + .015, r * .74, z1 + .09, "estuco", por(CREMA, .9), 10)
    a = N.AL_SUR + .30
    n = N.rueda(a)
    E.vano(m, n * (r * .80), ARRIBA.cross(n), -.045, z0 + .05, .09, (z1 - z0) * .52, .020)


@N.en_la_torre
def cucurucho(m, r, h):
    """El sombrero de palma, con su olla en la punta."""
    z, R = N.alturas(h)[3] + .02, r * 1.28
    Y.techo_palma(m, R, R, R, z, h - .05, 0, tono=Y.DORADA, panza=.14, corona=.14, vetas=.17, oscuras=.28, pisos=2 if malla.BAJO else 3, flecos=.35, collar=False, esp=.055, sem=80.0 + h)
    Y.olla_punta(m, (0, 0, h - .05), .040)


@N.en_el_cuerpo
def zocalo(m):
    E.cuerpos(m, 0, (V0 + V1) / 2, [(AN + .045, (V1 - V0) / 2 + .045, -.02, .10, .045, "lajas", "sillar")], .010, tapa=False, metidas=0)


@N.en_el_cuerpo
def nave(m):
    """La planta baja: lajas en talud y una cornisa clara."""
    y, b = (V0 + V1) / 2, (V1 - V0) / 2
    E.cuerpos(m, 0, y, [(AN + .020, b + .020, .14, ZN - .10, .055, "lajas", "sillar")], .035, metidas=0)
    for x in (.24, .44):
        E.vano(m, (0, V0 - .008, 0), (1, 0, 0), x - .055, .40, .11, .20, .030)


@N.en_el_cuerpo
def techo_nave(m):
    """El faldón corto, pintado con el friso del reino, y la terraza."""
    y, b = (V0 + V1) / 2, (V1 - V0) / 2
    F.faja(m, F._rect(0, y, AN + .015, b + .015), F._rect(0, y, AN - .055, b - .085), ZN - .045, ZN + .20, "friso", 1.12)
    F.losa(m, F._rect(0, y, AN - .030, b - .060), ZN + .20, .045, "sillar", CLARA, por(CALIZA, 1.02))


@N.en_el_cuerpo
def piso_alto(m):
    """El piso alto, de estuco, con una guarda de grecas abajo."""
    a, b, y = AN2 - .03, (W1 - W0) / 2, (W0 + W1) / 2
    F.faja(m, F._rect(0, y, a + .010, b + .010), F._rect(0, y, a, b), ZN + .24, 1.14, "lajas", PARDA)
    F.faja(m, F._rect(0, y, a, b), F._rect(0, y, a, b), 1.14, ZW + .06, "estuco", por(CREMA, 1.06))


@N.en_el_cuerpo
def ventana_larga(m):
    """Las tres puertas del piso alto, con sus cortinas del reino."""
    for x in (-.30, -.07, .16):
        E.vano(m, (0, W0 - .004, 0), (1, 0, 0), x - .065, 1.10, .13, .33, .030, "manta", 0 if malla.BAJO else 2)


@N.en_el_cuerpo
def techo_alto(m):
    """La palma, con la cumbrera a lo largo y la tela del reino encima."""
    E.palma(m, 0, (W0 + W1) / 2, AN2 + .10, (W1 - W0) / 2 + .125, ZW - .03, ZR, sem=81.0, flecos=.4, reino=True, cruces=4)


@N.en_el_cuerpo
def casita_este(m):
    """El cuerpo saliente del este, con su mascarón."""
    F.faja(m, F._rect(AN2 + .055, .17, .10, .135), F._rect(AN2 + .040, .17, .10, .125), ZN + .20, 1.42, "estuco", por(CREMA, 1.02))
    F.losa(m, F._rect(AN2 + .045, .17, .125, .155), 1.42, .045, "sillar", CLARA, por(CALIZA, 1.05))
    E.mascaron(m, (AN2 + .148, .17, 1.12), (1, 0, 0), .105, .25)


@N.en_el_cuerpo
def casilla(m):
    """El templete de la cumbrera, con su friso."""
    y, b = (C0 + C1) / 2, (C1 - C0) / 2
    F.faja(m, F._rect(CU, y, CA + .012, b + .012), F._rect(CU, y, CA, b), ZR - .22, ZC - .06, "estuco", por(CREMA, 1.08))
    for x in (-.10, .10):
        E.vano(m, (CU, C0 - .004, 0), (1, 0, 0), x - .045, ZR + .02, .09, .17, .024)
    E.friso_y_cresta(m, CU, y, CA, b, ZC - .06, .19, .06, .56)


@N.en_el_cuerpo
def cuernos(m):
    """En lugar de los cuernos: dos serpientes emplumadas que se abren desde el templete."""
    y = (C0 + C1) / 2 - .02
    for s in (-1, 1):
        o, alto = V((CU + s * (CA + .02), y, ZC - .10)), 1.0 if s < 0 else .94
        pts = [(-.03, 0), (.09, .03), (.19, .11), (.23, .23), (.20, .35), (.15, .46), (.16, .57), (.23, .65)]
        E.serpiente(m, [o + V((s * a, -.02 * i / 7, b * alto * 1.12)) for i, (a, b) in enumerate(pts)], (.066, .064, .061, .058, .054, .050, .047, .045), (s * .9, -.45, .1))


@N.en_el_cuerpo
def porche(m):
    """La palapa del portón, sobre cuatro horcones."""
    y0, y1 = P0 - .06, V0 + .06
    for s in (-1, 1):
        for y in (P0, V0 - .05):
            E.horcon(m, (PU + s * PA, y, 0), ZP + .02, .040)
        m.viga((PU + s * PA, y0, ZP), (PU + s * PA, y1, ZP), .050, .050, tono=por(PALO, .8))
        o, d = (V((PU - PA, V0, 0)), (0, -1, 0)) if s < 0 else (V((PU + PA, P0, 0)), (0, 1, 0))
        E.pano(m, o, d, V0 - P0, -.02, ZP - .02, "embarro", (1.08, 1.0, .88))
    m.viga((PU - PA - .06, P0, ZP - .02), (PU + PA + .06, P0, ZP - .02), .054, .060, tono=por(PALO, .95), bisel=.15)
    E.palma(m, PU, (y0 + y1) / 2 - .02, .33, PA + .115, ZP + .01, ZPR + .06, 90, sem=82.0, flecos=.5, cruces=3, tono=Y.MIEL)


_porton = N.porton


def porton(m):
    _porton(m, tono=(1.05, .80, .58))


@E.pieza
def taller_al_frente(m):
    """Ollas, un canasto y el tocón donde se tallan las puntas."""
    Y.olla(m, -.93, -.70, .080)
    Y.olla(m, -1.09, -.62, .066)
    Y.canasto(m, -.87, -.90, .076, .085)
    c = V((.02, -1.24, 0))
    m.tubo(c, c + ARRIBA * .12, .066, .058, 9, tono=por(PALO, .95))
    m.torno(c + ARRIBA * .12, [(.030, 0), (.044, .03), (.040, .10), (.024, .12), (.001, .122)], 7, "obsidiana", (1.2, 1.2, 1.3))
    for i in range(3):
        F.punta_pedernal(m, c + V((.13 + .04 * i, -.03, .012)), (.2, 1, .05), (1, .1, 0), .11, .030)


E.cambiar(N, polleras, anillo, cucurucho, zocalo, nave, techo_nave, piso_alto, ventana_larga, techo_alto, casita_este, casilla, cuernos, porche, porton, taller_al_frente)

if __name__ == "__main__":
    obra = E.variante("guerra", ("olla", "canasto", "punta_pedernal", "collar", "mascaron"), SIN_REVES=("jaula", "anillo", "zocalo", "techo_nave", "pie_de_torre"))
    taller.sacar("maya_guerra", lambda: N.armar(ESTILO), (1024, 1024), 4, salida=etnia.carpeta(D), obras=taller.con_obra({"guerra": obra}, sys.modules[__name__], N, E, F, Y, N.O, N.ob))
    taller.anotar(f"edificios/edificio8_etnia{D.RAZA}.tscn", N.LUGARES)
