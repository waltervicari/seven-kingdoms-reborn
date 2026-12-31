"""La guarida de los Holgh, 4 x 4: la torre de los sin cabeza (HEADLESS), con el árbol muerto que le creció adentro.

El lugar y la medida de cada parte salen del dibujo del mapa y el carácter, de la lámina: sillares grises manchados, en talud, con la esquina hacia la
cámara; coronamiento volado con almenas anchas; tres lanzas blancas por reja con un madero cruzado; tres ventanas en fila; una puerta curva de tablas; dos palos
blancos que asoman a media altura, uno con un trapo; troncos y ramas secas que salen de adentro, y otro árbol seco pegado al costado.
Los puntos se dan como en la ficha, con S(este, sur, alto). Semillas 1300 a 1309. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from guaridas_formas import ARRIBA, S, V, cartel, malla, medir, pastos, pieza, por, rama, ruido, uvr  # noqa: E402  (primero: pone las carpetas)
import obra as O  # noqa: E402
import taller  # noqa: E402
from malla import Malla  # noqa: E402
from mathutils import Matrix  # noqa: E402
from mina import cascote  # noqa: E402

CENTRO, GIRO = S(.27, .72), 41                 # la esquina sudoeste-sudeste queda en (0,2; 1,9), hacia la cámara
PIE, CUELLO, VUELO = 1.66, 1.30, 1.56          # lado de la torre al pie, al terminar el talud, y del coronamiento
ZC, ZV, ZP = 1.98, 2.30, 2.62                  # hasta dónde llegan el talud, las ménsulas y el parapeto
MANCHADAS = ((1.34, 1.32, 1.28), (1.12, 1.12, 1.12), (.92, .93, .96), (1.24, 1.20, 1.12), (.74, .74, .77), (1.42, 1.40, 1.36))
SECO = (.60, .40, .26)


def lado(z):
    """El ancho de la torre a esa altura: talud más abierto abajo."""
    return CUELLO + (PIE - CUELLO) * (1 - z / ZC) ** 1.25 if z < ZC else CUELLO + (VUELO - CUELLO) * min(1, (z - ZC) / (ZV - ZC))


def en_cara(k, x, z, fuera=0.0):
    """Un punto de la cara k (0 la del sudeste, 3 la del sudoeste): x desde su medio, hacia la derecha de quien la mira."""
    a = math.radians(90 * k)
    d, n = V((math.cos(a), math.sin(a), 0)), V((math.sin(a), -math.cos(a), 0))
    return d * x + n * (lado(z) / 2 + fuera) + ARRIBA * z, d, n


def bloques(m, k, z0, z1, anchos, prof, huecos=(), junta=.011):
    """Una hilada de la cara k, de esquina a esquina."""
    L = lado((z0 + z1) / 2)
    x = -L / 2 + .10
    while x < L / 2 - .10:
        w = m.r.uniform(*anchos)
        if L / 2 - .10 - x - w < anchos[0] * .7:
            w = L / 2 - .10 - x
        xm, zm = x + w / 2, (z0 + z1) / 2
        t = por(m.r.choice(MANCHADAS), m.r.uniform(.88, 1.08))
        sale = prof * m.r.uniform(.6, 1.5)
        partes = [(x, x + w)]
        for a, b, za, zb in huecos:
            if z1 > za + .02 and z0 < zb - .02:
                partes = [q for c, d in partes for q in ((c, min(d, a)), (max(c, b), d)) if q[1] - q[0] > .05]
        for c, d in partes:
            p, dr, n = en_cara(k, (c + d) / 2, zm)
            arr = (en_cara(k, 0, z1)[0] - en_cara(k, 0, z0)[0]).normalized()
            m.laja(p, dr, arr, dr.cross(arr), d - c - junta, (z1 - z0) - junta, sale, t, 1.1)
        x += w


GATE = (-.33, .33, -.05, .92)                  # la boca de la reja, en la cara del sudoeste
VENTANAS = [(-.36, 1.36), (-.04, 1.39), (.28, 1.42)]
PUERTA = (.34, .0, .27, .86)                   # medio, piso, medio ancho y alto, en la cara del sudeste


@pieza
def muros(m):
    """La torre, piedra por piedra, con el fondo de argamasa oscura y las esquinas trabadas con sillares grandes."""
    cortes = [-.04]
    while cortes[-1] < ZC - .14:
        cortes.append(cortes[-1] + m.r.uniform(.19, .29))
    cortes[-1] = ZC
    for k in range(4):
        huecos = {3: [GATE], 0: [(x - .13, x + .13, z - .15, z + .15) for x, z in VENTANAS] + [(PUERTA[0] - PUERTA[2], PUERTA[0] + PUERTA[2], 0, PUERTA[3] * .8)]}.get(k, [])
        m.sembrar(f"holgh{k}")
        for i, (a, b) in enumerate(zip(cortes, cortes[1:])):
            bloques(m, k, a, b, (.22, .46), .030, huecos)
        n = 2 if malla.BAJO else 5                                # la argamasa, metida para adentro
        for i in range(n):
            a, b = -.04 + (ZC + .04) * i / n, -.04 + (ZC + .04) * (i + 1) / n
            q = [en_cara(k, s * lado(z) / 2, z, -.012) for s, z in ((-1, a), (1, a), (1, b), (-1, b))]
            m.cara([e[0] for e in q], [uvr("mampo", 1 + k + e[0].dot(q[0][1]) + .8, .84 - .4 * e[0].z) for e in q], q[0][2], (.62, .60, .58))
    m.sembrar("esquinas")
    for k in range(4):
        z, i = -.05, k
        a = math.radians(45 + 90 * k)
        while z < ZC - .02:
            h = min(m.r.uniform(.20, .30), ZC - z)
            L = lado(z + h / 2) / 2
            w, d = (.34, .22) if i % 2 else (.22, .34)
            sx, sy = (1 if math.cos(a) > 0 else -1), (1 if math.sin(a) > 0 else -1)
            m.bloque((sx * (L - w / 2 + .030), sy * (L - d / 2 + .030), z + h / 2), (w, d, h * .965), "roca", .026, m.r.uniform(-.03, .03), (-sy * .10, sx * .10), por(m.r.choice(MANCHADAS), m.r.uniform(.90, 1.06)), jit=.014, sin=("z-",), desgaste=1.02)
            z += h
            i += 1


@pieza
def coronamiento(m):
    """Las ménsulas que abren, el parapeto y las almenas anchas. Una esquina perdió la suya."""
    for k in range(4):
        m.sembrar(f"corona{k}")
        for a, b in ((ZC, ZC + .16), (ZC + .16, ZV)):
            bloques(m, k, a, b, (.17, .30), .032)
        bloques(m, k, ZV, ZP, (.24, .44), .034)
        q = [en_cara(k, s * lado(z) / 2, z, -.014) for s, z in ((-1, ZC), (1, ZC), (1, ZV), (-1, ZV))]
        m.cara([e[0] for e in q], [uvr("mampo", 1 + k + i % 3, .84 - .3 * (i // 2)) for i, e in enumerate(q)], q[0][2], (.55, .53, .52))
        q = [en_cara(k, s * VUELO / 2, z, -.014) for s, z in ((-1, ZV), (1, ZV), (1, ZP), (-1, ZP))]
        m.cara([e[0] for e in q], [uvr("mampo", 1 + k + i % 3, .84 - .3 * (i // 2)) for i, e in enumerate(q)], q[0][2], (.55, .53, .52))
        # la cara de adentro y la tapa del parapeto
        g = .20
        q = [en_cara(k, s * (VUELO / 2 - g), z, -g) for s, z in ((-1, ZC + .08), (1, ZC + .08), (1, ZP), (-1, ZP))]
        m.cara([e[0] for e in q], [uvr("mampo", 2 + k + e[0].dot(q[0][1]), .5 - .4 * (e[0].z - ZC)) for e in q], -q[0][2], (.80, .78, .76))
        q = [en_cara(k, x, ZP - .004, f)[0] for x, f in ((-VUELO / 2, 0), (VUELO / 2, 0), (VUELO / 2 - g, -g), (-VUELO / 2 + g, -g))]
        m.cara(q, [uvr("roca", 1.6 + p.dot(en_cara(k, 0, 0)[1]), .3 + .2 * (i // 2)) for i, p in enumerate(q)], ARRIBA, (.80, .78, .74))
        # esquinas del vuelo, y las almenas: una en cada esquina y dos por lado
        a = math.radians(45 + 90 * k)
        sx, sy = (1 if math.cos(a) > 0 else -1), (1 if math.sin(a) > 0 else -1)
        for z0, z1 in ((ZC, ZC + .16), (ZC + .16, ZV), (ZV, ZP)):
            L = lado((z0 + z1) / 2) / 2
            m.bloque((sx * (L - .10 + .030), sy * (L - .10 + .030), (z0 + z1) / 2), (.22, .22, (z1 - z0) * .96), "roca", .022, m.r.uniform(-.04, .04), tono=por(m.r.choice(MANCHADAS), 1.05), jit=.012)
        c = VUELO / 2 - .115
        alto = (.36, .33, .12, .35)[k]
        m.bloque((sx * c, sy * c, ZP + alto / 2 - .01), (.30, .30, alto), "roca", .030, m.r.uniform(-.06, .06), (m.r.uniform(-.05, .05), m.r.uniform(-.05, .05)), por(m.r.choice(MANCHADAS), 1.1), jit=.022, sin=("z-",))
        for x in (-.42, .02, .40):
            m.mancha(en_cara(k, x, ZP - .02, .03)[0], "chorro", .11, m.r.uniform(.5, 1.0), 1.0)
        for i, x in enumerate((-.24, .23)):
            p, d, n = en_cara(k, x + m.r.uniform(-.03, .03), ZP, -.105)
            h = m.r.uniform(.27, .36) if (k, i) not in ((3, 0), (0, 1)) else (.13 if k else .18)
            m.bloque(p + ARRIBA * (h / 2 - .01), (.24 + m.r.uniform(-.02, .04), .21, h), "roca", .028, math.radians(90 * k) + m.r.uniform(-.06, .06), (m.r.uniform(-.06, .06), m.r.uniform(-.05, .05)), por(m.r.choice(MANCHADAS), 1.08), jit=.020, sin=("z-",))
    # el piso de adentro: tierra y cascotes, hundido
    L = VUELO / 2 - .18
    def piso(i, j):
        x, y = -L + 2 * L * i / 6, -L + 2 * L * j / 6
        return V((x, y, ZV + .02 + .07 * ruido((x * 3, y * 3, 1), 1.0) + .10 * max(0, 1 - math.hypot(x, y) / .5))), uvr("tierra", .02 + .38 * i / 6, .02 + .30 * j / 6), (.60, .55, .50)
    m.grilla(piso, 6, 6)
    for x, y, r in ((.42, -.36, .09), (-.40, -.42, .07), (.30, .44, .10), (-.46, .30, .08), (.02, -.50, .06)):
        cascote(m, V((x, y, ZV + .02)), r, 1.05, "roca", .75, 10)


@pieza
def reja(m):
    """La boca del sudoeste: tres lanzas blancas clavadas de punta para arriba y el madero que las traba."""
    a, b, z0, z1 = GATE
    p = lambda x, z, e=0.0: en_cara(3, x, z, e)[0]
    _, d, n = en_cara(3, 0, .4)
    m.cara([p(a - .02, -.04, .002), p(b + .02, -.04, .002), p(b + .02, z1 + .02, .002), p(a - .02, z1 + .02, .002)], [uvr("hueco", .1, .05)] * 4, n, (.35, .35, .35))
    for x in (a - .01, b + .01):                                  # las jambas, de piedras paradas
        z = -.05
        while z < z1 - .02:
            h = min(m.r.uniform(.20, .32), z1 - z)
            m.bloque(p(x, z + h / 2, .015), (.11, .11, h * .96), "roca", .018, math.radians(270) + m.r.uniform(-.04, .04), (-.10, 0), por(m.r.choice(MANCHADAS), m.r.uniform(.8, 1.0)), jit=.012)
            z += h
    m.bloque(p(.0, z1 + .085, .000), (b - a + .30, .16, .19), "sillar", .026, math.radians(270), (0, .02), (1.30, 1.28, 1.24), jit=.014)
    for i, x in enumerate((-.205, .0, .21)):
        alto = (1.36, 1.42, 1.33)[i]
        q0, q1 = p(x, -.10, .10), p(x + (.02, -.01, .015)[i], alto - .26, .085)
        m.tubo(q0, q1, .029, .026, 8, "revoque", (1.32, 1.34, 1.36), caps=(False, False), segs=2, combado=.006)
        e = (q1 - q0).normalized()
        for r0, z in ((.040, -.05), (.036, -.09)) if not malla.BAJO else ():
            m.torno(q1 + e * z, [(r0 - .006, 0), (r0, .010), (r0 - .006, .022)], 9, "hierro", 1.1)
        k = 4                                                     # la punta: ancha, de cuatro filos
        for g in range(k):
            f = lambda j: d * math.cos(2 * math.pi * j / k) * .095 + n * math.sin(2 * math.pi * j / k) * .034
            s0, s1, punta = q1 + f(g), q1 + f(g + 1), q1 + e * .27
            m.cara([s0, s1, punta], [uvr("acero", .30, .03), uvr("acero", .30, .17), uvr("acero", .85, .10)], f(g + .5) + e * .2, (1.62, 1.64, 1.66))
            m.cara([s0, s1, q1 - e * .035], [uvr("acero", .30, .03), uvr("acero", .30, .17), uvr("acero", .20, .10)], f(g + .5) - e * .6, (1.0, 1.0, 1.0))
    m.viga(p(-.50, .56, .150), p(.50, .45, .150), .070, .092, arriba=ARRIBA, tono=(1.10, .80, .52), segs=3, combado=.010, bisel=.2)
    for x in (-.205, .0, .21) if not malla.BAJO else ():          # atado a cada lanza
        for g in (-1, 1):
            z = .56 - .11 * (x + .5)
            m.tubo(p(x - .05, z - .062 * g, .19), p(x + .05, z + .062 * g, .19), .0095, n=5, reg="cuerda", tono=.95)
    for x in (-.45, .45):
        m.mancha(p(x, .44, .05), "chorro", .06, .4, .8)


@pieza
def ventanas(m):
    """Las tres en fila, negras, con el dintel corrido de madera pálida arriba y abajo."""
    p = lambda x, z, e=0.0: en_cara(0, x, z, e)[0]
    _, d, n = en_cara(0, 0, 1.3)
    for x, z in VENTANAS:
        cartel(m, p(x, z, .004), d, ARRIBA + n * -.12, n, .25, .30, "hueco", tono=.35)
        for s in (-1, 1):
            m.bloque(p(x + s * .130, z, .014), (.052, .10, .30), "roca", .010, 0, (-.12, 0), (1.20, 1.16, 1.08), jit=.006)
    for dz, al, sale in ((.185, .070, .048), (-.185, .064, .055)):
        a, b = VENTANAS[0], VENTANAS[-1]
        m.viga(p(a[0] - .20, a[1] + dz - .010, sale), p(b[0] + .20, b[1] + dz + .012, sale), .075, al, tono=(1.55, 1.22, .84), segs=2, combado=.005, bisel=.2)
    for x, z in VENTANAS:
        m.mancha(p(x, z - .22, .02), "chorro", .07, .55, 1.0)


@pieza
def puerta(m):
    """La puerta curva: tablas anchas rojizas en arco, con panza, apoyada contra el hueco como quedó."""
    xc, z0, w, H = PUERTA
    p = lambda x, z, e=0.0: en_cara(0, x, z, e)[0]
    _, d, n = en_cara(0, 0, .4)
    borde = lambda x: H * (.62 + .38 * math.sqrt(max(0, 1 - ((x - xc) / w) ** 2)))
    m.cara([p(xc + w * 1.02 * math.cos(g), H * .60 + (H * .42) * math.sin(g), -.03) for g in (math.pi * i / 8 for i in range(9))] + [p(xc - w, -.03, -.03), p(xc + w, -.03, -.03)], [uvr("hueco", .1, .05)] * 11, n, (.6, .6, .6))
    k = 6
    for i in range(k):
        x = xc - w + 2 * w * (i + .5) / k
        t = (x - xc) / w
        fuera = .035 + .085 * (1 - t * t)
        nn = (n + d * t * .75).normalized()
        alto = borde(x) - .012
        m.tabla(p(x, .0, fuera), p(x, alto, fuera + .010), 2 * w / k * 1.08, .032, nn, (1.05, .56, .34), segs=2, comba=.004)
    for z in (.18, .58):
        ant = None
        for i in range(7):
            x = xc - w * .92 + 2 * w * .92 * i / 6
            q = p(x, z, .060 + .085 * (1 - ((x - xc) / w) ** 2))
            if ant is not None:
                m.viga(ant, q, .014, .050, reg="hierro", tono=1.0, bisel=0, caps=False)
            ant = q
        m.mancha(p(xc, z - .03, .08), "oxido", .20, .2, .7)
    for i in range(9):                                            # el arco de dovelas
        g = math.pi * (i + .5) / 9
        c = p(xc + (w + .055) * math.cos(g), H * .60 + (H * .42 + .055) * math.sin(g), .012)
        m.bloque(c, (.115, .10, .12), "roca", .012, 0, (0, math.pi / 2 - g), por(m.r.choice(MANCHADAS), 1.02), jit=.008)
    m.torno(p(xc - w * .62, .46, .10), [(.030, 0), (.038, .008), (.030, .016), (.022, .008)], 10, "hierro", 1.2, giro=Matrix((d, n.cross(d), n)).transposed())


@pieza
def palos(m):
    """Los dos palos blancos que asoman a media altura. El del este lleva un trapo rojo en hilachas, que es de ellos y no de ningún reino."""
    for desde, hasta in ((S(-.52, .78, 1.52), S(-1.42, .84, 1.76)), (S(1.02, .62, 1.50), S(1.78, .70, 1.80))):
        a = V(desde)
        m.tubo(a, hasta, .040, .034, 9, "revoque", (1.30, 1.30, 1.30), segs=2, combado=.012)
        e = (V(hasta) - a).normalized()
        for k in (.42, .86) if not malla.BAJO else ():
            q = a + e * (V(hasta) - a).length * k
            m.torno(q, [(.036, 0), (.046, .008), (.046, .030), (.036, .038)], 9, "cuerda", .8, giro=e.to_track_quat('Z', 'Y').to_matrix())
    # el trapo
    a, b = S(1.30, .650, 1.60), S(1.72, .695, 1.765)
    d = (b - a)
    n = V((.25, -1, 0)).normalized()
    nu = 5 if malla.BAJO else 12
    largo = [m.r.uniform(.12, .46) * (.55 if i % 3 == 1 else 1) for i in range(nu + 1)]
    def f(i, j, s=1):
        u, q = i / nu, j / 3
        p = a + d * u - ARRIBA * (q * largo[i] + .015) + n * (.05 * math.sin(u * 11 + q * 2) * q + .038)
        k = 1 - .30 * q + .22 * math.sin(u * 11 + q * 2)
        return p, uvr("lona", .3 + .45 * u, .05 + .5 * q), (.85 * k, .16 * k, .11 * k)
    for s in (1, -1):
        m.grilla(lambda i, j: f(i, j), nu, 3, hacia=n * s)


@pieza
def arbol(m):
    """El árbol muerto que creció adentro: un tronco partido que asoma pálido entre las almenas y ramas gruesas que pasan por encima del muro."""
    # el tronco partido, de madera a la vista
    rama(m, [(.20, .72, 2.20, .20), (.16, .66, 2.62, .185), (.10, .62, 3.02, .165), (.02, .60, 3.34, .12), (-.02, .60, 3.46, .05)], "veta", (1.62, 1.10, .66), 10, .10, 1.5, 6)
    for i in range(5):                                            # las astillas de la rotura
        g = i * 1.26
        m.tubo(S(.04 + .07 * math.cos(g), .60 + .07 * math.sin(g), 3.26), S(.02 + .10 * math.cos(g), .60 + .10 * math.sin(g), 3.50 + .10 * (i % 3)), .035, .005, 5, "viga", (1.7, 1.2, .74), caps=(False, False))
    r = lambda *c, **k: rama(m, c, tono=SECO, **k)
    r((.32, .66, 2.20, .15), (.48, .56, 2.66, .125), (.60, .46, 3.10, .100), (.60, .38, 3.52, .070), (.52, .34, 3.86, .040), (.46, .34, 4.04, .012), lados=8)
    r((.58, .47, 3.02, .070), (.74, .40, 3.34, .055), (.84, .36, 3.70, .036), (.84, .30, 4.00, .010), lados=6)
    r((.40, .78, 2.24, .16), (.74, .74, 2.60, .135), (1.12, .66, 2.88, .105), (1.46, .60, 3.06, .070), (1.72, .62, 3.10, .040), (1.94, .70, 3.02, .010), lados=8)
    r((1.10, .66, 2.88, .062), (1.24, .50, 3.22, .045), (1.24, .40, 3.56, .028), (1.16, .34, 3.82, .008), lados=6)
    r((1.44, .60, 3.05, .042), (1.62, .48, 3.30, .028), (1.80, .44, 3.44, .008), lados=5)
    r((.04, .60, 2.20, .11), (-.18, .46, 2.62, .080), (-.32, .34, 3.06, .055), (-.50, .26, 3.46, .034), (-.70, .20, 3.76, .010), lados=7)
    r((-.31, .35, 3.04, .040), (-.14, .22, 3.30, .028), (-.06, .16, 3.60, .008), lados=5)
    r((-.44, .28, 3.34, .026), (-.44, .20, 3.62, .016), (-.38, .16, 3.80, .006), lados=5)


@pieza
def otro_arbol(m):
    """El de afuera, al oeste: nace en las piedras, se recuesta en la torre y abre las ramas para el otro lado."""
    r = lambda *c, **k: rama(m, c, tono=(.52, .36, .25), **k)
    r((-1.34, 1.30, -.06, .150), (-1.32, 1.22, .34, .110), (-1.14, 1.08, .80, .088), (-1.00, .98, 1.22, .070), (-1.06, .92, 1.62, .050), (-1.30, .88, 2.00, .032), (-1.44, .84, 2.30, .009), lados=8)
    r((-1.12, 1.06, .86, .055), (-1.40, 1.02, 1.20, .042), (-1.68, .98, 1.46, .028), (-1.96, .98, 1.58, .008), lados=6)
    r((-1.58, 1.00, 1.36, .026), (-1.74, .94, 1.66, .018), (-1.82, .90, 1.92, .006), lados=5)
    r((-1.02, .94, 1.44, .034), (-.90, .84, 1.80, .024), (-.98, .78, 2.10, .007), lados=5)
    r((-1.36, 1.32, .04, .085), (-1.56, 1.42, .03, .055), (-1.74, 1.46, -.03, .020), lados=6)
    r((-1.30, 1.34, .04, .080), (-1.18, 1.56, .02, .050), (-1.14, 1.76, -.03, .018), lados=6)


PIEDRAS = [      # este, sur, radio, tono, cuánto de chata
    (1.62, 1.06, .235, (1.22, 1.12, .92), .85), (1.52, .66, .165, (1.05, .98, .86), .85), (1.30, 1.36, .100, (.66, .60, .52), .7), (1.62, 1.44, .080, (.62, .54, .44), .7), (1.84, 1.30, .070, (.70, .60, .50), .7),
    (-1.22, .92, .150, (.70, .64, .56), .75), (-1.40, 1.12, .120, (.56, .52, .48), .7), (-1.05, 1.26, .130, (.78, .70, .60), .7), (-1.58, 1.16, .110, (.80, .74, .66), .7), (-.80, 1.50, .100, (.66, .58, .48), .7),
    (-.98, 1.66, .115, (.90, .78, .62), .55), (-.52, 1.72, .070, (.72, .64, .54), .7), (-.30, 1.86, .085, (.62, .56, .48), .7), (.02, 1.98, .060, (.80, .72, .60), .7), (.52, 1.92, .100, (.72, .64, .55), .6),
    (.82, 1.76, .125, (.68, .60, .52), .65), (1.06, 1.60, .080, (.84, .76, .64), .7), (1.36, 1.66, .070, (1.05, .92, .70), .7), (-.14, 1.66, .050, (.62, .55, .46), .8), (.72, 1.98, .045, (.62, .55, .46), .8),
    (1.70, .30, .120, (.74, .68, .60), .7), (1.40, -.20, .140, (.82, .78, .72), .7), (.90, -.62, .120, (.74, .70, .64), .7), (.30, -.72, .150, (.84, .80, .74), .65), (-.32, -.40, .130, (.74, .68, .60), .7), (-.80, .10, .120, (.70, .64, .56), .7)]


@pieza
def piedras(m):
    for i, (x, z, r, t, ch) in enumerate(PIEDRAS):
        m.sembrar(f"piedra{i}")
        if not (malla.BAJO and r < .05):
            cascote(m, S(x, z, -r * .16), r, t, "roca", ch, 16 if r > .12 else 11)


def armar():
    m = Malla(1300)
    fuera, m.M = m.M, Matrix.Translation(CENTRO) @ Matrix.Rotation(math.radians(GIRO), 4, 'Z')
    for f in (muros, coronamiento, reja, ventanas, puerta):
        f(m)
    m.M = fuera
    for f in (palos, arbol, otro_arbol, piedras):
        f(m)
    pastos(m, [(-1.50, .90, 3), (-.66, 1.62, 3), (.32, 1.98, 3), (1.20, 1.52, 4), (1.80, .86, 4), (1.62, .10, 4), (.60, -.66, 4), (-.60, -.20, 4), (-1.62, 1.36, 3)], .13)
    O.cerrar(m, 13)
    medir("holgh", [m])
    return {"guarida_holgh": m}


if __name__ == "__main__":
    import guarida_holgh_obra
    import guaridas_formas
    taller.sacar("guarida_holgh", armar, (1024, 1024), 13, salida=taller.COMUNES,
                 obras=taller.con_obra({"guarida_holgh": guarida_holgh_obra}, sys.modules[__name__], guaridas_formas, O))
