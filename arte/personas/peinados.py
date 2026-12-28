"""Los peinados, barbas, bigotes y adornos que se nombran en las fichas (rasgos/ETNIA.py), hechos con los mechones de pelo.Peinador.
Cada uno recibe la Cabeza y sus medidas, tiende sus mechones (c.pe.tira; cara.Cabeza.pelo los junta en un objeto por material) y devuelve los objetos
que no son mechones: casquetes, trenzas, adornos. Las cantidades son las de cerca; c.pe.cuantos y c.pe.filas las bajan para el nivel de juego.
Los colores salen de la ficha. 7k-moderno. GPL-3.0-or-later.
"""
import math

import numpy as np

import pelo
from pelo import MACIZO, RALO, SUELTO, TAU, TRENZA, TUPIDO, dedup, v3

POLO = (.006, -.004, 1.668)                          # el remolino: apenas atrás y a un lado, como en cualquiera


def _barba(c, tipo, canas=None):
    return c.mat_pelo(tipo, c.q.get("barba_color"), c.q.get("canas_barba") if canas is None else canas)


# ---------- la cabeza ----------
CORTE = ((-.15, 1.581), (-.115, 1.576), (-.095, 1.565), (-.070, 1.556), (-.03, 1.560), (.04, 1.574))     # por dónde va la tijera: (y, z)


def corte_tazon(y):
    return np.interp(y, *zip(*CORTE))


def tazon(c, alto=.013, tipo="liso", anillos=((.004, 11), (.022, 17), (.044, 23), (.064, 24)), parejo=.0025, flecos=15, desparejo=0.):
    """El corte normando: sale del remolino, con volumen arriba, hasta un borde parejo sobre la frente y por encima de las orejas; la nuca, rapada (tapiz de Bayeux).
    desparejo: cuántos metros se lleva un mechón a otro en el borde. Con 0 parece un casco."""
    pe, m = c.pe, c.mat_pelo(tipo)
    linea = lambda p0: corte_tazon(p0[1])
    onda = lambda a: .55 * math.sin(5 * a + 1.1) + .40 * math.sin(11 * a + 2.7) + .45 * math.sin(19 * a + .6)      # los vecinos juntos: de a uno, se tapaban y el borde quedaba igual de derecho
    suelto = lambda a, i: desparejo * (onda(a) + .5 * (math.sin(a * 91.7 + i * 17.3) * 43758.5453 % 1 - .5)) if desparejo else 0.
    alza = lambda a, i: 1 + 34 * desparejo * math.sin(4 * a + .9 + 1.7 * i)
    r = [pe.casquete(m, POLO, lambda p0, s, a: p0[2] > linea(p0) + .014, alto * .80, 20, 6)]
    for i, (nace, n) in enumerate(anillos):
        n = pe.cuantos(n)
        rumbos = (np.arange(n) + pe.az.uniform(-.30, .30, n) + .37 * i) / n * TAU
        for j, (ps, ns) in enumerate(pe.desde_el_polo(POLO, list(rumbos), lambda p0, s, a: p0[2] > linea(p0) - .005 + parejo * math.sin(a * 13 + i * 2) - .0015 * i + suelto(a, i), giro=.9)):
            k = max(0, int((nace + pe.az.uniform(-.006, .006)) / .004))
            pe.tira(m, ps[k:], ns[k:], .0265 if not desparejo else .0215, TUPIDO if i > 1 or not desparejo else TUPIDO + SUELTO, alto * alza(rumbos[j], i) - .0014 * 3, 6 if i else 7, .0015, (.55 if i == 0 else .85, 1, .90), (.05 if i else .10, 1), pe.az.uniform(-.05, .05), .22, .030, capa=.0014 * (3 - i) + .0011 * (j % 2))
    for j, a in enumerate(np.linspace(-1.05, 1.05, pe.cuantos(flecos, .55))):           # lo que nace en la frente misma: cierra el flequillo por debajo
        ini, _ = pe.lugar(pe.contorno(.004 + .008 * (j % 2), 1, a, a + .01)[0])
        ps, ns, _ = pe.caminar(ini, lambda q, n: np.array((q[0] * .4, -.3, -1.)), lambda p0, s, n: p0[2] > linea(p0) - .004 + pe.az.uniform(-.002, .002) + suelto(a, 9), .08, .003)
        pe.tira(m, ps, ns, .0225, TUPIDO, .0035, 4, .0012, (.9, 1, .95), (.02, 1), 0, .5, .010, capa=.0010 * (j % 2))
    return r


def _hasta_el_nudo(c, m, nudo, alto, filas_, ancho=.0245, nf=None, llega=.011, hay=None, tuerce=None, desde=-math.pi, hasta=math.pi):
    """Mechones tirantes desde el nacimiento del pelo hasta un nudo. filas_: ((cuánto más adentro nace, cuántos, qué columnas), ...)."""
    pe = c.pe
    K = pe.lugar(nudo)[0]
    ir = pe.hacia(K, llega=llega, tuerce=tuerce)
    for i, (margen, n, col) in enumerate(filas_):
        for j, p0 in enumerate(pe.contorno(margen, pe.cuantos(n), desde, hasta, hay)):
            ps, ns = ir(p0)
            # se angostan al juntarse; la raíz es la punta fina del dibujo, hebra por hebra
            pe.tira(m, ps, ns, ancho, col, alto - .0012, nf, .0006, (1, .85, .42), (.06 if i else 0, .66), pe.az.uniform(-.04, .04), .9, .030, capa=.0011 * (len(filas_) - 1 - i) + .0009 * (j % 2))


def recogido(c, nudo=(0, .012, 1.655), alto=.0055, tipo="liso"):
    """Todo el pelo peinado hacia un nudo. Los adornos (rodete, cola) van aparte."""
    pe, m = c.pe, c.mat_pelo(tipo)
    r = [pe.casquete(m, nudo, lambda p0, s, a: s < .012 or pelo.borde_pelo(p0, **pe.linea) > .010, alto * .78, 18, 6)]
    _hasta_el_nudo(c, m, nudo, alto, ((.0005, 30, TUPIDO), (.013, 18, TUPIDO), (.036, 9, TUPIDO)))
    return r


def en_coronilla(p, ancho=.048, hasta=.0):
    """La parte de arriba y de adelante de la cabeza neutra que los japoneses se afeitaban."""
    return (np.abs(p[..., 0]) < ancho + .012 * np.clip((-p[..., 1] - .06) / .06, 0, 1)) & (p[..., 1] < hasta) & (p[..., 2] > 1.60)


