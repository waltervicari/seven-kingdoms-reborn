"""La fábrica persa: los mismos lugares que la de todos (arte/edificios/fabrica.py), levantada en adobe.

La torre es un cubo de barro con su iwan, el friso de rosetas, las almenas en escalera del reino y la cúpula de turquesa. Las chimeneas se afinan, de ladrillo crudo,
con la boca bordeada de vidriado; el ala del carbón lleva una bóveda y la de la fragua el techo hundido de las casas; la puerta es un pishtaq.
La rueda, la fragua, el horno y las herramientas son los del neutro. Semillas 1210 a 1219. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import malla  # noqa: E402
from malla import ARRIBA, V, por  # noqa: E402
import oficio as Q  # noqa: E402
from oficio import ADOBE, CLARO, F, HONDO, S, cerca, puesto  # noqa: E402
import taller  # noqa: E402

N = Q.neutro("fabrica", PIEDRA=(.86, .74, .62), PIEDRA_TORRE=ADOBE, PIEDRA_CHIMENEA=(1.02, .92, .80), CORNISA=(1.08, .98, .86))
import bultos  # noqa: E402
import obra as O  # noqa: E402

en_el_taller, BASE = N.en_el_taller, N.BASE
U0, U1, V0, V1, GR, MURO_Z, PRETIL = N.U0, N.U1, N.V0, N.V1, N.GR, N.MURO_Z, N.PRETIL
TU0, TU1, TV0, TV1 = N.TU0, N.TU1, N.TV0, N.TV1
TX, TY, TW, TD, TZ = (TU0 + TU1) / 2, (TV0 + TV1) / 2, TU1 - TU0, TV1 - TV0, 1.93
ZE = 1.34                                                # el techo de la fragua
PW, PH = .44, .95                                         # el pishtaq de la puerta
FI = -.16                                                  # donde termina el ala del carbón
CHO, CHE = N.CHO, N.CHE


# ---------- los muros ----------
@en_el_taller
def muro_frente(m):
    """Barro alisado entre las dos chimeneas, a los costados de la puerta, con su pie de adobes."""
    a, b = N.SUR.x, CHE[0] - .20
    for x0, x1, vv in ((a, -PW / 2 + .01, N.VENTANAS[:2]), (PW / 2 - .01, b, N.VENTANAS[2:])):
        m.muro((x0, V0, -.02), (1, 0, 0), x1 - x0, MURO_Z + .02, "barro", [(x - N.V_W / 2 - x0, N.V_Z + .02, N.V_W, N.V_H) for x in vv], tono=ADOBE, fondo=.07)
        Q.zocalo(m, (x0, V0, 0), (1, 0, 0), x1 - x0)
    m.muro((b, V0 + GR, 0), (-1, 0, 0), b - a, MURO_Z, "barro", paso=.4, tono=por(ADOBE, .72))


@en_el_taller
def muro_oeste(m):
    """El costado del horno, y la pared del ala, que sube más."""
    m.muro((U0, V1, -.02), (0, -1, 0), V1 - FI, PRETIL + .02, "barro", tono=HONDO)
    m.muro((U0, FI, -.02), (0, -1, 0), FI - CHO[1] - .175, MURO_Z + .02, "barro", tono=HONDO)
    m.muro((U0 + GR, CHO[1] + .175, 0), (0, 1, 0), FI - CHO[1] - .175, MURO_Z, "barro", paso=.4, tono=por(ADOBE, .72))
    m.muro((U0 - .001, FI, MURO_Z), (1, 0, 0), GR + .04, PRETIL - MURO_Z, "barro", tono=ADOBE)
    Q.zocalo(m, (U0, V1, 0), (0, -1, 0), V1 - CHO[1] - .22, sin=[(V1 - N.HORNO[1] - N.L_HORNO - .04, V1 - N.HORNO[1] + .04)])


@en_el_taller
def muros_de_atras(m):
    """El este y el norte: el patio, la pared de la fragua, con sus puntas de viga, y la del carbón, con dos respiraderos."""
    y = CHE[1] + .185
    m.muro((U1, y, -.02), (0, 1, 0), .15 - y, MURO_Z + .02, "barro", tono=ADOBE)
    m.muro((U1 - GR, .15, 0), (0, -1, 0), .15 - y, MURO_Z, "barro", paso=.4, tono=por(ADOBE, .72))
    este, norte = (V((U1, .15, 0)), V((0, 1, 0)), V1 - .15), (V((U1, V1, 0)), V((-1, 0, 0)), U1 - TU1)
    for (o, d, L), xs in ((este, (.12, .36, .58)), (norte, (.12, .34, .56, .72))):
        m.muro(o - ARRIBA * .02, d, L, ZE + .02, "barro", [(L * .42, .74, .11, .20)], tono=ADOBE)
        S.ventana(m, o - ARRIBA * .02, d, L * .42, .74, .11, .20, "yeso")
        S.cabezas(m, (o, d, L), xs[::cerca(1, 2)], ZE - .13, .020, .045)
        Q.zocalo(m, o, d, L)
    m.muro((TU0, V1, -.02), (-1, 0, 0), TU0 - U0, 1.04, "barro", [(.16, .70, .09, .16), (.42, .70, .09, .16)], tono=ADOBE)
    m.muro((TU1, V1, -.02), (-1, 0, 0), TW, ZE + .02, "barro", tono=ADOBE)
    Q.zocalo(m, (TU1, V1, 0), (-1, 0, 0), TU1 - U0)


@en_el_taller
def cornisa(m):
    """Los lomos de barro que tapan los muros, con la hilera de turquesa para el lado de afuera."""
    y = CHE[1] + .185
    for a, b, z in (((U0 + GR / 2, V1), (U0 + GR / 2, FI), PRETIL), ((U0 + GR / 2, FI), (U0 + GR / 2, CHO[1] + .18), MURO_Z), ((U1 - GR / 2, y), (U1 - GR / 2, .15), MURO_Z)):
        Q.borde(m, a, b, GR, z)
    for a, b in ((N.SUR.x, -PW / 2), (PW / 2, CHE[0] - .20)):
        Q.borde(m, (a, V0 + GR / 2), (b, V0 + GR / 2), GR, MURO_Z)


@en_el_taller
def ventanas(m):
    """Las cuatro del frente: marco de yeso, reja de palos y el tizne arriba."""
    for x in N.VENTANAS:
        S.ventana(m, V((x - N.V_W / 2, V0, 0)), V((1, 0, 0)), 0, N.V_Z + .02, N.V_W, N.V_H, "yeso")
        m.mancha((x, V0 - .02, N.V_Z + N.V_H + .07), "hollin", .13, 0, .7)


@en_el_taller
def puerta(m):
    """El pishtaq: el arco apuntado con sus rosetas, las tablas de nogal y las almenas del reino."""
    with puesto(m, 0, V0 - .050):
        Q.portal(m, PW, GR + .06, PH, .28, .52, hondo=.075, fin="tabla", tono_fin=(.62, .43, .30), alma=.12)
        m.viga((0, .070, 0), (0, .070, .47), .018, .014, arriba=(0, -1, 0), reg="tabla", tono=(.40, .28, .20), caps=False)
        for z in (.12, .30):
            m.viga((-.13, .068, z), (.13, .068, z), .012, .026, arriba=(0, -1, 0), reg="hierro", tono=1.0, caps=False, bisel=0)
        m.bloque((0, .01, .012), (.34, .13, .034), "adobe", .010, tono=S.UMBRAL, sin=("z-",))


# ---------- las chimeneas ----------
def _chimenea(m, c, alto, s0, s1):
    """Una caña de ladrillo crudo que se afina: el pie y la banda pintados del reino, el friso y, arriba, la boca abierta con su borde de vidriado."""
    x, y = c
    tope = alto - .285
    s = lambda z: s0 + (s1 - s0) * min(1, max(0, z / tope))
    desde = len(m.P)
    Q.cuerpo(m, x, y, s, -.02, tope, N.PIEDRA_CHIMENEA, tramo=.50)
    N.chorreado(m, desde, c, s1, tope - .20, tope * .30, .85)
    Q.pintura(m, 2 * s(.1), 2 * s(.1), -.02, .235, x, y, .018)
    m.bloque((x, y, .250), (2 * s0 + .05, 2 * s0 + .05, .034), "barro", .008, tono=CLARO)
    f = tope * .50
    S.friso(m, 2 * s(f), 2 * s(f), f, .095, x, y, .012, tono=1.05)
    for z in (tope - .222, tope - .006):
        m.bloque((x, y, z), (2 * s1 + .058, 2 * s1 + .058, .026), "barro", .006, tono=CLARO)
    Q.pintura(m, 2 * s1, 2 * s1, tope - .21, tope - .02, x, y, .018)
    desde, z = len(m.P), tope
    for e, h in ((.040, .060), (.075, .075)):
        m.bloque((x, y, z + h / 2), (2 * (s1 + e), 2 * (s1 + e), h), "adobe", .010, tono=por(N.PIEDRA_CHIMENEA, .92), sin=("z-",))
        z += h
    N.brocal(m, c, s1 + .062, .076, z, alto - z, por(N.PIEDRA_CHIMENEA, .95))
    N.tizne(m, desde, (x, y, alto + .02), s1 + .10, .90, .55)
    S.tejuelas(m, 2 * s1 + .140, 2 * s1 + .140, alto - .085, .05, x, y, faltan=.03)


@en_el_taller
def chimenea_oeste(m):
    _chimenea(m, CHO, 2.72, .200, .150)


@en_el_taller
def chimenea_este(m):
    _chimenea(m, CHE, 2.28, .208, .162)


# ---------- la torre ----------
@en_el_taller
def torre(m):
    """El cubo de barro: liso hasta la banda del reino y, arriba, el iwan al frente y una ventana por lado."""
    x0, z0 = TX - TW / 2, 1.44
    m.muro((TU0, TV0, 0), (1, 0, 0), TW, z0, "barro", paso=.24, tono=por(ADOBE, .84))
    S.pared_arco(m, V((x0, TV0, z0)), V((1, 0, 0)), TW, TZ - z0, TW * .42, .34, .35, CLARO, fondo=.10, hs=.50, ribete="azulejo", ancho=.034, tono_ribete=1.05)
    m.bloque((x0 + TW * .42, TV0 + .060, z0 - .005), (.36, .15, .022), "barro", 0, tono=por(ADOBE, .8), sin=("z-",))
    v = lambda L: [("v", L * .5 - .05, z0 + .10 - .95, .10, .24, {"marco": "yeso"})]
    S.muros(m, TW, TD, .95, TZ, ADOBE, sur=(), este=v(TD), norte=v(TW), oeste=v(TD), talud=0, cx=TX, cy=TY, sin="s")
    m.mancha((TU0 + .25, TV0, .95), "hollin", .34, 0, .65)
    m.mancha((TU1 - .10, TV0, 1.05), "hollin", .30, 0, .75)


@en_el_taller
def armazon_del_techo(m):
    """La banda pintada, las puntas de las vigas y el friso de rosetas."""
    Q.pintura(m, TW, TD, 1.355, 1.445, TX, TY, .016)
    for q, (o, d, L) in zip("seno", S.lados(TW, TD, TX, TY)):
        if q != "s":
            S.cabezas(m, (o, d, L), [L * (i + .5) / cerca(4, 2) for i in range(cerca(4, 2))], TZ - .165, .018, .042)
    S.friso(m, TW, TD, TZ - .015, .105, TX, TY, .014, tono=1.08)


@en_el_taller
def techo_grande(m):
    """Lo que se reconoce de lejos: la corona de almenas del reino y la cúpula de turquesa."""
    S.coronar(m, TW + .02, TD + .02, TZ, .06, .065, CLARO, TX, TY)
    S.piso(m, TW - .10, TD - .10, TZ - .05, por(S.PISO, 1.5), TX, TY)
    g = .060
    for o, d, L in S.lados(TW - g + .02, TD - g + .02, TX, TY):
        for i in range(4):
            F.almena(m, o + d * (L * i / 4 + (.0 if i else .0)) + ARRIBA * TZ, Q.giro_de(d), .150, .165, g, True)
    Q.techo_cupula(m, TX, TY, TZ - .05, .245, .36, .15)


# ---------- las alas ----------
@en_el_taller
def ala_oeste(m):
    """El galpón del carbón y la arcilla: su frente al patio, con el arco."""
    a, b = U0 + GR, TU0
    S.pared_arco(m, V((a, FI, 0)), V((1, 0, 0)), b - a, 1.02, (b - a) * .46, .30, .68, por(ADOBE, .88), fondo=.09, hs=.54)


@en_el_taller
def techo_oeste(m):
    """La bóveda de ladrillo crudo con su lomo de turquesa."""
    x, w = (U0 + TU0) / 2 + .055, .60
    S.piso(m, TU0 - U0 - .04, V1 - FI - .02, 1.02, por(S.PISO, 1.5), (U0 + TU0) / 2, (V1 + FI) / 2)
    S.boveda(m, x, FI + .015, V1 - .02, w, 1.00, .44, por(S.CRUDO, .94), frente=ADOBE)
    S.lomo(m, (x, FI + .015, 1.44), (x, V1 - .02, 1.44))


@en_el_taller
def ala_este(m):
    """El frente de la fragua, ahumado."""
    m.muro((TU1, .15, 0), (1, 0, 0), U1 - TU1, ZE, "barro", paso=.22, tono=por(ADOBE, .88))
    S.cabezas(m, (V((TU1, .15, 0)), V((1, 0, 0)), U1 - TU1), (.12, .30, .48, .66)[::cerca(1, 2)], ZE - .13, .020, .045)
    m.mancha((TU1 + .44, .15, 1.0), "hollin", .34, 0, .95)


@en_el_taller
def techo_este(m):
    """El techo hundido de las casas, con la lucera por donde sale el calor."""
    x0, x1 = TU1 - .01, U1
    x, y, w, d = (x0 + x1) / 2, (.15 + V1) / 2, x1 - x0, V1 - .15
    S.cajon(m, w, d, ZE, .10, CLARO, .065, x, y, (x, y + .03, .30, .26, .13), por(S.PISO, 1.4), sin="o")


# ---------- lo de afuera ----------
@en_el_taller
def alero(m, x):
    """Una losa de barro con su canto de vidriado sobre dos columnas blancas."""
    z, y0, y1, w = .385, V0 - .285, V0, .47
    for s in (-1, 1):
        S.columna(m, (x + s * .165, y0 + .060, 0), z, .030)
    m.viga((x - .22, y0 + .060, z + .012), (x + .22, y0 + .060, z + .012), .045, .034, tono=S.ALAMO)
    m.bloque((x, (y0 + y1) / 2, z + .055), (w, y1 - y0, .050), "barro", .012, 0, (-.05, 0), CLARO, sin=("y+",))
    S.lomo(m, (x - w / 2 + .01, y0 + .025, z + .078), (x + w / 2 - .01, y0 + .025, z + .078), .046)


@en_el_taller
def mastiles(m):
    """Los dos palos pintados, con su punta de hierro."""
    for x, y, a, b in ((U0 + GR + .045, V1 - .16, 1.05, 2.15), (TU1 + .235, V1 - .07, ZE - .10, 2.72)):
        m.tubo((x, y, a), (x + .010, y, b), .024, .017, 7, tono=.95, segs=2, combado=.006, x=1.0)
        m.torno((x + .010, y, b - .006), [(.017, 0), (.026, .012), (.020, .030), (.001, .075)], 7, "hierro", 1.4)


@en_el_taller
def tinajas(m):
    """El agua de templar, en tinajas vidriadas y de barro, donde el neutro pone los barriles."""
    S.tinaja(m, (.225, -1.245, 0), .070, True)
    S.tinaja(m, (-.62, -1.25, 0), .062)
    S.tinaja(m, (-.475, -1.295, 0), .050, True)


ENTERAS = (*N.ENTERAS, "tinaja", "columna", "almena")
LUGARES = {}


def armar():
    m = Q.Barro(1210)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    muro_frente(m)
    muro_oeste(m)
    muros_de_atras(m); van("muros")
    cornisa(m); van("cornisa")
    ventanas(m)
    puerta(m); van("ventanas y puerta")
    chimenea_oeste(m)
    chimenea_este(m); van("chimeneas")
    torre(m); van("torre")
    armazon_del_techo(m)
    techo_grande(m); van("techo grande")
    ala_oeste(m)
    techo_oeste(m); van("ala oeste")
    ala_este(m)
    techo_este(m); van("ala este")
    N.piso_del_patio(m)
    N.apoyos_de_la_rueda(m)
    N.artesa(m); van("piso, apoyos y artesa")
    brasas = N.fragua(m)
    N.fuelle(m)
    N.pluma(m)
    N.moldes(m); van("fragua, fuelle, pluma y moldes")
    boca = N.horno(m); van("horno")
    for x in (-.470, .478):
        alero(m, x)
    van("aleros")
    mastiles(m)
    N.carbon(m)
    N.yunque(m)
    tinajas(m)
    N.lingotes(m)
    N.loza(m)
    N.umbral(m)
    N.lenera(m)
    N.al_pie(m); van("mástiles y lo de afuera")
    g = N.rueda()
    cuenta.append(f"rueda {g.tris}")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 4, .010)
    bultos.revisar(m)
    LUGARES.update({"Humo1": BASE @ V((*CHO, 2.72)), "Humo2": BASE @ V((*CHE, 2.28)), "Fragua": brasas, "Horno": boca, "FuegoFragua": brasas, "FuegoHorno": boca})
    return {"persa_fabrica": m, "gira_z_rueda": g}


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/fabrica_obra.py", juntas=ENTERAS, partes={"tinajas": (.880, .930), "loza": (.880, .930)},
                    SIN_REVES=("piso_del_patio", "al_pie", "horno", "carbon", "techo_este", "chimenea_oeste", "chimenea_este", "armazon_del_techo", "alero", "techo_grande", "techo_oeste", "cornisa", "puerta"),
                    SIN_REVES_LEJOS=("chimenea_oeste", "chimenea_este", "torre", "cornisa", "puerta", "techo_grande", "techo_oeste"), TROZO=(.32, .20), LOSA=.55, MENUDO=(4e-3, (.36, .26)))
    taller.sacar("persa_fabrica", armar, (1024, 1024), 4, lugares={"gira_z_rueda": tuple(BASE @ N.RUEDA)}, salida=etnia.carpeta(D),
                 obras=taller.con_obra({"persa_fabrica": obra}, sys.modules[__name__], N, Q, S, F, O, N.ob))
    taller.anotar("edificios/edificio2_etnia5.tscn", LUGARES)
