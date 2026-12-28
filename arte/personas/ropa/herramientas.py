"""Las herramientas de los oficios, comunes a las diez etnias: constructor, minero, obrero y científico. Con el color, el tamaño y el dibujo como parámetros. La guía: LEEME.md, «Los oficios».

    import herramientas as Q
    [Q.martillo(), Q.tablones(), *Q.cinto_de_herramientas(aro, d)]     # casi todas devuelven una lista: se aplana con *

**En qué hueso va cada una, y con qué manera (ropa/ETNIA.py, ASPECTOS)**

    pesa="espada", la mano derecha: martillo, maza_de_madera, mazo, azuela (maneras "tablon", "tenazas", "arma" al andar y "martillo" al pelear); pico y pala, de cabo largo ("hombro" al andar, "pico" al pelear);
                   baston (escondido con "rollo"; sale al pelear, con "suelto")
    pesa="escudo": tablones ("tablon": al hombro izquierdo, y parados al esperar), tenazas ("tenazas": en la mano izquierda), rollo, tablilla y libro ("rollo": los lee). Al pelear desaparecen: los suelta
    pesa="pecho":  canasto y rollos_a_la_espalda. Con el pecho, siempre
    al cinto:      cinto_de_herramientas, colgada (cualquier herramienta de mano, achicada), libro_al_cinto, astrolabio, compas, estuche. Con fundas.cincha y su aro
    con la ropa:   delantal (de cuero, con peto) y mandil; morral

Un oficio de los que tiran termina en "ballesta_oficio" o "arco_oficio", no en "ballesta" ni "arco": ésos ponen en el hueso del escudo un escudo o una flecha, y se vería ahí el tablón. La flecha del oficio va con flecha(...).

Reglas: el cabo y la cabeza son dos prendas (`niveles=4` las dos): en una sola, de lejos quedaba el palo sin cabeza o la cabeza en el aire. Todo va en metros, con el puño en el origen y el cabo hacia +Z; pega con +X.
Agrandadas un cuarto: a la cámara de juego un píxel son 29 mm, y un martillo de verdad mide cuatro. 7k-moderno. GPL-3.0-or-later."""
import numpy as np

import fundas as F
import guardarropa as G
import telas as T
from medidas import METRO, suave, unidad
from molde import Pano, Prenda

A, X, Y, Z = G.A, G.A(1, 0, 0), G.A(0, 1, 0), G.A(0, 0, 1)
FRESNO, ROBLE, PINO, VIEJA = T.rgb(.47, .33, .19), T.rgb(.33, .215, .125), T.rgb(.62, .47, .28), T.rgb(.40, .33, .25)
HIERRO, PULIDO, PAPEL, TINTA = T.rgb(.33, .325, .32), T.rgb(.66, .65, .62), T.rgb(.70, .62, .46), T.rgb(.20, .13, .08)


# ================================================================ con qué se pintan
def cabo_usado(color=FRESNO, semilla=400):
    """El palo de una herramienta: veta a lo largo, y oscuro y lustroso donde va la mano."""
    base = T.corteza(color, semilla, .10)

    def pintar(L):
        base(L)
        m = suave(.17, .06, np.abs(L.p[..., 2] - G._origen("espada")[2])) * suave(.35, .6, L.ruido(16, 3, semilla + 7) + .22)
        L.color = L.color * (1 - .34 * m)[..., None]
        L.rug = np.clip(L.rug - .24 * m, .3, 1)
        L.h *= .55
    return pintar


def hierro_usado(tono=HIERRO, filo=PULIDO, desde=.70, eje=0, centro=0.0, oxido=.45, semilla=410):
    """Hierro negro de fragua, pulido por el uso en las puntas. eje: 0 a lo ancho (martillo, pico), 2 a lo largo del cabo (pala). desde: a qué parte del largo empieza lo pulido (1, nada)."""
    base = T.acero(tono, abolla=.7, oxido=oxido, rug=.46, semilla=semilla)

    def pintar(L):
        base(L)
        q = L.prenda.P[:, eje]
        m0, r = (q.min() + q.max()) / 2 + centro, max(np.ptp(q) / 2, 1e-4)
        u = np.abs(L.p[..., eje] - m0) / r if eje == 0 else (L.p[..., eje] - q.min()) / (2 * r)
        m = suave(desde - .08, desde + .10, u + .16 * (L.ruido(34, 3, semilla + 5) - .5)) * (desde < 1)
        L.color = L.color * (1 - m[..., None]) + np.asarray(filo) * (.80 + .4 * L.ruido(60, 3, semilla + 6))[..., None] * m[..., None]
        L.metal = np.clip(L.metal * .42 * (1 - m) + .45 * m, 0, .5)                # entera de metal devolvería el cielo, y se vería azul
        L.rug = np.clip(L.rug * (1 - m) + .30 * m, .2, .95)
    return pintar


def tabla(color=PINO, semilla=420, clavos=None):
    """Tabla aserrada: veta con nudos a lo largo, marcas de sierra al través, cantos claros y cabezas oscuras. clavos: cada cuántos metros."""
    def pintar(L):
        k = L.cual * 11.7
        s, t = L.s + k, L.t + k
        nudo = np.zeros_like(s)
        corre = np.zeros_like(s)
        for i in range(9):                                       # los nudos corren la veta
            a, b = np.mod(np.sin(i * 12.99 + semilla) * 43758.5, 1), np.mod(np.sin(i * 78.2 + semilla) * 12543.1, 1)
            for j in range(len(L.islas)):
                q = L.prenda.st[L.prenda.isla == j]
                m = L.cual == j
                if not m.any():
                    continue
                c = q.min(0) + np.ptp(q, 0) * [np.mod(a + j * .37, 1), np.mod(b + j * .61, 1)]
                r = np.hypot((L.s - c[0]) * 2.6, L.t - c[1])
                nudo = np.maximum(nudo, suave(.024, .012, r) * m)
                corre += .016 * np.exp(-(r / .05) ** 2) * np.sign(L.s - c[0]) * m
        v = L.ruido(150, 4, semilla, (1, .055)) * .6 + .4 * (.5 + .5 * np.sin((s + corre) * 420 + 9 * L.ruido(6, 3, semilla + 1, (1, .12))))
        n, f = L.ruido(7, 3, semilla + 2), L.ruido(210, 2, semilla + 3)
        sierra = .5 + .5 * np.sin(t * 2 * np.pi / .017 + 3 * L.ruido(12, 2, semilla + 4))
        L.h += .0011 * (v - .5) + .0006 * sierra * suave(.4, .7, L.ruido(9, 2, semilla + 6)) - .0010 * nudo
        luz = np.clip(.62 + .52 * v + .42 * (n - .5) + .14 * (f - .5) + .07 * sierra, .3, 1.5) * (.5 + .5 * np.clip(L.ao * 1.2, 0, 1)) * (1 - .55 * nudo)
        T._tono(L, 1 + 0 * luz, color, luz, .84)
        y = T._alto(L)
        q = np.minimum(y, 1 - y)
        L.color = L.color * (1 - .38 * suave(.030, .012, q))[..., None]
        if clavos:
            d = np.hypot(np.mod(L.t, clavos) - clavos / 2, np.mod(L.s, .09) - .045)
            L.poner(suave(.0075, .0055, d), HIERRO * .8, .5, .4, 0)
    return pintar


