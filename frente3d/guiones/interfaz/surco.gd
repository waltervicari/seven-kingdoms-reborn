# Una raya tallada en la piedra: la sombra, y abajo el labio que agarra la luz. GPL-3.0-or-later. Parte de 7k-moderno.
class_name SurcoInterfaz
extends Control


func _init() -> void:
	custom_minimum_size.y = 2
	mouse_filter = MOUSE_FILTER_IGNORE


func _draw() -> void:
	tallar(self, 0.0, size.x, size.y / 2.0)


static func tallar(en: CanvasItem, x1: float, x2: float, y: float, fuerza := 1.0) -> void:
	en.draw_rect(Rect2(x1, y - 0.8, x2 - x1, 0.9), Color(0.16, 0.11, 0.06, 0.62 * fuerza))
	en.draw_rect(Rect2(x1, y + 0.1, x2 - x1, 0.9), Color(1, 1, 0.97, 0.75 * fuerza))
