"""Los cantos de los paneles, los informes y las noticias: la losa clara levantada, el botón (suelto, apretado y apagado), el hueco, el cuadro de oro de un
retrato, el filete de las noticias, el taco de la barra que corre una lista, y el caño de acero con su relleno de las barras. Mirando el panel del 2D; nada sale de ahí.
Son sólo la luz y la sombra de cada canto, con el medio transparente: la piedra va abajo y se repite, así el grano nunca se estira. Se alumbran con números, desde
arriba a la izquierda como la barra, y no con Cycles: tardan segundos y salen siempre iguales.
Cuatro píxeles por punto, como arte/interfaz/barra.py. Corre en el Python de Blender, que trae numpy: arte/interfaz/paneles.sh. GPL-3.0-or-later. Parte de 7k-moderno."""
import pathlib
import sys

import numpy as np

AQUI = pathlib.Path(__file__).parent
sys.path[:0] = [str(AQUI.parent / "normandos")]
from lienzo import borrosa, f32, mez, png, rampa, rgb, ruido, sembrar, suave      # noqa: E402

SALE = AQUI.parents[1] / ".sk/interfaz"
D = 4
LUZ = np.array([-.46, -.62, .80]) / np.linalg.norm([.46, .62, .80])
ORO = [(58, 28, 8), (128, 78, 22), (204, 142, 48), (244, 200, 96), (255, 236, 168)]
ACERO = [(26, 25, 24), (74, 72, 70), (128, 126, 122), (184, 181, 174), (240, 238, 230)]


class Canto:
    """Un rectángulo de w x h puntos con "aire" alrededor (izquierda y arriba, derecha y abajo) para su sombra. d: distancia al borde, positiva adentro."""

    def __init__(s, w, h, aire, radio, semilla, comido=.10):
        sembrar(semilla)
        a, b = aire
        s.alto, s.ancho = round((h + a + b) * D), round((w + a + b) * D)
        Y, X = np.mgrid[0:s.alto, 0:s.ancho].astype(f32)
        s.X, s.Y = (X + .5) / D - a, (Y + .5) / D - a
        s.r1, s.r2 = ruido(s.alto, s.ancho, .9), ruido(s.alto, s.ancho, 1.5)
        s.d = s.caja(w, h, radio) + comido * s.r2
        s.rgb, s.a = np.zeros((s.alto, s.ancho, 3), f32), np.zeros((s.alto, s.ancho), f32)

    def caja(s, w, h, r, dx=0., dy=0.):
        qx, qy = np.abs(s.X - dx - w / 2) - w / 2 + r, np.abs(s.Y - dy - h / 2) - h / 2 + r
        return r - np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - np.minimum(np.maximum(qx, qy), 0)

    def encima(s, color, a):
        """Pinta con ese color y esa opacidad sobre lo que ya hay."""
        color = np.broadcast_to(np.asarray(color, f32), s.rgb.shape)
        t = a + s.a * (1 - a)
        s.rgb = np.where(t[..., None] > 1e-4, (color * a[..., None] + s.rgb * (s.a * (1 - a))[..., None]) / np.maximum(t, 1e-4)[..., None], color)
        s.a = t

    def luz(s, z, fuerza=1.0):
        """Cuánto más clara u oscura que lo plano queda esa superficie: 1, igual."""
        gx, gy = (np.gradient(z, axis=e) * D for e in (1, 0))
        n = np.dstack([-gx, -gy, np.ones_like(gx)])
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        k = np.clip((n * LUZ).sum(2), 0, 1) / LUZ[2]
        return 1 + (k - 1) * fuerza, n

    def alumbrar(s, k, donde):
        """La luz de un canto sobre la piedra de abajo: oscurece con sepia y aclara con crema."""
        s.encima(rgb(30, 20, 10), np.clip(1 - k, 0, .92) * donde)
        s.encima(rgb(255, 250, 236), np.clip((k - 1) * 1.5, 0, .92) * donde)

    def guardar(s, nombre):
        SALE.mkdir(parents=True, exist_ok=True)
        s.rgb = np.where(s.a[..., None] > .004, s.rgb, rgb(40, 30, 20))
        png(SALE / f"{nombre}.png", np.dstack([np.clip(s.rgb, 0, 1), np.clip(s.a, 0, 1)]))
        print("LISTA", nombre, s.ancho, s.alto)


def redondo(d, r):
    t = np.clip(d / r, 0, 1)
    return np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1))


