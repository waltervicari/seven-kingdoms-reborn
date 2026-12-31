"""La mina egipcia, de 3x3: el cerro, la vía y la vagoneta de la mina de todos (arte/edificios/mina.py), y lo que se levanta, como en las del Sinaí.

Mismos lugares y misma silueta que la neutra. Lo que cambia:
  la roca       arenisca dorada y rojiza del desierto, sin musgo
  la boca       un pilono: dos macizos de arenisca en talud con su faja del reino, el dintel con el disco del sol y la gola pintada
  los costados  y el techo: una casa baja de adobe en talud, con su azotea de barro, una estera y vasijas
  el cartel     dos palos blancos que terminan en columna de papiro, con un dintel de gola encima; el paño lleva dos franjas de lino
  la entrada    la chica, de tapias de adobe con un toldo de esteras
  los palos     los dos mástiles blancos con abrazaderas de cobre de la sede
  al pie        cestas de mineral, vasijas pintadas y una estela, como las que dejaba cada expedición
Semillas 8860 en adelante. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import importlib.util
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import malla  # noqa: E402
import numpy as np  # noqa: E402
import objetos as ob  # noqa: E402
import obra as O  # noqa: E402
import partes as K  # noqa: E402
import sede as Q  # noqa: E402  de paso, deja el mapa propio sin musgo
import taller  # noqa: E402
from atlas import PX, REG  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, ruido, terna, uvr  # noqa: E402
from sede import ARENA, COBRE, ORO, cerca, puesto  # noqa: E402

# La de todos también se llama mina.py: se carga por su ruta, y después de lo egipcio, que también tiene su sede.py
_de = importlib.util.spec_from_file_location("mina_comun", etnia.RAIZ / "arte/edificios/mina.py")
N = importlib.util.module_from_spec(_de)
sys.modules["mina_comun"] = N
_de.loader.exec_module(N)
S = N.S

# ---------- el cerro: las mismas losas, de arenisca ----------
DORADA, TOSTADA, HONDA, ROJIZA = (1.82, 1.36, .80), (1.46, 1.00, .57), (.60, .38, .24), (1.60, .94, .50)
_TONOS = {N.CLARA: DORADA, N.MEDIA: TOSTADA, N.PIZARRA: HONDA, N.OCRE: ROJIZA}
N.CAPAS = [(s, _TONOS.get(t), dura) for s, t, dura in N.CAPAS]
N.CLARA, N.MEDIA, N.PIZARRA, N.OCRE = DORADA, TOSTADA, HONDA, ROJIZA
PIE_BOCA, _E, _, ANCHO = N._boca()
GIRO = math.degrees(math.atan2(_E.y, _E.x))      # la boca, en lo suyo: x a lo ancho, y para adentro
Z_DINTEL, Z_PILONO, Z_AZOTEA = .895, 1.10, .965
HONDO = .60
_huecos = N._huecos


def _con_pilono(P):
    """Lo que ya quedaba libre de roca, más el pilono con la casa de atrás, y el toldo de la entrada chica, que es algo más ancho."""
    c, d, n, w = N._boca()
    q = P - np.array(c)
    u, v = q @ np.array(d), q @ np.array(n)
    x, sur, z = P[..., 0], -P[..., 1], P[..., 2]
    return np.min([_huecos(P), np.max([np.abs(u) - .62, z - 1.32, -v - .20, v - 1.0], axis=0), np.max([np.abs(u) - .58, z - 1.18, -v - HONDO, v - 1.0], axis=0),
                   np.max([np.abs(x + 1.20) - .36, z - .86, -.12 - sur, sur - 1.0], axis=0)], axis=0)


N._huecos = _con_pilono


# ---------- la boca ----------
def gola(m, w, d, z, cx, cy):
    """La cornisa pintada, tapada con una losa: en algo tan angosto, la azotea hundida de las casas parecía una canaleta."""
    K.gola(m, w, d, z, cx, cy, ARENA, (.86, .70, .52))
    m.bloque((cx, cy, z + .118), (w - .040, d - .040, .062), "yeso", .008, tono=por(K.CREMA, .98), sin=("z-",))


@pieza
def boca(m):
    """El pilono: los dos macizos en talud y el dintel; más adentro, el entibado de troncos de toda mina."""
    a, b, mete = .265, .245, .036
    for s in (-1, 1):
        cx, cy = s * (.300 + a / 2), .010
        for o, d, L in O.lados(a, b, cx, cy):
            P, largo, _ = Q.cara_en_talud(o, d, L, -.02, Z_PILONO, mete)
            Q.aparejo(m, P, largo, -.02, Z_PILONO, .135, .17, por(ARENA, 1.06), sale=.010)
        gola(m, a - 2 * mete, b - 2 * mete, Z_PILONO, cx, cy)
    m.bloque((0, .020, Z_DINTEL + .055), (.70, .170, .110), "roca", .010, tono=por(ARENA, 1.10))
    gola(m, .66, .150, Z_DINTEL + .106, 0, .020)
    x = ANCHO / 2 - .010
    for y, k, alto, g in ((.36, x, .84, .074), (.64, x - .02, .84, .070), (.92, x - .03, .84, .068)):
        for s in (-1, 1):
            m.viga((s * k, y, -.04), (s * k, y, alto), g, g, arriba=V((0, -1, 0)), tono=por(K.MADERA, m.r.uniform(.85, 1.05)), segs=2, combado=.005, bisel=.2)
        m.viga((-k - .05, y, alto + g * .5), (k + .05, y, alto + g * .5), g, g, tono=por(K.MADERA, m.r.uniform(.85, 1.05)), segs=2, combado=.004, bisel=.2)
    m.cara([(-x - .04, .985, -.02), (x + .04, .985, -.02), (x + .04, .985, 1.0), (-x - .04, .985, 1.0)], [uvr("hueco", .1, .05)] * 4, (0, -1, 0), (.8, .6, .45))


@pieza
def costados_boca(m):
    """Los muros de adobe, que se angostan hacia arriba; por adentro, en sombra."""
    q = Malla(m.r.random())                          # el talud de cuerpo() no sabe de giros: se arma derecho y se pega girado
    K.cuerpo(q, 1.02, .86, 0, Z_AZOTEA, K.BARRO, cy=.53, zocalo=0, banda=None, reg="adobe", talud=.026, lados="eon", corona=None)
    m.pegar(q, m.M)
    for s in (-1, 1):
        a, b = (V((s * (ANCHO / 2 + .040), y, 0)) for y in ((.98, .13) if s > 0 else (.13, .98)))
        m.muro(a, b - a, (b - a).length, Z_AZOTEA - .03, "adobe", paso=.3, tono=por(K.BARRO, .60))


@pieza
def techo_boca(m):
    """La azotea, con su pretil de barro redondeado: una estera al sol, una vasija y el rollo que sobró."""
    K.pretil(m, .93, .78, Z_AZOTEA, 0, .54, K.CAL, (.92, .82, .66))
    m.cara([(-.44, .13, Z_AZOTEA - .035), (.44, .13, Z_AZOTEA - .035), (.44, .92, Z_AZOTEA - .035), (-.44, .92, Z_AZOTEA - .035)], [uvr("hueco", .1, .05)] * 4, -ARRIBA)
    K.tapete(m, -.16, .36, Z_AZOTEA + .032, .34, .22, .12)
    K.vasija(m, (.26, .33, Z_AZOTEA + .030), .13)
    m.tubo((.05, .50, Z_AZOTEA + .062), (.36, .47, Z_AZOTEA + .062), .028, n=8, reg="estera", tono=(1.12, 1.06, .95))


def _faja(m, o, d, L, z0, z1, sale=.0, tono=1.10):
    """Un paño liso del color del reino, pintado en la pared."""
    o, d = V((*o[:2], 0)), V((*d[:2], 0)).normalized()
    n = d.cross(ARRIBA)
    m.cara([o + d * a + n * sale + ARRIBA * z for a, z in ((0, z0), (L, z0), (L, z1), (0, z1))], [uvr("manto", .2 + a, .1 + e) for a, e in ((0, z1 - z0), (L, z1 - z0), (L, 0), (0, 0))], n, terna(tono))


@pieza
def chapa_reino(m):
    """El color del reino: el campo del dintel, con el disco del sol, y la faja de los dos macizos."""
    _faja(m, (-.272, -.0665), (1, 0), .544, Z_DINTEL + .012, Z_DINTEL + .098, .004)
    Q.disco(m, (0, -.072, Z_DINTEL + .055), .036, (0, -1, 0), Q.SOL, .016)
    for s in (-1, 1):
        cx = s * (.300 + .1325)
        A, B = .265 - .062, .245 - .062
        for o, d, L in O.lados(A + .040, B + .040, cx, .010):
            _faja(m, o, d, L, Z_PILONO - .110, Z_PILONO - .022)
        for z in (Z_PILONO - .114, Z_PILONO - .018):       # los dos filetes blancos que la cierran
            m.bloque((cx, .010, z), (A + .052, B + .052, .014), "yeso", 0, tono=por(K.BLANCO, 1.0))


# ---------- el cartel ----------
ALTO = 2.24                                  # arriba de las columnas
SOGA = ALTO - .085, ALTO - .705              # las dos varas del paño


def _del_cartel():
    a, b = N.CARTEL
    return a, math.degrees(math.atan2((b - a).y, (b - a).x)), (b - a).length


@pieza
def cartel(m):
    """Dos palos blancos que arriba son columnas de papiro, y el dintel con su gola pintada. En lo suyo: x va de un palo al otro."""
    a, giro, L = _del_cartel()
    corte = ALTO - .62
    with puesto(m, a.x, a.y, 0, giro):
        for x in (0, L):
            m.bloque((x, 0, .035), (.150, .150, .110), "roca", .012, tono=por(ARENA, m.r.uniform(.90, 1.02)), sin=("z-",), jit=.004)
            m.tubo((x, 0, .05), (x, 0, corte + .02), .046, .040, 12, reg="yeso", tono=por(K.CAL, 1.06), segs=2, combado=.002, caps=(False, False))
            P = [(.040, corte), (.044, corte + .06), (.040, ALTO - .20), (.036, ALTO - .15), (.040, ALTO - .10), (.066, ALTO - .034), (.068, ALTO - .022)]
            m.torno((x, 0, 0), [P[i] for i in (0, 2, 4, 6)] if malla.BAJO else P, 14, "papiro", (1.10, 1.07, 1.02))
            m.torno((x, 0, corte - .030), [(.042, 0), (.050, .006), (.050, .044), (.042, .050)], 12, "cobre", por(COBRE, 1.5))
            m.bloque((x, 0, ALTO - .010), (.120, .120, .026), "piedra", .004, tono=K.BLANCO)
            m.mancha((x, -.05, .30), "barro", .10, 0, .5)
        m.bloque((L / 2, 0, ALTO + .040), (L + .28, .135, .080), "roca", .010, tono=por(ARENA, 1.12))
        gola(m, L + .27, .128, ALTO + .078, L / 2, 0)
        for z in SOGA:                                                            # las varas, atadas a los palos
            m.tubo((-.11, -.068, z), (L + .11, -.068, z), .018, .018, 8, reg="yeso", tono=por(K.BLANCO, .98), segs=2, combado=.003)
            for x in (0, L):
                for k in (-1, 1):
                    m.torno((x + k * .055, -.068, z), [(.018, -.012), (.025, -.008), (.025, .008), (.018, .012)], 8, "cuerda", .95, giro=V((1, 0, 0)).to_track_quat("Z", "Y").to_matrix())


@pieza
def pano_cartel(m):
    """El paño del reino, tirante entre las dos varas, con dos franjas de lino cosidas, como el toldo del vigía del fuerte."""
    a, giro, L = _del_cartel()
    x0, x1, za, zb = .070, L - .070, SOGA[0] - .010, SOGA[1] + .016
    nu, nv, lazos, H = cerca(30, 12), cerca(8, 4), 8, za - zb
    sem = m.r.uniform(0, 40)

    def f(s, q, c=0.0):                             # q: 0 arriba, 1 abajo
        fr = abs(((s * lazos) % 1) - .5) * 2
        plie = .009 * math.cos(2 * math.pi * s * lazos) * (abs(1 - 2 * q) ** 1.6) + .010 * ruido((s * 4, q * 1.6, sem), 1.0, 2)
        z = za - .018 * (1 - fr) ** 1.5 * (1 - q) - q * H
        return V((x0 + (x1 - x0) * s, -(.066 + .026 * math.sin(math.pi * q) * math.sin(math.pi * s) + plie + c), z)), 1.05 + 7 * plie
    with puesto(m, a.x, a.y, 0, giro):
        lh, mitad = REG["manto"][3] / PX, nu // 2
        for lado in (0, 1):                          # dos anchos de tela
            v = lambda i: .02 + min(lh - .04, (x1 - x0) / 2) * i / mitad
            en = lambda i, j, c=0.0: f((i + lado * mitad) / nu, j / nv, c)
            m.grilla(lambda i, j: (en(i, j)[0], uvr("manto", .03 + .06 * lado + H * j / nv, v(i)), terna(en(i, j)[1])), mitad, nv, hacia=(0, -1, 0))
            m.grilla(lambda i, j: (en(i, j, -.005)[0], uvr("manto", .03 + .06 * lado + H * j / nv, v(i)), terna(.70)), mitad, nv, hacia=(0, 1, 0))
        for k in cerca((3, 26), (1, 10)):            # cada franja cae justo en una columna de la tela: no se despega ni se hunde
            m.grilla(lambda i, j: (f((k + i) / nu, j / nv, .005)[0], uvr("lona", .2 + H * j / nv, .1 + .045 * i), (1.02, .99, .92)), 1, nv, hacia=(0, -1, 0))
        for i in range(lazos + 1) if not malla.BAJO else ():
            for q, z in ((0, SOGA[0]), (1, SOGA[1])):
                p = f(min(.985, max(.015, i / lazos)), q)[0]
                m.torno((p.x, -.068, z), [(.019, -.006), (.024, -.004), (.024, .004), (.019, .006)], 7, "cuerda", 1.0, giro=V((1, 0, 0)).to_track_quat("Z", "Y").to_matrix())


# ---------- la entrada chica ----------
@pieza
def entrada_chica(m):
    """Por donde salen los rieles: dos tapias de adobe y un toldo de esteras que baja hacia el frente, sobre cuatro palos."""
    K.tapia(m, [(-1.43, .20), (-1.43, -.17)], .50, .075)
    K.tapia(m, [(-.965, .20), (-.965, .04)], .56, .075)
    K.sombra(m, -1.475, -.930, -.255, .175, 0, .745, None, .185)
    m.cara([S(-1.42, -.205, -.02), S(-.96, -.205, -.02), S(-.96, -.205, .74), S(-1.42, -.205, .74)], [uvr("hueco", .1, .05)] * 4, S(0, 1), (.8, .6, .45))


@pieza
def herramientas(m):
    """Un pico contra el macizo de la derecha, al lado de las cestas, y otro con la pala contra el muro de adobe. En lo suyo de la boca."""
    N.pico(m, (.445, -.235, .002), (.425, -.118, .450), (1, 0, .1))
    N.pico(m, (-.640, .235, .002), (-.532, .250, .470), (0, 1, .1))
    N.pala(m, (-.625, .420, .0), (-.518, .425, .44), (1, 0, .3))


@pieza
def puntales(m):
    """Los dos palos de la lámina, a los lados de la grieta: acá, mástiles pintados de blanco, con abrazaderas de cobre y la punta dorada."""
    for a, d, largo, k in ((S(-.725, .30), S(-.10, -1), 1.42, 3), (S(-.30, .66), S(-.12, -1), 1.32, 3)):
        b = N._recostar(a, d, largo, .032)
        e = (b - a).normalized()
        R = e.to_track_quat("Z", "Y").to_matrix()
        m.tubo(a - ARRIBA * .03, b, .031, .024, 9, reg="yeso", tono=por(K.CAL, 1.08), segs=3, combado=.003, caps=(False, True))
        for i in range(k):
            m.torno(a + e * largo * (.22 + .27 * i), [(.029, -.026), (.037, -.020), (.037, .020), (.028, .026)], 9, "cobre", por(COBRE, 1.4), giro=R)
        m.torno(b - e * .012, [(.024, 0), (.031, .010), (.033, .032), (.020, .055), (.002, .105)], 8, "bronce", ORO, giro=R)


# ---------- al pie ----------
@pieza
def cesta(m, c, r, h, trozos=6):
    """De palma cosida, llena de mineral."""
    c = V(c)
    m.torno(c, [(r * .66, 0), (r * .92, h * .45), (r, h), (r * .90, h), (r * .84, h * .72)], 12, "cesta", (1.12, 1.06, .96))
    for i in range(trozos):
        a, rr = 2.4 * i, 0 if i == trozos - 1 else r * .48
        N.cascote(m, c + V((math.cos(a) * rr, math.sin(a) * rr, h * (.60 if rr else .88))), r * .44, (1.8, 1.77, 1.72), "mena", .9, 10)


@pieza
def canastos(m):
    cesta(m, S(1.17, .80), .092, .125)
    cesta(m, S(1.29, .99), .076, .100)
    K.vasija(m, S(1.10, 1.03), .175)
    K.vasija(m, S(1.42, 1.06), .150, "yeso", K.TERRACOTA)
    for x, z, r in ((1.00, .92, .036), (1.40, 1.21, .032), (1.22, 1.15, .028)):
        N.cascote(m, S(x, z, -.004), r, (1.7, 1.67, 1.62), "mena", .85, 10)


@pieza
def estela(m):
    """La piedra de punta redonda que dejaba cada expedición, con su sol y sus renglones de signos."""
    with puesto(m, 1.425, -.80, 0, 24):
        w, h, g, k = .092, .27, .024, cerca(10, 5)
        borde = [(-w, -.02), (w, -.02)] + [(w * math.cos(math.pi * i / k), h + w * math.sin(math.pi * i / k)) for i in range(k + 1)]
        for s in (-1, 1):
            m.cara([V((x, s * g, z)) for x, z in borde], [uvr("yeso", .2 + x, .40 - z) for x, z in borde], (0, s, 0), por(K.BLANCO, .98 if s < 0 else .80))
        for (x, z), (x1, z1) in zip(borde[1:], borde[2:] + borde[:1]):
            if z < 0 and z1 < 0:
                continue
            m.cara([V((x, -g, z)), V((x1, -g, z1)), V((x1, g, z1)), V((x, g, z))], [uvr("yeso", .2 + e, .2 + f) for e, f in ((0, 0), (.05, 0), (.05, .05), (0, .05))], V((x + x1, 0, z + z1 - 2 * h * .6)), por(K.BLANCO, .90))
        P = lambda a, b, c=0.0: V((a, -g - c, b))
        Q.disco(m, (0, -g - .002, h + .025), .024, (0, -1, 0), Q.SOL, .010)
        for j in range(2):
            for i in range(2):
                Q.glifo(m, P, -.040 + .080 * i, .155 - .095 * j, .072, j * 3 + i * 2 + 1, ("azul", "rojo")[(i + j) % 2], .003)
        m.bloque((0, 0, .012), (.23, .10, .05), "roca", .008, tono=por(ARENA, .95), sin=("z-",))


@pieza
def yuyos(m):
    """Pocos y secos."""
    for x, z, k, h in ((-1.44, .34, 3, .09), (1.42, -.05, 3, .09), (-1.30, -.95, 3, .10), (.65, -1.46, 3, .10), (-.72, -1.30, 3, .09)):
        for _ in range(k):
            ob.yuyo(m, S(x + m.r.uniform(-.09, .09), z + m.r.uniform(-.06, .06)), h * m.r.uniform(.7, 1.2), 5)


# Para la obra: lo que se arma como una sola cosa
ENTERAS = (*N.ENTERAS, "vasija", "cesta", "estela", "tapete")
LUGARES = {}


def armar():
    m = Malla(8860)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    N._esculpir(15500, 9500)
    N.corazon(m)
    N.penasco(m); van("cerro")
    N.derrumbe(m)
    yuyos(m); van("derrumbe y yuyos")
    with puesto(m, PIE_BOCA.x, PIE_BOCA.y, 0, GIRO):
        boca(m); van("pilono")
        costados_boca(m)
        techo_boca(m)
        chapa_reino(m); van("casa de adobe y fajas")
    cartel(m)
    pano_cartel(m); van("cartel")
    N.durmientes(m)
    N.rieles(m); van("vía")
    N.vagoneta(m)
    N.carga(m); van("vagoneta")
    entrada_chica(m); van("entrada chica")
    canastos(m)
    estela(m); van("canastos y estela")
    with puesto(m, PIE_BOCA.x, PIE_BOCA.y, 0, GIRO):
        herramientas(m)
    afuera = -_E.cross(ARRIBA) * -.062                # el macizo sale más que el poste de madera: el farol se corre con él
    with puesto(m, *afuera):
        llama = N.farol(m) + afuera
    puntales(m); van("herramientas, farol y mástiles")
    Q.ensuciar(m, 0, 0, .10, .55, 9)
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 4, .010)
    N.bultos.revisar(m)
    LUGARES.update({"Llama": llama})
    return {"mina": m}


if __name__ == "__main__":
    from armado.variante import Variante
    # lo de dos caras muy juntas va de una pieza: por partes, el dorso que se le agrega a la de atrás tapa la pintura de la de adelante hasta el final
    obra = Variante(etnia.RAIZ / "arte/edificios/mina_obra.py", juntas=(*ENTERAS, "pano_cartel", "gola"), partes={"estela": (.830, .860)})
    taller.sacar("egipcia_mina", armar, (1024, 1024), 4, salida=etnia.carpeta(D), obras=taller.con_obra({"mina": obra}, sys.modules[__name__], N, Q, K, O, N.ob))
    taller.anotar("edificios/edificio6_etnia8.tscn", LUGARES)
