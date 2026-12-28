# Las hojas del juego en red, como las del 2D (OGAMMP.cpp): crear o unirse, la lista de partidas de la red local y la sala. La red la lleva la
# simulación (red_*); acá sólo se muestra lo que dice red_sala() y se le pide lo que se toca. GPL-3.0-or-later. Parte de 7k-moderno.
class_name MenuRed
extends RefCounted

const HOJAS := ["multijugador", "red_crear", "red_unirse", "red_sala", "red_opciones"]
const LETRAS_CHARLA := 60
const PLACA := Vector2(165, 46)

var etapa := ""                 # buscando | conectando | sala | empieza | cortada
var soy_anfitrion := false
var puedo_empezar := false
var motivo := ""
var jugadores: Array = []       # [id, nombre, listo, soy_yo]
var partidas: Array = []        # [cual, nombre, tiene_clave, llena]
var charla: Array = []          # [quien, texto]

var nombre_partida := ""
var clave := ""
var direccion := ""
var elegida := -1
var decir := ""

var de_prueba := {}             # opciones de más, para probar_red.gd

var _red: Object
var _menu: MenuInterfaz
var _visto := ""
var _abierta := false           # hay una conexión: al salir, red_salir()
var _mis_ajustes := {}
var _para_uno := {}             # las opciones propias, mientras se ven las de quien creó la partida


static func es_de_red(hoja: String) -> bool:
	return hoja in HOJAS


func abrir(menu: MenuInterfaz, de: String) -> void:
	_menu = menu
	if _red == null:
		_red = menu.i.sim
	if menu.nueva.ajustes.is_empty():
		menu.nueva.abrir(menu)
	if menu.hoja in ["multijugador", "red_crear"] and de != "pregunta":
		salir()
	if menu.hoja == "red_unirse" and de != "pregunta":
		salir()
		direccion = ""
		clave = ""
		elegida = -1
		_abierta = _red.red_buscar(_opciones())
	if menu.hoja == "red_opciones":
		menu.nueva.hoja = MenuNueva.HOJAS[0]


func salir() -> void:
	if _abierta:
		_red.red_salir()
	_abierta = false
	_reponer()
	etapa = ""
	motivo = ""
	_visto = ""
	jugadores.clear()
	partidas.clear()
	charla.clear()
	_mis_ajustes = {}


func dejar_sala() -> void:
	_menu.abrir("multijugador")


static func _filas(texto: String, columnas: int) -> Array:
	var hay := []
	for r in texto.split("\n", false):
		var c := r.split("\t")
		if c.size() >= columnas:
			hay.append(c)
	return hay


## En cada cuadro, mientras se ve una de estas hojas: red_sala() además atiende la red.
func atender() -> void:
	if not _abierta:
		return
	var sala: String = _red.red_sala()
	var filas := sala.split("\n", false)
	if filas.is_empty():
		return
	var uno := filas[0].split("\t")
	if uno.size() < 7:
		return
	etapa = uno[1]
	soy_anfitrion = uno[2] == "1"
	puedo_empezar = uno[3] == "1"
	var raza := int(uno[4])
	var color := int(uno[5])
	motivo = uno[6]
	if etapa == "empieza":
		_abierta = false          # la conexión sigue, con la partida
		_reponer()
		_empezar()
		return
	if etapa == "cortada":
		var por_que := motivo
		_menu.abrir("multijugador")
		_menu.avisar(por_que)
		return
	if etapa == "sala":
		if _menu.hoja == "red_opciones" and soy_anfitrion:      # ahí también se tocan la raza y el color
			if raza != _menu.nueva.raza:
				_red.red_elegir("raza", _menu.nueva.raza)
			if color != _menu.nueva.color:
				_red.red_elegir("color", _menu.nueva.color)
		else:
			_menu.nueva.raza = raza if raza else _menu.nueva.raza
			_menu.nueva.color = color if color else _menu.nueva.color
	var lista: String = _red.red_partidas() if etapa == "buscando" else ""
	var dicho: String = _red.red_charla() if etapa == "sala" else ""
	_ajustes()
	var ahora := "\n".join([sala, lista, dicho, str(_mis_ajustes)])
	if etapa == "sala" and _menu.hoja in ["red_crear", "red_unirse"]:
		_menu.abrir("red_sala")
	if ahora == _visto:
		return
	_visto = ahora
	jugadores = _filas(sala, 4).filter(func(c: PackedStringArray) -> bool: return c[0] != "#")
	partidas = _filas(lista, 4)
	charla = _filas(dicho, 2)
	_menu.armar()


