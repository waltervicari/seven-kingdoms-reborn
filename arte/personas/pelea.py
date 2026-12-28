"""La pelea de las personas realistas: guardias, golpes, defensas y caídas. Lo une movimientos.py, que escribe el archivo.

Cada pelea se escribe por posturas (G, la guardia; y de cada golpe W, la carga; S, a mitad de camino; H, el impacto; F, hasta dónde sigue) y acá se vuelven movimiento:
  - cada parte del cuerpo pasa por sus posturas con su propio retraso: la cadera antes que los hombros, los hombros antes que la mano, la mano antes que la hoja;
  - la mano y la hoja van por arcos alrededor del hombro, y no en línea recta;
  - todo se suaviza en el tiempo, así que ni la velocidad ni la aceleración pegan saltos;
  - los pies están clavados o dando un paso: no hay otra cosa. La cadera baja sola si una pierna no llega;
  - el codo se elige mirando el movimiento entero, para que nunca dé la vuelta entre dos cuadros.

Los golpes de una manera son tres. "atacar_1" sale de la guardia, pega a los 0,355 s y vuelve. "sigue_12" va del impacto del primero al del segundo, en SIGUE segundos: así el que no
para de pelear no pasa por la guardia ni por ninguna mezcla. Empiezan y terminan en la misma pose y con la misma velocidad, y por eso se pueden encadenar como salgan. Todos vienen
dos veces: con "_l" al final, para el rival que está en diagonal, que queda a 1,41 casilleros y no a 1: entra más. Cuánto entra cada manera: ENTRA.

Con python solo mide: ver al final. 7k-moderno. GPL-3.0-or-later.
"""
import sys

import numpy as np

import esqueleto as E
from esqueleto import unidad
from pose import _REP, CAB, Pose, X, Y, Z, cuadro, cuerpo_rot, dos_huesos, giro, mezcla_rot, suave

V = lambda *a: np.array(a, float)
GOLPE = .355                       # el impacto de "atacar"
SIGUE = .60                        # de un impacto al siguiente
PASO = 1 / 240                     # la grilla en la que se suaviza
MARGEN = .15                       # y cuánto más allá de las puntas se calcula


# ---------------------------------------------------------------- curvas
def _hermite(t, k, v):
    """Cúbica por (k, v), con la pendiente de los vecinos y sin pasarse de largo en los extremos. t: vector."""
    k, v = np.asarray(k, float), np.asarray(v, float)
    if len(k) == 1:
        return np.repeat(v, len(t), 0)
    h = np.diff(k)[:, None]
    d = np.diff(v, axis=0) / h
    m = np.zeros_like(v)
    m[1:-1] = (d[:-1] * h[1:] + d[1:] * h[:-1]) / (h[:-1] + h[1:])
    i = np.clip(np.searchsorted(k, t, side="right") - 1, 0, len(k) - 2)
    x = np.clip((t - k[i])[:, None] / h[i], 0, 1)
    return (1 + 2 * x) * (1 - x) ** 2 * v[i] + x * (1 - x) ** 2 * h[i] * m[i] + x * x * (3 - 2 * x) * v[i + 1] + x * x * (x - 1) * h[i] * m[i + 1]


def _suaviza(a, sigma, ciclo=False):
    n = int(np.ceil(3 * sigma / PASO))
    if n < 1:
        return a
    w = np.exp(-.5 * (np.arange(-n, n + 1) * PASO / sigma) ** 2)
    w /= w.sum()
    a = np.concatenate([a[-n - 1:-1], a, a[1:n + 1]]) if ciclo else np.concatenate([np.repeat(a[:1], n, 0), a, np.repeat(a[-1:], n, 0)])
    return np.stack([np.convolve(a[:, c], w, "valid") for c in range(a.shape[1])], 1)


SUAVE = {"pel": .024, "cad": .024, "tor": .020, "mira": .024, "hom": .022, "homi": .022, "m": .014, "h": .014, "c": .030, "e": .020, "ec": .022, "ea": .022, "l": .016, "lc": .030, "lh": .02, "ti": .020, "td": .020}
RETRASO = {"pel": -.030, "cad": -.032, "tor": -.014, "hom": -.010, "homi": 0, "mira": -.030, "m": 0, "h": .006, "c": -.01, "e": -.006, "ec": -.006, "ea": -.006, "l": -.004, "lc": 0, "lh": 0, "ti": 0, "td": -.02}


class Clip:
    """Un movimiento, por posturas: claves = [(segundo, {parte: valor})]; la parte que una postura no nombra, no pasa por ahí. pies = {"d": [(x, y, giro)], ...} con el lugar en el que empieza,
    y pasos = [(cuál, cuándo se levanta, cuándo apoya, (x, y, giro), alto)]. avance: cuánto entra, curva aparte que corre a todo el cuerpo menos a los pies. viste(P, q): brazos y armas."""

    def __init__(self, dura, claves, pies, pasos, viste, avance=((0, 0),), ciclo=False, grueso=0.0, dos_manos=False, retraso=1.0, cierra=None, firmes=()):
        self.firmes = firmes                                    # cuándo la pose tiene que ser la misma en todos los que pasan por ahí: los impactos
        self.T, self.claves, self.pies, self.pasos, self.viste, self.avance, self.ciclo = dura, claves, pies, pasos, viste, avance, ciclo
        self.grueso, self.dos_manos, self.retraso, self.cierra = grueso, dos_manos, retraso, cierra
        self.q = None

    # --- las curvas, una sola vez
    def _curva(self, n):
        k = [(t + (RETRASO.get(n, 0) * self.retraso if not self.ciclo else 0), np.atleast_1d(np.asarray(p[n], float))) for t, p in self.claves if n in p]
        ks, vs = np.array([x[0] for x in k]), np.array([x[1] for x in k])
        if self.ciclo:
            ks, vs = np.concatenate([ks - self.T, ks, ks + self.T]), np.concatenate([vs] * 3)
        if n in ("m", "l"):                                       # por arcos: alrededor del hombro, o del medio de los dos si van las dos manos juntas
            c = (V(0, -.02, .78) if self.dos_manos else V(-.10 if n == "m" else .10, -.02, .79))
            r = vs - c
            largo = np.linalg.norm(r, axis=1, keepdims=True)
            d = _hermite(self.g, ks, r / largo)
            a = c + d / np.linalg.norm(d, axis=1, keepdims=True) * _hermite(self.g, ks, largo)
        elif n in ("h", "ec", "ea", "lh"):
            a = _hermite(self.g, ks, vs / np.linalg.norm(vs, axis=1, keepdims=True))
        else:
            a = _hermite(self.g, ks, vs)
        a = _suaviza(a, SUAVE.get(n, .022) * (2.2 if self.ciclo else 1))
        return a

    def _preparar(self):
        self.g = np.arange(-MARGEN, self.T + MARGEN + PASO, PASO)
        self.q = {n: self._curva(n) for n in {n for _, p in self.claves for n in p}}
        k = np.array([x[0] for x in self.avance], float)
        self.entra = _suaviza(_hermite(self.g, k, np.array([[x[1]] for x in self.avance], float)), .024)[:, 0]
        self.baja = np.zeros(len(self.g))
        self.codo, self.nudillos = {}, {}
        cuadros = np.arange(int(round(self.T * 30)) + 1) / 30
        for t in self.firmes:                                      # el impacto cae justo en uno
            cuadros[np.argmin(np.abs(cuadros - t))] = t
        # la cadera baja lo que haga falta para que las dos piernas lleguen
        falta = np.array([self._piernas(t, medir=True) for t in cuadros])
        if falta.max() > 0:
            g = np.interp(self.g, cuadros, falta)
            n = int(.05 / PASO)
            g = np.max(np.stack([np.roll(np.pad(g, n, mode="edge"), j)[n:-n] for j in range(-n, n + 1, 3)]), 0)
            self.baja = _suaviza(g[:, None], .022)[:, 0]
        self._despegar(cuadros)
        self._codos(cuadros)

    def _despegar(self, cuadros):
        """La mano nunca pasa pegada al hombro: ahí el brazo no sabe para dónde doblar."""
        donde = {"m": [], "l": []}
        for t in cuadros:
            self.t = t
            P = Pose()
            self._tronco(P)
            for l, n in (("d", "m"), ("i", "l")):
                P.hijo(f"brazo_{l}")
                donde[n].append(P.h[f"brazo_{l}"] + V(0, self.y, 0))
        for n, c in donde.items():
            if n in self.q:
                c = np.stack([np.interp(self.g, cuadros, np.array(c)[:, e]) for e in range(3)], 1)
                r = self.q[n] - c
                largo = np.linalg.norm(r, axis=1, keepdims=True)
                self.q[n] = c + r / largo * (.185 + .022 * np.logaddexp(0, (largo - .185) / .022))

    def __getitem__(self, n):
        a = self.q[n]
        r = np.array([np.interp(self.t, self.g, a[:, c]) for c in range(a.shape[1])])
        return float(r[0]) if len(r) == 1 else r

    def pie(self, l, t):
        """Dónde está: (x, y, giro, alto, cuánto lleva del paso o None)."""
        a = V(*self.pies[l])
        for q, t0, t1, b, alto in self.pasos:
            if q != l or t < t0:
                continue
            b = V(*b)
            if t < t1:
                x = (t - t0) / (t1 - t0)
                e = x * x * x * (x * (6 * x - 15) + 10)
                return (*(a + (b - a) * e), alto * 16 * (x * (1 - x)) ** 2, x)
            a = b
        return (*a, 0.0, None)

    def _tronco(self, P):
        q, y = self, float(np.interp(self.t, self.g, self.entra))
        self.y = y
        pel = q["pel"]
        cad, tor = q["cad"], q["tor"]
        P.tronco(pos=pel + V(0, -y, -float(np.interp(self.t, self.g, self.baja))), cadera=cad, columna=tor * V(.42, .42, .5), pecho=tor * V(.58, .58, .5), cabeza=q["mira"], mirada=.88)
        for l, n in (("d", "hom"), ("i", "homi")):
            if n in self.q:
                h = q[n]
                P.hombro(l, h[0], h[1])

    def _piernas(self, t, medir=False, P=None):
        self.t = t
        if medir:
            P = Pose()
            self._tronco(P)
        falta = 0.0
        for l, s in (("d", -1), ("i", 1)):
            x, y, g, alto, va = self.pie(l, t)
            alza = self["t" + l] if "t" + l in self.q else 0.0
            if va is not None:                                   # despega por la punta y apoya con el talón
                alza = alza + 20 * np.sin(np.pi * min(va * 1.7, 1)) * min(alto / .04, 1) - 9 * np.sin(np.pi * np.clip((va - .45) / .55, 0, 1)) * min(alto / .04, 1)
            P.pierna(l, (x, y, alto), alza, g, rodilla=giro(Z, g * .75) @ V(s * .10, -1, .12))
            if medir:
                mu, fo = f"muslo_{l}", f"pie_{l}"
                Rz = giro(Z, g)
                # dónde tendría que estar el tobillo, aunque no llegue
                Rp = giro(Rz @ X, alza) @ Rz
                piv = (CAB[f"punta_{l}"] * [1, 1, 0] if alza > 0 else CAB[fo] * [1, 1, 0] + [0, E.TALON, 0]) - CAB[fo] * [1, 1, 0]
                to = V(x, y, 0) + Rz @ piv + Rp @ (V(0, 0, CAB[fo][2]) - piv) + V(0, 0, alto)
                d = to - P.h[mu]
                largo, plano = E.LARGO_PIERNA * .975, np.hypot(d[0], d[1])
                falta = max(falta, -d[2] - np.sqrt(max(largo ** 2 - plano ** 2, 1e-4)))
        return falta

    # --- los codos: de todos los posibles en cada cuadro, el camino más corto que no atraviesa el tronco. Y el giro del antebrazo, sin que la cuenta pegue la vuelta
    def _codos(self, cuadros):
        ve = {"d": [], "i": []}
        for t in cuadros:
            P = self._pose(t, {}, {})
            for l in "di":
                ve[l].append(P.anota.get(l))
        firmes = {int(np.argmin(np.abs(cuadros - t))): t for t in self.firmes}
        if firmes:                                                # y justo ahí, por si no cae en un cuadro
            exactas = {i: self._pose(t, {}, {}).anota for i, t in firmes.items()}
        for l, r in ve.items():
            hay = [i for i, x in enumerate(r) if x is not None]
            if len(hay) < 2:
                continue
            c = np.array([r[i][0] for i in hay])                    # cuadro, candidato: hacia dónde sale el codo
            costo = np.array([r[i][1] for i in hay])
            for n, i in enumerate(hay):
                if i in firmes:
                    c[n], x = exactas[i][l]
                    costo[n] = np.where(np.arange(len(x)) == x.argmin(), 0, 1e6)
            vueltas = 2 if self.ciclo else 1
            c, costo = np.concatenate([c] * vueltas), np.concatenate([costo] * vueltas)
            suma, de = costo[0], []
            for i in range(1, len(c)):
                salto = np.arccos(np.clip(c[i] @ c[i - 1].T, -1, 1))
                todo = suma[None] + salto ** 2 * 6 + np.clip(salto - .35, 0, None) ** 2 * 200
                de.append(todo.argmin(1))
                suma = costo[i] + todo.min(1)
            j = [int(suma.argmin())]
            for d in de[::-1]:
                j.append(int(d[j[-1]]))
            polo = np.array([c[i][k] for i, k in enumerate(j[::-1])])[-len(hay):]
            fino = np.stack([np.interp(self.g, cuadros[hay], polo[:, e]) for e in range(3)], 1)
            fino = _suaviza(fino, .030)
            for i, t in firmes.items():
                k = np.exp(-.5 * ((self.g - t) / .035) ** 2)[:, None]
                p, x = exactas[i][l]
                fino = fino * (1 - k) + p[x.argmin()] * k
            self.codo[l] = fino
        self._munecas(cuadros, firmes)
        giros = {"d": [], "i": []}
        for t in cuadros:
            P = self._pose(t, self.codo, {})
            for l in "di":
                giros[l].append(P.giros.get(l, 0.0))
        self.giros = {}
        for l, a in giros.items():
            a = np.degrees(np.unwrap(np.radians(a)))
            medio = 50 if l == "d" else -75
            i = next(iter(firmes), None)
            a = a - 360 * np.round(((a[i] if i is not None else np.median(a)) - medio) / 360)
            self.enrosca = max(getattr(self, "enrosca", 0), float(np.abs(a - medio).max()))
            self.giros[l] = np.interp(self.g, cuadros, a)

    def _munecas(self, cuadros, firmes):
        """Hacia dónde van los nudillos. Cuando lo que empuña pasa por la línea del antebrazo, la mano se da vuelta: acá lo hace de a poco, que es girar la muñeca."""
        self.nudillos = {}
        PP = [self._pose(firmes.get(i, t), self.codo, {}) for i, t in enumerate(cuadros)]
        for l in "di":
            if any(l not in P.empuna for P in PP):
                continue
            s, a = (np.array([P.empuna[l][k] for P in PP]) for k in (0, 1))
            u = [unidad(np.cross(s[0], V(.31, .52, .8)))]
            for i in range(1, len(s)):                             # una referencia que acompaña a la hoja sin girar sobre ella
                e = np.cross(s[i - 1], s[i])
                n = np.linalg.norm(e)
                v = giro(e, np.degrees(np.arctan2(n, s[i - 1] @ s[i]))) @ u[-1] if n > 1e-9 else u[-1]
                u.append(unidad(v - s[i] * (v @ s[i])))
            u = np.array(u)
            w = np.cross(s, u)
            x, y = (a * u).sum(1), (a * w).sum(1)
            crudo, peso = np.unwrap(np.arctan2(y, x)), np.hypot(x, y) ** 2 + 1e-3
            for i in firmes:
                peso[i] = 1e4
            n = len(crudo)
            D2 = np.diff(np.eye(n), 2, axis=0) if n > 2 else np.zeros((1, n))
            D1 = np.diff(np.eye(n), 1, axis=0)
            an = np.linalg.solve(np.diag(peso) + 1.2 * D2.T @ D2 + .15 * D1.T @ D1, peso * crudo)
            self.nudillos[l] = u * np.cos(an)[:, None] + w * np.sin(an)[:, None]
        self.cuadros = cuadros

    def _pose(self, t, codo, giros):
        self.t = t
        P = PoseDePelea()
        P.sigue = {l: float(np.interp(t, self.g, a)) for l, a in giros.items()}
        P.grueso, P.polo = self.grueso, {l: np.array([np.interp(t, self.g, a[:, e]) for e in range(3)]) for l, a in codo.items()}
        P.nudillos = {l: np.array([np.interp(t, self.cuadros, a[:, e]) for e in range(3)]) for l, a in self.nudillos.items()}
        self._tronco(P)
        self._piernas(t, P=P)
        P.corre = V(0, -self.y, 0)
        self.viste(P, self)
        if self.cierra:
            self.cierra(P, self)
        else:
            P.faldas()
            P.vaina(False, (self["vuelo"] if "vuelo" in self.q else 0, 0))
        return P

    def __call__(self, t, T):
        if self.q is None:
            self._preparar()
        return self._pose(float(np.clip(t, 0, self.T)), self.codo, self.giros)


