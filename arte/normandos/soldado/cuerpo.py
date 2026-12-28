"""El soldado normando, parte por parte: medidas, formas, pliegues, nudos de malla y pesos.

Alto total 1 (punta del yelmo). El soldado mira a -Y; su derecha es -X. Los brazos y las piernas se
modelan del lado derecho y se espejan. Pose de modelado: brazos a unos 40 grados.
7k-moderno. GPL-3.0-or-later.
"""
import numpy as np
from superficies import Lamina, Tubo, campana, fbm, pchip, ruido, suave, unidad

# ---------------------------------------------------------------- articulaciones (lado derecho)
CADERA = np.array([0, .004, .492])
CINTURA = np.array([0, .006, .572])
PECHO = np.array([0, .008, .655])
CUELLO = np.array([0, .004, .782])
CABEZA = np.array([0, -.004, .822])
CORONILLA = np.array([0, -.010, 1.0])
CLAVICULA = np.array([-.032, -.006, .754])
HOMBRO = np.array([-.131, .004, .730])
CODO = HOMBRO + .158 * unidad(np.array([-.64, .05, -.77]))
MUNECA = CODO + .136 * unidad(np.array([-.50, -.20, -.84]))
DIR_MANO = unidad(np.array([-.45, -.22, -.86]))
MANO_FIN = MUNECA + .085 * DIR_MANO
MUSLO = np.array([-.056, .004, .470])
RODILLA = np.array([-.068, -.008, .254])
TOBILLO = np.array([-.072, .012, .058])
PUNTA = np.array([-.080, -.066, .018])
PUNTA_FIN = np.array([-.086, -.125, .012])


def tramo(p, a, b):
    """Posición de p proyectada sobre el segmento a-b, en 0..1 (sin recortar)."""
    d = b - a
    return ((p - a) @ d) / (d @ d)


def marco(t, ref):
    """Marco derecho (e1, e2) para un tubo que avanza en t, con e2 lo más parecido a ref."""
    t = unidad(t)
    e2 = unidad(np.asarray(ref, float) - t * np.dot(ref, t))
    return np.cross(e2, t), e2


# ---------------------------------------------------------------- pliegues
def trazos(u, v, lista):
    """Pliegues dibujados a mano: cada uno (u0, v0, u1, v1, ancho, alto), afinado en las puntas."""
    h = np.zeros(np.broadcast(u, v).shape)
    for u0, v0, u1, v1, an, al in lista:
        du, dv = (u1 - u0) * 1.7, v1 - v0
        for corr in (-1, 0, 1):
            x, y = (u + corr - u0) * 1.7, v - v0
            t = np.clip((x * du + y * dv) / (du * du + dv * dv), 0, 1)
            d = np.sqrt((x - t * du) ** 2 + (y - t * dv) ** 2)
            an_t = an * (.55 + .45 * np.sin(np.pi * np.clip(t, .02, .98)))
            h += al * np.sin(np.pi * np.clip(t * .9 + .05, 0, 1)) ** .7 * np.exp(-(d / an_t) ** 2)
    return h


def faldon(u, cuantos, semilla):
    """Tablas del faldón: lomo redondeado y valle angosto; los extremos caen en los nudos de la malla."""
    f = 2 * np.pi * (cuantos * u) + .35 * np.sin(2 * np.pi * (3 * u + semilla))
    amp = .85 + .35 * np.sin(2 * np.pi * (2 * u + semilla * .37)) * np.cos(2 * np.pi * (3 * u + semilla * .71))
    return amp * (np.abs(np.cos(f / 2)) ** .75 - .62)


Z_CINTO = (.553, .580)
Z_TAJO = .492       # hasta dónde sube la abertura del faldón
Z_RUEDO = .408      # borde del sobreveste: corto, para que la cota se vea larga por debajo
Z_COTA = .262       # borde de la cota, apenas arriba de la rodilla
T_MANGA = .47       # hasta dónde baja la manga corta de tela por el brazo; de ahí al codo, cota

_plieg_torso = []
for _s in (1, -1):
    def _m(u):
        return .5 + _s * (u - .5)
    _plieg_torso += [
        (_m(.60), .74, _m(.53), .47, .020, .0085), (_m(.66), .72, _m(.56), .45, .016, .0080),
        (_m(.71), .69, _m(.63), .46, .018, .0085), (_m(.76), .66, _m(.72), .47, .015, .0045),
        (_m(.57), .84, _m(.51), .70, .022, .0040), (_m(.82), .68, _m(.86), .46, .018, .0080),
        (_m(.90), .74, _m(.95), .48, .020, .0085), (_m(.96), .80, _m(.985), .52, .020, .0040),
        (_m(.68), .82, _m(.60), .66, .016, .0035), (_m(.80), .58, _m(.77), .44, .012, .0040),
    ]


_plieg_falda = []
for _s in (1, -1):
    _m = lambda u: .5 + _s * (u - .5)
    _plieg_falda += [(_m(.56), .36, _m(.585), .10, .014, .0050), (_m(.66), .37, _m(.64), .05, .013, .0045), (_m(.735), .36, _m(.755), .12, .015, .0055),
                     (_m(.83), .37, _m(.81), .06, .013, .0045), (_m(.91), .36, _m(.93), .10, .014, .0050)]


