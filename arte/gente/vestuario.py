"""El vestuario: ropa, armaduras, lo de la cabeza, escudos, armas y herramientas. Cada función da una pieza lista para ponerle a
cualquiera; lo que cambia de un pueblo a otro (medidas y pintura) son sus parámetros. El primero es siempre la pintura (pinceles.py).

Medidas en alturas de persona: a la cámara de juego una persona son unos 60 puntos, así que 0,02 es un punto. Lo que tiene que
distinguirse de lejos va exagerado. 7k-moderno. GPL-3.0-or-later.
"""
import numpy as np
from piezas import (BARBA, C, EN_ESCUDO, EN_MANO, EN_TIRO, GORRO_1, PELO, Parejo, Pieza, Tubo, anillos, barra, caja, campana, cinta, fbm, manto_abierto, p_atras,
                    p_capa, p_delantal, p_hombrera, p_hombros, p_ropa, pano, suave, unidad)
import pinceles as I

V = lambda *a: np.array(a, float)


# ---------------------------------------------------------------- el tronco
_ALTO = [(.553, .099, .078, .074), (.580, .099, .079, .073), (.600, .106, .088, .080), (.640, .117, .098, .089), (.680, .128, .104, .098), (.715, .128, .099, .098),
         (.742, .107, .079, .083), (.765, .072, .061, .064), (.780, .049, .046, .050)]


def _caida(ondas, amp, desde):
    def h(u, v, p, det):
        z = p[..., 2]
        c = suave(desde, desde - .20, z)
        r = amp * c * C.faldon(u, ondas, .13)
        if det:
            r = r + .010 * (fbm(p * [1, 1, .35], 18, 3, 5) - .5) * suave(.80, .72, z) + .004 * c * np.cos(2 * np.pi * (ondas * 2 * u + .3))
        return r
    return h


def tunica(pincel, ruedo=.40, vuelo=.145, g=0.0, cintura=1.0, cuello=.780, ondas=9, amp=.016, nombre="tunica", dens=1.0, u=16, fondo=.84):
    """Del cuello al ruedo. vuelo: medio ancho abajo; cintura: más de 1, suelta, sin ceñir; g: grueso de más. Una toga larga es ruedo=.10."""
    r = [(z, a * (np.interp(z, [.553, .600, .66], [cintura, cintura, 1])) + g, f * np.interp(z, [.553, .600, .66], [cintura, cintura, 1]) + g, b * np.interp(z, [.553, .600, .66], [cintura, cintura, 1]) + g)
         for z, a, f, b in _ALTO if z <= cuello]
    a0, f0, b0 = r[0][1:]
    ab = []
    for z in sorted({ruedo, ruedo + .002, *[q for q in (.16, .24, .32, .40, .46, .51) if q > ruedo + .03]}):
        t = (.553 - z) / (.553 - ruedo)
        k = 1 - (1 - t) ** 1.7
        ab.append((z, a0 + (vuelo - a0) * k, f0 + (vuelo * fondo - f0) * k, b0 + (vuelo * fondo * 1.02 - b0) * k))
    ab[0] = (ab[0][0] + .004, ab[0][1] * .94, ab[0][2] * .94, ab[0][3] * .94)             # el dobladillo
    return Pieza(nombre, anillos(ab + r, 2.3, _caida(ondas, amp, .545)), pincel, p_ropa, u, 8, v=.0025, vl=.009, dens=dens)


def falda(pincel, z0=.36, z1=.580, vuelo=.140, alto=.102, ondas=10, amp=.014, nombre="falda", n=2.3, dens=1.0, fondo=.84, u=16):
    """De la cintura para abajo: pollerín, faldellín, tiras de coraza."""
    r = []
    for t in (0, .02, .3, .65, .92, 1):
        k = 1 - t ** 1.6
        a = alto + (vuelo - alto) * k
        r.append((z0 + (z1 - z0) * t, a * (.94 if t == 0 else 1), a * (.80 + (fondo - .80) * k) * (.94 if t == 0 else 1), a * (.76 + (fondo - .74) * k) * (.94 if t == 0 else 1)))
    return Pieza(nombre, anillos(r, n, _caida(ondas, amp, z1 - .02)), pincel, p_ropa, u, 8, v=.003, vl=.010, dens=dens)


def coraza(pincel, g=.006, z0=.545, z1=.775, nombre="coraza", dens=1.0, cintura=1.0, relieve=None):
    """Lo rígido sobre el pecho: de bronce, de chapitas, de cuero."""
    r = [(z, a * (cintura if z < .60 else 1) + g, f * (cintura if z < .60 else 1) + g, b * (cintura if z < .60 else 1) + g) for z, a, f, b in _ALTO if z0 <= z <= z1]
    r = [(r[0][0] - .004, r[0][1] * .92, r[0][2] * .92, r[0][3] * .92)] + r
    r.append((r[-1][0] + .006, r[-1][1] * .86, r[-1][2] * .86, r[-1][3] * .86))
    return Pieza(nombre, anillos(r, 2.4, relieve), pincel, p_ropa, 16, 8, vl=.010, dens=dens)


def cinto(pincel, z=.566, alto=.034, g=.012, nombre="cinto", k=1.0):
    a, f, b = .099 * k + g, .079 * k + g, .074 * k + g
    return Pieza(nombre, anillos([(z - alto / 2, a - .010, f - .010, b - .010), (z - alto / 2 + .003, a, f, b), (z + alto / 2 - .003, a, f, b), (z + alto / 2, a - .010, f - .010, b - .010)], 2.3),
                 pincel, p_ropa, 14, 8, v=.001, vl=.02, dens=.9)


