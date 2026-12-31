"""La mina japonesa, de 3x3: el mismo cerro, los mismos rieles y los mismos lugares que la de todas las naciones (arte/edificios/mina.py), con lo construido a
la manera de su fuerte y de sus casas:
  el cartel          un torii de madera oscura: la mina se abre en la montaña de un dios, y se le pide permiso. El paño del reino va entre los dos dinteles
  la boca            zócalos de piedra en talud, encima yeso blanco entre postes, y un techo de paja gruesa de gran alero, con el hastial al frente y sus palos
                     cruzados. Del dintel cuelga la soga de paja de arroz con sus papeles blancos
  la entrada chica   zócalo de piedra, yeso y un agua de teja gris
  alrededor          fardos de paja y dos pinos torcidos agarrados a la roca, que es más fría y más oscura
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
import comunes as K  # noqa: E402
import malla  # noqa: E402
import obra as O  # noqa: E402
import partes as J  # noqa: E402     la carpeta de la etnia va primero en sys.path: es el japonés
import taller  # noqa: E402
import viviendas as W  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, uvr  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402
from partes import CENIZA, PIEDRA, mad, puesto  # noqa: E402

_de = importlib.util.spec_from_file_location("mina_neutra", etnia.RAIZ / "arte/edificios/mina.py")      # con otro nombre: este archivo también se llama mina
N = importlib.util.module_from_spec(_de)
_de.loader.exec_module(N)

J.TRAMOS, J.CARAS = 3, 3
AHUMADA = (.33, .27, .235)                    # la madera de afuera, oscura
BLANCO = (1.90, 1.83, 1.68)
PAJA = (.88, .85, .80)
ALTO = 2.30
N.ALTO_CARTEL = ALTO, ALTO                    # de ahí cuelga pano_cartel()
_FRIA = {N.CLARA: (.92, .94, .92), N.MEDIA: (.66, .69, .67), N.OCRE: (.76, .77, .69)}
N.CAPAS = [(s, _FRIA.get(t, t), d) for s, t, d in N.CAPAS]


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


# ---------- la boca ----------
@pieza
def boca(m):
    """El entibado de adentro, de troncos; al frente, dos postes escuadrados y el dintel, un tronco entero apenas arqueado."""
    _, _, n, w = N._boca()
    p = N._en_boca
    for prof, ancho, alto, g in ((.44, w / 2 + .01, .93, .080), (.70, w / 2 - .02, .90, .075), (.93, w / 2 - .03, .86, .070)):
        for s in (-1, 1):
            m.viga(p(s * ancho, -.04, prof), p(s * ancho, alto, prof), g, g * .95, arriba=n, tono=m.r.uniform(.66, .85), bisel=.2)
        m.viga(p(-ancho - .06, alto + g * .55, prof), p(ancho + .06, alto + g * .55, prof), g * 1.05, g * 1.1, tono=m.r.uniform(.66, .85), bisel=.2)
    m.cara([p(-w / 2 - .02, -.02, .985), p(w / 2 + .02, -.02, .985), p(w / 2 + .02, 1.02, .985), p(-w / 2 - .02, 1.02, .985)], [uvr("hueco", .1, .05)] * 4, n, (.6, .6, .6))
    with en_boca(m):
        for sg in (-1, 1):
            m.bloque((sg * .372, -.060, .030), (.125, .125, .060), "sillar", .014, tono=por(PIEDRA, .80), sin=("z-",))
            m.viga((sg * .372, -.060, .055), (sg * .372, -.060, .885), .072, .072, arriba=(0, 1, 0), bisel=.16, reg="cepillada", tono=mad(m, AHUMADA))
        for a, b in (((-.520, .902), (0, .918)), ((0, .918), (.520, .902))):
            m.viga((a[0], -.060, a[1]), (b[0], -.060, b[1]), .090, .088, bisel=.2, reg="cepillada", tono=por(AHUMADA, 1.06))


@pieza
def costados_boca(m):
    """A cada lado, el zócalo de piedras calzadas en talud y, encima, la pared de yeso blanco entre sus postes."""
    with en_boca(m):
        for sg in (-1, 1):
            x = sg * .440
            J.pie_de_cantera(m, .150, .50, .50, .050, x, .245, por(PIEDRA, .86), 4)
            J.cuerpo(m, .130, .47, .50, .915, ("c", "cc", "c", "cc"), x, .245, cal=BLANCO, tono=AHUMADA, poste=.030, solera=.034)


@pieza
def techo_boca(m):
    """Paja gruesa, con el hastial al frente: el triángulo de yeso con su viga y su puntal, el caballete tapado de corteza y los palos cruzados."""
    with en_boca(m):
        q = [(-.40, .925), (.40, .925), (0, 1.300)]
        m.cara([V((x, -.020, z)) for x, z in q], [uvr("revoque", 1 + x, .02 + 1.30 - z) for x, z in q], (0, -1, 0), BLANCO)
        m.viga((0, -.034, .94), (0, -.034, 1.28), .044, .034, arriba=(0, 1, 0), bisel=0, reg="cepillada", tono=AHUMADA)
        m.viga((-.25, -.036, 1.055), (.25, -.036, 1.055), .034, .040, bisel=0, reg="cepillada", tono=por(AHUMADA, 1.1))
        with puesto(m, 0, .215):
            t = C.techo_paja(m, .76, .46, .925, 1.00, alero=.090, hastial=.130, hund=.016, tono=PAJA, sem=7.6, esp=.085, nuevo=.2)
            with puesto(m, giro=90):
                W.palos_cruzados(m, t.sobre(0, 0) + .010, .44, 3, .15, (.92, .78, .64))


@pieza
def soga_del_dios(m):
    """La soga gruesa de paja de arroz (shimenawa) que cruza el dintel, con los papeles blancos en zigzag."""
    with en_boca(m):
        n = 5 if malla.BAJO else 10
        f = lambda s: V((-.40 + .80 * s, -.135, .905 - .075 * math.sin(math.pi * s)))
        for i in range(n):
            g = [.014 + .020 * math.sin(math.pi * k / n) for k in (i, i + 1)]
            m.tubo(f(i / n), f((i + 1) / n), g[0], g[1], 7, reg="estera", tono=m.r.uniform(1.42, 1.62), caps=(i == 0, i == n - 1))
        for s in (.24, .50, .76):
            o = f(s) + V((0, -.014, -.022))
            for k in range(3):
                x, z = o.x + (.012 if k % 2 else -.012), o.z - .036 * k
                m.cara([V((x + a, o.y - .004 * k, z - b)) for a, b in ((-.021, 0), (.021, 0), (.029, .040), (-.013, .040))], [uvr("lona", .2 + a, .2 + b) for a, b in ((0, 0), (.04, 0), (.04, .04), (0, .04))], (0, -1, .3), (1.5, 1.5, 1.48))


@pieza
def chapa_reino(m):
    """La tabla del reino, sobre la soga, entre dos listones."""
    with en_boca(m):
        m.tabla((-.235, -.122, .985), (.235, -.122, .985), .120, .018, (0, -1, .15), 1.25, x=1.0, dorso=True)
        for sg in (-1, 1):
            m.viga((sg * .245, -.122, .910), (sg * .245, -.108, 1.062), .028, .032, arriba=(0, 1, 0), bisel=0, reg="cepillada", tono=AHUMADA)


# ---------- el cartel ----------
@pieza
def cartel(m):
    """El torii: dos postes apenas volcados para adentro, el dintel de abajo que los pasa y, arriba, el doble, curvo, con su lomo de teja gris."""
    a, b = N.CARTEL
    x = (b - a).length / 2
    with en_cartel(m):
        for sg in (-1, 1):
            m.torno((sg * x, 0, 0), [(.098, 0), (.092, .075), (.066, .100)], 10, "roca", (.86, .82, .76))
            m.tubo((sg * x, 0, .06), (sg * (x - .030), 0, ALTO - .06), .056, .049, 10, reg="cepillada", tono=mad(m, AHUMADA, 1.05), caps=(False, False))
            for z in (ALTO - .12, ALTO - .76):                 # la atadura de cada dintel
                for s in (-1, 1):
                    m.torno((sg * (x - .025) + s * .062, -.074, z), [(.052, -.012), (.060, 0), (.052, .012)], 8, "cuerda", m.r.uniform(.66, .82), giro=V((1, 0, 0)).to_track_quat("Z", "Y").to_matrix())
        m.viga((-x - .145, -.074, ALTO - .76), (x + .145, -.074, ALTO - .76), .058, .084, bisel=.14, reg="cepillada", tono=por(AHUMADA, 1.08))
        m.viga((-x - .07, -.074, ALTO - .12), (x + .07, -.074, ALTO - .12), .056, .066, bisel=.14, reg="cepillada", tono=AHUMADA)
        n = 4 if malla.BAJO else 8
        f = lambda s, z: V((s * .862, -.018, z + .085 * abs(s) ** 2.4))
        for i in range(n):
            s0, s1 = -1 + 2 * i / n, -1 + 2 * (i + 1) / n
            punta = i in (0, n - 1)
            m.viga(f(s0 * .94, ALTO - .040), f(s1 * .94, ALTO - .040), .088, .070, bisel=0, reg="cepillada", tono=por(AHUMADA, .92), caps=punta)
            m.viga(f(s0, ALTO + .032), f(s1, ALTO + .032), .120, .076, bisel=0, reg="cepillada", tono=por(AHUMADA, 1.12), caps=punta)
        K.lomo(m, [f(-1.012 + 2.024 * i / n, ALTO + .066) for i in range(n + 1)], .082, "tapa", por(CENIZA, .84))


# ---------- la entrada chica ----------
@pieza
def entrada_chica(m):
    """Zócalo de piedra, yeso blanco entre postes oscuros y un agua de teja gris que baja hacia el frente."""
    x0, x1, zf, za = -1.45, -1.06, .22, -.16
    for x in (x0, x1):
        J.pie_de_cantera(m, .070, zf - za + .05, .20, .022, x, -(zf + za) / 2, por(PIEDRA, .84), 2)
        J.cuerpo(m, .060, zf - za + .04, .20, .510, ("c", "cc", "c", "cc"), x, -(zf + za) / 2, cal=BLANCO, tono=AHUMADA, poste=.028, solera=.030)
        m.viga(N.S(x, zf + .02, .512), N.S(x, za - .02, .512), .074, .022, bisel=0, reg="cepillada", tono=AHUMADA)      # la tapa del muro
        m.viga(N.S(x, za, .50), N.S(x, za, .67), .050, .050, arriba=V((0, 1, 0)), tono=.6, bisel=0)
    m.viga(N.S(x0 - .06, zf, .535), N.S(x1 + .06, zf, .535), .056, .058, bisel=.16, reg="cepillada", tono=AHUMADA)
    m.viga(N.S(x0 - .05, za, .690), N.S(x1 + .05, za, .690), .050, .054, tono=.6, bisel=0)
    f = J.agua(m, N.S(x0 - .045, .385, .520), N.S(x1 + .075, .385, .520), N.S(x0 - .045, -.26, .800), N.S(x1 + .075, -.26, .800), (.66, .665, .69), sem=7.3, curva=.14, punta=.018)
    for k in (.045, .955):
        J.lomo(m, [f(k, t) for t in (.03, .5, .97)], .028, (.66, .665, .69), .008)
    J.lomo(m, [f(.0, .03), f(.5, .03), f(1.0, .03)], .036, (.66, .665, .69), .006)
    m.cara([N.S(x0, za - .03, -.02), N.S(x1, za - .03, -.02), N.S(x1, za - .03, .68), N.S(x0, za - .03, .68)], [uvr("hueco", .1, .05)] * 4, N.S(0, 1), (.7, .7, .7))


# ---------- lo que se usa ----------
@pieza
def canastos(m):
    """Un canasto de mineral y tres fardos de paja, que se usaban para cargar y para calzar."""
    N.canasto(m, N.S(1.14, .80), .088, .140)
    W.fardos(m, 1.33, -.98, 24, 3)
    for x, z, r in ((1.12, 1.02, .044), (1.18, 1.14, .030)):
        N.cascote(m, N.S(x, z, -.004), r, (1.7, 1.67, 1.62), "mena", .85, 10)


@pieza
def herramientas(m):
    """Un pico y una pala contra el pilar de la izquierda, y otro pico contra el de la derecha, al lado de los canastos."""
    with en_boca(m):
        N.pico(m, (-0.680, -.010, .002), (-0.545, .030, .470), (.12, 1, 0))
        N.pala(m, (-0.680, .125, .0), (-0.545, .135, .44), (-1, 0, .3))
        N.pico(m, (0.680, .040, .002), (0.545, .070, .455), (-.12, 1, 0))


@pieza
def farol(m):
    """El farol de madera con techito chato, colgado del poste de la izquierda. Devuelve dónde va la llama."""
    p = lambda x, y, z: N._en_boca(x, z, y)
    q = p(-.372, -.215, .770)
    m.viga(p(-.372, -.090, .770), q, .014, .018, reg="hierro", bisel=0, tono=.9)
    c = q + ARRIBA * -.190
    m.tubo(c + ARRIBA * .140, q, .004, n=4, reg="hierro", tono=.9)
    m.bloque(c, (.088, .088, .018), "cepillada", 0, tono=AHUMADA)
    m.bloque(c + ARRIBA * .118, (.120, .120, .016), "cepillada", 0, tono=por(AHUMADA, 1.15))
    m.bloque(c + ARRIBA * .133, (.070, .070, .016), "cepillada", 0, tono=AHUMADA)
    for a in (-1, 1):
        for b in (-1, 1):
            d = V((a * .035, b * .035, 0))
            m.viga(c + d + ARRIBA * .008, c + d + ARRIBA * .112, .010, .010, reg="cepillada", bisel=0, tono=por(AHUMADA, 1.1), caps=False)
    return c + ARRIBA * .012


@pieza
def pino(m, x, y, e, giro):
    """Un pino torcido por el viento, con las raíces en una grieta: arranca donde está la roca."""
    P, T = [], []
    for q in N._esculpir()["bloques"]:
        T += (q["cerca"][1] + len(P)).tolist()
        P += q["cerca"][0].tolist()
    z = BVHTree.FromPolygons(P, T).ray_cast(V((x, y, 4)), -ARRIBA)[0].z
    tr = (.60, .50, .46)
    with puesto(m, x, y, z - .05, giro):
        pts = [V(p) * e for p in ((0, 0, 0), (.10, 0, .20), (.04, .03, .38), (.15, .0, .54))]
        for a, b, r in zip(pts, pts[1:], (.042, .032, .024)):
            m.tubo(a, b, r * e, r * .78 * e, 7, tono=tr, caps=(False, False))
        for c, r, k in (((.27, -.04, .30), .145, 1), ((-.13, .04, .42), .140, 2), ((.17, -.01, .58), .170, 3)):
            c = V(c) * e
            m.tubo(pts[k], c, .016 * e, .010 * e, 5, tono=tr, caps=(False, False))
            W.mata_de_pino(m, c, r * e)


LUGARES = {}


def armar():
    m = Malla(7600)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    N._esculpir(19500, 9700)
    N.corazon(m)
    N.penasco(m); van("cerro")
    N.derrumbe(m)
    N.yuyos(m); van("derrumbe y yuyos")
    boca(m)
    costados_boca(m)
    techo_boca(m)
    soga_del_dios(m)
    chapa_reino(m); van("boca")
    cartel(m)
    N.pano_cartel(m); van("cartel")
    N.durmientes(m)
    N.rieles(m); van("vía")
    desde = len(m.P)
    N.vagoneta(m)
    tenir(m, desde, (.72, .70, .72))
    N.carga(m); van("vagoneta")
    entrada_chica(m); van("entrada chica")
    canastos(m); van("canastos")
    herramientas(m)
    llama = farol(m)
    N.puntales(m); van("herramientas, farol y puntales")
    pino(m, -.72, .34, .95, 170)
    pino(m, .95, .45, .70, 20); van("pinos")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 4, .010)
    N.bultos.revisar(m)
    LUGARES.update({"Llama": llama})
    return {"mina": m}


if __name__ == "__main__":
    from armado.variante import Variante
    obra = Variante(etnia.RAIZ / "arte/edificios/mina_obra.py", juntas=(*N.ENTERAS, "oni", "pino"), partes={"soga_del_dios": (.790, .815), "pino": (.560, .640)})
    taller.sacar("japonesa_mina", armar, (1024, 1024), 4, salida=etnia.carpeta(D), obras=taller.con_obra({"mina": obra}, sys.modules[__name__], N, J, K, W, C, O, N.ob))
    print("  Llama en", taller.godot(LUGARES["Llama"]))
    taller.anotar("edificios/edificio6_etnia7.tscn", LUGARES)
