"""La sede del poder vikinga, de 4x4: la casa larga donde se entrena y se le reza a Thor.

La silueta, los lugares y los colores salen de BASE_V (I_FIRM.RES), y el detalle, de la lámina de la enciclopedia: la casa larga de techo empinado, girada
26 grados, con cuatro pares de puntas blancas cruzadas en la cumbrera, las sogas del reino que atan el techo y la fila de escudos enormes en el alero; el
frente gris entre dos pilares pardos, con el cráneo blanco encima de la puerta; las chozas bajas y redondas, una al oeste y dos al este; y la cerca de
piedras amontonadas. De la lámina, las paredes de madera embreada y la puerta por la que se ve el fuego.
De Thor: su martillo de piedra, parado sobre un altar delante de la casa; los cráneos de Tanngrisnir y Tanngnjóstr, los chivos que tiran de su carro; y los
dos pilares del asiento alto, que llevaban su figura y los clavos de los dioses, y que los que iban a Islandia tiraban al mar para saber dónde fundar.

La casa se arma derecha, con la puerta al sur, y armar() la gira. Medidas en casilleros, frente al sur (-Y), Z arriba.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import random
import sys
from types import SimpleNamespace

sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import etnia  # noqa: E402

D = etnia.abrir(__file__)
from mathutils import Matrix  # noqa: E402

import casas as C  # noqa: E402
import malla  # noqa: E402
import mapa  # noqa: E402
import objetos as ob  # noqa: E402
import obra as O  # noqa: E402
import partes as Q  # noqa: E402
import taller  # noqa: E402
import viviendas as S  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, ruido, terna, uvr  # noqa: E402
from partes import BREA, PALO, ROBLE  # noqa: E402

GIRO = -26
CX = .17                                    # el medio de la casa
PARED = .58                                 # la mitad del ancho, en la pared
YF, YA = -1.40, 1.26                        # el frente y el fondo, en la pared
VUELO = .17                                 # cuánto sale el techo por adelante y por atrás
MEDIO = .82                                 # la mitad del techo, de la cumbrera al alero
ZE, ZR = .78, 2.12                          # el alero y la cumbrera
CLARO, VIEJO = (1.98, 1.62, 1.22), (1.22, .92, .68)      # la paja, a franjas como en el dibujo
GRIS = (.86, .83, .80)                      # el barro del frente, gris de humo
HUESO = (1.75, 1.68, 1.52)
CARBON = (.26, .22, .20)
REINO = dict(reg="manto", tono=(1.12, 1.12, 1.12))


# ---------- el techo de la casa larga ----------
def _techo():
    y0, y1 = YF - VUELO, YA + VUELO
    cy, B = (y0 + y1) / 2, (y1 - y0) / 2
    zc = lambda y: ZR + .11 * abs((y - cy) / B) ** 2.2                          # la cumbrera, vencida al medio
    ze = lambda y: ZE + .05 * abs((y - cy) / B) ** 2.2
    an = lambda y: MEDIO - .045 * ((y - cy) / B) ** 2                           # y los costados con panza, como un barco
    P = .16

    def sobre(y, s, e=0.0):
        """s de -1, el alero del oeste, a 1, el del este. Devuelve el punto y para dónde mira."""
        t, H, A = abs(s), zc(y) - ze(y), an(y)
        n = V((math.copysign(H * ((1 - P) + 2 * P * t), s) if s else 0, 0, A)).normalized()
        p = V((CX + A * s, y, zc(y) - H * ((1 - P) * t + P * t * t)))
        return p + n * (e + .014 * min(1, t * 4) * ruido(p, 3.0, 4)), n

    def abajo(x, y):
        """El alto del lado de adentro, para cortar los hastiales."""
        return sobre(y, max(-1, min(1, (x - CX) / an(y))))[0].z - .10
    return SimpleNamespace(sobre=sobre, abajo=abajo, zc=zc, cx=CX, y0=y0, y1=y1, cy=cy, B=B)


T = _techo()
CAPAS = ((.0, .40), (.36, .72), (.68, 1.0))      # tres tandas de paja, una arriba de la otra


@pieza
def techo_paja(m):
    """Tres tandas de paja de centeno por lado: cada una monta sobre la de abajo y termina en un canto grueso y desparejo."""
    nu, nt = (22, 2) if malla.BAJO else (62, 3)
    L = T.y1 - T.y0
    for sg in (-1, 1):
        for k, (t0, t1) in reversed(list(enumerate(CAPAS))):
            u, esp = m.r.uniform(0, 3), .095 if k < 2 else .125
            dien = [m.r.uniform(-1, 1) for _ in range(nu + 1)]
            alza = lambda j: .012 + esp * (j / nt) ** .7

            def f(i, j):
                y = T.y0 + L * i / nu
                t = t0 + (t1 - t0) * j / nt + (.016 * dien[i] if j == nt else 0)
                fase = y * 17 + 1.5 * ruido((y * 3, t * 1.5, 0), 1, 6)      # manojos claros y oscuros, que bajan derecho por las tres tandas
                franja = max(0, .5 + .75 * math.sin(fase + .5))
                franja = min(1, franja)
                p, _ = T.sobre(y, sg * t, alza(j) + .013 * math.sin(fase) * (.4 + .6 * j / nt) + .006 * dien[i])
                return p, uvr("paja", u + L * i / nu, .02 + .55 * j / nt), por([a + (b - a) * franja for a, b in zip(VIEJO, CLARO)], (1 + .10 * ruido(p, 4, k)) * (1.06 - .20 * (1 - j / nt)))
            m.grilla(f, nu, nt, hacia=lambda p: V((sg, 0, .7)))
            for i in range(nu):                                        # el canto de cada tanda
                a, b = f(i, nt)[0], f(i + 1, nt)[0]
                n = T.sobre(T.y0 + L * (i + .5) / nu, sg * t1)[1]
                baja = n * -(alza(nt) + (.012 if k < 2 else .030))
                m.canto_paja((a, b), (a + baja, b + baja), V((sg * .8, 0, -.4)), m.r.uniform(.92, 1.08), por(CLARO, 1.02), m.r.uniform(.02, 1.3))
                if not malla.BAJO:                                     # las puntas sueltas
                    for _ in range(3 if k == 2 else 2):
                        q = a.lerp(b, m.r.random())
                        e = (T.sobre(q.y, sg * min(1, t1 + .05), alza(nt) * .8)[0] - q).normalized() + V((0, m.r.uniform(-.35, .35), m.r.uniform(-.25, .15)))
                        w, c = m.r.uniform(0, 4), por(CLARO, m.r.uniform(.55, 1.05))
                        m.cara([q - V((0, .008, 0)), q + V((0, .008, 0)), q + e * m.r.uniform(.05, .105)], [uvr("paja", w, .50), uvr("paja", w + .03, .50), uvr("paja", w + .015, .58)], n + ARRIBA * .3, c)
            for y, e in ((T.y0, -1), (T.y1, 1)):                       # y el corte en las dos puntas
                i = 0 if e < 0 else nu
                for j in range(nt):
                    a, b = f(i, j)[0], f(i, j + 1)[0]
                    na = T.sobre(y, sg * t0)[1]
                    m.canto_paja((a, b), (a - na * .13, b - na * .13), V((0, e, 0)), m.r.uniform(.9, 1.1), por(VIEJO, 1.05), m.r.uniform(.02, 1.3))
        k = 2 if malla.BAJO else 6
        q = lambda i, j: (T.sobre(T.y0 + .01 + (L - .02) * i / k, sg * (.02 + .97 * j / 2), -.090)[0], uvr("tabla", .1 + .3 * i, .02 + .09 * j), (.34, .30, .26))
        m.grilla(q, k, 2, hacia=lambda p: V((-sg, 0, -1)))             # el lado de adentro: varas y sombra
    k = 5 if malla.BAJO else 12
    m.rollo_paja([V((CX, T.y0 - .02 + (L + .04) * i / k, T.zc(T.y0 + L * i / k) + .040)) for i in range(k + 1)], .085, por(VIEJO, .95), varas=False, chato=.75)


@pieza
def varas(m):
    """Las varas claras que aprietan la paja, de la cumbrera al alero: las costillas del dibujo."""
    n = 11
    for sg in (-1, 1):
        for i in range(n):
            y = T.y0 + .10 + (T.y1 - T.y0 - .20) * i / (n - 1) + m.r.uniform(-.02, .02)
            q = [T.sobre(y + m.r.uniform(-.015, .015), sg * s, e)[0] for s, e in ((.05, .055), (.39, .128), (.42, .05), (.71, .130), (.74, .050), (1.0, .160))]
            q = [q[0], q[1], q[3], q[5]]
            t = por((1.75, 1.42, 1.06), m.r.uniform(.85, 1.12))
            for a, b in ((q[0], q[2]), (q[2], q[3])) if malla.BAJO else zip(q, q[1:]):
                m.tubo(a, b + (b - a) * .02, .021, .018, 6, tono=t, caps=(False, True))


@pieza
def sogas(m):
    """Las sogas del reino: una por cada lado de la cumbrera y, desde ella, cuatro que se abren hasta el alero, dos y dos, como en el dibujo."""
    k = 5 if malla.BAJO else 10
    for sg in (-1, 1):
        Q.soga(m, [T.sobre(T.y0 + .05 + (T.y1 - T.y0 - .10) * i / k, sg * .115, .085) for i in range(k + 1)], .030, **REINO)
        for a, b in ((-.92, -1.38), (-.92, -.20), (.22, -.05), (.22, 1.02)):
            pasos = 6 if malla.BAJO else 10
            alto = lambda t: .062 + max(.085 * max(0, 1 - max(0, abs(t - c) - .02) / .22) for c in (.40, .72, 1.02))      # pasa por arriba de cada canto de paja
            q = [T.sobre(a + (b - a) * i / pasos, sg * (.10 + .92 * i / pasos), alto(.10 + .92 * i / pasos)) for i in range(pasos + 1)]
            q.append((q[-1][0] - ARRIBA * .16 + V((sg * .015, 0, 0)), V((sg, 0, 0))))
            Q.soga(m, q, .032, **REINO)
            Q.piedra(m, q[-1][0], .062)


@pieza
def puntas(m):
    """Los cuatro pares de puntas blancas, cruzadas a caballo de la cumbrera: una sale larga para el oeste y la otra, más corta, para el este."""
    for i, y in enumerate((-1.32, -.52, .28, 1.06)):
        z = T.zc(y) + .10
        for sg, largo in ((1, .46), (-1, .34)):                         # la del este baja por el faldón del este y sigue para el oeste
            p, _ = T.sobre(y + .02 * sg, sg * .19, .10)
            q = V((CX, y + .022 * sg, z))
            e = (q - p).normalized()
            f = q + e * largo * m.r.uniform(.94, 1.06)
            t = por(HUESO, m.r.uniform(.80, .90))
            m.tubo(p, q, .034, .046, 7, reg="lienzo", tono=t, caps=(True, False))
            m.tubo(q, f, .046, .017, 7, reg="lienzo", tono=t, caps=(False, True), punta=.05)
        if not malla.BAJO:
            for k in range(3):                                           # la atadura
                m.torno(V((CX, y - .035 + .022 * k, z)), [(.050, 0), (.056, .008), (.050, .016)], 8, "cuerda", .8, giro=V((0, 1, 0)).to_track_quat('Z', 'Y').to_matrix())


# ---------- las paredes ----------
@pieza
def frente(m):
    """El hastial de adelante: barro encalado entre listones, con la puerta de marco pardo, un dintel tallado y lo oscuro de adentro."""
    W = 2 * PARED
    o, d = V((CX - PARED, YF, 0)), V((1, 0, 0))
    x, w, h = PARED - .17, .34, .64
    for z0, z1, hue in ((0, .79, [(x, 0, w, h)]), (.79, 1.36, []), (1.36, 2.24, [])):      # barro encalado, gris de humo, entre listones: es el frente liso y claro del dibujo
        m.muro(o + ARRIBA * z0, d, W, z1 - z0, "revoque", hue, paso=.16, fondo=.22, tono=GRIS, corte=lambda q: T.abajo(CX - PARED + q, YF) - z0, u0=.1 + z0, denso=.56)
    for i in range(5 if malla.BAJO else 7):                              # los listones
        a = W * (i + .5) / (5 if malla.BAJO else 7)
        z0 = h + .12 if x - .06 < a < x + w + .06 else .06
        m.viga(o + d * a + V((0, -.010, z0)), o + d * a + V((0, -.010, T.abajo(CX - PARED + a, YF) - .02)), .030, .022, arriba=V((1, 0, 0)), reg="tablon", tono=por((.95, .70, .55), m.r.uniform(.80, 1.1)), caps=False, oculta=V((0, 1, 0)))
    R = (1.10, .74, .56)
    for s in (0, 1):                                                     # el marco
        m.viga(o + d * (x + w * s + (.02 if s else -.02)) + V((0, -.035, 0)), o + d * (x + w * s + (.02 if s else -.02)) + V((0, -.035, h + .02)), .085, .090, arriba=V((1, 0, 0)), tono=R)
    m.viga(o + d * (x - .12) + V((0, -.040, h + .055)), o + d * (x + w + .12) + V((0, -.040, h + .055)), .105, .100, tono=por(R, 1.05), segs=2, combado=.004)
    m.viga(o + d * .03 + V((0, -.028, h + .150)), o + d * (W - .03) + V((0, -.028, h + .150)), .050, .085, reg="talla", tono=(.66, .51, .42), bisel=0)
    m.viga(o + d * .10 + V((0, -.024, 1.36)), o + d * (W - .10) + V((0, -.024, 1.36)), .044, .070, reg="talla", tono=(.66, .51, .42), bisel=0)
    m.tabla(o + d * (x + .012) + V((0, -.03, .02)), o + d * (x + .012) + V((0, -.03, h - .01)), .02, .02, V((1, 0, 0)), .8)
    a = V((-.42, -.90, 0)).normalized()                                  # la hoja, abierta para afuera
    for i in range(4):
        p = o + d * (x + .01) + V((0, -.075, .02)) + a * (.075 * (i + .5))
        m.tabla(p, p + ARRIBA * (h - .05), .074, .026, V((.90, -.42, 0)), (1.12, .84, .66))
    m.laja(o + d * (x + w / 2) + V((0, -.14, .012)), d, V((0, 1, 0)), ARRIBA, .46, .20, .035, (.95, .92, .90), tosca=.8)


@pieza
def costados(m):
    """Los otros tres lados: tablones embreados, casi negros, sobre un zócalo de piedra seca, entre postes que sostienen el alero."""
    L = YA - YF
    for o, d, largo, este in ((V((CX + PARED, YF, 0)), V((0, 1, 0)), L, True), (V((CX - PARED, YA, 0)), V((0, -1, 0)), L, False)):
        n = d.cross(ARRIBA)
        O.pared_tablas(m, o, d, largo, .12, ZE + .12, (), .105, por(BREA, 1.15), desparejo=0)
        O.travesano(m, o, d, 0, largo, .20, .06, .034, tono=por(BREA, 1.5))
        O.travesano(m, o, d, 0, largo, ZE - .06, .06, .034, tono=por(BREA, 1.5))
        m.muro(o + n * .030, d, largo, .15, "lajas", tono=(.84, .80, .76))
        k = 5
        for i in range(k + 1):
            p = o + d * (largo * i / k) + n * .045
            m.tubo(p, p + ARRIBA * (ZE + .10), .036, .030, 7, tono=por(BREA, m.r.uniform(1.6, 2.0)), caps=(False, False))
    o, d = V((CX + PARED, YA, 0)), V((-1, 0, 0))
    m.muro(o, d, 2 * PARED, 2.2, "tabla", [(.50, 1.05, .16, .16)], paso=.16, fondo=.05, tono=por(BREA, 1.25), corte=lambda q: T.abajo(CX + PARED - q, YA), u0=.3)
    for i in range(4 if malla.BAJO else 8):
        a = 2 * PARED * (i + .5) / (4 if malla.BAJO else 8)
        m.viga(o + d * a + V((0, .012, .04)), o + d * a + V((0, .012, T.abajo(CX + PARED - a, YA) - .02)), .036, .026, arriba=V((1, 0, 0)), tono=por(BREA, m.r.uniform(1.5, 1.9)), caps=False, bisel=0)
    m.viga(o + V((0, .016, .84)), o + d * 2 * PARED + V((0, .016, .84)), .040, .070, tono=por(BREA, 1.7), bisel=0, caps=False)
    m.muro(o + V((.03, .030, 0)), d, 2 * PARED + .06, .15, "lajas", tono=(.84, .80, .76))


@pieza
def pilar(m, x):
    """Uno de los dos pilares del asiento alto: un tronco pardo y tallado, con aros de hierro, los clavos de los dioses y una cabeza de barba larga."""
    p, y = V((x, YF - .085, 0)), YF - .085
    t = (1.18, .80, .62)
    H = 1.00
    m.tubo(p - ARRIBA * .02, p + ARRIBA * (H - .25), .092, .080, 9, tono=t, segs=2, caps=(False, True))
    for z in (.13, .46, H - .27):
        m.torno(p + ARRIBA * z, [(.088, 0), (.102, .010), (.102, .036), (.088, .046)], 10, "hierro", 1.05)
    for z in (.24, .35, .57, .66):
        for a in (-2.2, -1.57, -.95):
            if not malla.BAJO:
                m.torno(p + V((math.cos(a) * .083, math.sin(a) * .083, z)), [(.016, -.004), (.013, .010), (.001, .015)], 5, "hierro", 1.7, giro=V((math.cos(a), math.sin(a), 0)).to_track_quat('Z', 'Y').to_matrix())
    z = H - .25                                                          # la cabeza: cara, nariz, barba en punta y casco
    m.torno(p + ARRIBA * z, [(.078, 0), (.096, .05), (.098, .14), (.086, .19), (.050, .235), (.001, .25)], 9, "viga", por(t, 1.10))
    if malla.BAJO:
        return
    m.torno(p + ARRIBA * (z + .130), [(.100, 0), (.110, .010), (.104, .034)], 9, "hierro", 1.2)
    m.viga((x, y - .096, z + .135), (x, y - .114, z + .060), .026, .026, bisel=.2, tono=por(t, 1.3))
    m.cara([V((x - .070, y - .078, z + .055)), V((x + .070, y - .078, z + .055)), V((x + .030, y - .118, z - .12)), V((x, y - .122, z - .17)), V((x - .030, y - .118, z - .12))], [uvr("talla", *q) for q in ((.10, .02), (.24, .02), (.20, .15), (.17, .17), (.14, .15))], (0, -1, .2), por(t, 1.35))
    for s in (-1, 1):
        m.bloque((x + s * .040, y - .090, z + .105), (.030, .012, .022), "hueco", 0, tono=1.0)


@pieza
def chivo(m, c, s, frente=(0, -1, 0)):
    """El cráneo de un chivo de Thor, con los cuernos en arco: lo blanco que hay encima de la puerta."""
    c, f = V(c), V(frente).normalized()
    lat = f.cross(ARRIBA)
    G = lambda a, b, d: c + lat * (a * s) + ARRIBA * (b * s) + f * (d * s)
    perf = [(-1.15, .13, .10), (-1.05, .22, .26), (-.55, .24, .40), (-.10, .42, .46), (.30, .46, .40), (.62, .30, .24), (.72, .02, .06)]      # (alto, medio ancho, cuánto sale)
    perf = perf[::2] if malla.BAJO else perf
    k = 4 if malla.BAJO else 6

    def g(i, j):
        z, w, e = perf[i]
        a = math.pi * j / k
        return G(math.cos(a) * w, z, math.sin(a) ** .7 * e), uvr("lienzo", .04 + .02 * j, .04 + .16 * i / len(perf)), por(HUESO, .86 + .22 * math.sin(a))
    m.grilla(g, len(perf) - 1, k, hacia=lambda p: V(p) - G(0, 0, -.3))
    for sg in (-1, 1):
        q = [G(sg * .30, .52, .20), G(sg * .62, .98, .30), G(sg * 1.10, 1.10, .22), G(sg * 1.46, .80, .16), G(sg * 1.55, .36, .22), G(sg * 1.40, .08, .34)]
        r = [.17, .155, .13, .10, .065, .02]
        if malla.BAJO:
            q, r = q[::2] + [q[-1]], r[::2] + [r[-1]]
        for a, b, r0, r1 in zip(q, q[1:], r, r[1:]):
            m.tubo(a - (b - a).normalized() * r0 * s * .5, b, r0 * s * 1.02, r1 * s, 8, reg="lienzo", tono=por(HUESO, .80), caps=(True, True))
        if not malla.BAJO:
            m.cara([G(sg * (.27 + x), z, .455 - abs(x) * .9) for x, z in ((-.10, .02), (.0, -.08), (.11, .0), (.08, .16), (-.06, .17))], [uvr("hueco", .1, .05)] * 5, f)
            m.cara([G(sg * .05, -.98, .30), G(sg * .13, -.70, .37), G(sg * .04, -.62, .41)], [uvr("hueco", .1, .05)] * 3, f)


@pieza
def tijera(m, y, fr):
    """Las dos tablas talladas que cierran el techo en la punta: arriba se cruzan y terminan en cabeza de dragón."""
    a = [T.sobre(y, s * 1.04, .02)[0] for s in (-1, 1)]
    n = 2 if malla.BAJO else 4
    for s in (-1, 1):
        q = [T.sobre(y, s * (1.04 - 1.04 * i / n), .035)[0] + V((0, fr * (.030 if s > 0 else .055), 0)) for i in range(n + 1)]
        for p, z in zip(q, q[1:]):
            m.viga(p, z + (z - p) * .02, .030, .125, arriba=ARRIBA, reg="talla", bisel=0, tono=(.62, .47, .38), caps=False)
        d = (q[-1] - q[-2]).normalized()
        f = q[-1] + d * .16
        m.viga(q[-1], f, .030, .115, arriba=ARRIBA, reg="talla", bisel=0, tono=(.64, .49, .40), caps=False)
        Q.cabeza(m, f, d, (0, 1, 0), .085, .034, (.86, .66, .53))


ESCUDOS = (-1.16, -.62, -.08, .46, 1.00)
R_ESCUDO = .185


def escudo(m, y, lado):
    """Apoyado en el borde del techo, volcado para arriba: así se le ve la cara desde la cámara."""
    p, n = T.sobre(y, lado * .97, .150)
    Q.rodela(m, p + V((lado * .050, 0, -.030)), V((lado, 0, .62)), R_ESCUDO)


# ---------- las chozas ----------
@pieza
def choza(m, x, y, W, L, zr, puerta=True, claro=True, sem=1.0):
    """Una choza baja: pared de piedra seca y un lomo de cueros cosidos, tirante sobre sus costillas, con las sogas del reino y sus piedras blancas."""
    pts = Q.contorno(W * .80, L * .84, .06, .11, x, y)
    a = pts[1][0] - pts[0][0]
    Q.muros(m, pts, .30, tono=(.84, .80, .76), sueltas=5, huecos={0: [("h", a / 2 - .10, 0, .20, .27)]} if puerta else None)
    T_ = Q.techo_casco(m, W, L, .20, zr, "cuero", (.68, .54, .45), n=2.7, cumbre=.40, arco=.05, panza=.86, esp=.045, canto="cuero", canto_tono=(.62, .50, .42), visera=((-90, .15, 9),) if puerta else (), sem=sem, cx=x, cy=y,
                      mechas=0, bulto=.020, hollin=.2)
    costillas = 5
    for lado in (1, -1):
        for i in range(costillas):
            yy = y + L * .40 * (2 * i / (costillas - 1) - 1) * .92
            q = [T_.sobre(T_.angulo(yy, lado), t, .012)[0] for t in ((.0, .55, 1.0) if malla.BAJO else (.0, .30, .62, 1.0))]
            for p, z in zip(q, q[1:]):
                m.tubo(p, z, .016, .015, 5, tono=por((1.7, 1.4, 1.06), m.r.uniform(.80, 1.0)), caps=(False, False))
    for a, b in ((-.26, .16), (.26, -.16)):
        Q.cruza(m, T_, y + a * L, y + b * L * .5, y + a * L, r=.022, peso=.058, cuelga=.05, **REINO)
    Q.baja_punta(m, T_, x + W * .16, 1, r=.022, peso=.055, **REINO)
    if claro:
        Q.tragaluz(m, T_, T_.angulo_x(x - W * .10), .50, .17, .15, tono=por(ROBLE, .9))


# ---------- el altar de Thor y la cerca ----------
@pieza
def martillo(m, x, y, giro=18):
    """El martillo de Thor, de piedra y mango corto, parado sobre un altar de lajas: tan alto como un hombre."""
    M = m.M
    m.M = M @ O.en(x, y, giro)
    z = 0.0
    for i, (w, h) in enumerate(((.46, .085), (.38, .080), (.29, .070))):
        k = 2 if i < 2 else 1
        for a in range(k):
            for b in range(k):
                m.bloque(((a - (k - 1) / 2) * w / k, (b - (k - 1) / 2) * w / k, z + h / 2), (w / k * .97, w / k * .97, h * .98), "piedra", .014, m.r.uniform(-.05, .05), jit=.010, tono=por(S.LAJA_CLARA, m.r.uniform(.70, .92)), sin=("z-",))
        z += h
    m.tubo((0, 0, z - .02), (0, 0, z + .30), .036, .032, 8, tono=(1.0, .72, .55), caps=(False, False))
    for k in range(1 if malla.BAJO else 4):
        m.torno((0, 0, z + .05 + .05 * k), [(.037, 0), (.046, .008), (.046, .024), (.037, .032)], 8, "cuerda", .85)
    c = z + .37
    hierro = (1.24, 1.26, 1.34)
    m.bloque((0, 0, c), (.42, .185, .19), "piedra", .030, tono=hierro, jit=.004)
    for s in (-1, 1):                                                     # las dos caras de pegar, más anchas
        m.bloque((s * .215, 0, c), (.080, .225, .23), "piedra", .026, tono=por(hierro, .94), jit=.004)
        m.bloque((s * .135, 0, c), (.030, .200, .204), "hierro", .006, tono=1.25)
    for sg in (-1, 1):                                                    # el lazo grabado
        m.viga((-.105, sg * .094, c), (.105, sg * .094, c), .010, .105, reg="talla", bisel=0, tono=(1.9, 1.8, 1.6), oculta=V((0, -sg, 0)), caps=False)
    m.torno((0, 0, c + .09), [(.050, 0), (.050, .022), (.022, .040), (.001, .042)], 8, "hierro", 1.3)
    m.M = M
    return M @ O.en(x, y, giro) @ V((0, 0, c + .1))


@pieza
def fogon(m, x, y):
    """El fuego de las ofrendas, al lado del altar. Devuelve de dónde sale la llama."""
    c = V((x, y, 0))
    for i in range(7):
        a = 2 * math.pi * i / 7
        m.roca(c + V((math.cos(a) * .115, math.sin(a) * .115, .006)), m.r.uniform(.036, .048), .8, m.r.uniform(.55, .80))
    for i in range(4):
        a = .5 + math.pi * i / 4
        m.tubo(c + V((math.cos(a) * .09, math.sin(a) * .09, .02)), c + V((-math.cos(a) * .05, -math.sin(a) * .05, .075)), .017, .014, 5, tono=(.40, .32, .28))
    m.mancha(c + ARRIBA * .02, "hollin", .20, 0, .9)
    return m.M @ (c + ARRIBA * .075)


CERCA = (((-1.92, -.70), (-1.87, -1.14), (-1.68, -1.50), (-1.36, -1.80)), ((-.60, -1.88), (-.18, -1.94), (.30, -1.94), (.66, -1.90)), ((1.46, 1.26), (1.78, .92), (1.94, .50), (1.94, .14)), ((-1.62, .62), (-1.30, 1.02), (-.92, 1.32)))


@pieza
def cerca(m):
    """La cerca de piedras amontonadas: bloques oscuros con el lomo claro, en dos o tres hiladas, abierta delante de la puerta."""
    for q in CERCA:
        for a, b in zip(q, q[1:]):
            a, b = V((*a, 0)), V((*b, 0))
            L, d = (b - a).length, (b - a).normalized()
            g = math.atan2(d.y, d.x)
            for f, (alto, ancho, paso) in enumerate(((.115, .20, .19), (.100, .16, .17))):
                n = max(1, round(L / paso))
                for i in range(n):
                    if f and m.r.random() < .16:
                        continue
                    p = a + d * (L * (i + .5 + .35 * f) / n) + ARRIBA * (.055 + f * .105)
                    t = por((1.04, 1.0, .97), m.r.uniform(.30, .50) if not f else m.r.uniform(.48, .95))
                    m.bloque(p, (L / n * m.r.uniform(.86, 1.05), ancho * m.r.uniform(.85, 1.1), alto), "piedra", .020, g + m.r.uniform(-.16, .16), (m.r.uniform(-.08, .08), m.r.uniform(-.08, .08)), tono=t, jit=.016, sin=("z-",))


@pieza
def alrededor(m):
    """Lo de todos los días: la leña, dos barriles y los yuyos al pie de todo."""
    with puesto(m, giro=GIRO):
        ob.lena(m, (CX - PARED - .20, .62, 0), 0, .46, 5, .032)
        ob.barril(m, (CX + .37, YF - .20, 0), .068, .155)
        ob.barril(m, (CX + .50, YF - .26, 0), .058, .130)
    r = m.r
    for x, y, n in ((-1.50, -1.36, 4), (.10, -1.90, 4), (.95, -1.72, 4), (1.80, -.78, 4), (1.80, .80, 4), (-1.82, .10, 4), (-1.05, 1.10, 4), (.60, 1.60, 4), (-.60, -1.72, 2), (1.25, 1.10, 3)):
        for _ in range(n):
            ob.yuyo(m, (x + r.uniform(-.14, .14), y + r.uniform(-.10, .10), 0), r.uniform(.07, .13), 5)


class puesto:
    """with puesto(m, x, y, z, giro): lo que se arma adentro queda corrido y girado."""

    def __init__(s, m, x=0.0, y=0.0, z=0.0, giro=0.0):
        s.m, s.G = m, O.en(x, y, giro, z)

    def __enter__(s):
        s.M = s.m.M
        s.m.M = s.M @ s.G

    def __exit__(s, *_):
        s.m.M = s.M


@pieza
def mastil(m):
    """El palo de la bandera, atrás. Devuelve de dónde cuelga."""
    p = V((CX - .30, YA + .24, 0))
    O.poste(m, p, p + ARRIBA * 2.86, .026, 1.1, n=7)
    m.torno(p + ARRIBA * 2.85, [(.020, 0), (.036, .02), (.028, .05), (.001, .11)], 8, "hierro", 1.5)
    for z in (.9, 1.3):
        m.viga(p + ARRIBA * z, V((p.x, YA, z)), .030, .030, tono=1.0, bisel=0)
    return m.M @ (p + ARRIBA * 2.62)


# ---------- el daño ----------
@pieza
def agujero(m, y, s, L, an, sem, vigas=4):
    """Un boquete quemado en la paja: lo negro de adentro, el borde de tallos chamuscados y las varas hechas carbón."""
    r = random.Random(sem)
    n = 9 if malla.BAJO else 15
    p = lambda a, b, e: T.sobre(y + a, s + math.copysign(b, s), e)[0]
    nn = T.sobre(y, s)[1]
    q = []
    for i in range(n):
        g = 2 * math.pi * i / n
        k = r.uniform(.72, 1.18)
        q.append((math.cos(g) * L / 2 * k, math.sin(g) * an / 2 * k))
    c = p(0, 0, .105)
    for a, b in zip(q, q[1:] + q[:1]):
        m.cara([c, p(*a, .108), p(*b, .108)], [uvr("hueco", .1, .05)] * 3, nn, (.5, .5, .5))
        A, B = p(*a, .112), p(*b, .112)
        A2, B2 = p(a[0] * 1.35, a[1] * 1.35, .100), p(b[0] * 1.35, b[1] * 1.35, .100)
        u = r.uniform(.1, 3)
        m.cara([A, B, B2, A2], [uvr("centeno", u, .5), uvr("centeno", u + .1, .5), uvr("centeno", u + .1, .4), uvr("centeno", u, .4)], nn, [(.22, .18, .15)] * 2 + [(.66, .55, .45)] * 2)
    for i in range(vigas):
        a = L * ((i + .5) / vigas - .5) * .8
        m.viga(p(a, -an * .52, .120), p(a + r.uniform(-.03, .03), an * .50, .125), .032, .030, arriba=nn, tono=por(CARBON, r.uniform(.8, 1.7)), bisel=0)
    m.viga(p(-L * .5, r.uniform(-.05, .05), .135), p(L * .42, r.uniform(-.05, .05), .140), .030, .028, arriba=nn, tono=por(CARBON, 1.4), bisel=0)


def golpes(m):
    """Dañado: un boquete en el faldón del este y otro en el del oeste, dos escudos en el suelo y paja caída."""
    agujero(m, -.35, .52, .62, .40, 3)
    agujero(m, .55, -.50, .50, .34, 5, 3)
    for x, y, g in ((.80, -1.50, .3), (1.04, -1.24, -.5)):
        Q.rodela(m, (x, y, .045), (g, -.2, 1), R_ESCUDO)
    paja_caida(m, (CX + .95, .0), 7)


def incendio(m):
    """Muy dañado: el techo abierto adelante y atrás, la cumbrera quemada, vigas que asoman y la choza grande agujereada."""
    agujero(m, -1.02, .50, .66, .62, 7, 5)
    agujero(m, .48, .56, .62, .50, 8, 4)
    agujero(m, -.72, -.55, .74, .56, 9, 5)
    for y, a, b in ((-.90, .30, .42), (-.55, -.26, .30), (.30, .22, .36), (.62, -.10, .30)):
        p = T.sobre(y, .3 * math.copysign(1, a), .05)[0]
        m.viga(p, p + V((a, .06, b)), .045, .045, tono=por(CARBON, m.r.uniform(.9, 1.7)), bisel=0)
    for a, b in (((CX + .10, YF - .42, .03), (CX + .62, YF - .16, .52)), ((CX - .66, YF - .30, .02), (CX - .34, YF - .10, .70)), ((CX + .72, .10, .02), (CX + 1.02, .42, .40))):
        m.viga(a, b, .060, .060, tono=por(CARBON, 1.3), bisel=0)
    paja_caida(m, (CX + .30, YF - .34), 8)


def paja_caida(m, c, n):
    for _ in range(n):
        p = V((c[0] + m.r.uniform(-.24, .24), c[1] + m.r.uniform(-.14, .14), .02))
        a = m.r.uniform(0, 3.1)
        e = V((math.cos(a), math.sin(a), 0)) * m.r.uniform(.06, .12)
        m.viga(p - e, p + e + ARRIBA * m.r.uniform(0, .05), .07, .022, reg="centeno", bisel=0, tono=por(VIEJO, m.r.uniform(.45, 1.0)))


_poner = mapa.poner


def _sin_lo_roto(grupos, *a, **k):
    """Lo del daño no entra en el mapa propio: ahí le haría sombra a la casa sana. Lleva la oclusión por vértice, como toda pieza chica."""
    _poner([([m for m in mallas if m.paneles], e) for mallas, e in grupos], *a, **k)
    for mallas, _ in grupos:
        for m in mallas:
            m.UV2 = getattr(m, "UV2", [(8 / 1024, 1 - 8 / 1024)] * len(m.P))


mapa.poner = _sin_lo_roto
LUGARES = {}          # lo que Godot agrega, para la escena: lo deja armar()


def armar():
    m, suelta, golpe, fuego = Malla(4401), Malla(4402), Malla(4403), Malla(4404)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    m.madera = ROBLE
    with puesto(m, giro=GIRO):
        frente(m)
        costados(m); van("paredes")
        techo_paja(m); van("paja")
        varas(m); van("varas")
        sogas(m); van("sogas")
        puntas(m); van("puntas")
        for x in (CX - PARED - .03, CX + PARED + .03):
            pilar(m, x)
        tijera(m, T.y0, -1)
        tijera(m, T.y1, 1); van("pilares y tijeras")
        chivo(m, (CX, YF - .055, 1.10), .235)
        chivo(m, (CX - .36, YF - .040, .98), .105)
        chivo(m, (CX + .36, YF - .040, .98), .105); van("chivos")
        LUGARES["Hogar"] = m.M @ V((CX + .02, YF + .10, .10))
        LUGARES["Humo"] = m.M @ V((CX, -.12, T.zc(-.12) + .16))
        for y in ESCUDOS[1:]:
            escudo(m, y, -1)
        for y in ESCUDOS[2:]:
            escudo(m, y, 1)
        escudo(m, ESCUDOS[0], -1); van("escudos")
        choza(m, 1.46, -.62, .84, .98, .92, sem=2.0)
        choza(m, 1.45, .28, .82, .90, .80, puerta=False, claro=False, sem=3.0)
        choza(m, -1.26, -.52, .92, 1.02, .90, sem=4.0); van("chozas")
        martillo(m, -.52, -1.72, 8); van("martillo")
        LUGARES["Ofrenda"] = fogon(m, -.10, -1.78)
        LUGARES["bandera"] = mastil(m); van("fogón y mástil")
    cerca(m); van("cerca")
    alrededor(m); van("alrededor")
    with puesto(suelta, giro=GIRO):
        for y in ESCUDOS[:2]:
            escudo(suelta, y, 1)
    with puesto(golpe, giro=GIRO):
        golpes(golpe)
    with puesto(fuego, giro=GIRO):
        incendio(fuego)
        for k, (y, s) in enumerate(((-1.0, .5), (.45, .55), (-.7, -.5))):
            LUGARES[f"fuego_{k + 1}"] = fuego.M @ T.sobre(y, s, .05)[0]
    print("  " + ", ".join(cuenta), flush=True)
    for q in (m, suelta, golpe, fuego):
        O.cerrar(q, 8, .010, rayos=32)
    golpe.paneles = fuego.paneles = []
    return {"sede": m, "sano_escudos": suelta, "dano1_golpes": golpe, "dano2_incendio": fuego}


def bandera():
    S.bandera(.66, .42).objeto("bandera", "normando_viento").location = LUGARES["bandera"] + V((.024, 0, 0))


if __name__ == "__main__":
    import sede_obra
    # la bandera cae con su palo; las llamas se apagan apenas se mueve lo suyo
    sede_obra.PRENDIDOS = lambda: {"bandera": (LUGARES["bandera"], True), "Hogar": (LUGARES["Hogar"], False)}
    taller.sacar("vikinga_sede", armar, (1024, 1024), 8, extras=bandera, salida=etnia.carpeta(D), huella=(4, 4), obras=taller.con_obra({"sede": sede_obra}, sys.modules[__name__], Q, S, C, O, ob))
    taller.anotar("edificios/edificio1_4.tscn", {k: v for k, v in LUGARES.items() if k != "bandera" and not k.startswith("fuego_")})