def _pliegues_sobreveste(u, v, p, det):
    z = p[..., 2]
    caida = suave(Z_CINTO[0] + .004, Z_RUEDO, z)
    h = .0215 * caida ** 1.05 * faldon(u, 10, .13)
    # frunces junto al cinto, arriba y abajo
    fr = np.sin(2 * np.pi * 23 * u + 2.1 * np.sin(2 * np.pi * 3 * u)) * .5 + .5
    h += .0034 * fr * campana(z - (Z_CINTO[0] - .016), .020) * (z < Z_CINTO[0])
    h += .0042 * fr * campana(z - (Z_CINTO[1] + .016), .018) * (z > Z_CINTO[1])
    if det:
        h += trazos(u, v, _plieg_torso) * suave(Z_CINTO[1], Z_CINTO[1] + .02, z)
        h += .010 * (fbm(p * [1, 1, .45], 16, 3, 5) - .5) * suave(Z_CINTO[1], Z_CINTO[1] + .03, z)
        h += .007 * (fbm(p * [1, 1, .30], 24, 3, 9) - .5) * caida
        h += trazos(u, v, _plieg_falda) * suave(Z_CINTO[0], Z_CINTO[0] - .02, z)
    # el cinto aprieta: canaleta limpia y el cuero por encima
    en_cinto = suave(Z_CINTO[0] - .0025, Z_CINTO[0], z) * suave(Z_CINTO[1] + .0025, Z_CINTO[1], z)
    return h * (1 - en_cinto) + .0035 * en_cinto


def _zv(claves_z, sup):
    return lambda z: np.interp(z, claves_z, sup.vk)


# ---------------------------------------------------------------- torso
_tz = [.408, .440, .470, .525, .553, .580, .600, .640, .680, .715, .742, .765]
sobreveste = Tubo([
    dict(c=(0, .004, .408), a=.146, f=.118, b=.113, n=2.2),
    dict(c=(0, .004, .440), a=.135, f=.109, b=.107, n=2.2),
    dict(c=(0, .004, .470), a=.124, f=.100, b=.102, n=2.2),
    dict(c=(0, .004, .525), a=.110, f=.088, b=.087, n=2.25),
    dict(c=(0, .004, .553), a=.103, f=.082, b=.078, n=2.3),
    dict(c=(0, .004, .580), a=.103, f=.083, b=.077, n=2.3),
    dict(c=(0, .004, .600), a=.113, f=.096, b=.085, n=2.35),
    dict(c=(0, .004, .640), a=.125, f=.107, b=.094, n=2.4),
    dict(c=(0, .004, .680), a=.134, f=.113, b=.102, n=2.45),
    dict(c=(0, .004, .715), a=.132, f=.107, b=.101, n=2.4),
    dict(c=(0, .004, .742), a=.108, f=.084, b=.084, n=2.3),
    dict(c=(0, .004, .765), a=.075, f=.066, b=.066, n=2.1),
], pliegues=_pliegues_sobreveste)
v_sobreveste = _zv(_tz, sobreveste)


def _pliegues_cota(u, v, p, det):
    # la malla pesa: cae en ondas más anchas y menos marcadas que la tela
    return .0125 * suave(.42, Z_COTA, p[..., 2]) * faldon(u, 10, .13) + .0040 * suave(.40, Z_COTA, p[..., 2]) * np.cos(2 * np.pi * (5 * u + .2))


_cz = [.2635, .2620, .315, .365, .410, .450]
cota_baja = Tubo([
    dict(c=(0, .004, .2635), a=.137, f=.110, b=.105, n=2.2),
    dict(c=(0, .004, .2620), a=.143, f=.116, b=.111, n=2.2),
    dict(c=(0, .004, .315), a=.139, f=.112, b=.107, n=2.2),
    dict(c=(0, .004, .365), a=.131, f=.104, b=.101, n=2.2),
    dict(c=(0, .004, .410), a=.121, f=.095, b=.093, n=2.2),
    dict(c=(0, .004, .450), a=.108, f=.086, b=.086, n=2.2),
], pliegues=_pliegues_cota)
v_cota = lambda z: np.interp(z, _cz[1:], cota_baja.vk[1:])

# manto del almófar: un cuello de malla que apoya en la tela; los hombros quedan a la vista, con el color del reino


def _pliegues_manto(u, v, p, det):
    h = .0045 * (1 - v) ** 1.5 * np.cos(2 * np.pi * (8 * u + .1 * np.sin(2 * np.pi * 3 * u)))
    if det:
        h += .005 * (fbm(p, 17, 3, 21) - .5) * (1 - v)
    return h


manto = Tubo([
    dict(c=(0, .002, .7395), a=.104, f=.097, b=.095, n=2.2, zs=.022),
    dict(c=(0, .002, .7360), a=.111, f=.104, b=.102, n=2.2, zs=.022),
    dict(c=(0, .002, .7500), a=.108, f=.100, b=.100, n=2.2, zs=.024),
    dict(c=(0, .001, .7640), a=.098, f=.090, b=.092, n=2.2, zs=.022),
    dict(c=(0, .000, .7740), a=.088, f=.081, b=.084, n=2.15, zs=.018, zb=.004),
    dict(c=(0, -.002, .784), a=.0785, f=.0735, b=.0775, n=2.1, zs=.016, zb=.012),
    dict(c=(0, -.005, .793), a=.0725, f=.069, b=.0725, n=2.0, zs=.018, zb=.022),
    dict(c=(0, -.007, .806), a=.0655, f=.064, b=.0690, n=2.0, zs=.030, zb=.044),
    dict(c=(0, -.007, .810), a=.0600, f=.060, b=.0630, n=2.0, zs=.032, zb=.048),
], pliegues=_pliegues_manto)

