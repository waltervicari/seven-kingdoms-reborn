# Arriba del panel: el color del reino, el retrato, el nombre y qué es. GPL-3.0-or-later. Parte de 7k-moderno.
class_name EncabezadoInterfaz
extends HBoxContainer

const COSA := Vector2(30, 30)        # un bien, que no lleva marco

var tocar := Callable()

var al_lado: PiezasInterfaz          # abajo del nombre, a la derecha de la cara

var _color := ColorRect.new()
var _marco := MarginContainer.new()
var _retrato := RetratoInterfaz.new()
var _vivo := RetratoVivo.new(_retrato)
var _nombre := TemaInterfaz.letrero("", TemaInterfaz.GRANDE, TemaInterfaz.LETRA, true)
var _que := TemaInterfaz.letrero("", TemaInterfaz.NORMAL, TemaInterfaz.LETRA_SUAVE)


func _init() -> void:
	mouse_filter = MOUSE_FILTER_STOP
	mouse_default_cursor_shape = CURSOR_POINTING_HAND
	add_theme_constant_override("separation", 10)
	_color.custom_minimum_size = Vector2(8, 34)
	_color.mouse_filter = MOUSE_FILTER_IGNORE
	_color.draw.connect(func() -> void: BotonMenu.cuadro(_color, Rect2(Vector2.ZERO, _color.size), _color.color, 1.0))      # un esmalte, engarzado
	add_child(_color)
	_marco.mouse_filter = MOUSE_FILTER_IGNORE
	_marco.size_flags_vertical = SIZE_SHRINK_CENTER
	for lado in ["left", "top", "right", "bottom"]:
		_marco.add_theme_constant_override("margin_" + lado, int(RetratoInterfaz.MARCO))
	_marco.add_child(_retrato)
	_retrato.add_child(_vivo)
	add_child(_marco)
	var v := VBoxContainer.new()
	v.mouse_filter = MOUSE_FILTER_IGNORE
	v.size_flags_horizontal = SIZE_EXPAND_FILL
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_theme_constant_override("separation", 0)
	add_child(v)
	for l: Label in [_que, _nombre]:
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		v.add_child(l)
	var abajo := VBoxContainer.new()
	abajo.mouse_filter = MOUSE_FILTER_IGNORE
	v.add_child(abajo)
	al_lado = PiezasInterfaz.new(abajo)
	_nombre.custom_minimum_size.y = TemaInterfaz.titulos().get_height(TemaInterfaz.GRANDE)
	_nombre.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_nombre.resized.connect(_achicar)
	_que.resized.connect(_achicar_que)


## Si hay lugar al costado: la barra de vida va ahí.
func con_cara() -> bool:
	return _marco.visible and _retrato.enmarcado


## vivo: el video del retrato, si tiene. Se mueve sólo acá: en las listas y en los informes, los mismos retratos están quietos.
func poner(nombre: String, que: String, color: Color, dibujo: Texture2D, vivo := "") -> void:
	_nombre.text = nombre
	_que.text = que
	_que.visible = que != ""
	_color.color = color
	_retrato.texture = dibujo
	_vivo.poner(vivo)
	_marco.visible = dibujo != null
	al_lado.empezar()
	if dibujo:
		_retrato.enmarcado = dibujo.has_meta(&"retrato")
		_retrato.custom_minimum_size = RetratoInterfaz.HUECO if _retrato.enmarcado else COSA
	if not con_cara():
		al_lado.terminar()
	_achicar()
	_achicar_que()


# Sin retrato, un nombre largo ("Mercado 2 de KwaKhandempemvu") se escribe más chico antes que ocupar otro renglón, que bajaría los botones. Al
# lado de un retrato, dos renglones entran. El ancho no depende del alto, porque la barra tiene siempre su lugar (G-29)
func _achicar() -> void:
	var tamano := TemaInterfaz.GRANDE
	while tamano > TemaInterfaz.NORMAL and not _marco.visible and _nombre.size.x > 0.0 \
			and TemaInterfaz.titulos().get_string_size(_nombre.text, HORIZONTAL_ALIGNMENT_LEFT, -1, tamano).x > _nombre.size.x - 1.0:
		tamano -= 1
	if _nombre.get_theme_font_size("font_size") != tamano:
		_nombre.add_theme_font_size_override("font_size", tamano)


# «Normannen · Wissenschaftler»: un poco más chico antes que en dos renglones, que bajarían los botones
func _achicar_que() -> void:
	var tamano := TemaInterfaz.NORMAL
	while tamano > TemaInterfaz.CHICA - 3 and _que.size.x > 0.0 and get_theme_default_font().get_string_size(_que.text, HORIZONTAL_ALIGNMENT_LEFT, -1, tamano).x > _que.size.x - 1.0:
		tamano -= 1
	if _que.get_theme_font_size("font_size") != tamano:
		_que.add_theme_font_size_override("font_size", tamano)


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT and tocar.is_valid():
		tocar.call()
		accept_event()
