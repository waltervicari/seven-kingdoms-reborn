"""El pelo y la barba como geometría propia, para lo que no traen los paquetes de MakeHuman (son peinados de hoy). Lo arma cara.Cabeza.pelo().

Un peinado son mechones: tiras angostas que nacen en la piel, la siguen, se tapan unas a otras como las tejas y cuelgan sin meterse en el cuello ni en
los hombros. Debajo, un casquete liso tapa los huecos, y debajo de todo, el cuero cabelludo está pintado con el mismo pelo (cara.Cabeza._corto). El dibujo
(hebras) es uno por tipo de pelo: ocho columnas, de la tupida a la rala, y la última sin recorte, para casquetes, rodetes y trenzas.
Lo muy corto (rapado, motas) no lleva geometría: se pinta en la piel y se infla el cuero cabelludo.

Hay dos pesos (Peinador.nivel): "cerca", hasta unos 1.500 triángulos de pelo y barba por persona, y "juego", unos 300.

Medidas en metros, sobre la cabeza neutra: la cara mira a -y, los ojos están a z 1,545, el nacimiento del pelo a 1,612 en la frente, la coronilla a 1,67,
la oreja entre y -0,07 y -0,035 y entre z 1,495 y 1,555, la boca a 1,482 y el mentón a 1,447. 7k-moderno. GPL-3.0-or-later.
"""
import math
import zlib

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TAU = 2 * math.pi


def v3(p):
    return Vector((float(p[0]), float(p[1]), float(p[2])))


def dedup(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-9)


def parejo(a, n):
    """Una vuelta sin las ondas de la malla: sólo sus primeras n vueltas de Fourier."""
    f = np.fft.rfft(a, axis=0)
    f[n:] = 0
    return np.fft.irfft(f, len(a), axis=0)


# ---------- dónde nace ----------
# el borde del pelo por cada lado: para cada y, desde qué altura hay pelo
LINEA = ((-.16, 1.612), (-.135, 1.612), (-.118, 1.618), (-.104, 1.612), (-.095, 1.598), (-.086, 1.572), (-.079, 1.538), (-.062, 1.532), (-.052, 1.552), (-.040, 1.552),
         (-.030, 1.500), (-.015, 1.478), (.05, 1.470))
# el borde de arriba de la barba, de la patilla al labio: (x, y, z)
BORDE = ((.0735, -.068, 1.536), (.0715, -.080, 1.514), (.064, -.098, 1.500), (.050, -.118, 1.490), (.037, -.132, 1.480), (.022, -.146, 1.4685), (0, -.152, 1.4655))


def borde_pelo(p, frente=0., entradas=0., nuca=0., patilla=0.):
    """Metros por encima del nacimiento del pelo (negativo: piel). frente: cuánto más arriba nace; entradas: las sienes; nuca y patilla: más abajo."""
    y, z = p[..., 1], p[..., 2]
    l = np.interp(y, [a for a, _ in LINEA], [b for _, b in LINEA])
    s = lambda a, b: np.clip((y - a) / (b - a), 0, 1)
    k = 1 - s(-.10, -.085)
    l = l + frente * k + entradas * np.exp(-((y + .108) / .013) ** 2) - patilla * np.exp(-((y + .071) / .010) ** 2) - nuca * s(-.04, -.02)
    return z - l


# ---------- las hebras ----------
COLUMNAS = 8
TUPIDO, SUELTO, RALO, TRENZA, MACIZO = (0, 1, 2), (3, 4), (5,), 6, 7        # qué columna del dibujo es cada cosa
CRUCES = 8                                                                 # cuántos cruces trae la columna de la trenza


