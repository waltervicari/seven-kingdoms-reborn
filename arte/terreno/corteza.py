# Corteza de los troncos: mitad izquierda roble (surcos verticales hondos), mitad derecha abedul (gris crema, con
# rayitas acostadas y manchas negras en rombo). La base oscura del tronco no está acá, porque el dibujo se repite a lo
# alto: la pone frente3d/sombreadores/corteza.gdshader.
# Uso: python corteza.py     Salida: corteza_color.png y corteza_normal.png     7k-moderno, GPL-3.0-or-later
from comun import *


def roble(n):
    dx = ruido(n, 6, 201, 4) * 22
    I, J = np.meshgrid(np.arange(n), np.arange(n))
    d1, d2, _ = voronoi(n, (18, 5), 202); g = muestrear(d2 - d1, I + dx, J + ruido(n, 5, 203, 3) * 30)
    z = suave(0, .55, g) * .8 + .2 * normalizar(ruido(n, 40, 204, 4)) + .2 * ruido(n, (30, 6), 205, 3)
    c = mezclar(color("#463b30"), color("#6a5e4e"), np.clip(z, 0, 1)[..., None])
    return z, mezclar(c, color("#6d7a4a"), (suave(.25, .8, ruido(n, 5, 206, 4)) * .5)[..., None])


def abedul(n):
    """El blanco puro se ve encendido a la sombra: el fondo es un crema agrisado, y las manchas bajan el promedio."""
    r = azar(211)
    J, I = np.meshgrid(np.arange(n) / n, np.arange(n) / n)                      # J a lo ancho (dos vueltas), I a lo alto
    c = mezclar(color("#a89f8d"), color("#837866"), normalizar(ruido(n, (5, 12), 210, 4))[..., None])
    c = mezclar(c, color("#8c7259"), (suave(.10, .55, ruido(n, (6, 9), 212, 4)) * .45)[..., None])      # tostado donde se despega
    rayas = suave(.24, .40, ruido(n, (9, 46), 208, 3)) * suave(-.25, .15, ruido(n, (4, 7), 213, 2))
    rombos = np.zeros((n, n))
    for _ in range(11):                                                       # cicatrices de ramas: rombos acostados, de borde roto
        x, y, a, b = r.random(), r.random(), r.uniform(.09, .20), r.uniform(.025, .060)
        dx, dy = np.abs((J - x + .5) % 1 - .5) / a, np.abs((I - y + .5) % 1 - .5) / b
        rombos = np.maximum(rombos, suave(1.05, .70, dx ** 1.15 + dy + .55 * ruido(n, (14, 30), 214, 3)))
    negro = np.clip(rayas * .85 + rombos, 0, 1)
    z = .8 + .1 * ruido(n, (8, 24), 207, 3) - .40 * negro + .12 * suave(.05, .0, np.abs(ruido(n, (5, 16), 215, 3)))
    return z, mezclar(c, color("#241f1b"), (negro * .92)[..., None])


n = 512
(zr, cr), (zb, cb) = roble(n), abedul(n)
p = lambda v: v[:, ::2]
z = np.concatenate([p(zr), p(zb)], 1); c = np.concatenate([p(cr), p(cb)], 1)
nm = np.concatenate([normal_de(p(zr), 7), normal_de(p(zb), 5)], 1)
ao = np.clip(.45 + .7 * z, 0, 1)
guardar_png(HORNO / "corteza_color.png", a_srgb(c * ao[..., None]))
guardar_png(HORNO / "corteza_normal.png", np.stack([nm[..., 0] * .5 + .5, nm[..., 1] * .5 + .5, ao], -1))
print("corteza lista")
