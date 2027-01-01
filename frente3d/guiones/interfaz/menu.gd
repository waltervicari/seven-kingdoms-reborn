# El menú: partida nueva, guardar, cargar, mirar a la computadora, el salón de la fama, el idioma, la calidad gráfica, el sonido, el teclado y salir. Y las preguntas, y el final de la partida.
# Todas son de piedra, como en el 2D (HojaMenu): unas ocupan la pantalla entera, y otras son un tablero, con la partida atrás o, si no hay, la pared de roca. Mientras está
# abierto, la partida no avanza. GPL-3.0-or-later. Parte de 7k-moderno.
class_name MenuInterfaz
extends Control

const IDIOMAS := {"en": "English", "es": "Español", "de": "Deutsch", "fr": "Français", "pl": "Polski", "pt_BR": "Português (Brasil)", "ru": "Русский", "eo": "Esperanto", "it": "Italiano"}
const ENTERAS := ["pared", "portada", "nueva", "creditos", "escenarios", "lecciones", "opciones", "teclado", "final", "salon", "enciclopedia", "multijugador", "red_crear", "red_unirse", "red_internet", "red_sala", "red_opciones"]      # de _piedras, las que tapan todo; las demás son un tablero, con el mundo atrás o la pared de roca

const AVISO_DURA := 5000       # milisegundos
const REPITEN := [KEY_UP, KEY_DOWN, KEY_LEFT, KEY_RIGHT, KEY_PAGEUP, KEY_PAGEDOWN, KEY_TAB]

var i: Interfaz3D
var hoja := ""                 # "portada" y "un_jugador" (sin una partida en curso), "principal" (con una), "creditos", "nueva", "guardar", "cargar", "idioma", "teclado", "opciones", "calidad" (con la calidad gráfica y la pantalla completa), "final", "salon", "enciclopedia", "escenarios", "lecciones", "pregunta" o "" cerrado
var nueva := MenuNueva.new()
var creditos := MenuCreditos.new()
var partidas := MenuPartidas.new()
var piedra: HojaMenu           # la hoja de piedra que se ve, o la última
var empieza := false           # se está armando una partida: hay que dibujar el mundo, aunque lo tape el menú
var enciclopedia := MenuEnciclopedia.new()
var opciones := MenuOpciones.new()
var final := MenuFinal.new()
var salon := MenuSalon.new()
var escenarios := MenuEscenarios.new()
var lecciones := MenuLecciones.new()
var red := MenuRed.new()
var puesto := 0                # en cuál del salón de la fama entró la partida que terminó, o 0

var _tapa := ColorRect.new()
var _aviso := ""
var _se_va := 0                # cuándo se va ese aviso, en milisegundos; 0, cuando lo saque quien lo puso
var _pregunta := {}            # texto, si, no: qué hacer. Además puede llevar rotulos (los dos botones, en textos.cpp), esc, y motivo: por qué no se puede decir que sí
var _camino: Array[String] = []      # las hojas por las que se llegó a ésta, con ella al final: Esc vuelve a la anterior
var _piedras := {}             # cada hoja de piedra queda armada, así volver a abrirla no cuesta nada: "portada", "nueva", "creditos"..., y "pared", la roca de atrás de un tablero
var _debajo := ""              # la hoja que se ve atrás de una pregunta
var _calentada := false
var _novedades := false        # hay algo nuevo que decir de la actualización
var _calentar := []            # las que faltan preparar, una por cuadro: [hoja, solapa o página]
var _tapado := false           # el mundo, apagado por este menú
var _estaba_apagado := false
var _dicen := {}               # [ruta, cuándo] -> lo que dice el archivo: leerlos todos en cada vuelta sería lento


func _init() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_STOP
	visible = false
	_tapa.color = Color(0, 0, 0, 0.45)
	_tapa.mouse_filter = MOUSE_FILTER_IGNORE
	_tapa.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	add_child(_tapa)
	for cual: String in ["pared", "nueva", "creditos", "escenarios", "lecciones", "opciones", "teclado", "final", "salon", "enciclopedia", "partidas", "principal", "calidad", "idioma", "multijugador", "red_crear", "red_unirse", "red_internet", "red_sala", "red_opciones", "portada", "pregunta"]:      # la portada tapa a las otras mientras se preparan, y una pregunta va encima de todas
		_piedras[cual] = HojaMenu.new()
		_piedras[cual].visible = false
		add_child(_piedras[cual])
	piedra = _piedras.portada


