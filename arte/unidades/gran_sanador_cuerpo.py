"""La musculatura del Gran Sanador (gran_sanador.py): el cuerpo de MakeHuman, más fino de cintura, dividido dos veces y esculpido músculo por músculo.
Cada músculo es una curva apoyada en la piel, con su ancho y su alto; entre uno y otro queda el surco. No es un guion para correr solo. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import malla as M
import taller_sabios as S
from taller_sabios import paso_suave, unidad

A = np.array


def afinar(V):
    """Antes de esculpir: cintura angosta, trapecios que bajan del cuello al hombro."""
    V = V.copy()
    x, y, z = V.T
    centro = np.abs(x) < .56
    k = paso_suave(.42, .02, z) * centro
    V[:, 0] = x * (1 - .20 * k)
    V[:, 1] = (y - .03) * (1 - .10 * k) + .03
    trap = np.exp(-((np.abs(x) - .20) / .15) ** 2) * paso_suave(.60, .80, z) * paso_suave(1.02, .86, z) * paso_suave(-.16, .02, y)
    V[:, 2] += .085 * trap
    # el hombro, redondo y no una tabla
    pun = paso_suave(.40, .72, np.abs(x)) * paso_suave(.62, .80, z)
    V[:, 2] -= .035 * pun
    return V


def loop(V, T, D):
    """Una vuelta de subdivisión de Loop; D, los datos por esquina, a la mitad de cada lado."""
    n = len(V)
    a = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    op = np.concatenate([T[:, 2], T[:, 0], T[:, 1]])
    s = np.sort(a, 1)
    _, i, inv, son = np.unique(s[:, 0].astype(np.int64) * n + s[:, 1], return_index=True, return_inverse=True, return_counts=True)
    inv = inv.ravel()
    e = s[i]
    suma = np.stack([np.bincount(inv, V[op, k], len(e)) for k in range(3)], 1)
    borde = (son != 2)[:, None]
    medio = np.where(borde, (V[e[:, 0]] + V[e[:, 1]]) / 2, .375 * (V[e[:, 0]] + V[e[:, 1]]) + .125 * suma)
    gr = np.bincount(e.ravel(), minlength=n)
    ve = np.stack([np.bincount(e[:, 0], V[e[:, 1], k], n) + np.bincount(e[:, 1], V[e[:, 0], k], n) for k in range(3)], 1)
    en_borde = np.zeros(n, bool)
    en_borde[e[borde[:, 0]].ravel()] = True
    b = np.where(gr == 3, 3 / 16, 3 / (8 * np.maximum(gr, 1)))[:, None]
    viejo = np.where(en_borde[:, None], V, (1 - gr[:, None] * b) * V + b * ve)
    m = inv.reshape(3, -1).T + n
    T2 = np.concatenate([np.stack([T[:, 0], m[:, 0], m[:, 2]], 1), np.stack([T[:, 1], m[:, 1], m[:, 0]], 1), np.stack([T[:, 2], m[:, 2], m[:, 1]], 1), m])
    d0, d1, d2 = D[:, 0], D[:, 1], D[:, 2]
    p, q, r = (d0 + d1) / 2, (d1 + d2) / 2, (d2 + d0) / 2
    D2 = np.concatenate([np.stack(k, 1) for k in ((d0, p, r), (d1, q, p), (d2, r, q), (p, q, r))])
    return np.concatenate([viejo, medio]), T2, D2


def _vecinos(T, n):
    ar = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    c = np.maximum(np.bincount(ar.ravel(), minlength=n), 1)[:, None]
    return lambda x: np.stack([np.bincount(ar[:, 0], x[ar[:, 1], k], n) + np.bincount(ar[:, 1], x[ar[:, 0], k], n) for k in range(x.shape[1])], 1) / c


class Piel:
    """Dónde cae en la piel un punto dicho como en un atlas de anatomía. Todo del lado izquierdo (+X)."""

    def __init__(s, V, T, H):
        s.b, s.H = BVHTree.FromPolygons(V.tolist(), T.tolist()), {h: A(p[0]) for h, p in H.items()}

    def _rayo(s, o, d, lejos=6):
        q = s.b.ray_cast(Vector(o), Vector(d), lejos)
        return A(q[0]) if q[0] is not None else None

    def f(s, x, z):
        return s._rayo((x, -2.5, z), (0, 1, 0))

    def k(s, x, z):
        return s._rayo((x, 2.5, z), (0, -1, 0))

    def l(s, y, z):                               # el costado del torso, desde el eje para afuera
        return s._rayo((.05, y, z), (1, 0, 0))

    def _tramo(s, de, a, f, an, frente):
        p, q = s.H[de], s.H[a]
        u = unidad(q - p)
        x = unidad(A(frente) - u * (A(frente) @ u))
        y = np.cross(u, x)                         # con x adelante, para afuera del cuerpo
        if y[0] + y[2] < 0:
            y = -y
        r = np.radians(an)
        c = p + (q - p) * f
        d = x * np.cos(r) + y * np.sin(r)
        g = s._rayo(c + d * .75, -d, .75)
        return g if g is not None else c + d * .15

    def b_(s, f, an):                             # el brazo: 0 adelante (bíceps), 90 afuera, 180 atrás (tríceps)
        return s._tramo("brazo_i", "antebrazo_i", f, an, (0, -1, 0))

    def a_(s, f, an):                             # el antebrazo: 0 arriba, 90 afuera
        return s._tramo("antebrazo_i", "mano_i", f, an, (0, -.3, 1))


def musculos(p):
    """[(puntos en la piel, medio ancho en cada uno, alto, cuánto se aplana)]. El alto, en casilleros del dios."""
    f, k, l, b, a = p.f, p.k, p.l, p.b_, p.a_
    m = []

    def va(pts, an, alto, chato=.6):
        van = [(q, w) for q, w in zip(pts, an) if q is not None]
        if len(van) < len(pts):
            print("  sin apoyo: músculo", len(m), "sin apoyo en", [i for i, q in enumerate(pts) if q is None], flush=True)
        if len(van) > 1:
            m.append(([q for q, _ in van], [w for _, w in van], alto, chato))
    # ---- adelante
    for z0, z1, fr, w in ((.70, .69, .22, .075), (.62, .64, .20, .085), (.53, .60, .17, .090), (.44, .56, .14, .090), (.37, .53, .10, .080)):      # el pectoral, en abanico hacia el brazo
        va([f(.045, z0), f(.20, z0 * .97 + .005), f(.36, (z0 + z1) / 2 - .01), f(.47, z1), b(fr, 20)], [.055, w, w, .075, .04], .050)
    va([f(.05, .785), f(.20, .800), f(.36, .800), f(.50, .775)], [.018, .020, .020, .022], .020, .5)      # la clavícula
    for z, w in ((.235, .064), (.115, .060), (-.005, .060), (-.13, .064)):                         # el recto, en ladrillos
        va([f(.050, z), f(.092, z), f(.130, z - .004)], [w * .78, w * .92, w * .74], .034, .45)
    for i, z in enumerate((.30, .215, .130, .045)):                                               # el serrato, dedos que salen de abajo del dorsal
        va([l(.02, z + .10), l(-.08, z + .045), f(.36 - .02 * i, z - .01), f(.285 - .018 * i, z - .045)], [.030, .038, .036, .020], .028)
    for i, x in enumerate((.20, .27)):                                                            # el oblicuo
        va([f(x + .06, .10 - .02 * i), f(x + .03, .0), f(x - .01, -.10), f(x - .05, -.20)], [.03, .05, .055, .04], .016)
    va([f(.035, .80), f(.075, .90), l(-.05, 1.0), l(-.02, 1.10)], [.022, .030, .032, .028], .022)      # el esternocleidomastoideo
    # ---- el hombro
    va([f(.40, .80), f(.54, .74), b(.14, 28), b(.34, 48), b(.56, 72)], [.045, .080, .090, .072, .026], .046)
    va([b(-.12, 92), b(.05, 82), b(.24, 84), b(.42, 86), b(.60, 88)], [.050, .085, .092, .070, .022], .050)
    va([k(.40, .80), k(.53, .74), b(.12, 146), b(.32, 122), b(.54, 98)], [.045, .078, .088, .068, .024], .044)
    # ---- el brazo
    va([b(.24, 6), b(.42, 6), b(.62, 4), b(.80, 2), b(.96, 0)], [.030, .070, .084, .066, .022], .060, .7)
    va([b(.26, -24), b(.44, -26), b(.64, -24), b(.82, -16), b(.96, -6)], [.028, .058, .070, .056, .020], .050, .7)
    va([b(.50, 58), b(.68, 52), b(.86, 44), b(1.0, 34)], [.026, .046, .046, .024], .030)              # el braquial
    va([b(.16, 150), b(.36, 142), b(.54, 140), b(.72, 150)], [.034, .070, .074, .030], .050)          # el tríceps, tres cabezas y el tendón chato
    va([b(.10, 204), b(.34, 206), b(.56, 204), b(.76, 192)], [.034, .072, .076, .030], .050)
    va([b(.60, 232), b(.78, 226), b(.94, 206)], [.030, .050, .024], .026)
    # ---- el antebrazo
    va([b(.74, 66), b(.94, 60), a(.16, 40), a(.38, 25), a(.66, 10)], [.026, .056, .066, .048, .020], .040)
    va([b(.96, 104), a(.14, 80), a(.36, 72), a(.66, 60)], [.028, .054, .046, .020], .032)
    va([a(.04, 128), a(.24, 118), a(.46, 106), a(.74, 92)], [.030, .048, .040, .018], .030)
    va([a(.06, -30), a(.24, -36), a(.46, -30), a(.74, -20)], [.030, .056, .048, .018], .034)
    va([a(.05, 222), a(.24, 228), a(.48, 240), a(.74, 260)], [.030, .056, .046, .018], .034)
    va([a(.04, 172), a(.28, 170), a(.56, 160), a(.86, 150)], [.022, .038, .032, .016], .024)
    # ---- la espalda
    va([k(.05, 1.04), k(.12, .93), k(.26, .86), k(.44, .80)], [.050, .075, .080, .050], .044)          # el trapecio: arriba, al medio y la punta
    va([k(.030, .80), k(.16, .77), k(.32, .74)], [.060, .075, .050], .034)
    va([k(.032, .64), k(.13, .66), k(.26, .70)], [.055, .060, .036], .028)
    va([k(.028, .30), k(.06, .43), k(.13, .56), k(.22, .66)], [.030, .055, .060, .034], .028)
    va([k(.22, .60), k(.33, .60), k(.46, .64), b(.04, 165)], [.055, .070, .060, .030], .036)          # el infraespinoso y el redondo
    va([k(.25, .47), k(.37, .50), k(.49, .56), b(.08, 190)], [.045, .056, .052, .028], .036)
    for x0, z0, x1, z1 in ((.055, .20, .33, .36), (.075, .08, .36, .28), (.10, -.05, .385, .20), (.15, -.15, .40, .10)):      # el dorsal
        va([k(x0, z0), k((x0 + x1) / 2, (z0 + z1) / 2 + .01), k(x1, z1), l(.10, z1 + .13)], [.036, .070, .072, .044], .034)
    va([k(.052, -.30), k(.058, -.12), k(.056, .08), k(.045, .26)], [.045, .052, .046, .026], .030)      # los erectores, a los lados de la columna
    return m


def venas(p):
    f, b, a = p.f, p.b_, p.a_
    return [([b(.30, 32), b(.46, 26), b(.60, 30), b(.76, 22), b(.90, 16), a(.06, 6), a(.20, 14), a(.34, 4)], .0085, .0085),
            ([b(.66, 28), b(.74, 40), b(.84, 44), b(.96, 40), a(.10, 34)], .0070, .0070),
            ([b(.88, 14), b(.96, -8), a(.08, -22), a(.22, -14), a(.36, -26)], .0070, .0075),
            ([f(.44, .72), f(.40, .66), f(.42, .60), f(.38, .55)], .0060, .0045),
            ([f(.20, -.02), f(.23, -.08), f(.21, -.15), f(.24, -.22)], .0065, .0055)]


def cara_y_manos(p, ojo, H):
    """Lo fino: ceño, pómulos, arrugas, tendones y nudillos. [(puntos, ancho, alto)], y hundido si el alto es negativo."""
    f, x0 = p.f, ojo[0]
    z = ojo[2]
    r = [([f(x0 - .040, z + .034), f(x0 - .012, z + .044), f(x0 + .022, z + .046), f(x0 + .050, z + .030)], .018, .013),      # el arco de la ceja, que frunce
         ([f(.010, z + .030), f(.013, z + .052), f(.011, z + .072)], .0045, -.0055),
         ([f(x0 - .010, z - .070), f(x0 + .024, z - .058), f(x0 + .052, z - .036)], .024, .010),                              # el pómulo
         ([f(x0 - .020, z - .098), f(x0 + .012, z - .112), f(x0 + .030, z - .140)], .020, -.009),                             # y la mejilla hundida
         ([f(.036, z - .112), f(.052, z - .140), f(.066, z - .180), f(.068, z - .215)], .0065, -.0085),                       # de la nariz a la boca
         ([f(x0 - .026, z - .026), f(x0, z - .034), f(x0 + .026, z - .028)], .0060, -.0050)]                                  # la ojera
    for k, h in enumerate((.074, .094, .114)):
        r.append(([f(.006, z + h), f(.05, z + h + .006), f(.10, z + h - .002)], .0042, -.0045))
    for a in (-24, 2, 26):                        # las patas de gallo
        q = np.radians(a)
        r.append(([f(x0 + .042, z + .002), f(x0 + .042 + .030 * np.cos(q), z + .002 + .030 * np.sin(q))], .0030, -.0028))
    return [(q, w, h) for q, w, h in ([[k for k in q if k is not None], w, h] for q, w, h in r) if len(q) > 1]


def manos_(V, T, D, H):
    """Los tendones, los nudillos y dos venas del dorso, siguiendo los dedos de verdad."""
    N = M.normales(V, T)
    m, d, y = (A(H[h][0]) for h in ("mano_i", "dedos_i", "yemas_i"))
    P = np.stack([np.abs(V[:, 0]), V[:, 1], V[:, 2]], 1)
    Q = np.stack([np.abs(N[:, 0]) * np.sign(N[:, 0] * V[:, 0]), N[:, 1], N[:, 2]], 1)
    u = unidad(d - m)
    arriba = unidad(A([.55, -.10, .80]) - u * (A([.55, -.10, .80]) @ u))      # el dorso mira para arriba y afuera
    lado = np.cross(u, arriba)
    largo = np.linalg.norm(d - m)
    a, b, c = (P - m) @ u / largo, (P - m) @ lado, (P - m) @ arriba
    es = (a > -.2) & (a < 1.6) & (np.abs(b) < .22) & (P[:, 0] > 1.0) & (Q @ arriba > .25)
    if not es.any():
        return V
    b0, b1 = np.percentile(b[es & (a > .85) & (a < 1.05)], (4, 96))
    r = np.zeros(len(V))
    for k in range(4):
        x = b0 + (b1 - b0) * (k + .5) / 4
        en = x * np.clip(.30 + .70 * a, .25, 1.05)
        r += .0075 * np.exp(-((b - en) / .0085) ** 2) * paso_suave(.05, .35, a) * paso_suave(1.02, .80, a)
        r += .0130 * np.exp(-((b - x) / .020) ** 2 - ((a - 1.0) / .075) ** 2)
        if k < 3:
            r -= .0050 * np.exp(-((b - x - (b1 - b0) / 8) / .012) ** 2) * paso_suave(.55, .90, a) * paso_suave(1.15, 1.0, a)
    v1 = b0 * .25 + (b1 - b0) * (.50 + .10 * np.sin(a * 7))
    r += .0045 * np.exp(-((b - v1) / .0055) ** 2) * paso_suave(-.1, .1, a) * paso_suave(.80, .60, a)
    return V + N * (r * es * np.clip((Q @ arriba - .25) * 2.5, 0, 1))[:, None]


def _lejania(P, pts, an):
    """Lo más cerca que pasa la curva de cada punto: distancia, dónde (0 a 1) y el ancho ahí."""
    n = 4 * (len(pts) - 1)
    c, w = S.suave(A(pts), n), S.suave(np.asarray(an, float), n) if np.ndim(an) else np.full(n + 1, float(an))
    mejor, t_, w_ = np.full(len(P), 9.0), np.zeros(len(P)), np.ones(len(P))
    e_ = np.zeros((len(P), 3))
    for i in range(n):
        e = c[i + 1] - c[i]
        t = np.clip((P - c[i]) @ e / max(e @ e, 1e-12), 0, 1)
        d = np.linalg.norm(P - c[i] - t[:, None] * e, axis=1)
        q = d < mejor
        mejor[q], t_[q], w_[q], e_[q] = d[q], (i + t[q]) / n, (w[i] + (w[i + 1] - w[i]) * t[q]), unidad(e)
    return mejor, t_, np.maximum(w_, .006), e_


def esculpir(V, T, D, H, ojo, cuanto=1.45):
    """La malla de trescientos mil triángulos ya con sus músculos: (V, T, datos). Los datos, por esquina: las UV de MakeHuman, para dónde corre la fibra (3), si es lomo o surco, y cuánto es vena."""
    piel = Piel(V, T, H)
    mano, para = A(H["mano_i"][0]), unidad(A(H["mano_i"][0]) - A(H["antebrazo_i"][0]))

    def zona(Q):                                  # la cabeza y las manos quedan como vienen
        en_mano = paso_suave(-.01, -.10, (np.stack([np.abs(Q[:, 0]), Q[:, 1], Q[:, 2]], 1) - mano) @ para)
        return paso_suave(1.10, .98, Q[:, 2]) * np.where(np.abs(Q[:, 0]) > .9, en_mano, 1)
    # primero, liso: los bultos de la base no caen donde van los músculos
    med, r = _vecinos(T, len(V)), V
    for _ in range(14):
        r = med(r)
    z = zona(V)[:, None]
    assert np.isfinite(r).all(), 'nan'
    brazo = paso_suave(.46, .72, np.abs(V[:, 0]))[:, None]
    med1 = V + (r - V) * z * .75
    med1 = med1 + M.normales(med1, T) * z * (.006 + .026 * brazo)      # lo que se achicó al emparejar, y los brazos enormes de su dibujo
    piel = Piel(med1, T, H)
    ms, vs = musculos(piel), venas(piel)
    V = med1
    for _ in range(2):
        V, T, D = loop(V, T, D)
    N = M.normales(V, T)
    P = V * [1, 1, 1]
    P[:, 0] = np.abs(P[:, 0])
    alto, k = np.full(len(V), -.004), .012
    fibra = np.zeros((len(V), 3))
    for pts, an, h, chato in ms:
        lo, hi = A(pts).min(0) - .12, A(pts).max(0) + .12
        i = np.nonzero(((P > lo) & (P < hi)).all(1))[0]
        d, t, w, e = _lejania(P[i], pts, an)
        c = np.clip(1 - (d / w) ** 2, 0, 1) ** chato * h * (.35 + .65 * np.sin(np.clip(t, .02, .98) * np.pi) ** .6)
        c = np.where(d < w, c, -.004 - .02 * np.clip((d - w) / w, 0, 1))
        a = alto[i]
        q = np.maximum(k - np.abs(a - c), 0) / k
        fibra[i] = np.where((c > a)[:, None], e, fibra[i])
        alto[i] = np.maximum(a, c) + q * q * k / 4
    alto = np.maximum(alto, -.008)
    ve = np.zeros(len(V))
    for pts, w, h in vs:
        pts = [q for q in pts if q is not None]
        i = np.nonzero(((P > A(pts).min(0) - .03) & (P < A(pts).max(0) + .03)).all(1))[0]
        d, t, _, _ = _lejania(P[i], pts, w)
        ve[i] = np.maximum(ve[i], h * np.exp(-(d / w) ** 2) * np.sin(np.clip(t, .01, .99) * np.pi) ** .4)
    med = _vecinos(T, len(V))
    s = alto[:, None]
    for _ in range(5):
        s = med(s)
    # la línea del medio, adelante y atrás: hundida
    x, y, zz = V.T
    linea = np.exp(-(x / .016) ** 2) * (paso_suave(.76, .62, zz) * (y < 0) * .016 + paso_suave(1.0, .8, zz) * (y > 0) * .014)
    V = V + N * ((s[:, 0] * cuanto + ve - linea) * zona(V))[:, None]
    # y emparejado, menos en lo que es surco
    for _ in range(2):
        V = V + (med(V) - V) * .5 * zona(V)[:, None]
    N, P = M.normales(V, T), np.stack([np.abs(V[:, 0]), V[:, 1], V[:, 2]], 1)
    cara = np.zeros(len(V))
    for pts, w, h in cara_y_manos(Piel(V, T, H), ojo, H):
        i = np.nonzero(((P > A(pts).min(0) - .06) & (P < A(pts).max(0) + .06)).all(1))[0]
        d, t, _, _ = _lejania(P[i], pts, w)
        cara[i] += h * np.exp(-(d / w) ** 2) * np.sin(np.clip(t, .06, .94) * np.pi) ** .5
    V = manos_(V + N * cara[:, None], T, D, H)
    fibra[:, 0] *= np.sign(V[:, 0])
    for _ in range(14):                           # la pintura, más pareja que la forma: donde termina un músculo quedaba una mancha con filo
        s = med(s)
    lomo = np.clip(s[:, 0] / .035, -.3, 1) + cara / .012 - linea / .035
    datos = np.concatenate([fibra, lomo[:, None], (ve / .008)[:, None]], 1)
    return V, T, np.concatenate([D[..., :2], datos[T]], 2)