class PoseDePelea(Pose):
    """Anota los codos posibles la primera vez, y la segunda usa el que le digan. grueso: cuánto más ancha que una túnica es la ropa (la armadura japonesa)."""
    grueso, corre, suelo = 0.0, np.zeros(3), False

    def __init__(self):
        super().__init__()
        self.polo, self.anota, self._l, self.giros, self.sigue, self.nudillos, self.empuna = {}, {}, None, {}, {}, {}, {}

    def _nudillos(self, l, antebrazo, s, natural):
        self.empuna[l] = (s, antebrazo)
        if l in self.nudillos:
            d = self.nudillos[l]
            return unidad(d - s * np.dot(d, s))
        return super()._nudillos(l, antebrazo, s, natural)

    def brazo_mango(self, l, punto, codo, hoja, **k):
        """Como en Pose, pero si no llega no insiste: el brazo queda casi estirado hacia ahí. Insistiendo, un milímetro de más allá movía la mano un palmo."""
        punto, b = np.asarray(punto, float), f"brazo_{l}"
        self.hijo(b)
        tope = .965 * sum(_REP[b][3:])

        def cabe(m):
            v = m - self.h[b]
            n = np.linalg.norm(v)
            return self.h[b] + v * (tope - .02 * np.logaddexp(0, (tope - n) / .02)) / n if n > .5 * tope else m
        quiere = punto - .05 * unidad(punto - self.h[b])
        for _ in range(7):
            self.brazo(l, cabe(quiere), codo, hoja=hoja, **k)
            quiere = quiere + np.clip(cabe(quiere) + punto - self.mango(l) - quiere, -.06, .06) * .9
        self.brazo(l, cabe(quiere), codo, hoja=hoja, **k)
        self.cierra[l] = 1.0

    def _pronar(self, l, ang, seguir):
        self.giros[l] = ang
        if l in self.sigue:
            return (ang + 360 * np.round((self.sigue[l] - ang) / 360)) * seguir
        return super()._pronar(l, ang, seguir)

    def _hondo(self, q, grueso):
        return super()._hondo(q, grueso + self.grueso)

    def brazo(self, l, *a, **k):
        self._l = l
        super().brazo(l, *a, **k)

    def _codo_libre(self, a, m, l1, l2, codo):
        l = self._l
        if l in self.polo:
            return self.polo[l]
        eje, codo = unidad(m - a), np.asarray(codo, float)
        g = np.radians(np.arange(-180, 180, 6.0))[:, None]
        p = unidad(codo - eje * np.dot(codo, eje))
        p = p * np.cos(g) + np.cross(eje, p) * np.sin(g)
        d = np.clip(np.linalg.norm(m - a), abs(l1 - l2) * 1.02, (l1 + l2) * .9985)
        x = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
        c = a + (eje * x + p * np.sqrt(max(0, 1 - x * x))) * l1
        q1 = a + (c[:, None] - a) * np.linspace(.62, 1, 5)[:, None]
        q2 = c[:, None] + (a + eje * d - c)[:, None] * np.linspace(.1, .9, 6)[:, None]
        h = np.concatenate([self._hondo(q1.reshape(-1, 3), .018)[0].reshape(-1, 5), self._hondo(q2.reshape(-1, 3), .026)[0].reshape(-1, 6)], 1)
        costo = (np.clip(h + .02, 0, None) ** 2).sum(1) * 60 + (np.degrees(g[:, 0]) / 100) ** 2
        if self.suelo:                                            # ni el codo ni la manga por debajo del suelo
            costo = costo + np.clip(.05 - c[:, 2], 0, None) ** 2 * 4e3
        self.anota[l] = (p, costo)
        return p[int(np.argmin(costo))]


# ---------------------------------------------------------------- las posturas de la guardia
PIES = {"d": (-.072, .118, -32), "i": (.062, -.112, 6)}
G = dict(pel=(0, .006, -.066), cad=(5, -20, 0), tor=(5, -6, 0), mira=(6, 0, 0), hom=(0, 0), homi=(0, 0), ti=0, td=6)


def con(base, **k):
    return {**base, **k}


# cada manera: su guardia, cómo se visten los brazos y sus tres golpes {W, S, H, F, entra (cuánto se adelanta el pie), }
def _viste_escudo(P, q):
    P.escudo(q["e"] + P.corre, q["ec"], q["ea"])
    P.brazo_mango("d", q["m"] + P.corre, q["c"], q["h"])
    P.espada_en_mano(True)
    P.brazo_escudo(codo=_codo_escudo(P))


def _codo_escudo(P):
    c = P.R["escudo"] @ V(0, 1, 0)
    return unidad(c * .35 + V(.75, .10, -.85))


