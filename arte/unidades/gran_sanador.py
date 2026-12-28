"""El Gran Sanador, el dios de los persas: un gigante de torso desnudo que sale de su nube de la cintura para arriba, con dos alas grandes de plumas, la barba negra enrulada
en hileras como en los relieves de Persépolis, la mitra de oro con su rubí, y los brazales del color del reino. Cura con las manos abiertas. Su dibujo de 1997 y su lámina mandan.
La musculatura se esculpe en gran_sanador_cuerpo.py; su material es gran_sanador.gdshaderinc, y su nube, su luz y su poder, gran_sanador3d.gd.
arte/unidades/construir.sh gran_sanador (usa la base humana de arte/personas). GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np

import cuerpo_sabio
import gran_sanador_cuerpo as GC
import taller_sabios as S
from taller_sabios import fractal, mezcla, paso_suave, ruido, unidad
import base

A = np.array
S.LADO = 1024 if S.BORRADOR else 2048
_achicar_niveles = S._achicar_niveles


def _con_aire(partes, laminas):
    """De lejos, las mitades espejadas no se dejan achicar del todo y se pasaba por cien: se le pide de menos."""
    antes, S.TOPES = S.TOPES, (*S.TOPES[:2], S.TOPES[2] - 170)
    _achicar_niveles(partes, laminas)
    S.TOPES = antes


S._achicar_niveles = _con_aire
S.TRES = S.TRES.replace("sabios_tropa", "gran_sanador_tropa")


def _sin_tapa(V, T):
    """La tapa del medio de lo que va espejado. Al achicarla queda algún triángulo suyo apenas corrido, que se vería como un rombo negro en el medio de la barba: esos también."""
    V = V.copy()
    V[np.abs(V[:, 0]) < .0022, 0] = 0
    q = V[T]
    n = unidad(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]))
    m = S.M.quedan(dict(V=V, T=T), ~((q[:, :, 0].max(1) < 1e-6) | ((q[:, :, 0].max(1) < .06) & (n[:, 0] < -.80) & (q[:, :, 2].min(1) < Z0 - .05))))
    return m["V"], m["T"]


S._sin_tapa = _sin_tapa
_al_medio = lambda V: np.where(np.abs(V[:, 0]) < .012, 1.0, .25)      # al achicar, el canto por donde se unen las dos mitades queda como está
FICHA = dict(next(q for q in base.leer("persa") if q["nombre"] == "persa_adulto"))
FICHA |= dict(nombre="gran_sanador", musculo=1.0, peso=.46, edad=.64, proporciones=1.0, tez="#a9836f", curtido=.1, iris="#35b3ad", ojo_blanco=(.92, .90, .88), pelo_color="#15151a", canas=.15,
              cejas_forma=dict(grosor=1.9, arco=.9, interno=.0), sombra_barba=dict(completa=.98, bigote=.98), gesto=dict(cejas_abajo=.55), mirada=(0, 0), asimetria=.2)
FICHA.pop("adornos", None)
c = cuerpo_sabio.Cuerpo(FICHA, alto=3.9, sube=-2.42, ancho=1.36, brazo=1.44, cabeza=1.14, marca=2.0)
c.sin_piernas = True
c.V = GC.afinar(c.V)
H = c.HUESOS
_arbol = S._arbol([(c.V, c.T)])


def donde(h, f):
    """El punto a esa parte del tramo que va de ese hueso al siguiente."""
    sig = {"brazo": "antebrazo", "antebrazo": "mano"}[h[:-2]] + h[-2:]
    a, b = A(H[h][0]), A(H[sig][0])
    return a + (b - a) * f, unidad(b - a)


def perfil(z, y0=None):
    """Lo de más adelante de la cara a esa altura (y), en el medio."""
    from mathutils import Vector
    q = _arbol.ray_cast(Vector((0, -2, z)), Vector((0, 1, 0)))
    return q[0][1]


OJO = c.ojos[0].mean(0)[2]                        # la altura de los ojos
CARA = OJO - A(H["cabeza"][0])[2]
_v = c.V[np.unique(c.T[c.region == 0])]
CRANEO = A([0, (_v[_v[:, 2] > OJO][:, 1].min() + _v[_v[:, 2] > OJO][:, 1].max()) / 2, OJO])
ANCHO_CABEZA = (_v[(_v[:, 2] > OJO + .06)][:, 0]).max()
FONDO = np.ptp(_v[_v[:, 2] > OJO + .02][:, 1]) / 2
CORONA = _v[:, 2].max()
ALTO_CARA = CORONA - _v[:, 2].min()
MENTON = OJO - (CORONA - OJO) * .98
print("  cabeza:", dict(ojo=round(float(OJO), 3), corona=round(float(CORONA), 3), menton=round(float(MENTON), 3), ancho=round(float(ANCHO_CABEZA), 3), fondo=round(float(FONDO), 3), craneo=CRANEO.round(3).tolist()), flush=True)
U = CORONA - OJO                                  # la unidad de la cabeza: de los ojos a la coronilla


OJOS = c.ojos[0][c.ojos[0][:, 0] > 0].mean(0)


def _sobre_cara(x, z):
    from mathutils import Vector
    return _arbol.ray_cast(Vector((x, -2, z)), Vector((0, 1, 0)))[0][1]


# ---------------------------------------------------------------- la cabeza: mitra, barba, pelo
def _elipse(z, k=1.0, n=26, atras=0.0):
    a = np.linspace(0, 2 * math.pi, n + 1)
    return [A([math.sin(q) * ANCHO_CABEZA * k, CRANEO[1] + atras - math.cos(q) * FONDO * k, z + .05 * U * math.cos(q)]) for q in a]


Z0, ALTA = OJO + .42 * U, 1.55 * U                # dónde calza y cuánto mide


def _mitra_k(z):
    return 1.10 - .16 * np.clip((z - Z0) / ALTA, 0, 1)


GAJOS = 12                                        # rombos en la vuelta


def _en_mitra(P):
    q = (P[..., 2] - Z0) / ALTA
    k = _mitra_k(P[..., 2])
    y = P[..., 1] - CRANEO[1] - .02 * np.clip(q, 0, 1)
    r = np.sqrt((P[..., 0] / (ANCHO_CABEZA * k)) ** 2 + (y / (FONDO * k)) ** 2)
    return q, np.arctan2(P[..., 0] / ANCHO_CABEZA, -y / FONDO), (r - 1) * min(ANCHO_CABEZA, FONDO) * k


def mitra():
    """Como en la lámina: puntas de diamante entre cintas trenzadas, una banda de rosetas abajo y perlas en los bordes."""
    paso = .0046
    a = S.Arcilla((-paso, CRANEO[1] - FONDO * 1.5, Z0 - .12), (ANCHO_CABEZA * 1.4, CRANEO[1] + FONDO * 1.6, Z0 + ALTA + .08), paso)

    def f(P):
        q, an, lado = _en_mitra(P)
        u, w = an / (2 * math.pi) * GAJOS, (q - .30) / .54 * 2.0
        d1, d2 = np.mod(u + w * .5 + .5, 1) - .5, np.mod(u - w * .5 + .5, 1) - .5      # dos juegos de cintas cruzadas
        entre_ = np.minimum(np.abs(d1), np.abs(d2))
        cuerpo_ = (q > .30) & (q < .84)
        punta = np.clip(entre_ - .085, 0, .42) * .100
        cinta_ = np.sqrt(np.clip(1 - (entre_ / .070) ** 2, 0, 1)) * .013
        nudo = np.clip(1 - (d1 ** 2 + d2 ** 2) / .125 ** 2, 0, 1) ** .5 * .020
        lado = lado - np.where(cuerpo_, np.maximum(np.maximum(punta, cinta_), nudo), 0)
        # la banda de abajo: rosetas de doce pétalos
        a1, b1 = np.mod(an / (2 * math.pi) * 14, 1) - .5, (q - .165) / .15
        r = np.sqrt(a1 * a1 + b1 * b1)
        pet = np.abs(np.cos(np.arctan2(b1, a1) * 6)) ** .5
        lado = lado - np.where((q > .08) & (q < .25), .012 * np.clip(1 - np.abs(r - .28) / .17, 0, 1) ** .5 * pet * (r < .46) + .017 * np.clip(1 - (r / .11) ** 2, 0, 1) ** .5, 0)
        return np.maximum(lado, np.maximum(P[..., 2] - Z0 - ALTA + .012, Z0 - P[..., 2] + .05 * U * -np.cos(an)))
    a.pone(f, a.o, a.o + a.n * a.paso)
    for z, r in ((Z0 + .012, .019), (Z0 + .27 * ALTA, .0095), (Z0 + .86 * ALTA, .0095), (Z0 + ALTA - .012, .017)):
        p = _elipse(z, _mitra_k(z) * 1.01)
        a.curva(p, [r] * len(p), .004, tramos=len(p) - 1)
    for z, r, n in ((Z0 + .045, .0105, 44), (Z0 + ALTA - .040, .0105, 40)):      # las perlas
        for p in _elipse(z, _mitra_k(z) * 1.045, n)[:-1]:
            if p[0] > -.015:
                a.bola(p, r, .002)
    # la tapa: ocho hojas que abrazan el rubí
    z = Z0 + ALTA - .006
    for i in range(12):
        g = 2 * math.pi * (i + .5) / 12
        d = A([math.sin(g), -math.cos(g), 0])
        if d[0] > -.05:
            m = A([0, CRANEO[1] + .02, z])
            a.curva([m + d * .125, m + d * .100 + (0, 0, .014), m + d * .072 + (0, 0, .030)], [.021, .017, .006], .004)
    a.aro((0, CRANEO[1] + .02, z), (0, 0, 1), .080, .011, .004)
    return a


def rubi():
    z = Z0 + ALTA
    a = S.Arcilla((-.12, CRANEO[1] - .12, z - .08), (.12, CRANEO[1] + .14, z + .10), .0055)
    return a.bola((0, CRANEO[1] + .02, z - .002), (.076, .076, .062))


def frente_mitra():                               # el rubí de adelante, engarzado
    y = CRANEO[1] - FONDO * _mitra_k(Z0 + .5 * ALTA) - .022
    a = S.Arcilla((-.09, y - .06, Z0 + .3 * ALTA), (.09, y + .10, Z0 + .84 * ALTA), .0042)
    return a.bola((0, y, Z0 + .57 * ALTA), (.040, .026, .054))


def engarce():
    y = CRANEO[1] - FONDO * _mitra_k(Z0 + .5 * ALTA) - .020
    z = Z0 + .57 * ALTA
    a = S.Arcilla((-.0042, y - .06, z - .11), (.10, y + .08, z + .11), .0042)
    p = [A([math.sin(g) * .047, y + .008, z + math.cos(g) * .061]) for g in np.linspace(0, 2 * math.pi, 29)]
    a.curva(p, [.0095] * 29, tramos=28)
    for q in p[:-1:2]:
        if q[0] > -.01:
            a.bola(q * [1.22, 1, 1] + [0, .004, (q[2] - z) * .18], .0088, .002)
    return a


def piedras():
    """Turquesas en el cruce de las cintas, una sí y otra no, y en el medio de las rosetas."""
    a = S.Arcilla((-.0040, CRANEO[1] - FONDO * 1.5, Z0), (ANCHO_CABEZA * 1.4, CRANEO[1] + FONDO * 1.6, Z0 + ALTA), .0040)
    z = Z0 + .165 * ALTA
    k = _mitra_k(z)
    for i in range(14):
        g = 2 * math.pi * (i + .5) / 14
        p = A([math.sin(g) * ANCHO_CABEZA * k, CRANEO[1] - math.cos(g) * FONDO * k, z]) + A([math.sin(g), -math.cos(g), 0]) * .012
        if p[0] > -.02:
            a.bola(p, (.0135, .0135, .0135))
    return a


def barba():
    a = S.Arcilla((-.0046, CRANEO[1] - FONDO - .20, MENTON - .52), (ANCHO_CABEZA * 1.55, CRANEO[1] + FONDO * .9, OJO + .02), .0046)
    n = 15
    for i in range(n):
        q = i / (n - 1)
        ang = math.radians(4 + 100 * q)
        d = A([math.sin(ang), -math.cos(ang), 0])
        zj = MENTON + .10 * U + (OJO - .22 * U - MENTON) * paso_suave(.25, 1.0, q)                # la mandíbula, que sube hasta la oreja
        p0 = CRANEO * [1, 1, 0] + d * [ANCHO_CABEZA * .92, FONDO * .98, 0] + [0, 0, zj]
        baja = .47 * (1 - .50 * q ** 1.6)
        p1 = p0 + d * .030 + [0, -.025, -baja * .45]
        p2 = p0 * [.98, 1, 1] + d * .015 + [0, -.045 * (1 - q), -baja]
        a.curva([p0 + (0, 0, .03), p0 + d * .022 + (0, 0, -.03), p1, p2], [.030, .044, .048, .036], .035)
    y = perfil(MENTON + .12 * U)
    a.bola((0, y + .03, MENTON + .02 * U), (.085, .070, .10), .04)
    a.curva([(0, perfil(OJO - .60 * U) - .006, OJO - .60 * U), (.055, perfil(OJO - .62 * U) + .004, OJO - .64 * U), (.115, perfil(OJO - .62 * U) + .050, OJO - .78 * U), (.150, perfil(OJO - .62 * U) + .085, OJO - 1.00 * U)], [.017, .026, .025, .012], .012)      # el bigote

    def corte(P):                                 # abajo, cortada derecha, como las de los reyes
        return (MENTON - .37 + .02 * np.cos(P[..., 0] * 9)) - P[..., 2]
    c0 = a.F
    ej = [np.arange(a.n[k]) * a.paso + a.o[k] for k in range(3)]
    P = np.stack(np.meshgrid(*ej, indexing="ij"), -1)
    a.F = np.maximum(c0, corte(P)).astype(np.float32)
    # la boca queda libre
    a.bola((0, perfil(OJO - .76 * U) - .02, OJO - .775 * U), (.066, .130, .030), .012, saca=True)
    a.relieve(lambda Q: _rulos(Q)[0] * .026 * paso_suave(MENTON - .375, MENTON - .31, Q[..., 2]), .034)
    return a


CEJA = A([(.010, .034), (OJOS[0] - .022, .046), (OJOS[0] + .012, .055), (OJOS[0] + .045, .046), (OJOS[0] + .068, .026)]) + [0, OJO]


def cejas(P):
    """Pobladas, pelo por pelo, cada uno para su lado: paradas junto a la nariz y acostadas hacia la sien. De 0 a 1, cuánto pelo hay en cada punto de la piel."""
    eje = S.suave(np.insert(CEJA, 1, 0, axis=1), 40)[:, [0, 2]]
    Q = np.stack([np.abs(P[:, 0]), P[:, 2]], 1)
    hay = np.zeros(len(P))
    i = np.nonzero((Q[:, 0] < .16) & (np.abs(Q[:, 1] - OJO - .04) < .06) & (P[:, 1] < CRANEO[1]))[0]
    d2 = ((Q[i, None] - eje[None]) ** 2).sum(2)
    t = d2.argmin(1) / 40
    v = np.sqrt(d2.min(1))
    g = np.radians(np.interp(t, (0, .25, .6, 1), (62, 34, 12, -28)))
    c_, s_ = np.cos(g), np.sin(g)
    a, b = Q[i, 0] * c_ + Q[i, 1] * s_, -Q[i, 0] * s_ + Q[i, 1] * c_
    pelos = ruido(np.stack([a * 26, b * 300, t * 2], 1), 1.0, 31) * .7 + ruido(np.stack([a * 40, b * 520, t * 2], 1), 1.0, 32) * .5
    ancho = np.interp(t, (0, .15, .5, .8, 1), (.0085, .0130, .0125, .0090, .0030))
    hay[i] = paso_suave(-.25, .30, 1.15 * (1 - v / ancho) + .85 * pelos) * paso_suave(1.9, 1.2, v / ancho)
    return hay


def _rulos(P):
    """La barba de los relieves: hileras de rulos en espiral y, entre medio, mechones ondulados. (alto 0 a 1, cuánto es rulo)"""
    an = np.arctan2(P[..., 0], -(P[..., 1] - CRANEO[1] - .05))
    z = (MENTON + .10 - P[..., 2]) / .52
    s = an / math.pi * 11
    # filas: 0 a 0,42 rulos chicos en la mejilla; después, mechones largos con tres filas de rulos
    rulo = np.clip(paso_suave(.16, .12, z) + paso_suave(.055, .035, np.abs(z - .40)) + paso_suave(.055, .035, np.abs(z - .66)) + paso_suave(.86, .90, z), 0, 1)
    paso = .125
    fila = np.floor(z / paso)
    u, v = np.mod(s + .5 * np.mod(fila, 2), 1) - .5, np.mod(z / paso, 1) - .5
    r = np.sqrt(u * u + v * v)
    esp = .5 + .5 * np.cos(np.arctan2(v, u) * 1 + r * 21)
    a = np.clip(1 - (r / .56) ** 2, 0, 1) ** .5 * (.55 + .45 * esp)
    onda = np.abs(np.sin((s + .10 * np.sin(z * 60)) * math.pi)) ** .6 * (.7 + .3 * np.sin(z * 60 + .8))
    return a * rulo + onda * .85 * (1 - rulo), rulo


def melena():
    """El pelo que baja de la mitra a la nuca."""
    a = S.Arcilla((-.0065, CRANEO[1] - .06, MENTON - .12), (ANCHO_CABEZA * 1.5, CRANEO[1] + FONDO * 1.75, Z0 + .10), .0065)
    n = 9
    for i in range(n):
        ang = math.radians(82 + 98 * i / (n - 1))
        d = A([math.sin(ang), -math.cos(ang), 0])
        p = CRANEO * [1, 1, 0] + d * [ANCHO_CABEZA * .98, FONDO * .98, 0]
        a.curva([p * [.97, .97, 1] + (0, 0, Z0 - .02), p + d * .030 + (0, 0, OJO - .10), p + d * .070 + (0, 0, OJO - .75 * U), p + d * .055 + (0, 0, MENTON - .02)], [.030, .040, .052, .040], .035)
    a.relieve(lambda Q: _rulos(Q + [0, 0, .06])[0] * .018, .03)
    return a


# ---------------------------------------------------------------- lo que lleva puesto
def radio(h, f, k=1.0):
    p, u = donde(h, f)
    P, _ = cuerpo_sabio.anillo(None, _arbol, p, u, 24, .5)
    return float(np.median(np.linalg.norm(P - p, axis=1))) * k


B0, B1 = .30, .90


def _en_brazal(P):
    p0, u = donde("antebrazo_i", B0)
    p1, _ = donde("antebrazo_i", B1)
    x = unidad(np.cross(u, [0, 0, 1.0]))
    d = P - p0
    return (d @ u) / np.linalg.norm(p1 - p0), np.arctan2(d @ np.cross(u, x), d @ x)


def _grabado(q, an):
    """El dibujo del brazal: arriba y abajo una trenza, y en el medio rosetas de Persépolis entre palmetas. De 0 a 1, lo que sale."""
    a, b = np.mod(an / (2 * math.pi) * 7, 1) - .5, (q - .5) / .46
    r, t = np.sqrt(a * a + b * b), np.arctan2(b, a)
    ros = paso_suave(.36, .33, np.abs(r - .0) ) * paso_suave(.10, .14, r) * paso_suave(.25, .55, np.abs(np.cos(t * 6)))
    ros = np.maximum(ros, np.maximum(paso_suave(.10, .075, r), paso_suave(.030, .016, np.abs(r - .405))))
    a2, b2 = np.mod(an / (2 * math.pi) * 7 + .5, 1) - .5, np.abs(q - .5) / .46
    r2, t2 = np.sqrt(a2 * a2 + (b2 - .02) ** 2), np.arctan2(a2, b2 + .001)
    pal = paso_suave(.44, .40, r2) * paso_suave(.10, .14, r2) * paso_suave(.2, .6, np.abs(np.cos(t2 * 4.5))) * (np.abs(t2) < 1.2) * (np.abs(a2) < .24 - .05 * b2)
    medio = np.maximum(ros, pal * (r > .45)) * paso_suave(.215, .235, q) * paso_suave(.785, .765, q)
    z = np.where(q < .5, q - .155, q - .845) / .040
    s = np.sin(an * 14)
    tren = np.maximum(paso_suave(.42, .2, np.abs(z - s)), paso_suave(.42, .2, np.abs(z + s))) * (np.abs(z) < 1.5)
    return np.clip(np.maximum(medio, tren), 0, 1)


def brazal(tono):
    p0, u = donde("antebrazo_i", B0)
    p1, _ = donde("antebrazo_i", B1)
    r0, r1 = radio("antebrazo_i", B0, 1.10) + .014, radio("antebrazo_i", .88, 1.10) + .016
    a = S.Arcilla(np.minimum(p0, p1) - .26, np.maximum(p0, p1) + .26, .0046)
    if tono == "esmalte":
        a.curva([p0, p0 * .5 + p1 * .5, p1], [r0, (r0 + r1) * .485, r1], tramos=8)
        a.relieve(lambda Q: .0085 * _grabado(*_en_brazal(Q)), .02)
        d = (np.stack(np.meshgrid(*[np.arange(a.n[k]) * a.paso + a.o[k] for k in range(3)], indexing="ij"), -1))
        a.F = np.maximum(a.F, np.maximum((d - p1) @ u, (p0 - d) @ u)).astype(np.float32)
    else:
        for f, r, g in ((0, r0 * 1.02, .024), (.065, r0 * 1.03, .011), (.935, r1 * 1.02, .011), (1, r1 * 1.02, .026)):
            a.aro(p0 + (p1 - p0) * f, u, r, g, .003)
        x = unidad(np.cross(u, [0, 0, 1.0]))
        y = np.cross(u, x)
        for f, r, n in ((.032, r0 * 1.09, 34), (.968, r1 * 1.09, 30)):      # perlas entre los dos aros
            for i in range(n):
                g = 2 * math.pi * i / n
                a.bola(p0 + (p1 - p0) * f + (x * math.cos(g) + y * math.sin(g)) * r, .0100, .002)
    return a


CINTURA_Z = -.13


def _cintura(z, margen, n=28):
    P, D = cuerpo_sabio.anillo(None, _arbol, (0, .02, z), (0, 0, 1), n, 1.0)
    r = np.linalg.norm(P - [0, .02, z], axis=1)
    r = np.where(r < .05, np.median(r), r)
    for _ in range(3):
        r = (np.roll(r, 1) + 2 * r + np.roll(r, -1)) / 4
    return A([0, .02, z]) + D * (r + margen)[:, None]


PLIEGUES = ((.000, .034, .016), (-.045, .040, .026), (-.095, .042, .031), (-.148, .042, .034), (-.200, .038, .034))


def faja():
    """Cuatro vueltas de tela torcida, el nudo con su hebilla de oro aparte."""
    a = S.Arcilla((-.62, -.62, -.36), (.62, .62, .14), .0062)
    for i, (z, g, m) in enumerate(PLIEGUES):
        p = _cintura(z, m)
        t = np.arange(29) * 2 * math.pi / 28
        p = np.concatenate([p, p[:1]]) + np.stack([0 * t, 0 * t, .017 * np.sin(t * 2 + i * 1.9)], 1)
        a.curva(p, list(g * (1 + .16 * np.sin(t * 3 + i * 2.2))), .006, tramos=56)

    def tela_(P):
        an = np.arctan2(P[..., 0], P[..., 1])
        i = np.argmin(np.abs(P[..., 2][..., None] - A([q[0] for q in PLIEGUES])), -1)
        h = P[..., 2] * 46 + an * 5.0 * np.where(i % 2, -1, 1) + 1.6 * ruido(P, 5)
        return .0120 * (np.abs(np.sin(h * .8)) ** .7 - .5) + .005 * ruido(P, (24, 24, 40))
    a.relieve(tela_, .03)
    return a


def _yf():
    return float(_cintura(-.11, 0)[:, 1].min())


def puntas():
    """Las dos puntas que cuelgan: planas, con pliegues a lo largo y un ribete."""
    y = _yf()
    a = S.Arcilla((-.16, y - .34, -1.02), (.36, y + .04, -.06), .0062)
    a.bola((.10, y - .090, -.115), (.082, .058, .080), .02)
    a.curva([(.10, y - .11, -.15), (.15, y - .16, -.40), (.13, y - .18, -.66), (.18, y - .21, -.92)], [.045, .080, .100, .115], .01, chato=((.15, 1, 0), .22))
    a.curva([(.08, y - .10, -.15), (.03, y - .13, -.36), (.05, y - .15, -.58), (-.01, y - .18, -.80)], [.040, .074, .092, .100], .01, chato=((-.1, 1, 0), .22))
    a.relieve(lambda P: .010 * np.sin(P[..., 0] * 88 + P[..., 2] * 7 + 2 * ruido(P, 5)) + .005 * ruido(P, (40, 40, 9)), .03)
    return a


def hebilla():
    y = _yf() - .150
    a = S.Arcilla((.10 - .11, y - .06, -.225), (.10 + .11, y + .07, -.005), .0046)
    a.aro((.10, y, -.115), (0, 1, 0), .066, .0115)
    a.bola((.10, y + .012, -.115), (.058, .022, .058), .004)

    def petalos(P):
        r, t = np.hypot(P[..., 0] - .10, P[..., 2] + .115), np.arctan2(P[..., 2] + .115, P[..., 0] - .10)
        return .010 * np.abs(np.cos(t * 6)) ** .6 * paso_suave(.056, .046, r) * paso_suave(.016, .024, r)
    a.relieve(petalos, .012)
    return a


def falda():
    a = S.Arcilla((-1.05, -.95, -1.15), (1.05, .95, -.02), .0110)

    def f(P):
        q = np.clip((-.08 - P[..., 2]) / 1.0, 0, 1)
        an = np.arctan2(P[..., 0], P[..., 1])
        R = .40 + .20 * q ** .75
        R = R * (1 + (.050 * np.sin(an * 26 + 1.5 * np.sin(q * 4)) + .018 * np.sin(an * 57 + 3 * q)) * q ** .4)
        r = np.sqrt(P[..., 0] ** 2 + ((P[..., 1] - .02) / .82) ** 2)
        return np.maximum((r - R) * .8, np.maximum(P[..., 2] + .08, -.92 - P[..., 2]))
    return a.pone(f, a.o, a.o + a.n * a.paso)


# ---------------------------------------------------------------- las alas
B = A([[.12, .19, .66], [.42, .43, 1.48], [.94, .48, 2.06], [1.42, .34, 2.03]])
_FINO = S.suave(B, 60)
_VA = unidad(np.gradient(_FINO, axis=0))
_ARCO = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(_FINO, axis=0), axis=1))])


def _en_brazo(P):
    """Dónde cae un punto del brazo del ala: cuánto hizo desde el hombro (en casilleros), el ángulo alrededor (0 arriba) y t, de 0 a 3."""
    Q = np.stack([np.abs(P[..., 0]), P[..., 1], P[..., 2]], -1).reshape(-1, 3)
    d2, i = np.full(len(Q), 9.0), np.zeros(len(Q), int)
    for k in range(61):
        d = ((Q - _FINO[k]) ** 2).sum(1)
        q = d < d2
        d2[q], i[q] = d[q], k
    v = Q - _FINO[i]
    e = _VA[i]
    s_ = _ARCO[i] + (v * e).sum(1)
    x = unidad(np.cross(e, [0, 1.0, 0]) * [1, 1, 1])
    x = x * np.sign(x[:, 2:3] + 1e-9)
    r = np.arctan2(v[:, 1], (v * x).sum(1))
    return s_.reshape(P.shape[:-1]), r.reshape(P.shape[:-1]), (i / 20).reshape(P.shape[:-1])


def _plumitas(P):
    """Las plumas chiquitas que tapan el brazo, como tejas: (alto, cuánto falta para la punta de cada una, cañón, su azar)."""
    s_, r, t = _en_brazo(P)
    alto, borde, canon, azar = np.zeros(s_.shape), np.ones(s_.shape), np.zeros(s_.shape), np.zeros(s_.shape)
    largo, n = .080, 9
    for capa in (1, 0):                            # la de abajo y la que la tapa
        f = s_ / largo - capa * 1.0
        fila = np.floor(f)
        u = f - fila + capa
        a = r / (2 * np.pi) * n + .5 * np.mod(fila, 2)
        k = np.floor(a)
        v = (a - k - .5) * 2
        quien = np.mod(np.sin(fila * 12.9 + np.mod(k, n) * 78.2) * 43758.5, 1)
        u = u / (1.35 + .45 * quien)
        ancho = np.sqrt(np.clip(1 - (np.clip((u - .25) / .75, 0, 1)) ** 2.2, 0, 1))
        en = (np.abs(v) < ancho * 1.02) & (u < 1)
        b = np.clip(np.minimum((1 - u) * 3, (ancho - np.abs(v)) * 1.6), 0, 1)
        alto = np.where(en, .35 + .65 * u - .25 * v * v, alto)
        borde = np.where(en, b, borde)
        canon = np.where(en, np.exp(-(v / .10) ** 2), canon)
        azar = np.where(en, quien, azar)
    return alto, borde, canon, azar


def brazo_ala():
    a = S.Arcilla(B.min(0) - .16, B.max(0) + .16, .0062)
    a.curva(B, [.100, .074, .054, .018], tramos=24, chato=((0, 1, 0), .66))
    a.relieve(lambda P: .010 * _plumitas(P)[0], .03)
    return a


def _pesos_ala(t):
    k1, k2 = paso_suave(.80, 1.20, t), paso_suave(1.80, 2.20, t)
    return np.stack([1 - k1, k1 * (1 - k2), k1 * k2], -1)


def _hueso_pluma(t, l, p, va, largo):
    """De la raíz, con el ala; hacia la punta, con el hueso que llega después: por eso se arquea cuando aletea."""
    w = _pesos_ala(np.float64(t))

    def f(P):
        q = np.clip((P - p) @ va / largo, 0, 1)[:, None] ** 1.3 * .92
        return [f"ala{k}_{l}" for k in (1, 2, 3)] + [f"plu{k}_{l}" for k in (1, 2, 3)], np.concatenate([w * (1 - q), w * q], 1)
    return f


def en_ala(t):
    q = np.clip(t / 3 * 60, 0, 60)
    i = min(int(q), 59)
    return _FINO[i] + (_FINO[i + 1] - _FINO[i]) * (q - i)


def de_brazo_ala(l):
    def f(P):
        return [f"ala{k}_{l}" for k in (1, 2, 3)], _pesos_ala(_en_brazo(P)[2])
    return f


def alas(cual):
    """cual: las remeras (largas) o las coberteras (cuatro hileras cada vez más chicas, de los dos lados)."""
    def hacer(nivel):
        r, azar = [], np.random.RandomState(4)

        def una(t, va, largo, ancho, atras, tr, co, cara=-1, tuerce=.0, variantes=2, cual_=0, alza=0, **k):
            for l, x in (("i", 1), ("d", -1)):
                p, v3 = (en_ala(t) + [0, atras, -.02 if np.ndim(alza) == 0 else 0] + alza) * [x, 1, 1], unidad(A(va)) * [x, 1, 1]
                a, b = cual_ / variantes, (cual_ + 1) / variantes
                dado = dict(v=(a, b) if x * cara < 0 else (b, a)) if variantes == 2 else dict(u=(a, b), v=(0, 1) if x * cara < 0 else (1, 0))
                r.append(S.pluma(p, v3, unidad(A([x * tuerce, cara, 0])), largo, ancho, _hueso_pluma(t, l, p, v3, largo), tr, co, cera=(.92, .10, 0), **dado, **k))
        if cual == "remeras":
            n = (34, 22, 15)[nivel]
            for i in range(n):
                q = i / (n - 1)
                t = .30 + 2.68 * q
                # para dónde va cada una: las de la espalda, abajo; las de la mano se abren en abanico hasta quedar casi de costado
                g = math.radians(S.pasa(q, (0, 100), (.40, 90), (.70, 68), (1, 14)) + azar.uniform(-1.4, 1.4))
                va = (math.cos(g), .12 - .20 * q, -math.sin(g))
                largo = float(S.pasa(q, (0, .62), (.3, 1.02), (.6, 1.26), (.85, 1.30), (1, .90))) * (1 + .035 * azar.uniform(-1, 1))
                ancho = (.186, .245, .32)[nivel] * (1.0 + .18 * paso_suave(.8, .3, q))
                una(t, va, largo, ancho, .010 + .004 * (i % 2) + .010 * (1 - q), (7, 3, 1)[nivel], (2, 1, 1)[nivel], tuerce=.16, cual_=i % 2, comba=.13, cae=-.12, tapa=nivel == 0 and i % 2 == 0)
        elif cual == "coberteras":
            filas = ((.60, .130, (30, 17, 11), .026, (4, 2, 1)), (.42, .112, (30, 16, 9), .040, (3, 1, 1)), (.29, .098, (30, 15, 0), .054, (2, 1, 0)), (.19, .084, (28, 0, 0), .066, (2, 0, 0)))
            for fila, (largo, ancho, n, sale, tr) in enumerate(filas):
                for i in range(n[nivel]):
                    q = i / (n[nivel] - 1)
                    t = .16 + 2.72 * q + .045 * (fila % 2)
                    g = math.radians(S.pasa(q, (0, 104), (.42, 88), (.72, 60), (1, 6)) + azar.uniform(-4, 4))
                    for cara in (-1, 1):
                        una(t, (math.cos(g), .04, -math.sin(g)), largo * (1.0 - .30 * abs(q - .55)) * (1 + .07 * azar.uniform(-1, 1)), ancho * (1, 1.8, 2.8)[nivel],
                            cara * sale * (1 - .35 * q) + .012, tr[nivel], (2, 1, 1)[nivel] if fila < 2 else 1, cara, tuerce=.14, variantes=4, cual_=(i * 3 + fila) % 4, comba=.14, cae=-.12, tapa=False)
            if nivel == 0:                         # las del filo, que envuelven el brazo y van para la punta
                for i in range(30):
                    t = .06 + 2.80 * i / 29
                    k = min(int(t / 3 * 60), 60)
                    e, g = _VA[k], .095 - .072 * t / 3
                    for j, (sube_, va_) in enumerate(((.62, .55), (-.10, .95))):
                        for cara in (-1, 1):
                            fuera = unidad(np.cross(e, [0, 1.0, 0]))
                            fuera = fuera * np.sign(fuera[2] + 1e-9)
                            r_ = g * .66
                            una(t + .05 * j, e - fuera * va_ * .8, .175 * (1.15 - .10 * t), .108 - .012 * t, cara * r_ * (1.0 if j else .80) + 0, 2, 1, cara, tuerce=.10, variantes=4, cual_=(i + j * 2) % 4, comba=.34, cae=-.16, tapa=False, alza=fuera * g * sube_)
        return r
    return hacer


def _dibujo(variantes, corta, a_lo_ancho):
    """Las plumas: cañón de marfil, barbas que se abren, gris en la raíz y blanca de luz hacia el borde; en las remeras, la punta de pizarra con el filo claro."""
    def d(u, v):
        if a_lo_ancho:                             # dos, una al lado de la otra
            cual_ = np.minimum((v * variantes).astype(int), variantes - 1)
            y = ((v * variantes - cual_) - .5) * 2.06
        else:                                      # cuatro, una después de la otra
            cual_ = np.minimum((u * variantes).astype(int), variantes - 1)
            u, y = np.clip((u * variantes - cual_) * 1.02 - .01, 0, 1), (v - .5) * 2.06
        sem = cual_ * 7.3 + (31 if corta else 0)
        punta = (.74 if corta else .88) + .02 * np.sin(sem * 3)
        an = np.where(u < .10, .14 + .86 * paso_suave(.0, .10, u), 1.0) * np.where(u > punta, np.sqrt(np.clip(1 - ((u - punta) / (1.0 - punta) * .985) ** 2, 0, 1)) ** (.8 if corta else 1.0), 1.0)
        an = an * np.where(y > 0, .98, .92 if corta else .70) * (1 - (.0 if corta else .12) * u)
        inclina = np.abs(y) * (2.2 if corta else 6.0)
        f = u * (46 if corta else 150) - inclina + .35 * ruido(np.stack([u * 9, y * 2, sem], 1), 1.0)
        barba = .5 + .5 * np.sin(f * 2 * math.pi)
        mecha = ruido(np.stack([(u * (46 if corta else 150) - inclina) * .16, y * .5, sem], 1), 1.0, 2)      # las barbas se juntan de a mechones
        corte = np.zeros(len(u))
        for k in range(2 if not corta else 1):
            a = .30 + .19 * k + .07 * np.sin(sem * 5 + k * 9)
            lado = np.where(np.sin(sem * 11 + k * 17) > 0, 1, -1)
            hondo = .55 + .25 * np.abs(np.sin(sem * 7 + k * 5))
            corte = np.maximum(corte, np.clip(1 - np.abs(u - a - np.abs(y) * (.045 if not corta else .05)) / ((.0045 if not corta else .016) * np.clip((np.abs(y) - hondo) * 5, 0, 1) + 1e-5), 0, 1) * (lado == np.sign(y)))
        rel = np.abs(y) / np.maximum(an, 1e-3)
        borde = rel + .045 * mecha + .02 * barba
        alfa = np.clip((1 - borde) * 14, 0, 1) * (1 - np.clip(corte * 3, 0, 1))
        canon = np.exp(-(y / ((.085 if corta else .115) - .060 * u)) ** 2)
        plumon = paso_suave(.30, .0, u)
        c = np.broadcast_to(A([.840, .842, .850]), (len(u), 3))
        c = mezcla(c, [.560, .565, .590], np.clip(.75 * plumon + .22 * rel ** 2 + .16 * mecha, 0, 1))
        if not corta:
            c = mezcla(c, [.470, .480, .520], .62 * paso_suave(.48, .97, u + .08 * mecha) * paso_suave(1.0, .80, rel))
        c = mezcla(c, [.930, .925, .905], .80 * paso_suave(.72, .94, rel) * paso_suave(.10, .3, u))      # el filo, claro: separa una de la otra
        c = c * (.93 + .035 * barba + .11 * mecha)[:, None] * np.where(cual_ % 2 == 0, 1.0, .93)[:, None]
        c = mezcla(c, [.88, .84, .77], .55 * canon)
        return dict(color=c, alfa=np.maximum(alfa, (canon > .5) * (u < punta)), alto=.014 * canon + .0007 * barba * (1 - canon) + .0060 * mecha * (1 - canon) + .012 * (1 - np.clip(np.abs(y), 0, 1) ** 2), rug=.60 - .18 * canon - .10 * paso_suave(.4, .9, rel) + .06 * mecha)
    return d


# ---------------------------------------------------------------- la pintura
_piel = c.piel(None, 1.0)


def piel(P, N, cav, ao, d):
    """La de su lámina: plata viva, con la fibra de cada músculo dibujada, vetas finas como de madera o de mármol, y parda en los pliegues. La cara guarda algo de su color."""
    r = _piel(P, N, cav, ao, d[:, :2])
    F, lomo, vena = d[:, 2:5], d[:, 5], d[:, 6]
    hay = np.clip(np.linalg.norm(F, axis=1) * 1.5 - .5, 0, 1)
    F = unidad(F + [0, 0, 1e-6])
    cabeza = paso_suave(MENTON - .06, MENTON + .06, P[:, 2]) * paso_suave(.215, .165, np.abs(P[:, 0]))
    mano_ = paso_suave(.10, -.02, np.linalg.norm(np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1) - A(H["dedos_i"][0]), axis=1) - .20)
    foto = np.asarray(r["color"], float) @ A([.3, .59, .11])
    fino = np.clip(foto / np.maximum(np.median(foto), .05) - 1, -.5, .5)
    Q = P - .94 * (P * F).sum(1, keepdims=True) * F
    hilo = (ruido(Q, 46, 1) + .7 * ruido(Q, 105, 2) + .5 * ruido(Q, 210, 3)) / 1.6 * hay * (1 - cabeza)
    W = P + .055 * np.stack([ruido(P, 4.2, k) for k in (4, 5, 6)], 1)
    # vetas largas, que se afinan y se pierden: donde un ruido pasa por cero
    raya = lambda f, s_, w: np.exp(-(ruido(W, f, s_) / w) ** 2) * paso_suave(-.15, .45, ruido(P, 2.3, s_ + 40))
    veta = np.maximum(raya((2.6, 2.6, 1.5), 8, .016), .6 * raya((4.3, 4.3, 2.6), 11, .020)) * (1 - .80 * cabeza)
    veta2 = raya((8.5, 8.5, 5), 17, .030) * (1 - .8 * cabeza)
    grano = ruido(P, 320, 14) * .6 + ruido(P, 170, 15) * .4
    mancha = S.fractal(P, 3.2, 3, 9)
    k = .10 + .90 * np.clip(.40 + .50 * np.clip(lomo, -.22, 1) + .55 * np.clip(cav, -.40, .5) + .20 * mancha + .30 * hilo + .10 * grano + .30 * fino * (.4 + .6 * np.maximum(cabeza, mano_)), 0, 1)
    co = mezcla(mezcla(np.broadcast_to(A([.235, .215, .212]), (len(P), 3)), [.365, .355, .360], paso_suave(.08, .46, k)), [.560, .562, .575], paso_suave(.35, 1.0, k))
    co = co * (1 + A([.05, -.01, -.04]) * mancha[:, None])
    co = mezcla(co, [.84, .87, .90], .60 * veta + .28 * veta2)
    co = mezcla(co, [.43, .50, .56], .40 * np.clip(vena, 0, 1) * (1 - cabeza))
    carne = np.asarray(r["color"], float) * [.93, .95, 1.0]
    luz = carne @ A([.3, .59, .11])
    carne = mezcla(carne, luz[:, None] * A([1.02, 1.0, .97]), .75) * 1.02
    co = mezcla(co, carne, .26 * cabeza * paso_suave(Z0 + .02, Z0 - .02, P[:, 2]) + .20 * mano_)
    calva = paso_suave(Z0 - .015, Z0 + .02, P[:, 2]) * cabeza
    co = co * (1 - .45 * calva)[:, None]
    ceja = cejas(P)
    co = mezcla(co, A([.030, .029, .036]) * (1 + 1.6 * np.clip(ruido(P, 260, 5), 0, 1))[:, None], .94 * ceja)
    rug = np.clip(.56 + .13 * mancha + .12 * hilo + .08 * grano - .16 * veta - .06 * paso_suave(.5, 1, k) + .14 * paso_suave(.35, 0, k) + .6 * (r["rug"] - .5) * cabeza, .26, .80)
    alto = np.asarray(r["alto_px"]) * (1.0 + .8 * np.maximum(cabeza, mano_)) + .0030 * hilo - .0020 * veta - .0010 * veta2 + .0060 * ceja + .0017 * grano + .0016 * ruido(P, 95, 16) * (1 - .7 * cabeza) + .0010 * S.fractal(P, 150, 2, 21) * (1 - .6 * cabeza)
    return dict(color=co, rug=rug, metal=np.clip(.26 + .20 * veta, 0, .46) * (1 - .7 * cabeza), alto_px=alto, alfa=1 - .5 * np.clip(np.clip(vena, 0, 1) + .75 * veta + .35 * veta2, 0, 1) * (1 - .6 * cabeza))


def oro(sucio=.45, tono=(.90, .60, .185)):
    def f(P, N, cav, ao, _):
        k = np.clip(paso_suave(.10, -.65, cav) * .95 + sucio * paso_suave(.75, .35, ao), 0, 1)
        gasta = paso_suave(.15, .7, cav)
        co = mezcla(np.broadcast_to(np.asarray(tono, float), (len(P), 3)), [.27, .125, .035], k) * (.93 + .09 * ruido(P, 14) + .05 * ruido(P, 60, 3))[:, None]
        co = mezcla(co, [1.0, .80, .42], .50 * gasta)
        raya = np.clip((S.lomos(P, (60, 60, 130), 2, 5) - .93) / .05, 0, 1)
        return dict(color=co, metal=.92 - .42 * k, rug=np.clip(.27 + .34 * k - .08 * gasta + .07 * ruido(P, 35) + .10 * raya, .14, 1), alto=lambda Q: .0016 * fractal(Q, 26, 3) + .0005 * ruido(Q, 190))
    return f


def pelo(P, N, cav, ao, _):
    h, rulo = _rulos(P)
    an = np.arctan2(P[:, 0], -(P[:, 1] - CRANEO[1]))
    hebra = .5 + .5 * np.sin(an * 150 + 9 * ruido(P, 9) + 30 * h * rulo)
    cana = paso_suave(.05, .75, ruido(P, (16, 16, 4), 5) + .25 * hebra) * .55
    co = mezcla(np.broadcast_to([.030, .032, .044], (len(P), 3)), [.235, .245, .290], np.clip(h, 0, 1) ** 1.5 * (.55 + .45 * hebra))
    co = mezcla(co, [.56, .575, .62], cana * paso_suave(.35, .95, h))
    co = co * (1 - .55 * paso_suave(.0, -.5, cav))[:, None]
    return dict(color=co, rug=np.clip(.36 + .28 * (1 - h) + .10 * hebra, .2, 1), alto=lambda Q: .0026 * np.sin(np.arctan2(Q[:, 0], -(Q[:, 1] - CRANEO[1])) * 150 + 9 * ruido(Q, 9)) + .004 * _rulos(Q)[0])


def tela(tono, orla=None, hondo=.0005):
    """De lana fina: el hilo cruzado, gastada en los lomos; orla(P) dice dónde va bordada de oro."""
    def f(P, N, cav, ao, _):
        a, b = P[:, 2] * 300, (P[:, 0] + P[:, 1]) * 300
        hilo = .5 + .5 * np.sin(a) * np.sin(b)
        co = np.broadcast_to(np.asarray(tono, float), (len(P), 3)) * (.86 + .08 * hilo + .42 * np.clip(cav, -1, .6) + .08 * ruido(P, (7, 7, 11), 3))[:, None]
        o = np.zeros(len(P)) if orla is None else orla(P)
        punto = .5 + .5 * np.sin(P[:, 0] * 330 + 2.5 * ruido(P, 12)) * (.75 + .25 * np.sin(P[:, 2] * 90))
        co = mezcla(co, A([.86, .60, .22]) * (.65 + .45 * punto)[:, None], o)
        return dict(color=np.clip(co, 0, 1), rug=.78 - .40 * o - .06 * hilo, metal=.85 * o, alto=lambda Q: hondo * np.sin(Q[:, 2] * 300) * np.sin((Q[:, 0] + Q[:, 1]) * 300))
    return f


def _orla_puntas(P):
    q = np.where(P[:, 0] > .055, P[:, 2] + .90, P[:, 2] + .79)
    return np.clip(paso_suave(.012, .006, np.abs(q - .12)) + paso_suave(.012, .006, np.abs(q - .20)) + paso_suave(.022, .017, np.abs(q - .16)) * (np.sin(P[:, 0] * 150) > 0) + paso_suave(.05, .04, q), 0, 1)


def _orla_faja(P):
    d = np.min(np.abs(P[:, 2][:, None] - A([(a[0] + b[0]) / 2 for a, b in zip(PLIEGUES, PLIEGUES[1:])]) - .012 * np.sin(np.arctan2(P[:, 0], P[:, 1]) * 2)[:, None]), 1)
    return .0 * d


def esmalte(P, N, cav, ao, _):
    """El fondo, esmalte del color del reino; lo que sobresale, oro. Lo que es oro no se tiñe: lo separa el metal (gran_sanador.gdshaderinc)."""
    g = paso_suave(.35, .65, _grabado(*_en_brazal(P)))
    o = oro(.35)(P, N, cav, ao, _)
    craquel = np.clip((S.lomos(P, 34, 2, 3) - .94) / .04, 0, 1)
    fondo = np.repeat((.50 + .07 * ruido(P, 11) - .12 * craquel + .10 * np.clip(cav, -1, .5))[:, None], 3, 1)
    return dict(color=mezcla(fondo, o["color"], g), rug=.20 + .10 * craquel + (o["rug"] - .20) * g, metal=o["metal"] * g, alto=o["alto"])


def gema(tono, claro):
    def f(P, N, cav, ao, _):
        q = ruido(P, 24, 2)
        return dict(color=mezcla(np.broadcast_to(tono, (len(P), 3)), claro, np.clip(.45 * paso_suave(.2, 1, N[:, 2]) + .25 * q, 0, 1)), rug=.09, metal=0)
    return f


IRISES, R_IRIS = A([[.705, .703], [.291, .293]]), .1155      # dónde caen los dos en el mapa del ojo de MakeHuman


def ojo(P, N, cav, ao, uv):
    """El iris, con sus fibras, claro abajo y con el canto oscuro; el blanco, con las venitas y a la sombra del párpado."""
    k = np.argmin(np.linalg.norm(uv[:, None, :2] - IRISES[None], axis=2), 1)
    d = (uv[:, :2] - IRISES[k]) / R_IRIS
    q, an = np.linalg.norm(d, axis=1), np.arctan2(d[:, 1], d[:, 0])
    vuelta = np.stack([np.cos(an) * 7, np.sin(an) * 7, q * 1.1], 1)
    fibra = .5 + .5 * np.clip(ruido(vuelta, 1.0, 3) + .8 * ruido(vuelta, 2.3, 4), -1, 1)
    abajo = paso_suave(.7, -.8, d[:, 1])
    ir = mezcla(np.broadcast_to([.020, .150, .170], (len(P), 3)), [.23, .80, .76], fibra * (.35 + .65 * abajo) * paso_suave(1.0, .55, q))
    ir = mezcla(ir, [.72, .80, .52], .55 * np.exp(-((q - .42) / .10) ** 2) * fibra)      # alrededor de la pupila, un poco de oro
    ir = ir * (1 - .80 * paso_suave(.74, 1.0, q))[:, None]
    ir = ir * paso_suave(.26, .34, q + .03 * fibra)[:, None]
    blanco = np.broadcast_to(A([.66, .655, .65]), (len(P), 3)) * (.92 + .08 * ruido(P, 60))[:, None]
    blanco = mezcla(blanco, [.50, .32, .30], .35 * paso_suave(1.5, 3.0, q))
    en = paso_suave(1.10, .96, q)
    return dict(color=mezcla(blanco, ir, en), rug=.05, ao=1.0, alfa=1 - .5 * en * paso_suave(1.0, .7, q) * paso_suave(.30, .42, q) * (.25 + .75 * fibra) * (.4 + .6 * abajo))


def pinta_ala(P, N, cav, ao, _):
    alto, borde, canon, azar = _plumitas(P)
    co = mezcla(np.broadcast_to([.500, .515, .565], (len(P), 3)), [.800, .805, .820], np.clip(alto, 0, 1))
    co = mezcla(co, [.95, .945, .925], .75 * paso_suave(.45, .05, borde))
    co = mezcla(co, [.88, .84, .75], .5 * canon) * (.90 + .14 * azar)[:, None] * (1 + .5 * np.clip(cav, -.8, .2))[:, None]
    return dict(color=co, rug=.62, alto=lambda Q: .004 * _plumitas(Q)[0])


# ---------------------------------------------------------------- cómo se mueve
HUESOS = {h: v for h, v in H.items() if h.split("_")[0] not in ("muslo", "pierna", "pie", "punta")}
for _l, _x in (("i", 1), ("d", -1)):
    for _k in (1, 2, 3):
        HUESOS[f"ala{_k}_{_l}"] = (tuple(en_ala(_k - 1.0) * [_x, 1, 1]), "pecho" if _k == 1 else f"ala{_k - 1}_{_l}")
        HUESOS[f"plu{_k}_{_l}"] = (tuple(en_ala(_k - .5) * [_x, 1, 1]), f"ala{_k}_{_l}")
HUESOS["barba"] = ((0, CRANEO[1] - .12, MENTON + .04), "cabeza")
HUESOS["cinta"] = ((.10, _yf() - .09, -.14), "cadera")
ARBOL = S.Arbol(HUESOS)
_brazo = unidad(A(H["antebrazo_i"][0]) - A(H["brazo_i"][0]))
_ante = unidad(A(H["mano_i"][0]) - A(H["antebrazo_i"][0]))
_espejo = np.diag([-1.0, 1, 1])
_eje_ala = [unidad(en_ala(k + 1.0) - en_ala(k)) for k in range(3)]


def de_barba(P):
    k = paso_suave(MENTON + .10, MENTON - .26, P[:, 2]) * .95
    return ["cabeza", "barba"], np.stack([1 - k, k], 1)


def de_cinta(P):
    k = paso_suave(-.12, -.42, P[:, 2])
    return ["cadera", "cinta"], np.stack([1 - k, k], 1)


def en_eje(u, grados):
    """Girar alrededor de cualquier dirección."""
    from mathutils import Matrix, Vector
    return A(Matrix.Rotation(math.radians(grados), 3, Vector(u)))


def brazos(arriba, abajo, mano=(0, 0, 0), dedos=(0, 0, 0), yemas=None):
    """Para dónde van el brazo y el antebrazo izquierdos, y del otro lado lo mismo. Devuelve los giros de cada hueso."""
    R1 = S.gira_a(_brazo, arriba)
    R2 = S.gira_a(R1 @ _ante, abajo) @ R1
    r = {"brazo_i": R1, "antebrazo_i": R1.T @ R2, "mano_i": S.giro(*mano), "dedos_i": S.giro(*dedos), "yemas_i": S.giro(*(yemas or dedos))}
    r |= {h[:-1] + "d": _espejo @ m @ _espejo for h, m in r.items()}
    return r


def aletea(f, cuanto, media=0.0, retraso=.10, cierra=0.0):
    """Las alas: el hombro manda, el codo y la mano lo siguen después, y las puntas de las plumas, al final, frenadas por el aire. + abre para arriba."""
    a = lambda d: math.sin(2 * math.pi * (f - d))
    r = {}
    for l, x in (("i", 1), ("d", -1)):
        r[f"ala1_{l}"] = S.giro(6 * a(.25) * cuanto, -x * (media + 17 * a(0) * cuanto), -x * (cierra + 7 * a(.2) * cuanto))
        r[f"ala2_{l}"] = S.giro(0, -x * (12 * a(retraso)) * cuanto, 0)
        r[f"ala3_{l}"] = S.giro(5 * a(retraso * 2) * cuanto, -x * (20 * a(retraso * 2)) * cuanto, 0)
        for k in range(3):                         # la pluma se queda atrás de lo que hace el ala: con la velocidad, y un poco después
            g = en_eje(_eje_ala[k], 13 * a(-.25 + .07 + .05 * k) * cuanto)
            r[f"plu{k + 1}_{l}"] = g if x > 0 else _espejo @ g @ _espejo
    return r


def pose(giros, sube=0.0, inclina=(0, 0, 0), luz=0.0, deshace=0.0, y=0.0):
    raiz = S.mover(0, y, sube) @ S.alrededor(H["cadera"][0], S.giro(*inclina))
    r = ARBOL.pose(giros, raiz=raiz)
    r[S.LUZ] = S.mover(luz, 0, deshace)
    return r


CUELGA = brazos((.72, -.24, -.72), (.30, -.66, -.70), (6, 0, 0), (18, 0, 0), (26, 0, 0))
RECOGE = brazos((.66, .06, -.62), (.02, -.88, .34), (-34, 0, 0), (4, 0, 0), (14, 0, 0))
OFRECE = brazos((.42, -.90, -.02), (.04, -1, .06), (-34, 0, 0), (-12, 0, 0), (-6, 0, 0))
ABIERTO = brazos((.80, -.30, .50), (.35, -.35, .90), (-20, 0, 0), (-8, 0, 0))
VUELA = brazos((.70, .06, -.72), (.42, -.26, -.86), (10, 0, 0), (24, 0, 0), (32, 0, 0))


def mezcla_g(a, b, k):
    from mathutils import Matrix
    q = lambda m: Matrix(np.asarray(m).tolist()).to_quaternion()
    return {h: A(q(a[h]).slerp(q(b[h]), float(k)).to_matrix()) for h in a}


def _vivos(g, f, cuanto=1.0):
    """Los brazos no están clavados: cada tramo se mece un poco después que el anterior, y los dedos se abren y se cierran. Un lado no hace lo mismo que el otro."""
    g = dict(g)
    for l, x, d in (("i", 1, 0.0), ("d", -1, .13)):
        a = lambda r: math.sin(2 * math.pi * (f - d - r)) * cuanto
        for h, t in (("brazo", (1.6 * a(0), -x * 1.8 * a(.05), 0)), ("antebrazo", (2.4 * a(.10), 0, x * 1.4 * a(.10))), ("mano", (4.5 * a(.20), 0, 0)), ("dedos", (6 * a(.30), 0, 0)), ("yemas", (7 * a(.36), 0, 0))):
            g[f"{h}_{l}"] = g[f"{h}_{l}"] @ S.giro(*t)
    return g


def quieto(f, t):
    a = lambda d, n=1: math.sin(2 * math.pi * (n * f - d))
    s = a(0)
    g = _vivos(CUELGA, f)
    g |= {"pecho": (-2.4 * s, 0, .8 * a(.3)), "columna": (-1.0 * s, .8 * a(.1), 0), "cuello": (1.8 * s + 3, 0, 1.5 * a(.05)), "cabeza": (2 + 1.8 * a(.10), 1.2 * a(.2), 6 * a(.02)),
          "clavicula_i": (0, -3.0 * s, 0), "clavicula_d": (0, 3.0 * s, 0), "barba": (-2.5 * a(.24), 0, -3.5 * a(.16)), "cinta": (5 * a(.1, 2), 0, 4 * a(.3))}
    return pose(g | aletea(2 * f, .55, 2), .045 * math.sin(4 * math.pi * f - 1.2), (0, .9 * a(.3), 0), luz=.10 + .05 * a(.2))


def caminar(f, t):
    a = lambda d: math.sin(2 * math.pi * (f - d))
    g = _vivos(VUELA, f, 1.3) | {"pecho": (-2.5 * a(0), 0, 0), "cuello": (-10 + 1.5 * a(.1), 0, 0), "cabeza": (-6 + 2 * a(.2), 0, 0), "barba": (20 + 4 * a(.35), 0, 3 * a(.1)), "cinta": (30 + 7 * a(.3), 0, 6 * a(.1))}
    return pose(g | aletea(f, 1.45, -4), .10 * math.sin(2 * math.pi * f - 1.9), (17, 0, 0), luz=.10)


def atacar(f, t):
    junta = float(S.pasa(t, (0, 0), (.17, 1), (.33, 0)))                # junta la luz contra el pecho,
    k = float(S.pasa(t, (.15, 0), (.34, 1.06), (.48, 1), (.88, 1), (1.4, 0)))      # la ofrece con todo el cuerpo a los 0,33 s, y vuelve
    g = mezcla_g(mezcla_g(CUELGA, RECOGE, junta), OFRECE, min(k, 1))
    vuelve = math.sin(2 * math.pi * min(max((t - .34) / 1.06, 0), 1) * 2) * float(S.pasa(t, (.34, 1), (1.3, 0)))
    g |= {"pecho": (float(S.pasa(t, (0, 0), (.17, -13), (.36, 11), (.85, 7), (1.4, 0))), 0, 0), "columna": (float(S.pasa(t, (0, 0), (.17, -5), (.36, 5), (1.4, 0))), 0, 0),
          "cuello": (3 + 5 * k, 0, 0), "cabeza": (2 + float(S.pasa(t, (0, 0), (.17, -9), (.38, 8), (.9, 5), (1.4, 0))), 0, 0),
          "barba": (float(S.pasa(t, (0, 0), (.20, 9), (.42, -15), (.62, 5), (.85, -2), (1.2, 0))), 0, 0), "cinta": (float(S.pasa(t, (0, 0), (.2, 10), (.45, -16), (.7, 7), (1.0, -3), (1.35, 0))), 0, 0)}
    al = lambda q, m, c_=1.0: aletea(q, c_, m)
    alas_ = al(float(S.pasa(t, (0, 0), (.20, .22), (.46, .62), (1.0, .95), (1.4, 1.0))), 2 + 13 * junta + 6 * max(k - junta, 0) * float(S.pasa(t, (.3, 0), (.6, 1), (1.4, 0))), float(S.pasa(t, (0, .55), (.2, 1.5), (.6, 1.3), (1.4, .55))))
    return pose(g | alas_, .07 * k + .05 * junta, (3 * vuelve, 0, 0), luz=float(S.pasa(t, (0, .1), (.30, 1), (.80, .85), (1.35, .1))))


def morir(f, t):
    k = float(S.pasa(t, (0, 0), (.9, 1)))
    g = mezcla_g(CUELGA, ABIERTO, k) | {"pecho": (-12 * k, 0, 0), "cuello": (-10 * k, 0, 0), "cabeza": (-18 * k, 0, 0), "barba": (24 * k, 0, 0), "cinta": (12 * math.sin(3 * t), 0, 0)}
    return pose(g | aletea(.25 * k, 1.0 + .3 * k, 14 * k), .60 * float(S.pasa(t, (.2, 0), (1.8, 1))), (0, 0, 40 * k * k), float(S.pasa(t, (0, .1), (.5, .8), (1.5, 1))), float(S.pasa(t, (.35, 0), (1.74, 1))))


def armar():
    P = S.Parte
    V, T, D = c.quedan(["cabeza", "cuello", "torso", "brazo", "antebrazo", "mano"], None)
    V, T, D = GC.esculpir(V, T, D, H, OJOS)
    def vale(V_):                                 # la cara y las manos guardan más triángulos
        m = np.linalg.norm(np.stack([np.abs(V_[:, 0]), V_[:, 1], V_[:, 2]], 1) - A(H["dedos_i"][0]), axis=1) < .30
        return np.where((V_[:, 2] > MENTON - .02) & (V_[:, 1] < CRANEO[1]) & (V_[:, 2] < Z0 + .04), 1.0, np.where(m, .85, np.where(V_[:, 2] > Z0 + .06, .0, .35)))
    # la cara y las manos llevan más mapa que el torso
    zonas = (lambda M_: np.where(M_[:, 2] > MENTON - .03, np.where((M_[:, 1] < CRANEO[1] + .02) & (M_[:, 2] < Z0 + .05), 0, 3), np.where(np.abs(M_[:, 0]) > A(H["mano_i"][0])[0] - .02, 2, 1)), [2.1, 1.0, 1.3, .30], [1, 6, 4, 2])
    partes = [
        P("piel", (V, T, D), c.pesos, piel, 10900, zonas=zonas, cuida=vale, calma=10, cera=(.24, 0, 0), reparte=1.05),
        P("ojos", c.ojos, "cabeza", ojo, 180, nitido=2.6, cortes=2, niveles=2, cera=(0, 0, .35)),
        P("mitra", S.media(mitra()), "cabeza", oro(.55), 2300, espejo="cabeza", mitad=True, cuida=_al_medio, minimo=90, cortes=2, nitido=1.45, reparte=.9),
        P("rubi", rubi(), "cabeza", gema([.40, .010, .012], [.95, .16, .08]), 160, cortes=2, cera=(.4, 0, .35)),
        P("rubi_del_frente", frente_mitra(), "cabeza", gema([.40, .010, .012], [.95, .16, .08]), 120, cortes=2, niveles=2, cera=(.4, 0, .35)),
        P("engarce", S.media(engarce()), "cabeza", oro(.4), 260, espejo="cabeza", mitad=True, cortes=2, niveles=1),
        P("piedras", S.media(piedras()), "cabeza", gema([.03, .42, .46], [.35, .85, .82]), 300, espejo="cabeza", mitad=True, cortes=2, niveles=1, cera=(.3, 0, .35)),
        P("barba", S.media(barba()), de_barba, pelo, 2500, espejo=de_barba, mitad=True, cuida=_al_medio, cortes=3, nitido=1.35, reparte=.95),
        P("melena", S.media(melena()), "cabeza", pelo, 700, espejo="cabeza", mitad=True, cortes=2, nitido=.9),
        P("brazal", brazal("esmalte"), "antebrazo_i", esmalte, 700, espejo="antebrazo_d", cortes=3, minimo=130, cera=(0, 0, 1), nitido=1.35),
        P("aros", brazal("oro"), "antebrazo_i", oro(.45), 1100, espejo="antebrazo_d", cortes=2, niveles=2, nitido=.9, reparte=.7),
        P("faja", faja(), "cadera", tela((.62, .60, .58)), 1560, cortes=4, cera=(.05, 0, 1), reparte=.8),
        P("puntas", puntas(), de_cinta, tela((.62, .60, .58), _orla_puntas), 640, cortes=2, cera=(.62, .35, 1), reparte=.7),
        P("hebilla", hebilla(), "cadera", oro(.5), 420, cortes=2, niveles=2, reparte=.7),
        P("falda", falda(), "cadera", tela((.74, .70, .66)), 900, cortes=3, nitido=.5, cera=(.2, 0, 0), reparte=.6),
        P("brazo_ala", brazo_ala(), de_brazo_ala("i"), pinta_ala, 700, espejo=de_brazo_ala("d"), cortes=2, nitido=.95, cera=(.75, 0, 0), reparte=.8),
    ]
    laminas = [S.Lamina("remera", (0, 868, 1024, 152), alas("remeras"), _dibujo(2, False, True), (1.3, .32)),
               S.Lamina("cobertera", (872, 4, 148, 856), lambda k: [m | {"UV": m["UV"][..., ::-1]} for m in alas("coberteras")(k)], lambda u, v: _dibujo(4, True, False)(v, u), (.13, 1.6))]
    return partes, laminas


MOVIMIENTOS = {"quieto-loop": (4, quieto), "caminar-loop": (1, caminar), "atacar_1": (1.4, atacar), "morir": (1.8, morir)}

if __name__ == "__main__":
    partes, laminas = armar()
    palma = np.append(A(H["dedos_i"][0]) + [-.02, -.10, -.08], 1)
    for t in (0, .1, .2, .3, .5, .8, 1.1, 1.4):   # dónde está la palma mientras cura: lo pide gran_sanador3d.gd, en los ejes de Godot
        p = atacar(0, t)["mano_i"] @ palma
        print(f"  la palma izquierda a los {t}:", (p[[0, 2, 1]] * [1, 1, -1]).round(2).tolist(), flush=True)
    f0 = quieto(0, 0)
    print("  en reposo, la palma y la muñeca:", *[((f0[h] @ q)[[0, 2, 1]] * [1, 1, -1]).round(3).tolist() for h, q in (("mano_i", palma), ("antebrazo_i", np.append(H["mano_i"][0], 1)))])
    S.sacar("gran_sanador", partes, laminas, HUESOS, MOVIMIENTOS,
            paso=1.6, cuadro=(0, 0, 864), material={"luz_propia": "Color(0.30, 0.95, 0.90, 1)", "debajo": "Color(0.62, 0.42, 0.36, 1)", "sube": "0.9", "brillo": "0.30", "palma": "Vector3(1.13, -0.416, 0.885)"})
