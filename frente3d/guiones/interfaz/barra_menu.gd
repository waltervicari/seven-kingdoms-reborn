# La barra de oro de una lista de los menús de piedra: el tramo se arrastra, las flechas corren un renglón y un toque en la canaleta, una página. Si todo entra,
# el tramo la llena, como en el 2D (SlideVBar). GPL-3.0-or-later. Parte de 7k-moderno.
class_name BarraMenu
extends Control

const ANCHO := 15.0            # puntos de 800 x 600
const FLECHA := 16.0

var corre: ScrollContainer     # lo que mueve
var paso := 40.0               # un renglón, en la pantalla

var _punto := 1.0
var _canal := LosaMenu.new()
var _de := -1.0                # arrastrando: a qué distancia de la punta del tramo se lo agarró
var _visto := Vector3.ZERO


func _init() -> void:
	mouse_default_cursor_shape = CURSOR_POINTING_HAND
	_canal.show_behind_parent = true
	_canal.ser({"radios": Vector2(1, 1), "canto": 2.0, "alto": 1.0, "hundida": 1.0, "sombra": 0.0, "tono": Color(0.24, 0.23, 0.22)})
	add_child(_canal)
	mouse_entered.connect(queue_redraw)
	mouse_exited.connect(queue_redraw)


func medir(punto: float) -> void:
	_punto = punto
	_canal.medir(Rect2(0, FLECHA - 1.0, ANCHO, size.y / punto - 2.0 * FLECHA + 2.0), punto)
	queue_redraw()


func _process(_delta: float) -> void:
	var v := Vector3(corre.scroll_vertical, _todo(), size.y)
	if v != _visto:
		_visto = v
		queue_redraw()


func _todo() -> float:
	return maxf((corre.get_child(0) as Control).size.y, corre.size.y)


## Desde dónde y cuánto mide el tramo, en la pantalla
func _tramo() -> Vector2:
	var f := FLECHA * _punto
	var hay := size.y - 2.0 * f
	var mide := maxf(hay * corre.size.y / _todo(), 14.0 * _punto)
	var sobra := _todo() - corre.size.y
	return Vector2(f + (hay - mide) * (corre.scroll_vertical / sobra if sobra > 0.5 else 0.0), mide)


func _draw() -> void:
	var u := _punto
	var claro := Color(1.14, 1.12, 1.05) if get_global_rect().has_point(get_global_mouse_position()) or _de >= 0.0 else Color.WHITE
	for k in 2:                    # las imágenes traen un punto de aire
		draw_texture_rect(ArteMenus.de(["flecha_arriba", "flecha_abajo"][k]), Rect2(Vector2(-1, -1 + k * (size.y / u - FLECHA)) * u, Vector2(ANCHO + 2, FLECHA + 2) * u), false, claro)
	var t := _tramo()
	var img := ArteMenus.de("barra")
	var tt := img.get_size()
	var punta := 6.0               # lo que no se estira, en puntos
	var en := punta / 47.0 * tt.y
	var x := -u
	var w := (ANCHO + 2) * u
	var y := t.x - u
	var h := t.y + 2.0 * u
	draw_texture_rect_region(img, Rect2(x, y, w, punta * u), Rect2(0, 0, tt.x, en), claro)
	draw_texture_rect_region(img, Rect2(x, y + punta * u, w, h - 2.0 * punta * u), Rect2(0, en, tt.x, tt.y - 2.0 * en), claro)
	draw_texture_rect_region(img, Rect2(x, y + h - punta * u, w, punta * u), Rect2(0, tt.y - en, tt.x, en), claro)


func _gui_input(e: InputEvent) -> void:
	var b := e as InputEventMouseButton
	if b and b.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN] and b.pressed:
		corre.scroll_vertical += roundi(paso * (1 if b.button_index == MOUSE_BUTTON_WHEEL_DOWN else -1))
		accept_event()
	elif b and b.button_index == MOUSE_BUTTON_LEFT:
		var t := _tramo()
		var y := b.position.y
		if not b.pressed:
			_de = -1.0
		elif y < FLECHA * _punto or y > size.y - FLECHA * _punto:
			corre.scroll_vertical += roundi(paso) * (-1 if y < FLECHA * _punto else 1)
		elif y >= t.x and y <= t.x + t.y:
			_de = y - t.x
		else:
			corre.scroll_vertical += roundi(corre.size.y) * (-1 if y < t.x else 1)
		accept_event()
	elif e is InputEventMouseMotion and _de >= 0.0:
		var f := FLECHA * _punto
		var libre := size.y - 2.0 * f - _tramo().y
		if libre > 0.5:
			corre.scroll_vertical = roundi((e.position.y - _de - f) / libre * (_todo() - corre.size.y))
		accept_event()
	queue_redraw()
