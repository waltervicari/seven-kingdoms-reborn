# Un texto de los menús de piedra: grabado en negro, o de oro en relieve, con los mismos estilos, tamaños y mayúsculas que LabelText.cpp en el 2D. Se achica
# hasta entrar en su lugar; nunca por debajo de lo que se lee. GPL-3.0-or-later. Parte de 7k-moderno.
class_name LetraMenu
extends Label

const JUNTOS := 0.17           # cuánto se arriman dos renglones, por el tamaño de la letra: como en los carteles del 2D
const JUSTO := 0.97            # del ancho: midiendo hasta el último punto, a veces Label parte igual, y el segundo renglón no entra
const EN_UNO := 0.88           # cuánto se puede achicar para que entre en un renglón solo; un botón, más
const MINIMA := TemaInterfaz.CHICA      # en una pantalla de 1080

# tam: en puntos de 800 x 600. angosta, negra, abierta: ver ArteMenus.letra. sombra: [color, dx, dy], en décimas de punto
const ESTILOS := {
	"espada": {"tam": 24.0, "angosta": 0.88, "negra": 0.50, "abierta": 3, "mayusculas": true, "color": Color(0.055, 0.055, 0.085), "sombra": [Color(1, 1, 1, 0.55), 5, 6]},
	"boton": {"tam": 15.6, "angosta": 0.92, "negra": 0.60, "abierta": 0, "en_uno": 0.76, "color": Color(0.045, 0.035, 0.03), "sombra": [Color(1, 1, 1, 0.45), 4, 5]},
	"rotulo": {"tam": 15.6, "angosta": 0.92, "negra": 0.60, "abierta": 0, "color": Color(0.045, 0.035, 0.03), "sombra": [Color(1, 1, 1, 0.35), 4, 5]},
	"solapa": {"tam": 18.0, "angosta": 0.92, "negra": 0.60, "abierta": 0, "color": Color(0.045, 0.035, 0.03), "sombra": [Color(1, 1, 1, 0.40), 4, 5]},
	"encabezado": {"tam": 21.0, "angosta": 0.92, "negra": 0.60, "abierta": 0, "color": Color(0.045, 0.035, 0.03), "sombra": [Color(1, 1, 1, 0.40), 4, 5]},
	"titulo": {"tam": 25.0, "angosta": 0.95, "negra": 0.75, "abierta": 0, "mayusculas": true, "color": Color(0.80, 0.60, 0.13), "sombra": [Color(0.05, 0.035, 0.01, 0.95), 11, 13], "tallada": true},
	"oro": {"tam": 23.0, "angosta": 0.98, "negra": 0.55, "abierta": 5, "mayusculas": true, "color": Color(0.96, 0.78, 0.22), "sombra": [Color(0.10, 0.075, 0.03, 0.95), 11, 13], "tallada": true},
	"oro_chico": {"tam": 17.0, "angosta": 0.96, "negra": 0.40, "abierta": 3, "mayusculas": true, "color": Color(0.96, 0.80, 0.30), "sombra": [Color(0, 0, 0, 0.9), 9, 10], "tallada": true},
	"derechos": {"tam": 22.0, "angosta": 0.94, "negra": 0.35, "abierta": 1, "color": Color(0.95, 0.76, 0.24), "sombra": [Color(0, 0, 0, 0.95), 11, 13], "tallada": true},
	"version": {"tam": 12.5, "angosta": 1.0, "negra": 0.35, "abierta": 0, "color": Color(0.90, 0.88, 0.84), "sombra": [Color(0, 0, 0, 0.95), 7, 8]},
	"nota": {"tam": 14.5, "angosta": 0.95, "negra": 0.35, "abierta": 0, "color": Color(0.96, 0.84, 0.48), "sombra": [Color(0, 0, 0, 0.9), 7, 8]},
	"parte": {"tam": 15.5, "angosta": 0.92, "negra": 0.70, "abierta": 0, "color": Color(0.44, 0.10, 0.03), "sombra": [Color(1, 1, 1, 0.40), 4, 5]},
	"tecla": {"tam": 13.4, "angosta": 0.92, "negra": 0.45, "abierta": 0, "color": Color(0.045, 0.035, 0.03), "sombra": [Color(1, 1, 1, 0.35), 4, 5]},
	"renglon": {"tam": 17.0, "angosta": 0.94, "negra": 0.60, "abierta": 0, "color": Color(0.045, 0.035, 0.03), "sombra": [Color(1, 1, 1, 0.40), 4, 5]},
	"renglon_chico": {"tam": 13.0, "angosta": 0.96, "negra": 0.45, "abierta": 0, "color": Color(0.10, 0.08, 0.07), "sombra": [Color(1, 1, 1, 0.35), 4, 5]},
	"prosa": {"tam": 15.5, "angosta": 0.98, "negra": 0.40, "abierta": 0, "color": Color(0.12, 0.075, 0.04), "sombra": [Color(1, 1, 1, 0.35), 4, 5]},
	"cartel": {"tam": 36.0, "angosta": 1.0, "negra": 0.0, "derecha": true, "abierta": 0, "color": Color(0.98, 0.86, 0.20), "sombra": [Color(0.04, 0.03, 0.02, 0.95), 16, 18], "tallada": true},
	"cartel_grande": {"tam": 48.0, "angosta": 1.0, "negra": 0.0, "derecha": true, "abierta": 2, "mayusculas": true, "color": Color(0.90, 0.66, 0.14), "sombra": [Color(0.04, 0.03, 0.02, 0.95), 18, 20], "tallada": true},
	"ficha": {"tam": 15.5, "angosta": 0.94, "negra": 0.45, "abierta": 0, "color": Color(0.96, 0.80, 0.30), "sombra": [Color(0, 0, 0, 0.9), 8, 9]},
	"ficha_valor": {"tam": 15.0, "angosta": 0.94, "negra": 0.35, "abierta": 0, "color": Color(0.93, 0.89, 0.80), "sombra": [Color(0, 0, 0, 0.9), 8, 9]},
	"ficha_titulo": {"tam": 20.0, "angosta": 0.94, "negra": 0.55, "abierta": 0, "color": Color(0.98, 0.80, 0.30), "sombra": [Color(0, 0, 0, 0.95), 9, 11], "tallada": true},
	"lamina_clara": {"tam": 17.0, "junto": 0.0, "angosta": 0.94, "negra": 0.62, "abierta": 0, "color": Color(0.03, 0.03, 0.04), "sombra": [Color(1, 1, 1, 0.75), 5, 6]},
	"lamina_oscura": {"tam": 17.0, "junto": 0.0, "angosta": 0.94, "negra": 0.45, "abierta": 0, "color": Color(0.97, 0.95, 0.90), "sombra": [Color(0, 0, 0, 0.95), 8, 9]},
	"puesto": {"tam": 18.0, "angosta": 0.92, "negra": 0.45, "abierta": 0, "mayusculas": true, "color": Color(0.98, 0.80, 0.24), "sombra": [Color(0, 0, 0, 0.95), 9, 11], "tallada": true},
	"nombre": {"tam": 18.0, "angosta": 0.92, "negra": 0.35, "abierta": 0, "color": Color(0.93, 0.89, 0.80), "sombra": [Color(0, 0, 0, 0.95), 9, 11]},
	"firma": {"tam": 28.0, "angosta": 0.94, "negra": 0.55, "abierta": 0, "color": Color(0.98, 0.80, 0.24), "sombra": [Color(0, 0, 0, 0.95), 11, 13], "tallada": true},
	"version_nuestra": {"tam": 14.5, "angosta": 1.0, "negra": 0.5, "abierta": 0, "color": Color(0.96, 0.94, 0.90), "sombra": [Color(0, 0, 0, 0.95), 7, 8]},
	"basado": {"tam": 10.5, "angosta": 1.0, "negra": 0.35, "abierta": 0, "color": Color(0.84, 0.82, 0.78), "sombra": [Color(0, 0, 0, 0.95), 7, 8]},
	"enlace": {"tam": 19.0, "angosta": 0.94, "negra": 0.35, "abierta": 0, "color": Color(0.62, 0.80, 0.98), "sombra": [Color(0, 0, 0, 0.95), 9, 11], "subrayada": true},
	"seccion": {"tam": 26.0, "angosta": 0.94, "negra": 0.55, "abierta": 1, "mayusculas": true, "color": Color(0.98, 0.80, 0.24), "sombra": [Color(0, 0, 0, 0.95), 11, 13], "tallada": true},
}

