# Los suelos del terreno nevado (juego de terreno 2), con las mismas capas y el mismo tamaño que los del normal (suelo.py), en el mismo orden: nieve
# asentada, costra que peinó el viento, camino pisado de nieve y barro helado, orilla de canto y escarcha, roca oscura. Y el risco de roca oscura.
# En los dibujos de 1998 (I_TERN2.RES, I_HILL2.RES) este terreno es blanco todo el año, con montículos blandos, la costa gris y los riscos casi negros.
# Uso: blender --background -t 4 --python suelo_nevado.py -- NOMBRE [resolución]     Salida: nevado_NOMBRE_{color,normal}.png
# 7k-moderno, GPL-3.0-or-later
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from suelo import *

N = 1024
SECAS = [("#6a5a38", "#a8915c"), ("#5d5334", "#94824f"), ("#75623c", "#bba66e")]


def mapas(ciclos, semilla, octavas=4, caida=.5): return ruido(N, ciclos, semilla, octavas, caida)


def lomitas(cuantas, semilla, radio, alto):
    """Montículos redondos y sueltos, como los del dibujo original: la nieve que tapó una mata o una piedra. Con el borde largo a sotavento."""
    r = azar(semilla); z = np.zeros((N, N)); k = N / LADO; m = int(radio * k * 3.2); J, I = np.meshgrid(np.arange(-m, m + 1), np.arange(-m, m + 1))
    for _ in range(cuantas):
        x, y, q, a = r.integers(0, N), r.integers(0, N), radio * k * r.uniform(.5, 1.), r.uniform(-.5, .5)
        u, v = (J * np.cos(a) + I * np.sin(a)) / q, (-J * np.sin(a) + I * np.cos(a)) / q; u = np.where(u > 0, u / 1.9, u)
        ii, jj = (I + y) % N, (J + x) % N
        z[ii, jj] = np.maximum(z[ii, jj], alto * r.uniform(.35, 1.) * np.exp(-(u * u + v * v) * 1.6))
    return z


def nieve(r, res):
    """Nieve asentada de hace unos días: montículos, hoyos y una ondita del viento. Lisa a propósito: de lejos lo que se ve es el claro y oscuro grande."""
    dx, dy = mapas(4, 311) * 60, mapas(4, 312) * 60; I, J = np.meshgrid(np.arange(N), np.arange(N))
    onda = np.sin(((I + dx) * 9 + (J + dy) * 24) * 2 * np.pi / N) * suave(-.1, .5, mapas(5, 313, 3))
    z = .055 * mapas(5, 314, 3, .45) + .020 * mapas(14, 315, 3) + lomitas(34, 316, .17, .040) + lomitas(110, 317, .07, .016) + .0028 * onda + .0016 * mapas(150, 318, 2)
    hondo = z - desenfocar(z, 30)
    c = mezclar(color("#dfe6ef"), color("#f1f4f8"), normalizar(mapas(7, 319))[..., None])
    c = mezclar(c, color("#b9c8dc"), (suave(.004, -.030, hondo) * .75)[..., None])                       # en los hoyos, la nieve es azul
    c = c * (1 + .035 * azar(320).normal(size=(N, N)))[..., None]
    return [piso(z, np.clip(c, 0, 1), LADO, 1024 if res > 512 else 512)], dict(alcance=.22, oscuro=.34, plano=1.)


def costra(r, res):
    """Costra barrida: el viento la talla en lomos cortos, con filo de un lado, y entre uno y otro asoma el pasto seco."""
    dx, dy = mapas(5, 331) * 70, mapas(5, 332) * 70; I, J = np.meshgrid(np.arange(N), np.arange(N)); T = lambda v: muestrear(v, I + dx, J + dy)
    lomos = np.abs(T(mapas((6, 14), 333, 4, .5))); filo = T(mapas((9, 30), 334, 3))
    z = .045 * mapas(5, 335, 3, .45) + .034 * suave(.0, .42, lomos) * suave(-.30, .30, mapas(6, 340, 3)) + .006 * filo + lomitas(60, 339, .09, .018) + .003 * mapas(120, 336, 2)
    hondo = z - desenfocar(z, 16)
    c = mezclar(color("#cdd7e4"), color("#eef2f7"), suave(-.018, .014, hondo)[..., None])
    c = mezclar(c, color("#a9b6c6"), (suave(-.006, -.026, hondo) * .7)[..., None])
    c = c * (1 + .04 * azar(337).normal(size=(N, N)))[..., None]
    p = [piso(z, np.clip(c, 0, 1), LADO, 1024 if res > 512 else 512)]
    donde = mapas(6, 338, 3)                                       # matas secas, casi tapadas: puntas sueltas que salen de la costra
    x, y, i = enmosaicar(r, 620, LADO, .25); s = campo(donde, x, y) > .10; x, y, i = x[s], y[s], i[s]
    x, y, lg, an, ru, ca, b, q = de_matas(r, (x, y, i), 9, .040, .105, .0115, .50, SECAS, [.4, .35, .25], .16, .8)
    p.append(briznas(r, x, y, campo(z, x, y) - .004, lg, an, ru, ca, b * .8, q))
    return p, dict(alcance=.16, oscuro=.46, plano=1.)