def cuello(pincel, ancho=.150, z0=.700, z1=.795, g=0.0, nombre="cuello", ondas=0, amp=.0):
    """Lo que va sobre los hombros alrededor del cuello: collar de plumas o cuentas, piel, bufanda, esclavina."""
    k = lambda t: z0 + (z1 - z0) * t
    r = [(k(0) + .004, ancho * .90, ancho * .74, ancho * .74), (k(0), ancho, ancho * .82, ancho * .84), (k(.35), ancho * .90 + g, ancho * .78 + g, ancho * .80 + g),
         (k(.68), ancho * .62 + g, ancho * .60 + g, ancho * .62 + g), (k(.92), .052 + g, .052 + g, .054 + g), (k(1), .046, .046, .048)]
    pl = (lambda u, v, p, det: amp * (1 - v) * np.cos(2 * np.pi * ondas * u)) if ondas else None
    return Pieza(nombre, anillos(r, 2.2, pl), pincel, p_hombros, 16, 8, vl=.010)


def capa(pincel, z0=.22, ancho=.185, atras=.165, nombre="capa", arriba=.765, ondas=.055, abre=104, cierre=16, dens=.8):
    """Capa que cae por la espalda. abre: hasta qué ángulo llega de cada lado, desde la espalda."""
    k = [(z0, ancho, atras, .030, ondas), (z0 + (.60 - z0) * .5, ancho * .97, atras * .92, .026, ondas * .8), (.60, .152, .122, .020, ondas * .45), (.70, .150, .116, .010, ondas * .2),
         (.742, .128, .098, .004, 0), (arriba, .082, .072, .002, 0)]
    return Pieza(nombre, manto_abierto(k, abre, cierre), pincel, p_capa, 18, 8, v=[0, .15, .3, .45, .6, .8, .9, 1], vl=[0, .4, .6, .8, 1], dens=dens)


def capita(pincel, z0=.50, ancho=.175, nombre="capita"):
    """Mantilla corta por los hombros."""
    k = [(z0, ancho, .135, .020, .03), (.62, .158, .122, .014, .02), (.70, .152, .116, .008, .01), (.742, .130, .098, .004, 0), (.772, .070, .064, .002, 0)]
    return Pieza(nombre, manto_abierto(k, 128, 10), pincel, p_capa, 16, 8, v=[0, .25, .5, .75, .9, 1], vl=[0, .5, .75, 1])


