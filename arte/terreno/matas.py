# Plantas bajas: matas de pasto (cerca y lejos), arbustos, helechos, juncos, flores y un tronco caído.
# En el pasto y las flores el color por vértice es: r = altura en la hoja, g = azar de la brizna, b = viento, a = qué es:
# 1 hoja, 0,85 hoja ancha, 0,70 espiga, 0,60 puro (el rollo marrón de la totora), 0,30 cabeza de cardo, 0 pétalo (los colores los pone pasto.gdshader).
# Uso: python matas.py     Salida: matas.glb     7k-moderno, GPL-3.0-or-later
from comun import *
from glb import *
from arboles import cartas, copa, curva, tubo, unit, LAMINA


def brizna(m, r, base, alto, ancho, rumbo, cae, tramos, tono, a_=1.):
    d = np.array([np.cos(rumbo), 0, np.sin(rumbo)]); q = np.array([-np.sin(rumbo + r.normal(0, .6)), 0, np.cos(rumbo)])
    p, c, n = [], [], []
    for i in range(tramos + 1):
        t = i / tramos
        o = base + d * cae * alto * t ** 1.8 + np.array([0, alto * (t - .22 * cae * t ** 2), 0])
        w = ancho * ((1 - t ** 1.6) if a_ != HOJA_ANCHA or ancho < .03 else np.sin(np.pi * min(.10 + .90 * t, 1.)) ** .8) * .5      # la hoja ancha es más ancha en el medio
        for s in ((-1, 1) if i < tramos else (0,)):
            p.append(o + q * w * s); c.append([t, tono, t ** 1.5, a_]); n.append(np.array([0, 1., 0]) + d * .35 + q * s * .5)
    idx = []
    for i in range(tramos - 1):
        k = 2 * i; idx += [[k, k + 1, k + 2], [k + 1, k + 3, k + 2]]
    k = 2 * (tramos - 1); idx.append([k, k + 1, k + 2])
    m.poner(p, unit(np.array(n)), np.zeros((len(p), 2)), c, idx)


def pasto(s, hojas, ancho, tramos, radio=.085, alto=(.07, .15)):
    r = azar(40 + s); m = Malla()
    for i in range(hojas):
        a = i * 2.4 + r.uniform(-.5, .5); d = radio * np.sqrt((i + .3) / hojas)
        brizna(m, r, np.array([np.cos(a) * d, -.01, np.sin(a) * d]), r.uniform(*alto), ancho * r.uniform(.8, 1.25), a + r.normal(0, .7), r.uniform(.25, .95), tramos, r.random())
    return {"pasto": m}


def cuelga(s):
    """Mata del filo de un acantilado: nace en z = 0 y se vuelca hacia +Z, tapando la unión del suelo con la roca."""
    r = azar(50 + s); m = Malla()
    for i in range(30):
        x = r.uniform(-.15, .15) * (1 - .3 * r.random()); L = r.uniform(.10, .27) * (1.1 - 2.2 * abs(x)); a = r.normal(0, .45); d = np.array([np.sin(a), 0, np.cos(a)]); q = np.array([np.cos(a), 0, -np.sin(a)])
        base = np.array([x, -.01, r.uniform(-.09, .02)]); cae = r.uniform(.55, 1.25); w0 = r.uniform(.008, .015); tono = r.random(); p, c, n = [], [], []
        for t in (0, .35, .7, 1):
            o = base + d * L * (.95 * t - .30 * t * t) + np.array([0, L * (.55 * t - 1.05 * cae * t * t), 0]); w = w0 * (1 - .9 * t ** 1.8) * .5
            for e in ((-1, 1) if t < 1 else (0,)):
                p.append(o + q * w * e); c.append([.25 + .6 * t, tono, .5 * t, 1]); n.append(np.array([0, 1., 0]) + d * .8 * t + q * e * .4)
        m.poner(p, unit(np.array(n)), np.zeros((len(p), 2)), c, [[0, 1, 2], [1, 3, 2], [2, 3, 4], [3, 5, 4], [4, 5, 6]])
    return {"pasto": m}


