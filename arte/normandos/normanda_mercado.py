"""El mercado normando de 3x3: la plaza, los puestos, la caravana, el carro y los toneles en los mismos lugares que el neutro (arte/edificios/mercado.py). Lo que
cambia es lo que se ve de lejos:
  la vela     una lonja chica, como las de las villas: cuatro postes escuadrados sobre basas de sillar, con sus tornapuntas, los hastiales de barro encalado y
              techo de tablilla empinado, con el agua del reino al frente
  la punta    un pabellón de campaña, con su volado en ondas alrededor
  los palos   con un escudo de cometa en los de afuera
Se arma con las funciones del neutro: acá se cambian las que son otras, con el mismo nombre. Usa sólo el atlas de base. Medidas en casilleros, frente al
sur (-Y), Z arriba. Semilla 1221. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).parent), str(pathlib.Path(__file__).parents[1] / "edificios")]
import casas as C  # noqa: E402
import malla  # noqa: E402
import mercado as N  # noqa: E402
import normanda_comunes as J  # noqa: E402
import obra as O  # noqa: E402
import taller  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, terna, uvr  # noqa: E402

P, rango, cerca = N.P, N.rango, J.cerca
LONJA, GIRO, L, W, ZW, ZR = (-.63, .90), 11, 1.10, .74, 1.03, 1.60      # la lonja: su centro, cuánto está girada, sus postes, el alto de los muros y la cumbrera
VUELA, PUNTA = .10, .09                       # cuánto sale el alero, y cuánto el hastial
CAE = (ZR - ZW) / (W / 2)
_en = O.en(*LONJA, GIRO, 0)
en_lonja = lambda x, y, z=0.0: _en @ V((x, y, z))


def sup_a(u, v):
    """La cara de abajo del techo de la lonja: de ahí cuelga el volado. u, de una punta a la otra; v, del fondo (0) al frente (1)."""
    y = (.5 - v) * (W + 2 * VUELA)
    return en_lonja((u - .5) * (L + 2 * PUNTA), y, ZR - CAE * abs(y) - .040)


N.sup_a = sup_a
N.PUNTAS_A = {"bl": sup_a(0, 0), "br": sup_a(1, 0), "fr": sup_a(1, 1), "fl": sup_a(0, 1)}
POSTES = {"adelante": (-L / 2, -W / 2), "tornapunta": (L / 2, -W / 2), "atras": (-L / 2, W / 2), "cuarto": (L / 2, W / 2)}
N.PALOS = {**N.PALOS, **{n: (en_lonja(*q), en_lonja(*q, ZW), .034) for n, q in POSTES.items()}}
_palo = N.palo


@pieza
def palo(m, cual):
    """Los de la lonja son postes escuadrados, sobre una basa de sillar; los otros, los del neutro. En dos, un escudo."""
    a, b, r = N.PALOS[cual]
    if cual not in POSTES:
        _palo(m, cual)
    else:
        with J.puesto(m, *LONJA, 0, GIRO):
            x, y = POSTES[cual]
            m.bloque((x, y, .040), (.125, .125, .115), "sillar", .012, tono=por(J.SILLAR, m.r.uniform(.9, 1.05)), jit=.004, sin=("z-",))
            m.viga((x, y, .090), (x, y, ZW), .066, .066, arriba=(0, 1, 0), tono=C.mad(m), segs=2, combado=.004, bisel=.2)
            sx, sy = (-1 if x > 0 else 1), (-1 if y > 0 else 1)
            m.viga((x, y, ZW - .24), (x + sx * .20, y, ZW - .03), .038, .044, arriba=(0, 1, 0), tono=C.mad(m), segs=2, combado=.008, caps=False)
            m.viga((x, y, ZW - .22), (x, y + sy * .17, ZW - .03), .038, .044, arriba=(1, 0, 0), tono=C.mad(m), caps=False)
    fuera = {"adelante": V((-.15, -1, .10)), "este": V((.25, -1, .10))}.get(cual)
    if fuera:
        O.escudo_cometa(m, a.lerp(b, .64) + V((fuera.x, fuera.y, 0)) * (r + .030), fuera, .34, "cometa" if cual == "este" else "cometa2")


def toldo_vela(m):
    """El techo de la lonja, con sus vigas."""
    with J.puesto(m, *LONJA, 0, GIRO):
        for y in (-W / 2, W / 2):
            m.viga((-L / 2 - .09, y, ZW + .010), (L / 2 + .09, y, ZW + .010), .070, .076, tono=C.mad(m), segs=2, combado=.004)
        for x in (-L / 2, 0, L / 2):
            m.viga((x, -W / 2 - .06, ZW + .040), (x, W / 2 + .06, ZW + .040), .058, .066, tono=C.mad(m))
        J.dos_aguas(m, L, W, ZW + .03, ZR, alero=VUELA, hastial=PUNTA, sem=4.4, hund=.030, cierres=(1, 1))


def ribete_vela(m):
    """No es de lona: no lleva."""


def tirante(m):
    """La lonja se tiene sola: no hace falta la vara."""


def remiendos(m):
    """Ni remiendos."""


@pieza
def ribete_punta(m):
    """El borde del pabellón: el volado cortado en ondas, del reino y crudo, una sí y una no, con su ribete arriba."""
    n = cerca(10, 5)
    for k in range(5):
        f = N.sup_b(k)
        N.ribete(m, *N._borde(lambda t, e: f(t, 1 - e), n))
        ondas = 6
        for i in range(ondas):
            reg = "manto" if (i + k) % 2 else "lona"
            t0, t1 = i / ondas, (i + 1) / ondas
            p = lambda s, z, e=0.0: f(s, 1) - ARRIBA * (z + .006) + V((f(s, 1).x - N.PICO.x, f(s, 1).y - N.PICO.y, 0)).normalized() * (.004 + .12 * z + e)
            pts = [(t0, 0), (t1, 0), (t1, .070), (t0 + (t1 - t0) * .75, .098), (t0 + (t1 - t0) * .5, .108), (t0 + (t1 - t0) * .25, .098), (t0, .070)]
            fuera = f((t0 + t1) / 2, 1) - V((N.PICO.x, N.PICO.y, 0))
            fuera.z = 0
            u = m.r.uniform(.05, 1.0)
            for sg, tn in ((1, 1.02), (-1, .60)):
                m.cara([p(s, z, .003 * sg) for s, z in pts], [uvr(reg, u + (s - t0) * .55, .10 + z) for s, z in pts], fuera * sg, terna(tn))


@pieza
def collar(m):
    """Donde el palo levanta la tela: una vuelta de soga y la bocha dorada de los pabellones."""
    a, b, r = N.PALOS["punta"]
    m.torno(N.PICO - ARRIBA * .055, [(r * 1.9, 0), (r * 1.75, .02), (r * 1.45, .045), (r * 1.02, .06)], 10, "cuerda", 1.0)
    N.nudo(m, N.PICO + ARRIBA * .035, ARRIBA, r * 1.0, 3)
    m.torno(b - ARRIBA * .02, [(r * .8, 0), (r * 1.2, .015), (r * .7, .03), (r * 1.45, .065), (r * 1.55, .09), (r * 1.1, .13), (r * .4, .15), (.002, .22)], 10, "oro", 1.1)


@pieza
def sogas(m):
    """Las del gancho y las del pabellón; la lonja no lleva."""
    G = N.PALOS["gancho"][1] + V((-.100, -.022, .150))
    N.atar(m, "gancho", G)
    N.atar(m, "larga", N.PUNTAS_B["s"] + V((0, .014, .002)))
    N.atar(m, "este", N.en_palo("este", .96))
    N.atar(m, "norte", N.PUNTAS_B["ne"])
    N.atar(m, "gancho_atras", N.en_palo("gancho", 1.62))
    for cual, h, a in (("este", .95, N.PUNTAS_B["e"]), ("gancho", 1.30, N.PUNTAS_B["no"])):
        p = N.en_palo(cual, h)
        N.nudo(m, p, N.PALOS[cual][1] - N.PALOS[cual][0], N.PALOS[cual][2] * 1.02, 4)
        N.soga(m, p, a, .0105, .0)
    N.soga(m, G.lerp(N.ESTACAS["gancho"] + ARRIBA * .105, .43), N.PUNTAS_B["o"], .0105, .0)


for f in (palo, toldo_vela, ribete_vela, tirante, remiendos, ribete_punta, collar, sogas):
    setattr(N, f.__name__, f)


def _malla(semilla=1):
    m = Malla(1221 if semilla == 1220 else semilla)
    m.madera = C.PARDA
    return m


N.Malla = _malla
ENTERAS = (*N.ENTERAS, "escudo_cometa")


def armar():
    return N.armar()


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(pathlib.Path(N.__file__).with_name("mercado_obra.py"), juntas=ENTERAS, partes={"sogas": (.600, .650)})
    taller.sacar("normanda_mercado", armar, (1024, 1024), N.SEM, extras=lambda: (N.al_viento(), N.camello("juego")), extras_lejos=lambda: N.camello("lejos"),
                 lugares={n: (x, -s) for n, (x, s, _) in N.SUELTOS.items()},
                 obras=taller.con_obra({"mercado": obra}, sys.modules[__name__], N, J, C, O, N.plaza))
    N.anotar_variantes("edificios/edificio4_etnia1.tscn")
