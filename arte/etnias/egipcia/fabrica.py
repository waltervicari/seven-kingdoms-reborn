"""La fábrica egipcia, de 3x3: el taller de los metales de un templo. El patio, la rueda de afilar, la fragua y el horno son los de todos (arte/edificios/fabrica.py).

Mismos lugares y misma silueta que la neutra. Lo que cambia:
  la torre       de adobe en talud, con su piso alto encalado, la guarda de lotos y la gola pintada
  el techo       grande: un toldo del reino con franjas de lino, sobre cuatro columnas de papiro
  los muros      de ladrillo crudo en talud, con almenas redondas encaladas
  las chimeneas  de adobe, encaladas arriba, que terminan en gola
  las alas       casas de azotea plana: en la del oeste, dátiles al sol; en la de la fragua, el tomavientos
  la puerta      un pilono de arenisca, con el disco del sol en el dintel; a los lados, toldos de esteras
  al pie         vasijas y canastos en lugar de barriles
Semillas 8810 en adelante. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import compartido as C  # noqa: E402
import fuerte as F  # noqa: E402
import malla  # noqa: E402
import obra as O  # noqa: E402
import objetos as ob  # noqa: E402
import partes as K  # noqa: E402
import sede as Q  # noqa: E402
import taller  # noqa: E402
from compartido import ARENA, CRUDO, cerca  # noqa: E402
from malla import ARRIBA, Malla, V, por, uvr  # noqa: E402

N = C.neutro("fabrica")
N.PIEDRA, N.CORNISA, N.PIEDRA_TORRE = (.98, .72, .42), (1.30, 1.04, .70), ARENA
U0, U1, V0, V1, GR, MURO_Z = N.U0, N.U1, N.V0, N.V1, N.GR, N.MURO_Z
TU0, TU1, TV0, TV1 = N.TU0, N.TU1, N.TV0, N.TV1
CHO, CHE, SUR = N.CHO, N.CHE, N.SUR
AHUMADO = por(CRUDO, .78)
CX, CY = (TU0 + TU1) / 2, (TV0 + TV1) / 2
Z_OESTE, Z_BASE, Z_ALTO = 1.10, 1.30, 1.96


# ---------- los muros ----------
@N.en_el_taller
def muro_frente(m):
    L = CHE[0] - .20 - SUR.x
    huecos = [("p", -.13 - SUR.x, 0, .26, .46, dict(abierta=.7))] + [("v", x - .055 - SUR.x, .50, .11, .15) for x in (-.590, .600)]
    C.pared(m, SUR, (SUR.x + L, V0), 0, MURO_Z, CRUDO, huecos)
    m.muro((SUR.x + L, V0 + GR, 0), (-1, 0, 0), L, MURO_Z, "adobe", paso=.4, tono=AHUMADO)


@N.en_el_taller
def muros_del_patio(m):
    """El costado del horno y el del este."""
    s, e = CHO[1] + .20, CHE[1] + .20
    C.pared(m, (U0, -.10), (U0, s), 0, MURO_Z, por(CRUDO, .92))
    C.pared(m, (U1, e), (U1, .20), 0, MURO_Z, CRUDO)
    m.muro((U0 + GR, s, 0), (0, 1, 0), -.10 - s, MURO_Z, "adobe", paso=.4, tono=AHUMADO)
    m.muro((U1 - GR, .20, 0), (0, -1, 0), .20 - e, MURO_Z, "adobe", paso=.4, tono=AHUMADO)


@N.en_el_taller
def almenas(m):
    """El lomo encalado de los muros del patio, con sus almenas redondas."""
    s, e = CHO[1] + .20, CHE[1] + .20
    for a, b, n in (((SUR.x, V0), (CHE[0] - .20, V0), 9), ((U0, -.17), (U0, s), 3), ((U1, e), (U1, .15), 4)):
        a, b = V((*a, 0)), V((*b, 0))
        d, L = (b - a).normalized(), (b - a).length
        c = a + d * (L / 2) - d.cross(ARRIBA) * (GR / 2 + .012)
        m.bloque(c + ARRIBA * (MURO_Z + .020), (L, GR + .010, .050), "yeso", .012, math.atan2(d.y, d.x), tono=K.CAL, sin=("z-",))
        F.fila(m, a - d.cross(ARRIBA) * .036, d, L, n, MURO_Z + .044, w=.120, h=.115, g=.055, rotas={6: .45} if n == 9 else ())


@N.en_el_taller
def puerta(m):
    """El pilono: dos macizos de arenisca, y entre ellos el dintel con el sol."""
    for s in (-1, 1):
        C.macizo(m, s * .245, V0 - .045, .190, .185, .640, .024)
    C.dintel(m, 0, V0 - .035, .33, .470, .10, .032)


@N.en_el_taller
def alero(m, x):
    """Un toldo de esteras contra el muro."""
    K.sombra(m, x - .165, x + .165, V0 - .270, V0 - .010, 0, .455, None, .085)


# ---------- la torre ----------
@N.en_el_taller
def torre(m):
    """Dos cuerpos en talud. El de abajo es de ladrillo crudo: contra él se recorta la rueda."""
    C.cuerpo(m, TU1 - TU0 + .10, TV1 - TV0 + .08, 0, Z_BASE, por(CRUDO, .90), norte=[("v", .40, .55, .10, .18)], cx=CX, cy=CY, zocalo=0, banda=None, reg="adobe", talud=.022, corona=None)
    w, d = TU1 - TU0 + .02, TV1 - TV0 + .02
    for o, dr, L in O.lados(w - .015, d - .015, CX, CY):
        C.faja(m, o, o + dr * L, Z_BASE - .085, Z_BASE)
    m.bloque((CX, CY, Z_BASE + .018), (w + .045, d + .045, .036), "yeso", .008, tono=K.BLANCO)
    reja = lambda x, a=.20: ("r", x, .20, a, .25)
    C.cuerpo(m, w, d, Z_BASE + .03, Z_ALTO, K.CAL, [reja(.13), reja(w - .33)], [reja(d / 2 - .10)], [reja(w / 2 - .10)], [reja(d / 2 - .10)], cx=CX, cy=CY, zocalo=0, banda="friso", talud=.018, corona="gola")
    m.mancha((TU0 + .25, TV0, .95), "hollin", .30, 0, .6)
    m.mancha((TU1 - .10, TV0, 1.05), "hollin", .28, 0, .7)


@N.en_el_taller
def techo_grande(m):
    """Lo que se reconoce de lejos: el toldo del reino, entero y volcado a la cámara, sobre cuatro columnas de papiro."""
    x0, x1, y0, y1 = TU0 - .19, TU1 + .18, TV0 - .13, TV1 + .13
    z0, z1, piso = 2.300, 2.560, Z_ALTO + .038
    f = C.toldo(m, (x0, y0, z0), (x1, y0, z0), (x0, y1, z1), (x1, y1, z1), ((0, .20, "manto"), (.20, .30, "lona"), (.30, .70, "manto"), (.70, .80, "lona"), (.80, 1, "manto")), flecha=.040)
    for y in (TV0 + .085, TV1 - .085):
        q = (y1 - y) / (y1 - y0)
        h = f(.5, q).z - .012
        a, b = f(.02, q), f(.98, q)
        m.tubo(V((x0 + .02, y, h - .018)), V((x1 - .02, y, h - .018)), .017, .017, 8, reg="yeso", tono=K.BLANCO)
        for x in (TU0 + .085, TU1 - .085):
            K.columna(m, (x, y, piso), h - .034 - piso, .030)
    for s, q in ((0, 1), (1, 1), (0, 0), (1, 0)):                      # las sogas que lo tiran a las esquinas de la azotea
        p = f(s, q)
        m.tubo(p, V((CX + (s - .5) * .74, CY + (.5 - q) * .68, Z_ALTO + .13)), .006, n=4, reg="cuerda", tono=1.1, caps=(False, False))


# ---------- las alas ----------
@N.en_el_taller
def ala_oeste(m):
    """El depósito del carbón y la arcilla, con su azotea de barro."""
    x0, x1, y0, y1 = U0 - .015, TU0 + .10, -.17, V1 + .015
    cx, cy, w, d = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
    A, B = C.cuerpo(m, w, d, 0, Z_OESTE, K.CREMA, [("p", .30, 0, .19, .46, dict(umbral=False, abierta=.9))], (), [("v", .40, .60, .11, .17)], [("v", .30, .70, .11, .17)], cx=cx, cy=cy, zocalo=.13, banda="ocre", talud=.014, lados="sno", corona="barro")
    with C.puesto(m, cx, cy, 0):
        K.tapete(m, -.06, -.13, Z_OESTE + .034, .34, .24, .1, "datiles")
        K.vasija(m, (.16, .20, Z_OESTE + .034), .14)
        K.vasija(m, (.05, .32, Z_OESTE + .034), .12, "yeso", K.TERRACOTA)


@N.en_el_taller
def ala_este(m):
    """La fragua, con su gola y, arriba, el tomavientos que le baja el aire."""
    x0, x1, y0, y1, z = TU1 - .06, U1 + .01, .145, V1 + .015, 1.27
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    C.cuerpo(m, x1 - x0, y1 - y0, 0, z, K.CREMA, (), [("v", .30, .70, .11, .17)], [("v", .40, .70, .11, .17)], cx=cx, cy=cy, zocalo=0, banda="ocre", talud=.006, lados="sen", corona="gola")
    K.tomavientos(m, cx + .06, cy + .10, z + .038, .34, .40, .36)
    m.mancha((TU1 + .44, .15, 1.0), "hollin", .34, 0, .95)


# ---------- lo de afuera ----------
@N.en_el_taller
def chimeneas(m):
    C.chimenea(m, CHO, 2.72, .200, .145)
    C.chimenea(m, CHE, 2.28, .205, .155)


@N.en_el_taller
def mastiles(m):
    """Los dos palos pintados del dibujo: acá, astas de cedro del color del reino, con la punta dorada."""
    for x, y, a, b in ((U0 + GR + .045, V1 - .16, 1.05, 2.15), (TU1 + .235, V1 - .07, 1.27, 2.72)):
        m.tubo((x, y, a), (x + .010, y, b), .024, .017, 8, tono=.98, segs=2, combado=.004, x=1.0)
        m.torno((x + .010, y, b - .006), [(.017, 0), (.027, .010), (.031, .035), (.019, .058), (.002, .115)], 8, "bronce", C.ORO)


@N.en_el_taller
def vasijas(m):
    """El agua de templar, los canastos y las vasijas que salen del horno."""
    K.vasija(m, (.225, -1.245, 0), .21)
    K.vasija(m, (-.62, -1.25, 0), .19, "yeso", K.TERRACOTA)
    K.vasija(m, (-.49, -1.29, 0), .16, acostada=.5)
    K.vasija(m, (-1.165, -.095, 0), .17)
    K.vasija(m, (-1.160, -.215, 0), .13, "yeso", K.TERRACOTA)
    K.canasto(m, (.62, -1.02, 0), .062)


ENTERAS = (*N.ENTERAS, "vasija", "columna", "chimenea", "macizo", "dintel", "tapete")
LUGARES = {}


def armar():
    m = Malla(8810)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    muro_frente(m)
    muros_del_patio(m)
    almenas(m); van("muros y almenas")
    puerta(m); van("pilono")
    chimeneas(m); van("chimeneas")
    torre(m); van("torre")
    techo_grande(m); van("techo grande")
    ala_oeste(m)
    ala_este(m); van("alas")
    N.piso_del_patio(m)
    N.apoyos_de_la_rueda(m)
    N.artesa(m)
    brasas = N.fragua(m)
    N.fuelle(m)
    N.pluma(m)
    N.moldes(m); van("patio")
    boca = N.horno(m); van("horno")
    for x in (-.545, .545):
        alero(m, x)
    van("aleros")
    mastiles(m)
    N.carbon(m)
    N.yunque(m)
    N.lingotes(m)
    vasijas(m)
    N.umbral(m)
    N.lenera(m)
    N.al_pie(m); van("lo de afuera")
    Q.ensuciar(m, 0, 0, .10, .55, 9)
    g = N.rueda()
    cuenta.append(f"rueda {g.tris}")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 4, .012)
    N.bultos.revisar(m)
    LUGARES.update({"Humo1": N.BASE @ V((*CHO, 2.72)), "Humo2": N.BASE @ V((*CHE, 2.28)), "Fragua": brasas, "Horno": boca, "FuegoFragua": brasas, "FuegoHorno": boca})
    return {"fabrica": m, "gira_z_rueda": g}


if __name__ == "__main__":
    from armado.variante import Variante
    # el toldo, de una pieza: suelto, un abanico rojo le tapaba las franjas de lino hasta el final de la obra
    obra = Variante(etnia.RAIZ / "arte/edificios/fabrica_obra.py", juntas=(*ENTERAS, "toldo"), partes={"vasijas": (.880, .930), "almenas": (.290, .400)},
                    es={"chimeneas": "chimenea_oeste", "chimenea": "chimenea_oeste", "muros_del_patio": "muro_oeste"},
                    SIN_REVES=("piso_del_patio", "al_pie", "horno", "carbon", "techo_este", "chimenea_oeste", "torre", "ala_este"),
                    SIN_REVES_LEJOS=("ala_oeste", "muro_frente"), MENUDO=(3.5e-3, (.36, .26)))
    taller.sacar("egipcia_fabrica", armar, (1024, 1024), 4, lugares={"gira_z_rueda": tuple(N.BASE @ N.RUEDA)}, salida=etnia.carpeta(D),
                 obras=taller.con_obra({"fabrica": obra}, sys.modules[__name__], C, F, K, Q, O, N, N.ob))
    taller.anotar("edificios/edificio2_etnia8.tscn", LUGARES)
