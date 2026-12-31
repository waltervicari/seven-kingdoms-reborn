# Los menús de piedra (G-86): la portada, «Un jugador», la partida nueva con sus cuatro solapas y los créditos. Que cada texto entre en su lugar, en los ocho
# idiomas y con ventanas de 1280 x 720 a 3840 x 2160; que se recorran con el teclado y con el mouse; que «Multijugador» abra lo suyo (jugar en red: probar_red.gd); y a qué
# dirección va el enlace de los créditos, sin abrirla: acá la función que abre es otra.
#
#   ./sk godot partida3d -- --menu=portada --prueba=menus --carpeta=/ruta     con la placa: además, una captura de cada hoja y cuánto tarda en abrir
#
# GPL-3.0-or-later. Parte de 7k-moderno.
extends Node

const HOJAS := ["portada", "un_jugador", "idioma", "nueva:basicas", "nueva:avanzadas1", "nueva:avanzadas2", "nueva:objetivos", "creditos:1", "creditos:2", "creditos:3", "creditos:4",
		"creditos:5", "creditos:6", "cargar", "escenarios", "lecciones", "pregunta:pregunta_dejar", "opciones", "opciones", "calidad", "teclado", "salon", "enciclopedia:1:1", "enciclopedia:7:3", "enciclopedia:8:1", "multijugador", "red_crear"]
const TAMANOS := [Vector2i(1280, 720), Vector2i(1024, 768), Vector2i(1920, 1080), Vector2i(2560, 1080), Vector2i(3840, 2160)]

@onready var p := get_parent() as Partida3D
@onready var i := p.interfaz
@onready var m := i.menu
var bien := true
var hecho: Array[String] = []
var clics := 0
var _raton := Vector2.ZERO


func _ready() -> void:
	var dibuja := DisplayServer.get_name() != "headless"
	await _cuadros(4)
	if dibuja:
		await _como_abre()
	await _textos_enteros()
	get_window().size = Vector2i(1920, 1080)
	i.poner_idioma("es", false)
	await _cuadros(3)
	await _con_teclado()
	await _con_mouse()
	await _intro()
	await _creditos()
	if dibuja and p.argumentos.has("carpeta"):
		await _capturas()
	var laminas := Viejo3D.laminas(i.sim)
	comprobar(laminas[1].is_empty() and laminas[0] > 100, "%d láminas, carteles y botones de las lecciones, todos nuevos" % laminas[0] + ("" if laminas[1].is_empty() else ". Faltan: " + ", ".join(laminas[1])))
	comprobar.callv(Viejo3D.pedidos(i.sim))
	for h in hecho:
		print("  ", h)
	print("JUGAR ", JSON.stringify({"bien": bien, "clics": clics, "comprobadas": hecho.size(), "segundos": Time.get_ticks_msec() / 1000, "sonido": AudioServer.get_driver_name()}))
	Entidades3D.salir(get_tree(), 0 if bien else 1)


func comprobar(condicion: bool, que: String) -> bool:
	hecho.append(que if condicion else "NO: " + que)
	bien = bien and condicion
	return condicion


func _cuadros(n: int) -> void:
	for k in n:
		await get_tree().process_frame


func _letras() -> Array:
	return m.piedra.find_children("*", "Label", true, false).filter(func(l: Node) -> bool: return l is LetraMenu and l.text != "" and l.is_visible_in_tree())


# Lo que se corre con la barra puede estar más abajo de lo que se ve
func _en_una_lista(n: Node) -> bool:
	return n != m.piedra and (n is ScrollContainer or _en_una_lista(n.get_parent()))


