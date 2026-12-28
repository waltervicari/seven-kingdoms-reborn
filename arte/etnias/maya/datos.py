"""El pueblo maya en números y nombres, sin nada de Blender: lo leen los pintores, el modelo y revisar_pueblos.py.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
NOMBRE = "maya"                # todo lo suyo empieza así: maya_pueblo.glb, maya_color.webp...
RAZA = 2                       # race_id: escribe escenas/pueblos/pueblo2.tscn
ATLAS = (2048, 2048)           # a 448 píxeles por casillero, igual que el de base. Queda libre una tira a la derecha de «pedernal»

# Las franjas propias: nombre -> (x, y desde arriba, ancho, alto, cómo envejece). Las de 2048 de ancho se repiten de costado.
# La piedra y la cal salen del atlas de base (sillar, mampo, revoque), con otro tono.
FRANJAS = {
    "palma": (0, 0, 2048, 448, ""),                  # sin musgo, que en los dibujos la palma está seca: hojas de guano encimadas, plegadas y con las puntas sueltas
    "varas": (0, 448, 2048, 320, "madera"),          # la pared de palos parados, atada con bejuco
    "cenefa": (0, 768, 2048, 48, ""),                # el canto de las terrazas, estucado y pintado del color del reino
    "insignia": (0, 816, 448, 180, ""),
    "manta": (448, 816, 512, 384, ""),               # algodón tejido en telar de cintura: el color del reino con rombos en crudo
    "petate": (960, 816, 320, 256, ""),              # estera de palma trenzada
    "mazorcas": (1280, 816, 384, 224, ""),           # maíz apilado
    "arcilla": (1664, 816, 384, 224, ""),            # barro cocido, liso: el color lo pone el tono
    "glifos": (0, 996, 192, 448, "piedra"),          # la cara tallada de una estela
    "embarro": (0, 1456, 2048, 288, "revoque"),      # palos embarrados y encalados; donde se cayó la cal se ven los palos
    # lo del fuerte, en lo que quedaba libre: no suma memoria
    "lajas": (0, 1744, 2048, 152, "revoque"),        # piedra parda en lajas finas, apiladas en seco: los cuerpos de la pirámide, como en la lámina de la sede
    "estuco": (0, 1896, 2048, 152, "revoque"),       # las mismas lajas tapadas de estuco, con la franja roja del zócalo; donde se cayó, asoma la piedra
    "mascaron": (200, 1008, 240, 240, ""),           # la cara del monstruo de la montaña, a los lados de una escalinata
    "friso": (456, 1208, 496, 112, ""),              # estuco en relieve sobre el color del reino: caras y volutas
    "greca": (456, 1328, 496, 64, ""),               # la greca escalonada
    "pluma": (456, 1400, 496, 48, ""),               # una pluma larga, gris: el tono la vuelve crema o verde, y con x=1.0 va del color del reino
    "rostro": (968, 1080, 320, 320, ""),             # el escudo gigante: el sol de la noche, con su soga entre los ojos
    "cresta": (1296, 1048, 320, 272, ""),            # la crestería del templete
    "obsidiana": (1296, 1328, 496, 48, ""),
    "pedernal": (1296, 1384, 496, 56, ""),
    "labrada": (1624, 1048, 416, 128, ""),           # madera tallada y pintada: la hoja del macuahuitl
}

MASTIL = 2.25                  # más alto que la casa más alta
ADORNOS = ("chultun", "colmenar", "estela")
PLANTAS = ("guano", "ramon")   # la palma de los techos y el árbol del ramón
# Para revisar_pueblos.py --ordenar: en qué casas se ve el color del reino (una de cada tamaño alcanza), y qué techos se parecen
CON_COLOR = ("chica_telar", "media_solar", "alta_basamento")
TECHOS = {"chica_redonda": "redondo", "chica_absidal": "largo", "chica_telar": "punta", "chica_troje": "vieja",
          "media_orejas": "orejas", "media_solar": "dos", "media_linterna": "linterna", "alta_dos_techos": "encimados", "alta_basamento": "punta"}
