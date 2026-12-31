"""Lo que se repite en los edificios egipcios: la fábrica, el mercado, la de guerra, la posada, la torre y el puerto. Va en carpeta para que construir.sh no lo
tome por un edificio. Se importa después de etnia.abrir(). GPL-3.0-or-later. Parte de 7k-moderno.
"""
import importlib.util
import math
import sys

import etnia
import malla
import obra as O
import partes as K
import sede as Q  # de paso, deja el mapa propio sin musgo
from atlas import PX, REG
from malla import ARRIBA, Malla, V, pieza, por, ruido, terna, uvr
from sede import ARENA, COBRE, ORO, SOL, cerca, puesto  # noqa: F401

CRUDO = (.92, .70, .49)                       # el ladrillo de barro de los fuertes, en «adobe»
HONDO = (.86, .70, .52)                       # el piso de una cornisa


def neutro(nombre):
    """El módulo de todos (arte/edificios/NOMBRE.py), con otro nombre: acá también hay un NOMBRE.py. Va después de importar lo egipcio."""
    if f"{nombre}_comun" not in sys.modules:
        de = importlib.util.spec_from_file_location(f"{nombre}_comun", etnia.RAIZ / f"arte/edificios/{nombre}.py")
        N = importlib.util.module_from_spec(de)
        sys.modules[f"{nombre}_comun"] = N
        de.loader.exec_module(N)
    return sys.modules[f"{nombre}_comun"]


def cuerpo(m, *a, **k):
    """K.cuerpo() no sabe de giros: calcula el talud con el centro sin girar. Se arma derecho y se pega girado."""
    q = Malla(m.r.random())
    r = K.cuerpo(q, *a, **k)
    m.pegar(q, m.M)
    return r


@pieza
def pared(m, a, b, z0, z1, tono=CRUDO, huecos=(), reg="adobe", talud=.05, zocalo=0, corte=None):
    """Un tramo de muro de a a b, con lo de afuera a la derecha de la marcha, que se mete hacia arriba: talud = cuánto por casillero de alto."""
    a, b, desde = V((*a[:2], 0)), V((*b[:2], 0)), len(m.P)
    d, L = (b - a).normalized(), (b - a).length
    n = d.cross(ARRIBA)
    o = a + ARRIBA * z0
    m.muro(o, d, L, z1 - z0, reg, [h[1:5] for h in huecos], paso=.2, tono=terna(tono), fondo=.055, corte=(lambda x: corte(x) - z0) if corte else None)
    for h in huecos:
        if h[0] != "h":
            {"p": K.puerta, "r": K.reja, "v": K.ventanita}[h[0]](m, o, d, *h[1:5], **(h[5] if len(h) > 5 else {}))
    if zocalo:
        x = -.008
        for p, q in [*sorted((h[1] - .030, h[1] + h[3] + .030) for h in huecos if h[2] < zocalo and h[0] in "ph"), (L + .008, 0)]:
            if p - x > .02:
                m.muro(o + d * x + n * .008, d, p - x, zocalo, "almagre", paso=.2, v0=.004, tono=K.ALMAGRE)
            x = q
    fuera = m.M.to_3x3() @ n
    base = (m.M @ o).z
    for i in range(desde, len(m.P)):
        m.P[i] = m.P[i] - fuera * (talud * max(0, m.P[i].z - base))


@pieza
def gola(m, w, d, z, cx=0.0, cy=0.0):
    """La cornisa pintada de algo angosto, tapada con una losa: si no, parece una canaleta."""
    K.gola(m, w, d, z, cx, cy, ARENA, HONDO)
    m.bloque((cx, cy, z + .118), (w - .040, d - .040, .062), "yeso", .008, tono=por(K.CREMA, .98), sin=("z-",))


@pieza
def faja(m, a, b, z0, z1, sale=.006, tono=1.08, reg="manto", mete=0.0):
    """Un paño liso del color del reino, pintado de a a b. mete = cuánto se va para adentro arriba."""
    a, b = V((*a[:2], 0)), V((*b[:2], 0))
    d, L = (b - a).normalized(), (b - a).length
    n, u, k = d.cross(ARRIBA), m.r.uniform(.05, 1.2), max(1, round(L / .25))
    m.grilla(lambda i, j: (a + d * (L * i / k) + n * (sale - mete * j) + ARRIBA * (z0 + (z1 - z0) * j), uvr(reg, u + L * i / k, .05 + (z1 - z0) * (1 - j)), terna(tono * (1 + .10 * ruido((L * i / k, j, u), 3, 2)))), k, 1, hacia=n)


