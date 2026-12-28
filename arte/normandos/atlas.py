"""Mapa del atlas de los edificios: qué material ocupa cada franja. Es uno solo, para lo normando y para lo que comparten todas las naciones.

Las franjas de 4096 de ancho se repiten en horizontal (U); las demás no. Lo usan los pintores (para pintar) y malla.py (para asignar
coordenadas). Acá viven también los dibujos que la textura y el modelo tienen que compartir para que el relieve pintado y el modelado
caigan en el mismo lugar: los cortes de las tablillas y el borde de cada capa de paja.
Una franja no se muda nunca: los modelos ya hechos la leen donde está. Las nuevas van en LIBRE, donde cada edificio común tiene sus dos lugares: las
anota en atlas_comunes.py y las pinta en pintar_comunes.py. Las del fuerte están en atlas_fuerte.py.
Una etnia suma además un atlas suyo, más chico (sumar(), arte/etnias/LEEME.md): sus franjas entran acá con las demás y se usan igual, y malla.py pone
las caras que las llevan en un segundo material.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
import functools
import math
import random

import atlas_comunes
import atlas_fuerte

ANCHO, ALTO = 4096, 3072
PX = 448  # pixeles de textura por celda del mapa: una piedra de muro mide unos 35, una tabla 22

# nombre: (x, y desde arriba, ancho, alto) en pixeles
REG = {
    "mampo":   (0, 0, 4096, 384),         # mampostería tosca de piedra chica: zócalos, chimeneas, pie de la torre
    "sillar":  (0, 384, 4096, 448),       # sillares chicos del torreón; periodo vertical = 1 celda exacta
    "paja":    (0, 832, 4096, 448),       # paja por capas: 5 capas de 0,2 celdas; v = 0 en la cumbrera
    "revoque": (0, 1280, 2048, 224),      # barro encalado sobre zarzo
    "tabla":   (2048, 1280, 2048, 220),   # 10 tablas de 22 px
    "tejado":  (0, 1504, 4096, 224),      # 7 hiladas de tablilla de 32 px; periodo vertical exacto. Pintadas o no: lo dice el modelo
    "viga":    (0, 1728, 2048, 96),
    "pintura": (2048, 1728, 1024, 96),    # 4 tablones grises con restos de cal
    "piedra":  (3072, 1728, 1024, 96),    # piedra sin juntas, para los sillares y dovelas modelados
    "cesped":  (0, 1824, 1024, 224),      # tierra con pasto seco: la mota
    "pano":    (1024, 1824, 448, 160),    # estandarte colgado, acostado: u = hacia abajo
    "tela":    (1472, 1824, 320, 160),    # bandera
    "cometa":  (1792, 1824, 448, 224),    # escudo normando de la guardia, acostado: u = hacia la punta
    "escudo":  (2240, 1824, 224, 224),    # redondo
    "toldo":   (2464, 1824, 384, 224),    # lona a franjas, color de reino
    "lienzo":  (2848, 1824, 160, 224),    # tela sin color de reino, para lo chico
    "hierro":  (3008, 1824, 160, 224),    # hierro forjado con óxido
    "testa":   (3296, 1824, 160, 160),    # corte de un tronco
    "tierra":  (3456, 1824, 192, 160),
    "soga":    (3648, 1896, 384, 88),     # mimbre y soga vieja
    "oro":     (4032, 1824, 64, 160),
    "hoja":    (1024, 1984, 256, 64),
    "hueco":   (3296, 1984, 448, 64),     # interior oscuro
    # lo que sumó el taller unido
    "roca":    (0, 2048, 2048, 320),      # la piel de los bloques grandes: gris neutro, y cada piedra pone su tono (malla.PARDO, GRIS, CALIZA)
    "manto":   (2048, 2048, 1280, 320),   # tela lisa del color del reino, ancha: toldos y paños. Empalma consigo misma en los dos ejes
    "lona":    (3328, 2048, 768, 320),    # lo mismo, en lino crudo
    "tablon":  (0, 2368, 2048, 256),      # 4 tablas anchas de roble gris, de 64 px, con clavos que chorrean óxido
    "ladrillo": (2048, 2368, 1024, 256),  # ladrillo fino; arriba, negro de hollín
    "chapa":   (3072, 2368, 224, 256),    # chapa de hierro herrumbrada, con sus remaches
    "corte":   (3328, 2368, 768, 128),    # canto grueso de la paja: tallos de punta. Arriba es el borde de afuera
    "escudon": (0, 2624, 512, 320),       # el escudo gigante del fuerte, acostado
    "cometa2": (512, 2624, 256, 160),     # otro escudo de la guardia, acostado
    "acero":   (768, 2624, 512, 96),      # hojas de lanza y de hacha: u = hacia la punta, el filo arriba y abajo
    "cuerda":  (768, 2720, 512, 64),      # soga clara, retorcida
}
SUYAS = {"fuerte": atlas_fuerte.FRANJAS, **atlas_comunes.FRANJAS}
REG.update({n: r for q in SUYAS.values() for n, r in q.items()})
# Lo que queda: para cada edificio común, un cuadro de 352 x 320 y una tira de 576 x 128, y el resto
LIBRE = {
    "fuerte": [(1280, 2624, 256, 320)],
    **{n: [(1536 + 352 * i, 2624, 352, 320), (576 * i, 2944, 576, 128)] for i, n in enumerate(atlas_comunes.FRANJAS)},
    "chicos": [(3168, 1824, 128, 224), (3648, 1824, 384, 72), (1280, 1984, 512, 64), (3328, 2496, 768, 128), (512, 2784, 768, 160)],
}
TABLAS = 10          # filas de "tabla"
FILA_TEJA = 32       # pixeles por hilada de tablilla
HILERAS = 7          # hiladas de la franja
RENGLON = 64         # pixeles por fila de "tablon"
CAPAS = 5            # capas de paja en la franja
# El contorno del escudo normando: (a lo largo, medio ancho), de 0 a 1. Lo cortan obra.escudo_cometa y los pintores
COMETA = [(.0, .10), (.05, .44), (.14, .76), (.25, .95), (.36, 1.0), (.50, .93), (.66, .72), (.82, .42), (.93, .18), (1.0, .03)]


@functools.lru_cache(None)
def cortes_tejado():
    """Las hiladas de tablilla: [(x0, x1, cuánto baja de más, alabeo)], en pixeles."""
    r = random.Random(1080)
    filas = []
    for f in range(HILERAS):
        q = [0.0]
        while q[-1] < ANCHO - 20:
            q.append(q[-1] + r.triangular(17, 47, 29))
        k = ANCHO / q[-1]
        ofs = r.uniform(0, 28)
        filas.append([(a * k + ofs, b * k + ofs, r.triangular(-5, 6.5, 0) + (7 if r.random() < .05 else 0), r.uniform(-1, 1)) for a, b in zip(q, q[1:])])
    return filas


@functools.lru_cache(None)
def _ondas():
    r = random.Random(911)
    return [[(r.choice((5, 9, 13, 19, 29, 41, 53)), r.uniform(0, 6.28), r.uniform(1.5, 4.0)) for _ in range(6)] for _ in range(CAPAS + 1)]


def borde_paja(f, x):
    """Dónde termina la capa f (en pixeles desde arriba de la franja) a la altura x."""
    return (f + 1) * REG["paja"][3] / CAPAS - 12 + sum(a * math.sin(2 * math.pi * k * x / ANCHO + p) for k, p, a in _ondas()[f])


# ---------- el atlas de la etnia que se está haciendo: uno por corrida
SUYO = None          # (su nombre, ancho, alto)
CLASE = {}           # franja suya -> cómo envejece: "piedra", "revoque", "madera", "paja", "teja", "tierra", o "" (ver mapa.py)
APARTE = 10          # lo que se le suma a la V de lo que está en el segundo atlas: así cada vértice sabe de cuál es. Se la saca Malla.objeto()


def sumar(etnia, franjas, ancho=2048, alto=2048):
    """franjas = {nombre: (x, y, ancho, alto, clase)}, en píxeles desde arriba a la izquierda. La que ocupa todo el ancho se repite en horizontal.
    Un nombre de las comunes a todos no se puede repetir. El de una que sumó un solo edificio (atlas_comunes.py), sí, y en esta corrida vale la de acá: se hacen a la vez, y al unir
    podían quedar dos «alfombra» o dos «brasa», y ya no se podía rehacer nada de lo que las usa."""
    global SUYO
    assert SUYO is None, "una etnia por corrida"
    SUYO = (etnia, ancho, alto)
    q = [(n, *r[:4]) for n, r in franjas.items()]
    for i, (n, x, y, w, h) in enumerate(q):
        assert n not in REG or any(n in r for r in atlas_comunes.FRANJAS.values()), f"«{n}» ya está en el atlas de base: ponele otro nombre"
        assert x >= 0 and y >= 0 and x + w <= ancho and y + h <= alto, f"«{n}» se sale del atlas de {etnia}"
        for m, x2, y2, w2, h2 in q[i + 1:]:
            assert x + w <= x2 or x2 + w2 <= x or y + h <= y2 or y2 + h2 <= y, f"«{n}» pisa a «{m}»"
    REG.update({n: tuple(r[:4]) for n, r in franjas.items()})
    CLASE.update({n: (r[4] if len(r) > 4 else "") for n, r in franjas.items()})


def lado(reg):
    """Ancho y alto del atlas donde está esa franja."""
    return SUYO[1:] if reg in CLASE else (ANCHO, ALTO)


def se_repite(reg):
    return REG[reg][2] == lado(reg)[0]


def de_quien(uv):
    """(u, v, ancho, alto) de un vértice, en el atlas que le toca."""
    return (uv[0], uv[1] - APARTE, *SUYO[1:]) if uv[1] > APARTE / 2 else (uv[0], uv[1], ANCHO, ALTO)


def _revisar():
    """Que ninguna franja pise a otra ni a lo libre, que todo entre, y que las de cada edificio estén en sus lugares."""
    for quien, suyas in SUYAS.items():
        for n, (x, y, w, h) in suyas.items():
            assert any(a <= x and b <= y and x + w <= a + c and y + h <= b + d for a, b, c, d in LIBRE[quien]), f"{n} no está en los lugares de {quien}"
    q = [(n, *r) for n, r in REG.items()] + [(f"libre {n}", *r) for n, rr in LIBRE.items() if not SUYAS.get(n) for r in rr]
    for i, (n, x, y, w, h) in enumerate(q):
        assert x >= 0 and y >= 0 and x + w <= ANCHO and y + h <= ALTO, f"{n} se sale del atlas"
        for m, x2, y2, w2, h2 in q[i + 1:]:
            assert x + w <= x2 or x2 + w2 <= x or y + h <= y2 or y2 + h2 <= y, f"{n} pisa a {m}"


_revisar()
