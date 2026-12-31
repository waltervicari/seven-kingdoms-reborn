"""La fábrica de guerra persa: los mismos lugares que la de todos (arte/edificios/guerra.py), levantada en adobe.

Las cuatro torres siguen siendo hornos, con su jaula y su fuego, y arriba son torreones de ladrillo crudo con el friso de rosetas, el cuello del reino y la cúpula
apuntada de turquesa. El cuerpo es una fortaleza de barro: la nave de techo hundido, el piso alto bajo una bóveda y, donde el neutro pone la casilla, una torre de
viento con dos cuernos de íbice del reino, el animal de los cacharros de Susa. El portón es un iwan. Semillas 1240 a 1249. GPL-3.0-or-later. Parte de 7k-moderno.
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
from oficio import ADOBE, CLARO, F, HONDO, S, cerca, puesto  # noqa: E402

N = Q.neutro("guerra", ZOCALO=(.86, .76, .64))
import obra as O  # noqa: E402

en_el_cuerpo, en_la_torre, BASE, TORRES, alturas = N.en_el_cuerpo, N.en_la_torre, N.BASE, N.TORRES, N.alturas
AN, V0, V1, ZN = N.AN, N.V0, N.V1, .90
AN2, W0, W1, ZW, ZR = N.AN2, N.W0, N.W1, N.ZW, N.ZR
CU, CY, CW, ZC = N.CU, .18, .32, 2.52                     # la torre de viento: su medio, lado y alto
CRUDO = (1.04, .94, .82)


# ---------- las torres ----------
@en_la_torre
def polleras(m, r, h):
    """El torreón de ladrillo crudo, que se afina, sobre una cornisa que tapa la jaula, y el friso de rosetas."""
    z0, z1, z2, _ = alturas(h)
    cu = r * .62
    m.torno((0, 0, z0 - .030), [(r * .80, 0), (r * 1.20, .010), (r * 1.22, .045), (r * 1.10, .060)], 18, "barro", CLARO)
    ancho = lambda z: r * 1.10 + (cu * 1.10 - r * 1.10) * ((z - z0) / (z2 - z0)) ** .8
    Q.cano(m, 0, 0, ancho, z0 + .025, z2, CRUDO)
    Q.aro_rosetas(m, 0, 0, ancho(z1 + .05) + .010, z1 + .07, .085)
    for i in range(cerca(7, 0)):                                # las puntas de los palos del andamio, que quedan puestos
        a = 2 * math.pi * (i + .3) / 7
        z = z1 + (z2 - z1) * .62
        m.tubo(N.rueda(a, ancho(z) - .02, z), N.rueda(a, ancho(z) + .045, z), .011, n=5, tono=S.ALAMO, caps=(False, True))


@en_la_torre
def anillo(m, r, h):
    """El cuello del reino, entre dos molduras de barro, con la ventana en arco del lado de la cámara."""
    _, _, z0, z1 = alturas(h)
    cu = r * .66
    Q.aro_reino(m, 0, 0, cu, z0 - .01, z1 + .01)
    for z in (z0, z1 - .015):
        m.torno((0, 0, z), [(cu - .01, -.012), (cu + .026, -.006), (cu + .026, .016), (cu - .01, .024)], 16, "barro", CLARO)
    a = N.AL_SUR + .30
    d, w, al = N.rueda(a + math.pi / 2), cu * .56, (z1 - z0) * .62
    S.pared_arco(m, N.rueda(a, cu + .026, z0 + .045) - d * (w * .85), d, w * 1.7, al * 1.12, w * .85, w, al, CLARO, fondo=.012, hs=.54, ribete="azulejo", ancho=.024)


@en_la_torre
def cucurucho(m, r, h):
    """La cúpula apuntada, de ladrillo vidriado de turquesa, con el ojo por donde sale el humo."""
    z, R = alturas(h)[3], r * .84
    m.torno((0, 0, z - .010), [(R * .75, 0), (R * 1.12, .012), (R * 1.14, .040), (R * .95, .050)], 18, "barro", CLARO)
    al = h - z - .035
    q = [(1, 0), (1.03, .16), (.97, .34), (.80, .54), (.54, .74), (.30, .88), (.20, .95)][::cerca(1, 2)]
    m.torno((0, 0, z + .035), [(R * a, al * b) for a, b in q], cerca(20, 18), "adobe", S.LADRILLO_TURQUI)
    m.torno((0, 0, z + .035 + al * .93), [(R * .27, 0), (R * .27, al * .07), (R * .17, al * .07 + .004), (R * .15, .0)], 9, "barro", CLARO)
    m.mancha((0, 0, h), "hollin", .13, 0, .8)


# ---------- el cuerpo ----------
@en_el_cuerpo
def zocalo(m):
    for o, d, L in O.lados(2 * AN, V1 - V0, 0, (V0 + V1) / 2):
        Q.zocalo(m, o, d, L, .15, .035)


@en_el_cuerpo
def nave(m):
    """La planta baja: un cubo de barro con las puntas de las vigas, dos ventanas altas en el frente y el hollín del trabajo."""
    y = (V0 + V1) / 2
    v = lambda x: ("v", x, .52, .11, .19, {"marco": "yeso"})
    S.muros(m, 2 * AN, V1 - V0, -.02, ZN, ADOBE, sur=[v(.80), v(.98)], este=[v(.26), v(.52)], norte=[v(.25), v(.80)], talud=.012, cy=y)
    for q, (o, d, L) in zip("seno", O.lados(2 * AN, V1 - V0, 0, y)):
        k = cerca(7, 4) if q in "sn" else cerca(5, 3)
        S.cabezas(m, (o, d, L), [L * (i + .5) / k for i in range(k)], ZN - .12, .020, .048)
    m.mancha((.35, V0, .45), "hollin", .22, 0, .6)


@en_el_cuerpo
def techo_nave(m):
    """La azotea de barro de la nave, con su borde de turquesa."""
    y = (V0 + V1) / 2
    S.cajon(m, 2 * AN - .02, V1 - V0 - .02, ZN, .06, CLARO, .06, 0, y, piso_tono=por(S.PISO, 1.5))


@en_el_cuerpo
def piso_alto(m):
    """El piso alto: paredes lisas, el friso y las cuatro puntas del borde con almenas del reino."""
    y, d = (W0 + W1) / 2, W1 - W0
    S.muros(m, 2 * AN2, d, ZN - .06, ZW, ADOBE, este=[("v", d / 2 - .055, .28, .11, .20, {"marco": "yeso"})], oeste=[("v", d / 2 - .055, .28, .11, .20, {"marco": "yeso"})], norte=[("v", x, .28, .11, .20, {"marco": "yeso"}) for x in (.2, .69)], talud=0, cy=y)
    S.friso(m, 2 * AN2, d, ZW - .015, .10, 0, y, .012, tono=1.06)
    S.coronar(m, 2 * AN2, d, ZW, .05, .05, CLARO, 0, y)
    S.piso(m, 2 * AN2 - .06, d - .06, ZW - .02, por(S.PISO, 1.5), 0, y)
    for sx in (-1, 1):
        for yy in (W0 + .035, W1 - .035):
            for i in range(2):
                F.almena(m, (sx * (AN2 - .075 - .16 * i), yy, ZW), 0, .140, .145, .055, True)


@en_el_cuerpo
def ventana_larga(m):
    """La del piso alto: tres arcos juntos con los postigos del reino."""
    a, w, z0 = -.44, .25, 1.075
    for i in range(3):
        S.pared_arco(m, V((a + w * i, W0 - .034, z0)), V((1, 0, 0)), w, .335, w / 2, .165, .275, CLARO, fondo=.020, hs=.54, fin="pintado", tono_fin=S.REINO, ribete="azulejo", ancho=.026)
        m.viga((a + w * (i + .5), W0 - .020, z0), (a + w * (i + .5), W0 - .020, z0 + .25), .014, .012, arriba=(0, -1, 0), reg="tabla", tono=(.40, .28, .2), caps=False, bisel=0)
    m.bloque((a + w * 1.5, W0 - .034, z0 - .010), (w * 3 + .03, .085, .028), "barro", .008, tono=CLARO, sin=("y+",))


@en_el_cuerpo
def techo_alto(m):
    """La bóveda de ladrillo crudo, de este a oeste, con su lomo de turquesa."""
    y, w = (W0 + W1) / 2, W1 - W0 - .11
    with puesto(m, 0, y, 0, 90):
        S.boveda(m, 0, -AN2 + .03, AN2 - .03, w, ZW - .02, ZR - ZW, por(S.CRUDO, .96), frente=ADOBE)
        S.lomo(m, (0, -AN2 + .03, ZR - .02), (0, AN2 - .03, ZR - .02))


@en_el_cuerpo
def casita_este(m):
    """El balcón del costado, por donde se suben las piezas: un cajón de barro sobre vigas de álamo."""
    y0, y1, x0, x1, z0, z1 = .05, .29, AN2 - .02, AN2 + .16, 1.08, 1.44
    Q.caja(m, x0, x1, y0, y1, z0, z1, CLARO, "o")
    x, y = (x0 + x1) / 2, (y0 + y1) / 2
    m.cara([V((x1 + .004, y + a * .065, z0 + b)) for a, b in ((-1, .08), (1, .08), (1, .28), (-1, .28))], [uvr("hueco", .1, .05)] * 4, (1, 0, 0))
    m.cara([V((x0, y0, z0)), V((x1, y0, z0)), V((x1, y1, z0)), V((x0, y1, z0))], [uvr("hueco", .1, .05)] * 4, (0, 0, -1))
    S.cajon(m, x1 - x0, y1 - y0, z1, .04, CLARO, .04, x, y, sin="o")
    for y in (y0 + .04, y1 - .04):
        m.viga((x0 - .02, y, z0 - .020), (x1 + .04, y, z0 - .020), .035, .040, tono=S.ALAMO)


@en_el_cuerpo
def casilla(m):
    """La torre de viento, a caballo de la bóveda: las bocas altas abiertas a los cuatro lados, entre pilares de yeso."""
    w, zb, zt = CW, ZC - .44, ZC - .10
    with puesto(m, CU, CY):
        S.muros(m, w, w, 1.70, zb, ADOBE, talud=0)
        m.bloque((0, 0, zb + .010), (w + .044, w + .044, .032), "barro", .008, tono=CLARO)
        m.bloque((0, 0, (zb + zt) / 2), (w - .08, w - .08, zt - zb), "piedra", 0, tono=(.16, .13, .11), sin=("z-", "z+"))
        k = 3
        for o, d, L in S.lados(w, w):
            for i in range(k):
                q = o + d * (L * i / k + (.022 if i == 0 else .010)) - d.cross(ARRIBA) * .022
                m.bloque(q + ARRIBA * ((zb + zt) / 2), (.044 if i == 0 else .030, .044, zt - zb), "yeso", cerca(.005, 0), F.giro_de(d), tono=por(S.YESO, m.r.uniform(.95, 1.04)), sin=("z-", "z+"))
        m.bloque((0, 0, zt + .045), (w + .05, w + .05, .090), "barro", .010, tono=CLARO)
        S.friso(m, w + .05, w + .05, zt + .082, .072, 0, 0, .006, tono=1.08)
        S.tejuelas(m, w + .05, w + .05, zt + .088, .060)


@en_el_cuerpo
def cuernos(m):
    """Dos cuernos de íbice del reino, con sus nudos, que se abren y se doblan para abajo en la punta: lo más alto, como en el neutro."""
    k = cerca(11, 6)
    for s in (-1, 1):
        o = V((CU + s * .09, CY - .03, ZC - .02))
        pts, rad = [], []
        for i in range(k + 1):
            t = i / k
            pts.append(o + V((s * (.02 + .44 * t ** 1.25), .16 * t * t, .62 * math.sin(t * 2.45))))
            rad.append((.062 * (1 - t) ** .75 + .008) * (1.12 if i % 2 and not Q.malla.BAJO else 1))
        N.rama(m, pts, rad, 1.0, "viga", 1.0, 9, .05)
        m.torno(o, [(.085, -.01), (.088, .02), (.070, .05), (.058, .056)], 10, "bronce", (1.3, 1.1, .8))


# ---------- el portón ----------
@en_el_cuerpo
def porche(m):
    """El iwan de las máquinas: el arco grande, su borde de rosetas y las almenas del reino."""
    with puesto(m, N.PU, N.P0 - .035):
        Q.portal(m, .80, V0 - N.P0 + .06, 1.10, .58, .74, hondo=.14, ribete=.045, almenas=5, alma=.15)
        for s in (-1, 1):
            m.bloque((s * .345, .012, .07), (.105, .075, .18), "adobe", .010, tono=S.CRUDO, sin=("z-", "y+"))
            m.mancha((s * .2, -.01, .92), "chorro", .06, .25, .6)


@en_el_cuerpo
def porton(m):
    """Las hojas de nogal con su faja de hierro."""
    a, b = V((N.PU - .285, N.P0 + .020, 0)), V((N.PU + .285, N.P0 + .020, 0))
    O.hojas_porton(m, a, b, V((0, -1, 0)), .73, .735, 0, .10, (.62, .42, .30), None, (.40, .135))


@Q.pieza
def tinajas(m):
    """Lo que se está usando: tinajas junto a la torre del oeste, donde el neutro pone los toneles, el cajón y el yunque."""
    S.tinaja(m, (-.93, -.70, 0), .072, True)
    S.tinaja(m, (-1.09, -.62, 0), .062)


ENTERAS = (*getattr(N, "ENTERAS", ()), "tinaja", "almena", "rama")
LUGARES = {}


def armar():
    m = Q.Barro(1240)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    N.ob.barril = lambda *a, **k: None                        # los dos toneles son tinajas
    for cual in TORRES:
        N.pie_de_torre(m, cual)
        N.jaula(m, cual)
        polleras(m, cual)
        anillo(m, cual)
        cucurucho(m, cual); van("torre " + cual)
    zocalo(m)
    nave(m)
    piso_alto(m); van("muros")
    techo_nave(m)
    techo_alto(m); van("techos")
    ventana_larga(m)
    casita_este(m); van("ventana y casita")
    casilla(m); van("casilla")
    cuernos(m); van("cuernos")
    porche(m)
    porton(m); van("porche y portón")
    N.carbonera(m)
    N.ruedas(m)
    N.taller_al_frente(m)
    tinajas(m)
    N.al_pie(m); van("afuera")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 4, .010)
    for cual, (x, y, r, h) in TORRES.items():
        LUGARES[f"Fuego_{cual}"] = BASE @ V((x, y, .15)) - V((0, r * .45, 0))
        LUGARES[f"Luz_{cual}" if h < 2.5 else f"Humo_{cual}"] = BASE @ V((x, y, .40 if h < 2.5 else h))
    return {"persa_guerra": m}


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/guerra_obra.py", juntas=(*ENTERAS, "torneado", "aro_reino"), partes={"tinajas": (.870, .930)}, TROZO=(.36, .22), LOSA=.60, MENUDO=2.6e-3,
                   SIN_REVES=("jaula", "zocalo", "cucurucho", "techo_nave", "casita_este", "ventana_larga", "casilla", "techo_alto", "polleras"), SIN_REVES_LEJOS=("polleras", "cucurucho", "jaula", "piso_alto", "porche"))
    taller.sacar("persa_guerra", armar, (1024, 1024), 4, salida=etnia.carpeta(D),
                 obras=taller.con_obra({"persa_guerra": obra}, sys.modules[__name__], N, Q, S, F, O, N.ob))
    taller.anotar("edificios/edificio8_etnia5.tscn", LUGARES)