# ---------------------------------------------------------------- cabeza: almófar y cara en una sola pieza
Z_CARA = .8565
_hz = np.array([.797, .804, .815, .832, .858, .892, .925])
_ha = np.array([.026, .043, .0525, .0575, .0600, .0600, .054])   # medio ancho
_hf = np.array([.034, .056, .0655, .0690, .0690, .0670, .058])   # adelante
_hb = np.array([.034, .050, .0570, .0610, .0665, .0690, .062])   # atrás
_hv = np.concatenate([[0], np.cumsum(np.hypot(np.diff(_hz), np.diff(_hf)))])
_hv /= _hv[-1]


def z_cabeza(v):
    return pchip(_hv, _hz, v)


def v_cabeza(z):
    return np.interp(z, _hz, _hv)


def rasgos(x, z):
    """Relieve de la cara (hacia adelante), con x medido desde el medio."""
    ax = np.abs(x)
    h = np.zeros(np.broadcast(x, z).shape)
    puente = suave(.846, .853, z) * suave(.890, .874, z)
    h += puente * np.interp(z, [.846, .852, .862, .880], [.004, .0175, .0115, .0045]) * campana(ax, np.interp(z, [.850, .858, .880], [.0085, .0068, .0065]))
    h += .0040 * campana(ax - .0072, .0042) * campana(z - .8512, .0038)                       # aletas de la nariz
    h += .0052 * campana(z - (.8855 + .05 * ax), .0042) * suave(.046, .030, ax)              # arco de las cejas
    h -= .0085 * campana(ax - .0180, .0105) * campana(z - .8735, .0068)                       # cuencas
    h += .0050 * campana(ax - .0180, .0068) * campana(z - .8730, .0044)                       # ojos
    h += .0046 * campana(ax - .0300, .0120) * campana(z - .8600, .0075)                       # pómulos
    h -= .0036 * campana(ax - .0270, .0085) * campana(z - .8420, .0085)                       # mejilla hundida
    h += .0052 * campana(ax, .0165) * campana(z - .8390, .0085)                               # hocico
    h += .0028 * campana(ax, .0110) * (campana(z - .8398, .0022) + campana(z - .8345, .0024)) # labios
    h -= .0030 * campana(ax, .0125) * campana(z - .8372, .0010)
    h -= .0022 * campana(ax, .0120) * campana(z - .8290, .0028)
    h += .0060 * campana(ax, .0120) * campana(z - .8210, .0055)                               # mentón
    h -= .0016 * campana(ax - (.0125 + (.852 - z) * .55), .0016) * suave(.834, .840, z) * suave(.856, .850, z)
    return h


def abertura(th, z):
    """1 dentro de la abertura del almófar; th es el ángulo desde el frente."""
    dx = np.abs(th) / np.radians(np.interp(z, [.815, .835, .86, .90], [40, 50, 52, 50]))
    dz = (Z_CARA + .004 - z) / .040
    dz = np.where(dz < 0, 0, dz)
    return (dx ** 2.6 + dz ** 2.6) ** (1 / 2.6)


def _cabeza(u, v):
    u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
    z = z_cabeza(v)
    th = 2 * np.pi * (u - .5)                      # 0 adelante, positivo hacia +X
    s, c = np.sin(th), np.cos(th)
    a, f, b = pchip(_hz, _ha, z), pchip(_hz, _hf, z), pchip(_hz, _hb, z)
    r = 1 / np.sqrt((s / a) ** 2 + (c / np.where(c > 0, f, b)) ** 2)
    ab = abertura(th, z)
    m = suave(1.06, .96, ab)
    # la cara, metida respecto de la cota
    ac, fc = a - .0085, f - .0095
    rc = 1 / np.sqrt((s / ac) ** 2 + (c / np.where(c > 0, fc, b)) ** 2)
    rc = rc + rasgos(rc * s, z) * np.maximum(c, 0)
    borde = .0035 * campana(ab - 1.10, .085)       # reborde arrollado de la abertura
    r = (r + borde) * (1 - m) + rc * m
    return np.stack([r * s, -.008 - r * c, z], -1)


cabeza = Lamina(_cabeza)

# ---------------------------------------------------------------- yelmo cónico con flejes
_yz = [.8845, .8850, .9040, .9048, .930, .957, .981, .997, 1.004]


def _flejes(u, v, p, det):
    z = p[..., 2]
    arriba = suave(.9042, .9052, z)
    h = np.zeros(u.shape)
    if det:
        d = np.abs(((u * 4 + .5) % 1) - .5) / 4                     # cuatro flejes
        r = np.hypot(p[..., 0], p[..., 1] + .010)
        an = .0072
        dist = d * 2 * np.pi * r
        h += .0022 * suave(an + .0008, an - .0004, dist) * arriba * suave(1.001, .985, z)
        # remaches: en la banda y en los flejes
        for zz in (.8945,):
            uu = ((u * 20) % 1 - .5) / 20 * 2 * np.pi * r
            h += .0022 * np.sqrt(np.clip(1 - (uu ** 2 + (z - zz) ** 2) / .0026 ** 2, 0, 1))
        for zz in (.914, .930, .946, .962):
            h += .0020 * np.sqrt(np.clip(1 - (dist ** 2 + (z - zz) ** 2) / .0024 ** 2, 0, 1))
        h += .0016 * (fbm(p, 24, 3, 31) - .5) * arriba              # martillado y golpes
    return h


