"""Las piezas con que se arma todo lo egipcio: paredes de adobe encalado que se angostan hacia arriba, zócalo de almagre, cornisa de gola pintada, azotea
que se usa, ventanas altas con barrotes blancos, tomavientos, graneros, toldos de estera, columnas de papiro, palmeras. Cada parte es una función, con la
malla primero.

De dónde sale. Del juego (EG-1-1 a EG-3-4 y la sede): la pared crema, el techo plano y más oscuro adentro de su borde claro, el zócalo rojo, la mancha ocre
debajo del techo y la ventana ancha con barrotes blancos; de la sede, la banda del color del reino debajo de la cornisa y los palos blancos. De la historia:
el adobe encalado, el toro y la gola, los barrotes de piedra, el tomavientos de las casas pintadas en las tumbas de Tebas, los graneros redondos de Amarna,
la escalera a la azotea de las maquetas de barro. Se importa después de etnia.abrir(). GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import casas as C
import malla
import objetos as ob
import obra as O
from atlas import PX
from datos import FILETE, HOJAS, TORO
from malla import ARRIBA, V, alto_reg, ancho_reg, pieza, por, ruido, terna, uvr

CAL, CREMA, BARRO = (1.17, 1.08, .92), (1.12, .99, .79), (1.16, 1.04, .88)      # paredes; BARRO va con "adobe"
PISO, PISO_VIEJO, ALMAGRE = (.68, .62, .52), (.60, .54, .44), (.80, .70, .64)                                                      # azoteas
BLANCO = (1.30, 1.23, 1.08)                                                                             # barrotes, filetes, palos: con "yeso" o "piedra"
TERRACOTA = (1.02, .62, .42)                                                                           # vasijas de barro común, con "yeso"
MADERA, PUERTA, PALO = (1.05, .82, .60), (1.12, .62, .42), (1.42, 1.30, 1.10)
TALUD = .030                    # cuánto se mete cada pared, por piso


def _en(o, d, n, a, b, c=0.0):
    return o + d * a + ARRIBA * b + n * c


# ---------- paredes ----------
def cuerpo(m, w, d, z0, z1, tono=CAL, sur=(), este=(), norte=(), oeste=(), cx=0.0, cy=0.0, zocalo=.15, banda="ocre", reg="yeso", talud=TALUD, lados="seno", corona="gola", piso=PISO):
    """Un piso entero: cuatro paredes con talud, su zócalo, la banda de arriba y la corona con la azotea adentro.
    huecos = [("p" puerta | "r" reja | "v" ventanita | "h" hueco pelado, x, z desde z0, ancho, alto, {opciones})].
    banda = "ocre" (la mancha de los dibujos), "friso" (la de lotos), "manto" (el color del reino, como en las torres de la sede) o None. corona = "gola", "barro" (pretil redondeado, con las puntas de los
    troncos) o None. lados = cuáles paredes se hacen. Devuelve (ancho, fondo) de arriba."""
    desde, manchas = len(m.P), len(m.manchas)
    for k, ((o, dr, L), hs) in enumerate(zip(C.lados(w, d, cx, cy), (sur, este, norte, oeste))):
        if "seno"[k] not in lados:
            continue
        o, n = o + ARRIBA * z0, dr.cross(ARRIBA)
        m.muro(o, dr, L, z1 - z0, reg, [h[1:5] for h in hs], paso=.20, tono=terna(tono), fondo=.06)
        for h in hs:
            if h[0] != "h":
                {"p": puerta, "r": reja, "v": ventanita}[h[0]](m, o, dr, *h[1:5], **(h[5] if len(h) > 5 else {}))
        if zocalo:                                          # se corta en las puertas
            x = -.008
            for a, b in [*sorted((h[1] - .030, h[1] + h[3] + .030) for h in hs if h[2] < zocalo and h[0] in "ph"), (L + .008, 0)]:
                if a - x > .02:
                    m.muro(o + dr * x + n * .008, dr, a - x, zocalo, "almagre", paso=.20, v0=.004, tono=ALMAGRE)
                x = b
        if banda:
            alto, franja, tt = {"friso": (alto_reg("friso"), "friso", 1.0), "ocre": (.080, "yeso", (1.02, .72, .40)), "manto": (.085, "manto", 1.02)}[banda]
            m.muro(o + dr * -.008 + n * .008 + ARRIBA * (z1 - z0 - alto - .004), dr, L + .016, alto, franja, paso=.20, v0=0 if banda == "friso" else None, tono=terna(tt))
        if corona == "gola":                                # el agua de la azotea sale por un caño y chorrea
            m.mancha(_en(o, dr, n, L * m.r.uniform(.2, .8), z1 - z0 - .10, .01), "chorro", .05, .26, .6)
    t = talud * (z1 - z0) / .5

    def corre(p):
        k = max(0.0, (p.z - z0) / (z1 - z0)) * t
        return V((cx + (p.x - cx) * (1 - 2 * k / w), cy + (p.y - cy) * (1 - 2 * k / d), p.z))
    m.P[desde:] = [corre(p) for p in m.P[desde:]]
    m.manchas[manchas:] = [(corre(p), *q) for p, *q in m.manchas[manchas:]]
    a, b = w - 2 * t, d - 2 * t
    if corona:
        if corona == "barro":
            troncos(m, a, b, z1 - .055, cx, cy)
        (gola if corona == "gola" else pretil)(m, a, b, z1, cx, cy, tono, piso=piso)
    return a, b


def _vuelta(m, w, d, z, cx, cy, perfil, reg, tono, hacia, u=None, paso=.12):
    """Una moldura que da la vuelta con las esquinas a inglete. perfil = [(afuera, alto, v en casilleros)] de la franja reg."""
    u = m.r.uniform(0, 4) if u is None else u
    nor = [V((0, -1, 0)), V((1, 0, 0)), V((0, 1, 0)), V((-1, 0, 0))]
    esq = [V((cx + x * w / 2, cy + y * d / 2, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    t = terna(tono)
    for i in range(4):
        n = nor[i]
        a, b, da, db = esq[i], esq[(i + 1) % 4], n + nor[i - 1], n + nor[(i + 1) % 4]
        L = (b - a).length
        nu = max(1, round(L / (.45 if malla.BAJO else paso)))

        def f(k, j):
            e, h, v = perfil[j]
            s = k / nu
            p = (a + da * e).lerp(b + db * e, s) + ARRIBA * h
            if 0 < k < nu and not malla.BAJO:
                p = p + (ARRIBA + n) * (.008 * ruido(p, 5.0, 3.0)) - ARRIBA * (.010 * max(0.0, ruido(p, 9.0, 8.0) - .25))
            return p, uvr(reg, u + (p - a).dot((b - a) / L), v), t
        m.grilla(f, nu, len(perfil) - 1, hacia=n * hacia[0] + ARRIBA * hacia[1])
        u += L


@pieza
def piso_de(m, w, d, z, cx, cy, tono=PISO):
    """El piso de la azotea, un poco hundido al medio. La franja mide 0,64: pasando eso, vuelve en espejo."""
    al, u = alto_reg("azotea") - .02, m.r.uniform(0, 4)
    nu, nv = (1, max(1, math.ceil(d / al))) if malla.BAJO else (max(2, round(w / .2)), 2 * max(1, math.ceil(d / al)))
    veces = max(1, math.ceil(d / al))

    def f(i, j):
        x, q = i / nu, j / nv
        y = d * q
        g = (q * veces) % 2
        p = V((cx + w * (x - .5), cy + d / 2 - y, z - (0 if malla.BAJO else .010 * math.sin(math.pi * x) * math.sin(math.pi * q))))
        return p, uvr("azotea", u + w * x, .01 + d / veces * min(1, (g if g <= 1 else 2 - g))), por(tono, 1 + .10 * ruido(p, 4.0, 2.0))
    m.grilla(f, nu, nv, hacia=ARRIBA)


@pieza
def gola(m, w, d, z, cx=0.0, cy=0.0, tono=CAL, piso=PISO):
    """La cornisa: toro abajo, las hojas pintadas que se abren hacia arriba, el filete y el borde claro; y adentro, más abajo, la azotea.
    Las hojas van casi derechas: a la cámara de juego, si se abren más no se ven."""
    v = lambda q: q / PX
    toro = [(.0, -.004, v(TORO - .5)), (.018, .010, v((HOJAS + TORO) / 2)), (.004, .026, v(HOJAS))] if malla.BAJO else [(.0, -.006, v(TORO - .5)), (.013, .001, v(TORO - 3)), (.018, .010, v(TORO - 6)), (.013, .021, v(HOJAS + 3)), (.004, .026, v(HOJAS))]
    _vuelta(m, w, d, z, cx, cy, toro, "gola", 1.08, (1, .2), u=0)
    hojas = [(.004, .026, v(HOJAS)), (.024, .112, v(FILETE))] if malla.BAJO else [(.004, .026, v(HOJAS)), (.005, .060, v(HOJAS - 15)), (.011, .090, v(FILETE + 10)), (.026, .112, v(FILETE))]
    _vuelta(m, w, d, z, cx, cy, hojas, "gola", 1.12, (1, .2), u=0)
    _vuelta(m, w, d, z, cx, cy, [(.030, .112, v(FILETE - 1)), (.030, .140, v(1))], "gola", 1.22, (1, 0), u=0)
    _vuelta(m, w, d, z, cx, cy, [(.030, .140, .20), (-.032, .140, .262)], "yeso", BLANCO, (0, 1))
    _vuelta(m, w, d, z, cx, cy, [(-.032, .140, .30), (-.034, .035, .40)], "yeso", por(tono, .94), (-1, .1))
    piso_de(m, w - .064, d - .064, z + .038, cx, cy, piso)


@pieza
def pretil(m, w, d, z, cx=0.0, cy=0.0, tono=CAL, piso=PISO):
    """El borde de las casas humildes, de barro redondeado a mano y sin cornisa."""
    p = [(.0, .0, .30), (.002, .060, .24), (-.006, .092, .20), (-.030, .102, .175), (-.052, .090, .15), (-.058, .030, .09)]
    if malla.BAJO:
        p = [p[0], (.0, .085, .20), (-.026, .104, .175), (-.056, .085, .15), p[-1]]
    _vuelta(m, w, d, z, cx, cy, p[:3 if not malla.BAJO else 2], "yeso", tono, (1, .2))
    _vuelta(m, w, d, z, cx, cy, p[2 if not malla.BAJO else 1:-1], "yeso", por(tono, 1.14), (0, 1))
    _vuelta(m, w, d, z, cx, cy, p[-2:], "yeso", por(tono, .92), (-1, .1))
    piso_de(m, w - .11, d - .11, z + .034, cx, cy, piso)


@pieza
def troncos(m, w, d, z, cx=0.0, cy=0.0):
    """Las puntas de los troncos de palmera que sostienen el techo, al frente y atrás."""
    n = max(3, round(w / .17))
    for k in range(n):
        x, r, q = cx - w / 2 + w * (k + .5) / n, m.r.uniform(.019, .024), m.r.uniform(.85, 1.15)
        m.tubo((x, cy - d / 2 - .055 - .015 * m.r.random(), z), (x, cy - d / 2 + .02, z), r, r, 8, tono=por(MADERA, q), caps=(True, False))


@pieza
def puerta(m, o, d, x, z, w, h, tono=PUERTA, umbral=True, abierta=0.0, marco=(1.10, .56, .40)):
    """Una hoja de tablas teñida de rojo, entre jambas pintadas, con el dintel ancho y claro de piedra."""
    n = d.cross(ARRIBA)
    p = lambda a, b, c=0.0: _en(o, d, n, a, b, c)
    giro, v = math.atan2(d.y, d.x), .034
    for q in (x - v / 2 + .004, x + w + v / 2 - .004):
        m.bloque(p(q, z + h / 2, .006), (v, .040, h), "piedra", .006, giro, tono=por(marco, m.r.uniform(.95, 1.05)), sin=("z-", "z+", "y+"))
    m.bloque(p(x + w / 2, z + h + .026, .012), (w + v * 2 + .04, .056, .052), "piedra", .008, giro, tono=BLANCO, sin=("y+",))
    a = p(x, z, -.032)
    dd = d * math.cos(abierta) - n * math.sin(abierta)
    nn = dd.cross(ARRIBA)
    tablas = 1 if malla.BAJO else 4
    for k in range(tablas):
        b = a + dd * (w * (k + .5) / tablas)
        m.viga(b, b + ARRIBA * h, w / tablas - .002, .018, arriba=nn, bisel=.1, reg="tabla", tono=por(tono, m.r.uniform(.88, 1.12)), caps=False)
    if not malla.BAJO:
        for zz in (.14, .50, .86):
            m.viga(a + dd * .006 + nn * .012 + ARRIBA * h * zz, a + dd * (w - .006) + nn * .012 + ARRIBA * h * zz, .008, .022, bisel=0, reg="tabla", tono=por(tono, .78), caps=False)
    if umbral:
        m.bloque(p(x + w / 2, .014, .055), (w + .10, .11, .034), "yeso", .009, giro + m.r.uniform(-.04, .04), tono=por(BLANCO, .86), jit=.005, sin=("z-",))
    m.mancha(p(x + w / 2, z, .03), "barro", .18, 0, .5)


@pieza
def reja(m, o, d, x, z, w, h, n=0):
    """La ventana de los dibujos: ancha, oscura y con barrotes blancos de piedra. n = cuántos; 0, según el ancho."""
    nn = d.cross(ARRIBA)
    p = lambda a, b, c=0.0: _en(o, d, nn, a, b, c)
    giro, n = math.atan2(d.y, d.x), n or max(3, round(w / .082) - 1)
    for k in range(n):
        q = x + w * (k + 1) / (n + 1)
        m.viga(p(q, z, -.010), p(q, z + h, -.010), .031, .026, arriba=nn, bisel=.15, reg="yeso", tono=por(BLANCO, m.r.uniform(1.12, 1.22)), caps=False, oculta=-nn)
    for zz, sale, alto in ((z - .016, .020, .034), (z + h + .018, .014, .038)):
        m.bloque(p(x + w / 2, zz, sale / 2 - .004), (w + .07, sale + .02, alto), "piedra", .006, giro, tono=BLANCO, sin=("y+",))
    m.mancha(p(x + w / 2, z - .035, .01), "chorro", w * .5, .16, .5)


@pieza
def ventanita(m, o, d, x, z, w, h, rollo=True):
    """Chica y alta, para que entre aire y no sol, con marco rojo y la estera arrollada arriba."""
    n = d.cross(ARRIBA)
    p = lambda a, b, c=0.0: _en(o, d, n, a, b, c)
    giro, t = math.atan2(d.y, d.x), (1.10, .56, .40)
    m.bloque(p(x + w / 2, z - .011, .004), (w + .05, .032, .022), "piedra", .005, giro, tono=t, sin=("y+",))
    m.bloque(p(x + w / 2, z + h + .011, .004), (w + .05, .032, .022), "piedra", .005, giro, tono=t, sin=("y+",))
    if malla.BAJO:
        return
    for q in (x - .010, x + w + .010):
        m.bloque(p(q, z + h / 2, .002), (.020, .028, h), "piedra", .005, giro, tono=t, sin=("y+", "z-", "z+"))
    if rollo:
        m.tubo(p(x - .012, z + h - .014, .020), p(x + w + .012, z + h - .014, .020), .017, n=7, reg="estera", tono=(1.1, 1.05, .95))


# ---------- lo que va en la azotea ----------
@pieza
def tomavientos(m, x, y, z, w=.24, l=.30, h=.24, tono=CAL):
    """El malqaf: una cuña que mira al norte, de donde viene el aire fresco, y lo baja a la casa. x, y = el medio; la parte alta, al norte."""
    x0, x1, y0, y1, b = x - w / 2, x + w / 2, y - l / 2, y + l / 2, .035
    q = lambda a, c, e: V((a, c, z + e))
    uv = lambda u, v: uvr("yeso", .3 + u, .02 + v)
    t = por(tono, 1.12)
    nu = 1 if malla.BAJO else 3
    m.grilla(lambda i, j: (q(x0 - .012 + (w + .024) * i / nu, y0 - .012 + (l + .024) * j / nu, b + (h - b) * j / nu + .012), uv(w * i / nu, .38 - .38 * j / nu), t), nu, nu, hacia=(0, -1, 1))
    for a, s in ((x0, -1), (x1, 1)):
        m.cara([q(a, y0, 0), q(a, y1, 0), q(a, y1, h), q(a, y0, b)], [uv(0, .4), uv(l, .4), uv(l, .4 - h), uv(0, .4 - b)], (s, 0, 0), tono)
        e = a + s * .012
        m.viga(q(a + s * .004, y0 - .012, b + .018), q(a + s * .004, y1 + .012, h + .018), .026, .022, bisel=.1, reg="yeso", tono=(1.02, .56, .40), caps=not malla.BAJO)
        m.cara([q(e, y0 - .012, b + .012), q(e, y1 + .012, h + .012), q(e, y1 + .012, h - .014), q(e, y0 - .012, b - .014)], [uv(0, .1), uv(l, .1), uv(l, .13), uv(0, .13)], (s, 0, 0), por(BLANCO, 1.05))
    m.cara([q(x0, y0, 0), q(x1, y0, 0), q(x1, y0, b), q(x0, y0, b)], [uv(0, .4), uv(w, .4), uv(w, .37), uv(0, .37)], (0, -1, 0), tono)
    m.cara([q(x0 - .012, y0 - .012, b + .012), q(x1 + .012, y0 - .012, b + .012), q(x1 + .012, y0 - .012, b - .014), q(x0 - .012, y0 - .012, b - .014)], [uv(0, .1), uv(w, .1), uv(w, .13), uv(0, .13)], (0, -1, 0), por(BLANCO, 1.05))
    m.cara([q(x0, y1, 0), q(x1, y1, 0), q(x1, y1, h), q(x0, y1, h)], [uvr("hueco", *p) for p in ((.1, .1), (.3, .1), (.3, .03), (.1, .03))], (0, 1, 0))
    for a in (x0, x1) if malla.BAJO else (x0, (x0 + x1) / 2, x1):
        m.viga(q(a, y1 + .004, 0), q(a, y1 + .004, h), .022, .022, bisel=0, tono=MADERA, caps=False)


@pieza
def silo(m, c, r=.15, h=.38, tono=CREMA, puerta=True, giro=0.0):
    """Granero de adobe redondo que termina en punta: se llena por la tapa de arriba y se vacía por la puertita. giro = para dónde mira, 0 al sur."""
    c = V(c)
    P = [(1.0, 0), (1.03, .16), (1.02, .34), (.93, .54), (.74, .74), (.46, .90), (.20, .975), (.13, 1.0)]
    m.torno(c, [(a * r, z * h) for a, z in (P[::2] + [P[-1]] if malla.BAJO else P)], 16, "yeso", tono)
    m.torno(c + ARRIBA * (h - .012), [(r * .24, 0), (r * .24, .020), (r * .10, .032), (.001, .034)], 9, "yeso", (1.05, .56, .42))
    d = V((math.sin(giro), -math.cos(giro), 0))
    if puerta:
        m.bloque(c + d * (r * 1.0) + ARRIBA * (h * .22), (.082, .028, .096), "piedra", .006, giro, tono=BLANCO, sin=("y+",))
        m.bloque(c + d * (r * 1.0 + .012) + ARRIBA * (h * .215), (.056, .014, .068), "tabla", 0, giro, tono=(1.2, .60, .42), sin=("y+",))
        m.mancha(c + d * r + ARRIBA * .05, "barro", .10, 0, .5)


@pieza
def tapete(m, x, y, z, w=.30, l=.22, giro=0.0, carga=None):
    """Una estera en el piso; carga = "datiles", para secarlos al sol."""
    ca, sa = math.cos(giro), math.sin(giro)
    q = lambda a, b, e: V((x + a * ca - b * sa, y + a * sa + b * ca, z + e))
    pl = lambda w_, l_, e: [q(sx * w_ / 2, sy * l_ / 2, e) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    u, v = m.r.uniform(.0, .99 - .96), m.r.uniform(.01, max(.011, .62 - l))
    m.cara(pl(w, l, .010), [uvr("estera", .01 + a * min(w, .96) / 1 * (.96 / max(w, .96)) + u, v + b * l) for a, b in ((0, 1), (1, 1), (1, 0), (0, 0))], ARRIBA, (1.18, 1.12, 1.0))
    if carga:
        a, b = ancho_reg(carga) - .02, alto_reg(carga) - .02
        s = min(a / (w * .80), b / (l * .74))
        m.cara(pl(w * .80, l * .74, .018), [uvr(carga, .01 + e * w * .80 * min(1, s), .01 + f * l * .74 * min(1, s)) for e, f in ((0, 1), (1, 1), (1, 0), (0, 0))], ARRIBA, (1.15, 1.1, 1.05))


@pieza
def ropa(m, x, y, z, l=.34, h=.15, giro=0.0):
    """El lino recién lavado, colgado de una soga entre dos palos."""
    d = V((math.cos(giro), math.sin(giro), 0))
    a, b = V((x, y, z)) - d * (l / 2), V((x, y, z)) + d * (l / 2)
    for p in (a, b):
        m.tubo(p, p + ARRIBA * (h + .05), .011, .009, 6, tono=PALO)
    m.tubo(a + ARRIBA * (h + .03), b + ARRIBA * (h + .03), .005, n=4, reg="cuerda", caps=(False, False))
    s = .03
    while s < l - .09:
        w = m.r.uniform(.09, .13)
        O.colgadura(m, a + d * (s + w / 2) + ARRIBA * (h + .032), d, w, h * m.r.uniform(.70, .95), reg="lona", sale=.0, onda=.006, rota=.05, tono=m.r.uniform(1.0, 1.15), vara=False)
        s += w + .012


@pieza
def catre(m, x, y, z, giro=0.0):
    """La cama de la azotea, donde se duerme en verano: marco de palo, fondo de soga y una punta más alta."""
    ca, sa = math.cos(giro), math.sin(giro)
    q = lambda a, b, e: V((x + a * ca - b * sa, y + a * sa + b * ca, z + e))
    w, l = .15, .32
    for a in (-1, 1):
        m.tubo(q(a * w / 2, -l / 2, .055), q(a * w / 2, l / 2, .075), .010, n=6, tono=PALO)
        for b, e in ((-1, .055), (1, .075)):
            m.tubo(q(a * w / 2, b * l * .46, 0), q(a * w / 2, b * l * .46, e), .010, n=5, tono=MADERA, caps=(False, False))
    m.cara([q(-w / 2, -l / 2, .056), q(w / 2, -l / 2, .056), q(w / 2, l / 2, .076), q(-w / 2, l / 2, .076)], [uvr("lona", *e) for e in ((.1, .5), (.25, .5), (.25, .2), (.1, .2))], ARRIBA, (1.05, 1.02, .96))
    m.bloque(q(0, l * .40, .092), (w * .7, .035, .022), "piedra", .004, giro, tono=(1.1, .8, .55))


@pieza
def vasija(m, c, h=.14, reg="alfar", tono=(1.08, 1.04, .98), acostada=None):
    """De panza baja y cuello ancho. La pintada de azul, o de barro común, con reg="yeso" y TERRACOTA."""
    c = V(c)
    P = [(.10, 0), (.24, .06), (.36, .22), (.38, .38), (.30, .58), (.20, .72), (.19, .84), (.25, 1.0)]
    G = None
    if acostada is not None:
        from mathutils import Matrix
        G = Matrix.Rotation(acostada, 3, "Z") @ Matrix.Rotation(math.pi / 2 - .12, 3, "X")
        c = c + ARRIBA * (h * .36)
    m.torno(c, [(a * h, z * h) for a, z in (P[::2] + [P[-1]] if malla.BAJO else P)], 11, reg, tono, giro=G)
    e = (G @ V((0, 0, h * .885))) if G else ARRIBA * h * .885
    if not malla.BAJO:
        t, b = (V((0, 0, 1)), V((1, 0, 0))) if G is None else (G @ V((0, 0, 1)), G @ V((1, 0, 0)))
        s = t.cross(b)
        m.cara([c + e + b * (math.cos(k * math.pi / 4) * h * .175) + s * (math.sin(k * math.pi / 4) * h * .175) for k in range(8)], [uvr("hueco", .05, .05)] * 8, t)


@pieza
def canasto(m, c, r=.06, lleno="datiles"):
    c = V(c)
    m.torno(c, [(r * .7, 0), (r * .95, r * .5), (r, r * 1.0), (r * .9, r * 1.0)], 10, "cesta", (1.12, 1.08, 1.0))
    n = 5 if malla.BAJO else 9
    m.cara([c + V((math.cos(2 * math.pi * k / n) * r * .92, math.sin(2 * math.pi * k / n) * r * .92, r * .88)) for k in range(n)],
           [uvr(lleno, .10 + .07 * math.cos(2 * math.pi * k / n), .10 + .07 * math.sin(2 * math.pi * k / n)) for k in range(n)], ARRIBA)


@pieza
def trampilla(m, x, y, z, w=.15, l=.19, escalera=True):
    """El hueco por donde se sube, con la punta de la escalera."""
    q = [V((x + sx * w / 2, y + sy * l / 2, z + .006)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    m.cara(q, [uvr("hueco", *p) for p in ((.1, .1), (.3, .1), (.3, .03), (.1, .03))], ARRIBA)
    for i in range(4):
        a, b = q[i], q[(i + 1) % 4]
        m.viga(a + ARRIBA * .008, b + ARRIBA * .008, .026, .030, bisel=.15, tono=PALO, caps=False)
    if escalera:
        for s in (-1, 1):
            m.tubo((x + s * .040, y - l * .30, z - .02), (x + s * .036, y + l * .42, z + .19), .009, .008, 5, tono=PALO)
        for k in range(3):
            t = .25 + .28 * k
            m.tubo((x - .045, y - l * .30 + l * .72 * t, z - .02 + .21 * t), (x + .045, y - l * .30 + l * .72 * t, z - .02 + .21 * t), .008, n=4, tono=MADERA, caps=(False, False))


@pieza
def sombra(m, x0, x1, y0, y1, z, h=.34, tela=None, cae=.03, posts=None):
    """Un toldo sobre cuatro palos: de esteras, o de tela con tela = "manto" (el color del reino) o "lona". Los palos blancos son los de la sede."""
    blanco = tela is not None
    esq = [V((x, y, 0)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    alto = [h - cae, h - cae, h, h]
    for p, a in zip(esq, alto):
        q = V((m.r.uniform(-.008, .008), m.r.uniform(-.008, .008), 0))
        m.tubo(p + ARRIBA * z, p + q + ARRIBA * (z + a + (.045 if blanco else .015)), .015, .012, 8, reg="yeso" if blanco else "viga", tono=BLANCO if blanco else PALO, caps=(False, True))
    P = [p + ARRIBA * (z + a) for p, a in zip(esq, alto)]
    if tela:
        O.lona_ancha(m, P[0], P[1], P[3], P[2], reg=tela, flecha=.035, fleco=.045, tono=1.10 if tela == "manto" else 1.0, onda=.004)
        return
    for a, b in ((P[0], P[1]), (P[3], P[2])):
        e = (b - a).normalized() * .04
        m.tubo(a - e, b + e, .012, .011, 6, tono=PALO)
    n = max(1, math.ceil((y1 - y0) / .60))               # las esteras, a lo ancho
    W, L = x1 - x0 + .10, y1 - y0 + .10
    sem = m.r.uniform(0, 50)
    for k in range(n):
        s0, s1 = k / n, (k + 1) / n + (.03 if k < n - 1 else 0)
        nu, nv = (2, 1) if malla.BAJO else (6, 4)

        def f(i, j, e=.012, t=1.0):
            a, b = i / nu, s0 + (s1 - s0) * j / nv
            p = V((x0 - .05 + W * a + .010 * ruido((b * 9, sem, 0)) * (i in (0, nu)), y0 - .05 + L * b + .012 * ruido((a * 11, sem, 1)) * (j in (0, nv)), 0))
            zz = z + h - cae * (1 - b) + e + .006 * k + .010 * ruido((a * 5, b * 5, sem)) - .012 * math.sin(math.pi * a)
            return V((p.x, p.y, zz)), uvr("estera", .01 + .96 * a, .01 + min(.62, L / n) * (1 - j / nv)), por((1.20, 1.14, 1.02), t * (.94 + .12 * (k % 2)))
        m.grilla(f, nu, nv, hacia=ARRIBA)
        m.grilla(lambda i, j: f(i, j, .004, .55), nu, nv, hacia=-ARRIBA)
    for k in range(3 if not malla.BAJO else 2):          # las cañas que las sujetan
        x = x0 + (x1 - x0) * (k + .5) / (3 if not malla.BAJO else 2)
        m.tubo((x, y0 - .07, z + h - cae + .016), (x + .01, y1 + .07, z + h + .020), .009, .008, 5, tono=PALO)


@pieza
def columna(m, c, h, r=.030, tono=(1.10, 1.07, 1.02)):
    """De papiro: el pie redondo, el fuste atado y la flor abierta, con el dado que apoya la viga."""
    c = V(c)
    m.torno(c, [(r * 1.75, 0), (r * 1.75, .014), (r * 1.3, .022)], 12, "piedra", BLANCO)
    P = [(r * .86, .018), (r * 1.06, .06), (r * .98, h * .5), (r * .78, h - .165), (r * .80, h - .10), (r * .95, h - .065), (r * 1.75, h - .024), (r * 1.80, h - .018)]
    m.torno(c, [P[i] for i in (0, 2, 4, 6)] if malla.BAJO else P, 13, "papiro", tono)
    m.bloque(c + ARRIBA * (h - .009), (r * 2.3, r * 2.3, .020), "piedra", .003, tono=BLANCO)


@pieza
def escalera(m, x, ya, yb, z, w=.17, n=7, tono=CREMA, z0=0.0):
    """Maciza, de adobe, contra la pared del este: sube de ya, al sur, a yb, y llega a z. x = la cara de la pared."""
    x1, p, q = x + w, (yb - ya) / n, (z - z0) / n
    uv = lambda a, b: uvr("adobe", 1.0 + a, .01 + b)
    for k in range(n):
        a, b, h = ya + p * k, yb, z0 + q * (k + 1)
        m.cara([(x, a, h), (x1, a, h), (x1, a + p, h), (x, a + p, h)], [uvr("yeso", .5 + e, .1 + f) for e, f in ((0, p), (w, p), (w, 0), (0, 0))], ARRIBA, por(BLANCO, m.r.uniform(.90, 1.0)))
        m.cara([(x, a, h - q), (x1, a, h - q), (x1, a, h), (x, a, h)], [uvr("yeso", .5 + e, .3 + f) for e, f in ((0, q), (w, q), (w, 0), (0, 0))], (0, -1, 0), por(tono, .84))
        m.cara([(x1, a, z0), (x1, a + p, z0), (x1, a + p, h), (x1, a, h)], [uvr("yeso", .5 + e, min(.70, .02 + f)) for e, f in ((a, h - z0), (a + p, h - z0), (a + p, 0), (a, 0))], (1, 0, 0), tono)
    m.cara([(x, yb, z0), (x1, yb, z0), (x1, yb, z), (x, yb, z)], [uvr("yeso", .5 + e, min(.70, .02 + f)) for e, f in ((0, z - z0), (w, z - z0), (w, 0), (0, 0))], (0, 1, 0), tono)


@pieza
def tapia(m, pts, h=.24, g=.055, tono=BARRO, hueco=None):
    """Pared baja de adobe sin encalar, con el lomo redondeado de barro claro. hueco = (tramo, desde, hasta), para entrar."""
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        a, b = V((*a, 0)), V((*b, 0))
        d, L = (b - a).normalized(), (b - a).length
        n = d.cross(ARRIBA)
        for s0, s1 in ([(0, hueco[1]), (hueco[2], L)] if hueco and hueco[0] == i else [(0, L)]):
            p, q = a + d * (s0 - (g / 2 if s0 == 0 else 0)), a + d * (s1 + (g / 2 if s1 == L else 0))
            l, u = (q - p).length, m.r.uniform(0, 4)
            for s in (1, -1):
                m.cara([p + n * s * g / 2, q + n * s * g / 2, q + n * s * g * .42 + ARRIBA * h, p + n * s * g * .42 + ARRIBA * h], [uvr("adobe", *e) for e in ((u, h + .02), (u + l, h + .02), (u + l, .02), (u, .02))], n * s, por(tono, .98))
            for e, s in ((p, -1), (q, 1)):
                m.cara([e - n * g / 2, e + n * g / 2, e + n * g * .42 + ARRIBA * h, e - n * g * .42 + ARRIBA * h], [uvr("adobe", *k) for k in ((u, h + .02), (u + g, h + .02), (u + g, .02), (u, .02))], d * s, por(tono, .98))
            nv = 2 if malla.BAJO else 4
            m.grilla(lambda k, j: ((p - d * .006).lerp(q + d * .006, k) + n * (math.cos(math.pi * j / nv) * g * .62) + ARRIBA * (h - .004 + math.sin(math.pi * j / nv) * .030), uvr("yeso", u + l * k, .1 + .03 * j), por(CREMA, 1.12)), 1, nv, hacia=ARRIBA)


@pieza
def horno(m, c, r=.085, h=.15):
    """El horno de pan: un cono de barro abierto arriba, con la boca ahumada."""
    c = V(c)
    m.torno(c, [(r * 1.1, 0), (r * 1.08, h * .4), (r * .82, h * .85), (r * .70, h), (r * .50, h), (r * .46, h * .8)], 13, "yeso", (.96, .70, .52))
    n = 8
    m.cara([c + V((math.cos(2 * math.pi * k / n) * r * .5, math.sin(2 * math.pi * k / n) * r * .5, h * .86)) for k in range(n)], [uvr("hueco", .05, .05)] * n, ARRIBA)
    m.bloque(c + V((0, -r * 1.05, .028)), (.050, .020, .050), "hierro", 0, tono=.35, sin=("z-",))
    m.mancha(c + ARRIBA * h, "hollin", .10, 0, .95)


def al_pie(m, w, d, cosas=(), cx=0.0, cy=0.0, yuyos=5):
    """Lo que se junta contra una casa. Pocos yuyos: es tierra seca. cosas = [(función, sus argumentos...)]"""
    C.pie(m, w, d, (), cx, cy, yuyos)
    for f, *a in cosas:
        (getattr(ob, f) if isinstance(f, str) else f)(m, *a)


# ---------- plantas ----------
@pieza
def penca(m, p, hacia, largo, tono, cae=.62, seca=False):
    """Una hoja de palmera: el nervio y las dos filas de hojitas, que apuntan para la punta. Una sola cara: la cámara nunca baja de ahí."""
    p, d = V(p), V(hacia).normalized()
    lat = d.cross(ARRIBA).normalized()
    n = 4 if malla.BAJO else 9
    en = lambda t: p + d * (largo * t) - ARRIBA * (cae * largo * t * t)
    u = m.r.uniform(.03, .25)
    for k in range(n):
        t0, t1, t2 = .16 + .84 * k / n, .16 + .84 * (k + (1.02 if malla.BAJO else .72)) / n, min(1.06, .16 + .84 * (k + (1.8 if malla.BAJO else 2.2)) / n)
        a, b = en(t0), en(t1)
        s_ = largo * .30 * (math.sin(math.pi * (.16 + .74 * (k + .5) / n)) ** .8) * (1.12 if malla.BAJO else 1)
        up = (b - a).cross(lat).normalized()
        up = up if up.z > 0 else -up
        for s in (-1, 1):
            q = en(t2) + lat * (s * s_) - up * (s_ * .28)
            tt = por(tono, .72 + .40 * t0 + m.r.uniform(-.08, .08))
            m.cara([a, b, q], [uvr("hoja", u, .02), uvr("hoja", u + .06, .02), uvr("hoja", u + .03, .13)], up, [por(tt, .80), por(tt, .80), por(tt, 1.12)], normales=[(up + ARRIBA * .6 + lat * s * .25).normalized()] * 3)
    if not malla.BAJO:
        q = [en(t) for t in (0, .33, .66, 1)]
        for a, b in zip(q, q[1:]):
            m.cara([a - lat * .006, a + lat * .006, b + lat * .003, b - lat * .003], [uvr("hoja", .1, .02), uvr("hoja", .12, .02), uvr("hoja", .12, .05), uvr("hoja", .1, .05)], ARRIBA, por(tono, 1.35))