def mimbre(color=T.rgb(.60, .435, .24), vara=.019, aro=.042, semilla=430, capas=()):
    """Canasto tejido: varas acostadas que pasan por delante y por detrás de las paradas."""
    def pintar(L):
        fila = np.floor(L.t / vara)
        ft, fs = np.mod(L.t / vara, 1) - .5, L.s / aro + .5 * np.mod(fila, 2)
        onda = np.cos(2 * np.pi * fs)                                 # 1, la vara pasa por delante
        h = np.sqrt(np.clip(1 - (ft * 2) ** 2, 0, 1)) * (.62 + .38 * onda)
        a = np.mod(np.sin(fila * 12.9898 + L.cual * 3.1 + semilla) * 43758.5453, 1)
        b, c = L.ruido(150, 3, semilla, (.12, 1)), L.ruido(9, 3, semilla + 3)
        L.h += .0052 * h
        luz = np.clip((.26 + .80 * h) * (.80 + .36 * a + .30 * (b - .5) + .34 * (c - .5)), .10, 1.5) * (.5 + .5 * np.clip(L.ao * 1.25, 0, 1))
        T._tono(L, 1 + 0 * luz, color, luz, .80)
        for q in capas:
            q(L, luz)
    return pintar


def mineral(roca=T.rgb(.36, .33, .30), veta=T.rgb(.62, .40, .16), semilla=440):
    """Piedras de la mina, con la veta que brilla: cobre u oro, hierro (.45, .20, .12), carbón (.1, .1, .1)."""
    def pintar(L):
        a, b, c = L.ruido3(14, 4, semilla), L.ruido3(60, 3, semilla + 3), L.ruido3(180, 2, semilla + 5)
        L.h += .0050 * (b - .5) + .0016 * (c - .5)
        luz = np.clip(1 + .7 * (a - .5) + .7 * (b - .5) + .3 * (c - .5), .3, 1.6) * (.45 + .55 * np.clip(L.ao * 1.2, 0, 1))
        T._tono(L, 1 + 0 * luz, roca, luz, .93)
        m = suave(.045, .018, np.abs(L.ruido3(17, 3, semilla + 9) - .5)) * suave(.40, .55, a + .1)
        L.poner(m, np.asarray(veta) * (.75 + .7 * b)[..., None], .42, .35, 0)
    return pintar


def polvo(color=T.rgb(.60, .55, .47), cuanto=.55, semilla=450):
    """Capa para cualquier tela o cuero (capas=[...]): el polvo de la cantera, en los hombros y en los lomos de los pliegues."""
    def capa(L, luz):
        n = L.ruido3(11, 4, semilla)
        m = cuanto * np.clip(suave(.30, .85, n + .35 * L.n[..., 2] + .25 * L.hueco.medio), 0, 1)
        L.poner(m, np.asarray(color) * np.clip(luz, .5, 1.2)[..., None], .97, 0, L.reino * (1 - .6 * m))
    return capa


def cuero_de_fragua(color=T.rgb(.40, .255, .15), ribete=T.rgb(.20, .125, .08), quemado=1.0, capas=(), semilla=460):
    """El delantal: cuero grueso, ribeteado y cosido, lustroso en la panza, con chispazos y manchas de hollín."""
    base = T.cuero(color, dobladillo=.014, uso=.7, arruga=1.2, rug=.58, semilla=semilla, capas=[T.franja(-.01, .009, ribete), *capas])

    def pintar(L):
        base(L)
        h = suave(.50, .72, L.ruido(8, 4, semilla + 2)) * .50 * quemado
        ch = suave(.80, .84, L.ruido(52, 2, semilla + 3)) * quemado
        L.color = L.color * (1 - h)[..., None] * (1 - .78 * ch)[..., None]
        L.h -= .0012 * ch
    return pintar


def al_rojo(frio=T.rgb(.30, .10, .06), caliente=T.rgb(1.0, .47, .10)):
    """El hierro recién sacado de la fragua: amarillo en la punta, rojo oscuro donde lo agarran."""
    def pintar(L):
        y = np.clip(T._alto(L) + .25 * (L.ruido(30, 3, 7) - .5), 0, 1)
        L.color = (np.asarray(frio) * (1 - y[..., None]) + np.asarray(caliente) * y[..., None]).astype(np.float32)
        L.rug[:] = .75
        L.h += .0008 * L.ruido(50, 3, 8)
    return pintar


def escrito(papel=PAPEL, tinta=TINTA, renglon=.017, sentido="filas", dibujo=None, semilla=470):
    """Papel, pergamino, papiro o bambú escrito del lado que lee (-Y). sentido: "filas", o "columnas" para chinos y japoneses. dibujo: "plano" pone en el medio un trazado de compás."""
    def pintar(L):
        a, b = L.ruido(8, 4, semilla), L.ruido(120, 3, semilla + 1, (1, .3))
        luz = np.clip(1 + .30 * (a - .5) + .16 * (b - .5), .5, 1.3) * (.6 + .4 * np.clip(L.ao * 1.2, 0, 1))
        T._tono(L, 1 + 0 * luz, papel, luz, .92)
        L.h += .0004 * (b - .5)
        o, q = G._origen("escudo"), L.prenda.P
        x, z = L.p[..., 0] - o[0], L.p[..., 2] - o[2]
        an, al = np.abs(q[:, 0] - o[0]).max(), np.ptp(q[:, 2]) / 2
        z = z - (q[:, 2].mean() - o[2])
        u, v = (x, z) if sentido == "filas" else (z, x)
        margen = suave(an * .84, an * .80, np.abs(x)) * suave(al * .84, al * .78, np.abs(z)) * suave(.15, .5, -L.n[..., 1])
        linea = np.floor(v / renglon)
        letra = np.mod(np.sin(np.floor(u / .0062) * 12.9898 + linea * 78.233) * 43758.5453, 1)
        m = suave(.0056, .0036, np.abs(np.mod(v, renglon) - renglon / 2) * (1 + .5 * letra)) * (letra > .22)
        if dibujo == "plano":
            r = np.hypot(x, z)
            fig = np.maximum.reduce([suave(.0034, .0018, np.abs(r - al * .55)), suave(.0034, .0018, np.abs(np.maximum(np.abs(x), np.abs(z)) - al * .55)), suave(.0030, .0016, np.abs(x)) * (r < al * .7), suave(.0030, .0016, np.abs(z)) * (r < al * .7)])
            m = np.where(r < al * .82, fig, m)
        L.poner(m * margen * .88, tinta, .9, 0, 0)
    return pintar


def tapa_labrada(color=T.rgb(.36, .10, .07), oro=T.rgb(.70, .50, .18), semilla=480):
    """La tapa de un libro: cuero de color con filete y rosetón dorados."""
    base = T.cuero(color, uso=.8, semilla=semilla)

    def pintar(L):
        base(L)
        b = L.ruido(90, 2, semilla + 3)
        x, y = T._alto(L, 0), T._alto(L)
        d = np.minimum(np.minimum(np.mod(x * 2, 1), 1 - np.mod(x * 2, 1)) * .8, np.minimum(y, 1 - y))
        m = suave(.030, .018, np.abs(d - .10)) * suave(.25, .5, b)
        L.poner(m, np.asarray(oro) * (.7 + .6 * b)[..., None], .4, .4, 0)
        L.h -= .0006 * m
    return pintar


# ================================================================ piezas
def _mano(nombre, ps, importa=1.0, **mas):
    """Una prenda de lo que va en la mano."""
    return F.unir(nombre, ps, **{"pesa": "espada", "dobladillo": 0, "niveles": 4, "importa": importa} | mas)


def _o(mas):
    return G._origen("escudo" if mas.get("pesa") == "escudo" else "espada")


