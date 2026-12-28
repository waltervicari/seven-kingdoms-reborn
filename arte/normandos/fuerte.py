"""Fuerte normando de 3x3 celdas, como los de los años 1000 a 1100: una mota con torreón de piedra encalada, encerrada por un muro de bloques
grandes, con torres de tablones.

La silueta, los lugares y los colores salen de CAMP_A (I_FIRM.RES) y de la lámina de la enciclopedia: torre alta y clara al centro, girada, que
muestra dos caras, con una tapa de tablas casi plana sobre puntales; tres casetas de madera parda con techos de una sola caída, vencidos y con
tablillas que faltan; portón enorme de tablas grises con chapas herrumbradas, adelante a la derecha, entre dos lanzas clavadas como postes; un
manojo de lanzas y hachas gigantes contra el muro oeste, más altas que la torre, con la franja del reino al pie; y un escudo normando gigante
apoyado a la derecha del portón.
Cada parte es una función de este módulo, con la malla primero: la obra y el derrumbe las reconocen por el nombre. Las de la torre llevan
@en_la_torre: se arman derechas y con el centro en el origen, y el decorador las gira, las lleva a su lugar y les da el talud.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import functools
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import malla  # noqa: E402
import obra as O  # noqa: E402
import objetos as ob  # noqa: E402
import taller  # noqa: E402
from atlas import COMETA, PX, REG  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, ruido, uvr  # noqa: E402
from mathutils import Matrix  # noqa: E402

# muro: puntos (este, sur) de la cara de afuera, en sentido antihorario visto desde arriba, desde el portón hacia la derecha
RUTA = [(.98, .86), (1.24, .50), (1.33, -.02), (1.25, -.58), (.92, -1.04), (.40, -1.29), (-.19, -1.33), (-.77, -1.17), (-1.17, -.77), (-1.33, -.21), (-1.27, .38), (-1.00, .90),
        (-.56, 1.21), (-.06, 1.30), (.08, 1.30)]
GR = .26          # espesor
ALTO = .81
TORRE, GIRO = (.12, .19), 16      # centro del torreón y de la mota, y cuánto está girado: se le ven dos caras, como en el dibujo del mapa
PATIO, MOTA = .10, .42  # alturas del piso
GRIS_DEL_MURO = (.86, .77, .65)        # la piedra parda de la lámina: más clara que las casetas y más oscura que la torre
CAL = (1.22, 1.20, 1.16)               # la torre: caliza con restos de cal, lo más claro del fuerte


def curva(pts, n=8):
    """Catmull-Rom abierta por los puntos dados."""
    q = [V((x, -y, 0)) for x, y in pts]
    q = [q[0] * 2 - q[1]] + q + [q[-1] * 2 - q[-2]]
    r = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        for k in range(n):
            t = k / n
            r.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    r.append(q[-2])
    return r


def remuestrear(c, paso):
    L = [0]
    for a, b in zip(c, c[1:]):
        L.append(L[-1] + (b - a).length)
    n = round(L[-1] / paso)
    r, k = [], 0
    for i in range(n + 1):
        s = L[-1] * i / n
        while k < len(L) - 2 and L[k + 1] < s:
            k += 1
        t = (s - L[k]) / (L[k + 1] - L[k])
        r.append(c[k].lerp(c[k + 1], min(1, t)))
    return r, L[-1]


def franja(m, f, n, nv, paso, reg, hacia, **k):
    """Banda larga de un material que se repite cada pocas celdas: la corta donde se repite."""
    per = REG[reg][2] / PX
    por = max(1, int(per / paso))
    esc = per / por / paso            # apenas estirado, para que el corte caiga en un vértice
    i = 0
    while i < n:
        j = min(n, i + por)
        m.grilla(lambda a, b: (f(i + a, b)[0], uvr(reg, .002 + a * paso * esc * .995, f(i + a, b)[1]), f(i + a, b)[2]), j - i, nv, hacia=hacia, **k)
        i = j


def remendado(sem, cuanto):
    """Qué tablillas llevan pintura: casi todas, salvo los manchones donde se cambiaron por tablillas nuevas sin pintar."""
    return lambda f, x: ruido((x * 3.1, f * .16, sem), 1.0, sem) < .42 - cuanto


def alto_muro(f):
    """Bajo adelante, que se vea el patio; más alto atrás y contra el portón; y con un pedazo caído atrás a la izquierda, remendado con palos.
    f = recorrido, de 0 a 1."""
    atras = math.sin(math.pi * min(1, max(0, (f - .06) / .68))) ** 2
    return ALTO + .055 * ruido((f * 11, 0, 0), 1, 4) + .17 * atras + .14 * max(0, 1 - f / .05) + .12 * max(0, 1 - (1 - f) / .05) - .26 * math.exp(-((f - .47) / .035) ** 2)


# ---------- la muralla ----------
@pieza
def muralla(m):
    """Bloques grandes e irregulares. Devuelve lugar(s, z, fuera), en(s) y el largo: con eso se cuelga todo lo demás del muro."""
    c, L = remuestrear(curva(RUTA), .13)
    n = len(c) - 1
    nor = []
    for i in range(n + 1):
        t = (c[min(i + 1, n)] - c[max(i - 1, 0)]).normalized()
        nor.append(t.cross(ARRIBA) if t.cross(ARRIBA).dot(c[i]) > 0 else -t.cross(ARRIBA))
    return m.muro_piedra(c, nor, alto_muro, 3, (.25, .56), .060, .070, lambda f, z: por(GRIS_DEL_MURO, 1.10 - .12 * z), tosca=.85, dorso=GR, partir=.18)


@pieza
def coronamiento(m, en, T):
    """Las piedras toscas de arriba del muro, corridas y torcidas: unas cruzan todo el ancho, otras son dos."""
    x = 0.0
    while x < T:
        w = m.r.uniform(.17, .42)
        xm = min(x + w / 2, T)
        p, q = en(xm)
        z = alto_muro(xm / T)
        k = m.r.uniform(.42, .60)
        d = ARRIBA.cross(q)
        for a, b in ((0, k), (k, 1)) if m.r.random() < .45 else ((0, 1),):
            n = (ARRIBA + V((m.r.uniform(-.15, .15), m.r.uniform(-.15, .15), 0)) + q * (.22 if a == 0 else -.1)).normalized()
            e = (d - n * d.dot(n)).normalized()
            o = p + q * (.036 - (GR + .07) * (a + b) / 2) + ARRIBA * z
            m.laja(o, e, n.cross(e), n, w * .97, (GR + .07) * (b - a) * .97, m.r.uniform(.045, .090), por(GRIS_DEL_MURO, .90), tosca=.9)
        x += w


@pieza
def pie_del_muro(m, en, T):
    """Donde el muro toca la tierra: bloques caídos y medio enterrados, piedras rodadas y yuyos, a manchones. Que no termine en una raya."""
    for f in (.30, .56, .725, .818):
        p, q = en(T * f)
        a = m.r.uniform(-.5, .5)
        d = ARRIBA.cross(q)
        d = d * math.cos(a) + q * math.sin(a)
        n = (ARRIBA + q * m.r.uniform(.1, .5) + d * m.r.uniform(-.3, .3)).normalized()
        d = (d - n * d.dot(n)).normalized()
        w = m.r.uniform(.13, .22)
        m.laja(p + q * m.r.uniform(.15, .20) + ARRIBA * .002, d, n.cross(d), n, w, w * .68, .060, por(GRIS_DEL_MURO, .84), tosca=1.1)
    for _ in range(13):
        p, q = en(m.r.uniform(0, T))
        r = m.r.choice((.03, .04, .055)) * m.r.uniform(.85, 1.15)
        m.roca(p + q * (.09 + r * .4 + m.r.uniform(0, .07)) + ARRIBA * r * .08, r, .7, m.r.uniform(.55, .85))
    for _ in range(13):                      # las matas crecen juntas, no repartidas
        s = m.r.uniform(0, T)
        for _ in range(m.r.choice((2, 4, 6))):
            p, n = en(s + m.r.uniform(-.09, .09))
            q = p + n * m.r.uniform(.07, .17)
            ob.yuyo(m, (q.x, q.y, 0), m.r.uniform(.05, .13), 5)


@pieza
def remiendo(m, en, T):
    """Estacas atadas donde el muro se cayó."""
    for i in range(8):
        p, q = en(T * (.430 + .0110 * i))
        h = m.r.uniform(.90, 1.10)
        m.tubo(p - q * .10 + ARRIBA * .30, p - q * .08 + ARRIBA * h, .034, .030, 7, tono=m.r.uniform(1.0, 1.4), punta=.09, tono_punta=1.2)
    a, b = en(T * .424), en(T * .516)
    m.viga(a[0] - a[1] * .05 + ARRIBA * .82, b[0] - b[1] * .05 + ARRIBA * .80, .03, .05, tono=1.1)


@pieza
def patio_y_mota(m, en, T):
    """El piso de tierra clara del patio, barrido por el uso, y la loma de la torre."""
    pts = [en(T * i / 18)[0] - en(T * i / 18)[1] * GR * .8 + ARRIBA * PATIO for i in range(19)]
    cen = V((0, 0, PATIO))
    for a, b in zip(pts, pts[1:] + pts[:1]):
        m.cara([cen, a, b], [uvr("cesped", 1.1 + q.x * .8, .24 + q.y * .16) for q in (cen, a, b)], ARRIBA, (1.16, 1.12, 1.34))
    cx, cy = TORRE
    nu, nv = (14, 3) if malla.BAJO else (24, 4)

    def mota(i, j):
        a = 2 * math.pi * i / nu
        a_ = a if i < nu else 0
        t = j / nv
        r = .62 + .34 * t + .05 * ruido((math.cos(a_) * 1.4, math.sin(a_) * 1.4, t), 1.4, 3)
        z = PATIO - .03 + (MOTA - PATIO + .03) * (1 - t) ** .8 + .02 * ruido((math.cos(a_) * 3, math.sin(a_) * 3, t * 2), 1.3, 5)
        return V((cx + r * math.cos(a), cy + r * math.sin(a), z)), .03 + .40 * t, (1.0, .97, 1.12)
    franja(m, mota, nu, nv, 2 * math.pi * .72 / nu, "cesped", lambda p: V(((p[0] - cx) * .4, (p[1] - cy) * .4, 1)))
    m.cara([V((cx + .68 * math.cos(6.2832 * i / 12), cy + .68 * math.sin(6.2832 * i / 12), MOTA - .015)) for i in range(12)], [uvr("cesped", .7 + .5 * math.cos(6.2832 * i / 12), .24 + .2 * math.sin(6.2832 * i / 12)) for i in range(12)], ARRIBA, (1.0, .97, 1.08))


# ---------- la torre ----------
TW, TZ0, TZ1 = .78, MOTA - .05, 2.24        # ancho arriba, y desde y hasta dónde va la piedra
MEDIO = TW / 2
ENSANCHE = .15                              # cuánto más ancha es abajo: que pese


def en_la_torre(f):
    """La parte se arma derecha, con el centro del torreón en el origen; esto la gira, la lleva a su lugar y le da el talud."""
    @pieza
    @functools.wraps(f)
    def g(m, *a, **k):
        def talud(p):
            e = 1 + ENSANCHE * max(0, 1 - (p.z - TZ0) / (TZ1 - TZ0))
            return V((TORRE[0] + (p.x - TORRE[0]) * e, TORRE[1] + (p.y - TORRE[1]) * e, p.z))
        fuera, desde, sucio = m.M, len(m.P), len(m.manchas)
        m.M = fuera @ Matrix.Translation((*TORRE, 0)) @ Matrix.Rotation(math.radians(GIRO), 4, 'Z')
        try:
            return f(m, *a, **k)
        finally:
            m.M = fuera
            m.P[desde:] = [talud(p) for p in m.P[desde:]]
            m.manchas[sucio:] = [(talud(p), *q) for p, *q in m.manchas[sucio:]]      # si no, las chorreaduras quedan adentro del muro
    return g


def _caras():
    return O.lados(TW, TW)


@en_la_torre
def pie_torre(m):
    """Pie en talud, de piedra más tosca y más oscura."""
    for k, (o, d, L) in enumerate(_caras()):
        n = d.cross(ARRIBA)

        def pie(i, j):
            t, q = i / 6, j / 2
            e = .065 * (1 - q)
            return o + d * (-e + (L + 2 * e) * t) + n * e + ARRIBA * (TZ0 + .20 * q), uvr("mampo", k * 1.7 + L * t, .3 + .2 * (1 - q)), (1.30, 1.24, 1.15)
        m.grilla(pie, 6, 2, hacia=n)


@en_la_torre
def muros_torre(m):
    """Paños lisos y claros con contrafuertes en las esquinas, una moldura, aspilleras y ventanas de medio punto."""
    zp = TZ0 + .20
    for k, (o, d, L) in enumerate(_caras()):
        n = d.cross(ARRIBA)
        O.sillares(m, o, d, L, zp, TZ1, k * 1.37 + .30, paso=.28, tono=CAL)
        for x, an, alto in ((-.026, .150, TZ1 - .10), (L - .124, .150, TZ1 - .10)) + (((MEDIO - .05, .10, 1.24),) if k > 1 else ()):
            O.pilastra(m, o, d, x, an, zp - .02, alto, .034, k * 1.37 + 2.1)
        O.cordon(m, o, d, L, 1.26, .040, .032, 4, 1.12)
        if k == 0:
            O.aspillera(m, o, d, MEDIO - .16, .90, .16)
            O.aspillera(m, o, d, MEDIO + .17, 1.00, .16)
        elif k == 3:
            O.aspillera(m, o, d, MEDIO - .13, .96, .15)
        else:
            O.ventana_arco(m, o, d, MEDIO - .115, 1.56, .23, .21, 2)


@en_la_torre
def esquinas_torre(m):
    """Sillares largos y cortos, trabados, en las esquinas: el canto de la torre no es una raya."""
    for k, (o, d, L) in enumerate(_caras()):
        if k == 2:                             # la del nordeste no la ve nadie
            continue
        n = d.cross(ARRIBA)
        z, i = TZ0 + .22, k
        while z < TZ1 - .16:
            h = min(m.r.uniform(.10, .19), TZ1 - .11 - z)
            a, b = (.19, .11) if i % 2 else (.11, .19)
            m.bloque(o - d * .040 - n * -.048 + d * a / 2 - n * b / 2 + ARRIBA * (z + h / 2), (a, b, h * .96), "sillar", .012, math.atan2(d.y, d.x), jit=.006, tono=por(CAL, m.r.uniform(.91, 1.03)), sin=("z-", "x+", "y+") if h < .13 else ("z-",))
            z += h
            i += 1


@en_la_torre
def parapeto_torre(m):
    """Un antepecho con su cornisa y las almenas gastadas: las cuatro esquinas y una al medio de cada lado; a una le falta la piedra de arriba."""
    for k, (o, d, L) in enumerate(_caras()):
        n = d.cross(ARRIBA)
        g = math.atan2(d.y, d.x)
        O.cordon(m, o, d, L, TZ1 - .10, .050, .036, 4, 1.10)
        for i in range(3):                      # la hilada de arriba del muro, ancha: las almenas apoyan ahí
            m.bloque(o + d * (L * (i + .5) / 3) - n * .055 + ARRIBA * (TZ1 + .015), (L / 3 * .99, .170, .062), "sillar", .010, g, jit=.005, tono=por(CAL, m.r.uniform(.90, 1.02)), sin=("z-",))
        for x, w, e, alto in ((.085, .215, .215, .19), (L / 2 + m.r.uniform(-.015, .015), .185, .15, .19 if k != 3 else .09)):
            z = TZ1 + .045
            for q in range(1 if malla.BAJO or alto < .1 else 2):
                h = alto if malla.BAJO or alto < .1 else alto * (.55 if q == 0 else .45)
                m.bloque(o + d * (x + m.r.uniform(-.006, .006)) - n * (e / 2 - .022) + ARRIBA * (z + h / 2), (w * (1 - .06 * q), e * (1 - .06 * q), h * .98), "sillar", .014, g + m.r.uniform(-.03, .03), jit=.010, tono=por(CAL, m.r.uniform(.86, 1.02)), sin=("z-",))
                z += h
        for x in (.255, L - .255):
            m.mancha(o + d * x + n * .02 + ARRIBA * TZ1, "chorro", .06, .55, 1.0)
    m.cara([V((a * (MEDIO - .10), b * (MEDIO - .10), TZ1 + .02)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("hueco", .1, .05)] * 4, ARRIBA)


# la tapa: sale más del lado de las armas, como en la lámina, y se levanta apenas de ese lado y adelante
TAPA = (-.51, .45, -.47, .44)               # oeste, este, sur y norte
def z_tapa(x, y):
    return TZ1 + .345 - .060 * x / .5 - .035 * y / .45 - .035 * math.sin(math.pi * min(1, max(0, (x - TAPA[0]) / (TAPA[1] - TAPA[0])))) * math.sin(math.pi * min(1, max(0, (y - TAPA[2]) / (TAPA[3] - TAPA[2]))))


@en_la_torre
def puntales_torre(m):
    """Lo que sostiene la tapa: cuatro postes sobre las almenas y tornapuntas que salen del muro."""
    p = lambda x, y, dz=0.0: V((x, y, z_tapa(x, y) + dz))
    for x in (-MEDIO + .08, MEDIO - .08):
        for y in (-MEDIO + .08, MEDIO - .08):
            O.poste(m, V((x, y, TZ1 + .18)), p(x, y, -.045), .026, n=6, segs=1, tono=.95)
        m.viga(p(x, TAPA[2] + .015, -.047), p(x, TAPA[3] - .015, -.047), .040, .050, tono=.85)
    for x in (-.27, .27):
        m.viga(V((x, -MEDIO - .022, TZ1 - .19)), p(x * 1.05, TAPA[2] + .03, -.045), .030, .034, tono=.95, bisel=.15, caps=False)
    for y in (-.25, .22):
        m.viga(V((-MEDIO - .022, y, TZ1 - .24)), p(TAPA[0] + .03, y, -.045), .030, .034, tono=.95, bisel=.15, caps=False)
    m.viga(p(TAPA[0] + .035, TAPA[2] + .02, -.045), p(TAPA[0] + .035, TAPA[3] - .02, -.045), .034, .044, tono=.85)


@en_la_torre
def tapa_torre(m):
    """La tapa de la torre: tablas largas, casi plana, vencida al medio, con dos listones, unas piedras para que no se vuele y una tabla que falta.
    Devuelve de dónde sale el asta."""
    x0, x1, y0, y1 = TAPA
    p = lambda x, y, dz=0.0: V((x, y, z_tapa(x, y) + dz))
    for sg in (1, -1):                       # lo oscuro que se ve por las rendijas
        m.cara([p(x, y, -.018 if sg > 0 else -.024) for x, y in ((x0 + .05, y0 + .08), (x1 - .05, y0 + .08), (x1 - .05, y1 - .06), (x0 + .05, y1 - .06))], [uvr("hueco", .1, .05)] * 4, ARRIBA * sg, (.8, .8, .8))
    k = 11
    w = (x1 - x0) / k
    corte = -.02
    for i in range(k):
        for atras in (1, 0):                 # dos tiras de tablas: la de adelante monta sobre la de atrás
            x = x0 + w * (i + .5) + m.r.uniform(-.006, .006)
            falta, vieja = (i, atras) == (7, 0), (i, atras) in ((3, 0), (9, 1), (5, 1))
            a, b = (corte - .04, y1 + m.r.uniform(-.030, .025)) if atras else (y0 + m.r.uniform(-.040, .035), corte + .05 + m.r.uniform(-.03, .03))
            if falta:
                a = b - .16
            sube = .004 + m.r.uniform(0, .010) + (0 if atras else .014)
            gira = m.r.uniform(-.010, .010)
            tono, fila = m.r.uniform(.86, 1.16), m.r.choice((0, 2))
            m.tabla(p(x + gira, b, sube), p(x - gira, a, sube + (.0 if atras else .006)), w * (1.0 if i % 2 else .95), .024, ARRIBA, tono * 1.05 if vieja else tono * .80, fila=1 if vieja else fila, rota=.05 if (i, atras) in ((2, 0), (6, 0)) else 0, x=0.0 if vieja else 1.0)
    for y in (-.31, .27):
        m.viga(p(x0 - .02, y - .01, .040), p(x1 + .02, y + .01, .040), .044, .022, tono=1.0, segs=2, combado=.004)
    for x, y in ((-.30, -.23), (.24, .20), (.10, -.24)):
        m.roca(p(x, y, .036), m.r.uniform(.034, .046), .7, .66)
    return m.M @ p(.0, y1 - .08)


@en_la_torre
def balcones(m):
    """Dos balcones techados, al sur y al oeste, como en el dibujo del mapa."""
    for k, x, z in ((0, .265, 1.40), (3, MEDIO, 1.62)):
        o, d, L = _caras()[k]
        O.balcon(m, o, d, x, z, .36, .28, .17, .14, remendado(5 + k, .02), k + 1, MADERA)


@en_la_torre
def estandartes(m):
    o, d, L = _caras()[0]
    O.estandarte(m, o + d * .640 + d.cross(ARRIBA) * .055 + ARRIBA * 2.05, d, .185, .84)


@en_la_torre
def escalera_torre(m):
    """Puerta alta con escalera de madera, por el este."""
    o, d, L = _caras()[1]
    n = d.cross(ARRIBA)
    zd = .84
    p = lambda x, c, z: o + d * x + n * c + ARRIBA * z
    O.ventana_arco(m, o, d, .57, zd, .15, .27, 1)
    q = 4 if malla.BAJO else 6
    for i in range(q):
        t = (i + .7) / q
        x, z = .16 + .38 * t, PATIO + .16 + (zd - PATIO - .16) * t
        m.viga(p(x, .03, z), p(x, .19, z), .070, .016, reg="tabla", bisel=0)
    for c in (.04, .18):
        m.viga(p(.12, c, PATIO + .10), p(.55, c, zd - .03), .02, .045, tono=.8, bisel=0)
    m.viga(p(.52, .11, zd - .015), p(.78, .11, zd - .015), .18, .022, reg="tabla", bisel=0)
    for x in (.54, .76):
        O.poste(m, p(x, .18, PATIO), p(x, .18, zd + .16), .013, n=5, segs=1)


# ---------- las casetas ----------
MADERA = (1.12, .90, .72)          # tablas pardas, más oscuras que el muro: contra ellas se recorta la torre


@pieza
def techo_viejo(m, w, z_bajo, z_alto, vuelo, pinta, u, hund=.045, faltan=.05):
    """Tablillas de una sola caída, hacia el frente: el faldón vencido, tablillas que faltan, un listón cruzado y piedras que lo aprietan."""
    p = (z_alto - z_bajo) / w
    y0, y1 = -w / 2 - vuelo, w / 2 + vuelo * .6
    z0, z1 = z_bajo - p * vuelo, z_alto + p * vuelo * .6
    x = w / 2 + vuelo * .75
    lado = m.r.uniform(-.35, .35)                      # se venció más de un lado
    h = lambda q: -hund * math.sin(math.pi * min(1, max(0, (q.x + x) / (2 * x))) ** (1 + lado)) + .012 * ruido(q, 3.5, u) + .014 * ruido(q, 1.6, u + 2)
    m.tejado((-x, y0, z0), (x, y0, z0), (-x, y1, z1), (x, y1, z1), (1, 1, 1), h, pinta, u=u, grueso=.018, faltan=faltan, suelto=1.25)
    for s in (-1, 1):
        m.viga((s * (x - .004), y0 - .005, z0 - .006), (s * (x - .004), y1, z1 - .006), .020, .044, tono=m.r.uniform(.75, .95), bisel=.15)
    m.viga((-x - .01, y1, z1 + .004), (x + .01, y1, z1 + .010), .050, .030, tono=.8, bisel=.2, segs=2, combado=.004)
    m.viga((-x + .01, y0 + .02, z0 - .022), (x - .01, y0 + .02, z0 - .022), .024, .034, tono=.75, bisel=0, caps=False)
    pp = lambda xx, tt, e: (lambda a: a + ARRIBA * (h(a) + e))(V((xx, y0 + (y1 - y0) * tt, z0 + (z1 - z0) * tt)))
    for i in range(6):                                 # contra la cumbrera, una tabla abajo: si no, entre tablilla y tablilla se ve el pasto
        a, b = -x + x * i / 3, -x + x * (i + 1) / 3
        m.cara([pp(a, .82, -.012), pp(b, .82, -.012), pp(b, 1, -.012), pp(a, 1, -.012)], [uvr("hueco", .1, .05)] * 4, ARRIBA)
    t = m.r.uniform(.30, .42)
    q = pp
    for a, b in ((-x - .03, .02), (.02, x + .03)):     # el listón, en dos tramos: sigue la panza del techo
        m.viga(q(a, t, .030), q(b, t + .03, .034), .034, .020, tono=1.05)
    for xx, tt in ((m.r.uniform(-.7, -.3) * x, t - .07), (m.r.uniform(.2, .7) * x, t - .06)):
        m.roca(q(xx, tt, .026), m.r.uniform(.026, .036), .7, .66)


@pieza
def caseta(m, cx, cy, w, h, giro, sem, galeria, pend, abre=(0, 1, 3), aspa=(1, 3)):
    """Torre de vigilancia de tablones: cuatro postes, cajón de tablas, galería abierta y techo de una caída."""
    fuera = m.M
    m.M = fuera @ Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(math.radians(giro), 4, 'Z')
    zp = h - galeria                    # hasta acá llegan las tablas
    for k, (o, d, L) in enumerate(O.lados(w, w)):
        n = d.cross(ARRIBA)
        hue = [(L * .5 - .055, zp * .60, .11, .15)] if k in abre and zp > .8 else []
        O.pared_tablas(m, o, d, L, 0, zp, hue, u=.15 + .7 * k + .1 * sem, fila=(sem * 3 + k * 2) % 10, tono=MADERA)
        O.travesano(m, o, d, -.012, L + .012, zp - .035, .046)
        O.travesano(m, o, d, -.012, L + .012, .16, .044)
        if hue:
            a, b, c, e = hue[0]
            O.travesano(m, o, d, a - .03, a + c + .03, b - .016, .030, .032)
            O.travesano(m, o, d, a - .03, a + c + .03, b + e + .016, .030, .030)
            m.mancha(o + d * (a + c / 2) + n * .02 + ARRIBA * (b - .02), "chorro", .06, .25, .7)
        if k in aspa:
            O.travesano(m, o, d, .02, L - .02, .20, .036, .020, zb=zp * .52)
        m.cara([o - n * .10 + ARRIBA * zp, o + d * L - n * .10 + ARRIBA * zp, o + d * L - n * .10 + ARRIBA * (h - .02), o - n * .10 + ARRIBA * (h - .02)], [uvr("hueco", .1, .05)] * 4, n)
        O.travesano(m, o, d, 0, L, zp + .085, .026, .018)
    for sx in (-1, 1):
        for sy in (-1, 1):
            q = V((sx * w / 2, sy * w / 2, 0))
            O.poste(m, q - ARRIBA * .1, q + ARRIBA * (h + (pend * .9 if sy > 0 else 0) + .02), .030, n=6, segs=1)
            if sy < 0:                  # tornapuntas del alero
                m.viga(q + V((0, -.01, h - .13)), q + V((0, -.085, h)), .020, .024, tono=.8, caps=False, bisel=0)
    techo_viejo(m, w, h + .02, h + .02 + pend, .09, remendado(8, .08), .9 * sem)
    m.M = fuera


def casetas(m):
    """Las tres de la lámina: la alta contra las armas, la baja junto al portón y la del este."""
    caseta(m, -.75, .33, .46, 1.56, 7, 1, .24, .22)
    caseta(m, -.50, -.50, .44, 1.10, -8, 2, .21, .19)
    caseta(m, .91, -.08, .42, 1.34, 12, 3, .22, .19)


# ---------- el portón ----------
GA, GB = V((.07, -1.20, 0)), V((.93, -.77, 0))        # los dos extremos del cuerpo de piedra, por el medio
PIL, PROF, ZI = .130, .28, .76                        # pilar, espesor, y dónde arranca el arco
PIEDRA_PORTON = (1.10, 1.05, .97)


def _porton():
    d = (GB - GA).normalized()
    n = d.cross(ARRIBA)
    return d, n, (GB - GA).length, lambda x, z, c=0.0: GA + d * x + ARRIBA * z + n * c


@pieza
def arco_porton(m):
    """El cuerpo de mampostería: por arriba sigue la curva del arco, como en el dibujo original."""
    d, n, L, p = _porton()
    g = math.atan2(d.y, d.x)
    luz = L - 2 * PIL
    R = luz / 2
    H = ZI + R + .17
    k = 6 if malla.BAJO else 12
    corona = R + .155
    tapa = lambda x: ZI + .10 + math.sqrt(max(0.0, corona * corona - (x - L / 2) ** 2)) * .93 if abs(x - L / 2) < corona else ZI + .10
    xs = [0, PIL * .5] + [PIL + R * (1 - math.cos(math.pi * i / k)) for i in range(k + 1)] + [L - PIL * .5, L]
    aro = lambda x: ZI + math.sqrt(max(0.0, R * R - (x - L / 2) ** 2)) if PIL - 1e-6 <= x <= PIL + luz + 1e-6 else 0.0
    for s, c in ((1, PROF / 2), (-1, -PROF / 2)):
        dd = d if s > 0 else -d
        base = p(0 if s > 0 else L, 0, c)
        for x0, x1 in zip(xs, xs[1:]):
            dentro = x0 >= PIL - 1e-6 and x1 <= PIL + luz + 1e-6
            b0, b1 = (aro(x0), aro(x1)) if dentro else (0, 0)
            zz = [b0, b1, tapa(x1), tapa(x0)]
            m.cara([base + dd * x + ARRIBA * z for x, z in zip((x0, x1, x1, x0), zz)], [uvr("sillar", 5.1 + x, .01 + max(0, H - z) * .72) for x, z in zip((x0, x1, x1, x0), zz)], n * s, PIEDRA_PORTON)
    for x, s in ((0, -1), (L, 1)):
        O.sillares(m, p(x, 0, PROF / 2 if s > 0 else -PROF / 2), n * -s, PROF, 0, tapa(x), 6.3 + x, paso=.4, tono=PIEDRA_PORTON)
    # la cresta: bloques toscos como los del muro, de a dos en el espesor, que siguen la curva
    q = 7
    for i in range(q):
        x0, x1 = -.02 + (L + .04) * i / q, -.02 + (L + .04) * (i + 1) / q
        a, b = p(x0, tapa(min(L, max(0, x0)))), p(x1, tapa(min(L, max(0, x1))))
        e = (b - a).normalized()
        arr = n.cross(e)
        arr = arr if arr.z > 0 else -arr
        cor = m.r.uniform(.40, .60)
        for y0, y1 in ((0, cor), (cor, 1)):
            nn = (arr + e * m.r.uniform(-.07, .07) + n * m.r.uniform(-.08, .08)).normalized()
            ee = (e - nn * e.dot(nn)).normalized()
            m.laja((a + b) / 2 + n * ((PROF + .05) * (.5 - (y0 + y1) / 2)) + arr * .004, ee, nn.cross(ee), nn, (b - a).length * 1.06, (PROF + .05) * (y1 - y0) * .99, m.r.uniform(.040, .062), por(PIEDRA_PORTON, m.r.uniform(.90, 1.04)), tosca=.7)
    for x in (PIL, PIL + luz):
        s = 1 if x < L / 2 else -1
        m.cara([p(x, 0, PROF / 2), p(x, 0, -PROF / 2), p(x, ZI, -PROF / 2), p(x, ZI, PROF / 2)], [uvr("roca", .1, .5), uvr("roca", .1 + PROF, .5), uvr("roca", .1 + PROF, .02), uvr("roca", .1, .02)], d * s, (.95, .90, .82))
    # sillares de esquina y dovelas
    q = 5 if malla.BAJO else 7
    for x, s in ((0, 1), (L, -1), (PIL, -1), (PIL + luz, 1)):
        for i in range(q):
            hh = (ZI if x in (PIL, PIL + luz) else tapa(0)) / q
            an = .088 if (i + (s > 0)) % 2 else .056
            m.bloque(p(x + s * (an / 2 - .010), hh * (i + .5), PROF / 2 - .012), (an, .054, hh * .95), "sillar", .011, g, jit=.005, tono=por(PIEDRA_PORTON, m.r.uniform(.86, 1.10)), sin=("y+",))
    k = 9 if malla.BAJO else 11
    for i in range(k):
        an = math.pi * (i + .5) / k
        gr = .100
        B = Matrix((d * math.sin(an) + ARRIBA * math.cos(an), -n, ARRIBA * math.sin(an) - d * math.cos(an))).transposed().to_4x4()
        m.bloque(p(L / 2 - math.cos(an) * (R + gr / 2 - .012), ZI + math.sin(an) * (R + gr / 2 - .012), PROF / 2 + .006), (math.pi * (R + gr / 2) / k * .97, .07, gr * m.r.uniform(.92, 1.12)), "sillar", .011, base=B, tono=por(PIEDRA_PORTON, m.r.uniform(.94, 1.16)), jit=.005, sin=("y+", "z-"))


@pieza
def hojas(m):
    """Las hojas de tablas grises, casi blancas de tan viejas, con sus chapas y la banda del reino."""
    d, n, L, p = _porton()
    f = PROF / 2 - .060
    O.hojas_porton(m, p(PIL, 0, f), p(L - PIL, 0, f), n, ZI, ZI + (L - 2 * PIL) / 2, abierta=.12, tono=2.0, banda=(.18, .34), chapas=(.60, .21))


@pieza
def postes_porton(m):
    """Los dos postes son lanzas, con su vaina de chapa herrumbrada y vueltas de soga."""
    d, n, L, p = _porton()
    for x, h in ((-.070, 1.50), (L + .070, 1.84)):
        q = p(x, 0, .18)
        O.lanza(m, q, h, .74, .215, .062, vaina=.32)
        for i in range(1 if malla.BAJO else 3):                    # vendas del color del reino
            a = (.98, .13) if malla.BAJO else (.98 + .045 * i, .046)
            m.tubo(q + ARRIBA * a[0], q + ARRIBA * (a[0] + a[1]), .080, .077, 8, reg="manto", tono=m.r.uniform(.85, 1.05), caps=(False, False))
        for z in (.40, .47, .76):
            O.atadura(m, q + ARRIBA * z, .076)
        O.piedras_al_pie(m, [q + V((math.cos(t) * .08, math.sin(t) * .08, 0)) for t in (.3, 2.6, 4.6)], m.r, (.030, .050))


# ---------- las armas y los escudos ----------
# (arma, en qué punto del muro, alto del asta, largo del hierro, ancho (en el hacha, el de una hoja), cuánto se inclina al este y al norte): apretadas contra el muro oeste y más
# altas que la torre. El hacha chica, adelante y sola; la doble, enorme, atrás; las lanzas se abren en abanico para que ninguna tape a otra
ARMAS = [("lanza", .586, 2.10, .72, .21, .045, .02), ("lanza", .620, 2.50, .76, .22, .050, .01), ("lanza", .655, 2.74, .80, .23, -.085, .0), ("hacha", .690, 2.90, .96, .46, .034, .0),
         ("lanza", .722, 1.90, .72, .21, -.120, -.01), ("lanza", .752, 1.92, .72, .21, .050, -.01), ("hacha", .786, 1.72, .68, .35, -.040, -.02)]


@pieza
def hoja_de_hacha(m, c, eje, ancha, alto, sale):
    """Las dos hojas de un hacha doble: cuello angosto contra el palo, cuernos hacia arriba y hacia abajo, panza al medio y bisel hasta el filo."""
    c, eje = V(c), V(eje).normalized()
    a = V(ancha) - eje * eje.dot(V(ancha))
    a.normalize()
    n = eje.cross(a)
    lw, lh = REG["hacha"][2] / PX, REG["hacha"][3] / PX
    ts, ns = ((0, .45, .85, 1), 4) if malla.BAJO else ((0, .22, .45, .67, .85, 1), 10)
    k = len(ts) - 1
    for sg in (-1, 1):
        t0 = m.r.uniform(.94, 1.10)

        def f(i, j, sn):
            t, s = ts[i], j / ns * 2 - 1
            media = alto * (.13 + .37 * t ** 1.8)
            x = .03 + (sale - .03) * t * (1 - .17 * s * s * t)
            e = 0 if t == 1 else (.034 * (1 - t) ** .7 + .005) * (1 - .3 * s * s)
            return c + a * (sg * x) + eje * (media * s + alto * .03 * t * t) + n * (sn * e), uvr("hacha", .008 + t * (lw - .016), .008 + (1 - s) / 2 * (lh - .016)), (t0, t0, t0)
        for sn in (-1, 1):
            m.grilla(lambda i, j: f(i, j, sn), k, ns, hacia=n * sn)
        for j, s in ((0, -1), (ns, 1)):         # el canto de arriba y el de abajo
            for i in range(k):
                q = [f(i, j, 1), f(i, j, -1), f(i + 1, j, -1), f(i + 1, j, 1)]
                m.cara([e[0] for e in q][:3 if i == k - 1 else 4], [e[1] for e in q][:3 if i == k - 1 else 4], eje * s, (t0 * .8,) * 3)


@pieza
def hacha_gigante(m, p, alto, hoja, sale, r, inclina, frente):
    """Un hacha doble parada: el palo, el ojo de hierro que lo abraza, las dos hojas y una punta."""
    p = V(p)
    top = p + V((*inclina, 1)) * alto
    eje = (top - p).normalized()
    m.tubo(p - eje * .03, top, r * 1.12, r * .90, 8, segs=3, combado=.012, tono=m.r.uniform(.95, 1.2), caps=(False, False))
    medio = top - eje * hoja * .36
    h = hoja * .36
    m.torno(medio - eje * h / 2, [(r * .95, 0), (r * 1.42, .015), (r * 1.30, h * .5), (r * 1.42, h - .015), (r * .95, h)], 10, "acero", .82, giro=eje.to_track_quat('Z', 'Y').to_matrix())
    m.torno(top - eje * .05, [(r * .95, 0), (r * 1.22, .012), (r * 1.10, .06), (r * .55, .10), (.0005, .115)], 8, "acero", .82, giro=eje.to_track_quat('Z', 'Y').to_matrix())
    O.hoja_lanza(m, top + eje * .02, eje, frente, hoja * .38, sale * .30)
    hoja_de_hacha(m, medio, eje, frente, hoja, sale)


@pieza
def armas(m, en, T):
    """Lo más propio del fuerte original: el manojo de lanzas y hachas gigantes del oeste, atadas con varas."""
    pies = []
    for arma, f, h, hoja, ancho, ix, iy in ARMAS:
        p, n = en(T * f)
        g = m.r.uniform(-.22, .22)
        q = p + n * .115
        if arma == "hacha":
            hacha_gigante(m, q, h, hoja, ancho, .050, (ix, iy), (math.cos(g), math.sin(g), 0))
        else:
            O.lanza(m, q, h, hoja, ancho, .050, (ix, iy), (math.cos(g), math.sin(g), 0))
        pies.append((q, n, V((ix, iy, 1))))
    for z in (.62, 1.24):
        for (p, a, e), (q, b, f) in zip(pies, pies[1:]):
            u, v = p + e * z + a * .045, q + f * z + b * .045
            s = (v - u) * .06
            m.tubo(u - s + ARRIBA * m.r.uniform(-.02, .02), v + s + ARRIBA * m.r.uniform(-.02, .02), .023, .020, 6, tono=m.r.uniform(.9, 1.3))
        for p, a, e in pies:
            O.atadura(m, p + e * (z - .025), .063)


@pieza
def franja_del_reino(m, en, T):
    """La franja del color del reino que en el dibujo del mapa corre al pie de las armas: tres paños lisos colgados de una vara, contra la piedra."""
    fs = (.742, .790, .838, .888)
    z = .60
    for a, b in zip(fs, fs[1:]):
        (p, np), (q, nq) = en(T * a), en(T * b)
        p, q, n = p + np * .118, q + nq * .118, (np + nq).normalized()
        e = (q - p).normalized()
        m.tubo(p - e * .03 + ARRIBA * (z + .01), q + e * .03 + ARRIBA * (z + .01), .016, .014, 6, tono=1.15)
        O.colgadura(m, (p + q) / 2 + n * .004 + ARRIBA * z, e, (q - p).length * .97, m.r.uniform(.35, .42), n=n, rota=.16, vara=False, dorso=False)


@pieza
def escudo_gigante(m):
    """Apoyado contra el poste y el muro, a la derecha del portón. Va por delante del poste: así se ve entero desde cualquier lado del mapa."""
    c, n, alto, ladea, ancho, comba = V((1.32, -.80, .565)), V((.26, -.90, .33)).normalized(), 1.12, -.05, .62, .05
    O.escudo_cometa(m, c, n, alto, "escudon", ladea, "acero", clavos=20, ancho=ancho, comba=comba)
    # el dorso de tablas, que se ve por arriba del muro
    a = ARRIBA.cross(n).normalized()
    b = n.cross(a)
    a, b = a * math.cos(ladea) + b * math.sin(ladea), b * math.cos(ladea) - a * math.sin(ladea)
    perf = [COMETA[i] for i in (0, 2, 4, 6, 9)]
    m.grilla(lambda i, j: (c + b * (alto * (.5 - perf[j][0])) + a * (alto * ancho / 2 * perf[j][1] * (i - 1)) + n * (comba * alto * (2 * (1 - ((i - 1) * perf[j][1]) ** 2) + .7 * math.sin(math.pi * perf[j][0])) - .012),
                           uvr("tablon", .1 + alto * perf[j][0], .28 + .26 * perf[j][1] * (i - 1)), (.75, .68, .60)), 2, 4, hacia=-n)


@pieza
def escudos_guardia(m, lugar, en, T):
    for f, reg in ((.926, "cometa"), (.966, "cometa2")):
        O.escudo_cometa(m, lugar(T * f, .43, .080), en(T * f)[1] + ARRIBA * .12, .42, reg, m.r.uniform(-.13, .13))


# ---------- lo que se usa ----------
@pieza
def patio(m):
    """Lo de adentro, y poco, para que se vea despejado. Devuelve de dónde sale el humo del fogón."""
    z = PATIO
    ob.barril(m, (.50, -.62, z), .050, .12)
    ob.barril(m, (.60, -.53, z), .050, .12)
    f = V((.62, .72, z))
    for i in range(6):
        a = 2 * math.pi * i / 6
        m.roca(f + V((math.cos(a) * .07, math.sin(a) * .07, .008)), .028, .7, .5)
    for a in (.5, 2.6, 4.7):
        m.tubo(f + V((math.cos(a) * .10, math.sin(a) * .10, 0)), f + V((0, 0, .24)), .008, n=4)
    m.torno(f + ARRIBA * .07, [(.012, 0), (.040, .012), (.048, .04), (.040, .065), (.044, .072)], 8, "hierro", .7)
    return f + ARRIBA * .32


def antorcha(m, p, n):
    """Soporte de hierro; la llama y la luz las pone Godot. Devuelve la punta."""
    n = V(n).normalized()
    m.viga(p, p + n * .06 + ARRIBA * .01, .012, .012, reg="hierro", bisel=0)
    a = p + n * .06 + ARRIBA * -.05
    m.tubo(a, a + ARRIBA * .13 + n * .012, .011, .014, 6, tono=.8)
    m.torno(a + ARRIBA * .115 + n * .012, [(.014, 0), (.026, .02), (.03, .045), (.024, .045), (.012, .02)], 8, "hierro", 1.0)
    m.mancha(a + ARRIBA * .30 - n * .04, "hollin", .13, 0, .8)
    return a + ARRIBA * .165 + n * .012


@pieza
def lenera(m):
    """La leña de la guardia, contra el muro del sudoeste, con el tocón y el hacha."""
    ob.lena(m, (-.96, -1.30, 0), -.88, .24, 6, .028)
    ob.tocon(m, (-.66, -1.45, 0), .055)
    for _ in range(5):
        a, r = m.r.uniform(0, 6.28), m.r.uniform(.09, .16)
        q = V((-.66 + r * math.cos(a), -1.45 + r * math.sin(a), .012))
        e = V((math.cos(a * 3), math.sin(a * 3), 0)) * .04
        m.viga(q - e, q + e, .030, .018, bisel=0, tono=1.5)


@pieza
def barriles(m):
    """Junto al poste del portón, lo que quedó de la última descarga."""
    ob.barril(m, (-.19, -1.44, 0), .064, .150)
    ob.barril(m, (-.35, -1.42, 0), .058, .135)
    ob.barril(m, (-.33, -1.545, 0), .055, .13, acostado=1.45)


@pieza
def umbral(m):
    """Tablas y lajas tiradas sobre el barro donde pasan todos: la huella del portón."""
    d, n, L, p = _porton()
    for x, c, la, g in ((.50, .255, .60, .03), (.47, .365, .54, -.05), (.52, .475, .42, .06)):
        e = d * math.cos(g) + n * math.sin(g)
        o = p(x, .006, c)
        m.tabla(o - e * la / 2, o + e * la / 2, .100, .022, ARRIBA + n * m.r.uniform(-.05, .05), (.98, .86, .72), rota=.03)
    for x, c, w in ((.15, .29, .16), (.78, .53, .15), (.24, .45, .12)):
        m.laja(p(x, .008, c), d, n, ARRIBA, w, w * .8, .020, (.80, .74, .65), tosca=1.0)


@pieza
def asta(m, top):
    O.poste(m, top - ARRIBA * .22, top + ARRIBA * .62, .013, 1.0, n=6)
    m.torno(top + ARRIBA * .61, [(.010, 0), (.020, .015), (.016, .035), (.001, .08)], 7, "hierro", 1.6)


LUGARES = {}        # lo que Godot agrega, para la escena: lo deja armar()


def armar():
    m = Malla(300)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    lugar, en, T = muralla(m)
    coronamiento(m, en, T); van("muro")
    pie_del_muro(m, en, T)
    remiendo(m, en, T)
    patio_y_mota(m, en, T); van("pie, remiendo y piso")
    pie_torre(m)
    muros_torre(m); van("torre")
    esquinas_torre(m)
    parapeto_torre(m); van("esquinas y almenas")
    puntales_torre(m)
    top = tapa_torre(m); van("su tapa")
    balcones(m)
    estandartes(m)
    escalera_torre(m); van("balcones y escalera")
    casetas(m); van("casetas")
    arco_porton(m); van("arco")
    hojas(m); van("hojas")
    postes_porton(m); van("postes")
    armas(m, en, T); van("armas")
    franja_del_reino(m, en, T); van("franja")
    escudo_gigante(m)
    escudos_guardia(m, lugar, en, T); van("escudos")
    fogon = patio(m); van("patio")
    lenera(m)
    barriles(m)
    umbral(m); van("afuera")
    d, n, L, p = _porton()
    puntas = [antorcha(m, p(x, .84, .15), n) for x in (.065, L - .065)]
    asta(m, top); van("antorchas y asta")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 3, .012, rayos=32)
    LUGARES.update({"Antorcha1": puntas[0], "Antorcha2": puntas[1], "Fogon": fogon, "asta": top})
    return {"fuerte": m}


def bandera():
    ob.bandera().objeto("bandera", "normando_viento").location = bandera_en() + V((.012, 0, 0))


def bandera_en():
    return LUGARES["asta"] + ARRIBA * .42


if __name__ == "__main__":
    import fuerte_obra
    # lo que va agarrado de una pieza: la bandera cae con su asta; las antorchas y el humo del fogón se apagan apenas se mueve la suya
    fuerte_obra.PRENDIDOS = lambda: {"bandera": (bandera_en(), True), **{n: (LUGARES[n], False) for n in ("Antorcha1", "Antorcha2", "Fogon")}}
    taller.sacar("fuerte", armar, (1024, 1024), 3, extras=bandera, obras=taller.con_obra({"fuerte": fuerte_obra}, sys.modules[__name__], O, ob))
    taller.anotar("edificios/edificio5.tscn", {k: v for k, v in LUGARES.items() if k != "asta"})
