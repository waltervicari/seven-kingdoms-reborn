"""Los materiales propios de los mayas: una función por franja de datos.py, con el mismo nombre. La semilla es de cada una y no se cambia: así, retocar
una no mueve las demás. arte/etnias/construir.sh maya texturas:palma repinta una sola. Lo que ya está hecho, en arte/etnias/pinturas.py.

Los colores salen de los dibujos del juego: palma crema con vetas casi negras, palos entre el pardo rosado y el crema.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import numpy as np

import pinturas as P
from lienzo import G, borrosa, cuadricula, f32, material, mez, n01, rampa, rgb, ruido, suave, tam

PALMA = [(58, 44, 28), (128, 104, 66), (196, 172, 122), (228, 210, 164), (246, 234, 198)]


@material(2201)
def palma(L):
    """Hojas de guano (la palma de abanico de Yucatán) dobladas sobre la vara y encimadas: cada una baja en pliegues finos y termina en puntas sueltas.
    De arriba (la cumbrera) hacia abajo (el alero). Las hiladas casi no se notan: lo que manda es lo vertical, como en los dibujos."""
    h, w = tam("palma")
    Y, X = cuadricula(h, w)
    fibra, medio, gde = ruido(h, w, .9, ax=1.0, ay=16), ruido(h, w, 1.5), ruido(h, w, 2.0)
    alt, col = np.zeros((h, w), f32), np.repeat((rgb(74, 57, 36) * np.ones((h, w, 1), f32)), 1, 2)
    filas, n = 7, 34
    p = h / filas
    for q, atras in ((q, a) for q in range(filas, -1, -1) for a in (1, 0)):      # de abajo para arriba: la de más arriba tapa. Dos capas por hilada
        cortes = np.cumsum(np.maximum(.55, G.normal(1, .22, n)))
        cortes = np.concatenate([[0], cortes / cortes[-1] * w])
        x = (X + 60 * G.random() + 3.0 * medio + 1.6 * gde) % w
        k = np.clip(np.searchsorted(cortes, x, "right") - 1, 0, n - 1)
        an = (cortes[1:] - cortes[:-1])[k]
        baja = G.normal(0, .20, n)[k]
        ly = (Y - (q - 1) * p) / p + baja + .22 * atras                  # 0 arriba de la hoja, 1 donde empieza la de abajo
        lx = ((x - cortes[k]) / an * 2 - 1) / (.70 + .34 * np.clip(ly, 0, 1.1))      # de -1 a 1 adentro de la hoja, que se abre en abanico
        npl = 9
        pl = np.clip((lx + 1) / 2, 0, .9999) * npl
        ip, dp = np.clip(np.floor(pl).astype(int), 0, npl - 1), (pl % 1) * 2 - 1
        fin = 1.12 + G.uniform(.0, .75, (n, npl))[k, ip]
        punta = np.clip((fin - ly) / .52, 0, 1) ** .8            # cada pliegue se afina en su punta
        ok = (np.abs(lx) < 1) & (np.abs(dp) < .06 + .94 * punta) & (ly > -.05) & (ly < fin)
        tono = G.normal(0, .10, n)[k] + G.normal(0, .07, (n, npl))[k, ip] - .30 * (G.random((n, npl)) < .10)[k, ip]
        lomo = 1 - np.abs(dp)
        c = rampa(.60 + tono + .10 * (lomo - .5) + .13 * fibra + .05 * gde + .10 * np.clip(ly - .5, -1, 1), PALMA)
        c *= (.62 + .38 * suave(0, .34, lomo))[..., None] * ((1 - .50 * suave(.42, -.05, ly)) * (.84 if atras else 1))[..., None]
        a = 5.0 * np.clip(ly, 0, 1.4) + 2.4 * np.sqrt(np.clip(lomo, 0, 1)) + 1.2 * fibra
        col, alt = np.where(ok[..., None], c, col * np.where((ly > 0) & (ly < fin + .10), .80, 1)[..., None]), np.where(ok, a, alt - 2.5 * (ly < fin))
    alt = np.maximum(alt, -6)
    L.poner("palma", col, alt, .93, fuerza=.75, ao=.8, radio=5, filo=.10, mugre=.22)


def _palos(h, w, paso=20, colores=((98, 70, 52), (136, 104, 86), (170, 140, 116), (206, 182, 150)), pesos=(.30, .32, .23, .15)):
    """Palos parados, uno al lado del otro: relieve y color."""
    Y, X = cuadricula(h, w)
    veta, medio, fino = ruido(h, w, 1.1, ax=1, ay=12), ruido(h, w, 1.5), ruido(h, w, .8)
    n = round(w / paso)
    a = np.maximum(.55, G.normal(1, .24, n))
    cortes = np.concatenate([[0], np.cumsum(a) / a.sum() * w])
    x = (X + 3.0 * borrosa(ruido(h, w, 1.6, ax=2.5, ay=7), 2)) % w
    k = np.clip(np.searchsorted(cortes, x, "right") - 1, 0, n - 1)
    d = (x - cortes[k]) / (cortes[k + 1] - cortes[k]) * 2 - 1
    lomo = np.sqrt(np.clip(1 - (d / .93) ** 2, 0, 1))
    base = np.array(colores, f32)[G.choice(len(colores), n, p=pesos)][k] / 255
    c = base * (1 + .13 * veta + .06 * fino + .05 * medio)[..., None] * (.40 + .66 * lomo)[..., None]
    nudo = suave(1.9, 2.5, ruido(h, w, 1.2)) * lomo
    c = mez(c, c * .55, nudo * .8)
    c = mez(rgb(24, 17, 13) * np.ones((h, w, 1), f32), c, suave(0, .22, lomo))
    return X, Y, c, 8.5 * lomo + 1.0 * veta + .4 * fino, lomo, medio, fino


@material(2202)
def varas(L):
    """La pared de la casa de campo: palos parados, sin embarrar, con dos vueltas de bejuco."""
    h, w = tam("varas")
    X, Y, c, alt, lomo, medio, fino = _palos(h, w)
    for y0 in (.20, .70):
        y = (Y - y0 * h + 2.5 * medio - 2.0 * lomo)
        v = suave(6.5, 5.0, np.abs(y))
        hebra = .5 + .5 * np.sin((X + y * 2.2) * 2 * math.pi / 13)
        c = mez(c * (1 - .45 * suave(16, 5, np.abs(y - 6)))[..., None], rampa(.35 + .45 * hebra + .1 * fino, [(92, 66, 40), (158, 124, 78), (204, 172, 118)]), v)
        alt = np.where(v > .5, 10 + 2.2 * hebra + 1.5 * lomo, alt)
    L.poner("varas", c, alt, .90, fuerza=.75, ao=.8, radio=5, filo=.10, mugre=.18)


@material(2203)
def embarro(L):
    """Los mismos palos tapados con barro y encalados a mano. Donde la cal se cayó asoma el barro, y donde se cayó el barro, los palos."""
    h, w = tam("embarro")
    X, Y, c0, a0, lomo, medio, fino = _palos(h, w)
    gde, ond = ruido(h, w, 2.0), ruido(h, w, 1.5, ax=2.0)
    cal = rampa(.62 + .13 * gde + .07 * medio + .03 * fino, [(168, 148, 114), (212, 196, 162), (236, 224, 194), (246, 238, 214)])
    cal = mez(cal, cal * rgb(206, 178, 138), suave(.3, 2.0, ruido(h, w, 1.5, ax=.35, ay=6)) * .6)
    z = ruido(h, w, 1.8, corte=.004) + .12 * fino + .45 * suave(.70, 1.0, Y / h)
    barro, pelado = suave(1.05, 1.16, z), suave(1.62, 1.72, z)
    c = mez(cal, rampa(.5 + .16 * medio + .06 * fino, [(112, 82, 54), (152, 116, 80), (184, 148, 108)]), barro)
    a = 11 + 1.0 * ond + .8 * medio + .25 * fino + .35 * lomo - 2.2 * barro
    c, a = mez(c, c0 * .85, pelado), a * (1 - pelado) + (a0 - 1) * pelado
    L.poner("embarro", c, a, .94, fuerza=.75, ao=1.0, radio=6, filo=.06, mugre=.22)


@material(2204)
def cenefa(L):
    """La cornisa de una terraza: estuco pintado del color del reino, con discos en crudo, y gastado en los cantos."""
    h, w = tam("cenefa")
    Y, X = cuadricula(h, w)
    medio, fino, gde = ruido(h, w, 1.4), ruido(h, w, .8), ruido(h, w, 2.0)
    n = round(w / 128)
    r = np.hypot((X * n / w % 1 - .5) * w / n, Y - .5 * h + 1.0 * medio)
    disco = suave(11, 9.5, r) * suave(3.5, 4.5, r)
    gas = suave(1.0, 1.5, ruido(h, w, 1.4) + .5 * fino + .9 * suave(.80, 1.0, np.abs(Y / h * 2 - 1)))
    estuco = rampa(.6 + .12 * medio + .05 * fino, [(168, 148, 116), (208, 192, 160), (232, 220, 192)])
    lum = .68 + .06 * medio + .04 * gde + .03 * fino
    c = np.repeat(lum[..., None], 3, 2)
    crudo = np.clip(disco * .9 + gas, 0, 1)
    c = mez(c, estuco, crudo)
    L.poner("cenefa", c, .8 * medio + .4 * fino + 2.0 * disco - 1.2 * gas, .92, masc=np.maximum(1 - crudo, .021), fuerza=.7, ao=.8, radio=4, mugre=.15)


@material(2205)
def insignia(L):
    """La flor de cuatro pétalos, k'in: el sol y el día en la escritura maya. x va del mástil a la punta."""
    def dibujo(X, Y, w, h):
        x, y = (X - .92 * h) / h, (Y - .5 * h) / h
        q = np.zeros_like(X)
        for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):                  # los pétalos, en cruz de San Andrés como en el glifo
            q = np.maximum(q, suave(.150, .138, np.hypot(x - sx * .150, y - sy * .150)) * suave(.066, .078, np.hypot(x - sx * .172, y - sy * .172)))
        q *= suave(.105, .117, np.hypot(x, y))
        q = np.maximum(q, suave(.080, .070, np.hypot(x, y)))
        marco = np.maximum(np.abs(x), np.abs(y))
        q = np.maximum(q, suave(.392, .384, marco) * suave(.352, .360, marco))
        for i in range(3):                                                    # y a la punta, tres rombos cada vez más chicos
            q = np.maximum(q, suave(1.0, .90, (np.abs(x - .62 - .24 * i) + np.abs(y)) / (.105 - .018 * i)))
        return q
    P.tela(L, "insignia", dibujo)


