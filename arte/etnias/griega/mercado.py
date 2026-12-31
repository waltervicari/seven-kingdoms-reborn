"""El mercado griego, de 3x3: un rincón del ágora. La plaza, las mesas, el gancho, el carro y el camello son los del mercado de todos (arte/edificios/mercado.py).

Mismos lugares y misma silueta que el neutro. Lo que cambia:
  el toldo de la izquierda  es una estoa: columnas dóricas, pared de cal al fondo y techo de teja del reino, con un paño colgado adelante
  el toldo en punta         lleva la greca en el borde, y lo levanta una columna
  los toneles y cajones     son tinajas y ánforas
  en la plaza               una herma, el pilar con cabeza que cuidaba los mercados, y un banco de mármol
Semillas 3320 en adelante. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import compartido as C  # noqa: E402
import fuerte as F  # noqa: E402
import malla  # noqa: E402
import obra as O  # noqa: E402
import partes as G  # noqa: E402
import taller  # noqa: E402
from compartido import cerca, puesto  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, uvr  # noqa: E402

N = C.neutro("mercado")
P, en = N.P, N.en
ESTOA = (-.735, .905, 13)                     # el medio y el giro
W, FD, ZF, ZL, ZB = 1.06, .60, .985, 1.36, 1.06      # ancho y fondo de columna a pared; el alero de adelante, la cumbrera y el de atrás
_c, _s = math.cos(math.radians(-ESTOA[2])), math.sin(math.radians(-ESTOA[2]))


def de_la_estoa(x, y, z=0.0):
    return V((ESTOA[0] + x * _c - y * _s, ESTOA[1] + x * _s + y * _c, z))


# El volado que mueve el viento cuelga del borde de adelante del techo: al_viento() pregunta dónde está con esto
N.sup_a = lambda u, v: de_la_estoa(-W / 2 + .03 + (W - .06) * u, -FD / 2 - .062, ZF - .012)


@pieza
def estoa(m):
    """La galería de columnas donde se vendía a la sombra. Atrás, la pared de cal; el techo, de teja del reino, cae más del lado de la plaza."""
    with puesto(m, *ESTOA[:2], 0, -ESTOA[2]):
        C.losa(m, (0, 0, -.02), W + .10, FD + .12, .045, por(C.SILLAR, .92))
        for i in range(4):
            x = -W / 2 + .055 + (W - .11) * i / 3
            G.columna(m, (x, -FD / 2, .022), .044, ZF - .085, tono=por(C.MARMOL, 1.05), acanalada=True)
        for s in (-1, 1):
            G.columna(m, (s * (W / 2 - .055), .0, .022), .044, ZF - .085, tono=por(C.MARMOL, 1.0))
            m.bloque((s * (W / 2 - .05), 0, ZF - .025), (.10, FD - .10, .078), "losas", .007, tono=por(C.SILLAR, 1.0))
        C.losa(m, (0, -FD / 2, ZF - .064), W + .02, .110, .078, por(C.SILLAR, 1.06))
        F.cuadros(m, (-W / 2, -FD / 2 - .055), (1, 0), W, ZF - .026, 9, .056, .003)
        y = FD / 2
        C.pared(m, (W / 2, y + .045), (-W / 2, y + .045), 0, ZB, G.CREMA, zocalo=.20)
        C.pared(m, (-W / 2, y - .02), (W / 2, y - .02), 0, ZB, por(G.OCRE, .80), zocalo=0)
        C.faja(m, (-W / 2, y - .020), (W / 2, y - .020), .70, .82)
        for s in (-1, 1):
            m.bloque((s * (W / 2 + .010), y + .012, ZB / 2), (.055, .085, ZB), "marmol", .008, tono=C.MARMOL, sin=("z-",))
        y0, y1, yl, x = -FD / 2 - .100, FD / 2 + .110, .10, W / 2 + .060
        with C.del_reino():
            G.aguada(m, (-x, y0, ZF + .010), (x, y0, ZF + .010), (-x, yl, ZL), (x, yl, ZL), sem=31.0, costados=True)
            G.aguada(m, (x, y1, ZB - .010), (-x, y1, ZB - .010), (x, yl, ZL), (-x, yl, ZL), sem=32.0, costados=True)
            G.cobijera(m, [(-x, yl, ZL + .034), (x, yl, ZL + .034)])
        for s in (-1, 1):                       # los hastiales, abiertos hasta la viga: dos pares y su tirante
            for ya, za in ((y0 + .05, ZF), (y1 - .05, ZB)):
                m.viga((s * (W / 2), ya, za + .010), (s * (W / 2), yl, ZL - .015), .050, .050, tono=por(G.CEDRO, .85), bisel=.15)
            m.viga((s * (W / 2), -FD / 2, ZB - .02), (s * (W / 2), FD / 2, ZB - .02), .050, .050, tono=por(G.CEDRO, .85), bisel=.15)
            F.palmeta(m, (s * (x - .01), yl, ZL + .045), .130, (s * .35, -1, 0))
            F.palmeta(m, (s * (x - .03), y0 + .02, ZF + .035), .085)


@pieza
def guarda_punta(m):
    """La greca en el ruedo del toldo en punta."""
    n = cerca(9, 5)
    for k in range(5):
        f, u = N.sup_b(k), m.r.uniform(.1, 1)
        L = (N.PUNTAS_B[N.ORDEN_B[k]] - N.PUNTAS_B[N.ORDEN_B[(k + 1) % 5]]).length
        m.grilla(lambda i, j: (f(.02 + .96 * i / n, .885 + .085 * j) + ARRIBA * .007, uvr("guarda", u + L * i / n, .008 + .127 * j), (1.15, 1.12, 1.05)), n, 1, hacia=(0, 0, 1))


@pieza
def columna_del_toldo(m):
    """Lo que levanta la punta: abajo una columna de mármol, y de ahí para arriba el asta."""
    a, b, r = N.PALOS["punta"]
    m.bloque((a.x, a.y, .012), (.19, .19, .050), "piedra", .008, tono=por(C.CLARA, .92), sin=("z-",))
    G.columna(m, (a.x, a.y, .03), .056, .96, tono=por(C.MARMOL, 1.02), acanalada=True)
    m.tubo(a + ARRIBA * .95, b, r, r * .85, 8, tono=por(F.FRESNO, .85), segs=2, combado=.004)


@pieza
def sogas(m):
    """Las del mapa: la del medio, la larga de la derecha y la corta del este; y las que sostienen el toldo en punta."""
    g = N.PALOS["gancho"][1] + V((-.100, -.022, .150))
    N.atar(m, "gancho", g)
    N.atar(m, "larga", N.PUNTAS_B["s"] + V((0, .014, .002)))
    N.atar(m, "este", N.en_palo("este", .96))
    N.atar(m, "norte", N.PUNTAS_B["ne"])
    N.atar(m, "gancho_atras", N.en_palo("gancho", 1.62))
    for cual, h, a in (("gancho", 1.60, de_la_estoa(W / 2 + .03, .10, ZL + .03)), ("este", .95, N.PUNTAS_B["e"]), ("gancho", 1.30, N.PUNTAS_B["no"])):
        p = N.en_palo(cual, h)
        N.nudo(m, p, N.PALOS[cual][1] - N.PALOS[cual][0], N.PALOS[cual][2] * 1.02, 4)
        N.soga(m, p, a, .0105, .0)
    N.soga(m, g.lerp(N.ESTACAS["gancho"] + ARRIBA * .105, .43), N.PUNTAS_B["o"], .0105, .0)


@pieza
def pithos(m, x, s, h, dentro=None, tono=(1.02, .96, .90)):
    """La tinaja grande de barro; abierta y llena, o con su tapa."""
    G.tinaja(m, P(x, s), h, tono=tono, tapa=dentro is None)
    if dentro:
        N.monton(m, P(x, s, h * .955), h * .235, .030, "granos", dentro)


@pieza
def banco(m):
    G.banco(m, P(.30, 1.40), .34, .06, .095)
    G.anfora(m, P(.24, 1.40, .095), .15)


ENTERAS = (*N.ENTERAS, "columna", "anfora", "tinaja", "pithos", "palmeta", "herma", "banco")


def armar():
    m = Malla(3320)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    estoa(m); van("estoa")
    N.toldo_punta(m)
    N.ribete_punta(m)
    guarda_punta(m)
    N.collar(m); van("punta")
    for cual in ("gancho", "este"):
        N.palo(m, cual)
    N.gancho(m)
    columna_del_toldo(m); van("palos")
    sogas(m); van("sogas")
    N.puesto_comida(m); van("comida")
    N.puesto_oficios(m); van("oficios")
    N.entre_puestos(m)
    N.tendal(m); van("entre puestos")
    pithos(m, 1.275, -.015, .44, N.HARINA)
    F.herma(m, -1.36, -.44, 20)
    with en(m, -.965, .615, -14):
        N.cajon(m, .34, .34, .27, dentro="piedras")
    van("tinaja, herma y cajón")
    N.alfombra_suelo(m, -1.265, -.10, .56, .27, -62)
    G.anfora(m, P(-1.275, -.255), .46)
    G.anfora(m, P(-1.33, .070), .40)
    N.anfora(m, -.875, -.455, .092, .27); van("ánforas")
    N.balanza(m, P(-1.0, .175), .60, .190, .088, 4, .10, tripode=True, cargas=(N.MANZANA, "pesa")); van("balanza")
    N.rollo_de_soga(m, -.25, 1.40)
    N.mazo(m, .66, 1.09)
    N.brasero(m, 1.17, -.41); van("soga, mazo y brasero")
    sueltos = {n: Malla(3323 + i) for i, n in enumerate(N.SUELTOS) if n != "camello"}
    N.carro(sueltos["carro"], 0, 0, N.SUELTOS["carro"][2])
    N.carga(sueltos["carro"], 0, 0, N.SUELTOS["carro"][2])
    q = sueltos["toneles"]
    with en(q, 0, 0, N.SUELTOS["toneles"][2]):
        pithos(q, -.305, -.190, .43, N.ACEITUNA)
        pithos(q, .340, .025, .42, N.TRIGO, (1.10, .98, .86))
        pithos(q, -.040, .175, .40)
        G.anfora(q, P(.18, .24), .27)
    print("  " + ", ".join([*cuenta, *(f"{n} {q.tris}" for n, q in sueltos.items())]), flush=True)
    for q in (m, *sueltos.values()):
        O.cerrar(q, N.SEM, .012)
    N.plaza.revisar(m, N.plaza.DEL_MERCADO)
    N.revisar_variantes(m, {"camello": N.camello_echado.Bulto("lejos" if malla.BAJO else "juego", N.SUELTOS["camello"][2]), **sueltos})
    return {"mercado": m, **sueltos}


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/mercado_obra.py", juntas=ENTERAS, partes={"estoa": (.180, .560), "guarda_punta": (.620, .640)}, es={"columna_del_toldo": "palo"})
    obra.PRENDIDOS = {**obra.PRENDIDOS, "volado": (tuple(N.sup_a(.5, 0)), True)}
    taller.sacar("griega_mercado", armar, (1024, 1024), N.SEM, salida=etnia.carpeta(D), extras=lambda: (N.al_viento(), N.camello("juego")), extras_lejos=lambda: N.camello("lejos"),
                 lugares={n: (x, -s) for n, (x, s, _) in N.SUELTOS.items()},
                 obras=taller.con_obra({"mercado": obra}, sys.modules[__name__], C, F, G, O, N, N.plaza))
    N.anotar_variantes("edificios/edificio4_etnia3.tscn")