def costados(c, nudo=(0, .016, 1.646), alto=.0065, tipo="liso"):
    """El pelo de los costados y la nuca, tirante hacia atrás hasta el nudo, con la coronilla afeitada (en_coronilla)."""
    pe, m = c.pe, c.mat_pelo(tipo)
    K = pe.lugar(nudo)[0]

    def tuerce(q, K):                                                # primero para atrás, después para arriba
        k = np.clip((K[1] - .012 - q[1]) / .06, 0, 1) if q[2] > K[2] - .11 else 0
        return dedup(K - q) * (1 - k * .80) + np.array((q[0] * .25, 1., .10)) * k * .80
    ir = pe.hacia(K, tuerce=tuerce)
    # el borde de arriba, el que deja la navaja, y el de abajo, el de la patilla y la nuca
    arriba = [(.0480, .004, 1.660), (.0505, -.030, 1.655), (.0525, -.060, 1.648), (.0560, -.084, 1.633), (.0620, -.100, 1.614), (.0690, -.098, 1.602)]
    abajo = [(.0720, -.092, 1.590), (.0750, -.083, 1.565), (.0755, -.076, 1.545), (.0755, -.062, 1.540), (.076, -.045, 1.557), (.074, -.030, 1.512), (.060, -.006, 1.486), (.035, .012, 1.477), (0, .016, 1.474)]
    linea = np.array(arriba + abajo)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(linea, axis=0), axis=1))])
    for lado in (1, -1):
        for i, (n, dentro, col) in enumerate(((25, 0, TUPIDO + SUELTO), (13, .016, TUPIDO), (7, .034, TUPIDO))):
            for j, x in enumerate(np.linspace(0, d[-1], pe.cuantos(n, .42))):
                p0 = np.array([np.interp(x, d, linea[:, j]) for j in range(3)]) * (lado, 1, 1)
                ps, ns = ir(p0)
                k = int(dentro / .004)
                pe.tira(m, ps[k:], ns[k:], .021 if pe.nivel == "cerca" else .0115, col, alto - .0012, 6, .0008, (1, .95, .50), (.02 if i else 0, .66), 0, .8, .022, capa=.0010 * (2 - i) + .0009 * (j % 2))
    return []


def hacia_atras(c, largo=.10, alto=.010, tipo="liso", filas_=((.0005, 20, .135), (.038, 17, .14), (.080, 11, .15)), nuca=11, ondula=0., suelto=.14, punta=.75, ancho=.025):
    """Largo, peinado hacia atrás: nace en la frente y las sienes, pasa por encima de las orejas y cae por la nuca. largo: cuánto cuelga desde la nuca.
    filas_: ((a cuántos metros del nacimiento sale cada hilera, cuántos mechones, qué largo tienen), ...): cada una tapa la raíz de la que sigue."""
    pe, m = c.pe, c.mat_pelo(tipo)
    r = [pe.casquete(m, (0, -.030, 1.670), lambda p0, s, a: pelo.borde_pelo(p0, **pe.linea) > .010, alto * .78, 16, 6)]

    dz = c.ojo[2] - 1.545

    def rumbo(q, n, y0):                                             # delante de la oreja, un poco para arriba: pasa por encima
        if q[1] < -.036 and q[2] - dz < 1.592:
            return np.array((0, 1., .45))
        return np.array((0, 1., -.22 - 6.5 * max(0, q[1] - y0 - .045)))
    oreja = lambda p0: -.082 < p0[1] < -.030 and p0[2] < 1.563

    def ondea(ps, ns):
        if not ondula:
            return ps
        s = np.arange(len(ps)) * .004
        return ps + np.cross(ns, np.gradient(ps, axis=0) / .004) * (ondula * np.sin(s / .034 * TAU + pe.az.uniform(0, TAU)) * np.minimum(1, s / .04))[:, None]
    for i, (margen, n, tope) in enumerate(filas_):
        for j, p0 in enumerate(pe.contorno(margen, pe.cuantos(n), -2.02, 2.02, lambda q: q[2] > 1.582)):
            ini, _ = pe.lugar(p0)
            hasta = tope * (1 + pe.az.uniform(-suelto, suelto))
            ps, ns, _ = pe.caminar(ini, lambda q, n: rumbo(q, n, ini[1]), lambda p0, s, n: p0[2] > 1.502 and s < hasta and not oreja(p0))
            pe.tira(m, ondea(ps, ns), ns, ancho, TUPIDO, alto, None, .0006, (.90, 1.05, .80), (.02, 1), pe.az.uniform(-.04, .04), punta, .030, capa=.0010 * (2 - i) + .0008 * (j % 2))
            if i == 0:                                               # y entre ellos, pelos cortos que disimulan dónde empieza cada uno
                q0, _ = pe.lugar(p0 + np.array((.010 * (1 if j % 2 else -1), 0, 0)))
                qs, qn, _ = pe.caminar(q0, lambda q, n: rumbo(q, n, ini[1]), lambda p0, s, n: s < .050 and not oreja(p0))
                pe.tira(m, qs, qn, ancho * .85, SUELTO, alto, 4, .0008, (1, 1, .9), (0, 1), 0, 1, .030, capa=.0036)
    for j, (ps, ns) in enumerate(pe.desde_el_polo((0, .004, 1.660), [math.pi + a for a in np.linspace(-1.35, 1.35, pe.cuantos(nuca))], lambda p0, s, a: p0[2] > 1.506)):
        fin = [i for i, q in enumerate(ps) if q[1] < -.018 and q[2] - dz < 1.585]
        if fin:                                                      # el que va a dar a la oreja se queda arriba de ella
            ps, ns = ps[4:fin[0]], ns[4:fin[0]]
        else:
            qs, qn, _ = pe.caminar(ps[-1], lambda q, n: np.array((0, 0, -1.)), lambda p0, s, n: False, .01, .004, max(.004, largo * (1 + pe.az.uniform(-suelto, suelto))), .004 + alto * .5)
            ps, ns = np.concatenate([ps[4:], qs[1:]]), np.concatenate([ns[4:], qn[1:]])
        pe.tira(m, ondea(ps, ns), ns, ancho * 1.25, TUPIDO, alto * .9, None, .0012, (.7, 1.05, .80), (.03, 1), pe.az.uniform(-.06, .06), punta, .030, capa=.0011 * (j % 2))
    return r


