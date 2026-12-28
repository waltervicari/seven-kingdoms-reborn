# Las lecciones del 2D, en su orden, con de qué trata cada una. Cada una empieza su propia partida; el texto, por páginas, lo muestra leccion.gd.
# No llevan nombre ni opciones de quien juega, como en el 2D. GPL-3.0-or-later. Parte de 7k-moderno.
class_name MenuLecciones
extends MenuParaElegir


func _leer() -> Array[PackedStringArray]:
	var r: Array[PackedStringArray] = []
	for l in _menu.i.sim.lecciones().split("\n", false):
		r.append(l.split("\t"))
	return r


func _lugares() -> Dictionary:
	return {"texto": Rect2(43, 194, 727, 68), "lista": Rect2(30, 290, 741, 220), "empezar": Vector2(170, 533), "volver": Vector2(465, 533)}


func _de_que_se_trata() -> String:
	return _menu.i.sim.lecciones(fila()[0])


func _de_la_foto() -> String:
	return "T"


func _opciones() -> Dictionary:
	return {"leccion": fila()[0]}
