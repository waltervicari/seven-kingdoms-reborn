# Las piezas pintadas de los menús (arte/menus) y su letra. Se piden todas juntas con la primera hoja y se leen en otro hilo: cuando se abre la segunda, ya están.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name ArteMenus
extends RefCounted

const CARPETA := "res://arte/menus/%s.webp"
const CUALES := ["fondo", "logo", "reborn", "espada1", "espada1_normal", "espada2", "espada2_normal", "espada3", "espada3_normal", "espada4", "espada4_normal", "espada5",
		"espada5_normal", "espada6", "espada6_normal", "placa_oscura", "placa_oscura_hundida", "globo", "losa", "losa_relieve", "losa_menu", "losa_menu_relieve", "hoja", "esquina_arriba_izq",
		"esquina_arriba_der", "esquina_abajo_izq", "esquina_abajo_der", "placa", "placa_hundida", "barra", "flecha_arriba", "flecha_abajo", "perilla"]

static var _pedidas := false
static var _hay := {}
static var _letras := {}


static func pedir() -> void:
	if _pedidas:
		return
	_pedidas = true
	for n: String in CUALES:
		if not _hay.has(n):
			ResourceLoader.load_threaded_request(CARPETA % n)


## Las que se pidieron y todavía no hicieron falta (un botón apretado): pedidas y sin recibir, Godot las da por perdidas al salir.
static func tomar() -> void:
	for n: String in CUALES:
		de(n)


static func de(n: String) -> Texture2D:
	if not _hay.has(n):
		var ruta := CARPETA % n
		var pedida := ResourceLoader.load_threaded_get_status(ruta) in [ResourceLoader.THREAD_LOAD_IN_PROGRESS, ResourceLoader.THREAD_LOAD_LOADED]
		_hay[n] = ResourceLoader.load_threaded_get(ruta) if pedida else load(ruta)
	return _hay[n]


## La cursiva de los carteles del 2D (LabelText.cpp), más angosta, más negrita y más abierta, según el estilo.
static func letra(angosta: float, negra: float, abierta: int, derecha := false) -> Font:
	var clave := [angosta, negra, abierta, derecha]
	if not _letras.has(clave):
		var f := FontVariation.new()
		f.base_font = load("res://letras/LiberationSerif-%s.ttf" % ("Bold" if derecha else "Italic"))
		f.variation_transform = Transform2D(Vector2(angosta, 0), Vector2(0, 1), Vector2.ZERO)
		f.variation_embolden = negra
		f.spacing_glyph = abierta
		_letras[clave] = f
	return _letras[clave]


static func material(cual: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://sombreadores/%s.gdshader" % cual)
	return m
