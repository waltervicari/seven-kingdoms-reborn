# El acantilado: una sola pared de roca continua que sigue el borde de cada meseta, sin piezas repetidas ni uniones.
# Entra el mapa de alturas y un campo "b" (0 en la línea del borde, negativo arriba, en celdas); sale una malla cerrada
# contra el suelo por arriba y por abajo. La forma se arma como se arma una de verdad: contrafuertes (masas cortadas
# por planos al azar) que avanzan y retroceden, capas de roca inclinadas que siguen de una masa a la otra, y grietas.
# Lo usa mundo.py, para la propuesta; el de las partidas es frente3d/puente/src/acantilado.cpp. 7k-moderno, GPL-3.0-or-later
import numpy as np
from comun import *
from glb import Malla

PASO, FILAS = .055, 23             # celdas entre columnas; filas de la cara
ALCANCE = .54                      # lo más que avanza el pie desde la línea del borde


def contornos(b):
    """Líneas b = 0 (marching squares), cerradas, con lo alto a la izquierda. Coordenadas en índices de muestra."""
    n = b.shape[0]; s = b > 0; sig = {}
    I, J = np.nonzero(~((s[:-1, :-1] == s[:-1, 1:]) & (s[:-1, :-1] == s[1:, :-1]) & (s[:-1, :-1] == s[1:, 1:])))
    for i, j in zip(I.tolist(), J.tolist()):
        e = [((i, j), (i, j + 1)), ((i, j + 1), (i + 1, j + 1)), ((i + 1, j + 1), (i + 1, j)), ((i + 1, j), (i, j))]
        entra = [k for k in e if not s[k[0]] and s[k[1]]]; sale = [k for k in e if s[k[0]] and not s[k[1]]]
        for a in entra:                                         # con dos cruces, se une con el que sigue en el giro
            z = min(sale, key=lambda q: (e.index(q) - e.index(a)) % 4) if len(sale) > 1 else sale[0]
            sig[tuple(sorted(a))] = tuple(sorted(z))
    def punto(k):
        (i, j), (p, q) = k; t = b[i, j] / (b[i, j] - b[p, q]); return (j + (q - j) * t, i + (p - i) * t)
    lineas = []
    while sig:
        k = next(iter(sig)); linea = []
        while k in sig: linea.append(punto(k)); k = sig.pop(k)
        if len(linea) > 40: lineas.append(np.array(linea))
    return lineas


def periodico(r, s, largo, onda, semilla=None):
    """Ruido suave a lo largo de una línea cerrada."""
    n = max(int(largo / onda), 3); v = r.uniform(-1, 1, n); x = s / largo * n; i = np.floor(x).astype(int); f = x - i; f = f * f * (3 - 2 * f)
    return mezclar(v[i % n], v[(i + 1) % n], f)


