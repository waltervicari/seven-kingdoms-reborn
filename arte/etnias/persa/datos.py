"""El pueblo persa en números y nombres, sin nada de Blender: lo leen los pintores, el modelo y revisar_pueblos.py.
GPL-3.0-or-later. Parte de 7k-moderno.
"""
NOMBRE = "persa"
RAZA = 5                       # race_id: escribe escenas/pueblos/pueblo5.tscn
ATLAS = (2048, 1024)           # a 448 píxeles por casillero, igual que el de base

# Las franjas propias: nombre -> (x, y desde arriba, ancho, alto, cómo envejece). La madera, la piedra, la lona y las hojas son las del atlas de base.
FRANJAS = {
    "barro": (0, 0, 2048, 448, "revoque"),           # barro con paja, alisado a mano: las paredes y los techos
    "adobe": (0, 448, 2048, 288, "revoque"),         # ladrillo crudo a la vista: cúpulas y bóvedas. RENGLONES hiladas
    "azulejo": (0, 736, 2048, 96, ""),               # el friso de la sede: rosetas blancas sobre verde agua, vidriado
    "insignia": (0, 832, 448, 180, ""),              # la bandera, con el disco alado
    "tapiz": (448, 832, 320, 192, ""),               # tapiz del color del reino, acostado: u = hacia abajo
    "tapete": (768, 832, 320, 192, ""),              # el mismo dibujo, en azul oscuro y nogal
    "agua": (1088, 832, 192, 192, ""),               # el agua del estanque y de la acequia
    "pintado": (1280, 832, 320, 192, ""),            # barro pintado del color del reino, saltado: las almenas
    "yeso": (1600, 832, 320, 192, "revoque"),        # blanco: marcos, pilastras, columnas
    "vidriado": (1920, 832, 128, 192, ""),           # verde agua liso: cántaros
}
RENGLONES = 9                  # hiladas de "adobe"

MASTIL = 2.15                  # más alto que la casa más alta
ADORNOS = ("altar", "estanque", "telar")
PLANTAS = ("granado", "cipres", "granado")
# Para revisar_pueblos.py --ordenar: en qué casas se ve el color del reino, y qué techos se parecen
CON_COLOR = ("chica_almenas", "media_terraza", "alta_columnas")
TECHOS = {"chica_lucera": "cajon", "chica_almenas": "almenas", "chica_cupula": "cupula", "chica_bovedas": "bovedas",
          "media_terraza": "almenas", "media_patio": "patio", "media_iwan": "iwan", "alta_columnas": "almenas_alta", "alta_viento": "cajon"}