var estilo := ""
var renglones := 1
var tamano := 0
var sola := true               # no comparte la letra con otras: ver HojaMenu._igualar

var _natural := 0              # lo más grande que entra
var _medida := []              # con qué se midió: si no cambió nada, no se vuelve a medir
var _en := Vector2.ZERO
var _punto := 1.0


func _init() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	clip_text = true               # así no pide lugar: el suyo es fijo
	vertical_alignment = VERTICAL_ALIGNMENT_CENTER


## Lo que dice, cómo se escribe, en cuántos renglones como mucho y de qué lado.
func poner(que: String, cual: String, cuantos := 1, lado := HORIZONTAL_ALIGNMENT_CENTER) -> void:
	text = que
	renglones = cuantos
	horizontal_alignment = lado
	autowrap_mode = TextServer.AUTOWRAP_WORD_SMART if cuantos > 1 else TextServer.AUTOWRAP_OFF
	if cual == estilo:
		return
	estilo = cual
	var e: Dictionary = ESTILOS[cual]
	uppercase = e.get("mayusculas", false)
	add_theme_font_override("font", ArteMenus.letra(e.angosta, e.negra, e.abierta, e.get("derecha", false)))
	add_theme_color_override("font_color", e.color)
	add_theme_color_override("font_shadow_color", e.sombra[0])
	material = ArteMenus.material("letra_tallada") if e.get("tallada", false) else null


