# La lluvia, la del tiempo y la que hace caer un dios: rayas sobre la pantalla, abajo de los paneles, como en el 2D (Rain, ORAIN*.cpp).
# Simple a propósito: la de verdad, con el suelo mojado, es de "efectos y clima" (G-08). GPL-3.0-or-later. Parte de 7k-moderno.
class_name LluviaInterfaz
extends Control

const POR_PUNTO := 60          # gotas por cada punto de lluvia: van de 0 a 12
const CAE := 1500.0            # píxeles por segundo
const TARDA := 1.5             # segundos en empezar o en parar del todo

var fuerza := 0.0              # la que se ve, de 0 a 12

var _hora := 0.0


func _init() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)


## cuanta: estado().lluvia. En pausa las gotas quedan quietas.
func mirar(cuanta: int, delta: float, anda: bool) -> void:
	var habia := fuerza > 0.0
	fuerza = move_toward(fuerza, cuanta, 12.0 / TARDA * delta)
	if anda:
		_hora += delta
	if fuerza > 0.0 or habia:
		queue_redraw()


func _draw() -> void:
	for capa in 2:                 # las de cerca, más largas, más rápidas y más claras
		var largo := 34.0 if capa else 20.0
		var va := Vector2(-0.16, 1.0) * CAE * (1.0 if capa else 0.7)
		var rayas := PackedVector2Array()
		for k in int(fuerza * POR_PUNTO / 2.0):
			var azar := Vector2(fposmod(k * 0.754877 + capa * 0.31, 1.0), fposmod(k * 0.569840 + k * k * 0.0137, 1.0))
			var p := (azar * size + va * _hora).posmodv(size + Vector2(0, largo)) - Vector2(0, largo)
			rayas.append_array([p, p + va.normalized() * largo])
		if rayas:
			draw_multiline(rayas, Color(0.85, 0.90, 0.97, 0.50 if capa else 0.32), 1.8 if capa else 1.2, true)
