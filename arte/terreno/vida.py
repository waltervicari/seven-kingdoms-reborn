# Lo que le da vida al paisaje: oveja, gaviota y bote de tingladillo con remos.
# Color por vértice (rgb en sRGB) y oclusión en alfa. Material "bicho": uv.x = cuánto se mueve esa parte.
# Material "madera": uv = a lo largo y a lo ancho de la tabla, para la veta.
# Uso: python vida.py     Salida: vida.glb     7k-moderno, GPL-3.0-or-later
from comun import *
from glb import *
from arboles import unit


def esfera(n, m):
    """Esfera de n anillos y m gajos, polos en ±X (sirve para cuerpos alargados)."""
    a = np.linspace(0, np.pi, n + 1)[:, None]; b = np.linspace(0, 2 * np.pi, m + 1)[None]
    p = np.stack([-np.cos(a) * np.ones_like(b), np.sin(a) * np.cos(b), np.sin(a) * np.sin(b)], -1)
    i = (np.arange(n)[:, None] * (m + 1) + np.arange(m)[None]).ravel(); L = m + 1
    return p.reshape(-1, 3), np.concatenate([np.stack([i, i + L, i + 1], -1), np.stack([i + 1, i + L, i + L + 1], -1)])


def normales(p, c):
    f = np.cross(p[c[:, 1]] - p[c[:, 0]], p[c[:, 2]] - p[c[:, 0]]); n = np.zeros_like(p)
    for k in range(3): np.add.at(n, c[:, k], f)
    # los vértices repetidos de la costura comparten normal
    _, inv = np.unique(np.round(p, 5), axis=0, return_inverse=True); s = np.zeros((inv.max() + 1, 3)); np.add.at(s, inv.ravel(), n)
    return unit(s[inv.ravel()])


def pieza(m, p, c, col, ao, mueve):
    n = normales(p, c); k = len(p)
    fuera = np.sign(np.einsum("ij,ij->i", n, p - p.mean(0)).sum()) or 1
    if fuera < 0: c, n = c[:, ::-1], -n
    m.poner(p, n, np.stack([np.broadcast_to(mueve, k), np.zeros(k)], -1), np.c_[np.broadcast_to(col, (k, 3)), np.broadcast_to(ao, k)], c)