yelmo = Tubo([
    dict(c=(0, -.0095, .8845), a=.0600, f=.0695, b=.0690),
    dict(c=(0, -.0095, .8850), a=.0655, f=.0755, b=.0745),
    dict(c=(0, -.0095, .9040), a=.0660, f=.0760, b=.0750),
    dict(c=(0, -.0095, .9048), a=.0640, f=.0735, b=.0725),
    dict(c=(0, -.0095, .930), a=.0590, f=.0675, b=.0670),
    dict(c=(0, -.0095, .957), a=.0465, f=.0530, b=.0530),
    dict(c=(0, -.0095, .981), a=.0285, f=.0320, b=.0320),
    dict(c=(0, -.0095, .997), a=.0115, f=.0125, b=.0125),
    dict(c=(0, -.0095, 1.004), a=.0020, f=.0020, b=.0020),
], pliegues=_flejes)
v_yelmo = _zv(_yz, yelmo)


def _liso(u, v, p, det):
    if not det:
        return np.zeros(u.shape)
    z = p[..., 2]
    r = np.hypot(p[..., 0], p[..., 1] + .010)
    # arista de adelante a atrás, y remaches sólo en la banda
    lomo = np.minimum(np.abs(u - .5), np.minimum(u, 1 - u)) * 2 * np.pi * r
    h = .0030 * campana(lomo, .0045) * suave(.905, .915, z) * suave(1.012, .99, z)
    uu = ((u * 14) % 1 - .5) / 14 * 2 * np.pi * r
    h += .0024 * np.sqrt(np.clip(1 - (uu ** 2 + (z - .8945) ** 2) / .0030 ** 2, 0, 1))
    return h + .0024 * (fbm(p, 22, 3, 33) - .5) * suave(.904, .906, z)


# el segundo: de una pieza, más oscuro, con la punta echada hacia adelante
yelmo_2 = Tubo([
    dict(c=(0, -.0095, .8845), a=.0600, f=.0695, b=.0690),
    dict(c=(0, -.0095, .8850), a=.0660, f=.0760, b=.0750),
    dict(c=(0, -.0095, .9020), a=.0665, f=.0765, b=.0755),
    dict(c=(0, -.0095, .9030), a=.0648, f=.0742, b=.0738),
    dict(c=(0, -.0110, .935), a=.0605, f=.0690, b=.0700),
    dict(c=(0, -.0160, .966), a=.0480, f=.0540, b=.0590),
    dict(c=(0, -.0260, .994), a=.0300, f=.0320, b=.0400),
    dict(c=(0, -.0350, 1.012), a=.0130, f=.0135, b=.0190),
    dict(c=(0, -.0400, 1.018), a=.0020, f=.0020, b=.0020),
], pliegues=_liso)
_yz2 = [.8845, .8850, .9020, .9030, .935, .966, .994, 1.012, 1.018]


def _cruz(u, v, p, det):
    if not det:
        return np.zeros(u.shape)
    z = p[..., 2]
    r = np.hypot(p[..., 0], p[..., 1] + .010)
    d = np.abs(((u * 4) % 1) - .5) / 4 * 2 * np.pi * r
    h = .0020 * suave(.0100, .0090, d) * suave(.903, .905, z)
    for zz in (.918, .940, .960):
        h += .0024 * np.sqrt(np.clip(1 - (d ** 2 + (z - zz) ** 2) / .0030 ** 2, 0, 1))
    return h + .0022 * (fbm(p, 26, 3, 35) - .5)


# el tercero: capacete redondo de hierro, sin nasal
yelmo_3 = Tubo([
    dict(c=(0, -.0095, .8790), a=.0610, f=.0700, b=.0700),
    dict(c=(0, -.0095, .8795), a=.0690, f=.0790, b=.0780),
    dict(c=(0, -.0095, .8900), a=.0680, f=.0780, b=.0770),
    dict(c=(0, -.0095, .8935), a=.0650, f=.0745, b=.0740),
    dict(c=(0, -.0095, .925), a=.0625, f=.0715, b=.0715),
    dict(c=(0, -.0095, .950), a=.0520, f=.0595, b=.0600),
    dict(c=(0, -.0095, .968), a=.0330, f=.0375, b=.0380),
    dict(c=(0, -.0095, .9755), a=.0130, f=.0145, b=.0145),
    dict(c=(0, -.0095, .9770), a=.0020, f=.0020, b=.0020),
], pliegues=_cruz)


def _nasal(u, v):
    """Chapa del nasal, con vuelta en los bordes. v=1 arriba (se mete bajo la banda)."""
    u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
    x = (u - .5) * 2
    z = .8455 + v * .049
    an = np.interp(v, [0, .12, .55, 1], [.0065, .0100, .0082, .0105])
    y = -.0095 - np.interp(z, [.8455, .872, .8945], [.0855, .0820, .0775])
    b = np.clip((np.abs(x) - .62) / .38, 0, 1)
    return np.stack([an * np.sign(x) * np.minimum(np.abs(x) / .72, 1), y + .0052 * b ** 1.5 + .0022 * x * x, z], -1)


