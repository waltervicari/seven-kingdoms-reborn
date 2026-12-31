"""La fábrica mogola: los mismos lugares que la de todos (arte/edificios/fabrica.py), levantada en arenisca roja y mármol.

La torre lleva un balcón cubierto (jharokha), el alero de losas, la faja del reino y la gran cúpula de bulbo del reino entre cuatro templetes, como el fuerte. Las
chimeneas son dos alminares con anillos de mármol y la boca abierta en un loto; las alas llevan techo bangla de teja; la puerta, un arco de lóbulos.
La rueda, la fragua, el horno y las herramientas son los del neutro. Semillas 1220 a 1229. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import malla  # noqa: E402
import oficio as Q  # noqa: E402
import partes as T  # noqa: E402
import taller  # noqa: E402
from malla import ARRIBA, V, por, uvr  # noqa: E402
from oficio import MARMOL, OSCURA, ROJA, ROSADA, SOLADO, cerca, puesto  # noqa: E402

N = Q.neutro("fabrica", PIEDRA=por(ROJA, .92), PIEDRA_TORRE=ROSADA, PIEDRA_CHIMENEA=ROSADA, CORNISA=(1.0, .56, .47))
import bultos  # noqa: E402
import obra as O  # noqa: E402

en_el_taller, BASE = N.en_el_taller, N.BASE
U0, U1, V0, V1, GR, MURO_Z, PRETIL = N.U0, N.U1, N.V0, N.V1, N.GR, N.MURO_Z, N.PRETIL
TU0, TU1, TV0, TV1 = N.TU0, N.TU1, N.TV0, N.TV1
TX, TY, TW, TD, TZ = (TU0 + TU1) / 2, (TV0 + TV1) / 2, TU1 - TU0, TV1 - TV0, 1.88
ZE, ZO = 1.16, 1.00                                       # hasta dónde llegan las paredes de la fragua y las del carbón
PW, PH = .44, .88                                         # el portal
FI = -.16                                                  # donde termina el ala del carbón
CHO, CHE = N.CHO, N.CHE
LADOS = T.lados(TW, TD, TX, TY)


# ---------- los muros ----------
@en_el_taller
def muro_frente(m):
    """Arenisca entre las dos chimeneas, a los costados de la puerta, con su pie oscuro."""
    a, b = N.SUR.x - .06, CHE[0] - .13
    for x0, x1, vv in ((a, -PW / 2 + .01, N.VENTANAS[:2]), (PW / 2 - .01, b, N.VENTANAS[2:])):
        m.muro((x0, V0, -.02), (1, 0, 0), x1 - x0, MURO_Z + .02, "arenisca", [(x - N.V_W / 2 - x0, N.V_Z + .02, N.V_W, N.V_H + .02) for x in vv], tono=ROJA, fondo=.07)
        Q.zocalo(m, (x0, V0, 0), (1, 0, 0), x1 - x0)
    m.muro((b, V0 + GR, 0), (-1, 0, 0), b - a, MURO_Z, "arenisca", paso=.4, tono=por(ROJA, .72))


@en_el_taller
def muro_oeste(m):
    """El costado del horno, y la pared del ala, que sube más."""
    m.muro((U0, V1, -.02), (0, -1, 0), V1 - FI, PRETIL + .02, "arenisca", tono=por(ROJA, .94))
    m.muro((U0, FI, -.02), (0, -1, 0), FI - CHO[1] - .01, MURO_Z + .02, "arenisca", tono=por(ROJA, .94))
    m.muro((U0 + GR, CHO[1] + .01, 0), (0, 1, 0), FI - CHO[1] - .01, MURO_Z, "arenisca", paso=.4, tono=por(ROJA, .72))
    m.muro((U0 - .001, FI, MURO_Z), (1, 0, 0), GR + .04, PRETIL - MURO_Z, "arenisca", tono=ROJA)
    lado = (V((U0, V1, 0)), V((0, -1, 0)), V1 - FI)
    for i in range(2):
        Q.recuadro(m, lado, .06 + .47 * i, .47 + .47 * i, .62, .98)
    Q.zocalo(m, (U0, V1, 0), (0, -1, 0), V1 - CHO[1] - .20, sin=[(V1 - N.HORNO[1] - N.L_HORNO - .02, V1 - N.HORNO[1] + .02)])


@en_el_taller
def muros_de_atras(m):
    """El este y el norte: el patio, la pared de la fragua y la del carbón, con sus nichos y ventanas."""
    y = CHE[1] + .01
    m.muro((U1, y, -.02), (0, 1, 0), .15 - y, MURO_Z + .02, "arenisca", tono=ROJA)
    m.muro((U1 - GR, .15, 0), (0, -1, 0), .15 - y, MURO_Z, "arenisca", paso=.4, tono=por(ROJA, .72))
    Q.zocalo(m, (U1, y, 0), (0, 1, 0), V1 - y)
    Q.zocalo(m, (U1, V1, 0), (-1, 0, 0), U1 - U0)
    norte = (V((U1, V1, 0)), V((-1, 0, 0)), U1 - U0)
    m.muro((TU1, V1, -.02), (-1, 0, 0), TW, 1.36, "arenisca", tono=ROJA)
    a = U1 - TU1
    for x in (.20, .59):
        Q.nicho(m, norte, x, .28, .84, .22)
    for x in (a + TW * .5, U1 - U0 - .34):
        Q.nicho(m, norte, x, .28, .84, .26)
    este = (V((U1, y, 0)), V((0, 1, 0)), V1 - y)
    for x in (.34, .62, V1 - y - .52, V1 - y - .18):
        Q.nicho(m, este, x, .24, .64, .17)


@en_el_taller
def cornisa(m):
    """Las losas que tapan los muros, con el canto de mármol para el lado de afuera."""
    y = CHE[1] + .01
    for a, b, z in (((U0 + GR / 2, V1), (U0 + GR / 2, FI), PRETIL), ((U0 + GR / 2, FI), (U0 + GR / 2, CHO[1] + .01), MURO_Z), ((U1 - GR / 2, y), (U1 - GR / 2, .15), MURO_Z)):
        Q.borde(m, a, b, GR, z)
    for a, b in ((N.SUR.x - .06, -PW / 2), (PW / 2, CHE[0] - .13)):
        Q.borde(m, (a, V0 + GR / 2), (b, V0 + GR / 2), GR, MURO_Z)


@en_el_taller
def ventanas(m):
    """Las cuatro del frente: arco de lóbulos con marco de mármol, y el tizne arriba."""
    lado = (V((0, V0, 0)), V((1, 0, 0)), 1)
    for x in N.VENTANAS:
        Q.ventana(m, lado, x - N.V_W / 2, N.V_Z, N.V_W, N.V_H + .02)
        m.mancha((x, V0 - .02, N.V_Z + N.V_H + .06), "hollin", .13, 0, .7)


@en_el_taller
def puerta(m):
    """El portal: arco de lóbulos de mármol, las hojas de madera, el alero y la faja del reino."""
    with puesto(m, 0, V0 - .050):
        Q.portal(m, PW, GR + .06, PH, .29, .52, hondo=.075, fin="tabla", tono_fin=(.80, .50, .34))
        m.viga((0, .070, 0), (0, .070, .50), .018, .014, arriba=(0, -1, 0), reg="tabla", tono=(.45, .30, .20), caps=False)
        for z in (.12, .30):
            m.viga((-.14, .068, z), (.14, .068, z), .012, .026, arriba=(0, -1, 0), reg="hierro", tono=1.0, caps=False, bisel=0)
        m.bloque((0, .01, .012), (.36, .13, .034), "arenisca", .008, tono=MARMOL, sin=("z-",))


# ---------- las chimeneas ----------
def _chimenea(m, c, alto, s0, s1, anillos):
    """Un alminar que echa humo: el pie de ocho lados y la banda del reino, la caña con sus anillos y la boca abierta en un loto de mármol."""
    x, y = c
    tope = alto - .285
    s = lambda z: s0 + (s1 - s0) * min(1, max(0, z / tope))
    n, f = cerca(8, 14), math.pi / 8
    a = 1 / math.cos(math.pi / 8)
    m.torno((x, y, -.02), [((s0 + .035) * a, 0), ((s0 + .035) * a, .055)], n, "arenisca", OSCURA, fase=f)
    m.torno((x, y, .035), [((s0 + .026) * a, 0), ((s0 + .026) * a, .095)], n, "banda", 1.12, fase=f)
    m.torno((x, y, .130), [((s0 + .026) * a, 0), ((s0 + .026) * a, .095)], n, "banda", 1.12, fase=f)
    m.torno((x, y, .220), [((s0 + .026) * a, 0), ((s0 + .036) * a, .010), ((s0 + .036) * a, .030), (s0 - .01, .048)], n, "arenisca", MARMOL, fase=f)
    desde = len(m.P)
    Q.minarete(m, x, y, s, .24, tope, [tope * q for q in anillos])
    N.chorreado(m, desde, c, s1, tope - .20, tope * .30, .80)
    m.torno((x, y, tope - .215), [(s1 + .014, 0), (s1 + .014, .097)], 14, "banda", 1.12)
    m.torno((x, y, tope - .118), [(s1 + .014, 0), (s1 + .014, .097)], 14, "banda", 1.12)
    for z in (tope - .222, tope - .012):
        m.torno((x, y, z), [(s1, -.014), (s1 + .030, -.008), (s1 + .030, .010), (s1, .016)], 14, "arenisca", MARMOL)
    # el balcón de losas y el loto abierto
    desde = len(m.P)
    m.torno((x, y, tope), [(s1, 0), (s1 + .080, .055), (s1 + .085, .075), (s1 + .02, .080)], 14, "arenisca", ROSADA)
    k = 8
    for i in range(k):
        an = 2 * math.pi * i / k
        e, l = V((math.cos(an), math.sin(an), 0)), V((-math.sin(an), math.cos(an), 0))
        r0, r1, w, z0 = s1 - .005, s1 + .070, (s1 + .035) * math.tan(math.pi / k) * 1.06, tope + .078
        p = [(-w * .80, 0, r0), (w * .80, 0, r0), (w, .120, r1 - .012), (w * .55, .180, r1 + .004), (0, .207, r1 + .014), (-w * .55, .180, r1 + .004), (-w, .120, r1 - .012)]
        q = [V((x, y, z0 + z)) + e * r + l * u for u, z, r in p]
        for sg, t in ((1, MARMOL), (-1, por(MARMOL, .45))):
            m.cara([a_ + e * (.012 * sg) for a_ in q], [uvr("arenisca", 2 + u, .30 - z) for u, z, _ in p], e * sg + ARRIBA * (-.3 * sg), t)
        if not malla.BAJO:
            for a_, b_ in zip(q[1:], q[2:] + q[:1]):
                m.cara([a_ + e * .012, b_ + e * .012, b_ - e * .012, a_ - e * .012], [uvr("arenisca", .1, .1)] * 4, (a_ + b_) / 2 - (q[0] + q[3]) / 2, por(MARMOL, .8))
    m.torno((x, y, alto - .09), [(s1 + .02, 0), (.001, .001)], 12, "hueco", (.5, .5, .5))
    N.tizne(m, desde, (x, y, alto + .03), s1 + .10, .88, .55)


@en_el_taller
def chimenea_oeste(m):
    _chimenea(m, CHO, 2.72, .205, .150, (.30, .56, .78))


@en_el_taller
def chimenea_este(m):
    _chimenea(m, CHE, 2.28, .212, .162, (.36, .70))


# ---------- la torre ----------
@en_el_taller
def torre(m):
    """El cuerpo de arenisca: lisa abajo, donde se recorta la rueda, y arriba el balcón al frente y una ventana por lado, entre líneas de mármol."""
    m.muro((TU0, TV0, 0), (1, 0, 0), TW, TZ, "arenisca", paso=.24, tono=ROJA)
    for q, L in (("este", TD), ("norte", TW), ("oeste", TD)):
        Q.muros(m, TW, TD, .90, TZ, ROJA, "".join(k for k, n in zip("seno", ("sur", "este", "norte", "oeste")) if n != q), TX, TY, **{q: [(L / 2 - .06, .58, .12, .28)]})
    for i, lado in enumerate(LADOS):
        L = lado[2]
        if i:
            Q.ventana(m, lado, L / 2 - .06, 1.48, .12, .28)
            Q.recuadro(m, lado, L / 2 - .15, L / 2 + .15, 1.42, 1.80)
        o, d, _ = lado
        m.bloque(o + d * L / 2 + d.cross(ARRIBA) * .008 + ARRIBA * 1.365, (L + .05, .044, .040), "arenisca", cerca(.006, 0), Q.giro_de(d), tono=MARMOL, sin=("y+",))
    T.balcon(m, LADOS[0], TW * .36, 1.47, .34, .30, .13, tela="alfombra", tono=ROSADA)
    m.mancha((TU0 + .25, TV0, .95), "hollin", .34, 0, .65)
    m.mancha((TU1 - .10, TV0, 1.05), "hollin", .30, 0, .75)


@en_el_taller
def armazon_del_techo(m):
    """El alero de losas sobre sus ménsulas y la azotea con la faja del reino."""
    T.alero_piedra(m, TW, TD, TZ - .010, .095, .045, "seno", TX, TY, tono=ROSADA, mensulas=.16)
    T.pretil(m, TW, TD, TZ, .115, "seno", TX, TY, tono=MARMOL, piso=SOLADO, pomos=False)


@en_el_taller
def techo_grande(m):
    """Lo que se reconoce de lejos: la gran cúpula de bulbo del reino, sobre su tambor de mármol, y los cuatro templetes de las esquinas."""
    m.torno((TX, TY, TZ), [(.285, 0), (.285, .030), (.255, .040), (.250, .135), (.275, .150)], cerca(20, 14), "arenisca", ROSADA)
    Q.cupula(m, (TX, TY, TZ + .155), .275, 12, 1.30)
    for i in (-1, 1):
        for j in (-1, 1):
            Q.templete(m, (TX + i * (TW / 2 - .045), TY + j * (TD / 2 - .045), TZ + .105), .052, .100, 4)


# ---------- las alas ----------
@en_el_taller
def ala_oeste(m):
    """El galpón del carbón y la arcilla: su frente al patio, con el arco."""
    a, b = U0 + GR, TU0
    lado = (V((a, FI, 0)), V((1, 0, 0)), b - a)
    m.muro(*lado, 1.22, "arenisca", [(.17, 0, .30, .68)], tono=por(ROJA, .88), fondo=.09)
    T.arco(m, lado, .17, 0, .30, .68, .034, "arenisca", MARMOL, .012, umbral=False)


@en_el_taller
def techo_oeste(m):
    """El bangla de teja: cumbrera y aleros arqueados."""
    x, y = (U0 + GR * .4 + TU0) / 2, (FI + V1) / 2
    t = T.dos_aguas(m, TU0 - U0 - GR * .4, V1 - FI - .06, ZO + .03, .95, "y", .10, .15, .0, .05, cx=x, cy=y, remates=2)
    m.muro((TU0, V1 - .004, -.02), (-1, 0, 0), TU0 - U0, 1.5, "arenisca", tono=ROJA, corte=lambda u: max(PRETIL if u > TU0 - U0 - GR else 0, min(1.46, t.alto(TU0 - u, V1 - .02) + .03)) + .02)


@en_el_taller
def ala_este(m):
    """La fragua, ahumada, y sus paredes de afuera, que suben hasta el techo arqueado."""
    x, w, d = (TU1 + U1) / 2, U1 - TU1, V1 - .15
    t = T.dos_aguas(m, w - .02, d, ZE, .80, "x", .10, .15, .07, .05, cx=x, cy=(.15 + V1) / 2, remates=2)
    T.muros(m, w, d, -.02, t.alto, ROJA, cx=x, cy=(.15 + V1) / 2, reg="arenisca", sin="so")
    m.muro((TU1, .15, 0), (1, 0, 0), w, ZE + .02, "arenisca", paso=.22, tono=por(ROJA, .88))
    m.mancha((TU1 + .44, .15, 1.0), "hollin", .34, 0, .95)


# ---------- lo de afuera ----------
@en_el_taller
def alero(m, x):
    """Una losa de arenisca con el canto de mármol sobre dos columnas de loto."""
    z, y0, y1, w = .385, V0 - .285, V0, .47
    for s in (-1, 1):
        T.columna(m, (x + s * .165, y0 + .060, 0), z, .032, tono=ROSADA)
    m.bloque((x, y0 + .060, z + .012), (w - .05, .060, .034), "arenisca", .006, tono=ROSADA)
    m.bloque((x, (y0 + y1) / 2, z + .052), (w, y1 - y0, .044), "arenisca", .008, 0, (-.06, 0), por(ROSADA, 1.05), sin=("y+",))
    m.bloque((x, y0 - .004, z + .044), (w + .014, .018, .026), "arenisca", 0, tono=MARMOL)
    for s in (-1, 1):
        m.bloque((x + s * (w / 2 + .002), (y0 + y1) / 2, z + .054), (.016, y1 - y0, .026), "arenisca", 0, 0, (-.06, 0), tono=MARMOL)


@en_el_taller
def mastiles(m):
    """Los dos palos pintados, con su punta de hierro."""
    for x, y, a, b in ((U0 + GR + .045, V1 - .16, 1.05, 2.15), (TU1 + .235, V1 - .07, ZE, 2.72)):
        m.tubo((x, y, a), (x + .010, y, b), .024, .017, 7, tono=.95, segs=2, combado=.006, x=1.0)
        m.torno((x + .010, y, b - .006), [(.017, 0), (.026, .012), (.020, .030), (.001, .075)], 7, "hierro", 1.4)


@en_el_taller
def cantaros(m):
    """El agua de templar, en cántaros de barro, donde el neutro pone los barriles."""
    T.cantaro(m, (.225, -1.245, 0), .080)
    T.cantaro(m, (-.62, -1.25, 0), .070)
    T.cantaro(m, (-.475, -1.295, 0), .055)


ENTERAS = (*N.ENTERAS, "cantaro", "columna", "cupula", "remate")
LUGARES = {}


def armar():
    m = Q.Arenisca(1220)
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
    ala_este(m); van("ala este")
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
    cantaros(m)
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
    return {"mogola_fabrica": m, "gira_z_rueda": g}


def ajustar(ed, comun):
    """Con el daño, a las chimeneas se les caen pétalos del loto; los tambores de la caña y lo negro de adentro quedan."""
    comun(ed)
    for p in ed.piezas:
        if p.parte and p.parte[0].startswith("chimenea") and (p.junta or abs(p.n.z) > .8):
            p.dano = 9.0
    ed.dano_en_orden()


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/fabrica_obra.py", juntas=(*ENTERAS, "arco", "torneado"), partes={"cantaros": (.880, .930), "loza": (.880, .930)},
                    SIN_REVES=("piso_del_patio", "al_pie", "horno", "carbon", "techo_este", "chimenea_oeste", "chimenea_este", "armazon_del_techo", "alero", "techo_oeste", "cornisa", "ala_este"),
                    SIN_REVES_LEJOS=("chimenea_oeste", "chimenea_este", "torre", "cornisa", "puerta", "techo_grande", "techo_oeste"), TROZO=(.32, .20), LOSA=.55, MENUDO=(6e-3, (.36, .26)), ajustar=ajustar)
    taller.sacar("mogola_fabrica", armar, (1024, 1024), 4, lugares={"gira_z_rueda": tuple(BASE @ N.RUEDA)}, salida=etnia.carpeta(D),
                 obras=taller.con_obra({"mogola_fabrica": obra}, sys.modules[__name__], N, Q, T, O, N.ob))
    taller.anotar("edificios/edificio2_etnia9.tscn", LUGARES)
