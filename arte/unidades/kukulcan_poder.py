"""Las dos texturas del poder de Kukulcán; las usa frente3d/guiones/poder_kukulcan.gd. Lo llama kukulcan.py al terminar.

kukulcan_glifos_color   lo que se dibuja en la tierra, de 2048: una rueda del calendario. Al medio, el k'in con sus rayos; la greca; los números de puntos y rayas; los
                        veinte signos de los días, cada uno en su cartucho; y las 52 plumas del borde, que es hasta donde llega. No son colores: verde, la distancia a la
                        línea (0,5 el filo), así queda nítida de cualquier tamaño; rojo y azul, su resplandor; alfa, en qué momento se dibuja, de 0 a 1
                        (el alfa es lo único que el .webp guarda exacto, y ahí un error se ve como un borde picado).
kukulcan_motas_color    las partículas, 4 x 2 dibujos de 256: destello, dos polvos, pluma de quetzal, pluma clara, brasa, filamento y vapor.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import numpy as np

import dios_piezas as D
from dios_piezas import dado, ruido, suave

N = 2048
ORILLA = 1.08                                      # hasta qué radio llega la textura; 1 es el borde de la zona
FILO = .022                                        # cuánta distancia entra en el rojo
pi = np.pi


# ---------- distancias, en una cuadrícula cualquiera
def seg(x, y, a, b):
    vx, vy = b[0] - a[0], b[1] - a[1]
    t = np.clip(((x - a[0]) * vx + (y - a[1]) * vy) / max(vx * vx + vy * vy, 1e-9), 0, 1)
    return np.hypot(x - a[0] - t * vx, y - a[1] - t * vy)


def linea(x, y, *p):
    return np.min([seg(x, y, a, b) for a, b in zip(p, p[1:])], 0)


def aro(x, y, c, r):
    return np.abs(np.hypot(x - c[0], y - c[1]) - r)


def arco(x, y, c, r, a0, a1):
    """De a0 a a1 grados, contra el reloj desde la derecha."""
    a = np.radians(np.linspace(a0, a1, 14))
    return linea(x, y, *[(c[0] + r * np.cos(q), c[1] + r * np.sin(q)) for q in a])


def rulo(x, y, c, r, a0, vueltas):
    a = np.linspace(0, 1, 26)
    return linea(x, y, *[(c[0] + r * (1 - .86 * q) * np.cos(np.radians(a0) + q * vueltas * 2 * pi), c[1] + r * (1 - .86 * q) * np.sin(np.radians(a0) + q * vueltas * 2 * pi)) for q in a])


def punto(x, y, c, r):
    return np.hypot(x - c[0], y - c[1]) - r


def caja(x, y, c, w, h, r):
    qx, qy = np.abs(x - c[0]) - w + r, np.abs(y - c[1]) - h + r
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


G = .065                                           # media línea, en cartuchos


def signo(k, x, y):
    """El signo de uno de los veinte días, en un cartucho de -1 a 1. Devuelve la distancia al trazo, ya con su grosor."""
    s, p, u = lambda *q: linea(x, y, *q) - G, lambda c, r: punto(x, y, c, r), lambda c, r: aro(x, y, c, r) - G
    a, e = lambda c, r, a0, a1: arco(x, y, c, r, a0, a1) - G, lambda c, r, a0, v: rulo(x, y, c, r, a0, v) - G
    return np.min({
        0: lambda: [u((0, .30), .26), p((0, .30), .10), *[s((q, -.62), (q, -.22)) for q in (-.45, -.15, .15, .45)], *[p((.52 * np.cos(q), .30 + .46 * np.sin(q)), .06) for q in np.linspace(.2, 2.94, 6)]],       # imix
        1: lambda: [s((-.45, .45), (.45, .45), (.45, .20), (.16, .20), (.16, -.50), (-.16, -.50), (-.16, .20), (-.45, .20), (-.45, .45))],                                                             # ik'
        2: lambda: [a((-.30, .62), .30, 180, 360), a((.30, .62), .30, 180, 360), s((-.6, -.15), (-.3, -.40), (0, -.15), (.3, -.40), (.6, -.15)), p((-.30, .52), .09), p((.30, .52), .09)],                  # ak'bal
        3: lambda: [s((-.55, .5), (.55, -.5)), s((-.55, -.5), (.55, .5)), p((0, .52), .10), p((0, -.52), .10), p((.55, 0), .10), p((-.55, 0), .10)],                                                   # k'an
        4: lambda: [e((-.12, .05), .52, 60, 1.3), *[s((.25 + q, -.6), (.6, -.25 - q)) for q in (0, .16)], p((.45, .45), .10)],                                                                         # chikchan
        5: lambda: [s((-.6, .10), (-.05, .10)), a((-.33, .10), .27, 0, 180), s((.05, .60), (.50, .10)), p((.12, .20), .08), p((.48, .52), .08), s((-.5, -.35), (.5, -.35)), *[s((q, -.35), (q, -.6)) for q in (-.4, -.13, .13, .4)]],      # kimi
        6: lambda: [a((.05, -.05), .50, 200, 420), s((-.42, -.22), (-.55, .25)), u((-.05, -.05), .17), s((-.55, .25), (-.20, .55), (.15, .45))],                                                       # manik'
        7: lambda: [s((0, .62), (0, -.62)), s((-.62, 0), (.62, 0)), *[u((q, w), .15) for q in (-.33, .33) for w in (-.33, .33)]],                                                                      # lamat
        8: lambda: [u((0, 0), .52), u((0, 0), .24), p((0, 0), .08)],                                                                                                                                   # muluk
        9: lambda: [e((-.22, .22), .36, 0, 1.4), e((.30, -.28), .30, 180, 1.4), s((-.55, -.5), (-.1, -.5))],                                                                                           # ok
        10: lambda: [e((.05, .10), .50, 270, 1.6), *[s((q, -.62), (q, -.44)) for q in (-.45, -.22, 0, .22, .45)]],                                                                                     # chuwen
        11: lambda: [a((0, 0), .56, 20, 200), p((.18, .12), .11), s((-.1, -.35), (.42, -.35)), *[p((-.52 + .16 * q, -.12 - .09 * q), .055) for q in range(4)]],                                         # eb'
        12: lambda: [s((-.62, .18), (.62, .18)), s((-.24, .18), (-.24, -.60)), s((.24, .18), (.24, -.60)), a((0, .18), .30, 0, 180)],                                                                  # b'en
        13: lambda: [*[p((q, w), .11) for q, w in ((-.30, .32), (.30, .32), (0, .02))], a((0, -.10), .52, 200, 340), a((0, -.30), .30, 200, 340)],                                                     # ix
        14: lambda: [a((-.05, .05), .55, 60, 300), s((.22, .52), (.50, .05), (.20, -.02)), p((.02, .20), .11), s((-.10, -.30), (.30, -.24)), *[s((-.5 + .1 * q, .50 - .1 * q), (-.30 + .1 * q, .30 - .1 * q)) for q in (0, 1)]],              # men
        15: lambda: [e((0, 0), .58, 90, 2.0)],                                                                                                                                                         # kib'
        16: lambda: [e((-.15, .22), .32, 330, 1.2), a((.12, -.20), .36, 180, 400), *[p((-.45 + .14 * q, -.45 - .06 * q), .055) for q in range(4)]],                                                    # kab'an
        17: lambda: [s((-.55, .55), (.55, -.55)), s((-.55, -.55), (.55, .55)), s((-.55, .15), (-.15, .15), (-.15, .55)), s((.55, -.15), (.15, -.15), (.15, -.55))],                                    # etz'nab'
        18: lambda: [s((-.62, .32), (.10, .32)), s((-.26, .62), (-.26, .05)), *[u((q, w), .13) for q, w in ((.38, .40), (.24, -.02), (.52, -.02), (.10, -.42), (.38, -.42))]],                         # kawak
        19: lambda: [p((-.30, .22), .12), p((.30, .22), .12), u((0, -.38), .16), s((-.10, .55), (-.10, -.05)), s((.10, .55), (.10, -.05)), a((0, 0), .60, 205, 335)],                                    # ajaw
    }[k](), 0)


def glifos():
    v = (np.arange(N) + .5) / N * 2 * ORILLA - ORILLA
    X, Y = np.meshgrid(v, v)
    R, a = np.hypot(X, Y), np.arctan2(Y, X)
    d, cuando = np.full((N, N), 1.0), np.zeros((N, N))
    vuelta = (a / (2 * pi)) % 1
    frente = np.abs(((a - pi / 2) / pi + 1) % 2 - 1)                                       # 0 abajo de la rueda, 1 enfrente: el borde se cierra por los dos lados

    def pone(k, t, donde=None):
        nonlocal d
        donde = np.ones_like(d, bool) if donde is None else donde
        k = np.where(donde, k, 1.0)
        cuando[:] = np.where(k < d, t, cuando)
        d = np.minimum(d, k)

    # el k'in: la flor de cuatro pétalos
    pone(R - .024, .0 * R)
    pone(np.abs(R - .115 - .045 * np.cos(4 * a)) - .0055, .02 + .10 * vuelta, R < .2)
    pone(np.abs(R - .185) - .0050, .05 + .12 * vuelta)
    pone(np.abs(R - .215) - .0028, .08 + .12 * vuelta)
    q = np.abs(((vuelta * 40) % 1) - .5) / 40 * 2 * pi * R
    pone(np.maximum(q - .0045, np.abs(R - .200) - .012), .08 + .12 * vuelta)
    # ocho rayos en punta, con otro adentro, y entre uno y otro un rulo de humo
    g = (((vuelta * 8) % 1) - .5) / 8 * 2 * pi
    rx, ry = R * np.cos(g), np.abs(R * np.sin(g))
    for largo, base, w in ((.475, .085, .0058), (.40, .046, .0036)):
        pone(np.where(rx > .222, seg(rx, ry, (.225, base), (largo, 0)), 1.0) - w, .12 + .22 * np.clip((R - .22) / .26, 0, 1), R < .5)
    g = (((vuelta * 8 + .5) % 1) - .5) / 8 * 2 * pi
    rx, ry = R * np.cos(g), R * np.sin(g)
    sen = np.where((np.floor(vuelta * 8 + .5) % 2) > 0, 1, -1)
    pone(np.minimum(rulo(rx, ry * sen, (.385, .012), .050, 180, 1.35), seg(rx, ry * sen, (.27, 0), (.335, .012))) - .0045, .16 + .2 * np.clip((R - .22) / .26, 0, 1), (R < .47) & (R > .23))
    # la greca escalonada
    for r0, w in ((.505, .0050), (.580, .0050)):
        pone(np.abs(R - r0) - w, .22 + .26 * vuelta)
    u = ((vuelta * 36) % 1) * (2 * pi * .5425 / 36)
    paso = 2 * pi * .5425 / 36
    y = R - .5425
    pone(linea(u, y, (0, -.022), (paso * .25, -.022), (paso * .25, .0), (paso * .5, .0), (paso * .5, .022), (paso * .92, .022), (paso * .92, -.022), (paso, -.022)) - .0040, .22 + .26 * vuelta, np.abs(y) < .036)
    # los números, del 1 al 13, en puntos y rayas; y afuera los veinte días
    for i in range(20):
        a0 = 2 * pi * (i + .5) / 20
        zona = (np.abs((a - a0 + pi) % (2 * pi) - pi) < pi / 20) & (R > .59) & (R < .90)
        j = np.where(zona)
        lx = R[j] * np.sin((a[j] - a0 + pi) % (2 * pi) - pi)
        ly = R[j] * np.cos((a[j] - a0 + pi) % (2 * pi) - pi)
        k = signo((i * 7) % 20, lx / .078, (ly - .786) / .078) * .078
        k = np.minimum(k, np.abs(caja(lx, ly, (0, .786), .094, .090, .030)) - .0052)
        num = i % 13 + 1
        rayas, puntos = num // 5, num % 5
        for q in range(rayas):
            k = np.minimum(k, caja(lx, ly, (0, .612 + .021 * q), .060, .0066, .004))
        for q in range(puntos):
            k = np.minimum(k, punto(lx, ly, ((q - (puntos - 1) / 2) * .030, .612 + .021 * rayas + .003), .0088))
        t = .30 + .42 * ((i + .5) / 20) + .10 * np.clip((ly - .60) / .30, 0, 1)
        menor = k < d[j]
        cuando[j] = np.where(menor, t, cuando[j])
        d[j] = np.minimum(d[j], k)
    # el borde: 52 plumas, y la línea que dice hasta dónde
    pone(np.abs(R - .892) - .0040, .45 + .45 * frente)
    g = (((vuelta * 52) % 1) - .5) * (2 * pi / 52)
    rx, ry = R - .896, np.abs(g) * R
    ancho = .031 * np.clip(rx / .040, 0, 1) ** .7 * np.clip((.078 - rx) / .050, 0, 1) ** .6
    pone(np.where((rx > 0) & (rx < .080), np.abs(ry - ancho), 1.0) - .0030, .50 + .45 * frente)
    pone(np.where((rx > 0) & (rx < .066), ry, 1.0) - .0022, .50 + .45 * frente)
    pone(np.abs(R - .991) - .0085, .52 + .46 * frente)
    # el resplandor, y a cada punto cerca de una línea el momento de esa línea
    hay = suave(.002, -.002, d)
    luz = borron(hay, 5) * .5 + borron(hay, 18) * .9 + borron(hay, 46) * .8
    peso = borron(hay, 14) + 1e-6
    tiempo = np.where(d < .001, cuando, borron(cuando * hay, 14) / peso)
    luz = np.clip(luz, 0, 1)
    return np.stack([luz, np.clip(.5 - .5 * d / FILO, 0, 1), luz, np.clip(tiempo, 0, 1)], -1)


def borron(m, r):
    """Tres pasadas de promedio: casi una campana."""
    for _ in range(3):
        for eje in (0, 1):
            c = np.cumsum(np.concatenate([np.zeros_like(np.take(m, [0], eje)), np.pad(m, [(r, r) if e == eje else (0, 0) for e in (0, 1)], mode="edge")], eje), eje)
            n = c.shape[eje]
            m = (np.take(c, np.arange(2 * r + 1, n), eje) - np.take(c, np.arange(0, n - 2 * r - 1), eje)) / (2 * r + 1)
    return m


def motas(vano):
    L = 256
    v = (np.arange(L) + .5) / L * 2 - 1
    X, Y = np.meshgrid(v, v)
    R, a = np.hypot(X, Y), np.arctan2(Y, X)
    orilla = suave(1.0, .80, R)
    hoja = np.zeros((2 * L, 4 * L, 4))

    def pone(k, color, alfa):
        i, j = k // 4 * L, k % 4 * L
        hoja[i:i + L, j:j + L, :3] = np.broadcast_to(np.asarray(color, float)[..., None] if np.ndim(color) == 2 else np.asarray(color, float), (L, L, 3))
        hoja[i:i + L, j:j + L, 3] = np.clip(alfa, 0, 1) * orilla
    # el destello: un punto que quema, su velo, y rayos finos y desparejos como los que hace el ojo
    rayos = np.zeros_like(R)
    for q, (ang, largo, fuerza) in enumerate(((.12, .95, .8), (1.50, .70, .55), (2.62, .50, .35), (.80, .42, .30), (2.10, .60, .28))):
        s, t = X * np.cos(ang) + Y * np.sin(ang), Y * np.cos(ang) - X * np.sin(ang)
        rayos += fuerza * np.exp(-(t / (.012 + .020 * np.clip(1 - np.abs(s) / largo, 0, 1))) ** 2) * np.clip(1 - np.abs(s) / largo, 0, 1) ** 2.2
    luz = 1.25 * np.exp(-(R / .10) ** 2) + .38 * np.exp(-(R / .24) ** 1.3) + .45 * rayos * (1 - .85 * np.exp(-(R / .16) ** 2))
    pone(0, np.ones_like(R), 1 - np.exp(-1.25 * luz))      # sin tope: con él, el medio salía como un rombo blanco
    for k, s in ((1, 3), (2, 8)):                  # polvo: nube con sus grumos y hebras
        n = ruido(X * 2.6 + 9 + .8 * ruido(X * 3 + 5, Y * 3, s + 40), Y * 2.6 + 4, s, 6)
        f = ruido(X * 9 + 3, Y * 9 + 7, s + 1, 4)
        pone(k, .55 + .75 * (n - .3) + .25 * (f - .5), suave(.98, .10, R + .95 * (n - .5)) ** 1.6 * (.55 + .9 * (n - .25)) * (.8 + .4 * f))
    # plumas: el cañón claro, el plumón suelto en la raíz, las barbas al sesgo y con cortes hasta el medio. La clara se tiñe de su color en poder_kukulcan.gd
    for k, sem, ancho, c0, c1 in ((3, 77, .34, (.01, .16, .10), (.07, .62, .34)), (4, 91, .40, (.55, .52, .48), (1.0, .98, .94))):
        S, q = (Y + .94) / 1.88, (X + .13 * np.sin(Y * 2.6 + .4)) / ancho
        a = np.abs(q)
        lado = np.where(q > 0, 1, 0)
        borde = np.clip(S / .16, 0, 1) ** .6 * np.clip((1 - S) / .42, 0, 1) ** .55
        v = S * 9 - a * 2.4                                         # los mechones: van para afuera y para la punta
        m = v + .35 * (dado(np.floor(v), lado, sem) - .5)
        corte = np.abs((m % 1) - .5) * 2
        hondo = dado(np.floor(m), lado, sem + 2)
        abre = suave(1 - .55 * suave(.55 - .45 * hondo, 1.0, a), 1.02 - .30 * suave(.55 - .45 * hondo, 1.0, a), corte) * (a > .12)
        fina = .5 + .5 * np.cos(2 * pi * (S * 46 - a * 12))
        plumon = suave(.34, .16, S) * (.45 + .55 * ruido(S * 30, q * 9, sem + 5, 3))
        vane = suave(borde + .015, borde - .035, a * (1 + .10 * dado(np.floor(m), lado, sem + 3))) * (1 - abre) * (1 - .55 * suave(.30, .14, S) * (1 - plumon)) * suave(.10, .15, S)
        canon = suave(.075, .035, a) * suave(.0, .02, S) * suave(.97, .80, S)
        t = suave(.12, .75, S)[..., None]
        c = np.array(c0) * (1 - t) + np.array(c1) * t
        c = c * (.62 + .30 * fina + .35 * dado(np.floor(m), lado, sem + 4) - .25 * a)[..., None]
        if k == 3:
            c = c * (1 - .6 * suave(.5, 1, a)[..., None]) + np.array((.02, .36, .48)) * .6 * suave(.5, 1, a)[..., None]
        c = c * (1 - .8 * canon[..., None]) + np.array((.93, .88, .66)) * .8 * canon[..., None]
        pone(k, np.clip(c, 0, 1), np.maximum(vane, canon))
    n = ruido(X * 5 + 2, Y * 5 + 8, 21, 4)
    pone(5, np.ones_like(R), suave(.42, .05, R + .6 * (n - .5)) + .30 * np.exp(-(R / .35) ** 1.4))      # la brasa
    # el filamento: tres hebras que se trenzan, a lo largo de Y. Se repite de punta a punta
    t = Y * pi
    heb = sum(np.exp(-((X - .30 * np.sin(t * w + f)) / (.045 + .03 * np.sin(t + f) ** 2)) ** 2) * z for w, f, z in ((1, 0, .8), (1, 2.1, .7), (2, 4.2, .5)))
    hoja[L:2 * L, 2 * L:3 * L, :3] = 1
    hoja[L:2 * L, 2 * L:3 * L, 3] = np.clip((heb + .35 * np.exp(-(X / .38) ** 2)) * suave(.98, .5, np.abs(X)), 0, 1)
    n = ruido(X * 1.6 + 30, Y * 3.2 + 4, 33, 6)
    pone(7, .7 + .5 * n, suave(1, .15, np.abs(X) + .5 * (n - .5)) * suave(1, .3, np.abs(Y)) * suave(.35, .75, n))
    return hoja


def pintar(vano):
    D.guardar(D.T.lienzo.SALIDA / "kukulcan_glifos_color.png", glifos())
    D.guardar(D.T.lienzo.SALIDA / "kukulcan_motas_color.png", motas(vano))