@material(2206)
def manta(L):
    """Algodón de telar de cintura: fajas de rombos y grecas en crudo sobre el color del reino."""
    def dibujo(X, Y, w, h):
        y = (Y * 4 / h) % 1
        x = X * 10 / w % 1 - .5
        rombo = np.abs(x) * 1.25 + np.abs(y - .5) * 2.0
        q = suave(.62, .56, rombo) * suave(.34, .40, rombo) + suave(.17, .12, rombo)
        q *= (np.abs(y - .5) < .30)
        return np.maximum(q, suave(.030, .022, np.abs(np.abs(y - .5) - .37)))
    P.tela(L, "manta", dibujo, claridad=.68)


@material(2207)
def petate(L):
    """Estera trenzada en sarga: dos cintas arriba, dos abajo."""
    h, w = tam("petate")
    Y, X = cuadricula(h, w)
    medio, fino = ruido(h, w, 1.5), ruido(h, w, .8)
    s = 11.0
    i, j = np.floor(X / s).astype(int), np.floor(Y / s).astype(int)
    arriba = ((i + j) % 4) < 2
    dx, dy = np.abs(X / s % 1 - .5) * 2, np.abs(Y / s % 1 - .5) * 2
    d = np.where(arriba, dy, dx)
    ton = G.normal(0, .07, (64, 64))[j % 64, np.where(arriba, 0, i) % 64] + np.where(arriba, .06, -.06)
    c = rampa(.56 + ton + .08 * medio + .06 * fino, [(116, 90, 54), (178, 148, 98), (216, 192, 142), (236, 218, 176)]) * (1 - .45 * suave(.70, 1.0, d))[..., None]
    b = suave(9, 7, np.minimum(np.minimum(X, w - 1 - X), np.minimum(Y, h - 1 - Y)))
    c = mez(c, c * rgb(150, 116, 84), b)
    L.poner("petate", c, 3.0 * (1 - d ** 2) + .5 * fino + 2 * b, .92, fuerza=.7, ao=.8, radio=4, mugre=.2)


