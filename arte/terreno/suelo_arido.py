# Los suelos del terreno árido (juego de terreno 3), con las mismas capas y el mismo tamaño que los del normal (suelo.py), en el mismo orden: estepa
# rala, tierra cuarteada, polvo pisado, arena y arenisca. Y la barranca de tierra que comió el agua, para los riscos.
# En los dibujos de 1998 (I_TERN3.RES, I_HILL3.RES) es una estepa parda y verdosa cerca del agua, cuarteada lejos de ella, con riscos de tierra oscura y rayada.
# Uso: blender --background -t 4 --python suelo_arido.py -- NOMBRE [resolución]     Salida: arido_NOMBRE_{color,normal}.png
# 7k-moderno, GPL-3.0-or-later
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from suelo import *

N = 1024


def mapas(ciclos, semilla, octavas=4, caida=.5): return ruido(N, ciclos, semilla, octavas, caida)


def pedregullo(r, z, cuantas, tonos, zona, corte):
    """Piedritas sueltas, medio enterradas. cuantas: (cantidad, radio menor, radio mayor)."""
    p = []
    for cant, lo, hi in cuantas:
        x, y, i = enmosaicar(r, cant, LADO, .08); s = campo(zona, x, y) + r.normal(0, .12, cant)[i] > corte; x, y, i = x[s], y[s], i[s]
        rad = np.exp(r.uniform(np.log(lo), np.log(hi), cant))[i]
        t = np.array([color(h) for h in tonos])[r.integers(0, len(tonos), cant)[i]] * r.uniform(.8, 1.1, cant)[i][:, None]
        p.append(guijarros(azar_por(i, 9 + cant), x, y, campo(z, x, y) - rad * .20, rad, t, 1 if hi < .02 else 2, (.4, .75), .12))
    return p


def grietas(celdas, semilla, ancho, tuerce=22.):
    """Barro que se secó y se partió en placas: dónde está la grieta (1) y a qué altura quedó cada placa, con el borde levantado."""
    I, J = np.meshgrid(np.arange(N), np.arange(N)); T = lambda v: muestrear(v, I + mapas(12, semilla + 1) * tuerce, J + mapas(12, semilla + 2) * tuerce)
    d1, d2, i = voronoi(N, celdas, semilla); e = T(d2 - d1)
    return 1 - suave(.0, ancho, e), T(i), suave(ancho * 5, ancho, e) * suave(0, ancho, e)


def estepa(r, res):
    """Tierra arenosa con matitas bajas y ralas, unas secas y otras que todavía verdean, y piedritas. Entre mata y mata se ve el suelo."""
    z = .050 * mapas(6, 411) + .018 * mapas(30, 412, 4, .6) + .004 * mapas(120, 413, 2); medio = z - desenfocar(z, 24)
    c = mezclar(color("#85744c"), color("#a5925f"), normalizar(mapas(7, 414, 5, .55))[..., None])
    c = mezclar(c, color("#6c5d3d"), (suave(.0, -.022, medio) * .55)[..., None]) * (1 + .07 * azar(415).normal(size=(N, N)))[..., None]
    p = [piso(z, np.clip(c, 0, 1), LADO, 1024 if res > 512 else 512)]
    p += pedregullo(r, z, ((1500, .005, .012), (260, .012, .026)), ("#8f8062", "#a49472", "#756a52"), mapas(6, 416), .05)
    zona = mapas(8, 417, 3)
    for cant, por, radio, largo, ancho, caida, corte in ((1500, 17, .034, .062, .0105, .60, -.10), (560, 34, .050, .100, .0115, .52, .02)):
        x, y, i = enmosaicar(r, cant, LADO, .25); s = campo(zona, x, y) + r.normal(0, .15, cant)[i] > corte; x, y, i = x[s], y[s], i[s]
        x, y, lg, an, ru, ca, b, q = de_matas(r, (x, y, i), por, radio, largo, ancho, caida, [("#4e4c26", "#7f7c3f"), ("#5c5228", "#978a4c"), ("#6d5f33", "#b09c5e"), ("#444a24", "#6f7a3a")], [.28, .30, .28, .14])
        p.append(briznas(r, x, y, campo(z, x, y) - .006, lg, an, ru, ca, b * .60, q))
    return p, dict(alcance=.13, oscuro=.70, plano=.85)


