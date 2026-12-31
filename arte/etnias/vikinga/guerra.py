"""La fábrica de guerra vikinga de 3x3: los cuatro hornos, el cuerpo, la casilla con sus cuernos, el porche y lo de afuera en los mismos lugares que la neutra
(arte/edificios/guerra.py). Lo que cambia es lo que se ve de lejos:
  los hornos   arriba del hogar de hierro, torrecitas de tablas embreadas con dos faldas de tejuela y un techo en punta del reino, como las iglesias de madera; la faja del
               reino sigue debajo del techo
  el cuerpo    troncos abajo y tablas embreadas con vigas cruzadas arriba; techo de tejuela muy empinado, y el alero del frente de turba
  el porche    postes y tablas talladas que se cruzan, y un escudo a cada lado
Se arma con las funciones del neutro: acá se cambian las que son otras, con el mismo nombre. Medidas en casilleros, frente al sur (-Y), Z arriba.
Semilla 4240. GPL-3.0-or-later. Parte de 7k-moderno.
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
from malla import ARRIBA, Malla, V, pieza, por  # noqa: E402

N = J.neutro("guerra")
cerca = J.cerca
AN, V0, V1, ZN, AN2, W0, W1, ZW, ZR = N.AN, N.V0, N.V1, N.ZN, N.AN2, N.W0, N.W1, N.ZW, N.ZR
PU, PA, P0, ZP, ZPR = N.PU, N.PA, N.P0, N.ZP, N.ZPR
CLARA = (1.52, 1.44, 1.32)                    # la tejuela nueva, casi blanca: los hornos y el porche


# ---------- los hornos ----------
@N.en_la_torre
def polleras(m, r, h, tono=CLARA, **k):
    """Dos faldas de tejuela y, entre ellas, el cuerpo cuadrado de tablas."""
    z0, z1, z2, _ = N.alturas(h)
    J.piramide(m, r * 1.24, r * .84, z0 - .030, z1 + .050, tono, 1.3 + r)
    J.caja(m, r * .84, z1 + .01, z2 - .02, ancho=.070)
    J.piramide(m, r * 1.12, r * .62, z2 - .100, z2 + .055, tono, 2.9 + r)
    m.torno(V((0, 0, z0 - .03)), [(r * 1.02, 0), (r * 1.06, .02), (r * .90, .05)], 12, "hierro", .8)


@N.en_la_torre
def anillo(m, r, h, tono=.80, **k):
    """El cuello del reino: tablas pintadas entre cuatro postes, con su ventana del lado de la cámara."""
    _, _, z0, z1 = N.alturas(h)
    s = r * .62
    for k, (o, d, L) in enumerate(O.lados(2 * s, 2 * s)):
        n, q = d.cross(ARRIBA), cerca(4, 2)
        for i in range(q):
            p = o + d * (L * (i + .5) / q) + n * -.006
            m.tabla(p + ARRIBA * (z0 + .02), p + ARRIBA * (z1 + .02), L / q * 1.01, .016, n, tono * m.r.uniform(.92, 1.08), x=1.0)
        if k == 0:
            a, b = V((0, -s - .004, z0 + (z1 - z0) * .32)), V((0, -s - .004, z0 + (z1 - z0) * .78))
            for x, reg in ((0, "hueco"),):
                w = s * .42
                m.cara([a - d * w, a + d * w, b + d * w, b - d * w], [malla.uvr(reg, .1, .05)] * 4, n)
                for e in (-1, 1):
                    m.viga(a + d * w * e - ARRIBA * .02, b + d * w * e + ARRIBA * .02, .022, .026, arriba=n, tono=por(J.VIGA, .95), bisel=0, caps=False)
                    c = a if e < 0 else b
                    m.viga(c - d * w * 1.3, c + d * w * 1.3, .024, .026, arriba=n, tono=por(J.VIGA, .95), bisel=0)
    J.postes(m, [(x * s, y * s) for x in (-1, 1) for y in (-1, 1)], z0, z1 + .02, .022)


@N.en_la_torre
def cucurucho(m, r, h, tono=J.REINO, **k):
    """El techo en punta, de cuatro caídas, con la tejuela pintada del reino y su remate tallado."""
    z = N.alturas(h)[3]
    m.cara([V((x * r * .9, y * r * .9, z - .002)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [malla.uvr("hueco", .1, .05)] * 4, -ARRIBA)
    J.piramide(m, r * 1.02, .0, z - .030, h, tono, 4.1 + r, hund=.022)
    m.torno(V((0, 0, h - .045)), [(.034, 0), (.026, .025), (.016, .05), (.026, .075), (.020, .10), (.0008, .17)], 7, "viga", por(J.VIGA, 1.05))


# ---------- el cuerpo ----------
def pared(m, o, d, L, z0, z1, reg="tabla", tono=J.BREA, ancho=.082, fondo=True):
    J.duelas(m, o, d, L, z0, z1, (), tono, ancho=.075)


@pieza
def hastial(m, o, d, L, z0, pend, tono, reg="tabla"):
    J.duelas(m, o, d, L, z0 - .01, z0 + pend * L / 2, (), por(J.BREA, 1.08), lambda x: z0 + pend * min(x, L - x), soleras=False)


@N.en_el_cuerpo
def nave(m, **k):
    """La planta baja, de troncos, y tres escudos en el frente."""
    for k, (o, d, L) in enumerate(O.lados(2 * AN, V1 - V0, 0, (V0 + V1) / 2)):
        J.troncos(m, o, d, L, .06, ZN - .035 if k == 0 else 1.0, tono=por(J.TRONCO, .84))
    for x in (.24, .47):
        Q.rodela(m, (x, V0 - .045, .50), (0, -1, .12), .105)


@N.en_el_cuerpo
def techo_nave(m, **k):
    """El faldón del frente, de turba; los dos chicos de los costados, de tejuela."""
    a, z1 = AN + .075, 1.075
    J.turba(m, (-a, V0 - .11, ZN - .045), (a, V0 - .11, ZN - .045), (-a, W0 + .02, z1), (a, W0 + .02, z1), esp=.070, sem=3.1, panza=.015)
    m.viga((-a, V0 - .085, ZN - .062), (a, V0 - .085, ZN - .062), .036, .044, tono=por(J.VIGA, .85), caps=True)
    for s in (-1, 1):
        b = [(s * a, W0 + .02, 1.00), (s * a, V1 + .04, 1.00), (s * (AN2 - .01), W0 + .02, z1 + .035), (s * (AN2 - .01), V1 + .04, z1 + .035)]
        b = b if s > 0 else [b[1], b[0], b[3], b[2]]
        m.tejado(*b, J.TEJUELA, None, u=1.1 + s, grueso=.018, faltan=.0)


@N.en_el_cuerpo
def piso_alto(m, **k):
    """El piso alto: tablas embreadas, con sus vigas cruzadas a los lados de la ventana."""
    for k, (o, d, l) in enumerate(O.lados(2 * AN2, W1 - W0, 0, (W0 + W1) / 2)):
        J.duelas(m, o, d, l, 1.02, ZW, (), J.BREA)
        if k == 0:
            J.aspa(m, o + d * .015, d, .10, 1.10, ZW - .05)
            J.aspa(m, o + d * .76, d, .23, 1.10, ZW - .05)
        if k in (1, 3):
            J.aspa(m, o + d * .02, d, l - .04, 1.06, ZW - .05)
    J.postes(m, [(x * AN2, y) for x in (-1, 1) for y in (W0, W1)], 1.0, ZW + .01, .038)


@N.en_el_cuerpo
def techo_alto(m, **k):
    with J.puesto(m, 0, (W0 + W1) / 2):
        J.dos_aguas(m, 2 * AN2, W1 - W0, ZW, ZR + .03, alero=.085, hastial=.10, tonos=(J.TEJUELA, por(J.TEJUELA, .96)), punta=None, u=1.3)      # sin dragones: caían adentro de los hornos


def techo_dos_aguas(m, u0, u1, v0, v1, za, zc, reg, tono, vuelo=.075, hund=.030, remate=.8, sem=1.0):
    """El de la casilla, de la que salen los cuernos."""
    with J.puesto(m, (u0 + u1) / 2, (v0 + v1) / 2):
        J.dos_aguas(m, u1 - u0, v1 - v0, za, zc, alero=vuelo, hastial=vuelo, tonos=(J.TEJUELA, por(J.TEJUELA, .96)), punta=None, hastiales=(False, False), hund=(.015, .008), u=2.2)


@N.en_el_cuerpo
def porche(m, **k):
    """El porche: postes tallados, un hastial de tablas y las dos tablas que se cruzan arriba, con sus cabezas. La tejuela, nueva y clara: dice dónde está la puerta."""
    y0, y1 = P0, V0 + .10
    for s in (-1, 1):
        x = PU + s * PA
        m.viga((x, P0 - .012, -.02), (x, P0 - .012, ZP - .02), .070, .080, reg="talla", bisel=0, arriba=(0, -1, 0), tono=por(J.VIGA, 1.0))
        o, d = (V((x, V0, 0)), V((0, -1, 0))) if s < 0 else (V((x, P0, 0)), V((0, 1, 0)))
        J.troncos(m, o, d, V0 - P0, .02, ZP - .02, tono=por(J.TRONCO, .88), sobra=0)
        m.viga((x, P0 - .07, ZP - .010), (x, V0, ZP - .010), .050, .056, tono=por(J.VIGA, .9))
        Q.rodela(m, (x + s * .012, P0 - .068, .44), (s * .10, -1, .10), .100)
    m.viga((PU - PA - .06, P0 - .040, ZP - .005), (PU + PA + .06, P0 - .040, ZP - .005), .050, .076, reg="talla", bisel=0, tono=por(J.VIGA, 1.02))
    with J.puesto(m, PU, (y0 + y1) / 2, 0, 90):
        J.dos_aguas(m, y1 - y0, 2 * PA, ZP, ZPR + .10, alero=.075, hastial=.085, tonos=(CLARA, CLARA), punta="tijera", hastiales=(True, False), puntas=(True, False), hund=(.020, .010), u=5.2)


for f in (polleras, anillo, cucurucho, pared, hastial, nave, techo_nave, piso_alto, techo_alto, techo_dos_aguas, porche):
    setattr(N, f.__name__, f)
N.Malla = lambda semilla=1: Malla(4240 if semilla == 1240 else semilla)
LUGARES = N.LUGARES
ENTERAS = (*getattr(N, "ENTERAS", ()), "rodela", "cabeza")


def armar():
    return N.armar({"pie": {"tono": por(J.GRANITO, .95)}, "zocalo": {"tono": por(J.GRANITO, .95)}, "casilla": {"tono": J.BREA}, "casita": {"tono": J.BREA, "techo": J.TEJUELA}, "porton": {"tono": (.66, .50, .38)}})


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/guerra_obra.py", juntas=ENTERAS, MENUDO=(4e-3, (.42, .32)), DURA=3.1, SIN_REVES=("polleras", "cucurucho", "jaula", "techo_nave", "techo_alto"))
    obra.GUIONES[1] += [obra.saca(1.50, obra.NORTE, (.62, .62), (.04, .60), lejos=.05)]      # la jaula del horno del fondo quedaba parada
    taller.sacar("vikinga_guerra", armar, (1024, 1024), 4, salida=etnia.carpeta(D),
                 obras=taller.con_obra({"guerra": obra}, sys.modules[__name__], N, J, J.F, Q, O, N.ob))
    taller.anotar("edificios/edificio8_etnia4.tscn", LUGARES)