@material(2208)
def mazorcas(L):
    """Maíz apilado, con y sin chala: amarillo, blanco y alguna morada."""
    h, w = tam("mazorcas")
    Y, X = cuadricula(h, w)
    medio, fino = ruido(h, w, 1.4), ruido(h, w, .8)
    col, alt = np.repeat((rgb(46, 33, 20) * np.ones((h, w, 1), f32)), 1, 2), np.zeros((h, w), f32)
    tonos = [rgb(236, 186, 74), rgb(244, 214, 128), rgb(242, 232, 198), rgb(222, 150, 52), rgb(120, 52, 56)]
    for k in range(230):
        cx, cy, a = G.uniform(0, w), G.uniform(0, h), G.normal(0, .28)
        l, r, t = G.uniform(30, 42), G.uniform(8, 11), tonos[G.choice(5, p=[.34, .24, .20, .15, .07])]
        dx = (X - cx + w / 2) % w - w / 2
        u, v = dx * math.cos(a) + (Y - cy) * math.sin(a), -dx * math.sin(a) + (Y - cy) * math.cos(a)
        R = r * np.sqrt(np.clip(1 - (u / l) ** 2, 0, 1)) + 1e-3
        ok = np.abs(v) < R
        e = np.sqrt(np.clip(1 - (v / R) ** 2, 0, 1))
        grano = .5 + .5 * np.sin(u * 2 * math.pi / 5.2) * np.sin(np.arcsin(np.clip(v / R, -1, 1)) * 6)
        chala = u < -l * G.uniform(.2, 1.2)
        c = np.where(chala[..., None], rgb(214, 196, 142) * (.8 + .25 * np.sin(v * 1.4))[..., None], t * (.72 + .36 * grano)[..., None]) * (.42 + .62 * e)[..., None]
        col, alt = np.where(ok[..., None], c, col * np.where(np.abs(v) < R + 3, .82, 1)[..., None]), np.where(ok, 9 * e + 1.2 * grano + k * .02, alt)
    L.poner("mazorcas", col * (1 + .05 * fino)[..., None], alt, .80, fuerza=.7, ao=.8, radio=5, mugre=.2)


@material(2209)
def arcilla(L):
    h, w = tam("arcilla")
    Y, X = cuadricula(h, w)
    medio, fino, gde = ruido(h, w, 1.5), ruido(h, w, .8), ruido(h, w, 2.0)
    c = rampa(.54 + .13 * gde + .09 * medio + .05 * fino, [(132, 78, 54), (176, 112, 78), (206, 146, 106), (226, 178, 138)])
    c = mez(c, c * .62, suave(1.0, 2.1, ruido(h, w, 1.7)) * .8)              # la mancha del fuego, donde se coció al ras
    L.poner("arcilla", c, .8 * medio + .3 * fino + .3 * np.sin(Y * 2 * math.pi / 9 + .6 * gde), .86, fuerza=.6, ao=.8, radio=5, mugre=.2)


@material(2210)
def glifos(L):
    """La cara de una estela: un marco y dos columnas de glifos, cartuchos redondeados con su dibujo adentro, y las barras y puntos de los números."""
    h, w = tam("glifos")
    Y, X = cuadricula(h, w)
    medio, fino, gde = ruido(h, w, 1.5), ruido(h, w, .8), ruido(h, w, 2.0)
    m = 16
    alt = 7.0 * suave(m + 2, m - 2, np.minimum(np.minimum(X, w - 1 - X), np.minimum(Y, h - 1 - Y)))
    cols, filas = 2, 5
    cw, ch = (w - 2 * m) / cols, (h - 2 * m) / filas
    i, j = np.clip(((X - m) / cw).astype(int), 0, cols - 1), np.clip(((Y - m) / ch).astype(int), 0, filas - 1)
    x, y = ((X - m) / cw - i - .5) * 2, ((Y - m) / ch - j - .5) * 2
    cart = (np.abs(x / .82) ** 3.4 + np.abs(y / .84) ** 3.4) ** (1 / 3.4)
    dentro = (X > m) & (X < w - m) & (Y > m) & (Y < h - m)
    g = 6.5 * suave(1.0, .86, cart) - 4.0 * suave(.10, .04, np.abs(cart - .72))
    for q in range(filas):
        for p in range(cols):
            s = (i == p) & (j == q)
            v = G.integers(0, 4)
            ox, oy, r = G.uniform(-.2, .2), G.uniform(-.2, .2), np.hypot(x - 0, y - 0)
            if v == 0:
                d = suave(.10, .04, np.abs(np.hypot(x - ox, y - oy) - .34)) + suave(.14, .09, np.hypot(x - ox, y - oy))
            elif v == 1:
                d = suave(.09, .04, np.abs(np.abs(x) - .22)) * (np.abs(y) < .45) + suave(.14, .09, np.hypot(np.abs(x) - .45, y - oy))
            elif v == 2:
                d = suave(.09, .04, np.abs((y + .30) - .30 * np.cos(x * 5 + ox * 9))) * (r < .62) + suave(.09, .04, np.abs(y - .32)) * (np.abs(x) < .5)
            else:
                d = suave(.09, .04, np.abs(np.abs(x - ox) + np.abs(y) - .42)) + suave(.12, .07, np.abs(x) + np.abs(y))
            g = np.where(s, g - 3.6 * np.clip(d, 0, 1) * (cart < .74), g)
    alt = np.where(dentro, g, alt) + .9 * medio + .35 * fino
    c = rampa(.56 + .14 * gde + .08 * medio + .04 * fino, [(120, 112, 98), (168, 160, 142), (204, 196, 176), (224, 218, 200)])
    c = mez(c, c * rgb(196, 150, 124), suave(.0, 1.6, gde) * .35)              # lo que queda del cinabrio, apenas
    L.poner("glifos", c, alt, .93, fuerza=.85, ao=1.2, radio=5, filo=.14, mugre=.50)


