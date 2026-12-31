"""La fábrica maya, de 3x3 casilleros: los lugares y lo que trabaja son del neutro (arte/edificios/fabrica.py); la arquitectura, de la gente de la sede.

La torre es un templete de Palenque sobre un macizo de lajas: tres puertas, el faldón corto con el friso pintado del color del reino y la crestería. Las
chimeneas son torres de cuerpos en talud, cada uno con su cornisa. El frente es de lajas abajo y estuco arriba, con la puerta de arco falso; las alas y
los dos aleros llevan palma. Semilla 1210, la del neutro. GPL-3.0-or-later. Parte de 7k-moderno.
"""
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

N = E.neutro("fabrica")
U0, U1, V0, V1, GR, MURO_Z = N.U0, N.U1, N.V0, N.V1, N.GR, N.MURO_Z
CX, CY, A, B = (N.TU0 + N.TU1) / 2, (N.TV0 + N.TV1) / 2, (N.TU1 - N.TU0) / 2, (N.TV1 - N.TV0) / 2
ALA_Z = 1.10                       # el alero de las dos alas
PISO_T, MURO_T = 1.42, 2.00        # el piso del templete y hasta dónde llega su pared
N.PIEDRA_VIEJA = N.PIEDRA           # el tono con que muralla() compara
N.mamposteria = E.muralla(N.PIEDRA)
N.PIEDRA, N.CORNISA, N.PIEDRA_CHIMENEA = (.86, .72, .56), (1.22, 1.10, .90), (1.16, 1.04, .84)
N.VIEJA = (.86, .70, .56)


@N.en_el_taller
def muro_frente(m):
    """Abajo, lajas en talud; una moldura; y arriba, estuco con las ventanas."""
    L, zm = N.CHE[0] - .20 - N.SUR.x, .44
    alta = N.P_H + N.P_R
    p = (N.P_X - N.P_W / 2 - N.SUR.x, -.02, N.P_W, alta + .02)
    E.pano(m, N.SUR, (1, 0, 0), L, -.02, zm, "lajas", PARDA, [p], talud=.05)
    E.pano(m, N.SUR, (1, 0, 0), L, zm, MURO_Z, "estuco", por(CREMA, 1.06), [p] + [(x - N.V_W / 2 - N.SUR.x, N.V_Z + .02, N.V_W, N.V_H) for x in N.VENTANAS])
    for a, b in ((0, p[0] - .06), (p[0] + p[2] + .06, L)):
        k = 3
        for i in range(k):
            m.bloque(N.SUR + V((a + (b - a) * (i + .5) / k, -.018, zm)), ((b - a) / k - .005, .075, .046), "sillar", .009, jit=.003, tono=por(CLARA, m.r.uniform(.94, 1.10)), sin=("y+",))
    m.muro((N.SUR.x + L, V0 + GR, 0), (-1, 0, 0), L, MURO_Z, "lajas", paso=.4, tono=por(PARDA, .8))


@N.en_el_taller
def muro_oeste(m):
    f = -.16
    horno = [(-.05, -.05, N.L_HORNO + .1, .45)]
    N.mamposteria(m, (U0, V1, 0), (0, -1, 0), V1 - f, [-.02, ALA_Z + .02], N.PIEDRA_VIEJA, tapado=horno)
    N.mamposteria(m, (U0, f, 0), (0, -1, 0), f - N.CHO[1] - .20, [-.02, MURO_Z], N.PIEDRA_VIEJA, tapado=horno)
    m.muro((U0 + GR, N.CHO[1] + .20, 0), (0, 1, 0), -.16 - N.CHO[1] - .20, MURO_Z, "lajas", paso=.4, tono=por(PARDA, .8))


@N.en_el_taller
def muros_de_atras(m):
    """El este y el norte, de lajas, a la altura de los aleros de palma."""
    ve = N.CHE[1] + .20
    N.mamposteria(m, (U1, ve, 0), (0, 1, 0), .15 - ve, [-.02, MURO_Z], N.PIEDRA_VIEJA)
    N.mamposteria(m, (U1, .15, 0), (0, 1, 0), V1 - .15, [-.02, ALA_Z + .16], N.PIEDRA_VIEJA)
    m.muro((U1 - GR, .15, 0), (0, -1, 0), .15 - ve, MURO_Z, "lajas", paso=.4, tono=por(PARDA, .75))
    N.mamposteria(m, (U1, V1, 0), (-1, 0, 0), U1 - N.TU1, [-.02, ALA_Z + .16], N.PIEDRA_VIEJA)
    N.mamposteria(m, (N.TU0, V1, 0), (-1, 0, 0), N.TU0 - U0, [-.02, ALA_Z + .02], N.PIEDRA_VIEJA)
    for x, y, h in ((U1, V1, ALA_Z + .14), (U0, V1, ALA_Z)):
        k, s = 8, 1 if x > 0 else -1
        for i in range(k):
            a, b = (.24, .15) if i % 2 else (.15, .24)
            m.bloque((x - s * (a / 2 - .030), y - b / 2 + .030, h * (i + .5) / k), (a, b, h / k * .95), "sillar", .012, jit=.006, tono=por(CALIZA, m.r.uniform(.86, 1.08)), sin=("x-" if s > 0 else "x+", "y-", "z-"))


