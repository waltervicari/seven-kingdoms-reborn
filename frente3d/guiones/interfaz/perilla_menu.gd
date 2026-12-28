# Un volumen o una velocidad: la canaleta y la perilla de oro del 2D (SlideBar). Se arrastra, se toca o, marcada con el teclado, se corre con las flechas. De 0 a
# "hasta", de a "paso"; una flecha corre "salto".
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name PerillaMenu
extends BotonMenu

const LADO := 24.0             # de la perilla, en puntos

var valor := 0
var hasta := 100
var paso := 5
var salto := 10
var _al_mover := Callable()
var _agarrada := false


func poner(d: Dictionary) -> void:
	super(d.merged({"forma": "perilla", "texto": ""}, true))
	valor = d.valor
	hasta = d.get("hasta", 100)
	paso = d.get("paso", 5)
	salto = d.get("salto", 10)
	_al_mover = d.mover
	queue_redraw()


func _vestir() -> void:
	if _fondo == null:
		_fondo = LosaMenu.new()
		_fondo.show_behind_parent = true
		add_child(_fondo)


func medir(punto: float) -> void:
	_punto = punto
	(_fondo as LosaMenu).ser({"radios": Vector2(3, 3), "canto": 3.4, "alto": 1.5, "hundida": 1.0, "sombra": 0.0, "tono": Color(0.22, 0.21, 0.20)}).medir(Rect2(0, size.y / punto / 2.0 - 7.5, size.x / punto, 15.0), punto)
	queue_redraw()


func _mostrar() -> void:
	queue_redraw()


func ajustar(a: int) -> void:
	a = clampi(roundi(a / float(paso)) * paso, 0, hasta)
	if a != valor:
		valor = a
		_al_mover.call(a)
		queue_redraw()


func _draw() -> void:
	var u := _punto
	var x := (LADO / 2.0 + (size.x / u - LADO) * valor / float(hasta)) * u
	var r := Rect2(Vector2(x, size.y / 2.0) - Vector2.ONE * (LADO / 2.0 + 3.0) * u, Vector2.ONE * (LADO + 6.0) * u)
	draw_texture_rect(ArteMenus.de("perilla"), r, false, Color.WHITE.lerp(Color(1.2, 1.16, 1.06), _claro))
	if marcado:
		draw_arc(r.get_center(), (LADO / 2.0 + 1.5) * u, 0, TAU, 48, ORO, 1.6 * u, true)


func _gui_input(e: InputEvent) -> void:
	var b := e as InputEventMouseButton
	if b and b.button_index == MOUSE_BUTTON_LEFT:
		_agarrada = b.pressed
	if _agarrada and e is InputEventMouse:
		ajustar(roundi((e.position.x / _punto - LADO / 2.0) / (size.x / _punto - LADO) * hasta))
		accept_event()
