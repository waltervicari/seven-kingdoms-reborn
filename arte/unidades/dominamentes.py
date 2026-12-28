"""El Dominamentes, el dios de los japoneses: un guerrero celestial que corre por el aire con una nube en cada pie. Yelmo de escamas de plata que termina en punta, con sus orejeras, cara dura, de
máscara de teatro, lila pálida y pintada de violeta (el kumadori de los malvados), con los ojos encendidos; coraza de oro labrado sobre el kimono morado, hombreras y faldones de laminillas,
hakama lila, brazales, un tachi con guarda de garras, y la estola larga de seda del color del reino, que le hace un arco por detrás de la cabeza y le vuela a la espalda. En la mano
libre junta la luz con que arranca voluntades. Su dibujo de 1997, su ícono y su lámina mandan.

La seda, las puntas del fajín y la borla se simulan acá (Cadena) y quedan en los huesos; las ondas chicas las pone dominamentes.gdshaderinc. Las manos y los pies los lee
frente3d/guiones/dominamentes3d.gd del propio modelo. Mapa de 2048.
arte/unidades/construir.sh dominamentes (usa la base humana de arte/personas). GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np

import cuerpo_sabio
import taller_sabios as S
from mathutils import Vector
from taller_sabios import fractal, lomos, mezcla, paso_suave, ruido, unidad
import esqueleto as E

A = np.array
S.LADO = 768 if S.BORRADOR else 2048
S.RAYOS = 8 if S.BORRADOR else 32
S.TOPES = (40000, 10000, 2380)                                                 # el de lejos se pasa siempre un poco: lo que no se deja achicar
S.TRES = S.TRES.replace("sabios_tropa.gdshader", "dominamentes_tropa.gdshader")

dos = lambda n, v: {f"l-{n}": v, f"r-{n}": v}
FICHA = dict(nombre="dominamentes", origen=dict(asian=.86, caucasian=.14), edad=.68, musculo=1.0, peso=.40, proporciones=1.0, asimetria=.12, mirada=(0, 0),
             rasgos={"head-rectangular": .65, "chin-width-incr": .45, "chin-jaw-drop-incr": .25, "nose-hump-incr": .7, "nose-point-down": .35, "mouth-laugh-lines-in": .8, **dos("eye-bag-incr", .5), **dos("cheek-volume-decr", .85)},
             gesto=dict(cejas_abajo=1.0, entrecierra=.10, labios_apretados=.45, comisuras_abajo=.9),
             piel="middleage_asian_male", tez="#8d8390", curtido=0, ojeras=.5, ojos="brown", iris="#5a1a24", ojo_blanco=(.5, .4, .5), pelo_color="#0c0a0c", cejas_forma=dict(grosor=1.9, arco=.10, interno=0),
             labios=(.80, .62, .74), contraste=1.35, relieve=1.8)
c = cuerpo_sabio.Cuerpo(FICHA, alto=2.62, sube=-1.30, ancho=1.20, brazo=1.26, cabeza=1.12, pierna=1.12, marca=2.6)
H = {h: A(p[0]) for h, p in c.HUESOS.items()}
OJO = float(c.ojos[0].mean(0)[2])
_v = c.V[np.unique(c.T[c.region == 0])]
_alto = _v[_v[:, 2] > OJO]
CRANEO = A([0, (_alto[:, 1].min() + _alto[:, 1].max()) / 2, OJO])
ANCHO, FONDO, CORONA = float(_v[_v[:, 2] > OJO + .04][:, 0].max()), float(np.ptp(_v[_v[:, 2] > OJO + .015][:, 1]) / 2), float(_v[:, 2].max())
U = CORONA - OJO
MENTON = OJO - U * .98
FRENTE = CRANEO[1] - FONDO
HOMBRO_Z = float(H["brazo_i"][2])
gota = lambda x, z, a, b, sx, sz: np.exp(-((x - a) / sx) ** 2 - ((z - b) / sz) ** 2)


def _al_segmento(x, z, a, b):
    """Distancia a un tramo y en qué parte cae, en el plano de la cara. a, b: (x, z) desde los ojos, en alturas de cráneo."""
    a, b = A(a, float), A(b, float)
    e = b - a
    t = np.clip(((x - a[0]) * e[0] + (z - a[1]) * e[1]) / (e @ e), 0, 1)
    return np.hypot(x - a[0] - e[0] * t, z - a[1] - e[1] * t), t


def endurecer(V):
    """La cara, más dura que la de nadie: ceño, pómulos, mejillas hundidas, el surco de la nariz a la boca, mentón y quijada. En alturas de cráneo desde los ojos."""
    x, z = np.abs(V[:, 0]) / U, (V[:, 2] - OJO) / U
    cara = paso_suave(CRANEO[1] - .02, CRANEO[1] - .09, V[:, 1]) * (V[:, 2] > MENTON - .05)
    d, t = _al_segmento(x, z, (.055, .105), (.42, .30))                       # la ceja, que baja hacia la nariz
    sale = .060 * np.exp(-(d / .075) ** 2) * (1 - .35 * t)
    sale += .050 * gota(x, z, .085, .115, .055, .06) - .045 * gota(x, z, 0, .15, .030, .10)
    sale += .055 * gota(x, z, .40, -.20, .13, .085) - .085 * gota(x, z, .36, -.52, .13, .16)
    d, t = _al_segmento(x, z, (.12, -.37), (.27, -.72))
    sale += -.036 * np.exp(-(d / .030) ** 2) * np.sin(np.clip(t + .12, 0, 1) * np.pi) + .022 * np.exp(-((d - .07) / .05) ** 2) * paso_suave(.12 + .2 * t, .20 + .2 * t, x)
    sale += .050 * gota(x, z, .06, -.97, .10, .10) - .030 * gota(x, z, 0, -.84, .16, .035)
    sale += .018 * gota(x, z, 0, -.18, .045, .16)
    V = V.copy()
    V[:, 1] -= sale * U * cara
    V[:, 0] += np.sign(V[:, 0]) * U * .055 * gota(x, z, .50, -.78, .16, .16) * (V[:, 1] < CRANEO[1] + .03)
    V[:, 2] -= U * .035 * gota(x, z, .19, -.68, .06, .06) * cara              # la boca, para abajo
    return V


c.V = endurecer(c.V)


# ---------------------------------------------------------------- a qué distancia está cada punto del cuerpo: con eso se hace todo lo que va encima
class Campo:
    """La distancia a la piel (negativa adentro) en una caja, emparejada: lo que se pone encima no copia cada arruga."""

    def __init__(s, lo, hi, paso=.014, veces=2):
        s.o, s.paso = A(lo, float), paso
        s.n = np.ceil((A(hi, float) - s.o) / paso).astype(int) + 1
        P = np.stack(np.meshgrid(*[np.arange(k) * paso + o for k, o in zip(s.n, s.o)], indexing="ij"), -1).reshape(-1, 3)
        N = _arbol_normales
        F = np.empty(len(P))
        for i, p in enumerate(P.tolist()):
            q, m, f, d = _arbol.find_nearest(p)
            F[i] = d if (Vector(p) - q).dot(N[f]) > 0 else -d
        F = F.reshape(s.n)
        for _ in range(veces):
            for e in range(3):
                G = np.pad(F, [(1, 1) if k == e else (0, 0) for k in range(3)], mode="edge")
                F = (np.take(G, range(0, s.n[e]), e) + 2 * F + np.take(G, range(2, s.n[e] + 2), e)) / 4
        s.F = F

    def __call__(s, P):
        q = np.clip((np.asarray(P) - s.o) / s.paso, 0, s.n - 1.001)
        i = q.astype(int)
        f = q - i
        r = 0
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    r = r + s.F[i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz] * np.abs(1 - dx - f[..., 0]) * np.abs(1 - dy - f[..., 1]) * np.abs(1 - dz - f[..., 2])
        return r

    def nace(s, P):
        """Para dónde está afuera."""
        e = .01
        return unidad(np.stack([s(P + np.eye(3)[k] * e) - s(P - np.eye(3)[k] * e) for k in range(3)], -1))

    def apoya(s, P, d):
        """Esos puntos, a esa distancia de la piel."""
        P = np.asarray(P, float).copy()
        for _ in range(6):
            P += s.nace(P) * (d - s(P))[:, None]
        return P


def _medio(V, T, N):
    """Las normales de cada triángulo, promediadas en sus vértices: de qué lado se está no puede depender de un filo."""
    return [Vector(n) for n in unidad(N[T].mean(1))]


_arbol = S._arbol([(c.V, c.T)])
_arbol_normales = _medio(c.V, c.T, S.M.normales(c.V, c.T))


def _ejes(a):
    return np.stack(np.meshgrid(*[np.arange(a.n[k]) * a.paso + a.o[k] for k in range(3)], indexing="ij"), -1)


def _por(f, a):
    """f(P), de a tandas: la caja entera no entra en la memoria."""
    P = _ejes(a)
    r = np.empty(a.n, np.float32)
    for i in range(0, a.n[0], 24):
        r[i:i + 24] = f(P[i:i + 24])
    return r


def _capsula(P, a, b):
    a, e = A(a, float), A(b, float) - A(a, float)
    t = np.clip(((P - a) @ e) / (e @ e), 0, 1)
    return np.linalg.norm(P - a - t[..., None] * e, axis=-1), t


def sin_reves(malla, nace, hasta=-.45):
    """Lo que mira para adentro de una cáscara no se ve nunca: se saca, y su lugar en el mapa y sus triángulos quedan para lo de afuera."""
    V, T = malla.malla() if isinstance(malla, S.Arcilla) else malla
    n = unidad(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]))
    m = S.M.quedan(dict(V=V, T=T), (n * nace(V[T].mean(1))).sum(1) > hasta)
    return entera((m["V"], m["T"]))


def entera(malla, minimo=.02):
    """Sin los pedacitos sueltos: cada uno pide su lugar en el mapa y no se deja achicar."""
    return S._sin_migas(*malla, int(len(malla[1]) * minimo))


def tramo(h, sig, f):
    a, b = H[h], H[sig]
    return a + (b - a) * f, unidad(b - a)


TORSO = Campo((-.05, -.40, .10), (.62, .34, 1.02))
VIENTRE = H["cadera"][2]


def de_torso(P):
    """Lo rígido que va sobre el pecho no se dobla con el brazo."""
    hs, w = c.pesos(P)
    w = w.copy()
    p = hs.index("pecho")
    for i, h in enumerate(hs):
        if h.split("_")[0] in ("brazo", "antebrazo", "clavicula", "cuello", "cabeza", "muslo"):
            a = "cadera" if h.startswith("muslo") else "pecho"
            q = .75 if h.startswith("clavicula") else 1.0
            w[:, hs.index(a)] += w[:, i] * q
            w[:, i] *= 1 - q
    return hs, w


# ---------------------------------------------------------------- dibujos: laminillas atadas y volutas
def laminillas(u, w, anchas, altas):
    """Láminas de laco atadas con cordón. u, w: a lo largo de la fila y para abajo, en casilleros. (alto de 0 a 1, cordón, fila)"""
    f = np.floor(w / altas)
    y = w / altas - f                                                         # 0 arriba, 1 el borde de abajo, que asoma
    x = np.abs(np.mod(u / anchas + .5 * np.mod(f, 2), 1) - .5) * 2            # 0 en el medio, 1 en la junta
    placa = paso_suave(1.0, .80, x) * paso_suave(1.0, .90, y + .14 * x * x) * (.55 + .45 * y)
    cordon = paso_suave(.22, .12, np.abs(x - .45)) * paso_suave(.10, .16, y) * paso_suave(.62, .56, y)
    return placa, cordon, f


def volutas(u, w, talla, sem=0):
    """Karakusa: zarcillos enrulados que se tocan. De 0 (fondo) a 1 (el lomo del zarcillo)."""
    p = np.stack([np.asarray(u) / talla, np.asarray(w) / talla], -1)
    p[..., 0] += .5 * np.mod(np.floor(p[..., 1]), 2)
    i = np.floor(p)
    mejor, r, an, dado = np.full(p.shape[:-1], 9.0), 0, 0, 0
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            k = i + [dx, dy]
            h = np.modf(np.abs(np.sin(k[..., 0] * 127.1 + k[..., 1] * 311.7 + sem) * 43758.5))[0]
            q = p - k - .5 - .20 * np.stack([np.cos(h * 40), np.sin(h * 40)], -1)
            d = np.hypot(q[..., 0], q[..., 1])
            va = d < mejor
            mejor, r, an, dado = np.where(va, d, mejor), np.where(va, d, r), np.where(va, np.arctan2(q[..., 1], q[..., 0]), an), np.where(va, h, dado)
    s = np.mod(an / 2 / np.pi * np.where(dado > .5, 1, -1) + 3.1 * np.sqrt(np.clip(r, 0, 1)) + dado, 1)
    linea = paso_suave(.34, .16, np.abs(s - .5)) * paso_suave(.66, .52, r)
    hoja = paso_suave(.10, .02, np.abs(r - .52 - .05 * np.sin(an * 5 + dado * 9))) * .8
    return np.clip(np.maximum(np.maximum(linea, hoja), paso_suave(.13, .08, r)), 0, 1)


# ---------------------------------------------------------------- el yelmo
_AN = (0, 22, 38, 50, 60, 88, 100, 114, 135, 180)
_BORDE = (.40, .37, .30, .02, -.86, -.98, -.52, -.74, -1.02, -1.16)            # hasta dónde baja, para cada lado: 0 adelante, 180 atrás


def _yelmo_en(P):
    x, y, z = P[..., 0], P[..., 1] - CRANEO[1], P[..., 2]
    q = (z - OJO) / U
    an = np.degrees(np.arctan2(np.abs(x), -y))
    techo = np.interp(q, (-1.3, -.7, -.2, .25, .62, .90, 1.10, 1.28, 1.48, 1.62), (1.16, 1.16, 1.15, 1.17, 1.09, .86, .58, .32, .15, .10))
    techo = techo + .34 * paso_suave(-.45, -1.15, q) * paso_suave(98, 135, an)                                  # la nuca se abre
    techo = techo + .10 * paso_suave(-.45, -.95, q) * paso_suave(100, 85, an)                                  # y las carrilleras, apenas
    r = np.sqrt((x / ANCHO) ** 2 + (y / FONDO) ** 2)
    return (r - techo) * ANCHO * .9, q, an, (q - np.interp(an, _AN, _BORDE)) * U * .8


# las dos orejeras de su lámina: una hoja de escamas a cada lado, que nace en la sien, se despega hacia atrás y termina en punta
_abre = lambda an: 1.17 + .40 * paso_suave(58, 118, an)
_OREJA = A([(60, -.34), (63, .08), (73, .44), (89, .74), (112, 1.00), (117, .70), (118, .30), (113, -.08), (100, -.36), (82, -.50), (66, -.46)], float)


def _en_oreja(an, q):
    """El punto de la orejera que está en ese ángulo y a esa altura."""
    r, a = _abre(an), np.radians(an)
    return np.stack([np.sin(a) * ANCHO * r, CRANEO[1] - np.cos(a) * FONDO * r, OJO + q * U], -1)


def _hoja_oreja(an, q):
    """Cuánto falta para el borde de la orejera, en casilleros; negativo, adentro."""
    k = A([ANCHO * 1.4 * math.pi / 180, U])
    p, v = np.stack([an, q], -1) * k, np.concatenate([S.suave(_OREJA[:5], 12), S.suave(_OREJA[4:], 18)[1:]]) * k
    d, dentro = np.full(p.shape[:-1], 9.0), np.zeros(p.shape[:-1], bool)
    for a, b in zip(v, np.roll(v, -1, 0)):
        e = b - a
        t = np.clip(((p - a) @ e) / max(e @ e, 1e-12), 0, 1)
        d = np.minimum(d, np.linalg.norm(p - a - t[..., None] * e, axis=-1))
        cruza = (a[1] > p[..., 1]) != (b[1] > p[..., 1])
        dentro ^= cruza & (p[..., 0] < a[0] + (p[..., 1] - a[1]) * e[0] / (e[1] if abs(e[1]) > 1e-9 else 1e-9))
    return np.where(dentro, -d, d)


def yelmo():
    a = S.Arcilla((-.0032, CRANEO[1] - FONDO * 1.5, MENTON - .10), (ANCHO * 1.75, CRANEO[1] + FONDO * 1.75, CORONA + .16), .0032)

    def forma(P):
        d, q, an, sobre = _yelmo_en(P)
        rim = np.exp(-(sobre / .010) ** 2)
        return np.maximum(np.maximum(np.maximum(d - .006 * rim, np.where(q < 1.0, -(d + .016 + .004 * rim), -1)), -sobre), (q - 1.50) * U)
    a.F = _por(forma, a)
    a.relieve(lambda P: .0085 * _escama(P)[0] * (1.05 - _escama(P)[1]) * paso_suave(.012, .022, _yelmo_en(P)[3]), .03)
    return a


def orejera():
    a = S.Arcilla((ANCHO * .55, CRANEO[1] - FONDO * 1.1, MENTON), (ANCHO * 2.05, CRANEO[1] + FONDO * 1.2, CORONA + .06), .0036)

    def forma(P):
        x, y = P[..., 0], P[..., 1] - CRANEO[1]
        an, q = np.degrees(np.arctan2(np.abs(x), -y)), (P[..., 2] - OJO) / U
        return np.maximum(np.abs(np.sqrt((x / ANCHO) ** 2 + (y / FONDO) ** 2) - _abre(an)) * ANCHO * .85 - .0080, _hoja_oreja(an, q))
    a.F = _por(forma, a)
    return a


def _escama(P, talla=(21, 8.2)):
    x, y = np.abs(P[:, 0]), P[:, 1] - CRANEO[1]
    q = (P[:, 2] - OJO) / U * talla[1]
    f = np.floor(q)
    cuantas = np.round(talla[0] * np.interp(f / talla[1], (-1, .5, 1.0, 1.4), (1, 1, .62, .34)))
    an = np.arctan2(x, -y) / math.pi * cuantas
    u, v = np.mod(an + .5 * np.mod(f, 2), 1) - .5, q - f
    b = v - (.98 - .90 * np.sqrt(np.clip(1 - (u / .51) ** 2, 0, 1)))
    b = np.where(b < 0, 0, 1) * np.clip(np.abs(b) * 5, 0, 1)
    return b, v, np.modf(np.abs(np.sin(np.floor(an + .5 * np.mod(f, 2)) * 12.98 + f * 78.2) * 43758.5))[0], u


def cresta():
    """Lo dorado del yelmo: la vincha, la cresta hasta la punta, el remate y el filo de las orejeras."""
    a = S.Arcilla((-.0032, CRANEO[1] - FONDO * 1.75, OJO - .16), (ANCHO * 2.3, CRANEO[1] + FONDO * 1.5, CORONA + .27), .0032)
    v = np.linspace(0, 62, 26)
    b = np.interp(v, _AN, _BORDE)
    k = np.interp(b, (-1.3, -.2, .25, .62), (1.16, 1.15, 1.17, 1.09)) + .03
    pts = np.stack([np.sin(np.radians(v)) * ANCHO * k, CRANEO[1] - np.cos(np.radians(v)) * FONDO * k, OJO + b * U], 1)
    a.curva(pts[:22] + [0, 0, .004], [.0105] * 22, .004, tramos=42)
    a.curva(pts[:19] + [0, .002, .030], [.0065] * 19, .003, tramos=36)
    y = CRANEO[1]
    a.curva([(0, y - FONDO * 1.20, OJO + .56 * U), (0, y - FONDO * 1.10, OJO + .80 * U), (0, y - FONDO * .78, OJO + 1.06 * U), (0, y - FONDO * .30, OJO + 1.33 * U), (0, y, OJO + 1.50 * U)], [.017, .015, .013, .012, .014], .006)
    a.curva([(0, y + FONDO * .30, OJO + 1.33 * U), (0, y + FONDO * .78, OJO + 1.06 * U), (0, y + FONDO * 1.10, OJO + .72 * U), (0, y + FONDO * 1.18, OJO + .30 * U)], [.012, .012, .011, .006], .006)
    for z, r in ((1.52, .024), (1.60, .016), (1.67, .020)):
        a.bola((0, y, OJO + z * U), (r, r, r * .7), .006)
    a.curva([(0, y, OJO + 1.68 * U), (0, y + .004, OJO + 1.90 * U), (0, y + .012, OJO + 2.12 * U)], [.015, .0095, .0015], .008)
    a.aro((0, y - FONDO * 1.205, OJO + .60 * U), (0, -1, .22), .027, .0075, .003)                              # donde va la piedra
    borde = np.concatenate([S.suave(_OREJA[:5], 16), S.suave(_OREJA[4:], 26)[1:]])
    a.curva(_en_oreja(borde[:, 0], borde[:, 1]), [.0115] * len(borde), .003, tramos=60)
    return a


def gema(donde, r, hondo=.55):
    a = S.Arcilla(A(donde) - r * 1.4, A(donde) + r * 1.4, r / 9)
    a.bola(donde, (r, r * hondo, r))
    return a


FRONTAL = A([0, CRANEO[1] - FONDO * 1.275, OJO + .605 * U])


# ---------------------------------------------------------------- la coraza, el kimono, las hombreras y lo demás que va pegado al cuerpo
def _boca(z):
    return np.interp(z, (.40, .46, .60, .74, .84, .92), (-.03, .004, .046, .080, .120, .150))


def _corte_coraza(P):
    """Cuánto falta para el borde más cercano; negativo, afuera."""
    x, y, z = np.abs(P[..., 0]), P[..., 1], P[..., 2]
    adelante = np.where(y < .02, (x - _boca(z)) * .92, 1.0)
    cuello = np.maximum(np.hypot(x, (y + .01) * 1.05) - .158, .80 - z)
    brazo = _capsula(P, H["brazo_i"] + (.095, 0, -.02), H["brazo_i"] + (.40, 0, -.34))[0] - .188
    return np.minimum(np.minimum(np.minimum(adelante, cuello), np.minimum(brazo, np.interp(z, (.20, .50, .58, .66), (.40, .385, .372, .365)) - x)), z - (VIENTRE + .085))


def coraza():
    a = S.Arcilla((-.0048, -.36, VIENTRE + .06), (.46, .27, .97), .0048)

    def forma(P):
        co = _corte_coraza(P)
        rim = np.exp(-((co - .006) / .0085) ** 2)
        return np.maximum(np.abs(TORSO(P) - .019 - .003 * rim) - .009 - .0065 * rim, -co)
    a.F = _por(forma, a)
    return a


def _solapa(P):
    x, z = np.abs(P[..., 0]), P[..., 2]
    return x - np.interp(z, (.40, .52, .72, .90), (-.02, .004, .040, .095))


def kimono():
    """Lo que asoma por la abertura: dos solapas, la blanca y la morada, cruzadas en punta."""
    a = S.Arcilla((-.0042, -.34, .38), (.24, .10, .99), .0042)

    def forma(P):
        s = _solapa(P)
        d = TORSO(P)
        capa = np.abs(d - .005 - .007 * paso_suave(.017, .022, s) - .003 * np.exp(-((s - .030) / .006) ** 2)) - .0045
        return np.maximum(np.maximum(capa, -s), np.maximum(np.maximum(.41 - P[..., 2], P[..., 2] - .955), P[..., 0] - .20))
    a.F = _por(forma, a)
    return a


_b0, _bu = tramo("brazo_i", "antebrazo_i", 0)
_bl = float(np.linalg.norm(H["antebrazo_i"] - H["brazo_i"]))
BRAZO = Campo((.22, -.30, .10), (.98, .24, 1.02))


def _en_brazo(P):
    """A lo largo del brazo (0 en el hombro) y cuánto mira para afuera."""
    d = P - _b0
    l = d @ _bu
    fuera = unidad(A([.75, 0, .66]))
    r = d - l[..., None] * _bu
    an = np.arctan2(r[..., 1], r @ fuera)
    return l, an


HOMBRERA = .068                                                                # el alto de cada lámina


def hombrera():
    a = S.Arcilla((.24, -.25, .52), (.62, .19, 1.0), .0046)

    def forma(P):
        l, an = _en_brazo(P)
        w = l + .085
        paso = np.mod(w / HOMBRERA, 1)
        ancho = 1.18 - .10 * paso
        corte = np.minimum(np.minimum(w, 4 * HOMBRERA - .002 - w), (ancho - np.abs(an)) * .13)
        rim = np.exp(-(corte / .008) ** 2)
        return np.maximum(np.abs(BRAZO(P) - .024 - .019 * paso) - .0065 - .003 * rim, -corte)
    a.F = _por(forma, a)
    return a


def brazal(cual):
    p0, u = tramo("antebrazo_i", "mano_i", .22)
    p1, _ = tramo("antebrazo_i", "mano_i", .93)
    a = S.Arcilla(np.minimum(p0, p1) - .13, np.maximum(p0, p1) + .13, .0040)
    largo = float(np.linalg.norm(p1 - p0))
    fuera = unidad(A([.8, .5, .1]) - u * (A([.8, .5, .1]) @ u))
    lado = np.cross(u, fuera)

    def forma(P):
        d = P - p0
        l = d @ u
        an = np.arctan2(d @ lado, d @ fuera)
        corte = np.minimum(l, largo - l)
        base = BRAZO(P)
        if cual == "cuero":
            return np.maximum(np.abs(base - .008) - .006, -corte)
        # el oro: dos aros, y una placa que va por afuera, más angosta hacia la muñeca, con un lomo en el medio
        aro = np.maximum(np.abs(base - .015) - .008, np.abs(corte - .012) - .012)
        c2 = np.minimum(corte - .004, (np.interp(l / largo, (0, .5, 1), (1.05, .70, .95)) - np.abs(an)) * .085)
        rim = np.exp(-((c2 - .004) / .006) ** 2)
        return np.minimum(aro, np.maximum(np.abs(base - .018 - .010 * np.exp(-(an / .16) ** 2)) - .006 - .004 * rim, -c2))
    a.F = _por(forma, a)
    return a


PIERNA = Campo((.10, -.30, -1.26), (.48, .22, -.42))


def greba(cual):
    p0, u = tramo("pierna_i", "pie_i", .52 if cual == "oro" else .36)
    largo = float(np.linalg.norm(H["pie_i"] - H["pierna_i"])) * (.40 if cual == "oro" else .56)
    a = S.Arcilla((.12, -.22, -1.22), (.44, .16, -.68), .0044)

    def forma(P):
        d = P - p0
        l = d @ u
        an = np.abs(np.arctan2(d[..., 0], -d[..., 1]))
        base = PIERNA(P)
        corte = np.minimum(l, largo - l)
        if cual == "vendas":
            return np.maximum(np.abs(base - .014 - .003 * np.sin(l * 120)) - .005, -corte)
        c2 = np.minimum(corte - .012, (1.15 - an) * .08)
        rim = np.exp(-((c2 - .004) / .006) ** 2)
        placa = np.maximum(np.abs(base - .026 - .010 * np.exp(-(an / .20) ** 2)) - .006 - .004 * rim, -c2)
        return np.minimum(placa, np.maximum(np.abs(base - .021) - .008, np.abs(corte - .010) - .009))
    a.F = _por(forma, a)
    return a


# ---------------------------------------------------------------- la hakama, los faldones y el fajín
_eje_pierna = A([(.150, .0, .16), (.182, -.004, -.06), (.212, -.012, -.30), (.240, -.020, -.53), (.268, .020, -.74), (.284, .050, -.93)])
_eje_suave = S.suave(_eje_pierna, 40)
RUEDO = float(_eje_pierna[-1][2])


def _en_pernera(P):
    z = P[..., 2]
    cx, cy = (np.interp(-z, -_eje_suave[:, 2], _eje_suave[:, k]) for k in (0, 1))
    return np.arctan2(P[..., 1] - cy, P[..., 0] - cx), z


def tablas(P):
    """Las tablas de la hakama: nacen en la cintura y se abren hacia el ruedo; la rodilla y el viento las tuercen."""
    an, z = _en_pernera(P)
    baja = np.clip((.18 - z) / (.18 - RUEDO), 0, 1)
    w = an * 13 / (2 * np.pi) + .55 * ruido(P * [1, 1, .45], 2.3, 4) + .35 * np.sin(z * 5.5 + an)
    i = np.floor(w)
    f = w - i
    h = np.modf(np.abs(np.sin(np.mod(i, 13) * 91.7) * 4375.5))[0]
    tri = np.where(f < .72, f / .72, (1 - f) / .28)                            # una cara larga y una corta: tabla planchada, no onda
    r = (tri ** 1.25 - .5) * (.012 + .038 * baja ** .7) * (.60 + .65 * h)
    rod = np.exp(-((z - H["pierna_i"][2]) / .15) ** 2)
    r += rod * .008 * np.sin(z * 46 + 2.6 * np.sin(an * 2) + 3 * ruido(P, 4, 6)) * paso_suave(.2, -.8, np.cos(an - 1.2))      # lo que se arruga detrás de la rodilla
    return r + .009 * fractal(P * [1, 1, .55], 7, 3, 3)


def hakama():
    a = S.Arcilla((-.0066, -.40, RUEDO - .05), (.60, .44, .30), .0066)
    a.curva(_eje_pierna, [.165, .186, .190, .190, .205, .226], .02, tramos=30)
    c0 = H["cadera"]
    a.bola(c0 + (0, .01, -.03), (.272, .190, .20), .06)
    a.palo(c0 + (0, .01, .0), c0 + (0, .01, .17), .262, .240, .05, chato=((0, 1, 0), .74))
    a.F -= (_por(lambda P: tablas(P.reshape(-1, 3)).reshape(P.shape[:-1]) * (np.abs(P[..., 0]) > -1), a) * (np.abs(a.F) < .10))
    P = _ejes(a)
    ola = RUEDO + .016 * np.sin(_en_pernera(P)[0] * 3 + 1) + .03
    a.F = np.maximum(a.F, ola - P[..., 2])                                     # el ruedo, parejo; y abajo, hueca
    a.F = np.maximum(a.F, np.where(P[..., 2] < -.62, -(a.F + .021), -1)).astype(np.float32)
    a.F = np.maximum(a.F, P[..., 2] - (c0[2] + .15)).astype(np.float32)
    return a


def de_hakama(P):
    """La tela va con las dos piernas, y entre medio se reparte: así se estira pareja y no se rompe. Lo de más abajo y atrás, con el ruedo, que llega tarde."""
    cad = paso_suave(H["cadera"][2] - .26, H["cadera"][2] + .02, P[:, 2])
    izq = paso_suave(-.13, .13, P[:, 0])
    baja = paso_suave(H["pierna_i"][2] + .13, H["pierna_i"][2] - .11, P[:, 2])
    vuela = paso_suave(-.60, RUEDO, P[:, 2]) * (.45 + .55 * paso_suave(-.12, .16, P[:, 1])) * .95
    q = 1 - cad
    lado = lambda s: (q * s * (1 - baja), q * s * baja * (1 - vuela), q * s * baja * vuela)
    i, d = lado(izq), lado(1 - izq)
    return ["cadera", "muslo_i", "muslo_d", "pierna_i", "pierna_d", "ruedo_i", "ruedo_d"], np.stack([cad, i[0], d[0], i[1], d[1], i[2], d[2]], 1)


FALDON = (.255, .080, 4)                                                       # de dónde sale, el alto de cada lámina y cuántas


def _en_faldon(P):
    an = np.arctan2(np.abs(P[..., 0]) / 1.22, -P[..., 1])                      # 0 adelante, pi atrás
    w = VIENTRE + FALDON[0] - .128 - P[..., 2]
    panel = an / np.pi * 4.0                                                    # de cada lado: medio adelante, tres, y medio atrás
    return an, w, np.abs(np.mod(panel, 1) - .5), panel


def faldon():
    """Los faldones de la coraza: láminas de laminillas atadas, en paños separados."""
    a = S.Arcilla((-.0048, -.44, -.14), (.54, .42, .30), .0048)

    def forma(P):
        an, w, junta, _ = _en_faldon(P)
        paso = np.clip(np.mod(w / FALDON[1], 1), 0, 1)
        baja = np.clip(w / (FALDON[1] * FALDON[2]), 0, 1)
        R = 1 / np.sqrt((np.sin(an) / (.300 + .115 * baja)) ** 2 + (np.cos(an) / (.252 + .082 * baja)) ** 2) * np.sqrt(np.sin(an) ** 2 + np.cos(an) ** 2)
        rho = np.hypot(P[..., 0], P[..., 1])
        corte = np.minimum(np.minimum(w, FALDON[1] * FALDON[2] - .001 - w), (.5 - junta) * .27 - .007 - .010 * baja)
        return np.maximum(np.abs(rho - R - .016 * paso) * .92 - .0062 - .003 * np.exp(-(corte / .008) ** 2), -corte)
    a.F = _por(forma, a)
    return a


def fajin():
    z0 = VIENTRE + .108
    a = S.Arcilla((-.42, -.40, z0 - .06), (.42, .34, z0 + .16), .0056)
    for k, (dz, g) in enumerate(((0, .030), (.036, .034), (.074, .032), (.106, .025))):
        an = np.linspace(0, 2 * np.pi, 41)
        P = np.stack([.10 * np.sin(an), .05 * np.cos(an) * -1, 0 * an + z0 + dz + .010 * np.sin(an * 2 + k * 1.7)], 1)
        P[:, 0], lado = np.abs(P[:, 0]), np.sign(np.sin(an) + 1e-9)
        for _ in range(30):                                                     # sale del medio hasta apoyarse en la coraza
            d = A([1, 1, 0]) * P
            P += unidad(d + 1e-9) * np.clip(.030 - TORSO(P), -.03, .03)[:, None]
        P[:, 0] *= lado
        for _ in range(3):
            P[:-1] = (np.roll(P[:-1], 1, 0) + 2 * P[:-1] + np.roll(P[:-1], -1, 0)) / 4
        P[-1] = P[0]
        a.curva(P, [g] * 41, .007, tramos=60)
    global NUDO
    NUDO = A([.0, float(P[0][1]) - .030, z0 + .050])
    a.bola(NUDO, (.052, .036, .046), .012)
    a.curva([NUDO + (-.010, 0, .01), NUDO + (.075, -.012, .050), NUDO + (.125, .008, .008), NUDO + (.060, .0, -.018), NUDO], [.020, .026, .024, .018, .014], .010, chato=((0, 1, 0), .62))
    a.curva([NUDO + (.010, 0, .01), NUDO + (-.080, -.012, .042), NUDO + (-.120, .010, -.006), NUDO + (-.055, .0, -.024), NUDO], [.020, .026, .023, .018, .014], .010, chato=((0, 1, 0), .62))
    a.relieve(lambda P: .0042 * np.sin(P[..., 2] * 210 + 6 * ruido(P, 5, 2) + P[..., 0] * 9) + .004 * fractal(P, 14, 2, 3), .02)
    return a


# ---------------------------------------------------------------- la espada, en la mano derecha
_L, _t = c._hacer["mano_d"]
MANGO = (_L @ E.MANGO + _t) * c.alto + c.sube
FILO = unidad(E.EJE_MANGO)
if FILO[2] < 0 and FILO[1] > 0:
    FILO = -FILO
CANTO = unidad(np.cross(FILO, E.PALMA))
CARA_ = np.cross(FILO, CANTO)


def _en_espada(P):
    d = P - MANGO
    return d @ FILO, d @ CANTO, d @ CARA_


_curva = lambda l: .075 * np.clip((l - .1) / 1.4, 0, 1) ** 2                    # la vuelta de un tachi
PUNTA = 1.46


def hoja():
    """La hoja, punto por punto: lomo, arista, filo de verdad y la punta en ángulo. Con arcilla, el filo salía redondo."""
    l = np.concatenate([np.linspace(.085, PUNTA - .13, 27), np.linspace(PUNTA - .12, PUNTA, 11)])
    an = np.interp(l, (.085, .5, PUNTA - .13), (.036, .032, .026))
    q = np.clip((l - (PUNTA - .13)) / .13, 0, 1)
    P = []
    for x, a, k in zip(l, an, q):
        lomo, filo, gr = a * .90, -a * (1 - k ** 1.7) + a * .90 * k ** 1.7, .0085 * (1 - .75 * k)
        arista = lomo * .42 + filo * .08 + (lomo - filo) * .02
        sec = [(filo, 0), (filo * .55 + arista * .45, gr * .62), (arista, gr), (lomo * .96, gr * .72), (lomo, 0), (lomo * .96, -gr * .72), (arista, -gr), (filo * .55 + arista * .45, -gr * .62)]
        P.append([MANGO + FILO * x + CANTO * (_curva(x) + w) + CARA_ * g for w, g in sec])
    P = A(P)
    n, k = P.shape[:2]
    V = np.concatenate([P.reshape(-1, 3), [P[-1].mean(0), P[0].mean(0)]])
    T = []
    for i in range(n - 1):
        for j in range(k):
            a, b, e, d = i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j
            T += [(a, b, e), (a, e, d)]
    for j in range(k):
        T += [((n - 1) * k + j, (n - 1) * k + (j + 1) % k, n * k), ((j + 1) % k, j, n * k + 1)]
    T = A(T)
    a, b, e = (V[T[:, i]] - V.mean(0) for i in range(3))
    return V, T if (np.cross(a, b) * e).sum() > 0 else T[:, ::-1]


def empunadura(cual):
    a = S.Arcilla(MANGO - .26, MANGO + .26, .0040)
    if cual == "mango":
        a.palo(MANGO - FILO * .20, MANGO + FILO * .085, .0215, .0235, chato=(CARA_, .82))

        def rombos(Q):
            l, w, g = _en_espada(Q)
            t = np.arctan2(g, w) / np.pi
            return .0050 * np.maximum(np.abs(np.sin((l * 19 + t) * np.pi)), np.abs(np.sin((l * 19 - t) * np.pi))) ** 3
        a.relieve(rombos, .02)
        return a
    q = MANGO + FILO * .095
    a.palo(q - FILO * .008, q + FILO * .008, .043, .043, .002)
    a.aro(q, FILO, .043, .0070, .003)
    a.palo(q + FILO * .008, q + FILO * .034, .024, .021, .004, chato=(CARA_, .6))
    a.palo(MANGO - FILO * .190, MANGO - FILO * .216, .025, .030, .006)
    a.aro(MANGO - FILO * .236, CARA_, .017, .006, .004)
    for s in (1, -1):                                                           # las garras de la guarda, de la lámina
        a.curva([q, q + CANTO * s * .062 + FILO * .006, q + CANTO * s * .110 + FILO * .046, q + CANTO * s * .112 + FILO * .100, q + CANTO * s * .084 + FILO * .150], [.020, .021, .0175, .011, .0015], .008, chato=(CARA_, .72))
        a.curva([q, q + CANTO * s * .055 - FILO * .012, q + CANTO * s * .094 - FILO * .046, q + CANTO * s * .098 - FILO * .080], [.016, .015, .010, .0015], .008, chato=(CARA_, .72))
    return a


# ---------------------------------------------------------------- la estola y las puntas del fajín: láminas finas, con pliegues, colgadas de sus cadenas de huesos
_z = HOMBRO_Z
# de la cintura, donde se mete en el fajín, sube por el pecho, pasa por el hombro y hace el arco por detrás de la cabeza hasta el otro lado
_MEDIO = [((.105, -.27, VIENTRE + .125), .070, (0, -1, 0)), ((.135, -.30, VIENTRE + .235), .085, (0, -1, 0)), ((.182, -.29, _z - .20), .150, (0, -1, .05)), ((.222, -.23, _z - .02), .185, (.1, -1, .5)),
          ((.245, -.10, _z + .115), .190, (.2, -.4, 1)), ((.285, .08, _z + .165), .190, (.4, -.1, 1)), ((.400, .255, _z + .270), .215, (.9, -.5, .7)), ((.490, .380, _z + .470), .265, (1, -.7, .3)),
          ((.430, .500, _z + .690), .300, (.7, -.8, .5)), ((.235, .570, _z + .835), .270, (.3, -.8, .9))]
_CUELGA_ARCO = [6, 7, 8, 9, 10, 11, 12, 13, 14]                                 # los puntos del camino que llevan hueso propio: del 5 para adelante y del 15 para atrás, con el pecho
_COLAS = {"i": [(.250, .03, _z + .118), (.335, .20, _z + .110), (.500, .44, _z - .02), (.640, .72, _z - .20), (.735, 1.02, _z - .24), (.860, 1.34, _z - .40), (.985, 1.66, _z - .42), (1.13, 1.96, _z - .58)],
          "d": [(-.250, .03, _z + .118), (-.330, .21, _z + .095), (-.455, .46, _z - .10), (-.500, .76, _z - .34), (-.610, 1.07, _z - .46), (-.640, 1.40, _z - .68), (-.780, 1.70, _z - .78), (-.830, 1.98, _z - 1.00)]}


def _camino():
    """Los puntos del arco entero, de una punta a la otra, su ancho y para dónde mira."""
    izq = [(A(p), a, A(n, float)) for p, a, n in _MEDIO]
    der = [(p * [-1, 1, 1], a, n * [-1, 1, 1]) for p, a, n in izq]
    todo = izq + [(A([.02, .590, _z + .880]), .215, A([0., -.75, 1]))] + der[::-1]
    P, an, af = (A([q[k] for q in todo]) for k in range(3))
    pega = np.r_[0:6, len(P) - 6:len(P)]
    z = A([-1, 1, 1])
    esp = np.where(P[pega, :1] < 0, z, 1.0)
    P[pega] = TORSO.apoya(P[pega] * esp, .060) * esp                            # apoyada en la coraza, no adentro
    for i in (0, 1, -2, -1):                                                    # y abajo, metida adentro del fajín
        e = A([np.sign(P[i, 0]), 1, 1])
        P[i] = TORSO.apoya((P[i] * e)[None], .022 if i in (0, -1) else .036)[0] * e
    P[8:13] += [-.045, 0, 0]                                                    # nada es del todo parejo
    P[11:15, 2] -= A([.06, .11, .13, .06])
    return P, an, af


def atado(V, nombres, W):
    """Los pesos de esos puntos, para que los encuentre taller_sabios, que pregunta por el lugar."""
    de = {tuple(k): i for i, k in enumerate(np.round(V, 7).tolist())}
    return lambda Q: (nombres, W[[de[tuple(k)] for k in np.round(Q, 7).tolist()]])


def _tela(P, ancho, afuera, filas, columnas, pliegue, ondula, nudos, ancla, flamea, u=(0, 1), giro=0.0, luz=.84):
    """P: el camino. pliegue: cuánto se frunce a lo ancho. nudos: {punto del camino: hueso}. ancla: el hueso, o f(V) -> pesos, de lo que no tiene nudo."""
    K = len(P) - 1
    s = np.linspace(0, 1, filas + 1)
    eje = S.suave(P, filas)
    t = unidad(np.gradient(eje, axis=0))
    af = np.broadcast_to(A(afuera, float), P.shape) if np.ndim(afuera) == 1 else A(afuera, float)
    af = S.suave(af, filas)
    af = unidad(af - t * (af * t).sum(1, keepdims=True))
    lado = np.cross(t, af)
    q_ = (s * 6.0 + giro)
    g = .55 * np.sin(q_ * 1.3 + giro) * np.interp(s, *np.array(ondula[1]).T) if len(ondula) > 1 else 0 * s      # la lámina se va girando sobre su eje
    af, lado = af * np.cos(g)[:, None] + lado * np.sin(g)[:, None], lado * np.cos(g)[:, None] - af * np.sin(g)[:, None]
    an = S.suave(A(ancho, float), filas)
    pl = np.interp(s, np.linspace(0, 1, len(pliegue)), pliegue)
    x = np.linspace(-.5, .5, columnas + 1)[None]
    S_ = s[:, None] * K
    vive = lambda n, d: .15 + .85 * paso_suave(-.45, .75, np.sin(S_ * n + d + giro * 2 + x * 2.0))                       # un pliegue nace, se abre y se pierde
    frunce = .95 * vive(.83, 0) * np.sin(x * 9.0 + 1.6 * np.sin(S_ * .47 + giro + 1) + S_ * .30) + .75 * np.sin(x * 15.0 + 1.1 * np.sin(S_ * .9 + giro) + S_ * .35) * vive(1.27, 2.0) + .80 * vive(1.9, 4.0) * np.sin(x * 29.0 - 1.7 + .8 * np.sin(S_ * 1.3 + 2 + giro)) + .9 * (np.abs(x) * 2) ** 3 * np.sin(S_ * 1.7 + np.sign(x) + giro)
    frunce = frunce * pl[:, None] + ondula[0] * np.sin(S_ * 1.55 + giro + x * 1.2) * np.clip(s * 4, 0, 1)[:, None] * np.clip((1 - s) * 40, 0, 1)[:, None]
    M = eje[:, None] + lado[:, None] * (an[:, None] * x)[..., None] + af[:, None] * frunce[..., None]
    if callable(ancla) and len(nudos) > 7:                                      # lo del arco que cruza el pecho: cada punto, por encima de la coraza
        cerca = np.repeat((s < .30) | (s > .70), columnas + 1)
        Q = M.reshape(-1, 3)[cerca]
        esp = np.where(Q[:, :1] < 0, A([-1, 1, 1]), 1.0)
        hundido = np.clip(.050 * paso_suave(VIENTRE + .19, VIENTRE + .27, Q[:, 2]) + .5 * (frunce.ravel()[cerca] + .012) - TORSO(Q * esp), 0, .05) * (Q[:, 2] < _z + .16)
        M.reshape(-1, 3)[cerca] = Q + (TORSO.nace(Q * esp) * hundido[:, None]) * esp
    V, T, UV = S.grilla(M)
    f = np.repeat(np.interp(s, np.linspace(0, 1, len(flamea)), flamea), columnas + 1)
    f = f * np.tile(.55 + .45 * (np.abs(x[0]) * 2) ** 2, filas + 1)
    donde = np.repeat(s * K, columnas + 1)
    nombres = list(nudos.values())
    lejos = np.stack([np.abs(donde - k) for k in nudos], 1)                       # cada punto, entre tres huesos: con dos, la tela se quebraba en cada uno
    W = np.where(lejos < .5, .75 - lejos ** 2, .5 * np.clip(1.5 - lejos, 0, None) ** 2)
    resto = 1 - W.sum(1, keepdims=True)
    hs, w = (ancla(V) if callable(ancla) else ([ancla], np.ones((len(V), 1))))
    W = np.concatenate([W, w * resto], 1)
    return dict(V=V, T=T, UV=UV * [u[1] - u[0], 1] + [u[0], 0], hueso=atado(V, nombres + hs, W), cera=np.stack([luz + 0 * f, f, 1 + 0 * f], 1), tapa=False)


_ARCO = _camino()
_nudos_arco = {k: f"arco_{i}" for i, k in enumerate(_CUELGA_ARCO)}


def estola(nivel):
    f, k, f2, k2 = ((110, 10, 46, 12), (44, 6, 22, 6), (16, 2, 8, 2))[nivel]
    P, an, af = _ARCO
    q = (1, 1, .5)[nivel]
    r = [_tela(P, an, af, f, k, A([.008, .008, .008, .009, .013, .022, .032, .036, .034, .032, .034, .036, .032, .022, .013, .009, .008, .008, .008]) * q, (.018, ((0, 0), (.3, 0), (.42, .6), (.58, .6), (.7, 0), (1, 0))), _nudos_arco,
               de_torso, (0, 0, 0, .04, .20, .40, .50, .40, .20, .04, 0, 0, 0), u=(.02, .98))]
    for l, g in (("i", 0.4), ("d", 2.1)):
        p = A(_COLAS[l])
        p[0] = (TORSO.apoya(A([[abs(p[0][0]), p[0][1], p[0][2]]]), .034) * [np.sign(p[0][0]), 1, 1])[0]
        x = 1 if l == "i" else -1
        r.append(_tela(p, (.110, .230, .330, .370, .370, .330, .240, .050), [(x * .5, .3, 1), (x * .6, .2, 1), (x * .7, .2, .9), (x * .6, .2, 1), (x * .5, .3, 1), (x * .6, .1, 1), (x * .4, .2, 1), (x * .5, .2, 1)], f2, k2,
                       A([.018, .030, .036, .034, .032, .030, .026, .018]) * q, (.050, ((0, 0), (.15, .4), (.5, 1), (1, 1.2))), {j: f"cola{j}_{l}" for j in range(1, 8)}, de_torso, (0, .15, .35, .55, .75, .9, 1.0), u=(.40, 1), giro=g))
    return r


_PUNTAS = {}


def puntas(nivel):
    f, k = ((14, 5), (7, 2), (3, 1))[nivel]
    r = []
    for l, x, largo in (("i", 1, .60), ("d", -1, .50)):
        n = NUDO + (x * .018, -.012, -.020)
        p = _PUNTAS.setdefault(l, A([n, n + (x * .035, -.045, -largo * .30), n + (x * .070, -.050, -largo * .65), n + (x * .110, -.040, -largo)]))
        r.append(_tela(p, (.050, .085, .115, .125), (0, -1, .1), f, k, A([.008, .012, .012, .010]) * (nivel < 2), (.012,), {j: f"punta{j}_{l}" for j in range(1, 4)}, "cadera", (0, .1, .25, .4), giro=x, luz=.70))
        for m in r[-1:]:
            m["cera"][:, 2] = 0
    return r


def seda(u, v):
    """Raso con volutas tejidas apenas más claras, y una guarda de hilo de oro en cada orilla y en la punta. El oro (metal) no se tiñe: ver el sombreador."""
    y = np.abs(v - .5) * 2
    fin = (1 - u) * 4.0 / .175                                                  # lo mismo, a lo largo, en medios anchos
    borde = np.minimum(1 - y, np.where(u > .5, fin, 9))
    ur = np.stack([u * 14, v * 1.2, 0 * u], 1)
    aguas = fractal(ur, (1.0, 2.6, 1), 3, 3)
    pl = np.sin((v - .5) * 21 + 2.6 * ruido(ur * [.55, .6, 1], 1.0, 5)) * .5 + .5 * np.sin((v - .5) * 41 + 4 * ruido(ur * [.4, .5, 1], 1.0, 8))
    dib = volutas(u * 4.0, v * .33, .105, 3) * paso_suave(.30, .36, borde)
    trama = np.sin(u * 5200) * np.sin(v * 900)
    lum = .285 + .035 * pl + .012 * aguas + .075 * dib + .006 * trama
    franja = paso_suave(.045, .06, borde) * paso_suave(.215, .20, borde)
    raya_ = lambda a, b: paso_suave(a, a + .010, borde) * paso_suave(b, b - .010, borde)
    largo = np.where(fin < 1 - y, v * 11, u * 118)
    ola = np.abs(borde - .130 - .030 * np.sin(largo * 2 * np.pi))                # un zarcillo entre dos filetes
    oro_ = np.clip(raya_(.045, .078) + raya_(.185, .212) + paso_suave(.020, .010, ola), 0, 1)
    hilo = .82 + .25 * np.sin(u * 2600 + borde * 60)
    col = mezcla(np.repeat(np.clip(lum - .12 * franja, .05, .92)[:, None], 3, 1), A([.92, .66, .28]) * hilo[:, None], oro_)
    deshila = .010 * ruido(np.stack([u * 700, y, 0 * u], 1), 1.0, 2)
    alfa = np.clip((borde - .016 - deshila) * 60, 0, 1)
    return dict(color=col, alfa=alfa, metal=.85 * oro_, alto=.0016 * pl + .0002 * dib + .0014 * oro_ + .00015 * trama + .0025 * paso_suave(.0, .03, borde) * paso_suave(.06, .035, borde),
                rug=.66 - .13 * dib + .02 * aguas - .30 * oro_)


def seda_morada(u, v):
    y = np.abs(v - .5) * 2
    borde = np.minimum(1 - y, (1 - u) * 8)
    pl = np.sin((v - .5) * 17 + np.sin(u * 7))
    linea = paso_suave(.12, .16, borde) * paso_suave(.26, .22, borde)
    fleco = np.clip((borde - .02) * 30, 0, 1)
    col = mezcla(np.broadcast_to([.36, .055, .30], (len(u), 3)) * (.85 + .22 * pl + .12 * ruido(np.stack([u * 9, v * 5, 0 * u], 1), 1, 3))[:, None], [.90, .64, .28], linea)
    return dict(color=col, alfa=fleco, metal=.8 * linea, alto=.004 * pl + .0012 * linea, rug=.46 - .1 * linea)


# ---------------------------------------------------------------- la pintura
_ORO, _ORO2, _HONDO = A([.90, .58, .19]), A([1.0, .80, .42]), A([.17, .070, .025])


def dorado(P, cav, ao, realce, ralo=0.0, tono=1.0):
    """Oro viejo: claro donde se toca, tostado en lo hondo, con rayas y manchas. realce: de 0 (fondo) a 1 (lo labrado)."""
    k = np.clip(paso_suave(.08, -.7, cav) + .55 * paso_suave(.8, .35, ao), 0, 1)
    mancha = fractal(P, 9, 3, 11)
    raya = paso_suave(.93, .985, lomos(P * [1, 1.6, .7], 26, 2, 4))
    co = mezcla(np.broadcast_to(_ORO * tono, (len(P), 3)) * (1 + .20 * mancha)[:, None], _ORO2 * tono, np.clip(.75 * realce + .35 * paso_suave(.2, .9, cav), 0, 1))
    co = mezcla(co, _HONDO, np.clip(.85 * k + .52 * (1 - realce) * (1 - ralo), 0, .92))
    co = mezcla(co, [1.0, .90, .66], .35 * raya * (1 - k))
    return dict(color=co, metal=np.clip(.92 - .45 * k - .15 * (1 - realce), 0, 1), rug=np.clip(.27 + .22 * (1 - realce) + .25 * k + .08 * mancha + .06 * raya, .15, 1))


def retoque(col, P, N, cav, ao):
    luz = (col @ A([.3, .59, .11]))[:, None]
    m, m2 = fractal(P, 5.5, 3, 21), fractal(P, 17, 3, 22)
    ceniza = mezcla(np.broadcast_to([.95, .84, 1.17], (len(P), 3)), [.84, .95, 1.10], np.clip(.5 + m, 0, 1))                 # lila en un lado, verdoso de plata en otro, como en su ícono
    col = mezcla(col, luz * ceniza, np.full(len(P), .72)) * (.47 * (1 + .22 * m + .20 * m2))[:, None]
    col = col * mezcla(np.ones((len(P), 3)), [.38, .24, .46], np.clip(-cav * 2.4 + .55 * paso_suave(.75, .35, ao), 0, 1))
    col = col * (1 + .55 * np.clip(cav * 1.6, 0, 1))[:, None]
    brazo = paso_suave(.36, .44, np.abs(P[:, 0]))
    vena = paso_suave(.945, .985, lomos(P, 6.5, 2, 31)) * brazo
    col = mezcla(col, col * [.55, .42, .95], .75 * vena)
    tinta = tatuaje(P)
    return mezcla(col, luz * [.10, .035, .20] + [.004, .001, .010], .55 * tinta * (.80 + .20 * m2))


def tatuaje(P):
    """Nubes y olas en tinta violeta por el brazo, del hombro a la muñeca, con la piel que asoma entre medio."""
    x = np.abs(P[:, 0])
    Q = np.stack([x, P[:, 1], P[:, 2]], 1)
    l, an = _en_brazo(Q)
    d = Q - H["antebrazo_i"]
    en = paso_suave(.02, .06, l) * paso_suave(-.02, .0, -(d @ unidad(H["mano_i"] - H["antebrazo_i"])) + .30) * (x > .36)
    tuerce = np.stack([an * .9, l * 6, 0 * l], 1)
    v = volutas(an * .13 + .035 * ruido(tuerce, 1.0, 5), l + .035 * ruido(tuerce, 1.0, 6), .125, 9)
    masa = paso_suave(.02, .30, ruido(tuerce, .9, 12) + .16)                    # en manchones, y entre medio la piel limpia: parejo, parecía papel pintado
    return en * paso_suave(.25, .55, v) * masa


_piel = c.piel(retoque, 1.5)
TRAZOS = [  # el kumadori, en alturas de cráneo desde los ojos: por dónde va, el ancho en cada punto y cuánto es negro
    ([(.07, .115), (.20, .150), (.36, .285), (.52, .400)], (.026, .046, .046, .006), 1.0),
    ([(.085, -.035), (.19, .060), (.34, .030), (.52, .110), (.66, .260)], (.014, .020, .030, .034, .004), .85),
    ([(.10, -.090), (.24, -.110), (.40, -.050), (.56, .060)], (.010, .024, .026, .006), .35),
    ([(.130, -.260), (.250, -.250), (.400, -.330), (.480, -.520), (.440, -.740)], (.008, .036, .046, .038, .005), .15),
    ([(.045, .180), (.055, .300), (.100, .420)], (.008, .020, .020), .2),
    ([(.225, -.700), (.255, -.800), (.215, -.940)], (.006, .024, .006), .2),
    ([(0, -.790), (0, -.880), (0, -.960)], (.012, .024, .008), .1),
]


def kumadori(P):
    """(violeta, negro) de 0 a 1 en cada punto de la cara. Un borde neto y el otro esfumado, como el pincel y el dedo."""
    x, z = np.abs(P[:, 0]) / U, (P[:, 2] - OJO) / U
    x = x + .010 * ruido(P, 16, 5)
    cara = (P[:, 1] < CRANEO[1] - .035) * (z > -1.02)
    v, n = np.zeros(len(P)), np.zeros(len(P))
    for pts, an, negro in TRAZOS:
        q = S.suave(A(pts, float), 14)
        w = S.suave(A(an, float), 14)
        d, m = np.full(len(P), 9.0), np.zeros(len(P))
        for i in range(14):
            e, t = _al_segmento(x, z, q[i], q[i + 1])
            e = e - (w[i] + (w[i + 1] - w[i]) * t)
            va = e < d
            d, m = np.where(va, e, d), np.where(va, (w[i] + w[i + 1]) * .5, m)
        neto = paso_suave(.007, -.007, d)
        humo = .55 * np.exp(-np.clip(d, 0, 9) / .045) * paso_suave(0, .015, m)
        v = np.maximum(v, np.maximum(neto, humo))
        n = np.maximum(n, neto * negro)
    return v * cara, n * cara


def pinta_cuerpo(P, N, cav, ao, uv):
    r = _piel(P, N, cav, ao, uv)
    v, n = kumadori(P)
    seco = .85 + .15 * fractal(P, 60, 2, 8)
    r["color"] = mezcla(r["color"], [.235, .035, .36], .90 * v * seco)
    r["color"] = mezcla(r["color"], [.035, .018, .055], .92 * n * seco)
    r["rug"] = np.clip(r["rug"] * 1.02 + .05 - .10 * v, .3, 1)
    r["alto_px"] = r["alto_px"] + .0006 * v
    yema = paso_suave(H["yemas_i"][2] + .0, H["yemas_i"][2] - .05, P[:, 2]) * (np.abs(P[:, 0]) > .7)      # las puntas de los dedos, como quemadas por lo que agarra
    r["color"] = mezcla(r["color"], [.16, .05, .24], .22 * yema)
    return r


_ojo = [c.ojos[0][c.ojos[0][:, 0] * s > 0] for s in (1, -1)]
_oc = [A([(q[:, k].min() + q[:, k].max()) / 2 for k in range(3)]) for q in _ojo]
_or = float(np.ptp(_ojo[0][:, 0]) / 2)
for _k in (0, 1):
    _oc[_k][1] = _ojo[_k][:, 1].min() + _or


def pinta_ojo(P, N, cav, ao, uv):
    """Carbón encendido: la córnea casi negra y el iris violeta, que da luz (la clase «brilla» del sombreador)."""
    q = np.where(P[:, :1] > 0, P - _oc[0], P - _oc[1])
    r = np.hypot(q[:, 0], q[:, 2] + .001) / _or
    an = np.arctan2(q[:, 2], q[:, 0])
    iris = paso_suave(.56, .50, r)
    rayo = .75 + .25 * np.sin(an * 23 + 3 * np.sin(an * 5))
    co = mezcla(np.broadcast_to([.10, .045, .12], (len(P), 3)), A([.58, .12, 1.0]) * rayo[:, None], iris)
    co = mezcla(co, [.90, .62, 1.0], .8 * iris * paso_suave(.20, .30, r) * paso_suave(.44, .30, r))
    co = mezcla(co, [.05, .0, .07], paso_suave(.17, .13, r))
    return dict(color=co, rug=.08, ao=1.0)


def plata(P, N, cav, ao, _):
    e, v, azar, u = _escama(P)
    k = np.clip(paso_suave(.1, -.7, cav) + .6 * paso_suave(.8, .4, ao), 0, 1)
    mancha = fractal(P, 11, 3, 6)
    co = mezcla(np.broadcast_to([.60, .64, .73], (len(P), 3)), [.88, .91, .98], np.clip(e * (1.0 - v) * 1.1, 0, 1)) * (.80 + .32 * azar + .12 * mancha)[:, None]
    co = mezcla(co, [.050, .045, .085], np.clip(.92 * (1 - e) + .85 * k, 0, 1))
    clavo = paso_suave(.11, .07, np.hypot(u, (v - .42) * .9))
    co = mezcla(co, _ORO2 * .9, clavo * e)

    def alto(Q):
        e, v, _, u = _escama(Q)
        return .0045 * e * (1.1 - v) - .0022 * np.abs(u) * e + .0022 * paso_suave(.11, .07, np.hypot(u, (v - .42) * .9)) + .0005 * fractal(Q, 60, 2, 3)
    return dict(color=co, metal=np.clip(.90 - .5 * k, 0, 1), rug=.24 + .22 * (1 - e) + .12 * azar + .08 * mancha, alto=alto)


def liso(tono=1.0):
    def pinta(P, N, cav, ao, _):
        return dorado(P, cav, ao, np.full(len(P), .72), tono=tono) | dict(alto=lambda Q: .0009 * fractal(Q, 48, 2, 5))
    return pinta


def _labrado(P):
    """El relieve de la coraza: una guarda con perlas a lo largo de los bordes y, adentro, volutas sobre fondo picado."""
    co = _corte_coraza(P)
    u, w = np.arctan2(np.abs(P[:, 0]), -P[:, 1]) * .29, P[:, 2]
    rol = volutas(u, w, .105, 1) * paso_suave(.052, .060, co)
    filete = paso_suave(.012, .016, co) * paso_suave(.022, .018, co) + paso_suave(.040, .043, co) * paso_suave(.050, .047, co)
    perla = np.clip(1 - S.celdas(P * [1, 1, 1], 46, 3)[0] * 1.5, 0, 1) * paso_suave(.022, .025, co) * paso_suave(.040, .037, co)
    return np.clip(np.maximum(np.maximum(rol, filete), perla * 1.3), 0, 1), co


def oro_labrado(P, N, cav, ao, _):
    h, co = _labrado(P)
    borde = paso_suave(.014, .008, co)
    r = dorado(P, cav, ao, np.maximum(h, borde))
    return r | dict(alto=lambda Q: .0062 * _labrado(Q)[0] - .0010 * np.clip(1 - S.celdas(Q, 95, 7)[0] * 1.6, 0, 1) * (1 - _labrado(Q)[0]))


def _pinta_laminas(uw, anchas, altas, laco=(.115, .050, .16)):
    """Laminillas de oro atadas con cordón violeta; una fila de oro, y la de abajo, de laco."""
    def pinta(P, N, cav, ao, _):
        placa, cordon, f = laminillas(*uw(P), anchas, altas)
        r = dorado(P, cav, ao, np.clip(placa * 1.1 - .15, 0, 1))
        cord = cordon * .95
        r["color"] = mezcla(r["color"], A([.42, .12, .56]) * (.72 + .45 * np.sin(uw(P)[1] * 900 + uw(P)[0] * 500) * .5)[:, None], cord)
        r["metal"], r["rug"] = r["metal"] * (1 - cord), r["rug"] * (1 - cord) + .75 * cord
        return r | dict(alto=lambda Q: (lambda t: .0050 * t[0] + .0030 * t[1])(laminillas(*uw(Q), anchas, altas)))
    return pinta


def _uw_faldon(P):
    an, w, junta, panel = _en_faldon(P)
    return an * .36, w


def _uw_hombrera(P):
    l, an = _en_brazo(P)
    return an * .15 + .5, l + .085


def cuero(P, N, cav, ao, _):
    v = S.celdas(P, 40, 5)
    m = fractal(P, 12, 3, 2)
    gasta = np.clip(paso_suave(.25, .9, cav) * .8, 0, 1)
    co = mezcla(np.broadcast_to([.085, .058, .080], (len(P), 3)) * (1 + .35 * m)[:, None], [.27, .19, .20], gasta)
    return dict(color=mezcla(co, [.020, .014, .022], paso_suave(.16, .03, v[1] - v[0])), rug=.50 + .15 * m - .10 * gasta, alto=lambda Q: .0020 * paso_suave(0, .22, S.celdas(Q, 40, 5)[1] - S.celdas(Q, 40, 5)[0]))


def vendas(P, N, cav, ao, _):
    v = .5 + .5 * np.sin((P[:, 2] + .15 * P[:, 0]) * 210)
    return dict(color=mezcla(np.broadcast_to([.30, .17, .36], (len(P), 3)), [.10, .045, .13], np.clip(paso_suave(.35, .05, v) + paso_suave(.1, -.6, cav), 0, 1)) * (1 + .2 * fractal(P, 20, 2, 3))[:, None], rug=.82, alto=lambda Q: .0035 * np.abs(np.sin((Q[:, 2] + .15 * Q[:, 0]) * 105)))


def lila(P, N, cav, ao, _):
    """Seda gruesa: lila arriba, que se va haciendo índigo hacia el ruedo; con flores tejidas, una guarda de olas y el filo de oro."""
    an, z = _en_pernera(P)
    m = fractal(P * [1, 1, .4], 6, 3, 2)
    baja = paso_suave(-.18, RUEDO + .06, z + .06 * m)
    u = an * .21
    a, b = np.mod(z * 8.5 + .5 * np.mod(np.floor(u * 8.5), 2), 1) - .5, np.mod(u * 8.5, 1) - .5
    r, t = np.hypot(a, b), np.arctan2(a, b)
    flor = paso_suave(.035, -.015, r - .24 - .07 * np.cos(t * 5)) * paso_suave(.045, .075, r) * (1 - .8 * paso_suave(.13, .11, np.abs(r - .13) * 4))
    co = mezcla(np.broadcast_to([.515, .385, .720], (len(P), 3)), [.155, .085, .335], baja) * (1 + .13 * m)[:, None]
    co = mezcla(co, co * 1.30 + .035, .75 * flor)
    co = mezcla(co, co * [.30, .24, .42], np.clip(1.15 * paso_suave(.10, -.65, cav) + .5 * paso_suave(.75, .35, ao), 0, .92))
    co = co * (1 + .38 * np.clip(cav, 0, 1))[:, None]
    ola = z - (RUEDO + .030 + .016 * np.sin(an * 3 + 1))
    filo = paso_suave(.004, .007, ola) * paso_suave(.022, .018, ola) + paso_suave(.076, .078, ola) * paso_suave(.085, .083, ola)
    cu = np.mod(u * 11 + .5, 1) - .5
    mar = paso_suave(.10, .04, np.abs(np.mod(np.hypot(cu, (ola - .018) * 13) * 3.2, 1) - .5)) * paso_suave(.022, .028, ola) * paso_suave(.074, .068, ola) * (np.hypot(cu, (ola - .018) * 13) < .62)
    oro_ = np.clip(filo + .8 * mar, 0, 1)
    co = mezcla(co, _ORO2 * .92, oro_)
    hilo = lambda Q: np.sin(Q[:, 2] * 700) * np.sin((Q[:, 0] + Q[:, 1]) * 700)
    return dict(color=co, metal=.75 * oro_, rug=.60 - .16 * flor - .20 * oro_ + .06 * m, alto=lambda Q: .00035 * hilo(Q) + .0011 * fractal(Q * [1, 1, .5], 30, 2, 4))


def pinta_kimono(P, N, cav, ao, _):
    s = _solapa(P)
    blanco = paso_suave(.021, .017, s)
    hondo = np.clip(paso_suave(.1, -.6, cav) + .7 * paso_suave(.8, .3, ao), 0, 1)
    dib = volutas(P[:, 0] + .3 * P[:, 2], P[:, 2], .05, 5)
    co = mezcla(np.broadcast_to([.43, .055, .33], (len(P), 3)) * (1 + .30 * dib)[:, None], [.76, .72, .80], blanco)
    return dict(color=mezcla(co, co * [.28, .20, .34], hondo), rug=.55 - .12 * dib * (1 - blanco), alto=lambda Q: .0005 * np.sin(Q[:, 2] * 640) * np.sin(Q[:, 0] * 640) + .0008 * volutas(Q[:, 0] + .3 * Q[:, 2], Q[:, 2], .05, 5))


def morada(P, N, cav, ao, _):
    m = fractal(P, 9, 2, 3)
    co = np.broadcast_to([.40, .062, .33], (len(P), 3)) * (1 + .25 * m + .10 * np.sin(P[:, 2] * 420))[:, None]
    return dict(color=mezcla(co, [.085, .012, .085], np.clip(paso_suave(.10, -.6, cav) + .5 * paso_suave(.8, .3, ao), 0, 1)) * (1 + .4 * np.clip(cav, 0, 1))[:, None], rug=.52 + .08 * m, alto=lambda Q: .0006 * np.sin(Q[:, 2] * 420))


def piedra(P, N, cav, ao, _):
    q = fractal(P, 60, 3, 9)
    d = (P - FRONTAL) / .021
    hondo = paso_suave(.15, 1.0, np.hypot(d[:, 0], d[:, 2])) - .55 * np.exp(-((d[:, 0] + .3) ** 2 + (d[:, 2] - .35) ** 2) / .05)
    return dict(color=mezcla(np.broadcast_to([.78, .42, 1.0], (len(P), 3)), [.16, .02, .36], np.clip(hondo + .5 * q, 0, 1)), rug=.06, ao=1.0)


def acero(P, N, cav, ao, _):
    l, w, g = _en_espada(P)
    x = w - _curva(l)
    ancho = np.interp(l, (.085, .5, PUNTA - .13, PUNTA), (.036, .032, .026, .010))
    f = (x + ancho) / (2 * ancho)                                               # 0 en el filo, 1 en el lomo
    temple = .30 + .07 * np.sin(l * 62) + .05 * np.sin(l * 27 + 1) + .03 * np.sin(l * 131)      # la línea del temple, en olas
    h = paso_suave(temple + .05, temple - .05, f)
    veta = fractal(np.stack([l * 6, x * 90, g * 40], 1), 1.0, 3, 4)
    co = mezcla(np.broadcast_to([.52, .55, .62], (len(P), 3)) * (1 + .22 * veta)[:, None], [.90, .93, .99], h)
    co = mezcla(co, [.16, .16, .21], paso_suave(.86, .93, f) * .5)
    return dict(color=co, metal=.72, rug=np.clip(.20 + .16 * h * paso_suave(.02, .2, f) + .05 * veta, .06, 1))


def trenzado(P, N, cav, ao, _):
    l, w, g = _en_espada(P)
    t = np.arctan2(g, w) / np.pi
    cruz = np.maximum(np.abs(np.sin((l * 19 + t) * np.pi)), np.abs(np.sin((l * 19 - t) * np.pi))) ** 3
    return dict(color=mezcla(np.broadcast_to([.70, .66, .60], (len(P), 3)), A([.22, .035, .22]) * (1 + .3 * np.sin(l * 800))[:, None], paso_suave(.35, .6, cruz)), rug=.72)


# ---------------------------------------------------------------- cómo se mueve
HUESOS = dict(c.HUESOS)
for _l, _x in (("i", 1), ("d", -1)):
    HUESOS[f"ruedo_{_l}"] = ((_x * .245, .06, -.60), f"pierna_{_l}")
ARBOL = S.Arbol(HUESOS)
_brazo, _ante = unidad(H["antebrazo_i"] - H["brazo_i"]), unidad(H["mano_i"] - H["antebrazo_i"])
_muslo, _pierna = unidad(H["pierna_i"] - H["muslo_i"]), unidad(H["pie_i"] - H["pierna_i"])


def miembro(l, a, b, arriba, abajo, d1, d2):
    """Para dónde van los dos tramos de un brazo o de una pierna."""
    if l == "d":
        d1, d2 = d1 * A([-1, 1, 1]), d2 * A([-1, 1, 1])
    R1 = S.gira_a(d1, arriba)
    R2 = S.gira_a(R1 @ d2, abajo) @ R1
    return {f"{a}_{l}": R1, f"{b}_{l}": R1.T @ R2}


def brazo(l, arriba, abajo, mano=(0, 0, 0)):
    return miembro(l, "brazo", "antebrazo", arriba, abajo, _brazo, _ante) | {f"mano_{l}": S.giro(*mano)}


def pierna(l, arriba, abajo, pie=(0, 0, 0)):
    return miembro(l, "muslo", "pierna", arriba, abajo, _muslo, _pierna) | {f"pie_{l}": S.giro(*pie)}


def _eje(u, g):
    from mathutils import Matrix
    return A(Matrix.Rotation(math.radians(g), 3, Vector(u)))


PUNO = {"dedos_d": _eje(FILO, 62), "yemas_d": _eje(FILO, 68), "pulgar_d": _eje(FILO, -22)}      # la derecha, cerrada sobre el mango
# la izquierda, abierta alrededor de la luz. El eje de sus dedos es el del puño, en espejo
_fi = FILO * A([-1, 1, 1])
GARRA = lambda k=1.0: {"dedos_i": _eje(_fi, -22 * k), "yemas_i": _eje(_fi, -34 * k), "pulgar_i": _eje(_fi, 14 * k)}


def mezcla_g(a, b, k):
    from mathutils import Matrix
    q = lambda m: Matrix(np.asarray(m if np.ndim(m) == 2 else S.giro(*m)).tolist()).to_quaternion()
    nada = np.eye(3)
    return {h: A(q(a.get(h, nada)).slerp(q(b.get(h, nada)), float(k)).to_matrix()) for h in {**a, **b}}


# la pose del dibujo: corre sobre sus nubes, la rodilla izquierda adelante, la espada baja a un costado y la otra mano en alto, con la luz
PIERNAS = pierna("i", (.26, -.76, -.58), (.06, .10, -1), (4, 0, 0)) | pierna("d", (-.20, .36, -.90), (-.08, .66, -.74), (38, 0, 0))
GUARDIA = PIERNAS | PUNO | brazo("d", (-.78, .10, -.60), (-.56, -.56, -.60), (0, 0, 0)) | brazo("i", (.86, -.36, .02), (.26, -.30, .92), (-18, 0, 8)) | GARRA()
ALTO_ = PIERNAS | PUNO | brazo("d", (-.72, .40, -.36), (-.60, -.20, .66)) | brazo("i", (.60, .16, .78), (.02, -.10, 1.0), (-10, 0, 0)) | GARRA(1.7)
LANZA = PIERNAS | PUNO | brazo("d", (-.62, .50, -.50), (-.66, -.20, -.50)) | brazo("i", (.30, -.93, .16), (.04, -.99, .10), (-58, 0, 0)) | GARRA(-.45)
JALA = PIERNAS | PUNO | brazo("d", (-.70, .20, -.60), (-.58, -.50, -.50)) | brazo("i", (.66, -.40, -.30), (-.12, -.62, .72), (-20, 0, 0)) | GARRA(2.2)
CRUZA = PUNO | pierna("i", (.10, -.10, -1), (.02, .08, -1)) | pierna("d", (-.06, .06, -1), (0, .30, -.95)) | brazo("i", (.50, -.40, -.75), (-.60, -.55, .30)) | brazo("d", (-.50, -.50, -.70), (.30, -.80, .40)) | GARRA(1.5)


def pose(g, sube=0.0, inclina=(0, 0, 0), luz=0.0, deshace=0.0, corre=(0, 0)):
    r = ARBOL.pose(g, raiz=S.mover(corre[0], corre[1], sube) @ S.alrededor(H["cadera"], S.giro(*inclina)))
    r[S.LUZ] = S.mover(luz, 0, deshace)
    return r


def apunta(g, hacia, cuanto=1.0):
    """Tuerce la muñeca derecha para que la hoja mire hacia ahí. hacia: en los ejes del dios, con el cuerpo derecho."""
    r = ARBOL.pose(g)["mano_d"][:3, :3]
    R = np.asarray(g["mano_d"] if np.ndim(g["mano_d"]) == 2 else S.giro(*g["mano_d"]), float)
    padre = r @ R.T
    return dict(g, mano_d=padre.T @ S.gira_a(r @ FILO, unidad(A(hacia, float)), cuanto) @ padre @ R)


def _con(g, **k):
    """Un giro de más encima de una pose."""
    r = dict(g)
    for h, a in k.items():
        r[h] = S.giro(*a) @ np.asarray(r.get(h, np.eye(3)), float)
    return r


GUARDIA = apunta(GUARDIA, (-.88, -.46, .22))                                    # la hoja, para afuera y adelante, como en la lámina: antes le cruzaba el cuerpo
_s = lambda f, n=1, d=0.0: math.sin(2 * math.pi * (f * n - d))


def quieto(f, t):
    """Respira dos veces, pasa el peso de una nube a la otra y mira de un lado al otro. Todo llega de a poco: cadera, pecho, cabeza, brazos."""
    r = _s(f, 2)                                                                # el aire que entra
    g = _con(GUARDIA, columna=(-1.5 * r, 0, 1.5 * _s(f, 1, .05)), pecho=(-2.6 * _s(f, 2, .04), 1.5 * _s(f, 1, .1), 2.5 * _s(f, 1, .10)), clavicula_i=(0, -2.5 * _s(f, 2, .06), 0), clavicula_d=(0, 2.5 * _s(f, 2, .06), 0),
             cuello=(5 + 1.2 * _s(f, 2, .1), 0, -2 * _s(f, 1, .10)), cabeza=(3 + 1.5 * _s(f, 2, .16), 2 * _s(f, 1, .3), -7 + 9 * _s(f, 1, .22)),
             brazo_i=(3 * _s(f, 1, .15), 0, 3 * _s(f, 2, .12)), antebrazo_i=(4 * _s(f, 1, .24), 0, 3 * _s(f, 2, .2)), mano_i=(6 * _s(f, 1, .32), 0, 7 * _s(f, 2, .3)),
             dedos_i=(5 * _s(f, 2, .36), 0, 0), yemas_i=(6 * _s(f, 2, .42), 0, 0), brazo_d=(-2 * _s(f, 1, .12), 0, 2.5 * _s(f, 2, .1)), antebrazo_d=(3 * _s(f, 1, .22), 0, 0), mano_d=(3 * _s(f, 1, .3), 0, 4 * _s(f, 2, .28)),
             muslo_i=(4 * _s(f, 1, .05), 0, 0), pierna_i=(-5 * _s(f, 1, .12), 0, 0), pie_i=(4 * _s(f, 1, .2), 0, 0), muslo_d=(-4 * _s(f, 1, .02), 0, 0), pierna_d=(5 * _s(f, 1, .1), 0, 0), ruedo_i=(5 * _s(f, 2, .2), 0, 0), ruedo_d=(6 * _s(f, 2, .3), 0, 0))
    return pose(g, .050 * _s(f, 2, .06), (6 + 1.5 * _s(f, 1, .1), 2.2 * _s(f, 1), 0), corre=(.030 * _s(f), 0))


def caminar(f, t):
    a, b = _s(f), _s(f, 1, .25)
    va = PIERNAS | PUNO | brazo("d", (-.60, .66, -.44), (-.52, .44, -.74)) | brazo("i", (.66, -.62, -.42), (.18, -.88, .44), (-14, 0, 0)) | GARRA(1.1)
    va = apunta(va, (-.55, -.05, -.60), .8)                                     # la hoja, para atrás y afuera: por delante pasaba al lado del muslo
    g = mezcla_g(GUARDIA, va, .82 + .12 * a)
    g = _con(g, columna=(3, 0, 3 * a), pecho=(4 - 3 * b, 0, 5 * _s(f, 1, .06)), cuello=(-10, 0, -3 * a), cabeza=(-9 + 2 * _s(f, 2, .1), 0, -4 * _s(f, 1, .1)), brazo_i=(-5 * a, 0, 0), antebrazo_i=(-5 * _s(f, 1, .1), 0, 0), mano_i=(5 * _s(f, 1, .2), 0, 0),
             brazo_d=(6 * a, 0, 0), antebrazo_d=(5 * _s(f, 1, .1), 0, 0), muslo_i=(-10 + 11 * a, 0, 0), pierna_i=(10 * _s(f, 1, .18), 0, 0), pie_i=(8 * _s(f, 1, .3), 0, 0), muslo_d=(14 - 11 * a, 0, 0), pierna_d=(9 - 9 * _s(f, 1, .18), 0, 0),
             ruedo_i=(16 + 8 * _s(f, 1, .3), 0, 0), ruedo_d=(12 - 9 * _s(f, 1, .3), 0, 0))
    return pose(g, .060 * _s(f, 2, .1), (20 + 1.5 * _s(f, 2), 4 * a, 0))


def atacar(f, t):
    """Junta la luz arriba (hasta 0,15), la suelta con todo el cuerpo (0,25, cuando pega en el juego), tira de los hilos y vuelve."""
    P_ = lambda *k: float(S.pasa(t, *k))
    g = mezcla_g(mezcla_g(mezcla_g(mezcla_g(GUARDIA, ALTO_, P_((0, 0), (.15, 1))), LANZA, P_((.15, 0), (.26, 1))), JALA, P_((.44, 0), (.74, 1))), GUARDIA, P_((.82, 0), (1.2, 1)))
    x = lambda *k: P_(*k)
    g = _con(g, columna=(x((0, 0), (.15, -7), (.28, 4), (.70, -3), (1.2, 0)), 0, x((0, 0), (.15, 8), (.28, -9), (.72, 6), (1.2, 0))), pecho=(x((0, 0), (.16, -13), (.30, 6), (.72, -5), (1.2, 0)), 0, x((0, 0), (.16, 13), (.30, -14), (.72, 8), (1.2, 0))),
             cuello=(x((0, 5), (.15, -4), (.28, -4), (.72, 7), (1.2, 5)), 0, 0), cabeza=(x((0, 3), (.15, -6), (.30, -5), (.74, 9), (1.2, 3)), 0, x((0, -7), (.15, -12), (.30, 5), (.74, 0), (1.2, -7))),
             muslo_i=(x((0, 0), (.15, 8), (.30, -9), (.72, 4), (1.2, 0)), 0, 0), pierna_i=(x((0, 0), (.15, -8), (.32, 10), (1.2, 0)), 0, 0), muslo_d=(x((0, 0), (.15, -6), (.30, 10), (.75, -2), (1.2, 0)), 0, 0),
             ruedo_i=(x((0, 0), (.2, -8), (.4, 16), (.8, -5), (1.2, 0)), 0, 0), ruedo_d=(x((0, 0), (.2, -8), (.42, 18), (.8, -5), (1.2, 0)), 0, 0))
    return pose(g, x((0, 0), (.14, .10), (.28, -.04), (.60, .02), (1.2, 0)), (x((0, 6), (.15, 0), (.28, 9), (.72, 3), (1.2, 6)), 0, 0), x((0, 0), (.24, 1), (.75, .85), (1.15, 0)), corre=(0, x((0, 0), (.15, .10), (.28, -.16), (.75, .03), (1.2, 0))))


def morir(f, t):
    k = float(S.pasa(t, (0, 0), (.45, 1)))
    g = mezcla_g(GUARDIA, CRUZA, k)
    vuelta = 720 * float(S.pasa(t, (.12, 0), (1.8, 1))) ** 1.35
    return pose(_con(g, cabeza=(16 * k, 0, -7 * (1 - k)), cuello=(5, 0, 0), ruedo_i=(14 * k, 0, 0), ruedo_d=(14 * k, 0, 0)), .40 * float(S.pasa(t, (.4, 0), (1.8, 1))), (6 * (1 - k), 0, vuelta), float(S.pasa(t, (0, 0), (.5, .8), (1.5, 1))), float(S.pasa(t, (.42, 0), (1.74, 1))))


# ---------------------------------------------------------------- lo que cuelga: cada cadena busca su lugar con un resorte cada vez más flojo, contra el aire, y sin estirarse
class Cadena:
    def __init__(s, nombres, P, ancla, fija, dura, seda_=1.0):
        """P: todos los puntos; fija: cuántos de cada punta van pegados al ancla. dura: el resorte del primero y del último."""
        s.nombres, s.P, s.ancla, s.fija, s.seda = nombres, A(P, float), ancla, fija, seda_
        n = len(P)
        s.libre = np.arange(fija[0], n - fija[1])
        assert len(s.libre) == len(nombres)
        q = np.linspace(0, 1, len(s.libre)) if not fija[1] else 1 - np.abs(np.linspace(-1, 1, len(s.libre)))
        s.k = np.exp(np.log(dura[0]) + (np.log(dura[1]) - np.log(dura[0])) * q)[:, None]
        s.l = np.linalg.norm(np.diff(s.P, axis=0), axis=1)
        s.abre = {"cola1_i": 1.0, "cola1_d": -1.0}.get(nombres[0], 0.0)           # con el viento de frente, cada punta para su lado: juntas parecían cuernos
        s.azar = float(sum(map(ord, nombres[0])) % 7)

    def meta(s, M):
        return s.P @ M[:3, :3].T + M[:3, 3]


def _cadenas():
    P = _ARCO[0]
    r = [Cadena([f"arco_{i}" for i in range(len(_CUELGA_ARCO))], P[4:17], "pecho", (2, 2), (260, 75))]
    for l in "id":
        r.append(Cadena([f"cola{j}_{l}" for j in range(1, 8)], _COLAS[l], "pecho", (1, 0), (130, 13)))
        r.append(Cadena([f"punta{j}_{l}" for j in range(1, 4)], _PUNTAS[l], "cadera", (1, 0), (130, 40), .5))
    return r


def _soplo(t, dura, p, azar, viento, fuerza):
    """El aire: una dirección, y remolinos que vuelven a empezar con el movimiento."""
    w = 2 * math.pi / dura
    n = max(1, round(dura * .5)), max(2, round(dura * 1.0)), max(3, round(dura * 1.6))
    fase = azar + p @ A([1.7, 2.3, 1.1])
    r = np.stack([np.sin(w * n[1] * t - fase * 1.2) + .6 * np.sin(w * n[2] * t - fase * 2.1 + 1), .5 * np.sin(w * n[0] * t - fase + 2), np.sin(w * n[0] * t - fase * .9 + 4) + .7 * np.sin(w * n[1] * t - fase * 1.6)], 1)
    return A(viento) + fuerza * r


def con_telas(que, dura, viento=(0, 0, 0), fuerza=1.0, vueltas=0, desde=None):
    """El movimiento entero, cuadro por cuadro, con las telas simuladas. vueltas: si se repite, cuántas pasa antes de guardarse. desde: el estado de otro, para el que empieza ahí."""
    n, sub = round(dura * S.FPS), 6
    poses = [que(i / n, i / S.FPS) for i in range(n + 1)]
    h = 1 / S.FPS / sub
    estado = dict(desde or {})
    salen = [dict(p) for p in poses]
    for j, ca in enumerate(CADENAS):
        metas = [ca.meta(p[ca.ancla]) for p in poses]
        x, v = estado.get(j, (metas[0].copy(), np.zeros_like(metas[0])))
        x, v = x.copy(), v.copy()
        guardo = []
        for vuelta in range(vueltas + 1):
            guardo = [(x.copy(), v.copy())]
            for i in range(n):
                for k in range(sub):
                    q = metas[i] + (metas[i + 1] - metas[i]) * ((k + 1) / sub)
                    t = (i + (k + 1) / sub) / S.FPS
                    antes = x.copy()
                    li = ca.libre
                    aire = _soplo(t, dura, ca.P[li], ca.azar, viento, fuerza) * ca.seda + A([ca.abre * viento[1] * .8, 0, 0])
                    v[li] += h * (ca.k * (q[li] - x[li]) + 9.0 * aire * (30 / (ca.k + 20)) - 3.2 * v[li])
                    x[li] += h * v[li]
                    fijos = np.setdiff1d(np.arange(len(x)), li)
                    x[fijos] = q[fijos]
                    M = poses[i][ca.ancla]
                    if j and ca.ancla == "pecho":                               # que no atraviese el cuerpo
                        eje = (M @ np.append([0, .0, .30], 1))[:3]
                        d = x[li] - eje
                        lejos = np.hypot(d[:, 0], d[:, 1])
                        empuja = np.clip(.40 - lejos, 0, None) * (np.arange(len(li)) > 0)
                        x[li, :2] += (d[:, :2] / np.maximum(lejos, 1e-6)[:, None]) * empuja[:, None]
                    for _ in range(5):
                        for a in range(len(x) - 1):
                            e = x[a + 1] - x[a]
                            l = np.linalg.norm(e)
                            c_ = e * (1 - ca.l[a] / max(l, 1e-6))
                            wa, wb = float(a in li), float(a + 1 in li)
                            if wa + wb:
                                x[a] += c_ * wa / (wa + wb)
                                x[a + 1] -= c_ * wb / (wa + wb)
                    e = x - q                                                   # y que se doble parejo, sin quebrarse en un hueso
                    s_ = np.concatenate([e[:1], (e[:-2] + 2 * e[1:-1] + e[2:]) / 4, e[-1:]])
                    x[li] += .10 * (s_ - e)[li]
                    v[li] = (x[li] - antes[li]) / h
                guardo.append((x.copy(), v.copy()))
        if vueltas:                                                            # lo poco que le falte para cerrar, repartido
            falta = guardo[0][0] - guardo[-1][0]
            print(f"  {que.__name__}, {ca.nombres[0]}: cierra con {np.abs(falta).max():.4f}", flush=True)
            guardo = [(a + falta * (i / n) ** 2, b) for i, (a, b) in enumerate(guardo)]
        estado[j] = guardo[0]
        t0 = unidad(np.gradient(ca.P, axis=0))
        for i, (x_, _) in enumerate(guardo):
            R0 = poses[i][ca.ancla][:3, :3]
            t1 = unidad(np.gradient(x_, axis=0))
            for a, nombre in zip(ca.libre, ca.nombres):
                R = S.gira_a(R0 @ t0[a], t1[a]) @ R0
                m = np.eye(4)
                m[:3, :3], m[:3, 3] = R, x_[a] - R @ ca.P[a]
                salen[i][nombre] = m
    if vueltas:
        salen[-1] = salen[0]
    return salen, estado


def armar():
    P = S.Parte
    en_boca = lambda M_: (np.abs(M_[:, 0]) < .24) & (M_[:, 1] < .06) & (M_[:, 2] > .52)
    V, T, D = c.quedan(["cabeza", "cuello", "torso", "brazo", "antebrazo", "mano", "pierna", "pie"], lambda M_: ((M_[:, 2] > .80) & (np.abs(M_[:, 0]) < .30)) | en_boca(M_) | (M_[:, 2] < RUEDO + .16) | (np.abs(M_[:, 0]) > np.interp(M_[:, 2], (.36, .44, .60, .70), (.44, .31, .27, .24))))
    mano = float(H["mano_i"][0])
    pies = lambda M_: (M_[:, 2] < RUEDO + .2) & (np.abs(M_[:, 0]) < .5)
    zonas = (lambda M_: np.where(pies(M_), 4, np.where(M_[:, 2] > MENTON - .02, np.where((M_[:, 1] < CRANEO[1] + .01) & (M_[:, 2] < OJO + .50 * U), 0, 3), np.where(np.abs(M_[:, 0]) > mano - .02, 2, 1))),
             [1.95, .80, 1.05, .10, .55], [1, 5, 4, 1, 3])
    cara = lambda V_: np.where((V_[:, 2] > MENTON - .02) & (V_[:, 1] < CRANEO[1]), 1.0, np.where(np.abs(V_[:, 0]) > mano, .45, .15))
    faj = fajin()
    puntas(0)
    global CADENAS
    CADENAS = _cadenas()
    for ca in CADENAS:
        for a, nombre in zip(ca.libre, ca.nombres):
            HUESOS[nombre] = (tuple(ca.P[a]), None)
    partes = [
        P("cuerpo", (V, T, D), c.pesos, pinta_cuerpo, 7220, zonas=zonas, cuida=cara, calma=3, cera=(.22, 0, 0), reparte=1.15),
        P("ojos", c.ojos, "cabeza", pinta_ojo, 200, nitido=2.4, cortes=2, niveles=2, cera=(0, 0, .35)),
        P("yelmo", sin_reves(S.media(yelmo()), lambda Q: unidad(Q - CRANEO + [0, 0, .03]), -.7), "cabeza", plata, 2170, espejo="cabeza", mitad=True, cortes=2, nitido=1.5),
        P("oreja", orejera(), "cabeza", plata, 330, espejo="cabeza", niveles=3, cortes=2, nitido=1.5),
        P("cresta", entera(S.media(cresta())), "cabeza", liso(), 900, espejo="cabeza", mitad=True, cortes=3, nitido=1.0),
        P("piedra", gema(FRONTAL, .021), "cabeza", piedra, 90, niveles=2, cortes=2, nitido=1.0, cera=(0, 0, .35)),
        P("hakama", entera(S.media(hakama())), de_hakama, lila, 3600, espejo=de_hakama, mitad=True, cortes=5, nitido=.80, cuida=lambda Q: paso_suave(RUEDO + .10, RUEDO + .03, Q[:, 2]), cera=(.14, 0, 0)),
        P("coraza", entera(sin_reves(S.media(coraza()), TORSO.nace), .15), de_torso, oro_labrado, 1850, espejo=de_torso, mitad=True, cortes=3, nitido=1.35),
        P("kimono", sin_reves(S.media(kimono()), TORSO.nace), de_torso, pinta_kimono, 480, espejo=de_torso, niveles=2, mitad=True, cortes=1, nitido=1.4),
        P("faldon", sin_reves(S.media(faldon()), lambda Q: unidad(Q * [1, 1, 0])), de_hakama, _pinta_laminas(_uw_faldon, .034, FALDON[1] / 2), 1600, espejo=de_hakama, niveles=2, mitad=True, cortes=4, nitido=1.25),
        P("hombrera", sin_reves(hombrera(), BRAZO.nace), c.pesos, _pinta_laminas(_uw_hombrera, .030, HOMBRERA), 620, espejo=c.pesos, niveles=2, cortes=2, nitido=1.45),
        P("fajin", faj, "columna", morada, 640, cortes=4, nitido=.75),
        P("brazal", sin_reves(brazal("cuero"), BRAZO.nace), c.pesos, cuero, 220, espejo=c.pesos, niveles=2, cortes=2, nitido=.8),
        P("oros", sin_reves(brazal("oro"), BRAZO.nace), c.pesos, liso(), 480, espejo=c.pesos, niveles=2, cortes=3, nitido=.9),
        P("vendas", sin_reves(greba("vendas"), PIERNA.nace), c.pesos, vendas, 200, espejo=c.pesos, niveles=2, cortes=3, nitido=.6),
        P("greba", sin_reves(greba("oro"), PIERNA.nace), c.pesos, liso(), 420, espejo=c.pesos, niveles=2, cortes=3, nitido=.75),
        P("hoja", hoja(), "mano_d", acero, 608, cortes=2, nitido=1.1, minimo=40),
        P("mango", empunadura("mango"), "mano_d", trenzado, 260, niveles=2, cortes=2, nitido=.9),
        P("guarda", empunadura("guarda"), "mano_d", liso(), 620, niveles=2, cortes=3, nitido=.8),
    ]
    return partes, [S.Lamina("seda", (0, 868, 1024, 156), estola, seda, (4.0, .33)), S.Lamina("puntas", (868, 0, 156, 90), puntas, seda_morada, (.6, .12))]


def principal():
    partes, laminas = armar()
    van = {}
    achica = S._achicar_niveles

    def y_cuenta(ps, ls):
        achica(ps, ls)
        print("  de lejos:", ", ".join(f"{p.nombre} {len(p.niveles_[2]['T'])}" for p in ps), [sum(len(m["T"]) for m in l.mallas[2]) for l in ls], flush=True)
    S._achicar_niveles = y_cuenta
    van["quieto-loop"], calma = con_telas(quieto, 4, viento=(0, .5, .12), fuerza=.85, vueltas=2)
    van["caminar-loop"], _ = con_telas(caminar, 1, viento=(0, 2.2, -1.9), fuerza=1.3, vueltas=6)
    van["atacar_1"], _ = con_telas(atacar, 1.2, viento=(0, .5, .12), fuerza=.9, desde=calma)
    van["morir"], _ = con_telas(morir, 1.8, viento=(0, 0, .6), fuerza=1.0, desde=calma)
    mov = {n: (d, lambda f, t, q=van[n]: q[min(round(t * S.FPS), len(q) - 1)]) for n, d in (("quieto-loop", 4), ("caminar-loop", 1), ("atacar_1", 1.2), ("morir", 1.8))}
    S.sacar("dominamentes", partes, laminas, HUESOS, mov, paso=1.8, cuadro=(0, 0, 864), material={"luz_propia": "Color(0.62, 0.2, 1, 1)", "debajo": "Color(0.72, 0.30, 0.52, 1)", "sube": "0.7"})
    # dónde está cada cosa en la pose en que se guarda, en los ejes de Godot: lo usa dominamentes3d.gd
    m0 = van["quieto-loop"][0]
    palma = unidad(E.PALMA * A([-1, 1, 1]) * (1 if (E.PALMA * A([-1, 1, 1]))[0] < 0 else -1))
    lugares = dict(palma=("mano_i", H["dedos_i"] + palma * .125 + unidad(H["dedos_i"] - H["mano_i"]) * .02), pie_i=("pie_i", (H["pie_i"] + H["punta_i"]) / 2), pie_d=("pie_d", (H["pie_d"] + H["punta_d"]) / 2), pecho=("pecho", A([0, -.1, .55])), cabeza=("cabeza", CRANEO))
    ruta = S.SALIDA / "dominamentes.tres"
    en = lambda h, p: (m0[h] @ np.append(p, 1))[[0, 2, 1]] * [1, 1, -1]
    ruta.write_text(ruta.read_text() + "metadata/lugares = {" + ", ".join(f'"{n}": ["{h}", Vector3({", ".join(f"{x:.3f}" for x in en(h, p))})]' for n, (h, p) in lugares.items()) + "}\n")


if __name__ == "__main__":
    principal()
