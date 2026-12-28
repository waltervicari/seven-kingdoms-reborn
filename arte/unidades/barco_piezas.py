"""Con qué se arma un barco: el casco por cuadernas, sus cubiertas y bordas, los palos, las velas, la jarcia y los cañones. Lo usan mercante.py, transporte.py,
carabela.py y galeon.py, que ponen las medidas y lo propio de cada uno.

Un barco navega hacia -Y: la proa es lo más chico en Y, babor (su izquierda) es +X, y el agua está en z = 0. El casco va en dos mitades, los huesos «proa» y
«popa», porque al hundirse se parte al medio, como en el original; las dos cuelgan de «casco», que es el que se mece. Todo vale para las dos versiones: con malla.BAJO
sale con menos tramos y sin lo chico. Las franjas de tela y de casco son las de atlas_velas.py: T.familia("velas") va antes.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import malla
from atlas_velas import TRACA, TRACAS
from formas import _curva
from malla import ARRIBA, V, alto_reg, ancho_reg, pieza, por, ruido, terna, uvr

TR = TRACA / malla.PX               # lo que mide una traca de «forro», en casilleros


def suave(a, b, x):
    t = min(1, max(0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def onda(f, fase=0.0):
    return math.sin(2 * math.pi * (f + fase))


def lista(q, u):
    """El valor en u (0 a 1) de una lista de números repartidos parejo, con curva suave."""
    return _curva(u, [(k,) for k in q])[0]


# ---------- el casco ----------
class Casco:
    """El casco, por fuera y por dentro. Todo se mide con dos números: u, de la proa (0) a la popa (1), y v, de la quilla (0) a la borda (1).

    proa, popa = (y en la quilla, y en la borda): cuánto se lanza cada punta. manga = medio ancho en la borda, de proa a popa; borda y quilla = sus alturas.
    fino = 0,3 una panza llena, 1 una punta en V. mete = cuánto se cierra arriba de la panza. parte = por dónde se quiebra, en u; huesos = los de sus dos mitades."""

    def __init__(s, proa, popa, manga, borda, quilla, fino, mete=0.0, parte=.52, grueso=.022, huesos=("proa", "popa")):
        s.proa, s.popa, s.manga, s.borda, s.quilla, s.fino, s.mete, s.parte, s.grueso, s.huesos = proa, popa, manga, borda, quilla, fino, mete, parte, grueso, huesos

    def punto(s, u, v, lado=1):
        k = 1 - (1 - min(v, 1)) ** 1.7
        a, b = s.proa[0] + (s.proa[1] - s.proa[0]) * k + (v - min(v, 1)) * (s.proa[1] - s.proa[0]) * .4, s.popa[0] + (s.popa[1] - s.popa[0]) * v
        q, r = lista(s.quilla, u), lista(s.borda, u)
        w = max(0.0, lista(s.manga, u))
        forma = (1 - (1 - min(max(v, 0), 1)) ** 2) ** lista(s.fino, u)
        w *= forma * (1 - s.mete * max(0, v - .62))
        return V((lado * w, a + (b - a) * u, q + (r - q) * v))

    def normal(s, u, v, lado=1):
        e = .012
        du = s.punto(min(u + e, 1), v, lado) - s.punto(max(u - e, 0), v, lado)
        dv = s.punto(u, v + e, lado) - s.punto(u, max(v - e, 0), lado)
        n = du.cross(dv)
        n = n.normalized() if n.length > 1e-10 else V((lado, 0, 0))
        return -n if n.x * lado < 0 else n

    def fuera(s, u, v, lado, sale):
        """El mismo punto, corrido para afuera."""
        return s.punto(u, v, lado) + s.normal(u, v, lado) * sale

    def adentro(s, u, z, lado=1, mas=0.0):
        """Un punto de la cara de adentro a esa altura."""
        v = (z - lista(s.quilla, u)) / (lista(s.borda, u) - lista(s.quilla, u))
        p = s.punto(u, v, lado)
        w = abs(p.x) - s.grueso - mas
        return V((lado * max(w, .0), p.y, z))

    def u_de(s, y, v=1.0):
        a, b = 0.0, 1.0
        for _ in range(24):
            c = (a + b) / 2
            a, b = (c, b) if s.punto(c, v).y < y else (a, c)
        return (a + b) / 2

    def mitades(s, u0=0.0, u1=1.0):
        """[(hueso, desde, hasta)], lo que de ese pedazo le toca a cada mitad."""
        r = []
        if u0 < s.parte:
            r.append((s.huesos[0], u0, min(u1, s.parte)))
        if u1 > s.parte:
            r.append((s.huesos[1], max(u0, s.parte), u1))
        return r

    def de(s, y, v=1.0):
        """El hueso de lo que está a esa altura del largo."""
        return s.huesos[0] if s.u_de(y, v) < s.parte else s.huesos[1]


def datos(nombre, c, flotador=0.0, bocas=()):
    """Le agrega al .tres lo que necesita guiones/estelas3d.gd: cuánto mide el casco a flote y de dónde sale el humo. flotador = a cuánto del medio va cada uno;
    bocas = las de los cañones de babor, en los ejes de acá."""
    from taller_unidad import SALIDA
    a = [c.punto(u, -lista(c.quilla, u) / (lista(c.borda, u) - lista(c.quilla, u))) for u in (i / 20 for i in range(21))]
    f = SALIDA / f"{nombre}.tres"
    t = f.read_text() + f"metadata/flota = Vector4({-min(p.y for p in a):.3f}, {max(p.y for p in a):.3f}, {max(p.x for p in a):.3f}, {flotador:g})\n"
    if bocas:
        t += "metadata/bocas = PackedVector3Array(" + ", ".join(f"{p[0]:.3f}, {p[2]:.3f}, {-p[1]:.3f}" for p in bocas) + ")\n"
    f.write_text(t)


def bocas(c, us, v, largo=.13):
    """Dónde termina cada cañón de babor."""
    return [c.punto(u, v) + c.normal(u, v) * largo for u in us]


def tramos(n, u0, u1):
    return max(1, round(n * (u1 - u0)))


@pieza
def forro(m, c, tracas, nu, tono=1.0, viva=.42, tinglado=.008, pinta=(), lejos=2):
    """Las tablas de afuera. viva = hasta qué altura (v) va casi siempre abajo del agua: ésa es un paño solo, negra de brea y con verdín. De ahí a la borda, tantas
    tracas, y tinglado es cuánto monta cada una sobre la de abajo; tono = número, terna o f(hilada, u); pinta = las hiladas que van del color del reino.
    De lejos, tantos paños como dice lejos, con las mismas tablas pintadas."""
    if malla.BAJO:
        nu, filas = max(4, round(nu * .5)), lejos
    else:
        filas = tracas
    for lado in (1, -1):
        for f in range(-1, filas):
            a, b = (0, viva) if f < 0 else (viva + (1 - viva) * f / filas, viva + (1 - viva) * (f + 1) / filas)
            ancho = malla.BAJO or f < 0
            fila, u0, claro = m.r.randrange(TRACAS), m.r.uniform(0, 2), m.r.uniform(.88, 1.10)
            for hueso, ua, ub in c.mitades():
                with m.en(hueso):
                    n = tramos(nu, ua, ub)
                    pts, largo, ids = [], 0.0, []
                    for i in range(n + 1):
                        u = ua + (ub - ua) * i / n
                        e = 0 if ancho else tinglado
                        p, q = c.fuera(u, a, lado, e), c.fuera(u, b, lado, e * .15)
                        if i:
                            largo += (p - pts[-1][0]).length
                        pts.append((p, q))
                        alto = min((q - p).length, TR * TRACAS - .006) if ancho else TR * .94
                        abajo = TR * TRACAS - .003 if ancho else fila * TR + TR * .97
                        t = tono(max(f, 0) if not malla.BAJO else round((f + .5) * tracas / filas), u) if callable(tono) else tono
                        if f < 0:
                            t = por(t, (.42, .48, .42))
                        x = 1.0 if f in pinta and not malla.BAJO else None
                        fuera = [(p, c.normal(u, a + .02, lado), uvr("forro", u0 + ua * 2 + largo, abajo)), (q, c.normal(u, b - .02, lado), uvr("forro", u0 + ua * 2 + largo, abajo - alto))]
                        ids.append([m.vert(*w, por(terna(t), claro), x) for w in fuera])
                        if not ancho and tinglado:            # el canto de abajo de la tabla, en sombra
                            r = c.punto(u, a, lado)
                            ids[-1] += [m.vert(w, V((0, 0, -1)), uvr("forro", u0 + largo, fila * TR + TR * k), por(terna(t), .45)) for w, k in ((p, .90), (r, .96))]
                    for i in range(n):
                        g, h = ids[i], ids[i + 1]
                        m.tri(g[0], h[0], h[1])
                        m.tri(g[0], h[1], g[1])
                        if len(g) > 2:
                            m.tri(g[2], h[2], h[3])
                            m.tri(g[2], h[3], g[3])


def tira(m, c, f, u0, u1, nu, reg="viga", tono=1.0, x=None, caras=(0, 1, 2), ambos=True):
    """Una pieza larga que sigue el casco. f(u, lado) -> sus cuatro esquinas, dando la vuelta: cada cara va de una a la siguiente. caras = cuáles se dibujan."""
    nu = max(3, round(nu * .5)) if malla.BAJO else nu
    for lado in (1, -1) if ambos else (1,):
        arranca = m.r.uniform(.02, max(.03, ancho_reg(reg) - 3.2)) if reg != "forro" else m.r.uniform(0, 2)
        for hueso, ua, ub in c.mitades(u0, u1):
            with m.en(hueso):
                n = tramos(nu / max(u1 - u0, .05), ua, ub)
                filas = [f(ua + (ub - ua) * i / n, lado) for i in range(n + 1)]
                medio = [sum(q, V((0, 0, 0))) / len(q) for q in filas]
                for k in caras:
                    k2, largo, ids = (k + 1) % len(filas[0]), 0.0, []
                    v = m.r.uniform(.005, max(.006, alto_reg(reg) - .08))
                    for i, q in enumerate(filas):
                        a, b = q[k], q[k2]
                        if i:
                            largo += (a - filas[i - 1][k]).length
                        d = filas[min(i + 1, n)][k] - filas[max(i - 1, 0)][k]
                        nn = d.cross(b - a)
                        nn = nn.normalized() if nn.length > 1e-9 else ARRIBA
                        if nn.dot((a + b) / 2 - medio[i]) < 0:
                            nn = -nn
                        t = tono(ua + (ub - ua) * i / n, k) if callable(tono) else tono
                        ids.append([m.vert(p, nn, uvr(reg, arranca + largo, v + e), terna(t), x) for p, e in ((a, 0), (b, min((b - a).length, alto_reg(reg) - .02)))])
                    for g, h in zip(ids, ids[1:]):
                        m.tri(g[0], h[0], h[1])
                        m.tri(g[0], h[1], g[1])


@pieza
def cinton(m, c, v, nu=12, sale=.016, alto=.030, tono=1.0, reg="viga", x=None, u0=0.0, u1=1.0):
    """Un madero que faja el casco por afuera, a la altura v (o f(u) -> v)."""
    en = v if callable(v) else lambda u: v

    def f(u, lado):
        p, n = c.punto(u, en(u), lado), c.normal(u, en(u), lado)
        s = V((0, 0, alto / 2))
        return [p + s - n * .004, p + s + n * sale, p - s + n * sale, p - s - n * .004]
    tira(m, c, f, u0, u1, nu, reg, tono, x, caras=(1,) if malla.BAJO else (0, 1))


@pieza
def borda(m, c, piso, nu=12, tono=1.0, tapa=1.0, u0=0.0, u1=1.0, x=None, ancho=.012):
    """La cara de adentro de la borda, hasta el piso de la cubierta (f(u) -> z), y la regala: el madero que la tapa, gastado por las sogas."""
    g = c.grueso

    def dentro(u, lado):
        a, z = c.punto(u, 1, lado), piso(u)
        p = c.adentro(u, a.z, lado)
        return [p, V((c.adentro(u, z, lado).x, p.y, z - .01)), V((p.x + lado * .5, p.y, z))]          # el tercero no se dibuja: dice para dónde es afuera
    tira(m, c, dentro, u0, u1, nu, "tabla", por(terna(tono), .82), caras=(0,))

    def regala(u, lado):
        p = c.punto(u, 1, lado)
        a, b = V((lado * ancho, 0, 0)), V((0, 0, .020))
        q = c.adentro(u, p.z, lado)
        return [p + a - b * .3, p + a + b, q - a + b, q - a - b * .3]
    tira(m, c, regala, u0, u1, nu, "viga", tapa, x, caras=(1,) if malla.BAJO else (0, 1, 2))


@pieza
def cubierta(m, c, piso, u0, u1, nu=8, tono=(1.25, 1.12, .95), cae=.010):
    """El piso, de tablas a lo largo, apenas más alto en el medio (cae). piso = f(u) -> z."""
    nu = max(2, round(nu * .5)) if malla.BAJO else nu
    for lado in (1, -1):
        arranca, fila = m.r.uniform(.1, 2.2), m.r.randrange(2)
        for hueso, ua, ub in c.mitades(u0, u1):
            with m.en(hueso):
                n = tramos(nu / max(u1 - u0, .05), ua, ub)

                def f(i, j):
                    u = ua + (ub - ua) * i / n
                    z = piso(u)
                    p = c.adentro(u, z, lado, -.006)
                    w = abs(p.x) * j
                    return V((lado * w, p.y, z + (cae if j == 0 else 0))), uvr("forro", arranca + (p.y - c.proa[1]) * .9, .002 + min(w * .75, TR * TRACAS - .004)), por(terna(tono), 1 - .22 * j)
                m.grilla(f, n, 1)


@pieza
def espejo_liso(m, c, v0=0.0, v1=1.0, tono=1.0, filas=6, abomba=.0):
    """La popa cuando es chata: tablas acostadas, de una banda a la otra."""
    filas = max(2, filas // 2) if malla.BAJO else filas
    with m.en("popa"):
        for f in range(filas):
            a, b = v0 + (v1 - v0) * f / filas, v0 + (v1 - v0) * (f + 1) / filas
            u0, fila, t = m.r.uniform(0, 2), m.r.randrange(TRACAS), por(terna(tono), m.r.uniform(.86, 1.1))
            alto = TR * (TRACAS if malla.BAJO else 1) * .96

            def g(i, j):
                p, q = c.punto(1, a + (b - a) * j, 1), c.punto(1, a + (b - a) * j, -1)
                k = i / 2
                return p.lerp(q, k) + V((0, abomba * math.sin(math.pi * k), 0)), uvr("forro", u0 + (p.x - q.x) * k, (TR * (TRACAS if malla.BAJO else fila + 1)) - .002 - alto * j), t
            m.grilla(g, 2, 1, hacia=(0, 1, .01))


@pieza
def quiebre(m, c, piso):
    """Lo que se ve de cada mitad cuando el barco se parte: el corte oscuro de la bodega y las tablas astilladas. Entero, queda tapado adentro."""
    u = c.parte
    z = piso(u) - .008
    vs = [0, .25, .5, .75, 1] if not malla.BAJO else [0, .5, 1]
    q, r = lista(c.quilla, u), lista(c.borda, u)
    corte = [((z - q) / (r - q)) * v for v in vs]
    for hueso, d in (("proa", 1), ("popa", -1)):
        with m.en(hueso):
            p = [c.punto(u, v, 1) for v in corte] + [c.punto(u, v, -1) for v in reversed(corte)]
            m.cara([V((w.x * .97, w.y, w.z)) for w in p], [uvr("hueco", .1, .05)] * len(p), (0, d, 0), (1.6, 1.2, 1.0))
            for k in range(0 if malla.BAJO else 5):
                v = m.r.uniform(.25, .95) * corte[-1]
                for lado in (1, -1):
                    w = c.punto(u, v, lado)
                    a = V((w.x * .92, w.y - d * .02, w.z))
                    s = m.r.uniform(.05, .12)
                    m.cara([a, a + V((0, 0, .035)), a + V((-lado * .015, d * s, m.r.uniform(0, .03)))], [uvr("tabla", .1, .01), uvr("tabla", .1, .045), uvr("tabla", .1 + s, .03)], (lado, 0, 0), (1.2, 1.0, .8))


# ---------- sogas y palos ----------
@pieza
def soga(m, puntos, r=.0045, tono=1.0, lados=3, reg="cuerda", cae=0.0, lejos=False, x=None):
    """Un cabo. cae = cuánto se afloja en el medio, y entonces va en varios tramos. lejos = se ve también en la versión de juego."""
    if malla.BAJO:
        if not lejos:
            return
        r = max(r, .0062)
    p = [V(q) for q in puntos]
    if cae and len(p) == 2:
        n = 2 if malla.BAJO else 4
        p = [p[0].lerp(p[1], i / n) - ARRIBA * cae * math.sin(math.pi * i / n) for i in range(n + 1)]
    u0, largo, antes = m.r.uniform(.01, .15), 0.0, None
    tope = ancho_reg(reg) - .02
    for i, a in enumerate(p):
        t = (p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized()
        h = ARRIBA - t * t.z
        h = h.normalized() if h.length > .05 else V((1, 0, 0))
        s = t.cross(h)
        if i:
            largo += (a - p[i - 1]).length
        ids = []
        for j in range(lados + 1):
            g = 2 * math.pi * j / lados + .5
            d = s * math.cos(g) + h * math.sin(g)
            ids.append(m.vert(a + d * r, d, uvr(reg, u0 + min(largo * .8, tope - u0), .006 + .044 * j / lados), terna(tono), x))
        if antes:
            for j in range(lados):
                m.tri(antes[j], ids[j], ids[j + 1])
                m.tri(antes[j], ids[j + 1], antes[j + 1])
        antes = ids


@pieza
def palo(m, a, b, r0, r1, tono=(1.05, .84, .62), n=8, zunchos=()):
    """Un mástil: un tronco cepillado que se afina, con sus vueltas de soga donde dice zunchos (de 0 a 1)."""
    a, b = V(a), V(b)
    m.tubo(a, b, r0, r1, n=10 if malla.BAJO else n, tono=tono, caps=(False, True))
    G = (b - a).normalized().to_track_quat("Z", "Y").to_matrix()
    for z in zunchos if not malla.BAJO else ():
        r = r0 + (r1 - r0) * z
        m.torno(a.lerp(b, z), [(r + .007, 0), (r + .006, .034)], n, "cuerda", m.r.uniform(.85, 1.05), giro=G)


@pieza
def verga(m, a, b, r, tono=(1.0, .80, .60), n=6, puntas=.45, zunchos=(.5,)):
    """Un palo de vela: grueso en el medio, fino en las puntas y con las vueltas del estrobo."""
    a, b = V(a), V(b)
    k = a.lerp(b, .5)
    if malla.BAJO:
        soga(m, [a, b], r * .85, tono, 4, "viga", lejos=True)
        return
    for q in (a, b):
        m.tubo(k, q, r, r * puntas, n=n, tono=tono, caps=(False, True))
    G = (b - a).normalized().to_track_quat("Z", "Y").to_matrix()
    for z in zunchos if not malla.BAJO else ():
        rr = r * (1 - (1 - puntas) * abs(z - .5) * 2)
        m.torno(a.lerp(b, z) - (b - a).normalized() * .02, [(rr + .006, 0), (rr + .006, .038)], n, "cuerda", 1.0, giro=G)


@pieza
def obenques(m, arriba, pies, escalones=6, lejos=2, r=.0045, tono=.62, vigotas=True):
    """Los cabos que sostienen el palo por una banda, del tope a la borda, y sus escalones de soga. pies = dónde se amarra cada uno."""
    arriba, pies = V(arriba), [V(p) for p in pies]
    cuales = pies if not malla.BAJO else [pies[round(i * (len(pies) - 1) / max(lejos - 1, 1))] for i in range(lejos)]
    for k, p in enumerate(cuales):
        soga(m, [p, arriba], r, tono, lejos=True)
        if vigotas and not malla.BAJO:                        # la vigota: dos bochas de madera con su acollador
            d = (arriba - p).normalized()
            for z in (.010, .045):
                m.torno(p + d * z, [(0, 0), (.012, .008), (0, .016)], 4, "viga", (.55, .42, .32), giro=d.to_track_quat("Z", "Y").to_matrix())
    if not malla.BAJO:
        for e in range(1, escalones + 1):
            q = .10 + .70 * e / (escalones + 1)
            soga(m, [pies[0].lerp(arriba, q), pies[-1].lerp(arriba, q)], r * .62, tono * 1.15)


# ---------- velas ----------
def vela(m, reg, esq, panza, nu, nv, hueso, lejos=(4, 3), espejada=False, rota=0.0, alunada=.05, sale=(0, -1, 0), tono=1.0, arruga=.012):
    """Una vela de cuatro puntas, con sus dos caras. esq = arriba a babor, arriba a estribor, abajo a estribor, abajo a babor; panza = cuánto se infla hacia «sale»; alunada = cuánto se
    levanta el borde de abajo en el medio; rota = cuánto le falta al borde de abajo, en jirones. hueso = el que gira con la verga; lo inflado cuelga además de su
    «panza», que es otro hueso con el mismo nombre y _p."""
    a, b, c, d = map(V, esq)
    if malla.BAJO:
        nu, nv = lejos
    sale, sem = V(sale), m.r.uniform(0, 50)
    lw, lh = ancho_reg(reg), alto_reg(reg)
    dien = [m.r.uniform(.15, 1) if k % 2 else m.r.uniform(0, .35) for k in range(nu + 1)]

    def cuanto(s, t):
        """Lo inflado de cada lugar, de 0 a 1: nada en la verga, y en los puños de abajo sólo un poco."""
        return math.sin(math.pi * s) ** .75 * math.sin(math.pi * min(1, .06 + t * .74)) ** .9

    def punto(i, j):
        s, t = i / nu, j / nv
        corta = rota * dien[i] if j == nv else 0
        tt = t * (1 - corta)
        k = cuanto(s, t)
        p = a.lerp(b, s).lerp(d.lerp(c, s), tt)
        p = p + (V((a - d)).normalized() * (alunada * math.sin(math.pi * s) * t ** 2.5))
        p = p + sale * (panza * k + arruga * ruido((s * 5, t * 2.2, 0), 1.3, sem) * (t if t < 1 else .8))
        return p, k, s, tt

    def poner(lado):
        ids, pts = [], [[punto(i, j) for j in range(nv + 1)] for i in range(nu + 1)]
        for i in range(nu + 1):
            fila = []
            for j in range(nv + 1):
                p, k, s, t = pts[i][j]
                n = (pts[min(i + 1, nu)][j][0] - pts[max(i - 1, 0)][j][0]).cross(pts[i][min(j + 1, nv)][0] - pts[i][max(j - 1, 0)][0]).normalized()
                n = (-n if n.dot(sale) < 0 else n) * lado
                q = uvr(reg, lw * ((1 - s) if espejada else s), lh * min(max(t, .004), .996))
                v = m.vert(p + n * .0025, n, q, por(terna(tono), 1.0 if lado > 0 else .90))
                m.W[v] = {hueso: 1 - k, hueso + "_p": k}
                fila.append(v)
            ids.append(fila)
        for i in range(nu):
            for j in range(nv):
                w, x, y, z = ids[i][j], ids[i + 1][j], ids[i + 1][j + 1], ids[i][j + 1]
                if (i + j) % 2:
                    m.tri(w, x, y), m.tri(w, y, z)
                else:
                    m.tri(w, x, z), m.tri(x, y, z)
    with m.en(hueso):
        poner(1)
        poner(-1)
    return lambda s, t: punto(s * nu, t * nv)[0]


def latina(m, reg, alto, bajo, puno, panza, nu, nv, hueso, lejos=(4, 2), sale=(1, 0, 0), arruga=.010, tono=1.0):
    """Una vela de tres puntas, colgada de su entena: alto = la punta de atrás de la entena, bajo = la de adelante, puno = la de abajo, donde va la escota.
    La franja va entera: su lado izquierdo es la baluma, el de abajo el pujamen, y la diagonal, la entena."""
    alto, bajo, puno, sale = V(alto), V(bajo), V(puno), V(sale)
    if malla.BAJO:
        nu, nv = lejos
    lw, lh, sem = ancho_reg(reg), alto_reg(reg), m.r.uniform(0, 50)

    def punto(i, j):
        """s, de la baluma al puño de adelante; t, de la entena al pujamen."""
        s, t = i / nu, j / nv
        arriba, abajo = alto.lerp(bajo, s), puno.lerp(bajo, s)
        k = math.sin(math.pi * min(1, .04 + s * .80)) ** .8 * math.sin(math.pi * min(1, .05 + t * .72)) ** .9
        p = arriba.lerp(abajo, t) + ARRIBA * (.055 * math.sin(math.pi * s) * t ** 3)
        p = p + sale * (panza * k + arruga * ruido((s * 5, t * 2, 0), 1.4, sem) * min(t, 1 - s) * 2)
        return p, k, s, s + (1 - s) * t

    def poner(lado):
        ids, pts = [], [[punto(i, j) for j in range(nv + 1)] for i in range(nu + 1)]
        for i in range(nu + 1):
            fila = []
            for j in range(nv + 1):
                p, k, s, v = pts[i][j]
                du = pts[min(i + 1, nu)][j][0] - pts[max(i - 1, 0)][j][0]
                dv = pts[i][min(j + 1, nv)][0] - pts[i][max(j - 1, 0)][0]
                if dv.length < 1e-6:
                    dv = pts[i - 1][min(j + 1, nv)][0] - pts[i - 1][max(j - 1, 0)][0]
                n = du.cross(dv).normalized()
                n = (-n if n.dot(sale) < 0 else n) * lado
                w = m.vert(p + n * .0025, n, uvr(reg, lw * min(max(s, .004), .996), lh * min(max(v, .004), .996)), por(terna(tono), 1.0 if lado > 0 else .92))
                m.W[w] = {hueso: 1 - k, hueso + "_p": k}
                fila.append(w)
            ids.append(fila)
        for i in range(nu):
            for j in range(nv):
                m.tri(ids[i][j], ids[i + 1][j], ids[i + 1][j + 1])
                m.tri(ids[i][j], ids[i + 1][j + 1], ids[i][j + 1])
    with m.en(hueso):
        poner(1)
        poner(-1)
    return lambda s, t: punto(s * nu, t * nv)[0]


@pieza
def envergues(m, a, b, r, cuantos):
    """Los cabos con los que la vela está atada a su palo: una vuelta cada tanto."""
    if malla.BAJO:
        return
    a, b = V(a), V(b)
    G = (b - a).normalized().to_track_quat("Z", "Y").to_matrix()
    for k in range(cuantos):
        z = (k + .5) / cuantos
        rr = r * (1 - .5 * abs(z - .5) * 2)
        m.torno(a.lerp(b, z), [(rr + .005, 0), (rr + .005, .012)], 4, "cuerda", 1.05, giro=G)


@pieza
def gallardete(m, p, largo, alto, hueso, n=6, reg="manto", tono=1.0):
    """La flámula del tope, del color del reino: nace en p, mira a la popa y termina en dos puntas."""
    n = 2 if malla.BAJO else n
    p = V(p)
    with m.en(hueso):
        for lado in (1, -1):
            def f(i, j):
                s = i / n
                w = alto * (1 - .55 * s)
                return p + V((.030 * math.sin(s * 7) * s + lado * .0015, largo * s * (1 if j != 1 or i < n else .80), -.02 * s + w * (.5 - j / 2))), uvr(reg, .1 + largo * s, .05 + alto * j / 2), terna(tono * (1 + .18 * math.cos(s * 7)))
            m.grilla(f, n, 2, hacia=(lado, 0, 0))


# ---------- lo que lleva ----------
@pieza
def canon(m, p, lado, largo=.13, r=.022, reg="hierro", tono=.62, cuna=True):
    """Un cañón que asoma por la banda: p = la boca de la porta, del lado de afuera. Con sus anillos, la joya de la boca y el ánima negra."""
    G = V((lado, 0, .06)).normalized().to_track_quat("Z", "Y").to_matrix()
    p = V(p)
    perfil = [(r * 1.0, -largo * .3), (r * 1.10, largo * .10), (r * .82, largo * .16), (r * .72, largo * .74), (r * 1.06, largo * .88), (r * .92, largo * .97)]
    if malla.BAJO:
        perfil = [(r * 1.0, 0), (r * .85, largo * .75), (r * 1.10, largo)]
    n = 6 if not malla.BAJO else 5
    m.torno(p, perfil, n, reg, tono, giro=G)
    b = p + G @ V((0, 0, largo * (.972 if not malla.BAJO else 1.002)))
    m.cara([b + G @ V((math.cos(g) * r * .78, math.sin(g) * r * .78, .0)) for g in (2 * math.pi * k / n for k in range(n))], [uvr("hueco", .1, .05)] * n, G @ V((0, 0, 1)))


@pieza
def porta(m, p, lado, w=.062, h=.056, tapa=70, tono=1.05, n=None, giro=0.0):
    """La abertura de un cañón: el hueco, su marco claro y la tapa levantada, pintada por dentro del color del reino."""
    p = V(p)
    a = V((-math.sin(giro) * lado, math.cos(giro), 0))
    f = V((lado * math.cos(giro), math.sin(giro), 0))
    en = lambda y, z, x=0.0: p + a * y + ARRIBA * z + f * x
    m.cara([en(-w / 2, -h / 2, .003), en(w / 2, -h / 2, .003), en(w / 2, h / 2, .003), en(-w / 2, h / 2, .003)], [uvr("hueco", .1, .05)] * 4, f)
    if not malla.BAJO:
        for y0, z0, y1, z1 in ((-.5, -.5, .5, -.5), (-.5, -.5, -.5, .5), (.5, -.5, .5, .5)):
            m.viga(en(y0 * w * 1.1, z0 * h * 1.1, .006), en(y1 * w * 1.1, z1 * h * 1.1, .006), .012, .012, arriba=f, bisel=0, caps=False, tono=por((1.25, 1.02, .78), tono), oculta=-f)
    if tapa:
        g = math.radians(tapa)
        q = [en(-w * .50, h * .58, .012), en(w * .50, h * .58, .012)]
        d = f * math.sin(g) + ARRIBA * -math.cos(g)
        q += [q[1] + d * h * .92, q[0] + d * h * .92]
        s = f * -math.cos(g) + ARRIBA * -math.sin(g)              # la cara de adentro, que con la tapa alzada mira para abajo; de arriba se ve el dorso
        if not malla.BAJO:
            m.cara(q, [uvr("viga", .3, .02), uvr("viga", .3 + w, .02), uvr("viga", .3 + w, .07), uvr("viga", .3, .07)], s, (1.2, 1.2, 1.2), x=1.0)
            m.cara([q[3], q[2], q[2] - s * .010, q[3] - s * .010], [uvr("viga", .3, .02), uvr("viga", .3 + w, .02), uvr("viga", .3 + w, .03), uvr("viga", .3, .03)], d, (1.0, .8, .6))
        m.cara([v - s * .010 for v in q], [uvr("viga", .5, .02), uvr("viga", .5 + w, .02), uvr("viga", .5 + w, .07), uvr("viga", .5, .07)], -s, (1.35, 1.35, 1.35), x=1.0)


@pieza
def fardo(m, c, l, w, h, giro=0.0, reg="red", tono=1.0, ladea=0.0):
    """Un bulto de arpillera con su red."""
    from formas import volumen
    c = V(c)
    d = V((math.sin(giro), math.cos(giro), 0))
    eje = [(c + d * l * (f - .5) + ARRIBA * (h * .5 + ladea * (f - .5)), w * .5 * k, h * .5 * k, h * .5 * k) for f, k in ((0, .04), (.02, .82), (.14, 1.0), (.5, 1.03), (.86, 1.0), (.98, .82), (1, .04))]
    sem = m.r.uniform(0, 50)
    volumen(m, eje, 6, 10, reg, lambda p, n, u, a: por(terna(tono), 1 + .12 * ruido(p, 8, sem)), cuadrado=4.2, bulto=lambda u, a: .006 * ruido((u * 3, math.cos(math.radians(a)) * 1.5, math.sin(math.radians(a)) * 1.5), 1.4, sem) if .05 < u < .95 else 0)


@pieza
def tonel(m, c, r=.034, h=.085, acostado=None, tono=1.0):
    """Un barril de duelas con dos aros. acostado = hacia dónde mira la tapa, en grados; si no, está parado."""
    c = V(c)
    G = V((math.cos(math.radians(acostado)), math.sin(math.radians(acostado)), 0)).to_track_quat("Z", "Y").to_matrix() if acostado is not None else None
    if acostado is not None:
        c = c + ARRIBA * r - G @ V((0, 0, h / 2))
    m.torno(c, [(r * .82, 0), (r, h * .5), (r * .82, h)], 8, "tabla", por((1.0, .80, .60), tono), giro=G)
    n = 8 if not malla.BAJO else 5
    g = G or malla.Matrix.Identity(3)
    for z, d in ((h - .006, 1), (.006, -1)) if acostado is not None else ((h - .006, 1),):
        m.cara([c + g @ V((r * .8 * math.cos(2 * math.pi * i / n), r * .8 * math.sin(2 * math.pi * i / n), z)) for i in range(n)],
               [uvr("tabla", .3 + r * math.cos(2 * math.pi * i / n), .06 + r * math.sin(2 * math.pi * i / n)) for i in range(n)], g @ V((0, 0, d)), por((.9, .7, .52), tono))
    for z in (.22, .78) if not malla.BAJO else ():
        m.torno(c, [(r * .94, h * z - .007), (r * .94, h * z + .007)], 8, "hierro", .8, giro=G)


@pieza
def ancla(m, p, d, alto=.15, tono=.55):
    """Un ancla de cepo colgada de p; d = hacia dónde se abren las uñas."""
    if malla.BAJO:
        return
    p, d = V(p), V(d).normalized()
    b = p - ARRIBA * alto
    m.viga(p, b, .013, .013, reg="hierro", tono=tono, bisel=0, arriba=d)
    for s in (-1, 1):
        m.viga(b, b + d * s * alto * .40 + ARRIBA * alto * .24, .016, .013, reg="hierro", tono=tono, bisel=0, caps=False, afinar=.6)
    e = d.cross(ARRIBA)
    m.viga(p - e * alto * .36 - ARRIBA * .012, p + e * alto * .36 - ARRIBA * .012, .018, .018, tono=.8, bisel=0)
    soga(m, [p + ARRIBA * .002, p + ARRIBA * .03], .006, .9)


@pieza
def escotilla(m, c, w, l, z, tono=1.0):
    """El enjaretado: un marco con una reja de listones sobre la bodega oscura."""
    x, y = c
    m.cara([V((x + a * w / 2, y + b * l / 2, z + .010)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [uvr("hueco", .1, .05)] * 4, ARRIBA)
    for s in (-1, 1):
        m.viga((x + s * w / 2, y - l / 2, z + .012), (x + s * w / 2, y + l / 2, z + .012), .022, .030, tono=por((.95, .75, .56), tono), bisel=0)
        m.viga((x - w / 2, y + s * l / 2, z + .012), (x + w / 2, y + s * l / 2, z + .012), .022, .030, tono=por((.95, .75, .56), tono), bisel=0)
    for k in range(0 if malla.BAJO else 4):
        q = (k + 1) / 5 - .5
        m.viga((x + q * w, y - l / 2, z + .016), (x + q * w, y + l / 2, z + .016), .011, .010, tono=por((1.2, 1.0, .78), tono), bisel=0, caps=False)
        m.viga((x - w / 2, y + q * l, z + .018), (x + w / 2, y + q * l, z + .018), .011, .010, tono=por((1.2, 1.0, .78), tono), bisel=0, caps=False)


@pieza
def rollo_de_soga(m, c, r=.040, vueltas=2):
    for k in range(0 if malla.BAJO else vueltas):
        m.torno(V(c) + V((m.r.uniform(-.004, .004), m.r.uniform(-.004, .004), .016 * k)), [(r * .55, .004), (r * .85, .018), (r * 1.04, .002)], 8, "cuerda", m.r.uniform(.85, 1.1))


@pieza
def farol(m, c, alto=.10):
    """El farol de popa: hierro y vidrio amarillo."""
    c = V(c)
    r = alto * .32
    if malla.BAJO:
        m.torno(c, [(r, 0), (r * .9, alto * .6), (0, alto)], 5, "oro", 1.2)
        return
    m.torno(c, [(r * .3, 0), (r * 1.0, alto * .16)], 5, "hierro", .6)
    m.torno(c, [(r * .85, alto * .16), (r * .95, alto * .60)], 5, "oro", 1.5)
    m.torno(c, [(r * 1.2, alto * .58), (r * .6, alto * .80), (0, alto * 1.08)], 5, "hierro", .6)


# ---------- cómo se mueve ----------
def mecido(f, cabeceo, rolido, sube=.0, fase=0.0):
    """El casco sobre el oleaje: cabecea dos veces por cada balanceo."""
    return {"casco": ((cabeceo * onda(2 * f, .1 + fase), rolido * onda(f, fase), 0), (0, 0, sube * onda(2 * f, .35 + fase)))}


def viento(f, fuerza, flamea, cuadras=(), latinas=(), panza=.13):
    """Las velas: fuerza = 1, llenas como están modeladas; menos, sueltas. flamea = cuánto les entra y les sale el viento."""
    r = {}
    for i, n in enumerate(cuadras):
        q = f + .13 * i
        r[n] = (0, 0, 1.6 * flamea * onda(f, .2 * i))
        r[n + "_p"] = ((0, 0, 0), (0, (1 - fuerza) * panza + .020 * flamea * (onda(2 * q) + .5 * onda(5 * q)), .008 * flamea * onda(3 * q)))
    for i, n in enumerate(latinas):
        q = f + .17 * i
        r[n] = (0, 0, 2.2 * flamea * onda(f, .3 + .2 * i))
        r[n + "_p"] = ((0, 0, 0), (-(1 - fuerza) * panza * .8 + .018 * flamea * (onda(2 * q) + .5 * onda(5 * q)), 0, .006 * flamea * onda(3 * q)))
    return r


def flamea(f, fase=0.0):
    """El gallardete, que nunca está quieto."""
    return 0, 5 * onda(3 * f, fase), 14 * onda(2 * f, .1 + fase) + 6 * onda(5 * f, fase)


def se_caen(q):
    """Los cañones, cuando el casco se abre: se van al fondo antes que nadie."""
    from taller_unidad import pasa
    return (0, 0, 0), (0, 0, -1.2 * pasa(q, (0, 0), (.08, .06), (.50, 1)))


def hundido(t, c, dura=1.2, abre=(38, 34), baja=(1.05, 1.0), escora=16):
    """Se quiebra al medio: las dos mitades se clavan por donde se partieron, escoran cada una para un lado y se van abajo."""
    from taller_unidad import pasa
    q = t / dura
    abrir = pasa(q, (0, 0), (.10, .10), (.62, 1), (1, 1.12))
    bajar = pasa(q, (0, 0), (.16, .03), (.58, .36), (1, 1))
    return {"casco": ((0, 5 * pasa(q, (0, 0), (.12, 1), (.35, -.6), (1, 0)), 0), (0, 0, -.02 * abrir)),
            "proa": ((-abre[0] * abrir, escora * abrir, -7 * abrir), (0, -.10 * abrir, -baja[0] * bajar)),
            "popa": ((abre[1] * abrir, -escora * .8 * abrir, 6 * abrir), (0, .10 * abrir, -baja[1] * bajar))}


# ---------- los castillos: lo que se levanta por encima de la borda ----------
class Castillo:
    """Un pedazo del casco que sigue para arriba. alto = f(u) -> z de su borda; piso = z de su cubierta; mete = cuánto se cierra por casillero que sube;
    lanza = cuánto se vuelca la popa para atrás (o la proa para adelante) por casillero."""

    def __init__(s, c, u0, u1, alto, piso, mete=.35, lanza=.25):
        s.c, s.u0, s.u1, s.alto, s.piso, s.mete, s.lanza, s.grueso = c, u0, u1, alto, piso, mete, lanza, .020

    def punto(s, u, z, lado=1, dentro=0.0):
        p = s.c.punto(u, 1, lado)
        k = max(0, z - p.z)
        w = max(.012, abs(p.x) * (1 - s.mete * k) - dentro)
        y = p.y + s.lanza * k * ((u - .5) * 2 if s.u1 > .9 or s.u0 < .1 else 0)
        return V((lado * w, y, z))


@pieza
def castillo(m, k, filas=4, nu=5, tono=1.0, piso_tono=(1.25, 1.12, .95), regala=1.0, x=None, frente=None, puerta=True, borda_reino=None):
    """Los costados por fuera y por dentro, el piso, la regala, y el mamparo con su puerta del lado del medio del barco. frente = z desde donde sube el mamparo."""
    c = k.c
    filas = 1 if malla.BAJO else filas
    nu = max(2, round(nu * .5)) if malla.BAJO else nu
    hueso = "popa" if (k.u0 + k.u1) / 2 > c.parte else "proa"
    us = [k.u0 + (k.u1 - k.u0) * i / nu for i in range(nu + 1)]
    with m.en(hueso):
        for lado in (1, -1):
            for f in range(filas):
                fila, u0, claro = m.r.randrange(TRACAS), m.r.uniform(0, 2), m.r.uniform(.88, 1.1)
                e = .006 if not malla.BAJO else 0

                def g(i, j):
                    u = us[i]
                    a, b = c.punto(u, 1, 1).z, k.alto(u)
                    z = a + (b - a) * (f + j) / filas
                    p = k.punto(u, z, lado, -e * (1 - j))
                    v = TR * (fila + .97 - .94 * j) if not malla.BAJO else min(TR * TRACAS - .004, .004 + (b - a) / filas) * (1 - j)
                    return p, uvr("forro", u0 + p.y, v), por(terna(tono), claro)
                m.grilla(g, nu, 1, hacia=(lado, 0, 0), x=borda_reino if f == filas - 1 and filas > 1 else None)
            # por dentro
            a0 = m.r.uniform(.1, 2)

            def h(i, j):
                u = us[i]
                p = k.punto(u, k.alto(u) if j == 0 else k.piso, lado, k.grueso)
                return p, uvr("tabla", a0 + p.y, .01 + min(.4, (k.alto(u) - p.z))), por(terna(tono), .85)
            m.grilla(h, nu, 1, hacia=(-lado, 0, 0))

            def q(i, j):
                u = us[i]
                p = k.punto(u, k.alto(u), lado, k.grueso + .008 if j == (1 if malla.BAJO else 2) else -.012)
                return p + ARRIBA * (.018 if j or malla.BAJO else -.004), uvr("viga", a0 + p.y, .02 + .03 * j), terna(regala)
            m.grilla(q, nu, 2 if not malla.BAJO else 1, hacia=(lado * .3, 0, 1), x=x)

            def d(i, j):
                p = k.punto(us[i], k.piso, lado, k.grueso - .004)
                w = abs(p.x) * j
                return V((lado * w, p.y, k.piso)), uvr("forro", a0 + p.y * .9, .002 + min(TR * TRACAS - .004, w * .75)), por(terna(piso_tono), 1 - .18 * j)
            m.grilla(d, nu, 1)
        # el mamparo, y la regala que lo remata
        if frente is not None:
            u = k.u0 if hueso == "popa" else k.u1
            n = (0, -1, 0) if hueso == "popa" else (0, 1, 0)
            a, b = k.punto(u, frente, 1, .004), k.punto(u, frente, -1, .004)
            z = k.piso + .012
            e, r = k.punto(u, z, 1, .004), k.punto(u, z, -1, .004)
            y = max(a.y, e.y) if hueso == "popa" else min(a.y, e.y)
            for w in (a, b, e, r):
                w.y = y
            w = (b - a).length
            t = por(terna(tono), 1.15)
            v = m.r.randrange(2) * 22 / malla.PX
            m.cara([a, b, r, e], [uvr("tabla", .3, .01 + v), uvr("tabla", .3, .01 + v + min(w, .43)), uvr("tabla", .3 + (r - b).length, .01 + v + min(w, .43)), uvr("tabla", .3 + (r - b).length, .01 + v)], n, t)
            if not malla.BAJO:
                m.viga(e + V(n) * .008, r + V(n) * .008, .022, .026, tono=regala, bisel=0, caps=False)
            if puerta:
                al = (z - frente) * .74
                f = V(n) * .004
                q = V((0, y, frente)) + f
                m.cara([q + V((s * .046, 0, dz)) for s, dz in ((-1, 0), (1, 0), (1, al * .8), (.5, al), (-.5, al), (-1, al * .8))], [uvr("hueco", .1, .05)] * 6, n)
                for s in (-1, 1) if not malla.BAJO else ():
                    m.viga(q + V((s * .052, 0, 0)), q + V((s * .052, 0, al * .82)), .016, .016, tono=por((1.2, .98, .74), tono), bisel=0, caps=False)
                    m.viga(q + V((s * .054, 0, al * .80)), q + V((0, 0, al * 1.06)), .016, .016, tono=por((1.2, .98, .74), tono), bisel=0, caps=False)


@pieza
def espejo_alto(m, k, z0, z1, reg="espejo", tono=1.0, saca=.004, filas=1):
    """El remate de popa de un castillo, de banda a banda, con la franja de las ventanas (o la que se diga)."""
    with m.en("popa"):
        lw, lh = ancho_reg(reg), alto_reg(reg)

        def f(i, j):
            z = z0 + (z1 - z0) * j / filas
            p = k.punto(1, z) if z > k.c.punto(1, 1).z else k.c.punto(1, (z - lista(k.c.quilla, 1)) / (lista(k.c.borda, 1) - lista(k.c.quilla, 1)))
            return V(((p.x + .007) * (1 - 2 * i / filas), p.y + saca, p.z)), uvr(reg, .002 + (lw - .004) * i / filas, .002 + (lh - .004) * (1 - j / filas)), terna(tono)
        m.grilla(f, filas, filas, hacia=(0, 1, .05))


@pieza
def baranda(m, puntos, alto=.055, cada=.075, tono=1.0, x=None, r=.012, cerrada=False):
    """Una baranda de balaustres sobre una línea de puntos."""
    p = [V(q) for q in puntos]
    pares = list(zip(p, p[1:])) + ([(p[-1], p[0])] if cerrada else [])
    for a, b in pares:
        m.viga(a + ARRIBA * alto, b + ARRIBA * alto, r * 1.5, r * 1.3, tono=tono, bisel=0, caps=False, x=x)
        n = max(1, round((b - a).length / cada))
        for i in range(0 if malla.BAJO else n + (0 if cerrada else 1)):
            q = a.lerp(b, i / n)
            soga(m, [q, q + ARRIBA * alto], r * .62, por(terna(tono), .92), reg="viga", x=x)


@pieza
def cofa(m, c, r, alto, tono=(.80, .60, .44), palos=10):
    """La canasta del palo: piso redondo sobre su cono, y un cerco de tablas paradas que se abre, con su aro."""
    c = V(c)
    m.torno(c, [(r * .22, -alto * .55), (r * .80, 0)], 12, "tabla", por(tono, .75))
    n = 12 if not malla.BAJO else 7
    m.cara([c + V((math.cos(g) * r * .8, math.sin(g) * r * .8, .001)) for g in (2 * math.pi * i / n for i in range(n))], [uvr("tabla", .3 + .2 * math.cos(2 * math.pi * i / n), .2 + .18 * math.sin(2 * math.pi * i / n)) for i in range(n)], ARRIBA, por(tono, 1.2))
    if malla.BAJO:
        m.torno(c, [(r * .80, 0), (r, alto), (r * .74, .01)], 12, "tabla", tono)
        return
    k = 13
    for i in range(k):
        g0, g1 = 2 * math.pi * (i + .06) / k, 2 * math.pi * (i + .94) / k
        t, fila = por(tono, m.r.uniform(.78, 1.18)), m.r.randrange(10) * 22 / malla.PX
        z = alto * m.r.uniform(.96, 1.05)
        for s, e in ((1, 0), (-1, .012)):
            q = [c + V((math.cos(g) * (rr - e), math.sin(g) * (rr - e), zz)) for g, rr, zz in ((g0, r * .8, 0), (g1, r * .8, 0), (g1, r, z), (g0, r, z))]
            m.cara(q, [uvr("tabla", .2 + (alto if w > 1 else 0), fila + .003 + .040 * (w in (1, 2))) for w in range(4)], V((math.cos((g0 + g1) / 2), math.sin((g0 + g1) / 2), 0)) * s, por(t, 1 if s > 0 else .7))
    for z, rr in ((.18, .84), (.92, .99)):
        m.torno(c, [(r * rr + .011, alto * z - .010), (r * rr + .013, alto * z + .008), (r * rr - .006, alto * z + .012)], 12, "viga", por(tono, 1.2))


@pieza
def escala(m, a, b, ancho=.07, peldanos=5, tono=(1.1, .9, .68)):
    """Una escalera de barco, de a a b."""
    if malla.BAJO:
        return
    a, b = V(a), V(b)
    d = (b - a).normalized()
    l = d.cross(ARRIBA).normalized()
    for s in (-1, 1):
        m.viga(a + l * s * ancho / 2, b + l * s * ancho / 2, .012, .024, tono=tono, bisel=0, caps=False)
    for i in range(peldanos):
        q = a.lerp(b, (i + .5) / peldanos)
        w, f = l * ancho / 2, V((d.x, d.y, 0)).normalized() * .016
        m.cara([q - w - f, q + w - f, q + w + f, q - w + f], [uvr("viga", .2 + a, .03 + b) for a, b in ((0, 0), (ancho, 0), (ancho, .032), (0, .032))], ARRIBA, por(tono, 1.3))


def armar_con(*partes):
    """armar(m) de esas partes, en orden. CUENTA=1 adelante de construir.sh dice cuántos triángulos lleva cada una."""
    import os

    def armar(m):
        r = []
        for f in partes:
            antes = m.tris
            f(m)
            r.append(f"{f.__name__} {m.tris - antes}")
        if os.environ.get("CUENTA"):
            print("   ", "lejos:" if malla.BAJO else "cerca:", ", ".join(r))
    return armar