# Las opciones de la partida: las manda quien la creó, y los demás las leen
func _ajustes() -> void:
	if etapa != "sala":
		return
	var nueva := _menu.nueva
	if soy_anfitrion:
		if nueva.ajustes != _mis_ajustes and _red.red_poner_ajustes(nueva.ajustes):
			_mis_ajustes = nueva.ajustes.duplicate()
	else:
		var hay: Dictionary = _red.red_ajustes()
		if not hay.is_empty() and hay != _mis_ajustes:
			_mis_ajustes = hay.duplicate()
			if _para_uno.is_empty():
				_para_uno = nueva.ajustes.duplicate()
			nueva.ajustes = hay.duplicate()


# Las de otro no quedan para la próxima partida propia: además, una sala del 2D puede tener alguna que el 3D no ofrece
func _reponer() -> void:
	if not _para_uno.is_empty():
		_menu.nueva.ajustes = _para_uno
		_para_uno = {}


func _opciones() -> Dictionary:
	return _menu.i.opciones_de_idioma().merged(_menu.nueva.opciones(), true).merged({"jugador": _quien()}, true).merged(de_prueba, true)


func _empezar() -> void:
	await _menu.i.p.elegir({"modo": "red"}.merged(de_prueba))
	if not _menu.i.p.hay_partida:
		_red.red_salir()
		salir()
		_menu.abrir("multijugador")
		_menu.avisar(_menu.i.sim.texto("no_empezo"))


func _crear() -> void:
	_abierta = _red.red_crear(_opciones(), nombre_partida.strip_edges() if nombre_partida.strip_edges() else _quien(), clave)
	if not _abierta:
		_menu.avisar(motivo if motivo else _t("sin_multijugador"))


func _quien() -> String:
	var n := _menu.nueva.jugador.strip_edges()
	return n if n else _t("sin_nombre")


func _unirse() -> void:
	if direccion.strip_edges():
		_abierta = _red.red_unirse(0, direccion.strip_edges(), clave)
	elif elegida >= 0:
		_abierta = _red.red_unirse(elegida, "", clave)


func _mandar_clave() -> void:
	_red.red_clave(clave)


func _decir() -> void:
	if decir.strip_edges() and _red.red_decir(decir.strip_edges()):
		decir = ""
		var c: CampoInterfaz = _menu.piedra._hay["campo_decir"].pieza
		c.text = ""
		c.grab_focus.call_deferred()


func _t(que: String) -> String:
	return _menu._t(que)


# ---------- mostrar

func armar(menu: MenuInterfaz) -> void:
	_menu = menu
	if menu.hoja == "red_opciones":
		menu.nueva.armar()
		var h0 := menu.piedra
		if not soy_anfitrion:       # las ve: sólo se cambian las solapas
			var tapa := h0.pieza("no_se_toca", MenuNueva.TABLERO.grow_individual(0, 0, 90, 0), func() -> Control: return Control.new())
			h0.move_child.call_deferred(tapa, -1)
		return
	var h := menu.piedra
	h.pared("hoja")
	h.marco()
	h.letra("titulo", Rect2(150, 11, 500, 34), _t("red_nueva"), "titulo")
	match menu.hoja:
		"multijugador": _entrada(h)
		"red_crear": _hoja_crear(h)
		"red_unirse": _hoja_unirse(h)
		"red_sala": _sala(h)


func _tablero(h: HojaMenu, nombre: String, r: Rect2) -> void:
	h.losa(nombre, r, {"radios": Vector2(3, 3), "canto": 3.2, "alto": 1.0, "sombra": 4.5, "tono": Color(1.08, 1.08, 1.08)})


func _placa(h: HojaMenu, clave_: String, x: float, texto: String, tocar: Callable, mas := {}) -> void:
	h.boton(clave_, Rect2(Vector2(x, 538), PLACA), {"forma": "placa", "texto": texto, "tocar": tocar, "grupo": "placas"}.merged(mas, true))


