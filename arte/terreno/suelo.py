# Texturas de suelo en mosaico: pasto, seco, tierra, playa, roca. Cada una cubre 4 x 4 celdas. Y risco, la piedra partida
# del acantilado y los peñascos, que va aparte (la lee roca.gdshader proyectada desde los tres lados).
# Uso: blender --background -t 4 --python suelo.py -- NOMBRE [resolución]
# Salida: NOMBRE_color.png (color, altura en alfa) y NOMBRE_normal.png (normal xy, oclusión en azul).
# 7k-moderno, GPL-3.0-or-later
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cocina import *

LADO = 4.0


def campo(v, x, y):
    """Lee un campo en mosaico en coordenadas del mundo (y hacia arriba)."""
    n = v.shape[0]
    return muestrear(v, (x / LADO + .5) * n - .5, (.5 - y / LADO) * n - .5)


def de_matas(r, matas, por_mata, radio, largo, ancho, caida, paletas, pesos, brillo=.16, abre=.55):
    """Pasto que nace en matas: las hojas salen del medio de cada una y se abren. Desde arriba se ven rosetas que se pisan, con
    huecos oscuros entre una y otra; hojas repartidas parejo son un ruido fino. matas: (x, y, i) de enmosaicar()."""
    x, y, i = matas; n = int(i.max()) + 1; m = por_mata
    talla = r.lognormal(0, .28, n); tono = r.normal(1, brillo, n)[:, None]; clase = r.choice(len(paletas), n, p=pesos)
    a, d = r.uniform(0, 6.283, (n, m)), np.sqrt(r.random((n, m))) * radio * talla[:, None]
    lg = largo * r.lognormal(0, .28, (n, m)) * talla[:, None]; an = ancho * r.uniform(.7, 1.3, (n, m))
    ru = a + r.normal(0, abre, (n, m)); ca = np.clip(caida + .45 * (d / radio - .55) + r.normal(0, .12, (n, m)), .12, 1.)
    base, punta = (np.array([color(p[k]) for p in paletas])[clase][:, None] * tono[:, None] * r.normal(1, .10, (n, m, 1)) for k in (0, 1))
    j = np.repeat(i, m); q = np.tile(np.arange(m), len(i))
    return (np.repeat(x, m) + np.cos(a[j, q]) * d[j, q] * .6, np.repeat(y, m) + np.sin(a[j, q]) * d[j, q] * .6, lg[j, q], an[j, q], ru[j, q], ca[j, q],
            np.clip(base[j, q], .001, 1), np.clip(punta[j, q], .001, 1))


def pasto(r, res):
    """Prado pastado: matas cortas y tupidas, tréboles, y la tierra húmeda que asoma en el fondo."""
    n = 1024
    z = .05 * ruido(n, 6, 101, 4) + .02 * ruido(n, 40, 109, 3)
    tierra_c = mezclar(color("#241d12"), color("#3d3220"), normalizar(ruido(n, 30, 110, 4))[..., None])
    musgo = mezclar(color("#1f2a10"), color("#38481b"), normalizar(ruido(n, 60, 111, 3))[..., None])
    p = [piso(z, mezclar(tierra_c, musgo, suave(-.3, .2, ruido(n, 9, 112, 4))[..., None] * .9), LADO)]
    pal = [("#2c4517", "#5f7f31"), ("#35501c", "#77903d"), ("#243c14", "#4d6e2a"), ("#4a5424", "#8c914c")]
    zona = ruido(n, 7, 103, 3)
    for cant, por, radio, largo, ancho, caida, sube in ((2600, 26, .055, .075, .012, .72, 0.), (1250, 46, .075, .135, .0145, .52, .015)):
        x, y, i = enmosaicar(r, cant, LADO, .25)
        s = r.random(cant)[i] < .62 + .8 * campo(zona, x, y); x, y, i = x[s], y[s], i[s]
        x, y, lg, an, ru, ca, b, q = de_matas(r, (x, y, i), por, radio, largo, ancho, caida, pal, [.38, .30, .22, .10])
        p.append(briznas(r, x, y, campo(z, x, y) - .012 + sube, lg, an, ru, ca, b * .55, q))
    cant = 2600                                                # trébol y llantén, en manchones
    x, y, i = enmosaicar(r, cant, LADO, .1)
    s = campo(ruido(n, 9, 105, 3), x, y) > .16
    x, y, i = x[s], y[s], i[s]
    giro, tono, alto = r.uniform(0, 6.283, cant), r.uniform(.7, 1.2, cant), r.random(cant)
    for h in range(3):
        c = color("#587d3b") * tono[i][:, None]
        p.append(briznas(r, x, y, campo(z, x, y) + .045 + .03 * alto[i], np.full(len(x), .042), np.full(len(x), .038), giro[i] + h * 2.09, np.full(len(x), .93), c * .7, c))
    return p, dict(alcance=.16, oscuro=.80, plano=.70)