## Cada texto entra en su lugar con una letra que se lee, y al pasar de una solapa a otra ni las solapas ni los botones de abajo se corren.
func _textos_enteros() -> void:
	var mal := []
	var corridos := []
	var mirados := 0
	var menor := 1000.0
	for tamano: Vector2i in TAMANOS:
		get_window().size = tamano
		await _cuadros(3)
		for codigo: String in MenuInterfaz.IDIOMAS:
			i.poner_idioma(codigo, false)
			var lugares := {}
			for hoja: String in HOJAS:
				if hoja == "opciones":     # una vez con la música instalada y otra sin ella
					if not p.argumentos.erase("con_musica"):
						p.argumentos["con_musica"] = ""
				if hoja in ["teclado"]:
					i.teclado.modo = ["moderno", "clasico"][mirados % 2]
				m.mostrar(hoja)
				await _cuadros(2)
				var ventana := Rect2(Vector2.ZERO, m.piedra.size)
				for l: LetraMenu in _letras():
					mirados += 1
					menor = minf(menor, l.tamano * i.escala / tamano.y * 1080.0)
					if not l.entera() or l.tamano < LetraMenu.MINIMA or (not _en_una_lista(l) and not ventana.grow(1.0).encloses(l.get_global_rect())):
						mal.append("%s, en %s, a %s: «%s», letra %d en %s" % [hoja, codigo, tamano, l.text, l.tamano, l.size])
				if hoja.begins_with("nueva"):
					for clave: String in ["hoja_basicas", "hoja_objetivos", "empezar", "volver"]:
						var r := (m.piedra.find_child(clave, false, false) as Control).get_global_rect()
						if lugares.get(clave, r).position != r.position:
							corridos.append("%s en %s, %s" % [clave, codigo, hoja])
						lugares[clave] = r
	comprobar(mirados > 3000 and mal.is_empty(), "los %d textos de los menús de piedra entran en su lugar, en los nueve idiomas y en cinco ventanas" % mirados + ("" if mal.is_empty() else ": %d no, como\n      %s" % [mal.size(), "\n      ".join(mal.slice(0, 12))]))
	comprobar(corridos.is_empty(), "en las cuatro solapas de una partida nueva nada se corre%s" % ("" if corridos.is_empty() else ": " + ", ".join(corridos.slice(0, 6))))


# ---------- el teclado

func _tecla(cual: Key, mayus := false) -> void:
	for apretada: bool in [true, false]:
		var e := InputEventKey.new()
		e.keycode = cual
		e.shift_pressed = mayus
		e.pressed = apretada
		Input.parse_input_event(e)
		await _cuadros(2)


func _marcado() -> String:
	return m.piedra._marcado


func _con_teclado() -> void:
	m.abrir()
	await _cuadros(2)
	comprobar(m.hoja == "portada", "sin partida, el menú abre en la portada")
	var orden: Array = MenuPortada.PRINCIPAL.map(func(e: Array) -> String: return e[0])
	var fue := []
	for k in orden.size():
		await _tecla(KEY_DOWN)
		fue.append(_marcado())
	comprobar(fue == orden, "la flecha abajo recorre las siete espadas en orden: %s" % ", ".join(fue))
	await _tecla(KEY_DOWN)
	comprobar(_marcado() == "salir", "y en la última se queda")
	for k in orden.size() - 1 - orden.find("multijugador"):
		await _tecla(KEY_UP)
	comprobar(_marcado() == "multijugador", "la de arriba vuelve")
	await _tecla(KEY_ENTER)
	comprobar(m.hoja == "multijugador" and i.sim.red_hay(), "Intro en «Multijugador» abre crear o unirse")
	await _tecla(KEY_ESCAPE)
	comprobar(m.hoja == "portada", "y Esc vuelve")
	m.piedra.marcar("multijugador")
	await _tecla(KEY_UP)
	await _tecla(KEY_ENTER)
	comprobar(m.hoja == "un_jugador" and _marcado() == "", "Intro en «Un jugador» abre el segundo menú")
	await _tecla(KEY_DOWN)
	await _tecla(KEY_DOWN)
	await _tecla(KEY_ENTER)
	comprobar(m.hoja == "nueva" and m.nueva.hoja == "basicas", "y ahí, la segunda espada, la partida nueva")
	await _tecla(KEY_TAB)
	for solapa: String in ["avanzadas1", "avanzadas2", "objetivos"]:
		m.piedra.marcar("hoja_" + m.nueva.hoja)
		await _tecla(KEY_RIGHT)
		await _tecla(KEY_ENTER)
		comprobar(m.nueva.hoja == solapa and _marcado() == "hoja_" + solapa, "la flecha y el Intro pasan a la solapa «%s»" % i.sim.texto(solapa).replace("\n", " "))
	await _tecla(KEY_ESCAPE)
	comprobar(m.hoja == "un_jugador", "Esc vuelve un paso")
	await _tecla(KEY_ESCAPE)
	comprobar(m.hoja == "portada", "y otro")
	await _tecla(KEY_ESCAPE)
	comprobar(m.visible and m.hoja == "portada", "y en la portada se queda")


