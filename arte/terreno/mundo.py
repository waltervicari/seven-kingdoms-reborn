# El mundo de la propuesta: alturas, máscaras y lugar de cada árbol, piedra y mata (etapa 2, G-07).
# En esa escena es la única fuente de alturas: el terreno, el pasto, el agua y todo lo apoyado leen lo que sale de acá.
# Es la receta de UN mundo dibujado a mano, no el generador del juego: el de las partidas es Relieve
# (frente3d/puente/src/relieve.cpp), que partió de estas cuentas. Lo nuevo va allá; esto se toca sólo para cambiar la propuesta.
# Salidas en frente3d/arte/terreno/: mundo_alturas.exr (altura, normal x, normal z, luz ambiente),
# mundo_mascaras.png (tierra, pasto claro, piedra, playa), mundo_zonas.png (meseta, pasto y cuánto creció, hojarasca, barro o mar abierto),
# acantilado.glb (la pared de roca de estas mesetas, por sectores),
# mundo_objetos.bin (8 números por objeto: tipo, x, y, z, giro, escala, tono, azar) y mundo.json (lugares con nombre).
# 7k-moderno, GPL-3.0-or-later
import json
import numpy as np
from comun import *
from glb import guardar_glb
import acantilado

LADO, POR_CELDA = 96, 8            # celdas por lado (40 x 40 jugables en el centro) y muestras por celda
N = LADO * POR_CELDA
MITAD = LADO / 2
AGUA = -0.35
MESETA = 1.2

# x0, x1, z0, z1 en celdas enteras: la parte de arriba de cada meseta. El acantilado ocupa la celda de al lado.
MESETAS = [(-11, 4, -16, -7), (-14, -5, -14, -9), (1, 8, -17, -10), (-19, -13, 9, 14), (-17, -12, 7, 12)]
# centro de la celda de rampa y hacia dónde baja
RAMPAS = [((-1.5, -6.5), (0, 1)), ((-11.5, 9.5), (1, 0))]
PUEBLO = (-6.5, 1.5, 4)            # centro y lado de la huella
FUERTE = (5.5, -1.5, 3)
PASTOREO, VARADO = (2.2, -.9), (7.25, 3.55, -47)      # el rebaño; el bote en la arena y su rumbo en grados (vida.gd lo lee de mundo.json)
HOYO = .020                        # cuánto se hunde la arena debajo del bote; vida.gd lo descuenta al apoyarlo
CAMINOS = [  # puntos y ancho
    ([(-6.5, 4.0), (-4.2, 4.5), (-1.6, 3.7), (1.2, 2.5), (3.4, 1.9), (5.3, 1.0), (5.5, 0.2)], .50),
    ([(-1.1, 3.4), (-1.7, 1.6), (-1.0, -.8), (-1.5, -3.2), (-1.5, -6.5), (-1.5, -8.2), (-.4, -10), (2.6, -11.6)], .40),
    ([(-6.5, 4.0), (-8.6, 4.6), (-10.4, 6.6), (-10.2, 9.4), (-11.5, 9.5), (-13.2, 9.6)], .36),
    ([(-8.6, 4.6), (-12, 3.4), (-16, 4.2), (-22, 2.4), (-30, 3), (-48, -2)], .44),
    ([(3.4, 1.9), (5.6, 2.6), (7.6, 3.1)], .40),
]
COSTA = [(60, -15), (40, -16), (27, -11), (18, -7.5), (13.2, -3.2), (11.0, .4), (9.2, 3.0), (6.4, 5.3), (3.6, 7.2),
         (1.6, 10.4), (.8, 14.5), (-2.5, 19), (-4, 27), (-2, 38), (-6, 60)]

ej = (np.arange(N) + .5) / POR_CELDA - MITAD
X, Z = np.meshgrid(ej, ej)


