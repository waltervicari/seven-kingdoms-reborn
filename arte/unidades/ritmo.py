"""El ritmo de un movimiento: curvas que pasan por las poses sin frenarse en cada una, y lo que cuelga, que llega tarde. Para los monstruos (doink.py, droog.py...).

    c = Ritmo(t); c((0, 5), (.20, -14), (.42, 30), (.50, 34), (1.0, 5))      # grados, o ternas. En el 0,42, que está de paso, va a toda velocidad; para donde da la vuelta: 0,20 y 0,50
    atrasa(f, .06)                                                             # f(t), con ese atraso: la cabeza y la mano libre después del cuerpo
    Resorte(objetivo, dura, frec=2.2, freno=.35)(t)                            # lo que cuelga: sigue al objetivo, se pasa y vuelve

GPL-3.0-or-later. Parte de 7k-moderno."""
import numpy as np


def curva(t, claves):
    """Cúbica que no se pasa de largo entre claves (Fritsch-Carlson): parada sólo donde el valor da la vuelta, y en las puntas."""
    k = np.array([c[0] for c in claves], float)
    v = np.array([np.atleast_1d(np.asarray(c[1], float)) for c in claves])
    t = float(np.clip(t, k[0], k[-1]))
    i = int(np.clip(np.searchsorted(k, t, side="right") - 1, 0, len(k) - 2))
    h = np.diff(k)[:, None]
    d = np.diff(v, axis=0) / h

    def m(j):
        if j == 0 or j == len(k) - 1:
            return np.zeros(v.shape[1])
        a, b, ha, hb = d[j - 1], d[j], h[j - 1, 0], h[j, 0]
        w1, w2 = 2 * hb + ha, hb + 2 * ha
        with np.errstate(divide="ignore", invalid="ignore"):
            r = (w1 + w2) / (w1 / a + w2 / b)
        return np.where(a * b > 0, r, 0.0)
    H = h[i, 0]
    x = (t - k[i]) / H
    r = (1 + 2 * x) * (1 - x) ** 2 * v[i] + x * (1 - x) ** 2 * H * m(i) + x * x * (3 - 2 * x) * v[i + 1] + x * x * (x - 1) * H * m(i + 1)
    return float(r[0]) if np.ndim(claves[0][1]) == 0 else r


class Ritmo:
    def __init__(s, t):
        s.t = t

    def __call__(s, *claves, tarde=0.0):
        return curva(s.t - tarde, claves)


def atrasa(f, cuanto):
    return lambda t: f(max(t - cuanto, 0.0))


class Resorte:
    """Sigue a objetivo(t), un número o un vector, como algo que cuelga: llega tarde, se pasa y vuelve. frec: vueltas por segundo; freno: 1 = no se pasa. Vuelve al reposo del objetivo
    en los últimos «calma» segundos, así el movimiento termina donde tiene que terminar."""

    def __init__(s, objetivo, dura, frec=2.2, freno=.35, calma=.0, paso=1 / 240):
        n = int(round(dura / paso)) + 1
        w = 2 * np.pi * frec
        x = np.atleast_1d(np.asarray(objetivo(0.0), float)).copy()
        v = np.zeros_like(x)
        r = [x.copy()]
        for i in range(1, n):
            o = np.atleast_1d(np.asarray(objetivo(i * paso), float))
            v += (w * w * (o - x) - 2 * freno * w * v) * paso
            x = x + v * paso
            r.append(x.copy())
        s.r, s.paso = np.array(r), paso
        if calma:
            fin = np.atleast_1d(np.asarray(objetivo(dura), float))
            u = np.clip((np.arange(n) * paso - (dura - calma)) / calma, 0, 1)
            u = (u * u * (3 - 2 * u))[:, None]
            s.r = s.r * (1 - u) + fin * u

    def __call__(s, t):
        x = np.clip(t / s.paso, 0, len(s.r) - 1)
        i = int(min(x, len(s.r) - 2)) if len(s.r) > 1 else 0
        r = s.r[i] + (s.r[min(i + 1, len(s.r) - 1)] - s.r[i]) * (x - i)
        return float(r[0]) if len(r) == 1 else r