# ---------- la intro

func _intro() -> void:
	comprobar(IntroInterfaz.hay() and not IntroInterfaz.toca(p) and p.intro == null, "la intro está, y en una prueba no sale sola")
	for como: String in ["una tecla", "un clic"]:
		m.abrir()
		await _cuadros(2)
		m.piedra._hay["ver_intro"].pieza.pressed.emit()
		var it := p.intro
		if not comprobar(it != null and it.video.stream != null, "«%s» la muestra" % i.sim.texto("ver_intro")):
			return
		var hasta := Time.get_ticks_msec() + 15000
		while it.video.stream_position < 0.5 and Time.get_ticks_msec() < hasta:
			await get_tree().process_frame
		comprobar(it.video.is_playing() and it.video.stream_position >= 0.5 and it.video.bus == "Intro" and AudioServer.get_bus_send(AudioServer.get_bus_index("Intro")) == "Musica", "corre, con el volumen de la música")
		if como == "una tecla":
			await _tecla(KEY_ENTER)
		else:
			await _clic(Vector2(400, 229))
		comprobar(it.yendose and m.hoja == "portada" and not p.hay_partida, "%s la saltea, y el menú de atrás no lo recibe: %s" % [como, m.hoja])
		while p.intro and Time.get_ticks_msec() < hasta:
			await get_tree().process_frame
		comprobar(p.intro == null and Input.mouse_mode == Input.MOUSE_MODE_VISIBLE, "y queda el menú, con el mouse a la vista")


# ---------- el mouse

func _mover(donde: Vector2) -> void:
	var e := InputEventMouseMotion.new()
	e.position = donde * i.escala
	e.global_position = e.position
	e.relative = (donde - _raton) * i.escala
	Input.parse_input_event(e)
	_raton = donde
	await _cuadros(2)


func _clic(donde: Vector2, cual := MOUSE_BUTTON_LEFT, doble := false) -> void:
	clics += 1
	await _mover(donde)
	for apretado: bool in [true, false]:
		var e := InputEventMouseButton.new()
		e.button_index = cual
		e.pressed = apretado
		e.double_click = doble and apretado
		e.position = donde * i.escala
		e.global_position = e.position
		Input.parse_input_event(e)
		await _cuadros(1)
	await _cuadros(2)


func _medio(clave: String) -> Vector2:
	return (m.piedra.find_child(clave, false, false) as Control).get_global_rect().get_center()


