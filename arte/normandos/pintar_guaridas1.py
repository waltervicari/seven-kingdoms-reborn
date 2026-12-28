"""Los materiales de siete guaridas: hueso, barro alisado a dedo, cuero crudo, nieve, brasa y acero blanco. Están en los lugares del atlas que la fábrica y la fábrica de guerra no
usaron (atlas_comunes.py). Todas empalman consigo mismas. GPL-3.0-or-later. Parte de 7k-moderno.
"""
import numpy as np

from lienzo import G, cuadricula, f32, material, mez, n01, rampa, rgb, ruido, suave, tam
from pintar_piedra import facetas


@material(1270)
def hueso(L):
    """Un hueso que estuvo años al aire: liso donde lo lavó la lluvia, poroso a manchones, con rajas finas como pelos y el color de lo que chorreó."""
    h, w = tam("hueso")
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.5), ruido(h, w, 2.0)
    fibra = ruido(h, w, 1.1, ax=.35, ay=2.2)                                                  # la veta del hueso, apenas
    poros = suave(1.35, 2.3, ruido(h, w, .55)) * suave(.1, 1.5, ruido(h, w, 1.8))
    fina = suave(.032, .008, np.abs(ruido(h, w, 2.25, corte=.007) + .035 * medio)) * suave(.0, .8, ruido(h, w, 1.9))
    honda = suave(.050, .012, np.abs(ruido(h, w, 2.35, corte=.004) + .05 * medio + .012 * fino)) * suave(.35, 1.0, ruido(h, w, 1.9))
    alt = 1.6 * gde + .9 * medio + .22 * fibra + .16 * fino - 1.7 * poros - 1.8 * fina - 4.0 * honda
    c = rampa(.60 + .10 * gde + .09 * medio + .05 * fibra + .03 * fino, [(134, 130, 116), (168, 164, 150), (196, 193, 181), (218, 216, 206), (236, 235, 228)])
    c = mez(c, c * rgb(226, 190, 136) * 1.05, suave(.35, 2.2, ruido(h, w, 1.7) + .2 * fibra) * .50)
    c = mez(c, c * rgb(170, 176, 140), suave(1.0, 2.0, ruido(h, w, 1.5)) * .45)
    c = mez(c, rgb(84, 74, 58), np.clip(.50 * poros + .50 * fina + .90 * honda, 0, 1))
    L.poner("hueso", c, alt, .58 + .10 * n01(medio) + .25 * poros, fuerza=.75, ao=.9, radio=5, filo=.10, mugre=.35)


@material(1271)
def dedos(L):
    """Barro con paja, puesto y alisado con la mano: surcos de a cuatro dedos que corren, se doblan y se tapan unos a otros."""
    h, w = tam("dedos")
    Y, X = cuadricula(h, w)
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.4), ruido(h, w, 1.9)
    alt = np.full((h, w), -9, f32)
    quien = np.zeros((h, w), f32)
    for i in range(150):                                                                     # cada pasada de la mano tapa lo de abajo
        cx, cy, a = G.uniform(0, w), G.uniform(0, h), G.normal(0, .30)
        la, lb = G.uniform(34, 66), G.uniform(11, 19)
        dx = (X - cx + w / 2) % w - w / 2
        dy = (Y - cy + h / 2) % h - h / 2
        u, v = dx * np.cos(a) + dy * np.sin(a), dy * np.cos(a) - dx * np.sin(a)
        v = v + .006 * u * u * G.normal(0, .55)
        d = (u / la) ** 2 + (v / lb) ** 2
        z = i * .012 + 2.6 * np.sqrt(np.clip(1 - d, 0, 1)) + .85 * np.cos(v * 2 * np.pi / 6.6) + 1.3 * suave(-la, la, u)
        va = (d < 1) & (z > alt)
        alt, quien = np.where(va, z, alt), np.where(va, G.uniform(-1, 1), quien)
    alt = np.where(alt < -5, 0, alt)
    raja = suave(.045, .0, np.abs(ruido(h, w, 1.45, corte=.010))) * suave(.1, 1.1, ruido(h, w, 1.7))
    alt = alt + .7 * medio + .35 * fino - 3.0 * raja
    c = rampa(.50 + .065 * quien + .10 * medio + .06 * fino + .07 * gde + .045 * (alt - alt.mean()), [(96, 78, 60), (134, 112, 88), (166, 143, 114), (192, 170, 140), (214, 196, 168)])
    paja = suave(1.7, 2.3, ruido(h, w, .75, ax=.22, ay=3.0) + .2 * medio)
    c = mez(c, rgb(214, 190, 128), paja * .70)
    c = mez(c, rgb(64, 50, 38), raja * .75)
    L.poner("dedos", c, alt + .8 * paja, .90, fuerza=.62, ao=.95, radio=5, filo=.16, mugre=.40)