def cortina(c, desde, largo=.03, alto=.005, columnas=10, filas=4, tipo="liso", espejo=False, ancho=.013, rumbo=(0, 0, -1.), pegada=.4, base=.002, col=TUPIDO, parejo=.05, aparta=.004):
    """Mechones que nacen en una línea de la cabeza neutra (lista de puntos) y bajan: el flequillo, lo que cuelga delante de las orejas.
    largo: un número, o uno por punto de la línea. pegada: hasta qué largo siguen la piel antes de colgar sueltos."""
    pe, m = c.pe, c.mat_pelo(tipo)
    for s in (1, -1) if espejo else (1,):
        d0 = np.array(desde, float) * (s, 1, 1)
        larg = np.broadcast_to(largo, (len(d0),)).astype(float)
        d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(d0, axis=0), axis=1))])
        for x in np.linspace(0, d[-1], pe.cuantos(columnas)):
            ini, _ = pe.lugar([np.interp(x, d, d0[:, j]) for j in range(3)])
            l = np.interp(x, d, larg) * (1 + pe.az.uniform(-parejo, parejo))
            pega = min(l, pegada)
            ps, ns, _ = pe.caminar(ini, lambda q, n: np.array(rumbo), lambda p0, s, n: s < pega and n[2] > -.6, 1., .003, max(0, l - pega) or None, aparta + alto * .5)
            pe.tira(m, ps, ns * (1, 1, .6), ancho, col, alto, filas, base, (.9, 1, .85), (.02, 1), pe.az.uniform(-.14, .14), .7, .012)
    return []


def flequillo(c, largo=.030, ancho=.050, dentro=.012, alto=.0055, columnas=17, **k):
    """Nace adentro del pelo, un dedo atrás de la línea, y cae recto sobre la frente."""
    pe, m = c.pe, c.mat_pelo("liso")
    K = np.array((0, .006, 1.661))
    for j, a in enumerate(np.linspace(-ancho, ancho, pe.cuantos(columnas))):
        # cada mechón nace a su altura, entre los que van para atrás, y sale primero para arriba
        x = dentro * pe.az.uniform(.5, 2.2) * (1 + .8 * (abs(a) > .045))
        ini, _ = pe.lugar((a, -.133 + 9 * a * a + x * .8, 1.616 + x * .55 - 2.9 * a * a))
        l = largo + x + pe.az.uniform(-.0025, .0025)
        ps, ns, _ = pe.caminar(ini, lambda q, n: np.array((q[0] * .15, -.35, -1.)), lambda p0, s, n: s < l, .1, .003)
        pe.tira(m, ps, ns, .0195, TUPIDO, alto, 6, .0010, (.7, 1, .95), (.02, 1), pe.az.uniform(-.12, .12), .35, .010, capa=.0012 * (j % 2) + .0010)
    return []


def trenzas(c, desde=(.0750, -.074, 1.566), junta=((.0700, -.099, 1.604), (.0660, -.094, 1.624), (.0700, -.076, 1.622), (.0740, -.060, 1.604)), largo=.15, ancho=.0066, atras=.10, tipo="liso", cinta="#3a2a1c"):
    """Una trenza a cada lado: el pelo de la sien se junta en ella, y cuelga por delante de la oreja."""
    import cara
    pe, r = c.pe, []
    m = c.mat_pelo(tipo)
    for s in (1, -1):
        ini, n0 = pe.lugar(np.array(desde) * (s, 1, 1))
        ir = pe.hacia(ini, llega=.004)
        for p0 in junta if pe.nivel == "cerca" else junta[::2]:
            ps, ns = ir(np.array(p0) * (s, 1, 1))
            pe.tira(m, ps, ns, .017, TUPIDO, .0085, 5, .0035, (.8, .9, .42), (.05, .62), 0, .75, .012)
        ps, ns, _ = pe.caminar(ini, lambda q, n: np.array((0, atras, -1.)), lambda p0, x, n: x < .03, 1., .004, largo, ancho * 1.3)
        ps, ns, _ = pe.repartir(ps + ns * ancho * .80, ns, 30)
        r.append(pe.trenza("pelo_trenza", ps, ancho, m, ns))
        t = dedup(ps[-1] - ps[-3])
        r.append(pe.tubo("adorno_atado", [ps[-3], ps[-1] + t * .003], (ancho * .72, ancho * .66), c.liso("adorno_atado", cinta, .7), 6 if pe.nivel == "cerca" else 4))
        for g in (-.35, .35):
            pe.tira(m, np.array([ps[-1] + t * x for x in (0, .008, .018, .028)]), np.repeat(ns[-1:], 4, 0), ancho * 1.9, TUPIDO, .001, 3, 0, (.7, 1, .7), (.35, 1), g, 1)
    return r


def _marco(c, p0, inclina=(0, 0, 1)):
    """En un punto de la cabeza: el lugar, y tres direcciones (al costado, adelante, afuera)."""
    p, n = c.pe.lugar(p0)
    n = dedup(n + np.asarray(inclina, float))
    lado = dedup(np.cross((0, -1., 0), n)) if abs(n[1]) < .95 else np.array((1., 0, 0))
    return p, lado, np.cross(n, lado), n


def _cinta(c, nombre, color, p, n, lado, adelante, altura, radio, alto, grueso=.0022):
    pe = c.pe
    k = 12 if pe.nivel == "cerca" else 6
    af = np.array([lado * math.cos(x) + adelante * math.sin(x) for x in np.arange(k) / k * TAU])
    return pe.anillo(nombre, p + n * altura + af * radio, af, alto, grueso, c.liso("tela_cinta", color, .85), 4)


def rodete(c, donde=(0, .012, 1.655), radios=(.0260, .0250, .0222), sube=.0135, cinta="#6b1f1a", inclina=(0, .3, 1), aguja=None, tipo="liso"):
    """El rodete de hombre: el pelo que llegó al nudo, enroscado sobre sí mismo y atado con una cinta en la base. aguja: color de la horquilla que lo cruza."""
    pe = c.pe
    m = c.mat_pelo(tipo)
    if pe.nivel != "cerca":                                          # con menos lados se achica, y de lejos tiene que verse
        radios = tuple(1.18 * x for x in radios)
    p, lado, adelante, n = _marco(c, donde, inclina)
    q = p + n * (sube + .004)
    r = [pe.bola("pelo_rodete", q, (lado, adelante, n), radios, m, 6, 11, 1.1)]
    # la vuelta de pelo que lo ciñe, y mechones que se enroscan por encima: que no sea una pelota
    k = pe.cuantos(7, .45)
    for i in range(k):
        a0 = i / k * TAU + pe.az.uniform(-.3, .3)
        ps, ns = [], []
        for t in np.linspace(0, 1, 9):
            f, a = math.pi * (.80 - .62 * t), a0 + 1.9 * t
            d = lado * math.cos(a) * math.sin(f) + adelante * math.sin(a) * math.sin(f) + n * math.cos(f)
            ps.append(q + (lado * (d @ lado) * radios[0] + adelante * (d @ adelante) * radios[1] + n * (d @ n) * radios[2]) * 1.02), ns.append(d)
        pe.tira(m, np.array(ps), np.array(ns), .015, TUPIDO, .0018, 5, .0006, (.8, 1, .7), (.10, .97), .10, .4, .01)
    if cinta:
        r.append(_cinta(c, "adorno_cinta", cinta, p, n, lado, adelante, .0065, radios[0] * .72, .0045))
    if aguja:
        e = dedup(lado + adelante * .15)
        r.append(pe.tubo("adorno_aguja", [q - e * .038, q + e * .038, q + e * .041], (.0014, .0018, .0030), c.liso("adorno_aguja", aguja, .4), 5 if pe.nivel == "cerca" else 3))
    return r


