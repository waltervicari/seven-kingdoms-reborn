"""Las franjas del atlas que suman los siete edificios comunes: nombre -> (x, y, ancho, alto) en píxeles. Cada edificio escribe sólo en su renglón,
y sólo adentro de sus dos lugares, que están en atlas.LIBRE. Las pinta pintar_comunes.py. GPL-3.0-or-later. Parte de 7k-moderno.
"""
FRANJAS = {
    # mina: semillas 1200 a 1209
    "mina": {
        "veta": (1536, 2624, 352, 320),   # la roca del cerro: capas finas y retorcidas, acostadas: u = a lo largo de la capa
        "mena": (0, 2944, 576, 128),      # el mineral que se saca: gris oscuro, partido, con chispas de metal
    },
    # fábrica: no sumó nada. En sus lugares van los de siete guaridas (arte/edificios/guaridas1_piezas.py): 1270 a 1279, en pintar_guaridas1.py
    "fabrica": {
        "hueso": (1888, 2624, 352, 320),         # hueso viejo: poros, rajas finas y manchas. Gris claro: el tono lo hace marfil o verdoso
        "dedos": (576, 2944, 576, 128),          # barro alisado a dedo, con paja: u = para donde corren los dedos
    },
    # mercado: 1220 a 1229
    "mercado": {
        "alfombra": (2240, 2624, 352, 144),      # tapiz de lana, acostado: u = a lo largo
        "granos":   (2240, 2768, 208, 176),      # un montón de cosas redondas, gris claro: el tono dice si es trigo, aceitunas o fruta
        "cobre":    (2448, 2768, 144, 104),      # cobre batido
        "liquido":  (2448, 2872, 144, 72),       # agua, vino o aceite, quieto y con brillo
        "ceramica": (1152, 2944, 576, 128),      # loza pintada con flores: u = alrededor, v = de la boca al pie
    },
    # torre de la ciencia: 1230 a 1239
    "torre": {
        "bronce": (1728, 2944, 576, 128),       # los aros: 72 de cara, con su escala grabada, y 56 de canto liso. u = a lo largo; empalma
        "orbe": (2592, 2624, 352, 224),         # media esfera de acero calada: u = media vuelta, v = de polo a polo
        "cuadrante": (2592, 2848, 352, 96),     # medio disco de acero oscuro, grabado: u = media vuelta, v = del borde al centro
    },
    # fábrica de guerra: tampoco. Las mismas guaridas
    "guerra": {
        "pellejo": (2944, 2624, 352, 208),       # cuero crudo y grueso, con arrugas, cicatrices y pelo que le quedó
        "nieve": (2944, 2832, 176, 112),
        "brasa": (3120, 2832, 176, 112),         # carbón encendido: costra negra, y por las rajas el fuego
        "plata": (2304, 2944, 352, 128),         # acero blanco, bruñido: rayas finas a lo largo
    },
    # posada: 1250 a 1259
    "posada": {},
    # puerto: 1260 a 1269
    "puerto": {},
    # guaridas, en los lugares chicos, del último hacia atrás: 1290 a 1299. La pinta pintar_escama.py
    "chicos": {
        "escama": (512, 2784, 768, 160),        # piel de víbora. Empalma en los dos ejes: ver atlas_comunes.ESCAMA. El tono dice el color
    },
}
# De «escama», el pedazo que se repite: corrido (x, y) y tamaño (ancho, alto), en píxeles. Alrededor va la misma piel, para que de lejos no se cuele la franja vecina
ESCAMA = (16, 16, 736, 128)
