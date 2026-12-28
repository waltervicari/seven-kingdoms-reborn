"""Las partes de las casas mayas: el techo de palma a vetas, la pared de palos, la terraza con su cornisa y su escalera, las orejas y la olla de la punta.
Las usan viviendas.py y las variantes de los edificios. Importar después de etnia.abrir().

De los dibujos de 1997 salen la silueta (planta redonda, techo de palma hinchado, con vetas claras y casi negras que bajan de la punta al alero, el anillo
claro del borde, las dos orejas pardas y el boquete oscuro de las casas medianas), la pared de palos parados y el pie de piedra. De la historia, cómo se
hacía y se hace en Yucatán: planta redondeada en las puntas, palos parados con o sin barro y cal, hojas de guano dobladas sobre varas, una olla boca abajo
en la punta para que no entre el agua, y las casas de una familia juntas sobre una misma terraza.
Medidas en casilleros, frente al sur (-Y), Z arriba. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import contextlib
import math
from types import SimpleNamespace

from mathutils import Matrix

import malla
import objetos as ob
from malla import ARRIBA, V, alto_reg, ancho_reg, pieza, por, ruido, terna, uvr

# ---------- tonos: multiplican a la franja, de 0 a 2 ----------
CREMA, DORADA, MIEL, VIEJA = (1.40, 1.23, .93), (1.50, 1.12, .58), (1.32, 1.04, .66), (.76, .65, .49)      # palma
OLIVA, PARDA, ROJIZA = (.40, .35, .20), (.50, .32, .20), (.62, .36, .25)                                      # la punta y las orejas
PALO, PALO_OSCURO, PALOS = (1.02, .84, .70), (.50, .38, .30), (1.95, 1.85, 1.72)                                                           # madera
CAL, SASCAB, PIEDRA, GRIS = (1.30, 1.26, 1.16), (1.22, 1.14, .98), (1.12, 1.08, .98), (.80, .80, .78)      # estuco, piso de tierra blanca y piedra
BARRO, HUMO = (1.0, .84, .72), (.60, .50, .46)                                                                  # ollas


@contextlib.contextmanager
def puesto(m, x=0.0, y=0.0, z=0.0, giro=0.0, esc=1.0):
    """Lo que se modela adentro queda corrido y girado (en grados)."""
    M = m.M
    m.M = M @ ob.en(x, y, giro, z, esc)
    try:
        yield
    finally:
        m.M = M


# ---------- la planta: un rectángulo de esquinas redondas. r = la mitad del lado, una casa de puntas redondas; A = B = r, una redonda ----------
def contorno(A, B, r):
    """Devuelve el largo del borde y en(s): el punto a esa distancia y para dónde mira. Arranca atrás, al medio, y pasa por el oeste, el frente y el este."""
    r = min(r, A, B)
    a, b, q = A - r, B - r, math.pi * r / 2
    tramos = [("l", a, (0, B), (-1, 0), (0, 1)), ("a", q, (-a, b), 90), ("l", 2 * b, (-A, b), (0, -1), (-1, 0)), ("a", q, (-a, -b), 180), ("l", 2 * a, (-a, -B), (1, 0), (0, -1)),
              ("a", q, (a, -b), 270), ("l", 2 * b, (A, -b), (0, 1), (1, 0)), ("a", q, (a, b), 0), ("l", a, (a, B), (-1, 0), (0, 1))]
    L = sum(t[1] for t in tramos)

    def en(s):
        s = s % L
        for k, t in enumerate(tramos):
            if s <= t[1] or k == len(tramos) - 1:
                break
            s -= t[1]
        if t[0] == "l":
            return V((t[2][0] + t[3][0] * s, t[2][1] + t[3][1] * s, 0)), V((*t[4], 0))
        an = math.radians(t[3]) + s / max(1e-6, r)
        n = V((math.cos(an), math.sin(an), 0))
        return V((*t[2], 0)) + n * r, n
    return L, en


def frente(L, x=0.0):
    """A cuánto del arranque queda el frente, corrido x hacia el este. El este está a tres cuartos; el oeste, a un cuarto."""
    return L / 2 + x


# ---------- el techo ----------
def techo_palma(m, A, B, r, ze, zr, cumbre=0.0, tono=CREMA, panza=.30, relieve=.030, vetas=.175, esp=.072, punta=.055, corona=.24, oscuras=.24, collar=True, sem=1.0, pisos=4, flecos=1.0,
                hasta=0.0, abajo=.72):
    """Techo de hojas de palma. A, B y r son la planta del alero (contorno()); ze el alero y zr la punta; cumbre = media cumbrera, a lo largo de X.
    panza = cuánto se hincha. vetas = ancho de cada mazo de hojas: entre uno y otro queda una canaleta oscura. oscuras = cuántos mazos son de palma vieja y negra.
    corona = qué parte de arriba está ahumada. collar = el anillo claro y grueso del alero. hasta > 0: un techo cortado (la falda de abajo de otro piso).
    Devuelve sobre(s, t, e): el punto a esa distancia del borde y a esa altura (t = 0 la punta, 1 el alero), y para dónde mira; L, el largo del borde."""
    L, en = contorno(A, B, r)
    H, t0 = zr - ze, terna(tono)
    N = max(6, round(L / vetas))
    negro = [False] * N                        # los mazos de palma vieja: angostos, casi negros y nunca dos juntos, como las vetas de los dibujos
    for i in range(1, N):
        negro[i] = not negro[i - 1] and m.r.random() < oscuras * 1.35
    an = [m.r.uniform(.40, .62) if g else m.r.uniform(.72, 1.42) for g in negro]
    cortes, q = [0.0], sum(an)
    for a in an:
        cortes.append(cortes[-1] + a / q * L)
    mazo = [m.r.uniform(.72, 1.22) * (.085 if g else 1) for g in negro]
    fondo = [m.r.uniform(.03, .17) for _ in range(N)] + [0]
    fondo[N] = fondo[0]
    ladea = [m.r.uniform(-.35, .35) * vetas for _ in range(N)] + [0]
    ladea[N] = ladea[0] = 0

    def base(s, t):
        p, n = en(s)
        c = V((min(cumbre, max(-cumbre, p.x * (1 if cumbre else 0))), 0, 0))
        d = p - c
        R = d.length
        f = (1 - panza) * t + panza * t * t
        df = (1 - panza) + 2 * panza * t
        q = min(punta, R * .5)                 # en un techo angosto, las puntas de la cumbrera quedan cerca del alero
        k = q / R + (1 - q / R) * t
        dd = d / R
        nn = V((dd.x * H * df / (R - q), dd.y * H * df / (R - q), 1)).normalized()
        return c + d * k + ARRIBA * (zr - H * f), nn

    def sobre(s, t, e=0.0):
        p, nn = base(s, t)
        k = min(1.0, t * 5)
        return p + nn * (e + k * (.014 * ruido(p, 3.1, sem) + .007 * ruido(p, 7.0, sem + 2))), nn
    # el largo de la caída, para leer la palma sin estirarla
    S = sum((base(L / 2, (i + 1) / 8)[0] - base(L / 2, i / 8)[0]).length for i in range(8))
    al, u0 = min(S, alto_reg("palma") - .014), m.r.uniform(0, 4)
    xs, hs, ks = ((0, .34, .74), (0, 1.0, .9), (0, 1.12, .95)) if malla.BAJO else ((0, .14, .42, .70, .88), (0, .62, 1.0, .92, .55), (0, .66, 1.10, 1.02, .58))
    col = []                                   # las columnas: (distancia, cuánto sale, cuánta luz, qué canaleta y cuánto le pesa, mazo)
    for i in range(N):
        for x, h, k in zip(xs, hs, ks):
            col.append((cortes[i] + (cortes[i + 1] - cortes[i]) * x, h, k if x else None, i))
    col.append((L, 0, None, N))
    niveles = [(hasta, 1.0, 3)] if malla.BAJO else [(hasta + (1 - hasta) * i / pisos, hasta + (1 - hasta) * (i + 1) / pisos, 2) for i in range(pisos)]
    if collar:
        niveles = [(a, min(b, .84), n) for a, b, n in niveles if a < .80] + [(.80, 1.0, 1 if malla.BAJO else 2)]
    diente = [m.r.uniform(-1, 1) for _ in range(len(col))]
    diente[-1] = diente[0]
    borde = []
    for q, (ta, tb, nt) in enumerate(niveles):
        ult = q == len(niveles) - 1
        sale = .036 if ult and collar else .016
        mete = 0 if malla.BAJO or not q else min(.07, ta - hasta)

        def f(i, j):
            s, h, k, z = col[i]
            v = j / nt
            t = ta + (tb - ta + mete) * v - mete          # cada hilada nace debajo de la de arriba
            if j == nt and not malla.BAJO:
                t += (.022 if ult else .035) * diente[i]
            w = min(1.0, .25 + t * 1.1)
            s += (ladea[z % (N + 1)] if k is None else (ladea[z] + ladea[z + 1]) / 2) * (t - 1) * .5
            p, nn = sobre(s, t, relieve * h * w + sale * (v if not ult or not collar else min(1, .4 + v)))
            lu = fondo[z] if k is None else k * mazo[z]
            lu *= 1 + .08 * ruido(p, 3.4, sem + 5)
            if corona and t < corona:
                g = (1 - t / corona) ** .7 * .85
                c = tuple(a * lu * (1 - g) + o * (.55 + .45 * lu) * g for a, o in zip(t0, OLIVA))
            else:
                c = por(t0, lu * ((1.36 if ult and collar else .88) + .08 * v) * (1 if j or not q or malla.BAJO else .40))
            return m.vert(p, nn, uvr("palma", u0 + s, .006 + al * min(1, t)), c)
        ids = [[f(i, j) for j in range(nt + 1)] for i in range(len(col))]
        for a, b in zip(ids, ids[1:]):          # las normales, de la forma hinchada de cada mazo
            for j in range(nt):
                m.tri(a[j], b[j], b[j + 1])
                m.tri(a[j], b[j + 1], a[j + 1])
        _normales(m, ids)
        if ult:
            borde = [(m.P[r[-1]].copy(), col[i], c) for i, r in enumerate(ids) for c in (m.C[r[-1]],)]
        elif not malla.BAJO:                    # el canto de cada hilada, en sombra
            for a, b in zip(ids, ids[1:]):
                p, p2 = m.P[a[-1]], m.P[b[-1]]
                nn = (m.N[a[-1]] + m.N[b[-1]]).normalized()
                _crudo(m, [p, p2, p2 - nn * .020, p - nn * .020], [uvr("palma", u0 + col[0][0] + x, y) for x, y in ((0, .93), (.05, .93), (.05, .97), (0, .97))], V((nn.x, nn.y, -.2)), por(t0, .34))
                for _ in range(max(1, round((p2 - p).length / .024 * flecos))):      # y las puntas de las hojas, que lo rompen
                    o, w, l = p.lerp(p2, m.r.random()) - nn * .004, m.r.uniform(.006, .012), m.r.uniform(.030, .075)
                    baja_ = (m.P[a[-1]] - m.P[a[0]]).normalized()
                    lat = baja_.cross(nn).normalized()
                    g, uu = (baja_ + lat * m.r.uniform(-.22, .22) + nn * m.r.uniform(-.10, .06)).normalized(), m.r.uniform(0, 4)
                    k = m.r.uniform(.55, 1.05) * (.5 + .5 * min(1, m.C[a[-1]][0]))
                    _crudo(m, [o - lat * w, o + lat * w, o + g * l], [uvr("palma", uu, .90), uvr("palma", uu + w * 2, .90), uvr("palma", uu + w, .97)], nn, por(t0, k))
    # el alero: lo grueso, con las puntas de las hojas, y la cara de abajo
    M1 = m.M.inverted()
    pb = [(M1 @ p, c, t) for p, c, t in borde]
    tierra = por(t0, .30)
    for (p, c, tn), (p2, c2, tn2) in zip(pb, pb[1:]):
        cc = V((min(cumbre, max(-cumbre, p.x)) if cumbre else 0, 0, 0))
        d = V((p.x - cc.x, p.y - cc.y, 0)).normalized()
        d2 = V((p2.x - cc.x, p2.y - cc.y, 0)).normalized()
        a, b = p - ARRIBA * esp - d * esp * .55, p2 - ARRIBA * esp - d2 * esp * .55
        u = u0 + c[0]
        m.cara([p, p2, b, a], [uvr("palma", u, al - .07), uvr("palma", u + (p2 - p).length, al - .07), uvr("palma", u + (p2 - p).length, al), uvr("palma", u, al)], d + d2, [por(tn, .95), por(tn2, .95), por(t0, .40), por(t0, .40)])
        e, e2 = (V((o.x, o.y, 0)) - f * min(.20, .7 * math.hypot(o.x - g.x, o.y - g.y)) for o, f, g in ((p, d, cc), (p2, d2, cc)))
        zz = ze + min(.20, .20 * H / max(.05, min(A, B))) * abajo - esp
        m.cara([a, b, e2 + ARRIBA * zz, e + ARRIBA * zz], [uvr("tabla", *x) for x in ((.1, .02), (.2, .02), (.2, .16), (.1, .16))], -ARRIBA, (.30, .26, .22))
        if flecos and not (malla.BAJO and c[2] is None):
            for _ in range(1 if malla.BAJO else max(1, round((p2 - p).length / .022 * flecos))):
                o = p.lerp(p2, m.r.random())
                w, l = (.030, m.r.uniform(.055, .095)) if malla.BAJO else (m.r.uniform(.007, .013), m.r.uniform(.035, .085))
                lat = (p2 - p).normalized()
                g = (d * m.r.uniform(.25, .75) - ARRIBA + lat * m.r.uniform(-.35, .35)).normalized()
                uu, k = m.r.uniform(0, 4), m.r.uniform(.70, 1.18)
                m.cara([o - lat * w, o + lat * w, o + g * l], [uvr("palma", uu, .90), uvr("palma", uu + w * 2, .90), uvr("palma", uu + w, .97)], d + ARRIBA * .4, [por(t0, k)] * 2 + [por(t0, k * .8)])
    del tierra
    return SimpleNamespace(sobre=sobre, L=L, ze=ze, zr=zr, tono=t0, cumbre=cumbre, A=A, B=B)


def _crudo(m, pts, uvs, hacia, c):
    """Una cara con puntos que ya están en su lugar final, sacados de m.P y m.N."""
    M = m.M
    m.M = Matrix.Identity(4)
    m.cara(pts, uvs, hacia, c)
    m.M = M


def _normales(m, ids):
    """Las normales de una grilla ya hecha, que da la vuelta entera: suaves, y sin costura donde se cierra."""
    n = len(ids) - 1
    for i in range(n + 1):
        for j in range(len(ids[0])):
            a = m.P[ids[(i + 1) % n if i + 1 > n else i + 1][j]] - m.P[ids[i - 1 if i else n - 1][j]]
            b = m.P[ids[i][min(j + 1, len(ids[0]) - 1)]] - m.P[ids[i][max(j - 1, 0)]]
            c = a.cross(b)
            if c.length > 1e-10:
                c.normalize()
                m.N[ids[i][j]] = c if c.dot(m.N[ids[i][j]]) > 0 else -c


@pieza
def olla_punta(m, p, r=.066, tono=(.52, .40, .32), reino=False):
    """La punta de un techo redondo: el atado de palma y, encima, una olla vieja boca abajo. reino = el atado va envuelto en una tela del reino."""
    p = V(p)
    m.torno(p, [(r * 1.75, -.095), (r * 1.55, -.020), (r * 1.05, .035), (r * .70, .060)], 12, "palma", OLIVA)
    if reino:
        tela_vuelta(m, p, [(r * 1.92, -.100), (r * 1.72, -.022), (r * 1.20, .034)])
    else:
        m.torno(p + ARRIBA * .004, [(r * 1.42, -.012), (r * 1.52, .002), (r * 1.34, .014)], 12, "cuerda", (.80, .62, .42))
    m.torno(p + ARRIBA * .034, [(r * 1.02, 0), (r * 1.08, .012), (r * .86, .026), (r * 1.10, .055), (r * 1.02, .095), (r * .60, .125), (.002, .134)], 11, "arcilla", tono)


@pieza
def tela_vuelta(m, c, perfil, n=16, reg="manta"):
    """Una tela del reino que da la vuelta entera. perfil = tres (radio, altura), de abajo hacia arriba."""
    n = 8 if malla.BAJO else n
    w, h = ancho_reg(reg) - .06, .16
    for k in range(2):
        def f(i, j):
            a = math.pi * (k + i / (n // 2))
            rr = perfil[j][0] + .004 * math.sin(a * 5)
            return V(c) + V((math.cos(a) * rr, math.sin(a) * rr, perfil[j][1])), uvr(reg, .03 + w * i / (n // 2), .235 + h * (1 - j / 2)), 1.0 if j else .85
        m.grilla(lambda i, j: (lambda q: (q[0], q[1], terna(q[2])))(f(i, j)), n // 2, 2, hacia=lambda p: V((p[0] - c[0], p[1] - c[1], .4)))


@pieza
def cumbrera(m, x0, x1, z, r=.055, tono=OLIVA, cruces=5, y=0.0, reino=False):
    """La cumbrera de una casa larga: un rollo de palma vieja, apretado con palos cruzados. reino = una tela del reino echada encima."""
    n, k = (3, 4) if malla.BAJO else (9, 8)
    L, u0 = x1 - x0, m.r.uniform(0, 3)

    def f(i, j):
        t, a = i / n, math.pi * (1.24 * j / k - .12)
        q = r * (1 + .16 * ruido((t * 6, a, u0), 1.4) + .10 * (i % 2)) * (1 + .10 * abs(2 * t - 1))
        return V((x0 + L * t, y + math.cos(a) * q * 1.35, z + math.sin(a) * q + .010 * abs(2 * t - 1) ** 2)), uvr("palma", u0 + L * t, .52 + .36 * abs(2 * j / k - 1)), por(tono, .60 + .55 * math.sin(max(0, a)))
    m.grilla(f, n, k, hacia=lambda p: V((0, p[1] - y, p[2] - z + .02)))
    for sg, x in ((-1, x0), (1, x1)):
        m.cara([f(0 if sg < 0 else n, j)[0] for j in range(k + 1)], [uvr("corte", .1 + .01 * j, .02 + .04 * (j % 2)) for j in range(k + 1)], (sg, 0, 0), por(tono, .8))
    if reino:
        w = L * .56
        kk = 4 if malla.BAJO else 8

        def g(i, j):
            t, a = i / (2 if malla.BAJO else 6), math.pi * (1.20 * j / kk - .10)
            q = r * 1.16 + .004 * math.sin(t * 14)
            return V((x0 + L / 2 + w * (t - .5), y + math.cos(a) * q * 1.42, z + math.sin(a) * q)), uvr("manta", .05 + (ancho_reg("manta") - .1) * t, .04 + (alto_reg("manta") - .08) * j / kk), (1, 1, 1)
        m.grilla(g, 2 if malla.BAJO else 6, kk, hacia=lambda p: V((0, p[1] - y, p[2] - z + .02)))
    for i in range(cruces):
        if reino and .2 < (i + .5) / cruces < .8:
            continue
        x = x0 + L * (i + .5) / cruces
        for sg in (-1, 1):
            m.tubo((x - .02 * sg, y + sg * r * 1.9, z - r * 1.0), (x + .02 * sg, y - sg * r * .62, z + r * 1.42), .010, .008, 5, tono=por(PALO, 1.1), caps=(False, not malla.BAJO))


@pieza
def oreja(m, p, hacia, alto=.17, r=.062, tono=ROJIZA):
    """La oreja del dibujo: el mazo de hojas que sobra en la punta de la cumbrera, atado y abierto arriba como un penacho."""
    p, e = V(p), V(hacia).normalized()
    a = e.orthogonal().normalized()
    G = Matrix((a, e.cross(a), e)).transposed()
    n = 9
    u0 = m.r.uniform(0, 3)
    m.torno(p, [(r * 1.05, -.05), (r * .72, alto * .26), (r * .66, alto * .36), (r * 1.06, alto * .70), (r * 1.18, alto * .96)], n, "palma", tono, giro=G)
    m.torno(p, [(.002, alto * .62), (r * .60, alto * .70), (r * 1.10, alto * .95)][::-1], n, "palma", por(tono, .22), giro=G)
    m.torno(p + e * (alto * .30), [(r * .74, -.014), (r * .90, 0), (r * .74, .014)], n, "cuerda", (.86, .68, .48), giro=G)
    k = 7 if malla.BAJO else 21
    for i in range(k):
        an = 2 * math.pi * (i + m.r.uniform(-.2, .2)) / k
        d = G @ V((math.cos(an), math.sin(an), 0))
        o, w = p + e * (alto * .86) + d * (r * 1.02), r * (.62 if malla.BAJO else .34)
        f = o + (e + d * m.r.uniform(.2, .75)).normalized() * (alto * m.r.uniform(.28, .52))
        lat = d.cross(e).normalized()
        for s in (1, -1):
            m.cara([o - lat * w, o + lat * w, f], [uvr("palma", u0, .86), uvr("palma", u0 + w, .86), uvr("palma", u0 + w / 2, .97)], d * s, por(tono, m.r.uniform(.85, 1.25)))


@pieza
def boquete(m, t, s, h=.44, ancho=.17, tono=None):
    """El respiradero del humo: un triángulo negro en la palma, bajo dos hojas que hacen de techito. s = a cuánto del arranque; h = a qué altura (t de sobre)."""
    p, n = t.sobre(s, h, .030)
    q, _ = t.sobre(s, h - .22, .030)
    sube = (q - p).normalized()
    fuera = V((n.x, n.y, 0)).normalized()
    lat = ARRIBA.cross(fuera)
    tono = por(tono or t.tono, .62)
    a, b = p - lat * ancho * .5 + fuera * .030, p + lat * ancho * .5 + fuera * .030
    c = p + ARRIBA * ancho * .82 + fuera * .045
    m.cara([a, b, c], [uvr("hueco", .1, .02), uvr("hueco", .3, .02), uvr("hueco", .2, .10)], fuera, (.7, .7, .7))
    fin = p + sube * (ancho * 1.05)
    e = .024
    for o, sg in ((a, -1), (b, 1)):
        aa, cc = o + lat * sg * .034 + fuera * .045 - ARRIBA * .015, c + fuera * .055 + ARRIBA * .026
        for off, dd, k in ((0, 1, 1.0), (-e, -1, .4)):
            nn = (cc - aa).cross(fin - aa).normalized()
            nn = nn if nn.z > 0 else -nn
            m.cara([aa + nn * off, cc + nn * off, fin + nn * (off + .02)], [uvr("palma", .3, .55), uvr("palma", .5, .55), uvr("palma", .4, .85)], nn * dd, por(tono, k))
        m.cara([aa, cc, cc - ARRIBA * e * 1.3, aa - ARRIBA * e * 1.3], [uvr("palma", .3, .90), uvr("palma", .5, .90), uvr("palma", .5, .96), uvr("palma", .3, .96)], fuera, por(tono, .95))


# ---------- paredes ----------
@pieza
def pared(m, A, B, r, z0, z1, reg="varas", tono=PALOS, cx=0.0, cy=0.0, sombra=.72, postes=0, sin=(), libre=((.5, .06),)):
    """Una pared a lo largo de un contorno, entera: las puertas van encima (puerta()). sombra = la luz que le queda debajo del alero.
    postes = horcones que asoman, menos en libre = [(dónde, cuánto a cada lado)]. sin = [(de, a)]: tramos sin pared. Todo de 0 a 1; .5 es el frente."""
    L, en = contorno(A, B, r)
    n = max(8, round(L / (.24 if malla.BAJO else .11)))
    H, u0, t = z1 - z0, m.r.uniform(0, 4), terna(tono)
    al = min(H, alto_reg(reg) - .02)
    c = V((cx, cy, 0))

    def f(i, j):
        p, _ = en(L * i / n)
        q = j / 2
        return c + p + ARRIBA * (z1 - H * q), uvr(reg, u0 + L * i / n, .008 + al * q), por(t, sombra + (1.06 - sombra) * min(1, q * 1.6))
    tramos, ini = [], 0
    for i in range(n + 1):
        fuera_ = any(a <= (i + .5) / n <= b for a, b in sin) or i == n
        if fuera_:
            if i > ini:
                tramos.append((ini, i))
            ini = i + 1
    for a, b in tramos:
        m.grilla(lambda i, j: f(a + i, j), b - a, 2, hacia=lambda p: p - c - V((0, 0, p[2])) if min(A, B) - r < .01 and A == B else _afuera(p - c, A, B, r))
    for k in range(postes):
        s = (k + .5) / postes
        if not any(a <= s <= b for a, b in sin) and not any(abs(s - a) < b for a, b in libre):
            p, nn = en(L * s)
            m.tubo(c + p + nn * .012 + ARRIBA * (z0 - .01), c + p + nn * .008 + ARRIBA * z1, .026, .022, 7, tono=por(PALO_OSCURO, m.r.uniform(.85, 1.15)), segs=2, combado=.006, caps=(False, False))


def _afuera(p, A, B, r):
    """Para dónde es afuera en un punto del borde de un rectángulo de esquinas redondas."""
    r = min(r, A, B)
    q = V((p[0] - min(A - r, max(r - A, p[0])), p[1] - min(B - r, max(r - B, p[1])), 0))
    return q if q.length > 1e-6 else V((p[0], p[1], 0))


@pieza
def puerta(m, x, y, z, w=.21, h=.40, giro=0.0, hoja=None, tono=PALO_OSCURO, dintel=None, cortina=None):
    """El vano: dos jambas de tronco, el dintel, lo oscuro de adentro. (x, y) = el medio, en el piso. hoja = "izq" o "der": la hoja de varas, abierta hacia
    ese lado. cortina = "petate" (una estera enrollada a medias) o "manta" (la tela del reino)."""
    with puesto(m, x, y, z, giro):
        m.cara([(-w / 2, -.004, 0), (w / 2, -.004, 0), (w / 2, -.004, h), (-w / 2, -.004, h)], [uvr("hueco", *q) for q in ((.05, .02), (.4, .02), (.4, .10), (.05, .10))], (0, -1, 0), (.55, .55, .55))
        for sg in (-1, 1):
            m.tubo((sg * (w / 2 + .012), -.012, -.01), (sg * (w / 2 + .010), -.014, h + .02), .024, .021, 7, tono=por(tono, m.r.uniform(.9, 1.15)), segs=2, combado=.004, caps=(False, False))
        m.viga((-w / 2 - .055, -.020, h + .020), (w / 2 + .055, -.020, h + .024), .052, .042, tono=por(dintel or tono, 1.15), bisel=.2)
        if hoja:
            sg = -1 if hoja == "izq" else 1
            a = math.radians(38)
            d, o = V((sg * math.cos(a), -math.sin(a), 0)), V((sg * w / 2, -.034, .02))
            u, hh = m.r.uniform(0, 4), h - .05
            for e, s in ((0, 1), (.012, -1)):
                nn = V((-d.y, d.x, 0)) * sg * -1
                q = [o + nn * e, o + d * w * .92 + nn * e, o + d * w * .92 + nn * e + ARRIBA * hh, o + nn * e + ARRIBA * hh]
                m.cara(q, [uvr("varas", *g) for g in ((u, .02 + hh), (u + w * .92, .02 + hh), (u + w * .92, .02), (u, .02))], nn * (1 if e else -1), (1.05, 1.05, 1.05))
        if cortina:
            reg = cortina
            hh, n = h * (.62 if reg == "petate" else .80), 3 if malla.BAJO else 7
            aw, ah = min(w, ancho_reg(reg) - .02), min(hh, alto_reg(reg) - .02)

            def f(i, j):
                s, t = i / n, j / 2
                return V((w * (s - .5) * .98, -.030 - .010 * math.sin(s * 11) * t, h - .005 - hh * t)), uvr(reg, .01 + aw * s, .01 + ah * t), terna(.95 + .15 * math.sin(s * 11 + 1) * t)
            m.grilla(f, n, 2, hacia=(0, -1, 0))
            if reg == "petate":
                m.tubo((-w / 2, -.044, h - hh), (w / 2, -.044, h - hh), .022, .022, 8, reg="petate", tono=1.0)
    m.mancha(V((x, y, z + .02)) + ob.en(0, 0, giro).to_3x3() @ V((0, -.03, 0)), "barro", .20, 0, .6)


# ---------- terrazas ----------
@pieza
def terraza(m, A, B, r, h, z=0.0, talud=.05, canto=.055, reg="sillar", tono=PIEDRA, tapa=SASCAB, reino=False, cx=0.0, cy=0.0, sueltas=10, sale=.018, canto_tono=CAL):
    """Un basamento: pared de piedra inclinada, la cornisa que sale y el piso de tierra blanca apisonada. A y B son lo que mide arriba, con la cornisa.
    reino = la cornisa va pintada del color del reino, como las de la sede."""
    L, en = contorno(A, B, r)
    n = max(8, round(L / (.21 if malla.BAJO else .13)))
    c, u0, v0, t = V((cx, cy, 0)), m.r.uniform(0, 4), m.r.uniform(.02, .4), terna(tono)
    n += n % 2
    pts = [en(L * i / n) for i in range(n + 1)]
    zc = z + h - canto

    def talon(i, j):
        p, nn = pts[i]
        q = j / 2
        return c + p + nn * (talud * (1 - q) - sale + .008 * ruido(p, 7, 3) * (j == 1)) + ARRIBA * (z + (h - canto) * q - .015 * (j == 0)), uvr(reg, u0 + L * i / n, v0 + h * (1 - q)), por(t, .84 + .16 * q)
    fuera = lambda p: _afuera(p - c, A, B, r) + ARRIBA * .05
    if h - canto > .01:
        m.grilla(talon, n, 2, hacia=fuera)
    cr = "cenefa" if reino else "sillar"
    ct = (1, 1, 1) if reino else canto_tono
    ca = min(canto, alto_reg(cr) - .006)

    def corn(i, j):
        p, nn = pts[i]
        return c + p + ARRIBA * (zc + canto * j), uvr(cr, u0 + L * i / n, (.003 if reino else .30) + ca * (1 - j)), por(ct, .94 + .08 * j)
    m.grilla(corn, n, 1, hacia=fuera)
    ab = [(c + p - nn * (sale + .002) + ARRIBA * (zc + .001), c + p + ARRIBA * (zc + .001)) for p, nn in pts]
    if not malla.BAJO:
        for (a, b), (a2, b2) in zip(ab, ab[1:]):
            m.cara([a, a2, b2, b], [uvr("sillar", *q) for q in ((.1, .1), (.2, .1), (.2, .12), (.1, .12))], -ARRIBA, por(t, .35))
    # el piso, en abanico alrededor del medio, con un borde del ancho de la cornisa que sigue pintado
    top = ARRIBA * (z + h)
    b0 = .050 if reino else .04
    al = alto_reg("revoque") - .02
    fila = [(c + p + top, c + p - nn * b0 + top) for p, nn in pts]
    for (a, b), (a2, b2) in zip(fila, fila[1:]):
        u = u0 + (a - fila[0][0]).length
        l = (a2 - a).length
        m.cara([a, a2, b2, b], [uvr(cr, *q) for q in ((u, .003 if reino else .1), (u + l, .003 if reino else .1), (u + l, .024 if reino else .1 + b0), (u, .024 if reino else .1 + b0))], ARRIBA, por(ct, 1.05))
    m_ = c + top
    esc = min(1.0, al / (2 * B + .001))
    for (a, b), (a2, b2) in zip(fila, fila[1:]):
        q = [b, b2, m_]
        m.cara(q, [uvr("revoque", 2 + (p.x - c.x) * .9, .01 + (p.y - c.y + B) * esc) for p in q], ARRIBA, tapa)
    for _ in range(0 if malla.BAJO else sueltas):                 # sillares que asoman y piedras caídas al pie
        s = m.r.uniform(0, L)
        p, nn = en(s)
        g = math.atan2(nn.x, -nn.y)
        if h > .10 and m.r.random() < .6:
            q = m.r.uniform(.25, .75)
            m.bloque(c + p + nn * (talud * (1 - q) - sale - .012) + ARRIBA * (z + (h - canto) * q), (m.r.uniform(.07, .12), .05, m.r.uniform(.040, .062)), "sillar", .008, g, (0, 0), tono=por(t, m.r.uniform(.86, 1.12)), sin=("y+",))
        elif z < .01:
            m.roca(c + p + nn * (talud + .012), m.r.uniform(.020, .038), .7, m.r.uniform(.62, .92))


@pieza
def escalera(m, x, y, h, w=.26, fondo=.20, n=4, alfardas=True, z=0.0, giro=0.0, tono=CAL, reino=False):
    """Escalera de piedra: (x, y) = el medio del escalón de arriba, al ras de la terraza; baja hacia el frente. alfardas = los dos costados en rampa."""
    with puesto(m, x, y, z, giro):
        for i in range(n):
            t = (i + .5) / n
            zz = h * (n - i) / (n + (0 if i else 0))
            f = fondo * (i + 1) / n
            m.bloque((0, -f + fondo / n / 2, zz / 2), (w + .02, fondo / n + .004, zz), "sillar", .010, 0, tono=por(tono, m.r.uniform(.92, 1.06)), sin=("z-", "y+"))
        if alfardas:
            e = .050
            for sg in (-1, 1):
                xx = sg * (w / 2 + e / 2)
                a0, a1 = V((xx - e / 2, 0, 0)), V((xx + e / 2, 0, 0))
                z0, z1, y0, y1 = h + .022, .030, .02, -fondo - .035
                arr = [a + V((0, yy, zz)) for a, yy, zz in ((a0, y0, z0), (a1, y0, z0), (a1, y1, z1), (a0, y1, z1))]
                reg, tt = ("cenefa", (1, 1, 1)) if reino else ("sillar", por(tono, 1.04))
                nn = V((0, z0 - z1, y0 - y1)).normalized()
                l = math.hypot(y0 - y1, z0 - z1)
                m.cara(arr, [uvr(reg, *q) for q in ((.3, .004), (.3, .10), (.3 + l, .10), (.3 + l, .004))], V((0, -abs(nn.y), abs(nn.z))), tt)
                for k, a in ((-1, a0), (1, a1)):
                    q = [a + V((0, y0, 0)), a + V((0, y0, z0)), a + V((0, y1, z1)), a + V((0, y1, 0))]
                    m.cara(q, [uvr("sillar", 1 + p.y, .5 - p.z) for p in q], (k, 0, 0), por(tono, .86))
                q = [a0 + V((0, y1, 0)), a1 + V((0, y1, 0)), a1 + V((0, y1, z1)), a0 + V((0, y1, z1))]
                m.cara(q, [uvr("sillar", 1 + p.x, .5 - p.z) for p in q], (0, -1, 0), por(tono, .95))


@pieza
def piedras_al_pie(m, A, B, r, n=16, cx=0.0, cy=0.0, tono=GRIS, tam=(.035, .058)):
    """El anillo de piedras del pie de las casas chicas, a manchones: entre los palos y el barro."""
    L, en = contorno(A, B, r)
    for i in range(n):
        s = L * (i + m.r.uniform(.1, .9)) / n
        p, nn = en(s)
        g, k = m.r.uniform(*tam), m.r.uniform(.72, 1.10)
        if m.r.random() < .12 or abs(p.x) < .11 and p.y < 0:
            continue
        m.roca(V((cx, cy, 0)) + p + nn * m.r.uniform(.0, .02) + ARRIBA * (g * .25), g, .72, k * tono[0])


# ---------- lo de todos los días ----------
@pieza
def olla(m, x, y, r=.05, z=0.0, tono=BARRO, cuello=.5, tapa=False):
    """Cántaro de barro de boca angosta."""
    k = por(tono, m.r.uniform(.88, 1.12))
    m.torno((x, y, z), [(r * .45, 0), (r * .86, r * .42), (r, r * .95), (r * .84, r * 1.45), (r * cuello, r * 1.72), (r * cuello * .95, r * 1.95), (r * cuello * 1.25, r * 2.12), (r * cuello * .8, r * 2.08), (.001, r * 1.9)], 11, "arcilla", k)


@pieza
def canasto(m, x, y, r=.05, h=.06, z=0.0, lleno="mazorcas"):
    m.torno((x, y, z), [(r * .78, 0), (r * 1.0, h), (r * 1.08, h + .006), (r * .92, h + .004), (r * .88, h * .72)], 11, "petate", (1.0, .86, .66))
    k = 6 if malla.BAJO else 9
    m.cara([V((x + math.cos(6.283 * i / k) * r * .92, y + math.sin(6.283 * i / k) * r * .92, z + h * .84)) for i in range(k)], [uvr(lleno, .2 + .07 * math.cos(6.283 * i / k), .2 + .07 * math.sin(6.283 * i / k)) for i in range(k)], ARRIBA, (1.1, 1.1, 1.1))


@pieza
def metate(m, x, y, giro=0.0, z=0.0):
    """La piedra de moler, de tres patas, con su mano."""
    with puesto(m, x, y, z, giro):
        for a, b in ((-.05, .03), (-.05, -.03), (.055, 0)):
            m.tubo((a, b, 0), (a, b, .035), .010, .014, 5, reg="piedra", tono=.70)
        m.bloque((0, 0, .045), (.15, .085, .022), "piedra", .007, 0, (0, .12), tono=(.72, .72, .74))
        m.tubo((.0, -.058, .066), (.0, .058, .066), .013, .013, 7, reg="piedra", tono=.92)


@pieza
def lena(m, x, y, giro=0.0, n=3, largo=.18, z=0.0):
    ob.lena(m, (x, y, z), math.radians(giro), largo, n, .020)


@pieza
def mazorcas_colgadas(m, a, b, n=9):
    """Maíz atado de a pares, colgado de una vara."""
    a, b = V(a), V(b)
    m.tubo(a, b, .009, .009, 5, tono=PALO)
    for i in range(n if not malla.BAJO else max(2, n // 2)):
        p = a.lerp(b, (i + .5) / (n if not malla.BAJO else max(2, n // 2)))
        t = m.r.choice(((1.5, 1.12, .34), (1.7, 1.45, .75), (1.8, 1.7, 1.35), (1.35, .86, .26)))
        r = .013 if not malla.BAJO else .022
        m.torno(p - ARRIBA * .085, [(.002, 0), (r, .02), (r * 1.05, .05), (r * .5, .08)], 6, "arcilla", t)


@pieza
def tela(m, a, b, c, d, reg="manta", comba=.03, nu=5, nv=4, tono=1.0, fleco=.0):
    """Una tela tendida entre cuatro puntos: a-b, el borde de arriba; d-c, el de abajo. Las dos caras."""
    a, b, c, d = V(a), V(b), V(c), V(d)
    n = (b - a).cross(d - a).normalized()
    n = n if n.z > .02 or (abs(n.z) <= .02 and n.y < 0) else -n
    if malla.BAJO:
        nu, nv = 3, 2
    aw, ah = ancho_reg(reg) - .02, alto_reg(reg) - .02
    fase = m.r.uniform(0, 6)

    def f(i, j):
        s, t = i / nu, j / nv
        p = a.lerp(b, s).lerp(d.lerp(c, s), t)
        p = p - ARRIBA * (comba * math.sin(math.pi * s) * (.4 + .6 * t) + comba * .6 * math.sin(math.pi * t)) * (abs(n.z) > .3) + n * (.010 * math.sin(fase + s * 13) * t * (abs(n.z) <= .3))
        return p, uvr(reg, .01 + aw * s, .01 + ah * t), por(tono, 1 + .10 * math.sin(fase + s * 13) * t)
    m.grilla(f, nu, nv, hacia=n)
    m.grilla(lambda i, j: (f(i, j)[0] - n * .004, f(i, j)[1], por(tono, .62)), nu, nv, hacia=-n)


def pie(m, A, B, r, n=13, cx=0.0, cy=0.0):
    """Yuyos al pie, a manchones."""
    L, en = contorno(A, B, r)
    m.sembrar("pie")
    for i in range(n):
        k = m.r.random()
        p, nn = en(L * k)
        if abs(p.x) < .13 and p.y < 0:
            continue
        m.sembrar(f"pie{k}")
        ob.yuyo(m, V((cx, cy, 0)) + p + nn * m.r.uniform(.0, .035), m.r.uniform(.055, .10), 5)
