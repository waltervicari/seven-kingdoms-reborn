"""Lo que comparten los edificios comunes zulúes: abrir el neutro de arte/edificios y cambiarle las partes, y las piezas de su arquitectura (muros de barro con
lomo de paja, cúpulas y conos con la faja del reino, torres y chimeneas de barro, empalizadas, cueros tendidos). No es un edificio: por eso está en
modulos/, donde construir.sh no lo busca. Importar después de etnia.abrir(). GPL-3.0-or-later. Parte de 7k-moderno.
"""
import contextlib
import functools
import importlib.util
import math
import sys

import fuerte as F  # antes que cualquier neutro, que pone adelante la carpeta normanda, con otro fuerte.py
import malla
import obra as O
import partes as Z
import taller
from malla import ARRIBA, V, alto_reg, ancho_reg, pieza, por, ruido, uvr

PALO = F.PALO
BARRO = (1.06, .94, .80)
PAJA = Z.MIEL


def neutro(nombre):
    """El módulo del edificio de todos, con otro nombre: no pisa al de la etnia."""
    e = importlib.util.spec_from_file_location(f"{nombre}_neutro", taller.RAIZ / f"arte/edificios/{nombre}.py")
    N = importlib.util.module_from_spec(e)
    sys.modules[e.name] = N
    e.loader.exec_module(N)
    return N


def cambiar(N, *partes, **otras):
    """Pone las partes de la etnia en lugar de las del neutro, por su nombre: su armar() ya usa éstas."""
    for f in partes:
        assert hasattr(N, f.__name__), f"el neutro no tiene {f.__name__}"
        setattr(N, f.__name__, f)
    for n, f in otras.items():
        assert hasattr(N, n), f"el neutro no tiene {n}"
        setattr(N, n, f)


@contextlib.contextmanager
def otras_franjas(N, cuales):
    """Mientras dura, lo que N pinta con una franja va con otra: {"ladrillo": "barro"}."""
    antes = N.uvr
    N.uvr = lambda reg, u, v: antes(cuales.get(reg, reg), u, v)
    try:
        yield
    finally:
        N.uvr = antes


def pared_barro(m, o, d, L, z0, z1, tono=BARRO, huecos=(), corte=None, talud=.035, fondo=.09, reg="barro"):
    """Pared de barro alisado a mano: más gorda abajo y con la cara despareja. huecos y corte, en z absoluta."""
    o, d = V(o), V(d).normalized()
    n, desde = d.cross(ARRIBA), len(m.P)
    k = max(1, round((z1 - z0) / (alto_reg(reg) * 1.4)))
    for i in range(k):
        a, b = z0 + (z1 - z0) * i / k, z0 + (z1 - z0) * (i + 1) / k
        if corte and max(corte(0), corte(L / 2), corte(L)) <= a:
            continue
        hue = [(x, max(z, a) - a, w, min(z + h, b) - max(z, a)) for x, z, w, h in huecos if z < b - .005 and z + h > a + .005]
        m.muro(o + ARRIBA * a, d, L, b - a, reg, hue, paso=.17, fondo=fondo, tono=tono, corte=(lambda x, a=a: max(0, corte(x) - a)) if corte else None)
    n = m.M.to_3x3() @ n
    for i in range(desde, len(m.P)):
        p = m.P[i]
        m.P[i] = p + n * (talud * (1 - min(1, max(0, p.z / z1))) + .012 * ruido(p, 3.2, 4))
        m.C[i] = por(m.C[i], (.80 + .22 * min(1, max(0, p.z / .35))) * (1 + .12 * ruido(p, 2.6, 7)))


def muralla(tono_de_base):
    """La mamposteria() del neutro, con la misma firma, de barro. tono_de_base = el del neutro: queda lo más claro o más oscuro de cada muro."""
    @pieza
    def mamposteria(m, o, d, L, hiladas, tono, huecos=(), tapado=(), ancho=None, prof=.036, corte=None, fondo=.08, puntas=(0, 0)):
        o, d = V(o), V(d).normalized()
        k = (sum(tono) / sum(tono_de_base)) ** .5
        pared_barro(m, o - d * puntas[0] + d.cross(ARRIBA) * .012, d, L + sum(puntas), hiladas[0], hiladas[-1], por(BARRO, k), [(x + puntas[0], *q) for x, *q in huecos], corte and (lambda x: corte(min(L, max(0, x - puntas[0])))), talud=.035 * min(1, max(0, hiladas[-1] - .3) / .5), fondo=fondo + .012)
    return mamposteria


