"""Los materiales propios de lo persa: una función por franja de datos.py, con el mismo nombre. La semilla es de cada una y no se cambia: así, retocar
una no mueve las demás. arte/etnias/construir.sh persa texturas:barro repinta una sola. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import numpy as np

import pinturas as P
from atlas import REG
from datos import RENGLONES
from lienzo import G, borrosa, cuadricula, f32, material, mez, n01, rampa, rgb, ruido, suave, tam

CREMA, TURQUESA = rgb(232, 224, 200), [(14, 70, 86), (26, 112, 126), (52, 150, 158), (122, 194, 192)]
# El barro de las paredes, ocre rosado como la tierra de la meseta. De lejos es lo que las separa de las egipcias, que son de cal
BARRO, SALTADO = [(126, 86, 59), (170, 120, 85), (200, 151, 109), (220, 177, 134)], rgb(188, 138, 98)


@material(3501)
def barro(L):
    """Barro y paja picada, el «kahgel» que todavía se pasa cada otoño: ocre rosado, con la paja a la vista y el ladrillo crudo asomando donde se cayó."""
    h, w = tam("barro")
    Y, X = cuadricula(h, w)
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.5), ruido(h, w, 2.1)
    mano = ruido(h, w, 1.4, ax=.8, ay=.8, corte=.004)
    alt = 2.2 * ruido(h, w, 1.5, ax=2.0) + 1.1 * medio + .4 * fino
    c = rampa(.62 + .12 * gde + .08 * medio + .05 * mano, BARRO) * (1 + .035 * fino)[..., None]
    c = mez(c, c * .82, suave(.3, 1.9, ruido(h, w, 1.9)) * .5)
    c = mez(c, c * .74, suave(.7, 2.1, ruido(h, w, 1.4, ax=.35, ay=7)) * .45)             # por donde corrió el agua
    paja = suave(1.75, 2.3, ruido(h, w, .55, ax=.5, ay=3.2)) + suave(1.75, 2.3, ruido(h, w, .55, ax=3.2, ay=.5))
    c = mez(c, rgb(228, 190, 132) * (.95 + .05 * medio)[..., None], np.clip(paja, 0, 1) * .55)
    gr = suave(.05, .0, np.abs(ruido(h, w, 1.5, corte=.006))) * suave(.2, 1.1, ruido(h, w, 1.9, corte=.002)) * .6
    alt, c = alt - gr * 2.6, mez(c, c * .55, gr)
    # donde se cayó, las hiladas de adobe
    fil = np.floor(Y / 30).astype(int)
    bx = (X + 32 * (fil % 2)) % 64
    borde = np.minimum(np.minimum(bx, 64 - bx), np.minimum(Y % 30, 30 - Y % 30)) + 1.1 * medio
    ton = G.normal(0, .10, (17, 33))[fil % 17, ((X + 32 * (fil % 2)) // 64).astype(int) % 32]
    lad = mez(rgb(120, 84, 58) * np.ones((h, w, 1), f32), rampa(.5 + ton + .1 * medio, [(108, 72, 48), (138, 96, 66), (164, 118, 84)]), suave(1.0, 3.4, borde))
    z = ruido(h, w, 1.9, corte=.0045) + .10 * fino
    pel, filo = suave(1.72, 1.80, z), suave(1.52, 1.72, z) * suave(1.80, 1.72, z)
    c = mez(mez(c, lad, pel), np.minimum(1, c * 1.12), filo * .5)
    alt = alt * (1 - pel) + pel * (-5 + 2.6 * suave(1.0, 4.0, borde) + .6 * medio)
    L.poner("barro", c, alt, .95 - .03 * n01(medio), fuerza=.75, ao=1.0, radio=6, mugre=.22)


@material(3502)
def adobe(L):
    h, w = tam("adobe")
    P.bloques(L, "adobe", [(126, 86, 58), (166, 118, 82), (195, 148, 106), (216, 174, 130)], alto=h / RENGLONES, ancho=66, junta=(168, 124, 92), hondo=2.8, canto=5.0, desparejo=.13, tono=.15)
    # el barro con que se lo tapa, que queda a manchones: sin él parece ladrillo de fábrica
    x, y, _, _ = REG["adobe"]
    z = (slice(y, y + h), slice(x, x + w))
    medio, fino = ruido(h, w, 1.5), ruido(h, w, .8)
    k = suave(.25, 1.0, ruido(h, w, 1.8, corte=.003) + .12 * fino) * .92
    L.col[z] = mez(L.col[z], rampa(.62 + .12 * medio + .04 * fino, BARRO), k)
    L.nor[z] = mez(L.nor[z], np.array((0, 0, 1), f32), k * .7)


@material(3503)
def azulejo(L):
    """Ladrillo vidriado, como los de Susa y Persépolis: una fila de rosetas de doce pétalos entre dos guardas de triángulos. En los dibujos del juego es
    la banda verde agua que corre abajo de las almenas de la sede."""
    h, w = tam("azulejo")
    Y, X = cuadricula(h, w)
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.4), ruido(h, w, 2.0)
    paso = 64
    pieza = (X // paso).astype(int)
    c = rampa(.42 + G.normal(0, .10, w // paso + 1)[pieza] + .10 * gde + .07 * medio, TURQUESA)
    dx, dy = X % paso - paso / 2, Y - h / 2
    r, a = np.hypot(dx, dy), np.arctan2(dy, dx)
    k = np.abs((a * 12 / (2 * math.pi)) % 1 - .5) * 2                    # 0 en el medio de cada pétalo... o 1: da igual, son doce
    petalo = suave(.86, .62, k) * suave(7.0, 8.5, r) * suave(23.5 - 3.5 * k * k, 21.5 - 3.5 * k * k, r)
    c = mez(c, CREMA * (.96 + .05 * medio)[..., None], petalo)
    c = mez(c, rgb(206, 160, 78) * np.ones((h, w, 1), f32), suave(6.6, 5.2, r))
    d = np.minimum(Y, h - 1 - Y)                                          # las guardas, iguales arriba y abajo
    c = mez(c, CREMA * np.ones((h, w, 1), f32), suave(6.0, 4.6, d) + suave(1.2, .4, np.abs(d - 19.5)))
    tri = (d > 7) & (d < 18) & ((d - 7) / 11 > np.abs((X / 16) % 1 - .5) * 2)
    c = mez(c, rgb(198, 150, 76) * np.ones((h, w, 1), f32), tri * .92)
    jx = np.minimum(X % paso, paso - X % paso)
    junta = suave(1.6, .5, jx)
    salt = suave(1.55, 1.75, ruido(h, w, 1.5, corte=.008) + .15 * fino)      # donde saltó el vidriado
    c = mez(mez(c, c * .45, junta), SALTADO * (1 + .1 * medio)[..., None], salt)
    alt = 1.2 * suave(.5, 3.0, jx) + .9 * petalo + .25 * medio - 2.2 * salt
    L.poner("azulejo", c, alt, .34 + .5 * salt + .05 * n01(gde), fuerza=.7, ao=.7, radio=4)


@material(3504)
def insignia(L):
    """El disco alado de Persépolis, que es también el dios persa del juego: disco, dos alas anchas con sus plumas, cola en abanico y las dos cintas."""
    def dibujo(X, Y, w, h):
        x, y = (X - .98 * h) / h, (Y - .43 * h) / h
        ax = np.abs(x)
        r = np.hypot(x, y)
        disco = suave(.150, .138, r) * (1 - suave(.112, .100, r) * suave(.058, .070, r))
        alza = .055 * suave(.15, .72, ax)                                 # las puntas suben un poco
        y2 = y + alza
        surco = lambda q, n: 1 - .9 * suave(.40, .47, np.abs((q * n) % 1 - .5))
        fila = lambda y0, y1, hasta, n: (suave(y0 - .008, y0 + .006, y2) * suave(y1 + .008, y1 - .006, y2) * suave(hasta + .01, hasta - .01, ax) * suave(.165, .180, ax)
                                         * surco(ax - .17, n))
        alas = np.maximum.reduce([fila(-.125, -.050, .80, 11), fila(-.033, .042, .72, 11), fila(.059, .130, .54, 11)])
        cy = y - .16
        cola = suave(0, .012, cy) * suave(.255, .240, cy) * suave(.065 + .42 * cy, .050 + .42 * cy, ax) * surco(x / (.10 + .8 * np.maximum(cy, 0)) + .5, 2.5)
        t = np.clip((y - .13) / .27, 0, 1)
        cinta = suave(.020, .010, np.abs(ax - (.15 + .15 * t + .03 * np.sin(t * 6)))) * suave(.12, .14, y) * suave(.41, .39, y)
        return np.clip(np.maximum.reduce([disco, alas, cola, cinta]), 0, 1)
    P.tela(L, "insignia", dibujo)


def _alfombra(X, Y, w, h):
    """El dibujo de los dos tapices, de 0 a 2: estrellas de cuatro puntas en su cuadrícula, y una guarda de cuadros. Como el de Pazyryk, la alfombra más
    vieja que se conserva, que es de tiempos aqueménidas. Devuelve (claro, guarda)."""
    d = np.minimum(np.minimum(X - 10, w - 11 - X), np.minimum(Y, h - 1 - Y))
    adentro = suave(39, 40, d)
    gx, gy = (w - 100) / 5, (h - 80) / 3
    a, b = ((X - 50) / gx) % 1 - .5, ((Y - 40) / gy) % 1 - .5
    r, an = np.hypot(a, b), np.arctan2(b, a)
    estrella = suave(.03, -.03, r - (.20 + .17 * np.abs(np.cos(2 * an)) ** 3)) * suave(.05, .08, r)
    reja = suave(.045, .025, .5 - np.maximum(np.abs(a), np.abs(b)))
    guarda = suave(9, 10, d) * suave(35, 34, d)
    fx, fy = (X / 18) % 1 - .5, (Y / 18) % 1 - .5
    cuadros = suave(.34, .26, np.abs(fx) + np.abs(fy)) * suave(12, 13, d) * suave(32, 31, d)
    filetes = np.maximum(suave(2.2, 1.0, np.abs(d - 8)), suave(2.2, 1.0, np.abs(d - 37)))
    fleco = np.maximum(suave(10, 8, X), suave(w - 11, w - 9, X)) * (.5 + .5 * np.sign(np.sin(Y * 2 * math.pi / 8)))
    return np.clip(np.maximum.reduce([np.maximum(estrella, reja) * adentro, cuadros, filetes, fleco]), 0, 1), guarda


@material(3505)
def tapiz(L):
    P.tela(L, "tapiz", lambda X, Y, w, h: _alfombra(X, Y, w, h)[0], ribete=0, claridad=.66)


@material(3506)
def tapete(L):
    h, w = tam("tapete")
    Y, X = cuadricula(h, w)
    claro, guarda = _alfombra(X, Y, w, h)
    medio, fino = ruido(h, w, 1.5), ruido(h, w, .8)
    tr = np.sin(X * 2 * math.pi / 3) * .5 + np.sin(Y * 2 * math.pi / 3) * .5
    c = mez(rgb(46, 62, 92) * np.ones((h, w, 1), f32), rgb(126, 82, 52), guarda)
    c = mez(c, rgb(216, 200, 162), claro * .92) * (1 + .07 * medio + .04 * fino + .03 * tr)[..., None]
    c = mez(c, rgb(150, 132, 108), suave(1.0, 2.0, ruido(h, w, 1.5)) * .35)
    L.poner("tapete", c, 1.0 * claro + .4 * tr + .5 * medio, .95, fuerza=.5, ao=.8, radio=4)


@material(3507)
def agua(L):
    h, w = tam("agua")
    medio, gde = ruido(h, w, 2.2), ruido(h, w, 2.4)
    c = rampa(.45 + .16 * gde + .10 * medio, [(20, 66, 74), (38, 104, 108), (74, 146, 142), (138, 190, 180)])
    L.poner("agua", c, 1.6 * medio, .14, fuerza=.5, ao=.0)


@material(3508)
def pintado(L):
    """Pintura del color del reino sobre el barro: se salta en los cantos y donde pega el agua."""
    h, w = tam("pintado")
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.5), ruido(h, w, 2.1)
    lum = .70 + .05 * gde + .05 * medio + .025 * fino
    salt = suave(1.95, 2.25, ruido(h, w, 1.3, corte=.01) + .25 * fino) * .75
    c = mez(np.repeat(lum[..., None], 3, 2), SALTADO * (1 + .06 * medio)[..., None], salt)
    L.poner("pintado", c, .8 * medio + .3 * fino - 1.6 * salt, .93, masc=1 - salt, fuerza=.7, ao=.8, radio=4)


@material(3509)
def yeso(L):
    P.revoque(L, "yeso", [(190, 180, 162), (224, 217, 203), (242, 238, 228), (252, 250, 245)], manchas=.35, grietas=.5, relieve=.6)


@material(3510)
def vidriado(L):
    h, w = tam("vidriado")
    medio, gde, fino = ruido(h, w, 1.5), ruido(h, w, 2.1), ruido(h, w, .8)
    c = rampa(.50 + .14 * gde + .08 * medio, TURQUESA)
    salt = suave(1.6, 1.8, ruido(h, w, 1.5, corte=.01) + .1 * fino)
    c = mez(c, SALTADO, salt)
    L.poner("vidriado", c, .5 * medio - 1.5 * salt, .32 + .5 * salt, fuerza=.6, ao=.6, radio=4)