HOJA_ANCHA, ESPIGA, PURO, FLOR_DE_CARDO = .85, .70, .60, .30


def bulto(m, o, d, largo, ancho, tono, que, r0=.75):
    """Un huso de tres caras a lo largo de d: una espiga o un puro."""
    u = unit(np.cross(d, [.3, .1, 1.])); v = np.cross(d, u); p, n, c = [], [], []
    for t, k in ((0, .5), (.30, 1), (.75, .8)):
        for j in range(3):
            q = np.cos(j * 2.094) * u + np.sin(j * 2.094) * v
            p.append(o + d * largo * t + q * ancho * k * .5); n.append(q * .6 + [0, .6, 0]); c.append([r0 + .25 * t, tono, 1, que])
    p.append(o + d * largo); n.append([0, 1., 0]); c.append([1, tono, 1, que])
    cara = [x for f in (0, 1) for j in range(3) for a, b in ((j, (j + 1) % 3),) for x in ([3 * f + a, 3 * f + b, 3 * f + a + 3], [3 * f + b, 3 * f + b + 3, 3 * f + a + 3])]
    m.poner(p, unit(np.array(n)), np.zeros((len(p), 2)), c, cara + [[6, 7, 9], [7, 8, 9], [8, 6, 9]])


def tallo(m, r, base, alto, ancho, rumbo, cae, tono):
    """Un tallo de pasto en flor: finito, y termina en una espiga que cabecea. Devuelve la punta y para dónde va. Llega casi igual de ancho
    hasta arriba: afinándose como una hoja no llegaba a un píxel, y la espiga parecía suelta en el aire."""
    d = np.array([np.cos(rumbo), 0, np.sin(rumbo)]); f = lambda t: base + d * cae * alto * t ** 1.8 + np.array([0, alto * (t - .22 * cae * t ** 2), 0])
    q = np.array([-np.sin(rumbo + r.normal(0, .6)), 0, np.cos(rumbo)]); T = (0, .5, .96)
    p = [f(t) + q * ancho * (1 - .30 * t) * .5 * e for t in T for e in (-1, 1)]
    m.poner(p, unit(np.array([np.array([0, 1., 0]) + d * .35 + q * e * .5 for t in T for e in (-1, 1)])), np.zeros((6, 2)), [[.35 + .55 * t, tono, t ** 1.5, 1.] for t in T for e in (-1, 1)],
            [[0, 1, 2], [1, 3, 2], [2, 3, 4], [3, 5, 4]])
    return f(.92), unit(f(1.) - f(.85))


def espiga(s):
    """Pasto de prado sin cortar: hojas largas abajo y tallos con su espiga arriba."""
    r = azar(140 + s); m = Malla()
    for i in range(11):
        a = i * 2.4 + r.uniform(-.5, .5); d = .10 * np.sqrt((i + .3) / 11)
        brizna(m, r, np.array([np.cos(a) * d, -.01, np.sin(a) * d]), r.uniform(.13, .24), .021 * r.uniform(.8, 1.25), a + r.normal(0, .7), r.uniform(.45, 1.1), 3, r.random())
    for i in range(7):
        a = r.uniform(0, 6.28); d = .09 * r.random() ** .5; tono = r.random()
        o, v = tallo(m, r, np.array([np.cos(a) * d, 0, np.sin(a) * d]), r.uniform(.22, .34), .0125, a, r.uniform(.15, .50), tono)
        bulto(m, o, v, r.uniform(.040, .068), .015, tono, ESPIGA)
    return {"pasto": m}


def mies(s):
    """Un puñado de centeno maduro: cañas paradas, todas de la misma altura, con la espiga cargada que se dobla."""
    r = azar(180 + s); m = Malla()
    for i in range(12):
        a = i * 2.4 + r.uniform(-.4, .4); d = .10 * np.sqrt((i + .3) / 12); tono = r.random()
        o, v = tallo(m, r, np.array([np.cos(a) * d, -.01, np.sin(a) * d]), r.uniform(.22, .28), .013, r.normal(.6, .9), r.uniform(.12, .30), tono)
        bulto(m, o, unit(v + np.array([v[0] * .8, -.35, v[2] * .8])), r.uniform(.050, .070), .016, tono, ESPIGA)
    return {"pasto": m}


