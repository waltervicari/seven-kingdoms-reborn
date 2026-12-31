"""La fábrica de guerra griega, de 3x3: un arsenal con cuatro hornos redondos. Los hornos de hierro, el portón y lo de afuera son los de todos (arte/edificios/guerra.py).

Mismos lugares y misma silueta que la neutra. Lo que cambia:
  las torres     de los hornos: cada una es un templo redondo, con su techo de tejas en rueda, sus columnas, el cuello del reino con la greca y la punta de bronce
  el cuerpo      muros encalados sobre piedra poligonal, techos de teja; en el piso alto, columnas entre los postigos del reino
  la casilla     un templete en la cumbrera
  los cuernos    los de consagración de los palacios de Creta: dos cuernos de toro, lisos, del color del reino
  el porche      un frontón sobre dos columnas dóricas
  en los muros   los escudos redondos que salen del taller
Semillas 3340 en adelante. GPL-3.0-or-later. Parte de 7k-moderno.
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
from malla import ARRIBA, Malla, V, pieza, por, uvr  # noqa: E402
from mathutils import Matrix  # noqa: E402

N = C.neutro("guerra")
AN, V0, V1, ZN, AN2, W0, W1 = N.AN, N.V0, N.V1, N.ZN, N.AN2, N.W0, N.W1
CU, CA, C0, C1, PU, PA, P0 = N.CU, N.CA, N.C0, N.C1, N.PU, N.PA, N.P0
ZW, PEND, ZC = 1.62, .78, 2.18                # hasta dónde llegan las paredes del piso alto, lo que sube su techo, y el alero de la casilla
VM = (W0 + W1) / 2
ZR = ZW + PEND * (W1 - W0) / 2


# ---------- las torres ----------
@N.en_la_torre
def polleras(m, r, h):
    """El techo de tejas en rueda sobre el horno y, arriba, un cuerpo blanco con sus medias columnas."""
    z0, z1, z2, _ = N.alturas(h)
    C.techo_redondo(m, r * 1.34, z0 - .030, r * .80, z1 + .050, 14)
    ra = r * .78
    C.banda_redonda(m, ra, z1 - .02, ra * .97, z2 - .040, "cal", tono=G.BLANCA, n=16)
    k = 9
    for i in range(k):
        a = N.AL_SUR + 2 * math.pi * (i + .5) / k
        G.columna(m, N.rueda(a, ra + .006, z1 + .035), .024, z2 - z1 - .070, tono=por(C.MARMOL, 1.04))
    m.torno(V((0, 0, z2 - .040)), [(ra - .02, 0), (ra + .040, .002), (ra + .040, .030), (ra + .062, .036), (ra + .062, .058), (r * .60, .070)], 18, "marmol", por(C.MARMOL, 1.05))


@N.en_la_torre
def anillo(m, r, h):
    """El cuello del reino, con la greca abajo, dos molduras y la ventana, del lado de la cámara."""
    _, _, z0, z1 = N.alturas(h)
    cu, g = r * .66, .070
    C.banda_redonda(m, cu + .004, z0 + .020, cu + .004, z0 + .020 + g, "guarda", .008, .135, (1.15, 1.12, 1.05), veces=2 * math.pi * cu * .127 / g)
    C.banda_redonda(m, cu, z0 + .020 + g, cu, z1 + .02, "manto", tono=.95)
    for z in (z0 + .010, z0 + .012 + g):
        m.torno(V((0, 0, z)), [(cu, 0), (cu + .018, .003), (cu + .018, .016), (cu, .019)], 16, "marmol", C.MARMOL)
    a = N.AL_SUR + .30
    d, n, al, w = N.rueda(a + math.pi / 2), N.rueda(a), (z1 - z0) * .40, cu * .40
    c = n * (cu + .008) + ARRIBA * ((z0 + z1) / 2 + .035)
    m.cara([c + d * (sx * w / 2) + ARRIBA * (sz * al / 2) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("hueco", .1, .05)] * 4, n)
    for s in (-1, 1):
        m.bloque(c + d * (s * w * .58), (.024, .026, al), "marmol", 0, a + math.pi / 2, tono=C.MARMOL, sin=("y+", "z-", "z+"))
        m.bloque(c + ARRIBA * (s * al * .56), (w * 1.5, .030, .026), "marmol", 0, a + math.pi / 2, tono=C.MARMOL, sin=("y+",))


@N.en_la_torre
def cucurucho(m, r, h):
    """El techo de la punta, con palmetas en el alero y el remate de bronce."""
    z = N.alturas(h)[3]
    C.techo_redondo(m, r * 1.02, z - .012, .012, h - .035, 12, palmetas=cerca(6, 4))
    m.torno(V((0, 0, h - .070)), [(.034, 0), (.040, .012), (.020, .030), (.034, .055), (.020, .080), (.0008, .150)], 8, "bronce", por(F.BATIDO, 1.6))


# ---------- el cuerpo ----------
@N.en_el_cuerpo
def nave(m):
    """La planta baja: piedra poligonal hasta la rodilla y cal. Al frente, los escudos que salen del taller."""
    e = [(-AN, V0), (AN, V0), (AN, V1), (-AN, V1)]
    for k in range(4):
        a, b = e[k], e[(k + 1) % 4]
        C.poligonal(m, a, b, -.02, .34, por(C.CALIZA, .92), .20, .15)
        C.pared(m, a, b, .34, ZN + (-.02 if k == 0 else .20), G.CREMA if k else G.BLANCA, zocalo=0)
        C.losa(m, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, .335), math.dist(a, b) + .05, .05, .030, giro=math.atan2(b[1] - a[1], b[0] - a[0]))
    for x, z, R in ((.235, .605, .100), (.460, .605, .100)):
        F.aspis(m, (x, V0 - .030, z), (0, -1, .10), R)
    F.aspis(m, (AN + .030, .05, .60), (1, 0, .10), .115)


@N.en_el_cuerpo
def techo_nave(m):
    """El faldón del frente y los dos chicos de los costados del piso alto, de teja."""
    a, z1 = AN + .075, 1.130
    C.tejado_frente(m, -a, a, V0 - .10, W0 + .02, ZN - .030, z1, sem=4.0)
    for s in (-1, 1):
        q = [(s * a, W0 + .02, 1.01), (s * a, V1 + .06, 1.01), (s * (AN2 - .01), W0 + .02, z1 - .03), (s * (AN2 - .01), V1 + .06, z1 - .03)]
        G.aguada(m, *(q if s > 0 else [q[1], q[0], q[3], q[2]]), TEJA, sem=5.0 + s, costados=True)


@N.en_el_cuerpo
def piso_alto(m):
    """Las paredes de cal, con sus cantos de mármol y la fila de cuadros del reino debajo del techo."""
    e = [(-AN2, W0), (AN2, W0), (AN2, W1), (-AN2, W1)]
    for k in range(4):
        a, b = e[k], e[(k + 1) % 4]
        C.pared(m, a, b, 1.0, ZW, G.BLANCA if k == 0 else G.CREMA, [("v", .44, .26, .15, .16)] if k == 2 else (), 0)
        F.cuadros(m, a, V((b[0] - a[0], b[1] - a[1], 0)).normalized(), math.dist(a, b), ZW - .050, 9 if k % 2 == 0 else 4, .068, .004)
    for x, y in e:
        m.bloque((x * .985, y + (.008 if y < VM else -.008), 1.30), (.070, .070, .64), "marmol", .007, tono=C.MARMOL, sin=("z-", "z+"))


@N.en_el_cuerpo
def ventana_larga(m):
    """La ventana del piso alto: los postigos del reino, entre columnas."""
    a, b, z0, z1, y = -.40, .28, 1.150, 1.455, W0 - .010
    m.cara([V((x, y, z)) for x, z in ((a, z0), (b, z0), (b, z1), (a, z1))], [uvr("hueco", .1, .05)] * 4, (0, -1, 0))
    for i in range(3):
        c = a + (b - a) * (i + .5) / 3
        C.faja(m, (c - .068, y - .012), (c + .068, y - .012), z0 + .008, z1 - .006, .002, 1.0)
    m.bloque(((a + b) / 2, y - .025, z0 - .018), (b - a + .12, .090, .036), "losas", .006, tono=por(C.SILLAR, 1.04))
    for i in range(4):
        G.columna(m, (a + (b - a) * i / 3, y - .034, z0), .026, z1 - z0, tono=por(C.MARMOL, 1.06))
    m.bloque(((a + b) / 2, y - .025, z1 + .018), (b - a + .12, .090, .036), "losas", .006, tono=por(C.SILLAR, 1.08))


@N.en_el_cuerpo
def techo_alto(m):
    r = G.alas(m, [(-AN2, VM), (AN2, VM)], W1 - W0, ZW, PEND, fuera=.095, dentro=.095, vuela=.085, tono=TEJA, sem=8.0, cal=G.BLANCA)
    for s in (-1, 1):
        F.palmeta(m, (s * (AN2 + .07), VM, r["z"] - .01), .120, (s, -.4, 0))


@N.en_el_cuerpo
def casita_este(m):
    """La casita del hastial este, por donde se suben las piezas."""
    y0, y1, x0, x1, z0, z1 = .05, .29, AN2 - .01, AN2 + .16, 1.10, 1.44
    C.pared(m, (x0, y0), (x1, y0), z0, z1, G.CREMA, zocalo=0)
    C.pared(m, (x1, y0), (x1, y1), z0, z1, G.BLANCA, [("h", .05, .08, .14, .20)], 0)
    C.pared(m, (x1, y1), (x0, y1), z0, z1, G.CREMA, zocalo=0)
    m.cara([V((x0, y0, z0)), V((x1, y0, z0)), V((x1, y1, z0)), V((x0, y1, z0))], [uvr("hueco", .1, .05)] * 4, -ARRIBA)
    G.aguada(m, (x1 + .06, y0 - .05, z1 - .02), (x1 + .06, y1 + .05, z1 - .02), (x0, y0 - .05, z1 + .13), (x0, y1 + .05, z1 + .13), TEJA, sem=12.0, costados=True)


@N.en_el_cuerpo
def casilla(m):
    """El templete de la cumbrera, de donde salen los cuernos: cuatro pilares, un cuarto oscuro y el techo del reino."""
    vm, w, d, z0 = (C0 + C1) / 2, 2 * CA, C1 - C0, ZR - .16
    m.bloque((CU, vm, z0 + .11), (w + .06, d + .06, .22), "losas", .008, tono=C.SILLAR, sin=("z-",))
    z = z0 + .22
    for o, dr, L in O.lados(w - .07, d - .07, CU, vm):
        C.pared(m, o, o + dr * L, z, ZC - .05, por(G.OCRE, .55), zocalo=0)
    for x in (CU - CA + .025, CU + CA - .025):
        for y in (C0 + .025, C1 - .025):
            G.columna(m, (x, y, z), .030, ZC - .055 - z, tono=por(C.MARMOL, 1.06))
    m.bloque((CU, vm, ZC - .025), (w + .05, d + .05, .060), "losas", .007, tono=por(C.SILLAR, 1.08))
    with C.del_reino():
        G.fronton(m, CU, C0 - .010, w + .04, ZC + .012, .72, d + .02, reino=True, sem=13.0, remates=False, alero=.050, vuela=.050, h_arq=.004)


@N.en_el_cuerpo
def cuernos(m):
    """Los cuernos de consagración, de toro: dos por lado de la casilla, lisos, del reino, con la punta de bronce."""
    y = (C0 + C1) / 2
    for s in (-1, 1):
        o = V((CU + s * (CA + .02), y, ZC + .03))
        q = [(.0, .0), (.10, .035), (.20, .10), (.275, .20), (.310, .32), (.300, .44), (.250, .55), (.185, .625)]
        q = [o + V((s * a, 0, b)) * 1.04 for a, b in q]
        N.rama(m, q[:7], [.076, .076, .070, .062, .052, .040, .026], 1.0, "viga", .98, 9, .03)
        m.tubo(q[6], q[7] + V((s * -.01, 0, .02)), .026, .003, 8, reg="bronce", tono=por(F.BATIDO, 1.6), caps=(False, False))
        m.torno(o + V((s * .012, 0, 0)), [(.080, -.02), (.094, -.012), (.094, .012), (.080, .02)], 10, "bronce", por(F.BATIDO, 1.4), giro=F.giro_a((1, 0, 0)))


# ---------- el porche ----------
@N.en_el_cuerpo
def porche(m):
    """Un frontón sobre dos columnas: lo que dice dónde está la puerta."""
    z, w = .760, 2 * PA + .10
    for s in (-1, 1):
        x = PU + s * (PA + .020)
        m.bloque((x, P0, .010), (.170, .170, .060), "piedra", .009, tono=por(C.CLARA, .92), sin=("z-",))
        G.columna(m, (x, P0, .035), .058, z - .125, tono=por(C.MARMOL, 1.04), acanalada=True)
        a, b = ((x, V0), (x, P0 + .06)) if s < 0 else ((x, P0 + .06), (x, V0))
        C.pared(m, a, b, 0, z - .04, G.CREMA, zocalo=.16)
    m.bloque((PU, P0 + .010, z - .050), (w + .08, .150, .090), "losas", .008, tono=por(C.SILLAR, 1.06))
    F.cuadros(m, (PU - w / 2 - .04, P0 - .065), (1, 0), w + .08, z - .046, 7, .070, .004)
    G.fronton(m, PU, P0 - .050, w, z, .66, V0 + .24 - P0, reino=True, tono=TEJA, sem=15.0, remates=False, alero=.070, vuela=.055, h_arq=.004)
    H = .66 * w / 2
    F.palmeta(m, (PU, P0 - .085, z + H + .050), .125)
    for s in (-1, 1):
        F.palmeta(m, (PU + s * (w / 2 + .05), P0 - .085, z - .010), .085)
    F.aspis(m, (PU, P0 - .072, z + .095), (0, -1, 0), .070)


# ---------- lo que se usa ----------
@pieza
def taller_al_frente(m):
    """El agua y el aceite de templar junto a la torre del oeste, un escudo a medio hacer, y el yunque al lado del carbón."""
    C.tinaja_de_agua(m, (-.93, -.70, 0), .20)
    G.tinaja(m, (-1.10, -.63, 0), .18, tapa=True)
    G.anfora(m, (-.86, -.88, 0), .16, acostada=.4)
    F.aspis(m, (-.62, -1.02, .115), (-.25, -1, .55), .115)
    m.viga((-.60, -.96, 0), (-.62, -1.00, .15), .022, .022, tono=.9)
    x, y = .02, -1.24
    m.tubo(V((x, y, -.02)), V((x, y, .105)), .060, .054, 9, tono=.85)
    d = Matrix.Rotation(.35, 3, 'Z') @ V((1, 0, 0))
    m.bloque((x, y, .125), (.075, .050, .040), "hierro", .006, .35, tono=.75, sin=("z-",))
    m.bloque((x, y, .165), (.170, .062, .042), "hierro", .008, .35, tono=1.1)
    m.tubo(V((x, y, .166)) + d * .08, V((x, y, .172)) + d * .155, .024, .006, 8, reg="hierro", tono=1.1, caps=(False, False))


ENTERAS = ("columna", "anfora", "tinaja", "palmeta", "aspis", "techo_redondo", "rama", "rueda_maciza", "yuyo")
LUGARES = {}


def armar():
    m = Malla(3340)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    for cual in N.TORRES:
        N.pie_de_torre(m, cual, tono=por(C.CALIZA, .90))
        N.jaula(m, cual)
        polleras(m, cual)
        anillo(m, cual)
        cucurucho(m, cual); van("torre " + cual)
    nave(m)
    piso_alto(m); van("muros")
    techo_nave(m)
    techo_alto(m); van("techos")
    ventana_larga(m)
    casita_este(m); van("ventana y casita")
    casilla(m)
    cuernos(m); van("casilla y cuernos")
    porche(m)
    N.porton(m); van("porche y portón")
    N.carbonera(m)
    N.ruedas(m)
    taller_al_frente(m)
    N.al_pie(m); van("afuera")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 4, .012)
    for cual, (x, y, r, h) in N.TORRES.items():
        LUGARES[f"Fuego_{cual}"] = N.BASE @ V((x, y, .15)) - V((0, r * .45, 0))
        LUGARES[f"Luz_{cual}" if h < 2.5 else f"Humo_{cual}"] = N.BASE @ V((x, y, .40 if h < 2.5 else h))
    return {"guerra": m}


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/guerra_obra.py", juntas=[*(n for n in ENTERAS if n != "techo_redondo"), "anillo"],
                    SIN_REVES=("polleras", "jaula", "cucurucho"), SIN_REVES_LEJOS=("nave", "piso_alto", "casilla", "porche", "casita_este", "ventana_larga"), TROZO=(.30, .19), MENUDO=(4e-3, (.40, .28)))
    taller.sacar("griega_guerra", armar, (1024, 1024), 4, salida=etnia.carpeta(D),
                 obras=taller.con_obra({"guerra": obra}, sys.modules[__name__], C, F, G, O, N, N.ob))
    taller.anotar("edificios/edificio8_etnia3.tscn", LUGARES)
