"""La fábrica griega, de 3x3: el taller de Hefesto. El patio, la rueda de afilar, la fragua y el horno son los de todos (arte/edificios/fabrica.py).

Mismos lugares y misma silueta que la neutra. Lo que cambia:
  la torre       abajo, piedra poligonal color miel; arriba, un templete: columnas dóricas, la fila de cuadros y el frontón del reino
  el techo       grande, a dos aguas, de teja pintada del color del reino
  los muros      encalados, con su zócalo de piedra y losas de mármol encima
  las chimeneas  pilares blancos de cantos de mármol, con la greca y una cornisa de palmetas
  las alas       paredes de cal y techos de teja parda
  la puerta      bajo un frontón chico; a los lados, dos aleros de teja sobre columnas
  al pie         tinajas y ánforas en lugar de barriles
Semillas 3310 en adelante. GPL-3.0-or-later. Parte de 7k-moderno.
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
import partes as G  # noqa: E402
import taller  # noqa: E402
from compartido import TEJA, cerca  # noqa: E402
from malla import ARRIBA, Malla, V, por, uvr  # noqa: E402

N = C.neutro("fabrica")
N.PIEDRA, N.CORNISA, N.PIEDRA_TORRE = (.78, .68, .54), (1.24, 1.18, 1.06), C.MARMOL
U0, U1, V0, V1, GR, MURO_Z, PRETIL = N.U0, N.U1, N.V0, N.V1, N.GR, N.MURO_Z, N.PRETIL
TU0, TU1, TV0, TV1 = N.TU0, N.TU1, N.TV0, N.TV1
CHO, CHE, SUR = N.CHO, N.CHE, N.SUR
AHUMADA = (.80, .73, .62)
Z_BASE, Z_ARQ, Z_TECHO, PEND = 1.36, 2.02, 2.150, .62


# ---------- los muros ----------
@N.en_el_taller
def muro_frente(m):
    L = CHE[0] - .20 - SUR.x
    huecos = [("p", N.P_X - N.P_W / 2 - SUR.x, 0, N.P_W, .44, dict(abierta=.7))] + [("v", x - N.V_W / 2 - SUR.x, N.V_Z + .02, N.V_W, .135) for x in N.VENTANAS]
    C.pared(m, SUR, (SUR.x + L, V0), 0, MURO_Z, G.BLANCA, huecos, .20)
    m.muro((SUR.x + L, V0 + GR, 0), (-1, 0, 0), L, MURO_Z, "cal", paso=.4, tono=AHUMADA)


@N.en_el_taller
def muro_oeste(m):
    f, s = -.16, CHO[1] + .20
    C.pared(m, (U0, V1), (U0, f), 0, PRETIL + .02, G.CREMA, zocalo=.20)
    C.pared(m, (U0, f), (U0, s), 0, MURO_Z, G.CREMA, zocalo=.20)
    m.muro((U0 + GR, s, 0), (0, 1, 0), f - s, MURO_Z, "cal", paso=.4, tono=AHUMADA)


@N.en_el_taller
def muros_de_atras(m):
    """El este y el norte, que se ven al girar la cámara."""
    s, h = CHE[1] + .20, .15
    C.pared(m, (U1, s), (U1, h), 0, MURO_Z, G.OCRE, zocalo=.20)
    C.pared(m, (U1, h), (U1, V1), 0, 1.66, G.OCRE, [("v", .30, .80, .15, .15)], .20, corte=lambda x: _este(h + x))
    m.muro((U1 - GR, h, 0), (0, -1, 0), h - s, MURO_Z, "cal", paso=.4, tono=AHUMADA)
    C.pared(m, (U1, V1), (TU1, V1), 0, _este(V1), G.CREMA, [("v", .30, .85, .15, .15)], .20)
    C.pared(m, (TU0, V1), (U0, V1), 0, 1.52, G.CREMA, [("v", .24, .70, .15, .15)], .20, corte=lambda x: _oeste(TU0 - x))


@N.en_el_taller
def cornisa(m):
    """Las losas de mármol que tapan los muros del patio."""
    s, e = CHO[1] + .20, CHE[1] + .20
    for a, b in (((SUR.x, V0 + GR / 2), (CHE[0] - .20, V0 + GR / 2)), ((U0 + GR / 2, -.18), (U0 + GR / 2, s)), ((U1 - GR / 2, e), (U1 - GR / 2, .13))):
        a, b = V((*a, MURO_Z)), V((*b, MURO_Z))
        L, d = (b - a).length, (b - a).normalized()
        k = max(1, round(L / cerca(.27, .5)))
        for i in range(k):
            m.bloque(a + d * (L * (i + .5) / k) + ARRIBA * .032, (L / k - .005, GR + .065, m.r.uniform(.058, .068)), "piedra", .009, math.atan2(d.y, d.x), tono=por(C.CLARA, m.r.uniform(.86, 1.04)), jit=.003, sin=("z-",))


AO = (U0 - .075, TU0 + .01, -.235, V1 + .09, 1.055, 1.50)         # los techos de las alas: x0, x1, y0, y1, z de abajo y z de arriba
AE = (TU1 - .01, U1 + .09, .045, V1 + .09, 1.24, 1.64)
_oeste = lambda x: AO[4] + (AO[5] - AO[4]) * (x - AO[0]) / (AO[1] - AO[0])
_este = lambda y: AE[4] + (AE[5] - AE[4]) * (y - AE[2]) / (AE[3] - AE[2])


@N.en_el_taller
def frenton(m):
    """La puerta del taller, bajo su frontoncito."""
    for s in (-1, 1):
        x = N.P_X + s * .205
        G.columna(m, (x, V0 - .120, .0), .036, .485, acanalada=True)
        m.bloque((x, V0 - .120, .008), (.110, .110, .030), "piedra", .006, tono=por(C.CLARA, .95), sin=("z-",))
    m.bloque((N.P_X, V0 - .075, .505), (.520, .175, .042), "losas", .007, tono=por(C.SILLAR, 1.06))
    F.cuadros(m, (N.P_X - .245, V0 - .166), (1, 0), .49, .507, 4, .034)
    G.fronton(m, N.P_X, V0 - .155, .50, .530, .55, .17, reino=True, tono=TEJA, sem=5.0, remates=False, alero=.035, vuela=.030, h_arq=.012)
    F.palmeta(m, (N.P_X, V0 - .180, .705), .085)


@N.en_el_taller
def alero(m, x):
    """Un agua de teja sobre dos columnas, contra el muro del frente."""
    z, w, y0 = .355, .47, V0 - .285
    for s in (-1, 1):
        c = (x + s * .165, y0 + .065)
        m.bloque((*c, .010), (.125, .125, .040), "piedra", .008, tono=por(C.CLARA, .92), sin=("z-",))
        G.columna(m, (*c, .025), .042, z - .030, acanalada=True)
    m.bloque((x, y0 + .065, z + .018), (w - .02, .085, .046), "losas", .007, tono=C.SILLAR)
    C.tejado_frente(m, x - w / 2 - .02, x + w / 2 + .02, y0 - .02, V0 + .005, z + .035, z + .145, sem=x * 9)


# ---------- la torre ----------
@N.en_el_taller
def torre(m):
    """Abajo, piedra poligonal: contra ella se recorta la rueda. Arriba, un templete de dos columnas entre pilares."""
    w, d = TU1 - TU0, TV1 - TV0
    cx, cy = (TU0 + TU1) / 2, (TV0 + TV1) / 2
    for k, (o, dr, L) in enumerate(O.lados(w, d, cx, cy)):
        C.poligonal(m, o, o + dr * L, (.02, 1.10, -.02, .95)[k], Z_BASE, por(C.CALIZA, (.80, .92, .92, .88)[k]))
    for sx, sy, dr in ((-1, -1, (0, -1)), (1, -1, (1, 0))):
        F.esquinero(m, (cx + sx * w / 2, cy + sy * d / 2), dr, .30, Z_BASE, por(C.CLARA, .98), alto=(.13, .19))
    C.losa(m, (cx, cy, Z_BASE), w + .10, d + .10, .045, por(C.SILLAR, 1.04))
    z = Z_BASE + .045
    # el cuarto de arriba: tres paredes, y al frente la galería
    C.pared(m, (TU1, TV0 + .02), (TU1, TV1), z, Z_ARQ, G.CREMA, [("v", .30, .22, .15, .22)], 0)
    C.pared(m, (TU1, TV1), (TU0, TV1), z, Z_ARQ, G.CREMA, [("v", .30, .22, .17, .22)], 0)
    C.pared(m, (TU0, TV1), (TU0, TV0 + .02), z, Z_ARQ, G.BLANCA, [("v", .28, .22, .15, .22)], 0)
    y = TV0 + .185
    C.pared(m, (TU0, y), (TU1, y), z, Z_ARQ, por(G.OCRE, .72), [("h", w / 2 - .11, 0, .22, .46)], 0)
    for x in (TU0 + .045, TU1 - .045):
        m.bloque((x, TV0 + .10, (z + Z_ARQ) / 2), (.090, .19, Z_ARQ - z), "marmol", .008, tono=C.MARMOL, sin=("z-", "z+"))
    for s in (-1, 1):
        G.columna(m, (cx + s * .135, TV0 + .052, z), .050, Z_ARQ - z, tono=por(C.MARMOL, 1.05), acanalada=True)
    for k, (o, dr, L) in enumerate(O.lados(w + .05, d + .05, cx, cy)):
        g = math.atan2(dr.y, dr.x)
        n = dr.cross(ARRIBA)
        m.bloque(o + dr * (L / 2) - n * .055 + ARRIBA * (Z_ARQ + .065), (L - (.11 if k % 2 else 0), .11, .13), "losas", .008, g, tono=por(C.SILLAR, 1.06))
        F.cuadros(m, o, dr, L, Z_ARQ + .068, (5, 4, 5, 4)[k], .090, .003)
    m.mancha((cx, y, 1.9), "hollin", .28, 0, .6)
    m.mancha((TU0 + .25, TV0, .95), "hollin", .30, 0, .6)
    m.mancha((TU1 - .10, TV0, 1.05), "hollin", .28, 0, .7)


@N.en_el_taller
def techo_grande(m):
    """Lo que se reconoce de lejos: las dos aguas del reino, con su frontón hacia el patio."""
    cx, w = (TU0 + TU1) / 2, TU1 - TU0 + .05
    with C.del_reino():
        z = G.fronton(m, cx, TV0 - .025, w, Z_TECHO, PEND, TV1 - TV0 + .05, reino=True, sem=21.0, remates=False, alero=.150, vuela=.105, h_arq=.004)
    H = PEND * w / 2
    F.aspis(m, (cx, TV0 - .045, Z_TECHO + .105), (0, -1, 0), .085)
    F.palmeta(m, (cx, TV0 - .10, Z_TECHO + H + .050), .165)
    F.palmeta(m, (cx, TV1 + .10, Z_TECHO + H + .050), .165, (0, 1, 0))
    for s in (-1, 1):
        F.palmeta(m, (cx + s * (w / 2 + .115), TV0 - .10, Z_TECHO - .045), .115)
    return z


# ---------- las alas ----------
@N.en_el_taller
def ala_oeste(m):
    """El galpón del carbón y la arcilla: un frente de cal que da al patio, con su puerta."""
    C.pared(m, (U0 + GR, -.16), (TU0, -.16), N.PISO, 1.52, por(G.OCRE, .86), [("p", .16, 0, .20, .46, dict(umbral=False, abierta=.9))], .12, corte=lambda x: _oeste(U0 + GR + x))
    m.bloque((U0 + GR / 2, -.155, (MURO_Z + _oeste(U0)) / 2 + .01), (GR, .05, _oeste(U0) - MURO_Z + .02), "marmol", .008, tono=C.MARMOL, sin=("z-",))


@N.en_el_taller
def techo_oeste(m):
    x0, x1, y0, y1, za, zb = AO
    G.aguada(m, (x0, y1, za), (x0, y0, za), (x1, y1, zb), (x1, y0, zb), TEJA, sem=7.0, costados=True)
    G.cobijera(m, [(x1 - .02, y0, zb + .025), (x1 - .02, y1, zb + .025)], .036, TEJA)


@N.en_el_taller
def ala_este(m):
    """El frente de la fragua."""
    C.pared(m, (TU1, .15), (U1, .15), 0, _este(.15), por(G.OCRE, .84), zocalo=0)
    m.mancha((TU1 + .44, .15, 1.0), "hollin", .34, 0, .95)


@N.en_el_taller
def techo_este(m):
    C.tejado_frente(m, *AE, sem=9.0)


# ---------- lo de afuera ----------
@N.en_el_taller
def chimeneas(m):
    C.chimenea(m, CHO, 2.72, .195, .150, (.27, .52, .76))
    C.chimenea(m, CHE, 2.28, .205, .165, (.32, .64))


@N.en_el_taller
def tinajas(m):
    """El agua de templar, el aceite y el vino."""
    C.tinaja_de_agua(m, (.225, -1.245, 0), .19)
    G.tinaja(m, (-.62, -1.25, 0), .19, tapa=True)
    G.anfora(m, (-.47, -1.30, 0), .17, acostada=.5)
    G.anfora(m, (-1.165, -.095, 0), .19)
    G.anfora(m, (-1.160, -.215, 0), .14)
    for x, y, h in ((.40, V0 + .07, .15), (.50, V0 + .08, .17), (.60, V0 + .07, .13)):
        G.anfora(m, (x, y, MURO_Z + .064), h)


ENTERAS = (*N.ENTERAS, "columna", "anfora", "tinaja", "palmeta", "chimenea")
LUGARES = {}


def armar():
    m = Malla(3310)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    muro_frente(m)
    muro_oeste(m)
    muros_de_atras(m); van("muros")
    cornisa(m); van("cornisa")
    chimeneas(m); van("chimeneas")
    torre(m); van("torre")
    techo_grande(m); van("techo grande")
    ala_oeste(m)
    techo_oeste(m)
    ala_este(m)
    techo_este(m); van("alas")
    N.piso_del_patio(m)
    N.apoyos_de_la_rueda(m)
    N.artesa(m)
    brasas = N.fragua(m)
    N.fuelle(m)
    N.pluma(m)
    N.moldes(m); van("patio")
    boca = N.horno(m); van("horno")
    frenton(m)
    for x in (-.470, .478):
        alero(m, x)
    van("aleros y puerta")
    N.mastiles(m)
    N.carbon(m)
    N.yunque(m)
    N.lingotes(m)
    tinajas(m)
    N.umbral(m)
    N.lenera(m)
    N.al_pie(m); van("lo de afuera")
    g = N.rueda()
    cuenta.append(f"rueda {g.tris}")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 4, .012)
    N.bultos.revisar(m)
    LUGARES.update({"Humo1": N.BASE @ V((*CHO, 2.72)), "Humo2": N.BASE @ V((*CHE, 2.28)), "Fragua": brasas, "Horno": boca, "FuegoFragua": brasas, "FuegoHorno": boca})
    return {"fabrica": m, "gira_z_rueda": g}


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/fabrica_obra.py", juntas=ENTERAS, partes={"tinajas": (.880, .930), "frenton": (.500, .540)}, es={"chimeneas": "chimenea_oeste", "chimenea": "chimenea_oeste"},
                    SIN_REVES=("piso_del_patio", "al_pie", "horno", "carbon", "techo_este", "chimenea_oeste", "torre", "techo_grande", "techo_oeste", "alero"),
                    SIN_REVES_LEJOS=("muro_frente", "muros_de_atras", "muro_oeste", "techo_oeste"), MENUDO=(4.5e-3, (.40, .28)))
    taller.sacar("griega_fabrica", armar, (1024, 1024), 4, lugares={"gira_z_rueda": tuple(N.BASE @ N.RUEDA)}, salida=etnia.carpeta(D),
                 obras=taller.con_obra({"fabrica": obra}, sys.modules[__name__], C, F, G, O, N, N.ob))
    taller.anotar("edificios/edificio2_etnia3.tscn", LUGARES)