def seco(r, res):
    """Prado sin segar, de fines del verano: matas altas y flojas de pasto maduro. Cada una se abre para su lado, apenas volcada por el
    viento, y no hay ningún rumbo que dure más que una mata: peinado en remolinos, de lejos parecía pelo."""
    n = 1024
    z = .05 * ruido(n, 6, 102, 4) + .02 * ruido(n, 40, 109, 3)
    p = [piso(z, mezclar(color("#33291a"), color("#4c4126"), normalizar(ruido(n, 30, 110, 4))[..., None]), LADO)]
    verdes = [("#3b451d", "#78803e"), ("#454a22", "#8a8a48")]
    maduros = [("#554d25", "#968a4e"), ("#5f5429", "#a8965a"), ("#4a4d23", "#848345"), ("#665832", "#b39c66")]
    for cant, por, radio, largo, ancho, caida, sube, pal, pesos in ((2300, 24, .060, .085, .012, .70, 0., verdes, [.6, .4]),
                                                                    (1500, 40, .078, .150, .0135, .56, .015, maduros, [.34, .27, .25, .14])):
        x, y, i = enmosaicar(r, cant, LADO, .25)
        x, y, lg, an, ru, ca, b, q = de_matas(r, (x, y, i), por, radio, largo, ancho, caida, pal, pesos, .12, .70)
        ru = np.arctan2(np.sin(ru) - .30, np.cos(ru) + .53)                        # el viento del juego ("viento", en project.godot)
        p.append(briznas(r, x, y, campo(z, x, y) - .010 + sube, lg, an, ru, ca, b * .55, q))
    return p, dict(alcance=.16, oscuro=.74, plano=.70)


def pisadas(z, r, cant, largo, ancho, hondo, cascos=False):
    """Hunde huellas en un relieve en mosaico: rastros de pasos, un pie y el otro. Con cascos, la uña partida de una vaca."""
    n = z.shape[0]; k = n / LADO; z = z.copy(); m = int(largo * k * 1.6)
    J, I = np.meshgrid(np.arange(-m, m + 1), np.arange(-m, m + 1))
    for _ in range(cant):
        x, y, a = r.uniform(0, n), r.uniform(0, n), r.uniform(0, 6.283)
        for paso in range(r.integers(4, 9)):
            a += r.normal(0, .16); x += np.cos(a) * .30 * k; y += np.sin(a) * .30 * k
            lado = (paso % 2 - .5) * .13 * k; cx, cy, g = x - np.sin(a) * lado, y + np.cos(a) * lado, a + r.normal(0, .15)
            u, v = (J * np.cos(g) + I * np.sin(g)) / (largo * k * .5), (-J * np.sin(g) + I * np.cos(g)) / (ancho * k * .5)
            if cascos:
                v = np.abs(v) - .52; v = v / .46; e = np.hypot(u + .25 * v * v, v)
            else:                                              # suela: talón y planta, con la cintura del pie en el medio
                e = (np.abs(u) ** 2.6 + np.abs(v / (.80 + .20 * np.cos(4.4 * u + .4))) ** 2.6) ** (1 / 2.6)
            h = hondo * r.uniform(.25, 1.) * (-(1 - suave(.50, 1.12, e)) + .38 * np.exp(-((e - 1.28) / .26) ** 2))
            ii, jj = (I + int(cy)) % n, (J + int(cx)) % n
            z[ii, jj] = z[ii, jj] + h
    return z


