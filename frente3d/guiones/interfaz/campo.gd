# Un renglón para escribir: el nombre, el número de mapa. Mientras se escribe, las teclas son suyas y no atajos de la partida.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name CampoInterfaz
extends LineEdit

var clave := ""                # para que la prueba lo encuentre
var bytes := 0                 # cuántos entran, en UTF-8, como en el juego: una letra con acento son dos
var _al_cambiar := Callable()


func _init() -> void:
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	custom_minimum_size.y = TemaInterfaz.BOTON_ALTO
	context_menu_enabled = false           # el de Godot está en inglés
	select_all_on_focus = true
	caret_blink = true
	add_theme_stylebox_override("normal", CajaPiedra.de("losa", Color(1.1, 1.08, 1.0), ["hueco"], 8))
	add_theme_stylebox_override("focus", TemaInterfaz.caja(Color.TRANSPARENT, TemaInterfaz.ORO, 2, 8, 4))
	add_theme_color_override("font_color", TemaInterfaz.TINTA)
	add_theme_color_override("font_placeholder_color", TemaInterfaz.TINTA_SUAVE)
	add_theme_color_override("caret_color", TemaInterfaz.TINTA_ROJA)
	add_theme_color_override("selection_color", TemaInterfaz.DORADO)
	text_changed.connect(_cambio)
	text_submitted.connect(func(_que: String) -> void: release_focus())


## texto, vacio (lo que se lee si no hay nada escrito), bytes, clave, cambiar (recibe lo escrito)
func poner(d: Dictionary) -> void:
	clave = d.get("clave", "")
	bytes = d.get("bytes", 0)
	placeholder_text = d.get("vacio", "")
	_al_cambiar = d.get("cambiar", Callable())
	if text != d.get("texto", "") and not has_focus():
		text = d.get("texto", "")


# Lo que no entra es lo último que se escribió, no el final
func _cambio(que: String) -> void:
	var donde := caret_column
	while bytes and que.to_utf8_buffer().size() > bytes:
		donde = maxi(donde - 1, 0)
		que = que.erase(donde)
	if que != text:
		text = que
		caret_column = donde
	if _al_cambiar.is_valid():
		_al_cambiar.call(que)