def sombra(s, alto):
    """Lo que hace la sombra de una espiga o de un puñado de centeno: 14 triángulos en vez de 180. No se ve nunca."""
    r = azar(200 + s); m = Malla()
    for i in range(14):
        a = i * 2.4; d = .10 * np.sqrt((i + .3) / 14)
        brizna(m, r, np.array([np.cos(a) * d, -.01, np.sin(a) * d]), r.uniform(*alto), .034, a, r.uniform(.2, .7), 1, .5)
    return {"pasto": m}


def nenufar(s):
    """Hojas de nenúfar sobre el agua quieta, con su tajo; la 1 lleva una flor."""
    r = azar(190 + s); m = Malla()
    for i in range(6 + 2 * s):
        a = i * 2.4 + r.uniform(-.3, .3); d = .20 * np.sqrt((i + .2) / 7); R = r.uniform(.045, .078); o = np.array([np.cos(a) * d, .002 * i, np.sin(a) * d]); g0 = r.uniform(0, 6.28); tono = r.random()
        g = g0 + np.linspace(.22, 6.06, 10); p = np.vstack([o[None], o + np.stack([np.cos(g) * R, np.full(10, .004), np.sin(g) * R], -1)])
        m.poner(p, np.tile([0, 1., 0], (11, 1)), np.zeros((11, 2)), np.array([[.55, tono, 0, HOJA_ANCHA]] + [[.85, tono, 0, HOJA_ANCHA]] * 10), [[0, j + 2, j + 1] for j in range(9)])
    for i in range(s):
        for k in range(7):
            a = k * .898; q = np.array([np.cos(a), 0, np.sin(a)]); l = np.array([-q[2], 0, q[0]]) * .010; o = np.array([.03, .012, .02])
            m.poner(np.array([o, o + q * .022 + l + [0, .012, 0], o + q * .034 + [0, .026, 0], o + q * .022 - l + [0, .012, 0]]), np.tile([0, 1., 0], (4, 1)), np.zeros((4, 2)), [[.2, .5, 0, 0], [1, .5, 0, 0], [1, .5, 0, 0], [1, .5, 0, 0]], [[0, 1, 2], [0, 2, 3]])
    return {"pasto": m}


def hojita(m, base, d, largo, ancho, sube, tono, viento=.4, claro=.55):
    """Una hoja chica en forma de rombo, doblada por la nervadura: 4 triángulos. d: para dónde sale; sube: cuánto se levanta."""
    d = np.array([d[0], 0, d[1]]); q = np.array([-d[2], 0, d[0]]); eje = unit(d + [0, sube, 0]); cae = np.array([0, -.30 * largo, 0])
    p = np.array([base, base + eje * largo * .45 + q * ancho * .5 + [0, ancho * .16, 0], base + eje * largo * .48, base + eje * largo * .45 - q * ancho * .5 + [0, ancho * .16, 0], base + eje * largo + cae])
    n = np.array([[0, 1., 0], d * .2 - q * .5 + [0, 1., 0], d * .2 + [0, 1., 0], d * .2 + q * .5 + [0, 1., 0], d * .5 + [0, 1., 0]])
    m.poner(p, unit(n), np.zeros((5, 2)), [[k, tono, viento, HOJA_ANCHA] for k in (claro - .30, claro, claro - .12, claro, claro + .30)], [[0, 1, 2], [0, 2, 3], [1, 4, 2], [2, 4, 3]])


