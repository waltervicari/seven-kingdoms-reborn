"""La mina normanda de 3x3: el cerro, la vía, la vagoneta y el cartel en los mismos lugares que la neutra (arte/edificios/mina.py), hecha por la gente de
sus casas y su fuerte. Lo que cambia es lo que se ve de lejos:
  la boca          un arco de piedra labrada; arriba, un hastial de barro encalado y madera, y techo de paja empinado, como el de las casas
  el cartel        una percha con tejadillo de tablilla y tres gonfalones del reino con su cruz, y un escudo de cometa en cada poste
  la entrada chica una casilla de mampostería blanqueada con techo de tablilla
  el cerro         piedra caliza, tostada, con la misma forma
La lleva sólo el reino de un rey normando (edificio6_etnia1.tscn): el neutro queda para los demás. Usa sólo el atlas de base.
Medidas en casilleros, frente al sur (-Y), Z arriba. Semilla 760. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).parent), str(pathlib.Path(__file__).parents[1] / "edificios")]
import numpy as np  # noqa: E402

import casas as C  # noqa: E402
import malla  # noqa: E402
import mina as N  # noqa: E402
import objetos as ob  # noqa: E402
import obra as O  # noqa: E402
import taller  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, uvr  # noqa: E402

S = N.S
CALIZA = {N.CLARA: (1.15, 1.02, .85), N.MEDIA: (.88, .74, .58), N.PIZARRA: (.30, .27, .24), N.OCRE: (1.00, .81, .60)}
N.CAPAS = [(s, CALIZA.get(t), d) for s, t, d in N.CAPAS]
SILLAR, MAMPO = (1.20, 1.13, 1.02), (1.42, 1.35, 1.22)
_huecos = N._huecos


def cerca(si, no):
    return no if malla.BAJO else si


def _con_techos(P):
    """Lo que el neutro deja libre de roca y, además, el lugar de los dos techos, que acá son más altos."""
    c, d, n, _ = N._boca()
    q = P - np.array(c)
    u, v = np.abs(q @ np.array(d)), q @ np.array(n)
    x, sur, z = P[..., 0], -P[..., 1], P[..., 2]
    boca = np.max([u - .56, z - 1.56 + u, -v - .52, v - 1.0], axis=0)
    chica = np.max([np.abs(x + 1.27) - .31, -.27 - sur, sur - 1.0, z - .92], axis=0)
    return np.min([_huecos(P), boca, chica], axis=0)


N._huecos = _con_techos


class puesto:
    """with puesto(m, x, y, z, giro): lo que se arma adentro queda corrido y girado."""

    def __init__(s, m, x=0.0, y=0.0, z=0.0, giro=0.0):
        s.m, s.G = m, O.en(x, y, giro, z)

    def __enter__(s):
        s.M = s.m.M
        s.m.M = s.M @ s.G

    def __exit__(s, *_):
        s.m.M = s.M


def en_la_boca(m):
    """Lo que se arma adentro va con el origen en el medio de la boca, al ras del suelo, y la boca mirando a -Y."""
    c, e, _, _ = N._boca()
    return puesto(m, c.x, c.y, 0, math.degrees(math.atan2(e.y, e.x)))


# ---------- la boca ----------
R, IMPOSTA, PISO = .320, .515, .925          # el radio del arco, a qué alto arranca y dónde empieza el hastial
MEDIO, HONDO = .445, .52                     # la mitad del ancho de la casilla y cuánto se mete
PEND = 1.02
LADOS = ((V((-MEDIO, HONDO, 0)), V((0, -1, 0))), (V((MEDIO, 0, 0)), V((0, 1, 0))))      # la pared del oeste y la del este


@pieza
def boca(m):
    """El arco de medio punto: jambas de sillares trabados, dovelas y el paño de piedra alrededor. Atrás, los marcos de madera del socavón."""
    n = cerca(16, 8)
    alto = lambda x: IMPOSTA + math.sqrt(max(0, (R + .03) ** 2 - x * x)) if abs(x) < R + .03 else 0
    for i in range(n):                                    # el paño, por tiras: de la curva para arriba
        a, b = -MEDIO + 2 * MEDIO * i / n, -MEDIO + 2 * MEDIO * (i + 1) / n
        q = [(a, alto(a)), (b, alto(b)), (b, PISO), (a, PISO)]
        m.cara([(x, 0, z) for x, z in q], [uvr("mampo", 2 + x, .80 - z * .8) for x, z in q], (0, -1, 0), MAMPO)
    for s in (-1, 1):
        z, k = -.02, 0
        while z < IMPOSTA - .02:
            h = min(IMPOSTA - z, m.r.uniform(.095, .125))
            w = .150 if k % 2 else .120
            m.bloque((s * (R + w / 2 - .004), .012, z + h / 2), (w, .115 + .010 * (k % 2), h - .004), "sillar", .010, tono=por(SILLAR, m.r.uniform(.86, 1.08)), jit=.003)
            z, k = z + h, k + 1
        m.bloque((s * (R + .060), .005, IMPOSTA + .012), (.160, .150, .038), "sillar", .008, tono=por(SILLAR, 1.06))
    C.arco(m, V((0, .012, 0)), V((1, 0, 0)), 0, IMPOSTA + .028, 2 * R, cerca(11, 7), .125, .085, 1.16)
    for y, a, z in ((.42, .325, .93), (.70, .305, .90), (.93, .295, .86)):
        for s in (-1, 1):
            m.viga((s * (a + .01), y, -.04), (s * a, y, z), .080, .075, arriba=(0, -1, 0), tono=m.r.uniform(.8, 1.05), segs=2, combado=.005, bisel=.2)
        m.viga((-a - .03, y, z + .042), (a + .03, y, z + .042), .080, .084, tono=m.r.uniform(.8, 1.05), segs=2, combado=.004, bisel=.2)
    m.cara([(x, .985, z) for x, z in ((-.35, -.02), (.35, -.02), (.35, 1.0), (-.35, 1.0))], [uvr("hueco", .1, .05)] * 4, (0, -1, 0), (.6, .6, .6))


@pieza
def costados_boca(m):
    """Las paredes de los costados: mampostería abajo y entramado con barro encalado arriba."""
    for o, d in LADOS:
        m.muro(o, d, HONDO, .50, "mampo", (), fondo=.05, tono=MAMPO)
        for _ in range(cerca(6, 3)):
            m.bloque(o + d * m.r.uniform(.06, HONDO - .06) + ARRIBA * m.r.uniform(.04, .44), (.11, .045, .07), "mampo", .014, math.atan2(d.y, d.x), tono=por(MAMPO, m.r.uniform(.68, .95)), jit=.006, sin=("y+",))
        C.pared(m, o, d, HONDO, .50, PISO, cal=C.CREMA, estilo="aspas", n=2)
        m.muro(o + V((-.055 if o.x > 0 else .055, 0, 0)) + d * HONDO, -d, HONDO, PISO, "mampo", (), fondo=.02, tono=por(MAMPO, .6))      # y por adentro


@pieza
def techo_boca(m):
    """El hastial de cal y madera y, encima, la paja: el techo de las casas del pueblo, en chico."""
    with puesto(m, 0, -.010):
        C.hastial(m, V((-MEDIO, 0, 0)), V((1, 0, 0)), 2 * MEDIO, PISO, PEND, C.CAL, estilo=1)
    m.viga((-MEDIO - .03, -.028, PISO + .002), (MEDIO + .03, -.028, PISO + .002), .075, .055, tono=C.mad(m), segs=2, combado=.004)
    with puesto(m, 0, .215):
        C.techo_paja(m, 2 * MEDIO, .47, PISO, PEND, alero=.045, hastial=.095, hund=.020, tono=C.DORADA, sem=7.3, esp=.080, nuevo=.10)


@pieza
def chapa_reino(m):
    """La tabla del color del reino, clavada en la viga del hastial."""
    m.tabla((-.215, -.075, 1.012), (.215, -.075, 1.008), .115, .018, (0, -1, 0), 1.25, x=1.0)
    for s in (-1, 1):
        m.viga((s * .205, -.080, .944), (s * .205, -.080, 1.076), .028, .026, arriba=(0, -1, 0), tono=.7, bisel=.15)


# ---------- el cartel ----------
ALTO_CARTEL = 2.42, 2.28


def _cartel():
    a, b = N.CARTEL
    d = (b - a).normalized()
    return a, b, d, d.cross(ARRIBA), (b - a).length


@pieza
def cartel(m):
    """La percha: dos postes sobre basas de sillar, la viga de arriba con su tejadillo de tablilla y las tornapuntas."""
    a, b, d, n, L = _cartel()
    ha, hb = ALTO_CARTEL
    giro = math.atan2(d.y, d.x)
    for q, h, s in ((a, ha, 1), (b, hb, -1)):
        m.bloque(q + ARRIBA * .055, (.185, .185, .14), "sillar", .016, giro, tono=por(SILLAR, m.r.uniform(.9, 1.0)), jit=.004, sin=("z-",))
        m.bloque(q + ARRIBA * .160, (.145, .145, .075), "sillar", .014, giro, tono=por(SILLAR, m.r.uniform(.95, 1.06)), jit=.003, sin=("z-",))
        m.viga(q + ARRIBA * .19, q + ARRIBA * h, .090, .086, arriba=n, tono=por(C.PARDA, m.r.uniform(.62, .72)), segs=2, combado=.006, bisel=.2)
        m.viga(q + ARRIBA * (h - .50) - n * .012, q + d * s * .30 + ARRIBA * (h - .17) - n * .012, .050, .055, arriba=n, tono=por(C.PARDA, .66), segs=2, combado=.012, caps=False)
    for z, g, o in ((-.13, .080, .055), (-.80, .056, -.005)):
        m.viga(a - d * .13 + n * o + ARRIBA * (ha + z), b + d * .13 + n * o + ARRIBA * (hb + z), g * .85, g, tono=por(C.PARDA, m.r.uniform(.66, .78)), segs=3, combado=.005, bisel=.2)
    p = lambda s, sale, z: a + d * (L * s) + n * sale + ARRIBA * (ha + (hb - ha) * s + z)
    for sg in (1, -1):                                    # el tejadillo
        s0, s1 = (-.13, 1.13) if sg > 0 else (1.13, -.13)
        m.tejado(p(s0, sg * .118, -.050), p(s1, sg * .118, -.050), p(s0, 0, .090), p(s1, 0, .090), C.TEJA_PLATA, None, None, u=1.2 + sg, grueso=.022, suelto=1.4)
    for s in (0, 1):                                      # lo que lo sostiene
        for sg in (1, -1):
            m.viga(p(s, sg * .105, -.065), p(s, 0, .063), .040, .034, tono=por(C.PARDA, .7), caps=False)
    O.cumbrera_tablas(m, p(-.135, 0, .100), p(1.135, 0, .100), .034, tono=1.3)


@pieza
def pano_cartel(m):
    """Tres gonfalones del reino, con su cruz y la punta en cola de golondrina, colgados de la viga."""
    a, b, d, n, L = _cartel()
    w = (L - .15) / 3
    for i in range(3):
        s = (.075 + w * (i + .5)) / L
        o = a + d * (L * s) + ARRIBA * (ALTO_CARTEL[0] + (ALTO_CARTEL[1] - ALTO_CARTEL[0]) * s - .175) + n * .085
        O.estandarte(m, o, d, w - .012, .60, tono=1.12)
        O.estandarte(m, o + n * .004, -d, w - .012, .60, tono=.8, vara=False)      # la otra cara
        for k in (-.32, 0, .32) if not malla.BAJO else ():
            m.tubo(o + d * w * k + n * .014, o + d * w * k + ARRIBA * .085 + n * .012, .007, n=5, reg="cuerda", tono=1.0)


@pieza
def escudos(m):
    """Un escudo de la guardia colgado de cada poste."""
    a, b, d, n, _ = _cartel()
    for q, z, reg in ((a, 1.28, "cometa"), (b, 1.14, "cometa2")):
        O.escudo_cometa(m, q + n * .085 + ARRIBA * z, n + ARRIBA * .12, .43, reg)


# ---------- la entrada chica ----------
@pieza
def entrada_chica(m):
    """Por donde salen los rieles: dos paredes de mampostería blanqueada, un marco de madera y techo de tablilla a dos aguas."""
    w, y0, y1 = .43, -.31, .19
    with puesto(m, -1.255, 0):
        for o, d in ((V((w / 2, y0, 0)), V((0, 1, 0))), (V((-w / 2, y1, 0)), V((0, -1, 0)))):
            m.muro(o, d, y1 - y0, .50, "mampo", (), fondo=.05, tono=MAMPO)
            for _ in range(cerca(5, 2)):
                m.bloque(o + d * m.r.uniform(.05, .45) + ARRIBA * m.r.uniform(.04, .42), (.10, .045, .065), "mampo", .014, math.atan2(d.y, d.x), tono=por(MAMPO, m.r.uniform(.68, .95)), jit=.006, sin=("y+",))
        for s in (-1, 1):
            m.viga((s * .180, y0 - .008, -.03), (s * .180, y0 - .008, .46), .070, .070, arriba=(0, 1, 0), tono=C.mad(m), segs=2, combado=.004)
        m.viga((-w / 2 - .03, y0 - .010, .490), (w / 2 + .03, y0 - .010, .488), .075, .070, tono=C.mad(m), bisel=.2)
        C.hastial(m, V((-w / 2, y0, 0)), V((1, 0, 0)), w, .515, .95, C.CAL)
        m.cara([(x, .165, z) for x, z in ((-w / 2, -.02), (w / 2, -.02), (w / 2, .52), (-w / 2, .52))], [uvr("hueco", .1, .05)] * 4, (0, -1, 0), (.7, .7, .7))
        with puesto(m, 0, (y0 + y1) / 2):
            C.techo_duro(m, w, y1 - y0, .515, .95, alero=.050, hastial=.060, hund=.012, tono=C.TEJA_PLATA, sem=5, suelto=1.4)


# ---------- lo que se usa ----------
@pieza
def herramientas(m):
    """Un pico y una pala contra la roca, otro pico contra la pared de la boca, y un barril de agua."""
    N.pico(m, S(.17, .895, .002), S(.20, .745, .470), (1, .3, .1))
    N.pala(m, S(.285, .90, .0), S(.275, .765, .44), (.2, -1, .3))
    N.pico(m, N._en_boca(.600, .002, .06), N._en_boca(.492, .455, .12), (.8, .5, .1))
    ob.barril(m, (1.36, -1.22, 0), .062, .145)


ENTERAS = (*N.ENTERAS, "escudo_cometa", "estandarte", "barril")
LUGARES = {}


def armar():
    m = Malla(760)
    m.madera = C.PARDA
    N._esculpir(15000, 7800)                            # un poco menos que el neutro: lo que se ahorra va a los techos y al cartel
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    N.corazon(m)
    N.penasco(m); van("cerro")
    N.derrumbe(m)
    desde = len(m.P)
    N.yuyos(m); van("derrumbe y yuyos")
    for p in m.P[desde:]:                               # con esta semilla, un yuyo se salía de la huella, de lejos, más de lo que se permite
        p.x, p.y = max(-1.61, min(1.61, p.x)), max(-1.61, min(1.61, p.y))
    with en_la_boca(m):
        boca(m)
        costados_boca(m)
        techo_boca(m)
        chapa_reino(m); van("boca")
    cartel(m)
    pano_cartel(m)
    escudos(m); van("cartel")
    N.durmientes(m)
    N.rieles(m); van("vía")
    N.vagoneta(m)
    N.carga(m); van("vagoneta")
    entrada_chica(m); van("entrada chica")
    N.canastos(m); van("canastos")
    herramientas(m)
    llama = N.farol(m)
    N.puntales(m); van("herramientas, farol y puntales")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 4, .010)
    N.bultos.revisar(m)
    LUGARES.update({"Llama": llama})
    return {"mina": m}


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(pathlib.Path(N.__file__).with_name("mina_obra.py"), juntas=ENTERAS, partes={"escudos": (.830, .850)})
    taller.sacar("normanda_mina", armar, (1024, 1024), 4, obras=taller.con_obra({"mina": obra}, sys.modules[__name__], N, C, O, ob))
    taller.anotar("edificios/edificio6_etnia1.tscn", LUGARES)
