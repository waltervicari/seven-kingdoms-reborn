"""Las nubes y el fuego de Jing Nung: bocanadas de volumen y un estallido simulados en tres dimensiones, y guardados con la luz que les llega de cada lado, para que en
la partida los alumbre el sol que haya, y también su propio fuego.

    arte/unidades/construir.sh jing_nung_efectos

Dos mapas de 2048 con 8 x 8 cuadros de 256, los mismos cuadros en los dos:
    jing_nung_efectos_lados_propio   luz que viene de la derecha, de la izquierda y de arriba; en el alfa, cuánto tapa
    jing_nung_efectos_calor_propio   luz que viene de abajo y de adelante; en el azul, cuánto arde; en el alfa, la luz de atrás
Cuadros, contando desde arriba: 0 a 7, nubes redondas; 8 a 15, jirones largos; 16 a 23, una lengua de fuego que nace y se apaga; 24 a 63, el estallido, en orden.
Nada viene de afuera. Rehacerlo da los mismos archivos. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import os
import pathlib
import struct
import sys
import zlib

sys.dont_write_bytecode = True
import numpy as np  # noqa: E402

RAIZ = pathlib.Path(__file__).resolve().parents[2]
BORRADOR = bool(os.environ.get("BORRADOR"))
CUADRO = 256
FINO = 96 if BORRADOR else 176                    # granitos por lado, para las nubes
GRUESO = 56 if BORRADOR else 120                  # y para el fuego
f32 = np.float32


def guardar(im, nombre):
    """PNG de 8 bits, siempre igual. Fila 0, arriba."""
    a = (np.clip(im, 0, 1) * 255 + .5).astype(np.uint8)
    h, w, _ = a.shape
    filas = np.concatenate([np.zeros((h, 1), np.uint8), a.reshape(h, -1)], 1)
    trozo = lambda n, d: struct.pack(">I", len(d)) + n + d + struct.pack(">I", zlib.crc32(n + d))
    ruta = RAIZ / ".sk/unidades" / nombre
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + trozo(b"IDAT", zlib.compress(filas.tobytes(), 1)) + trozo(b"IEND", b""))


def paso_suave(a, b, x):
    q = np.clip((x - a) / (b - a), 0, 1)
    return q * q * (3 - 2 * q)


def nudos(n, sem, cae=1.7, desde=2.0, hasta=1e9, estira=(1, 1, 1)):
    """Ruido de todas las escalas a la vez, de media 0 y desvío 1. desde, hasta: qué tamaños, en vueltas por lado."""
    g = np.random.RandomState(sem).normal(size=(n, n, n)).astype(f32)
    k = [np.fft.fftfreq(n, 1 / n) * e for e in estira]
    k[2] = np.fft.rfftfreq(n, 1 / n) * estira[2]
    K = np.sqrt(k[0][:, None, None] ** 2 + k[1][None, :, None] ** 2 + k[2][None, None, :] ** 2)
    filtro = np.where((K >= desde) & (K <= hasta), np.maximum(K, 1e-3) ** -(cae + 1), 0)
    r = np.fft.irfftn(np.fft.rfftn(g) * filtro, s=(n, n, n), axes=(0, 1, 2))
    return (r / r.std()).astype(f32)


# ---------------------------------------------------------------- de un volumen a los seis lados. Ejes: x a la derecha, y arriba, z hacia el que mira
def _luz(d, eje, al_reves, espesor):
    """Cuánta luz llega a cada granito viniendo de ese lado. La nube reparte: una parte va derecho y otra se cuela."""
    q = np.flip(d, eje) if al_reves else d
    s = np.cumsum(q, eje) - q * .5
    s = (np.flip(s, eje) if al_reves else s) * espesor
    return .62 * np.exp(-s) + .30 * np.exp(-s * .30) + .08 * np.exp(-s * .08)


def seis(d, calor, espesor, tapa):
    n = d.shape[0]
    a = 1 - np.exp(-d * tapa)
    pasa = np.exp(-(np.cumsum(d[:, :, ::-1], 2)[:, :, ::-1] - d) * tapa)
    w = a * pasa
    W = w.sum(2)
    r = []
    for eje, rev in ((0, True), (0, False), (1, True), (1, False), (2, True), (2, False)):      # de la derecha, de la izquierda, de arriba, de abajo, de adelante, de atrás
        L = _luz(d, eje, rev, espesor)
        r.append((w * L).sum(2) + 1e-3 * .5)
    r = [q / (W + 1e-3) for q in r]
    arde = (calor * pasa).sum(2)
    im = np.stack([*r, arde, 1 - np.exp(-d.sum(2) * tapa)], -1)       # (x, y, 8)
    im = np.swapaxes(im, 0, 1)[::-1]                                      # fila 0 arriba
    # al tamaño del cuadro
    q = (np.arange(CUADRO) + .5) * n / CUADRO - .5
    i = np.clip(np.floor(q).astype(int), 0, n - 2)
    f = np.clip(q - i, 0, 1)[:, None, None]
    im = im[i] * (1 - f) + im[i + 1] * f
    f = f.reshape(1, -1, 1)
    return im[:, i] * (1 - f) + im[:, i + 1] * f


# ---------------------------------------------------------------- las nubes
def _ejes(n):
    q = (np.arange(n, dtype=f32) + .5) / n * 2 - 1
    return np.meshgrid(q, q, q, indexing="ij")


def _bolas(X, Y, Z, bolas, k):
    """Bolas fundidas: menos de 0 adentro."""
    s = 0
    for x, y, z, r in bolas:
        s = s + np.exp(-(np.sqrt((X - x) ** 2 + (Y - y) ** 2 + (Z - z) ** 2) - r) / k)
    return -k * np.log(np.maximum(s, 1e-20))


def nube(sem):
    """Un copo de base casi plana, con sus bultos."""
    g = np.random.RandomState(100 + sem)
    X, Y, Z = (q * .86 for q in _ejes(FINO))
    bolas = [(0, -.05, 0, .36)]
    for i in range(15):
        a, q = i * 2.39996 + g.uniform(0, .8), (i + .5) / 15
        bolas.append((np.cos(a) * .50 * q ** .6, -.22 + .52 * (1 - q) * g.uniform(.5, 1.15) + .06, np.sin(a) * .40 * q ** .6, g.uniform(.15, .27) * (1.15 - .45 * q)))
    s = _bolas(X, Y, Z, bolas, .045)
    b = np.minimum(np.abs(nudos(FINO, 200 + sem, 1.6, 3, 12)), 1.6)          # bultos con el surco entre uno y otro: ruido doblado
    c = np.minimum(np.abs(nudos(FINO, 300 + sem, 1.5, 9, 40)), 1.6)
    s = s - .085 * b - .034 * c + .04
    s = np.maximum(s, -(Y + .40 + .05 * nudos(FINO, 400 + sem, 1.5, 2, 8)) * .7)
    borde = paso_suave(.86, .74, np.maximum(np.abs(X), np.abs(Y)))
    return paso_suave(.035, -.10, s) * borde


def jiron(sem):
    """Un velo largo de nube que el viento peina y enrula, de los que dejan las nubes al correr."""
    g = np.random.RandomState(500 + sem)
    X, Y, Z = _ejes(FINO)
    f1, f2 = g.uniform(0, 6.28, 2)
    # el aire lo revuelve: cada punto mira un poco más allá
    X, Y, Z = X + .10 * nudos(FINO, 700 + sem, 1.8, 2, 9), Y + .085 * nudos(FINO, 720 + sem, 1.8, 2, 9), Z + .085 * nudos(FINO, 740 + sem, 1.8, 2, 9)
    s = 9.0
    for k in range(4):
        y0 = (k - 1.5) * .15 + .13 * np.sin(X * (2.4 + k * .5) + f1 + k * 1.7)
        z0 = .17 * np.sin(X * 2.9 + f2 + k * 2)
        an = (.155 - .025 * abs(k - 1.5)) * np.clip(1 - np.abs(X + (k - 1.5) * .16) ** 2.0 * 1.55, .0, 1) - .02
        s = np.minimum(s, (np.sqrt((Y - y0) ** 2 + (Z - z0) ** 2) - an))
    hebra = np.minimum(np.abs(nudos(FINO, 600 + sem, 1.3, 3, 60, (2.6, 1, 1))), 1.8)      # ruido doblado: hilos y no manchas
    copo = np.minimum(np.abs(nudos(FINO, 640 + sem, 1.5, 6, 60)), 1.8)
    s = s + .075 * hebra + .035 * copo - .055
    X, Y, _ = _ejes(FINO)
    borde = paso_suave(.98, .70, np.abs(X)) * paso_suave(.98, .75, np.abs(Y))
    return paso_suave(.05, -.20, s) * borde * .62


# ---------------------------------------------------------------- el fuego: aire que sube, con lo que arde adentro
class Aire:
    def __init__(s, n, sem):
        s.n = n
        s.v = np.zeros((3, n, n, n), f32)
        s.calor, s.humo = np.zeros((n, n, n), f32), np.zeros((n, n, n), f32)
        s.i = np.stack(np.meshgrid(*[np.arange(n, dtype=f32)] * 3, indexing="ij"))
        k = np.fft.fftfreq(n) * 2 * np.pi
        kz = np.fft.rfftfreq(n) * 2 * np.pi
        s.K = np.stack(np.meshgrid(k, k, kz, indexing="ij")).astype(f32)
        s.K2 = np.maximum((s.K ** 2).sum(0), 1e-9)
        s.sem = sem
        X, Y, Z = _ejes(n)
        s.queda = paso_suave(1.0, .70, np.sqrt(X * X + Y * Y + Z * Z))      # nada llega al borde del cuadro

    def lleva(s, campos, dt):
        p = s.i - s.v * dt
        np.clip(p, 0, s.n - 1.001, out=p)
        a = p.astype(np.int32)
        f = p - a
        base = (a[0] * s.n + a[1]) * s.n + a[2]
        fx, fy, fz = f
        r = [0] * len(campos)
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = (fx if dx else 1 - fx) * (fy if dy else 1 - fy) * (fz if dz else 1 - fz)
                    j = base + (dx * s.n + dy) * s.n + dz
                    for k, c in enumerate(campos):
                        r[k] = r[k] + c.ravel()[j] * w
        return r

    def encoge(s, infla=0):
        """Que el aire no se junte ni se abra, salvo donde el estallido empuja."""
        F = np.stack([np.fft.rfftn(c) for c in s.v])
        div = (F * s.K).sum(0) * 1j
        if np.ndim(infla):
            div = div - np.fft.rfftn(infla)
        F = F + 1j * s.K * (div / s.K2)
        s.v = np.stack([np.fft.irfftn(c, s=(s.n,) * 3, axes=(0, 1, 2)) for c in F]).astype(f32)

    def remolinos(s, cuanto):
        d = lambda c, e: (np.roll(c, -1, e) - np.roll(c, 1, e)) * .5
        w = np.stack([d(s.v[2], 1) - d(s.v[1], 2), d(s.v[0], 2) - d(s.v[2], 0), d(s.v[1], 0) - d(s.v[0], 1)])
        m = np.sqrt((w ** 2).sum(0))
        g = np.stack([d(m, 0), d(m, 1), d(m, 2)])
        g /= np.sqrt((g ** 2).sum(0)) + 1e-5
        return cuanto * np.stack([g[1] * w[2] - g[2] * w[1], g[2] * w[0] - g[0] * w[2], g[0] * w[1] - g[1] * w[0]])


def estallido(sem, cuadros, pasos, radio, golpe, sube, enfria, alto, infla_hasta, revuelve, se_va):
    """La lista de (humo, calor) de cada cuadro."""
    n = GRUESO
    a = Aire(n, sem)
    esc = n / 128
    X, Y, Z = _ejes(n)
    r = np.sqrt(X ** 2 + (Y - alto) ** 2 + Z ** 2)
    m = nudos(n, sem, 1.1, 2, 16)
    m2 = nudos(n, sem + 1, .9, 5, 40)
    bola = paso_suave(radio * 1.15, radio * .55, r + .30 * radio * m + .14 * radio * m2)
    a.calor[:] = bola * (1.0 + .25 * m2)
    a.humo[:] = bola * .75
    dirs = np.stack([X, Y - alto, Z]) / np.maximum(r, .02)
    a.v[:] = dirs * bola * golpe * esc * (.75 + .55 * m)
    rev = np.stack([[nudos(n, sem + 10 + 3 * j + e, 1.3, 3, 20) for j in range(3)] for e in range(3)])
    r_ = []
    total = cuadros * pasos
    for t in range(total):
        q = t / total
        infla = a.calor * (golpe * .055 * max(0, 1 - q / infla_hasta)) if q < infla_hasta else 0
        a.v[1] += (sube * a.calor - .10 * a.humo * sube) * esc
        a.v += a.remolinos(.42)
        if q < .55:                                                             # y lo revuelve
            a.v += rev[:, t % 3] * (a.calor * revuelve * esc * (1 - q / .55))
        a.encoge(infla)
        a.v *= .972
        v0, v1, v2, a.calor, a.humo = a.lleva([a.v[0], a.v[1], a.v[2], a.calor, a.humo], 1.0)
        a.v = np.stack([v0, v1, v2])
        frio = np.clip(a.calor, 0, None)
        gana = np.minimum(frio, enfria * (.35 + frio ** 2 * 1.1))
        a.calor = frio - gana
        a.humo = (a.humo + gana * .85) * (1 - se_va * paso_suave(.25, .8, q))
        a.calor *= a.queda
        a.humo *= a.queda
        if (t + 1) % pasos == 0:
            r_.append((a.humo.copy(), a.calor.copy()))
    return r_


def main():
    L = CUADRO * 8
    lados, calor = np.zeros((L, L, 4)), np.zeros((L, L, 4))

    def poner(k, im):
        y, x = divmod(k, 8)
        z = np.s_[y * CUADRO:(y + 1) * CUADRO, x * CUADRO:(x + 1) * CUADRO]
        orilla = np.minimum(np.arange(CUADRO), np.arange(CUADRO)[::-1]) + .5
        orilla = np.clip(orilla / 6, 0, 1)                                    # que un cuadro no se cuele en el de al lado
        orilla = np.minimum(orilla[:, None], orilla[None])
        lados[z] = np.stack([im[..., 0], im[..., 1], im[..., 2], im[..., 7] * orilla], -1)
        calor[z] = np.stack([im[..., 3], im[..., 4], im[..., 6] * orilla, im[..., 5]], -1)
    for k in range(8):
        d = nube(k)
        poner(k, seis(d, d * 0, 9.0 / FINO * 4.2, 9.0 / FINO * 5.0))
        d = jiron(k)
        poner(8 + k, seis(d, d * 0, 9.0 / FINO * 2.4, 9.0 / FINO * 2.4))
        print("  nubes", k, flush=True)

    def fuego(desde, lista, arde):
        for k, (h, c) in enumerate(lista):
            e = np.clip(c, 0, 2)
            im = seis(h, e * arde * 100 / GRUESO, 9.0 / GRUESO * 2.4, 9.0 / GRUESO * 3.0)
            im[..., 6] = 1 - np.exp(-4.2 * im[..., 6])                              # que use toda la escala
            poner(desde + k, im)
        print("  fuego", desde, "lo que más arde:", [round(float(q[1].max()), 2) for q in lista][::4], flush=True)
    def desgarra(lista, sem, cuanto, corre):
        """Lo que el aire de la cuenta no llega a mostrar: bultos chicos con surcos, que se abren con la bola y al final la hacen hilachas."""
        X, Y, Z = _ejes(GRUESO)
        n1, n2 = (np.minimum(np.abs(nudos(GRUESO, sem + j, 1.2, *q)), 1.9) for j, q in enumerate(((4, 24), (11, 60))))
        r_ = []
        for k, (h, c) in enumerate(lista):
            q = k / (len(lista) - 1)
            a = 1 / (.55 + corre * q ** .5)                              # el dibujo del ruido crece con ella
            P = [np.mod((e * a * .5 + .5) * GRUESO - .5 - (12 * q * GRUESO / 120 if i == 1 else 0), GRUESO) for i, e in enumerate((X, Y, Z))]
            I = [p.astype(np.int32) % GRUESO for p in P]
            F = [p - np.floor(p) for p in P]
            v = []
            for n in (n1, n2):
                t = 0
                for e in range(8):
                    d = (e & 1, e >> 1 & 1, e >> 2)
                    w = 1
                    for i in range(3):
                        w = w * (F[i] if d[i] else 1 - F[i])
                    t = t + n[tuple((I[i] + d[i]) % GRUESO for i in range(3))] * w
                v.append(t)
            m = .66 * v[0] + .34 * v[1]                                  # 0 en los surcos, y alto en los bultos
            pide = cuanto * (.30 + .85 * q)
            h = np.clip(h * (1 + .5 * m) - pide * np.clip(1.05 - m, 0, 1.05) * .55, 0, None)
            c = np.clip(c * (.35 + 1.05 * m), 0, None) * (h > 1e-3)
            r_.append((h.astype(f32), c.astype(f32)))
        return r_
    fuego(16, desgarra(estallido(31, 8, 3 if BORRADOR else 6, .30, 3.0, .60, .030, -.30, .3, .55, .02), 61, .35, .5), .055)
    fuego(24, desgarra(estallido(7, 40, 2 if BORRADOR else 3, .22, 4.2, .095, .0105, -.22, .18, .95, .045), 81, .55, .75), .075)
    guardar(lados, "jing_nung_efectos_lados_propio.png")
    guardar(calor, "jing_nung_efectos_calor_propio.png")


if __name__ == "__main__":
    main()
