"""Las piezas con que se arma todo lo griego: el techo de teja en alas alrededor de un patio, paredes encaladas con zócalo de piedra, puertas y ventanas
con marco de piedra, columnas dóricas, frontones, parras, ánforas. Cada parte es una función, con la malla primero.

De dónde sale: la silueta, de las doce casas del mapa (I_TOWN.RES), que son todas un anillo de teja con el patio al medio; las columnas, los frontones
y los remates, de la sede y su lámina. Los materiales, de las casas griegas de verdad (Olinto, Priene, las granjas del Ática): zócalo de piedra, adobe
encalado, teja lacónica de canal ancha y cobija redonda, pocas ventanas a la calle y todo mirando al patio. Se importa después de etnia.abrir().
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import casas as C
import malla
import objetos as ob
import obra as O
from atlas import PX
from datos import COBIJAS, HILADA
from malla import ARRIBA, V, pieza, por, ruido, terna, uvr

PASO = 2048 / COBIJAS / PX          # de una cobija a la otra, en casilleros
LARGO = HILADA / PX                 # lo que se ve de cada teja
SOL, TOSTADA, ROJIZA, VIEJA = (1.16, 1.14, 1.10), (1.14, 1.06, .96), (1.14, .98, .88), (.96, .90, .86)      # tejas
BLANCA, CREMA, OCRE, SOMBRA = (1.14, 1.08, .97), (1.13, 1.04, .89), (1.10, .97, .78), (.90, .85, .77)         # cal
MARMOL, PIEDRA, LOSA = (1.34, 1.31, 1.24), (1.26, 1.20, 1.06), (1.22, 1.19, 1.12)
MADERA, CEDRO = (1.10, .84, .62), (1.05, .72, .48)
HOJA, OLIVA, VID = (.62, .86, .30), (1.02, 1.00, .98), (.62, .92, .32)


# ---------- el techo ----------
@pieza
def aguada(m, a0, a1, c0, c1, tono=1.0, esp=.034, hund=.008, sem=1.0, costados=False):
    """Un agua de teja lacónica, entre el alero a0-a1 y la cumbrera c0-c1, de izquierda a derecha mirándola de frente. La cumbrera puede ser más corta (el
    lado de afuera de un anillo) o más larga que el alero (el del patio). Las cobijas modeladas caen justo sobre las pintadas; de cerca, teja por teja."""
    a0, a1, c0, c1, t = V(a0), V(a1), V(c0), V(c1), terna(tono)
    W, d = (a1 - a0).length, (a1 - a0).normalized()
    izq, der = (c0 - a0).dot(d), W - (c1 - a0).dot(d)
    sube = (c0 - a0) - d * izq
    S = sube.length
    fuera = d.cross(sube).normalized()
    fuera = fuera if fuera.z > 0 else -fuera

    def pos(x, q, e=0.0):
        """x a lo largo del alero, desde a0; q de 0, la cumbrera, a 1, el alero."""
        p = a0 + sube * (1 - q) + d * x
        s = min(1, max(0, x / W))
        return p + fuera * e + ARRIBA * ((.005 * ruido(p, 3.0, sem) - hund * math.sin(math.pi * s)) * math.sin(math.pi * q))
    xl, xr = (lambda q: izq * (1 - q)), (lambda q: W - der * (1 - q))
    xa, xb = min(0, izq), max(W, W - der)
    n = max(1, int((xb - xa - .02) / PASO))
    x0 = (xa + xb) / 2 - n * PASO / 2                # donde empieza la primera columna de tejas
    u0 = PASO * m.r.randrange(COBIJAS)
    nu, nv = max(1, round(W / .5)) if malla.BAJO else max(2, round(W / .16)), 1 if malla.BAJO else 3

    def canales(i, j):
        q = j / nv
        x = xl(q) + (xr(q) - xl(q)) * i / nu
        return pos(x, q, esp), uvr("teja", u0 + x - x0, .004 + S * q), por(t, 1.12 if malla.BAJO else 1.0)
    m.grilla(canales, nu, nv, hacia=fuera)
    for i in range(nu):                              # el borde del alero
        p, r = W * i / nu, W * (i + 1) / nu
        m.cara([pos(p, 1, esp), pos(r, 1, esp), pos(r, 1), pos(p, 1)], [uvr("arcilla", *q) for q in ((.02, .02), (.40, .02), (.40, .06), (.02, .06))], -sube, [por(t, .95)] * 2 + [por(t, .60)] * 2)
    m.cara([pos(0, 1), pos(W, 1), pos(xr(.25), .25), pos(xl(.25), .25)], [uvr("tabla", *p) for p in ((.1, .02), (.6, .02), (.6, .2), (.1, .2))], -fuera, (.50, .42, .34))
    for x_, sg in ((xl, -1), (xr, 1)) if costados else ():
        for j in range(nv):
            q0, q1 = j / nv, (j + 1) / nv
            m.cara([pos(x_(q0), q0, esp), pos(x_(q1), q1, esp), pos(x_(q1), q1), pos(x_(q0), q0)], [uvr("arcilla", *q) for q in ((.02, .02), (.2, .02), (.2, .06), (.02, .06))], d * sg, [por(t, .95)] * 2 + [por(t, .60)] * 2)
    for k in range(n):
        x = x0 + (k + .5) * PASO
        q0, q1 = 0.0, 1.0
        for g, corre in ((x, izq), (W - x, der)):
            if corre > 1e-3 and g < corre:
                q0 = max(q0, 1 - g / corre)
            elif corre < -1e-3 and g < 0:
                q1 = min(q1, 1 - g / corre)
        azar = [m.r.random() for _ in range(9)]
        if (q1 - q0) * S < .045:
            continue
        u, r = u0 + (k + .5) * PASO, PASO * .37
        clara = (.88 + .26 * azar[0]) * (.94 if malla.BAJO else 1)
        tiras = 1 if malla.BAJO else max(1, round((q1 - q0) * S / LARGO))
        lados = 2 if malla.BAJO else 4
        for i in range(tiras):
            qa, qb = q0 + (q1 - q0) * i / tiras, q0 + (q1 - q0) * (i + 1) / tiras
            tt = clara if malla.BAJO else clara * (.90 + .20 * azar[1 + i % 8])
            alza = 0 if malla.BAJO else .010
            corre = 0 if malla.BAJO else (azar[1 + (i + 3) % 8] - .5) * .008

            def cobija(a, b):
                q, an = (qb + .02 * (i < tiras - 1) if a else qa), math.pi * b / lados
                rr = r * (1.04 if a else .86)
                p = pos(x + corre, q, esp - .004 + alza * a) + d * (math.cos(an) * rr) + fuera * (math.sin(an) * rr * .80)
                return p, uvr("teja", u + .030 * math.cos(an), .004 + S * min(1, q)), por(t, tt * (.80 + .26 * math.sin(an)))
            m.grilla(cobija, 1, lados, hacia=fuera)
            if i == tiras - 1 or not malla.BAJO:     # la boca de cada teja, que se ve desde el alero
                m.cara([cobija(1, b)[0] for b in range(lados + 1)], [uvr("arcilla", .1 + .04 * math.cos(math.pi * b / lados), .10 - .04 * math.sin(math.pi * b / lados)) for b in range(lados + 1)], -sube, por(t, tt * (.92 if q1 > .99 else .60)))


@pieza
def cobijera(m, pts, r=.038, tono=1.0):
    """La cumbrera o una limatesa: una hilera de tejas grandes, con los tonos de la franja de a una."""
    pts, t = [V(p) for p in pts], terna(tono)
    u = PASO * m.r.randrange(COBIJAS)
    n = 2 if malla.BAJO else 5
    for a, b in zip(pts, pts[1:]):
        L, d = (b - a).length, (b - a).normalized()
        lat = d.cross(ARRIBA).normalized()
        sube = lat.cross(d)
        k = 1 if malla.BAJO else max(1, round(L / .13))
        for i in range(k):
            p, q, tt = a.lerp(b, i / k), a.lerp(b, (i + 1) / k) + d * .008, m.r.uniform(.94, 1.16)

            def f(g, j):
                an = math.pi * (1.10 * j / n - .05)
                rr = r * (.92 + .12 * g * (k > 1))
                return (q if g else p) + lat * (math.cos(an) * rr) + sube * (math.sin(an) * rr * .95), uvr("teja", u + PASO * .5 + .03 * math.cos(an), .01 + min(.9, L * (i + g) / k)), por(t, tt * (.82 + .28 * math.sin(max(0, an))))
            m.grilla(f, 1, n, hacia=sube)
    for p, d in ((pts[0], pts[0] - pts[1]), (pts[-1], pts[-1] - pts[-2])):
        d = d.normalized()
        lat, k = d.cross(ARRIBA).normalized(), 3 if malla.BAJO else 6
        m.cara([p + lat * (math.cos(math.pi * i / k) * r) + ARRIBA * (math.sin(math.pi * i / k) * r) for i in range(k + 1)], [uvr("arcilla", .1 + .02 * i, .1 + .02 * (i % 2)) for i in range(k + 1)], d, por(t, .9))


def alas(m, pts, a, z, pend, cerrado=False, fuera=.085, dentro=.035, puntas=("hastial", "hastial"), vuela=.05, tono=1.0, esp=.034, sem=1.0, hastial="cal", cal=BLANCA, ventana=None):
    """Un techo a dos aguas que sigue una línea quebrada en ángulos rectos: un anillo alrededor del patio, una U, una L, o derecho con dos puntos.
    pts = la cumbrera, en (x, y), con el lado de afuera a la derecha de la marcha (para un anillo, contra el reloj). a = ancho del ala, de pared a pared; z =
    dónde terminan las paredes; pend = lo que sube por casillero. puntas = cómo termina cada extremo: "hastial" (triángulo de pared) o "agua" (otra agüita).
    Devuelve {"cumbrera": [puntos], "esquinas": [puntos del alero de afuera], "z": la altura de la cumbrera}."""
    P = [V((x, y, 0)) for x, y in pts]
    n = len(P)
    zr = z + pend * a / 2
    ho, hi = a / 2 + fuera, a / 2 + dentro
    seg = [(P[(i + 1) % n] - P[i]).normalized() for i in range(n if cerrado else n - 1)]
    nor = lambda d: d.cross(ARRIBA)
    lomo, sale, entra, aguas = [], [], [], []
    for i, p in enumerate(P):
        if cerrado or 0 < i < n - 1:
            v = nor(seg[i - 1]) + nor(seg[i % len(seg)])
            lomo.append(p), sale.append(p + v * ho), entra.append(p - v * hi)
            continue
        d, k = (-seg[0], 0) if i == 0 else (seg[-1], 1)
        nn = nor(seg[0] if i == 0 else seg[-1])
        q = p + d * vuela
        sale.append(q + nn * ho), entra.append(q - nn * hi)
        lomo.append(q if puntas[k] == "hastial" else q - d * min(ho, .92 * (p - P[1 if i == 0 else -2]).length + vuela))
        if puntas[k] == "agua":
            aguas.append((entra[-1], sale[-1], lomo[-1]) if k == 0 else (sale[-1], entra[-1], lomo[-1]))
        else:                                   # la pared del hastial, mirando para afuera
            dr = -nn if k else nn
            dr = dr if dr.cross(ARRIBA).dot(d) > 0 else -dr
            m.muro(p - dr * (a / 2) - d * .004 + ARRIBA * z, dr, a, pend * a / 2, hastial, [ventana] if ventana else [], tono=terna(cal), corte=lambda x: max(0.0, pend * min(x, a - x)))
    en = lambda p, z_: V((p.x, p.y, z_))
    lomo, zo, zi = [en(p, zr) for p in lomo], zr - pend * ho, zr - pend * hi
    sale, entra = [en(p, zo) for p in sale], [en(p, zi) for p in entra]
    for i in range(len(seg)):
        j = (i + 1) % n
        cost = not cerrado and "hastial" in puntas and (i == 0 or i == len(seg) - 1)
        aguada(m, sale[i], sale[j], lomo[i], lomo[j], tono, esp, sem=sem, costados=cost)
        aguada(m, entra[j], entra[i], lomo[j], lomo[i], tono, esp, sem=sem, costados=cost)
    for a0, a1, c in aguas:                      # el alero queda a la altura del más bajo de los dos
        aguada(m, en(a0, zo), en(a1, zo), c, c, tono, esp, sem=sem)
    hy = esp * math.hypot(1, pend) - .010
    alto = lambda p, q=0.0: p + ARRIBA * (hy + q)
    for i in range(len(seg)):
        cobijera(m, [alto(lomo[i]), alto(lomo[(i + 1) % n])], tono=tono)
    for i, p in enumerate(P):
        if cerrado or 0 < i < n - 1:
            cobijera(m, [alto(lomo[i], -.004), alto(sale[i], -.004)], .034, tono)
    for a0, a1, c in aguas:
        for e in (a0, a1):
            cobijera(m, [alto(c, -.004), alto(en(e, zo), -.004)], .034, tono)
    return {"cumbrera": [alto(p, .035) for p in lomo], "esquinas": [alto(p, .02) for p in sale], "z": zr + hy + .04}


def piramide(m, w, d, z, pend, cx=0.0, cy=0.0, alero=.075, tono=1.0, esp=.034, sem=1.0):
    """Techo de cuatro aguas, para la torre. Devuelve la punta."""
    A, B = w / 2 + alero, d / 2 + alero
    c = min(A, B)
    ze, zr, r = z - pend * alero, z + pend * (c - alero), V((A - c, B - c, 0))
    q = [V((cx + x * A, cy + y * B, ze)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    s, n = V((cx, cy, zr)) - r, V((cx, cy, zr)) + r
    arriba = [(s, n), (n, n), (n, s), (s, s)] if A >= B else [(s, s), (s, n), (n, n), (n, s)]
    hy = ARRIBA * (esp * math.hypot(1, pend) - .012)
    for i in range(4):
        aguada(m, q[i], q[(i + 1) % 4], *arriba[i], tono, esp, sem=sem)
        cobijera(m, [arriba[i][0] + hy, q[i] + hy], .034, tono)
    if r.length > .03:
        cobijera(m, [s + hy, n + hy], tono=tono)
    return V((cx, cy, zr)) + hy + ARRIBA * .035


def tejadillo(m, x0, x1, y, z, sale, pend, tono=1.0, sem=1.0):
    """Un agua sola pegada a la pared del frente, que está en y: el faldón de media altura de las casas de tres plantas."""
    aguada(m, (x0, y - sale, z - pend * sale), (x1, y - sale, z - pend * sale), (x0, y, z), (x1, y, z), tono, sem=sem, costados=True)
    cobijera(m, [(x0, y - .008, z + .030), (x1, y - .008, z + .030)], .034, tono)


@pieza
def acrotera(m, p, h=.13, mira=(0, -1, 0), tono=1.0, reino=False, cruzada=True):
    """El remate de la sede: una palmeta de barro cocido, pintada. reino = de su color."""
    p, n = V(p), V(mira).normalized()
    for nn in (n, n.cross(ARRIBA))[:2 if cruzada else 1]:
        lat = nn.cross(ARRIBA)
        for k in (-2, -1, 0, 1, 2)[::2 if malla.BAJO else 1]:
            an = k * .50
            e, g = ARRIBA * math.cos(an) + lat * math.sin(an), lat * math.cos(an) - ARRIBA * math.sin(an)
            L, w = h * (1 - .13 * abs(k)), h * (.24 if malla.BAJO else .155)
            q = [p, p + e * L * .62 + g * w, p + e * L, p + e * L * .62 - g * w]
            for s in (1, -1):
                m.cara([r + nn * .006 * s for r in q], [uvr("manto" if reino else "arcilla", .1 + .1 * a, .1 + .1 * b) for a, b in ((0, 1), (1, .4), (0, 0), (-.8, .4))], nn * s, por(terna(tono), 1.12 + .08 * (k % 2)))


# ---------- paredes ----------
def muros(m, pts, z0, z1, tono=BLANCA, huecos=None, zocalo=.10, reg="cal", cerrado=True):
    """Paredes lisas entre los puntos (x, y), con lo de afuera a la derecha de la marcha. huecos = {tramo: [("p" puerta | "v" ventana | "h" hueco pelado, x,
    z desde z0, ancho, alto, {opciones})]}. zocalo = alto de la base de piedra, que asoma apenas; 0, sin ella."""
    huecos = huecos or {}
    P = [V((x, y, 0)) for x, y in pts]
    for i in range(len(P) if cerrado else len(P) - 1):
        o, q = P[i], P[(i + 1) % len(P)]
        L, d = (q - o).length, (q - o).normalized()
        n, hs = d.cross(ARRIBA), huecos.get(i, ())
        m.muro(o + ARRIBA * z0, d, L, z1 - z0, reg, [h[1:5] for h in hs], paso=.18, tono=terna(tono), fondo=.055)
        for h in hs:
            if h[0] != "h":
                (puerta if h[0] == "p" else ventana)(m, o + ARRIBA * z0, d, *h[1:5], **(h[5] if len(h) > 5 else {}))
        if zocalo:
            x = -.012
            for a, b in [*sorted((h[1] - .045, h[1] + h[3] + .045) for h in hs if h[2] < zocalo and h[0] != "v"), (L + .012, 0)]:
                if a - x > .03:
                    base(m, o + d * x + n * .014 + ARRIBA * z0, d, a - x, zocalo)
                x = b


@pieza
def base(m, o, d, L, h, tono=PIEDRA):
    """El zócalo: piedra de campo sin labrar, que separa el adobe del barro. De cerca, con las piedras de arriba sueltas."""
    n = d.cross(ARRIBA)
    m.muro(o, d, L, h, "mampo", paso=.3, tono=por(tono, 1.10))
    m.cara([o + ARRIBA * h, o + d * L + ARRIBA * h, o + d * L + ARRIBA * h - n * .03, o + ARRIBA * h - n * .03], [uvr("mampo", *q) for q in ((0, .1), (L, .1), (L, .13), (0, .13))], ARRIBA, por(tono, 1.15))
    x = .02
    while x < L - .05 and not malla.BAJO:
        w = min(m.r.uniform(.07, .15), L - x)
        if m.r.random() < .62:
            z = m.r.uniform(.030, .055)
            m.bloque(o + d * (x + w / 2) + n * .004 + ARRIBA * (h - z / 2 + m.r.uniform(-.045, .010)), (w - .008, .034, z), "mampo", .010, math.atan2(d.y, d.x), tono=por(tono, m.r.uniform(1.15, 1.45)), jit=.005, sin=("y+", "z-"))
        x += w


@pieza
def puerta(m, o, d, x, z, w, h, hojas=2, abierta=0.0, tono=CEDRO, umbral=True, piedra=MARMOL):
    """Dos hojas de tablas entre jambas de piedra, con su dintel y un escalón. abierta = cuánto se abre la de la izquierda para adentro, en radianes."""
    n = d.cross(ARRIBA)
    p = lambda a, b, c=0.0: o + d * a + ARRIBA * b + n * c
    giro = math.atan2(d.y, d.x)
    v = .050
    for q in (x - v / 2 + .006, x + w + v / 2 - .006):
        m.bloque(p(q, z + h / 2, .004), (v, .050, h), "piedra", .007, giro, tono=por(piedra, m.r.uniform(.94, 1.04)), sin=("z-", "z+", "y+"))
    m.bloque(p(x + w / 2, z + h + .030, .008), (w + v * 2 + .05, .062, .062), "piedra", .009, giro, tono=por(piedra, 1.05), sin=("y+",))
    tablas = 1 if malla.BAJO else 3
    for s in range(hojas):
        a = p(x + w * s / hojas, z, -.034)
        g = abierta * (1 if s == 0 else 0)
        dd = d * math.cos(g) - n * math.sin(g)
        nn = dd.cross(ARRIBA)
        for k in range(tablas):
            b, q = a + dd * (w / hojas * (k + .5) / tablas), m.r.uniform(.88, 1.12)
            m.viga(b, b + ARRIBA * h, w / hojas / tablas - .003, .018, arriba=nn, bisel=.1, reg="tabla", tono=por(tono, q * 1.1), caps=False)
        if not malla.BAJO:
            for zz in (.16, .52, .86):
                m.viga(a + dd * .006 + nn * .012 + ARRIBA * h * zz, a + dd * (w / hojas - .006) + nn * .012 + ARRIBA * h * zz, .008, .020, bisel=0, reg="tabla", tono=por(tono, .82), caps=False)
    if umbral:
        m.bloque(p(x + w / 2, z - .012 if z > .1 else .018, .055), (w + .10, .12, .040), "piedra", .010, giro + m.r.uniform(-.04, .04), tono=por(piedra, .92), jit=.005, sin=("z-",))
    m.mancha(p(x + w / 2, z, .03), "barro", .18, 0, .5)


@pieza
def ventana(m, o, d, x, z, w, h, postigo=None, tono=MADERA, piedra=MARMOL, marco=True):
    """Chica, con antepecho y dintel de piedra y una reja de madera. marco = también las jambas, como en las de arriba del dibujo. postigo = "izq" o "der"."""
    n = d.cross(ARRIBA)
    p = lambda a, b, c=0.0: o + d * a + ARRIBA * b + n * c
    giro, v = math.atan2(d.y, d.x), .030
    m.bloque(p(x + w / 2, z - v / 2, .010), (w + .07, .050, v), "piedra", .007, giro, tono=piedra, sin=("y+",))
    m.bloque(p(x + w / 2, z + h + v / 2, .006), (w + .07, .042, v), "piedra", .007, giro, tono=por(piedra, 1.03), sin=("y+",))
    for q in (x - v / 2 + .003, x + w + v / 2 - .003) if marco else ():
        m.bloque(p(q, z + h / 2, .003), (v, .036, h), "piedra", .006, giro, tono=por(piedra, .98), sin=("z-", "z+", "y+"))
    if malla.BAJO:
        m.viga(p(x + w / 2, z, -.022), p(x + w / 2, z + h, -.022), .012, .012, bisel=0, tono=tono, caps=False)
    else:
        for k in (1, 2, 3):
            m.tubo(p(x + w * k / 4, z, -.022), p(x + w * k / 4, z + h, -.022), .0065, n=4, tono=tono, caps=(False, False))
        m.tubo(p(x, z + h * .5, -.020), p(x + w, z + h * .5, -.020), .0065, n=4, tono=tono, caps=(False, False))
    if postigo:
        s = -1 if postigo == "izq" else 1
        a, g = p(x - v if s < 0 else x + w + v, z, .020), .35
        dd = d * s * math.cos(g) + n * math.sin(g)
        for k in range(1 if malla.BAJO else 2):
            b = a + dd * (w * (.5 if malla.BAJO else (k + .5) / 2))
            m.viga(b, b + ARRIBA * h, w if malla.BAJO else w / 2 - .003, .014, arriba=dd.cross(ARRIBA), bisel=0, reg="tabla", tono=por(tono, m.r.uniform(.95, 1.2)))
    m.mancha(p(x + w / 2, z - .04, .01), "chorro", w * .5, .16, .5)


def patio(m, cx, cy, w, d, z1, tono=CREMA, columnas="", h=None, huecos=None):
    """Las cuatro paredes de adentro, mirando al patio, y su piso de losas. columnas = en qué lados hay galería, de "nseo": ahí la pared se mete .11 y la
    sostienen columnas."""
    G = .11
    q = {k: (G if k in columnas else 0) for k in "nseo"}
    x0, x1, y0, y1 = cx - w / 2 - q["o"], cx + w / 2 + q["e"], cy - d / 2 - q["s"], cy + d / 2 + q["n"]
    # al revés que las de afuera, a favor del reloj: norte, este, sur y oeste
    muros(m, [(x0, y1), (x1, y1), (x1, y0), (x0, y0)], 0, z1, tono, {0: (huecos or {}).get("n", ()), 1: (huecos or {}).get("e", ()), 3: (huecos or {}).get("o", ())}, zocalo=0)
    nx, ny = math.ceil((x1 - x0) / 1.0), math.ceil((y1 - y0) / .40)
    for i in range(nx):
        for j in range(ny):
            a, b, c, e = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx, y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny
            m.cara([(a, c, .035), (b, c, .035), (b, e, .035), (a, e, .035)], [uvr("losas", *p) for p in ((.04, e - c + .01), (.04 + b - a, e - c + .01), (.04 + b - a, .01), (.04, .01))], ARRIBA, (1.30, 1.27, 1.20))
    h = h or z1
    for lado in columnas:
        L = w if lado in "ns" else d
        n = max(2, round(L / .20) + 1)
        for k in range(n):
            s = -L / 2 + L * k / (n - 1)
            x, y = {"n": (cx + s, cy + d / 2 + .02), "s": (cx + s, cy - d / 2 - .02), "e": (cx + w / 2 + .02, cy + s), "o": (cx - w / 2 - .02, cy + s)}[lado]
            columna(m, (x, y, .03), .024, h - .03)


@pieza
def columna(m, c, r, h, tono=(1.12, 1.10, 1.05), reg="marmol", acanalada=False):
    """Dórica: sin base, más ancha abajo, con su capitel de almohadilla y tablita."""
    c, t = V(c), por(terna(tono), 1.0)
    k = r * .8
    n = 12 if not malla.BAJO else 10
    m.torno(c, [(r * 1.10, 0), (r * 1.06, h * .3), (r * .84, h - k * 2.0), (r * .90, h - k * 1.8), (r * 1.34, h - k)] if not malla.BAJO else [(r * 1.10, 0), (r * .86, h - k * 1.8), (r * 1.3, h - k)], n, reg, t)
    m.bloque(c + ARRIBA * (h - k / 2), (r * 2.9, r * 2.9, k), reg, .005, tono=por(t, 1.08))
    if acanalada and not malla.BAJO:            # las estrías: filetes finos a lo largo
        for i in range(10):
            an = 2 * math.pi * (i + .5) / 10
            d = V((math.cos(an), math.sin(an), 0))
            m.viga(c + d * r * 1.06, c + d * r * .86 + ARRIBA * (h - k * 2.0), .006, .006, arriba=d, bisel=0, reg=reg, tono=por(t, 1.12), caps=False)


def fronton(m, cx, y, w, z, pend, fondo, reino=False, tono=1.0, cal=BLANCA, sem=1.0, remates=True, alero=.055, vuela=.045, h_arq=.055):
    """Un techito a dos aguas con el triángulo al frente (al sur, en y) y su arquitrabe abajo. reino = el triángulo y los remates de su color, como en
    la sede. fondo = hasta dónde se mete para atrás. Devuelve la altura de la cumbrera."""
    m.bloque((cx, y + .025, z - h_arq / 2), (w, .060, h_arq), "piedra", .007, tono=por(MARMOL, .98))
    r = alas(m, [(cx, y), (cx, y + fondo)], w, z, pend, fuera=alero, dentro=alero, vuela=vuela, tono=tono, sem=sem, cal=cal)
    H = pend * w / 2
    if reino:                                      # el campo del triángulo, pintado; el borde queda blanco
        q = [V((cx + a * w * .39, y - .012, z + .018 + b * H * .80)) for a, b in ((-1, 0), (1, 0), (0, 1))]
        m.cara(q, [uvr("manto", .3 + p.x - cx, .40 - (p.z - z)) for p in q], (0, -1, 0), (1.15, 1.15, 1.15))
    for s in (-1, 1):                              # la moldura de los dos lados inclinados, con su greca
        a, b = V((cx + s * (w / 2 + alero), y - vuela - .006, z - pend * alero + .002)), V((cx, y - vuela - .006, z + H + .002))
        e = ARRIBA * .052
        q = [a, b, b + e, a + e]
        m.cara(q, [uvr("guarda", *p) for p in ((.2, .135), (.2 + (b - a).length, .135), (.2 + (b - a).length, .008), (.2, .008))], (0, -1, 0), (1.15, 1.12, 1.05))
    if remates:
        acrotera(m, (cx, y - vuela + .02, z + H + .065), .125, reino=reino, cruzada=False)
        for s in (-1, 1):
            acrotera(m, (cx + s * (w / 2 + alero * .6), y - vuela + .02, z - pend * alero * .5 + .035), .085, reino=reino, cruzada=False)
    return z + H + .06


def metopas(m, o, d, L, z, n, alto=.055, sale=.012):
    """La fila de cuadritos de la sede, debajo del alero: uno del color del reino y uno blanco."""
    nn = d.cross(ARRIBA)
    w = L / (2 * n + 1)
    m.bloque(o + d * (L / 2) + nn * .004 + ARRIBA * z, (L, .020, alto + .022), "piedra", .004, math.atan2(d.y, d.x), tono=MARMOL, sin=("y+",))
    for k in range(n):
        a = o + d * (w * (2 * k + 1)) + nn * (sale + .005) + ARRIBA * (z - alto / 2)
        q = [a, a + d * w, a + d * w + ARRIBA * alto, a + ARRIBA * alto]
        m.cara(q, [uvr("manto", *p) for p in ((.1, .1), (.1, .2), (.05, .2), (.05, .1))], nn, (1.15, 1.15, 1.15))


# ---------- lo que crece ----------
@pieza
def follaje(m, puntos, tam=.055, tono=VID, llano=.6, n_bajo=.3, fina=.62, crece=1.8):
    """Hojas sueltas alrededor de cada punto = (centro, radio, cuántas). llano = cuánto miran para arriba; fina = el ancho sobre
    el largo. De lejos, menos y más grandes: n_bajo de cada una, crece veces. Una
    sola cara, que mira para arriba: la cámara nunca baja de ahí."""
    for c, r, n in puntos:
        c = V(c)
        azar = [[m.r.uniform(-1, 1) for _ in range(6)] + [m.r.random() for _ in range(2)] for _ in range(n)]
        for a in azar[:max(2, round(n * n_bajo))] if malla.BAJO else azar:
            o = c + V((a[0], a[1], a[2] * .55)) * r
            d = (V((a[3], a[4], .25 + abs(a[5]))) * (1 - llano) + ARRIBA * llano).normalized()
            e = d.orthogonal().normalized()
            e = (e * math.cos(a[3] * 3.1) + d.cross(e) * math.sin(a[3] * 3.1)) * tam * (crece if malla.BAJO else 1) * (.75 + .5 * a[6])
            f, u, t = d.cross(e) * fina, .02 + .36 * a[7], por(tono, (.72 + .30 * (a[2] + 1) / 2) * (.85 + .35 * a[6]))
            m.cara([o - e, o - f, o + e, o + f], [uvr("hoja", u + p, q) for p, q in ((0, .07), (.03, .01), (.06, .07), (.03, .13))], d, t, normales=[(d + ARRIBA * .5).normalized()] * 4)


@pieza
def racimo(m, c, r=.018, tono=(.42, .20, .46)):
    if malla.BAJO:
        return
    m.torno(V(c) - ARRIBA * r * 2.6, [(r * .15, 0), (r * .8, r * 1.0), (r, r * 1.9), (r * .4, r * 2.7)], 6, "lienzo", tono)


@pieza
def parral(m, x0, x1, y0, y1, z, matas=9, tono=VID, patas=((0, 0), (1, 0), (0, 1), (1, 1))):
    """La parra sobre su armazón de palos: la sombra del patio."""
    for a, b in patas:
        x, y = x0 + (x1 - x0) * a, y0 + (y1 - y0) * b
        O.poste(m, V((x, y, 0)), V((x, y, z)), .013, tono=(1.05, .86, .66), n=6)
    for y in (y0, y1):
        m.viga((x0 - .03, y, z), (x1 + .03, y, z), .022, .022, tono=(1.10, .88, .66), bisel=0, caps=False)
    n = max(3, round((x1 - x0) / .11))
    for k in range(0, n + 1, 2 if malla.BAJO else 1):
        x = x0 + (x1 - x0) * k / n
        m.viga((x, y0 - .03, z + .016), (x + m.r.uniform(-.01, .01), y1 + .03, z + .018), .014, .014, tono=(1.10, .88, .66), bisel=0, caps=False)
    p = V((x0 + .02, y0 + .02, 0))
    m.tubo(p, p + V((.02, .03, z)), .016, .010, 6, tono=(.70, .58, .48), segs=3, combado=.02, caps=(False, False))
    lugares = [(V((x0 + (x1 - x0) * m.r.uniform(.05, .95), y0 + (y1 - y0) * m.r.uniform(.05, .95), z + .035)), .105, 40) for _ in range(matas)]
    follaje(m, lugares, .038, tono, .66, .24, .80, 1.65)
    for c, _, _ in lugares:
        racimo(m, c + V((m.r.uniform(-.05, .05), m.r.uniform(-.05, .05), -.05)))


@pieza
def arbolito(m, c, h, ancho=.15, tono=OLIVA, bolas=4):
    """El árbol del patio: una higuera o un olivo podado, con la copa por encima del techo."""
    c = V(c)
    q = c + V((m.r.uniform(-.03, .03), m.r.uniform(-.03, .03), h * .55))
    m.tubo(c, q, .022, .015, 6, tono=(.74, .64, .56), segs=2, combado=.012, caps=(False, False))
    pts = []
    for k in range(bolas):
        a = 2.399 * k + 1
        p = q + V((math.cos(a) * ancho * .55, math.sin(a) * ancho * .55, h * (.34 - .10 * (k % 3))))
        m.tubo(q - ARRIBA * .02, p, .010, .005, 4, tono=(.74, .64, .56), caps=(False, False))
        pts.append((p, ancho * .60, 80))
    follaje(m, pts, .032, tono, .35, .26, .55, 1.9)


# ---------- lo de todos los días ----------
AMBAR = (1.10, 1.02, .94)


@pieza
def anfora(m, c, h=.20, reg="ceramica", tono=AMBAR, acostada=None, asas=True):
    """Panza en hombro, cuello fino, boca ancha y dos asas. acostada = hacia dónde, en radianes."""
    c = V(c)
    G = None
    if acostada is not None:
        from mathutils import Matrix
        G = Matrix.Rotation(acostada, 3, "Z") @ Matrix.Rotation(math.pi / 2 - .12, 3, "X")
        c = c + ARRIBA * h * .24
    r = h * .25
    m.torno(c, [(r * .30, 0), (r * .24, h * .06), (r * .72, h * .30), (r, h * .56), (r * .82, h * .70), (r * .34, h * .80), (r * .30, h * .93), (r * .52, h)], 10, reg, tono, giro=G)
    giro = (lambda p: G @ p) if G else (lambda p: p)
    if asas and not malla.BAJO:
        for s in (-1, 1):
            q = [c + giro(V((s * r * a, 0, h * b))) for a, b in ((.32, .92), (.85, .90), (.90, .78), (.72, .69))]
            for a, b in zip(q, q[1:]):
                m.tubo(a, b, h * .022, n=5, reg="arcilla", tono=(.55, .40, .34), caps=(False, False))
    m.cara([c + giro(V((math.cos(i * 1.257) * r * .44, math.sin(i * 1.257) * r * .44, h * .985))) for i in range(5)], [uvr("hueco", .05, .05)] * 5, giro(ARRIBA), (.8, .8, .8))


@pieza
def tinaja(m, c, h=.26, tono=(1.02, .96, .90), hundida=0.0, tapa=False):
    """El pithos: la tinaja grande del grano, el vino y el aceite, medio enterrada."""
    c = V(c) - ARRIBA * hundida
    r = h * .40
    m.torno(c, [(r * .45, 0), (r * .86, h * .25), (r, h * .55), (r * .92, h * .76), (r * .60, h * .91), (r * .70, h * .96), (r * .66, h)], 12, "arcilla", tono)
    if tapa:
        m.torno(c + ARRIBA * (h - .006), [(r * .74, 0), (r * .74, .014), (r * .10, .022), (r * .12, .045), (.001, .050)], 10, "piedra", PIEDRA)
    else:
        m.cara([c + V((math.cos(i * .8976) * r * .60, math.sin(i * .8976) * r * .60, h * .985)) for i in range(7)], [uvr("hueco", .05, .05)] * 7, ARRIBA, (.8, .8, .8))


@pieza
def banco(m, c, L=.26, giro=0.0, h=.075):
    """Banco de piedra contra la pared."""
    c = V(c)
    m.bloque(c + ARRIBA * (h - .014), (L, .085, .028), "piedra", .007, giro, tono=MARMOL)
    d = V((math.cos(giro), math.sin(giro), 0))
    for s in (-1, 1):
        m.bloque(c + d * (s * L * .34) + ARRIBA * ((h - .028) / 2), (.045, .070, h - .028), "piedra", .006, giro, tono=por(MARMOL, .85), sin=("z-", "z+"))


@pieza
def altar(m, c, h=.17, r=.055):
    """El altar de Zeus del cerco, que estaba en el patio de cada casa."""
    c = V(c)
    m.bloque(c + ARRIBA * .014, (r * 2.8, r * 2.8, .028), "piedra", .006, tono=por(MARMOL, .9), sin=("z-",))
    m.torno(c + ARRIBA * .028, [(r * 1.05, 0), (r * .88, .02), (r * .86, h - .065), (r * 1.10, h - .045)], 12, "marmol", 1.1)
    m.bloque(c + ARRIBA * (h - .008), (r * 2.4, r * 2.4, .020), "piedra", .005, tono=MARMOL)


def al_pie(m, w, d, cosas=(), cx=0.0, cy=0.0, yuyos=12):
    """Lo que se junta contra una casa. cosas = [(función de acá o nombre de objetos.py, sus argumentos...)]. Va antes de cerrar."""
    C.pie(m, w, d, (), cx, cy, yuyos)
    for i, (f, *a) in enumerate(cosas):
        m.sembrar(f"cosa {i} {a}")
        k = a.pop() if a and isinstance(a[-1], dict) else {}
        (getattr(ob, f) if isinstance(f, str) else f)(m, *a, **k)
