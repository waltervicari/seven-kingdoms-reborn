"""La fábrica de guerra china, de 3x3: los mismos lugares que la de todas las naciones (arte/edificios/guerra.py), hecha como su fuerte.
  las cuatro torres  pagodas de horno: abajo la jaula de hierro con el fuego; encima, un alero de teja con las puntas levantadas, un cuerpo de ladrillo
                     gris, el piso del color del reino entre postes de cal, y otro techo de teja con su perla
  el cuerpo          la nave de ladrillo gris, el piso alto de columnas rojas y cal, y los techos curvos con los bordes claros
  los cuernos        los de todos, del color del reino: acá son los del dragón, y salen de una casilla de enrejado
  el porche          columnas rojas y teja, con el portón laqueado y sus clavos dorados
Lo que no está acá sale del neutro, que se carga como N. Las partes que lo reemplazan llevan su mismo nombre. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import importlib.util
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import fabrica as B  # noqa: E402     la china: la carpeta de la etnia va primero en sys.path
import fuerte as F  # noqa: E402
import malla  # noqa: E402
import obra as O  # noqa: E402
import partes as S  # noqa: E402
import taller  # noqa: E402
from fabrica import FAJA, LADRILLO, NEGRA  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, uvr  # noqa: E402
from partes import OSCURA, PIEDRA, QUEMADA, ROJA, TEJA, mad, puesto  # noqa: E402

_de = importlib.util.spec_from_file_location("guerra_neutra", etnia.RAIZ / "arte/edificios/guerra.py")      # con otro nombre: este archivo también se llama guerra
N = importlib.util.module_from_spec(_de)
_de.loader.exec_module(N)
en_el_cuerpo, en_la_torre, alturas = N.en_el_cuerpo, N.en_la_torre, N.alturas
AN, V0, V1, ZN, AN2, W0, W1, ZW, ZR = N.AN, N.V0, N.V1, N.ZN, N.AN2, N.W0, N.W1, N.ZW, N.ZR
CU, CA, C0, C1, ZC, ZCR, PU, PA, P0, ZP, ZPR = N.CU, N.CA, N.C0, N.C1, N.ZC, N.ZCR, N.PU, N.PA, N.P0, N.ZP, N.ZPR


# ---------- las torres ----------
@en_la_torre
def polleras(m, r, h):
    """El primer alero de la pagoda, que tapa la boca del horno, y el cuerpo de ladrillo que se afina."""
    z0, z1, z2, _ = alturas(h)
    a, b = r * .90, r * .78
    S.falda(m, r * 1.62, r * 1.62, z0 - .020, a - .010, a - .010, z1 + .050, QUEMADA, punta=.065, vuela=.022, curva=.26, sem=3 + 9 * r, cola=.055, cabios=False)
    B.cana(m, (0, 0), z1 + .010, z2 + .020, a, b, LADRILLO)
    B.anillo(m, (0, 0), a + .014, z1 + .050, .030, "revoque", FAJA)
    m.mancha((0, -b, z2 - .08), "hollin", .20, 0, .7)


@en_la_torre
def anillo(m, r, h):
    """El piso del color del reino: tablas pintadas entre postes de cal, con una ventanita de marco negro al frente."""
    _, _, z0, z1 = alturas(h)
    s = r * .74
    for k, (o, d, L) in enumerate(O.lados(2 * s, 2 * s)):
        n = d.cross(ARRIBA)
        q = 2 if malla.BAJO else 4
        for i in range(q):
            p = o + d * (L * (i + .5) / q)
            m.tabla(p + ARRIBA * z0, p + ARRIBA * (z1 + .03), L / q * 1.01, .020, n, 1.05 * m.r.uniform(.93, 1.07), x=1.0)
        m.viga(o + ARRIBA * z0, o + ARRIBA * (z1 + .03), .046, .046, arriba=n, reg="revoque", bisel=0, tono=FAJA, caps=False)
        if k == 0:
            al, w, c = (z1 - z0) * .46, s * .62, o + d * (L / 2) + n * .024 + ARRIBA * ((z0 + z1) / 2 + .01)
            m.cara([c + d * (x * w / 2) + ARRIBA * (z * al / 2) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("hueco", .1, .05)] * 4, n)
            for e in (-1, 1):
                m.viga(c + d * (e * w / 2) - ARRIBA * al / 2, c + d * (e * w / 2) + ARRIBA * al / 2, .022, .022, arriba=n, reg="laca", bisel=0, tono=NEGRA, caps=False)
                m.viga(c - d * (w * .66) + ARRIBA * (e * al / 2), c + d * (w * .66) + ARRIBA * (e * al / 2), .024, .024, reg="laca", bisel=0, tono=NEGRA)
    for z in (z0 - .010, z1 - .020):
        B.anillo(m, (0, 0), s + .032, z, .034, "revoque", FAJA)


@en_la_torre
def cucurucho(m, r, h):
    """El techo de arriba, en punta y de teja del reino, con los cuernos claros y la perla."""
    z, desde = alturas(h)[3], len(m.P)
    S.en_punta(m, r * 1.40, z + .010, h - .10, B.VIDRIADA, punta=.075, vuela=.025, curva=.32, sem=5 + 7 * r, cola=.060, perla=.036)
    B.de_teja_del_reino(m, desde)
    m.cara([(x * r * 1.28, y * r * 1.28, z + .009) for x, y in ((-1, -1), (-1, 1), (1, 1), (1, -1))], [uvr("hueco", .1, .05)] * 4, -ARRIBA)


# ---------- el cuerpo ----------
@en_el_cuerpo
def nave(m):
    """La planta baja, de ladrillo gris, con una ventana de enrejado entre el porche y la torre del sur."""
    for k, (o, d, L) in enumerate(O.lados(2 * AN, V1 - V0, 0, (V0 + V1) / 2)):
        B.tapia(m, o, d, L, .06, ZN + (-.030 if k == 0 else .16), por(LADRILLO, .94))
    n, p = F.base((-AN, V0, 0), (1, 0, 0))
    x, w, z, al = .930, .30, .30, .32
    S.placa(m, p, x - w / 2, x + w / 2, z, z + al, "reja", (1.35, 1.30, 1.20), .008, modulo=128)
    for s in (-1, 1):
        m.viga(p(x + s * w / 2, z, .012), p(x + s * w / 2, z + al, .012), .030, .032, arriba=n, reg="laca", bisel=0, tono=mad(m, ROJA), caps=False)
    m.viga(p(x - w / 2 - .04, z + al, .014), p(x + w / 2 + .04, z + al, .014), .040, .034, reg="laca", bisel=.14, tono=NEGRA)
    m.viga(p(x - w / 2 - .04, z - .012, .018), p(x + w / 2 + .04, z - .012, .018), .064, .032, reg="losa", bisel=.14, tono=PIEDRA)


@en_el_cuerpo
def techo_nave(m):
    """El agua del frente y las dos chicas de los costados del piso alto."""
    a, z1 = AN + .080, 1.09
    f = S.agua(m, (-a, V0 - .11, ZN - .035), (a, V0 - .11, ZN - .035), (-a + .05, W0 + .02, z1 + .03), (a - .05, W0 + .02, z1 + .03), QUEMADA, curva=.20, punta=.050, sem=3.1, cabios=False)
    for k in (.03, .97):
        S.limatesa(m, f, k, r=.026, cola=.050)
    for s in (-1, 1):
        q = [(s * a, W0 + .02, .985), (s * a, V1 + .05, .985), (s * (AN2 - .01), W0 + .02, z1 + .03), (s * (AN2 - .01), V1 + .05, z1 + .03)]
        S.agua(m, *(q if s > 0 else (q[1], q[0], q[3], q[2])), QUEMADA, curva=.10, sem=7.0 + s, cabios=False)
    S.filete(m, [f(0, .02), f(1, .02)], .026)


@en_el_cuerpo
def piso_alto(m):
    """Columnas rojas y cal; al este y al oeste, su enrejado."""
    S.cuerpo(m, 2 * AN2, W1 - W0, 1.00, ZW + .06, ("cccc", "cvc", "ccc", "cvc"), cy=(W0 + W1) / 2, riel=.34, base=False)


@en_el_cuerpo
def techo_alto(m):
    with puesto(m, 0, (W0 + W1) / 2):
        S.faldon_y_hastial(m, AN2 + .170, (W1 - W0) / 2 + .170, ZW - .010, AN2 - .090, .190, ZW + .150, ZR + .02, TEJA, sale=.045, punta=.085, vuela=.025, sube=.030, sem=13.0, h=.15, cola=.065)


@en_el_cuerpo
def casita_este(m):
    """La casita del hastial este, por donde se suben las piezas: de ladrillo, con su agua de teja."""
    y0, y1, x0, x1, z0, z1 = .05, .29, AN2 - .01, AN2 + .16, 1.10, 1.44
    for o, d, L in (((x0, y0, 0), (1, 0, 0), x1 - x0), ((x1, y0, 0), (0, 1, 0), y1 - y0), ((x1, y1, 0), (-1, 0, 0), x1 - x0)):
        B.tapia(m, o, d, L, z0, z1)
    m.cara([V((x1 + .010, y, z)) for y, z in ((y0 + .05, z0 + .08), (y1 - .05, z0 + .08), (y1 - .05, z1 - .06), (y0 + .05, z1 - .06))], [uvr("hueco", .1, .05)] * 4, V((1, 0, 0)))
    f = S.agua(m, (x1 + .07, y0 - .07, z1 - .02), (x1 + .07, y1 + .07, z1 - .02), (x0, y0 - .06, z1 + .12), (x0, y1 + .06, z1 + .12), TEJA, curva=.16, punta=.025, sem=5.3, cabios=False)
    for k in (.05, .95):
        S.filete(m, [f(k, t) for t in (.0, .5, .98)], .020)


@en_el_cuerpo
def casilla(m):
    """La casilla de la cumbrera, de enrejado, de donde salen los cuernos."""
    vm = (C0 + C1) / 2
    S.cuerpo(m, 2 * CA, C1 - C0, ZW + .20, ZC + .02, ("vv", "v", "c", "v"), CU, vm, riel=.52, base=False)
    with puesto(m, CU, vm):
        S.dos_aguas(m, CA + .095, (C1 - C0) / 2 + .110, ZC - .010, ZCR, TEJA, (CA, (C1 - C0) / 2, ZC), sem=2.2, curva=.22, sube=.0, punta=.045, colas=(False, False))


# ---------- el porche y el portón ----------
@en_el_cuerpo
def porche(m):
    """Un dos aguas de teja con el hastial al frente, sobre columnas rojas y dos muros de ladrillo."""
    y0, y1 = P0 - .085, V0 + .16
    for s in (-1, 1):
        x = PU + s * PA
        m.bloque((x, P0, .02), (.110, .110, .056), "losa", .010, tono=por(PIEDRA, .85), sin=("z-",))
        m.tubo((x, P0, .045), (x, P0, ZP - .02), .038, .035, 9, reg="laca", tono=mad(m, ROJA, 1.15), caps=(False, False))
        for o, d in (((x, V0, 0), (0, -1, 0)), ((x, P0, 0), (0, 1, 0))):
            B.tapia(m, o, d, V0 - P0, -.02, ZP - .02)
        m.viga((x, P0 - .05, ZP - .035), (x, V0, ZP - .035), .046, .054, reg="laca", tono=OSCURA, bisel=.14)
    m.viga((PU - PA - .06, P0 - .006, ZP - .050), (PU + PA + .06, P0 - .006, ZP - .050), .056, .070, reg="laca", tono=NEGRA, bisel=.15)
    q = [(PU - PA, ZP - .02), (PU + PA, ZP - .02), (PU, ZPR - .05)]
    m.cara([V((x, P0 + .004, z)) for x, z in q], [uvr("revoque", 1 + x, .4 - (z - ZP) * .6) for x, z in q], (0, -1, 0), S.CAL)
    with puesto(m, PU, (y0 + y1) / 2, 0, 90):
        S.dos_aguas(m, (y1 - y0) / 2, PA + .100, ZP - .055, ZPR, TEJA, sem=23.0, curva=.22, sube=.020, punta=.045, h=.12, colas=(True, False))


@en_el_cuerpo
def porton(m):
    """Dos hojas laqueadas de rojo oscuro, con sus hileras de clavos dorados y los aros."""
    a, b, y, zt = PU - PA + .035, PU + PA - .035, P0 + .02, ZP - .080
    n = V((0, -1, 0))
    O.hojas_porton(m, V((a, y, 0)), V((b, y, 0)), n, ZP - .045, ZP - .040, 0, .0, (.62, .20, .15), None, (.40, .135))
    G = n.to_track_quat("Z", "Y").to_matrix()
    if not malla.BAJO:
        for i in range(8):
            x = a + (b - a) * (i + .5) / 8
            for z in (.14, .27, .53, .62):
                m.torno((x, y - .040, z), [(.013, 0), (.010, .008), (.001, .012)], 6, "oro", 1.0, giro=G)
    for s in (-1, 1):
        m.torno(((a + b) / 2 + s * .055, y - .042, .40), [(.034, 0), (.030, .010), (.012, .014), (.010, .026), (.001, .030)], 9, "oro", 1.1, giro=G)


ENTERAS = (*getattr(N, "ENTERAS", ()), "tinaja", "bola", "cola_de_buho", "leon")


def armar():
    m = Malla(1240)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    for cual in N.TORRES:
        N.pie_de_torre(m, cual, tono=por(PIEDRA, .72))
        N.jaula(m, cual, forro="ladrillo_gris")
        polleras(m, cual)
        anillo(m, cual)
        cucurucho(m, cual); van("torre " + cual)
    N.zocalo(m, tono=por(PIEDRA, .72))
    nave(m)
    piso_alto(m); van("muros")
    techo_nave(m)
    techo_alto(m); van("techos")
    N.ventana_larga(m, tono=1.05, marco=2.0)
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
    taller.sacar("china_guerra", armar, (1024, 1024), 4, salida=etnia.carpeta(D), obras=taller.con_obra({"guerra": obra}, sys.modules[__name__], N, B, F, S, O, N.ob))
    for n, p in N.LUGARES.items():
        print("  lugar", n, *(round(e, 3) for e in taller.godot(p)))
    taller.anotar("edificios/edificio8_etnia6.tscn", N.LUGARES)
