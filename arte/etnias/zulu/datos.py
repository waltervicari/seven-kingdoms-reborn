"""El pueblo zulú en números y nombres, sin nada de Blender: lo leen los pintores, el modelo y revisar_pueblos.py.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
NOMBRE = "zulu"
RAZA = 10                      # race_id: escribe escenas/pueblos/pueblo10.tscn
ATLAS = (2048, 1536)           # a 448 píxeles por casillero, igual que el de base

# Las franjas propias: nombre -> (x, y desde arriba, ancho, alto, cómo envejece). La madera, la piedra, las sogas y las hojas son las del atlas de base.
# La paja no lleva clase: "paja" cría musgo, y verde se perdía contra el pasto; "madera" la raya de pardo y parecía corteza. Acá la paja es toda la casa.
FRANJAS = {
    "hierba": (0, 0, 2048, 384, ""),                # la paja de las cúpulas, sin capas: las capas las pone el modelo, una por una
    "canas": (0, 384, 2048, 192, ""),               # cañas claras paradas: el faldón y la cornisa de las casas grandes, los biombos
    "mimbre": (0, 576, 2048, 192, ""),              # ramas tejidas: puertas y cercos
    "barro": (0, 768, 2048, 256, "revoque"),        # el barro de los pilares y de los pisos
    "piel": (0, 1024, 448, 384, ""),                # cuero de vaca nguni, blanco con manchas coloradas
    "pinta": (448, 1024, 448, 384, ""),             # y el de manchas negras
    "adarga": (896, 1024, 512, 256, ""),            # el escudo, acostado: u = hacia la punta. Las tiras que lo cosen son del color del reino, como en la sede
    "insignia": (1408, 1024, 448, 180, ""),         # la bandera
    "olla": (896, 1280, 512, 128, ""),              # cerámica negra y bruñida, con sus granitos en relieve; v = 0 en la boca
    "cesto": (1408, 1204, 448, 204, ""),            # palma cosida en espiral
    "grano": (1856, 1024, 192, 384, ""),            # la espiga del sorgo
    "follaje": (0, 1408, 640, 128, ""),             # las hojitas de la acacia
    "cordones": (640, 1408, 1408, 128, ""),         # hierba trenzada y teñida del color del reino: las fajas y la espiga, como en la sede
}

MASTIL = 2.15                  # más alto que la casa más alta
ADORNOS = ("corral", "cueros", "cerveza")      # el corral con sus vacas, los cueros al sol, las ollas de cerveza
PLANTAS = ("acacia", "aloe", "acacia")
CON_COLOR = ("chica_pico", "media_escudos", "alta_pilares")      # el color del reino, una de cada tamaño, donde lo lleva la sede: la faja, la punta y los escudos
# Todos los techos son cúpulas de paja: para que dos vecinas no sean iguales cuenta lo que cada una tiene de distinto
TECHOS = {"chica_colmena": "lisa", "chica_biombo": "biombo", "chica_gemelas": "gemelas", "chica_pico": "pico",
          "media_faldon": "faldon", "media_patio": "patio", "media_escudos": "en alto", "alta_cornisa": "cornisa", "alta_pilares": "pilares"}
