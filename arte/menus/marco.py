"""Lo que arma las hojas de piedra clara: la losa del fondo (16:9), la piedra que se repite de las placas y los botones, las cuatro esquinas rojas con su
espiral, la placa de «Comenzar» suelta y apretada, la placa oscura del idioma y su globo. Las formas salen de SPG-BSC, START-U y LANGUAGE del original.
construir.sh marco:esquinas hace sólo eso (hoja, losa, esquinas, placas, globo). GPL-3.0-or-later. Parte de 7k-moderno."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from taller import *                              # noqa: E402,F403

CLARA = [(112, 102, 87), (162, 151, 134), (204, 194, 176), (228, 219, 203), (244, 237, 223)]
ORO = [(66, 30, 8), (140, 78, 20), (212, 138, 42), (246, 190, 84), (255, 228, 150)]
quiero = [a for a in sys.argv[sys.argv.index("--") + 1:] if a != "marco"]


def toca(que):
    return not quiero or que in quiero or que + "_chico" in quiero


def hoja():
    """Caliza picada a cincel, con sus poros, sus manchas de agua y alguna raja. Sin nada fuerte al medio: ahí se lee."""
    u = U / 3 if "hoja_chico" in quiero else U
    p = Pieza(-400 / 3, 0, 2800 / 3, 600, 7201, u)
    fino, medio, grande, ancho = p.r(.75), p.r(1.3), p.r(2.0), p.r(2.6)
    m1, m2 = p.banda(5.2, .5), p.banda(2.5, .45)
    poros = suave(1.25, 2.3, p.banda(3.8, .5)) * suave(-.6, 1.0, grande)
    orilla = np.minimum(np.minimum(p.X - p.x1, 2800 / 3 - p.X), np.minimum(p.Y, 600 - p.Y))
    rajas = suave(.030, .0, np.abs(p.r(1.75, corte=.004))) * suave(.75, 1.6, p.r(2.0)) * suave(150, 60, orilla)
    z = 1.5 * ancho + .55 * grande + .55 * p.planos(80, .10) - .5 * p.planos(52, .10) + .30 * p.planos(19, .16)
    z = z + .26 * np.tanh(1.3 * m1) + .20 * np.tanh(1.2 * m2) + .12 * medio + .05 * fino - 1.0 * poros - 1.9 * rajas
    c = rampa(.57 + .06 * grande + .06 * medio + .045 * fino + .05 * m1 - .07 * suave(.2, 1.8, ancho), CLARA)
    c = mez(c, c * rgb(238, 214, 176), suave(.2, 1.8, p.r(1.9)) * .60)          # manchas pardas
    c = mez(c, c * rgb(206, 212, 218), suave(.4, 1.9, p.r(2.1)) * .55)          # y grises
    c = mez(c, rgb(70, 60, 48), np.clip(poros * .55 + rajas * .8, 0, 1))
    c = c * (.80 + .20 * suave(0, 170, orilla))[..., None]
    p.capa(np.full(z.shape, 9.0, f32), z, c, .82 - .10 * n01(medio))
    p.gastar(filo=.42, mugre=.62, radio=1.1, tono=(255, 250, 238))
    foto(p, "hoja_chico" if u < U else "hoja", sombra=False, cada=1 if u < U else 2, fino=None if u < U else p.z - borrosa(p.z, 1.6), muestras=64, sol=3.5, mundo=1.05, exposicion=.15)


def losa():
    """La piedra pulida de placas, solapas y botones: se repite cada 284 puntos en las dos direcciones. Sale sin alumbrar: el color, y el relieve
    (la normal en rojo y verde, la altura en azul) para que la alumbre losa.gdshader."""
    lado = 1024 / U
    p = Pieza(0, 0, lado, lado, 7210)
    fino, medio, grande = p.r(.8), p.r(1.35), p.r(1.9, corte=.006)
    m1, m2 = p.banda(4.4, .45), p.banda(2.0, .4)
    poros = suave(1.5, 2.6, p.banda(3.0, .5))
    vetas = suave(.05, 0, np.abs(p.r(1.8, corte=.008))) * suave(.3, 1.3, p.r(1.9))
    z = .16 * np.tanh(m1) + .12 * np.tanh(m2) + .10 * medio + .035 * fino - .45 * poros - .25 * vetas
    c = rampa(.68 + .030 * grande + .045 * medio + .035 * fino + .035 * m1, [(108, 104, 97), (156, 152, 144), (198, 194, 185), (223, 219, 210), (241, 238, 230)])
    c = mez(c, c * rgb(248, 240, 226), suave(.2, 1.7, p.r(1.5)) * .5)
    c = mez(c, rgb(104, 92, 76), np.clip(poros * .45 + vetas * .30, 0, 1))
    guardar("losa", c)
    gx, gy = ((np.roll(z, -1, e) - np.roll(z, 1, e)) * U / 2 for e in (1, 0))
    guardar("losa_relieve", np.dstack([.5 - gx * .5, .5 - gy * .5, np.clip(.5 + z * .55, 0, 1)]))
    print("LISTA losa")


def esquinas(clara=False):
    """El esmalte rojo tajeado, con los nervios de oro y la espiral. Clara, en piedra: las de las hojas del final (RESULTS)."""
    M = 84                                        # de cada imagen; la punta del marco queda en 0, 0 y todo empieza en 1,5
    for nombre, ex, ey in (("arriba_izq", 1, 1), ("arriba_der", -1, 1), ("abajo_izq", 1, -1), ("abajo_der", -1, -1)):
        p = Pieza(0, 0, M, M, 7220)
        X, Y = p.X if ex > 0 else M - p.X, p.Y if ey > 0 else M - p.Y
        fino, medio, grande = p.r(.8), p.r(1.35), p.r(1.9)
        cx, cy, R = 45.5, 24.0, 22.6              # el centro de la espiral
        abajo = curva([(40.5, 46.4), (33, 46), (25, 49), (17.5, 55), (11.5, 63), (8.6, 72.5)], 24)
        borde = [(1.5, 1.5), (74, 1.5)] + [tuple(q) for q in curva([(74, 1.5), (69.4, 5.6), (66.8, 11.2), (67.4, 17.0)], 16)] + [(cx, cy)] + [tuple(q) for q in abajo] + [(1.5, 72.5)]
        d = np.maximum(poligonos(X, Y, [borde]), circulo(X, Y, cx, cy, R))
        # los nervios: el contorno, la espiral y el recuadro de la izquierda
        r, a = np.hypot(X - cx, Y - cy), np.arctan2(Y - cy, X - cx)
        PASO, VUELTAS = 6.1, 3.0
        t = (a + 2.4) / (2 * math.pi) % 1
        k = np.clip(np.round(r / PASO - t), 0, VUELTAS)
        espira = np.abs(r - (k + t) * PASO)
        espira = np.where((k + t) * PASO > R - 1.6, 9, espira)
        aro = np.abs(R - 1.1 - r)
        cuadro = poligonos(X, Y, [[(7.6, 7.6), (23.0, 7.6)] + [tuple(q) for q in curva([(23.0, 7.6), (19.6, 15), (18.6, 24), (20.4, 33), (24.0, 39)], 16)] + [tuple(q) for q in curva([(24, 39), (17, 42.5), (11.5, 47.5), (7.6, 53.5)], 14)]])
        nervio = np.minimum.reduce([np.abs(d - 1.15), espira, np.where(r > R - 4, aro, 9), np.abs(cuadro - .9)])
        nervio = np.where(d > 0, nervio, 9) + .10 * medio
        oro = suave(1.22, 1.02, nervio)
        lomo = np.sqrt(np.clip(1 - (nervio / 1.22) ** 2, 0, 1))
        golpes = p.planos(4.5, .3)
        # el esmalte, comido en los bordes: abajo se ve la piedra
        salta = suave(1.45, 1.75, p.r(1.25) + .35 * suave(3.0, 1.2, nervio) + .25 * p.r(.8)) * (1 - oro)
        rojo = rampa(.50 + .09 * grande + .07 * medio + .04 * fino, [(42, 10, 1), (100, 32, 3), (154, 60, 6), (188, 84, 16), (214, 122, 44)])
        rojo = mez(rojo, rampa(.45 + .1 * medio, CLARA), salta * .85)
        if clara:
            rojo = rampa(.36 + .09 * grande + .08 * medio + .05 * fino, [(92, 76, 46), (142, 122, 80), (184, 164, 118), (214, 198, 156), (236, 224, 190)])
        c = np.where(oro[..., None] > .5, rampa(.55 + .06 * medio + .04 * fino + .10 * (lomo - .6), ORO), rojo)
        z = 2.6 * redondo(d, 1.0) + 1.9 * lomo * (oro > 0) + .10 * medio + .10 * golpes * oro - .55 * salta - .35 * suave(1.2, 3.0, nervio) * (1 - oro)
        p.capa(d, z + .4, c, np.where(oro > .5, .26 + .07 * n01(medio), .40 + .12 * n01(medio) + .35 * salta), (oro > .5) * 1.0)
        p.gastar(filo=.40, mugre=.75, radio=.8, tono=(255, 238, 190))
        foto(p, f"esquina_{'clara_' if clara else ''}{nombre}", muestras=128, sol=3.4, mundo=1.05)


def placas():
    """La de «Comenzar» y «Cancelar»: 165 x 46, con su filete de oro, el marco de piedra gris y la piedra parda adentro. Y la oscura, de 155 x 39."""
    GRIS = [(44, 43, 41), (82, 80, 76), (124, 121, 115), (160, 156, 148), (196, 192, 183)]
    PARDA = [(78, 66, 50), (126, 110, 88), (168, 152, 126), (200, 186, 160), (226, 214, 192)]
    for nombre, hundida in (("placa", 0), ("placa_hundida", 1)):
        p = Pieza(-3, -3, 168, 49, 7230)
        fino, medio, grande, grano = p.r(.8), p.r(1.35), p.r(1.9), p.banda(3.0, .5)
        afuera = caja(p.X, p.Y, 0, 0, 165, 46, 1.2) + .10 * medio
        piel = .16 * np.tanh(grano) + .10 * medio + .05 * fino
        filete = np.sqrt(np.clip(1 - ((afuera - 1.0) / 1.0) ** 2, 0, 1))
        p.capa(afuera, .6 + 1.3 * filete - 6 * (afuera > 2.4), rampa(.56 + .06 * medio + .04 * fino, ORO), .27 + .06 * n01(medio), 1.0)
        d = caja(p.X, p.Y, 2.6, 2.6, 162.4, 43.4, 1.0) + .12 * medio
        p.capa(d, 1.2 + 3.0 * redondo(d, 1.6) + piel - 9 * suave(3.6, 5.8, d), rampa(.46 + .07 * grande + .07 * medio + .05 * fino, GRIS), .62 + .1 * n01(medio))
        d = caja(p.X, p.Y, 8.6, 8.6, 156.4, 37.4, 2.0) + .16 * medio
        alto = 1.5 + 2.6 * redondo(d, 3.2) if not hundida else .4 + .5 * redondo(d, 1.2)
        p.capa(d, alto + 1.4 * piel - .5 * suave(1.6, 2.6, p.banda(2.6, .5)), rampa(.50 - .10 * hundida + .07 * grande + .07 * medio + .06 * fino + .04 * grano, PARDA), .60 + .1 * n01(medio))
        m = suave(9.6, 7.8, np.where(d > -9, d + 8.6, 0)) * (d < 0) * (d > -1.0)
        p.col = p.col * (1 - .85 * np.clip(m, 0, 1))[..., None]
        p.gastar(filo=.45, mugre=.80, radio=1.0)
        foto(p, nombre, muestras=128, sol=3.4, mundo=.95)
    for nombre, hundida in (("placa_oscura", 0), ("placa_oscura_hundida", 1)):
        p = Pieza(-3, -3, 158, 42, 7233)
        fino, medio, grande, grano = p.r(.8), p.r(1.35), p.r(1.9), p.banda(3.2, .5)
        afuera = caja(p.X, p.Y, 0, 0, 155, 39, 1.6) + .12 * medio
        filete = np.sqrt(np.clip(1 - ((afuera - 1.2) / 1.2) ** 2, 0, 1))
        p.capa(afuera, .5 + 1.5 * filete - 12 * (afuera > 2.8), rampa(.42 + .07 * medio + .05 * fino, [(40, 40, 41), (80, 80, 80), (126, 125, 122), (172, 170, 165), (214, 212, 206)]), .30 + .08 * n01(medio), .9)
        d = caja(p.X, p.Y, 2.3, 2.3, 152.7, 36.7, 1.2) + .12 * medio
        alto = .5 + (.4 if hundida else 1.3) * redondo(d, 2.4)
        p.capa(d, alto + .22 * np.tanh(grano) + .16 * medio + .05 * fino, rampa(.10 - .06 * hundida + .06 * grande + .07 * medio + .05 * fino + .05 * grano, [(14, 14, 14), (28, 27, 27), (46, 45, 44), (70, 68, 65), (104, 101, 95)]), .58 + .1 * n01(medio))
        p.gastar(filo=.45, mugre=.70, radio=1.0)
        foto(p, nombre, muestras=128, sol=3.6, mundo=1.0)


TIERRAS = [                                       # latitud y longitud, a mano y a ojo: el globo mide 31 puntos
    [(71, -160), (70, -130), (73, -95), (62, -78), (58, -65), (47, -56), (44, -67), (35, -76), (25, -81), (30, -90), (22, -98), (21, -87), (16, -88), (9, -80), (15, -97), (23, -110), (34, -120), (48, -125), (58, -137), (60, -150), (56, -162), (66, -167)],
    [(12, -72), (10, -62), (1, -50), (-7, -35), (-22, -41), (-34, -54), (-42, -64), (-54, -69), (-46, -75), (-18, -71), (-5, -81), (6, -77)],
    [(82, -50), (76, -20), (60, -43), (76, -70)],
    [(36, -6), (44, -9), (44, -1), (49, -4), (54, 8), (58, 8), (57, 11), (54, 18), (60, 25), (66, 22), (57, 16), (58, 6), (62, 5), (71, 25), (68, 45), (73, 70), (77, 105), (72, 140), (66, 178), (60, 160), (45, 137), (38, 127), (30, 122), (21, 108), (9, 106), (2, 103), (16, 96), (22, 90), (8, 77), (23, 68), (25, 57), (13, 44), (30, 34), (37, 36), (40, 26), (37, 22), (45, 13), (38, 16), (44, 8), (37, -2)],
    [(35, -6), (37, 10), (32, 20), (31, 32), (12, 43), (11, 51), (-5, 40), (-20, 35), (-34, 26), (-34, 18), (-17, 12), (4, 9), (5, -7), (14, -17), (28, -12)],
    [(58, -5), (50, -5), (51, 1), (57, -2)],
    [(-12, 131), (-11, 142), (-25, 153), (-38, 147), (-32, 133), (-34, 116), (-22, 114)],
    [(-15, 50), (-25, 47), (-16, 44)],
]


def globo():
    """El mundo, en bronce y piedra: mares de verdigrís y tierras de oro, metido en su hueco."""
    p = Pieza(0, 0, 40, 40, 7240, U * 2)
    fino, medio = p.r(.8), p.r(1.35)
    r = np.hypot(p.X - 20, p.Y - 20)
    R = 15.6
    x, y = (p.X - 20) / R, -(p.Y - 20) / R
    zz = np.sqrt(np.clip(1 - x * x - y * y, 0, 1))
    inc = math.radians(30)                         # con Europa y África al medio
    lat = np.degrees(np.arcsin(np.clip(y * math.cos(inc) + zz * math.sin(inc), -1, 1)))
    lon = np.degrees(np.arctan2(x, zz * math.cos(inc) - y * math.sin(inc))) + 8
    tierra = tierra_firme(TIERRAS, lon + 1.4 * medio, lat + 1.4 * p.r(1.35))
    t = suave(-.7, .7, tierra)
    # el hueco oscuro, su aro y la bola
    p.capa(19.4 - r, .2 + 1.6 * np.exp(-((r - 18.3) / .8) ** 2), rampa(.42 + .08 * medio + .3 * np.exp(-((r - 18.3) / .7) ** 2), [(8, 8, 8), (26, 25, 24), (70, 68, 64), (130, 127, 120), (190, 187, 180)]), .5, .3)
    mar = rampa(.48 + .07 * medio + .05 * fino, [(6, 34, 40), (14, 70, 76), (28, 112, 112), (66, 156, 146), (130, 200, 186)])
    suelo = rampa(.50 + .10 * medio + .06 * fino, [(60, 44, 14), (112, 88, 30), (160, 134, 58), (200, 176, 98), (232, 214, 150)])
    linea = suave(.55, .0, np.minimum(np.abs((lat + 15) % 30 - 15) / 1.6, np.abs((lon + 15) % 30 - 15) * np.cos(np.radians(lat)) / 1.6)) * (1 - t) * .35
    p.capa(R - r, 1.0 + 11 * zz + .55 * t + .06 * medio, mez(mar, suelo, t) * (1 - .4 * linea)[..., None], .26 + .16 * t, .35 + .25 * t)
    p.gastar(filo=.35, mugre=.55, radio=.6)
    foto(p, "globo", muestras=160, sol=3.4, mundo=1.0)


def esquinas_claras():
    esquinas(True)


def chicos():
    """Lo dorado de una barra: el tramo que se corre (se estira por el medio) y las flechas de las puntas."""
    for nombre, w, h in (("barra", 15, 45), ("flecha_arriba", 15, 16), ("flecha_abajo", 15, 16)):
        p = Pieza(-1, -1, w + 1, h + 1, 7250)
        fino, medio, golpes = p.r(.8), p.r(1.35), p.planos(5, .2)
        rayas = p.r(.6, ax=6)
        d = caja(p.X, p.Y, 0, 0, w, h, 1.4) + .10 * medio
        z = .6 + 2.4 * redondo(d, 2.6) + .10 * golpes + .05 * medio
        c = rampa(.56 + .07 * medio + .04 * fino + .03 * rayas, ORO)
        if nombre != "barra":
            y = p.Y if nombre == "flecha_arriba" else h - p.Y
            f = poligonos(p.X, y, [[(w / 2, 4.2), (w - 3.6, 11.2), (3.6, 11.2)]])
            z, c = z - 1.1 * suave(-.4, .7, f), mez(c, rgb(26, 14, 4), suave(-.2, .5, f) * .9)
        p.capa(d, z, c, .30 + .08 * n01(medio) + .05 * n01(rayas), 1.0)
        p.gastar(filo=.4, mugre=.7, radio=.8, tono=(255, 236, 170))
        foto(p, nombre, muestras=128, sol=3.4, mundo=1.05)


def perilla():
    """La de los volúmenes: una bola de oro bruñida, con las manchas pardas del original (SLIDBALL)."""
    p = Pieza(-3, -3, 27, 27, 7251, U * 1.5)
    fino, medio, manchas = p.r(.8), p.r(1.35), p.r(1.1, corte=.16)
    r = np.hypot(p.X - 12, p.Y - 12)
    pardo = suave(.35, 1.5, manchas + .35 * medio)
    color = mez(rampa(.60 + .07 * medio + .05 * fino, ORO), rgb(104, 58, 14), .72 * pardo)
    p.capa(12 - r, 1.5 + 10 * np.sqrt(np.clip(1 - (r / 12.1) ** 2, 0, 1)) + .07 * medio - .12 * pardo + .05 * p.planos(3, .3), color, .20 + .16 * pardo + .05 * n01(medio), 1.0)
    p.gastar(filo=.15, mugre=.45, radio=.8, tono=(255, 236, 170))
    foto(p, "perilla", muestras=192, sol=3.4, mundo=1.05)


for que in (losa, esquinas, esquinas_claras, placas, globo, chicos, perilla, hoja):
    if toca(que.__name__):
        que()
