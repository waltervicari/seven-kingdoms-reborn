"""Lo que no se corta y se deja caer sino que se arma sobre el cuerpo: calzado, medias, cintos, correas, cascos, y lo duro.

Todo sale de grillas de puntos (filas de t, que sube; columnas de s, que rodea por la derecha: así la cara de afuera queda afuera), y termina
en una molde.Prenda igual que las demás: con su lugar en el molde en metros, para que la pintura vaya al hilo. 7k-moderno. GPL-3.0-or-later.
"""
import numpy as np

from medidas import suave, unidad
from molde import Pano, Prenda

A = lambda *p: np.array(p, float)


def grilla(nombre, P, pincel=None, cerrada=True, libre=(True, True), costados=True, dens=1.0, **mas):
    """P: (filas, columnas, 3). cerrada: la última columna se une con la primera (P no la repite). libre: si la primera y la última fila son bordes de tela
    (les toca canto) o quedan cerradas. costados: lo mismo, para las columnas de una grilla abierta."""
    P = np.asarray(P, float)
    if cerrada:
        P = np.concatenate([P, P[:, :1]], 1)
    nv, nu = P.shape[:2]
    ds = np.linalg.norm(np.diff(P, axis=1), axis=2)
    dt = np.linalg.norm(np.diff(P, axis=0), axis=2).mean(1)
    s = np.concatenate([np.zeros((nv, 1)), np.cumsum(ds, 1)], 1)
    s = s - s[:, -1:] / 2
    t = np.concatenate([[0], np.cumsum(dt)])
    p = Prenda(nombre, [Pano(nombre, {}, [], None, pincel, dens)], (), pincel, **mas)
    p.st = np.stack([s, np.repeat(t[:, None], nu, 1)], -1).reshape(-1, 2)
    p.P, p.isla = P.reshape(-1, 3), np.zeros(nv * nu, int)
    i = np.arange(nv * nu).reshape(nv, nu)
    a, b, c, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel()
    p.tri = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    une = np.arange(nv * nu)
    lib, cos = [], []
    if cerrada:
        une.reshape(nv, nu)[:, -1] = i[:, 0]
        cos += [np.stack([i[:-1, 0], i[1:, 0]], 1), np.stack([i[:-1, -1], i[1:, -1]], 1)]
    elif costados:
        lib += [np.stack([i[1:, 0], i[:-1, 0]], 1), np.stack([i[:-1, -1], i[1:, -1]], 1)]
    if libre[0]:
        lib.append(np.stack([i[0, :-1], i[0, 1:]], 1))
    if libre[1]:
        lib.append(np.stack([i[-1, 1:], i[-1, :-1]], 1))
    # las filas que se cierran en un punto
    for f, l in ((0, libre[0]), (-1, libre[1])):
        if not l and ds[f].sum() < 1e-3:
            une.reshape(nv, nu)[f] = i[f, 0]
    p.une, p.libre = une, np.concatenate(lib) if lib else np.zeros((0, 2), int)
    p.costura = np.concatenate(cos) if cos else np.zeros((0, 2), int)
    k = une[p.tri]
    p.tri = p.tri[(k[:, 0] != k[:, 1]) & (k[:, 1] != k[:, 2]) & (k[:, 0] != k[:, 2])]
    p.paso, p.donde = float(np.median(dt)), {}
    # cuánto mide la vuelta a cada altura del molde: lo usan las vendas
    p.vuelta = (t, s[:, -1] * 2)
    return p


