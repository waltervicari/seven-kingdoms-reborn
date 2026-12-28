"""Piezas de obra: con esto se arma cualquier edificio. Cada función agrega a una Malla y se corre dos veces: una para la versión de
cerca y otra, con malla.BAJO, para la de la cámara de juego.

Cómo se arma un edificio nuevo (mina, fábrica, mercado...), de abajo hacia arriba:
  1. m = Malla(semilla). Cada parte en su propia función, con m primero: def torre(m): ... Las nuevas llevan @pieza (malla.py); en las que ya
     estaban, m.sembrar("nombre del elemento") antes de cada parte: así la de lejos sale igual que la de cerca.
  2. Muros: m.muro_piedra (bloques grandes), pie_de_piedra, m.muro (sillar, mampo, revoque) o pared_tablas.
  3. Techos: m.tejado (tablilla), techo_tablas o m.faldon_paja, y sus tapas: cumbrera_tablas, m.rollo_paja.
  4. Detalle: hojas_porton, ventana_arco, puerta (casas.py), poste, lanza, toldo, estandarte, escudo_cometa, andamio, y objetos.py.
  5. m.mancha(punto, "hollin" | "chorro" | "oxido" | "remiendo" | "barro", ancho, largo) donde algo ensucia o se arregló.
  6. cerrar(m) y, con las dos versiones hechas, mapa.poner(grupos, nombre, tamaño).
El color del reino va en telas, escudos, franjas pintadas (x=1 en vigas y tablas, 'pinta' en los techos).
Escala: una piedra chica mide 0,07 celdas, una tabla 0,05, una tablilla 0,07. Lo grande se ve grande porque lo chico es chico.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

from mathutils import Matrix, Vector

import malla
from atlas import COMETA, PX, REG, TABLAS
from malla import ARRIBA, PARDO, pieza, por, ruido, terna, uvr

V = Vector


def en(x, y, giro=0.0, z=0.0, esc=1.0):
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(giro), 4, 'Z') @ Matrix.Scale(esc, 4)


def lados(w, d, cx=0, cy=0):
    """Las cuatro paredes, en orden sur, este, norte y oeste: esquina, dirección y largo."""
    return [(V((cx - w / 2, cy - d / 2, 0)), V((1, 0, 0)), w), (V((cx + w / 2, cy - d / 2, 0)), V((0, 1, 0)), d),
            (V((cx + w / 2, cy + d / 2, 0)), V((-1, 0, 0)), w), (V((cx - w / 2, cy + d / 2, 0)), V((0, -1, 0)), d)]


def cerrar(m, sem, amp=.012, inclina=(0, 0), rayos=32, suciedad=1.0):
    m.deformar(amp, 1.5, sem, .5, inclina)
    m.hornear(rayos, suciedad=suciedad, sem=sem)
    return m


# ---------- piedra ----------
def sillares(m, o, d, L, z0, z1, u0, huecos=(), paso=.2, fondo=.07, tono=None, corte=None, vacio=False):
    """Paño de sillar con las hiladas a la misma altura en todo el edificio. huecos en coordenadas absolutas de z."""
    H = z1 - z0
    m.muro(o + ARRIBA * z0, d, L, H, "sillar", [(a, b - z0, c, e) for a, b, c, e in huecos], paso=paso, fondo=fondo, u0=u0, v0=(-H - z0) % 1.0, tono=tono, corte=corte, vacio=vacio)


def pilastra(m, o, d, x, w, z0, z1, sale, u0, remate=.05):
    """Contrafuerte plano, el rasgo más normando de un torreón: tres caras de sillar y un hombro en pendiente."""
    n = d.cross(ARRIBA)
    a, b = o + d * x, o + d * (x + w)
    sillares(m, a + n * sale, d, w, z0, z1, u0 + x)
    sillares(m, a - n * .01, n, sale + .01, z0, z1, u0 + x - sale, paso=.4)
    sillares(m, b + n * sale, -n, sale + .01, z0, z1, u0 + x + w, paso=.4)
    p = [a + n * sale + ARRIBA * z1, b + n * sale + ARRIBA * z1, b + ARRIBA * (z1 + remate), a + ARRIBA * (z1 + remate)]
    m.cara(p, [uvr("piedra", .1, .1), uvr("piedra", .1 + w, .1), uvr("piedra", .1 + w, .03), uvr("piedra", .1, .03)], n + ARRIBA, (.92, .92, .9))
    for q, e in ((a, -d), (b, d)):
        m.cara([q + n * sale + ARRIBA * z1, q + ARRIBA * z1, q + ARRIBA * (z1 + remate)], [uvr("piedra", .1, .1), uvr("piedra", .15, .1), uvr("piedra", .15, .05)], e, (.85, .85, .83))


def cordon(m, o, d, L, z, sale=.022, h=.028, piezas=4, tono=1.05):
    """Moldura horizontal: divide los pisos y por debajo deja chorrear el agua."""
    n = d.cross(ARRIBA)
    k = max(1, piezas // 2) if malla.BAJO else piezas
    for i in range(k):
        m.bloque(o + d * (L * (i + .5) / k) + n * (sale / 2 - .01) + ARRIBA * z, (L / k * .995, sale + .02, h * m.r.uniform(.9, 1.1)), "sillar", .007, math.atan2(d.y, d.x),
                 tono=m.r.uniform(.92, 1.08) * tono, jit=.002, sin=("y+",))


def ventana_arco(m, o, d, x, z, w, h, luces=1, tono=1.08, dovelas=5):
    """Ventana de medio punto con dovelas; con dos luces lleva columnita. (x, z) = esquina de abajo; h incluye el arco."""
    n = d.cross(ARRIBA)
    p = lambda a, b, c=0.0: o + d * a + ARRIBA * b + n * c
    g = math.atan2(d.y, d.x)
    lw = w / luces
    for k in range(luces):
        cx = x + lw * (k + .5)
        r = lw / 2 - (.008 if luces > 1 else 0)
        zc = z + h - r
        # el hueco: pared del fondo oscura con forma de arco, apenas delante del muro
        pts = [p(cx - r, z, .003), p(cx + r, z, .003)] + [p(cx + r * math.cos(math.pi * i / 6), zc + r * math.sin(math.pi * i / 6), .003) for i in range(7)]
        m.cara(pts, [uvr("hueco", .1, .05)] * len(pts), n, (.8, .8, .8))
        k2 = 3 if malla.BAJO else dovelas
        for i in range(k2):
            an = math.pi * (i + .5) / k2
            gr = .034
            c = p(cx - math.cos(an) * (r + gr / 2), zc + math.sin(an) * (r + gr / 2), .008)
            B = Matrix((d * math.sin(an) + ARRIBA * math.cos(an), -n, ARRIBA * math.sin(an) - d * math.cos(an))).transposed().to_4x4()
            m.bloque(c, (math.pi * (r + gr / 2) / k2 * .97, .03, gr), "sillar", .005, base=B, tono=m.r.uniform(.88, 1.06) * tono, jit=.0015, sin=("y+", "z-"))
    if luces > 1 and not malla.BAJO:
        m.tubo(p(x + w / 2, z, .012), p(x + w / 2, z + h - lw / 2, .012), .010, n=6, reg="piedra", tono=1.15)
        m.bloque(p(x + w / 2, z + h - lw / 2 + .006, .012), (.034, .03, .018), "sillar", .004, g, tono=1.12)
    m.bloque(p(x + w / 2, z - .012, .012), (w + .06, .045, .024), "sillar", .006, g, tono=1.05 * tono, sin=("y+",))
    m.mancha(p(x + .02, z - .02, .01), "chorro", .035, .30, .8)
    m.mancha(p(x + w - .02, z - .02, .01), "chorro", .03, .22, .7)


def aspillera(m, o, d, x, z, h=.13, w=.022):
    n = d.cross(ARRIBA)
    p = lambda a, b, c=.004: o + d * a + ARRIBA * b + n * c
    m.cara([p(x - w / 2, z), p(x + w / 2, z), p(x + w / 2, z + h), p(x - w / 2, z + h)], [uvr("hueco", .1, .05)] * 4, n)
    if not malla.BAJO:
        g = math.atan2(d.y, d.x)
        for s in (-1, 1):
            m.bloque(p(x + s * (w / 2 + .016), z + h / 2, .004), (.03, .022, h * .98), "sillar", .005, g, tono=m.r.uniform(.95, 1.1), sin=("y+",))
        m.bloque(p(x, z + h + .014, .006), (w + .07, .026, .028), "sillar", .006, g, tono=1.05, sin=("y+",))
    m.mancha(p(x, z - .005, .01), "chorro", .03, .25, .8)


def piedras_al_pie(m, puntos, azar, r=(.022, .055)):
    for p in puntos:
        q = azar.uniform(*r)
        m.roca(V(p) + ARRIBA * q * .15, q, azar.uniform(.55, .8))


@pieza
def pie_de_piedra(m, cx, cy, w, d, h, hiladas=3, giro=0.0, prof=.036, talud=.05, ancho=(.14, .30), tono=PARDO, huecos=None, esquinas=True):
    """Pie cuadrado de bloques grandes, con las esquinas trabadas: de una torre, una chimenea, un cobertizo.
    huecos = {pared: [(s0, s1, za, zb)]}, con las paredes en el orden de lados()."""
    M = m.M
    m.M = M @ en(cx, cy, giro)
    for k, (o, dr, L) in enumerate(lados(w, d)):
        q = dr.cross(ARRIBA)
        m.muro_piedra([o, o + dr * L], [q, q], h, hiladas, ancho, prof, talud, tono, huecos=(huecos or {}).get(k, ()))
    z, i = -.02, 0
    while esquinas and z < h - .03:
        e = min(m.r.uniform(.12, .19), h - z)
        f = talud * (1 - (z + e / 2) / h) ** 1.4
        for sx in (-1, 1):
            for sy in (-1, 1):
                a, b = (.24, .15) if (i + (sx * sy > 0)) % 2 else (.15, .24)
                m.bloque((sx * (w / 2 - a / 2 + .030 + f), sy * (d / 2 - b / 2 + .030 + f), z + e / 2), (a, b, e * .95), "roca", .022, m.r.uniform(-.05, .05), jit=.013, tono=por(tono, m.r.uniform(.9, 1.25)),
                         sin=("x-" if sx > 0 else "x+", "y-" if sy > 0 else "y+", "z-"))
        z += e
        i += 1
    m.M = M


# ---------- madera ----------
def _tabla(m, p, d, n, w, z0, z1, u, fila, tono, e=.012, x=0.0, dobla=0.0):
    """Una tabla vertical: frente, cantos y testa. p = eje al ras de la pared."""
    zs = [z0, z1] if malla.BAJO or z1 - z0 < .15 else [z0] + [z0 + (z1 - z0) * t for t in (.10, .32, .66, .92)] + [z1]
    f = lambda z: p + ARRIBA * z + d * (dobla * (z - z0)) + n * (.004 * math.sin((z - z0) * 7 + fila))
    lv = 17 / PX
    v0 = (fila % TABLAS) * 22 / PX + 2.5 / PX
    for a, b in zip(zs, zs[1:]):
        ua, ub = u + a - z0, u + b - z0
        A, B = f(a), f(b)
        m.cara([A - d * w / 2 + n * e, A + d * w / 2 + n * e, B + d * w / 2 + n * e, B - d * w / 2 + n * e], [uvr("tabla", ua, v0), uvr("tabla", ua, v0 + lv), uvr("tabla", ub, v0 + lv), uvr("tabla", ub, v0)], n, tono, x=x)
        for s in (-1, 1):
            q = d * (s * w / 2)
            m.cara([A + q + n * e, A + q - n * .004, B + q - n * .004, B + q + n * e], [uvr("tabla", ua, v0), uvr("tabla", ua, v0 + .012), uvr("tabla", ub, v0 + .012), uvr("tabla", ub, v0)], d * s, tuple(c * .8 for c in tono), x=x)
    A = f(z1)
    m.cara([A - d * w / 2 + n * e, A + d * w / 2 + n * e, A + d * w / 2 - n * .01, A - d * w / 2 - n * .01], [uvr("testa", .1, .1), uvr("testa", .2, .1), uvr("testa", .2, .14), uvr("testa", .1, .14)], ARRIBA, tono, x=x)


def pared_tablas(m, o, d, L, z0, z1, huecos=(), ancho=.050, tono=(1, 1, 1), desparejo=.012, u=None, fila=None, pintada=None, fondo=True):
    """Tablones verticales de anchos y tonos distintos, clavados con dos travesaños. huecos = [(x, z, ancho, alto)] en z absoluta.
    De lejos es un solo paño con la misma parte de la franja «tabla»: se ve igual."""
    n = d.cross(ARRIBA)
    nt = max(1, round(L / ancho))
    w = L / nt
    u = m.r.uniform(.1, 2.2) if u is None else u
    fila = m.r.randrange(TABLAS) if fila is None else fila
    r = __import__("random").Random(int(u * 1e4) + fila)
    if fondo:
        m.cara([o - n * .03 + ARRIBA * z0, o + d * L - n * .03 + ARRIBA * z0, o + d * L - n * .03 + ARRIBA * z1, o - n * .03 + ARRIBA * z1], [uvr("hueco", .1, .05)] * 4, n)
    for i in range(nt):
        x = (i + .5) * w
        tr = [(z0, z1 + r.uniform(-1, 1) * desparejo)]
        for hx, hz, hw, hh in huecos:
            if hx - w * .3 < x < hx + hw + w * .3:
                tr = [q for a, b in tr for q in ((a, min(b, hz)), (max(a, hz + hh), b)) if q[1] - q[0] > .015]
        k = r.uniform(.80, 1.16)
        remiendo = r.random() < .07
        t = tuple(c * k * q for c, q in zip(tono, (1.30, 1.16, .98) if remiendo else (1, 1, 1)))
        pin = 1.0 if pintada and pintada(i, nt) else 0.0
        sal, dob, f = r.uniform(-.004, .004), r.uniform(-.008, .008), (fila + i + (3 if remiendo else 0))
        for a, b in tr:
            _tabla(m, o + d * x + n * sal, d, n, w - (.0035 if not malla.BAJO else 0), a, b, u + a - z0, f, t, x=pin, dobla=dob)


def travesano(m, o, d, xa, xb, z, alto=.042, sale=.022, tono=None, reg="viga", x=None, zb=None):
    n = d.cross(ARRIBA)
    m.viga(o + d * xa + n * (sale * .75) + ARRIBA * z, o + d * xb + n * (sale * .75) + ARRIBA * (z if zb is None else zb), sale, alto, tono=tono or m.r.uniform(.72, 1.02), caps=False, oculta=-n, reg=reg, x=x, bisel=.14)


def poste(m, a, b, r, tono=None, punta=0.0, n=8, segs=3, reg="viga", caps=(False, True)):
    """Tronco apenas descortezado: ni derecho ni redondo."""
    m.tubo(a, b, r * 1.08, r * .92, n, tono=tono or m.r.uniform(.72, 1.0), segs=segs, combado=r * .35, punta=punta, tono_punta=1.35, reg=reg, caps=caps)


def techo_agua(m, cx, cy, w, d, z_bajo, z_alto, vuelo=.08, pinta=None, tono=(1, 1, 1), hacia=0, u=None, hund=.022, faltan=.014):
    """Techo de una sola agua, como los del dibujo original: la parte baja mira al frente (hacia=0) o girada de a 90 grados."""
    M = m.M
    m.M = M @ Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(math.radians(90 * hacia), 4, 'Z')
    p = (z_alto - z_bajo) / d
    y0, y1 = -d / 2 - vuelo, d / 2 + vuelo * .6
    z0, z1 = z_bajo - p * vuelo, z_alto + p * vuelo * .6
    x = w / 2 + vuelo * .75
    sem = cx * 3 + cy * 5
    h = lambda q: -hund * math.sin(math.pi * min(1, max(0, (q.x + x) / (2 * x)))) + .010 * ruido(q, 3.5, sem) + .012 * ruido(q, 1.6, sem + 2)
    m.tejado((-x, y0, z0), (x, y0, z0), (-x, y1, z1), (x, y1, z1), tono, h, pinta, u=u, grueso=.016, faltan=faltan)
    for s in (-1, 1):            # tapas de los costados
        m.viga((s * (x - .004), y0 - .005, z0 - .006), (s * (x - .004), y1, z1 - .006), .020, .044, tono=m.r.uniform(.75, .95), bisel=.15)
    m.viga((-x - .01, y1, z1 + .004), (x + .01, y1, z1 + .010), .050, .030, tono=.8, bisel=.2, segs=2, combado=.004)
    m.viga((-x + .01, y0 + .02, z0 - .022), (x - .01, y0 + .02, z0 - .022), .024, .034, tono=.75, bisel=0, caps=False)
    m.M = M


@pieza
def techo_tablas(m, a0, a1, c0, c1, ancho=.09, pinta=None, tono=1.0, grueso=.022, desorden=1.0, vuelo=.03, hundir=None, listones=(.14, .86), palos=0, piedras=0, faltan=0.0):
    """La tapa de tablas largas de la lámina, de una sola caída y casi plana. a0-a1 = alero (izquierda y derecha mirándolo de frente), c0-c1 =
    arriba. pinta(i, n) = si la tabla i de n lleva el color del reino. listones = travesaños de abajo, que asoman por los costados; palos y
    piedras = lo que se le pone encima para que no se vuele. hundir(p) = cuánto baja el techo en cada punto."""
    a0, a1, c0, c1 = V(a0), V(a1), V(c0), V(c1)
    n = (a1 - a0).cross(c0 - a0)
    n = (-n if n.z < 0 else n).normalized()
    baja = hundir or (lambda p: 0.0)
    w = ((a1 - a0).length + (c1 - c0).length) / 2
    k = max(2, round(w / ancho))
    q = [a0, a1, c1, c0]
    for sg, e in ((1, -.004), (-1, -.022)):             # el piso oscuro: lo que se ve por las rendijas
        m.cara([p + n * (e - .012) + ARRIBA * baja(p) for p in q], [uvr("tabla", .1 + a, .01 + b) for a, b in ((0, .4), (min(w, 1.5), .4), (min(w, 1.5), 0), (0, 0))], n * sg, (.40, .38, .36))
    for i in range(k):
        rr = [m.r.random() for _ in range(6)]
        if rr[5] < faltan:
            continue
        pa, pb = a0.lerp(a1, (i + .5) / k), c0.lerp(c1, (i + .5) / k + (rr[0] - .5) * .25 / k * desorden)
        eje = (pb - pa).normalized()
        medio = pa.lerp(pb, .5)
        p0 = pa - eje * (rr[1] - .35) * vuelo * 2 * desorden + n * grueso * (.55 + rr[2] * .9 * desorden) + ARRIBA * baja(pa)
        p1 = pb + eje * (rr[3] - .5) * vuelo * 1.4 * desorden + n * grueso * (.5 + rr[4] * .5) + ARRIBA * baja(pb)
        m.tabla(p0, p1, w / k * (1.03 if i % 2 else .97) - .002, grueso, n, tono, segs=2, comba=.008 * desorden + abs(baja(medio)) * .3, rota=.035 * desorden, x=1.0 if pinta and pinta(i, k) else None)
    for t in listones:
        p, r_ = a0.lerp(c0, t), a1.lerp(c1, t)
        e = (r_ - p).normalized() * .035
        m.viga(p - e - n * .030 + ARRIBA * baja(p), r_ + e - n * .030 + ARRIBA * baja(r_), .038, .040, arriba=n, tono=.8)
    encima = lambda p, alto: p + n * alto + ARRIBA * baja(p)
    for j in range(palos):
        t = (j + .7) / (palos + .4)
        p, r_ = a0.lerp(c0, t), a1.lerp(c1, t + m.r.uniform(-.04, .04))
        e = (r_ - p).normalized() * .03
        m.tubo(encima(p - e, grueso * 2.2), encima(r_ + e, grueso * 2.2), .015, .012, 6, combado=.006, tono=m.r.uniform(.9, 1.2))
    for j in range(piedras):
        t, x = m.r.uniform(.2, .85), m.r.uniform(.08, .92)
        m.roca(encima(a0.lerp(a1, x).lerp(c0.lerp(c1, x), t), grueso * 1.6 + .012), m.r.uniform(.028, .045), .7, .85)


def cumbrera_tablas(m, a, b, r=.026, tono=.85, x=0.0, dz=0.0):
    """Dos tablas en ángulo sobre la cumbrera o la limatesa."""
    a, b = V(a), V(b)
    e = (b - a).normalized()
    lat = e.cross(ARRIBA).normalized()
    up = lat.cross(e)
    up = up if up.z > 0 else -up
    k = max(1, round((b - a).length / (.5 if malla.BAJO else .16)))
    for i in range(k):
        p, q = a.lerp(b, i / k), a.lerp(b, (i + 1.08) / k)
        t = tono * m.r.uniform(.85, 1.12)
        for s in (-1, 1):
            c = lat * s
            m.viga(p + c * r * .62 + up * (.010 + dz), q + c * r * .62 + up * (.016 + dz), r * 1.45, .010, arriba=up + c * .55, reg="tabla", bisel=0, tono=t, x=x, caps=not malla.BAJO)


def torre_tablas(m, cx, cy, w, h, giro=0.0, sem=1, galeria=.24, pend=.17, pinta=None, abre=(0, 1, 3), aspa=(1, 3), z0=0.0, tono=(1, 1, 1)):
    """Torre de vigilancia de tablones: base de piedra, cuatro postes, cajón de tablas, galería abierta y techo de una agua."""
    M = m.M
    m.M = M @ Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(math.radians(giro), 4, 'Z')
    m.sembrar(f"torre{sem}")
    zp = h - galeria                    # hasta acá llegan las tablas
    for k, (o, d, L) in enumerate(lados(w, w)):
        n = d.cross(ARRIBA)
        hue = [(L * .5 - .055, zp * .56, .11, .15)] if k in abre and zp > .8 else []
        m.sembrar(f"torre{sem}{k}")
        pared_tablas(m, o, d, L, z0, zp, hue, u=.15 + .7 * k + .1 * sem, fila=(sem * 3 + k * 2) % 10, tono=tono)
        travesano(m, o, d, -.012, L + .012, zp - .035, .046)
        travesano(m, o, d, -.012, L + .012, z0 + .16, .044)
        if hue:
            a, b, c, e = hue[0]
            travesano(m, o, d, a - .03, a + c + .03, b - .016, .030, .032)
            travesano(m, o, d, a - .03, a + c + .03, b + e + .016, .030, .030)
            if not malla.BAJO:
                for s in (a - .012, a + c + .012):
                    m.viga(o + d * s + n * .02 + ARRIBA * b, o + d * s + n * .02 + ARRIBA * (b + e), .022, .024, arriba=d, caps=False, tono=.85, bisel=0)
            m.mancha(o + d * (a + c / 2) + n * .02 + ARRIBA * (b - .02), "chorro", .06, .25, .7)
        if k in aspa:
            travesano(m, o, d, .02, L - .02, z0 + .20, .036, .020, zb=zp * .52)
        # el fondo oscuro de la galería y su baranda
        m.cara([o - n * .10 + ARRIBA * zp, o + d * L - n * .10 + ARRIBA * zp, o + d * L - n * .10 + ARRIBA * (h - .02), o - n * .10 + ARRIBA * (h - .02)], [uvr("hueco", .1, .05)] * 4, n)
        travesano(m, o, d, 0, L, zp + .085, .026, .018)
    for sx in (-1, 1):
        for sy in (-1, 1):
            q = V((sx * w / 2, sy * w / 2, 0))
            alto = h + (pend * .9 if sy > 0 else 0) + .02
            poste(m, q + ARRIBA * (z0 - .1), q + ARRIBA * alto, .030, n=6)
            if sy < 0:                  # tornapuntas del alero
                m.viga(q + V((0, -.01, h - .13)), q + V((0, -.085, h + .0)), .020, .024, tono=.8, caps=False, bisel=0)
    m.sembrar(f"torre{sem}t")
    techo_agua(m, 0, 0, w, w, h + .02, h + .02 + pend, .10, pinta, u=.9 * sem)
    m.M = M


def balcon(m, o, d, x, z, w, h, sale=.17, pend=.13, pinta=None, sem=1, tono=(1.1, 1.0, .9)):
    """Balcón techado de tablones, volado sobre ménsulas: el de los dibujos del fuerte. (x, z) = medio del piso; h = hasta el alero."""
    n = d.cross(ARRIBA)
    p = lambda a, b, c=0.0: o + d * (x + a) + ARRIBA * b + n * c
    m.sembrar(f"balcon{sem}")
    for s in (-1, 1):
        a = s * (w / 2 - .03)
        m.viga(p(a, z - .02, -.03), p(a, z - .02, sale + .02), .034, .040, tono=.8, bisel=.15)
        m.viga(p(a, z - .20, .005), p(a, z - .03, sale - .03), .028, .030, tono=.75, bisel=0, caps=False)
        m.mancha(p(a, z - .06, .01), "chorro", .05, .40, .9)
    m.cara([p(-w / 2, z, 0), p(w / 2, z, 0), p(w / 2, z, sale), p(-w / 2, z, sale)], [uvr("tabla", .1, .02), uvr("tabla", .1 + w, .02), uvr("tabla", .1 + w, .2), uvr("tabla", .1, .2)], -ARRIBA, (.45, .45, .45))
    bar = z + h * .52
    pared_tablas(m, p(-w / 2, 0, sale), d, w, z - .035, bar, (), .046, tono, desparejo=.004, fondo=False)
    for s in (-1, 1):
        q, dd = (p(-w / 2, 0, 0), n) if s < 0 else (p(w / 2, 0, sale), -n)
        nn = d * s
        pared_tablas(m, q, dd, sale, z - .035, bar, (), .046, tono, desparejo=.004, fondo=False)
        poste(m, p(s * w / 2, z - .05, sale), p(s * w / 2, z + h, sale), .019, n=6, segs=1)
        m.cara([p(s * w * .46, z, .004), p(s * w * .46, z + h, .004), p(s * w * .46, z + h, sale * .9), p(s * w * .46, z, sale * .9)], [uvr("hueco", .1, .05)] * 4, nn)
    m.cara([p(-w * .47, z, .02), p(w * .47, z, .02), p(w * .47, z + h + pend * .8, .02), p(-w * .47, z + h + pend * .8, .02)], [uvr("hueco", .1, .05)] * 4, n)
    travesano(m, p(-w / 2, 0, sale), d, -.02, w + .02, bar, .032, .026, tono=.95)
    travesano(m, p(-w / 2, 0, sale), d, -.02, w + .02, z + .01, .034, .024, tono=.85)
    v = .075
    a0, a1, c0, c1 = p(-w / 2 - v, z + h - .03, sale + v), p(w / 2 + v, z + h - .03, sale + v), p(-w / 2 - v, z + h + pend, .0), p(w / 2 + v, z + h + pend, .0)
    m.tejado(a0, a1, c0, c1, (1, 1, 1), None, pinta, u=1.3 * sem + .2, grueso=.015)
    for a, c in ((a0, c0), (a1, c1)):
        m.viga(a - ARRIBA * .008, c - ARRIBA * .008, .018, .032, tono=.85, bisel=0)
    m.viga(p(-w / 2 - .03, z + h - .02, sale + .012), p(w / 2 + .03, z + h - .02, sale + .012), .026, .032, tono=.8, bisel=0)
    m.viga(c0 + ARRIBA * .014, c1 + ARRIBA * .014, .030, .022, tono=.8, bisel=0)


# ---------- hierro, armas y telas ----------
HOJA = [(.0, .17), (.06, .22), (.13, .52), (.24, .93), (.34, 1.0), (.50, .82), (.72, .44), (.90, .15), (1.0, .0)]      # hoja de laurel


@pieza
def hoja_lanza(m, base, eje, ancho_dir, largo=.5, ancho=.13, tono=1.0):
    """Hoja de lanza de hierro claro, con nervio y filo: el hierro enorme de la lámina. ancho_dir = para dónde es ancha."""
    base, eje = V(base), V(eje).normalized()
    a = V(ancho_dir) - eje * eje.dot(V(ancho_dir))
    a.normalize()
    n = eje.cross(a)
    perf = [HOJA[i] for i in (0, 2, 4, 6, 8)] if malla.BAJO else HOJA
    lu, u0 = min(largo, 1.1), m.r.uniform(.0, .02)
    vm = REG["acero"][3] / PX / 2
    esp = ancho * .17
    t = terna(tono * m.r.uniform(.94, 1.1))
    for (f0, w0), (f1, w1) in zip(perf, perf[1:]):
        for sa in (-1, 1):
            for sn in (-1, 1):
                e0, e1 = esp * (w0 * .7 + .3) * (1 - f0 ** 6), esp * (w1 * .7 + .3) * (1 - f1 ** 6)
                q = [base + eje * largo * f0 + n * sn * e0, base + eje * largo * f0 + a * sa * w0 * ancho / 2, base + eje * largo * f1 + a * sa * w1 * ancho / 2, base + eje * largo * f1 + n * sn * e1]
                uv = [uvr("acero", u0 + lu * f0, vm), uvr("acero", u0 + lu * f0, vm + sa * vm * .95 * w0), uvr("acero", u0 + lu * f1, vm + sa * vm * .95 * w1), uvr("acero", u0 + lu * f1, vm)]
                if w1 == 0:
                    q, uv = q[:3], uv[:3]
                m.cara(q, uv, n * sn + a * sa * .5, t)


@pieza
def hoja_hacha(m, c, eje, ancho_dir, alto=.42, sale=.24, doble=True, tono=1.0):
    """Hacha de guerra de una o dos hojas, en media luna; c = el medio del ojo."""
    c, eje = V(c), V(eje).normalized()
    a = V(ancho_dir) - eje * eje.dot(V(ancho_dir))
    a.normalize()
    n = eje.cross(a)
    k = 3 if malla.BAJO else 6
    vm = REG["acero"][3] / PX
    t = terna(tono * m.r.uniform(.94, 1.1))
    for sg in ((-1, 1) if doble else (1,)):
        fil = []
        for i in range(k + 1):
            s = i / k * 2 - 1
            curva = sale * (1 - .16 * s * s)
            fil.append((c + a * sg * .02 + eje * (alto * .16 * s), c + a * sg * curva * .55 + eje * (alto * (.22 * s + .10 * s ** 3)), c + a * sg * curva + eje * (alto * .5 * s), s))
        for (c0, m0, f0, s0), (c1, m1, f1, s1) in zip(fil, fil[1:]):
            for sn in (-1, 1):
                e = n * sn
                u0, u1 = .55 + .22 * s0, .55 + .22 * s1
                m.cara([c0 + e * .020, m0 + e * .014, m1 + e * .014, c1 + e * .020], [uvr("acero", u0, vm * .5), uvr("acero", u0, vm * .72), uvr("acero", u1, vm * .72), uvr("acero", u1, vm * .5)], e, por(t, .82))
                m.cara([m0 + e * .014, f0, f1, m1 + e * .014], [uvr("acero", u0, vm * .72), uvr("acero", u0, vm * .98), uvr("acero", u1, vm * .98), uvr("acero", u1, vm * .72)], e + a * sg * .3, por(t, 1.06))
        for q, s in ((fil[0], -1), (fil[-1], 1)):        # los cantos de arriba y de abajo: si no, de perfil se ve hueca
            m.cara([q[0] + n * .020, q[0] - n * .020, q[1] - n * .014, q[1] + n * .014], [uvr("acero", .5, .10), uvr("acero", .5, .13), uvr("acero", .6, .13), uvr("acero", .6, .10)], eje * s, por(t, .9))
            m.cara([q[1] + n * .014, q[1] - n * .014, q[2]], [uvr("acero", .5, .10), uvr("acero", .5, .13), uvr("acero", .6, .12)], eje * s, por(t, .95))


@pieza
def lanza(m, p, alto=1.7, hoja=.5, ancho=.13, r=.034, inclina=(0, 0), frente=(1, 0, 0), arma="lanza", envuelto=(), vaina=None):
    """Un arma gigante parada: asta de tronco y hierro en la punta. arma = "lanza", "hacha" (doble) o "media" (una hoja).
    frente = para dónde es ancho el hierro; envuelto = [(z0, z1)] vendas del color del reino; vaina = alto de un cubo cuadrado de chapa herrumbrada
    en la unión, como en los postes del portón. Devuelve la punta del asta."""
    p = V(p)
    top = p + V((inclina[0], inclina[1], 1)) * alto
    eje = (top - p).normalized()
    m.tubo(p - eje * .03, top, r * 1.12, r * .86, 8, segs=3, combado=.014, tono=m.r.uniform(.85, 1.2), reg="viga", caps=(False, arma != "lanza"))
    vendas(m, p, top, r, envuelto)
    if vaina:
        a = m.r.uniform(.2, .4)
        m.bloque(top - eje * vaina * .5, (r * 2.25, r * 2.25, vaina), "chapa", .012, a, jit=.004, tono=1.2, sin=("z-",))
        m.torno(top - eje * vaina, [(r, 0), (r * 1.24, .01), (r * 1.24, .035), (r, .045)], 8, "hierro", 1.1)
    else:
        m.torno(top - eje * .09, [(r * .95, 0), (r * 1.35, .012), (r * 1.35, .05), (r * 1.0, .065)], 8, "hierro", 1.1)
    if arma == "lanza":
        m.torno(top - eje * .02, [(r * .98, 0), (r * 1.05, .02), (r * .62, hoja * .16)], 8, "acero", .8)
        hoja_lanza(m, top + eje * hoja * .02, eje, frente, hoja, ancho)
    else:
        hoja_hacha(m, top - eje * hoja * .42, eje, frente, hoja, ancho * 1.6, doble=arma == "hacha")
        hoja_lanza(m, top - eje * .02, eje, frente, hoja * .42, ancho * .5)
    return top


def atadura(m, p, r, vueltas=3):
    """Vueltas de soga clara alrededor de un palo parado, desde p para arriba."""
    n = 1 if malla.BAJO else vueltas
    al = .016 * vueltas / n
    for k in range(n):
        m.torno(V(p) + ARRIBA * al * k, [(r, 0), (r + .009, al * .25), (r + .009, al * .75), (r, al)], 9, "cuerda", m.r.uniform(.85, 1.1))


@pieza
def chapa(m, c, a, b, n, w, h, grueso=.012, tono=1.0):
    """Chapa de hierro herrumbrada y clavada: c = el medio, a y b sus lados, n = para dónde mira."""
    c, a, b, n = V(c), V(a).normalized(), V(b).normalized(), V(n).normalized()
    lw, lh = REG["chapa"][2] / PX, REG["chapa"][3] / PX
    q = [c + a * sa * w / 2 + b * sb * h / 2 for sa, sb in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    m.cara([p + n * grueso for p in q], [uvr("chapa", .01 + (lw - .02) * x, .01 + (lh - .02) * y) for x, y in ((0, 1), (1, 1), (1, 0), (0, 0))], n, terna(tono))
    if not malla.BAJO:
        for i, d in enumerate((-b, a, b, -a)):
            j = (i + 1) % 4
            m.cara([q[i], q[j], q[j] + n * grueso, q[i] + n * grueso], [uvr("hierro", .02, .05), uvr("hierro", .2, .05), uvr("hierro", .2, .07), uvr("hierro", .02, .07)], d, terna(tono * .9))


@pieza
def hojas_porton(m, a, b, n, hombro, H, fondo=0.0, abierta=.10, tono=1.0, banda=(.24, .46), chapas=(.60, .30)):
    """Las dos hojas del portón de la lámina: tablas anchas de roble gris cortadas en arco, travesaños, chapas herrumbradas y la banda del color
    del reino. a y b = las dos jambas en el piso; hombro = dónde arranca el arco; H = su punto más alto; fondo = cuánto va metido.
    banda = (de, a) o None; chapas = (altura del medio, alto) o None."""
    a, b, n = V(a), V(b), V(n).normalized()
    d = (b - a).normalized()
    w = (b - a).length
    p = lambda x, z, e=0.0: a + d * x + ARRIBA * z + n * (e - fondo)
    arco = lambda x: hombro + (H - hombro) * math.sqrt(max(0.0, 1 - ((x - w / 2) / (w / 2)) ** 2))
    m.cara([p(0, 0, -.05), p(w, 0, -.05), p(w, hombro + (H - hombro) * .55, -.05), p(0, hombro + (H - hombro) * .55, -.05)], [uvr("hueco", .1, .05)] * 4, n)
    for lado, ang in ((0, .0), (1, abierta)):
        ww = w / 2 - .005
        o = p(.003, 0) if lado == 0 else p(w - .003, 0)
        dd = d if lado == 0 else (-d * math.cos(ang) - n * math.sin(ang))
        nn = n if lado == 0 else (n * math.cos(ang) - d * math.sin(ang))
        nt = max(3, round(ww / .072))
        for i in range(nt):
            xa = ww * (i + .5) / nt
            x = xa if lado == 0 else w - xa
            m.tabla(o + dd * xa + ARRIBA * .015, o + dd * xa + ARRIBA * (arco(x) - .012) + nn * m.r.uniform(-.004, .004), ww / nt - .004, .03, nn, tono, segs=2, comba=.004)
        for z, al in ((.13, .075), (hombro - .02, .070)):
            m.tabla(o + dd * .015 + nn * .025 + ARRIBA * z, o + dd * ww * .97 + nn * .025 + ARRIBA * z, al, .02, nn, por(tono, (.80, .74, .68)))
        if chapas:
            chapa(m, o + dd * ww * .5 + nn * .016 + ARRIBA * chapas[0], dd if lado == 0 else -dd, ARRIBA, nn, ww * .92, chapas[1])
            m.mancha(o + dd * (ww * .5) + nn * .02 + ARRIBA * (chapas[0] - chapas[1] / 2), "oxido", .3, .22, .7)
            m.torno(o + dd * ww * .84 + nn * .030 + ARRIBA * chapas[0], [(.034, 0), (.041, .008), (.034, .017), (.026, .010)], 10, "hierro", 1.3, giro=Matrix((dd, nn.cross(dd), nn)).transposed())
        if banda:
            k = max(2, round((banda[1] - banda[0]) / .075))
            al = (banda[1] - banda[0]) / k
            for i in range(k):
                m.viga(o + dd * .012 + nn * .024 + ARRIBA * (banda[0] + al * (i + .5)), o + dd * ww * .975 + nn * .024 + ARRIBA * (banda[0] + al * (i + .5)), .014, al - .003, reg="tabla", bisel=.1, tono=m.r.uniform(.9, 1.15), x=1.0, oculta=-nn)


def vendas(m, a, b, r, envuelto):
    """Vendas de tela del color del reino en un asta: [(z0, z1)] medidos desde el pie."""
    e = (b - a).normalized()
    L = (b - a).length
    for z0, z1 in envuelto:
        k = 1 if malla.BAJO else 4
        for i in range(k):
            p, q = a + e * (z0 + (z1 - z0) * i / k), a + e * (z0 + (z1 - z0) * (i + .96) / k)
            f = 1.10 - .14 * (z0 + (z1 - z0) * i / k) / L
            m.tubo(p, q, r * f + .005, r * f + .002, 6 if malla.BAJO else 8, reg="lienzo", tono=m.r.uniform(.30, .46), x=1.0, caps=(False, False))


def pano_en_muro(m, a, dentro, w, cresta, baja, grueso=.012, tono=1.0, dibujo=True):
    """Paño del reino echado sobre un muro: arranca del lado de adentro, cruza la cresta y cuelga por afuera. a = medio del muro abajo,
    dentro = (hacia afuera, semiespesor, talud). Se apoya en el muro y termina en punta de golondrina."""
    n, e, talud, alto = dentro
    d = ARRIBA.cross(n).normalized()
    lw, lh = REG["pano"][2] / PX, REG["pano"][3] / PX
    nu = 2 if malla.BAJO else 6
    fase = m.r.uniform(0, 6)
    camino = [a - n * (e + .015) + ARRIBA * (alto + cresta - .030), a - n * e * .8 + ARRIBA * (alto + cresta), a + n * e * .9 + ARRIBA * (alto + cresta), a + n * (e + .035) + ARRIBA * (alto - .03)]
    largos = [0]
    for p, q in zip(camino, camino[1:]):
        largos.append(largos[-1] + (q - p).length)
    total = largos[-1] + baja

    def tramo(s0, s1, u0, nv, cola):
        def f(i, j):
            a_, q = i / nu, j / nv
            s = s0 + (s1 - s0) * q * (1 - (cola * (1 - abs(2 * a_ - 1)) if j == nv else 0))
            ond = math.sin(fase + a_ * 7 + s * 6)
            k_ = tono * (1 + .12 * ond)
            if s <= largos[-1]:
                k = next(k for k in range(3) if s <= largos[k + 1] + 1e-6)
                p = camino[k].lerp(camino[k + 1], (s - largos[k]) / max(1e-6, largos[k + 1] - largos[k]))
                p = p + n * 0 + ARRIBA * .005 * (1 + ond)
            else:
                z = alto - .03 - (s - largos[-1])
                p = a + n * (e + .035 + talud * max(0.0, 1 - z / alto) ** 1.6 + grueso * (1.2 + ond) * (s - largos[-1]) / baja) + ARRIBA * z
            return p + d * w * (a_ - .5), uvr("pano", u0 + (s - s0) * (.5 if u0 > .3 else 1.0) * (.98 if baja < .5 else .49 / baja), .006 + a_ * (lh - .012)), (k_, k_, k_)
        m.grilla(f, nu, nv, hacia=lambda p: n + ARRIBA * .6)
    tramo(0, largos[-1], .64, 3 if malla.BAJO else 5, 0)
    tramo(largos[-1], total, .012 if dibujo else .64, 2 if malla.BAJO else 8, .20 if dibujo else .34)


def estandarte(m, o, d, w, h, x=None, ondas=.012, tono=1.0, vara=True):
    """Paño largo colgado de una vara, con su cruz, ribete y punta en cola de golondrina."""
    n = d.cross(ARRIBA)
    lw, lh = REG["pano"][2] / PX, REG["pano"][3] / PX
    nu, nv = (2, 4) if malla.BAJO else (6, 12)
    fase = m.r.uniform(0, 6)

    def f(i, j):
        s, t = i / nu, j / nv
        baja = h * (1 - (.12 * (1 - abs(2 * s - 1)) if j == nv else 0))
        fuera = .012 + ondas * (.3 + t) * math.sin(fase + s * 6 + t * 3) + .010 * t
        k = tono * (1 + .10 * math.sin(fase + s * 6 + t * 3))
        return o + d * (w * (s - .5) * (1 - .04 * math.sin(math.pi * t))) - ARRIBA * (t * baja) + n * fuera, uvr("pano", .006 + t * (lw - .012), .006 + s * (lh - .012)), (k, k, k)
    m.grilla(f, nu, nv, hacia=n, x=x)
    if vara:
        m.tubo(o - d * (w / 2 + .025) + ARRIBA * .006 + n * .014, o + d * (w / 2 + .025) + ARRIBA * .006 + n * .014, .010, n=6, tono=.95)


@pieza
def colgadura(m, o, d, w, h, n=None, reg="manto", sale=.012, onda=.016, rota=.10, tono=1.0, vara=True, dorso=True):
    """Tela lisa colgada, con pliegues y el borde de abajo deshecho. o = el medio de arriba; d = a lo ancho. reg = "manto" o "lona"."""
    o, d = V(o), V(d).normalized()
    n = V(n).normalized() if n is not None else d.cross(ARRIBA)
    lw, lh = REG[reg][2] / PX, REG[reg][3] / PX
    nu, nv = (4, 3) if malla.BAJO else (8, 7)
    f1, f2, u0, v0 = m.r.uniform(0, 6), m.r.uniform(0, 6), m.r.uniform(.01, max(.011, lw - h - .02)), m.r.uniform(.01, max(.011, lh - w - .02))
    dien = [m.r.uniform(0, 1) for _ in range(9)]
    t = terna(tono)

    def f(i, j):
        s, q = i / nu, j / nv
        falta = rota * dien[round(s * 8)] if j == nv else 0
        plie = onda * (.35 + q) * (math.sin(f1 + s * w * 34) * .7 + math.sin(f2 + s * 5 + q * 2.5) * .6)
        return o + d * (w * (s - .5)) - ARRIBA * (h * q * (1 - falta)) + n * (sale + onda + plie), uvr(reg, u0 + h * q * (1 - falta), v0 + min(w, lh - .02) * s), por(t, 1 + 6.0 * plie * (.6 if malla.BAJO else 1))
    m.grilla(f, nu, nv, hacia=n)
    if dorso:
        m.grilla(lambda i, j: (f(i, j)[0] - n * .004, f(i, j)[1], por(t, .7)), nu, nv, hacia=-n)
    if vara:
        m.tubo(o - d * (w / 2 + .03) + n * (sale + .008), o + d * (w / 2 + .03) + n * (sale + .008), .011, n=6, tono=1.0)


def toldo(m, arriba, abajo, u=0.0, comba=.035, nu=6, nv=5, cola=.035, postes=True):
    """Lona del color del reino, a franjas, entre una línea de arriba y otra de abajo (dos puntos cada una). Hundida y con flecos."""
    a0, a1, b0, b1 = (V(p) for p in (*arriba, *abajo))
    caida = ((b0 + b1) - (a0 + a1)) / 2
    n = (a1 - a0).cross(caida)
    n = (n if n.z > 0 else -n).normalized()
    ls = min(.49, (a1 - a0).length)
    lt = min(.80, caida.length)
    if malla.BAJO:
        nu, nv = 3, 2
    fase = m.r.uniform(0, 6)

    def f(i, j):
        s, t = i / nu, j / nv
        p = a0.lerp(a1, s).lerp(b0.lerp(b1, s), t)
        h = -comba * math.sin(math.pi * s) * (.35 + .65 * t) - comba * .7 * math.sin(math.pi * t) + .006 * math.sin(fase + s * 17 + t * 4)
        return p + ARRIBA * h, uvr("toldo", .01 + (u % .02) + lt * t, .003 + ls * s), (1, 1, 1)
    m.grilla(f, nu, nv, hacia=n)
    m.grilla(lambda i, j: (f(i, j)[0] - n * .003, f(i, j)[1], (.5, .5, .5)), nu, nv, hacia=-n)
    k = 3 if malla.BAJO else 8       # faldón cortado en ondas
    for i in range(k):
        s0, s1 = i / k, (i + 1) / k
        p, q = (a0.lerp(a1, s).lerp(b0.lerp(b1, s), 1) + ARRIBA * (-comba * math.sin(math.pi * s) + .006 * math.sin(fase + s * 17 + 4)) for s in (s0, s1))
        r_ = (p + q) / 2 - ARRIBA * cola * 1.35
        for sg in (1, -1):
            m.cara([p, q, q - ARRIBA * cola, r_, p - ARRIBA * cola], [uvr("toldo", .80, .003 + ls * s0), uvr("toldo", .80, .003 + ls * s1), uvr("toldo", .84, .003 + ls * s1), uvr("toldo", .85, .003 + ls * (s0 + s1) / 2), uvr("toldo", .84, .003 + ls * s0)],
                   caida * sg, (.9, .9, .9))


def escalera_mano(m, a, b, ancho=.09, peldanos=8, lado=None):
    a, b = V(a), V(b)
    e = (b - a).normalized()
    lat = V(lado).normalized() if lado else e.cross(ARRIBA).normalized()
    for s in (-1, 1):
        poste(m, a + lat * s * ancho / 2, b + lat * s * ancho / 2 * .85, .009, tono=1.05, n=5, segs=1)
    if not malla.BAJO:
        for i in range(peldanos):
            t = (i + .7) / (peldanos + .4)
            p = a.lerp(b, t)
            m.tubo(p - lat * ancho * .55, p + lat * ancho * .55, .006, n=4, tono=1.1)


def andamio(m, o, d, L, sale, alturas, r=.012):
    """Andamio de palos atados contra una pared: siempre hay algo que arreglar."""
    n = d.cross(ARRIBA)
    p = lambda x, c, z: o + d * x + n * c + ARRIBA * z
    tope = alturas[-1] + .22
    xs = (0, L) if L < .5 else (0, L / 2, L)
    for x in xs:
        poste(m, p(x, sale, 0), p(x + m.r.uniform(-.02, .02), sale * .94, tope * m.r.uniform(.92, 1.05)), r, n=5, segs=2, tono=m.r.uniform(1.0, 1.25))
        poste(m, p(x, .03, 0), p(x, .03, tope * .9), r, n=5, segs=1, tono=1.05)
        for z in alturas:
            m.tubo(p(x, -.02, z - .012), p(x, sale + .05, z - .012), r * .8, n=4, tono=1.0)
    for z in alturas:
        m.tubo(p(-.06, sale + r, z - .028), p(L + .06, sale + r, z - .02), r * .8, n=4, tono=1.05)
        m.tubo(p(-.05, sale + r, z + .10), p(L + .04, sale + r, z + .115), r * .7, n=4, tono=1.1)
        for k in range(3):
            c = .04 + (sale - .05) * (k + .5) / 3
            m.viga(p(-.05 + m.r.uniform(-.03, .02), c, z), p(L + .04 + m.r.uniform(-.02, .03), c, z + .003), (sale - .05) / 3 - .004, .010, reg="tabla", bisel=0, tono=m.r.uniform(1.0, 1.3))
    if len(xs) > 1:
        m.tubo(p(0, sale + r, .05), p(L, sale + r, alturas[0]), r * .7, n=4, tono=1.1)


# ---------- escudos ----------
@pieza
def escudo_cometa(m, c, n, alto=.46, reg="cometa", ladea=0.0, borde="hierro", umbo=True, tono=1.0, clavos=0, ancho=.60, comba=.07):
    """Escudo normando, combado, con el lado redondo arriba. c = el medio; n = para dónde mira. reg = "cometa" (partido por una onda),
    "cometa2" (ondas y puntos) o "escudon" (el gigante: cruz ondeada y cuatro puntos)."""
    c, n = V(c), V(n).normalized()
    a = ARRIBA.cross(n).normalized()
    b = n.cross(a)
    a, b = a * math.cos(ladea) + b * math.sin(ladea), b * math.cos(ladea) - a * math.sin(ladea)
    perf = [COMETA[i] for i in (0, 2, 4, 6, 8, 9)] if malla.BAJO else COMETA
    lw, lh = REG[reg][2] / PX, REG[reg][3] / PX
    w, k, t = alto * ancho, 3 if malla.BAJO else 6, terna(tono)
    grueso = .010 + alto * .022

    def f(i, j):
        s = i / k * 2 - 1
        f_, an = perf[j]
        z = comba * alto * 2 * (1 - (s * an) ** 2) + comba * alto * .7 * math.sin(math.pi * f_)
        return c + b * (alto * (.5 - f_)) + a * (w / 2 * an * s) + n * z, uvr(reg, .004 + f_ * (lw - .008), lh * (.5 + .47 * s * an)), t
    m.grilla(f, k, len(perf) - 1, hacia=n)
    pts = [f(k, j)[0] for j in range(len(perf))] + [f(0, j)[0] for j in range(len(perf) - 1, -1, -1)]
    for p, q in zip(pts, pts[1:] + pts[:1]):
        m.viga(p + n * .002, q + n * .002, grueso, grueso * 1.3, arriba=n, bisel=.25 if alto > .6 else 0, reg=borde, caps=False, tono=1.05)
    for i in range(0 if malla.BAJO else clavos):
        g = i / clavos * len(pts)
        q = pts[int(g)].lerp(pts[(int(g) + 1) % len(pts)], g % 1)
        m.torno(q + n * grueso * .6, [(grueso * .42, 0), (grueso * .3, grueso * .25), (.0005, grueso * .36)], 6, borde, 1.25, giro=Matrix((a, b, n)).transposed())
    if umbo:
        r = alto * (.085 if alto < .8 else .062)
        m.torno(c + b * alto * .14 + n * (comba * alto * 2.4), [(r * 1.35, -.004), (r * 1.3, r * .12), (r * .9, r * .22), (r * .62, r * .62), (r * .3, r * .84), (.0006, r * .9)], 14, borde, 1.15, giro=Matrix((a, b, n)).transposed())


def escudo(m, c, n, r=.09, giro=0.0, tono=1.0):
    """Escudo redondo abombado, con borde de hierro y umbo."""
    n = V(n).normalized()
    a = ARRIBA.cross(n).normalized()
    b = n.cross(a)
    R = Matrix((a, b, n)).transposed()
    k = 14
    rt = REG["escudo"][2] / PX / 2
    an = [2 * math.pi * i / k + giro for i in range(k)]
    cen = m.vert(c + n * r * .32, n, uvr("escudo", rt, rt), (tono,) * 3)
    for (q0, z0), (q1, z1) in (((0, .32), (.55, .24)), ((.55, .24), (1, .06))):
        ids = []
        for i in range(k):
            f = []
            for q, z in ((q0, z0), (q1, z1)):
                p = c + R @ V((r * q * math.cos(an[i]), r * q * math.sin(an[i]), r * z))
                nn = R @ V((.55 * q * math.cos(an[i]), .55 * q * math.sin(an[i]), 1))
                f.append(m.vert(p, nn, uvr("escudo", rt + .96 * rt * q * math.cos(an[i] - giro), rt - .96 * rt * q * math.sin(an[i] - giro)), (tono,) * 3))
            ids.append(f)
        for i in range(k):
            j = (i + 1) % k
            if q0 == 0:
                m.tri(cen, ids[i][1], ids[j][1])
            else:
                m.tri(ids[i][0], ids[j][0], ids[j][1])
                m.tri(ids[i][0], ids[j][1], ids[i][1])
    m.torno(c, [(r * 1.04, -.01), (r * 1.05, r * .05), (r * .97, r * .1)], k, "hierro", 1.1, giro=R)
    m.torno(c + n * r * .27, [(r * .24, 0), (r * .2, r * .13), (r * .02, r * .2)], 8, "hierro", 1.3, giro=R)


@pieza
def lona_ancha(m, a0, a1, c0, c1, reg="manto", flecha=.05, fleco=.05, u=.0, v=.0, tono=1.0, onda=0.0):
    """Tela lisa y ancha tendida entre cuatro puntos (a = adelante y abajo, de izquierda a derecha; c = atrás y arriba): se comba y le cuelga un
    volado. reg = "manto" (color del reino) o "lona" (cruda). Entra de una pieza hasta 2,8 de caída por 0,7 de ancho; más ancha, se
    arma de a paños cosidos, como las de verdad."""
    a0, a1, c0, c1 = map(V, (a0, a1, c0, c1))
    lw, lh = REG[reg][2] / PX - .02, REG[reg][3] / PX - .02
    W, H = ((a1 - a0).length + (c1 - c0).length) / 2, ((c0 - a0).length + (c1 - a1).length) / 2
    panos = max(1, math.ceil(W / lh - 1e-3))
    nu, nv = (3, 3) if malla.BAJO else (6, 6)
    n = (a1 - a0).cross(c0 - a0)
    n = (-n if n.z < 0 else n).normalized()
    t, sem = terna(tono), m.r.uniform(0, 50)
    vmax = min(H, lw)

    def punto(s, q, e=0.0):
        c = flecha * math.sin(math.pi * s) * (1 - .3 * q) + flecha * .7 * math.sin(math.pi * q)
        return a0.lerp(a1, s).lerp(c0.lerp(c1, s), q) - ARRIBA * (c * .8 - .012 * ruido((s * 4, q * 4, 0), 1, sem) - onda * math.sin(s * W * 22 + sem)) + n * e
    for k in range(panos):
        s0, s1 = k / panos, (k + 1) / panos
        u0 = .01 + m.r.uniform(0, max(0, lw - vmax))
        for sg, e, som in ((1, 0, 1.0), (-1, -.006, .55)):
            m.grilla(lambda i, j: (punto(s0 + (s1 - s0) * i / nu, j / nv, e), uvr(reg, u0 + vmax * (1 - j / nv), .01 + min(lh, W / panos) * i / nu), por(t, som * (1 + .10 * ruido((i + k * 7, j, 1), .5, sem)))), nu, nv, hacia=n * sg)
        for i in range(nu if fleco else 0):
            p, q = punto(s0 + (s1 - s0) * i / nu, 0), punto(s0 + (s1 - s0) * (i + 1) / nu, 0)
            la, v0 = fleco * m.r.uniform(.8, 1.2), .01 + min(lh, W / panos) * i / nu
            for sg in (1, -1):
                m.cara([p, q, q - ARRIBA * la * .8, p.lerp(q, .5) - ARRIBA * la * 1.25, p - ARRIBA * la * .8], [uvr(reg, u0 + e, v0 + f * .03) for e, f in ((0, 0), (0, 1), (.04, 1), (.05, .5), (.04, 0))],
                       ((a0 + a1) - (c0 + c1)) * sg, por(t, .9))
