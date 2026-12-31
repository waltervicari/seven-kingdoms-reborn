"""La mina zulú, de 3x3 casilleros: el cerro, la vía y los lugares del neutro (arte/edificios/mina.py), hechos por la gente de la sede y del fuerte.

La boca es un túnel de paja atada con sogas, como el portón del fuerte, entre dos pilares de barro con la faja del reino y un cráneo de vaca arriba. La
entrada chica es una cúpula de paja, como sus casas. El cartel es un cuero de vaca estirado en un marco de troncos, con el paño del reino cosido encima, sobre dos pies de
barro. Una empalizada descortezada sostiene la tierra, y un escudo grande descansa contra ella. El cerro es de roca colorada.
S(este, sur, alto), como en la ficha. Semilla 10600. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import importlib.util
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
sys.path.insert(1, str(pathlib.Path(__file__).parent / "modulos"))
import edif as E  # noqa: E402
import fuerte as F  # noqa: E402  antes que el neutro, que pone adelante la carpeta normanda, con otro fuerte.py
import malla  # noqa: E402
import numpy as np  # noqa: E402
import obra as O  # noqa: E402
import objetos as ob  # noqa: E402
import partes as Z  # noqa: E402
import taller  # noqa: E402
from malla import ARRIBA, Malla, V, alto_reg, ancho_reg, pieza, por, uvr  # noqa: E402

_e = importlib.util.spec_from_file_location("mina_neutra", taller.RAIZ / "arte/edificios/mina.py")
N = importlib.util.module_from_spec(_e)
sys.modules["mina_neutra"] = N
_e.loader.exec_module(N)
S = N.S

# ---------- el cerro: la misma forma, de roca colorada ----------
_TONOS = {N.CLARA: (1.16, .84, .62), N.MEDIA: (.88, .58, .42), N.PIZARRA: (.30, .21, .18), N.OCRE: (1.06, .74, .47)}
N.CAPAS = [(s, _TONOS.get(t), d) for s, t, d in N.CAPAS]
_huecos = N._huecos


def huecos(P):
    """Lo que el neutro deja libre y, además, el lugar de la cúpula de la entrada chica."""
    x, sur, z = P[..., 0], -P[..., 1], P[..., 2]
    return np.minimum(_huecos(P), np.max([np.abs(x + 1.23) - .32, -.30 - sur, sur - 1.0, z - .90], axis=0))


N._huecos = huecos


def en_boca():
    """La boca como si mirara al sur, con el medio en el origen: x a lo ancho, -y hacia afuera."""
    c, e, n, w = N._boca()
    return ob.en(c.x, c.y, math.degrees(math.atan2(e.y, e.x)))


def en_cartel():
    a, b = N.CARTEL
    d = b - a
    c = (a + b) / 2
    return ob.en(c.x, c.y, math.degrees(math.atan2(d.y, d.x))), d.length


# ---------- la boca ----------
F.LUZ, F.HOMBRO = .60, .52
LARGO = 2.05                              # cuántas veces más hondo es el túnel que el arco del fuerte


def _porton():
    """El arco del fuerte, traído a la boca y estirado hacia adentro."""
    c, e, n, w = N._boca()
    L = 1.0
    o = c - e * L / 2 - n * .21
    return e, n, L, lambda x, z, k=0.0: o + e * x + ARRIBA * z + n * (k * LARGO)


F._porton = _porton


def boca(m):
    antes, desde = len(m.C), len(m.T)
    F.arco(m)
    e, n, L, p = _porton()
    o = p(L / 2, F.HOMBRO)

    def tramo(q):                         # las patas, en dos; la vuelta, en gajos: un atado cada uno
        x, z = (q - o).dot(e), q.z - F.HOMBRO
        return (0, x > 0, int(q.z / F.HOMBRO * 2.99)) if z < 0 else (1, False, int(math.atan2(z, x) / math.pi * 5.99))
    E.pedazos(m, desde, tramo)
    for i in range(antes, len(m.C)):      # paja más vieja que la del fuerte: contra ella se recorta el cráneo, y lo más claro siguen siendo los rieles
        m.C[i] = por(m.C[i], (.82, .74, .64))


@pieza
def costados_boca(m):
    """Troncos acostados y parados que cierran entre el túnel de paja y la roca."""
    M, m.M = m.M, m.M @ en_boca()
    for y in (.60, .67, .74):
        m.tubo((-.53, y, .965 + m.r.uniform(-.01, .01)), (.53, y, .965 + m.r.uniform(-.01, .01)), .040, .036, 7, tono=por(F.PALO, m.r.uniform(.60, .80)))
        for s in (-1, 1):
            m.tubo((s * .50, y, -.03), (s * .485, y, .93), .038, .034, 7, tono=por(F.PALO, m.r.uniform(.60, .80)), caps=(False, False))
    m.M = M


@pieza
def cola(m, p, eje, r=.034):
    """Una cola de vaca atada en la punta de un palo: mechones claros y oscuros, uno encima del otro."""
    g = V(eje).to_track_quat('Z', 'Y').to_matrix()
    for i, c in enumerate(((1.15, 1.0, .78), (.42, .34, .27), (1.15, 1.0, .78))):
        s = 1 - .16 * i
        m.torno(V(p) + V(eje) * (.062 * i), [(r * .8 * s, .02), (r * 1.9 * s, 0), (r * 1.7 * s, .035), (r * .8 * s, .075)], 9, "hierba", c, giro=g)
    m.torno(V(p) + V(eje) * .185, [(r * .8, 0), (r * .5, .05), (.001, .10)], 8, "hierba", (1.15, 1.0, .78), giro=g)


@pieza
def pilares(m):
    """Los dos pilares de barro, con su faja del color del reino: las jambas."""
    M, m.M = m.M, m.M @ en_boca()
    for x, r, h, a, b in ((-.505, .098, 1.16, .60, .80), (.505, .104, 1.32, .60, .79)):
        Z.pilar(m, (x, -.10, -.02), r, h, (a, b))
        if malla.BAJO:                    # de lejos, tela lisa sobre la faja: ver CORDONES, en fuerte.py
            m.torno((x, -.10, -.02 + h * a - .008), [(r + .020, 0), (r + .020, h * (b - a) + .016)], 12, "manto", F.REINO())
        m.mancha(V((x, -.20, .10)), "barro", .18, 0, .8)
    m.M = M


@pieza
def socavon(m):
    """Lo de adentro: las paredes y el techo del túnel, oscuros, y dos marcos de palos."""
    M, m.M = m.M, m.M @ en_boca()
    x, y0, y1, h = .335, .42, .985, .90
    roca = lambda q, a: [uvr("roca", .2 + c.y * .6, .05 + (c.z if a else c.x + .4) * .5) for c in q]
    for s in (-1, 1):
        q = [V((s * x, y0, -.03)), V((s * x, y1, -.03)), V((s * x, y1, h)), V((s * x, y0, h))]
        m.cara(q, roca(q, 1), (-s, 0, 0), [(.34, .24, .18), (.12, .10, .09), (.12, .10, .09), (.34, .24, .18)])
    q = [V((-x, y0, h)), V((x, y0, h)), V((x, y1, h)), V((-x, y1, h))]
    m.cara(q, roca(q, 0), -ARRIBA, (.2, .16, .13))
    m.cara([V((-x, y1, -.03)), V((x, y1, -.03)), V((x, y1, h)), V((-x, y1, h))], [uvr("hueco", .1, .05)] * 4, (0, -1, 0), (.6, .6, .6))
    for y in (.52, .78):
        for s in (-1, 1):
            m.tubo((s * .290, y, -.03), (s * .275, y, .80), .034, .030, 7, tono=por(F.PALO, .7), caps=(False, False))
        m.tubo((-.32, y, .82), (.32, y, .82), .036, .034, 7, tono=por(F.PALO, .7))
    m.M = M


def trofeo(m):
    """El cráneo de la vaca que se mató al abrir la mina."""
    c, e, n, w = N._boca()
    F.craneo(m, c + n * .115 + ARRIBA * 1.02, n + ARRIBA * .30, .165)


# ---------- la empalizada ----------
FILAS = [[S(-.27, .735), S(-.06, .765), S(.17, .79)], [S(1.21, .36), S(1.36, .24), S(1.47, .04)]]


@pieza
def empalizada(m):
    """Troncos descortezados, clavados uno al lado del otro y volcados contra la roca, con sus varas atadas."""
    for k, pts in enumerate(FILAS):
        for a, b in zip(pts, pts[1:]):
            d = (b - a).normalized()
            n = d.cross(ARRIBA)
            c = max(2, round((b - a).length / (.095 if malla.BAJO else .068)))
            for i in range(c):
                p = a.lerp(b, (i + .5) / c)
                g = m.r.uniform(.031, .039) * (1.3 if malla.BAJO else 1)
                h = m.r.uniform(.60, .80) * (1.0 if k == 0 else .9)
                F.palo_claro(m, p - ARRIBA * .03, p - n * .075 + d * m.r.uniform(-.02, .02) + ARRIBA * h, g, g * .86, por(F.NUEVO if m.r.random() < .2 else F.TRONCO, m.r.uniform(.86, 1.12)), .08)
            for z in (.24, .50):
                q = n * (.052 - .075 * z / .7) + ARRIBA * z
                m.tubo(a + q - d * .03, b + q + d * .03, .017, .015, 6, tono=por(F.PALO, m.r.uniform(.70, .95)))
                if not malla.BAJO:
                    F.vueltas(m, a.lerp(b, .5) + q, d, .019, 3)


# ---------- la entrada chica ----------
CUPULA = lambda: Z.Forma(.275, .76, 2.1, .35, S(-1.225, .015), 8, .013, 41.0)


def entrada_chica(m):
    """Por donde sale la vía: una cúpula de paja, con la puerta sin hoja."""
    Fo = CUPULA()
    Z.paja(m, Fo, 4 if malla.BAJO else 6, Z.MIEL, (.04, .34), partes=3, mechas=.5)
    Z.varas(m, Fo, .012, Z.PALO_OSCURO, sale=.027)
    Z.nudo(m, Fo)
    Z.boca(m, Fo, .30, .38, a=Z.SUR + .40, puerta="hueco", grueso=.040, umbral=False)
    m.mancha(Fo.sobre(0, 0, .02, True), "hollin", .10, 0, .5)


# ---------- el cartel ----------
ALTO = 2.36


@pieza
def cartel(m):
    """Dos troncos en pies de barro, los travesaños atados, una cola de vaca en cada punta y el cráneo al medio."""
    G, L = en_cartel()
    M, m.M = m.M, m.M @ G
    for s in (-1, 1):
        x, t0 = s * L / 2, len(m.T)
        m.tubo((x, 0, -.05), (x + s * .02, 0, ALTO), .055, .043, 9, tono=por(F.PALO, m.r.uniform(.62, .76)), segs=2, combado=.012)
        t1 = len(m.T)
        m.torno((x, 0, -.02), [(.125, 0), (.112, .16), (.098, .34), (.078, .43), (.045, .455)], 12, "barro", por(Z.CAL, m.r.uniform(.86, .95)))
        pie = m.T[t1:]
        del m.T[t1:]
        cola(m, (x + s * .02, 0, ALTO - .05), ARRIBA, .042)
        palo = m.T[t0:]                                     # el palo y su cola, una sola pieza: suelta, al volcarse salía para arriba
        m.T[t0:] = pie
        E.mastil(m, palo)
        for z in (ALTO - .16, ALTO - .80):
            F.vueltas(m, (x, 0, z - .055), ARRIBA, .052, 2)
            F.vueltas(m, (x, 0, z + .055), ARRIBA, .050, 2)
    for z in (ALTO - .16, ALTO - .80):
        m.tubo((-L / 2 - .15, -.074, z), (L / 2 + .15, -.074, z + m.r.uniform(-.012, .012)), .034, .030, 8, tono=por(F.PALO, m.r.uniform(.68, .84)), segs=2, combado=.008)
    m.M = M
    n = m.M.to_3x3() @ (G.to_3x3() @ V((0, -1, 0)))
    F.craneo(m, G @ V((0, -.115, ALTO - .06)), n + ARRIBA * .25, .175)


@pieza
def pano_cartel(m):
    """El cuero, estirado de palo a palo, y encima el paño del reino con el escudo y las lanzas, en tres anchos cosidos."""
    G, L = en_cartel()
    M, m.M = m.M, m.M @ G
    zc, w, h = ALTO - .48, L + .02, .80
    nu, nv, fa = (8, 4, 1.3) if malla.BAJO else (18, 8, 1.3)

    def cuero(i, j, e=0.0):
        u, v = 2 * i / nu - 1, 2 * j / nv - 1
        a = u * (1 - .055 * (1 - v * v) - .030 * math.sin(v * 7 + fa)) * w / 2
        b = -v * (1 - .110 * (1 - u * u) + .045 * math.sin(u * 9 + fa) * (1 - u * u)) * h / 2
        y = -.112 + .012 * (1 - u * u) * (1 - v * v) + .006 * math.sin(u * 8 + v * 4)
        return V((a, y + e, zc + b)), uvr("piel", .02 + (ancho_reg("piel") - .04) * i / nu, .02 + (alto_reg("piel") - .04) * j / nv), por(F.CUERO, 1.06 - .16 * max(abs(u), abs(v)) ** 6)
    m.grilla(cuero, nu, nv, hacia=(0, -1, 0))
    m.grilla(lambda i, j: (cuero(i, j, .007)[0], uvr("piel", .1 + .02 * i, .1 + .02 * j), (.62, .52, .43)), nu, nv, hacia=(0, 1, 0))
    lw, lh = ancho_reg("insignia"), alto_reg("insignia")
    pw, ph = L - .20, .500
    for s0, s1, u0, u1 in ((0, .285, .990, .700), (.285, .690, .130, .505), (.690, 1, .660, .990)):      # así el escudo queda en el medio, y el borde da toda la vuelta
        ku, kv = (3, 2) if malla.BAJO else (8, 5)

        def f(i, j):
            t, q = i / ku, j / kv
            s = s0 + (s1 - s0) * t
            arr = .008 * math.sin(s * 23) * abs(1 - 2 * q)
            k = 1.14 + 3 * arr
            return V((pw * (s - .5), -.140 - arr - .014 * math.sin(math.pi * q), zc + ph * (.5 - q))), uvr("insignia", lw * (u0 + (u1 - u0) * t), .006 + (lh - .012) * q), (k, k, k)
        m.grilla(f, ku, kv, hacia=(0, -1, 0))
    for i in range(7) if not malla.BAJO else ():       # las sogas que estiran el cuero
        for v, s in ((0, 1), (nv, -1)):
            p = cuero(nu * (i + .5) / 7, v)[0]
            m.tubo(p + V((0, -.004, -.02 * s)), V((p.x + .02, -.106, zc + s * .325)), .0068, n=5, reg="cuerda", tono=(.95, .80, .58))
    m.M = M


# ---------- lo que se usa ----------
@pieza
def forro(m, reg="mimbre", tono=(1.18, .92, .68)):
    """Las ramas tejidas que forran la caja de la vagoneta, por afuera."""
    p, t, _ = N._lugar_via(N.VAGONETA)
    w = V((-t.y, t.x, 0))
    z0 = N.DURMIENTE + .003 + N.RIEL + .072 + .018
    zb, za = z0 + .044, z0 + .335
    esq = lambda f, a, b: p + t * a * (.185 + .100 * f) + w * b * (.112 + .093 * f) + ARRIBA * (zb + (za - zb) * f)
    e4 = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    for (a0, b0), (a1, b1) in zip(e4, e4[1:] + e4[:1]):
        n = ((t * (a0 + a1) + w * (b0 + b1)) - ARRIBA * .7).normalized()
        q = [esq(f, a, b) + n * .020 for f, a, b in ((.02, a0, b0), (.02, a1, b1), (.97, a1, b1), (.97, a0, b0))]
        l, u = (q[2] - q[3]).length, m.r.uniform(0, 3)
        m.cara(q, [uvr(reg, u + l * a, .02 + .30 * b) for a, b in ((.15, 1), (.85, 1), (1, 0), (0, 0))], n, por(tono, m.r.uniform(.92, 1.06)))


@pieza
def canastos(m):
    for x, z, r, h in ((1.17, .82, .092, .135), (1.32, .99, .078, .115)):
        m.torno(S(x, z), [(r * .70, 0), (r * .98, h * .5), (r, h), (r * .88, h * .98), (r * .84, h * .70)], 12, "cesto", m.r.uniform(.92, 1.06))
        for i in range(5):
            a = 2.4 * i
            rr = 0 if i == 4 else r * .46
            N.cascote(m, S(x + math.cos(a) * rr, z + math.sin(a) * rr, h * (.55 if rr else .85)), r * .46, (1.8, 1.77, 1.72), "mena", .9, 9)
    for x, z, r in ((1.12, 1.02, .044), (1.42, .84, .034), (1.20, 1.12, .030)):
        N.cascote(m, S(x, z, -.004), r, (1.7, 1.67, 1.62), "mena", .85, 9)
    Z.vasija(m, S(1.44, .62), .055)


@pieza
def herramientas(m):
    """Los del neutro, contra la empalizada: contra el túnel, el pico atravesaba la paja."""
    N.pico(m, S(.10, .925, .002), S(.09, .775, .470), (1, .3, .1))
    N.pala(m, S(-.12, .93, .0), S(-.13, .785, .44), (.2, -1, .3))


def escudo(m):
    """El de la guardia de la mina, contra la empalizada."""
    F.isihlangu(m, S(1.40, .40, .01), (.42, -.85, .30), .86, .40, -.05, "piel", (1.20, 1.15, 1.05), 7)


@pieza
def puntales(m):
    """Los dos palos con anillos, a los lados de la grieta, con su cola de vaca en la punta."""
    for a, d, largo, k in ((S(-.725, .30), S(-.10, -1), 1.42, 5), (S(-.33, .70), S(-.12, -1), 1.36, 5)):
        b = N._recostar(a, d, largo, .032)
        e = (b - a).normalized()
        m.tubo(a - ARRIBA * .03, b, .033, .027, 8, tono=por(F.PALO, .95), segs=2, combado=.004)
        for i in range(k):
            F.vueltas(m, a.lerp(b, (i + .8) / (k + .4)), e, .030, 2)
        cola(m, b - e * .06, e)


# Para la obra y el derrumbe: las funciones que arman una sola cosa, como en el neutro
ENTERAS = N.ENTERAS + ("craneo", "isihlangu", "vasija", "antorcha", "nudo", "cola")
LUGARES = {}


def armar():
    m = Malla(10600)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    N._esculpir(13000, 5800)
    N.corazon(m)
    N.penasco(m); van("cerro")
    N.derrumbe(m)
    N.yuyos(m); van("derrumbe y yuyos")
    boca(m)
    pilares(m)
    costados_boca(m)
    socavon(m)
    trofeo(m); van("boca")
    empalizada(m); van("empalizada")
    cartel(m)
    pano_cartel(m); van("cartel")
    N.durmientes(m)
    N.rieles(m); van("vía")
    N.vagoneta(m)
    forro(m)
    N.carga(m); van("vagoneta")
    entrada_chica(m); van("entrada chica")
    canastos(m)
    escudo(m)
    herramientas(m)
    c, e, n, w = N._boca()
    llama = F.antorcha(m, c + e * .505 + n * .195 + ARRIBA * .46, n)
    puntales(m); van("lo que se usa")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 4, .010)
    N.bultos.revisar(m)
    LUGARES.update({"Llama": llama})
    return {"mina": m}


if __name__ == "__main__":
    obra = E.variante("mina", (*ENTERAS, "pano_cartel", "forro"), FOCOS=[(.74, -.56, 1.06, 1.0), (-1.23, -.10, .70, .8), (-.68, -.70, .52, .7)],
                      partes={"socavon": (.095, .180), "pilares": (.150, .240), "trofeo": (.330, .345), "empalizada": (.420, .530), "forro": (.760, .765), "escudo": (.845, .860)})
    taller.sacar("zulu_mina", armar, (1024, 1024), 4, salida=etnia.carpeta(D), obras=taller.con_obra({"mina": obra}, sys.modules[__name__], N, E, F, Z, O, ob))
    taller.anotar(f"edificios/edificio6_etnia{D.RAZA}.tscn", LUGARES)
