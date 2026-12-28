"""Esqueleto en numpy: de una pose descrita con intención (dónde va el pie, dónde el escudo, hacia dónde
apunta la hoja) a la matriz de cada hueso. Cinemática inversa de dos huesos para brazos y piernas.

Todo en ejes del soldado: mira a -Y, su derecha es -X. Cada hueso se guarda como D = (R, h): el giro
respecto de la pose de modelado y la posición de su cabeza.
7k-moderno. GPL-3.0-or-later.
"""
import numpy as np
import cuerpo as C
import malla as M
from superficies import unidad

CAB = {n: np.array(a, float) for n, (a, b, p) in M.HUESOS.items()}
COLA = {n: np.array(b, float) for n, (a, b, p) in M.HUESOS.items()}
PADRE = {n: p for n, (a, b, p) in M.HUESOS.items()}
X, Y, Z = np.eye(3)


def giro(eje, grados):
    e = unidad(np.asarray(eje, float))
    a = np.radians(grados)
    K = np.array([[0, -e[2], e[1]], [e[2], 0, -e[0]], [-e[1], e[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def cuerpo_rot(inclina=0, tuerce=0, ladea=0):
    """inclina > 0: hacia adelante. tuerce > 0: gira hacia su izquierda. ladea > 0: se vuelca a su izquierda."""
    return giro(Z, tuerce) @ giro(X, inclina) @ giro(Y, ladea)


def cuadro(d, h):
    """Base ortonormal con primer eje d y segundo h."""
    d = unidad(d)
    h = unidad(h - d * np.dot(h, d))
    return np.stack([d, h, np.cross(d, h)], 1)


def mezcla_rot(A, B, t):
    """Interpola entre dos giros por el camino corto."""
    R = A.T @ B
    c = np.clip((np.trace(R) - 1) / 2, -1, 1)
    ang = np.arccos(c)
    if ang < 1e-5:
        return A
    eje = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    if np.linalg.norm(eje) < 1e-6:
        return A if t < .5 else B
    return A @ giro(eje, np.degrees(ang) * t)


def dos_huesos(origen, destino, l1, l2, polo):
    """Direcciones de los dos huesos y eje de la bisagra. polo: hacia dónde apunta el codo o la rodilla."""
    v = destino - origen
    d = np.linalg.norm(v)
    d = np.clip(d, abs(l1 - l2) * 1.02, (l1 + l2) * .9985)
    v = unidad(v)
    p = unidad(polo - v * np.dot(polo, v))
    c = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    s = np.sqrt(max(0, 1 - c * c))
    d1 = v * c + p * s
    d2 = unidad(v * d - d1 * l1)
    return d1, d2, np.cross(p, v)          # la bisagra lleva d1 hacia d2 girando en sentido p -> v


# datos de reposo de las extremidades
_REP = {}
for _l, _sx in (("d", -1), ("i", 1)):
    d1, d2 = unidad(CAB[f"antebrazo_{_l}"] - CAB[f"brazo_{_l}"]), unidad(CAB[f"mano_{_l}"] - CAB[f"antebrazo_{_l}"])
    v = unidad(d1 + d2)
    p = unidad(Y - v * np.dot(Y, v))       # el codo apunta atrás
    _REP[f"brazo_{_l}"] = (d1, d2, np.cross(p, v), np.linalg.norm(CAB[f"antebrazo_{_l}"] - CAB[f"brazo_{_l}"]),
                           np.linalg.norm(CAB[f"mano_{_l}"] - CAB[f"antebrazo_{_l}"]))
    d1, d2 = unidad(CAB[f"pierna_{_l}"] - CAB[f"muslo_{_l}"]), unidad(CAB[f"pie_{_l}"] - CAB[f"pierna_{_l}"])
    v = unidad(d1 + d2)
    p = unidad(-Y - v * np.dot(-Y, v))     # la rodilla apunta adelante
    _REP[f"muslo_{_l}"] = (d1, d2, np.cross(p, v), np.linalg.norm(CAB[f"pierna_{_l}"] - CAB[f"muslo_{_l}"]),
                           np.linalg.norm(CAB[f"pie_{_l}"] - CAB[f"pierna_{_l}"]))
    _REP[f"mano_{_l}"] = (C.DIR_MANO * [-_sx, 1, 1], C.EJE_MANGO * [-_sx, 1, 1] if _sx > 0 else C.EJE_MANGO)
_REP["mano_i"] = (C.DIR_MANO * [-1, 1, 1], C.EJE_MANGO * [-1, 1, 1])
_REP["mano_d"] = (C.DIR_MANO, C.EJE_MANGO)
MANGO = {"d": C.MANGO - C.MUNECA, "i": (C.MANGO - C.MUNECA) * [-1, 1, 1]}


class Pose:
    def __init__(self):
        self.R, self.h, self.esc = {}, {}, {}
        self.R["raiz"], self.h["raiz"] = np.eye(3), np.zeros(3)

    # --- jerarquía
    def hijo(self, n, R_rel=None, R_abs=None):
        p = PADRE[n]
        self.h[n] = self.h[p] + self.R[p] @ (CAB[n] - CAB[p])
        self.R[n] = R_abs if R_abs is not None else self.R[p] @ (np.eye(3) if R_rel is None else R_rel)

    def punto(self, hueso, p):
        """Dónde queda un punto de la pose de modelado al moverse con ese hueso."""
        return self.h[hueso] + self.R[hueso] @ (np.asarray(p, float) - CAB[hueso])

    # --- tronco
    def tronco(self, pos=(0, 0, 0), cadera=(0, 0, 0), columna=(0, 0, 0), pecho=(0, 0, 0), cabeza=(0, 0, 0), mirada=.75):
        """cabeza: hacia dónde mira en el mundo; mirada: cuánto compensa al tronco."""
        self.h["cadera"] = CAB["cadera"] + np.asarray(pos, float)
        self.R["cadera"] = cuerpo_rot(*cadera)
        self.hijo("columna", cuerpo_rot(*columna))
        self.hijo("pecho", cuerpo_rot(*pecho))
        obj = cuerpo_rot(*cabeza)
        self.hijo("cuello", R_abs=mezcla_rot(self.R["pecho"], obj, mirada * .45))
        self.hijo("cabeza", R_abs=mezcla_rot(self.R["pecho"], obj, mirada))
        for l in "di":
            self.hijo(f"clavicula_{l}")

    def hombro(self, l, sube=0, adelanta=0):
        s = -1 if l == "d" else 1
        self.R[f"clavicula_{l}"] = self.R["pecho"] @ giro(Y, -s * sube) @ giro(Z, -s * adelanta)

    # --- brazos
    def brazo(self, l, muneca, codo, hoja=None, palma=None, quiebre=0.0, seguir=.5):
        """muneca: destino en el mundo; codo: hacia dónde apunta el codo.
        hoja: dirección del eje empuñado (sale por el pulgar). Si falta, palma dice hacia dónde mira la palma."""
        b, a, m = f"brazo_{l}", f"antebrazo_{l}", f"mano_{l}"
        self.hijo(b)
        r1, r2, rh, l1, l2 = _REP[b]
        d1, d2, h = dos_huesos(self.h[b], np.asarray(muneca, float), l1, l2, np.asarray(codo, float))
        self.R[b] = cuadro(d1, h) @ cuadro(r1, rh).T
        Ra = cuadro(d2, h) @ cuadro(r2, rh).T
        self.h[a] = self.h[b] + self.R[b] @ (CAB[a] - CAB[b])
        self.h[m] = self.h[a] + Ra @ (CAB[m] - CAB[a])
        rd, rs = _REP[m]
        natural = Ra
        if hoja is not None:
            s = unidad(np.asarray(hoja, float))
            d = d2 - s * np.dot(d2, s)
            if np.linalg.norm(d) < .15:
                d = natural @ rd - s * np.dot(natural @ rd, s)
            Rm = np.stack([unidad(d), s, np.cross(unidad(d), s)], 1) @ np.stack([rd, rs, np.cross(rd, rs)], 1).T
        elif palma is not None:
            sg = 1 if l == "d" else -1
            pr = np.cross(rs, rd) * sg
            Rm = cuadro(d2, np.asarray(palma, float)) @ cuadro(rd, pr).T
        else:
            Rm = natural
        # el antebrazo acompaña el giro de la muñeca alrededor de su propio eje (pronación)
        rel = Rm @ natural.T
        eje = d2
        v = np.array([rel[2, 1] - rel[1, 2], rel[0, 2] - rel[2, 0], rel[1, 0] - rel[0, 1]])
        w = np.sqrt(max(0, 1 + np.trace(rel))) / 2
        q = np.array([w, *(v / (4 * w) if w > 1e-3 else unidad(v) if np.linalg.norm(v) > 1e-6 else eje)])
        ang = np.degrees(2 * np.arctan2(np.dot(q[1:], eje), q[0]))
        ang = (ang + 180) % 360 - 180
        self.R[a] = giro(eje, ang * seguir) @ Ra
        self.R[m] = Rm if not quiebre else Rm @ giro(rs, quiebre)

    def brazo_mango(self, l, punto, codo, hoja, **k):
        """Como brazo, pero el destino es el centro de lo que empuña: se corrige la muñeca hasta que coincide."""
        punto = np.asarray(punto, float)
        self.hijo(f"brazo_{l}")
        mun = punto - .05 * unidad(punto - self.h[f"brazo_{l}"])
        for _ in range(6):
            self.brazo(l, mun, codo, hoja=hoja, **k)
            mun = mun + (punto - self.mango(l)) * .9
        self.brazo(l, mun, codo, hoja=hoja, **k)

    def mango(self, l):
        """Centro de lo que empuña la mano."""
        return self.h[f"mano_{l}"] + self.R[f"mano_{l}"] @ MANGO[l]

    # --- piernas
    def pierna(self, l, pie, alza=0.0, giro_pie=0.0, rodilla=None, punta=None, lado=0.0):
        """pie: dónde estaría el tobillo proyectado al suelo (x, y, altura de la suela).
        alza > 0: talón arriba, pivotea en la base de los dedos; < 0: punta arriba, pivotea en el talón."""
        s = -1 if l == "d" else 1
        mu, pi, fo, pu = f"muslo_{l}", f"pierna_{l}", f"pie_{l}", f"punta_{l}"
        self.hijo(mu)
        Rz = giro(Z, giro_pie)
        lat = Rz @ X
        Rp = giro(Y, lado) @ giro(lat, alza) @ Rz
        base = np.array([pie[0], pie[1], 0.0])
        tob = CAB[fo]
        piv = (CAB[pu] * [1, 1, 0] if alza > 0 else tob * [1, 1, 0] + [0, .044, 0]) - tob * [1, 1, 0]
        destino = base + Rz @ piv + Rp @ (np.array([0, 0, tob[2]]) - piv) + np.array([0, 0, pie[2]])
        r1, r2, rh, l1, l2 = _REP[mu]
        polo = np.array([s * .10, -1, .15]) if rodilla is None else np.asarray(rodilla, float)
        d1, d2, h = dos_huesos(self.h[mu], destino, l1, l2, polo)
        self.estira = max(getattr(self, "estira", 0), np.linalg.norm(destino - self.h[mu]) / (l1 + l2))
        self.R[mu] = cuadro(d1, h) @ cuadro(r1, rh).T
        self.R[pi] = cuadro(d2, h) @ cuadro(r2, rh).T
        self.h[pi] = self.h[mu] + self.R[mu] @ (CAB[pi] - CAB[mu])
        self.h[fo] = self.h[pi] + self.R[pi] @ (CAB[fo] - CAB[pi])
        self.R[fo] = Rp
        self.h[pu] = self.h[fo] + Rp @ (CAB[pu] - CAB[fo])
        doble = -min(max(alza, 0), 55) if punta is None else punta
        self.R[pu] = giro(lat, doble) @ Rp

    # --- utilería
    def suelto(self, n, pos, R, escala=1.0):
        self.h[n], self.R[n], self.esc[n] = np.asarray(pos, float), R, escala

    def espada_en_mano(self, visible=True, inclina=14):
        """La hoja sale por el pulgar, un poco volcada hacia adelante de los nudillos."""
        rd, rs = _REP["mano_d"]
        s, d = self.R["mano_d"] @ rs, self.R["mano_d"] @ rd
        a = np.radians(inclina)
        z = unidad(s * np.cos(a) + d * np.sin(a))
        x = unidad(d - z * np.dot(d, z))
        R = np.stack([x, np.cross(z, x), z], 1)
        self.suelto("espada", self.mango("d") + z * .004, R, 1.0 if visible else .001)
        return z

    def escudo(self, pos, cara, alto, visible=True):
        """cara: hacia dónde mira el frente; alto: hacia dónde va lo alto."""
        c = unidad(np.asarray(cara, float))
        a = np.asarray(alto, float)
        a = unidad(a - c * np.dot(a, c))
        R = np.stack([np.cross(a, -c) * -1, -c, a], 1)
        R[:, 0] = np.cross(R[:, 1], R[:, 2])
        self.suelto("escudo", pos, R, 1.0 if visible else .001)
        return R

    def brazo_escudo(self, codo=(.6, .5, -.6), corr=(-.045, .056, -.004)):
        """El brazo izquierdo sostiene el escudo: la mano va detrás de la cara, corrida a un costado."""
        R = self.R["escudo"]
        for _ in range(3):
            quiere = self.h["escudo"] + R @ np.array(corr)
            self.brazo_mango("i", quiere, codo, R @ Z)
            # si el brazo no llega, el escudo va a donde está la mano, y no al revés
            self.h["escudo"] = self.h["escudo"] + (self.mango("i") - quiere)

    def faldas(self, seguir=.92, acostado=0.0):
        """El faldón acompaña a los muslos: el paño de adelante sube con el muslo que sube, el de atrás con el que va atrás."""
        Rz = self.R["cadera"]
        ab = Rz.T @ np.array([0, 0, -1.0])                      # la vertical vista desde la cadera
        caida = np.clip(np.degrees(np.arctan2(-ab[1], -ab[2])), -14, 14) * (1 - acostado)
        for l in "di":
            d = Rz.T @ self.R[f"muslo_{l}"] @ unidad(COLA[f"muslo_{l}"] - CAB[f"muslo_{l}"])
            pit = np.degrees(np.arctan2(-d[1], -d[2]))          # muslo adelante > 0
            lat = np.degrees(np.arctan2(d[0], -d[2]))
            tras = (min(pit * seguir, 5 + .30 * pit + caida * .6) - 3) * (1 - acostado) - 2 * acostado
            # el paño se apoya en el muslo cuando sube, y del todo si el cuerpo está tirado
            apoya = 3 * np.clip((pit - 15) / 35, 0, 1) * (1 - acostado) + 17 * acostado
            for q, a in (("del", max(pit * seguir - apoya, -4 + .30 * pit + caida * .6) + 2), ("tra", tras)):
                n = f"falda_{q}_{l}"
                self.hijo(n, R_abs=Rz @ giro(X, -np.clip(a, -75, 100)) @ giro(Y, -lat * .6))

    def vaina(self, visible_mango, vuelo=(0, 0)):
        yaw = np.degrees(np.arctan2(self.R["cadera"][1, 0], self.R["cadera"][0, 0]))
        R = mezcla_rot(giro(Z, yaw), self.R["cadera"], .6) @ giro(X, vuelo[0]) @ giro(Y, vuelo[1])
        self.hijo("vaina", R_abs=R)
        self.hijo("vaina_mango")
        self.esc["vaina_mango"] = 1.0 if visible_mango else .001

    def cerrar(self):
        for n in ("escudo", "espada", "ballesta"):          # lo que no se usa queda escondido adentro del cuerpo
            if n not in self.R:
                self.suelto(n, self.h["pecho"], np.eye(3), .001)
        for n in M.HUESOS:
            if n not in self.R:
                self.hijo(n)
        return self

    def matriz(self, n):
        """D como 4x4: lleva un punto de la pose de modelado a la pose."""
        m = np.eye(4)
        m[:3, :3] = self.R[n] * self.esc.get(n, 1.0)
        m[:3, 3] = self.h[n] - m[:3, :3] @ CAB[n]
        return m


# ---------------------------------------------------------------- curvas en el tiempo
def curva(t, claves, ciclo=None):
    """Cúbica por claves (tiempo, valor o vector), con tangentes suaves. ciclo: período si se repite."""
    k = np.array([c[0] for c in claves], float)
    v = np.array([np.atleast_1d(np.asarray(c[1], float)) for c in claves])
    if ciclo:
        t = (t - k[0]) % ciclo + k[0]
        k = np.concatenate([[k[-1] - ciclo], k, [k[0] + ciclo, k[1] + ciclo if len(k) > 1 else k[0] + 2 * ciclo]])
        v = np.concatenate([v[-1:], v, v[:1], v[1:2] if len(v) > 1 else v[:1]])
    m = np.zeros_like(v)
    for i in range(1, len(k) - 1):
        m[i] = (v[i + 1] - v[i - 1]) / (k[i + 1] - k[i - 1])
    if not ciclo:
        m[0] = m[-1] = 0
    t = np.clip(t, k[0], k[-1])
    i = int(np.clip(np.searchsorted(k, t, side="right") - 1, 0, len(k) - 2))
    h = k[i + 1] - k[i]
    x = (t - k[i]) / h
    r = ((1 + 2 * x) * (1 - x) ** 2 * v[i] + x * (1 - x) ** 2 * h * m[i] + x * x * (3 - 2 * x) * v[i + 1] + x * x * (x - 1) * h * m[i + 1])
    return float(r[0]) if len(r) == 1 else r
