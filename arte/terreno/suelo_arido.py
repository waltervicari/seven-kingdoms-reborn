# Los suelos del terreno árido (juego de terreno 3), con las mismas capas y el mismo tamaño que los del normal (suelo.py), en el mismo orden: estepa
# rala, tierra cuarteada, polvo pisado, arena y arenisca. Y la barranca de arenisca, en bancos acostados, para los riscos.
# En los dibujos de 1998 (I_TERN3.RES, I_HILL3.RES) es una estepa parda y verdosa cerca del agua, cuarteada lejos de ella, con riscos de tierra oscura y rayada:
# de ésos quedan los bancos de color, acostados y al tono de los peñascos. Las rayas paradas, en 3D, parecían una piel de tigre.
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


def estratos(cuantos, semilla):
    """Bancos acostados, de grosor desparejo: para cada altura (0 a N), qué tan salido está el banco, qué color le toca, y cuánto falta para su junta."""
    r = azar(semilla); g = r.lognormal(0, .55, cuantos); g = np.maximum(g / g.sum(), .018); cortes = np.concatenate([[0], np.cumsum(g / g.sum())]) * N
    y = np.arange(N) + .5; i = np.searchsorted(cortes, y) - 1
    return r.random(cuantos)[i], r.random(cuantos)[i], np.minimum(y - cortes[i], cortes[i + 1] - y), (y - cortes[i]) / (cortes[i + 1] - cortes[i])


def barranca(res):
    """La cara del risco: arenisca en bancos acostados, gruesos y finos, unos más duros que asoman y otros más blandos que el viento comió, partida en lascas
    y en juntas cortas. Los tonos son los de los peñascos sueltos de al lado, con poco contraste: el claro y oscuro grande lo ponen el sol y el sombreador.
    La v es la vertical. Los bancos ondulan apenas, y todo cierra en mosaico."""
    I, J = np.meshgrid(np.arange(N), np.arange(N)); dx, dy = mapas(4, 491, 4) * 26, mapas((2, 3), 492, 4, .5) * 22; T = lambda v, k=1.: muestrear(v, I + dx * k, J + dy * k)
    g, jg = lascas(N, 5, 13, 495, dx, dy, 1.5); m, jm = lascas(N, 13, 34, 496, dx * .8, dy, 1.7)
    salto = (g - .5) * 34 + (m - .5) * 16 + mapas(20, 504, 4, .6) * 9                              # cada lasca corta los bancos a otra altura: el borde queda roto, y no una tabla
    de_fila = lambda v: muestrear(np.repeat(v[:, None], N, 1), I + dx, J + dy + salto)
    duro, tono, junta, alto = (de_fila(v) for v in estratos(15, 493)); duro2, tono2, junta2, _ = (de_fila(v) for v in estratos(52, 494))
    fina = T(mapas((3, 64), 497, 3, .6)); grano = mapas(64, 498, 4, .7)
    rota = suave(-.15, .40, mapas((5, 6), 499, 3))                                                # no en todos lados se partió
    raja = (1 - suave(0, 2.6, junta)) * suave(-.30, .25, mapas((6, 9), 500, 3))                     # la junta entre dos bancos se abre y se cierra
    parada = (1 - suave(0, .045, jg)) * rota                                                         # y las paradas, cortas: no cruzan más de un banco
    z = .34 * duro + .10 * duro2 + .24 * g * rota + .17 * m * rota + .08 * fina + .10 * grano - .16 * raja - .12 * parada + .07 * np.sin(np.pi * np.clip(alto, 0, 1))
    z = normalizar(desenfocar(z, .8)); medio, chico = z - desenfocar(z, 24), z - desenfocar(z, 4)
    k = mezclar(color("#755b3b"), color("#9f8156"), (.42 * tono + .18 * tono2 + .16 * g + .24 * normalizar(mapas(4, 501, 4)))[..., None])
    k = mezclar(k, color("#8c5930"), (suave(.70, .92, tono) * suave(-.35, .30, mapas((3, 5), 502, 4)) * .42)[..., None])         # algún banco con óxido
    k = mezclar(k, color("#b79c6d"), (suave(.80, .95, tono2) * .45)[..., None]); k = mezclar(k, color("#553f28"), (suave(.14, .04, tono2) * .40)[..., None])
    k = mezclar(k, color("#806a49"), (suave(.10, .60, mapas((9, 3), 503, 4)) * .22)[..., None])                                 # polvo que lavó la lluvia
    ao = np.clip(1 + 1.1 * np.minimum(medio, 0) + 2.2 * np.minimum(chico, 0) - .62 * np.clip(raja + .8 * parada, 0, 1), .24, 1)
    k = k * (np.clip(1 + 1.1 * chico + .45 * medio, .75, 1.22) * mezclar(.36, 1, ao) * (1 + .07 * grano + .04 * fina))[..., None]
    p = N // res
    return np.clip(k, 0, 1)[::p, ::p], normal_de(z, 26)[::p, ::p], z[::p, ::p], ao[::p, ::p]


if __name__ == "__main__":
    nombre, res = pedidos()
    limpiar(); r = azar(2000 + sum(map(ord, nombre)))
    cocinar("arido_" + nombre, {"estepa": lambda: estepa(r, res), "cuarteada": lambda: cuarteada(r, res), "polvo": lambda: polvo(r, res), "arena": lambda: arena(r, res),
                                "roca": lambda: roca(res, ("#97774c", "#c4a26c", "#a5673a", "#7c6a4c", "#d9c396")), "risco": lambda: barranca(res)}[nombre](), res, nombre in ("estepa", "cuarteada"))