def cabo(pincel, largo_, abajo=.10, radio=.0145, curva=0.0, talon=1.25, nombre="cabo", importa=.8, **mas):
    """El palo solo: ovalado, algo más grueso en el talón. abajo: cuánto sigue por debajo del puño. curva: cuánto se arquea hacia +X."""
    o, u = _o(mas), np.linspace(0, 1, 9)
    c = [o + A(curva * np.sin(np.pi * q) + .0015 * np.sin(q * 17), .0015 * np.sin(q * 11), q * largo_ - abajo) for q in u]
    r = radio * np.interp(u, (0, .03, .12, .3, .8, 1), (.75, talon, 1.05, 1.0, .94, .90))
    return _mano(nombre, [F.secciones("palo", c, [X] * 9, [Y] * 9, [(q * 1.12, q * .92) for q in r], 8, pincel=pincel)], importa, **mas)


def _bloque(nombre, o, xs, medidas, pincel, exponente=4.0, baja=0.0, n=12):
    """Una cabeza cruzada en el cabo: secciones a lo largo de X, de medio fondo y medio alto. baja: cuánto se curva hacia abajo en las puntas."""
    r = max(abs(x) for x in xs)
    c = [o + A(x, 0, -baja * (x / r) ** 2) for x in xs]
    t = unidad(np.gradient(np.array(c), axis=0))
    return F.secciones(nombre, c, [Y] * len(xs), [unidad(np.cross(Y, -q)) for q in t], medidas, n, exponente, pincel)


def martillo(pincel_cabo=None, pincel_hierro=None, largo_=.42, abajo=.09, cabeza=.185, alto=.050, oreja=True, nombre="martillo", **mas):
    """Martillo de carpintero o de cantero: la cara cuadrada, y del otro lado la cuña (oreja) o la otra cara. Devuelve el cabo y la cabeza."""
    o, h, a = _o(mas), cabeza / 2, alto / 2
    xs = (-h - .001, -h, -h * .55, -h * .30, 0, h * .30, h * .50, h * .55, h, h + .001)
    m = [(.002, .002), (a * .80, .0035) if oreja else (a, a), (a * .82, a * .50) if oreja else (a * .8, a * .8), (a * .8, a * .8), (a * .92, a * 1.0), (a * .8, a * .8), (a * .8, a * .8), (a * 1.05, a * 1.05), (a * 1.05, a * 1.05), (.002, .002)]
    return [cabo(pincel_cabo or cabo_usado(), largo_, abajo, .0145, nombre=nombre + "_cabo", **mas), _mano(nombre, [_bloque("cabeza", o + Z * (largo_ - abajo - a * .7), xs, m, pincel_hierro or hierro_usado(), baja=.012 if oreja else 0)], 1.1, **mas)]


def maza_de_madera(pincel_cabo=None, pincel_cabeza=None, pincel_zuncho=None, largo_=.50, abajo=.10, cabeza=.215, alto=.122, zunchos=True, nombre="maza", **mas):
    """La maza del constructor: un tarugo de madera cruzado en el cabo, con dos zunchos de hierro. Se ve de lejos. Devuelve cabo, cabeza y zunchos."""
    o, h, a = _o(mas) + Z * (largo_ - abajo - alto * .42), cabeza / 2, alto / 2
    xs = (-h - .001, -h, -h * .9, -h * .3, h * .3, h * .9, h, h + .001)
    m = [(q * a * .94, q * a) for q in (.05, .88, 1.0, .97, .97, 1.0, .88, .05)]
    r = [cabo(pincel_cabo or cabo_usado(), largo_, abajo, .0155, nombre=nombre + "_cabo", **mas), _mano(nombre, [_bloque("cabeza", o, xs, m, pincel_cabeza or tabla(T.rgb(.50, .36, .21), 424), 2.6, n=14)], 1.2, **mas)]
    if zunchos:
        z = [_bloque(f"zuncho{s}", o, [s * h * .72 + q for q in (-.013, -.011, .011, .013)], [(a * .94 * q, a * q) for q in (.96, 1.055, 1.055, .96)], pincel_zuncho or hierro_usado(desde=1), 2.6, n=14) for s in (-1, 1)]
        r.append(_mano(nombre + "_zunchos", z, .5, **{"niveles": 2} | mas))
    return r


def mazo(pincel_cabo=None, pincel_hierro=None, largo_=.52, abajo=.10, cabeza=.190, alto=.088, nombre="mazo", **mas):
    """El mazo de herrero: un bloque de hierro de cantos matados. De cabo largo (largo_=.86, abajo=.30), la almádena, que va con las maneras del pico."""
    o, h, a = _o(mas) + Z * (largo_ - abajo - alto * .42), cabeza / 2, alto / 2
    m = [(q * a, q * a) for q in (.05, .84, 1.0, .90, .96, .90, 1.0, .84, .05)]
    return [cabo(pincel_cabo or cabo_usado(ROBLE), largo_, abajo, .0165, nombre=nombre + "_cabo", **mas), _mano(nombre, [_bloque("cabeza", o, (-h - .001, -h, -h * .84, -h * .35, 0, h * .35, h * .84, h, h + .001), m, pincel_hierro or hierro_usado(desde=.86), 4.5)], 1.2, **mas)]


def pico(pincel_cabo=None, pincel_hierro=None, largo_=.98, abajo=.30, cabeza=.60, grueso=.026, curva=.085, pala_=False, nombre="pico", **mas):
    """El pico del minero: dos puntas curvas; con pala_, una punta y del otro lado la hoja ancha de una azada. Para "hombro" y "pico": entre las manos hacen falta 20 cm debajo del puño."""
    o, h, g = _o(mas) + Z * (largo_ - abajo - .030), cabeza / 2, grueso
    u = np.array([-1.0, -.97, -.72, -.42, -.12, -.10, .10, .12, .42, .72, .97, 1.0])
    f = lambda q: np.interp(abs(q), (0, .10, .12, .42, .72, .97, 1), (1.45, 1.45, 1.0, .92, .70, .22, .05))
    m = [(g * f(q) * .82, g * f(q)) if not (pala_ and q < -.2) else (np.interp(-q, (.2, .5, .97, 1), (g, .044, .052, .050)), np.interp(-q, (.2, .5, .97, 1), (g * .7, .010, .003, .001))) for q in u]
    return [cabo(pincel_cabo or cabo_usado(), largo_, abajo, .0165, nombre=nombre + "_cabo", **mas), _mano(nombre, [_bloque("cabeza", o, u * h, m, pincel_hierro or hierro_usado(desde=.62), 3.0, curva, 10)], 1.6, **mas)]


def pala(pincel_cabo=None, pincel_hoja=None, pincel_filo=None, largo_=1.18, abajo=.42, hoja=(.32, .215), filo=.055, nombre="pala", **mas):
    """Pala de madera con el borde calzado de hierro, como las de antes. Para una entera de hierro o de bronce, el mismo pincel en la hoja y en el filo. Cabo, hoja y filo."""
    o, (H, W) = _o(mas) + Z * (largo_ - abajo), hoja
    t = np.array([0, .02, .10, .22, .45, .70, .88, 1.0])
    w = W / 2 * np.array([.12, .50, .90, 1.0, 1.0, .97, .80, .34])
    comba = lambda q: Y * (.018 * np.sin(np.pi * q))
    c = lambda q: o + Z * (q * H - .05) + comba(q)
    ho = F.secciones("hoja", [c(q) for q in t], [X] * 8, [Y] * 8, [(a, .0135 * (1 - .55 * q)) for a, q in zip(w, t)], 14, 2.6, pincel_hoja or tabla(T.rgb(.46, .35, .22), 426))
    v = np.array([1 - filo / H, 1 - filo / H + .01, .90, .97, 1.03, 1.045])
    fi = F.secciones("filo", [c(q) for q in v], [X] * 6, [Y] * 6, [(np.interp(q, t, w) * 1.03 + .003 if q < 1 else W / 2 * r, .0125 * s) for q, r, s in zip(v, (1, 1, 1, 1, .30, .05), (.7, .95, .8, .55, .25, .1))], 14, 2.6, pincel_filo or hierro_usado(desde=.55, eje=2))
    return [cabo(pincel_cabo or cabo_usado(), largo_, abajo, .0155, nombre=nombre + "_cabo", **mas), _mano(nombre, [ho], 1.3, **mas), _mano(nombre + "_filo", [fi], .8, **mas)]