nasal = Lamina(_nasal)

# ---------------------------------------------------------------- brazo derecho
_ta, _tb = unidad(CODO - HOMBRO), unidad(MUNECA - CODO)
_a1, _a2 = marco(_ta, (0, 1, 0))
_b1, _b2 = marco(_tb, (0, 1, 0))
_tm = unidad(_ta + _tb)
_m1, _m2 = marco(_tm, (0, 1, 0))


def _enbrazo(t, a, f, b=None, n=2.0, dx=0.0):
    c = HOMBRO + (CODO - HOMBRO) * t + _a1 * dx
    return dict(c=c, a=a, f=f, b=b or f, n=n, e1=_a1, e2=_a2)


def _enante(t, a, f, b=None, n=2.0, marco_=None, dx=0.0):
    e1, e2 = marco_ or (_b1, _b2)
    c = CODO + (MUNECA - CODO) * t + e1 * dx
    return dict(c=c, a=a, f=f, b=b or f, n=n, e1=e1, e2=e2)


def _pliegues_manga(u, v, p, det):
    t = tramo(p, HOMBRO, CODO)
    tela = suave(T_MANGA + .015, T_MANGA + .005, t)
    h = .0030 * suave(.6, .95, t) * np.cos(2 * np.pi * (5 * u + .15 * np.sin(2 * np.pi * 2 * u))) * (1 - tela)
    h += .0034 * suave(.15, .45, t) * np.cos(2 * np.pi * (4 * u + .1)) * tela
    if det:
        h += .0050 * (fbm(p, 22, 3, 41) - .5) * (1 - tela) + .0022 * np.sin(t * 34 + 3 * np.sin(2 * np.pi * u)) * suave(.62, .85, t)
        h += .0070 * (fbm(p * [1, 1, .6], 20, 3, 43) - .5) * tela
    return h


manga = Tubo([
    # las dos primeras nacen adentro del torso: el hombro queda cerrado y cae parejo desde el cuello
    dict(c=(-.080, .004, .714), a=.036, f=.040, b=.040, e1=_a1, e2=_a2), dict(c=(-.111, .004, .721), a=.0465, f=.0490, b=.0490, e1=_a1, e2=_a2),
    _enbrazo(.27, .0525, .0545, .0540), _enbrazo(T_MANGA, .0560, .0580, .0570), _enbrazo(T_MANGA + .012, .0490, .0505, .0495), _enbrazo(.74, .0455, .0475, .0470), _enbrazo(.97, .0490, .0500, .0505),
    _enbrazo(1.06, .0510, .0520, .0525), _enbrazo(1.055, .0400, .0410, .0410),
], pliegues=_pliegues_manga)


def _pliegues_ante(u, v, p, det):
    t = tramo(p, CODO, MUNECA)
    h = .0024 * np.sin(t * 30 + 3.2 * np.sin(2 * np.pi * u + 1) + 1.5 * np.sin(6 * np.pi * u)) * suave(.75, .35, t) * suave(-.3, .1, t)
    if det:
        h += .0075 * (fbm(p, 26, 3, 51) - .5)
    return h


antebrazo = Tubo([
    _enbrazo(.72, .0330, .0340), _enante(.02, .0355, .0350, .0385, marco_=(_m1, _m2)),
    _enante(.22, .0365, .0370, .0365), _enante(.45, .0345, .0345, .0335), _enante(.72, .0285, .0290, .0285),
    _enante(.95, .0245, .0240, .0240),
], pliegues=_pliegues_ante)

# ---------------------------------------------------------------- mano derecha con guante, cerrada para empuñar
_d = DIR_MANO
_s = unidad(np.array([.12, -1, .05]) - _d * np.dot([.12, -1, .05], _d))   # hacia el pulgar
_p = np.cross(_s, _d)                                                     # hacia donde mira la palma
MANGO = MUNECA + .049 * _d + .0205 * _p                                   # centro de lo que se empuña
EJE_MANGO = _s


def _enmano(d, p, g, a, dor, pal, n=2.6, s=0.0):
    g = np.radians(g)
    e2 = -_p * np.cos(g) + _d * np.sin(g)                                 # dorso
    return dict(c=MUNECA + d * _d + p * _p + s * _s, a=a, f=pal, b=dor, n=n, e1=_s, e2=e2)


def _dedos(u, v, p, det):
    if not det:
        return np.zeros(u.shape)
    q = (p - MUNECA) @ _s
    largo = suave(.50, .56, v)
    h = np.zeros(u.shape)
    for k in (-.0135, 0, .0135):
        h -= .0058 * campana(q - k - .0005, .0022) * largo
    h += .0030 * campana(v - .54, .035) * np.abs(np.cos(np.pi * (q + .0065) / .0135))        # nudillos
    h += .0018 * campana(v - .70, .02) * largo
    h += .0030 * (fbm(p, 40, 3, 61) - .5) * suave(.6, .3, v)
    h += .0016 * np.sin(v * 95 + 2 * np.sin(2 * np.pi * u)) * suave(.40, .30, v) * suave(.10, .16, v)
    return h