# ---------- lo del fuerte ----------
LAJA, ESTUCO = [(74, 54, 38), (128, 98, 70), (168, 134, 100), (200, 170, 134)], [(132, 112, 84), (182, 162, 128), (212, 196, 164), (232, 221, 196)]


def _lajas(h, w, hiladas):
    """Lajas finas apiladas en seco, cada hilada de su alto y cada laja de su largo y su tono: color y relieve."""
    Y, X = cuadricula(h, w)
    medio, fino, gde = ruido(h, w, 1.5), ruido(h, w, .8), ruido(h, w, 2.0)
    altos = np.maximum(.55, G.normal(1, .22, hiladas))
    yc = np.concatenate([[0], np.cumsum(altos) / altos.sum() * h])
    y = np.clip(Y + 1.5 * borrosa(medio, 3), 0, h - 1)
    f = np.clip(np.searchsorted(yc, y, "right") - 1, 0, hiladas - 1)
    borde, ton, sale = np.zeros((h, w), f32), np.zeros((h, w), f32), np.zeros((h, w), f32)
    for q in range(hiladas):
        s = f == q
        n = round(w / G.uniform(58, 84))
        largos = np.maximum(.35, G.normal(1, .42, n))
        cortes = np.concatenate([[0], np.cumsum(largos) / largos.sum() * w])
        x = (X[s] + G.uniform(0, 60)) % w
        k = np.clip(np.searchsorted(cortes, x, "right") - 1, 0, n - 1)
        borde[s] = np.minimum(np.minimum(x - cortes[k], cortes[k + 1] - x) * .8, np.minimum(y[s] - yc[q], yc[q + 1] - y[s]))
        ton[s], sale[s] = G.normal(0, .15, n)[k], G.normal(0, 1.6, n)[k]
    cuerpo = suave(.4, 3.6, borde + .7 * fino)
    veta = ruido(h, w, 1.2, ax=6, ay=1)
    c = rampa(.56 + ton + .10 * medio + .07 * veta + .06 * fino, LAJA)
    c = mez(c, c * rgb(196, 190, 200), suave(.4, 1.6, gde) * .5)                                    # y algunas más grises
    c = mez(rgb(38, 29, 21) * np.ones((h, w, 1), f32), c, suave(.2, 2.4, borde + .6 * fino))
    return X, Y, c, 4.6 * cuerpo + sale * cuerpo + .7 * veta + .5 * fino, cuerpo, medio, fino, gde


@material(2211)
def lajas(L):
    """La piedra de la pirámide de la lámina: lajas pardas finísimas. Del estuco que la tapaba quedan restos claros en los huecos."""
    h, w = tam("lajas")
    X, Y, c, a, cuerpo, medio, fino, gde = _lajas(h, w, 8)
    cal = suave(1.15, 1.7, ruido(h, w, 1.5, ax=1.6) + .25 * fino)
    c = mez(c, rampa(.5 + .15 * medio + .06 * fino, ESTUCO), cal * .8)
    L.poner("lajas", c, a + 1.6 * cal, .94, fuerza=.75, ao=1.0, radio=5, filo=.14, mugre=.30)


@material(2212)
def estuco(L):
    """El muro del fuerte: lajas tapadas de estuco. Abajo le queda la faja de rojo oscuro con que se pintaban los zócalos; donde se cayó, asoma la piedra."""
    h, w = tam("estuco")
    X, Y, c0, a0, cuerpo, medio, fino, gde = _lajas(h, w, 8)
    t = Y / h
    cal = rampa(.62 + .15 * gde + .08 * medio + .04 * fino, ESTUCO)
    cal = mez(cal, cal * rgb(176, 148, 112), suave(.1, 1.8, ruido(h, w, 1.5, ax=.35, ay=6)) * .75)          # por donde corre el agua
    cal = mez(cal, cal * rgb(118, 112, 98), suave(.9, 2.2, ruido(h, w, .95, ax=.8, ay=22) + .5 * gde) * .75)             # y lo negro que le sale a la cal vieja
    faja = suave(.72, .75, t + .012 * medio) * suave(1.0, -.2, ruido(h, w, 1.4) + .4 * fino)
    cal = mez(cal, rampa(.5 + .14 * medio + .08 * fino, [(70, 36, 27), (104, 54, 40), (134, 78, 58)]), faja * .8)
    grieta = suave(.050, .0, np.abs(ruido(h, w, 1.5, corte=.006))) * suave(.2, 1.1, gde)
    cal = mez(cal, cal * .45, grieta)
    z = ruido(h, w, 1.8, corte=.004) + .14 * fino + .70 * suave(.66, 1.0, t) + .45 * suave(.18, .0, t)
    pel, filo = suave(.86, .94, z), suave(.70, .86, z)
    c = mez(mez(cal, np.minimum(1, cal * 1.10), filo * (1 - pel)), c0 * .92, pel)
    a = (10.5 + .9 * ruido(h, w, 1.5, ax=2.4) + .6 * medio + .25 * fino - 2.4 * grieta) * (1 - pel) + (a0 + .5) * pel
    L.poner("estuco", c, a, .94, fuerza=.75, ao=1.0, radio=6, filo=.06, mugre=.24)