def azuela(pincel_cabo=None, pincel_hierro=None, largo_=.46, abajo=.09, hoja=(.17, .085), nombre="azuela", **mas):
    """La azuela del carpintero: la hoja cruzada al cabo, como una azada chica."""
    o, (L, W) = _o(mas) + Z * (largo_ - abajo - .03), hoja
    xs = np.array([-.045, -.043, -.015, .02, .05, L * .7, L * .98, L])
    m = [(.004, .004), (.017, .017), (.021, .022), (.021, .020), (W * .30, .010), (W * .44, .006), (W * .5, .002), (W * .5, .0008)]
    c = [o + A(x, 0, -.045 * (max(x, 0) / L) ** 1.6) for x in xs]
    t = unidad(np.gradient(np.array(c), axis=0))
    return [cabo(pincel_cabo or cabo_usado(), largo_, abajo, .0145, .012, nombre=nombre + "_cabo", **mas),
            _mano(nombre, [F.secciones("hoja", c, [Y] * 8, [unidad(np.cross(Y, -q)) for q in t], m, 10, 3.2, pincel_hierro or hierro_usado(desde=.72, centro=0))], 1.1, **mas)]


def serrucho(pincel_mango=None, pincel_hoja=None, largo_=.52, ancho=.085, dientes=13, nombre="serrucho", **mas):
    """La hoja se angosta hacia la punta y muestra los dientes, que son de malla: el mango, de madera, en el puño."""
    o = _o(mas)
    f = []
    n = dientes * 2 + 1
    for i, u in enumerate(np.linspace(0, 1, n)):
        w = ancho * (1 - .55 * u)
        z = .055 + (largo_ - .06) * u
        d = -.0085 * (i % 2)
        f.append(o + np.array([(ancho * .38 - w, .0016, z), (ancho * .38 + d, .0016, z), (ancho * .38 + d, -.0016, z), (ancho * .38 - w, -.0016, z)]))
    ho = G._malla("hoja", np.array(f), pincel_hoja or hierro_usado(PULIDO * .82, desde=1, oxido=.35), [q.mean(0) for q in f], True, (False, False), dobladillo=0)
    ma = F.secciones("mango", [o + A(x, 0, z) for x, z in ((-.012, -.070), (-.012, -.066), (.004, -.045), (0, 0), (.004, .045), (0, .072), (0, .075))], [X] * 7, [Y] * 7, [(.004, .003), (.024, .012), (.019, .0125), (.0165, .0125), (.022, .0125), (.030, .010), (.026, .005)], 10, 2.6, pincel_mango or cabo_usado(ROBLE))
    return [_mano(nombre + "_mango", [ma], .7, **mas), _mano(nombre, [ho], .9, **mas)]


def tenazas(pincel=None, largo_=.50, abajo=.13, abre=1.0, radio=.0088, pieza=None, nombre="tenazas", **mas):
    """Las tenazas del herrero: las dos patas cruzadas en el remache, y con qué las tienen apretadas (pieza: Q.al_rojo(), el hierro caliente; None, nada). En la mano izquierda ("tenazas"), salvo que se le dé pesa="espada"."""
    mas = {"pesa": "escudo"} | mas
    o, ps = _o(mas), []
    r = largo_ - abajo
    pi = pincel or hierro_usado(desde=1.2, eje=2)
    for s in (-1, 1):
        q = np.array([(s * .030 * abre, 0, -abajo), (s * .026 * abre, 0, -abajo * .4), (s * .017 * abre, 0, r * .30), (s * .004, s * .004, r * .55), (-s * .018, s * .004, r * .66), (-s * .034, 0, r * .80), (-s * .024, 0, r * .93), (-s * .010, 0, r)])
        ps.append(F.tubo(f"pata{s}", o + q, radio * np.array([.9, 1.0, 1.0, 1.35, 1.25, 1.1, 1.1, .9]), 7, pi, False, (0, 1, 0), 1.0))
    ps.append(F.secciones("remache", [o + A(0, y, r * .55) for y in (-.016, -.015, .015, .016)], [X] * 4, [Z] * 4, [(q, q) for q in (.004, .012, .012, .004)], 8, pincel=pi))
    l = [_mano(nombre, ps, 1.0, **mas)]
    if pieza:
        z = r - .035
        l.append(_mano(nombre + "_pieza", [F.secciones("pieza", [o + Z * (z + q) for q in (0, .002, .06, .135, .145)], [X] * 5, [Y] * 5, [(.004, .004), (.013, .013), (.015, .013), (.017, .010), (.012, .006)], 8, 4.0, pieza)], 1.3, **mas))
    return l


def baston(pincel=None, largo_=1.05, abajo=.27, radio=.0135, puno=None, nombre="baston", **mas):
    """Bastón de caminante. Por debajo del puño, corto: más largo, al pelear se clava en la toga. puno: con qué se pinta el pomo, si lleva."""
    r = [cabo(pincel or T.corteza(T.rgb(.36, .235, .14)), largo_, abajo, radio, .010, 1.0, nombre, **mas)]
    if puno:
        o, z = _o(mas), largo_ - abajo
        r.append(_mano(nombre + "_pomo", [F.secciones("pomo", [o + Z * (z + q) for q in (-.03, -.028, -.01, .012, .032, .040, .041)], [X] * 7, [Y] * 7, [(radio * q,) * 2 for q in (.9, 1.35, 1.2, 2.0, 1.7, .6, .05)], 10, pincel=puno)], .7, **mas))
    return r


# ---------------------------------------------------------------- lo que va en el hueso del escudo
def tablones(pincel=None, cuantos=2, largo_=1.72, ancho=.155, grueso=.030, atado=None, nombre="tablones", **mas):
    """Tablas para el hombro izquierdo: "tablon" las apoya de plano, con este origen en el hombro, y al esperar las para en el suelo. atado: con qué se pinta la soga que las une, si va.
    Para bambúes o cañas, canas(...). largo_ está atado a movimientos.LARGO_TABLA: con otro, al pararlas se hunden en el suelo o quedan en el aire."""
    mas = {"pesa": "escudo"} | mas
    o, ps = _o(mas), []
    for i in range(cuantos):
        L, w = largo_ * (1 - .07 * i), ancho * (1 - .10 * (i % 2))
        a = np.radians((0, 3.0, -2.5)[i % 3])
        x, z = A(np.cos(a), 0, np.sin(a)), A(-np.sin(a), 0, np.cos(a))
        c = o + A((0, .012, -.010)[i % 3], -grueso * (i + .5) - .0015 * i, (0, .035, -.03)[i % 3])
        q = np.array([-1, -.999, -.5, 0, .5, .999, 1]) * L / 2
        ps.append(F.secciones(f"tabla{i}", [c + z * v for v in q], [x] * 7, [Y] * 7, [(w / 2 * k, grueso / 2 * k) for k in (.02, 1, 1, 1, 1, 1, .02)], 8, 14.0, pincel or tabla()))
    r = [_mano(nombre, ps, 1.0, **{"dens": .8} | mas)]
    if atado:
        g = grueso * cuantos / 2
        sogas = []
        for s in (-1, 1):
            u = np.linspace(0, 4 * np.pi, 44)
            e = (np.abs(np.cos(u)) ** 6 + np.abs(np.sin(u)) ** 6) ** (-1 / 6)
            sogas.append(F.tubo(f"soga{s}", o + np.stack([np.cos(u) * e * (ancho / 2 + .006), np.sin(u) * e * (g + .006) - g, s * largo_ * .27 + u * .0022], 1), .0065, 5, atado, False, Z))
        r.append(_mano(nombre + "_soga", sogas, .5, **{"niveles": 2} | mas))
    return r