@material(1272)
def pellejo(L):
    """Cuero crudo, grueso y sobado: grano menudo, arrugas que se cruzan, calvas gastadas y claras, y mechones de pelo que nadie terminó de sacar."""
    h, w = tam("pellejo")
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.5), ruido(h, w, 2.0)
    grano = facetas(h, w, 8, .9, .10)
    pliegue = lambda ax, ay, ancho: suave(ancho, ancho * .15, np.abs(ruido(h, w, 2.15, ax=ax, ay=ay, corte=.009) + .06 * medio))
    arr = np.minimum(1, pliegue(.7, 1.5, .16) * suave(-.5, .9, ruido(h, w, 1.8)) + .8 * pliegue(1.6, .7, .12) * suave(-.2, 1.1, ruido(h, w, 1.8)) + .55 * pliegue(1.0, 1.0, .07))
    pelo = ruido(h, w, .7, ax=.25, ay=2.4)
    peludo = suave(.75, 1.5, ruido(h, w, 1.8) + .15 * pelo)
    alt = 2.2 * gde + 1.3 * medio + .28 * grano * (1 - peludo) + .15 * fino - 2.6 * arr + peludo * (.9 + 1.0 * pelo)
    calva = suave(.5, 1.6, .8 * medio + .7 * gde - .6 * arr)
    c = rampa(.46 + .11 * gde + .11 * medio + .03 * grano + .05 * fino, [(92, 66, 40), (132, 98, 60), (168, 130, 84), (198, 162, 112), (224, 194, 146)])
    c = mez(c, rgb(232, 210, 168), calva * .50)
    c = mez(c, rampa(n01(pelo), [(70, 48, 30), (150, 112, 70)]), peludo * .70)
    c = mez(c, rgb(56, 38, 24), np.clip(arr * .62 + .35 * suave(1.0, 2.0, -gde), 0, 1))
    L.poner("pellejo", c, alt, .66 + .12 * n01(-medio) + .15 * peludo, fuerza=.72, ao=.95, radio=6, filo=.16, mugre=.34)


@material(1273)
def nieve(L):
    """Nieve apretada por el viento: ondas bajas, grano de azúcar y sombra azul en lo hondo. Casi sin dibujo, que se repite mucho."""
    h, w = tam("nieve")
    fino, medio, gde = ruido(h, w, .55), ruido(h, w, 1.2), ruido(h, w, 1.7)
    alt = 1.1 * gde + .7 * medio + .45 * fino
    c = rampa(.72 + .045 * gde + .07 * medio + .06 * fino, [(150, 166, 194), (190, 202, 222), (222, 230, 242), (243, 246, 251), (255, 255, 255)])
    L.poner("nieve", c, alt, .62 - .18 * suave(1.2, 2.2, fino), fuerza=.55, ao=.45, radio=4)


@material(1274)
def brasa(L):
    """Carbones encendidos: cada uno con su costra negra y gris de ceniza, y entre ellos el rojo que pasa a amarillo."""
    h, w = tam("brasa")
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.3), ruido(h, w, 1.8)
    f = facetas(h, w, 17, .9, .30) + .35 * facetas(h, w, 7, .9, .35)
    f = (f - f.mean()) / f.std()
    fuego = suave(.55, -1.0, f + .25 * medio) * suave(-1.8, .6, gde + .4 * medio) + .35 * suave(.2, 1.6, medio + .5 * gde)
    c = rampa(np.clip(fuego, 0, 1), [(26, 12, 10), (112, 14, 4), (208, 44, 4), (252, 116, 14), (255, 206, 74)])
    c = mez(c, rampa(n01(fino), [(44, 32, 30), (120, 104, 96)]), suave(.6, 1.6, f) * .55)
    L.poner("brasa", c, 1.8 * f + .5 * medio + .3 * fino, .80, fuerza=.8, ao=.35, radio=4)


@material(1275)
def plata(L):
    """Acero blanco, bruñido a mano: rayas finas a lo largo, reflejos anchos y blandos, alguna picadura. Con poco metal: con mucho reflejaba el pasto y se volvía verde."""
    h, w = tam("plata")
    fino, medio, gde = ruido(h, w, .8), ruido(h, w, 1.5), ruido(h, w, 2.0, ax=.7, ay=1.4)
    raya = ruido(h, w, .8, ax=.08, ay=2.6)
    pica = suave(2.0, 2.7, ruido(h, w, .8))
    tajo = suave(.05, .0, np.abs(ruido(h, w, 1.9, ax=.25, ay=1.3, corte=.01))) * suave(.6, 1.5, ruido(h, w, 1.8))
    c = rampa(.62 + .13 * gde + .06 * medio + .05 * raya + .02 * fino, [(112, 118, 130), (158, 164, 175), (200, 205, 213), (232, 235, 240), (252, 253, 255)])
    c = mez(c, rgb(96, 92, 92), np.clip(.5 * pica + .35 * tajo, 0, 1))
    L.poner("plata", c, .5 * medio + .16 * raya - 1.0 * pica - .9 * tajo, .27 + .08 * n01(medio) + .3 * pica, metal=.30, fuerza=.5, ao=.5, radio=3)
