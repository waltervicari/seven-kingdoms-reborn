"""Lo básico de la gente: qué es una pieza, las formas con que se arman, a qué hueso va cada una, y el cuerpo sin ropa.

El esqueleto, las medidas y las manos son los del soldado normando (arte/normandos/soldado): de ahí se importan, así cualquiera
puede usar los movimientos de cualquiera. Ejes: mira a -Y, su derecha es -X, el alto es Z, y el soldado con yelmo mide 1.
Lo del lado derecho se espeja. 7k-moderno. GPL-3.0-or-later. Necesita numpy: el Python de Blender.
"""
import pathlib
import sys

sys.dont_write_bytecode = True
AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(AQUI.parent / "normandos/soldado"))

import numpy as np
import cuerpo as C
import malla as M
from superficies import Lamina, Tubo, campana, fbm, pchip, suave, unidad

HUESOS = M.HUESOS
rigido = M.rigido
CABEZON = M.CABEZON
EN_MANO, EN_ESCUDO, EN_TIRO = C.ORIGEN["espada"], C.ORIGEN["escudo"], C.ORIGEN["ballesta"]       # ejes propios de lo que se lleva
# clase de pieza (segunda UV): qué cambia de una persona a otra. gente.gdshaderinc
GORRO_1, GORRO_2, GORRO_3, CON_1_Y_2, CARA, PELO, BARBA = 1, 2, 3, 4, 6, 7, 8


class Pieza:
    """Una superficie con su pintura y sus huesos. u, ul: en cuántas partes va la vuelta, de cerca y de lejos. v, vl: a qué alturas
    (de 0 a 1) o, si es un número, cuánto se puede apartar del original al sacarle anillos. solo: "cerca" o "lejos"."""

    def __init__(s, nombre, sup, pincel, pesos, u=12, ul=6, v=.0012, vl=.007, dens=1.0, espejo=False, clase=0, sombra=True, solo=None, cabeza=False):
        s.nombre, s.sup, s.pincel, s.dens, s.espejo, s.clase, s.sombra, s.solo = nombre, sup, pincel, dens, espejo, clase, sombra, solo
        s.pesos = rigido(pesos) if isinstance(pesos, str) else pesos
        s.cerrado = isinstance(sup, Tubo)
        s.escala = CABEZON if cabeza else None
        s.mitades = False
        s.u, s.ul = _vuelta(u), _vuelta(ul)
        s.v, s.vl = _alturas(sup, v), _alturas(sup, vl)


def _vuelta(n):
    return list(np.linspace(0, 1, n + 1)) if isinstance(n, int) else list(n)


def _alturas(sup, v):
    if not isinstance(v, float):
        return [0, 1] if v is None else list(np.linspace(0, 1, v + 1)) if isinstance(v, int) else list(v)
    if not isinstance(sup, Tubo):
        return list(np.linspace(0, 1, 5 if v < .004 else 3))
    # saca los anillos que no cambian la forma: el que menos se aparta de la recta entre sus vecinos, mientras no se pase
    t, k = sup.t[:, :6], list(range(len(sup.vk)))
    v = min(v, .4 * float(t[:, 3:6].max()))             # a un palo fino no se le puede sacar el grueso
    while len(k) > 2:
        d = [np.abs(t[k[i]] - (t[k[i - 1]] + (t[k[i + 1]] - t[k[i - 1]]) * (sup.vk[k[i]] - sup.vk[k[i - 1]]) / max(sup.vk[k[i + 1]] - sup.vk[k[i - 1]], 1e-9))).max()
             for i in range(1, len(k) - 1)]
        i = int(np.argmin(d))
        if d[i] > v:
            break
        k.pop(i + 1)
    return [float(sup.vk[i]) for i in k]


# ---------------------------------------------------------------- formas
def anillos(claves, n=2.0, pliegues=None, giro=0.0, tapa_abajo=False, tapa_arriba=False):
    """Cuerpo de anillos horizontales, de abajo arriba: (z, medio ancho, adelante, atrás[, y del centro[, x del centro]])."""
    r = []
    for k in claves:
        z, a, f, b = k[:4]
        r.append(dict(c=(k[5] if len(k) > 5 else 0, k[4] if len(k) > 4 else .004, z), a=a, f=f, b=b, n=n))
    if tapa_abajo:
        r.insert(0, dict(r[0], a=.002, f=.002, b=.002))
    if tapa_arriba:
        r.append(dict(r[-1], a=.002, f=.002, b=.002))
    return Tubo(r, pliegues=pliegues, giro=giro)


