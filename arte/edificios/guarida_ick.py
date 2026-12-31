"""La guarida de los Ick, 4 x 4: dos cabezas de piedra verdosa con sombrero (GOBLIN), entre vasijas panzonas y pasto alto.

El lugar de cada cosa sale del dibujo del mapa: la casa grande atrás, con dos alas blancas en el sombrero, la chica adelante a la izquierda con el suyo ladeado,
y las vasijas a la derecha. El carácter, de la lámina: ventanas cuadradas por ojos, puerta larga por boca, sombreros rojizos con el ala levantada,
vasijas lustrosas con la boca como una rosca. Los sombreros van echados para atrás, así desde la cámara de juego se ve la cara y no sólo el sombrero.
S(este, sur, alto), como en la ficha. Semillas 1340 a 1349. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from guaridas_formas import ARRIBA, S, V, Camino, cartel, cuerpo, curva, de_perfil, malla, manto, medir, mez, pastos, pieza, por, ruido, suave, uvr  # noqa: E402  (primero: pone las carpetas)
import obra as O  # noqa: E402
import taller  # noqa: E402
from malla import Malla  # noqa: E402
from mina import cascote  # noqa: E402

PIEDRA = (1.06, 1.20, .78)
FIELTRO, CLARO, HONDO = (.37, .178, .115), (.70, .405, .265), (.15, .070, .048)


# ---------- las cabezas ----------
CARA = [(.62, -.06), (.50, .10), (.415, .32), (.42, .60), (.50, .92), (.585, 1.24), (.62, 1.50), (.54, 1.74), (.40, 1.90)]      # la grande: pie abierto, cuello y cachetes


class Casa:
    def __init__(s, x, z, mira, talla, alto=1.0):
        s.c, s.k, s.h = S(x, z), talla, alto
        g = math.radians(mira)
        s.n = V((math.sin(g), -math.cos(g), 0))                # para dónde mira la cara
        s.d = V((-s.n.y, s.n.x, 0))
        s.f = de_perfil([(r * talla, h * talla * alto) for r, h in CARA], s.c, frente=s.n, deforma=s.gesto)

    def gesto(s, p, u, v, e, d):
        """La cara no es un tubo: frente ancha, cejas, nariz, cachetes y mentón, todo gastado."""
        g = (v + .5) % 1 - .5                                  # 0 adelante
        h = (p.z - s.c.z) / (s.k * s.h)
        at = lambda a, b, c, e_: math.exp(-((g - a) / b) ** 2 - ((h - c) / e_) ** 2)
        sale = .070 * at(0, .032, 1.10, .20) + .045 * at(0, .050, .96, .08)                              # la nariz
        sale += .050 * (at(.115, .080, 1.56, .07) + at(-.115, .080, 1.56, .07))                          # las cejas
        sale += .055 * (at(.17, .07, .95, .16) + at(-.17, .07, .95, .16))                                # los cachetes
        sale += .060 * (at(.25, .030, 1.24, .20) + at(-.25, .030, 1.24, .20))                            # las orejas
        sale += .035 * at(0, .10, .30, .08) - .030 * at(0, .07, .62, .22)
        return p + d * s.k * (sale + .045 * ruido(p, 2.3 / s.k, 4) + .016 * ruido(p, 8 / s.k, 6))

    def en(s, x, h, fuera=0.0):
        """Un punto de la cara: x a la derecha de quien la mira, h desde el piso; pegado a la piel."""
        h0 = h * s.k * s.h
        u = min((i / 160 for i in range(161)), key=lambda q: abs(s.f(q, 0).z - s.c.z - h0))
        v = math.asin(max(-1, min(1, x * s.k / max(.05, curva(u, CARA)[0] * s.k)))) / (2 * math.pi)
        p = s.f(u, v % 1)
        n = (s.n * math.cos(2 * math.pi * v) + s.d * math.sin(2 * math.pi * v)).normalized()
        return p + n * fuera, n

    def piel(s, p, n, u, v):
        baja = ruido((math.sin(6.283 * v) * 6, math.cos(6.283 * v) * 6, p.z * .8), 1.0, 14)
        t = mez(PIEDRA, por(PIEDRA, (.52, .60, .56)), suave(-.1, .7, baja))
        t = mez(t, (1.30, 1.44, 1.00), suave(.25, .7, -baja) * .6)
        h = (p.z - s.c.z) / (s.k * s.h)
        return por(t, (.62 + .38 * suave(.0, .35, h)) * (1 - .35 * suave(1.55, 1.85, h)))


@pieza
def cabeza(m, casa):
    manto(m, casa.f, 28, 44, "roca", 1, 4, casa.piel, lejos=.6, cerrado=True, dentro=lambda u, v: casa.c + ARRIBA * (.3 + 1.2 * u) * casa.k, parte=(.36, 1), gajos=(5, 7))


@pieza
def ventana(m, casa, x, h, w, al):
    """Una ventana cuadrada con el marco de piedra hundido en la cara, y adentro la luz."""
    k = casa.k
    p, n = casa.en(x, h)
    n = V((n.x, n.y, .0)).normalized()
    d = V((-n.y, n.x, 0))
    w, al = w * k, al * k
    o = p + n * .012 * k
    cartel(m, o, d, ARRIBA, n, w, al, "oro", (.05, .05, .95, .95), (1.95, 1.62, .42))
    g = .075 * k
    for a, b, tw, th in ((0, al / 2 + g * .4, w + g * 2.1, g), (0, -al / 2 - g * .4, w + g * 2.4, g * 1.1), (-w / 2 - g * .4, 0, g, al + g * .2), (w / 2 + g * .4, 0, g, al + g * .2)):
        m.bloque(o + d * a + ARRIBA * b + n * .010, (tw, .105 * k, th), "piedra", .014 * k, math.atan2(d.y, d.x) + m.r.uniform(-.02, .02), (0, m.r.uniform(-.03, .03)), por((1.16, 1.30, 1.00), m.r.uniform(.88, 1.1)), jit=.010 * k)
    for a, b, tw, th in ((0, 0, .030 * k, al), (0, al * .10, w, .030 * k)):
        m.bloque(o + d * a + ARRIBA * b + n * .014 * k, (tw, .03 * k, th), "viga", .004, math.atan2(d.y, d.x), tono=(.42, .30, .22))
    m.mancha(o - ARRIBA * (al / 2 + g) + n * .02, "chorro", w * .5, .40 * k, 1.0)


@pieza
def puerta(m, casa, w, al):
    """La puerta larga y angosta, por boca: jambas, dintel, y las tablas entornadas."""
    k = casa.k
    p, n = casa.en(0, .10)
    n, d = casa.n, casa.d
    o = casa.c + n * ((p - casa.c).dot(n) - .02 * k)
    w, al = w * k, al * k
    q = lambda x, z, e=0.0: o + d * x + ARRIBA * z + n * e
    for x in (-w / 2 - .045 * k, w / 2 + .045 * k):
        z = -.03
        while z < al - .01:
            h = min(m.r.uniform(.15, .24) * k * 1.3, al - z)
            m.bloque(q(x, z + h / 2, .02 * k), (.105 * k, .26 * k, h * .96), "piedra", .014 * k, math.atan2(d.y, d.x) + m.r.uniform(-.04, .04), tono=por((1.12, 1.26, .96), m.r.uniform(.8, 1.1)), jit=.010 * k)
            z += h
    m.bloque(q(0, al + .05 * k, .035 * k), (w + .27 * k, .27 * k, .12 * k), "piedra", .018 * k, math.atan2(d.y, d.x), (0, .03), (1.20, 1.34, 1.02), jit=.012 * k)
    m.cara([q(-w / 2, -.03, .05 * k), q(w / 2, -.03, .05 * k), q(w / 2, al, .05 * k), q(-w / 2, al, .05 * k)], [uvr("hueco", .1, .05)] * 4, n, (.5, .5, .5))
    for i in range(3):
        a = q(-w / 2 + w * (i + .5) / 3 * .80, .0, (.080 + .035 * i) * k)
        m.tabla(a, a + ARRIBA * (al - .03 * k), w / 3 * .84, .022 * k, (n - d * .35).normalized(), (.62, .44, .30))
    m.bloque(q(0, .015, .22 * k), (w + .22 * k, .22 * k, .06), "piedra", .014, math.atan2(d.y, d.x), tono=(.95, 1.10, .96), jit=.010, sin=("z-",))


# ---------- los sombreros ----------
COPA = [(.0, .70), (.17, .685), (.34, .60), (.455, .42), (.50, .20), (.505, .02)]


@pieza
def sombrero(m, c, eje, frente, R, ala=1.62, sem=0.0):
    """El sombrero: copa hundida al medio, cinta, ala ancha levantada a los costados con el borde enrollado, y cuatro paños cosidos a puntada gruesa. c = el medio de
    la boca, eje = su arriba, frente = para dónde apunta, R = la talla. Devuelve lugar(grados, radio, alto), para lo que lleva encima."""
    c, e = V(c), V(eje).normalized()
    a = (V(frente) - e * V(frente).dot(e)).normalized()        # adelante
    b = e.cross(a)                                             # a la derecha de quien lo mira de frente... que es el este

    def ancho(g):                                              # más largo de adelante a atrás que de costado
        return 1 + .10 * math.cos(2 * g)

    def alza(ro, g):                                           # el ala: sube a los costados, cae apenas adelante y atrás
        t = max(0, (ro - .52) / (ala * .5 - .02))
        return .36 * t ** 1.7 * math.sin(g) ** 2 - .07 * t * math.cos(g) ** 2 + .030 * math.sin(3 * g + sem) * t

    def copa(u, v):
        g = 2 * math.pi * v
        r, z = curva(u, COPA)
        d = a * math.cos(g) + b * math.sin(g)
        hoyo = -.16 * math.exp(-(r / .20) ** 2) * (1 + .4 * math.cos(g)) - .07 * math.exp(-((r - .34) / .13) ** 2) * (math.exp(-((abs((g + math.pi) % (2 * math.pi) - math.pi) - .75) / .35) ** 2))
        p = c + (d * (r * ancho(g)) + e * (z + hoyo)) * R
        return p + (d + e * .3) * R * (.030 * ruido(p, 3.2 / R, sem) + .010 * ruido(p, 9 / R, sem + 2))

    def falda(u, v, mas=0.0):
        g = 2 * math.pi * v
        ro = .49 + (ala / 2 + .02 - .49 + .50 * 0) * 1.0 * u + .30 * u * (ala - 1.2)
        d = a * math.cos(g) + b * math.sin(g)
        p = c + (d * (ro * ancho(g)) + e * (.03 + alza(ro, g) + mas)) * R
        return p + e * R * .022 * ruido(p, 4 / R, sem + 5)
    panos_ = lambda g: min(abs(((g / (2 * math.pi) * 4 + .15 * sem) % 1) - .0), abs(((g / (2 * math.pi) * 4 + .15 * sem) % 1) - 1))

    def tono(p, n, u, v, borde=0.0):
        g = 2 * math.pi * v
        q = ruido(p, 2.0 / R, sem + 7) + .5 * ruido(p, 6 / R, sem + 8)
        t = mez(FIELTRO, CLARO, suave(-.05, .75, q) * .8)
        t = mez(t, por(FIELTRO, (.50, .42, .38)), suave(.10, .7, -q))
        cual = int((g / (2 * math.pi) * 4 + .15 * sem) % 4)       # cada paño, de otro cuero
        t = por(t, ((1.0, 1.0, 1.0), (1.22, 1.16, 1.08), (.84, .80, .80), (1.08, .96, .86))[cual])
        t = por(t, 1 + .22 * ruido(p, 22 / R, sem + 11))
        t = por(t, 1 - .62 * suave(.022, .0, panos_(g)))          # la costura se hunde
        return por(t, 1 + .18 * borde)
    manto(m, copa, 16, 48, "lona", 1, 4, lejos=.55, tono= lambda p, n, u, v: por(tono(p, n, u, v), (1.12 - .30 * suave(.75, 1, u)) * (.62 + .38 * suave(.0, .32, u))), dentro=lambda u, v: c + e * R * .2, parte=(.42, 1), cerrado=True)
    manto(m, falda, 7, 48, "lona", 1, 6, lejos=.6, tono= lambda p, n, u, v: por(tono(p, n, u, v, suave(.6, 1, u)), .62 + .38 * suave(.0, .3, u)), dentro=lambda u, v: c - e * R * 3, parte=(.26, .9), cerrado=True)
    manto(m, lambda u, v: falda(u, v, -.045), 3, 32, "lona", 1, 4, por(HONDO, 1.1), dentro=lambda u, v: c + e * R * 3, parte=(.26, .9), cerrado=True, lejos=.9)
    k = 30 if malla.BAJO else 40                               # el borde, enrollado sobre un aro
    aro = [falda(1, i / k, -.012) for i in range(k)]
    cam = Camino([(p.x, -p.y, p.z, .034 * R) for p in aro + aro[:1]], fino=2)
    cuerpo(m, cam, "lona", 1, k, 6 if not malla.BAJO else 4, lambda p, n, u, v: por(CLARO, .92 + .25 * ruido(p, 8, sem)), parte=(.9, .3), estira=8, lejos=1)
    for h, r in ((.075, .535), (.150, .528)):                   # la cinta: dos vueltas de soga
        q = [c + ((a * math.cos(g) + b * math.sin(g)) * (r * ancho(g)) + e * (h + .012 * math.sin(3 * g))) * R for g in (2 * math.pi * i / 48 for i in range(48))]
        cuerpo(m, Camino([(p.x, -p.y, p.z, .030 * R) for p in q + q[:1]], fino=2, lomo=e), "cuerda", 1, 44 if not malla.BAJO else 28, 6 if not malla.BAJO else 4, (.52, .43, .32), estira=1.4, lejos=1)
    if not malla.BAJO:                                         # las puntadas
        for j in range(4):
            g = 2 * math.pi * ((j - .15 * sem) / 4 % 1)
            for u in (.26, .32, .38, .44, .50, .56, .62, .68, .74, .80):
                x = .055 / max(.3, curva(u, COPA)[0] * 2)
                p, q = copa(u, (g - x) / (2 * math.pi) % 1), copa(u + .02, (g + x) / (2 * math.pi) % 1)
                f = ((p + q) / 2 - c - e * R * .2).normalized()
                m.viga(p + f * .008, q + f * .008, .013 * R, .014, arriba=f, reg="cuerda", tono=.85, bisel=0, caps=False)
            for u in (.2, .35, .5, .65, .8):
                p, q = falda(u, (g - .045) / (2 * math.pi) % 1), falda(u + .03, (g + .045) / (2 * math.pi) % 1)
                m.viga(p + e * .008, q + e * .008, .013 * R, .014, arriba=e, reg="cuerda", tono=.85, bisel=0, caps=False)
    return lambda g, r, h: c + ((a * math.cos(math.radians(g)) + b * math.sin(math.radians(g))) * r + e * h) * R


@pieza
def pluma(m, pie, claves, ancho, cara, tono=(1.24, 1.24, 1.22)):
    """Una pluma gigante, blanca: el cañón y las barbas en mechones, algunos separados. claves = por dónde sube (puntos); cara = para dónde mira lo plano."""
    q = [V(pie)] + [V(p) for p in claves]
    cam = Camino([(p.x, -p.y, p.z, .040 * (1 - .8 * i / (len(q) - 1))) for i, p in enumerate(q)], lomo=cara)
    cuerpo(m, cam, "revoque", 1, 8, 5, (1.1, 1.02, .88), parte=(.12, .8), estira=1.5)
    forma = lambda t: ancho * (math.sin(math.pi * min(1, t * .93 + .07) ** .75) ** .8 * (1 - .25 * t) + .02)
    n = 9 if malla.BAJO else 22
    for lado_ in (1, -1):
        corr = 0.0
        for i in range(n):
            t0, t1 = .10 + .90 * i / n, .10 + .90 * (i + 1) / n
            p0, d0, a0, s0, _, _ = cam.en(t0)
            p1, d1, a1, s1, _, _ = cam.en(t1)
            if m.r.random() < .22:
                corr = m.r.uniform(.0, .28)
            corr *= .7
            w0, w1 = forma(t0) * (.8 if lado_ < 0 else 1.0) * (1 - corr), forma(min(1, t1)) * (.8 if lado_ < 0 else 1.0) * (1 - corr * .6)
            cae = .55                                          # las barbas van para arriba, no de costado
            r0, r1 = p0 + a0 * .012, p1 + a1 * .012
            m0, m1 = p0 + s0 * lado_ * w0 * .55 + d0 * w0 * cae * .5 + a0 * .035, p1 + s1 * lado_ * w1 * .55 + d1 * w1 * cae * .5 + a1 * .035
            e0, e1 = p0 + s0 * lado_ * w0 + d0 * w0 * cae * 1.2 - a0 * .01, p1 + s1 * lado_ * w1 + d1 * w1 * cae * 1.2 - a1 * .01
            k = m.r.uniform(.86, 1.06)
            u = .1 + .5 * t0
            for x0, x1, y0, y1, ta, tb, va, vb in ((r0, r1, m0, m1, .70, 1.0, .1, .3), (m0, m1, e0, e1, 1.0, 1.08, .3, .55)):
                nn = (x1 - x0).cross(y0 - x0).normalized()
                for s in (1, -1):
                    uu = [uvr("lona", va, u), uvr("lona", va, u + .06), uvr("lona", vb, u + .06), uvr("lona", vb, u)]
                    so = 1 if s * nn.dot(V(cara)) > 0 else .62
                    m.cara([x0, x1, y1, y0], uu, nn * s, [por(tono, k * ta * so)] * 2 + [por(tono, k * tb * so)] * 2)


# ---------- las vasijas ----------
VASIJA = [(.0, -.62), (.36, -.58), (.66, -.40), (.86, -.12), (.90, .16), (.78, .42), (.56, .60), (.40, .68)]
ROSCA = [(.34, .58), (.46, .57), (.59, .62), (.645, .72), (.59, .82), (.47, .86), (.36, .81), (.31, .72), (.30, .58)]


@pieza
def vasija(m, c, eje, r, sem):
    """Una vasija panzona de barro lustroso, con la boca como una rosca: parda, con el verde corrido y las gotas claras del vidriado."""
    c = V(c)

    def tono(p, n, u, v):
        a, b = ruido(p, 2.6, sem), ruido(p, 8, sem + 3)
        t = mez((.37, .19, .10), (.17, .235, .075), suave(-.10, .50, a + .25 * b + .35 * n.z - .10))
        t = mez(t, (.115, .065, .04), suave(-.1, .7, -n.z + .3 * b))
        t = mez(t, (.74, .56, .38), suave(.42, .55, ruido(p, 5, sem + 6)) * .55 * suave(-.2, .3, n.z))
        return por(t, 1 + .16 * b)
    golpe = lambda p, u, v, e, d: p + d * r * (.05 * ruido(p, 2.0 / r, sem + 1) + .010 * math.sin(26 * u))
    manto(m, de_perfil([(a * r, b * r) for a, b in VASIJA], c, eje, frente=(0, -1, 0), deforma=golpe), 18, 28, "revoque", 1, 2, tono, lejos=.6, dentro=lambda u, v: c, parte=(.22, 1), cerrado=True, gajos=(3, 5))
    manto(m, de_perfil([(a * r, b * r) for a, b in ROSCA], c, eje, frente=(0, -1, 0)), 12, 24, "revoque", 1, 1, lejos=.6, tono=lambda p, n, u, v: por(mez(tono(p, n, u, v), (.48, .27, .155), .35), 1 - .5 * suave(.75, 1, u)), dentro=lambda u, v: c + V(eje).normalized() * r * .72 + (de_perfil([(.47 * r, .72 * r)] * 2, c, eje)(0, v) - c - V(eje).normalized() * r * .72), parte=(.5, .5), cerrado=True, gajos=(1, 4))
    e = V(eje).normalized()
    a = e.orthogonal().normalized()
    b = e.cross(a)
    m.cara([c + e * r * .74 + (a * math.cos(g) + b * math.sin(g)) * r * .34 for g in (2 * math.pi * i / 10 for i in range(10))], [uvr("hueco", .1, .05)] * 10, e, (.7, .6, .5))


GRANDE = Casa(.24, .62, -12, 1.0, .98)
CHICA = Casa(-1.02, 1.34, -8, .66, .96)


def armar():
    m = Malla(1340)
    for casa, w, al, ventanas in ((GRANDE, .17, .74, ((-.27, 1.30, .22, .25), (.27, 1.30, .22, .25))), (CHICA, .17, .74, ((-.27, 1.27, .23, .25), (.27, 1.27, .23, .25)))):
        cabeza(m, casa)
        puerta(m, casa, w, al)
        for x, h, a, b in ventanas:
            ventana(m, casa, x, h, a, b)
    # el grande, echado para atrás y apenas a la derecha; el chico, ladeado para su izquierda
    lugar = sombrero(m, S(.22, .58, 1.80), V((.10, .30, 1)), GRANDE.n, 1.04, 1.62, 1.0)
    sombrero(m, S(-1.04, 1.32, 1.17), V((-.26, .24, 1)), CHICA.n, .74, 1.66, 2.3)
    pluma(m, lugar(-112, .52, .08), [lugar(-116, .66, .36), lugar(-120, .74, .66), lugar(-124, .72, .98)], .20, S(-.2, 1, .3))
    pluma(m, lugar(78, .52, .08), [lugar(82, .74, .36), lugar(86, .94, .70), lugar(92, 1.02, 1.14), lugar(98, .98, 1.34)], .26, S(-.25, 1, .35))
    vasija(m, S(1.36, 1.02, .36), V((-.42, .30, .86)), .60, 3)
    vasija(m, S(.40, 1.62, .27), V((-.16, .34, .90)), .44, 11)
    vasija(m, S(1.20, 1.74, .22), V((-.34, .16, .90)), .36, 17)
    vasija(m, S(1.62, .22, .30), V((.10, .20, .95)), .40, 23)
    for i, (x, z, r) in enumerate(((-.44, 1.90, .06), (-1.62, 1.62, .07), (.86, 1.98, .05), (-.30, .36, .08), (-.62, -.06, .10), (.70, -.18, .09), (1.90, 1.62, .05), (-1.70, .92, .08), (.02, 1.34, .05))):
        m.sembrar(f"suelta{i}")
        cascote(m, S(x, z, -r * .15), r, por(PIEDRA, m.r.uniform(.8, 1.2)), "roca", .75, 11)
    alto = [(-1.74, 1.40, 7), (-1.56, 1.80, 8), (-1.14, 1.94, 8), (-.66, 1.92, 8), (-.24, 1.80, 7), (.04, 1.96, 7), (.70, 1.98, 7), (1.10, 1.96, 6), (1.56, 1.86, 7), (1.86, 1.48, 8), (1.96, 1.06, 7), (1.92, .56, 7), (.80, 1.34, 5), (-.44, 1.42, 6), (-.42, .96, 5),
            (.74, .30, 5), (1.30, -.24, 5), (-.26, .10, 5), (.24, -.06, 5), (-1.66, .98, 6), (1.50, 1.46, 5)]
    pastos(m, alto, .22, .15, (.95, 1.15, .70))
    O.cerrar(m, 30, amp=.004)
    medir("ick", [m])
    return {"guarida_ick": m}


if __name__ == "__main__":
    import guarida_ick_obra
    import guaridas_formas
    taller.sacar("guarida_ick", armar, (1024, 1024), 30, salida=taller.COMUNES,
                 obras=taller.con_obra({"guarida_ick": guarida_ick_obra}, sys.modules[__name__], guaridas_formas, O))
