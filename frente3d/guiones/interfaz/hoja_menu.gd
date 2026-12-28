# La base de los menús de piedra: ocupa toda la pantalla y ubica cada pieza por sus puntos de la pantalla de 800 x 600 del 2D, con ese cuadro al medio. En una
# pantalla más ancha, lo que va contra un borde (el idioma, la versión, las esquinas) sigue contra el suyo.
#
#   h.empezar(); h.letra("titulo", Rect2(236, 11, 322, 31), "...", "titulo"); h.boton("empezar", Rect2(...), {...}); h.terminar()
#
# Como en PiezasInterfaz, cada pieza tiene un nombre: la que ya estaba se reusa. La que no se pidió se esconde, y espera: armar otra solapa cuesta menos de un cuadro. Las flechas van de un botón al más cercano para ese
# lado, e Intro lo aprieta. GPL-3.0-or-later. Parte de 7k-moderno.
class_name HojaMenu
extends Control

const PANTALLA := Vector2(800, 600)
const MEDIO := Vector2(0, 0)
const IZQUIERDA := Vector2(-1, 0)
const ABAJO_IZQUIERDA := Vector2(-1, 1)
const ABAJO_DERECHA := Vector2(1, 1)

var con_flechas := Callable()  # en una hoja con una lista: arriba, abajo y las de página corren lo elegido, tantos renglones
var con_intro := Callable()    # Intro, sin ningún botón marcado

var _hay := {}                 # nombre -> {pieza, lugar, ancla, mide}
var _pedidas := {}
var _iguales := {}             # grupo -> [LetraMenu]: las que van con la misma letra
var _orden := 0
var _marcado := ""             # el nombre del que tiene la marca del teclado


func _init() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_IGNORE
	resized.connect(acomodar)


## Cuánto mide acá un punto de 800 x 600.
func punto() -> float:
	return minf(size.x / PANTALLA.x, size.y / PANTALLA.y)


## Dónde cae ese lugar. ancla: contra qué borde, -1, 0 o 1 en cada dirección
func donde(r: Rect2, ancla := MEDIO) -> Rect2:
	var u := punto()
	var sobra := size - PANTALLA * u
	return Rect2((r.position * u + sobra * (ancla + Vector2.ONE) / 2.0).round(), (r.size * u).round())


func empezar() -> void:
	con_flechas = Callable()
	con_intro = Callable()
	_pedidas.clear()
	_iguales.clear()
	_orden = 0


func terminar() -> void:
	for n: String in _hay.keys():
		var c: Control = _hay[n].pieza
		c.visible = _pedidas.has(n)
		if not c.visible and c is BotonMenu and c.marcado:
			c.marcado = false
	acomodar()
	if not _pedidas.has(_marcado):
		_marcado = ""


## La pieza de ese nombre, la que estaba o una nueva. mide: qué hacer además cuando cambia el tamaño, con cuánto mide un punto
func pieza(nombre: String, lugar: Rect2, crear: Callable, ancla := MEDIO, mide := Callable()) -> Control:
	var c: Control
	if _hay.has(nombre):
		c = _hay[nombre].pieza
	else:
		c = crear.call()
		c.name = nombre.validate_node_name()
		add_child(c)
	_hay[nombre] = {"pieza": c, "lugar": lugar, "ancla": ancla, "mide": mide}
	_pedidas[nombre] = true
	if c.get_index() != _orden:
		move_child(c, _orden)
	_orden += 1
	return c


func acomodar() -> void:
	if size.x < 8.0:
		return
	var u := punto()
	for n: String in _pedidas:
		var h: Dictionary = _hay[n]
		var c: Control = h.pieza
		if c is LosaMenu:
			(h.mide as Callable).call(u)
			c.position += donde(Rect2(), h.ancla).position
			continue
		var r := donde(h.lugar, h.ancla)
		c.position = r.position
		c.size = r.size
		if c is BotonMenu:
			c.medir(u)
		elif c is LetraMenu:
			c.entrar(c.size, u)
		if (h.mide as Callable).is_valid():
			h.mide.call(u)
	for grupo: Array in _iguales.values():
		var t: int = grupo.map(func(l: LetraMenu) -> int: return l._natural).min()
		for l: LetraMenu in grupo:
			l.usar(t)


# ---------- las piezas