def delantal(pincel, z0=.33, z1=.715, ancho=.088, nombre="delantal"):
    """Peto y falda de cuero por delante."""
    def fn(u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        q = (u - .5) * 2
        z = z0 + (z1 - z0) * v
        an = np.interp(z, [z0, .50, .58, .62, z1], [ancho * 1.18, ancho * 1.12, ancho, ancho * .82, ancho * .62])
        y0 = np.interp(z, [z0, .45, .553, .60, .68, .72], [-.150, -.128, -.098, -.106, -.120, -.115])
        return np.stack([q * an, y0 + 3.4 * (q * an) ** 2, z], -1)
    from piezas import Lamina
    return Pieza(nombre, Lamina(fn), pincel, p_delantal, 6, 4, v=[0, .2, .4, .6, .7, .85, 1], vl=[0, .33, .62, 1])


def taparrabo(pincel, z0=.24, ancho=.052, nombre="taparrabo", z1=.575, atras=False, y=.108):
    if atras:
        return Pieza(nombre, pano(ancho, ancho * .9, z0, z1, y + .030, y - .012, curva=.3), pincel, p_atras, 4, 2, v=[0, .33, .66, 1], vl=[0, .5, 1])
    return Pieza(nombre, pano(ancho, ancho * .9, z0, z1, -y - .040, -y + .004, curva=.3), pincel, p_delantal, 4, 2, v=[0, .33, .66, 1], vl=[0, .5, 1])


def hombreras(pincel, largo=.105, ancho=.066, nombre="hombreras", alto=.012, cae=1.0, fondo=1.05):
    """Una chapa curva sobre cada hombro, que cae por el brazo."""
    ab = unidad(V(-.80, .02, -.70 * cae))
    p0 = V(-.082, .004, .760 + alto)
    pts = [p0, p0 + ab * largo * .35, p0 + ab * largo * .75, p0 + ab * largo]
    e = unidad(np.cross(ab, V(0, 1, 0)))
    if e[2] < 0:
        e = -e
    r = []
    for q, a in zip(pts, (.70, 1.0, 1.0, .96)):
        t = ab
        e2 = -e
        r.append(dict(c=q + e * .004, a=ancho * a, f=.046 + .014 * a, b=.030, n=2.6, e1=np.cross(e2, t), e2=e2))
    r.insert(0, dict(r[0], a=.01, f=.01, b=.01))
    r.append(dict(r[-1], a=ancho * .7, f=.03, b=.02))
    return Pieza(nombre, Tubo(r), pincel, p_hombrera, 10, 5, v=.001, vl=.02, espejo=True)


# ---------------------------------------------------------------- la cabeza: van agrandadas con ella
def _cab(nombre, sup, pincel, u=14, ul=6, clase=0, v=.0015, vl=.009, **k):
    return Pieza(nombre, sup, pincel, "cabeza", u, ul, v=v, vl=vl, clase=clase, cabeza=True, **k)


def casquete(pincel, z0=.885, z1=.985, g=.006, nombre="casquete", clase=0, punta=0.0, relieve=None, n=2.0, atras=0.0):
    """Gorro o casco ajustado. punta: cuánto se afina arriba (0, redondo; 1, cónico). atras: cuánto baja en la nuca."""
    g, z1, k = g + .004, z1 + .004, []                   # de lejos tiene ocho lados: si va justo, asoma el pelo
    for t in (0, .02, .22, .45, .68, .85, .96, 1):
        z = z0 + (z1 - z0) * t
        r = np.sqrt(max(1 - max(t - .12, 0) ** 2 / .7744, 0)) if t < 1 else .02
        c = 1 - max(t - .10, 0) / .9 * .98
        q = r * (1 - punta) + c * punta
        k.append(dict(c=(0, -.0095, z), a=max((.0560 + g) * q, .0018), f=max((.0640 + g) * q, .0018), b=max((.0680 + g) * q, .0018), n=n, zb=-atras * (1 - t)))
    k[0] = dict(k[0], a=k[1]["a"] * .9, f=k[1]["f"] * .9, b=k[1]["b"] * .9)
    return _cab(nombre, Tubo(k, pliegues=relieve), pincel, ul=8, clase=clase)


def copa(pincel, claves, nombre="copa", clase=0, n=2.0, u=14, ul=7, vl=.009, relieve=None, giro=0.0):
    """Cualquier sombrero de anillos: (z, medio ancho, adelante, atrás[, y]). Se cierra arriba."""
    k = [(c[0], c[1], c[2], c[3], c[4] if len(c) > 4 else -.0095) for c in claves]
    return _cab(nombre, anillos(k, n, relieve, giro, tapa_arriba=True), pincel, u, ul, clase, vl=vl)


def sombrero_cono(pincel, ancho=.135, z0=.895, z1=.985, nombre="sombrero_cono", clase=0):
    """El de paja, ancho y en punta."""
    return copa(pincel, [(z0 + .006, ancho * .90, ancho * .90, ancho * .90), (z0, ancho, ancho, ancho), (z0 + .005, ancho * .985, ancho * .985, ancho * .985), (z0 + (z1 - z0) * .5, ancho * .54, ancho * .54, ancho * .54), (z1, .010, .010, .010)], nombre, clase, ul=8)


def turbante(pincel, ancho=.088, z0=.888, alto=.088, nombre="turbante", clase=0, vueltas=5, torcido=.018):
    def bandas(u, v, p, det):
        k = (v * vueltas + .9 * np.sin(2 * np.pi * u)) % 1
        return .0070 * (np.sqrt(np.clip(1 - (2 * k - 1) ** 2, 0, 1)) - .6) * suave(0, .08, v) * suave(1, .93, v)
    alto = max(alto, .986 - z0)                            # si no, asoma la coronilla
    r = [dict(c=(0, -.0095, z0 + .004), a=.058, f=.066, b=.066), dict(c=(0, -.0095, z0), a=ancho * .80, f=ancho * .88, b=ancho * .86), dict(c=(0, -.0095, z0 + alto * .32), a=ancho, f=ancho * 1.06, b=ancho * 1.05),
         dict(c=(0, -.0085, z0 + alto * .66), a=ancho * .93, f=ancho * .98, b=ancho), dict(c=(torcido, -.006, z0 + alto * .92), a=ancho * .55, f=ancho * .58, b=ancho * .62), dict(c=(torcido, -.005, z0 + alto), a=.004, f=.004, b=.004)]
    return _cab(nombre, Tubo(r, pliegues=bandas), pincel, 14, 6, clase)


def corona(pincel, z0=.905, alto=.045, r=.066, puntas=8, nombre="corona", clase=0, abre=1.10):
    """Aro con puntas, abierto arriba: la vuelta tiene un nudo en cada punta y otro en cada hueco."""
    u = list(np.linspace(0, 1, puntas * 2 + 1))

    def fn(u_, v):
        u_, v = np.broadcast_arrays(np.asarray(u_, float), np.asarray(v, float))
        a = 2 * np.pi * u_
        pt = np.abs(((u_ * puntas) % 1) - .5) * 2
        z = z0 + v * alto * (.42 + .58 * (1 - pt))
        k = 1 + (abre - 1) * v
        return np.stack([-np.sin(a) * r * k, -.0095 + np.cos(a) * r * 1.12 * k, z], -1)
    from piezas import Lamina
    return _cab(nombre, Lamina(fn), pincel, u, u if puntas <= 6 else u[::2], clase, v=[0, .4, 1], vl=[0, 1])


def cresta(pincel, alto=.075, largo=.150, grueso=.013, z0=.955, y0=-.010, atras=.05, nombre="cresta", clase=0, traves=False):
    """Penacho de crin sobre el casco, de la frente a la nuca (o de oreja a oreja)."""
    pts, an = [], []
    for a in np.linspace(-62, 118, 8):
        r = np.radians(a)
        q = largo * .5
        pts.append(V(0, y0 + q * np.sin(r), z0 + q * .72 * np.cos(r) - (atras if a > 90 else 0)))
        an.append(alto * .5 * np.interp(a, [-62, -30, 40, 118], [.55, 1, 1, .62]))
    pts = np.array(pts)
    if traves:
        pts = np.stack([pts[:, 1] - y0, np.full(len(pts), y0), pts[:, 2]], -1)
    s = cinta(pts, an, [grueso] * len(pts), (1, 0, 0) if not traves else (0, 1, 0), 3.0)
    return _cab(nombre, s, pincel, 8, 4, clase, vl=.02)


def cuernos(pincel, largo=.115, abre=.085, grueso=.017, nombre="cuernos", clase=0, z0=.925, arriba=1.0, adelante=0.0):
    pts = [V(-.050, -.0095, z0), V(-.050 - abre * .75, -.0095 - adelante * .5, z0 + largo * .12 * arriba), V(-.050 - abre, -.0095 - adelante, z0 + largo * .55 * arriba), V(-.050 - abre * .86, -.0095 - adelante * 1.2, z0 + largo * arriba)]
    g = [grueso, grueso * .86, grueso * .55, .002]
    return _cab(nombre, cinta(pts, g, g, (0, 1, 0)), pincel, 6, 3, clase, v=.001, vl=.02, espejo=True)


def media_luna(pincel, ancho=.095, alto=.085, z0=.930, y=-.088, grueso=.009, nombre="media_luna", clase=0):
    """El adorno de frente de un casco japonés: dos astas anchas."""
    pts = [V(.002, y, z0), V(-ancho * .55, y - .004, z0 + alto * .16), V(-ancho * .95, y - .002, z0 + alto * .58), V(-ancho, y + .004, z0 + alto)]
    return _cab(nombre, cinta(pts, [.017, .017, .012, .002], [grueso] * 3 + [.002], (0, 1, 0), 2.6), pincel, 8, 4, clase, v=.001, vl=.02, espejo=True)


def penacho(pincel, alto=.13, ancho=.13, z0=.925, y=.012, inclina=.35, nombre="penacho", clase=0, curva=1.0, abre=1.0):
    """Abanico de plumas parado detrás de la frente. v va de la base a las puntas."""
    def fn(u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        a = (.5 - u) * np.pi * abre                               # de frente a la cámara: el revés no se distingue
        rr = .030 + v * (alto * (.80 + .20 * np.cos(a)))
        x = np.sin(a) * (rr * ancho / .13)
        z = z0 + np.cos(a) * rr
        return np.stack([x, y + inclina * (z - z0) * curva + .012 * v, z], -1)
    from piezas import Lamina
    return _cab(nombre, Lamina(fn), pincel, 12, 6, clase, v=[0, .5, 1], vl=[0, 1])


def capucha(pincel, nombre="capucha", clase=0, larga=False):
    """Capucha echada sobre la frente: de frente se mete detrás de la cara, que asoma."""
    r = [dict(c=(0, .004, .728), a=.135, f=.108, b=.110), dict(c=(0, .004, .724), a=.142, f=.114, b=.116), dict(c=(0, .004, .752), a=.122, f=.092, b=.100), dict(c=(0, .004, .780), a=.080, f=.060, b=.076),
         dict(c=(0, .002, .806), a=.066, f=.040, b=.074), dict(c=(0, -.004, .846), a=.071, f=.038, b=.080), dict(c=(0, -.008, .888), a=.074, f=.052, b=.086), dict(c=(0, -.010, .912), a=.073, f=.088, b=.086),
         dict(c=(0, -.008, .945), a=.062, f=.076, b=.080), dict(c=(0, .004, .975), a=.040, f=.046, b=.060), dict(c=(0, .022 if larga else .014, .996), a=.016, f=.020, b=.026), dict(c=(0, .030 if larga else .016, 1.0), a=.002, f=.002, b=.002)]
    return Pieza(nombre, Tubo(r), pincel, p_hombros, 14, 8, vl=.011, clase=clase, dens=.9)


def velo(pincel, z0=.735, ancho=.088, nombre="velo", clase=0, abre=118, frente=.0):
    """Tela que cae de la cabeza a los hombros, abierta en la cara: nemes, velo, nuca de casco."""
    k = [(z0, ancho * 1.05, ancho * .98, -.006, .02), (z0 + .06, ancho * .98, ancho * .95, -.008, .01), (.895, .070, .080, -.0095, 0), (.935, .064, .074, -.0095, 0)]
    return _cab(nombre, manto_abierto(k, abre, 0, 5), pincel, 12, 6, clase, v=[0, .33, .66, 1], vl=[0, .5, 1])


def melena(largo=.06, g=.010, nombre="melena", ancho=1.0, z1=.972):
    """Pelo largo: del casco de la cabeza a los hombros. El color es el de cada persona."""
    k = [(.885 - largo, .056 * ancho + g, .064 * ancho + g, -.004, .03), (.86, .056 * ancho + g, .064 * ancho + g, -.006, .02), (.905, .054 + g, .062 + g, -.0085, .01), (.945, .040 + g, .046 + g, -.009, 0), (z1, .004, .004, -.009, 0)]
    return _cab(nombre, manto_abierto(k, 122, -56, 9), I.pelo(1.2), 14, 6, PELO, v=[0, .25, .5, .75, .9, 1], vl=[0, .5, .8, 1])


def rodete(pincel=None, z=.985, r=.026, y=.006, nombre="rodete", clase=PELO, alto=1.3):
    return _cab(nombre, anillos([(z - r * alto, r * .55, r * .55, r * .55, y), (z - r * .5, r, r, r, y), (z + r * .3, r * .9, r * .9, r * .9, y), (z + r * .9, .002, .002, .002, y)]), pincel or I.pelo(.7), 8, 5, clase)


def barba(largo=.06, ancho=1.0, nombre="barba", siempre=False):
    """Barba con cuerpo. Si no es "siempre", la lleva sólo el que tiene barba entera."""
    z = .846
    r = [dict(c=(0, -.030, z + .012), a=.052 * ancho, f=.020, b=.012), dict(c=(0, -.036, z - .012), a=.050 * ancho, f=.036, b=.018), dict(c=(0, -.042, z - .012 - largo * .45), a=.040 * ancho, f=.036, b=.022),
         dict(c=(0, -.052, z - .012 - largo * .85), a=.022 * ancho, f=.024, b=.018), dict(c=(0, -.058, z - .016 - largo), a=.003, f=.003, b=.003)]
    r.insert(0, dict(r[0], a=.004, f=.004, b=.004))
    return _cab(nombre, Tubo(r[::-1]), I.pelo(1.0), 10, 5, PELO if siempre else BARBA)


def carrilleras(pincel, z0=.815, abre=150, ancho=.066, nombre="carrilleras", clase=0):
    """Lo que baja del casco y tapa las mejillas y la nuca; abre: de un lado y del otro, desde atrás."""
    k = [(z0, ancho, ancho * 1.06, -.006, 0), (z0 + .035, ancho * 1.01, ancho * 1.10, -.0085, 0), (.895, .063, .073, -.0095, 0), (.915, .058, .068, -.0095, 0)]
    return _cab(nombre, manto_abierto(k, abre, -12), pincel, 14, 8, clase, v=[0, .33, .66, 1], vl=[0, .5, 1])


def nasal(pincel, z0=.850, z1=.905, ancho=.009, nombre="nasal"):
    return _cab(nombre, caja(V(0, -.0900, z0), V(0, -.0800, z1), ancho, .005), pincel, 4, 4, v=.001, vl=.001, sombra=False, solo="cerca")


def tabla_de_corona(pincel, ancho=.060, largo=.105, z=.985, nombre="tabla_corona"):
    """La tabla chata sobre el gorro del emperador."""
    return _cab(nombre, caja(V(0, largo - .01, z), V(0, -largo - .01, z + .008), ancho, .006, (0, 0, 1)), pincel, 4, 4, v=.001, vl=.001)


def alas(pincel, z=.925, largo=.105, y=.035, nombre="alas", clase=0):
    """Las dos tiras duras a los costados del gorro de un letrado chino."""
    return _cab(nombre, cinta([V(-.045, y, z), V(-.045 - largo * .5, y + .006, z + .006), V(-.045 - largo, y, z)], [.013, .010, .015], [.004] * 3, (0, 1, 0), 3.0), pincel, 4, 4, clase, v=.001, vl=.02, espejo=True)


def pluma(pincel, z0=.93, alto=.13, x=.0, y=-.060, atras=.05, ancho=.016, nombre="pluma", clase=0):
    """Una pluma parada."""
    pts = [V(x, y, z0), V(x, y + atras * .15, z0 + alto * .35), V(x, y + atras * .5, z0 + alto * .75), V(x, y + atras, z0 + alto)]
    return _cab(nombre, cinta(pts, [.004, ancho, ancho * .95, .003], [.004] * 4, (0, 1, 0), 2.0), pincel, 4, 4, clase, v=.001, vl=.012)


# ---------------------------------------------------------------- escudos: en su hueso, o a la espalda
def escudo_redondo(pincel, r=.165, comba=.040, bocha=.030, nombre="escudo", espalda=False, u=16):
    """Mira a -Y. Se pinta por distancia al centro: radio(L)."""
    k = [(.012, .002), (.012, r * .985), (.002, r), (-comba * .30, r * .90), (-comba * .72, r * .60)]
    k += [(-comba * .92, r * .30), (-comba - bocha * .5, r * .22), (-comba - bocha, r * .10), (-comba - bocha * 1.05, .002)] if bocha else [(-comba * .95, r * .30), (-comba, .002)]
    o = EN_ESCUDO if not espalda else V(.0, .150, .625)
    e = 1 if not espalda else -1
    s = Tubo([dict(c=o + V(0, y * e, 0), a=q, f=q, n=2.0, e1=(1 if not espalda else -1, 0, 0), e2=(0, 0, -1)) for y, q in k])
    return Pieza(nombre, s, pincel, "escudo" if not espalda else "pecho", u, 9, v=.001, vl=.022)


def radio(L):
    o = EN_ESCUDO if L.p[..., 0].mean() > .4 else V(0, .150, .625)
    return np.hypot(L.p[..., 0] - o[0], L.p[..., 2] - o[2])


def anillo(r0, r1):
    return lambda L: suave(r0 - .002, r0 + .002, radio(L)) * suave(r1 + .002, r1 - .002, radio(L))


def rayos(n, parte=.5):
    def f(L):
        o = EN_ESCUDO if L.p[..., 0].mean() > .4 else V(0, .150, .625)
        a = np.arctan2(L.p[..., 0] - o[0], L.p[..., 2] - o[2]) / (2 * np.pi) * n
        return suave(parte / 2 + .02, parte / 2 - .02, np.abs((a % 1) - .5))
    return f


def bochas(n, r, tam=.016):
    def f(L):
        o = EN_ESCUDO if L.p[..., 0].mean() > .4 else V(0, .150, .625)
        x, z, m = L.p[..., 0] - o[0], L.p[..., 2] - o[2], 0
        for k in range(n):
            a = 2 * np.pi * k / n
            m = np.maximum(m, suave(tam + .002, tam - .002, np.hypot(x - r * np.sin(a), z - r * np.cos(a))))
        return m
    return f


def escudo_oval(pincel, alto=.66, ancho=.150, grueso=.012, nombre="escudo", punta=.62):
    """El de cuero de buey, en almendra."""
    k = []
    for t in np.linspace(0, 1, 9):
        w = max((1 - abs(2 * t - 1) ** 2.3) ** punta, .02) * ancho
        k.append(dict(c=EN_ESCUDO + V(0, .10 * (2 * t - 1) ** 2 * .35, (t - .5) * alto), a=w, f=grueso if 0 < t < 1 else .003, n=3.0))
    return Pieza(nombre, Parejo(k), pincel, "escudo", 8, 4, v=.001, vl=.02)


# ---------------------------------------------------------------- hojas y armas: el origen es el puño, y la hoja va hacia arriba (Z)
def _m(x, z, y=0.0):
    return EN_MANO + V(x, y, z)


def _arma(nombre, sup, pincel, u=8, ul=4, hueso="espada", v=.0012, vl=.012, **k):
    return Pieza(nombre, sup, pincel, hueso, u, ul, v=v, vl=vl, **k)


def asta(pincel, z0=-.48, z1=.62, r=.0125, nombre="asta"):
    return _arma(nombre, barra(_m(0, z0), _m(0, z1), [(0, r), (1, r * .92)]), pincel, 6, 4)


def moharra(pincel, z0=.60, largo=.20, ancho=.034, grueso=.0075, nombre="moharra"):
    """Punta de lanza en hoja de laurel."""
    return _arma(nombre, barra(_m(0, z0), _m(0, z0 + largo), [(0, .014, .012), (.12, .014, .010), (.30, ancho, grueso), (.55, ancho * .78, grueso * .8), (1, .002)], n=1.4), pincel, 4, 4, vl=.02)


def hoja_curva(pincel, puntos, anchos, grueso=.0065, nombre="hoja", n=1.4):
    """Hoja por una línea en el plano del filo: puntos (x, z)."""
    return _arma(nombre, cinta([_m(x, z) for x, z in puntos], anchos, [grueso] * (len(anchos) - 1) + [.002], n=n), pincel, 4 if n < 1.9 else 6, 4, vl=.006)


def puno(pincel, z0=-.05, z1=.03, r=.0125, nombre="puno"):
    return _arma(nombre, barra(_m(0, z0), _m(0, z1), [(0, r * 1.25), (.12, r), (1, r)]), pincel, 6, 3, sombra=False, solo="cerca")


def guarda(pincel, z=.034, ancho=.045, r=.011, nombre="guarda", redonda=False):
    if redonda:
        return _arma(nombre, barra(_m(0, z - .005), _m(0, z + .005), [(0, ancho * .8, ancho), (1, ancho * .8, ancho)]), pincel, 8, 5, sombra=False, solo="cerca")
    return _arma(nombre, barra(_m(-ancho, z), _m(ancho, z), [(0, r), (.2, r * .8), (.8, r * .8), (1, r)]), pincel, 6, 3, sombra=False, solo="cerca")


def maza_puas(pincel, largo=.44, r=.046, nombre="maza"):
    return _arma(nombre, barra(_m(0, -.10), _m(0, largo), [(0, .020), (.06, .014), (.30, .016), (.55, r * .68), (.80, r), (.95, r * .82), (1, r * .3)]), pincel, 10, 6)


def puas(pincel, largo=.44, r=.046, nombre="puas"):
    """Una corona de púas: un anillo en estrella, dos veces."""
    k = []
    for z, q in ((largo * .60, .8), (largo * .60 + .012, 1.75), (largo * .60 + .024, .8), (largo * .84, .9), (largo * .84 + .012, 1.75), (largo * .84 + .024, .8)):
        k.append(dict(c=_m(0, z), a=r * q, f=r * q, n=2.0))

    def estrella(u, v, p, det):
        q = np.hypot(p[..., 0] - EN_MANO[0], p[..., 1] - EN_MANO[1])
        return -(q - r * .7) * (np.abs(((u * 6) % 1) - .5) < .42) * (q > r * 1.05)
    return _arma(nombre, Tubo(k, pliegues=estrella), pincel, 12, 6, v=6, vl=[0, .2, .4, .6, .8, 1], sombra=False)


def hoja_hacha(pincel, z=.40, largo=.125, filo=.115, lado=1, nombre="hacha", grueso=.012):
    """Una hoja de hacha, abierta en abanico hacia un lado."""
    pts = [_m(lado * .004, z), _m(lado * largo * .30, z + .004), _m(lado * largo * .70, z + .008), _m(lado * largo, z + .010)]
    return _arma(nombre, cinta(pts, [.026, .030, filo * .62, filo], [grueso, grueso * .8, grueso * .45, .0015], (0, 1, 0), 3.4, giro=.125), pincel, 4, 4, v=.001, vl=.001)


def arco_de_tiro(pincel, alto=.62, curva=.13, r=.0125, nombre="arco", recurvo=0.0):
    """Se empuña en el medio y apunta a -Y; va en el hueso del tiro."""
    pts, g = [], []
    for t in np.linspace(-1, 1, 11):
        a = abs(t)
        y = curva * a ** 1.8 - (recurvo * max(a - .72, 0) * 1.6)
        pts.append(EN_TIRO + V(0, y - .012, t * alto * .5))
        g.append(r * (1 - .55 * a))
    return _arma(nombre, cinta(pts, g, g, (1, 0, 0)), pincel, 6, 4, "ballesta", vl=.02)


def cuerda_de_arco(pincel, alto=.62, curva=.13, r=.0035, nombre="cuerda"):
    return _arma(nombre, barra(EN_TIRO + V(0, curva - .014, -alto * .49), EN_TIRO + V(0, curva - .014, alto * .49), [(0, r), (1, r)]), pincel, 3, 3, "ballesta", sombra=False, solo="cerca")


def flecha(pincel, largo=.46, r=.0065, nombre="flecha"):
    """La que está en la cuerda: va en el hueso del escudo, que en el que tira con arco está libre."""
    return _arma(nombre, barra(EN_ESCUDO + V(0, .12, 0), EN_ESCUDO + V(0, .12 - largo, 0), [(0, .014), (.14, .014), (.16, r), (.88, r), (.90, .014), (1, .002)], (0, 0, 1)), pincel, 4, 3, "escudo", sombra=False, solo="cerca")


# ---------------------------------------------------------------- herramientas
def mazo(pincel, z=.36, largo=.085, r=.044, nombre="mazo"):
    """Cabeza de martillo grande, cruzada."""
    return _arma(nombre, barra(_m(-largo, z), _m(largo, z), [(0, r * .9), (.12, r), (.88, r), (1, r * .9)], n=4.0, giro=.125), pincel, 8, 4, vl=.02)


def pico(pincel, z=.47, largo=.175, grueso=.017, nombre="pico"):
    pts = [_m(x * largo, z - .070 * x * x) for x in np.linspace(-1, 1, 7)]
    g = [.004, .014, .021, .026, .021, .014, .004]
    return _arma(nombre, cinta(pts, g, [grueso * k for k in (.3, .8, 1, 1.15, 1, .8, .3)], n=3.0), pincel, 8, 4, vl=.02)


def tenazas(pincel, largo=.36, nombre="tenazas"):
    """Una de las dos patas; la otra se espeja con lado=-1."""
    s = []
    for lado, nom in ((1, nombre), (-1, nombre + "_2")):
        pts = [_m(lado * .024, -.10), _m(lado * .016, .02), _m(lado * -.002, .16), _m(lado * -.026, .24), _m(lado * -.022, largo - .02), _m(lado * -.006, largo)]
        s.append(_arma(nom, cinta(pts, [.009] * 5 + [.007], [.010] * 6), pincel, 5, 3, vl=.02))
    return s


def pieza_al_rojo(pincel, z=.37, nombre="al_rojo"):
    return _arma(nombre, barra(_m(0, z - .02), _m(0, z + .085), [(0, .026), (1, .026)], n=6.0, giro=.125), pincel, 4, 4)


def tablas(pincel, nombre="tablas", largo=.42, cuantas=3):
    """Tablas al hombro izquierdo, de punta a punta."""
    s = []
    for k in range(cuantas):
        x, z, d = .135 + .012 * k, .800 + .026 * k, (.0, .035, -.030)[k % 3]
        s.append(Pieza(f"{nombre}_{k}", caja(V(x - d, -largo + .03 * k, z - .025), V(x + d, largo - .02 * k, z + .035), .050 - .004 * k, .0115, (0, 0, 1)), pincel, "pecho", 4, 4, v=.001, vl=.001))
    return s


def canasto(pincel, carga=None, nombre="canasto", r=.108, alto=.22, z0=.50, y=.172):
    """A la espalda, con lo que lleva asomando arriba."""
    c = [Pieza(nombre, anillos([(z0, .004, .004, .004, y), (z0 + .004, r * .74, r * .66, r * .66, y), (z0 + alto * .5, r * .92, r * .80, r * .80, y), (z0 + alto * .94, r, r * .88, r * .88, y),
                                (z0 + alto, r * 1.06, r * .94, r * .94, y), (z0 + alto - .012, r * .88, r * .78, r * .78, y)], 2.4), pincel, "pecho", 12, 7, vl=.012)]
    if carga:
        c.append(Pieza(nombre + "_carga", anillos([(z0 + alto - .02, r * .92, r * .82, r * .82, y), (z0 + alto + .022, r * .74, r * .64, r * .64, y), (z0 + alto + .050, r * .30, r * .28, r * .28, y), (z0 + alto + .054, .002, .002, .002, y)], 2.2),
                       carga, "pecho", 9, 6, v=.001, vl=.014))
    return c


def bulto(pincel, r=.085, z=.62, y=.150, nombre="bulto", largo=.12):
    """Atado o manta enrollada, cruzado a la espalda."""
    return Pieza(nombre, barra(V(-largo, y, z), V(largo, y, z), [(0, r * .55), (.10, r * .72), (.5, r * .80), (.90, r * .72), (1, r * .55)], (0, 1, 0)), pincel, "pecho", 9, 6, vl=.012)


def aljaba(pincel, flechas=None, nombre="aljaba", r=.042, largo=.34):
    """Cruzada a la espalda: asoma sobre el hombro derecho."""
    p0, d = V(.065, .118, .520), unidad(V(-.46, .05, .88))
    s = [Pieza(nombre, barra(p0, p0 + d * largo, [(0, r * .7), (.08, r * .84), (.9, r), (1, r * 1.08)]), pincel, "pecho", 9, 6, vl=.014)]
    if flechas:
        s.append(Pieza(nombre + "_flechas", barra(p0 + d * (largo - .02), p0 + d * (largo + .095), [(0, r * .5), (.35, r * .72), (.9, r * .95), (1, r * .7)]), flechas, "pecho", 8, 5, v=.001, vl=.014))
    return s


def rollos(pincel, puntas, nombre="rollos", cuantos=3):
    """Rollos escritos, en un haz a la espalda."""
    s = []
    for k in range(cuantos):
        x, z = (-.050 + .050 * k), .60 + (.0, .035, .010)[k % 3]
        p0, p1 = V(x - .035, .128, z - .11), V(x + .030, .140, z + .155)
        s.append(Pieza(f"{nombre}_{k}", barra(p0, p1, [(0, .022), (.06, .027), (.94, .027), (1, .022)]), pincel, "pecho", 7, 5, vl=.02))
    return s


def pliego(pincel, ancho=.105, alto=.085, nombre="pliego"):
    """El rollo abierto que va leyendo: en el hueso del escudo, que en él está libre."""
    def fn(u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        x, z = (u - .5) * 2, (v - .5) * 2
        return np.stack([EN_ESCUDO[0] + x * ancho, EN_ESCUDO[1] - .022 * x * x + 0 * z, EN_ESCUDO[2] + z * alto], -1)
    from piezas import Lamina
    return Pieza(nombre, Lamina(fn), pincel, "escudo", 4, 2, v=2, vl=None)


def varas(pincel, ancho=.105, alto=.085, r=.014, nombre="varas"):
    return [Pieza(f"{nombre}_{k}", barra(EN_ESCUDO + V(s * ancho, -.026, -alto - .025), EN_ESCUDO + V(s * ancho, -.026, alto + .025), [(0, r * .7), (.12, r * .7), (.13, r * 1.4), (.87, r * 1.4), (.88, r * .7), (1, r * .7)]),
                  pincel, "escudo", 6, 4, v=.001, vl=.02) for k, s in enumerate((-1, 1))]


def vaina_al_cinto(pincel, largo=.44, ancho=.020, curva=0.0, nombre="vaina"):
    """En la cadera izquierda, inclinada hacia atrás, y el puño que asoma cuando el arma está guardada."""
    o, t = C.VAINA, C._vt
    pts = [o + t * (largo * k) + C._v1 * curva * k * k for k in (0, .33, .66, 1)]
    return Pieza(nombre, cinta(pts, [ancho, ancho, ancho * .9, ancho * .6], [.010] * 4, C._v2, 2.6), pincel, "vaina", 8, 4, vl=.012)


def puno_al_cinto(pincel, largo=.10, r=.0125, nombre="puno_guardado"):
    o, t = C.VAINA, C._vt
    return Pieza(nombre, barra(o - t * .005, o - t * largo, [(0, r * 2.0), (.10, r * 2.0), (.12, r), (1, r * 1.1)], C._v2), pincel, "vaina_mango", 6, 4, vl=.02)


# ---------------------------------------------------------------- lo de cada oficio, completo: para sumarlo a la ropa de la etnia
def de_constructor(tabla=None, cabo=None, cabeza=None):
    """Martillo grande en la mano derecha y tablas al hombro izquierdo. Maneras: "carga"."""
    return [tablas(tabla or I.madera(I.MADERA_CLARA, veta=(1, .12, 1))), asta(cabo or I.madera(I.MADERA), -.10, .36, .0125, "cabo_mazo"), mazo(cabeza or I.madera((.50, .35, .20), [(I.franjas(1, .0), I.NEGRO)]))]


def de_minero(cesto=None, carga=None, cabo=None, punta=None):
    """Pico al hombro derecho y canasto con mineral a la espalda. Maneras: "hombro"."""
    return [canasto(cesto or I.paja((.62, .46, .25), trenza=26), carga or I.mineral()), asta(cabo or I.madera(I.MADERA), -.13, .49, .0130, "cabo_pico"), pico(punta or I.metal(I.HIERRO))]


def de_obrero(peto=None, hierro=None):
    """Delantal de cuero y tenazas con una pieza al rojo. Maneras: "arma"."""
    return [delantal(peto or I.cuero(I.CUERO_CLARO, [(I.bordes(.010), I.CUERO)])), tenazas(hierro or I.metal(I.HIERRO)), pieza_al_rojo(I.color((1.0, .42, .10), .5))]


def de_cientifico(papel=None, tinta=I.PARDO, palo=None, puntas="reino"):
    """Rollo abierto en las manos y otros a la espalda. Maneras: "rollo". Si lo atacan, se defiende con un bastón."""
    p = I.LINO * 1.12 if papel is None else papel
    renglones = I.y(I.aros(.016, .34), lambda L: suave(.03, .06, L.u) * suave(.97, .94, L.u) * suave(.10, .14, L.v) * suave(.92, .88, L.v))
    return [pliego(I.tela(p, [(renglones, tinta)], polvo=False)), varas(palo or I.madera(I.MADERA)), rollos(I.tela(p, [(I.altura(.60, .625), puntas)], polvo=False), None),
            asta(palo or I.madera(I.MADERA), -.10, .46, .0120, "baston")]


def de_espia(hoja=None, capa_="reino_oscuro", forro=None):
    """Capa larga con capucha y un puñal que sólo se ve cuando pelea. Maneras: "libre"."""
    paño = I.tela(capa_, [(I.ruedo(.016), I.NEGRO)])
    return [capucha(I.tela(capa_), larga=True), capa(paño, .16, .190, .160, "capa_espia", .755, .07, 128, 10),
            hoja_curva(hoja or I.metal(I.ACERO), [(0, .03), (0, .10), (0, .20)], [.016, .017, .004], nombre="punal"), puno(I.cuero(I.OSCURO), nombre="puno_punal"), guarda(I.metal(I.HIERRO), ancho=.030, r=.008, nombre="guarda_punal")]


def garrote(pincel=None):
    """Lo que agarra un aldeano si lo atacan."""
    return _arma("garrote", barra(_m(0, -.08), _m(0, .34), [(0, .011), (.5, .014), (.92, .022), (1, .012)]), pincel or I.madera(I.MADERA), 6, 4)
