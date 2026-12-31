"""La guarida de los Wyrm, 4 x 4: la gran serpiente de escamas de oro y cobre, enroscada alrededor de un pozo negro (FIREKIN).

La postura y los lugares salen del dibujo del mapa: la vuelta de afuera medio enterrada, la de adentro, el cuello que se para por la derecha y la cabeza larga que
mira al sudeste y hacia abajo, con su cuerno para atrás; las viborillas que asoman del suelo alrededor y la boquita encendida adelante. El carácter, de la
lámina: escamas como mosaico, lomo quemado, panza de oro, ojos verdes sin pupila y tallos verdes con espinas entre las vueltas.
S(este, sur, alto), como en la ficha. Semillas 1320 a 1329. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from guaridas_formas import ARRIBA, S, V, Camino, cuerpo, curva, malla, manto, medir, mez, pastos, pieza, por, ruido, suave, uvr  # noqa: E402  (primero: pone las carpetas)
import obra as O  # noqa: E402
import taller  # noqa: E402
from malla import Malla  # noqa: E402
from mina import cascote  # noqa: E402

CX, CZ = .0, .36
ORO, COBRE, QUEMADO, CENIZA = (1.22, .68, .13), (.86, .285, .055), (.115, .055, .035), (.34, .30, .29)
VERDE = (.62, 1.98, .22)


def _enrosca():
    """De la cola, que se afina adelante a la derecha, a la base del cuello: dos vueltas y un tercio."""
    q = []
    for i in range(26):
        g = -660 + 30 * i                                    # grados: 0 al sur, 90 al este
        a = math.radians(g)
        vuelta = (g + 660) / 360
        R = 1.36 - .03 * vuelta - .50 * suave(.92, 1.42, vuelta) - .19 * suave(1.35, 2.3, vuelta)
        h = .13 + .06 * math.sin(a * 2 + 1) + .34 * suave(.92, 1.40, vuelta) + .14 * suave(1.4, 2.3, vuelta) + .09 * suave(1.70, 2.15, vuelta)
        r = .015 + .30 * suave(-.06, .52, vuelta) - .03 * suave(1.2, 2.3, vuelta)
        h += .13 * math.exp(-((g + 330) / 26) ** 2)           # se levanta sobre la boquita encendida
        q.append((CX + R * math.sin(a), CZ + R * math.cos(a), h - .10 * suave(.12, .0, vuelta), r))
    return q


CUELLO = [(.66, .06, .84, .275), (.57, -.19, 1.14, .264), (.40, -.33, 1.52, .250), (.21, -.32, 1.92, .238), (.09, -.15, 2.25, .226), (.17, .08, 2.45, .205), (.24, .15, 2.48, .110), (.27, .18, 2.49, .004)]
MIRA = V((.78, -.62, 0)).normalized()                         # para dónde mira
_n = len(_enrosca())
# el lomo: arriba mientras está enroscada; en el cuello, para atrás; y otra vez arriba en la nuca
SERPIENTE = Camino(_enrosca() + CUELLO, lomo=lambda t: ARRIBA.lerp(-MIRA + ARRIBA * .25, suave(_n - 3.0, _n + 1.6, t * (_n + 7))).lerp(ARRIBA - MIRA * .3, suave(_n + 3.2, _n + 5, t * (_n + 7))))
NACE = 1 - 2.7 / SERPIENTE.largo                             # desde dónde es cuello


def _escamas(p, n, u, v):
    """Panza de oro, costados de cobre, lomo quemado; en las vueltas, manchones de ceniza y de tizne como los del dibujo."""
    lomo = -math.cos(2 * math.pi * v)
    gr, ch = ruido(p, 1.7, 3), ruido(p, 4.6, 5)
    cu = suave(NACE - .03, NACE + .05, u)
    t = mez(ORO, COBRE, suave(-.55, .35, lomo + .30 * gr))
    t = mez(t, QUEMADO, suave(.55, .98, lomo + .25 * ch) * (.35 + .60 * cu))
    t = mez(t, CENIZA, suave(.25, .60, gr + .3 * ch) * (1 - cu) * .55)
    t = mez(t, por(QUEMADO, 1.1), suave(.02, .42, -gr + .5 * ch) * (1 - .6 * cu) * .90)
    return por(t, 1 + .16 * ch)


@pieza
def serpiente(m):
    c = SERPIENTE
    late = lambda u, v: .012 * ruido((u * 46, math.sin(6.283 * v) * .8, math.cos(6.283 * v) * .8), 1.0, 2) + .010 * math.sin(u * 230) * suave(NACE, 1, u) * suave(.30, .10, min(v, 1 - v))
    cuerpo(m, c, "escama", 8, 14, 4, _escamas, late, minimo=.07, lejos=.5, gajos=(.55, 4))
    # las placas del lomo: van creciendo hacia la nuca y son las que recortan el cuello contra el suelo
    x, i = NACE + .035, 0
    while x < .978:
        p, d, a, s, r, k = c.en(x)
        al = .070 + .075 * suave(NACE, NACE + .06, x)
        m.sembrar(f"placa{i}")
        w, l = al * .62, al * 1.25
        o = p + a * (r * .93)
        punta = o + a * al * 1.1 - d * l * .85
        q = [o - s * w - d * l * .1, o + d * l * .55, o + s * w - d * l * .1, o - d * l * .5]
        t = por(QUEMADO, m.r.uniform(.9, 1.5))
        for e in range(4):
            m.cara([q[e], q[(e + 1) % 4], punta], [uvr("escama", .3 + .02 * i % 1, .06), uvr("escama", .36 + .02 * i % 1, .06), uvr("escama", .33 + .02 * i % 1, .14)], (q[e] + q[(e + 1) % 4]) / 2 - o + a * .02, t)
        x += (al * 1.35 if not malla.BAJO else al * 2.1) / c.largo
        i += 1


# La cabeza, de la nuca al hocico: medio ancho, alto para arriba y para abajo
CABEZA = [(.004, .004, .004), (.222, .222, .215), (.262, .250, .215), (.312, .285, .200), (.300, .262, .170), (.238, .205, .142), (.172, .148, .118), (.118, .098, .092), (.066, .054, .056), (.004, .004, .004)]


def cabeza(m, desde, hasta, k, ojos=VERDE, chica=False):
    """La cabeza larga y triangular, con cejas, la raya de la boca, los ojos rasgados y las narinas. k = la talla (1, la grande)."""
    A, T = V(desde), V(hasta)
    e = (T - A).normalized()
    s = e.cross(ARRIBA).normalized()                         # a su derecha
    a = s.cross(e)
    L = (T - A).length

    def f(u, v):
        w, h, b = (q * k for q in curva(u, CABEZA))
        g = 2 * math.pi * v
        x, y = math.sin(g), -math.cos(g)
        ceja = .038 * k * math.exp(-((u - .42) / .14) ** 2) * (math.exp(-((v - .375) / .045) ** 2) + math.exp(-((v - .625) / .045) ** 2))
        boca = -.024 * k * suave(.34, .46, u) * suave(1.0, .93, u) * (math.exp(-((v - .235) / .020) ** 2) + math.exp(-((v - .765) / .020) ** 2))
        q = ceja + boca
        cen = A + e * (L * u) + a * (.10 * k * math.sin(math.pi * u) - .05 * k * u)
        return cen + s * (x * (abs(w) + q)) + a * (y * ((h if y > 0 else b) + q))

    def tono(p, n, u, v):
        lomo = -math.cos(2 * math.pi * v)
        t = mez(ORO, COBRE, suave(-.2, .6, lomo + .4 * ruido(p, 5 / k, 8)))
        t = mez(t, (1.80, 1.46, 1.05), suave(.62, 1.0, u + .1 * ruido(p, 6 / k, 4)) * .8)      # el hocico, pálido
        t = mez(t, QUEMADO, suave(.80, 1.0, lomo) * suave(.42, .10, u) * .8)
        raya = math.exp(-((v - .235) / .016) ** 2) + math.exp(-((v - .765) / .016) ** 2)
        return por(t, 1 - .74 * min(1, raya) * suave(.36, .46, u))
    if chica:
        manto(m, f, 12, 12, "escama", 1, 2, tono, dentro=lambda u, v: A + e * L * min(.9, max(.1, u)), cerrado=True)
    else:
        manto(m, f, 28, 36, "escama", 1, 4, tono, lejos=.65, dentro=lambda u, v: A + e * L * min(.95, max(.05, u)), cerrado=True)
    for lado_ in (1, -1):                                     # los ojos: una lente verde entre dos párpados oscuros
        v = lambda x: .5 - lado_ * x if lado_ > 0 else .5 + x
        n = (s * lado_ * .75 + a * .75).normalized()
        for reg, tn, gr, sale in (("escama", (.10, .06, .04), 1.20, .005), ("liquido", ojos, 1.0, .016)) if not chica else (("liquido", ojos, 1.35, .020),):
            nn = 4 if malla.BAJO or chica else 8

            def piel_(u_, g):
                g = g if lado_ > 0 else 1 - g
                p = f(u_, g)
                q = (f(u_ + .02, g) - f(u_ - .02, g)).cross(f(u_, g + .02) - f(u_, g - .02)).normalized()
                return p, q if q.dot(n) > 0 else -q

            def lente(i, j):                                  # rasgado: más alto atrás y en punta para adelante
                t = -1 + 2 * i / nn
                ab = .040 * gr * (1 - abs(t) ** 1.8) * (1 - .25 * t)
                p, q = piel_(.55 + .105 * gr * t, .335 + .012 * t + ab * (j - 1))
                return p + q * (sale + .022 * (1 - t * t) * (1 - (j - 1) ** 2) * gr) * k, uvr(reg, .03 + .10 * i / nn, .03 + .04 * j), tn
            m.grilla(lente, nn, 2, hacia=n)
        if not (chica or malla.BAJO):
            p = f(.965, .40 if lado_ > 0 else .60)
            m.cara([p + e * .020 * k + n * .004, p - e * .018 * k + a * .012 * k + n * .004, p - e * .012 * k - a * .012 * k + n * .004], [uvr("hueco", .1, .05)] * 3, n)
    return f, e, a, s


@pieza
def la_cabeza(m):
    A, T = S(.06, -.04, 2.44), S(1.24, .96, 1.98)
    f, e, a, s = cabeza(m, A, T, 1.0)
    # el cuerno, que sigue la línea de la nuca y apunta atrás
    o = A + e * .16 + a * .16
    q = [o, o - e * .15 + a * .12, o - e * .33 + a * .25, o - e * .52 + a * .42, o - e * .68 + a * .66]
    cuerno = Camino([(p.x, -p.y, p.z, r) for p, r in zip(q, (.170, .125, .080, .044, .005))], lomo=a)
    cuerpo(m, cuerno, "escama", 3, 12, 5, lambda p, n, u, v: mez(por(COBRE, .8), (.62, .42, .28), suave(.3, .8, u)), minimo=.06)

VIBORAS = [      # claves (este, sur, alto) del pie a la nuca, y la punta del hocico
    ([(-1.02, -1.02, -.10), (-1.05, -1.04, .30), (-1.18, -1.00, .60), (-1.14, -.96, .88), (-1.02, -.88, .98)], (-.78, -.72, .92), 1.0),
    ([(-1.62, 1.12, -.10), (-1.74, 1.06, .26), (-1.86, .92, .44), (-1.86, .70, .46)], (-1.82, .42, .34), .95),
    ([(-1.16, 1.60, -.08), (-1.28, 1.66, .26), (-1.36, 1.74, .48), (-1.28, 1.84, .56)], (-1.04, 1.98, .46), 1.0),
    ([(1.60, 1.12, -.10), (1.66, 1.06, .34), (1.72, .94, .58), (1.84, .80, .62)], (2.02, .62, .48), 1.0),
    ([(1.24, 1.62, -.08), (1.30, 1.66, .24), (1.36, 1.74, .42), (1.48, 1.80, .46)], (1.74, 1.86, .36), .95),
    ([(-.30, 1.92, -.08), (-.36, 1.94, .16), (-.46, 1.96, .26), (-.56, 1.98, .25)], (-.78, 2.02, .16), .80),
]


@pieza
def viboras(m):
    for i, (q, punta, k) in enumerate(VIBORAS):
        m.sembrar(f"vibora{i}")
        c = Camino([(*p, r * k) for p, r in zip(q, (.105, .095, .085, .080, .074))])
        ap = q[-1]
        cuerpo(m, c, "escama", 2, 8, 5, lambda p, n, u, v: por(mez(ORO, QUEMADO, suave(.2, .9, -math.cos(2 * math.pi * v) + .5 * ruido(p, 6, i))), 1.1), minimo=.07, gajos=(.40, 1))
        cabeza(m, S(*ap) - (S(*punta) - S(*ap)).normalized() * .09, S(*punta), .36 * k, chica=True)


@pieza
def pozo(m):
    """Lo negro del medio, y la tierra quemada que levantó al enroscarse."""
    n = 16
    c = S(CX - .02, CZ, .34)
    m.cara([c + V((math.cos(2 * math.pi * i / n) * .66, math.sin(2 * math.pi * i / n) * .66, 0)) for i in range(n)], [uvr("hueco", .1, .05)] * n, ARRIBA, (.45, .4, .4))
    k = 24                                                     # el fondo del surco, entre una vuelta y la otra
    aro = lambda i, j: (S(CX + (.55 + .75 * j) * math.sin(2 * math.pi * i / k), CZ + (.55 + .75 * j) * math.cos(2 * math.pi * i / k), .10 - .02 * j), uvr("tierra", .02 + .06 * (i % 6), .02 + .28 * j), (.42, .30, .24))
    for i in range(0, k, 6):
        m.grilla(lambda a, j, i=i: aro(i + a, j), 6, 1)


@pieza
def boquita(m):
    """La entrada: un arco de piedras quemadas que se mete debajo de la vuelta de afuera. El resplandor lo pone la escena."""
    a = math.radians(30)
    c = S(CX + 1.70 * math.sin(a), CZ + 1.70 * math.cos(a), 0)
    n = V((math.sin(a), -math.cos(a), 0))
    d = V((-n.y, n.x, 0))
    p = lambda x, z, e=0.0: c + d * x + ARRIBA * z + n * e
    w, h = .150, .20
    m.cara([p(w * math.cos(g) * 1.05, h + .13 * math.sin(g), -.07) for g in (math.pi * i / 7 for i in range(8))] + [p(-w, -.03, -.07), p(w, -.03, -.07)], [uvr("oro", .02 + .008 * i, .1 + .02 * (i % 3)) for i in range(10)], n, (1.9, 1.05, .22))
    for i in range(7):
        g = math.pi * i / 6
        m.bloque(p((w + .05) * math.cos(g), h * (.55 if i in (0, 6) else 1) + (.18 * math.sin(g)) + (.0 if i not in (0, 6) else -.02), .02), (.115, .16, .105 if i not in (0, 6) else .24), "roca", .020, a, (m.r.uniform(-.1, .1), math.pi / 2 - g if i not in (0, 6) else 0), por((.72, .46, .34), m.r.uniform(.8, 1.15)), jit=.014)


@pieza
def tallos(m):
    """Los tallos verdes y espinosos de la lámina, que se cuelan entre las vueltas."""
    q = [((-.95, 1.78), (-.40, 1.64), (-.10, 1.86), (.20, 1.80)), ((.30, 1.92), (.48, 1.72), (.90, 1.82), (1.10, 1.96)), ((-1.72, 1.40), (-1.48, 1.32), (-1.30, 1.40), (-1.02, 1.36)), ((1.42, 1.30), (1.62, 1.42), (1.86, 1.34), (2.02, 1.44)),
         ((-1.94, .10), (-1.70, .16), (-1.56, -.06), (-1.62, -.36)), ((1.62, .20), (1.80, .10), (1.76, -.20), (1.94, -.40)), ((-1.52, -.70), (-1.36, -.82), (-1.40, -1.10), (-1.16, -1.26)), ((-.06, 2.00), (.10, 1.90), (.30, 1.98), (.52, 2.00)), ((-.7, 1.62), (-.62, 1.80), (-.80, 1.92), (-.72, 2.04))]
    for i, c in enumerate(q):
        m.sembrar(f"tallo{i}")
        alto = lambda j: (-.03, .12, .07, -.03)[j] + m.r.uniform(0, .05) * (0 < j < 3)
        t = Camino([(x, z, alto(j), (.040, .034, .028, .012)[j]) for j, (x, z) in enumerate(c)])
        cuerpo(m, t, "hoja", 2, 5, 3, lambda p, n, u, v: por((.95, 1.05, .60), .75 + .5 * n.z), minimo=.03, estira=1.4)
        for k in range(3 if malla.BAJO else 8):
            p, d, a, s, r, _ = t.en((k + .7) / (3.6 if malla.BAJO else 8.6))
            g = m.r.uniform(-1.3, 1.3)
            u = a * math.cos(g) + s * math.sin(g)
            for w in (s, a):
                m.cara([p + u * r * .8 - d * .016, p + u * r * .8 + d * .016, p + u * (r + .065) + d * .02], [uvr("hoja", .1, .1), uvr("hoja", .15, .1), uvr("hoja", .12, .02)], w, (1.5, 1.7, .8))
                m.cara([p + u * r * .8 - d * .016, p + u * r * .8 + d * .016, p + u * (r + .065) + d * .02], [uvr("hoja", .1, .1), uvr("hoja", .15, .1), uvr("hoja", .12, .02)], -w, (1.5, 1.7, .8))


@pieza
def cascotes(m):
    for i, (x, z, r) in enumerate(((-1.80, 1.62, .08), (-1.92, 1.20, .06), (.84, 1.98, .07), (1.92, 1.62, .06), (1.86, -.64, .10), (1.46, -1.10, .12), (.70, -1.46, .11), (-.10, -1.56, .13), (-.66, -1.42, .09), (-1.62, -.50, .10), (-1.90, -.06, .07), (1.88, .98, .05), (.12, 1.96, .05))):
        m.sembrar(f"cascote{i}")
        cascote(m, S(x, z, -r * .15), r, por((.80, .54, .40), m.r.uniform(.7, 1.2)), "roca", .7, 11)


def armar():
    m = Malla(1320)
    for f in (pozo, serpiente, la_cabeza, viboras, boquita, tallos, cascotes):
        f(m)
    pastos(m, [(-1.80, 1.46, 4), (-1.50, 1.90, 4), (-.60, 1.90, 4), (.10, 1.98, 5), (.70, 1.92, 4), (1.50, 1.60, 4), (1.90, 1.20, 4), (1.90, .20, 4), (-1.92, .30, 4), (-1.60, -.60, 4), (.30, -1.52, 4), (1.20, -1.24, 4)], .13)
    O.cerrar(m, 25, amp=.004)
    medir("wyrm", [m])
    return {"guarida_wyrm": m}


if __name__ == "__main__":
    import guarida_wyrm_obra
    import guaridas_formas
    taller.sacar("guarida_wyrm", armar, (1024, 1024), 25, salida=taller.COMUNES,
                 obras=taller.con_obra({"guarida_wyrm": guarida_wyrm_obra}, sys.modules[__name__], guaridas_formas, O))
