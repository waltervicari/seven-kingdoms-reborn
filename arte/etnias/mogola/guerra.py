"""La fábrica de guerra mogola: los mismos lugares que la de todos (arte/edificios/guerra.py), levantada en arenisca roja y mármol.

Las cuatro torres siguen siendo hornos, con su jaula y su fuego, y arriba son alminares de arenisca con anillos de mármol, el balcón de losas, el cuello del reino y
la cúpula de gajos blanca. El cuerpo es un pabellón de Fatehpur Sikri: la nave con su alero, el piso alto de arcos bajo un techo bangla y, donde el neutro pone la
casilla, un templete con la cúpula del reino entre dos colmillos de elefante. Semillas 1250 a 1259. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import oficio as Q  # noqa: E402
import partes as T  # noqa: E402
import taller  # noqa: E402
from malla import ARRIBA, V, por, uvr  # noqa: E402
from oficio import MARMOL, OSCURA, ROJA, ROSADA, SOLADO, cerca, puesto  # noqa: E402

N = Q.neutro("guerra", ZOCALO=por(OSCURA, 1.15))
import obra as O  # noqa: E402

en_el_cuerpo, en_la_torre, BASE, TORRES, alturas = N.en_el_cuerpo, N.en_la_torre, N.BASE, N.TORRES, N.alturas
AN, V0, V1, ZN = N.AN, N.V0, N.V1, .90
AN2, W0, W1, ZW, ZR = N.AN2, N.W0, N.W1, 1.54, N.ZR
CU, CY = N.CU, .18


# ---------- las torres ----------
@en_la_torre
def polleras(m, r, h):
    """La caña de arenisca con sus anillos de mármol, sobre un loto que tapa la jaula."""
    z0, z1, z2, _ = alturas(h)
    cu = r * .62
    m.torno((0, 0, z0 - .030), [(r * .80, 0), (r * 1.22, .012), (r * 1.24, .034), (r * 1.06, .075)], 18, "arenisca", MARMOL)
    ancho = lambda z: r * 1.02 + (cu * 1.04 - r * 1.02) * ((z - z0) / (z2 - z0)) ** .75
    Q.minarete(m, 0, 0, ancho, z0 + .035, z2, [z1 + .03, z1 + (z2 - z1) * .55], ROJA, 12, .30)
    m.torno((0, 0, z2 - .075), [(cu * 1.05, 0), (r * 1.06, .050), (r * 1.10, .054), (r * 1.10, .070), (cu, .078)], 16, "arenisca", ROSADA)


@en_la_torre
def anillo(m, r, h):
    """El cuello del reino entre dos molduras de mármol, con la ventana en arco del lado de la cámara."""
    _, _, z0, z1 = alturas(h)
    cu, k = r * .64, max(2, round((z1 - z0) / .13))
    for i in range(k):
        m.torno((0, 0, z0 + (z1 - z0) * i / k), [(cu, 0), (cu, (z1 - z0) / k)], 16, "banda", 1.10)
    for z in (z0 + .010, z1 - .010):
        m.torno((0, 0, z), [(cu - .01, -.014), (cu + .022, -.008), (cu + .022, .010), (cu - .01, .018)], 16, "arenisca", MARMOL)
    a = N.AL_SUR + .30
    d, n, w, al = N.rueda(a + math.pi / 2), N.rueda(a), cu * .66, (z1 - z0) * .62
    o = n * (cu + .006) - d * (w / 2)
    m.cara([o + d * (w * x) + ARRIBA * (z0 + .05 + al * z) for x, z in ((0, 0), (1, 0), (1, 1), (0, 1))], [uvr("hueco", .1, .05)] * 4, n)
    T.arco(m, (o, d, w), 0, z0 + .05, w, al, .020, "arenisca", MARMOL, .012, lobulos=2)


@en_la_torre
def cucurucho(m, r, h):
    """El alero de losas y la cúpula de gajos, de mármol, con su punta."""
    z, R = alturas(h)[3], r * .80
    m.torno((0, 0, z), [(R * .75, -.004), (R * 1.30, -.030), (R * 1.30, -.014), (R * .95, .026), (R * .90, .050)], cerca(18, 22), "arenisca", ROSADA)
    al = h - z - .05
    Q.bulbo(m, V((0, 0, z + .045)), R, 10, por(MARMOL, .94), al * 1.36 / R / 1.2, "arenisca")
    T.remate(m, (0, 0, z + .045 + al * 1.09), .13, MARMOL)
    m.mancha((0, 0, h), "hollin", .13, 0, .6)


# ---------- el cuerpo ----------
@en_el_cuerpo
def zocalo(m):
    for q, (o, d, L) in zip("seno", O.lados(2 * AN, V1 - V0, 0, (V0 + V1) / 2)):
        Q.zocalo(m, o, d, L, .15, .035)


@en_el_cuerpo
def nave(m):
    """La planta baja: arenisca con ventanas de lóbulos y paños marcados con mármol."""
    y, d = (V0 + V1) / 2, V1 - V0
    sur, este, norte = [(x, .52, .13, .22) for x in (.80, .99)], [(x, .52, .13, .22) for x in (.24, .50)], []
    Q.muros(m, 2 * AN, d, -.02, ZN, ROJA, "", 0, y, sur=sur, este=este)
    L = T.lados(2 * AN, d, 0, y)
    for lado, xs in ((L[0], (.80, .99)), (L[1], (.24, .50))):
        for x in xs:
            Q.ventana(m, lado, x, .50, .13, .22)
    for x in (.22, .585, .95):
        Q.nicho(m, L[2], x, .24, .72, .22)
    for x in (.24, .64):
        Q.nicho(m, L[3], x, .24, .72, .22)
    m.mancha((.35, V0, .45), "hollin", .22, 0, .6)


@en_el_cuerpo
def techo_nave(m):
    """El alero de losas de la nave y su azotea, con la faja del reino."""
    y, d = (V0 + V1) / 2, V1 - V0
    T.alero_piedra(m, 2 * AN, d, ZN - .010, .085, .040, "seno", 0, y, tono=ROSADA, mensulas=.17)
    T.pretil(m, 2 * AN, d, ZN, .080, "seno", 0, y, tono=MARMOL, piso=SOLADO, pomos=True)


@en_el_cuerpo
def piso_alto(m):
    """El piso alto y sus dos hastiales, que suben hasta el techo arqueado."""
    y, d = (W0 + W1) / 2, W1 - W0
    TECHO["t"] = t = T.dos_aguas(m, 2 * AN2, d, ZW, (ZR - ZW) / (d / 2) * .92, "x", .13, .22, .055, .055, cx=0, cy=y, remates=0)
    T.muros(m, 2 * AN2, d, ZN - .02, t.alto, ROJA, cy=y, reg="arenisca")
    L = T.lados(2 * AN2, d, 0, y)
    for x in (.20, .50, .80):
        Q.nicho(m, L[2], x, 1.05, 1.40, .18)
    Q.nicho(m, L[3], d / 2, 1.05, 1.50, .20)
    for lado in L[1::2]:
        o, dr, l = lado
        m.bloque(o + dr * l / 2 + dr.cross(ARRIBA) * .006 + ARRIBA * (ZW + .02), (l + .02, .034, .028), "arenisca", 0, Q.giro_de(dr), tono=MARMOL, sin=("y+",))


TECHO = {}


@en_el_cuerpo
def ventana_larga(m):
    """La del piso alto: tres arcos de lóbulos con la tela del reino detrás."""
    a, w, z0, al = -.45, .25, .985, .37
    lado = (V((a, W0, 0)), V((1, 0, 0)), w * 3)
    m.cara([V((a + x, W0 - .004, z)) for x, z in ((0, z0), (w * 3, z0), (w * 3, z0 + al), (0, z0 + al))], [uvr("manto", *p) for p in ((.2, .5), (.95, .5), (.95, .17), (.2, .17))], (0, -1, 0), Q.REINO)
    for i in range(3):
        T.arco(m, lado, w * i + .028, z0, w - .056, al - .02, .028, "arenisca", MARMOL if i == 1 else por(MARMOL, .97), .020, lobulos=3)


@en_el_cuerpo
def techo_alto(m):
    """Los remates de las puntas de la cumbrera."""
    y = (W0 + W1) / 2
    for s in (-1, 1):
        x = s * (AN2 - .06)
        T.remate(m, (x, y, TECHO["t"].alto(x, y) + .075), .13, MARMOL)


@en_el_cuerpo
def casita_este(m):
    """El balcón cubierto del costado, por donde se suben las piezas."""
    T.balcon(m, T.lados(2 * AN2, W1 - W0, 0, (W0 + W1) / 2)[1], (W1 - W0) / 2, 1.10, .28, .32, .15, tela="alfombra", tono=ROSADA)


@en_el_cuerpo
def casilla(m):
    """El templete de la cumbrera, con la cúpula del reino: el pie de arenisca, las cuatro columnas, el alero y el bulbo."""
    z, a = ZR - .02, .33
    m.bloque((CU, CY, z - .10), (a + .04, a + .04, .34), "arenisca", .008, tono=ROJA, sin=("z-",))
    m.bloque((CU, CY, z + .075), (a + .075, a + .075, .026), "arenisca", .006, tono=MARMOL)
    z += .088
    for i in (-1, 1):
        for j in (-1, 1):
            T.columna(m, (CU + i * a * .42, CY + j * a * .42, z), .24, .019, tono=ROSADA)
    z += .24
    m.bloque((CU, CY, z + .016), (a + .01, a + .01, .036), "arenisca", .004, tono=ROSADA)
    T.alero_piedra(m, a + .01, a + .01, z + .036, .075, .036, "seno", CU, CY, tono=ROSADA, mensulas=0)
    m.torno((CU, CY, z + .034), [(a * .52, 0), (a * .52, .040), (a * .44, .042)], 16, "arenisca", ROSADA)
    Q.cupula(m, (CU, CY, z + .076), a * .52, 10)


@en_el_cuerpo
def cuernos(m):
    """Dos colmillos del reino con anillos de mármol, donde el neutro lleva los cuernos: el ejército mogol se movía con elefantes."""
    k = cerca(10, 6)
    for s in (-1, 1):
        o = V((CU + s * .19, CY - .06, ZR + .03))
        en = lambda t: o + V((s * (.40 * math.sin(t * 1.9) ** 1.0 * (1 - .15 * t)), -.05 * math.sin(math.pi * t), .10 * t + .82 * t ** 1.7))
        r = lambda t: .064 * (1 - t) ** .55 + .006
        N.rama(m, [en(i / k) for i in range(k + 1)], [r(i / k) for i in range(k + 1)], 1.0, "viga", 1.05, 9, .0)
        for t in (.0, .26, .50):
            d = (en(t + .03) - en(t)).normalized()
            m.torno(en(t), [(r(t) - .004, -.018), (r(t) + .014, -.012), (r(t) + .014, .012), (r(t) - .004, .018)], 9, "arenisca", MARMOL, giro=d.to_track_quat("Z", "Y").to_matrix())


# ---------- el portón ----------
@en_el_cuerpo
def porche(m):
    """El portal de las máquinas: el arco de lóbulos de mármol, el alero y la faja del reino."""
    with puesto(m, N.PU, N.P0 - .035):
        Q.portal(m, .80, V0 - N.P0 + .055, 1.02, .58, .74, hondo=.14, lobulos=5, marco=.048, banda=.095)
        lado = (V((-.40, 0, 0)), V((1, 0, 0)), .80)
        for x in (.030, .770):
            Q.filete(m, lado, [(x, .02), (x, .95)], .014)
        for s in (-1, 1):
            m.bloque((s * .35, .012, .07), (.105, .075, .18), "arenisca", .010, tono=OSCURA, sin=("z-", "y+"))


@en_el_cuerpo
def porton(m):
    """Las hojas de madera con su faja de hierro."""
    a, b = V((N.PU - .285, N.P0 + .020, 0)), V((N.PU + .285, N.P0 + .020, 0))
    O.hojas_porton(m, a, b, V((0, -1, 0)), .73, .735, 0, .10, (.74, .46, .32), None, (.40, .135))


@Q.pieza
def cantaros(m):
    """Lo que se está usando: cántaros junto a la torre del oeste, donde el neutro pone los toneles."""
    T.cantaro(m, (-.93, -.70, 0), .078)
    T.cantaro(m, (-1.09, -.62, 0), .066)


ENTERAS = (*getattr(N, "ENTERAS", ()), "cantaro", "columna", "cupula", "remate", "rama")
LUGARES = {}


def armar():
    m = Q.Arenisca(1250)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    N.ob.barril = lambda *a, **k: None                        # los dos toneles son cántaros
    for cual in TORRES:
        N.pie_de_torre(m, cual)
        N.jaula(m, cual)
        polleras(m, cual)
        anillo(m, cual)
        cucurucho(m, cual); van("torre " + cual)
    zocalo(m)
    nave(m)
    piso_alto(m); van("muros y techo alto")
    techo_nave(m)
    techo_alto(m); van("techo de la nave")
    ventana_larga(m)
    casita_este(m); van("ventana y balcón")
    casilla(m); van("casilla")
    cuernos(m); van("cuernos")
    porche(m)
    porton(m); van("porche y portón")
    N.carbonera(m)
    N.ruedas(m)
    N.taller_al_frente(m)
    cantaros(m)
    N.al_pie(m); van("afuera")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 4, .010)
    for cual, (x, y, r, h) in TORRES.items():
        LUGARES[f"Fuego_{cual}"] = BASE @ V((x, y, .15)) - V((0, r * .45, 0))
        LUGARES[f"Luz_{cual}" if h < 2.5 else f"Humo_{cual}"] = BASE @ V((x, y, .40 if h < 2.5 else h))
    return {"mogola_guerra": m}


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/guerra_obra.py", juntas=(*ENTERAS, "arco", "torneado"), partes={"cantaros": (.870, .930)}, TROZO=(.32, .20), LOSA=.55, MENUDO=3.2e-3, DURA=3.5,
                   SIN_REVES=("jaula", "zocalo", "cucurucho", "techo_nave", "casita_este", "casilla"), SIN_REVES_LEJOS=("polleras", "cucurucho", "jaula", "piso_alto", "porche"))
    taller.sacar("mogola_guerra", armar, (1024, 1024), 4, salida=etnia.carpeta(D),
                 obras=taller.con_obra({"mogola_guerra": obra}, sys.modules[__name__], N, Q, T, O, N.ob))
    taller.anotar("edificios/edificio8_etnia9.tscn", LUGARES)