def hebras(tipo, n=1024, semilla=1):
    """(relieve 0..1, alfa, mechón 0..1) de n x n: ocho mechones uno al lado del otro, de la raíz (0) a la punta (1). Se dibujan hebra por hebra: salen
    parejas de la raíz, cada una a su altura, y se juntan en puntas de distinto largo."""
    alto, alfa, mech = np.zeros((n, n)), np.zeros((n, n)), np.full((n, n), .5)
    w = n // COLUMNAS
    v = (np.arange(n) + .5) / n
    fila = np.arange(n)
    onda = {"liso": (.022, 1.3), "ondas": (.10, 2.6), "rizo": (.13, 6.5), "motas": (.16, 9.0)}[tipo]
    for col in range(COLUMNAS):
        az = np.random.default_rng(semilla * 100 + col)
        macizo = col == MACIZO
        cuantas, puntas, corto = (150, 9, .98) if macizo else (135, 7, .86) if col in TUPIDO else (62, 5, .70) if col in SUELTO else (24, 4, .62)
        cx = np.linspace(-.72, .72, puntas) + az.uniform(-.10, .10, puntas)
        largo = az.uniform(corto, .985, puntas)
        largo[az.integers(puntas)] = .985
        fase, tinte = az.uniform(0, TAU, puntas), az.uniform(0, 1, puntas)
        x0 = np.linspace(-1, 1, cuantas) * (1.02 if macizo else .90) + az.normal(0, .02, cuantas)
        k = np.abs(x0[:, None] - cx[None]).argmin(1)
        hondo = az.uniform(0, 1, cuantas)
        if col == TRENZA:
            _trenza(alto, alfa, mech, col * w, w, az, .85 if tipo == "motas" else 0)
            continue
        if col in TUPIDO + SUELTO:                                   # fondo, uno por punta: sin esto se ve entre hebra y hebra
            for c in range(puntas):
                t = np.clip(v / (largo[c] * .93), 0, 1)
                junta = .25 * t + .60 * t ** 3
                medio = (cx[c] * (1 - .22 * t * junta) + onda[0] * np.sin(TAU * onda[1] * v + fase[c]) * np.minimum(1, v * 5)) * .5 + .5
                gordo = w * .5 * (1.25 / puntas) * (1 - t ** 2.5) * np.clip((v - .05 - .07 * az.uniform()) / .20, 0, 1) ** .8 * (1 if col in TUPIDO else .72 if tipo != "rizo" else .50)
                for y in fila[gordo > .5]:
                    x0_, x1_ = int(col * w + medio[y] * w - gordo[y]), int(col * w + medio[y] * w + gordo[y]) + 1
                    x0_, x1_ = max(x0_, col * w), min(x1_, (col + 1) * w)
                    alto[y, x0_:x1_], alfa[y, x0_:x1_], mech[y, x0_:x1_] = .40, 1, .35 + .3 * tinte[c]
        if macizo:
            alfa[:, col * w:], alto[:, col * w:] = 1, .20
        for i in np.argsort(hondo):
            c = k[i]
            t = np.clip(v / largo[c], 0, 1)
            junta = 0 if macizo else (.25 * t + .60 * t ** 3)
            x = x0[i] * (1 - junta) + (cx[c] * (1 - .22 * t) + (x0[i] - cx[c]) * .16) * junta
            f = fase[c] * (1 if not macizo else .3) + (x0[i] - cx[c]) * 2.0
            x = x + onda[0] * np.sin(TAU * onda[1] * v + f) * np.minimum(1, v * 5) + .012 * np.sin(TAU * (1.7 * v + hondo[i] * 3)) + az.normal(0, .03) * v
            desde = 0 if macizo else az.beta(1.1, 3.2) * (.30 if col in TUPIDO else .40)
            hasta = 1.1 if macizo else largo[c] * (1 - (.18 if col in TUPIDO else .30) * az.uniform() ** 2)
            gordo = (1.7 + .9 * az.uniform()) * n / 1024 * np.clip(np.minimum((hasta - v) / .22, (v - desde) / .05 + .45), 0, 1)
            brillo = .5 + .5 * np.cos(TAU * onda[1] * v + f + 1.0) if tipo in ("rizo", "motas") else np.ones(n) * .75
            z = .30 + (.34 * hondo[i] + .16 * az.uniform()) + .20 * brillo
            px = col * w + (x * .5 + .5) * w - .5
            for d in range(-2, 3):
                q = np.floor(px).astype(int) + d
                cubre = np.clip(gordo * .5 + .5 - np.abs(q - px), 0, 1) * (v > desde) * (v < hasta)
                ok = (q >= col * w) & (q < (col + 1) * w) & (cubre > 0)
                y, q, g = fila[ok], q[ok], cubre[ok]
                alto[y, q] = alto[y, q] * (1 - g) + z[ok] * (1 - .25 * abs(d)) * g
                mech[y, q] = mech[y, q] * (1 - g) + (.35 * tinte[c] + .65 * hondo[i]) * g
                alfa[y, q] = np.maximum(alfa[y, q], g)
    return alto, alfa, mech


