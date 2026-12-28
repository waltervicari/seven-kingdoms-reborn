# Una hoja de piedra para elegir algo de una lista larga y empezarlo, como las de los escenarios y el entrenamiento del 2D (OGAMSCE2 y OTUTOR2): arriba el cartel
# de lo elegido con su nombre, de qué se trata, la lista, y abajo comenzar. Dos clics en un renglón también empiezan. La usan menu_escenarios.gd y
# menu_lecciones.gd. GPL-3.0-or-later. Parte de 7k-moderno.
class_name MenuParaElegir
extends RefCounted

const CARTEL := Rect2(30, 33, 741, 124)      # de lado a lado, y las esquinas del marco le muerden las suyas, como en el 2D
const PEDAZO := Rect2i(66, 18, 626, 124)      # el de la imagen del 2D sin su marco, por si falta la nueva
const RENGLON := 44.0
const PAPEL := {"radios": Vector2(2, 2), "canto": 3.0, "alto": 1.4, "hundida": 0.4, "sombra": 0.0, "tono": Color(1.17, 1.06, 0.92)}

var elegido := 1               # su lugar en la lista
var lista: ListaMenu

var _menu: MenuInterfaz
var _filas: Array[PackedStringArray] = []
var _foto: Texture2D
var _cual_foto := 0
var _traer := false


# ---------- lo que dice cada una

## [clave, nombre, lo que vaya en las otras columnas...] por renglón
func _leer() -> Array[PackedStringArray]:
	return []


func _de_que_se_trata() -> String:
	return ""


## La letra de Simulacion.dibujo()
func _de_la_foto() -> String:
	return ""


## Dónde van el texto y la lista, con sus barras, y los dos botones
func _lugares() -> Dictionary:
	return {}


## Lo que lleva el renglón además del nombre
func _del_renglon(_fila: PackedStringArray) -> Dictionary:
	return {"columnas": []}


## Lo que va al lado de los botones
func _ademas(_h: HojaMenu) -> void:
	pass


## Lo que lleva Simulacion.iniciar()
func _opciones() -> Dictionary:
	return {}


# ---------- la hoja

func fila() -> PackedStringArray:
	return _filas[elegido - 1]


## Se acaba de abrir: que lo elegido se vea
func abrir() -> void:
	_traer = true


func elegir(cual: int) -> void:
	elegido = cual
	_menu.armar()


func empezar() -> void:
	_menu._empezar(_opciones())


func _mover(cuanto: int) -> void:
	_traer = true
	elegir(clampi(elegido + cuanto, 1, _filas.size()))


func armar(menu: MenuInterfaz) -> void:
	_menu = menu
	_filas = _leer()
	elegido = clampi(elegido, 1, _filas.size())
	var h := menu.piedra
	var van := _lugares()
	h.pared("hoja")
	var hundido := {"radios": Vector2(2, 2), "canto": 3.0, "alto": 1.4, "hundida": 1.0, "sombra": 0.0}
	h.losa("cartel_atras", CARTEL.grow(5.0), hundido)
	_el_cartel(h)
	h.marco()
	_raya(h, "raya1", (CARTEL.end.y + 5.0 + van.texto.position.y - 10.0) / 2.0)
	_raya(h, "raya2", (van.texto.end.y + 8.0 + van.lista.position.y - 4.0) / 2.0)
	h.losa("papel", van.texto.grow_individual(12, 10, 6, 8), PAPEL)
	h.lista("de_que", van.texto).texto(_de_que_se_trata(), "prosa", van.texto.size.x - BarraMenu.ANCHO - 8.0)
	h.losa("lista_atras", van.lista.grow(4.0), hundido.merged({"tono": Color(0.62, 0.59, 0.55)}))
	lista = h.lista("lista", van.lista)
	var ancho: float = van.lista.size.x - BarraMenu.ANCHO - 2.0
	lista.empezar(RENGLON, ancho)
	for k in _filas.size():
		var va := _del_renglon(_filas[k])
		lista.renglon("fila%d" % (k + 1), {"prendido": k + 1 == elegido, "tocar": elegir.bind(k + 1), "doble": empezar}.merged(va).merged(
				{"columnas": [["%d. %s" % [k + 1, _filas[k][1]], Rect2(11, 0, va.get("ancho", ancho - 22.0), RENGLON), "renglon"]] + va.columnas}, true))
	lista.terminar()
	h.con_flechas = _mover
	h.con_intro = empezar
	_ademas(h)
	h.boton("empezar", Rect2(van.empezar, Vector2(165, 46)), {"forma": "placa", "texto": menu._t("empezar"), "tocar": empezar, "grupo": "placas"})
	h.boton("volver", Rect2(van.volver, Vector2(165, 46)), {"forma": "placa", "texto": menu._t("cancelar"), "tocar": menu.atras, "grupo": "placas"})
	if _traer:
		_traer = false
		(func() -> void: lista.traer("fila%d" % elegido)).call_deferred()


# El filete de oro entre una parte y otra, de borde a borde
func _raya(h: HojaMenu, nombre: String, y: float) -> void:
	var r := h.pieza(nombre, Rect2(), func() -> Control:
		var c := ColorRect.new()
		c.mouse_filter = Control.MOUSE_FILTER_IGNORE
		c.color = Color(0.13, 0.10, 0.05)
		var oro := ColorRect.new()
		oro.name = "oro"
		oro.mouse_filter = Control.MOUSE_FILTER_IGNORE
		oro.color = Color(0.86, 0.64, 0.24)
		c.add_child(oro)
		return c) as ColorRect
	h._hay[nombre].mide = func(u: float) -> void:
		r.position = Vector2(7.0 * u, h.donde(Rect2(0, y - 1.2, 1, 1)).position.y)
		r.size = Vector2(h.size.x - 14.0 * u, 2.4 * u)
		(r.get_node("oro") as ColorRect).position = Vector2(0, 0.6 * u)
		(r.get_node("oro") as ColorRect).size = Vector2(r.size.x, 1.1 * u)


# Una foto de su mapa (laminas_menu.gd) y, encima, el nombre
func _el_cartel(h: HojaMenu) -> void:
	if _cual_foto != elegido:
		_cual_foto = elegido
		_foto = LaminasMenu.de("cartel_" + fila()[0].get_file().get_basename().to_lower())
		if _foto == null:
			var img := _menu.i.sim.dibujo(_de_la_foto(), elegido)
			if img:
				img = img.get_region(PEDAZO)
				img.generate_mipmaps()
			_foto = ImageTexture.create_from_image(img) if img else null
	var t := h.pieza("cartel_foto", CARTEL, func() -> Control:
		var n := TextureRect.new()
		n.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		n.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		n.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		n.mouse_filter = Control.MOUSE_FILTER_IGNORE
		return n) as TextureRect
	t.texture = _foto
	# de qué lado va el nombre lo dice el 2D (cartel:..., ArtLabel), y la foto se sacó dejando ese lado libre
	var c := _menu.i.sim.texto("cartel:" + fila()[0].get_file().get_basename()).split("\t")
	var a_la_izquierda := c.size() == 5 and (int(c[0]) + int(c[2])) / 2 <= PEDAZO.get_center().x
	var hueco := Rect2(66 if a_la_izquierda else 405, 10, 272, 104)
	hueco.position += CARTEL.position
	h.letra("nombre", hueco, fila()[1], "cartel", {"renglones": 3})