class Tela:
    """Una capa que cuelga de los hombros, hecha de tramos (los huesos de cadena): cada uno cae por su peso, el aire lo frena, y se apoya en la espalda y en el suelo. Así no sube como una
    tabla: la punta llega después que los hombros. cuerpo(t) da la pose (arte/personas/pose.py) sin la capa; Q es ese módulo. gira=True: el movimiento se repite, y se usa la segunda vuelta."""
    PASO = 1 / 480

    def __init__(s, cuerpo, dura, Q, cadena=("capa", "capa_baja"), peso=5.0, aire=5.5, calma=.22, gira=False, ultimo=.20, suelo=.035):
        s.Q, s.cadena, s.dura = Q, cadena, dura
        cab = [np.array(Q.CAB[n], float) for n in cadena] + [np.array(Q.COLA[cadena[-1]], float)]
        if np.linalg.norm(cab[-1] - cab[-2]) < .05:
            cab[-1] = cab[-2] + np.array([0, .2, -1]) * ultimo
        d = [b - a for a, b in zip(cab[:-1], cab[1:])]
        s.reposo = np.array([np.arctan2(x[1], -x[2]) for x in d])
        L = np.array([np.linalg.norm(x) for x in d])
        nt = int(round(dura * 60)) + 1
        ts = np.linspace(0, dura, nt)
        hombro, baja, cadera = [], [], []
        for t in ts:
            P = cuerpo(float(t))
            P.hijo(cadena[0])
            atras = s._atras(P)
            a = -P.R["pecho"][:, 2]
            hombro.append([P.h[cadena[0]] @ atras, P.h[cadena[0]][2]])
            baja.append(np.arctan2(a @ atras, -a[2]))
            cadera.append(P.h["cadera"] @ atras)
        hombro, baja, cadera = np.array(hombro), np.unwrap(np.array(baja)), np.array(cadera)
        vueltas = 2 if gira else 1
        antes = int(1.5 / s.PASO)                                       # primero se acomoda, con el cuerpo quieto
        N = int(round(dura / s.PASO))
        X = hombro[0] + np.cumsum(np.concatenate([[[0, 0]], np.stack([np.sin(s.reposo), -np.cos(s.reposo)], 1) * L[:, None]]), 0)
        A, r = X.copy(), []
        largo = float(np.linalg.norm(Q.CAB["pecho"] - Q.CAB["cadera"])) + .12
        dt = s.PASO
        for i in range(-antes, N * vueltas + 1):
            t = max(i, 0) * dt
            t = t % dura if gira and i < N * vueltas else min(t, dura)
            h = np.array([np.interp(t, ts, hombro[:, 0]), np.interp(t, ts, hombro[:, 1])])
            b, c = np.interp(t, ts, baja), np.interp(t, ts, cadera)
            v = (X - A) / dt
            for j in range(1, len(X)):
                e = X[j] - X[j - 1]
                n = np.array([-e[1], e[0]]) / max(np.linalg.norm(e), 1e-6)
                v[j] += dt * (np.array([0, -peso]) - aire * n * (v[j] @ n) - .8 * v[j])
            A = X.copy()
            X = X + v * dt
            X[0] = h
            pierna = .06 - 1.0 * max(b - .7, 0)                          # las piernas, mientras está parado
            es, no = np.array([np.sin(b), -np.cos(b)]), np.array([np.cos(b), np.sin(b)])          # a lo largo de la espalda, y para afuera
            for _ in range(6):
                for j in range(1, len(X)):
                    e = X[j] - X[j - 1]
                    X[j] = X[j - 1] + e * L[j - 1] / max(np.linalg.norm(e), 1e-6)
                    q = X[j] - h
                    va = np.zeros(2)                                     # lo que la empuja no la hace rebotar: se corre también de dónde venía
                    if 0 < q @ es < largo and q @ no < .012:
                        va = no * (.012 - q @ no)
                    elif q @ es >= largo and X[j][0] < c + pierna:
                        va = np.array([c + pierna - X[j][0], 0])
                    va[1] += max(suelo - X[j][1] - va[1], 0)
                    X[j] += va
                    A[j] += va
                    # ni se dobla más de lo que da la tela, ni se da vuelta sobre la cabeza
                    e = X[j] - X[j - 1]
                    g = np.arctan2(e[0], -e[1])
                    antes_ = b if j == 1 else np.arctan2(X[j - 1][0] - X[j - 2][0], X[j - 2][1] - X[j - 1][1])
                    dif = (g - antes_ + np.pi) % (2 * np.pi) - np.pi
                    lim = np.clip(dif, -1.1, .80 if j == 1 else .75)
                    if lim != dif:
                        q = X[j - 1] + np.array([np.sin(antes_ + lim), -np.cos(antes_ + lim)]) * np.linalg.norm(e)
                        A[j] += q - X[j]
                        X[j] = q
            if i >= N * (vueltas - 1):
                e = np.diff(X, axis=0)
                r.append(np.arctan2(e[:, 0], -e[:, 1]))
        r = np.unwrap(np.array(r), axis=0)
        w = np.exp(-.5 * (np.arange(-24, 25) / 8.0) ** 2)
        r = np.stack([np.convolve(np.concatenate([x[-25:-1], x, x[1:25]] if gira else [np.repeat(x[:1], 24), x, np.repeat(x[-1:], 24)]), w / w.sum(), "valid") for x in r.T], 1)
        s.largos = L
        u = np.clip((np.linspace(0, dura, len(r)) - (dura - calma)) / calma, 0, 1) if calma else np.zeros(len(r))
        u = (u * u * (3 - 2 * u))[:, None]
        fin = r[0]
        s.r = r * (1 - u) + (r[-1] * 0 + fin) * u
        s.quieto = fin

    def _atras(s, P):
        x = P.R["pecho"][:, 0]
        a = np.array([-x[1], x[0], 0])
        return a / max(np.linalg.norm(a), 1e-6)

    def __call__(s, P, t, lado=0.0, tendida=0.0):
        """Le pone la capa a la pose. tendida: cuánto queda extendida en el suelo debajo del que cayó de espaldas."""
        x = np.clip(t / s.dura, 0, 1) * (len(s.r) - 1)
        i = int(min(x, len(s.r) - 2))
        a = s.r[i] + (s.r[i + 1] - s.r[i]) * (x - i)
        atras = s._atras(P)
        yaw = s.Q.giro(s.Q.Z, np.degrees(np.arctan2(-atras[0], atras[1])))
        for k, (n, g, o) in enumerate(zip(s.cadena, a, s.reposo)):
            if tendida > 0:
                P.hijo(n)
                g = g * (1 - tendida) - tendida * np.arccos(np.clip((P.h[n][2] - .02) / s.largos[k], -.2, .95))
            P.hijo(n, R_abs=yaw @ s.Q.giro(s.Q.X, np.degrees(g - o)) @ s.Q.giro(s.Q.Y, lado * (k + 1) * .5))
        return P