def _trenza(alto, alfa, mech, x0, w, az, redonda=0):
    """Tres cabos cruzados, vistos de frente: a cada lado, gajos que bajan hacia el medio, con sus hebras. redonda: cuánto se oscurece hacia los costados, para
    que dos trenzas negras que se tocan se vean dos."""
    n = len(alto)
    y, x = np.mgrid[0:n, 0:w]
    x, v = (x + .5) / w * 2 - 1, (y + .5) / n * CRUCES
    lado = x + .10 * np.sin(TAU * v) > 0
    p = np.where(lado, v + .5 - x * .55, v + x * .55)                # a lo largo del gajo es constante
    f = p % 1
    bulto = np.sin(math.pi * f) ** .7
    hebra = np.sin(TAU * (f * 7 + .3 * np.sin(v * 9 + np.abs(x) * 4))) * .5 + .5
    alto[:, x0:x0 + w] = .62 * bulto ** 1.6 * (1 - .30 * np.abs(x)) + .30 * hebra * bulto
    alto[:, x0:x0 + w] *= 1 - redonda * np.abs(x) ** 2.2
    mech[:, x0:x0 + w] = np.where(lado, .35, .6) + .25 * (hebra - .5)
    alfa[:, x0:x0 + w] = np.abs(x) < .80 + .17 * bulto


