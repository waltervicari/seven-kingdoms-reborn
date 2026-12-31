"""Doink (GREMJERM): un racimo de nueve huevos parados, de alturas distintas, adentro de un cerco de leños cortos. Los de adelante, de barro puesto a dedo, escama sobre
escama, con la punta agujereada y una puerta de arco; los del fondo, lisos y pardos, y uno partido que muestra la cáscara blanca.

Los lugares y las alturas salen del dibujo del mapa; las escamas, las puertas y los leños, de la lámina de la enciclopedia. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import guaridas1_piezas as G  # noqa: E402
import guarida_gremjerm_obra  # noqa: E402
import malla  # noqa: E402
from guaridas1_piezas import ARRIBA, Malla, Matrix, V, lugar, mezcla, pieza, por, ruido, suave, uvr  # noqa: E402

BARRO, CREMA, PARDO, HONDO = (.66, .46, .31), (1.90, 1.66, 1.36), (.26, .135, .075), (.26, .19, .14)
# (x, z, radio, alto, piel, hacia dónde mira la puerta en grados —el sur es -90—, o None)
HUEVOS = [(.02, -.02, .60, 2.78, "escamas", -92), (-.84, -.30, .31, 1.92, "escamas", None), (.96, -.36, .42, 2.36, "liso", None), (1.42, .22, .47, 1.56, "roto", None),
          (-1.10, .46, .43, 1.12, "escamas", -118), (-.42, 1.02, .46, 1.56, "escamas", -98), (.95, .56, .45, 1.60, "liso", None), (.66, 1.22, .42, 1.14, "escamas", -78), (-1.42, -.30, .24, .92, "liso", None)]


def perfil(r, h):
    """Un huevo parado, con la punta para arriba y apenas metido en la tierra."""
    q = []
    for k in range(11):
        g = math.radians(-46 + 136 * k / 10)
        q.append((r * max(0.0, math.cos(g)) ** .94, h * (.36 + math.sin(g) * (.64 if g > 0 else .52))))
    q[-1] = (.0, h)
    return q


@pieza
def escamas(m, f, r, h, sem, puerta):
    """El barro puesto a dedo: cada escama es una lengua que se levanta abajo, en hiladas que se traban."""
    filas = max(5, round(h / .115))
    for i in range(filas):
        s = 1 - (i + .6) / (filas + .8)                       # de la punta para abajo
        radio = (f(s, 0) - f(s, .5)).length / 2
        n = max(5, round(2 * math.pi * radio / .135))
        for j in range(n):
            t = (j + .5 * (i % 2) + m.r.uniform(-.16, .16)) / n
            t %= 1
            dt, ds = .66 / n * m.r.uniform(.9, 1.25), 1.05 / filas * m.r.uniform(.8, 1.25)
            falta = m.r.random() < .05
            k0, alza = m.r.uniform(.80, 1.20), m.r.uniform(.012, .030)
            c = f(s, t)
            eje = f(.45, 0).lerp(f(.45, .5), .5)
            fuera = V((c.x - eje.x, c.y - eje.y, 0)).normalized()
            if falta or (puerta is not None and c.z < min(.60, h * .36) + .10 and fuera.dot(V((math.cos(puerta), math.sin(puerta), 0))) > .72):
                continue
            q = 3 if malla.BAJO else 4
            clara = suave(-.10, .62, (c.z / h - .42) + .55 * ruido(c, 2.2, sem))
            base = por(mezcla(BARRO, CREMA, clara), k0)
            u0, v0 = m.r.uniform(.13, 1.15), m.r.uniform(.015, .14)
            ids = []
            for a in range(q + 1):
                x = 2 * a / q - 1
                fila = []
                for b in range(3 if not malla.BAJO else 2):
                    y = b / (2 if not malla.BAJO else 1)
                    borde = math.sqrt(1 - .82 * x * x)
                    ss = min(.985, s + ds * .55 - ds * 1.25 * y * borde)
                    tt = t + dt * x * (.72 + .30 * y)
                    p = f(max(ss, .0), tt)
                    nn = V((p.x - eje.x, p.y - eje.y, .25 * r)).normalized()
                    e = alza * (y ** 1.4) * (1 - .35 * x * x) + .004
                    fila.append(m.vert(p + nn * e, (nn + ARRIBA * .30 * y + V((-nn.y, nn.x, 0)) * x * .45).normalized(), uvr("dedos", u0 + .10 * x, v0 + .12 * y), por(base, (.70, 1.0, 1.12)[b if not malla.BAJO else 2 * b])))
                ids.append(fila)
            for a in range(q):
                for b in range(len(ids[0]) - 1):
                    m.tri(ids[a][b], ids[a + 1][b], ids[a + 1][b + 1])
                    m.tri(ids[a][b], ids[a + 1][b + 1], ids[a][b + 1])


@pieza
def huevo(m, q, sem):
    x, z, r, h, piel_, puerta = q
    c = lugar(x, z)
    P = perfil(r, h)
    tuerce = V((m.r.gauss(0, .045), m.r.gauss(0, .045), 0))
    hondo = .03 if piel_ == "escamas" else .022

    def relieve(a, s, p):
        g = math.radians(a)
        d = V((math.cos(g), math.sin(g), s * 2.2))
        return r * (.10 * ruido(d, 1.0, sem) + .035 * ruido(d, 3.6, sem + 2)) + hondo * .5 * ruido(d, 9.0, sem + 5)

    def tono(p, n, s, t):
        y = p.z / h
        k = .75 * ruido(p, 2.4, sem) + .45 * ruido(p, 7, sem + 1)
        if piel_ == "escamas":
            return por(mezcla(HONDO, BARRO, suave(.0, .9, y + .4 * k)), .92)
        cc = mezcla(PARDO, (.66, .40, .235), suave(.10, 1.05, y + .5 * k + .25 * n.x))
        return por(mezcla(por(cc, .55), cc, suave(.0, .30, y + .1 * k)), 1.0)
    base = Matrix.Rotation(tuerce.x, 3, 'X') @ Matrix.Rotation(tuerce.y, 3, 'Y')
    if piel_ == "roto":
        roto(m, c, P, relieve, tono, base, r, h)
        return
    f = G.bulbo(m, c, P, 16, 26, "dedos" if piel_ == "escamas" else "hueso", tono, relieve, base, minimo=(6, 9), escala=1.0 if piel_ == "escamas" else .55, gajos=(max(2, round(h / .46)), max(4, round(r * 13))))
    pt = f(1, 0)
    if piel_ == "escamas":
        escamas(m, f, r, h, sem, math.radians(puerta) if puerta is not None else None)
        # la punta, agujereada: un labio de barro y el pozo negro
        G.bulbo(m, pt - V((0, 0, .075)), [(r * .26, -.02), (r * .30, .045), (r * .25, .100), (r * .15, .098), (r * .12, .060)], 6, 11, "dedos", por(CREMA, .85), base=base, medio=pt - V((0, 0, .1)))
        m.cara([pt + V((math.cos(k * math.pi / 4) * r * .16, math.sin(k * math.pi / 4) * r * .16, .010)) for k in range(8)], [uvr("hueco", .1, .1)] * 8, ARRIBA)
    if puerta is not None:
        boca(m, f, c, r, math.radians(puerta), min(.60, h * .36))


@pieza
def boca(m, f, c, r, g, alto):
    """La puerta: un arco negro con el labio de barro grueso."""
    d, l = V((math.cos(g), math.sin(g), 0)), V((-math.sin(g), math.cos(g), 0))
    w = alto * .43
    eje = c
    def afuera(y):                                 # dónde está la piel a esa altura, para ese lado
        s = min(range(41), key=lambda k: abs(f(k / 40, 0).z - y)) / 40
        q = f(s, (g / (2 * math.pi)) % 1)
        return max((q - eje).dot(d), .05)
    arco = [(-w, .0), (-w, alto * .55), (-w * .72, alto * .84), (0, alto), (w * .72, alto * .84), (w, alto * .55), (w, .0)]
    p = [eje + d * (afuera(y) + .035) + l * x + ARRIBA * y for x, y in arco]
    m.cara(p, [uvr("hueco", .1, .1)] * len(p), d, (.6, .5, .5))
    G.cuerno(m, [eje + d * (afuera(max(y, 0)) + .03) + l * x * 1.12 + ARRIBA * (y * 1.06 - (.04 if y == 0 else 0)) for x, y in arco], [.052, .050, .046, .054, .046, .050, .052], 14, 7, "dedos",
             lambda p, n, s, t: por(CREMA, .72 + .35 * suave(.0, alto, p.z)), relieve=lambda a, s: .010 * math.sin(s * 44 + a * .03), lejos=.55, minimo=(6, 4))
    for k in range(3):                              # el umbral, pisado
        G.piedra(m, eje + d * (afuera(.05) + .10 + .05 * k) + l * m.r.uniform(-.5, .5) * w + ARRIBA * .008, (.07, .05, .022), None, "roca", por(BARRO, .8), n=2, nl=1)


@pieza
def roto(m, c, P, relieve, tono, base, r, h):
    """El partido: le falta un gajo del lado de la cámara, y por el borde quebrado se ve la cáscara blanca y el hueco."""
    quiebre = [.50, .36, .56, .40, .62, .34, .48, .66, .52, .70, .46, .60]
    def borde(t):                                   # hasta qué altura llega la cáscara, según el ángulo: alta atrás, baja y en dientes hacia la cámara
        g = 2 * math.pi * t
        frente = max(0.0, math.cos(g - math.radians(-122)))
        k = t * 24
        i = int(k) % len(quiebre)
        d = quiebre[i] + (quiebre[(i + 1) % len(quiebre)] - quiebre[i]) * (k % 1)
        return 1.0 - suave(.12, .72, frente) * (1.0 - d * .95)
    trozos = {}                                     # la cara de afuera, la de adentro y el canto se quiebran juntos
    forma = lambda e: (lambda s, t: c + base @ _punto(P, relieve, s * borde(t), t, e))
    G.piel(m, forma(0), 12, 30, "hueso", h * 1.2, 2 * math.pi * r * .8, tono, medio=c + V((0, 0, h * .4)), minimo=(5, 12), gajos=(3, 6), junta=trozos)
    G.piel(m, forma(-.045), 9, 30, "hueso", h * 1.2, 2 * math.pi * r * .4, lambda p, n, s, t: por((1.7, 1.62, 1.48), .45 + .60 * suave(.0, .55, p.z / h)), adentro=True, medio=c + V((0, 0, h * .4)), minimo=(4, 12), gajos=(3, 6), junta=trozos)
    canto = {}
    G.piel(m, lambda s, t: c + base @ _punto(P, relieve, borde(t), t, -.045 * s), 1, 30, "hueso", .06, 2 * math.pi * r * .5, (1.8, 1.76, 1.68), medio=c + V((0, 0, h * .2)), minimo=(1, 12), gajos=(1, 6), junta=canto)
    for (_, q), tris in canto.items():                 # el borde quebrado, con la hilada de arriba
        trozos.setdefault((2, q), []).extend(tris)
    G.cascaras(m, trozos)
    for k in range(5):                              # pedazos de cáscara al pie
        a = math.radians(-160 + 26 * k)
        p = c + V((math.cos(a), math.sin(a), 0)) * (r + .10 + .08 * m.r.random()) + V((0, 0, .03))
        d, l = V((math.cos(a), math.sin(a), .5)).normalized(), V((-math.sin(a), math.cos(a), 0))
        s_ = m.r.uniform(.05, .10)
        m.cara([p - l * s_, p + d * s_ * .9, p + l * s_ * .8, p - d * s_ * .5], [uvr("hueso", .2, .1), uvr("hueso", .25, .1), uvr("hueso", .25, .15), uvr("hueso", .2, .15)], ARRIBA, (1.8, 1.76, 1.68))


def _punto(P, relieve, s, t, e):
    rr, z = G.curva(s, P)
    a = 2 * math.pi * t
    rr = max(rr, 0)
    k = max(rr + (relieve(math.degrees(a) % 360, s, None) if rr > .02 else 0) + e, 0)
    return V((k * math.cos(a), k * math.sin(a), z + (e if s > .9 else 0)))


@pieza
def cerco(m):
    """Los leños cortos que rodean el racimo: acostados punta con punta, algunos encimados."""
    linea = [(-1.80, -.42), (-1.92, .10), (-1.86, .60), (-1.60, 1.02), (-1.22, 1.32), (-.78, 1.58), (-.28, 1.72), (.24, 1.78), (.76, 1.80), (1.22, 1.60), (1.58, 1.26), (1.80, .84), (1.92, .42), (1.94, -.02), (1.84, -.44)]
    for i, ((xa, za), (xb, zb)) in enumerate(zip(linea, linea[1:])):
        a, b = V(lugar(xa, za)), V(lugar(xb, zb))
        d = (b - a)
        L = d.length
        d.normalize()
        l = V((-d.y, d.x, 0))
        if i == 5:                                            # la entrada
            continue
        cuantos = 2 if L > .42 else 1
        bajo = i in (3, 7, 8)                                # delante de las puertas, uno solo y más fino
        for k in range(cuantos):
            r = m.r.uniform(.120, .160) * (.66 if bajo else 1)
            c = a.lerp(b, (k + .5) / cuantos) + l * m.r.uniform(-.05, .05)
            tronco(m, c + ARRIBA * r * .86, (d + l * m.r.gauss(0, .16)).normalized(), L / cuantos * m.r.uniform(.84, .98), r)
        if m.r.random() < .85 and not bajo:         # otro encima
            r = m.r.uniform(.095, .125)
            c = a.lerp(b, m.r.uniform(.3, .9))
            tronco(m, c + ARRIBA * (r + .23), (d + l * m.r.gauss(0, .22) + ARRIBA * m.r.gauss(0, .05)).normalized(), m.r.uniform(.24, .36), r)


def tronco(m, c, d, L, r):
    """Un leño cortado: la corteza con nudos y las dos caras con sus anillos."""
    t = por(m.r.choice(((1.00, .74, .56), (1.22, .96, .74), (.78, .58, .46), (1.05, .86, .70))), m.r.uniform(.85, 1.15))
    fase = m.r.uniform(0, 9)
    G.cuerno(m, [c - d * L / 2, c - d * L * .1, c + d * L * .15, c + d * L / 2], [r, r * .94, r * .97, r * 1.02], 4, 10, "viga", t, relieve=lambda a, s: r * .07 * math.sin(math.radians(a) * 3 + fase + 5 * s), lejos=.5, minimo=(1, 6))
    a = d.orthogonal().normalized()
    b = d.cross(a)
    rt = G.ancho_reg("testa") / 2
    for sg in (-1, 1):
        n = 6 if malla.BAJO else 10
        q = [(math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n)) for k in range(n)]
        m.cara([c + d * sg * L / 2 + (a * x + b * y) * r * 1.0 for x, y in q], [uvr("testa", rt + rt * .92 * x, rt + rt * .92 * y) for x, y in q], d * sg, por((1.30, 1.10, .86), m.r.uniform(.85, 1.1)))


@pieza
def suelo_de_barro(m):
    G.cascotes(m, [(-.30, 1.52), (.20, 1.46), (-.86, 1.28), (.05, .72), (1.30, .98), (-1.52, .74), (.26, 1.58), (-.50, 1.66), (-.62, 1.50), (-.40, 1.86), (1.10, 1.38), (-.10, 1.60), (-1.98, -.10), (1.98, .66), (.98, 1.86), (-.58, 1.84)], [BARRO, por(CREMA, .8)], "roca", (.035, .08))


def armar():
    m = Malla(1330)
    van = G.Cuenta(m)
    for i, q in enumerate(HUEVOS):
        huevo(m, q, 5.3 * i + 1); van(f"huevo {i + 1}")
    cerco(m); van("cerco")
    suelo_de_barro(m); van("pie")
    G.cerrar(m, 34, .010, .6)
    van.decir()
    return {"doink": m}


if __name__ == "__main__":
    G.sacar("gremjerm", armar, 34, guarida_gremjerm_obra, sys.modules[__name__])
    G.escena("gremjerm", 1.6, [lugar(.02, .1, 2.6), lugar(-.42, 1.1, 1.5), lugar(1.42, .3, .9)])
