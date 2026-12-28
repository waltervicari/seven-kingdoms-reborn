"""Las formas que a los edificios no les hacían falta: cuerpos de animal, bultos, cascos, sogas que cuelgan y pelo. Se suman a las de arte/normandos (viga, tubo,
torno, tabla, bloque, y las de obra.py y objetos.py). Todas valen para las dos versiones: con malla.BAJO salen con menos lados. Primero, siempre, la malla.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import malla
from atlas import se_repite
from malla import ARRIBA, V, alto_reg, ancho_reg, pieza, terna, uvr


def _curva(t, q):
    """Catmull-Rom por una lista de tuplas; t de 0 a 1 entre la primera y la última."""
    x = min(max(t, 0), 1) * (len(q) - 1)
    i = min(int(x), len(q) - 2)
    f = x - i
    a, b, c, d = q[max(i - 1, 0)], q[i], q[i + 1], q[min(i + 2, len(q) - 1)]
    return [.5 * (2 * q1 + (q2 - q0) * f + (2 * q0 - 5 * q1 + 4 * q2 - q3) * f * f + (3 * q1 - q0 - 3 * q2 + q3) * f ** 3) for q0, q1, q2, q3 in zip(a, b, c, d)]


def volumen(m, eje, nu, nv, reg, tono=1.0, arriba=ARRIBA, bulto=None, x=None, cuadrado=2.0, desde=0.0, hasta=1.0, abre=0.0, pinta=True):
    """Un cuerpo redondo a lo largo de un eje: eje = [(centro, medio ancho, alto hacia arriba, alto hacia abajo), ...]. Entre uno y otro, curva suave; para cerrarlo,
    la primera y la última, casi en cero. El primero está en u = 0, el último en 1 y los demás repartidos parejo, sin importar la distancia. nu y nv = tramos a lo largo y alrededor. reg = la franja, con su veta (o su pelo) a lo largo del eje.
    tono = un número, una terna o f(punto, normal, u, a). bulto(u, a) = cuánto sale de más en cada lugar. cuadrado = 2 redondo, 4 casi una caja.
    desde, hasta = qué parte del eje se dibuja; abre = grados sin cubrir abajo, para una manta. pinta = False: no dibuja, sólo da la superficie.
    Devuelve f(u, a) -> (punto, normal), con u de 0 a 1 a lo largo y a en grados alrededor: 0 abajo, 90 el lado +X, 180 arriba. Sirve para apoyarle cosas."""
    q = [(*V(c), w, h, b) for c, w, h, b in eje]

    def centro(u):
        return _curva(u, q)

    def punto(u, a):
        c0, c1, c = centro(max(u - .05, 0)), centro(min(u + .05, 1)), centro(u)
        t = (V(c1[:3]) - V(c0[:3])).normalized()
        lado = t.cross(V(arriba)).normalized()
        alto = lado.cross(t)
        g = math.radians(a)
        s, k = math.sin(g), -math.cos(g)
        e = 2 / cuadrado
        s, k = math.copysign(abs(s) ** e, s), math.copysign(abs(k) ** e, k)
        mas = bulto(u, a) if bulto else 0
        w, h = max(c[3], 1e-4) + mas, max(c[4] if k > 0 else c[5], 1e-4) + mas
        return V(c[:3]) + lado * (w * s) + alto * (h * k)

    def superficie(u, a):
        p = punto(u, a)
        du = punto(min(u + .012, 1), a) - punto(max(u - .012, 0), a)
        da = punto(u, a + 4) - punto(u, a - 4)
        n = du.cross(da)
        if n.length < 1e-10:
            n = p - V(centro(.5)[:3])
        n.normalize()
        fuera = p - V(centro(u)[:3])
        return p, -n if n.dot(fuera) < 0 else n
    if not pinta:
        return superficie
    if malla.BAJO:
        nu, nv = max(2, round(nu * .5)), max(5, round(nv * .5))
    aa, bb = abre / 2, 360 - abre / 2
    per = [sum((punto(u, aa + (bb - aa) * (i + 1) / 16) - punto(u, aa + (bb - aa) * i / 16)).length for i in range(16)) for u in (desde + (hasta - desde) * i / nu for i in range(nu + 1))]
    tiras = max(1, math.ceil(max(per) / (alto_reg(reg) - .03)))
    nv = math.ceil(nv / tiras) * tiras
    us = [desde + (hasta - desde) * i / nu for i in range(nu + 1)]
    largo = [0.0]
    for a, b in zip(us, us[1:]):
        largo.append(largo[-1] + (V(centro(b)[:3]) - V(centro(a)[:3])).length + abs(centro(b)[3] - centro(a)[3]) * .7)
    cabe = ancho_reg(reg) - .03
    eu = 1.0 if se_repite(reg) else min(1.0, cabe / largo[-1])
    pts = [[superficie(u, aa + (bb - aa) * j / nv) for j in range(nv + 1)] for u in us]
    punta = [k for k in (0, nu) if max(centro(us[k])[3:]) < .0125]           # donde se cierra, un solo punto: la mitad de los triángulos
    for k in punta:
        c = V(centro(us[k])[:3])
        n = (c - V(centro(desde + (hasta - desde) * (.3 if k == 0 else .7))[:3])).normalized()
        pts[k] = [(c, n)] * (nv + 1)
    por = nv // tiras
    for t in range(tiras):
        u0 = m.r.uniform(0, 2) if se_repite(reg) else m.r.uniform(.012, max(.013, ancho_reg(reg) - largo[-1] * eu - .015))
        v0 = m.r.uniform(-1, 1) * max(0, (alto_reg(reg) - max(per) / tiras) / 2 - .008) + alto_reg(reg) / 2
        ids = []
        for i, u in enumerate(us):
            fila = []
            for j in range(por + 1):
                p, n = pts[i][t * por + j]
                a = aa + (bb - aa) * (t * por + j) / nv
                fila.append(m.vert(p, n, uvr(reg, u0 + largo[i] * eu, v0 + (j / por - .5) * per[i] / tiras), terna(tono(p, n, u, a) if callable(tono) else tono), x))
            ids.append(fila)
        for i in range(nu):
            for j in range(por):
                if i + 1 not in punta:
                    m.tri(ids[i][j], ids[i + 1][j], ids[i + 1][j + 1])
                if i not in punta:
                    m.tri(ids[i][j], ids[i + 1][j + 1], ids[i][j + 1])
    return superficie


@pieza
def cordon(m, puntos, r, reg="cuerda", tono=1.0, lados=3, cerrado=False, x=None, chato=1.0, hacia=None, cinta=False):
    """Una soga, una correa o un palo torcido que pasa por esos puntos. cerrado = da la vuelta y se junta. chato < 1 = una correa: así de gruesa respecto de lo
    ancha. hacia = para dónde mira su cara, una dirección o f(punto); si no se dice, para afuera de la vuelta, o para arriba. cinta = nada más que esa cara: para lo que va
    apoyado, y así sale siempre de lejos."""
    p = [V(q) for q in puntos]
    if malla.BAJO:
        if r < .0055:
            return
        if len(p) > 5:
            p = p[::2] + ([] if cerrado or len(p) % 2 else [p[-1]])
    n = len(p)
    medio = sum(p, V((0, 0, 0))) / n
    cabe, al = 1e9 if se_repite(reg) else ancho_reg(reg) - .02, alto_reg(reg)
    va = min(al - .015, 2 * math.pi * r)
    largo = sum((b - a).length for a, b in zip(p, p[1:]))
    u0 = m.r.uniform(.01, .2) if largo < cabe - .2 else .01
    N = n if cerrado else n - 1
    antes, l, previa, fin = None, 0.0, None, 0
    for i in range(N + 1):
        a, b, c = p[(i - 1) % n if cerrado else max(i - 1, 0)], p[i % n], p[(i + 1) % n if cerrado else min(i + 1, n - 1)]
        t = (c - a).normalized()
        h = V(hacia(b) if callable(hacia) else hacia) if hacia is not None else b - medio if cerrado else antes or (ARRIBA if abs(t.z) < .9 else V((0, 1, 0)))
        h = h - t * h.dot(t)
        h = h.normalized() if h.length > 1e-5 else t.orthogonal().normalized()
        antes, s = h, t.cross(h)
        if malla.BAJO or cinta:
            borde = [(s * -1, h), (s, h)]
        else:
            borde = [(s * math.cos(g) + h * math.sin(g) * chato, s * math.cos(g) * chato + h * math.sin(g)) for g in (2 * math.pi * (j / lados + .25) for j in range(lados + 1))]
        if i:
            l += (b - p[(i - 1) % n]).length
        fila = lambda u: [m.vert(b + d * r, w, uvr(reg, u0 + u, .008 + va * j / max(len(borde) - 1, 1)), terna(tono), x) for j, (d, w) in enumerate(borde)]
        esta = fila(l)
        if previa:
            for j in range(len(borde) - 1):
                m.tri(previa[j], esta[j], esta[j + 1])
                m.tri(previa[j], esta[j + 1], previa[j + 1])
        if i < N and l + (p[(i + 1) % n] - b).length > cabe - u0:        # se termina la franja: empalma desde el principio
            l = 0.0
            esta = fila(0.0)
        previa = esta


@pieza
def mechon(m, p, n, cae, largo, ancho, reg="melena", tono=1.0, despega=.5, x=None):
    """Un mechón de pelo que nace en p, sobre una piel que mira hacia n, y cae hacia "cae": un rombo largo, pegado a la piel, con la punta apenas despegada. Son dos
    triángulos, y la luz le da como a la piel de abajo: van muchos, finos y encimados. despega = cuánto se levanta la punta, en anchos."""
    n = V(n).normalized()
    d = V(cae) - n * V(cae).dot(n) * .85
    d = d.normalized() if d.length > 1e-4 else n.orthogonal().normalized()
    s = d.cross(n).normalized()
    L, w = largo * m.r.uniform(.75, 1.25), ancho * m.r.uniform(.8, 1.2)
    p = V(p)
    raiz, punta = p - n * w * .12, p + d * L + n * w * despega + s * m.r.uniform(-.22, .22) * L
    medio = p + d * L * .38 + n * w * .16
    u, vl = m.r.uniform(.01, max(.011, ancho_reg(reg) - w - .02)) if not se_repite(reg) else m.r.uniform(0, 1), min(L, alto_reg(reg) - .02)
    t = terna(tono)
    claro = tuple(min(2, k * 1.12) for k in t)
    en = lambda a, b: uvr(reg, u + w * a, .01 + vl * b)
    for g in (-1, 1):
        q = [raiz, medio + s * g * w / 2, punta]
        ids = [m.vert(*v) for v in ((q[0], n, en(.5, 0), t, x), (q[1], n + s * g * .55, en(.5 + g * .5, .38), t, x), (q[2], n + d * .35, en(.5, 1), claro, x))]
        alreves = (q[1] - q[0]).cross(q[2] - q[0]).dot(n) < 0
        m.T.append((ids[0], ids[2], ids[1]) if alreves else tuple(ids))


@pieza
def ojo(m, c, n, r, tono=1.0, reg="ojo"):
    """Media bola que mira hacia n, con el iris de la franja «ojo» en el medio. Los párpados los pone cada animal."""
    n = V(n).normalized()
    a = ARRIBA.cross(n).normalized()
    b = n.cross(a)
    k, rt = 5 if malla.BAJO else 8, alto_reg(reg) / 2
    medio = m.vert(V(c) + n * r, n, uvr(reg, rt, rt), terna(tono))
    ids = []
    for i in range(k):
        g = 2 * math.pi * i / k
        d = a * math.cos(g) + b * math.sin(g)
        ids.append(m.vert(V(c) + d * r + n * r * .12, d * .8 + n * .5, uvr(reg, rt + rt * .92 * math.cos(g), rt - rt * .92 * math.sin(g)), terna(tono)))
    for i in range(k):
        m.tri(medio, ids[i], ids[(i + 1) % k])
