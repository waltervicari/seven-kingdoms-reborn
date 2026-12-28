"""Pinta la madera, los techos y el barro de las paredes: vigas, tablas, tablillas, paja y revoque.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import numpy as np

from atlas import CAPAS, FILA_TEJA, REG, RENGLON, TABLAS, borde_paja, cortes_tejado
from lienzo import G, borrosa, cuadricula, f32, material, mez, n01, rampa, rgb, ruido, suave, tam


def _veta(h, w, semi=1.0):
    """Veta a lo largo de X: relieve, tono y rajas."""
    base = ruido(h, w, 1.5, ax=16)
    Y = np.arange(h)[:, None].astype(f32)
    onda = ruido(h, w, 1.8, ax=5) * 6
    ani = np.sin((Y + onda) * .95 * semi + 2 * base)
    hilo = ruido(h, w, .7, ax=26)
    gr = suave(1.15, 1.9, ruido(h, w, 1.05, ax=24))
    return (.7 * ani + .9 * hilo + .8 * base - 4.6 * gr).astype(f32), (.5 + .12 * ani + .15 * hilo + .10 * base).astype(f32), gr


VIEJA = [(56, 48, 40), (92, 80, 67), (124, 111, 95), (152, 139, 121), (182, 170, 151)]      # roble al sol y a la lluvia


@material(1071)
def viga(L):
    _, _, w, h = REG["viga"]
    alt, t, gr = _veta(h, w)
    Y, X = np.mgrid[0:h, 0:w].astype(f32)
    for _ in range(22):
        cx, cy, r = G.uniform(0, w), G.uniform(8, h - 8), G.uniform(3.0, 6)
        q = np.hypot(((X - cx + w / 2) % w - w / 2) / 1.9, Y - cy) / r
        nud = np.exp(-q * q)
        t = t - .33 * nud + .10 * np.sin(q * 7) * np.exp(-(q / 2) ** 2)
        alt = alt + 1.8 * nud * np.cos(q * 3)
    hach = np.maximum(0, ruido(h, w, 1.5, ax=1.4) - .8)      # golpes de azuela
    alt -= hach * 2.2
    c = rampa(t + .04 * hach, [(48, 37, 28), (84, 67, 51), (116, 97, 77), (145, 126, 103), (176, 158, 133)])
    c = mez(c, c.mean(2, keepdims=True) * rgb(238, 232, 220) * 1.10, suave(-.4, 1.4, ruido(h, w, 1.7, ax=3)) * .60)
    c = mez(c, rgb(30, 24, 19), gr * .8)
    L.poner("viga", c, alt, .86 + .08 * n01(alt, .1), fuerza=.70, ao=1.1, radio=4, filo=.12, mugre=.25)


@material(1072)
def tabla(L):
    _, _, w, h = REG["tabla"]
    alt, t, gr = _veta(h, w, 1.2)
    p = h // TABLAS
    y = np.arange(h) % p
    f = np.arange(h) // p
    # cada tabla cambia de madera cada tanto: son varias, no una sola de 4 celdas
    cambio = [np.sort(G.uniform(0, w, 3)) for _ in range(TABLAS)]
    tr = np.stack([np.searchsorted(cambio[q], np.arange(w)) for q in range(TABLAS)])[f]
    ton, tib, lev = G.uniform(-.17, .15, (TABLAS, 4))[f[:, None], tr], G.random((TABLAS, 4))[f[:, None], tr], G.uniform(-1.4, 1.4, (TABLAS, 4))[f[:, None], tr]
    c = rampa(t + ton, VIEJA)
    c = mez(c, rampa(t + ton, [(44, 30, 20), (82, 58, 39), (116, 86, 60), (146, 114, 84), (174, 142, 110)]), suave(.45, .85, tib))
    c = mez(c, rgb(34, 28, 23), gr * .8)
    ch = suave(.5, 1.9, ruido(h, w, 1.5, ax=5))
    c = mez(c, c * rgb(168, 156, 136), ch * .5)
    bor = np.minimum(y, p - 1 - y).astype(f32)[:, None] + ruido(h, w, 1.4, ax=5) * .45
    k = suave(.0, 2.0, bor)
    alt = alt * k + 5 * k + lev * k
    c *= (.34 + .66 * k)[..., None]
    Y, X = np.mgrid[0:h, 0:w].astype(f32)
    for q in range(TABLAS):
        s = slice(q * p, q * p + p)
        for j in range(15):
            cx = (j + G.uniform(.42, .58)) * w / 15
            for cy in (q * p + p * .3, q * p + p * .7):
                m = suave(2.3, 1.3, np.hypot(X[s] - cx, Y[s] - cy))
                hu = suave(1.6, .2, np.abs(Y[s] - cy)) * suave(26, 0, np.abs(X[s] - cx - 12)) * .5       # el clavo chorrea óxido
                c[s] = mez(mez(c[s], rgb(66, 44, 30), hu * .6), rgb(40, 34, 31), m * .9)
                alt[s] += m * 1.4
    L.poner("tabla", c, alt, .86 + .08 * n01(alt, .1), fuerza=.70, ao=.9, radio=4, filo=.14, mugre=.25)


@material(1070)
def tejado(L):
    """Tablillas de roble, una por una: el canto de abajo grueso, grises por la lluvia, alguna partida o corrida."""
    _, _, w, h = REG["tejado"]
    a, t, gr = _veta(w, h)
    a, t, gr = a.T, t.T, gr.T
    lim = lambda q: q - np.repeat(borrosa(q, 60, True).mean(0, keepdims=True), h, 0)
    a, t = lim(a), .5 + lim(t)
    gr = gr * (a < -1.2)
    X = np.arange(w).astype(f32)
    nf = h // FILA_TEJA
    num = np.zeros((nf, w), int)
    baja, lx, an, alab = (np.zeros((nf, w), f32) for _ in range(4))
    n = 0
    for f, fila in enumerate(cortes_tejado()):
        for x0, x1, b, al in fila:
            s = (np.arange(int(round(x0)), int(round(x1)))) % w
            num[f, s], baja[f, s], alab[f, s] = n, b, al
            an[f, s] = x1 - x0
            lx[f, s] = np.arange(len(s)) + .5 - (x1 - x0) / 2
            n += 1
    baja = baja + .5 * ruido(nf, w, .5)
    Y = np.arange(h)[:, None].astype(f32) * np.ones((1, w), f32)
    f0 = (np.arange(h) // FILA_TEJA)[:, None] * np.ones((1, w), int)
    arr = (f0 - 1) % nf
    xi = np.arange(w)[None] * np.ones((h, 1), int)
    corte_arr = f0 * FILA_TEJA + baja[arr, xi]             # hasta dónde baja la hilada de arriba
    corte_pro = (f0 + 1) * FILA_TEJA + baja[f0, xi]
    f = np.where(Y < corte_arr, arr, np.where(Y >= corte_pro, (f0 + 1) % nf, f0))
    fin = np.where(Y < corte_arr, corte_arr, np.where(Y >= corte_pro, corte_pro + FILA_TEJA, corte_pro))
    s = np.clip(1 - (fin - Y) / (FILA_TEJA * 1.15), 0, 1)       # 0 arriba, 1 en el canto de abajo
    i, l, anc = num[f, xi], lx[f, xi], an[f, xi]
    yy, xx = (np.arange(h)[:, None] + G.integers(0, h, n)[i]) % h, (xi + G.integers(0, w, n)[i]) % w      # cada tablilla sale de otra tabla
    a, t, gr = a[yy, xx], t[yy, xx], gr[yy, xx]
    bor = anc / 2 - np.abs(l)
    k = suave(.1, 1.5, bor + .25 * a)
    alt = (1.5 + 7.0 * s + 1.0 * alab[f, xi] * l / 8 + .55 * a) * k
    ton, tib = G.normal(0, .13, n)[i], G.random(n)[i]
    c = rampa(t + ton + .10 * suave(.7, 1.0, s), VIEJA)
    c = mez(c, rampa(t + ton, [(50, 36, 26), (86, 64, 46), (118, 92, 68), (148, 120, 92), (176, 148, 118)]), suave(.66, .9, tib))
    c = mez(c, rgb(32, 26, 21), gr * .8)
    c *= (.30 + .70 * k)[..., None]
    c *= (1 - .52 * suave(.34, .02, s))[..., None]                # sombra bajo el canto de la de arriba
    mus = suave(.9, 2.0, ruido(h, w, 1.3, corte=.004)) * suave(.8, .25, s)
    c = mez(c, rgb(92, 96, 56), mus * .6)
    c = mez(c, rgb(160, 160, 140), suave(1.4, 2.2, ruido(h, w, 1.2, corte=.004)) * .5)
    # cuánta pintura del reino le queda a cada tablilla (sólo se usa en los techos pintados): hay nuevas, lavadas y sin nada
    q = np.clip(G.normal(.88, .15, n), .40, 1) * np.where(G.random(n) < .10, .10, 1)
    queda = q[i] - .34 * suave(.2, 1.5, ruido(h, w, 1.7, corte=.003)) - .22 * suave(.2, 1.3, a) - .30 * suave(.93, 1.0, s) - .5 * gr
    L.poner("tejado", c, alt, .88, fuerza=.70, ao=.8, radio=4, rep_y=True, filo=.14, mugre=.3)
    L.gastar("tejado", queda)


@material(1073)
def pintura(L):
    """Tablones del portón: roble lavado por el sol, con restos de cal en la veta."""
    _, _, w, h = REG["pintura"]
    a, t, gr = _veta(h, w)
    p = h // 4
    y = np.arange(h) % p
    k = suave(.0, 2.2, np.minimum(y, p - 1 - y).astype(f32)[:, None] + .3 * a)
    c = rampa(t + np.repeat(np.array([.05, -.06, .02, -.02]), p)[:, None], [(84, 76, 67), (126, 117, 105), (158, 149, 136), (184, 176, 163), (208, 201, 188)])
    cal = suave(.35, 1.0, ruido(h, w, 1.2, ax=4) + .5 * gr - .25 * a)
    c = mez(c, rgb(214, 208, 192) * (.9 + .12 * t)[..., None], cal * .55)
    c = mez(c, rgb(40, 33, 28), gr * .85)
    c *= (.40 + .60 * k)[..., None]
    L.poner("pintura", c, a + 4.5 * k, .86, fuerza=.70, ao=1.0, radio=4, filo=.10, mugre=.25)


def _veta_ancha(h, w, nudos=3, onda=5.0):
    """Una tabla ancha: la veta rodea los nudos y el sol abrió rajaduras largas. Relieve (px), tono (0 a 1), rajaduras y nudos."""
    Y, X = cuadricula(h, w)
    psi = Y + ruido(h, w, 1.9, ax=7) * onda
    aro, ojo = np.zeros((h, w), f32), np.zeros((h, w), f32)
    for _ in range(nudos):
        cx, cy, r = G.uniform(0, w), G.uniform(.1, .9) * h, G.uniform(3.5, 8.5) * (h / 64) ** .5
        dx = ((X - cx + w / 2) % w - w / 2) / G.uniform(2.0, 3.6)
        dy = Y - cy
        q2 = dx * dx + dy * dy
        psi = psi + dy * -r * r * 1.4 / (q2 + r * r) * suave(6 * r, 0, np.sqrt(q2))
        q = np.sqrt(q2) / r
        ojo = np.maximum(ojo, suave(1.15, .75, q))
        aro += np.sin(q * 9) * suave(1.5, .9, q)
    n = 2048
    lin = ruido(n, 8, .85)[:, 0] + .6 * ruido(n, 8, .3)[:, 0]                  # la veta, vista de canto
    lin = borrosa(np.repeat(lin[:, None], 8, 1), 1.0, True)[:, 0]
    k = np.clip((psi * 9 + 700 + 40 * G.random()) % n, 0, n - 1.001)
    i0 = k.astype(int)
    v = lin[i0] + (lin[(i0 + 1) % n] - lin[i0]) * (k - i0)
    hilo, fibra = ruido(h, w, .75, ax=30), ruido(h, w, .9, ax=9)
    raj = np.clip(suave(1.45, 2.1, ruido(h, w, 1.05, ax=26) + .35 * suave(0, 1, -v)), 0, 1)
    alt = 1.4 * v + .5 * hilo + .5 * fibra - 7.5 * raj + 1.2 * ojo + .5 * aro
    return alt.astype(f32), (.5 + .15 * v + .10 * hilo + .06 * fibra - .30 * ojo + .05 * aro).astype(f32), raj, ojo


@material(1081)
def tablon(L):
    """Tablas anchas de roble gris plata, como las hojas del portón de la lámina: veta, nudos, rajaduras y clavos que chorrean óxido."""
    h, w = tam("tablon")
    alt, c, queda = np.zeros((h, w), f32), np.zeros((h, w, 3), f32), np.zeros((h, w), f32)
    pal = [(74, 67, 58), (112, 104, 93), (144, 136, 124), (172, 165, 153), (198, 192, 181)]
    for k, tono in enumerate((.05, -.10, .13, -.02)):
        s = slice(k * RENGLON, (k + 1) * RENGLON)
        a, t, raj, ojo = _veta_ancha(RENGLON, w, int(G.integers(3, 7)), G.uniform(2.5, 6))
        fino, gde = ruido(RENGLON, w, .8), ruido(RENGLON, w, 1.9, ax=2.5)
        q = rampa(t + tono + .07 * gde, pal)
        q = mez(q, q.mean(2, keepdims=True) * rgb(250, 249, 246) * 1.04, suave(-.9, 1.1, gde + .3 * fino) * .75)
        q = mez(q, rgb(30, 24, 19), raj * .88)
        q = mez(q, rgb(58, 42, 30), ojo * .55)
        q = mez(q, rgb(96, 100, 68), suave(.6, 1.9, ruido(RENGLON, w, 1.7, ax=2)) * .22)
        Y, X = cuadricula(RENGLON, w)
        b = np.minimum(Y, RENGLON - 1 - Y) + ruido(RENGLON, w, 1.3, ax=3) - suave(1.6, 2.6, ruido(RENGLON, w, 1.5, ax=1.2)) * 6
        cc = suave(.6, 4.0, b)
        a = a * cc + 6 * cc
        q = q * (.24 + .76 * suave(.2, 2.6, b))[..., None] * (1 + .18 * suave(2.2, 4, b) * suave(9, 5, b))[..., None]
        for j in range(9):
            cx = (j + G.uniform(.2, .8)) * w / 9
            for cy in (15 + G.uniform(-3, 3), 49 + G.uniform(-3, 3)):
                xs = np.arange(int(cx) - 12, int(cx) + 78)
                ix = xs % w
                dx, dy = xs[None, :] - cx, Y[:, :1] - cy
                ox = np.exp(-(dy / 3.2) ** 2) * np.exp(-np.maximum(dx, 0) / 26) * (dx > -2) + np.exp(-(dx ** 2 + dy ** 2) / 40)
                q[:, ix] = mez(q[:, ix], rgb(78, 46, 28), np.clip(ox, 0, 1) * .60)
                m = suave(3.4, 2.4, np.hypot(dx, dy))
                q[:, ix] = mez(q[:, ix], rgb(70, 52, 40), m)
                a[:, ix] += m * 2.4
        alt[s], c[s] = a, q
        # si el modelo la pinta: el color del reino queda en los huecos de la veta y salta en los cantos
        queda[s] = suave(1.15, .55, .45 * ruido(RENGLON, w, 1.3, ax=3) + .30 * fino + .10 * (a - borrosa(a, 3)) + 1.1 * suave(8, 0, b) + (.0, .30, .12, .45)[k])
    L.poner("tablon", c, alt, .89, fuerza=.8, ao=.9, radio=5, filo=.12, mugre=.28)
    L.gastar("tablon", queda)


# ---------- barro ----------
@material(1074)
def revoque(L):
    _, _, w, h = REG["revoque"]
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.5), ruido(h, w, 2.1)
    pal = ruido(h, w, 1.5, ax=2.4)
    alt = 2.0 * pal + 1.0 * medio + .35 * fino
    c = rampa(.60 + .13 * gde + .08 * medio, [(168, 152, 122), (196, 183, 155), (214, 204, 180), (228, 221, 203)])
    c *= (1 + .035 * fino)[..., None]
    c = mez(c, c * rgb(196, 178, 142), suave(.1, 1.7, ruido(h, w, 1.9)) * .6)
    c = mez(c, c * rgb(164, 150, 122), suave(.5, 2.0, ruido(h, w, 1.4, ax=.35, ay=7)) * .55)      # chorreaduras
    r = np.abs(ruido(h, w, 1.5, corte=.006))
    gr = suave(.055, .0, r) * suave(.1, 1.0, ruido(h, w, 1.9, corte=.002))
    alt -= gr * 2.8
    c = mez(c, rgb(110, 94, 72), gr * .7)
    # desconchados: se ve el barro con paja y el zarzo
    z = ruido(h, w, 1.9, corte=.0045) + .10 * ruido(h, w, .9)
    pel, filo = suave(1.72, 1.86, z), suave(1.5, 1.72, z) * suave(1.86, 1.72, z)
    Y, X = np.mgrid[0:h, 0:w].astype(f32)
    vara = np.abs(np.sin(Y * math.pi / 9 + np.where((X // 15).astype(int) % 2 == 0, 0, math.pi) * .5 + .9 * medio))
    barro = mez(rgb(146, 120, 88), rgb(178, 152, 114), n01(.7 * medio + .4 * fino))
    pj = suave(1.3, 2.0, ruido(h, w, .7, ax=9))
    barro = mez(barro, rgb(190, 166, 116), pj * .6)
    hondo = suave(2.1, 2.5, z)
    barro = mez(barro, rgb(112, 88, 58) * (.62 + .45 * vara)[..., None], hondo * .7)
    c = mez(c, barro, pel)
    c = mez(c, rgb(232, 226, 208), filo * .35)
    alt = alt * (1 - pel) + pel * (-6.0 + 3.2 * vara * hondo + 1.1 * medio) + filo * 1.0
    L.poner("revoque", c, alt, .95 - .03 * n01(medio), fuerza=.75, ao=1.1, radio=6, mugre=.25)


# ---------- paja ----------
@material(1069)
def paja(L):
    """Capas de paja vieja, tallo por tallo a doble tamaño: gris donde le dio la lluvia, con puntas claras y desparejas."""
    _, _, w1, h1 = REG["paja"]
    w, h, k = w1 * 2, h1 * 2, 2

    borde = np.array([[borde_paja(f, x) for x in range(w1)] for f in range(CAPAS + 1)], f32)
    A = np.zeros((h, w), f32)
    I = np.zeros((h, w), np.int32)
    tonos = [np.zeros(1, f32)]
    base = 1
    paso = h1 / CAPAS
    for f in range(CAPAS, -1, -1):              # de abajo hacia arriba: cada capa tapa el arranque de la anterior
        ys, xs, zs, ids = [], [], [], []
        x = 0.0
        while x < w1:
            an = G.uniform(16, 34)              # un manojo
            m = int(an * 2.6)
            cx = x + an / 2
            ang, tb, alza, corta = G.normal(0, .06), G.normal(0, .11), G.uniform(-2.0, 2.0), G.normal(0, 8.5) + (G.uniform(8, 22) if G.random() < .12 else 0)
            u = G.uniform(-.5, .5, m)
            largo = paso * 1.45 + G.uniform(-8, 14, m)
            fin = borde[f, np.minimum((cx + u * an).astype(int) % w1, w1 - 1)] + corta + G.normal(0, 4.6, m) + (G.random(m) < .06) * G.uniform(4, 16, m) - 7 * np.abs(u) ** 3 * 4
            t = np.linspace(0, 1, int(paso * 1.6 * k))[None]
            a = ang + u * .14 + G.normal(0, .06, m)
            yy = fin[:, None] - largo[:, None] * (1 - t)
            xx = (cx + u * an * 1.15)[:, None] + np.sin(a)[:, None] * largo[:, None] * (t - .5) + (G.normal(0, 1.1, m))[:, None] * np.sin(t * 3.1)
            z = 5.0 * np.sqrt(np.clip(1 - 3.6 * u * u, 0, 1))[:, None] + 9.0 * t ** 1.6 + alza + G.uniform(0, 3.2, m)[:, None]
            g = G.uniform(.55, 1.25, m)[:, None]          # medio grueso del tallo, en pixeles
            for o in (-1, 0, 1):
                ys.append((yy * k).ravel()); xs.append(((xx + o * g / k) * k).ravel()); zs.append((z - .5 * abs(o)).ravel())
                ids.append(np.repeat(base + np.arange(m), t.size))
            tonos.append((tb + G.normal(0, .15, m)).astype(f32))
            base += m
            x += an * .72
        y, x_, z, i = (np.concatenate(q) for q in (ys, xs, zs, ids))
        y, x_ = np.floor(y).astype(int), np.floor(x_).astype(int) % w
        ok = (y >= 0) & (y < h)
        y, x_, z, i = y[ok], x_[ok], z[ok], i[ok]
        o = np.argsort(z, kind="stable")
        A[y[o], x_[o]] = z[o] + 30
        I[y[o], x_[o]] = i[o]
        # lo que esta capa no tapa queda con el valor de la de abajo, hundido
        A = np.where(A >= 30, A - 30, A - 7)
    j = lambda q: (q[::2, ::2] + q[1::2, ::2] + q[::2, 1::2] + q[1::2, 1::2]) / 4
    A = np.maximum(A, -9)
    t = np.concatenate(tonos)[I]
    alt, t = j(A).astype(f32), j(t).astype(f32)
    macro, veta = ruido(h1, w1, 1.8), ruido(h1, w1, 1.2, ax=.35, ay=7)
    c = rampa(.50 + t * 1.1 + .06 * macro + .07 * veta, [(70, 56, 38), (112, 94, 66), (150, 131, 97), (182, 162, 124), (212, 194, 156)])
    gris = suave(-.5, 1.4, ruido(h1, w1, 1.8))
    c = mez(c, c.mean(2, keepdims=True) * rgb(244, 240, 228) * 1.02, gris * .45)
    Y = np.arange(h1)[:, None].astype(f32)
    f = np.zeros((h1, w1), int)
    for q in range(CAPAS):
        f += Y > borde[q]
    arr = np.where(f > 0, np.take_along_axis(np.concatenate([np.zeros((1, w1)), borde]), f, 0), -40)
    pos = (Y - arr) / paso                      # 0 = debajo del borde de la capa de arriba
    c *= (1 - .17 * suave(.30, .0, pos) + .10 * suave(.70, 1.0, pos))[..., None]
    L.poner("paja", c, alt, .95, fuerza=.62, ao=.70, radio=5, filo=.12, mugre=.32)


@material(1084)
def corte(L):
    """El canto grueso de la paja: tallos cortados, vistos de punta, apretados en camadas. Arriba, el borde de afuera, lavado por el sol."""
    h, w = tam("corte")
    A, T = np.full((h, w), -3, f32), np.zeros((h, w), f32)
    cam = 6 * np.sin(np.arange(w) / w * 2 * math.pi * 5) + 4 * ruido(4, w, 1.4)[0]
    for _ in range(12500):
        x, y, r = G.uniform(0, w), G.uniform(-2, h + 2), G.uniform(1.1, 2.3)
        a, e = G.normal(1.57, .35), G.uniform(1.2, 4.0)                    # tallos cortados al sesgo, que bajan: óvalos parados
        xs, ys = np.arange(int(x - 9), int(x + 10)), np.arange(max(0, int(y - 9)), min(h, int(y + 10)))
        if not len(ys):
            continue
        X, Y = np.meshgrid(xs, ys)
        u, v = (X - x) * math.cos(a) + (Y - y) * math.sin(a), (Y - y) * math.cos(a) - (X - x) * math.sin(a)
        q = np.hypot(u / e, v) / r
        z = G.uniform(0, 5) + 1.5 * np.sin((y + cam[int(x) % w]) * 2 * math.pi / 34) - 1.4 * suave(.55, .15, q)      # hueco al medio
        loc = np.ix_(ys, xs % w)
        m = (q < 1) & (z > A[loc])
        A[loc] = np.where(m, z, A[loc])
        T[loc] = np.where(m, G.normal(0, .13) + .08 * suave(.5, .9, q), T[loc])
    medio, v = ruido(h, w, 1.5, ax=2), np.arange(h)[:, None] / h
    c = rampa(.48 + T + .022 * A + .06 * medio - .12 * v, [(62, 50, 34), (100, 84, 59), (134, 116, 84), (164, 145, 109), (190, 172, 136)])
    L.poner("corte", c, A, .95, fuerza=.6, ao=.9, radio=4, filo=.10, mugre=.30)