func _ready() -> void:
	PreferenciasInterfaz.leer(i)


func abrir(cual := "principal") -> void:
	if cual == "final" and i.sim.reporte(Simulacion.REPORTE_FINAL, 0, 0) == "":      # se vuelve a esa hoja, pero la otra partida no llegó a empezar
		cual = "principal"
	if cual == "principal" and not _en_curso():
		cual = "portada"
	if not visible or cual in ["principal", "portada"]:
		_camino.clear()
	_camino.erase("pregunta")          # ya se contestó: a ésa no se vuelve
	if cual in _camino:
		_camino.resize(_camino.find(cual))
	_camino.append(cual)
	var de_una_pregunta := hoja == "pregunta" and _debajo == cual
	if cual == "pregunta" and hoja != "pregunta":
		_debajo = hoja if visible else ""
	var de := hoja if visible else ""
	hoja = cual
	_aviso = ""
	visible = true
	i.obra.dejar()
	if hoja == "nueva":
		nueva.abrir(self)
	elif hoja == "creditos":
		creditos.abrir(self)
	elif hoja == "opciones" and not de in ["idioma", "teclado", "calidad", "pregunta"]:
		opciones.abrir(self)
	elif hoja == "final" and not de in ["nueva", "salon", "pregunta"]:
		final.pagina = 0
	elif hoja == "salon":
		salon.del_original = false
	elif hoja in ["escenarios", "lecciones"]:
		(get(hoja) as MenuParaElegir).abrir()
	elif hoja in ["cargar", "guardar"] and not de_una_pregunta:
		partidas.abrir(self)
	if MenuRed.es_de_red(hoja):
		red.abrir(self, de)
	elif MenuRed.es_de_red(de) and hoja != "pregunta":
		red.salir()
	piedra.marcar("")
	armar()


## Para una captura: "portada", "un_jugador", "idioma", "nueva:avanzadas1", "creditos:6" (la página), y con "+multijugador" al final, ese botón marcado.
func mostrar(que: String) -> void:
	var cual := que.get_slice("+", 0)
	abrir("portada")
	if cual.begins_with("pregunta:"):      # "pregunta:pregunta_salir", encima de la portada
		preguntar(_t(cual.get_slice(":", 1)), atras, abrir)
	elif cual == "actualizacion":
		MenuPortada.tocar_actualizacion(self)
	elif cual == "buscar_actualizaciones":
		abrir("calidad")
		MenuCalidad.buscar_actualizaciones(self)
	elif cual != "portada":
		abrir(cual.get_slice(":", 0))
	if cual.begins_with("nueva:"):
		nueva.hoja = cual.get_slice(":", 1)
	elif cual.begins_with("creditos:"):
		creditos.pagina = int(cual.get_slice(":", 1)) - 1
	elif cual.begins_with("enciclopedia:"):
		enciclopedia.ver(int(cual.get_slice(":", 1)), int(cual.get_slice(":", 2)))
	elif cual.begins_with("escenarios:") or cual.begins_with("lecciones:"):
		(get(cual.get_slice(":", 0)) as MenuParaElegir)._mover(int(cual.get_slice(":", 1)) - 1)
	armar()
	piedra.marcar(que.get_slice("+", 1) if "+" in que else "")


func cerrar() -> void:
	if not i.p.hay_partida:
		return
	hoja = ""
	visible = false
	for cual: String in _piedras:
		_piedras[cual].visible = false
	_mirar_el_mundo()
	_despejar()


## A la hoja anterior; desde la primera, a la partida. A una pregunta le contesta que no.
func atras() -> void:
	if empieza:                          # se está armando la partida: cerrar acá la mostraría a medio poner, y en red la cortaría
		return
	if hoja == "pregunta":
		(_pregunta.get("esc", _pregunta.no) as Callable).call()
	elif hoja == "red_sala":
		red.dejar_sala()
	elif _camino.size() > 1:
		abrir(_camino[-2])
	elif i.p.sigue:
		cerrar()
	elif not hoja in ["principal", "portada"]:          # terminada, no hay partida a la que volver
		abrir()