mano = Tubo([
    _enmano(-.050, 0, 0, .0300, .0290, .0290, 2.0), _enmano(-.053, 0, 0, .0345, .0335, .0335, 2.0),
    _enmano(-.020, 0, 0, .0270, .0255, .0255, 2.1), _enmano(.006, 0, 0, .0240, .0190, .0200, 2.3),
    _enmano(.028, -.001, 4, .0290, .0165, .0165), _enmano(.047, 0, 16, .0305, .0150, .0130, 2.8),
    _enmano(.067, .008, 62, .0295, .0135, .0115, 2.8), _enmano(.0725, .026, 108, .0285, .0125, .0110, 2.8),
    _enmano(.0610, .0410, 168, .0270, .0120, .0100, 2.8), _enmano(.0460, .0400, 208, .0245, .0105, .0080, 2.6),
    _enmano(.0385, .0350, 224, .0150, .0040, .0040, 2.2),
], pliegues=_dedos)


def _enpulgar(d, s, p, t, r):
    t = unidad(np.array(t, float))
    tt = t[0] * _d + t[1] * _s + t[2] * _p
    e1, e2 = marco(tt, -_p + .01 * _d)
    return dict(c=MUNECA + d * _d + s * _s + p * _p, a=r, f=r, b=r, n=2.2, e1=e1, e2=e2)


pulgar = Tubo([
    _enpulgar(.008, .012, .006, (.7, .7, .1), .0125), _enpulgar(.026, .0275, .012, (.7, .6, .4), .0135),
    _enpulgar(.044, .0330, .026, (.7, -.1, .7), .0120), _enpulgar(.057, .0260, .042, (.5, -.7, .5), .0110),
    _enpulgar(.064, .0130, .050, (.3, -.9, .2), .0095), _enpulgar(.066, .0045, .0515, (.2, -1, 0), .0025),
])

# ---------------------------------------------------------------- pierna derecha
_g1, _g2 = marco((0, 0, -1), (0, 1, 0))
_pz = [.500, .440, .370, .305, .268, .248, .222, .185, .140, .100, .075]
_px = pchip([TOBILLO[2], RODILLA[2], MUSLO[2]], np.stack([TOBILLO, RODILLA, MUSLO]), _pz)


def _pliegues_pierna(u, v, p, det):
    z = p[..., 2]
    h = np.zeros(u.shape)
    if det:
        flojo = suave(.222, .250, z)
        h += .0060 * (fbm(p * [1, 1, 1.6], 22, 3, 71) - .5) * flojo
        h += .0024 * np.sin(z * 210 + 2.5 * np.sin(2 * np.pi * u)) * campana(z - .236, .020)
        # vendas: vueltas en espiral, cada una montada sobre la anterior
        vuelta = ((z - .06) / .0165 + u) % 1
        h += .0036 * (vuelta - .5) * suave(.224, .218, z)
        h += .0022 * campana(z - .2225, .004)
    return h


pierna = Tubo([
    dict(c=(*_px[0][:2], .500), a=.060, f=.060, b=.064), dict(c=(*_px[1][:2], .440), a=.0610, f=.0620, b=.0640),
    dict(c=(*_px[2][:2], .370), a=.0555, f=.0580, b=.0570), dict(c=(*_px[3][:2], .305), a=.0480, f=.0510, b=.0480),
    dict(c=(*_px[4][:2], .268), a=.0445, f=.0495, b=.0430), dict(c=(*_px[5][:2], .248), a=.0430, f=.0480, b=.0425),
    dict(c=(*_px[6][:2], .222), a=.0415, f=.0425, b=.0460), dict(c=(*_px[7][:2], .185), a=.0445, f=.0410, b=.0535),
    dict(c=(*_px[8][:2], .140), a=.0390, f=.0365, b=.0460), dict(c=(*_px[9][:2], .100), a=.0325, f=.0320, b=.0360),
    dict(c=(*_px[10][:2], .075), a=.0300, f=.0300, b=.0320),
], e1=_g1, e2=_g2, pliegues=_pliegues_pierna)
v_pierna = lambda z: np.interp(-np.asarray(z), -np.array(_pz), pierna.vk)

# ---------------------------------------------------------------- bota derecha
_ab = np.radians(7)                                                       # punta abierta
_ade = np.array([-np.sin(_ab), -np.cos(_ab), 0])
_lat = np.cross((0, 0, 1), _ade)                                          # +Z x adelante


def _enbota(ade, z, g, a, f, b, n=2.1):
    g = np.radians(g)
    t = np.array([0, 0, -1.0]) * np.cos(g) + _ade * np.sin(g)
    e2 = -_ade * np.cos(g) + np.array([0, 0, -1.0]) * np.sin(g)
    return dict(c=TOBILLO * [1, 1, 0] + _ade * ade + np.array([0, 0, z]), a=a, f=f, b=b, n=n, e1=np.cross(e2, t), e2=e2)


def _pliegues_bota(u, v, p, det):
    if not det:
        return np.zeros(u.shape)
    h = .0030 * np.sin(p[..., 2] * 190 + 2 * np.sin(2 * np.pi * u)) * campana(p[..., 2] - .070, .018)
    h += .0040 * (fbm(p, 30, 3, 81) - .5)
    h += .0030 * suave(.0135, .0125, p[..., 2])                            # canto de la suela
    return h


class _Bota(Tubo):
    def base(self, u, v):
        p = super().base(u, v)
        p[..., 2] = np.maximum(p[..., 2], .0) + .0
        return p