# ---------- el peinador ----------
class Peinador:
    def __init__(self, c, nivel="cerca"):
        self.c, self.nivel = c, nivel
        orejas = c.grupos["ears"]
        cabeza = [f for f in c.caras if c.p0[list(f), 2].min() > 1.15 and np.abs(c.p0[list(f), 0]).max() < .24]
        lisa = [f for f in cabeza if not all(orejas[i] for i in f)]
        tri = lambda fs: [(f[0], f[k], f[k + 1]) for f in fs for k in range(1, len(f) - 1)]
        self.t = tri(lisa)
        # de los hombros para abajo, la ropa: un centímetro y medio más afuera
        ropa = np.where(c.p0[:, 2:3] < 1.40, .018, 0)
        self.p = c.p_pelo + c.n * ropa
        ver = [v3(p) for p in self.p]
        self.arbol = BVHTree.FromPolygons(ver, self.t)
        self.neutro = BVHTree.FromPolygons([v3(p) for p in c.p0], self.t)
        self.centro0 = np.array((0, -.050, 1.575))
        k = [self.lugar(self.centro0 + d)[0] for d in ((.2, 0, 0), (-.2, 0, 0), (0, .2, 0), (0, -.2, 0), (0, 0, .2))]
        self.centro = np.array([(k[0][0] + k[1][0]) / 2, (k[2][1] + k[3][1]) / 2, k[4][2] - .095])
        self.az = np.random.default_rng(zlib.crc32(c.q["nombre"].encode()))
        self.linea = c.q.get("linea", {})
        self.aprieta = lambda p0: 1.0                     # una vincha aplasta el pelo donde pasa
        self.tiras = {}                                   # material -> lo que se fue tendiendo

    # ---------- pesos ----------
    def cuantos(self, n, poco=.32):
        return n if self.nivel == "cerca" else max(3, round(n * poco))

    def filas(self, n):
        return n if self.nivel == "cerca" else max(3, math.ceil(n * .55))

    def ancho(self, a, poco=.32):
        return a if self.nivel == "cerca" else a * poco ** -.62

    # ---------- dónde ----------
    def _mezcla(self, k, p, de, a):
        t = self.t[k]
        A, B, C = (de[i] for i in t)
        n = np.cross(B - A, C - A)
        d = max(n @ n, 1e-18)
        w1 = np.cross(p - A, C - A) @ n / d
        w2 = np.cross(B - A, p - A) @ n / d
        w = np.clip([1 - w1 - w2, w1, w2], 0, 1)
        return (w / w.sum()) @ a[list(t)]

    def lugar(self, p0):
        """El punto de la cabeza de esta persona que corresponde a uno cerca de la neutra, y hacia dónde mira."""
        q, _, k, _ = self.neutro.find_nearest(v3(p0))
        q = np.array(q)
        return self._mezcla(k, q, self.c.p0, self.p), dedup(self._mezcla(k, q, self.c.p0, self.c.n))

    def cerca(self, p):
        """(punto de la piel más cercano, hacia dónde mira, a cuánto está con signo, dónde cae en la neutra)"""
        q, _, k, _ = self.arbol.find_nearest(v3(p))
        q = np.array(q)
        n = dedup(self._mezcla(k, q, self.p, self.c.n))
        d = np.asarray(p, float) - q
        return q, n, math.copysign(np.linalg.norm(d), d @ n), self._mezcla(k, q, self.p, self.c.p0)

    def en_cabeza(self, acimut, altura):
        """El punto de la cabeza neutra que se ve desde su centro a ese rumbo (0 adelante, positivo a su izquierda) y elevación, en radianes."""
        d = np.array((math.sin(acimut) * math.cos(altura), -math.cos(acimut) * math.cos(altura), math.sin(altura)))
        q, *_ = self.neutro.ray_cast(v3(self.centro0 + d * .3), v3(-d))
        return None if q is None else np.array(q)

    def contorno(self, margen, n, desde=-math.pi, hasta=math.pi, hay=None):
        """n puntos parejos (en la cabeza neutra) sobre la línea donde el pelo tiene ya ese margen, de un rumbo a otro. hay(p0): otra condición."""
        r = []
        for a in np.linspace(desde, hasta, 121):
            bien = None
            for e in np.radians(np.arange(80, -62, -1.5)):
                q = self.en_cabeza(a, e)
                if q is None or borde_pelo(q, **self.linea) < margen or (hay and not hay(q)):
                    break
                bien = q
            if bien is not None:
                r.append(bien)
        r = np.array(r)
        d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(r, axis=0), axis=1))])
        todo = desde <= -math.pi and hasta >= math.pi
        x = np.linspace(0, d[-1], n, endpoint=not todo)
        x = x + self.az.uniform(-.32, .32, n) * d[-1] / n * (1 if todo else np.minimum(1, np.minimum(np.arange(n), np.arange(n)[::-1])))
        return [np.array([np.interp(k, d, r[:, j]) for j in range(3)]) for k in x]

    def sembrar(self, n, hay):
        """n puntos bien repartidos en la zona de la cabeza neutra donde hay(p0) da verdadero."""
        p0 = self.c.p0
        t = np.array(self.t)
        m = p0[t].mean(1)
        t = t[(m[:, 2] > 1.42)]
        A, B, C = (p0[t[:, k]] for k in range(3))
        area = np.linalg.norm(np.cross(B - A, C - A), axis=1)
        k = self.az.choice(len(t), 6000, p=area / area.sum())
        u, v = self.az.uniform(0, 1, (2, 6000))
        u, v = np.where(u + v > 1, 1 - u, u), np.where(u + v > 1, 1 - v, v)
        c = A[k] + (B - A)[k] * u[:, None] + (C - A)[k] * v[:, None]
        c = c[hay(c)]
        r = [c[0]]
        d = np.linalg.norm(c - r[0], axis=1)
        while len(r) < min(n, len(c)):
            i = d.argmax()
            r.append(c[i])
            d = np.minimum(d, np.linalg.norm(c - c[i], axis=1))
        return r

    # ---------- por dónde ----------
    def caminar(self, p, rumbo, sigue, tope=.6, paso=.004, cae=None, aparta=.004, peso=.20):
        """Sigue la piel desde p. rumbo(p, n) dice para dónde; sigue(p0, s, n) si continúa pegado; cae: después cuelga hasta ese largo.
        Devuelve los puntos sobre la piel, hacia dónde mira cada uno, y en qué punto se soltó."""
        ps, ns, s = [], [], 0.0
        p = np.asarray(p, float)
        while s < tope:
            q, n, _, p0 = self.cerca(p)
            if ps and not sigue(p0, s, n):
                break
            ps.append(q), ns.append(n)
            d = rumbo(q, n)
            d = dedup(d - (d @ n) * n)
            p = q + d * paso
            s += paso
        suelto = len(ps)
        if cae:
            p, n, d = ps[-1], ns[-1], dedup(ps[-1] - ps[max(0, len(ps) - 3)]) if len(ps) > 1 else np.array((0, 0, -1.))
            n = dedup(n * (1, 1, .15))
            largo = 0.0
            while largo < cae:
                d = dedup(d * (1 - peso) + np.array((0, 0, -1.)) * peso)
                p = p + d * paso
                q, m, dist, _ = self.cerca(p)
                if dist < aparta:
                    p = q + m * aparta
                    n = dedup(n * .9 + dedup(m * (1, 1, .3)) * .1)
                    d = dedup(d - min(d @ m, 0) * m)
                ps.append(p), ns.append(n)
                largo += paso
        return np.array(ps), np.array(ns), suelto

    def hacia(self, K, tope=.30, llega=.010, paso=.004, tuerce=None):
        """Un camino por la piel desde un punto hasta K (el nudo)."""
        def ir(p0):
            ini, n = self.lugar(p0)
            ps, ns = [ini], [n]
            while np.linalg.norm(ps[-1] - K) > llega and len(ps) * paso < tope:
                v = K - ps[-1] if tuerce is None else tuerce(ps[-1], K)
                q, n, *_ = self.cerca(ps[-1] + dedup(v - (v @ ns[-1]) * ns[-1]) * paso)
                if np.linalg.norm(q - ps[-1]) < paso * .1:
                    break
                ps.append(q), ns.append(n)
            return np.array(ps), np.array(ns)
        return ir

    @staticmethod
    def repartir(ps, ns, filas):
        """La misma línea con esa cantidad de puntos, a distancias iguales."""
        d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ps, axis=0), axis=1))])
        t = np.linspace(0, d[-1], filas)
        f = lambda a: np.stack([np.interp(t, d, a[:, k]) for k in range(3)], 1)
        n = f(ns)
        return f(ps), n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9), d[-1]

    # ---------- los mechones ----------
    def tira(self, mat, ps, ns, ancho, col=TUPIDO, alto=.008, filas=None, base=.0012, perfil=(.75, 1, .8), v=(0, 1), ladea=0., punta=.75, crece=.020, nombre="pelo", espejo=None, capa=0., vuelta=.10):
        """Un mechón a lo largo de ps. Cuanto más camino hizo, más alto va (así tapa a los que nacen más adelante): hasta alto metros. punta: qué queda de
        esa altura al final. capa: metros de más, hasta la punta, para que dos
        que se cruzan no se corten. perfil: ancho en la raíz, el medio y la punta. ladea: radianes, para que no queden todos acostados igual.
        vuelta: cuánto mira cada uno para su lado, así el brillo se reparte y no hace una franja."""
        if len(ps) < 2:
            return
        if filas is None:                                            # un tramo cada dos centímetros: más largos, se meten en la curva de la cabeza
            filas = max(3, math.ceil(np.linalg.norm(np.diff(ps, axis=0), axis=1).sum() / .0215) + 1)
        p, n, largo = self.repartir(np.asarray(ps), np.asarray(ns), self.filas(filas))
        m = len(p)
        t = np.linspace(0, 1, m)
        h = base + (1 - np.exp(-t * largo / crece)) * (alto * np.interp(t, (0, .55, 1), (1, 1, punta)) + capa)
        h = h * [self.aprieta(self.cerca(q)[3]) for q in p]
        g = np.gradient(p, axis=0)
        g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
        b = np.cross(n, g)
        b /= np.maximum(np.linalg.norm(b, axis=1, keepdims=True), 1e-9)
        a = b * math.cos(ladea) + n * math.sin(ladea)
        w = (self.ancho(ancho) if col != TRENZA else ancho) * .5 * np.interp(t, (0, .4, 1), perfil)
        eje = p + n * h[:, None]
        if isinstance(col, (tuple, list)):
            col = int(self.az.choice(col))
        x0, x1 = (col + .01) / COLUMNAS, (col + .99) / COLUMNAS
        if self.az.uniform() < .5 if espejo is None else espejo:
            x0, x1 = x1, x0
        lugar = self.tiras.setdefault((nombre, mat.name), dict(v=[], n=[], c=[], u=[], mat=mat))
        k = len(lugar["v"])
        n = n + b * self.az.uniform(-vuelta, vuelta)
        for i in range(m):
            lugar["v"] += [eje[i] - a[i] * w[i], eje[i] + a[i] * w[i]]
            lugar["n"] += [dedup(n[i] - b[i] * .16), dedup(n[i] + b[i] * .16)]          # apenas redondo: con más, cada mechón es una tabla
        y = v[0] + (v[1] - v[0]) * t
        for i in range(m - 1):
            j = k + 2 * i
            lugar["c"].append((j, j + 1, j + 3, j + 2))
            lugar["u"] += [(x0, y[i]), (x1, y[i]), (x1, y[i + 1]), (x0, y[i + 1])]

    def tender(self):
        """Los mechones juntados hasta acá, en un objeto por material."""
        import cara
        r = [cara.objeto(n, np.array(k["v"]), k["c"], k["u"], k["mat"], np.array(k["n"])) for (n, _), k in self.tiras.items()]
        self.tiras = {}
        return r

    def casquete(self, mat, polo, sigue, alto=.004, columnas=22, filas=6, nombre="pelo_casquete"):
        """Una capa lisa pegada a la cabeza, del polo hasta donde diga sigue(p0, s, a): lo que se ve entre los mechones."""
        import cara
        nu, nv = self.cuantos(columnas, .55), self.filas(filas)
        cols = [self.repartir(p, n, nv)[:2] for p, n in self.desde_el_polo(polo, nu, sigue)]
        t = np.linspace(0, 1, nv)
        # siempre más bajo que los mechones: sube desde el borde como ellos
        ver = np.array([p + n * ((.0004 + alto * (1 - np.exp(-(1 - t) * np.linalg.norm(np.diff(p, axis=0), axis=1).sum() / .030))) * [self.aprieta(self.cerca(q)[3]) for q in p])[:, None] for p, n in cols])
        caras, uvs = [], []
        x = lambda i: (MACIZO + .03 + .94 * abs((i / 3) % 2 - 1)) / COLUMNAS         # va y viene por la columna sin recorte
        for i in range(nu):
            for k in range(nv - 1):
                caras.append((i * nv + k, i * nv + k + 1, (i + 1) % nu * nv + k + 1, (i + 1) % nu * nv + k))
                uvs += [(x(i), t[k]), (x(i), t[k + 1]), (x(i + 1), t[k + 1]), (x(i + 1), t[k])]
        return cara.objeto(nombre, ver.reshape(-1, 3), caras, uvs, mat, np.concatenate([n for _, n in cols]))

    def forro(self, nombre, caminos, mat, alto, filas):
        """Una tela de pelo sin recorte que pasa por todos los caminos, en ronda."""
        import cara
        nu, nv = len(caminos), self.filas(filas)
        cols = [self.repartir(p, n, nv)[:2] for p, n in caminos]
        t = np.linspace(0, 1, nv)
        ver = np.concatenate([p + n * (alto * (1 - np.exp(-t / .2)))[:, None] for p, n in cols])
        caras, uvs = [], []
        x = lambda i: (MACIZO + .03 + .94 * abs((i / 3) % 2 - 1)) / COLUMNAS
        for i in range(nu):
            for k in range(nv - 1):
                caras.append((i * nv + k, i * nv + k + 1, (i + 1) % nu * nv + k + 1, (i + 1) % nu * nv + k))
                uvs += [(x(i), t[k]), (x(i), t[k + 1]), (x(i + 1), t[k + 1]), (x(i + 1), t[k])]
        return cara.objeto(nombre, ver, caras, uvs, mat, np.concatenate([n for _, n in cols]))

    def tubo(self, nombre, eje, ancho, mat, lados=8, chato=1.0, afuera=None, tapas=True, uv_v=(0, 1), col=MACIZO):
        """Un tubo a lo largo de eje. ancho: un radio por punto. chato: el otro radio, en proporción. afuera: hacia dónde es 'chato', por punto."""
        import cara
        eje = np.asarray(eje, float)
        m = len(eje)
        ancho = np.broadcast_to(ancho, (m,)).astype(float)
        t = np.gradient(eje, axis=0)
        t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
        ref = np.broadcast_to((0, 0, 1.) if afuera is None else afuera, (m, 3)).astype(float)
        b = np.cross(t, ref)
        b /= np.maximum(np.linalg.norm(b, axis=1, keepdims=True), 1e-9)
        n = np.cross(b, t)
        ang = np.arange(lados) / lados * TAU
        ver = (eje[:, None] + (b[:, None] * np.cos(ang)[None, :, None] + n[:, None] * np.sin(ang)[None, :, None] * chato) * ancho[:, None, None]).reshape(-1, 3)
        caras, uvs = [], []
        va, vb = uv_v
        X = lambda k: (col + .03 + .94 * (1 - abs(2 * k / lados - 1))) / COLUMNAS
        for i in range(m - 1):
            for k in range(lados):
                j = (k + 1) % lados
                caras.append((i * lados + k, i * lados + j, (i + 1) * lados + j, (i + 1) * lados + k))
                x, y = va + (vb - va) * i / (m - 1), va + (vb - va) * (i + 1) / (m - 1)
                uvs += [(X(k), x), (X(k + 1), x), (X(k + 1), y), (X(k), y)]
        if tapas:
            for base in (0, (m - 1) * lados):
                c = [base + k for k in range(lados)]
                caras.append(c if base else c[::-1])
                uvs += [(X(k), .5 * (va + vb)) for k in range(lados)]
        return self.para_afuera(cara.objeto(nombre, ver, caras, uvs, mat), eje)

    def trenza(self, nombre, eje, ancho, mat, afuera):
        """Una sola pieza: un tubo chato que se angosta en cada cruce, con los tres cabos dibujados (hebras, columna TRENZA)."""
        import cara
        eje = np.asarray(eje, float)
        d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(eje, axis=0), axis=1))])
        cruces = max(3, round(d[-1] / (ancho * 2.2)))
        cada = 1 if self.nivel == "cerca" else 4
        m = max(2, cruces // cada) + 1
        s = np.linspace(0, d[-1], m)
        ej = np.stack([np.interp(s, d, eje[:, k]) for k in range(3)], 1)
        af = np.broadcast_to(afuera, eje.shape)
        af = np.stack([np.interp(s, d, af[:, k]) for k in range(3)], 1)
        t = np.gradient(ej, axis=0)
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        b = np.cross(af, t)
        b /= np.linalg.norm(b, axis=1, keepdims=True)
        n = np.cross(t, b)
        fina = np.interp(s / d[-1], (0, .15, .75, 1), (.85, 1, .85, .55)) * ancho
        vaiven = (np.arange(m) % 2 * 2 - 1) * (.20 if cada == 1 else 0)              # un cruce tira para cada lado
        lados = 5 if self.nivel == "cerca" else 3
        ang = np.arange(lados) / lados * TAU
        ver = (ej[:, None] + (b[:, None] * (np.cos(ang) + vaiven[:, None])[..., None] + n[:, None] * np.sin(ang)[None, :, None] * .62) * fina[:, None, None]).reshape(-1, 3)
        caras, uvs = [], []
        X = lambda k: (TRENZA + .06 + .88 * (.5 + .5 * math.cos(k / lados * TAU))) / COLUMNAS
        for i in range(m - 1):
            v0 = (i * cada % CRUCES) / CRUCES
            v1 = min(1, v0 + cada / CRUCES)
            for k in range(lados):
                j = (k + 1) % lados
                caras.append((i * lados + k, (i + 1) * lados + k, (i + 1) * lados + j, i * lados + j))
                uvs += [(X(k), v0), (X(k), v1), (X(k + 1), v1), (X(k + 1), v0)]
        o = cara.objeto(nombre, ver, caras, uvs, mat)
        return self.para_afuera(o, ej)

    @staticmethod
    def para_afuera(o, eje):
        """Da vuelta las caras si miran para adentro."""
        m = o.data
        m.update()
        f = m.polygons[len(m.polygons) // 2]
        c = np.array(f.center)
        if np.array(f.normal) @ (c - eje[np.linalg.norm(eje - c, axis=1).argmin()]) < 0:
            m.flip_normals()
        return o

    def aro(self, nombre, altura, mat, alto, grueso, pelo_, puntos=40):
        """Una vincha que da toda la vuelta, apretada. altura(y): a qué z de la cabeza neutra. pelo_: los objetos que quedan abajo; se apoya en ellos."""
        ver, tris = [v3(p) for p in self.p], list(self.t)
        for o in pelo_:
            k = len(ver)
            ver += [v3(v.co) for v in o.data.vertices]
            tris += [tuple(i + k for i in f.vertices) for f in o.data.polygons]
        todo = BVHTree.FromPolygons(ver, tris)
        puntos = self.cuantos(puntos, .45)
        r, dirs, centros = [], [], []
        for a in np.arange(120) / 120 * TAU:
            d = np.array((math.sin(a), -math.cos(a), 0))
            z = 1.6
            for _ in range(4):
                q, *_ = self.neutro.ray_cast(v3(self.centro0 * (1, 1, 0) + (0, 0, z) + d * .3), v3(-d))
                z = altura(q[1])
            p, n = self.lugar(np.array(q))
            c = self.centro * (1, 1, 0) + (0, 0, p[2])
            d = dedup((p - c) * (1, 1, 0))
            lejos = 0
            for dz in (-alto * .7, 0, alto * .7):
                q, *_ = todo.ray_cast(v3(c + d * .3 + (0, 0, dz)), v3(-d))
                lejos = max(lejos, (np.array(q) - c - (0, 0, dz)) @ d if q is not None else 0)
            r.append(max(lejos, (p - c) @ d)), dirs.append(d), centros.append(c)
        r = parejo(np.array(r), 9)
        k = np.linspace(0, 120, puntos, endpoint=False).round().astype(int)
        eje = np.array(centros)[k] + np.array(dirs)[k] * (r[k] + grueso * .5)[:, None]
        af = np.array(dirs)[k]
        return self.anillo(nombre, eje, af, alto, grueso, mat, 4)

    @staticmethod
    def anillo(nombre, eje, afuera, alto, grueso, mat, lados=6, repite=(12, 1)):
        import cara
        m = len(eje)
        t = np.roll(eje, -1, 0) - np.roll(eje, 1, 0)
        t /= np.linalg.norm(t, axis=1, keepdims=True)
        b = np.cross(t, afuera)
        b /= np.linalg.norm(b, axis=1, keepdims=True)
        ang = (np.arange(lados) + .5) / lados * TAU
        k = 1 / math.cos(math.pi / lados) if lados == 4 else 1
        ver = (eje[:, None] + (b[:, None] * np.cos(ang)[None, :, None] * alto + afuera[:, None] * np.sin(ang)[None, :, None] * grueso) * k).reshape(-1, 3)
        caras, uvs = [], []
        for i in range(m):
            for j in range(lados):
                a, c = (i + 1) % m, (j + 1) % lados
                caras.append((i * lados + j, a * lados + j, a * lados + c, i * lados + c))
                uvs += [(i / m * repite[0], j / lados), ((i + 1) / m * repite[0], j / lados), ((i + 1) / m * repite[0], (j + 1) / lados), (i / m * repite[0], (j + 1) / lados)]
        return cara.objeto(nombre, ver, caras, uvs, mat, np.repeat(afuera, lados, 0) if lados == 4 else None)

    def bola(self, nombre, centro, ejes, radios, mat, anillos=7, lados=11, giro=1.2):
        """Un rodete: un huevo de hebras enroscadas. ejes: (al costado, adelante, arriba)."""
        import cara
        ax, ay, az = (dedup(e) for e in ejes)
        anillos, lados = (anillos, lados) if self.nivel == "cerca" else (4, 6)
        ver, caras, uvs = [], [], []
        for i in range(anillos + 1):
            f = math.pi * i / anillos
            for j in range(lados):
                a = TAU * j / lados
                bulto = 1 + .05 * math.sin(3 * a + 5 * f)
                ver.append(centro + (ax * math.cos(a) * math.sin(f) * radios[0] + ay * math.sin(a) * math.sin(f) * radios[1]) * bulto + az * math.cos(f) * radios[2])
        for i in range(anillos):
            for j in range(lados):
                k = (j + 1) % lados
                caras.append((i * lados + j, (i + 1) * lados + j, (i + 1) * lados + k, i * lados + k))
                g = lambda x, y: ((MACIZO + .03 + .94 * abs((y / lados * 4 + giro * 2 * x / anillos) % 2 - 1)) / COLUMNAS, .1 + .8 * x / anillos)
                uvs += [g(i, j), g(i + 1, j), g(i + 1, j + 1), g(i, j + 1)]
        return cara.objeto(nombre, ver, caras, uvs, mat)

    def desde_el_polo(self, polo, columnas, sigue, tope=.45, giro=0.):
        """Caminos que salen de un punto de la cabeza (el remolino, o el nudo) hacia todos lados. sigue(p0, s, a): si continúa. a = 0 es adelante; crece hacia
        la izquierda de la persona. columnas: cuántos, o la lista de rumbos. giro: cuánto se enrosca cerca del polo."""
        P, _ = self.lugar(polo)
        A = dedup(P - self.centro)
        r = []
        for a in np.arange(columnas) / columnas * TAU if isinstance(columnas, int) else columnas:
            e = np.array((math.sin(a), -math.cos(a), 0))
            e = dedup(e - (e @ A) * A)
            plano = np.cross(A, e)

            def rumbo(q, n, plano=plano):
                x = dedup(q - self.centro)
                d = dedup(np.cross(plano, x))
                return d + np.cross(n, d) * giro * math.exp(-np.linalg.norm(q - P) / .035)
            ps, ns, _ = self.caminar(P + e * .003, rumbo, lambda p0, s, n, a=a: sigue(p0, s, a), tope=tope)
            r.append((ps, ns))
        return r