def chonmage(c, nudo=(0, .016, 1.646), largo=.074, ancho=.0104, cinta="#d8d2c4", tipo="liso"):
    """El mechón japonés: el pelo que llegó atrás, untado y atado, se dobla hacia adelante y se acuesta sobre la coronilla afeitada."""
    pe, m = c.pe, c.mat_pelo(tipo)
    if pe.nivel != "cerca":                                          # de lejos es lo que dice que es japonés: que no se pierda
        ancho, largo = ancho * 1.3, largo * 1.25
    p, lado, adelante, n = _marco(c, nudo, (0, .5, .8))
    # sale para atrás y arriba, da la vuelta y queda acostado: la punta casi toca la cabeza
    eje, af = [p - n * .003, p + n * .005, p + n * .0105 + (0, .0015, .0005)], [adelante, adelante, adelante * .6 + n * .4]
    for t in np.linspace(.10, 1, 5):
        q, k = pe.lugar((0, nudo[1] - largo * t, 1.674))
        eje.append(q + k * np.interp(t, (.1, .4, 1), (.0125, .0098, .0048))), af.append(k)
    eje, af = np.array(eje), np.array([dedup(a) for a in af])
    t = np.linspace(0, 1, len(eje))
    an = ancho * np.interp(t, (0, .15, .30, .5, .85, 1), (1.25, .72, .80, .95, 1.10, .92))
    r = [pe.tubo("pelo_chonmage", eje, an, m, 8 if pe.nivel == "cerca" else 5, .55, af, True, (.05, .95))]
    for g in (-1, 0, 1):                                             # la punta, cortada a pincel
        d = dedup(eje[-1] - eje[-2])
        pe.tira(m, np.array([eje[-3], eje[-2], eje[-1], eje[-1] + d * .010]) + lado * g * ancho * .55, np.repeat(af[-1:], 4, 0), ancho * 1.1, TUPIDO, .0045, 3, .0030, (1, 1, .9), (.25, 1), g * .25, .5, .004)
    r.append(_cinta(c, "adorno_cinta", cinta, p, n, lado, adelante, .0065, ancho * 1.0, .0042, .0018))
    return r


def cola(c, nudo=(0, .018, 1.652), largo=.24, ancho=.019, ata=("#8c2b1e",), sube=.026, tipo="liso", inclina=(0, 1.0, 1), atado=.020, mechones=15):
    """Una cola alta: el pelo que llegó al nudo, atado con vueltas de cinta, se abre y cae por atrás de la cabeza hasta la nuca (la de los señores mayas)."""
    pe, m = c.pe, c.mat_pelo(tipo)
    p, lado, adelante, n = _marco(c, nudo, inclina)
    # el eje: sube lo que miden las cintas, se dobla y baja pegado a la cabeza
    q, d, eje, s = p + n * atado * .6, n.copy(), [], 0
    while s < largo * 1.02:
        eje.append(q)
        peso = np.interp(s, (0, sube * .4, sube, sube + .03), (.04, .16, .30, .34))
        d = dedup(d * (1 - peso) + dedup((0, .22, -1.)) * peso)
        q = q + d * .006
        z, w, dist, _ = pe.cerca(q)
        if dist < ancho * .72:
            q, d = z + w * ancho * .72, dedup(d - min(d @ w, 0) * w)
        s += .006
    eje = np.array(eje)
    g = np.gradient(eje, axis=0)
    g /= np.linalg.norm(g, axis=1, keepdims=True)
    arr = np.cross(np.array((1., 0, 0)), g)                          # del eje para afuera de la curva
    s = np.arange(len(eje)) * .006
    grueso = np.interp(s, (0, atado * .5, atado * .8 + .022, largo * .7, largo), (.55, .55, 1, .92, .45))
    e = [pe.repartir(eje, arr, 6)[0], pe.repartir(eje, arr, 6)[1]]
    r = [pe.tubo("pelo_cola", np.concatenate([[p - n * .004], e[0][:-1]]), ancho * np.array((.85, .52, .74, .72, .62, .40)), m, 7 if pe.nivel == "cerca" else 4, .8, (0, .3, 1), False, (0, .8))]
    k = pe.cuantos(mechones, .45)
    for i in range(k):
        a = i / k * TAU + pe.az.uniform(-.15, .15)
        f = np.array((1., 0, 0)) * math.cos(a) + arr * math.sin(a) * .8
        l = int(len(eje) * (1 + pe.az.uniform(-.16, 0)))
        pe.tira(m, (eje + f * (ancho * grueso)[:, None])[:l], f[:l], .0195, TUPIDO, .0006, 8, .0002 + .0010 * (i % 2), (.55, 1.05, .85), (.06, 1), pe.az.uniform(-.15, .15), 1)
    for j, col in enumerate(ata):
        alto = (atado - .002) / len(ata)
        r.append(_cinta(c, "adorno_cinta", col, p, n, lado, adelante, .003 + alto * (j + .5), ancho * .70, alto * .52, .0026))
    return r


