# El hielo de la orilla en el terreno nevado: placas partidas que flotan, en mosaico. Rojo: cuánto falta para el borde de la placa (0 en el agua libre);
# verde: un número por placa, para que falten algunas; azul: la nieve y la escarcha de arriba. De guía, la costa de I_TERN2.RES (1998), con sus trozos sueltos.
# Uso: python hielo.py     Salida: hielo.png     7k-moderno, GPL-3.0-or-later
from comun import *

n = 512
J, I = np.meshgrid(np.arange(n), np.arange(n)); dx, dy = ruido(n, 9, 811, 4) * 16, ruido(n, 9, 812, 4) * 16
d1, d2, q = voronoi(n, 11, 813, .85); T = lambda v: muestrear(v, J + dx, I + dy)
borde = np.clip(T(d2 - d1) / .62, 0, 1)
placa = np.floor(muestrear(q, np.round(J + dx), np.round(I + dy)) * 255) / 255
escarcha = normalizar(.6 * ruido(n, 14, 814, 5, .6) + .5 * ruido(n, 60, 815, 3) + .5 * suave(.05, .5, borde))
guardar_png(HORNO / "hielo.png", np.stack([borde, placa, escarcha], -1))