def _caja(x, y, a, b, r=.0):
    """Distancia al borde de un rectángulo de medio lado a x b, con las puntas redondas: adentro, menos de 0."""
    qx, qy = np.abs(x) - a + r, np.abs(y) - b + r
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def _voluta(x, y, r, gordo, vueltas=1.6, lado=1):
    """Una espiral de estuco: cuánto falta para el medio de su trazo."""
    d, an = np.hypot(x, y), np.arctan2(y, x * lado) / (2 * math.pi)
    paso = r / vueltas
    q = (d / paso - an) % 1
    return np.where(d < r, np.minimum(q, 1 - q) * paso, 9) - gordo


def _pintado(L, reg, alt, figura, reino, tintes=(), rug=.92, gasta=1.0, marco=0.0):
    """Estuco en relieve y pintado. figura = dónde va en crudo; reino = dónde queda el color del reino; tintes = [(cuánto, color)] para lo demás.
    Todo gastado: en los filos y a manchones, la pintura se fue y queda el estuco."""
    h, w = tam(reg)
    medio, fino, gde = ruido(h, w, 1.4), ruido(h, w, .8), ruido(h, w, 2.0)
    crudo = rampa(.60 + .13 * medio + .06 * fino + .10 * gde, ESTUCO)
    crudo = mez(crudo, crudo * rgb(170, 136, 98), suave(-.1, 1.7, ruido(h, w, 1.6) + .3 * fino) * .65)      # manchado de humo y de manos
    c = crudo
    for cuanto, color in tintes:
        c = mez(c, rgb(*color) * (1 + .12 * medio + .06 * fino)[..., None], np.clip(cuanto, 0, 1))
    gas = suave(1.15, 1.7, ruido(h, w, 1.4) + .4 * fino) * gasta
    lum = .62 + .07 * medio + .05 * gde + .03 * fino
    m = np.clip(reino * (1 - figura), 0, 1) * (1 - gas)
    c = mez(mez(c, crudo, gas * .7), np.repeat(lum[..., None], 3, 2), m)
    v = np.clip(borrosa(np.clip(figura, 0, 1).astype(f32), 1.6), 0, 1)         # el contorno pardo de cada figura: sin él, en el reino amarillo se pierden
    cont = suave(.35, .85, 4 * v * (1 - v)) * (1 - .6 * gas) * .80
    c, m = mez(c, rgb(66, 41, 29) * (1 + .1 * medio)[..., None], cont), m * (1 - cont)
    a = alt + .7 * medio + .35 * fino - 1.2 * gas - 1.2 * cont
    L.poner(reg, c, a, rug, masc=np.maximum(m, .021), fuerza=.8, ao=1.1, radio=5, filo=.10, mugre=.30)


CARA_EN_ESCUDO = .88              # cuánto del disco ocupa la cara: fuerte.py le pone la nariz de bulto encima


def _cara(x, y):
    """La cara del sol de la noche, de -1 a 1 (y hacia abajo): ojos rasgados con el párpado pesado y la franja oscura que los cruza, la soga retorcida
    que pasa por abajo y se anuda en la nariz, la nariz grande y la boca que gruñe, con el diente limado y los colmillos del jaguar.
    Devuelve el relieve, dónde va el estuco crudo, lo negro, lo pardo y lo que queda del color del reino."""
    ax = np.abs(x)
    piel = np.hypot(x / .66, (y - .02) / np.where(y > 0, .80, .72))
    fig = suave(1.02, .985, piel)
    alt = 9 * np.sqrt(np.clip(1 - np.clip(piel, 0, 1) ** 3, 0, 1))
    u, v = ax - .275, y + .16 + .36 * (ax - .275)                              # el ojo, con la punta de afuera más alta
    franja = suave(.200, .180, np.abs(v - .02)) * suave(1.0, .93, piel)
    cuenca = np.hypot(u / .235, v / .135)
    ojo = suave(1.02, .94, np.hypot(u / .190, (v - .012) / .098)) * suave(-.052, -.042, v)
    pup = suave(.074, .062, np.hypot(u + .028, v - .004)) * ojo
    ceja = suave(.052, .036, np.abs(v + .128 - .10 * u)) * suave(.27, .24, np.abs(u))
    alt += 3.0 * ojo - 4.0 * suave(1.10, .95, cuenca) * (1 - ojo) + 8.0 * ceja
    negro = np.maximum(pup, suave(1.06, .98, cuenca) * (1 - ojo) * .85)
    dso = np.abs(np.hypot(u, (v - .01) * 1.25) - .285)                          # la soga
    soga = suave(.042, .030, dso) * (v > .02) * (ax < .56)
    an = np.arctan2(v, u)
    alt += soga * (5 + 2.0 * np.sin(an * 19))
    negro = np.maximum(negro, soga * suave(.60, .95, np.sin(an * 19)) * .8)
    k = np.clip((y + .30) / .46, 0, 1)
    nariz = ax - (.050 + .130 * k ** 1.6)
    nz = suave(.018, -.012, nariz) * suave(-.34, -.28, y) * suave(.205, .175, y)
    alt = np.where(nz > .5, 9 + 7 * k, alt)
    negro = np.maximum(negro, np.maximum(suave(.044, .028, np.hypot(ax - .080, y - .165)), nz * suave(-.022, -.004, nariz) * .7))
    c = y - .42 + .55 * ax ** 2 - .02                                           # la boca, con las puntas para arriba
    b = suave(.118, .106, np.abs(c)) * suave(.40, .38, ax)
    labio = suave(.165, .150, np.abs(c)) * suave(.45, .43, ax) * (1 - b)
    diente = np.maximum.reduce([suave(.010, -.006, _caja(ax - .048, c + .065, .040, .050, .01)), suave(.010, -.006, _caja(ax - .135, c + .070, .036, .042, .01)),
                                suave(.012, -.004, np.abs(ax - .232) - .052 * np.clip((.085 - c) / .17, 0, 1)), suave(.012, -.004, np.abs(ax - .325) - .040 * np.clip((c + .075) / .16, 0, 1))]) * b
    alt = np.where(b > .5, 3 + 9 * diente, alt + 4 * labio)
    negro = np.maximum(negro, b * (1 - diente))
    pliegue = suave(.018, .006, np.abs(ax - .27 - .55 * (y - .16))) * (y > .14) * (y < .36)
    negro = np.maximum(negro, pliegue * .7)
    for px, py in ((.47, .30), (.53, .18), (.40, .62), (.28, .66)):             # las manchas del jaguar
        negro = np.maximum(negro, suave(.034, .022, np.hypot(ax - px, y - py)) * .85)
    frente = suave(.012, -.012, _caja(x, y + .555, .44, .065, .03))
    alt += 3.0 * frente
    for s in (-1, 0, 1):
        d = np.hypot(x - .27 * s, y + .555)
        alt += 3.0 * suave(.060, .045, d)
        frente = frente * suave(.040, .055, d)
    pardo = franja * (1 - np.maximum(ojo, nz)) * .85
    return alt * fig, fig, negro * fig, pardo * fig * (1 - ceja * .5), frente * fig