func _con_mouse() -> void:
	m.abrir()
	await _cuadros(2)
	var dice := _letras().map(func(l: LetraMenu) -> String: return l.text)
	var nuestra: String = i.sim.texto("version:" + str(ProjectSettings.get_setting("application/config/version")))
	comprobar(MenuCreditos.MODERNIZADOR in dice and m.piedra.find_child("apellido", false, false) != null and dice.any(func(d: String) -> bool: return d.begins_with(MenuPortada.TITULO)) and i.sim.texto("derechos") in dice and nuestra in dice and i.sim.texto("basado_en") in dice, "la portada dice el nombre entero con «Reborn», los derechos de 1998, quién lo hizo, «%s» y «%s»" % [nuestra, i.sim.texto("basado_en")])
	await _clic(_medio("multijugador"))
	comprobar(m.hoja == "multijugador", "un clic en «Multijugador» abre crear o unirse")
	await _clic(_medio("volver"))
	comprobar(m.hoja == "portada", "y «Volver» vuelve")
	await _clic(_medio("un_jugador"))
	comprobar(m.hoja == "un_jugador", "un clic en «Un jugador» abre el segundo menú")
	await _clic(_medio("lecciones"), MOUSE_BUTTON_LEFT, true)
	comprobar(m.hoja == "un_jugador", "y el segundo de un doble clic no abre la espada que salió abajo del mouse")
	await _clic(_medio("nueva"))
	comprobar(m.hoja == "nueva", "y la segunda, la partida nueva")
	await _clic(_medio("hoja_avanzadas2"))
	await _clic(_medio("recursos+"))
	comprobar(m.nueva.hoja == "avanzadas2" and m.nueva.ajustes.recursos == 8 and m.nueva.ajustes.dificultad == MenuNueva.A_MEDIDA, "el + suma un yacimiento, y la dificultad queda a medida")
	await _clic(_medio("volver"))
	await _clic(_medio("volver"))
	comprobar(m.hoja == "portada", "«Cancelar» vuelve, de a un paso")
	await _clic(_medio("opciones"))
	comprobar((m.piedra.find_child("clasica", false, false) != null) == VistaClasica.hay(), "en las opciones está la vista clásica, si vino con el juego")
	await _clic(_medio("idioma"))
	comprobar(m.hoja == "idioma" and m.piedra.find_child("idioma_ru", false, false) != null, "el globo abre la lista de idiomas")
	await _clic(_medio("idioma_fr"))
	comprobar(m.hoja == "opciones" and i.idioma == "fr" and i.sim.texto("un_jugador") == "Un joueur", "elegir uno lo cambia en el momento y vuelve")
	await _clic(_medio("idioma"))
	await _clic(_medio("idioma_es"))
	await _clic(_medio("idioma"))
	await _clic(Vector2(300, 300))
	comprobar(m.hoja == "opciones" and i.idioma == "es", "y tocando afuera, la lista se cierra")
	await _tecla(KEY_ESCAPE)
	for clave: String in ["enciclopedia", "salon", "opciones"]:
		await _clic(_medio(clave))
		comprobar(m.hoja == clave and m.piedra.is_visible_in_tree(), "«%s» se abre" % i.sim.texto(clave))
		await _tecla(KEY_ESCAPE)
	await _clic(_medio("un_jugador"))
	for clave: String in ["lecciones", "cargar", "escenarios"]:
		await _clic(_medio(clave))
		comprobar(m.hoja == clave and m.piedra.is_visible_in_tree(), "«%s» se abre" % i.sim.texto(clave))
		await _tecla(KEY_ESCAPE)
	comprobar(m.hoja == "un_jugador" and m.piedra.find_child("demo", false, false) != null, "y está «%s»" % i.sim.texto("demo"))


# ---------- los créditos

