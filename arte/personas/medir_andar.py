"""Mide cómo se mueve la gente en la partida, sin placa: cuánto patina el pie que apoya y la sacudida (el cambio de aceleración) de manos, cabeza, cadera y
pies, cuadro por cuadro, también al pasar de un movimiento a otro. Lee lo que vuelcan paseo_gente.gd y probar_pelea.gd y repite la cuenta de arte/normandos/huesos.gdshaderinc:
si cambia una, cambia la otra.

  Godot --path frente3d --headless --fixed-fps 60 res://escenas/paseo_gente.tscn -- --seres=china:soldado,maya:aldeano --volcar=/ruta/x --cuadros=2400
  PYTHON arte/personas/medir_andar.py /ruta/x [/ruta/y ...]        el Python de Blender, que trae numpy. --peores=8 dice dónde están los saltos

7k-moderno. GPL-3.0-or-later.
"""
import json
import pathlib
import struct
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
import esqueleto as E

FPS = 60
VUELTA = True                                                   # los volcados de antes de Gestos llevan la mezcla de otro modo
ej = lambda p: np.array([p[0], p[2], -p[1]], float)             # los ejes de Godot
CAB = {n: ej(a) for n, (a, b, p) in E.HUESOS.items()}
COLA = {n: ej(b) for n, (a, b, p) in E.HUESOS.items()}
SUELA = {l: [ej((s * abs(E.TOBILLO[0]), E.TOBILLO[1] + E.TALON, 0)), ej((s * abs(E.PUNTA[0]), E.PUNTA[1], 0))] for l, s in (("d", -1), ("i", 1))}


