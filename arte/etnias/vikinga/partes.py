"""Las partes de las casas vikingas: el techo como un casco dado vuelta, la pared de piedra seca, las sogas con sus piedras, los palos cruzados de la
cumbrera, los escudos. Las usan viviendas.py y las variantes de los edificios. Importar después de etnia.abrir().

De los dibujos de 1997 salen la silueta (techo bajo y ancho, redondeado en las puntas, sogas oscuras con piedras blancas, palos claros cruzados) y los
colores; de la historia, cómo se hacía: pared de piedra seca, techo de paja o turba sobre corteza de abedul, sogas con piedras para que no se lo lleve
el viento, como todavía en Orkney y las Feroe, y palos cruzados a caballo de la cumbrera, los «kragetræer» de Dinamarca.
Medidas en casilleros, frente al sur (-Y), Z arriba. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
from types import SimpleNamespace

from mathutils import Matrix

import casas as C
import malla
import objetos as ob
from atlas import PX, REG
from malla import ARRIBA, V, alto_reg, ancho_reg, pieza, por, ruido, terna, uvr

PALO, BREA, ROBLE = (1.24, 1.18, 1.06), (.50, .38, .30), (1.12, .92, .74)      # maderas: el palo pelado y gris claro, la embreada y la común
SOGA, BLANCA = (.115, .095, .085), (1.72, 1.70, 1.66)      # la soga vieja y embreada; el tono de las piedras que la tiran


def signo(q, e):
    return math.copysign(abs(q) ** e, q)


# ---------- paredes ----------
def contorno(w, d, panza=.05, ochava=.07, cx=0.0, cy=0.0):
    """La planta de una casa larga: los costados con panza, como los de un barco, y las esquinas redondeadas. Puntos en el suelo, desde el frente."""
    a, b, p = w / 2, d / 2, panza
    q = [(-a + p + ochava, -b), (a - p - ochava, -b), (a - p, -b + ochava), (a, -b * .30), (a, b * .30), (a - p, b - ochava), (a - p - ochava, b), (-a + p + ochava, b),
         (-a + p, b - ochava), (-a, b * .30), (-a, -b * .30), (-a + p, -b + ochava)]
    return [(x + cx, y + cy) for x, y in q]


@pieza
def muros(m, pts, z, reg="lajas", tono=1.0, huecos=None, talud=.03, sueltas=10, fondo=.07):
    """Pared de piedra seca a lo largo de un contorno. z = alto, o una lista con el de cada tramo. huecos = {tramo: [("p" | "v" | "h", x, z, ancho, alto, {opciones})]},
    con la x desde la punta izquierda del tramo; "h" es un hueco pelado. sueltas = lajas que asoman."""
    n, huecos, t = len(pts), huecos or {}, terna(tono)
    c = V((sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n, 0))
    zs = z if isinstance(z, (list, tuple)) else [z] * n
    desde, manchas = len(m.P), len(m.manchas)
    u = m.r.uniform(0, 4)
    for k in range(n):
        a, b = V((*pts[k], 0)), V((*pts[(k + 1) % n], 0))
        dr, L = (b - a).normalized(), (b - a).length
        hs = huecos.get(k, ())
        m.muro(a, dr, L, zs[k], reg, [h[1:5] for h in hs], tono=t, fondo=fondo, u0=u)
        u += L
        for h in hs:
            if h[0] != "h":
                (C.puerta if h[0] == "p" else C.ventana)(m, a, dr, *h[1:5], **(h[5] if len(h) > 5 else {}))
        for _ in range(max(0, round(sueltas * L / 3.2))):
            x, h_, l = m.r.uniform(.03, L - .03), m.r.uniform(.03, zs[k] - .06), m.r.uniform(.09, .18)
            g = m.r.uniform(.78, 1.12)
            if not any(h[1] - l * .6 < x < h[1] + h[3] + l * .6 for h in hs):
                m.bloque(a + dr * x + ARRIBA * h_, (l, .055, m.r.uniform(.028, .050)), reg, .008, math.atan2(dr.y, dr.x), (0, m.r.uniform(-.04, .04)), tono=por(t, g), jit=.006, sin=("y+",))
    if talud:
        zm = max(zs)

        def corre(p):
            k = 1 - talud * max(0.0, p.z) / zm / max(.2, math.hypot(p.x - c.x, p.y - c.y))
            return V((c.x + (p.x - c.x) * k, c.y + (p.y - c.y) * k, p.z))
        m.P[desde:] = [corre(p) for p in m.P[desde:]]
        m.manchas[manchas:] = [(corre(p), *q) for p, *q in m.manchas[manchas:]]


@pieza
def pirca(m, pts, alto=.13, ancho=.10, tono=1.0):
    """Una pared baja de piedra amontonada, suelta delante de la casa: la de los dibujos grandes."""
    t = terna(tono)
    for a, b in zip(pts, pts[1:]):
        a, b = V((*a, 0)), V((*b, 0))
        L, dr = (b - a).length, (b - a).normalized()
        g, n = math.atan2(dr.y, dr.x), max(1, round(L / (.17 if malla.BAJO else .13)))
        for f in range(2 if malla.BAJO else 3):
            h = alto / (2 if malla.BAJO else 3)
            for i in range(n):
                q, e = L / n * m.r.uniform(.84, 1.02), m.r.uniform(.84, 1.2)
                if f and m.r.random() < .14:
                    continue
                m.bloque(a + dr * (L * (i + .5 + .3 * (f % 2)) / n) + ARRIBA * (h * (f + .5)), (q, ancho * (1 - .16 * f) * m.r.uniform(.85, 1.1), h * 1.04), "lajas" if i % 3 else "piedra", .012,
                         g + m.r.uniform(-.10, .10), (m.r.uniform(-.05, .05), m.r.uniform(-.05, .05)), tono=por(t, e), jit=.010, sin=("z-",))


# ---------- techos ----------
def techo_casco(m, W, D, ze, zr, reg="centeno", tono=1.0, n=3.2, cumbre=.46, arco=.05, panza=.38, esp=.075, visera=(), canto="corte", canto_tono=None, sem=1.0, cy=0.0, cx=0.0, mechas=1.0,
                bulto=.014, hollin=.35, abajo=True):
    """El techo de una casa larga, redondeado en las dos puntas: un casco de barco dado vuelta. W x D de alero a alero, ze el alero y zr la cumbrera.
    n = qué tan cuadrada es la planta (2, un óvalo; 4, casi un rectángulo). cumbre = largo de la cumbrera sobre el del techo. arco = cuánto bajan sus
    puntas. panza = cuánto se hincha. visera = [(ángulo, cuánto, qué tan angosta)]: el alero se levanta encima de una puerta; -90 es el frente.
    Devuelve sobre(ángulo, t, e): el punto de arriba, t de 0 (cumbrera) a 1 (alero), y para dónde mira; angulo(y, lado) y los tamaños."""
    A, B, t0 = W / 2, D / 2, terna(tono)
    Lc = B * cumbre

    def alero(a):
        return A * signo(math.cos(a), 2 / n), B * signo(math.sin(a), 2 / n)

    def sobre(a, t, e=0.0):
        x, y = alero(a)
        q = y / B
        zc = zr - arco * abs(q) ** 2.2
        zb = ze + sum(k * max(0.0, math.cos(a - math.radians(g))) ** f for g, k, f in visera)
        dx, dy = x, y - Lc * q
        R = max(1e-4, math.hypot(dx, dy))
        H = zc - zb
        f, df = (1 - panza) * t + panza * t * t, (1 - panza) + 2 * panza * t
        nn = V((dx / R * H * df / R, dy / R * H * df / R, 1)).normalized()
        p = V((dx * t, Lc * q + dy * t, zc - H * f))
        k = min(1.0, t * 4)
        p += nn * (e + k * bulto * (ruido(p, 3.2, sem) + .5 * ruido(p, 7.5, sem + 2)))
        return p + V((cx, cy, 0)), nn
    na, nt = (26, 4) if malla.BAJO else (56, 8)
    per, ant = [0.0], None
    aa = [math.pi / 2 + 2 * math.pi * i / na for i in range(na + 1)]
    # los puntos, repartidos parejo por el borde y no por el ángulo: si no, las esquinas quedan en punta
    fino = [math.pi / 2 + 2 * math.pi * i / 400 for i in range(401)]
    ac = [0.0]
    for a, b in zip(fino, fino[1:]):
        (xa, ya), (xb, yb) = alero(a), alero(b)
        ac.append(ac[-1] + math.hypot(xb - xa, yb - ya))
    j = 0
    for i in range(na + 1):
        while j < 399 and ac[j + 1] < ac[-1] * i / na:
            j += 1
        f = (ac[-1] * i / na - ac[j]) / max(1e-9, ac[j + 1] - ac[j])
        aa[i] = fino[j] + (fino[j + 1] - fino[j]) * f
    S = math.hypot(A, zr - ze) * 1.04
    al, u0 = min(S, alto_reg(reg) - .02), m.r.uniform(0, 4)
    diente = [m.r.uniform(-1, 1) for _ in range(na)]
    diente.append(diente[0])

    def f(i, j):
        t = j / nt
        p, nn = sobre(aa[i], t + (.030 * diente[i] if j == nt else 0))
        k = (1 + .10 * ruido(p, 3.0, sem + 5)) * (1 - hollin * max(0.0, 1 - t / .22) * .7) * (1 + .10 * t)
        return m.vert(p, nn, uvr(reg, u0 + ac[-1] * i / na, .008 + al * t), por(t0, k))
    ids = [[f(i, j) for j in range(nt + 1)] for i in range(na + 1)]      # en las puntas de la cumbrera los rayos se juntan: la normal sale de la cuenta
    for q, r in zip(ids, ids[1:]):
        for j in range(nt):
            m.tri(q[j], r[j], r[j + 1])
            m.tri(q[j], r[j + 1], q[j + 1])
    tc = terna(canto_tono if canto_tono is not None else tono)
    bajo = []
    for i in range(na + 1):                          # el borde del alero, y la panza de abajo
        p, nn = sobre(aa[i], 1 + .030 * diente[i])
        x, y = alero(aa[i])
        dentro = V((-x, -(y - Lc * y / B), 0)).normalized()
        bajo.append((p, p - nn * esp * .9 + dentro * esp * .25, V((*(sobre(aa[i], .74)[0]).xy, 0)) + ARRIBA * (sobre(aa[i], .74)[0].z - esp * 1.15), -dentro))
    for i in range(na):
        (p, q, r, d), (p2, q2, r2, d2) = bajo[i], bajo[i + 1]
        if canto == "corte":
            m.canto_paja((p, p2), (q, q2), d + d2, m.r.uniform(.88, 1.10), tc, m.r.uniform(.02, 1.4))
        else:
            u, l = m.r.uniform(.02, max(.021, min(1.6, ancho_reg(canto)) - .2)), (p2 - p).length
            v = min(alto_reg(canto) - .01, max(esp, .03))
            m.cara([p, p2, q2, q], [uvr(canto, u, .005), uvr(canto, u + l, .005), uvr(canto, u + l, v), uvr(canto, u, v)], d + d2, [por(tc, 1.08)] * 2 + [por(tc, .62)] * 2)
        if abajo:
            m.cara([q, q2, r2, r], [uvr("tabla", *e) for e in ((.1, .02), (.2, .02), (.2, .16), (.1, .16))], -ARRIBA, (.36, .32, .28))
        if not malla.BAJO and mechas:
            for _ in range(int(2 * mechas + m.r.random())):
                a = p.lerp(p2, m.r.random())
                e = ((d * .5 - ARRIBA) + V((m.r.uniform(-.4, .4), m.r.uniform(-.4, .4), 0))).normalized()
                lat = (p2 - p).normalized() * m.r.uniform(.004, .009)
                w, k = m.r.uniform(0, 4), m.r.uniform(.8, 1.2)
                m.cara([a - lat, a + lat, a + e * m.r.uniform(.025, .060)], [uvr(reg, w, .52), uvr(reg, w + .02, .52), uvr(reg, w + .01, .58)], d + ARRIBA * .3, por(t0, k))

    def angulo(y, lado=1):
        """El rayo que llega al alero a esa altura de Y; lado = 1 el este, -1 el oeste."""
        a = math.asin(max(-1, min(1, signo((y - cy) / B, n / 2))))
        return a if lado > 0 else math.pi - a

    def angulo_x(x, frente=1):
        """Lo mismo, a esa X del alero del frente (o del fondo, con -1)."""
        a = math.acos(max(-1, min(1, signo((x - cx) / A, n / 2))))
        return -a if frente > 0 else a
    def en(x, y):
        """El ángulo y la t que caen en ese punto de la planta."""
        lado, x, y, a, b = (1 if x >= cx else -1), abs(x - cx), y - cy, 0.0, 1.0
        for _ in range(24):
            t = (a + b) / 2
            q = max(-1, min(1, y / (B * (cumbre + (1 - cumbre) * t))))
            if A * (1 - abs(q) ** n) ** (1 / n) * t < x:
                a = t
            else:
                b = t
        return angulo(cy + B * q, lado), t
    return SimpleNamespace(sobre=sobre, en=en, angulo=angulo, angulo_x=angulo_x, A=A, B=B, L=Lc, zr=zr, ze=ze, cx=cx, cy=cy, zc=lambda y: zr - arco * min(1, abs((y - cy) / Lc)) ** 2.2)


def techo_lomo(m, W, D, ze, zr, reg="turba", tono=1.0, bombeo=.07, arco=.05, panza=.34, esp=.08, canto=None, canto_tono=1.0, sem=1.0, cy=0.0, cx=0.0, bulto=.012, forro=None):
    """Dos aguas hinchadas con los hastiales a la vista: los costados con panza y la cumbrera más alta al medio. forro = franja que asoma por debajo del
    borde, como la corteza de abedul abajo de la turba. Devuelve sobre(y, s, e), con s de -1 (oeste) a 1 (este), y perfil(x, y): la altura de abajo."""
    B, t0 = D / 2, terna(tono)
    ancho = lambda y: W / 2 - bombeo * (y / B) ** 2
    alto = lambda y: zr - arco * (y / B) ** 2

    def sobre(y, s, e=0.0):
        y = y - cy
        A, zc = ancho(y), alto(y)
        t = abs(s)
        H = zc - ze
        nn = V((math.copysign(H * ((1 - panza) + 2 * panza * t) / A, s) if s else 0, 0, 1)).normalized()
        p = V((A * s, y, zc - H * ((1 - panza) * t + panza * t * t)))
        p += nn * (e + bulto * (ruido(p, 3.2, sem) + .5 * ruido(p, 7.5, sem + 2)))
        return p + V((cx, cy, 0)), nn
    nu, nt = (4, 4) if malla.BAJO else (12, 7)
    al, u0 = min(math.hypot(W / 2, zr - ze) * 1.05, alto_reg(reg) - .02), m.r.uniform(0, 3)
    canto = canto or reg
    ca = min(alto_reg(canto) - .01, max(esp, .03))
    tc = terna(canto_tono)

    def tapa(a, b, fuera, k=1.0):
        """Un tramo del borde: lo grueso y, abajo, el forro que asoma."""
        g = (b - a).length
        u = m.r.uniform(.02, max(.021, min(1.5, ancho_reg(canto)) - g - .02))
        na, nb = -ARRIBA * esp, -ARRIBA * esp
        m.cara([a, b, b + nb, a + na], [uvr(canto, u, .01), uvr(canto, u + g, .01), uvr(canto, u + g, ca), uvr(canto, u, ca)], fuera, [por(tc, 1.0 * k)] * 2 + [por(tc, .62 * k)] * 2)
        if forro:
            u, h = m.r.uniform(.02, max(.021, ancho_reg(forro) - g - .02)), .042
            o = V(fuera).normalized() * .022
            m.cara([a + na + o + ARRIBA * .012, b + nb + o + ARRIBA * .012, b + nb + o - ARRIBA * h, a + na + o - ARRIBA * h], [uvr(forro, u, .02), uvr(forro, u + g, .02), uvr(forro, u + g, .02 + h * 1.4), uvr(forro, u, .02 + h * 1.4)], fuera, (1.30, 1.26, 1.18))
    for sg in (-1, 1):
        def f(i, j):
            y, t = cy - B + D * i / nu, j / nt
            p, _ = sobre(y, sg * t)
            return p, uvr(reg, u0 + (3 if sg > 0 else 0) + D * i / nu, .008 + al * t), por(t0, (1 + .10 * ruido(p, 3.0, sem + 5)) * (1 - .14 * max(0, 1 - t / .2)))
        m.grilla(f, nu, nt, hacia=lambda p: V((sg * .6, 0, 1)))
        for i in range(nu):
            tapa(sobre(cy - B + D * i / nu, sg)[0], sobre(cy - B + D * (i + 1) / nu, sg)[0], (sg, 0, .1))
        for e in (-1, 1):
            for j in range(nt):
                tapa(sobre(cy + e * B, sg * j / nt)[0], sobre(cy + e * B, sg * (j + 1) / nt)[0], (0, e, .1), 1.0)

        def g(i, j):
            p, nn = sobre(cy - B + D * i / 2, sg * j / 2)
            return p - ARRIBA * (esp + .004), uvr("tabla", .1 + .5 * i, .02 + .2 * j), (.36, .32, .28)
        m.grilla(g, 2, 2, hacia=-ARRIBA)
    return SimpleNamespace(sobre=sobre, zr=zr, ze=ze, A=W / 2, B=B, cx=cx, cy=cy, zc=lambda y: alto(y - cy), perfil=lambda x, y: sobre(y, max(-1, min(1, (x - cx) / ancho(y - cy))))[0].z - esp)


# ---------- sogas y piedras ----------
@pieza
def soga(m, puntos, r=.017, reg="cuerda", tono=SOGA, caras=5):
    """Una soga apoyada sobre algo. puntos = [(punto, para dónde es arriba)]."""
    if malla.BAJO:
        caras = 2
    caras_, L = caras, [0.0]
    for (a, _), (b, _) in zip(puntos, puntos[1:]):
        L.append(L[-1] + (b - a).length)
    al = alto_reg(reg) - .02
    esc = min(1.0, (ancho_reg(reg) - .05) / L[-1])
    u0, t = m.r.uniform(.01, max(.011, ancho_reg(reg) - L[-1] * esc - .02)), por(tono, m.r.uniform(.88, 1.12))

    def f(i, j):
        p, nn = puntos[i]
        d = (puntos[min(i + 1, len(puntos) - 1)][0] - puntos[max(i - 1, 0)][0]).normalized()
        lat = d.cross(nn).normalized()
        a = math.pi * (1.10 * j / caras_ - .05)
        return p + lat * (math.cos(a) * r) + nn * (math.sin(a) * r * 1.25), uvr(reg, u0 + L[i] * esc, .01 + min(al, .10) * j / caras_), por(t, (.80 + .30 * math.sin(a)) * (1 + .14 * math.sin(i * 2.6 + j)))
    m.grilla(f, len(puntos) - 1, caras_, hacia=lambda p: ARRIBA)


def camino(T, pasos, largo=None):
    """Los puntos de una soga sobre un techo_casco: pasos = [(ángulo, t)], unidos derecho."""
    k = 2 if malla.BAJO else 5
    q = []
    for (a, t), (b, s) in zip(pasos, pasos[1:]):
        q += [T.sobre(a + (b - a) * i / k, t + (s - t) * i / k, .002) for i in range(k)]
    return q + [T.sobre(*pasos[-1], .002)]


@pieza
def piedra(m, p, r=.05, tono=BLANCA):
    """El peso de la soga: un canto rodado claro, atado."""
    e, g = r * m.r.uniform(.88, 1.12), m.r.uniform(0, 6)
    m.torno(V(p) - ARRIBA * e * .8, [(e * .30, 0), (e, e * .50), (e * 1.02, e * 1.0), (e * .35, e * 1.62), (.001, e * 1.70)], 8, "piedra", por(tono, m.r.uniform(.90, 1.06)), fase=g)
    if not malla.BAJO:
        m.torno(V(p) - ARRIBA * r * .2, [(r * .95, 0), (r * 1.12, r * .12), (r * .95, r * .24)], 8, "cuerda", SOGA)


def cruza(m, T, y0, y1=None, y2=None, r=.017, reg="cuerda", tono=SOGA, peso=.050, cuelga=.05):
    """Una soga que cruza el techo de lado a lado por encima de la cumbrera, con una piedra en cada punta. y0 en el alero del este, y1 en la cumbrera y
    y2 en el alero del oeste."""
    y1, y2, k = y0 if y1 is None else y1, y0 if y2 is None else y2, 4 if malla.BAJO else 7
    for lado, y in ((1, y0), (-1, y2)):
        a = V((T.sobre(T.angulo(y, lado), 1.0)[0].x, y, 0))        # derecha, mirada desde arriba: así queda una soga tirante
        q = [T.sobre(*T.en(*a.lerp(V((T.cx + lado * .012, y1, 0)), i / k).xy), .002) for i in range(k + 1)]
        p, nn = q[0]
        fuera = V((nn.x, nn.y, 0)).normalized()
        if cuelga:
            q.insert(0, (p + fuera * .012 - ARRIBA * cuelga, fuera))
        soga(m, q, r, reg, tono)
        if peso:
            piedra(m, q[0][0] + fuera * .012 - ARRIBA * peso * .55, peso)


def baja_punta(m, T, x, frente=1, r=.017, reg="cuerda", tono=SOGA, peso=.050, cuelga=.05):
    """Una soga que baja de la punta de la cumbrera por el faldón del frente (o del fondo), con su piedra."""
    q = camino(T, [(T.angulo_x(x, frente), 1.0), (T.angulo_x(x, frente), .05)])
    p, nn = q[0]
    fuera = V((nn.x, nn.y, 0)).normalized()
    q.insert(0, (p + fuera * .012 - ARRIBA * cuelga, fuera))
    soga(m, q, r, reg, tono)
    if peso:
        piedra(m, q[0][0] + fuera * .012 - ARRIBA * peso * .55, peso)


def por_la_cumbrera(m, T, r=.020, reg="cuerda", tono=SOGA, desde=-1.0, hasta=1.0):
    k = 3 if malla.BAJO else 8
    ys = [T.cy + T.L * (desde + (hasta - desde) * i / k) for i in range(k + 1)]
    punta = lambda a: T.sobre(math.radians(a), .16, .002)
    soga(m, [punta(-90), *((V((T.cx, y, T.zc(y) + .006)), ARRIBA) for y in ys), punta(90)], r, reg, tono)


# ---------- lo que va arriba del techo ----------
@pieza
def cruces(m, T, ys, t=.40, sobra=.13, r=.017, tono=PALO):
    """Pares de palos pelados a caballo de la cumbrera, que la aprietan: son las puntas blancas de los dibujos."""
    for y in ys:
        dy = m.r.uniform(-.02, .02)
        for sg in (1, -1):
            q = V((T.cx, y + sg * .014, T.zc(y) + .030))
            if hasattr(T, "angulo"):
                p, nn = T.sobre(T.angulo(T.cy + (y + dy - T.cy) / T.L * T.B * .94, sg), t, .018)
            else:
                p, nn = T.sobre(y + dy, sg * t, .018)
            e = (q - p).normalized()
            z = q + e * sobra * m.r.uniform(.85, 1.15)
            m.tubo(p - e * .02, z, r * .85, r * 1.05, 6, reg="tablon", tono=por(tono, m.r.uniform(.90, 1.10)), caps=(False, True), punta=0 if malla.BAJO else .02)


@pieza
def salida_de_humo(m, T, y, w=.13, d=.15, alto=.028, tapa=True, tono=(.80, .66, .54)):
    """El agujero del humo en la cumbrera, con su marco y la tabla que lo tapa cuando llueve. No hay chimeneas: el fuego va en el medio del piso."""
    z = T.zc(y) + .004
    c = V((T.cx, y, z))
    for sg in (-1, 1):
        m.viga(c + V((sg * w / 2, -d / 2 - .02, alto * .3)), c + V((sg * w / 2, d / 2 + .02, alto * .3)), .034, alto * 1.7, tono=por(tono, m.r.uniform(.9, 1.1)))
        m.viga(c + V((-w / 2, sg * d / 2, alto * .5)), c + V((w / 2, sg * d / 2, alto * .5)), .034, alto * 1.5, tono=por(tono, m.r.uniform(.9, 1.1)))
    m.cara([c + V((x * w / 2, q * d / 2, alto * .75)) for x, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("hueco", .1, .05)] * 4, ARRIBA, (.7, .7, .7))
    if tapa:
        m.viga(c + V((-.01, d * .46, alto * 1.2)), c + V((.01, d * .92, alto * 1.2 + d * .42)), w * 1.05, .018, arriba=V((0, -.7, 1)), reg="tabla", bisel=.1, tono=por(tono, 1.2))
        if not malla.BAJO:
            m.tubo(c + V((w * .3, d * .4, alto)), c + V((w * .3, d * .72, alto + d * .24)), .007, n=4, tono=1.0)
    m.mancha((c.x, c.y, z + alto), "hollin", .13, 0, .85)


@pieza
def tragaluz(m, T, a, t=.62, w=.15, h=.14, tono=ROBLE):
    """La ventana del techo: un marco con una tripa estirada, gris. Es el cuadrado gris de los dibujos."""
    c, nn = T.sobre(a, t, .016)
    b = (T.sobre(a, t - .06)[0] - T.sobre(a, t + .06)[0]).normalized()
    l = b.cross(nn).normalized()
    p = lambda x, z, e=0.0: c + l * (x * w / 2) + b * (z * h / 2) + nn * e
    m.cara([p(-1, -1), p(1, -1), p(1, 1), p(-1, 1)], [uvr("lienzo", .05 + .1 * q, .05 + .1 * e) for q, e in ((0, 0), (1, 0), (1, 1), (0, 1))], nn, (.52, .56, .60))
    for s in (-1, 1):
        m.viga(p(s, -1.15), p(s, 1.15), .026, .034, arriba=nn, tono=por(tono, m.r.uniform(.9, 1.1)), caps=False)
        m.viga(p(-1.15, s), p(1.15, s), .026, .036, arriba=nn, tono=por(tono, m.r.uniform(.9, 1.1)), caps=False)
    if not malla.BAJO:
        m.viga(p(0, -1), p(0, 1), .010, .014, arriba=nn, tono=.8, caps=False)


# ---------- maderas ----------
@pieza
def cabeza(m, p, d, lat, s=.07, grueso=.034, tono=PALO):
    """La punta de una tabla del hastial, tallada como cabeza de animal: las de los postes de las camas y las tiendas del barco de Oseberg. d = para dónde
    sigue la tabla; lat = para dónde mira la cara ancha."""
    p, d, n = V(p), V(d).normalized(), V(lat).normalized()
    b = n.cross(d)
    b = b if b.z > 0 else -b
    perfil = [((-.2, -.42), (-.2, .46)), ((.7, -.42), (.7, .50)), ((1.35, -.34), (1.20, .74)), ((1.80, -.55), (1.75, .62)), ((2.35, -1.15), (2.65, -.20)), ((2.55, -1.45), (3.0, -.85))]
    if malla.BAJO:
        perfil = [perfil[k] for k in (0, 2, 4, 5)]
    q = [[p + d * (u * s) + b * (v * s) for u, v in par] for par in perfil]
    t = terna(tono)
    for (a0, a1), (b0, b1) in zip(q, q[1:]):
        for sg in (1, -1):
            o = n * sg * grueso / 2
            m.cara([a0 + o, b0 + o, b1 + o, a1 + o], [uvr("tablon", *e) for e in ((.1, .03), (.2, .03), (.2, .10), (.1, .10))], n * sg, por(t, 1.0))
        for e0, e1, sg in ((a1, b1, 1), (a0, b0, -1)):
            m.cara([e0 + n * grueso / 2, e1 + n * grueso / 2, e1 - n * grueso / 2, e0 - n * grueso / 2], [uvr("tablon", *e) for e in ((.3, .03), (.4, .03), (.4, .06), (.3, .06))], b * sg, por(t, 1.15 if sg > 0 else .7))
    a, z = q[-1]
    m.cara([a + n * grueso / 2, z + n * grueso / 2, z - n * grueso / 2, a - n * grueso / 2], [uvr("testa", .1, .1)] * 4, d, t)


def tijeras(m, y, W, ze, zr, frente=-1, x=0.0, sobra=.15, ancho=.075, tono=PALO, tallada=True, con_cabeza=True, s=.062):
    """Las dos tablas del hastial, que se cruzan arriba y siguen de largo."""
    for sg in (-1, 1):
        a, c = V((x + sg * W / 2, y + frente * (.012 if sg > 0 else .037), ze)), V((x, y + frente * (.012 if sg > 0 else .037), zr))
        d = (c - a).normalized()
        fin = c + d * sobra
        m.viga(a - d * .02, fin, .022, ancho, arriba=V((0, 0, 1)), reg="talla" if tallada else "viga", bisel=0, tono=por(tono, m.r.uniform(.92, 1.06)))
        if con_cabeza:
            cabeza(m, fin, d, (0, 1, 0), s, .026, tono)


@pieza
def pared_de_duelas(m, o, d, L, z0, z1, huecos=(), tono=BREA, postes=True, ancho=.075):
    """Pared de tablones parados, embreados, entre postes redondos: la de las casas de Trelleborg y Fyrkat. huecos como en casas.pared, con z desde z0."""
    import obra as O
    O.pared_tablas(m, o, d, L, z0, z1, [(h[1], z0 + h[2], h[3], h[4]) for h in huecos], ancho, tono, desparejo=0, fondo=True)
    n = d.cross(ARRIBA)
    for z in (z0 + .035, z1 - .03):
        O.travesano(m, o, d, -.01, L + .01, z, .05, .030, tono=por(tono, 1.35))
    if postes:
        for x in (0, L):
            m.tubo(o + d * x + ARRIBA * (z0 - .02), o + d * x + ARRIBA * (z1 + .02), .034, .030, 8, tono=por(tono, 1.5), caps=(False, False))
    for h in huecos:
        (C.puerta if h[0] == "p" else C.ventana)(m, o + n * .012, d, h[1], z0 + h[2], h[3], h[4], **(h[5] if len(h) > 5 else {}))


# ---------- escudos ----------
@pieza
def rodela(m, c, n, r=.09, tono=1.0):
    """El escudo redondo de los dibujos: el borde ancho y claro, el campo del color del reino, y el umbo de hierro."""
    n, c = V(n).normalized(), V(c)
    a = ARRIBA.cross(n).normalized()
    b = n.cross(a)
    k, rt, g = 9 if malla.BAJO else 16, REG["rodela"][2] / PX / 2, m.r.uniform(0, 6.28)
    anillos = [(0, .20), (1, .04)] if malla.BAJO else [(0, .22), (.55, .17), (1, .04)]
    an = [2 * math.pi * i / k for i in range(k)]
    f = lambda q, z, i: c + (a * math.cos(an[i % k]) + b * math.sin(an[i % k])) * (r * q) + n * (r * z)
    uv = lambda q, i: uvr("rodela", rt + .95 * rt * q * math.cos(an[i % k] + g), rt - .95 * rt * q * math.sin(an[i % k] + g))
    nn = lambda q, i: (n + (a * math.cos(an[i % k]) + b * math.sin(an[i % k])) * (.35 * q)).normalized()
    t = terna(tono)
    for (q0, z0), (q1, z1) in zip(anillos, anillos[1:]):
        for i in range(k):
            p = [(q0, z0, i), (q1, z1, i), (q1, z1, i + 1)] + ([(q0, z0, i + 1)] if q0 else [])
            m.cara([f(*e) for e in p], [uv(e[0], e[2]) for e in p], n, t, normales=[nn(e[0], e[2]) for e in p])
    for i in range(k):
        m.cara([f(1, .04, i), f(1, .04, i + 1), f(1, -.10, i + 1), f(1, -.10, i)], [uvr("lienzo", .05, .05)] * 4, f(1, 0, i) + f(1, 0, i + 1) - c * 2, (1.0, .84, .62))
    R = Matrix((a, b, n)).transposed()
    m.torno(c + n * r * .16, [(r * .26, 0), (r * .22, r * .14), (r * .02, r * .22)], 8, "hierro", 1.35, giro=R)


def escudos_en_el_alero(m, T, ys, lado=1, r=.085, baja=.02):
    """La fila de escudos que cuelga del borde del techo, como en la sede."""
    for y in ys:
        p, nn = T.sobre(T.angulo(y, lado), 1.0)
        fuera = V((nn.x, nn.y, 0)).normalized()
        rodela(m, p + fuera * .035 - ARRIBA * baja, fuera + ARRIBA * .42, r)


# ---------- el bote ----------
def casco(m, L, W, zb, alto, tracas=6, tono=(1.0, .95, .90), arriba=True, afina=2.4, quilla=ROBLE, roda=.0, caida=2.6, remiendos=()):
    """Un bote de tablas montadas una sobre otra, a lo largo de Y. arriba = dado vuelta, con la quilla arriba, de techo; si no, derecho. zb = la borda; alto = de la
    borda a la quilla. roda = cuánto sigue la punta más allá de la borda."""
    sg = 1 if arriba else -1
    nu = 6 if malla.BAJO else 14
    if malla.BAJO:
        tracas = max(3, tracas - 2)
    ancho = lambda q: W / 2 * max(.02, 1 - abs(q) ** afina)
    zq = lambda q: zb + sg * alto * (1 - (abs(q) ** caida) * (.93 if roda == 0 else 1.0)) + (0 if arriba else 0)
    borda = lambda q: zb + (0 if arriba else alto * .75 * abs(q) ** 2.4)

    def sec(q, p, e=0.0):
        """p de 0 (quilla) a 1 (borda)."""
        w, z0, z1 = ancho(q), zq(q) if arriba else min(zq(q) + alto * .75 * abs(q) ** 2.4, borda(q) - .004), borda(q)
        x = w * math.sin(math.pi / 2 * p) ** .82
        z = z1 + (z0 - z1) * math.cos(math.pi / 2 * p) ** .86 if p < 1 else z1
        return V((x + e * math.sin(math.pi / 2 * p), q * L / 2, z + sg * e * math.cos(math.pi / 2 * p)))
    t0 = terna(tono)
    for s in (-1, 1):
        for k in range(tracas):
            p0, p1 = k / tracas, (k + 1) / tracas
            u, fila, tt = m.r.uniform(.05, max(.06, ancho_reg("tablon") - L - .05)), m.r.randrange(4), por(t0, m.r.uniform(.84, 1.12))
            if (s, k) in remiendos:
                tt = por(t0, 1.35)
            esp = .016

            def f(i, j, s=s, p0=p0, p1=p1, u=u, fila=fila, tt=tt):
                q = -1 + 2 * i / nu
                p = sec(q, p0 + (p1 - p0) * j, esp if j else .002)
                p.x *= s
                return p, uvr("tablon", u + L * i / nu, (fila + .06 + .86 * j) * 64 / PX), por(tt, (.86 if j == 0 else 1.06) * (1 + .06 * ruido(p, 6, k)))
            m.grilla(f, nu, 1, hacia=lambda p: V((p[0] * 1.0, 0, sg * .15 + (p[2] - zb) * .9)))
            if not arriba:                   # derecho, también se ve por adentro
                m.grilla(lambda i, j: (f(i, j)[0] - V((s * .006, 0, 0)), f(i, j)[1], por(f(i, j)[2], .72)), nu, 1, hacia=lambda p: V((-p[0], 0, .2)))
            for i in range(nu):              # el canto de la tabla, que hace la raya de sombra
                a, b = f(i, 1)[0], f(i + 1, 1)[0]
                c = -ARRIBA * sg * .012 - V((s * .010, 0, 0))
                m.cara([a, b, b + c, a + c], [uvr("tablon", .1, .02), uvr("tablon", .2, .02), uvr("tablon", .2, .03), uvr("tablon", .1, .03)], V((s * .3, 0, -sg)), por(tt, .34))
    pts = [V((0, q * L / 2, (sec(q, 0).z) + sg * .010)) for q in [-1 + 2 * i / nu for i in range(nu + 1)]]
    for a, b in zip(pts, pts[1:]):
        m.viga(a, b + (b - a) * .02, .030, .046, tono=por(quilla, m.r.uniform(.92, 1.08)), caps=False)
    if roda:
        for e in (0, -1):
            a, y = pts[e], -1 if e == 0 else 1
            c = a + V((0, y * roda * .55, (-1 if arriba else 1) * roda))
            m.viga(a, c, .030, .050, arriba=V((0, y, .4)), tono=quilla, afinar=.7)
    return sec
