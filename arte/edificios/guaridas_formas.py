"""Las formas de las guaridas: cuerpos que se enroscan, montículos, hongos, vasijas, ramas y cuernos. Se suman a las de arte/normandos (malla.py, obra.py).

Todo sale de manto(): una superficie f(u, v) cubierta con una franja del atlas repartida en pedazos, sin que se estire ni se vea dónde empalma. Las franjas
comunes van espejadas de un pedazo al otro; «escama», que empalma sola, no. Las medidas, como en las fichas: S(este, sur, alto), en casilleros.
Los tonos pueden ser un número, una terna o f(punto, normal, u, v). Con malla.BAJO, la versión de lejos sale sola, con la mitad de tramos.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import bisect
import math
import pathlib
import sys

for _c in ("normandos", "edificios"):
    sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / _c))
import malla  # noqa: E402
from atlas import REG, PX  # noqa: E402
from atlas_comunes import ESCAMA  # noqa: E402
from malla import ARRIBA, V, pieza, por, ruido, terna, uvr  # noqa: E402

PEDAZO = {"escama": tuple(q / PX for q in ESCAMA)}      # las que empalman en los dos ejes: (x, y, ancho, alto) en celdas


def S(x, z, h=0.0):
    """Un punto con las medidas de la ficha: al este, al sur y alto."""
    return V((x, -z, h))


def suave(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def mez(a, b, t):
    a, b = terna(a), terna(b)
    return tuple(p + (q - p) * t for p, q in zip(a, b))


def curva(t, q):
    """Catmull-Rom por una lista de tuplas; t de 0 a 1 entre la primera y la última."""
    x = min(max(t, 0), 1) * (len(q) - 1)
    i = min(int(x), len(q) - 2)
    f = x - i
    a, b, c, d = q[max(i - 1, 0)], q[i], q[i + 1], q[min(i + 2, len(q) - 1)]
    return [.5 * (2 * q1 + (q2 - q0) * f + (2 * q0 - 5 * q1 + 4 * q2 - q3) * f * f + (3 * q1 - q0 - 3 * q2 + q3) * f ** 3) for q0, q1, q2, q3 in zip(a, b, c, d)]


def gajo(m, tris):
    """Un pedazo de un manto(): su nombre, en PARTES de la obra, hace que caiga por su cuenta. Ver gajos, en manto()."""
    for t in tris:
        m.tri(*t)


def manto(m, f, us, nv, reg, tu=1, tv=1, tono=1.0, dentro=None, parte=(1, 1), corre=None, afuera=1, cerrado=False, lejos=.5, gajos=None):
    """La superficie f(u, v), con u y v de 0 a 1. us = cuántos tramos en u, o la lista de anillos; nv = cuántos en v. tu y tv = en cuántos pedazos de franja se
    reparte cada lado (nu y nv, múltiplos). u corre a lo largo de la franja. parte = qué parte de la franja usa cada pedazo, y corre, desde dónde (si no, al
    azar). dentro(u, v) = un punto de adentro, para saber cuál es la cara de afuera; si no se dice, el medio de todo. Se decide una vez para toda la superficie,
    así lo que se mete para adentro (la cuenca de un ojo) queda bien. afuera = -1 da vuelta la cara. lejos = qué parte de los tramos queda en la de lejos.
    gajos = (a lo largo, alrededor): en cuántos pedazos se parte al derrumbarse. Los puntos y los triángulos son los mismos; sólo cambia en qué orden se escriben."""
    if isinstance(us, int):
        us = [i / us for i in range(us + 1)]
    n0, nv0 = len(us) - 1, nv
    if malla.BAJO:
        qu, qv = n0 // tu, nv // tv
        qu2, qv2 = max(1, math.ceil(qu * lejos)), max(1, math.ceil(qv * lejos))
        us = [us[t * qu + min(qu, round(i * qu / qu2))] for t in range(tu) for i in range(qu2)] + [us[-1]]
        nv = qv2 * tv
    nu = len(us) - 1
    assert nu % tu == 0 and nv % tv == 0, (nu, tu, nv, tv)
    qu, qv = nu // tu, nv // tv
    hu, hv = .5 / n0, .5 / nv0
    if dentro is None:
        ps = [f(a, b) for a in (0, .33, .66, 1) for b in (0, .25, .5, .75)]
        medio = sum(ps, V((0, 0, 0))) / len(ps)
        dentro = lambda u, v: medio
    empalma = PEDAZO.get(reg)
    if empalma:
        x0, y0, w, h = empalma
    else:
        W, H = REG[reg][2] / PX, REG[reg][3] / PX
        w, h = (W - .02) * parte[0], (H - .02) * parte[1]
        k = corre or (m.r.random(), m.r.random())
        x0, y0 = .01 + (W - .02 - w) * k[0], .01 + (H - .02 - h) * k[1]
    vuelta = (lambda v: v % 1) if cerrado else (lambda v: min(1, max(0, v)))
    pts, lado_ = [], 0.0
    for i in range(nu + 1):
        fila = []
        for j in range(nv + (0 if cerrado else 1)):
            u, v = us[i], j / nv
            p = V(f(u, v))
            uc = min(1 - 1e-3, max(1e-3, u))
            a = V(f(min(1, uc + hu), v)) - V(f(max(0, uc - hu), v))
            b = V(f(uc, vuelta(v + hv))) - V(f(uc, vuelta(v - hv)))
            n = a.cross(b)
            n = n.normalized() if n.length > 1e-12 else V((0, 0, 0))
            fila.append((p, n, u, v))
            lado_ += (p - V(dentro(u, v))).dot(n) * a.cross(b).length
        if cerrado:
            fila.append((*fila[0][:3], 1.0))
        pts.append(fila)
    da = afuera if lado_ > 0 else -afuera
    pts = [[(p, n * da, terna(tono(p, n * da, u, v) if callable(tono) else tono)) for p, n, u, v in fila] for fila in pts]
    montones = {}
    for iu in range(tu):
        for iv in range(tv):
            ids = []
            for i in range(qu + 1):
                fila = []
                for j in range(qv + 1):
                    a, b = i / qu, j / qv
                    if not empalma:
                        a, b = 1 - a if iu % 2 else a, 1 - b if iv % 2 else b
                    p, n, t = pts[iu * qu + i][iv * qv + j]
                    fila.append(m.vert(p, n, uvr(reg, x0 + a * w, y0 + b * h), t))
                ids.append(fila)
            for i in range(qu):
                for j in range(qv):
                    a, b, c, d = ids[i][j], ids[i + 1][j], ids[i + 1][j + 1], ids[i][j + 1]
                    dos = ((a, b, d), (b, c, d)) if (i + j) % 2 else ((a, b, c), (a, c, d))      # la diagonal, alternada: si no, lo redondo se ve torcido
                    if gajos:
                        montones.setdefault(((iu * qu + i) * gajos[0] // nu, (iv * qv + j) * gajos[1] // nv), []).extend(dos)
                        continue
                    for t in dos:
                        m.tri(*t)
    for k in sorted(montones):
        gajo(m, montones[k])


class Camino:
    """Una curva que pasa por esos puntos: (este, sur, alto, radio) o (este, sur, alto, radio, chato), con el lomo siempre para el mismo lado, como una víbora.
    lomo = para dónde mira al empezar, o f(de 0 a 1) si se lo quiere llevar. en(s) -> (punto, adelante, lomo, costado, radio, chato), con s de 0 a 1 según el largo."""

    def __init__(s, claves, lomo=ARRIBA, fino=24):
        q = [(*S(*c[:3]), c[3], c[4] if len(c) > 4 else 1.0) for c in claves]
        n = fino * (len(q) - 1)
        s.t = [curva(i / n, q) for i in range(n + 1)]
        s.p = [V(c[:3]) for c in s.t]
        s.l = [0.0]
        for a, b in zip(s.p, s.p[1:]):
            s.l.append(s.l[-1] + (b - a).length)
        s.largo = s.l[-1]
        s.d, s.a = [], []
        h = V(lomo(0) if callable(lomo) else lomo)
        for i in range(n + 1):
            if callable(lomo):
                h = V(lomo(i / n))
            d = (s.p[min(i + 1, n)] - s.p[max(i - 1, 0)]).normalized()
            h = h - d * h.dot(d)
            h = h.normalized() if h.length > 1e-6 else d.orthogonal().normalized()
            s.d.append(d)
            s.a.append(h.copy())

    def en(s, u):
        x = min(1, max(0, u)) * s.largo
        i = min(max(bisect.bisect_right(s.l, x) - 1, 0), len(s.l) - 2)
        f = (x - s.l[i]) / max(1e-9, s.l[i + 1] - s.l[i])
        d, a = s.d[i].lerp(s.d[i + 1], f).normalized(), s.a[i].lerp(s.a[i + 1], f)
        a = (a - d * a.dot(d)).normalized()
        r, k = (s.t[i][e] + (s.t[i + 1][e] - s.t[i][e]) * f for e in (3, 4))
        return s.p[i].lerp(s.p[i + 1], f), d, a, d.cross(a), max(r, .0005), k

    def piel(s, u, v, mas=0.0):
        """Un punto de la piel: v = 0 la panza, 0,25 un costado, 0,5 el lomo."""
        p, d, a, c, r, k = s.en(u)
        g = 2 * math.pi * v
        return p + c * (math.sin(g) * (r + mas)) - a * (math.cos(g) * (r * k + mas))


def cuerpo(m, cam, reg, vueltas, cada, lados, tono=1.0, bulto=None, parte=(1, 1), estira=1.0, desde=0.0, hasta=1.0, minimo=.05, lejos=.5, gajos=None):
    """Un tubo que sigue un Camino: vueltas = cuántos pedazos de franja alrededor; cada = cuántos anillos por pedazo a lo largo; lados = tramos por pedazo alrededor. Los
    anillos se juntan donde el cuerpo se afina, así el dibujo no se estira. bulto(u, v) = cuánto sale de más. estira = por cuánto se alarga el dibujo. gajos = (largo de cada uno, cuántos alrededor)."""
    if reg in PEDAZO:
        w, h = PEDAZO[reg][2:]
    else:
        w, h = (REG[reg][2] / PX - .02) * parte[0], (REG[reg][3] / PX - .02) * parte[1]
    N = 400
    suma = [0.0]
    for i in range(N):
        r = max(minimo, cam.en(desde + (hasta - desde) * (i + .5) / N)[4])
        suma.append(suma[-1] + cam.largo * (hasta - desde) / N * h * vueltas / (2 * math.pi * r))
    tu = max(1, round(suma[-1] / (w * estira)))
    total = tu * cada
    us = []
    for k in range(total + 1):
        x = suma[-1] * k / total
        i = min(max(bisect.bisect_right(suma, x) - 1, 0), N - 1)
        us.append(desde + (hasta - desde) * (i + (x - suma[i]) / max(1e-9, suma[i + 1] - suma[i])) / N)
    f = (lambda u, v: cam.piel(u, v, bulto(u, v))) if bulto else cam.piel
    manto(m, f, us, vueltas * lados, reg, tu, vueltas, tono, dentro=lambda u, v: cam.en(u)[0], parte=parte, cerrado=True, lejos=lejos,
          gajos=gajos and (max(1, round(cam.largo * (hasta - desde) / gajos[0])), gajos[1]))


def de_perfil(perfil, centro=(0, 0, 0), eje=ARRIBA, frente=(0, -1, 0), deforma=None):
    """f(u, v) de un cuerpo redondo: perfil = [(radio, alto), ...], por donde pasa una curva suave; eje = su arriba; v = 0 mira para "frente" y crece hacia la
    derecha de quien lo mira (al este, si mira al sur). deforma(p, u, v, eje, para afuera) -> el punto corrido."""
    c, e = V(centro), V(eje).normalized()
    a = V(frente) - e * V(frente).dot(e)
    a = a.normalized() if a.length > 1e-6 else e.orthogonal().normalized()
    b = e.cross(a)

    def f(u, v):
        r, z = curva(u, perfil)
        g = 2 * math.pi * v
        d = a * math.cos(g) + b * math.sin(g)
        p = c + e * z + d * max(r, 0)
        return deforma(p, u, v, e, d) if deforma else p
    return f


@pieza
def rama(m, claves, reg="veta", tono=(.62, .43, .29), lados=8, nudos=.12, estira=1.6, cada=8, gajos=(.5, 1)):
    """Una rama o una raíz seca: torcida, con nudos y la corteza a lo largo. claves = las de Camino, del pie a la punta."""
    cam = Camino(claves)
    sem = m.r.uniform(0, 90)
    if malla.BAJO and max(c[3] for c in claves) < .016:
        return cam
    r = lambda u: cam.en(u)[4]
    t = lambda p, n, u, v: por(tono, 1.0 + .22 * ruido((u * 5, v * 6, sem), 1.0) + .16 * n.z)
    cuerpo(m, cam, reg, 1, cada, lados, t, lambda u, v: r(u) * nudos * (1.6 * ruido((u * cam.largo * 4.5, math.sin(6.283 * v), math.cos(6.283 * v) + sem), 1.0) + .5 * math.sin(6.283 * v * 3 + sem)), estira=estira, minimo=.03, gajos=gajos)
    return cam


def cartel(m, c, a, b, n, w, h, reg, uv=(.0, .0, 1.0, 1.0), tono=1.0):
    """Un rectángulo plano: c = el medio, a y b sus lados, n = para dónde mira, uv = qué parte de la franja."""
    c, a, b, n = V(c), V(a).normalized(), V(b).normalized(), V(n)
    W, H = REG[reg][2] / PX - .02, REG[reg][3] / PX - .02
    x0, y0, x1, y1 = uv
    m.cara([c + a * (x * w / 2) + b * (y * h / 2) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
           [uvr(reg, .01 + W * x, .01 + H * y) for x, y in ((x0, y1), (x1, y1), (x1, y0), (x0, y0))], n, terna(tono))


@pieza
def mata(m, c, alto, hojas=6, tono=(1.0, 1.0, .8)):
    """Una mata de pasto: hojas finas que se doblan, claras en la punta. De lejos, la mitad y más anchas."""
    if malla.BAJO:
        hojas = max(2, hojas // 2)
    c = V(c)
    for _ in range(hojas):
        g = m.r.uniform(0, 6.283)
        d = V((math.cos(g), math.sin(g), 0))
        w = V((-d.y, d.x, 0)) * alto * m.r.uniform(.055, .085) * (1.7 if malla.BAJO else 1)
        h, sale = alto * m.r.uniform(.65, 1.15), alto * m.r.uniform(.15, .60)
        a = c + d * m.r.uniform(0, alto * .25) - ARRIBA * .01
        b, p = a + d * sale * .35 + ARRIBA * h * .62, a + d * sale + ARRIBA * h
        u, k = m.r.uniform(.02, .45), m.r.uniform(.80, 1.20)
        t = [por(tono, k * q) for q in (.45, .95, 1.35)]
        n = (ARRIBA + d * .35).normalized()
        for s in (1, -1):
            q = [(a - w, 0, 0), (a + w, .05, 0), (b + w * .75, .045, 1), (p, .025, 2), (b - w * .75, .005, 1)]
            m.cara([e[0] for e in q], [uvr("hoja", u + e[1], .125 - .055 * e[2]) for e in q], d * s, [t[e[2]] for e in q], normales=[n] * 5)


@pieza
def pastos(m, lugares, alto=.12, ancho=.10, tono=(1.0, 1.0, .8)):
    """Matas en esos lugares: (este, sur, cuántas)."""
    for x, z, k in lugares:
        for _ in range(k):
            en = lambda q: max(-1.93, min(1.93, q + m.r.uniform(-ancho, ancho)))        # que no se salga de la huella
            mata(m, S(en(x), en(z)), alto * m.r.uniform(.6, 1.25), 6, tono)


def medir(nombre, mallas):
    """Avisa lo que se sale de la huella de 4 x 4 más de lo que deja la prueba."""
    peor = max((max(abs(p.x), abs(p.y)) - 2 - (.22 if p.z > .45 else 0), tuple(round(e, 2) for e in p)) for q in mallas for p in q.P)
    if peor[0] > .125:
        print(f"  OJO: {nombre} se sale {peor[0]:.2f} en {peor[1]}", flush=True)