def ortiga(s):
    """Ortiga: varas paradas con las hojas de a pares, cruzadas, cada vez más chicas. Es la planta de atrás de las casas y de la orilla del monte."""
    r = azar(160 + s); m = Malla()
    for i in range(5):
        a = i * 2.4 + r.uniform(-.4, .4); d = .065 * np.sqrt((i + .3) / 5); h = r.uniform(.15, .24); rumbo = r.uniform(0, 6.28); cae = r.uniform(.05, .22); tono = r.random()
        o, v = tallo(m, r, np.array([np.cos(a) * d, -.01, np.sin(a) * d]), h, .010, rumbo, cae, tono)
        pie = np.array([np.cos(a) * d, 0, np.sin(a) * d])
        for k in range(5):
            t = .28 + .17 * k; c = pie + (o - pie) * t / .92 * np.array([t ** .8, 1, t ** .8]); g = i + k * 1.571 + r.normal(0, .2); L = (.060, .062, .054, .042, .026)[k] * r.uniform(.85, 1.15)
            for lado in (0, np.pi):
                hojita(m, c, (np.cos(g + lado), np.sin(g + lado)), L, L * .56, .15 + .12 * k, r.random(), .2 + .12 * k, .40 + .10 * k)
    return {"pasto": m}


def llanten(s):
    """Llantén: una roseta chata de hojas ovaladas, del ancho de una mano, y unas espigas finas. Crece donde se pisa."""
    r = azar(164 + s); m = Malla()
    for i in range(9):
        a = i * 2.4 + r.uniform(-.25, .25); L = r.uniform(.042, .068)
        hojita(m, np.array([np.cos(a) * .006, .004, np.sin(a) * .006]), (np.cos(a), np.sin(a)), L, L * .55, .10 + .055 * i, r.random(), .1)
    for i in range(3 + s):
        a = r.uniform(0, 6.28); o, v = tallo(m, r, np.zeros(3), r.uniform(.075, .115), .006, a, .25, .4)
        brizna(m, r, o - v * .028, .032, .012, a, .25, 1, .3, PURO)
    return {"pasto": m}


def cardo(s):
    """Cardo: roseta de hojas partidas en dientes, una vara con ramas y las cabezas moradas."""
    r = azar(168 + s); m = Malla()
    for i in range(9):
        a = i * 2.4 + r.uniform(-.2, .2); L = r.uniform(.085, .125); d = np.array([np.cos(a), np.sin(a)]); sube = .20 + .10 * i
        for t, k in ((0, .52), (.34, .46), (.66, .40)):          # tres rombos encimados: el borde queda en dientes
            c = np.array([d[0], sube, d[1]]) / np.hypot(1, sube) * L * t + [0, .006 - .10 * L * t * t, 0]
            hojita(m, c, d, L * k, L * k * .80, sube - .5 * t, .35 + .3 * r.random(), .2, .60)
    tope = np.zeros(3); H = r.uniform(.24, .31)
    for i in range(3 + s):
        a = i * 2.1 + r.uniform(-.3, .3); h = H * (1 if i == 0 else r.uniform(.66, .86)); o, v = tallo(m, r, np.array([0, -.01, 0]), h, .012, a, .08 if i == 0 else r.uniform(.30, .45), .3)
        g = i * 1.3
        for k in (.35, .6):
            hojita(m, o * np.array([k ** 1.8, k, k ** 1.8]), (np.cos(g + 6 * k), np.sin(g + 6 * k)), .050, .024, .5, r.random(), .4, .6)
        bulto(m, o, v, .030, .026, .2, HOJA_ANCHA, .35)
        c = o + v * .022; u = unit(np.cross(v, [.3, .1, 1.])); w = np.cross(v, u); g = np.arange(5) * 1.2566
        p = np.vstack([c[None], c + v * .024 + (np.cos(g)[:, None] * u + np.sin(g)[:, None] * w) * .017])
        m.poner(p, np.tile([0, 1., 0], (6, 1)), np.zeros((6, 2)), [[.2, .5, .6, FLOR_DE_CARDO]] + [[1, .5, .6, FLOR_DE_CARDO]] * 5, [[0, 1 + k, 1 + (k + 1) % 5] for k in range(5)])
    return {"pasto": m}