def unir(nombre, prendas, **mas):
    """Varias en una sola: comparten lugar en la lista y presupuesto de triángulos."""
    r = Prenda(nombre, [], (), None, **{k: getattr(prendas[0], k) for k in ("dobladillo", "grueso", "pesa", "suaviza", "falda", "dens", "clase", "importa", "borra")} | mas)
    n = k = 0
    d = {q: [] for q in ("st", "P", "isla", "tri", "une", "libre", "costura")}
    for p in prendas:
        for x in p.panos:
            r.panos.append(Pano(f"{p.nombre}.{x.nombre}" if any(y.nombre == x.nombre for y in r.panos) else x.nombre, x.lados, x.orden, x.poner, x.pincel or p.pincel, x.dens))
        d["st"].append(p.st), d["P"].append(p.P), d["isla"].append(p.isla + k)
        for q in ("tri", "une", "libre", "costura"):
            d[q].append(np.asarray(getattr(p, q)) + n)
        n, k = n + len(p.st), k + len(p.panos)
    for q, v in d.items():
        setattr(r, q, np.concatenate(v))
    r.paso, r.donde, r.vuelta = max(p.paso for p in prendas), {}, getattr(prendas[0], "vuelta", None)
    return r


def espejo(p, nombre):
    """La misma, del otro lado. El molde también se da vuelta, así la textura no queda en espejo."""
    import copy
    q = copy.copy(p)
    q.nombre = nombre
    q.panos = [Pano(x.nombre, {}, [], None, x.pincel, x.dens) for x in p.panos]
    q.P, q.st, q.tri, q.libre = p.P * [-1, 1, 1], p.st * [-1, 1], p.tri[:, ::-1], p.libre[:, ::-1]
    return q


# ---------------------------------------------------------------- correas, cordones y cosas torneadas
def _marcos(c, arriba, cerrado):
    c = np.asarray(c, float)
    t = unidad(np.roll(c, -1, 0) - np.roll(c, 1, 0)) if cerrado else unidad(np.gradient(c, axis=0))
    a = np.broadcast_to(np.asarray(arriba, float), c.shape)
    a = unidad(a - t * (a * t).sum(1, keepdims=True))
    return t, a, np.cross(t, a)


def cinta(nombre, camino, afuera, ancho, grueso=.004, pincel=None, cerrado=False, bombeo=.0, **mas):
    """Una correa a lo largo del camino. afuera: para dónde mira su cara (una dirección o una por punto). ancho puede ser uno por punto."""
    t, a, l = _marcos(camino, afuera, cerrado)
    ancho = np.broadcast_to(np.asarray(ancho, float), (len(t),))[:, None]
    perfil = A((-.5, 0), (-.5, .75), (-.42, 1), (0, 1 + bombeo), (.42, 1), (.5, .75), (.5, 0))
    P = np.stack([np.asarray(camino) + l * ancho * x + a * grueso * y for x, y in perfil], 0)       # filas: a lo ancho; columnas: a lo largo
    if cerrado:
        return _al_derecho(grilla(nombre, P, pincel, True, (False, False), dobladillo=0, **mas), a, camino)
    return _al_derecho(grilla(nombre, P, pincel, False, (False, False), False, dobladillo=0, **mas), a, camino)


def _al_derecho(p, a, camino):
    """Si quedó con la cara para adentro, la da vuelta."""
    q = p.P[p.tri]
    n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    c = q.mean(1)
    i = np.linalg.norm(c[:, None] - np.asarray(camino)[None], axis=2).argmin(1)
    if (n * a[i]).sum() < 0:
        p.tri, p.st, p.libre = p.tri[:, ::-1], p.st * [-1, 1], p.libre[:, ::-1]
    return p


def tubo(nombre, camino, radio, lados=8, pincel=None, cerrado=False, arriba=(0, 0, 1), achata=1.0, gira=0.0, **mas):
    """Un cordón, un aro o un palo: sección ovalada de radio (uno, o uno por punto) a lo largo del camino. achata: alto contra ancho."""
    t, a, l = _marcos(camino, arriba, cerrado)
    r = np.broadcast_to(np.asarray(radio, float), (len(t),))[:, None]
    th = np.linspace(0, 2 * np.pi, lados, endpoint=False) + gira
    P = np.stack([np.asarray(camino) + l * r * np.cos(x) + a * r * achata * np.sin(x) for x in th], 1)            # filas: a lo largo; columnas: la vuelta
    if cerrado:
        P = np.concatenate([P, P[:1]], 0)
        p = grilla(nombre, P, pincel, True, (False, False), dobladillo=0, **mas)
        n = P.shape[1] + 1
        p.une[-n:] = p.une[:n]
    else:
        # las puntas, cerradas
        P = np.concatenate([np.repeat(np.asarray(camino)[:1, None], lados, 1), P, np.repeat(np.asarray(camino)[-1:, None], lados, 1)], 0)
        p = grilla(nombre, P, pincel, True, (False, False), dobladillo=0, **mas)
    q = p.P[p.tri]
    if (np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) * (q.mean(1) - np.asarray(camino)[np.linalg.norm(q.mean(1)[:, None] - np.asarray(camino)[None], axis=2).argmin(1)])).sum() < 0:
        p.tri, p.st = p.tri[:, ::-1], p.st * [-1, 1]
    return p


