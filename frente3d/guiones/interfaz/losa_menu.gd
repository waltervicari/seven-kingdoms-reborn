# Una placa de piedra de los menús: un tablero, un botón, una solapa. Es sombreadores/losa.gdshader a la medida. GPL-3.0-or-later. Parte de 7k-moderno.
class_name LosaMenu
extends ColorRect

const AIRE := 6.0              # lo que se agranda para la sombra, en puntos de 800 x 600

var _medida := []
var _medido := Rect2()
var _m := ArteMenus.material("losa")


func _init() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	material = _m
	_m.set_shader_parameter("piedra", ArteMenus.de("losa_menu"))
	_m.set_shader_parameter("relieve", ArteMenus.de("losa_menu_relieve"))


## Cómo es: radios, canto, alto, filete, sombra, tono, corrida (losa.gdshader).
func ser(que: Dictionary) -> LosaMenu:
	for k: String in que:
		_m.set_shader_parameter(k, que[k])
	return self


## De qué tamaño, en puntos, y cuánto mide un punto. La solapa va en las medidas del tablero. Se ubica sola en el padre, con el aire de la sombra afuera.
func medir(caja: Rect2, punto: float, solapa := Rect2()) -> void:
	if _medida == [caja, punto, solapa]:
		position = _medido.position
		return
	_medida = [caja, punto, solapa]
	var todo := caja.merge(solapa) if solapa.size.x > 0.0 else caja
	position = (todo.position - Vector2.ONE * AIRE) * punto
	size = (todo.size + Vector2.ONE * 2.0 * AIRE) * punto
	_medido = Rect2(position, size)
	var corre := Vector2.ONE * AIRE - todo.position
	_m.set_shader_parameter("medida", size)
	_m.set_shader_parameter("punto", punto)
	_m.set_shader_parameter("caja_a", _cuatro(caja, corre))
	_m.set_shader_parameter("caja_b", _cuatro(solapa, corre) if solapa.size.x > 0.0 else Vector4.ZERO)


static func _cuatro(r: Rect2, corre: Vector2) -> Vector4:
	return Vector4(r.position.x + corre.x, r.position.y + corre.y, r.end.x + corre.x, r.end.y + corre.y)
