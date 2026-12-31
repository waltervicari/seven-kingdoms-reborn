"""El mercado mogol: los mismos toldos, puestos y lugares que el de todos (arte/edificios/mercado.py), en un bazar de Agra.

Los toldos son shamianas: las franjas claras llevan los pétalos de loto de la piedra tallada, y el toldo en punta termina en un volado de ondas y un remate de
bronce. Los puestos son mostradores de arenisca con arcos de lóbulos; los toneles, vasijas grandes de cobre y de barro; el tapiz es el del reino. Atrás, dos pilares de
arenisca con bulbo de mármol. El camello, el carro, la balanza y la mercadería son los del neutro. Semillas 1220 a 1229. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import malla  # noqa: E402
import oficio as Q  # noqa: E402
import partes as T  # noqa: E402
import taller  # noqa: E402
from malla import ARRIBA, V, pieza, por, uvr  # noqa: E402
from oficio import MARMOL, OSCURA, ROJA, ROSADA, cerca  # noqa: E402

N = Q.neutro("mercado")
import obra as O  # noqa: E402
NOMBRE = "mogola_mercado"
N.uvr = uvr
CREMA = (1.36, 2.05, 2.05)                                             # sobre «talla»: los pétalos, claros

# ---------- lo que cambia del neutro ----------
N.BANDAS_A = [(0, .13, "manto"), (.13, .235, "talla"), (.235, .50, "manto"), (.50, .605, "talla"), (.605, .88, "manto"), (.88, 1, "talla")]
N.BANDAS_B = [(.045, .34, "manto"), (.34, .46, "talla"), (.46, .84, "manto"), (.84, 1, "talla")]
N.RIBETE = (1.35, .95, .40)
N.OSCURA, N.CLARA = (.70, .42, .30), (1.36, .90, .56)
_cosido, _objeto = N.pano_cosido, malla.Malla.objeto


def pano_cosido(m, f, us, v0, v1, nv, reg, ancho, largo, atraviesa):
    """Los paños del reino, como en el neutro; los claros, una cenefa de pétalos que corre a lo ancho."""
    if reg != "talla":
        return _cosido(m, f, us, v0, v1, nv, reg, ancho, largo, atraviesa)
    k = max(1, round(ancho * .105 / largo * 7)) / 7
    N.tela(m, lambda u, v: f(u, v) + ARRIBA * .003, us, N.rango(v0 - .004, v1 + (.004 if v1 < 1 else 0), nv), reg, lambda u, v: (k * u, .001 + .105 * min(1, max(0, (v - v0) / (v1 - v0)))), lambda u, v: por(CREMA, N._sol(f(u, v), 1.0)))


N.pano_cosido = pieza(pano_cosido)
_punta = N.ribete_punta


@pieza
def volado(m, k):
    """El borde en ondas de un lado del toldo en punta: cada onda, una lengua de tela del reino con su filo dorado."""
    f = N.sup_b(k)
    n = cerca(6, 4)
    fuera = lambda t: (f(t, 1) - V((N.PICO.x, N.PICO.y, f(t, 1).z))).normalized()
    for i in range(n):
        a, b, c = f(i / n, 1), f((i + 1) / n, 1), f((i + .5) / n, 1)
        o, h = fuera((i + .5) / n), .085
        q = [a, b, b - ARRIBA * h * .55, c - ARRIBA * h + o * .012, a - ARRIBA * h * .55]
        for sg in (1, -1):
            m.cara([p + o * .002 * sg for p in q], [uvr("manto", .3 + .12 * u + .2 * k, .1 + v) for u, v in ((0, 0), (1, 0), (1, .05), (.5, .085), (0, .05))], o * sg, (1.05 if sg > 0 else .6,) * 3)
        if not malla.BAJO:
            for p, r in ((q[2], q[3]), (q[3], q[4])):
                m.cara([p + o * .004, r + o * .004, r + o * .004 + ARRIBA * .014, p + o * .004 + ARRIBA * .014], [uvr("lienzo", .1, .1)] * 4, o, N.RIBETE)


def ribete_punta(m):
    _punta(m)
    for k in range(5):
        volado(m, k)


N.ribete_punta = ribete_punta

GRANDE = [(.50, 0), (.74, .10), (.98, .36), (1.02, .56), (.90, .78), (.74, .90), (.90, 1.0)]


@pieza
def tonel(m, x, s, r=.2, h=.34, dentro=None):
    """Donde el neutro tiene toneles, vasijas de boca ancha: de barro las del grano y de cobre batido las del agua. Sin nada adentro, la tapa de madera."""
    c = N.P(x, s)
    cobre = dentro in ("agua", "peces")
    reg, t = ("cobre", (1.15, 1.05, .95)) if cobre else ("revoque", por(T.BARRO, 1.05))
    t = por(t, m.r.uniform(.92, 1.08))
    q = GRANDE[::2] if malla.BAJO else GRANDE
    m.torno(c, [(r * .96 * a, h * b) for a, b in q], cerca(18, 22), reg, t)
    a = r * .96 * 1.02                                                    # la guarda blanca de la panza, en zigzag
    n, z0, z1 = cerca(18, 12), h * .44, h * .66
    for i in range(0 if cobre else n):
        p = lambda e, z: c + V((math.cos(2 * math.pi * e / n) * (a + .003), math.sin(2 * math.pi * e / n) * (a + .003), z))
        w = 1 / 7 * .5
        m.cara([p(i, z0), p(i + 1, z0), p(i + 1, z1), p(i, z1)], [uvr("guarda", *q_) for q_ in ((i * w, .080), (i * w + w, .080), (i * w + w, .004), (i * w, .004))], V((math.cos(2 * math.pi * (i + .5) / n), math.sin(2 * math.pi * (i + .5) / n), 0)), (1.1, 1.1, 1.1))
    for z in cerca((.30, .74), ()) if cobre else ():
        rr = r * .96 * (.94 if z < .5 else .94)
        m.torno(c + ARRIBA * h * z, [(rr - .006, -.008), (rr + .010, 0), (rr - .006, .008)], 18, reg, por(t, 1.15))
    rb = r * .96 * .90
    m.torno(c + ARRIBA * h, [(rb, 0), (rb - .022, .006), (rb - .032, -.05)], cerca(18, 22), reg, por(t, .75))
    ri = rb - .028
    if dentro is None:
        m.torno(c + ARRIBA * (h + .004), [(rb + .006, -.004), (rb + .006, .016), (.03, .020), (.030, .040), (.020, .056), (.001, .058)], cerca(18, 22), "tabla", (1.05, .70, .46))
    elif dentro == "peces":
        N.monton(m, c + ARRIBA * (h - .062), ri, .02, "liquido", .9)
        for i in range(8):
            g = 2.4 * i + m.r.uniform(-.3, .3)
            N.pez(m, c + V((math.cos(g) * ri * (.18 + .062 * i), math.sin(g) * ri * (.18 + .062 * i), h - .034 + .008 * (i % 3))), .5 + m.r.uniform(-.75, .75) + math.pi * (i % 2), ri * m.r.uniform(.80, 1.05))
    elif dentro == "agua":
        z, k = c + ARRIBA * (h - .045), cerca(16, 11)
        m.cara([z + V((ri * math.cos(2 * math.pi * i / k), ri * math.sin(2 * math.pi * i / k), 0)) for i in range(k)], [uvr("liquido", .16 + .07 * math.cos(2 * math.pi * i / k), .08 + .07 * math.sin(2 * math.pi * i / k)) for i in range(k)], ARRIBA, (.95, 1.0, 1.1))
        p = z + V((-.030, .020, .012))
        N.vasija(m, p - ARRIBA * .018, .036, .032, N.CUENCO, "cobre", 1.1, 10)
        m.tubo(p + V((.030, .006, .010)), c + V((ri * .86, .070, h + .030)), .0075, .0065, 5, tono=T.MARCO)
    else:
        N.monton(m, c + ARRIBA * (h - .045), ri, .075, "granos", dentro, .7 if dentro in (N.MANZANA, N.ACEITUNA) else 1.7)


@pieza
def mesa(m, largo, fondo, alto):
    """El mostrador de arenisca: tres arcos de lóbulos adelante y la tapa de mármol."""
    a, b = largo / 2 - .03, fondo / 2 - .035
    lado = (V((-a, -b, 0)), V((1, 0, 0)), 2 * a)
    w = 2 * a / 3
    Q.muros(m, 2 * a, 2 * b, 0, alto - .035, ROJA, sur=[(w * i + .055, .035, w - .11, .195) for i in range(3)])
    for i in range(3):
        T.arco(m, lado, w * i + .055, .035, w - .11, .195, .016, "arenisca", MARMOL, .010, umbral=False, lobulos=2)
    k = cerca(4, 2)
    for i in range(k):
        m.bloque((-largo / 2 + largo * (i + .5) / k, 0, alto - .019), (largo / k - .002, fondo, .040), "arenisca", cerca(.006, 0), tono=por(MARMOL, m.r.uniform(.90, 1.0)), sin=("z-",))


@pieza
def tinaja(m, x, s, r, h, tono=1.0):
    """Los cántaros del agua, uno encima del otro, como en las casas."""
    c, z = N.P(x, s), 0.0
    for k in (1.0, .80, .60):
        T.cantaro(m, c + ARRIBA * z, r * k * 1.06)
        z += r * k * 1.06 * 1.70


N.tonel, N.mesa, N.tinaja = tonel, mesa, tinaja


@pieza
def pilar(m, x, s, h, r=.062):
    """Un pilar de arenisca de ocho lados, con anillos de mármol y el bulbo blanco: el del cartel de la mina."""
    c = N.P(x, s)
    m.torno(c - ARRIBA * .02, [(r * 1.5, 0), (r * 1.5, .10), (r * 1.15, .135)], 8, "arenisca", OSCURA, fase=math.pi / 8)
    Q.minarete(m, c.x, c.y, lambda z: r * (1.08 - .22 * z / h), .11, h, [h * .40, h * .72], ROJA, 8, .20)
    m.torno(c + ARRIBA * h, [(r * .82, -.030), (r * 1.45, 0), (r * 1.48, .020), (r * .9, .024), (r * .82, .050)], 10, "arenisca", ROSADA)
    Q.cupula(m, c + ARRIBA * (h + .046), r * 1.22, 8)


@pieza
def bola(m, cual):
    """La punta de cada palo: un remate de bronce."""
    a, b, r = N.PALOS[cual]
    m.torno(b - ARRIBA * .01, [(r * 1.1, 0), (r * 1.3, .012), (r * .6, .026), (r * 1.35, .052), (r * 1.0, .078), (r * .3, .096), (.002, .135)], 9, "bronce", (1.35, 1.15, .80))


ENTERAS = (*N.ENTERAS, "mesa", "pilar", "bola", "volado", "cantaro", "cupula")
_tendal_neutro = N.tendal


def _tendal(m):
    """La vara del fondo del neutro y, con ella, lo que es sólo nuestro: los pilares de atrás y los remates."""
    _tendal_neutro(m)
    pilar(m, -.62, -1.40, .60)
    pilar(m, .52, -1.44, .70)
    for cual in ("adelante", "tornapunta", "atras", "este"):
        bola(m, cual)


def armar():
    antes = N.Malla
    N.Malla, N.tendal = Q.Arenisca, _tendal
    try:
        nodos = N.armar()
    finally:
        N.Malla, N.tendal = antes, _tendal_neutro
    return {NOMBRE if n == "mercado" else n: m for n, m in nodos.items()}


def viento():
    """El material de lo que mueve el viento: el del neutro para las telas del reino, y con nuestro atlas para el tapiz."""
    s = etnia.carpeta(D)
    (s / f"{NOMBRE}_viento.tres").write_text(N.VIENTO)
    (s / f"{NOMBRE}_viento_suyo.tres").write_text(taller.suyos(N.VIENTO, D.NOMBRE))

    def objeto(m, nombre, material="normando", padre=None):
        return _objeto(m, nombre, f"{NOMBRE}_viento" if material == "mercado_viento" else material, padre)
    malla.Malla.objeto = objeto
    try:
        N.al_viento()
    finally:
        malla.Malla.objeto = _objeto


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/mercado_obra.py", juntas=(*ENTERAS, "arco", "torneado"), partes={"pilar": (.600, .660)}, es={"bola": "gancho"})
    taller.sacar(NOMBRE, armar, (1024, 1024), N.SEM, salida=etnia.carpeta(D), extras=lambda: (viento(), N.camello("juego")), extras_lejos=lambda: N.camello("lejos"),
                 lugares={n: (x, -s) for n, (x, s, _) in N.SUELTOS.items()},
                 obras=taller.con_obra({NOMBRE: obra}, sys.modules[__name__], N, Q, T, O, N.plaza))
    N.anotar_variantes("edificios/edificio4_etnia9.tscn")