def sombra(c, w, h, radio, dx, dy, blando, fuerza):
    """La que echa hacia afuera, abajo y a la derecha."""
    m = borrosa(suave(-.2, .2, c.caja(w, h, radio, dx, dy)), blando * D)
    c.encima(rgb(14, 9, 4), m * fuerza * suave(.35, -.15, c.d))


def losa():
    """La placa clara y pulida donde se lee: un canto fino que la levanta del granito, y su línea negra abajo y a la derecha."""
    w, h, aire = 96, 64, (2, 4)
    c = Canto(w, h, aire, 1.6, 9001, .07)
    sombra(c, w, h, 1.6, .7, 1.0, .9, .85)
    k, _ = c.luz(1.7 * redondo(c.d, 1.7) + .05 * c.r1 * suave(2.4, 0, c.d), .85)
    c.alumbrar(k, suave(-.1, .15, c.d) * suave(3.4, 1.4, c.d))
    c.encima(rgb(28, 20, 12), suave(.42, .10, np.abs(c.d - .02)) * (.40 + .45 * suave(-.4, .5, (c.X / w + c.Y / h) - 1)))
    c.guardar("panel_losa")


def boton():
    """El botón de piedra crema de esquinas redondas, que se despega de la pared con una sombra negra y ancha."""
    w, h, aire, r = 112, 54, (3, 6), 5.0
    for nombre in ("panel_boton", "panel_boton_apagado", "panel_boton_hundido"):
        c = Canto(w, h, aire, r, 9010, .09)
        if nombre == "panel_boton_hundido":
            sombra(c, w, h, r, .2, .3, .8, .75)
            c.alumbrar(c.luz(-2.2 * redondo(c.d - .5, 2.6) + .05 * c.r1 * suave(3, 0, c.d), .9)[0], suave(.1, .5, c.d) * suave(5.2, 2.4, c.d))
            c.encima(rgb(30, 18, 6), (1 - borrosa(suave(-.3, .3, c.caja(w, h, r, 1.6, 2.2)), 1.7 * D)) * .62 * suave(0, .4, c.d))      # la que cae adentro
        elif nombre == "panel_boton":
            sombra(c, w, h, r, 1.3, 1.9, 1.3, 1.0)
            sombra(c, w, h, r, .2, .3, .5, .7)
            z = 3.4 * redondo(c.d, 3.6) + .07 * c.r1 * suave(4, 0, c.d)
            c.alumbrar(c.luz(z, .80)[0], suave(-.1, .2, c.d) * suave(6.0, 2.6, c.d))
            c.encima(rgb(255, 252, 240), .55 * np.exp(-((c.d - 2.2) / .55) ** 2) * suave(.62, .30, (c.X / w + c.Y / h) / 2))      # el filo pulido
        else:
            sombra(c, w, h, r, .4, .6, .8, .55)
            c.alumbrar(c.luz(1.2 * redondo(c.d, 2.4) + .05 * c.r1 * suave(3, 0, c.d), .55)[0], suave(-.1, .2, c.d) * suave(4.4, 2.0, c.d))
        c.encima(rgb(24, 15, 7), suave(.62, .18, np.abs(c.d - .10)) * (.62 if nombre == "panel_boton_apagado" else .86))
        c.guardar(nombre)


def hueco():
    """Un rebaje en la piedra: el renglón elegido, la canaleta de lo que se corre."""
    w, h, aire = 64, 40, (1, 1)
    c = Canto(w, h, aire, 1.4, 9020, .06)
    c.encima(rgb(36, 24, 10), (1 - borrosa(suave(-.3, .3, c.caja(w, h, 1.4, 1.1, 1.5)), 1.1 * D)) * .66 * suave(-.05, .2, c.d))
    c.encima(rgb(30, 20, 9), suave(.5, .14, np.abs(c.d - .25)) * (.80 - .45 * suave(.8, 1.2, c.X / w + c.Y / h)))
    c.encima(rgb(255, 250, 236), suave(.45, .12, np.abs(c.d + .42)) * .62 * suave(.9, 1.2, c.X / w + c.Y / h))      # el labio de abajo, que agarra luz
    c.guardar("panel_hueco")


def moldura(c, en, medio, alto, color, brillo=.8):
    """Un cordón de metal a "en" puntos del borde."""
    t = np.clip(1 - np.abs(c.d - en) / medio, 0, 1)
    lomo = np.sqrt(1 - (1 - t) ** 2)
    k, n = c.luz(alto * lomo + .03 * c.r1, 1.0)
    v = 2 * n[..., 2:] * n - np.array([0, 0, 1])      # un metal refleja el cielo: claro arriba a la izquierda, y una banda oscura
    espejo = np.clip((v * LUZ).sum(2), 0, 1)
    c.encima(rampa(.12 + .40 * k * .8 + .06 * c.r2 + .05 * c.r1 + brillo * .45 * espejo ** 6, color), suave(0, .28, t))


