"""El mercado persa: los mismos toldos, puestos y lugares que el de todos (arte/edificios/mercado.py), en un bazar de la meseta.

Las franjas crudas de los toldos son acá cenefas de rosetas sobre turquesa. Los puestos son mostradores de adobe con sus arcos y su borde vidriado; los toneles,
tinajas grandes de vidriado verde agua; los tapices son los de sus casas. Atrás, donde el neutro no tiene nada, los dos pilares de barro en gradas que sostienen las
sogas. El camello, el carro, la balanza y la mercadería son los del neutro. Semillas 1220 a 1229. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import malla  # noqa: E402
import oficio as Q  # noqa: E402
import taller  # noqa: E402
from malla import ARRIBA, V, pieza, por, uvr  # noqa: E402
from oficio import ADOBE, CLARO, S, cerca, puesto  # noqa: E402

N = Q.neutro("mercado")
import obra as O  # noqa: E402
NOMBRE = "persa_mercado"

# ---------- lo que cambia del neutro ----------
# los tapices, los de sus casas: la franja «tapete»
N.REG = {**N.REG, "alfombra": N.REG["tapete"]}
N.uvr = lambda reg, u, v: uvr("tapete" if reg == "alfombra" else reg, u, v)
N.BANDAS_A = [(0, .12, "manto"), (.12, .27, "azulejo"), (.27, .60, "manto"), (.60, .75, "azulejo"), (.75, 1, "manto")]
N.BANDAS_B = [(.045, .44, "manto"), (.44, .62, "azulejo"), (.62, 1, "manto")]
N.RIBETE = (.95, .80, .50)
N.OSCURA, N.CLARA = (.86, .62, .44), (1.50, 1.12, .74)               # álamo y nogal
_cosido, _objeto = N.pano_cosido, malla.Malla.objeto


def pano_cosido(m, f, us, v0, v1, nv, reg, ancho, largo, atraviesa):
    """Los paños del reino, como en el neutro; los otros, una cenefa de rosetas que corre a lo ancho."""
    if reg != "azulejo":
        return _cosido(m, f, us, v0, v1, nv, reg, ancho, largo, atraviesa)
    k = max(1, round(ancho * .2115 / largo * 7)) / 7                    # un número entero de rosetas
    N.tela(m, lambda u, v: f(u, v) + ARRIBA * .003, us, N.rango(v0 - .004, v1 + .004, nv), reg, lambda u, v: (k * u, .001 + .2115 * min(1, max(0, (v - v0) / (v1 - v0)))), lambda u, v: N._sol(f(u, v), 1.10))


N.pano_cosido = pieza(pano_cosido)

GRANDE = [(.52, 0), (.78, .14), (1.0, .42), (1.02, .62), (.92, .82), (.80, .92), (.92, 1.0)]


@pieza
def tonel(m, x, s, r=.2, h=.34, dentro=None):
    """Donde el neutro tiene toneles, tinajas de boca ancha, vidriadas de turquesa. dentro = qué tienen; si no, van tapadas con un cuero atado."""
    c = N.P(x, s)
    t = por((1.05, 1.05, 1.05), m.r.uniform(.88, 1.10))
    q = GRANDE[::2] if malla.BAJO else GRANDE
    m.torno(c, [(r * .96 * a, h * b) for a, b in q], cerca(18, 22), "vidriado", t)
    for z, a in cerca(((.30, .93), (.72, 1.0)), ()):                    # dos cordones de barro
        m.torno(c + ARRIBA * h * z, [(r * .96 * a - .004, -.010), (r * .96 * a + .010, 0), (r * .96 * a - .004, .010)], 18, "barro", (1.02, .74, .52))
    rb = r * .96 * .92
    m.torno(c + ARRIBA * h, [(rb, 0), (rb - .022, .006), (rb - .032, -.05)], cerca(18, 22), "vidriado", por(t, .8))
    ri = rb - .028
    if dentro is None:
        m.torno(c + ARRIBA * (h + .004), [(rb + .010, -.040), (rb + .008, .004), (rb * .5, .020), (.001, .016)], cerca(18, 22), "lienzo", (.92, .66, .42))
        N.nudo(m, c + ARRIBA * (h - .026), ARRIBA, rb + .004, 2)
    elif dentro == "peces":
        N.monton(m, c + ARRIBA * (h - .062), ri, .02, "liquido", .9)
        for i in range(8):
            a = 2.4 * i + m.r.uniform(-.3, .3)
            N.pez(m, c + V((math.cos(a) * ri * (.18 + .062 * i), math.sin(a) * ri * (.18 + .062 * i), h - .034 + .008 * (i % 3))), .5 + m.r.uniform(-.75, .75) + math.pi * (i % 2), ri * m.r.uniform(.80, 1.05))
    elif dentro == "agua":
        z, k = c + ARRIBA * (h - .045), cerca(16, 11)
        m.cara([z + V((ri * math.cos(2 * math.pi * i / k), ri * math.sin(2 * math.pi * i / k), 0)) for i in range(k)], [uvr("liquido", .16 + .07 * math.cos(2 * math.pi * i / k), .08 + .07 * math.sin(2 * math.pi * i / k)) for i in range(k)], ARRIBA, (.95, 1.0, 1.1))
        p = z + V((-.030, .020, .012))
        N.vasija(m, p - ARRIBA * .018, .036, .032, N.CUENCO, "cobre", 1.1, 10)
        m.tubo(p + V((.030, .006, .010)), c + V((ri * .86, .070, h + .030)), .0075, .0065, 5, tono=S.ALAMO)
    else:
        N.monton(m, c + ARRIBA * (h - .045), ri, .075, "granos", dentro, .7 if dentro in (N.MANZANA, N.ACEITUNA) else 1.7)


@pieza
def mesa(m, largo, fondo, alto):
    """El mostrador de adobe: tres nichos en arco adelante y la tapa de barro con su canto de turquesa."""
    a, b = largo / 2 - .03, fondo / 2 - .035
    for i in range(3):
        S.pared_arco(m, V((-a + 2 * a * i / 3, -b, 0)), V((1, 0, 0)), 2 * a / 3, alto - .035, a / 3, .17, .20, ADOBE, fondo=.05, hs=.5)
    S.muros(m, 2 * a, 2 * b, 0, alto - .035, por(ADOBE, .95), sin="s", talud=0)
    k = cerca(4, 2)
    for i in range(k):
        m.bloque((-largo / 2 + largo * (i + .5) / k, 0, alto - .019), (largo / k + .001, fondo, .040), "barro", cerca(.008, 0), tono=por(CLARO, m.r.uniform(.96, 1.04)), sin=("z-",))
    k = round(largo / cerca(.11, .22))
    for i in range(k):                                    # el canto, por debajo del paño que cuelga
        m.bloque((-largo / 2 + largo * (i + .5) / k, -fondo / 2 + .002, alto - .020), (largo / k - .004, .012, .034), "vidriado", 0, tono=S._vidrio(m), sin=("y+",))


@pieza
def tinaja(m, x, s, r, h, tono=1.0):
    """Las altas, de barro con la panza vidriada."""
    c = N.P(x, s)
    N.vasija(m, c, r, h, N.TINAJA, "vidriado", por((1.05, 1.05, 1.05), tono), 16)
    m.torno(c, [(r * .70, -.002), (r * .72, h * .10), (r * .80, h * .20)], 16, "barro", (1.02, .74, .52))


@pieza
def alfombra_suelo(m, x, s, w, d, giro, tono=1.0):
    S.alfombra(m, N.P(x, s, .004), w, d, math.radians(giro))


N.tonel, N.mesa, N.tinaja, N.alfombra_suelo = tonel, mesa, tinaja, alfombra_suelo


@pieza
def pilar(m, x, s, h, a=.15):
    """Un pilar de adobes que se angosta, con la cinta de rosetas y la punta en gradas del reino: el del cartel de la mina."""
    c = N.P(x, s)
    with puesto(m, c.x, c.y):
        k = cerca(7, 3)
        for i in range(k):
            w = a * (1.12 - .24 * i / (k - 1))
            m.bloque((0, 0, h * (i + .5) / k - .01), (w, w, h / k + .002), "adobe", cerca(.012, 0), m.r.uniform(-.03, .03), tono=por(S.CRUDO, m.r.uniform(.92, 1.10)), sin=("z-",))
        S.friso(m, a * .90, a * .90, h - .010, .080, 0, 0, .010, tono=1.08)
        m.bloque((0, 0, h + .015), (a * 1.2, a * 1.2, .046), "barro", .010, tono=CLARO, sin=("z-",))
        for f, z in ((.95, .062), (.62, .108), (.30, .150)):
            m.bloque((0, 0, h + z), (a * f, a * f, .050), "pintado", cerca(.008, 0), tono=S.REINO, sin=("z-",))


@pieza
def bola(m, cual):
    """La punta de cada palo: una perilla de turquesa."""
    a, b, r = N.PALOS[cual]
    m.torno(b - ARRIBA * .01, [(r * 1.1, 0), (r * 1.25, .012), (r * .7, .024), (r * 1.45, .055), (r * 1.2, .085), (.002, .115)], 9, "vidriado", (1.05, 1.05, 1.05))


ENTERAS = (*N.ENTERAS, "mesa", "pilar", "bola")


def armar():
    antes = N.Malla
    N.Malla, N.tendal = Q.Barro, _tendal
    try:
        nodos = N.armar()
    finally:
        N.Malla, N.tendal = antes, _tendal_neutro
    return {NOMBRE if n == "mercado" else n: m for n, m in nodos.items()}


_tendal_neutro = N.tendal


def _tendal(m):
    """La vara del fondo del neutro y, con ella, lo que es sólo nuestro: los pilares de atrás y las perillas."""
    _tendal_neutro(m)
    pilar(m, -.62, -1.40, .62)
    pilar(m, .52, -1.44, .72)
    for cual in ("adelante", "tornapunta", "atras", "este"):
        bola(m, cual)


def viento():
    """El material de lo que mueve el viento: el del neutro para las telas del reino, y con nuestro atlas para los tapices."""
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
    obra = Variante(etnia.RAIZ / "arte/edificios/mercado_obra.py", juntas=(*ENTERAS, "torneado"), partes={"pilar": (.600, .660)}, es={"bola": "gancho"})
    taller.sacar(NOMBRE, armar, (1024, 1024), N.SEM, salida=etnia.carpeta(D), extras=lambda: (viento(), N.camello("juego")), extras_lejos=lambda: N.camello("lejos"),
                 lugares={n: (x, -s) for n, (x, s, _) in N.SUELTOS.items()},
                 obras=taller.con_obra({NOMBRE: obra}, sys.modules[__name__], N, Q, S, O, N.plaza))
    N.anotar_variantes("edificios/edificio4_etnia5.tscn")