## Lo más grande que entra en ese lugar. punto: cuánto mide uno de 800 x 600.
func entrar(lugar: Vector2, punto: float) -> int:
	var es := [text, estilo, renglones, lugar, punto]
	if es != _medida:
		_medida = es
		_en = lugar
		_punto = punto
		_natural = roundi(ESTILOS[estilo].tam * punto)
		while _natural > MINIMA and not cabe(_natural):
			_natural -= 1
		if renglones > 1:          # si con una letra apenas más chica entra en un renglón, mejor: que no quede una palabra suelta en el segundo
			var en_uno := int(_natural * _en.x * JUSTO / maxf(1.0, get_theme_font("font").get_string_size(text.to_upper() if uppercase else text, HORIZONTAL_ALIGNMENT_LEFT, -1, _natural).x))
			if en_uno < _natural and en_uno >= maxi(MINIMA, ceili(_natural * ESTILOS[estilo].get("en_uno", EN_UNO))):
				_natural = en_uno
		tamano = 0
	if sola:
		usar(_natural)
	return _natural


## Ese texto, sin el medio si a su tamaño no entra en ese ancho (en puntos de 800 x 600): quedan a la vista cómo empieza y cómo termina.
static func recortar(que: String, cual: String, ancho: float) -> String:
	const FINAL := 8
	var e: Dictionary = ESTILOS[cual]
	var f := ArteMenus.letra(e.angosta, e.negra, e.abierta, e.get("derecha", false))
	var mide := func(t: String) -> float: return f.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, roundi(e.tam * 4.0)).x / 4.0
	var r := que
	var quedan := que.length() - FINAL
	while quedan > 1 and mide.call(r) > ancho * JUSTO:
		quedan -= 1
		r = que.left(quedan).strip_edges(false) + "…" + que.right(FINAL)
	return r


func usar(t: int) -> void:
	if t == tamano:
		return
	tamano = t
	var e: Dictionary = ESTILOS[estilo]
	add_theme_font_size_override("font_size", t)
	add_theme_constant_override("line_spacing", -roundi(t * e.get("junto", JUNTOS)))
	add_theme_constant_override("shadow_offset_x", maxi(1, roundi(e.sombra[1] / 10.0 * _punto)))
	add_theme_constant_override("shadow_offset_y", maxi(1, roundi(e.sombra[2] / 10.0 * _punto)))
	if material:
		(material as ShaderMaterial).set_shader_parameter("ancho", clampf(t * get_viewport_transform().get_scale().x / 30.0, 0.8, 3.0) if is_inside_tree() else 1.3)


# El renglón de abajo, si es un enlace: como en cualquier página
func _draw() -> void:
	if not ESTILOS.get(estilo, {}).get("subrayada", false):
		return
	var f := get_theme_font("font")
	var ancho := f.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, tamano).x
	var y := size.y / 2.0 + tamano * 0.46
	draw_line(Vector2((size.x - ancho) / 2.0, y), Vector2((size.x + ancho) / 2.0, y), get_theme_color("font_color"), maxf(1.0, tamano / 18.0), true)


func cabe(t := tamano) -> bool:
	var f := get_theme_font("font")
	var dice := text.to_upper() if uppercase else text
	var ancho := _en.x * JUSTO
	if renglones == 1:
		return f.get_string_size(dice, HORIZONTAL_ALIGNMENT_LEFT, -1, t).x <= ancho
	for palabra in dice.split(" "):
		if f.get_string_size(palabra, HORIZONTAL_ALIGNMENT_LEFT, -1, t).x > ancho:
			return false
	var alto := f.get_multiline_string_size(dice, HORIZONTAL_ALIGNMENT_LEFT, ancho, t).y
	var son := roundi(alto / f.get_height(t))
	return son <= renglones and alto - (son - 1) * roundi(t * ESTILOS[estilo].get("junto", JUNTOS)) <= _en.y


## Lo que de verdad se dibuja: todos sus renglones, y ninguno más ancho que su lugar. Para la prueba.
func entera() -> bool:
	return get_line_count() <= renglones and get_visible_line_count() == get_line_count() and (renglones > 1 or get_theme_font("font").get_string_size(text.to_upper() if uppercase else text,
			HORIZONTAL_ALIGNMENT_LEFT, -1, tamano).x <= size.x)
