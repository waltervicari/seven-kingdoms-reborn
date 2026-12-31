"""Haubudam (GIANTET): un pedazo de invierno. Sobre una mancha de nieve, dos carpas de ramas de pino, una grande y parda y otra más baja y verde, atadas a palos, y a los
lados dos garrotes gigantes clavados en el suelo, con nieve encima; un tocón hueco al oeste y un charco helado adelante.

La mancha de nieve, los dos techos y los garrotes en V salen del dibujo del mapa; las ramas en escalera, los postes atados, el tocón de boca ancha y el hielo, de la
lámina de la enciclopedia. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import guaridas1_piezas as G  # noqa: E402
import guarida_giantet_obra  # noqa: E402
import malla  # noqa: E402
from guaridas1_piezas import ARRIBA, Malla, Matrix, V, hoja, lugar, mezcla, pieza, por, ruido, suave, uvr  # noqa: E402

NIEVE, SOMBRA = (.84, .86, .89), (.42, .52, .72)
PARDA, DORADA, VERDE, OSCURO = (1.45, .92, .50), (2.0, 1.50, .84), (.54, .78, .34), (.42, .30, .20)
CORTEZA = (.92, .68, .50)


def orilla(a):
    """Hasta dónde llega la nieve hacia cada lado: dientes largos, como estrella derretida."""
    g = math.degrees(a) % 360
    r = 1.52 + .16 * math.sin(3 * a + 1.0) + .17 * math.sin(7 * a + .4) + .07 * math.sin(13 * a + 2.1)
    return r * (1 - .10 * suave(40, 90, g) * suave(140, 90, g))


MEDIO = lugar(-.02, .34)


def sobre_la_nieve(x, z):
    """Lo alto que está la nieve en ese lugar: un manto grueso con lomos, que baja al borde y en el charco."""
    q = lugar(x, z)
    d = q - MEDIO
    a = math.atan2(d.y / .86, d.x)
    s = min(1.0, math.hypot(d.x, d.y / .86) / orilla(a))
    h = .105 * (1 - s ** 5) ** .6 + .085 * max(0, ruido(q, 1.1, 4)) * (1 - s ** 3) + .020 * ruido(q, 4, 6) * (1 - s ** 4)
    h -= .10 * suave(1.15, .85, math.hypot((x - CHARCO[0]) / CHARCO[2], (z - CHARCO[1]) / CHARCO[3]))
    return max(h, -.01) - (.03 if s > .99 else 0)


@pieza
def nieve(m):
    """La mancha: un manto grueso, con lomos donde el viento la junta y el borde derretido."""
    c = MEDIO

    def f(s, t):
        a = 2 * math.pi * t
        q = c + V((math.cos(a), math.sin(a) * .86, 0)) * orilla(a) * s
        return V((q.x, q.y, sobre_la_nieve(q.x, -q.y)))

    def tono(p, n, s, t):
        k = .5 * ruido(p, 2.0, 8) + .4 * ruido(p, 6, 9)
        return mezcla(mezcla(NIEVE, SOMBRA, suave(.0, .8, k + 1.6 * (1 - n.z))), (1.0, .84, .66), .75 * suave(.93, 1.0, s + .03 * k))
    G.piel(m, f, 14, 60, "nieve", 1.6, 7.0, tono, medio=c - V((0, 0, 3)), minimo=(6, 28))


CHARCO = (-.42, 1.18, .50, .34)


@pieza
def charco(m):
    """El hielo: gris azulado, con rajas."""
    x, z, a, b = CHARCO
    n = 5 if malla.BAJO else 10
    ids = {}

    def en(i, j):
        if (i, j) not in ids:
            u, v = 2 * i / n - 1, 2 * j / n - 1
            r = math.hypot(u, v) or 1
            k = max(abs(u), abs(v)) / r                          # del cuadrado al redondo
            g = math.atan2(v, u)
            k *= 1 + .10 * math.sin(3 * g + 1) + .06 * math.sin(5 * g)
            p = lugar(x + u * k * a, z - v * k * b, .034)
            c = mezcla((1.15, 1.55, 1.75), (1.9, 2.0, 2.0), suave(.45, 1.0, r * k) + .5 * max(0, ruido(p, 5, 3)))
            ids[i, j] = m.vert(p, ARRIBA, uvr("liquido", .02 + .28 * i / n, .02 + .12 * j / n), c)
        return ids[i, j]
    for i in range(n):
        for j in range(n):
            m.tri(en(i, j), en(i + 1, j), en(i + 1, j + 1))
            m.tri(en(i, j), en(i + 1, j + 1), en(i, j + 1))
    for q in ([(-.36, .02), (-.16, -.05), (.02, .04), (.20, -.02), (.40, .06)], [(-.16, -.05), (-.10, -.18), (.0, -.28)], [(.02, .04), (.05, .16), (-.02, .28)], [(.20, -.02), (.26, -.16)]):
        G.cinta(m, [lugar(x + u, z + v, .036) for u, v in q], .0045, "nieve", (.72, .82, .95), 3)


@pieza
def huellas(m):
    """Pisadas de gigante en la nieve, de la boca de la carpa para afuera."""
    for x, z, a in ((-.58, .66, -14), (-.96, .98, -34), (1.00, .74, 26), (1.14, 1.16, 14), (.62, 1.62, -6), (-.10, 1.66, -20)):
        d = V((math.sin(math.radians(a)), -math.cos(math.radians(a)), 0))
        l = V((-d.y, d.x, 0))

        def f(s, t):
            g = 6.2832 * t
            q = lugar(x, z) + d * (math.cos(g) * .20 * s) + l * (math.sin(g) * .105 * s * (1 + .30 * math.cos(g)))
            return V((q.x, q.y, sobre_la_nieve(q.x, -q.y) + .008 + .006 * math.sin(math.pi * min(1, s) ** 2.4)))
        G.piel(m, f, 5, 14, "nieve", .3, .6, lambda p, n, s, t: mezcla((.44, .54, .72), NIEVE, suave(.25, .85, s)), medio=lugar(x, z, -1), minimo=(3, 8))


@pieza
def rama(m, p, d, n, largo, ancho, tono, puntas=5, cae=.25):
    """Una rama de pino: un manojo de ramitas largas y finas que se abren desde el tallo y terminan en punta, encimadas. n = para afuera."""
    p, d, n = V(p), V(d).normalized(), V(n).normalized()
    l = d.cross(n).normalized()
    k0 = m.r.uniform(.72, 1.22)
    if malla.BAJO:
        puntas = max(2, round(puntas * .55))
    gordo = 1.75 if malla.BAJO else 1.0
    for i in range(puntas):
        x = (i + .5) / puntas * 2 - 1 + m.r.uniform(-.12, .12)
        q = p + l * x * ancho * .55 + n * (.030 * (1 - x * x) + m.r.uniform(-.008, .012))
        e = (d + l * x * .55).normalized()
        k = largo * m.r.uniform(.80, 1.15) * (1 - .22 * x * x)
        medio = q + e * k * .5 + n * .030 - ARRIBA * cae * k * .25
        fin = q + e * k - ARRIBA * cae * k + n * m.r.uniform(-.01, .03)
        w = ancho * .30 * m.r.uniform(.8, 1.2) * gordo
        hoja(m, [q, medio, fin], [w * .75, w, .004], n, "tabla", lambda s, c=por(tono, k0 * m.r.uniform(.75, 1.25)): por(c, .62 + .55 * s), .28)


@pieza
def carpa(m, x, z, alto, ancho, fondo, giro, tonos, pisos=6, nieve_=True):
    """Dos aguas de ramas en escalera, vencidas al medio, con el frente abierto y los palos cruzados arriba. giro = hacia dónde mira la boca, en grados."""
    c = lugar(x, z)
    F = V((math.sin(math.radians(giro)), -math.cos(math.radians(giro)), 0))          # el frente
    L = V((-F.y, F.x, 0))                                                          # su derecha, mirando de frente
    cumbre = lambda s: c + F * (fondo * (s - .5)) + ARRIBA * (alto * (1 - .12 * math.sin(math.pi * s)) - .16 * alto * suave(.55, .0, s))
    alero = lambda s, sg: c + F * (fondo * (s - .5) * 1.04) + L * (sg * ancho / 2) + ARRIBA * (.16 * alto)
    # el fondo oscuro
    for sg in (-1, 1):
        G.piel(m, lambda s, t: cumbre(s).lerp(alero(s, sg), t) + (L * sg + ARRIBA * .6).normalized() * (-.05 + .05 * math.sin(math.pi * t)), 4, 3, "tabla", fondo, ancho * .8, (.26, .20, .15), vuelta=False, medio=c + ARRIBA * -.5, minimo=(1, 1))
    m.cara([cumbre(.10) - ARRIBA * .06, alero(.10, -1) - ARRIBA * .2, alero(.10, 1) - ARRIBA * .2], [uvr("hueco", .1, .1)] * 3, -F, (.7, .7, .7))
    m.cara([cumbre(.80) - ARRIBA * .06, alero(.80, -1) - ARRIBA * .2, alero(.80, 1) - ARRIBA * .2], [uvr("hueco", .1, .1)] * 3, F, (.7, .7, .7))
    # las ramas, de abajo hacia arriba
    for sg in (-1, 1):
        n = (L * sg * alto + ARRIBA * ancho * .5).normalized()
        baja = (alero(.5, sg) - cumbre(.5)).normalized()
        for i in range(pisos):
            v = 1 - (i + .4) / pisos
            cuantas = max(3, round(fondo / .17))
            for k in range(cuantas):
                s = (k + .5 + (.5 if i % 2 else 0) + m.r.uniform(-.2, .2)) / cuantas
                if s > 1.12:
                    continue
                p = cumbre(min(s, 1.05)).lerp(alero(min(s, 1.05), sg), max(0, v - .20)) + n * .03
                d = baja + F * m.r.gauss(.10, .22)
                t = mezcla(tonos[0], tonos[1], suave(-.3, .8, ruido(p, 1.6, 5) + m.r.uniform(-.35, .5)))
                rama(m, p, d, n, (.40 if alto > 1.6 else .32) * m.r.uniform(.85, 1.2), .19, t, 5, .16)
    for k in range(round(fondo / .13)):                    # las que tapan la cumbrera, caídas para los dos lados
        s = (k + .5) / round(fondo / .13)
        for sg in (-1, 1):
            rama(m, cumbre(s) + ARRIBA * .045, L * sg * 1.0 - ARRIBA * .55 + F * m.r.gauss(.1, .25), (L * sg * .6 + ARRIBA).normalized(), .26, .12, mezcla(tonos[0], tonos[1], m.r.random()), 4, .3)
    # el frente: un faldón de ramas que cuelga de la punta, y los postes atados
    for G_, s in ((F, 1.0), (-F, 0.0)):                      # y por atrás lo mismo, pero sin boca
        for fila, (baja, cuantas) in enumerate(((.02, 5), (.17, 7), (.33, 9), (.50, 11)) if s else ((.04, 4), (.24, 6), (.46, 8), (.66, 9))):
            for k in range(cuantas):
                a = (k - (cuantas - 1) / 2) / (cuantas / 2)
                if s and fila == 3 and abs(a) < .42:          # la boca
                    continue
                p = cumbre(s).lerp(alero(s, 1 if a > 0 else -1), baja) + G_ * (.06 + .02 * fila)
                p = p - L * (1 if a > 0 else -1) * ancho / 2 * baja + L * (a * ancho / 2 * (baja + .12) * 1.02)
                rama(m, p, L * a * .55 - ARRIBA + G_ * .10, G_ + ARRIBA * .25, (.40 if alto > 1.6 else .30) * m.r.uniform(.85, 1.15) * (1 if s else 1.25), .17 if s else .22, mezcla(tonos[0], tonos[1], m.r.random() ** 1.5), 5, .04)
    for sg in (-1, 1):
        pie = c + F * (fondo * .49) + L * (sg * ancho * .40)
        punta = cumbre(.97) + L * (-sg * .10) + ARRIBA * .20
        G.cuerno(m, [pie - ARRIBA * .08, pie.lerp(punta, .35) + L * sg * .02, pie.lerp(punta, .7), punta], [.052, .046, .042, .034], 5, 7, "viga", por(CORTEZA, m.r.uniform(.9, 1.15)), relieve=lambda a, s: .006 * math.sin(math.radians(a) * 3 + 6 * s), minimo=(2, 5))
        G.atado(m, pie.lerp(punta, .30), punta - pie, .050, 4, .013, (1.35, 1.10, .62))
        otro = c + F * (fondo * .20) + L * (sg * ancho * .52)
        G.cuerno(m, [otro - ARRIBA * .08, otro + ARRIBA * alto * .16, otro + ARRIBA * alto * .30 - L * sg * .05], [.055, .048, .040], 3, 7, "viga", por(CORTEZA, m.r.uniform(.8, 1.05)), minimo=(1, 5))
        G.atado(m, otro + ARRIBA * alto * .17, ARRIBA, .050, 3, .013, (1.35, 1.10, .62))
    G.atado(m, cumbre(.97) + ARRIBA * .07, F * .2 + ARRIBA, .070, 3, .015, (1.2, .98, .58))
    if nieve_:
        for s, v, sg, r in ((.86, .08, 1, .20), (.62, .02, -1, .22), (.40, .10, 1, .24), (.18, .04, -1, .20), (.70, .46, 1, .17), (.30, .58, 1, .19), (.52, .50, -1, .16), (.86, .66, -1, .13)):
            n = (L * sg * alto + ARRIBA * ancho * .5).normalized()
            copo(m, cumbre(s).lerp(alero(s, sg), v) + n * .07, n, r * (1 if alto > 1.6 else .72))


@pieza
def copo(m, p, n, r, alto=.34, nu=4, nv=11, roto=.30):
    """Un montón de nieve apoyado en algo que mira hacia n."""
    R = G.eje_en((V(n) + ARRIBA * .55).normalized())
    sem = m.r.uniform(0, 50)
    o = m.r.uniform(.7, 1.3)

    def f(s, t):
        g = 2 * math.pi * t
        rr = r * math.sin(s * math.pi / 2) * (1 + roto * ruido((math.cos(g), math.sin(g), 0), 1.6 if roto < .5 else 2.6, sem))
        return V(p) + R @ V((math.cos(g) * rr * o, math.sin(g) * rr / o, r * alto * math.cos(s * math.pi / 2) ** .7 - .02))
    G.piel(m, f, nu, nv, "nieve", r, r * 5, lambda q, nn, s, t: mezcla(mezcla(NIEVE, SOMBRA, .55 * suave(.4, 1, s)), (.34, .26, .20), .85 * suave(.55, 1.0, s) if roto > .5 else 0),      # la del suelo, embarrada en el borde
           medio=V(p) - R @ V((0, 0, r)), minimo=(2, 9 if roto > .5 else 6))


@pieza
def garrote(m, pie, punta, r, cabeza, sem):
    """Un garrote de gigante, clavado: un tronco pelado que engorda en un nudo, con aros de cuero y puntas de hueso, y nieve en la cabeza."""
    a, b = lugar(*pie), lugar(*punta)
    d = (b - a).normalized()
    largo = (b - a).length
    en = G.cuerno(m, [a - d * .15, a + d * largo * .22, a + d * largo * .45, a + d * largo * .64, a + d * largo * .78, a + d * largo * .90, b, b + d * .045], [r * 1.05, r * .92, r * .95, r * 1.12, r * 1.55, cabeza, cabeza * .82, .01], 18, 13, "viga",
                  lambda p, n, s, t: por(mezcla((.50, .36, .27), (1.22, .92, .68), suave(-.3, .6, ruido((p.x, p.y, p.z * .4), 6, sem) + .4 * n.x + .25 * n.z)), 1.0),
                  relieve=lambda g, s: r * (.13 * math.sin(math.radians(g) * 3 + sem + 5 * s) + .16 * suave(.60, .85, s) * math.sin(math.radians(g) * 5 + 11 * s)), minimo=(9, 7))
    for s in (.30, .345, .56):
        c, e, rr = en(s)
        G.cuerno(m, [c - e * .05, c, c + e * .05], [rr * 1.13, rr * 1.18, rr * 1.12], 2, 11, "tabla", (.50, .32, .20), minimo=(1, 7))
        G.atado(m, c, e, rr * 1.17, 1, .016, (1.1, .9, .6))
    l = d.orthogonal().normalized()
    w = d.cross(l)
    for k in range(8):                               # las puntas
        s = .70 + .065 * (k % 2)
        c, e, rr = en(s)
        g = 2 * math.pi * k / 8
        o = l * math.cos(g) + w * math.sin(g)
        G.cuerno(m, [c + o * rr * .80, c + o * (rr + .05) + e * .012, c + o * (rr + .12) + e * .035], [.036, .026, .004], 3, 6, "revoque", por((1.5, 1.42, 1.2), m.r.uniform(.8, 1.05)), minimo=(1, 4))
    copo(m, b + ARRIBA * cabeza * .06, ARRIBA + d * 1.6, cabeza * .88, .42)


@pieza
def tocon(m, x, z, inclina, alto, r):
    """Un tronco hueco y retorcido, con la boca ancha."""
    p = lugar(x, z)
    q = [p - ARRIBA * .1, p + V(inclina) * .20 + ARRIBA * alto * .35, p + V(inclina) * .30 + ARRIBA * alto * .68, p + V(inclina) * .75 + ARRIBA * alto]
    en = G.cuerno(m, q, [r * 1.45, r * .92, r * .95, r * 1.55], 9, 12, "viga", lambda p, n, s, t: por(CORTEZA, .75 + .5 * suave(-.4, .6, ruido((p.x, p.y, p.z * .4), 8, 3))), relieve=lambda a, s: r * .12 * math.sin(math.radians(a) * 4 + 6 * s), minimo=(5, 7))
    c, d, rr = en(1.0)
    G.cuerno(m, [c + d * .01, c - d * .03, c - d * .10], [r * 1.50, r * 1.22, r * 1.0], 2, 12, "testa", (1.3, 1.0, .7), minimo=(1, 7))
    m.cara([c + d * .012 + (d.orthogonal().normalized() * math.cos(k * .7854) + d.cross(d.orthogonal().normalized()) * math.sin(k * .7854)) * r * 1.18 for k in range(8)], [uvr("hueco", .1, .1)] * 8, d)
    copo(m, p + V((.02, -.16, .06)), ARRIBA, .20)


@pieza
def pie(m):
    """Cascotes con nieve, leña y huellas de barro en el borde."""
    G.cascotes(m, [(-1.72, .30), (-1.80, .78), (-1.52, 1.30), (-1.10, 1.62), (-.52, 1.84), (.10, 1.92), (.70, 1.86), (1.22, 1.62), (1.62, 1.22), (1.82, .70), (1.76, .16), (1.54, -.28), (-1.62, -.22), (1.90, 1.10), (-1.90, 1.24)],
               [(.80, .70, .60), (.62, .56, .52), (1.2, 1.3, 1.4)], "roca", (.05, .12))
    for x, z, r in ((-1.60, .86, .20), (1.52, 1.44, .18), (.42, 1.72, .22), (-.92, 1.56, .17), (1.70, .42, .20), (-1.46, -.04, .16), (1.00, -.36, .24), (-.30, -.72, .30), (.52, -.66, .26)):
        copo(m, lugar(x, z, .022), ARRIBA, r * 1.25, .13, 3, 16, .75)
    for _ in range(44):                              # el borde deshecho: retazos finos, más chicos cuanto más lejos de la mancha
        a, k = m.r.uniform(0, 6.283), m.r.random()
        r = min(2.0, orilla(a) * (1.02 + .34 * k))
        copo(m, MEDIO + V((math.cos(a) * r, math.sin(a) * r * .88, .024)), ARRIBA, (.16 - .10 * k) * m.r.uniform(.7, 1.3), .16, 3, 13, .80)
    import objetos as ob
    ob.lena(m, lugar(1.18, 1.06, .09), .5, .36, 4, .036)


def armar():
    m = Malla(1350)
    van = G.Cuenta(m)
    nieve(m)
    charco(m)
    huellas(m); van("nieve")
    carpa(m, -.14, -.12, 2.42, 1.92, 1.24, -6, (PARDA, DORADA), 6); van("carpa grande")
    carpa(m, .34, .92, 1.42, 1.22, .86, 10, (VERDE, (.62, .60, .28)), 5); van("carpa chica")
    garrote(m, (-.98, -.02, 0), (-1.36, -.18, 2.62), .118, .235, 1.0)
    garrote(m, (.98, .06, 0), (1.62, -.14, 2.08), .128, .262, 5.0); van("garrotes")
    tocon(m, -1.34, .56, (-.20, .02, 0), .86, .125); van("tocón")
    pie(m); van("pie")
    G.cerrar(m, 36, .008, .0)
    van.decir()
    return {"haubudam": m}


if __name__ == "__main__":
    G.sacar("giantet", armar, 36, guarida_giantet_obra, sys.modules[__name__])
    G.escena("giantet", 1.2, [lugar(-.1, .2, 2.2), lugar(.34, 1.0, 1.4), lugar(1.5, .0, 1.9)])
