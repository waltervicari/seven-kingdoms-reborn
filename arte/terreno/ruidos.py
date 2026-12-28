# Texturas auxiliares del terreno: ruido.png (4 ruidos en mosaico), agua.png (normal de olas xy, espuma, altura).
# 7k-moderno, GPL-3.0-or-later
from comun import *

n = 512
guardar_png(HORNO / "ruido.png", np.stack([ecualizar(ruido(n, 4, 1, 5)), ecualizar(ruido(n, 9, 2, 5)),
                                            normalizar(ruido(n, 30, 3, 4)), normalizar(ruido(n, 3, 4, 2))], -1))


# ---------- agua.png: un mar en mosaico, sumado de ondas con viento dominante. Las crestas se afinan corriendo el agua
# hacia ellas (como en una ola real), y donde más se junta es donde rompe la espuma. Un azulejo = "tile" del sombreador.
def mar(n, viento, semilla, larga=3.5, corta=80., caida=2.35, abanico=1.5, filo=.62):
    """larga y corta: ondas por azulejo de la más larga y la más corta. Devuelve altura (desvío 1) y cuánto se junta."""
    f = np.fft.fftfreq(n, 1 / n); fx, fy = np.meshgrid(f, f); k = np.hypot(fx, fy); k[0, 0] = 1
    hacia = np.abs((fx * np.cos(viento) + fy * np.sin(viento)) / k) ** abanico * .92 + .08
    e = k ** -caida * hacia * np.exp(-(larga / k) ** 4) * np.exp(-(k / corta) ** 2); e[0, 0] = 0
    r = azar(semilla); z = e * (r.normal(size=(n, n)) + 1j * r.normal(size=(n, n)))
    sal = lambda c: np.fft.ifft2(c).real
    h = sal(z); s = h.std(); h /= s
    dx, dy = sal(1j * fx / k * z) / s, sal(1j * fy / k * z) / s
    J, I = np.meshgrid(np.arange(n) + 0., np.arange(n) + 0.); a, b = J, I
    paso = filo * n / 95.
    for _ in range(9): a, b = J - paso * muestrear(dx, a, b), I - paso * muestrear(dy, a, b)
    junta = -(np.roll(dx, -1, 1) - np.roll(dx, 1, 1) + np.roll(dy, -1, 0) - np.roll(dy, 1, 0)) * .5
    return muestrear(h, a, b), muestrear(junta / junta.std(), a, b)


h, junta = mar(n, .52, 41)
h = desenfocar(h, .7); nm = normal_de(h, 3.0)
a, _, _ = voronoi(n, 9, 31); c, _, _ = voronoi(n, 21, 32); e, _, _ = voronoi(n, 64, 35)
burbujas = .5 * suave(.62, .1, a + .25 * ruido(n, 7, 33, 4)) + .8 * suave(.6, .15, c + .3 * ruido(n, 30, 36, 3)) + .5 * suave(.55, .2, e)
espuma = ecualizar(burbujas + .9 * ruido(n, 12, 34, 5) + .5 * ruido(n, 7, 33, 4))
guardar_png(HORNO / "agua.png", np.stack([nm[..., 0] * .5 + .5, nm[..., 1] * .5 + .5, espuma, ecualizar(h + .35 * np.maximum(junta, 0))], -1))