@material(2213)
def rostro(L):
    """El escudo gigante: la cara del sol de la noche, el jaguar del inframundo, que era la que se pintaba en los escudos (Palenque, Yaxchilán), sobre el
    color del reino, con orejeras de jade y un borde de discos."""
    h, w = tam("rostro")
    Y, X = cuadricula(h, w)
    x, y = (X - w / 2) / (w / 2 * .985), (Y - h / 2) / (h / 2 * .985)
    r, an = np.hypot(x, y), np.arctan2(y, x)
    alt, fig, negro, pardo, venda = _cara(x / CARA_EN_ESCUDO, y / CARA_EN_ESCUDO)
    aro = suave(.865, .88, r)
    alt = np.maximum(alt * suave(.87, .85, r), 6 * aro)
    k = 32
    disco = np.hypot((an / (2 * math.pi) * k % 1 - .5) * 2 * math.pi * .935 / k, r - .935)
    alt += 3 * suave(.046, .036, disco) * aro
    bordes = aro * suave(.042, .050, disco)
    ore = np.hypot(np.abs(x) - .700, y - .02)                                  # las orejeras
    oo = suave(.128, .116, ore)
    alt = np.maximum(alt, 10 * oo - 5 * suave(.052, .040, ore))
    jade = suave(.120, .110, ore) * suave(.056, .066, ore)
    rayos = suave(.55, .75, np.sin(an * 14 + math.pi / 2)) * suave(.70, .73, r) * suave(.85, .83, r) * (np.abs(y) > .30) * (1 - np.clip(fig, 0, 1))
    figura = np.clip(fig * (1 - venda) + oo + aro * (1 - bordes) + rayos, 0, 1)
    _pintado(L, "rostro", alt + 2 * rayos, figura, np.ones_like(x), [(pardo * (1 - oo), (112, 62, 44)), (negro * (1 - oo), (40, 27, 22)), (jade, (66, 112, 92)), (bordes, (62, 41, 31))], gasta=.9)


@material(2214)
def mascaron(L):
    """El monstruo de la montaña, a los lados de la escalinata: ojos cuadrados con volutas, nariz larga, colmillos y orejeras."""
    h, w = tam("mascaron")
    Y, X = cuadricula(h, w)
    x, y = X / w * 2 - 1, Y / h * 2 - 1
    alt, neg = np.zeros((h, w), f32), np.zeros((h, w), f32)
    marco = suave(.90, .94, np.maximum(np.abs(x), np.abs(y)))
    ax = np.abs(x)
    ceja = _caja(ax - .34, y + .56, .25, .10, .05)
    alt += 8 * suave(.03, -.03, ceja) + 5 * marco
    ojo = _caja(ax - .34, y + .20, .20, .19, .06)
    alt += 9 * suave(.03, -.03, ojo)
    vol = _voluta(ax - .34, y + .20, .17, .022, 1.5)
    neg = np.maximum(neg, suave(.018, .0, vol)); alt -= 5 * suave(.018, .0, vol)
    nariz = ax - (.085 + .09 * suave(-.4, .30, y))
    nz = suave(.02, -.02, nariz) * suave(-.50, -.42, y) * suave(.36, .30, y)
    alt = np.maximum(alt, nz * 15)
    neg = np.maximum(neg, suave(.05, .03, np.hypot(ax - .085, y - .25)))
    boca = suave(.02, -.02, _caja(x, y - .56, .52, .17, .06))
    dien = boca * suave(-.2, .2, np.cos(x * 2 * math.pi / .21)) * suave(.60, .54, y)
    colm = suave(.02, -.01, np.abs(np.hypot(ax - .40, y - .52) - .15) - .040) * (y > .46)
    neg = np.maximum(neg, boca * (1 - np.maximum(dien, colm)))
    alt = np.where(boca > .5, -2 + 9 * np.maximum(dien, colm), np.maximum(alt, 10 * colm))
    ore = np.hypot(ax - .74, y - .06)
    alt = np.maximum(alt, 9 * suave(.15, .13, ore) - 5 * suave(.07, .05, ore))
    figura = np.clip(np.maximum.reduce([marco, suave(.03, -.01, ceja), suave(.03, -.01, ojo), nz, dien, colm, suave(.15, .14, ore)]), 0, 1)
    _pintado(L, "mascaron", alt, figura, np.ones_like(x), [(neg, (58, 38, 30)), (suave(.03, -.01, ceja) * .75, (92, 132, 112))], gasta=1.0)