def _viste_suelto(P, q):
    P.brazo_mango("d", q["m"] + P.corre, q["c"], q["h"])
    P.espada_en_mano(True)
    P.brazo("i", q["l"] + P.corre, q["lc"], palma=q["lh"])
    P.mano("i", .62)


def _viste_lanza(P, q):
    P.escudo(q["e"] + P.corre, q["ec"], q["ea"])
    P.brazo_mango("d", q["m"] + P.corre, q["c"], q["h"])
    P.espada_en_mano(True, inclina=0)
    P.brazo_escudo(codo=_codo_escudo(P))


def _viste_dos(P, q):
    d, i = q["m"] + P.corre, q["l"] + P.corre
    P.brazo_mango("d", d, q["c"], i - d)
    z = P.espada_en_mano(True, inclina=0)
    P.brazo_mango("i", P.mango("d") + z * np.linalg.norm(i - d), q["lc"], z)


def _viste_sable(P, q):
    P.brazo_mango("d", q["m"] + P.corre, q["c"], q["h"])
    z = P.espada_en_mano(True, inclina=0)
    P.brazo_mango("i", P.mango("d") - z * .062, q["lc"], z)


def _viste_pico(P, q):
    """El cabo largo a dos manos, con la derecha arriba; ab: cuánto más abajo va la izquierda."""
    P.brazo_mango("d", q["m"] + P.corre, q["c"], q["h"])
    z = P.espada_en_mano(True, inclina=0)
    P.brazo_mango("i", P.mango("d") - z * q["ab"], q["lc"], z)


def _viste_martillo(P, q):
    """Como la espada sin escudo, con el cabo derecho en la mano: la cabeza va donde dice h."""
    _viste_suelto(P, q)
    P.espada_en_mano(True, inclina=0)


ESPADA = dict(
    entra=(.12, .31), viste=_viste_escudo,
    G=con(G, m=(-.199, -.150, .660), h=(-.20, -.34, .92), c=(-.62, .50, -.70), e=(.052, -.250, .650), ec=(.30, -1, .10), ea=(.05, .16, 1)),
    golpes=(
        # tajo de arriba, del hombro derecho a la cadera izquierda
        dict(lunge=.10,
             W=dict(pel=(-.016, .040, -.052), cad=(1, -38, 0), tor=(-7, -30, -7), mira=(4, 2, 0), hom=(14, 4), td=0, m=(-.170, .055, .975), h=(.10, .80, .60), c=(-.90, .10, .25), e=(.075, -.285, .700), ec=(.38, -1, .05), ea=(.0, .08, 1)),
             S=dict(m=(-.110, -.235, .945), h=(-.12, -.30, .95), c=(-.90, .05, .05)),
             H=dict(pel=(.010, -.058, -.092), cad=(11, 8, 0), tor=(15, 20, 6), mira=(9, 0, 0), hom=(3, 6), td=34, m=(-.015, -.330, .705), h=(.06, -.99, -.02), c=(-.85, .25, -.45), e=(.225, -.215, .640), ec=(.92, -.60, .05), ea=(.18, .22, 1)),
             F=dict(pel=(.014, -.056, -.098), cad=(13, 14, 0), tor=(19, 30, 8), hom=(0, 6), td=34, m=(.070, -.285, .545), h=(.52, -.62, -.58), c=(-.75, .35, -.55), e=(.250, -.205, .632), ec=(1, -.45, .0), ea=(.22, .24, 1))),
        # revés: sale de atrás del escudo y barre a la derecha, a la altura del cuello
        dict(lunge=.07,
             W=dict(pel=(.014, .030, -.070), cad=(9, 6, 0), tor=(5, 38, 5), mira=(6, 0, 0), hom=(5, 12), td=10, m=(.066, -.190, .760), h=(.75, .50, .42), c=(-.70, -.45, -.10), e=(.165, -.215, .640), ec=(.85, -.75, .05), ea=(.10, .16, 1)),
             S=dict(m=(-.010, -.310, .790), h=(.78, -.60, .15), c=(-.75, -.25, -.20)),
             H=dict(pel=(-.004, -.050, -.086), cad=(9, -22, 0), tor=(7, -12, -4), mira=(6, 0, 0), hom=(5, 2), td=24, m=(-.150, -.312, .766), h=(-.06, -1, .04), c=(-.80, .20, -.45), e=(.215, -.235, .650), ec=(.88, -.70, .05), ea=(.12, .20, 1)),
             F=dict(pel=(-.012, -.044, -.080), cad=(8, -33, 0), tor=(4, -34, -6), hom=(5, -4), td=16, m=(-.290, -.165, .780), h=(-.93, -.28, .22), c=(-.70, .50, -.50), e=(.190, -.260, .665), ec=(.75, -.80, .05), ea=(.10, .20, 1))),
        # estocada por encima del escudo, con todo el cuerpo atrás de la punta
        dict(lunge=.15,
             W=dict(pel=(-.012, .040, -.074), cad=(5, -38, 0), tor=(0, -24, 0), mira=(5, 0, 0), hom=(6, -4), td=0, m=(-.238, .035, .745), h=(.12, -.98, .16), c=(-.60, .75, -.10), e=(.050, -.285, .665), ec=(.24, -1, .05), ea=(.02, .10, 1)),
             S=dict(m=(-.165, -.175, .775), h=(.10, -1, .06), c=(-.75, .55, -.15)),
             H=dict(pel=(.006, -.082, -.106), cad=(13, 4, 0), tor=(11, 14, 0), mira=(8, 0, 0), hom=(7, 10), td=38, m=(-.055, -.352, .800), h=(.05, -1, .02), c=(-.80, .30, -.35), e=(.195, -.215, .625), ec=(.85, -.70, .05), ea=(.14, .20, 1)),
             F=dict(pel=(.008, -.080, -.106), cad=(13, 7, 0), tor=(11, 17, 0), hom=(6, 10), td=38, m=(-.060, -.335, .785), h=(.02, -1, .08), c=(-.80, .30, -.40), e=(.205, -.210, .622), ec=(.90, -.65, .05), ea=(.14, .20, 1)))))

SUELTO = dict(
    entra=(.14, .33), viste=_viste_suelto,
    G=con(G, m=(-.200, -.150, .680), h=(-.18, -.30, .93), c=(-.62, .50, -.70), l=(.118, -.205, .700), lc=(.70, .35, -.65), lh=(-.60, -.60, -.30)),
    golpes=(
        dict(lunge=.11,
             W=dict(pel=(-.018, .044, -.050), cad=(0, -40, 0), tor=(-8, -32, -8), mira=(4, 2, 0), hom=(15, 4), homi=(4, 8), td=0, m=(-.170, .060, .985), h=(.08, .84, .55), c=(-.90, .10, .25), l=(.060, -.285, .790), lc=(.80, .10, -.55), lh=(-.30, -.90, -.2)),
             S=dict(m=(-.110, -.235, .950), h=(-.12, -.30, .95), c=(-.90, .05, .05), l=(.130, -.220, .740)),
             H=dict(pel=(.010, -.062, -.096), cad=(12, 10, 0), tor=(16, 22, 6), mira=(9, 0, 0), hom=(3, 6), homi=(0, -8), td=36, m=(-.015, -.330, .690), h=(.06, -.99, -.04), c=(-.85, .25, -.45), l=(.250, .010, .560), lc=(.60, .75, -.30), lh=(-.70, -.10, -.6)),
             F=dict(pel=(.016, -.060, -.104), cad=(14, 16, 0), tor=(21, 33, 8), hom=(0, 6), homi=(0, -10), td=36, m=(.085, -.275, .530), h=(.55, -.58, -.60), c=(-.75, .35, -.55), l=(.262, .070, .545), lc=(.60, .75, -.30), lh=(-.70, -.10, -.6))),
        dict(lunge=.08,
             W=dict(pel=(.016, .032, -.072), cad=(9, 8, 0), tor=(5, 42, 6), mira=(6, 0, 0), hom=(6, 14), homi=(2, -6), td=10, m=(.075, -.185, .800), h=(.70, .55, .46), c=(-.70, -.45, -.10), l=(.240, .010, .590), lc=(.60, .70, -.40), lh=(-.8, 0, -.5)),
             S=dict(m=(-.005, -.310, .815), h=(.78, -.60, .18), c=(-.75, -.25, -.20), l=(.185, -.150, .700)),
             H=dict(pel=(-.004, -.054, -.088), cad=(9, -22, 0), tor=(7, -12, -4), mira=(6, 0, 0), hom=(5, 2), homi=(3, 6), td=24, m=(-.158, -.304, .770), h=(-.06, -1, .02), c=(-.80, .20, -.45), l=(.115, -.225, .715), lc=(.75, .30, -.55), lh=(-.5, -.6, -.3)),
             F=dict(pel=(-.014, -.046, -.080), cad=(8, -35, 0), tor=(4, -38, -6), hom=(5, -4), homi=(4, 10), td=16, m=(-.295, -.160, .790), h=(-.93, -.28, .25), c=(-.70, .50, -.50), l=(.060, -.260, .720), lc=(.80, .15, -.55), lh=(-.4, -.8, -.2))),
        # de costado y por abajo, a la pierna o a las costillas
        dict(lunge=.13,
             W=dict(pel=(-.018, .036, -.072), cad=(8, -42, 0), tor=(2, -34, -4), mira=(6, 0, 0), hom=(6, -8), homi=(3, 8), td=0, m=(-.255, .055, .800), h=(-.55, .66, .52), c=(-.55, .80, -.10), l=(.075, -.275, .720), lc=(.80, .15, -.55), lh=(-.4, -.8, -.2)),
             S=dict(m=(-.262, -.165, .690), h=(-.88, -.45, .05), c=(-.65, .70, -.20), l=(.150, -.200, .700)),
             H=dict(pel=(.008, -.066, -.122), cad=(16, 8, 0), tor=(14, 22, 6), mira=(10, 0, 0), hom=(0, 8), homi=(0, -8), td=38, m=(-.085, -.322, .620), h=(-.30, -.94, -.12), c=(-.85, .30, -.40), l=(.250, .010, .545), lc=(.60, .75, -.30), lh=(-.70, -.10, -.6)),
             F=dict(pel=(.016, -.062, -.120), cad=(16, 16, 0), tor=(14, 36, 8), hom=(0, 10), homi=(0, -10), td=38, m=(.075, -.268, .610), h=(.86, -.48, .10), c=(-.80, .20, -.45), l=(.262, .065, .535), lc=(.60, .75, -.30), lh=(-.70, -.10, -.6)))))

