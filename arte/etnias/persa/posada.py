"""La posada persa: los mismos lugares que la de todos (arte/edificios/posada.py), hecha un caravasar.

La casa alta es de barro, con el portal en iwan y sus almenas del reino, el piso alto con ventanas en arco encendidas y, donde el neutro tiene el techo de tablones,
una cúpula grande de turquesa. La chimenea es una torre de viento, con la banda del reino. La terraza se abre abajo en arcos apuntados, los pilares llevan cupulitas
en vez de bolas y arriba se come en el suelo, sobre tapetes. Semillas 1260 a 1269. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import oficio as Q  # noqa: E402
import taller  # noqa: E402
from malla import ARRIBA, V, por, uvr  # noqa: E402
from oficio import ADOBE, CLARO, S, cerca, puesto  # noqa: E402

N = Q.neutro("posada")
import obra as O  # noqa: E402

aca, BASE, CU, CV, W, D_, PB, W2, D2 = N.en_la_posada, N.BASE, N.CU, N.CV, N.W, N.D, N.PB, N.W2, N.D2
TU0, TU1, TV0, TV1, TZ, SUBE, ALZA, PASO, PIL = N.TU0, N.TU1, N.TV0, N.TV1, N.TZ, N.SUBE, N.ALZA, N.PASO, N.PIL
ZT = 1.74                                        # la azotea de la casa
FRENTE = -.665                                   # la cara del portal
CRUDO = (1.04, .94, .82)
LUZ, ADENTRO = N.LUZ, N.ADENTRO


# ---------- la casa ----------
@aca
def muros_bajos(m):
    """La planta baja, en talud, con su hilera de adobes al pie."""
    t = N.TALUD
    v = {"marco": "yeso"}
    S.muros(m, W + 2 * t, D_ + 2 * t, -.02, PB, ADOBE, norte=[("v", .35, .42, .12, .20, v), ("v", .75, .42, .12, .20, v)], oeste=[("v", .35, .42, .12, .20, v), ("v", .82, .42, .12, .20, v)], talud=t, cx=CU, cy=CV, sin="s")
    for q, (o, d, L) in zip("seno", O.lados(W + 2 * t, D_ + 2 * t, CU, CV)):
        if q != "e":
            Q.zocalo(m, o, d, L, .12, .024, sin=[(L / 2 - .31, L / 2 + .31)] if q == "s" else ())
    for q, (o, d, L) in zip("seno", O.lados(W, D_, CU, CV)):
        if q in "no":
            S.cabezas(m, (o, d, L), [L * (i + .5) / cerca(6, 4) for i in range(cerca(6, 4))], PB - .07, .020, .055)
    m.bloque((CU, CV, PB + .004), (W + .05, D_ + .05, .050), "barro", .012, tono=CLARO)


@aca
@N.con_talud
def muro_del_frente(m):
    """La pared del portal, con el paso abierto."""
    o, d, L = O.lados(W, D_, CU, CV)[0]
    m.muro(o - ARRIBA * .02, d, L, PB + .02, "barro", [(L / 2 - .20, 0, .40, .62)], tono=ADOBE, paso=.2, vacio=True)


@aca
def portal(m):
    """El iwan de la entrada, encendido por dentro, con las dos hojas de nogal abiertas."""
    with puesto(m, CU, FRENTE):
        Q.portal(m, .58, .20, 1.00, .36, .57, hondo=.13, fin="barro", tono_fin=por(ADENTRO, 1.05), ribete=.036, almenas=4, alma=.115)
        for s in (-1, 1):
            with puesto(m, s * .182, -.012, 0, 90 + s * 22):
                m.bloque((-.085, 0, .215), (.165, .022, .40), "tabla", cerca(.004, 0), tono=por(S.NOGAL, 1.05), sin=("z-",))
                for z in (.12, .33) if not Q.malla.BAJO else ():
                    m.bloque((-.085, 0, z), (.150, .030, .026), "bronce", 0, tono=(1.2, 1.0, .75))
        for i in range(4):
            m.bloque(((i - 1.5) * .125, -.045, .024), (.120, .16, .052), "adobe", .012, m.r.uniform(-.04, .04), jit=.006, tono=por(CRUDO, m.r.uniform(.80, .95)), sin=("z-",))


@aca
def muros_altos(m):
    """El piso alto, liso, con el friso de rosetas y las almenas del reino en las puntas y al medio de cada lado."""
    v = {"marco": "yeso"}
    S.muros(m, W2, D2, PB, ZT, ADOBE, norte=[("v", x, .34, .12, .24, v) for x in (.22, .58)], oeste=[("v", x, .34, .12, .24, v) for x in (.22, .46, .70)], talud=.012, cx=CU, cy=CV)
    S.friso(m, W2, D2, ZT - .010, .10, CU, CV, .010, tono=1.06)
    S.coronar(m, W2, D2, ZT, .05, .06, CLARO, CU, CV)
    S.piso(m, W2 - .08, D2 - .08, ZT - .025, por(S.PISO, 1.5), CU, CV)
    S.almenas(m, W2, D2, ZT, (3, 3), .060, CU, CV, True, .150, .165)


@aca
def ventanas(m):
    """La grande del frente y las tres del costado: arcos apuntados con la luz de adentro y su borde de rosetas."""
    y = CV - D2 / 2 - .030
    S.pared_arco(m, V((CU - .21, y, 1.075)), V((1, 0, 0)), .42, .535, .21, .25, .44, CLARO, fondo=.028, hs=.50, fin="lona", tono_fin=LUZ, ribete="azulejo", ancho=.036)
    S.muros(m, .42, .05, 1.075, 1.61, CLARO, sin="sn", talud=0, cx=CU, cy=y + .025)
    m.bloque((CU, y + .02, 1.62), (.46, .075, .030), "barro", .008, tono=CLARO, sin=("y+",))
    m.bloque((CU, y + .02, 1.070), (.46, .085, .030), "barro", .008, tono=CLARO, sin=("y+",))
    for x in (-.042, .042):
        m.viga((CU + x, y + .018, 1.09), (CU + x, y + .018, 1.40), .012, .012, arriba=(0, -1, 0), reg="tabla", tono=(.42, .28, .2), bisel=0, caps=False)
    m.viga((CU - .12, y + .018, 1.29), (CU + .12, y + .018, 1.29), .012, .012, arriba=(0, -1, 0), reg="tabla", tono=(.42, .28, .2), bisel=0, caps=False)
    x = CU + W2 / 2 + .026
    for c in (.21, .50, .79):
        yy = CV - D2 / 2 + D2 * c
        S.pared_arco(m, V((x, yy - .115, 1.10)), V((0, 1, 0)), .23, .46, .115, .135, .34, CLARO, fondo=.024, hs=.52, fin="lona", tono_fin=LUZ, ribete="azulejo", ancho=.030)
        S.muros(m, .05, .23, 1.10, 1.56, CLARO, sin="eo", talud=0, cx=x - .025, cy=yy)
        for z in (1.095, 1.565):
            m.bloque((x - .015, yy, z), (.070, .26, .026), "barro", .007, tono=CLARO, sin=("x-",))
        m.viga((x - .018, yy, 1.11), (x - .018, yy, 1.42), .012, .012, arriba=(1, 0, 0), reg="tabla", tono=(.42, .28, .2), bisel=0, caps=False)


@aca
def techo(m):
    """La cúpula grande, de ladrillo vidriado, sobre su base de barro."""
    Q.techo_cupula(m, CU - .035, CV - .125, ZT - .03, .315, .50, .09, .335)


@aca
def chimenea(m):
    """La torre de viento por la que sale el humo de la cocina: la banda del reino, las bocas altas entre pilares de yeso y la tapa. Devuelve la boca."""
    u, v, a = CU + .255, CV + .290, .25
    S.muros(m, a, a, ZT - .06, 2.44, ADOBE, talud=0, cx=u, cy=v)
    S.friso(m, a, a, 2.155, .085, u, v, .008, tono=1.08)
    Q.pintura(m, a, a, 2.175, 2.395, u, v, .012)
    m.bloque((u, v, 2.420), (a + .055, a + .055, .040), "barro", .010, tono=CLARO)
    m.bloque((u, v, 2.525), (a - .05, a - .05, .18), "piedra", 0, tono=(.16, .13, .11), sin=("z-", "z+"))
    for o, d, L in S.lados(a, a, u, v):
        for i in range(3):
            q = o + d * (L * i / 3 + (.020 if i == 0 else .010)) - d.cross(ARRIBA) * .020
            m.bloque(q + ARRIBA * 2.525, (.040 if i == 0 else .026, .040, .18), "yeso", cerca(.005, 0), Q.giro_de(d), tono=S.YESO, sin=("z-", "z+"))
    m.bloque((u, v, 2.640), (a + .055, a + .055, .055), "barro", .010, tono=CLARO)
    S.tejuelas(m, a + .055, a + .055, 2.665, .060, u, v)
    m.cara([V((u + s * .070, v + e * .070, 2.669)) for s, e in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("hueco", .1, .05)] * 4, ARRIBA)
    m.mancha((u, v, 2.70), "hollin", .15, 0, .9)
    return m.M @ V((u, v, 2.71))


# ---------- la terraza ----------
@aca
def arcadas(m):
    """La galería de abajo: un arco apuntado al sur y otro al este, encendidos; el resto, pared."""
    z0, z1 = 3 * ALZA - .01, TZ - .03
    H, w = z1 - z0, TU1 - TU0
    S.pared_arco(m, V((TU0, TV0, z0)), V((1, 0, 0)), w, H, .385, .40, .355, CLARO, fondo=.34, hs=.50, fin="revoque", tono_fin=ADENTRO, dentro=1.0, ribete="azulejo", ancho=.038)
    S.pared_arco(m, V((TU1, TV0, z0)), V((0, 1, 0)), SUBE[0] - TV0, H, .225, .22, .335, CLARO, fondo=.09, hs=.50, fin="revoque", tono_fin=por(ADENTRO, .9), ribete="azulejo", ancho=.030)
    m.cara([V((x, y, z0 + .014)) for x, y in ((TU0 + .1, TV0), (TU1 - .1, TV0), (TU1 - .1, TV0 + .34), (TU0 + .1, TV0 + .34))], [uvr("barro", *p) for p in ((.1, .4), (.7, .4), (.7, .06), (.1, .06))], ARRIBA, por(ADENTRO, .55))
    m.muro(V((TU1, SUBE[1], z0)), V((0, 1, 0)), TV1 - SUBE[1], H, "barro", tono=ADOBE)
    m.muro(V((TU1, TV1, -.02)), V((-1, 0, 0)), w, z1 + .02, "barro", paso=.3, tono=ADOBE)
    S.cabezas(m, (V((TU1, TV1, 0)), V((-1, 0, 0)), w), [w * (i + .5) / 4 for i in range(4)], TZ - .10, .020, .05)


@aca
def piso_terraza(m):
    """El piso del neutro, con el hueco de la subida, y encima una mano de barro apisonado."""
    c = TU1 - 3 * PASO
    for x0, x1, y0, y1 in ((TU0, c, TV0, TV1), (c, TU1, TV0, SUBE[0]), (c, TU1, SUBE[1], TV1)):
        m.bloque(((x0 + x1) / 2, (y0 + y1) / 2, TZ - .008), (x1 - x0 + .002, y1 - y0, .036), "barro", 0, tono=por(S.PISO, 1.45))


@aca
def pilares(m):
    """Los dos de las esquinas del este: adobe y, donde el neutro lleva las bolas, una cúpula chica de turquesa."""
    u = TU1 - PIL / 2 + .02
    for v in (TV0 + PIL / 2 - .02, TV1 - PIL / 2 + .02):
        for i in range(3):
            m.bloque((u, v, TZ + .055 + .105 * i), (PIL, PIL, .103), "adobe", .012, m.r.uniform(-.03, .03), jit=.004, tono=por(CRUDO, m.r.uniform(.90, 1.06)), sin=("z-",))
        m.bloque((u, v, TZ + .333), (PIL + .045, PIL + .045, .036), "barro", .010, tono=CLARO, sin=("z-",))
        S.cupula(m, (u, v, TZ + .350), .100, .185, ojo=False, n=cerca(18, 14))


@aca
def barandas(m):
    """Al sur y al norte, el murete con el paño del reino y su lomo de turquesa; al este, pilarcitos de yeso a los lados de la subida."""
    u0, u1, z1 = TU0 + .02, TU1 - PIL + .02, TZ + .225
    k = cerca(4, 2)
    for v in (TV0 + .035, TV1 - .035):
        for i in range(k):
            m.bloque((u0 + (u1 - u0) * (i + .5) / k, v, (TZ + z1) / 2), ((u1 - u0) / k + .001, .052, z1 - TZ), "pintado", cerca(.006, 0), tono=por(S.REINO, m.r.uniform(.92, 1.05)), sin=("z-",))
        m.bloque(((u0 + u1) / 2, v, TZ + .012), (u1 - u0, .072, .040), "barro", .006, tono=CLARO, sin=("z-",))
        Q.borde(m, (u0 - .02, v), (u1, v), .046, z1 - .004, 1 if v < 0 else -1, alto=.036)
    u = TU1 - .045
    for a, b in ((TV0 + PIL - .02, SUBE[0] - .02), (SUBE[1] + .02, TV1 - PIL + .02)):
        m.bloque((u, (a + b) / 2, z1), (.075, b - a + .06, .036), "barro", .008, tono=CLARO)
        n = max(1, round((b - a) / .10))
        for i in range(n):
            y = a + (b - a) * (i + .5) / n
            m.torno((u, y, TZ), [(.024, 0), (.015, .05), (.020, .11), (.014, .17), (.024, z1 - TZ - .01)], 8, "yeso", S.YESO)
    for y in (SUBE[0] - .02, SUBE[1] + .02):
        m.bloque((u, y, TZ + .13), (.062, .062, .28), "adobe", .008, tono=CRUDO, sin=("z-",))


# ---------- los carteles ----------
@aca
def cartel_del_frente(m):
    """La jarra de la posada, en su tabla del reino, sobre el arco de la entrada; alrededor, el marco de turquesa."""
    c = V((CU, FRENTE - .040, .785))
    t = .16
    b, n = V((0, math.sin(t), math.cos(t))), V((0, -math.cos(t), math.sin(t)))
    N.cartel(m, c, V((1, 0, 0)), b, n, .47, .215, por(S.NOGAL, 1.5))
    for s in (-1, 1):
        m.viga((CU + s * .17, FRENTE + .02, .665), (CU + s * .17, FRENTE - .075, .660), .032, .036, tono=S.ALAMO, bisel=0)


# ---------- lo que invita a entrar ----------
@Q.pieza
def almohadon(m, c, giro, r=.062, reg="manto", tono=1.0):
    """Un almohadón redondo y gordo."""
    m.torno(c, [(r * .7, 0), (r, .014), (r, .030), (r * .7, .044), (.001, .048)], cerca(10, 9), reg, tono)


@Q.pieza
def bandeja(m, c, r=.085):
    """La bandeja de cobre con la jarra y dos cuencos."""
    c = V(c)
    m.torno(c, [(r * .5, 0), (r * .5, .040), (r, .048), (r, .060), (r * .9, .055), (.001, .054)], cerca(14, 12), "cobre", (1.25, 1.10, .95))
    m.torno(c + V((-.02, .015, .055)), [(.016, 0), (.030, .022), (.026, .042), (.010, .058), (.018, .074)], 9, "vidriado", (1.05, 1.05, 1.05))
    for x, y in ((.035, -.02), (.02, .04)):
        m.torno(c + V((x, y, .055)), [(.008, 0), (.018, .016), (.014, .010)], 7, "barro", (1.05, .72, .50))


@aca
def comedor(m):
    """En la terraza se come en el suelo: dos tapetes con su bandeja y los almohadones, y una tinaja en el rincón."""
    z = TZ + .008
    for (x, y), giro, g in (((.155, .19), .25, .4), ((.42, -.155), -.12, 1.9)):
        S.alfombra(m, (x, y, z), .38, .25, giro)
        bandeja(m, (x, y, z + .012))
        for i in range(3):
            a = g + 2 * math.pi * i / 3
            almohadon(m, (x + math.cos(a) * .140, y + math.sin(a) * .115, z + .010), a, .054, tono=(1.05, 1.0, .95)[i])
    S.tinaja(m, (.055, .43, z), .055, True)
    S.tinaja(m, (.20, -.13, 3 * ALZA), .062, True)
    S.tinaja(m, (.34, -.10, 3 * ALZA), .056)


@aca
def tarima(m, c=(-.94, -1.02)):
    """Afuera, donde el neutro pone la mesa larga: la tarima baja de álamo con su tapete y dos rollos para apoyarse."""
    u, v = c
    for x in (-.20, .20):
        for y in (-.15, .15):
            m.torno((u + x, v + y, 0), [(.022, 0), (.014, .03), (.020, .07), (.020, .10)], 8, "viga", S.ALAMO)
    k = cerca(6, 3)
    for i in range(k):
        y = v - .17 + .34 * (i + .5) / k
        m.tabla((u - .24, y, .110), (u + .24, y, .110), .34 / k - .004, .022, ARRIBA, por(S.ALAMO, m.r.uniform(.85, 1.1)))
    S.alfombra(m, (u, v, .108), .44, .29)
    for y in (-.11, .11):
        m.tubo((u - .185, v + y - .07, .150), (u - .185, v + y + .07, .150), .030, .030, 9, reg="manto", tono=1.0)
    bandeja(m, (u + .06, v, .122), .070)


@aca
def tinajas(m):
    """Contra la pared del frente, a los dos lados del portal."""
    S.tinaja(m, (-1.02, -.76, 0), .080)
    S.tinaja(m, (-.87, -.82, 0), .066, True)
    S.tinaja(m, (-.17, -.78, 0), .076, True)
    S.tinaja(m, (-.06, -.90, 0), .060)


ENTERAS = (*getattr(N, "ENTERAS", ()), "tinaja", "almena", "bandeja", "almohadon", "cupula")
LUGARES = {}


def armar():
    m = Q.Barro(1260)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    muros_bajos(m)
    muro_del_frente(m)
    portal(m); van("planta baja")
    muros_altos(m)
    ventanas(m); van("planta alta")
    techo(m); van("cúpula")
    boca = chimenea(m); van("torre de viento")
    N.escalones(m, piedra=CRUDO); van("escalones")
    arcadas(m)
    N.piso_terraza(m, borde=CLARO)
    piso_terraza(m); van("terraza")
    pilares(m)
    barandas(m); van("barandas")
    cartel_del_frente(m)
    N.cartel_de_atras(m, marco=por(S.NOGAL, 1.5), palos=por(S.ALAMO, 1.25)); van("carteles")
    comedor(m)
    tarima(m)
    tinajas(m)
    N.palenque(m); van("comedor")
    punta = N.farol(m)
    N.sendero(m, tono=(.95, .84, .72))
    N.al_pie(m); van("suelo")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 5, .012)
    LUGARES.update({"Humo": boca, "Farol": punta, "LuzDeAdentro": BASE @ V((.36, -.20, .46))})
    return {"persa_posada": m}


def ajustar(ed, comun):
    """En la de todos el daño suelta algún tablón del techo; acá el techo es una cúpula de una pieza, y se hundía entera."""
    comun(ed)
    for p in ed.piezas:
        if p.parte and p.parte[0] == "techo" or p.junta == "cupula":
            p.dano = 9.0
    ed.dano_en_orden()


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/posada_obra.py", juntas=(*ENTERAS, "torneado"), es={"muro_del_frente": "muros_bajos", "portal": "puerta", "muros_altos": "frente_alto", "ventanas": "ventana_ataud",
                   "comedor": "mesas", "tarima": "mesa_de_afuera", "tinajas": "toneles"}, TROZO=(.38, .24), LOSA=.62, MENUDO=2.4e-3,
                   SIN_REVES=("sendero", "puerta", "chimenea", "arcadas", "cartel_del_frente", "ventana_ataud", "escalones", "barandas", "pilares", "al_pie", "piso_terraza", "palenque", "techo", "cartel_de_atras"),
                   ajustar=ajustar, SIN_REVES_LEJOS=("muros_bajos", "frente_alto", "techo", "chimenea", "arcadas"))
    taller.sacar("persa_posada", armar, (1024, 1024), 5, salida=etnia.carpeta(D),
                 obras=taller.con_obra({"persa_posada": obra}, sys.modules[__name__], N, Q, S, Q.F, O, N.ob))
    taller.anotar("edificios/edificio3_etnia5.tscn", LUGARES)