def relieve(r, s, v, largo, alto):
    """Cuánto avanza la roca en cada punto de la cara. s: a lo largo; v: 0 al pie, 1 arriba. Devuelve avance en celdas."""
    S, V = np.meshgrid(s, v); vuelta = lambda c: (S - c + largo / 2) % largo - largo / 2
    fondo = .045 + .19 * np.clip(1 - V, 0, 1.2) ** 1.1 + .04 * periodico(r, S.ravel(), largo, .9).reshape(S.shape)
    d = fondo
    def masa(c, w, tope, pie, sale, tumba):
        """Un bloque de monte: el frente y los costados son planos; es lo que queda al partirse la piedra."""
        nonlocal d
        x = vuelta(c); m = np.abs(x) < w * 2.2 + .1
        if not m.any(): return
        a, h = x[m], V[m] * 1.2; t, p = tope * 1.2, pie * 1.2
        z = sale + r.uniform(-.28, .28) * a - tumba * (h - p)                                   # frente, tumbado hacia atrás
        z = np.minimum(z, sale + r.uniform(1.3, 3.2) * (w - a))                                 # costados
        z = np.minimum(z, sale + r.uniform(1.3, 3.2) * (w + a))
        z = np.minimum(z, sale + r.uniform(.9, 2.2) * (t - h) + r.uniform(-.5, .5) * a)        # tope
        for _ in range(3):                                                                    # chanfles
            g = r.uniform(0, 2 * np.pi); q = r.uniform(.55, .95)
            z = np.minimum(z, sale + r.uniform(.5, 1.3) * (q * w - a * np.cos(g) - (h - (t + p) / 2) * np.sin(g)))
        d = d.copy(); d[m] = np.maximum(d[m], z)
    c = r.uniform(0, .5)
    while c < largo - .3:                                         # contrafuertes: de punta a punta, desparejos
        w = r.uniform(.34, .82)
        masa(c, w, r.choice([r.uniform(.62, .85), r.uniform(.95, 1.12)], p=[.38, .62]), 0, r.uniform(.20, ALCANCE - .04), r.uniform(.10, .34))
        c += w * r.uniform(1.2, 2.5)
    for _ in range(int(largo * 1.9)):                              # masas medianas, a cualquier altura
        p = r.uniform(-.1, .62); masa(r.uniform(0, largo), r.uniform(.14, .36), p + r.uniform(.25, .55), p, r.uniform(.20, .44) * (1 - .45 * p), r.uniform(.05, .35))
    for _ in range(int(largo * 1.5)):                              # derrumbe: bloques sueltos al pie
        masa(r.uniform(0, largo), r.uniform(.08, .20), r.uniform(.10, .26), -.1, r.uniform(.36, ALCANCE), r.uniform(.1, .5))
    # capas: la misma veta cruza todas las masas, inclinada y con espesores desparejos
    cae = periodico(r, s, largo, 3.4) * .16 + periodico(r, s, largo, 1.1) * .035
    q = V * 1.2 + cae[None]; cortes = np.cumsum(r.uniform(.07, .30, 14)) - .4
    capa = np.zeros_like(q); veta = np.zeros_like(q)
    for i, k in enumerate(cortes):
        e = r.uniform(-.045, .045); lado = suave(k - .018, k + .018, q); capa = mezclar(capa, e, lado)
        veta = np.maximum(veta, np.exp(-((q - k) / .022) ** 2) * r.uniform(.3, 1))
    fuerza = suave(-.02, .10, V) * suave(.05, .16, d)
    d = d + (capa - .022 * veta) * fuerza
    grieta = np.zeros_like(q)
    for _ in range(int(largo * 1.3)):                              # grietas: casi verticales, algunas en diagonal
        c, g, p, l = r.uniform(0, largo), r.normal(0, .35), r.uniform(0, .7), r.uniform(.3, .8)
        x = vuelta(c) - g * (V - .5) - .05 * np.sin(V * 9 + c * 7)
        grieta = np.maximum(grieta, np.exp(-(x / .032) ** 2) * suave(p - .05, p + .08, V) * suave(p + l + .05, p + l - .08, V))
    d = d - .085 * grieta * suave(.05, .2, d)
    for onda, amp in ((.33, .022), (.13, .014)):
        k = max(int(largo / onda), 4); tab = r.uniform(-1, 1, (12, k)); x = S / largo * k; y = V * 1.2 / onda % 12
        i, j = np.floor(y).astype(int), np.floor(x).astype(int); fy, fx = y - i, x - j; fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
        t = lambda a, b: tab[a % 12, b % k]
        d = d + amp * mezclar(mezclar(t(i, j), t(i, j + 1), fx), mezclar(t(i + 1, j), t(i + 1, j + 1), fx), fy)
    return np.clip(d, .0, ALCANCE + .06), veta, grieta


def borronear(d, a, b):
    """Promedio de la vecindad en la cara: a columnas (cerrado) y b filas."""
    k = np.arange(-2 * a, 2 * a + 1); w = np.exp(-(k / a) ** 2); w /= w.sum(); s = sum(np.roll(d, int(i), 1) * x for i, x in zip(k, w))
    k = np.arange(-2 * b, 2 * b + 1); w = np.exp(-(k / b) ** 2); w /= w.sum(); f = np.arange(d.shape[0])
    return sum(s[np.clip(f + i, 0, len(f) - 1)] * x for i, x in zip(k, w))


