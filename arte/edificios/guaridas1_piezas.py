"""Las formas de siete guaridas (Deezboanz, Rattus, Broosken, Haubudam, Pfith, Rokken y Doink): lo que en una casa no hay. Pieles que se curvan para cualquier lado,
piedras talladas, montones de peñascos, colmillos, ramas y hojas plegadas. Se suman a las de arte/normandos (malla.py, obra.py) y usan el mismo atlas.

Los lugares se dan como en docs/propuestas/edificios/fichas.md: lugar(x, z, alto), con x al este y z al sur, en casilleros desde el centro de la huella, que es de
4 x 4. Todas valen para las dos versiones: con malla.BAJO salen con menos lados. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "normandos"))
import malla  # noqa: E402
import obra as O  # noqa: E402
import taller  # noqa: E402
from atlas import se_repite  # noqa: E402
from malla import ARRIBA, Malla, V, alto_reg, ancho_reg, pieza, por, ruido, terna, uvr  # noqa: E402,F401
from mathutils import Matrix  # noqa: E402

NUMEROS = {"giantet": 22, "skeleton": 23, "gremjerm": 26, "hobglob": 27, "gith": 28, "lyw": 29, "rockman": 32}      # firm_build_id de cada una
NOMBRES = {"giantet": "Haubudam", "skeleton": "Deezboanz", "gremjerm": "Doink", "hobglob": "Broosken", "gith": "Pfith", "lyw": "Rattus", "rockman": "Rokken"}


def lugar(x, z, alto=0.0):
    return V((x, -z, alto))


def suave(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def mezcla(a, b, t):
    a, b = terna(a), terna(b)
    return tuple(p + (q - p) * t for p, q in zip(a, b))


def curva(t, q):
    """Una curva suave que pasa por una lista de tuplas repartidas parejo; t de 0 a 1."""
    x = min(max(t, 0), 1) * (len(q) - 1)
    i = min(int(x), len(q) - 2)
    f = x - i
    a, b, c, d = q[max(i - 1, 0)], q[i], q[i + 1], q[min(i + 2, len(q) - 1)]
    return [.5 * (2 * q1 + (q2 - q0) * f + (2 * q0 - 5 * q1 + 4 * q2 - q3) * f * f + (3 * q1 - q0 - 3 * q2 + q3) * f ** 3) for q0, q1, q2, q3 in zip(a, b, c, d)]


def _tramos(medida, cabe, n):
    """En cuántas tiras se parte un paño para que entre en la franja, y cuántos cuadros lleva cada una."""
    k = max(1, math.ceil(medida / cabe - 1e-6))
    return k, max(1, math.ceil(n / k))


def piel(m, f, nu, nv, reg, largo, alto, tono=1.0, adentro=False, lejos=.5, minimo=(2, 3), vuelta=True, medio=None, x=None, gajos=None, junta=None):
    """La superficie f(s, t) -> punto, con s y t de 0 a 1. La franja va con su veta a lo largo de s; largo y alto = lo que mide en cada sentido, en casilleros. Si no
    entra en la franja va por tiras espejadas, así el dibujo sigue sin corte de una a otra. vuelta = da toda la vuelta en t. tono = número, terna o
    f(punto, normal, s, t). adentro = se mira desde adentro (un pozo). medio = un punto de adentro, para saber cuál es el lado de afuera. gajos =
    (a lo largo de s, a lo largo de t): en cuántos pedazos se parte al derrumbarse. El dibujo es el mismo: sólo cambia en qué orden se escriben los triángulos. junta =
    un dict donde van quedando esos pedazos, sin escribirlos: para que dos pieles, la de afuera y la de adentro, se partan juntas (ver cascaras())."""
    if malla.BAJO:
        nu, nv = max(minimo[0], round(nu * lejos)), max(minimo[1], round(nv * lejos))
    an, al = (1e9 if se_repite(reg) else ancho_reg(reg) - .03), alto_reg(reg) - .024
    ku, pu = _tramos(largo, an, nu)
    kv, pv = _tramos(alto, al, nv)
    nu, nv = ku * pu, kv * pv
    e = .012

    def normal(s, t):
        s = min(max(s, e * 1.2), 1 - e * 1.2)
        a = f(min(s + e, 1), t) - f(max(s - e, 0), t)
        b = f(s, t + e) - f(s, t - e) if vuelta else f(s, min(t + e, 1)) - f(s, max(t - e, 0))
        n = a.cross(b)
        return n.normalized() if n.length > 1e-12 else None
    pts = [[(f(i / nu, j / nv), normal(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
    todos = [q for fila in pts for q, _ in fila]
    c = V(medio) if medio is not None else sum(todos, V((0, 0, 0))) / len(todos)
    signo = sum((1 if n.dot(q - c) > 0 else -1) for fila in pts for q, n in fila if n) * (-1 if adentro else 1)
    signo = 1 if signo >= 0 else -1
    u0 = m.r.uniform(0, 4) if se_repite(reg) else m.r.uniform(.012, max(.013, ancho_reg(reg) - largo / ku - .015))
    v0 = m.r.uniform(.012, max(.013, alto_reg(reg) - alto / kv - .012))
    montones = {} if junta is None else junta
    for a in range(ku):
        for b in range(kv):
            ids = []
            for i in range(pu + 1):
                fila = []
                for j in range(pv + 1):
                    p, n = pts[a * pu + i][b * pv + j]
                    n = (n or ARRIBA) * signo
                    qu, qv = (i if a % 2 == 0 else pu - i) / pu, (j if b % 2 == 0 else pv - j) / pv
                    s, t = (a * pu + i) / nu, (b * pv + j) / nv
                    fila.append(m.vert(p, n, uvr(reg, u0 + qu * largo / ku, v0 + qv * alto / kv), terna(tono(p, n, s, t) if callable(tono) else tono), x))
                ids.append(fila)
            for i in range(pu):
                for j in range(pv):
                    A, B, C, D = ids[i][j], ids[i + 1][j], ids[i + 1][j + 1], ids[i][j + 1]
                    if gajos:
                        k = (a * pu + i) * gajos[0] // nu
                        # de una hilada a otra, corridos medio gajo: trabados, como en un muro
                        montones.setdefault((k, int((b * pv + j) * gajos[1] / nv + .5 * (k % 2)) % gajos[1] if vuelta else (b * pv + j) * gajos[1] // nv), []).extend(((A, B, C), (A, C, D)))
                        continue
                    m.tri(A, B, C)
                    m.tri(A, C, D)
    if junta is None:
        for k in sorted(montones):
            gajo(m, montones[k])


def gajo(m, tris):
    """Un pedazo de una piel(): nombrada en GAJOS y en PARTES de la obra, cada llamada cae por su cuenta."""
    for t in tris:
        m.tri(*t)


def cascara(m, tris):
    """Lo mismo, con sus dos caras ya hechas: en JUNTAS."""
    for t in tris:
        m.tri(*t)


def orilla(m, tris):
    """El canto fino de un gajo: cae con él, por contacto."""
    for t in tris:
        m.tri(*t)


def orillas(m, montones):
    for k in sorted(montones):
        orilla(m, montones[k])


def cascaras(m, montones):
    for k in sorted(montones):
        cascara(m, montones[k])


def entero(m, dibujar):
    """Algo hecho de muchas partes que se cae como una sola: en JUNTAS."""
    dibujar()


def eje_en(d):
    """La base con el eje z en la dirección d."""
    d = V(d).normalized()
    a = ARRIBA.cross(d)
    a = a.normalized() if a.length > 1e-4 else V((1, 0, 0))
    return Matrix((a, d.cross(a), d)).transposed()


def bulbo(m, c, perfil, nu, nv, reg, tono=1.0, relieve=None, base=None, adentro=False, lejos=.5, minimo=(3, 6), escala=1.0, medio=None, cresta=0.0, gajos=None):
    """Un cuerpo de revolución con bultos: perfil = [(radio, alto), ...] de abajo hacia arriba, con curva suave entre uno y otro. relieve(ángulo en grados, s, punto)
    = cuánto sale de más. base = matriz de 3 x 3 para acostarlo. La veta va de abajo hacia arriba. Devuelve f(s, t) -> punto."""
    c, R = V(c), base or Matrix.Identity(3)
    largo = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(perfil, perfil[1:]))
    rm = max(p[0] for p in perfil)

    def f(s, t):
        r, z = curva(s, perfil)
        a = 2 * math.pi * t
        r = max(r, 0)
        p = V((r * math.cos(a), r * math.sin(a), z))
        if relieve:
            q = relieve(math.degrees(a) % 360, s, p)
            k = math.hypot(r, 1e-6)
            p = V((p.x * (1 + q / max(k, .02)), p.y * (1 + q / max(k, .02)), z)) if r > .02 else p
        return c + R @ p
    piel(m, f, nu, nv, reg, largo * escala, 2 * math.pi * rm * .82 * escala, tono, adentro, lejos, minimo, medio=medio or (c + R @ V((0, 0, (perfil[0][1] + perfil[-1][1]) / 2))), gajos=gajos)
    return f


class Talla:
    """Una piedra partida a golpes: la forma que dejan unos cuantos planos, con los cantos apenas gastados. tam = medio ancho, medio fondo y medio alto. caras = cuántos
    golpes, además de los seis lados. filo = 4 canto rodado, 16 recién partida. bulto = ondas suaves encima."""
    def __init__(s, azar, tam, caras=6, filo=9.0, hondo=(.74, 1.0), bulto=.05):
        s.tam, s.filo, s.bulto, s.sem = V(tam), filo, bulto, azar.uniform(0, 99)
        s.planos = [(V(d), azar.uniform(.92, 1.06)) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
        for _ in range(caras):
            d = V((azar.gauss(0, 1), azar.gauss(0, 1), azar.gauss(0, .9)))
            d.normalize()
            s.planos.append((d, azar.uniform(*hondo) * (1.12 if max(abs(k) for k in d) < .75 else 1)))

    def __call__(s, d):
        d = d.normalized()
        g = sum(max(0.0, d.dot(n) / h) ** s.filo for n, h in s.planos) ** (-1 / s.filo)
        g *= 1 + s.bulto * ruido(d, 1.5, s.sem) + s.bulto * .4 * ruido(d, 4.0, s.sem + 3)
        return V((d.x * g * s.tam.x, d.y * g * s.tam.y, d.z * g * s.tam.z))


def piedra(m, c, tam, base=None, reg="roca", tono=1.0, caras=6, filo=9.0, hondo=(.74, 1.0), bulto=.05, n=3, nl=None, parada=False, abajo=False, forma=None):
    """Una piedra tallada (ver Talla), centrada en c. tono = número, terna o f(punto, normal). parada = la veta va de arriba a abajo. abajo = lleva también la cara de
    abajo. n y nl = cuadros por lado de cada cara, de cerca y de lejos. El dibujo da la vuelta a los cuatro costados y sube a la tapa sin corte: con cada cara por su
    lado, la veta se partía en cada canto y la piedra parecía envuelta en papel."""
    c, R = V(c), base or Matrix.Rotation(m.r.uniform(0, 6.28), 3, 'Z')
    q = forma or Talla(m.r, tam, caras, filo, hondo, bulto)
    azar = m.r.random(), m.r.random()
    if malla.BAJO:
        n = nl if nl else (1 if max(tam) < .13 else 2)
    COSTADOS = (((1, 0), (0, 1)), ((0, 1), (-1, 0)), ((-1, 0), (0, -1)), ((0, -1), (1, 0)))        # para dónde mira cada uno, y para dónde corre
    frente = max(range(4), key=lambda k: (R @ V((*COSTADOS[k][0], 0))).dot(V((0, -1, 0))))
    ancho, hondo_ = (tam[1], tam[0]) if frente % 2 == 0 else (tam[0], tam[1])           # del frente y de sus dos vecinos
    vuelta, sube = 1.7 * (ancho + 2 * hondo_), 1.7 * tam[2]
    tapa = 1.7 * hondo_
    an, al = ancho_reg(reg) - .03, alto_reg(reg) - .024
    if se_repite(reg):
        an = 4.0
    ku = min(1.0, (al if parada else an) / vuelta)
    ks = min(1.0, (an if parada else al) / (sube + tapa))
    ku = ks = max(min(ku, ks), .45 * max(ku, ks))
    vuelta, sube, tapa = min(vuelta * ku, al if parada else an), sube * ks, tapa * ks
    libre_v, libre_s = max(.001, (al if parada else an) - vuelta), max(.001, (an if parada else al) - sube - tapa)
    v0, s0 = .012 + azar[0] * libre_v, .012 + azar[1] * libre_s
    # el corte va atrás, donde no se ve. Espejada, la veta hacía caras en la piedra
    c1 = hondo_ / (ancho + 2 * hondo_)
    TRAMO = {(frente - 1) % 4: (0, c1), frente: (c1, 1 - c1), (frente + 1) % 4: (1 - c1, 1), (frente + 2) % 4: (c1, 1 - c1)}
    T = lambda k: math.tan(k * .7854)

    def cara(f, uv):
        ids = []
        for i in range(n + 1):
            fila = []
            for j in range(n + 1):
                a, b = 2 * i / n - 1, 2 * j / n - 1
                p = f(a, b)
                nn = (f(a + .05, b) - f(a - .05, b)).cross(f(a, b + .05) - f(a, b - .05))
                nn = nn if nn.dot(p) >= 0 else -nn
                p, nn = c + R @ p, (R @ nn).normalized()
                w, h = uv(i / n, j / n)
                fila.append(m.vert(p, nn, uvr(reg, h, w) if parada else uvr(reg, w, max(.004, alto_reg(reg) - h)), terna(tono(p, nn) if callable(tono) else tono)))
            ids.append(fila)
        for i in range(n):
            for j in range(n):
                A, B, C, D = ids[i][j], ids[i + 1][j], ids[i + 1][j + 1], ids[i][j + 1]
                m.tri(A, B, C)
                m.tri(A, C, D)
    for k, ((nx, ny), (dx, dy)) in enumerate(COSTADOS):
        t0, t1 = TRAMO[k]
        cara(lambda a, b: q(V((nx + dx * T(a), ny + dy * T(a), T(b)))), lambda a, b: (v0 + vuelta * (t0 + (t1 - t0) * a), s0 + sube * b))
        if k == frente:                              # la tapa sigue a la cara que mira a la cámara
            cara(lambda a, b: q(V((-nx * T(b) + dx * T(a), -ny * T(b) + dy * T(a), 1))), lambda a, b: (v0 + vuelta * (t0 + (t1 - t0) * a), s0 + sube + tapa * b))
            if abajo:
                cara(lambda a, b: q(V((-nx * T(b) + dx * T(a), -ny * T(b) + dy * T(a), -1))), lambda a, b: (v0 + vuelta * (t0 + (t1 - t0) * a), s0 + sube + tapa * b))


def cabeza(m, c, R, forma, n, nl, reg, tono, bloques=2, escala=1.0, abajo=False):
    """Un cuerpo cerrado con mucha forma, como una calavera: forma(dirección) -> punto, con el frente hacia -Y. Se parte como un dado, en bloques por lado, y la franja va
    espejada de uno a otro: da la vuelta y sube del frente a la tapa sin corte. n y nl = cuadros por lado, de cerca y de lejos: tienen que dividirse por bloques."""
    c = V(c)
    n = nl if malla.BAJO else n
    k = n // bloques
    an, al = min(ancho_reg(reg) - .03, escala), min(alto_reg(reg) - .03, escala)
    T = lambda q: math.tan(q * .7854)
    caras = [((nx, ny), (dx, dy), i, 0) for i, ((nx, ny), (dx, dy)) in enumerate((((0, -1), (1, 0)), ((1, 0), (0, 1)), ((0, 1), (-1, 0)), ((-1, 0), (0, -1))))]
    caras.append(((0, -1), (1, 0), 0, 1))
    if abajo:
        caras.append(((0, -1), (1, 0), 0, -1))
    for (nx, ny), (dx, dy), vuelta, tapa in caras:
        def f(a, b):
            d = V((-nx * T(b) + dx * T(a), -ny * T(b) + dy * T(a), tapa)) if tapa else V((nx + dx * T(a), ny + dy * T(a), T(b)))
            return forma(d.normalized())
        pts = {}
        for i in range(n + 1):
            for j in range(n + 1):
                a, b = 2 * i / n - 1, 2 * j / n - 1
                p = f(a, b)
                nn = (f(a + .04, b) - f(a - .04, b)).cross(f(a, b + .04) - f(a, b - .04))
                pts[i, j] = c + R @ p, (R @ (nn if nn.dot(p) >= 0 else -nn)).normalized()
        for bi in range(bloques):
            for bj in range(bloques):
                pu, pv = (vuelta * bloques + bi) % 2, ((bloques if tapa else 0) + bj) % 2
                ids = []
                for i in range(k + 1):
                    fila = []
                    for j in range(k + 1):
                        p, nn = pts[bi * k + i, bj * k + j]
                        u, v = (1 - i / k if pu else i / k) * an, (1 - j / k if pv else j / k) * al
                        fila.append(m.vert(p, nn, uvr(reg, .015 + u, .015 + v), terna(tono(p, nn))))
                    ids.append(fila)
                for i in range(k):
                    for j in range(k):
                        A, B, C, D = ids[i][j], ids[i + 1][j], ids[i + 1][j + 1], ids[i][j + 1]
                        m.tri(A, B, C)
                        m.tri(A, C, D)


def reparto(azar, H, dentro, tam, intentos=2600, junto=.80, paso=.03):
    """Lugares para cubrir de piedras la loma z = H(x, z): [(punto, normal, tamaño)], las más grandes primero, sin que se pisen. dentro(x, z) = si va; tam(x, z, alto) = el
    medio ancho de la que va ahí. En lo empinado caen tantas como en lo llano: se reparten por superficie."""
    puestas, todas = [], []
    for _ in range(intentos):
        x, z = azar.uniform(-2, 2), azar.uniform(-2, 2)
        t, s, k = azar.random(), azar.random(), azar.uniform(.72, 1.25)
        if not dentro(x, z):
            continue
        h = H(x, z)
        n = V((H(x - paso, z) - H(x + paso, z), H(x, z + paso) - H(x, z - paso), 2 * paso)).normalized()
        if s * 5 > 1 / max(n.z, .2):          # por superficie
            continue
        todas.append((tam(x, z, h) * k, lugar(x, z, h), n))
    todas.sort(key=lambda q: -q[0])
    for r, p, n in todas:
        if all((p - q).length > (r + s) * junto for q, _, s in puestas):
            puestas.append((p, n, r))
    return puestas


def loma(m, H, dentro, reg, tono, paso=.16):
    """La superficie de esa misma loma, para que no se vea para adentro entre las piedras."""
    if malla.BAJO:
        paso *= 1.6
    n = math.ceil(4.0 / paso)
    ids, al, an = {}, alto_reg(reg) - .03, ancho_reg(reg) - .03

    def punto(i, j):
        if (i, j) not in ids:
            x, z = -2 + 4 * i / n, -2 + 4 * j / n
            e = .03
            nn = V((H(x - e, z) - H(x + e, z), H(x, z + e) - H(x, z - e), 2 * e))
            h = H(x, z)
            tri = lambda k, c: (c - abs(k % (2 * c) - c)) / c                          # espejada cada tantos cuadros, justo en la raya
            ids[i, j] = m.vert(lugar(x, z, h), nn, uvr(reg, .015 + an * .5 * tri(i, 6), .015 + al * tri(j, 4)), terna(tono(lugar(x, z, h), nn) if callable(tono) else tono))
        return ids[i, j]
    for i in range(n):
        for j in range(n):
            x, z = -2 + 4 * (i + .5) / n, -2 + 4 * (j + .5) / n
            if dentro(x, z):
                a, b, c, d = punto(i, j), punto(i + 1, j), punto(i + 1, j + 1), punto(i, j + 1)
                m.tri(a, b, c)
                m.tri(a, c, d)


def cuerno(m, puntos, radios, nu=10, nv=8, reg="roca", tono=1.0, chato=1.0, relieve=None, lejos=.55, minimo=(3, 5), escala=1.0, hacia=None, gajos=None):
    """Un colmillo, una costilla, un tronco o una rama: pasa por esos puntos y se afina según los radios (los dos, con curva suave). chato < 1 = aplastado en el sentido
    de "hacia". relieve(ángulo, s) = cuánto sale de más. Devuelve en(s) -> (centro, dirección, radio)."""
    P = [tuple(V(q)) for q in puntos]
    if hacia is None:                                # el eje al que menos se arrima en todo el camino: si no, la rama pega un giro y se le quiebra la corteza
        ds = [(V(b) - V(a)).normalized() for a, b in zip(P, P[1:])]
        hacia = min((V((0, 0, 1)), V((0, -1, 0)), V((1, 0, 0))), key=lambda e: max(abs(d.dot(e)) for d in ds))
    R = [(q,) for q in radios]
    largo = sum((V(b) - V(a)).length for a, b in zip(P, P[1:]))

    def en(s):
        c = V(curva(s, P))
        d = V(curva(min(s + .03, 1), P)) - V(curva(max(s - .03, 0), P))
        return c, d.normalized(), max(curva(s, R)[0], .0004)

    def f(s, t):
        c, d, r = en(s)
        a = V(hacia) - d * d.dot(V(hacia))
        a = a.normalized() if a.length > .05 else d.orthogonal().normalized()
        b = d.cross(a)
        g = 2 * math.pi * t
        if relieve:
            r += relieve(math.degrees(g) % 360, s)
        return c + a * (math.cos(g) * r * chato) + b * (math.sin(g) * r)
    piel(m, f, nu, nv, reg, largo * escala, 2 * math.pi * max(radios) * .8 * escala, tono, lejos=lejos, minimo=minimo, gajos=gajos)
    return en


def ramas(m, p, d, largo, r, veces, reg="viga", tono=1.0, abre=.62, tuerce=.35, sube=.25, cuantas=(2, 3), dedos=True, lados=6):
    """Un árbol seco: una rama que se tuerce y se parte en otras más finas, hasta "veces". Las puntas, como dedos."""
    az = random.Random(m.r.random())
    p, d = V(p), V(d).normalized()
    n = 4
    q, dd = [p], d.copy()
    for i in range(1, n):
        dd = (dd + V((az.gauss(0, tuerce), az.gauss(0, tuerce), az.gauss(0, tuerce) + sube * .3))).normalized()
        q.append(q[-1] + dd * largo / (n - 1))
    fina = veces <= 0
    r1 = r * (.12 if fina else .62)
    if not (malla.BAJO and r < .011):
        fase = az.uniform(0, 9)
        cuerno(m, q, [r, r * .84, r * .74 if not fina else r * .5, r1], 5 if r > .03 else 3, lados if r > .03 else 4, reg, tono, lejos=.5, minimo=(2, 3),
               relieve=(lambda a, s: r * .16 * math.sin(math.radians(a) * 3 + fase + 4 * s)) if r > .045 else None)
    if fina:
        return
    k = az.randint(*cuantas)
    for i in range(k):
        g = 2 * math.pi * (i + az.uniform(-.2, .2)) / k + az.uniform(0, 1)
        a = dd.orthogonal().normalized()
        b = dd.cross(a)
        e = (dd + (a * math.cos(g) + b * math.sin(g)) * az.uniform(.7, 1.25) * abre * 1.5 + ARRIBA * sube).normalized()
        ramas(m, q[-1] - dd * r * .4, e, largo * az.uniform(.58, .82), r1 * az.uniform(.80, 1.0), veces - 1, reg, tono, abre, tuerce, sube, cuantas, dedos, lados)


def hoja(m, puntos, anchos, afuera, reg="tabla", tono=1.0, pliegue=.35, canto=None, corta=False):
    """Una hoja seca plegada al medio: sigue esos puntos, con ese ancho en cada uno. afuera = para dónde mira: una dirección o f(punto). pliegue = cuánto se levanta el
    nervio, en anchos. Dos caras, con la luz de cada lado del pliegue."""
    P = [V(q) for q in puntos]
    if malla.BAJO and len(P) > 3:
        ks = [0, len(P) // 2, len(P) - 1]
        P, anchos = [P[k] for k in ks], [anchos[k] for k in ks]
    L = [0.0]
    for a, b in zip(P, P[1:]):
        L.append(L[-1] + (b - a).length)
    cabe = ancho_reg(reg) - .03
    e = min(1.0, cabe / L[-1])
    w = max(anchos)
    al = alto_reg(reg) - .02
    ev = min(1.0, al / w)
    u0 = m.r.uniform(.01, max(.011, ancho_reg(reg) - L[-1] * e - .015)) if not se_repite(reg) else m.r.uniform(0, 4)
    v0 = m.r.uniform(.008, max(.009, alto_reg(reg) - w * ev - .01))
    t = tono if callable(tono) else (lambda s: terna(tono))
    fila = []
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        n = V(afuera(p) if callable(afuera) else afuera)
        n = (n - d * n.dot(d)).normalized()
        b = d.cross(n)
        a = anchos[i] / 2
        s = L[i] / L[-1]
        alza = pliegue * anchos[i]
        c = t(s)
        u = u0 + L[i] * e
        vm = v0 + w * ev / 2
        ni, nd = (n * a + b * -alza).normalized(), (n * a + b * alza).normalized()
        fila.append((m.vert(p - b * a, ni, uvr(reg, u, vm - a * ev), c), m.vert(p + n * alza, ni, uvr(reg, u, vm), c),
                     m.vert(p + n * alza, nd, uvr(reg, u, vm), c), m.vert(p + b * a, nd, uvr(reg, u, vm + a * ev), c)))
    for A, B in zip(fila, fila[1:]):
        for i, j in ((0, 1), (2, 3)):
            m.tri(A[i], B[i], B[j])
            m.tri(A[i], B[j], A[j])


def cinta(m, puntos, r, reg="cuerda", tono=1.0, lados=4, cerrada=False):
    """Una soga o una vara fina que pasa por esos puntos, de grueso parejo."""
    if malla.BAJO:
        if r < .008:
            return
        lados = 3
        if len(puntos) > 5:
            puntos = list(puntos[::2]) + ([] if len(puntos) % 2 else [puntos[-1]])
    P = [V(q) for q in puntos] + ([V(puntos[0])] if cerrada else [])
    cabe = (1e9 if se_repite(reg) else ancho_reg(reg) - .03)
    al = min(alto_reg(reg) - .012, 2 * math.pi * r)
    u0, l, antes, a = .01, 0.0, None, None
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        a = (a - d * a.dot(d)).normalized() if a is not None and (a - d * a.dot(d)).length > .1 else d.orthogonal().normalized()
        b = d.cross(a)
        if i:
            l += (p - P[i - 1]).length
        if l > cabe:
            l = 0.0
            antes = [m.vert(q, n, uvr(reg, u0, .006 + al * j / lados), terna(tono)) for j, (q, n) in enumerate(previo)]
            l = (p - P[i - 1]).length
        previo = [(p + (a * math.cos(g) + b * math.sin(g)) * r, a * math.cos(g) + b * math.sin(g)) for g in (2 * math.pi * j / lados for j in range(lados + 1))]
        ids = [m.vert(q, n, uvr(reg, u0 + min(l, cabe), .006 + al * j / lados), terna(tono)) for j, (q, n) in enumerate(previo)]
        if antes:
            for j in range(lados):
                m.tri(antes[j], ids[j], ids[j + 1])
                m.tri(antes[j], ids[j + 1], antes[j + 1])
        antes = ids


def atado(m, c, d, r, vueltas=3, soga=.012, tono=1.0):
    """Unas vueltas de soga alrededor de un palo: c = dónde, d = hacia dónde va el palo, r = su grueso."""
    d = V(d).normalized()
    a = d.orthogonal().normalized()
    b = d.cross(a)
    n = 10
    cinta(m, [V(c) + d * ((k / n - vueltas / 2) * soga * 1.9) + (a * math.cos(2 * math.pi * k / n) + b * math.sin(2 * math.pi * k / n)) * (r + soga * .5) for k in range(n * vueltas + 1)], soga, "cuerda", tono, 4)


@pieza
def cascotes(m, donde, tono=(.80, .74, .64), reg="roca", tam=(.05, .15), hondo=.35, filo=6.0):
    """Piedras sueltas al pie: donde = [(x, z), ...]."""
    for x, z in donde:
        r = m.r.triangular(tam[0], tam[1], tam[0] * 1.3)
        k = m.r.uniform(.78, 1.18)
        t = tono[m.r.randrange(len(tono))] if isinstance(tono[0], tuple) else tono
        q = (r * m.r.uniform(.85, 1.3), r * m.r.uniform(.8, 1.1), r * m.r.uniform(.55, .85))
        piedra(m, lugar(x, z, q[2] * (1 - hondo)), q, None, reg, por(t, k), 5, filo, n=3 if r > .09 else 2, nl=2 if r > .085 else 1)


def escena(nombre, alto, fuegos, nodos="", pasos=0):
    """Deja frente3d/escenas/edificios/edificio10_N.tscn. fuegos = de dónde salen el humo y el fuego del daño; nodos = lo que cuelga del modelo, ya escrito."""
    n = NUMEROS[nombre]
    if (f := taller.RAIZ / f"frente3d/escenas/edificios/edificio10_{n}.tscn").exists() and "piezas3d.gd" in f.read_text():
        return                # ya pasó por arte/armado/escena.py: el humo lo dicen los FOCOS de la obra, y las luces se retocan ahí
    g = lambda p: "Vector3(%.3f, %.3f, %.3f)" % taller.godot(p)
    extra = "" if not nodos else nodos.strip() + "\n\n"
    t = f'''[gd_scene format=3]

[ext_resource type="Script" path="res://guiones/edificio3d.gd" id="1"]
[ext_resource type="PackedScene" path="res://arte/edificios/guarida_{nombre}.glb" id="2"]
[ext_resource type="PackedScene" path="res://arte/edificios/guarida_{nombre}_lejos.glb" id="3"]

[node name="{NOMBRES[nombre]}" type="Node3D"]
script = ExtResource("1")
modelo_lejos = ExtResource("3")
alto = {alto}
alto_obra = {min(alto, .8)}

[node name="Modelo" parent="." instance=ExtResource("2")]

{extra}''' + "\n".join(f'[node name="fuego_{i + 1}" type="Marker3D" parent="."]\nposition = {g(p)}\n' for i, p in enumerate(fuegos))
    (taller.RAIZ / f"frente3d/escenas/edificios/edificio10_{n}.tscn").write_text(t)


def luz(nombre, p, color, energia, alcance, cae=1.0):
    """Una luz de las dos que puede llevar: un pozo de brasas, un ojo encendido."""
    return f'''[node name="{nombre}" type="OmniLight3D" parent="Modelo"]
position = Vector3({"%.3f, %.3f, %.3f" % taller.godot(p)})
light_color = Color({color[0]}, {color[1]}, {color[2]}, 1)
light_energy = {energia}
light_specular = 0.2
omni_range = {alcance}
omni_attenuation = {cae}

'''


def cerrar(m, sem, amp, suciedad):
    """obra.cerrar(), y antes, lo que se pasa de la huella por un dedo se aplasta contra su borde: el juego no deja que nada del pie se salga más de 0,13."""
    for i, p in enumerate(m.P):
        tope = 2.10 if p.z < .50 else 2.32
        m.P[i] = V((min(max(p.x, -tope), tope), min(max(p.y, -tope), tope), p.z))
    O.cerrar(m, sem, amp, suciedad=suciedad)


def sacar(nombre, armar, sem, obra=None, *modulos):
    """obra = el módulo guarida_NOMBRE_obra.py: cómo se daña y se cae. modulos = donde están las funciones que nombra: el del modelo primero."""
    nodo = NOMBRES[nombre].lower()
    obras = {"obras": taller.con_obra({nodo: obra}, *modulos, sys.modules[__name__], O)} if obra else {}
    taller.sacar(f"guarida_{nombre}", armar, (1024, 1024), sem, salida=taller.COMUNES, huella=(4, 4), **obras)
    if getattr(obra, "SIN_GRIETAS", False):               # nieve, ramas o paja: con el daño no se rajan
        f = taller.COMUNES / f"guarida_{nombre}_piezas.tres"
        f.write_text(f.read_text().rstrip("\n") + "\nshader_parameter/cuarteado = 0.0\n")


class Cuenta:
    """Cuántos triángulos se lleva cada parte: para repartirlos."""
    def __init__(s, m):
        s.m, s.antes, s.q = m, 0, []

    def __call__(s, que):
        s.q.append(f"{que} {s.m.tris - s.antes}")
        s.antes = s.m.tris

    def decir(s):
        print("  " + ", ".join(s.q), flush=True)
