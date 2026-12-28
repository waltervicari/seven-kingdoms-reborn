"""La piel de escamas de las guaridas: la serpiente de los Wyrm, las torres de los Droog y las garras de los Sauroid.

Gris a propósito: el tono del modelo la vuelve oro y cobre, verde o blanca. Son escamas de verdad, encimadas como tejas: cada una tapa a la de atrás
(la que está hacia u = 0) y levanta el borde libre, con su quilla y su tono, como el mosaico de la lámina. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import numpy as np

from atlas_comunes import ESCAMA
from lienzo import G, cuadricula, f32, material, mez, n01, rampa, rgb, ruido, suave, tam


@material(1290)
def escama(L):
    H, W = tam("escama")
    x0, y0, w, h = ESCAMA
    dx, filas = 23, 3                                     # una columna cada 23 píxeles; 3 escamas a lo alto del pedazo
    cols, dy = w // dx, h / filas
    Y, X = cuadricula(h, w)
    alt, lum = np.full((h, w), -9, f32), np.zeros((h, w), f32)
    tinte, borde = np.zeros((h, w), f32), np.zeros((h, w), f32)
    la, lb = 31.0, dy * .56                               # medio largo y medio ancho
    for i in range(cols):
        for j in range(filas):
            cx, cy = (i + .5) * dx + G.normal(0, 1.6), (j + .5 * (i % 2)) * dy + G.normal(0, 1.4)
            k, t, a, b = np.clip(G.normal(.50, .13), .16, .92), G.random(), la * G.uniform(.90, 1.08), lb * G.uniform(.93, 1.08)
            tuerce = G.normal(0, .06)
            ex = (X - cx + w / 2) % w - w / 2
            ey = (Y - cy + h / 2) % h - h / 2
            ex, ey = ex + ey * tuerce, ey - ex * tuerce
            d = (np.abs(ex / a) ** 2.3 + np.abs(ey / b) ** 1.9) ** (1 / 2.1)
            quilla = np.exp(-(ey / 2.4) ** 2) * suave(1, .2, np.abs(ex / a))
            z = 3.4 * (-ex / a) + 4.6 * np.sqrt(np.clip(1 - d * d, 0, 1)) + .9 * quilla      # el borde libre, hacia u = 0, es lo más alto
            gana = (d < 1) & (z > alt)
            alt = np.where(gana, z, alt)
            lum = np.where(gana, k * (.86 + .22 * suave(.2, -.9, ex / a) + .10 * quilla), lum)
            tinte = np.where(gana, t, tinte)
            borde = np.where(gana, suave(.80, .99, d), borde)
    alt = np.maximum(alt, -3.2)
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.4), ruido(h, w, 1.9)
    c = rampa(lum + .05 * medio + .03 * fino + .03 * gde, [(44, 41, 38), (104, 99, 92), (158, 152, 143), (206, 200, 190), (246, 242, 234)])
    c = mez(c, c * rgb(255, 196, 150) * 1.05, (tinte < .22).astype(f32) * .26)      # algunas, más rojizas; otras, más frías
    c = mez(c, c * rgb(206, 226, 255) * .94, (tinte > .84).astype(f32) * .3)
    c = mez(c, rgb(34, 30, 27), np.clip(borde * .55, 0, 1))
    c = mez(c, rgb(240, 236, 226), suave(.4, 2.2, medio) * .16)         # gastada a manchones
    rug = .50 + .10 * n01(medio) + .28 * borde
    # el pedazo se repite alrededor, para llenar la franja entera
    fy, fx = (np.arange(H) - y0) % h, (np.arange(W) - x0) % w
    z = np.ix_(fy, fx)
    L.poner("escama", c[z], alt[z], rug[z], metal=.08, fuerza=.80, ao=.75, radio=4, filo=.22, mugre=.34)
