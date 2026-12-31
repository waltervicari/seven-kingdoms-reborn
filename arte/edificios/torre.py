"""La torre de la ciencia, de 2 x 3: un templete redondo de piedra parda, en tres pisos que se angostan, y arriba de todo, contra el cielo, una esfera de
acero rodeada de aros dorados que giran cuando hay gente estudiando.

La silueta y el lugar de cada parte salen del dibujo del mapa (RESEARCH, en I_FIRM.RES); la piedra en hiladas finas, las columnas ásperas y la esfera
calada, de la lámina de la enciclopedia. Es neutra: sirve para todas las naciones hasta que cada una tenga la suya. Cada parte es una función con el
material y el tono como parámetros, y TRAJE junta los de esta versión: una variante cambia eso, o reemplaza una función, sin rehacer el edificio.

Todo es redondo y se arma alrededor del eje de la torre: las funciones llevan @en_el_eje, y ahí un punto es p(radio, ángulo, alto), con el ángulo en
grados desde la puerta y creciendo hacia el este. El edificio entero está girado GIRO grados: la puerta mira al sur-sudeste, como en el mapa.
La obra y el derrumbe, en torre_obra.py. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import functools
import math
import pathlib
import sys

sys.path[:0] = [str(pathlib.Path(__file__).parents[1] / "normandos"), str(pathlib.Path(__file__).parent)]
import malla  # noqa: E402
import objetos as ob  # noqa: E402
import obra as O  # noqa: E402
import taller  # noqa: E402
from atlas import PX, REG  # noqa: E402
from malla import ARRIBA, Malla, V, pieza, por, ruido, terna, uvr  # noqa: E402
from mathutils import Matrix  # noqa: E402

EJE, GIRO = (-.03, -.66), 22            # dónde va el eje de la torre, y cuánto mira la puerta hacia el este
# (radio, alto) de cada escalón, de afuera hacia adentro; el último es el piso
ESCALONES = [(.86, .10), (.775, .20), (.69, .30)]
PISO = ESCALONES[-1][1]
MURO1, COLUMNAS, CORNISA1 = .49, .61, 1.14        # radio del muro de abajo y de la rueda de columnas, y desde dónde va la cornisa
TAMBOR, VANO = (.565, 1.45, 1.90), (1.545, 1.795)   # segundo piso: radio, desde y hasta; y desde y hasta dónde van las ventanas
REMATE = (.60, 2.00, 2.17)                          # el borde negro: radio de afuera, desde y hasta
CENTRO, ESFERA = 2.92, .265                         # la esfera
VENTANAS = [36 * i - GIRO for i in range(10)]         # hacia dónde miran las del segundo piso: la primera, al sur justo, y no a la puerta
PUERTA = 15.5                                       # medio ancho de la puerta, en grados

PARDA = (.53, .39, .36)                # la piedra del cuerpo: parda, tirando a malva, como en el mapa
TRAJE = {
    "escalones": ("roca", por(PARDA, .96)),
    "muro": ("roca", por(PARDA, .80)),
    "columnas": ("piedra", (.60, .40, .33)),       # ásperas y color ladrillo, en la lámina
    "cornisas": ("roca", por(PARDA, 1.10)),
    "faldones": ("roca", por(PARDA, .92)),
    "tambor": ("roca", por(PARDA, .94)),
    "remate": ("roca", (.095, .09, .10)),         # el borde negro
    "disco": ("cuadrante", .74),
    "esfera": ("orbe", 1.0),
    "aros": ("bronce", (1.16, 1.14, 1.08)),
    "aro_oscuro": ("bronce", (.17, .155, .15)),
    "peana": ("roca", (.17, .16, .175)),
    "eje": ("hierro", (.62, .62, .66)),
}


def p(r, a, z):
    """Un punto alrededor del eje: a grados desde la puerta, hacia el este."""
    a = math.radians(a)
    return V((r * math.sin(a), -r * math.cos(a), z))


def fuera(a):
    return p(1, a, 0)


def en_el_eje(f):
    """La parte se arma con el eje de la torre en el origen y la puerta al sur; esto la lleva a su lugar."""
    @pieza
    @functools.wraps(f)
    def g(m, *a, **k):
        antes = m.M
        m.M = antes @ Matrix.Translation((*EJE, 0)) @ Matrix.Rotation(math.radians(GIRO), 4, 'Z')
        try:
            return f(m, *a, **k)
        finally:
            m.M = antes
    return g


# ---------- con qué se arma todo: piedras curvas ----------
def gajo(m, perfil, a0, a1, reg="roca", tono=1.0, canto=.010, junta=.005, tapas=True, x=None):
    """Una piedra tallada en curva: el perfil (radio, alto), que sube por afuera y vuelve hacia adentro por arriba, llevado de a0 a a1 grados.
    De cerca, con los cantos matados; de lejos, sin. Es una pieza cerrada: por abajo y por adentro no, que nunca se ve."""
    t = por(terna(tono), m.r.uniform(.90, 1.10))
    rm = max(r for r, _ in perfil)
    g = math.degrees(junta / 2 / rm)
    a0, a1 = a0 + g, a1 - g
    lejos = malla.BAJO
    n = [V((b[1] - a[1], a[0] - b[0])).normalized() for a, b in zip(perfil, perfil[1:])]     # hacia afuera de cada tramo
    if not lejos and canto:                              # se mata cada arista del perfil que sobresale
        q, nn = [perfil[0]], []
        for i in range(1, len(perfil) - 1):
            a, b, c = perfil[i - 1:i + 2]
            if n[i - 1].x * n[i].y - n[i - 1].y * n[i].x > .25:
                la, lc = math.dist(a, b), math.dist(b, c)
                ka, kc = min(.4, canto / la), min(.4, canto / lc)
                q += [(b[0] + (a[0] - b[0]) * ka, b[1] + (a[1] - b[1]) * ka), (b[0] + (c[0] - b[0]) * kc, b[1] + (c[1] - b[1]) * kc)]
                nn += [(n[i - 1], 1.0), ((n[i - 1] + n[i]).normalized(), 1.16)]
            else:
                q.append(b)
                nn.append((n[i - 1], 1.0))
        q.append(perfil[-1])
        nn.append((n[-1], 1.0))
    else:
        q, nn = perfil, [(e, 1.0) for e in n]
    arco = math.radians(a1 - a0) * rm
    pasos = max(1, round((a1 - a0) / (15 if lejos else 11)))
    est = [(a0 + (a1 - a0) * i / pasos, 0.0) for i in range(pasos + 1)]
    if not lejos and canto:
        d = math.degrees(canto * .9 / rm)
        est = [(a0, 1.0), (a0 + d, 0.0)] + est[1:-1] + [(a1 - d, 0.0), (a1, 1.0)]
    al, an = REG[reg][3] / PX, REG[reg][2] / PX
    ku = min(1.0, (an - .03) / arco)
    cen = V((sum(r for r, _ in q) / len(q), sum(z for _, z in q) / len(q)))

    def punto(k, a, hundido):
        r, z = q[k]
        if hundido:                                      # la punta del gajo, un poco más chica: el canto de la junta
            e = V((r, z)) - cen
            e = e * (1 - min(.4, canto * .7 / max(1e-6, e.length)))
            r, z = cen.x + e.x, cen.y + e.y
        return p(r, a, z)
    for k, (nor, claro) in enumerate(nn):
        l = math.dist(q[k], q[k + 1])
        if l < 1e-5:
            continue
        kv = min(1.0, (al - .02) / l)
        u0, v0 = m.r.uniform(.01, max(.011, an - arco * ku - .015)), m.r.uniform(.008, max(.009, al - l * kv - .008))
        ids = []
        for i, (a, h) in enumerate(est):
            f = fuera(a) * nor.x + ARRIBA * nor.y
            if h:
                lado = p(1, a + 90, 0) * (-1 if i == 0 else 1)
                f = (f + lado * .8).normalized()
            u, c = u0 + arco * ku * (a - a0) / (a1 - a0), por(t, claro * (1.08 if h else 1))
            ids.append([m.vert(punto(k + s, a, h), f, uvr(reg, u, v0 + l * kv * (1 - s)), c, x) for s in (0, 1)])
        for e, f in zip(ids, ids[1:]):
            m.tri(e[0], f[0], f[1])
            m.tri(e[0], f[1], e[1])
    if tapas:
        for a, sg in ((est[0], -1), (est[-1], 1)):
            pts = [punto(k, *a) for k in range(len(q))]
            if abs(perfil[0][0] - perfil[-1][0]) > .03 and perfil[0][0] > perfil[-1][0]:       # hasta el fondo de la piedra
                pts.append(p(perfil[-1][0], a[0], perfil[0][1]))
            u0, v0 = m.r.uniform(.05, an - .4), m.r.uniform(.01, max(.011, al - .2))
            b = pts[0]
            m.cara(pts, [uvr(reg, u0 + min(.3, (e.xy - b.xy).length), min(al - .004, v0 + max(0, min(.18, e.z - b.z)))) for e in pts], p(1, a[0] + 90, 0) * sg, por(t, .82), x=x)


def rueda(m, perfil, cuantos, reg, tono, desde=0.0, parejo=.25, corre=.004, faltan=(), **k):
    """Una vuelta entera de piedras con el mismo perfil, de largos distintos. corre = cuánto se sale cada una de su lugar."""
    largos = [m.r.uniform(1 - parejo, 1 + parejo) for _ in range(cuantos)]
    total, a = sum(largos), desde
    for i, l in enumerate(largos):
        b = a + 360 * l / total
        dr, dz = m.r.uniform(-corre, corre), m.r.uniform(-corre, corre) * .6
        if i not in faltan:
            gajo(m, [(r + dr, z + dz) for r, z in perfil], a, b, reg, tono, **k)
        a = b


def hiladas(m, r, z0, z1, n, ancho, reg, tono, grueso=.09, vanos=(), corre=.004, **k):
    """Un muro redondo de piedras sueltas. vanos = [(ángulo del medio, medio ancho en grados, desde, hasta)]: los altos de las hiladas se acomodan a
    ellos. Debajo de lo que vuela, la lluvia dejó rayas oscuras."""
    cortes = sorted({z0, z1, *(z for v in vanos for z in v[2:] if z0 < z < z1)})
    altos = [z0]
    for a, b in zip(cortes, cortes[1:]):
        q = max(1, round(n * (b - a) / (z1 - z0)))
        pesos = [m.r.uniform(.82, 1.2) for _ in range(q)]
        for w in pesos:
            altos.append(altos[-1] + (b - a) * w / sum(pesos))
    sem = m.r.uniform(0, 50)
    for za, zb in zip(altos, altos[1:]):
        medio = (za + zb) / 2
        abiertos = sorted((c - w, c + w) for c, w, a, b in vanos if a < medio < b)
        if abiertos:
            tramos = [(e[1], f[0]) for e, f in zip(abiertos, abiertos[1:] + [(abiertos[0][0] + 360, 0)])]
        else:
            a = m.r.uniform(0, 40)
            tramos = [(a, a + 360)]
        for desde, hasta in tramos:
            cuantas = max(1, round(math.radians(hasta - desde) * r / ancho))
            largos = [m.r.uniform(.72, 1.3) for _ in range(cuantas)]
            a = desde
            for l in largos:
                b = a + (hasta - desde) * l / sum(largos)
                dr = m.r.uniform(-corre, corre)
                raya = min(1.0, max(0.0, .5 + 1.4 * ruido((math.radians(a + b) * 2.5, medio * .8, 0), 1.0, sem))) * max(0.0, 1 - (z1 - medio) / (z1 - z0) * 1.2)
                gajo(m, [(r + dr, za + .002), (r + dr, zb - .002), (r - grueso, zb - .002)], a, b, reg, por(tono, (1 - .34 * raya, 1 - .33 * raya, 1 - .36 * raya)), **k)
                a = b


# ---------- de abajo hacia arriba ----------
@en_el_eje
def escalinata(m, reg, tono, escalones=ESCALONES):
    """Tres escalones en círculo: lajas curvas, con el borde redondeado por las pisadas."""
    for i, (r, z) in enumerate(escalones):
        dentro = escalones[i + 1][0] - .02 if i + 1 < len(escalones) else .40
        rueda(m, [(r - .012, z - .125), (r - .008, z - .022), (r, z - .018), (r, z), (dentro, z)], 15 - 2 * i, reg, tono, desde=i * 13, corre=.005, canto=.012)


@en_el_eje
def muro_bajo(m, reg, tono):
    """El primer piso, macizo, con la puerta."""
    m.torno((0, 0, 0), [(MURO1 - .075, PISO - .02), (MURO1 - .075, CORNISA1)], 16, "hueco", .8)
    hiladas(m, MURO1, PISO, CORNISA1, 7, .22, reg, tono, vanos=[(0, PUERTA, PISO, PISO + .60)])


@en_el_eje
def puerta(m, reg, tono):
    """El marco: dos jambas de tres piedras y un dintel ancho, que vuelan del muro."""
    for s in (-1, 1):
        z = PISO
        for al in (.21, .18, .20):
            a, w = s * (PUERTA + 3.2), 5.0 + (1.0 if al == .18 else 0)
            gajo(m, [(MURO1 + .042, z + .003), (MURO1 + .042, z + al - .003), (MURO1 - .07, z + al - .003)], a - w, a + w, reg, tono)
            z += al
    gajo(m, [(MURO1 + .05, z), (MURO1 + .075, z + .11), (MURO1 - .02, z + .11)], -PUERTA - 11, PUERTA + 11, reg, por(tono, 1.12), canto=.014)


@en_el_eje
def columnata(m, reg, tono, cuantas=10):
    """Columnas ásperas de tambores sueltos, con basa y capitel cuadrados. La puerta queda entre dos."""
    alto = CORNISA1 - PISO
    for i in range(cuantas):
        a = 360 * (i + .5) / cuantas
        c, g = p(COLUMNAS, a, PISO), math.radians(a)
        t = por(tono, m.r.uniform(.90, 1.10))
        m.bloque(c + ARRIBA * .030, (.148, .148, .062), reg, .010, g, jit=.003, tono=por(t, .95), sin=("z-",))
        m.torno(c + ARRIBA * .060, [(.066, 0), (.071, .012), (.066, .026), (.056, .034)], 12, reg, por(t, 1.05))
        z, desde = .092, m.r.uniform(-.01, .01)
        corte = [z, z + (alto - .20) * (.34 + desde), z + (alto - .20) * (.68 - desde), alto - .105]
        for za, zb in zip(corte, corte[1:]):
            q = lambda z_: .053 - .009 * (z_ / alto) ** 1.5
            e = m.r.uniform(-.0015, .0025)
            perfil = [(q(za) + e, za), (q(zb) + e, zb)] if malla.BAJO else [(q(za) + e - .005, za), (q(za) + e, za + .008), (q(zb) + e, zb - .008), (q(zb) + e - .005, zb)]
            m.torno(c + V((m.r.uniform(-.002, .002), m.r.uniform(-.002, .002), 0)), perfil, 12, reg, por(t, m.r.uniform(.90, 1.10)), fase=m.r.uniform(0, 1))
        m.torno(c, [(.046, alto - .107), (.056, alto - .095), (.067, alto - .062)], 12, reg, por(t, 1.05))
        m.bloque(c + ARRIBA * (alto - .031), (.150, .150, .060), reg, .009, g, jit=.003, tono=por(t, 1.06), sin=("z+",))


@en_el_eje
def cornisa_baja(m, reg, tono):
    """Lo que apoya en las columnas: una viga de piedra y, arriba, la cornisa que vuela."""
    z, r = CORNISA1, COLUMNAS
    rueda(m, [(r + .070, z), (r + .075, z + .085), (r + .02, z + .085)], 13, reg, por(tono, .84), desde=7, parejo=.12)
    rueda(m, [(r + .055, z + .083), (r + .090, z + .088), (r + .140, z + .130), (r + .160, z + .136), (r + .160, z + .180), (r + .02, z + .180)], 15, reg, tono, desde=2, canto=.012)


@en_el_eje
def faldon(m, r0, z0, r1, z1, cuantas, reg, tono, filas=2, grueso=.024):
    """Lajas inclinadas, en filas que montan una sobre otra: cierran un piso contra el de arriba y echan el agua para afuera."""
    q = lambda t, e: (r0 + (r1 - r0) * t, z0 + (z1 - z0) * t + e)
    for i in range(filas):
        a, b = q(i / filas, .004 * i), q(min(1.0, (i + 1.35) / filas), .002)
        rueda(m, [(a[0] - .012, a[1] - .004), (a[0], a[1] + grueso), b], cuantas - 2 * i, reg, por(tono, .94 + .08 * i), desde=5 + 9 * i, corre=.006, canto=.008)


@en_el_eje
def tambor(m, reg, tono):
    """El segundo piso, con una rueda de ventanas: tres miran al frente."""
    r, z0, z1 = TAMBOR
    ancho = math.degrees(.090 / r)
    m.torno((0, 0, 0), [(r - .085, z0), (r - .085, z1)], 18, "hueco", .8)
    hiladas(m, r, z0, z1, 4, .19, reg, tono, vanos=[(a, ancho, *VANO) for a in VENTANAS])
    for a in VENTANAS:                        # antepecho y dintel, que vuelan
        gajo(m, [(r + .030, VANO[0] - .026), (r + .034, VANO[0] + .006), (r - .05, VANO[0] + .010)], a - ancho - 2.6, a + ancho + 2.6, reg, por(tono, 1.16), canto=.007)
        gajo(m, [(r + .016, VANO[1] - .004), (r + .022, VANO[1] + .034), (r - .02, VANO[1] + .034)], a - ancho - 3.2, a + ancho + 3.2, reg, por(tono, 1.10), canto=.007)


@en_el_eje
def cortinas(m, reg="manto", tono=.92, cuales=(-1, 1)):
    """El color del reino en dos de las tres ventanas del frente: un paño tenso que cierra el vano, con sus pliegues."""
    r, (z0, z1) = TAMBOR[0], VANO
    ancho = math.degrees(.088 / r)
    nu, nv = (4, 2) if malla.BAJO else (10, 4)
    for i in cuales:
        u0, v0, fase = m.r.uniform(.1, 2.2), m.r.uniform(.02, .5), m.r.uniform(0, 6)

        def f(k, j):
            s, q = k / nu, j / nv
            onda = (.007 if malla.BAJO else .010) * math.sin(fase + s * 15) * (.4 + .6 * q)
            return p(r + .002 + onda + .010 * q, VENTANAS[i] + ancho * (2 * s - 1), z1 + (z0 + .008 - z1) * q), uvr(reg, u0 + .25 * q, v0 + .17 * s), por(terna(tono), (.80 + .22 * q) * (1 + onda * 22))
        m.grilla(f, nu, nv, hacia=fuera(VENTANAS[i]))


@en_el_eje
def cornisa_alta(m, reg, tono):
    z, r = TAMBOR[2], TAMBOR[0]
    rueda(m, [(r + .01, z - .002), (r + .045, z + .004), (r + .095, z + .045), (r + .112, z + .050), (r + .112, z + .088), (r - .02, z + .088)], 13, reg, tono, desde=9, canto=.011)


@en_el_eje
def remate(m, reg, tono, disco, tono_disco):
    """El borde ancho y negro, y adentro el disco pulido donde se refleja todo."""
    r, z0, z1 = REMATE
    rueda(m, [(r - .012, z0), (r, z0 + .030), (r, z1 - .012), (r - .012, z1), (r - .100, z1), (r - .110, z1 - .06)], 10, reg, tono, parejo=.06, corre=.002, canto=.008)
    n, pasos, filas, r = 6, 3 if malla.BAJO else 6, 2 if malla.BAJO else 3, r - .098      # el disco, en seis chapas grabadas
    lw, lh = REG[disco][2] / PX, REG[disco][3] / PX
    for i in range(n):
        a0, t = 360 * i / n, por(terna(tono_disco), m.r.uniform(.92, 1.08))
        m.grilla(lambda j, k: (p(r - (r - .05) * k / filas, a0 + 60 * j / pasos, z1 - .052), uvr(disco, (i % 3 + j / pasos) * lw / 3, .004 + (lh - .008) * (r - .05) / r * k / filas), t), pasos, filas, hacia=ARRIBA)


@en_el_eje
def pie_de_la_esfera(m, peana, tono_peana, reg, tono, perilla, tono_perilla):
    """La peana, el eje que la atraviesa y su perilla. No gira."""
    z = REMATE[2] - .054
    m.torno((0, 0, z), [(.165, 0), (.170, .030), (.120, .044), (.110, .085), (.060, .110), (.045, .15)], 18, peana, tono_peana)
    m.torno((0, 0, 0), [(.036, z + .10), (.030, z + .30), (.030, CENTRO - ESFERA + .03)], 10, reg, por(terna(tono), 1.1))
    for zz, r in ((z + .27, .060), (CENTRO - ESFERA - .012, .082)):
        m.torno((0, 0, zz), [(.030, -.022), (r, -.010), (r, .010), (.030, .022)], 14, perilla, por(terna(tono_perilla), .75))
    m.torno((0, 0, CENTRO + ESFERA - .012), [(.060, 0), (.055, .014), (.022, .024), (.026, .050), (.018, .062), (.001, .068)], 12, perilla, por(terna(tono_perilla), .75))


@en_el_eje
def esfera(m, reg, tono):
    """La esfera de acero, en cuatro cuartos. La franja es media vuelta, de polo a polo."""
    cada, nv = (5, 9) if malla.BAJO else (9, 18)
    lw, lh = REG[reg][2] / PX, REG[reg][3] / PX
    cen = V((0, 0, CENTRO))
    for g in range(4):
        t, ids = por(terna(tono), m.r.uniform(.96, 1.04)), []
        for i in range(cada + 1):
            a = 90 * (g + i / cada)
            n = [p(math.cos(b), a, math.sin(b)) for b in (math.pi * (j / nv - .5) * .985 for j in range(nv + 1))]
            ids.append([m.vert(cen + q * ESFERA, q, uvr(reg, (g % 2 + i / cada) * lw / 2, .004 + (lh - .008) * (1 - j / nv)), t) for j, q in enumerate(n)])
        for e, f in zip(ids, ids[1:]):
            for j in range(nv):
                m.tri(e[j], f[j], f[j + 1])
                m.tri(e[j], f[j + 1], e[j + 1])


# ---------- lo que gira ----------
def _plano(n):
    n = V(n).normalized()
    a = n.cross(ARRIBA).normalized()
    return a, n.cross(a), n


def aro(m, normal, R, w, h, reg, tono, lados=60):
    """Un aro de barra rectangular, de R de radio al medio, w de ancho y h de grueso. La cara lleva la escala grabada; el canto, la parte lisa."""
    a, b, n = _plano(normal)
    x0, y0, lw, lh = REG[reg]
    largo, alto, cara = lw / PX, lh / PX, (72 if reg == "bronce" else lh / 2) / PX
    vueltas = max(1, round(2 * math.pi * R / largo * min(1.6, cara / w)))           # cuántas veces entra la franja, que empalma consigo misma
    k = max(2, round(lados / vueltas / (1.5 if malla.BAJO else 1)))
    c = 0 if malla.BAJO else min(w, h) * .20
    x, y = w / 2, h / 2
    sec = [(x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c), (-x + c, -y), (x - c, -y)] if c else [(x, -y), (x, y), (-x, y), (-x, -y)]
    t = terna(tono)
    for i in range(vueltas):
        for j, q in enumerate(sec):
            s = sec[(j + 1) % len(sec)]
            nn = V((s[1] - q[1], q[0] - s[0])).normalized()
            v0, v1 = (.004, cara - .004) if abs(nn.y) > .9 else (cara + .004, cara + .004 + min(alto - cara - .008, math.dist(q, s)))
            claro = 1.12 if abs(nn.x) > .1 and abs(nn.y) > .1 else 1.0
            ids = []
            for e in range(k + 1):
                an = 2 * math.pi * (i + e / k) / vueltas
                d = a * math.cos(an) + b * math.sin(an)
                ids.append([m.vert(d * (R + g[0]) + n * g[1], d * nn.x + n * nn.y, uvr(reg, .004 + (largo - .008) * e / k, v), por(t, claro)) for v, g in ((v0, q), (v1, s))])
            for e, f in zip(ids, ids[1:]):
                m.tri(e[0], f[0], f[1])
                m.tri(e[0], f[1], e[1])


# para dónde mira cada aro en reposo (este, norte, arriba), con la puerta al sur: el grande, casi de frente a la cámara, como en el dibujo
GRANDE, CHICO, ACOSTADO = (0, -.91, .42), (-.42, -.55, .72), (.16, .42, .89)


def anillos(m, reg, tono, oscuro, tono_oscuro):
    """Los tres aros, tomados uno del otro con pernos: el grande, el oscuro acostado y el chico. Todo alrededor del 0: gira de una pieza."""
    G = Matrix.Rotation(math.radians(GIRO), 3, 'Z')
    grande, chico, acostado = (G @ V(q).normalized() for q in (GRANDE, CHICO, ACOSTADO))
    aro(m, grande, .655, .122, .088, reg, tono, 72)
    aro(m, acostado, .525, .072, .046, oscuro, tono_oscuro, 60)
    aro(m, chico, .385, .070, .054, reg, por(terna(tono), .82), 52)
    for n1, n2, r0, r1 in ((grande, acostado, .50, .66), (chico, acostado, .37, .53), (chico, acostado, ESFERA - .01, .37)):
        d = n1.cross(n2).normalized()
        for s in (-1, 1):
            m.tubo(d * s * r0, d * s * r1, .020, .020, 8, reg=oscuro, tono=por(terna(tono_oscuro), 1.6), caps=(False, False))
            if r1 > .5:                       # la bisagra
                e = d * s
                T = Matrix(_plano(e)).transposed()
                m.torno(e * (r1 - .062 if r1 > .6 else r1 - .045), [(.022, -.012), (.040, -.008), (.040, .010), (.022, .014)], 10, reg, por(terna(tono), 1.1), giro=T)


# ---------- la alfombra y lo de alrededor ----------
@en_el_eje
def alfombra(m, reg="manto", tono=.86, ribete="lona", tono_ribete=(.92, .88, .80), escalones=ESCALONES):
    """La alfombra del reino: sale de la puerta, baja por los escalones abriéndose en abanico y termina en la tierra. Con un ribete de lino crudo."""
    e = .012
    camino, sombra = [(.36, PISO + e)], [.55]                                          # sombra: el doblez de abajo de cada escalón se ve más oscuro
    for i, (r, z) in enumerate(reversed(escalones)):
        abajo = z - .10
        camino += [(r + e, z + e), (r + e + .004, abajo + e)] if malla.BAJO else [(r - .09, z + e), (r + .002, z + e + .001), (r + e, z + e * .3), (r + e + .003, abajo + .034), (r + e + .012, abajo + e)]
        sombra += [1.08, .62] if malla.BAJO else [.96, 1.12, 1.10, .66, .74]
    camino.append((escalones[0][0] + .085, e))
    sombra.append(1.0)
    s = [0]
    for a, b in zip(camino, camino[1:]):
        s.append(s[-1] + math.dist(a, b))
    medio = lambda r: PUERTA - 1.5 + 4.5 * max(0, r - .46) / .45                      # medio ancho en grados
    u0, fase = m.r.uniform(.05, 1.6), m.r.uniform(0, 6)

    def tira(reg_, t, s0, s1, sube, nu, hasta=None, desde=0):
        def f(i, j):
            r, z = camino[desde + j]
            k = s0 + (s1 - s0) * i / nu
            arr = .0035 * math.sin(fase + k * 5 + s[desde + j] * 21)
            a = medio(r) * k
            return p(r + sube * .5 + (arr if z < .02 or abs(k) < 1 else 0), a + .5 * math.sin(fase + s[desde + j] * 6), z + sube + arr * .7), uvr(reg_, u0 + s[desde + j], .02 + .30 * (1 + k)), por(terna(t), sombra[desde + j] + arr * 24)
        m.grilla(f, nu, (hasta or len(camino) - 1) - desde, hacia=lambda q: V((q[0], q[1], 0)).normalized() * .8 + ARRIBA)
    tira(reg, tono, -1, 1, 0, 3 if malla.BAJO else 8)
    for g in (-1, 1):
        tira(ribete, tono_ribete, g * .98, g * .84, .004, 1)
    # la punta de abajo, con su franja y sus flecos
    r0, r1, z = camino[-1][0] - .050, camino[-1][0] - .022, camino[-1][1] + .005
    n = 4 if malla.BAJO else 8
    m.grilla(lambda i, j: (p((r0, r1)[j], medio(r0) * .84 * (2 * i / n - 1), z + .002 * math.sin(i)), uvr(ribete, u0 + .05 * j, .02 + .45 * i / n), terna(tono_ribete)), n, 1, hacia=ARRIBA)


@en_el_eje
def alrededor(m, aros, tono_aros, piedra, tono_piedra):
    """Señales de trabajo, juntas y del lado de la cámara: un aro nuevo sin montar, apoyado en los escalones, su cajón de herramientas y un barril de
    aceite. Al pie, piedras caídas y yuyos a manchones."""
    a = -61
    c = p(.985, a, .0)
    d = (fuera(a) * .90 + ARRIBA * .42).normalized()
    fuera_, m.M = m.M, m.M @ Matrix.Translation(c + ARRIBA * .155 - fuera(a) * .045)
    aro(m, d, .145, .036, .030, aros, por(terna(tono_aros), .80), 36)
    m.M = fuera_
    ob.cajon(m, p(1.02, -80, 0), .15, .10, .5, True)
    ob.barril(m, p(.955, -93, 0), .050, .125)
    for a, r, k in ((29, .95, .045), (36, 1.0, .028), (-26, .92, .026), (-104, .92, .040), (96, .93, .036), (128, .94, .05)):
        m.roca(p(r, a, k * .1), k, .7, .62)
    for a, r in ((27, .97), (33, .93), (40, .96), (-34, .92), (-99, .91), (-107, .92), (84, .92), (92, .95), (100, .92)):
        ob.yuyo(m, p(r, a, 0), m.r.uniform(.05, .11), 5)


def armar(traje=TRAJE):
    t = traje
    m = Malla(1230)
    cuenta, antes = [], 0

    def van(q):
        nonlocal antes
        cuenta.append(f"{q} {m.tris - antes}")
        antes = m.tris
    escalinata(m, *t["escalones"]); van("escalones")
    muro_bajo(m, *t["muro"])
    puerta(m, *t["cornisas"]); van("muro y puerta")
    columnata(m, *t["columnas"]); van("columnas")
    cornisa_baja(m, *t["cornisas"])
    faldon(m, COLUMNAS + .166, CORNISA1 + .176, TAMBOR[0] - .01, TAMBOR[1] + .05, 24, *t["faldones"]); van("cornisa y faldón")
    tambor(m, *t["tambor"]); van("tambor")
    cortinas(m); van("cortinas")
    cornisa_alta(m, *t["cornisas"])
    faldon(m, TAMBOR[0] + .118, TAMBOR[2] + .084, REMATE[0] - .02, REMATE[1] + .040, 18, *t["faldones"], filas=1)
    remate(m, *t["remate"], *t["disco"]); van("remate")
    pie_de_la_esfera(m, *t["peana"], *t["eje"], *t["aros"])
    esfera(m, *t["esfera"]); van("esfera")
    alfombra(m); van("alfombra")
    alrededor(m, *t["aros"], *t["escalones"]); van("alrededor")
    O.cerrar(m, 7, .010)
    g = Malla(1231)
    anillos(g, *t["aros"], *t["aro_oscuro"])
    g.hornear(32, suelo=False, suciedad=0)
    print("  " + ", ".join(cuenta) + f", anillos {g.tris}", flush=True)
    return {"torre": m, "gira_y_anillos": g}


if __name__ == "__main__":
    import torre_obra
    taller.sacar("torre", armar, (1024, 1024), 7, lugares={"gira_y_anillos": (*EJE, CENTRO)}, salida=taller.COMUNES,
                 obras=taller.con_obra({"torre": torre_obra}, sys.modules[__name__], O, ob))
