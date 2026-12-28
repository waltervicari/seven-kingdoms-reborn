"""Los materiales propios de esqueleto: una función por franja de datos.py, con el mismo nombre. La semilla es de cada una y no se cambia: así, retocar
una no mueve las demás. arte/etnias/construir.sh esqueleto texturas:barro repinta una sola. Lo que ya está hecho, en arte/etnias/pinturas.py.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import numpy as np

import pinturas as P
from lienzo import material, suave


@material(3001)
def barro(L):
    P.revoque(L, "barro", [(150, 118, 84), (186, 152, 112), (210, 180, 140), (226, 200, 164)], desconchado=(150, 116, 82))


@material(3002)
def adobe(L):
    P.bloques(L, "adobe", [(132, 98, 68), (170, 132, 96), (196, 160, 122), (214, 184, 148)], alto=36, ancho=80, junta=(150, 122, 92))


@material(3003)
def junco(L):
    P.paja(L, "junco", [(96, 78, 50), (150, 126, 84), (192, 168, 120), (222, 202, 156)], capas=5, atado=(120, 92, 58))


@material(3004)
def insignia(L):
    """La bandera: x va del mástil a la punta. Acá, un círculo."""
    def dibujo(X, Y, w, h):
        r = np.hypot(X - .30 * w, Y - .5 * h)
        return suave(.27 * h, .25 * h, r) * suave(.15 * h, .17 * h, r)
    P.tela(L, "insignia", dibujo)