@pieza
def friso(m, a, b, z, sale=.006, alto=.105, tono=1.0):
    """La guarda de lotos."""
    a, b = V((*a[:2], 0)), V((*b[:2], 0))
    d, L, u = (b - a).normalized(), (b - a).length, m.r.uniform(.1, 1.5)
    n, h = d.cross(ARRIBA), REG["friso"][3] / PX
    m.cara([a + d * (L * s) + n * sale + ARRIBA * (z + alto * t) for s, t in ((0, 0), (1, 0), (1, 1), (0, 1))], [uvr("friso", u + L * s, .002 + (h - .004) * (1 - t)) for s, t in ((0, 0), (1, 0), (1, 1), (0, 1))], n, terna(tono))


def hollin(m, desde, tope, baja, fuerza=.8):
    """Humo viejo en lo que se agregó desde ese vértice: negro arriba, y va aclarando hasta 'baja' más abajo, a lenguas."""
    for i in range(desde, len(m.P)):
        p = m.P[i]
        k = fuerza * max(0.0, 1 - (tope - p.z) / (baja * (1 + .5 * ruido((p.x * 6, p.y * 6, 0), 1.0, 3)))) ** 1.3
        if k > 0:
            m.C[i] = tuple(a * (1 - min(1, k) * (1 - b)) for a, b in zip(m.C[i], (.21, .18, .16)))


@pieza
def macizo(m, cx, cy, a, b, z1, mete=.036, corona=True, reino=True, tono=ARENA):
    """Media puerta de templo: bloques de arenisca en talud, la faja del reino entre dos filetes blancos y la gola."""
    for o, d, L in O.lados(a, b, cx, cy):
        P, largo, _ = Q.cara_en_talud(o, d, L, -.02, z1, mete)
        Q.aparejo(m, P, largo, -.02, z1, .135, .18, por(tono, 1.06), sale=.010)
    A, B = a - 2 * mete, b - 2 * mete
    if reino:
        for o, d, L in O.lados(A + .030, B + .030, cx, cy):
            faja(m, o, o + d * L, z1 - .105, z1 - .020, .004)
        for z in (z1 - .110, z1 - .016):
            m.bloque((cx, cy, z), (A + .044, B + .044, .014), "yeso", 0, tono=K.BLANCO)
    if corona:
        gola(m, A, B, z1, cx, cy)


@pieza
def dintel(m, cx, cy, w, z, fondo=.12, r=.034):
    """El de la puerta: el campo del reino con el disco del sol, y su gola."""
    m.bloque((cx, cy, z + .052), (w, fondo, .104), "roca", .010, tono=por(ARENA, 1.10))
    y = cy - fondo / 2
    faja(m, (cx - w / 2, y), (cx + w / 2, y), z + .012, z + .092, .005)
    Q.disco(m, (cx, y - .010, z + .052), r, (0, -1, 0), SOL, .014)
    gola(m, w - .02, fondo - .02, z + .100, cx, cy)


