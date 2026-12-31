"""La fábrica de guerra japonesa, de 3x3: los mismos lugares que la de todas las naciones (arte/edificios/guerra.py), hecha como su castillo.
  las cuatro torres  torrecitas de vigía sobre el horno: abajo la jaula de hierro con el fuego; encima, un alero de teja gris, cal blanca con su zócalo
                     de tablas quemadas, el piso del color del reino entre postes oscuros, y un techo de cuatro aguas
  el cuerpo          la nave de piedra y yeso, el piso alto blanco del castillo y los techos grises de gran alero
  los cuernos        los de todos, del color del reino: acá son los del casco del general, y salen de una casilla blanca
  el porche          de paja gruesa con sus palos cruzados, y el portón de tablas oscuras
Lo que no está acá sale del neutro, que se carga como N. Las partes que lo reemplazan llevan su mismo nombre. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import importlib.util
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import fabrica as B  # noqa: E402     la japonesa: la carpeta de la etnia va primero en sys.path
import casas as C  # noqa: E402
import fuerte as F  # noqa: E402
import malla  # noqa: E402
import obra as O  # noqa: E402
import partes as J  # noqa: E402
import taller  # noqa: E402
import viviendas as W  # noqa: E402
from fabrica import AHUMADA, GRIS, PAJA  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, uvr  # noqa: E402
from partes import PIEDRA, mad, puesto  # noqa: E402

_de = importlib.util.spec_from_file_location("guerra_neutra", etnia.RAIZ / "arte/edificios/guerra.py")      # con otro nombre: este archivo también se llama guerra
N = importlib.util.module_from_spec(_de)
_de.loader.exec_module(N)
en_el_cuerpo, en_la_torre, alturas = N.en_el_cuerpo, N.en_la_torre, N.alturas
AN, V0, V1, ZN, AN2, W0, W1, ZW, ZR = N.AN, N.V0, N.V1, N.ZN, N.AN2, N.W0, N.W1, N.ZW, N.ZR
CU, CA, C0, C1, ZC, ZCR, PU, PA, P0, ZP, ZPR = N.CU, N.CA, N.C0, N.C1, N.ZC, N.ZCR, N.PU, N.PA, N.P0, N.ZP, N.ZPR


# ---------- las torres ----------
@en_la_torre
def polleras(m, r, h):
    """El primer alero, que tapa la boca del horno, y el cuerpo blanco con su zócalo de tablas."""
    z0, z1, z2, _ = alturas(h)
    a = r * .84
    J.falda(m, r * 1.62, r * 1.62, z0 - .020, a - .010, a - .010, z1 + .050, GRIS, punta=.032, curva=.20, sem=3 + 9 * r, cabios=False)
    F.cuerpo_blanco(m, 2 * a, 2 * a, z1 + .020, z2 + .020, ([(.5, .40)], [(.5, .40)], [], [(.5, .40)]), zocalo=.36, hv=.52)


@en_la_torre
def anillo(m, r, h):
    """El piso del color del reino: tablas pintadas entre postes oscuros, con barrotes al frente."""
    _, _, z0, z1 = alturas(h)
    s = r * .80
    for k, (o, d, L) in enumerate(O.lados(2 * s, 2 * s)):
        n = d.cross(ARRIBA)
        q = 2 if malla.BAJO else 4
        for i in range(q):
            p = o + d * (L * (i + .5) / q)
            m.tabla(p + ARRIBA * z0, p + ARRIBA * (z1 + .03), L / q * 1.01, .020, n, 1.05 * m.r.uniform(.93, 1.07), x=1.0)
        m.viga(o + ARRIBA * z0, o + ARRIBA * (z1 + .03), .048, .048, arriba=n, reg="cepillada", bisel=0, tono=mad(m, AHUMADA), caps=False)
        for z in (z0 + .004, z1 - .004):
            m.viga(o - d * .030 + n * .014 + ARRIBA * z, o + d * (L + .030) + n * .014 + ARRIBA * z, .034, .040, reg="cepillada", bisel=0, tono=mad(m, AHUMADA))
        if k == 0:
            al, w = (z1 - z0) * .44, s * .80
            c = lambda x, z, e: o + d * (L / 2 + x * w / 2) + n * e + ARRIBA * ((z0 + z1) / 2 + z * al / 2)
            m.cara([c(x, z, .024) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("celosia", *q_) for q_ in ((.1, .22), (.1 + w, .22), (.1 + w, .02), (.1, .02))], n, (.9, .85, .8))
            for e in (-1, 1):
                m.viga(c(-1.15, e, .030), c(1.15, e, .030), .028, .024, reg="cepillada", bisel=0, tono=AHUMADA)


@en_la_torre
def cucurucho(m, r, h):
    """El techo de arriba: cuatro aguas de teja del reino, con un caballete corto y sus placas, grises."""
    z = alturas(h)[3]
    with B.tejas_del_reino():
        J.cuatro_aguas(m, r * 1.56, r * 1.34, z + .005, h - .11, B.DEL_REINO, sem=5 + 7 * r, punta=.040, curva=.24, placa=.11)
    m.cara([(x * r * 1.4, y * r * 1.2, z + .004) for x, y in ((-1, -1), (-1, 1), (1, 1), (1, -1))], [uvr("hueco", .1, .05)] * 4, -ARRIBA)


# ---------- el cuerpo ----------
@en_el_cuerpo
def nave(m):
    """La planta baja: piedra calzada y yeso entre postes, con una ventana de barrotes entre el porche y la torre del sur."""
    for k, (o, d, L) in enumerate(O.lados(2 * AN, V1 - V0, 0, (V0 + V1) / 2)):
        B.tapia(m, o, d, L, ZN + (-.030 if k == 0 else .16), (6, 4, 6, 4)[k])
    n, p = F.base((-AN, V0, 0), (1, 0, 0))
    x, w, z, al = .930, .30, .42, .28
    J.placa(m, p, x - w / 2, x + w / 2, z, z + al, "celosia", (1.0, .95, .90), .014)
    for s in (-1, 1):
        m.viga(p(x - w / 2 - .03, z + al / 2 + s * al / 2, .020), p(x + w / 2 + .03, z + al / 2 + s * al / 2, .020), .036, .030, reg="cepillada", bisel=0, tono=por(AHUMADA, 1.15))


@en_el_cuerpo
def techo_nave(m):
    """El agua del frente y las dos chicas de los costados del piso alto."""
    a, z1 = AN + .090, 1.09
    f = J.agua(m, (-a, V0 - .12, ZN - .035), (a, V0 - .12, ZN - .035), (-a + .05, W0 + .02, z1 + .03), (a - .05, W0 + .02, z1 + .03), GRIS, curva=.14, punta=.024, sem=3.1, cabios=False)
    for k in (.03, .97):
        J.lomo(m, [f(k, t) for t in (.02, .5, .97)], .032, GRIS, .008)
    for s in (-1, 1):
        q = [(s * a, W0 + .02, .985), (s * a, V1 + .05, .985), (s * (AN2 - .01), W0 + .02, z1 + .03), (s * (AN2 - .01), V1 + .05, z1 + .03)]
        J.agua(m, *(q if s > 0 else (q[1], q[0], q[3], q[2])), GRIS, curva=.08, sem=7.0 + s, cabios=False)
    J.lomo(m, [f(0, .03), f(1, .03)], .030, GRIS, .006)


@en_el_cuerpo
def piso_alto(m):
    """Las paredes blancas del castillo, con su zócalo de tablas quemadas."""
    F.cuerpo_blanco(m, 2 * AN2, W1 - W0, 1.00, ZW + .06, ([(.86, .14)], [(.5, .30)], [], [(.5, .30)]), cy=(W0 + W1) / 2, zocalo=.30, hv=.50)


@en_el_cuerpo
def techo_alto(m):
    with puesto(m, 0, (W0 + W1) / 2):
        J.irimoya(m, AN2 + .185, (W1 - W0) / 2 + .185, ZW - .010, AN2 - .080, .185, ZW + .150, ZR + .01, GRIS, sale=.055, escalon=.026, punta=.034, sem=13.0, tabla=por(AHUMADA, 1.5), placa=.15, cabios=False)


@en_el_cuerpo
def casita_este(m):
    """La casita del hastial este, por donde se suben las piezas: de tablas quemadas, con su agua de teja."""
    y0, y1, x0, x1, z0, z1 = .05, .29, AN2 - .01, AN2 + .16, 1.10, 1.44
    for o, d, L in (((x0, y0, 0), (1, 0, 0), x1 - x0), ((x1, y0, 0), (0, 1, 0), y1 - y0), ((x1, y1, 0), (-1, 0, 0), x1 - x0)):
        n, p = F.base(o, d)
        J.placa(m, p, 0, L, z0, z1, "piso", por(AHUMADA, 1.5), parada=True)
        m.viga(p(0, z0, .004), p(0, z1, .004), .034, .034, arriba=n, reg="cepillada", bisel=0, tono=AHUMADA)
    m.cara([V((x1 + .010, y, z)) for y, z in ((y0 + .05, z0 + .08), (y1 - .05, z0 + .08), (y1 - .05, z1 - .06), (y0 + .05, z1 - .06))], [uvr("hueco", .1, .05)] * 4, V((1, 0, 0)))
    f = J.agua(m, (x1 + .08, y0 - .07, z1 - .02), (x1 + .08, y1 + .07, z1 - .02), (x0, y0 - .07, z1 + .11), (x0, y1 + .07, z1 + .11), GRIS, curva=.10, punta=.012, sem=5.3, cabios=False)
    for k in (.06, .94):
        J.lomo(m, [f(k, t) for t in (.02, .97)], .024, GRIS, .006)


@en_el_cuerpo
def casilla(m):
    """La casilla blanca de la cumbrera, de donde salen los cuernos."""
    vm = (C0 + C1) / 2
    F.cuerpo_blanco(m, 2 * CA, C1 - C0, ZW + .20, ZC + .02, ([(.5, .52)], [(.5, .40)], [], [(.5, .40)]), CU, vm, .50, .56)
    with puesto(m, CU, vm):
        J.dos_aguas(m, CA + .100, (C1 - C0) / 2 + .125, ZC - .010, ZCR - .03, GRIS, (CA, (C1 - C0) / 2, ZC), sem=2.2, curva=.14, placa=.10, cabios=False, tono_pared=B.BLANCO, tabla=por(AHUMADA, 1.4), onis=(False, False))


# ---------- el porche y el portón ----------
@en_el_cuerpo
def porche(m):
    """Un techo grueso de paja con el hastial de tablas al frente, sobre postes escuadrados y dos muros de piedra y yeso."""
    y0, y1 = P0 - .06, V0 + .12
    for s in (-1, 1):
        x = PU + s * PA
        m.bloque((x, P0, .02), (.120, .120, .060), "roca", .014, tono=(1.0, .96, .90), sin=("z-",))
        m.viga((x, P0, .045), (x, P0, ZP - .02), .066, .066, arriba=(1, 0, 0), reg="cepillada", tono=mad(m, AHUMADA, 1.1), bisel=.16, caps=False)
        for o, d in (((x, V0, 0), (0, -1, 0)), ((x, P0, 0), (0, 1, 0))):
            B.tapia(m, o, d, V0 - P0, ZP - .02, 2, .26, .0)
    m.viga((PU - PA - .08, P0 - .010, ZP - .050), (PU + PA + .08, P0 - .010, ZP - .050), .064, .080, reg="cepillada", tono=por(AHUMADA, 1.15), bisel=.16)
    q = [(PU - PA, ZP - .02), (PU + PA, ZP - .02), (PU, ZPR - .02)]
    m.cara([V((x, P0 + .004, z)) for x, z in q], [uvr("piso", 1 + x, .28 - (z - ZP) * .6) for x, z in q], (0, -1, 0), por(AHUMADA, 1.6))
    m.viga((PU, P0 - .012, ZP), (PU, P0 - .012, ZPR - .06), .040, .034, arriba=(0, -1, 0), reg="cepillada", tono=AHUMADA, bisel=0, caps=False)
    with puesto(m, PU, (y0 + y1) / 2):
        t = C.techo_paja(m, 2 * PA, y1 - y0, ZP - .015, (ZPR - ZP) / PA, alero=.110, hastial=.075, hund=.012, tono=PAJA, sem=8.4, esp=.085, nuevo=.20)
    with puesto(m, PU, (y0 + y1) / 2, 0, 90):
        W.palos_cruzados(m, t.sobre(0, 0) + .010, y1 - y0, 3, .13, (.80, .68, .56))


@en_el_cuerpo
def porton(m):
    """Dos hojas de tablas ahumadas, con las fajas de hierro."""
    N.O.hojas_porton(m, V((PU - PA + .035, P0 + .02, 0)), V((PU + PA - .035, P0 + .02, 0)), V((0, -1, 0)), ZP - .045, ZP - .040, 0, .10, (.52, .40, .33), None, (.40, .135))


ENTERAS = (*getattr(N, "ENTERAS", ()), "oni")


def armar():
    m = Malla(1240)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    for cual in N.TORRES:
        N.pie_de_torre(m, cual, tono=por(PIEDRA, .70))
        N.jaula(m, cual)
        polleras(m, cual)
        anillo(m, cual)
        cucurucho(m, cual); van("torre " + cual)
    nave(m)
    piso_alto(m); van("muros")
    techo_nave(m)
    techo_alto(m); van("techos")
    N.ventana_larga(m, tono=1.05, marco=.42)
    casita_este(m); van("ventana y casita")
    casilla(m); van("casilla")
    N.cuernos(m); van("cuernos")
    porche(m)
    porton(m); van("porche y portón")
    N.carbonera(m)
    N.ruedas(m)
    N.taller_al_frente(m)
    N.al_pie(m); van("afuera")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 4, .012)
    for cual, (x, y, r, h) in N.TORRES.items():
        N.LUGARES[f"Fuego_{cual}"] = N.BASE @ V((x, y, .15)) - V((0, r * .45, 0))
        N.LUGARES[f"Luz_{cual}" if h < 2.5 else f"Humo_{cual}"] = N.BASE @ V((x, y, .40 if h < 2.5 else h))
    B.revisar_huella({"guerra": m})
    return {"guerra": m}


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/guerra_obra.py", juntas=(*ENTERAS, "anillo"), LOSA=.42, TROZO=(.30, .19, (.80, .60)), MENUDO=(1.2e-2, (.66, .48)), DURA=3.1, 
                    SIN_REVES=("al_pie", "carbonera", "jaula", "polleras"), SIN_REVES_LEJOS=("polleras", "cucurucho", "jaula", "nave", "piso_alto", "casilla", "porche", "casita_este", "ventana_larga"))
    taller.sacar("japonesa_guerra", armar, (1024, 1024), 4, salida=etnia.carpeta(D), obras=taller.con_obra({"guerra": obra}, sys.modules[__name__], N, B, C, F, J, W, O, N.ob))
    for n, p in N.LUGARES.items():
        print("  lugar", n, *(round(e, 3) for e in taller.godot(p)))
    taller.anotar("edificios/edificio8_etnia7.tscn", N.LUGARES)
