"""Los materiales propios del pueblo chino: una función por franja de datos.py, con el mismo nombre. La semilla es de cada una y no se cambia: así,
retocar una no mueve las demás. arte/etnias/construir.sh china texturas:canal repinta una sola. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import numpy as np

import pinturas as P
from lienzo import G, cuadricula, f32, material, mez, n01, rampa, rgb, ruido, suave, tam
from pintar_madera import _veta

COLUMNAS = 40            # de teja en los 2048 píxeles: lo sabe también partes.py
HILADA = 40              # cuánto se ve de cada teja, en píxeles
# Medidos en los doce dibujos del juego: la canal va de (68,4,0) a (108,32,12), y la tapa, de (140,61,25) a (199,96,17) con brillos de (178,132,90)
HONDA = [(33, 10, 8), (54, 16, 11), (78, 27, 17), (102, 43, 26)]
CLARA = [(73, 27, 16), (108, 43, 22), (138, 63, 30), (168, 99, 55)]
OCRE = [(140, 106, 66), (182, 146, 98), (208, 176, 128), (226, 202, 160)]


@material(6001)
def canal(L):
    """Las canales: anchas y cóncavas, cada una montada sobre la de abajo. La tapa va modelada sobre el borde de cada columna."""
    h, w = tam("canal")
    Y, X = cuadricula(h, w)
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.4), ruido(h, w, 2.0)
    x = X * COLUMNAS / w
    col, dx = np.floor(x).astype(int) % COLUMNAS, (x % 1) * 2 - 1          # 0 = el fondo de la canal, +-1 = debajo de la tapa
    y = Y / HILADA + G.uniform(-.07, .07, COLUMNAS)[col] + .16 * dx * dx
    fil, dy = np.floor(y).astype(int), y % 1
    ton = G.normal(0, .13, (COLUMNAS, 64))[col, fil % 64]
    c = rampa(.46 + ton + .10 * medio + .05 * fino + .06 * gde, HONDA)
    c *= (1 - .50 * suave(.13, .0, dy))[..., None] * (1 + .18 * suave(.80, .97, dy))[..., None] * (1 - .30 * suave(.45, .85, np.abs(dx)))[..., None]
    c = mez(c, rgb(96, 88, 52) * (.8 + .3 * n01(fino))[..., None], suave(1.7, 2.8, gde + .6 * medio) * .35)
    L.poner("canal", c, 5.5 * dx * dx + 4.6 * dy + .5 * medio + .3 * fino, .82 + .08 * n01(gde), fuerza=.85, ao=1.0, radio=6, filo=.12, mugre=.30)


@material(6002)
def lomera(L):
    """Media caña de teja, de 64 píxeles de largo, y su junta."""
    h, w = tam("lomera")
    Y, X = cuadricula(h, w)
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.3), ruido(h, w, 1.9, ax=3)
    n = w // 64
    k, dx = np.floor(X / 64).astype(int) % n, (X / 64) % 1
    c = rampa(.56 + G.normal(0, .14, n)[k] + .09 * medio + .05 * fino, CLARA)
    j = suave(.060, .015, np.minimum(dx, 1 - dx))
    c = c * (1 - .42 * j)[..., None] * (1 + .10 * suave(.72, .94, dx))[..., None]
    c = mez(c, rgb(206, 170, 120), suave(1.2, 2.2, gde + .5 * medio) * .45)          # donde el sol la lavó
    L.poner("lomera", c, 2.6 * dx - 3.0 * j + .5 * medio + .3 * fino, .80 + .1 * n01(gde), fuerza=.8, ao=.8, radio=5, filo=.10, mugre=.2)


@material(6003)
def caballete(L):
    """Tejas chatas apiladas entre dos fajas de cal vieja, ocre: la línea clara que en los dibujos marca la cumbrera y las limatesas."""
    h, w = tam("caballete")
    Y, X = cuadricula(h, w)
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.4), ruido(h, w, 1.9, ax=3)
    y = (Y + .8 * medio) / h
    c = rampa(.60 + .10 * medio + .05 * fino + .08 * gde, OCRE)
    teja = suave(.24, .28, y) * suave(.72, .68, y)
    f, dy = np.clip(((y - .26) / .147).astype(int), 0, 2), ((y - .26) / .147) % 1
    n = w // 64
    xx = X + np.array([0, 31, 12])[f]
    k, dx = np.floor(xx / 64).astype(int) % n, (xx / 64) % 1
    q = rampa(.42 + G.normal(0, .14, (3, n))[f, k] + .08 * medio, CLARA)
    hondo = suave(.70, .92, dy) + .6 * suave(.05, .015, np.minimum(dx, 1 - dx))
    q = q * (1 - .60 * np.clip(hondo, 0, 1))[..., None]
    c = mez(c, q, teja)
    c = mez(c, rgb(96, 82, 58), suave(.9, 2.0, gde + .6 * medio) * .40)
    L.poner("caballete", c, 4 * (1 - teja) - 3 * hondo * teja + .5 * medio + .3 * fino, .82, fuerza=.8, ao=.9, radio=5, filo=.10, mugre=.30)


ROJO = [(74, 24, 16), (106, 34, 22), (132, 47, 31), (156, 74, 52)]         # óxido de hierro en aceite de tung: tira a pardo, no a bandera


def _pintada(h, w, semi, colores=ROJO, gasto=1.55):
    """Madera pintada: la veta se adivina, y en los cantos la pintura saltó y se ve la madera gris."""
    alt, t, gr = _veta(h, w, semi)
    medio, gde, fino = ruido(h, w, 1.4), ruido(h, w, 1.9, ax=4), ruido(h, w, .8, ax=3)
    c = rampa(.50 + (t - .5) * .35 + .12 * gde + .05 * medio, colores)
    pel = suave(gasto, gasto + .5, gde * .7 + medio * .7 + .35 * fino)
    c = mez(c, rampa(t, [(84, 66, 52), (134, 110, 88), (172, 150, 124)]), pel * .85)
    return c, alt * .35 - 1.2 * pel, gr


@material(6004)
def laca(L):
    h, w = tam("laca")
    c, alt, gr = _pintada(h, w, 1.1)
    c = mez(c, rgb(40, 14, 10), gr * .55)
    L.poner("laca", c, alt, .62, fuerza=.55, ao=.9, radio=4, filo=.14, mugre=.25)


def _enrejado(X, Y, paso, grueso):
    """Cuadrícula derecha, de listones a media madera: la que más se ve en las casas de la pintura de la época."""
    q = lambda v: suave(grueso + .8, grueso - .4, np.abs((v % paso) - paso / 2))
    return np.maximum(q(X), q(Y))


@material(6005)
def reja(L):
    """Ventanas de 128 píxeles: marco pintado, listones y el papel aceitado, azulado a la sombra como en el dibujo."""
    h, w = tam("reja")
    Y, X = cuadricula(h, w)
    mad_, alt, gr = _pintada(h, w, 1.0, [(66, 26, 18), (96, 36, 24), (122, 50, 32), (146, 74, 48)])
    medio, gde = ruido(h, w, 1.5), ruido(h, w, 2.0)
    x, k = X % 128, (X // 128).astype(int) % 16
    marco = suave(9.0, 7.6, np.minimum(np.minimum(x, 127 - x), np.minimum(Y, h - 1 - Y)))
    parante = suave(4.2, 3.0, np.abs(x - 63.5))
    barras = suave(2.7, 1.8, np.abs((x - 8) % 14 - 7))                            # unas, de barrotes parados
    barras = np.maximum(barras, suave(3.0, 2.0, np.abs(Y - h * .5)))
    lista = np.where((k % 3 == 1), barras, _enrejado(x - 8, Y - 8, 16, 1.9))
    m = np.maximum(np.maximum(marco, parante), lista)
    hoja = G.uniform(.92, 1.04, 16)[k]
    pap = rgb(214, 216, 206) * (hoja * (1 + .03 * medio + .04 * gde))[..., None]
    pap = mez(pap, pap * rgb(226, 200, 160), suave(.8, 2.2, gde + .5 * medio) * .6)
    roto = suave(1.75, 1.90, ruido(h, w, 1.2, corte=.01) + .3 * gde)
    pap = mez(pap, rgb(34, 30, 28), roto)
    L.poner("reja", mez(pap, mad_, m), 5 * marco + 3 * parante + 2.2 * lista + alt * m - 2 * roto, .85, fuerza=.7, ao=1.0, radio=5, mugre=.25)


@material(6006)
def puertas(L):
    """Hojas de 64 píxeles: arriba, enrejado; una faja al medio, y abajo el tablero liso."""
    h, w = tam("puertas")
    Y, X = cuadricula(h, w)
    c, alt, gr = _pintada(h, w, 1.0, [(66, 24, 16), (98, 34, 22), (128, 48, 30), (152, 72, 46)], 1.7)
    medio = ruido(h, w, 1.5)
    x, y = X % 64, Y / h
    marco = suave(6.4, 5.2, np.minimum(np.minimum(x, 63 - x), np.minimum(Y, h - 1 - Y)))
    for f in (.56, .68):
        marco = np.maximum(marco, suave(4.4, 3.2, np.abs(Y - f * h)))
    arriba = (y < .56).astype(f32)
    lista = _enrejado(x - 6, Y - 6, 13, 1.6) * arriba
    adentro = rgb(150, 142, 122) * (1 + .06 * medio)[..., None] * (1 - .35 * suave(.0, .5, y))[..., None]
    tablero = c * (.82 + .06 * medio)[..., None]
    q = mez(tablero, adentro, arriba)
    m = np.maximum(marco, lista)
    q = mez(q, c, m)
    junta = suave(1.6, .5, np.minimum(x, 63 - x))
    L.poner("puertas", mez(q, rgb(24, 12, 9), junta * .9), 4.5 * marco + 2.0 * lista - 5 * junta + alt, .72, fuerza=.7, ao=1.0, radio=5, filo=.10, mugre=.30)


@material(6007)
def ladrillo_gris(L):
    """Ladrillo cocido con humo, gris: el zócalo de una casa de teja."""
    P.bloques(L, "ladrillo_gris", [(98, 98, 94), (128, 128, 122), (152, 152, 145), (178, 177, 168)], alto=16, ancho=44, junta=(168, 160, 142), hondo=2.6, canto=2.6, tono=.20)


@material(6015)
def losa(L):
    """Piedra clara picada a cincel, gastada de pisarla."""
    h, w = tam("losa")
    fino, medio, gde, raya = ruido(h, w, .7), ruido(h, w, 1.4), ruido(h, w, 2.0, ax=3), ruido(h, w, .9, ax=.4, ay=5)
    c = rampa(.58 + .10 * medio + .07 * fino + .08 * gde, [(118, 112, 98), (152, 146, 130), (184, 178, 162), (206, 200, 186)])
    c = mez(c, rgb(112, 100, 78), suave(.7, 2.0, gde + .7 * medio) * .45)
    L.poner("losa", c, .8 * medio + .5 * fino + .6 * raya, .88, fuerza=.7, ao=.8, radio=4, filo=.10, mugre=.20)


@material(6008)
def matas(L):
    """Hojas chicas y apretadas, con el brote nuevo más claro en las puntas."""
    h, w = tam("matas")
    Y, X = cuadricula(h, w)
    alto, tono = np.zeros((h, w), f32), np.zeros((h, w), f32)
    for k in range(1500):
        cx, cy, an, l, t = G.uniform(0, w), G.uniform(0, h), G.uniform(0, 6.28), G.uniform(8, 14), G.uniform(-.16, .16)
        x0, x1, y0, y1 = (int(v) for v in (max(0, cx - 15), min(w, cx + 15), max(0, cy - 15), min(h, cy + 15)))
        dx, dy = X[y0:y1, x0:x1] - cx, Y[y0:y1, x0:x1] - cy
        a, b = dx * math.cos(an) + dy * math.sin(an), -dx * math.sin(an) + dy * math.cos(an)
        d = 1 - (a / l) ** 2 - (b / (l * .42)) ** 2
        z = np.where(d > 0, 1 + k / 260 + .5 * np.sqrt(np.clip(d, 0, 1)), 0)
        g = z > alto[y0:y1, x0:x1]
        nervio = suave(1.2, .3, np.abs(b))
        tono[y0:y1, x0:x1] = np.where(g, .40 + t + .26 * k / 1500 + .10 * np.sign(b) * .5 + .12 * nervio, tono[y0:y1, x0:x1])
        alto[y0:y1, x0:x1] = np.where(g, z, alto[y0:y1, x0:x1])
    c = rampa(np.where(alto > .1, tono, .08), [(20, 40, 20), (44, 82, 36), (84, 126, 52), (150, 178, 84)])
    L.poner("matas", c, 1.7 * alto, .70, fuerza=.8, ao=1.0, radio=5, mugre=.35)


@material(6009)
def sauce(L):
    """Una rama que cuelga: hojas finas y largas, casi paralelas, sobre lo oscuro."""
    h, w = tam("sauce")
    Y, X = cuadricula(h, w)
    alto, tono = np.zeros((h, w), f32), np.zeros((h, w), f32)
    for k in range(520):
        cx, cy, l, t = G.uniform(0, w), G.uniform(0, h), G.uniform(18, 32), G.uniform(-.16, .16)
        an = G.uniform(-.42, .42)
        dx, dy = X - cx, Y - cy
        a, b = dx * math.cos(an) + dy * math.sin(an), -dx * math.sin(an) + dy * math.cos(an)
        d = 1 - (a / l) ** 2 - (b / 3.4) ** 2
        z = np.where(d > 0, 1 + k / 120 + .5 * d, 0)
        g = z > alto
        alto, tono = np.where(g, z, alto), np.where(g, .52 + t + .22 * k / 520, tono)
    c = rampa(np.where(alto > .1, tono, .10), [(34, 52, 20), (84, 112, 40), (134, 160, 62), (188, 204, 104)])
    L.poner("sauce", c, 1.6 * alto, .75, fuerza=.7, ao=1.0, radio=4, mugre=.30)


@material(6010)
def loza(L):
    """Vidriado: casi liso, con el cuarteado finito y alguna chorreada."""
    h, w = tam("loza")
    medio, gde = ruido(h, w, 1.5), ruido(h, w, 2.0, ay=3)
    c = rgb(224, 220, 206) * (1 + .05 * medio + .06 * gde)[..., None]
    L.poner("loza", c, .5 * gde, .26, fuerza=.4, ao=.4, radio=4)


@material(6014)
def flor(L):
    """Flores de cinco pétalos, apretadas, y entre medio la rama."""
    h, w = tam("flor")
    Y, X = cuadricula(h, w)
    c, alt = np.broadcast_to(rgb(70, 40, 36), (h, w, 3)).astype(f32), np.zeros((h, w), f32)
    for k in range(420):
        cx, cy, R, f, t = G.uniform(0, w), G.uniform(0, h), G.uniform(4.5, 7.5), G.uniform(0, 6.28), G.uniform(.84, 1.08)
        r, an = np.hypot(X - cx, Y - cy), np.arctan2(Y - cy, X - cx)
        m = suave(.6, -.6, r - R * (.72 + .28 * np.cos(5 * (an + f))))
        q = mez(rgb(206, 78, 88) * t, rgb(250, 194, 190) * t, suave(.0, .75, r / R))
        c, alt = mez(c, q, m), alt * (1 - m) + (1 + k / 200 + .8 * r / R) * m
    L.poner("flor", c, 1.6 * alt, .85, fuerza=.7, ao=1.0, radio=4, mugre=.25)


# ---------- telas del reino ----------
def _trazo(X, Y, pts, r0, r1=None):
    """Una línea quebrada que se afina: pts en píxeles, r0 y r1 el medio ancho en cada punta."""
    r1 = r0 if r1 is None else r1
    m, n = np.zeros(X.shape, f32), len(pts) - 1
    for i, ((ax, ay), (bx, by)) in enumerate(zip(pts, pts[1:])):
        L2 = (bx - ax) ** 2 + (by - ay) ** 2 + 1e-6
        t = np.clip(((X - ax) * (bx - ax) + (Y - ay) * (by - ay)) / L2, 0, 1)
        r = r0 + (r1 - r0) * (i + t) / n
        m = np.maximum(m, suave(r + .9, r - .9, np.hypot(X - ax - t * (bx - ax), Y - ay - t * (by - ay))))
    return m


def _dragon(X, Y, w, h):
    """El dragón de su dios en el juego: cresta, cuernos, la boca abierta y el cuerpo en ondas. De lejos queda la S clara."""
    n = 44
    eje = []
    for i in range(n + 1):
        t = i / n
        eje.append((w * (.205 + .66 * t), h * (.50 + (.27 - .10 * t) * math.sin(-.9 + 8.2 * t))))
    m = _trazo(X, Y, eje, h * .110, h * .026)
    for i in range(1, n - 3, 2):                                   # la cresta, contra el lomo
        (ax, ay), (bx, by) = eje[i], eje[i + 1]
        dx, dy = bx - ax, by - ay
        l = math.hypot(dx, dy)
        nx, ny = dy / l, -dx / l
        r = h * (.092 - .072 * i / n)
        m = np.maximum(m, _trazo(X, Y, [(ax + nx * r * .6, ay + ny * r * .6), (ax + nx * r * 2.0 + dx * .9, ay + ny * r * 2.0 + dy * .9)], h * .030, h * .004))
    for k, sg in ((9, 1), (15, 1), (24, 1), (31, 1)):              # las patas, con tres garras
        x, y = eje[k]
        c = (x - h * .05, y + sg * h * .20)
        m = np.maximum(m, _trazo(X, Y, [(x, y), c], h * .040, h * .022))
        for g in (-.10, .0, .10):
            m = np.maximum(m, _trazo(X, Y, [c, (c[0] + g * h, c[1] + h * .07)], h * .013, h * .004))
    x, y = eje[0]
    m = np.maximum(m, _trazo(X, Y, [(x + h * .02, y), (x - h * .10, y - h * .04)], h * .115, h * .095))      # la cabeza
    m = np.maximum(m, _trazo(X, Y, [(x - h * .10, y - h * .09), (x - h * .32, y - h * .10)], h * .055, h * .030))
    m = np.maximum(m, _trazo(X, Y, [(x - h * .08, y + h * .03), (x - h * .27, y + h * .09)], h * .042, h * .018))
    m = np.maximum(m, _trazo(X, Y, [(x - h * .02, y - h * .10), (x + h * .10, y - h * .24), (x + h * .24, y - h * .27)], h * .026, h * .008))
    m = np.maximum(m, _trazo(X, Y, [(x - h * .32, y - h * .10), (x - h * .38, y - h * .20)], h * .012, h * .005))      # el bigote
    return m * (1 - suave(h * .030, h * .018, np.hypot(X - x + h * .09, Y - y + h * .07)))


@material(6011)
def insignia(L):
    P.tela(L, "insignia", _dragon)


@material(6012)
def pendon(L):
    """La tela de la puerta de una taberna: el color del reino con dos fajas de lino a lo largo. Sin letras."""
    P.tela(L, "pendon", lambda X, Y, w, h: np.maximum(suave(.075, .062, np.abs(Y / h - .30)), suave(.075, .062, np.abs(Y / h - .70))) * suave(.05, .06, X / w), ribete=5)


@material(6013)
def disco(L):
    """La tapa del alero, con su rueda de pétalos."""
    h, w = tam("disco")
    Y, X = cuadricula(h, w)
    fino = ruido(h, w, .9)
    r, an = np.hypot(X - w / 2, Y - h / 2) / (w / 2), np.arctan2(Y - h / 2, X - w / 2)
    alt = 4 * suave(.76, .84, r) + 3.5 * (.5 + .5 * np.cos(an * 8)) * suave(.72, .62, r) * suave(.22, .30, r) + 4 * suave(.22, .16, r)
    L.poner("disco", rampa(.50 + .06 * (alt - 1) + .05 * fino, CLARA), alt + .3 * fino, .75, fuerza=.9, ao=1.0, radio=4, mugre=.3)


# ---------- las del fuerte ----------
@material(6016)
def tapial(L):
    """Tierra apisonada entre tablas: tongadas de 32 píxeles que apenas se adivinan por el tono, la junta comida sólo a trechos por la lluvia, piedritas y
    paja adentro, y cáscaras caídas. Con las juntas parejas y oscuras parecía una pared de tablas."""
    h, w = tam("tapial")
    Y, X = cuadricula(h, w)
    fino, medio, gde, grano = ruido(h, w, .8), ruido(h, w, 1.4), ruido(h, w, 2.0, ax=2.0), ruido(h, w, .55)
    y = (Y + 5.0 * ruido(h, w, 1.9, ax=1.2) + 1.2 * medio) / 32
    f, dy = np.clip(np.floor(y).astype(int), 0, 8), np.clip(y, 0, 7.999) % 1
    trecho = suave(-.3, 1.3, ruido(h, w, 1.7, ax=1.6) + .3 * medio)                            # dónde se comió la junta
    junta = suave(.14, .02, np.minimum(dy, 1 - dy) + .07 * medio) * trecho
    tono = G.normal(0, .10, (9, 8))[f, ((X + f * 97) // 256).astype(int) % 8]                   # cada tongada se apisonó de a tramos
    c = rampa(.56 + tono + .15 * gde + .09 * medio + .06 * fino - .16 * (dy - .5), [(132, 104, 72), (174, 144, 102), (204, 178, 136), (228, 208, 172)])
    c = c * (1 - .13 * junta)[..., None]
    cas = suave(1.05, 1.22, ruido(h, w, 1.75, corte=.003) + .12 * fino)                         # donde se desprendió una cáscara: tierra más oscura, hundida
    c = mez(c, c * rgb(196, 176, 158), cas * .75)
    c = mez(c, rgb(240, 228, 202), suave(1.25, 2.2, ruido(h, w, 1.8) + .4 * medio) * .50)       # restos de la lechada de cal
    piedra = suave(1.9, 2.5, ruido(h, w, 1.0, corte=.02))
    c = mez(c, rampa(.5 + .2 * fino, [(110, 96, 80), (158, 146, 128), (196, 186, 168)]), piedra * .8)
    c = mez(c, c * .62, suave(2.0, 2.8, grano) * .6)
    chorro = suave(.6, 2.0, ruido(h, w, 1.4, ax=.35, ay=7))
    c = mez(c, c * .82, chorro * .6)
    L.poner("tapial", c, 1.1 * np.sin(np.pi * dy) + 1.6 * medio + .6 * fino + .5 * grano - 1.0 * junta - 4.0 * cas + 2.0 * piedra + 2.0 * gde, .95, fuerza=.8, ao=.8, radio=5, filo=.10, mugre=.18)


NEGRO = (34, 28, 26)


@material(6017)
def tigre(L):
    """La cara de tigre de los escudos de a pie: ojos y colmillos de lino crudo con contorno negro sobre el color del reino, y rayas negras. Las medidas, en
    casilleros, son las del modelo: 0,72 de ancho por 1,16 de alto (fuerte.escudo_tigre). Sin letras."""
    h, w = tam("tigre")
    Y, X = cuadricula(h, w)
    y, x = X / (w - 1) * 1.16, np.abs(Y / (h - 1) - .5) * .72
    fino, medio, gde = ruido(h, w, .9), ruido(h, w, 1.5), ruido(h, w, 2.0)
    x, y = x + .0022 * medio, y + .0022 * gde                              # pintado a mano
    px = .0032
    en = lambda d: suave(px, -px, d)                                       # adentro de una distancia con signo
    elip = lambda a, b, ra, rb, g=0.0: (np.hypot(((x - a) * math.cos(g) + (y - b) * math.sin(g)) / ra, (-(x - a) * math.sin(g) + (y - b) * math.cos(g)) / rb) - 1) * min(ra, rb)

    def trazo(pts, r0, r1):
        m = np.full(x.shape, 9.0, f32)
        n = len(pts) - 1
        for i, ((ax, ay), (bx, by)) in enumerate(zip(pts, pts[1:])):
            t = np.clip(((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
            m = np.minimum(m, np.hypot(x - ax - t * (bx - ax), y - ay - t * (by - ay)) - (r0 + (r1 - r0) * (i + t) / n))
        return m
    crudo, negro = np.zeros(x.shape, f32), np.zeros(x.shape, f32)

    def pone(d, borde=.013):                                               # en lino, con su contorno negro
        nonlocal crudo, negro
        a, b = en(d - borde), en(d)
        crudo, negro = np.maximum(crudo * (1 - a), b), np.maximum(negro * (1 - b), a * (1 - b))

    def tinta(d):
        nonlocal crudo, negro
        a = en(d)
        crudo, negro = crudo * (1 - a), np.maximum(negro, a)

    def tela(d):                                                           # vuelve al color del reino
        nonlocal crudo, negro
        a = en(d)
        crudo, negro = crudo * (1 - a), negro * (1 - a)
    pone(elip(.238, .092, .050, .052))                                     # las orejas
    for yy, xx in ((.165, .060), (.215, .100), (.268, .078)):              # la frente
        tinta(trazo([(0, yy - .014), (xx, yy + .004), (xx + .040, yy + .036)], .019, .004))
    tinta(trazo([(0, .115), (0, .325)], .015, .009))
    for yy, xx, cae in ((.375, .295, -.05), (.520, .255, -.02), (.800, .272, .02), (.880, .225, .03), (.965, .190, .04)):      # las rayas de los costados
        tinta(trazo([(.37, yy + cae), (.31, yy + cae * .4), (xx, yy)], .026, .003))
    for (ax, ay), (bx, by) in (((.215, .600), (.312, .560)), ((.225, .652), (.330, .642)), ((.225, .705), (.318, .728))):      # el pelo de los cachetes
        pone(trazo([(ax, ay), (bx, by)], .022, .003), .009)
    pone(elip(.152, .456, .084, .050, -.24), .016)                          # los ojos: el iris, del color del reino, y la pupila parada, de gato
    tinta(elip(.142, .456, .046, .044))
    tela(elip(.142, .456, .036, .035))
    tinta(elip(.142, .456, .013, .030))
    pone(elip(.131, .440, .008, .008), .0)
    pone(trazo([(.0, .400), (.0, .575)], .024, .044), .013)                 # el caballete, arrugado
    for yy in (.436, .470, .504):
        tinta(trazo([(0, yy + .010), (.030, yy - .006)], .0065, .002))
    pone(trazo([(.040, .420), (.105, .372), (.195, .338), (.292, .330)], .032, .005), .013)      # las cejas, fruncidas, en llamas
    for (ax, ay), (bx, by) in (((.105, .358), (.130, .296)), ((.165, .338), (.212, .276)), ((.225, .328), (.285, .284))):
        pone(trazo([(ax, ay), (bx, by)], .017, .002), .010)
    tinta(trazo([(.070, .478), (.105, .430), (.170, .404), (.245, .410)], .012, .005))
    boca = np.minimum(elip(.0, .822, .185, .086), elip(.172, .768, .064, .040, -.75))
    pone(boca - .014, .012)                                                # la boca abierta: el labio, negro adentro, la lengua y los dientes
    tinta(boca)
    tela(elip(.0, .886, .090, .036))
    tinta(trazo([(0, .855), (0, .900)], .004, .002))
    for xx in (.024, .066):
        pone(trazo([(xx, .742), (xx, .776)], .019, .008), .004)
        pone(trazo([(xx, .912), (xx, .886)], .017, .007), .004)
    for a, b, g in (((.120, .728), (.108, .866), .028), ((.108, .908), (.116, .812), .022)):      # los colmillos
        pone(trazo([a, b], g, .002), .007)
    pone(elip(.088, .676, .088, .046, .18), .013)                          # el morro, con sus bigotes
    tinta(trazo([(0, .628), (0, .722)], .010, .006))
    for xx, yy in ((.070, .668), (.108, .660), (.092, .692), (.134, .684)):
        tinta(elip(xx, yy, .0066, .0066))
    pone(np.minimum(elip(.0, .594, .064, .034), elip(.052, .606, .034, .026)), .013)
    tinta(elip(.038, .610, .016, .011, -.5))
    for xx, yy in ((.0, 1.030), (.066, 1.022), (.130, .998)):              # la barba
        pone(trazo([(xx * .9, .952), (xx * 1.18, yy + .045)], .019, .003), .008)
    crudo, negro = np.clip(crudo, 0, 1), np.clip(negro, 0, 1)
    # tablas de costado a costado debajo de la pintura, golpes y raspones
    junta = suave(1.8, .4, np.abs((X + 30) % 60 - 30))
    tajo = np.zeros((h, w), f32)
    for _ in range(9):
        cx, cy, a, l = G.uniform(60, w - 40), G.uniform(20, h - 20), G.uniform(-.7, .7) + math.pi / 2, G.uniform(14, 40)
        s, d = (X - cx) * math.cos(a) + (Y - cy) * math.sin(a), -(X - cx) * math.sin(a) + (Y - cy) * math.cos(a)
        tajo = np.maximum(tajo, suave(1.5, .4, np.abs(d) + 1.2 * np.abs(s / l) ** 2) * (np.abs(s) < l))
    pel = np.clip(suave(1.25, 1.75, ruido(h, w, 1.25) + .35 * fino + .5 * junta) + tajo, 0, 1)
    lum = .70 + .06 * medio + .04 * gde + .03 * fino
    c = mez(np.repeat(lum[..., None], 3, 2), rgb(222, 210, 180) * (.42 + .82 * lum)[..., None], crudo)
    c = mez(c, rgb(*NEGRO) * (1 + .15 * medio)[..., None], negro)
    c = mez(c, rampa(.5 + .14 * ruido(h, w, 1.2, ax=.3, ay=6), [(88, 68, 50), (134, 110, 84), (170, 146, 114)]), pel * .85)
    c = c * (1 - .45 * junta)[..., None]
    L.poner("tigre", c, .8 * medio + .9 * crudo + .5 * negro - 1.4 * pel - 3.0 * junta - 1.8 * tajo, .74 + .12 * pel, masc=np.clip((1 - crudo) * (1 - negro) * (1 - .9 * pel), 0, 1), fuerza=.7, ao=.8, radio=4, mugre=.2)


@material(6018)
def sable(L):
    """Hoja ancha de acero: el lomo oscuro y grabado con una onda larga, la canaleta, y el filo recién afilado. Con poco metal, como la del fuerte
    normando."""
    from pintar_piedra import facetas
    h, w = tam("sable")
    Y, X = cuadricula(h, w)
    t, s = Y / (h - 1), X / (w - 1)
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.3), ruido(h, w, 1.8)
    mar = facetas(h, w, 30, .6, .07)
    ray = ruido(h, w, .8, ax=2.2, ay=.12)
    lomo, onda = suave(.10, .03, t), .012 * np.sin(s * 40) + .008 * medio
    bisel = suave(.72, .75, t + onda)                                        # la línea del temple, ondeada
    ox = np.clip(suave(1.05, 1.95, ruido(h, w, 1.25) + .35 * fino + 1.4 * suave(.16, .0, s) + .5 * lomo - 1.4 * bisel), 0, 1)
    c = rampa(.345 + .03 * medio + .02 * gde + .04 * mar + .05 * ray - .10 * lomo + bisel * (.46 + .05 * ray), [(66, 65, 63), (106, 105, 102), (146, 145, 141), (186, 185, 180), (236, 235, 230)])
    surco = np.exp(-(((t - .175) * h) / 2.2) ** 2) * suave(.10, .14, s) * suave(.90, .80, s)      # la canaleta
    gira = .40 + .085 * np.sin(s * 21) * suave(.10, .22, s)                                      # el dragón, apenas: un lomo que ondula, con sus crestas
    cuerpo = suave(2.6, 1.4, np.abs(np.abs(t - gira) * h - 5.5)) * suave(.14, .18, s) * suave(.80, .74, s)
    cresta = suave(1.5, .8, np.abs((X + (t - gira) * h * .8) % 15 - 7.5)) * suave(6, 8, (gira - t) * h) * suave(15, 13, (gira - t) * h) * suave(.16, .20, s) * suave(.76, .70, s)
    surco = np.maximum(surco, np.maximum(cuerpo, cresta))
    c = mez(c, rgb(46, 42, 38), surco * .66)
    c = mez(c, rampa(.5 + .2 * medio, [(82, 48, 28), (124, 78, 46), (152, 108, 72)]), ox * .82)
    c *= (1 - .25 * np.exp(-(((t + onda - .73) * h) / 1.6) ** 2))[..., None]
    L.poner("sable", c, .5 * mar + .12 * fino + .25 * ray * bisel - 4.0 * bisel * suave(.78, 1.0, t) - 2.4 * surco - 1.2 * ox, .42 + .42 * ox + .08 * n01(medio) - .12 * bisel * (1 - ox), metal=.30 * (1 - ox), fuerza=.8, ao=.6, radio=4)


@material(6019)
def fleco(L):
    """Crin de caballo teñida: hebras paralelas que se juntan en mechones, más oscura arriba, donde está atada."""
    h, w = tam("fleco")
    Y, X = cuadricula(h, w)
    heb, mec = ruido(h, w, .7, ax=26, ay=.8), ruido(h, w, 1.1, ax=14, ay=.7)
    lum = np.clip(.62 + .10 * heb + .13 * mec, .18, 1)
    L.poner("fleco", np.repeat(lum[..., None], 3, 2), 1.6 * mec + 1.0 * heb, .80, masc=np.full((h, w), .96, f32), fuerza=.8, ao=1.0, radio=4, mugre=.35)


@material(6020)
def parche(L):
    """El cuero del tambor: claro, sobado al medio por los palillos, tensado con dos vueltas de tachas."""
    h, w = tam("parche")
    Y, X = cuadricula(h, w)
    X, Y = X - (w - 1) / 2, Y - (h - 1) / 2
    r, an = np.hypot(X, Y) / (w / 2), np.arctan2(Y, X)
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.4), ruido(h, w, 2.0)
    c = rampa(.64 + .09 * medio + .08 * gde - .30 * suave(.50, .0, r + .06 * gde), [(110, 80, 50), (168, 134, 92), (212, 186, 144), (232, 214, 180)])
    c = mez(c, rgb(92, 60, 40), suave(.045, .030, np.abs(r - .60)) * .75)                      # dos aros pintados
    c = mez(c, rgb(92, 60, 40), suave(.026, .014, np.abs(r - .69)) * .6)
    alt = .4 * medio + 5 * suave(1.0, .86, r)
    for R, corre in ((.80, 0), (.91, .5)):
        n = 26
        k = (an / (2 * math.pi) * n + corre) % 1 - .5
        d = np.hypot(k * 2 * math.pi * R / n * w / 2, (r - R) * w / 2)
        tac = suave(4.2, 3.0, d)
        c, alt = mez(c, rgb(74, 58, 40) * (1.5 - .2 * d)[..., None], tac), alt + 3.0 * np.sqrt(np.clip(1 - (d / 4.2) ** 2, 0, 1))
    L.poner("parche", c, alt, .82, fuerza=.7, ao=.8, radio=4, filo=.10, mugre=.25)
