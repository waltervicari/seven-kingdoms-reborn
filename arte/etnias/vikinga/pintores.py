"""Los materiales propios de los vikingos: una función por franja de datos.py, con el mismo nombre. La semilla es de cada una y no se cambia: así, retocar
una no mueve las demás. arte/etnias/construir.sh vikinga texturas:centeno repinta una sola.

Los colores salen de los dibujos de 1997 (VI-1-1 a VI-3-4): techos tostados con filos casi blancos, piedra gris y sogas negras.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import numpy as np

import pinturas as P
from lienzo import G, borrosa, cuadricula, f32, material, mez, n01, rampa, rgb, ruido, suave, tam
from pintar_piedra import _hiladas, _tallar


@material(4001)
def centeno(L):
    """Paja larga de centeno puesta a mano, sin las capas marcadas de la normanda: tallos seguidos, mechones más claros y, cada tanto, una soga fina."""
    h, w = tam("centeno")
    Y, X = cuadricula(h, w)
    fibra, gruesa = ruido(h, w, .85, ax=1.0, ay=22), ruido(h, w, 1.25, ax=1.0, ay=14)
    medio, gde, mechon = ruido(h, w, 1.5), ruido(h, w, 2.0), ruido(h, w, 1.5, ax=1.0, ay=5)
    c = rampa(.50 + .17 * gruesa + .12 * fibra + .10 * mechon + .06 * gde, [(126, 98, 68), (180, 144, 102), (218, 186, 142), (242, 222, 184)])
    c = mez(c, c * rgb(228, 200, 176), suave(.3, 1.6, gde) * .5)
    c = mez(c, c * .70, suave(.6, 1.9, ruido(h, w, 1.4, ax=.9, ay=6)) * .55)            # lenguas mojadas
    alt = 2.0 * fibra + 2.6 * gruesa + 2.2 * mechon
    for k in range(5):                                                                 # las sogas de paja que la aprietan
        y0 = (k + .62) * h / 5
        q = np.abs(Y - y0 - 5.0 * medio - 7 * gde)
        v, hunde = suave(2.7, 1.6, q), suave(14, 2, q)
        c = mez(c * (1 - .05 * hunde)[..., None], rgb(176, 142, 102) * (.82 + .30 * n01(fibra) + .16 * np.sin((X + Y) * .9))[..., None], v)
        alt = alt - 1.6 * hunde + 3 * v
    L.poner("centeno", c, alt, .96, fuerza=.75, ao=.7, radio=6, filo=.10, mugre=.26)


@material(4002)
def lajas(L):
    """Pared de piedra seca: lajas finas y largas, acostadas, sin barro. Las juntas son huecos negros."""
    h, w = tam("lajas")
    d, i, lx, ly, n = _hiladas(h, w, 16, 20, 118, .5, 4.5, 9.0)
    fino, medio, gde = ruido(h, w, .9), ruido(h, w, 1.5), ruido(h, w, 2.0)
    parte, medida = (G.random(n) < .30)[i], G.uniform(-4, 4, n)[i]           # las que son dos lajas finas, una sobre otra
    d = np.where(parte, np.minimum(d, np.abs(ly - medida - 1.8 * medio) - .4), d)
    i, n = i + n * (parte & (ly > medida)), 2 * n
    d = d - np.maximum(0, medio - .4) * 2.6 - np.abs(fino) * .3
    sale = G.normal(0, 1.7, n)[i]
    alt = _tallar(d, i, n, lx, ly, 16, medio, fino, (5.0, 8.0), .05, 2, (.6, 1.4)) + sale
    piedra = suave(-.2, 1.6, d)
    c = rampa(.5 + G.normal(0, .20, n)[i] + .09 * medio, [(126, 124, 124), (154, 151, 148), (178, 173, 166), (198, 193, 182)])
    c = mez(c, c * rgb(250, 226, 200), (G.random(n) < .22)[i] * .6)
    c *= (1 + .09 * medio + .07 * fino)[..., None]
    c *= (1 + .07 * np.sin(ly * 1.5 + 2.4 * medio))[..., None]                          # las vetas de la laja, acostadas
    liq = suave(1.05, 1.8, ruido(h, w, 1.25))
    c = mez(c, rgb(206, 206, 186), liq * .6 * piedra)
    c = mez(c, rgb(196, 160, 74), suave(1.9, 2.5, ruido(h, w, 1.25)) * .55 * piedra)    # liquen
    hueco = mez(rgb(112, 103, 92), rgb(114, 112, 82), suave(.5, 1.6, gde + .4 * medio) * .8)
    L.poner("lajas", mez(hueco, c, piedra), np.where(piedra > .02, alt, -2.0) * np.maximum(piedra, .1), .90 - .04 * n01(medio), fuerza=.65, ao=.40, radio=6, filo=.06, mugre=.14)


def _vecinos(h, w, nx, ny, azar=.30, tuerce=5):
    """Celdas que se repiten a lo ancho: número de celda y distancia al borde con la vecina."""
    Y, X = cuadricula(h, w)
    X, Y = X + tuerce * ruido(h, w, 1.9), Y + tuerce * ruido(h, w, 1.9)
    gx, gy = np.meshgrid(np.arange(nx), np.arange(ny))
    px = ((gx + .5 + .5 * (gy % 2) + G.uniform(-azar, azar, gx.shape)) * w / nx).ravel() % w
    py = ((gy + .5 + G.uniform(-azar, azar, gy.shape)) * h / ny).ravel()
    f1, f2, cual = np.full((h, w), 1e9, f32), np.full((h, w), 1e9, f32), np.zeros((h, w), int)
    for k, (a, b) in enumerate(zip(px, py)):
        dx = np.abs(X - a)
        q = np.hypot(np.minimum(dx, w - dx), Y - b)
        m = q < f1
        f2 = np.where(m, f1, np.minimum(f2, q))
        f1 = np.where(m, q, f1)
        cual[m] = k
    return cual, (f2 - f1) / 2, len(px)


@material(4003)
def cuero(L):
    """Pieles de vaca, oveja y ciervo cosidas unas con otras, con el pelo para afuera: así corre el agua."""
    h, w = tam("cuero")
    i, d, n = _vecinos(h, w, 11, 2, .46, 13)
    Y, X = cuadricula(h, w)
    pelo, medio, gde = ruido(h, w, .9, ax=1.0, ay=8), ruido(h, w, 1.5), ruido(h, w, 2.1)
    pal = np.array([(224, 198, 158), (210, 176, 132), (184, 144, 102), (232, 212, 178), (200, 164, 124), (216, 188, 150)], f32) / 255
    c = pal[G.choice(len(pal), n, p=[.24, .22, .10, .16, .12, .16])][i] * G.uniform(.92, 1.08, n)[i][..., None]
    mancha = suave(.75, 1.05, ruido(h, w, 1.9, corte=.006)) * (G.random(n) < .30)[i]
    c = mez(c, rgb(142, 100, 66) * (1 + .2 * pelo)[..., None], mancha * .8)
    c = mez(c, c * rgb(214, 186, 152), suave(26, 4, d) * .6)                            # el borde, más oscuro y curtido
    c *= (1 + .10 * pelo + .06 * medio)[..., None]
    junta = suave(2.4, .9, d)
    punto = suave(9.0, 7.0, d) * (np.sin((X + Y * .6) * .62) > .45)                     # las puntadas
    c = mez(mez(c, rgb(112, 80, 54), junta), rgb(124, 92, 64), punto * (1 - junta) * .7)
    alt = 5 * suave(0, 12, d) + 1.0 * pelo + 2.4 * medio + 3.0 * gde + 1.6 * punto
    L.poner("cuero", c, alt, .86, fuerza=.60, ao=.9, radio=6, filo=.06, mugre=.25)


@material(4004)
def turba(L):
    """Tepes: panes de pasto cortados y puestos como tejas, con el pasto ya seco. Claro y pajizo, para despegarse del prado."""
    h, w = tam("turba")
    Y, X = cuadricula(h, w)
    hoja, gruesa = ruido(h, w, .8, ax=1.0, ay=7), ruido(h, w, 1.2, ax=1.0, ay=4)
    medio, gde = ruido(h, w, 1.5), ruido(h, w, 2.0)
    filas = 4
    q = (Y + 7 * medio + 4 * gde) * filas / h
    f, dy = np.clip(np.floor(q).astype(int), 0, filas - 1), q % 1
    c = rampa(.54 + .16 * hoja + .13 * gruesa + .10 * gde + .10 * (dy - .5), [(98, 84, 46), (154, 134, 80), (200, 178, 116), (230, 212, 160)])
    c = mez(c, rgb(118, 122, 56) * (1 + .22 * hoja)[..., None], suave(.45, 1.6, ruido(h, w, 1.8)) * .7)          # lo que sigue verde
    c = mez(c, rgb(150, 112, 66) * (1 + .18 * gruesa)[..., None], suave(1.0, 1.9, ruido(h, w, 1.7)) * .7)         # lo que se secó del todo
    corte = suave(.12, .02, dy) * (f > 0)
    c = mez(c, rgb(70, 52, 34) * (1 + .2 * medio)[..., None], corte * .85)
    flor = suave(2.35, 2.6, ruido(h, w, .55)) * suave(.0, .9, ruido(h, w, 1.7))
    c = mez(c, rgb(246, 238, 206), flor)
    L.poner("turba", c, 6 * dy + 2.2 * hoja + 2.6 * gruesa, .97, fuerza=.80, ao=1.0, radio=6, filo=.10, mugre=.30)


def _dentro(X, Y, pts, borde=1.2):
    """1 adentro de un polígono convexo y 0 afuera, con el filo suave. pts, en el sentido de las agujas mirando con la Y para abajo."""
    d = np.full(X.shape, 1e9, f32)
    for (xa, ya), (xb, yb) in zip(pts, pts[1:] + pts[:1]):
        l = math.hypot(xb - xa, yb - ya)
        d = np.minimum(d, ((xb - xa) * (Y - ya) - (yb - ya) * (X - xa)) / l)
    return suave(-borde, borde, d)


@material(4005)
def cuervo(L):
    """La bandera: un cuervo con las alas abiertas, como en las monedas de los reyes daneses de York. x va del mástil a la punta."""
    def dibujo(X, Y, w, h):
        cx, cy, e = .40 * w, .43 * h, h / 224
        x, y = (X - cx) / e, (Y - cy) / e
        r = np.zeros(X.shape, f32)
        cuerpo = suave(1.06, .96, np.hypot(x / 17, (y - 6) / 40))
        cabeza = suave(1.08, .94, np.hypot((x - 6) / 14, (y + 42) / 13))
        pico = _dentro(x, y, [(15, -51), (41, -40), (15, -35)])
        cola = _dentro(x, y, [(-9, 34), (9, 34), (24, 78), (-24, 78)]) * (1 - .9 * suave(1.6, .6, np.abs(np.abs(x) - (y - 30) * .24)) * (y > 52))
        for q in (cuerpo, cabeza, pico, cola):
            r = np.maximum(r, q)
        for s in (-1, 1):
            u = x * s
            ala = _dentro(u, y, [(6, -26), (46, -52), (84, -40), (60, -8), (10, 14)])
            r = np.maximum(r, ala)
            for k in range(5):                                      # las plumas largas
                a, b = (78 - 15 * k, -42 + 7 * k), (96 - 17 * k, 26 + 7 * k)
                r = np.maximum(r, _dentro(u, y, [(a[0] - 7, a[1]), (a[0] + 6, a[1]), (b[0] + 2, b[1]), (b[0] - 9, b[1] - 6)]))
        ojo = suave(4.2, 3.0, np.hypot(x - 9, y + 44))
        return r * (1 - ojo)
    P.tela(L, "cuervo", dibujo, ribete=9)


@material(4006)
def rodela(L):
    """El escudo redondo de los dibujos: borde ancho y claro de cuero crudo, el campo del color del reino y tres brazos claros que giran."""
    def dibujo(X, Y, w, h):
        x, y = (X - w / 2) / (w / 2), (Y - h / 2) / (h / 2)
        r, a = np.hypot(x, y), np.arctan2(y, x)
        borde = suave(.76, .79, r)
        brazo = suave(.80, .90, np.cos(3 * (a + 1.9 * r))) * suave(.30, .36, r)
        return np.maximum(borde, brazo * .9)
    P.tela(L, "rodela", dibujo, ribete=0, claridad=.76)


@material(4007)
def abedul(L):
    h, w = tam("abedul")
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.5), ruido(h, w, 2.0)
    c = rampa(.62 + .16 * gde + .10 * medio, [(176, 158, 134), (216, 204, 184), (238, 232, 218)]) * (1 + .04 * fino)[..., None]
    raya = suave(1.25, 1.7, ruido(h, w, 1.1, ax=7.0, ay=1.0))                           # las rayas negras, acostadas
    c = mez(c, rgb(58, 48, 42), raya * .9)
    c = mez(c, rgb(196, 140, 98), suave(1.2, 1.9, ruido(h, w, 1.7)) * .7)               # donde se peló
    L.poner("abedul", c, 1.2 * medio - 2.2 * raya + .5 * fino, .80, fuerza=.6, ao=.8, radio=5)


@material(4008)
def talla(L):
    """Roble tallado: una cinta que se cruza consigo misma, del ancho de la tabla."""
    h, w = tam("talla")
    Y, X = cuadricula(h, w)
    veta, medio = ruido(h, w, 1.0, ax=9, ay=1), ruido(h, w, 1.5)
    c = rampa(.52 + .14 * veta + .10 * medio, [(120, 92, 62), (172, 138, 98), (208, 178, 136), (228, 206, 170)])
    lazo = np.zeros((h, w), f32)
    for fase in (0, math.pi):
        y0 = h / 2 + h * .27 * np.sin(X * 2 * math.pi * 7 / w + fase)
        q = np.abs(Y - y0) / np.sqrt(1 + (h * .27 * 2 * math.pi * 7 / w * np.cos(X * 2 * math.pi * 7 / w + fase)) ** 2)
        lazo = np.maximum(lazo, suave(8.5, 6.5, q) * (1 - .55 * suave(2.2, 1.0, q)))
    borde = suave(7, 5, np.minimum(Y, h - 1 - Y))
    alto = np.maximum(lazo, borde)
    c = mez(c * .80, c * 1.06, alto)
    L.poner("talla", c, 4 * alto + .8 * veta, .82, fuerza=.8, ao=.7, radio=5, filo=.12, mugre=.25)


# ---------- las del fuerte ----------
@material(4009)
def broquel(L):
    """El escudo gigante: siete tablas de tilo pintadas del color del reino, con cuatro aspas claras que giran, contorno negro, y la pintura saltada donde
    se juntan las tablas y donde pegaron. El borde de cuero y el umbo los pone el modelo."""
    h, w = tam("broquel")
    Y, X = cuadricula(h, w)
    x, y = (X - (w - 1) / 2) / (w / 2), (Y - (h - 1) / 2) / (h / 2)
    r, a = np.hypot(x, y), np.arctan2(y, x)
    veta, fino, medio, gde = ruido(h, w, 1.0, ax=1, ay=10), ruido(h, w, .8), ruido(h, w, 1.4), ruido(h, w, 2.0)
    q = np.cos(4 * (a + 1.25 * r + .02 * medio))
    aspa = suave(.30, .37, q) * suave(.33, .35, r)
    raya = suave(.13, .08, np.abs(q - .30)) * suave(.33, .35, r)                          # el contorno
    aro = suave(.30, .32, r) * suave(.37, .35, r)
    orla = suave(.875, .89, r)
    paso = w / 7
    rend = suave(2.4, .9, np.abs((X % paso) - paso / 2 + .8 * gde))                       # la rendija entre dos tablas
    tono = (np.floor(X / paso + .5) * 7.3 % 1 - .5) * .16                                      # cada tabla tomó distinto la pintura
    lum = .66 + tono + .05 * veta + .05 * medio + .04 * gde
    reino = np.repeat(np.clip(lum, 0, 1)[..., None], 3, 2)
    crema = rampa(.70 + tono + .07 * veta + .06 * medio, [(136, 112, 82), (196, 176, 140), (232, 218, 188), (244, 234, 210)])
    c = mez(reino, crema, np.maximum(aspa, orla))
    negro = np.maximum(raya, np.maximum(aro, suave(.02, .008, np.abs(r - .88))))
    c = mez(c, rgb(38, 32, 28), negro * .88)
    salto = suave(1.35, 1.85, ruido(h, w, 1.3, ay=3) + .5 * fino + .9 * suave(7, 1, np.abs((X % paso) - paso / 2)) + .7 * suave(.80, .98, r) + .7 * suave(.42, .30, r))
    tajo = np.zeros((h, w), f32)                                                          # los tajos de la última pelea
    for cx, cy, an, l in ((.42, -.30, .6, .20), (-.35, .38, 1.1, .16), (.10, .62, -.3, .18), (-.55, -.25, 2.2, .13), (.62, .22, 1.4, .12)):
        u, v = (x - cx) * math.cos(an) + (y - cy) * math.sin(an), -(x - cx) * math.sin(an) + (y - cy) * math.cos(an)
        tajo = np.maximum(tajo, suave(1.0, .6, np.hypot(u / l, v / .016)))
    madera = rampa(.55 + .12 * veta + .10 * medio, [(96, 74, 52), (150, 122, 88), (196, 170, 132)])
    c = mez(c, madera, np.maximum(salto * .9, tajo))
    c = mez(c, rgb(26, 22, 20), rend * .85)
    masc = np.clip((1 - np.maximum(aspa, orla)) * (1 - negro) * (1 - np.maximum(salto * .9, tajo)) * (1 - rend), 0, 1) * .97
    L.poner("broquel", c, .7 * veta + .3 * fino - 3.0 * rend - 1.0 * salto - 2.4 * tajo, .80, masc=masc, fuerza=.7, ao=.8, radio=4, filo=.08, mugre=.25)


@material(4010)
def roda(L):
    """La roda de un barco, a la manera de Oseberg: al medio, bestias que se agarran unas a otras; a los costados, una moldura; y atrás, la crin."""
    h, w = tam("roda")
    Y, X = cuadricula(h, w)
    veta, medio, fino = ruido(h, w, 1.0, ax=9, ay=1), ruido(h, w, 1.5), ruido(h, w, .8)
    c = rampa(.50 + .13 * veta + .10 * medio, [(104, 74, 48), (158, 118, 80), (202, 164, 118), (226, 198, 156)])
    alto, y = np.zeros((h, w), f32), Y - h / 2
    A, n = 30, 5
    for fase in (0, 2 * math.pi / 3, 4 * math.pi / 3):                                    # tres cuerpos trenzados, anchos y con su raya al medio
        an = X * 2 * math.pi * n / w + fase
        y0, dy = A * np.sin(an) + 7 * np.sin(2 * an), A * 2 * math.pi * n / w * np.cos(an) + 14 * 2 * math.pi * n / w * np.cos(2 * an)
        q = np.abs(y - y0) / np.sqrt(1 + dy ** 2)
        cuerpo = suave(9.5, 7.0, q)
        arriba = .75 + .25 * np.sin(an * 1.5 + fase)                                      # pasa por arriba y por abajo
        alto = np.maximum(alto * (1 - .8 * cuerpo * (arriba > .8)), cuerpo * arriba * (1 - .5 * suave(2.4, 1.1, q)))
    for k in range(2 * n):                                                                # los ojos de las bestias
        cx, cy = (k + .5) * w / (2 * n), (22 if k % 2 else -22)
        d = np.hypot(X - cx, y - cy)
        alto = np.maximum(alto * suave(4, 8, d), suave(7.5, 6, d) * (1 - .8 * suave(3.6, 2.4, d)))
    borde = np.abs(y)
    mold = suave(50, 52, borde) * suave(60, 58, borde)
    crin = suave(61, 63, borde) * (.5 + .5 * suave(-.3, .3, np.sin((X + borde * .8) * 2 * math.pi / 16)))
    alto = np.maximum(np.maximum(alto * suave(50, 47, borde), mold), crin)
    c = mez(c * .52, c * 1.10, alto)
    c = mez(c, rgb(44, 34, 28), suave(.35, .05, alto) * .45)
    L.poner("roda", c, 5.0 * alto + .8 * veta + .2 * fino, .80, fuerza=.8, ao=.9, radio=5, filo=.14, mugre=.35)


@material(4011)
def hojaza(L):
    """Media hoja de hacha danesa, con hilos de plata embutidos como la de Mammen: una planta que se enrosca. El filo, recién afilado. Con poco metal,
    como las otras hojas gigantes: si no, refleja el cielo y parece piedra azul."""
    from pintar_piedra import facetas
    h, w = tam("hojaza")
    Y, X = cuadricula(h, w)
    t, s = X / (w - 1), Y / (h - 1)
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.3), ruido(h, w, 1.8)
    mar, ray = facetas(h, w, 30, .6, .10), ruido(h, w, .8, ax=.12, ay=2.2)
    bisel, lomo = suave(.80, .825, t + .006 * medio), suave(.24, .0, t)
    ox = np.clip(suave(1.1, 1.95, ruido(h, w, 1.25) + .35 * fino + 1.3 * lomo - 1.6 * bisel), 0, 1)
    v = .30 + .06 * medio + .04 * gde + .04 * mar + .04 * ray - .12 * lomo + bisel * (.44 + .05 * ray)
    c = rampa(v, [(66, 65, 63), (106, 105, 102), (146, 145, 141), (186, 185, 180), (240, 239, 234)])
    plata = np.zeros((h, w), f32)
    def hilo(px, py, an):
        nonlocal plata
        d = np.full((h, w), 1e9, f32)
        for (xa, ya), (xb, yb) in zip(zip(px, py), zip(px[1:], py[1:])):
            l2 = (xb - xa) ** 2 + (yb - ya) ** 2
            k = np.clip(((X - xa) * (xb - xa) + (Y - ya) * (yb - ya)) / l2, 0, 1)
            d = np.minimum(d, np.hypot(X - xa - k * (xb - xa), Y - ya - k * (yb - ya)))
        plata = np.maximum(plata, suave(an + .8, an - .4, d))
    q = np.linspace(0, 1, 26)
    hilo(24 + 128 * q, 6 + 74 * q ** 1.7, 1.7)                                            # el tallo, del ojo a la punta
    for x0, y0, R, gi, sg in ((92, 14, 22, .2, 1), (134, 34, 19, 1.1, -1), (150, 92, 15, 1.7, 1), (70, 44, 15, 2.4, -1)):      # los zarcillos
        an = gi + sg * q * 2 * math.pi * 1.35
        hilo(x0 + R * (1 - .75 * q) * np.cos(an), y0 + R * (1 - .75 * q) * np.sin(an), 1.5)
    plata = np.maximum(plata, suave(2.2, 1.0, np.abs((t - .755) * w)))
    plata *= suave(.04, .08, t)
    c = mez(c, rgb(40, 37, 34), suave(0, .4, borrosa(plata, 1.6)) * .55)
    c = mez(c, rgb(232, 230, 220), plata * .95)
    c = mez(c, rampa(.5 + .2 * medio, [(82, 48, 28), (124, 78, 46), (152, 108, 72)]), ox * .75 * (1 - plata * .6))
    L.poner("hojaza", c, .60 * mar + .12 * fino + .30 * ray * bisel - 5.0 * bisel * suave(.82, 1.0, t) + 1.0 * plata - 1.2 * ox, .42 + .42 * ox + .08 * n01(medio) - .12 * bisel * (1 - ox), metal=.28 * (1 - ox), fuerza=.8,
            ao=.6, radio=4)
