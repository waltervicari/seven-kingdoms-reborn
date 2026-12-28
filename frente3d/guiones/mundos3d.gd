# Los tres terrenos de una partida (el "juego de terreno" de 1998): normal, nevado y árido. Cada partida es de uno, de principio a fin, y es la misma
# simulación: cambian los dibujos y el clima. Acá está qué tiene cada uno, y quien dibuje algo del campo se lo pregunta a esta clase:
#
#   Mundos3D.poner(sim.estado().terreno)          al empezar la partida, antes de armar el mapa
#   Mundos3D.sombreador("roca")                   el de ese terreno: el mismo archivo, con NEVADO o ARIDO definido (mundo.gdshaderinc)
#   Mundos3D.arte("suelo_color")                  la textura de ese terreno, si tiene una suya; si no, la del normal
#
# Se elige una vez y no por píxel: un terreno no paga nada por los otros dos, y el normal usa los archivos tal cual.
# Lo blanco del nevado no es la nieve que cae: es el terreno, y está todo el año, como en los dibujos originales. La que cae y se junta es de nieve3d.gd, y va
# encima de cualquiera de los tres. GPL-3.0-or-later. Parte de 7k-moderno.
class_name Mundos3D

enum { NORMAL = 1, NEVADO, ARIDO }

const CARPETA := "res://arte/terreno/"
const NOMBRES: Dictionary[int, String] = {NORMAL: "normal", NEVADO: "nevado", ARIDO: "arido"}

## El de la partida. Se lee; para cambiarlo, poner().
static var actual := NORMAL
static var _sombreadores := {}


static func poner(cual: int) -> void:
	actual = clampi(cual, NORMAL, ARIDO)
	RenderingServer.global_shader_parameter_set("secas", float(actual == ARIDO))


static func sombreador(nombre: String) -> Shader:
	var normal: Shader = load("res://sombreadores/%s.gdshader" % nombre)
	if actual == NORMAL:
		return normal
	var clave: String = nombre + ":" + NOMBRES[actual]
	if not _sombreadores.has(clave):
		var s := Shader.new()
		s.code = normal.code.replace("#include \"", "#include \"res://sombreadores/").replace("#include \"res://sombreadores/", "#define %s\n#include \"res://sombreadores/" % NOMBRES[actual].to_upper())
		_sombreadores[clave] = s
	return _sombreadores[clave]


## La ruta de esa textura: "suelo_color" es suelo_nevado_color.webp en el nevado, si está.
static func arte(nombre: String) -> String:
	for n: String in [nombre] if actual == NORMAL else ["%s_%s_%s" % [nombre.get_slice("_", 0), NOMBRES[actual], nombre.get_slice("_", 1)], nombre]:
		for tipo: String in [".webp", ".jpg", ".png"]:
			if ResourceLoader.exists(CARPETA + n + tipo):
				return CARPETA + n + tipo
	push_error("no hay ninguna textura ", nombre)
	return ""


## Lo que tiene cada terreno en una tabla que empieza por el normal.
static func de(tabla: Array) -> Variant:
	return tabla[actual - NORMAL]