class Parejo(Tubo):
    """Un tubo en el que la vuelta se reparte por el contorno y no por el ángulo: para lo chato (hojas, tablas, escudos). Los nudos en
    u = 0, 1/4, 1/2 y 3/4 caen en los filos y en el medio de las caras; con giro=.125, en los cuatro cantos."""

    def base(s, u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        r = pchip(s.vk, s.t, v)
        ph = 2 * np.pi * (u + s.giro)
        a, f, b, n = r[..., 3], r[..., 4], r[..., 5], r[..., 6]
        prof = np.where(np.cos(ph) > 0, b, f)
        x, y = -np.sin(ph) * a, np.cos(ph) * prof
        k = (np.abs(x / a) ** n + np.abs(y / prof) ** n) ** (-1 / n)
        return r[..., :3] + (x * k)[..., None] * unidad(r[..., 8:11]) + (y * k)[..., None] * unidad(r[..., 11:14])


def cinta(puntos, anchos, gruesos, ref=(0, 1, 0), n=2.0, tapas=True, giro=0.0, pliegues=None):
    """Tubo por una línea cualquiera. ref: hacia dónde va el grueso; el ancho va cruzado. Cierra en punta en los extremos."""
    p = np.array(puntos, float)
    t = unidad(np.gradient(p, axis=0))
    r = []
    for i in range(len(p)):
        e1, e2 = C.marco(t[i], ref)
        r.append(dict(c=p[i], a=max(anchos[i], .0012), f=max(gruesos[i], .0012), n=n, e1=e1, e2=e2))
    if tapas:
        r.insert(0, dict(r[0], c=p[0] - t[0] * .0012, a=.0012, f=.0012))
        r.append(dict(r[-1], c=p[-1] + t[-1] * .0012, a=.0012, f=.0012))
    return Parejo(r, pliegues=pliegues, giro=giro)


def barra(p0, p1, perfil, ref=(0, 1, 0), n=2.0, giro=0.0, tapas=True):
    """Recta de p0 a p1: perfil de (cuánto, de 0 a 1; medio ancho[; medio grueso])."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    return cinta([p0 + (p1 - p0) * k[0] for k in perfil], [k[1] for k in perfil], [k[-1] for k in perfil], ref, n, tapas, giro)


def caja(p0, p1, ancho, grueso, ref=(0, 1, 0)):
    """Tabla de p0 a p1, con sus cuatro cantos en los nudos de la malla: va con u=4."""
    return barra(p0, p1, [(0, ancho, grueso), (1, ancho, grueso)], ref, 7.0, .125)


def manto_abierto(claves, th=100.0, cierre=0.0, cuantos=7, semilla=.2):
    """Paño abierto por delante: capas y mantos. claves de abajo arriba: (z, medio ancho, atrás, y del centro, cuánto ondea)."""
    k = np.array(claves, float)

    def fn(u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        q = pchip(np.linspace(0, 1, len(k)), k, v)
        a = np.radians((th - cierre * v) * (1 - 2 * u))
        s, c = np.sin(a), np.cos(a)
        on = 1 + q[..., 4] * (np.cos(2 * np.pi * (cuantos * u + semilla)) + .4 * np.sin(2 * np.pi * (3 * u + semilla)))
        return np.stack([q[..., 1] * s * on, q[..., 3] + q[..., 2] * c * on, q[..., 0]], -1)
    return Lamina(fn)


def pano(ancho_abajo, ancho_arriba, z0, z1, y0, y1, x=0.0, curva=.5, ondas=.0):
    """Paño que cuelga adelante (y negativo) o atrás: taparrabo, delantal, faja."""
    s = 1 if y0 < 0 else -1

    def fn(u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        q = (u - .5) * 2
        an = ancho_abajo + (ancho_arriba - ancho_abajo) * v
        y = y0 + (y1 - y0) * v + s * curva * (q * an) ** 2 * 9 + ondas * np.cos(q * 9) * (1 - v)
        return np.stack([x + q * an * s, y, z0 + (z1 - z0) * v], -1)
    return Lamina(fn)


# ---------------------------------------------------------------- pesos
def p_ropa(p, u=None, v=None, lado=None):
    """Lo que viste el tronco. Abajo de la rodilla, una falda larga va también con las pantorrillas."""
    r = M.p_torso(p, u, v, None)
    k = suave(.31, .17, p[:, 2]) * .65
    for l in "di":
        s = r[f"falda_del_{l}"] + r[f"falda_tra_{l}"]
        r[f"falda_del_{l}"] = r[f"falda_del_{l}"] * (1 - k)
        r[f"falda_tra_{l}"] = r[f"falda_tra_{l}"] * (1 - k)
        r[f"pierna_{l}"] = s * k
    return r


def p_capa(p, u, v, lado):
    x, z = p[:, 0], p[:, 2]
    alto = suave(.60, .69, z)
    medio = suave(.50, .60, z) * (1 - alto)
    bajo = 1 - alto - medio
    izq = suave(-.09, .09, x)
    k = suave(.52, .36, z) * .72
    hom = suave(.09, .15, np.abs(x)) * alto * .5
    return {"pecho": alto - hom, "clavicula_d": hom * (x < 0), "clavicula_i": hom * (x > 0), "columna": medio, "cadera": bajo * (1 - k),
            "falda_tra_i": bajo * k * izq, "falda_tra_d": bajo * k * (1 - izq)}


def p_delantal(p, u, v, lado):
    x, z = p[:, 0], p[:, 2]
    alto, medio = suave(.60, .68, z), suave(.52, .60, z)
    k = suave(.54, .42, z)
    izq = suave(-.06, .06, x)
    return {"pecho": alto, "columna": medio * (1 - alto), "cadera": (1 - medio) * (1 - k), "falda_del_i": (1 - medio) * k * izq, "falda_del_d": (1 - medio) * k * (1 - izq)}


def p_atras(p, u, v, lado):
    r = p_delantal(p, u, v, lado)
    return {k.replace("_del_", "_tra_"): w for k, w in r.items()}


p_hombros = M.p_manto
p_manga, p_ante, p_mano, p_pierna, p_bota, p_cabeza = M.p_manga, M.p_ante, M.p_mano, M.p_pierna, M.p_bota, M.p_cabeza


def p_hombrera(p, u, v, lado):
    br = suave(.130, .185, np.abs(p[:, 0]))
    return {"clavicula_d": 1 - br * .8, "brazo_d": br * .8}


# ---------------------------------------------------------------- el cuerpo
TORSO = [(.440, .086, .066, .076), (.480, .101, .075, .084), (.530, .093, .069, .070), (.575, .086, .066, .060), (.620, .097, .076, .066), (.665, .117, .090, .080),
         (.705, .127, .090, .088), (.735, .110, .070, .080), (.757, .076, .051, .064), (.775, .046, .041, .048), (.800, .038, .038, .042), (.822, .036, .035, .040)]


def torso(pincel, desde=.44, nombre="torso"):
    return Pieza(nombre, anillos([k for k in TORSO if k[0] >= desde], 2.3), pincel, p_ropa, 14, 8, vl=.010)


def _brazo(g, hasta=1.04, boca=1.0):
    """Del hombro al codo. g: cuánto más gordo que la piel; boca: cuánto se abre abajo."""
    r = [dict(c=(-.074, .004, .716), a=.034 * g, f=.038 * g, e1=C._a1, e2=C._a2), dict(c=(-.108, .004, .7225), a=.0415 + .032 * (g - 1), f=.0450 + .032 * (g - 1), e1=C._a1, e2=C._a2)]
    for t, a in ((.20, .0435), (.45, .0420), (.75, .0365), (1.04, .0315)):
        if t < hasta - .02:
            r.append(C._enbrazo(t, a * g, a * g * 1.03))
    a = np.interp(hasta, [.2, .45, .75, 1.04], [.045, .0425, .0365, .0315]) * g * boca
    r.append(C._enbrazo(hasta, a, a))
    if hasta < 1:                                       # la manga corta se cierra hacia adentro: no se ve el hueco
        r.append(C._enbrazo(hasta - .01, a * .70, a * .70))
    return r


def brazo(pincel, g=1.0, hasta=1.04, boca=1.0, nombre="brazo", pliegues=None, dens=1.0):
    return Pieza(nombre, Tubo(_brazo(g, hasta, boca), pliegues=pliegues), pincel, p_manga, 9, 5, vl=.011, espejo=True, dens=dens)


def antebrazo(pincel, g=1.0, desde=-.2, hasta=.97, boca=1.0, nombre="antebrazo", pliegues=None, solo=None):
    r = []
    if desde < 0:
        r.append(C._enbrazo(.80, .0290 * g, .0300 * g))
    for t, a in ((.02, .0320), (.22, .0345), (.45, .0305), (.72, .0240)):
        if desde - .01 <= t < hasta - .02:
            r.append(C._enante(t, a * g, a * g, marco_=(C._m1, C._m2) if t < .1 else None))
    a = np.interp(hasta, [.22, .45, .72, .97], [.0345, .0305, .0240, .0205]) * g * boca
    r.append(C._enante(hasta, a, a))
    if boca > 1.05 or g > 1.15:
        r.append(C._enante(hasta - .015, a * .72, a * .72))
    return Pieza(nombre, Tubo(r, pliegues=pliegues), pincel, p_ante, 8, 5, vl=.009 if boca < 1.5 else .016, espejo=True, solo=solo)


def mano(pincel, nombre="mano"):
    e = C._enmano
    s = Tubo([e(-.030, 0, 0, .0205, .0205, .0205, 2.0), e(-.004, 0, 0, .0210, .0180, .0185, 2.2), e(.028, -.001, 4, .0275, .0160, .0160), e(.047, 0, 16, .0290, .0145, .0125, 2.8),
              e(.067, .008, 62, .0280, .0130, .0110, 2.8), e(.0725, .026, 108, .0270, .0120, .0105, 2.8), e(.0610, .0410, 168, .0255, .0115, .0095, 2.8),
              e(.0460, .0400, 208, .0230, .0100, .0075, 2.6), e(.0385, .0350, 224, .0040, .0030, .0030, 2.2)])
    return Pieza(nombre, s, pincel, p_mano, 7, 4, v=.004, vl=.024, espejo=True)


def pierna(pincel, g=1.0, desde=.075, hasta=.500, nombre="pierna", bajo=None, pliegues=None, dens=.9):
    """g: gordo respecto de la piel. bajo: cuánto, en el borde de abajo (pantalón ancho, calzón)."""
    zs, a = np.array(C._pz[::-1]), .86 * np.array([.0300, .0325, .0390, .0445, .0415, .0430, .0445, .0480, .0555, .0610, .0600])
    f = .86 * np.array([.0300, .0320, .0365, .0410, .0425, .0480, .0495, .0510, .0580, .0620, .0600])
    b = .86 * np.array([.0320, .0360, .0460, .0535, .0460, .0425, .0430, .0480, .0570, .0640, .0640])
    x, y = C._px[::-1, 0], C._px[::-1, 1]
    z = [desde] + [q for q in zs if desde + .012 < q < hasta - .012] + [hasta]
    r = []
    for q in z:
        k = g if bajo is None else np.interp(q, [desde, desde + .13], [bajo, g])
        i = lambda t: float(np.interp(q, zs, t)) * k
        r.append((q, i(a), i(f), i(b), float(np.interp(q, zs, y)), float(np.interp(q, zs, x))))
    if bajo is not None or g > 1.08:
        r.insert(0, (desde + .004, r[0][1] * .7, r[0][2] * .7, r[0][3] * .7, *r[0][4:]))
    return Pieza(nombre, anillos(r, pliegues=pliegues), pincel, p_pierna, 9, 5, vl=.009, espejo=True, dens=dens)


def pie(pincel, g=1.0, nombre="pie", punta=0.0):
    """El pie, desnudo o calzado; g: cuánto abulta el calzado. punta: cuánto se levanta la de una babucha."""
    e, k = C._enbota, .84 * g
    s = C._Bota([e(.006, .1000, 0, .0310 * k, .0310 * k, .0330 * k), e(.001, .0800, 6, .0350 * k, .0350 * k, .0380 * k), e(.002, .0560, 22, .0330 * k, .0370 * k, .0400 * k),
                 e(.012, .0370, 50, .0330 * k, .0370 * k, .0540 * k, 2.2), e(.036, .0260, 78, .0340 * k, .0320 * k, .0300 * k, 2.4), e(.070, .0210, 90, .0385 * k, .0240 * k, .0220 * k, 2.6),
                 e(.100, .0165 + punta * .3, 92, .0365 * k, .0180 * k, .0170 * k, 2.6), e(.124 + punta * .4, .0140 + punta, 94, .0250 * k, .0125 * k, .0130 * k, 2.4), e(.134 + punta * .7, .0120 + punta * 1.6, 95, .0040, .0030, .0040, 2.2)])
    return Pieza(nombre, s, pincel, p_bota, 8, 4, v=.004, vl=.013, espejo=True, dens=.85)


# ---------------------------------------------------------------- la cabeza, sin nada puesto
_hz = np.array([.797, .804, .815, .832, .858, .892, .925, .948, .962, .967])
_ha = np.array([.0180, .0350, .0445, .0490, .0520, .0525, .0490, .0370, .0190, .0020])
_hf = np.array([.0245, .0465, .0560, .0595, .0595, .0575, .0510, .0390, .0200, .0020])
_hb = np.array([.0300, .0400, .0460, .0530, .0620, .0660, .0610, .0470, .0240, .0020])
_hv = np.concatenate([[0], np.cumsum(np.hypot(np.diff(_hz), np.diff(_hf)))])
_hv /= _hv[-1]
z_cara = lambda v: pchip(_hv, _hz, v)


def _cabeza(u, v):
    u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
    z = z_cara(np.clip(v, 0, 1))
    th = 2 * np.pi * (u - .5)
    s, c = np.sin(th), np.cos(th)
    a, f, b = (pchip(_hz, t, z) for t in (_ha, _hf, _hb))
    r = 1 / np.sqrt((s / a) ** 2 + (c / np.where(c > 0, f, b)) ** 2)
    r = r + C.rasgos(r * s, z) * np.maximum(c, 0) * suave(.905, .890, z)
    r = r + .0125 * campana(np.abs(s) - 1, .05) * campana(c + .10, .22) * campana(z - .862, .015)      # orejas
    return np.stack([r * s, -.008 - r * c, z], -1)


def p_pescuezo(p, u, v, lado):
    s, c = suave(.755, .785, p[:, 2]), suave(.798, .815, p[:, 2]) * .55
    return {"pecho": 1 - s, "cuello": s * (1 - c), "cabeza": s * c}


def cabeza(pincel):
    """Cara, cuero cabelludo, orejas y pescuezo. El pelo corto va pintado; el largo, la barba y lo que se pone encima son otras piezas."""
    import pinceles
    vz = lambda *z: [float(np.interp(q, _hz, _hv)) for q in z]
    p = Pieza("cabeza", Lamina(_cabeza), pincel, p_cabeza, [0, .13, .235, .28, .33, .385, .425, .462, .5, .538, .575, .615, .67, .72, .765, .87, 1], [0, .25, .38, .5, .62, .75, 1],
              vz(.797, .810, .824, .837, .851, .865, .880, .905, .930, .950, .967), vz(.797, .820, .858, .910, .945, .967), 1.7, clase=CARA, cabeza=True)
    p.cerrado = True
    return [p, Pieza("pescuezo", anillos([(.738, .058, .044, .054), (.765, .046, .041, .048), (.800, .0395, .0395, .0435), (.826, .038, .036, .042)]), pinceles.piel(pincel.tono), p_pescuezo, 8, 5, vl=.02, dens=.8)]


# ---------------------------------------------------------------- las del soldado normando, tal cual
def del_soldado(*nombres):
    """Sus partes (soldado/malla.py) con su pintura. La máscara verde es allá la cota y acá la piel: se apaga."""
    import copy
    import pintura
    r = []
    for q in M.PARTES:
        if q.nombre not in nombres:
            continue
        q = copy.copy(q)
        relieve, pintar = pintura.PINTORES[q.nombre]

        def pintar_(L, pintar=pintar, cara=q.nombre == "cabeza"):
            pintar(L)
            L.cota = np.zeros_like(L.cota)
            if not cara:
                L.tinte = np.zeros_like(L.tinte)
        q.pincel, q.sombra = (relieve, pintar_), q.nombre not in M.SIN_SOMBRA
        q.clase = CARA if q.nombre == "cabeza" else 0
        if not q.nombre.startswith("escudo"):                   # el horno busca los del escudo por su nombre (malla.corregir)
            q.nombre = "soldado_" + q.nombre
        if q.nombre in ("guarda", "empunadura", "pomo", "pulgar", "estribo", "cuerda", "escudo_canto"):
            q.solo = "cerca"                                    # a la cámara de juego no miden ni un punto
        q.ul, q.vl = q.ul or [0, .5, 1], q.vl or [q.v[0], q.v[-1]]
        r.append(q)
    return r