def peluca(c, corte=1.476, frente=1.588, alto=.015, hileras=((.004, 14), (.040, 32)), ancho=.0112):
    """La peluca egipcia: trencitas que salen de la coronilla, parejas sobre la frente, y a los costados cuelgan y tapan la oreja. Debajo lleva un forro."""
    pe, m = c.pe, c.mat_pelo("liso")
    polo = (0, -.012, 1.668)
    borde = lambda p0: frente if p0[1] < -.098 else np.interp(p0[1], (-.098, -.088, -.03, .02), (frente - .004, 1.500, 1.498, 1.490))
    orejas = c.p[c.grupos["ears"]]
    ox, cy, cz = np.abs(orejas[:, 0]).max(), orejas[:, 1].mean(), orejas[:, 2].mean()
    abajo = corte + c.ojo[2] - 1.545

    def camino(rumbos, parejo=0.):
        r = []
        for ps, ns in pe.desde_el_polo(polo, rumbos, lambda p0, s, a: p0[2] > borde(p0)):
            if ps[-1][1] > cy - .040:                               # a los costados y atrás, cuelga hasta la mandíbula
                qs, qn, _ = pe.caminar(ps[-1], lambda q, n: np.array((0, 0, -1.)), lambda p0, s, n: False, .01, .004, max(.004, ps[-1][2] - abajo + pe.az.uniform(-parejo, parejo)), .006)
                ps, ns = np.concatenate([ps, qs[1:]]), np.concatenate([ns, qn[1:]])
            for j, q in enumerate(ps):                               # por afuera de la oreja
                k = math.exp(-(max(0, abs(q[1] - cy) - .020) / .040) ** 2) * (1 if q[2] < cz + .012 else math.exp(-((q[2] - cz - .012) / .022) ** 2))
                falta = ox + .0030 - abs(q[0])
                if falta > 0 and abs(q[0]) > .035:
                    ps[j] = q + np.array((math.copysign(falta * k, q[0]), 0, 0))
            for _ in range(8):                                       # sin escalones donde empieza a abrirse
                ps[1:-1] = (ps[:-2] + ps[1:-1] * 2 + ps[2:]) / 4
            cuelga = (ps[:, 2] < cz + .040) & (ps[:, 1] > cy - .055)     # la malla no tiene piel debajo de la oreja: ahí mira para afuera y listo
            ns = ns.copy()
            ns[cuelga] = (ps[cuelga] - pe.centro) * (1, 1, 0)
            ns /= np.linalg.norm(ns, axis=1, keepdims=True)
            r.append((ps, ns))
        return r
    r = [pe.forro("pelo_forro", camino(pe.cuantos(20, .8)), m, alto * .72, 9)]
    for i, (nace, n) in enumerate(hileras):
        n = pe.cuantos(n, .45)
        for j, (ps, ns) in enumerate(camino(list((np.arange(n) + .5 * (i % 2)) / n * TAU), .003)):
            k = int((nace + pe.az.uniform(-.006, .006) * i) / .004)
            if len(ps) - k > 5:
                pe.tira(m, ps[k:], ns[k:], ancho * (1.9 if pe.nivel != "cerca" else 1), TRENZA, alto * .80, None, .001, (.8, 1, 1), (0, min(1, (len(ps) - k) * .004 / .12)), pe.az.uniform(-.06, .06), .95, .030, capa=.0010 * (1 - i) + .0008 * (j % 2))
    return r


def rizos(c, alto=.010, largo=.030, n=88, tipo="rizo", ancho=.0165, abre=1.0):
    """Corto y rizado: caracoles que nacen en toda la cabeza, cada uno para donde quiere, más largos arriba que en las sienes. Debajo, corto=dict(tipo="rizos")."""
    pe, m = c.pe, c.mat_pelo(tipo)
    P = pe.lugar(POLO)[0]
    for p0 in pe.sembrar(pe.cuantos(n), lambda p: (pelo.borde_pelo(p, **pe.linea) > .013) & ~((p[..., 1] > -.068) & (p[..., 1] < -.034) & (p[..., 2] < 1.562))):
        ini, _ = pe.lugar(p0)
        b = pelo.borde_pelo(p0, **pe.linea)
        g = pe.az.normal(0, .8 * abre)
        l = largo * np.interp(b, (0, .015, .05), (.62, .85, 1.1)) * pe.az.uniform(.8, 1.2)

        def rumbo(q, n):
            d = dedup(q - P + np.array((0, 0, -.004)))
            return d * math.cos(g) + np.cross(n, d) * math.sin(g)
        ps, ns, _ = pe.caminar(ini, rumbo, lambda p, s, n: s < l, .1, .003)
        # el caracol se levanta y vuelve a bajar
        pe.tira(m, ps, ns, ancho, SUELTO, alto * np.interp(b, (0, .02, .05), (.35, .8, 1.1)) * pe.az.uniform(.75, 1.25), 4, .0008, (.8, 1.1, .8), (0, 1), pe.az.uniform(-.28, .28), .25, .007)
    return []


# ---------- la barba ----------
def bigote(c, largo=.030, cae=.010, grueso=.0040, tipo="liso", corto=.0095, n=13, col=TUPIDO, peina=1.0):
    """Sale de debajo de la nariz, se abre desde el medio y baja hasta el labio. largo: hasta dónde llega al costado; cae: cuánto baja en las comisuras;
    corto: cuánto miden los pelos en el medio. peina: 0, derecho para abajo; 1, hacia los costados."""
    pe, m = c.pe, _barba(c, tipo)
    ancho = min(largo, .034)
    for s in (1, -1):
        for fila in range(2):
            k = pe.cuantos(n - 2 * fila, .27)
            for j, x in enumerate((np.arange(k) + .30 + .3 * fila) / k):
                ini, _ = pe.lugar((s * x * ancho * .84, -.158 + .55 * x * ancho, 1.4988 - .0066 * x ** 1.6 - .0030 * fila))
                l = (corto * (1 - .30 * x) + (cae + .001) * x ** 2) * pe.az.uniform(.70, 1.18)      # hacia la punta, más fino * (1 if fila == 0 else .8)
                # mechones derechos, que no copien cada bulto del labio
                n0 = dedup((s * .75 * x, -1, .10))
                d = np.array((s * (.22 + 1.15 * x) * peina + pe.az.uniform(-.14, .14), 0, -1.))
                d = dedup(d - (d @ n0) * n0)
                ps = ini + d * (np.linspace(0, 1, 6) * l)[:, None]
                for i, q in enumerate(ps):
                    z, w, dist, _ = pe.cerca(q)
                    ps[i] = q + n0 * max(0, .0012 - dist)
                ns = np.repeat(n0[None], 6, 0) + np.array((0, 0, 1.)) * np.linspace(.12, -.20, 6)[:, None]
                # finos: si son más anchos que largos, se ven como escamas
                pe.tira(m, ps, ns / np.linalg.norm(ns, axis=1, keepdims=True), .0062, col, grueso * .6 * np.interp(x, (0, .25, 1), (.75, 1, .45)), 3, .0002, (1, 1, .55), (0, 1), pe.az.uniform(-.06, .06), .5, .006,
                        vuelta=.22, capa=.0003 * (j % 2) + .0004 * (1 - fila))
    return []


