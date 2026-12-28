"""Casas normandas: entramado de madera, barro encalado, zócalo de piedra y techo de paja o de tablilla.

Silueta tomada de NO-1-1 a NO-3-4 (I_TOWN.RES): cal blanca partida por la madera, techo claro muy empinado, hastial al frente y chimenea baja y
clara atrás. Son dieciocho: nueve de una planta, cinco de dos y cuatro de tres, que es lo más que junta de cada tamaño un pueblo del juego (tablas
TOWNLAY y TOWNSLOT). Así ninguno repite una casa.

Una casa es una función que junta partes, y cada parte es otra: zocalo, planta (cuatro paredes de entramado), muros_de_piedra, voladizo, hastial,
techo_paja, techo_duro, techo_tablones, chimenea, buhardilla, cobertizo, galeria, escalera_fuera y pie, que junta lo de todos los días.
Medidas en celdas antes de achicarlas (pueblo.ESCALA). Frente al sur (-Y); el este es la otra cara que se ve en la partida: los códigos que terminan en
3 y 4 giran la casa y la ponen de costado. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
from types import SimpleNamespace

from mathutils import Matrix, Vector

from atlas import PX
import malla
import objetos as ob
from malla import ARRIBA, Malla, pieza, ruido, uvr
from obra import cumbrera_tablas, escudo_cometa, estandarte, pared_tablas, poste, techo_tablas, toldo, travesano

V = Vector
AL_ESTE = Matrix.Rotation(math.pi / 2, 4, "Z")      # lo que se arma mirando al sur queda mirando al este

# ---------- tonos: multiplican a la franja del atlas, de 0 a 2 ----------
# La tierra pisada es parda y oscura; la casa se recorta si el techo y la cal son bastante más claros. Cada casa tiene los suyos.
DORADA, CLARA, PLATA, MIEL = (1.66, 1.31, .78), (1.80, 1.60, 1.20), (1.36, 1.34, 1.26), (1.44, 1.07, .62)      # paja
TEJA_PLATA, TEJA_CLARA, TEJA_AHUMADA = (1.86, 1.82, 1.78), (1.98, 1.84, 1.62), (1.02, .90, .78)      # tablilla; la ahumada queda a mitad de camino entre la tierra y los techos claros
CAL, CREMA, TIZA = (1.74, 1.75, 1.82), (1.76, 1.65, 1.48), (1.68, 1.74, 1.90)                                                             # paredes
GRIS, PARDA, ROJIZA, OSCURA = (1.12, 1.03, .92), (1.16, .94, .73), (1.18, .86, .66), (.86, .73, .62)                                        # madera


def mad(m, k=1.0):
    """Tono de una pieza de madera: el de la casa, con su variación."""
    q = m.r.uniform(.84, 1.16) * k
    return tuple(c * q for c in getattr(m, "madera", GRIS))


def lados(w, d, cx=0, cy=0):
    """Las cuatro paredes, en orden sur, este, norte y oeste: esquina, dirección y largo."""
    return [(V((cx - w / 2, cy - d / 2, 0)), V((1, 0, 0)), w), (V((cx + w / 2, cy - d / 2, 0)), V((0, 1, 0)), d),
            (V((cx + w / 2, cy + d / 2, 0)), V((-1, 0, 0)), w), (V((cx - w / 2, cy + d / 2, 0)), V((0, -1, 0)), d)]


# ---------- techos ----------
def techo_paja(m, W, D, zb, pend, alero=.085, hastial=.075, hund=.05, tono=CLARA, sem=1.0, cola=(0, 0), remiendo=(), esp=.104, capa=.026, nuevo=0.0,
               lirios=0):
    """Techo de paja por capas, a dos aguas con la cumbrera a lo largo de Y, hundido por los años.
    cola = (adelante, atrás): 0 = hastial recto; .8 = faldón corto, como en las casas largas. nuevo = cuánto de paja nueva tiene la cumbrera.
    esp = lo gruesa que es: el borde que se ve en el alero y en el hastial. lirios = matas en la cumbrera, que se tapaba con barro y se plantaba.
    Devuelve zr, la altura de la cumbrera, y sobre(x, y), la de la paja en cada punto: lo que apoya encima sale de ahí."""
    media = W / 2 + alero
    zr = zb + pend * W / 2
    ze = zr - pend * media
    h0, h1 = (alero if c else hastial for c in cola)
    y0, y1 = -D / 2 - h0, D / 2 + h1
    r0, r1 = y0 + cola[0] * media, y1 - cola[1] * media

    def h(p):
        t = min(1, max(0, (p[1] - y0) / (y1 - y0)))
        s = min(1, abs(p[0]) / media)
        return -hund * math.sin(math.pi * t) * (1 - .55 * s) + .020 * ruido((p[0], p[1], 0), 1.9, sem) + .010 * ruido((p[0], p[1], 0), 5.0, sem + 2)
    for sg in (-1, 1):
        a, b = (y1, y0) if sg < 0 else (y0, y1)
        ra, rb = (r1, r0) if sg < 0 else (r0, r1)
        q = m.faldon_paja((sg * media, a, ze), (sg * media, b, ze), (0, ra, zr), (0, rb, zr), tono, h, capa, esp, u=(sem * 1.37 + (2.1 if sg > 0 else 0)) % 8)
        for k, (y, col) in enumerate(((a, cola[1] if sg < 0 else cola[0]), (b, cola[0] if sg < 0 else cola[1]))):
            if not col:
                canto_paja(m, q, k, V((0, -1 if y < 0 else 1, 0)), tono, esp, capa)
    # Al lado de la cumbrera las dos aguas quedan chatas, a esta altura sobre zr, y con un hueco al medio: el burlete se sienta ahí. Si flota, en las
    # casas que el juego pone de costado se ve el suelo por debajo.
    hy = math.hypot(1, pend)
    llano, gr, chato = min(.45 * esp, esp - .05 * pend) / hy, .040 + .27 * esp, .90
    for k, c in enumerate(cola):
        if not c:                       # la punta del hastial, entre las dos aguas
            sg, y = (-1, y0) if k == 0 else (1, y1)
            b = .14 if malla.BAJO else .085
            q = [V((x, y - sg * .003, z + h((x, y)))) for x, z in ((-b, zr - b * pend - .02), (b, zr - b * pend - .02), (b, zr + llano), (0, zr + llano + gr * chato * .85), (-b, zr + llano))]
            m.cara(q, [uvr("corte", .3 + p.x, max(.004, min(.27, zr + llano + gr * chato - p.z))) for p in q], (0, sg, 0), tuple(.72 * c_ for c_ in tono))
        if c:
            sg = -1 if k == 0 else 1
            y, r = (y0, r0) if k == 0 else (y1, r1)
            m.faldon_paja((sg * -media, y, ze), (sg * media, y, ze), (0, r, zr), (0, r, zr), tuple(q * .97 for q in tono), h, capa, esp, u=(sem * 2.1 + k + 4) % 8)
            for s2 in (-1, 1):              # la limatesa: un burlete que tapa la junta de las dos aguas, que se separan tanto como su grueso
                a, b = V((s2 * media, y, ze)), V((0, r, zr))
                fuera = (V((s2 * pend, 0, 1)).normalized() + V((0, sg * pend / c, 1)).normalized()) / 2
                pts = [a.lerp(b, i / 5) for i in range(6)]
                pts = [p + (fuera * (esp * (.80 if i else .55) + .008 * math.sin(i * 2.2)) if i < 5 else V((0, 0, llano))) + V((0, 0, h(p))) for i, p in enumerate(pts)]
                m.rollo_paja(pts, .066, tuple(q * .96 for q in tono), varas=False, n=6, chato=.62)
                lat = (b - a).cross(fuera).normalized() * .125
                for p, q in zip(pts[::2], pts[2::2] + pts[5:]):      # y por debajo, tapado, que entre el burlete y la paja no se vea el suelo
                    m.cara([p + e - fuera.normalized() * .035 for p, e in ((p, -lat), (q, -lat), (q, lat), (p, lat))], [uvr("paja", u, v) for u, v in ((1, .02), (1.3, .02), (1.3, .18), (1, .18))], fuera,
                           tuple(.75 * t for t in tono))
    n = 9
    pts = [V((0, r0 - (.03 if cola[0] else .012) + (r1 - r0 + (.03 if cola[0] else .012) + (.03 if cola[1] else .012)) * i / n, 0)) for i in range(n + 1)]
    pts = [p + V((0, 0, zr + h(p) + llano - .006)) for p in pts]
    m.rollo_paja(pts, gr, tuple(q * (1 + nuevo * k) for q, k in zip(tono, (.42, .32, .12))), chato=chato)
    for a, b in zip(pts[::3], pts[3::3]):      # y el hueco del medio, tapado
        m.cara([p + V((x, 0, -.020)) for p, x in ((a, -.09), (b, -.09), (b, .09), (a, .09))], [uvr("paja", u, v) for u, v in ((a.y + 3, .02), (b.y + 3, .02), (b.y + 3, .18), (a.y + 3, .18))], ARRIBA, tuple(.75 * q for q in tono))
    for sg, y, t_, a, b in remiendo:
        m.mancha((sg * media * t_, y, zr + (ze - zr) * t_ + .06), "remiendo", a, b, .9)
    if lirios:
        mata_de_lirios(m, [p + V((0, 0, gr * chato - .008)) for p in pts], lirios)
    return SimpleNamespace(zr=zr, sobre=lambda x, y: zr - pend * abs(x) + h((x, y)) + esp * math.hypot(1, pend))


def canto_paja(m, q, k, fuera, tono, esp, capa):
    """El corte de la paja en el hastial: grueso, con las capas de punta."""
    n = 4 if malla.BAJO else 9
    pts = []
    for i in range(n + 1):
        z = q["S"] * i / n
        x = q["xs"](i / n)[k]
        e = esp + capa * (.35 + .65 * ((i / n * 5) % 1))
        e *= min(1.0, .45 + z / .05 * .55)
        pts.append((q["pos"](x, z, e), q["pos"](x, z, -.012)))
    for (a, b), (c, d) in zip(pts, pts[1:]):
        m.canto_paja((a, c), (b, d), fuera, m.r.uniform(.86, 1.08), tono, m.r.uniform(.02, 1.4))


@pieza
def mata_de_lirios(m, pts, n):
    """Lirios en la cumbrera: las raíces sujetan el barro que la tapa. Todavía se hace así en Normandía."""
    for i in range(n):
        k = (i + m.r.uniform(.2, .8)) / n * (len(pts) - 1)
        p = pts[int(k)].lerp(pts[int(k) + 1], k % 1) + V((m.r.uniform(-.02, .02), 0, -.01))
        ob.yuyo(m, p, m.r.uniform(.07, .11), 5)
        f, t = V((m.r.uniform(-.02, .02), m.r.uniform(-.02, .02), m.r.uniform(.07, .10))), m.r.choice(((.62, .42, 1.25), (.75, .55, 1.3), (1.3, 1.25, 1.2)))
        if not malla.BAJO:
            for e in (V((1, 0, 0)), V((0, 1, 0))):
                for s in (1, -1):
                    m.cara([p + f - e * .010, p + f + ARRIBA * -.010, p + f + e * .010, p + f + ARRIBA * .013], [uvr("lienzo", .1, .1)] * 4, e.cross(ARRIBA) * s, t)


def techo_duro(m, W, D, zb, pend, alero=.075, hastial=.07, hund=.03, tono=TEJA_PLATA, sem=1, faltan=.015, suelto=1.7):
    """Techo de tablillas de roble a dos aguas, cumbrera a lo largo de Y: gruesas, levantadas y torcidas por el sol. Devuelve lo mismo que techo_paja."""
    zr = zb + pend * W / 2 + .02
    media = W / 2 + alero
    y0, y1 = -D / 2 - hastial, D / 2 + hastial
    ze = zr - pend * media

    def h(p):
        t = (p[1] - y0) / (y1 - y0)
        s = min(1, abs(p[0]) / media)
        return -hund * math.sin(math.pi * min(1, max(0, t))) * (1 - .5 * s) + .012 * ruido((p[0], p[1], 0), 2.2, sem) + .006 * ruido((p[0], p[1], 0), 6, sem)
    for sg in (-1, 1):
        a, b = (y1, y0) if sg < 0 else (y0, y1)
        a0, a1, c0, c1 = V((sg * media, a, ze)), V((sg * media, b, ze)), V((0, a, zr)), V((0, b, zr))
        m.tejado(a0, a1, c0, c1, tono, h, None, u=(sem * 1.9 + sg + 1) % 8, faltan=faltan, grueso=.026, suelto=suelto)
        m.viga(a0 + V((0, 0, h(a0) - .024)), a1 + V((0, 0, h(a1) - .024)), .022, .034, bisel=0, segs=3, tono=mad(m))
        for q0, q1 in ((a0, c0), (a1, c1)):      # tapajuntas del hastial
            m.viga(q0 + V((0, 0, h(q0) - .012)), q1 + V((0, 0, h(q1) - .008)), .028, .064, arriba=V((sg * pend, 0, 1)), bisel=.2, tono=mad(m, 1.25))
    n = 6
    for i in range(n):
        a, b = (V((0, y0 - .01 + (y1 - y0 + .02) * k / n, 0)) for k in (i, i + 1))
        cumbrera_tablas(m, a + V((0, 0, zr + h(a) + .010)), b + V((0, 0, zr + h(b) + .012)), .038, tono=1.35 * min(1, tono[0] / 1.86))
    return SimpleNamespace(zr=zr, sobre=lambda x, y: zr - pend * abs(x) + h((x, y)) + .03)


def techo_tablones(m, W, D, zb, pend, alero=.09, hastial=.09, tono=(1.36, 1.20, 1.00), piedras=2):
    """Techo de los pobres: tablas largas partidas a hacha, con dos palos cruzados y piedras para que no se vuelen."""
    zr = zb + pend * W / 2 + .02
    media = W / 2 + alero
    ze = zr - pend * media
    y0, y1 = -D / 2 - hastial, D / 2 + hastial
    for sg in (-1, 1):
        a, b = (y1, y0) if sg < 0 else (y0, y1)
        techo_tablas(m, (sg * media, a, ze), (sg * media, b, ze), (0, a, zr), (0, b, zr), ancho=.085, tono=tono, listones=(.10, .55), palos=2, piedras=piedras, grueso=.022, faltan=.0)
    cumbrera_tablas(m, V((0, y0 - .01, zr + .030)), V((0, y1 + .01, zr + .034)), .050, tono=1.3)
    return SimpleNamespace(zr=zr, sobre=lambda x, y: zr - pend * abs(x) + .045)


# ---------- paredes ----------
@pieza
def ventana(m, o, d, x, z, w, h, postigos=True, viga=.024, abre=None):
    """Hueco sin vidrio, como en el año 1000: marco grueso, dos barrotes y un postigo de tablas. abre: None = al azar; "arriba" = levantado con un
    palo; "izq" o "der" = abierto de ese lado."""
    n = d.cross(ARRIBA)
    p = lambda a, b, c=0.0: o + d * a + ARRIBA * b + n * c
    abre = abre or m.r.choice(("arriba", "izq", "der"))
    alza, gira, tonos = m.r.uniform(.70, 1.05), m.r.uniform(.15, .55), [mad(m, 1.3 if 4 <= i < 8 else 1.0) for i in range(12)]
    m.viga(p(x - .035, z - viga / 2), p(x + w + .035, z - viga / 2), .062, viga, tono=tonos[0], oculta=-n)
    m.viga(p(x - .025, z + h + viga / 2), p(x + w + .025, z + h + viga / 2), .055, viga * 1.15, tono=tonos[1], oculta=-n)
    for q in (x - viga / 2 + .004, x + w + viga / 2 - .004):
        m.viga(p(q, z), p(q, z + h), .046, viga, arriba=d, tono=tonos[2], caps=False, oculta=-n)
    if not malla.BAJO:
        for k in range(2):
            m.tubo(p(x + w * (k + 1) / 3, z, -.014), p(x + w * (k + 1) / 3, z + h, -.014), .0065, n=4, tono=tonos[3], caps=(False, False))
    m.mancha(p(x + w / 2, z - .03, .01), "chorro", w * .5, .14, .6)
    if not postigos:
        return
    k = 2 if malla.BAJO else 3
    if abre == "arriba":
        baja = -ARRIBA * math.cos(alza) + n * math.sin(alza)
        nn = ARRIBA * math.sin(alza) + n * math.cos(alza)
        for q in range(k):
            b = p(x + w * (q + .5) / k, z + h + .012, .034)
            m.viga(b, b + baja * h * (.98 + .04 * (q % 2)), w / k - .003, .013, arriba=nn, bisel=0, reg="tabla", tono=tonos[4 + q])
        if not malla.BAJO:
            m.viga(p(x, z + h, .034) + baja * h * .7 + nn * .009, p(x + w, z + h, .034) + baja * h * .7 + nn * .009, .020, .012, arriba=nn, bisel=0, reg="tabla", tono=tonos[8], caps=False)
            m.tubo(p(x + w * .5, z + .005, .02), p(x + w * .5, z + h + .012, .034) + baja * h * .92, .006, n=4, tono=tonos[9], caps=(False, False))
        return
    sg = -1 if abre == "izq" else 1
    q = x - viga if sg < 0 else x + w + viga
    dd = d * sg * math.cos(gira) + n * math.sin(gira)
    nn = n * math.cos(gira) - d * sg * math.sin(gira)
    for j in range(k):
        c = p(q, z + h / 2, .03) + dd * (w * (j + .5) / k)
        m.viga(c - ARRIBA * (h / 2 + .01), c + ARRIBA * (h / 2 + .005), .013, w / k - .003, arriba=dd, bisel=0, reg="tabla", tono=tonos[4 + j])
    if not malla.BAJO:
        for zz in (z + h * .22, z + h * .78):
            a = p(q, zz, .03) + nn * .010
            m.viga(a, a + dd * w * .95, .011, .014, bisel=0, reg="tabla", tono=tonos[8], caps=False)


@pieza
def puerta(m, o, d, x, z, w, h, arco=True, tono=1.45, fondo=.05, tablas=5, abierta=0.0, umbral=True):
    """Puerta de tablas con jambas gruesas y el dintel cortado en arco. abierta = cuánto se abre hacia afuera, en radianes: se ve lo oscuro de adentro."""
    n = d.cross(ARRIBA)
    p = lambda a, b, c=0.0: o + d * a + ARRIBA * b + n * c
    v = .044
    for q in (x - v / 2 + .005, x + w + v / 2 - .005):
        m.viga(p(q, z - .02), p(q, z + h + .01), .072, v, arriba=d, tono=mad(m), bisel=.24)
    m.viga(p(x - .06, z + h + v / 2), p(x + w + .06, z + h + v / 2 + m.r.uniform(-.008, .008)), .080, v * 1.15, tono=mad(m), bisel=.24, segs=2, combado=.004)
    if abierta:
        bis, c0 = p(x + .004, z, .014), 0.0
        dd, nn = d * math.cos(abierta) + n * math.sin(abierta), n * math.cos(abierta) - d * math.sin(abierta)
    else:
        bis, dd, nn = p(x, z, -fondo + .012), d, n
    tablas = 3 if malla.BAJO else tablas
    for k in range(tablas):
        a = bis + dd * (w * (k + .5) / tablas)
        q = tono * m.r.uniform(.88, 1.12)
        m.viga(a, a + ARRIBA * h, .02, w / tablas - .0035, arriba=dd, bisel=.1, reg="tabla", tono=(1.12 * q, 1.0 * q, .86 * q), caps=False)
    for zz in (h * .2, h * .78):
        a = bis + ARRIBA * zz + nn * .014
        m.viga(a + dd * .005, a + dd * w * .85, .008, .02, bisel=0, reg="hierro", tono=1.0, caps=False)
    if not malla.BAJO:
        m.bloque(bis + dd * w * .84 + ARRIBA * h * .48 + nn * .022, (.018, .018, .03), "hierro", .004)
    if arco:
        for sg, q in ((1, x), (-1, x + w)):
            a, b, c = p(q, z + h, -.004), p(q + sg * w * .34, z + h, -.004), p(q, z + h - w * .34, -.004)
            mid = p(q + sg * w * .10, z + h - w * .10, -.004)
            for t in ((a, b, mid), (a, mid, c)):
                m.cara(t, [uvr("viga", .1, .05), uvr("viga", .3, .05), uvr("viga", .2, .12)], n, mad(m))
            m.viga(b, mid, .05, .014, bisel=0, tono=mad(m, .8), caps=False)
            m.viga(mid, c, .05, .014, bisel=0, tono=mad(m, .8), caps=False)
    for k in range(2 if umbral else 0):
        m.bloque(p(x + w * (.28 + .46 * k), z - .045, .06 + m.r.uniform(-.01, .02)), (w * .56, .13, .055), "mampo", .016, giro=math.atan2(d.y, d.x) + m.r.uniform(-.08, .08), tono=1.25, jit=.012, sin=("z-",))
    m.mancha(p(x + w / 2, z, .02), "barro", .24, 0, .8)


@pieza
def pared(m, o, d, L, z0, z1, huecos=(), cal=CAL, estilo="reja", n=None, v=.036, entra=.014, solera=True, dintel=True, corte=None):
    """Una pared de entramado: el barro encalado metido y la madera saliente. Los postes se acomodan solos entre los huecos.
    huecos = [("p" puerta | "v" ventana, x, z desde el piso de la planta, ancho, alto, {opciones})].
    estilo: "reja" (postes y un travesaño a media altura, como en los dibujos del juego), "aspas" (riostras en las puntas) o "lisa" (postes solos)."""
    nor = d.cross(ARRIBA)
    p = lambda a, b, c=0.0: o + d * a + ARRIBA * b + nor * c
    m.muro(o + ARRIBA * z0 - nor * entra, d, L, z1 - z0, "revoque", [h[1:5] for h in huecos], tono=cal, corte=corte)
    n = n or max(2, round(L / .37))
    xs = [L * k / n for k in range(1, n)]
    for i, x in enumerate(xs):              # el que cae en un hueco se corre al medio de lo que queda libre al lado; si no hay lugar, sobra: está la jamba
        for h in huecos:
            a, b = h[1] - .03, h[1] + h[3] + .03
            if a - .03 < x < b + .03:
                otros = sorted([0, L] + [q for g in huecos if g is not h for q in (g[1] - .03, g[1] + g[3] + .03)])
                izq, der = max(q for q in otros if q <= a + .01), min(q for q in otros if q >= b - .01)
                x = (izq + a) / 2 if a - izq > der - b else (b + der) / 2
                x = x if max(a - izq, der - b) > .20 else -1
        xs[i] = x
    xs = sorted(x for x in xs if .08 < x < L - .08)
    xs = [x for i, x in enumerate(xs) if not i or x - xs[i - 1] > .08]
    if solera:
        m.viga(p(-.02, z0 + v / 2), p(L + .02, z0 + v / 2), .064, v, tono=mad(m), segs=2, combado=.004, oculta=-nor)
    if dintel:
        m.viga(p(-.025, z1 - v / 2), p(L + .025, z1 - v / 2), .068, v, tono=mad(m), segs=2, combado=.004, oculta=-nor)
    for x in [v * .42, *xs, L - v * .42]:
        a, q = m.r.uniform(-.006, .006), m.r.uniform(.9, 1.1)
        m.viga(p(x + a, z0 + v * .5), p(x - a, z1 - v * .5), .058, v * q, arriba=d, tono=mad(m), segs=2, combado=.006, caps=False, oculta=-nor)
    b = [0.0, *xs, L]
    zm = z0 + (z1 - z0) * m.r.uniform(.46, .56)
    for i, (xa, xb) in enumerate(zip(b, b[1:])):
        dq, t = m.r.uniform(-.006, .006), mad(m)
        if any(h[1] < xb - .02 and h[1] + h[3] > xa + .02 for h in huecos) or estilo == "lisa" or xb - xa < .14:
            continue
        if estilo == "aspas" and i in (0, len(b) - 2):
            za, zb = (z0 + .05, z1 - .05) if i else (z1 - .05, z0 + .05)
            m.viga(p(xa + .04, za, -.004), p(xb - .04, zb, -.004), .046, v * .85, tono=t, caps=False, segs=2, combado=.014, oculta=-nor)
        else:
            m.viga(p(xa, zm), p(xb, zm + dq), .050, v * .80, tono=t, caps=False, oculta=-nor)
    for h in huecos:
        (puerta if h[0] == "p" else ventana)(m, o, d, h[1], z0 + h[2], h[3], h[4], **(h[5] if len(h) > 5 else {}))


def planta(m, w, d, z0, z1, cal, sur=(), este=(), norte=(), oeste=(), estilos="raar", cx=0, cy=0, **k):
    """Las cuatro paredes de un piso. estilos: una letra por pared, sur, este, norte y oeste: r(eja), a(spas) o l(isa)."""
    for (o, dr, L), hs, e in zip(lados(w, d, cx, cy), (sur, este, norte, oeste), estilos):
        pared(m, o, dr, L, z0, z1, hs, cal, {"r": "reja", "a": "aspas", "l": "lisa"}[e], **k)


@pieza
def muros_de_piedra(m, w, d, z, tono=(1.5, 1.44, 1.32), sur=(), este=(), oeste=(), cx=0, cy=0, sueltas=7):
    """Planta baja de mampostería blanqueada a la cal, con piedras que asoman. huecos como en pared()."""
    for (o, dr, L), hs in zip(lados(w, d, cx, cy), (sur, este, (), oeste)):
        m.muro(o, dr, L, z, "mampo", [h[1:5] for h in hs], fondo=.07, tono=tono)
        for i in range(sueltas):
            x, q, g, t = m.r.choice((.03, L - .03, m.r.uniform(.05, L - .05))), m.r.uniform(.03, z - .04), m.r.uniform(-.12, .12), m.r.uniform(.66, .98)
            if not any(h[1] - .06 < x < h[1] + h[3] + .06 and q < h[2] + h[4] + .05 for h in hs):
                m.bloque(o + dr * x + ARRIBA * q, (.11, .05, .07), "mampo", .016, math.atan2(dr.y, dr.x), (0, g), tono=tuple(t * c for c in tono), jit=.008, sin=("y+",))
        for h in hs:
            (puerta if h[0] == "p" else ventana)(m, o, dr, h[1], h[2], h[3], h[4], **(h[5] if len(h) > 5 else {}))


@pieza
def hastial(m, o, d, L, z0, pend, cal=CAL, v=.034, hueco=None, estilo=0, entra=.014, postigos=False):
    """Triángulo del frente, entre la última viga y el techo. hueco = (x, z, ancho, alto) de una ventana. estilo: 0 poste al medio, 1 con dos
    puntales, 2 con dos postes al lado de la ventana."""
    n = d.cross(ARRIBA)
    H = pend * L / 2
    p = lambda a, b, c=0.0: o + d * a + ARRIBA * (z0 + b) + n * c
    m.muro(o + ARRIBA * z0 - n * entra, d, L, H, "revoque", [hueco] if hueco else [], tono=cal, corte=lambda x: max(0.0, pend * min(x, L - x)))
    s = v * .3
    for q0, q1 in ((0, L / 2), (L, L / 2)):
        m.viga(p(q0, -s), p(q1, H - s), .058, v, arriba=ARRIBA, tono=mad(m), segs=2, combado=.005, oculta=-n)
    if not hueco:
        m.viga(p(L / 2, 0), p(L / 2, H * .97), .056, v, arriba=d, tono=mad(m), caps=False, oculta=-n)
    zc = H * .48
    if hueco:
        zc = hueco[1] + hueco[3] + .03
        ventana(m, o + ARRIBA * z0, d, *hueco, postigos=postigos)
    xa = zc / pend
    if hueco or estilo:
        m.viga(p(xa, zc), p(L - xa, zc), .052, v * .9, tono=mad(m), caps=False, oculta=-n)
    if estilo == 1:
        for a, b in ((L * .22, L * .44), (L * .78, L * .56)):
            m.viga(p(a, 0), p(b, zc), .046, v * .8, tono=mad(m), caps=False, segs=2, combado=.01, oculta=-n)
    if estilo == 2 and hueco:
        for a in (hueco[0] - .05, hueco[0] + hueco[2] + .05):
            m.viga(p(a, 0), p(a, min(zc, pend * min(a, L - a))), .05, v * .8, arriba=d, tono=mad(m), caps=False, oculta=-n)


@pieza
def hastial_tablas(m, o, d, L, z0, pend, tono=1.25, hueco=None):
    """El mismo triángulo, cerrado con tablas de pie."""
    n, H, q = d.cross(ARRIBA), pend * L / 2, 5 if malla.BAJO else 15
    fila = m.r.randrange(5)
    for i in range(q):
        x0, x1 = L * i / q, L * (i + 1) / q - (0 if malla.BAJO else .003)
        z = [(x0, -.01), (x1, -.01)] + ([(L / 2, H)] if x0 < L / 2 < x1 else [])
        z[2:2] = [(x1, pend * min(x1, L - x1))]
        z.append((x0, pend * min(x0, L - x0)))
        k = uvr("tabla", .3, .0)
        m.cara([o + d * a + ARRIBA * (z0 + b) for a, b in z], [uvr("tabla", .3 + b, .003 + ((i * 3 + fila) % 8) * 22 / PX + (a - x0) / (x1 - x0) * (.12 if malla.BAJO else .043)) for a, b in z], n, mad(m, tono))
    travesano(m, o + n * .004, d, H * .5 / pend, L - H * .5 / pend, z0 + H * .5, .040, tono=mad(m))
    if hueco:
        ventana(m, o + ARRIBA * z0 + n * .012, d, *hueco, postigos=False)


@pieza
def zocalo(m, w, d, h, cx=0, cy=0, puertas=(), sale=.025, piedras=6, tono=(1.35, 1.30, 1.20)):
    """Base de piedra: paño de mampostería con piedras sueltas que asoman. puertas = [(pared, de x, a x)]."""
    for k, (o, dr, L) in enumerate(lados(w + 2 * sale, d + 2 * sale, cx, cy)):
        m.muro(o, dr, L, h, "mampo", paso=.16, tono=tono)
        n = dr.cross(ARRIBA)
        m.cara([o + ARRIBA * h, o + dr * L + ARRIBA * h, o + dr * L + ARRIBA * h - n * .06, o + ARRIBA * h - n * .06],
               [uvr("mampo", 0, .1), uvr("mampo", L, .1), uvr("mampo", L, .16), uvr("mampo", 0, .16)], ARRIBA, tono)
        for i in range(piedras if k in (0, 1) else 2):
            x, g, t, q = m.r.uniform(.03, L - .03), m.r.uniform(.05, .095), m.r.uniform(.8, 1.15), m.r.random()
            if not any(kk == k and a - .02 < x - sale < b + .02 for kk, a, b in puertas):
                m.roca(o + dr * x + ARRIBA * (.012 + max(.01, h - g * .4 - .012) * q) - n * .010, g * .55, .75, t)


@pieza
def voladizo(m, w, d, z, v, cabezas=5):
    """El piso de arriba sale sobre el de abajo: las cabezas de las vigas al frente y al este, y el entablado visto de abajo."""
    w2, d2 = w + 2 * v, d + 2 * v
    m.cara([V((-w2 / 2, -d2 / 2, z)), V((w2 / 2, -d2 / 2, z)), V((w2 / 2, d2 / 2, z)), V((-w2 / 2, d2 / 2, z))], [uvr("tabla", a, b) for a, b in ((0, .02), (.7, .02), (.7, .3), (0, .3))], (0, 0, -1), (.5, .5, .5))
    for i in range(cabezas):
        f = (i + .5) / cabezas
        x, y = w * (f - .5), d * (f - .5)
        m.viga((x, -d2 / 2 - .032, z - .016), (x, -d / 2 + .08, z - .016), .044, .046, tono=mad(m), bisel=.12)
        m.viga((w2 / 2 + .026, y, z - .016), (w / 2 - .08, y, z - .016), .044, .046, tono=mad(m), bisel=.12)


# ---------- chimeneas ----------
@pieza
def chimenea(m, x, y, z0, z1, a=.20, b=.18, tipo="piedra", tono=(1.46, 1.40, 1.28)):
    """Baja, ancha y torcida, clara como en el dibujo del juego. tipo: "piedra" = de campo, juntada con barro; "barro" = campana de zarzo embarrado."""
    c, ladeo = V((x, y, 0)), V((m.r.uniform(-.018, .018), m.r.uniform(-.018, .018), 0))
    z1 -= .07
    H = z1 - z0
    if tipo == "barro":
        r = (a + b) / 4
        sem, k = m.r.uniform(0, 50), 7 if malla.BAJO else 12
        perf = [(1.28, 0, 1.0), (1.18, .5, 1.0), (1.02, .84, .92), (.96, 1.0, .70), (.44, .985, .40)]

        def g(i, j):
            q, f, t = perf[j]
            an = 2 * math.pi * (i % k) / k
            q *= 1 + .16 * ruido((math.cos(an), math.sin(an), f * 1.5), 1.5, sem)
            return c + V((math.cos(an) * r * q, math.sin(an) * r * q, z0 + H * f + (.022 * ruido((math.cos(an), math.sin(an), 5), 1.2, sem) if j > 2 else 0))), uvr("revoque", 1 + sem % 3 + i / k * .7, .01 + (1 - f) * min(.45, H)), tuple(q_ * t * .78 for q_ in CREMA)
        m.grilla(g, k, len(perf) - 1, hacia=lambda p: V((p[0] - x, p[1] - y, .06)))
        boca = r * .50
    else:
        def esq(sx, sy, z):
            f = (z - z0) / H
            k = 1.10 - .20 * f
            return c + ladeo * f + V((sx * a / 2 * k, sy * b / 2 * k, z))
        for (s0, s1) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            u, n = m.r.uniform(0, 7), 1 if malla.BAJO else 2
            fuera = V((s0[0] + s1[0], s0[1] + s1[1], 0))

            def f(i, j):
                q, z = i / n, z0 + H * j / n
                p = esq(*s0, z).lerp(esq(*s1, z), q)
                return p + fuera * (.010 * ruido(p, 9, 3) if 0 < i < n else 0), uvr("mampo", u + q * a * 1.5, min(.8, (z1 - z) * 1.5) + .02), tono
            m.grilla(f, n, n, hacia=fuera)
        for _ in range(7):            # piedras que asoman del barro
            s, q, z, g = m.r.choice(((0, -1), (1, 0), (-1, 0))), m.r.uniform(-.7, .7), z1 - m.r.uniform(.05, .22), m.r.uniform(.030, .046)
            e = esq(s[0] or q, s[1] or q, z)
            m.roca(e, g, .8, m.r.uniform(.85, 1.25))
        for i in range(7):             # las de arriba: dos lajas y lo demás cascotes, mal puestos
            an = 2 * math.pi * (i + m.r.uniform(-.25, .25)) / 7
            if i % 4:
                m.roca(c + ladeo + V((math.cos(an) * a * .40, math.sin(an) * b * .40, z1 + m.r.uniform(-.012, .006))), m.r.uniform(.034, .050), .75, m.r.uniform(.70, 1.10))
                continue
            p = c + ladeo + V((math.cos(an) * a * .36, math.sin(an) * b * .36, z1 + m.r.uniform(-.006, .014)))
            t = m.r.uniform(.72, 1.08)
            m.bloque(p, (m.r.uniform(.060, .085), m.r.uniform(.09, .14), m.r.uniform(.030, .058)), "mampo", .010, an, (m.r.uniform(-.14, .14), m.r.uniform(-.14, .14)), tono=tuple(t * q * 1.05 for q in tono), jit=.010)
        boca = min(a, b) * .26
    k = 5 if malla.BAJO else 8
    m.cara([c + ladeo * (tipo != "barro") + V((math.cos(6.283 * i / k) * boca, math.sin(6.283 * i / k) * boca, z1 + (-.010 if tipo == "barro" else .012))) for i in range(k)], [uvr("hueco", .05, .05)] * k, ARRIBA, (.6, .6, .6))
    m.mancha((x, y, z1 + .03), "hollin", .11, 0, .85)
    for o, d, L in lados(a, b, x, y)[:2]:
        m.mancha(o + d * (L * m.r.uniform(.3, .7)) + ARRIBA * z1, "chorro", .05, .22, .7)


# ---------- lo que se le agrega a una casa ----------
@pieza
def buhardilla(m, x, y, zb, w=.26, h=.15, pend=1.0, fondo=.34, techo="paja", tono=CLARA, cal=CAL, esp=.070, hueco=(.075, .035, .11, .13)):
    """Una ventana que sale del techo, al este, con su propio techito: x = dónde queda su frente."""
    M = m.M
    m.M = M @ Matrix.Translation((x - fondo / 2, y, 0)) @ AL_ESTE
    S, E, N, O = lados(w, fondo)
    pared(m, *S, zb, zb + h, [("v", *hueco, {"abre": "arriba"})] if hueco else (), cal, "lisa", 1)
    for o, d, L in (E, O):
        m.muro(o + ARRIBA * (zb - .25) - d.cross(ARRIBA) * .004, d, L, h + .25, "revoque", tono=cal)
    hastial(m, *S, zb + h, pend, cal)
    if techo == "paja":
        techo_paja(m, w, fondo, zb + h, pend, .05, .05, .012, tono, m.r.uniform(1, 9), esp=esp, capa=.018)
    else:
        techo_duro(m, w, fondo, zb + h, pend, .05, .05, .01, tono, m.r.uniform(1, 9))
    m.M = M


@pieza
def cobertizo(m, x, y0, y1, za, sale=.26, baja=.17, techo="paja", tono=CLARA, postes=3):
    """Un techo contra la pared del este, sobre postes: x = la pared; za = a qué altura se apoya."""
    xf = x + sale
    a0, a1, c0, c1 = V((xf + .05, y0 - .05, za - baja - .03)), V((xf + .05, y1 + .05, za - baja - .03)), V((x - .02, y0 - .03, za)), V((x - .02, y1 + .03, za))
    if techo == "paja":
        q = m.faldon_paja(a0, a1, c0, c1, tono, None, .018, .066, u=m.r.uniform(0, 7), redondo=0)
        for k, fuera in ((0, V((0, -1, 0))), (1, V((0, 1, 0)))):
            canto_paja(m, q, k, fuera, tono, .066, .018)
    elif techo == "teja":
        m.tejado(a0, a1, c0, c1, tono, None, None, u=m.r.uniform(0, 7), grueso=.024, suelto=1.6)
    else:
        techo_tablas(m, a0, a1, c0, c1, .08, tono=tono, listones=(), piedras=2)
    m.viga(V((xf, y0 - .03, za - baja - .035)), V((xf, y1 + .03, za - baja - .035)), .040, .040, tono=mad(m), segs=2, combado=.005)
    for i in range(postes):
        y = y0 + (y1 - y0) * i / (postes - 1)
        m.viga((xf, y, 0), (xf + m.r.uniform(-.008, .008), y, za - baja - .05), .040, .040, arriba=V((1, 0, 0)), tono=mad(m), segs=2, combado=.006, caps=False)


@pieza
def escalera_fuera(m, x, ya, yb, za, descanso=.26):
    """Escalera de tablas contra la pared del este, de ya (abajo) a yb, con su descanso y su baranda. x = el medio de los escalones."""
    q = 4 if malla.BAJO else 8
    for i in range(q):
        f = (i + .5) / q
        m.viga((x - .075, ya + (yb - ya) * f, .04 + (za - .04) * f), (x + .075, ya + (yb - ya) * f, .04 + (za - .04) * f), .075, .016, reg="tabla", bisel=0, tono=mad(m, 1.2))
    for s in (-1, 1):
        m.viga((x + s * .078, ya - .03, .0), (x + s * .078, yb, za - .015), .020, .046, tono=mad(m), bisel=0)
    m.viga((x, yb, za - .008), (x, yb + descanso, za - .008), .175, .020, reg="tabla", bisel=0, tono=mad(m, 1.2))
    for y in (yb + .02, yb + descanso - .02):
        poste(m, (x + .07, y, 0), (x + .07, y, za + .19), .014, tono=mad(m), n=5)
    m.tubo((x + .07, ya + .02, .24), (x + .07, yb + .02, za + .18), .010, n=4, tono=mad(m))
    m.tubo((x + .07, yb + .02, za + .18), (x + .07, yb + descanso, za + .18), .010, n=4, tono=mad(m))


@pieza
def galeria(m, o, d, xa, xb, z, sale=.17, alto=.17, al_suelo=True, puntales=False):
    """Balcón de tablas a lo largo de una pared: piso, postes, baranda y, si no llega al suelo, puntales a la pared."""
    n = d.cross(ARRIBA)
    p = lambda a, b, c: o + d * a + n * b + ARRIBA * c
    for i in range(1 if malla.BAJO else 3):
        k = 1 if malla.BAJO else 3
        b = sale * (i + .5) / k
        m.viga(p(xa - .01, b, z), p(xb + .01, b, z), sale / k - .004, .020, arriba=ARRIBA, reg="tabla", bisel=0, tono=mad(m, 1.25))
    m.viga(p(xa - .02, sale - .01, z - .028), p(xb + .02, sale - .01, z - .028), .036, .038, tono=mad(m), segs=2, combado=.004)
    k = max(2, round((xb - xa) / .28))
    for i in range(k + 1):
        x = xa + (xb - xa) * i / k
        m.viga(p(x, sale - .012, 0 if al_suelo else z - .04), p(x, sale - .012, z + alto), .030, .030, arriba=d, tono=mad(m), caps=False)
        if puntales:
            m.viga(p(x, .0, z - .17), p(x, sale - .02, z - .03), .028, .030, tono=mad(m), caps=False)
    m.viga(p(xa - .02, sale - .012, z + alto), p(xb + .02, sale - .012, z + alto), .034, .028, tono=mad(m), segs=2, combado=.004)
    if not malla.BAJO:
        for i in range(round((xb - xa) / .075)):
            x = xa + .04 + i * .075
            m.viga(p(x, sale - .012, z + .01), p(x + m.r.uniform(-.004, .004), sale - .012, z + alto), .010, .020, arriba=d, bisel=0, reg="tabla", tono=mad(m), caps=False)


@pieza
def colmenas(m, x, y, n=3, paso=.13):
    """Colmenas de paja trenzada sobre un banco, a lo largo de Y."""
    L = n * paso
    m.viga((x, y - .02, .085), (x, y + L - .02, .085), .11, .018, reg="tabla", bisel=0, tono=mad(m, 1.2))
    for q in (y + .02, y + L - .06):
        m.viga((x, q, 0), (x, q, .08), .08, .022, arriba=V((0, 1, 0)), bisel=0, tono=mad(m))
    for i in range(n):
        r, t = m.r.uniform(.046, .054), m.r.uniform(1.35, 1.7)
        c = V((x, y + paso * (i + .35), .094))
        m.torno(c, [(r, 0), (r * 1.06, .03), (r * .94, .06), (r * .62, .085), (r * .18, .100), (.001, .104)], 10, "corte", (t, t * .86, t * .58))
        m.cara([c + V((r * 1.06, a, b)) for a, b in ((-.010, .004), (.010, .004), (.010, .020), (-.010, .020))], [uvr("hueco", .1, .05)] * 4, (1, 0, 0), (.6, .6, .6))


@pieza
def cueros(m, a, b, z=.30):
    """Un cuero estirado en un bastidor de palos, contra la pared."""
    a, b = V(a), V(b)
    n = (b - a).cross(ARRIBA).normalized()
    for q in (a, b):
        m.tubo(q + n * .06, q + ARRIBA * z, .010, n=5, tono=mad(m))
    for f in (.18, .92):
        m.tubo(a.lerp(b, -.08) + ARRIBA * z * f + n * .06 * (1 - f), a.lerp(b, 1.08) + ARRIBA * z * f + n * .06 * (1 - f), .009, n=5, tono=mad(m))
    k = [(.12, .26), (.30, .22), (.50, .30), (.70, .22), (.88, .26), (.80, .52), (.92, .82), (.64, .78), (.5, .88), (.36, .78), (.08, .82), (.20, .52)]
    m.cara([a.lerp(b, u) + ARRIBA * z * v + n * (.06 * (1 - v) + .004) for u, v in k], [uvr("lienzo", .05 + .2 * u, .05 + .2 * v) for u, v in k], n, (1.10, .82, .56))


def pie(m, w, d, cosas=(), cx=0, cy=0, yuyos=14):
    """Lo que se junta contra una casa: yuyos al pie de las paredes y alguna cosa de todos los días. cosas = [("barril", x, y, ...)], funciones de
    objetos.py con sus argumentos. Va antes de cerrar(). Todo a menos de 0,6 del centro: en un pueblo grande las casas están muy juntas."""
    m.sembrar("pie")
    for _ in range(yuyos):
        k, s, e, f, h = m.r.random() - .5, m.r.choice(("o", "e", "n", "o", "e", "s")), m.r.uniform(-.01, .01), m.r.uniform(-.01, .01), m.r.uniform(.05, .10)
        x, y = {"o": (-.5, k), "e": (.5, k), "n": (k, .5), "s": (.35 if k > 0 else -.35, -.5)}[s]
        ob.yuyo(m, (cx + x * (w + .12) + e, cy + y * (d + .12) + f, 0), h, 5)
        m.sembrar(f"pie{k}")
    for q, *a in cosas:
        m.sembrar(f"{q}{a}")
        k = a.pop() if a and isinstance(a[-1], dict) else {}
        getattr(ob, q)(m, *a, **k)


def cerrar(m, sem, amp=.018, inclina=(0, 0), rayos=40, suciedad=.75):
    m.deformar(amp, 1.5, sem, .5, inclina)
    m.hornear(rayos, suciedad=suciedad, sem=sem)
    return m


# ---------- de una planta: NO-1-1 a NO-1-4 ----------
def chica_arco():
    """La del dibujo: hastial al frente, puerta de arco al medio, paja clara y la chimenea atrás."""
    m = Malla(11)
    m.madera = PARDA
    w, d, zz, pend = .76, .80, .08, 1.08
    z1 = zz + .60
    zocalo(m, w, d, zz, puertas=[(0, .24, .52)])
    planta(m, w, d, zz, z1, CAL, [("p", .255, 0, .25, .45)], [("v", .16, .22, .13, .15), ("v", .54, .22, .13, .15)], estilos="rrlr")
    hastial(m, *lados(w, d)[0], z1, pend, CAL, estilo=1)
    t = techo_paja(m, w, d, z1, pend, sem=1.3, tono=CLARA, cola=(0, .8), nuevo=.12)
    chimenea(m, .05, d / 2 - .30, z1, t.zr + .20)
    pie(m, w, d, (("barril", (.47, .30, 0)), ("gallina", (-.30, -.53), 40)))
    return cerrar(m, 1.0)


def chica_larga():
    """La casa larga: gente de un lado y animales del otro, bajo un solo techo de paja con las puntas en faldón."""
    m = Malla(22)
    m.madera = GRIS
    w, d, zz, pend = .68, .86, .07, 1.08
    z1 = zz + .54
    zocalo(m, w, d, zz, puertas=[(1, .23, .49), (1, .57, .84)], piedras=7)
    S, E, N, O = lados(w, d)
    medio = .51                                  # hasta acá, barro; desde acá, el establo de tablones
    pared(m, *S, zz, z1, [("v", .30, .17, .13, .15)], CREMA)
    pared(m, E[0], E[1], medio, zz, z1, [("p", .25, 0, .22, .42), ("v", .06, .18, .12, .13)], CREMA, "lisa", 2)
    pared(m, O[0] + O[1] * (d - medio), O[1], medio, zz, z1, (), CREMA)
    tb = (1.62, 1.50, 1.32)
    pared_tablas(m, E[0] + E[1] * medio, E[1], d - medio, zz - .02, z1, [(.07, zz - .02, .23, .42)], .052, tb)
    pared_tablas(m, *N, zz - .02, z1, (), .052, tb)
    pared_tablas(m, O[0], O[1], d - medio, zz - .02, z1, (), .052, tb)
    for o, dr, L in ((E[0] + E[1] * medio, E[1], d - medio), N, (O[0], O[1], d - medio)):
        travesano(m, o, dr, -.01, L + .01, z1 - .03, .05, tono=mad(m))
        travesano(m, o, dr, -.01, L + .01, zz + .11, .036, tono=mad(m))
    for z in (.06, .15):                         # la media puerta del establo
        m.viga(E[0] + E[1] * (medio + .07) + V((.03, 0, zz + z)), E[0] + E[1] * (medio + .30) + V((.03, 0, zz + z)), .018, .07, reg="tabla", tono=mad(m, 1.2))
    t = techo_paja(m, w, d, z1, pend, alero=.095, sem=2.7, tono=DORADA, hund=.075, cola=(.8, .8), nuevo=.1, remiendo=[(1, .20, .55, .15, .16)])
    chimenea(m, .03, -.10, z1 + .2, t.zr + .19, tipo="barro")
    bebedero(m, w / 2 + .17, .22)
    pie(m, w, d, (("barril", (.44, -.42, 0)),))
    return cerrar(m, 2.0, .022, inclina=(.012, 0))


@pieza
def bebedero(m, x, y, largo=.26):
    """Un tronco ahuecado con agua."""
    m.viga((x, y, .055), (x + .02, y + largo, .055), .085, .075, tono=mad(m, 1.1), bisel=.25)
    m.cara([V((x + a, y + b, .094)) for a, b in ((-.028, .025), (.028, .025), (.048, largo - .025), (-.008, largo - .025))], [uvr("hueco", .1, .05)] * 4, ARRIBA, (2.2, 2.6, 3.0))


def chica_taller():
    """La herrería: tablilla ennegrecida por el humo, el frente abierto y un alero corto que tapa el yunque."""
    m = Malla(55)
    m.madera = OSCURA
    w, d, zz, pend, cy = .76, .72, .08, .98, .08
    z1 = zz + .62
    zocalo(m, w, d, zz, 0, cy, puertas=[(0, .05, .72)])
    S, E, N, O = lados(w, d, 0, cy)
    planta(m, w, d, zz, z1, TIZA, [("v", .08, .14, .30, .27, {"postigos": False}), ("p", .46, 0, .22, .46, {"arco": False, "umbral": False})],
           [("v", .28, .22, .15, .15)], estilos="lala", cy=cy)
    hastial(m, *S, z1, pend, TIZA, estilo=1)
    hastial(m, *N, z1, pend, TIZA)
    M = m.M
    m.M = Matrix.Translation((0, cy, 0))
    t = techo_duro(m, w, d, z1, pend, sem=5.2, tono=TEJA_AHUMADA)
    m.M = M
    chimenea(m, .14, cy + d / 2 - .22, z1, t.zr + .15, .22, .20)
    alero_del_taller(m, cy - d / 2)
    pie(m, w, d, (("lena", (-.46, .20, 0), 0, .22, 4, .022), ("tocon", (.42, -.36, 0))), 0, cy)
    return cerrar(m, 5.0, .018, inclina=(0, -.01))


@pieza
def alero_del_taller(m, yf):
    """El alero de tablones sobre tres postes, y debajo el banco, el yunque y el martillo."""
    for x in (-.36, .36):
        m.viga((x, yf - .22, 0), (x, yf - .22, .44), .042, .042, arriba=V((1, 0, 0)), tono=mad(m), segs=2, combado=.006)
        m.viga((x, yf - .21, .34), (x, yf - .04, .52), .03, .034, tono=mad(m), caps=False)
    m.viga((-.41, yf - .22, .445), (.41, yf - .22, .445), .042, .042, tono=mad(m), segs=2, combado=.006)
    techo_tablas(m, (-.43, yf - .27, .455), (.43, yf - .27, .455), (-.41, yf, .60), (.41, yf, .60), .085, tono=(1.40, 1.24, 1.04), listones=(), piedras=1)
    m.viga((-.3, yf - .12, .15), (.0, yf - .12, .15), .1, .025, reg="tabla", tono=mad(m, 1.3))
    for x in (-.27, -.03):
        m.viga((x, yf - .12, 0), (x, yf - .12, .14), .025, .08, arriba=V((0, 1, 0)), bisel=0, tono=mad(m))
    m.tubo((.2, yf - .13, 0), (.2, yf - .13, .1), .055, .05, 9, tono=1.1)
    m.bloque((.2, yf - .13, .125), (.12, .045, .04), "hierro", .008)


def chica_puesto():
    """La de la tejedora: vende en la puerta, bajo un toldo del color del reino. Es la que dice de quién es un pueblo chico."""
    m = Malla(81)
    m.madera = PARDA
    w, d, zz, pend, cy = .78, .70, .08, 1.06, .07
    z1 = zz + .62
    zocalo(m, w, d, zz, 0, cy, puertas=[(0, .06, .74)])
    S, E, N, O = lados(w, d, 0, cy)
    planta(m, w, d, zz, z1, CAL, [("p", .07, 0, .23, .45, {"arco": False, "abierta": 1.9}), ("v", .40, .16, .27, .22, {"postigos": False})], [("v", .30, .22, .14, .15)], estilos="lrlr", cy=cy)
    hastial(m, *S, z1, pend, CAL, hueco=(w / 2 - .065, .09, .13, .13), estilo=2)
    M = m.M
    m.M = Matrix.Translation((0, cy, 0))
    t = techo_paja(m, w, d, z1, pend, sem=8.4, tono=DORADA, cola=(0, .8), nuevo=.1)
    m.M = M
    chimenea(m, -.05, cy + d / 2 - .30, z1, t.zr + .19)
    y0, y1 = cy - d / 2 - .03, cy - d / 2 - .33
    toldo(m, (V((-.39, y0, .585)), V((.39, y0, .585))), (V((-.41, y1, .43)), V((.41, y1, .43))), .01, comba=.022)
    for x in (-.40, .40):
        poste(m, V((x, y1 + .01, 0)), V((x, y1 + .01, .44)), .015, tono=mad(m), n=6)
    mostrador(m, .04, .36, cy - d / 2 - .14)
    pie(m, w, d, (("cajon", (-.33, -.52, 0), .10, .08, .3), ("barril", (.47, .30, 0))), 0, cy)
    return cerrar(m, 8.0, .016)


@pieza
def mostrador(m, xa, xb, y):
    """Una tabla sobre caballetes con rollos de tela cruda y uno del color del reino."""
    m.viga((xa, y, .17), (xb, y, .17), .13, .020, reg="tabla", bisel=0, tono=mad(m, 1.3))
    for x in (xa + .03, xb - .03):
        m.viga((x, y, 0), (x, y, .16), .10, .022, arriba=V((1, 0, 0)), bisel=0, tono=mad(m))
    for i, reg in enumerate(("lona", "manto", "lona")):
        x = xa + (xb - xa) * (i + .6) / 3.2
        m.tubo((x, y - .055, .205), (x + .01, y + .055, .205), .024, n=7, reg=reg, tono=1.1)


def chica_piedra():
    """De piedra blanqueada y paja plateada que casi toca el suelo, con lirios en la cumbrera."""
    m = Malla(91)
    m.madera = OSCURA
    w, d, pend = .74, .80, 1.04
    z1 = .54
    muros_de_piedra(m, w, d, z1, (1.75, 1.72, 1.66), [("p", .25, .02, .25, .43, {"arco": False}), ], [("v", .20, .21, .13, .14), ("v", .55, .21, .13, .14, {"abre": "izq"})])
    S, E, N, O = lados(w, d)
    for o, dr, L in (S, E, N, O):
        m.viga(o + ARRIBA * (z1 - .015) - dr * .02, o + dr * (L + .02) + ARRIBA * (z1 - .015), .07, .040, tono=mad(m), segs=2, combado=.004)
    hastial(m, *S, z1, pend, TIZA, hueco=(w / 2 - .055, .08, .11, .12), estilo=0)
    t = techo_paja(m, w, d, z1, pend, alero=.10, sem=9.1, tono=PLATA, hund=.06, cola=(0, .85), lirios=9)
    chimenea(m, .04, d / 2 - .32, z1, t.zr + .19, .21, .19)
    pie(m, w, d, (("saco", (.45, -.30, 0)), ("saco", (.46, -.20, 0), .045), ("gallina", (.24, -.54), 200, False, True)), yuyos=20)
    return cerrar(m, 9.0, .024, inclina=(-.010, 0))


def chica_cobertizo():
    """Tablilla clara, y al este un cobertizo de paja para el heno y la leña."""
    m = Malla(101)
    m.madera = PARDA
    w, d, zz, pend, cx = .66, .84, .08, 1.12, -.09
    z1 = zz + .60
    M = m.M
    m.M = Matrix.Translation((cx, 0, 0))
    zocalo(m, w, d, zz, puertas=[(0, .10, .36)])
    planta(m, w, d, zz, z1, CAL, [("p", .09, 0, .23, .43), ("v", .43, .22, .12, .14, {"postigos": False})], estilos="lrlr")
    S, E, N, O = lados(w, d)
    hastial(m, *S, z1, pend, CAL, estilo=0)
    hastial(m, *N, z1, pend, CAL)
    t = techo_duro(m, w, d, z1, pend, sem=11.3, tono=TEJA_CLARA)
    chimenea(m, -.06, d / 2 - .26, z1, t.zr + .15, tipo="barro")
    cobertizo(m, w / 2 + .01, -.34, .38, .50, .23, .13, "paja", DORADA)
    m.M = M
    heno(m, cx + w / 2 + .12, .20)
    pie(m, w, d, (("lena", (cx + w / 2 + .13, -.20, 0), 0, .24, 3, .024), ("barril", (-.49, .12, 0))), cx)
    return cerrar(m, 11.0, .018)


@pieza
def heno(m, x, y, r=.11, h=.19):
    """Un montón de heno."""
    def f(i, j):
        a, z = 2 * math.pi * i / 9, j / 4
        q = r * max(.06, 1 - z ** 1.6) * (1 + .18 * ruido((math.cos(a if i < 9 else 0), math.sin(a if i < 9 else 0), z * 2), 1.7, 4))
        return V((x + q * math.cos(a), y + q * 1.5 * math.sin(a), h * z)), uvr("paja", a * r, .03 + (1 - z) * .3), DORADA
    m.grilla(f, 9, 4, hacia=lambda p: V((p[0] - x, p[1] - y, .1)))


def chica_tablas():
    """La del leñador: techo de tablones con piedras encima, hastial de tablas y barro blanqueado abajo."""
    m = Malla(121)
    m.madera = GRIS
    w, d, zz, pend = .78, .80, .08, .86
    z1 = zz + .62
    zocalo(m, w, d, zz, puertas=[(0, .42, .70)])
    S, E, N, O = lados(w, d)
    planta(m, w, d, zz, z1, TIZA, [("v", .13, .20, .16, .16, {"abre": "izq"}), ("p", .42, 0, .25, .46, {"arco": False})], [("v", .33, .22, .14, .15, {"abre": "arriba"})], estilos="rala")
    hastial_tablas(m, *S, z1, pend, 1.35, hueco=(w / 2 - .055, .07, .11, .11))
    hastial_tablas(m, *N, z1, pend, 1.35)
    t = techo_tablones(m, w, d, z1, pend)
    chimenea(m, .10, d / 2 - .24, z1, t.zr + .13, .22, .20)
    pie(m, w, d, (("lena", (.51, .16, 0), 0, .34, 4, .026), ("tocon", (.50, -.26, 0))))
    return cerrar(m, 12.0, .016, inclina=(.008, 0))


def chica_colmenas():
    """La del que hace miel: paja color miel, la puerta de atrás al este y las colmenas al sol."""
    m = Malla(131)
    m.madera = ROJIZA
    w, d, zz, pend, cx = .74, .80, .08, 1.14, -.05
    z1 = zz + .58
    M = m.M
    m.M = Matrix.Translation((cx, 0, 0))
    zocalo(m, w, d, zz, puertas=[(0, .10, .36), (1, .47, .73)])
    S, E, N, O = lados(w, d)
    planta(m, w, d, zz, z1, CAL, [("p", .10, 0, .23, .43), ("v", .50, .20, .13, .15, {"abre": "arriba"})], [("p", .49, 0, .22, .43, {"arco": False, "umbral": False}), ("v", .20, .20, .14, .15, {"postigos": False})], estilos="rlla")
    hastial(m, *S, z1, pend, CAL, hueco=(w / 2 - .055, .10, .11, .12), estilo=2)
    t = techo_paja(m, w, d, z1, pend, sem=13.6, tono=MIEL, cola=(0, .8), nuevo=.35, remiendo=[(-1, -.10, .5, .16, .15)])
    chimenea(m, .0, d / 2 - .30, z1, t.zr + .18, tipo="barro")
    m.M = M
    colmenas(m, cx + w / 2 + .12, -.38)
    pie(m, w, d, (("cajon", (-.50, -.20, 0), .11, .08, .2),), cx)
    return cerrar(m, 13.0, .020)


def chica_porche():
    """Con un porche de paja sobre la puerta del este, y un cuero secándose al frente."""
    m = Malla(141)
    m.madera = OSCURA
    w, d, zz, pend, cx = .72, .80, .08, 1.10, -.06
    z1 = zz + .60
    M = m.M
    m.M = Matrix.Translation((cx, 0, 0))
    zocalo(m, w, d, zz, puertas=[(1, .24, .56)])
    S, E, N, O = lados(w, d)
    planta(m, w, d, zz, z1, TIZA, [("v", .14, .20, .14, .16, {"abre": "izq"}), ("v", .46, .20, .14, .16, {"abre": "der"})], [("p", .27, 0, .24, .44, {"arco": False})], estilos="rala")
    hastial(m, *S, z1, pend, TIZA, estilo=1)
    t = techo_paja(m, w, d, z1, pend, sem=14.2, tono=PLATA, cola=(0, .8), nuevo=.3)
    chimenea(m, -.05, d / 2 - .30, z1, t.zr + .19)
    porche(m, w / 2, -.01, .46)
    m.M = M
    cueros(m, (-.30, -.48, 0), (-.06, -.49, 0))
    pie(m, w, d, (("barril", (.45, .33, 0)),), cx)
    return cerrar(m, 14.0, .018, inclina=(0, .008))


@pieza
def porche(m, x, y, z, w=.34, sale=.24, tono=PLATA):
    """Un techito a dos aguas sobre la puerta del este, con dos postes."""
    M = m.M
    m.M = M @ Matrix.Translation((x + sale / 2, y, 0)) @ AL_ESTE
    for sx in (-1, 1):
        m.viga((sx * w / 2, -sale / 2, 0), (sx * w / 2, -sale / 2, z), .038, .038, arriba=V((1, 0, 0)), tono=mad(m), segs=2, combado=.005, caps=False)
        m.viga((sx * w / 2, -sale / 2 - .03, z), (sx * w / 2, sale / 2, z), .036, .036, tono=mad(m))
    m.viga((-w / 2 - .03, -sale / 2, z), (w / 2 + .03, -sale / 2, z), .036, .036, tono=mad(m))
    techo_paja(m, w, sale, z + .01, .95, .045, .045, .010, tono, 3.3, esp=.066, capa=.016)
    m.M = M


# ---------- de dos plantas: NO-2-1 a NO-2-4 ----------
def media_escalera():
    """Cal abajo y arriba, tablilla plateada y una escalera por fuera, al este, que entra por el alto."""
    m = Malla(33)
    m.madera = PARDA
    w, d, zz, pend, cx = .70, .80, .09, 1.06, -.06
    z1 = zz + .48
    v = .024
    w2, d2 = w + 2 * v, d + 2 * v
    za, zb = z1 + .02, z1 + .02 + .38
    M = m.M
    m.M = Matrix.Translation((cx, 0, 0))
    zocalo(m, w, d, zz, puertas=[(0, .1, .36)], piedras=7)
    planta(m, w, d, zz, z1, CAL, [("p", .10, 0, .25, .42), ("v", .48, .19, .13, .14)], estilos="rala")
    voladizo(m, w, d, za, v)
    planta(m, w2, d2, za, zb, CAL, [("v", .13, .12, .14, .15, {"abre": "izq"}), ("v", w2 - .27, .12, .14, .15, {"abre": "der"})], [("p", .50, .0, .19, .31, {"arco": False, "umbral": False}), ("v", .18, .12, .13, .14)], estilos="rlla")
    S, E, N, O = lados(w2, d2)
    hastial_tablas(m, *S, zb, pend, 1.4, hueco=(w2 / 2 - .055, .06, .11, .12))
    hastial_tablas(m, *N, zb, pend, 1.4)
    t = techo_duro(m, w2, d2, zb, pend, sem=3.1, hund=.045, tono=TEJA_PLATA)
    chimenea(m, -.10, d / 2 - .22, zb, t.zr + .15)
    escalera_fuera(m, w / 2 + .11, -d / 2 - .02, .08, za)
    m.M = M
    pie(m, w, d, (("lena", (-.51, .05, 0), 0, .24, 4, .022), ("cajon", (.02, -.50, 0), .10, .08, .3)), cx)
    return cerrar(m, 3.0, .018, inclina=(-.010, 0))


def media_piedra():
    """La planta baja de piedra blanqueada y el alto de madera y barro, bajo un techo grande de paja dorada."""
    m = Malla(44)
    m.madera = ROJIZA
    w, d, pend = .74, .80, 1.04
    zz, v = .50, .028
    za, zb = zz + .02, zz + .02 + .38
    w2, d2 = w + 2 * v, d + 2 * v
    muros_de_piedra(m, w, d, zz, (1.70, 1.64, 1.52), [("p", .13, .02, .26, .42), ("v", .52, .20, .11, .13, {"postigos": False})], [("v", .17, .20, .11, .13, {"postigos": False}), ("v", .52, .20, .11, .13, {"postigos": False})])
    voladizo(m, w, d, za, v)
    planta(m, w2, d2, za, zb, CREMA, [("v", .13, .11, .15, .16, {"abre": "arriba"}), ("v", w2 - .28, .11, .15, .16, {"abre": "arriba"})], [("v", .14, .11, .14, .15), ("v", .56, .11, .14, .15)], estilos="rrlr")
    S, E, N, O = lados(w2, d2)
    hastial(m, *S, zb, pend, CREMA, estilo=1)
    t = techo_paja(m, w2, d2, zb, pend, sem=4.4, tono=DORADA, hund=.05, cola=(0, .8), nuevo=.1, remiendo=[(1, .3, .5, .16, .15)])
    chimenea(m, .05, d / 2 - .30, zb, t.zr + .20, .21, .19)
    pie(m, w, d, (("barril", (.47, -.24, 0)), ("barril", (.48, -.09, 0), .048, .11), ("gallina", (.36, -.54), 200, False, True)))
    return cerrar(m, 4.0, .02, inclina=(.01, .006))


def media_galeria():
    """Con un balcón de tablas al frente y un paño del color del reino colgado de la baranda."""
    m = Malla(151)
    m.madera = OSCURA
    w, d, zz, pend, cy = .78, .74, .09, 1.10, .06
    z1 = zz + .50
    za, zb = z1 + .01, z1 + .01 + .38
    M = m.M
    m.M = Matrix.Translation((0, cy, 0))
    zocalo(m, w, d, zz, puertas=[(0, .26, .54)])
    S, E, N, O = lados(w, d)
    planta(m, w, d, zz, z1, CAL, [("p", .26, 0, .26, .42, {"arco": False})], [("v", .17, .19, .13, .14), ("v", .50, .19, .13, .14)], estilos="rala")
    planta(m, w, d, za, zb, CAL, [("p", .28, .0, .21, .30, {"arco": False, "umbral": False, "abierta": 2.75}), ("v", .59, .13, .11, .14, {"postigos": False})],
           [("v", .32, .12, .15, .15)], estilos="lrlr")
    hastial(m, *S, zb, pend, CAL, estilo=0)
    t = techo_paja(m, w, d, zb, pend, sem=15.7, tono=CLARA, cola=(0, .8), nuevo=.12)
    chimenea(m, -.06, d / 2 - .30, zb, t.zr + .19)
    galeria(m, S[0], S[1], .0, w, za, .19, .17)
    estandarte(m, V((.19, -d / 2 - .200, za + .188)), V((1, 0, 0)), .21, .40, vara=False)
    estandarte(m, V((w / 2 + .042, -d / 2 + .63, za + .25)), V((0, 1, 0)), .15, .42)           # al este: es lo que se ve cuando la casa está de costado
    m.M = M
    pie(m, w, d, (("barril", (.32, -.44, 0)), ("saco", (-.34, -.43, 0))), 0, cy)
    return cerrar(m, 15.0, .016)


def media_buhardilla():
    """Paja color miel con una ventana que sale del techo, al este."""
    m = Malla(161)
    m.madera = PARDA
    w, d, zz, pend, v = .74, .80, .09, 1.16, .026
    z1 = zz + .48
    za, zb = z1 + .02, z1 + .02 + .34
    w2, d2 = w + 2 * v, d + 2 * v
    zocalo(m, w, d, zz, puertas=[(0, .38, .66)])
    planta(m, w, d, zz, z1, TIZA, [("p", .38, 0, .25, .42), ("v", .13, .19, .13, .14, {"abre": "izq"})], [("v", .15, .19, .13, .14), ("v", .52, .19, .13, .14)], estilos="aral")
    voladizo(m, w, d, za, v)
    planta(m, w2, d2, za, zb, TIZA, [("v", .14, .10, .14, .15, {"abre": "izq"}), ("v", w2 - .28, .10, .14, .15, {"abre": "der"})], [("v", .08, .10, .13, .14, {"postigos": False}), ("v", .62, .10, .13, .14, {"postigos": False})], estilos="rrlr")
    S, E, N, O = lados(w2, d2)
    hastial(m, *S, zb, pend, TIZA, hueco=(w2 / 2 - .06, .09, .12, .13), estilo=2)
    t = techo_paja(m, w2, d2, zb, pend, sem=16.9, tono=MIEL, cola=(0, .8), nuevo=.3)
    buhardilla(m, w2 / 2 - .02, .02, zb - .02, .28, .17, 1.0, .40, tono=MIEL, cal=TIZA)
    chimenea(m, -.04, d / 2 - .30, zb, t.zr + .19)
    pie(m, w, d, (("saco", (.45, -.30, 0)), ("cajon", (-.46, -.30, 0), .11, .09, .2)))
    return cerrar(m, 16.0, .020, inclina=(.008, 0))


def media_granero():
    """Dos plantas y un altillo para el grano, con su puerta, su viga de izar y un saco a medio subir."""
    m = Malla(66)
    m.madera = GRIS
    w, d, zz, pend, v = .74, .78, .10, 1.30, .026
    z1 = zz + .46
    za, zb = z1 + .02, z1 + .02 + .34
    w2, d2 = w + 2 * v, d + 2 * v
    zocalo(m, w, d, zz, puertas=[(0, .24, .5)], piedras=7)
    planta(m, w, d, zz, z1, CREMA, [("p", .24, 0, .25, .40), ("v", .60, .18, .09, .12, {"postigos": False})], [("v", .16, .18, .13, .13), ("v", .49, .18, .13, .13)], estilos="rrlr")
    voladizo(m, w, d, za, v)
    planta(m, w2, d2, za, zb, CREMA, [("v", .10, .09, .13, .14, {"postigos": False}), ("v", w2 - .23, .09, .13, .14, {"postigos": False})], [("v", .34, .10, .14, .14)], estilos="aala")
    S, E, N, O = lados(w2, d2)
    hastial(m, *S, zb, pend, CREMA, hueco=(w2 / 2 - .08, .03, .16, .20), estilo=2)
    t = techo_duro(m, w2, d2, zb, pend, sem=6.1, hund=.04, hastial=.10, tono=TEJA_CLARA)
    chimenea(m, .06, d2 / 2 - .24, zb + .2, t.zr + .15)
    viga_de_izar(m, -d2 / 2, zb + .33, z1 + .10)
    pie(m, w, d, (("saco", (.30, -.52, 0)), ("saco", (.38, -.46, 0), .045), ("cajon", (.47, .20, 0), .11, .09, .2)))
    return cerrar(m, 6.0, .020, inclina=(.010, .0))


@pieza
def viga_de_izar(m, y, z, zs):
    """La viga que asoma del altillo, con su soga y un saco."""
    m.viga((0, y + .1, z), (0, y - .155, z + .01), .036, .042, tono=mad(m), bisel=.15)
    m.tubo((0, y - .135, z - .01), (0, y - .135, zs + .11), .0062, n=4, reg="cuerda", tono=1.2, caps=(False, False))
    m.torno((0, y - .135, zs - .01), [(.030, 0), (.042, .03), (.036, .08), (.012, .115), (.020, .13)], 8, "lienzo", (1.15, 1.0, .76))


# ---------- de tres: NO-3-1 a NO-3-4 ----------
def alta_tres():
    """La alta del dibujo: tres pisos de cal y madera, cada uno sale un poco sobre el de abajo, con tres filas de ventanas."""
    m = Malla(171)
    m.madera = PARDA
    w, d, zz, pend, v = .72, .76, .10, 1.12, .026
    zocalo(m, w, d, zz, puertas=[(0, .10, .38)], piedras=7)
    z = zz
    for k, (h, sur, este, e) in enumerate((
            (.46, [("p", .11, 0, .25, .40), ("v", .48, .18, .13, .14)], [("v", .16, .18, .13, .14), ("v", .50, .18, .13, .14)], "rrlr"),
            (.40, [("v", .11, .13, .14, .15, {"abre": "izq"}), ("v", .52, .13, .14, .15, {"abre": "der"})], [("v", .16, .13, .13, .14), ("v", .56, .13, .13, .14)], "rala"),
            (.37, [("v", .13, .11, .14, .15, {"abre": "izq"}), ("v", .55, .11, .14, .15, {"abre": "der"})], [("v", .17, .11, .13, .14, {"abre": "arriba"}), ("v", .60, .11, .13, .14, {"abre": "arriba"})], "rrlr"))):
        if k:
            voladizo(m, w, d, z + .02, v)
            w, d, z = w + 2 * v, d + 2 * v, z + .02
        planta(m, w, d, z, z + h, CAL, sur, este, estilos=e)
        z += h
    S, E, N, O = lados(w, d)
    hastial(m, *S, z, pend, CAL, hueco=(w / 2 - .06, .09, .12, .13), estilo=2)
    t = techo_paja(m, w, d, z, pend, sem=17.3, tono=CLARA, cola=(0, .8), nuevo=.12)
    chimenea(m, .05, d / 2 - .30, z, t.zr + .20)
    pie(m, .72, .76, (("barril", (.44, -.26, 0)), ("lena", (.45, .12, 0), 0, .24, 3, .024)))
    return cerrar(m, 17.0, .018, inclina=(.006, 0))


def alta_salon():
    """La casa grande: planta baja de piedra, dos pisos de madera y un techo enorme de paja nueva. Toldo a franjas, dos paños y el escudo del reino."""
    m = Malla(77)
    m.madera = PARDA
    w, d, zz, pend = .80, .86, .52, 1.06
    S, E, N, O = lados(w, d)
    hue = {0: [(.25, .02, .30, .46)], 1: [(.16, .24, .1, .16), (.58, .24, .1, .16)]}
    base_de_sillares(m, w, d, zz, hue)
    puerta(m, S[0], S[1], .25, .02, .30, .46, arco=True)
    v, z = .04, zz + .03
    w2, d2 = w + 2 * v, d + 2 * v
    voladizo(m, w, d, z, v, 7)
    planta(m, w2, d2, z, z + .36, CAL, [("v", .10, .11, .13, .15, {"postigos": False}), ("v", w2 - .23, .11, .13, .15, {"postigos": False})],
           [("v", .13, .11, .14, .15), ("v", .66, .11, .14, .15)], estilos="rrlr")
    zs = z + .36
    z = zs + .02
    w3, d3 = w2 + .04, d2 + .04
    voladizo(m, w2, d2, z, .02, 7)
    planta(m, w3, d3, z, z + .31, CAL, [("v", .14, .09, .13, .14, {"abre": "izq"}), ("v", w3 - .27, .09, .13, .14, {"abre": "der"})], [("v", .14, .09, .13, .14), ("v", .42, .09, .13, .14), ("v", .70, .09, .13, .14)], estilos="aala")
    zb = z + .31
    S, E, N, O = lados(w3, d3)
    hastial(m, *S, zb, pend, CAL, hueco=(w3 / 2 - .07, .09, .14, .15), estilo=2)
    t = techo_paja(m, w3, d3, zb, pend, alero=.10, hastial=.12, sem=7.7, tono=DORADA, hund=.06, cola=(0, .8), nuevo=.12, remiendo=[(1, .55, .20, .20, .16)])
    chimenea(m, .05, d3 / 2 - .34, zb, t.zr + .21, .23, .20)
    tablas_cruzadas(m, w3, -d3 / 2 - .14, zb, t.zr, pend)
    # el color del reino: el escudo largo, a la vista entre las ventanas, dos paños a los lados de la puerta y el toldo de la entrada
    escudo_cometa(m, V((0, -d3 / 2 - .050, zs + .02)), V((0, -1, .20)), .42, "cometa2", ancho=.50)
    for x in (-.32, .32):
        estandarte(m, V((x, -d2 / 2 - .042, zz + .06)), V((1, 0, 0)), .15, .40)
    estandarte(m, V((w2 / 2 + .045, .0, zs - .04)), V((0, 1, 0)), .17, .46)                     # y uno al este, para cuando está de costado
    y0, y1 = -d / 2 - .01, -d / 2 - .29
    toldo(m, (V((-.21, y0, zz + .00)), V((.21, y0, zz + .00))), (V((-.23, y1, zz - .13)), V((.23, y1, zz - .13))), .01, comba=.022)
    for x in (-.22, .22):
        poste(m, V((x, y1 + .01, 0)), V((x, y1 + .01, zz - .11)), .015, tono=mad(m), n=6)
    pie(m, w, d, (("lena", (-.53, .20, 0), 0, .26, 5, .024), ("barril", (.51, -.34, 0)), ("gallina", (.38, -.70), 150)))
    return cerrar(m, 7.0, .018)


@pieza
def base_de_sillares(m, w, d, zz, hue):
    """Planta baja de piedra tallada, con esquineros y las ventanas en arco."""
    for k, (o, dr, L) in enumerate(lados(w, d)):
        hs = hue.get(k, [])
        m.muro(o, dr, L, zz, "sillar", hs, fondo=.08, v0=1 - zz, tono=(1.12, 1.10, 1.06))
        n = dr.cross(ARRIBA)
        for i in range(6 if k < 2 else 0):      # esquineros
            for x, l in ((0, .13 if i % 2 else .08), (L, .08 if i % 2 else .13)):
                m.bloque(o + dr * (x + (l / 2 - .012 if x == 0 else -l / 2 + .012)) + ARRIBA * (.04 + i * .084), (l, .05, .076), "sillar", .012, math.atan2(dr.y, dr.x), tono=m.r.uniform(1.0, 1.25), jit=.004, sin=("y+",))
        for a, b, c, e in hs if k else ():   # marco de piedra con arco de medio punto
            arco(m, o, dr, a + c / 2, b + e - .035, c, 5, .045, grueso=.045)
            m.bloque(o + dr * (a + c / 2) + ARRIBA * (b - .012) + n * .008, (c + .06, .05, .028), "sillar", .008, math.atan2(dr.y, dr.x), sin=("y+",))


@pieza
def tablas_cruzadas(m, L, y, zb, zr, pend):
    """Las tablas del hastial, cruzadas en la punta y talladas en cabeza de dragón: herencia vikinga."""
    pe, co = pend / math.hypot(1, pend), 1 / math.hypot(1, pend)
    for sg in (-1, 1):
        dr = V((sg * co, 0, pe))         # sigue la pendiente y se pasa del cruce
        a, b = V((-sg * (L / 2 + .11), y, zb - .11 * pend + .090)), V((0, y, zr + .090)) + dr * .15
        m.viga(a, b, .028, .062, arriba=V((-sg * pe, 0, co)), tono=mad(m, 1.2), bisel=.18)
        c = b + dr * .055 + ARRIBA * .012
        m.viga(b - dr * .01, c, .026, .058, arriba=V((-sg * pe, 0, 1)), tono=mad(m, 1.2), afinar=.75)
        m.viga(c - dr * .005, c + V((sg * .060, 0, -.018)), .022, .036, tono=mad(m, 1.2), afinar=.45, bisel=.1)
        m.viga(c, c + V((-sg * .022, 0, .045)), .014, .018, tono=mad(m, 1.2), afinar=.3, bisel=0)


def alta_torre():
    """Angosta como una torre: dos pisos de piedra blanqueada, uno de madera que sale por los cuatro lados y tablilla muy empinada."""
    m = Malla(181)
    m.madera = OSCURA
    w, d, zz, pend, v, cx = .62, .66, .86, 1.36, .050, -.07
    M = m.M
    m.M = Matrix.Translation((cx, 0, 0))
    muros_de_piedra(m, w, d, zz, (1.70, 1.66, 1.58), [("p", .18, .02, .24, .42, {"arco": False}), ("v", .24, .58, .13, .15, {"postigos": False})],
                    [("v", .26, .58, .13, .15, {"postigos": False})], sueltas=12)
    za, zb = zz + .03, zz + .03 + .40
    w2, d2 = w + 2 * v, d + 2 * v
    voladizo(m, w, d, za, v)
    planta(m, w2, d2, za, zb, TIZA, [("v", .11, .12, .14, .16, {"abre": "izq"}), ("v", w2 - .25, .12, .14, .16, {"abre": "der"})], [("v", .12, .12, .14, .16), ("v", d2 - .26, .12, .14, .16)], estilos="rrlr")
    S, E, N, O = lados(w2, d2)
    hastial(m, *S, zb, pend, TIZA, hueco=(w2 / 2 - .055, .10, .11, .13), estilo=2)
    hastial(m, *N, zb, pend, TIZA)
    t = techo_duro(m, w2, d2, zb, pend, sem=18.4, hund=.03, tono=TEJA_PLATA)
    chimenea(m, .05, d2 / 2 - .22, zb, t.zr + .14)
    cobertizo(m, w / 2 + .01, -.26, .30, .50, .22, .14, "paja", CLARA)
    m.M = M
    pie(m, w, d, (("lena", (cx + w / 2 + .12, .10, 0), 0, .26, 3, .026), ("barril", (cx + w / 2 + .12, -.17, 0))), cx)
    return cerrar(m, 18.0, .016, inclina=(.006, 0))


def alta_balcon():
    """Tres pisos con un balcón de tablas al este y paja dorada."""
    m = Malla(191)
    m.madera = PARDA
    w, d, zz, pend, cx = .70, .80, .09, 1.14, -.07
    M = m.M
    m.M = Matrix.Translation((cx, 0, 0))
    zocalo(m, w, d, zz, puertas=[(0, .38, .64)], piedras=7)
    S, E, N, O = lados(w, d)
    z = zz
    for k, (h, sur, este, e) in enumerate((
            (.46, [("p", .37, 0, .24, .40), ("v", .12, .18, .13, .14, {"abre": "izq"})], [("p", .32, 0, .23, .39, {"arco": False})], "llla"),
            (.41, [("v", .11, .13, .14, .15, {"abre": "izq"}), ("v", .45, .13, .14, .15, {"abre": "der"})], [("p", .12, .02, .19, .32, {"arco": False, "umbral": False}), ("v", .56, .13, .14, .15, {"postigos": False})], "rlla"),
            (.39, [("v", .11, .12, .14, .15, {"postigos": False}), ("v", .45, .12, .14, .15, {"postigos": False})], [("v", .16, .12, .14, .15, {"abre": "izq"}), ("v", .55, .12, .14, .15, {"abre": "der"})], "lrra"))):
        planta(m, w, d, z, z + h, CREMA, sur, este, estilos=e)
        z += h
        if k == 0:
            galeria(m, E[0], E[1], .04, d - .04, z + .01, .17, .16)
    hastial(m, *S, z, pend, CREMA, estilo=1)
    t = techo_paja(m, w, d, z, pend, sem=19.8, tono=DORADA, cola=(0, .8), nuevo=.1, remiendo=[(-1, .1, .5, .17, .15)])
    chimenea(m, -.05, d / 2 - .30, z, t.zr + .19, tipo="barro")
    m.M = M
    pie(m, w, d, (("saco", (.46, -.36, 0)), ("cajon", (.44, .30, 0), .11, .09, .2)), cx)
    return cerrar(m, 19.0, .018, inclina=(-.004, 0))


def arco(m, o, d, x, z, w, n=7, prof=.05, grueso=.05, tono=1.05):
    """Arco de medio punto de dovelas sueltas; centro del arranque en (x, z)."""
    nn = d.cross(ARRIBA)
    for j in range(n):
        an = math.pi * (j + .5) / n
        r = w / 2 + grueso / 2
        c = o + d * (x - math.cos(an) * r) + ARRIBA * (z + math.sin(an) * r) + nn * .006
        B = Matrix((d * math.sin(an) + ARRIBA * math.cos(an), -nn, ARRIBA * math.sin(an) - d * math.cos(an))).transposed().to_4x4()
        m.bloque(c, (math.pi * r / n * .98, prof, grueso), "sillar", min(.008, grueso * .13), base=B, tono=m.r.uniform(.9, 1.08) * tono, jit=.002, sin=("y+", "z-"))


CHICAS = (chica_arco, chica_puesto, chica_taller, chica_larga, chica_piedra, chica_cobertizo, chica_colmenas, chica_tablas, chica_porche)
MEDIANAS = (media_escalera, media_piedra, media_galeria, media_buhardilla, media_granero)
ALTAS = (alta_tres, alta_salon, alta_torre, alta_balcon)
CASAS = {f.__name__: f for f in CHICAS + MEDIANAS + ALTAS}
