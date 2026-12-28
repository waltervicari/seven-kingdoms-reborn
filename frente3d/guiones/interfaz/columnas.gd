# Un renglón de una tabla del panel: textos en columnas. Si se puede elegir, es un botón que queda prendido.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name ColumnasInterfaz
extends Button

var clave := ""
var motivo := ""
var al_tocar := Callable()

const CARA := Vector2(34, 28)
const AIRE := 3.0              # de más a cada lado de la cara: su marco sale para afuera

var _caja := HBoxContainer.new()
var _cara: RetratoInterfaz
var _columnas: Array[Label] = []
var _letra := TemaInterfaz.NORMAL


## como: la variación del tema. "Dato", uno de varios en la misma losa: del alto de un renglón que no se toca, y el mismo margen
func _init(como := &"Renglon") -> void:
	var es_dato := como == &"Dato"
	theme_type_variation = como
	focus_mode = FOCUS_NONE
	size_flags_horizontal = SIZE_EXPAND_FILL
	_caja.mouse_filter = MOUSE_FILTER_IGNORE
	_caja.set_anchors_and_offsets_preset(PRESET_FULL_RECT, PRESET_MODE_MINSIZE, 0 if es_dato else 6)
	add_child(_caja)
	_caja.minimum_size_changed.connect(func() -> void: custom_minimum_size.y = _caja.get_combined_minimum_size().y + (0.0 if es_dato else 8.0))
	pressed.connect(func() -> void:
		if al_tocar.is_valid():
			al_tocar.call())


## textos: cada columna; anchos: 1 o menos, cuánto se estira; 0, lo que mida su texto; más, esos puntos. colores: uno por columna, o uno solo. cara: la de alguien,
## adelante. La primera columna se escribe más chica antes que cortarse
func poner(textos: Array, anchos: Array, colores: Array, elegible := false, prendido := false, tamano := TemaInterfaz.NORMAL, cara: Texture2D = null) -> void:
	if cara and _cara == null:
		_cara = RetratoInterfaz.new()
		_cara.custom_minimum_size = CARA + Vector2(2.0 * AIRE, 0)
		_caja.add_child(_cara)
		_caja.move_child(_cara, 0)
	if _cara:
		_cara.texture = cara
		_cara.visible = cara != null
	while _columnas.size() < textos.size():
		var l := TemaInterfaz.letrero()
		l.clip_text = _columnas.is_empty()
		_caja.add_child(l)
		_columnas.append(l)
	_letra = tamano
	for k in textos.size():
		var l := _columnas[k]
		l.text = str(textos[k])
		l.size_flags_horizontal = SIZE_EXPAND_FILL if anchos[k] > 0.0 and anchos[k] <= 1.0 else SIZE_FILL
		l.size_flags_stretch_ratio = maxf(anchos[k], 0.01)
		l.custom_minimum_size.x = anchos[k] if anchos[k] > 1.0 else 0.0
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT if k == 0 else HORIZONTAL_ALIGNMENT_RIGHT
		if k:
			l.add_theme_font_size_override("font_size", tamano)
		l.add_theme_color_override("font_color", TemaInterfaz.en_piedra(colores[mini(k, colores.size() - 1)]))
	if not _columnas[0].resized.is_connected(_achicar):
		_columnas[0].resized.connect(_achicar)
	_achicar()
	flat = not elegible
	mouse_filter = MOUSE_FILTER_STOP if elegible else MOUSE_FILTER_PASS if tooltip_text else MOUSE_FILTER_IGNORE
	toggle_mode = elegible
	if elegible:
		set_pressed_no_signal(prendido)


func _achicar() -> void:
	var l := _columnas[0]
	var t := _letra
	while t > TemaInterfaz.CHICA - 3 and l.size.x > 1.0 and TemaInterfaz.titulos().get_string_size(l.text, HORIZONTAL_ALIGNMENT_LEFT, -1, t).x > l.size.x - 1.0:
		t -= 1
	if l.get_theme_font_size("font_size") != t:
		l.add_theme_font_size_override("font_size", t)


func _make_custom_tooltip(que: String) -> Object:
	return TemaInterfaz.ayuda(que)