def cuarteada(r, res):
    """Barro que se secó: placas chicas adentro de otras grandes, con el borde levantado, polvo en las grietas anchas y alguna mata en una juntura."""
    g1, id1, b1 = grietas(13, 431, .055); g2, id2, b2 = grietas(34, 435, .050, 14.)
    parte = suave(-.35, .15, mapas(5, 439, 3))                               # no en todos lados: hay manchones lisos de polvo
    g = np.clip(g1 * mezclar(.45, 1, parte) + .62 * g2 * parte, 0, 1)
    z = .040 * mapas(5, 440, 3, .45) + .004 * mapas(60, 441, 4) + (.007 * (id1 - .5) + .006 * (id2 - .5) + .005 * b1 + .004 * b2) * parte - .026 * g
    c = mezclar(color("#9a8456"), color("#bba571"), (.55 * normalizar(mapas(6, 442, 5, .55)) + .28 * id2 + .17 * id1)[..., None])
    c = mezclar(c, color("#4a3b26"), (suave(.12, .75, g) * .80)[..., None]) * (1 + .05 * azar(443).normal(size=(N, N)))[..., None]
    p = [piso(z, np.clip(c, 0, 1), LADO, 1024 if res > 512 else 512)]
    p += pedregullo(r, z, ((900, .005, .012), (170, .012, .030)), ("#a08d66", "#8a7a58", "#b6a47c"), mapas(6, 444), .12)
    x, y, i = enmosaicar(r, 150, LADO, .25); s = campo(mapas(6, 445, 3), x, y) > .12; x, y, i = x[s], y[s], i[s]
    x, y, lg, an, ru, ca, b, q = de_matas(r, (x, y, i), 20, .036, .080, .0110, .52, [("#6d5f33", "#b09c5e"), ("#5c5228", "#978a4c")], [.6, .4])
    p.append(briznas(r, x, y, campo(z, x, y) - .004, lg, an, ru, ca, b * .60, q))
    return p, dict(alcance=.09, oscuro=.62, plano=1.)


def polvo(r, res):
    """Por donde se camina: polvo fino y claro, con huellas de zapato y de casco, piedritas y paja."""
    z = .045 * mapas(6, 451, 4, .5) + .010 * mapas(26, 452, 4, .55) + .002 * mapas(140, 453, 2)
    z = pisadas(z, r, 15, .130, .055, .012); z = pisadas(z, r, 6, .095, .090, .012, True); chico, medio = z - desenfocar(z, 5), z - desenfocar(z, 22)
    c = mezclar(color("#a8895b"), color("#cdb182"), normalizar(mapas(6, 454, 5, .55))[..., None])
    c = mezclar(c, color("#7d6342"), (suave(.002, -.022, medio) * .55)[..., None])
    c = c * (1 + 14. * np.clip(chico, -.020, .016) + .05 * azar(455).normal(size=(N, N)))[..., None]
    p = [piso(z, np.clip(c, .01, 1), LADO, 1024 if res > 512 else 512)]
    p += pedregullo(r, z, ((2600, .005, .011), (520, .011, .024), (60, .022, .042)), ("#9c8258", "#b89c6c", "#85704d", "#c5ac7e"), mapas(5, 456), .0)
    x, y, i = enmosaicar(r, 900, LADO, .25); s = campo(mapas(5, 457, 3), x, y) > .06; x, y, i = x[s], y[s], i[s]
    c1 = np.array([color(h) for h in ("#c3a96c", "#a28b52", "#8a7443")])[r.integers(0, 3, 900)[i]] * r.uniform(.7, 1.0, 900)[i][:, None]
    p.append(briznas(r, x, y, campo(z, x, y) + .003, .09 * r.lognormal(0, .35, 900)[i], .008 * r.uniform(.6, 1.3, 900)[i], r.uniform(0, 6.28, 900)[i], np.full(len(x), .985), c1 * .8, c1))
    return p, dict(alcance=.09, oscuro=.62, plano=1.)


