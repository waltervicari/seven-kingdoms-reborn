# Antorcha: llama y luz cálida que titila. De día la llama se ve pero no ilumina: contra el sol, su luz sólo
# quema de rosa la piedra de al lado. El azar es de Godot, nunca el de la simulación.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name Antorcha
extends Node3D

## Cuánta noche hay, para todas las antorchas a la vez: 0 = pleno día, 1 = noche cerrada.
static var noche := 0.0:
	set(v):
		noche = v
		if v > SE_NOTA:
			for a: Antorcha in _duermen:
				a.set_process(true)
			_duermen.clear()
static var _duermen := {}            # las que se apagaron: de día no hay nada que hacer, y son más de cien

const SE_NOTA := 0.02

@export var energia := 0.35
## La de un incendio: también está en la calidad baja, donde las de adorno no alumbran.
var de_incendio := false

var _t := randf() * 10.0

@onready var _luz: OmniLight3D = $Luz


func _ready() -> void:
	_process(0.0)                    # si no, el primer cuadro sale con la luz de la escena prendida: un destello, a pleno día


func _process(delta: float) -> void:
	if noche <= SE_NOTA and is_inside_tree():
		set_process(false)
		_duermen[self] = true
	_luz.visible = noche > SE_NOTA and (de_incendio or Nivel3D.actual > Nivel3D.BAJA)      # apagada no cuesta nada, y de día no hay nada que titile
	if not _luz.visible:
		return
	_t += delta
	_luz.light_energy = noche * energia * (0.85 + 0.12 * sin(_t * 11.3) + 0.10 * sin(_t * 17.7 + 1.3) + 0.06 * sin(_t * 31.1))


func _exit_tree() -> void:
	_duermen.erase(self)


func _enter_tree() -> void:
	set_process(true)
