# Un renglón de las noticias: color del reino, fecha y texto. Tocarlo lleva la cámara al lugar. GPL-3.0-or-later. Parte de 7k-moderno.
class_name NoticiaInterfaz
extends Button

const FECHA := Color(0.16, 0.11, 0.065)

var al_tocar := Callable()

var _caja := HBoxContainer.new()
var _color := ColorRect.new()
var _fecha := TemaInterfaz.letrero("", TemaInterfaz.CHICA, FECHA)
var _dice := TemaInterfaz.letrero("", TemaInterfaz.CHICA + 1)


func _init() -> void:
	focus_mode = FOCUS_NONE
	flat = true
	_caja.mouse_filter = MOUSE_FILTER_IGNORE
	_caja.set_anchors_and_offsets_preset(PRESET_FULL_RECT, PRESET_MODE_MINSIZE, 3)
	add_child(_caja)
	_color.custom_minimum_size = Vector2(10, 10)
	_color.size_flags_vertical = SIZE_SHRINK_CENTER
	_color.mouse_filter = MOUSE_FILTER_IGNORE
	_caja.add_child(_color)
	_fecha.custom_minimum_size.x = 92
	_caja.add_child(_fecha)
	_dice.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_dice.size_flags_horizontal = SIZE_EXPAND_FILL
	_caja.add_child(_dice)
	_caja.minimum_size_changed.connect(func() -> void: custom_minimum_size.y = _caja.get_combined_minimum_size().y + 6.0)
	pressed.connect(func() -> void:
		if al_tocar.is_valid():
			al_tocar.call())


func poner(fecha: String, dice: String, color: Color, importante: bool, ayuda: String) -> void:
	_fecha.text = fecha
	_dice.text = dice
	_dice.add_theme_color_override("font_color", TemaInterfaz.TINTA if importante else TemaInterfaz.TINTA_SUAVE)
	_color.color = color
	tooltip_text = ayuda
	mouse_filter = MOUSE_FILTER_STOP if ayuda else MOUSE_FILTER_IGNORE
