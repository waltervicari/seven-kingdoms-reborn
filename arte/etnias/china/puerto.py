"""El puerto chino, de 3x3: el muelle en U, los fuegos, la carga y el bote son los de todas las naciones (arte/edificios/puerto.py).
  la torre           una pagoda de ocho lados: abajo ladrillo gris con sus puertas, el balcón del reino, arriba columnas rojas y enrejado, y un techo en
                     punta de teja del reino con los bordes claros
  la entrada         los dos postes del reino sostienen un arco de honor con su techito de teja
  la carga           tinajas y faroles
Es un solo modelo que se gira para los cuatro lados. Lo que no está acá sale del neutro, que se carga como N. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import importlib.util
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D_ = etnia.abrir(__file__)
import fabrica as B  # noqa: E402     la carpeta de la etnia va primero en sys.path
import fuerte as F  # noqa: E402
import malla  # noqa: E402
import obra as O  # noqa: E402
import partes as S  # noqa: E402
import taller  # noqa: E402
from fabrica import FAJA, LADRILLO, NEGRA, VIDRIADA  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, uvr  # noqa: E402
from partes import CAL, OSCURA, PIEDRA, ROJA, TEJA, mad, puesto  # noqa: E402

_de = importlib.util.spec_from_file_location("puerto_neutro", etnia.RAIZ / "arte/edificios/puerto.py")      # con otro nombre: este archivo también se llama puerto
N = importlib.util.module_from_spec(_de)
_de.loader.exec_module(N)
P, TORRE, Z1, Z2, Z3 = N.S, N.TORRE, N.Z1, N.Z2, N.Z3

MUELLE = (1.42, 1.38, 1.28)                   # la piedra del muelle: apenas más gris que la de todos
R1, R2 = .430, .315                           # del medio a la pared, en cada piso


@pieza
def torre(m):
    """La pagoda. Los paños salen de N.panos: ocho, el primero al sur."""
    N.pie_de_la_torre(m, por(PIEDRA, .55), .500)
    for i, o, d, L, n in N.panos(R1, 8):       # abajo: ladrillo, y una puerta cada dos paños
        B.tapia(m, o, d, L, Z1, Z2 - .02)
        _, q = F.base(o, d)
        if i % 2 == 0:
            w, h = .170, .330
            m.cara([q(L / 2 + a * w / 2, z, .008) for a, z in ((-1, Z1), (1, Z1), (1, Z1 + h), (-1, Z1 + h))], [uvr("puertas", *e) for e in ((.004, .455), (.282, .455), (.282, .004), (.004, .004))], n, (1.25, 1.15, 1.05))
            for s in (-1, 1):
                m.viga(q(L / 2 + s * w / 2, Z1, .014), q(L / 2 + s * w / 2, Z1 + h, .014), .028, .030, arriba=n, reg="laca", bisel=0, tono=mad(m, ROJA), caps=False)
            m.viga(q(L / 2 - w / 2 - .04, Z1 + h + .012, .018), q(L / 2 + w / 2 + .04, Z1 + h + .012, .018), .040, .036, reg="laca", bisel=.14, tono=NEGRA)
        m.viga(q(-.010, Z2 - .055, .016), q(L + .010, Z2 - .055, .016), .050, .050, reg="revoque", bisel=0, tono=FAJA, oculta=-n)
        m.mancha(q(L / 2, Z2 - .08, .01), "chorro", .05, .28, .6)
    N.aro(m, R1 - .06, R1 + .085, Z2 + .004, 34, 1.02, cae=.018)      # el balcón del reino
    m.cara([TORRE + V((math.cos(6.2832 * j / 12), math.sin(6.2832 * j / 12), 0)) * R1 + ARRIBA * (Z2 + .010) for j in range(12)], [uvr("mampo", .5 + .4 * math.cos(6.2832 * j / 12), .4 + .4 * math.sin(6.2832 * j / 12)) for j in range(12)], ARRIBA, por(PIEDRA, .6))
    for i, o, d, L, n in N.panos(R2, 8):       # arriba: columnas, cal y enrejado
        _, q = F.base(o, d)
        S.placa(m, q, 0, L, Z2, Z3 + .06, "revoque", CAL)
        if i % 2 == 0:
            S.placa(m, q, .035, L - .035, Z2 + .130, Z3 - .040, "reja", (1.45, 1.36, 1.20), .008, modulo=128)
        m.viga(q(0, Z2 + .110, .010), q(L, Z2 + .110, .010), .028, .034, reg="laca", bisel=0, tono=mad(m, ROJA), caps=False)
        m.viga(q(0, Z3 - .015, .012), q(L, Z3 - .015, .012), .034, .044, reg="laca", bisel=0, tono=NEGRA, caps=False)
        m.tubo(o + ARRIBA * Z2, o + ARRIBA * (Z3 + .04), .025, .024, 8, reg="laca", tono=mad(m, ROJA, 1.12), caps=(False, False))
    punta, desde = TORRE + ARRIBA * 1.560, len(m.P)
    fs = [S.agua(m, o + ARRIBA * (Z3 - .005), o + d * L + ARRIBA * (Z3 - .005), punta, punta, VIDRIADA, curva=.34, punta=.055, vuela=.020, sem=11.0 + i, cabios=False) for i, o, d, L, n in N.panos(R2 + .190, 8)]
    B.de_teja_del_reino(m, desde)
    for f in fs:
        S.limatesa(m, f, 0, r=.024, cola=.050)
        S.filete(m, [f(0, .02), f(1, .02)], .020)
    S.bola(m, punta + ARRIBA * .008, .042)
    m.cara([o + ARRIBA * (Z3 - .008) for i, o, d, L, n in reversed(list(N.panos(R2 + .160, 8)))], [uvr("hueco", .1, .05)] * 8, -ARRIBA)


@pieza
def postes_de_tierra(m):
    """El arco de honor de la entrada: los dos postes del reino, con sus fajas claras, la viga negra, la tabla y el techito de teja."""
    y, x0, zt = N.FONDO - .035, N.POSTE, 1.000
    for s in (-1, 1):
        q = P(s * x0, y)
        m.viga(q + ARRIBA * (N.MUELLE - .03), q + ARRIBA * (zt - .11), .135, .135, arriba=V((0, -1, 0)), bisel=.10, tono=.95, x=1.0, caps=False)
        for z, h in ((N.MUELLE + .035, .075), (zt - .16, .040)):
            m.bloque(q + ARRIBA * z, (.165, .165, h), "losa" if h > .05 else "revoque", .010, tono=PIEDRA if h > .05 else FAJA)
    a, b = P(-x0 - .13, y), P(x0 + .13, y)
    for z, h in ((zt - .100, .070), (zt - .285, .042)):
        m.viga(a + ARRIBA * z, b + ARRIBA * z, .062, h, reg="laca", bisel=.14, tono=NEGRA)
    m.viga(P(-.17, y, zt - .195), P(.17, y, zt - .195), .036, .105, reg="tabla", bisel=.08, tono=1.15, x=1.0)
    for s in (-1, 1):
        m.viga(P(s * .185, y, zt - .265), P(s * .185, y, zt - .125), .034, .050, arriba=V((0, -1, 0)), reg="revoque", bisel=0, tono=FAJA)
    with puesto(m, 0, -y):
        S.dos_aguas(m, x0 + .210, .165, zt - .050, zt + .105, TEJA, sem=51.0, curva=.22, sube=.040, punta=.045, h=.110)


@pieza
def faroles(m):
    """Un farol del reino en cada esquina del fondo, sobre su palo laqueado."""
    for s in (-1, 1):
        c = P(s * N.LADO, N.FONDO - .055, N.CUBO_ATRAS - .06)
        m.tubo(c, c + ARRIBA * .34, .020, .017, 7, reg="laca", tono=por(ROJA, 1.1))
        r, z = .066, c + ARRIBA * .335
        m.torno(z, [(r * .45, 0), (r * .85, r * .35), (r, r * .95), (r * .85, r * 1.55), (r * .45, r * 1.9)], 10, "manto", 1.25)
        for h in (-.010, r * 1.9 - .006):
            m.torno(z + ARRIBA * h, [(r * .30, 0), (r * .56, .004), (r * .56, .016), (.001, .018)], 8, "laca", NEGRA)


@pieza
def tinajas(m):
    """Aceite y porcelana, listos para embarcar."""
    z = N.MUELLE + .002
    for x, y, r, h, t in ((-N.LADO + .05, .30, .062, .150, (.40, .19, .09)), (-N.LADO - .05, .36, .052, .125, (.40, .64, .52)), (N.LADO - .02, -.60, .062, .150, (.40, .19, .09)), (N.LADO + .06, -.70, .046, .110, (1.10, 1.14, 1.16)), (N.LADO - .06, -.74, .044, .105, (.15, .26, .56))):
        S.tinaja(m, P(x, y, z), r, h, t, True)


ENTERAS = (*getattr(N, "ENTERAS", ()), "tinaja", "bola", "cola_de_buho")


def armar():
    m = Malla(1260)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    N.muelle(m, MUELLE); van("muelle")
    N.rampa(m)
    postes_de_tierra(m); van("rampa y arco")
    N.LUGARES["Fuego1"] = N.pilar_del_fuego(m, -N.FUEGO, N.BOCA, tono=MUELLE)
    N.LUGARES["Fuego2"] = N.pilar_del_fuego(m, N.FUEGO, N.BOCA, tono=MUELLE); van("fuegos")
    torre(m); van("torre")
    faroles(m)
    tinajas(m); van("faroles y tinajas")
    amarra = N.carga(m)
    N._soga(m, amarra, N.bote(m, -.79, .04, 173))
    N.rocas(m); van("bote y carga")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 6, .010)
    B.revisar_huella({"puerto": m})
    return {"puerto": m}


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/puerto_obra.py", juntas=ENTERAS, LOSA=.55, SIN_REVES=("postes_de_tierra", "carga"), SIN_REVES_LEJOS=("muelle", "torre", "pilar_del_fuego"), TROZO=(.28, .18, (.80, .60)), partes={"faroles": (.865, .885), "tinajas": (.870, .892)}, MENUDO=(4e-3, (.50, .36)))
    taller.sacar("china_puerto", armar, (1024, 1024), 6, salida=etnia.carpeta(D_),
                 obras=taller.con_obra({"puerto": obra}, sys.modules[__name__], N, B, F, S, O, N.ob))
    for n, q in N.LUGARES.items():
        print("  lugar", n, *(round(e, 3) for e in taller.godot(q)))
    taller.anotar("edificios/edificio9_etnia6.tscn", N.LUGARES)