# Un rótulo y al lado su renglón para escribir
func _renglon(h: HojaMenu, nombre: String, y: float, rotulo: String, escrito: String, vacio: String, bytes: int, cambiar: Callable, al_dar := Callable(), x := 100.0, ancho := 600.0) -> void:
	var corte := ancho * 0.42
	h.letra("rotulo_" + nombre, Rect2(x, y, corte - 10.0, 30), rotulo, "rotulo", {"lado": HORIZONTAL_ALIGNMENT_RIGHT, "renglones": 2})
	var estaba := h.has_node("campo_" + nombre)
	_menu.nueva._campo(h, nombre, Rect2(x + corte, y + 2, ancho - corte, 27), escrito, vacio, cambiar)
	var c: CampoInterfaz = h._hay["campo_" + nombre].pieza
	c.bytes = bytes
	if not estaba and al_dar.is_valid():
		c.text_submitted.connect(func(_q: String) -> void: al_dar.call())


func _entrada(h: HojaMenu) -> void:
	_tablero(h, "tablero", Rect2(150, 170, 500, 250))
	_renglon(h, "tu_nombre", 205, _t("tu_nombre"), _menu.nueva.jugador, _t("sin_nombre"), MenuNueva.LETRAS, func(que: String) -> void: _menu.nueva.jugador = que, Callable(), 170, 440)
	for k in 2:
		var cual: String = ["red_crear", "red_unirse"][k]
		h.boton(cual, Rect2(215 + k * 205, 320, PLACA.x, PLACA.y), {"forma": "placa", "texto": _t(cual), "tocar": _menu.abrir.bind(cual), "grupo": "placas"})
	_placa(h, "volver", 318, _t("volver"), _menu.atras)


func _hoja_crear(h: HojaMenu) -> void:
	_tablero(h, "tablero", Rect2(90, 180, 620, 180))
	_renglon(h, "nombre_partida", 220, _t("red_nombre_partida"), nombre_partida, _quien(), MenuNueva.LETRAS, func(que: String) -> void: nombre_partida = que, _crear)
	_renglon(h, "clave", 280, _t("red_clave"), clave, "", MenuNueva.LETRAS, func(que: String) -> void: clave = que, _crear)
	_placa(h, "crear", 195, _t("red_crear"), _crear)
	_placa(h, "volver", 441, _t("cancelar"), _menu.atras)


func _hoja_unirse(h: HojaMenu) -> void:
	if etapa == "conectando":
		_tablero(h, "tablero", Rect2(150, 200, 500, 200))
		if motivo == "clave":
			h.letra("pide", Rect2(170, 225, 460, 50), _t("red_pide_clave"), "encabezado", {"renglones": 2})
			_renglon(h, "clave", 300, _t("red_clave"), clave, "", MenuNueva.LETRAS, func(que: String) -> void: clave = que, _mandar_clave, 170, 440)
			_placa(h, "unirse", 195, _t("red_unirse"), _mandar_clave)
			_placa(h, "volver", 441, _t("cancelar"), dejar_sala)
		else:
			h.letra("conectando", Rect2(170, 260, 460, 80), _t("red_conectando"), "encabezado", {"renglones": 3})
			_placa(h, "volver", 318, _t("cancelar"), dejar_sala)
		return
	_tablero(h, "tablero", Rect2(90, 70, 620, 450))
	h.letra("que_lista", Rect2(200, 82, 400, 30), _t("red_partidas"), "encabezado")
	h.losa("hueco", Rect2(108, 118, 584, 318), {"radios": Vector2(1, 1), "canto": 2.0, "alto": 1.0, "hundida": 1.0, "sombra": 0.0, "tono": Color(0.80, 0.77, 0.72)})
	var lista := h.lista("partidas", Rect2(110, 120, 580, 314))
	lista.empezar(52, 546)
	for p: PackedStringArray in partidas:
		var cual := int(p[0])
		lista.renglon("partida_%d" % cual, {"prendido": cual == elegida, "tocar": func() -> void:
			elegida = cual
			direccion = ""
			_menu.armar(), "doble": _unirse, "columnas": [[p[1], Rect2(20, 10, 330, 30), "renglon"],
				[_t("red_clave").trim_suffix(":") if p[2] == "1" else "", Rect2(360, 10, 200, 30), "renglon"]]})
	lista.completar(6)
	_renglon(h, "direccion", 448, _t("red_direccion"), direccion, "192.168.1.10", 45, func(que: String) -> void:
		direccion = que, _unirse, 100, 590)
	if motivo:
		h.letra("motivo", Rect2(100, 486, 600, 28), motivo, "rotulo", {"renglones": 2})
	_placa(h, "unirse", 195, _t("red_unirse"), _unirse)
	_placa(h, "volver", 441, _t("cancelar"), _menu.atras)