def canas(pincel=None, cuantas=4, largo_=1.72, radio=.024, nudos=.27, nombre="canas", **mas):
    """Un haz de bambúes, para chinos, japoneses y mayas: lo mismo que los tablones."""
    mas = {"pesa": "escudo"} | mas
    o, ps = _o(mas), []
    for i in range(cuantas):
        L = largo_ * (1 - .05 * (i % 3))
        z = np.sort(np.r_[-L / 2, L / 2, *[np.arange(-L / 2 + nudos * (.4 + .2 * (i % 3)), L / 2 - .03, nudos) + d for d in (-.010, 0, .010)]])
        r = np.where(np.min(np.abs(z[:, None] - (np.arange(-L / 2 + nudos * (.4 + .2 * (i % 3)), L / 2 - .03, nudos))[None]), 1) < .003, 1.14, 1.0) * radio * (1 - .08 * (i % 2))
        x, y = ((i + .5) - cuantas / 2) * radio * 1.5 - .008, -radio * (1 + 1.1 * (i % 2))
        ps.append(F.tubo(f"cana{i}", o + np.stack([x + .010 * z * (i - 1.5), y + 0 * z, z], 1), r, 7, pincel or T.corteza(T.rgb(.56, .50, .26), hilo=.05), False, (0, 1, 0)))
    return [_mano(nombre, ps, 1.0, **mas)]


def _hoja(nombre, o, an, al, pincel, comba=.026, grueso=.0028, n=13, y0=.016):
    """Una hoja de dos caras, combada, que mira a -Y."""
    x = np.linspace(-an, an, n)
    y = y0 + comba * (1 - (x / an) ** 2)
    f = [np.concatenate([np.stack([x, y, 0 * x + z], 1), np.stack([x[::-1], y[::-1] + grueso, 0 * x + z], 1)]) for z in np.linspace(-al, al, 5)]
    P = o + np.array(f)
    return G._malla(nombre, P, pincel, [q.mean(0) for q in P], True, (False, False), dobladillo=0)


def rollo(pincel=None, pincel_vara=None, alto=.235, ancho=.300, vara=True, nombre="rollo", **mas):
    """El rollo abierto que va leyendo ("rollo"): la hoja combada entre las dos manos, enrollada en las puntas, y las varas. El papiro o el pergamino, con Q.escrito(...); el de listones de bambú, con sentido="columnas" y una raya por listón."""
    mas = {"pesa": "escudo"} | mas
    o, h, a = _o(mas), alto / 2, ancho / 2
    pp = pincel or escrito()
    ps = [_hoja("hoja", o, a, h, pp)]
    for s in (-1, 1):
        ps.append(F.secciones(f"vuelta{s}", [o + A(s * (a + .012), .020, z) for z in (-h - .001, -h, 0, h, h + .001)], [X] * 5, [Y] * 5, [(q, q) for q in (.006, .021, .022, .021, .006)], 9, pincel=T.lana(PAPEL * .93, dobladillo=0, sarga=False, relieve=.3) if pincel is None else pincel))
    r = [_mano(nombre, ps, 1.2, **mas)]
    if vara:
        v = [F.secciones(f"vara{s}{g}", [o + A(s * (a + .012), .020, g * (h + q)) for q in (-.01, .012, .014, .034, .040)], [X] * 5, [Y] * 5, [(q, q) for q in (.0075, .0075, .0145, .0145, .004)], 8, pincel=pincel_vara or cabo_usado(ROBLE)) for s in (-1, 1) for g in (-1, 1)]
        r.append(_mano(nombre + "_varas", v, .5, **{"niveles": 2} | mas))
    return r


def tablilla(pincel_marco=None, pincel_cara=None, alto=.25, ancho=.31, marco=.022, nombre="tablilla", **mas):
    """La tablilla de cera o de arcilla, o el tablero de escribir, en las dos manos ("rollo"). La cara, con Q.escrito(color de la cera, ...)."""
    mas = {"pesa": "escudo"} | mas
    o, h, a = _o(mas) + A(0, .018, 0), alto / 2, ancho / 2 + .018
    caja = F.secciones("marco", [o + Z * q for q in (-h - .001, -h, 0, h, h + .001)], [X] * 5, [Y] * 5, [(a * q, .012 * q) for q in (.02, 1, 1, 1, .02)], 8, 14.0, pincel_marco or tabla(ROBLE, 428))
    cara = _hoja("cara", o - A(0, .0135, 0), a - marco, h - marco, pincel_cara or escrito(T.rgb(.33, .21, .11), T.rgb(.70, .55, .34)), 0.0, y0=0)
    return [_mano(nombre, [caja], 1.0, **mas), _mano(nombre + "_cara", [cara], .7, **{"niveles": 2} | mas)]


def libro(pincel_tapa=None, pincel_hojas=None, alto=.24, ancho=.32, nombre="libro", **mas):
    """El libro abierto en las dos manos ("rollo"): tapas y, encima, las hojas que caen a los costados del lomo."""
    mas = {"pesa": "escudo"} | mas
    o, h, a = _o(mas) + A(0, .030, 0), alto / 2, ancho / 2 + .010
    x = np.linspace(-1, 1, 13)

    def lomo(w, al, y, g):
        f = [np.concatenate([np.stack([x * w, y(x), 0 * x + z], 1), np.stack([x[::-1] * w, y(x[::-1]) + g(x[::-1]), 0 * x + z], 1)]) for z in np.linspace(-al, al, 4)]
        ce = [f[0].mean(0) + (f[0] - f[0].mean(0)) * [.02, .02, 1], *f, f[-1].mean(0) + (f[-1] - f[-1].mean(0)) * [.02, .02, 1]]
        return o + np.array(ce)
    v = lambda q: -.022 * np.abs(q)
    P = lomo(a, h, v, lambda q: .007 + 0 * q)
    H = lomo(a * .94, h * .94, lambda q: v(q) - .004 - .024 * np.sin(np.pi * np.abs(q) ** .55), lambda q: .003 + .024 * np.sin(np.pi * np.abs(q) ** .55))
    return [_mano(nombre, [G._malla("tapas", P, pincel_tapa or tapa_labrada(), [q.mean(0) for q in P], True, (False, False), dobladillo=0)], .8, **mas),
            _mano(nombre + "_hojas", [G._malla("hojas", H, pincel_hojas or escrito(), [q.mean(0) for q in H], True, (False, False), dobladillo=0)], 1.0, **mas)]


def flecha(pincel, largo_=.80, nombre="flecha", **mas):
    """La flecha del oficio que tira con arco ("arco_oficio"): en el hueso de la vaina, porque en el del escudo lleva el tablón, las tenazas o el rollo."""
    import esqueleto as E
    p = G.flecha(pincel, largo_, nombre, **mas)
    p.P = p.P - G._origen("escudo") + E.VAINA * METRO
    p.pesa = "vaina_mango"
    return p