def terrones(r, z, cuantos, zona, corte):
    """Barro desmenuzado: pelotones del mismo color que el suelo, medio hundidos, que hacen su propia sombra."""
    p = []
    for cant, lo, hi in cuantos:
        x, y, i = enmosaicar(r, cant, LADO, .06)
        s = campo(zona, x, y) + r.normal(0, .12, cant)[i] > corte; x, y, i = x[s], y[s], i[s]
        rad = np.exp(r.uniform(np.log(lo), np.log(hi), cant))[i]
        t = np.array([color(h) for h in ("#5b4731", "#6b553b", "#4a3927", "#7a6347")])[r.integers(0, 4, cant)[i]] * r.uniform(.80, 1.12, cant)[i][:, None]
        # misma forma para el original y su copia: el azar se fija por índice
        p.append(guijarros(azar_por(i, 5 + cant), x, y, campo(z, x, y) - rad * .10, rad, t, 1 if hi < .02 else 2, (.45, .85), .34, 6))
    return p


def tierra(r, res):
    """Tierra pisada después de la lluvia: barro desmenuzado, oscuro en los huecos, con huellas de zapato y de casco, pasto aplastado y paja."""
    n = 1024
    z = .055 * ruido(n, 6, 123, 5, .6) + .020 * ruido(n, 26, 129, 5, .65) + .007 * ruido(n, 110, 130, 3)
    z = pisadas(z, r, 14, .130, .055, .015); z = pisadas(z, r, 5, .095, .090, .015, True)
    chico, medio = z - desenfocar(z, 5), z - desenfocar(z, 22)
    c = mezclar(color("#4b3a28"), color("#735b3f"), normalizar(ruido(n, 6, 126, 5, .55))[..., None])
    c = mezclar(c, color("#8a7250"), (suave(.10, .7, ruido(n, 5, 127, 5, .6)) * .50)[..., None])
    c = mezclar(c, color("#2b2116"), (suave(.002, -.024, medio) * .72)[..., None])      # en lo hondo queda humedad: más oscuro
    c = mezclar(c, color("#927a58"), (suave(.004, .022, medio) * .30)[..., None])       # y lo alto se seca primero
    c *= (1 + 16. * np.clip(chico, -.022, .018))[..., None] * (1 + .07 * azar(133).normal(size=(n, n)))[..., None]
    p = [piso(z, np.clip(c, .01, 1), LADO, 1024 if res > 512 else 512)]
    p += terrones(r, z, ((7000, .006, .013), (2600, .012, .024), (420, .022, .042)), ruido(n, 5, 131, 4), -.05)
    for cant, lo, hi in ((260, .006, .013), (26, .016, .030)):
        x, y, i = enmosaicar(r, cant, LADO, .06)
        rad = np.exp(r.uniform(np.log(lo), np.log(hi), cant))[i]
        t = np.array([color(h) for h in ("#756a57", "#81765f", "#5b4e3d")])[r.integers(0, 3, cant)[i]] * r.uniform(.7, 1.0, cant)[i][:, None]
        p.append(guijarros(azar_por(i, 5 + cant), x, y, campo(z, x, y) - rad * .30, rad, t, 2))
    verde = ruido(n, 6, 132, 4)                                 # matas pisoteadas, pegadas al barro
    x, y, i = enmosaicar(r, 420, LADO, .25)
    s = campo(verde, x, y) > .12; x, y, i = x[s], y[s], i[s]
    x, y, lg, an, ru, ca, b, q = de_matas(r, (x, y, i), 22, .06, .085, .011, .86, [("#39431c", "#6c7836"), ("#544c25", "#93834c")], [.6, .4])
    p.append(briznas(r, x, y, campo(z, x, y) + .001, lg, an, ru, ca, b * .7, q * .85))
    cant = 1900                                                 # paja suelta
    x, y, i = enmosaicar(r, cant, LADO, .25)
    s = campo(ruido(n, 5, 128, 3), x, y) > -.02
    x, y, i = x[s], y[s], i[s]
    c1 = np.array([color(h) for h in ("#a08a57", "#84713f", "#55602c", "#6a5531")])[r.integers(0, 4, cant)[i]] * r.uniform(.6, 1.0, cant)[i][:, None]
    p.append(briznas(r, x, y, campo(z, x, y) + .004, .10 * r.lognormal(0, .35, cant)[i], .009 * r.uniform(.6, 1.3, cant)[i], r.uniform(0, 6.28, cant)[i], np.full(len(x), .985), c1 * .8, c1))
    return p, dict(alcance=.10, oscuro=.74, plano=1.)


