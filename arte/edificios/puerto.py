"""El puerto de 3x3 celdas, de todas las naciones: una U de muelle claro sobre el agua, la torre redonda en el medio y dos braseros en la boca.

El lugar y la medida de cada parte salen de HARBOR S (I_FIRM.RES) y el carácter, de la lámina de la enciclopedia: muelle alto y macizo con arcos
por donde pasa el agua, torre en dos cuerpos con puertas de arco y columnas adosadas, y un aro oscuro, el que en el mapa es del reino, en cada piso.
Es un solo modelo que mira al sur: los otros tres son giros (edificio3d.gd), así que nada depende de para dónde se lo mira.

El juego pone el origen 0,12 por encima del agua (Mapa3D.AGUA + 0,12): el agua está en AGUA y todo baja hasta PIE, que con menos se ve cortado en
las playas de agua clara. Atrás, la costa llega casi siempre
a 0 o 0,2, pero en una de cada diez pasa de 0,29 y como mucho 0,45: el muelle va a 0,30, y los cubos de atrás y los postes, más altos.
Entre el muelle y la torre no hay piso: se tiene que ver el agua. Nada cruza la boca ni sale de la huella al sur, que por ahí entran los barcos.

Cada parte es una función con la malla primero, y su piedra, su madera y su tono como parámetros: la variante de una etnia cambia eso y no el
edificio. Los puntos se dan como en la ficha, con S(este, sur, alto). Semillas 1260 a 1269. La obra y el derrumbe, en puerto_obra.py. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).parents[1] / "normandos"), str(pathlib.Path(__file__).parent)]
import malla  # noqa: E402
import obra as O  # noqa: E402
import objetos as ob  # noqa: E402
import taller  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, uvr  # noqa: E402
from mathutils import Matrix  # noqa: E402


def S(x, z, h=0.0):
    """Un punto con las medidas de la ficha: al este, al sur y alto."""
    return V((x, -z, h))


ESTE, SUR = V((1, 0, 0)), V((0, -1, 0))

# ---------- lugares ----------
AGUA, PIE = -.12, -.85
MUELLE = .30                                  # el alto del piso del muelle
LADO, FONDO, BOCA = 1.235, -1.075, 1.085      # el medio de los dos muelles largos, del de atrás y de la línea de los fuegos
ANCHO = .27                                   # del muelle
HILADAS = (-.24, -.07, .10, .255)             # las tres hiladas del muelle: la de abajo, casi toda en el agua
CUBO, CUBO_ATRAS, CUBO_BOCA = .39, .47, .43   # el lado de los cubos de las esquinas y sus dos altos
FUEGO, PILAR, ALTO_PILAR = .675, .37, .50     # dónde van los pilares del fuego, su lado y su alto
POSTE = .385                                  # los postes de tierra
TORRE = S(0, .07)
R1, R2, LADOS1, LADOS2 = .435, .335, 12, 10   # los dos cuerpos: del medio a la cara, y en cuántos paños
TALUD = .10                                   # cuánto más ancho es el de abajo en el pie
Z1, Z2, Z3 = .055, .61, 1.07                  # el pie del primer cuerpo, el primer aro y el segundo

# ---------- materiales ----------
CLARA = (1.58, 1.48, 1.29)                    # la piedra del muelle: lo más claro
PARDA = (.60, .50, .45)                       # el cuerpo de la torre
FILETE = (1.02, .93, .82)                     # sus columnas y sus arcos
TAPA = (1.16, 1.13, 1.07)
MADERA = (1.06, .88, .70)
VIEJA = (.62, .54, .48)


# ---------- piedra ----------
def arco(m, o, d, x, z, r, gr, sale, hondo, piedras=5, tono=FILETE):
    """La vuelta de dovelas de un arco de medio punto. (x, z) = su centro en la pared; r = el radio del hueco; gr = lo que mide cada piedra."""
    n = d.cross(ARRIBA)
    k = 3 if malla.BAJO else piedras
    for i in range(k):
        a = math.pi * (i + .5) / k
        fuera = -d * math.cos(a) + ARRIBA * math.sin(a)
        B = Matrix((d * math.sin(a) + ARRIBA * math.cos(a), -n, fuera)).transposed().to_4x4()
        c = o + d * x + ARRIBA * z + fuera * (r + gr / 2) + n * (sale - hondo) / 2
        m.bloque(c, (math.pi * (r + gr / 2) / k * (1.12 if malla.BAJO else .98), sale + hondo, gr), "sillar", .008, base=B, jit=.002, tono=por(tono, m.r.uniform(.90, 1.08)), sin=("y+",))


@pieza
def pared(m, o, d, L, hiladas=HILADAS, tono=CLARA, huecos=(), ancho=(.22, .46), prof=.038, tosca=.75):
    """Una cara derecha de bloques sueltos, de o hacia d (mirándola de frente, de izquierda a derecha), con su relleno oscuro detrás y el cimiento
    hasta PIE. huecos = [(medio, radio, arranque)]: arcos por donde pasa el agua; las piedras se cortan justo contra ellos."""
    n = d.cross(ARRIBA)
    tapa = lambda h: (h[0] - h[1], h[0] + h[1])
    alto, dentro = hiladas[-1], n * -.022
    xs = sorted({0.0, L} | {q for h in huecos for q in tapa(h)})
    for a, b in zip(xs, xs[1:]):              # el relleno: lo que asoma por las juntas, y lo que se adivina debajo del agua
        h = next((h for h in huecos if abs((a + b) / 2 - h[0]) < h[1]), None)
        z0 = h[2] + h[1] if h else PIE
        m.cara([o + d * p + dentro + ARRIBA * z for p, z in ((a, z0), (b, z0), (b, alto), (a, alto))],
               [uvr("mampo", .3 + p, min(.84, alto - z + .01)) for p, z in ((a, z0), (b, z0), (b, alto), (a, alto))], n, por(tono, .54))
    for fila, (z0, z1) in enumerate(zip(hiladas, hiladas[1:])):
        cortes = []
        for x, r, z in huecos:
            if z1 > z + r + .045:             # esta hilada pasa por arriba del arco
                continue
            cortes.append((x - r - (.045 if z1 > z else .004), x + r + (.045 if z1 > z else .004)))
        libres, x = [], 0.0
        for a, b in sorted(cortes):
            libres.append((x, a))
            x = b
        libres.append((x, L))
        for a, b in libres:
            if b - a < .03:
                continue
            k = max(1, round((b - a) / m.r.uniform(*ancho)))
            q = [a] + [a + (b - a) * (i + (.20 if fila % 2 else -.20) + m.r.uniform(-.09, .09)) / k for i in range(1, k)] + [b]      # trabadas
            for p0, p1 in zip(q, q[1:]):
                m.laja(o + d * (p0 + p1) / 2 + ARRIBA * (z0 + z1) / 2, d, ARRIBA, n, p1 - p0 - .010, z1 - z0 - .010, prof * m.r.uniform(.8, 1.3), por(tono, m.r.uniform(.90, 1.04)), tosca)


@pieza
def tapas(m, a, b, n, ancho=ANCHO, z=MUELLE, tono=CLARA, largo=(.30, .46)):
    """Las losas de arriba del muelle, gastadas de tanto pisarlas: unas cruzan todo el ancho y otras son dos. De a hacia b, por el medio."""
    L, d = (b - a).length, (b - a).normalized()
    p = lambda x, c: a + d * x + n * (ancho * c) + ARRIBA * (z - .040)
    m.cara([p(0, -.48), p(L, -.48), p(L, .48), p(0, .48)], [uvr("mampo", .4 + x, .3 + c) for x, c in ((0, 0), (L, 0), (L, ancho), (0, ancho))], ARRIBA, por(tono, .80))      # lo que asoma por las juntas
    k = max(1, round(L / (sum(largo) / 2)))
    q = [0] + [L * (i + m.r.uniform(-.22, .22)) / k for i in range(1, k)] + [L]
    for x0, x1 in zip(q, q[1:]):
        c = m.r.uniform(.40, .60)
        for e, f in ((0, c), (c, 1)) if m.r.random() < .3 else ((0, 1),):
            w = ancho + .07
            arr = (ARRIBA + n * m.r.uniform(-.022, .022) + d * m.r.uniform(-.022, .022)).normalized()
            eje = (d - arr * d.dot(arr)).normalized()
            m.laja(a + d * (x0 + x1) / 2 + n * w * ((e + f) / 2 - .5) + ARRIBA * (z - .038), eje, arr.cross(eje), arr, x1 - x0 + .004, w * (f - e) + .002, .040 * m.r.uniform(.92, 1.12), por(tono, m.r.uniform(1.02, 1.12)), .35)


@pieza
def ojo_de_agua(m, o, d, x, r, z, hondo, tono=CLARA):
    """Un arco del muelle, de lado a lado: las dovelas de afuera y de adentro, y las dos paredes y el techo del paso."""
    n = d.cross(ARRIBA)
    for s in (0, 1):
        q, e = (o, d) if s == 0 else (o + d * (2 * x) - n * hondo, -d)
        arco(m, q, e, x, z, r, .047, .030, .10, 5, por(tono, .97))
    p = lambda a, c, h: o + d * (x + a) - n * c + ARRIBA * h
    t = [por(tono, .52), por(tono, .36), por(tono, .36), por(tono, .52)]
    for s in (-1, 1):
        m.cara([p(s * r, 0, PIE), p(s * r, hondo, PIE), p(s * r, hondo, z + r), p(s * r, 0, z + r)], [uvr("mampo", .5 + a, b) for a, b in ((0, .6), (hondo, .6), (hondo, .02), (0, .02))], -d * s, por(tono, .45))
    m.cara([p(-r, 0, z + r), p(r, 0, z + r), p(r, hondo, z + r), p(-r, hondo, z + r)], [uvr("mampo", .5 + a, b) for a, b in ((0, 0.02), (2 * r, .02), (2 * r, .02 + hondo), (0, .02 + hondo))], -ARRIBA, t)


@pieza
def cubo(m, x, z, lado, alto, tono=CLARA, hueco=.17):
    """El remate cuadrado de una esquina, de sillares trabados, con el hueco de arriba del dibujo. Las hiladas del muelle siguen en él."""
    M = m.M
    m.M = M @ Matrix.Translation(S(x, z))
    hil = [*HILADAS[:-1], HILADAS[-1] + .02, alto - .05]
    for o, d, L in O.lados(lado, lado):
        pared(m, o, d, L, hil, tono, ancho=(.17, .24), prof=.034, tosca=.6)
    m.cara([V((a * lado * .45, b * lado * .45, alto - .055)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("mampo", .4 + .3 * a, .3 + .2 * b) for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1))], ARRIBA, por(tono, .50))
    f = (lado + .06 - hueco) / 2               # el reborde: cuatro losas gruesas en rueda, y lo de adentro queda en sombra
    for k in range(4):
        d = Matrix.Rotation(math.pi / 2 * k, 3, "Z") @ ESTE
        n = d.cross(ARRIBA)
        m.laja(n * (hueco + f) / 2 - d * f / 2 + ARRIBA * (alto - .048), d, ARRIBA.cross(d), ARRIBA, hueco + f - .008, f - .006, .055 * m.r.uniform(.9, 1.12), por(tono, m.r.uniform(.98, 1.08)), .5)
        m.cara([n * hueco / 2 + d * s * hueco / 2 + ARRIBA * h for s, h in ((-1, alto - .055), (1, alto - .055), (1, alto - .004), (-1, alto - .004))], [uvr("mampo", .3 + a * hueco, .3 - b) for a, b in ((0, 0), (1, 0), (1, .05), (0, .05))], -n, por(tono, .55))
    m.M = M


# ---------- el muelle ----------
@pieza
def muelle(m, tono=CLARA, arcos=4):
    """La U: dos muelles largos con sus arcos, el de atrás, los dos tramos cortos de la boca y los cubos de las esquinas."""
    z0, z1, a = FONDO - .10, BOCA - CUBO / 2 + .02, ANCHO / 2
    L = z1 - z0
    ojos = [((i + .5) * (L - .16) / arcos + .12, .092, -.035) for i in range(arcos)]
    for s in (-1, 1):
        x = s * LADO
        afuera = (S(x + s * a, z1), -SUR) if s > 0 else (S(x + s * a, z0), SUR)
        adentro = (S(x - s * a, z0), SUR) if s > 0 else (S(x - s * a, z1), -SUR)
        desde = lambda q, inv: [((L - e) if inv else e, r, z) for e, r, z in q]
        pared(m, *afuera, L, huecos=desde(ojos, s > 0), tono=tono)
        pared(m, *adentro, L, huecos=desde(ojos, s < 0), tono=tono)
        for e, r, z in ojos:
            ojo_de_agua(m, afuera[0], afuera[1], L - e if s > 0 else e, r, z, ANCHO, tono)
        tapas(m, S(x, z0 + .05), S(x, z1), ESTE, tono=tono)
        for e, _, _ in ojos:                  # por dónde chorrea
            m.mancha(S(x + s * (a + .03), z0 + e, .26), "chorro", .06, .30, .5)
        # el tramo corto entre el cubo y el pilar del fuego
        x0, x1 = LADO - CUBO / 2 - .02, FUEGO + PILAR / 2 - .02
        for sg in (-1, 1):
            o, d = (S(min(s * x0, s * x1), BOCA + a * .8), ESTE) if sg > 0 else (S(max(s * x0, s * x1), BOCA - a * .8), -ESTE)
            pared(m, o, d, x0 - x1, tono=tono)
        tapas(m, S(min(s * x0, s * x1), BOCA), S(max(s * x0, s * x1), BOCA), SUR, ANCHO * .8, tono=tono)
        cubo(m, s * LADO, FONDO - .055, CUBO, CUBO_ATRAS, tono)
        cubo(m, s * LADO, BOCA, CUBO, CUBO_BOCA, tono)
    x = LADO - CUBO / 2 + .02
    pared(m, S(-x, FONDO + a), ESTE, 2 * x, tono=tono)
    pared(m, S(x, FONDO - a), -ESTE, 2 * x, tono=tono)
    tapas(m, S(-x, FONDO), S(x, FONDO), SUR, tono=tono)


@pieza
def rampa(m, tono=MADERA):
    """La entrada por tierra: tablas que bajan del muelle a la playa entre los dos postes. Donde la costa es más alta, el suelo la tapa."""
    a, b, w = S(0, FONDO - ANCHO / 2 - .01, MUELLE + .004), S(0, -1.585, -.05), POSTE - .11
    e = (b - a).normalized()
    n = ESTE.cross(e)
    for s in (-1, 1):
        m.viga(a + ESTE * s * (w - .04) - n * .030, b + ESTE * s * (w - .04) - n * .030, .045, .05, arriba=n, tono=por(tono, .8))
    k = 7
    for i in range(k):
        p = a.lerp(b, (i + .5) / k) + n * m.r.uniform(-.003, .005)
        g = m.r.uniform(-.018, .018)
        m.tabla(p - ESTE * w * m.r.uniform(.96, 1.05) - e * g, p + ESTE * w * m.r.uniform(.96, 1.05) + e * g, (b - a).length / k - .006, .024, n, por(tono, m.r.uniform(.85, 1.1)))


@pieza
def postes_de_tierra(m, w=.165, alto=.60, tono=.86):
    """Los dos postes del reino que marcan el paso: cuadrados y gruesos, con su tapa de tablas y un aro de hierro."""
    for s in (-1, 1):
        p = S(s * POSTE, FONDO - .035)
        g = m.r.uniform(-.05, .05)
        d = V((math.cos(g), math.sin(g), 0))
        m.viga(p + ARRIBA * (MUELLE - .03), p + d * s * .006 + ARRIBA * alto, w, w, arriba=d.cross(ARRIBA), bisel=.10, tono=tono, x=1.0, caps=False)
        for q in (-1, 1):
            m.tabla(p + d.cross(ARRIBA) * q * w * .27 - d * (w / 2 + .018) + ARRIBA * (alto + .010), p + d.cross(ARRIBA) * q * w * .27 + d * (w / 2 + .018) + ARRIBA * (alto + .010), w * .56, .024, ARRIBA, tono, x=1.0, fila=0)
        r = w / 2 + .006
        for k in range(4):
            e = Matrix.Rotation(math.pi / 2 * k + g, 3, "Z") @ ESTE
            m.viga(p + e.cross(ARRIBA) * r - e * r + ARRIBA * (alto - .10), p + e.cross(ARRIBA) * r + e * r + ARRIBA * (alto - .10), .010, .030, reg="hierro", bisel=0, tono=1.0, caps=False)


# ---------- los fuegos ----------
def _lena(m, c, r):
    """La leña cruzada y las brasas apagadas: el fuego lo pone la escena."""
    for i in range(4):
        a = i * 1.35 + .3
        d = V((math.cos(a), math.sin(a), 0))
        m.tubo(c - d * r * .75 + ARRIBA * (.0 + .012 * i), c + d * r * .80 + ARRIBA * (.045 + .016 * i), .024, .020, 6, tono=m.r.uniform(.28, .5))


@pieza
def brasero(m, x, z, h, r=.158, tono=1.0):
    """La canasta de hierro de la lámina: una copa sobre tres patas, con sus púas alrededor. Devuelve de dónde sale la llama."""
    c = S(x, z, h)
    m.torno(c, [(r * .30, .045), (r * .70, .065), (r * .98, .115), (r * 1.05, .165), (r * .96, .165), (r * .84, .118), (.001, .105)] if not malla.BAJO else [(r * .35, .045), (r * .95, .105), (r * 1.05, .165), (r * .90, .150), (.001, .110)], 14, "hierro", tono)
    k = 6 if malla.BAJO else 9
    for i in range(k):
        a = 2 * math.pi * (i + .5) / k
        d = V((math.cos(a), math.sin(a), 0))
        m.viga(c + d * r * .72 + ARRIBA * .05, c + d * r * 1.16 + ARRIBA * .225, .020, .012, arriba=d, reg="hierro", bisel=0, tono=tono * 1.1, afinar=.6, caps=False)
    m.torno(c + ARRIBA * .180, [(r * 1.06, 0), (r * 1.15, .008), (r * 1.15, .026), (r * 1.06, .034)], 14, "hierro", tono * 1.25)
    for i in range(3):
        a = 2 * math.pi * i / 3 + .5
        d = V((math.cos(a), math.sin(a), 0))
        m.viga(c + d * r * .9 - ARRIBA * .01, c + d * r * .4 + ARRIBA * .07, .022, .022, reg="hierro", bisel=0, tono=tono, caps=False)
    _lena(m, c + ARRIBA * .125, r)
    m.mancha(c + ARRIBA * .02, "hollin", .26, .2, .8)
    return c + ARRIBA * .150


@pieza
def pilar_del_fuego(m, x, z, lado=PILAR, alto=ALTO_PILAR, tono=CLARA, borde=.86):
    """El pilar macizo de la boca, con el marco del reino arriba y el brasero adentro."""
    M = m.M
    m.M = M @ Matrix.Translation(S(x, z))
    for o, d, L in O.lados(lado, lado):
        pared(m, o, d, L, (*HILADAS[:-1], .27, alto - .085), tono, ancho=(.16, .24), prof=.032, tosca=.6)
    m.cara([V((a * lado / 2, b * lado / 2, alto - .045)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("mampo", .4 + .3 * a, .3 + .2 * b) for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1))], ARRIBA, por(tono, .42))
    w, r = .074, lado / 2 - .010
    for k in range(4):                        # el marco: cuatro vigas pintadas, una apoyada contra la otra
        d = Matrix.Rotation(math.pi / 2 * k, 3, "Z") @ ESTE
        n = d.cross(ARRIBA)
        q = n * r + ARRIBA * (alto - .040 + m.r.uniform(-.004, .004))
        t = borde * m.r.uniform(.94, 1.06)
        a = q - d * (r + w * .55)
        m.viga(a, q + d * (r - w * .52), w, .090, tono=t, x=1.0, bisel=.14, caps=False)
        m.cara([a + n * e * w * .46 + ARRIBA * h * .042 for e, h in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("viga", .3 + e, .02 + h) for e, h in ((0, 0), (.07, 0), (.07, .09), (0, .09))], -d, (t * .9,) * 3, x=1.0)
    m.M = M
    return brasero(m, x, z, alto - .045)


# ---------- la torre ----------
def panos(r, k):
    """Los k paños de un cuerpo redondo, en orden: esquina, dirección, largo y hacia afuera. El primero mira al sur."""
    L = 2 * r * math.tan(math.pi / k)
    for i in range(k):
        a = -math.pi / 2 + 2 * math.pi * i / k
        n = V((math.cos(a), math.sin(a), 0))
        d = V((-n.y, n.x, 0))
        yield i, TORRE + n * r - d * L / 2, d, L, n


@pieza
def pie_de_la_torre(m, tono=PARDA, r=R1 * (1 + TALUD) + .030):
    """Los bloques donde rompe el agua: grandes, toscos y sin salir casi nada, para no comerse el agua."""
    for i, o, d, L, n in panos(r, LADOS1):
        m.cara([o + d * a - n * .02 + ARRIBA * z for a, z in ((0, PIE), (L, PIE), (L, Z1), (0, Z1))], [uvr("mampo", i * L + a, .03 + b) for a, b in ((0, .55), (L, .55), (L, 0), (0, 0))], n, por(tono, .5))
        for z0, z1 in ((-.24, -.06), (-.06, Z1)):
            c = m.r.uniform(-.03, .03)
            m.laja(o + d * (L / 2 + c) + ARRIBA * (z0 + z1) / 2, d, ARRIBA, n, L * m.r.uniform(.94, 1.02), z1 - z0 - .008, .036 * m.r.uniform(.8, 1.3), por(tono, m.r.uniform(1.2, 1.5)), .8)
        m.cara([o + d * a + n * b + ARRIBA * Z1 for a, b in ((0, .02), (L, .02), (L, -.09), (0, -.09))], [uvr("mampo", a, .1 + b) for a, b in ((0, .1), (L, .1), (L, 0), (0, 0))], ARRIBA, por(tono, 1.2))


@pieza
def cuerpo(m, r, k, z0, z1, puerta, columna, tono=PARDA, filete=FILETE, reg="sillar"):
    """Un cuerpo de la torre: en cada paño un arco hondo, y una columna adosada en cada quiebre. puerta = (medio ancho, arranque del arco)."""
    w, za = puerta
    for i, o, d, L, n in panos(r, k):
        m.muro(o + ARRIBA * z0, d, L, z1 - z0, reg, [(L / 2 - w, .012, 2 * w, za + w - z0 - .012)], paso=.24, fondo=.075, u0=i * L, v0=(z0 - z1) % 1.0, tono=por(tono, m.r.uniform(.94, 1.06)))
        arco(m, o, d, L / 2, za, w, .036, .026, .05, 5, filete)
        m.mancha(o + d * L * .5 + n * .01 + ARRIBA * (z1 - .02), "chorro", .05, .28, .7)
        # la columna, con su base y su capitel
        c = o + n * .004
        t = por(filete, m.r.uniform(.88, 1.08))
        h = za + w * .55 - z0
        if malla.BAJO:
            m.torno(c + ARRIBA * z0, [(columna * 1.1, 0), (columna * .92, h)], 9, "piedra", t)
        else:
            m.torno(c + ARRIBA * z0, [(columna * 1.45, 0), (columna * 1.45, .018), (columna * 1.05, .034), (columna, .05), (columna * .90, h - .012), (columna * 1.12, h)], 9, "piedra", t)
        m.bloque(c + ARRIBA * (z0 + h + .016), (columna * 2.9, columna * 2.9, .034), "sillar", .006, math.atan2(n.y, n.x) - math.pi / k, tono=por(t, 1.06), jit=.002)


@pieza
def cornisa(m, r, k, z, sale=.05, alto=.05, tono=FILETE):
    """La hilada que sale y sostiene el aro."""
    for i, o, d, L, n in panos(r + sale, k):
        m.bloque(o + d * L / 2 - n * .045 + ARRIBA * (z - alto / 2), (L * .985, .10, alto * m.r.uniform(.94, 1.06)), "sillar", .010, math.atan2(d.y, d.x), jit=.003, tono=por(tono, m.r.uniform(.86, 1.02)), sin=("y+",))


@pieza
def aro(m, r0, r1, z, tablas, tono=.84, cae=.035, canto=.055):
    """El aro del reino: tablas cortas y pintadas en rueda, que caen un poco hacia afuera, y el canto de vigas que las ajusta."""
    for i in range(tablas):
        a = 2 * math.pi * (i + .5) / tablas + m.r.uniform(-.01, .01)
        n = V((math.cos(a), math.sin(a), 0))
        e = m.r.uniform(.000, .007)
        rf = r1 + m.r.uniform(-.004, .008)
        # de afuera el paso es más ancho que de adentro: las tablas montan un poco
        m.tabla(TORRE + n * r0 + ARRIBA * (z + cae + e), TORRE + n * rf + ARRIBA * (z + e), 2 * math.pi * r1 / tablas * m.r.uniform(.96, 1.01), .020, ARRIBA, tono * m.r.uniform(.92, 1.10), fila=m.r.choice((0, 2)), x=1.0)
    k = max(8, round(tablas / 2))
    for i in range(k):
        p = [TORRE + V((math.cos(q), math.sin(q), 0)) * (r1 - .012) for q in (2 * math.pi * (i - .02) / k, 2 * math.pi * (i + 1.02) / k)]
        m.viga(p[0] + ARRIBA * (z - canto * .55), p[1] + ARRIBA * (z - canto * .55), .032, canto * m.r.uniform(.9, 1.1), tono=tono * m.r.uniform(.9, 1.08), x=1.0, bisel=.15, caps=False)


@pieza
def piso_de_arriba(m, r, z, tono=TAPA, reg="piedra"):
    """El disco claro: losas en rueda, gastadas, con la trampa por donde se sube."""
    for r0, r1, k, fase in ((.0, r * .46, 1, 0), (r * .46, r, 9, .2)):
        nu = 1 if malla.BAJO else 2
        for i in range(k):
            t = por(tono, m.r.uniform(.90, 1.05))
            e = m.r.uniform(0, .008)
            if k == 1:
                q = 9
                m.cara([TORRE + V((math.cos(6.2832 * j / q + .2), math.sin(6.2832 * j / q + .2), 0)) * (r1 - .004) + ARRIBA * (z + .004) for j in range(q)], [uvr(reg, .5 + .15 * math.cos(6.2832 * j / q), .10 + .08 * math.sin(6.2832 * j / q)) for j in range(q)], ARRIBA, t)
                continue
            a0, a1 = 6.2832 * i / k + fase + .008, 6.2832 * (i + 1) / k + fase - .008
            u = m.r.uniform(.1, 1.8)
            p = lambda s, w, h: TORRE + V((math.cos(a0 + (a1 - a0) * s), math.sin(a0 + (a1 - a0) * s), 0)) * w + ARRIBA * (z + e + h)
            m.grilla(lambda a, b: (p(a / nu, r0 + .004 + (r1 - r0 - .004) * b, 0), uvr(reg, u + .2 * a / nu, .02 + .17 * b), t), nu, 1, hacia=ARRIBA)
            m.grilla(lambda a, b: (p(a / nu, r1, -.05 * b), uvr(reg, u + .2 * a / nu, .02 + .05 * b), por(t, .8)), nu, 1, hacia=lambda q: q - TORRE - ARRIBA * (q.z))
    m.cara([TORRE + V((math.cos(6.2832 * j / 12), math.sin(6.2832 * j / 12), 0)) * (r - .01) + ARRIBA * (z - .010) for j in range(12)], [uvr("mampo", .5 + .3 * math.cos(6.2832 * j / 12), .4 + .3 * math.sin(6.2832 * j / 12)) for j in range(12)], ARRIBA, por(tono, .55))


@pieza
def torre(m, muro=PARDA, filete=FILETE, tapa=TAPA, pintura=.84):
    """La torre redonda: el pie en el agua, dos cuerpos de arcos y, en cada uno, su aro del reino."""
    pie_de_la_torre(m, muro)
    desde, sucio = len(m.P), len(m.manchas)
    cuerpo(m, R1, LADOS1, Z1, Z2 - .04, (.068, .345), .031, muro, filete)

    def talud(p):
        e = 1 + TALUD * max(0, 1 - (p.z - Z1) / (Z2 - Z1))
        return V((TORRE.x + (p.x - TORRE.x) * e, TORRE.y + (p.y - TORRE.y) * e, p.z))
    m.P[desde:] = [talud(p) for p in m.P[desde:]]
    m.manchas[sucio:] = [(talud(p), *q) for p, *q in m.manchas[sucio:]]
    cornisa(m, R1, LADOS1, Z2 - .012, .035, .055, filete)
    aro(m, R1 - .020, R1 + .062, Z2 + .004, 34, pintura, cae=.022)
    m.cara([TORRE + V((math.cos(6.2832 * j / 12), math.sin(6.2832 * j / 12), 0)) * R1 + ARRIBA * (Z2 + .012) for j in range(12)], [uvr("mampo", .5 + .4 * math.cos(6.2832 * j / 12), .4 + .4 * math.sin(6.2832 * j / 12)) for j in range(12)], ARRIBA, por(muro, .7))
    cuerpo(m, R2, LADOS2, Z2 + .010, Z3 - .03, (.056, .855), .026, muro, filete)
    cornisa(m, R2, LADOS2, Z3 - .012, .025, .05, filete)
    aro(m, R2 - .040, R2 + .045, Z3 + .004, 26, pintura, cae=.022, canto=.050)
    piso_de_arriba(m, R2 - .034, Z3 + .034, tapa)


# ---------- lo de todos los días ----------
def _bolardo(m, x, z, alto=.125, r=.030, soga=True):
    """El poste donde amarran, con la soga dada vuelta."""
    p = S(x, z, MUELLE - .03)
    O.poste(m, p, p + ARRIBA * alto, r, .62, n=8, segs=1)
    if soga:
        O.atadura(m, p + ARRIBA * .055, r * 1.02)
    return p + ARRIBA * .075


def _rollo(m, x, z, r=.060):
    """Un rollo de soga en el piso."""
    for i in range(1 if malla.BAJO else 3):
        m.torno(S(x, z, MUELLE + .006 + .016 * i), [(r, .000), (r * 1.03, .009), (r * .92, .019), (r * .66, .019), (r * .55, .009), (r * .58, 0)], 12, "cuerda", m.r.uniform(.8, 1.05))


def _soga(m, a, b, cae=.05, r=.0075):
    """Una amarra floja entre dos puntos."""
    k = 3 if malla.BAJO else 7
    q = [a.lerp(b, i / k) - ARRIBA * cae * math.sin(math.pi * i / k) for i in range(k + 1)]
    for p0, p1 in zip(q, q[1:]):
        m.tubo(p0, p1, r, r, 5, "cuerda", 1.0, caps=(False, False))


@pieza
def bote(m, x, z, giro, largo=.50, manga=.19, tono=(.98, .76, .56)):
    """El bote de remos que espera entre el muelle y la torre: dice que ahí hay agua. Cada traca es una tabla. Devuelve la punta de la proa."""
    M = m.M
    m.M = M @ Matrix.Translation(S(x, z, AGUA)) @ Matrix.Rotation(math.radians(giro), 4, "Z")
    k, tracas = (4, 2) if malla.BAJO else (8, 4)
    medio = lambda t: manga / 2 * max(.0, 1 - abs(2 * t - 1) ** 2.4) ** .75       # lo ancho en la borda
    borda = lambda t: .062 + .060 * abs(2 * t - 1) ** 2.2
    quilla = lambda t: -.045 + .060 * abs(2 * t - 1) ** 4

    def casco(t, h, e=0.0):
        """t = de popa a proa; h = de la quilla a la borda."""
        w = medio(t) * math.sin(h * math.pi / 2) ** .62
        return V((0, largo * (.5 - t), quilla(t) + (borda(t) - quilla(t)) * h)), max(0, w - e)
    for s in (-1, 1):
        for j in range(tracas):
            h0, h1 = j / tracas, (j + 1) / tracas + (0 if j == tracas - 1 else .03)
            c, fila = por(tono, m.r.uniform(.82, 1.12)), m.r.randrange(4) * .143 + .012
            for e, sg, osc in ((0, 1, 1.0), (.010, -1, .80)):
                def f(i, q, h0=h0, h1=h1, e=e, osc=osc, fila=fila, c=c):
                    p, w = casco(i / k, (h0, h1)[q], e)
                    return p + V((s * (w + (.004 if q == 0 and e == 0 else 0)), 0, 0)), uvr("tablon", .3 + largo * i / k, fila + .11 * q), por(c, osc)
                m.grilla(f, k, 1, hacia=V((s * sg, 0, .25 * -sg)))
        for i in range(k):                     # la regala
            p, w = casco(i / k, 1)
            q, w1 = casco((i + 1) / k, 1)
            m.viga(p + V((s * w, 0, .003)), q + V((s * w1, 0, .003)), .016, .014, tono=por(tono, 1.25), bisel=0, caps=False)
    m.cara([V((sx * medio(t) * .80, largo * (.5 - t), -.004 + .02 * abs(2 * t - 1) ** 3)) for t, sx in ((.12, -1), (.5, -1), (.88, -1), (.88, 1), (.5, 1), (.12, 1))], [uvr("tabla", .2 + t * largo, .05 + .1 * sx) for t, sx in ((.12, 0), (.5, 0), (.88, 0), (.88, 1), (.5, 1), (.12, 1))], ARRIBA, por(tono, .62))
    for t in (.30, .55, .76):                  # los bancos
        m.tabla(V((-medio(t) * .97, largo * (.5 - t), .040)), V((medio(t) * .97, largo * (.5 - t), .040)), .050, .012, ARRIBA, por(tono, 1.25))
    for s in (-1, 1):                          # los remos, metidos adentro
        a, b = V((s * .030, largo * .36, .058)), V((s * .040, -largo * .27, .062))
        m.tubo(a, b, .007, .006, 6, tono=1.25)
        m.tabla(b + V((0, .01, 0)), b - V((-s * .004, .085, 0)), .030, .008, ARRIBA, por(tono, 1.3))
    m.M = M
    return M @ (Matrix.Translation(S(x, z, AGUA)) @ Matrix.Rotation(math.radians(giro), 4, "Z") @ V((0, -largo * .49, .115)))


@pieza
def carga(m):
    """Lo que quedó de la última descarga, junto y del lado de tierra; los postes de amarre, y una escalera al agua."""
    z = MUELLE + .002
    ob.barril(m, S(-LADO - .055, .16, z), .060, .145)
    ob.barril(m, S(-LADO + .062, .085, z), .056, .135)
    ob.cajon(m, S(-LADO - .035, -.02, z), .125, .10, .22)
    ob.barril(m, S(LADO + .01, -.36, z), .057, .14, acostado=.35)
    ob.cajon(m, S(-.80, FONDO + .01, z), .135, .11, -.15)
    ob.saco(m, S(-.655, FONDO + .035, z), .050, .55)
    ob.saco(m, S(.72, FONDO - .02, z), .052, .62)
    ob.saco(m, S(.82, FONDO + .035, z), .047, .50)
    for x, zz in ((-LADO - .085, -.42), (LADO + .085, .14), (LADO + .085, .56)):
        _bolardo(m, x, zz)
    _rollo(m, LADO - .03, .34)
    a = _bolardo(m, -LADO + .085, .44)
    O.escalera_mano(m, S(LADO - ANCHO / 2 - .085, -.10, -.30), S(LADO - ANCHO / 2 - .035, -.10, MUELLE + .10), .10, 7, (0, 1, 0))
    return a


@pieza
def rocas(m):
    """Unas piedras contra el pie, a manchones, donde el muelle se mete en la playa. A los costados no pasan de la huella: ahí se arriman los barcos."""
    for x, zz, r in ((-1.45, -.84, .070), (-1.44, -.62, .050), (1.43, -.74, .075), (1.45, -.52, .050), (-.62, -1.27, .055), (.70, -1.29, .070), (.86, -1.26, .045), (1.43, .30, .055)):
        m.roca(S(x, zz, -.10 + m.r.uniform(-.02, .03)), r, .75, m.r.uniform(.60, .85))


LUGARES = {}        # lo que Godot agrega, para la escena: lo deja armar()


def armar():
    m = Malla(1260)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    muelle(m); van("muelle")
    rampa(m)
    postes_de_tierra(m); van("rampa y postes")
    LUGARES["Fuego1"] = pilar_del_fuego(m, -FUEGO, BOCA)
    LUGARES["Fuego2"] = pilar_del_fuego(m, FUEGO, BOCA); van("fuegos")
    torre(m); van("torre")
    amarra = carga(m)
    proa = bote(m, -.79, .04, 173)
    _soga(m, amarra, proa)
    rocas(m); van("bote y carga")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 6, .010)
    return {"puerto": m}


if __name__ == "__main__":
    import puerto_obra
    taller.sacar("puerto", armar, (1024, 1024), 6, salida=taller.COMUNES, obras=taller.con_obra({"puerto": puerto_obra}, sys.modules[__name__], O, ob))
    taller.anotar("edificios/edificio9.tscn", LUGARES)
