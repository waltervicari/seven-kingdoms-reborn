"""Los materiales que suman los siete edificios comunes. Cada uno, abajo de su título y con sus semillas (atlas_comunes.py). Un ejemplo:

    @material(1200)
    def nombre(L):                      # el mismo nombre que en atlas_comunes.FRANJAS["mina"]
        h, w = tam("nombre")
        alt = ...                       # el relieve, en píxeles
        L.poner("nombre", color, alt, .9)

Todo lo que hace falta está en lienzo.py; los ejemplos, pintar_fuerte.hacha (corto) y pintar_piedra.roca (largo). GPL-3.0-or-later. Parte de 7k-moderno.
"""
import math

import numpy as np

from lienzo import G, cuadricula, f32, material, mez, n01, rampa, rgb, ruido, suave, tam  # noqa: F401
from pintar_piedra import facetas


# ---------- mina ----------
def _capas(y, bordes, valores, filo):
    """Una escalera de capas: el valor de cada una, con el paso entre una y otra de "filo" píxeles."""
    r = np.full(y.shape, valores[0], f32)
    for b, a, v in zip(bordes, valores, valores[1:]):
        r += (v - a) * suave(-filo, filo, y - b)
    return r


@material(1200)
def veta(L):
    """La roca de la lámina: gneis que se torció caliente. Capas anchas, grises, pardas y casi negras, y adentro de cada una hebras finas que se pierden
    y vuelven: nada de rayas parejas, que hacían de la roca una madera. Va acostada: el modelo la inclina con el estrato y le pone el tono."""
    h, w = tam("veta")
    Y, X = cuadricula(h, w)
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.4), ruido(h, w, 1.9)
    pliegue = 13 * ruido(h, w, 2.4, ax=.8, ay=1.2) + 5 * ruido(h, w, 1.8, ax=.8, ay=1.2) + 1.5 * medio     # cuánto se tuerce
    y = Y + pliegue
    alto = h + 200

    def hebras(beta, largo):
        """Ruido estirado a lo largo de la capa, y torcido con ella."""
        z = ruido(alto, w, beta, ax=largo)
        e = np.clip(y + 100, 0, alto - 1.01)
        i = e.astype(int)
        c = X.astype(int)
        return z[i, c] * (1 - e + i) + z[i + 1, c] * (e - i)
    gruesa, media, hilos = hebras(1.5, 5.0), hebras(1.1, 6.0), hebras(.75, 11.0)
    bordes = [-60.0]
    while bordes[-1] < h + 60:
        bordes.append(bordes[-1] + G.uniform(9, 36))
    n = len(bordes) + 1
    dura, tinte = np.clip(G.normal(0, 1, n), -1.6, 1.6), G.random(n)
    k = _capas(y, bordes, dura, 1.8)
    ocre, rosa = _capas(y, bordes, (tinte < .34).astype(f32), 2.5), _capas(y, bordes, (tinte > .78).astype(f32), 2.5)
    raja = suave(.055, .0, np.abs(ruido(h, w, 1.5, ax=1.7, ay=.8, corte=.008))) * suave(.3, 1.2, ruido(h, w, 1.8))      # fracturas que cruzan las capas
    f = facetas(h, w, 54, .7, .22) + .45 * facetas(h, w, 20, .7, .28)
    pic = np.maximum(0, ruido(h, w, .45) - 1.9)
    cuarzo = suave(1.05, 1.9, media + .3 * hilos) * suave(-.9, .5, gde)                                   # hebras claras, sueltas
    negra = suave(1.25, 1.9, -media - .25 * k) * suave(-1.0, .5, ruido(h, w, 1.9))           # y de mica, casi negras
    alt = 1.5 * k + .9 * gruesa + .8 * media + .5 * hilos + .40 * f + .9 * medio + .30 * fino - 1.6 * negra - .6 * pic - 4.5 * raja
    c = rampa(.53 + .115 * k + .080 * gruesa + .060 * media + .035 * hilos + .06 * gde + .05 * fino + .010 * f, [(50, 48, 48), (84, 81, 78), (122, 116, 109), (162, 154, 143), (200, 191, 177)])
    c = mez(c, c * rgb(255, 208, 154) * 1.06, ocre * .62 * suave(-1.1, .9, gde + .4 * media))
    c = mez(c, c * rgb(255, 222, 208) * 1.04, rosa * .75)
    c = mez(c, rgb(212, 205, 190), cuarzo * .66)
    c = mez(c, rgb(50, 47, 47), negra * .66)
    c = mez(c, rampa(n01(fino), [(150, 150, 126), (188, 186, 160)]), suave(1.7, 2.3, ruido(h, w, 1.15)) * .38)                # liquen, poco
    c = mez(c, rgb(38, 35, 33), np.clip(raja * .8 + pic * .08, 0, 1))
    L.poner("veta", c, alt, .87 + .05 * n01(medio) - .08 * cuarzo, fuerza=.80, ao=.95, radio=5, filo=.18, mugre=.26)