func _en_curso() -> bool:
	return i.p.hay_partida and i.p.sigue


# Cuál de _piedras es la de esa hoja
func _de_quien(cual: String) -> String:
	if cual == "idioma":               # en la portada tapa las espadas, como en el 2D; desde las opciones va encima
		return "idioma" if _sobre_las_opciones() else "portada"
	return {"cargar": "partidas", "guardar": "partidas"}.get(cual, cual if cual in _piedras else "portada")


func _sobre_las_opciones() -> bool:
	return _en_curso() or _camino.size() > 1 and _camino[-2] == "opciones"


## Una pregunta de sí o no. "mas": ver _pregunta.
func preguntar(texto: String, si: Callable, no: Callable, mas := {}) -> void:
	_pregunta = {"texto": texto, "si": si, "no": no}.merged(mas)
	abrir("pregunta")


# Con el teclado, como en el 2D: Intro, o la primera letra de lo que dice cada botón, si no es la misma. Con uno marcado, Intro es ése
func _contestar(e: InputEventKey) -> void:
	var intro := e.keycode in [KEY_ENTER, KEY_KP_ENTER]
	if intro and piedra.apretar_marcado():
		return
	var letras: Array = _rotulos().map(func(que: String) -> String: return _t(que).left(1).to_lower())
	var cual := letras.find(String.chr(e.unicode).to_lower()) if e.unicode and letras[0] != letras[1] else -1
	if (cual == 0 or intro) and not _pregunta.get("motivo", 0):
		(_pregunta.si as Callable).call()
	elif cual == 1:
		(_pregunta.no as Callable).call()
	else:
		piedra.tecla(e)


func _rotulos() -> Array:
	return _pregunta.get("rotulos", ["si", "no"])


func olvidar() -> void:
	_dicen.clear()                 # la fecha depende del idioma


func avisar(que: String, dura := AVISO_DURA) -> void:
	_aviso = que
	_se_va = 0 if empieza else Time.get_ticks_msec() + dura
	armar()


## Cambió algo de la actualización: el botón de la portada lo dice, en el cuadro que viene. Acá no se arma nada: el aviso puede llegar mientras se está armando, porque
## al esperar una textura Godot atiende lo pendiente, y dos veces a la vez deja piezas perdidas
func hay_novedades() -> void:
	_novedades = true


## Saca ese aviso, si sigue siendo el que está.
func callar(que: String) -> void:
	if _aviso == que:
		avisar("")


# Tapado por una hoja entera, el mundo no se dibuja: así el menú va igual de rápido con cualquier partida atrás. Si alguien ya lo había apagado, queda como estaba
func _mirar_el_mundo() -> void:
	var tapado := visible and not empieza and ENTERAS.any(func(cual: String) -> bool: return _piedras[cual].visible)
	if tapado != _tapado:
		_tapado = tapado
		if tapado:
			_estaba_apagado = get_viewport().disable_3d
		get_viewport().disable_3d = tapado or _estaba_apagado


# Con la hoja de la calidad la partida está a la vista: sin las noticias, los mensajes ni la ayuda, que quedarían a medio tapar
func _despejar() -> void:
	var estorban := visible and hoja == "calidad"
	i.avisos.modulate.a = 0.0 if estorban else 1.0
	i._ayuda.modulate.a = 0.0 if estorban or not PreferenciasInterfaz.de("ayuda") else 1.0


# Un aviso se va también apenas se hace algo
func _input(e: InputEvent) -> void:
	if visible and _aviso and _se_va and (e is InputEventKey or e is InputEventMouseButton) and e.is_pressed() and not e.is_echo():
		callar(_aviso)


