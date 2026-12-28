"""«REBORN», lo que le agrega esta versión al logo, con las letras de logo_letras.py y el mismo oro. Dos formas: diagonal (una chapa roja clavada encima, la que va) o debajo (letras sueltas).
    arte/menus/construir.sh reborn
GPL-2.0-or-later. Parte de 7k-moderno."""
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import logo_letras as L      # noqa: E402
from taller import *         # noqa: E402,F403

FORMA = sys.argv[-1] if sys.argv[-1] in ("debajo", "diagonal") else "diagonal"
ORO = [(84, 40, 8), (150, 84, 16), (222, 146, 34), (252, 192, 64), (255, 224, 128)]
ROJO = [(30, 3, 4), (74, 8, 9), (122, 16, 15), (158, 30, 22), (196, 62, 40)]
if FORMA == "debajo":
    p, medio_x, medio_y, giro, por, aire = Pieza(280, 162, 522, 206, 7002), 401, 183, 0, 1 / 8.2, 74
else:
    p, medio_x, medio_y, giro, por, aire = Pieza(530, 104, 716, 214, 7003), 622, 159, 13, 1 / 7.6, 26

g = math.radians(giro)       # lo de la derecha, para arriba
dx, dy = p.X - medio_x, p.Y - medio_y
P, Q = dx * math.cos(g) - dy * math.sin(g), dx * math.sin(g) + dy * math.cos(g)
fino, medio, grande = p.r(.8), p.r(1.4), p.r(2.0)
rayas = p.r(.6, ax=9) * .5 + p.r(.6, ay=9) * .5
golpes = p.r(1.0, corte=.072)
oro = lambda k: rampa(.52 + .07 * grande + .05 * medio + .03 * fino + k, ORO)
letras = [[[(a * por, b * por) for a, b in c] for c in cs] for cs in L.reborn(aire)]
base = 0.0
if FORMA == "diagonal":
    largo = max(a for cs in letras for c in cs for a, _ in c) + 11
    alto = 16.5
    d = caja(P, Q, -largo, -alto, largo, alto, 2.0)
    p.capa(d, 5.2 + .9 * redondo(d, 1.4) + .05 * golpes, oro(-.06), .34 + .08 * n01(medio), 1.0)
    d = caja(P, Q, -largo + 2.4, -alto + 2.4, largo - 2.4, alto - 2.4, 1.0)
    p.capa(d, 6.3 + .10 * golpes + .10 * medio, rampa(.30 + .11 * grande + .10 * medio + .05 * fino, ROJO), .40 + .14 * n01(medio) + .06 * n01(rayas), .15)
    for x in (-largo + 6.2, largo - 6.2):
        d = circulo(P, Q, x, 0, 1.9)
        p.capa(d, 6.6 + 1.7 * redondo(d, 1.9), oro(0), .3, 1.0)
    base = 5.6
radio, sube = 2.6, 2.6
for cs in letras:
    d = poligonos(p.X, p.Y, [[(medio_x + a * math.cos(g) + b * math.sin(g), medio_y - a * math.sin(g) + b * math.cos(g)) for a, b in c] for c in cs])
    lomo = redondo(d, radio)
    p.capa(d + .10, base + 1.6 + sube * lomo + .035 * golpes + .05 * medio * lomo, oro(.05 + .10 * (lomo - .6)), .23 + .07 * n01(medio) + .06 * np.clip(rayas - .6, 0, 1), 1.0)
p.gastar(filo=.35, mugre=.55, radio=1.0, tono=(255, 236, 170))
foto(p, "reborn" if FORMA == "diagonal" else "reborn_debajo", muestras=128, sol=3.8, mundo=1.0)
