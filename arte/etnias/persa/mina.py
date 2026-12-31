"""La mina persa: el mismo cerro y los mismos lugares que la de todos (arte/edificios/mina.py), con lo construido de adobe y turquesa.

La boca es un iwan: un paño alto de barro con su arco apuntado, el friso de rosetas, los arqueros vidriados del portón del fuerte y las almenas en escalera del
reino, donde el original pone la chapa. El cartel cuelga entre dos pilares de adobe, con el disco alado. La entrada chica lleva encima una torre de viento, que
en la meseta iraní baja aire a los sótanos y a las galerías de agua: acá ventila el socavón. La roca es la leonada y seca de los Zagros.
El cerro, los rieles, la vagoneta, los canastos y los puntales son los del neutro. Semillas 1210 a 1219. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import importlib.util
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import malla  # noqa: E402
import mapa  # noqa: E402
from malla import ARRIBA, Malla, V, alto_reg, ancho_reg, pieza, por, ruido, uvr  # noqa: E402

_antes = mapa.poner, Malla.bloque, Malla.separar          # el fuerte los cambia para lo suyo; acá, los de siempre
import fuerte as F  # noqa: E402
import partes as S  # noqa: E402

mapa.poner, Malla.bloque, Malla.separar = _antes
import numpy as np  # noqa: E402
import taller  # noqa: E402

_e = importlib.util.spec_from_file_location("mina_neutra", pathlib.Path(__file__).parents[2] / "edificios/mina.py")      # ésta también se llama mina
N = importlib.util.module_from_spec(_e)
_e.loader.exec_module(N)
import bultos  # noqa: E402
import obra as O  # noqa: E402
import objetos as ob  # noqa: E402,F401
from fuerte import base, cerca, puesto  # noqa: E402

ADOBE = (1.04, .96, .86)
GRADOS = math.degrees(math.atan2(.30, .58))              # la boca mira al sur-sudeste, y la entrada chica igual: por ahí salen los rieles
AN, FR, HO, H = 1.10, -.040, .40, 1.23                    # el iwan: ancho, su cara de adelante, hasta dónde entra en el cerro, y el alto
AW, AH = .60, 1.0                                         # el arco
CHICA = (-1.170, -.090)                                   # la entrada chica: su medio
CW, CD, CH = .46, .40, .64
TW, TZ = .27, 1.66                                        # la torre de viento: lado y alto

# ---------- la roca ----------
ROCA = {N.CLARA: (1.26, .98, .66), N.MEDIA: (.94, .69, .45), N.PIZARRA: (.33, .25, .19), N.OCRE: (1.12, .76, .44)}
N.CAPAS = [(a, ROCA.get(t), d) for a, t, d in N.CAPAS]
N.CLARA, N.MEDIA, N.PIZARRA, N.OCRE = (ROCA[t] for t in (N.CLARA, N.MEDIA, N.PIZARRA, N.OCRE))


def _huecos(P):
    """Lo que queda libre de roca (menos adentro): el socavón, el iwan, la entrada chica con su torre y por donde pasa la vagoneta."""
    caja = lambda *q: np.max(q, axis=0)
    c, d, n, w = N._boca()
    q = P - np.array(c)
    u, v = q @ np.array(d), q @ np.array(n)
    q = P - np.array((*CHICA, 0))
    a, b = q @ np.array(d), q @ np.array(n)
    x, sur, z = P[..., 0], -P[..., 1], P[..., 2]
    return np.min([caja(np.abs(u) - w / 2 - .100, z - 1.085, -v - 1.02, v - 1.0),
                   caja(np.abs(u) - AN / 2 - .015, z - H - .04, -v - HO + .02, v - 1.0),
                   caja(np.abs(a) - CW / 2 - .015, z - CH - .04, -b - CD / 2 - .01, b - 1.0),
                   caja(np.abs(a) - TW / 2 - .035, -b - .15, b - 1.0),
                   caja(N._a_la_via(x, sur) - .225 - .060 * N._suaviza(.12, .26, z), z - .60, -.30 - sur)], axis=0)


N._huecos = _huecos


def _apuntado(t, hs):
    """El arco persa de cuatro centros: arranca redondo y termina en punta."""
    return hs + (1 - hs) * max(0, 1 - abs(t)) ** .60


S.curva = _apuntado


def en_boca(m):
    """Adentro, el origen es el medio de la boca al ras del suelo: X a lo ancho y -Y para afuera."""
    c = N._boca()[0]
    return puesto(m, c.x, c.y, 0, GRADOS)


# ---------- la boca ----------
@pieza
def boca(m):
    """El iwan: el paño con su arco, que sigue de bóveda adentro del cerro, y los dos costados."""
    with en_boca(m):
        S.pared_arco(m, V((-AN / 2, FR, -.02)), V((1, 0, 0)), AN, H + .02, AN / 2, AW, AH + .02, ADOBE, fondo=.96, hs=.54, tono_fin=(.6, .6, .6), ribete="azulejo", ancho=.052, tono_ribete=1.05)
        S.muros(m, AN, HO - FR, -.02, H, por(ADOBE, .97), sin="sn", cy=(HO + FR) / 2, talud=0)
        for s in (-1, 1):                                # el zócalo de ladrillo crudo
            for i in range(cerca(2, 1)):
                k = cerca(2, 1)
                a = AW / 2 + .050 + (AN / 2 - AW / 2 - .035) * (i + .5) / k
                m.bloque((s * a, FR + .012, .045), ((AN / 2 - AW / 2 - .035) / k - .004, .070, .130), "adobe", .010, tono=por(S.CRUDO, m.r.uniform(.84, 1.02)), sin=("z-", "y+"))


@pieza
def costados_boca(m):
    """A los dos lados del arco, los arqueros de ladrillo vidriado de la guardia, como en el portón del fuerte."""
    with en_boca(m):
        n, p = base((0, FR, 0), (1, 0, 0))
        for s in (-1, 1):
            a = s * .452
            F.vidriado(m, p, a - .072, a + .072, .175, .660, .018)
            F.arquero(m, p, a, .200, .360, -s)


@pieza
def techo_boca(m):
    """El friso de rosetas, la azotea de barro y su borde, con las puntas de las vigas a los costados."""
    with en_boca(m):
        w, d, y = AN, HO - FR, (HO + FR) / 2
        S.friso(m, w, d, H - .035, .125, 0, y, .016, sin="n", tono=1.05)
        S.coronar(m, w, d, H, .045, .060, por(ADOBE, 1.05), 0, y)
        S.piso(m, w - .11, d - .11, H - .045, por(S.PISO, 1.5), 0, y)
        S.canalon(m, (V((AN / 2, FR, 0)), V((0, 1, 0)), d), .30, H - .02)
        for x in (-.40, -.12, .23, .47):
            m.mancha((x, FR - .02, H - .17), "chorro", m.r.uniform(.04, .07), m.r.uniform(.12, .30), .6)


@pieza
def chapa_reino(m):
    """Lo del reino que en el original es la chapa del dintel: las almenas en escalera del frente."""
    with en_boca(m):
        for i in range(5):
            F.almena(m, V((-AN / 2 + AN * (i + .5) / 5, FR + .032, H + .002)), 0, .165, .150, .062, True)


# ---------- el cartel ----------
def _en_cartel(m):
    """Adentro, el origen es el pie del poste de la izquierda y X corre hasta el otro."""
    a, b = N.CARTEL
    return puesto(m, a.x, a.y, 0, math.degrees(math.atan2((b - a).y, (b - a).x)))


LARGO = (N.CARTEL[1] - N.CARTEL[0]).length


@pieza
def pilar(m, x, h):
    """Un pilar de adobes a la vista que se angosta, con su cinta de rosetas y la punta en gradas con el taco de turquesa."""
    k = cerca(9, 4)
    for i in range(k):
        w = .172 - .042 * i / (k - 1)
        m.bloque((x + m.r.uniform(-.003, .003), m.r.uniform(-.003, .003), h * (i + .5) / k - .01), (w, w, h / k + .002), "adobe", .012, m.r.uniform(-.03, .03), tono=por(S.CRUDO, m.r.uniform(.92, 1.10)), sin=("z-",))
    S.friso(m, .128, .128, h - .010, .085, x, 0, .010, tono=1.08)
    m.bloque((x, 0, h + .015), (.182, .182, .048), "barro", .010, tono=por(ADOBE, 1.08))
    m.bloque((x, 0, h + .064), (.120, .120, .056), "barro", .010, tono=por(ADOBE, 1.04), sin=("z-",))
    m.bloque((x, 0, h + .115), (.070, .070, .056), "vidriado", .010, tono=S.TURQUI, sin=("z-",))


@pieza
def cartel(m):
    """Los dos pilares y los palos de álamo de donde cuelga el paño, atados con soga."""
    ha, hb = N.ALTO_CARTEL
    with _en_cartel(m):
        pilar(m, 0, ha)
        pilar(m, LARGO, hb)
        for baja in (.12, .76):
            m.viga((-.13, -.082, ha - baja), (LARGO + .13, -.082, hb - baja), .050, .056, tono=por(S.ALAMO, m.r.uniform(.62, .74)), segs=cerca(3, 1), combado=.006, bisel=.2)
            for x, h in ((0, ha), (LARGO, hb)):
                for s in cerca((-1, 1), (1,)):
                    F.soga(m, (x + s * .088 - .018, -.082, h - baja), .036, (1, 0, 0), 2)


@pieza
def pano_cartel(m):
    """El paño del reino con el disco alado, atado arriba y abajo, y una cenefa de flecos de lino."""
    ha, hb = N.ALTO_CARTEL
    x0, x1, lazos = .075, LARGO - .075, 8
    nu, nv = cerca((30, 9), (12, 4))
    W, A, sem = ancho_reg("insignia"), alto_reg("insignia"), 7.3

    def f(i, j):
        s, q = i / nu, j / nv
        x = x0 + (x1 - x0) * s
        fr = abs(((s * lazos) % 1) - .5) * 2
        cae = .020 * (1 - fr) ** 1.5
        z = ha + (hb - ha) * x / LARGO - .175 - cae * (1 - q) - q * (.52 - cae)
        pan = math.sin(math.pi * q) * math.sin(math.pi * s)
        plie = .009 * math.cos(2 * math.pi * s * lazos) * (abs(1 - 2 * q) ** 1.6) + .010 * ruido((x * 3.2, q * 1.6, sem), 1.0, 2)
        k = 1.12 + 6.0 * plie - .10 * (1 - q) ** 6 + .05 * pan
        return V((x, -.072 - .028 * pan - plie, z)), uvr("insignia", .008 + (W - .016) * s, .008 + (A - .016) * q), (k, k, k)
    with _en_cartel(m):
        m.grilla(f, nu, nv, hacia=(0, -1, 0))
        a, b = cerca((3, 3), (3, 2))
        m.grilla(lambda i, j: (lambda p, uv, c: (p + V((0, .006, 0)), uv, por(c, .72)))(*f(i * a, j * b)), nu // a, nv // b, hacia=(0, 1, 0))
        if malla.BAJO:
            return
        for i in range(lazos + 1):
            for q, s in ((0, 1), (1, -1)):
                p = f(min(nu - .4, max(.4, i / lazos * nu)), q * nv)[0]
                m.tubo(p + V((0, -.004, -.012 * s)), p + V((0, -.020, .050 * s)), .0065, n=5, reg="cuerda", tono=1.0)


# ---------- la entrada chica ----------
@pieza
def entrada_chica(m):
    """Por donde salen los rieles, a la izquierda: un cubo de barro con su arco apuntado y el borde de ladrillo vidriado."""
    with puesto(m, *CHICA, 0, GRADOS):
        S.pared_arco(m, V((-CW / 2, -CD / 2, -.02)), V((1, 0, 0)), CW, CH + .02, CW / 2, .33, .50, ADOBE, fondo=.34, hs=.54, tono_fin=(.7, .7, .7), ribete="azulejo", ancho=.036, tono_ribete=1.05)
        S.muros(m, CW, CD, -.02, CH, por(ADOBE, .97), sin="s", talud=0)
        S.coronar(m, CW, CD, CH, .040, .055, por(ADOBE, 1.05))
        S.tejuelas(m, CW, CD, CH, .055, sin="n", faltan=.05)
        S.piso(m, CW - .10, CD - .10, CH - .040, por(S.PISO, 1.5))
        S.cabezas(m, (V((-CW / 2, -CD / 2, 0)), V((1, 0, 0)), CW), cerca((.06, .17, .29, .40), (.10, .36)), CH - .070, .015, .034, por(S.ALAMO, .8))


@pieza
def torre_de_viento(m):
    """El badgir: una caña de barro con las bocas altas y angostas abiertas a los cuatro vientos, entre pilares de yeso, y los palos del andamio que quedan puestos."""
    zb, zt = TZ - .40, TZ - .085
    with puesto(m, *CHICA, 0, GRADOS), puesto(m, 0, .025):
        S.muros(m, TW, TW, CH - .05, zb, ADOBE, talud=0)
        m.bloque((0, 0, zb + .010), (TW + .040, TW + .040, .030), "barro", .008, tono=por(ADOBE, 1.08))
        m.bloque((0, 0, (zb + zt) / 2), (TW - .075, TW - .075, zt - zb), "piedra", 0, tono=(.16, .13, .11), sin=("z-", "z+"))
        k = 3
        for o, d, L in S.lados(TW, TW):
            for i in range(k):
                q = o + d * (L * i / k + (.020 if i == 0 else .008)) - d.cross(ARRIBA) * .020
                m.bloque(q + ARRIBA * ((zb + zt) / 2), (.042 if i == 0 else .028, .042, zt - zb), "yeso", cerca(.005, 0), F.giro_de(d), tono=por(S.YESO, m.r.uniform(.95, 1.04)), sin=("z-", "z+"))
        m.bloque((0, 0, zt + .038), (TW + .050, TW + .050, .080), "barro", .010, tono=por(ADOBE, 1.05))
        S.friso(m, TW + .050, TW + .050, zt + .072, .064, 0, 0, .006, tono=1.08)
        S.tejuelas(m, TW + .050, TW + .050, zt + .078, .060)
        for s in (-1, 1):
            m.tubo((-TW / 2 - .085, .075 * s, zb - .06), (TW / 2 + .085, .075 * s, zb - .06), .011, n=5, tono=S.ALAMO)


# ---------- lo que se usa ----------
@pieza
def canastos(m):
    """Un canasto de mineral y, al lado, el agua: una tinaja vidriada y otra de barro."""
    N.canasto(m, N.S(1.17, .80), .092, .150)
    S.tinaja(m, N.S(1.31, .97), .058, True)
    S.tinaja(m, N.S(1.41, .83), .044)
    for x, z, r in ((1.12, 1.00, .044), (1.20, 1.10, .030)):
        N.cascote(m, N.S(x, z, -.004), r, (1.7, 1.67, 1.62), "mena", .85, 10)


@pieza
def herramientas(m):
    """Un pico y una pala contra el costado del iwan."""
    with en_boca(m):
        N.pico(m, (.735, .015, .002), (.572, .055, .455), (.1, 1, .1))
        N.pala(m, (.700, .160, .0), (.566, .175, .44), (1, .2, .3))


ENTERAS = (*N.ENTERAS, "arquero", "vidriado", "tinaja", "almena", "soga")
LUGARES = {}


def armar():
    m = Malla(1210)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    N._esculpir(cerca=17500, lejos=9600)
    N.corazon(m)
    N.penasco(m); van("cerro")
    N.derrumbe(m)
    N.yuyos(m); van("derrumbe y yuyos")
    boca(m)
    costados_boca(m)
    techo_boca(m)
    chapa_reino(m); van("boca")
    cartel(m)
    pano_cartel(m); van("cartel")
    N.durmientes(m)
    N.rieles(m); van("vía")
    N.vagoneta(m)
    N.carga(m); van("vagoneta")
    entrada_chica(m)
    torre_de_viento(m); van("entrada chica")
    canastos(m); van("canastos")
    herramientas(m)
    LUGARES["Llama"] = N.farol(m)
    N.puntales(m); van("herramientas, farol y puntales")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 4, .010)
    bultos.revisar(m)
    return {"persa_mina": m}


if __name__ == "__main__":
    from armado.variante import Variante
    # el paño va de una pieza: por partes, el dorso que se le agrega a la cara de atrás tapa la pintura de la de adelante hasta el final
    obra = Variante(etnia.RAIZ / "arte/edificios/mina_obra.py", juntas=(*ENTERAS, "pano_cartel"), partes={"torre_de_viento": (.300, .400)})
    taller.sacar("persa_mina", armar, (1024, 1024), 4, salida=etnia.carpeta(D), obras=taller.con_obra({"persa_mina": obra}, sys.modules[__name__], N, S, F, O, N.ob))
    taller.anotar("edificios/edificio6_etnia5.tscn", LUGARES)