def barba(c, largo=.05, centro=None, alto=.010, tipo="liso", n=15, filas=((0, RALO + SUELTO), (.010, SUELTO), (.022, SUELTO + TUPIDO), (.036, TUPIDO)), recta=0., desde=-1., hasta=1., angosta=0., canas=None, ancho=.0160, tramos=5, fondo=True, suelta=.14):
    """Barba de patilla a patilla. Nace rala en el borde de la mejilla, engorda hacia el mentón, sigue la mandíbula y cuelga. largo: cuánto cuelga en la
    mandíbula; centro: en el mentón. recta (0 a 1): termina pareja, cuadrada. angosta (0 a 1): se junta en punta. desde y hasta: qué parte del borde
    (-1 y 1, las patillas; 0, el mentón). filas: a cuántos metros del borde nace cada hilera, y con qué dibujo."""
    pe, r = c.pe, []
    centro = largo if centro is None else centro
    b = np.array(pelo.BORDE)
    lados = np.concatenate([b * (-1, 1, 1), b[-2::-1]])               # de una patilla a la otra
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(lados, axis=0), axis=1))])
    m = _barba(c, tipo, canas)
    piso = None

    def camino(u, nace, l):
        ini, _ = pe.lugar([np.interp((u + 1) / 2 * d[-1], d, lados[:, k]) for k in range(3)])
        # pegada a la piel hasta que la mandíbula da la vuelta; después cuelga
        ps, ns, k = pe.caminar(ini, lambda q, n: np.array((-q[0] * 1.2 * min(1, abs(u)), -.14, -1.)), lambda p0, s, n: n[2] > -.50 and p0[2] > 1.44, .12, .003, None)
        a = int(nace / .003)
        if a >= len(ps) - 1:
            return None
        qs, qn, _ = pe.caminar(ps[-1], lambda q, n: np.array((0, 0, -1.)), lambda p0, s, n: False, .01, .003, max(l, .003), .003 + alto * .5, .28)
        return np.concatenate([ps[a:], qs[1:]]), np.concatenate([ns[a:], qn[1:]]), len(ps) - a
    cuelga = lambda u: centro + (largo - centro) * min(1, abs(u) / .55) ** 1.4
    if recta:
        piso = min(camino(u, 0, cuelga(u))[0][-1][2] for u in (-.15, 0, .15))

    def tender(u, nace, col, i, capa=None):
        l = cuelga(u) * (1 + pe.az.uniform(-suelta, suelta * .6) * (1 - .7 * recta))
        k = camino(u, nace, l)
        if k is None:
            return None
        ps, ns, pega = k
        if recta:                                                    # llega hasta el piso parejo
            baja = (ps[-1][2] - piso) * recta * max(0, 1 - abs(u) / .85) ** .35
            paso = int(baja / .003)
            if paso > 0:
                ps, ns = np.concatenate([ps, ps[-1] - np.outer(np.arange(1, paso + 1), (0, 0, .003))]), np.concatenate([ns, np.repeat(ns[-1:], paso, 0)])
        t = np.linspace(0, 1, len(ps))
        ps[:, 0] *= 1 - angosta * t ** 1.5 * min(1, len(ps) * .003 / .05)
        return ps, ns * (1, 1, .5)
    if fondo:                                                        # lo que se ve entre mechón y mechón
        for u in np.linspace(max(desde, -.80), min(hasta, .80), max(3, pe.cuantos(round(9 * (hasta - desde) / 2) + 1, .6))):
            k = tender(u, .014, MACIZO, 0)
            if k:
                e = max(3, int(len(k[0]) * .72))
                pe.tira(m, k[0][:e], k[1][:e], .034 if pe.nivel == "cerca" else .022, SUELTO, alto * .55 * (1 - .5 * abs(u)), 4, .0006, (.9, 1, .7), (.0, .75), 0, .8, .012)
    for i, (nace, col) in enumerate(filas):
        k = pe.cuantos(max(3, round((n - i) * (hasta - desde) / 2)), .36)
        for j, u in enumerate(np.linspace(desde, hasta, k)):
            u = u + pe.az.uniform(-.35, .35) * (hasta - desde) / k
            u = float(np.clip(math.copysign(abs(u) ** (1.25 if hasta - desde > 1.2 else 1), u), desde, hasta))     # en el mentón, más juntos
            u = max(-.93, min(.93, u)) if i else u                    # debajo de la oreja no cuelga nada
            z = tender(u, nace + pe.az.uniform(-.003, .003) * (i > 0), col, i)
            if z:
                gordo = alto * (1 - .55 * min(1, abs(u)) ** 1.2) * (.45 + .20 * i)      # la mejilla, rala y chata; el mentón, tupido
                pe.tira(m, z[0], z[1], ancho * (1 - .20 * (i == 0)), RALO + SUELTO if abs(u) > .82 else col, gordo, tramos if i else tramos - 1, .0004, (.85, 1.1, .75), (0, 1), pe.az.uniform(-.10, .10), .85, .014, vuelta=.15, capa=.0009 * (j % 2) + .0006 * (len(filas) - 1 - i))
    return r


# ---------- los adornos ----------
def orejeras(c, radio=.0125, color="#2f7a5a", centro="#d9cfb4", cuelga=0., afuera=0.):
    """Discos de jade en los lóbulos. afuera: cuánto más salen, para el que lleva el pelo por encima de la oreja."""
    pe, r = c.pe, []
    lob = np.nonzero(c.grupos["ears"])[0]
    k_ = (12, 8) if pe.nivel == "cerca" else (6, 4)
    for s in (-1, 1):
        k = lob[(c.p0[lob, 0] * s > .060)]
        p = c.p[k[np.argmin(c.p0[k, 2])]] + (s * .002, -.001, -.003)
        e = dedup((s, -.35, .05))
        p = p + e * afuera
        r.append(pe.tubo("adorno_orejera", [p, p + e * .0035, p + e * .006], np.array((.55, 1, .92)) * radio, c.liso("adorno_jade", color, .3), k_[0]))
        r.append(pe.tubo("adorno_orejera_c", [p + e * .0055, p + e * .0085], np.array((.42, .36)) * radio, c.liso("adorno_perla", centro, .35), k_[1]))
    return r


