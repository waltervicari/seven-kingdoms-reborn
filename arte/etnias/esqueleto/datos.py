"""El pueblo esqueleto en números y nombres, sin nada de Blender: lo leen los pintores, el modelo y revisar_pueblos.py.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
NOMBRE = "esqueleto"           # todo lo suyo empieza así: esqueleto_pueblo.glb, esqueleto_color.webp...
RAZA = 0                       # race_id: escribe escenas/pueblos/pueblo0.tscn
ATLAS = (2048, 2048)           # o menos. A 448 píxeles por casillero, igual que el de base

# Las franjas propias: nombre -> (x, y desde arriba, ancho, alto, cómo envejece). Sólo lo que no está en el atlas de base, que se sigue usando con sus
# nombres (viga, tabla, tablon, tejado, paja, corte, revoque, mampo, sillar, piedra, roca, ladrillo, hierro, oro, manto, lona, soga, hueco, testa, hoja...).
# La que ocupa los 2048 de ancho se repite de costado. No pueden llamarse igual que una de base.
# Cómo envejece: "piedra", "revoque", "madera", "paja", "teja", "tierra", o "" (telas, metal, pintura): de eso salen el musgo, la mugre y las chorreaduras.
FRANJAS = {
    "barro": (0, 0, 2048, 448, "revoque"),
    "adobe": (0, 448, 2048, 432, "piedra"),
    "junco": (0, 880, 2048, 448, "paja"),
    "insignia": (0, 1328, 448, 180, ""),
}

MASTIL = 2.15                  # más alto que la casa más alta
ADORNOS = ("pozo", "tinajas")  # piezas sueltas, una de cada una, en los lugares libres del pueblo
PLANTAS = ()                   # qué crece en los lugares de planta: piezas propias (una palmera, maíz) o árboles del monte (abeto, abedul, roble, arbusto,
#                                junco, helecho, tronco). Vacío: el que le toca por el terreno, como hasta ahora
# Para revisar_pueblos.py --ordenar: en qué casas se ve el color del reino (una de cada tamaño alcanza), y qué techos se parecen
CON_COLOR = ("chica_toldo", "media_dos", "alta_torre")
TECHOS = {"chica_barro": "plano", "chica_toldo": "plano", "chica_choza": "junco", "chica_junco": "junco", "media_dos": "plano", "media_junco": "junco", "alta_torre": "plano"}
