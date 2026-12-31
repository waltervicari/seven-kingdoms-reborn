"""La fábrica de guerra normanda de 3x3: los cuatro hornos, el cuerpo, la casilla con sus cuernos, el porche y lo de afuera en los mismos lugares que la neutra
(arte/edificios/guerra.py). Lo que cambia es lo que se ve de lejos:
  los hornos   arriba del hogar de hierro, torrecitas redondas de sillar claro con sus molduras y un cucurucho de tablilla del reino, como los de la sede
  el cuerpo    piedra blanqueada abajo; arriba, barro encalado entre maderas y un techo grueso de paja, muy empinado
  la casilla   también encalada, con techito de tablilla: de ahí salen los cuernos
  el porche    pies de sillar, hastial de cal y madera y techo de tablilla, con un escudo de cometa a cada lado
Se arma con las funciones del neutro: acá se cambian las que son otras, con el mismo nombre. Usa sólo el atlas de base. Medidas en casilleros, frente al
sur (-Y), Z arriba. Semilla 1241. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).parent), str(pathlib.Path(__file__).parents[1] / "edificios")]
import casas as C  # noqa: E402
import guerra as N  # noqa: E402
import malla  # noqa: E402
import normanda_comunes as J  # noqa: E402
import obra as O  # noqa: E402
import taller  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por  # noqa: E402

cerca = J.cerca
AN, V0, V1, ZN, AN2, W0, W1, ZW, ZR = N.AN, N.V0, N.V1, N.ZN, N.AN2, N.W0, N.W1, N.ZW, N.ZR
PU, PA, P0, ZP, ZPR = N.PU, N.PA, N.P0, N.ZP, N.ZPR
CLARA = (1.38, 1.31, 1.19)


# ---------- los hornos ----------
def moldura(m, r, z, sale=.034, alto=.044, tono=CLARA):
    k = max(8, round(2 * math.pi * r / (.30 if malla.BAJO else .19)))
    for i in range(k):
        g = 2 * math.pi * (i + .5) / k
        m.bloque(N.rueda(g, r + sale / 2 - .012, z), (sale + .024, 2 * math.pi * (r + sale) / k * (1.02 if malla.BAJO else .985), alto * m.r.uniform(.92, 1.08)), "sillar", .008, g, jit=.002, tono=por(tono, m.r.uniform(.90, 1.06)), sin=("x-", "y-", "y+"))


@N.en_la_torre
def polleras(m, r, h, **k):
    """El cuerpo redondo de sillar, en dos tramos, cada uno apenas más angosto, con tres molduras y dos troneras."""
    z0, z1, z2, _ = N.alturas(h)
    a, b, zm = r * .98, r * .90, z0 + (z2 - z0) * .55
    m.torno(V((0, 0, z0 - .01)), [(r * .80, -.03), (r * 1.10, 0), (a, .05), (a - .004, zm - z0)], 16, "sillar", CLARA)
    m.torno(V((0, 0, zm)), [(b, 0), (b - .010, z2 - zm + .02)], 16, "sillar", por(CLARA, 1.02), fase=.3)
    moldura(m, r * 1.02, z0 + .02, .042, .055)
    moldura(m, a - .010, zm)
    moldura(m, b - .010, z2 + .01, .040, .046)
    for _ in range(cerca(6, 2)):
        g, z = m.r.uniform(0, 2 * math.pi), m.r.uniform(z0 + .08, z2 - .08)
        q = (a if z < zm else b) - .016
        m.bloque(N.rueda(g, q, z), (.044, m.r.uniform(.07, .11), m.r.uniform(.045, .070)), "sillar", .010, g, jit=.004, tono=por(CLARA, m.r.uniform(.84, 1.04)), sin=("x-",))
    for g in (N.AL_SUR + .30, N.AL_SUR - 1.2):
        n, d = N.rueda(g), N.rueda(g + math.pi / 2)
        O.aspillera(m, n * (a + .002) - d * .5, d, .5, z0 + .12, .15, .026)


@N.en_la_torre
def cucurucho(m, r, h, **k):
    """El cucurucho del reino, de tablilla, con el ala levantada y un espigón de hierro."""
    z, R = N.alturas(h)[3], r * .98
    moldura(m, r * .66, z - .035, .040, .040)
    desde = len(m.P)
    N.escamas(m, [(.006, h), (R * .36, z + (h - z) * .58), (R * .74, z + (h - z) * .20), (R, z - .015)], (1.14, 1.10, 1.06), reg="tejado")
    for i in range(desde, len(m.P)):
        m.X[i] = 1.0
    m.cara([N.rueda(-2 * math.pi * i / 9, R * .97, z - .012) for i in range(9)], [malla.uvr("hueco", .1, .05)] * 9, -ARRIBA)
    m.torno(V((0, 0, h - .045)), [(.030, 0), (.022, .022), (.010, .05), (.024, .070), (.024, .084), (.008, .10), (.0008, .18)], 7, "hierro", (1.9, 1.95, 2.0))


# ---------- el cuerpo ----------
def pared(m, o, d, L, z0, z1, reg="tabla", tono=1, ancho=.082, fondo=True):
    """La casilla y la casita del costado: cal y madera."""
    C.pared(m, o, d, L, z0, z1, (), C.CAL, "aspas" if L > .3 else "lisa", n=2 if L > .3 else 1)


@pieza
def hastial(m, o, d, L, z0, pend, tono, reg="tabla"):
    C.hastial(m, o, d, L, z0, pend, C.CAL)


@N.en_el_cuerpo
def nave(m, **k):
    """La planta baja, de mampostería blanqueada, con sus esquinas de sillar y una faja de aspilleras."""
    with J.puesto(m, 0, (V0 + V1) / 2):
        C.muros_de_piedra(m, 2 * AN, V1 - V0, ZN - .02, J.MAMPO)
        O.sillares(m, V((AN, (V1 - V0) / 2, 0)), V((-1, 0, 0)), 2 * AN, ZN - .02, 1.02, .4, tono=J.SILLAR)
    for s in (-1, 1):
        J.esquina(m, s * AN, V0, 0, ZN - .06, s, -1)
        J.esquina(m, s * AN, V1, 0, ZN + .12, s, 1)
        o, d = (V((AN, V0, 0)), V((0, 1, 0))) if s > 0 else (V((-AN, V1, 0)), V((0, -1, 0)))
        C.pared(m, o, d, V1 - V0, ZN - .02, 1.02, (), C.CAL, "aspas")
    for x in (.26, .46):
        O.aspillera(m, V((0, V0, 0)), V((1, 0, 0)), x, .40, .17, .030)


@N.en_el_cuerpo
def techo_nave(m, **k):
    """El faldón del frente y los dos chicos de los costados, de tablilla gris."""
    a, z1 = AN + .075, 1.09
    m.tejado((-a, V0 - .10, ZN - .025), (a, V0 - .10, ZN - .025), (-a, W0 + .03, z1), (a, W0 + .03, z1), J.PLATA, lambda q: -.020 * math.sin(math.pi * min(1, max(0, (q.x + .7) / 1.4))), None, u=3.1, grueso=.022, faltan=.015, suelto=1.4)
    for x in (-a, a):
        m.viga((x, V0 - .105, ZN - .040), (x, W0 + .03, z1 - .012), .024, .052, tono=C.mad(m, 1.2), bisel=.12)
    m.viga((-a, V0 - .085, ZN - .056), (a, V0 - .085, ZN - .056), .034, .040, tono=C.mad(m), bisel=0)
    for s in (-1, 1):
        b = [(s * a, W0 + .02, 1.00), (s * a, V1 + .04, 1.00), (s * (AN2 - .01), W0 + .02, z1 + .035), (s * (AN2 - .01), V1 + .04, z1 + .035)]
        b = b if s > 0 else [b[1], b[0], b[3], b[2]]
        m.tejado(*b, J.PLATA, None, u=1.1 + s, grueso=.018, faltan=.0)


@N.en_el_cuerpo
def piso_alto(m, **k):
    """El piso alto: barro encalado entre maderas."""
    for k, (o, d, l) in enumerate(O.lados(2 * AN2, W1 - W0, 0, (W0 + W1) / 2)):
        C.pared(m, o, d, l, 1.02, ZW, (), C.CAL, "aspas", n=5 if k in (0, 2) else 2)
        if k in (1, 3):
            C.hastial(m, o, d, l, ZW, (ZR - ZW) / ((W1 - W0) / 2), C.CAL, estilo=1)


@N.en_el_cuerpo
def techo_alto(m, **k):
    """Paja gruesa, con la cumbrera de oeste a este."""
    with J.puesto(m, 0, (W0 + W1) / 2, 0, 90):
        C.techo_paja(m, W1 - W0, 2 * AN2, ZW - .03, (ZR - ZW) / ((W1 - W0) / 2), alero=.065, hastial=.075, hund=.030, tono=C.DORADA, sem=3.3, esp=.075, nuevo=.12)


def techo_dos_aguas(m, u0, u1, v0, v1, za, zc, reg, tono, vuelo=.075, hund=.030, remate=.8, sem=1.0):
    """El de la casilla, de la que salen los cuernos."""
    with J.puesto(m, (u0 + u1) / 2, (v0 + v1) / 2):
        J.dos_aguas(m, u1 - u0, v1 - v0, za, zc, alero=vuelo, hastial=vuelo, reino=(False, False), sem=2.2, hund=.012, cierres=(None, None), remates=False, cabios=False)


@N.en_el_cuerpo
def porche(m, **k):
    """El porche: pies y paredes de piedra, hastial encalado y techo de tablilla clara; un escudo a cada lado."""
    y0, y1 = P0, V0 + .10
    for s in (-1, 1):
        x = PU + s * PA
        o, d = (V((x, V0, 0)), V((0, -1, 0))) if s < 0 else (V((x, P0, 0)), V((0, 1, 0)))
        m.muro(o, d, V0 - P0, ZP - .02, "mampo", (), fondo=.05, tono=J.MAMPO)
        J.esquina(m, x, P0 - .010, 0, ZP - .06, s, -1, a=.10, b=.085)
        m.viga((x, P0 - .07, ZP - .005), (x, V0, ZP - .005), .054, .060, tono=C.mad(m))
        O.escudo_cometa(m, V((x + s * .02, P0 - .075, .42)), V((s * .10, -1, .10)), .33, "cometa" if s < 0 else "cometa2")
    m.viga((PU - PA - .05, P0 - .030, ZP), (PU + PA + .05, P0 - .030, ZP), .064, .066, tono=C.mad(m), segs=2, combado=.004)
    with J.puesto(m, PU, (y0 + y1) / 2, 0, 90):
        J.dos_aguas(m, y1 - y0, 2 * PA, ZP + .02, ZPR + .12, alero=.075, hastial=.095, reino=(False, False), tono=(1.98, 1.92, 1.84), sem=5.2, hund=.018, cierres=(1, None))


for f in (polleras, cucurucho, pared, hastial, nave, techo_nave, piso_alto, techo_alto, techo_dos_aguas, porche):
    setattr(N, f.__name__, f)


def _malla(semilla=1):
    m = Malla(1241 if semilla == 1240 else semilla)
    m.madera = C.PARDA
    return m


N.Malla = _malla
LUGARES = N.LUGARES
ENTERAS = (*getattr(N, "ENTERAS", ()), "escudo_cometa")


def armar():
    return N.armar({"pie": {"tono": (.98, .92, .82)}, "zocalo": {"tono": (.98, .92, .82)}, "casilla": {"chapas": 1.2}, "casita": {"techo": J.PLATA}, "porton": {"tono": (.86, .66, .50)}})


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(pathlib.Path(N.__file__).with_name("guerra_obra.py"), juntas=ENTERAS, MENUDO=(5e-3, (.44, .32)), SIN_REVES=("polleras", "cucurucho", "jaula", "techo_nave", "techo_alto", "anillo", "al_pie", "carbonera", "casita_este"))
    taller.sacar("normanda_guerra", armar, (1024, 1024), 4,
                 obras=taller.con_obra({"guerra": obra}, sys.modules[__name__], N, J, C, O, N.ob))
    taller.anotar("edificios/edificio8_etnia1.tscn", LUGARES)