def cuadro():
    """El marco de oro de un retrato, y el del botón prendido: el cordón, el surco negro y la sombra que echa adentro."""
    w, h = 69, 57
    c = Canto(w, h, (3, 4), 1.8, 9030, .05)
    sombra(c, w, h, 1.8, .8, 1.2, 1.0, .85)
    c.encima(rgb(10, 6, 2), (1 - borrosa(suave(-.3, .3, c.caja(w, h, 1.8, 2.6, 3.2)), 1.3 * D)) * .75 * suave(2.0, 2.6, c.d))
    c.encima(rgb(16, 9, 3), suave(-.1, .15, c.d) * suave(3.4, 3.0, c.d))
    moldura(c, 1.45, 1.35, 1.5, ORO)
    c.guardar("panel_cuadro")
    c = Canto(112, 54, (3, 6), 5.0, 9031, .05)
    moldura(c, 1.7, 1.0, 1.2, ORO)
    c.encima(rgb(24, 12, 2), suave(.4, .1, np.abs(c.d - 2.9)) * .55 + suave(.4, .1, np.abs(c.d - .5)) * .55)
    c.guardar("panel_filete")
    c = Canto(96, 64, (0, 0), 1.2, 9032, .03)      # el de las noticias: uno solo, fino, metido en la hoja
    c.encima(rgb(24, 12, 2), suave(1.35, .75, np.abs(c.d - 3.6)) * .62)
    moldura(c, 3.6, .85, 1.1, ORO)
    c.guardar("panel_filete_fino")


def cano():
    """La barra: un caño de acero con el fondo negro, y el líquido de adentro en grises, que toma el color de quien la dibuja."""
    w, h = 96, 24
    c = Canto(w, h, (2, 3), 1.6, 9040, .04)
    sombra(c, w, h, 1.6, .6, .9, .8, .8)
    fondo = rampa(.18 + .30 * suave(0, h, c.Y) + .03 * c.r1, [(6, 6, 7), (22, 21, 21), (52, 50, 48), (86, 83, 78), (110, 106, 100)])
    c.encima(fondo, suave(-.1, .15, c.d))
    c.encima(rgb(0, 0, 0), (1 - borrosa(suave(-.3, .3, c.caja(w, h, 1.6, 2.8, 3.8)), 1.2 * D)) * .8 * suave(2.4, 3.0, c.d))
    moldura(c, 1.55, 1.55, 1.7, ACERO, .9)
    c.encima(rgb(8, 7, 6), suave(.35, .1, np.abs(c.d - 3.0)) * .9 + suave(.35, .1, np.abs(c.d - .02)) * .7)
    c.guardar("panel_cano")
    w, h = 64, 18
    c = Canto(w, h, (0, 0), .8, 9041, .0)
    y = c.Y / h
    v = .50 + .40 * np.exp(-((y - .30) / .20) ** 2) + .10 * suave(.75, 1.0, y) - .22 * suave(.55, .95, y) - .20 * suave(.10, 0, y) + .012 * c.r2 + .012 * c.r1
    v = v + .10 * suave(1.2, .2, c.X) - .16 * suave(1.6, .2, w - c.X)
    c.encima(np.clip(v, 0, 1)[..., None] * np.ones(3), suave(-.05, .2, c.d))
    c.guardar("panel_relleno")


def taco():
    """Lo que se agarra de la barra para correr una lista: un taco de piedra redondeado."""
    w, h = 8, 40
    c = Canto(w, h, (0, 1), 2.6, 9050, .05)
    sombra(c, w, h, 2.6, .3, .5, .5, .9)
    z = 2.6 * redondo(c.d, 3.0) + .05 * c.r1
    c.alumbrar(c.luz(z, .95)[0], suave(-.1, .2, c.d))
    c.encima(rgb(255, 252, 240), .5 * np.exp(-((c.d - 1.5) / .45) ** 2) * suave(.62, .30, (c.X / w + c.Y / h) / 2))
    c.encima(rgb(24, 15, 7), suave(.55, .15, np.abs(c.d - .10)) * .9)
    c.guardar("panel_taco")


for que in (losa, boton, hueco, cuadro, cano, taco):
    que()