bota = _Bota([
    _enbota(.006, .1230, 0, .0370, .0370, .0410), _enbota(.006, .1260, 0, .0430, .0425, .0490),
    _enbota(.004, .1050, 0, .0405, .0400, .0450), _enbota(.001, .0800, 6, .0350, .0360, .0385),
    _enbota(.002, .0560, 22, .0335, .0380, .0400), _enbota(.012, .0390, 50, .0330, .0370, .0560, 2.2),
    _enbota(.036, .0280, 78, .0340, .0330, .0320, 2.4), _enbota(.070, .0230, 90, .0385, .0265, .0240, 2.6),
    _enbota(.100, .0180, 92, .0365, .0190, .0190, 2.6), _enbota(.126, .0150, 94, .0250, .0135, .0150, 2.4),
    _enbota(.134, .0125, 95, .0040, .0030, .0040, 2.2),
], pliegues=_pliegues_bota)

# ---------------------------------------------------------------- utilería: en ejes propios, cada una en su hueso
ORIGEN = {
    "escudo": np.array([.62, 0, .50]), "espada": np.array([-.62, 0, .30]), "ballesta": np.array([-.95, 0, .45]),
}
ALTO_ESCUDO, ARCO_ESCUDO = .600, .170
_NVE = 400


def medio_ancho_escudo(v):
    """v = 0 en la punta de abajo, 1 en lo alto."""
    y = (1 - np.asarray(v, float)) * ALTO_ESCUDO
    w = np.where(y < ARCO_ESCUDO, np.sqrt(np.clip(ARCO_ESCUDO ** 2 - (ARCO_ESCUDO - y) ** 2, 0, None)),
                 ARCO_ESCUDO * (1 - np.clip((y - ARCO_ESCUDO) / (ALTO_ESCUDO - ARCO_ESCUDO), 0, 1) ** 1.65))
    return np.maximum(w, .0015)


ZC_ESCUDO = .36         # altura del agarre medida desde la punta


def _comba(x, z):
    """Cuánto se va hacia atrás el escudo: curvo de lado a lado y apenas a lo largo."""
    return x * x / .46 + (z - ZC_ESCUDO) ** 2 * .22