def pisada(r, res):
    """Por donde se camina: la nieve se pisó, se derritió y se volvió a helar con el barro. Pardo grisáceo, con nieve sucia en lo hondo y paja."""
    z = .050 * mapas(6, 351, 5, .6) + .020 * mapas(24, 352, 5, .65) + .006 * mapas(110, 353, 3)
    z = pisadas(z, r, 16, .130, .055, .016); z = pisadas(z, r, 5, .095, .090, .016, True)
    chico, medio = z - desenfocar(z, 5), z - desenfocar(z, 24)
    c = mezclar(color("#4b4540"), color("#756c61"), normalizar(mapas(7, 354, 5, .55))[..., None])
    c = mezclar(c, color("#322c26"), (suave(.002, -.024, medio) * .6)[..., None])
    queda = suave(-.02, .34, mapas(9, 355, 5, .6) + .9 * suave(.0, -.030, medio) - .10)              # la nieve vieja aguanta en lo hondo y a los costados
    c = mezclar(c, mezclar(color("#a8adb3"), color("#cfd5dc"), normalizar(mapas(30, 356, 4))[..., None]), (queda * .88)[..., None])
    c = c * (1 + 13. * np.clip(chico, -.022, .018) + .06 * azar(357).normal(size=(N, N)))[..., None]
    p = [piso(z + .012 * queda, np.clip(c, .01, 1), LADO, 1024 if res > 512 else 512)]
    p += terrones(r, z, ((3600, .006, .013), (1300, .012, .024), (220, .022, .040)), mapas(5, 358) - .25 * queda, .0)
    x, y, i = enmosaicar(r, 1200, LADO, .25); s = campo(mapas(5, 359, 3), x, y) > .05; x, y, i = x[s], y[s], i[s]
    c1 = np.array([color(h) for h in ("#a08a57", "#84713f", "#6a5531")])[r.integers(0, 3, 1200)[i]] * r.uniform(.6, 1.0, 1200)[i][:, None]
    p.append(briznas(r, x, y, campo(z, x, y) + .012, .10 * r.lognormal(0, .35, 1200)[i], .009 * r.uniform(.6, 1.3, 1200)[i], r.uniform(0, 6.28, 1200)[i], np.full(len(x), .985), c1 * .8, c1))
    return p, dict(alcance=.10, oscuro=.70, plano=1.)


def orilla(r, res):
    """La orilla de un agua helada: canto gris y barro duro con escarcha, y placas de hielo que la ola dejó arriba."""
    z = .045 * mapas(4, 371, 4) + .014 * mapas(24, 372, 5, .65); medio = z - desenfocar(z, 24)
    c = mezclar(color("#4e5154"), color("#7b7f82"), normalizar(mapas(5, 373, 6, .6))[..., None])
    c = mezclar(c, color("#33373b"), (suave(.0, -.022, medio) * .6)[..., None])
    nevada = suave(.05, .40, mapas(6, 374, 5, .6) + .5 * suave(.0, .03, medio))
    c = mezclar(c, color("#d5dde6"), (nevada * .85)[..., None]) * (1 + .06 * azar(375).normal(size=(N, N)))[..., None]
    p = [piso(z + .014 * nevada, np.clip(c, 0, 1), LADO, 1024 if res > 512 else 512)]
    zona = mapas(4, 376, 4)
    for cant, lo, hi, u in ((3600, .007, .016, .00), (1300, .015, .034, .08), (240, .034, .075, .12)):
        x, y, i = enmosaicar(r, cant, LADO, .10); s = campo(zona, x, y) + r.normal(0, .12, cant)[i] > u; x, y, i = x[s], y[s], i[s]
        rad = np.exp(r.uniform(np.log(lo), np.log(hi), cant))[i]
        t = np.array([color(h) for h in ("#5b6064", "#767b7e", "#474c51", "#8b8f90", "#6a6761", "#3c4146")])[r.integers(0, 6, cant)[i]] * r.uniform(.8, 1.1, cant)[i][:, None]
        p.append(guijarros(azar_por(i, 6 + cant), x, y, campo(z, x, y) - rad * .15, rad, t, 1 if hi < .02 else 2, (.4, .7), .1))
    x, y, i = enmosaicar(r, 60, LADO, .22); s = campo(zona, x, y) < .10; x, y, i = x[s], y[s], i[s]            # placas de hielo
    rad = r.uniform(.05, .15, 60)[i]; t = np.array([color(h) for h in ("#c3d5e2", "#d9e5ec", "#a9c1d2")])[r.integers(0, 3, 60)[i]]
    p.append(guijarros(azar_por(i, 77), x, y, campo(z, x, y) + .004, rad, t, 2, (.10, .16), .05, 9, (.45, .85)))
    return p, dict(alcance=.12, oscuro=.76, plano=1.)


NEGRA = ("#4d5052", "#74777a", "#5f5b50", "#3f4a41", "#8f9793")              # la de los riscos del dibujo: gris muy oscuro, con algo de verde


def roca_nevada(res):
    """La misma laja que la del normal, oscura y con nieve en las grietas."""
    k, nm, z, ao = roca(res, NEGRA)
    n = k.shape[0]; p = N // n
    q = suave(.62, .38, z) * suave(-.25, .30, mapas(6, 391, 4)[::p, ::p])
    k = mezclar(k, color("#d9e1ea") * mezclar(.55, 1, ao)[..., None], (q * .9)[..., None]); nm[..., :2] *= (1 - .6 * q)[..., None]
    return k, nm / np.linalg.norm(nm, axis=-1, keepdims=True), z, ao


if __name__ == "__main__":
    nombre, res = pedidos()
    limpiar(); r = azar(1000 + sum(map(ord, nombre)))
    cocinar("nevado_" + nombre, {"nieve": lambda: nieve(r, res), "costra": lambda: costra(r, res), "pisada": lambda: pisada(r, res), "orilla": lambda: orilla(r, res),
                                 "roca": lambda: roca_nevada(res), "risco": lambda: risco(res, ("#43474a", "#6d7174", "#5a5648", "#39443b", "#8b928e"))}[nombre](), res, nombre in ("nieve", "costra"))
