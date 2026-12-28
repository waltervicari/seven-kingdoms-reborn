# Un botón de los menús de piedra. La "forma" dice cuál: "piedra" (los de una hoja, que quedan hundidos si son lo elegido), "placa" (la de oro de «Comenzar»),
# "oscura" (la del idioma), "solapa", "casilla" (la de los objetivos) y "nada" (un texto que se toca). La espada es EspadaMenu.
# Se marca con el mouse o con las flechas del teclado. GPL-3.0-or-later. Parte de 7k-moderno.
class_name BotonMenu
extends Button

const TARDA := 0.12            # segundos en aclararse
const ORO := Color(0.98, 0.78, 0.26)

var _cuida := false
var clave := ""                # para que la prueba lo encuentre
var motivo := ""               # por qué no se puede, si está apagado
var letra := LetraMenu.new()
var marcado := false:          # con el teclado
	set(si):
		marcado = si
		queue_redraw()
		set_process(true)

var _forma := ""
var _aire := 5.0               # a cada lado de la letra, en uno de piedra
var _fondo: Control
var _punto := 1.0
var _al_tocar := Callable()
var _claro := 0.0
var _hundido := 0.0
var _color := Color.TRANSPARENT      # el del reino, en su botón
var _dibujo: Texture2D


func _init() -> void:
	focus_mode = FOCUS_NONE
	mouse_default_cursor_shape = CURSOR_POINTING_HAND
	for e in ["normal", "hover", "pressed", "hover_pressed", "disabled", "focus"]:
		add_theme_stylebox_override(e, StyleBoxEmpty.new())
	add_child(letra)
	for s: Signal in [mouse_entered, mouse_exited, button_down, button_up]:
		s.connect(set_process.bind(true))
	pressed.connect(func() -> void:
		if _al_tocar.is_valid():
			_al_tocar.call())


## texto, forma, tocar, clave, prendido, motivo, ayuda, color, dibujo; de la letra: estilo, renglones
func poner(d: Dictionary) -> void:
	clave = d.get("clave", "")
	_cuida = d.get("cuida", false)
	motivo = d.get("motivo", "")
	disabled = motivo != "" or d.get("apagado", false)
	_al_tocar = d.get("tocar", Callable())
	toggle_mode = d.has("prendido")
	if toggle_mode:
		set_pressed_no_signal(d.prendido)
	tooltip_text = d.get("ayuda", "")
	_color = d.get("color", Color.TRANSPARENT)
	_dibujo = d.get("dibujo")
	_aire = d.get("aire", 5.0)
	var forma: String = d.get("forma", "piedra")
	if forma != _forma:
		_forma = forma
		_vestir()
	letra.poner(d.get("texto", ""), d.get("estilo", {"placa": "oro", "oscura": "oro_chico", "solapa": "solapa"}.get(forma, "boton")), d.get("renglones", 1))
	set_process(true)
	queue_redraw()


func _vestir() -> void:
	if _fondo:
		_fondo.queue_free()
		_fondo = null
	if _forma in ["piedra", "casilla", "solapa"]:
		_fondo = LosaMenu.new()
	elif _forma in ["placa", "oscura"]:
		var t := TextureRect.new()
		t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		t.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		t.mouse_filter = MOUSE_FILTER_IGNORE
		_fondo = t
	if _fondo:
		_fondo.show_behind_parent = true
		add_child(_fondo)
		move_child(_fondo, 0)


## Lo ubica su hoja, y le dice cuánto mide un punto de 800 x 600.
func medir(punto: float) -> void:
	_punto = punto
	var t := size / punto
	if _fondo is LosaMenu:
		var azar := Vector2(hash(clave) % 284, hash(clave + "y") % 284)
		(_fondo as LosaMenu).ser({"corrida": azar}.merged({"solapa": {"radios": Vector2(5, 5), "canto": 3.0, "alto": 0.8, "sombra": 0.0, "tono": Color(0.935, 0.925, 0.90)},
				"casilla": {"radios": Vector2(1, 1), "canto": 2.4, "alto": 1.3, "filete": 0.7, "sombra": 0.0, "tono": Color(1.06, 1.06, 1.05)}}.get(_forma,
				{"radios": Vector2(1.6, 1.6), "canto": 3.4, "alto": 1.55, "filete": 0.95, "sombra": 0.0, "tono": Color(1.10, 1.10, 1.10)})))
		(_fondo as LosaMenu).medir(Rect2(Vector2.ZERO, t), punto)
	elif _fondo:                   # la imagen trae tres puntos de aire para su sombra
		_fondo.position = Vector2(-3, -3) * punto
		_fondo.size = size + Vector2(6, 6) * punto
	_medir_letra(t)
	set_process(true)


