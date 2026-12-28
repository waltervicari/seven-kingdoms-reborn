"""El pueblo japonés en números y nombres, sin nada de Blender: lo leen los pintores, el modelo y revisar_pueblos.py.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
NOMBRE = "japonesa"            # todo lo suyo empieza así: japonesa_pueblo.glb, japonesa_color.webp...
RAZA = 7                       # race_id: escribe escenas/pueblos/pueblo7.tscn
ATLAS = (2048, 2048)           # a 448 píxeles por casillero, igual que el de base. Libre queda (1904, 1596, 144, 452) y (1216, 1820, 448, 80): para la sede

# Las franjas propias: nombre -> (x, y desde arriba, ancho, alto, cómo envejece). Las de 2048 de ancho se repiten de costado
FRANJAS = {
    "kawara": (0, 0, 2048, 440, "teja"),              # las canales de la teja gris, en 43 columnas: encima van las tapas, modeladas
    "tapa": (0, 440, 2048, 56, "teja"),               # la teja redonda: u = para abajo del techo
    "cumbrera": (0, 496, 2048, 112, "teja"),          # el costado del caballete: tejas chatas apiladas con barro de cal
    "cepillada": (0, 608, 2048, 112, "madera"),       # ciprés cepillado: postes, soleras, dinteles
    "piso": (0, 720, 2048, 140, "madera"),            # cinco tablas cepilladas: galerías, puertas corredizas, hastiales
    "celosia": (0, 860, 2048, 200, ""),               # ventana de barrotes finos sobre lo oscuro de adentro
    "papel": (0, 1060, 2048, 200, ""),                # corredizas de papel, con su tabla abajo
    "bambu": (0, 1260, 2048, 112, "madera"),          # cerco de cañas paradas
    "cantera": (0, 1372, 2048, 224, "piedra"),        # piedras grandes calzadas sin barro: el pie de las casas altas
    "arrozal": (0, 1596, 384, 304, ""),               # barro con agua
    "insignia": (384, 1596, 448, 180, ""),
    "nobori": (384, 1776, 448, 112, ""),              # bandera larga y angosta, acostada: u = para abajo
    "noren": (832, 1596, 320, 144, ""),               # la cortina de la puerta de una tienda
    "estera": (832, 1740, 384, 128, "paja"),          # paja de arroz tejida y atada: fardos
    "oni": (1152, 1596, 128, 128, "teja"),            # la teja que cierra la punta del caballete
    "pinocha": (1344, 1596, 320, 224, ""),            # agujas de pino, en matas
    "disco": (1280, 1596, 64, 64, "teja"),            # la que cierra cada tapa en el alero
    # las del fuerte (fuerte.py)
    "tate": (1664, 1596, 240, 420, ""),               # el escudo gigante de tablas, parado: 0,64 x 1,12 casilleros
    "maku": (0, 1900, 560, 148, ""),                  # la cortina de campaña, con dos flores
    "filo": (560, 1900, 560, 88, ""),                 # hojas de naginata, yari y tachi: u = del cubo a la punta, v = del lomo al filo
    "trenza": (560, 1988, 560, 60, ""),               # el puño del sable: cinta del reino cruzada sobre cuero de raya
    "sombrilla": (1120, 1900, 224, 148, ""),          # cuatro gajos: v = del palo al borde
}

MASTIL = 2.15                  # más alto que la casa más alta
ADORNOS = ("santuario", "farol", "secadero")
PLANTAS = ("pino", "bambu_mata")
CON_COLOR = ("chica_tienda", "media_escalinata", "alta_solar")
TECHOS = {"chica_galeria": "faldon", "chica_tienda": "dos aguas", "chica_paja": "paja", "chica_granero": "cuatro aguas",
          "media_escalinata": "faldon", "media_ala": "faldon", "media_dos_pisos": "dos aguas", "alta_solar": "pisos", "alta_torre": "pisos"}