def _escudo(cara):
    def fn(u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        x = (u - .5) * 2 * medio_ancho_escudo(v)
        z = v * ALTO_ESCUDO
        y = _comba(x, z)
        if cara == "atras":
            x, y = -x, y + .014
        o = ORIGEN["escudo"]
        return np.stack([o[0] + x, o[1] - .030 + y, o[2] - ZC_ESCUDO + z], -1)
    return fn


def distancia_borde_escudo(x, z):
    """Distancia al contorno (z desde la punta), para el ribete."""
    ve = 1 - np.linspace(0, 1, _NVE) ** 2            # más puntos arriba, donde el arco es casi horizontal
    cz = ve * ALTO_ESCUDO
    cw = medio_ancho_escudo(ve)
    x, z = np.broadcast_arrays(np.abs(x), z)
    pts = np.stack([x.ravel(), z.ravel()], -1)
    r = np.empty(len(pts))
    for i in range(0, len(pts), 20000):
        q = pts[i:i + 20000]
        r[i:i + 20000] = np.sqrt(((q[:, None, 0] - cw[None]) ** 2 + (q[:, None, 1] - cz[None]) ** 2).min(1))
    return r.reshape(x.shape)


def _relieve_escudo(u, v, p, det):
    if not det:
        return np.zeros(u.shape)
    o = ORIGEN["escudo"]
    x, z = p[..., 0] - o[0], p[..., 2] - o[2] + ZC_ESCUDO
    d = distancia_borde_escudo(x, z)
    h = .0040 * suave(.0150, .0125, d)                                       # ribete
    h += .0010 * (fbm(p, 20, 4, 91) - .5) * suave(.012, .018, d)
    return h


escudo_frente = Lamina(_escudo("frente"), _relieve_escudo)
escudo_atras = Lamina(_escudo("atras"))


def _canto(u, v):
    """Canto del escudo: u recorre el contorno (de lo alto por la derecha del que mira, la punta y vuelta)."""
    u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
    lado = np.where(u < .5, 1, -1)
    t = np.where(u < .5, u * 2, 2 - u * 2)                                   # 0 arriba, 1 punta
    vv = 1 - pchip([0, .1, .24, 1], [0, .06, ARCO_ESCUDO / ALTO_ESCUDO, 1], t)
    x = lado * medio_ancho_escudo(vv) * np.where(t < 1e-6, 0, 1)
    z = vv * ALTO_ESCUDO
    y = _comba(x, z) + v * .014
    o = ORIGEN["escudo"]
    return np.stack([o[0] + x, o[1] - .030 + y, o[2] - ZC_ESCUDO + z], -1)


escudo_canto = Lamina(_canto)


def _barra(o, z0, claves, n, eje="z"):
    """Tubo recto sobre un eje: claves (posición, medio ancho en x, medio espesor en y[, corrimiento y])."""
    r = []
    for k in claves:
        dy = k[3] if len(k) > 3 else 0
        if eje == "z":
            r.append(dict(c=o + np.array([0, dy, z0 + k[0]]), a=k[1], f=k[2], n=n))
        else:                                                                # a lo largo de -Y
            r.append(dict(c=o + np.array([0, -k[0], dy]), a=k[1], f=k[2], n=n, e1=(1, 0, 0), e2=(0, 0, -1)))
    return Tubo(r)


def _canal(u, v, p, det):
    """Acanaladura de la hoja."""
    x = p[..., 0] - ORIGEN["espada"][0]
    z = p[..., 2] - ORIGEN["espada"][2]
    if not det:
        return np.zeros(u.shape)
    return -.0026 * suave(.0085, .0060, np.abs(x)) * suave(.40, .33, z)


_oe = ORIGEN["espada"]
hoja = _barra(_oe, 0, [(.034, .0250, .0070), (.20, .0235, .0064), (.36, .0205, .0056), (.452, .0155, .0044), (.488, .0010, .0010)], 1.25)
hoja.pliegues = _canal
guarda = Tubo([dict(c=_oe + np.array([x, 0, .028 + .10 * x * x / .06 * .5]), a=h, f=e, n=3.0, e1=(0, 0, -1), e2=(0, 1, 0))
               for x, h, e in ((-.074, .003, .004), (-.070, .0095, .0085), (-.022, .0080, .0095), (.022, .0080, .0095), (.070, .0095, .0085), (.074, .003, .004))])
empunadura = _barra(_oe, 0, [(-.036, .0085, .0080), (0, .0098, .0088), (.026, .0088, .0080)], 2.2)
pomo = _barra(_oe, 0, [(-.0700, .004, .003), (-.0670, .0165, .0085), (-.0520, .0230, .0115), (-.0400, .0165, .0095), (-.036, .007, .006)], 2.2)

# vaina: cuelga del costado izquierdo, inclinada hacia atrás
VAINA = np.array([.121, -.030, .540])
_vt = unidad(np.array([.10, .50, -.80]))
_v1, _v2 = marco(_vt, (1, 0, 0))


def _envaina(t, a, f, n=2.6):
    return dict(c=VAINA + _vt * t, a=a, f=f, n=n, e1=_v1, e2=_v2)


vaina = Tubo([_envaina(-.004, .010, .005), _envaina(-.002, .0220, .0105), _envaina(.022, .0220, .0105), _envaina(.024, .0200, .0090),
              _envaina(.33, .0165, .0080), _envaina(.40, .0165, .0085), _envaina(.445, .0110, .0070), _envaina(.452, .0030, .0030)])
vaina_mango = Tubo([_envaina(-.092, .003, .003), _envaina(-.088, .0190, .0105), _envaina(-.072, .0190, .0105), _envaina(-.066, .0088, .0080),
                    _envaina(-.022, .0095, .0085), _envaina(-.020, .0095, .0085)], )
vaina_guarda = Tubo([dict(c=VAINA + _vt * -.012 + _v1 * x, a=h, f=e, n=3.0, e1=_vt * -1, e2=_v2 * 1.0)
                     for x, h, e in ((-.060, .003, .004), (-.056, .0080, .0072), (.056, .0080, .0072), (.060, .003, .004))])

# ballesta: el tablero va hacia -Y y se empuña cerca del origen
_ob = ORIGEN["ballesta"]
tablero = _barra(_ob, 0, [(-.150, .006, .010, -.012), (-.146, .0125, .0220, -.012), (-.06, .0125, .0165, -.004), (.02, .0130, .0150, 0),
                          (.16, .0125, .0140, .002), (.196, .0110, .0120, .002), (.200, .004, .005, .002)], 3.0, eje="y")
_arco = []
for _x in np.linspace(-1, 1, 9):
    _y = .182 - .075 * _x * _x - .012 * (abs(_x) > .9)
    _t = unidad(np.array([1, .150 * _x / .172, 0]))
    _e2 = np.array([0, 0, -1.0])
    _arco.append(dict(c=_ob + np.array([.172 * _x, -_y, .006]), a=.0092 - .0042 * abs(_x), f=.0085 - .0035 * abs(_x), n=2.5,
                      e1=np.cross(_e2, _t), e2=_e2))
arco = Tubo(_arco)
cuerda = Tubo([dict(c=_ob + np.array([x, y, .013]), a=.0022, f=.0022, e1=np.cross((0, 0, -1), t), e2=(0, 0, -1))
               for x, y, t in ((-.170, -.108, (1, .4, 0)), (-.002, -.036, (1, .3, 0)), (.002, -.036, (1, -.3, 0)), (.170, -.108, (1, -.4, 0)))])
estribo = Tubo([dict(c=_ob + np.array([.024 * np.sin(a), -.196 - .026 * (1 - np.cos(a)) , .002]), a=.0034, f=.0034, n=2,
                     e1=np.cross((0, 0, -1), (np.cos(a), -np.sin(a), 0)), e2=(0, 0, -1)) for a in np.linspace(-np.pi * .98, np.pi * .98, 9)])

# bolsa de cuero al cinto, atrás a la derecha
_bo = np.array([-.106, .040, .508])
_bn = unidad(np.array([-.80, .60, 0]))
_be1 = np.cross(_bn, (0, 0, 1.0))
bolsa = Tubo([dict(c=_bo + np.array([0, 0, z]), a=a, f=f, b=.010, n=3.0, e1=-_be1, e2=-_bn) for z, a, f in
              ((-.032, .006, .004), (-.030, .0230, .0160), (-.012, .0265, .0215), (.012, .0240, .0170), (.030, .0215, .0100), (.032, .012, .004))])