## Todas las teclas del menú pasan por acá, y cada una hace una sola cosa: si contesta una pregunta, la hoja que vuelve no la ve. Por eso se la da por
## atendida antes de hacer nada. Mantenida apretada, sólo repiten las que recorren una lista: un Intro largo no contesta dos veces.
func _unhandled_key_input(e: InputEvent) -> void:
	var t := e as InputEventKey
	if not visible or not piedra.visible or not t.pressed or t.keycode in [KEY_F11, TecladoInterfaz.LUZ]:
		return
	get_viewport().set_input_as_handled()
	if empieza or t.echo and not t.keycode in REPITEN:
		return
	if hoja == "principal" and MenuPartida.atajo(self, t) or t.ctrl_pressed or t.alt_pressed or t.meta_pressed:
		return
	if hoja == "pregunta":
		_contestar(t)
		return
	if hoja == "final" and t.keycode in [KEY_PAGEDOWN, KEY_PAGEUP]:
		final.pasar()
	elif hoja == "enciclopedia" and t.keycode in [KEY_PAGEDOWN, KEY_PAGEUP]:
		enciclopedia.pasar(1 if t.keycode == KEY_PAGEDOWN else -1)
	elif hoja == "creditos" and t.keycode in [KEY_RIGHT, KEY_LEFT, KEY_SPACE, KEY_PAGEDOWN, KEY_PAGEUP, KEY_ENTER, KEY_KP_ENTER]:
		if not (t.keycode in [KEY_ENTER, KEY_KP_ENTER] and piedra.apretar_marcado()):
			creditos.pasar(-1 if t.keycode in [KEY_LEFT, KEY_PAGEUP] else 1)
	else:
		piedra.tecla(t)


# En la pared: en los créditos, un clic pasa de página; en la lista de idiomas, la cierra. El otro botón vuelve, como en el 2D
func _gui_input(e: InputEvent) -> void:
	var b := e as InputEventMouseButton
	if b == null or not b.pressed:
		return
	if hoja == "creditos":
		if b.button_index == MOUSE_BUTTON_LEFT:
			creditos.pasar()
		elif b.button_index == MOUSE_BUTTON_RIGHT:
			atras()
	elif hoja == "final" and b.button_index == MOUSE_BUTTON_LEFT:
		final.pasar()
	elif not hoja in ["portada", "pregunta", "final"] and b.button_index == MOUSE_BUTTON_RIGHT:
		atras()
	elif hoja == "idioma" and b.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT]:
		atras()


func _process(_delta: float) -> void:
	if visible and MenuRed.es_de_red(hoja) and not empieza:
		red.atender()
	if _calentar and not i.p.preparando:      # mientras la placa se prepara sólo va la pared, y armar otra hoja la pondría de nuevo encima, una vez por cuadro
		_preparar(_calentar.pop_front())
	elif _novedades and hoja == "portada" and visible and not empieza:
		_novedades = false
		armar()
	if _aviso and _se_va and Time.get_ticks_msec() > _se_va:
		callar(_aviso)


func armar() -> void:
	if not visible:
		return
	ArteMenus.pedir()
	var ya_se_juega := empieza and i.p.hay_partida and not i.p.preparando      # se está midiendo la placa con el mapa ya dibujado: que no lo tape nada más que el aviso
	piedra = _piedras["pared" if ya_se_juega else _de_quien(hoja)]
	var se_ven := [piedra]
	if hoja == "pregunta" and _debajo:
		se_ven.append(_piedras[_de_quien(_debajo)])
	elif hoja == "idioma" and "opciones" in _camino:
		se_ven.append(_piedras.opciones)
	if i.p.preparando:
		piedra = _piedras.pared
		se_ven = [piedra]
	elif not i.p.hay_partida and not se_ven.any(func(h: HojaMenu) -> bool: return ENTERAS.any(func(cual: String) -> bool: return _piedras[cual] == h)):
		se_ven.append(_piedras.pared)
	for cual: String in _piedras:
		_piedras[cual].visible = _piedras[cual] in se_ven
	_tapa.visible = not ya_se_juega and hoja != "calidad"      # ahí se elige mirando la partida
	_despejar()
	_mirar_el_mundo()
	if _piedras.pared.visible and piedra != _piedras.pared:
		_piedras.pared.empezar()
		_poner_la_pared()
		_piedras.pared.terminar()
	_armar_la_piedra()
	if hoja == "portada" and not _calentada:
		_calentada = true
		for s: String in MenuNueva.HOJAS:
			_calentar.append(["nueva", s])
		for k in MenuCreditos.PAGINAS.size():
			_calentar.append(["creditos", k])
		_calentar.append([])


