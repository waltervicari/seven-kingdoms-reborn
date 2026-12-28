# Árboles: tronco y ramas de verdad, y copa de cartas con ramitas repartidas en matas (no conos ni bolas).
# Por especie, 3 variantes: NOMBRE_0..2 (cerca) y NOMBRE_0..2_lejos (también dan la sombra).
# Las normales de las hojas miran hacia afuera de su mata: la copa se ilumina como un volumen.
# Uso: python arboles.py     Salida: arboles.glb     7k-moderno, GPL-3.0-or-later
from comun import *
from glb import *

LAMINA = {"roble": (0, 0), "abedul": (.5, 0), "abeto": (0, .5), "helecho": (.5, .5)}


def unit(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def tubo(m, linea, r0, r1, lados, corteza_u, raiz=0., ao0=.55, viento=(0., .3), exp=1.):
    """Tronco o rama por una línea de puntos, con ensanche en la base."""
    p = np.asarray(linea, float); n = len(p); t = np.linspace(0, 1, n)
    d = unit(np.gradient(p, axis=0)); ref = np.array([1., 0, .3]); a = unit(np.cross(d, ref)); b = np.cross(d, a)
    r = r0 + (r1 - r0) * t ** exp + raiz * np.exp(-t * 9)
    g = np.linspace(0, 2 * np.pi, lados + 1)
    dirs = a[:, None] * np.cos(g)[None, :, None] + b[:, None] * np.sin(g)[None, :, None]
    onda = 1 + (raiz > 0) * .22 * np.exp(-t * 8)[:, None] * np.sin(g * 5)[None]
    v = p[:, None] + dirs * (r[:, None] * onda)[..., None]
    largo = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    rep = max(1, round(2 * np.pi * r0 / .30))
    u = np.stack([np.broadcast_to(corteza_u + .5 * (g / (2 * np.pi) * .98 + .01), (n, lados + 1)), np.repeat(largo[:, None] / .9, lados + 1, 1)], -1)
    c = np.zeros((n, lados + 1, 4)); c[..., 0] = np.clip(ao0 + .45 * np.minimum(t * 3, 1), 0, 1)[:, None]; c[..., 2] = (viento[0] + (viento[1] - viento[0]) * t)[:, None]; c[..., 3] = 1
    i = np.arange((n - 1) * (lados + 1)).reshape(n - 1, -1)[:, :-1].ravel(); L = lados + 1
    m.poner(v.reshape(-1, 3), dirs.reshape(-1, 3), u.reshape(-1, 2), c.reshape(-1, 4), np.concatenate([np.stack([i, i + 1, i + L], -1), np.stack([i + 1, i + L + 1, i + L], -1)]))


def curva(a, b, flexion, n=5):
    t = np.linspace(0, 1, n)[:, None]
    return a + (b - a) * t + flexion * np.sin(np.pi * t)


def cartas(m, r, centro, frente, lado, lamina, normal, ao, tono, viento, gira=None, alto=None):
    """Cuadrados con una ramita dibujada. centro, frente (hacia dónde mira cada carta), tamaño y normal de luz."""
    n = len(centro); f = unit(frente)
    x = unit(np.cross(f, r.normal(size=(n, 3)))); y = np.cross(f, x)
    e = lado[:, None] / 2
    esq = np.stack([centro - x * e - y * e, centro + x * e - y * e, centro + x * e + y * e, centro - x * e + y * e], 1)
    # la carta se comba un poco: de canto no desaparece
    esq[:, [0, 2]] -= (f * e * .35)[:, None]
    u0, v0 = LAMINA[lamina]
    uv = np.array([[0, 1], [1, 1], [1, 0], [0, 0]]) * .5 + [u0, v0]
    nn = np.repeat(normal[:, None], 4, 1)
    nn = unit(nn + .55 * unit(esq - centro[:, None]))
    c = np.stack([np.repeat(k[:, None], 4, 1) for k in (ao, tono, viento, np.ones(n))], -1)
    i = (np.arange(n) * 4)[:, None] + np.array([[0, 1, 2, 0, 2, 3]])
    m.poner(esq.reshape(-1, 3), nn.reshape(-1, 3), np.tile(uv, (n, 1)), c.reshape(-1, 4), i.reshape(-1, 3))


def esfera(r, n):
    k = np.arange(n) + .5; f = np.arccos(1 - 2 * k / n); t = np.pi * (1 + 5 ** .5) * k + r.uniform(0, 6)
    d = np.stack([np.cos(t) * np.sin(f), np.cos(f), np.sin(t) * np.sin(f)], -1)
    return unit(d + r.normal(0, .16, (n, 3)))


def copa(m, r, matas, eje, lamina, cuantas, tam):
    """Reparte cartas en la cáscara de cada mata y calcula cuánto cielo ve cada una."""
    C = np.array([c for c, _ in matas]); R = np.array([k for _, k in matas])
    alto0, alto1 = (C[:, 1] - R[:, 1]).min(), (C[:, 1] + R[:, 1]).max()
    total = (R[:, 0] * R[:, 1]).sum()
    for k, (c, rad) in enumerate(matas):
        n = max(int(cuantas * rad[0] * rad[1] / total), 4)
        d = esfera(r, n)
        f = r.uniform(.62, 1.0, n)
        p = c + d * rad * f[:, None]
        # cuánto quedó metida dentro de las otras matas
        dentro = np.max([np.where(j == k, -1, 1 - np.linalg.norm((p - C[j]) / R[j], axis=1)) for j in range(len(C))], axis=0) if len(C) > 1 else np.full(n, -1.)
        ok = dentro < .42
        p, d, f, dentro = p[ok], d[ok], f[ok], dentro[ok]
        n = len(p)
        h = (p[:, 1] - alto0) / (alto1 - alto0)
        ao = np.clip(.16 + .50 * h + .26 * (f - .62) / .38 + .22 * d[:, 1] - .8 * np.maximum(dentro, 0), .13, 1)
        glob = unit(p - eje)
        nl = unit(d * .75 + glob * .6 + [0, .25, 0])
        cartas(m, r, p, unit(d + r.normal(0, .42, (n, 3))), tam * r.uniform(.8, 1.25, n), lamina, nl, ao, np.full(n, .5) + r.uniform(-.5, .5, n), np.clip(.35 + .65 * h, 0, 1))


def roble(s, lejos=False):
    r = azar(300 + s); t, h = Malla(), Malla()
    alto = 1.02; inc = r.uniform(-.10, .10, 2)
    tope = np.array([inc[0], alto, inc[1]])
    tubo(t, curva(np.zeros(3), tope, np.array([r.uniform(-.05, .05), 0, r.uniform(-.05, .05)]), 4 if lejos else 7), .105, .062, 5 if lejos else 9, 0., .075)
    matas = [(tope + [0, .95, 0], np.array([.58, .46, .58]))]
    n = 6
    for i in range(n):
        a = i * 2 * np.pi / n + r.uniform(-.35, .35); d = r.uniform(.55, .78); y = r.uniform(.22, .62)
        c = tope + [np.cos(a) * d, y, np.sin(a) * d]
        k = r.uniform(.42, .56); matas.append((c, np.array([k, k * .82, k])))
        base = tope * r.uniform(.72, 1.0)
        if not lejos:
            tubo(t, curva(base, c + [0, .05, 0], np.array([0, -.10, 0]) + r.normal(0, .04, 3), 5), .046, .012, 5, 0., 0, .5, (.05, .5))
    for i in range(3):
        a = r.uniform(0, 6.28); matas.append((tope + [np.cos(a) * .42, .78 + r.uniform(-.1, .1), np.sin(a) * .42], np.array([.42, .36, .42])))
        if not lejos:
            tubo(t, curva(tope, matas[-1][0], r.normal(0, .05, 3), 4), .044, .012, 5, 0., 0, .5, (.05, .5))
    copa(h, r, matas, tope + [0, .35, 0], "roble", 150 if lejos else 270, .54 if lejos else .45)
    return {"corteza": t, "hojas": h}


def abedul(s, lejos=False):
    r = azar(400 + s); t, h = Malla(), Malla()
    for tr in range(1 if s < 2 else 2):
        inc = r.uniform(-.16, .16, 2) + (np.array([.22, .1]) if tr else 0); tope = np.array([inc[0], r.uniform(2.0, 2.3), inc[1]])
        pie = np.array([.12 * tr, 0, .08 * tr])
        linea = curva(pie, tope, np.array([r.uniform(-.09, .09), 0, r.uniform(-.09, .09)]), 4 if lejos else 9)
        tubo(t, linea, .056, .014, 5 if lejos else 8, .5, .03)
        matas = [(tope + [0, .05, 0], np.array([.24, .36, .24]))]
        for i in range(9):
            y = .36 + i / 9 * .58; a = i * 2.4 + r.uniform(-.4, .4); d = .44 * (1.15 - y) + .12
            o = linea[int(y * (len(linea) - 1))]
            c = o + [np.cos(a) * d, r.uniform(.0, .12), np.sin(a) * d]; k = r.uniform(.23, .33) * (1.25 - y * .45)
            matas.append((c, np.array([k, k * 1.05, k])))
            if not lejos:
                tubo(t, curva(o - [0, .12, 0], c, np.array([0, .06, 0]), 4), .015, .005, 4, .5, 0, .55, (.2, .6))
        copa(h, r, matas, tope * [1, .62, 1], "abedul", 90 if lejos else 180, .42 if lejos else .34)
    return {"corteza": t, "hojas": h}


def abeto(s, lejos=False):
    r = azar(500 + s); t, h = Malla(), Malla()
    alto = r.uniform(2.5, 2.9)
    tubo(t, curva(np.zeros(3), np.array([0, alto, 0]), np.array([r.uniform(-.04, .04), 0, r.uniform(-.04, .04)]), 4 if lejos else 6), .072, .008, 5 if lejos else 7, 0., .04)
    pisos = 7 if lejos else 13
    u0, v0 = LAMINA["abeto"]
    for i in range(pisos):
        # las ramas de abajo salen más arriba y son más cortas: las puntas caen, y si llegan al suelo las corta un filo recto
        k = i / (pisos - 1); y = .56 + (alto - .68) * k ** .92; largo = (.78 * (1 - k) ** .85 + .15) * r.uniform(.92, 1.08) * mezclar(.74, 1, suave(-.05, .22, k))
        n = (6 if lejos else 7) if k < .75 else (4 if lejos else 5)
        for j in range(n):
            a = j * 2 * np.pi / n + i * .9 + r.uniform(-.2, .2); l = largo * r.uniform(.85, 1.12)
            d = np.array([np.cos(a), 0, np.sin(a)]); q = np.array([-np.sin(a), 0, np.cos(a)])
            sube = .50 * k; w = l * (.62 if lejos else .52)
            o = np.array([0, y, 0])
            filas = []
            for z, caida in ((0, 0.), (.5, .05 - .12 * (1 - k)), (1., .02 - .42 * (1 - k * .6))):
                c = o + d * l * z + np.array([0, (caida + sube * z) * l, 0])
                filas += [c - q * w + [0, -.10 * l * (z > 0), 0], c, c + q * w + [0, -.10 * l * (z > 0), 0]]
            p = np.array(filas)
            uv = np.array([[x * .5, .5 - z * .5] for z in (.0, .5, 1.) for x in (0, .5, 1)]) + [u0, v0]
            nn = unit(d * np.array([[.5], [.5], [.5], [.7], [.7], [.7], [1], [1], [1]]) + [0, .75, 0] + q * np.tile([-.35, 0, .35], 3)[:, None])
            ao = np.repeat([.22, .62, .95], 3) * (.62 + .38 * k)
            tono = np.full(9, r.random())
            c = np.stack([ao, tono, np.repeat([.1, .3, .6], 3) * (.3 + .7 * k), np.ones(9)], -1)
            idx = [[a, a + 1, a + 3, a + 1, a + 4, a + 3] for a in (0, 1, 3, 4)]
            h.poner(p, nn, uv, c, idx)
    # penacho
    for j in range(2 if lejos else 3):
        a = j * 1.05; q = np.array([np.cos(a), 0, np.sin(a)]) * .10; o = np.array([0, alto - .30, 0]); u = np.array([0, .42, 0])
        h.poner([o - q, o + q, o + q + u, o - q + u], np.tile([0, 1., .2], (4, 1)), np.array([[.1, .5], [.4, .5], [.4, 0], [.1, 0]]) + [u0, v0], np.tile([.95, .5, .8, 1], (4, 1)), [0, 1, 2, 0, 2, 3])
    return {"corteza": t, "hojas": h}


if __name__ == "__main__":
    guardar_glb(SALIDA / "arboles.glb", {f"{f.__name__}_{s}{'_lejos' if l else ''}": f(s, l) for f in (roble, abedul, abeto) for s in range(3) for l in (False, True)})
