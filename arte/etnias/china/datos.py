"""El pueblo chino en números y nombres, sin nada de Blender: lo leen los pintores, el modelo y revisar_pueblos.py.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
NOMBRE = "china"               # todo lo suyo empieza así: china_pueblo.glb, china_color.webp...
RAZA = 6                       # race_id: escribe escenas/pueblos/pueblo6.tscn
ATLAS = (2048, 2048)           # a 448 píxeles por casillero, igual que el de base. Libre queda (1088, 1808, 960, 240): para la sede

# Las franjas propias: nombre -> (x, y desde arriba, ancho, alto, cómo envejece). Las de 2048 de ancho se repiten de costado
FRANJAS = {
    "canal": (0, 0, 2048, 448, "teja"),               # las canales de la teja, oscuras, en 40 columnas: encima van las tapas, modeladas
    "lomera": (0, 448, 2048, 64, "teja"),             # la teja redonda, clara: u = para abajo del techo
    "caballete": (0, 512, 2048, 112, "teja"),         # el costado de la cumbrera: tejas chatas apiladas entre dos fajas de cal
    "laca": (0, 624, 2048, 96, "madera"),             # madera pintada con óxido de hierro: columnas y dinteles
    "reja": (0, 720, 2048, 112, ""),                  # dieciséis ventanas de enrejado con papel
    "puertas": (0, 832, 2048, 208, ""),               # treinta y dos hojas: enrejado arriba, tablero abajo
    "ladrillo_gris": (0, 1040, 2048, 192, "revoque"),
    "matas": (0, 1232, 512, 256, ""),                 # hoja chica y apretada: las plantas de té
    "sauce": (512, 1232, 512, 128, ""),               # una rama de sauce: u = para abajo
    "pendon": (512, 1360, 448, 112, ""),              # la bandera de la tienda, acostada: u = para abajo
    "loza": (1024, 1232, 256, 128, ""),               # vidriado liso, casi blanco: el color lo pone el tono
    "flor": (1024, 1360, 256, 64, ""),                # flores de durazno sobre las ramas oscuras
    "insignia": (1280, 1232, 448, 200, ""),
    "losa": (0, 1488, 2048, 64, ""),                  # el borde del zócalo y los escalones: sin musgo, que se barren
    "disco": (1728, 1232, 64, 64, "teja"),            # la que cierra cada tapa en el alero
    # las del fuerte (fuerte.py)
    "tapial": (0, 1552, 2048, 256, "revoque"),        # tierra apisonada, en tongadas de 32 píxeles
    "tigre": (0, 1808, 480, 240, ""),                 # la cara del escudo gigante, acostada: u = para abajo
    "sable": (480, 1808, 448, 160, ""),               # hojas de guandao y de ji: u = del cubo a la punta, v = del lomo al filo
    "fleco": (480, 1968, 448, 80, ""),                # crin teñida del color del reino: u = para abajo
    "parche": (928, 1808, 160, 160, ""),              # el cuero del tambor, con sus tachas
}

MASTIL = 2.15                  # más alto que la casa más alta
ADORNOS = ("portal", "carretilla", "vasijas")
PLANTAS = ("sauce_lloron", "duraznero")
CON_COLOR = ("chica_tienda", "media_leones", "alta_balcon")
TECHOS = {"chica_dibujo": "dos aguas", "chica_tienda": "dos aguas", "chica_ala": "cruzado", "chica_quiosco": "punta",
          "media_leones": "faldon", "media_porche": "cruzado", "media_escalon": "escalon", "alta_balcon": "pisos", "alta_torre": "torre"}
