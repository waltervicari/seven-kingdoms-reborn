"""La posada egipcia, de 3x3: una casa de la cerveza. La mesa de afuera, los escalones, el palenque y el farol son los de todos (arte/edificios/posada.py).

Mismos lugares y misma silueta que la neutra. Lo que cambia:
  la casa        abajo, adobe en talud; arriba, encalada, con la guarda de lotos y su gola pintada; en lugar del techo de tablones, la azotea, con un toldo de lino y
                 franjas del reino donde se duerme en verano
  las ventanas   el pergamino encendido, derecho, entre columnas de papiro y marcos rojos
  la chimenea    de adobe, encalada arriba, con la banda del reino y la gola
  la terraza     sobre columnas de papiro en lugar de arcos, con una sombra de esteras
  las bolas      blancas de las esquinas: dos vasijas de alabastro, igual de redondas
  los carteles   una jarra de cerveza entre dos flores de loto
  los toneles    vasijas; atrás, una datilera
Semillas 8850 en adelante. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys
import types

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import compartido as C  # noqa: E402
import malla  # noqa: E402
import obra as O  # noqa: E402
import objetos as ob  # noqa: E402
import partes as K  # noqa: E402
import sede as Q  # noqa: E402
import taller  # noqa: E402
from compartido import ARENA, CRUDO, puesto  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, uvr  # noqa: E402

N = C.neutro("posada")
N.ob = types.SimpleNamespace(**{k: getattr(ob, k) for k in ("yuyo", "cajon")}, barril=lambda m, c, r, h: K.vasija(m, c, h * 1.10, *(("yeso", K.TERRACOTA) if m.r.random() < .4 else ())))
CU, CV, PB, TZ, PIL = N.CU, N.CV, N.PB, N.TZ, N.PIL
TU0, TU1, TV0, TV1, SUBE = N.TU0, N.TU1, N.TV0, N.TV1, N.SUBE
ZG = 3 * N.ALZA                              # el piso de la galería de abajo
W, FD, W2, D2 = N.W + .06, N.D + .02, N.W2, N.D2
ZB, ZW = .82, 1.66                           # donde termina cada piso; arriba va su gola
FR = CV - D2 / 2
CHIM = (CU + .235, CV + .27)
MARCO = (1.10, .56, .40)


# ---------- la casa ----------
@N.en_la_posada
def muros_bajos(m):
    """Adobe en talud, con su gola; al medio del frente, la entrada iluminada."""
    w, h = .36, .56
    C.cuerpo(m, W, FD, 0, ZB, CRUDO, [("h", W / 2 - w / 2, 0, w, h)], (), [("v", .25, .45, .11, .17), ("v", .70, .45, .11, .17)], [("v", .45, .45, .11, .17)], cx=CU, cy=CV, zocalo=.15, banda="ocre", reg="adobe", talud=.024)
    y = CV - FD / 2
    m.cara([V((CU + s * w / 2, y + .048, z)) for s, z in ((-1, 0), (1, 0), (1, h), (-1, h))], [uvr("lona", *e) for e in ((.3, .4), (.3 + w, .4), (.3 + w, .05), (.3, .05))], (0, -1, 0), (2.0, 1.22, .46))
    for s in (-1, 1):                           # las jambas pintadas y la estera corrida a cada lado
        m.bloque((CU + s * (w / 2 + .026), y - .004, h / 2), (.060, .080, h), "yeso", .007, tono=MARCO, sin=("z-", "y+"))
        O.colgadura(m, (CU + s * (w / 2 - .055), y + .010, h - .012), (1, 0, 0), .100, h * .92, n=V((0, -1, 0)), reg="manto", sale=0, onda=.012, rota=0, tono=.95, vara=False, dorso=False)
    m.bloque((CU, y - .008, h + .040), (w + .19, .095, .080), "yeso", .008, tono=K.BLANCO, sin=("y+",))
    m.bloque((CU, y - .070, .022), (w + .16, .15, .050), "piedra", .010, tono=por(ARENA, 1.05), sin=("z-",))
    m.bloque((CU + .315, y - .016, .46), (.070, .070, .150), "yeso", .007, tono=K.BLANCO, sin=("y+",))      # de acá sale el farol


@N.en_la_posada
def planta_alta(m):
    """Encalada, con la guarda de lotos y la gola."""
    C.cuerpo(m, W2, D2, ZB + .036, ZW, K.CAL, (), (), [("r", .15, .30, .20, .24), ("r", .55, .30, .20, .24)], [("r", .40, .30, .20, .24)], cx=CU, cy=CV, zocalo=0, banda="friso", talud=.018)


@N.en_la_posada
def ventanas(m):
    """La grande del frente, entre dos columnas de papiro, y las tres del costado."""
    c = V((CU, FR + .006, 1.130))
    N.pergamino(m, c, V((1, 0, 0)), ARRIBA, V((0, -1, 0)), .260, .330, 0, por(MARCO, .95))
    for s in (-1, 1):
        K.columna(m, c + V((s * .185, -.030, -.010)), .350, .026)
    for z, w in ((-.030, .46), (.360, .48)):
        m.bloque(c + V((0, -.030, z)), (w, .095, .040), "yeso", .006, tono=K.BLANCO, sin=("y+",))
    o, d, L = O.lados(W2, D2, CU, CV)[1]
    for x in (.20, .50, .80):
        c = o + d * (x * L) + V((-.004, 0, 1.115))
        N.pergamino(m, c, d, ARRIBA, d.cross(ARRIBA), .140, .28, 0, por(MARCO, .95))
        m.bloque(c + V((.016, 0, .302)), (.225, .060, .036), "yeso", .005, math.pi / 2, tono=K.BLANCO, sin=("y+",))


@N.en_la_posada
def azotea(m):
    """El toldo de lino con franjas del reino, sobre cuatro columnas; abajo, el catre, una estera y el agua fresca."""
    piso, x0, x1, y0, y1 = ZW + .038, CU - .47, CU + .47, FR - .06, CV + .13
    z0, z1 = 2.115, 2.300
    f = C.toldo(m, (x0, y0, z0), (x1, y0, z0), (x0, y1, z1), (x1, y1, z1), ((0, .22, "manto"), (.22, .42, "lona"), (.42, .60, "manto"), (.60, .80, "lona"), (.80, 1, "manto")), flecha=.045)
    for y in (FR + .085, CV + .055):
        q = (y1 - y) / (y1 - y0)
        h = f(.5, q).z - .012
        m.tubo(V((x0 + .02, y, h - .018)), V((x1 - .02, y, h - .018)), .016, .016, 8, reg="yeso", tono=K.BLANCO)
        for x in (CU - W2 / 2 + .085, CU + W2 / 2 - .085):
            K.columna(m, (x, y, piso), h - .034 - piso, .027)
    for s, q in ((0, 1), (1, 1), (0, 0), (1, 0)):
        m.tubo(f(s, q), V((CU + (s - .5) * .84, FR + .02 if q else CV + .18, ZW + .12)), .006, n=4, reg="cuerda", tono=1.1, caps=(False, False))
    K.catre(m, CU - .12, CV - .22, piso, .1)
    K.tapete(m, CU + .22, CV - .25, piso, .20, .32, .05)
    K.vasija(m, (CU - .33, CV + .34, piso), .17)
    K.vasija(m, (CU - .18, CV + .39, piso), .14, "yeso", K.TERRACOTA)


@N.en_la_posada
def chimenea(m):
    """Arranca adentro de la casa: de la azotea para arriba se ve la banda del reino."""
    with puesto(m, *CHIM, 1.42):
        C.chimenea(m, (0, 0), 1.30, .140, .115)


# ---------- la terraza ----------
@N.en_la_posada
def arcadas(m):
    """La galería de abajo: columnas de papiro y un dintel pintado, con la luz de adentro; atrás, pared."""
    z1 = TZ - .045
    lados = ((TU0 + .02, TV0 + .045), (TU1 - .045, TV0 + .045), (TU1 - .045, SUBE[0] - .045))
    for (a, b), k in zip(zip(lados, lados[1:]), (4, 2)):
        a, b = V((*a, 0)), V((*b, 0))
        d, L = (b - a).normalized(), (b - a).length
        for i in range(k + 1) if k == 4 else range(1, k + 1):
            K.columna(m, a + d * (L * i / k) + ARRIBA * ZG, z1 - .055 - ZG, .030)
        m.bloque((a + b) / 2 + ARRIBA * (z1 - .025), (L + .09, .085, .060), "yeso", .006, math.atan2(d.y, d.x), tono=K.BLANCO)
    C.pared(m, (TU1, SUBE[1]), (TU1, TV1), ZG, z1, K.CREMA, zocalo=.10)
    C.pared(m, (TU1, TV1), (TU0, TV1), -.02, z1, CRUDO, [("v", .32, .34, .11, .17)], zocalo=.15, talud=.02)
    m.cara([V((u, v, ZG + .004)) for u, v in ((TU0, TV0 + .02), (TU1 - .02, TV0 + .02), (TU1 - .02, SUBE[0]), (TU0, SUBE[0]))], [uvr("tabla", .1 + a, .02 + b) for a, b in ((0, 0), (.7, 0), (.7, .3), (0, .3))], ARRIBA, por(N.ADENTRO, .55))
    m.cara([V((u, SUBE[0], z)) for u, z in ((TU0, ZG), (TU1 - .02, ZG), (TU1 - .02, z1), (TU0, z1))], [uvr("yeso", .3 + a, b) for a, b in ((0, .42), (.7, .42), (.7, .02), (0, .02))], (0, -1, 0), N.ADENTRO)
    m.cara([V((TU0 + .002, v, z)) for v, z in ((TV0 + .02, ZG), (SUBE[0], ZG), (SUBE[0], z1), (TV0 + .02, z1))], [uvr("yeso", 1.3 + a, b) for a, b in ((0, .42), (.4, .42), (.4, .02), (0, .02))], (1, 0, 0), por(N.ADENTRO, .8))


@N.en_la_posada
def pilares(m):
    """Los dos de las esquinas del este, con sus vasijas de alabastro: lo más claro de la posada."""
    for v in (TV0 + PIL / 2 - .02, TV1 - PIL / 2 + .02):
        u = TU1 - PIL / 2 + .02
        m.bloque((u, v, TZ + .155), (PIL, PIL, .31), "yeso", .010, tono=K.CREMA, sin=("z-",))
        m.bloque((u, v, TZ + .270), (PIL + .012, PIL + .012, .050), "yeso", 0, tono=Q.TINTA["azul"], sin=("z-",))
        m.bloque((u, v, TZ + .327), (PIL + .044, PIL + .044, .034), "yeso", .006, tono=K.BLANCO, sin=("z-",))
        z = TZ + .344
        m.torno((u, v, z), [(.052, 0), (.086, .028), (.118, .078), (.122, .120), (.106, .166), (.070, .196), (.052, .212), (.054, .232), (.076, .246), (.062, .247), (.040, .230)], 16, "yeso", por(K.BLANCO, 1.10))
        m.torno((u, v, z + .200), [(.060, 0), (.070, .004), (.066, .014), (.054, .018)], 12, "yeso", Q.TINTA["azul"])
        m.cara([V((u + math.cos(i * math.pi / 4) * .056, v + math.sin(i * math.pi / 4) * .056, z + .238)) for i in range(8)], [uvr("hueco", .1, .05)] * 8, ARRIBA)


@N.en_la_posada
def barandas(m):
    """Al sur y al norte, un antepecho del reino entre filetes blancos; al este, balaustres a los lados de la subida."""
    z0, z1 = TZ, TZ + .235
    u0, u1 = TU0 + .02, TU1 - PIL + .02
    for v in (TV0 + .035, TV1 - .035):
        m.bloque(((u0 + u1) / 2, v, (z0 + z1) / 2), (u1 - u0, .044, z1 - z0), "yeso", 0, tono=K.BLANCO, sin=("z-", "z+"))
        for a, b in ((V((u0, v - .022, 0)), V((u1, v - .022, 0))), (V((u1, v + .022, 0)), V((u0, v + .022, 0)))):
            C.faja(m, a, b, z0 + .030, z1 - .070, .011, 1.1)
            C.friso(m, a, b, z1 - .064, .011, .060)
        m.bloque(((u0 + u1) / 2, v, z1 + .015), (u1 - u0 + .02, .070, .034), "yeso", .010, tono=K.BLANCO)
    u = TU1 - .045
    for a, b in ((TV0 + PIL - .02, SUBE[0] - .02), (SUBE[1] + .02, TV1 - PIL + .02)):
        m.bloque((u, (a + b) / 2, z1 + .015), (.062, abs(b - a) + .03, .034), "yeso", .010, tono=K.BLANCO)
        k = max(1, round((b - a) / .10))
        for i in range(k):
            m.torno((u, a + (b - a) * (i + .5) / k, z0), [(.022, 0), (.014, .03), (.014, .17), (.026, .21), (.022, z1 - z0)], 7, "yeso", Q.TINTA["azul" if i % 2 else "rojo"])
    for y in (SUBE[0] - .02, SUBE[1] + .02):
        m.bloque((u, y, TZ + .145), (.056, .056, .29), "yeso", .006, tono=K.CREMA, sin=("z-",))


@N.en_la_posada
def sombra(m):
    """La de las mesas, de esteras."""
    K.sombra(m, TU0 + .06, TU1 - .13, .04, TV1 - .055, TZ, .60, None, .05)


# ---------- los carteles ----------
@pieza
def cartel(m, c, a, b, n, w, h, *_):
    """El campo del reino en un marco blanco, con una jarra de cerveza entre dos lotos: ni letras ni números."""
    p = lambda x, y, e=0.0: c + a * x + b * y + n * e
    k = 2 if malla.BAJO else 3
    for i in range(k):
        y = -h / 2 + h * (i + .5) / k
        m.viga(p(-w / 2, y), p(w / 2, y), h / k - .002, .022, arriba=n, reg="tabla", bisel=.08, tono=m.r.uniform(1.10, 1.28) * .70, x=1.0, caps=False)
    for s in (-1, 1):
        m.viga(p(-w / 2 - .030, s * (h / 2 + .010), .006), p(w / 2 + .030, s * (h / 2 + .010), .006), .040, .042, arriba=n, reg="yeso", tono=K.BLANCO, bisel=.2)
        m.viga(p(s * (w / 2 + .010), -h / 2, .004), p(s * (w / 2 + .010), h / 2, .004), .040, .040, arriba=n, reg="yeso", tono=K.BLANCO, bisel=.2)
    g = h * .84

    def pinta(pts, dx=0.0, t=(1.34, 1.28, 1.14)):
        cx, cy = (sum(q[i] for q in pts) / len(pts) for i in (0, 1))
        for e, tt, f in ((.0125, N.TINTA, 1.0), (.0150, t, 0)):
            q = [(dx + x * g + f * math.copysign(.010, x - cx), y * g + f * math.copysign(.010, y - cy)) for x, y in pts]
            m.cara([p(x, y, e) for x, y in q], [uvr("lona", .5 + x, .15 + y) for x, y in q], n, tt)
    pinta([(-.06, -.50), (.06, -.50), (.20, -.24), (.23, .04), (.12, .24), (-.12, .24), (-.23, .04), (-.20, -.24)])
    pinta([(-.10, .24), (.10, .24), (.14, .46), (-.14, .46)])
    for s in (-1, 1):
        dx = s * (w / 4 + g * .13)
        pinta([(-.025, -.40), (.025, -.40), (.025, .02), (-.025, .02)], dx)
        for x0, x1 in ((-.22, -.10), (-.05, .05), (.10, .22)):
            pinta([(-.03, 0), (.03, 0), (x1, .34), (x0, .34)], dx)


N.cartel = cartel


@N.en_la_posada
def palmera(m):
    C.palmera(m, (.92, .80), 1.45, 20, .33)


ENTERAS = ("columna", "vasija", "canasto", "tapete", "catre", "mesa_redonda", "cartel", "palmera", "yuyo")
LUGARES = {}


def armar():
    m = Malla(8850)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    muros_bajos(m); van("planta baja")
    planta_alta(m); van("planta alta")
    ventanas(m); van("ventanas")
    azotea(m); van("azotea")
    chimenea(m); van("chimenea")
    N.escalones(m, ARENA); van("escalones")
    arcadas(m)
    N.piso_terraza(m, (1.40, 1.12, .84), ARENA); van("terraza")
    pilares(m); van("vasijas blancas")
    barandas(m); van("barandas")
    N.cartel_del_frente(m)
    N.cartel_de_atras(m); van("carteles")
    N.mesas(m)
    N.mesa_de_afuera(m)
    N.toneles(m)
    N.palenque(m); van("mesas y vasijas")
    sombra(m)
    palmera(m); van("sombra y palmera")
    punta = N.farol(m)
    N.sendero(m, por(ARENA, .9))
    N.al_pie(m); van("suelo")
    Q.ensuciar(m, 0, 0, .10, .55, 9)
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 5, .012)
    B = N.BASE
    LUGARES.update({"Humo": B @ V((*CHIM, 2.72)), "Farol": punta, "LuzDeAdentro": B @ V((.36, -.20, .46))})
    return {"posada": m}


def alrededor(u, los_de_todos):
    """Lo mismo que en las demás, con el andamio sólo al frente: acá entra entero en los dos lados y pesaba casi medio mega más."""
    entero = u.andamio
    u.andamio = lambda caja, alto, parte, lados, **q: entero(caja, alto, parte, "S", **q)
    los_de_todos(u)


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/posada_obra.py", juntas=(*ENTERAS, "toldo"), partes={"azotea": (.530, .690), "sombra": (.700, .760)},
                    es={"planta_alta": "costados", "ventanas": "ventana_ataud"},
                    alrededor=alrededor, SIN_REVES=("sendero", "chimenea", "ventana_ataud", "barandas"), SIN_REVES_LEJOS=("muros_bajos", "costados", "arcadas", "barandas"), TROZO=(.33, .21), MENUDO=2e-3)
    taller.sacar("egipcia_posada", armar, (1024, 1024), 5, salida=etnia.carpeta(D),
                 obras=taller.con_obra({"posada": obra}, sys.modules[__name__], C, K, Q, O, N, ob, N.ob))
    taller.anotar("edificios/edificio3_etnia8.tscn", LUGARES)