# ================================================================ a la espalda y al cinto
def _hasta_tocar(k, ps, encima_de, separa=.004, desde=.50, hasta=.02):
    """Arrima por atrás lo que ya está en su altura, hasta que toca la ropa."""
    campo = G._con(k, encima_de)
    vs = np.linspace(desde, hasta, 121)
    libre = [min(campo.en(p.P + [0, v, 0])[0].min() for p in ps) > separa for v in vs]
    v = vs[max(0, (libre.index(False) if False in libre else 121) - 1)]
    for p in ps:
        p.P = p.P + [0, v, 0]
    return v


def _sobre_la_ropa(campo, puntos, n=34, separa=.006, vueltas=140):
    """Una correa que pasa por esos puntos apoyada en la ropa: las puntas no se mueven. Devuelve el camino y hacia dónde es afuera."""
    from molde import repartir
    p = repartir(np.asarray(puntos, float), n)
    fijo = p[[0, -1]].copy()
    for _ in range(vueltas):
        d, g = campo.en(p)
        p = p - (np.clip(d - separa, -.02, .004) * .6)[:, None] * g
        p[1:-1] = p[1:-1] * .6 + (p[:-2] + p[2:]) * .2
        p[[0, -1]] = fijo
    d, g = campo.en(p)
    p = p + (np.clip(separa - d, 0, .02))[:, None] * g
    for _ in range(4):
        g[1:-1] = g[1:-1] * .5 + (g[:-2] + g[2:]) * .25
    return p, unidad(g)


def canasto(k, pincel=None, pincel_carga=None, pincel_correa=None, encima_de=(), radio=.165, alto=.37, abajo=.93, fondo=.80, cuadrado=2.3, nombre="canasto", **mas):
    """El canasto del minero, a la espalda, con sus tirantes: tejido (mimbre), y si hay pincel_carga, con piedras que asoman. fondo: ancho de abajo contra el de arriba. cuadrado: 2 redondo, 4 cajón.
    Devuelve el canasto, la carga y los tirantes. Va encima de todo lo del torso (encima_de)."""
    q = ((0, .03), (.002, fondo), (.12, fondo * 1.03), (.4, fondo + (1 - fondo) * .5), (.8, .97), (.955, 1.0), (.965, 1.07), (.995, 1.07), (1.0, .98), (.86, .90), (.80, .02))
    e = np.ones(len(q))
    cu = F.secciones("cuerpo", [A(0, 0, abajo + alto * z) for z, _ in q], [X] * len(q), [Y] * len(q), [(radio * r, radio * r * .78) for _, r in q], 22, cuadrado * e, pincel or mimbre())
    ps = [F.unir(nombre, [cu], **{"pesa": "pecho", "dobladillo": 0, "importa": 1.0, "dens": .75, "niveles": 4} | mas)]
    if pincel_carga:
        rng, pi = np.random.default_rng(3), []
        for i in range(8):
            g, r = i * 2.4, radio * .66 * np.sqrt((i + .3) / 8)
            c = A(np.cos(g) * r, np.sin(g) * r * .76, abajo + alto * (.93 + .06 * (1 - i / 8)))
            u = unidad(rng.normal(size=3))
            v = unidad(np.cross(u, rng.normal(size=3)))
            m = rng.uniform(.046, .066, 3)
            pi.append(F.secciones(f"piedra{i}", [c + u * m[0] * w for w in (-1, -.72, -.1, .55, 1)], [v] * 5, [np.cross(u, v)] * 5, [(m[1] * w, m[2] * w * f) for w, f in zip((.15, .72, 1, .80, .12), rng.uniform(.8, 1.15, 5))], 6, 2.6, pincel_carga))
        ps.append(F.unir(nombre + "_carga", pi, **{"pesa": "pecho", "dobladillo": 0, "importa": .9, "niveles": 4}))
    y = _hasta_tocar(k, ps, encima_de)
    campo, ti = G._con(k, encima_de), []
    for s in (-1, 1):
        borde = y - radio * .74
        c, g = _sobre_la_ropa(campo, [(s * .085, borde, abajo + alto * .90), (s * .100, .05, 1.47), (s * .112, -.04, 1.475), (s * .125, -.13, 1.36), (s * .150, -.12, 1.22), (s * .185, -.01, 1.13), (s * .150, .10, 1.06), (s * .100, y - radio * .60, abajo + .06)])
        ti.append(F.cinta(f"tirante{s}", c, g, .034, .0050, pincel_correa or T.correa(T.rgb(.30, .19, .11)), bombeo=.2))
    ps.append(F.unir(nombre + "_tirantes", ti, **{"suaviza": 3, "dobladillo": 0, "importa": .9, "niveles": 2}))
    return ps


def rollos_a_la_espalda(k, pincel=None, pincel_punta=None, pincel_correa=None, encima_de=(), cuantos=3, largo_=.46, radio=.030, z=1.24, inclina=24, nombre="rollos", **mas):
    """Un haz de rollos cerrados, cruzado a la espalda y atado con dos correas. pincel_punta: la cinta de cada uno ("reino" se ve de atrás)."""
    a = np.radians(inclina)
    e, x = A(np.sin(a), 0, np.cos(a)), A(np.cos(a), 0, -np.sin(a))
    pa, ci = [], []
    for i in range(cuantos):
        c = x * (i - (cuantos - 1) / 2) * radio * 1.9 + Y * (radio * .55 * (i % 2)) + Z * z + e * (.0, .045, -.02)[i % 3]
        h = largo_ / 2 * (1 - .06 * (i % 2))
        pa.append(F.secciones(f"rollo{i}", [c + e * q for q in (-h - .001, -h, -h + .01, h - .01, h, h - .004)], [x] * 6, [Y] * 6, [(radio * q,) * 2 for q in (.3, .90, 1, 1, .90, .25)], 10, pincel=pincel or T.lana(PAPEL, dobladillo=0, sarga=False, relieve=.3)))
        ci.append(F.secciones(f"cinta{i}", [c + e * (h * .48 + q) for q in (-.026, -.024, .024, .026)], [x] * 4, [Y] * 4, [(radio * q,) * 2 for q in (.98, 1.16, 1.16, .98)], 10, pincel=pincel_punta or T.lana("reino", dobladillo=0)))
    w = cuantos * radio * .98
    co = [F.secciones(f"correa{s}", [Z * z + Y * radio * .27 + e * (largo_ * (.08 if s > 0 else -.30) + q) for q in (-.014, -.012, .012, .014)], [x] * 4, [Y] * 4, [(w + q, radio * 1.32 + q) for q in (-.002, .004, .004, -.002)], 16, 3.0, pincel_correa or T.correa()) for s in (-1, 1)]
    ps = [F.unir(nombre, pa, **{"pesa": "pecho", "dobladillo": 0, "importa": .9} | mas), F.unir(nombre + "_cintas", ci, **{"pesa": "pecho", "dobladillo": 0, "importa": .6, "niveles": 2}), F.unir(nombre + "_correas", co, **{"pesa": "pecho", "dobladillo": 0, "importa": .5, "niveles": 2})]
    _hasta_tocar(k, ps, encima_de, .002)
    return ps


