"""La posada japonesa, de 3x3: los mismos lugares que la de todas las naciones (arte/edificios/posada.py), hecha como sus casas grandes.
  la casa            abajo piedra, tablas ahumadas y la cortina del reino en la puerta; arriba yeso blanco entre postes y los papeles encendidos, con el
                     hastial al frente; un alero de teja gris la rodea a media altura y el techo es de paja gruesa, con los palos cruzados
  la terraza         sobre postes escuadrados, con la baranda del reino entre rieles claros y dos faroles blancos grandes donde iban las bolas
  el cartel de atrás cuelga de un portal de madera de dos travesaños
  lo que invita      barriles de sake, las mesas y la bandera larga
Lo que no está acá sale del neutro, que se carga como N. Las partes que lo reemplazan llevan su mismo nombre. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import importlib.util
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D_ = etnia.abrir(__file__)
import fabrica as B  # noqa: E402     la japonesa: la carpeta de la etnia va primero en sys.path
import casas as C  # noqa: E402
import fuerte as F  # noqa: E402
import malla  # noqa: E402
import obra as O  # noqa: E402
import partes as J  # noqa: E402
import taller  # noqa: E402
import viviendas as Y  # noqa: E402
from fabrica import AHUMADA, BLANCO, GRIS, PAJA  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, terna, uvr  # noqa: E402
from partes import PIEDRA, mad, puesto  # noqa: E402

_de = importlib.util.spec_from_file_location("posada_neutra", etnia.RAIZ / "arte/edificios/posada.py")      # con otro nombre: este archivo también se llama posada
N = importlib.util.module_from_spec(_de)
_de.loader.exec_module(N)
en_la_posada, BASE = N.en_la_posada, N.BASE
CU, CV, W, D, PB, W2, D2, ZR, MEDIA = N.CU, N.CV, N.W, N.D, N.PB, N.W2, N.D2, N.ZR, N.MEDIA
TU0, TU1, TV0, TV1, TZ, SUBE, ALZA = N.TU0, N.TU1, N.TV0, N.TV1, N.TZ, N.SUBE, N.ALZA
ALERO = 1.590
CREMA = (1.75, 1.45, 1.05)                    # la madera clara de los rieles y los marcos
LUZ = (2.0, 1.50, .82)                        # el papel encendido


# ---------- la casa ----------
@en_la_posada
def muros_bajos(m):
    """Piedra calzada abajo; encima, yeso entre postes a los costados y, al frente, tablas ahumadas, barrotes y la puerta corrida."""
    for k, (o, d, L) in enumerate(N.paredes(W, D)):
        if k:
            B.tapia(m, o, d, L, PB, 4, .26)
    with puesto(m, CU, CV):
        J.cuerpo(m, W - .02, D - .02, .05, PB + .02, ("hph", "", "", ""), cal=BLANCO, tono=AHUMADA, tabla=por(AHUMADA, 1.6), poste=.050)
        J.cortina(m, V((0, -D / 2 - .035, .640)), (1, 0, 0), .34, .200, 3, 1.15)
        m.bloque((0, -D / 2 - .02, .018), (W + .06, .18, .064), "roca", .014, tono=(1.0, .96, .90), sin=("z-",))
        m.bloque((0, -D / 2 - .13, .012), (.44, .15, .050), "roca", .016, tono=(.92, .89, .84), sin=("z-",))


@en_la_posada
def alero_del_medio(m):
    """El alero de teja gris que separa los dos pisos: al frente, al oeste y atrás. Al este está la terraza."""
    A, C_, a, c, ze, zq = W / 2 + .180, D / 2 + .180, W2 / 2 - .01, D2 / 2 - .01, .815, .985
    q = [(CU + W / 2, CV + C_, ze), (CU - A, CV + C_, ze), (CU - A, CV - C_, ze), (CU + W / 2, CV - C_, ze)]
    r = [(CU + a, CV + c, zq), (CU - a, CV + c, zq), (CU - a, CV - c, zq), (CU + a, CV - c, zq)]
    for i in range(3):
        f = J.agua(m, q[i], q[i + 1], r[i], r[i + 1], GRIS, curva=.14, punta=.024, sem=41.0 + i, cabios=False)
        J.limatesa(m, f, 0, GRIS, .028)
        if i == 2:
            J.limatesa(m, f, 1, GRIS, .028)
        J.lomo(m, [f(0, .03), f(1, .03)], .026, GRIS, .006)


@en_la_posada
def piso_alto(m):
    """Yeso blanco entre postes oscuros; al este, corredizas de papel encendido."""
    J.cuerpo(m, W2, D2, .95, ALERO + .06, ("cccc", "vvvv", "ccc", "cvvc"), cx=CU, cy=CV, cal=BLANCO, tono=AHUMADA, tabla=por(AHUMADA, 1.6), riel=.40, poste=.044)
    v = CV - D2 / 2                             # el hastial del frente y el de atrás: yeso, con la cruz de postes a la vista
    for y, s in ((v, -1), (CV + D2 / 2, 1)):
        q = [(-W2 / 2, ALERO + .05), (W2 / 2, ALERO + .05), (0, ZR - .11)]
        m.cara([V((CU + x, y, z)) for x, z in q], [uvr("revoque", 1 + x, .45 - (z - ALERO) * .6) for x, z in q], (0, s, 0), BLANCO)
        m.viga((CU, y + s * .008, ALERO + .05), (CU, y + s * .008, ZR - .14), .046, .036, arriba=(0, s, 0), reg="cepillada", bisel=0, tono=mad(m, AHUMADA), caps=False)
        m.viga((CU - .22, y + s * .008, 1.875), (CU + .22, y + s * .008, 1.875), .036, .046, reg="cepillada", bisel=0, tono=mad(m, AHUMADA))
        m.viga((CU - W2 / 2 - .04, y + s * .012, ALERO + .055), (CU + W2 / 2 + .04, y + s * .012, ALERO + .055), .044, .056, reg="cepillada", bisel=.14, tono=AHUMADA)


@en_la_posada
def ventana_ataud(m):
    """La ventana grande del frente: cuatro corredizas de papel encendido entre postes, con su antepecho."""
    n, p = F.base((CU, CV - D2 / 2, 0), (1, 0, 0))
    w, z, h, q = .60, 1.310, .280, 2 if malla.BAJO else 4
    m.cara([p(a, b, .024) for a, b in ((-w / 2, z), (w / 2, z), (w / 2, z + h), (-w / 2, z + h))], [uvr("lona", .3 + a, .05 + b) for a, b in ((0, h), (w, h), (w, 0), (0, 0))], n, LUZ)
    for i in range(q + 1):
        m.viga(p(-w / 2 + w * i / q, z, .030), p(-w / 2 + w * i / q, z + h, .030), .028, .024, arriba=n, reg="cepillada", bisel=0, tono=AHUMADA, caps=False)
    for t in (.34, .68):
        m.viga(p(-w / 2, z + h * t, .028), p(w / 2, z + h * t, .028), .010, .012, reg="cepillada", bisel=0, tono=AHUMADA, caps=False)
    for s in (-1, 1):
        m.viga(p(-w / 2 - .05, z + h / 2 + s * h / 2, .034), p(w / 2 + .05, z + h / 2 + s * h / 2, .034), .040, .036, reg="cepillada", bisel=.14, tono=por(AHUMADA, 1.1))


@en_la_posada
def techo(m):
    """Paja gruesa, muy empinada, con la cumbrera de adelante hacia atrás: el hastial da al frente, como en el dibujo."""
    with puesto(m, CU, CV):
        t = C.techo_paja(m, W2, D2, ALERO - .010, 1.16, alero=.165, hastial=.150, hund=.022, tono=PAJA, sem=9.3, esp=.105, nuevo=.18)
    with puesto(m, CU, CV, 0, 90):
        Y.palos_cruzados(m, t.sobre(0, 0) + .010, D2 + .22, 5, .17, (.80, .68, .56))


@en_la_posada
def chimenea(m):
    """El respiro del hogar: un cajón de yeso entre postes con la faja del reino, y su techito. Devuelve la boca."""
    u, v, a, z0, z1 = CU + .235, CV + .27, .120, 1.70, 2.42
    with puesto(m, u, v):
        J.cuerpo(m, 2 * a, 2 * a, z0, z1, ("cc",) * 4, cal=BLANCO, tono=AHUMADA, poste=.030, solera=.032, riel=.99)
        for o, d, L in O.lados(2 * a + .030, 2 * a + .030):
            n = d.cross(ARRIBA)
            for i in range(2):
                p = o + ARRIBA * (2.150 + .110 * (i + .5))
                m.viga(p - d * .012, p + d * (L + .012), .107, .024, n, .12, reg="tabla", tono=m.r.uniform(1.0, 1.2), x=1.0, oculta=-n)
            for q in (2.136, 2.382):
                m.viga(o + ARRIBA * q - d * .024 + n * .008, o + d * (L + .024) + ARRIBA * q + n * .008, .036, .026, reg="cepillada", bisel=0, tono=AHUMADA)
        m.bloque((0, 0, z1 + .055), (2 * a - .06, 2 * a - .06, .13), "hueco", 0, tono=(.8, .8, .8), sin=("z-", "z+"))
        for x in (-1, 1):
            for y in (-1, 1):
                m.viga((x * (a - .018), y * (a - .018), z1 - .01), (x * (a - .018), y * (a - .018), z1 + .125), .030, .030, arriba=(1, 0, 0), reg="cepillada", bisel=0, tono=AHUMADA, caps=False)
        J.cuatro_aguas(m, a + .125, a + .095, z1 + .105, z1 + .245, GRIS, sem=61.0, punta=.028, curva=.20, placa=.075)
    m.mancha((u, v - a, z1 + .02), "hollin", .15, 0, .7)
    return m.M @ V((u, v, z1 + .20))


# ---------- la terraza ----------
@en_la_posada
def arcadas(m):
    """La galería de abajo, abierta al sur y al este entre postes escuadrados, con una faja de barrotes debajo de la viga y la luz de adentro."""
    z0, z1 = 3 * ALZA, TZ - .045
    B.tapia(m, (TU1, SUBE[1], 0), (0, 1, 0), TV1 - SUBE[1], z1, 1, z0, piedra=False)
    B.tapia(m, (TU1, TV1, 0), (-1, 0, 0), TU1 - TU0, z1, 3, .26)
    for o, d, L, q in (((TU0, TV0, 0), (1, 0, 0), TU1 - TU0, 3), ((TU1, TV0, 0), (0, 1, 0), SUBE[0] - TV0, 1)):
        n, p = F.base(o, d)
        for i in range(q + 1):
            x = min(L - .035, max(.035, L * i / q))
            m.viga(p(x, z0 - .004, -.030), p(x, z1, -.030), .054, .054, arriba=n, reg="cepillada", tono=mad(m, AHUMADA, 1.1), bisel=.16, caps=False)
        J.placa(m, p, .04, L - .04, z1 - .110, z1 - .030, "celosia", (1.0, .95, .90), -.030)
        m.viga(p(0, z1 - .012, -.030), p(L, z1 - .012, -.030), .056, .056, reg="cepillada", bisel=.14, tono=AHUMADA)
    q = [(TU0, TV0 + .02), (TU1 - .02, TV0 + .02), (TU1 - .02, SUBE[0]), (TU0, SUBE[0])]
    m.cara([V((u, v, z0 + .004)) for u, v in q], [uvr("tabla", .1 + u, .02 + (v - TV0) * .8) for u, v in q], ARRIBA, por(N.ADENTRO, .55))
    m.cara([V((u, SUBE[0], z)) for u, z in ((TU0, z0), (TU1 - .02, z0), (TU1 - .02, z1), (TU0, z1))], [uvr("revoque", .3 + e, f) for e, f in ((0, .38), (.7, .38), (.7, .02), (0, .02))], V((0, -1, 0)), N.ADENTRO)
    m.cara([V((TU0 + .002, v, z)) for v, z in ((TV0 + .02, z0), (SUBE[0], z0), (SUBE[0], z1), (TV0 + .02, z1))], [uvr("revoque", 1.3 + e, f) for e, f in ((0, .38), (.4, .38), (.4, .02), (0, .02))], V((1, 0, 0)), por(N.ADENTRO, .85))


@en_la_posada
def pilares(m):
    """Donde iban las bolas: dos postes oscuros con un farol redondo de papel blanco cada uno, lo más claro de la posada."""
    for v in (TV0 + N.PIL / 2 - .02, TV1 - N.PIL / 2 + .02):
        u = TU1 - N.PIL / 2 + .02
        m.viga((u, v, TZ - .01), (u, v, TZ + .335), .100, .100, arriba=(1, 0, 0), reg="cepillada", tono=mad(m, AHUMADA, 1.15), bisel=.14)
        m.bloque((u, v, TZ + .345), (.165, .165, .030), "cepillada", .008, tono=por(AHUMADA, 1.3))
        r, z, k = .118, TZ + .365, 5 if malla.BAJO else 9
        m.torno((u, v, z), [(r * (.52 + .48 * math.sin(math.pi * i / k) ** .7), .020 + .215 * i / k) for i in range(k + 1)], 12 if malla.BAJO else 16, "revoque", (1.66, 1.72, 1.80))
        for e in (0, .228):
            m.torno((u, v, z + e), [(r * .30, 0), (r * .62, .002), (r * .62, .026), (r * .001, .028)], 10, "cepillada", AHUMADA)


# ---------- los carteles ----------
@en_la_posada
def cartel_del_frente(m):
    """Apoyado sobre el alero, arriba de la puerta."""
    c = V((CU, CV - D2 / 2 - .105, 1.135))
    N.cartel(m, c, V((1, 0, 0)), V((0, .2955, .9553)), V((0, -.9553, .2955)), .58, .225, CREMA)


@en_la_posada
def cartel_de_atras(m):
    """Colgado de un portal de dos postes apenas inclinados y dos travesaños: el de arriba, largo y con las puntas levantadas."""
    v, u0, u1, z = TV1 - .075, .13, .63, 1.70
    for u, s in ((u0, 1), (u1, -1)):
        m.tubo((u - s * .025, v, TZ), (u + s * .010, v, z), .030, .026, 8, reg="cepillada", tono=mad(m, AHUMADA, 1.2), caps=(False, False))
    m.viga((u0 - .03, v, z - .125), (u1 + .03, v, z - .125), .036, .040, reg="cepillada", bisel=.14, tono=AHUMADA)
    pts = [(u0 - .15, z + .055), (u0 + .02, z + .018), (u1 - .02, z + .018), (u1 + .15, z + .055)]
    for (a, b), (c, e) in zip(pts, pts[1:]):
        m.viga((a, v, b), (c, v, e), .062, .052, reg="cepillada", bisel=.14, tono=por(AHUMADA, 1.1))
        m.viga((a, v, b + .036), (c, v, e + .036), .084, .022, reg="cepillada", bisel=0, tono=por(AHUMADA, .8))
    c = V(((u0 + u1) / 2, v - .012, 1.370))
    N.cartel(m, c, V((1, 0, 0)), ARRIBA, V((0, -1, 0)), .30, .17, CREMA)
    for s in (-1, 1):
        m.tubo(c + V((s * .13, 0, .11)), V((c.x + s * .13, v, z - .125)), .009, n=6, reg="hierro", tono=1.2, caps=(False, False))


# ---------- lo que invita a entrar ----------
@pieza
def barril_de_sake(m, c, r=.085, h=.155):
    """Un barril forrado de estera y atado con soga, con la marca del reino al frente."""
    c = V(c)
    m.torno(c, [(r * .90, 0), (r * 1.02, h * .22), (r * 1.02, h * .78), (r * .92, h)], 12, "estera", 1.5)
    m.torno(c + ARRIBA * (h - .003), [(r * .92, 0), (r * .70, .005), (.001, .007)], 10, "estera", 1.25)
    for z in (.20, .80):
        m.torno(c + ARRIBA * h * z, [(r * 1.0, -.010), (r * 1.10, 0), (r * 1.0, .010)], 10, "cuerda", .95)
    n = 1 if malla.BAJO else 4
    for reg, w, a, e, t in (("lona", .80, .54, 1.045, 1.1), ("manto", .62, .40, 1.065, 1.15)):
        m.grilla(lambda i, j: (c + V((math.sin(w * (2 * i / n - 1)) * r * e, -math.cos(w * (2 * i / n - 1)) * r * e, h * (.5 + a * (.5 - j)))), uvr(reg, .3 + .12 * i / n, .2 + .1 * j), terna(t)), n, 1, hacia=(0, -1, 0))


@en_la_posada
def toneles(m):
    """El sake, apilado a los dos lados de la puerta."""
    for u, v, z in ((-1.05, -.76, 0), (-.87, -.78, 0), (-.96, -.77, .155), (-.22, -.78, 0), (-.05, -.84, 0)):
        barril_de_sake(m, (u, v, z))


ENTERAS = (*getattr(N, "ENTERAS", ()), "oni", "barril_de_sake")
LUGARES = {}


def aclarar_forro(m, desde):
    """Lo de abajo de los techos se hizo casi negro, que en pie no se ve; caído y dado vuelta, sí, y parecía un agujero."""
    for i in range(desde, len(m.P)):
        if m.N[i].z < -.3 and .36 < max(m.C[i][:3]) < .50:
            m.C[i] = tuple(q * 2.6 for q in m.C[i])


def armar():
    m = Malla(1250)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    muros_bajos(m); van("planta baja")
    n = len(m.P)
    alero_del_medio(m); van("alero del medio")
    aclarar_forro(m, n)
    piso_alto(m)
    ventana_ataud(m); van("planta alta")
    n = len(m.P)
    techo(m); van("techo")
    aclarar_forro(m, n)
    boca = chimenea(m); van("chimenea")
    N.escalones(m, piedra=por(PIEDRA, .95), reg="roca"); van("escalones")
    arcadas(m)
    N.piso_terraza(m, borde=por(PIEDRA, 1.05)); van("terraza")
    pilares(m); van("faroles blancos")
    N.barandas(m, riel=CREMA, oscuro=por(AHUMADA, 1.3)); van("barandas")
    cartel_del_frente(m)
    cartel_de_atras(m); van("carteles")
    N.mesas(m)
    N.mesa_de_afuera(m)
    toneles(m)
    N.palenque(m); van("mesas y barriles")
    punta = N.farol(m)
    N.sendero(m)
    N.al_pie(m); van("suelo")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 5, .012)
    LUGARES.update({"Humo": boca, "Farol": punta, "LuzDeAdentro": BASE @ V((.36, -.20, .46))})
    B.revisar_huella({"posada": m})
    return {"posada": m}


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/posada_obra.py", juntas=ENTERAS, es={"alero_del_medio": "cornisa", "piso_alto": "frente_alto"}, APOYA=True, REVES=(.80, .73, .64), MENUDO=(4e-3, (.50, .36)))

    def turnos(ed):
        """El piso de arriba va metido para adentro y no toca al de abajo: sin esto esperaba al techo, que se apoya en la chimenea, y se levantaba colgado de él."""
        base = [p for p in ed.piezas if p.parte and p.parte[0] == "muros_bajos" and p.hi.z > .80]
        for p in ed.piezas:
            if p.parte and (p.parte[0] == "cornisa" or p.parte[0] == "frente_alto" and p.lo.z < 1.02):
                q = min(base, key=lambda q: (q.c - p.c).length)
                ed.toca[p.id][q.id] = ed.toca[q.id][p.id] = .0119
        ed.ordenar(obra.PLAN)
    obra.turnos = turnos
    taller.sacar("japonesa_posada", armar, (1024, 1024), 5, salida=etnia.carpeta(D_),
                 obras=taller.con_obra({"posada": obra}, sys.modules[__name__], N, B, C, F, J, Y, O, N.ob))
    for n, p in LUGARES.items():
        print("  lugar", n, *(round(e, 3) for e in taller.godot(p)))
    taller.anotar("edificios/edificio3_etnia7.tscn", LUGARES)
