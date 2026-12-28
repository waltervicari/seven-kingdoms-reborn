"""Materiales listos para el atlas de una etnia, con los colores como parámetros: una pared de barro, bloques o ladrillos, tejas, paja o juncos, tela del
reino. Cada pintor de pintores.py llama a uno, o esculpe el suyo con lienzo.py (los ejemplos largos: arte/normandos/pintar_*.py). De sólo lectura.

colores = de oscuro a claro, tres o cuatro ternas de 0 a 255. Se pintan claros: lo que vale en el juego es lo pintado por el tono de la pieza, que
oscurece fácil y aclara hasta el doble. 448 píxeles son un casillero. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import numpy as np

from lienzo import G, borrosa, cuadricula, f32, mez, n01, rampa, rgb, ruido, suave, tam

CRUDO, LANA = rgb(210, 197, 166), rgb(44, 32, 25)      # el lino sin teñir y el ribete, los mismos de todas las telas del juego


def _rgb(c):
    return rgb(*c) if max(c) > 1 else np.array(c, f32)


def revoque(L, reg, colores, manchas=.6, grietas=.7, desconchado=None, relieve=1.0):
    """Barro o cal alisados a mano. desconchado = color de lo que se ve donde se cayó; None, entero."""
    h, w = tam(reg)
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.5), ruido(h, w, 2.1)
    alt = (2.0 * ruido(h, w, 1.5, ax=2.4) + medio + .35 * fino) * relieve
    c = rampa(.60 + .14 * gde + .09 * medio, colores) * (1 + .035 * fino)[..., None]
    c = mez(c, c * .80, suave(.1, 1.7, ruido(h, w, 1.9)) * manchas)
    c = mez(c, c * .72, suave(.5, 2.0, ruido(h, w, 1.4, ax=.35, ay=7)) * manchas * .8)      # por donde corrió el agua
    gr = suave(.055, .0, np.abs(ruido(h, w, 1.5, corte=.006))) * suave(.1, 1.0, ruido(h, w, 1.9, corte=.002)) * grietas
    alt -= gr * 2.8
    c = mez(c, c * .45, gr)
    if desconchado is not None:
        z = ruido(h, w, 1.9, corte=.0045) + .10 * fino
        pel, filo = suave(1.55, 1.68, z), suave(1.35, 1.55, z) * suave(1.68, 1.55, z)
        c = mez(mez(c, _rgb(desconchado) * (1 + .12 * medio + .08 * fino)[..., None], pel), np.minimum(1, c * 1.15), filo * .5)
        alt = alt * (1 - pel) + pel * (-5 + 1.4 * medio)
    L.poner(reg, c, alt, .95 - .03 * n01(medio), fuerza=.75, ao=1.1, radio=6, mugre=.25)


def bloques(L, reg, colores, alto=36, ancho=72, junta=(120, 104, 84), hondo=3.6, canto=5.0, desparejo=.10, tono=.22, trabado=True):
    """Hiladas de adobe, ladrillo o sillares, en píxeles. canto = cuánto se redondea cada pieza. El alto de la franja, un múltiplo de "alto"; si se
    repite, el ancho se acomoda solo."""
    h, w = tam(reg)
    filas = max(1, round(h / alto))
    Y, X = cuadricula(h, w)
    X = X + 2.2 * ruido(h, w, 1.8) * desparejo * 10 / 2
    Yt = np.clip(Y + 1.6 * ruido(h, w, 1.8) * desparejo * 10 / 2, 0, h - 1)
    f = np.minimum((Yt * filas / h).astype(int), filas - 1)
    n = max(1, round(w / ancho))
    borde, ton, inc = np.full((h, w), 1e9, f32), np.zeros((h, w), f32), np.zeros((h, w), f32)
    for q in range(filas):
        s = f == q
        largos = np.maximum(.45, G.normal(1, desparejo * 1.6, n))
        cortes = np.concatenate([[0], np.cumsum(largos) / largos.sum() * w])
        corre = (q % 2) * ancho / 2 if trabado else 0
        x = (X[s] + corre) % w
        k = np.clip(np.searchsorted(cortes, x, "right") - 1, 0, n - 1)
        y = Yt[s] - q * h / filas
        borde[s] = np.minimum(np.minimum(x - cortes[k], cortes[k + 1] - x), np.minimum(y, h / filas - y))
        ton[s] = G.normal(0, tono, n)[k]
        inc[s] = G.normal(0, .035, n)[k] * (y - h / filas / 2) + G.uniform(-1, 1, n)[k]
    fino, medio = ruido(h, w, .8), ruido(h, w, 1.4)
    k = suave(1.2, 1.2 + canto, borde + .8 * medio)
    c = rampa(.55 + ton + .10 * medio + .05 * fino, colores)
    c = mez(_rgb(junta) * (1 + .10 * medio + .08 * fino)[..., None], c, suave(1.0, 3.0, borde + .8 * medio))
    L.poner(reg, c, hondo * k + inc * k + .55 * medio + .3 * fino, .92, fuerza=.75, ao=.6, radio=5, filo=.10, mugre=.12)


def tejas(L, reg, colores, paso=40, hilada=56, musgo=None):
    """Tejas redondas de cumbrera a alero: una sí y una no, tapa y canal. paso = entre dos tapas; hilada = cuánto se ve de cada una. Para techos sin
    "lomos", o abajo de ellos."""
    h, w = tam(reg)
    n = max(1, round(w / paso))
    Y, X = cuadricula(h, w)
    medio, fino, gde = ruido(h, w, 1.4), ruido(h, w, .8), ruido(h, w, 2.0)
    x = X * n / w + .02 * medio
    col, dx = np.floor(x).astype(int) % n, (x % 1) * 2 - 1
    corre = G.uniform(-.16, .16, n)[col]
    y = Y / hilada + corre
    fil, dy = np.floor(y).astype(int), y % 1
    lomo = np.sqrt(np.clip(1 - (dx / .62) ** 2, 0, 1))
    canal = -.55 * np.sqrt(np.clip(1 - ((np.abs(dx) - 1) / .42) ** 2, 0, 1))
    tapa = np.abs(dx) < .60
    alt = paso * .30 * np.where(tapa, lomo, canal) + 4.0 * dy * np.where(tapa, 1, .6)
    ton = G.normal(0, .17, (n, 64))[col, fil % 64] + np.where(tapa, .08, -.14)
    c = rampa(.52 + ton + .10 * medio + .05 * fino, colores)
    c *= np.where(tapa, .72 + .34 * lomo, .55)[..., None] * (1 - .45 * suave(.10, .0, dy))[..., None] * (1 + .10 * suave(.82, .97, dy))[..., None]
    if musgo is not None:
        c = mez(c, _rgb(musgo) * (.8 + .2 * n01(fino))[..., None], suave(.7, 1.8, gde + .5 * medio + .4 * (1 - lomo)) * .7)
    L.poner(reg, c, alt + .4 * medio, .84, fuerza=.85, ao=1.0, radio=6, filo=.08, mugre=.30)


def paja(L, reg, colores, capas=5, largo=9.0, atado=None):
    """Paja, junco u hojas de palma en capas, con las puntas para abajo. largo = qué tan finos y seguidos son los tallos. atado = color de las varas que
    cruzan cada capa."""
    h, w = tam(reg)
    Y, X = cuadricula(h, w)
    fibra, gruesa = ruido(h, w, .85, ax=1.0, ay=largo * 1.6), ruido(h, w, 1.25, ax=1.0, ay=largo)
    medio, gde = ruido(h, w, 1.5), ruido(h, w, 2.0)
    Yt = Y + 9 * borrosa(ruido(h, w, .9, ax=.6, ay=30), 1.0) + 5 * medio
    p = h / capas
    q = Yt / p
    dy = q % 1
    ton = G.normal(0, .06, capas + 2)[np.clip(np.floor(q).astype(int), 0, capas + 1)]
    c = rampa(.52 + .15 * gruesa + .11 * fibra + .07 * gde + ton + .16 * (dy - .5), colores)
    c *= (1 - .55 * suave(.13, .0, dy))[..., None]                       # la sombra de la capa de arriba
    alt = 9 * dy + 1.5 * fibra + 2.0 * gruesa
    if atado is not None:
        v = suave(3.2, 2.0, np.abs((dy - .55) * p + 1.5 * medio))
        c, alt = mez(c, _rgb(atado) * (.85 + .2 * n01(fibra))[..., None], v), alt + 5 * v
    L.poner(reg, c, alt, .96, fuerza=.8, ao=1.0, radio=6, filo=.10, mugre=.30)


def tela(L, reg, dibujo=None, ribete=7, claridad=.70):
    """Tela del color del reino. dibujo(X, Y, w, h) -> de 0 a 1, dónde va en lino crudo: es el emblema. Sin leones, letras ni oro. ribete = píxeles del borde de
    lana oscura, que recorta al reino amarillo contra la paja."""
    h, w = tam(reg)
    Y, X = cuadricula(h, w)
    tr = np.sin(X * 2 * math.pi / 2.6) * .5 + np.sin(Y * 2 * math.pi / 2.6) * .5
    pli, medio, gde = ruido(h, w, 1.6, ax=5, ay=.5), ruido(h, w, 1.5), ruido(h, w, 2.0)
    lum = claridad + .06 * pli + .05 * medio + .04 * gde + .025 * tr
    cr = np.zeros((h, w), f32) if dibujo is None else np.clip(dibujo(X, Y, w, h), 0, 1).astype(f32) * (1 - .6 * suave(.9, 1.9, ruido(h, w, .9) + .5 * medio))
    gas = suave(.9, 2.0, ruido(h, w, 1.4)) * .5
    c = mez(np.repeat(lum[..., None], 3, 2), CRUDO * (.36 + .86 * lum)[..., None], cr)
    c = mez(c, c * rgb(150, 138, 120), gas * (1 - cr))
    m = (1 - cr) * (1 - .45 * gas)
    if ribete:
        b = suave(ribete + 1, ribete - 1, np.minimum(np.minimum(X, w - 1 - X), np.minimum(Y, h - 1 - Y)))
        c, m = mez(c, LANA * (.7 + .45 * lum)[..., None], b), m * (1 - b)
    L.poner(reg, c, 1.6 * pli + .4 * tr + .8 * cr, .95, masc=m, fuerza=.55, ao=.8, radio=4)
