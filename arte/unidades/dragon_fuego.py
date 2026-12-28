"""El fuego del dragón, simulado: gas caliente que sube, se enrosca y se enfría, en una caja de un par de millones de celdas (numpy y nada más), mirado después de costado.

    arte/unidades/dragon_fuego.sh                      los cuatro, unos quince minutos; o los que se nombren: estallido llama cola chorro

    estallido  64 cuadros: la bola que revienta, se abre y se vuelve humo
    llama      32 que se repiten: el fuego del suelo
    cola       32 que se repiten: la bola en vuelo, con lo que deja atrás (la cabeza, abajo)
    chorro     32 que se repiten: lo que sale de la boca (la boca, abajo)

Cada uno es una lámina de cuadros: rojo, cuánta luz le llega al humo; verde, cuánto calor se ve; azul, cuánto calor hay en lo más caliente; alfa, cuánto tapa. El color se lo pone
dragon_fuego.gdshaderinc. Todo sale de números con semilla: rehacerlo da lo mismo. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

import numpy as np

RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "arte/normandos"))
F = np.float32


def suave(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


class Caja:
    """x, y (para el fondo) y z (arriba). Una unidad = una celda; la velocidad, en celdas por paso."""

    def __init__(s, n, sem):
        s.n = n
        s.g = np.random.default_rng(sem)
        s.X = np.stack(np.meshgrid(*[np.arange(k, dtype=F) for k in n], indexing="ij"))
        s.v = np.zeros((3, *n), F)
        s.cosas = {}
        k = [np.fft.fftfreq(m) for m in n[:2]] + [np.fft.rfftfreq(n[2])]
        K = np.meshgrid(*k, indexing="ij")
        s.K = [1j * np.sin(2 * math.pi * q) for q in K]
        s.K2 = sum(np.abs(q) ** 2 for q in s.K) + 1e-6
        s.paso = 0

    def ruido(s, esc, sem):
        """De -1 a 1, suave, con manchas de ese tamaño."""
        g = np.random.default_rng(sem)
        b = g.standard_normal([max(int(k / esc) + 3, 4) for k in s.n]).astype(F)
        return np.clip(s._lee(b, [x / esc for x in s.X]), -2, 2) / 1.4

    @staticmethod
    def _lee(a, p):
        r = 0
        i = [np.clip(np.floor(q), 0, m - 2).astype(np.int32) for q, m in zip(p, a.shape)]
        f = [np.clip(q - k, 0, 1) for q, k in zip(p, i)]
        pl = a.ravel()
        base = (i[0] * a.shape[1] + i[1]) * a.shape[2] + i[2]
        for x in (0, 1):
            wx = f[0] if x else 1 - f[0]
            for y in (0, 1):
                wy = wx * (f[1] if y else 1 - f[1])
                j = base + (x * a.shape[1] + y) * a.shape[2]
                r = r + wy * (pl[j] * (1 - f[2]) + pl[j + 1] * f[2])
        return r.astype(F)

    def llevar(s):
        atras = s.X - s.v
        medio = [s._lee(s.v[k], atras) for k in range(3)]
        p = s.X - .5 * (s.v + np.stack(medio))
        s.v = np.stack([s._lee(s.v[k], p) for k in range(3)])
        ida = s.X + s.v
        for c, a in s.cosas.items():                    # ida y vuelta: lo que se borronea, se devuelve
            b = s._lee(a, p)
            e = b + .5 * (a - s._lee(b, ida))
            s.cosas[c] = np.clip(e, b * .55, b * 1.22 + 1e-4)

    def remolinos(s, cuanto):
        d = lambda a, e: (np.roll(a, -1, e) - np.roll(a, 1, e)) * .5
        w = np.stack([d(s.v[2], 1) - d(s.v[1], 2), d(s.v[0], 2) - d(s.v[2], 0), d(s.v[1], 0) - d(s.v[0], 1)])
        m = np.sqrt((w * w).sum(0))
        g = np.stack([d(m, e) for e in range(3)])
        g /= np.sqrt((g * g).sum(0)) + 1e-4
        s.v += cuanto * np.cross(g, w, axis=0).astype(F)

    def cerrar(s, crece=0.0):
        """Lo que entra es lo que sale, salvo donde se expande."""
        h = [np.fft.rfftn(s.v[k]) for k in range(3)]
        div = sum(k * q for k, q in zip(s.K, h))
        if not np.isscalar(crece):
            div = div - np.fft.rfftn(crece)
        pr = div / s.K2
        s.v = np.stack([np.fft.irfftn(q + k * pr, s.n) for k, q in zip(s.K, h)]).astype(F)

    def bordes(s, piso=True):
        n = s.n
        e = np.ones(n, F)
        for k in range(3):
            d = np.minimum(s.X[k] + (99 if k == 2 and not piso else 0), n[k] - 1 - s.X[k])
            e *= suave(0, 7, d) if k < 2 else suave(0, 9, n[2] - 1 - s.X[2])
        s.v *= e
        for c in s.cosas:
            s.cosas[c] *= e
        if piso:
            s.v[2][:, :, :2] = np.maximum(s.v[2][:, :, :2], 0)


def mirar(T, S, ancho, alto, inclina=0.0, denso=.10, luz=(.35, .8), fuego=.10, humo=1.0):
    """De la caja a un cuadro: se acumula de adelante para atrás. inclina = grados desde arriba."""
    nx, ny, nz = T.shape
    a = math.radians(inclina)
    P = max(ny, int(ny * math.cos(a) + nz * math.sin(a)))
    u = np.linspace(0, nx - 1, ancho, dtype=F)
    w = np.linspace(0, nz - 1, alto, dtype=F)
    d = np.linspace(-P / 2, P / 2, int(P * .9), dtype=F)
    U, W, D = np.meshgrid(u, w, d, indexing="ij")
    # gira alrededor del pie
    y = ny / 2 + D * math.cos(a) + (W - nz * .12) * math.sin(a) * 1.0
    z = nz * .12 + (W - nz * .12) * math.cos(a) - D * math.sin(a)
    ok = ((y >= 0) & (y <= ny - 1) & (z <= nz - 1)) * (suave(-.5, 7, z) if inclina else z >= 0)
    t, h = Caja._lee(T, [U, y, z]) * ok, Caja._lee(S, [U, y, z]) * ok
    den = np.clip(h, 0, 4) * denso * humo + np.clip(t - .12, 0, 1.5) * denso * 1.1
    # la luz baja desde arriba y un poco de costado
    esc = nz / alto
    sobre = np.cumsum(den[:, ::-1], 1)[:, ::-1] * esc
    corre = np.roll(sobre, int(ancho * .03), 0)
    sol = np.exp(-.55 * (.6 * sobre + .4 * corre)) * .85 + .15 * np.exp(-.25 * np.cumsum(den, 2))
    pasa = np.exp(-np.cumsum(den, 2))
    pasa0 = np.concatenate([np.ones_like(pasa[:, :, :1]), pasa[:, :, :-1]], 2)
    q = pasa0 * (1 - np.exp(-den))
    alfa = 1 - pasa[:, :, -1]
    sale = (q * sol).sum(2) / np.maximum(q.sum(2), 1e-4)
    calor = (pasa0 * np.clip(t, 0, 2) ** 1.6).sum(2) * fuego
    pico = (np.clip(t, 0, 1.6) * np.sqrt(pasa0)).max(2)
    return np.stack([sale, 1 - np.exp(-calor), np.clip(pico / 1.4, 0, 1), alfa], -1)[:, ::-1].transpose(1, 0, 2)


def marco(im):
    """Nada llega al borde del cuadro."""
    h, w = im.shape[:2]
    y, x = np.mgrid[0:h, 0:w]
    k = suave(0, w * .07, np.minimum(x, w - 1 - x)) * suave(0, h * .05, y) * suave(-1, h * .02, h - 1 - y)
    return im * k[..., None] ** [0, 1, 1, 1]


def lamina(nombre, cuadros, cols):
    import lienzo
    h, w = cuadros[0].shape[:2]
    filas = len(cuadros) // cols
    o = np.zeros((h * filas, w * cols, 4))
    for i, c in enumerate(cuadros):
        o[i // cols * h:(i // cols + 1) * h, i % cols * w:(i % cols + 1) * w] = marco(c)
    sale = RAIZ / ".sk/dragon_fuego"
    sale.mkdir(parents=True, exist_ok=True)
    lienzo.png(sale / f"dragon_{nombre}.png", np.clip(o, 0, 1))
    print(nombre, o.shape, "alfa", round(float(o[..., 3].mean()), 3), "calor", round(float(o[..., 1].mean()), 3), flush=True)


def repetir(cs, n):
    """Los que sobran al final se funden con los primeros: así vuelve a empezar sin salto."""
    m = len(cs) - n
    return [cs[i] * (k := suave(0, 1, (i + .5) / m)) + cs[n + i] * (1 - k) if i < m else cs[i] for i in range(n)]


def estallido():
    c = Caja((128, 112, 128), 11)
    X, Y, Z = c.X
    n1, n2 = c.ruido(17, 1), c.ruido(7, 2)
    r = np.sqrt((X - 63.5) ** 2 + (Y - 55.5) ** 2 + ((Z - 13) * 1.15) ** 2)
    b = suave(1, 0, (r - 15 - 5.5 * n1 - 2.5 * n2) / 5)
    c.cosas = {"t": (b * (1.5 + .3 * n2)).astype(F), "h": (b * .5).astype(F)}
    dire = np.stack([X - 63.5, Y - 55.5, (Z - 7) * 1.1]) / np.maximum(r, 3)
    c.v = (dire * b * (3.2 + 2.2 * n1 + 1.0 * n2)).astype(F)
    cs = []
    pasos = [1] * 14 + [2] * 26 + [3] * 24                # al principio, de a poco: ahí pasa todo
    for i, k in enumerate(pasos):
        for _ in range(k):
            t = c.cosas["t"]
            c.v[2] += .115 * t - .006 * np.clip(c.cosas["h"], 0, 2)
            c.v += .05 * t * np.stack([c.ruido(9, 1000 + c.paso * 3 + e) for e in range(3)])
            c.remolinos(.34)
            c.bordes()
            c.cerrar((.075 * suave(26, 0, float(c.paso)) * np.clip(t, 0, 1.6)).astype(F))
            c.v *= .982
            c.llevar()
            t = c.cosas["t"]
            enfria = .016 * t + .030 * np.clip(t, 0, 2) ** 2 + .0035
            c.cosas["t"] = np.maximum(t - enfria, 0) * (1 if i < 26 else .94)
            c.cosas["h"] = (c.cosas["h"] + 1.25 * enfria * (t > .02)) * (.992 if i < 30 else .982)
            c.paso += 1
        se_va = 1 - .75 * suave(40, 63, float(i))
        cs.append(mirar(c.cosas["t"], c.cosas["h"], 256, 256, 32, .115, fuego=.16, humo=se_va))
        if i % 8 == 0:
            print("estallido", i, round(float(c.cosas["t"].max()), 2), round(float(np.abs(c.v).max()), 1), flush=True)
    lamina("estallido", cs, 8)


def _columna(nombre, n, fuente, sube, frio, vuelo, mece, sobra=16, cada=2, calienta=46, inclina=0, remolino=.30, viento=0.0, fuego=.17, humo=.35, piso=True, corta=0.0):
    c = Caja(n, 7)
    c.cosas = {"t": np.zeros(n, F), "h": np.zeros(n, F)}
    cs = []
    for i in range(calienta + (32 + sobra) * cada):
        f, va = fuente(c, i)
        c.cosas["t"] = np.maximum(c.cosas["t"], f)
        if va is not None:
            c.v = c.v * (1 - np.clip(f, 0, 1)) + va * np.clip(f, 0, 1)
        t = c.cosas["t"]
        c.v[2] += sube * t
        if viento:
            c.v[2] += (viento - c.v[2]) * .06
        c.v += mece * np.clip(t, 0, 1) * np.stack([c.ruido(8, 500 + i // 2 * 3 + e) for e in range(3)])
        c.remolinos(remolino)
        c.bordes(piso)
        c.cerrar((.012 * f).astype(F))
        c.v *= .985
        c.llevar()
        t = c.cosas["t"]
        en = frio * t + frio * 1.6 * t ** 2 + frio * .30 + corta
        c.cosas["t"] = np.maximum(t - en, 0)
        c.cosas["h"] = (c.cosas["h"] + en * (t > .02)) * .95
        if i >= calienta and (i - calienta) % cada == 0:
            cs.append(mirar(c.cosas["t"], c.cosas["h"], 128, 256, inclina, .16, fuego=fuego, humo=humo))
    print(nombre, round(float(np.abs(c.v).max()), 1), flush=True)
    lamina(nombre, repetir(cs, 32), 8)


def llama():
    def fuente(c, i):
        X, Y, Z = c.X
        n = c.ruido(11, 70 + i // 5) * (1 - i % 5 / 5) + c.ruido(11, 71 + i // 5) * (i % 5 / 5)
        r = np.sqrt((X - 39.5) ** 2 + ((Y - 31.5) * 1.15) ** 2)
        return ((suave(19, 9, r + 8 * n) * suave(1, 4, Z) * suave(13, 5, Z + r * .35)) * (1.25 + .35 * n)).astype(F), None
    _columna("llama", (80, 64, 160), fuente, .165, .0050, 0, .20, inclina=12, cada=2, calienta=110, viento=1.5, remolino=.36, corta=.0105, fuego=.12, humo=.22)


def cola():
    def fuente(c, i):
        X, Y, Z = c.X
        n = c.ruido(9, 170 + i // 3) * (1 - i % 3 / 3) + c.ruido(9, 171 + i // 3) * (i % 3 / 3)
        r = np.sqrt((X - 39.5) ** 2 + (Y - 31.5) ** 2 + (Z - 26) ** 2)
        f = suave(17, 11, r + 3.2 * n)
        va = np.stack([(X - 39.5) * .035, (Y - 31.5) * .035, np.full(c.n, 1.0)]) * (1 + .5 * n)
        return (f * (1.45 + .25 * n)).astype(F), va.astype(F)
    _columna("cola", (80, 64, 160), fuente, .012, .0125, 1, .20, viento=2.9, cada=2, remolino=.42, fuego=.13, humo=.7, piso=False)


def chorro():
    def fuente(c, i):
        X, Y, Z = c.X
        n = c.ruido(6, 270 + i // 2)
        r = np.sqrt((X - 39.5) ** 2 + (Y - 31.5) ** 2)
        f = suave(8, 4, r + 1.6 * n) * suave(11, 6, Z)
        va = np.stack([(X - 39.5) * .11 + .5 * n, (Y - 31.5) * .11, 5.2 + 1.6 * n])
        return (f * 1.6).astype(F), va.astype(F)
    _columna("chorro", (80, 64, 160), fuente, .03, .0120, 1, .30, viento=2.6, cada=1, calienta=130, remolino=.42, fuego=.16, humo=.6, piso=False)


if __name__ == "__main__":
    import os
    for q in os.environ.get("CUALES", "estallido llama cola chorro").split():
        globals()[q]()
