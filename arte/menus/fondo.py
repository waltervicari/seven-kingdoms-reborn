"""La pared de los menús de espadas: dos losas de roca oscura, una apoyada sobre la otra, con la grieta entre las dos a la altura del original y su
piel picada como cuero. Va de -133 a 933 a lo ancho: 16:9. En 4:3 se ve de 0 a 800, como la vieja.
construir.sh fondo:chico, un tercio del tamaño, para probar. GPL-3.0-or-later. Parte de 7k-moderno."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from taller import *                              # noqa: E402,F403

chico = "chico" in sys.argv
u = U / 3 if chico else U
p = Pieza(-400 / 3, 0, 2800 / 3, 600, 7010, u)
X, Y = p.X, p.Y
fino, medio, grande = p.r(.75), p.r(1.35), p.r(2.1)

# la losa: planos partidos grandes y chicos, y pliegues anchos en diagonal, de abajo a la izquierda a arriba a la derecha
g = p.r(2.4)
diagonal = np.sin((X * .62 + Y * 1.0) / 78 + .9 * g) * .5 + np.sin((X * .5 + Y * 1.1) / 171 + 1.1 * p.r(2.6))
losa = 2.6 * diagonal + .9 * grande + .9 * p.planos(92, .15) - .8 * p.planos(60, .15) + .7 * p.planos(24, .22) - .6 * p.planos(15, .22)
# la piel: manchas altas y pozos retorcidos, a dos tamaños
m1, m2 = p.banda(7.5), p.banda(3.4)
cuero = .75 * np.tanh(1.5 * m1 + .5 * medio) + .50 * np.tanh(1.4 * m2)
pozos = suave(-.7, -1.9, m1) + .7 * suave(-.9, -2.0, m2)
rajas = suave(.045, .0, np.abs(p.r(1.8, corte=.006))) * suave(.4, 1.3, p.r(2.0))
z = losa + .46 * cuero - .55 * pozos + .22 * medio + .05 * fino - 2.4 * rajas

# la grieta entre las dos losas: el borde baila en las dos direcciones, para que no quede peinado
baila = 3.2 * p.r(1.9, corte=.004) + 1.5 * p.r(1.5, corte=.03) + .35 * fino
t = Y - 195 - 2.5 * np.sin(X / 121 + .8) - 1.6 * np.sin(X / 47) + baila
arriba = 11 * redondo(np.clip(-t, 0, None), 6.5) - 2.0 * suave(0, 70, -t)
ancho = 2.0 + 1.2 * n01(p.r(2.0))
abajo = -13 + 14 * redondo(np.clip(t - ancho, 0, None), 7.5) + 3.0 * np.exp(-((t - 13) / 11) ** 2) * (1 + .35 * grande)
z = z * np.where(t < 0, 1, .35 + .65 * suave(0, 12, t)) + np.where(t < 0, arriba, abajo)
# otra, borrada, más abajo, como en la vieja
t2 = Y - 424 - 5 * np.sin(X / 150 + 2) + 1.2 * baila
falta = suave(-.2, .8, p.r(2.3))
z -= (3.2 * np.exp(-(t2 / 1.7) ** 2) + 2.0 * suave(-1, 4, t2) * suave(60, 8, t2)) * falta
# y las de las dos orillas
for x0, lado in ((-124, 1), (924, -1)):
    q = (X - x0) * lado + .8 * p.r(1.8, corte=.004) * 3 + .3 * fino
    z -= 13 * np.exp(-(np.clip(q, 0, None) / 1.8) ** 2) * (q > 0) + 9 * suave(1, -2, q)

c = rampa(.45 + .10 * grande + .08 * medio + .05 * fino + .045 * cuero, [(24, 23, 23), (44, 43, 42), (68, 66, 64), (98, 95, 90), (136, 132, 122)])
c = mez(c, c * rgb(255, 230, 168) * 1.15, suave(.2, 1.7, p.r(1.9)) * .48)                       # lo pardo del viejo
c = mez(c, rgb(118, 110, 78) * (.75 + .35 * n01(fino))[..., None], suave(1.5, 2.3, p.r(1.3)) * suave(-.4, .8, m2) * .5)      # liquen
c = mez(c, rgb(13, 12, 12), np.clip(pozos * .30 + rajas * .8, 0, 1))
claro = lambda x, y, rx, ry: np.exp(-(((X - x) / rx) ** 2 + ((Y - y) / ry) ** 2))
luz = .28 + .58 * claro(420, 310, 380, 230) + 1.0 * claro(470, 212, 210, 32) + .42 * claro(500, 290, 210, 90) + .12 * claro(400, 90, 330, 90)
p.capa(np.full(z.shape, 9.0, f32), z, c * np.clip(luz, 0, 1.9)[..., None], .66 - .16 * n01(medio) + .22 * pozos - .10 * suave(.2, 1.4, grande))
p.gastar(filo=.34, mugre=.62, radio=1.5, tono=(255, 247, 228))
foto(p, "fondo_chico" if chico else "fondo", sombra=False, cada=1 if chico else 2, fino=None if chico else p.z - borrosa(p.z, 1.6), muestras=72, sol=4.6, mundo=.70)
