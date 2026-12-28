"""Mapa propio de cada edificio: una textura chica, en la segunda UV, con lo que en un edificio de verdad no se repite.

Color = por cuánto se multiplica el material (0,5 en lineal = igual): humedad y musgo al pie, chorreaduras, hollín, remiendos,
paja mojada en el alero. Alfa = oclusión, calculada con rayos contra el edificio entero.
La versión de cerca y la de lejos van en la misma textura, con el mismo material: la de lejos, a la mitad de tamaño.
Uso: poner([(mallas de cerca, 1), (mallas de lejos, .5)], nombre, (ancho, alto), sem) después de hornear() cada malla; deja las UV2
puestas y el PNG en .sk/normandos. El grano fino no está acá: el sombreador mete la mugre en los huecos del relieve del atlas.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import numpy as np
import lienzo as tx
from atlas import CLASE, REG, de_quien
from malla import BORRADOR, oclusion

f32 = np.float32
NEUTRO = 16         # esquina de arriba a la izquierda: todo lo que no tiene lugar propio lee ahí
MARGEN = 3
PASO = 6 if BORRADOR else 3     # un punto de oclusión cada tantos pixeles
_G = np.random.default_rng(7)
_RED = _G.random((64, 64, 64)).astype(f32)


def r3(p, esc, sem=0.0):
    """Ruido suave de -1 a 1 en el espacio, siempre igual para el mismo punto. p: (..., 3)."""
    q = p.astype(f32) * f32(esc) + np.array([sem * 7.31, sem * 3.77, sem * 5.13], f32)
    b = np.floor(q)
    t = q - b
    t = t * t * (3 - 2 * t)
    i = b.astype(np.int32)
    x0, y0, z0 = (i[..., 0] & 63) << 12, (i[..., 1] & 63) << 6, i[..., 2] & 63
    x1, y1, z1 = ((i[..., 0] + 1) & 63) << 12, ((i[..., 1] + 1) & 63) << 6, (i[..., 2] + 1) & 63
    tx_, ty, tz = t[..., 0], t[..., 1], t[..., 2]
    R = _RED.ravel()

    def linea(a, b_):
        c = R[a + b_ + z0]
        return c + (R[a + b_ + z1] - c) * tz
    a = linea(x0, y0)
    a = a + (linea(x0, y1) - a) * ty
    c = linea(x1, y0)
    c = c + (linea(x1, y1) - c) * ty
    return (a + (c - a) * tx_) * 2 - 1


def fbm(p, esc, sem=0.0, oct=4):
    s, a = 0, 1.0
    for k in range(oct):
        s, a, esc = s + a * r3(p, esc, sem + k * 1.7), a * .55, esc * 2.03
    return s / 1.6


# ---------- acomodar ----------
def _estantes(rects, N, alto_total, esc):
    """Acomoda rectángulos (ancho, alto en celdas) en estantes. Devuelve lugares o None si no entran."""
    orden = sorted(range(len(rects)), key=lambda i: -min(rects[i]))
    lug = [None] * len(rects)
    x, y, alto = NEUTRO + MARGEN, 0, 0
    y = 0
    primera = True
    for i in orden:
        w, h = rects[i]
        gira = h > w
        a, b = (h, w) if gira else (w, h)
        a, b = int(math.ceil(a * esc)) + 2 * MARGEN + 1, int(math.ceil(b * esc)) + 2 * MARGEN + 1
        if a > N:
            return None
        if x + a > N:
            y += max(alto, NEUTRO if primera else 0)
            x, alto, primera = 0, 0, False
        if y + b > alto_total:
            return None
        lug[i] = (x, y, gira)
        x += a
        alto = max(alto, b)
    return lug


def acomodar(rects, N, alto):
    a, b = 8.0, 900.0
    for _ in range(22):
        m = (a + b) / 2
        if _estantes(rects, N, alto, m):
            a = m
        else:
            b = m
    return _estantes(rects, N, alto, a), a


# ---------- pintar ----------
def _franja(uv):
    u, v, ancho, alto = de_quien(uv)
    x, y, suya = u * ancho, (1 - v) * alto, v != uv[1]
    for k, (a, b, w, h) in REG.items():
        if (k in CLASE) == suya and a <= x % ancho < a + w and b <= y < b + h:
            return k
    return "piedra"


def poner(grupos, nombre, tam, sem=0.0, rayos=30, norte=.6, piso=True):
    """grupos = [(mallas, escala)]: las de un grupo están en su lugar y se hacen sombra entre ellas; las de otro grupo, no las ven."""
    paneles = [(m, p, g) for g, (mallas, _) in enumerate(grupos) for m in mallas for p in m.paneles]
    escalas = [e for _, e in grupos]
    W, H = tam
    lug, esc = acomodar([(p[2] * escalas[g], p[3] * escalas[g]) for _, p, g in paneles], W, H)
    pos, nor = np.zeros((H, W, 3), f32), np.zeros((H, W, 3), f32)
    cual = np.full((H, W), -1, int)
    for mallas, _ in grupos:
        for m in mallas:
            m.UV2 = [((NEUTRO / 2) / W, 1 - (NEUTRO / 2) / H)] * len(m.P)
    for k, ((m, (ts, q, w, h), g), (x0, y0, gira)) in enumerate(zip(paneles, lug)):
        e = esc * escalas[g]
        px = {i: ((b if gira else a) * e + x0 + MARGEN + .5, (a if gira else b) * e + y0 + MARGEN + .5) for i, (a, b) in q.items()}
        for i, (x, y) in px.items():
            m.UV2[i] = (x / W, 1 - y / H)
        for a, b, c in ts:
            (ax, ay), (bx, by), (cx, cy) = px[a], px[b], px[c]
            det = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
            if abs(det) < 1e-6:
                continue
            i0, i1 = max(0, int(min(ay, by, cy) - 1.5)), min(H, int(max(ay, by, cy) + 2.5))
            j0, j1 = max(0, int(min(ax, bx, cx) - 1.5)), min(W, int(max(ax, bx, cx) + 2.5))
            Y, X = np.mgrid[i0:i1, j0:j1].astype(f32) + .5
            u = ((X - ax) * (cy - ay) - (cx - ax) * (Y - ay)) / det
            v = ((bx - ax) * (Y - ay) - (X - ax) * (by - ay)) / det
            tol = 1.3 / math.sqrt(abs(det)) + 1e-4
            d = (u >= -tol) & (v >= -tol) & (u + v <= 1 + tol)
            firme = (u >= 0) & (v >= 0) & (u + v <= 1)
            z = (slice(i0, i1), slice(j0, j1))
            d = d & ((cual[z] < 0) | firme)
            if not d.any():
                continue
            u, v = u[..., None], v[..., None]
            pos[z] = np.where(d[..., None], np.array(m.P[a]) * (1 - u - v) + np.array(m.P[b]) * u + np.array(m.P[c]) * v, pos[z])
            nor[z] = np.where(d[..., None], np.array(m.N[a]) * (1 - u - v) + np.array(m.N[b]) * u + np.array(m.N[c]) * v, nor[z])
            cual[z] = np.where(d, k, cual[z])
    hay = cual >= 0
    nor /= np.maximum(1e-6, np.linalg.norm(nor, axis=2, keepdims=True))
    grupo = np.array([g for _, _, g in paneles])
    # oclusión: es suave, alcanza con un punto cada tantos píxeles
    q = PASO
    MH, MW = H // q, W // q
    bloque = hay[:MH * q, :MW * q].reshape(MH, q, MW, q).transpose(0, 2, 1, 3).reshape(MH, MW, q * q)
    ij = np.nonzero(bloque.any(2))
    cual_px = bloque[ij].argmax(1)
    y, x = ij[0] * q + cual_px // q, ij[1] * q + cual_px % q
    del_punto = grupo[cual[y, x]]
    ao2, hay2 = np.zeros((MH, MW), f32), np.zeros((MH, MW), f32)
    for g, (mallas, _) in enumerate(grupos):
        P, T = [], []
        for m in mallas:
            b = len(P)
            P += [tuple(p) for p in m.P]
            T += [(i + b, j + b, k + b) for i, j, k in m.T]
        s = del_punto == g
        ao2[ij[0][s], ij[1][s]] = oclusion(P, T, pos[y[s], x[s]] + nor[y[s], x[s]] * .006, nor[y[s], x[s]], rayos, .9, piso, .5)
    hay2[ij] = 1
    num, den = tx.borrosa(ao2, .8), tx.borrosa(hay2, .8)
    ao2 = np.where(den > .05, num / np.maximum(den, .05), 1)

    def grande(n, M):               # de vuelta a la resolución del mapa, interpolando
        e = np.clip((np.arange(n) + .5) / q - .5, 0, M - 1.001)
        return e.astype(int), (e % 1).astype(f32)
    (i0, ti), (j0, tj) = grande(H, MH), grande(W, MW)
    fila = ao2[i0] * (1 - ti)[:, None] + ao2[i0 + 1] * ti[:, None]
    ao = np.clip((fila[:, j0] * (1 - tj) + fila[:, j0 + 1] * tj) * 1.10, .08, 1)
    # a qué material pertenece cada punto, y hasta dónde llega hacia arriba el paño
    reg = [_franja(m.UV[p[0][0][0]]) for m, p, _ in paneles]
    techo = np.array([max(m.P[i].z for t in p[0] for i in t) for m, p, _ in paneles], f32)
    pos, nor, cual, ao_ = pos[hay], nor[hay], cual[hay], ao[hay]      # de acá en más, sólo los puntos ocupados, en fila
    es = lambda clase, *r: np.isin(cual, [k for k, q in enumerate(reg) if q in r or CLASE.get(q) == clase])
    todo = np.ones(len(cual), bool)
    col = np.ones((len(cual), 3), f32)
    X, Y, Z = pos[..., 0], pos[..., 1], pos[..., 2]
    suave = tx.suave

    def por(c, w, donde):
        """Multiplica por el color c donde w (0 a 1)."""
        nonlocal col
        w = np.clip(w * donde, 0, 1)[..., None]
        col = col * (1 + (np.array(c, f32) - 1) * w)
    grande, medio, fino = fbm(pos, 1.3, sem), fbm(pos, 4.1, sem + 2), fbm(pos, 15.0, sem + 4)
    por((1.24, 1.20, 1.14), suave(.1, .9, grande + .4 * medio), todo)
    por((.74, .73, .72), suave(.1, .9, -grande + .4 * medio), todo)
    # largo del paño en horizontal: el eje en que corre la pared
    hx, hy = -nor[..., 1], nor[..., 0]
    hl = np.maximum(1e-3, np.hypot(hx, hy))
    a_lo_largo = (X * hx + Y * hy) / hl
    veta = lambda e, ez, k: r3(np.stack([a_lo_largo * e, Z * ez, np.zeros_like(Z) + k + cual * .37], -1).astype(f32), 1.0, sem + k)
    pared = np.clip(1.4 - 1.6 * np.abs(nor[..., 2]), 0, 1)
    sobre = techo[np.maximum(cual, 0)] - Z            # cuánto falta para el borde de arriba
    alnorte = suave(-.1, .8, nor[..., 1] + .35 * medio)
    piedra, revoque, madera = es("piedra", "mampo", "sillar", "piedra", "roca", "ladrillo"), es("revoque", "revoque"), es("madera", "tabla", "viga", "pintura", "tablon")
    paja, pasto, teja = es("paja", "paja", "corte"), es("tierra", "cesped", "tierra"), es("teja", "tejado")
    chorro = suave(.05, .75, .62 * veta(19, 1.1, 1) + .5 * veta(46, 1.8, 3)) * pared
    por((.52, .50, .44), chorro * suave(.95, .05, sobre + .25 * medio) * .85, piedra)
    por((.66, .62, .52), chorro * suave(.5, .0, sobre + .15 * medio) * .9, revoque)
    por((.62, .60, .56), chorro * suave(1.2, .0, sobre) * .7, madera)
    por((1.22, 1.20, 1.16), suave(.25, .8, -.6 * veta(23, .9, 7) + .3 * fino) * .5, piedra | madera)
    # humedad y musgo que suben del suelo
    alt = Z + .10 * medio + .05 * fino
    por((.58, .60, .44), suave(.42, .02, alt), piedra)
    por((.60, .80, .34), suave(.30, .0, alt) * suave(-.3, .5, medio + .6 * fino + .5 * alnorte), piedra)
    por((.54, .44, .31), suave(.24, .03, alt) * .95, revoque)
    por((.50, .47, .40), suave(.30, .0, alt), madera)
    por((.66, .84, .40), suave(.15, .8, medio + .7 * fino + .8 * alnorte - .35) * .6, piedra)
    # musgo en lo que mira al cielo
    arriba = suave(.55, .9, nor[..., 2])
    por((.52, .70, .30), arriba * suave(-.1, .5, medio + .6 * fino) * .8, piedra)
    # techos
    por((.60, .56, .50), suave(.10, .9, fbm(pos, 2.3, sem + 9)) * .9, paja)
    por((1.26, 1.24, 1.18), suave(.15, .9, -fbm(pos, 2.3, sem + 9)) * .8, paja)
    baja_ = np.stack([a_lo_largo * 7.5, Z * 1.1, np.floor(np.arctan2(nor[..., 1], nor[..., 0]) * 2) * 3.1], -1).astype(f32)
    por((.58, .54, .47), suave(.10, .80, r3(baja_, 1.0, sem + 31) + .30 * fino) * .85, paja)        # por donde baja el agua
    por((1.30, 1.24, 1.10), suave(.15, .85, r3(baja_, 1.7, sem + 33) + .25 * fino) * .55, paja)
    verde = suave(.18, .62, fbm(pos, 3.1, sem + 11) + .42 * fino + norte * .35 * alnorte)
    por((.60, .84, .36), verde * .95, paja)
    # tablillas: musgo que baja en lenguas, agua negra bajo la cumbrera y en el alero
    lengua = r3(np.stack([a_lo_largo * 11, sobre * 1.6, cual * .37], -1).astype(f32), 1.0, sem + 21)
    por((.42, .58, .24), suave(.10, .62, fbm(pos, 3.0, sem + 13) + .35 * fino + .35 * lengua) * .85, teja)
    por((.52, .49, .46), suave(.05, .8, lengua + .5 * grande) * .75, teja)
    por((.55, .53, .50), suave(.10, .0, sobre + .05 * medio) * .7, teja)
    por((1.28, 1.24, 1.18), suave(.25, .9, -lengua + .3 * fino) * .6, teja)
    por((1.35, 1.12, .70), suave(.1, .8, fbm(pos, 2.0, sem + 15)) * .55, pasto)
    por((.66, .82, .46), suave(.0, .7, -fbm(pos, 2.0, sem + 15)) * .7, pasto)
    # las fuentes que marcó el modelo: cada una mira sólo los puntos que tiene cerca
    de_quien = grupo[cual]
    for g, p, tipo, ancho, largo, fuerza in [(g, *q) for g, (mallas, _) in enumerate(grupos) for m in mallas for q in m.manchas]:
        p = np.array(p, f32)
        lejos = max(ancho * 1.6, .02) if tipo in ("hollin", "barro") else max(ancho * 1.3, .02) if tipo in ("chorro", "oxido") else 1.3 * math.hypot(ancho, largo)
        c_ = (de_quien == g) & (np.abs(X - p[0]) < lejos) & (np.abs(Y - p[1]) < lejos)
        c_ &= (Z < p[2] + .03) & (Z > p[2] - largo - .02) if tipo in ("chorro", "oxido") else np.abs(Z - p[2]) < lejos * 1.4
        c_ = np.nonzero(c_)[0]
        if not len(c_):
            continue
        P_, m_, f_, x_, y_, z_ = pos[c_], medio[c_], fino[c_], X[c_], Y[c_], Z[c_]
        hx_, hy_, hl_ = hx[c_], hy[c_], hl[c_]
        veta_ = lambda e, ez, k: r3(np.stack([(x_ * hx_ + y_ * hy_) / hl_ * e, z_ * ez, np.zeros_like(z_) + k + cual[c_] * .37], -1).astype(f32), 1.0, sem + k)

        def por_(c, w):
            w = np.clip(w, 0, 1)[:, None]
            col[c_] = col[c_] * (1 + (np.array(c, f32) - 1) * w)
        if tipo == "hollin":
            r = np.linalg.norm((P_ - p) * np.array([1, 1, .75], f32), axis=1) / ancho
            por_((.20, .18, .17), suave(1.0, .15, r + .35 * m_ + .2 * f_) * fuerza)
        elif tipo in ("chorro", "oxido"):
            ho, ba = np.hypot(x_ - p[0], y_ - p[1]), p[2] - z_
            w = suave(ancho * 1.1, ancho * .2, ho + .4 * ancho * veta_(40, 2, 5)) * suave(-.012, .02, ba) * suave(largo, largo * .1, ba) * pared[c_]
            w = w * suave(-.7, .5, veta_(60, 1.4, 11) + .4)
            por_((.44, .42, .36) if tipo == "chorro" else (.80, .44, .24), w * fuerza)
        elif tipo == "remiendo":          # ancho x largo, alineado con el paño: paja o revoque recién puesto
            s = (x_ - p[0]) * hx_ / hl_ + (y_ - p[1]) * hy_ / hl_
            b = np.linalg.norm(P_ - p, axis=1)
            t = np.sqrt(np.maximum(0, b * b - s * s))
            q = np.maximum(np.abs(s) / ancho, t / largo) + .20 * f_ + .12 * m_
            w = np.clip(suave(1.0, .90, q) * fuerza, 0, 1)[:, None]
            for donde, c in ((paja[c_], (1.62, 1.36, .92)), (revoque[c_], (1.12, 1.02, .84))):
                col[c_] = np.where(donde[:, None], col[c_] * (1 - w) + np.array(c, f32) * w, col[c_])
        elif tipo == "barro":
            r = np.linalg.norm(P_ - p, axis=1) / ancho
            por_((.62, .48, .33), suave(1.0, .3, r + .3 * m_ + .2 * f_) * fuerza)
    # lo hundido junta mugre
    col *= (.62 + .38 * suave(.15, .75, ao_))[..., None]
    lin = np.full((H, W, 3), .5, f32)
    lin[hay] = np.clip(col * .5, 0, 1)
    ao[~hay] = 1
    lin, ao = _derramar(lin, ao, hay, 5)
    lin[:NEUTRO, :NEUTRO], ao[:NEUTRO, :NEUTRO] = .5, 1
    s = np.where(lin <= .0031308, lin * 12.92, 1.055 * np.maximum(lin, 1e-6) ** (1 / 2.4) - .055)
    tx.SALIDA.mkdir(parents=True, exist_ok=True)
    tx.png(tx.SALIDA / f"{nombre}_propio.png", np.dstack([s, ao]).astype(f32))
    print(f"mapa {nombre}: {W} x {H}, {len(paneles)} paños, {' y '.join(f'{esc * e:.0f}' for e in escalas)} pixeles por celda, {hay.mean() * 100:.0f} % ocupado", flush=True)


def _derramar(c, a, hay, n):
    """Extiende los bordes para que el filtrado no traiga el fondo."""
    c, a, h = c.copy(), a.copy(), hay.copy()
    for _ in range(n):
        for eje, d in ((0, 1), (0, -1), (1, 1), (1, -1)):
            hh, cc, aa = np.roll(h, d, eje), np.roll(c, d, eje), np.roll(a, d, eje)
            m = ~h & hh
            c[m], a[m] = cc[m], aa[m]
            h = h | m
    return c, a