def _u(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-9)


def manos_sueltas(Q, P, t, t0, t1, d, i, palma=(0, -.2, 1), polo=(.5, .4, .3), piso=.040):
    """Las manos dejan lo que llevan entre t0 y t1 y van a donde se les diga (d, la derecha; i, la izquierda). Ninguna queda bajo el suelo. Q: arte/personas/pose.py."""
    s = float(Q.suave(t0, t1, t))
    if s <= 0:
        return
    for l, q, x in (("d", d, -1), ("i", i, 1)):
        q = P.h[f"mano_{l}"] * (1 - s) + q * s
        q[2] = max(q[2], piso)
        P.brazo(l, q, np.array([x * .8, .4, -.3]) * (1 - s) + np.array([x * polo[0], polo[1], polo[2]]) * s, palma=palma)
        P.mano(l, 1 - .65 * s)


def arma_suelta(P, R0, t, sale, cae, donde, hoja, filo, alto=.10):
    """El arma (el hueso espada) deja la mano en «sale» y en «cae» queda acostada en «donde», con la punta y el filo hacia ahí. R0: cómo está puesta en la pose de modelado."""
    if t <= sale:
        return
    k = float(np.clip((t - sale) / (cae - sale), 0, 1))
    s = k * k * (3 - 2 * k)
    p0, z0, x0 = P.h["espada"].copy(), P.R["espada"] @ R0 @ np.array([0, 0, 1.0]), P.R["espada"] @ R0 @ np.array([1.0, 0, 0])
    z = _u(z0 * (1 - s) + _u(hoja) * s)
    x = x0 * (1 - s) + np.asarray(filo, float) * s
    x = _u(x - z * (x @ z))
    p = p0 * (1 - s) + np.asarray(donde, float) * s
    p[2] = p0[2] + (donde[2] - p0[2]) * k * k + alto * 4 * k * (1 - k)
    P.suelto("espada", p, np.stack([x, np.cross(z, x), z], 1) @ R0.T)