@material(2215)
def friso(L):
    """El friso del templete: tres caras y, entre una y otra, volutas de serpiente, en estuco crudo sobre el color del reino."""
    h, w = tam("friso")
    Y, X = cuadricula(h, w)
    par = np.zeros((h, w), f32)
    alt, fig, neg = np.zeros((h, w), f32), np.zeros((h, w), f32), np.zeros((h, w), f32)
    for i in range(3):
        cx = w * (i + .5) / 3
        x, y = (X - cx) / (h * .52), (Y - h * .5) / (h * .52)
        a, f, n, pp, v = _cara(x, y)
        alt, fig, neg, par = np.maximum(alt, a), np.maximum(fig, f), np.maximum(neg, n), np.maximum(par, pp)
        ore = np.hypot(np.abs(x) - .76, y)
        alt = np.maximum(alt, 8 * suave(.17, .14, ore) - 4 * suave(.07, .05, ore))
        fig = np.maximum(fig, suave(.17, .15, ore))
    for i in range(4):
        cx = w * i / 3
        for lado in (-1, 1):
            for arr in (-1, 1):
                v = _voluta(X - cx - lado * h * .10, (Y - h * (.5 + arr * .20)) * arr, h * .17, h * .030, 1.4, lado)
                q = suave(1.5, -.5, v)
                alt, fig = np.maximum(alt, 7 * q), np.maximum(fig, q)
    borde = np.maximum(suave(8, 6, Y), suave(8, 6, h - 1 - Y))
    alt, fig = np.maximum(alt * (1 - borde), 7 * borde), np.maximum(fig, borde)
    _pintado(L, "friso", alt, fig, np.ones((h, w), f32), [(par * (1 - borde), (112, 62, 44)), (neg * (1 - borde), (40, 27, 22))])


@material(2216)
def greca(L):
    """La greca escalonada, xicalcoliuhqui: una escalera que sube y se enrosca."""
    h, w = tam("greca")
    Y, X = cuadricula(h, w)
    n = 6
    x, y = (X * n / w) % 1, Y / h
    m = np.zeros((h, w), bool)
    for k in range(4):                                                       # los escalones
        m |= (x > .04 + .11 * k) & (x < .50) & (y > .82 - .17 * k) & (y < .92)
    m |= (x > .44) & (x < .96) & (y > .10) & (y < .23)                        # y el gancho
    m |= (x > .85) & (x < .96) & (y > .10) & (y < .74)
    m |= (x > .62) & (x < .96) & (y > .62) & (y < .74)
    m |= (x > .62) & (x < .72) & (y > .38) & (y < .74)
    m |= (x > .39) & (x < .50) & (y > .10) & (y < .92)
    q = np.clip(borrosa(m.astype(f32), 1.0) * 1.6 - .3, 0, 1)
    borde = np.maximum(suave(4, 2.5, Y), suave(4, 2.5, h - 1 - Y))
    q = np.maximum(q, borde)
    _pintado(L, "greca", 6 * q, q, np.ones((h, w), f32), gasta=.9)


@material(2217)
def pluma(L):
    """Una pluma de cola, del cañón (a la izquierda) a la punta: el cañón claro y las barbas en diagonal, con algún tajo."""
    h, w = tam("pluma")
    Y, X = cuadricula(h, w)
    v, medio, fino = np.abs(Y / (h - 1) * 2 - 1), ruido(h, w, 1.4), ruido(h, w, .8)
    s = X - v * h * .95
    barba = .5 + .5 * np.sin(s * 2 * math.pi / 4.2 + .5 * medio)
    grupo = ruido(h, w, 1.2, ax=1, ay=8)
    lum = .39 + .10 * barba + .05 * grupo + .03 * fino - .12 * v ** 2
    tajo = suave(.90, .99, np.sin(s * 2 * math.pi / 83 + 2.0 * np.sin(s / 190))) * suave(.35, .7, v)
    lum = lum * (1 - .75 * tajo)
    canon = suave(.10, .05, v)
    c = np.repeat(np.clip(lum, 0, 1)[..., None], 3, 2)
    c = mez(c, rgb(196, 180, 146) * np.ones((h, w, 1), f32), canon)
    L.poner("pluma", c, 2.2 * barba * (1 - canon) + 5 * canon - 3 * tajo, .80, fuerza=.6, ao=.7, radio=4)
    L.gastar("pluma", np.clip(1 - canon * .8, 0, 1))


