"""La mina mogola: el mismo cerro y los mismos lugares que la de todos (arte/edificios/mina.py), con lo construido de arenisca roja y mármol blanco.

La boca es un portal de Agra: el paño rojo, el arco de lóbulos en su marco de mármol, el alero de losas y, donde el original pone la chapa, la faja del reino de
la cornisa de la sede. El cartel cuelga entre dos alminares con anillos y bulbo blancos, con el sol de la bandera y el borde de abajo en ondas. La entrada chica
es un cubo de arenisca con un templete (chhatri) de cúpula blanca. La roca es la rosada de los montes Aravalli, de donde salía esa piedra.
El cerro, los rieles, la vagoneta, los canastos y los puntales son los del neutro. Semillas 1220 a 1229. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import contextlib
import importlib.util
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import malla  # noqa: E402
import numpy as np  # noqa: E402
import partes as T  # noqa: E402
import taller  # noqa: E402
from malla import ARRIBA, Malla, V, alto_reg, ancho_reg, pieza, por, ruido, uvr  # noqa: E402
from mathutils import Matrix  # noqa: E402

_e = importlib.util.spec_from_file_location("mina_neutra", pathlib.Path(__file__).parents[2] / "edificios/mina.py")      # ésta también se llama mina
N = importlib.util.module_from_spec(_e)
_e.loader.exec_module(N)
import bultos  # noqa: E402
import obra as O  # noqa: E402

ROJA, ROSADA, OSCURA = (.70, .285, .225), (.86, .42, .34), (.52, .22, .18)      # los del fuerte, sobre «arenisca»
MARMOL = (1.24, 2.02, 2.06)
SOLADO = (.92, .80, .66)
GRADOS = math.degrees(math.atan2(.30, .58))              # la boca mira al sur-sudeste, y la entrada chica igual: por ahí salen los rieles
AN, FR, HO, H = 1.06, -.040, .40, 1.17                    # el portal: ancho, su cara de adelante, hasta dónde entra en el cerro, y el alto
AW, AH = .60, 1.0                                         # el arco
CHICA = (-1.170, -.090)                                   # la entrada chica: su medio
CW, CD, CH = .46, .40, .64
TA = .27                                                  # el templete, de columna a columna

# ---------- la roca ----------
ROCA = {N.CLARA: (1.30, .84, .71), N.MEDIA: (.98, .57, .47), N.PIZARRA: (.33, .22, .205), N.OCRE: (1.14, .66, .52)}
N.CAPAS = [(a, ROCA.get(t), d) for a, t, d in N.CAPAS]
N.CLARA, N.MEDIA, N.PIZARRA, N.OCRE = (ROCA[t] for t in (N.CLARA, N.MEDIA, N.PIZARRA, N.OCRE))


def _huecos(P):
    """Lo que queda libre de roca (menos adentro): el socavón, el portal, la entrada chica con su templete y por donde pasa la vagoneta."""
    caja = lambda *q: np.max(q, axis=0)
    c, d, n, w = N._boca()
    q = P - np.array(c)
    u, v = q @ np.array(d), q @ np.array(n)
    q = P - np.array((*CHICA, 0))
    a, b = q @ np.array(d), q @ np.array(n)
    x, sur, z = P[..., 0], -P[..., 1], P[..., 2]
    return np.min([caja(np.abs(u) - w / 2 - .100, z - 1.085, -v - 1.02, v - 1.0),
                   caja(np.abs(u) - AN / 2 - .015, z - H - .15, -v - HO + .02, v - 1.0),
                   caja(np.abs(a) - CW / 2 - .015, z - CH - .04, -b - CD / 2 - .01, b - 1.0),
                   caja(np.abs(a) - TA / 2 - .10, .64 - z, -b - .20, b - 1.0),
                   caja(N._a_la_via(x, sur) - .225 - .060 * N._suaviza(.12, .26, z), z - .60, -.30 - sur)], axis=0)


N._huecos = _huecos


def cerca(si, no):
    return no if malla.BAJO else si


@contextlib.contextmanager
def puesto(m, x=0.0, y=0.0, z=0.0, giro=0.0):
    """Lo que se arma adentro queda corrido y girado (en grados)."""
    M = m.M
    m.M = M @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(giro), 4, "Z")
    try:
        yield
    finally:
        m.M = M


def en_boca(m):
    """Adentro, el origen es el medio de la boca al ras del suelo: X a lo ancho y -Y para afuera."""
    c = N._boca()[0]
    return puesto(m, c.x, c.y, 0, GRADOS)


def ojiva(w, pie, h, k):
    """Un arco apuntado de cuatro centros, de un pie al otro."""
    n = k // 2
    izq = [(-w / 2 * (1 - t ** 1.9), pie + (h - pie) * (.80 * math.sin(math.pi / 2 * t) ** .9 + .20 * t ** 3)) for t in (i / n for i in range(n + 1))]
    return izq + [(-x, z) for x, z in izq[-2::-1]]


def filete(m, y, r, g=.018, tono=MARMOL):
    """Una línea de mármol embutida en un paño que mira a -Y."""
    for (x0, z0), (x1, z1) in zip(r, r[1:]):
        m.viga((x0, y - .004, z0), (x1, y - .004, z1), g, g * .8, arriba=(0, -1, 0), reg="arenisca", tono=tono, bisel=0, caps=False, oculta=(0, 1, 0))


def cara_con_arco(m, w, h, y, aw, ah, tunel, hondo, lobulos=4, marco=.045):
    """El frente de arenisca con su hueco, el arco de lóbulos de mármol que lo cierra arriba, y para adentro el pasadizo, cada vez más oscuro."""
    lado = (V((-w / 2, y, -.02)), V((1, 0, 0)), w)
    m.muro(*lado, h + .02, "arenisca", [((w - aw) / 2, 0, aw, ah + .02)], tono=ROJA, fondo=tunel, v0=.02, vacio=True)
    T.arco(m, lado, (w - aw) / 2, .02, aw, ah, marco, "arenisca", MARMOL, .014, umbral=False, lobulos=lobulos)
    a, b = aw / 2, y + tunel
    for q, n in (([(-a, b, 0), (-a, hondo, 0), (-a, hondo, ah), (-a, b, ah)], (1, 0, 0)), ([(a, b, 0), (a, hondo, 0), (a, hondo, ah), (a, b, ah)], (-1, 0, 0)), ([(-a, b, ah), (a, b, ah), (a, hondo, ah), (-a, hondo, ah)], (0, 0, -1))):
        if hondo > b + .01:
            m.cara(q, [uvr("arenisca", 1 + u, v) for u, v in ((0, .44), (.5, .44), (.5, .02), (0, .02))], n, [por(ROJA, k) for k in ((.55, .20, .20, .55) if n[2] == 0 else (.45, .45, .2, .2))])
    m.cara([(-a, hondo, -.02), (a, hondo, -.02), (a, hondo, ah), (-a, hondo, ah)], [uvr("hueco", .1, .05)] * 4, (0, -1, 0), (.6, .6, .6))


# ---------- la boca ----------
@pieza
def boca(m):
    """El portal: el paño rojo con el arco de lóbulos, que sigue de pasadizo adentro del cerro, y los dos costados."""
    with en_boca(m):
        cara_con_arco(m, AN, H, FR, AW, AH, .38, .97)
        for s in (-1, 1):
            o = V((s * AN / 2, FR if s > 0 else HO, -.02))
            m.muro(o, (0, s, 0), HO - FR, H + .02, "arenisca", tono=por(ROJA, .96), v0=.02)
            a = AW / 2 + .045 + (AN / 2 - AW / 2 - .045) / 2
            m.bloque((s * a, FR + .010, .045), (AN / 2 - AW / 2 - .045 + .02, .076, .130), "arenisca", .010, tono=por(OSCURA, 1.1), sin=("z-", "y+"))


@pieza
def costados_boca(m):
    """A los dos lados del arco, un nicho apuntado con su filete de mármol y, arriba, un rombo embutido."""
    with en_boca(m):
        for s in (-1, 1):
            a, w = s * .438, .105
            q = [(a + x, z) for x, z in [(-w / 2, .20), *ojiva(w, .50, .62, cerca(8, 4)), (w / 2, .20)]]
            m.cara([(x, FR - .003, z) for x, z in q], [uvr("arenisca", 1 + x, .45 - .4 * z) for x, z in q], (0, -1, 0), OSCURA)
            filete(m, FR - .003, q + q[:1], .017)
            m.cara([(a + x, FR - .006, .80 + z) for x, z in ((-.040, 0), (0, -.055), (.040, 0), (0, .055))], [uvr("arenisca", .30 + x, .2 + z) for x, z in ((0, .04), (.04, 0), (.08, .04), (.04, .08))], (0, -1, 0), MARMOL)


@pieza
def techo_boca(m):
    """El alero de losas sobre sus ménsulas, con el canto de mármol, y la azotea."""
    with en_boca(m):
        w, d, y = AN, HO - FR, (HO + FR) / 2
        T.alero_piedra(m, w, d, H - .015, .070, .032, "seo", 0, y, tono=ROSADA, mensulas=.17)
        x, f, z = w / 2 + .070, FR - .072, H - .055
        for a, b in (((-x, f, z), (x, f, z)), ((-x - .002, f, z), (-x - .002, HO, z)), ((x + .002, f, z), (x + .002, HO, z))):
            m.viga(a, b, .012, .022, reg="arenisca", tono=MARMOL, bisel=0)
        T.pretil(m, w, d, H, .105, "seno", 0, y, tono=MARMOL, piso=SOLADO, pomos=False)
        for x in (-.45, -.14, .20, .47):
            m.mancha((x, FR - .01, H - .09), "chorro", m.r.uniform(.04, .07), m.r.uniform(.12, .30), .6)


@pieza
def chapa_reino(m):
    """La faja del reino ya la lleva el pretil; acá, los pomos de loto que la rematan en las puntas."""
    with en_boca(m):
        for s in (-1, 1):
            c = V((s * (AN / 2 - .022), FR + .022, H - .01))
            m.bloque(c + ARRIBA * .070, (.070, .070, .150), "arenisca", .006, tono=ROSADA, sin=("z-",))
            m.torno(c + ARRIBA * .140, [(.018, 0), (.040, .020), (.038, .046), (.016, .074), (.001, .106)], 8, "arenisca", MARMOL)


# ---------- el cartel ----------
def _en_cartel(m):
    """Adentro, el origen es el pie del poste de la izquierda y X corre hasta el otro."""
    a, b = N.CARTEL
    return puesto(m, a.x, a.y, 0, math.degrees(math.atan2((b - a).y, (b - a).x)))


LARGO = (N.CARTEL[1] - N.CARTEL[0]).length


@pieza
def tramo(m, c, perfil):
    """Un tambor de la caña: en la obra llega entero, y no en tablas."""
    m.torno(c, perfil, 10, "arenisca", por(ROJA, m.r.uniform(.94, 1.12)))


@pieza
def alminar(m, x, h):
    """Un alminar fino de arenisca: el pie de ocho lados, la caña con sus anillos de mármol, el balconcito y el bulbo blanco."""
    r = lambda z: .082 - .022 * z / h
    m.torno((x, 0, -.02), [(.118, 0), (.118, .12), (.092, .16)], 8, "arenisca", OSCURA, fase=math.pi / 8)
    k = cerca(5, 3)
    cortes = [.13 + (h - .13) * i / k for i in range(k + 1)]
    for i, (a, b) in enumerate(zip(cortes, cortes[1:])):
        tramo(m, (x, 0, a), [(r(a), 0), (r(b), b - a)])
        if i:
            m.torno((x, 0, a), [(r(a), -.022), (r(a) + .013, -.012), (r(a) + .013, .012), (r(a), .022)], 10, "arenisca", MARMOL)
    m.torno((x, 0, h), [(.060, -.050), (.104, -.004), (.106, .018), (.066, .020), (.060, .070)], 10, "arenisca", ROSADA)
    T.cupula(m, (x, 0, h + .066), .094, gajos=8)


@pieza
def cartel(m):
    """Los dos alminares y los palos de madera oscura de donde cuelga el paño, atados con soga."""
    ha, hb = N.ALTO_CARTEL
    with _en_cartel(m):
        alminar(m, 0, ha)
        alminar(m, LARGO, hb)
        for baja in (.12, .76):
            m.viga((-.14, -.084, ha - baja), (LARGO + .14, -.084, hb - baja), .048, .054, tono=por(T.MARCO, m.r.uniform(.66, .78)), segs=cerca(3, 1), combado=.005, bisel=.2)
            for x, h in ((0, ha), (LARGO, hb)):
                for s in (-1, 1):
                    m.bloque((x + s * .088, -.084, h - baja), (.030, .062, .068), "arenisca", cerca(.008, 0), tono=MARMOL)


@pieza
def pano_cartel(m):
    """El paño del reino con el sol de la bandera, atado arriba, y el borde de abajo en ondas, como los toldos. En la bandera el sol está al lado del mástil:
    acá va en el medio, con la tela espejada a los dos lados."""
    ha, hb = N.ALTO_CARTEL
    x0, x1, lazos = .075, LARGO - .075, 8
    nu, nv = cerca((32, 9), (16, 4))
    W, A, sem = ancho_reg("insignia"), alto_reg("insignia"), 3.1

    def f(i, j):
        s, q = i / nu, j / nv
        x = x0 + (x1 - x0) * s
        fr = abs(((s * lazos) % 1) - .5) * 2
        cae = .020 * (1 - fr) ** 1.5
        onda = .050 * fr ** 2
        z = ha + (hb - ha) * x / LARGO - .175 - cae * (1 - q) - q * (.535 - onda - cae)
        pan = math.sin(math.pi * q) * math.sin(math.pi * s)
        plie = .009 * math.cos(2 * math.pi * s * lazos) * (1 - q) ** 1.6 + .010 * ruido((x * 3.2, q * 1.6, sem), 1.0, 2)
        k = 1.12 + 6.0 * plie - .10 * (1 - q) ** 6 + .05 * pan
        return V((x, -.074 - .040 * pan - plie, z)), uvr("insignia", .27 * W + (W - .016) * abs(s - .5), .008 + (A - .016) * q), (k, k, k)
    with _en_cartel(m):
        m.grilla(f, nu, nv, hacia=(0, -1, 0))
        m.grilla(lambda i, j: (lambda p, uv, c: (p + V((0, .006, 0)), uv, por(c, .72)))(*f(i * 2, j * cerca(3, 2))), nu // 2, nv // cerca(3, 2), hacia=(0, 1, 0))
        if malla.BAJO:
            return
        for i in range(lazos + 1):
            for q, s in ((0, 1), (1, -1)):
                p = f(min(nu - .4, max(.4, i / lazos * nu)), q * nv)[0]
                m.tubo(p + V((0, -.004, -.012 * s)), p + V((0, -.020, .050 * s)), .0065, n=5, reg="cuerda", tono=1.0)


# ---------- la entrada chica ----------
@pieza
def entrada_chica(m):
    """Por donde salen los rieles, a la izquierda: un cubo de arenisca con su arco de lóbulos y el alero."""
    with puesto(m, *CHICA, 0, GRADOS):
        cara_con_arco(m, CW, CH, -CD / 2, .33, .48, .34, CD / 2 - .02, 3, .063)
        for o, d, L in T.lados(CW, CD)[1:]:
            m.muro(o - ARRIBA * .02, d, L, CH + .02, "arenisca", tono=por(ROJA, .96), v0=.02)
        T.alero_piedra(m, CW, CD, CH - .010, .055, .026, "seo", tono=ROSADA, mensulas=.15)
        T.losa(m, 0, 0, CH - .012, CW + .020, CD + .020, .040, tono=MARMOL)


@pieza
def templete(m):
    """El chhatri de arriba de la entrada: cuatro columnas de arenisca, el alero y la cúpula blanca. Es lo que se ve de lejos."""
    with puesto(m, *CHICA, 0, GRADOS):
        T.templete(m, (0, 0, CH + .026), TA, .32, .200, tono=ROSADA, base=.030, sale=.060)


# ---------- lo que se usa ----------
@pieza
def canastos(m):
    """Un canasto de mineral y, al lado, los cántaros del agua."""
    N.canasto(m, N.S(1.17, .80), .092, .150)
    T.cantaro(m, N.S(1.31, .97), .066)
    T.cantaro(m, N.S(1.41, .83), .050)
    for x, z, r in ((1.12, 1.00, .044), (1.20, 1.10, .030)):
        N.cascote(m, N.S(x, z, -.004), r, (1.7, 1.67, 1.62), "mena", .85, 10)


@pieza
def herramientas(m):
    """Un pico y una pala contra el costado del portal."""
    with en_boca(m):
        N.pico(m, (.715, .015, .002), (.552, .055, .455), (.1, 1, .1))
        N.pala(m, (.680, .160, .0), (.546, .175, .44), (1, .2, .3))


ENTERAS = (*N.ENTERAS, "cantaro", "cupula", "remate", "columna")
LUGARES = {}


def armar():
    m = Malla(1220)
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
    templete(m); van("entrada chica")
    canastos(m); van("canastos")
    herramientas(m)
    LUGARES["Llama"] = N.farol(m)
    N.puntales(m); van("herramientas, farol y puntales")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 4, .010)
    bultos.revisar(m)
    return {"mogola_mina": m}


if __name__ == "__main__":
    from armado.variante import Variante
    # el paño va de una pieza: por partes, el dorso que se le agrega a la cara de atrás tapa la pintura de la de adelante hasta el final. Y la chapa de mármol del
    # arco, también: su dorso le tapaba el hueco, y era un cuadrado negro suelto en la obra y entre los escombros
    obra = Variante(etnia.RAIZ / "arte/edificios/mina_obra.py", juntas=(*ENTERAS, "pano_cartel", "arco", "tramo"), partes={"templete": (.300, .400)})
    taller.sacar("mogola_mina", armar, (1024, 1024), 4, salida=etnia.carpeta(D), obras=taller.con_obra({"mogola_mina": obra}, sys.modules[__name__], N, T, O, N.ob))
    taller.anotar("edificios/edificio6_etnia9.tscn", LUGARES)
