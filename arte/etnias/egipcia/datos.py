"""El pueblo egipcio en números y nombres, sin nada de Blender: lo leen los pintores, el modelo y revisar_pueblos.py.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
NOMBRE = "egipcia"
RAZA = 8                       # race_id: escribe escenas/pueblos/pueblo8.tscn
ATLAS = (2048, 1280)           # a 448 píxeles por casillero, igual que el de base

# Las franjas propias: nombre -> (x, y desde arriba, ancho, alto, cómo envejece). La madera, la piedra, las telas y las hojas son las del atlas de base.
# Nada de "piedra" ni de "paja": esas crían musgo, y éste es un país sin lluvia.
FRANJAS = {
    "yeso": (0, 0, 2048, 320, "revoque"),            # adobe encalado: las paredes
    "adobe": (0, 320, 2048, 192, "revoque"),         # ladrillos de barro crudo: tapias, escaleras, tapas de los pretiles
    "azotea": (0, 512, 2048, 288, ""),               # el piso de barro y paja de los techos
    "gola": (0, 800, 2048, 64, ""),                  # la cornisa pintada. v = 0 arriba; FILETE, HOJAS y TORO dicen qué hay en cada altura
    "friso": (0, 864, 2048, 56, ""),                 # la guarda de lotos sobre ocre
    "almagre": (0, 920, 2048, 72, "revoque"),        # el zócalo pintado de rojo oscuro, con su raya negra arriba
    "estera": (0, 992, 448, 288, ""),                # junco tejido: toldos y esteras
    "papiro": (448, 992, 448, 288, ""),              # columna pintada; v = 0 arriba del capitel
    "estanque": (896, 992, 320, 288, ""),            # agua con hojas de loto
    "insignia": (1216, 992, 448, 180, ""),           # la bandera, con los cuernos y el disco de Isis, que es la diosa egipcia del juego
    "datiles": (1216, 1172, 224, 108, ""),           # dátiles secándose
    "tronco": (1440, 1172, 224, 108, ""),            # la corteza de una palmera, con los nudos de las hojas viejas
    "alfar": (1664, 992, 384, 160, ""),              # vasijas pintadas de azul; v = 0 en la boca
    "cesta": (1664, 1152, 384, 128, ""),             # palma cosida en espiral
}
FILETE, HOJAS, TORO = 14, 52, 64      # píxeles desde arriba de la franja "gola": hasta dónde llega cada parte

MASTIL = 2.20                  # más alto que la casa más alta
ADORNOS = ("estanque_loto", "cigonal", "ladrillar")
PLANTAS = ("palmera", "sicomoro", "palmera")
# Para revisar_pueblos.py --ordenar: en qué casas se ve el color del reino, y qué techos se parecen. Todos son azoteas: cuenta lo que llevan arriba
CON_COLOR = ("chica_toldo", "media_portico", "alta_torre")
TECHOS = {"chica_barrotes": "viento", "chica_escalera": "esteras", "chica_silos": "silos", "chica_toldo": "tela", "media_sala": "sala",
          "media_portico": "tela", "media_escalones": "esteras", "alta_torre": "torre", "alta_tebas": "silos"}