def construir(b, altura, por_celda, mitad, prohibido, semilla=700, tapada=lambda x, z: 0.):
    """b y altura: mapas de mundo.py. prohibido(x, z) -> verdadero donde la roca no puede entrar (el paso de una rampa).
    tapada(x, z) -> 1 donde el escalón es un talud de tierra y la roca queda enterrada (los costados altos de una rampa).
    Devuelve (partes por sector, núcleo por sector, línea del borde con su rumbo y su desnivel). El núcleo es una pared
    lisa metida adentro, que sólo hace sombra: la cara es una lámina, y a contraluz se colaba una línea de sol por el pie."""
    a_mundo = lambda i: (i + .5) / por_celda - mitad
    leer = lambda m, x, z: muestrear(m, (x + mitad) * por_celda - .5, (z + mitad) * por_celda - .5)
    F = desenfocar(b, 1.6); gz, gx = np.gradient(F, 1 / por_celda)
    r = azar(semilla); partes, nucleo, orilla = {}, {}, []
    for linea in contornos(b):
        p = np.stack([a_mundo(linea[:, 0]), a_mundo(linea[:, 1])], -1); p = np.vstack([p, p[:1]])
        l = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; largo = l[-1]; n = int(largo / PASO)
        s = np.arange(n) / n * largo; x, z = np.interp(s, l, p[:, 0]), np.interp(s, l, p[:, 1])
        for _ in range(2): x, z = (np.roll(x, 1) + 2 * x + np.roll(x, -1)) / 4, (np.roll(z, 1) + 2 * z + np.roll(z, -1)) / 4
        # líneas de salida: siguen el campo, así no se cruzan ni en las esquinas de adentro
        q = .04; fuera = [np.stack([x, z])]; dentro = [np.stack([x, z])]
        for lista, signo, pasos in ((fuera, 1, 26), (dentro, -1, 10)):
            for _ in range(pasos):
                a = lista[-1]; g = np.stack([leer(gx, *a), leer(gz, *a)]); g /= np.linalg.norm(g, axis=0) + 1e-6; lista.append(a + signo * q * g)
        fuera, dentro = np.stack(fuera), np.stack(dentro)          # (paso, xz, columna)
        def lugar(avance):
            t = np.clip(avance / q, 0, len(fuera) - 1.001); i = t.astype(int); f = t - i; c = np.arange(n)
            c = np.broadcast_to(c, i.shape); return [mezclar(fuera[i, e, c], fuera[i + 1, e, c], f) for e in (0, 1)]
        # hasta dónde puede salir cada columna sin pisar el paso de la rampa
        paso = np.array([prohibido(*k) for k in fuera]); tope_d = np.where(paso.any(0), np.maximum(paso.argmax(0) * q - .03, .02), 9.)
        tope_d = np.min([np.roll(tope_d, k) for k in range(-3, 4)], axis=0)
        arriba = leer(altura, *dentro[4]); pie = np.min([leer(altura, *fuera[k]) for k in (13, 17, 21, 25)], axis=0)
        cerca = tope_d < 1; pie = np.where(cerca, np.min([leer(altura, *fuera[k]) for k in (8, 11, 13)], axis=0), pie)
        for _ in range(3): arriba, pie = [(np.roll(k, 1) + 2 * k + np.roll(k, -1)) / 4 for k in (arriba, pie)]
        alto = arriba - pie; hay = suave(.10, .42, alto) * (1 - tapada(x, z))
        v = np.r_[-.16, -.06, np.linspace(.02, 1, FILAS)]
        d, veta, grieta = relieve(r, s, v, largo, alto)
        d = np.minimum(d * np.clip(alto / 1.05, .15, 1) ** .6, tope_d)
        corona = .030 * periodico(r, s, largo, .5) + .030 * periodico(r, s, largo, .17) - .005      # el filo, apenas desparejo
        X, Z = lugar(d); Y = pie + v[:, None] * (alto + corona) - (1 - hay) * .35
        ao = np.clip(1 - 3.4 * np.maximum(borronear(d, 4, 3) - d, 0) - 1.6 * np.maximum(borronear(d, 10, 6) - d, 0), .18, 1)
        ao = ao * (1 - .35 * veta * suave(.02, .1, v)[:, None] - .35 * grieta) * mezclar(.55, 1, suave(-.02, .42, v))[:, None]
        # el labio: la roca se mete bajo el suelo de arriba
        for k, baja in ((1, .012), (4, .05), (8, .20)):
            X, Z = np.vstack([X, dentro[k][0]]), np.vstack([Z, dentro[k][1]])
            Y = np.vstack([Y, leer(altura, *dentro[k]) + corona * (.9 if k == 1 else .3) - baja - (1 - hay) * .35]); ao = np.vstack([ao, np.ones(n)])
        filo = np.repeat(np.r_[suave(.70, 1., v), 1, 1, 1][:, None], n, 1)      # cuánto falta para el borde de arriba: ahí se junta tierra
        P = np.stack([X, Y, Z], -1)
        m = len(P); i, j = np.meshgrid(np.arange(m - 1), np.arange(n), indexing="ij"); j2 = (j + 1) % n
        A, B, C, D = P[i, j], P[i, j2], P[i + 1, j2], P[i + 1, j]
        f = np.cross(C - A, D - B); N = np.zeros_like(P)
        for ii, jj in ((i, j), (i, j2), (i + 1, j2), (i + 1, j)): np.add.at(N, (ii, jj), f)
        # la línea va con lo alto a la izquierda: se confirma con el rumbo de salida
        sale = (fuera[10] - fuera[0]).T; signo = np.sign((N[8, :, 0] * sale[:, 0] + N[8, :, 2] * sale[:, 1]).sum())
        N *= signo; N /= np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9
        orilla.append({"x": x, "z": z, "giro": np.arctan2(sale[:, 0], sale[:, 1]), "alto": alto, "pie_x": X[2], "pie_z": Z[2], "largo": largo})
        # en trozos por sector, para no dibujar lo que no se ve
        vive = hay[j] + hay[j2] > .02
        sector = np.floor(np.stack([X[0], Z[0]], -1) / 16).astype(int); idv = np.arange(m * n).reshape(m, n)
        for k in {tuple(e) for e in sector.tolist()}:
            e = vive & (sector[j] == k).all(-1)
            quad = np.stack([idv[i[e], j[e]], idv[i[e], j2[e]], idv[i[e] + 1, j2[e]], idv[i[e] + 1, j[e]]], -1)
            # diagonal por donde menos se quiebra
            pl = P.reshape(-1, 3); corta = np.linalg.norm(pl[quad[:, 0]] - pl[quad[:, 2]], axis=1) <= np.linalg.norm(pl[quad[:, 1]] - pl[quad[:, 3]], axis=1)
            t = np.where(corta[:, None], quad[:, [0, 1, 2, 0, 2, 3]], quad[:, [0, 1, 3, 1, 2, 3]]).reshape(-1, 3)
            cara = np.cross(pl[t[:, 1]] - pl[t[:, 0]], pl[t[:, 2]] - pl[t[:, 0]])
            if np.einsum("ij,ij->", cara, N.reshape(-1, 3)[t[:, 0]]) < 0: t = t[:, ::-1]
            u, inv = np.unique(t, return_inverse=True)
            o = np.array([(k[0] + .5) * 16, 0, (k[1] + .5) * 16])
            col = np.stack([ao.ravel()[u], filo.ravel()[u], np.clip(Y.ravel()[u] / 1.4, 0, 1), np.ones(len(u))], -1)
            c = np.nonzero(e[0] & (np.arange(n) % 4 == 0))[0]; c2 = (c + 4) % n; m0 = len(c)
            if m0:
                abajo = lambda q: np.stack([dentro[6, 0, q], pie[q] - .3, dentro[6, 1, q]], -1) - o
                encima = lambda q: np.stack([dentro[6, 0, q], arriba[q] - .08 - (1 - hay[q]) * .5, dentro[6, 1, q]], -1) - o
                w = np.arange(m0); idx = np.concatenate([np.stack([w, w + m0, w + 2 * m0], -1), np.stack([w + m0, w + 3 * m0, w + 2 * m0], -1)])
                nucleo.setdefault(k, Malla()).poner(np.vstack([abajo(c), abajo(c2), encima(c), encima(c2)]), np.tile([0, 1., 0], (4 * m0, 1)), np.zeros((4 * m0, 2)), np.ones((4 * m0, 4)), idx)
            partes.setdefault(k, Malla()).poner(pl[u] - o, N.reshape(-1, 3)[u], np.zeros((len(u), 2)), col, inv.reshape(-1, 3))
    return partes, nucleo, orilla