def suave(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


class Volcado:
    def __init__(self, ruta):
        b = open(ruta + ".huesos", "rb").read()
        w, h = struct.unpack("<2I", b[:8])
        self.H = np.frombuffer(b[8:8 + w * h * 8], np.float16).reshape(h, -1, 3, 4).astype(float)
        j = json.load(open(ruta + ".json"))
        self.clips, self.col, self.de = j["clips"], j["columnas"], j["de"]
        self.Q = np.frombuffer(open(ruta + ".cuadros", "rb").read(), np.float32).reshape(-1, 28).astype(float)
        self.reposo = int(self.clips["reposo"][0]) if "reposo" in self.clips else -1

    def fila(self, y, c):
        y = np.clip(y, 0, len(self.H) - 1)
        a = np.floor(y).astype(int)
        f = (y - a)[:, None, None]
        return self.H[a, c] * (1 - f) + self.H[np.minimum(a + 1, len(self.H) - 1), c] * f

    def hueso(self, q, nombre):
        """La matriz de ese hueso en cada cuadro, en los ejes del modelo."""
        c = self.col[nombre]
        x, y, z = q[:, 24], q[:, 25], q[:, 26]
        if self.reposo < 0:
            z = z[:, None, None]
            return self.fila(x, c) * (1 - z) + self.fila(y, c) * z
        k = np.floor(x / 16384)
        b, c2 = np.abs(y) % 128 / 127, np.abs(z) % 128 / 127
        r = self.H[self.reposo, c]
        clase = int(r[0, 0] + .01)
        sigue = (r[0, 0] - clase) / .9
        s = b + c2
        g = np.where(s > 0, self.resto(s, clase, y < 0, z < 0), 0)
        r2 = c2 / np.maximum(s, 1e-6)
        r2 = np.where(c2 > 0, self.resto(r2, clase, y < 0, z < 0), 0)
        c2 = g * r2
        b, c2 = (g - c2)[:, None, None], c2[:, None, None]
        A, B = self.fila(x % 16384, c), self.fila(np.floor(np.abs(y) / 128) / 8, c)
        C = self.fila(np.floor(np.abs(z) / 128) / 8, c)
        M = A * (1 - b - c2) + B * b + C * c2
        if clase > 3:
            for D, h, por in ((B - A, g, 1), (C - B, r2, g)):
                va = np.einsum("nij,j->ni", D[:, :, :3], r[:, 3]) + D[:, :, 3]
                M[:, 1, 3] += np.minimum(np.linalg.norm(va[:, [0, 2]], axis=1) * np.where((y < 0) & (z < 0), .12, .45), .06) * 4 * h * (1 - h) * por
        if clase == 2:
            p = r[:, 3]
            medio = np.einsum("nij,j->ni", M[:, :, :3], p) + M[:, :, 3]
            e0 = M[:, :, 0] / np.linalg.norm(M[:, :, 0], axis=1)[:, None]
            e1 = M[:, :, 1] - e0 * (e0 * M[:, :, 1]).sum(1)[:, None]
            e1 /= np.linalg.norm(e1, axis=1)[:, None]
            R = np.stack([e0, e1, np.cross(e0, e1)], 2)
            m = (s > 0) & (np.linalg.norm(M[:, :, 0], axis=1) > .3)
            M = M.copy()
            M[m, :, :3] = R[m]
            M[m, :, 3] = (medio - np.einsum("nij,j->ni", R, p))[m]
        a = np.where(k > .5, (k - 64) / 63 * 1.2, 0) * sigue
        G = np.zeros((len(q), 3, 3))
        G[:, 0, 0] = G[:, 2, 2] = np.cos(a)
        G[:, 0, 2], G[:, 2, 0], G[:, 1, 1] = np.sin(a), -np.sin(a), 1
        return G @ M

    @staticmethod
    def resto(s, clase, arranca, izquierda):
        """Cuánto queda de la pose que se va, en cada clase de hueso (resto_de, en huesos.gdshaderinc)."""
        if clase == 3:
            return s + 4.5 * s * (1 - s) * (s - .5)
        if clase in (4, 5):
            primero = izquierda == (clase == 5)
            return np.where(arranca, np.where(izquierda, s, suave(.45, 1, s)), np.where(primero, suave(.42, 1, s), suave(0, .58, s)))
        return s

    def punto(self, q, nombre, p):
        """Dónde está en el mundo."""
        M = self.hueso(q, nombre)
        v = np.einsum("nij,j->ni", M[:, :, :3], p) + M[:, :, 3]
        T = q[:, 8:20].reshape(-1, 3, 4)
        return np.einsum("nij,nj->ni", T[:, :, :3], v) + T[:, :, 3]

    def que(self, i, f):
        f = f % 16384
        return next((n for n, c in self.de[i].items() if c[0] - .5 <= f <= c[0] + c[1] * 30 + 1.5), "?")


def peso(q):
    """Cuánto queda de la pose que se va."""
    return np.where(q[:, 25] == 0, 0, np.abs(q[:, 25]) % 128 / 127) if VUELTA else q[:, 26]


def momentos(q):
    """Qué está haciendo en cada cuadro: camina, arranca, frena, espera, pelea o cae. cambia: pelea, y está entrando en ese movimiento."""
    mueve = q[:, 4] == 0
    r = np.where(mueve, "camina", "espera").astype("<U8")
    for i in np.where(np.diff(mueve.astype(int)) == 1)[0]:
        r[i + 1:i + 28] = np.where(mueve[i + 1:i + 28], "arranca", r[i + 1:i + 28])
    for i in np.where(np.diff(mueve.astype(int)) == -1)[0]:
        r[i + 1:i + 40] = np.where(~mueve[i + 1:i + 40], "frena", r[i + 1:i + 40])
    lucha = (q[:, 2] == 5) | (q[:, 7] == 1)
    r[lucha] = "pelea"
    r[lucha & (peso(q) > 0)] = "cambia"
    r[q[:, 2] == 8] = "cae"
    return r


PUNTOS = {"manos": [("mano_d", COLA["mano_d"]), ("mano_i", COLA["mano_i"])], "cabeza": [("cabeza", COLA["cabeza"])], "cadera": [("cadera", CAB["cadera"])],
          "pies": [("pie_d", CAB["pie_d"]), ("pie_i", CAB["pie_i"])]}


def medir(ruta, peores=0):
    global VUELTA
    d = Volcado(ruta)
    VUELTA = d.reposo >= 0
    patina, sacude, saltos = {}, {}, []
    for i, quien in enumerate(np.unique(d.Q[:, 1])):
        q = d.Q[d.Q[:, 1] == quien]
        m = momentos(q)
        for l in "di":
            P = np.stack([d.punto(q, f"pie_{l}" if k == 0 else f"punta_{l}", s) for k, s in enumerate(SUELA[l])], 1)
            P[:, :, 1] -= q[:, 15:16]                             # sobre el suelo en el que está
            corre = np.linalg.norm(np.diff(P[:, :, [0, 2]], axis=0), axis=2)
            toca = (P[1:, :, 1] < .004) & (P[:-1, :, 1] < .004)
            c = np.where(toca, corre, 9).min(1) * toca.any(1)
            for n in np.unique(m):
                patina.setdefault(n, []).append((c[m[1:] == n].sum(), toca.any(1)[m[1:] == n].sum()))
        for n, ps in PUNTOS.items():
            for h, p in ps:
                P = d.punto(q, h, p)
                J = np.linalg.norm(np.diff(P, 3, axis=0), axis=1) * FPS ** 3
                mm = m[2:-1]
                for x in np.unique(mm):
                    sacude.setdefault(x, {}).setdefault(n, []).append(J[mm == x])
                if peores:
                    for k in np.argsort(-J)[:60]:
                        saltos.append((J[k], h, i, k + 2, m[k + 2], d.que(i, q[k + 1, 24]), d.que(i, q[k + 3, 24])))
    print("==", pathlib.Path(ruta).name)
    print("  momento   patina (casilleros/s)   sacudida, casilleros/s3: media cuadrática / la peor del ciento")
    for n in ("camina", "arranca", "frena", "espera", "pelea", "cambia", "cae"):
        if n in patina:
            a = np.array(patina[n]).sum(0)
            t = "   ".join(f"{k} {np.sqrt((np.concatenate(v) ** 2).mean()):6.0f} /{np.quantile(np.concatenate(v), .99):6.0f}" for k, v in sacude[n].items())
            print(f"  {n:8s} {a[0] / max(a[1], 1) * FPS:8.3f}   {t}")
    vistos = set()
    for s in sorted(saltos, reverse=True):
        if (s[2], s[3] // 12) not in vistos and len(vistos) < peores:
            vistos.add((s[2], s[3] // 12))
            print("   salto %.0f  %s, el %d, cuadro %d, %s: %s > %s" % s)


if __name__ == "__main__":
    n = next((int(a[9:]) for a in sys.argv if a.startswith("--peores=")), 0)
    for r in sys.argv[1:]:
        if not r.startswith("--"):
            medir(r, n)
