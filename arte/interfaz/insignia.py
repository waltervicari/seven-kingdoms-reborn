"""La chapa de las insignias que van sobre la gente en el mapa (marcas.gd): un esmalte del color del reino, en un aro de oro viejo. Son dos piezas: el esmalte, en
grises claros, que se multiplica por el color, y el aro con su sombra, que va encima. Encima de las dos va la figura tallada de su oficio. Un punto de luz del mismo
lado que las figuras. Corre en el Python de Blender: arte/interfaz/insignia.sh. GPL-3.0-or-later. Parte de 7k-moderno."""
import pathlib
import sys

import numpy as np

AQUI = pathlib.Path(__file__).parent
sys.path[:0] = [str(AQUI.parent / "normandos")]
from lienzo import png      # noqa: E402

SALE = AQUI.parents[1] / ".sk/interfaz"
N, FINO = 128, 4               # el archivo, y cuántas muestras por punto de cada lado
BORDE, AFUERA, ADENTRO = .96, .90, .75      # del medio a la orilla: el contorno oscuro, y el aro
LUZ = np.array([-.52, -.62, .72]) / np.linalg.norm([.52, .62, .72])
ORO = np.array([(30, 17, 5), (96, 58, 16), (176, 120, 38), (232, 184, 84), (255, 238, 176)]) / 255.

y, x = (np.mgrid[0:N * FINO, 0:N * FINO] + .5) / (N * FINO) * 2 - 1
r = np.hypot(x, y)
u = np.stack([x, y]) / np.maximum(r, 1e-6)


def guardar(nombre, color, alfa):
    a = np.dstack([color * alfa[..., None], alfa]).reshape(N, FINO, N, FINO, 4).mean((1, 3))
    a[..., :3] /= np.maximum(a[..., 3:], 1e-4)
    SALE.mkdir(parents=True, exist_ok=True)
    png(SALE / f"insignia_{nombre}.png", np.clip(a, 0, 1))
    print("LISTA", nombre)


def luz(pendiente):
    n = np.dstack([u[0] * pendiente, u[1] * pendiente, np.ones_like(r)])
    return np.clip((n / np.linalg.norm(n, axis=2, keepdims=True) * LUZ).sum(2), 0, 1)


# hundido en el aro: más oscuro contra la orilla de arriba, que le hace sombra
hondo = np.clip((r - .35) / (ADENTRO - .35), 0, 1) ** 2 * (.5 - .5 * (u * LUZ[:2, None, None]).sum(0) * -1.2)
esmalte = np.clip(.98 - .42 * hondo, 0, 1)
guardar("esmalte", np.dstack([esmalte] * 3), (r < (AFUERA + ADENTRO) / 2).astype(float))

t = np.clip((r - ADENTRO) / (AFUERA - ADENTRO), 0, 1) * 2 - 1      # de -1 a 1, a lo ancho del aro: medio caño
k = np.clip(luz(t * 1.7) * 1.12 - .06, 0, 1)
oro = np.dstack([np.interp(k, np.linspace(0, 1, len(ORO)), ORO[:, c]) for c in range(3)])
aro = (r >= ADENTRO) & (r <= AFUERA)
filo = ((r > AFUERA) & (r <= BORDE)) | ((r >= ADENTRO - .05) & (r < ADENTRO))
guardar("aro", np.where(aro[..., None], oro, np.array([.07, .045, .02])), np.where(aro, 1., np.where(filo, .92, 0.)))