def hexa(s): return np.array([int(s[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def oveja(s):
    """Oveja de cara y patas oscuras. La cabeza (uv.x > 0) gira alrededor de PIVOTE en vida.gdshader al pastar."""
    r = azar(20 + s); m = Malla(); lana = [hexa("#ece2cc"), hexa("#ddd1b6"), hexa("#604d3d")][s]; cara = [hexa("#2a221d"), hexa("#3a2c22"), hexa("#1d1713")][s]
    p, c = esfera(30, 34)
    rulos, hondo = np.zeros(len(p)), np.full(len(p), 9.)          # vellones: rulos apretados, con surcos oscuros entre ellos
    for d in unit(r.normal(size=(260, 3))):
        e = np.linalg.norm(p - d, axis=1); rulos = np.maximum(rulos, 1 - (e / .21) ** 2 * r.uniform(.8, 1.3)); hondo = np.minimum(hondo, e)
    rulos = np.clip(rulos, 0, 1)
    b = p * [.158, .100, .096] * (1 + .15 * rulos)[:, None]
    b[:, 1] *= 1 - .10 * p[:, 0]; b[:, 2] *= 1 - .14 * p[:, 0]     # grupa más ancha que el pecho
    b[:, 1] += .208 + .012 * p[:, 0]; b[:, 1] = np.maximum(b[:, 1], .128 + .012 * rulos)
    bajo = suave(.12, .24, b[:, 1])
    pieza(m, b, c, lana * (.84 + .22 * rulos)[:, None] * mezclar(np.array([.72, .66, .58]), 1, bajo[:, None]), np.clip(.34 + .66 * bajo, .34, 1) * (.70 + .30 * rulos), 0)
    p, c = esfera(6, 8); pieza(m, p * [.030, .040, .022] + [-.178, .195, 0], c, lana * .85, .75, 0)          # cola
    p, c = esfera(7, 10); pieza(m, p * [.062, .052, .050] + [.150, .248, 0], c, lana * .92, .85, .55)      # cuello con lana
    p, c = esfera(12, 12)                                       # cabeza: cráneo ancho, hocico fino
    f = suave(-.4, 1, p[:, 0]); q = p * [.068, .040, .036] * np.stack([np.ones(len(p)), 1 - .42 * f, 1 - .38 * f], -1); q[:, 1] -= .42 * q[:, 0]; q += [.222, .262, 0]
    pieza(m, q, c, cara * (1 + .35 * (p[:, 1:2] > .2) + .55 * suave(.75, 1, p[:, :1])), .9, 1.)
    p, c = esfera(6, 8); pieza(m, p * [.036, .026, .036] + [.186, .300, 0], c, lana, .95, .9)               # copete
    for z in (-1, 1):
        p, c = esfera(5, 6); q = p * [.013, .008, .032]; q[:, 1] -= .25 * np.abs(q[:, 2] + .03 * z); pieza(m, q + [.196, .280, .056 * z], c, cara * 1.35, .85, .95)
        for x, a in ((-.105, -.012), (.100, .010)):             # patas: muslo, caña y pezuña
            p, c = esfera(8, 7); t = (p[:, :1] + 1) / 2; g = .0115 + .012 * suave(.55, 1., t) + .003 * suave(.14, .0, t)
            q = np.c_[p[:, 1:2] * g + a * (1 - t), t * .150, p[:, 2:3] * g]
            pieza(m, q + [x, 0, .050 * z], c, cara * mezclar(.6, 1.15, suave(.05, .2, t)), .55 + .35 * (1 - t[:, 0]), 0)
    return {"bicho": m}


def gaviota():
    m = Malla(); p, c = esfera(8, 8)
    grosor = np.sin(np.clip((p[:, :1] + 1) / 2, 0, 1) ** .8 * np.pi)
    q = p * [.13, .030, .030]; q[:, 1:] *= .6 + .5 * grosor
    pieza(m, q, c, np.where(p[:, :1] > .93, hexa("#d99a2b"), hexa("#eeeeea")), .95, 0)
    for z in (-1, 1):
        t = np.linspace(0, 1, 5); v, col, mv = [], [], []
        for u in t:
            x0 = .045 + .03 * np.sin(u * 2.4) - .075 * u ** 2.5; w = .070 * (1 - u ** 2.2) + .008
            for e in (0, 1):
                v.append([x0 - w * e, .012 + .05 * np.sin(u * np.pi) * .5, z * (.015 + .245 * u)]); mv.append(u)
                col.append(hexa("#2a2a2c") if u > .9 else hexa("#a9b2b8") * (1.1 if e == 0 else .98))
        v = np.array(v); i = [[2 * k, 2 * k + 1, 2 * k + 2] for k in range(4)] + [[2 * k + 1, 2 * k + 3, 2 * k + 2] for k in range(4)]
        m.poner(v, np.tile([0, 1., 0], (10, 1)), np.stack([mv, np.full(10, z)], -1), np.c_[col, np.ones(10)], i)
    m.poner([[-.12, 0, 0], [-.19, .004, -.032], [-.19, .004, .032]], np.tile([0, 1., 0], (3, 1)), np.zeros((3, 2)), np.c_[np.tile(hexa("#eeeeea"), (3, 1)), np.ones(3)], [[0, 1, 2]])
    return {"bicho": m}


def bote():
    """Casco de tingladillo (tablas encimadas) a lo largo de X, cuadernas, bancos y remos. 2,1 de largo."""
    r = azar(33); m = Malla(); n = 26; x = np.linspace(-1, 1, n)
    manga = .37 * (1 - np.abs(x) ** 2.6) ** .75; arrufo = .27 + .15 * np.abs(x) ** 2.4; quilla = .015 + .16 * np.abs(x) ** 5
    tablas = 6
    def borde(k):                                               # línea de la tabla k, de la quilla (0) a la borda
        a = k / tablas; return np.stack([x * (1.02 + .05 * a), quilla + (arrufo - quilla) * a ** 1.25, manga * np.sin(a * np.pi / 2) ** .75], -1)
    def tira(a, b, tono, ao, lado, dentro=False):
        v = np.vstack([a, b]) * [1, 1, lado]; i = np.arange(n - 1)
        c = np.concatenate([np.stack([i, i + 1, i + n], -1), np.stack([i + 1, i + n + 1, i + n], -1)])
        f = np.cross(v[c[:, 1]] - v[c[:, 0]], v[c[:, 2]] - v[c[:, 0]]).sum(0)
        if (f[2] * lado > 0) == dentro: c = c[:, ::-1]
        nn = normales(v, c); u = np.stack([np.tile(x * 1.05, 2) + tono * 7, np.repeat([0, .1], n) + tono * 3], -1)
        m.poner(v, nn, u, np.c_[np.tile(hexa("#8a6a48") * (.78 + .42 * tono), (2 * n, 1)), np.repeat(ao, n)], c)
    for lado in (-1, 1):
        for k in range(tablas):
            a, b = borde(k), borde(k + 1); t = r.random(); sale = np.array([0, -.004, .014])
            tira(a + sale * [1, 1, 1], b, t, (.55, .95), lado)                      # por fuera, cada tabla pisa a la de abajo
            tira(borde(k) + sale, borde(k), t * .4, (.35, .35), lado)               # el canto que hace sombra
            tira(a * [.985, 1, .93], b * [.985, 1, .95], t * .7, (.30 + .08 * k, .38 + .10 * k), lado, True)
        b = borde(tablas); tira(b * [1, 1, .93] + [0, .018, 0], b * [1, 1, 1.06] + [0, .018, 0], .95, (1, 1), lado, True)
        tira(b * [1, 1, 1.06] + [0, -.022, 0], b * [1, 1, 1.06] + [0, .018, 0], .8, (.8, 1), lado)
    def viga(a, b, w, h, tono, ao=.9):
        a, b = np.array(a, float), np.array(b, float); d = unit(b - a); q = unit(np.cross(d, [0, 1., .01])); u = np.cross(q, d)
        for n1, n2, e1, e2 in ((u, q, h, w), (-u, q, h, w), (q, u, w, h), (-q, u, w, h)):
            v = np.array([a + n1 * e1 - n2 * e2, a + n1 * e1 + n2 * e2, b + n1 * e1 + n2 * e2, b + n1 * e1 - n2 * e2]); L = np.linalg.norm(b - a)
            c = np.array([[0, 1, 2], [0, 2, 3]])
            if np.cross(v[1] - v[0], v[2] - v[0]) @ n1 < 0: c = c[:, ::-1]
            m.poner(v, np.tile(n1, (4, 1)), [[tono * 9, 0], [tono * 9, .1], [tono * 9 + L, .1], [tono * 9 + L, 0]], np.c_[np.tile(hexa("#96754f") * (.75 + .45 * tono), (4, 1)), np.full(4, ao)], c)
    for q in (-.52, 0, .5):
        w = .37 * (1 - abs(q) ** 2.6) ** .75 * .90; viga([q, .235, -w], [q, .235, w], .055, .012, r.random())
    # quilla y rodas: un solo madero que sigue el fondo del casco y sube en las dos puntas
    fondo = [[q, .012 + .16 * abs(q) ** 5, 0] for q in np.linspace(-.94, .94, 15)]
    punta = lambda e, h: [[e * 1.005, .185, 0], [e * 1.040, .275, 0], [e * 1.062, .380, 0], [e * 1.085, .470, 0], [e * 1.125, h, 0]]
    linea = np.array(punta(-1, .535)[::-1] + fondo + punta(1, .565)); d = unit(np.gradient(linea, axis=0)); arriba = np.stack([-d[:, 1], d[:, 0], 0 * d[:, 0]], -1)
    l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(linea, axis=0), axis=1))]; lado = np.array([0, 0, .019]); grueso = .020; k = len(linea); i = np.arange(k - 1)
    ao = np.clip(.42 + 1.5 * linea[:, 1], .42, 1); tono = np.tile(hexa("#96754f") * .84, (2 * k, 1))
    for e1, e2, nn in ((-arriba * grueso + lado, -arriba * grueso - lado, -arriba), (arriba * grueso + lado, arriba * grueso - lado, arriba),
                       (arriba * grueso + lado, -arriba * grueso + lado, lado / .019 + 0 * arriba), (arriba * grueso - lado, -arriba * grueso - lado, -lado / .019 + 0 * arriba)):
        v = np.vstack([linea + e1, linea + e2]); c = np.concatenate([np.stack([i, i + 1, i + k], -1), np.stack([i + 1, i + k + 1, i + k], -1)])
        if np.cross(v[c[0, 1]] - v[c[0, 0]], v[c[0, 2]] - v[c[0, 0]]) @ nn[0] < 0: c = c[:, ::-1]
        m.poner(v, np.tile(nn, (2, 1)), np.stack([np.tile(l, 2) + 2.7, np.repeat([0, .1], k)], -1), np.c_[tono, np.tile(ao, 2)], c)
    for j, s in ((0, -1), (k - 1, 1)):                             # las cabezas de las rodas
        o = linea[j]; v = np.array([o + arriba[j] * grueso + lado, o + arriba[j] * grueso - lado, o - arriba[j] * grueso - lado, o - arriba[j] * grueso + lado]); c = np.array([[0, 1, 2], [0, 2, 3]])
        if np.cross(v[1] - v[0], v[2] - v[0]) @ (d[j] * s) < 0: c = c[:, ::-1]
        m.poner(v, np.tile(d[j] * s, (4, 1)), [[0, 0], [0, .1], [.1, .1], [.1, 0]], np.c_[np.tile(hexa("#a98a63"), (4, 1)), np.ones(4)], c)
    # piso: un entablado que llega justo al casco (tapa la arena o el agua de abajo) y, encima, tablas sueltas
    def ancho(q, alto):                                         # media manga por dentro, a esa altura
        q = np.abs(q); piso = .015 + .16 * q ** 5; a = np.clip((alto - piso) / (.27 + .15 * q ** 2.4 - piso), 0, 1) ** .8
        return .37 * np.maximum(1 - q ** 2.6, 0) ** .75 * np.sin(a * np.pi / 2) ** .75
    for q in np.linspace(-.75, .75, 9):                         # cuadernas: asoman por encima del piso, pegadas al casco
        for l in (-1, 1): viga([q, .10, ancho(q, .10) * .93 * l], [q, .27 + .15 * abs(q) ** 2.4, .37 * (1 - abs(q) ** 2.6) ** .75 * .95 * l], .012, .012, r.random(), .6)
    q = np.linspace(-.93, .93, 31); w = ancho(q, .108) * .965; k = len(q); i = np.arange(k - 1)
    v = np.vstack([np.stack([q, 0 * q + .108, -w], -1), np.stack([q, 0 * q + .108, w], -1)])
    m.poner(v, np.tile([0, 1., 0], (2 * k, 1)), np.stack([np.tile(q, 2) + 5.1, np.r_[-w, w] * 1.6], -1), np.c_[np.tile(hexa("#7a5c3c"), (2 * k, 1)), np.full(2 * k, .42)],
            np.concatenate([np.stack([i, i + k, i + 1], -1), np.stack([i + 1, i + k, i + k + 1], -1)]))
    for k in range(-2, 3):
        z = k * .074; q = np.linspace(0, .9, 91); l = q[ancho(q, .108) > abs(z) + .055].max() - .05 * r.random()
        viga([-l, .112, z], [l, .112, z + r.uniform(-.004, .004)], .033, .008, r.random() * .7, .58)
    # remos apoyados en los bancos, con la pala hacia la punta: ahí el casco se angosta, así que los dos se cierran al medio
    for z0, z1 in ((.165, .085), (-.140, -.100)):
        z = lambda x: z0 + (z1 - z0) * (x + .70) / 1.48
        assert max(abs(z(.52)), abs(z(.78))) + .045 < ancho(.78, .27) * .93, "el remo atraviesa el casco"
        viga([-.70, .260, z(-.70)], [.52, .262, z(.52)], .012, .012, .7); viga([.52, .262, z(.52)], [.78, .264, z(.78)], .038, .006, .8)
    return {"madera": m}


guardar_glb(SALIDA / "vida.glb", {**{f"oveja_{s}": oveja(s) for s in range(3)}, "gaviota": gaviota(), "bote": bote()})