@N.en_el_taller
def ventanas(m):
    for x in N.VENTANAS:
        E.vano(m, (0, V0 - .002, 0), (1, 0, 0), x - N.V_W / 2, N.V_Z + .02, N.V_W, N.V_H)


@N.en_el_taller
def puerta(m):
    """El arco falso, con su estera."""
    E.vano(m, (0, V0 - .045, 0), (1, 0, 0), N.P_X - N.P_W / 2, 0, N.P_W, N.P_H + N.P_R, .06, "petate", 3)


def _chimenea(m, c, alto, s0, s1, flejes):
    """Una torre de cuerpos en talud que se achican, con las esquinas metidas. La cornisa de abajo y el cuerpo de arriba, del color del reino."""
    k = 5 if alto > 2.5 else 4
    z, lista, h = -.02, [], alto - .125
    for i in range(k):
        f = i / (k - 1)
        zb = h * (i + 1) / k - .055
        a = s0 + .050 + (s1 + .035 - s0 - .050) * f
        ult = i == k - 1
        lista.append((a, a, z, zb, .055, "friso" if ult else "lajas", "cenefa" if i == 0 else "sillar"))
        z = zb + .055
    lista[-1] = (*lista[-1][:3], lista[-1][3], .055, "friso", "sillar")
    E.cuerpos(m, *c, lista, .036, metidas=.035)
    desde = len(m.P)
    N.brocal(m, c, s1 + .030, .075, z, .125, por(CLARA, .9))
    N.tizne(m, desde, (*c, z + .13), s1 + .15, .9, .6)
    m.mancha(V((*c, alto)), "hollin", .42, 0, .9)
    m.mancha(V((c[0], c[1] - s1 - .03, z)), "chorro", .16, .7, .9)


@N.en_el_taller
def torre(m):
    """El macizo de lajas y, encima, la pared de estuco con tres puertas."""
    E.cuerpos(m, CX, CY, [(A + .035, B + .035, -.02, .80, .050, "lajas", "sillar"), (A + .010, B + .010, .85, PISO_T - .06, .060, "lajas", "cenefa")], .030, metidas=.05)
    a, b, h = A - .040, B - .040, MURO_T - PISO_T
    for i, (o, d, L) in enumerate(E.O.lados(2 * a, 2 * b, CX, CY)):
        hue = [(L * q - .062, .02, .124, .33) for q in (.20, .5, .80)] if i == 0 else [(L * .5 - .06, .02, .12, .33)]
        m.muro(o + ARRIBA * PISO_T, d, L, h, "estuco", hue, paso=.22, fondo=.07, tono=por(CREMA, 1.08))
        for x, z, w, q in hue:
            E.vano(m, o + ARRIBA * PISO_T, d, x, z, w, q, .024, escalones=2 if i == 0 and not malla.BAJO else 0)


@N.en_el_taller
def armazon_del_techo(m):
    """La guarda de grecas bajo la cornisa del templete."""
    r = F._rect(CX, CY, A - .028, B - .028)
    F.faja(m, r, r, MURO_T - .15, MURO_T, "greca", 1.08)


@N.en_el_taller
def techo_grande(m):
    """Lo que se reconoce de lejos: el faldón del templete, del color del reino, y la crestería."""
    E.friso_y_cresta(m, CX, CY, A - .02, B - .02, MURO_T, .215, .085, .80)


@N.en_el_taller
def ala_oeste(m):
    """El galpón del carbón y la arcilla: palos embarrados y la puerta oscura."""
    L = N.TU0 - U0 - GR
    E.pano(m, (U0 + GR, -.16, 0), (1, 0, 0), L, N.PISO, ALA_Z + .06, "embarro", (1.10, 1.02, .90), [(L * .34, .05, .22, .55)])
    E.vano(m, (U0 + GR, -.163, 0), (1, 0, 0), L * .34, .05, .22, .55, .022)


@N.en_el_taller
def techo_oeste(m):
    E.palma(m, (U0 + N.TU0) / 2 - .03, .37, .66, .43, ALA_Z, ALA_Z + .43, 90, sem=51.0, flecos=.4)


@N.en_el_taller
def techo_este(m):
    E.palma(m, (N.TU1 + U1) / 2 + .02, .50, .52, .47, ALA_Z + .16, ALA_Z + .62, 90, sem=52.0, flecos=.4)


@N.en_el_taller
def ala_este(m):
    """El frente de la fragua."""
    L = U1 - N.TU1
    E.pano(m, (N.TU1, .15, 0), (1, 0, 0), L, -.02, ALA_Z + .20, "lajas", PARDA)
    m.mancha((N.TU1 + .44, .15, 1.0), "hollin", .34, 0, .95)


_horno = N.horno


def horno(m):
    """El mismo horno, embarrado y encalado, sin flejes."""
    z, N.zuncho = N.zuncho, lambda *a, **k: None
    with E.otras_franjas(N, {"ladrillo": "embarro"}):
        r = _horno(m)
    N.zuncho = z
    return r