class azar_por:
    """Generador que da el mismo valor a las copias de un mismo objeto (índice i)."""
    def __init__(s, i, semilla):
        s.i, s.n, s.r = i, int(i.max()) + 1, azar(semilla)

    def _f(s, f, tam):
        tam = (tam,) if np.isscalar(tam) else tuple(tam)
        return f((s.n,) + tam[1:])[s.i]

    def uniform(s, a, b, tam): return s._f(lambda t: s.r.uniform(a, b, t), tam)
    def normal(s, size=None): return s._f(lambda t: s.r.normal(size=t), size)


def playa(r, res):
    """La orilla de un río o una laguna: barro y arena oscura con las ondas que dejó el agua, algo de pedregullo, ramitas y juncos podridos."""
    n = 1024
    I, J = np.meshgrid(np.arange(n), np.arange(n)); dx, dy = ruido(n, 4, 151, 4) * 70, ruido(n, 4, 152, 4) * 70
    ondas = np.sin((I + dx) * 2 * np.pi * 26 / n + (J + dy) * 2 * np.pi * 9 / n) * suave(-.15, .45, ruido(n, 4, 153, 3))
    z = .045 * ruido(n, 4, 141, 4) + .014 * ruido(n, 24, 142, 5, .65) + .006 * ondas
    chico, medio = z - desenfocar(z, 6), z - desenfocar(z, 24)
    c = mezclar(color("#655539"), color("#95825f"), normalizar(ruido(n, 5, 144, 6, .6))[..., None])
    c = mezclar(c, color("#3f3626"), (suave(.05, .6, ruido(n, 6, 148, 5, .6)) * .55)[..., None])
    c = mezclar(c, color("#372e20"), (suave(.0, -.022, medio) * .55)[..., None])
    c *= (1 + .07 * azar(145).normal(size=(n, n)) + 13. * np.clip(chico, -.02, .02))[..., None]
    p = [piso(z, np.clip(c, 0, 1), LADO, 1024 if res > 512 else 512)]
    p += terrones(r, z, ((3000, .006, .013), (900, .012, .026)), ruido(n, 5, 147, 4), .05)
    zona = ruido(n, 4, 146, 4)
    for cant, lo, hi, u in ((3600, .006, .013, .10), (1100, .013, .028, .22), (150, .028, .055, .30)):
        x, y, i = enmosaicar(r, cant, LADO, .08)
        s = campo(zona, x, y) + r.normal(0, .10, cant)[i] > u
        x, y, i = x[s], y[s], i[s]
        rad = np.exp(r.uniform(np.log(lo), np.log(hi), cant))[i]
        t = np.array([color(h) for h in ("#6b6351", "#7d745f", "#575145", "#877b65", "#71603f", "#4c4839")])[r.integers(0, 6, cant)[i]] * r.uniform(.8, 1.05, cant)[i][:, None]
        p.append(guijarros(azar_por(i, 6 + cant), x, y, campo(z, x, y) - rad * .15, rad, t, 1 if hi < .02 else 2, (.4, .7), .1))
    cant = 1500                                                 # restos que dejó el agua, en montones
    x, y, i = enmosaicar(r, cant, LADO, .3)
    s = campo(ruido(n, 7, 149, 4), x, y) > .10; x, y, i = x[s], y[s], i[s]
    c1 = np.array([color(h) for h in ("#6a5838", "#8a7a4e", "#54472f", "#4c5128")])[r.integers(0, 4, cant)[i]]
    p.append(briznas(r, x, y, campo(z, x, y) + .006, .13 * r.lognormal(0, .4, cant)[i], .010 * r.uniform(.6, 1.4, cant)[i], r.uniform(0, 6.28, cant)[i], np.full(len(x), .98), c1 * .8, c1))
    return p, dict(alcance=.11, oscuro=.78, plano=1.)


CALIZA = ("#a09681", "#cbc1a9", "#a98f63", "#85857a", "#d6d4bf")            # fondo, claro, óxido, gris, liquen
CALIZA_PARTIDA = ("#8f8674", "#bdb39c", "#a08a62", "#74746c", "#c9c6b2")


