"""Lo que Thor necesita y el taller de los que vuelan (cielo.py) no trae: mechones dibujados hebra por hebra, el relieve del músculo, el prisma de cantos vivos del martillo,
las runas, y una cuarta capa en su mapa propio que dice de qué es cada cosa (piel, cuero, pelo, metal, ojo o nube), para que thor.gdshaderinc le dé a cada una su luz.
Todo sale de números con semilla. GPL-3.0-or-later. Parte de 7k-moderno."""
import math
import types

import cielo as C
import numpy as np
from cielo import M, mez, suave, unidad

A = np.array
CLASES = {"piel": 0.0, "cuero": .2, "pelo": .4, "metal": .6, "ojo": .8, "nube": 1.0}


# ---------------------------------------------------------------- hebras
def hebras(sem, tonos, L=1024, W=288, n=300, mechones=5, junta=.70, onda=.07, corto=.62, fina=1.5, espiga=1.0):
    """Un mechón dibujado hebra por hebra: cada una nace en la raíz, se junta con las de su manojo hacia la punta, tiene su largo, su altura y su tono. Devuelve (color y alfa, alto),
    a la mitad del tamaño en que se dibuja. tonos: de lo hondo a lo que le da el sol."""
    az = np.random.default_rng(sem)
    Z, tono, tapa = np.full((L, W), -9.0), np.zeros((L, W)), np.zeros((L, W))
    u = np.linspace(0, 1, L)
    centro = np.linspace(-.72, .72, mechones) + az.uniform(-.08, .08, mechones)
    hondo, fase, largo, amp = az.uniform(0, 1, mechones), az.uniform(0, 6.28, mechones), az.uniform(corto + .12, 1, mechones), az.uniform(.5, 1.3, mechones)
    filas = np.arange(L)
    for k in range(n):
        x0 = np.clip(az.normal(0, .44), -.93, .93) if k % 3 else az.uniform(-.88, .88)
        m = int(np.abs(centro - x0 + az.normal(0, .12)).argmin())
        lar = np.clip(largo[m] + az.normal(0, .07) - .10 * abs(x0), .30, .995)
        va = np.clip(u / lar, 0, 1)
        cae = junta * va ** 1.25
        x = x0 * (1 - cae) + (centro[m] + (x0 - centro[m]) * .10) * cae
        x = x + onda * amp[m] * np.sin(fase[m] + u * 9.0) * suave(0, .35, u) + .018 * np.sin(u * az.uniform(12, 26) + az.uniform(0, 6.28)) * u
        if k % 11 == 0:                                 # la que se escapa
            x = x + az.uniform(-.30, .30) * suave(.35, 1, u) ** 1.4
        z0, t0 = az.uniform(0, 1) * .8 + hondo[m] * .5, np.clip(az.normal(.5, .22), 0, 1)
        nace = az.uniform(0, .20) * (k % 6 > 0)              # la raíz tampoco es un corte derecho
        g = fina * az.uniform(.75, 1.25) * (1 - .75 * va ** 3 * espiga) * (u < lar) * suave(nace, nace + .03, u + .012)
        c = (x * .5 + .5) * (W - 1)
        for d in range(-3, 4):
            j = np.round(c).astype(int) + d
            e = np.abs(j - c) / np.maximum(g, .01)
            ok = (j >= 0) & (j < W) & (e < 1.15) & (g > .2)
            f, jj, ee = filas[ok], j[ok], np.minimum(e[ok], 1)
            h = z0 + .42 * np.sqrt(1 - ee ** 2)
            gana = h > Z[f, jj]
            f, jj = f[gana], jj[gana]
            Z[f, jj], tapa[f, jj] = h[gana], 1
            tono[f, jj] = np.clip(t0 * .62 + .38 * h[gana] / 1.7 + .12 * np.sin(u[f] * 31 + k), 0, 1)
    h = np.where(tapa > 0, Z, 0)
    med = M.difuminar(h[..., None], 5)[..., 0] / np.maximum(M.difuminar(tapa[..., None], 5)[..., 0], .05)
    hueco = np.clip((h - med) * 1.1 + .55, 0, 1)          # lo que queda abajo de las otras, a la sombra
    t = np.clip(tono * .62 + hueco * .38, 0, 1)
    col = mez(mez(tonos[0], tonos[1], suave(.12, .52, t)), tonos[2], suave(.52, .95, t)) * (.50 + .62 * hueco)[..., None]
    col = col * (.86 + .14 * suave(0, .22, u))[:, None, None]
    # el color sigue por debajo del recorte, si no los bordes salen negros
    col = M.rellenar(col, tapa > 0, 14)
    mitad = lambda a: a.reshape(L // 2, 2, W // 2, 2, -1).mean((1, 3))
    return mitad(np.concatenate([col, tapa[..., None]], -1)), mitad(np.clip(h, 0, 2)[..., None])[..., 0]


def mechon(sem, tonos, rug=.46, pasa=.42, hondo=.0016, **k):
    """Una pintura para tira(): se dibuja una vez y se lee."""
    guarda = {}

    def f(q):
        if not guarda:
            guarda["c"], guarda["h"] = hebras(sem, tonos, **k)
        uv = np.stack([q.uv[:, 1], q.uv[:, 0]], 1)
        c, h = M.muestra(guarda["c"], uv), M.muestra(guarda["h"][..., None], uv)[:, 0]
        return C.Piel(c[:, :3], hondo * h, rug=rug, pasa=pasa, recorte=c[:, 3])
    return f


# ---------------------------------------------------------------- el músculo
def lados(T):
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    return np.unique(np.sort(e, 1), axis=0)


def alisar(V, T, vueltas):
    e, n = lados(T), len(V)
    g = np.bincount(e.ravel(), minlength=n)[:, None]
    for _ in range(vueltas):
        s = np.zeros_like(V)
        np.add.at(s, e[:, 0], V[e[:, 1]])
        np.add.at(s, e[:, 1], V[e[:, 0]])
        V = V * .4 + s / np.maximum(g, 1) * .6
    return V


def esculpir(V, T, N, cuanto, vueltas=26, tope=.012):
    """Exagera la forma que ya tiene: lo que sobresale, sobresale más, y lo hondo se hunde. Devuelve los puntos y, por punto, qué tan alto (1) u hondo (-1) queda."""
    d = ((V - alisar(V, T, vueltas)) * N).sum(1)
    d = np.clip(d, -tope, tope)
    return V + N * (d * cuanto)[:, None], np.clip(d / (tope * .55), -1, 1)


# ---------------------------------------------------------------- el martillo
def corte(chaflan=.10, por=5):
    """Un cuadrado de medio lado 1 con las esquinas matadas, y renglones pegados al canto para que la luz lo dibuje: puntos (p, 2)."""
    c = 1 - chaflan
    un = [(1, y) for y in [-c, -c * .94] + list(np.linspace(-c * .6, c * .6, por - 2)) + [c * .94, c]]
    r = []
    for k in range(4):
        a = k * math.pi / 2
        r += [(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for x, y in un]
    return A(r)


def prisma(c, eje, alto, secciones, chaflan=.10):
    """secciones = [(por dónde del eje, medio lado, medio alto)]: anillos de cantos vivos, con las dos tapas. Devuelve V, T y sus UV (a lo largo, alrededor)."""
    eje, alto = unidad(eje), unidad(alto)
    lado = np.cross(alto, eje)
    K = corte(chaflan)
    K = np.concatenate([K, K[:1]])
    P = A([[c + eje * f + lado * k[0] * a + alto * k[1] * b for k in K] for f, a, b in secciones])
    V, t, uv = C.grilla(P)
    n = np.einsum("ij,ij->", np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]]), V[t].mean(1) - c)
    return V, (t if n > 0 else t[:, ::-1]), uv


