"""Las piezas con que se arma todo lo persa: el techo hundido como un cajón, con su borde redondeado a mano; las almenas en escalera, el friso vidriado,
los arcos parabólicos, la cúpula vidriada, la bóveda de ladrillo crudo, las columnas blancas, los tapices.

De dónde sale: la silueta, de las doce casas del mapa (I_TOWN.RES), que son todas un cubo de barro claro con el techo metido adentro, una fila de cabezas
de vigas y las puertas negras; las almenas del color del reino, el friso verde agua, las columnas de bola blanca y el altar del fuego, de la sede y su
lámina. Los materiales, de las casas de la meseta iraní: adobe revocado con barro y paja, vigas de álamo, yeso. Se importa después de etnia.abrir().
De lejos se confundían con las egipcias, que también son claras y de techo plano. Por eso el barro es ocre rosado, más oscuro que en el dibujo, y cada casa
lleva arriba una seña de turquesa que ninguna otra etnia tiene: el canto del techo, el lomo de las bóvedas o la cúpula entera.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

from mathutils import Matrix

import casas as C
import malla
from atlas import se_repite
from malla import ARRIBA, V, alto_reg, ancho_reg, pieza, por, ruido, terna, uvr

# ---------- tonos: multiplican a la franja ----------
CLARA, ARENA, ROSADA, TOSTADA = (1.05, .98, .88), (1.00, .90, .76), (1.06, .90, .80), (.80, .66, .52)      # paredes
PISO = (.50, .42, .34)                                                                 # el techo de adentro, siempre a la sombra del borde
CRUDO = (1.02, .93, .82)                                                                                       # el adobe a la vista
YESO, PIEDRA = (1.05, 1.02, .96), (.92, .84, .71)                                                                 # los escalones, los bordes del agua
UMBRAL = (.90, .79, .64)
ALAMO, NOGAL = (1.42, .92, .52), (.78, .54, .38)                                                                # las cabezas de las vigas, anaranjadas en el dibujo, y las puertas
REINO = (1.28, 1.28, 1.28)
TURQUI, LAPIS = (.74, .72, .66), (.30, .34, .62)                                         # el vidriado, y los que salieron más azules del horno
LADRILLO_TURQUI = (.12, .96, 1.52)                                                      # y con esto el adobe a la vista se vuelve ladrillo vidriado: conserva sus hiladas

FRISO_ALTO = .2143                   # lo que mide la franja "azulejo"
lados = C.lados


def _giro(d):
    return math.atan2(d.y, d.x)


# ---------- paredes ----------
def muros(m, w, d, z0, z1, tono=CLARA, sur=(), este=(), norte=(), oeste=(), talud=.015, cx=0.0, cy=0.0, reg="barro", fondo=.07, sin=""):
    """Las cuatro paredes de un bloque, hasta el borde de arriba, que se meten apenas (talud). Huecos: ("p" puerta | "v" ventana | "h" nada, x, z desde z0,
    ancho, alto, {opciones}). sin = las que no se ven, de "seno" (sur, este, norte, oeste). Devuelve las medidas de arriba: ancho y fondo."""
    H = z1 - z0
    corre = lambda p: V((cx + (p.x - cx) * (1 - 2 * talud * max(0, p.z - z0) / H / w), cy + (p.y - cy) * (1 - 2 * talud * max(0, p.z - z0) / H / d), p.z))
    for k, (o, dr, L), hs in zip("seno", lados(w, d, cx, cy), (sur, este, norte, oeste)):
        if k in sin:
            continue
        o = o + ARRIBA * z0
        a, b = len(m.P), len(m.manchas)
        m.muro(o, dr, L, H, reg, [h[1:5] for h in hs], tono=terna(tono), fondo=fondo)
        for h in hs:
            if h[0] != "h":
                (puerta if h[0] == "p" else ventana)(m, o, dr, *h[1:5], **(h[5] if len(h) > 5 else {}))
        if talud:
            m.P[a:] = [corre(p) for p in m.P[a:]]
            m.manchas[b:] = [(corre(p), *q) for p, *q in m.manchas[b:]]
    return w - 2 * talud, d - 2 * talud


@pieza
def coronar(m, w, d, z, baja, g=.065, tono=CLARA, cx=0.0, cy=0.0, reg="barro", sale=.003, desparejo=.009, dentro=.66, tono_dentro=None):
    """El borde de arriba de una pared que sigue más alto que el techo: redondeado y desparejo, y su cara de adentro hasta z - baja, que es siempre de barro."""
    t, u = terna(tono), m.r.uniform(0, 4) if se_repite(reg) else m.r.uniform(.01, ancho_reg(reg) - max(w, d) - .02)
    perfil = [(0, 0, 1.06), (g, 0, 1.06)] if malla.BAJO else [(-sale, -.030, 1.0), (-sale, -.008, 1.05), (g * .22, .006, 1.10), (g * .78, .006, 1.10), (g + .004, -.012, 1.02)]
    onda = lambda p: desparejo * ruido((p.x * 1.0, p.y, 3), 3.2, 2)
    for o, dr, L in lados(w, d, cx, cy):
        n = dr.cross(ARRIBA)
        nu = 1 if malla.BAJO else max(2, round(L / .16))

        def en(i, e, z_, mueve=True):
            p = o + dr * (e + (L - 2 * e) * i / nu) - n * e + ARRIBA * (z + z_)
            return p + ARRIBA * (onda(p) if mueve and not malla.BAJO else 0)
        x = lambda i: u + L * i / nu
        if malla.BAJO:
            m.cara([en(0, 0, 0), en(1, 0, 0), en(1, g, 0), en(0, g, 0)], [uvr(reg, x(i), .02 + e) for i, e in ((0, 0), (1, 0), (1, g), (0, g))], ARRIBA, por(t, 1.06))
        else:
            m.grilla(lambda i, j: (en(i, perfil[j][0], perfil[j][1]), uvr(reg, x(i), .02 + .035 * j), por(t, perfil[j][2])), nu, len(perfil) - 1, hacia=ARRIBA - n * .01)
        m.cara([en(0, g, -.006, False), en(nu, g, -.006, False), en(nu, g, -baja, False), en(0, g, -baja, False)], [uvr("barro", x(i), v) for i, v in ((0, .20), (nu, .20), (nu, .20 + baja), (0, .20 + baja))], -n, por(tono_dentro or t, dentro))


@pieza
def piso(m, w, d, z, tono=PISO, cx=0.0, cy=0.0, reg="barro"):
    """El techo de adentro: barro apisonado, más oscuro que el borde."""
    n, u = 1 if malla.BAJO else 4, m.r.uniform(0, 3)
    b = min(1.0, (alto_reg(reg) - .03) / d)
    m.grilla(lambda i, j: (V((cx + w * (i / n - .5), cy + d * (j / n - .5), z + (.012 * ruido((cx + i, cy + j, 0), .7, 5) if 0 < i < n and 0 < j < n else 0))), uvr(reg, u + w * i / n, .015 + b * d * (1 - j / n)), terna(tono)), n, n, hacia=ARRIBA)


def _vidrio(m):
    """El tono de cada ladrillo: ninguno igual al de al lado, y uno de cada siete más azul."""
    return por(LAPIS if m.r.random() < .14 and not malla.BAJO else TURQUI, m.r.uniform(.78, 1.18))


@pieza
def tejuelas(m, w, d, z, g=.065, cx=0.0, cy=0.0, sin="", largo=.118, faltan=.08):
    """El borde del techo, rematado por afuera con una hilera de ladrillos vidriados de turquesa: cuidan el canto del barro, que es lo primero que se lleva la
    lluvia. Es la seña de lo persa, y la que se ve desde arriba en todas sus casas. faltan = qué parte se cayó."""
    for q, (o, dr, L) in zip("seno", lados(w, d, cx, cy)):
        if q in sin:
            continue
        n, a = dr.cross(ARRIBA), .046
        L0 = L - a                                      # la esquina es de la hilera que sigue
        k = max(2, round(L0 / (.26 if malla.BAJO else largo)))
        for i in range(k):
            if not malla.BAJO and m.r.random() < faltan:
                continue
            p = o + dr * (L0 * (i + .5) / k) - n * (a / 2 - .012) + ARRIBA * (z - .002 + (0 if malla.BAJO else m.r.uniform(-.003, .003)))
            m.bloque(p, (L0 / k - (0 if malla.BAJO else .006), a, .050), "vidriado", .006, _giro(dr) + (0 if malla.BAJO else m.r.uniform(-.02, .02)), tono=_vidrio(m), sin=("z-",))


@pieza
def lomo(m, a, b, ancho=.050, largo=.118):
    """Una hilera sola de ladrillos vidriados, de a hasta b: el lomo de una bóveda."""
    a, b = V(a), V(b)
    k = max(2, round((b - a).length / (.26 if malla.BAJO else largo)))
    for i in range(k):
        p = a.lerp(b, (i + .5) / k)
        m.bloque(p, ((b - a).length / k - (0 if malla.BAJO else .006), ancho, .030), "vidriado", .006, _giro(b - a), tono=_vidrio(m), sin=("z-",))


def cajon(m, w, d, z, alto, tono=CLARA, g=.065, cx=0.0, cy=0.0, luz=None, piso_tono=PISO, borde="barro", tono_borde=None, vidriado=True, sin=""):
    """El techo de los dibujos: el borde a la altura z, el piso alto más abajo y, al medio, la lucera por donde entra la luz (otro cajón más chico, con el
    pozo negro). luz = (x, y, ancho, fondo, lo que sobresale del piso). vidriado = con su hilera de turquesa; la que va pintada del reino, no."""
    coronar(m, w, d, z, alto, g, tono_borde or tono, cx, cy, borde, tono_dentro=tono)
    if vidriado and borde == "barro":
        tejuelas(m, w, d, z, g, cx, cy, sin)
    piso(m, w - 2 * g + .01, d - 2 * g + .01, z - alto, piso_tono, cx, cy)
    if luz:
        lucera(m, luz[0], luz[1], z - alto, luz[2], luz[3], luz[4], tono)


@pieza
def lucera(m, x, y, z, w, d, alto, tono=CLARA, g=.055):
    """El cajón chico del medio, con el pozo oscuro."""
    muros(m, w, d, z, z + alto, por(tono, .97), cx=x, cy=y, talud=.008)
    coronar(m, w - .016, d - .016, z + alto, alto - .012, g, por(tono, 1.03), x, y, dentro=.55)
    a, b = w / 2 - g, d / 2 - g
    m.cara([V((x + i * a, y + j * b, z + .012)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("hueco", *p) for p in ((.1, .1), (.5, .1), (.5, .02), (.1, .02))], ARRIBA, (.8, .75, .7))


@pieza
def cabezas(m, lado, xs, z, r=.027, sale=.050, tono=ALAMO):
    """Las puntas de las vigas de álamo que sostienen el techo: en el dibujo son lo único de color, una fila de puntos anaranjados."""
    o, d, _ = lado
    n = d.cross(ARRIBA)
    for x in xs:
        p = o + d * (x + m.r.uniform(-.008, .008)) + ARRIBA * (z + m.r.uniform(-.006, .006))
        m.tubo(p + n * (sale + m.r.uniform(-.012, .012)), p - n * .03, r, r, 8, tono=por(tono, m.r.uniform(.82, 1.12)), caps=(True, False))
        if not malla.BAJO:
            m.mancha(p - ARRIBA * r, "chorro", .025, .13, .45)


@pieza
def canalon(m, lado, x, z, largo=.13):
    """Caño de tronco ahuecado que saca el agua del techo, con su chorreadura."""
    o, d, _ = lado
    n = d.cross(ARRIBA)
    p = o + d * x + ARRIBA * z
    m.viga(p - n * .02, p + n * largo - ARRIBA * .018, .042, .034, tono=por(ALAMO, .85))
    m.mancha(p - ARRIBA * .03 + n * .01, "chorro", .05, .36, .9)


def friso(m, w, d, z, alto=.15, cx=0.0, cy=0.0, sale=.014, sin="", tono=1.12):
    """La banda de ladrillo vidriado, alrededor de todo: el verde agua de la sede. z = su borde de arriba."""
    m.sembrar(f"friso{w}{z}")
    k, u = FRISO_ALTO / alto, m.r.randrange(32) / 7.0
    for q, (o, dr, L) in zip("seno", lados(w + 2 * sale, d + 2 * sale, cx, cy)):
        if q in sin:
            continue
        n = dr.cross(ARRIBA)
        a, b = o + ARRIBA * z, o + ARRIBA * (z - alto)
        m.cara([b, b + dr * L, a + dr * L, a], [uvr("azulejo", *p) for p in ((u, .2125), (u + L * k, .2125), (u + L * k, .001), (u, .001))], n, terna(tono))
        for p, s in ((a, 1), (b, -1)):
            m.cara([p, p + dr * L, p + dr * L - n * (sale + .012), p - n * (sale + .012)], [uvr("barro", *q_) for q_ in ((0, .1), (L, .1), (L, .13), (0, .13))], ARRIBA * s, CLARA)


# ---------- almenas ----------
@pieza
def almena(m, p, giro, w=.15, h=.14, g=.055, reino=True, tono=None):
    """Una almena en escalera, de tres gradas, como las de Persépolis. reino = pintada; si no, de barro."""
    p, reg = V(p), "pintado" if reino else "barro"
    t = por(tono or (REINO if reino else CLARA), m.r.uniform(.93, 1.07))
    dx, dy = math.cos(giro), math.sin(giro)
    z = 0.0
    for a, b in ((1.0, .38), (.62, .34), (.28, .28)):
        m.bloque(p + ARRIBA * (z + h * b / 2 - .004), (w * a, g, h * b + .008), reg, .007, giro + m.r.uniform(-.02, .02), tono=por(t, m.r.uniform(.97, 1.04)), sin=("z-",))
        z += h * b


def almenas(m, w, d, z, n=(5, 5), g=.055, cx=0.0, cy=0.0, reino=True, h=.13, ancho=None, esquinas=False, sin="", faltan=()):
    """La fila entera sobre el borde de un bloque de w x d. n = cuántas a lo ancho y a lo largo, contando las esquinas. esquinas = sólo ésas. faltan = las que se cayeron."""
    k = 0
    for q, (o, dr, L), c in zip("seno", lados(w - g, d - g, cx, cy), (n[0], n[1], n[0], n[1])):
        a = ancho or min(.165, L / (c - 1) * .82)
        for i in range(c - 1):
            k += 1
            if q in sin or esquinas and i or k in faltan:
                continue
            p = o + dr * (L * i / (c - 1)) + ARRIBA * z
            if i:
                almena(m, p, _giro(dr), a, h, g, reino)
            else:                                  # la de la esquina, cuadrada: se ve de los dos lados
                m.sembrar(f"esquina{k}{z}")
                t, reg, zz = REINO if reino else CLARA, "pintado" if reino else "barro", 0.0
                for f, b in ((.80, .38), (.52, .34), (.26, .28)):
                    m.bloque(p + ARRIBA * (zz + h * b / 2 - .004) + V((cx - p.x, cy - p.y, 0)).normalized() * .012 * (1 - f), (a * f, a * f, h * b + .008), reg, .007, 0, tono=por(t, m.r.uniform(.95, 1.05)), sin=("z-",))
                    zz += h * b


def almenas_en_fila(m, a, b, n, h=.12, ancho=.12, g=.055, reino=False, faltan=()):
    """Sólo una hilera, de a hasta b, con las dos puntas."""
    a, b = V(a), V(b)
    for i in range(n):
        if i not in faltan:
            almena(m, a.lerp(b, i / (n - 1)), _giro(b - a), ancho, h, g, reino)


# ---------- arcos, bóvedas y cúpulas ----------
def curva(t, hs):
    """La altura del arco, de 0 a 1, para t de -1 a 1: derecho hasta hs y después parábola, que es el arco que se aguanta solo sin cimbra."""
    return hs + (1 - hs) * (1 - abs(t) ** 2.25)


def _arco(cx, w, h, hs, k):
    return [(cx + w / 2 * t, h * curva(t, hs)) for t in (math.sin(math.pi / 2 * (2 * i / k - 1)) for i in range(k + 1))]


@pieza
def pared_arco(m, o, d, L, H, cx, w, h, tono=CLARA, reg="barro", fondo=.10, hs=.42, fin="hueco", tono_fin=(.8, .75, .7), dentro=.80, ribete=None, tono_ribete=1.1, ancho=.045):
    """Un paño de pared con un arco de verdad: lo de alrededor, el espesor y la pared del fondo. ribete = franja que lo bordea ("azulejo", "adobe")."""
    o, d, t = V(o), V(d).normalized(), terna(tono)
    n, u0, v0 = d.cross(ARRIBA), m.r.uniform(0, 4), .012
    ev = min(1.0, (alto_reg(reg) - .03) / H)
    p = lambda x, z, f=0.0: o + d * x + ARRIBA * z - n * f
    uv = lambda x, z: uvr(reg, u0 + x, v0 + (H - z) * ev)
    for a, b in ((0, cx - w / 2), (cx + w / 2, L)):
        if b - a > .01:
            m.muro(o + d * a, d, b - a, H, reg, u0=u0 + a, v0=v0, tono=t, paso=.2)
    q = _arco(cx, w, h, hs, 6 if malla.BAJO else 14)
    m.grilla(lambda i, j: (p(q[i][0], q[i][1] + (H - q[i][1]) * j / 2), uv(q[i][0], q[i][1] + (H - q[i][1]) * j / 2), t), len(q) - 1, 2, hacia=n)      # de una pieza: suelta, toma otro color
    r = [(q[0][0], 0.0), *q, (q[-1][0], 0.0)]
    c = p(cx, h * .45, fondo / 2)
    lon = [0.0]
    for a, b in zip(r, r[1:]):
        lon.append(lon[-1] + math.dist(a, b))
    m.grilla(lambda i, j: (p(*r[i], fondo * j), uvr(reg, u0 + lon[i], .02 + min(.5, fondo) * j), por(t, dentro * (1 - .25 * j))), len(r) - 1, 1, hacia=lambda x: c - x)
    m.cara([p(x, z, fondo) for x, z in r], [uvr(fin, .05 + (x - cx + w / 2) * .8, .03 + min(.09 if fin == "hueco" else .9, (h - z) * (.1 if fin == "hueco" else 1))) for x, z in r], n, tono_fin)
    if ribete:
        aro(m, o, d, cx, w, h, hs, ribete, tono_ribete, ancho)
    m.mancha(p(cx, 0, .02), "barro", w * .7, 0, .5)


@pieza
def aro(m, o, d, cx, w, h, hs, reg="adobe", tono=1.1, ancho=.045, sale=.018, desde=0.0):
    """El borde de un arco, que asoma de la pared."""
    o, n, t = V(o), V(d).cross(ARRIBA), terna(tono)
    q = _arco(cx, w, h, hs, 6 if malla.BAJO else 14)
    q = [(q[0][0], desde), *q, (q[-1][0], desde)]
    fu, u = [], [0.0]
    for i, (x, z) in enumerate(q):
        a, b = q[max(i - 1, 0)], q[min(i + 1, len(q) - 1)]
        l = math.dist(a, b)
        fu.append((-(b[1] - a[1]) / l, (b[0] - a[0]) / l))
        if i:
            u.append(u[-1] + math.dist(q[i - 1], q[i]))
    k = (FRISO_ALTO / ancho) if reg == "azulejo" else 1.0
    v = (.001, .001, .2125, .2125) if reg == "azulejo" else (.02, .03, .03 + ancho, .04 + ancho)
    per = ((0, 0), (0, sale), (ancho, sale), (ancho, 0))
    m.grilla(lambda i, j: (o + d * (q[i][0] + fu[i][0] * per[j][0]) + ARRIBA * (q[i][1] + fu[i][1] * per[j][0]) + n * per[j][1], uvr(reg, u[i] * k, v[j]), por(t, (.8, 1.08, 1.08, .9)[j])), len(q) - 1, 3, hacia=n)


@pieza
def boveda(m, cx, y0, y1, w, z0, h, tono=CRUDO, hs=.10, reg="adobe", frente=None, sem=1.0, ojo=True):
    """Bóveda de cañón parabólica, de sur a norte, con las hiladas a lo largo y las dos bocas tapadas. frente = tono de esa pared."""
    k, nv, t = 8 if malla.BAJO else 14, 2 if malla.BAJO else 6, terna(tono)
    q, u0 = [(cx - w / 2, 0.0), *_arco(cx, w, h, hs, k - 2), (cx + w / 2, 0.0)], m.r.uniform(0, 4)
    lon = [0.0]
    for a, b in zip(q, q[1:]):
        lon.append(lon[-1] + math.dist(a, b))
    esc = min(1.35, (alto_reg(reg) - .03) / (lon[-1] / 2))        # ladrillo más chico que en una pared

    def f(i, j):
        y = y0 + (y1 - y0) * j / nv
        p = V((q[i][0], y, z0 + q[i][1] * (1 - .035 * math.sin(math.pi * j / nv)) + (.006 * ruido((q[i][0], y, 0), 5, sem) if 0 < i < k else 0)))
        return p, uvr(reg, u0 + (y - y0) * 1.35, .012 + abs(lon[i] - lon[-1] / 2) * esc), por(t, 1 + .05 * ruido(p, 3, sem))
    m.grilla(f, k, nv, hacia=lambda p: V((p[0] - cx, 0, max(.02, p[2] - z0 - h * .2))))
    for y, dr in ((y0, V((1, 0, 0))), (y1, V((-1, 0, 0)))):
        n = dr.cross(ARRIBA)
        o = V((0, y, z0))
        pts = q if dr.x > 0 else q[::-1]
        m.cara([V((x, y, z0 + z)) for x, z in pts], [uvr("barro", 1 + x - cx, .05 + h - z) for x, z in pts], n, frente or CLARA)
        aro(m, V((0, y, z0)), V((1, 0, 0)), cx, w - .06, h - .035, hs, "adobe", por(CRUDO, 1.06), .040, .016) if dr.x > 0 else None
        if ojo and dr.x > 0:                            # el respiradero
            c, r = V((cx, y - .004, z0 + h * .50)), .034
            m.cara([c + V((math.cos(a) * r, 0, math.sin(a) * r)) for a in (math.pi * 2 * i / 8 for i in range(8))], [uvr("hueco", .1 + .01 * i, .05) for i in range(8)], n, (.7, .7, .7))


@pieza
def cupula(m, c, r, h, tono=LADRILLO_TURQUI, reg="adobe", ojo=True, n=26):
    """Media elipse de ladrillo vidriado de turquesa, con dos escalones de barro al pie y el ojo de arriba, por donde sale el humo."""
    c, t = V(c), terna(tono)
    m.torno(c, [(r * 1.10, 0), (r * 1.10, .035), (r * 1.02, .042)], n, "barro", CLARA)
    q = (0, .16, .34, .52, .70, .84, .92, .965) if not malla.BAJO else (0, .25, .52, .78, .965)
    m.torno(c + ARRIBA * .035, [(r * math.sqrt(1 - a ** 2.3), h * a) for a in q], n, reg, t)
    ra = r * math.sqrt(1 - .965 ** 2.3)
    top = c + ARRIBA * (.035 + h * .965)
    m.torno(top - ARRIBA * .012, [(ra * 1.22, 0), (ra * 1.22, .050), (ra * .80, .058), (ra * .74, .02)], 12, "barro", por(CLARA, 1.05))
    if ojo:
        m.cara([top + V((math.cos(a) * ra * .78, math.sin(a) * ra * .78, .026)) for a in (math.pi * 2 * i / 8 for i in range(8))], [uvr("hueco", .1 + .01 * i, .05) for i in range(8)], ARRIBA, (.6, .6, .6))
        m.mancha(top + ARRIBA * .05, "hollin", .13, 0, .8)
    return top + ARRIBA * .06


# ---------- puertas, ventanas, columnas ----------
@pieza
def puerta(m, o, d, x, z, w, h, marco=None, abierta=0.0, tono=NOGAL, umbral=True):
    """Dos hojas oscuras metidas en la pared. marco = "yeso", blanco y ancho; sin él, un dintel de tronco. abierta = cuánto se abre la de la izquierda para adentro."""
    n = d.cross(ARRIBA)
    p = lambda a, b, c=0.0: o + d * a + ARRIBA * b + n * c
    g, v = _giro(d), .048
    if marco:
        for q in (x - v / 2 + .004, x + w + v / 2 - .004):
            m.bloque(p(q, z + h / 2, .002), (v, .040, h), "yeso", .006, g, tono=por(YESO, m.r.uniform(.95, 1.04)), sin=("z-", "z+", "y+"))
        m.bloque(p(x + w / 2, z + h + v / 2, .006), (w + v * 2 + .03, .050, v), "yeso", .006, g, tono=por(YESO, 1.03), sin=("y+",))
    else:
        m.viga(p(x - .065, z + h + .018), p(x + w + .065, z + h + .024), .050, .044, tono=por(ALAMO, .72), segs=2, combado=.004)
    k = 1 if malla.BAJO else 3
    for s in (0, 1):
        a, gi = p(x + w * s / 2, z, -.045), abierta if s == 0 else 0.0
        dd = d * math.cos(gi) - n * math.sin(gi)
        nn = dd.cross(ARRIBA)
        for i in range(k):
            b = a + dd * (w / 2 * (i + .5) / k)
            m.viga(b, b + ARRIBA * h, w / 2 / k - .003, .016, arriba=nn, bisel=.1, reg="tabla", tono=por(tono, m.r.uniform(.88, 1.14)), caps=False)
        if not malla.BAJO:
            for zz in (.16, .50, .84):
                m.viga(a + dd * .006 + nn * .011 + ARRIBA * h * zz, a + dd * (w / 2 - .006) + nn * .011 + ARRIBA * h * zz, .008, .018, bisel=0, reg="tabla", tono=por(tono, .80), caps=False)
    if umbral:
        m.bloque(p(x + w / 2, z + .010, .020), (w + .05, .16, .038), "adobe", .010, g + m.r.uniform(-.03, .03), tono=UMBRAL, jit=.005, sin=("z-",))
    else:
        m.bloque(p(x + w / 2, z + .004, -.030), (w, .08, .014), "barro", 0, g, tono=TOSTADA, sin=("z-", "y+"))
    m.mancha(p(x + w / 2, z, .03), "barro", .18, 0, .5)


@pieza
def ventana(m, o, d, x, z, w, h, marco=None, reja=True):
    """Angosta y oscura, con su reja de palos. marco = "yeso" o nada: un dintel de tronco."""
    n = d.cross(ARRIBA)
    p = lambda a, b, c=0.0: o + d * a + ARRIBA * b + n * c
    g, v = _giro(d), .030
    if marco:
        for q in (x - v / 2 + .003, x + w + v / 2 - .003):
            m.bloque(p(q, z + h / 2, .002), (v, .030, h), "yeso", .005, g, tono=YESO, sin=("z-", "z+", "y+"))
        for q, a in ((z + h + v / 2, .050), (z - v / 2, .064)):
            m.bloque(p(x + w / 2, q, .004), (w + a, .036, v), "yeso", .005, g, tono=por(YESO, 1.03), sin=("y+",))
    else:
        m.viga(p(x - .035, z + h + .010), p(x + w + .035, z + h + .012), .034, .026, tono=por(ALAMO, .70), caps=False)
    if reja and not malla.BAJO:
        for i in (1, 2):
            m.tubo(p(x + w * i / 3, z, -.028), p(x + w * i / 3, z + h, -.028), .0065, n=4, tono=por(ALAMO, .6), caps=(False, False))
        for i in (1, 2, 3):
            m.tubo(p(x, z + h * i / 4, -.026), p(x + w, z + h * i / 4, -.026), .0055, n=4, tono=por(ALAMO, .6), caps=(False, False))
    m.mancha(p(x + w / 2, z - .035, .01), "chorro", w * .5, .15, .45)


@pieza
def columna(m, c, h, r=.030, tono=YESO, madera=False):
    """La de la sede: campana al pie, caña fina, la bola blanca y el taco de madera que lleva la viga. madera = poste de álamo pintado, de una casa común."""
    c, t = V(c), terna(tono)
    if madera:
        m.bloque(c + ARRIBA * .025, (.085, .085, .05), "yeso", .008, tono=PIEDRA, sin=("z-",))
        m.torno(c + ARRIBA * .05, [(.022, 0), (.026, h * .3), (.019, h - .13), (.030, h - .09)], 8, "viga", por(ALAMO, .82))
        m.viga(c + V((-.075, 0, h - .022)), c + V((.075, 0, h - .022)), .044, .044, tono=por(ALAMO, .78))
        return
    p = [(1.75, 0), (1.70, .03), (1.20, .085), (1.0, .11), (.82, h - .185), (1.15, h - .170), (1.85, h - .120), (1.70, h - .070), (1.0, h - .045)]
    if malla.BAJO:
        p = [p[0], p[2], p[4], p[6], p[8]]
    m.torno(c, [(r * a, z) for a, z in p], 10, "yeso", t)
    m.bloque(c + ARRIBA * (h - .022), (r * 4.6, r * 2.4, .046), "yeso", .006, tono=por(t, 1.02))


# ---------- telas ----------
@pieza
def tapiz(m, o, d, w=.30, h=.44, reg="tapiz", sale=.018, monta=.075, tono=1.10, onda=.010):
    """Un tapiz entero que cuelga por encima de un borde. o = el medio del borde, afuera; monta = cuánto entra para adentro."""
    o, d = V(o), V(d).normalized()
    n = d.cross(ARRIBA)
    lw, lh = ancho_reg(reg), alto_reg(reg)
    nu, nv, f0 = 2 if malla.BAJO else 5, 3 if malla.BAJO else 8, m.r.uniform(0, 6)
    L = h + monta

    def f(i, j):
        s, a = i / nu, L * j / nv
        if a < monta:
            p = o - n * (monta - a) + ARRIBA * .016
        else:
            p = o - ARRIBA * (a - monta - .016) + n * (sale + onda * min(1, (a - monta) * 5) * (1 + math.sin(f0 + s * 9)))
        return p + d * (w * (s - .5)), uvr(reg, .006 + (lw - .012) * j / nv, .006 + (lh - .012) * s), por(tono, 1 + .06 * math.sin(f0 + s * 9))
    m.grilla(f, nu, nv, hacia=n + ARRIBA * .4)


@pieza
def alfombra(m, c, w=.42, l=.26, giro=0.0, reg="tapete", tono=1.12):
    """Extendida al sol sobre un techo, un poco arrugada. c = el medio."""
    c, a, b = V(c), V((math.cos(giro), math.sin(giro), 0)), V((-math.sin(giro), math.cos(giro), 0))
    n = 1 if malla.BAJO else 6
    lw, lh = ancho_reg(reg), alto_reg(reg)

    def f(i, j):
        s, t = i / n, j / n
        p = c + a * (w * (s - .5)) + b * (l * (t - .5))
        return p + ARRIBA * (.014 + (.006 * ruido(p, 9, 2) if n > 1 else 0)), uvr(reg, .006 + (lw - .012) * s, .006 + (lh - .012) * (1 - t)), terna(tono)
    m.grilla(f, n, n, hacia=ARRIBA)


@pieza
def rollo(m, a, b, r=.032, reg="tapete", tono=1.1):
    """Un tapiz enrollado."""
    m.tubo(a, b, r, r, 8, reg=reg, tono=tono)


@pieza
def sombra(m, a0, a1, c0, c1, palos=(), tono=1.0):
    """Lona cruda tendida: a = las puntas de adelante, c = las de atrás. palos = a qué puntas les va un palo hasta el suelo, con la altura de donde arranca."""
    from obra import lona_ancha
    lona_ancha(m, a0, a1, c0, c1, "lona", flecha=.035, fleco=.035, tono=tono)
    for p, z in palos:
        p = V(p)
        m.tubo((p.x, p.y, z), p + ARRIBA * .03, .014, .011, 6, tono=por(ALAMO, .8), caps=(False, True))


# ---------- cosas chicas ----------
@pieza
def tinaja(m, c, r=.05, vidriada=False, tono=None):
    """Cántaro panzón, de barro o vidriado de verde agua, como los partos."""
    t = tono or ((1.05, 1.05, 1.05) if vidriada else (1.02, .74, .52))
    m.torno(c, [(r * .55, 0), (r * .98, r * .85), (r * .95, r * 1.5), (r * .48, r * 2.1), (r * .62, r * 2.4), (r * .44, r * 2.36)], 10, "vidriado" if vidriada else "barro", por(t, m.r.uniform(.92, 1.08)))
    c = V(c)
    m.cara([c + V((math.cos(a) * r * .46, math.sin(a) * r * .46, r * 2.34)) for a in (math.pi * 2 * i / 6 for i in range(6))], [uvr("hueco", .1 + .01 * i, .05) for i in range(6)], ARRIBA, (.7, .7, .7))


@pieza
def escalera(m, x, y0, y1, z0, z1, ancho=.13, n=8, tono=ARENA, este=True, reino=False):
    """Escalones de barro macizo contra una pared, de sur a norte, con un bordecito escalonado del lado de afuera. reino = el borde pintado, como en la sede."""
    n = 5 if malla.BAJO else n
    for i in range(n):
        za, y = z0 + (z1 - z0) * (i + 1) / n, y0 + (y1 - y0) * (i + .5) / n
        m.bloque((x, y, (z0 + za) / 2), (ancho, abs(y1 - y0) / n + .002, za - z0), "barro", .008, tono=por(tono, m.r.uniform(.96, 1.06)), sin=("z-", "y+", "x-" if este else "x+"))
        m.bloque((x + (ancho / 2 - .012) * (1 if este else -1), y, za + .020), (.036, abs(y1 - y0) / n + .002, .048), "pintado" if reino else "barro", .007, tono=REINO if reino else por(tono, 1.10), sin=("z-",))