@pieza
def lomo(m, a, b, r=.085, ataduras=4):
    """El lomo de paja que cuida un muro de barro de la lluvia, atado con sogas."""
    a, b = V(a), V(b)
    L, d = (b - a).length, (b - a).normalized()
    n, nu, nv, u0 = d.cross(ARRIBA), max(1, round((b - a).length / (.30 if malla.BAJO else .11))), 4 if malla.BAJO else 7, m.r.uniform(0, 3)

    def f(i, j):
        t, q = i / nu, math.pi * (1.36 * j / nv - .18)
        g = r * (1 + .16 * ruido((t * L * 5, q, u0), 1.0) + .05 * (i % 2))
        return a.lerp(b, t) + n * (math.cos(q) * g * 1.15) + ARRIBA * (math.sin(q) * g * .85), uvr("hierba", u0 + j * .05, .02 + (.62 * t * L) % .7), por(por(PAJA, .94), (.55 + .50 * max(0, math.sin(q))) * (1 + .10 * math.sin(i * 2.3)))
    m.grilla(f, nu, nv, hacia=lambda p: (V(p) - a) - d * (V(p) - a).dot(d) + ARRIBA * .02)
    for s, p in ((-1, a), (1, b)):
        m.cara([f(0 if s < 0 else nu, j)[0] for j in range(nv + 1)], [uvr("corte", .1 + .01 * j, .02 + .03 * (j % 2)) for j in range(nv + 1)], d * s, por(PAJA, .8))
    for i in range(0 if malla.BAJO else ataduras):
        F.vueltas(m, a.lerp(b, (i + .5) / ataduras), d, r * 1.02, 2)


