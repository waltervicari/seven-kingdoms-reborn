# Un renglón de una lista de piedra: varias columnas, un color de reino o una casilla (vacía, con una raya o con su tilde). El elegido queda hundido, y dos clics
# lo empiezan, como en el 2D. GPL-3.0-or-later. Parte de 7k-moderno.
class_name RenglonMenu
extends BotonMenu

const FORMA := {"radios": Vector2(1, 1), "canto": 2.6, "alto": 1.2, "filete": 0.8, "sombra": 0.0, "tono": Color(1.06, 1.06, 1.055)}

var _columnas: Array[LetraMenu] = []
var _lugares := []
var _al_doble := Callable()
var _marca := -1               # la casilla: 0 vacía, 1 con una raya, 2 con el tilde; -1, no lleva
var _lugar_marca := Rect2()
var _lugar_color := Rect2()


## Además de lo de BotonMenu: columnas, [[texto, Rect2 en puntos desde el renglón, estilo, lado]...]; doble; marca y lugar_marca; lugar_color
func poner(d: Dictionary) -> void:
	super(d.merged({"forma": "renglon"}, true))
	letra.visible = false
	var cs: Array = d.get("columnas", [])
	while _columnas.size() < cs.size():
		var l := LetraMenu.new()
		add_child(l)
		_columnas.append(l)
	_lugares = []
	for k in _columnas.size():
		_columnas[k].visible = k < cs.size()
		if k < cs.size():
			_columnas[k].poner(cs[k][0], cs[k][2], 1, cs[k][3] if cs[k].size() > 3 else HORIZONTAL_ALIGNMENT_LEFT)
			_columnas[k].sola = false
			_lugares.append(cs[k][1])
	_al_doble = d.get("doble", Callable())
	_marca = d.get("marca", -1)
	_lugar_marca = d.get("lugar_marca", Rect2())
	_lugar_color = d.get("lugar_color", Rect2())
	var vacio := clave == ""       # uno de los que sólo completan la lista
	mouse_filter = MOUSE_FILTER_IGNORE if vacio else MOUSE_FILTER_PASS      # la rueda es de la lista


func _vestir() -> void:
	if _fondo == null:
		_fondo = LosaMenu.new()
		_fondo.show_behind_parent = true
		add_child(_fondo)
		move_child(_fondo, 0)


func medir(punto: float) -> void:
	_punto = punto
	(_fondo as LosaMenu).ser({"corrida": Vector2(hash(clave) % 284, hash(clave + "y") % 284)}.merged(FORMA)).medir(Rect2(Vector2.ZERO, size / punto), punto)
	for k in _lugares.size():
		_columnas[k].position = _lugares[k].position * punto
		_columnas[k].size = _lugares[k].size * punto
		_columnas[k].entrar(_columnas[k].size, punto)
	set_process(true)
	queue_redraw()


func _mostrar() -> void:
	(_fondo as LosaMenu).ser({"brillo": _claro * (0.4 if button_pressed else 1.0), "hundida": 0.75 if button_pressed else 0.0})


func _draw() -> void:
	var u := _punto
	if _lugar_color.has_area():
		cuadro(self, Rect2(_lugar_color.position * u, _lugar_color.size * u), _color, u)
	if _marca >= 0:
		var r := Rect2(_lugar_marca.position * u, _lugar_marca.size * u)
		draw_rect(r, Color(0.16, 0.14, 0.12))
		draw_rect(r.grow(-1.0 * u), Color(0.62, 0.58, 0.53))
		draw_rect(Rect2(r.position + Vector2.ONE * 2.0 * u, r.size - Vector2.ONE * 3.0 * u), Color(0.90, 0.88, 0.83))
		if _marca == 1:
			draw_rect(Rect2(r.position + r.size * Vector2(0.24, 0.42), r.size * Vector2(0.56, 0.20)), Color(0.30, 0.27, 0.24))
		elif _marca == 2:
			tilde(self, r)


func _gui_input(e: InputEvent) -> void:
	var b := e as InputEventMouseButton
	if b and b.button_index == MOUSE_BUTTON_LEFT and b.pressed and b.double_click and BotonInterfaz._el_primero == [get_instance_id(), clave] and _al_doble.is_valid():
		accept_event()
		_al_doble.call_deferred()
		return
	super(e)
