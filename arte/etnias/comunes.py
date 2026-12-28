"""Piezas de casa que sirven para más de una etnia, con la franja del atlas y el tono como parámetros. De sólo lectura para el que hace una etnia: la que
quede corta se copia a su partes.py, con otro nombre, y se cambia ahí. Lo demás ya está en arte/normandos: casas.py (puerta, ventana, techo_paja,
chimenea, escalera_fuera...), obra.py (poste, pared_tablas, toldo, colgadura...) y objetos.py (barril, saco, leña, cerco, pozo...).

Medidas en casilleros, frente al sur (-Y), Z arriba. "reg" es una franja, de base o de la etnia. Importar después de etnia.abrir().
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import casas as C
import malla
from atlas import se_repite
from malla import ARRIBA, V, alto_reg, ancho_reg, pieza, por, ruido, terna, uvr


def _u(m, reg, largo):
    """Desde dónde se lee una franja, para algo de ese largo."""
    return m.r.uniform(0, 4) if se_repite(reg) else m.r.uniform(.01, max(.011, ancho_reg(reg) - largo - .01))


# ---------- paredes ----------
def paredes(m, w, d, z0, z1, reg, tono=1.0, sur=(), este=(), norte=(), oeste=(), talud=0.0, cx=0.0, cy=0.0, fondo=.06):
    """Las cuatro paredes de un piso, lisas, con sus huecos: [("p" puerta | "v" ventana | "h" hueco pelado, x, z desde z0, ancho, alto, {opciones})], como en
    casas.pared. talud = cuánto se mete cada pared arriba, en casilleros: las egipcias, las mayas y las de adobe no son derechas."""
    desde, manchas = len(m.P), len(m.manchas)
    for (o, dr, L), hs in zip(C.lados(w, d, cx, cy), (sur, este, norte, oeste)):
        o = o + ARRIBA * z0
        m.muro(o, dr, L, z1 - z0, reg, [h[1:5] for h in hs], tono=terna(tono), fondo=fondo)
        for h in hs:
            if h[0] != "h":
                (C.puerta if h[0] == "p" else C.ventana)(m, o, dr, *h[1:5], **(h[5] if len(h) > 5 else {}))
    if talud:
        def corre(p):
            k = max(0.0, (p.z - z0) / (z1 - z0)) * talud
            return V((cx + (p.x - cx) * (1 - 2 * k / w), cy + (p.y - cy) * (1 - 2 * k / d), p.z))
        m.P[desde:] = [corre(p) for p in m.P[desde:]]
        m.manchas[manchas:] = [(corre(p), *q) for p, *q in m.manchas[manchas:]]


@pieza
def azotea(m, w, d, z, reg, tono=1.0, alto=.07, grueso=.05, puntas=0, cx=0.0, cy=0.0, sale=.0):
    """Techo plano con su pretil. puntas = cuántos dientes por lado; 0, liso. sale = lo que el pretil pasa de la pared."""
    t = terna(tono)
    a, b = min(w, ancho_reg(reg) - .02), min(d, alto_reg(reg) - .02)
    u = _u(m, reg, a)
    q = [V((cx + x * w / 2, cy + y * d / 2, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    m.cara(q, [uvr(reg, u + (x + 1) / 2 * a, .01 + (1 - y) / 2 * b) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], ARRIBA, por(t, .92))
    for i, (o, dr, L) in enumerate(C.lados(w + 2 * sale, d + 2 * sale, cx, cy)):
        c = o + dr * (L / 2) + ARRIBA * (z + alto / 2) - dr.cross(ARRIBA) * (grueso / 2)
        g = math.atan2(dr.y, dr.x)
        m.bloque(c, (L - (.002 if i % 2 else 0), grueso, alto), reg, .010, g, tono=por(t, m.r.uniform(1.0, 1.08)), sin=("z-",))
        for k in range(puntas):
            x = L * (k + .5) / puntas
            m.bloque(o + dr * x + ARRIBA * (z + alto + alto * .45) - dr.cross(ARRIBA) * (grueso / 2), (L / puntas * .52, grueso, alto * .9), reg, .008, g, tono=por(t, m.r.uniform(1.0, 1.10)), sin=("z-",))


@pieza
def columna(m, c, r, h, reg="sillar", tono=1.0, base=True, capitel=True, n=10):
    """Fuste que se afina, con base y capitel cuadrados."""
    c, t = V(c), terna(tono)
    b = r * .5 if base else 0
    k = r * .6 if capitel else 0
    if base:
        m.bloque(c + ARRIBA * (b / 2), (r * 2.7, r * 2.7, b), reg, .006, tono=por(t, .96), sin=("z-",))
    m.torno(c, [(r * 1.05, b), (r, b + r * .4), (r * .84, h - k - r * .35), (r * 1.15, h - k)], n, reg, t)
    if capitel:
        m.bloque(c + ARRIBA * (h - k / 2), (r * 2.7, r * 2.7, k), reg, .006, tono=por(t, 1.06))


# ---------- techos ----------
def faldon(m, a0, a1, c0, c1, reg, tono=1.0, esp=.05, curva=0.0, punta=0.0, hund=.02, lomos=0.0, lomo_tono=1.0, sem=1.0, canto=None, u=None):
    """Un agua de cualquier techo, entre el alero a0-a1 y la cumbrera c0-c1, de izquierda a derecha mirándolo de frente (c0 = c1, un triángulo).
    La franja va con la U a lo largo del alero y la V desde la cumbrera hasta el alero. esp = grueso, que se ve en el borde.
    curva = 0, derecho; .3 a .6, empinado arriba y casi chato abajo, como los de China y Japón. punta = cuánto suben las esquinas del alero.
    lomos = cada cuánto baja una hilera de tejas redondas (.08 a .11); 0, ninguna. Devuelve sobre(s, t): el punto de arriba; s de 0 a 1 a lo largo, t desde la cumbrera."""
    a0, a1, c0, c1, t = V(a0), V(a1), V(c0), V(c1), terna(tono)
    W, S = (a1 - a0).length, ((a0 + a1) / 2 - (c0 + c1) / 2).length
    fuera = ((a1 - a0).cross((c0 + c1) / 2 - (a0 + a1) / 2)).normalized()
    fuera = fuera if fuera.z > 0 else -fuera
    al = min(S, alto_reg(reg) - .012)
    u = _u(m, reg, W) if u is None else u
    baja = (a0.z + a1.z - c0.z - c1.z) / 2

    def pos(s_, t_, e=0.0):
        p = c0.lerp(c1, s_).lerp(a0.lerp(a1, s_), t_)
        z = baja * ((1 - max(0, 1 - t_) ** (1 + curva)) - t_) + punta * abs(2 * s_ - 1) ** 3 * t_ ** 2
        return p + fuera * e + V((0, 0, z - hund * math.sin(math.pi * t_) * math.sin(math.pi * s_) + .008 * ruido(p, 3.0, sem) * (0 < t_ < 1)))
    nu, nv = max(2, round(W / (.30 if malla.BAJO else .12))), (2 if curva or hund else 1) if malla.BAJO else 5

    def arriba(i, j):
        s_, t_ = i / nu, j / nv
        k = 1 + .08 * ruido(pos(s_, t_), 4.0, sem)
        x = (c0.lerp(c1, s_).lerp(a0.lerp(a1, s_), t_) - a0).dot((a1 - a0).normalized())
        return pos(s_, t_, esp), uvr(reg, u + x, .006 + al * t_), por(t, k)
    m.grilla(arriba, nu, nv, hacia=fuera)
    canto = canto or reg
    ca = min(alto_reg(canto) - .01, max(esp, .03))
    for i in range(nu):                                     # el borde del alero, y el de abajo
        q = [pos(i / nu, 1, esp), pos((i + 1) / nu, 1, esp), pos((i + 1) / nu, 1, 0), pos(i / nu, 1, 0)]
        m.cara(q, [uvr(canto, .1 + W * f, v) for f, v in ((i / nu, .004), ((i + 1) / nu, .004), ((i + 1) / nu, ca), (i / nu, ca))] if se_repite(canto) else [uvr(canto, *p) for p in ((.01, .004), (.06, .004), (.06, ca), (.01, ca))],
               (a0 + a1 - c0 - c1), [por(t, 1.05)] * 2 + [por(t, .55)] * 2)
    for s_, sg in ((0, -1), (1, 1)):                        # y los dos costados
        for j in range(nv):
            q = [pos(s_, j / nv, esp), pos(s_, (j + 1) / nv, esp), pos(s_, (j + 1) / nv, 0), pos(s_, j / nv, 0)]
            m.cara(q, [uvr(canto, *p) for p in ((.01, .004), (.06, .004), (.06, ca), (.01, ca))], (a1 - a0) * sg, [por(t, 1.05)] * 2 + [por(t, .60)] * 2)
    m.cara([pos(0, 1), pos(1, 1), pos(1, .15), pos(0, .15)], [uvr("tabla", *p) for p in ((.1, .02), (.6, .02), (.6, .2), (.1, .2))], -fuera, (.42, .38, .34))
    if lomos:                               # derechas para abajo, también en un faldón que se angosta: cada una nace donde corta la limatesa
        n = max(2, round(W / lomos))
        r, lado_ = W / n * .30, (a1 - a0).normalized()
        izq, Wc = (c0 - a0).dot(lado_), (c1 - c0).dot(lado_)
        der = W - izq - Wc
        for k in range(n):
            x, q = W * (k + .5) / n, m.r.uniform(.88, 1.10)
            t0 = max(.01, 1 - x / izq if izq > .01 else 0, 1 - (W - x) / der if der > .01 else 0)
            segs, caras = (2 if curva else 1, 2) if malla.BAJO else (max(2, round(6 * (1 - t0))), 4)

            def teja(i, j):
                t_, an = t0 + (1 - t0) * i / segs, math.pi * j / caras
                s_ = min(1, max(0, (x - izq * (1 - t_)) / max(1e-4, W * t_ + Wc * (1 - t_))))
                p = pos(s_, t_, esp - .004) + lado_ * (math.cos(an) * r) + fuera * (math.sin(an) * r * .9)
                return p, uvr(reg, u + x + .02 * j / caras, .006 + al * t_), por(t, q * lomo_tono * (.80 + .28 * math.sin(an)))
            m.grilla(teja, segs, caras, hacia=fuera)
    return lambda s_, t_: pos(s_, t_, esp)


def dos_aguas(m, w, d, zb, pend, reg, tono=1.0, alero=.08, hastial=.07, esp=.05, cumbrera=.035, reg_cumbrera=None, sem=1.0, cx=0.0, cy=0.0, **k):
    """Techo a dos aguas con la cumbrera de sur a norte, el hastial al frente. zb = dónde termina la pared; pend = cuánto sube por casillero. Lo demás
    (curva, punta, lomos, canto, hund) es de faldon(). Devuelve la altura de la cumbrera. El triángulo de la pared: hastial_liso()."""
    zr, med = zb + pend * w / 2, w / 2 + alero
    ze, y0, y1 = zr - pend * med, cy - d / 2 - hastial, cy + d / 2 + hastial
    for sg in (-1, 1):
        a, b = (y1, y0) if sg < 0 else (y0, y1)
        faldon(m, (cx + sg * med, a, ze), (cx + sg * med, b, ze), (cx, a, zr), (cx, b, zr), reg, tono, esp, sem=sem + sg, **k)
    # las dos aguas se separan arriba tanto como su grueso: la cumbrera tapa ese hueco, aunque se pida más fina
    hy = math.hypot(1, pend)
    r = max(cumbrera, esp * pend / hy * 1.15 + .012)
    z = zr + esp / hy - r * .30
    lomo(m, [(cx, y0 - .01, z), (cx, y1 + .01, z)], r, reg_cumbrera or reg, tono)
    return z + r


def cuatro_aguas(m, w, d, zb, pend, reg, tono=1.0, alero=.10, esp=.05, cumbrera=.035, reg_cumbrera=None, sem=1.0, cx=0.0, cy=0.0, punta=0.0, **k):
    """Techo de cuatro aguas, o una pirámide si w = d: sirve también para un piso de pagoda. Devuelve la altura de arriba."""
    A, B = w / 2 + alero, d / 2 + alero
    c = min(A, B)
    zr, ze = zb + pend * (c - alero), zb - pend * alero
    r = V((A - c, B - c, 0))                   # la mitad de la cumbrera
    q = [V((cx - A, cy - B, ze)), V((cx + A, cy - B, ze)), V((cx + A, cy + B, ze)), V((cx - A, cy + B, ze))]
    n, s = V((cx, cy, zr)) + r, V((cx, cy, zr)) - r
    arriba = [(s, n), (n, n), (n, s), (s, s)] if A >= B else [(s, s), (s, n), (n, n), (n, s)]
    for i in range(4):
        faldon(m, q[i], q[(i + 1) % 4], *arriba[i], reg, tono, esp, sem=sem + i, punta=punta, **k)
    hy, curva = math.hypot(1, pend), k.get("curva", 0.0)
    g = max(cumbrera, esp * pend / hy * 1.15 + .012)
    for i in range(4):                         # las limatesas, que siguen la curva y tapan la junta de las dos aguas
        p, o = arriba[i][0], q[i]
        pts = [p.lerp(o, t) + ARRIBA * (esp / hy - g * .25 + (ze - zr) * ((1 - (1 - t) ** (1 + curva)) - t) + punta * t * t) for t in ((0, .5, 1) if malla.BAJO else (0, .2, .4, .6, .8, 1))]
        lomo(m, pts, g * .92, reg_cumbrera or reg, tono)
    if r.length > .02:
        lomo(m, [s + ARRIBA * (esp / hy - g * .2), n + ARRIBA * (esp / hy - g * .2)], g, reg_cumbrera or reg, tono)
    return zr + esp / hy + g * .8


@pieza
def lomo(m, pts, r, reg, tono=1.0):
    """Un burlete redondeado a lo largo de una línea: la cumbrera, una limatesa."""
    pts, t, n = [V(p) for p in pts], terna(tono), 3 if malla.BAJO else 6
    L = sum((b - a).length for a, b in zip(pts, pts[1:]))
    u, al = _u(m, reg, L), min(.12, alto_reg(reg) - .02)

    def f(i, j):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        lat = d.cross(ARRIBA).normalized()
        a = math.pi * (1.16 * j / n - .08)
        return pts[i] + lat * (math.cos(a) * r) + lat.cross(d) * (math.sin(a) * r), uvr(reg, u + L * i / (len(pts) - 1), .006 + al * j / n), por(t, .80 + .30 * math.sin(max(0, a)))
    m.grilla(f, len(pts) - 1, n, hacia=ARRIBA)
    for i, sg in ((0, -1), (len(pts) - 1, 1)):
        m.cara([f(i, j)[0] for j in range(n + 1)], [uvr(reg, .01 + .01 * j, .01 + .01 * (j % 2)) for j in range(n + 1)], (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]) * sg, por(t, .75))


def hastial_liso(m, w, d, zb, pend, reg, tono=1.0, hueco=None, cx=0.0, cy=0.0):
    """Los dos triángulos de pared que quedan debajo de un techo de dos_aguas. hueco = (x, z, ancho, alto) de una ventana sin nada, en el del frente."""
    for (o, dr, L), h in zip(C.lados(w, d, cx, cy)[::2], (hueco, None)):
        m.muro(o + ARRIBA * zb, dr, L, pend * L / 2, reg, [h] if h else [], tono=terna(tono), corte=lambda x: max(0.0, pend * min(x, L - x)))


def cupula(m, c, r, alto, reg, tono=1.0, perfil="media", n=16, remate=None):
    """perfil: "media" (una naranja), "bulbo" (de cebolla), "choza" (de paja, hasta el suelo) o "cono". remate = franja de la punta. Devuelve hasta dónde llega."""
    P = {"media": [(1, 0), (.97, .22), (.88, .45), (.70, .69), (.45, .88), (.20, .97), (.01, 1)],
         "bulbo": [(.86, 0), (1.0, .14), (1.02, .28), (.92, .45), (.68, .62), (.38, .76), (.14, .88), (.01, 1)],
         "choza": [(1.0, 0), (1.02, .16), (.96, .36), (.82, .57), (.60, .77), (.33, .92), (.12, .98), (.01, 1)],
         "cono": [(1.0, 0), (.98, .03), (.66, .36), (.34, .70), (.05, .98), (.01, 1)]}[perfil]
    m.torno(c, [(a * r, z * alto) for a, z in (P[::2] + ([P[-1]] if len(P) % 2 == 0 else []) if malla.BAJO else P)], n, reg, terna(tono))
    if remate:
        m.torno(V(c) + ARRIBA * (alto * .98), [(r * .05, 0), (r * .12, r * .08), (r * .04, r * .18), (r * .08, r * .26), (.001, r * .48)], 8, remate, 1.0)
    return V(c).z + alto


# ---------- plantas: en PLANTAS, de datos.py ----------
VERDE, SECA = (.62, .86, .30), (1.30, 1.10, .62)


@pieza
def hoja(m, p, hacia, largo, ancho, cae=.5, tono=VERDE, segs=3, reg="hoja"):
    """Una hoja larga que sale de p y se dobla para abajo, con las dos caras."""
    p, d = V(p), V(hacia).normalized()
    lat = d.cross(ARRIBA).normalized()
    segs, u = 2 if malla.BAJO else segs, m.r.uniform(.05, .3)
    q = []
    for i in range(segs + 1):
        t = i / segs
        w = ancho / 2 * (math.sin(math.pi * min(1, .18 + .82 * t)) + .02)
        c = p + d * (largo * t) - ARRIBA * (cae * largo * t * t)
        q.append((c - lat * w, c + lat * w, t))
    for (a, b, t0), (e, f, t1) in zip(q, q[1:]):
        nn = lat.cross(e - a).normalized()
        nn = nn if nn.z > 0 else -nn
        c0, c1 = (por(tono, .62 + .50 * t) for t in (t0, t1))
        for s_ in (1, -1):
            m.cara([a, b, f, e], [uvr(reg, u, .02), uvr(reg, u, .12), uvr(reg, u + .1, .12), uvr(reg, u + .1, .02)], nn * s_, [c0, c0, c1, c1], normales=[(nn + ARRIBA).normalized()] * 4)


@pieza
def palmera(m, c=(0, 0, 0), h=1.0, hojas=14, largo=.44, tono=VERDE, tronco=(1.05, .86, .62)):
    c = V(c)
    corre = V((m.r.uniform(-.10, .10), m.r.uniform(-.10, .10), 0))
    pts = [c + corre * (t * t) + ARRIBA * (h * t) for t in (0, .35, .7, 1)]
    for a, b, r0, r1 in zip(pts, pts[1:], (.042, .032, .027), (.032, .027, .030)):
        m.tubo(a, b, r0, r1, 8, tono=tronco, caps=(False, False))
    for k in range(hojas - 3 if malla.BAJO else hojas):
        a = 2.399 * k
        sube = .55 - .95 * k / hojas
        hoja(m, pts[-1], (math.cos(a), math.sin(a), sube), largo * m.r.uniform(.85, 1.1), .085, .60, por(tono, m.r.uniform(.85, 1.15)))


@pieza
def cana(m, c=(0, 0, 0), h=.8, varas=7, ancho=.16, tono=VERDE, vara=(1.0, 1.15, .52), hojas=4, largo=.20):
    """Mata de cañas con hojas: bambú (varas altas y muchas), maíz (bajas, de a una, hojas largas), papiro."""
    if malla.BAJO:
        varas, hojas, largo = math.ceil(varas * .6), max(2, hojas - 2), largo * 1.2
    for _ in range(varas):
        a, r = m.r.uniform(0, 6.28), ancho * math.sqrt(m.r.random())
        p = V(c) + V((math.cos(a) * r, math.sin(a) * r, 0))
        q = p + V((math.cos(a) * r * .7, math.sin(a) * r * .7, h * m.r.uniform(.72, 1.08)))
        m.tubo(p, q, .012, .007, 5, tono=vara, caps=(False, False))
        for k in range(hojas):
            b = 2.4 * k + a
            hoja(m, p.lerp(q, .35 + .65 * (k + 1) / hojas), (math.cos(b), math.sin(b), .7), largo * m.r.uniform(.8, 1.1), .045, .75, por(tono, m.r.uniform(.8, 1.2)), 2)


@pieza
def arbol(m, c=(0, 0, 0), h=.8, copa=VERDE, tronco=(.62, .52, .46), bolas=8, ancho=.25, hoja_=.075, reg="hoja"):
    """Árbol chico de copa a manchones: un frutal, un olivo (copa=(.80, .92, .62)), y en flor, que va con la franja blanca: un cerezo es
    copa=(1.45, .92, 1.22), reg="lienzo"."""
    c = V(c)
    q = c + V((m.r.uniform(-.05, .05), m.r.uniform(-.05, .05), h * .45))
    m.tubo(c, q, .034, .022, 7, tono=tronco, caps=(False, False))
    for k in range(bolas):
        a, r = 2.399 * k + m.r.uniform(-.3, .3), ancho * (.10 + .80 * math.sqrt(k / bolas))
        p = q + V((math.cos(a) * r, math.sin(a) * r, h * (.38 - .30 * k / bolas) + m.r.uniform(-.03, .03)))
        m.tubo(q - ARRIBA * .02, p, .014, .007, 5, tono=tronco, caps=(False, False))
        b, tono = ancho * m.r.uniform(.40, .56), m.r.uniform(.82, 1.12)
        azar = [(m.r.uniform(-1, 1), m.r.uniform(0, 6.28), m.r.uniform(0, 6.28), m.r.uniform(.70, 1.08), m.r.uniform(.78, 1.2)) for _ in range(30)]
        for z, lo, gira, lejos, t in azar[:10 if malla.BAJO else 30]:
            d = V((math.sqrt(1 - z * z) * math.cos(lo), math.sqrt(1 - z * z) * math.sin(lo), z))
            e = (d.orthogonal() * math.cos(gira) + d.cross(d.orthogonal()) * math.sin(gira)).normalized()
            s = hoja_ * (1.75 if malla.BAJO else 1)
            f = (d.cross(e) + d * .5).normalized() * s
            o, u = p + V((d.x, d.y, d.z * .8)) * (b * lejos), m.r.uniform(.02, min(.40, ancho_reg(reg) - .08))
            tt = por(copa, tono * t * (.66 + .34 * (z + 1) / 2 + .10))
            for sg in (1, -1):
                m.cara([o - e * s, o - f, o + e * s, o + f], [uvr(reg, u + x, y) for x, y in ((0, .07), (.03, .01), (.06, .07), (.03, .13))], d * sg, tt, normales=[(d + ARRIBA * .35).normalized()] * 4)
