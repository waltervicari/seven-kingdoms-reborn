# El aspecto de toda la interfaz: colores, tamaños y letras, acá y en ningún otro lado. Las medidas son para una pantalla de
# 1080 de alto; en las demás se agranda o achica todo junto (Interfaz3D.escalar) y las letras se dibujan nítidas a ese tamaño.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name TemaInterfaz
extends RefCounted

const FONDO := Color(0.105, 0.088, 0.070, 0.94)
const FONDO_CLARO := Color(0.19, 0.16, 0.125, 1.0)
const FONDO_SOBRE := Color(0.27, 0.225, 0.17, 1.0)      # con el mouse encima
const FONDO_APRETADO := Color(0.36, 0.29, 0.19, 1.0)
const FONDO_APAGADO := Color(0.135, 0.115, 0.092, 1.0)
const BORDE := Color(0.62, 0.52, 0.34)
const BORDE_SUAVE := Color(0.40, 0.335, 0.23)
const LETRA := Color(0.945, 0.910, 0.835)
const LETRA_SUAVE := Color(0.745, 0.690, 0.590)
const LETRA_APAGADA := Color(0.520, 0.475, 0.400)
const ORO := Color(0.965, 0.800, 0.420)
const VERDE := Color(0.490, 0.800, 0.360)
const AMARILLO := Color(0.950, 0.760, 0.250)
const ROJO := Color(0.950, 0.400, 0.310)
const PLATA := Color(0.900, 0.915, 0.935)

# Lo de arriba se escribe sobre el mundo. Sobre la piedra va en tinta: en_piedra() dice cuál es la de cada uno, y las piezas la usan solas
const TINTA := Color(0.10, 0.065, 0.035)
const TINTA_SUAVE := Color(0.25, 0.185, 0.12)
const TINTA_APAGADA := Color(0.36, 0.33, 0.30)
const TINTA_DE_TITULO := Color(0.42, 0.10, 0.02)
const TINTA_VERDE := Color(0.02, 0.27, 0.04)
const TINTA_AMARILLA := Color(0.42, 0.24, 0.0)
const TINTA_ROJA := Color(0.56, 0.03, 0.02)
const TINTA_DE_MOTIVO := Color(0.36, 0.0, 0.0)      # sobre un botón apagado
# El tono de la piedra de un botón
const CREMA := Color(1.03, 0.965, 0.835)
const CREMA_ENCIMA := Color(1.16, 1.10, 0.96)
const DORADO := Color(1.0, 0.79, 0.40)
const DORADO_ENCIMA := Color(1.12, 0.90, 0.50)
const APAGADO := Color(0.80, 0.78, 0.75)

const CHICA := 14
const NORMAL := 17
const GRANDE := 22
const TITULO := 34

const MARGEN := 10             # del borde de la pantalla, y adentro de los paneles
const ENTRE := 6               # entre una pieza y la que sigue
const BARRA_ALTO := 78         # entran dos renglones, como en la del 2D
const COLUMNA := 344           # el ancho del panel y del marco del minimapa, a la derecha
const MINIMAPA := 318          # el mapa adentro de su marco: con uno más grande, la ruta de tres paradas de una caravana no entra en el panel
const BOTON_ALTO := 38
const AYUDA_ANCHO := 340
const AIRE_BARRA := 6          # entre lo que se corre y su barra
const BARRA := 8               # el ancho de esa barra
const COSTADO := 13            # el granito a cada lado del marco del panel, el mismo que lleva el del minimapa: los filetes de los dos siguen derecho
const CONTENIDO := 304         # lo que mide de ancho lo de adentro del panel
const BARRA_Y_AIRE := BARRA + AIRE_BARRA

static var _tema: Theme
static var _titulos: Font


