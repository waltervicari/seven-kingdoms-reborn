"""Las partes de una casa japonesa, que comparten las casas y, más adelante, los edificios de la etnia.

Lo que la hace reconocible a la cámara de juego es el techo: teja gris con las tapas en hileras claras, el caballete a lo ancho del frente y el hastial
chico parado sobre un faldón que da toda la vuelta (irimoya()). El cuerpo son postes de ciprés con paños de cal, papel o barrotes entre medio
(cuerpo()), levantado del suelo sobre pilotes (plataforma()).

Medidas en casilleros, frente al sur (-Y), Z arriba. Importar después de etnia.abrir(). GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
from contextlib import contextmanager

from mathutils import Matrix

import casas as C
import comunes as K
import malla
from atlas import PX
from malla import ARRIBA, V, alto_reg, pieza, por, ruido, terna, uvr

COLUMNAS = 43                          # de teja en la franja «kawara»: las pinta pintores.py
PASO = 2048 / COLUMNAS / PX            # de una tapa a la otra
TRAMOS, CARAS, PANO = 4, 4, .16        # de cerca: en cuántos tramos y caras va cada tapa, y cada cuánto se corta el agua. fuerte.py los baja: tiene muchos techos
FALTAN = 0.0                           # a cuántas tapas de cada cien, más o menos, les falta un pedazo: en el pueblo, a ninguna

# ---------- tonos: multiplican a la franja, de 0 a 2 ----------
PLATA, CENIZA, PIZARRA = (.80, .80, .81), (.72, .725, .74), (.57, .575, .59)      # teja: la nueva, la común y la vieja
CREMA, CAL, TAPIAL = (1.98, 1.76, 1.36), (1.95, 1.86, 1.68), (1.50, 1.12, .68)            # paredes
MIEL, TOSTADA, OSCURA = (1.30, 1.18, 1.02), (.98, .80, .62), (.52, .42, .34)             # ciprés: al sol, viejo, y ahumado
ROJIZA = (1.62, .84, .50)                                                                # los pilotes, con la franja «viga»
PIEDRA = (1.26, 1.26, 1.24)


@contextmanager
def puesto(m, x=0.0, y=0.0, z=0.0, giro=0.0):
    """Lo que se arma adentro queda corrido y girado (en grados)."""
    M = m.M
    m.M = M @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(giro), 4, "Z")
    try:
        yield
    finally:
        m.M = M


def mad(m, tono=MIEL, k=1.0):
    return por(tono, m.r.uniform(.88, 1.12) * k)


# ---------- techos de teja ----------
@pieza
def agua(m, a0, a1, c0, c1, tono=CENIZA, esp=.036, curva=.20, punta=.0, hund=.010, sem=1.0, cabios=True, tapas=True):
    """Un agua de tejas entre el alero a0-a1 y lo de arriba c0-c1, de izquierda a derecha mirándola de frente (c0 = c1, un triángulo). Como
    comunes.faldon, con cada tapa sobre la junta pintada de dos canales y su disco en el alero. Devuelve sobre(s, t): s a lo largo, t desde arriba."""
    a0, a1, c0, c1, t = V(a0), V(a1), V(c0), V(c1), terna(tono)
    d = (a1 - a0).normalized()
    W, S = (a1 - a0).length, ((a0 + a1) / 2 - (c0 + c1) / 2).length
    fuera = (a1 - a0).cross((c0 + c1) / 2 - (a0 + a1) / 2).normalized()
    fuera = fuera if fuera.z > 0 else -fuera
    afuera = V((d.y, -d.x, 0)).normalized()                # para dónde mira el alero
    al = min(S, alto_reg("kawara") - .012)
    n = max(2, round(W / PASO))
    ku, u0 = n * PASO / W, m.r.randrange(COLUMNAS) * PASO
    baja = (a0.z + a1.z - c0.z - c1.z) / 2

    def pos(s_, t_, e=0.0):
        p = c0.lerp(c1, s_).lerp(a0.lerp(a1, s_), t_)
        z = baja * ((1 - max(0, 1 - t_) ** (1 + curva)) - t_) + punta * abs(2 * s_ - 1) ** 3 * t_ ** 2
        return p + fuera * e + V((0, 0, z - hund * math.sin(math.pi * t_) * math.sin(math.pi * s_) + .006 * ruido(p, 3.0, sem) * (0 < t_ < 1)))
    x_de = lambda s_, t_: (c0.lerp(c1, s_).lerp(a0.lerp(a1, s_), t_) - a0).dot(d)
    nu, nv = max(2, round(W / (.40 if malla.BAJO else PANO))), (2 if S > .22 else 1) if malla.BAJO else (TRAMOS if S > .22 else 2)

    def arriba(i, j):
        s_, t_ = i / nu, j / nv
        return pos(s_, t_, esp), uvr("kawara", u0 + x_de(s_, t_) * ku, .006 + al * t_), por(t, 1 + .07 * ruido(pos(s_, t_), 4.0, sem))
    m.grilla(arriba, nu, nv, hacia=fuera)
    for i in range(nu):                                    # el alero: el canto de las tejas y, abajo, la tabla que las sostiene
        for e0, e1, reg, k in ((esp, esp * .42, "tapa", por(t, .92)), (esp * .42, -.006, "cepillada", por(MIEL, .90))):
            q = [pos(i / nu, 1, e0), pos((i + 1) / nu, 1, e0), pos((i + 1) / nu, 1, e1), pos(i / nu, 1, e1)]
            m.cara(q, [uvr(reg, .3 + W * f, v) for f, v in ((i / nu, .01), ((i + 1) / nu, .01), ((i + 1) / nu, .04), (i / nu, .04))], afuera, k)
    for s_, sg in ((0, -1), (1, 1)):
        for j in range(nv):
            q = [pos(s_, j / nv, esp), pos(s_, (j + 1) / nv, esp), pos(s_, (j + 1) / nv, 0), pos(s_, j / nv, 0)]
            m.cara(q, [uvr("tapa", *p) for p in ((.01, .01), (.10, .01), (.10, .05), (.01, .05))], d * sg, por(t, .8))
    m.cara([pos(0, 1), pos(1, 1), pos(1, .1), pos(0, .1)], [uvr("piso", *p) for p in ((.1, .02), (.6, .02), (.6, .3), (.1, .3))], -fuera, por(TOSTADA, .55))
    if cabios and not malla.BAJO:                          # las puntas de los cabios que se ven por debajo
        for i in range(max(2, round(W / .11))):
            s_ = (i + .5) / max(2, round(W / .11))
            m.viga(pos(s_, .985, -.012), pos(s_, .55, -.012), .017, .020, arriba=fuera, bisel=0, reg="cepillada", tono=mad(m, MIEL, .85))
    if tapas:
        r = PASO * .215
        izq, Wc = (c0 - a0).dot(d), (c1 - c0).dot(d)
        der = W - izq - Wc
        for k in range(n + 1):
            x, q, uk = min(max(W * k / n, r), W - r), m.r.uniform(.90, 1.10), m.r.uniform(0, 4)
            t0 = max(.0, 1 - x / izq if izq > .01 else 0, 1 - (W - x) / der if der > .01 else 0)
            if t0 > .93:
                continue
            if FALTAN and (q_ := (ruido((k * 7.31, a0.x * 3.7, a0.y * 3.1), 1.0, sem) + 1) / 2) < .30 + FALTAN / 100:      # la misma de cerca y de lejos
                t0 = max(t0, .30 + .9 * q_)
            segs, caras = (nv if t0 < .5 else 1, 2) if malla.BAJO else (max(1, round(nv * (1 - t0))), CARAS)

            def tapa(i, j):
                t_, an = t0 + (1 - t0) * i / segs, math.pi * j / caras
                s_ = min(1, max(0, (x - izq * (1 - t_)) / max(1e-4, W * t_ + Wc * (1 - t_))))
                return pos(s_, t_, esp - .004) + d * (math.cos(an) * r) + fuera * (math.sin(an) * r * 1.05), uvr("tapa", uk + S * t_, .008 + .106 * j / caras), por(t, q * (.96 + .30 * math.sin(an)))
            m.grilla(tapa, segs, caras, hacia=fuera)
            c, R = tapa(segs, 0)[0].lerp(tapa(segs, caras)[0], .5) + afuera * .004 + ARRIBA * r * .10, r * 1.22
            kk = 3 if malla.BAJO else 7
            pts = [(math.cos(math.pi / 2 + 2 * math.pi * i / kk), math.sin(math.pi / 2 + 2 * math.pi * i / kk)) for i in range(kk)]
            m.cara([c + d * (a * R) + ARRIBA * (b * R) for a, b in pts], [uvr("disco", .0714 + a * .062, .0714 - b * .062) for a, b in pts], afuera, por(t, 1.35 * q))
    return lambda s_, t_: pos(s_, t_, esp)


@pieza
def lomo(m, pts, r=.030, tono=CENIZA, alza=.0):
    """Un caballete chico: una limatesa, el borde de un hastial."""
    K.lomo(m, [V(p) + ARRIBA * alza for p in pts], r, "tapa", por(tono, 1.28))


def limatesa(m, sobre, s_, tono=CENIZA, r=.032):
    """La que baja por el borde s_ de un agua, siguiéndole la curva, y se levanta en la punta."""
    q = (.0, .5, 1.0) if malla.BAJO else (.0, .25, .5, .75, .92, 1.0)
    lomo(m, [sobre(s_, k) + ARRIBA * (.012 * (k > .95)) for k in q], r, tono, .010)


@pieza
def oni(m, p, hacia, h=.12, tono=CENIZA):
    """La placa que cierra la punta de un caballete. p = el medio de su base; hacia = para dónde mira."""
    p, n = V(p), V(hacia).normalized()
    d = V((-n.y, n.x, 0))
    k = [(-.40, 0), (.40, 0), (.46, .45), (.30, .85), (.0, 1.0), (-.30, .85), (-.46, .45)] if not malla.BAJO else [(-.42, 0), (.42, 0), (.36, .75), (0, 1), (-.36, .75)]
    g = .034
    q = [p + d * (a * h) + ARRIBA * (b * h) for a, b in k]
    uv = [uvr("oni", .143 + a * .27, .275 - b * .265) for a, b in k]
    m.cara([v + n * g / 2 for v in q], uv, n, por(tono, 1.45))
    m.cara([v - n * g / 2 for v in q], uv, -n, por(tono, .9))
    c = p + ARRIBA * h * .5
    for i in range(1, len(q)):
        a, b = q[i], q[(i + 1) % len(q)]
        m.cara([a + n * g / 2, b + n * g / 2, b - n * g / 2, a - n * g / 2], [uvr("tapa", *v) for v in ((.1, .01), (.16, .01), (.16, .05), (.1, .05))], (a + b) / 2 - c, por(tono, 1.35))


@pieza
def caballete(m, a, b, alto=.078, ancho=.062, tono=CENIZA, onis=(True, True), sube=.014, placa=.125):
    """La cumbrera: tejas chatas apiladas con cal y una hilera de tapas arriba; las puntas, apenas levantadas."""
    a, b, t = V(a), V(b), terna(tono)
    L, n = (b - a).length, 2 if malla.BAJO else 6
    d = (b - a).normalized()
    lat, u = V((d.y, -d.x, 0)), m.r.uniform(0, 4)
    eje = lambda k: a.lerp(b, k / n) + ARRIBA * (sube * (2 * k / n - 1) ** 2)
    for sg in (-1, 1):
        m.grilla(lambda i, j: (eje(i) + lat * sg * ancho / 2 * (1.0 - .16 * j) + ARRIBA * (alto * j), uvr("cumbrera", u + L * i / n, .245 - .24 * j), por(t, 1.28)), n, 1, hacia=lat * sg)
    K.lomo(m, [eje(i) + ARRIBA * (alto - .006) for i in range(n + 1)], ancho * .52, "tapa", por(t, 1.30))
    for k, sg, si in ((0, -1, onis[0]), (n, 1, onis[1])):
        if si:
            oni(m, eje(k) + d * sg * .012 - ARRIBA * .022, d * sg, placa, tono)
        else:                                              # sin placa, el corte: dos tejas de punta
            e = eje(k)
            m.cara([e - lat * ancho / 2, e + lat * ancho / 2, e + lat * ancho * .42 + ARRIBA * alto, e - lat * ancho * .42 + ARRIBA * alto], [uvr("tapa", *v) for v in ((.02, .10), (.08, .10), (.08, .02), (.02, .02))], d * sg, t)


@pieza
def hastial(m, x, dy, z0, zt, zr, sg, reg="revoque", tono=CREMA, cy=0.0):
    """La pared de la punta, en x, mirando al este (sg = 1) o al oeste: el triángulo debajo de las tejas. dy = medio ancho; z0 = de dónde sale;
    zt = a qué altura arranca la pendiente; zr = la punta."""
    q = [(-dy, z0), (dy, z0), (dy, zt), (0, zr), (-dy, zt)]
    q = [p for i, p in enumerate(q) if i < 2 or zt - z0 > .004 or i == 3]
    u, al = m.r.uniform(0, 3), alto_reg(reg) - .02
    ev = min(1, al / (zr - z0))
    m.cara([V((x, cy + a, b)) for a, b in q], [uvr(reg, u + a + dy, .01 + (zr - b) * ev) for a, b in q], (sg, 0, 0), terna(tono))


@pieza
def tapajuntas(m, x, y0, z0, zr, sg, tono=MIEL, alto=.060, colgante=True):
    """Las dos tablas del hastial, debajo de las tejas, y en el medio la pieza que cuelga."""
    for s in (-1, 1):
        m.viga((x, s * y0, z0), (x, 0, zr), .022, alto, bisel=.12, reg="cepillada", tono=mad(m, tono, 1.15), caps=not malla.BAJO)
    if colgante:
        m.bloque((x + sg * .010, 0, zr - alto * 1.05), (.024, .055, .085), "cepillada", .010, tono=mad(m, tono, 1.2))


def dos_aguas(m, A, B, ze, zr, tono=CENIZA, pared=None, sem=1.0, curva=.14, placa=.125, reg="revoque", tono_pared=CREMA, tabla=MIEL, cabios=True, bordes=True, onis=(True, True)):
    """Techo a dos aguas con el caballete de este a oeste. A = medio largo, con el alero de la punta; B = medio fondo, con el alero; ze = el alero.
    pared = (x, medio fondo, z): dónde está el hastial y desde qué altura se ve su pared."""
    p = (zr - ze) / B
    s = agua(m, (-A, -B, ze), (A, -B, ze), (-A, 0, zr), (A, 0, zr), tono, curva=curva, sem=sem, cabios=cabios)
    n = agua(m, (A, B, ze), (-A, B, ze), (A, 0, zr), (-A, 0, zr), tono, curva=curva, sem=sem + 1, cabios=cabios)
    remate(m, A, B, ze, zr, s, n, tono, tabla, placa, bordes, onis)
    if pared:
        x, dy, z = pared
        for sg in (-1, 1):
            hastial(m, sg * x, dy, z, max(z, zr - p * dy - .012), zr - .012, sg, reg, tono_pared)


def remate(m, A, B, ze, zr, s, n, tono, tabla=MIEL, placa=.125, bordes=True, onis=(True, True)):
    """Lo que termina un dos aguas: el caballete, los cuatro caballetes que bajan por los bordes y las tablas del hastial."""
    q = (.03, .5, .97) if malla.BAJO else (.03, .3, .6, .97)
    for f in (s, n) if bordes else ():
        for k in (.045, .955):
            lomo(m, [f(k, t) for t in q], .026, tono, .008)
    for sg, si in ((-1, onis[0]), (1, onis[1])):
        if si:
            tapajuntas(m, sg * (A - .014), B * .96, ze + .012, zr - .010, sg, tabla)
    caballete(m, (-A - .004, 0, zr + .006), (A + .004, 0, zr + .006), tono=tono, placa=placa, onis=onis)


def falda(m, A, B, ze, a, b, zq, tono=CENIZA, punta=.030, curva=.22, sem=1.0, cy=0.0, cabios=True, lados_=(0, 1, 2, 3)):
    """Un faldón que da toda la vuelta: del alero (medio ancho A, medio fondo B) hasta la pared o el techo de arriba (a, b, a la altura zq)."""
    q = [(-A, -B, ze), (A, -B, ze), (A, B, ze), (-A, B, ze)]
    c = [(-a, cy - b, zq), (a, cy - b, zq), (a, cy + b, zq), (-a, cy + b, zq)]
    fs = {i: agua(m, q[i], q[(i + 1) % 4], c[i], c[(i + 1) % 4], tono, curva=curva, punta=punta, sem=sem + i, cabios=cabios) for i in lados_}
    for i in lados_:
        limatesa(m, fs[i], 0, tono)
    return fs


def irimoya(m, A, B, ze, a, b, zq, zr, tono=CENIZA, sale=.055, escalon=.030, punta=.030, sem=1.0, reg="celosia", tono_pared=(.9, .9, .9), tabla=MIEL, placa=.125, cabios=True):
    """El techo del dibujo: abajo, un faldón que da toda la vuelta; arriba, un dos aguas corto con el hastial chico y oscuro a cada costado. Donde se
    juntan queda un escalón, la raya que se ve a media altura en las casas medianas del juego. (A, B) = medio alero; (a, b) = medio quiebre."""
    falda(m, A, B, ze, a, b, zq, tono, punta, sem=sem, cabios=cabios)
    p = (zr - zq - escalon) / b
    g = b + .050
    za = zr - p * g
    s = agua(m, (-a - sale, -g, za), (a + sale, -g, za), (-a - sale, 0, zr), (a + sale, 0, zr), tono, curva=.10, sem=sem + 5, cabios=False)
    n = agua(m, (a + sale, g, za), (-a - sale, g, za), (a + sale, 0, zr), (-a - sale, 0, zr), tono, curva=.10, sem=sem + 6, cabios=False)
    remate(m, a + sale, g, za, zr, s, n, tono, tabla, placa)
    for sg in (-1, 1):
        hastial(m, sg * (a - .012), b, zq - .02, zq - .016, zr - .02, sg, reg, tono_pared)


def cuatro_aguas(m, A, B, ze, zr, tono=CENIZA, sem=1.0, punta=.028, curva=.20, placa=.125):
    """Faldones a los cuatro lados y un caballete corto."""
    r = A - B
    q = [(-A, -B, ze), (A, -B, ze), (A, B, ze), (-A, B, ze)]
    c = [((-r, 0, zr), (r, 0, zr)), ((r, 0, zr),) * 2, ((r, 0, zr), (-r, 0, zr)), ((-r, 0, zr),) * 2]
    for i in range(4):
        limatesa(m, agua(m, q[i], q[(i + 1) % 4], *c[i], tono, curva=curva, punta=punta, sem=sem + i), 0, tono)
    caballete(m, (-r - .03, 0, zr + .002), (r + .03, 0, zr + .002), tono=tono, placa=placa)


# ---------- paredes ----------
def placa(m, p, xa, xb, za, zb, reg, tono=1.0, hondo=.0, parada=False, u=None):
    """Un paño plano de pared, de xa a xb y de za a zb. parada = la franja va con la U para arriba: tablas de pie."""
    if xb - xa < .004 or zb - za < .004:
        return
    u, al = m.r.uniform(0, 4) if u is None else u, alto_reg(reg) - .012
    e = [(xa, za), (xb, za), (xb, zb), (xa, zb)]
    if parada:
        uv = [uvr(reg, u + z - za, .006 + min(al, xb - xa) * (x - xa) / (xb - xa)) for x, z in e]
    else:
        ev = al if reg in ("celosia", "papel") else min(al, zb - za)
        uv = [uvr(reg, u + x - xa, .006 + ev * (zb - z) / (zb - za)) for x, z in e]
    m.cara([p(x, z, hondo) for x, z in e], uv, p(0, 0, 1) - p(0, 0, 0), terna(tono))


@pieza
def cuerpo(m, w, d, z0, z1, caras, cx=0.0, cy=0.0, cal=CREMA, tono=MIEL, riel=.42, poste=.036, solera=.040, friso=.0, tabla=TOSTADA):
    """Las cuatro paredes de un piso: postes y, entre poste y poste, un paño. caras = una palabra por pared (sur, este, norte, oeste), una letra por paño:
    c cal entera; v cal abajo y barrotes arriba; h barrotes de arriba abajo; s corrediza de papel; p puerta corrida, con lo oscuro de adentro;
    t tablas de pie; a cal arriba y tablas abajo; n nada. riel = a qué parte del alto va el travesaño; friso = cal arriba de todo."""
    H = z1 - z0
    zr, zf = z0 + H * riel, z1 - friso
    for (o, dr, L), letras in zip(C.lados(w, d, cx, cy), caras):
        n, k = dr.cross(ARRIBA), len(letras)
        if not k:
            continue
        p = lambda a, b, c=0.0: o + dr * a + ARRIBA * b + n * c
        for i, q in enumerate(letras):
            xa, xb = L * i / k, L * (i + 1) / k
            if friso and q not in "cn":
                placa(m, p, xa, xb, zf, z1, "revoque", cal)
            if q == "c":
                placa(m, p, xa, xb, z0, z1, "revoque", cal)
            elif q in "va":
                placa(m, p, xa, xb, z0, zr, *(("revoque", cal) if q == "v" else ("piso", tabla)), parada=q == "a")
                placa(m, p, xa, xb, zr, zf, *(("celosia", 1.25, -.020) if q == "v" else ("revoque", cal)))
            elif q == "h":
                placa(m, p, xa, xb, z0, zf, "celosia", 1.25, -.016)
            elif q == "s":
                placa(m, p, xa, xb, z0, zf, "papel", (1.45, 1.40, 1.30), -.016, u=m.r.randrange(16) * 128 / PX + (128 / PX - (xb - xa)) / 2 * (xb - xa < 128 / PX))
            elif q == "p":
                xm = xa + (xb - xa) * .52
                placa(m, p, xa, xm, z0, zf, "hueco", 1.4, -.050)
                placa(m, p, xm, xb, z0, zf, "piso", tabla, -.018, parada=True)
                m.cara([p(xm, z0, -.018), p(xm, zf, -.018), p(xm, zf, -.050), p(xm, z0, -.050)], [uvr("cepillada", *v) for v in ((.1, .02), (.4, .02), (.4, .05), (.1, .05))], -dr, por(tabla, .8))
            elif q == "t":
                placa(m, p, xa, xb, z0, zf, "piso", tabla, .0, parada=True)
            if q in "va" and not malla.BAJO or q in "va" and xb - xa > .1:
                m.viga(p(xa, zr, .004), p(xb, zr, .004), .024, .026, bisel=.14, reg="cepillada", tono=mad(m, tono), caps=False, oculta=-n)
        for z, al in ((z0 + solera / 2, solera), (z1 - solera / 2, solera)):
            m.viga(p(-.022, z, .006), p(L + .022, z, .006), .040, al, bisel=.14, reg="cepillada", tono=mad(m, tono), oculta=-n)
        if friso:
            m.viga(p(0, zf, .004), p(L, zf, .004), .026, .026, bisel=.14, reg="cepillada", tono=mad(m, tono), caps=False, oculta=-n)
        for i in range(k):
            m.viga(p(L * i / k, z0, .0), p(L * i / k, z1, .0), poste, poste, arriba=dr, bisel=.16, reg="cepillada", tono=mad(m, tono, 1.04), caps=False)


@pieza
def plataforma(m, w, d, z, cx=0.0, cy=0.0, nx=3, ny=3, grueso=.044, tono=MIEL, pilote=.046, pilotes=ROJIZA, hondo=.14, lleno=False):
    """El piso levantado: tablas, el borde de vigas y los pilotes, cada uno sobre su piedra. Debajo queda oscuro. lleno = también el medio, si no lo tapa
    la casa."""
    e = min(.30, w / 2, d / 2)                               # lo que se ve de piso alrededor de la casa: la franja no da para más
    for i in range(k := math.ceil((d - 2 * e) / .29) if lleno else 0):
        y0, y1 = (cy - d / 2 + e + (d - 2 * e) * (i + s) / k for s in (0, 1))
        u = m.r.uniform(0, 4)
        m.cara([V((cx + s * (w / 2 - e), y, z)) for s, y in ((-1, y0), (1, y0), (1, y1), (-1, y1))], [uvr("piso", u + a * (w - 2 * e), .006 + b * (y1 - y0)) for a, b in ((0, 1), (1, 1), (1, 0), (0, 0))], ARRIBA, por(tono, 1.05))
    for (o, dr, L), k in zip(C.lados(w, d, cx, cy), (nx, ny, nx, ny)):
        n = dr.cross(ARRIBA)
        p = lambda a, b, c=0.0: o + dr * a + ARRIBA * b + n * c
        u = m.r.uniform(0, 4)
        q = [(0, 0), (L, 0), (L - e, -e), (e, -e)]
        m.cara([p(a, z, b) for a, b in q], [uvr("piso", u + a, .006 - b) for a, b in q], ARRIBA, por(tono, 1.05))
        m.viga(p(-.012, z - grueso / 2, -.012), p(L + .012, z - grueso / 2, -.012), .038, grueso, bisel=.14, reg="cepillada", tono=mad(m, tono), oculta=-n)
        placa(m, p, hondo, L - hondo, .0, z - .01, "hueco", 1.0, -hondo)
        for i in range(k):
            a = .035 + (L - .07) * i / k
            m.viga(p(a, .012, -.036), p(a, z - grueso, -.036), pilote, pilote, arriba=dr, bisel=.20, tono=mad(m, pilotes), caps=False)
            if not malla.BAJO:
                m.roca(p(a, .006, -.036), .040, .5, m.r.uniform(.85, 1.1))


@pieza
def baranda(m, pts, z, alto=.105, paso=.26, tono=MIEL):
    """Baranda baja de dos varas; la de arriba pasa de largo en las esquinas."""
    for a, b in zip(pts, pts[1:]):
        a, b = V((*a, z)), V((*b, z))
        d, L = (b - a).normalized(), (b - a).length
        for i in range(max(1, round(L / paso)) + 1):
            p = a.lerp(b, i / max(1, round(L / paso)))
            m.viga(p, p + ARRIBA * alto, .020, .020, arriba=d, bisel=0, reg="cepillada", tono=mad(m, tono), caps=False)
        m.viga(a - d * .035 + ARRIBA * alto, b + d * .035 + ARRIBA * alto, .024, .022, bisel=0, reg="cepillada", tono=mad(m, tono, 1.1))
        m.viga(a + ARRIBA * alto * .52, b + ARRIBA * alto * .52, .014, .016, bisel=0, reg="cepillada", tono=mad(m, tono), caps=False)


@pieza
def escalones(m, x, y, z, ancho, largo, n=4, reino=0.0, tono=TOSTADA, reg="cepillada", lados_=True, costado=None):
    """Escalera derecha que baja hacia el sur desde (x, y, z). reino = 1: los escalones van del color del reino, como los de la sede."""
    for i in range(n):
        f = (i + .5) / n
        zz = z * (1 - (i + 1) / (n + 1))
        a = y - largo * f
        m.viga((x - ancho / 2, a, zz / 2), (x + ancho / 2, a, zz / 2), largo / n + .012, zz, bisel=.05 if not malla.BAJO else 0, reg="tabla" if reino else reg, tono=por((1.45, 1.38, 1.30) if i % 2 else (.95, .90, .85), 1) if reino else mad(m, tono), x=reino or None)
    for sg in (-1, 1) if lados_ else ():
        p, q = V((x + sg * (ancho / 2 + .016), y + .01, z)), V((x + sg * (ancho / 2 + .016), y - largo - .01, .02))
        if costado:
            m.viga(p - ARRIBA * .02, q, .05, .075, reg="cantera", bisel=.1, tono=costado)
        else:
            m.viga(p - ARRIBA * .02, q, .028, .050, reg="cepillada", bisel=.14, tono=mad(m, MIEL))


# ---------- piedra ----------
@pieza
def pie_de_cantera(m, w, d, h, talud=.07, cx=0.0, cy=0.0, tono=PIEDRA, hiladas=3):
    """El pie de una casa alta: piedras calzadas en seco, con la pared que se abre hacia abajo y las esquinas trabadas."""
    nv = 1 if malla.BAJO else 4
    sale = lambda f: talud * (1 - f) ** 1.5                  # f = 0 abajo, 1 arriba
    for o, dr, L in C.lados(w, d, cx, cy):
        n, u = dr.cross(ARRIBA), m.r.uniform(0, 4)
        nu = max(1, round(L / (.6 if malla.BAJO else .25)))

        def f(i, j):
            v, a = j / nv, L * i / nu
            s = sale(v)
            return o + dr * (a + (2 * i / nu - 1) * s) + n * s + ARRIBA * (h * v), uvr("cantera", u + a, .008 + min(h, .48) * (1 - v)), tono
        m.grilla(f, nu, nv, hacia=n)
        m.cara([o + ARRIBA * h, o + dr * L + ARRIBA * h, o + dr * (L - .14) + ARRIBA * h - n * .14, o + dr * .14 + ARRIBA * h - n * .14], [uvr("cantera", u + a, .02 + b) for a, b in ((0, 0), (L, 0), (L - .14, .14), (.14, .14))], ARRIBA, por(tono, 1.08))
    for sx in (-1, 1):
        for sy in (-1, 1):
            for i in range(hiladas):
                a, b = ((q * min(1, d / .6) for q in ((.20, .12) if (i + (sx * sy > 0)) % 2 else (.12, .20))))
                al, s = h / hiladas, sale((i + .5) / hiladas)
                m.bloque((cx + sx * (w / 2 + s - a / 2 + .012), cy + sy * (d / 2 + s - b / 2 + .012), al * (i + .5)), (a, b, al * .97), "sillar", .014, m.r.uniform(-.03, .03), jit=.006, tono=por(tono, m.r.uniform(.94, 1.14)),
                         sin=("x-" if sx > 0 else "x+", "y-" if sy > 0 else "y+", "z-"))


@pieza
def cerco(m, pts, alto=.20):
    """Cerco bajo de cañas atadas, de dos caras, con un palo en cada quiebre."""
    for a, b in zip(pts, pts[1:]):
        a, b = V((*a, 0)), V((*b, 0))
        n, L, u, h = (b - a).cross(ARRIBA).normalized(), (b - a).length, m.r.uniform(0, 4), ARRIBA * alto
        for sg in (1, -1):
            m.cara([a + n * sg * .009, b + n * sg * .009, b + n * sg * .009 + h, a + n * sg * .009 + h], [uvr("bambu", u, .24), uvr("bambu", u + L, .24), uvr("bambu", u + L, .01), uvr("bambu", u, .01)], n * sg, (1.0, .98, .90))
        m.cara([a - n * .009 + h, b - n * .009 + h, b + n * .009 + h, a + n * .009 + h], [uvr("bambu", u, .02), uvr("bambu", u + L, .02), uvr("bambu", u + L, .04), uvr("bambu", u, .04)], ARRIBA, (1.2, 1.17, 1.05))
    for p in pts:
        m.tubo((*p, 0), (*p, alto * 1.12), .017, .015, 7, reg="cepillada", tono=mad(m, TOSTADA), caps=(False, True))


# ---------- telas del reino ----------
@pieza
def cortina(m, o, d, w, h, panos=3, tono=1.05):
    """La cortina de una puerta, partida de abajo hasta la mitad: noren. o = el medio de arriba."""
    o, d = V(o), V(d).normalized()
    n = d.cross(ARRIBA)
    lw, lh = 320 / PX, 144 / PX
    m.tubo(o - d * (w / 2 + .035) + n * .004, o + d * (w / 2 + .035) + n * .004, .009, n=6, tono=(1.2, 1.0, .7))
    for k in range(panos):
        a, b = -w / 2 + w * k / panos, -w / 2 + w * (k + 1) / panos
        f = m.r.uniform(0, 6)
        for sg in (1, -1):
            def g(i, j):
                s, t = i / 2, j / 3
                x = a + (b - a) * (.5 + (s - .5) * (1 - .10 * t))
                e = .010 + .012 * t * math.sin(f + s * 4 + t * 2)
                return o + d * x - ARRIBA * (h * t) + n * (e + .002 * sg), uvr("noren", .006 + (lw - .012) * (x / w + .5), .006 + (lh - .012) * t), por(tono, 1 + 4 * (e - .012))
            m.grilla(g, 2, 1 if malla.BAJO else 3, hacia=n * sg) if not malla.BAJO else m.grilla(lambda i, j: g(2 * i, 3 * j), 1, 1, hacia=n * sg)


@pieza
def nobori(m, p, alto=.95, ancho=.15, largo=.62, d=(1, 0, 0), tono=1.05):
    """La bandera larga de un palo parado: la tela va atada de arriba y del costado. d = para dónde sale."""
    p, d = V(p), V(d).normalized()
    n = d.cross(ARRIBA)
    m.tubo(p, p + ARRIBA * alto, .013, .009, 6, tono=(1.35, 1.12, .72))
    m.tubo(p + ARRIBA * (alto - .03) - d * .02, p + ARRIBA * (alto - .03) + d * (ancho + .025), .007, .006, 5, tono=(1.35, 1.12, .72))
    lw, lh, f = 1.0, 112 / PX, m.r.uniform(0, 6)
    nv = 3 if malla.BAJO else 9
    for sg in (1, -1):
        def g(i, j):
            t = j / nv
            e = .016 * math.sin(f + t * 5.5 + i * .8) * (.25 + t)
            return p + ARRIBA * (alto - .035 - largo * t) + d * (.014 + ancho * i / 2) + n * (e + .0015 * sg), uvr("nobori", .006 + (lw - .012) * t, .006 + (lh - .012) * i / 2), por(tono, 1 + 5 * e)
        m.grilla(g, 2, nv, hacia=n * sg)


@pieza
def aro(m, c, n, r=.080, grueso=.015):
    """Los aros del pie de la sede: una tronera redonda con el marco del color del reino."""
    c, n = V(c), V(n).normalized()
    a = ARRIBA.cross(n).normalized()
    b = n.cross(a)
    k = 8 if malla.BAJO else 14
    m.cara([c + n * .002 + (a * math.cos(2 * math.pi * i / k) + b * math.sin(2 * math.pi * i / k)) * r for i in range(k)], [uvr("hueco", .1, .05)] * k, n)
    m.torno(c, [(r + grueso, -.012), (r + grueso * .8, grueso * .55), (r - grueso * .8, grueso * .55), (r - grueso, -.004)], 14, "manto", 1.05, giro=Matrix((a, b, n)).transposed())
