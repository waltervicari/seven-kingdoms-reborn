"""El cuerpo de una persona visto por el sastre: dónde está cada articulación, cuánto mide cada contorno y con qué choca la tela.

    k = medidas.de(c)                              # c: el cuerpo que armar.py le pasa a la ropa (cuerpo.hacer)
    k.J["codo_d"], k.z("rodilla"), k.anillo(...)   # todo en metros de una persona de 1,74; mira a -Y y su derecha (_d) es -X

Acá se trabaja en metros porque la tela cae en metros. entrega.py lo pasa a la medida del juego, donde la persona mide 1.
7k-moderno. GPL-3.0-or-later.
"""
import pathlib
import sys

import numpy as np

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
sys.path.append(str(RAIZ / "arte/normandos/soldado"))              # el león del escudo
TRABAJO = RAIZ / ".sk/personas/ropa"
METRO = 1.739                                       # lo que mide en metros una persona que en el juego mide 1


def suave(a, b, x):
    """Escalón suave entre a y b (acepta a > b)."""
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def unidad(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


class Cuerpo:
    def __init__(s, c):
        import cuerpo as C
        import esqueleto as E
        s.c, m = c, c.malla
        s.V, s.T, s.region = m["V"] * METRO, m["T"], np.asarray(C.REGIONES)[m["region"]]
        s.alto = METRO
        uno = {"pelvis": E.CADERA, "cintura": E.CINTURA, "pecho": E.PECHO, "cuello": E.CUELLO, "cabeza": E.CABEZA, "coronilla": E.CORONILLA}
        dos = {"clavicula": E.CLAVICULA, "hombro": E.HOMBRO, "codo": E.CODO, "muneca": E.MUNECA, "nudillos": E.NUDILLO, "ingle": E.MUSLO, "rodilla": E.RODILLA, "tobillo": E.TOBILLO, "punta": E.PUNTA,
               "punta_fin": E.PUNTA_FIN}
        s.J = {k: np.asarray(v, float) * METRO for k, v in uno.items()}
        for k, v in dos.items():
            s.J[k + "_d"], s.J[k + "_i"] = np.asarray(v, float) * METRO, np.asarray(v, float) * [-METRO, METRO, METRO]
        s.J["ojos"] = c.ojos["V"].mean(0) * METRO

    def z(s, que):
        return s.J.get(que, s.J.get(que + "_d"))[2]

    def tri(s, *regiones):
        return s.T[np.isin(s.region, regiones)]

    def campo(s):
        """La distancia al cuerpo, que es contra lo que choca la tela."""
        if not hasattr(s, "_campo"):
            import nativo
            p = s.V[s.T].reshape(-1, 3)
            s._campo = nativo.Campo(p.min(0) - .16, p.max(0) + .16).cuerpo(s.V, s.T)
        return s._campo

    # ---------------------------------------------------------------- contornos
    def corte(s, centro, eje, tri=None, V=None, cerca=None):
        """Los puntos donde el plano que pasa por centro corta el cuerpo (o los triángulos que le den)."""
        V = s.V if V is None else V
        tri = s.T if tri is None else tri
        eje = unidad(eje)
        d = (V - centro) @ eje
        r = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            i, j = tri[:, a], tri[:, b]
            m = d[i] * d[j] < 0
            t = (d[i] / np.where(m, d[i] - d[j], 1))[m][:, None]
            r.append(V[i[m]] * (1 - t) + V[j[m]] * t)
        r = np.concatenate(r)
        return r[np.linalg.norm(r - centro, axis=1) < cerca] if cerca else r

    def anillo(s, centro, eje, adelante, n, tri=None, hueco=0.0, V=None, cerca=None):
        """El contorno tirante (sin entrar en los huecos, como queda una prenda ajustada) en ese plano: n puntos, desde atrás y dando la vuelta por la derecha de la persona."""
        eje = unidad(eje)
        f = unidad(np.asarray(adelante, float) - eje * np.dot(adelante, eje))
        l = np.cross(eje, f)                                          # con el eje para arriba y adelante -Y, su izquierda
        l = -l if l[0] < 0 else l
        p = s.corte(centro, eje, tri, V, cerca) - centro
        if not len(p):
            raise SystemExit(f"no hay cuerpo en {np.round(centro, 3)}")
        q = np.stack([p @ l, p @ f], 1)
        m = (q.min(0) + q.max(0)) / 2
        q = q - m
        th = np.linspace(0, 2 * np.pi, n, endpoint=False)
        dirs = np.stack([-np.sin(th), -np.cos(th)], 1)
        k = np.linspace(0, 2 * np.pi, 180, endpoint=False)
        D = np.stack([np.cos(k), np.sin(k)], 1)
        sop = (q @ D.T).max(0) + hueco
        co = dirs @ D.T
        r = np.where(co > .02, sop / np.maximum(co, .02), 9).min(1)
        return centro + (dirs[:, :1] * r[:, None] + m[0]) * l + (dirs[:, 1:] * r[:, None] + m[1]) * f

    def ancho_y_fondo(s, z):
        """Del tronco a esa altura, sin los brazos: medio ancho, y de adelante, y de atrás."""
        p = s.corte(np.array([0, 0, z]), (0, 0, 1), s.tri("torso", "cadera", "muslo", "cuello"))
        return np.abs(p[:, 0]).max(), p[:, 1].min(), p[:, 1].max()


def de(c):
    if not hasattr(c, "_sastre"):
        c._sastre = Cuerpo(c)
    return c._sastre