def roca(res, tonos=CALIZA):
    """Superficie continua de caliza: estratos finos, fisuras y picaduras. Los bloques los pone la geometría."""
    n = 1024
    dx, dy = ruido(n, 5, 161, 5) * 60, ruido(n, 5, 162, 5) * 60
    I, J = np.meshgrid(np.arange(n), np.arange(n))
    T = lambda v, k=1.: muestrear(v, I + dx * k, J + dy * k)
    estratos = T(ruido(n, (2, 22), 163, 5, .6), .7)
    golpes = T(np.abs(ruido(n, 9, 164, 4)))                                    # facetas de rotura
    fis = np.minimum(np.abs(T(ruido(n, (4, 6), 165, 2), .9)), np.abs(T(ruido(n, (7, 5), 166, 2), .9)) * 1.3)
    fisura = .55 * (1 - suave(.0, .022, fis)) * suave(.0, .4, ruido(n, 4, 167, 3))
    d1, _, idp = voronoi(n, 70, 168); hoyo = (1 - suave(.10, .42, d1)) * (idp > .72) * suave(-.1, .4, ruido(n, 6, 169, 3))
    fino = ruido(n, 48, 170, 4, .65)
    z = .36 * estratos + .55 * golpes + .10 * fino - .45 * fisura - .16 * hoyo
    z = normalizar(desenfocar(z, .6)); medio = z - desenfocar(z, 24); chico = z - desenfocar(z, 5)
    k = mezclar(color(tonos[0]), color(tonos[1]), normalizar(T(ruido(n, 3, 171, 5)))[..., None])
    k = mezclar(k, color(tonos[2]), (suave(.10, .65, T(ruido(n, (3, 9), 172, 5))) * .42)[..., None])
    k = mezclar(k, color(tonos[3]), (suave(.05, .6, ruido(n, 7, 173, 5)) * .45)[..., None])
    k = mezclar(k, color(tonos[4]), (suave(.36, .50, ruido(n, 20, 174, 4)) * suave(-.1, .5, ruido(n, 4, 175, 3)) * .45)[..., None])
    ao = np.clip(1 + 1.9 * np.minimum(medio, 0) + 3.5 * np.minimum(chico, 0) - .35 * fisura, .25, 1)
    k = k * (np.clip(1 + 1.1 * chico + .55 * medio, .6, 1.3) * mezclar(.45, 1, ao))[..., None]
    p = n // res
    return k[::p, ::p], normal_de(z, 26)[::p, ::p], z[::p, ::p], ao[::p, ::p]


def lascas(n, cx, cy, semilla, dx, dy, inclina):
    """Piedra partida: cada trozo es una cara plana con su propia inclinación. Devuelve altura y cercanía a la junta."""
    r = azar(semilla); px, py, alto, ix, iy = r.random((5, cy, cx)); ix, iy = (ix - .5) * inclina, (iy - .5) * inclina
    I, J = np.meshgrid(np.arange(n), np.arange(n)); X, Y = (I + dx) * cx / n % cx, (J + dy) * cy / n % cy
    xi, yi = X.astype(int), Y.astype(int); d1, d2, z = np.full((n, n), 9.), np.full((n, n), 9.), np.zeros((n, n))
    for j in (-1, 0, 1):
        for i in (-1, 0, 1):
            a, b = (yi + j) % cy, (xi + i) % cx; ux, uy = X - xi - i - px[a, b], Y - yi - j - py[a, b]
            e = np.maximum(np.abs(ux) * .9 + np.abs(uy) * .35, np.abs(uy) * 1.05 + np.abs(ux) * .25)      # métrica angulosa
            m = e < d1; d2 = np.where(m, d1, np.minimum(d2, e)); z = np.where(m, alto[a, b] + ix[a, b] * ux + iy[a, b] * uy, z); d1 = np.where(m, e, d1)
    return z, d2 - d1