@pieza
def chimenea(m, c, alto, s0, s1):
    """Un pilar de adobe en talud, encalado arriba, que termina en gola pintada: el zócalo y la banda del reino, y la boca ahumada."""
    cx, cy = c
    tope, desde = alto - .215, len(m.P)
    medio = lambda z: s0 + (s1 - s0) * min(1, max(0, z / tope))
    e = lambda x, y, z, k=0.0: V((cx + x * (medio(z) + k), cy + y * (medio(z) + k), z))
    lados = [((-1, -1), (1, -1), (0, -1)), ((1, -1), (1, 1), (1, 0)), ((1, 1), (-1, 1), (0, 1)), ((-1, 1), (-1, -1), (-1, 0))]
    cal = tope * .52
    tramos = [(-.02, .38, "adobe", CRUDO), (.38, .76, "adobe", CRUDO), (.76, cal, "adobe", CRUDO), (cal, tope, "yeso", K.CAL)]
    for a, b, n in lados:
        for z0, z1, reg, t in tramos:
            k, u, al = cerca(4, 2), m.r.uniform(0, 4), REG[reg][3] / PX - .02
            f = min(1, al / (z1 - z0))
            m.grilla(lambda i, j: (e(*a, z0 + (z1 - z0) * j / k).lerp(e(*b, z0 + (z1 - z0) * j / k), i) + V((0, 0, 0)), uvr(reg, u + i * 2 * medio(z0) * (1.3 if reg == "adobe" else 1), .01 + f * (z1 - z0) * (1 - j / k)),
                                   por(t, (.78 + .22 * min(1, (z0 + (z1 - z0) * j / k) / .5)) * (1 + .08 * ruido((i * 3, j, u), 1, 2)))), 1, k, hacia=(*n, 0))
    m.bloque((cx, cy, cal), (2 * medio(cal) + .024,) * 2 + (.030,), "yeso", .005, tono=K.BLANCO)
    za, zb = tope - .225, tope - .125
    for a, b, n in lados:
        faja(m, e(*a, .15, .012), e(*b, .15, .012), .035, .245)
        faja(m, e(*a, zb, .010), e(*b, zb, .010), za, zb + .10)
    for z, s in ((.250, .024), (za - .004, .020), (zb + .102, .020)):
        m.bloque((cx, cy, z), (2 * (medio(z) + s),) * 2 + (.020,), "yeso", .004, tono=K.BLANCO)
    hollin(m, desde, m.M.translation.z + alto - .05, .70, .55)
    desde = len(m.P)
    K.gola(m, 2 * s1 + .02, 2 * s1 + .02, tope, cx, cy, K.CREMA, (.30, .26, .24))
    z, s, g = tope + .040, s1 - .012, .060
    for o, d, L in O.lados(2 * s, 2 * s, cx, cy):
        m.bloque(o + d * ((L - g) / 2) - d.cross(ARRIBA) * (g / 2) + ARRIBA * (z + (alto - z) / 2), (L - g - .003, g, alto - z), "yeso", .010, math.atan2(d.y, d.x), tono=por(CRUDO, m.r.uniform(.95, 1.10)), sin=("z-",))
    b = s - g
    m.cara([V((cx + x * b, cy + y * b, z + .05)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("hueco", .1, .05)] * 4, ARRIBA, (.4, .4, .4))
    hollin(m, desde, m.M.translation.z + alto + .02, .24, .85)
    m.mancha((cx, cy, alto), "hollin", .16, 0, .9)


@pieza
def toldo(m, a0, a1, c0, c1, franjas=((0, 1, "manto"),), flecha=.05, fleco=.06, tono=1.08, nu=14, nv=10):
    """Una tela grande tendida entre cuatro puntos (a = adelante, de izquierda a derecha; c = atrás), con sus franjas a lo ancho y el volado. franjas = [(desde,
    hasta, "manto" o "lona")] de 0, atrás, a 1, adelante. Devuelve el punto (s, q) de la tela."""
    a0, a1, c0, c1 = map(V, (a0, a1, c0, c1))
    nu, sem = cerca(nu, 5), m.r.uniform(0, 40)
    W, H = ((a1 - a0).length + (c1 - c0).length) / 2, ((c0 - a0).length + (c1 - a1).length) / 2

    def f(s, q, e=0.0):
        s_, q_ = min(1, max(0, s)), min(1, max(0, q))
        h = flecha * (math.sin(math.pi * s_) * .6 + math.sin(math.pi * q_) * .6) - .012 * ruido((s * 4, q * 4, sem), 1.0, 2)
        return c0.lerp(c1, s).lerp(a0.lerp(a1, s), q) + ARRIBA * (e - h)
    for q0, q1, reg in franjas:
        k = max(1, round((q1 - q0) * cerca(nv, 4)))
        anchos = max(1, math.ceil(W / (REG[reg][3] / PX - .03)))         # la franja no alcanza para todo el ancho: va de a paños
        for p in range(anchos):
            n = max(1, round(nu / anchos))
            s = lambda i: (p + i / n) / anchos
            u0, l = m.r.uniform(.02, .5), W / anchos
            for sg, e, som in ((1, 0, 1.0), (-1, -.007, .55)):
                m.grilla(lambda i, j: (f(s(i), q0 + (q1 - q0) * j / k, e), uvr(reg, u0 + H * (q1 - q0) * j / k, .015 + l * i / n), por(terna(tono if reg == "manto" else 1.04), som * (1 + .10 * ruido((s(i) * 5, (q0 + (q1 - q0) * j / k) * 5, sem), 1, 4)))),
                         n, k, hacia=(0, 0, sg))
    if fleco:
        d, n = (a1 - a0).normalized(), cerca(16, 7)
        for i in range(n):
            p, q = f(i / n, 1), f((i + 1) / n, 1)
            for sg in (1, -1):
                m.cara([p, q, q - ARRIBA * fleco * .7, p.lerp(q, .5) - ARRIBA * fleco * 1.2, p - ARRIBA * fleco * .7], [uvr("manto", .3 + x * W / n, .1 + y * fleco) for x, y in ((0, 0), (1, 0), (1, .7), (.5, 1.2), (0, .7))], (a0 - c0) * sg, terna(tono * .92))
    return f


@pieza
def palo(m, a, b, r=.022, puntas=True, anillos=2):
    """Un mástil blanco con abrazaderas de cobre y la punta dorada."""
    a, b = V(a), V(b)
    e = (b - a).normalized()
    R = e.to_track_quat("Z", "Y").to_matrix()
    m.tubo(a, b, r, r * .8, 9, reg="yeso", tono=por(K.CAL, 1.08), segs=2, combado=.003, caps=(False, True))
    for i in range(anillos):
        m.torno(a.lerp(b, .35 + .35 * i), [(r * .92, -.018), (r * 1.2, -.012), (r * 1.2, .012), (r * .9, .018)], 9, "cobre", por(COBRE, 1.4), giro=R)
    if puntas:
        m.torno(b - e * .012, [(r * .8, 0), (r * 1.05, .010), (r * 1.1, .030), (r * .7, .050), (.002, .095)], 8, "bronce", ORO, giro=R)


@pieza
def agua(m, c, h=.19):
    """La vasija grande del agua de templar."""
    c = V(c)
    K.vasija(m, c, h)


@pieza
def palmera(m, c, h=.98, hojas=22, copa=.41):
    """La datilera de los pueblos: tronco de nudos, copa redonda y los racimos anaranjados colgando."""
    with puesto(m, *c):
        pts = [V((.0, 0, -.02)), V((.03, .01, h * .34)), V((.045, .015, h * .70)), V((.04, .01, h))]
        for (a, b), (r0, r1) in zip(zip(pts, pts[1:]), ((.050, .038), (.038, .036), (.036, .050))):
            m.tubo(a, b, r0, r1, cerca(10, 6), reg="tronco", tono=(1.12, 1.02, .90), caps=(False, False))
        c, hojas = pts[-1], cerca(hojas, 13)
        for k in range(hojas):
            a, t = 2.399 * k, k / hojas
            K.penca(m, c + ARRIBA * (.015 - .03 * t), (math.cos(a), math.sin(a), 1.25 - 1.55 * t), copa * m.r.uniform(.88, 1.08), por((.46, .54, .26) if t < .84 else (.86, .70, .38), m.r.uniform(.85, 1.12)))
        for k in range(cerca(5, 3)):
            a = 2.399 * k + .7
            d = V((math.cos(a), math.sin(a), 0))
            m.tubo(c - ARRIBA * .01, c + d * .085 - ARRIBA * .02, .006, .005, 4, tono=(1.3, .95, .45), caps=(False, False))
            m.torno(c + d * .095 - ARRIBA * .145, [(.008, 0), (.034, .035), (.036, .075), (.010, .125)], 8, "datiles", (1.35, 1.10, .85))


@pieza
def banda_redonda(m, r0, z0, r1, z1, reg, v0=None, v1=None, tono=1.0, n=18, k=1, veces=None, c=(0, 0)):
    """Una vuelta de algo redondo, de (r0, z0) abajo a (r1, z1) arriba, con el pedazo de franja de v0, arriba, a v1, abajo. veces = cuántos casilleros de franja entran en la vuelta."""
    n, al, an = cerca(n, max(8, n // 2)), REG[reg][3] / PX, REG[reg][2] / PX
    H = math.hypot(r1 - r0, z1 - z0)
    v0 = .01 if v0 is None else v0
    v1 = min(al - .01, v0 + H) if v1 is None else v1
    largo = veces or 2 * math.pi * max(r0, r1)
    if an < 4:
        largo = min(largo, an - .02)
    u, t = m.r.uniform(.01, max(.011, an - largo - .01)), terna(tono)

    def f(i, j):
        a, q = 2 * math.pi * i / n, j / k
        r = r0 + (r1 - r0) * q
        return V((c[0] + math.cos(a) * r, c[1] + math.sin(a) * r, z0 + (z1 - z0) * q)), uvr(reg, u + largo * i / n, v1 + (v0 - v1) * q), por(t, 1 + .08 * ruido((math.cos(a) * 2, math.sin(a) * 2, z0 + q), 1, 4))
    m.grilla(f, n, k, hacia=lambda p: V((p[0] - c[0], p[1] - c[1], (r0 - r1) / max(.01, z1 - z0) * .2)))


@pieza
def gola_redonda(m, r, z, alto, vuela, fondo, c=(0, 0), n=36):
    """La cornisa de hojas pintadas, en rueda: el toro abajo, las hojas que se abren, el filete, y adentro la azotea, hasta fondo."""
    o = V((*c, 0))
    m.torno(o + ARRIBA * z, [(r - .02, -.004), (r + .014, 0), (r + .022, .012), (r + .012, .026), (r - .01, .028)], n, "yeso", por(K.BLANCO, 1.02))
    m.torno(o + ARRIBA * z, [(r + .024, .008), (r + .025, .013), (r + .022, .018)], n, "yeso", Q.TINTA["rojo"])
    ho, fi = K.HOJAS / PX, K.FILETE / PX
    a, b, za, zb = r + .006, r + vuela, z + .026, z + alto
    med, vm, vuelta = (a + (b - a) * .30, za + (zb - za) * .62), ho + (fi - ho) * .62, 2 * math.pi * r
    banda_redonda(m, a, za, med[0], med[1], "gola", vm, ho, 1.12, n, veces=vuelta, c=c)
    banda_redonda(m, med[0], med[1], b, zb, "gola", fi, vm, 1.16, n, veces=vuelta, c=c)
    m.torno(o, [(b - .004, zb - .002), (b + .008, zb), (b + .008, zb + .026), (b - .034, zb + .026), (b - .036, zb - .02)], n, "yeso", K.BLANCO)
    piso_redondo(m, b - .030, fondo, zb - .010, "azotea", por(HONDO, 1.1), c)


@pieza
def piso_redondo(m, r1, r0, z, reg="azotea", tono=1.0, c=(0, 0), k=24):
    """Un aro acostado, de r0 a r1: la azotea que da la vuelta, o el ruedo pintado del reino."""
    k, o = cerca(k, 14), V((*c, 0))
    q = lambda r, i: o + V((math.cos(2 * math.pi * i / k) * r, math.sin(2 * math.pi * i / k) * r, z))
    ancho = min(REG[reg][2] / PX - .05, 2 * math.pi * r1)
    m.grilla(lambda i, j: (q((r1, r0)[j], i), uvr(reg, .02 + ancho * i / k, .02 + (r1 - r0) * j), terna(tono)), k, 1, hacia=ARRIBA)


@pieza
def obelisco(m, c, h=1.06, giro=0.0, r=.060):
    """Una aguja de granito rosado sobre su dado de arenisca, con la punta dorada y los signos hundidos."""
    c, a = V(c), giro + math.pi / 4
    m.bloque(c + ARRIBA * .030, (r * 2.85, r * 2.85, .090), "roca", .010, giro, tono=ARENA, sin=("z-",))
    z0, z1, r1 = .074, h - .10, r * .64
    e = [V((math.cos(a + math.pi / 2 * i), math.sin(a + math.pi / 2 * i), 0)) * math.sqrt(2) for i in range(4)]
    medio = lambda z: r + (r1 - r) * (z - z0) / (z1 - z0)
    for i in range(4):
        q, s = e[i], e[(i + 1) % 4]
        n, d = (q + s).normalized(), (s - q).normalized()
        for za, zb in ((z0, (z0 + z1) / 2), ((z0 + z1) / 2, z1)):
            m.cara([c + v * medio(z) + ARRIBA * z for v, z in ((q, za), (s, za), (s, zb), (q, zb))], [uvr("roca", .3 * i + u, .05 + v) for u, v in ((0, .45), (.12, .45), (.12, 0), (0, 0))], n, (.92, .52, .40))
        m.cara([c + q * r1 + ARRIBA * z1, c + s * r1 + ARRIBA * z1, c + ARRIBA * h], [uvr("bronce", *u) for u in ((.1, .275), (.25, .275), (.17, .175))], n + ARRIBA * .4, por(ORO, 1.5))
        g = cerca(max(1, int((z1 - z0) / .14)), 0)
        for j in range(g):
            z = z0 + .08 + (z1 - z0 - .10) * j / g
            Q.glifo(m, lambda a_, b_, c_=0.0, o=c + n * (medio(z) + .002), d=d, n=n: o + d * a_ + ARRIBA * b_ + n * c_, 0, z, r * .95, j * 5 + i * 2, (.34, .20, .14), .002)
