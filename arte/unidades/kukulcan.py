"""Kukulcán, la serpiente emplumada de los mayas, como en su lámina de 1997: una serpiente de escamas de oro viejo, con dos brazos, debajo de una máscara de mosaico de
turquesa con los ojos calados; un manto largo de plumas de quetzal con ojos de oliva, la banda blanca y roja al hombro y el ruedo y el frente de hebras rojas; la
cúpula de oro en la frente, orejeras de jade y penacho.
El color del reino va en el collar de plumas, en una fila del ruedo y en el penacho, donde lo lleva el dibujo del mapa. Vuela: el origen es donde flota.

Usa el taller de dios_piezas.py con tres cosas suyas: la textura es de 2048; cada pluma sigue la tela del manto (traza()) en vez de ser una tarjeta derecha; y la
segunda UV dice cuánto la mueve el aire y con qué demora, que lo lee kukulcan.gdshaderinc. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math
import os

import bpy
import numpy as np

import dios_piezas as D
import kukulcan_poder
from dios_piezas import dado, escamas, mezcla, ruido, suave, tabla, unidad

D.N = 2048
D.TRES = D.TRES.replace("dios_sol_tropa", "kukulcan_tropa").replace("metadata/paso", 'metadata/sombra = "res://arte/unidades/kukulcan_sombra.gdshader"\nmetadata/paso')
pi, sin, cos, exp = np.pi, np.sin, np.cos, np.exp
A = lambda *v: np.array(v, float)
C = lambda h: A(*[int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
mezcla_n = lambda a, b, k: a * (1 - k) + b * k
gota = lambda x, a: exp(-(x / a) ** 2)


class Emplumada(D.Cosa):
    """Una Cosa que además guarda, por vértice, cuánto lo mueve el aire (0 a 1) y su demora."""
    def nueva(s):
        super().nueva()
        s.aire = []

    def malla(s, P, *a, vuela=0.0, demora=0.0, **k):
        n = s.base
        super().malla(P, *a, **k)
        n = s.base - n
        s.aire.append(np.stack([np.broadcast_to(np.asarray(vuela, float), (n,)), np.broadcast_to(np.asarray(demora, float), (n,))], 1))

    def _objeto(s, nombre, esq, rayos):
        super()._objeto(nombre, esq, rayos)
        q = np.concatenate(s.aire)[np.concatenate(s.T).ravel()].astype(np.float32)
        q[:, 1] = 1 - q[:, 1]                                       # el .glb da vuelta la V
        bpy.data.objects[nombre].data.uv_layers["Propio"].data.foreach_set("uv", q.ravel())

    def vaina(s, P, N, anchos, carta, W, tonos=((1, 1, 1),), reino=False, techo=.16, demora=0.0, vuela=1.0, gira=None, suave_n=None, gordo=.90):
        """Muchas plumas de una vez. P (m+1, n, 3): por dónde va cada una, de la raíz a la punta; N: hacia dónde mira su cara. W: por pluma, una lista de m+1 pesos."""
        m, n = P.shape[0] - 1, P.shape[1]
        t = unidad(np.gradient(P, axis=0))
        l = unidad(np.cross(t, N))
        nn = np.cross(l, t)
        if gira is not None:                                        # cada una un poco volcada sobre su cañón
            l, nn = l * cos(gira)[None, :, None] + nn * sin(gira)[None, :, None], nn * cos(gira)[None, :, None] - l * sin(gira)[None, :, None]
        cols = (-1, 0, 1) if s.nivel == 0 else (-1, 1)
        u = np.linspace(0, 1, m + 1)
        for i in range(n):
            k = [np.asarray(q, float) ** 2.2 for q in tonos[i]]
            tn = np.stack([np.interp(u * (len(k) - 1), range(len(k)), [q[j] for q in k]) for j in range(3)], 1) if len(k) > 1 else np.repeat([k[0]], m + 1, 0)
            Pp, Np, Uv = [], [], []
            c = carta[i] if isinstance(carta, (list, tuple)) else carta
            for q in cols:
                ancho = anchos[i] * 1.02 / 2
                Pp.append(P[:, i] + l[:, i] * (q * ancho) - nn[:, i] * abs(q) * techo * ancho)
                cara = nn[:, i] + l[:, i] * q * .40
                Np.append(cara if suave_n is None else unidad(cara) * .55 + suave_n[:, i] * .45)
                Uv.append(s.uv(c, u, np.full_like(u, .5 + q * .5 * gordo)))
            a = len(cols)
            j = (np.arange(m)[:, None] * a + np.arange(a - 1)[None]).ravel()
            F = np.stack([j, j + a, j + a + 1, j, j + a + 1, j + 1], 1).reshape(-1, 3)[:, ::-1]
            r = reino[i] if isinstance(reino, (list, np.ndarray)) else reino
            s.malla(np.stack(Pp, 1).reshape(-1, 3), np.stack(Np, 1).reshape(-1, 3), np.stack(Uv, 1).reshape(-1, 2), F, [w for w in W[i] for _ in cols], tono=np.repeat(tn, a, 0), reino=bool(r), dos=True,
                    vuela=np.repeat(u, a) * vuela, demora=float(np.broadcast_to(demora, (n,))[i]))


o = Emplumada("kukulcan", 5)

# ---------- por dónde va el cuerpo: de la nuca a la punta de la cola
EJE = [(0, -.70, .74), (0, -.63, .60), (0, -.52, .40), (0, -.34, .20), (0, -.06, .06), (0, .28, .01), (0, .60, -.05), (0, .92, -.14), (0, 1.24, -.21), (0, 1.56, -.20), (0, 1.86, -.08), (0, 2.08, .10)]
RADIO = [.118, .122, .140, .185, .250, .245, .190, .138, .102, .072, .044, .016]
_x = np.linspace(0, 1, len(EJE))
eje = lambda s: np.stack([tabla(np.asarray(s, float), *zip(_x, [p[j] for p in EJE])) for j in range(3)], -1)
radio = lambda s: tabla(np.asarray(s, float), *zip(_x, RADIO))
# las escamas miden lo que mide el cuerpo ahí: cuántas filas van de la nuca hasta cada punto
_s = np.linspace(0, 1, 400)
_filas = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(eje(_s), axis=0), axis=1) / (2 * pi * np.maximum(radio(_s[1:]), .045) / 18 * 1.05))])
filas = lambda S: np.interp(S, _s, _filas)

HUESOS = {
    "cuerpo": ((0, 0, .05), None),
    "pecho": ((0, -.20, .12), "cuerpo"),
    "cuello": ((0, -.45, .30), "pecho"),
    "cuello_2": ((0, -.60, .54), "cuello"),
    "cabeza": ((0, -.70, .74), "cuello_2"),
    "mandibula": ((0, -.74, .69), "cabeza"),
    "lengua": ((0, -.90, .65), "mandibula"),
    "lengua_2": ((0, -1.12, .58), "lengua"),
    "penacho": ((0, -.70, .93), "cabeza"),
    "penacho_2": ((0, -.52, 1.10), "penacho"),
    "cola_1": ((0, .28, .01), "cuerpo"),
    "cola_2": ((0, .60, -.05), "cola_1"),
    "cola_3": ((0, .92, -.14), "cola_2"),
    "cola_4": ((0, 1.24, -.21), "cola_3"),
    "cola_5": ((0, 1.56, -.20), "cola_4"),
    "cola_6": ((0, 1.86, -.08), "cola_5"),
}
for l, x in (("i", 1), ("d", -1)):
    HUESOS |= {f"manto_a_{l}": ((x * .16, -.42, .56), "pecho"), f"manto_b_{l}": ((x * .20, .06, .42), "cuerpo"), f"manto_c_{l}": ((x * .15, .50, .18), "cola_1"),
               f"ruedo_a_{l}": ((x * .36, -.44, .20), f"manto_a_{l}"), f"ruedo_b_{l}": ((x * .46, .08, .08), f"manto_b_{l}"), f"ruedo_c_{l}": ((x * .30, .60, -.04), f"manto_c_{l}"),
               f"brazo_{l}": ((x * .17, -.34, .10), "pecho"), f"codo_{l}": ((x * .32, -.30, -.22), f"brazo_{l}"), f"mano_{l}": ((x * .27, -.62, -.37), f"codo_{l}"),
               f"dedos_{l}": ((x * .27, -.74, -.42), f"mano_{l}"), f"orejera_{l}": ((x * .20, -.70, .74), "cabeza")}

# ---------- cómo se pinta
TURQUESA = [C(h) for h in ("1f7c8c", "2b93a6", "49b0b0", "2370a0", "6cc4bc", "1b5684", "3f9fc6", "2f8f88")]
JADE = [C(h) for h in ("1f6b45", "2f8a58", "4fa56f", "17513a")]


def oro(x, y, sem=31):
    """Oro batido: abolladuras, rayitas y verdín en lo hondo. Devuelve (color, rugosidad, alto)."""
    r, f = ruido(x * 2.2, y * 2.2, sem), ruido(x * 9, y * 9, sem + 1)
    c = mezcla(C("a86f1f"), C("f0c766"), np.clip(.25 + .9 * (r - .2), 0, 1)) * (.86 + .24 * f)[..., None]
    return c, .20 + .26 * (1 - r) + .10 * f, .0016 * f


def piedras(x, y, sem=3, junta=.10):
    """Mosaico cortado a mano: (alto con su inclinación, azar, junta, otro azar)."""
    i0, j0 = np.floor(x), np.floor(y)
    d1, d2, cual, cx, cy, otro = np.full_like(x, 9.), np.full_like(x, 9.), np.zeros_like(x), np.zeros_like(x), np.zeros_like(x), np.zeros_like(x)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            i, j = i0 + a, j0 + b
            px, py = i + .5 + (dado(i, j, sem) - .5) * .56, j + .5 + (dado(i, j, sem + 1) - .5) * .56
            g = (dado(i, j, sem + 5) - .5) * .7
            u, v = (x - px) * cos(g) + (y - py) * sin(g), (y - py) * cos(g) - (x - px) * sin(g)
            d = np.maximum(np.abs(u) * (.85 + .3 * dado(i, j, sem + 6)), np.abs(v)) * .72 + np.hypot(u, v) * .28
            menor = d < d1
            d2 = np.where(menor, d1, np.minimum(d2, d))
            cual, otro, cx, cy = np.where(menor, dado(i, j, sem + 2), cual), np.where(menor, dado(i, j, sem + 3), otro), np.where(menor, x - px, cx), np.where(menor, y - py, cy)
            d1 = np.where(menor, d, d1)
    k = suave(junta * .5, junta * 1.9, d2 - d1)
    return k * (.72 + .20 * otro + .55 * ((cual - .5) * cx + (otro - .5) * cy)), cual, 1 - k, otro


def de_oro_viejo(h, cual, x, y, sem=41):
    """La piel de la serpiente de la lámina: placas de bronce dorado, gastadas en el lomo de cada una y negras en la junta."""
    r = ruido(x * .33, y * .33, sem)
    c = mezcla(C("6f5418"), C("b8923a"), np.clip(cual * .8 + .5 * r, 0, 1))
    c = mezcla(c, C("e2c472"), .75 * suave(.72, 1.0, h) * (.5 + .5 * r))
    c = mezcla(c, C("50601f"), .42 * suave(.45, .75, ruido(x * .16 + 7, y * .16, sem + 3)))
    c = c * (.85 + .3 * ruido(x * 4, y * 4, sem + 5))[..., None]
    c = mezcla(C("171006"), c, suave(.04, .42, h))
    return c, np.clip(.62 - .36 * h + .16 * ruido(x * 3, y * 3, sem + 6), .16, .9), .55 * suave(.3, .8, h)


def pinta_cuerpo(S, Q):
    g = np.abs(Q - .5) * 2                                          # 0 en el lomo, 1 en la panza
    f = filas(S)
    h, cual, dentro, va = escamas(f, Q * 18, 1.55, .60, 1.3, ciclo=18)
    c, rug, metal = de_oro_viejo(h, cual, f, Q * 18)
    # los rombos del lomo, como la cascabel de Yucatán
    rombo = np.abs(((f / 7.0) % 1) - .5) * 1.5 + g * 1.6
    marca = suave(.66, .56, rombo) - .9 * suave(.42, .34, rombo)
    c = mezcla(c, C("2c2008") * (.4 + h)[..., None], np.clip(marca, 0, 1) * .80)
    c = mezcla(c, C("2f7a55") * (.3 + h)[..., None], .55 * suave(.42, .34, rombo))      # y adentro, verdes
    placa = (f * .62) % 1
    panza = suave(.70, .75, g)
    lamina = suave(0, .10, placa) * (.55 + .45 * placa) * suave(1, .94, placa)
    c = mezcla(c, mezcla(C("7d6028"), C("e3cf94"), lamina) * (.8 + .4 * ruido(f * 2, Q * 30, 9))[..., None], panza)
    alto = mezcla_n(h, lamina, panza)
    c = mezcla(c, c * A(.82, .58, .42), .75 * suave(.52, .90, S))                      # la cola, más parda, como en el mapa
    fino = suave(1, .55, S)
    return dict(color=c, alto=alto * (.016 * radio(S) / .2 + .003) + .0006 * ruido(f * 9, Q * 160, 7) * fino, rug=mezcla_n(rug, .45, panza), metal=metal * (1 - .8 * panza), oc=.35 + .65 * np.clip(alto * 1.7, 0, 1))


def pinta_pata(S, Q):
    h, cual, dentro, va = escamas(S * 17, Q * 12, 1.5, .60, 1.3, ciclo=12)
    c, rug, metal = de_oro_viejo(h, cual, S * 17, Q * 12, 61)
    c = mezcla(c, C("3a2a10") * (.4 + h)[..., None], .55 * suave(.80, 1, S))
    return dict(color=c, alto=h * .013 + .0006 * ruido(S * 200, Q * 90, 7), rug=rug, metal=metal, oc=.35 + .65 * np.clip(h * 1.7, 0, 1))


def pinta_cabeza(S, Q):
    """La cabeza de la serpiente, debajo de la máscara: Q = 0,5 es el lomo; 0 y 1, el paladar."""
    u = np.abs(Q - .5) * 2
    h, cual, dentro, va = escamas(S * 17, Q * 26, 1.5, .60, 1.2, ciclo=26)
    c, rug, metal = de_oro_viejo(h, cual, S * 17, Q * 26, 71)
    # los escudos del labio, grandes y claros
    lab = suave(.585, .60, u) * suave(.745, .73, u)
    x = (S * 13) % 1
    esc = suave(0, .12, x) * suave(1, .88, x) * suave(.585, .62, u) * suave(.745, .72, u)
    c = mezcla(c, mezcla(C("1d1407"), C("dcb865") * (.75 + .5 * ruido(S * 60, u * 40, 5))[..., None], esc), lab)
    h = mezcla_n(h, esc, lab)
    boca = suave(.745, .765, u)
    pliegue = .5 + .5 * cos(S * 120 + 2 * sin(u * 30))
    carne = mezcla(C("7a1a0c"), C("d8694a"), ruido(S * 16, u * 22, 14)) * (.72 + .28 * pliegue * suave(.82, .9, u))[..., None]
    c = mezcla(c, carne, boca)
    hondo = suave(.32, .05, S)
    c = c * (1 - .75 * hondo * boca)[..., None]
    return dict(color=c, alto=mezcla_n(h * .010, .0035 * pliegue * suave(.8, .9, u), boca), rug=mezcla_n(rug, .36, boca), metal=metal * (1 - boca), luz=.26 * boca * suave(.0, .5, S), oc=np.where(boca > .5, .9, .4 + .6 * np.clip(h * 1.6, 0, 1)))


def pinta_mandibula(S, Q):
    """Q = 0,5 es la garganta, afuera; hacia 0 y 1, el piso de la boca."""
    u = np.abs(Q - .5) * 2
    h, cual, dentro, va = escamas(S * 17, Q * 24, 1.5, .60, 1.2, ciclo=24)
    c, rug, metal = de_oro_viejo(h, cual, S * 17, Q * 24, 81)
    x = (S * 13 + .5) % 1
    lab = suave(.47, .485, u) * suave(.635, .62, u)
    esc = suave(0, .12, x) * suave(1, .88, x) * suave(.47, .505, u) * suave(.635, .61, u)
    c = mezcla(c, mezcla(C("1d1407"), C("dcb865") * (.75 + .5 * ruido(S * 60, u * 40, 6))[..., None], esc), lab)
    h = mezcla_n(h, esc, lab)
    boca = suave(.635, .655, u)
    encia = suave(.65, .69, u) * suave(.80, .74, u)                 # la encía, más clara y húmeda, y el piso hondo con sus pliegues y la vaina de la lengua
    pliegue = .5 + .5 * cos((u - .8) * 60 + 3 * ruido(S * 5, u * 4, 17))
    carne = mezcla(C("6a140a"), C("cf5a3c"), ruido(S * 14, u * 20, 15)) * (.55 + .45 * pliegue)[..., None]
    carne = mezcla(carne, C("e08a68") * (.8 + .35 * ruido(S * 40, u * 30, 18))[..., None], encia * (.6 + .4 * np.abs(sin(S * 41))))
    c = mezcla(c, carne, boca) * (1 - .7 * suave(.30, 0, S) * boca)[..., None]
    return dict(color=c, alto=mezcla_n(h * .010, .004 * pliegue + .007 * encia, boca), rug=mezcla_n(rug, .36, boca), metal=metal * (1 - boca), luz=.26 * boca * suave(.0, .5, S), oc=np.where(boca > .5, .9, .4 + .6 * np.clip(h * 1.6, 0, 1)))


SESGO_OJO = .85                                                    # y cuánto cae hacia el pico: la mirada
OJO = (.43, .50)                                                   # dónde está calada la máscara: a lo largo, y de lado (0 el medio, 1 el borde)


def pinta_mascara(S, Q):
    """S de la nuca al pico, Q de borde a borde. Turquesa cortada a mano sobre resina negra, el caballete y las cejas de jade, dientes de concha en el borde, y el ojo calado."""
    T_ = Q * 2 - 1
    u = np.abs(T_)
    fina = tabla(S, (0, 1), (.55, 1), (.76, .74), (.88, .56), (.96, .34), (1, .16))      # hacia el pico entran menos piedras de lado, no más flacas
    h, cual, junta, otro = piedras(S * 33 + 1.5 * sin(u * 4), T_ * 15.5 * fina + np.sign(T_) * 2.0 * S, 3)
    k = np.clip((cual * 8).astype(int), 0, 7)
    c = np.stack(TURQUESA)[k]
    veta = suave(.035, .010, np.abs(ruido(S * 26, T_ * 13, 9, 4) - .5)) * (otro > .35)
    c = mezcla(c, C("3a2c1c"), .75 * veta)
    c = c * (.80 + .40 * ruido(S * 90, T_ * 45, 10))[..., None]
    rug = .16 + .30 * otro + .12 * veta
    metal = np.zeros(S.shape)
    alto = h * .0085
    # el caballete, de jade, en placas grandes
    hj, cj, jj, oj = piedras(S * 15, T_ * 4.6 * fina + .5, 13, .07)
    entera = suave(.938, .946, S + .02 * u)
    hj, cj, jj, oj = mezcla_n(hj, .8, entera), mezcla_n(cj, .55, entera), jj * (1 - entera), mezcla_n(oj, .4, entera)
    jade = np.maximum(suave(.115, .105, u) * suave(.30, .31, S), suave(.922, .928, S + .02 * u))      # y la punta del pico, entera
    cjade = np.stack(JADE)[np.clip((cj * 4).astype(int), 0, 3)] * (.72 + .55 * ruido(S * 30, T_ * 16, 12, 5))[..., None]
    c, rug, alto, junta = mezcla(c, cjade, jade), mezcla_n(rug, .14 + .10 * oj, jade), mezcla_n(alto, hj * .012, jade), mezcla_n(junta, jj, jade)
    # la ceja: una fila de jade oscuro y otra de concha roja
    dx, dy = (S - OJO[0]) / .115, (u - OJO[1]) / .235
    r = np.hypot(dx, dy)
    arriba = suave(.10, -.05, u - OJO[1] + .25 * (S - OJO[0]))
    ceja, cejar = suave(1.02, 1.05, r) * suave(1.34, 1.31, r) * arriba, suave(1.34, 1.37, r) * suave(1.54, 1.51, r) * arriba
    ang = np.arctan2(dy, dx)
    gajo = ((ang * 5.2) % 1)
    cuna = suave(0, .10, gajo) * suave(1, .90, gajo)
    azar = dado(np.floor(ang * 5.2), 0, 3)
    c = mezcla(c, mezcla(C("100b06"), JADE[3] * (.8 + .7 * azar)[..., None], cuna), ceja)
    c = mezcla(c, mezcla(C("100b06"), mezcla(C("8e2417"), C("c9503a"), azar) * (.8 + .4 * ruido(S * 80, T_ * 40, 21))[..., None], cuna), cejar)
    alto = mezcla_n(alto, .013 * cuna, np.maximum(ceja, cejar))
    # el calado y su orilla de obsidiana
    cal = np.hypot((S - OJO[0]) / .084, (u - OJO[1] - SESGO_OJO * (S - OJO[0])) / .092)
    orilla = suave(1.24, 1.18, cal)
    c, rug, alto, junta = mezcla(c, C("16303a") * (.7 + .6 * ruido(S * 60, T_ * 30, 22))[..., None], orilla), mezcla_n(rug, .10, orilla), mezcla_n(alto, .004, orilla), junta * (1 - orilla)
    # dientes de concha a lo largo del borde
    y = (S * 25) % 1
    alt = .955 - .105 * (1 - np.abs(y * 2 - 1)) ** .8
    die = suave(alt - .006, alt + .006, u) * suave(.955, .948, u) * suave(.50, .52, S) * suave(.95, .93, S)
    c, rug = mezcla(c, C("f0e6d0") * (.82 + .3 * ruido(S * 70, T_ * 40, 23))[..., None], die), mezcla_n(rug, .20, die)
    enc = suave(.835, .845, u) * (1 - die) * suave(.955, .948, u) * suave(.50, .52, S) * suave(.95, .93, S)
    c, alto = mezcla(c, C("a03322") * (.75 + .5 * ruido(S * 90, T_ * 60, 24))[..., None], enc), mezcla_n(alto, .009 * die, np.maximum(die, enc))
    # el filete de oro del borde, y las narinas
    filo = np.maximum(suave(.955, .965, u), suave(.035, .025, S))
    au, ra, aa = oro(S * 24, T_ * 12)
    c, rug, metal, alto = mezcla(c, au, filo), mezcla_n(rug, ra, filo), filo, mezcla_n(alto, .010 + aa, filo)
    nar = np.hypot((S - .885) / .022, (u - .40) / .10)
    c = mezcla(c, C("070506"), suave(1.0, .7, nar))
    return dict(color=c * (1 - .74 * np.clip(junta, 0, 1) * (1 - filo) * (1 - die))[..., None], alto=alto - .010 * suave(1.1, .6, nar), rug=np.clip(rug + .55 * junta * (1 - filo), .08, 1), metal=metal,
                hay=cal > 1.0, luz=.0 * S, oc=1 - .55 * junta * (1 - filo))


def pinta_disco(S, Q):
    """La cúpula de oro de la frente, partida en placas como en la lámina, con su aro de cuentas. Visto de frente."""
    x, y = S * 2 - 1, Q * 2 - 1
    r, a = np.hypot(x, y), np.arctan2(y, x)
    c, rug, aa = oro(S * 9, Q * 9)
    h, cual, junta, otro = piedras(x * 3.4 + .3, y * 3.4 + .2, 23, .09)
    dom = suave(.80, .785, r)
    cu = ((a / (2 * pi)) * 30) % 1
    cuenta = np.sqrt(np.clip(1 - ((cu - .5) / .46) ** 2 - ((r - .885) / .085) ** 2, 0, 1))
    alto = mezcla_n(.028 * cuenta, .016 * h, dom) + aa
    c = c * (.30 + .75 * np.clip(mezcla_n(cuenta * 1.2, h * 1.35, dom), 0, 1))[..., None]
    return dict(color=c, alto=alto, rug=rug, metal=1.0, luz=.16 * dom * (1 - junta), oc=.35 + .65 * np.clip(mezcla_n(cuenta * 1.4, 1 - junta, dom), 0, 1))


def pinta_orejera(S, Q):
    """Jade tallado con un glifo en el medio, y aro de oro."""
    x, y = S * 2 - 1, Q * 2 - 1
    r, a = np.hypot(x, y), np.arctan2(y, x)
    au, ra, aa = oro(S * 7, Q * 7, 37)
    jade = suave(.80, .785, r)
    vet = ruido(S * 6, Q * 6, 38, 5)
    cj = mezcla(JADE[3], C("8fd0a0"), suave(.25, .75, vet)) * (.85 + .3 * ruido(S * 40, Q * 40, 39))[..., None]
    tal = np.maximum(suave(.05, .02, np.abs(r - .60)), suave(.05, .02, np.abs(r - .30)))
    tal = np.maximum(tal, suave(.30, .12, np.abs(sin(a * 4))) * suave(.32, .36, r) * suave(.58, .54, r))
    tal = np.maximum(tal, suave(.13, .10, r))
    c = mezcla(au, cj * (1 - .62 * tal)[..., None], jade)
    aro = suave(.80, .83, r) * suave(1.0, .95, r)
    return dict(color=c, alto=mezcla_n(.016 * aro * (.8 + .2 * cos(a * 40)) + aa, .010 * (1 - tal), jade), rug=mezcla_n(ra, .13 + .2 * tal, jade), metal=1 - jade, luz=.10 * jade * (1 - tal), oc=1 - .5 * tal * jade)


def pinta_ojo(S, Q):
    x, y = S * 2 - 1, Q * 2 - 1
    r, a = np.hypot(x, y), np.arctan2(y, x)
    fibra = ruido(a * 14 + 60, r * 2.5, 17, 4)
    c = mezcla(C("ffd24a"), C("c23d06"), suave(.18, .72, r + .30 * (fibra - .5)))
    c = mezcla(c, C("fff2a8"), .65 * suave(.55, .85, fibra) * suave(.75, .25, r))
    c = mezcla(c, C("2a0d04"), suave(.60, .74, r))
    pup = suave(.135, .085, np.abs(x) / np.sqrt(np.clip(1 - (y / .66) ** 2, .02, 1))) * suave(.66, .60, np.abs(y))
    c = mezcla(c, C("030202"), pup)
    return dict(color=c, rug=.04, luz=.62 * suave(.70, .50, r) * (1 - pup), alto=-.002 * pup)


def pinta_garra(S, Q):
    r, f = ruido(S * 3, Q * 60, 8), ruido(S * 40, Q * 20, 18)
    c = mezcla(C("120b07"), C("6e4c2a"), np.clip(.7 * r + .7 * suave(.45, 0, S) - .1, 0, 1)) * (.85 + .3 * f)[..., None]
    return dict(color=mezcla(c, C("a58558"), .35 * suave(.8, 1, S)), alto=.004 * r, rug=.22 + .25 * r)


def pinta_diente(S, Q):
    r = ruido(S * 4, Q * 50, 8)
    return dict(color=mezcla(C("f4ecd9"), C("a87a3e"), suave(.30, 0, S) * .85 + .16 * r), alto=.0015 * r, rug=.30 + .15 * r)


def pinta_filete(S, Q):
    """Cinta de oro con cuentas de jade y de concha: para el collar, los brazaletes y la orilla del calado."""
    x = S * 24
    i, q = np.floor(x), (x % 1) - .5
    y = (Q * 3) % 1 - .5
    au, ra, aa = oro(S * 60, Q * 9, 47)
    cu = np.sqrt(np.clip(1 - (q / .40) ** 2 - (y / .36) ** 2, 0, 1))
    t = dado(i, 1, 5)
    col = np.where((t < .62)[..., None], JADE[1] * (.75 + .8 * t)[..., None], np.where((t < .82)[..., None], C("a8331f"), C("2f9aa0"))) * (.8 + .4 * ruido(S * 150, Q * 20, 48))[..., None]
    k = suave(.0, .15, cu)
    b = suave(.40, .44, np.abs(y))
    c = mezcla(au * (.45 + .55 * b)[..., None], col, k)
    return dict(color=c, alto=.012 * cu + .009 * b + aa, rug=mezcla_n(ra, .15, k), metal=1 - k, oc=.4 + .6 * np.maximum(cu, b))


def pinta_lengua(S, Q):
    r = ruido(S * 14, Q * 8, 19)
    return dict(color=mezcla(mezcla(C("7a1014"), C("d85048"), r), C("250608"), suave(.55, 1, S)), alto=.004 * r, rug=.18)


# ---------- plumas: cada carta es otra pluma, con sus barbas sueltas y sus cortes
MARGEN = 1.17                                                      # la pluma no llega al borde de su carta: de lejos se le pegaría el color de la de al lado


def vano(S, q, sem, barbas=95, incl=.12, roto=.5, fleco=.10, punta=.42, raiz=.16, afina=.62):
    """q de -1 a 1. Devuelve (claro, alto, hay, grupo): las barbas salen del cañón hacia la punta, se juntan de a mechones y se abren."""
    q = q * MARGEN
    a, lado = np.abs(q), np.where(q > 0, 40.0, 0.0)
    v = S * barbas - a ** 1.15 * barbas * incl + 1.2 * (ruido(S * 7 + lado, a * 2, sem + 9, 2) - .5)
    hebra = .5 + .5 * cos(2 * pi * v)
    grupo, fino = ruido(v / 6 + lado, a * .7, sem, 3), ruido(v * 1.3 + lado, a * 6, sem + 1, 2)
    can = gota(q, .030 + .035 * (1 - S))
    claro = .80 + .10 * (hebra - .5) + .50 * (grupo - .5) + .16 * (fino - .5) - .34 * a ** 2.5 - .08 * gota(q, .16)
    claro = mezcla_n(claro, 1.1, .7 * can)
    m = v / 9 + .6 * (ruido(v / 9, 0 * a, sem + 4, 2) - .5) + lado
    corte = np.abs((m % 1) - .5) * 2                               # 1 en la frontera entre dos mechones
    abre = dado(np.floor(m), lado.astype(int), sem + 2)
    rota = (corte > 1 - .34 * suave(.35, 1.0, a) * suave(1 - roto, 1, abre)) & (a > .22)
    borde = np.minimum(np.clip((1 - S) / punta, 0, 1) ** afina, np.clip(raiz + 1.5 * np.clip(S, 0, 1) ** .7, 0, 1))
    borde = borde * (1 - fleco * (1.6 * grupo + .9 * fino * (hebra > .35)))
    return claro, .55 * hebra * (1 - .6 * a) + 1.8 * can + 1.1 * (1 - a ** 2) + 1.3 * grupo, (a < borde) & ~rota & (S > .015) & (S < .985), grupo


def _pluma(sem, **k):
    def f(S, Q):
        claro, h, hay, g = vano(S, Q * 2 - 1, sem, **k)
        return dict(color=np.repeat(claro[..., None], 3, -1) * mezcla(A(1, 1, 1), A(.98, .95, .88), g) * .95, alto=h * .0026, rug=.50 + .15 * g, hay=hay, pinta=1, oc=.70 + .30 * np.clip(h / 3, 0, 1))
    return f


def _quetzal(sem, ojo=False, **k):
    """La cobertera larga del quetzal: esmeralda, con la raíz negra y el canto azul; con ojo, el de oliva y granate del manto de la lámina."""
    def f(S, Q):
        q = Q * 2 - 1
        claro, h, hay, g = vano(S, q, sem, **k)
        c = mezcla(C("04211a"), C("0b6e43"), suave(.0, .55, S))
        c = mezcla(c, C("1fa45c"), .60 * suave(.35, .8, g))
        c = mezcla(c, C("0b5c78"), .75 * suave(.35, 1.0, np.abs(q)))
        c = mezcla(c, C("a8d86a"), .55 * gota(q, .035) * suave(.98, .6, S))      # el cañón, claro
        if ojo:
            r = np.hypot((S - .66) / .23, q / .86) + .34 * (g - .5)
            c = mezcla(c, C("a9b52e"), .92 * suave(1.05, .80, r))
            c = mezcla(c, C("d9c94f"), .7 * suave(.72, .56, r))
            c = mezcla(c, C("7e2a1c"), suave(.46, .36, r))
            c = mezcla(c, C("141b46"), suave(.22, .15, r))
        return dict(color=c * (claro * 1.12)[..., None], alto=h * .0026, rug=.34 + .14 * g, hay=hay, pinta=1, oc=.62 + .38 * np.clip(h / 3, 0, 1))
    return f


def pinta_hebra(S, Q):
    """Las hebras del ruedo y del frente: rojo ladrillo a rayas, con motas de oro, deshilachadas abajo."""
    q = Q * 2 - 1
    claro, h, hay, g = vano(S, q, 57, barbas=70, incl=.34, roto=.9, fleco=.24, punta=.30, raiz=.4, afina=.5)
    raya = .55 * ruido(S * 2.2, Q * 11, 58, 3) + .45 * ruido(S * 3.5, Q * 34, 62, 2)
    c = mezcla(C("4a0a10"), C("d2402a"), np.clip(raya * 2.2 - .62, 0, 1))
    hilo = suave(.70, .78, ruido(S * 1.2, Q * 30, 59, 2))
    c = mezcla(c, C("e08a3a"), .45 * hilo)                          # algún hilo más claro, a lo largo
    c = mezcla(c, C("3d0c0d"), .5 * suave(.75, 1.0, S) + .35 * suave(.25, 0, S))
    return dict(color=c * (claro * 1.08)[..., None], alto=h * .0028, rug=.55, hay=hay, pinta=1, oc=.62 + .38 * np.clip(h / 3, 0, 1))


SESGO = lambda Q: .26 * Q + .16 * (1 - exp(-Q / .16))               # cuánto se corren hacia atrás las plumas al bajar del lomo al ruedo


def pinta_manto(S, Q):
    """Medio manto: S del cuello a la cola, Q del lomo al ruedo. Es lo que se ve entre las plumas, y casi todo lo que se ve de lejos."""
    a = S - SESGO(Q)
    hebra, larga = ruido(a * 62, Q * 5, 5, 4), ruido(a * 20 + 3, Q * 2.4, 6, 3)
    c = mezcla(C("04271a"), C("12814c"), np.clip(1.5 * hebra - .35 + .4 * (larga - .5), 0, 1))
    c = mezcla(c, C("0b6470"), .5 * suave(.5, .8, larga))
    teja = (Q * 7 + .8 * hebra) % 1
    c = c * (.62 + .5 * suave(0, .5, teja))[..., None]
    c = c * (1 - .62 * suave(.16, .05, Q))[..., None]              # el lomo, entre las plumas de un lado y las del otro: hondo
    b = S - BANDA(Q) + .022 * (hebra - .5)
    fr = lambda x, y: suave(x - .005, x + .005, b) * suave(y + .005, y - .005, b)
    c = mezcla(c, C("e4dac4") * (.62 + .55 * hebra)[..., None], np.maximum(fr(-.045, -.018), fr(.018, .045)))
    c = mezcla(c, C("a2392a") * (.55 + .7 * hebra)[..., None], fr(-.018, .018))
    ruedo = np.maximum(suave(.79, .83, Q + .05 * (hebra - .5)), suave(.155, .135, S + .03 * (hebra - .5) - .02) * suave(.10, .2, Q))
    raya = ruido(a * 90, Q * 2, 8, 3)
    c = mezcla(c, mezcla(C("2c0609"), C("8e2a1e"), np.clip(1.1 * raya + .9 * ruido(a * 210, Q * 3, 9, 2) - .55, 0, 1)), ruedo)
    reino = suave(.735, .745, Q) * suave(.805, .795, Q) * suave(.155, .165, S)
    c = mezcla(c, np.repeat((.55 + .5 * hebra)[..., None], 3, -1), reino)
    return dict(color=c, alto=.010 * hebra + .006 * teja, rug=.90, reino=reino, oc=.45 + .55 * np.clip(hebra * 1.5, 0, 1))


BANDA = lambda q: .285 + .10 * q                                    # la banda blanca, roja y blanca del hombro: baja en V hacia atrás
OCELOS = [(.40, .10, 1.0), (.60, .08, .95), (.50, .30, 1.1), (.70, .28, 1.0), (.39, .44, 1.05), (.585, .50, 1.05), (.76, .46, .85), (.17, .12, .62), (.17, .34, .62)]      # dónde nace cada pluma con ojo, y su tamaño

for nombre, x, y, w, h, mide, pinta in (
        ("manto", 0, 0, 800, 704, (1.5, 1.0), pinta_manto), ("mascara", 800, 0, 1248, 704, (.80, .60), pinta_mascara), ("cuerpo", 0, 704, 2048, 512, (3.7, 1.3), pinta_cuerpo),
        ("cabeza", 0, 1216, 896, 320, (.70, .85), pinta_cabeza), ("mandibula", 896, 1216, 640, 320, (.56, .52), pinta_mandibula), ("disco", 1536, 1216, 256, 256, (.27, .27), pinta_disco),
        ("ojo", 1792, 1216, 256, 256, (.1, .1), pinta_ojo), ("lengua", 1536, 1472, 512, 64, (.5, .1), pinta_lengua), ("pata", 0, 1536, 1024, 224, (.95, .5), pinta_pata),
        ("garra", 1024, 1536, 384, 112, (.13, .1), pinta_garra), ("diente", 1024, 1648, 384, 112, (.09, .05), pinta_diente), ("filete", 1408, 1536, 416, 224, (.8, .12), pinta_filete),
        ("orejera", 1824, 1536, 224, 224, (.2, .2), pinta_orejera),
        ("pluma_a", 0, 1760, 682, 96, (.40, .07), _pluma(101, roto=.75, fleco=.15, incl=.18)), ("pluma_b", 0, 1856, 682, 96, (.40, .07), _pluma(131, roto=.75, barbas=80, fleco=.16)), ("corta", 0, 1952, 682, 96, (.22, .06), _pluma(161, barbas=55, roto=.6, fleco=.26, incl=.2, punta=.55, afina=.5)),
        ("quetzal_a", 682, 1760, 683, 96, (.50, .07), _quetzal(201, incl=.30, roto=.9, fleco=.26, punta=.50, barbas=120)), ("quetzal_b", 682, 1856, 683, 96, (.50, .07), _quetzal(231, incl=.36, roto=1.1, fleco=.34, punta=.55, barbas=100)),
        ("quetzal_c", 682, 1952, 683, 96, (.50, .07), _quetzal(261, incl=.26, roto=.7, fleco=.22, punta=.62, barbas=130)),
        ("ocelo", 1366, 1760, 682, 144, (.40, .15), _quetzal(301, True, incl=.10, roto=.6, fleco=.14, punta=.40, barbas=70)), ("hebra", 1366, 1904, 682, 144, (.45, .09), pinta_hebra)):
    o.carta(nombre, x, y, w, h, mide, pinta)

_guardar = D.guardar


def guardar(ruta, a):
    """El recorte de las plumas, con el borde esfumado: así el filo sale curvo y no en escalones de texel."""
    if ruta.name == "kukulcan_propio.png":
        for nombre in ("pluma_a", "pluma_b", "corta", "quetzal_a", "quetzal_b", "quetzal_c", "ocelo", "hebra", "mascara"):
            x, y, w, h, *_ = o.cartas[nombre]
            z = slice(y, y + h), slice(x, x + w), 3
            hay = kukulcan_poder.borron((a[z] > .25).astype(float), 1)
            a[z] = np.where(hay < .995, hay * .5, a[z])
    _guardar(ruta, a)


D.guardar = guardar

# ---------- la cabeza. Se modela mirando a +Y con la nuca en el origen, y recién después se inclina y se pone en su lugar
CABEZA = A(*HUESOS["cabeza"][0])
BAJA = math.radians(13)                                            # cuánto mira hacia abajo en reposo


def puesta(P):
    x, f, z = P[..., 0], P[..., 1], P[..., 2]
    c, s = math.cos(BAJA), math.sin(BAJA)
    return np.stack([CABEZA[0] + x, CABEZA[1] - (f * c + z * s), CABEZA[2] + z * c - f * s], -1)


def calavera(S, Q):
    u = np.abs(Q - .5) * 2
    w = tabla(S, (0, .070), (.10, .110), (.25, .142), (.40, .146), (.55, .126), (.70, .100), (.85, .080), (.95, .055), (1, .004))
    t = tabla(S, (0, .070), (.10, .115), (.25, .142), (.40, .146), (.55, .118), (.70, .086), (.85, .066), (.95, .038), (1, -.012))
    b = tabla(S, (0, -.070), (.15, -.075), (.30, -.055), (.50, -.034), (.75, -.028), (.92, -.036), (1, -.030))
    g = 2 * pi * Q
    e = .80
    x, k = np.sign(sin(g)) * np.abs(sin(g)) ** e, np.sign(-cos(g)) * np.abs(cos(g)) ** e
    medio = b + (t - b) * .30
    labio = gota(u - .67, .07) * suave(.12, .3, S) * suave(1, .92, S)
    x = x * (w + .014 * labio)
    z = medio + np.where(k > 0, k * (t - medio), k * (medio - b)) + .022 * suave(.86, 1, u) * suave(.3, .5, S) * suave(1, .85, S)
    return puesta(np.stack([x, -.05 + .62 * S, z], -1))


ANGULO = lambda s: tabla(s, (0, 1.75), (.3, 1.80), (.6, 1.72), (.85, 1.75), (1, 1.6))


def mascara(S, Q, encima=0.0):
    T_ = Q * 2 - 1
    u = np.abs(T_)
    w = tabla(S, (0, .135), (.10, .170), (.25, .190), (.38, .186), (.50, .158), (.62, .122), (.76, .104), (.88, .080), (.96, .046), (1, .004))
    t = tabla(S, (0, .150), (.10, .186), (.25, .204), (.38, .202), (.50, .172), (.62, .138), (.76, .118), (.86, .098), (.94, .050), (1, -.110))
    b = tabla(S, (0, -.030), (.12, -.055), (.28, -.050), (.42, -.018), (.56, .006), (.70, .000), (.84, -.034), (.93, -.092), (1, -.158))
    a = T_ * ANGULO(S)
    m = cos(ANGULO(S))
    x = np.sign(sin(a)) * np.abs(sin(a)) ** .82
    z = b + (t - b) * np.clip((cos(a) - m) / (1 - m), 0, 1) ** .80
    # el relieve grande: ceja, cuenca, pómulo, caballete, narinas y el borde que se arremanga
    dx, dy = (S - OJO[0]) / .115, (u - OJO[1]) / .235
    r = np.hypot(dx, dy)
    ceja = exp(-((r - 1.22) / .30) ** 2) * suave(.12, -.10, u - OJO[1] + .25 * (S - OJO[0]))
    cuenca = exp(-(r / .75) ** 2)
    pomulo = exp(-(((S - .30) / .11) ** 2 + ((u - .80) / .14) ** 2))
    cab = gota(u, .13) * suave(.26, .40, S) * suave(1, .9, S)
    nar = exp(-(((S - .885) / .045) ** 2 + ((u - .42) / .20) ** 2))
    surco = exp(-(((S - .68) / .13) ** 2 + ((u - .55) / .16) ** 2))
    d = encima + .040 * ceja - .022 * cuenca + .024 * pomulo + .014 * cab + .016 * nar - .022 * surco + .008 * suave(.93, 1, u)
    x, z = x * (w + d), z + d * np.clip(cos(a), -.3, 1) + .012 * ceja
    return puesta(np.stack([x, -.04 + .74 * S, z], -1))


GOZNE = CABEZA + A(0, -.02, -.055)


def mandibula(S, Q):
    """Modelada ya abierta unos 20 grados."""
    g = 2 * pi * Q
    u = np.abs(Q - .5) * 2
    w = tabla(S, (0, .096), (.2, .122), (.45, .104), (.7, .078), (.88, .058), (.97, .032), (1, .003))
    grueso = tabla(S, (0, .075), (.25, .070), (.5, .054), (.8, .042), (.95, .032), (1, .010))
    k = cos(g)                                                      # 1 en Q = 0: arriba, el piso de la boca
    labio = gota(u - .56, .08) * suave(1, .93, S)
    x = np.sign(sin(g)) * np.abs(sin(g)) ** .8 * (w + .012 * labio)
    z = np.where(k > 0, .28 * k * grueso - .024 * suave(.75, 1, k) * suave(1, .8, S), k * grueso) + .035 * S ** 2
    f = -.05 + .55 * S
    a = math.radians(-20) - BAJA
    return np.stack([x, GOZNE[1] - (f * math.cos(a) - z * math.sin(a)), GOZNE[2] - .030 + z * math.cos(a) + f * math.sin(a)], -1)


def aro(o, puntos, grueso, lados, carta, hueso, arriba=None, veces=1.0):
    """Un cordón cerrado o abierto que pasa por esos puntos; arriba = hacia dónde mira en cada uno."""
    P = np.asarray(puntos, float)
    n = len(P)
    t = unidad(np.gradient(P, axis=0) if np.linalg.norm(P[0] - P[-1]) > 1e-6 else np.roll(P[:-1], -1, 0)[np.r_[0:n - 1, 0]] - np.roll(P[:-1], 1, 0)[np.r_[0:n - 1, 0]])
    h = unidad(np.asarray(arriba, float) - t * np.sum(np.asarray(arriba) * t, 1, keepdims=True))
    l = np.cross(t, h)
    g = np.linspace(0, 2 * pi, lados + 1)
    X = P[:, None] + (l[:, None] * sin(g)[None, :, None] - h[:, None] * cos(g)[None, :, None]) * np.broadcast_to(np.asarray(grueso, float).reshape(-1, 1, 1), (n, 1, 1))
    N = unidad(X - P[:, None])
    largo = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    S = np.repeat((largo / largo[-1] * veces)[:, None], lados + 1, 1)
    Q = np.repeat(np.linspace(0, 1, lados + 1)[None], n, 0)
    i = (np.arange(n - 1)[:, None] * (lados + 1) + np.arange(lados)[None]).ravel()
    F = np.stack([i, i + lados + 1, i + lados + 2, i, i + lados + 2, i + 1], 1).reshape(-1, 3)
    a, b, c = X.reshape(-1, 3)[F[0]]
    if np.dot(np.cross(b - a, c - a), N.reshape(-1, 3)[F[0, 0]]) < 0:
        F = F[:, ::-1]
    o.malla(X.reshape(-1, 3), N.reshape(-1, 3), o.uv(carta, S, Q).reshape(-1, 2), F, hueso)


def redondo(o, c, mira, r, hueso, carta, perfil, aros, lados):
    """Un disco de frente a «mira», con su carta plana. perfil(s) = cuánto sube, en radios."""
    mira = unidad(np.asarray(mira, float))
    a = unidad(np.cross((0, 0, 1), mira))
    b = np.cross(mira, a)
    f = lambda S, Q: c + a * (S * r * cos(2 * pi * Q))[..., None] + b * (S * r * sin(2 * pi * Q))[..., None] + mira * (r * perfil(S))[..., None]
    o.superficie(f, len(aros) - 1, lados, carta, hueso, us=aros, afuera=c - mira * r)
    P = o.P[-1] - c
    o.UV[-1] = o.uv(carta, .5 + .5 * P @ a / r * .99, .5 - .5 * P @ b / r * .99)


def cabeza(o):
    n, r = o.nivel, o.r
    medio = lambda P: np.stack([P[:, 0] * 0, P[:, 1], P[:, 2] * 0 + .72 + .25 * (P[:, 1] + .70)], 1)
    o.superficie(calavera, (20, 13, 8)[n], (28, 16, 10)[n], "cabeza", "cabeza", afuera=medio)
    us = (np.concatenate([np.linspace(0, .28, 10), np.linspace(.305, .56, 16), np.linspace(.59, .84, 12), np.linspace(.86, 1, 10)]), np.linspace(0, 1, 21), np.linspace(0, 1, 12))[n]
    o.superficie(mascara, len(us) - 1, (44, 24, 12)[n], "mascara", "cabeza", us=us, afuera=medio)
    if n < 2:                                                       # el canto de la máscara, para que tenga espesor
        for q in (0, 1):
            s = np.linspace(.0, .985, (44, 18)[n])
            P = mascara(s, np.full_like(s, q))
            aro(o, P, np.full(len(s), .0085), (6, 4)[n], "filete", "cabeza", mascara(s, np.full_like(s, q), .02) - P + 1e-6, 1.0)
    o.superficie(mandibula, (16, 10, 5)[n], (24, 13, 8)[n], "mandibula", "mandibula", afuera=lambda P: np.stack([P[:, 0] * 0, P[:, 1], P[:, 2] * 0 + .655 + .60 * (P[:, 1] + .70)], 1))
    for L in (1, -1):
        q0 = .5 + L * OJO[1] / 2
        c0, fuera = mascara(np.array([OJO[0]]), np.array([q0]))[0], unidad(A(L * .93, -.30, .22))
        c = c0 - fuera * .030 + A(0, .003, 0)
        a = unidad(np.cross((0, 0, 1), fuera))
        b = np.cross(fuera, a)
        R = .0425
        if n < 2:
            # el globo, con la córnea saltada; los párpados; y el cordón de oro del calado
            bola = lambda S, Q: c + (fuera * (cos(S * 1.5) + .10 * gota(S, .42))[..., None] + a * (sin(S * 1.5) * cos(2 * pi * Q))[..., None] + b * (sin(S * 1.5) * sin(2 * pi * Q))[..., None]) * R
            o.superficie(bola, (9, 4)[n], (20, 9)[n], "ojo", "cabeza", afuera=c)
            P = o.P[-1] - c
            o.UV[-1] = o.uv("ojo", .5 + .5 * P @ a / R, .5 - .5 * P @ b / R)
            g = np.linspace(0, 2 * pi, (25, 13)[n])
            s = OJO[0] + .090 * cos(g)
            q = .5 + L * (OJO[1] + SESGO_OJO * .090 * cos(g) + .102 * sin(g)) / 2
            X = mascara(s, q)
            aro(o, X, np.full(len(g), .0085), (7, 4)[n], "filete", "cabeza", mascara(s, q, .02) - X, 1.0)
            X = c0 + (X - X[:-1].mean(0)) * .80 - fuera * .0165
            aro(o, X, .0200 - .0070 * sin(g), (7, 4)[n], "cabeza", "cabeza", np.repeat(fuera[None], len(g), 0), .45)
        else:
            redondo(o, c + fuera * .034, fuera, .040, "cabeza", "ojo", lambda s: s * 0, np.array([0, 1]), 6)
        # la comisura: la piel que une las dos mandíbulas
        if n < 2:
            m = (8, 4)[n]
            si = np.linspace(.06, .42, m + 1)
            alto, bajo = calavera(si, np.full_like(si, .5 + L * .77 / 2)), mandibula(si * .92, np.full_like(si, .5 - L * .64 / 2 * -1))
            t = np.linspace(0, 1, 5)
            X = alto[:, None] * (1 - t)[None, :, None] + bajo[:, None] * t[None, :, None]
            X[..., 0] -= L * (.030 * sin(pi * t)[None] * (1 - (si - .06) / .36 * .2)[:, None])
            corta = suave(.42, .10, si)[:, None] * 1.0
            i = (np.arange(m)[:, None] * 5 + np.arange(4)[None]).ravel()
            F = np.stack([i, i + 5, i + 6, i, i + 6, i + 1], 1).reshape(-1, 3)
            W = [{"cabeza": 1 - k, "mandibula": k} for _ in si for k in t]
            o.malla(X, np.repeat(A(L, 0, 0)[None], len(X) * 5, 0), o.uv("cabeza", .20 + .3 * np.repeat(si[:, None], 5, 1), .93 + .05 * np.repeat(t[None], m + 1, 0)), F, W, dos=True)
            # los dientes: dos colmillos largos y curvos adelante, y los demás, finos, echados hacia atrás
            hacia = unidad(A(0, .28, -1))
            for s, g in ((.36, .55), (.44, .62), (.52, .70), (.60, .80), (.69, .9), (.79, 2.15), (.88, .85), (.94, .6))[::(1, 2)[n]] if n == 0 else ((.44, .7), (.60, .9), (.79, 2.15)):
                e = calavera(np.array([s]), np.array([.5 + L * .80 / 2]))[0] + A(0, 0, .010)
                p = [e, e + (hacia * .024 + A(L * .003, -.010, 0)) * g, e + (hacia * .046 + A(L * .001, -.004, 0)) * g, e + (hacia * .062 + A(-L * .002, .014, 0)) * g]
                o.tubo(p, [.0100 * g ** .5, .0085 * g ** .5, .0056 * g ** .5, .0005], (4, 3)[n], (6, 4)[n], "diente", "cabeza", arriba=(0, 1, 0))
            for s, g in ((.40, .6), (.50, .7), (.60, .75), (.70, .8), (.80, .9), (.90, 1.35))[::(1, 2)[n]]:
                e = mandibula(np.array([s]), np.array([.5 + L * .68 / 2]))[0] + A(0, 0, -.006)
                o.tubo([e, e + A(L * .002, -.004, .020) * g, e + A(0, .004, .044) * g], [.0085 * g ** .5, .0065 * g ** .5, .0005], (3, 2)[n], (5, 3)[n], "diente", "mandibula", arriba=(0, 1, 0))
        # la orejera de jade, con sus plumas colgando
        d = mascara(np.array([.13]), np.array([.5 + L * .66 / 2]))[0]
        fu = unidad(A(L, -.18, .10))
        redondo(o, d + fu * .016, fu, .088, f"orejera_{'i' if L > 0 else 'd'}", "orejera", lambda s: .20 * suave(1.0, .86, s) + .10 * suave(.66, .5, s) - .06 * suave(.25, .1, s),
                (np.array([0, .12, .25, .48, .62, .80, .88, .95, 1]), np.array([0, .3, .62, .85, 1]), np.array([0, 1]))[n], (26, 13, 7)[n])
        k = (11, 6, 3)[n]
        w = np.linspace(-.5, .5, k)
        va = unidad(np.stack([L * (.10 + .12 * r.uniform(0, 1, k)), .10 + w * .85, np.full(k, -1.0)], 1))
        raiz = d + fu * .012 + np.stack([np.zeros(k), w * .09, np.full(k, -.055)], 1)
        lar = .30 * r.uniform(.75, 1.15, k) * (1 - .5 * w ** 2)
        m = (5, 3, 1)[n]
        t = np.linspace(0, 1, m + 1)
        P = raiz[None] + va[None] * (lar[None] * t[:, None])[..., None] + A(L * .05, .03, 0) * (t ** 2)[:, None, None]
        tonos = [HONDO((CELESTE, BLANCO, NARANJA, CELESTE, ROJO)[i % 5], r, .10) for i in range(k)]
        hu = f"orejera_{'i' if L > 0 else 'd'}"
        o.vaina(P, np.broadcast_to(fu, P.shape), .055 * r.uniform(.8, 1.15, k) * (1, 1.6, 2.6)[n], [("pluma_a", "pluma_b")[i % 2] for i in range(k)], [[{hu: 1.0}] * (m + 1)] * k, tonos, demora=r.uniform(0, 1, k), gira=r.uniform(-.25, .25, k), vuela=.8)
    # la cúpula de la frente
    p = mascara(np.array([.27]), np.array([.5]))[0]
    redondo(o, p + A(0, -.012, .004), A(0, -.60, .80), .128, "cabeza", "disco", lambda s: .78 * np.sqrt(np.clip(1 - (s / .80) ** 2, 0, 1)) + .10 * suave(.78, .84, s) * suave(1, .93, s),
            (np.array([0, .15, .30, .45, .58, .68, .75, .795, .84, .89, .94, 1]), np.array([0, .3, .55, .72, .80, .9, 1]), np.array([0, .5, .8, 1]))[n], (26, 14, 8)[n])
    # la lengua, partida
    if n < 2:
        b = A(*HUESOS["lengua"][0])
        va = unidad(A(0, -.86, -.34))
        en_dos = D.cadena(["lengua", "lengua", "lengua_2", "lengua_2"], [0, .35, .75, 1])
        o.tubo([b - va * .04, b + va * .08, b + va * .18, b + va * .29], [.022, .024, .017, .010], (10, 4)[n], (10, 5)[n], "lengua", en_dos, chato=.34, en=(0, .7, 0, 1))
        q = b + va * .285
        for L in (1, -1):
            o.tubo([q, q + va * .05 + A(L * .014, 0, .004), q + va * .10 + A(L * .036, 0, .016), q + va * .135 + A(L * .060, 0, .040)], [.0085, .0065, .0045, .0006], (7, 3)[n], (6, 3)[n], "lengua", "lengua_2", chato=.5, en=(.6, 1, 0, 1))


# ---------- el manto: medio, con L = 1 su izquierda
LOMO = lambda s: tabla(s, (0, .74), (.10, .755), (.24, .690), (.45, .545), (.70, .345), (1, .085))
MAN_Y = lambda s: tabla(s, (0, -.66), (.10, -.55), (.24, -.36), (.5, .04), (1, .80))
MAN_W = lambda s: tabla(s, (0, .22), (.10, .33), (.30, .475), (.55, .500), (.8, .400), (1, .215))
MAN_H = lambda s: tabla(s, (0, .74), (.10, .98), (.30, 1.10), (.55, .93), (.8, .60), (1, .27))


def _manto(S, Q):
    S, Q = np.clip(S, 0, 1), np.clip(Q, 0, 1)
    w, h = MAN_W(S), MAN_H(S)
    pl = Q ** 2 * (.030 * sin(S * 47 + 1.2 * sin(S * 11)) + .014 * sin(S * 101 + 2))          # los pliegues, más hondos abajo
    x = w * (1 - (1 - Q) ** 2.2) + pl
    z = LOMO(S) - h * Q ** 1.62
    y = MAN_Y(S) + .17 * Q * suave(.2, 1, S) - .02 * Q * suave(.25, 0, S) + .5 * pl
    return x, y, z


def manto(L):
    def f(S, Q):
        S, Q = np.asarray(S, float), np.asarray(Q, float)
        s, q = np.clip(S, 0, 1), np.clip(Q, 0, 1)
        e = .02
        P = np.stack(_manto(s, q), -1)
        # más allá del ruedo y de la cola sigue derecho
        P = P + (P - np.stack(_manto(s, q - e), -1)) / e * (Q - q)[..., None] * (q >= 1)[..., None]
        P = P + (P * 0 + np.stack(_manto(s, q), -1) - np.stack(_manto(s - e, q), -1)) / e * (S - s)[..., None] * (s >= 1)[..., None]
        P[..., 0] = np.maximum(P[..., 0], .0) * L
        return P
    return f


def del_manto(l, s, q):
    s, q = float(np.clip(s, 0, 1)), float(np.clip(q, 0, 1.1))
    k, k2 = float(suave(.06, .50, q)), float(suave(.45, .95, q))
    a, b = float(suave(.14, .42, s)), float(suave(.55, .88, s))
    w = {}
    for t, p in (("a", 1 - a), ("b", a * (1 - b)), ("c", a * b)):
        if p > .01:
            w[f"manto_{t}_{l}"] = p * k * (1 - k2)
            w[f"ruedo_{t}_{l}"] = p * k * k2
            m = {"a": "pecho", "b": "cuerpo", "c": "cola_1"}[t]
            w[m] = w.get(m, 0) + p * (1 - k)
    return w


def traza(L, s, q, largo, m, sesgo=1.0, raiz=.004, sube=.030, dobla=0.0):
    """Por dónde va cada pluma apoyada en el manto. s, q, largo: uno por pluma. Devuelve P, N (m+1, n, 3) y los (s, q) de cada punto."""
    f, e = manto(L), .012
    s, q = np.array(s, float), np.array(q, float)
    h = np.asarray(largo) / m
    P, N, SQ = [], [], []
    for i in range(m + 1):
        p = f(s, q)
        ps, pq = (f(s + e, q) - f(s - e, q)) / (2 * e), (f(s, q + e) - f(s, np.maximum(q - e, 0))) / (q + e - np.maximum(q - e, 0))[:, None]
        n = unidad(np.cross(pq, ps))
        c = np.stack([p[:, 0] * 0, p[:, 1] - .1, LOMO(np.clip(s, 0, 1)) - .5], 1)
        n = n * np.sign(np.sum(n * (p - c), 1, keepdims=True))
        u = i / m
        P.append(p + n * (raiz + np.asarray(sube) * u ** 1.4)[..., None] if np.ndim(sube) else p + n * (raiz + sube * u ** 1.4))
        N.append(n)
        SQ.append((s.copy(), q.copy()))
        k = sesgo * (.26 + (1.0 + dobla) * exp(-np.clip(q, 0, 2) / .16))
        d = ps * np.asarray(k)[:, None] + pq
        dt = h / np.linalg.norm(d, axis=1)
        s, q = s + k * dt, q + dt
    return np.stack(P), np.stack(N), SQ


HONDO = lambda v, r, k: [tuple(np.clip(np.asarray(t) * r.uniform(1 - k, 1 + k) * r.uniform(1 - k * .4, 1 + k * .4, 3), 0, 1.38)) for t in v]
CRUDO = [A(1, 1, 1), A(1, 1, 1)]
VERDE = [A(.75, .75, .75), A(1.05, 1.05, 1.05), A(1.18, 1.18, 1.18)]
ROJO = [A(.32, .08, .06), A(.72, .20, .12), A(.86, .34, .20)]
BLANCO = [A(.55, .47, .37), A(.92, .86, .74), A(1.0, .95, .85)]
CELESTE = [A(.06, .16, .24), A(.12, .46, .62), A(.26, .72, .84)]
NARANJA = [A(.45, .10, .04), A(.92, .40, .10), A(1.05, .72, .22)]
TINTE = [A(.70, .70, .70), A(1.05, 1.05, 1.05), A(1.12, 1.12, 1.12)]


def fila(o, L, s, q, largo, ancho, carta, tonos, reino=None, azar=.14, m=(4, 3, 1), vuela=.55, varia=.13, **k):
    """Una hilera de plumas sobre el manto. carta: una o varias, que se turnan."""
    n, r = o.nivel, o.r
    N = len(s)
    if N == 0:
        return
    l = "i" if L > 0 else "d"
    largo = largo * r.uniform(1 - azar * 1.3, 1 + azar, N)
    P, Nn, SQ = traza(L, s, q, largo, m[n], raiz=.004 + r.uniform(0, .010, N), sube=k.pop("sube", .028) * r.uniform(.6, 1.5, N), **k)
    W = [[del_manto(l, a[i], b[i]) for a, b in SQ] for i in range(N)]
    cartas = [carta] if isinstance(carta, str) else carta
    o.vaina(P, Nn, ancho * r.uniform(.82, 1.18, N) * (1, 1.45, 2.5)[n], [cartas[int(r.integers(len(cartas)))] for _ in range(N)], W, [HONDO(tonos, r, varia) for _ in range(N)], reino=bool(reino),
            demora=(np.asarray(s) * 2.3 + r.uniform(0, .35, N)) % 1, vuela=vuela, gira=r.uniform(-.16, .16, N), suave_n=Nn)


def plumas_del_manto(o, L):
    n, r = o.nivel, o.r
    pone = lambda k, a, b, d=.35: a + (b - a) * (np.arange(k) + .5 + r.uniform(-d, d, k)) / max(k, 1)
    c = lambda *v: v[n]
    Q3 = ("quetzal_a", "quetzal_b", "quetzal_c")
    # de abajo hacia arriba, como las tejas. El ruedo: dos capas de hebras rojas, y encima la fila del reino
    for q0, k, lar in ((.86, c(28, 21, 16), .26), (.80, c(36, 19, 12), .27)):
        fila(o, L, pone(k, .10, 1.0), q0 + r.uniform(-.02, .02, k), lar, .070, "hebra", CRUDO, vuela=.9, sesgo=.8)
    k = c(36, 19, 14)
    fila(o, L, pone(k, .14, .99), .715 + r.uniform(-.012, .012, k), .130, .062, ("pluma_a", "corta"), TINTE, reino=True, vuela=.7, sube=.030)
    # el verde: hileras largas que nacen cada vez más arriba
    for q0, k, lar, s0 in ((.60, c(36, 21, 12), .30, .20), (.48, c(29, 19, 12), .34, .20), (.36, c(30, 17, 11), .36, .20), (.24, c(31, 16, 10), .36, .19), (.12, c(30, 14, 9), .36, .18)):
        fila(o, L, pone(k, s0 + .06 * q0, .97 - .10 * (q0 < .2)), q0 + r.uniform(-.035, .035, k), lar * 1.10, .055, Q3, VERDE, varia=.24)
    # los ojos, grandes y pocos, como en la lámina
    oc = np.array(OCELOS)
    fila(o, L, oc[:, 0], oc[:, 1], .36 * oc[:, 2], .165 / (1, 1.35, 1.9)[n] * oc[:, 2].mean(), "ocelo", CRUDO, azar=.05, m=(6, 4, 2), sube=.050)
    # el lomo: penden a los dos lados y tapan la costura
    k = c(24, 11, 7)
    fila(o, L, pone(k, .16, .93), r.uniform(0, .014, k), .36, .064, Q3, VERDE, dobla=1.4, sube=.036, varia=.24)
    # la banda del hombro: blanca, roja y blanca, en V
    if n < 2:
        for ds, tonos, sb in ((.030, BLANCO, .034), (-.002, ROJO, .040), (-.034, BLANCO, .046)):
            k = c(30, 15, 0)
            q = pone(k, .01, .80)
            fila(o, L, BANDA(q) + ds - .045, q - .035, .100, .044, ("corta", "pluma_b"), tonos, sube=sb, dobla=.5)
        # arriba de la banda, el hombro verde otra vez, y dos ojos
        for s0, k in ((.17, c(24, 12, 0)), (.115, c(24, 12, 0))):
            q = pone(k, .01, .78)
            fila(o, L, s0 + .10 * q - .02, q - .02, .15, .052, Q3, VERDE, sube=.044, dobla=.6)
    # el frente: las hebras rojas que cuelgan del cuello hasta el suelo
    for s0, q0, q1, k, lar in ((.045, .05, .95, c(20, 10, 7), .34), (.010, .02, .92, c(22, 11, 7), .36), (.105, .06, .88, c(16, 8, 0), .33)):
        fila(o, L, np.full(k, s0) + r.uniform(-.02, .02, k), pone(k, q0, q1), lar, .078, "hebra", CRUDO, sesgo=.10, sube=.040, vuela=.7)


# ---------- los brazos
def brazo(o, l, L):
    h, c, m, d = (A(*HUESOS[f"{k}_{l}"][0]) for k in ("brazo", "codo", "mano", "dedos"))
    n = o.nivel
    pts = [h + A(-.08 * L, .04, .06), h, (h * .55 + c * .45) + A(.030 * L, -.012, 0), c + A(.012 * L, .02, 0), (c * .60 + m * .40) + A(.012 * L, .0, -.022), m, m + (d - m) * .55, d]
    cad = D.cadena([f"brazo_{l}", f"brazo_{l}", f"codo_{l}", f"codo_{l}", f"mano_{l}", f"mano_{l}"], [0, .34, .50, .64, .78, 1])
    o.tubo(pts, [.085, .122, .108, .078, .088, .052, .060, .046], (18, 12, 8)[n], (14, 8, 5)[n], "pata", cad, arriba=(L, 0, .3))
    if n < 2:                                                       # el brazalete
        t = unidad(m - c)
        b = c * .30 + m * .70 + A(.006 * L, 0, -.010)
        a = unidad(np.cross(t, (0, 0, 1)))
        e = np.cross(t, a)
        g = np.linspace(0, 2 * pi, (22, 12)[n])
        for k, rr in ((-.018, .0165), (.018, .0165)):
            aro(o, b + t * k + (a * cos(g)[:, None] + e * sin(g)[:, None]) * .070, np.full(len(g), rr), (7, 4)[n], "filete", f"codo_{l}", a * cos(g)[:, None] + e * sin(g)[:, None], .9)
    # cuatro dedos con sus nudillos y su garra: tres adelante y uno atrás
    ab = lambda dx, dy, dz, g: (dx, dy, dz, g)
    for dx, dy, dz, g in (ab(-.080, -.115, -.062, .95), ab(.0, -.145, -.060, 1.08), ab(.080, -.115, -.062, .95), ab(-.075 * L, .055, -.080, .85)):
        atras = dy > 0
        a = d + A(dx * .42, .05 if atras else .02, -.004)
        p1 = a + A(dx * .45, dy * .45, .012 if not atras else -.012)
        p2 = d + A(dx * 1.08, dy, dz * .55)
        p3 = d + A(dx * 1.18, dy * 1.22, dz)
        hu = f"mano_{l}" if atras else f"dedos_{l}"
        cd = hu if atras else D.cadena([f"mano_{l}", f"dedos_{l}", f"dedos_{l}"], [0, .35, 1])
        o.tubo([a, p1, p2, p3], [.030 * g, .0335 * g, .0265 * g, .0200 * g] if n == 0 else [.032 * g, .034 * g, .027 * g, .020 * g], (8, 4, 2)[n], (8, 6, 3)[n], "pata", cd, en=(.52, .90, 0, 1))
        v = unidad(p3 - p2)
        if n < 2 or not atras:
            o.tubo([p3 - v * .012, p3 + v * .030 + A(0, 0, .004), p3 + v * .066 + A(0, 0, -.014), p3 + v * .086 + A(0, 0, -.052)], [.0200 * g, .0175 * g, .0105 * g, .0006], (7, 4, 1)[n], (7, 5, 3)[n], "garra", hu)


def penacho(o):
    """Abanicos detrás de la cúpula: colas de quetzal largas que se vencen hacia atrás, plumas del reino y blancas, celestes, y naranjas cortas adelante."""
    n, r = o.nivel, o.r
    base = mascara(np.array([.13]), np.array([.5]))[0]
    #        cuántas, largo, ancho, echado, abre, se vence, sale de más atrás, colores
    for vez, (cuantas, largo, ancho, echado, abre, vence, atras, colores) in enumerate((
            ((15, 9, 6), .74, .062, 1.45, 74, 1.00, .075, (("q", VERDE),)),
            ((19, 13, 11), .53, .078, 1.00, 98, .42, .050, (("r", TINTE), ("p", BLANCO), ("r", TINTE), ("p", CELESTE))),
            ((19, 10, 0), .40, .070, .62, 96, .30, .025, (("p", CELESTE), ("p", BLANCO), ("p", ROJO))),
            ((19, 10, 5), .245, .062, .22, 94, .20, .000, (("p", NARANJA), ("p", NARANJA), ("p", ROJO))))):
        k, m = cuantas[n], ((7, 5, 2), (6, 4, 2), (5, 3, 1), (4, 2, 1))[vez][n]
        if k == 0:
            continue
        u = ((np.arange(k) + .5 + r.uniform(-.22, .22, k)) / k * 2 - 1)
        a = np.radians(u * abre)
        sale = np.stack([sin(a), 0 * a, cos(a)], 1)
        P = base + np.stack([sin(a) * .135, np.full(k, atras), cos(a) * .115 - .085], 1)
        va = unidad(sale + np.stack([0 * a, echado * r.uniform(.85, 1.2, k), 0 * a], 1))
        lar = largo * (1 - .24 * u * u) * r.uniform(.84, 1.10, k)
        cae = unidad(np.stack([.30 * sin(a), np.full(k, .95), np.full(k, -.42)], 1))
        pts = [P]
        for i in range(m):
            va = unidad(va + cae * (vence * r.uniform(.75, 1.25, k) / m * (.4 + 1.2 * i / m))[:, None])
            pts.append(pts[-1] + va * (lar / m)[:, None])
        P = np.stack(pts)
        N = np.broadcast_to(unidad(sale * .8 + A(0, -.75, .35)), P.shape)
        t = np.linspace(0, 1, m + 1)
        W = [[{"cabeza": 1 - x, "penacho": x * (1 - y), "penacho_2": x * y} for x, y in zip(np.minimum(t * 2.2, 1), suave(.35, 1, t) * (1 if vez < 2 else .3))]] * k
        cual = [colores[i % len(colores)] for i in range(k)]
        o.vaina(P, N, ancho * r.uniform(.85, 1.15, k) * (1, 1.45, 2.3)[n], [("quetzal_a", "quetzal_b")[i % 2] if q == "q" else ("pluma_a", "pluma_b")[(i // 2) % 2] for i, (q, _) in enumerate(cual)],
                W, [HONDO(c, r, .10) for _, c in cual], reino=[q == "r" for q, _ in cual], demora=(u * .7 + r.uniform(0, .3, k)) % 1, vuela=(1.0, .7, .6, .5)[vez], gira=r.uniform(-.3, .3, k), techo=.22)

    # la nuca: plumas que nacen debajo del borde de la máscara y caen sobre el cuello; sin ellas, de atrás se ve hueca
    k, m = (17, 12, 6)[n], (3, 2, 1)[n]
    q = .5 + .37 * ((np.arange(k) + .5) / k * 2 - 1)
    P0 = mascara(np.full(k, .05), q, -.012)
    fuera = unidad(P0 - (CABEZA + A(0, .03, .02))) * A(1, 0, 1)
    fuera = unidad(fuera)
    x = np.linspace(0, 1, m + 1)
    lar = .33 * r.uniform(.85, 1.12, k)
    va = unidad(fuera * .30 + A(0, .95, -.10))
    P = P0 + va[None] * (lar[None] * x[:, None])[..., None] + (A(0, .02, -.10) - fuera * .06)[None] * (x ** 2)[:, None, None]
    tonos = [(NARANJA, VERDE, TINTE)[i % 3] for i in range(k)]
    o.vaina(P, np.broadcast_to(unidad(fuera + A(0, .25, .2)), P.shape), .080 * r.uniform(.9, 1.15, k) * (1, 1.35, 2.2)[n], [("pluma_b", "quetzal_c", "pluma_a")[i % 3] for i in range(k)],
            [[{"cabeza": 1 - .55 * y, "cuello_2": .55 * y} for y in x]] * k, [HONDO(t, r, .12) for t in tonos], reino=[i % 3 == 2 for i in range(k)], demora=r.uniform(0, 1, k), vuela=.45, gira=r.uniform(-.2, .2, k))


def gola(o):
    """El collar: plumas del reino que salen de abajo de la máscara, un cordón de jade y oro, y plumón naranja contra el cuello."""
    n, r = o.nivel, o.r
    for s0, cuantas, largo, ancho, tonos, reino, sale, carta in ((.115, (30, 15, 8), .25, .078, TINTE, True, .52, ("pluma_a", "pluma_b")), (.085, (28, 14, 0), .17, .066, NARANJA, False, .62, ("corta", "pluma_b")), (.055, (26, 13, 0), .12, .056, BLANCO, False, .75, ("corta",))):
        k, m = cuantas[n], (4, 2, 1)[n]
        if k == 0:
            continue
        a = 2 * pi * (np.arange(k) + .5 + r.uniform(-.3, .3, k)) / k
        c, t = eje(s0), unidad(eje(s0 + .02) - eje(s0 - .02))
        la = A(1, 0, 0)
        ar = np.cross(t, la) * -1
        fu = la * sin(a)[:, None] + ar * cos(a)[:, None]
        lar = largo * r.uniform(.8, 1.15, k)
        va = unidad(fu * sale + t * .75)
        x = np.linspace(0, 1, m + 1)
        P = c + fu * (radio(s0) * 1.02) + va[None] * (lar[None] * x[:, None])[..., None] + t * (x ** 2)[:, None, None] * .05 - fu[None] * ((x ** 2)[:, None] * lar[None] * .22)[..., None]
        N = np.broadcast_to(unidad(fu - t * sale), P.shape)
        o.vaina(P, N, ancho * r.uniform(.85, 1.15, k) * (1, 1.6, 2.4)[n], [carta[i % len(carta)] for i in range(k)], [[{"cuello_2": 1 - .5 * q, "cuello": .5 * q} for q in x]] * k, [HONDO(tonos, r, .10) for _ in range(k)], reino=reino,
                demora=r.uniform(0, 1, k), vuela=.5, gira=r.uniform(-.2, .2, k))
    if n < 2:
        for s0, g in ((.050, .020), (.075, .013)):
            a = np.linspace(0, 2 * pi, (34, 16)[n])
            c, t = eje(s0), unidad(eje(s0 + .02) - eje(s0 - .02))
            ar = np.cross(t, A(1, 0, 0))
            fu = A(1, 0, 0) * sin(a)[:, None] + ar * cos(a)[:, None]
            aro(o, c + fu * (radio(s0) + g * .75), np.full(len(a), g), (8, 5)[n], "filete", "cuello_2", fu, 1.0)


def cuerpo(S, Q):
    t = unidad(eje(np.clip(S + .01, 0, 1)) - eje(np.clip(S - .01, 0, 1)))
    l = unidad(np.cross(t, A(0, 0, 1.0)))
    h = np.cross(l, t)
    g = 2 * pi * Q
    r = radio(S)
    abajo = np.clip(cos(g), 0, 1) ** 4                              # la panza, más chata
    return eje(S) + (l * (sin(g) * 1.06)[..., None] - h * (cos(g) * (.97 - .10 * abajo))[..., None]) * r[..., None]


def cola(o):
    """El cascabel, y un mechón corto de quetzal."""
    n, r = o.nivel, o.r
    p, t = A(*EJE[-1]), unidad(A(*EJE[-1]) - A(*EJE[-2]))
    a = unidad(np.cross(t, (1, 0, 0)))
    if n < 2:
        x = np.linspace(0, 1, (19, 8)[n])
        per = lambda s: (.030 * (1 - .55 * s) * (.72 + .28 * np.abs(sin(s * pi * 5)) ** .5)) * suave(1.02, .93, s) + .001
        f = lambda S, Q: p + t * (S * .17 - .01)[..., None] + (A(1, 0, 0) * sin(2 * pi * Q)[..., None] + a * cos(2 * pi * Q)[..., None]) * per(S)[..., None]
        o.superficie(f, len(x) - 1, (10, 6)[n], "garra", "cola_6", us=x, afuera=lambda F: np.repeat(p + t * (x * .17)[:, None], (10, 6)[n] + 1, 0), en=(.0, .5, 0, 1))
    k, m = (9, 5, 3)[n], (5, 3, 1)[n]
    g = 2 * pi * np.arange(k) / k
    fu = A(1, 0, 0) * sin(g)[:, None] + a * cos(g)[:, None]
    x = np.linspace(0, 1, m + 1)
    lar = .30 * r.uniform(.75, 1.2, k)
    P = p - t * .035 + fu * .022 + (t + fu * .22)[None] * (x[:, None] * lar)[..., None] + (fu * .05 + A(0, .02, -.05)) * (x ** 2)[:, None, None]
    o.vaina(P, np.broadcast_to(unidad(fu - t * .2), P.shape), .046 * (1, 1.5, 2.2)[n] * np.ones(k), "quetzal_a", [[{"cola_6": 1.0}] * (m + 1)] * k, [HONDO(VERDE, r, .1) for _ in range(k)], demora=r.uniform(0, 1, k), vuela=.8)


def armar(o):
    n = o.nivel
    nu, nv = (60, 34, 18)[n], (16, 10, 7)[n]
    o.superficie(cuerpo, nu, nv, "cuerpo", D.cadena(["cabeza", "cuello_2", "cuello", "pecho", "cuerpo", "cola_1", "cola_2", "cola_3", "cola_4", "cola_5", "cola_6", "cola_6"], [.0, .07, .17, .28, .40, .51, .60, .69, .78, .87, .96, 1.0]),
                 afuera=lambda P: np.repeat(eje(np.linspace(0, 1, nu + 1)), nv + 1, 0))
    cola(o)
    for l, L in (("i", 1), ("d", -1)):
        o.superficie(manto(L), (26, 15, 11)[n], (12, 8, 6)[n], "manto", lambda P, S, Q, l=l: [del_manto(l, a, b) for a, b in zip(S, Q)], afuera=lambda P: np.stack([P[:, 0] * 0, P[:, 1], P[:, 2] * 0 - .1], 1))
        plumas_del_manto(o, L)
        brazo(o, l, L)
    gola(o)
    cabeza(o)
    penacho(o)


# ---------- cómo se mueve. Cada cosa sigue a la que la lleva, un rato después: la cabeza va quieta y el cuerpo ondula, como una serpiente
TAU = 2 * math.pi
ola = lambda f, k=0.0: math.sin(TAU * (f - k))
P_ = D.T.pasa


def onda(f, lado, sube, vueltas=1):
    """Los huesos de la cola: una onda que va de la cadera a la punta, cada vez más ancha."""
    return {f"cola_{i}": (sube * (.45 + .20 * i) * ola(f * vueltas, .08 + i * .13), 2.5 * ola(f * vueltas, i * .13), lado * (.40 + .24 * i) * ola(f * vueltas, i * .145)) for i in range(1, 7)}


def telas(f, cuanto, vueltas=1, abre=0.0, atras=0.0):
    r = {}
    for l, L in (("i", 1), ("d", -1)):
        q = 0 if L > 0 else .09
        for i, k in enumerate("abc"):
            r[f"manto_{k}_{l}"] = (atras * .4 + .9 * cuanto * ola(f * vueltas, .10 + i * .15 + q), -L * (abre + cuanto * (.5 + .55 * ola(f * vueltas, i * .15 + q))), 0)
            r[f"ruedo_{k}_{l}"] = (atras + 1.5 * cuanto * ola(f * vueltas, .28 + i * .15 + q), -L * (abre * .5 + cuanto * (.2 + 1.15 * ola(f * vueltas, .20 + i * .15 + q))), .8 * cuanto * ola(f * vueltas, .35 + i * .15 + q))
        r[f"orejera_{l}"] = (1.6 * cuanto * ola(f * vueltas, .42 + q), -L * (2 + 1.0 * cuanto * ola(f * vueltas, .3 + q)), 0)
    return r


def lame(t, cuando, dura=.62):
    """Un lengüetazo: sale, tiembla dos veces y vuelve. Devuelve (cuánto salió, temblor)."""
    q = (t - cuando) / dura
    if q <= 0 or q >= 1:
        return 0.0, 0.0
    k = math.sin(math.pi * q) ** .7
    return k, k * math.sin(TAU * q * 3)


ADENTRO = .12                                                      # lo que la lengua se guarda en la boca


def lengua(t, veces):
    s = [lame(t, x) for x in veces]
    k, w = sum(a for a, _ in s), sum(b for _, b in s)
    q = ADENTRO * (1 - k)
    return {"lengua": ((6 * w, 0, 5 * w), (0, q * .93, q * .37), (1, 1, 1)), "lengua_2": (22 * w - 6 * k, 0, 8 * w)}


def quieto(f, t):
    """Seis segundos: flota, respira, y la cabeza mira para un lado, se queda, y mira para el otro, probando el aire con la lengua."""
    mira = P_(t, (0, 0), (.9, 0), (1.7, 1), (2.9, 1), (3.9, -.8), (5.0, -.8), (6.0, 0))
    ladea = P_(t, (0, 0), (1.2, 0), (2.1, 1), (3.1, .6), (4.3, -1), (5.1, -.6), (6.0, 0))
    aire = ola(f * 2)
    r = {"cuerpo": ((1.6 * ola(f, .10), 1.6 * ola(f), 1.5 * ola(f, .3)), (0, 0, .040 * ola(f))), "pecho": ((1.8 * ola(f, .2), 0, -2.5 * ola(f, .05)), (0, 0, 0), (1 + .022 * aire, 1, 1 + .030 * aire)),
         "cuello": (-3 * ola(f, .3) + 1.2 * aire, 0, 5 * ola(f, .12) + 5 * mira), "cuello_2": (2.5 * ola(f, .42), 3 * ladea, 7 * mira - 4 * ola(f, .12)),
         "cabeza": (1.5 * ola(f, .5) + 3 * abs(ladea), 7 * ladea, 11 * mira), "mandibula": (-9 + 3.0 * ola(f * 2, .15) + 7 * sum(lame(t, x)[0] for x in (2.0, 2.55, 4.6)), 0, 0),
         "penacho": (3 * ola(f, .62) - 3 * abs(mira), 0, -5 * P_(t, (0, 0), (1.1, 0), (2.0, 1), (3.1, 1), (4.2, -.8), (5.2, -.8), (6.0, 0)) + 4 * mira), "penacho_2": (5 * ola(f, .74), 3 * ola(f, .3), 5 * ola(f * 2, .4))}
    for l, L in (("i", 1), ("d", -1)):
        q = 0 if L > 0 else .28
        r |= {f"brazo_{l}": (6 * ola(f, .2 + q), -L * (3 + 2 * ola(f, .1 + q)), 0), f"codo_{l}": (8 * ola(f, .30 + q), 0, 0), f"mano_{l}": (10 * ola(f, .40 + q), 0, 4 * L * ola(f, .1)), f"dedos_{l}": (12 * ola(f * 2, .1 + q), 0, 0)}
    return r | onda(f, 8, 4) | telas(f, 5) | lengua(t, (2.0, 2.55, 4.6))


def caminar(f, t):
    """Nada en el aire: la onda entra por el cuello y sale por la cola, y los brazos bracean uno y uno, como en el mapa."""
    r = {"cuerpo": ((-4 + 3 * ola(f, .15), 3 * ola(f, .05), 5 * ola(f, .18)), (.022 * ola(f, .10), 0, .055 * ola(f * 2, .05))), "pecho": (3 * ola(f, .30), 0, -8 * ola(f, .05)), "cuello": (5 - 4 * ola(f, .40), 0, -5 * ola(f, .20)),
         "cuello_2": (4 + 2 * ola(f, .5), 0, 5 * ola(f, .10)), "cabeza": (-3 + 2.5 * ola(f, .52), 0, 3 * ola(f, .16)), "mandibula": (-10 + 3 * ola(f, .5), 0, 0), "penacho": (-15 + 5 * ola(f, .65), 0, 3 * ola(f, .3)), "penacho_2": (-9 + 8 * ola(f, .80), 0, 5 * ola(f, .45)),
         D.LUZ: ((0, 0, 0), (0, 1.0, 0))}
    for l, L in (("i", 1), ("d", -1)):
        k = 0 if L > 0 else .5
        r |= {f"brazo_{l}": (-14 + 30 * ola(f, k), -L * (6 + 5 * ola(f, k + .25)), 0), f"codo_{l}": (-14 + 26 * ola(f, k + .16), 0, 0), f"mano_{l}": (8 + 26 * ola(f, k + .30), 0, 0), f"dedos_{l}": (6 + 20 * ola(f, k + .40), 0, 0)}
    return r | onda(f, 13, 5) | telas(f, 8, 1, 1, -13) | lengua(t, ())


def atacar(f, t):
    """Se recoge como una serpiente que va a picar, abre el manto, y a los 0,67 s lanza la cabeza hacia el suelo con la boca abierta: ahí sale el poder."""
    alza = P_(t, (0, 0), (.40, 1), (.52, 1.08), (.68, -.85), (.80, -.70), (1.2, 0))
    sigue = lambda d: P_(max(t - d, 0), (0, 0), (.40, 1), (.52, 1.08), (.68, -.85), (.80, -.70), (1.2 - d, 0))      # lo mismo, pero más tarde
    boca = P_(t, (0, 0), (.36, .15), (.64, 1), (.86, 1), (1.2, 0))
    tiem = math.sin(t * 58) * boca
    r = {"cuerpo": ((-15 * alza, 0, 0), (0, .10 * max(alza, 0) - .16 * max(-alza, 0), .17 * max(alza, 0))), "pecho": ((-13 * alza, 0, 0), (0, 0, 0), (1 + .06 * max(alza, 0),) * 3), "cuello": (-20 * alza, 0, 0), "cuello_2": (-14 * alza, 0, 0),
         "cabeza": (30 * alza - 4 * boca, 0, 1.2 * tiem), "mandibula": (-9 * (1 - boca) + 24 * boca + 1.5 * tiem, 0, 0), "penacho": (9 * boca - 9 * sigue(.05), 0, 0), "penacho_2": (8 * boca - 13 * sigue(.10), 0, 0),
         D.LUZ: ((0, 0, 0), (P_(t, (0, 0), (.62, .85), (.70, 1), (1.2, 0)), .8 * math.sin(math.pi * f), 0))}
    for l, L in (("i", 1), ("d", -1)):
        q = sigue(.06)
        r |= {f"brazo_{l}": (-46 * max(alza, 0) + 22 * max(-alza, 0), -L * 30 * abs(alza), 0), f"codo_{l}": (-30 * max(q, 0) + 14 * max(-q, 0), 0, 0), f"mano_{l}": (-24 * sigue(.09), 0, 0), f"dedos_{l}": (-26 * boca, 0, 0)}
    for i in range(1, 7):
        r[f"cola_{i}"] = (9 * sigue(.03 * i), 0, 5 * math.sin(t / 1.2 * TAU - i * .8) * math.sin(math.pi * t / 1.2))
    m = telas(0, 0, 1, 24 * boca + 13 * max(alza, 0))
    for l, L in (("i", 1), ("d", -1)):
        for i, k in enumerate("abc"):
            m[f"ruedo_{k}_{l}"] = (-10 * sigue(.08 + .03 * i), -L * (15 * P_(max(t - .08, 0), (0, 0), (.64, 1), (.80, 1), (1.12, 0)) + 9 * max(sigue(.1), 0)), 0)
    k = P_(t, (.50, 0), (.68, 1), (.90, 1), (1.15, 0))
    s = ADENTRO * (1 - .8 * k)
    return r | m | {"lengua": ((-8 * k, 0, 3 * tiem), (0, s * .93, s * .37), (1, 1, 1)), "lengua_2": (14 * tiem, 0, 0)}


def morir(f, t):
    """El original estalla en 1,33 s. Se enrosca hacia arriba con el manto abierto, se enciende, y se deshace en luz y plumas (poder_kukulcan.gd)."""
    k, s = P_(t, (0, 0), (.50, 1)), P_(t, (.30, 0), (1.10, 1.05))
    r = {"cuerpo": ((-26 * k, 0, 80 * k * k), (0, 0, .50 * f), P_(t, (.80, 1), (1.15, .04))), "pecho": (-16 * k, 0, 12 * k), "cuello": (-20 * k, 0, 10 * k), "cuello_2": (-12 * k, 0, 0), "cabeza": (-6 * k, 0, 0), "mandibula": (-9 + 30 * k, 0, 0), "penacho": (18 * k, 0, 0), "penacho_2": (24 * k, 0, 0),
         D.LUZ: ((0, 0, 0), (1.6 * k, k, s))}
    for i in range(1, 7):
        r[f"cola_{i}"] = (15 * k, 0, 17 * k)
    for l, L in (("i", 1), ("d", -1)):
        r |= {f"brazo_{l}": (-40 * k, -L * 40 * k, 0), f"codo_{l}": (-20 * k, 0, 0), f"dedos_{l}": (-20 * k, 0, 0)}
    return r | telas(0, 0, 1, 34 * k, 0) | lengua(t, ())


D.sacar(o, armar, HUESOS, {"quieto-loop": (6, quieto), "caminar-loop": (1.2, caminar), "atacar_1": (1.2, atacar), "morir": (1.4, morir)}, paso=3.0)
if not os.environ.get("SIN_PODER"):                                 # SIN_PODER=1: para probar la forma, sin repintar las dos texturas de su poder
    kukulcan_poder.pintar(vano)