class Cono(Z.Forma):
    """Un techo en punta: casi derecho, con el alero apenas levantado. Se usa igual que la cúpula."""

    def __init__(f, R, H, c=(0, 0, 0), costillas=10, sem=1.0, panza=.12, acolchado=.010):
        super().__init__(R, H, 2.0, 0, c, costillas, acolchado, sem)
        f.q = [(R * t, H * (1 - t - panza * math.sin(math.pi * t) * .5 * (1 - 2 * t) + panza * .35 * math.sin(math.pi * t))) for t in (i / 400 for i in range(401))]
        f.L = [0.0]
        for a, b in zip(f.q, f.q[1:]):
            f.L.append(f.L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
        f.largo = f.L[-1]


def techo_paja(m, Fo, cursos=6, reino=None, punta="nudo", tono=PAJA, varas=.013, tapa=True, mechas=.35, hollin=(.0, .22), n=26, desde=0.0):
    """La paja con sus costillas y su punta. reino = (s0, s1): la pollera de hierba teñida, con un aro de caña blanca arriba y otro abajo, así se despega de la paja
    también cuando el reino es amarillo. desde > 0: se corta ahí arriba, y queda la falda de un piso."""
    Z.paja(m, Fo, min(cursos, max(3, cursos - 2)) if malla.BAJO else cursos, tono, hollin, partes=3, mechas=mechas, desde=desde)
    Z.varas(m, Fo, varas, Z.PALO_OSCURO, sale=.028, desde=max(.05, desde))
    if reino:
        a, b = reino
        Z.faja(m, Fo, a, b, F.REINO(), n, .018, .046, F.CORDONES(), 0, sogas=0, vuelo=.014)
        e = .038 / Fo.largo
        for s in (a - e * .4, b + e * .2):
            aro_blanco(m, Fo, s, s + e)
    if not desde:
        Z.nudo(m, Fo, *(("espiga", (1.1, 1.1, 1.1), "cordones") if punta == "reino" else (punta,)))
    if tapa:
        k = 12
        q = [Fo.sobre(2 * math.pi * i / k, .995, -.012, True) + ARRIBA * .012 for i in range(k)]
        m.cara(q, [uvr("hueco", .4, .05)] * k, -ARRIBA, (.9, .8, .7))


@pieza
def aro_blanco(m, Fo, s0, s1, tono=(1.45, 1.38, 1.24), sale=.080):
    """Un aro angosto y liso de cuero blanco alrededor de una cúpula, con su filo oscuro. Se llama así porque «aro», en la torre, es otra cosa y cae entera."""
    n = Fo.costillas * (1 if malla.BAJO else 3)

    def f(i, j):
        a = 2 * math.pi * i / n
        s, e = ((s0, .015), (s0, sale), (s1, sale), (s1, .015))[j]
        return Fo.sobre(a, s, e, True), uvr("lienzo", .1 + .02 * (i % 8), .05 + .03 * j), por(tono, 1.0 if j in (1, 2) else .30)
    m.grilla(f, n, 3, hacia=Fo.hacia)


@pieza
def faja_reino(m, c, r, z0, z1, r1=None, bordes=True):
    """La faja de cordones del color del reino alrededor de algo redondo, entre dos aros claros."""
    c, r1 = V(c), r1 or r
    n, col = (10, 2) if malla.BAJO else (max(14, round(r * 95)), 2)
    u0 = m.r.uniform(.02, 1.2)
    al = min(z1 - z0, alto_reg("cordones") - .02)

    def f(i, j):
        a, q = 2 * math.pi * i / (n * col), 1.0 if i % col else 0.0
        z, rr = (z0, z0, z1, z1)[j], (r, r, r1, r1)[j] + (-.02, .014 * q, .014 * q, -.02)[j]
        return c + V((rr * math.cos(a), rr * math.sin(a), z)), uvr(F.CORDONES(), Z.vuelta(F.CORDONES(), u0 + r * a), .01 + al * (z1 - z) / (z1 - z0)), por(F.REINO(), (.78 + .24 * q) * (.6 if j in (0, 3) else 1))
    m.grilla(f, n * col, 3, hacia=lambda p: V((p[0] - c.x, p[1] - c.y, (p[2] - c.z - (z0 + z1) / 2) * .3)))
    for z, rr in ((z0 - .012, r), (z1 - .012, r1)) if bordes else ():
        m.torno(c + ARRIBA * z, [(rr - .01, 0), (rr + .026, .003), (rr + .026, .024), (rr - .01, .028)], 18, "lienzo", (1.42, 1.34, 1.18))


@pieza
def torre_barro(m, c, r0, r1, z0, z1, tono=BARRO, terrones=.0, boca=0.0, n=20):
    """Un cuerpo redondo de barro. terrones = desde qué altura (0 a 1) queda sin alisar, como un hormiguero. boca > 0: abierto arriba, con el borde de ese radio
    y todo negro adentro: una chimenea."""
    c, na, nz, sem = V(c), 9 if malla.BAJO else n, max(2, round((z1 - z0) / (.28 if malla.BAJO else .115))), m.r.uniform(0, 50)
    u0 = m.r.uniform(0, 3)
    kk = max(1, math.ceil((z1 - z0) / .54))

    def f(i, j, faja, nj):
        t = (faja + j / nj) / kk
        a = 2 * math.pi * i / na
        b = .035 + (.14 * max(0, (t - terrones) / (1 - terrones)) if terrones else 0)
        q = (r0 + (r1 - r0) * t + r0 * .12 * max(0, 1 - t * 9)) * (1 + b * ruido((math.cos(a) * 2.2, math.sin(a) * 2.2, t * (z1 - z0) * 7), 1.0, sem))
        z = z0 + (z1 - z0) * t
        return c + V((q * math.cos(a), q * math.sin(a), z)), uvr("barro", u0 + a * r0, .01 + .54 * (1 - j / nj)), por(tono, (1 + .16 * ruido((math.cos(a) * 3, math.sin(a) * 3, t * 9), 1.0, sem + 4)) * (.80 + .20 * min(1, (z - z0 + .02) / .3)))
    for q in range(kk):
        nj = max(1, round(nz / kk))
        m.grilla(lambda i, j: f(i, j, q, nj), na, nj, hacia=lambda p: V((p[0] - c.x, p[1] - c.y, .02)))
    arr = c + ARRIBA * z1
    if boca:
        m.torno(arr - ARRIBA * .06, [(r1 * .97, 0), (r1 * 1.20, .035), (r1 * 1.16, .075), (boca, .082), (boca * .92, -.10), (.001, -.10)], 14, "barro", (.30, .25, .22))
        m.mancha(arr, "hollin", r1 * 2.6, 0, .95)
    else:
        def tapa(i, j):
            a = 2 * math.pi * i / na
            q = r1 * (1 - .52 * j) * (1 + .035 * ruido((math.cos(a) * 2.2, math.sin(a) * 2.2, (z1 - z0) * 7), 1.0, sem) * (1 - j))
            return arr + V((q * math.cos(a), q * math.sin(a), 0)), uvr("barro", u0 + a * r1, .02 + min(.5, r1 * .52) * j), por(tono, .92 - .10 * j)
        m.grilla(tapa, na, 1, hacia=ARRIBA)
        m.cara([tapa(i, 1)[0] for i in range(na)], [uvr("barro", 1 + .2 * math.cos(6.2832 * i / na), .28 + .2 * math.sin(6.2832 * i / na)) for i in range(na)], ARRIBA, por(tono, .82))


def chimenea_barro(m, c, alto, r0, r1, bandas=((.0, .14), (.79, .88))):
    """Una chimenea como los pilares de la sede: barro áspero, la faja del reino cerca de la punta y otra al pie."""
    torre_barro(m, c, r0, r1, -.02, alto - .022, por(Z.CAL, (.90, .86, .80)), .55, r1 * .72)
    en = lambda t: r0 + (r1 - r0) * t
    for a, b in bandas:
        g = .10 * r0 * (a < .05)
        faja_reino(m, c, en(a) + .016 + g, max(.012, alto * a), alto * b, en(b) + .016 + g * .2)


@pieza
def empalizada(m, pts, alto=.70, paso=.068, vuelca=.02, varas=(.24, .50), libre=(), disparejo=.10):
    """Troncos descortezados clavados uno al lado del otro. pts = la línea del pie; libre = [(desde, hasta)] del recorrido, sin troncos."""
    rec = 0.0
    for a, b in zip(pts, pts[1:]):
        a, b = V(a), V(b)
        L, d = (b - a).length, (b - a).normalized()
        n = d.cross(ARRIBA)
        c = max(1, round(L / (paso * (1.45 if malla.BAJO else 1))))
        for i in range(c):
            x = rec + L * (i + .5) / c
            if any(p < x < q for p, q in libre):
                continue
            p, g = a.lerp(b, (i + .5) / c), m.r.uniform(.028, .038) * (1.35 if malla.BAJO else 1)
            F.palo_claro(m, p - ARRIBA * .03, p - n * vuelca + d * m.r.uniform(-.015, .015) + ARRIBA * alto * m.r.uniform(1 - disparejo, 1 + disparejo), g, g * .86, por(F.NUEVO if m.r.random() < .2 else F.TRONCO, m.r.uniform(.84, 1.10)), .075, 5, 1)
        for z in varas:
            q = n * (.044 - vuelca * z / alto) + ARRIBA * z
            tramos, x0 = [], rec - .02
            for p, r in sorted(libre):
                if rec < r and p < rec + L:
                    tramos.append((x0, p))
                    x0 = r
            tramos.append((x0, rec + L + .02))
            for p, r in tramos:
                p, r = max(p, rec - .02), min(r, rec + L + .02)
                if r - p > .05:
                    m.tubo(a + d * (p - rec) + q, a + d * (r - rec) + q, .016, .014, 6, tono=por(PALO, m.r.uniform(.70, .95)))
        rec += L


@pieza
def poste(m, a, b, r=.032, tono=None):
    m.tubo(a, b, r, r * .84, 8, tono=tono or por(PALO, m.r.uniform(.62, .84)), segs=2, combado=r * .25, caps=(False, True))


@pieza
def cola(m, p, eje, r=.034):
    """Una cola de vaca atada en la punta de un palo: mechones claros y oscuros, uno encima del otro."""
    g = V(eje).to_track_quat('Z', 'Y').to_matrix()
    for i, c in enumerate(((1.15, 1.0, .78), (.42, .34, .27), (1.15, 1.0, .78))):
        s = 1 - .16 * i
        m.torno(V(p) + V(eje) * (.062 * i), [(r * .8 * s, .02), (r * 1.9 * s, 0), (r * 1.7 * s, .035), (r * .8 * s, .075)], 9, "hierba", c, giro=g)
    m.torno(V(p) + V(eje) * .185, [(r * .8, 0), (r * .5, .05), (.001, .10)], 8, "hierba", (1.15, 1.0, .78), giro=g)


@pieza
def cuero(m, a, b, c, d, reg="piel", comba=.05, tono=F.CUERO, nu=8, nv=5):
    """Un cuero de vaca tendido entre cuatro puntas: a-b el borde de adelante, d-c el de atrás. Entrado en los bordes y combado."""
    a, b, c, d = V(a), V(b), V(c), V(d)
    n = (b - a).cross(d - a).normalized()
    n = n if n.z > 0 else -n
    nu, nv = (4, 3) if malla.BAJO else (nu, nv)
    fa = m.r.uniform(0, 6)
    lw, lh = ancho_reg(reg) - .04, alto_reg(reg) - .04

    def f(i, j, e=0.0):
        u, v = i / nu, j / nv
        uu, vv = .5 + (u - .5) * (1 - .10 * math.sin(math.pi * v) + .03 * math.sin(v * 7 + fa)), .5 + (v - .5) * (1 - .12 * math.sin(math.pi * u) + .03 * math.sin(u * 8 + fa))
        p = a.lerp(b, uu).lerp(d.lerp(c, uu), vv)
        return p - ARRIBA * comba * math.sin(math.pi * u) * math.sin(math.pi * v) + n * e, uvr(reg, .02 + lw * u, .02 + lh * v), por(tono, 1.06 - .14 * max(abs(2 * u - 1), abs(2 * v - 1)) ** 5)
    m.grilla(f, nu, nv, hacia=n)
    m.grilla(lambda i, j: (f(i, j, -.008)[0], uvr("piel", .1 + .02 * i, .1 + .02 * j), (.62, .52, .43)), nu, nv, hacia=-n)


@pieza
def arco_paja(m, o, d, x, w, h, z=0.0, grueso=.055, sale=.09, hueco=True):
    """Una puerta en arco, con su burlete de paja apretada y atada, y lo negro de adentro. x = el medio."""
    o, d = V(o), V(d).normalized()
    n, k, r = d.cross(ARRIBA), 6 if malla.BAJO else 12, w / 2
    pts = [(-r, 0)] + [(-r * math.cos(math.pi * i / k), h - r + r * math.sin(math.pi * i / k)) for i in range(k + 1)] + [(r, 0)]
    p = lambda q, e=0.0: o + d * (x + q[0]) + ARRIBA * (z + q[1]) + n * e
    if hueco:
        m.cara([p(q, .006) for q in pts], [uvr("hueco", .3 + a, .02 + b * .3) for a, b in pts], n, (.7, .62, .55))
    cc, nv, u0 = p((0, h * .45)), 3 if malla.BAJO else 6, m.r.uniform(0, 3)

    def f(i, j):
        q = pts[i]
        g = V((q[0], 0, max(0, q[1] - (h - r)))) if q[1] > h - r else V((q[0], 0, 0))
        g = (d * g.x + ARRIBA * g.z).normalized()
        a = math.pi * (j / nv)
        return p(q) + g * (grueso * .55 * (1 - math.cos(a)) - .012) + n * (sale * math.sin(a) + .002), uvr("hierba", u0 + .05 * j, .05 + .06 * i), por((1.02, .84, .60), (.66 + .42 * math.sin(a)) * (1 + .08 * (i % 2)))
    m.grilla(f, len(pts) - 1, nv, hacia=lambda q: (V(q) - cc) * .4 + n * .3)
    for i in range(1, len(pts) - 1, 2) if not malla.BAJO else ():
        a, b = pts[i], pts[min(len(pts) - 1, i + 1)]
        e = (p(b) - p(a)).normalized()
        g = e.cross(n)
        c = p(a).lerp(p(b), .5)
        g = g if g.dot(c - cc) > 0 else -g
        q = [c + g * (grueso * .55 * (1 - math.cos(math.pi * t / 5)) - .012) + n * ((sale + .010) * math.sin(math.pi * t / 5)) for t in range(6)]
        for u, v in zip(q, q[1:]):
            m.tubo(u, v, .009, .009, 4, "cuerda", (.70, .52, .34), caps=(False, False))


@pieza
def tunel(m, o, d, L, w, h, z=0.0, tono=PAJA, sogas=4, dentro=True):
    """Una bóveda de paja atada con sogas, como la boca de sus casas pero larga. o = el medio de la boca, en el piso; d = hacia adentro."""
    o, d = V(o), V(d).normalized()
    lat, k, r = d.cross(ARRIBA), 6 if malla.BAJO else 12, w / 2
    pts = [(-r, 0)] + [(-r * math.cos(math.pi * i / k), (h - r) + r * math.sin(math.pi * i / k)) for i in range(k + 1)] + [(r, 0)]
    p = lambda q, y, e=1.0: o + lat * (q[0] * e) + ARRIBA * (z + (q[1] if e == 1 else (h - r) * min(1, q[1] / max(.01, h - r)) + max(0, q[1] - h + r) * e)) + d * y
    s = [0.0]
    for a, b in zip(pts, pts[1:]):
        s.append(s[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    n, u0 = max(1, sogas) * (1 if malla.BAJO else 3), m.r.uniform(0, 3)

    def f(i, j):
        y = L * j / n
        e = 1 + (.022 * math.sin(math.pi * (j % 3) / 3) if not malla.BAJO else 0) + .020 * ruido((s[i] * 5, y * 6, u0), 1.0)
        q = pts[i]
        return p(q, y, e), uvr("hierba", u0 + y, .02 + (s[i] * .9) % .55), por(tono, (.60 + .46 * max(0, q[1] / h) ** .8) * (1 + .09 * (-1) ** j))
    m.grilla(f, len(pts) - 1, n, hacia=lambda q: (V(q) - o) - d * (V(q) - o).dot(d) + ARRIBA * .02)
    if dentro:
        m.grilla(lambda i, j: (p(pts[i], L * j, .94), uvr("hierba", u0 + s[i], .05 + .3 * j), por(tono, .42)), len(pts) - 1, 1, hacia=lambda q: (o + ARRIBA * h * .4 - V(q)) + d * (V(q) - o).dot(d))
    for i in range(0 if malla.BAJO else sogas + 1):
        y = min(L - .01, max(.012, L * i / sogas))
        q = [p(a, y, 1.028) for a in pts]
        for a, b in zip(q, q[1:]):
            m.tubo(a, b, .013, .013, 5, "cuerda", (.70, .52, .34), caps=(False, False))
    arco_paja(m, o, -lat if (-lat).cross(ARRIBA).dot(d) < 0 else lat, 0, w - .08, h - .04, z, .060, .045, hueco=False)


@pieza
def cuerno(m, pts, radios, base=(1.34, 1.24, 1.02), punta=(.34, .28, .24)):
    """Un cuerno de vaca: hueso claro que se oscurece hacia la punta."""
    pts, k, ant, L, lat = [V(p) for p in pts], 6 if malla.BAJO else 10, None, 0.0, V((0, 1, 0))
    for j, (p, r) in enumerate(zip(pts, radios)):
        t = (pts[min(j + 1, len(pts) - 1)] - pts[max(j - 1, 0)]).normalized()
        a = (lat - t * lat.dot(t)).normalized()
        b, q = t.cross(a), j / (len(pts) - 1)
        L += (p - pts[j - 1]).length if j else 0
        c = Z.mez(base, punta, Z.suave(.55, .95, q))
        fila = [m.vert(p + (a * math.cos(g) + b * math.sin(g)) * r, a * math.cos(g) + b * math.sin(g), uvr("revoque", .2 + L, .05 + .2 * i / k), c) for i in range(k + 1) for g in (2 * math.pi * i / k,)]
        for i in range(k if ant else 0):
            m.tri(ant[i], ant[i + 1], fila[i + 1])
            m.tri(ant[i], fila[i + 1], fila[i])
        ant = fila

# ---------- para la obra y el derrumbe (docs/obra-y-derrumbe.md): en qué pedazos se arma y se cae cada cosa ----------
def mazo(m, tris):
    """Un atado de paja: el pedazo de techo que se pone y se cae junto, con sus puntas sueltas."""
    m.T.extend(tris)


def terron(m, tris):
    """Un pedazo de barro o de piedra: al soltarse se le ve el dorso (FONDO)."""
    m.T.extend(tris)


def mata(m, tris):
    m.T.extend(tris)


def mastil(m, tris):
    """Un palo parado con lo que lleva en la punta: se para y se cae entero."""
    m.T.extend(tris)


def entero(m, desde):
    """Todo lo agregado desde ese triángulo es un mástil: el palo y lo que cuelga de él."""
    tris = m.T[desde:]
    del m.T[desde:]
    mastil(m, tris)


def pedazos(m, desde, clave, uno=mazo):
    """Lo agregado desde ese triángulo se junta en pedazos: clave(punto, en los ejes de m.M) dice en cuál va cada cara. No cambia nada de lo que se ve, sólo el
    orden: sin esto cada punta de paja suelta es una pieza, y un techo tiene cuatrocientas."""
    tris = m.T[desde:]
    del m.T[desde:]
    M, r = m.M.inverted(), {}
    for t in tris:
        r.setdefault(clave(M @ ((m.P[t[0]] + m.P[t[1]] + m.P[t[2]]) / 3)), []).append(t)
    hacer = globals()[uno.__name__]                # por su nombre: la obra las envuelve
    for k in sorted(r):
        hacer(m, r[k])


def redondo(c, R, z0, z1, ancho=.22, alto=.20, radio=None):
    """Clave para pedazos() de algo redondo parado en c: hiladas de ese alto, partidas a la redonda. radio(z), si no es R en todas."""
    n = max(1, round((z1 - z0) / alto))

    def clave(p):
        f = min(n - 1, max(0, int((p.z - z0) / (z1 - z0) * n)))
        rr = radio(z0 + (z1 - z0) * (f + .5) / n) if radio else R
        k = max(1 if rr < .10 else 3, round(2 * math.pi * rr / ancho))
        return f, int((math.atan2(p.y - c[1], p.x - c[0]) / math.tau + .5 + .5 * (f % 2) / k) * k) % k
    return clave


def variante(tipo, juntas=(), son=None, fondo=None, **k):
    """La obra del edificio de todos con lo de la etnia: ver armado/variante.py. Suma los pedazos de arriba y dice de qué rango es cada uno."""
    from armado import piezas
    from armado.variante import Variante
    q = Variante(taller.RAIZ / f"arte/edificios/{tipo}_obra.py", juntas=(*juntas, "mazo", "terron", "mata", "mastil", *SUELTAS), **k)
    q.SON = {**getattr(q.comun, "SON", {}), **MATERIAL, **(son or {})}
    q.FONDO = {**getattr(q.comun, "FONDO", {}), "terron": .07, **(fondo or {})}
    antes = getattr(q, "turnos", None)

    def turnos(ed):
        for p in ed.piezas:
            if p.junta == "mazo" and p.n.length > .5:
                p.rango = piezas.TECHO
            elif p.junta == "terron":
                p.rango = piezas.PIEDRA
        if antes:
            antes(ed)
        palos = [p for p in ed.piezas if p.junta == "mastil"]
        for parte in {p.parte for p in palos}:             # primero los palos, y lo que cuelga de ellos cuando están todos parados
            suyas = [p for p in ed.piezas if p.parte == parte]
            t, n = min(p.turno for p in suyas), 0
            for p in suyas:
                if p in palos:
                    p.rango, p.turno, n = piezas.POSTE, t + .008 * n, n + 1
                elif p.lo.z > .5:
                    p.turno = max(p.turno, t + .040)
        if palos:
            ed.apoyar()
    despues = getattr(q, "ajustar", None)

    def ajustar(ed):
        if despues:
            despues(ed)
        for p in ed.piezas:
            if p.junta == "mastil":            # se para desde el suelo, como cualquier poste
                p.modo, p.dura, p.pivote = piezas.ALZA, 1.0, V((p.c.x, p.c.y, p.lo.z))
                p.giro, p.desde = V((1.42, 0, 0)), ARRIBA * .03
    q.turnos, q.ajustar = turnos, ajustar
    return q


def quietas(ed, suya):
    """Para variante(ajustar=): donde el edificio de todos trae en andas todo lo que es de una pieza (la mercadería), el techo y los palos vienen como siempre."""
    propias = ("mazo", "terron", "mastil", "pano_cosido", "ribete", "estaca", "nudo", *SUELTAS)
    puestas, antes = [], ed.enteras

    def enteras(*a, **k):
        antes(*a, **k)
        puestas.extend((p, p.desde, p.giro) for p in ed.piezas if p.junta in propias)
    ed.enteras = enteras
    suya(ed)
    del ed.enteras
    for p, desde, giro in puestas:
        p.desde, p.giro = desde, giro


SUELTAS, MATERIAL = ("vueltas", "palo_claro"), {"mata": "madera", "palo_claro": "madera", "vueltas": "madera", "mastil": "madera"}
_paja, _pilar = Z.paja, Z.pilar


def paja(m, Fo, *a, **k):
    """La de siempre, en atados de unos veinte centésimos."""
    desde = len(m.T)
    r = _paja(m, Fo, *a, **k)
    pedazos(m, desde, redondo(Fo.c, Fo.R, Fo.c.z, Fo.c.z + Fo.H, radio=lambda z: Fo.perfil(Fo.en_z(z - Fo.c.z))[0]))
    return r


def pilar(m, c, r=.115, h=1.4, *a, **k):
    desde = len(m.T)
    s = _pilar(m, c, r, h, *a, **k)
    pedazos(m, desde, redondo(c, r, c[2], c[2] + h, ancho=r * 2.1, alto=.19), terron)
    return s


Z.paja, Z.pilar = paja, pilar


def _en_terrones(f, donde):
    """La misma pieza de barro, en terrones. donde(argumentos) = centro, radio, desde y hasta qué altura."""
    @functools.wraps(f)
    def g(m, *a, **k):
        desde = len(m.T)
        r = f(m, *a, **k)
        c, R, z0, z1 = donde(*a)
        pedazos(m, desde, redondo(c, R, z0, z1, ancho=.28, alto=.21), terron)
        return r
    return g


torre_barro = _en_terrones(torre_barro, lambda c, r0, r1, z0, z1, *a: (c, (r0 + r1) / 2, c[2] + z0, c[2] + z1))
chimenea_barro = _en_terrones(chimenea_barro, lambda c, alto, r0, r1, *a: (c, (r0 + r1) / 2, c[2], c[2] + alto))


def _en_gajos(f, donde, ancho=.34):
    """Lo mismo para un aro o una faja: entero, al caer queda una rueda sobre los escombros. donde(argumentos) = centro y radio."""
    @functools.wraps(f)
    def g(m, *a, **k):
        desde = len(m.T)
        r = f(m, *a, **k)
        c, R = donde(*a)
        n = round(2 * math.pi * R / ancho)
        if n > 3:
            pedazos(m, desde, lambda p: int((math.atan2(p.y - c[1], p.x - c[0]) / math.tau + .5) * n) % n)
        return r
    return g


Z.faja = _en_gajos(Z.faja, lambda Fo, s0, s1, *a: (Fo.c, Fo.perfil((s0 + s1) / 2)[0]))
aro_blanco = _en_gajos(aro_blanco, lambda Fo, s0, s1, *a: (Fo.c, Fo.perfil((s0 + s1) / 2)[0]))
faja_reino = _en_gajos(faja_reino, lambda c, r, *a: (c, r))
