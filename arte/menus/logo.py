"""El logo: las letras de logo_letras.py talladas en oro viejo, con la barra y el triángulo atrás. GPL-2.0-or-later. Parte de 7k-moderno."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import logo_letras as L      # noqa: E402
from taller import *         # noqa: E402,F403

AIRE = 10
p = Pieza(178 - AIRE, 10 - AIRE, 178 + 446 + AIRE, 10 + 162 + AIRE, 7001)
fino, medio, grande = p.r(.8), p.r(1.4), p.r(2.0)
a_puntos = lambda c: [(178 + x / 8, 10 + y / 8) for x, y in c]

ORO = [(84, 40, 8), (150, 84, 16), (222, 146, 34), (252, 192, 64), (255, 224, 128)]
color = lambda k: rampa(.52 + .07 * grande + .05 * medio + .03 * fino + k, ORO)
golpes = p.r(1.0, corte=.072)
rayas = p.r(.6, ax=9) * .5 + p.r(.6, ay=9) * .5

# atrás, la barra con sus puntas y el triángulo: chapa de oro martillada, más opaca que las letras
for forma, z, k, borde in ((L.BARRA, 1.2, -.14, 1.0), (L.PUNTAS[0], 1.15, -.14, .8), (L.PUNTAS[1], 1.15, -.14, .8), (L.TRIANGULO, 2.0, -.06, 1.4)):
    d = poligonos(p.X, p.Y, [a_puntos(forma)])
    baja = suave(20, 80, p.Y) * .20 if forma is L.TRIANGULO else 0
    p.capa(d, z + .9 * redondo(d, borde) + .06 * golpes + .05 * medio, color(k - baja), .34 + .08 * n01(medio) + .05 * n01(rayas), 1.0)

# las letras, con el lomo redondeado como las del original
for renglon, _, contornos in L.letras():
    d = poligonos(p.X, p.Y, [a_puntos(L.aplanar(c)) for c in contornos])
    radio, sube, base = {"kingdoms": (4.6, 4.6, 3.6), "seven": (3.2, 3.2, 4.2), "abajo": (2.2, 2.2, 1.6)}[renglon]
    lomo = redondo(d, radio)
    p.capa(d + .10, base + sube * lomo + .035 * golpes + .05 * medio * lomo, color(.05 + .10 * (lomo - .6)), .23 + .07 * n01(medio) + .06 * np.clip(rayas - .6, 0, 1), 1.0)
p.gastar(filo=.35, mugre=.55, radio=1.0, tono=(255, 236, 170))
foto(p, "logo", muestras=128, sol=3.8, mundo=1.0)
guardar("logo_normal", p.normal() * .5 + .5)