# Las otras hojas, atrás de la portada, una por cuadro apenas se abre el programa: ahí la placa arma sus programas y se dibujan las letras. Al abrirlas después, la
# imagen no se para. Con una lista vacía, o si ya se fue a otra, se esconden
func _preparar(cual: Array) -> void:
	if cual.is_empty() or hoja != "portada" or not visible:
		_calentar.clear()
		ArteMenus.tomar()
		for k: String in ["nueva", "creditos"]:
			_piedras[k].visible = _piedras[k] == piedra and visible
		return
	piedra = _piedras[cual[0]]
	piedra.visible = true
	hoja = cual[0]
	if hoja == "nueva":
		nueva.abrir(self)
		nueva.hoja = cual[1]
	else:
		creditos.pagina = cual[1]
	_armar_la_piedra()
	hoja = "portada"
	piedra = _piedras.portada


## Las hojas de atrás ya están: ver _preparar()
func preparado() -> bool:
	return _calentada and _calentar.is_empty()


func _poner_la_pared() -> void:
	_piedras.pared.pared("fondo", 195.0)
	_piedras.pared.imagen("logo", Rect2(168, 0, 466, 182), "logo")


func _armar_la_piedra() -> void:
	piedra.empezar()
	if i.p.preparando:
		_poner_la_pared()
	if not (empieza and (i.p.hay_partida or i.p.preparando)):      # si no, sus botones se podrían tocar mientras se arma el mundo
		match hoja:
			"nueva": nueva.armar()
			"cargar", "guardar": partidas.armar(self)
			"pregunta": _armar_la_pregunta()
			"principal": MenuPartida.armar(self)
			"teclado": MenuTeclado.armar(self)
			"multijugador", "red_crear", "red_unirse", "red_internet", "red_sala", "red_opciones": red.armar(self)
			"calidad": MenuCalidad.armar(self)
			"creditos", "escenarios", "lecciones", "opciones", "final", "salon", "enciclopedia": get(hoja).armar(self)
			"idioma" when _sobre_las_opciones(): MenuPortada.lista_de_idiomas(self, piedra)
			_: MenuPortada.armar(self)
	if _aviso and not empieza and not hoja in ["cargar", "guardar"]:      # donde no tape ningún botón: en el menú de la partida, abajo del tablero
		var r := Rect2(150, 540, 500, 40) if hoja == "principal" else Rect2(200, 174 if hoja in ["portada", "un_jugador"] else 5, 400, 34)      # en la portada, entre el logo y las espadas
		piedra.losa("aviso_atras", r, {"radios": Vector2(1.5, 1.5), "canto": 3.0, "alto": 1.0, "filete": 1.0, "sombra": 4.0})
		piedra.letra("aviso_abajo", r.grow_individual(-8, 0, -8, 0), _aviso, "rotulo", {"renglones": 2})
	elif _aviso and empieza:           # como el cartel del 2D mientras se arma el mapa (NEWWORLD)
		piedra.losa("cartel", Rect2(267, 225, 266, 149), {"radios": Vector2(3, 3), "canto": 5.0, "alto": 1.2, "filete": 1.2, "hilo": 7.0, "sombra": 6.0, "tono": Color(1.0, 0.98, 0.94)})
		piedra.letra("aviso", Rect2(285, 243, 230, 113), _aviso, "encabezado", {"renglones": 4})
	piedra.terminar()


func _t(que: String) -> String:
	return i.sim.texto(que)


## La computadora contra la computadora.
func ver_jugar() -> void:
	_empezar({"modo": "demo", "semilla": randi() % 9999 + 1, "reinos": 7, "dificultad": 4})


# Si hay una en curso, pregunta. Al que perdió y se quedó mirando, no
func _empezar(opciones: Dictionary) -> void:
	if i.p.hay_partida and i.p.sigue and i.indice.jugador:
		preguntar(_t("pregunta_dejar"), func() -> void:
			abrir()
			i.p.elegir(opciones), func() -> void: abrir())
	else:
		i.p.elegir(opciones)


# Donde guarda el juego 2D: la carpeta de SKCONFIG, si está puesta, y si no las de Sys::set_config_dir y ./sk jugar --visible. En una prueba,
# nunca las de quien juega
func _carpetas() -> PackedStringArray:
	var pedida := OS.get_environment("SKCONFIG")
	if pedida or i.p.automatica:
		return [pedida if pedida else OS.get_user_data_dir().path_join("pruebas")]
	var suyas := Instalado.partidas()
	return [suyas] if Instalado.si() else [ProjectSettings.globalize_path("res://").path_join("../partidas").simplify_path(), suyas]