def altura_vincha(z=1.600, baja=0.):
    return lambda y: z - baja * np.clip((y + .14) / .17, 0, 1)


def vincha(c, z=1.600, baja=0., color="#7a2f22", alto=.006, grueso=.0016, separa=None, aspero=.8, metal=False, abajo=()):
    """Una vincha que da toda la vuelta, apretada sobre el pelo. z: a qué altura en la frente; baja: cuánto más abajo (o arriba) va atrás."""
    m = c.liso("adorno_vincha", color, aspero, 1.0 if metal else 0.0)
    return [c.pe.aro("adorno_vincha", altura_vincha(z, baja), m, alto, grueso, abajo)]


def curva_isicoco(c, z=1.652, baja=.006, centro=-.036, n=36):
    """Por dónde pasa el aro, en la cabeza neutra."""
    r = []
    for x in np.arange(n) / n * TAU:
        d = np.array((math.sin(x), -math.cos(x), 0))
        q, *_ = c.neutro().ray_cast(v3(np.array((0, centro, z - baja * math.cos(x))) + d * .3), v3(-d))
        r.append(np.array(q))
    return np.array(r)


def isicoco(c, z=1.652, baja=.006, radio=.0050, color="#0b0908", centro=-.036, hundido=.66):
    """El aro de los hombres casados: pelo, fibra y cera, cosido al cuero cabelludo y lustrado. hundido: cuánto queda metido en las motas."""
    pe = c.pe
    m = c.liso("adorno_isicoco", color, .30)
    p0 = curva_isicoco(c, z, baja, centro, 28 if pe.nivel == "cerca" else 14)
    eje, af = zip(*[pe.lugar(p) for p in p0])
    af = pelo.parejo(np.array(af), 3)                                 # un óvalo, no las ondas de la malla
    af /= np.linalg.norm(af, axis=1, keepdims=True)
    return [pe.anillo("adorno_isicoco", pelo.parejo(np.array(eje), 3) + af * radio * (1 - 2 * hundido), af, radio * 1.15, radio, m, 6 if pe.nivel == "cerca" else 4)]


def trenzado(c, largo=.150, ancho=.0172, alto=.0085, costado=(9, 7, 5), nuca=(7, 6), raya=.004, suelto=.20, abre=.020, tipo="motas"):
    """El pelo zulú de la lámina de 1997: trencitas que salen de una raya al medio, despejan la frente, bajan por delante y por detrás de la oreja y caen hasta el hombro.
    largo: cuánto cuelgan desde la oreja. costado y nuca: cuántas de cada lado y atrás, de la capa de arriba a la de abajo. abre: cuánto se separan hacia la punta."""
    pe, m = c.pe, c.mat_pelo(tipo)
    r = [pe.casquete(m, (0, -.030, 1.670), lambda p0, s, a: pelo.borde_pelo(p0, **pe.linea) > .006, alto * .55, 20, 6)]
    # de dónde sale cada una, sobre la raya, y por dónde pasa a la altura de la oreja: de la sien a la nuca
    RAYA = np.array(((-.124, 1.620), (-.100, 1.645), (-.060, 1.668), (-.020, 1.672), (.012, 1.660)))
    OREJA = np.array(((.0700, -.093, 1.566), (.0755, -.080, 1.552), (.0800, -.050, 1.560), (.0770, -.030, 1.552), (.0640, -.008, 1.528)))
    NUCA = np.array(((-.056, .000, 1.505), (0, .014, 1.492), (.056, .000, 1.505)))
    en = lambda tabla, u: np.array([np.interp(u * (len(tabla) - 1), np.arange(len(tabla)), tabla[:, k]) for k in range(tabla.shape[1])])
    cy = c.p[c.grupos["ears"]][:, 1].mean()
    ox = np.abs(c.p[c.grupos["ears"]][:, 0]).max()

    def camino(S, E, sube, cuelga, n=14):
        """Sobre la cabeza de S a E, arqueado para atrás y arriba, y de ahí cuelga."""
        ps, ns = [], []
        for t in np.linspace(0, 1, n):
            q = S + (E - S) * t + np.array((0, .45, 1.)) * sube * math.sin(math.pi * t)
            d = dedup(q - pe.centro0)
            q, *_ = pe.neutro.ray_cast(v3(pe.centro0 + d * .3), v3(-d))
            p, w = pe.lugar(np.array(q))
            ps.append(p), ns.append(w)
        qs, qn, _ = pe.caminar(ps[-1], lambda q, w: np.array((0, 0, -1.)), lambda p0, s, w: False, .01, .004, max(.01, cuelga), .005, .30)
        ps, ns = np.concatenate([ps, qs[1:]]), np.concatenate([ns, qn[1:]])
        lado = np.sign(E[0])
        for j, q in enumerate(ps):                                   # por afuera de la oreja
            k = math.exp(-(max(0, abs(q[1] - cy) - .014) / .012) ** 2) * (abs(q[0]) > .035)
            ps[j] = q + np.array((lado * max(0, ox + .0015 - abs(q[0])) * k * np.clip((c.ojo[2] + .035 - q[2]) / .02, 0, 1), 0, 0))
        for _ in range(5):
            ps[1:-1] = (ps[:-2] + ps[1:-1] * 2 + ps[2:]) / 4
        baja = ps[:, 2] < c.ojo[2] + .012
        ns[baja] = (ps[baja] - pe.centro) * (1, 1, 0)
        return ps, ns / np.linalg.norm(ns, axis=1, keepdims=True)

    def poner(S, E, sube, l, capa, k):
        ps, ns = camino(np.array(S, float), np.array(E, float), sube, l * (1 + pe.az.uniform(-suelto, suelto * .6)))
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ps, axis=0), axis=1))])
        # cada una ondea apenas a su manera: que no sea una cortina
        b = np.cross(ns, np.gradient(ps, axis=0))
        b /= np.maximum(np.linalg.norm(b, axis=1, keepdims=True), 1e-9)
        suelta = np.clip((s - s[-1] + l) / l, 0, 1)
        ps = ps + b * ((.0045 * np.sin(s / .060 * TAU + pe.az.uniform(0, TAU)) + pe.az.uniform(-.014, .014) * suelta) * np.clip(suelta * 4, 0, 1))[:, None]
        ps = ps + ns * (1, 1, 0) * (abre * pe.az.uniform(.1, 1.1) * suelta ** 1.3 * (1 - .35 * capa / .0024))[:, None]
        pe.tira(m, ps, ns, ancho * (1.75 if pe.nivel != "cerca" else 1), TRENZA, alto, math.ceil(s[-1] / .027) + 1, .0010, (.80, 1.05, .70), (0, min(1.6, s[-1] / .13)), pe.az.uniform(-.22, .22), .9, .022, vuelta=.22, capa=capa + .0012 * (k % 2))
    for s in (1, -1):
        for i, n in enumerate(costado):
            k = pe.cuantos(n, .42)
            for j, u in enumerate((np.arange(k) + (.10, .55, .30)[i]) / k):
                y, z = en(RAYA, u * .96)
                poner((s * (raya + .012 * i), y + .004 * i, z), en(OREJA, u) * (s, 1, 1), .026 * (1 - u) + .004, largo * np.interp(u, (0, .4, 1), (.92, 1, .90)) - .014 * i, .0024 * max(0, 1 - i), j)
    for i, n in enumerate(nuca):
        k = pe.cuantos(n, .45)
        for j, u in enumerate((np.arange(k) + .5) / k):
            poner((.030 * (u - .5), .012, 1.658), en(NUCA, u), .002, largo * .66 - .012 * i, .0024 * (1 - i), j)


