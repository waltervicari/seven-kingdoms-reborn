"""Objetos del pueblo y del fuerte: pozo, carro, barriles, leña, cercos, huerta, ropa tendida, mástil...

GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

from mathutils import Matrix, Vector

from atlas import PX, REG, TABLAS
import malla
from malla import ARRIBA, Malla, ruido, uvr

V = Vector


def en(x, y, giro=0.0, z=0.0, esc=1.0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(giro), 4, 'Z') @ Matrix.Scale(esc, 4)


def barril(m, c, r=.055, h=.13, acostado=None, tono=None):
    G = None
    c = V(c)
    if acostado is not None:
        G = Matrix.Rotation(acostado, 3, 'Z') @ Matrix.Rotation(math.pi / 2, 3, 'X')
        c = c + V((0, 0, r))
    t = tono or m.r.uniform(.85, 1.15)
    M = G or Matrix.Identity(3)
    k = 6 if malla.BAJO else 10
    perf = [(r * .82, 0), (r * .97, h * .25), (r, h * .5), (r * .97, h * .75), (r * .82, h)]
    # duelas: cada una con su tono
    for i in range(k):
        a0, a1 = 2 * math.pi * i / k, 2 * math.pi * (i + 1) / k
        tt = t * m.r.uniform(.85, 1.12)
        fila = m.r.randrange(TABLAS) * 22 / PX
        u0 = m.r.uniform(0, 4)

        def f(p, q):
            rr, z = perf[q]
            a = a0 + (a1 - a0) * p
            return c + M @ V((rr * math.cos(a), rr * math.sin(a), z)), uvr("tabla", u0 + z, fila + .004 + p * .040), (tt, tt, tt)
        am = (a0 + a1) / 2
        m.grilla(f, 1, 4, hacia=M @ V((math.cos(am), math.sin(am), 0)))
    for z in (.2, .8):
        zz = h * z
        rr = r * .955
        m.torno(c, [(rr, zz - .010), (rr + .005, zz), (rr, zz + .010)], k, "hierro", 1.0, giro=M)
    for z, d in ((h - .008, 1), (.008, -1)):
        pts = [c + M @ V((r * .8 * math.cos(2 * math.pi * i / k), r * .8 * math.sin(2 * math.pi * i / k), z)) for i in range(k)]
        m.cara(pts, [uvr("tabla", .1 + .06 * math.cos(2 * math.pi * i / k), .09 + .06 * math.sin(2 * math.pi * i / k)) for i in range(k)], M @ V((0, 0, d)), (t * .8,) * 3)


def cajon(m, c, l=.13, h=.1, giro=0.0, abierto=False):
    R = Matrix.Translation(V(c)) @ Matrix.Rotation(giro, 4, 'Z')
    M = m.M
    m.M = M @ R
    e = .012
    for sg in (-1, 1):
        for k in range(2):
            z = h * (k + .5) / 2
            m.viga((-l / 2, sg * l / 2, z), (l / 2, sg * l / 2, z), e, h / 2 - .004, reg="tabla", bisel=.12, caps=False)
            m.viga((sg * l / 2, -l / 2, z), (sg * l / 2, l / 2, z), e, h / 2 - .004, reg="tabla", bisel=.12, caps=False)
    for x in (-1, 1):
        for y in (-1, 1):
            m.viga((x * l / 2, y * l / 2, 0), (x * l / 2, y * l / 2, h + .004), .022, .022, bisel=0, tono=.85)
    if abierto:
        m.cara([V((x * l / 2, y * l / 2, h * .75)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("tierra", .05 + .1 * a, .05 + .1 * b) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))], ARRIBA)
    else:
        for k in range(3):
            y = -l / 2 + l * (k + .5) / 3
            m.viga((-l / 2 - .006, y, h + .004), (l / 2 + .006, y, h + .004), l / 3 - .004, .012, reg="tabla", bisel=.12, caps=False)
    m.M = M


def saco(m, c, r=.05, tono=None):
    t = tono or m.r.uniform(.8, 1.0)
    k = [(r * .8, 0), (r * 1.05, r * .35), (r * .95, r * 1.0), (r * .5, r * 1.5), (r * .22, r * 1.62), (r * .42, r * 1.95)]
    i = len(m.P)
    m.torno(c, k, 9, "lienzo", (t, t * .88, t * .68))
    for j in range(i, len(m.P)):
        p = m.P[j]
        m.P[j] = p + V((ruido(p, 14, 2), ruido(p, 14, 5), ruido(p, 14, 8) * .5)) * r * .16


def lena(m, c, giro=0.0, largo=.22, base=5, r=.026):
    """Pila de leña con las cabezas a la vista."""
    M = m.M
    m.M = M @ en(c[0], c[1], math.degrees(giro), c[2] if len(c) > 2 else 0)
    for k in range(base - 1):
        for i in range(base - k):
            x = (i - (base - k - 1) / 2) * r * 2.05
            rr = r * m.r.uniform(.8, 1.05)
            m.tubo((x, -largo / 2 + m.r.uniform(-.015, .015), r + k * r * 1.75), (x + m.r.uniform(-.004, .004), largo / 2 + m.r.uniform(-.015, .015), r + k * r * 1.75), rr, n=6, tono=m.r.uniform(.8, 1.2))
    for sg in (-1, 1):
        for y in (-largo * .3, largo * .3):
            m.tubo((sg * (base * r + .012), y, 0), (sg * (base * r + .02), y, base * r * 1.7), .01, .008, 5)
    m.M = M


def tocon(m, c, r=.05):
    m.tubo(V(c), V(c) + ARRIBA * .075, r * 1.12, r, 9, tono=.9)
    # hacha clavada
    a = V(c) + V((.0, 0, .1))
    m.viga(a, a + V((.11, .03, .1)), .012, .014, bisel=.2, tono=1.2)
    m.bloque(a + V((.0, 0, .0)), (.05, .012, .045), "hierro", .004, giro=.25)


def cerco(m, pts, alto=.15, paso=.16, tipo="palos"):
    """Cerco rústico entre puntos: postes torcidos y dos o tres varas."""
    for a, b in zip(pts, pts[1:]):
        a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
        L = (b - a).length
        n = max(1, round(L / paso))
        ps = []
        for i in range(n + 1):
            p = a.lerp(b, i / n) + V((m.r.uniform(-.012, .012), m.r.uniform(-.012, .012), 0))
            t = p + V((m.r.uniform(-.02, .02), m.r.uniform(-.02, .02), alto * m.r.uniform(.9, 1.2)))
            ps.append((p, t))
            if i < n or (pts[-1] == (b.x, b.y) or True):
                m.tubo(p, t, .013, .01, 5, punta=.02, tono=m.r.uniform(.8, 1.1))
        if tipo == "palos":
            for h in (.42, .82):
                for (p, t), (q, s) in zip(ps, ps[1:]):
                    x, y = p.lerp(t, h + m.r.uniform(-.05, .05)), q.lerp(s, h + m.r.uniform(-.05, .05))
                    e = (y - x) * .12
                    m.tubo(x - e, y + e, .0085, .007, 5, tono=m.r.uniform(.85, 1.2), combado=.006)
        else:   # zarzo: varas tejidas
            for k in range(5):
                h = .1 + .19 * k
                for j, ((p, t), (q, s)) in enumerate(zip(ps, ps[1:])):
                    o = (b - a).cross(ARRIBA).normalized() * .012 * (1 if (j + k) % 2 else -1)
                    m.viga(p.lerp(t, h) + o, q.lerp(s, h) - o, .008, .03, bisel=0, reg="soga", caps=False, tono=m.r.uniform(.75, 1.1))


def huerta(m, c, w=.62, d=.5, giro=0.0, surcos=4, plantas=7):
    """Bancales de tierra con repollos y plantas altas."""
    M = m.M
    m.M = M @ en(c[0], c[1], giro)
    for s in range(surcos):
        x = -w / 2 + w * (s + .5) / surcos
        an = w / surcos * .74

        def f(i, j):
            t, q = i / 8, j / 4
            y = -d / 2 + d * t
            z = .034 * math.sin(math.pi * q) ** .7 * (1 + .3 * ruido((x, y * 9, q), 1)) * (1 if 0 < i < 8 else .1)
            return V((x + an * (q - .5) + .008 * ruido((x, y * 7, 1), 1), y, z)), uvr("tierra", .02 + .36 * t, .02 + .3 * q), (1, 1, 1)
        m.grilla(f, 8, 4)
        tipo = (s + int(abs(c[0]) * 7)) % 3
        for i in range(plantas):
            y = -d / 2 + d * (i + .5) / plantas + m.r.uniform(-.01, .01)
            p = V((x + m.r.uniform(-.012, .012), y, .028))
            if m.r.random() < .07:
                continue
            repollo(m, p, m.r.uniform(.034, .046)) if tipo != 1 else mata(m, p, m.r.uniform(.08, .12))
    m.M = M


def repollo(m, p, r):
    g = m.r.uniform(.85, 1.2)
    for vuelta, (n, alz, l, t) in enumerate(((5, .25, 1.15, .85), (4, .8, .8, 1.2))[:1 if malla.BAJO else 2]):
        f = m.r.uniform(0, 6)
        for i in range(n):
            a = f + 2 * math.pi * i / n
            d, lat = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
            b, c = p + d * r * .15, p + d * r * l * .7 + ARRIBA * r * alz * .8
            e = p + d * r * l + ARRIBA * r * (alz * .9 + .05)
            u = m.r.uniform(.02, .3)
            tt = (t * g, t * g, t * g)
            nn = (ARRIBA * 1.0 + d * .5).normalized()
            m.cara([b, c + lat * r * .5, e, c - lat * r * .5], [uvr("hoja", u, .3), uvr("hoja", u + .1, .2), uvr("hoja", u + .05, .05), uvr("hoja", u, .2)], ARRIBA, tt, normales=[nn] * 4)


def mata(m, p, h):
    g = m.r.uniform(.9, 1.3)
    for i in range(6):
        a = 2 * math.pi * i / 6 + m.r.uniform(-.4, .4)
        d, lat = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        k = m.r.uniform(.7, 1.1)
        b, c, e = p, p + d * h * .22 * k + ARRIBA * h * .6 * k, p + d * h * .5 * k + ARRIBA * h * .75 * k
        w = h * .11
        u = m.r.uniform(.02, .4)
        nn = (ARRIBA + d * .6).normalized()
        for s in (1, -1):
            m.cara([b, c + lat * w, e, c - lat * w][::s], [uvr("hoja", u, .3), uvr("hoja", u + .06, .16), uvr("hoja", u + .03, .04), uvr("hoja", u, .16)][::s], d * -s + ARRIBA * .3 * s, (g * 1.05, g, g * .8), normales=[nn] * 4)


def pozo(m, c, r=.13, h=.15):
    """Pozo de piedra con techito de tablilla, torno y balde."""
    M = m.M
    m.M = M @ en(c[0], c[1], 12)
    for f in range(3):
        k = 10
        for i in range(k):
            a = 2 * math.pi * (i + .5 * (f % 2)) / k
            t = m.r.uniform(.85, 1.15)
            m.bloque((r * math.cos(a), r * math.sin(a), .026 + f * .05), (.05, 2 * math.pi * r / k * .97, .048), "sillar" if f == 2 else "mampo", .012, a, tono=t, jit=.004, sin=("z-",) if f == 0 else ())
    k = 12
    m.cara([V((r * .8 * math.cos(2 * math.pi * i / k), r * .8 * math.sin(2 * math.pi * i / k), .05)) for i in range(k)], [uvr("hueco", .05 + .03 * math.cos(2 * math.pi * i / k), .2 + .1 * math.sin(2 * math.pi * i / k)) for i in range(k)], ARRIBA, (.5, .6, .8))
    for sg in (-1, 1):
        m.viga((sg * (r + .015), 0, 0), (sg * (r + .01), 0, .42), .038, .038, arriba=V((1, 0, 0)), tono=.95, segs=2, combado=.004)
    m.tubo((-r - .04, 0, .3), (r + .06, 0, .3), .018, n=7, tono=1.1)
    m.viga((r + .05, 0, .3), (r + .05, .05, .33), .012, .014, bisel=0)
    m.tubo((0, 0, .3), (0, .0, .2), .005, n=4, reg="cuerda", caps=(False, False))
    m.torno((0, 0, .13), [(.024, 0), (.032, .06), (.028, .06), (.022, .02)], 8, "viga", .95)
    for sg in (-1, 1):
        m.tejado((-sg * (r + .07), -sg * .15, .39), (sg * (r + .07), -sg * .15, .39), (-sg * (r + .07), 0, .53), (sg * (r + .07), 0, .53), grueso=.012)
    for sx in (-1, 1):
        m.cara([V((sx * (r + .02), -.12, .4)), V((sx * (r + .02), .12, .4)), V((sx * (r + .02), 0, .51))], [uvr("tabla", 0, .02), uvr("tabla", .2, .02), uvr("tabla", .1, .1)], (sx, 0, 0), (.8, .8, .8))
    m.viga((-r - .08, 0, .535), (r + .08, 0, .54), .035, .025, tono=.9)
    m.M = M


def rueda(m, c, eje, r=.085):
    eje = V(eje).normalized()
    a = eje.cross(ARRIBA).normalized()
    b = eje.cross(a)
    R = Matrix((a, b, eje)).transposed()
    m.torno(c, [(r * .8, -.012), (r, -.012), (r * 1.02, 0), (r, .012), (r * .8, .012), (r * .8, -.012)], 14, "viga", .85, giro=R)
    m.torno(c, [(r * 1.0, -.013), (r * 1.05, -.012), (r * 1.05, .012), (r * 1.0, .013)], 14, "hierro", .95, giro=R)
    m.tubo(V(c) - eje * .022, V(c) + eje * .022, .02, n=8, tono=.95)
    for i in range(8):
        d = a * math.cos(math.pi * i / 4) + b * math.sin(math.pi * i / 4)
        m.viga(V(c) + d * .015, V(c) + d * r * .85, .01, .013, arriba=eje, bisel=0, caps=False)


def carro(m, c, giro=0.0, heno=True):
    M = m.M
    m.M = M @ en(c[0], c[1], giro)
    z = .105
    l, w = .36, .2
    for k in range(4):
        y = -w / 2 + w * (k + .5) / 4
        m.viga((-l / 2, y, z), (l / 2, y, z), w / 4 - .003, .014, reg="tabla", bisel=.1)
    for sg in (-1, 1):
        for h in (.03, .075):
            m.viga((-l / 2, sg * (w / 2), z + h), (l / 2, sg * (w / 2 + .008), z + h), .011, .034, reg="tabla", bisel=.12)
        for x in (-l / 2 + .02, 0, l / 2 - .02):
            m.viga((x, sg * (w / 2 + .012), z - .02), (x, sg * (w / 2 + .022), z + .115), .016, .018, arriba=V((1, 0, 0)), bisel=.15)
        m.viga((l / 2 - .08, sg * .06, z - .015), (l / 2 + .3, sg * .075, .03), .02, .022, tono=1.1, segs=2, combado=.004)
        rueda(m, (-.05, sg * (w / 2 + .045), .088), (0, sg, 0))
    m.viga((-l / 2, -w / 2, z + .05), (-l / 2, w / 2, z + .05), .012, .08, reg="tabla", bisel=.12)
    m.tubo((-.05, -w / 2 - .05, .088), (-.05, w / 2 + .05, .088), .012, n=6)
    if heno:
        def f(i, j):
            x, y = -l / 2 + .01 + (l - .03) * i / 7, -w / 2 + .008 + (w - .016) * j / 5
            bx, by = math.sin(math.pi * i / 7), math.sin(math.pi * j / 5)
            hh = .1 * (bx * by) ** .5 * (1 + .5 * ruido((x, y, 0), 11, 4))
            return V((x, y, z + .035 + hh)), uvr("paja", 1 + x, .2 + y), (1.12, 1.08, .92)
        m.grilla(f, 7, 5)
        for _ in range(22):
            mecha(m, V((m.r.uniform(-l / 2, l / 2) * .8, m.r.uniform(-w / 2, w / 2) * .85, z + .09)), .06)
    m.M = M


def mecha(m, p, l, tono=1.1):
    """Unas hebras de paja sueltas."""
    if malla.BAJO:
        return
    d = V((m.r.uniform(-1, 1), m.r.uniform(-1, 1), m.r.uniform(-.1, .9))).normalized()
    lat = d.orthogonal().normalized() * .005
    u = m.r.uniform(0, 4)
    t = tono * m.r.uniform(.8, 1.2)
    for s in (1, -1):
        m.cara([p - lat, p + lat, p + d * l], [uvr("paja", u, .4), uvr("paja", u + .015, .4), uvr("paja", u + .008, .4 + l)], d.orthogonal() * s, (t, t, t * .9))


def parva(m, c, r=.17, h=.34):
    """Parva de heno con su palo al medio."""
    c = V(c)
    m.tubo(c, c + ARRIBA * (h + .1), .014, .01, 6)
    n, k = 12, 7
    pf = [(1.0, 0), (1.06, .18), (.98, .4), (.8, .6), (.55, .8), (.28, .94), (.06, 1)]

    def f(i, j):
        a = 2 * math.pi * i / n
        q, z = pf[j]
        a_ = a if i < n else 0
        rr = r * q * (1 + .12 * ruido((math.cos(a_), math.sin(a_), z * 2), 1.6, 3))
        return c + V((rr * math.cos(a), rr * math.sin(a), h * z)), uvr("paja", a * r * 1.1, .02 + (1 - z) * .5), (1.05, 1.0, .85)
    m.grilla(f, n, k - 1, hacia=lambda p: V((p[0] - c.x, p[1] - c.y, .3)))
    for _ in range(30):
        a, z = m.r.uniform(0, 6.28), m.r.uniform(0, .7)
        mecha(m, c + V((math.cos(a) * r * (1 - z * .6), math.sin(a) * r * (1 - z * .6), h * z)), .05)


def tendedero(m, a, b, z=.34, telas=4):
    """Cuerda con ropa tendida entre dos palos."""
    a, b = V((a[0], a[1], 0)), V((b[0], b[1], 0))
    for p, s in ((a, -1), (b, 1)):
        t = p + V((0, 0, z)) + (b - a).normalized() * s * .02
        m.tubo(p, t, .013, .01, 5)
        m.tubo(t - ARRIBA * .03 + (b - a).normalized().cross(ARRIBA) * .03, t - ARRIBA * .03 - (b - a).normalized().cross(ARRIBA) * .03, .007, n=4)
    d = (b - a)
    L = d.length
    d.normalize()
    n = d.cross(ARRIBA)
    comba = .035
    y = lambda t: a.lerp(b, t) + ARRIBA * (z - .02 - comba * math.sin(math.pi * t))
    for i in range(6):
        m.tubo(y(i / 6), y((i + 1) / 6), .003, n=3, reg="cuerda", caps=(False, False))
    x = .1
    tonos = [(1.15, 1.13, 1.08), (.75, .82, .95), (1.1, .95, .75), (1.12, 1.1, 1.02), (.95, .62, .5)]
    for k in range(telas):
        w = m.r.uniform(.09, .15)
        h = m.r.uniform(.1, .17)
        if x + w / L > .95:
            break
        t = tonos[k % len(tonos)]
        fase = m.r.uniform(0, 6)
        for s in (1, -1):
            def f(i, j):
                q, r_ = i / 3, j / 4
                p = y(x + (w / L) * q)
                return p - ARRIBA * (h * r_) + n * (.012 * r_ * math.sin(fase + q * 4 + r_ * 2) + .001 * s), uvr("lienzo", .02 + .16 * q, .02 + .3 * r_), t
            m.grilla(f, 3, 4, hacia=n * s)
        x += w / L + .05


def mastil(m, c, h=1.75, r=.022):
    """Asta con bola dorada, como la bandera del original. La tela va aparte, con viento."""
    c = V(c)
    for i in range(5):
        a = 2 * math.pi * i / 5
        m.bloque(c + V((math.cos(a) * .055, math.sin(a) * .055, .02)), (.06, .05, .055), "mampo", .014, a, jit=.006, sin=("z-",))
    m.tubo(c, c + ARRIBA * h, r, r * .72, 8, tono=(1.25, 1.02, .7), segs=3, combado=.006)
    m.torno(c + ARRIBA * (h - .01), [(r * .8, 0), (r * 1.4, .01), (r * .9, .025), (r * 1.7, .05), (r * 1.95, .075), (r * 1.6, .1), (r * .5, .118), (0.001, .165)], 9, "hierro", 1.6)
    for z in (h - .06, h - .33):
        m.torno(c + ARRIBA * z, [(r * .95, 0), (r * 1.1, .008), (r * .95, .016)], 8, "hierro", 1.4)


def bandera(nombre="bandera", l=.90, h=.36, reg="tela", cola=.26):
    """Banderín en cola de golondrina, con el borde deshilachado; nace en el origen y va hacia +X. El viento lo mueve el material. cola = cuánto entra
    el corte de la punta: 0, recta."""
    m = Malla(5)
    nu, nv = 14, 6
    lw, lh = REG[reg][2] / PX, REG[reg][3] / PX
    dien = [m.r.uniform(0, .05) for _ in range(nv + 1)]

    def p(s, t):
        corte = cola * (1 - abs(2 * t - 1)) + dien[round(t * nv)] * (s > .99)
        return V((l * s * (1 - corte * s ** 3), 0, (.5 - t) * h * (1 - .26 * s)))
    for lado in (1, -1):
        def f(i, j):
            s, t = i / nu, j / nv
            return p(s, t) + V((0, -.001 * lado, 0)), uvr(reg, .012 + s * (lw - .024), .012 + t * (lh - .024)), (1, 1, 1)
        m.grilla(f, nu, nv, hacia=(0, -lado, 0))
    m.A = [1.0] * len(m.P)
    return m


def gallina(m, c, giro=0.0, blanca=True, picando=False):
    """Gallina de unas pocas caras: a distancia de juego es una pinta que da vida."""
    M = m.M
    m.M = M @ en(c[0], c[1], giro, 0, 1.0)
    t = (1.25, 1.2, 1.1) if blanca else (.85, .5, .3)
    G = Matrix.Rotation(math.radians(78), 3, 'X')
    m.torno((0, .034, .045), [(.002, 0), (.018, .008), (.028, .03), (.024, .05), (.012, .066), (.003, .072)], 7, "lienzo", t, giro=G)
    z, y = (.03, -.052) if picando else (.082, -.036)
    m.tubo((0, -.022, .052), (0, y, z), .013, .009, 5, "lienzo", t)
    m.torno((0, y - .004, z - .008), [(.002, 0), (.011, .008), (.009, .018), (.002, .022)], 6, "lienzo", t)
    m.cara([V((0, y - .006, z + .010)), V((0, y + .010, z + .012)), V((0, y + .002, z + .024))], [uvr("lienzo", .05, .1)] * 3, (1, 0, 0), (1.3, .12, .08))
    m.cara([V((0, y - .006, z + .010)), V((0, y + .010, z + .012)), V((0, y + .002, z + .024))], [uvr("lienzo", .05, .1)] * 3, (-1, 0, 0), (1.3, .12, .08))
    m.cara([V((-.004, y - .012, z)), V((.004, y - .012, z)), V((0, y - .024, z - .004))], [uvr("oro", .05, .1)] * 3, (0, -.3, 1))
    for s in (1, -1):       # cola
        m.cara([V((-.010, .036, .055)), V((.010, .036, .055)), V((0, .070, .098))], [uvr("lienzo", .05, .1), uvr("lienzo", .1, .1), uvr("lienzo", .07, .15)], (0, -.4 * s, 1 * s), tuple(q * .8 for q in t))
        m.tubo((s * .008, .004, 0), (s * .008, .006, .026), .003, n=3, reg="oro", caps=(False, False))
    m.M = M


def horno(m, c, giro=0.0, r=.13):
    """Horno de barro del pueblo, con su base de piedra, la boca negra de hollín y la pala al costado."""
    M = m.M
    m.M = M @ en(c[0], c[1], giro)
    k = 7 if malla.BAJO else 11
    for i in range(k):
        a = 2 * math.pi * i / k
        m.roca((math.cos(a) * r * .95, math.sin(a) * r * .95, .012), .046, 1.0, m.r.uniform(.6, .9))
    n = 7 if malla.BAJO else 12
    pf = [(1.0, .03), (1.02, .09), (.86, .16), (.55, .215), (.18, .24), (.02, .243)]

    def f(i, j):
        a = 2 * math.pi * i / n
        a_ = a if i < n else 0
        q, z = pf[j]
        rr = r * q * (1 + .05 * ruido((math.cos(a_), math.sin(a_), z * 9), 1.7, 4))
        return V((rr * math.cos(a), rr * math.sin(a), z)), uvr("revoque", 2.2 + a * r, .02 + (.243 - z) * 1.2), (.86, .70, .52)
    m.grilla(f, n, len(pf) - 1, hacia=lambda p: V((p[0], p[1], .05)))
    o = V((0, -r * 1.02, .05))
    m.cara([o + V((x, 0, z)) for x, z in ((-.05, 0), (.05, 0), (.05, .05), (.03, .08), (-.03, .08), (-.05, .05))], [uvr("hueco", .1, .05)] * 6, (0, -1, .2))
    m.mancha((0, -r * .95, .16), "hollin", .10, 0, .95)
    m.viga((r + .05, -.10, .01), (r + .02, .02, .34), .010, .012, bisel=0, tono=1.3)
    m.bloque((r + .055, -.115, .02), (.05, .012, .07), "tabla", 0, .2, (.25, 0), tono=1.3)
    m.M = M


def yuyo(m, c, h=.07, hojas=6):
    """Mata de pasto alto: rompe la línea entre pared y suelo."""
    c = V((c[0], c[1], c[2] if len(c) > 2 else 0))
    if malla.BAJO:
        h, hojas = h * 1.15, 3
    g = m.r.uniform(.95, 1.35)
    for _ in range(hojas):
        a = m.r.uniform(0, 6.28)
        d = V((math.cos(a), math.sin(a), 0))
        lat = V((-d.y, d.x, 0)) * h * m.r.uniform(.07, .12)
        b = c + d * m.r.uniform(0, h * .35)
        p = b + d * h * m.r.uniform(.2, .6) + ARRIBA * h * m.r.uniform(.6, 1.1)
        u = m.r.uniform(.02, .4)
        nn = (ARRIBA + d * .3).normalized()
        t = (g * 1.08, g * .92, g * .8)
        for s in (1, -1):
            m.cara([b - lat, b + lat, p][::s], [uvr("hoja", u, .3), uvr("hoja", u + .04, .3), uvr("hoja", u + .02, .05)][::s], d * s, ([tuple(q * .6 for q in t)] * 2 + [t])[::s], normales=[nn] * 3)