def curva(p, paso=10):
    p = np.array(p, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    s = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        t = np.linspace(0, 1, paso, endpoint=False)[:, None]
        s.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(s + [p[-2:-1]])


def distancia(c):
    """Distancia a una curva y de qué lado está (positivo a la izquierda de su avance en x,z)."""
    d, lado = np.full((N, N), 1e9), np.zeros((N, N))
    for (ax, az), (bx, bz) in zip(c, c[1:]):
        ux, uz = bx - ax, bz - az
        t = np.clip(((X - ax) * ux + (Z - az) * uz) / (ux * ux + uz * uz), 0, 1)
        e = np.hypot(X - ax - t * ux, Z - az - t * uz)
        m = e < d
        d = np.where(m, e, d)
        lado = np.where(m, np.sign(ux * (Z - az) - uz * (X - ax)), lado)
    return d, lado


def caja(x0, x1, z0, z1, r):
    """Distancia con signo a un rectángulo de esquinas redondeadas (negativa adentro)."""
    qx = np.abs(X - (x0 + x1) / 2) - (x1 - x0) / 2 + r
    qz = np.abs(Z - (z0 + z1) / 2) - (z1 - z0) / 2 + r
    return np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - r


def r_(ciclos, semilla, octavas=4, caida=.5):
    return ruido(N, ciclos, semilla, octavas, caida)


def retorcer(v, celdas, ciclos, semilla):
    """Corre un mapa con otro ruido: le saca los bordes rectos y las esquinas de la grilla."""
    j, i = np.meshgrid(np.arange(N) + 0., np.arange(N) + 0.); f = celdas * POR_CELDA
    return muestrear(v, j + f * r_(ciclos, semilla, 3), i + f * r_(ciclos, semilla + 1, 3))


# ---------- relieve general
centro = np.maximum(np.abs(X), np.abs(Z))
lejos = suave(19, 44, np.hypot(X, Z * 1.05))
base = .16 * r_(6, 11, 3) + .05 * r_(24, 12, 3)
lomas = lejos * (2.2 + 3.6 * r_(5, 13, 4)) * suave(20, 34, centro)
base = base + np.maximum(lomas, -.05)

# ---------- mar
dc, lc = distancia(curva(COSTA))
mar = -dc * lc + .45 * r_(12, 21, 4) * suave(0, 3, np.abs(dc) + .8)   # positivo mar adentro
playa_ancho = 1.5 + .6 * r_(10, 22, 2)
tierra_firme = suave(playa_ancho + .5, 0, mar + playa_ancho)            # 1 en la orilla, 0 tierra adentro
base *= suave(-.5, -7, mar) * .9 + .1
bajada = np.where(mar < 0, mezclar(AGUA, 0, suave(0, 1.25, -mar / playa_ancho)),
                  AGUA - .16 * mar - .9 * suave(.8, 7, mar) + .10 * r_(20, 23, 3) * suave(.3, 2, mar))
altura = np.maximum(base * (mar < 0) + bajada, -3)

# ---------- mesetas
d = np.min([caja(*m, .8) for m in MESETAS], axis=0)
borde_bosque = d + .24 * r_(22, 31, 3) + .07 * r_(100, 32, 2)      # el que usa el reparto de árboles, que no se toca
arriba = MESETA + .35 * base + .05 * r_(16, 33, 3)
llano = np.maximum(altura, 0)


def paso_rampa(x, z, margen=0.):
    """Celda de una rampa y lo que hace falta a cada punta: ahí no entra piedra."""
    v = np.zeros(np.shape(x), bool)
    for (rx, rz), (ux, uz) in RAMPAS:
        s, t = (x - rx) * ux + (z - rz) * uz + .5, np.abs((x - rx) * uz - (z - rz) * ux)
        v |= (t < .50 + margen) & (s > -1.2) & (s < 1.7)
    return v


def talud(x, z):
    """1 donde el costado de una rampa es de tierra y no de roca."""
    v = np.zeros(np.shape(x))
    for (rx, rz), (ux, uz) in RAMPAS:
        s, t = (x - rx) * ux + (z - rz) * uz + .5, np.abs((x - rx) * uz - (z - rz) * ux)
        v = np.maximum(v, suave(1.15, .95, t) * suave(.36, .16, s) * suave(-1.6, -1.2, s))
    return v


# la línea del borde serpentea dentro de la celda de acantilado (entre 0,05 y 0,6 celdas afuera de la meseta) y
# muerde una muesca en cada rampa. linde = 0 en la línea, negativo arriba
r2 = .8 * d + .2 * desenfocar(d, 4)                                  # esquinas menos en escuadra
linde = r2 + np.clip(.62 * r_(24, 31, 2) + .16 * r_(70, 32, 2), -.26, .30) - .33
linde = np.where(linde < -.9, np.minimum(linde, d), linde)
sin_muesca = linde.copy()
for (rx, rz), (ux, uz) in RAMPAS:
    s, t = (X - rx) * ux + (Z - rz) * uz + .5, np.abs((X - rx) * uz - (Z - rz) * ux)
    cerca = suave(2.6, 1.2, t) * suave(2.4, 1.4, np.abs(s))
    linde = mezclar(linde, r2 - .30, cerca * .6)                                 # derecho a los costados de la boca
    linde = np.maximum(linde, np.minimum(.72 - t + .05 * r_(60, 36, 2), (s + .75) * .8))
pared = 1 - suave(-.01, .13, linde)          # a pique, y siempre por detrás de la roca
# el borde no es una regla: en algunos tramos la roca cedió y el suelo baja un poco antes de caer
cedido = .50 * suave(-.05, .50, r_(26, 37, 2)) * suave(-1.0, -.05, linde)
for (rx, rz), _ in RAMPAS: cedido *= suave(1.3, 2.6, np.hypot(X - rx, Z - rz))
sube = mezclar(altura, np.maximum(arriba - cedido, altura), pared)
sube += .15 * suave(1.35, .55, linde) * suave(.18, .40, linde) * (.55 + .75 * r_(26, 34, 3))      # derrubio al pie
rampa, labios = np.zeros((N, N)), np.zeros((N, N))
for (rx, rz), (ux, uz) in RAMPAS:
    s = (X - rx) * ux + (Z - rz) * uz + .5         # 0 en el borde de arriba, 1 al terminar la celda
    t = np.abs((X - rx) * uz - (Z - rz) * ux)
    perfil = suave(2.15, -.75, s)
    perfil = perfil * .75 + .25 * np.clip((2.15 - s) / 2.9, 0, 1)
    plano = mezclar(altura, np.maximum(arriba, altura), perfil)
    afuera = suave(.45, .95, s)                     # pasado el borde, la tierra se derrama contra la roca: sin pozo al costado
    w = (1 - suave(mezclar(.60, .50, afuera), mezclar(.74, 1.50, afuera), t)) * suave(-1.2, -.5, s) * suave(2.6, 2.0, s)
    sube = mezclar(sube, plano, w)
    # los labios: la muesca de la roca es más ancha que el paso, y entre las dos quedaba una zanja. Ahí el suelo sale del
    # plano de la rampa y sube derecho hasta la meseta, detrás de la roca
    tope = mezclar(plano, np.maximum(arriba, altura), 1 - suave(-.01, .13, sin_muesca))
    # arriba, donde el desnivel es chico, es un talud tendido de tierra; recién en la boca es una pared con roca
    tendido = suave(.40, .10, s)
    labio = mezclar(plano, tope, suave(mezclar(.59, .46, tendido), mezclar(.72, .92, tendido), t))
    cara = suave(.82, .74, t) * suave(.80, .45, s) * suave(-1.6, -1.2, s)
    sube = mezclar(sube, np.maximum(sube, labio), cara)
    sube = mezclar(sube, labio, tendido * suave(1.10, .95, t) * suave(-1.6, -1.2, s))
    labios = np.maximum(labios, suave(.40, .55, t) * suave(1.05, .85, t) * suave(-1.5, -1.0, s) * suave(1.2, .7, s))
    rampa = np.maximum(rampa, w)
altura_bosque = mezclar(altura, np.maximum(arriba, altura), 1 - suave(.20, .72, borde_bosque))
altura = sube
en_meseta = suave(.10, -.15, linde)
en_meseta_bosque = suave(.15, -.2, borde_bosque)
cerca_borde = suave(.75, .3, linde) * suave(-.30, -.10, linde) * (1 - suave(.3, .8, rampa))

# ---------- huellas planas
def huella(cx, cz, lado):
    return caja(cx - lado / 2, cx + lado / 2, cz - lado / 2, cz + lado / 2, .4)

dp, df = huella(*PUEBLO), huella(*FUERTE)
for (cx, cz, lado), dh in ((PUEBLO, dp), (FUERTE, df)):
    nivel = float(np.mean(altura[dh < 0]))
    altura = mezclar(altura, nivel, suave(2.3, .85, dh))      # plano hasta 0,85 fuera de la huella: ahí llega su suelo pisado

# ---------- caminos
camino, eje = np.zeros((N, N)), np.full((N, N), 9.)
for puntos, ancho in CAMINOS:
    dd, _ = distancia(curva(puntos))
    dd = dd + .13 * r_(60, 41, 3) + .16 * r_(20, 42, 2)
    camino = np.maximum(camino, 1 - suave(ancho * .40, ancho * 1.75, dd))
    eje = np.minimum(eje, dd / ancho)
camino *= suave(.1, -.35, mar)
liso = desenfocar(altura, 3)
fuera = suave(.85, 1.5, np.minimum(dp, df))        # dentro de las huellas no se hunde nada
altura = mezclar(altura, liso, camino * .8 * (1 - cerca_borde) * fuera)
huellas = np.exp(-((eje - .48) / .16) ** 2)       # dos surcos de carro
altura -= (.045 * camino + .028 * huellas * camino) * suave(.2, .6, 1 - cerca_borde) * fuera

# ---------- el bote en la playa: lo arrastraron desde el agua, y la quilla dejó su surco con la arena corrida a los lados
g = np.radians(VARADO[2]); a_lo_largo = (X - VARADO[0]) * np.cos(g) - (Z - VARADO[1]) * np.sin(g); al_lado = (X - VARADO[0]) * np.sin(g) + (Z - VARADO[1]) * np.cos(g)
arrastre = suave(-1.25, -.85, a_lo_largo) * suave(2.6, 1.5, a_lo_largo) * (1 + .5 * r_(40, 46, 2))
# el casco se acomodó: la arena debajo es un plano, no la curva de la playa
cama = np.exp(-((a_lo_largo / 1.20) ** 6 + (al_lado / .42) ** 4)); peso = np.exp(-((a_lo_largo / 1.0) ** 2 + (al_lado / .35) ** 2)) + 1e-9
base_ = np.stack([np.ones_like(X), a_lo_largo, al_lado], -1).reshape(-1, 3); v_ = peso.ravel() > .02
plano_bote = (base_ @ np.linalg.lstsq(base_[v_] * peso.ravel()[v_, None], altura.ravel()[v_] * peso.ravel()[v_], rcond=None)[0]).reshape(N, N)
altura = mezclar(altura, plano_bote, cama)
altura -= HOYO * np.exp(-((a_lo_largo / .98) ** 6 + (al_lado / .22) ** 2))             # y el casco hizo su hueco
altura += arrastre * (.026 * np.exp(-((np.abs(al_lado) - .43) / .11) ** 2) - .040 * np.exp(-(al_lado / .13) ** 2))

# ---------- máscaras
# alrededor de las casas la tierra pasa el suelo pisado que trae cada edificio y se deshace en lenguas y manchas:
# ese suelo son círculos, y sobre pasto se le veía el filo
def alrededor(dh, semilla):
    return suave(1.30, .15, retorcer(dh, .60, 34, semilla) + .62 * r_(40, semilla + 2, 5, .66))
pisado = np.maximum(alrededor(dp, 151), alrededor(df, 155))
tierra = np.maximum(camino, pisado * np.clip(.96 + .35 * r_(28, 53, 3) * suave(-.2, .6, np.minimum(dp, df)), 0, 1))
gastado = suave(.42, .62, ecualizar(r_(14, 54, 5))) * .5
tierra = np.clip(np.maximum(tierra, gastado * suave(2.6, .4, np.minimum(eje * .45, np.minimum(dp, df)))), 0, 1)
tierra = np.maximum(tierra, rampa * suave(.35, .75, rampa) * suave(2.6, 1.6, eje))      # la rampa entera es de tierra: se lee como paso
for (rx, rz), (ux, uz) in RAMPAS:                                       # el talud de los costados, de la misma tierra que el paso
    s, t = (X - rx) * ux + (Z - rz) * uz + .5, np.abs((X - rx) * uz - (Z - rz) * ux) + .10 * r_(44, 79, 3)
    tierra = np.maximum(tierra, suave(1.02, .78, t) * suave(.62, .40, s) * suave(-1.5, -.8, s))
claro = .5 + .85 * r_(7, 55, 4) + .25 * r_(30, 56, 3)
claro = np.clip(.5 + (claro - .5) * .75 + .34 * en_meseta + .22 * suave(4, 0, -mar) - .15 * lejos, 0, 1)
claro = np.clip(claro + .35 * suave(1.5, .1, np.minimum((eje - 1) * .45, np.minimum(dp, df))), 0, 1)       # al borde de lo pisado, el pasto se seca
gy, gx = np.gradient(altura, 1 / POR_CELDA)
pendiente = np.hypot(gx, gz := gy)
# piedra a la vista: donde cae a pique y en el derrubio del pie. Arriba no: al lado de la tierra oscura se leía como una tira blanca
manchas = ecualizar(r_(40, 57, 4))
roca = np.clip(suave(.75, 1.5, pendiente) * (1 - rampa) * suave(9, 6, altura) * suave(.0, .10, linde) + (1 - suave(.05, .4, rampa)) * (
    suave(.42, .78, manchas) * suave(1.05, .40, linde) * suave(.0, .2, linde) * .55), 0, 1)
roca_pintada = roca * (1 - .65 * suave(.18, .34, linde))          # al pie va escombro de verdad (lascas): la laja pintada se veía estirada
playa = suave(-playa_ancho * 1.15, -playa_ancho * .40, retorcer(mar, .35, 40, 158) + .45 * r_(52, 58, 4, .62))
tierra *= 1 - playa

# el suelo de arriba: 0 llano; hasta .3 cambia de tinte; de ahí a 1, cuánta tierra oscura queda sin pasto
ralo = ecualizar(retorcer(r_(30, 66, 5, .74) + .4 * r_(9, 67, 2), 1.1, 30, 160))
ralo = np.clip(ralo + .30 * r_(84, 77, 4, .66) + .10 * r_(210, 78, 2), 0, 1)       # el borde se deshace en flecos e islas
gastada = suave(-.85, -.30, linde + .22 * r_(44, 68, 3))              # la franja de media celda del borde, pelada
suelo_alto = np.maximum(suave(.12, -.10, linde), .9 * labios * suave(.9, .3, rampa) * suave(.4, .0, sin_muesca)) * (.36 + .64 * np.maximum(suave(.25, .75, ralo), gastada))

# ---------- objetos
TIPOS = ["roble", "abedul", "abeto", "arbusto", "cuelga", "piedra", "canto", "helecho", "flor", "junco", "tronco", "mata", "lasca"]
objetos = []
az = azar(2026)


def en(mapa, x, z):
    i = np.clip(((z + MITAD) * POR_CELDA).astype(int), 0, N - 1)
    j = np.clip(((x + MITAD) * POR_CELDA).astype(int), 0, N - 1)
    return mapa[i, j]


def altura_en(x, z):
    return muestrear(altura, (x + MITAD) * POR_CELDA - .5, (z + MITAD) * POR_CELDA - .5)


def altura_pisada(x, z):
    """Para lo que apoya de lleno en el suelo: la malla del terreno tiene un vértice cada cuarto de celda, así que en un
    surco o una arruga lo que se dibuja no es el mapa. Devuelve lo más bajo de los dos, y nada queda en el aire."""
    i, j = np.floor(x * 4) / 4, np.floor(z * 4) / 4; f, g = x * 4 - i * 4, z * 4 - j * 4
    malla = mezclar(mezclar(altura_en(i, j), altura_en(i + .25, j), f), mezclar(altura_en(i, j + .25), altura_en(i + .25, j + .25), f), g)
    return np.minimum(altura_en(x, z), malla)


def sembrar(tipo, intentos, distancia_min, probabilidad, escala, region=MITAD - 1, hundir=0., evitar=(), chicos=1., az=None):
    """Reparto al azar con distancia mínima (que puede variar con la escala). Los árboles comparten un solo generador;
    lo demás lleva el suyo, así agregar una piedra no cambia de lugar el bosque."""
    az = az or azar(7000 + len(objetos) * 0 + sum(map(ord, tipo)) + intentos)
    x, z = az.uniform(-region, region, intentos), az.uniform(-region, region, intentos)
    ok = az.random(intentos) < en(probabilidad, x, z)
    x, z = x[ok], z[ok]
    esc = escala[0] + (escala[1] - escala[0]) * az.random(len(x)) ** chicos      # chicos > 1: abundan los de menor tamaño
    puestos, grilla = [], {}
    paso = max(distancia_min * escala[1], .05)
    for a, b, e in zip(x, z, esc):
        k = (int(a // paso), int(b // paso))
        r = distancia_min * e
        if any((a - c) ** 2 + (b - g) ** 2 < (r + s) ** 2 / 4 for i in (-1, 0, 1) for j in (-1, 0, 1)
               for c, g, s in grilla.get((k[0] + i, k[1] + j), ())):
            continue
        if any((a - c) ** 2 + (b - g) ** 2 < (r / 2 + s) ** 2 for c, g, s in evitar):
            continue
        grilla.setdefault(k, []).append((a, b, r))
        puestos.append((a, b, e))
    if not puestos:
        return []
    p = np.array(puestos)
    y = (altura_pisada if tipo in ("canto", "piedra", "lasca") else altura_en)(p[:, 0], p[:, 1]) - hundir * p[:, 2]
    t = TIPOS.index(tipo)
    for (a, b, e), h in zip(p, y):
        objetos.append((t, a, h, b, az.uniform(0, 2 * np.pi), e, az.random(), az.random()))
    return [(a, b) for a, b, _ in puestos]


libre = (suave(.9, 1.5, np.minimum(dp, df)) * suave(1.5, 2.1, eje) * suave(-1.2, -1.9, mar / np.maximum(playa_ancho, .6) * 1.2)
         * (1 - suave(.0, .1, rampa)) * (1 - suave(-1.5, -.8, borde_bosque) * suave(1.5, 1.05, borde_bosque)))
# la jugabilidad manda: delante de un acantilado (hacia la cámara) y frente a las rampas casi no hay árboles que lo tapen
alta = (borde_bosque < .7).astype(float)
delante = np.max([np.roll(alta, int(k * POR_CELDA), 0) for k in np.arange(0, 3.4, .4)], axis=0) * (borde_bosque > .7)
frente = np.max([suave(3.4, 2.2, np.hypot(X - rx - ux * 1.6, Z - rz - uz * 1.6)) for (rx, rz), (ux, uz) in RAMPAS], axis=0)
# tampoco delante ni pegados a las construcciones: el dueño y el tipo se tienen que ver
obra = np.max([suave(2.7, 1.7, np.minimum(dh, np.roll(dh, int(1.2 * POR_CELDA), 0))) for dh in (dp, df)], axis=0)
despejado = desenfocar(np.maximum.reduce([delante, frente, obra]), 2)
libre_arbol = libre * (1 - .95 * np.clip(despejado, 0, 1))
bosque = ecualizar(r_(6, 61, 3))
bosque = suave(.52, .66, bosque + .22 * suave(9, 15, np.hypot(X + .5, Z + .5)) + .18 * lejos - .35 * suave(8, 5.5, np.hypot(X - .5, Z - .5)))
fondo = suave(-10.8, -12.2, Z) * (d < 0)                 # el fondo de la meseta grande, arbolado
bosque = np.maximum(bosque * (1 - .9 * en_meseta_bosque), fondo * .9)
especie = r_(5, 62, 3)
es_abeto = suave(.05, .3, especie + .25 * suave(1, 3, altura_bosque))
es_abedul = suave(-.12, -.32, especie)
es_roble = 1 - np.maximum(es_abeto, es_abedul)
suelto = .012 * libre * (1 - bosque)
copas = []
for tipo, mapa, dist, escala in (("roble", es_roble, 1.45, (.85, 1.25)), ("abeto", es_abeto, 1.05, (.75, 1.35)), ("abedul", es_abedul, 1.0, (.8, 1.2))):
    n = sembrar(tipo, 26000, dist, np.clip(libre_arbol * (bosque + suelto) * (.10 + .90 * mapa), 0, 1), escala, hundir=.03, evitar=[(a, b, .5) for a, b in copas], az=az)
    copas += n
# el escalón se tiene que ver desde los cuatro lados: nada de árboles pegados a él, ni arriba ni abajo
franja_libre = suave(-1.0, -.7, linde) * suave(2.0, 1.6, linde)
objetos = [o for o in objetos if en(franja_libre, np.array([o[1]]), np.array([o[3]]))[0] < .5]
copas = [(o[1], o[3]) for o in objetos]
sombra_arbol = np.zeros((N, N))
for a, b in copas:
    i, j = int((b + MITAD) * POR_CELDA), int((a + MITAD) * POR_CELDA)
    if 0 <= i < N and 0 <= j < N:
        sombra_arbol[i, j] += 1
sombra_arbol = np.clip(desenfocar(sombra_arbol, 5.5) * 2 * np.pi * 5.5 ** 2, 0, 1.4) / 1.4
orla = np.clip(sombra_arbol * 4, 0, 1) * (1 - suave(.45, .8, sombra_arbol))
obra_ovejas = suave(3.3, 2.6, np.hypot(X - PASTOREO[0], Z - PASTOREO[1]))         # en el prado de las ovejas no hay piedras
nada = (1 - suave(.0, .1, rampa)) * (np.minimum(dp, df) > .3)
al_pie = suave(.45, .62, linde) * suave(1.7, .9, linde) * nada * (1 - frente)      # la franja de abajo del acantilado
grupos = suave(.45, .75, ecualizar(r_(24, 65, 3)))
sembrar("arbusto", 9000, .55, libre * (1 - .8 * obra) * (1 - obra_ovejas) * np.clip(orla * .5 + .02, 0, 1), (.6, 1.25), hundir=.03, evitar=[(a, b, .2) for a, b in copas])
sembrar("arbusto", 9001, .42, np.clip(al_pie * grupos * .55, 0, 1) * (eje > 1.6), (.42, .80), hundir=.04, region=30)
sembrar("arbusto", 9002, .60, np.clip(suave(-.75, -.45, linde) * suave(-.12, -.25, linde) * nada * grupos * .22, 0, 1), (.35, .60), hundir=.04, region=30)
sembrar("helecho", 26000, .28, libre * suave(.28, .70, sombra_arbol) * .8 * (np.abs(X) < 26) * (np.abs(Z) < 26), (.7, 1.3), hundir=.01)
sembrar("helecho", 26001, .24, np.clip(al_pie * (1.1 - grupos) * .55, 0, 1), (.6, 1.1), hundir=.01, region=28)
sembrar("piedra", 7000, .7, (1 - frente) * (1 - obra_ovejas) * np.clip(suave(1.5, .9, linde) * suave(.42, .60, linde) * .34 + .008 + .10 * roca * (linde > .4), 0, 1) * (rampa < .02) * (eje > 1.5) * (np.minimum(dp, df) > .6) * (linde > .45) * (mar < 1.6),
        (.30, 1.15), hundir=.09, region=30, chicos=1.8)
sembrar("canto", 40000, .13, np.clip(.55 * suave(1.4, .6, linde) * suave(.36, .5, linde) + .30 * suave(-.5, -.1, linde) * suave(.05, -.05, linde) + .16 * playa * suave(.9, -.4, mar) + .05 * tierra * suave(.2, 1.1, eje) + .008, 0, 1) * (np.minimum(dp, df) > .3),
        (.30, 1.25), hundir=.030, region=26, chicos=3.)          # el alto de la malla es .13: queda medio enterrado
# escombro: astillas amontonadas contra el pie, más chicas cuanto más lejos rodaron
montones = suave(.38, .72, ecualizar(r_(26, 76, 3)))
sembrar("lasca", 60000, .13, np.clip(suave(.40, .52, linde) * suave(1.25, .60, linde) * nada * (1 - frente) * montones * .85, 0, 1), (.35, 1.35), hundir=.012, region=30, chicos=1.7)
pradera = suave(.62, .8, ecualizar(r_(18, 63, 4))) * (1 - .85 * en_meseta)
troncos = sembrar("tronco", 500, 1.5, libre * orla * .25, (.8, 1.2), region=24, hundir=.02)
sembrar("flor", 30000, .16, libre * pradera * (1 - sombra_arbol) * .5, (.7, 1.3), region=26, evitar=[(a, b, .7) for a, b in troncos])
# matas sueltas donde el pasto se termina: contra la tierra, contra la arena y al borde de los caminos
filo = np.maximum(suave(.10, .30, tierra) * suave(.80, .45, tierra), suave(.05, .25, playa) * suave(.95, .55, playa)) * (1 - en_meseta)
sembrar("mata", 60000, .15, filo * suave(.35, .75, ecualizar(r_(34, 69, 3))) * (roca < .3) * (np.minimum(dp, df) > .15) * (np.hypot(X - VARADO[0], Z - VARADO[1]) > 1.2) * .60, (.55, 1.15), region=30, hundir=.01)
sembrar("mata", 30000, .20, en_meseta * suave(-.15, -.35, linde) * (1 - tierra) * (rampa < .05) * .30, (.45, .95), region=30, hundir=.01)
sembrar("mata", 40000, .16, en_meseta * suave(.40, .60, suelo_alto) * suave(.95, .72, suelo_alto) * (linde < -.15) * (1 - tierra) * (rampa < .05) * .50, (.40, .85), region=30, hundir=.01)
sembrar("junco", 9000, .22, suave(.6, .85, ecualizar(r_(16, 64, 3))) * suave(-.55, -.15, mar) * suave(.75, .35, mar) * .8, (.7, 1.3), region=30, hundir=.03)

# ---------- acantilado: la malla de roca y, en su filo, las matas que cuelgan y tapan la unión
partes, nucleo, orilla = acantilado.construir(linde, altura, POR_CELDA, MITAD, paso_rampa, tapada=talud)
for o in orilla:                                    # la roca no sale de la celda de acantilado: arriba de la meseta y en el llano se construye
    v = np.abs(o["alto"]) > .3; a, p = [muestrear(d, (o[q + "x"][v] + MITAD) * POR_CELDA - .5, (o[q + "z"][v] + MITAD) * POR_CELDA - .5) for q in ("", "pie_")]
    print(f"  borde a {a.min():.2f}..{a.max():.2f} de la meseta; pie hasta {np.percentile(p, 99):.2f}; alto {o['alto'][v].min():.2f}..{o['alto'].max():.2f}")
guardar_glb(SALIDA / "acantilado.glb", {f"risco_{i}_{j}": {"roca": m} for (i, j), m in sorted(partes.items())} |
            {f"nucleo_{i}_{j}": {"sombra": m} for (i, j), m in sorted(nucleo.items())})
az = azar(71)
for o in orilla:
    n = int(o["largo"] / .095)
    tupido = np.interp(np.arange(n) / n, np.linspace(0, 1, 60), az.uniform(.25, 1.1, 60))
    for k in range(n):
        i = int((k + az.random()) / n * len(o["x"])) % len(o["x"])
        if o["alto"][i] < .25 or az.random() > tupido[k]: continue
        q = az.uniform(-.10, .05); g = o["giro"][i]
        x, z = o["x"][i] + q * np.sin(g), o["z"][i] + q * np.cos(g)
        y = float(altura_en(np.array([o["x"][i] - .16 * np.sin(g)]), np.array([o["z"][i] - .16 * np.cos(g)]))[0])
        objetos.append((TIPOS.index("cuelga"), x, y - .015, z, g + az.uniform(-.5, .5), az.uniform(.65, 1.2), az.random(), az.random()))

# lo que no va en su lugar se saca acá, después de repartir: así no cambia el azar de lo demás
def sobra(o):
    tipo, x, y, z, _, e = TIPOS[int(o[0])], *o[1:6]
    en_punto = lambda m: float(en(m, np.array([x]), np.array([z]))[0])
    if tipo in ("cuelga", "canto", "mata", "helecho", "arbusto"):              # los labios de las rampas, limpios
        for (rx, rz), (ux, uz) in RAMPAS:
            s, t = (x - rx) * ux + (z - rz) * uz + .5, abs((x - rx) * uz - (z - rz) * ux)
            if (.42 if tipo == "canto" else .30) < t < (1.05 if tipo == "cuelga" else .95) and -1.3 < s < (.62 if tipo == "cuelga" else .85): return True
    if tipo == "canto" and -.16 < en_punto(linde) < .30: return True            # ni un canto a caballo del filo del acantilado
    if tipo == "canto" and e < .42 and en_punto(linde) > 1.5 and en_punto(playa) < .2: return True      # los más chicos ya están pintados en el suelo
    if tipo == "canto" and e > .62 and (en_punto(rampa) > .15 or en_punto(eje) < 2.0): return True       # por donde se camina no quedan piedras grandes
    return tipo in ("piedra", "canto") and en_punto(mar) > (.10 if tipo == "piedra" else .45)           # hundidos se leían como la sombra de otra cosa
antes = len(objetos); objetos = [o for o in objetos if not sobra(o)]; print("sacados al final:", antes - len(objetos))

# ---------- luz ambiente a gran escala: hondonadas, pie del acantilado y suelo del bosque
hueco = desenfocar(altura, 5) - altura
oclusion = np.clip(1 - 1.5 * np.maximum(hueco, 0), .35, 1) * (1 - .45 * suave(0, .9, sombra_arbol))
oclusion *= 1 - .55 * suave(2.3, .55, linde) * suave(.05, .30, linde) * (1 - suave(.1, .6, rampa)) * (1 - labios)      # el pie del escalón, en penumbra por los cuatro lados
oclusion *= mezclar(.62, 1, suave(-.15, .55, np.minimum(dp, df)))            # al pie de las construcciones
oclusion = desenfocar(oclusion, .8)
oclusion *= 1 - .55 * np.exp(-((a_lo_largo / .95) ** 4 + (al_lado / .30) ** 2))            # debajo del bote varado
# al pie de cada piedra suelta, su mancha: el mapa de sombras del sol no llega a cosas tan chicas
for o in objetos:
    if TIPOS[int(o[0])] not in ("canto", "piedra") or o[5] < .40: continue
    radio = (.115 if TIPOS[int(o[0])] == "canto" else .36) * o[5] + .05
    j0, i0 = (o[1] + MITAD) * POR_CELDA - .5, (o[3] + MITAD) * POR_CELDA - .5; k = int(radio * POR_CELDA * 2) + 2
    i, j = np.mgrid[int(i0) - k:int(i0) + k + 1, int(j0) - k:int(j0) + k + 1]
    oclusion[i, j] *= 1 - .50 * np.exp(-(np.hypot(i - i0, j - j0) / POR_CELDA / radio) ** 4)

n = np.stack([-gx, np.ones_like(gx), -gz], -1)
n /= np.linalg.norm(n, axis=-1, keepdims=True)
guardar_exr(SALIDA / "mundo_alturas.exr", np.stack([altura, n[..., 0], n[..., 2], oclusion], -1))
guardar_png(SALIDA / "mundo_mascaras.png", np.stack([tierra, claro, roca_pintada, playa], -1))
pasto = np.clip((1 - suave(.0, .80, tierra)) ** 1.1 * (1 - suave(.25, .6, roca)) * (1 - suave(.08, .72, playa)) ** 1.3 * (1 - .55 * sombra_arbol), 0, 1)
pasto *= 1 - .92 * labios * suave(.25, .45, r_(40, 74, 3) * .5 + .5)          # los labios de la rampa, pisados
pasto *= (1 - suave(.45, .85, suelo_alto) * .86) * suave(.14, .0, linde * (linde < .4)) 
# los canales, como los escribe Relieve::hacer_mapas(): pasto hasta la mitad es cuánto hay, y más arriba cuánto creció; el último, barro en la tierra y mar abierto en el agua
crecido = suave(.55, .72, ecualizar(r_(9, 181, 4))) * suave(1.1, 3.2, np.minimum(dp, df)) * suave(1.4, 2.6, eje) * (1 - .35 * suave(.1, -.15, linde))
guardar_png(SALIDA / "mundo_zonas.png", np.stack([suelo_alto, pasto * (.5 + .5 * crecido), np.maximum(sombra_arbol, .75 * al_pie * suave(1.5, .7, linde)),
                                                  mezclar(np.maximum(.45 * huellas * camino, .08 * (1 - suave(.1, .5, rampa))) * suave(-.6, -1.2, mar), 1, suave(-1., -.4, mar))], -1))
np.array(objetos, np.float32).tofile(SALIDA / "mundo_objetos.bin")
cuenta = {t: sum(o[0] == i for o in objetos) for i, t in enumerate(TIPOS)}
(SALIDA / "mundo.json").write_text(json.dumps({
    "lado": LADO, "por_celda": POR_CELDA, "agua": AGUA, "tipos": TIPOS, "cuenta": cuenta,
    "pueblo": PUEBLO, "fuerte": FUERTE, "rampas": RAMPAS, "mesetas": MESETAS, "varado": [*VARADO, HOYO],
    "escalones": sorted({(int(i), int(j)) for i, j in np.argwhere(np.abs(linde) < .4) // (8 * POR_CELDA)})}, indent=1) + "\n")
print("alturas", altura.min().round(2), altura.max().round(2), cuenta)