def colgada(ps, aro, d, grados, escala=.8, sale=.018, baja=.0, desde=None, ladea=8, de_canto=False, nombre="colgada", **mas):
    """Cualquier herramienta de mano (la lista que devuelve su función), colgada del cinto cabeza arriba y con el cabo para abajo. desde: a qué altura del cabo la agarra el cinto (la cabeza, si no se dice).
    de_canto: con la cabeza de perfil, para que no sobresalga."""
    o = G._origen("espada")
    p, af, l = F.en_el_aro(aro, d, grados, sale, -baja)
    top = max(q.P[:, 2].max() for q in ps) - o[2]
    z0 = (top - .10) if desde is None else desde
    a = np.radians(ladea)
    ez = unidad(Z * np.cos(a) + l * np.sin(a))
    ex, ey = (af, l) if de_canto else (l, -af)
    ex = unidad(ex - ez * np.dot(ex, ez))
    ey = np.cross(ez, ex)
    r = []
    for i, q in enumerate(ps):
        v = (q.P - o - Z * z0) * escala
        q.P = p + v[:, :1] * ex + v[:, 1:2] * ey + v[:, 2:] * ez
        q.pesa, q.entera, q.nombre, q.niveles = "ropa", True, f"{nombre}_{i}", 2
        q.__dict__.update(mas)
        r.append(q)
    return r


def _cinceles(aro, d, grados, cuero, madera, hierro, cuantos=3, nombre="cinceles"):
    p, af, l = F.en_el_aro(aro, d, grados, .004)
    fu = F.secciones("funda", [p + af * .014 - Z * z for z in (-.012, -.010, .03, .10, .150, .152)], [l] * 6, [af] * 6, [(w, g) for w, g in ((.050, .012), (.054, .016), (.054, .016), (.047, .014), (.036, .008), (.004, .002))], 12, 3.4, cuero)
    he = []
    for i in range(cuantos):
        c = p + af * .014 + l * (i - (cuantos - 1) / 2) * .034
        h = .070 + .020 * (i % 2)
        he.append(F.secciones(f"mango{i}", [c + Z * z for z in (.0, .012, .03, h - .008, h, h + .001)], [l] * 6, [af] * 6, [(q, q) for q in (.006, .0075, .0115, .0125, .0100, .001)], 7, pincel=madera if i % 2 == 0 else hierro))
    return [F.unir(nombre, [fu], entera=True, dobladillo=0), F.unir(nombre + "_mangos", he, entera=True, dobladillo=0, niveles=2, importa=.8)]


def _ovillo(aro, d, grados, pincel, radio=.060, nombre="soga"):
    p, af, l = F.en_el_aro(aro, d, grados, .020, -radio - .012)
    ps = []
    for i in range(3):
        th = np.linspace(0, 2 * np.pi, 22, endpoint=False)
        r = radio * (1 - .10 * i)
        ps.append(F.tubo(f"vuelta{i}", p + af * (.006 * i) + np.cos(th)[:, None] * l * r * .80 + (np.sin(th) * r * 1.15)[:, None] * Z, .0088, 6, pincel, True, af))
    return F.unir(nombre, ps, entera=True, dobladillo=0, niveles=2, importa=.8)


def cinto_de_herramientas(aro, d, cuero=None, madera=None, hierro=None, soga=None, cuelga="azuela", lado=262, cinceles=222, ovillo=52, campo=None, bolsa=136):
    """Lo que cuelga del cinto del constructor: una funda con tres cinceles adelante a la izquierda, una herramienta en la cadera izquierda ("azuela", "serrucho", "martillo" o None), un rollo de soga atrás
    y una bolsa de clavos adelante a la derecha. Los números son los grados del aro (0 atrás, 90 su derecha, 180 adelante); None saca esa pieza."""
    cu = cuero or T.cuero(T.rgb(.30, .185, .11), dobladillo=.008)
    ma, hi = madera or cabo_usado(), hierro or hierro_usado()
    r = []
    if cinceles is not None:
        r += _cinceles(aro, d, cinceles, cu, ma, hi)
    if cuelga:
        r += colgada({"azuela": azuela, "serrucho": serrucho, "martillo": martillo}[cuelga](ma, hi), aro, d, lado, .82, .022, ladea=-6, nombre=cuelga, **({} if cuelga != "serrucho" else {"niveles": 3}))
    if ovillo is not None:
        r.append(_ovillo(aro, d, ovillo, soga or T.soga(T.rgb(.55, .44, .28), aro=.010, vuelta=.020, brillo=.2)))
    if bolsa is not None:
        r.append(G.bolsa(campo, aro, d, cu, bolsa, .100, .115, .046, nombre="bolsa_de_clavos"))
    return r


def libro_al_cinto(aro, d, grados=100, pincel_tapa=None, pincel_hojas=None, alto=.165, ancho=.120, grueso=.046, nombre="libro_chico", **mas):
    """El libro cerrado que cuelga del cinto por una correa."""
    p, af, l = F.en_el_aro(aro, d, grados, .010 + grueso / 2, -.045)
    c = lambda z: p - Z * z
    ta = F.secciones("tapa", [c(z) for z in (-.001, 0, alto / 2, alto, alto + .001)], [l] * 5, [af] * 5, [(ancho / 2 * q, grueso / 2 * q) for q in (.02, 1, 1, 1, .02)], 12, 9.0, pincel_tapa or tapa_labrada())
    ho = F.secciones("hojas", [c(z) + l * .006 for z in (-.004, -.003, alto / 2, alto + .003, alto + .004)], [l] * 5, [af] * 5, [(ancho / 2 * q, grueso * .36 * q) for q in (.02, 1, 1, 1, .02)], 12, 9.0, pincel_hojas or T.lana(PAPEL, dobladillo=0, sarga=False))
    co = F.cinta("correa", np.array([p + Z * .055 - af * (grueso / 2 - .002), p + Z * .03 - af * (grueso / 2 - .006), p + Z * .004, p - Z * .01]), af, .020, .003, T.correa())
    return [F.unir(nombre, [ta, co], **{"entera": True, "dobladillo": 0} | mas), F.unir(nombre + "_hojas", [ho], entera=True, dobladillo=0, niveles=1, importa=.5)]


def astrolabio(aro, d, grados=214, pincel=None, radio=.062, baja=.075, nombre="astrolabio", **mas):
    """El disco de bronce de los que miran el cielo, con su aro, su regla y su corona; colgado del cinto por un cordón. Con otro pincel sirve de brújula o de espejo de obsidiana."""
    p, af, l = F.en_el_aro(aro, d, grados, .026, -baja - radio)
    pi = pincel or T.bronce(T.rgb(.70, .51, .20), canto=.004)
    di = F.secciones("disco", [p + af * q for q in (-.0065, -.006, .004, .0045, .0025, .002)], [l] * 6, [Z] * 6, [(radio * q,) * 2 for q in (.1, 1, 1, .86, .84, .02)], 22, pincel=pi)
    re = F.cinta("regla", np.array([p + af * .0045 + (l * .80 + Z * .60) * q * radio * .90 for q in (-1, -.3, .3, 1)]), af, .011, .0035, pi)
    an = F.tubo("anillo", np.array([p + Z * (radio + .013) + (l * np.cos(q) + Z * np.sin(q)) * .013 for q in np.linspace(0, 2 * np.pi, 10, endpoint=False)]), .0032, 5, pi, True, af)
    co = F.cinta("cordon", np.array([p + Z * (radio + .024), p + Z * (radio + .05) - af * .008, p + Z * (radio + baja) - af * .012]), af, .010, .004, T.correa())
    return F.unir(nombre, [di, re, an, co], **{"entera": True, "dobladillo": 0, "importa": 1.3} | mas)


