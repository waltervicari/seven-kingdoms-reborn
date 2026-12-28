"""Las partes de una casa china, que comparten las casas y, más adelante, los edificios de la etnia.

Lo que la hace reconocible a la cámara de juego es el techo: teja parda y rojiza a rayas, empinada arriba y tendida abajo, con las limatesas y la
cumbrera claras que terminan en punta fuera del contorno (faldon_y_hastial()). El cuerpo son columnas rojas con paños de cal y ventanas de papel
(cuerpo()), sobre un zócalo de ladrillo gris con el borde de piedra (zocalo()).

Medidas en casilleros, frente al sur (-Y), Z arriba. Importar después de etnia.abrir(). GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
from contextlib import contextmanager

from mathutils import Matrix

import casas as C
import comunes as K
import malla
from atlas import PX, REG
from malla import ARRIBA, V, alto_reg, pieza, por, ruido, terna, uvr

COLUMNAS = 40                          # de teja en la franja «canal»: las pinta pintores.py
PASO = 2048 / COLUMNAS / PX            # de una tapa a la otra

# ---------- tonos: multiplican a la franja, de 0 a 2 ----------
TEJA, PARDA, QUEMADA = (1.0, 1.0, 1.0), (.90, .88, .90), (.78, .72, .76)        # la común, la vieja, y la que quedó cerca del fuego del horno
FILETE = (1.10, 1.08, 1.00)                                                     # cumbreras y limatesas
CAL, CREMA = (1.92, 1.86, 1.74), (1.80, 1.64, 1.38)
ROJA, OSCURA = (1.0, 1.0, 1.0), (.70, .72, .74)                                 # la madera pintada
CRUDA = (1.16, .94, .73)                                                        # y la que no se pintó, con la franja «viga»
PIEDRA = (1.20, 1.18, 1.10)


@contextmanager
def puesto(m, x=0.0, y=0.0, z=0.0, giro=0.0):
    """Lo que se arma adentro queda corrido y girado (en grados)."""
    M = m.M
    m.M = M @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(giro), 4, "Z")
    try:
        yield
    finally:
        m.M = M


def mad(m, tono=ROJA, k=1.0):
    return por(tono, m.r.uniform(.88, 1.12) * k)


def _s(i, n):
    """Los puntos a lo largo del alero, más juntos en las esquinas, que es donde se levanta."""
    q = 2 * i / n - 1
    return .5 + .5 * math.copysign(abs(q) ** (.62 if malla.BAJO else .75), q)


# ---------- techos de teja ----------
@pieza
def agua(m, a0, a1, c0, c1, tono=TEJA, esp=.036, curva=.30, punta=.0, vuela=.0, sube=.0, hund=.006, sem=1.0, alero=True, tapas=True, cabios=True):
    """Un agua de tejas entre el alero a0-a1 y lo de arriba c0-c1, de izquierda a derecha mirándola de frente (c0 = c1, un triángulo).
    curva: empinada arriba y tendida abajo. punta y vuela: cuánto suben y cuánto salen las esquinas del alero. sube: cuánto se levantan las puntas de la
    cumbrera. Devuelve sobre(s, t): s a lo largo, t desde arriba."""
    a0, a1, c0, c1, t = V(a0), V(a1), V(c0), V(c1), terna(tono)
    d = (a1 - a0).normalized()
    W, S = (a1 - a0).length, ((a0 + a1) / 2 - (c0 + c1) / 2).length
    fuera = (a1 - a0).cross((c0 + c1) / 2 - (a0 + a1) / 2).normalized()
    fuera = fuera if fuera.z > 0 else -fuera
    afuera = V((d.y, -d.x, 0)).normalized()                # para dónde mira el alero
    al = min(S, alto_reg("canal") - .012)
    u0 = (m.r.randrange(COLUMNAS) + 1.5) * PASO
    baja = (a0.z + a1.z - c0.z - c1.z) / 2

    def pos(s_, t_, e=0.0):
        p = c0.lerp(c1, s_).lerp(a0.lerp(a1, s_), t_)
        q = 2 * s_ - 1
        k = abs(q) ** 3.2 * t_ ** 2
        z = baja * ((1 - max(0, 1 - t_) ** (1 + curva)) - t_) + punta * k + sube * q * q * (1 - t_)
        return p + fuera * e + (afuera + d * math.copysign(1, q)) * (vuela * k) + V((0, 0, z - hund * math.sin(math.pi * t_) * math.sin(math.pi * s_) + .005 * ruido(p, 3.0, sem) * (0 < t_ < 1)))
    x_de = lambda s_, t_: (c0.lerp(c1, s_).lerp(a0.lerp(a1, s_), t_) - a0).dot(d)
    nu = (4 if punta or sube else max(2, round(W / .5))) if malla.BAJO else max(4, round(W / .13))
    nv = (2 if S > .22 else 1) if malla.BAJO else (5 if S > .30 else 3)

    def arriba(i, j):
        s_, t_ = _s(i, nu), j / nv
        return pos(s_, t_, esp), uvr("canal", u0 + x_de(s_, t_) - W / 2, .006 + al * t_), por(t, 1 + .07 * ruido(pos(s_, t_), 4.0, sem))
    m.grilla(arriba, nu, nv, hacia=fuera)
    if alero:
        for i in range(nu):                                # el canto de las tejas y, abajo, la tabla pintada que las sostiene
            s0, s1 = _s(i, nu), _s(i + 1, nu)
            for e0, e1, reg, k in ((esp, esp * .30, "lomera", por(t, .80)), (esp * .30, -.014, "laca", por(ROJA, 1.0))):
                m.cara([pos(s0, 1, e0), pos(s1, 1, e0), pos(s1, 1, e1), pos(s0, 1, e1)], [uvr(reg, .3 + W * f, v) for f, v in ((s0, .01), (s1, .01), (s1, .05), (s0, .05))], afuera, k)
    for s_, sg in ((0, -1), (1, 1)):
        for j in range(nv):
            q = [pos(s_, j / nv, esp), pos(s_, (j + 1) / nv, esp), pos(s_, (j + 1) / nv, 0), pos(s_, j / nv, 0)]
            m.cara(q, [uvr("lomera", *p) for p in ((.01, .01), (.10, .01), (.10, .05), (.01, .05))], d * sg, por(t, .7))
    n2 = 2 if punta else 1                                 # por debajo, las tablas
    for i in range(n2):
        s0, s1 = i / n2, (i + 1) / n2
        m.cara([pos(s0, 1), pos(s1, 1), pos(s1, .06), pos(s0, .06)], [uvr("tabla", *p) for p in ((.1, .02), (.6, .02), (.6, .3), (.1, .3))], -fuera, (.40, .28, .22))
    if alero and cabios and not malla.BAJO:                # las puntas de los cabios
        for i in range(max(2, round(W / .10))):
            s_ = (i + .5) / max(2, round(W / .10))
            m.viga(pos(s_, .975, -.014), pos(s_, .55, -.014), .018, .020, arriba=fuera, bisel=0, reg="laca", tono=mad(m, ROJA, .9))
    if tapas:
        r = PASO * .225
        izq, Wc = (c0 - a0).dot(d), (c1 - c0).dot(d)
        der = W - izq - Wc
        n = int((W / 2 - r) / PASO)                        # contadas desde el medio: así siguen derechas de un agua a la que está arriba
        for k in range(-n, n + 1):
            x, q, uk = W / 2 + k * PASO, m.r.choice((.84, .95, 1.02, 1.10, 1.20)), m.r.uniform(0, 4)
            t0 = max(.0, 1 - x / izq if izq > .01 else 0, 1 - (W - x) / der if der > .01 else 0)
            if t0 > .93:
                continue
            segs, caras = (nv if t0 < .5 else 1, 2) if malla.BAJO else (max(1, round(nv * (1 - t0))), 4)

            def tapa(i, j):
                t_, an = t0 + (1 - t0) * i / segs, math.pi * j / caras
                s_ = min(1, max(0, (x - izq * (1 - t_)) / max(1e-4, W * t_ + Wc * (1 - t_))))
                return pos(s_, t_, esp - .004) + d * (math.cos(an) * r) + fuera * (math.sin(an) * r * 1.10), uvr("lomera", uk + S * t_, .008 + .125 * j / caras), por(t, q * (.80 + .34 * math.sin(an)))
            m.grilla(tapa, segs, caras, hacia=fuera)
            if alero:
                c, R = tapa(segs, 0)[0].lerp(tapa(segs, caras)[0], .5) + afuera * .004 + ARRIBA * r * .10, r * 1.18
                kk = 3 if malla.BAJO else 7
                pts = [(math.cos(math.pi / 2 + 2 * math.pi * i / kk), math.sin(math.pi / 2 + 2 * math.pi * i / kk)) for i in range(kk)]
                m.cara([c + d * (a * R) + ARRIBA * (b * R) for a, b in pts], [uvr("disco", .0714 + a * .062, .0714 - b * .062) for a, b in pts], afuera, por(t, 1.25 * q))
    return lambda s_, t_: pos(s_, t_, esp)


@pieza
def filete(m, pts, r=.026, tono=FILETE, cola=.0):
    """Una hilera clara sobre el borde de un agua: limatesa o borde de hastial. cola = cuánto se levanta la punta de abajo, fuera del techo."""
    pts = [V(p) for p in pts]
    if cola:
        d = pts[-1] - pts[-2]
        d.z = 0
        pts.append(pts[-1] + d.normalized() * cola * .75 + ARRIBA * cola)
    n, t = (2 if malla.BAJO else 5), terna(tono)
    L, u = sum((b - a).length for a, b in zip(pts, pts[1:])), m.r.uniform(0, 4)

    def f(i, j):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        lat, an, k = d.cross(ARRIBA).normalized(), math.pi * (1.2 * j / n - .1), (.62 if cola and i == len(pts) - 1 else 1)
        return pts[i] + lat * (math.cos(an) * r * k) + lat.cross(d) * (math.sin(an) * r * 1.25 * k), uvr("caballete", u + L * i / (len(pts) - 1), .19 + .045 * j / n), por(t, .82 + .26 * math.sin(max(0, an)))
    m.grilla(f, len(pts) - 1, n, hacia=ARRIBA)
    for i, sg in ((0, -1), (len(pts) - 1, 1)):
        m.cara([f(i, j)[0] for j in range(n + 1)], [uvr("caballete", .01 + .01 * j, .20 + .01 * (j % 2)) for j in range(n + 1)], (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]) * sg, por(t, .85))


def limatesa(m, sobre, s_, tono=FILETE, r=.027, cola=.060, desde=.0):
    """La que baja por el borde s_ de un agua siguiéndole la curva, y termina en punta para arriba."""
    q = (.0, .45, .97) if malla.BAJO else (.0, .2, .4, .6, .8, .97)
    filete(m, [sobre(s_, desde + (1 - desde) * k) - ARRIBA * .004 for k in q], r, tono, cola)


@pieza
def cola_de_buho(m, p, hacia, h=.17, ancho=.052, tono=FILETE):
    """El remate de cada punta de la cumbrera, el que en los dibujos sale como un cuerno claro: una cola que se dobla para adentro (chiwei).
    p = el medio de su base; hacia = para afuera."""
    p, d, t = V(p), V(hacia).normalized(), terna(tono)
    lat = V((-d.y, d.x, 0))
    k = [((-.42, .0), (.34, .0)), ((-.36, .34), (.46, .34)), ((-.16, .60), (.46, .68)), ((-.10, .82), (.26, .98)), ((-.34, 1.10), (-.28, 1.16))]
    k = [k[0], k[1], k[3], k[4]] if malla.BAJO else k
    pt = lambda q, sg: p + d * (q[0] * h) + ARRIBA * (q[1] * h) + lat * (sg * ancho / 2 * (1 - .35 * q[1]))
    uv = lambda q: uvr("caballete", 1.0 + q[0] * h, .240 - min(.046, q[1] * h * .22))      # sólo la faja de cal
    for i, ((a, b), (c, e)) in enumerate(zip(k, k[1:])):
        for sg in (1, -1):
            m.cara([pt(q, sg) for q in (a, b, e, c)], [uv(q) for q in (a, b, e, c)], lat * sg, por(t, 1.0 + .06 * i))
        for q0, q1, n in ((a, c, -d), (b, e, d)):
            m.cara([pt(q0, 1), pt(q1, 1), pt(q1, -1), pt(q0, -1)], [uvr("caballete", 1 + .1 * q[1], .01 + .04 * s_) for q, s_ in ((q0, 0), (q1, 0), (q1, 1), (q0, 1))], n + ARRIBA * .2, por(t, 1.12))


@pieza
def cumbrera(m, a, b, alto=.078, ancho=.054, tono=FILETE, sube=.030, colas=(True, True), h=.17):
    """La cumbrera: tejas chatas entre dos fajas de cal, que se levanta hacia las puntas, y las dos colas."""
    a, b, t = V(a), V(b), terna(tono)
    L, n = (b - a).length, 2 if malla.BAJO else 8
    d = (b - a).normalized()
    lat, u = V((d.y, -d.x, 0)), m.r.uniform(0, 4)
    eje = lambda k: a.lerp(b, k / n) + ARRIBA * (sube * (2 * k / n - 1) ** 2)
    for sg in (-1, 1):
        m.grilla(lambda i, j: (eje(i) + lat * sg * ancho / 2 * (1.36 - .52 * j) + ARRIBA * (alto * j - .014 * (1 - j)), uvr("caballete", u + L * i / n, .245 - .24 * j), por(t, 1.02)), n, 1, hacia=lat * sg)
    K.lomo(m, [eje(i) + ARRIBA * (alto - .006) for i in range(n + 1)], ancho * .50, "lomera", por(TEJA, 1.05))
    for k, sg, si in ((0, -1, colas[0]), (n, 1, colas[1])):
        e = eje(k)
        m.cara([e - lat * ancho / 2, e + lat * ancho / 2, e + lat * ancho * .42 + ARRIBA * alto, e - lat * ancho * .42 + ARRIBA * alto], [uvr("caballete", *v) for v in ((.02, .24), (.08, .24), (.08, .02), (.02, .02))], d * sg, t)
        if si:
            cola_de_buho(m, e - d * sg * .035 + ARRIBA * alto * .35, d * sg, h, tono=tono)


@pieza
def hastial(m, x, dy, z0, zt, zr, sg, tono=CAL, reg="revoque"):
    """La pared de la punta, en x, mirando al este (sg = 1) o al oeste: el triángulo debajo de las tejas. dy = medio ancho; z0 = de dónde sale;
    zt = a qué altura arranca la pendiente; zr = la punta."""
    q = [(-dy, z0), (dy, z0), (dy, zt), (0, zr), (-dy, zt)]
    q = [p for i, p in enumerate(q) if i < 2 or zt - z0 > .004 or i == 3]
    u, ev = m.r.uniform(0, 3), min(1, (alto_reg(reg) - .02) / (zr - z0))
    m.cara([V((x, a, b)) for a, b in q], [uvr(reg, u + a + dy, .01 + (zr - b) * ev) for a, b in q], (sg, 0, 0), terna(tono))


@pieza
def tablas_del_viento(m, x, y0, z0, zr, sg, alto=.055, pez=True):
    """Las dos tablas pintadas que cierran el hastial, y en el medio la tablita calada que cuelga: el pez, que pide agua contra el incendio."""
    for s in (-1, 1):
        m.viga((x, s * y0, z0), (x, 0, zr), .020, alto, bisel=.12, reg="laca", tono=mad(m, ROJA, 1.05), caps=not malla.BAJO)
    if pez and not malla.BAJO:
        c, g = V((x + sg * .012, 0, zr - alto * .9)), .012
        k = [(-.026, .02), (.026, .02), (.034, -.045), (.012, -.080), (.026, -.115), (-.026, -.115), (-.012, -.080), (-.034, -.045)]
        for q in ((0, 1, 2, 3, 6, 7), (6, 3, 4, 5)):
            m.cara([c + V((sg * g, k[i][0], k[i][1])) for i in q], [uvr("laca", .3 + k[i][0], .1 + k[i][1]) for i in q], (sg, 0, 0), por(ROJA, 1.25))


def _bordes(m, s, n, r=.024):
    q = (.03, .55, .98) if malla.BAJO else (.03, .25, .5, .75, .98)
    for f in (s, n):
        for k in (.030, .970):
            filete(m, [f(k, t) for t in q], r, por(FILETE, .92))


def dos_aguas(m, A, B, ze, zr, tono=TEJA, pared=None, sem=1.0, curva=.26, sube=.028, punta=.022, h=.10, colas=(True, True), bordes=True, tono_pared=CAL):
    """Techo a dos aguas con la cumbrera de este a oeste, el de los dibujos 11 a 14. A = medio largo, con el alero de la punta; B = medio fondo, con el
    alero; ze = el alero. pared = (x, medio fondo, z): dónde está el hastial y desde qué altura se ve."""
    s = agua(m, (-A, -B, ze), (A, -B, ze), (-A, 0, zr), (A, 0, zr), tono, curva=curva, sube=sube, punta=punta, sem=sem)
    n = agua(m, (A, B, ze), (-A, B, ze), (A, 0, zr), (-A, 0, zr), tono, curva=curva, sube=sube, punta=punta, sem=sem + 1)
    if bordes:
        _bordes(m, s, n)
    for sg, si in ((-1, colas[0] or not pared), (1, colas[1] or not pared)):
        if si:
            tablas_del_viento(m, sg * (A - .014), B * .93, ze + .030, zr + sube - .012, sg)
    cumbrera(m, (-A - .004, 0, zr + .004), (A + .004, 0, zr + .004), tono=FILETE, sube=sube, colas=colas, h=h, alto=.062)
    if pared:
        x, dy, z = pared
        p = (zr - ze) / B
        for sg in (-1, 1):
            hastial(m, sg * x, dy, z, max(z, zr - p * dy - .035), zr - .006, sg, tono_pared)


def falda(m, A, B, ze, a, b, zq, tono=TEJA, punta=.070, vuela=.030, curva=.22, sem=1.0, cola=.060, cabios=True, cierra=False):
    """Un faldón que da toda la vuelta, con las cuatro puntas para arriba: del alero (medio ancho A, medio fondo B) hasta la pared o el techo de arriba
    (a, b, a la altura zq). cierra = una hilera clara donde toca la pared."""
    q = [(-A, -B, ze), (A, -B, ze), (A, B, ze), (-A, B, ze)]
    c = [(-a, -b, zq), (a, -b, zq), (a, b, zq), (-a, b, zq)]
    fs = [agua(m, q[i], q[(i + 1) % 4], c[i], c[(i + 1) % 4], tono, curva=curva, punta=punta, vuela=vuela, sem=sem + i, cabios=cabios) for i in range(4)]
    for f in fs:
        limatesa(m, f, 0, cola=cola)
        if cierra:
            filete(m, [f(0, 0) + ARRIBA * .004, f(1, 0) + ARRIBA * .004], .021)
    return fs


def faldon_y_hastial(m, A, B, ze, a, b, zq, zr, tono=TEJA, sale=.040, punta=.075, vuela=.030, sube=.030, sem=1.0, h=.17, colas=(True, True), cola=.060):
    """El techo de los dibujos 21 a 34 (xieshan): abajo, un faldón que da toda la vuelta; arriba, un dos aguas con el hastial chico a cada costado. Las
    tejas siguen de uno al otro, cada vez más empinadas. (A, B) = medio alero; (a, b) = medio quiebre."""
    falda(m, A, B, ze, a, b, zq, tono, punta, vuela, sem=sem, cola=cola)
    g = a + sale
    s = agua(m, (-g, -b - .012, zq - .010), (g, -b - .012, zq - .010), (-g, 0, zr), (g, 0, zr), tono, curva=.14, sube=sube, sem=sem + 5, alero=False)
    n = agua(m, (g, b + .012, zq - .010), (-g, b + .012, zq - .010), (g, 0, zr), (-g, 0, zr), tono, curva=.14, sube=sube, sem=sem + 6, alero=False)
    _bordes(m, s, n, .025)
    for sg in (-1, 1):
        tablas_del_viento(m, sg * (g - .012), b * .95, zq + .022, zr + sube - .012, sg)
        hastial(m, sg * (a + .004), b, zq - .03, zq - .02, zr - .01, sg, por(CREMA, .85))
    cumbrera(m, (-g - .004, 0, zr + .004), (g + .004, 0, zr + .004), sube=sube, h=h, colas=colas)


@pieza
def bola(m, c, r=.045, tono=FILETE):
    """El remate de un techo en punta: una perla de loza sobre su pie."""
    m.torno(c, [(r * 1.35, 0), (r * 1.1, r * .5), (r * .55, r * .9), (r * .95, r * 1.6), (r * 1.05, r * 2.2), (r * .7, r * 2.9), (.001, r * 3.7)], 10, "loza", (.62, .46, .26))


def en_punta(m, A, ze, zr, tono=TEJA, punta=.080, vuela=.032, curva=.34, sem=1.0, cola=.065, perla=.045):
    """Cuatro aguas que se juntan arriba, con una bola: el de los quioscos."""
    q, c = [(-A, -A, ze), (A, -A, ze), (A, A, ze), (-A, A, ze)], (0, 0, zr)
    for i in range(4):
        limatesa(m, agua(m, q[i], q[(i + 1) % 4], c, c, tono, curva=curva, punta=punta, vuela=vuela, sem=sem + i), 0, cola=cola)
    bola(m, V(c) + ARRIBA * .012, perla)


# ---------- paredes ----------
def placa(m, p, xa, xb, za, zb, reg, tono=1.0, hondo=.0, modulo=0):
    """Un paño plano de pared, de xa a xb y de za a zb. modulo = el ancho en píxeles de cada ventana u hoja de la franja: entran enteras."""
    if xb - xa < .004 or zb - za < .004:
        return
    e = [(xa, za), (xb, za), (xb, zb), (xa, zb)]
    if modulo:
        g = modulo / PX
        k = max(1, round((xb - xa) / (g * .72)))
        u, lw, ev = m.r.randrange(REG[reg][2] // modulo - k) * g, g * k, (alto_reg(reg) - .004) / (zb - za)
    else:
        u, lw, ev = m.r.uniform(0, 4 if REG[reg][2] >= 2048 else .3), xb - xa, min(1, (alto_reg(reg) - .012) / (zb - za))
    m.cara([p(x, z, hondo) for x, z in e], [uvr(reg, u + lw * (x - xa) / (xb - xa), .002 + ev * (zb - z)) for x, z in e], p(0, 0, 1) - p(0, 0, 0), terna(tono))


@pieza
def cuerpo(m, w, d, z0, z1, caras, cx=0.0, cy=0.0, cal=CAL, riel=.40, r=.021, dintel=.046, friso=.0, base=True):
    """Las cuatro paredes de un piso: columnas redondas y, entre columna y columna, un paño. caras = una palabra por pared (sur, este, norte, oeste), una
    letra por paño: c cal entera; v cal abajo y ventana arriba; h hojas de enrejado, cerradas; p la puerta, con una hoja abierta; o abierto, con lo oscuro
    de adentro; t tablas; n nada (sólo las columnas); - ni las columnas."""
    H = z1 - z0
    zr, zt = z0 + H * riel, z1 - dintel - friso
    for (o, dr, L), letras in zip(C.lados(w, d, cx, cy), caras):
        n, k = dr.cross(ARRIBA), len(letras)
        if not k or letras == "-":
            continue
        p = lambda a, b, c=0.0: o + dr * a + ARRIBA * b + n * c
        for i, q in enumerate(letras):
            xa, xb = L * i / k, L * (i + 1) / k
            if friso and q not in "cn":
                placa(m, p, xa, xb, zt, z1, "revoque", cal)
            if q == "c":
                placa(m, p, xa, xb, z0, z1, "revoque", cal)
            elif q == "v":
                e = r + .016
                placa(m, p, xa, xb, z0, zr, "revoque", cal)
                for x0, x1 in ((xa, xa + e), (xb - e, xb)):
                    placa(m, p, x0, x1, zr, zt, "revoque", cal)
                placa(m, p, xa + e, xb - e, zr, zt, "reja", (1.30, 1.30, 1.28), -.010, modulo=128)
                m.viga(p(xa + .02, zr, .006), p(xb - .02, zr, .006), .030, .022, bisel=.14, reg="laca", tono=mad(m, OSCURA), caps=False, oculta=-n)
            elif q == "h":
                placa(m, p, xa + r, xb - r, z0, zt, "puertas", (1.25, 1.20, 1.15), -.010, modulo=64)
            elif q == "p":
                xm = xa + (xb - xa) * .5
                placa(m, p, xa, xb, z0, zt, "hueco", 1.2, -.030)
                placa(m, p, xm, xb - r, z0, zt, "puertas", (1.20, 1.15, 1.10), -.008, modulo=64)
                bis, dd = p(xa + r, 0, 0), dr * .30 + n * .954                       # la hoja abierta, vista de canto
                for sg in (1, -1):
                    f = lambda a, b, c=0.0, sg=sg: bis + dd * a + ARRIBA * b + dr * (.004 * sg)
                    ab = (xb - xa) * .42
                    m.cara([f(0, z0), f(ab, z0), f(ab, zt), f(0, zt)], [uvr("puertas", *v) for v in ((.004, .46), (.139, .46), (.139, .004), (.004, .004))], dr * sg, (1.15, 1.10, 1.05))
            elif q == "o":
                placa(m, p, xa, xb, z0, zt, "hueco", 1.3, -.050)
            elif q == "t":
                placa(m, p, xa, xb, z0, zt, "tabla", (.95, .72, .56))
        m.viga(p(-.020, z1 - dintel / 2, .006), p(L + .020, z1 - dintel / 2, .006), .040, dintel, bisel=.14, reg="laca", tono=mad(m, ROJA, 1.05), oculta=-n)
        if friso:
            m.viga(p(0, zt, .004), p(L, zt, .004), .030, .024, bisel=.14, reg="laca", tono=mad(m, ROJA), caps=False, oculta=-n)
        for i in range(k):
            q = p(L * i / k, 0, .004)
            m.tubo(q + ARRIBA * z0, q + ARRIBA * z1, r * 1.05, r * .95, 8, reg="laca", tono=mad(m, ROJA, 1.10), caps=(False, False))
            if base and not malla.BAJO:
                m.torno(q + ARRIBA * z0, [(r * 1.75, 0), (r * 1.75, .012), (r * 1.2, .026)], 8, "piedra", PIEDRA)


@pieza
def zocalo(m, w, d, h=.07, cx=0.0, cy=0.0, borde=.030, tono=1.0):
    """El zócalo: ladrillo gris y, arriba, un borde de lajas claras. Lo de adentro no se cierra: lo tapa la casa; el ancho que se ve son .20."""
    e = min(.22, w / 2, d / 2)
    for i, (o, dr, L) in enumerate(C.lados(w, d, cx, cy)):
        n, u = dr.cross(ARRIBA), m.r.uniform(0, 4)
        p = lambda a, b, c=0.0: o + dr * a + ARRIBA * b + n * c
        if h - borde > .012:
            m.cara([p(0, 0), p(L, 0), p(L, h - borde), p(0, h - borde)], [uvr("ladrillo_gris", u + a, .01 + b) for a, b in ((0, h), (L, h), (L, 0), (0, 0))], n, terna(tono))
        k = 1 if malla.BAJO else max(2, round(L / .30))
        for q in range(k):                                 # las lajas del borde
            xa, xb = L * q / k, L * (q + 1) / k
            m.viga(p(xa - (.012 if not q else 0), h - borde / 2, -.044), p(xb + (.012 if q == k - 1 else -.003), h - borde / 2, -.044), .112, borde, bisel=.18, reg="losa", tono=por(PIEDRA, m.r.uniform(.92, 1.10)), caps=False, oculta=-n)
        q = [(0, 0), (L, 0), (L - e, -e), (e, -e)]
        m.cara([p(a, h - .003, b) for a, b in q], [uvr("ladrillo_gris", u + a, .01 - b) for a, b in q], ARRIBA, por(terna(tono), 1.05))


@pieza
def escalones(m, x, y, z, ancho=.22, largo=.14, n=2, alfombra=0.0):
    """Escalones de piedra que bajan al sur desde (x, y, z). alfombra = el ancho del paño del reino, como el de la escalera de la sede."""
    perf = [(y + .06, z + .004)]
    for i in range(n):
        zz, a = z * (1 - (i + 1) / (n + 1)), y - largo * (i + .5) / n
        m.bloque((x, a, zz / 2), (ancho, largo / n + .008, zz), "losa", .010, tono=por(PIEDRA, m.r.uniform(.94, 1.08)), sin=("z-",))
        f = y - largo * i / n + .003
        perf += [(f - .006, perf[-1][1]), (f - .006, zz + .004)]
    f = y - largo - .008
    perf += [(f, perf[-1][1]), (f, .004), (f - .05, .004)]
    if alfombra:
        u, v, l = m.r.uniform(.1, 1), m.r.uniform(.02, .3), 0
        for (ya, za), (yb, zb) in zip(perf, perf[1:]):
            g = math.hypot(yb - ya, zb - za)
            if g > .004:
                nn = (0, za - zb, ya - yb)
                m.cara([V((x + s * alfombra / 2, yy, zz)) for s, yy, zz in ((-1, ya, za), (1, ya, za), (1, yb, zb), (-1, yb, zb))], [uvr("manto", u + l + a, v + b * alfombra) for a, b in ((0, 0), (0, 1), (g, 1), (g, 0))], (0, za - zb or -.001, ya - yb + .001), (1.12, 1.12, 1.12))
            l += g


@pieza
def leon(m, x, y, mira=1, pedestal=.085, e=1.0):
    """Uno de los dos leones de piedra de la puerta de la sede, sentado sobre su pedestal con el paño del reino. mira = para qué lado gira la cabeza."""
    a = .115 * e
    m.bloque((x, y, pedestal / 2), (a, a, pedestal), "piedra", .008, tono=por(PIEDRA, 1.05), sin=("z-",))
    m.bloque((x, y, pedestal * .50), (a + .010, a + .010, pedestal * .56), "tabla", 0, tono=(1.35, 1.30, 1.25), x=1.0, sin=("z-", "z+"))
    c, t = V((x, y, pedestal)), por(PIEDRA, .98)
    m.torno(c + V((0, .018, 0)), [(.040 * e, 0), (.043 * e, .020), (.034 * e, .055), (.022 * e, .085), (.001, .092)], 8, "piedra", t)      # el lomo
    for s in (-1, 1):
        m.tubo(c + V((s * .020 * e, -.030 * e, 0)), c + V((s * .016 * e, -.012, .065 * e)), .013 * e, .015 * e, 6, reg="piedra", tono=t, caps=(False, False))
    m.torno(c + V((mira * .006, -.016 * e, .066 * e)), [(.018 * e, 0), (.036 * e, .012), (.036 * e, .032), (.022 * e, .052), (.001, .058)], 8, "piedra", por(t, 1.08))      # la cabeza, con la melena
    if not malla.BAJO:
        m.bloque(c + V((mira * .010, -.050 * e, .080 * e)), (.028, .024, .022), "piedra", .005, mira * -.3, tono=por(t, 1.1))


@pieza
def baranda(m, pts, z, alto=.10, paso=.22, tono=ROJA, reg="laca"):
    """Baranda de dos varas con sus parantes; pts = [(x, y)]."""
    for a, b in zip(pts, pts[1:]):
        a, b = V((*a, z)), V((*b, z))
        d, L = (b - a).normalized(), (b - a).length
        k = max(1, round(L / paso))
        for i in range(k + 1):
            p = a.lerp(b, i / k)
            m.viga(p, p + ARRIBA * alto * 1.10, .020, .020, arriba=d, bisel=0, reg=reg, tono=mad(m, tono), caps=False)
        m.viga(a - d * .012 + ARRIBA * alto, b + d * .012 + ARRIBA * alto, .024, .022, bisel=0, reg=reg, tono=mad(m, tono, 1.1))
        m.viga(a + ARRIBA * alto * .50, b + ARRIBA * alto * .50, .014, .016, bisel=0, reg=reg, tono=mad(m, tono), caps=False)


@pieza
def balcon(m, w, d, z, alto=.125, cy=0.0, cal=CAL):
    """La banda blanca de los dibujos 31 a 34: el antepecho encalado del piso de arriba, con su piso y el pasamanos rojo."""
    for o, dr, L in C.lados(w, d, 0, cy):
        n = dr.cross(ARRIBA)
        p = lambda a, b, c=0.0: o + dr * a + ARRIBA * b + n * c
        placa(m, p, 0, L, z, z + alto, "revoque", cal)
        m.cara([p(0, z + alto), p(L, z + alto), p(L - .05, z + alto, -.05), p(.05, z + alto, -.05)], [uvr("laca", .1 + a, .01 + b) for a, b in ((0, 0), (L, 0), (L - .05, .05), (.05, .05))], ARRIBA, por(ROJA, 1.05))
        m.cara([p(.05, z + alto, -.05), p(L - .05, z + alto, -.05), p(L - .05, z, -.05), p(.05, z, -.05)], [uvr("tabla", *v) for v in ((.1, .02), (.6, .02), (.6, .14), (.1, .14))], -n, (.62, .46, .36))
        m.cara([p(0, z + .01), p(L, z + .01), p(L - .16, z + .01, -.16), p(.16, z + .01, -.16)], [uvr("tabla", *v) for v in ((.1, .02), (.9, .02), (.8, .18), (.2, .18))], ARRIBA, (.80, .60, .46))
        m.viga(p(-.012, z + .010, .008), p(L + .012, z + .010, .008), .028, .034, bisel=.14, reg="laca", tono=mad(m, ROJA), oculta=-n)
        m.viga(p(-.014, z + alto + .008, -.008), p(L + .014, z + alto + .008, -.008), .036, .024, bisel=.14, reg="laca", tono=mad(m, ROJA, 1.10))
        m.viga(p(0, z, .004), p(0, z + alto + .045, .004), .034, .034, arriba=dr, bisel=.14, reg="laca", tono=mad(m, ROJA, 1.10))


# ---------- telas del reino ----------
@pieza
def pendon(m, p, alto=1.0, ancho=.16, largo=.52, d=(1, 0, 0), tono=1.05, z0=0.0, cola=.10):
    """La bandera de una taberna, colgada de un palo. d = para dónde sale. Termina en dos puntas."""
    p, d = V(p), V(d).normalized()
    n = d.cross(ARRIBA)
    m.tubo(p + ARRIBA * z0, p + ARRIBA * alto, .015, .010, 6, tono=(1.35, 1.12, .72))
    m.tubo(p + ARRIBA * (alto - .03) - d * .02, p + ARRIBA * (alto - .03) + d * (ancho + .025), .008, .007, 5, tono=(1.35, 1.12, .72))
    lw, lh, f = 1.0, 112 / PX, m.r.uniform(0, 6)
    nv = 3 if malla.BAJO else 9
    for sg in (1, -1):
        def g(i, j):
            t = j / nv
            e = .016 * math.sin(f + t * 5.5 + i * .8) * (.25 + t)
            return p + ARRIBA * (alto - .035 - (largo - cola * (i == 1)) * t) + d * (.014 + ancho * i / 2) + n * (e + .0015 * sg), uvr("pendon", .006 + (lw - .012) * t, .006 + (lh - .012) * i / 2), por(tono, 1 + 5 * e)
        m.grilla(g, 2, nv, hacia=n * sg)


@pieza
def guirnalda(m, a, b, cae=.07, alto=.085, tono=1.05, n=2):
    """Tela del reino atada en ondas a lo largo de una caña, con las puntas colgando."""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    nn, L = d.cross(ARRIBA), (b - a).length / n
    for k in range(n):
        o, nu = a + d * (L * k), 4 if malla.BAJO else 8
        u = m.r.uniform(.08, .98 - L)
        for sg in (1, -1):
            def g(i, j):
                s = i / nu
                c = cae * math.sin(math.pi * s)
                return o + d * (L * s) - ARRIBA * (c * (.55 + .9 * j) + alto * .35 * j) + nn * (.010 * sg + .016 * math.sin(math.pi * j)), uvr("pendon", u + L * s, .006 + .238 * j), por(tono, 1.18 - .20 * j)
            m.grilla(g, nu, 1, hacia=nn * sg)
    for k in range(n + 1):                                 # el nudo y lo que cuelga
        o, w = a + d * (L * k), .034
        for sg in (1, -1):
            m.cara([o + d * x + ARRIBA * z + nn * .022 * sg for x, z in ((-w * .5, .015), (w * .5, .015), (w * .8, -alto * 1.7), (-w * .8, -alto * 1.4))], [uvr("manto", *q) for q in ((.1, .1), (.1, .13), (.3, .14), (.28, .09))], nn * sg, por(tono, 1.15))


def bandera(l=1.02, h=.44):
    """La enseña: un rectángulo con el borde en dientes, como llamas. Nace en el origen y va hacia +X; el viento lo mueve el material."""
    m = malla.Malla(5)
    nu, nv, lw, lh = 14, 6, REG["insignia"][2] / PX, REG["insignia"][3] / PX

    def p(s, t, i, j):
        diente = i % 2 if 0 < i < nu else 0
        return V((l * s * (1 - .05 * t) + (.055 if i == nu and j % 2 else 0), 0, (.5 - t) * h * (1 - .10 * s) + (.040 * diente if j == 0 else -.045 * diente if j == nv else 0)))
    for lado in (1, -1):
        def f(i, j):
            s, t = i / nu, j / nv
            return p(s, t, i, j) + V((0, -.001 * lado, 0)), uvr("insignia", .010 + s * (lw - .020), .010 + t * (lh - .020)), (1, 1, 1)
        m.grilla(f, nu, nv, hacia=(0, -lado, 0))
    m.A = [1.0] * len(m.P)
    return m


# ---------- lo de alrededor ----------
@pieza
def tinaja(m, c, r=.06, h=.13, tono=(.62, .36, .20), tapa=False, boca=.62):
    """Vasija torneada y vidriada."""
    m.torno(c, [(r * .60, 0), (r * .92, h * .30), (r, h * .58), (r * .84, h * .82), (r * boca * .86, h * .92), (r * boca, h)] + ([(r * boca * .55, h + r * .20), (.001, h + r * .24)] if tapa else [(r * boca * .7, h * .97), (.001, h * .80)]), 12, "loza", tono)


@pieza
def canasto(m, c, r=.06, h=.07, tono=1.15, lleno=None):
    m.torno(c, [(r * .72, 0), (r, h), (r * .90, h), (r * .84, h * .72)], 10, "soga", tono)
    if lleno:
        c, k = V(c), 6 if malla.BAJO else 9
        m.cara([c + V((math.cos(6.283 * i / k) * r * .86, math.sin(6.283 * i / k) * r * .86, h * .80)) for i in range(k)], [uvr("matas", .2 + .12 * math.cos(6.283 * i / k), .2 + .12 * math.sin(6.283 * i / k)) for i in range(k)], ARRIBA, lleno)