@material(2218)
def cresta(L):
    """La crestería: un señor sentado entre dos serpientes, en estuco, sobre el color del reino. Los calados los hace el modelo."""
    h, w = tam("cresta")
    Y, X = cuadricula(h, w)
    x, y = (X - w / 2) / (h / 2), Y / h * 2 - 1
    alt, fig, neg = np.zeros((h, w), f32), np.zeros((h, w), f32), np.zeros((h, w), f32)
    a, f, n, pp, v = _cara(x / .42, (y + .10) / .42)
    alt, fig, neg = np.maximum(alt, a), np.maximum(fig, f), np.maximum(neg, n)
    for i in range(-4, 5):                                                  # el penacho
        an = math.radians(-90 + i * 17)
        u, t = x * math.cos(an) + (y + .30) * math.sin(an), -x * math.sin(an) + (y + .30) * math.cos(an)
        q = suave(.050, .036, np.abs(t)) * suave(.10, .14, u) * suave(.66, .62, u)
        alt, fig = np.maximum(alt, 6 * q * (1 - .4 * suave(.0, .02, np.abs(t)))), np.maximum(fig, q)
    for s in (-1, 1):
        ore = np.hypot(x - s * .34, y + .10)
        alt, fig = np.maximum(alt, 8 * suave(.08, .06, ore)), np.maximum(fig, suave(.08, .07, ore))
        for yy, r in ((-.45, .20), (.02, .22), (.50, .24)):
            q = suave(.012, -.008, _voluta(x - s * .80, y - yy, r, .028, 1.6, -s))
            alt, fig = np.maximum(alt, 7 * q), np.maximum(fig, q)
    q = suave(.02, -.01, _caja(x, y - .62, .40, .16, .03))                   # el banco, con su estera
    alt, fig = np.maximum(alt, 7 * q), np.maximum(fig, q * suave(.012, .03, np.abs(((x * 5 + y * 5) % 1) - .5) * .12))
    _pintado(L, "cresta", alt, fig, np.ones((h, w), f32), [(pp, (112, 62, 44)), (neg, (40, 27, 22))], gasta=1.1)


def _tallada(h, w, celda, hondo):
    """Piedra partida a golpes: las lascas entran desde los dos filos hasta el nervio del medio, una pisando a la otra."""
    Y, X = cuadricula(h, w)
    medio = ruido(h, w, 1.5)
    alt, tono, canto = np.zeros((h, w), f32), np.full((h, w), .5, f32), np.zeros((h, w), f32)
    n = int(3.4 * w / celda)
    for i in range(n):
        lado, largo, ancho = G.integers(0, 2), G.uniform(.45, .62) * h, celda * G.uniform(.55, 1.15)
        cx, sesgo, t = G.uniform(0, w), G.uniform(-.35, .35), G.uniform(0, 1)
        d = (h - 1 - Y) if lado else Y
        dx = (X - cx - sesgo * d + w / 2) % w - w / 2
        q = np.hypot(dx / ancho, np.maximum(0, d) / largo) + .05 * medio
        s = q < 1
        onda = np.sin(q * 15) * .25
        alt = np.where(s, hondo * (q ** 2 - .75) + onda, alt)
        tono, canto = np.where(s, t, tono), np.where(s, suave(.80, 1.0, q), canto * suave(1.0, 1.12, q) + 0)
    return alt, tono, canto, suave(.86, 1.0, np.abs(Y / (h - 1) * 2 - 1))


@material(2219)
def obsidiana(L):
    """Vidrio de volcán: casi negro y lustroso, con las lascas a la vista y el filo gris."""
    h, w = tam("obsidiana")
    alt, tono, canto, filo = _tallada(h, w, 13, 3.0)
    c = rampa(.15 + .45 * tono + .35 * canto, [(15, 14, 15), (31, 30, 31), (66, 64, 62), (112, 110, 104)])
    c = mez(c, rgb(148, 146, 138) * np.ones((h, w, 1), f32), filo * .45)
    L.poner("obsidiana", c, alt, .34 + .15 * canto, fuerza=.8, ao=.5, radio=4)


@material(2220)
def pedernal(L):
    """Pedernal: gris crema, partido a golpes, con el filo claro. Es lo que en el dibujo del fuerte son las hojas blancas de las armas."""
    h, w = tam("pedernal")
    alt, tono, canto, filo = _tallada(h, w, 15, 3.2)
    gde, fino = ruido(h, w, 1.8, ax=2.0), ruido(h, w, .8)
    c = rampa(.50 + .24 * (tono - .5) + .14 * gde + .04 * fino, [(116, 102, 84), (168, 152, 128), (206, 193, 168), (232, 223, 202)])
    c = mez(c, c * .60, canto * .55)
    c = mez(c, rgb(240, 233, 216) * np.ones((h, w, 1), f32), filo * .6)
    L.poner("pedernal", c, alt, .55, fuerza=.75, ao=.8, radio=4, mugre=.25)


@material(2221)
def labrada(L):
    """La cara del macuahuitl: madera dura tallada con grecas y pintada, gastada de usarla. x va del puño a la punta."""
    h, w = tam("labrada")
    Y, X = cuadricula(h, w)
    veta, medio, fino = ruido(h, w, 1.1, ax=12, ay=1), ruido(h, w, 1.5), ruido(h, w, .8)
    y = Y / h
    m = np.zeros((h, w), bool)
    n = 5
    x = (X * n / w) % 1
    m |= (np.abs(y - .5) < .36) & (np.abs(np.abs(x - .5) + np.abs(y - .5) * .9 - .36) < .055)
    m |= np.abs(x - .5) + np.abs(y - .5) * .9 < .13
    m |= (np.abs(y - .5) > .40) & (np.abs(y - .5) < .445)
    q = np.clip(borrosa(m.astype(f32), 1.0) * 1.6 - .3, 0, 1)
    c = rampa(.52 + .13 * veta + .08 * medio + .05 * fino, [(84, 52, 32), (134, 90, 56), (174, 126, 82), (204, 162, 112)])
    gas = suave(.7, 1.5, ruido(h, w, 1.4) + .4 * fino)
    c = mez(c, rampa(.6 + .1 * medio, ESTUCO), q * (1 - gas) * .9)
    grieta = suave(.06, .0, np.abs(ruido(h, w, 1.4, ax=9, corte=.004))) * suave(.4, 1.2, medio)
    c = mez(c, c * .4, grieta)
    L.poner("labrada", c, .9 * veta - 3.0 * q - 2.5 * grieta + .3 * fino, .82, fuerza=.7, ao=.9, radio=4, filo=.10, mugre=.30)