# Con las otras partidas: donde está la que se cargó o se guardó recién o, si no, en la primera que exista
func carpeta_para_guardar() -> String:
	var hay := _carpetas()
	if i.p.archivo.get_base_dir() in hay:
		return i.p.archivo.get_base_dir()
	for c in hay:
		if DirAccess.dir_exists_absolute(c):
			return c
	DirAccess.make_dir_recursive_absolute(hay[-1])
	return hay[-1]


# [cuándo, ruta], la más nueva primero
func _guardadas() -> Array:
	var hay := []
	for carpeta in _carpetas():
		if DirAccess.dir_exists_absolute(carpeta):
			for a in DirAccess.get_files_at(carpeta):
				if a.get_extension().to_upper() == "SAV":
					var esta := [FileAccess.get_modified_time(carpeta.path_join(a)), carpeta.path_join(a)]
					if dice_de(esta):      # lo que no es una partida no figura
						hay.append(esta)
	for ruta in i.p.clasica.para_cargar():      # lo que se jugó en el 2D y no se guardó
		var esta := [FileAccess.get_modified_time(ruta), ruta]
		if dice_de(esta):
			hay.append(esta)
	hay.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	return hay


## Lo que dice el archivo de una de _guardadas(): el rey, la fecha del juego, el color, y cuándo se guardó. Vacío si no es una partida.
func dice_de(a: Array) -> PackedStringArray:
	if not _dicen.has(a):
		var dice: PackedStringArray = i.sim.que_partida(a[1]).split("\t")
		_dicen[a] = PackedStringArray() if dice.size() < 3 else dice.slice(0, 3) + PackedStringArray([Time.get_datetime_string_from_unix_time(a[0] + int(Time.get_time_zone_from_system().bias) * 60, true).left(16)])
	return _dicen[a]


func _guardar_en(ruta: String, pisar: bool) -> void:
	_dicen.clear()
	var dice := _t("guardada") % ruta.get_file() if i.p.guardar(ruta, pisar) else _t("no_guardo")
	if _camino[0] == "guardar":        # con la tecla, sin pasar por el menú: a la partida
		cerrar()
		i.avisar(dice)
	else:
		abrir()
		avisar(dice)


# Un cartel encima de lo que se estaba viendo, que queda quieto abajo, como box.ask() del 2D
func _armar_la_pregunta() -> void:
	var h := piedra
	h.pieza("no_se_toca", Rect2(), func() -> Control:
		var v := ColorRect.new()
		v.color = Color(0, 0, 0, 0.30)
		return v)
	h._hay["no_se_toca"].mide = func(_u: float) -> void:
		h._hay["no_se_toca"].pieza.position = Vector2.ZERO
		h._hay["no_se_toca"].pieza.size = h.size
	var texto: String = _pregunta.texto
	var motivo: int = _pregunta.get("motivo", 0)
	var alto := 74.0 + 24.0 * clampf(ceilf(texto.length() / 34.0) + texto.count("\n"), 1.0, 9.0) + (34.0 if motivo else 0.0)
	var r := Rect2(190, 300 - alto / 2.0, 420, alto)
	h.losa("tablero", r, {"radios": Vector2(1.5, 1.5), "canto": 3.6, "alto": 1.2, "filete": 1.2, "hilo": 5.6, "sombra": 6.0, "tono": Color(1.0, 0.98, 0.94)})
	h.letra("pregunta", Rect2(r.position + Vector2(18, 12), Vector2(384, alto - (60.0 if not motivo else 94.0))), texto, "solapa", {"renglones": 12})
	if motivo:
		h.letra("motivo", Rect2(r.position + Vector2(18, alto - 80.0), Vector2(384, 34)), i.sim.nombre("v", motivo), "rotulo", {"renglones": 2})
	var dicen := _rotulos()
	for k in 2:
		h.boton(["si", "no"][k], Rect2(r.position + Vector2([94, 220][k], alto - 44.0), Vector2(106, 30)), {"texto": _t(dicen[k]).trim_suffix("."), "tocar": [_pregunta.si, _pregunta.no][k], "estilo": "solapa",
				"grupo": "si_y_no", "cuida": true, "motivo": i.sim.nombre("v", motivo) if motivo and k == 0 else ""})