@material(1201)
def mena(L):
    """El mineral recién picado, para la carga y los canastos: gris plomo, de caras partidas, con chispas y costras de metal. Neutro a propósito:
    el juego no le dice a la mina si saca arcilla, cobre o hierro; eso lo cuenta la mercadería que apila al lado."""
    h, w = tam("mena")
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.4), ruido(h, w, 1.9)
    f = facetas(h, w, 30, .8, .42) + .5 * facetas(h, w, 12, .8, .45)
    brillo = np.clip(suave(.75, 1.5, ruido(h, w, 1.05)) * suave(-.4, .8, medio) + suave(1.7, 2.4, fino) * .8, 0, 1)
    raja = suave(.06, .0, np.abs(ruido(h, w, 1.4, corte=.01))) * suave(.2, 1.2, ruido(h, w, 1.7))
    alt = .85 * f + 1.0 * medio + .3 * fino + .8 * brillo - 3.2 * raja
    c = rampa(.45 + .13 * medio + .08 * fino + .035 * f + .06 * gde, [(56, 57, 60), (88, 89, 92), (124, 124, 125), (164, 163, 160)])
    c = mez(c, c * rgb(255, 214, 172), suave(.9, 1.9, ruido(h, w, 1.5)) * .55)
    c = mez(c, rampa(n01(fino), [(186, 187, 186), (240, 240, 236)]), brillo * .85)
    c = mez(c, rgb(30, 29, 29), raja * .8)
    L.poner("mena", c, alt, .74 - .40 * brillo, metal=.55 * brillo, fuerza=1.0, ao=.9, radio=4, filo=.25, mugre=.30)


# ---------- fábrica ----------

# ---------- mercado ----------
LANAS = [rgb(206, 190, 154), rgb(56, 40, 31), rgb(166, 120, 64), rgb(66, 72, 80), rgb(112, 98, 62)]      # crudo, parda, ocre, añil apagado y oliva: ningún rojo


