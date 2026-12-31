"""La mina china, de 3x3: el mismo cerro, los mismos rieles y los mismos lugares que la de todas las naciones (arte/edificios/mina.py), con lo construido a la
manera de su fuerte y de sus casas:
  el cartel          un pórtico de calle (pailou): columnas rojas en tambores de piedra y, arriba, un techo de teja de puntas levantadas sobre ménsulas
  la boca            pilares de ladrillo gris, dos columnas rojas, dintel con ménsulas y un techo chico de faldón y hastial, con sus cuernos claros
  la entrada chica   muros de ladrillo gris y un agua de teja
  lo que se usa      canastos con su vara de hombro. La roca, más ocre: tierra amarilla
Lo que no está acá sale del neutro, que se carga como N. Las partes que lo reemplazan llevan su mismo nombre. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import importlib.util
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
import casas as C  # noqa: E402
import malla  # noqa: E402
import obra as O  # noqa: E402
import partes as S  # noqa: E402     la carpeta de la etnia va primero en sys.path: es el chino
import taller  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, uvr  # noqa: E402
from partes import CRUDA, OSCURA, PIEDRA, ROJA, mad, puesto  # noqa: E402

_de = importlib.util.spec_from_file_location("mina_neutra", etnia.RAIZ / "arte/edificios/mina.py")      # con otro nombre: este archivo también se llama mina
N = importlib.util.module_from_spec(_de)
_de.loader.exec_module(N)

LADRILLO = (.97, .92, .85)                    # el del fuerte
NEGRA = (.34, .40, .46)                       # laca negra: los dinteles, para que un paño rojo se recorte contra ellos
ALTO = 2.26                                   # las columnas del cartel, parejas
N.ALTO_CARTEL = ALTO, ALTO                    # de ahí cuelga pano_cartel()
_OCRE = {N.CLARA: (1.10, .96, .82), N.MEDIA: (.82, .70, .58), N.OCRE: (.98, .78, .56)}
N.CAPAS = [(s, _OCRE.get(t, t), d) for s, t, d in N.CAPAS]


def en_boca(m):
    """Lo de adentro, con el medio de la boca en el origen: x a lo ancho, -y para afuera."""
    c, e, _, _ = N._boca()
    return puesto(m, c.x, c.y, 0, math.degrees(math.atan2(e.y, e.x)))


def en_cartel(m):
    a, b = N.CARTEL
    c, e = (a + b) / 2, b - a
    return puesto(m, c.x, c.y, 0, math.degrees(math.atan2(e.y, e.x)))


def tenir(m, desde, tono):
    """Cambia el tono de lo que se armó desde ese vértice."""
    for i in range(desde, len(m.P)):
        m.C[i] = por(m.C[i], tono)


@pieza
def ladrillos(m, w, d, z0, z1, cx, cy, caras=(0, 1, 2, 3)):
    """Un pilar o una tapia de ladrillo gris, sin tapa. La franja tiene ,43 de alto: va en tandas."""
    for k, (o, dr, L) in enumerate(C.lados(w, d, cx, cy)):
        if k not in caras:
            continue
        u, n = m.r.uniform(0, 4), max(1, math.ceil((z1 - z0) / .40))
        for i in range(n):
            a, b = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
            m.cara([o + dr * x + ARRIBA * z for x, z in ((0, a), (L, a), (L, b), (0, b))], [uvr("ladrillo_gris", u + .37 * i + x, .008 + b - z) for x, z in ((0, a), (L, a), (L, b), (0, b))], dr.cross(ARRIBA), LADRILLO)


@pieza
def columna(m, x, y, h, r, base=.10):
    """Columna laqueada sobre un tambor de piedra."""
    m.bloque((x, y, base * .22), (r * 3.4, r * 3.4, base * .44), "piedra", .010, tono=por(PIEDRA, .92), sin=("z-",))
    m.torno((x, y, base * .44), [(r * 1.35, 0), (r * 1.62, base * .26), (r * 1.25, base * .56)], 10, "piedra", PIEDRA)
    m.tubo((x, y, base * .9), (x, y, h), r, r * .90, 10, reg="laca", tono=mad(m, ROJA, 1.10), caps=(False, True))


@pieza
def mensulas(m, x, y, z, e=1.0):
    """Un juego de ménsulas (dougong): un dado y dos brazos en cruz, cada vez más anchos."""
    m.bloque((x, y, z + .012 * e), (.050 * e, .050 * e, .024 * e), "laca", 0, tono=mad(m, OSCURA), sin=("z-",))
    m.bloque((x, y, z + .035 * e), (.125 * e, .036 * e, .024 * e), "laca", 0, tono=mad(m, ROJA, 1.2))
    m.bloque((x, y - .012 * e, z + .035 * e), (.036 * e, .150 * e, .023 * e), "revoque", 0, tono=(1.35, 1.18, .86))


# ---------- la boca ----------
@pieza
def boca(m):
    """El entibado de adentro, de troncos; al frente, las dos columnas, el dintel doble y las ménsulas que cargan el techo."""
    _, _, n, w = N._boca()
    p = N._en_boca
    for prof, ancho, alto, g in ((.44, w / 2 + .01, .95, .080), (.70, w / 2 - .02, .90, .075), (.93, w / 2 - .03, .86, .070)):
        for s in (-1, 1):
            m.viga(p(s * ancho, -.04, prof), p(s * ancho, alto, prof), g, g * .95, arriba=n, tono=m.r.uniform(.80, 1.05), bisel=.2)
        m.viga(p(-ancho - .06, alto + g * .55, prof), p(ancho + .06, alto + g * .55, prof), g * 1.05, g * 1.1, tono=m.r.uniform(.85, 1.05), bisel=.2)
    m.cara([p(-w / 2 - .02, -.02, .985), p(w / 2 + .02, -.02, .985), p(w / 2 + .02, 1.02, .985), p(-w / 2 - .02, 1.02, .985)], [uvr("hueco", .1, .05)] * 4, n, (.6, .6, .6))
    with en_boca(m):
        for sg in (-1, 1):
            columna(m, sg * .400, -.085, .915, .036, .09)
            m.viga((sg * .375, -.085, .79), (sg * .25, -.085, .895), .026, .034, bisel=0, reg="laca", tono=mad(m, OSCURA), arriba=(0, 1, 0))      # la escuadra calada, simple
        m.viga((-.485, -.085, .940), (.485, -.085, .940), .062, .064, bisel=.14, reg="laca", tono=1.12)
        m.viga((-.44, .43, .985), (.44, .43, .985), .050, .060, bisel=0, reg="laca", tono=.8)
        for i in range(4):
            mensulas(m, -.40 + .80 * i / 3, -.085, .972)
        for sg in (-1, 1):                         # y las dos soleras de los costados, entre el ladrillo y el techo
            m.viga((sg * .400, -.09, 1.000), (sg * .400, .46, 1.000), .050, .070, bisel=0, reg="laca", tono=mad(m, OSCURA))
        m.viga((-.455, -.085, 1.032), (.455, -.085, 1.032), .045, .026, bisel=0, reg="laca", tono=1.0)


@pieza
def costados_boca(m):
    """Los dos pilares de ladrillo gris, con su pie y su borde de lajas. El techo tapa lo de arriba."""
    with en_boca(m):
        for sg in (-1, 1):
            ladrillos(m, .125, .52, .06, .965, sg * .400, .215)
            for z, a in ((.035, .150), (.950, .145)):
                m.bloque((sg * (.400 + (a - .125) / 2 - .004), .205, z), (a, .555, .070 if z < .1 else .034), "losa", .008, tono=por(PIEDRA, m.r.uniform(.94, 1.06)), sin=("z-",) if z < .1 else ())


@pieza
def techo_boca(m):
    """El techo de sus casas buenas, en chico: un faldón de puntas levantadas y arriba el hastial con la cumbrera y sus dos cuernos."""
    with en_boca(m), puesto(m, 0, .150):
        S.faldon_y_hastial(m, .47, .325, 1.045, .30, .150, 1.180, 1.380, sale=.035, punta=.075, vuela=.022, sube=.028, sem=6.1, h=.115, cola=.050)


@pieza
def chapa_reino(m):
    """La tabla del reino, colgada del dintel e inclinada para que se la lea desde abajo, en un marco claro."""
    with en_boca(m):
        a, b = V((-.255, -.150, .925)), V((.255, -.150, .925))
        n = V((0, -1, .30)).normalized()
        sube = V((0, .30, 1)).normalized()
        m.tabla(a, b, .125, .018, n, 1.25, x=1.0, dorso=True)
        for s in (-1, 1):
            m.viga(a + sube * s * .066 - V((.012, 0, 0)), b + sube * s * .066 + V((.012, 0, 0)), .030, .020, arriba=sube, bisel=0, tono=CRUDA, reg="viga")
            q = (a if s < 0 else b) + V((s * .004, 0, 0))
            m.viga(q - sube * .066, q + sube * .066, .020, .030, arriba=n, bisel=0, tono=CRUDA, reg="viga")


# ---------- el cartel ----------
@pieza
def cartel(m):
    """El pórtico: dos columnas, dos dinteles atados con herrajes, las escuadras y el techo a dos aguas con las puntas para arriba."""
    a, b = N.CARTEL
    x = (b - a).length / 2
    with en_cartel(m):
        for sg in (-1, 1):
            columna(m, sg * x, 0, ALTO - .02, .052, .15)
            m.viga((sg * (x - .03), -.066, ALTO - .92), (sg * (x - .17), -.066, ALTO - .79), .026, .045, bisel=0, reg="laca", tono=mad(m, OSCURA), arriba=(0, 1, 0))
        for z, al in ((ALTO - .12, .070), (ALTO - .76, .082)):
            m.viga((-x - .10, -.077, z), (x + .10, -.077, z), .062, al, bisel=.14, reg="laca", tono=mad(m, NEGRA))
            for sg in (-1, 1):                     # el testero claro de cada dintel
                m.bloque((sg * (x + .108), -.077, z), (.020, .070, al + .010), "revoque", 0, tono=(1.45, 1.26, .92))
        for i in range(5):
            mensulas(m, -x + 2 * x * i / 4, -.045, ALTO - .085, 1.12)
        m.viga((-x - .06, -.045, ALTO - .012), (x + .06, -.045, ALTO - .012), .060, .030, bisel=0, reg="laca", tono=1.0)
        with puesto(m, 0, -.030):
            S.dos_aguas(m, .790, .205, ALTO + .005, ALTO + .185, sem=6.4, curva=.30, sube=.060, punta=.095, h=.155)


# ---------- la entrada chica ----------
@pieza
def entrada_chica(m):
    """Dos tapias de ladrillo, el dintel rojo y un agua de teja que baja hacia el frente."""
    x0, x1, zf, za = -1.45, -1.06, .22, -.16
    for x in (x0, x1):
        ladrillos(m, .085, zf - za + .08, -.02, .505, x, -(zf + za) / 2)
        m.viga(N.S(x, zf + .010, .0), N.S(x, zf + .010, .50), .050, .040, arriba=V((0, 1, 0)), bisel=.14, reg="laca", tono=mad(m, ROJA, 1.05))
        m.cara([N.S(x + q, zz, h) for q, zz, h in ((-.0425, zf + .04, .505), (.0425, zf + .04, .505), (.0425, za - .04, .505), (-.0425, za - .04, .505))], [uvr("ladrillo_gris", .1 + a, .02 + b) for a, b in ((0, 0), (.4, 0), (.4, .08), (0, .08))], ARRIBA, LADRILLO)
    m.viga(N.S(x0 - .05, zf + .010, .535), N.S(x1 + .05, zf + .010, .535), .054, .062, bisel=.14, reg="laca", tono=1.1)
    m.viga(N.S(x0 - .05, za, .690), N.S(x1 + .05, za, .690), .050, .054, tono=.75, bisel=0)
    for x in (x0, x1):
        m.viga(N.S(x, za, .50), N.S(x, za, .67), .050, .050, arriba=V((0, 1, 0)), tono=.7, bisel=0)
    f = S.agua(m, N.S(x0 - .045, .375, .520), N.S(x1 + .075, .375, .520), N.S(x0 - .045, -.26, .800), N.S(x1 + .075, -.26, .800), sem=6.7, curva=.20, punta=.050, sube=.012)
    for k in (.035, .965):
        S.limatesa(m, f, k, r=.024, cola=.045)
    S.filete(m, [f(.0, .02), f(.5, .02), f(1.0, .02)], .028)
    m.cara([N.S(x0, za - .03, -.02), N.S(x1, za - .03, -.02), N.S(x1, za - .03, .68), N.S(x0, za - .03, .68)], [uvr("hueco", .1, .05)] * 4, N.S(0, 1), (.7, .7, .7))


# ---------- lo que se usa ----------
@pieza
def canastos(m):
    """Dos canastos de mimbre con mineral y la vara de hombro para llevarlos, apoyada encima."""
    for x, z, r, h in ((1.17, .80, .090, .105), (1.31, 1.00, .084, .098)):
        c = N.S(x, z)
        S.canasto(m, c, r, h, 1.25)
        for i in range(5):
            a, q = 2.4 * i + .4, (r * .46 if i < 4 else 0)
            N.cascote(m, c + V((math.cos(a) * q, math.sin(a) * q, h * (.52 if q else .80))), r * .43, (1.8, 1.77, 1.72), "mena", .9, 10)
    m.tubo(N.S(1.095, .70, .175), N.S(1.385, 1.10, .165), .012, .011, 6, tono=(1.35, 1.12, .72), segs=2, combado=.008)
    for x, z, r in ((1.12, 1.02, .044), (1.41, .85, .034), (1.20, 1.12, .030)):
        N.cascote(m, N.S(x, z, -.004), r, (1.7, 1.67, 1.62), "mena", .85, 10)


@pieza
def herramientas(m):
    """Un pico y una pala contra el pilar de la izquierda, y otro pico contra el de la derecha, al lado de los canastos."""
    with en_boca(m):
        N.pico(m, (-0.590, -.010, .002), (-0.492, .030, .470), (.12, 1, 0))
        N.pala(m, (-0.590, .125, .0), (-0.492, .135, .44), (-1, 0, .3))
        N.pico(m, (0.590, .040, .002), (0.492, .070, .455), (-.12, 1, 0))


@pieza
def farol(m):
    """El farol, con su sombrero rojo de puntas, colgado de la columna de la izquierda. Devuelve dónde va la llama."""
    p = lambda x, y, z: N._en_boca(x, z, y)
    q = p(-.400, -.215, .800)
    m.viga(p(-.400, -.110, .800), q, .014, .018, reg="hierro", bisel=0, tono=.9)
    c = q + ARRIBA * -.205
    m.tubo(c + ARRIBA * .165, q, .004, n=4, reg="hierro", tono=.9)
    m.torno(c, [(.020, -.016), (.046, -.008), (.046, .010), (.030, .014)], 8, "laca", 1.1)
    m.torno(c + ARRIBA * .108, [(.050, 0), (.062, .010), (.026, .034), (.010, .058), (.0005, .064)], 8, "laca", 1.3)
    for i in range(4):
        d = V((math.cos(math.pi * (i + .5) / 2), math.sin(math.pi * (i + .5) / 2), 0)) * .038
        m.viga(c + d + ARRIBA * .008, c + d + ARRIBA * .112, .009, .009, reg="laca", bisel=0, tono=1.0, caps=False)
    return c + ARRIBA * .012


LUGARES = {}


def armar():
    m = Malla(1200)                                # la semilla del neutro: así las piedras sueltas son las mismas, y ninguna se sale de la huella
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    N._esculpir(19500, 10000)
    N.corazon(m)
    N.penasco(m); van("cerro")
    N.derrumbe(m)
    N.yuyos(m); van("derrumbe y yuyos")
    boca(m)
    costados_boca(m)
    techo_boca(m)
    chapa_reino(m); van("boca")
    cartel(m)
    N.pano_cartel(m); van("cartel")
    N.durmientes(m)
    N.rieles(m); van("vía")
    desde = len(m.P)
    N.vagoneta(m)
    tenir(m, desde, (1.02, .80, .66))
    N.carga(m); van("vagoneta")
    entrada_chica(m); van("entrada chica")
    canastos(m); van("canastos")
    herramientas(m)
    llama = farol(m)
    N.puntales(m); van("herramientas, farol y puntales")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 4, .010)
    N.bultos.revisar(m)
    LUGARES.update({"Llama": llama})
    return {"mina": m}


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/mina_obra.py", juntas=(*N.ENTERAS, "cola_de_buho"))
    # Los dos techos caen en paños, sin soltarse teja por teja: están encajadas, y sueltas de golpe saltaban para arriba
    Q = obra.comun
    uno = [(t, q, {**d, "salvo": ("cartel", "techo_boca")} if q in ("afloja", "suelta") else d) for t, q, d in obra.GUIONES[0]]
    alto = [(.45, "corta", dict(donde=(*pie, ALTO), radio=.20)) for pie in (Q.OESTE, Q.ESTE)]      # y el del cartel, de los postes, antes de que se vuelquen
    # el segundo del común no sirve acá: con la boca en pie, el tejadillo rebota en su techo. Es como el primero, con la boca para el otro lado
    obra.GUIONES = [alto + uno, alto + [Q.saca(.05, ((.30, -.85, .10), (1.15, -.30, 1.0)), (1.1, .2))] + [e for e in uno[1:] if e[1] != "voltea"] + [Q.voltea(1.45, Q.OESTE, (-.35, 1))]]
    taller.sacar("china_mina", armar, (1024, 1024), 4, salida=etnia.carpeta(D), obras=taller.con_obra({"mina": obra}, sys.modules[__name__], N, S, C, O, N.ob))
    print("  Llama en", taller.godot(LUGARES["Llama"]))
    taller.anotar("edificios/edificio6_etnia6.tscn", LUGARES)