def brote(s):
    """Un repollo o un nabo joven, para la tira que ya verdea."""
    r = azar(172 + s); m = Malla()
    for i in range(8):
        a = i * 2.4 + r.uniform(-.25, .25); L = r.uniform(.060, .095)
        hojita(m, np.array([np.cos(a) * .008, 0, np.sin(a) * .008]), (np.cos(a), np.sin(a)), L, L * .55, .45 + .12 * i, r.random(), .2, .6)
    return {"pasto": m}


def junco(s):
    """Juncos de la orilla, en manojo; el 0 lleva además puros de totora."""
    r = azar(60 + s); m = Malla()
    for i in range(13):
        a = r.uniform(0, 6.28); d = .13 * r.random() ** .5
        brizna(m, r, np.array([np.cos(a) * d, -.08, np.sin(a) * d]), r.uniform(.34, .66), .024, a, r.uniform(.08, .55), 3, r.random(), HOJA_ANCHA)
    for i in range(3 if s == 0 else 0):
        a = r.uniform(0, 6.28); d = .10 * r.random() ** .5
        o, v = tallo(m, r, np.array([np.cos(a) * d, -.05, np.sin(a) * d]), r.uniform(.46, .62), .020, a, .10, .4)
        bulto(m, o - v * .05, v, .085, .026, .3, PURO, .45)
    return {"pasto": m}


def flor(s):
    """Un manchón de flores de prado: muchas y chicas. De cerca se les ven los pétalos; de lejos son motas."""
    r = azar(80 + s); m = Malla()
    for i in range(11):
        a = r.uniform(0, 6.28); d = .17 * r.random() ** .6; o = np.array([np.cos(a) * d, 0, np.sin(a) * d]); h = r.uniform(.07, .16)
        inc = r.uniform(-.25, .25, 2); tope = o + [inc[0] * h, h, inc[1] * h]
        brizna(m, r, o, h * 1.02, .006, a, .12, 1, .4)
        k = 5; R = r.uniform(.010, .0165); g = np.arange(k) * 2 * np.pi / k + a; tono = r.random()
        # corola: rombos separados alrededor del centro; a=0 marca pétalo, y r el centro (0) o el borde (1)
        v = lambda w, q, y: tope + np.stack([np.cos(g + w) * R * q, np.full(k, y), np.sin(g + w) * R * q], -1)
        p = np.vstack([tope[None], v(-.45, .72, .003), v(0, 1.15, .005), v(.45, .72, .003)])
        c = np.array([[.15, tono, 1, 0]] + [[1, tono, 1, 0]] * (3 * k))
        m.poner(p, np.tile([0, 1., .15], (len(p), 1)), np.zeros((len(p), 2)), c, [t for i in range(k) for t in ([0, 1 + k + i, 1 + i], [0, 1 + 2 * k + i, 1 + k + i])])
    for i in range(4):
        a = r.uniform(0, 6.28); brizna(m, r, np.array([np.cos(a), 0, np.sin(a)]) * .06, r.uniform(.05, .08), .018, a, .9, 2, .3)
    return {"pasto": m}


def helecho(s):
    """Embudo de frondas angostas: las de afuera se vuelcan hasta el suelo, las de adentro suben. Ninguna queda plana."""
    r = azar(90 + s); m = Malla(); u0, v0 = LAMINA["helecho"]
    for i in range(13):
        adentro = i >= 8; k = 5 if adentro else 8
        a = i * 2 * np.pi / k + r.uniform(-.38, .38); L = r.uniform(.13, .20) if adentro else r.uniform(.19, .33)
        d = np.array([np.cos(a), 0, np.sin(a)]); lado = r.uniform(-.35, .35); q = np.array([-np.sin(a), 0, np.cos(a)])
        sube, cae = (1.25, .75) if adentro else (r.uniform(.75, 1.05), r.uniform(.85, 1.15)); p, uv, c, n = [], [], [], []
        for t in (0, .3, .6, .85, 1):
            o = d * L * (.25 * t + .75 * t ** 1.4) * (.6 if adentro else 1) + q * lado * L * t * t * .5 + np.array([0, L * (sube * t - cae * t * t) + .012, 0])
            for e in (-1, 0, 1):                                  # la nervadura va hundida: la fronda es un canal, no una cinta
                p.append(o + q * e * L * .25 + np.array([0, L * .05 * abs(e), 0])); uv.append([u0 + (.25 + e * .21), v0 + .49 - .47 * t])
                c.append([.12 + .72 * t, .5 + .5 * r.uniform(-.5, .5), t * .5, 1]); n.append(np.array([0, 1., 0]) + d * .5 * t - q * e * .7)
        m.poner(p, unit(np.array(n)), uv, c, [x for f in range(4) for e in (0, 1) for x in ([3 * f + e, 3 * f + e + 1, 3 * f + e + 3], [3 * f + e + 1, 3 * f + e + 4, 3 * f + e + 3])])
    return {"hojas": m}


