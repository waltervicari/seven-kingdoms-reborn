"""El pueblo vikingo en números y nombres, sin nada de Blender: lo leen los pintores, el modelo y revisar_pueblos.py.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
NOMBRE = "vikinga"             # todo lo suyo empieza así: vikinga_pueblo.glb, vikinga_color.webp...
RAZA = 4                       # race_id: escribe escenas/pueblos/pueblo4.tscn
ATLAS = (2048, 2048)           # a 448 píxeles por casillero, igual que el de base

# Las franjas propias: nombre -> (x, y desde arriba, ancho, alto, cómo envejece). Lo demás sale del atlas de base (viga, tabla, tablon, tejado, corte...).
FRANJAS = {
    "centeno": (0, 0, 2048, 448, "paja"),          # paja larga de centeno, lisa y tostada, con las sogas finas que la aprietan
    "lajas": (0, 448, 2048, 384, "piedra"),        # piedra seca gris, en lajas finas acostadas
    "cuero": (0, 832, 2048, 448, ""),              # pieles cosidas
    "turba": (0, 1280, 2048, 448, "tierra"),       # tepes con el pasto seco
    "cuervo": (0, 1728, 448, 224, ""),             # la bandera
    "rodela": (448, 1728, 224, 224, ""),           # el escudo redondo, con su borde ancho de cuero crudo
    "abedul": (672, 1728, 900, 96, "madera"),      # corteza de abedul: va debajo de la turba y asoma en el alero
    "talla": (672, 1824, 1024, 80, "madera"),      # tabla tallada con un lazo
    # las del fuerte (fuerte.py)
    "broquel": (1728, 1728, 320, 320, ""),         # el escudo gigante: siete tablas pintadas
    "roda": (672, 1904, 800, 144, "madera"),       # la roda tallada de un barco, con escamas y una bestia enroscada: u = para arriba
    "hojaza": (1472, 1904, 224, 144, ""),          # media hoja del hacha gigante: u = del ojo al filo, v = del medio a la punta
}

MASTIL = 2.05                  # más alto que la casa más alta
ADORNOS = ("bote", "secadero", "estela")      # un bote en sus caballetes, el bacalao secándose y una piedra grabada
PLANTAS = ("abeto", "abedul")  # del monte: no cuestan nada
CON_COLOR = ("chica_escudos", "media_escudos", "alta_salon")      # el color del reino, una de cada tamaño: sogas y escudos, como en la sede del original
TECHOS = {"chica_sogas": "centeno", "chica_escudos": "tostado", "chica_turba": "turba", "chica_bote": "tablas",
          "media_pieles": "cuero", "media_escudos": "centeno", "media_tablillas": "tablilla", "alta_salon": "tostado", "alta_naves": "naves"}