def arena(r, res):
    """La orilla: arena clara con las ondas del viento, conchilla y piedra chica."""
    I, J = np.meshgrid(np.arange(N), np.arange(N)); dx, dy = mapas(4, 471) * 80, mapas(4, 472) * 80
    f = ((I + dx) * 7 + (J + dy) * 21) / N; onda = np.abs((f % 1) * 2 - 1) ** 1.6 * suave(-.35, .25, mapas(4, 473, 3))
    z = .045 * mapas(4, 474, 3) + .013 * onda + .0018 * mapas(150, 475, 2)
    c = mezclar(color("#b39a69"), color("#d8c393"), normalizar(mapas(5, 476, 5, .55))[..., None])
    c = mezclar(c, color("#8f7a52"), ((1 - onda) ** 3 * .30)[..., None]) * (1 + .06 * azar(477).normal(size=(N, N)))[..., None]
    p = [piso(z, np.clip(c, 0, 1), LADO, 1024 if res > 512 else 512)]
    p += pedregullo(r, z, ((1700, .005, .012), (300, .012, .028)), ("#cbb78c", "#a08c66", "#e2d6b8", "#8b7a5a"), mapas(4, 478), .12)
    return p, dict(alcance=.10, oscuro=.60, plano=1.)


def barranca(res):
    """La cara del risco: tierra y arenisca que el agua fue comiendo de arriba para abajo. Canaletas paradas, bancos de color acostados y, en lo hondo de cada
    canaleta, casi negro: es la raya del dibujo original. La v es la vertical."""
    I, J = np.meshgrid(np.arange(N), np.arange(N)); dx, dy = mapas(5, 491, 5, .6) * 80, mapas(4, 492) * 40; T = lambda v, k=1.: muestrear(v, I + dx * k, J + dy * k)
    ancha = np.abs(T(mapas((8, 2), 493, 3, .55))); fina = np.abs(T(mapas((22, 6), 494, 3, .6), .7)); bancos = T(mapas((1, 11), 495, 4, .6), .35); grano = mapas(56, 496, 4, .7)
    canal = .62 * suave(.0, .55, ancha) + .38 * suave(.0, .5, fina)              # 0 en el fondo de la canaleta
    repisa = suave(.02, .20, T(mapas((2, 8), 497, 3), .5))
    canal = np.clip(canal + .30 * (repisa - .4) * suave(-.2, .3, mapas(4, 500, 3)), 0, 1)       # un banco más duro corta la canaleta
    z = normalizar(desenfocar(.48 * canal + .24 * bancos + .22 * repisa + .10 * grano, .8)); medio, chico = z - desenfocar(z, 24), z - desenfocar(z, 4)
    k = mezclar(color("#7a5630"), color("#c0955a"), normalizar(bancos)[..., None])
    k = mezclar(k, color("#9c5c2e"), (suave(.05, .55, T(mapas((2, 7), 498, 4), .5)) * .55)[..., None])            # vetas de óxido
    k = mezclar(k, color("#d9bd87"), (suave(.25, .55, T(mapas((1, 15), 499, 3), .3)) * .45)[..., None])            # bancos claros
    k = mezclar(k, color("#2e2013"), (suave(.42, .04, canal) * .80)[..., None])
    ao = np.clip(.42 + .62 * canal + 2.0 * np.minimum(chico, 0), .22, 1)
    k = k * (np.clip(1 + 1.3 * chico + .6 * medio, .6, 1.35) * mezclar(.45, 1, ao) * (1 + .10 * grano))[..., None]
    p = N // res
    return np.clip(k, 0, 1)[::p, ::p], normal_de(z, 30)[::p, ::p], z[::p, ::p], ao[::p, ::p]


if __name__ == "__main__":
    nombre, res = pedidos()
    limpiar(); r = azar(2000 + sum(map(ord, nombre)))
    cocinar("arido_" + nombre, {"estepa": lambda: estepa(r, res), "cuarteada": lambda: cuarteada(r, res), "polvo": lambda: polvo(r, res), "arena": lambda: arena(r, res),
                                "roca": lambda: roca(res, ("#97774c", "#c4a26c", "#a5673a", "#7c6a4c", "#d9c396")), "risco": lambda: barranca(res)}[nombre](), res, nombre in ("estepa", "cuarteada"))
