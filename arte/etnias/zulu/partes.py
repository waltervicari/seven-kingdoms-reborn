"""Las partes de las casas zulúes: la cúpula de paja por cursos (iqukwane), su nudo, la boca de la puerta, el faldón de cañas, el biombo, el pilar de barro
con su faja, el escudo, el granero en alto, las vasijas y las vacas. Las usan viviendas.py y las variantes de los edificios. Importar después de etnia.abrir().

De los dibujos de 1997 salen la silueta (una cúpula alta; en las medianas, un faldón claro abajo; en las grandes, dos cuerpos con una cornisa clara), las
hiladas marcadas de paja crema con la junta parda, las costillas y la punta oscura de hollín. De la sede: el pico, las costillas gruesas, los pilares de
barro con la faja del reino, los escudos y la pared baja y oscura. De la historia, con qué se hacía: varas curvadas y atadas, paja sujeta con sogas trenzadas
de hierba, un nudo que cierra la punta, y una puerta baja en arco, tejida.
Medidas en casilleros, frente al sur (-Y), Z arriba. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import bisect
import math

from mathutils import Matrix

import malla
import objetos as ob
from atlas import se_repite
from malla import ARRIBA, V, alto_reg, ancho_reg, pieza, por, ruido, terna, uvr

CREMA, MIEL, TOSTADA = (1.18, 1.06, .89), (1.13, .93, .67), (1.02, .80, .55)      # la paja: la de los dibujos chicos, la de la sede y la vieja
JUNTA = (.46, .30, .19)          # lo que se ve entre un curso y otro
HOLLIN = (.20, .17, .14)
PALO, PALO_OSCURO, SOGA = (.92, .68, .48), (.60, .42, .30), (.58, .40, .26)
CAL = (1.30, 1.23, 1.10)
SUR = -math.pi / 2


def suave(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def mez(a, b, t):
    a, b = terna(a), terna(b)
    return tuple(p + (q - p) * t for p, q in zip(a, b))


# ---------- la cúpula ----------
class Forma:
    """El perfil de una cúpula. n = qué tan llena es (2, media naranja; 2,6, casi un pan); pico = de 0, redonda, a 1, en ojiva, como las de la sede.
    s va de 0, la punta, a 1, el pie, parejo a lo largo de la paja; a es el ángulo, con el sur en -90 grados."""

    def __init__(f, R, H, n=2.1, pico=0.0, c=(0, 0, 0), costillas=10, acolchado=.014, sem=1.0):
        f.R, f.H, f.c, f.costillas, f.acolchado, f.sem = R, H, V(c), costillas, acolchado, sem
        rho, q = (R * R + H * H) / (2 * R), []
        for i in range(401):
            h = math.cos(math.pi / 2 * i / 400)
            elipse, ojiva = R * max(0.0, 1 - h ** n) ** (1 / n), math.sqrt(max(0.0, rho * rho - (h * H) ** 2)) + R - rho
            q.append(((1 - pico) * elipse + pico * max(0.0, ojiva), h * H))
        f.q, f.L = q, [0.0]
        for a, b in zip(q, q[1:]):
            f.L.append(f.L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        f.largo = f.L[-1]

    def perfil(f, s):
        """Radio, altura y para dónde mira (afuera, arriba)."""
        x = min(1.0, max(0.0, s)) * f.largo
        i = min(399, max(0, bisect.bisect_right(f.L, x) - 1))
        t = (x - f.L[i]) / max(1e-9, f.L[i + 1] - f.L[i])
        (r0, z0), (r1, z1) = f.q[i], f.q[i + 1]
        d = max(1e-9, math.hypot(r1 - r0, z1 - z0))
        return r0 + (r1 - r0) * t, z0 + (z1 - z0) * t, (z0 - z1) / d, (r1 - r0) / d

    def en_z(f, z):
        """La s que está a esa altura."""
        lo, hi = 0.0, 1.0
        for _ in range(30):
            m = (lo + hi) / 2
            lo, hi = (m, hi) if f.perfil(m)[1] > z else (lo, m)
        return lo

    def sobre(f, a, s, e=0.0, liso=False):
        """El punto de la paja, a e casilleros para afuera. Entre costilla y costilla la paja se hincha; liso = sin eso."""
        r, z, nr, nz = f.perfil(s)
        if not liso:
            e += f.acolchado * abs(math.sin(f.costillas * (a - math.pi / 2) / 2)) ** .8 * min(1.0, s * 3)
        r *= 1 + .020 * ruido((math.cos(a) * 1.1, math.sin(a) * 1.1, z), 1.4, f.sem)
        return f.c + V(((r + e * nr) * math.cos(a), (r + e * nr) * math.sin(a), z + e * nz))

    def hacia(f, p):
        return V((p[0] - f.c.x, p[1] - f.c.y, (p[2] - f.c.z) * .8 + .02))


@pieza
def paja(m, F, cursos=8, tono=MIEL, hollin=(.12, .50), labio=.029, hasta=1.0, desde=0.0, mechas=1.0, partes=4):
    """La cubierta: cada curso pisa al de abajo y termina en un labio que hace sombra, y eso dibuja las hiladas. hollin = entre qué dos s se aclara la punta
    ahumada. desde, hasta = qué pedazo del perfil, para apilar dos cuerpos o terminar en un faldón. partes = en cuántas caras se
    dobla la paja entre dos costillas, de cerca. Las hiladas y las sogas van también de lejos: son lo que dice que es zulú y no vikinga."""
    A0, t0 = math.pi / 2, terna(tono)
    for k in range(cursos):
        s0, s1 = desde + (hasta - desde) * k / cursos, desde + (hasta - desde) * (k + 1) / cursos
        nu = F.costillas * (2 if malla.BAJO else partes)
        if F.perfil(s1)[0] < .17:
            nu = F.costillas * (1 if malla.BAJO else 2)
        filas = (0.0, .34, 1.0) if malla.BAJO or partes < 4 else (0.0, .30, .75, 1.0)
        rm = F.perfil(s0 * .35 + s1 * .65)[0]
        alto = (s1 - s0) * F.largo + .03
        u0, v0, g = m.r.uniform(0, 4), m.r.uniform(.01, max(.011, alto_reg("hierba") - alto - .02)), m.r.uniform(.91, 1.08)
        tinte = (1.0, m.r.uniform(.95, 1.02), m.r.uniform(.88, 1.04))
        sem = F.sem + k * 1.7
        ultimo = k == cursos - 1

        def corte(a):                      # el borde desparejo de cada curso
            return s1 + (.10 if ultimo else .16) * (s1 - s0) * ruido((math.cos(a) * 5, math.sin(a) * 5, k), 1.0, sem) * (0 if ultimo else 1)

        def tinta(a, s, q):
            c = mez(HOLLIN, (1, 1, 1), suave(*hollin, s + .05 * ruido((math.cos(a) * 2, math.sin(a) * 2, s * 4), 1.0, sem)))
            return por(por(t0, tinte), por(c, g * q * (1 + .12 * ruido((math.cos(a) * 3, math.sin(a) * 3, s * 7), 1.0, sem + 5))))

        def f(i, j):
            a, q = A0 + 2 * math.pi * i / nu, filas[j]
            arriba = max(desde, s0 - (.014 if k else 0))
            s = arriba + (corte(a) - arriba) * q
            e = .004 + (labio - .004) * q ** .8 + .006 * ruido((math.cos(a) * 6, math.sin(a) * 6, s * 9), 1.0, sem)
            return F.sobre(a, s, e), uvr("hierba", u0 + 2 * math.pi * rm * i / nu, v0 + alto * q), tinta(a, s, .54 + .56 * min(1, q * 1.7))
        m.grilla(f, nu, len(filas) - 1, hacia=F.hacia)

        def labio_(i, j):
            p, uv, c = f(i, len(filas) - 1)
            if j == 0:
                return p, uvr("corte", .02 + .30 * (i % 4), .006), por(c, .58)
            a = A0 + 2 * math.pi * i / nu
            return F.sobre(a, corte(a) - .004, -.012), uvr("corte", .02 + .30 * (i % 4), .06), por(por(c, JUNTA), .70)
        r1, z1, nr, nz = F.perfil(min(.995, s1))
        m.grilla(labio_, nu, 1, hacia=lambda p: V(((p[0] - F.c.x) * nz * 2, (p[1] - F.c.y) * nz * 2, -nr * .6)) + F.hacia(p) * .05)
        if not ultimo and rm > .12:
            ss, ancho, filas_ = s1 - .26 * (s1 - s0), (.013 if malla.BAJO else .009) / F.largo, 1 if malla.BAJO else 2

            def soga(i, j):
                a = A0 + 2 * math.pi * i / nu
                if malla.BAJO:
                    return F.sobre(a, ss + (j - .5) * ancho, labio * .86 + .007), uvr("cuerda", (u0 + rm * 6.28 * i / nu) % 1.0, .03 + .05 * j), por(tinta(a, ss, 1), por(SOGA, .80))
                return F.sobre(a, ss + (j - 1) * ancho, labio * .86 + (.012 if j == 1 else .002)), uvr("cuerda", (u0 + rm * 6.28 * i / nu) % 1.0, .02 + .04 * j), por(tinta(a, ss, 1), por(SOGA, 1.0 if j == 1 else .55))
            m.grilla(soga, nu, filas_, hacia=F.hacia)
        if malla.BAJO:
            continue
        for _ in range(int(mechas * (5 + 14 * rm))):
            a, l = m.r.uniform(0, 6.28), m.r.uniform(.025, .055)
            s = corte(a)
            p, lat = F.sobre(a, s - .006, labio * .9), V((-math.sin(a), math.cos(a), 0)) * m.r.uniform(.004, .008)
            d = (F.sobre(a, min(1, s + .03), labio * .9) - F.sobre(a, s - .01, labio * .9)).normalized() + F.hacia(p).normalized() * m.r.uniform(.0, .5) + lat * m.r.uniform(-60, 60)
            u = m.r.uniform(0, 4)
            m.cara([p - lat, p + lat, p + d.normalized() * l], [uvr("hierba", u, .3), uvr("hierba", u + .02, .3), uvr("hierba", u + .01, .36)], F.hacia(p), tinta(a, s, m.r.uniform(.8, 1.15)))


@pieza
def varas(m, F, r=.011, tono=PALO, desde=.05, hasta=1.0, sale=.024, hollin=(.08, .40), reg="viga"):
    """Las costillas: una vara (o una trenza) por gajo, de la punta al pie, por afuera de la paja."""
    n, caras = (4, 2) if malla.BAJO else (11, 4)
    r = r * (1.25 if malla.BAJO else 1)
    al = min(alto_reg(reg) - .02, .05)
    for k in range(F.costillas):
        a, g, u0 = math.pi / 2 + 2 * math.pi * k / F.costillas, m.r.uniform(.84, 1.14), m.r.uniform(.02, .2)
        tuerce, v0 = m.r.uniform(-.03, .03), m.r.uniform(.005, max(.006, alto_reg(reg) - al - .01))
        lat = V((-math.sin(a), math.cos(a), 0))

        def f(i, j):
            s = desde + (hasta - desde) * i / n
            b = math.pi * (j / caras)
            aa = a + tuerce * math.sin(s * 5)
            c = mez(por(HOLLIN, 1.1), (1, 1, 1), suave(*hollin, s))
            return F.sobre(aa, s, sale + math.sin(b) * r, True) + lat * (math.cos(b) * r), uvr(reg, u0 + F.largo * .8 * i / n, v0 + al * j / caras), por(por(tono, c), g * (.62 + .46 * math.sin(b)))
        m.grilla(f, n, caras, hacia=F.hacia)


@pieza
def nudo(m, F, tipo="nudo", tono=None, reg="hierba"):
    """Con qué se cierra la punta: un atado bajo y ahumado ("nudo"), o la espiga larga de las casas grandes ("espiga"). reg = "cordones", del color del reino."""
    p = F.sobre(0, 0, 0, True)
    t = tono or (.32, .26, .21)
    if tipo == "nudo":
        m.torno(p, [(.100, -.030), (.086, .010), (.045, .026), (.054, .046), (.036, .066), (.012, .100), (.001, .112)], 10, "hierba", t)
        n = 0 if malla.BAJO else 9
    else:
        m.torno(p, [(.085, -.030), (.064, .016), (.040, .036), (.048, .058), (.030, .085), (.020, .150), (.001, .235)], 10, reg, t)
        n = 0 if malla.BAJO else 5
    m.torno(p, [(.044, .022), (.056, .029), (.044, .038)], 10, "cuerda", (.62, .46, .34))
    for k in range(n):
        a = 2.4 * k
        d = V((math.cos(a) * .55, math.sin(a) * .55, 1)).normalized()
        m.tubo(p + ARRIBA * .045, p + ARRIBA * .045 + d * m.r.uniform(.05, .09), .006, .002, 4, "hierba", por(t, m.r.uniform(.9, 1.4)), caps=(False, False))


def _arco(w, h, n):
    """Medio contorno de una puerta en arco, de la izquierda a la derecha."""
    r = w / 2
    return [(-r, 0)] + [(-r * math.cos(math.pi * i / n), h - r + r * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(r, 0)]


@pieza
def boca(m, F, w=.23, h=.29, a=SUR, sale=.05, puerta="mimbre", marco=(.74, .56, .40), grueso=.045, umbral=True, tono_puerta=(.86, .62, .50)):
    """La puerta: un arco bajo que sale de la paja como una visera, y adentro una hoja tejida ("mimbre") o la entrada a oscuras ("hueco"). Había que entrar gateando."""
    M = m.M
    m.M = M @ Matrix.Translation(F.c) @ Matrix.Rotation(a + math.pi / 2, 4, 'Z')
    n = 4 if malla.BAJO else 10
    dentro, fuera = _arco(w, h, n), _arco(w + 2 * grueso, h + grueso, n)
    base = F.perfil(F.en_z(.02))[0] + .055
    yf = -(base + sale)
    ys = lambda z: -max(.05, F.perfil(F.en_z(max(.01, z)))[0] - .05)      # hasta dónde entra la visera en la paja
    k, u0 = len(dentro) - 1, m.r.uniform(0, 3)
    t = terna(marco)
    largo = [0.0]
    for p, q in zip(fuera, fuera[1:]):
        largo.append(largo[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
    # la visera
    m.grilla(lambda i, j: (V((fuera[i][0], yf if j == 0 else ys(fuera[i][1]), fuera[i][1])), uvr("hierba", u0 + largo[i], .10 + .22 * j), por(t, 1.10 - .28 * j)), k, 1,
             hacia=lambda p: V((p[0], 0, p[2] - .06)))
    for i in range(k):                              # el canto del frente, y lo de adentro
        A, B, C_, D_ = (V((*q, 0)) for q in (dentro[i], dentro[i + 1], fuera[i + 1], fuera[i]))
        en = lambda q, y: V((q.x, y, q.y))
        g = m.r.uniform(.86, 1.12)
        m.cara([en(A, yf), en(B, yf), en(C_, yf), en(D_, yf)], [uvr("corte", .1 + largo[i], .10), uvr("corte", .1 + largo[i + 1], .10), uvr("corte", .1 + largo[i + 1], .01), uvr("corte", .1 + largo[i], .01)],
               (0, -1, 0), [por(t, .66 * g)] * 2 + [por(t, 1.22 * g)] * 2)
        m.cara([en(A, yf), en(B, yf), en(B, yf + .05), en(A, yf + .05)], [uvr("hierba", u0 + largo[i], .02), uvr("hierba", u0 + largo[i + 1], .02), uvr("hierba", u0 + largo[i + 1], .08), uvr("hierba", u0 + largo[i], .08)],
               V((-(A.x + B.x) / 2, 0, h * .4 - (A.y + B.y) / 2)), por(t, .42))
    ptos = [V((x, yf + .045, z)) for x, z in dentro]
    if puerta == "hueco":
        m.cara(ptos, [uvr("hueco", .3 + p.x, .02 + p.z * .3) for p in ptos], (0, -1, 0), (.8, .7, .62))
    else:
        m.cara(ptos, [uvr("mimbre", u0 + .3 + p.x, .02 + (h - p.z)) for p in ptos], (0, -1, 0), tono_puerta)
        if not malla.BAJO:
            for z in (h * .30, h * .66):
                m.viga((-w * .47, yf + .036, z), (w * .47, yf + .036, z), .012, .020, bisel=.2, tono=PALO_OSCURO, caps=False)
            m.tubo((-.012, yf + .036, 0), (.010, yf + .036, h * .96), .010, .008, 5, tono=PALO_OSCURO, caps=(False, False))
    if umbral:
        q = [V((math.cos(math.pi + math.pi * i / 6) * (w * .5 + .055), yf + .06 + math.sin(math.pi + math.pi * i / 6) * .110, .022)) for i in range(7)]
        m.cara(q, [uvr("barro", 1.0 + p.x, .3 + p.y - yf) for p in q], ARRIBA, (.80, .66, .54))
        for p, s in zip(q, q[1:]):
            m.cara([p, s, s - ARRIBA * .03, p - ARRIBA * .03], [uvr("barro", 1, .1), uvr("barro", 1.05, .1), uvr("barro", 1.05, .13), uvr("barro", 1, .13)], (p + s) / 2 - V((0, yf + .04, 0)), (.70, .62, .54))
    m.M = M


# ---------- cañas ----------
def vuelta(reg, u):
    """u para lo que da la vuelta entera con una franja que no ocupa todo el ancho del atlas: al llegar al borde vuelve por donde vino, en espejo, y no se pasa
    a la franja de al lado. Los puntos y los triángulos son los mismos; la que se repite de costado no lo necesita."""
    if se_repite(reg):
        return u
    L = ancho_reg(reg) - .0025
    u %= 2 * L
    return min(u, 2 * L - u)


@pieza
def faja(m, F, s0, s1, tono=CAL, n=56, prof=.018, sale=.020, reg="canas", oscuras=.16, sogas=2, vuelo=0.0, tapa=True):
    """Un aro de atados de cañas paradas que abraza la cúpula entre s0 (arriba) y s1 (abajo): el faldón claro de las medianas, la cornisa de las grandes
    y, en "cordones", la faja del color del reino. vuelo = cuánto se abre abajo."""
    n = round(n * .60) if malla.BAJO else n
    col = 2 if malla.BAJO else 4
    nu = n * col
    alto = min((s1 - s0) * F.largo, alto_reg(reg) - .03)
    rm = F.perfil((s0 + s1) / 2)[0]
    u0 = m.r.uniform(0, 4) if se_repite(reg) else .02
    gajo = [(m.r.uniform(.84, 1.12) if m.r.random() > oscuras else m.r.uniform(.52, .68), m.r.uniform(-1, 1)) for _ in range(n)]
    cresta = lambda i: math.sqrt(max(0.0, 1 - (2 * ((i % col) / col) - 1) ** 2))
    t = terna(tono)

    def f(i, j):
        a, c = math.pi / 2 + 2 * math.pi * i / nu, cresta(i)
        g, d = gajo[(i % nu) // col]
        g = g if c > .3 else (g + gajo[(i // col - 1) % n][0]) / 2
        borde = d * .012 * c / F.largo
        return F.sobre(a, (s0 if j == 0 else s1) + borde, sale + prof * c + (vuelo if j else 0), True), uvr(reg, vuelta(reg, u0 + 2 * math.pi * rm * i / nu), .012 + alto * j), por(t, g * ((.68 + .36 * c) if malla.BAJO else (.48 + .60 * c)) * (1.05 if j == 0 else .92))
    m.grilla(f, nu, 1, hacia=F.hacia)
    if tapa:
        def g_(i, j):
            p, uv, c = f(i, 0)
            return (p, uv, por(c, .92)) if j == 0 else (F.sobre(math.pi / 2 + 2 * math.pi * i / nu, s0 + .004, -.01, True), uvr(reg, vuelta(reg, u0 + 2 * math.pi * rm * i / nu), .05), por(c, .55))
        m.grilla(g_, nu, 1, hacia=lambda p: ARRIBA + F.hacia(p) * .1)

        def h_(i, j):                       # y el borde de abajo, que hace sombra sobre la paja
            p, uv, c = f(i, 1)
            return (p, uv, por(c, .50)) if j == 0 else (F.sobre(math.pi / 2 + 2 * math.pi * i / nu, min(1, s1 - .004), -.01, True), uvr(reg, vuelta(reg, u0 + 2 * math.pi * rm * i / nu), .10), por(c, .25))
        if s1 < .98:
            m.grilla(h_, nu, 1, hacia=lambda p: -ARRIBA + F.hacia(p) * .1)
    if malla.BAJO:
        sogas = 0
    for k in range(sogas):
        ss, mu = s0 + (s1 - s0) * (k + .5) / sogas if sogas > 1 else (s0 + s1) / 2, F.costillas * 4

        def soga(i, j):
            a = math.pi / 2 + 2 * math.pi * i / mu
            return F.sobre(a, ss + (j - 1) * .010 / F.largo, sale + prof + (.010 if j == 1 else -.004), True), uvr("cuerda", (rm * 6.28 * i / mu) % 1.0, .02 + .04 * j), por(SOGA, 1.0 if j == 1 else .5)
        m.grilla(soga, mu, 2, hacia=F.hacia)


@pieza
def biombo(m, pts, alto=.34, tono=(1.04, .90, .68), paso=.042, reg="canas", varas_=2):
    """El iguma: una pantalla de cañas, curva, que tapa la puerta del viento y de las miradas."""
    pts = [V((*p, 0)) for p in pts]
    L = [0.0]
    for p, q in zip(pts, pts[1:]):
        L.append(L[-1] + (q - p).length)

    def en(d):
        i = min(len(pts) - 2, max(0, bisect.bisect_right(L, d) - 1))
        t = (d - L[i]) / max(1e-6, L[i + 1] - L[i])
        return pts[i].lerp(pts[i + 1], t), (pts[i + 1] - pts[i]).normalized().cross(ARRIBA)
    n = max(3, round(L[-1] / (paso * (1.9 if malla.BAJO else 1))))
    col = 1 if malla.BAJO else 3
    u0, alto_ = m.r.uniform(0, 3), [alto * m.r.uniform(.86, 1.10) for _ in range(n + 1)]
    g = [m.r.uniform(.80, 1.12) for _ in range(n + 1)]
    for lado in (1, -1):
        def f(i, j):
            k, c = min(n, i // col), 1.0 if malla.BAJO else (0.0 if i % col == 0 else 1.0)
            p, nn = en(L[-1] * i / (n * col))
            h = alto_[k] * (.94 if c < .5 else 1)
            return p + nn * lado * (.006 + .009 * c) + ARRIBA * h * j, uvr(reg, vuelta(reg, u0 + L[-1] * i / (n * col)), .012 + (alto_reg(reg) - .03) * (1 - j)), por(tono, g[k] * (.66 + .38 * c if not malla.BAJO else .92) * (1.0 if j else .72) * (1 if lado > 0 else .9))
        m.grilla(f, n * col, 1, hacia=lambda p, s=lado: en_normal(pts, p) * s)
    for k in range(varas_):
        z = alto * (.30, .74)[k]
        for lado in (1, -1):
            q = [en(L[-1] * i / 8) for i in range(0, 9, 4 if malla.BAJO else 1)]
            for (p, a), (r, b) in zip(q, q[1:]):
                m.viga(p + a * lado * .024 + ARRIBA * z, r + b * lado * .024 + ARRIBA * z, .010, .020, bisel=0, caps=False, tono=PALO_OSCURO)


def en_normal(pts, p):
    """Para dónde mira una línea quebrada cerca de un punto."""
    i = min(range(len(pts) - 1), key=lambda k: ((pts[k] + pts[k + 1]) / 2 - V((p[0], p[1], 0))).length)
    return (pts[i + 1] - pts[i]).normalized().cross(ARRIBA)


# ---------- piedra y barro ----------
@pieza
def pirca(m, pts, alto=.17, ancho=.10, tono=(.50, .50, .54)):
    """La pared baja y oscura de la sede: piedra suelta, amontonada."""
    for a, b in zip(pts, pts[1:]):
        a, b = V((*a, 0)), V((*b, 0))
        L, dr = (b - a).length, (b - a).normalized()
        g, n, filas = math.atan2(dr.y, dr.x), max(1, round(L / (.13 if malla.BAJO else .080))), 2 if malla.BAJO else 4
        h = alto / filas
        for f in range(filas):
            for i in range(n):
                if f == filas - 1 and m.r.random() < .16:
                    continue
                q, e = L / n * m.r.uniform(.88, 1.10), m.r.uniform(.72, 1.18)
                m.bloque(a + dr * (L * (i + .5 + .3 * (f % 2)) / n) + ARRIBA * (h * (f + .5)), (q, ancho * (1.05 - .09 * f * (4 / filas)) * m.r.uniform(.9, 1.1), h * 1.06), "mampo", .012, g + m.r.uniform(-.10, .10),
                         (m.r.uniform(-.06, .06), m.r.uniform(-.06, .06)), tono=por(tono, e), jit=.012, sin=("z-",))


@pieza
def poste_de_barro(m, p, r=.048, h=.25, tono=CAL):
    """Los dos postes claros de la entrada, en la sede."""
    m.torno(p, [(r * 1.12, 0), (r, h * .35), (r * .94, h * .85), (r * .70, h * .97), (.001, h)], 9, "barro", por(tono, m.r.uniform(.95, 1.05)))


@pieza
def pilar(m, c, r=.115, h=1.4, faja_=(.56, .69), tono=(1.12, 1.06, .96)):
    """El pilar de barro de la sede: áspero, con una faja de cañas pintada del color del reino, y arriba la punta sin alisar, a terrones, como un hormiguero."""
    c, na, nz, sem = V(c), 9 if malla.BAJO else 16, 11 if malla.BAJO else 22, m.r.uniform(0, 50)
    pf = [(0, 1.20), (.08, 1.05), (.35, .97), (.70, .93), (.78, .86), (.86, .72), (.93, .52), (.98, .30), (1.0, .02)]
    u0 = m.r.uniform(0, 3)

    def radio(t):
        i = next(k for k in range(len(pf) - 1) if t <= pf[k + 1][0] + 1e-9)
        (a, p), (b, q) = pf[i], pf[i + 1]
        return r * (p + (q - p) * (t - a) / (b - a))

    def f(i, j):
        t = j / nz
        a = 2 * math.pi * i / na
        k = .10 + .62 * suave(faja_[1], faja_[1] + .12, t)
        q = radio(t) * (1 + k * ruido((math.cos(a) * 1.7, math.sin(a) * 1.7, t * h * 9), 1.0, sem) + k * .8 * ruido((math.cos(a) * 4, math.sin(a) * 4, t * h * 15), 1.0, sem))
        g = (1 + (.16 + k * .6) * ruido((math.cos(a) * 3, math.sin(a) * 3, t * h * 9), 1.0, sem + 4)) * (1.08 if t > faja_[1] else .96)
        return c + V((q * math.cos(a) + .10 * r * math.sin(t * 5 + sem) * t, q * math.sin(a), h * t)), uvr("barro", u0 + a * r, .01 + .54 * (1 - t)), por(tono, g)
    m.grilla(f, na, nz, hacia=lambda p: V((p[0] - c.x, p[1] - c.y, .02 if p[2] - c.z < h * .9 else .1)))
    z0, z1 = h * faja_[0], h * faja_[1]
    n = 9 if malla.BAJO else 16
    col = 2 if malla.BAJO else 3
    rr = radio(sum(faja_) / 2) + .012
    u1 = m.r.uniform(.02, 1.5)

    def g(i, j):
        a, q = 2 * math.pi * i / (n * col), math.sqrt(max(0.0, 1 - (2 * ((i % col) / col) - 1) ** 2))
        z = (z0, z0, z1, z1)[j]
        d = (-.02, .012 * q, .012 * q, -.02)[j]
        return c + V(((rr + d) * math.cos(a), (rr + d) * math.sin(a), z)), uvr("cordones", u1 + rr * a, .01 + (z1 - z) * .9), por((1, 1, 1), (.70 + .40 * q) * (.6 if j in (0, 3) else 1))
    m.grilla(g, n * col, 3, hacia=lambda p: V((p[0] - c.x, p[1] - c.y, (p[2] - c.z - (z0 + z1) / 2) * .3)))
    m.mancha(c + V((0, -r, z0)), "chorro", .08, .3, .6)


# ---------- escudos, vasijas, cestos ----------
@pieza
def escudo(m, p, n, alto=.40, ancho=.17, ladea=0.0, tono=(1.12, 1.10, 1.04), palo=True):
    """El isihlangu, parado sobre su punta. p = dónde apoya; n = para dónde mira, algo hacia arriba si está recostado. ladea = cuánto se inclina de costado."""
    p, n = V(p), V(n).normalized()
    lat = ARRIBA.cross(n).normalized()
    eje = n.cross(lat).normalized()
    eje, lat = eje * math.cos(ladea) + lat * math.sin(ladea), lat * math.cos(ladea) - eje * math.sin(ladea)
    nu, nv = (6, 2) if malla.BAJO else (12, 6)
    lw, lh = ancho_reg("adarga"), alto_reg("adarga")

    def f(i, j, e=0.0):
        t, q = i / nu, 2 * j / nv - 1
        w = ancho / 2 * math.sin(math.pi * min(1, max(0, .02 + .96 * t))) ** .72
        return p + eje * (alto * t) + lat * (w * q) + n * (.030 * (1 - q * q) * math.sin(math.pi * t) + e), uvr("adarga", .015 + (lw - .03) * t, lh / 2 + (lh / 2 - .015) * q * (w / (ancho / 2))), por(tono, 1.0 - .22 * abs(q))
    m.grilla(f, nu, nv, hacia=n)
    m.grilla(lambda i, j: (f(i, j, -.006)[0], uvr("piel", .1 + .3 * i / nu, .1 + .1 * j / nv), (.62, .54, .46)), nu, nv, hacia=-n)
    if palo:
        m.tubo(p - eje * .02 - n * .012, p + eje * (alto + .075) - n * .012, .009, .008, 5, tono=PALO_OSCURO)
        m.torno(p + eje * (alto + .025) - n * .012, [(.010, 0), (.024, .018), (.022, .045), (.004, .070)], 7, "lienzo", (.98, .84, .62))


@pieza
def vasija(m, c, r=.06, tipo="ukhamba", tono=1.0, tapa=False):
    """Las ollas de cerveza: "ukhamba", la redonda de servir; "imbiza", la grande de hacerla, con cuello."""
    pf = {"ukhamba": [(.50, 0), (.90, .35), (1.0, .80), (.86, 1.25), (.62, 1.52), (.55, 1.50)], "imbiza": [(.45, 0), (.88, .45), (1.0, 1.05), (.82, 1.60), (.58, 1.90), (.64, 2.10), (.56, 2.08)]}[tipo]
    m.torno(c, [(a * r, z * r) for a, z in pf], 12, "olla", por(tono, m.r.uniform(.9, 1.15)))
    z = pf[-1][1] * r
    if tapa:
        m.torno(V(c) + ARRIBA * (z - .004), [(r * .74, 0), (r * .60, r * .16), (.001, r * .30)], 9, "cesto", (1.05, .95, .80))
    else:
        k = 6 if malla.BAJO else 10
        m.cara([V(c) + V((math.cos(6.2832 * i / k) * r * .55, math.sin(6.2832 * i / k) * r * .55, z - .010)) for i in range(k)], [uvr("barro", 1 + .05 * math.cos(i), .2 + .05 * math.sin(i)) for i in range(k)], ARRIBA, (.95, .72, .56))


@pieza
def cesto(m, c, r=.09, alto=1.5, tono=1.0, tapa=True):
    """El ilulu, el canasto panzón donde se guarda el grano. alto = en radios."""
    h = r * alto
    m.torno(c, [(r * .60, 0), (r * .95, h * .25), (r, h * .50), (r * .82, h * .78), (r * .46, h * .96), (r * .40, h)], 14, "cesto", por(tono, m.r.uniform(.95, 1.08)))
    if tapa:
        m.torno(V(c) + ARRIBA * (h - .006), [(r * .50, 0), (r * .44, r * .14), (r * .10, r * .22), (r * .11, r * .34), (.001, r * .38)], 10, "cesto", por(tono, .86))


@pieza
def tarima(m, c, r, z, patas=7, tono=PALO):
    """El piso de palos sobre horquetas donde se levanta un granero o la casa de los escudos."""
    c, n = V(c), 12 if malla.BAJO else 22
    for k in range(patas):
        a = SUR + 2 * math.pi * (k + .5) / patas
        p = c + V((math.cos(a) * r * .84, math.sin(a) * r * .84, 0))
        q = p + V((m.r.uniform(-.02, .02), m.r.uniform(-.02, .02), z - .02))
        m.tubo(p, q, .024, .019, 7, tono=por(tono, m.r.uniform(.85, 1.15)), caps=(False, False), segs=2, combado=.012)
        if not malla.BAJO:
            for sg in (-1, 1):
                m.tubo(q - ARRIBA * .05, q + V((-math.sin(a) * sg * .035, math.cos(a) * sg * .035, .010)), .014, .011, 5, tono=por(tono, m.r.uniform(.85, 1.1)), caps=(False, True))
    pts = [c + V((math.cos(6.2832 * i / n) * r, math.sin(6.2832 * i / n) * r, z + .016)) for i in range(n)]
    m.cara(pts, [uvr("mimbre", 1.0 + (p.x - c.x) * .4, .21 + (p.y - c.y) * .4) for p in pts], ARRIBA, (.95, .82, .68))
    m.cara([p - ARRIBA * .034 for p in pts], [uvr("hueco", .4, .05)] * n, -ARRIBA, (.9, .8, .7))
    m.torno(c + ARRIBA * (z - .020), [(r - .002, 0), (r + .012, .012), (r + .010, .030), (r - .002, .040)], n, "viga", por(tono, .92))
    if malla.BAJO:
        return
    for k in range(13):                    # las puntas de los palos, que asoman por el borde
        y = -r * .92 + 2 * r * .92 * k / 12
        x = math.sqrt(max(0, r * r - y * y))
        for sg in (-1, 1):
            m.tubo(c + V((sg * (x - .06), y, z - .012)), c + V((sg * (x + m.r.uniform(.02, .05)), y, z - .012)), .013, .012, 6, tono=por(tono, m.r.uniform(.85, 1.2)), caps=(False, True))


# ---------- lo de alrededor ----------
@pieza
def pie(m, R, cosas=(), yuyos=9, c=(0, 0)):
    """Yuyos al pie de una pared redonda, y lo que se junta contra ella: [(función, argumentos...)]. Nada adelante de la puerta."""
    for k in range(yuyos):
        a = SUR + .55 + (2 * math.pi - 1.1) * (k + m.r.uniform(.1, .9)) / yuyos
        ob.yuyo(m, (c[0] + math.cos(a) * (R + m.r.uniform(.0, .04)), c[1] + math.sin(a) * (R + m.r.uniform(.0, .04)), 0), m.r.uniform(.05, .09), 5)
    for f, *a in cosas:
        k = a.pop() if a and isinstance(a[-1], dict) else {}
        f(m, *a, **k)


@pieza
def vaca(m, c, giro=0.0, s=.30, reg="piel", echada=False, tono=(1.10, 1.08, 1.04), pastando=False):
    """Una nguni: chica, de lomo recto, a manchas y con los cuernos en lira. s = del pecho a la cola."""
    M = m.M
    m.M = M @ ob.en(c[0], c[1], giro)
    z0 = s * (.20 if echada else .50)
    na = 6 if malla.BAJO else 12
    # x hacia la cola; en cada corte: medio ancho, medio alto, altura del centro
    cortes = [(-.56, .045, .06, .13), (-.50, .11, .16, .08), (-.36, .155, .20, .02), (-.10, .175, .205, .0), (.18, .175, .195, .01), (.40, .145, .17, .035), (.50, .075, .10, .06), (.53, .01, .02, .06)]
    cortes = cortes[1::2] if malla.BAJO else cortes
    cortes = ([(-.56, .03, .04, .10)] + cortes) if malla.BAJO else cortes
    u0, v0 = m.r.uniform(.02, max(.03, ancho_reg(reg) - s * 1.12 - .02)), m.r.uniform(.02, max(.03, alto_reg(reg) - s * 1.2 - .02))

    def f(i, j):
        x, b, h, z = cortes[i]
        a = 2 * math.pi * j / na
        y, k = math.sin(a), math.cos(a)
        return V((x * s, y * b * s * (1.12 if k < 0 else 1), z0 + (z + k * h) * s)), uvr(reg, u0 + (x + .56) * s, v0 + s * 1.15 * abs(((j / na + .5) % 1) - .5) * 2), por(tono, .86 + .18 * k)
    m.grilla(f, len(cortes) - 1, na, hacia=lambda p: V((0, p[1], p[2] - z0)))
    # cuello y cabeza
    p0 = V((-.47 * s, 0, z0 + .10 * s))
    p1 = V((-.72 * s, .0, z0 + (-.22 if pastando else .26) * s))
    d = V((-.62, 0, -.78)) if not pastando else V((-.5, 0, -.86))
    m.tubo(p0, p1, .115 * s, .080 * s, 8, reg, por(tono, .96), caps=(False, False))
    m.tubo(p1 - d.normalized() * .06 * s, p1 + d.normalized() * .13 * s, .078 * s, .062 * s, 8, reg, por(tono, .98), caps=(True, False))
    m.tubo(p1 + d.normalized() * .12 * s, p1 + d.normalized() * .20 * s, .060 * s, .048 * s, 8, "pinta" if reg == "pinta" else "piel", (.34, .28, .26), caps=(False, True))
    for sg in (-1, 1):
        h0 = p1 - d.normalized() * .04 * s + V((0, sg * .05 * s, .05 * s))
        h1 = h0 + V((-.02, sg * .17, .13)) * s
        h2 = h1 + V((-.05, -sg * .02, .20)) * s
        m.tubo(h0, h1, max(.0062, .030 * s), max(.0061, .024 * s), 5, "lienzo", (1.0, .94, .80), caps=(False, False))
        m.tubo(h1, h2, max(.0061, .024 * s), .002, 5, "lienzo", (.34, .29, .25), caps=(False, False))
        if not malla.BAJO:
            o = h0 + V((.01, sg * .02, -.05)) * s
            m.cara([o, o + V((-.02, sg * .13, -.05)) * s, o + V((.03, sg * .08, -.08)) * s], [uvr(reg, .1, .1), uvr(reg, .14, .1), uvr(reg, .12, .14)], (-1, 0, .4), por(tono, .8))
            m.cara([o, o + V((-.02, sg * .13, -.05)) * s, o + V((.03, sg * .08, -.08)) * s], [uvr(reg, .1, .1), uvr(reg, .14, .1), uvr(reg, .12, .14)], (1, 0, -.4), por(tono, .7))
    if echada:
        for sg in (-1, 1):
            m.tubo((-.34 * s, sg * .13 * s, .05 * s), (-.60 * s, sg * .09 * s, .035 * s), .036 * s, .026 * s, 6, reg, por(tono, .86))
            m.tubo((.36 * s, sg * .13 * s, .10 * s), (.14 * s, sg * .20 * s, .035 * s), .060 * s, .030 * s, 6, reg, por(tono, .86))
    else:
        for x, k in ((-.38, 1), (.38, 1)):
            for sg in (-1, 1):
                q = V((x * s + m.r.uniform(-.05, .05) * s, sg * .10 * s, 0))
                m.tubo((x * s, sg * .10 * s, z0 - .04 * s), q, .050 * s, .024 * s, 6, reg, por(tono, .82), caps=(False, False))
    a = V((.51 * s, 0, z0 + .10 * s))
    m.tubo(a, a + V((.05 * s, .02 * s, -.36 * s if not echada else -.24 * s)), max(.0062, .018 * s), max(.0061, .012 * s), 4, reg, por(tono, .7), caps=(False, False))
    m.M = M


@pieza
def ramas(m, pts, alto=.15, tono=(.92, .72, .54), paso=.075, espinas=20):
    """El cerco del corral: palos parados y ramas de espino cruzadas."""
    for a, b in zip(pts, pts[1:]):
        a, b = V((*a, 0)), V((*b, 0))
        n = max(1, round((b - a).length / (paso * (1.6 if malla.BAJO else 1))))
        for i in range(n):
            p = a.lerp(b, (i + .5) / n)
            q = V((m.r.uniform(-.035, .035), m.r.uniform(-.035, .035), alto * m.r.uniform(.8, 1.25)))
            m.tubo(p, p + q, .013, .008, 5, tono=por(tono, m.r.uniform(.75, 1.2)), caps=(False, not malla.BAJO))
        e = (b - a) * .10
        for z in (.45, .85) if malla.BAJO else (.30, .55, .85):
            j = lambda: V((m.r.uniform(-.012, .012), m.r.uniform(-.012, .012), alto * m.r.uniform(-.12, .12)))
            m.tubo(a - e + ARRIBA * alto * z + j(), b + e + ARRIBA * alto * z + j(), .012, .008, 5, tono=por(tono, m.r.uniform(.7, 1.15)), caps=(False, False), combado=.01)
        if malla.BAJO:
            continue
        for _ in range(round((b - a).length * espinas)):
            p = a.lerp(b, m.r.random()) + ARRIBA * alto * m.r.uniform(.15, .8)
            d = V((m.r.uniform(-1, 1), m.r.uniform(-1, 1), m.r.uniform(-.2, 1))).normalized()
            m.tubo(p, p + d * m.r.uniform(.05, .10), .007, .003, 4, tono=por(tono, m.r.uniform(.7, 1.1)), caps=(False, False))