def risco(res, tonos=CALIZA_PARTIDA):
    """Caliza a la intemperie: capas finas acostadas, lascas de cantos vivos y juntas rectas. La v es la vertical."""
    n = 1024; dx, dy = ruido(n, 4, 261, 4) * 26, ruido(n, 4, 262, 4) * 20
    I, J = np.meshgrid(np.arange(n), np.arange(n)); T = lambda v, k=1.: muestrear(v, I + dx * k, J + dy * k)
    g, jg = lascas(n, 4, 7, 263, dx, dy, 1.7); m, jm = lascas(n, 10, 17, 264, dx * .7, dy * .7, 1.9); f, jf = lascas(n, 27, 47, 265, dx * .5, dy * .5, 1.8)
    capas = T(ruido(n, (2, 34), 266, 4, .65)); fino = ruido(n, 40, 267, 5, .75)
    juntas = (1 - suave(0, .05, jg)) * suave(.05, .45, ruido(n, 6, 268, 3)) + .4 * (1 - suave(0, .06, jm)) * suave(.1, .5, ruido(n, 9, 269, 3))
    z = .30 * g + .24 * m + .13 * f + .22 * capas + .13 * fino - .22 * juntas
    z = normalizar(desenfocar(z, .7)); medio = z - desenfocar(z, 24); chico = z - desenfocar(z, 4)
    k = mezclar(color(tonos[0]), color(tonos[1]), normalizar(T(ruido(n, 3, 271, 5)))[..., None])
    k = mezclar(k, color(tonos[2]), (suave(.05, .6, T(ruido(n, (2, 10), 272, 5))) * .5)[..., None])
    k = mezclar(k, color(tonos[3]), (suave(.05, .6, ruido(n, 6, 273, 5)) * .55)[..., None])
    k = mezclar(k, color(tonos[4]), (suave(.40, .52, ruido(n, 24, 274, 4)) * suave(-.1, .5, ruido(n, 4, 275, 3)) * .5)[..., None])      # liquen
    ao = np.clip(1 + 1.5 * np.minimum(medio, 0) + 3. * np.minimum(chico, 0) - .5 * np.clip(juntas, 0, 1), .22, 1)
    k = k * (np.clip(1 + 1.4 * chico + .7 * medio, .6, 1.35) * mezclar(.42, 1, ao) * (.95 + .10 * m) * (1 + .10 * fino))[..., None]
    p = n // res
    return k[::p, ::p], normal_de(z, 24)[::p, ::p], z[::p, ::p], ao[::p, ::p]


def cocinar(nombre, hecho, res, parejo):
    """Hornea un suelo y lo deja en HORNO. hecho: (piezas, opciones), o ya terminado: (color, normal, altura, oclusión). parejo: sin manchas
    ni inclinaciones más grandes que una mata, porque el claro y oscuro grande lo pone el sombreador, y en el mosaico se verían repetidas."""
    if len(hecho) == 4:
        k, nm, z, ao = hecho
    else:
        piezas, o = hecho
        malla(nombre, *juntar(piezas))
        h = hornear(res, LADO, 28, o["alcance"])
        ao = np.clip(h["ao"] / np.percentile(h["ao"], 97), 0, 1)
        k = h["color"] * mezclar(1 - o["oscuro"], 1, ao ** .8)[..., None]
        lo, hi = np.percentile(h["z"], (.5, 99.7))
        z = np.clip((h["z"] - lo) / (hi - lo), 0, 1)
        nm = h["normal"] * np.array([o["plano"], o["plano"], 1]); nm[..., 2] = np.maximum(np.abs(nm[..., 2]), .25)
        nm /= np.linalg.norm(nm, axis=-1, keepdims=True)
        if parejo:
            luz = desenfocar(k @ np.array([.3, .6, .1]), 46)
            k = np.clip(k * (luz.mean() / luz)[..., None], 0, 1)
            nm[..., :2] -= desenfocar(nm[..., :2], 46); nm /= np.linalg.norm(nm, axis=-1, keepdims=True)
        print("color medio, en lineal (MEDIO_* en mundo.gdshaderinc)", k.mean((0, 1)).round(4))
    print(nombre, "color medio", a_srgb(k.mean((0, 1))).round(3), "ao", ao.mean().round(3))
    guardar_png(HORNO / f"{nombre}_color.png", np.concatenate([a_srgb(k), z[..., None]], -1))
    guardar_png(HORNO / f"{nombre}_normal.png", np.stack([nm[..., 0] * .5 + .5, nm[..., 1] * .5 + .5, ao], -1))


def pedidos():
    """Lo que viene después de "--": qué suelo y, si no son 1024, cuántos píxeles."""
    a = sys.argv[sys.argv.index("--") + 1:]
    return a[0], int((a[1:] or [1024])[0])


if __name__ == "__main__":
    nombre, res = pedidos()
    limpiar()
    r = azar(sum(map(ord, nombre)))
    cocinar(nombre, {"pasto": lambda: pasto(r, res), "seco": lambda: seco(r, res), "tierra": lambda: tierra(r, res), "playa": lambda: playa(r, res), "roca": lambda: roca(res),
                     "risco": lambda: risco(res)}[nombre](), res, nombre in ("pasto", "seco"))