@N.en_el_taller
def alero(m, x):
    """Una sombra de palma sobre dos horcones."""
    y0, y1 = V0 - .255, V0 - .04
    for s in (-1, 1):
        E.horcon(m, (x + s * .185, y0 + .03, 0), .42, .026)
        m.viga((x + s * .185, y0, .425), (x + s * .185, V0 - .01, .445), .034, .034, tono=por(PALO, .8))
    m.tubo((x - .25, y0 + .03, .445), (x + .25, y0 + .03, .445), .020, .018, 7, tono=por(PALO, .85))
    with Y.puesto(m, x, (y0 + y1) / 2 - .01):
        Y.techo_palma(m, .285, .165, .04, .45, .60, .17, tono=Y.MIEL, panza=.10, relieve=.022, corona=0, vetas=.15, esp=.045, oscuras=.30, pisos=1, collar=False, flecos=.4, sem=53.0 + x)


@N.en_el_taller
def mastiles(m):
    for x, y, a, b in ((U0 + GR + .045, V1 - .02, .95, 2.12), (N.TU1 + .235, V1 - .02, 1.10, 2.66)):
        t = len(m.T)
        E.asta_de_plumas(m, (x, y, a), (x + .010, y, b))
        E.entero(m, t)


@N.en_el_taller
def yunque(m):
    """Donde se tallan las hojas: un tocón, el núcleo de obsidiana y las navajas."""
    c = V((-.10, -1.33, 0))
    m.tubo(c, c + ARRIBA * .13, .072, .064, 10, tono=por(PALO, 1.0))
    m.torno(c + ARRIBA * .13, [(.030, 0), (.044, .03), (.040, .10), (.024, .12), (.001, .122)], 7, "obsidiana", (1.2, 1.2, 1.3))
    for i in range(4):
        F.punta_pedernal(m, c + V((.13 + .035 * i, -.03 + .02 * (i % 2), .012)), (.2, 1, .05), (1, .1, 0), .10, .026, "obsidiana", (1.3, 1.3, 1.4))


@N.en_el_taller
def toneles(m):
    Y.olla(m, .225, -1.245, .078)
    Y.olla(m, -.62, -1.25, .066)
    Y.canasto(m, -.47, -1.30, .070, .085, lleno="mazorcas")


@N.en_el_taller
def loza(m):
    """Las vasijas recién sacadas del horno, y las de ayer en fila sobre el muro."""
    for x, y, z, q in ((-1.170, -.095, 0, 1.0), (-1.160, -.205, 0, .70), (.40, V0 + .07, MURO_Z + .066, .74), (.50, V0 + .08, MURO_Z + .066, .86), (.605, V0 + .07, MURO_Z + .066, .68)):
        Y.olla(m, x, y, .056 * q, z, por(Y.BARRO, m.r.uniform(1.0, 1.25)))


ENTERAS = N.ENTERAS + ("olla", "canasto", "punta_pedernal", "collar")
E.cambiar(N, muro_frente, muro_oeste, muros_de_atras, ventanas, puerta, _chimenea, torre, armazon_del_techo, techo_grande, ala_oeste, techo_oeste, ala_este, techo_este, horno, alero, mastiles, yunque, toneles, loza)

if __name__ == "__main__":
    obra = E.variante("fabrica", ENTERAS, partes={"toneles": (.850, .880), "loza": (.880, .900)}, MENUDO=(3.5e-3, (.36, .26)),
                      SIN_REVES=("piso_del_patio", "al_pie", "horno", "carbon", "techo_este", "chimenea_oeste", "chimenea_este"))
    # la piedra pesa más que la de todos y se queda parada: hay que terminar de aflojar la torre y la chimenea del este. Y el mástil de ese lado se tumba antes,
    # para que no caiga de punta sobre los escombros
    a, b = obra.GUIONES
    torre_, este = N.BASE @ V((CX, CY, 0)), obra.comun.ESTE
    flojo = lambda *q: [(t, "afloja", dict(donde=(*p.xy, z), velocidad=2.4, hasta=.05, alcance=.9, salvo=())) for t, p, z in q]
    obra.GUIONES = [sorted(g, key=lambda q: q[0]) for g in ([(.25, *q[1:]) if q[1] == "voltea" and q[0] == .75 else q for q in a] + flojo((1.0, torre_, .5), (1.20, torre_, 1.2), (1.0, este, .6)),
                                                            [*b, *flojo((.50, torre_, 1.3), (.80, torre_, 1.9), (1.15, torre_, 1.2))])]
    taller.sacar("maya_fabrica", N.armar, (1024, 1024), 4, lugares={"gira_z_rueda": tuple(N.BASE @ N.RUEDA)}, salida=etnia.carpeta(D), obras=taller.con_obra({"fabrica": obra}, sys.modules[__name__], N, E, F, Y, E.O, N.ob))
    taller.anotar(f"edificios/edificio2_etnia{D.RAZA}.tscn", N.LUGARES)
