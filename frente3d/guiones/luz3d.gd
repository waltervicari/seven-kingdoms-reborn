# Las dos luces del mundo: las mismas en la partida (partida3d.gd) y en la propuesta (propuesta.gd). GPL-3.0-or-later.
# Parte de 7k-moderno.
#   mediodia   la de entrada. Una mañana del norte de Europa recién llovida: sol claro de costado, aire limpio y sombras definidas
#   dorada     el final de la tarde: el sol del mismo lado, más bajo y más cálido, y las sombras largas. Lo que da el sol va a dorado, y lo que da el
#              cielo queda frío: así la piedra y los verdes siguen siendo de su color. Ese relleno tiene color propio (luz_dorada.tres): el que sale
#              del cielo lo tiñe la niebla, que acá es cálida, y dejaba las sombras rojas. Con relleno del cielo, ambient_light_energy no hace nada
# El sol va siempre algo por delante de lo que se mira (rumbo de menos de 90 grados): si no, las fachadas quedan a la sombra.
class_name Luz3D

const AGUA := preload("res://arte/terreno/agua.tres")
const SUELO := preload("res://arte/terreno/suelo.tres")

## Si no hay una con ese nombre, la del mediodía.
static func poner(nombre: String, luces: Dictionary[String, Environment], ambiente: WorldEnvironment, sol: DirectionalLight3D) -> void:
	ambiente.environment = luces.get(nombre, luces.mediodia)
	var cielo := Color(0.40, 0.53, 0.66)         # lo que el agua y los charcos devuelven: la cámara nunca lo ve derecho
	var nube := Color(0.84, 0.87, 0.90)
	if nombre == "dorada":
		sol.rotation_degrees = Vector3(-27, -60, 0)
		sol.light_color = Color(1.0, 0.84, 0.60)
		sol.light_energy = 4.2
		sol.shadow_opacity = 0.92
		cielo = Color(0.44, 0.50, 0.60)
		nube = Color(0.98, 0.80, 0.58)
	else:
		sol.rotation_degrees = Vector3(-42, -62, 0)
		sol.light_color = Color(1.0, 0.94, 0.84)
		sol.light_energy = 3.2
		sol.shadow_opacity = 0.90                # adentro del bosque algo se ve
	AGUA.set_shader_parameter("color_cielo", cielo)
	AGUA.set_shader_parameter("color_nube", nube)
	SUELO.set_shader_parameter("color_cielo", cielo.lerp(nube, 0.15 if nombre == "dorada" else 0.5))      # con más nube cálida, un charco era barro
