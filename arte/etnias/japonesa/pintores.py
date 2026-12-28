"""Los materiales propios del pueblo japonés: una función por franja de datos.py, con el mismo nombre. La semilla es de cada una y no se cambia: así,
retocar una no mueve las demás. arte/etnias/construir.sh japonesa texturas:kawara repinta una sola. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import numpy as np

import pinturas as P
from lienzo import G, borrosa, cuadricula, f32, material, mez, n01, rampa, rgb, ruido, suave, tam
from pintar_madera import _veta
from pintar_piedra import _tallar, _teselar

COLUMNAS = 43            # de teja en los 2048 píxeles: lo sabe también partes.py
HILADA = 40              # cuánto se ve de cada teja, en píxeles
GRIS = [(75, 77, 78), (109, 111, 111), (142, 145, 145), (179, 181, 180)]      # teja ahumada en el horno. Casi sin azul: a la sombra ya se lo pone el cielo


@material(7001)
def kawara(L):
    """Las canales: anchas, cóncavas, cada una montada sobre la de abajo. La tapa va modelada sobre el borde de cada columna."""
    h, w = tam("kawara")
    Y, X = cuadricula(h, w)
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.4), ruido(h, w, 2.0)
    x = X * COLUMNAS / w
    col, dx = np.floor(x).astype(int) % COLUMNAS, (x % 1) * 2 - 1          # 0 = el fondo de la canal, +-1 = debajo de la tapa
    y = Y / HILADA + G.uniform(-.07, .07, COLUMNAS)[col] + .16 * dx * dx   # el borde de cada teja, curvo
    fil, dy = np.floor(y).astype(int), y % 1
    alt = 5.5 * dx * dx + 4.6 * dy + .5 * medio + .3 * fino
    ton = G.normal(0, .13, (COLUMNAS, 64))[col, fil % 64]
    c = rampa(.40 + ton + .10 * medio + .05 * fino + .05 * gde, GRIS)
    c *= (1 - .50 * suave(.13, .0, dy))[..., None] * (1 + .14 * suave(.80, .97, dy))[..., None] * (1 - .30 * suave(.45, .85, np.abs(dx)))[..., None]
    c = mez(c, rgb(118, 122, 92) * (.8 + .3 * n01(fino))[..., None], suave(1.5, 2.6, gde + .6 * medio) * .40)
    c = mez(c, rgb(196, 198, 190), suave(1.9, 2.5, ruido(h, w, 1.2)) * .5)          # liquen
    L.poner("kawara", c, alt, .82 + .08 * n01(gde), fuerza=.85, ao=1.0, radio=6, filo=.12, mugre=.30)


@material(7002)
def tapa(L):
    """Media caña de teja, de 64 píxeles de largo, y su junta."""
    h, w = tam("tapa")
    Y, X = cuadricula(h, w)
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.3), ruido(h, w, 1.9, ax=3)
    n = w // 64
    k, dx = np.floor(X / 64).astype(int) % n, (X / 64) % 1
    c = rampa(.72 + G.normal(0, .11, n)[k] + .08 * medio + .05 * fino, GRIS)
    j = suave(.055, .015, np.minimum(dx, 1 - dx))
    c = c * (1 - .26 * j)[..., None] * (1 + .10 * suave(.72, .94, dx))[..., None]
    c = mez(c, rgb(124, 128, 98), suave(1.4, 2.3, gde + .5 * medio) * .45)
    L.poner("tapa", c, 2.6 * dx - 3.0 * j + .5 * medio + .3 * fino, .80 + .1 * n01(gde), fuerza=.8, ao=.8, radio=5, filo=.10, mugre=.2)


@material(7003)
def cumbrera(L):
    """Cinco hiladas de teja chata con barro de cal entre medio."""
    h, w = tam("cumbrera")
    Y, X = cuadricula(h, w)
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.4), ruido(h, w, 1.9, ax=3)
    filas = 5
    y = (Y + .8 * medio) * filas / h
    f, dy = np.clip(np.floor(y).astype(int), 0, filas - 1), y % 1
    xx = X + G.uniform(0, 90, filas)[f]
    n = w // 64
    k, dx = np.floor(xx / 64).astype(int) % n, (xx / 64) % 1
    c = rampa(.60 + G.normal(0, .13, (filas, n))[f, k] + .08 * medio + .05 * fino, GRIS)
    cal = suave(.70, .80, dy) * (f % 2 == 0)
    hondo = suave(.80, .92, dy) * (f % 2 == 1)
    j = suave(.045, .012, np.minimum(dx, 1 - dx)) * (1 - cal)
    c = c * (1 - .55 * j)[..., None] * (1 - .62 * hondo)[..., None]
    c = mez(c, rgb(222, 218, 206) * (.92 + .1 * n01(gde))[..., None], cal * (1 - .5 * suave(.8, 1.8, medio)))
    L.poner("cumbrera", c, 3.5 * (1 - cal) - 4 * hondo - 2 * j + .5 * medio + .3 * fino, .74, fuerza=.8, ao=.9, radio=5, filo=.10, mugre=.25)


MIEL = [(122, 88, 56), (164, 124, 82), (198, 156, 110), (220, 184, 138), (236, 206, 164)]      # ciprés al sol, sin pintar


def _cepillo(h, w, semi, fuerte=.55):
    alt, t, gr = _veta(h, w, semi)
    return alt * fuerte, .50 + (t - .5) * .75, gr * .45


@material(7004)
def cepillada(L):
    h, w = tam("cepillada")
    alt, t, gr = _cepillo(h, w, 1.1)
    gde = ruido(h, w, 1.8, ax=4)
    c = rampa(t + .08 * gde, MIEL)
    c = mez(c, c.mean(2, keepdims=True) * rgb(236, 226, 206), suave(.2, 1.8, gde) * .45)      # donde la madera se puso gris
    c = mez(c, rgb(70, 46, 28), gr * .8)
    L.poner("cepillada", c, alt, .80, fuerza=.55, ao=.9, radio=4, filo=.08, mugre=.22)


@material(7005)
def piso(L):
    h, w = tam("piso")
    alt, t, gr = _cepillo(h, w, 1.2)
    Y, X = cuadricula(h, w)
    p = h // 5
    f, y = np.minimum((Y // p).astype(int), 4), Y % p
    corte = G.uniform(0, w, 5)
    k = ((X - corte[f]) % w // (w / 4)).astype(int)
    ton = G.uniform(-.17, .13, (5, 4))[f, k]
    junta = suave(2.4, .8, np.minimum(y, p - 1 - y)) + suave(2.2, .8, (X - corte[f]) % (w / 4)) * .8
    c = rampa(t + ton, MIEL)
    c = mez(c, c.mean(2, keepdims=True) * rgb(236, 224, 202), suave(-.2, 1.8, ruido(h, w, 1.8, ax=4)) * .5)
    c = mez(c, rgb(66, 44, 27), np.clip(gr * .8 + junta * .8, 0, 1))
    L.poner("piso", c, alt - 4 * np.clip(junta, 0, 1) + G.uniform(-.8, .8, (5, 4))[f, k], .82, fuerza=.6, ao=1.0, radio=4, filo=.10, mugre=.3)


@material(7006)
def celosia(L):
    """Barrotes finos parados y dos travesaños; atrás, lo oscuro de adentro, azulado como en el dibujo del juego."""
    h, w = tam("celosia")
    Y, X = cuadricula(h, w)
    alt, t, gr = _cepillo(h, w, 1.0)
    paso = w / 88
    dx = np.abs((X % paso) - paso / 2)
    barra = suave(3.7, 2.7, dx)
    cruz = np.zeros((h, w), f32)
    for y0 in (.0, .36, .70, 1.0):
        cruz = np.maximum(cruz, suave(5.4, 4.2, np.abs(Y - 4 - y0 * (h - 9))))
    m = np.maximum(barra, cruz)
    adentro = rgb(20, 42, 50) * (.75 + .35 * n01(ruido(h, w, 2.0)) + .35 * suave(.75, .15, Y / h))[..., None]
    c = mez(adentro, rampa(t + .02, MIEL) * .92, m)
    L.poner("celosia", c, 6 * m + 1.5 * cruz + alt * m, .80, fuerza=.7, ao=1.0, radio=5, mugre=.2)


@material(7007)
def papel(L):
    """Hojas corredizas de 128 píxeles: papel de morera en una cuadrícula de listones, y abajo una tabla."""
    h, w = tam("papel")
    Y, X = cuadricula(h, w)
    alt, t, gr = _cepillo(h, w, 1.0)
    medio, gde = ruido(h, w, 1.5), ruido(h, w, 2.0)
    x = X % 128
    marco = np.maximum(suave(6.5, 5.2, np.minimum(x, 127 - x)), suave(7.0, 5.6, np.minimum(Y, h - 1 - Y)))
    zoc = h * .74
    marco = np.maximum(marco, suave(4.4, 3.2, np.abs(Y - zoc)))
    list_ = np.maximum(suave(2.2, 1.3, np.abs((x - 6) % 29 - 14.5)), suave(2.2, 1.3, np.abs((Y - 4) % 28.5 - 14))) * (Y < zoc)
    m = np.maximum(marco, list_ * .95)
    hoja = G.uniform(.93, 1.04, 16)[(X // 128).astype(int) % 16]
    pap = rgb(238, 230, 208) * (hoja * (1 + .025 * medio + .03 * gde))[..., None]
    pap = mez(pap, pap * rgb(232, 210, 172), suave(.9, 2.2, gde + .5 * medio) * .6)
    c = np.where((Y < zoc)[..., None], pap, rampa(t + .02, MIEL) * .94)
    c = mez(c, rampa(t - .10, MIEL), m)
    L.poner("papel", c, 4 * marco + 2.4 * list_ + .5 * alt * m, .88, fuerza=.7, ao=.9, radio=5, mugre=.25)


@material(7008)
def bambu(L):
    """Cañas paradas, atadas con dos varas."""
    h, w = tam("bambu")
    Y, X = cuadricula(h, w)
    fino, medio = ruido(h, w, .8, ay=8), ruido(h, w, 1.5)
    n = 146
    x = X * n / w
    k, dx = np.floor(x).astype(int) % n, (x % 1) * 2 - 1
    lomo = np.sqrt(np.clip(1 - dx * dx, 0, 1))
    nudo = np.abs((Y + G.uniform(0, 60, n)[k]) % 46 - 23)
    c = rampa(.50 + G.normal(0, .17, n)[k] + .06 * medio + .05 * fino, [(112, 98, 52), (156, 140, 82), (192, 176, 112), (214, 202, 146)])
    c = c * (.45 + .62 * lomo)[..., None] * (1 - .30 * suave(2.4, 1.0, nudo))[..., None]
    v = np.maximum(suave(6, 4.6, np.abs(Y - h * .24)), suave(6, 4.6, np.abs(Y - h * .74)))
    c = mez(c, rampa(.62 + .10 * medio, [(112, 98, 52), (170, 152, 92), (212, 198, 140)]) * (1 - .4 * suave(2, 5, np.abs(np.where(Y < h / 2, Y - h * .24, Y - h * .74))))[..., None], v)
    L.poner("bambu", c, 6 * lomo * (1 - v) + 9 * v + 1.2 * suave(3, 1, nudo), .82, fuerza=.7, ao=1.0, radio=5, mugre=.35)


@material(7009)
def cantera(L):
    """Piedras grandes partidas, calzadas en seco: gris claro, como el pie blanco de las casas altas del juego."""
    h, w = tam("cantera")
    e, nx, ny = 1.30, 34, 5
    gx, gy = np.meshgrid(np.arange(nx), np.arange(ny))
    px = (gx + .5 * (gy % 2) + .5 + G.uniform(-.26, .26, gx.shape)) * w / nx
    py = (gy + .5 + G.uniform(-.18, .18, gy.shape)) * h / ny
    Q = np.stack([px.ravel(), py.ravel() * e], 1)
    n = len(Q)
    i, d, lx, ly = _teselar(h, w, Q, G.uniform(-250, 420, n), e, 150)
    fino, medio, gde = ruido(h, w, .9), ruido(h, w, 1.5), ruido(h, w, 2.0)
    d = d - .6
    alt = _tallar(d, i, n, lx, ly, 26, medio, fino, alto=(6, 10), incl=.05)
    pal = np.array([(172, 170, 164), (190, 187, 178), (156, 156, 154), (204, 200, 190), (178, 168, 152)], f32) / 255
    c = pal[G.choice(5, n, p=[.3, .25, .2, .15, .1])][i] * G.uniform(.90, 1.10, n)[i][..., None] * (1 + .07 * medio + .06 * fino)[..., None]
    c = mez(c, rgb(150, 154, 124), suave(1.0, 2.1, gde + .4 * medio) * .45)
    c = mez(rgb(104, 100, 90) * (1 + .1 * fino)[..., None], c, suave(-.4, 1.8, d))
    L.poner("cantera", c, np.maximum(alt, 0), .90, fuerza=.75, ao=.9, radio=6, filo=.16, mugre=.35)


@material(7010)
def arrozal(L):
    """Agua quieta sobre barro: casi lisa, para que devuelva el cielo."""
    h, w = tam("arrozal")
    gde, medio, fino = ruido(h, w, 2.0), ruido(h, w, 1.5), ruido(h, w, .9)
    barro = suave(.7, 1.6, gde + .35 * medio)
    c = mez(rgb(58, 74, 78) * (1 + .10 * gde)[..., None], rgb(92, 74, 52) * (1 + .12 * medio + .08 * fino)[..., None], barro)
    L.poner("arrozal", c, 2.0 * barro * (1 + medio * .5), .10 + .55 * barro, fuerza=.5, ao=.4, radio=5)


# ---------- telas del reino ----------
def _flor(X, Y, cx, cy, R):
    """Flor de ciruelo: cinco pétalos redondos alrededor de uno chico. Se lee de lejos. Es un motivo muy común; lo
    usaron los santuarios de Tenjin y varias familias, entre ellas los Maeda. Las tres comas (mitsudomoe) no: blancas sobre rojo, de lejos confunden."""
    x, y = (X - cx) / R, (Y - cy) / R
    m = suave(.02, -.02, np.hypot(x, y) - .20)
    for k in range(5):
        a = (90 + 72 * k) * math.pi / 180
        m = np.maximum(m, suave(.02, -.02, np.hypot(x - .62 * math.cos(a), y + .62 * math.sin(a)) - .315))
    return m


@material(7011)
def insignia(L):
    P.tela(L, "insignia", lambda X, Y, w, h: _flor(X, Y, .30 * w, .52 * h, .44 * h))


def _flor_acostada(X, Y, cx, cy, R):
    return _flor(Y, -X, cy, -cx, R)


@material(7012)
def nobori(L):
    """La flor arriba y dos barras: larga y angosta, como las que llevaban en un palo."""
    def dibujo(X, Y, w, h):
        barras = np.maximum(suave(.034, .028, np.abs(X / w - .42)), suave(.034, .028, np.abs(X / w - .54)))
        return np.maximum(_flor_acostada(X, Y, .19 * w, .5 * h, .42 * h), barras)
    P.tela(L, "nobori", dibujo, ribete=5)


@material(7013)
def noren(L):
    P.tela(L, "noren", lambda X, Y, w, h: _flor(X, Y, .5 * w, .50 * h, .40 * h), ribete=4)


@material(7014)
def estera(L):
    h, w = tam("estera")
    Y, X = cuadricula(h, w)
    fibra, medio = ruido(h, w, .85, ax=9), ruido(h, w, 1.5)
    c = rampa(.55 + .16 * fibra + .10 * medio, [(122, 100, 58), (170, 144, 90), (206, 180, 122), (226, 204, 150)])
    soga = suave(5.0, 3.4, np.abs(X % 64 - 32))
    c = mez(c, rgb(120, 92, 52) * (.8 + .4 * n01(np.sin((X + Y) * .9)))[..., None], soga)
    L.poner("estera", c, 1.6 * fibra + 5 * soga, .95, fuerza=.7, ao=1.0, radio=5, mugre=.3)


@material(7015)
def oni(L):
    """La teja de la punta del caballete, con la flor de loto en relieve y las cuentas del borde: así eran las del siglo VIII."""
    h, w = tam("oni")
    Y, X = cuadricula(h, w)
    fino, medio = ruido(h, w, .8), ruido(h, w, 1.4)
    x, y = (X - w / 2) / (w / 2), (Y - h * .56) / (h / 2)
    r, an = np.hypot(x, y), np.arctan2(y, x)
    alt = 6 * (.5 + .5 * np.cos(an * 8)) * suave(.60, .52, r) * suave(.16, .24, r) + 7 * suave(.20, .12, r) + 5 * suave(.07, .03, np.abs(r - .68))
    alt += 4 * (.5 + .5 * np.cos(an * 22)) * suave(.07, .03, np.abs(r - .82))
    c = rampa(.46 + .040 * alt + .06 * medio + .04 * fino, GRIS)
    L.poner("oni", c, alt + .4 * medio, .82, fuerza=.9, ao=1.0, radio=6, filo=.10, mugre=.3)


@material(7016)
def disco(L):
    h, w = tam("disco")
    Y, X = cuadricula(h, w)
    fino = ruido(h, w, .9)
    r = np.hypot(X - w / 2, Y - h / 2) / (w / 2)
    an = np.arctan2(Y - h / 2, X - w / 2)                 # flor de loto de ocho pétalos, como en las tejas de Nara
    alt = 4 * suave(.76, .84, r) + 3.5 * (.5 + .5 * np.cos(an * 8)) * suave(.72, .62, r) * suave(.22, .30, r) + 4 * suave(.22, .16, r)
    L.poner("disco", rampa(.58 + .06 * (alt - 1) + .05 * fino, GRIS), alt + .3 * fino, .70, fuerza=.9, ao=1.0, radio=4, mugre=.3)


@material(7017)
def pinocha(L):
    """Agujas de pino en matas, vistas desde arriba: estrellas de rayas claras sobre lo oscuro de adentro."""
    h, w = tam("pinocha")
    Y, X = cuadricula(h, w)
    alto, tono = np.zeros((h, w), f32), np.zeros((h, w), f32)
    for k in range(170):
        cx, cy, R, f, t = G.uniform(0, w), G.uniform(0, h), G.uniform(17, 30), G.uniform(0, 6.28), G.uniform(-.14, .14)
        dx, dy = X - cx, Y - cy
        r, an = np.hypot(dx, dy), np.arctan2(dy, dx)
        n = int(G.integers(13, 19))
        raya = suave(1.7, .5, np.abs(((an + f) * n / (2 * math.pi) + .5) % 1 - .5) * 2 * math.pi / n * r)
        z = (1 + k / 60) * (r < R) * raya * suave(R, R * .7, r)
        m = z > alto
        alto, tono = np.where(m, z, alto), np.where(m, .62 + t + .25 * r / R, tono)
    fondo = ruido(h, w, 1.5)
    c = rampa(np.where(alto > .1, tono, .16 + .05 * fondo), [(18, 34, 20), (44, 74, 42), (78, 116, 62), (122, 156, 88)])
    L.poner("pinocha", c, 2.0 * alto + .5 * fondo, .92, fuerza=.7, ao=1.0, radio=5, mugre=.3)


# ---------- las del fuerte ----------
NEGRO = (34, 28, 26)


@material(7018)
def tate(L):
    """El escudo de pie: tres tablas anchas pintadas del color del reino, la flor en lino crudo con su contorno negro y dos barras debajo, como las de la
    bandera larga. Gastado hasta la madera en los cantos, con tajos y agujeros de flecha."""
    h, w = tam("tate")
    Y, X = cuadricula(h, w)
    fino, medio, gde = ruido(h, w, .9), ruido(h, w, 1.5), ruido(h, w, 2.0)
    x, y = X + 1.0 * medio, Y + 1.0 * gde                                  # pintado a mano
    R, cx, cy = .40 * w, .5 * w, .355 * h
    def flor(borde):
        """La flor con cada parte más grande: el contorno."""
        u, v = (x - cx) / R, (y - cy) / R
        m = suave(.02, -.02, np.hypot(u, v) - .19 - borde)
        for k in range(5):
            a = (90 + 72 * k) * math.pi / 180
            m = np.maximum(m, suave(.02, -.02, np.hypot(u - .60 * math.cos(a), v + .60 * math.sin(a)) - .300 - borde))
        return m
    crudo, negro = flor(0), flor(.075)
    for yy in (.735, .835):
        d = np.abs(y / h - yy)
        crudo, negro = np.maximum(crudo, suave(.027, .023, d)), np.maximum(negro, suave(.036, .032, d))
    negro = np.clip(negro - crudo, 0, 1)
    junta = suave(2.2, .5, np.minimum(np.abs(X - w / 3 - 3), np.abs(X - 2 * w / 3 + 2)))
    tajo = np.zeros((h, w), f32)
    for _ in range(11):
        cx_, cy_, a, l = G.uniform(20, w - 20), G.uniform(20, h - 20), G.uniform(-.8, .8), G.uniform(12, 38)
        s, d = (X - cx_) * math.cos(a) + (Y - cy_) * math.sin(a), -(X - cx_) * math.sin(a) + (Y - cy_) * math.cos(a)
        tajo = np.maximum(tajo, suave(1.6, .4, np.abs(d) + 1.2 * np.abs(s / l) ** 2) * (np.abs(s) < l))
    canto = np.minimum(np.minimum(X, w - 1 - X), np.minimum(Y, (h - 1 - Y) * .55))
    pel = np.clip(suave(1.20, 1.70, ruido(h, w, 1.25, ay=2.2) + .35 * fino + .5 * junta + 1.9 * suave(16, 0, canto)) + tajo, 0, 1)
    lum = .69 + .06 * medio + .05 * gde + .04 * ruido(h, w, 1.1, ax=.3, ay=7)
    c = mez(np.repeat(lum[..., None], 3, 2), P.CRUDO * (.38 + .86 * lum)[..., None], crudo)
    c = mez(c, rgb(*NEGRO) * (1 + .15 * medio)[..., None], negro)
    c = mez(c, rampa(.5 + .15 * ruido(h, w, 1.2, ax=.3, ay=6), [(84, 66, 48), (130, 108, 82), (172, 150, 118)]), pel * .88)
    c = c * (1 - .55 * junta)[..., None]
    L.poner("tate", c, .8 * medio + .8 * crudo + .4 * negro - 1.4 * pel - 3.6 * junta - 1.8 * tajo, .76 + .12 * pel, masc=np.clip((1 - crudo) * (1 - negro) * (1 - .92 * pel), 0, 1), fuerza=.75, ao=.8, radio=4, mugre=.2)


@material(7019)
def maku(L):
    """La cortina que cerraba el puesto del general: paños cosidos a lo largo, dos flores y la franja cruda de abajo."""
    def dibujo(X, Y, w, h):
        m = suave(.070, .060, np.abs(Y / h - .86))
        for k in (.25, .75):
            m = np.maximum(m, _flor(X, Y, k * w, .43 * h, .37 * h))
        return m * (1 - .8 * suave(1.6, .5, np.abs((Y + 4) % (h / 5) - h / 10)))      # la costura de cada paño
    P.tela(L, "maku", dibujo, ribete=4)


@material(7020)
def filo(L):
    """Acero de sable: el lomo gris con su canaleta, la nervadura, la línea del temple en ondas y el filo casi blanco. Óxido y muescas, porque se usa."""
    h, w = tam("filo")
    Y, X = cuadricula(h, w)
    t, s = Y / (h - 1), X / (w - 1)
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.3), ruido(h, w, 1.8)
    ray = ruido(h, w, .8, ax=.12, ay=2.4)
    onda = .026 * np.sin(s * 33 + 1.2 * np.sin(s * 11)) + .008 * medio
    temple = suave(.60, .66, t + onda)
    nervio = suave(.040, .012, np.abs(t - .34))
    plano = suave(.33, .35, t)
    ox = np.clip(suave(1.30, 2.10, ruido(h, w, 1.25) + .35 * fino + 1.5 * suave(.10, .0, s) - 1.0 * temple), 0, 1)
    hada = ruido(h, w, 1.1, ax=.5, ay=5)                                   # la veta del acero plegado, a lo largo
    c = rampa(.36 + .02 * medio + .03 * gde + .05 * ray + .045 * hada * (1 - temple) - .10 * suave(.05, .0, t) + .09 * plano + .44 * temple + .16 * nervio, [(66, 66, 67), (108, 108, 108), (148, 148, 147), (190, 190, 187), (238, 238, 235)])
    surco = np.exp(-(((t - .17) * h) / 3.0) ** 2) * suave(.05, .09, s) * suave(.86, .78, s)
    c = mez(c, rgb(48, 45, 42), surco * .72)
    c *= (1 + .16 * np.exp(-(((t + onda - .64) * h) / 1.8) ** 2) - .20 * np.exp(-(((t + onda - .57) * h) / 2.4) ** 2))[..., None]
    c = mez(c, rampa(.5 + .2 * medio, [(82, 48, 28), (124, 78, 46), (152, 108, 72)]), ox * .8)
    L.poner("filo", c, .12 * fino + .5 * nervio + .2 * ray - 2.6 * surco - 3.0 * suave(.80, 1.0, t) - 1.2 * ox, .40 + .42 * ox + .08 * n01(medio) - .12 * temple * (1 - ox), metal=.30 * (1 - ox), fuerza=.8, ao=.6, radio=4)


@material(7021)
def trenza(L):
    """La cinta que envuelve el puño, cruzada: quedan rombos por donde se ve el cuero de raya, claro y granulado."""
    h, w = tam("trenza")
    Y, X = cuadricula(h, w)
    fino, medio = ruido(h, w, .7), ruido(h, w, 1.4)
    p = w / 14
    u, v = (X / p) % 1 - .5, (Y / (h / 2)) % 1 - .5
    rombo = suave(.02, -.05, np.abs(u) / .30 + np.abs(v) / .36 - 1)
    hilo = np.sin((X + np.where((np.floor(Y / (h / 4)) % 2) == 0, 1, -1) * Y * 1.2) * 1.5)
    lum = .66 + .05 * medio + .05 * hilo - .16 * suave(.5, .1, np.abs(u) / .30 + np.abs(v) / .36 - 1)
    c = mez(np.repeat(lum[..., None], 3, 2), rgb(214, 206, 184) * (1 + .10 * fino)[..., None], rombo)
    L.poner("trenza", c, 5 * (1 - rombo) + .5 * hilo * (1 - rombo) + .8 * fino * rombo, .86, masc=1 - rombo, fuerza=.8, ao=1.0, radio=4, mugre=.35)


@material(7022)
def sombrilla(L):
    """Papel aceitado sobre varillas: cuatro gajos del color del reino con un aro crudo cerca del borde."""
    h, w = tam("sombrilla")
    Y, X = cuadricula(h, w)
    fino, medio, gde = ruido(h, w, .9), ruido(h, w, 1.5), ruido(h, w, 2.0)
    g = w / 4
    dx = np.abs((X % g) - g / 2)                       # 0 = el medio del gajo; las varillas, en las dos orillas
    r = Y / (h - 1)
    var = np.maximum(suave(g / 2 - 3.4, g / 2 - 1.6, dx), suave(1.8, .8, dx) * .55)
    aro = suave(.105, .090, np.abs(r - .74))
    tapa = suave(.10, .08, r)
    lum = .70 + .05 * medio + .05 * gde + .08 * suave(g / 2, 0, dx) - .10 * suave(.94, 1.0, r)
    c = mez(np.repeat(lum[..., None], 3, 2), P.CRUDO * (.38 + .86 * lum)[..., None], aro)
    osc = np.maximum(var * .62, tapa)
    c = mez(c, rgb(58, 42, 32), osc)
    L.poner("sombrilla", c, 2.4 * var - 1.2 * suave(g / 2, 0, dx) + .4 * medio + .2 * fino, .62, masc=np.clip((1 - aro) * (1 - osc), 0, 1), fuerza=.6, ao=.8, radio=4, mugre=.2)