func _medir_letra(t: Vector2) -> void:
	var aire: float = {"placa": 13.0, "oscura": 9.0, "solapa": 14.0, "nada": 14.0 if letra.estilo == "solapa" else 0.0}.get(_forma, _aire)
	var a_la_izquierda := t.y * 0.95 + 4.0 if _dibujo else aire
	letra.position = Vector2(a_la_izquierda, 0) * _punto
	letra.size = Vector2(t.x - a_la_izquierda - aire, t.y) * _punto
	letra.entrar(letra.size, _punto)


func _process(delta: float) -> void:
	var va := 1.0 if (is_hovered() or marcado) and not disabled else 0.0
	var baja := 1.0 if button_pressed or (is_pressed() and not toggle_mode) else 0.0
	_claro = move_toward(_claro, va, delta / TARDA)
	_hundido = baja
	if _claro == va:
		set_process(false)
	_mostrar()


func _mostrar() -> void:
	if _fondo is LosaMenu:
		(_fondo as LosaMenu).ser({"brillo": _claro * (0.4 if button_pressed else 1.0), "hundida": _hundido if _forma == "piedra" else 1.0 if _forma == "casilla" else 0.0})
	elif _fondo:
		(_fondo as TextureRect).texture = ArteMenus.de({"placa": "placa", "oscura": "placa_oscura"}[_forma] + ("_hundida" if _hundido else ""))
		_fondo.modulate = Color.WHITE.lerp(Color(1.20, 1.16, 1.06), _claro)
	letra.position.y = (0.6 * _punto if _hundido and _forma in ["piedra", "placa", "oscura"] else 0.0)
	letra.modulate = Color(1, 1, 1, 0.5) if disabled else Color.WHITE.lerp(Color(1.12, 1.10, 1.0), _claro)


func _draw() -> void:
	var u := _punto
	if _color.a > 0.0:
		cuadro(self, Rect2(Vector2.ZERO, size).grow(-5.5 * u), _color, u)
	if _dibujo:
		var lado := size.y * 0.90
		draw_texture_rect(_dibujo, Rect2(Vector2(3.0 * u, (size.y - lado) / 2.0), Vector2.ONE * lado), false, Color(1, 1, 1).lerp(Color(1.15, 1.15, 1.1), _claro))
	if _forma == "casilla" and button_pressed:
		tilde(self, Rect2(Vector2.ZERO, size))
	if marcado:                    # adónde llegó el teclado
		var r := Rect2(Vector2.ZERO, size).grow(-1.2 * u if _forma in ["piedra", "solapa", "casilla"] else 1.5 * u)
		draw_rect(r, Color(0.25, 0.14, 0.02), false, 2.6 * u)
		draw_rect(r, ORO, false, 1.4 * u)


## Un esmalte del color de un reino, con su brillo
static func cuadro(en: CanvasItem, r: Rect2, color: Color, u: float) -> void:
	en.draw_rect(r.grow(1.0 * u), Color(0.08, 0.07, 0.06, 0.85))
	en.draw_rect(r, color)
	en.draw_colored_polygon([r.position, Vector2(r.end.x, r.position.y), r.position + Vector2(0, r.size.y)], Color(1, 1, 1, 0.13))
	en.draw_rect(Rect2(r.position, Vector2(r.size.x, 1.0 * u)), Color(1, 1, 1, 0.35))
	en.draw_rect(Rect2(r.position + Vector2(0, r.size.y - 1.4 * u), Vector2(r.size.x, 1.4 * u)), Color(0, 0, 0, 0.30))


## El tilde rojo, de pincel
static func tilde(en: CanvasItem, r: Rect2) -> void:
	var p := func(x: float, y: float) -> Vector2: return r.position + Vector2(x, y) * r.size
	en.draw_colored_polygon([p.call(0.20, 0.50), p.call(0.29, 0.42), p.call(0.43, 0.60), p.call(0.74, 0.12), p.call(0.88, 0.16), p.call(0.47, 0.86), p.call(0.40, 0.86)], Color(0.72, 0.13, 0.05))


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT and e.pressed:
		# Como en BotonInterfaz: el segundo de un doble clic es para el que recibió el primero, y no para la espada que salió abajo del mouse
		if e.double_click and BotonInterfaz._el_primero != [get_instance_id(), clave]:
			accept_event()
		elif _cuida and BotonInterfaz.es_para_otro([clave], BotonInterfaz.el_mouse):
			accept_event()
		else:
			BotonInterfaz.anotar([clave], BotonInterfaz.el_mouse)
		BotonInterfaz._el_primero = [get_instance_id(), clave]


func _make_custom_tooltip(que: String) -> Object:
	return TemaInterfaz.ayuda(que)