_ELC = (-.80, .35, -.50)
LANZA = dict(
    entra=(.06, .26), viste=_viste_lanza,
    G=con(G, m=(-.205, -.095, .695), h=(.02, -.34, .94), c=_ELC, e=(.052, -.255, .650), ec=(.30, -1, .10), ea=(.05, .14, 1)),
    golpes=(
        # la levanta por encima del hombro y la clava de arriba: el de su dibujo del mapa
        dict(lunge=.11,
             W=dict(pel=(-.012, .042, -.050), cad=(1, -36, 0), tor=(-6, -26, -5), mira=(4, 2, 0), hom=(14, 2), td=0, m=(-.212, .075, .970), h=(.06, -1, .06), c=(-.85, .50, .20), e=(.085, -.310, .705), ec=(.40, -1, .05), ea=(.04, .05, 1)),
             S=dict(m=(-.165, -.130, 1.005), h=(.08, -1, -.14), c=(-.88, .35, .15), e=(.150, -.345, .705)),
             H=dict(pel=(.006, -.066, -.090), cad=(12, 2, 0), tor=(13, 14, 4), mira=(9, 0, 0), hom=(8, 8), td=34, m=(-.085, -.328, .900), h=(.09, -1, -.33), c=(-.85, .20, .0), e=(.212, -.378, .690), ec=(.72, -.72, .05), ea=(.12, -.02, 1)),
             F=dict(pel=(.008, -.066, -.094), cad=(13, 5, 0), tor=(15, 18, 5), hom=(6, 8), td=34, m=(-.080, -.318, .868), h=(.09, -1, -.40), c=(-.85, .25, -.10), e=(.215, -.370, .685), ec=(.72, -.72, .05), ea=(.12, -.02, 1))),
        # por abajo, desde la cadera y subiendo
        dict(lunge=.14,
             W=dict(pel=(-.012, .040, -.076), cad=(7, -36, 0), tor=(4, -20, 0), mira=(6, 0, 0), hom=(0, -4), td=0, m=(-.228, .075, .630), h=(.08, -.98, .20), c=(-.75, .60, -.20), e=(.085, -.300, .680), ec=(.42, -.95, .05), ea=(.04, .05, 1)),
             S=dict(m=(-.195, -.135, .645), h=(.10, -1, .10), c=(-.80, .55, -.25), e=(.150, -.340, .690)),
             H=dict(pel=(.004, -.078, -.106), cad=(15, 0, 0), tor=(9, 10, 0), mira=(8, 0, 0), hom=(2, 8), td=38, m=(-.118, -.332, .700), h=(.10, -1, .12), c=(-.85, .40, -.35), e=(.212, -.378, .690), ec=(.72, -.72, .05), ea=(.12, -.02, 1)),
             F=dict(pel=(.004, -.076, -.106), cad=(15, 3, 0), tor=(9, 13, 0), hom=(2, 8), td=38, m=(-.120, -.318, .700), h=(.10, -1, .16), c=(-.85, .40, -.35), e=(.212, -.370, .688), ec=(.72, -.72, .05), ea=(.12, -.02, 1))),
        # engancha con el escudo, lo abre y clava bajo por el hueco
        dict(lunge=.08,
             W=dict(pel=(.008, .024, -.080), cad=(10, -30, 0), tor=(8, -10, 0), mira=(7, 0, 0), hom=(5, -2), td=6, m=(-.232, .020, .800), h=(.06, -.97, .24), c=(-.75, .60, -.05), e=(.020, -.330, .690), ec=(.10, -1, .05), ea=(-.02, .02, 1)),
             S=dict(m=(-.205, -.140, .815), h=(.08, -1, -.10), c=(-.80, .50, -.10), e=(.130, -.370, .690)),
             H=dict(pel=(.002, -.066, -.124), cad=(17, -2, 0), tor=(16, 8, 0), mira=(10, 0, 0), hom=(4, 8), td=32, m=(-.128, -.326, .735), h=(.10, -1, -.26), c=(-.85, .35, -.20), e=(.245, -.330, .675), ec=(.88, -.55, .05), ea=(.16, .02, 1)),
             F=dict(pel=(.002, -.066, -.126), cad=(17, 2, 0), tor=(17, 11, 0), hom=(4, 8), td=32, m=(-.128, -.314, .720), h=(.10, -1, -.30), c=(-.85, .35, -.25), e=(.255, -.315, .670), ec=(.92, -.50, .05), ea=(.16, .04, 1)))))

DOS = dict(
    entra=(.02, .22), viste=_viste_dos,
    G=con(G, cad=(5, -32, 0), tor=(5, -10, 0), m=(-.150, -.010, .560), l=(.010, -.268, .690), c=(-.60, .65, -.45), lc=(.65, .10, -.75)),
    golpes=(
        # se recoge a la cadera y sale derecho al pecho
        dict(lunge=.15,
             W=dict(pel=(-.008, .044, -.074), cad=(6, -46, 0), tor=(2, -18, 0), mira=(5, 0, 0), hom=(0, 0), homi=(0, 0), td=0, m=(-.172, .110, .545), l=(.000, -.150, .650), c=(-.60, .75, -.25), lc=(.75, .05, -.65)),
             S=dict(m=(-.150, -.020, .535), l=(.004, -.268, .640)),
             H=dict(pel=(.004, -.080, -.106), cad=(14, -22, 0), tor=(11, 2, 0), mira=(8, 0, 0), hom=(0, 8), homi=(3, 8), td=38, m=(-.125, -.115, .520), l=(.004, -.375, .630), c=(-.70, .65, -.35), lc=(.70, .20, -.70)),
             F=dict(pel=(.004, -.080, -.106), cad=(14, -20, 0), tor=(11, 4, 0), hom=(0, 8), homi=(3, 8), td=38, m=(-.126, -.103, .518), l=(.004, -.363, .627), c=(-.70, .65, -.35), lc=(.70, .20, -.70))),
        # a la cara, de abajo hacia arriba
        dict(lunge=.10,
             W=dict(pel=(-.006, .030, -.104), cad=(12, -44, 0), tor=(8, -16, 0), mira=(3, 0, 0), hom=(0, 0), homi=(0, 0), td=4, m=(-.172, .085, .500), l=(-.026, -.195, .560), c=(-.60, .75, -.25), lc=(.75, .05, -.65)),
             S=dict(m=(-.150, -.030, .520), l=(-.010, -.292, .645)),
             H=dict(pel=(.004, -.066, -.066), cad=(7, -22, 0), tor=(4, 0, 0), mira=(3, 0, 0), hom=(0, 8), homi=(8, 8), td=30, m=(-.122, -.112, .565), l=(.010, -.350, .745), c=(-.70, .65, -.35), lc=(.70, .20, -.70)),
             F=dict(pel=(.004, -.066, -.064), cad=(7, -20, 0), tor=(3, 2, 0), hom=(0, 8), homi=(8, 8), td=30, m=(-.124, -.102, .565), l=(.014, -.338, .757), c=(-.70, .65, -.35), lc=(.70, .20, -.70))),
        # molinete corto: la hoja sube por la derecha y cae de tajo, en diagonal
        dict(lunge=.09,
             W=dict(pel=(-.010, .036, -.056), cad=(2, -48, 0), tor=(-4, -26, -4), mira=(4, 0, 0), hom=(0, 0), homi=(6, 10), td=0, m=(-.178, .045, .570), l=(-.120, -.180, .785), c=(-.60, .75, -.25), lc=(.65, -.25, -.70)),
             S=dict(m=(-.165, -.030, .565), l=(-.075, -.275, .760), lc=(.65, -.10, -.75)),
             H=dict(pel=(.008, -.060, -.104), cad=(14, -14, 0), tor=(13, 12, 4), mira=(8, 0, 0), hom=(0, 6), homi=(2, 6), td=34, m=(-.140, -.105, .545), l=(.014, -.352, .618), c=(-.70, .65, -.35), lc=(.70, .15, -.70)),
             F=dict(pel=(.012, -.058, -.112), cad=(16, -6, 0), tor=(16, 22, 6), hom=(0, 6), homi=(2, 6), td=34, m=(-.146, -.100, .550), l=(.080, -.300, .505), c=(-.72, .60, -.30), lc=(.75, .30, -.60)))))

SABLE = dict(
    entra=(.07, .27), viste=_viste_sable, dos_manos=True, grueso=.012,
    G=con(G, m=(-.025, -.225, .665), h=(.02, -.46, .88), c=(-.80, .25, -.55), lc=(.80, .20, -.55)),
    golpes=(
        # de arriba, a la cabeza
        dict(lunge=.13,
             W=dict(pel=(-.004, .038, -.046), cad=(0, -26, 0), tor=(-8, -8, 0), mira=(5, 0, 0), hom=(14, 6), homi=(14, 6), td=0, m=(-.030, -.110, 1.045), h=(.04, .74, .68), c=(-.95, .05, .10), lc=(.95, .05, .10)),
             S=dict(m=(-.022, -.250, .995), h=(.02, -.25, .97), c=(-.95, .05, -.05), lc=(.95, .05, -.05)),
             H=dict(pel=(.004, -.070, -.090), cad=(12, -8, 0), tor=(13, 6, 0), mira=(8, 0, 0), hom=(3, 8), homi=(3, 8), td=36, m=(-.004, -.345, .755), h=(.0, -1, .02), c=(-.85, .25, -.45), lc=(.85, .25, -.45)),
             F=dict(pel=(.006, -.070, -.098), cad=(14, -4, 0), tor=(17, 8, 0), hom=(0, 6), homi=(0, 6), td=36, m=(.004, -.300, .620), h=(.03, -.86, -.50), c=(-.85, .25, -.45), lc=(.85, .25, -.45))),
        # al costado: gira la cadera y corta de izquierda a derecha
        dict(lunge=.09,
             W=dict(pel=(.014, .030, -.070), cad=(6, -2, 0), tor=(2, 30, 4), mira=(6, 0, 0), hom=(6, 10), homi=(6, -2), td=10, m=(.062, -.200, .850), h=(.46, .56, .68), c=(-.75, -.10, -.55), lc=(.80, .35, -.35)),
             S=dict(m=(.030, -.300, .830), h=(.72, -.46, .50), c=(-.80, .0, -.55), lc=(.80, .30, -.45)),
             H=dict(pel=(-.002, -.060, -.094), cad=(10, -22, 0), tor=(9, -4, -3), mira=(7, 0, 0), hom=(3, 6), homi=(3, 8), td=28, m=(-.040, -.328, .735), h=(-.06, -1, .02), c=(-.85, .25, -.45), lc=(.75, .20, -.60)),
             F=dict(pel=(-.012, -.054, -.092), cad=(10, -34, 0), tor=(9, -24, -5), hom=(2, 0), homi=(3, 12), td=22, m=(-.140, -.262, .650), h=(-.82, -.52, -.20), c=(-.75, .45, -.45), lc=(.65, -.05, -.75))),
        # sube de abajo a la izquierda, con el filo para arriba
        dict(lunge=.11,
             W=dict(pel=(.010, .026, -.096), cad=(14, 4, 0), tor=(12, 26, 6), mira=(6, 0, 0), hom=(0, 12), homi=(0, -4), td=8, m=(.080, -.230, .600), h=(.62, .10, -.55), c=(-.75, .05, -.60), lc=(.80, .45, -.30)),
             S=dict(m=(.045, -.305, .645), h=(.52, -.75, -.38), c=(-.80, .10, -.55), lc=(.80, .40, -.35)),
             H=dict(pel=(-.002, -.062, -.074), cad=(8, -20, 0), tor=(4, -4, -3), mira=(5, 0, 0), hom=(4, 6), homi=(4, 8), td=30, m=(-.030, -.322, .770), h=(-.04, -1, .12), c=(-.85, .20, -.40), lc=(.80, .20, -.50)),
             F=dict(pel=(-.010, -.052, -.058), cad=(3, -32, 0), tor=(-3, -20, -6), hom=(10, 2), homi=(10, 10), td=22, m=(-.100, -.262, .915), h=(-.46, -.42, .80), c=(-.90, .20, -.20), lc=(.80, -.10, -.50)))))

