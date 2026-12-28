"""El pueblo griego en números y nombres, sin nada de Blender: lo leen los pintores, el modelo y revisar_pueblos.py.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
NOMBRE = "griega"
RAZA = 3                       # race_id: escribe escenas/pueblos/pueblo3.tscn
ATLAS = (2048, 1024)           # a 448 píxeles por casillero, igual que el de base

# Las franjas propias: nombre -> (x, y desde arriba, ancho, alto, cómo envejece). La madera, la piedra, las telas y las hojas son las del atlas de base.
FRANJAS = {
    "teja": (0, 0, 2048, 448, "teja"),               # teja lacónica: canal ancha y cobija redonda. COBIJAS columnas; v = 0 en la cumbrera
    "cal": (0, 448, 2048, 320, "revoque"),           # adobe encalado, con el adobe a la vista donde se cayó
    "guarda": (0, 768, 2048, 64, ""),                # barro cocido pintado con una greca: el borde de los frontones
    "insignia": (0, 832, 448, 180, ""),              # la bandera, con el fénix, que es el dios griego del juego
    "ceramica": (448, 832, 512, 192, ""),            # ánforas de figuras negras; v = 0 en la boca
    "arcilla": (960, 832, 384, 192, "teja"),         # barro cocido sin pintar: tinajas, antefijas
    "losas": (1344, 832, 480, 192, "revoque"),       # el piso claro de los patios y los escalones
    "marmol": (1824, 832, 224, 192, "revoque"),      # sin juntas: columnas, capiteles y el brocal
}
COBIJAS = 48                   # columnas de tejas en los 2048 píxeles: la textura y el modelo tienen que caer en el mismo lugar
HILADA = 56                    # píxeles que se ven de cada teja

MASTIL = 2.15                  # más alto que la casa más alta
ADORNOS = ("brocal", "prensa", "anforas")
PLANTAS = ("olivo", "cipres", "olivo")
# Para revisar_pueblos.py --ordenar: en qué casas se ve el color del reino, y qué techos se parecen
CON_COLOR = ("chica_portico", "media_galeria", "alta_columnas")
TECHOS = {"chica_patio": "anillo", "chica_portico": "u", "chica_parra": "ele", "chica_columnas": "fronton",
          "media_patio": "anillo", "media_galeria": "galeria", "media_torre": "torre", "alta_doble": "doble", "alta_columnas": "anillo"}