def secciones(nombre, centros, ejes, lados_, medidas, n=16, exponente=2.0, pincel=None, libre=(False, False), **mas):
    """Una forma torneada: en cada centro, un óvalo de medio ancho y medio alto `medidas` sobre los dos ejes que le den. exponente: 2 óvalo, más alto más cuadrado."""
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    c, s = np.cos(th), np.sin(th)
    f = []
    ex = np.broadcast_to(np.asarray(exponente, float), (len(centros),))
    for (o, a, b, (x, y), e) in zip(centros, ejes, lados_, medidas, ex):
        r = (np.abs(c) ** e + np.abs(s) ** e) ** (-1 / e)
        f.append(np.asarray(o) + (r * s * x)[:, None] * a + (-r * c * y)[:, None] * -np.asarray(b))
    p = grilla(nombre, np.array(f), pincel, True, libre, **({"dobladillo": 0} if not any(libre) else {}) | mas)
    q = p.P[p.tri]
    if (np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) * (q.mean(1) - np.mean(centros, 0))).sum() < 0:
        p.tri, p.st, p.libre = p.tri[:, ::-1], p.st * [-1, 1], p.libre[:, ::-1]
    return p


# ---------------------------------------------------------------- lo que rodea al cuerpo
def rodear(campo, z, n=96, r0=.42, separa=.003, centro=(0, 0), cae=0.0, casco=True, desde=None):
    """El aro que rodea a esa altura lo que ya está puesto (campo: contra lo que chocó la última prenda). cae: cuánto baja adelante. casco: tirante, sin entrar en los pliegues."""
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    d = np.stack([-np.sin(th), np.cos(th), 0 * th], 1)                      # empieza atrás y va por la derecha
    zz = z - cae * (1 - np.cos(th)) / 2
    r = np.full(n, r0)
    for _ in range(90):
        q, _g = campo.en(np.stack([centro[0] + d[:, 0] * r, centro[1] + d[:, 1] * r, zz], 1))
        r -= np.clip((q - separa) * .7, 0, .03)
    if casco:
        p = d[:, :2] * r[:, None]
        k = np.linspace(0, 2 * np.pi, 240, endpoint=False)
        D = np.stack([np.cos(k), np.sin(k)], 1)
        sop = (p @ D.T).max(0)
        co = d[:, :2] @ D.T
        r = np.where(co > .02, sop / np.maximum(co, .02), 9).min(1)
    return np.stack([centro[0] + d[:, 0] * r, centro[1] + d[:, 1] * r, zz], 1), d


def cincha(nombre, campo, z, ancho, pincel, grueso=.0045, n=96, cae=0.0, separa=.002, **mas):
    """Un cinto. Devuelve la prenda y el aro por donde pasa, para colgarle cosas."""
    c, d = rodear(campo, z, n, separa=separa, cae=cae)
    p = cinta(nombre, c, d, ancho, grueso, pincel, True, .25, **mas)
    return p, c, d


def en_el_aro(aro, d, grados, afuera=0.0, dz=0.0):
    """Un punto del cinto: 0 atrás, 90 la derecha de la persona, 180 adelante. Devuelve el punto, hacia dónde es afuera y hacia dónde sigue el aro."""
    i = int(round(grados / 360 * len(aro))) % len(aro)
    t = unidad(aro[(i + 1) % len(aro)] - aro[i - 1])
    return aro[i] + d[i] * afuera + [0, 0, dz], d[i], t