func boton(nombre: String, lugar: Rect2, datos: Dictionary, ancla := MEDIO) -> BotonMenu:
	var b := pieza(nombre, lugar, func() -> Control: return BotonMenu.new(), ancla) as BotonMenu
	b.poner({"clave": nombre}.merged(datos, true))
	_igualar(datos, b.letra)
	return b


## Una espada: cual, y la altura de su eje. toca: lo que se aprieta, como en el 2D
func espada(nombre: String, cual: int, toca: Rect2, eje: float, datos: Dictionary) -> EspadaMenu:
	var b := pieza(nombre, toca, func() -> Control: return EspadaMenu.new()) as EspadaMenu
	b.ser(cual, Vector2(258, eje - EspadaMenu.MEDIDA.y / 2.0) - toca.position)
	b.poner({"clave": nombre}.merged(datos, true))
	_igualar(datos, b.letra)
	return b


## grupo: las del mismo van todas con la letra de la que menos lugar tiene
func letra(nombre: String, lugar: Rect2, que: String, estilo: String, datos := {}, ancla := MEDIO) -> LetraMenu:
	var l := pieza(nombre, lugar, func() -> Control: return LetraMenu.new(), ancla) as LetraMenu
	l.poner(que, estilo, datos.get("renglones", 1), datos.get("lado", HORIZONTAL_ALIGNMENT_CENTER))
	_igualar(datos, l)
	return l


func _igualar(datos: Dictionary, l: LetraMenu) -> void:
	l.sola = not datos.has("grupo")
	if datos.has("grupo"):
		if not _iguales.has(datos.grupo):
			_iguales[datos.grupo] = []
		_iguales[datos.grupo].append(l)


## Un tablero de piedra; con una solapa, fundida con él.
func losa(nombre: String, lugar: Rect2, como := {}, solapa := Rect2(), ancla := MEDIO) -> LosaMenu:
	var l: LosaMenu = null
	var mide := func(u: float) -> void: _hay[nombre].pieza.medir(lugar, u, solapa)
	l = pieza(nombre, lugar, func() -> Control: return LosaMenu.new(), ancla, mide) as LosaMenu
	l.ser(como)
	return l


func imagen(nombre: String, lugar: Rect2, cual: String, ancla := MEDIO) -> TextureRect:
	var t := pieza(nombre, lugar, func() -> Control:
		var n := TextureRect.new()
		n.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		n.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		n.mouse_filter = MOUSE_FILTER_IGNORE
		return n, ancla) as TextureRect
	t.texture = ArteMenus.de(cual)
	return t


## Una lista con su barra: "lugar" la incluye. La llena quien la pide: l.empezar(), l.renglon()..., l.terminar(); o l.texto().
func lista(nombre: String, lugar: Rect2, ancla := MEDIO) -> ListaMenu:
	var l := pieza(nombre, lugar, func() -> Control: return ListaMenu.new(), ancla) as ListaMenu
	_hay[nombre].mide = l.medir
	return l


## Una pared entera, de 16:9. En una pantalla más ancha se agranda alrededor de "linea" (en puntos), que no se mueve: la grieta queda abajo del logo.
func pared(cual: String, linea := 300.0) -> void:
	var t := imagen("pared", Rect2(), cual)
	_hay["pared"].mide = func(_u: float) -> void:
		var alto := maxf(size.y, size.x * 9.0 / 16.0)
		t.size = Vector2(alto * 16.0 / 9.0, alto)
		t.position = Vector2((size.x - t.size.x) / 2.0, linea / PANTALLA.y * (size.y - alto))


## El marco de una hoja clara, con sus cuatro esquinas.
func marco(cual := "") -> void:
	marco_solo()
	const LADO := 84.0
	const ADENTRO := 6.4
	for e: Array in [["arriba_izq", -1, -1], ["arriba_der", 1, -1], ["abajo_izq", -1, 1], ["abajo_der", 1, 1]]:
		var x := ADENTRO if e[1] < 0 else PANTALLA.x - ADENTRO - LADO
		var y := ADENTRO if e[2] < 0 else PANTALLA.y - ADENTRO - LADO
		imagen("esquina_" + e[0], Rect2(x, y, LADO, LADO), "esquina_" + cual + e[0], Vector2(e[1], e[2]))


