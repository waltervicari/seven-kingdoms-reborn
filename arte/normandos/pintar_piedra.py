"""Pinta la piedra y lo del suelo: mampostería, sillar, roca de los bloques grandes, ladrillo, tierra con pasto.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import numpy as np

from atlas import REG
from lienzo import G, borrosa, cuadricula, f32, material, mez, n01, rampa, rgb, ruido, suave, tam


def _teselar(h, w, P, peso, e, ven=120):
    """Diagrama de potencias que se repite a lo ancho: a qué piedra pertenece cada pixel, cuánto falta para su borde y dónde está su centro."""
    Y, X = np.mgrid[0:h, 0:w].astype(f32)
    X, Y = X + ruido(h, w, 1.8) * 2.6, Y + ruido(h, w, 1.8) * 2.0
    todos = np.concatenate([P + (a * w, b * h * e) for a in (-1, 0, 1) for b in (-1, 0, 1)])
    ids = np.tile(np.arange(len(P)), 9)
    ok = (todos[:, 0] > -ven) & (todos[:, 0] < w + ven) & (todos[:, 1] > -ven) & (todos[:, 1] < h * e + ven)
    todos, ids = todos[ok], ids[ok]
    pw = peso[ids]
    F = np.full((h, w), 1e9, f32)
    I = np.zeros((h, w), int)

    def caja(a, b):
        return slice(int(max(0, (b - ven) / e)), int(min(h, (b + ven) / e) + 1)), slice(int(max(0, a - ven)), int(min(w, a + ven) + 1))
    for k, (a, b) in enumerate(todos):
        s = caja(a, b)
        q = (X[s] - a) ** 2 + (Y[s] * e - b) ** 2 - pw[k]
        m = q < F[s]
        F[s] = np.where(m, q, F[s])
        I[s] = np.where(m, k, I[s])
    inv = np.zeros((h, w), f32)       # suma suave de bordes: redondea las esquinas
    p1 = todos[I]
    for k, (a, b) in enumerate(todos):
        s = caja(a, b)
        o = I[s] != k
        d12 = np.hypot(p1[s][..., 0] - a, p1[s][..., 1] - b) + 1e-3
        q = ((X[s] - a) ** 2 + (Y[s] * e - b) ** 2 - pw[k] - F[s]) / (2 * d12)
        inv[s] += np.where(o, np.exp(-np.clip(q, 0, 60) / 2.6), 0)
    d = -2.6 * np.log(inv + 1e-9)
    return ids[I], np.minimum(d, 40), X - p1[..., 0], Y - p1[..., 1] / e


def _tallar(d, i, n, lx, ly, radio, medio, fino, alto=(4.5, 8.0), incl=.07, facetas=3, lejos=(.25, 1.1)):
    """Relieve de cada piedra: cara inclinada, dos o tres golpes planos, canto redondeado y grano."""
    H = G.uniform(*alto, n)[i]
    cara = H + G.normal(0, incl, n)[i] * lx + G.normal(0, incl, n)[i] * ly
    for _ in range(facetas):
        a, t, p = G.uniform(0, 6.28, n)[i], G.uniform(*lejos, n)[i] * radio, G.uniform(.18, .55, n)[i]
        cara = np.minimum(cara, H + p * (t - np.cos(a) * lx - np.sin(a) * ly))
    canto = 2.7 * np.sqrt(np.clip(d + .3 * medio, 0, None))
    return np.minimum(cara, canto) + .55 * medio + .30 * fino


@material(1066)
def mampo(L):
    _, _, w, h = REG["mampo"]
    e = 1.45      # las piedras son más anchas que altas
    nx, ny = 108, 15
    gx, gy = np.meshgrid(np.arange(nx), np.arange(ny))
    px = (gx + .5 * (gy % 2) + .5 + G.uniform(-.32, .32, gx.shape)) * w / nx
    py = (gy + .5 + G.uniform(-.24, .24, gy.shape)) * h / ny
    P = np.stack([px.ravel(), py.ravel() * e], 1)
    n = len(P)
    peso = np.where(G.random(n) < .16, G.uniform(380, 760, n), np.where(G.random(n) < .22, -G.uniform(120, 260, n), G.uniform(-80, 160, n)))
    i, d, lx, ly = _teselar(h, w, P, peso, e)
    fino, medio, gde = ruido(h, w, .9), ruido(h, w, 1.5), ruido(h, w, 2.0)
    d = d - 1.0 - np.maximum(0, medio - .7) * 1.7
    alt = _tallar(d, i, n, lx, ly, 15, medio, fino)
    grieta = suave(.055, .0, np.abs(ruido(h, w, 1.35, corte=.008))) * suave(.6, 1.5, ruido(h, w, 1.6))
    alt -= grieta * 2.2 * (d > 1)
    mort = 1.5 + 1.1 * gde + .7 * medio + .5 * fino         # la junta está comida en unas partes y al ras en otras
    piedra = suave(-.6, .9, alt - mort)
    al = np.maximum(alt, mort)
    pal = np.array([(118, 110, 98), (130, 116, 97), (102, 94, 83), (148, 136, 115), (122, 102, 83), (92, 88, 82), (164, 152, 130)], f32) / 255
    cual = G.choice(len(pal), n, p=[.25, .21, .17, .12, .10, .10, .05])
    c = pal[cual][i] * G.uniform(.84, 1.18, n)[i][..., None]
    c = mez(c, c * rgb(255, 232, 206) * 1.05, suave(.3, 1.6, ruido(h, w, 1.6)) * .5)
    c *= (1 + .10 * medio + .07 * fino)[..., None]
    est = np.sin((ly + .25 * lx * G.normal(0, 1, n)[i]) * 1.1 + 2 * medio) * (G.random(n) < .3)[i]
    c *= (1 + .05 * est)[..., None]
    liq = suave(1.15, 1.9, ruido(h, w, 1.25))
    c = mez(c, rgb(170, 168, 142), liq * .55)
    ama = suave(1.9, 2.5, ruido(h, w, 1.25))
    c = mez(c, rgb(178, 146, 66), ama * .6)
    cm = mez(rgb(142, 128, 106), rgb(112, 100, 82), n01(fino))
    cm = mez(cm, rgb(84, 88, 54), suave(.4, 1.5, ruido(h, w, 1.8)) * .75)          # musgo en la junta
    c = mez(cm, c, piedra)
    L.poner("mampo", c, al, .88 + .06 * (1 - piedra) - .05 * n01(medio), fuerza=.85, ao=.85, radio=6, filo=.24, mugre=.42)


def _hiladas(h, w, filas, amin, amax, jun, radio, warp):
    """Sillares en hiladas trabadas: distancia al borde, número de piedra y posición dentro de ella."""
    alt = G.uniform(.80, 1.22, filas)
    cy = np.concatenate([[0], np.cumsum(alt / alt.sum() * h)])
    Y, X = np.mgrid[0:h, 0:w].astype(f32)
    X, Y = (X + ruido(h, w, 1.8) * warp) % w, (Y + ruido(h, w, 1.8) * warp * .8) % h
    fila = np.clip(np.searchsorted(cy, Y, side="right") - 1, 0, filas - 1)
    d, lx, ly = np.zeros((h, w), f32), np.zeros((h, w), f32), np.zeros((h, w), f32)
    idp = np.zeros((h, w), int)
    base, prev = 0, None
    for f in range(filas):
        q = [0.0]
        while q[-1] < w - amin * .6:
            q.append(q[-1] + G.uniform(amin, amax))
        q = np.array(q) * w / q[-1]
        if prev is not None:                    # que ninguna junta caiga sobre la de abajo
            for k in range(1, len(q) - 1):
                c = prev[np.argmin(np.abs(prev - q[k]))]
                if abs(c - q[k]) < 7:
                    q[k] = c + (8 if q[k] >= c else -8)
        prev = q
        m = fila == f
        xx = X[m]
        k = np.clip(np.searchsorted(q, xx, side="right") - 1, 0, len(q) - 2)
        mx, my = (q[k] + q[k + 1]) / 2, (cy[f] + cy[f + 1]) / 2
        dx = np.abs(xx - mx) - ((q[k + 1] - q[k]) / 2 - jun) + radio
        dy = np.abs(Y[m] - my) - ((cy[f + 1] - cy[f]) / 2 - jun) + radio
        d[m] = -(np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) + np.minimum(np.maximum(dx, dy), 0) - radio)
        idp[m] = base + k
        lx[m], ly[m] = xx - mx, Y[m] - my
        base += len(q)
    return d, idp, lx, ly, base


@material(1067)
def sillar(L):
    """La piedra clara del torreón: hiladas de altos muy distintos, piedras partidas en dos y comidas por la lluvia, juntas casi al ras y del mismo
    color, y encima lo que queda de un encalado viejo, que tapa las juntas a manchones. Nada de rayas parejas: eso la hacía parecer empapelada."""
    _, _, w, h = REG["sillar"]
    d, i, lx, ly, n = _hiladas(h, w, 11, 26, 88, .2, 4.0, 3.2)
    fino, medio, gde = ruido(h, w, .9), ruido(h, w, 1.5), ruido(h, w, 2.0)
    parte, medida = (G.random(n) < .22)[i], G.uniform(-5, 5, n)[i]       # las que son dos piedras finas, una sobre otra
    d = np.where(parte, np.minimum(d, np.abs(ly - medida - 1.5 * medio) - .4), d)
    i = i + n * (parte & (ly > medida))
    n = 2 * n
    d = d - np.maximum(0, medio - .5) * 3.4 - np.abs(fino) * .4          # cantos mordidos
    comida = (G.random(n) < .16)[i]                                       # la piedra blanda se deshace antes
    alt = _tallar(d, i, n, lx, ly, 19, medio, fino, (4.6, 6.6), .035, 2, (.85, 1.6)) - comida * (1.5 + .9 * medio)
    pic = np.maximum(0, ruido(h, w, .5) - 1.6) * 1.5
    alt -= pic
    mort = 1.9 + .7 * gde + .6 * medio + .4 * fino                        # la junta, comida en unas partes y al ras en otras
    piedra = suave(-.5, 1.2, alt - mort)
    al = np.maximum(alt, mort)
    c = rampa(G.random(n)[i], [(166, 157, 137), (180, 171, 150), (190, 181, 160), (199, 191, 171), (208, 201, 183)])
    c = mez(c, c * rgb(248, 226, 192), (G.random(n) < .14)[i] * .4)
    c = mez(c, c.mean(2, keepdims=True) * rgb(240, 237, 228) * .95, (G.random(n) < .22)[i] * .6)
    c = mez(c, c * .84, comida * .8)
    c *= (1 + .085 * medio + .05 * fino - .05 * pic)[..., None]
    liq = suave(1.35, 2.1, ruido(h, w, 1.25))
    c = mez(c, rgb(176, 172, 140), liq * .5 * piedra)
    cm = mez(rgb(182, 172, 151), rgb(156, 145, 125), n01(fino))
    cm = mez(cm, rgb(104, 104, 76), suave(.9, 1.9, ruido(h, w, 1.8)) * .5)
    c = mez(cm, c, piedra)
    # el encalado: una capa fina, ondulada, que se fue cayendo
    q = ruido(h, w, 1.9, corte=.0034) + .22 * medio + .05 * fino - .10 * (al - 4) - .42
    cal = suave(.06, .30, q)
    raja = suave(.05, .0, np.abs(ruido(h, w, 1.5, corte=.007))) * suave(-.2, .9, ruido(h, w, 1.7))     # y rajado
    capa = 4.9 + .75 * medio + .8 * gde + .18 * fino - 1.6 * raja
    cc = rampa(.58 + .17 * gde + .12 * medio + .05 * fino, [(158, 148, 127), (190, 181, 160), (211, 204, 186), (226, 221, 207)])
    cc = mez(cc, cc * rgb(176, 158, 128), np.clip(raja * .7, 0, 1))
    c = mez(c, c * .80, suave(-.10, .06, q) * (1 - cal) * .7)               # el filo de la capa hace sombra
    c, al = mez(c, cc, cal), al + (np.maximum(capa, al) - al) * cal
    costra = suave(.4, 1.8, ruido(h, w, 1.5, ax=.7, ay=2.6))                # costra oscura que baja con la lluvia
    c = mez(c, c * rgb(168, 160, 143), costra * .5)
    L.poner("sillar", c, al, .87 + .05 * n01(medio), fuerza=.72, ao=.36, radio=6, rep_y=True, filo=.12, mugre=.14)


@material(1068)
def piedra(L):
    _, _, w, h = REG["piedra"]
    fino, medio, gde = ruido(h, w, .9), ruido(h, w, 1.5), ruido(h, w, 1.9)
    pic = np.maximum(0, ruido(h, w, .5) - 1.4)
    ves = np.maximum(0, ruido(h, w, 1.3) - 1.3)
    alt = 1.6 * medio + .45 * fino - .8 * pic - 1.8 * ves
    c = rampa(.5 + .18 * gde + .15 * medio + .08 * fino, [(134, 124, 104), (160, 148, 124), (180, 168, 142), (200, 189, 164)])
    c = mez(c, c * rgb(170, 158, 134), np.clip(pic * .3 + ves * .7, 0, 1))
    c = mez(c, rgb(174, 170, 140), suave(1.3, 2.1, ruido(h, w, 1.3)) * .5)
    L.poner("piedra", c, alt, .86 + .05 * n01(medio), fuerza=.75, ao=1.2, radio=4, filo=.15, mugre=.3)


def facetas(h, w, paso, caida=.7, tilt=.30, ven=3.4):
    """Roca partida: planos inclinados al azar, cada uno dueño de su parche; se cortan en aristas vivas."""
    Y, X = cuadricula(h, w)
    X = X + ruido(h, w, 1.7) * paso * .10
    Y = Y + ruido(h, w, 1.7) * paso * .10
    A = np.full((h, w), -1e9, f32)
    nx, ny = max(1, round(w / paso)), max(1, round(h / paso)) + 2
    for j in range(-1, ny):
        for i in range(nx):
            cx, cy = (i + G.uniform(0, 1)) * w / nx, (j + G.uniform(0, 1)) * paso
            gx, gy, c = *np.clip(G.normal(0, tilt, 2), -1.8 * tilt, 1.8 * tilt), G.uniform(-.2, .2) * paso
            y0, y1 = int(max(0, cy - paso * ven)), int(min(h, cy + paso * ven))
            if y1 <= y0:
                continue
            xs = np.arange(int(cx - paso * ven), int(cx + paso * ven))
            ix = xs % w
            dx = X[y0:y1][:, ix] - ix[None, :] + xs[None, :] - cx
            dy = Y[y0:y1][:, ix] - cy
            r = np.hypot(dx, dy)
            q = c + gx * dx + gy * dy - caida * .34 * r * r / paso
            v = A[y0:y1][:, ix]
            A[np.ix_(range(y0, y1), ix)] = np.maximum(v, q)
    A = np.maximum(A, -paso)
    return borrosa(A - A.mean(), .8)


@material(1080)
def roca(L):
    """La piel de los bloques grandes: roca partida, picada, con liquen. Gris neutro a propósito: el pardo, el gris azulado o la
    caliza los pone el tono de cada piedra, así una sola franja sirve para el muro del fuerte y para los edificios grises."""
    h, w = tam("roca")
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.4), ruido(h, w, 1.9)
    f = facetas(h, w, 52, .7, .22) + .45 * facetas(h, w, 21, .7, .28)
    gri = suave(.055, .0, np.abs(ruido(h, w, 1.5, corte=.008))) * suave(.4, 1.3, ruido(h, w, 1.8))
    pic = np.maximum(0, ruido(h, w, .45) - 1.5)
    alt = .62 * f + 1.7 * medio + .30 * fino - .7 * pic - 4.5 * gri
    c = rampa(.50 + .10 * gde + .11 * medio + .08 * fino + .013 * f, [(82, 80, 76), (116, 113, 107), (145, 141, 134), (172, 168, 159), (198, 194, 184)])
    c = mez(c, c * rgb(255, 226, 190) * 1.04, suave(.7, 1.9, ruido(h, w, 1.6)) * .45)
    c = mez(c, rampa(n01(fino), [(160, 160, 138), (198, 196, 172)]), suave(1.35, 1.9, ruido(h, w, 1.15)) * suave(-1, 1, medio) * .5)
    c = mez(c, rgb(46, 42, 37), np.clip(gri * .8 + pic * .09, 0, 1))
    L.poner("roca", c, alt, .89 + .05 * n01(medio), fuerza=.85, ao=1.0, radio=6, filo=.16, mugre=.24)


@material(1082)
def ladrillo(L):
    """Ladrillo fino cocido con leña, con mucha mezcla: hornos y bocas de chimenea. El hollín baja desde el borde de arriba."""
    h, w = tam("ladrillo")
    d, i, lx, ly, n = _hiladas(h, w, 14, 40, 62, 1.6, 2.2, 1.6)
    fino, medio, gde = ruido(h, w, .9), ruido(h, w, 1.5), ruido(h, w, 2.0)
    d = d - np.maximum(0, medio - .7) * 2.2
    alt = _tallar(d, i, n, lx, ly, 17, medio, fino, (4.0, 5.6), .02, 1, (.8, 1.5))
    mort = 1.9 + .7 * gde + .5 * medio + .4 * fino
    barro = suave(-.5, .8, alt - mort)
    c = rampa(G.random(n)[i], [(104, 62, 44), (128, 78, 54), (146, 92, 64), (160, 108, 78), (120, 84, 68)])
    c = mez(c, c * .55, (G.random(n) < .12)[i] * .8)                       # los que quedaron más cerca del fuego
    c = c * (1 + .09 * medio + .06 * fino)[..., None]
    c = mez(mez(rgb(150, 138, 118), rgb(118, 106, 88), n01(fino)), c, barro)
    v = np.arange(h)[:, None] / h
    c = c * (1 - .86 * suave(.62, .06, v + .10 * gde + .05 * medio + .04 * fino))[..., None]
    L.poner("ladrillo", c, np.maximum(alt, mort), .90, fuerza=.85, ao=.8, radio=5, filo=.16, mugre=.32)


# ---------- tierra y pasto ----------
def _matas(h, w, alt, c, cuantas, largo, colores, rumbo=(1.57, .8), rep_y=False):
    """Briznas sueltas dibujadas una sobre otra; suman relieve."""
    pal = np.array(colores, f32) / 255
    for _ in range(cuantas):
        cx, cy, a, l = G.uniform(0, w), G.uniform(0, h), G.normal(*rumbo), G.uniform(*largo)
        t = np.arange(0, l, .6)
        x = (cx + t * math.cos(a) + .012 * t * t * math.cos(a + 1.5)).astype(int) % w
        y = (cy + t * math.sin(a)).astype(int)
        ok = (y >= 0) & (y < h) if not rep_y else np.ones(len(y), bool)
        y = y % h
        k = pal[G.integers(len(pal))] * G.uniform(.75, 1.2)
        c[y[ok], x[ok]] = (k * (.55 + .55 * (t / l))[:, None])[ok]
        alt[y[ok], x[ok]] += (1.0 + 2.2 * t / l)[ok]


@material(1075)
def cesped(L):
    """Tierra con pasto seco y ralo, para el talud y la mota."""
    _, _, w, h = REG["cesped"]
    fino, medio, gde = ruido(h, w, .9), ruido(h, w, 1.5), ruido(h, w, 1.9)
    alt = 2.6 * medio + .8 * fino + 2 * gde
    c = rampa(.5 + .15 * gde + .12 * medio + .07 * fino, [(66, 52, 34), (92, 74, 49), (114, 95, 64), (140, 120, 84)])
    m = suave(-.5, .9, gde + .3 * medio)
    c = mez(c, rgb(98, 98, 48) * (1 + .14 * fino)[..., None], m * .65)
    _matas(h, w, alt, c, 5200, (5, 15), [(118, 118, 58), (138, 130, 70), (164, 148, 88), (92, 102, 44), (178, 160, 104), (108, 112, 52)])
    L.poner("cesped", c, alt, .96, fuerza=.60, ao=.7, radio=5, mugre=.3)
