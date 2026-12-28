# Que dos edificios iguales, uno al lado del otro, no sean la misma copia: según el casillero, cambia de lugar las cosas sueltas del modelo, o las saca. Lo
# usa el mercado: el camello, el carro y los toneles. Va como un nodo más de la escena, al lado de Modelo; no pide nada a la raíz ni toca lo demás.
# La tabla la escribe el guion del modelo (arte/edificios/mercado.py), que cuida que nada se pise. El mismo casillero da siempre lo mismo.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name Variantes3D
extends Node

## Una por variante: nodo -> (este, sur, giro en grados), con el origen en el centro de la huella. El nodo que falta en la suya no se ve, pero tiene que
## estar en la primera, que es como viene el modelo.
@export var variantes: Array[Dictionary] = []

## La que le tocó, o -1 si todavía no se sabe dónde está.
var cual := -1


func _ready() -> void:
	# el modelo de lejos de una obra recién se arma cuando se termina
	get_parent().child_entered_tree.connect(func(n: Node) -> void:
		if n.name == "Lejos" and cual >= 0:
			_acomodar(n))
	_elegir.call_deferred()      # el juego le da el lugar después de sumarla a la escena


func _elegir() -> void:
	if variantes.is_empty() or not is_inside_tree():
		return
	var donde := (get_parent() as Node3D).global_position
	cual = de(donde.x, donde.z, variantes.size())
	for n in ["Modelo", "Lejos"]:
		if get_parent().has_node(n):
			_acomodar(get_parent().get_node(n))


## Los vecinos quedan a tres o cuatro casilleros. Con cuatro variantes, al lado y atrás tocan siempre distintas; en diagonal, la mitad de las veces.
static func de(x: float, z: float, cuantas: int) -> int:
	return posmod(4 * floori(x) + 3 * floori(z), 8 * cuantas) / 8


func _acomodar(modelo: Node) -> void:
	for nombre: String in variantes[0]:
		var n := modelo.get_node_or_null(nombre) as Node3D
		if n == null:
			push_error("no está «", nombre, "» en ", modelo.get_path())
			continue
		n.visible = variantes[cual].has(nombre)
		if n.visible:
			var v: Vector3 = variantes[cual][nombre]
			n.position = Vector3(v.x, n.position.y, v.y)
			n.rotation_degrees.y = v.z
