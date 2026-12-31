"""La posada griega, de 3x3: una taberna. La mesa de afuera, los escalones, el palenque y el farol son los de todos (arte/edificios/posada.py).

Mismos lugares y misma silueta que la neutra. Lo que cambia:
  la casa        abajo, piedra poligonal y cal; arriba, medias columnas y un frontón del reino, con dos aguas de teja
  las ventanas   el pergamino encendido, derecho, entre marcos de mármol
  la chimenea    una estela, con la banda del reino, la greca y las palmetas
  la terraza     sobre columnas en lugar de arcos, con una parra que le da sombra a las mesas
  las bolas      blancas de las esquinas: dos crateras de mármol, igual de redondas
  los carteles   un ánfora y dos racimos
  los toneles    tinajas; atrás, un olivo
Semillas 3350 en adelante. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys
import types

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import compartido as C  # noqa: E402
import fuerte as F  # noqa: E402
import malla  # noqa: E402
import obra as O  # noqa: E402
import objetos as ob  # noqa: E402
import partes as G  # noqa: E402
import taller  # noqa: E402
from compartido import TEJA, cerca, puesto  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, uvr  # noqa: E402

N = C.neutro("posada")
N.ob = types.SimpleNamespace(**{k: getattr(ob, k) for k in ("yuyo", "cajon")}, barril=lambda m, c, r, h: G.tinaja(m, c, h, tapa=m.r.random() < .5))
CU, CV, PB, TZ, PIL = N.CU, N.CV, N.PB, N.TZ, N.PIL
TU0, TU1, TV0, TV1, SUBE = N.TU0, N.TU1, N.TV0, N.TV1, N.SUBE
ZG = 3 * N.ALZA                              # el piso de la galería de abajo
ZW, PEND = 1.80, .80                         # donde terminan las paredes, y lo que sube el techo
W, FD, W2, D2 = N.W, N.D, N.W2, N.D2
FR = CV - D2 / 2                             # la pared del frente, arriba
CHIM = (CU + .235, CV + .27)


# ---------- la casa ----------
@N.en_la_posada
def muros_bajos(m):
    """Piedra poligonal hasta la rodilla y cal; al medio del frente, la entrada iluminada."""
    c, w, h = W / 2, .36, .56
    for k, (o, d, L) in enumerate(O.lados(W, FD, CU, CV)):
        n = d.cross(ARRIBA)
        for a, b in ((0, c - w / 2 - .05), (c + w / 2 + .05, L)) if k == 0 else ((0, L),):
            C.poligonal(m, o + d * a, o + d * b, -.02, .30, por(C.CALIZA, .94), .20, .15)
        C.pared(m, o, o + d * L, 0, PB, G.BLANCA if k == 0 else G.CREMA, [("h", c - w / 2, 0, w, h)] if k == 0 else (), 0)
        if k == 0:
            q = [o + d * (c + s * w / 2) - n * .050 + ARRIBA * z for s, z in ((-1, 0), (1, 0), (1, h), (-1, h))]
            m.cara(q, [uvr("lona", *e) for e in ((.3, .4), (.3 + w, .4), (.3 + w, .05), (.3, .05))], n, (2.0, 1.22, .46))
    g = lambda x, z, e: V((CU + x, CV - FD / 2 - e, z))
    for s in (-1, 1):                           # las jambas, el dintel y las hojas abiertas de par en par
        m.bloque(g(s * (w / 2 + .030), h / 2, .012), (.070, .085, h), "marmol", .008, tono=C.MARMOL, sin=("z-", "y+"))
        a = g(s * (w / 2 - .004), .02, .055)
        e = V((s * .30, -.95, 0))
        nn = V((.95, s * .30, 0))
        for i in range(2):
            p = a + e * (.045 + .088 * i)
            m.tabla(p, p + ARRIBA * (h - .03), .085, .022, nn, por(G.CEDRO, 1.15), segs=1, dorso=True)
    m.bloque(g(0, h + .035, .016), (w + .20, .095, .070), "marmol", .008, tono=por(C.MARMOL, 1.05), sin=("y+",))
    m.bloque(g(0, .025, .075), (w + .16, .15, .055), "piedra", .010, tono=por(C.CLARA, .92), sin=("z-",))
    m.bloque(g(.315, .46, .025), (.070, .060, .150), "marmol", .007, tono=C.MARMOL, sin=("y+",))      # de acá sale el farol
    C.losa(m, (CU, CV, PB - .005), W + .09, FD + .09, .050, por(C.SILLAR, 1.05))


@N.en_la_posada
def planta_alta(m):
    """Las paredes de arriba, con medias columnas al frente y los cuadros del reino debajo del techo."""
    z0 = PB + .045
    for k, (o, d, L) in enumerate(O.lados(W2, D2, CU, CV)):
        C.pared(m, o, o + d * L, z0, ZW, G.BLANCA if k < 2 else G.CREMA, [("v", .20, .42, .15, .20), ("v", .58, .42, .15, .20)] if k == 2 else [("v", .42, .42, .15, .20)] if k == 3 else (), 0)
        F.cuadros(m, o, d, L, ZW - .050, 7, .072, .004)
    for x in (-W2 / 2 + .045, -.215, .215, W2 / 2 - .045):
        G.columna(m, (CU + x, FR - .012, z0), .040, ZW - .095 - z0, tono=por(C.MARMOL, 1.06), acanalada=True)
    m.bloque((CU, FR - .020, ZW - .093), (W2 + .05, .075, .026), "losas", .005, tono=por(C.SILLAR, 1.08), sin=("y+",))


@N.en_la_posada
def ventanas(m):
    """La grande del frente y las tres del costado, con el pergamino encendido."""
    c = V((CU, FR - .006, 1.165))
    N.pergamino(m, c, V((1, 0, 0)), ARRIBA, V((0, -1, 0)), .235, .335, 0, por(G.CEDRO, 1.5))
    for s in (-1, 1):
        m.bloque(c + V((s * .142, -.012, .165)), (.040, .050, .40), "marmol", .006, tono=C.MARMOL, sin=("y+",))
    for z, w in ((-.022, .36), (.352, .34)):
        m.bloque(c + V((0, -.020, z)), (w, .065, .036), "marmol", .006, tono=por(C.MARMOL, 1.05), sin=("y+",))
    o, d, L = O.lados(W2, D2, CU, CV)[1]
    for x in (.20, .50, .80):
        c = o + d * (x * L) + V((.004, 0, 1.115))
        N.pergamino(m, c, d, ARRIBA, d.cross(ARRIBA), .135, .28, 0, por(G.CEDRO, 1.5))
        for z in (-.020, .300):
            m.bloque(c + V((.016, 0, z)), (.215, .055, .034), "marmol", .005, math.pi / 2, tono=C.MARMOL, sin=("y+",))


@N.en_la_posada
def techo(m):
    """Dos aguas de teja, con el triángulo del reino hacia la calle, la greca y las palmetas."""
    w = W2 + .05
    z = G.fronton(m, CU, FR - .020, w, ZW, PEND, D2 + .04, reino=True, tono=TEJA, sem=31.0, remates=False, alero=.110, vuela=.085, h_arq=.004)
    H = PEND * w / 2
    F.aspis(m, (CU, FR - .042, ZW + .125), (0, -1, 0), .085)
    F.palmeta(m, (CU, FR - .085, ZW + H + .050), .150)
    F.palmeta(m, (CU, CV + D2 / 2 + .08, ZW + H + .050), .150, (0, 1, 0))
    for s in (-1, 1):
        F.palmeta(m, (CU + s * (w / 2 + .085), FR - .080, ZW - .030), .100)
    return z


@N.en_la_posada
def chimenea(m):
    """Arranca adentro de la casa: del tejado para arriba se ve la banda del reino."""
    with puesto(m, *CHIM, 1.58):
        C.chimenea(m, (0, 0), 1.14, .135, .120, (1.0,))


# ---------- la terraza ----------
@N.en_la_posada
def arcadas(m):
    """La galería de abajo: columnas y un dintel, con la luz de adentro; atrás, pared."""
    z1 = TZ - .045
    lados = ((TU0 + .02, TV0 + .045), (TU1 - .045, TV0 + .045), (TU1 - .045, SUBE[0] - .045))
    for (a, b), k in zip(zip(lados, lados[1:]), (4, 2)):
        a, b = V((*a, 0)), V((*b, 0))
        d, L = (b - a).normalized(), (b - a).length
        for i in range(k + 1) if k == 4 else range(1, k + 1):
            G.columna(m, a + d * (L * i / k) + ARRIBA * ZG, .036, z1 - .055 - ZG, tono=por(C.MARMOL, 1.05))
        m.bloque((a + b) / 2 + ARRIBA * (z1 - .025), (L + .09, .085, .060), "losas", .006, math.atan2(d.y, d.x), tono=C.SILLAR)
    C.pared(m, (TU1, SUBE[1]), (TU1, TV1), ZG, z1, G.BLANCA, zocalo=.12)
    C.pared(m, (TU1, TV1), (TU0, TV1), -.02, z1, G.CREMA, [("v", .30, .32, .15, .18)], .20)
    m.cara([V((u, v, ZG + .004)) for u, v in ((TU0, TV0 + .02), (TU1 - .02, TV0 + .02), (TU1 - .02, SUBE[0]), (TU0, SUBE[0]))], [uvr("tabla", .1 + a, .02 + b) for a, b in ((0, 0), (.7, 0), (.7, .3), (0, .3))], ARRIBA, por(N.ADENTRO, .55))
    m.cara([V((u, SUBE[0], z)) for u, z in ((TU0, ZG), (TU1 - .02, ZG), (TU1 - .02, z1), (TU0, z1))], [uvr("cal", .3 + a, b) for a, b in ((0, .42), (.7, .42), (.7, .02), (0, .02))], (0, -1, 0), N.ADENTRO)
    m.cara([V((TU0 + .002, v, z)) for v, z in ((TV0 + .02, ZG), (SUBE[0], ZG), (SUBE[0], z1), (TV0 + .02, z1))], [uvr("cal", 1.3 + a, b) for a, b in ((0, .42), (.4, .42), (.4, .02), (0, .02))], (1, 0, 0), por(N.ADENTRO, .8))


@N.en_la_posada
def pilares(m):
    """Los dos de las esquinas del este, con sus crateras blancas: lo más claro de la posada."""
    for v in (TV0 + PIL / 2 - .02, TV1 - PIL / 2 + .02):
        u = TU1 - PIL / 2 + .02
        m.bloque((u, v, TZ + .155), (PIL, PIL, .31), "marmol", .010, tono=por(C.MARMOL, .98), sin=("z-",))
        m.bloque((u, v, TZ + .327), (PIL + .040, PIL + .040, .034), "losas", .006, tono=por(C.SILLAR, 1.08), sin=("z-",))
        z, t = TZ + .344, por(C.MARMOL, 1.10)
        m.torno((u, v, z), [(.058, 0), (.062, .012), (.040, .026), (.088, .058), (.118, .100), (.122, .140), (.104, .180), (.066, .208), (.060, .226), (.086, .246), (.070, .247), (.044, .228)], 16, "marmol", t)
        m.cara([V((u + math.cos(i * math.pi / 4) * .062, v + math.sin(i * math.pi / 4) * .062, z + .238)) for i in range(8)], [uvr("hueco", .1, .05)] * 8, ARRIBA)
        for s in (-1, 1):
            q = [V((u + s * a, v, z + b)) for a, b in ((.066, .222), (.135, .218), (.116, .150))]
            for a, b in zip(q, q[1:]):
                m.tubo(a, b, .011, .010, 5, reg="marmol", tono=t, caps=(False, False))


@N.en_la_posada
def barandas(m):
    """Al sur y al norte, un antepecho del reino con su greca; al este, balaustres a los lados de la subida."""
    z0, z1 = TZ, TZ + .235
    u0, u1 = TU0 + .02, TU1 - PIL + .02
    for v in (TV0 + .035, TV1 - .035):
        m.bloque(((u0 + u1) / 2, v, (z0 + z1) / 2), (u1 - u0, .044, z1 - z0), "cal", 0, tono=G.BLANCA, sin=("z-", "z+"))
        for a, b in ((V((u0, v - .022, 0)), V((u1, v - .022, 0))), (V((u1, v + .022, 0)), V((u0, v + .022, 0)))):
            C.faja(m, a, b, z0 + .020, z1 - .088, .011, 1.1)
            C.greca(m, a, b, z1 - .084, .074, .011)
        m.bloque(((u0 + u1) / 2, v, z1 + .015), (u1 - u0 + .02, .070, .034), "losas", .006, tono=por(C.SILLAR, 1.08))
    u = TU1 - .045
    for a, b in ((TV0 + PIL - .02, SUBE[0] - .02), (SUBE[1] + .02, TV1 - PIL + .02)):
        m.bloque((u, (a + b) / 2, z1 + .015), (.062, abs(b - a) + .03, .034), "losas", .006, tono=por(C.SILLAR, 1.08))
        k = max(1, round((b - a) / .10))
        for i in range(k):
            m.torno((u, a + (b - a) * (i + .5) / k, z0), [(.024, 0), (.024, .02), (.013, .04), (.024, .11), (.013, .18), (.024, z1 - z0)], 7, "marmol", por(C.MARMOL, 1.04))
    for y in (SUBE[0] - .02, SUBE[1] + .02):
        m.bloque((u, y, TZ + .145), (.056, .056, .29), "marmol", .006, tono=C.MARMOL, sin=("z-",))


@N.en_la_posada
def parra(m):
    """La sombra de las mesas."""
    with puesto(m, 0, 0, TZ):
        G.parral(m, TU0 + .05, TU1 - .12, .04, TV1 - .055, .60, cerca(8, 7), patas=((1, 0), (0, 0), (1, 1)))


# ---------- los carteles ----------
@pieza
def cartel(m, c, a, b, n, w, h, *_):
    """El campo del reino en un marco de piedra clara, con un ánfora y dos racimos: ni letras ni números."""
    p = lambda x, y, e=0.0: c + a * x + b * y + n * e
    k = 2 if malla.BAJO else 3
    for i in range(k):
        y = -h / 2 + h * (i + .5) / k
        m.viga(p(-w / 2, y), p(w / 2, y), h / k - .002, .022, arriba=n, reg="tabla", bisel=.08, tono=m.r.uniform(1.10, 1.28) * .70, x=1.0, caps=False)
    for s in (-1, 1):
        m.viga(p(-w / 2 - .030, s * (h / 2 + .010), .006), p(w / 2 + .030, s * (h / 2 + .010), .006), .040, .042, arriba=n, reg="marmol", tono=C.MARMOL, bisel=.2)
        m.viga(p(s * (w / 2 + .010), -h / 2, .004), p(s * (w / 2 + .010), h / 2, .004), .040, .040, arriba=n, reg="marmol", tono=C.MARMOL, bisel=.2)
    g = h * .84

    def pinta(pts, dx=0.0, t=(1.34, 1.28, 1.14)):
        cx, cy = (sum(q[i] for q in pts) / len(pts) for i in (0, 1))
        for e, tt, f in ((.0125, N.TINTA, 1.0), (.0150, t, 0)):
            q = [(dx + x * g + f * math.copysign(.010, x - cx), y * g + f * math.copysign(.010, y - cy)) for x, y in pts]
            m.cara([p(x, y, e) for x, y in q], [uvr("lona", .5 + x, .15 + y) for x, y in q], n, tt)
    pinta([(-.05, -.50), (.05, -.50), (.13, -.30), (-.13, -.30)])
    pinta([(-.13, -.30), (.13, -.30), (.24, .06), (.20, .18), (-.20, .18), (-.24, .06)])
    pinta([(-.08, .18), (.08, .18), (.08, .36), (.15, .48), (-.15, .48), (-.08, .36)])
    for s in (-1, 1):
        pinta([(s * .11, .38), (s * .30, .34), (s * .26, .14), (s * .19, .16), (s * .22, .28), (s * .11, .30)][::s])
        dx = s * (w / 4 + g * .13)
        for x, y in ((-.12, .20), (.04, .20), (-.04, .02), (.12, .04), (.04, -.16)) if not malla.BAJO else ((0, .08),):
            r = .085 if not malla.BAJO else .20
            pinta([(x + r * math.cos(math.pi * i / 3), y + r * math.sin(math.pi * i / 3)) for i in range(6)], dx)


N.cartel = cartel


@N.en_la_posada
def olivo(m):
    G.arbolito(m, (.92, .80, 0), 1.05, .21, bolas=6)


ENTERAS = ("columna", "anfora", "tinaja", "palmeta", "aspis", "mesa_redonda", "cartel", "arbolito", "yuyo")
LUGARES = {}


def armar():
    m = Malla(3350)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    muros_bajos(m); van("planta baja")
    planta_alta(m); van("planta alta")
    ventanas(m); van("ventanas")
    techo(m); van("techo")
    chimenea(m); van("chimenea")
    N.escalones(m, C.CLARA); van("escalones")
    arcadas(m)
    N.piso_terraza(m, (1.30, 1.08, .86), C.CLARA); van("terraza")
    pilares(m); van("crateras")
    barandas(m); van("barandas")
    N.cartel_del_frente(m)
    N.cartel_de_atras(m); van("carteles")
    N.mesas(m)
    N.mesa_de_afuera(m)
    N.toneles(m)
    N.palenque(m); van("mesas y tinajas")
    parra(m)
    olivo(m); van("parra y olivo")
    punta = N.farol(m)
    N.sendero(m, C.CALIZA)
    N.al_pie(m); van("suelo")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 5, .012)
    B = N.BASE
    LUGARES.update({"Humo": B @ V((*CHIM, 2.72)), "Farol": punta, "LuzDeAdentro": B @ V((.36, -.20, .46))})
    return {"posada": m}


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/posada_obra.py", juntas=(*ENTERAS, "parral"), partes={"parra": (.780, .850), "olivo": (.880, .920)}, es={"planta_alta": "costados", "ventanas": "ventana_ataud"},
                    SIN_REVES=("sendero", "chimenea"), SIN_REVES_LEJOS=("muros_bajos", "costados", "arcadas", "barandas"), TROZO=(.30, .19), MENUDO=2e-3)
    taller.sacar("griega_posada", armar, (1024, 1024), 5, salida=etnia.carpeta(D),
                 obras=taller.con_obra({"posada": obra}, sys.modules[__name__], C, F, G, O, N, ob, N.ob))
    taller.anotar("edificios/edificio3_etnia3.tscn", LUGARES)