static func tema() -> Theme:
	if _tema:
		return _tema
	var t := Theme.new()
	t.default_font_size = NORMAL
	t.set_color("font_color", "Label", LETRA)

	t.default_font = titulos()     # más angosta que la de Godot: lo que entraba, entra

	t.set_stylebox("panel", "PanelContainer", pared(MARGEN + 4.0))
	t.set_stylebox("panel", "Panel", pared(0.0))
	t.set_stylebox("panel", "TooltipPanel", CajaPiedra.de("losa", Color(1.05, 1.04, 1.0), ["losa"], MARGEN))
	t.set_color("font_color", "TooltipLabel", TINTA)

	for clase in ["Button", "OptionButton"]:
		t.set_stylebox("normal", clase, CajaPiedra.de("losa", CREMA, ["boton"], 8, true))
		t.set_stylebox("hover", clase, CajaPiedra.de("losa", CREMA_ENCIMA, ["boton"], 8, true))
		t.set_stylebox("pressed", clase, CajaPiedra.de("losa", DORADO, ["boton_hundido", "filete"], 8, true))
		t.set_stylebox("hover_pressed", clase, CajaPiedra.de("losa", DORADO_ENCIMA, ["boton_hundido", "filete"], 8, true))
		t.set_stylebox("disabled", clase, CajaPiedra.de("losa", APAGADO, ["boton_apagado"], 8, true))
		t.set_stylebox("focus", clase, StyleBoxEmpty.new())
		for estado in ["font_color", "font_hover_color", "font_pressed_color", "font_hover_pressed_color"]:
			t.set_color(estado, clase, TINTA)
		t.set_color("font_disabled_color", clase, TINTA_APAGADA)
	t.set_type_variation("Renglon", "Button")      # de una lista, sobre su losa: apenas levantado, y hundido y dorado el elegido
	t.set_stylebox("normal", "Renglon", CajaPiedra.de("losa", CREMA, ["losa"], 8))
	t.set_stylebox("hover", "Renglon", CajaPiedra.de("losa", CREMA_ENCIMA, ["losa"], 8))
	t.set_stylebox("pressed", "Renglon", CajaPiedra.de("losa", DORADO, ["hueco"], 8))
	t.set_stylebox("hover_pressed", "Renglon", CajaPiedra.de("losa", DORADO_ENCIMA, ["hueco"], 8))
	t.set_type_variation("Dato", "Button")         # un dato que se toca: en su losa con los demás, y hundido y dorado el que se muestra en todos
	t.set_stylebox("normal", "Dato", StyleBoxEmpty.new())
	for estado: Array in [["hover", CREMA_ENCIMA, "losa"], ["pressed", DORADO, "hueco"], ["hover_pressed", DORADO_ENCIMA, "hueco"]]:
		var c := CajaPiedra.de("losa", estado[1], [estado[2]])
		c.sale = Vector2(4.0, 1.0)
		t.set_stylebox(estado[0], "Dato", c)
	t.set_stylebox("panel", "PopupMenu", CajaPiedra.de("losa", Color.WHITE, ["losa"], 6))
	t.set_stylebox("hover", "PopupMenu", CajaPiedra.de("losa", DORADO, ["hueco"], 2))
	t.set_color("font_color", "PopupMenu", TINTA)
	t.set_constant("v_separation", "PopupMenu", 8)

	t.set_stylebox("background", "ProgressBar", CajaPiedra.de("", Color.WHITE, ["cano"]))
	t.set_stylebox("fill", "ProgressBar", liquido(VERDE))

	var guia := CajaPiedra.de("piedra", Color(0.50, 0.48, 0.45), ["hueco"])
	guia.content_margin_left = BARRA / 2.0
	guia.content_margin_right = BARRA / 2.0
	t.set_stylebox("scroll", "VScrollBar", guia)
	for estado in ["grabber", "grabber_highlight", "grabber_pressed"]:
		t.set_stylebox(estado, "VScrollBar", CajaPiedra.de("losa", CREMA if estado == "grabber" else CREMA_ENCIMA, ["taco"]))
	for c in ["VBoxContainer", "HBoxContainer"]:
		t.set_constant("separation", c, ENTRE)
	for c in ["h_separation", "v_separation"]:
		t.set_constant(c, "GridContainer", ENTRE)
	_tema = t
	return t


## La tinta de un color de los que van sobre el mundo; otro cualquiera queda igual.
static func en_piedra(color: Color) -> Color:
	match color:
		LETRA: return TINTA
		LETRA_SUAVE: return TINTA_SUAVE
		LETRA_APAGADA: return TINTA_APAGADA
		ORO: return TINTA_DE_TITULO
		VERDE: return TINTA_VERDE
		AMARILLO: return TINTA_AMARILLA
		ROJO: return TINTA_ROJA
	return color


## La pared de un panel: piedra áspera, más oscura que lo que se lee, con el marco de granito y oro de la barra.
static func pared(margen: float) -> CajaPiedra:
	var c := CajaPiedra.de("piedra", Color(0.80, 0.78, 0.75), [], margen)
	c.marco = true
	return c


## Una hoja clara que deja ver un poco el mundo, como la de las noticias del 2D.
static func velo(margen: float, opaco := 0.84) -> CajaPiedra:
	return CajaPiedra.de("losa", Color(1.06, 1.02, 0.93, opaco), ["losa", "filete_fino"], margen)


## Lo que llena una barra: azul lo que está bien, como la vida en el 2D.
static func liquido(color: Color) -> CajaPiedra:
	var c := CajaPiedra.de("", Color.WHITE, ["relleno"])
	c.color_canto = color_de_liquido(color)
	c.mete = 3.0
	c.content_margin_left = 3.0
	c.content_margin_right = 3.0
	return c


