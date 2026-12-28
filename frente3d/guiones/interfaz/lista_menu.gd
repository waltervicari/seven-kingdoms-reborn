# Una lista larga de los menús de piedra, con su barra de oro: renglones (RenglonMenu), o un texto que puede no entrar. La usa HojaMenu.lista(). Las medidas, en
# puntos de 800 x 600. GPL-3.0-or-later. Parte de 7k-moderno.
class_name ListaMenu
extends Control

var corre := ScrollContainer.new()
var barra := BarraMenu.new()
var alto := 44.0               # de un renglón
var ancho := 100.0             # de los renglones; la barra va a la derecha de todo
var subir := Callable()        # con las flechas del teclado: qué hacer con cuántos renglones

var _hay := {}
var _orden: Array[String] = []
var _punto := 1.0
var _adentro := Control.new()
var _texto: LetraMenu


func _init() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	corre.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	corre.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_SHOW_NEVER
	add_child(corre)
	_adentro.mouse_filter = MOUSE_FILTER_IGNORE
	_adentro.size_flags_horizontal = SIZE_EXPAND_FILL
	corre.add_child(_adentro)
	barra.corre = corre
	add_child(barra)


func empezar(alto_de_cada: float, ancho_de_cada: float) -> void:
	alto = alto_de_cada
	ancho = ancho_de_cada
	_orden.clear()


func renglon(nombre: String, datos: Dictionary) -> RenglonMenu:
	if not _hay.has(nombre):
		var r := RenglonMenu.new()
		r.name = nombre.validate_node_name()
		_adentro.add_child(r)
		_hay[nombre] = r
	_orden.append(nombre)
	_hay[nombre].poner({"clave": nombre}.merged(datos, true))
	return _hay[nombre]


## Completa con renglones vacíos hasta llenar los que se ven.
func completar(cuantos: int) -> void:
	for k in range(_orden.size(), cuantos):
		renglon("vacio%d" % k, {"clave": "", "ayuda": ""})


func terminar() -> void:
	for n: String in _hay.keys():
		if not n in _orden:
			_adentro.remove_child(_hay[n])
			_hay[n].queue_free()
			_hay.erase(n)


## En vez de renglones, un texto del ancho que haya.
func texto(que: String, estilo: String, ancho_del_texto: float) -> void:
	ancho = ancho_del_texto
	if _texto == null:
		_texto = LetraMenu.new()
		_adentro.add_child(_texto)
	if _texto.text != que:
		corre.scroll_vertical = 0
	_texto.poner(que, estilo, 999, HORIZONTAL_ALIGNMENT_LEFT)


func medir(punto: float) -> void:
	_punto = punto
	corre.position = Vector2.ZERO
	corre.size = Vector2(ancho * punto, size.y)
	var h := roundf(alto * punto)
	barra.paso = h
	if _texto:
		h = 0.0
		_texto.position = Vector2.ZERO
		_texto.size = Vector2(ancho * punto, 0)
		_texto.usar(roundi(LetraMenu.ESTILOS[_texto.estilo].tam * punto))
		_texto.add_theme_constant_override("line_spacing", 0)
		barra.paso = _texto.get_line_height()
		var pide := ceilf(_texto.get_theme_font("font").get_multiline_string_size(_texto.text, HORIZONTAL_ALIGNMENT_LEFT, ancho * punto * LetraMenu.JUSTO, _texto.tamano).y) + 4.0
		_texto.size.y = pide
		_texto.vertical_alignment = VERTICAL_ALIGNMENT_TOP
		_adentro.custom_minimum_size.y = pide
		barra.visible = pide > size.y + 1.0      # un texto que entra no la lleva
		if barra.visible:              # que no se vea ningún renglón por la mitad, tampoco abajo de todo
			corre.size.y = floorf(size.y / barra.paso) * barra.paso
			_adentro.custom_minimum_size.y = ceilf((pide - 4.0) / barra.paso) * barra.paso
	else:
		for k in _orden.size():
			var r: RenglonMenu = _hay[_orden[k]]
			r.position = Vector2(0, k * h)
			r.size = Vector2(ancho * punto, h)
			r.medir(punto)
		# cada columna, con la letra de la que menos lugar tiene
		var chicas := {}
		for n: String in _orden:
			for l: LetraMenu in _hay[n]._columnas:
				if l.visible:
					var c := [l.estilo, l.get_index()]
					chicas[c] = mini(chicas.get(c, 999), l._natural)
		for n: String in _orden:
			for l: LetraMenu in _hay[n]._columnas:
				if l.visible:
					l.usar(chicas[[l.estilo, l.get_index()]])
		_adentro.custom_minimum_size.y = _orden.size() * h
	barra.position = Vector2(size.x - BarraMenu.ANCHO * punto, 0)
	barra.size = Vector2(BarraMenu.ANCHO * punto, size.y)
	barra.medir(punto)


## Que ese renglón se vea entero.
func traer(nombre: String) -> void:
	var k := _orden.find(nombre)
	if k < 0:
		return
	var h := roundf(alto * _punto)
	if corre.scroll_vertical > k * h:
		corre.scroll_vertical = roundi(k * h)
	elif corre.scroll_vertical + corre.size.y < (k + 1) * h - 1.0:
		_adentro.size.y = maxf(_adentro.size.y, _adentro.custom_minimum_size.y)
		corre.get_v_scroll_bar().max_value = maxf(corre.get_v_scroll_bar().max_value, _adentro.custom_minimum_size.y)
		corre.scroll_vertical = ceili((k + 1) * h - corre.size.y)
