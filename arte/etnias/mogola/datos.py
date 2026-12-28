"""El pueblo mogol en números y nombres, sin nada de Blender: lo leen los pintores, el modelo y revisar_pueblos.py.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
NOMBRE = "mogola"              # todo lo suyo empieza así: mogola_pueblo.glb, mogola_color.webp...
RAZA = 9                       # race_id: escribe escenas/pueblos/pueblo9.tscn
ATLAS = (2048, 1024)           # a 448 píxeles por casillero, igual que el de base

# Las franjas propias: nombre -> (x, y desde arriba, ancho, alto, cómo envejece). La cal, la madera, las sogas y las hojas chicas son las del atlas de base.
FRANJAS = {
    "khaprail": (0, 0, 2048, 448, "teja"),           # teja de campo hecha a mano, moteada: COLUMNAS tapas y HILADAS hileras. v = 0 en la cumbrera
    "arenisca": (0, 448, 2048, 224, "piedra"),       # arenisca rosada, en sillares finos
    "guarda": (0, 672, 2048, 64, "revoque"),         # la tierra roja (geru) del pie de las paredes, con su dibujo blanco
    "talla": (0, 736, 2048, 48, "piedra"),           # arenisca tallada: pétalos de loto
    "banda": (0, 784, 2048, 48, ""),                 # la banda del color del reino, la de la cornisa de la sede
    "insignia": (0, 832, 448, 180, ""),              # la bandera, con su sol
    "alfombra": (448, 832, 320, 192, ""),            # del color del reino; u = a lo largo
    "dosel": (768, 832, 320, 192, ""),               # la tela de los toldos, con florcitas; u = para abajo
    "celosia": (1088, 832, 192, 192, ""),            # jali: piedra calada
    "platano": (1280, 832, 448, 192, ""),            # dos hojas de banano, una arriba de la otra; u = hacia la punta
    "laca": (1728, 832, 320, 192, ""),               # madera laqueada y pintada
}
COLUMNAS, HILADAS = 64, 11     # de "khaprail": partes.py modela las tapas justo arriba de las pintadas

MASTIL = 2.10                  # más alto que la casa más alta
ADORNOS = ("palanquin", "alfarero", "catre")
PLANTAS = ("banano", "mango", "banano")
# Para revisar_pueblos.py --ordenar: en qué casas se ve el color del reino, y qué techos se parecen
CON_COLOR = ("chica_tienda", "media_haveli", "alta_chhatri")
TECHOS = {"chica_tejas": "hastial", "chica_ala": "galeria", "chica_bangla": "arco", "chica_tienda": "cuatro aguas",
          "media_tejado": "hastial", "media_haveli": "terraza", "media_mellizas": "arco", "alta_faldon": "faldon", "alta_chhatri": "cupula"}