def arbusto(s):
    r = azar(100 + s); h, t = Malla(), Malla()
    matas = [(np.array([0, .24, 0]), np.array([.30, .26, .30]))]
    for i in range(2 + s % 2):
        a = r.uniform(0, 6.28); k = r.uniform(.17, .24); matas.append((np.array([np.cos(a) * .26, k * .8, np.sin(a) * .26]), np.array([k, k * .85, k])))
    copa(h, r, matas, np.array([0, .05, 0]), "abedul" if s == 1 else "roble", 58, .27)
    for i in range(4):
        a = i * 1.6; tubo(t, curva(np.zeros(3), np.array([np.cos(a) * .16, .26, np.sin(a) * .16]), np.array([0, .03, 0]), 3), .014, .006, 4, 0., 0)
    return {"corteza": t, "hojas": h}


def tronco(s):
    r = azar(120); t = Malla(); L = .62
    linea = np.array([[-L, .075, 0], [-.2, .085, .02], [.2, .08, .0], [L, .07, -.03]])
    tubo(t, linea, .085, .065, 9, 0., 0, .75)
    for x, d, k in ((-L, -1, .085), (L, 1, .065)):
        g = np.linspace(0, 2 * np.pi, 10)[:-1]; o = linea[0 if d < 0 else -1]
        p = np.vstack([o, o + np.stack([0 * g, np.cos(g) * k, np.sin(g) * k], -1)])
        i = [[0, 1 + j, 1 + (j + 1) % 9] if d < 0 else [0, 1 + (j + 1) % 9, 1 + j] for j in range(9)]
        t.poner(p, np.tile([d, 0, 0], (10, 1)), np.tile([.75, .3], (10, 1)), np.tile([.8, .5, 0, 1], (10, 1)), i)
    tubo(t, np.array([[.1, .1, 0], [.16, .24, .06], [.18, .30, .1]]), .024, .014, 5, 0., 0, .8)
    return {"corteza": t}


guardar_glb(SALIDA / "matas.glb", {
    "pasto_0": pasto(0, 9, .019, 2, .095, (.07, .16)), "pasto_lejos": pasto(1, 5, .040, 1, .11, (.08, .16)), "pasto_alto": pasto(2, 13, .021, 3, .095, (.13, .27)),
    **{f"espiga_{s}": espiga(s) for s in range(2)}, **{f"ortiga_{s}": ortiga(s) for s in range(2)}, **{f"llanten_{s}": llanten(s) for s in range(2)}, **{f"cardo_{s}": cardo(s) for s in range(2)}, "brote_0": brote(0), **{f"mies_{s}": mies(s) for s in range(2)}, "espiga_sombra": sombra(0, (.16, .34)), "mies_sombra": sombra(1, (.24, .32)), **{f"nenufar_{s}": nenufar(s) for s in range(2)},
    **{f"cuelga_{s}": cuelga(s) for s in range(3)}, **{f"junco_{s}": junco(s) for s in range(2)}, **{f"flor_{s}": flor(s) for s in range(2)},
    **{f"helecho_{s}": helecho(s) for s in range(4)}, **{f"arbusto_{s}": arbusto(s) for s in range(3)}, "tronco_0": tronco(0)})