def segmento(x, y, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = np.clip(((x - a[0]) * dx + (y - a[1]) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
    return np.hypot(x - a[0] - t * dx, y - a[1] - t * dy)


# del futhark antiguo, en una caja de 0 a 1: M J O L N I R, y las de victoria y trueno
RUNAS = [[(.1, 0, .1, 1), (.9, 0, .9, 1), (.1, 1, .9, .5), (.9, 1, .1, .5)], [(.45, .95, .1, .65), (.1, .65, .45, .35), (.55, .65, .9, .35), (.9, .35, .55, .05)],
         [(.5, 1, .15, .65), (.5, 1, .85, .65), (.15, .65, .9, 0), (.85, .65, .1, 0)], [(.3, 0, .3, 1), (.3, 1, .8, .65)], [(.5, 0, .5, 1), (.2, .65, .8, .35)], [(.5, 0, .5, 1)],
         [(.2, 0, .2, 1), (.2, 1, .75, .78), (.75, .78, .25, .5), (.25, .5, .8, 0)], [(.5, 0, .5, 1), (.5, 1, .12, .66), (.5, 1, .88, .66)], [(.3, 0, .3, 1), (.3, .78, .8, .5), (.8, .5, .3, .22)]]


def runa(x, y, cual):
    """A qué distancia está del trazo de esa runa, con x e y de 0 a 1 en su caja. cual: una por punto."""
    d = np.full(len(x), 9.0)
    for i, r in enumerate(RUNAS):
        k = cual % len(RUNAS) == i
        for s in r:
            d[k] = np.minimum(d[k], segmento(x[k], y[k], s[:2], s[2:]))
    return d


def nudo(x, v, cintas=4):
    """Un lazo nórdico de varias cintas que pasan una por arriba y otra por abajo. x corre, una vuelta por unidad; v de 0 a 1 a lo ancho. (alto de la cinta, 0 en el fondo; qué tan cerca del fondo)."""
    alto = np.zeros(len(x))
    for k in range(cintas):
        f = (x + k / cintas) * 2 * math.pi
        d = np.abs(v - (.5 + .40 * np.sin(f)))
        g = .34 / cintas * np.sqrt(1 + (1.1 * np.cos(f)) ** 2)
        c = np.clip(1 - (d / g) ** 2, 0, 1) ** .5
        pasa = .72 + .28 * np.cos(f * 2 + math.pi * (k % 2)) * np.sign(np.cos(f))
        alto = np.maximum(alto, c * pasa)
    return alto


# ---------------------------------------------------------------- la escultura, con la clase de cada cosa
class Escultura(C.Escultura):
    """clases = {nombre de la parte: clase}. El mapa propio queda en rojo, lo que brilla; verde, lo que deja pasar la luz; azul, la clase; y alfa, el recorte."""
    clases = {}

    def _hornear(s, m, de):
        sale, real = {}, C.lienzo
        C.lienzo = types.SimpleNamespace(png=lambda ruta, a: sale.__setitem__(ruta.stem.rsplit("_", 1)[1], (ruta, a)))
        try:
            super()._hornear(m, de)
        finally:
            C.lienzo = real
        ruta, pro = sale.pop("propio")
        n = len(pro)
        cl, hay = np.zeros((n, n, 1)), np.zeros((n, n), bool)
        for i, p in enumerate(s.partes):
            c = de == i
            r, h = M.raster(m["UV"][c], np.full((c.sum(), 3, 1), CLASES[s.clases[p.nombre]]), n)
            cl[h & ~hay] = CLASES[s.clases[p.nombre]]
            hay |= h
        cl = M.rellenar(cl, hay, 8)[::-1, :, 0]
        for r, a in sale.values():
            real.png(r, a)
        real.png(ruta, np.dstack([pro[..., 0], pro[..., 1], cl, pro[..., 2]]))
