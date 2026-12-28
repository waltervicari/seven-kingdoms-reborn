"""Los materiales que suma quien hace el fuerte. Sólo los toca él. Semillas 1100 a 1119. Un ejemplo:

    @material(1100)
    def nombre(L):                      # el mismo nombre que en atlas_fuerte.FRANJAS
        h, w = tam("nombre")
        alt = ...                       # el relieve, en píxeles
        L.poner("nombre", color, alt, .9)

Todo lo que hace falta está en lienzo.py; el ejemplo largo, pintar_piedra.roca. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import numpy as np

from lienzo import cuadricula, f32, material, mez, n01, rampa, rgb, ruido, suave, tam
from pintar_piedra import facetas


@material(1100)
def hacha(L):
    """Hoja de hacha danesa: hierro claro martillado, más oscuro y herrumbrado contra el ojo, con el bisel del filo recién afilado y, antes, dos
    rayas y una hilera de puntos hechos a punzón. La forma se la da el modelo (fuerte.hoja_de_hacha): acá, x va del ojo al filo."""
    h, w = tam("hacha")
    Y, X = cuadricula(h, w)
    t, s = X / (w - 1), Y / (h - 1) * 2 - 1
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.3), ruido(h, w, 1.8)
    mar = facetas(h, w, 34, .6, .12)                                         # los golpes del martillo
    ray = ruido(h, w, .8, ax=.12, ay=2.2)                                      # rayas de la piedra de afilar, a lo ancho
    borde = 1 - np.abs(s)
    bisel = suave(.845, .865, t + .006 * medio)
    lomo = suave(.30, .0, t)
    ox = np.clip(suave(1.0, 1.95, ruido(h, w, 1.25) + .35 * fino + 1.5 * lomo + 1.1 * suave(.14, .0, borde) - 1.6 * bisel), 0, 1)
    v = .37 + .07 * medio + .05 * gde + .045 * mar + .045 * ray - .20 * lomo + .10 * t + bisel * (.34 + .05 * ray)
    c = rampa(v, [(66, 65, 63), (106, 105, 102), (146, 145, 141), (186, 185, 180), (236, 235, 230)])
    alt = .60 * mar + .12 * fino + .30 * ray * bisel - 5.0 * bisel * suave(.86, 1.0, t)
    surco = np.zeros((h, w), f32)
    for x, an in ((.765, 1.7), (.805, 1.4)):                                 # las dos rayas, paralelas al filo
        surco = np.maximum(surco, np.exp(-(((t - x) * w) / an) ** 2) * suave(.05, .10, borde))
    paso = 26.0
    dy = (Y - h / 2 + paso / 2) % paso - paso / 2
    surco = np.maximum(surco, suave(4.2, 2.6, np.hypot((t - .705) * w, dy)) * suave(.10, .13, borde))
    for x, y, a, b in ((.44, .5, 15, 3.2), (.44, .5, 3.2, 15)):              # y una crucecita
        surco = np.maximum(surco, suave(1.25, .85, np.maximum(np.abs(X - x * w) / a, np.abs(Y - y * h) / b)))
    alt -= 2.6 * surco
    c = mez(c, rgb(44, 40, 36), surco * .62)
    c = mez(c, rampa(.5 + .2 * medio, [(82, 48, 28), (124, 78, 46), (152, 108, 72)]), ox * .82)
    c *= (1 - .28 * np.exp(-(((t - .85) * w) / 1.6) ** 2))[..., None]        # donde empieza el bisel
    L.poner("hacha", c, alt - 1.2 * ox, .42 + .42 * ox + .08 * n01(medio) - .12 * bisel * (1 - ox), metal=.30 * (1 - ox), fuerza=.8, ao=.6, radio=4)