func _creditos() -> void:
	m.abrir()
	await _cuadros(2)
	await _clic(_medio("creditos"))
	comprobar(m.hoja == "creditos" and m.creditos.pagina == 0, "«Créditos» abre los créditos")
	var nombres := []
	var c := m.creditos
	for k in MenuCreditos.PAGINAS.size() - 1:
		nombres.append_array(_letras().map(func(l: LetraMenu) -> String: return l.text))
		await _clic(Vector2(960, 540))
	var todos := " ".join(nombres)
	comprobar(["Trevor Chan", "Bjørn Lynne", "Loraine Elder", "Faisal Chughtai", "Christopher Yoder", "Infiltrator", "www.7kfans.com"].all(func(n: String) -> bool: return n in todos) and nombres.size() > 90,
			"las cinco páginas del original, con sus %d renglones" % nombres.size())
	comprobar(c.pagina == 5 and [MenuPortada.TITULO, MenuCreditos.MODERNIZADOR].all(func(d: String) -> bool: return d in _letras().map(func(l: LetraMenu) -> String: return l.text)), "y en la última, «%s: %s»" % [MenuPortada.TITULO, MenuCreditos.MODERNIZADOR])
	var iba := []
	c.abrir_web = func(cual: String) -> void: iba.append(cual)
	await _clic(_medio("web"))
	comprobar(iba == ["https://Walter.Vicari.ar"] and m.hoja == "creditos" and c.pagina == 5, "el enlace iría a %s, y no pasa de página" % ", ".join(iba))
	c.abrir_web = c._abrir_web
	c._abrir_web(MenuCreditos.WEB)
	comprobar(p.automatica and c.se_pidio == MenuCreditos.WEB, "y en una prueba, la función de verdad sólo anota la dirección: no abre ningún navegador")
	await _tecla(KEY_LEFT)
	comprobar(c.pagina == 4, "la flecha izquierda vuelve una página")
	await _tecla(KEY_RIGHT)
	await _tecla(KEY_RIGHT)
	comprobar(m.hoja == "portada", "y después de la última, el menú")


# ---------- con la placa

## La hoja más pesada, abierta por primera vez apenas arranca: cuánto dura el cuadro más largo. Y cuánto tarda la placa en cada una.
func _como_abre() -> void:
	var vp := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(vp, true)
	await _cuadros(90)
	var dice := []
	for hoja: String in ["portada", "un_jugador", "nueva:basicas", "portada", "nueva:basicas", "nueva:objetivos", "creditos:1", "creditos:4"]:
		var largo := 0.0
		var primeros := []
		var reloj_antes := Time.get_ticks_usec()
		m.mostrar(hoja)
		var reloj := reloj_antes
		var gpu: Array[float] = []
		var armar := Time.get_ticks_usec() - reloj_antes
		for k in 40:
			await get_tree().process_frame
			var ya := Time.get_ticks_usec()
			largo = maxf(largo, (ya - reloj) / 1000.0)
			primeros.append(roundi((ya - reloj) / 1000.0))
			reloj = ya
			if k > 8:
				gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(vp) + RenderingServer.viewport_get_measured_render_time_cpu(vp))
		gpu.sort()
		dice.append("MENU %s: el cuadro más largo al abrirla, %.1f ms (%.1f en armarla; los primeros, %s); después, %.2f ms por cuadro" % [hoja, largo, armar / 1000.0, primeros.slice(0, 8), gpu[gpu.size() / 2]])
	print("\n".join(dice))
	if p.argumentos.has("carpeta"):
		FileAccess.open(p.argumentos.carpeta.path_join("tiempos.txt"), FileAccess.WRITE).store_string("\n".join(dice))
	RenderingServer.viewport_set_measure_render_time(vp, false)


## --hojas=portada,nueva:objetivos@ru,portada@es@1280x720,nueva*: cuál, en qué idioma y de qué tamaño; con un asterisco, con el cartel de «Preparando el mapa»
func _capturas() -> void:
	for pedida: String in p.argumentos.get("hojas", ",".join(HOJAS)).split(","):
		var partes := pedida.split("@")
		var tamano := (partes[2] if partes.size() > 2 else "1920x1080").split("x")
		get_window().size = Vector2i(int(tamano[0]), int(tamano[1]))
		i.poner_idioma(partes[1] if partes.size() > 1 else "es", false)
		m.nueva = MenuNueva.new()          # como recién abierto el programa
		await _cuadros(3)
		m.mostrar(partes[0].trim_suffix("*"))
		if partes[0].ends_with("*"):       # con el cartel de cuando se arma el mapa
			m.avisar(i.sim.texto("preparando"))
		await _cuadros(30)
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(p.argumentos.carpeta.path_join("%s.png" % pedida.replace(":", "-").replace("+", "-").replace("@", "-").replace("*", "-aviso")))