# el del minero: el cabo es largo y la cabeza pesa, así que la carga es amplia y el golpe termina clavado
PICO = dict(
    entra=(.05, .25), viste=_viste_pico, dos_manos=True,
    G=con(G, m=(-.066, -.215, .700), h=(-.10, -.34, .93), ab=.112, c=(-.75, .30, -.55), lc=(.75, .25, -.60)),
    golpes=(
        # lo alza por encima de la cabeza y lo clava adelante, a la altura del pecho
        dict(lunge=.12,
             W=dict(pel=(-.006, .040, -.044), cad=(0, -30, 0), tor=(-9, -10, 0), mira=(5, 0, 0), hom=(14, 6), homi=(14, 6), td=0, m=(-.070, -.090, 1.050), h=(-.06, .86, .50), ab=.092, c=(-.95, .05, .10), lc=(.95, .05, .05)),
             S=dict(m=(-.040, -.350, 1.000), h=(-.02, .0, 1), ab=.075, c=(-.95, .05, -.05), lc=(.95, .05, -.05)),
             H=dict(pel=(.004, -.068, -.094), cad=(13, -8, 0), tor=(15, 6, 0), mira=(9, 0, 0), hom=(3, 8), homi=(3, 8), td=36, m=(-.010, -.400, .735), h=(.0, -.99, .06), ab=.085, c=(-.85, .25, -.45), lc=(.85, .25, -.45)),
             F=dict(pel=(.006, -.068, -.104), cad=(15, -4, 0), tor=(20, 8, 0), hom=(0, 6), homi=(0, 6), td=36, m=(-.004, -.322, .650), h=(.03, -.92, -.38), ab=.085, c=(-.85, .25, -.45), lc=(.85, .25, -.45))),
        # de costado, a las costillas, viniendo de su derecha
        dict(lunge=.10,
             W=dict(pel=(-.014, .036, -.062), cad=(5, -42, 0), tor=(-2, -28, -4), mira=(6, 0, 0), hom=(6, -4), homi=(4, 10), td=0, m=(-.190, -.105, .800), h=(-.66, .58, .48), ab=.100, c=(-.70, .55, -.30), lc=(.75, -.10, -.55)),
             S=dict(m=(-.150, -.260, .790), h=(-.88, -.42, .24), ab=.095, c=(-.80, .40, -.30), lc=(.80, .10, -.50)),
             H=dict(pel=(.006, -.062, -.104), cad=(13, 4, 0), tor=(12, 14, 4), mira=(8, 0, 0), hom=(2, 8), homi=(0, -4), td=36, m=(-.040, -.335, .715), h=(-.12, -.99, .06), ab=.090, c=(-.85, .30, -.40), lc=(.80, .25, -.45)),
             F=dict(pel=(.014, -.058, -.106), cad=(13, 14, 0), tor=(13, 30, 6), hom=(0, 10), homi=(0, -8), td=36, m=(.045, -.285, .655), h=(.68, -.72, .02), ab=.090, c=(-.80, .15, -.50), lc=(.70, .60, -.35))),
        # de sobre el hombro izquierdo, cruzado y para abajo
        dict(lunge=.09,
             W=dict(pel=(.014, .030, -.056), cad=(3, -2, 0), tor=(-3, 26, 6), mira=(6, 0, 0), hom=(10, 12), homi=(8, -4), td=10, m=(.050, -.170, .960), h=(.52, .66, .52), ab=.095, c=(-.80, -.15, -.40), lc=(.80, .35, -.25)),
             S=dict(m=(.020, -.290, .910), h=(.44, -.38, .80), ab=.092, c=(-.85, .0, -.40), lc=(.80, .30, -.40)),
             H=dict(pel=(-.002, -.060, -.098), cad=(12, -18, 0), tor=(13, -2, -3), mira=(8, 0, 0), hom=(3, 6), homi=(3, 8), td=30, m=(-.040, -.332, .740), h=(-.08, -.99, .06), ab=.088, c=(-.85, .25, -.45), lc=(.80, .20, -.50)),
             F=dict(pel=(-.008, -.056, -.102), cad=(13, -28, 0), tor=(17, -16, -5), hom=(0, 2), homi=(2, 10), td=26, m=(-.095, -.290, .630), h=(-.42, -.80, -.38), ab=.088, c=(-.80, .40, -.45), lc=(.75, .05, -.60)))))

# el de la maza y el martillo de una mano: sólo sus golpes. Esperar, cubrirse y caer, como el que no lleva escudo
MARTILLO = con(SUELTO, viste=_viste_martillo, golpes=(
    # cae a plomo, como sobre el yunque: el codo sube, la cabeza queda atrás y termina corto
    {**SUELTO["golpes"][0],
     "W": con(SUELTO["golpes"][0]["W"], m=(-.185, .030, 1.000), h=(.02, .92, .34)),
     "S": con(SUELTO["golpes"][0]["S"], m=(-.140, -.200, .985), h=(-.02, .05, 1)),
     "H": con(SUELTO["golpes"][0]["H"], m=(-.050, -.332, .770), h=(.02, -.98, .16)),
     "F": con(SUELTO["golpes"][0]["F"], m=(-.030, -.320, .680), h=(.05, -.95, -.30), tor=(20, 26, 6), cad=(14, 12, 0))},
    SUELTO["golpes"][1],
    # de afuera hacia adentro, a la sien
    {**SUELTO["golpes"][2],
     "W": con(SUELTO["golpes"][2]["W"], pel=(-.018, .038, -.056), cad=(4, -42, 0), hom=(9, -4), m=(-.255, .035, .880), h=(-.52, .68, .50)),
     "S": con(SUELTO["golpes"][2]["S"], m=(-.225, -.190, .885), h=(-.75, -.20, .62)),
     "H": con(SUELTO["golpes"][2]["H"], pel=(.008, -.064, -.098), cad=(12, 8, 0), m=(-.080, -.328, .820), h=(-.15, -.95, .28)),
     "F": con(SUELTO["golpes"][2]["F"], pel=(.016, -.060, -.100), cad=(12, 16, 0), m=(.045, -.290, .725), h=(.62, -.76, .12))}))

MANERAS = {"": ESPADA, "suelto": SUELTO, "lanza": LANZA, "dos": DOS, "sable": SABLE, "pico": PICO, "martillo": MARTILLO}
SOLO_GOLPES = ("martillo",)


# ---------------------------------------------------------------- los golpes
def _pies_en(b, D):
    """Dónde quedan los pies en el impacto: el de adelante entra lo del golpe; el de atrás acompaña sólo si el rival está lejos."""
    return {"i": (PIES["i"][0], PIES["i"][1] - D - b["lunge"], PIES["i"][2]), "d": (PIES["d"][0], PIES["d"][1] - (D if D > .16 else 0), PIES["d"][2] + 8)}


def _claves(b, t):
    """Las posturas de un golpe que pega en t."""
    return [(t - .190, b["W"]), (t - .070, b["S"]), (t, b["H"]), (t + .080, b["F"])]


def atacar(k, j, D):
    b = k["golpes"][j]
    T, en = .95, _pies_en(b, D)
    lejos = D > .16
    pasos = [("d", .015, .150, en["d"], .030)] if lejos else []
    pasos += [("i", .130 if lejos else .110, .305, en["i"], .042), ("i", .520, .690, PIES["i"], .030)]
    pasos += [("d", .640, .820, PIES["d"], .026)] if lejos else []
    pasos.sort(key=lambda p: p[1])
    if not lejos:                                                # gira sobre la punta, sin moverse
        en["d"] = PIES["d"]
    return Clip(T, [(-.10, k["G"]), (0, k["G"]), *_claves(b, GOLPE), (.62, _entre(b["F"], k["G"], .72)), (.84, k["G"]), (T + .1, k["G"])], PIES, pasos, k["viste"],
                avance=((-.1, 0), (0, 0), (.13, D * .30), (GOLPE - .12, D - .02), (GOLPE - .03, D), (.50, D), (.80, 0), (1.05, 0)), grueso=k.get("grueso", 0), dos_manos=k.get("dos_manos", False), firmes=(GOLPE,))


def _entre(a, b, x):
    """Camino a b, sólo en lo que las dos dicen."""
    return {n: np.asarray(a[n], float) * (1 - x) + np.asarray(b[n], float) * x for n in a if n in b}


def sigue(k, i, j, D):
    a, b = k["golpes"][i], k["golpes"][j]
    pa, pb = _pies_en(a, D), _pies_en(b, D)
    if D <= .16:
        pa["d"] = pb["d"] = PIES["d"]
    # lo recoge pasando por delante del cuerpo, cubierto, y vuelve a cargar
    medio = _entre(_entre(a["F"], k["G"], .62), b["W"], .30)
    medio = {n: v for n, v in medio.items() if n in ("m", "h", "e", "ec", "ea", "l", "c", "lc", "lh")}
    if "h" in medio:                                              # la hoja vuelve por arriba: por el camino corto pasaría por adentro de él
        medio["m"] = medio["m"] + V(-.03, -.075, -.02)
        medio["h"] = unidad(unidad(k["G"]["h"]) + .5 * unidad(b["W"]["h"]))
    return Clip(SIGUE, [*_claves(a, 0), (.215, medio), *_claves(b, SIGUE)], pa, [("i", .345, .545, pb["i"], .036)], k["viste"], avance=((-.12, D - .02), (-.03, D), (.1, D), (.27, D - .035), (.36, D - .035), (SIGUE - .12, D - .02), (SIGUE - .03, D), (SIGUE + .1, D)),
                grueso=k.get("grueso", 0), dos_manos=k.get("dos_manos", False), firmes=(0, SIGUE))