static func color_de_liquido(color: Color) -> Color:
	return {VERDE: Color(0.24, 0.40, 1.0), AMARILLO: Color(1.0, 0.66, 0.10), ROJO: Color(0.95, 0.16, 0.10), ORO: Color(1.0, 0.74, 0.22)}.get(color, color)


## Quien muestra CajaPiedra: la piedra se repite, y de lejos no titila. Lo que tiene adentro lo hereda.
static func de_piedra(c: CanvasItem) -> void:
	c.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	c.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED


static func caja(fondo: Color, borde: Color, grosor: int, margen: int, radio := 0) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = fondo
	s.border_color = borde
	s.set_border_width_all(grosor)
	s.set_content_margin_all(margen)
	s.set_corner_radius_all(radio)
	s.anti_aliasing_size = 0.6
	return s


## La letra de los títulos, la misma familia que usa el 2D en sus carteles.
static func titulos() -> Font:
	if _titulos == null:
		_titulos = load("res://letras/LiberationSerif-Bold.ttf")
	return _titulos


## Un texto suelto. Con "de_titulo", en la letra de los carteles.
static func letrero(texto := "", tamano := NORMAL, color := LETRA, de_titulo := false) -> Label:
	var l := Label.new()
	l.text = texto
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if tamano != NORMAL:
		l.add_theme_font_size_override("font_size", tamano)
	l.add_theme_color_override("font_color", en_piedra(color))
	if color != Color.WHITE:       # grabada en la piedra
		l.add_theme_color_override("font_shadow_color", Color(1, 1, 1, 0.45))
		l.add_theme_constant_override("shadow_offset_x", 1)
		l.add_theme_constant_override("shadow_offset_y", 1)
	if de_titulo:
		l.add_theme_font_override("font", titulos())
	return l


## Lo que va adentro de un recuadro de ayuda: con renglones, y no más ancho de lo que haga falta.
## Nada si no hay qué decir: Godot la pide igual, y con lo que le den muestra el recuadro, aunque esté vacío.
static func ayuda(que: String) -> Label:
	if que == "":
		return null
	var l := letrero(que, CHICA + 1)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size.x = minf(AYUDA_ANCHO, titulos().get_multiline_string_size(que, 0, -1, CHICA + 1).x + 2)
	return l


## Lo que se corre con la rueda cuando no entra. El lugar de la barra queda siempre reservado: con la automática de Godot, aparece la barra, el
## contenido se angosta, un botón achica la letra y queda más bajo, ya entra, la barra se va, y otra vez: sin fin en el mismo cuadro, hasta que
## Godot se queda sin memoria para sus mensajes y se cae (G-29).
static func corredizo() -> ScrollContainer:
	var s := ScrollContainer.new()
	s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	s.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_RESERVE
	return s


## Lo que va adentro de un corredizo() cuando son botones: que la barra no los toque. Quien lo usa achica en eso su propio margen.
static func con_aire(que: Control, cuanto := AIRE_BARRA) -> MarginContainer:
	var m := MarginContainer.new()
	m.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	m.add_theme_constant_override("margin_right", cuanto)
	m.add_theme_constant_override("margin_bottom", 2)      # bajado hasta el final, en 1600 x 900 el recorte se come el último borde
	m.add_child(que)
	return m


## Cuánto pide lo de adentro de un corredizo(), con dos puntos de aire: midiendo justo, en una ventana de 1600 x 900 el recorte redondea para abajo
## y se come el borde del último botón.
static func alto_de(s: ScrollContainer) -> float:
	return (s.get_child(0) as Control).get_combined_minimum_size().y + 2.0


## Verde, amarillo o rojo, según cuánto queda.
static func de_vida(parte: float) -> Color:
	return VERDE if parte > 0.66 else AMARILLO if parte > 0.33 else ROJO


## Lo que va entre los miles: "." en español, "," en inglés. Lo pone interfaz.gd al cambiar de idioma.
static var separador := ","


## De cómo se escribe mil en ese idioma: "1.000" -> "."
static func separar_como(mil: String) -> void:
	separador = mil.substr(1, mil.length() - 4) if mil.begins_with("1") and mil.ends_with("000") else ","


## 12345 -> "12.345"
static func miles(n: int) -> String:
	var s := str(absi(n))
	var i := s.length() - 3
	while i > 0:
		s = s.insert(i, separador)
		i -= 3
	return ("-" if n < 0 else "") + s


static func plata(n: int) -> String:
	return "$" + miles(n) if n >= 0 else "-$" + miles(-n)