@material(1220)
def alfombra(L):
    """Tapiz de telar: guarda en zigzag, tres rombos escalonados y flecos en las puntas. Los colores, de lana y de yuyos: el único fuerte es el del reino."""
    h, w = tam("alfombra")
    Y, X = cuadricula(h, w)
    x, y = np.floor(X / 4) * 4 + 2, np.floor(Y / 4) * 4 + 2                       # el dibujo va por nudos: los bordes salen escalonados
    q = np.zeros((h, w), int)
    borde = np.minimum(np.minimum(y, h - y), np.minimum(x - 12, w - 12 - x))
    q[borde < 22] = 1
    zig = np.abs((np.where(np.minimum(y, h - y) < 22, x, y) % 24) - 12)
    q[(borde < 18) & (borde > 5) & (np.abs(borde - 6 - zig * .8) < 3.2)] = 0
    q[(borde >= 22) & (borde < 27)] = 2
    campo = borde >= 27
    q[campo] = 3
    for k, cx in enumerate((82, 176, 270)):
        d = np.abs(x - cx) / 44 + np.abs(y - h / 2) / 42
        for hasta, cual in ((1.0, 0), (.84, 1), (.62, 2 if k != 1 else 4), (.40, 0)):
            q[campo & (d < hasta)] = cual
        q[campo & (np.maximum(np.abs(x - cx), np.abs(y - h / 2)) < 7)] = 1        # el centro, cuadrado
    for cx in (35, 129, 223, 317):                                              # en los huecos, rombos chicos
        for cy in (38, h - 38):
            q[campo & (np.abs(x - cx) + np.abs(y - cy) < 14)] = 2
    col = np.array(LANAS, f32)[q]
    lum = 1 + .10 * ruido(h, w, .8) + .10 * ruido(h, w, 1.8) + .07 * np.repeat(G.normal(0, 1, (h // 2, 1)), 2, 0)
    hilo = np.sin(Y * math.pi / 2) * .5 + np.sin(X * math.pi / 1.5) * .2
    gasta = suave(.8, 2.2, ruido(h, w, 1.7) + .4 * ruido(h, w, .9))
    c = mez(col * lum[..., None], rgb(140, 118, 88), gasta * .45)
    fleco = (X < 11) | (X > w - 12)
    c = np.where(fleco[..., None], rgb(196, 180, 146) * (.45 + .75 * (np.sin(Y * 2 * math.pi / 5) * .5 + .5))[..., None], c)
    L.poner("alfombra", c, 1.4 * hilo + .8 * ruido(h, w, 1.4) + 1.0 * (q == 1) - 2.0 * fleco, .96, fuerza=.6, ao=.8, radio=4)


@material(1221)
def granos(L):
    """Bolitas apretadas, sin color propio: el tono del modelo las vuelve trigo, sal gruesa, aceitunas o manzanas."""
    h, w = tam("granos")
    Y, X = cuadricula(h, w)
    alt, lum = np.zeros((h, w), f32), np.full((h, w), .20, f32)
    for ronda in range(3):
        for i in range(-1, h // 13 + 2):
            for j in range(-1, w // 14 + 2):
                cy, cx = (i + .5 * (ronda == 1)) * 13 + G.normal(0, 2.4), (j + .5 * (i % 2) + .33 * ronda) * 14 + G.normal(0, 2.4)
                r, k, z = G.uniform(6.0, 8.6), G.uniform(.78, 1.14), ronda * 1.6 + G.uniform(0, 2.4)
                a, b = slice(max(0, int(cy - 10)), max(0, int(cy + 11))), slice(max(0, int(cx - 10)), max(0, int(cx + 11)))
                d = np.hypot(X[a, b] - cx, Y[a, b] - cy) / r
                esf = np.sqrt(np.clip(1 - d * d, 0, 1))
                gana = (d < 1) & (z + 6 * esf > alt[a, b])
                alt[a, b] = np.where(gana, z + 6 * esf, alt[a, b])
                lum[a, b] = np.where(gana, k * (.34 + .52 * esf), lum[a, b])
    c = rgb(236, 230, 220) * (lum * (1 + .05 * ruido(h, w, 1.2)))[..., None]
    L.poner("granos", c, alt, .72, fuerza=.8, ao=1, radio=5, mugre=.35)


@material(1222)
def cobre(L):
    """Cobre batido a martillo, con verdín en lo hondo. Poco metal: con mucho reflejaba el cielo y se volvía rosado."""
    h, w = tam("cobre")
    from pintar_piedra import facetas
    mar, fino, gde = facetas(h, w, 13, .6, .15), ruido(h, w, .8), ruido(h, w, 1.7)
    c = rampa(.52 + .10 * mar + .06 * fino + .10 * gde, [(84, 40, 22), (146, 76, 40), (198, 116, 66), (238, 172, 116)])
    c = mez(c, rgb(86, 122, 100), suave(1.1, 2.2, gde + .5 * fino - .4 * mar) * .7)
    L.poner("cobre", c, 1.0 * mar + .15 * fino, .34 + .10 * n01(gde), metal=.45, fuerza=.7, ao=.6, radio=4)


@material(1223)
def liquido(L):
    h, w = tam("liquido")
    z = ruido(h, w, 2.1, ax=1.8)
    c = rampa(.5 + .18 * z, [(58, 56, 72), (92, 90, 112), (150, 148, 172)])
    L.poner("liquido", c, .9 * z, .10, fuerza=.5)


@material(1224)
def ceramica(L):
    """Loza de la lámina: engobe crema, una guarda de flores entre dos filetes, hojas sueltas y el barro a la vista abajo."""
    h, w = tam("ceramica")
    Y, X = cuadricula(h, w)
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.5), ruido(h, w, 2.0)
    x, y = X + 1.2 * medio, Y + 1.0 * ruido(h, w, 1.6)
    c = rgb(226, 206, 158) * (1 + .05 * gde + .04 * medio + .02 * fino)[..., None]
    tinta = lambda c, col, m, k=.9: mez(c, col * (1 + .10 * fino)[..., None], np.clip(m, 0, 1) * k)
    raya = lambda y0, a: suave(a + 1, a - .6, np.abs(y - y0))
    ANIL, OCRE, PARDO, OLIVA = rgb(66, 82, 112), rgb(186, 120, 50), rgb(84, 50, 34), rgb(98, 104, 54)
    for y0, a, col in ((5, 5, PARDO), (18, 1.6, OCRE), (28, 2.4, ANIL), (88, 2.4, ANIL), (95, 1.4, OCRE)):
        c = tinta(c, col, raya(y0, a))
    paso = w / 12
    for k in range(13):                                   # el tallo ondea entre las flores, y cada una va para el otro lado que la anterior
        cx, cy = k * paso, 57 + 7 * (1 if k % 2 else -1)
        r, a = np.hypot(x - cx, y - cy), np.arctan2(y - cy, x - cx)
        petalo = 9.5 + 5.5 * np.cos(a * 6 + k)
        c = tinta(c, ANIL if k % 2 else PARDO, suave(petalo + 2.2, petalo + .4, r))
        c = tinta(c, rgb(150, 164, 184) if k % 2 else OCRE, suave(petalo - 1.6, petalo - 3.4, r), .85)
        c = tinta(c, rgb(238, 220, 172), suave(4.6, 3.2, r), 1)
        for s in (-1, 1):
            hx, hy = x - cx - paso / 2, y - 57 - s * 15
            c = tinta(c, OLIVA, suave(1.15, .85, np.hypot((hx * .8 + hy * s * .6) / 11, (hy * .8 - hx * s * .6) / 4.2)))
    c = tinta(c, OLIVA, suave(2.2, .8, np.abs(y - 57 - 9 * np.sin((x / paso + .5) * math.pi))) * .8)
    zig = np.abs((x % 16) - 8)
    c = tinta(c, PARDO, suave(1.8, .6, np.abs(y - 100 - zig * .8)))
    barro = suave(107, 111, y + 2.5 * medio)
    c = mez(c, rgb(176, 112, 70) * (1 + .10 * gde + .06 * fino)[..., None], barro)
    salta = suave(1.75, 2.1, ruido(h, w, 1.3) + .25 * fino) * (1 - barro)
    c = mez(c, rgb(182, 124, 82), salta * .8)
    c *= (1 - .16 * suave(.2, 1.6, gde))[..., None]
    L.poner("ceramica", c, .35 * medio + .25 * np.sin(Y * 1.1) - 1.2 * salta - .8 * barro, .42 + .35 * barro + .3 * salta, fuerza=.5, ao=.4, radio=4)


# ---------- torre de la ciencia ----------


def _grabado(d, ancho):
    """Un surco: 1 en el medio, 0 desde 'ancho' píxeles."""
    return suave(ancho, ancho * .45, np.abs(d))


@material(1230)
def bronce(L):
    """Los aros: bronce claro y pulido por las manos, con una escala grabada, como la de un instrumento, y verdín viejo en los surcos."""
    h, w = tam("bronce")
    Y, X = cuadricula(h, w)
    cara = 72
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.4), ruido(h, w, 1.9)
    pulido = ruido(h, w, .9, ax=.10, ay=2.0)                                  # rayitas a lo largo
    s = np.where(Y < cara, Y / (cara - 1) * 2 - 1, (Y - cara) / (h - cara - 1) * 2 - 1)
    en_cara = Y < cara
    labio = suave(.70, .80, np.abs(s)) * en_cara                              # los dos bordes, más altos
    cada = lambda q: (X + q / 2) % q - q / 2
    chicas = _grabado(cada(12.0), 1.7) * (s > .18) * (s < .66)
    medianas = _grabado(cada(48.0), 2.2) * (s > -.18) * (s < .66)
    puntos = suave(4.4, 3.0, np.hypot(cada(48.0), (s + .42) * cara / 2))
    lineas = np.maximum(_grabado((s - .16) * cara / 2, 1.5), _grabado((np.abs(s) - .69) * cara / 2, 1.8))
    surco = np.maximum.reduce([chicas, medianas, puntos, lineas]) * en_cara
    alt = 2.2 * labio - 2.6 * surco + .35 * medio + .14 * pulido + .10 * fino - 2.0 * suave(.90, 1.0, np.abs(s))
    c = rampa(.60 + .06 * gde + .07 * medio + .06 * pulido + .16 * labio, [(92, 60, 22), (156, 108, 42), (208, 156, 72), (238, 196, 112), (255, 234, 176)])
    c = mez(c, c * rgb(206, 226, 196), suave(.5, 1.8, gde + .4 * medio) * .55)     # donde nadie toca, tira a verde
    c = mez(c, rgb(84, 62, 28), surco * .75)
    c = mez(c, rgb(98, 112, 84), suave(1.2, 2.2, ruido(h, w, 1.3) + .8 * surco) * .55)
    L.poner("bronce", c, alt, .30 + .10 * n01(medio) + .35 * surco, metal=.55 * (1 - surco), fuerza=.7, ao=.6, radio=3)


@material(1231)
def orbe(L):
    """La esfera de la lámina: acero plateado, calado en hileras de agujeros parejos, con una faja remachada en el ecuador."""
    h, w = tam("orbe")
    Y, X = cuadricula(h, w)
    lat, lon = (.5 - (Y + .5) / h) * 180, X / w * 180
    k = np.cos(np.radians(lat))
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.4), ruido(h, w, 1.9)
    d = np.full((h, w), 99.0, np.float32)                                      # a cuántos grados está el agujero más cercano
    for f in (-66, -51, -36, -21, 21, 36, 51, 66):
        paso = 180 / round(12 * np.cos(np.radians(f)))
        dx = (lon + (paso / 2 if f % 2 else 0)) % paso - paso / 2
        d = np.minimum(d, np.hypot(dx * k, lat - f))
    hueco = suave(3.7, 2.7, d)
    aro_ = suave(5.4, 4.4, d) * (1 - hueco)
    faja = suave(9.5, 8.6, np.abs(lat))
    remache = suave(2.6, 1.6, np.hypot(((lon + 7.5) % 15 - 7.5) * k, np.abs(lat) - 5.2)) * faja
    borde = np.maximum(_grabado((np.abs(lat) - 9.4) * h / 180, 1.8), _grabado((np.abs(lat) - 1.6) * h / 180, 1.3))
    gorro = suave(76, 77.5, np.abs(lat))
    alt = 2.4 * aro_ - 6.0 * hueco + 1.4 * faja + 1.3 * remache - 1.2 * borde + 1.2 * gorro + .30 * medio + .12 * fino
    c = rampa(.46 + .06 * gde + .06 * medio - .10 * np.sin(np.radians(lat)) + .16 * aro_ + .10 * faja + .10 * remache, [(84, 85, 92), (128, 130, 140), (178, 180, 190), (222, 223, 229), (250, 250, 251)])
    c = mez(c, c * rgb(222, 214, 246), suave(-20, 60, lat) * .45)               # arriba refleja el cielo
    c = mez(c, rgb(70, 66, 70), borde * .7)
    c = mez(c, rgb(38, 36, 46), hueco * .92)
    L.poner("orbe", c, alt, .25 + .08 * n01(medio) + .5 * hueco, metal=.55 * (1 - hueco), fuerza=.75, ao=.5, radio=3)


@material(1232)
def cuadrante(L):
    """El disco de arriba: acero oscuro y pulido como un espejo viejo, con círculos, radios y una escala grabados y rellenos de bronce."""
    h, w = tam("cuadrante")
    Y, X = cuadricula(h, w)
    r, a = 1 - (Y + .5) / h, X / w * 180                                       # v = 0 es el borde
    px = h                                                                     # píxeles por radio
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.4), ruido(h, w, 1.7, ax=2.0, ay=.6)
    cada = lambda q: ((a + q / 2) % q - q / 2) * np.radians(1) * r * px
    circulos = np.maximum.reduce([_grabado((r - q) * px, 1.6) for q in (.92, .80, .52, .30)])
    radios = _grabado(cada(30), 1.5) * (r < .80) * (r > .30)
    escala = _grabado(cada(5), 1.3) * (r > .80) * (r < .92)
    g = np.maximum.reduce([circulos, radios, escala])
    brillo = suave(.2, 1.5, gde) + .8 * suave(14, 3, np.abs((a + 24 * r) % 90 - 40))   # las vetas claras del dibujo: lo que se refleja
    c = rampa(.30 + .22 * brillo + .05 * medio, [(62, 63, 70), (98, 100, 108), (142, 144, 150), (196, 197, 198)])
    c = mez(c, rgb(196, 160, 96), g * .75)
    L.poner("cuadrante", c, .25 * medio + .10 * fino - 1.2 * g, .30 + .10 * n01(medio), metal=.35, fuerza=.6, ao=.4, radio=3)


# ---------- fábrica de guerra ----------

# ---------- posada ----------

# ---------- puerto ----------