# ---------------------------------------------------------------- esperar el hueco
def guardia(k, alta=False):
    """No está quieto: cambia el peso, gana un palmo de terreno y lo devuelve, y en el medio amaga. alta: con el arma arriba, y se corre de costado."""
    g = k["G"]
    T, w = 3.2, k["golpes"][0]["W"]
    if alta:
        w2 = k["golpes"][2 if k is LANZA else 0]["W"]
        g = con(_entre(g, w2, .55), pel=(0, .012, -.080), cad=(6, -26, 0), tor=(3, -12, 0), mira=(6, 0, 0), td=8, ti=0)
        w = k["golpes"][1]["W"]
    mas = lambda q, **d: con(q, **{n: np.asarray(q[n], float) + V(*np.atleast_1d(np.asarray(v, float))) for n, v in d.items() if n in q})
    lado = .034 if alta else 0
    ade = 0 if alta else .036
    amago = con(_entre(g, w, .30), pel=np.asarray(g["pel"]) + V(lado * .6, -ade * .8 - .012, -.018), mira=(7, 0, 0))
    claves = [(0, mas(g, pel=(-.006, .004, .003), tor=(1, 0, -1), e=(0, 0, .004), m=(0, 0, .004), l=(0, 0, .004))),
              (.55, mas(g, pel=(lado * .5 + .006, -ade * .4, -.008), cad=(1, 3, 0), tor=(-1, -2, 1), e=(.006, -.010, .010), m=(.004, -.008, -.004), h=(.03, 0, .02), l=(.004, -.010, .008))),
              (1.10, mas(g, pel=(lado, -ade, -.004), tor=(1, 2, 0), e=(-.004, -.014, .002), m=(0, -.012, .006), h=(-.02, 0, 0), l=(0, -.012, .004))),
              (1.40, amago),
              (1.68, mas(g, pel=(lado, -ade - .010, -.016), cad=(1, 5, 0), tor=(2, 6, 0), e=(.004, -.020, .004), m=(.012, -.030, -.004), l=(.006, -.022, 0))),
              (2.15, mas(g, pel=(lado * .5 + .004, -ade * .5, -.004), cad=(0, 2, 0), e=(-.004, -.004, -.004), m=(-.004, 0, -.006), l=(-.004, 0, -.006))),
              (2.70, mas(g, pel=(-.010, .006, -.010), cad=(-1, -3, 0), tor=(-1, -3, -1), e=(.004, .004, .008), m=(-.004, .008, .002), l=(.004, .006, .006)))]
    d, i = PIES["d"], PIES["i"]
    di, ii = (d[0] + lado, d[1] - ade, d[2]), (i[0] + lado, i[1] - ade, i[2])
    primero, segundo = ("d", "i") if alta else ("i", "d")
    hasta = {"d": di, "i": ii}
    return Clip(T, claves, PIES, [(primero, .28, .54, hasta[primero], .020), (segundo, .66, .92, hasta[segundo], .020), (segundo, 1.90, 2.16, PIES[segundo], .020), (primero, 2.30, 2.58, PIES[primero], .020)],
                k["viste"], ciclo=True, grueso=k.get("grueso", 0), dos_manos=k.get("dos_manos", False))


# ---------------------------------------------------------------- recibir
_TAPA = {      # cómo lo recibe, cómo cede y con qué contesta
    "": (dict(e=(.014, -.282, .770), ec=(.08, -1, .24), ea=(.02, .22, 1), m=(-.222, -.050, .690), h=(-.26, -.12, .95)), dict(e=(.026, -.212, .744), ec=(.22, -1, .38), ea=(.10, .34, 1), m=(-.228, -.004, .672), h=(-.38, .16, .90)),
         dict(e=(.020, -.352, .705), ec=(.10, -1, .02), ea=(.02, .04, 1), m=(-.226, -.020, .730), h=(-.10, -.40, .90))),
    "suelto": (dict(m=(-.105, -.275, .850), h=(.86, -.22, .42), l=(.085, -.215, .800), lh=(-.5, -.8, 0)), dict(m=(-.100, -.205, .815), h=(.90, .08, .38), l=(.110, -.150, .770), lh=(-.5, -.8, 0)),
               dict(m=(-.150, -.290, .760), h=(.10, -.88, .46), l=(.150, -.140, .660), lh=(-.6, -.6, -.3))),
    "pico": (dict(m=(-.120, -.250, .840), h=(-.90, -.16, .42), ab=.150), dict(m=(-.116, -.205, .820), h=(-.88, -.02, .46), ab=.150), dict(m=(-.075, -.305, .765), h=(-.30, -.80, .52), ab=.120)),
    "dos": (dict(m=(-.178, -.150, .620), l=(.085, -.285, .840)), dict(m=(-.182, -.095, .625), l=(.092, -.225, .820)), dict(m=(-.150, -.130, .600), l=(.030, -.345, .720))),
    "sable": (dict(m=(-.100, -.262, .880), h=(.92, -.14, .34)), dict(m=(-.100, -.205, .850), h=(.92, .10, .34)), dict(m=(-.050, -.310, .770), h=(.10, -.90, .42))),
}
_TAPA["lanza"] = tuple(con(x, m=y, h=z) for x, y, z in zip(_TAPA[""], ((-.226, -.050, .700), (-.232, -.008, .690), (-.226, -.050, .700)), ((.0, -.20, .97), (-.04, .0, 1), (.02, -.50, .85))))


def cubrirse(k, manera):
    """El golpe llega en 0,13: lo recibe con el escudo o con el asta, cede lo que empuja, y contesta con un envión."""
    T, g = .75, k["G"]
    t0, t1, t2 = _TAPA[manera]
    claves = [(-.1, g), (0, g), (.115, con(t0, pel=(0, -.004, -.088), cad=(10, -26, 0), tor=(8, -10, 0), mira=(8, 0, 0), hom=(4, 0), td=0)),
              (.185, con(t1, pel=(.002, .046, -.104), cad=(4, -31, 0), tor=(2, -20, 0), mira=(4, -4, 0), hom=(4, 0), td=0)),
              (.330, con(t2, pel=(.004, -.030, -.086), cad=(10, -16, 0), tor=(8, 0, 0), mira=(7, 0, 0), hom=(2, 0), td=14)), (.62, g), (T + .1, g)]
    return Clip(T, claves, PIES, [("d", .13, .25, (PIES["d"][0] - .012, PIES["d"][1] + .045, PIES["d"][2]), .018), ("d", .44, .60, PIES["d"], .018)], k["viste"], grueso=k.get("grueso", 0), dos_manos=k.get("dos_manos", False))


def golpeado(k, retrocede):
    """No llegó a cubrirse. Ceden primero el pecho y la cabeza, que se queda atrás; la cadera después. retrocede: con dos pasos para no caerse."""
    g = k["G"]
    T = 1.0 if retrocede else .70
    c = lambda x: con({n: np.asarray(g[n], float) + V(*np.atleast_1d(np.asarray(d, float))) * x for n, d in dict(m=(-.050, .070, -.050), h=(-.40, -.05, -.40), e=(.090, .070, -.030), ec=(.50, .15, .10), ea=(.20, -.02, 0), l=(.070, .080, -.060)).items() if n in g})
    if retrocede:
        claves = [(-.1, g), (0, g), (.075, con(c(.7), pel=(.004, .034, -.070), cad=(-4, -14, 0), tor=(-14, 14, 6), mira=(-10, 16, 5), hom=(4, -6), td=0)),
                  (.20, con(c(1.0), pel=(.008, .110, -.088), cad=(-4, -10, 2), tor=(-10, 20, 6), mira=(2, 22, 5), hom=(2, -6), td=0)),
                  (.36, con(c(.7), pel=(.006, .150, -.112), cad=(12, -16, 0), tor=(16, 6, 2), mira=(14, 8, 0), hom=(0, 0), td=10)), (.58, con(c(.2), pel=(0, .120, -.082), cad=(7, -20, 0), tor=(7, -4, 0), mira=(7, 0, 0), td=6)), (.90, g), (T + .1, g)]
        d, i = PIES["d"], PIES["i"]
        pasos = [("d", .05, .18, (d[0] - .012, d[1] + .135, d[2]), .034), ("i", .19, .32, (i[0], i[1] + .115, i[2]), .030), ("i", .56, .71, i, .026), ("d", .72, .88, d, .026)]
    else:
        claves = [(-.1, g), (0, g), (.070, con(c(.8), pel=(.010, .024, -.076), cad=(2, -6, 2), tor=(2, 26, 10), mira=(2, 28, 9), hom=(4, -8), td=0)),
                  (.160, con(c(1.0), pel=(.016, .036, -.094), cad=(6, -4, 3), tor=(12, 24, 11), mira=(12, 24, 8), hom=(0, -6), td=2)),
                  (.32, con(c(.4), pel=(.006, .014, -.084), cad=(8, -16, 0), tor=(10, 4, 2), mira=(10, 6, 0), hom=(0, 0), td=8)), (.56, g), (T + .1, g)]
        pasos = [("i", .06, .18, (PIES["i"][0] + .022, PIES["i"][1] + .030, 14), .020), ("i", .36, .52, PIES["i"], .020)]
    return Clip(T, claves, PIES, pasos, k["viste"], grueso=k.get("grueso", 0), dos_manos=k.get("dos_manos", False))


