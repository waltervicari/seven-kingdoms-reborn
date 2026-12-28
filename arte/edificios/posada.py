"""La posada: 3x3 casilleros, la misma para todas las naciones. Una taberna de cuento, gorda y torcida: una casa alta al lado de una terraza ancha.

La silueta, los lugares y los colores salen de INN (I_FIRM.RES) y de la lámina de la enciclopedia: la casa, con la planta baja de piedra encalada en
talud, más ancha abajo; arriba, tablas, con el frente blanqueado, la ventana grande en su marco de madera con forma de ataúd y, al costado, tres
ventanucos en marcos inclinados; el techo de tablones enormes y curvos que bajan de la cumbrera al alero, montados uno sobre otro; la chimenea con su
banda; la terraza sobre arcos, con tres escalones que dan la vuelta por el sur y el este, la baranda y las dos bolas blancas en las esquinas; y los
dos carteles, el del frente inclinado sobre dos ménsulas y el de atrás colgado de su marco. En el dibujo del mapa se le ven el frente y
el costado este.

Todo se arma derecho, con el frente al sur, y BASE lo gira y lo lleva a su lugar. Cada parte es una función de este módulo, con la malla primero y el
material y el tono como parámetros: la variante de una etnia cambia eso y no el edificio. Cada piedra, viga, tabla y tablón va suelto y apoyado.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import functools
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "normandos"))
import malla  # noqa: E402
import obra as O  # noqa: E402
import objetos as ob  # noqa: E402
import taller  # noqa: E402
from atlas import PX, REG, RENGLON  # noqa: E402
from malla import ARRIBA, GRIS, Malla, V, pieza, por, ruido, terna, uvr  # noqa: E402
from mathutils import Matrix  # noqa: E402

GIRO, LUGAR = -27, (.07, -.23)              # el frente mira al sur-sudoeste, y se ve también el costado este
BASE = Matrix.Translation((*LUGAR, 0)) @ Matrix.Rotation(math.radians(GIRO), 4, 'Z')
# en los ejes de la posada: u a lo largo del frente, v hacia el fondo
CU, CV = -.55, -.02                         # el centro de la casa
W, D, PB = 1.00, 1.08, .84                  # planta baja: ancho y fondo arriba, y alto
TALUD = .085                                # cuánto más ancha es abajo, de cada lado
W2, D2 = .92, 1.00                          # planta alta
ZR, VUELO, CAE = 2.25, .15, .66             # cumbrera, cuánto sale el alero y cuánto baja el techo hasta su punta
MEDIA = W2 / 2 + VUELO
TU0, TU1, TV0, TV1, TZ = -.05, .73, -.36, .53, .70      # la terraza, y el alto de su piso
PASO, ALZA = .105, .085                     # los tres escalones que dan la vuelta
SUBE = (.04, .34)                           # por dónde se sube del este: un corte en la terraza, de v a v
PIL = .13                                   # los pilares de las bolas

# materiales: lo que cambia cada etnia
CAL = (1.62, 1.50, 1.28)                    # la piedra encalada
REVOQUE = (1.20, 1.17, 1.08)
CANTO = (1.30, 1.24, 1.14)                  # escalones, cornisas y pilares
BLANCO = (1.52, 1.64, 2.0)                  # las bolas: lo más claro. El revoque es amarillento: con esto queda casi blanco
BLANQUEADA = (2.0, 1.90, 1.62)              # las tablas del frente, a la cal
VIEJA = (.70, .58, .49)                     # madera oscura: costados y terraza
TECHO = (.74, .58, .48)
TINTA = (.24, .15, .10)                     # el contorno de los dibujos de los carteles
MARCO = (1.62, 1.16, .80)                   # madera clara: ventanas y carteles
OSCURA = (.92, .74, .60)                    # vigas y postes
PALIDA = (1.55, 1.42, 1.22)                 # lo que en el dibujo es la raya clara de la baranda
LUZ = (2.0, 1.22, .40)                      # pergamino con una vela atrás
ADENTRO = (1.80, 1.00, .42)                 # pared de adentro, a la luz del hogar


def en_la_posada(f):
    """La parte se arma derecha, en los ejes de la posada; esto la gira y la lleva a su lugar."""
    @pieza
    @functools.wraps(f)
    def g(m, *a, **k):
        fuera = m.M
        m.M = fuera @ BASE
        try:
            return f(m, *a, **k)
        finally:
            m.M = fuera
    return g


def con_talud(f):
    """Lo de la planta baja se arma a plomo, y esto lo abre hacia el pie: las piedras, la puerta y su arco van juntos."""
    @functools.wraps(f)
    def g(m, *a, **k):
        desde, sucio, vuelta = len(m.P), len(m.manchas), BASE.inverted()

        def abre(p):
            q = vuelta @ p
            e = TALUD * max(0.0, 1 - max(0.0, q.z) / PB) ** 1.35
            q.x += e * max(-1.1, min(1.1, (q.x - CU) / (W / 2)))
            q.y += e * max(-1.1, min(1.1, (q.y - CV) / (D / 2)))
            return BASE @ q
        r = f(m, *a, **k)
        m.P[desde:] = [abre(p) for p in m.P[desde:]]
        m.manchas[sucio:] = [(abre(p), *q) for p, *q in m.manchas[sucio:]]
        return r
    return g


def paredes(w, d):
    return O.lados(w, d, CU, CV)


def z_techo(du):
    """El perfil del techo, por abajo de los tablones: redondo en la cumbrera, empinado y apenas abierto en el alero."""
    a = .11
    q = (math.sqrt((du / MEDIA) ** 2 + a * a) - a) / (math.sqrt(1 + a * a) - a)
    return ZR - CAE * (1.28 * q - .28 * q * q)


def afuera_techo(du):
    e = .004
    return V((-(z_techo(du + e) - z_techo(du - e)) / (2 * e), 0, 1)).normalized()


def moldura(m, o, d, L, z, sale, h, piezas, tono, reg="sillar"):
    """Hilada de lajas que sale de la pared: la línea clara que separa los pisos."""
    n = d.cross(ARRIBA)
    for i in range(piezas):
        m.bloque(o + d * (L * (i + .5) / piezas) + n * (sale / 2 - .01) + ARRIBA * z, (L / piezas - .004, sale + .02, h * m.r.uniform(.88, 1.10)), reg, .010, math.atan2(d.y, d.x),
                 tono=por(tono, m.r.uniform(.84, 1.04)), jit=.004, sin=("y+",))


# ---------- la planta baja ----------
PUERTA_W, HOMBRO = .36, .40                 # luz de la puerta, y dónde arranca su arco


@en_la_posada
@con_talud
def muros_bajos(m, reg="revoque", tono=REVOQUE, piedra=CAL):
    """Paredes encaladas y, asomando, las piedras: grandes, en hiladas desparejas, con la cal gastada en algunas."""
    alto = HOMBRO + PUERTA_W / 2
    for k, (o, d, L) in enumerate(paredes(W, D)):
        n = d.cross(ARRIBA)
        hueco = [(L / 2 - PUERTA_W / 2, 0, PUERTA_W, alto)] if k == 0 else []
        m.muro(o, d, L, PB, reg, hueco, paso=.30, fondo=.17, tono=tono, vacio=True)
        for x, z, w, h in hueco:                 # el fondo de la entrada, a la luz del hogar
            q = [o + d * (x + a * w) - n * .165 + ARRIBA * (z + b * h) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
            m.cara(q, [uvr("lona", .3 + a * w, .05 + (1 - b) * h * .9) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))], n, (2.0, 1.22, .46))
            for i in range(3):
                e = o + d * (L / 2) - n * (.140 - .058 * i) + ARRIBA * .030
                m.tabla(e - d * (w / 2 - .004), e + d * (w / 2 - .004), .054, .020, ARRIBA, por(MARCO, .95))
        # las piedras: todas al frente y en la punta que asoma del este; atrás, donde no mira nadie, pocas y grandes
        filas, ancho, hasta = (5, (.15, .30), L) if k == 0 else (5, (.15, .24), .22) if k == 1 else (3, (.30, .46), L)
        z = .0
        for f in range(filas):
            h = PB / filas * m.r.uniform(.88, 1.12) if f < filas - 1 else PB - z
            x = m.r.uniform(-.04, .04)
            while x < hasta - .04:
                w = m.r.uniform(*ancho)
                w = hasta - x if hasta - x - w < ancho[0] * .6 else w
                falta, gasta, sale = m.r.random() < .16, m.r.random(), m.r.uniform(.020, .038)
                t = por(piedra, (.70, .64, .57) if gasta < .13 else (.88, .85, .80) if gasta < .36 else 1.0)
                x0, x1 = max(.02, x), min(L - .02, x + w)
                c = L / 2
                tapa = k == 0 and x1 > c - PUERTA_W / 2 - .085 and x0 < c + PUERTA_W / 2 + .085 and z < alto + .06
                if tapa and x0 < c - PUERTA_W / 2 - .15:
                    x1, tapa = min(x1, c - PUERTA_W / 2 - .085), False
                elif tapa and x1 > c + PUERTA_W / 2 + .15:
                    x0, tapa = max(x0, c + PUERTA_W / 2 + .085), False
                if not falta and not tapa and x1 - x0 > .06:
                    m.laja(o + d * ((x0 + x1) / 2) + ARRIBA * (z + h / 2), d, ARRIBA, n, x1 - x0 - .012, h - .012, sale, t, tosca=.9)
                x += w
            z += h


@en_la_posada
@con_talud
def esquinas(m, tono=CAL):
    """Sillares grandes, largos y cortos, que traban las esquinas."""
    for (u, v), su, sv in (((CU - W / 2, CV - D / 2), 1, 1), ((CU + W / 2, CV - D / 2), -1, 1), ((CU - W / 2, CV + D / 2), 1, -1), ((CU + W / 2, CV + D / 2), -1, -1)):
        z, i = -.01, 0
        while z < PB - .02:
            h = min(m.r.uniform(.12, .19), PB - z)
            a, b = (.24, .14) if i % 2 else (.14, .24)
            m.bloque((u + su * (a / 2 - .038), v + sv * (b / 2 - .038), z + h / 2), (a, b, h - .008), "roca", .020, m.r.uniform(-.04, .04), jit=.010, tono=por(por(tono, (.96, .92, .84)), m.r.uniform(.84, 1.06)),
                     sin=("x+" if su > 0 else "x-", "y+" if sv > 0 else "y-", "z-"))
            z += h
            i += 1


@en_la_posada
@con_talud
def puerta(m, tono=(2.0, 1.48, .92), piedra=CAL, herraje="hierro"):
    """Dos hojas en arco, abiertas de par en par, con el umbral gastado y un arco de dovelas gruesas."""
    o, d, L = paredes(W, D)[0]
    n = d.cross(ARRIBA)
    r, c = PUERTA_W / 2, L / 2
    p = lambda x, z, e=0.0: o + d * (c + x) + ARRIBA * z + n * e
    k = 5 if malla.BAJO else 7
    for i in range(k):
        an, g = math.pi * (i + .5) / k, .085 * (1.18 if i == k // 2 else 1)
        B = Matrix((d * math.sin(an) + ARRIBA * math.cos(an), -n, ARRIBA * math.sin(an) - d * math.cos(an))).transposed().to_4x4()
        m.bloque(p(-math.cos(an) * (r + g / 2 - .008), HOMBRO + math.sin(an) * (r + g / 2 - .008), .012), (math.pi * (r + g / 2) / k * .97, .085, g), "sillar", .012, base=B, tono=por(piedra, m.r.uniform(.84, 1.0)), jit=.004, sin=("y+",))
    for s in (-1, 1):
        for i in range(3):
            a = .10 if i % 2 else .075
            m.bloque(p(s * (r + a / 2 - .006), HOMBRO * (i + .5) / 3, .010), (a, .085, HOMBRO / 3 - .006), "sillar", .012, jit=.004, tono=por(piedra, m.r.uniform(.80, 1.0)), sin=("y+",))
    for s, ang in ((-1, 1.75), (1, 1.05)):          # las hojas giran hacia afuera
        bis = p(s * (r - .012), 0, .030)
        dd = -d * s * math.cos(ang) + n * math.sin(ang)
        nn = (n * math.cos(ang) + d * s * math.sin(ang))
        nt = 3
        for i in range(nt):
            x = r * (i + .5) / nt
            alto = HOMBRO + math.sqrt(max(0.0, 1 - ((r - x) / r) ** 2)) * r - .012
            m.tabla(bis + dd * x + ARRIBA * .02, bis + dd * x + ARRIBA * alto, r / nt - .003, .024, nn, tono, segs=1, comba=.003, dorso=True)
        for z in (.12, HOMBRO - .03):
            for lado in (-1, 1):
                m.viga(bis + dd * .004 + nn * lado * .016 + ARRIBA * z, bis + dd * r * .92 + nn * lado * .016 + ARRIBA * z, .010, .030, bisel=0, reg=herraje, tono=.9, oculta=-nn * lado)
    for i in range(4):
        m.bloque(p((i - 1.5) * .130, .018, .085), (.125, .19, .052), "sillar", .014, m.r.uniform(-.04, .04), jit=.008, tono=por(piedra, m.r.uniform(.70, .84)), sin=("z-",))


@en_la_posada
def cornisa(m, piedra=CANTO, madera=OSCURA):
    """Donde la casa cambia de piedra a madera: una hilada de lajas que sale, y encima la viga de asiento."""
    S, E, N, O_ = paredes(W, D)
    for (o, d, L), q in ((S, 5), (E, 5), (O_, 4), (N, 3)):
        moldura(m, o - d * .03, d, L + .06, PB + .010, .055, .046, q, piedra)
    for k, (o, d, L) in enumerate(paredes(W2, D2)):
        m.viga(o - d * .03 + ARRIBA * (PB + .062), o + d * (L + .03) + ARRIBA * (PB + .058), .085, .060, tono=madera, bisel=.16)


# ---------- la planta alta ----------
def tabla_al_techo(m, x0, x1, v, z0, n, tono, grueso=.020, cal=None):
    """Tabla parada del hastial, cortada arriba siguiendo el techo. x = distancia a la cumbrera."""
    fila = m.r.randrange(REG["tablon"][3] // RENGLON)
    u0 = m.r.uniform(.05, 2.8)
    t = por(tono, m.r.uniform(.86, 1.08))
    va, vb, reg = (fila + .06) * RENGLON / PX, (fila + .94) * RENGLON / PX, "tablon"
    if cal and m.r.random() < .68:                    # a ésta la cal le aguantó: lisa y clara
        va = m.r.uniform(.02, .34)
        vb, reg, t = va + x1 - x0, "revoque", por(cal, m.r.uniform(.88, 1.06))
    arr = lambda x: z_techo(x) - .004
    xs = [x0, x1] if x0 * x1 >= 0 else [x0, 0, x1]
    e = V((0, n.y * grueso, 0))
    fuera = m.r.uniform(-.003, .003)
    q = lambda x, z: V((CU + x, v + n.y * fuera, z))
    uv = lambda x, z: uvr(reg, u0 + z - z0, va + (vb - va) * (x - x0) / (x1 - x0))
    cont = [(x0, z0), (x1, z0)] + [(x, arr(x)) for x in reversed(xs)]
    m.cara([q(x, z) + e for x, z in cont], [uv(x, z) for x, z in cont], n, t)
    for x, s in ((x0, -1), (x1, 1)):
        m.cara([q(x, z0) + e, q(x, z0), q(x, arr(x)), q(x, arr(x)) + e], [uvr(reg, u0, va), uvr(reg, u0, va + grueso), uvr(reg, u0 + arr(x) - z0, va + grueso), uvr(reg, u0 + arr(x) - z0, va)], V((s, 0, 0)), por(t, .60))


@en_la_posada
def frente_alto(m, tono=BLANQUEADA, cal=(1.36, 1.32, 1.22), postes=OSCURA, atras=VIEJA):
    """El hastial del frente, de tablas anchas blanqueadas a la cal; el de atrás, sin blanquear. Entre las rendijas se ve lo oscuro."""
    z0 = PB + .085
    for v, n, t, k in ((CV - D2 / 2, V((0, -1, 0)), tono, 9), (CV + D2 / 2, V((0, 1, 0)), atras, 6)):
        fondo = [(-W2 / 2, z0), (W2 / 2, z0)] + [(x, z_techo(x) - .02) for x in (W2 / 2, .15, 0, -.15, -W2 / 2)]
        m.cara([V((CU + x, v - n.y * .004, z)) for x, z in fondo], [uvr("hueco", .1, .05)] * len(fondo), n)
        cortes = [-W2 / 2 + W2 * i / k + (m.r.uniform(-.010, .010) if 0 < i < k else 0) for i in range(k + 1)]
        for a, b in zip(cortes, cortes[1:]):
            tabla_al_techo(m, a + .003, b - .003, v, z0, n, t, cal=cal if n.y < 0 else None)
    for su in (-1, 1):
        for sv in (-1, 1):
            u, v = CU + su * (W2 / 2 - .005), CV + sv * (D2 / 2 - .005)
            m.viga((u, v, z0 - .01), (u, v, z_techo(W2 / 2 - .005) - .01), .075, .075, arriba=V((1, 0, 0)), tono=por(postes, m.r.uniform(.9, 1.1)), caps=False, bisel=.2)


@en_la_posada
def ventana_ataud(m, marco=MARCO, tablas=(1.30, .92, .62), luz=LUZ):
    """La ventana grande del frente: tablero de tablas con marco en forma de ataúd, y al medio el pergamino encendido."""
    v, n = CV - D2 / 2 - .020, V((0, -1, 0))
    p = lambda x, z, e=0.0: V((CU + x, v - e, z))
    cont = [(-.205, 1.13), (.205, 1.13), (.245, 1.60), (.085, 1.90), (-.085, 1.90), (-.245, 1.60)]
    k = 5
    ancho = lambda z: .205 + .04 * (z - 1.13) / .47 if z < 1.60 else .245 - .16 * (z - 1.60) / .30
    for i in range(k):                                  # el tablero
        a, b = -.215 + .43 * i / k, -.215 + .43 * (i + 1) / k
        techo = lambda x: 1.90 if abs(x) < .085 else 1.60 + .30 * (.245 - abs(x)) / .16
        q = [(a + .002, 1.14), (b - .002, 1.14), (b - .002, techo(b)), (a + .002, techo(a))]
        if a < -.085 < b or a < .085 < b:
            q.insert(3, ((-.085 if a < -.085 else .085), 1.90))
        f, u0, t = m.r.randrange(10), m.r.uniform(.1, 2.5), por(tablas, m.r.uniform(.82, 1.12))
        m.cara([p(x, z, .016) for x, z in q], [uvr("tabla", u0 + z, (f * 22 + 3 + 16 * min(1, max(0, (x - a) / (b - a)))) / PX) for x, z in q], n, t)
    for (a, b), (c, e) in zip(cont, cont[1:] + cont[:1]):      # el marco
        q = (V((c, 0, e)) - V((a, 0, b))).normalized() * .022
        m.viga(p(a - q.x, b - q.z, .020), p(c + q.x, e + q.z, .020), .058, .055, arriba=n, tono=por(marco, m.r.uniform(.86, 1.08)), bisel=.2)
    pergamino(m, p(0, 1.32, .020), V((1, 0, 0)), ARRIBA, n, .20, .27, .10, marco, luz)
    m.mancha(p(0, 1.12, .02), "chorro", .10, .22, .7)


@pieza
def pergamino(m, c, a, b, n, w, h, punta, marco=MARCO, luz=LUZ, viga=.030, sale=.030):
    """Ventana de pergamino aceitado, encendida de adentro: c = el medio de abajo; punta = cuánto sube el pico. Un travesaño y un parteluz."""
    p = lambda x, y, e=0.0: c + a * x + b * y + n * e
    q = [(-w / 2, 0), (w / 2, 0), (w / 2, h), (0, h + punta), (-w / 2, h)] if punta else [(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)]
    u0, v0 = m.r.uniform(.3, 1.1), m.r.uniform(.05, .25)
    m.cara([p(x, y, .010) for x, y in q], [uvr("lona", u0 + y, v0 + x + w / 2) for x, y in q], n, [por(luz, 1.0 if .2 < y / h < 1.1 else .82) for x, y in q])
    for (x0, y0), (x1, y1) in zip(q, q[1:] + q[:1]):
        e = V((x1 - x0, y1 - y0, 0)).normalized() * viga * .42
        m.viga(p(x0 - e.x, y0 - e.y, sale / 2), p(x1 + e.x, y1 + e.y, sale / 2), viga, sale, arriba=n, tono=por(marco, m.r.uniform(.60, .80)), bisel=.12, caps=False)
    m.viga(p(0, 0, .018), p(0, h + punta, .018), .014, .014, arriba=n, tono=por(marco, .55), bisel=0, caps=False)
    m.viga(p(-w / 2, h * .55, .018), p(w / 2, h * .55, .018), .014, .014, arriba=n, tono=por(marco, .55), bisel=0, caps=False)


@en_la_posada
def costados(m, tono=VIEJA):
    """Las paredes de los lados: tablas verticales, oscuras y desparejas, clavadas a un travesaño."""
    for k in (1, 3):
        o, d, L = paredes(W2, D2)[k]
        O.pared_tablas(m, o, d, L, PB + .085, z_techo(W2 / 2) - .015, ancho=.085 if k == 1 else .17, tono=tono, desparejo=.0)
        O.travesano(m, o, d, .04, L - .04, 1.56, .050, .026, por(OSCURA, .9))


@en_la_posada
def ventanucos(m, marco=MARCO, luz=LUZ):
    """Los tres del costado: marcos gruesos de madera clara, inclinados, apoyados abajo en una ménsula."""
    o, d, L = paredes(W2, D2)[1]
    n = d.cross(ARRIBA)
    for x in (.21, .50, .79):
        a = d
        pie, tope = o + d * (x * L) + n * .115 + ARRIBA * .965, o + d * (x * L) + n * .035 + ARRIBA * 1.47
        b = (tope - pie).normalized()
        nn = a.cross(b).normalized()
        nn = nn if nn.dot(n) > 0 else -nn
        w, h = .125, (tope - pie).length
        for s in (-1, 1):
            m.viga(pie + a * s * (w / 2 + .020), tope + a * s * (w / 2 + .020), .050, .060, arriba=nn, tono=por(marco, m.r.uniform(.85, 1.08)), bisel=.2)
        m.viga(tope - a * (w / 2 + .06), tope + a * (w / 2 + .06), .060, .070, arriba=nn, tono=por(marco, m.r.uniform(.8, 1.0)), bisel=.2)
        m.viga(pie - a * (w / 2 + .06), pie + a * (w / 2 + .06), .060, .080, arriba=nn, tono=por(marco, m.r.uniform(.8, 1.0)), bisel=.2)
        q = [pie - a * w / 2, pie + a * w / 2, tope + a * w / 2, tope - a * w / 2]
        m.cara(q, [uvr("lona", .3 + e, .1 + f) for e, f in ((0, 0), (0, w), (h, w), (h, 0))], nn, [por(luz, .80)] * 2 + [luz] * 2)
        for t in (.36, .68):
            m.viga(pie.lerp(tope, t) - a * w / 2 + nn * .006, pie.lerp(tope, t) + a * w / 2 + nn * .006, .014, .014, arriba=nn, tono=por(marco, .55), bisel=0, caps=False)
        for s in (-1, 1):                               # la ménsula
            m.viga(pie + a * s * w / 2 - n * .115 - ARRIBA * .015, pie + a * s * w / 2 + n * .010 - ARRIBA * .030, .034, .040, tono=por(OSCURA, .9), bisel=0)


# ---------- el techo ----------
LOMO = ((0, .070, 1.75), (.12, .106, 1.42), (.40, .110, 1.04), (.70, .070, .84), (1, .016, .55))      # a lo ancho: dónde, cuánto levanta y qué tono


@pieza
def tablon_curvo(m, lado, v0, v1, reg="viga", tono=TECHO, grueso=.050):
    """Un tablón enorme, de la cumbrera al alero: lomo redondo, el canto del frente montado sobre el que le sigue, y la punta que rebalsa."""
    lomo = LOMO
    nt = 5 if malla.BAJO else 9
    largo, tuerce, u0, sem = m.r.uniform(-.015, .040), m.r.uniform(-.018, .018), m.r.uniform(.1, 2.8), m.r.uniform(0, 50)
    t0, sube, cae = m.r.uniform(.86, 1.14), m.r.uniform(-.006, .010), m.r.uniform(.0, .030)
    al = REG[reg][3] / PX - .012

    def f(i, j, baja=0.0, som=1.0):
        s, e, k = lomo[j]
        du = (MEDIA + largo) * i / nt
        q = i / nt
        n = afuera_techo(du)
        p = V((du, v0 + (v1 - v0) * s + tuerce * (q - .4), z_techo(du) - cae * q ** 3)) + n * (e + sube - baja + .010 * ruido((du * 4, s * 2, 0), 1, sem))
        som *= 1 + .16 * ruido((du * 3, s * 5, 1), 1, sem)
        return V((CU + lado * p.x, p.y, p.z)), uvr(reg, u0 + du * 1.15, .006 + al * s), por(tono, t0 * k * som)
    fuera = lambda p: V(((p[0] - CU) * .8, 0, .6))
    nj = len(lomo) - 1
    m.grilla(f, nt, nj, hacia=fuera)
    for j, y in ((0, -1), (nj, 1)) if not malla.BAJO else ((0, -1),):
        for i in range(nt):
            q = [f(i, j), f(i + 1, j), f(i + 1, j, grueso, .55), f(i, j, grueso, .55)]
            m.cara([e[0] for e in q], [(e[1][0], uvr(reg, 0, .012 + (grueso if g > 1 else 0))[1]) for g, e in enumerate(q)], V((0, y, 0)), [por(e[2], .95 if g < 2 else 1) for g, e in enumerate(q)])
    for j in range(nj):                                 # la punta, con el corte de la madera a la vista
        q = [f(nt, j), f(nt, j + 1), f(nt, j + 1, grueso), f(nt, j, grueso)]
        s0, s1 = lomo[j][0], lomo[j + 1][0]
        m.cara([e[0] for e in q], [uvr("testa", .06 + .22 * s, .15 + z) for s, z in ((s0, 0), (s1, 0), (s1, .06), (s0, .06))], V((lado, 0, -.3)), por(tono, 1.35 * t0))
    if not malla.BAJO:                                  # por debajo del alero
        for i in range(nt * 2 // 3, nt):
            q = [f(i, 0, grueso, .5), f(i + 1, 0, grueso, .5), f(i + 1, nj, grueso, .5), f(i, nj, grueso, .5)]
            m.cara([e[0] for e in q], [e[1] for e in q], V((0, 0, -1)), por(tono, .5))


@en_la_posada
def armazon(m, tono=OSCURA):
    """Lo que sostiene el techo: cumbrera, soleras y correas que asoman por los hastiales, y los cabios del frente."""
    y0, y1 = CV - D2 / 2 - .125, CV + D2 / 2 + .10
    for du, a in ((0, .070), (.25, .050), (-.25, .050), (W2 / 2 - .02, .060), (-W2 / 2 + .02, .060)):
        z = z_techo(du) - .045
        m.viga((CU + du, y0, z), (CU + du, y1, z), a, a, tono=por(tono, m.r.uniform(.8, 1.0)), bisel=.16)
    for lado in (-1, 1):                               # el paño oscuro que se ve por las rendijas
        xs = [0, .12, .32, MEDIA - .02]
        for a, b in zip(xs, xs[1:]):
            q = [V((CU + lado * x, y, z_techo(x) + .004)) for x, y in ((a, y0), (b, y0), (b, y1), (a, y1))]
            for sg in (1, -1):
                m.cara(q, [uvr("hueco", .1, .05)] * 4, ARRIBA * sg)
        xs = (.02, .20, .42, MEDIA - .005)
        for a, b in zip(xs, xs[1:]):                   # la tapa del hastial, debajo del primer tablón
            p, q = (V((CU + lado * x, y0 + .010, z_techo(x) - .022)) for x in (a, b))
            m.viga(p, q + (q - p).normalized() * .012, .034, .070, arriba=afuera_techo((a + b) / 2 * lado), tono=por(MARCO, m.r.uniform(.62, .78)), bisel=.14)


@en_la_posada
def techo(m, reg="viga", tono=TECHO, tablones=5):
    """Cinco tablones por agua. Se ponen de atrás para adelante: cada uno monta sobre el siguiente."""
    y0, y1 = CV - D2 / 2 - .150, CV + D2 / 2 + .13
    corte = [0.0]
    for _ in range(tablones):
        corte.append(corte[-1] + m.r.uniform(.88, 1.12))
    corte = [y0 + (y1 - y0) * c / corte[-1] for c in corte]
    for lado in (1, -1):
        for a, b in zip(corte, corte[1:]):
            tablon_curvo(m, lado, a, min(y1 + .02, b + .045), reg, tono)


# ---------- la chimenea ----------
@en_la_posada
def chimenea(m, piedra=CAL, banda=None, zuncho="hierro"):
    """Cuadrada, de sillares encalados, con la banda del reino en tablas sujetas con zunchos, y una tapa ancha. banda = tono, si no va del reino.
    Devuelve la boca."""
    u, v, a = CU + .235, CV + .27, .25
    base = z_techo(.36) - .06
    for i in range(4):                                 # el caño, adentro de la casa: apoya en el piso y no se ve, salvo en obra
        m.bloque((u, v, base * (i + .5) / 4), (a - .01, a - .01, base / 4 - .004), "sillar", 0, tono=por(piedra, .8), sin=("z-", "z+"))
    z, i = base, 0
    while z < 2.52:
        if 2.14 < z < 2.36:                            # detrás de la banda, un solo bloque
            m.bloque((u, v, 2.26), (a - .01, a - .01, .26), "sillar", 0, tono=piedra, sin=("z-", "z+"))
            z = 2.39
            continue
        h = min(m.r.uniform(.09, .125), (2.14 if z < 2.14 else 2.54) - z)
        for s in (-1, 1):
            t = por(piedra, m.r.uniform(.84, 1.04))
            c, tam = ((u + s * a / 4, v, z + h / 2), (a / 2 - .003, a, h - .005)) if i % 2 else ((u, v + s * a / 4, z + h / 2), (a, a / 2 - .003, h - .005))
            m.bloque(c, tam, "sillar", .014, m.r.uniform(-.03, .03), jit=.006, tono=t, sin=("z-",))
        z += max(h, .04)
        i += 1
    for k, (o, d, L) in enumerate(O.lados(a + .030, a + .030, u, v)):
        n = d.cross(ARRIBA)
        for j in range(2 if malla.BAJO else 4):
            q = 2 if malla.BAJO else 4
            x = L * (j + .5) / q
            m.viga(o + d * x + ARRIBA * 2.135, o + d * x + ARRIBA * 2.385, L / q - .003, .030, arriba=n, reg="tabla", bisel=.1, tono=banda or m.r.uniform(1.0, 1.2), x=0.0 if banda else 1.0, oculta=-n)
        for h in (2.170, 2.350):
            m.viga(o - d * .018 + n * .018 + ARRIBA * h, o + d * (L + .018) + n * .018 + ARRIBA * h, .012, .024, bisel=0, reg=zuncho, tono=.9, oculta=-n)
    for z, w, h, gira in ((2.575, .350, .070, 1), (2.640, .310, .062, -1)):      # la tapa: cuatro piedras en molinete, y la boca hundida al medio
        prof = (w - .135) / 2
        for q in range(4):
            g = math.pi / 2 * q
            c = Matrix.Rotation(g, 3, 'Z') @ V((gira * (w / 2 - (w - prof) / 2), -w / 2 + prof / 2, 0))
            m.bloque(V((u, v, z)) + c, (w - prof - .003, prof - .003, h), "roca", .016, g + m.r.uniform(-.02, .02), (m.r.uniform(-.03, .03), 0), por(piedra, m.r.uniform(.56, .74)), jit=.006)
    m.cara([V((u + s * .078, v + e * .078, 2.600)) for s, e in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("hueco", .1, .05)] * 4, ARRIBA)
    m.mancha((u, v, 2.70), "hollin", .17, 0, .9)
    return m.M @ V((u, v, 2.72))


# ---------- la terraza ----------
@en_la_posada
def escalones(m, piedra=CANTO, reg="sillar"):
    """Tres, que dan la vuelta por el sur y el este, de losas de menos de 0,035 de cara: a las más grandes el mapa propio las llena de musgo. Y el tramo que sigue subiendo, metido en la terraza, hasta el piso."""
    for i in range(3):
        f = (3 - i) * PASO
        z = ALZA * (i + .5)
        u1, v0 = TU1 + f, TV0 - f
        for a, b, k, este in ((TU0 - .01, u1, 6, False), (v0 + PASO + .04, TV1, 6, True)):
            x = a
            for j in range(k):
                w = (b - a) / k * m.r.uniform(.74, 1.24) if j < k - 1 else b - x
                hondo = PASO + .045
                c = (u1 - hondo / 2, x + w / 2, z) if este else (x + w / 2, v0 + hondo / 2, z)
                tam = (hondo, w - .002, ALZA) if este else (w - .002, hondo, ALZA)
                m.bloque(c, tam, reg, .011, m.r.uniform(-.008, .008), (0, m.r.uniform(-.012, .012)), por(piedra, m.r.uniform(.80, 1.06)), jit=.004, sin=("z-", "x-" if este else "y+"))
                x += w
    sube, n = (TZ - 3 * ALZA) / 4, 3
    for i in range(n):
        u1 = TU1 - .002 - PASO * i
        z0, z1 = 3 * ALZA, 3 * ALZA + sube * (i + 1)
        m.bloque((u1 - PASO * .75, sum(SUBE) / 2, (z0 + z1) / 2), (PASO * 1.5, SUBE[1] - SUBE[0] - .004, z1 - z0), reg, .014, 0, (0, 0), por(piedra, m.r.uniform(.84, 1.04)), jit=.004, sin=("z-", "x-", "y-", "y+"))


@en_la_posada
def arcadas(m, reg="revoque", tono=REVOQUE, piedra=CAL, postes=OSCURA):
    """La galería de abajo: un arco al sur y otro al este, sobre postes de madera, con la luz de adentro; el resto, pared."""
    z0, z1 = 3 * ALZA, TZ - .045
    S, E, N, _ = O.lados(TU1 - TU0, TV1 - TV0, (TU0 + TU1) / 2, (TV0 + TV1) / 2)
    corta = SUBE[0] - TV0
    for (o, d, _), a, b, c, w, arr in ((S, 0, TU1 - TU0, .385, .40, .395), (E, 0, corta, .215, .23, .480), (E, SUBE[1] - TV0, TV1 - TV0, 0, 0, 0), (N, 0, TU1 - TU0, 0, 0, 0)):
        n = d.cross(ARRIBA)
        r = w / 2
        p = lambda x, z, e=0.0: o + d * x + ARRIBA * z + n * e
        if not w:
            pie = -.02 if d is N[1] else z0              # la del fondo baja hasta la tierra: ahí no hay escalones
            m.muro(p(a, pie), d, b - a, z1 - pie, reg, paso=.3, tono=tono)
            continue
        k = 6 if malla.BAJO else 10
        boca = lambda x: arr + math.sqrt(max(0.0, r * r - (x - c) ** 2))
        xs = [c - r * math.cos(math.pi * i / k) for i in range(k + 1)]
        u0 = m.r.uniform(.1, 3)
        uv = lambda x, z: uvr(reg, u0 + x, .02 + z1 - z)
        for x0, x1, b0, b1 in [(a, c - r, z0, z0), (c + r, b, z0, z0)] + [(x0, x1, boca(x0), boca(x1)) for x0, x1 in zip(xs, xs[1:])]:
            q = [(x0, b0), (x1, b1), (x1, z1), (x0, z1)]
            m.cara([p(*e) for e in q], [uv(*e) for e in q], n, tono)
            if b0 > z0 or b1 > z0:
                m.cara([p(x0, b0), p(x1, b1), p(x1, b1, -.09), p(x0, b0, -.09)], [uv(x0, z1), uv(x1, z1), uv(x1, z1 - .09), uv(x0, z1 - .09)], V((0, 0, -1)), por(tono, .75))
        for i in range(5 if malla.BAJO else 7):
            q = 5 if malla.BAJO else 7
            an, g = math.pi * (i + .5) / q, .055
            B = Matrix((d * math.sin(an) + ARRIBA * math.cos(an), -n, ARRIBA * math.sin(an) - d * math.cos(an))).transposed().to_4x4()
            m.bloque(p(c - math.cos(an) * (r + g / 2 - .010), arr + math.sin(an) * (r + g / 2 - .010), .008), (math.pi * (r + g / 2) / q * .97, .055, g), "sillar", .010, base=B, tono=por(piedra, m.r.uniform(.84, 1.02)), jit=.003, sin=("y+",))
        for s in (-1, 1):                              # los postes, con su zapata
            x = c + s * (r + .018)
            m.viga(p(x, z0, .004), p(x, arr + .005, .004), .070, .070, arriba=n, tono=por(postes, m.r.uniform(.9, 1.15)), bisel=.2)
            m.viga(p(x - .05, arr + .020, .006), p(x + .05, arr + .020, .006), .080, .036, tono=por(postes, m.r.uniform(.8, 1.0)), bisel=.2)
        for x in (a + .055, b - .055):                 # los machones de las puntas
            if abs(x - c) - r > .09:
                for i in range(3):
                    h = (z1 - z0) / 3
                    m.bloque(p(x, z0 + h * (i + .5), .004), (.11 if i % 2 else .085, .05, h - .006), "sillar", .012, math.atan2(d.y, d.x), jit=.005, tono=por(piedra, m.r.uniform(.82, 1.02)), sin=("y+",))
    # adentro: el piso, y la pared del fondo a la luz
    q = [(TU0, TV0 + .02), (TU1 - .02, TV0 + .02), (TU1 - .02, SUBE[0]), (TU0, SUBE[0])]
    m.cara([V((u, v, z0 + .004)) for u, v in q], [uvr("tabla", .1 + u, .02 + (v - TV0) * .8) for u, v in q], ARRIBA, por(ADENTRO, .55))
    m.cara([V((u, SUBE[0], z)) for u, z in ((TU0, z0), (TU1 - .02, z0), (TU1 - .02, z1), (TU0, z1))], [uvr("revoque", .3 + e, f) for e, f in ((0, .38), (.7, .38), (.7, .02), (0, .02))], V((0, -1, 0)), ADENTRO)
    m.cara([V((TU0 + .002, v, z)) for v, z in ((TV0 + .02, z0), (SUBE[0], z0), (SUBE[0], z1), (TV0 + .02, z1))], [uvr("revoque", 1.3 + e, f) for e, f in ((0, .38), (.4, .38), (.4, .02), (0, .02))], V((1, 0, 0)), por(ADENTRO, .85))


@en_la_posada
def piso_terraza(m, tono=(1.22, .94, .72), borde=CANTO):
    """Tablas anchas y oscuras sobre tirantes, y alrededor un borde de piedra clara: la raya blanca del dibujo."""
    corte_u = TU1 - 3 * PASO
    k = 8
    w = (TU1 - TU0 - .04) / k
    for i in range(k):
        u = TU0 + .01 + w * (i + .5)
        tramos = [(TV0 + .03, TV1 - .02)] if u + w / 2 < corte_u + .02 else [(TV0 + .03, SUBE[0]), (SUBE[1], TV1 - .02)]
        for a, b in tramos:
            m.tabla((u, a, TZ - .012 + m.r.uniform(-.003, .003)), (u, b, TZ - .012 + m.r.uniform(-.003, .003)), w - .004, .024, ARRIBA, por(tono, m.r.uniform(.85, 1.25)))
    m.cara([V((u, v, TZ - .030)) for u, v in ((TU0, TV0 + .02), (corte_u, TV0 + .02), (corte_u, TV1 - .02), (TU0, TV1 - .02))], [uvr("hueco", .1, .05)] * 4, ARRIBA)
    for y in (SUBE[0], SUBE[1]):                       # los costados del corte por donde se sube
        s = 1 if y == SUBE[0] else -1
        m.cara([V((u, y - s * .001, z)) for u, z in ((corte_u, 3 * ALZA), (TU1, 3 * ALZA), (TU1, TZ), (corte_u, TZ))], [uvr("sillar", 2 + e, f) for e, f in ((0, .5), (.3, .5), (.3, .05), (0, .05))], V((0, s, 0)), por(borde, .85))
    m.cara([V((corte_u + .001, y, z)) for y, z in ((SUBE[0], 3 * ALZA), (SUBE[1], 3 * ALZA), (SUBE[1], TZ), (SUBE[0], TZ))], [uvr("sillar", 3 + e, f) for e, f in ((0, .5), (.3, .5), (.3, .05), (0, .05))], V((1, 0, 0)), por(borde, .85))
    for a, b, q in ((V((TU0, TV0, 0)), V((TU1, TV0, 0)), 4), (V((TU1, TV0, 0)), V((TU1, SUBE[0], 0)), 2), (V((TU1, SUBE[1], 0)), V((TU1, TV1, 0)), 1), (V((TU1, TV1, 0)), V((TU0, TV1, 0)), 3)):
        moldura(m, a, (b - a).normalized(), (b - a).length, TZ - .020, .045, .060, q, borde)


@en_la_posada
def pilares(m, piedra=CANTO, bola=BLANCO, reg_bola="revoque"):
    """Los dos pilares de las esquinas del este, con sus bolas de piedra blanca: lo más claro de la posada."""
    for v in (TV0 + PIL / 2 - .02, TV1 - PIL / 2 + .02):
        u = TU1 - PIL / 2 + .02
        for i, h in enumerate((.10, .11, .10)):
            z = TZ + .10 * i + (.01 if i == 2 else 0)
            m.bloque((u, v, z + h / 2), (PIL, PIL, h - .004), "sillar", .014, m.r.uniform(-.03, .03), jit=.004, tono=por(piedra, m.r.uniform(.80, .96)), sin=("z-",))
        m.bloque((u, v, TZ + .327), (PIL + .035, PIL + .035, .034), "sillar", .010, 0, jit=.004, tono=piedra, sin=("z-",))
        r, n = .122, 7 if malla.BAJO else 10
        perfil = [(.055, -.012), (.060, .008)] + [(max(.0006, r * math.sin(math.pi * q)), .010 + r - r * math.cos(math.pi * q)) for q in (.16 + .84 * i / n for i in range(n + 1))]
        desde, k = len(m.UV), len(perfil)
        m.torno((u, v, TZ + .348), perfil, 26 if malla.BAJO else 22, reg_bola, bola)
        vueltas = (len(m.UV) - desde) // k - 1          # en el pedazo más parejo de la franja: con un lugar al azar salía manchada
        m.UV[desde:] = [uvr(reg_bola, .355 + .70 * (i // k) / vueltas, .47 - .32 * (i % k) / (k - 1)) for i in range(len(m.UV) - desde)]
        m.mancha((u, v, TZ + .34), "chorro", .10, .22, .8)


@en_la_posada
def barandas(m, panel=None, riel=PALIDA, oscuro=OSCURA):
    """Al sur y al norte, un panel del color del reino entre dos rieles claros; al este, balaustres oscuros a los lados de la subida. panel = tono, si no
    va del reino."""
    z0, z1 = TZ + .040, TZ + .235
    u0, u1 = TU0 + .02, TU1 - PIL + .02
    for v in (TV0 + .035, TV1 - .035):
        q = 2 if malla.BAJO else 3
        for i in range(q):
            h = (z1 - z0) / q
            m.viga((u0, v, z0 + h * (i + .5)), (u1, v, z0 + h * (i + .5)), .028, h - .004, reg="tabla", bisel=.1, tono=panel or m.r.uniform(1.05, 1.25), x=0.0 if panel else 1.0, caps=False)
        m.viga((u0 - .02, v, z1 + .016), (u1, v, z1 + .016), .062, .036, tono=riel, bisel=.18)
        m.viga((u0 - .02, v, z0 - .016), (u1, v, z0 - .016), .050, .030, tono=por(riel, .9), bisel=.18)
        for u in (u0, (u0 + u1) / 2):
            m.viga((u, v, TZ), (u, v, z1 + .03), .046, .050, arriba=V((1, 0, 0)), tono=por(oscuro, m.r.uniform(.9, 1.1)), bisel=.18)
    u = TU1 - .045
    for a, b in ((TV0 + PIL - .02, SUBE[0] - .02), (SUBE[1] + .02, TV1 - PIL + .02)):
        m.viga((u, a, z1 + .016), (u, b, z1 + .016), .055, .036, tono=por(oscuro, m.r.uniform(.8, .95)), bisel=.18)
        k = max(1, round((b - a) / .10))
        for i in range(k):
            y = a + (b - a) * (i + .5) / k
            m.viga((u, y, TZ), (u, y, z1), .030, .030, arriba=V((1, 0, 0)), tono=por(oscuro, m.r.uniform(.75, .95)), caps=False, bisel=0)
    for y in (SUBE[0] - .02, SUBE[1] + .02):
        m.viga((u, y, TZ), (u, y, z1 + .055), .052, .052, arriba=V((1, 0, 0)), tono=por(oscuro, 1.05), bisel=.2)


# ---------- los carteles ----------
@pieza
def cartel(m, c, a, b, n, w, h, marco=MARCO, fondo=None, dibujo=(1.30, 1.24, 1.08)):
    """Tablas del color del reino en un marco grueso, con una jarra y dos garabatos claros: ni letras ni números. c = el medio; a y b, sus lados; n =
    para dónde mira. fondo = tono, si no va del reino."""
    p = lambda x, y, e=0.0: c + a * x + b * y + n * e
    k = 2 if malla.BAJO else 3
    for i in range(k):
        y = -h / 2 + h * (i + .5) / k
        m.viga(p(-w / 2, y), p(w / 2, y), h / k - .003, .022, arriba=n, reg="tabla", bisel=.08, tono=fondo or m.r.uniform(1.10, 1.28) * .66, x=0.0 if fondo else 1.0, caps=False)
    for s in (-1, 1):
        m.viga(p(-w / 2 - .038, s * (h / 2 + .012), .006), p(w / 2 + .038, s * (h / 2 + .012), .006), .046, .042, arriba=n, tono=por(marco, m.r.uniform(.80, 1.0)), bisel=.2)
        m.viga(p(s * (w / 2 + .012), -h / 2, .004), p(s * (w / 2 + .012), h / 2, .004), .046, .040, arriba=n, tono=por(marco, m.r.uniform(.80, 1.0)), bisel=.2)
    g = h * .84                                         # la jarra, con su asa y la espuma

    def pinta(pts):
        """Cada trazo claro, sobre otro apenas más grande y oscuro: en un reino claro, como el amarillo, es lo que separa el dibujo del fondo."""
        cx, cy = (sum(q[k] for q in pts) / len(pts) for k in (0, 1))
        borde = [(x + math.copysign(.040, x - cx), y + math.copysign(.040, y - cy)) for x, y in pts]
        for e, t, q in ((.0125, TINTA, borde), (.0150, dibujo, pts)):
            m.cara([p(x * g, y * g, e) for x, y in q], [uvr("lona", .5 + x * g, .15 + y * g) for x, y in q], n, t, x=0.0)
    pinta([(-.24, -.42), (.20, -.42), (.17, .16), (-.21, .16)])
    pinta([(-.27, .20), (.23, .20), (.20, .40), (.06, .47), (-.08, .40), (-.20, .46)])
    for q in ([(.22, .10), (.42, .06), (.42, -.02), (.22, .02)], [(.34, -.02), (.42, -.02), (.40, -.30), (.32, -.27)], [(.22, -.30), (.32, -.27), (.40, -.30), (.22, -.38)]):
        pinta(q)
    lejos = (w / 2 / g + .42) / 2
    for s in (-1, 1):
        x0, an = s * lejos + (.06 if s > 0 else -.02), min(.34, (w / 2 / g - .50) * .7)
        for y in (.17, -.17):
            pts = [(x0 - an + 2 * an * i / 3, y + (.08 if i % 2 else -.05)) for i in range(4)]
            for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
                pinta([(xa, ya - .045), (xb, yb - .045), (xb, yb + .055), (xa, ya + .055)])


@en_la_posada
def cartel_del_frente(m, marco=MARCO, fondo=None):
    """Sobre la fachada, arriba de la puerta: apoyado contra la pared, con el pie salido sobre dos ménsulas. Mira un poco para arriba, como en la
    lámina: volcado hacia la calle, desde la cámara de juego no se leía."""
    v = CV - D2 / 2
    w, h, t = .60, .29, .42
    b = V((0, math.sin(t), math.cos(t)))
    n = V((0, -math.cos(t), math.sin(t)))
    c = V((CU, v - .105, .955))
    cartel(m, c, V((1, 0, 0)), b, n, w, h, marco, fondo)
    for s in (-1, 1):
        x = s * (w / 2 - .05)
        q = c + V((x, 0, 0)) - b * (h / 2 + .012) - n * .020
        m.viga((q.x, v + .03, q.z - .028), q - ARRIBA * .028 - V((0, .030, 0)), .050, .050, tono=por(OSCURA, .9), bisel=.16)
        m.viga((q.x, v - .035, .800), q - ARRIBA * .050, .036, .040, tono=por(OSCURA, .8), bisel=0, caps=False)


@en_la_posada
def cartel_de_atras(m, marco=MARCO, palos=PALIDA, fondo=None):
    """Cuelga de un marco de palos claros, plantado contra la baranda del fondo."""
    v, u0, u1, z = TV1 - .075, .16, .60, 1.74
    for u in (u0, u1):
        m.viga((u, v, TZ), (u, v, z + .05), .040, .040, arriba=V((1, 0, 0)), tono=por(palos, m.r.uniform(.86, 1.0)), bisel=.2)
        s = 1 if u == u0 else -1
        m.viga((u, v, z - .14), (u + s * .11, v, z - .02), .026, .030, tono=por(palos, .8), bisel=0, caps=False)
    m.viga((u0 - .09, v, z), (u1 + .09, v, z), .042, .048, tono=palos, bisel=.2)
    c = V(((u0 + u1) / 2, v - .012, 1.42))
    cartel(m, c, V((1, 0, 0)), ARRIBA, V((0, -1, 0)), .30, .17, marco, fondo)
    for s in (-1, 1):
        m.tubo(c + V((s * .13, 0, .11)), V((c.x + s * .13, v, z - .02)), .009, n=6, reg="hierro", tono=1.2, caps=(False, False))


# ---------- lo que invita a entrar ----------
@pieza
def mesa_redonda(m, c, r=.125, alto=.155, tapa=(1.55, 1.30, 1.0), bancos=3):
    """Mesa de una pata con su jarra, y los banquitos alrededor."""
    c = V(c)
    m.torno(c, [(.050, 0), (.022, .025), (.022, alto - .02)], 8, "viga", OSCURA)
    m.tubo(c + ARRIBA * (alto - .022), c + ARRIBA * alto, r, n=20 if malla.BAJO else 14, reg="viga", tono=tapa, caps=(False, True))
    a0 = m.r.uniform(0, 6.28)
    m.torno(c + V((math.cos(a0) * .03, math.sin(a0) * .03, alto)), [(.024, 0), (.030, .020), (.020, .046), (.024, .056)], 8, "lona", (.95, .52, .36))
    for i in range(bancos):
        a = a0 + 2 * math.pi * (i + m.r.uniform(-.12, .12)) / bancos
        q = c + V((math.cos(a), math.sin(a), 0)) * (r + .062)
        m.torno(q, [(.034, 0), (.024, .035), (.046, .072), (.0006, .080)], 10 if malla.BAJO else 9, "viga", por(tapa, m.r.uniform(.70, .90)))


@en_la_posada
def mesas(m):
    """Dos en la terraza y un barril que hace de tercera."""
    mesa_redonda(m, (.20, .17, TZ))
    mesa_redonda(m, (.44, -.13, TZ), .115, bancos=3)
    ob.barril(m, (.055, .43, TZ), .055, .14)
    ob.barril(m, (.20, -.20, 3 * ALZA + .004), .068, .165)
    ob.barril(m, (.34, -.13, 3 * ALZA + .004), .062, .150)


@en_la_posada
def mesa_de_afuera(m, c=(-.94, -1.02), tapa=(1.50, 1.26, .98)):
    """Mesa larga con sus dos bancos, sobre el barro, delante de la casa."""
    u, v = c
    for i in range(3):
        m.tabla((u - .22, v - .06 + .06 * i, .172), (u + .22, v - .06 + .06 * i, .172), .056, .024, ARRIBA, por(tapa, m.r.uniform(.86, 1.08)), rota=.012)
    for s in (-1, 1):
        for q in (-1, 1):
            m.viga((u + s * .15, v + q * .085, 0), (u + s * .15, v - q * .030, .160), .026, .030, tono=OSCURA, bisel=0, caps=False)
        for x in (-.15, .15):
            m.viga((u + x, v + s * .175, 0), (u + x, v + s * .165, .088), .030, .055, arriba=V((0, 1, 0)), tono=OSCURA, bisel=0, caps=False)
        m.tabla((u - .21, v + s * .170, .098), (u + .21, v + s * .172, .098), .075, .022, ARRIBA, por(tapa, m.r.uniform(.74, .90)))
    m.torno((u - .07, v + .02, .184), [(.028, 0), (.034, .024), (.022, .052), (.027, .064)], 8, "lona", (.95, .52, .36))


@en_la_posada
def toneles(m):
    """Contra la pared del frente, a los dos lados de la puerta; uno, acostado sobre sus calzas."""
    ob.barril(m, (-1.02, -.76, 0), .085, .200)
    ob.barril(m, (-.86, -.80, 0), .078, .185)
    ob.barril(m, (-.20, -.80, 0), .080, .190)
    ob.barril(m, (-.07, -.90, 0), .070, .165)


@en_la_posada
def palenque(m, c=(1.28, -.42), madera=OSCURA):
    """Donde se atan los caballos, con su bebedero hecho de un tronco, al lado de los escalones del este."""
    u, v = c
    for s in (-1, 1):
        O.poste(m, V((u, v + s * .24, -.02)), V((u + s * .008, v + s * .24, .27)), .024, tono=por(madera, m.r.uniform(.9, 1.1)), n=8, segs=1)
    m.tubo((u, v - .31, .225), (u, v + .31, .235), .018, .015, 8, tono=por(PALIDA, .85), segs=2, combado=.006)
    a = u - .115
    for x, b in ((-.055, -.5), (.055, .5)):
        m.viga((a + x, v - .19, .060), (a + x, v + .19, .060), .030, .100, tono=por(madera, m.r.uniform(.85, 1.05)), bisel=.2)
    for y in (-.185, .185):
        m.viga((a - .055, v + y, .060), (a + .055, v + y, .060), .030, .095, tono=por(madera, .9), bisel=.2)
    m.cara([V((a + x, v + y, .082)) for x, y in ((-.045, -.18), (.045, -.18), (.045, .18), (-.045, .18))], [uvr("acero", .3 + a, .05 + b) for a, b in ((0, 0), (.09, 0), (.09, .1), (0, .1))], ARRIBA, (.34, .42, .44))


@en_la_posada
def farol(m, hierro="hierro"):
    """El brazo de hierro con su copa, a la derecha de la puerta. La llama y la luz las pone Godot. Devuelve la punta."""
    o, d, L = paredes(W, D)[0]
    n = d.cross(ARRIBA)
    a = o + d * (L / 2 + .315) + n * .055 + ARRIBA * .45
    m.viga(a - ARRIBA * .04, a + ARRIBA * .06, .040, .014, arriba=n, reg=hierro, bisel=0, tono=.9)
    b = a + n * .11
    m.viga(a, b, .018, .018, reg=hierro, bisel=0, tono=1.0)
    m.tubo(b - ARRIBA * .09, b + ARRIBA * .05, .013, .017, 6, tono=.9)
    m.torno(b + ARRIBA * .03, [(.016, 0), (.034, .025), (.040, .055), (.030, .055), (.014, .02)], 8, hierro, 1.1)
    m.mancha(a + ARRIBA * .20, "hollin", .12, 0, .7)
    return m.M @ (b + ARRIBA * .085)


@en_la_posada
def sendero(m, tono=GRIS):
    """Las lajas grises que en el dibujo cruzan por delante de la puerta."""
    for u, v, w, h, g in ((-.64, -.86, .20, .15, .05), (-.42, -.87, .19, .15, .2), (-.55, -1.00, .20, .16, -.1), (-.33, -1.02, .17, .15, .3), (-.68, -1.12, .15, .13, -.4), (-.47, -1.15, .20, .15, .1),
                          (-.26, -1.17, .17, .14, -.3), (-.58, -1.26, .15, .13, .4), (-.38, -1.29, .19, .15, .2), (-.12, -1.10, .13, .11, .6)):
        m.bloque((u, v, .010), (w, h, .046), "roca", .016, g, (m.r.uniform(-.05, .05), m.r.uniform(-.05, .05)), por(tono, m.r.uniform(.66, .92)), jit=.019, sin=("z-",))


@pieza
def al_pie(m):
    """Piedras sueltas y yuyos, a manchones."""
    p = lambda u, v: BASE @ V((u, v, 0))
    for u, v in ((-1.18, -.66), (-1.20, -.50), (.10, -.76), (1.12, -.50), (1.14, .10), (.86, -.80)):
        m.roca(p(u, v), m.r.uniform(.030, .055), .7, m.r.uniform(.60, .85))
    for u, v in ((-1.17, -.60), (-.30, -.72), (.30, -.78), (1.13, -.30), (1.12, .30), (.95, -.74), (-1.22, -.10)):
        for _ in range(m.r.choice((2, 3, 5))):
            q = p(u + m.r.uniform(-.09, .09), v + m.r.uniform(-.04, .04))
            ob.yuyo(m, (q.x, q.y, 0), m.r.uniform(.05, .12), 5)


LUGARES = {}        # lo que Godot agrega, para la escena: lo deja armar()


def armar():
    m = Malla(1250)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    muros_bajos(m)
    esquinas(m); van("planta baja")
    puerta(m); van("puerta")
    cornisa(m)
    frente_alto(m)
    costados(m); van("planta alta")
    ventana_ataud(m)
    ventanucos(m); van("ventanas")
    armazon(m)
    techo(m); van("techo")
    boca = chimenea(m); van("chimenea")
    escalones(m); van("escalones")
    arcadas(m)
    piso_terraza(m); van("terraza")
    pilares(m); van("bolas")
    barandas(m); van("barandas")
    cartel_del_frente(m)
    cartel_de_atras(m); van("carteles")
    mesas(m)
    mesa_de_afuera(m)
    toneles(m)
    palenque(m); van("mesas y toneles")
    punta = farol(m)
    sendero(m)
    al_pie(m); van("suelo")
    print("  " + ", ".join(cuenta), flush=True)
    O.cerrar(m, 5, .012)
    LUGARES.update({"Humo": boca, "Farol": punta, "LuzDeAdentro": BASE @ V((.36, -.20, .46)),
                    # de dónde salen el humo y las llamas del daño: el lomo del techo, el piso de la terraza y la ventana del frente
                    "fuego_1": BASE @ V((CU + .20, CV + .02, z_techo(.20) + .12)), "fuego_2": BASE @ V((.33, .12, TZ + .06)), "fuego_3": BASE @ V((CU, CV - D2 / 2 - .10, 1.50))})
    return {"posada": m}


if __name__ == "__main__":
    taller.sacar("posada", armar, (1024, 1024), 5, salida=taller.COMUNES)
    escena = "edificios/edificio3.tscn"
    if (taller.RAIZ / "frente3d/escenas" / escena).exists():
        taller.anotar(escena, LUGARES)