def compas(aro, d, grados=150, pincel=None, largo_=.20, abre=.030, nombre="compas", **mas):
    """El compás de puntas, colgado del cinto."""
    p, af, l = F.en_el_aro(aro, d, grados, .016, -.012)
    pi = pincel or T.bronce(T.rgb(.66, .50, .22), canto=.002)
    ps = [F.secciones(f"pata{s}", [p + l * s * (.003 + abre * q) - Z * largo_ * q for q in (0, .1, .5, .9, 1)], [l] * 5, [af] * 5, [(w, w * .8) for w in (.0085, .0080, .0062, .0040, .0008)], 6, 3.0, pi) for s in (-1, 1)]
    ps.append(F.secciones("cabeza", [p + af * q for q in (-.009, -.008, .008, .009)], [l] * 4, [Z] * 4, [(q, q) for q in (.003, .0145, .0145, .003)], 10, pincel=pi))
    return F.unir(nombre, ps, **{"entera": True, "dobladillo": 0, "niveles": 2} | mas)


def estuche(aro, d, grados=118, pincel=None, largo_=.19, radio=.022, nombre="estuche", **mas):
    """El plumier o tubo de pinceles, colgado del cinto."""
    p, af, l = F.en_el_aro(aro, d, grados, radio + .006, -.01)
    e = unidad(-Z + l * .15)
    return F.unir(nombre, [F.secciones("tubo", [p + e * largo_ * q for q in (0, .005, .20, .205, .235, .24, .97, 1.0)], [l] * 8, [af] * 8, [(radio * q,) * 2 for q in (.1, 1.0, 1.0, 1.14, 1.14, 1.0, 1.0, .1)], 10, pincel=pincel or T.cuero(T.rgb(.27, .12, .08)))], **{"entera": True, "dobladillo": 0, "niveles": 2} | mas)


def morral(k, sobre, encima_de=(), pincel=None, pincel_correa=None, hombro="i", ancho=.20, alto=.21, fondo=.075, z=1.02, nombre="morral", **mas):
    """La bolsa grande que cruza de un hombro a la otra cadera. sobre: la túnica. Devuelve la correa y la bolsa."""
    co = G.tahali(k, sobre, pincel_correa or T.correa(T.rgb(.30, .19, .11)), hombro, z_cadera=z + .02, ancho=.032, nombre=nombre + "_correa")
    aro, d = F.rodear(G._con(k, [sobre, *encima_de]), z, 96, separa=.004)
    return [co, G.bolsa(None, aro, d, pincel or T.cuero(T.rgb(.42, .28, .17), dobladillo=.010), 82 if hombro == "i" else 278, ancho, alto, fondo, nombre=nombre, **mas)]


# ================================================================ delantales
def delantal(k, pincel=None, sobre=(), peto=.275, arriba=1.335, cintura=1.045, ancho=.46, abajo=.50, ruedo=.56, pincel_tira=None, peso=1.0, dobla=3.5e-4, cede=.004, separa=.013, paso=.0125, nombre="delantal", **mas):
    """El delantal de cuero del herrero, con peto y una tira al cuello. peto: ancho arriba; arriba: hasta dónde sube (y del cinto para abajo: ancho en la cintura, abajo en el ruedo).
    Devuelve el delantal y la tira. Encima va el cinto (F.cincha), contra `[*sobre, delantal]`. La espalda queda libre: ahí se ve el color del reino.
    A la túnica de abajo, `cruza=.12`, que es lo que lleva el delantal: si se abren distinto al andar, asoma por el medio."""
    campo = G._con(k, sobre)
    zs = np.arange(ruedo - .06, arriba + .05, .035)
    an = np.radians(np.linspace(-84, 84, 85))
    u = np.stack([np.sin(an), -np.cos(an), 0 * an], 1)
    R = []
    for z in zs:                                                     # a cuánto está la ropa, mirando de adentro para afuera por adelante
        r = np.full(len(an), .46)
        for _ in range(90):
            q, _g = campo.en(u * r[:, None] + [0, 0, z])
            r = np.maximum(r - np.clip((q - separa - .004) * .7, 0, .03), .06)
        R.append(r)
    R = np.array(R)
    for j in range(len(zs) - 2, -1, -1):                             # entre las piernas no hay nada que lo frene: abajo de la cadera cae derecho
        if zs[j] < .93:
            R[j] = np.maximum(R[j], R[j + 1] * .995)
    for _ in range(8):
        R[:, 1:-1] = np.maximum(R[:, 1:-1], (R[:, :-2] + R[:, 2:]) / 2)
        R[1:-1] = np.maximum(R[1:-1], (R[:-2] + R[2:]) / 2)

    def poner(st):
        r = []
        for s, t in st:
            i = np.clip((t - zs[0]) / (zs[1] - zs[0]), 0, len(zs) - 1.001)
            j = int(i)
            f = R[j] * (1 - i + j) + R[j + 1] * (i - j)
            p = u * f[:, None]
            c = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
            c -= c[len(c) // 2]
            r.append([np.interp(s, c, p[:, 0]), np.interp(s, c, p[:, 1]), t])
        return np.array(r)
    w, a, b = peto / 2, ancho / 2, abajo / 2
    x = np.linspace(-1, 1, 11)
    lados = {"abajo": np.stack([x * b, ruedo + .020 * x ** 2 + .003 * np.sin(x * 9)], 1), "arriba": np.stack([-x * w, arriba - .010 * (1 - x ** 2)], 1)}
    curva = A((b, 0), (a, cintura - .10), (a, cintura + .015), (w + (a - w) * .36, cintura + .085), (w, cintura + .17), (w, arriba))
    curva[0], curva[-1] = lados["abajo"][-1], lados["arriba"][0]
    lados["der"], lados["izq"] = curva, curva[::-1] * [-1, 1]
    lados["izq"][0], lados["izq"][-1] = lados["arriba"][-1], lados["abajo"][0]
    p = Prenda(nombre, [Pano("delantal", lados, ["abajo", "der", "arriba", "izq"], poner)], (), pincel or cuero_de_fragua(), **{"pesa": "falda", "cruza": .12, "grueso": .005, "dobladillo": .010, "importa": 1.1} | mas).cortar(paso)
    p.caer(k, sobre, fija=(p.st[:, 1] > arriba - .016) * 1.0, aprieta=[(np.abs(p.st[:, 1] - cintura) < .012, cintura, .016, .2, .8)], segundos=1.4, peso=peso, dobla=dobla, cede=cede, separa=separa)
    p.P = p.P + unidad(p.P * [1, 1, 0]) * (.007 * suave(1.03, .90, p.P[:, 2]))[:, None]
    esq = [p.P[np.hypot(p.st[:, 0] - s * (w - .012), p.st[:, 1] - arriba + .014).argmin()] for s in (-1, 1)]
    ce = k.J["cuello"]
    c, g = _sobre_la_ropa(campo, [esq[0], (-.105, -.09, 1.435), (-.090, .0, 1.480), (-.055, ce[1] + .075, 1.485), (0, ce[1] + .100, 1.480), (.055, ce[1] + .075, 1.485), (.090, .0, 1.480), (.105, -.09, 1.435), esq[1]], 44)
    return [p, F.cinta(nombre + "_tira", c, g, .026, .0045, pincel_tira or T.correa(T.rgb(.24, .15, .09)), suaviza=3, niveles=2, importa=.7)]


def mandil(k, pincel=None, sobre=(), arriba=1.055, ancho=.44, abajo=.50, ruedo=.62, peso=.30, dobla=9e-6, encima=.008, nombre="mandil", **mas):
    """El mandil de tela, de la cintura para abajo. De cuero: peso=1, dobla=3.5e-4 y Q.cuero_de_fragua(). grados=0 lo pone atrás: el cuero que llevaban los mineros para sentarse."""
    return G.colgante(k, pincel or T.lana(T.LINO, dobladillo=.012, barro=.2), **{"ancho": ancho, "arriba": arriba, "largo_": arriba - ruedo, "abajo": abajo, "encima_de": sobre, "nombre": nombre, "peso": peso, "dobla": dobla, "cruza": .12} | mas)