func _sala(h: HojaMenu) -> void:
	_tablero(h, "tablero_gente", Rect2(60, 52, 680, 118))
	for k in 7:
		if k >= jugadores.size():
			break
		var j: PackedStringArray = jugadores[k]
		var r := Rect2(78 + (k % 2) * 330, 60 + k / 2 * 26, 320, 25)
		h.letra("jugador%d" % k, r, ("✔ " if j[2] == "1" else "—  ") + j[1], "encabezado" if j[3] == "1" else "renglon", {"lado": HORIZONTAL_ALIGNMENT_LEFT})
	_tablero(h, "tablero_charla", Rect2(60, 178, 680, 150))
	h.letra("mensajes", Rect2(76, 184, 120, 24), _t("red_mensajes"), "rotulo", {"lado": HORIZONTAL_ALIGNMENT_LEFT})
	var dichos := charla.slice(-4)
	for k in dichos.size():
		h.letra("dicho%d" % k, Rect2(200, 184 + k * 25, 525, 24), _t("rotulo_y_valor") % [dichos[k][0], dichos[k][1]], "renglon", {"lado": HORIZONTAL_ALIGNMENT_LEFT})
	var estaba := h.has_node("campo_decir")
	_menu.nueva._campo(h, "decir", Rect2(76, 290, 648, 27), decir, "", func(que: String) -> void: decir = que)
	var c: CampoInterfaz = h._hay["campo_decir"].pieza
	c.bytes = LETRAS_CHARLA
	if not estaba:
		c.text_submitted.connect(func(_q: String) -> void: _decir())
	_tablero(h, "tablero_reino", Rect2(60, 336, 680, 188))
	h.letra("titulo_raza", Rect2(76, 348, 150, 64), _t("tu_pueblo"), "rotulo", {"renglones": 2})
	for k in MenuNueva.RAZAS:
		var n: int = MenuNueva.POR_NOMBRE[k]
		h.boton("raza%d" % n, Rect2(240 + k % 5 * 96, 348 + k / 5 * 34, 96, 34), {"texto": _t("raza%d" % n), "prendido": n == _menu.nueva.raza, "grupo": "raza",
				"tocar": func() -> void: _red.red_elegir("raza", n), "renglones": 2})
	h.letra("titulo_color", Rect2(76, 426, 150, 34), _t("tu_color"), "rotulo", {"renglones": 2})
	for n in range(1, MenuNueva.COLORES + 1):
		h.boton("color%d" % n, Rect2(240 + (n - 1) * 40, 426, 38, 34), {"texto": "", "prendido": n == _menu.nueva.color, "color": Reino.COLORES[n],
				"tocar": func() -> void: _red.red_elegir("color", n)})
	h.boton("opciones_partida", Rect2(300, 472, 200, 40), {"texto": _t("opciones"), "tocar": _menu.abrir.bind("red_opciones")})
	var listo: bool = jugadores.any(func(j: PackedStringArray) -> bool: return j[3] == "1" and j[2] == "1")
	_placa(h, "listo", 110 if soy_anfitrion else 195, _t("red_listo"), func() -> void: _red.red_elegir("listo", 0 if listo else 1), {"prendido": listo})
	if soy_anfitrion:
		_placa(h, "comenzar", 318, _t("empezar"), func() -> void: _red.red_elegir("empezar", 1), {"apagado": not puedo_empezar})
	_placa(h, "volver", 526 if soy_anfitrion else 441, _t("volver"), dejar_sala)
