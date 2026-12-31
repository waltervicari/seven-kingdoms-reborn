"""La torre de la ciencia china, de 2x3: la misma esfera y los mismos aros que la de todas las naciones (arte/edificios/torre.py), sobre un observatorio
como el de la torre del reloj de agua.
  el cuerpo          dos pisos de ocho lados: abajo ladrillo gris detrás de una rueda de columnas rojas, arriba cal, enrejados y columnas
  los aleros         dos, de teja, con las ocho puntas levantadas y sus bordes claros
  el color del reino la alfombra, y dos paños grandes del piso alto en marco de cal
Lo que no está acá sale del neutro, que se carga como N. GPL-3.0-or-later. Parte de 7k-moderno.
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
from fabrica import FAJA, LADRILLO, NEGRA  # noqa: E402
from malla import ARRIBA, Malla, V, por, terna, uvr  # noqa: E402
from partes import CAL, OSCURA, PIEDRA, QUEMADA, ROJA, TEJA, mad  # noqa: E402

_de = importlib.util.spec_from_file_location("torre_neutra", etnia.RAIZ / "arte/edificios/torre.py")      # con otro nombre: este archivo también se llama torre
N = importlib.util.module_from_spec(_de)
_de.loader.exec_module(N)
en_el_eje, p, PISO = N.en_el_eje, N.p, N.PISO

LAJA = por(PIEDRA, .80)
MURO, RUEDA, VIGA, ALERO1 = .455, .610, 1.075, 1.130      # del medio a la pared y a las columnas; la viga y el alero de abajo
ALTO, Z0, Z1 = .515, 1.400, 1.900                         # el piso de arriba: del medio a la pared, desde y hasta


def lados(r):
    """Los ocho paños de un cuerpo: cuál, esquina, dirección y largo. El primero es el de la puerta; el que sigue, hacia el este."""
    c = r / math.cos(math.pi / 8)
    for i in range(8):
        a, b = p(c, 45 * i - 22.5, 0), p(c, 45 * i + 22.5, 0)
        yield i, a, (b - a).normalized(), (b - a).length


def alero(m, r0, z0, r1, z1, tono, sem, punta=.060, cola=.050):
    """Un alero de ocho aguas, con la punta de cada esquina para arriba."""
    fuera, dentro = list(lados(r0)), list(lados(r1))
    for (i, a, d, L), (_, c, e, l) in zip(fuera, dentro):
        f = S.agua(m, a + ARRIBA * z0, a + d * L + ARRIBA * z0, c + ARRIBA * z1, c + e * l + ARRIBA * z1, tono, curva=.26, punta=punta, vuela=.018, sem=sem + i, cabios=False)
        S.limatesa(m, f, 0, r=.024, cola=cola)
        S.filete(m, [f(0, .02), f(1, .02)], .022)


@en_el_eje
def muro_bajo(m):
    """El primer piso: ladrillo gris, con la puerta de enrejado y una ventana en cada costado."""
    for i, o, d, L in lados(MURO):
        B.tapia(m, o, d, L, PISO, VIGA + .10)
        n, q = F.base(o, d)
        if i:
            if i in (2, 6, 7, 1):
                S.placa(m, q, L / 2 - .10, L / 2 + .10, .58, .86, "reja", (1.35, 1.30, 1.20), .008, modulo=128)
                for z in (.57, .87):
                    m.viga(q(L / 2 - .13, z, .014), q(L / 2 + .13, z, .014), .030, .028, reg="laca", bisel=0, tono=mad(m, OSCURA))
            continue
        w, h = .250, .500
        m.cara([q(L / 2 + a * w / 2, z, .010) for a, z in ((-1, PISO), (1, PISO), (1, PISO + h), (-1, PISO + h))], [uvr("puertas", *e) for e in ((.004, .455), (.282, .455), (.282, .004), (.004, .004))], n, (1.25, 1.15, 1.05))
        for s in (-1, 1):
            m.viga(q(L / 2 + s * (w / 2 + .014), PISO, .016), q(L / 2 + s * (w / 2 + .014), PISO + h, .016), .034, .036, arriba=n, reg="laca", bisel=0, tono=mad(m, ROJA), caps=False)
        m.viga(q(L / 2 - w / 2 - .06, PISO + h + .020, .022), q(L / 2 + w / 2 + .06, PISO + h + .020, .022), .050, .044, reg="laca", bisel=.14, tono=NEGRA)


@en_el_eje
def columnata(m):
    """Ocho columnas rojas sobre sus basas, con la viga negra y, colgada, la faja de enrejado. La puerta queda entre dos."""
    for i, o, d, L in lados(RUEDA):
        n, q = F.base(o, d)
        m.torno(o + ARRIBA * (PISO - .006), [(.070, 0), (.074, .022), (.050, .050)], 10, "losa", PIEDRA)
        m.tubo(o + ARRIBA * (PISO + .035), o + ARRIBA * VIGA, .037, .033, 9, reg="laca", tono=mad(m, ROJA, 1.15), caps=(False, False))
        m.viga(q(-.02, VIGA, 0), q(L + .02, VIGA, 0), .052, .070, reg="laca", bisel=.14, tono=NEGRA)
        if i:
            S.placa(m, q, .03, L - .03, VIGA - .135, VIGA - .035, "reja", (1.35, 1.30, 1.20), .0, modulo=128)


@en_el_eje
def tambor(m):
    """El segundo piso: columnas y cal, con enrejados; en los dos paños que miran al frente, el paño del reino en su marco claro."""
    for i, o, d, L in lados(ALTO):
        n, q = F.base(o, d)
        S.placa(m, q, 0, L, Z0, Z1 + .04, "revoque", CAL)
        x0, x1, z0, z1 = .055, L - .055, Z0 + .110, Z1 - .040
        if i in (0, 7):
            nu, nv, u = (3, 2, m.r.uniform(.1, 2)) if malla.BAJO else (9, 4, m.r.uniform(.1, 2))
            m.grilla(lambda j, k: (q(x0 + (x1 - x0) * j / nu, z1 + (z0 - z1) * k / nv, .020 + .007 * math.sin(j * 2.1 + i)), uvr("manto", u + .3 * k / nv, .05 + .3 * j / nu), terna(1.05 + .10 * math.sin(j * 2.1 + i))), nu, nv, hacia=n)
            marco, reg = FAJA, "revoque"
        else:
            S.placa(m, q, x0 + .02, x1 - .02, z0, z1, "reja", (1.35, 1.30, 1.20), .008, modulo=128)
            marco, reg = mad(m, OSCURA), "laca"
        for z in (z0, z1):
            m.viga(q(x0 - .01, z, .022), q(x1 + .01, z, .022), .034, .034, reg=reg, bisel=0, tono=marco)
        for x in (x0, x1):
            m.viga(q(x, z0, .020), q(x, z1, .020), .030, .034, arriba=n, reg=reg, bisel=0, tono=marco, caps=False)
        m.tubo(o + ARRIBA * Z0, o + ARRIBA * (Z1 + .04), .028, .027, 8, reg="laca", tono=mad(m, ROJA, 1.1), caps=(False, False))
        m.viga(q(0, Z0 + .055, .010), q(L, Z0 + .055, .010), .040, .050, reg="laca", bisel=.14, tono=mad(m, ROJA), oculta=-n, caps=False)


@en_el_eje
def aleros(m):
    alero(m, .865, ALERO1, ALTO - .010, Z0 + .050, QUEMADA, 11.0, .070)
    desde = len(m.P)
    alero(m, .800, Z1 + .010, .565, Z1 + .165, B.VIDRIADA, 31.0, .250, .120)      # puntas altas: si no pasan de 2,23, la obra se arma con dos andamios, uno adentro del otro, y se pasa de triángulos
    B.de_teja_del_reino(m, desde)


@en_el_eje
def baranda(m):
    """El borde de la terraza donde está la esfera: ocho pilarcitos de piedra con su perla."""
    for i, o, d, L in lados(.560):
        S.bola(m, o + ARRIBA * (N.REMATE[2] - .015), .026, (1.25, 1.18, 1.02))


ENTERAS = (*getattr(N, "ENTERAS", ()), "bola")


def armar():
    m = Malla(1230)
    cuenta, antes = [], 0
    t = {**N.TRAJE, "remate": ("roca", por(PIEDRA, .62)), "peana": ("roca", por(PIEDRA, .40))}

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    N.escalinata(m, "roca", LAJA); van("escalones")
    muro_bajo(m)
    columnata(m); van("muro y columnas")
    tambor(m); van("piso alto")
    aleros(m); van("aleros")
    N.remate(m, *t["remate"], *t["disco"])
    baranda(m); van("remate")
    N.pie_de_la_esfera(m, *t["peana"], *t["eje"], *t["aros"])
    N.esfera(m, *t["esfera"]); van("esfera")
    N.alfombra(m); van("alfombra")
    N.alrededor(m, *t["aros"], "roca", LAJA); van("alrededor")
    O.cerrar(m, 7, .010)
    g = Malla(1231)
    N.anillos(g, *t["aros"], *t["aro_oscuro"])
    g.hornear(32, suelo=False, suciedad=0)
    print("  " + ", ".join(cuenta) + f", anillos {g.tris}", flush=True)
    B.revisar_huella({"torre": m, "gira_y_anillos": g}, {"gira_y_anillos": (*N.EJE, 0)}, 1.0, 1.5)
    return {"torre": m, "gira_y_anillos": g}


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/torre_obra.py", juntas=ENTERAS, LOSA=.42, SIN_REVES=("escalinata", "alfombra", "remate"), TROZO=(.28, .18, (.80, .60)), partes={"baranda": (.785, .812)}, es={"aleros": "faldon"}, MENUDO=(3e-3, (.40, .30)))
    obra.PRENDIDOS = {**obra.PRENDIDOS, "Banderin": ((.76, -.655, 1.99), True)}
    taller.sacar("china_torre", armar, (1024, 1024), 7, lugares={"gira_y_anillos": (*N.EJE, N.CENTRO)}, salida=etnia.carpeta(D_),
                 obras=taller.con_obra({"torre": obra}, sys.modules[__name__], N, B, F, S, O, N.ob))