# ---------------------------------------------------------------- morir
class Caida(Clip):
    """Como un Clip, pero los pies se arrastran, las manos van con el pecho y nunca por debajo del suelo, y el arma se suelta y cae sola.
    Partes propias: fd y fi, dónde está cada pie (x, y, alto); gd y gi, su giro y su vuelco; rd y ri, para dónde va la rodilla; cue, la cabeza respecto del pecho; ac, cuánto está acostado."""

    funda = (0, 0)

    def __init__(self, dura, claves, k, suelta, cae):
        g = k["G"]
        self.k, self.suelta, self.cae = k, suelta, cae
        antes = dict(pel=g["pel"], cad=g["cad"], tor=g["tor"], cue=(4, 24, 0), fd=(*PIES["d"][:2], 0), fi=(*PIES["i"][:2], 0), gd=(PIES["d"][2], 0), gi=(PIES["i"][2], 0), td=6, ti=0, rd=(-.55, -1, .12), ri=(.2, -1, .12), ac=0)
        super().__init__(dura, [(-.1, antes), (0, antes), *claves], PIES, [], None, grueso=k.get("grueso", 0), dos_manos=False)

    def _preparar(self):
        # las manos parten de la guardia, y desde ahí van en los ejes del pecho
        g = self.k["G"]
        self.g, self.t = np.arange(-MARGEN, self.T + MARGEN + PASO, PASO), 0.0
        P = Pose()
        P.tronco(pos=g["pel"], cadera=g["cad"], columna=np.asarray(g["tor"]) * V(.42, .42, .5), pecho=np.asarray(g["tor"]) * V(.58, .58, .5))
        al = lambda p: CAB["pecho"] + P.R["pecho"].T @ (np.asarray(p, float) - P.h["pecho"])
        gira = lambda v: P.R["pecho"].T @ unidad(np.asarray(v, float))
        l = al(g["l"]) if "l" in g else al(np.asarray(g["e"]) + V(-.03, .04, 0)) if "e" in g else al(np.asarray(g["m"]) - unidad(np.asarray(g["h"], float)) * .06)
        h = g["h"] if "h" in g else np.asarray(g["l"]) - np.asarray(g["m"])
        for q in self.claves[:2]:
            q[1].update(m=al(g["m"]), h=gira(h), c=gira(g["c"]), l=l, lc=gira(g.get("lc", (.75, .1, -.8))), lh=gira((-.5, -.6, -.6)))
            if "e" in g:
                q[1].update(e=np.asarray(g["e"], float), ec=g["ec"], ea=g["ea"])
        super()._preparar()
        self._acostar_vaina()

    def _tronco(self, P):
        self.y = 0.0
        pel, cad, tor = self["pel"], self["cad"], self["tor"]
        P.tronco(pos=pel, cadera=cad, columna=tor * V(.42, .42, .5), pecho=tor * V(.58, .58, .5))
        Rc = cuerpo_rot(*self["cue"])
        P.R["cuello"] = P.R["pecho"] @ mezcla_rot(np.eye(3), Rc, .45)
        P.h["cabeza"] = P.h["cuello"] + P.R["cuello"] @ (CAB["cabeza"] - CAB["cuello"])
        P.R["cabeza"] = P.R["pecho"] @ Rc

    def _piernas(self, t, medir=False, P=None):
        if medir:
            return 0.0
        for l in "di":
            f, g = self["f" + l], self["g" + l]
            P.pierna(l, (f[0], f[1], max(f[2], 0)), self["t" + l], g[0], rodilla=self["r" + l], lado=g[1])

    def _despegar(self, cuadros):
        pass

    def _brazos(self, P):
        t = self.t
        R = P.R["pecho"]
        abre = float(suave(self.suelta - .04, self.suelta + .10, t))
        def en(n):
            p = P.punto("pecho", self[n])
            return V(p[0], p[1], .048 + .012 * np.logaddexp(0, (p[2] - .048) / .012))
        P.brazo_mango("d", en("m"), R @ self["c"], R @ self["h"])
        P.mano("d", 1 - .70 * abre)
        P.brazo("i", en("l"), R @ self["lc"], palma=R @ self["lh"])
        P.mano("i", .75 - .35 * abre)

    def _pose(self, t, codo, giros):
        self.t = t
        P = PoseDePelea()
        P.suelo = True
        P.sigue = {l: float(np.interp(t, self.g, a)) for l, a in giros.items()}
        P.grueso, P.polo = self.grueso, {l: np.array([np.interp(t, self.g, a[:, e]) for e in range(3)]) for l, a in codo.items()}
        P.nudillos = {l: np.array([np.interp(t, self.cuadros, a[:, e]) for e in range(3)]) for l, a in self.nudillos.items()}
        self._tronco(P)
        self._piernas(t, P=P)
        self._brazos(P)
        P.espada_en_mano(True, inclina=14 if self.k in (ESPADA, SUELTO) else 0)
        if "e" in self.q:
            R = P.escudo(self["e"] if t < .02 else P.mango("i") + V(0, 0, 0), self["ec"], self["ea"])
            P.h["escudo"] = P.mango("i") - R @ V(-.045, .036, -.004)
        if codo and self.nudillos and giros:                        # la última vuelta: ya se sabe todo, el arma y el escudo se sueltan
            for n, ts, dura, corre, alto in (("espada", self.suelta, *self.cae), *((("escudo", self.suelta + .10, .34, (.15, -.02), .030),) if "e" in self.q else ())):
                if t > ts:
                    if not hasattr(self, "solto"):
                        self.solto = {}
                    if n not in self.solto:
                        self.solto[n] = None
                        Q = self._pose(ts, codo, giros)
                        self.t = t
                        self.solto[n] = (Q.h[n].copy(), Q.R[n].copy())
                    h0, R0 = self.solto[n]
                    x = min((t - ts) / dura, 1)
                    if n == "espada":
                        z = unidad(R0[:, 2] * [1, 1, 0] + V(-.35, -.2, 0))
                        R1 = np.stack([unidad(np.cross(Z, z)), Z, z], 1)
                        R1[:, 0] = np.cross(R1[:, 1], R1[:, 2])
                    else:
                        a = unidad(R0[:, 2] * [1, 1, 0] + V(.1, .3, 0))
                        R1 = np.stack([np.cross(-Z, a), -Z, a], 1)
                    rebota = (.030 if n == "espada" else .022) * np.sin(np.pi * np.clip((t - ts - dura) / .16, 0, 1))
                    P.h[n] = V(*(h0[:2] + V(*corre) * (1 - (1 - x) ** 2)), h0[2] + (alto - h0[2]) * x * x + rebota)
                    P.R[n] = mezcla_rot(R0, R1, float(x ** 1.5)) @ giro(X, 3 * np.sin(np.pi * np.clip((t - ts - dura) / .22, 0, 1)))
        ac = float(np.clip(self["ac"], 0, 1))
        P.faldas(acostado=ac)
        P.capa(acostado=ac)
        P.vaina(False, tuple(ac * V(*self.funda)))
        return P

    def _acostar_vaina(self):
        """Tirado, la vaina queda sobre el suelo: ni clavada ni parada."""
        mejor = None
        for a in range(-90, 91, 15):
            for b in range(-90, 91, 15):
                self.funda = (a, b)
                P = self._pose(self.T, {}, {})
                z = (P.h["vaina"][2], (P.h["vaina"] + P.R["vaina"] @ E.VAINA_DIR * .42)[2])
                costo = np.clip(.02 - z[1], 0, None) * 20 + max(z[1] - .05, 0) * 2 + (abs(a) + abs(b)) / 900
                if mejor is None or costo < mejor[0]:
                    mejor = (costo, a, b)
        self.funda = mejor[1:]


def morir(k, cual):
    """1: el golpe vino de adelante y cae de espaldas. 2: de atrás, y cae de rodillas y de boca. 3: de su izquierda, y cae sobre el costado derecho. 4: de su derecha."""
    T = 1.7
    arma = ((.32, (-.16, -.05), .014) if cual != 2 else (.30, (-.17, -.14), .014))
    if cual == 1:
        q = [(.07, dict(pel=(.004, .030, -.074), cad=(-5, -14, 0), tor=(-18, 10, 4), cue=(14, 6, 0), fd=(-.072, .118, 0), td=0, m=(-.30, -.12, .80), h=(-.60, -.40, .60), l=(.27, -.17, .82), c=(-.6, .5, -.6), lc=(.7, .4, -.5), lh=(-.2, -.7, -.5), ac=0)),
             (.24, dict(pel=(.006, .095, -.120), cad=(-12, -6, 2), tor=(-12, 12, 4), cue=(-24, 0, 0), fd=(-.084, .250, .012), td=4, fi=(.066, -.112, 0), ti=0, m=(-.33, -.14, .76), l=(.30, -.18, .78))),
             (.34, dict(fd=(-.086, .262, 0))),
             (.48, dict(pel=(.010, .175, -.290), cad=(-28, 2, 3), tor=(14, 6, 2), cue=(22, 6, 4), fd=(-.090, .250, 0), td=22, fi=(.074, -.120, 0), ti=-6, rd=(-.75, -1, .25), ri=(.30, -1, .3), m=(-.30, -.16, .60), l=(.28, -.18, .62), ac=.2)),
             (.68, dict(pel=(.014, .270, -.455), cad=(-52, 6, 0), tor=(18, 2, 0), cue=(26, 6, 4), fd=(-.120, .110, 0), td=8, fi=(.088, -.175, .012), ti=-24, rd=(-.9, -.6, .8), ri=(.35, -.5, .9), m=(-.32, -.02, .62), l=(.31, -.02, .64), c=(-.6, .6, -.3), lc=(.6, .6, -.3), ac=.6)),
             (.86, dict(pel=(.014, .286, -.474), cad=(-86, 10, 0), tor=(1, 1, 0), cue=(-8, 10, 4), fd=(-.150, .060, 0), td=0, fi=(.100, -.190, .004), ti=-46, rd=(-1, -.3, .7), ri=(.5, -.1, 1), m=(-.36, .035, .70), l=(.35, .030, .74), c=(-.5, .4, -.2), lc=(.5, .4, -.2), lh=(.1, -1, .1), ac=1)),
             (.97, dict(pel=(.014, .286, -.464), cad=(-84, 10, 0), tor=(3, 1, 0), cue=(6, 16, 6))),
             (1.16, dict(pel=(.014, .286, -.473), cad=(-88, 10, 0), tor=(0, 1, 0), cue=(-2, 27, 9), fd=(-.215, -.030, 0), td=-14, fi=(.122, -.222, 0), ti=-66, gd=(-58, -40), gi=(26, 0), rd=(-1, -.1, .16), ri=(.7, -.1, .8), m=(-.375, .045, .68), l=(.37, .042, .73), lh=(.1, -1, 0))),
             (T + .1, dict(pel=(.014, .286, -.474), cad=(-88, 10, 0), tor=(0, 1, 0), cue=(-2, 31, 10), fd=(-.235, -.065, 0), td=-22, fi=(.134, -.247, 0), ti=-76, gd=(-62, -48), gi=(38, 0), rd=(-1, -.05, .06), ri=(1, -.1, .5), m=(-.378, .047, .68), h=(-.60, -.40, .60), l=(.374, .044, .73), c=(-.5, .4, -.2), lc=(.5, .4, -.2), lh=(.1, -1, 0), ac=1))]
    elif cual == 2:
        q = [(.07, dict(pel=(0, -.022, -.068), cad=(8, -16, 0), tor=(-16, -4, 0), cue=(-26, 6, 0), td=16, m=(-.27, -.07, .74), h=(-.55, -.50, .55), l=(.25, -.10, .76), c=(-.6, .6, -.5), lc=(.6, .6, -.5), lh=(-.2, -.7, -.5), ac=0)),
             (.24, dict(pel=(0, -.110, -.128), cad=(20, -8, 0), tor=(-4, 0, 0), cue=(-10, 4, 0), fi=(.066, -.250, .014), ti=0, fd=(-.074, .118, 0), td=40, m=(-.25, -.24, .72), l=(.24, -.26, .74))),
             (.33, dict(fi=(.068, -.262, 0))),
             (.50, dict(pel=(.002, -.160, -.270), cad=(20, 0, 0), tor=(14, 2, 0), cue=(16, 6, 4), fi=(.074, -.250, 0), ti=30, fd=(-.082, .120, 0), td=66, rd=(-.25, -1, -.6), ri=(.2, -1, -.3), m=(-.20, -.23, .60), l=(.19, -.25, .60), ac=.1)),
             (.68, dict(pel=(.004, -.225, -.318), cad=(38, 3, 0), tor=(16, 3, 2), cue=(10, 10, 4), fi=(.080, .010, .01), ti=74, fd=(-.088, .085, .0), td=80, rd=(-.2, -1, -.9), ri=(.2, -1, -.9), m=(-.21, -.30, .74), l=(.20, -.31, .76), c=(-.9, .3, -.2), lc=(.9, .3, -.2), ac=.4)),
             (.88, dict(pel=(.006, -.365, -.468), cad=(84, 6, 0), tor=(0, 2, 0), cue=(-14, 26, 4), fi=(.092, .150, .0), ti=92, fd=(-.100, .165, .0), td=94, rd=(-1, 0, .10), ri=(1, 0, .10), m=(-.235, -.165, .90), l=(.225, -.150, .93), c=(-1, .1, -.2), lc=(1, .1, -.2), lh=(0, -1, .2), h=(-.2, -.2, 1), ac=1)),
             (.99, dict(pel=(.006, -.378, -.458), cad=(82, 6, 0), tor=(3, 2, 0), cue=(-6, 40, 6))),
             (1.18, dict(pel=(.006, -.382, -.469), cad=(87, 6, 0), tor=(0, 2, 0), cue=(-6, 56, 6), fi=(.112, .172, 0), ti=100, fd=(-.112, .178, 0), td=100, gi=(20, 0), gd=(-22, 0), m=(-.245, -.120, .92), l=(.262, -.100, .84))),
             (T + .1, dict(pel=(.006, -.383, -.470), cad=(87, 6, 0), tor=(0, 2, 0), cue=(-6, 60, 6), fi=(.114, .173, 0), ti=102, fd=(-.114, .180, 0), td=102, gi=(24, 0), gd=(-26, 0), rd=(-1, 0, .10), ri=(1, 0, .10), m=(-.246, -.118, .92), h=(-.2, -.2, 1), l=(.266, -.095, .83), c=(-1, .1, -.2), lc=(1, .1, -.2), lh=(0, -1, .2), ac=1))]
    else:
        s = -1 if cual == 3 else 1                                  # para dónde cae: -1, a su derecha
        a, o = ("d", "i") if s < 0 else ("i", "d")                  # la pierna de ese lado, y la otra
        ma, mo, ca, co, ha, ho = ("m", "l", "c", "lc", "h", "lh") if s < 0 else ("l", "m", "lc", "c", "lh", "h")
        x0a, y0a, x0o, y0o = PIES[a][0], PIES[a][1], PIES[o][0], PIES[o][1]
        q = [(.07, {"pel": (s * .020, .006, -.074), "cad": (4, -20 - s * 6, s * 5), "tor": (4, -6 - s * 14, s * 20), "cue": (4, 10, -s * 20), ma: (s * .26, -.10, .72), mo: (-s * (.30 if s < 0 else .235), -.13, .79), ca: (s * .6, .5, -.6), co: (-s * .7, .3, -.4), ho: (0, -.6, -.6), "ac": 0}),
             (.24, {"pel": (s * .085, .010, -.128), "cad": (6, -14, s * 14), "tor": (6, -4, s * 14), "cue": (8, 6, s * 12), "f" + a: (x0a + s * .135, y0a * .8, .012), "t" + a: 0, "f" + o: (x0o, y0o, 0), "t" + o: 20, ma: (s * .30, -.13, .68), mo: (-s * .32, -.10, .78)}),
             (.33, {"f" + a: (x0a + s * .145, y0a * .8, 0)}),
             (.50, {"pel": (s * .170, .010, -.285), "cad": (8, -8, s * 30), "tor": (12, 0, -s * 6), "cue": (14, 6, s * 14), "f" + a: (x0a + s * .140, y0a * .7, 0), "t" + a: 24, "f" + o: (x0o + s * .02, y0o * .8, 0), "t" + o: 30, "r" + a: (s * .9, -1, -.2), "r" + o: (s * .2, -1, .1), ma: (s * .30, -.20, .70), mo: (-s * .18, -.24, .66), "ac": .15}),
             (.68, {"pel": (s * .265, .012, -.430), "cad": (2, -4, s * 58), "tor": (10, 2, s * 6), "cue": (8, 4, -s * 14), "f" + a: (s * .02, -.05, .0), "t" + a: 10, "g" + a: (s * 20, s * 40), "f" + o: (-s * .06, -.09, .0), "t" + o: 20, "g" + o: (0, s * 30), "r" + a: (s * .3, -1, -.1), "r" + o: (s * .2, -1, .3), ma: (s * .26, -.22, .84), mo: (-s * .10, -.27, .66), ca: (s * .4, -.5, -.8), co: (-s * .9, -.1, -.2), "ac": .6}),
             (.86, {"pel": (s * .305, .016, -.448), "cad": (-10, -2, s * 86), "tor": (6, 4, s * 2), "cue": (4, 6, s * 10), "f" + a: (-s * .105, -.085, .0), "t" + a: 10, "g" + a: (s * 10, s * 66), "f" + o: (-s * .125, -.130, .012), "t" + o: 16, "g" + o: (0, s * 58), "r" + a: (0, -1, 0), "r" + o: (0, -1, .5), ma: (s * .17, -.25, .90), mo: (-s * .03, -.25, .68), "ac": .95}),
             (.98, {"pel": (s * .307, .018, -.440), "cad": (-16, -2, s * 85), "tor": (3, 4, s * 0), "cue": (2, 0, -s * 4)}),
             (1.20, {"pel": (s * .308, .026, -.458), "cad": (-34, -2, s * 88), "tor": (-2, 0, 0), "cue": (-4, s * 14, s * 4), "f" + a: (-s * .135, -.060, .0), "t" + a: 14, "g" + a: (s * 4, s * 74), "f" + o: (-s * .100, -.135, .0), "t" + o: 14, "g" + o: (0, s * 60), ma: (s * .20, -.24, .86), mo: (-s * .10, -.17, .57), "ac": 1}),
             (T + .1, {"pel": (s * .308, .028, -.460), "cad": (-38, -2, s * 88), "tor": (-3, 0, 0), "cue": (-5, s * 18, s * 4), "f" + a: (-s * .138, -.056, .0), "t" + a: 14, "g" + a: (s * 4, s * 76), "f" + o: (-s * .102, -.132, .0), "t" + o: 14, "g" + o: (0, s * 62), "r" + a: (0, -1, 0), "r" + o: (0, -1, .5),
                       ma: (s * .20, -.24, .86), mo: (-s * .11, -.165, .56), ca: (s * .4, -.5, -.8), co: (-s * .45, .45, -.8), "h": (-.3, -.5, .8), "lh": (0, -1, .2), "ac": 1})]
    return Caida(T, q, k, {1: .20, 2: .34, 3: .24, 4: .26}[cual], arma)


