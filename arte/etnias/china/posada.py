"""La posada china, de 3x3: los mismos lugares que la de todas las naciones (arte/edificios/posada.py), hecha como sus casas grandes y su sede.
  la casa            abajo ladrillo gris y puertas de enrejado; arriba columnas rojas, cal y la ventana encendida, con el hastial al frente; un alero de
                     teja la rodea a media altura y el techo grande es de teja, curvo, con los bordes claros y sus dos cuernos
  la terraza         sobre columnas rojas, con la baranda del reino entre rieles claros y las dos bolas blancas
  el cartel de atrás cuelga de un arco de honor: dos columnas y su techito
  lo que invita      faroles de papel del reino, tinajas de vino y las mesas
Lo que no está acá sale del neutro, que se carga como N. Las partes que lo reemplazan llevan su mismo nombre. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import importlib.util
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D_ = etnia.abrir(__file__)
import fabrica as B  # noqa: E402     la china: la carpeta de la etnia va primero en sys.path
import fuerte as F  # noqa: E402
import malla  # noqa: E402
import obra as O  # noqa: E402
import partes as S  # noqa: E402
import taller  # noqa: E402
from fabrica import FAJA, LADRILLO, NEGRA  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, uvr  # noqa: E402
from partes import OSCURA, PIEDRA, ROJA, TEJA, mad, puesto  # noqa: E402

_de = importlib.util.spec_from_file_location("posada_neutra", etnia.RAIZ / "arte/edificios/posada.py")      # con otro nombre: este archivo también se llama posada
N = importlib.util.module_from_spec(_de)
_de.loader.exec_module(N)
en_la_posada, BASE = N.en_la_posada, N.BASE
CU, CV, W, D, PB, W2, D2, ZR, MEDIA = N.CU, N.CV, N.W, N.D, N.PB, N.W2, N.D2, N.ZR, N.MEDIA
TU0, TU1, TV0, TV1, TZ, SUBE, ALZA = N.TU0, N.TU1, N.TV0, N.TV1, N.TZ, N.SUBE, N.ALZA
ALERO = 1.600                                 # el del techo grande
CREMA = (2.0, 1.88, 1.62)                     # los rieles claros que separan el color del reino de las columnas
PINTADA = (.95, .24, .17)                     # madera pintada de rojo, para las partes del neutro


# ---------- la casa ----------
@en_la_posada
def muros_bajos(m):
    """Ladrillo gris a los costados; al frente, columnas rojas con las hojas de enrejado y la puerta al medio."""
    for k, (o, d, L) in enumerate(N.paredes(W, D)):
        if k:
            B.tapia(m, o, d, L, -.02, PB)
    with puesto(m, CU, CV):
        S.cuerpo(m, W - .02, D - .02, .05, PB + .02, ("hph", "-", "-", "-"), r=.028)
        m.bloque((0, -D / 2 - .02, .020), (W + .08, .20, .070), "losa", .012, tono=por(PIEDRA, .85), sin=("z-",))
        m.bloque((0, -D / 2 - .13, .012), (.46, .14, .045), "losa", .012, tono=por(PIEDRA, .78), sin=("z-",))


@en_la_posada
def alero_del_medio(m):
    """El alero que separa los dos pisos: al frente, al oeste y atrás. Al este está la terraza."""
    A, C, a, c, ze, zq = W / 2 + .165, D / 2 + .165, W2 / 2 - .01, D2 / 2 - .01, .800, .985
    q = [(CU + W / 2, CV + C, ze), (CU - A, CV + C, ze), (CU - A, CV - C, ze), (CU + W / 2, CV - C, ze)]
    r = [(CU + a, CV + c, zq), (CU - a, CV + c, zq), (CU - a, CV - c, zq), (CU + a, CV - c, zq)]
    for i in range(3):
        f = S.agua(m, q[i], q[i + 1], r[i], r[i + 1], TEJA, curva=.22, punta=.050, vuela=.018, sem=41.0 + i, cabios=False)
        S.limatesa(m, f, 0, r=.024, cola=.050 if i else .0)
        if i == 2:
            S.limatesa(m, f, 1, r=.024, cola=.0)
        S.filete(m, [f(0, .02), f(1, .02)], .022)


@en_la_posada
def piso_alto(m):
    """Columnas rojas y cal; al este y al oeste, ventanas de enrejado."""
    S.cuerpo(m, W2, D2, .95, ALERO + .05, ("cccc", "vvvv", "ccc", "cvvc"), cx=CU, cy=CV, riel=.42, base=False)


@en_la_posada
def ventana_ataud(m):
    """La ventana grande del frente: enrejado con el papel encendido, en un marco negro."""
    n, p = F.base((CU, CV - D2 / 2, 0), (1, 0, 0))
    w, z, h = .56, 1.315, .285
    S.placa(m, p, -w / 2, w / 2, z, z + h, "reja", (2.0, 1.52, .84), .024, modulo=128)
    for s in (-1, 1):
        m.viga(p(s * w / 2, z, .028), p(s * w / 2, z + h, .028), .036, .038, arriba=n, reg="laca", bisel=0, tono=NEGRA, caps=False)
        m.viga(p(-w / 2 - .05, z + h / 2 + s * h / 2, .030), p(w / 2 + .05, z + h / 2 + s * h / 2, .030), .040, .040, reg="laca", bisel=.14, tono=NEGRA)
    S.placa(m, p, -.11, .11, 1.735, 1.930, "reja", (1.9, 1.45, .84), .016, modulo=128)      # el respiro del hastial
    for s in (-1, 1):
        m.viga(p(s * .11, 1.725, .018), p(s * .11, 1.940, .018), .026, .028, arriba=n, reg="laca", bisel=0, tono=mad(m, OSCURA), caps=False)
        m.viga(p(-.135, 1.832 + s * .10, .020), p(.135, 1.832 + s * .10, .020), .028, .028, reg="laca", bisel=0, tono=mad(m, OSCURA))


@en_la_posada
def techo(m):
    """El techo grande, con el hastial al frente: lo que se reconoce de lejos."""
    with puesto(m, CU, CV, 0, 90):
        S.dos_aguas(m, D2 / 2 + .165, MEDIA + .040, ALERO - .010, ZR, TEJA, (D2 / 2, W2 / 2, ALERO + .03), sem=17.0, curva=.26, sube=.055, punta=.085, h=.185)


# ---------- la terraza ----------
@en_la_posada
def arcadas(m):
    """La galería de abajo, abierta al sur y al este entre columnas rojas, con una faja de enrejado colgada de la viga y la luz de adentro."""
    z0, z1 = 3 * ALZA, TZ - .045
    este, norte = (TU1, SUBE[1], 0), (TU1, TV1, 0)
    B.tapia(m, este, (0, 1, 0), TV1 - SUBE[1], z0, z1)
    B.tapia(m, norte, (-1, 0, 0), TU1 - TU0, -.02, z1)
    for o, d, L, q in (((TU0, TV0, 0), (1, 0, 0), TU1 - TU0, 3), ((TU1, TV0, 0), (0, 1, 0), SUBE[0] - TV0, 1)):
        n, p = F.base(o, d)
        for i in range(q + 1):
            x = min(L - .035, max(.035, L * i / q))
            m.torno(p(x, z0 - .004, -.030), [(.050, 0), (.052, .016), (.036, .034)], 8, "losa", PIEDRA)
            m.tubo(p(x, z0 + .02, -.030), p(x, z1, -.030), .027, .025, 8, reg="laca", tono=mad(m, ROJA, 1.12), caps=(False, False))
        S.placa(m, p, .04, L - .04, z1 - .105, z1 - .030, "reja", (1.35, 1.30, 1.20), -.030, modulo=128)
        m.viga(p(0, z1 - .012, -.030), p(L, z1 - .012, -.030), .050, .052, reg="laca", bisel=.14, tono=NEGRA)
    q = [(TU0, TV0 + .02), (TU1 - .02, TV0 + .02), (TU1 - .02, SUBE[0]), (TU0, SUBE[0])]
    m.cara([V((u, v, z0 + .004)) for u, v in q], [uvr("losa", .1 + u, .02 + (v - TV0) * .3) for u, v in q], ARRIBA, por(N.ADENTRO, .55))
    m.cara([V((u, SUBE[0], z)) for u, z in ((TU0, z0), (TU1 - .02, z0), (TU1 - .02, z1), (TU0, z1))], [uvr("revoque", .3 + e, f) for e, f in ((0, .38), (.7, .38), (.7, .02), (0, .02))], V((0, -1, 0)), N.ADENTRO)
    m.cara([V((TU0 + .002, v, z)) for v, z in ((TV0 + .02, z0), (SUBE[0], z0), (SUBE[0], z1), (TV0 + .02, z1))], [uvr("revoque", 1.3 + e, f) for e, f in ((0, .38), (.4, .38), (.4, .02), (0, .02))], V((1, 0, 0)), por(N.ADENTRO, .85))


# ---------- los carteles y los faroles ----------
@en_la_posada
def cartel_del_frente(m):
    """Apoyado sobre el alero, arriba de la puerta."""
    c = V((CU, CV - D2 / 2 - .105, 1.135))
    N.cartel(m, c, V((1, 0, 0)), V((0, .2955, .9553)), V((0, -.9553, .2955)), .58, .225, CREMA)


@en_la_posada
def cartel_de_atras(m):
    """Colgado de un arco de honor: dos columnas rojas, la viga negra y un techito de teja."""
    v, u0, u1, z = TV1 - .075, .13, .63, 1.66
    for u in (u0, u1):
        m.tubo((u, v, TZ), (u, v, z + .04), .026, .024, 8, reg="laca", tono=mad(m, ROJA, 1.12), caps=(False, False))
    for q, a in ((z, .050), (z - .13, .034)):
        m.viga((u0 - .07, v, q), (u1 + .07, v, q), .038, a, reg="laca", bisel=.14, tono=NEGRA)
    with puesto(m, (u0 + u1) / 2, v):
        S.dos_aguas(m, (u1 - u0) / 2 + .125, .125, z + .030, z + .150, TEJA, sem=51.0, curva=.20, sube=.030, punta=.030, h=.080)
    c = V(((u0 + u1) / 2, v - .012, 1.365))
    N.cartel(m, c, V((1, 0, 0)), ARRIBA, V((0, -1, 0)), .30, .17, CREMA)
    for s in (-1, 1):
        m.tubo(c + V((s * .13, 0, .11)), V((c.x + s * .13, v, z - .13)), .009, n=6, reg="hierro", tono=1.2, caps=(False, False))


@pieza
def farolito(m, p, r=.052):
    """Un farol de papel, redondo, con sus tapas negras y la borla."""
    p = V(p)
    m.tubo(p, p - ARRIBA * .05, .004, n=4, reg="cuerda", tono=.8, caps=(False, False))
    c = p - ARRIBA * (.05 + r * 1.9)
    m.torno(c, [(r * .45, 0), (r * .85, r * .35), (r, r * .95), (r * .85, r * 1.55), (r * .45, r * 1.9)], 9, "manto", 1.25)
    for z in (-.008, r * 1.9 - .006):
        m.torno(c + ARRIBA * z, [(r * .30, 0), (r * .52, .004), (r * .52, .014), (r * .20, .016)], 7, "laca", NEGRA)
    m.torno(c - ARRIBA * .060, [(.001, 0), (.011, .006), (.008, .050)], 5, "manto", 1.1)


@en_la_posada
def faroles(m):
    """Cuatro del reino: dos en la fachada, colgados del alero del medio, y dos en las puntas del techo grande."""
    for s in (-1, 1):
        farolito(m, (CU + s * .36, CV - D / 2 - .130, .800), .058)
        farolito(m, (CU + s * (MEDIA - .03), CV - D2 / 2 - .125, ALERO - .010), .062)


@en_la_posada
def toneles(m):
    """El vino, en tinajas vidriadas con su tapa, a los dos lados de la puerta."""
    for u, v, r, h, t in ((-1.02, -.78, .088, .210, (.40, .19, .09)), (-.85, -.82, .074, .175, (.40, .64, .52)), (-.21, -.80, .082, .195, (.40, .19, .09)), (-.07, -.88, .066, .150, (.15, .26, .56))):
        S.tinaja(m, (u, v, 0), r, h, t, True)


ENTERAS = (*getattr(N, "ENTERAS", ()), "tinaja", "bola", "cola_de_buho", "farolito")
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
    boca = N.chimenea(m, piedra=(.92, .88, .82)); van("chimenea")
    N.escalones(m, piedra=por(PIEDRA, .95), reg="losa"); van("escalones")
    arcadas(m)
    N.piso_terraza(m, borde=por(PIEDRA, 1.05)); van("terraza")
    N.pilares(m, piedra=por(PIEDRA, 1.05)); van("bolas")
    N.barandas(m, riel=CREMA, oscuro=PINTADA); van("barandas")
    cartel_del_frente(m)
    cartel_de_atras(m); van("carteles")
    faroles(m); van("faroles")
    N.mesas(m)
    N.mesa_de_afuera(m)
    toneles(m)
    N.palenque(m); van("mesas y tinajas")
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
    obra = Variante(etnia.RAIZ / "arte/edificios/posada_obra.py", juntas=ENTERAS, LOSA=.42, TROZO=(.28, .18, (.80, .60)), partes={"faroles": (.800, .825)}, es={"alero_del_medio": "cornisa", "piso_alto": "frente_alto"}, APOYA=True, REVES=(.80, .73, .64), MENUDO=(4e-3, (.50, .36)))

    def turnos(ed):
        """El piso de arriba va metido para adentro y no toca al de abajo: sin esto esperaba al techo, que se apoya en la chimenea, y se levantaba colgado de él."""
        base = [p for p in ed.piezas if p.parte and p.parte[0] == "muros_bajos" and p.hi.z > .80]
        for p in ed.piezas:
            if p.parte and (p.parte[0] == "cornisa" or p.parte[0] == "frente_alto" and p.lo.z < 1.02):
                q = min(base, key=lambda q: (q.c - p.c).length)
                ed.toca[p.id][q.id] = ed.toca[q.id][p.id] = .0119
        ed.ordenar(obra.PLAN)
    obra.turnos = turnos
    taller.sacar("china_posada", armar, (1024, 1024), 5, salida=etnia.carpeta(D_),
                 obras=taller.con_obra({"posada": obra}, sys.modules[__name__], N, B, F, S, O, N.ob))
    for n, p in LUGARES.items():
        print("  lugar", n, *(round(e, 3) for e in taller.godot(p)))
    taller.anotar("edificios/edificio3_etnia6.tscn", LUGARES)
