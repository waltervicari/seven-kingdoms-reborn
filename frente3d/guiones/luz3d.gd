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

# Cuánto alumbra el sol lo escribe sólo alumbrar(), una vez por cuadro. Quien lo tapa deja acá su parte, y nunca lee ni escribe light_energy: si dos lo hacen, cada
# uno toma lo que dejó el otro por el sol entero, y se apaga para siempre
static var sol: DirectionalLight3D
static var entera := 0.0               # sin nada adelante
static var lluvia := 1.0               # lo que deja pasar: lluvia3d.gd
static var tormenta := 1.0             # thor3d.gd
static var relampago := 0.0            # y lo que suma un rayo


## Éste es el sol, y alumbra entero como está ahora.
static func tomar(cual: DirectionalLight3D) -> void:
	sol = cual
	entera = cual.light_energy
	alumbrar()


static func energia() -> float:
	return entera * lluvia * tormenta + relampago


static func alumbrar() -> void:
	if is_instance_valid(sol):
		sol.light_energy = energia()


## Otra partida, o ninguna: nada lo tapa.
static func despejar() -> void:
	lluvia = 1.0
	tormenta = 1.0
	relampago = 0.0
	alumbrar()


## Si no hay una con ese nombre, la del mediodía.
static func poner(nombre: String, luces: Dictionary[String, Environment], ambiente: WorldEnvironment, el_sol: DirectionalLight3D) -> void:
	ambiente.environment = luces.get(nombre, luces.mediodia)
	var cielo := Color(0.40, 0.53, 0.66)         # lo que el agua y los charcos devuelven: la cámara nunca lo ve derecho
	var nube := Color(0.84, 0.87, 0.90)
	if nombre == "dorada":
		el_sol.rotation_degrees = Vector3(-27, -60, 0)
		el_sol.light_color = Color(1.0, 0.84, 0.60)
		el_sol.light_energy = 4.2
		el_sol.shadow_opacity = 0.92
		cielo = Color(0.44, 0.50, 0.60)
		nube = Color(0.98, 0.80, 0.58)
	else:
		el_sol.rotation_degrees = Vector3(-42, -62, 0)
		el_sol.light_color = Color(1.0, 0.94, 0.84)
		el_sol.light_energy = 3.2
		el_sol.shadow_opacity = 0.90                # adentro del bosque algo se ve
	tomar(el_sol)
	AGUA.set_shader_parameter("color_cielo", cielo)
	AGUA.set_shader_parameter("color_nube", nube)
	SUELO.set_shader_parameter("color_cielo", cielo.lerp(nube, 0.15 if nombre == "dorada" else 0.5))      # con más nube cálida, un charco era barro