def clips():
    r = {}
    for manera, k in MANERAS.items():
        fin = "__" + manera if manera else ""
        for q, D in zip(("", "_l"), k["entra"]):
            for i in range(3):
                r[f"atacar_{i + 1}{q}{fin}"] = (atacar(k, i, D), .95)
                for j in range(3):
                    if i != j:
                        r[f"sigue_{i + 1}{j + 1}{q}{fin}"] = (sigue(k, i, j, D), SIGUE)
        if manera in SOLO_GOLPES:
            continue
        lista = {"guardia-loop": guardia(k), "guardia_2-loop": guardia(k, True), "cubrirse": cubrirse(k, manera), "golpeado": golpeado(k, False), "golpeado_2": golpeado(k, True),
                 "morir": morir(k, 1), "morir_2": morir(k, 2), "morir_3": morir(k, 3), "morir_4": morir(k, 4)}
        for n, c in lista.items():
            b, l = n.removesuffix("-loop"), "-loop" if n.endswith("-loop") else ""
            r[f"{b}{fin}{l}"] = (c, c.T)
    return r


# ---------------------------------------------------------------- tirar
def otra_postura(tira, baja, ancho, gira=0.0):
    """El mismo tiro plantado de otra manera: la cadera más abajo y los pies más o menos abiertos. De la cintura para arriba va todo junto, así que la puntería no cambia."""
    def fn(t, T):
        P = tira(t, T)
        for n in P.h:
            if n != "raiz":
                P.h[n] = P.h[n] - V(0, 0, baja)
        for l, s in (("d", 1), ("i", -1)):
            f = P.h[f"pie_{l}"]
            P.pierna(l, (f[0] - s * .012, f[1] + s * ancho, 0), 8 if s > 0 and baja > .03 else 0, {"d": -46, "i": -2}[l] + gira, rodilla=({"d": -.6, "i": .12}[l], -1, .1))
        P.faldas()
        return P
    return fn


JABALINA = .60                     # cuándo sale de la mano


def jabalina(cual):
    """La echa atrás con todo el costado, da el paso y la suelta por encima del hombro. cual: 0; 1, más agachado y con el paso más largo; 2, más derecho y de costado."""
    k, T = LANZA, 11 / 12
    g = k["G"]
    z, largo, yaw = ((0, .125, 0), (-.028, .165, 4), (.010, .085, -8))[cual]

    def viste(P, q):
        P.escudo(q["e"], q["ec"], q["ea"])
        P.brazo_mango("d", q["m"], q["c"], q["h"])
        P.espada_en_mano(q.t < JABALINA or q.t > T - .05, inclina=0)
        P.brazo_escudo(codo=_codo_escudo(P))
    claves = [(-.1, g), (0, g),
              (.17, dict(pel=(-.006, .024, -.056 + z), cad=(2, -34 + yaw, 0), tor=(-4, -14, -4), hom=(8, 0), td=2, m=(-.232, .000, .905), h=(.04, -.92, .40), c=(-.75, .60, -.05), e=(.060, -.285, .690))),
              (.38, dict(pel=(-.014, .058, -.060 + z), cad=(-3, -46 + yaw, 0), tor=(-13, -34, -9), mira=(3, 0, 0), hom=(14, 2), td=8, m=(-.205, .128, .975), h=(.08, -1, .26), c=(-.75, .60, .30), e=(.055, -.325, .715), ec=(.22, -1, .02), ea=(.04, .04, 1))),
              (.52, dict(cad=(8, -10, 0), tor=(2, -4, 2), m=(-.150, -.130, 1.035), h=(.05, -1, .16), c=(-.85, .35, .25), e=(.130, -.345, .705))),
              (.60, dict(pel=(.006, -.076, -.086 + z), cad=(14, 4, 0), tor=(14, 18, 5), mira=(7, 0, 0), hom=(10, 8), td=30, m=(-.080, -.330, .945), h=(.02, -1, .02), c=(-.85, .20, .05), e=(.205, -.330, .680), ec=(.80, -.65, .05), ea=(.12, .02, 1))),
              (.70, dict(pel=(.010, -.082, -.094 + z), cad=(17, 10, 0), tor=(19, 26, 7), hom=(2, 8), td=32, m=(.000, -.300, .715), h=(.10, -.92, -.34), c=(-.80, .25, -.40), e=(.215, -.320, .672))),
              (.90, _entre(g, dict(m=(-.150, -.150, .700)), .3) | dict(pel=g["pel"], cad=g["cad"], tor=g["tor"])), (T + .1, g)]
    i = PIES["i"]
    return Clip(T, claves, PIES, [("i", .26, .50, (i[0], i[1] - largo, i[2]), .044), ("i", .72, .90, i, .026)], viste)


def tiros(ballesta, arco, T):
    """Tres maneras de plantarse para cada tiro; el momento en que sale es el mismo."""
    r = {}
    for n, tira in (("", ballesta), ("__arco", arco)):
        r[f"ballesta_2{n}"] = (otra_postura(tira, .050, .050), T)
        r[f"ballesta_3{n}"] = (otra_postura(tira, .012, -.030, 8), T)
    for i in range(3):
        r[f"ballesta{('', '_2', '_3')[i]}__jabalina"] = (jabalina(i), T)
    return r
