"""La posada mogola: los mismos lugares que la de todos (arte/edificios/posada.py), hecha una casa grande de Agra.

La casa alta es de arenisca roja con filetes de mármol: abajo el portal de lóbulos, arriba el balcón cerrado que cuelga sobre la calle con la tela del reino, las tres
ventanas del costado encendidas y el techo arqueado de tejas con los bordes a la cal. La chimenea termina en un templete chico. La terraza se abre en arcos de lóbulos,
con barandas del reino y de piedra calada, y las bolas blancas son bulbos de mármol. Semillas 1270 a 1279. GPL-3.0-or-later. Parte de 7k-moderno.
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
from malla import ARRIBA, V, alto_reg, por, uvr  # noqa: E402
from oficio import MARMOL, OSCURA, ROJA, ROSADA, SOLADO, cerca, puesto  # noqa: E402

N = Q.neutro("posada")
import obra as O  # noqa: E402

aca, BASE, CU, CV, W, D_, PB, W2, D2, ZR = N.en_la_posada, N.BASE, N.CU, N.CV, N.W, N.D, N.PB, N.W2, N.D2, N.ZR
TU0, TU1, TV0, TV1, TZ, SUBE, ALZA, PASO, PIL = N.TU0, N.TU1, N.TV0, N.TV1, N.TZ, N.SUBE, N.ALZA, N.PASO, N.PIL
FRENTE = -.665                                   # la cara del portal
LUZ, ADENTRO = N.LUZ, N.ADENTRO
WB, DB = W + .10, D_ + .10                       # la planta baja
TECHO = {}


# ---------- la casa ----------
@aca
def muros_bajos(m):
    """La planta baja: arenisca con nichos fileteados, el pie oscuro y el alero de losas que la separa de la de arriba."""
    Q.muros(m, WB, DB, -.02, PB, ROJA, cx=CU, cy=CV, sur=[(WB / 2 - .19, 0, .38, .62)])
    for q, lado in zip("seno", T.lados(WB, DB, CU, CV)):
        o, d, L = lado
        if q != "e":
            Q.zocalo(m, o, d, L, .12, .026, sin=[(L / 2 - .30, L / 2 + .30)] if q == "s" else ())
        if q in "no":
            for x in (.20, .5, .80):
                Q.nicho(m, lado, L * x, .20, .68, .20)
    for x in (.125, WB - .125):
        Q.nicho(m, T.lados(WB, DB, CU, CV)[0], x, .20, .66, .13)
    T.alero_piedra(m, WB, DB, PB + .012, .070, .034, "sno", CU, CV, tono=ROSADA, mensulas=.15)
    m.bloque((CU, CV, PB + .020), (WB + .01, DB + .01, .036), "arenisca", .006, tono=MARMOL)


@aca
def portal(m):
    """El portal de lóbulos, encendido por dentro, con las dos hojas abiertas."""
    with puesto(m, CU, FRENTE):
        Q.portal(m, .58, .16, .98, .36, .58, hondo=.112, fin="arenisca", tono_fin=por(ADENTRO, 1.1), lobulos=4, marco=.040, banda=.080)
        for s in (-1, 1):
            with puesto(m, s * .182, -.012, 0, 90 + s * 22):
                m.bloque((-.085, 0, .215), (.165, .022, .40), "tabla", cerca(.004, 0), tono=(.86, .52, .36), sin=("z-",))
                for z in (.12, .33) if cerca(1, 0) else ():
                    m.bloque((-.085, 0, z), (.150, .030, .026), "bronce", 0, tono=(1.3, 1.1, .8))
        for i in range(2):
            m.bloque((0, -.040 - .035 * i, .040 - .024 * i), (.46 + .08 * i, .12, .030), "arenisca", .006, tono=por(MARMOL, .88), sin=("z-",))


@aca
def muros_altos(m):
    """El piso alto y sus dos hastiales, que suben hasta el techo arqueado."""
    zb, z1 = 1.60, 1.42
    TECHO["t"] = t = T.dos_aguas(m, W2, D2, zb, (ZR - zb) / (W2 / 2) * .90, "y", .12, .22, .11, .13, cal=True, cx=CU, cy=CV, remates=0)
    Q.muros(m, W2, D2, PB, z1, ROJA, cx=CU, cy=CV)
    T.muros(m, W2, D2, z1, t.alto, ROJA, cx=CU, cy=CV, reg="arenisca")
    L = T.lados(W2, D2, CU, CV)
    for q, (o, d, l) in enumerate(L):
        m.bloque(o + d * l / 2 + d.cross(ARRIBA) * .005 + ARRIBA * z1, (l + .02, .034, .026), "arenisca", 0, Q.giro_de(d), tono=MARMOL, sin=("y+",))
    for x in (.115, W2 - .115):
        Q.nicho(m, L[0], x, .98, 1.34, .13)
    for x in (.20, .46, .72):
        Q.nicho(m, L[2], x, .98, 1.34, .17)
    for x in (.17, .39, .61, .83):
        Q.nicho(m, L[3], x, .98, 1.34, .15)
    Q.nicho(m, L[2], W2 / 2, 1.50, 1.88, .22)
    for y in (CV - D2 / 2 - .05, CV + D2 / 2 + .05):
        T.remate(m, (CU, y, t.alto(CU, y) + .080), .13, MARMOL, "revoque")


@aca
def balcon(m):
    """El balcón cerrado que cuelga sobre la calle, donde el neutro tiene la ventana grande."""
    lado = T.lados(W2, D2, CU, CV)[0]
    T.balcon(m, lado, W2 / 2, 1.17, .40, .42, .15, tela="alfombra", tono=ROSADA)
    o, d, _ = lado
    n = d.cross(ARRIBA)
    for i in (-1, 1):                                       # la luz de adentro, detrás de los arcos
        c = o + d * (W2 / 2 + i * .095) + n * .153
        m.cara([c + d * a + ARRIBA * (1.17 + z) for a, z in ((-.083, .144), (.083, .144), (.083, .395), (-.083, .395))], [uvr("lona", *p) for p in ((.3, .4), (.45, .4), (.45, .2), (.3, .2))], n, LUZ)


@aca
def ventanas(m):
    """Las tres del costado, con arco de lóbulos de mármol y la luz de adentro."""
    lado = T.lados(W2, D2, CU, CV)[1]
    o, d, L = lado
    n = d.cross(ARRIBA)
    for x in (.21, .50, .79):
        a = o + d * (L * x) + n * .004
        m.cara([a + d * b + ARRIBA * z for b, z in ((-.075, .985), (.075, .985), (.075, 1.32), (-.075, 1.32))], [uvr("lona", *p) for p in ((.3, .5), (.45, .5), (.45, .16), (.3, .16))], n, LUZ)
        m.viga(a + n * .006 + ARRIBA * .99, a + n * .006 + ARRIBA * 1.31, .012, .010, arriba=n, reg="tabla", tono=(.42, .28, .2), bisel=0, caps=False)
        T.arco(m, lado, L * x - .075, .985, .15, .335, .030, "arenisca", MARMOL, .020, lobulos=3)


@aca
def chimenea(m):
    """Cuadrada, de arenisca, con la banda del reino y un templete chico arriba, por donde sale el humo. Devuelve la boca."""
    u, v, a = CU + .235, CV + .27, .23
    for z0, z1 in ((1.62, 1.92), (1.92, 2.16)):
        m.bloque((u, v, (z0 + z1) / 2), (a, a, z1 - z0), "arenisca", .006, tono=por(ROJA, m.r.uniform(.95, 1.05)), sin=("z-", "z+"))
    m.bloque((u, v, 2.275), (a, a, .23), "arenisca", 0, tono=ROJA, sin=("z-", "z+"))
    Q.faja(m, a, a, 2.170, 2.380, u, v, .008)
    for z in (2.160, 2.392):
        m.bloque((u, v, z), (a + .045, a + .045, .026), "arenisca", .006, tono=MARMOL)
    m.bloque((u, v, 2.46), (.10, .10, .13), "piedra", 0, tono=(.16, .13, .11), sin=("z-", "z+"))
    for i in (-1, 1):
        for j in (-1, 1):
            T.columna(m, (u + i * .085, v + j * .085, 2.404), .115, .015, tono=ROSADA)
    m.bloque((u, v, 2.532), (a, a, .028), "arenisca", .004, tono=ROSADA)
    T.alero_piedra(m, a, a, 2.546, .050, .026, "seno", u, v, tono=ROSADA, mensulas=0)
    Q.cupula(m, (u, v, 2.552), .092, 8, reg="arenisca", tono=MARMOL)
    m.mancha((u, v, 2.50), "hollin", .13, 0, .8)
    return m.M @ V((u, v, 2.70))


# ---------- la terraza ----------
@aca
def arcadas(m):
    """La galería de abajo: un arco de lóbulos al sur y otro al este, con la luz de adentro; el resto, pared."""
    z0, z1 = 3 * ALZA - .01, TZ - .03
    H, w, c = z1 - z0, TU1 - TU0, SUBE[0] - TV0
    sur, este = (V((TU0, TV0, z0)), V((1, 0, 0)), w), (V((TU1, TV0, z0)), V((0, 1, 0)), c)
    for lado, x, a, h, k in ((sur, .185, .40, .345, 5), (este, .110, .22, .325, 3)):
        m.muro(*lado, H, "arenisca", [(x, 0, a, h)], tono=ROJA, paso=.2, fondo=.08, vacio=True)
        T.arco(m, lado, x, 0, a, h, .036, "arenisca", MARMOL, .014, umbral=False, lobulos=k)
    m.cara([V((u, v, z0 + .014)) for u, v in ((TU0, TV0 + .02), (TU1 - .02, TV0 + .02), (TU1 - .02, SUBE[0]), (TU0, SUBE[0]))], [uvr("revoque", *p) for p in ((.1, .4), (.8, .4), (.8, .06), (.1, .06))], ARRIBA, por(ADENTRO, .55))
    m.cara([V((u, SUBE[0], z)) for u, z in ((TU0, z0), (TU1 - .02, z0), (TU1 - .02, z1), (TU0, z1))], [uvr("arenisca", *p) for p in ((.3, .42), (1.0, .42), (1.0, .02), (.3, .02))], V((0, -1, 0)), ADENTRO)
    m.cara([V((TU0 + .002, v, z)) for v, z in ((TV0 + .02, z0), (SUBE[0], z0), (SUBE[0], z1), (TV0 + .02, z1))], [uvr("revoque", *p) for p in ((1.3, .42), (1.7, .42), (1.7, .02), (1.3, .02))], V((1, 0, 0)), por(ADENTRO, .85))
    m.muro(V((TU1, SUBE[1], z0)), V((0, 1, 0)), TV1 - SUBE[1], H, "arenisca", tono=ROJA)
    for a, b in ((-.02, .33), (.33, z1)):
        m.muro(V((TU1, TV1, a)), V((-1, 0, 0)), w, b - a, "arenisca", paso=.3, tono=ROJA)
    lado = (V((TU1, TV1, 0)), V((-1, 0, 0)), w)
    for x in (.18, .39, .60):
        Q.nicho(m, lado, x, .16, .56, .15)


@aca
def solado(m):
    """Sobre el piso del neutro, con el hueco de la subida, las losas claras."""
    c = TU1 - 3 * PASO
    for x0, x1, y0, y1 in ((TU0, c, TV0, TV1), (c, TU1, TV0, SUBE[0]), (c, TU1, SUBE[1], TV1)):
        m.bloque(((x0 + x1) / 2, (y0 + y1) / 2, TZ - .008), (x1 - x0 + .002, y1 - y0, .036), "revoque", 0, tono=por(SOLADO, 1.25))


@aca
def pilares(m):
    """Los dos de las esquinas del este: arenisca y, donde el neutro lleva las bolas, un bulbo de mármol."""
    u = TU1 - PIL / 2 + .02
    for v in (TV0 + PIL / 2 - .02, TV1 - PIL / 2 + .02):
        m.bloque((u, v, TZ + .155), (PIL, PIL, .31), "arenisca", .010, tono=ROJA, sin=("z-",))
        for z in (.045, .295):
            m.bloque((u, v, TZ + z), (PIL + .018, PIL + .018, .020), "arenisca", .004, tono=MARMOL)
        m.bloque((u, v, TZ + .325), (PIL + .045, PIL + .045, .034), "arenisca", .008, tono=ROSADA, sin=("z-",))
        Q.cupula(m, (u, v, TZ + .345), .106, 10, reg="arenisca", tono=MARMOL)


@aca
def barandas(m):
    """Al sur y al norte, la faja del reino entre dos molduras de mármol; al este, piedra calada a los lados de la subida."""
    u0, u1, z0, z1 = TU0 + .02, TU1 - PIL + .02, TZ + .03, TZ + .215
    L, al = u1 - u0, alto_reg("banda") - .003
    for v in (TV0 + .035, TV1 - .035):
        m.bloque(((u0 + u1) / 2, v, (TZ + z1) / 2), (L, .044, z1 - TZ), "arenisca", 0, tono=ROSADA, sin=("z-",))
        for s in (-1, 1):
            q = [V((u, v + s * .025, z)) for u, z in ((u0, z0), (u1, z0), (u1, z1), (u0, z1))]
            m.cara(q, [uvr("banda", *p) for p in ((0, al), (L, al), (L, .002), (0, .002))], (0, s, 0), (1.12, 1.12, 1.12))
        for z, h in ((TZ + .018, .030), (z1 + .012, .034)):
            m.bloque(((u0 + u1) / 2, v, z), (L + .02, .072, h), "arenisca", .006, tono=MARMOL, sin=("z-",))
        for u in (u0 + .01, (u0 + u1) / 2):
            m.bloque((u, v, TZ + .125), (.052, .066, .25), "arenisca", .005, tono=ROJA, sin=("z-",))
            m.torno((u, v, TZ + .248), [(.020, 0), (.030, .014), (.026, .034), (.010, .052), (.001, .072)], 8, "arenisca", MARMOL)
    u = TU1 - .045
    for a, b in ((TV0 + PIL - .02, SUBE[0] - .02), (SUBE[1] + .02, TV1 - PIL + .02)):
        for s in (-1, 1):
            m.cara([V((u + s * .012, y, z)) for y, z in ((a, TZ), (b, TZ), (b, z1), (a, z1))], [uvr("celosia", *p) for p in ((.02, .22), (.02 + b - a, .22), (.02 + b - a, .02), (.02, .02))], (s, 0, 0), (1.1, 1.1, 1.1))
        m.bloque((u, (a + b) / 2, z1 + .012), (.062, b - a + .04, .034), "arenisca", .006, tono=MARMOL)
    for y in (SUBE[0] - .02, SUBE[1] + .02):
        m.bloque((u, y, TZ + .13), (.058, .058, .28), "arenisca", .006, tono=ROJA, sin=("z-",))
        m.torno((u, y, TZ + .268), [(.020, 0), (.032, .014), (.028, .036), (.010, .056), (.001, .076)], 8, "arenisca", MARMOL)


# ---------- los carteles ----------
@aca
def cartel_del_frente(m):
    """La jarra de la posada, en su tabla del reino, sobre el arco de la entrada."""
    t = .16
    b, n = V((0, math.sin(t), math.cos(t))), V((0, -math.cos(t), math.sin(t)))
    N.cartel(m, V((CU, FRENTE - .040, .790)), V((1, 0, 0)), b, n, .47, .205, (1.45, .92, .55))
    for s in (-1, 1):
        m.viga((CU + s * .17, FRENTE + .02, .672), (CU + s * .17, FRENTE - .075, .668), .032, .034, reg="arenisca", tono=ROSADA, bisel=0)


# ---------- lo que invita a entrar ----------
@Q.pieza
def almohadon(m, c, r=.062, reg="manto", tono=1.0):
    """Un almohadón redondo y gordo."""
    m.torno(c, [(r * .7, 0), (r, .014), (r, .030), (r * .7, .044), (.001, .048)], cerca(10, 9), reg, tono)


@Q.pieza
def mesita(m, c, r=.090):
    """La mesa baja de mármol, de ocho lados, con la jarra de cobre y dos cuencos."""
    c = V(c)
    m.torno(c, [(r * .72, 0), (r * .66, .060)], 8, "arenisca", ROSADA)
    m.torno(c + ARRIBA * .058, [(r * .7, 0), (r, .004), (r, .018), (.001, .019)], 8, "arenisca", MARMOL)
    m.torno(c + V((-.02, .015, .076)), [(.014, 0), (.030, .020), (.026, .040), (.009, .056), (.018, .074)], 9, "cobre", (1.25, 1.10, .95))
    for x, y in ((.035, -.02), (.02, .04)):
        m.torno(c + V((x, y, .076)), [(.008, 0), (.018, .016), (.014, .010)], 7, "revoque", T.BARRO)


@aca
def comedor(m):
    """En la terraza se come en el suelo, sobre alfombras del reino, alrededor de dos mesas bajas."""
    z = TZ + .008
    for (x, y), giro, g in (((.155, .19), .25, .4), ((.42, -.155), -.12, 1.9)):
        T.alfombra(m, (x, y, z), .39, .25, giro)
        mesita(m, (x, y, z + .010))
        for i in range(3):
            a = g + 2 * math.pi * i / 3
            almohadon(m, (x + math.cos(a) * .148, y + math.sin(a) * .120, z + .012), .050, "lona", ((1.5, .62, .18), (1.9, 1.7, 1.3), (1.5, .62, .18))[i])
    T.cantaro(m, (.055, .43, z), .058)
    T.cantaro(m, (.20, -.13, 3 * ALZA), .068)
    T.cantaro(m, (.34, -.10, 3 * ALZA), .060)


@aca
def catres(m):
    """Afuera, donde el neutro pone la mesa larga: dos catres de soga para el que llega, uno con su manta."""
    T.catre(m, (-.96, -.92, 0), .40, .20, .11, .05, True)
    T.catre(m, (-.92, -1.17, 0), .40, .20, .11, -.08)


@aca
def cantaros(m):
    """Contra la pared del frente, a los dos lados del portal."""
    T.cantaros(m, -1.03, -.74, 0, .066)
    T.cantaro(m, (-.88, -.76, 0), .060)
    T.cantaro(m, (-.17, -.76, 0), .072)
    T.cantaro(m, (-.05, -.88, 0), .060)


ENTERAS = (*getattr(N, "ENTERAS", ()), "cantaro", "columna", "cupula", "remate", "mesita", "almohadon", "catre")
LUGARES = {}


def armar():
    m = Q.Arenisca(1270)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    muros_bajos(m)
    portal(m); van("planta baja")
    muros_altos(m); van("planta alta y techo")
    balcon(m)
    ventanas(m); van("balcón y ventanas")
    boca = chimenea(m); van("chimenea")
    N.escalones(m, piedra=ROSADA); van("escalones")
    arcadas(m)
    N.piso_terraza(m, borde=MARMOL)
    solado(m); van("terraza")
    pilares(m)
    barandas(m); van("barandas")
    cartel_del_frente(m)
    N.cartel_de_atras(m, marco=(1.45, .92, .55), palos=(1.20, .74, .48)); van("carteles")
    comedor(m)
    catres(m)
    cantaros(m)
    N.palenque(m); van("comedor")
    punta = N.farol(m)
    N.sendero(m, tono=por(ROSADA, 1.05))
    N.al_pie(m); van("suelo")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 5, .012)
    LUGARES.update({"Humo": boca, "Farol": punta, "LuzDeAdentro": BASE @ V((.36, -.20, .46))})
    return {"mogola_posada": m}


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/posada_obra.py", juntas=(*ENTERAS, "arco", "torneado"), es={"portal": "puerta", "muros_altos": "frente_alto", "balcon": "ventana_ataud", "ventanas": "ventanucos",
                   "solado": "piso_terraza", "comedor": "mesas", "catres": "mesa_de_afuera", "cantaros": "toneles"}, TROZO=(.38, .24), LOSA=.62, MENUDO=2.4e-3,
                   SIN_REVES=("sendero", "puerta", "chimenea", "arcadas", "cartel_del_frente", "ventana_ataud", "escalones", "barandas", "pilares", "al_pie", "piso_terraza", "palenque", "balcon", "cartel_de_atras"),
                   SIN_REVES_LEJOS=("muros_bajos", "frente_alto", "techo", "chimenea", "arcadas"))
    taller.sacar("mogola_posada", armar, (1024, 1024), 5, salida=etnia.carpeta(D),
                 obras=taller.con_obra({"mogola_posada": obra}, sys.modules[__name__], N, Q, T, O, N.ob))
    taller.anotar("edificios/edificio3_etnia9.tscn", LUGARES)
