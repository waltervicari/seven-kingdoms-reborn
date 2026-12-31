"""La mina vikinga de 3x3: el cerro, la vía, la vagoneta y el cartel en los mismos lugares que la neutra (arte/edificios/mina.py), hecha por la gente de
su fuerte y su sede. Lo que cambia es lo que se ve de lejos:
  la boca          una casita de troncos acostados con techo de turba muy empinado sobre corteza de abedul, y las dos tablas talladas que se cruzan
  el cartel        dos postes con cabeza de dragón que miran para afuera y, entre ellos, una vela a rayas del reino con una fila de escudos redondos
  la entrada chica un bote dado vuelta sobre dos paredes de piedra seca, como la casa del bote
  el cerro         granito gris y frío, con la misma forma
Medidas en casilleros, frente al sur (-Y), Z arriba. Semilla 4600. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import importlib.util
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import numpy as np  # noqa: E402

import fuerte as F  # noqa: E402    antes que el neutro, que pone adelante arte/normandos, donde hay otro fuerte.py
import malla  # noqa: E402
import obra as O  # noqa: E402
import partes as Q  # noqa: E402
import taller  # noqa: E402
import viviendas as W  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, uvr  # noqa: E402

_e = importlib.util.spec_from_file_location("mina_neutra", etnia.RAIZ / "arte/edificios/mina.py")      # este archivo también se llama mina
N = importlib.util.module_from_spec(_e)
_e.loader.exec_module(N)
S, cerca = N.S, F.cerca

GRANITO = {N.CLARA: (.98, .99, 1.00), N.MEDIA: (.69, .72, .75), N.PIZARRA: (.25, .26, .28), N.OCRE: (.80, .84, .74)}
N.CAPAS = [(s, GRANITO.get(t), d) for s, t, d in N.CAPAS]
TRONCO, ROBLE, BREA, VIGA = (1.16, .98, .78), (1.12, .92, .74), F.BREA, F.VIGA
_huecos = N._huecos


def _con_techos(P):
    """Lo que el neutro deja libre de roca y, además, el lugar de los dos techos, que acá son más altos."""
    c, d, n, _ = N._boca()
    q = P - np.array(c)
    u, v = np.abs(q @ np.array(d)), q @ np.array(n)
    x, sur, z = P[..., 0], -P[..., 1], P[..., 2]
    boca = np.max([u - .55, z - 1.52 + u, -v - .50, v - 1.0], axis=0)
    chica = np.max([np.abs(x + 1.27) - .31, -.27 - sur, sur - 1.0, z - .92], axis=0)
    return np.min([_huecos(P), boca, chica], axis=0)


N._huecos = _con_techos


def en_la_boca(m):
    """Lo que se arma adentro va con el origen en el medio de la boca, al ras del suelo, y la boca mirando a -Y."""
    c, e, _, _ = N._boca()
    return F.puesto(m, c.x, c.y, 0, math.degrees(math.atan2(e.y, e.x)))


# ---------- la boca ----------
MEDIA = .327                                 # del medio de la boca a cada jamba: la del neutro
ALERO, CUMBRE = .84, 1.43


@pieza
def boca(m):
    """Los marcos de troncos escuadrados que se meten en el cerro, y el del frente, con sus jambas talladas."""
    for y, a, alto, g in ((0, MEDIA, .90, .100), (.42, MEDIA, .90, .080), (.70, MEDIA - .02, .88, .075), (.93, MEDIA - .03, .86, .070)):
        for s in (-1, 1):
            m.viga((s * (a + .01), y, -.04), (s * a, y, alto), g, g * .95, arriba=(0, -1, 0), tono=por(ROBLE, m.r.uniform(.78, .98)), segs=2, combado=.005, bisel=.2)
        m.viga((-a - .025, y, alto + g * .55), (a + .025, y, alto + g * .55), g * 1.05, g * 1.1, tono=por(ROBLE, m.r.uniform(.8, 1.0)), segs=2, combado=.004, bisel=.2)
    for s in (-1, 1):
        m.viga((s * MEDIA, -.056, .02), (s * MEDIA, -.056, .84), .012, .086, arriba=(1, 0, 0), reg="talla", bisel=0, tono=por(VIGA, .98), caps=False)
    m.cara([(x, .985, z) for x, z in ((-.35, -.02), (.35, -.02), (.35, 1.0), (-.35, 1.0))], [uvr("hueco", .1, .05)] * 4, (0, -1, 0), (.6, .6, .6))


@pieza
def costados_boca(m):
    """Las paredes: troncos acostados, uno sobre otro, con las cabezas cortadas a hacha que asoman al frente."""
    k = cerca(9, 6)
    h = .86 / k
    for s in (-1, 1):
        for i in range(k):
            z, r = h * (i + .5) + .01, h * .54
            m.tubo((s * .408, -.055 - m.r.uniform(0, .05), z), (s * .405, .52, z + m.r.uniform(-.008, .008)), r, r * .92, 9, tono=por(TRONCO, m.r.uniform(.80, 1.12)), caps=(True, False), segs=1)


@pieza
def techo_boca(m):
    """Turba sobre corteza de abedul, a dos aguas y muy empinada, con las tablas del hastial cruzadas y talladas en cabeza de animal."""
    T = Q.techo_lomo(m, .99, .61, ALERO, CUMBRE, "turba", (1.10, 1.14, .92), bombeo=.03, arco=.03, panza=.20, esp=.075, canto_tono=(.95, .92, .80), sem=6.0, cy=.145, forro="abedul")
    k = cerca(9, 5)
    for i in range(k):                                   # el triángulo del frente, de tablas embreadas
        a, b = -.42 + .84 * i / k, -.42 + .84 * (i + 1) / k
        z = lambda x: max(.90, T.perfil(x, -.03) + .012)
        q = [(a, .93), (b, .93), (b, z(b))] + ([(0, z(0))] if a < 0 < b else []) + [(a, z(a))]
        if max(z(a), z(b)) > .95:
            m.cara([(x, -.030, max(.93, h)) for x, h in q], [uvr("tablon", .1 + h - .9, .01 + (x - a) * .8) for x, h in q], (0, -1, 0), por(BREA, m.r.uniform(.9, 1.3)))
    Q.tijeras(m, -.165, 1.03, ALERO - .06, CUMBRE - .005, sobra=.10, ancho=.082, tono=VIGA, s=.052)
    for y in (.02, .30):                                 # dos palos a caballo, que aprietan los tepes
        for s in (-1, 1):
            p, nn = T.sobre(y, s * .78, .014)
            c = V((0, y + s * .013, T.zc(y) + .020))
            m.tubo(p, c + (c - p).normalized() * .07, .013, .015, 6, reg="tablon", tono=Q.PALO, caps=(False, True))


# ---------- el cartel ----------
ALTO_CARTEL = 2.36, 2.24


def _cartel():
    a, b = N.CARTEL
    d = (b - a).normalized()
    return a, b, d, d.cross(ARRIBA), (b - a).length


@pieza
def cartel(m):
    """Dos palos de barco con su cabeza de dragón, que miran cada uno para su lado, la verga de donde cuelga la vela y la vara de abajo."""
    a, b, d, n, _ = _cartel()
    for q, h, s in ((a, ALTO_CARTEL[0], -1), (b, ALTO_CARTEL[1], 1)):
        m.tubo(q - ARRIBA * .06, q + ARRIBA * (h - .10), .054, .046, 9, tono=por(ROBLE, m.r.uniform(.72, .84)), segs=2, combado=.006, caps=(False, False))
        F.dragon(m, q + ARRIBA * h, d * s + n * .30, [(.0, -.24, .105, .088), (-.012, -.02, .108, .080), (.005, .10, .096, .070), (.070, .195, .086, .062), (.150, .245, .080, .056)], .135, segs=8, franja="talla", tono=por(VIGA, 1.04))
        O.atadura(m, q + ARRIBA * (h - .27), .056, 3)
        for i in range(4):
            g = m.r.uniform(0, 1) + i * 1.6
            N.cascote(m, q + V((math.cos(g), math.sin(g), 0)) * .098 - ARRIBA * .012, m.r.uniform(.036, .050), GRANITO[N.MEDIA], "roca", .8, 8)
    for z, r in ((-.14, .034), (-.76, .029)):
        p, q = a - d * .15 + n * .080 + ARRIBA * (ALTO_CARTEL[0] + z), b + d * .15 + n * .080 + ARRIBA * (ALTO_CARTEL[1] + z)
        m.tubo(p, q, r, r * .9, 8, tono=por(ROBLE, m.r.uniform(.86, 1.0)), segs=3, combado=.006)
        for e, h in ((a, ALTO_CARTEL[0]), (b, ALTO_CARTEL[1])):
            for s in (-1, 1) if not malla.BAJO else ():
                m.tubo(e + n * .118 + ARRIBA * (h + z - .045) - d * .05 * s, e + n * .118 + ARRIBA * (h + z + .045) + d * .05 * s, .011, n=5, reg="cuerda", tono=.8)


PAÑOS = [("manto", .24), ("lona", .085)] * 3 + [("manto", .24)]


@pieza
def pano_cartel(m):
    """La vela, a rayas del reino y de lino crudo, cosidas a lo largo: tirante arriba, con panza al medio y atada abajo."""
    a, b, d, n, L = _cartel()
    x0, largo = .065, L - .13
    esc, nv, sem = largo / sum(w for _, w in PAÑOS), cerca(8, 4), m.r.uniform(0, 40)

    def f(x, q):
        s = x / largo
        fr = abs(((s * 8) % 1) - .5) * 2                 # 1 en la atadura, 0 entre dos
        h = ALTO_CARTEL[0] + (ALTO_CARTEL[1] - ALTO_CARTEL[0]) * (x0 + x) / L
        pan = math.sin(math.pi * q) * math.sin(math.pi * s)
        pl = .010 * math.cos(2 * math.pi * s * 8) * abs(1 - 2 * q) ** 1.6 + .010 * malla.ruido((x * 3.2, q * 1.6, sem), 1.0, 2)
        cae = .016 * (1 - fr) ** 1.5
        return a + d * (x0 + x) + ARRIBA * (h - .180 - cae * (1 - q) - q * (.53 - cae)) + n * (.066 + .045 * pan + pl), 1.0 + 7 * pl - .08 * (1 - q) ** 6 + .05 * pan
    x = 0.0
    for reg, w in PAÑOS:
        w *= esc
        nu, u0 = cerca(max(2, round(w / .045)), max(1, round(w / .13))), m.r.uniform(.05, .9)
        for sg, corre in ((1, 0), (-1, -.005)):
            def g(i, j, x=x, w=w, u0=u0, reg=reg, sg=sg, corre=corre):
                p, k = f(x + w * i / nu, j / nv)
                k *= (.86 if i in (0, nu) and nu > 1 else 1) * (1 if sg > 0 else .7)
                return p + n * corre, uvr(reg, u0 + .53 * j / nv, .05 + w * i / nu), (k, k, k)
            m.grilla(g, nu, nv, hacia=n * sg)
        x += w
    for i in range(9) if not malla.BAJO else ():
        for q, sube in ((0, 1), (1, -1)):
            p = f(min(largo * .99, max(largo * .01, largo * i / 8)), q)[0]
            m.tubo(p - ARRIBA * sube * .010, p + ARRIBA * sube * .052 + n * .036, .0065, n=5, reg="cuerda", tono=1.0)


@pieza
def escudos(m):
    """La fila de escudos en la vara de abajo, como en la borda de un barco."""
    a, b, d, n, L = _cartel()
    for s in (.115, .305, .815, .935):
        h = ALTO_CARTEL[0] + (ALTO_CARTEL[1] - ALTO_CARTEL[0]) * s - .775
        Q.rodela(m, a + d * L * s + n * .128 + ARRIBA * h, n + ARRIBA * .30, .088)


@pieza
def pared_seca(m, x, y0, y1, alto, tono=(.60, .62, .66)):
    """Piedra de la zona apilada sin barro: hiladas chicas, trabadas y desparejas, cada piedra de un largo."""
    filas = 3 if malla.BAJO else 5
    h = alto / filas
    for f in range(filas):
        y = y0 - (.05 if f % 2 else 0)
        while y < y1 - .03:
            q = min(m.r.uniform(.10, .20) * (1.5 if malla.BAJO else 1), y1 + .02 - y)
            m.bloque((x + m.r.uniform(-.008, .008), y + q / 2, h * (f + .5)), (.112 * (1 - .05 * f) * m.r.uniform(.88, 1.1), q * .97, h * m.r.uniform(.94, 1.10)), "roca", .020, m.r.uniform(-.07, .07),
                     (m.r.uniform(-.07, .07), m.r.uniform(-.06, .06)), tono=por(tono, m.r.uniform(.74, 1.16)), jit=.013, sin=("z-",))
            y += q


# ---------- la entrada chica ----------
@pieza
def entrada_chica(m):
    """Un bote que ya no sirve, dado vuelta sobre dos paredes de piedra seca: por ahí salen los rieles."""
    x0, x1 = -1.455, -1.055
    for x in (x0, x1):
        pared_seca(m, x, -.36, .20, .47)
        m.tubo(S(x + (.045 if x == x0 else -.045), .36, -.03), S(x + (.045 if x == x0 else -.045), .36, .49), .030, .027, 7, tono=por(ROBLE, .85), caps=(False, False))
    m.viga(S(x0 - .02, .36, .490), S(x1 + .02, .36, .494), .055, .050, tono=por(ROBLE, .9), bisel=.2)
    m.cara([S(x0, -.17, -.02), S(x1, -.17, -.02), S(x1, -.17, .47), S(x0, -.17, .47)], [uvr("hueco", .1, .05)] * 4, S(0, 1), (.7, .7, .7))
    with F.puesto(m, -1.255, -.115, 0, 0):
        Q.casco(m, .80, .54, .485, .30, 6, (1.12, 1.08, 1.02), True, roda=.07, remiendos=((1, 2),))


# ---------- lo que se usa ----------
@pieza
def herramientas(m):
    """Un pico y una pala contra la roca, y otro pico contra la pared de troncos, al lado de los canastos."""
    N.pico(m, S(.17, .895, .002), S(.20, .745, .470), (1, .3, .1))
    N.pala(m, S(.285, .90, .0), S(.275, .765, .44), (.2, -1, .3))
    N.pico(m, N._en_boca(.600, .002, .06), N._en_boca(.478, .455, .12), (.8, .5, .1))


def piedra_con_runas(m):
    """La piedra de los muertos de la mina, la misma del pueblo."""
    m.pegar(W.COSAS["estela"](), O.en(1.30, -1.27, -8, 0, .62))


ENTERAS = (*N.ENTERAS, "dragon", "rodela", "casco")
LUGARES = {}


def armar():
    m = Malla(4600)
    N._esculpir(15500, 8200)                            # un poco menos que el neutro: lo que se ahorra va a los techos y al cartel
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    N.corazon(m)
    N.penasco(m); van("cerro")
    N.derrumbe(m)
    N.yuyos(m); van("derrumbe y yuyos")
    with en_la_boca(m):
        boca(m)
        costados_boca(m)
        techo_boca(m)
    N.chapa_reino(m); van("boca")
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
    piedra_con_runas(m)                                 # ya viene horneada
    N.bultos.revisar(m)
    LUGARES.update({"Llama": llama})
    return {"mina": m}


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/mina_obra.py", juntas=(*ENTERAS, "piedra_con_runas"), partes={"escudos": (.830, .850)})
    taller.sacar("vikinga_mina", armar, (1024, 1024), 4, salida=etnia.carpeta(D), obras=taller.con_obra({"mina": obra}, sys.modules[__name__], N, F, Q, W, O, N.ob))
    taller.anotar("edificios/edificio6_etnia4.tscn", LUGARES)