# ---------- la melena corta, y lo que la acompaña ----------
    return r


def melena(c, corte=1.497, frente=1.612, alto=.012, hileras=((.004, 13), (.030, 24), (.058, 26)), ancho=.023, tipo="liso", parejo=.004, atras=1.480, abre=.0045, cenida=(1.590, 1.642)):
    """Lacio y corto, a la altura de la mandíbula, cortado derecho: cae de la coronilla, despeja la frente y tapa las orejas (la lámina maya). Pensado para llevar encima una vincha.
    corte: a qué altura termina a los costados, y atras, en la nuca; frente: dónde nace adelante, que lo tapa la vincha; cenida: entre qué alturas la vincha lo aplasta. Alturas de la cabeza neutra."""
    pe, m = c.pe, c.mat_pelo(tipo)
    if cenida:
        pe.aprieta = lambda p0: 1 - .76 * float(np.clip(min(p0[2] - cenida[0], cenida[1] - p0[2]) / .010 + .5, 0, 1))
    polo = (0, -.006, 1.668)
    borde = lambda p0: frente if p0[1] < -.100 else np.interp(p0[1], (-.100, -.090, -.03, .02), (frente - .006, 1.520, 1.505, 1.490))
    orejas = c.p[c.grupos["ears"]]
    ox, cy, cz = np.abs(orejas[:, 0]).max(), orejas[:, 1].mean(), orejas[:, 2].mean()
    dz = c.ojo[2] - 1.545

    def camino(rumbos, suelto=0.):
        r = []
        for ps, ns in pe.desde_el_polo(polo, rumbos, lambda p0, s, a: p0[2] > borde(p0)):
            if ps[-1][1] > cy - .046:                               # a los costados y atrás, cuelga
                hasta = np.interp(ps[-1][1], (cy - .03, .02), (corte, atras)) + dz
                qs, qn, _ = pe.caminar(ps[-1], lambda q, n: np.array((0, 0, -1.)), lambda p0, s, n: False, .01, .004, max(.004, ps[-1][2] - hasta + pe.az.uniform(-suelto, suelto)), .006)
                ps, ns = np.concatenate([ps, qs[1:]]), np.concatenate([ns, qn[1:]])
            for j, q in enumerate(ps):                               # por afuera de la oreja, y ahí sigue derecho
                k = math.exp(-(max(0, abs(q[1] - cy) - .022) / .034) ** 2) * (1 if q[2] < cz + .012 else math.exp(-((q[2] - cz - .012) / .026) ** 2))
                falta = ox + abre - abs(q[0])
                if falta > 0 and abs(q[0]) > .035:
                    ps[j] = q + np.array((math.copysign(falta * k, q[0]), 0, 0))
            for _ in range(8):
                ps[1:-1] = (ps[:-2] + ps[1:-1] * 2 + ps[2:]) / 4
            cuelga = (ps[:, 2] < cz + .040) & (ps[:, 1] > cy - .055)
            ns = ns.copy()
            ns[cuelga] = (ps[cuelga] - pe.centro) * (1, 1, 0)
            ns /= np.linalg.norm(ns, axis=1, keepdims=True)
            r.append((ps, ns))
        return r
    r = [pe.forro("pelo_forro", camino(pe.cuantos(20, .8)), m, alto * .42, 9)]
    for i, (nace, n) in enumerate(hileras):
        n = pe.cuantos(n, .42)
        for j, (ps, ns) in enumerate(camino(list((np.arange(n) + pe.az.uniform(-.22, .22, n) + .41 * i) / n * TAU), parejo)):
            k = int((nace + pe.az.uniform(-.008, .008) * (i > 0)) / .004)
            if len(ps) - k > 5:
                pe.tira(m, ps[k:], ns[k:], ancho * (1 if pe.nivel == "cerca" else 1.12), TUPIDO, alto, None, .001, (.70, 1.05, .95), (.02 if i == 0 else 0, 1), pe.az.uniform(-.09, .09), .82, .030, capa=.0012 * (len(hileras) - 1 - i) + .0009 * (j % 2))
    return r


def colgantes(c, desde=(.0790, -.070, 1.610), largo=.115, color="#d9d2c0", nudos="#3d6f63", lados=(1,)):
    """La tira blanca de algodón que al soldado maya le cuelga de la vincha, delante de la oreja, con sus cuentas (el ícono de 1997). lados: 1, a su izquierda."""
    pe, r = c.pe, []
    ox = np.abs(c.p[c.grupos["ears"]][:, 0]).max()
    for s in lados:
        p, _ = pe.lugar(np.array(desde) * (s, 1, 1))
        x = max(abs(p[0]) + .012, ox + .016)
        z = np.linspace(0, -largo, 6)
        eje = np.stack([s * (x + .002 * np.sin(np.arange(6) * 1.3)), p[1] + 0 * z, p[2] + z], 1)
        r.append(pe.tubo("adorno_tira", eje, np.array((.0080, .0115, .0105, .0115, .0110, .0135)), c.liso("adorno_tira", color, .9), 6 if pe.nivel == "cerca" else 4, .45, (s, 0, 0)))
        for q in (1, 3):
            r.append(pe.tubo("adorno_cuenta", [eje[q] + (0, 0, .006), eje[q] + (0, 0, .003), eje[q] - (0, 0, .003), eje[q] - (0, 0, .006)], (.0090, .0135, .0135, .0090), c.liso("adorno_cuenta", nudos, .35), 6 if pe.nivel == "cerca" else 4))
    return r