## Sólo la orilla y el hilo de oro, sin las esquinas.
func marco_solo() -> void:
	var m := pieza("marco", Rect2(), func() -> Control:
		var c := ColorRect.new()
		c.mouse_filter = MOUSE_FILTER_IGNORE
		c.material = ArteMenus.material("marco")
		c.material.set_shader_parameter("piedra", ArteMenus.de("losa_menu"))
		c.material.set_shader_parameter("relieve", ArteMenus.de("losa_menu_relieve"))
		return c) as ColorRect
	_hay["marco"].mide = func(u: float) -> void:
		m.position = Vector2.ZERO
		m.size = size
		m.material.set_shader_parameter("medida", size)
		m.material.set_shader_parameter("punto", u)


# ---------- el teclado

func _elegibles() -> Array:
	var r := _pedidas.keys().filter(func(n: String) -> bool: return _hay[n].pieza is BotonMenu)
	r.sort_custom(func(a: String, b: String) -> bool: return _hay[a].pieza.get_index() < _hay[b].pieza.get_index())
	return r


func marcar(nombre: String) -> void:
	for n: String in _elegibles():
		(_hay[n].pieza as BotonMenu).marcado = n == nombre
	_marcado = nombre


## El más cercano para ese lado. Sin ninguno marcado, el que tiene el mouse o el primero.
func mover_marca(hacia: Vector2) -> void:
	var todos := _elegibles()
	if todos.is_empty():
		return
	if _marcado == "":
		var con_mouse := todos.filter(func(n: String) -> bool: return (_hay[n].pieza as BotonMenu).is_hovered())
		marcar(con_mouse[0] if con_mouse else todos[0])
		if con_mouse.is_empty():
			return
	var de: Rect2 = (_hay[_marcado].pieza as Control).get_global_rect()
	var mejor := ""
	var menos := INF
	for n: String in todos:
		var r := (_hay[n].pieza as Control).get_global_rect()
		var avanza := (r.get_center() - de.get_center()).dot(hacia)
		if n == _marcado or avanza < 4.0:
			continue
		var aparte := absf((r.get_center() - de.get_center()).dot(Vector2(hacia.y, hacia.x)))
		var largo := (r.size + de.size).dot(Vector2(absf(hacia.y), absf(hacia.x))) / 2.0
		if hacia.y and aparte >= largo:      # para arriba y para abajo, sólo lo que está en la misma columna: a las placas se va de costado
			continue
		var cuesta := avanza + maxf(aparte - largo * 0.5, 0.0) * 3.0 + aparte * 0.2
		if cuesta < menos:
			menos = cuesta
			mejor = n
	if mejor:
		marcar(mejor)


## Aprieta el marcado. Devuelve si había uno.
func apretar_marcado() -> bool:
	if _marcado == "" or not _hay.has(_marcado):
		return false
	var b := _hay[_marcado].pieza as BotonMenu
	if not b.disabled:
		b.pressed.emit()
	return true


## Si esa tecla era para la hoja.
func tecla(e: InputEventKey) -> bool:
	var hacia: Vector2 = {KEY_UP: Vector2.UP, KEY_DOWN: Vector2.DOWN, KEY_LEFT: Vector2.LEFT, KEY_RIGHT: Vector2.RIGHT}.get(e.keycode, Vector2.ZERO)
	var de_a: int = int(hacia.y) if hacia.y else {KEY_PAGEUP: -5, KEY_PAGEDOWN: 5, KEY_HOME: -9999, KEY_END: 9999}.get(e.keycode, 0)
	if de_a and con_flechas.is_valid():
		con_flechas.call(de_a)
	elif hacia.x and _marcado and _hay[_marcado].pieza is PerillaMenu:
		var p := _hay[_marcado].pieza as PerillaMenu
		p.ajustar(p.valor + p.salto * int(hacia.x))
	elif hacia:
		mover_marca(hacia)
	elif e.keycode in [KEY_ENTER, KEY_KP_ENTER]:
		if not apretar_marcado():
			if not con_intro.is_valid():
				return false
			con_intro.call()
	elif e.keycode == KEY_TAB:
		var todos := _elegibles()
		if todos:
			marcar(todos[posmod(todos.find(_marcado) + (-1 if e.shift_pressed else 1), todos.size())])
	else:
		return false
	return true


# Con el mouse, la marca del teclado se va
func _input(e: InputEvent) -> void:
	if e is InputEventMouseMotion and _marcado and is_visible_in_tree() and e.relative.length_squared() > 1.0:
		marcar("")
