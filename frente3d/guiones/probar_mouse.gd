# Juega una partida corta sólo con el mouse: eventos de mouse de verdad, que entran por donde entran los de una persona, sobre lo que
# hay en la pantalla en ese momento. Recluta, funda un pueblo, entrena, construye un fuerte, pelea y contesta una propuesta, y cada
# vez mira en la simulación si pasó. Al final repite la grabación sin interfaz: tiene que ser la misma partida, paso por paso.
# La corre ./sk probar jugar3d (--prueba=jugar --carpeta=/ruta); --prueba=paneles, también ./sk probar paneles3d. Con --elegir=e12[:submenu] sólo elige eso, para una captura.
#
# GPL-3.0-or-later. Parte de 7k-moderno.
extends Node

const MERCADO := 4             # FIRM_*
const FABRICA := 2
const MINA := 6
const POSADA := 3
const VIKINGO := 4             # GOD_VIKING
const FUERTE := 5              # FIRM_CAMP
const CONSTRUCCION := 1        # SKILL_*
const LIDERAZGO := 2
const EN_OBRA := 98            # un mercado propio a medio construir, en la partida de ejemplo
const LISTAS := ["entrenar", "mudar", "impuesto", "subvencion", "construir", "fabricar", "investigar", "producir", "espias", "disfraz"]      # las que abre un botón del panel
const SIN_FIN := 200           # lo normal es que un contenedor se acomode menos de 12 veces en un cuadro
const DIBUJA_CADA := 4         # cuadros: ver _dibujar_o_no()

var p: Partida3D
var i: Interfaz3D
var sim: Simulacion
var carpeta := ""
var hecho: PackedStringArray = []
var bien := true
var clics := 0
var _raton := Vector2(960, 540)
var _mayus := false            # con Mayúsculas apretada: ver mayus()
var _con_borde := false        # si el borde de la pantalla seguía moviendo el mapa después de empezar
var _lugar := Vector2.ZERO     # el medio del pueblo que se mandó fundar
var _acomodos := {}            # contenedor -> cuántas veces se acomodó en este cuadro
var _cuadro := 0
var _maximo := 0
var _tarda := Vector2i.ZERO    # cuándo fue el cuadro anterior, y cuántas compilaciones iban
var _que_se_mira := ""
var _cortados := []            # las hojas a las que les falta alto, y entrarían
var _estirones := []           # los paneles que por un cuadro fueron más altos que antes y que después
var _de_tablas := {}           # lo que no entra en una tabla de un reporte -> dónde
var _sin_motivo := {}          # los botones apagados que no dicen por qué -> dónde
var _letras_chicas := {}       # lo que un botón dice con una letra demasiado chica, o con una palabra partida -> dónde
var _botones_leidos := 0
var _ayudas := {}              # ayuda -> cuánto mide su recuadro
var _tapan := {}               # botón -> dónde su ayuda lo tapa, a él o al de al lado
var _bajados := {}             # lo que no entraba y se bajó -> cuánto
var _se_vuelven := []          # los paneles que, bajados, no se quedan donde estaban al ponerse al día
var _mal_salio := []           # lo bueno que no va en verde, o lo malo que no va en rojo
var _ayuda_alta := ""          # la primera vez que el recuadro de ayuda de abajo salió mucho más alto que lo que dice
var _corridas := []            # las hojas de una partida nueva en las que un botón no está donde en la primera


func _ready() -> void:
	p = get_parent()
	i = p.interfaz
	sim = p.sim
	carpeta = p.argumentos.get("carpeta", "")
	if p.argumentos.has("elegir"):
		await _elegir(p.argumentos.elegir)
		return
	p.pasos_por_cuadro = 30                # con --fijo, dos corridas hacen lo mismo en el mismo paso, con la PC cargada o no
	p.camara.con_mouse = true              # como en una partida de verdad: si algo lo apaga al empezar, lo dice _camara()
	for n in i.find_children("*", "Container", true, false):
		_vigilar(n)
	get_tree().node_added.connect(_vigilar)
	get_tree().process_frame.connect(_mirar_la_de_abajo)
	get_tree().process_frame.connect(_dibujar_o_no)
	if p.argumentos.has("contar"):
		get_tree().process_frame.connect(_mirar_lo_que_tarda)
		printerr("%6.1f s  cargada" % [Time.get_ticks_msec() / 1000.0])
	for k in 5:
		await get_tree().process_frame
	_con_borde = p.camara.con_mouse
	p.camara.con_mouse = false             # el mouse va y viene por la pantalla: que no arrastre la cámara
	if p.argumentos.prueba == "perder":
		await perder()
	elif p.argumentos.prueba == "ganar":
		await ganar()
	elif p.argumentos.get("solo", "") == "camara":
		await _pausa(true)
		await _camara()
	elif p.argumentos.get("solo", "") == "calidad":
		await apretar("menu", "el menú")
		await _calidades()
	elif p.argumentos.get("solo", "") == "borrar":
		await _borrar_con_intro()
		await _cargar_en_pausa()
	elif p.argumentos.get("solo", "") == "teclado":
		await load("res://guiones/probar_teclado.gd").new(self).correr()
	elif p.argumentos.get("solo", "") == "angulo":
		await load("res://guiones/probar_angulo.gd").new(self).correr()
	elif p.argumentos.get("solo", "").begins_with("rutas"):          # --solo=rutas:1 y rutas:2, cada mitad por su lado; sin número, todo
		await load("res://guiones/probar_rutas.gd").new(self).correr(p.argumentos.solo.get_slice(":", 1) if ":" in p.argumentos.solo else "")
	elif p.argumentos.get("solo", "") == "apuro":
		await load("res://guiones/probar_apuro.gd").new(self).correr()
	elif p.argumentos.get("solo", "") == "arreglos":         # también abre varias
		await load("res://guiones/probar_arreglos.gd").new(self).correr()
	elif p.argumentos.get("solo", "") == "desaparecen":      # abre varias partidas: no hay una sola que repetir
		await load("res://guiones/probar_desaparecen.gd").new(self).correr()
	elif p.argumentos.get("solo", "") == "suprimir":
		await load("res://guiones/probar_suprimir.gd").new(self).correr()
	elif p.argumentos.get("solo", "") == "aprender":
		var aprender = load("res://guiones/probar_aprender.gd").new(self)
		if p.argumentos.prueba == "paneles":      # para no esperar a los demás
			await aprender.hojas()
		else:
			await aprender.jugando()
	elif p.argumentos.get("solo", "").begins_with("lecciones"):      # --solo=lecciones:2,9
		await load("res://guiones/probar_lecciones.gd").new(self).correr(p.argumentos.solo.get_slice(":", 1))
	elif p.argumentos.prueba == "botones":
		var guardada := await botones()
		await _repetir()
		await _cargar(guardada)
		await _al_menu_principal()
	elif p.argumentos.prueba == "de_todo":
		if p.argumentos.get("solo", "") == "dueno":
			await cambian_de_dueno()
		else:
			await de_todo()
		await _repetir()
	elif p.argumentos.prueba == "paneles":
		if p.argumentos.get("solo", "") == "etnia":
			await load("res://guiones/probar_etnia.gd").new(self).correr()
		else:
			await paneles()
	elif p.argumentos.prueba == "noticias":
		await _noticias_menores()
	elif p.argumentos.prueba == "nueva":
		await nuevas()
	else:
		await jugar()
		await _pausa(true)
		await _las_importantes()
		await _pausa(false)
		await _repetir()
	comprobar(_ayuda_alta == "", "la ayuda de abajo nunca sale más alta que lo que dice" + ("" if _ayuda_alta == "" else ": " + _ayuda_alta))
	comprobar.callv(Viejo3D.pedidos(sim))
	for h in hecho:
		print("  ", h)
	if carpeta:                            # si sale bien, ./sk no muestra ninguna
		FileAccess.open(carpeta.path_join("comprobado.txt"), FileAccess.WRITE).store_string("\n".join(hecho))
	print("JUGAR ", JSON.stringify({"bien": bien, "clics": clics, "comprobadas": hecho.size(), "segundos": Time.get_ticks_msec() / 1000, "sonido": AudioServer.get_driver_name()}))
	Entidades3D.salir(get_tree(), 0 if bien else 1)


# Con lo que se dibujó en el cuadro anterior. En el primero de una partida partía el texto letra por letra, y era una franja de arriba a abajo
func _mirar_la_de_abajo() -> void:
	var a: Control = i._ayuda
	if Engine.get_process_frames() > 0 and get_window().size.x > 1000 and a.is_visible_in_tree() and a.size.y > 150.0 and _ayuda_alta == "":      # sin pantalla, nace de 64 x 64
		_ayuda_alta = "%s, en el cuadro %d" % [a.get_global_rect(), Engine.get_process_frames()]


# Se dibuja uno de cada cuatro cuadros. En una pantalla virtual cada uno se copia a mano de la placa a la memoria: con la PC ocupada, en 4K eran 0,3 s, y ahí se
# iba casi todo el tiempo de la prueba. Lo que se comprueba pasa igual en todos: el mouse, los paneles, la cámara y la partida no esperan al dibujo, y quien mira
# una imagen espera a que esté (frame_post_draw)
func _dibujar_o_no() -> void:
	RenderingServer.render_loop_enabled = Engine.get_process_frames() % DIBUJA_CADA == 0 or DisplayServer.get_name() == "headless"


# Con --contar: los cuadros de más de medio segundo, y si fue por compilar cómo se dibuja algo que recién aparece
func _mirar_lo_que_tarda() -> void:
	var ahora := Time.get_ticks_msec()
	var van := 0
	for cual in [RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_CANVAS, RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_MESH, RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_SURFACE,
			RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_DRAW, RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_SPECIALIZATION]:
		van += RenderingServer.get_rendering_info(cual)
	if _tarda and ahora - _tarda.x > 500:
		printerr("%6.1f s  cuadro %d de %.1f s, %d compilaciones" % [ahora / 1000.0, Engine.get_process_frames(), (ahora - _tarda.x) / 1000.0, van - _tarda.y])
	_tarda = Vector2i(ahora, van)


# Un panel que no termina de acomodarse no sale nunca del cuadro: llena la cola de mensajes de Godot, que se cae lejos y sin decir por qué
# (G-29). Acá se corta antes, y dice cuál es. De adentro de un cuadro sin fin no se sale con quit()
func _vigilar(n: Node) -> void:
	if n is Container:
		(n as Container).sort_children.connect(_se_acomodo.bind(n))


func _se_acomodo(n: Container) -> void:
	if _cuadro != Engine.get_process_frames():
		_cuadro = Engine.get_process_frames()
		_acomodos.clear()
	_acomodos[n] = _acomodos.get(n, 0) + 1
	_maximo = maxi(_maximo, _acomodos[n])
	if _acomodos[n] == SIN_FIN:
		print("  NO: un panel se acomoda sin fin%s: %s" % [_que_se_mira, _de_quien(n)])
		OS.kill(OS.get_process_id())


func _de_quien(n: Node) -> String:
	var a := n
	while a != i and (a.get_script() == null or a == n):
		a = a.get_parent()
	return "«%s», de %s" % [n.name, (a.get_script() as Script).get_global_name()]


# ---------- la mano

# En píxeles de la ventana, como llegan del sistema: la interfaz los pasa a los suyos
func _evento(e: InputEventMouse, donde: Vector2) -> void:
	e.position = donde * i.escala
	e.global_position = e.position
	e.shift_pressed = _mayus
	Input.parse_input_event(e)
	_raton = donde


func mover(donde: Vector2, boton := 0) -> void:
	var e := InputEventMouseMotion.new()
	e.relative = (donde - _raton) * i.escala
	e.button_mask = boton
	_evento(e, donde)
	await _cuadros(2)


func _boton(donde: Vector2, cual: int, apretado: bool, doble := false) -> void:
	var e := InputEventMouseButton.new()
	e.button_index = cual
	e.pressed = apretado
	e.double_click = doble
	e.button_mask = 1 << (cual - 1) if apretado else 0
	_evento(e, donde)
	await _cuadros(1)


func clic(donde: Vector2, cual := MOUSE_BUTTON_LEFT) -> void:
	clics += 1
	await mover(donde)
	BotonInterfaz.con_calma()              # las pruebas van de un botón a otro más rápido que nadie; los apurados los prueba probar_apuro.gd
	await _boton(donde, cual, true)
	await _boton(donde, cual, false)
	await _cuadros(1)


## Sin pantalla, la ventana nace de 64 x 64.
func con_tamano() -> void:
	if get_window().size.x < 200:
		get_window().size = Vector2i(1920, 1008)
	await _cuadros(4)


## Dos clics seguidos: el segundo llega marcado, como lo manda el sistema.
func doble_clic(donde: Vector2, cual := MOUSE_BUTTON_LEFT) -> void:
	await clic(donde, cual)
	await _boton(donde, cual, true, true)
	await _boton(donde, cual, false)
	await _cuadros(1)


## Desde acá, con la tecla Mayúsculas apretada, o ya sin ella.
func mayus(si: bool) -> void:
	_mayus = si
	var e := InputEventKey.new()
	e.keycode = KEY_SHIFT
	e.pressed = si
	Input.parse_input_event(e)
	await _cuadros(1)


func arrastrar(a: Vector2, b: Vector2) -> void:
	clics += 1
	await mover(a)
	await _boton(a, MOUSE_BUTTON_LEFT, true)
	for k in 4:
		await mover(a.lerp(b, (k + 1) / 4.0), MOUSE_BUTTON_MASK_LEFT)
	await _boton(b, MOUSE_BUTTON_LEFT, false)
	await _cuadros(1)


func _cuadros(n: int) -> void:
	for k in n:
		await get_tree().process_frame


## El botón a la vista con esa clave o, si no hay, el primero que empieza así. O null.
func buscar(clave: String) -> Control:
	var parecido: Control
	for b in i.find_children("*", "Button", true, false):
		if (b as Control).is_visible_in_tree() and "clave" in b and (b.clave as String).begins_with(clave):
			if b.clave == clave:
				return b
			parecido = parecido if parecido else b
	return parecido


## Si quedó más abajo o más arriba de lo que se ve de su lista, la corre con la rueda.
func _traer(b: Control) -> void:
	var caja: Node = b.get_parent()
	while caja and not caja is ScrollContainer:
		caja = caja.get_parent()
	if caja == null:
		return
	for k in 40:
		var r := (caja as Control).get_global_rect()
		var y := b.get_global_rect().get_center().y
		if y > r.position.y + 8 and y < r.end.y - 8:
			return
		await mover(r.get_center())
		await _boton(r.get_center(), MOUSE_BUTTON_WHEEL_DOWN if y > r.get_center().y else MOUSE_BUTTON_WHEEL_UP, true)
		await _boton(r.get_center(), MOUSE_BUTTON_WHEEL_DOWN if y > r.get_center().y else MOUSE_BUTTON_WHEEL_UP, false)


## Aprieta un botón de la interfaz con el mouse. Tiene que estar a la vista, prendido y sin nada encima.
func apretar(clave: String, que: String, cual := MOUSE_BUTTON_LEFT) -> bool:
	if clave in ["nueva", "escenarios", "enciclopedia", "salon", "demo"] and i.menu.visible and i.menu.hoja == "principal":
		if clave == "demo":
			i.menu.ver_jugar()
		else:
			i.menu.abrir(clave)            # en medio de una partida no tienen botón, como en el 2D; la hoja sirve igual
		await _cuadros(2)
		return true
	for k in 40:                           # el panel se pone al día unas veces por segundo
		var b := buscar(clave)
		if b and not (b as Button).disabled:
			await _traer(b)
			var medio := b.get_global_rect().get_center()
			await mover(medio)
			var encima := get_viewport().gui_get_hovered_control()
			if encima == b or (encima and b.is_ancestor_of(encima)):
				await clic(medio, cual)
				await _cuadros(2)
				return true
		await _cuadros(2)
	var b := buscar(clave)
	if carpeta:
		await _guardar("falla-" + clave.validate_filename())
	comprobar(false, "%s: el botón %s %s" % [que, clave, "no está" if b == null else "está apagado: " + str(b.motivo) if (b as Button).disabled else "está tapado o fuera de la pantalla"])
	return false


## Lleva la cámara a un lugar con un clic en el minimapa.
func ir(c: Vector2) -> void:
	await clic(i.minimapa.get_global_rect().position + c * i.minimapa.lado / Mapa3D.LADO)
	await _cuadros(2)


## Dónde se ve en la pantalla un punto del suelo, en casilleros.
func en_pantalla(c: Vector2, alto := 0.0) -> Vector2:
	var m := c - Vector2.ONE * Mapa3D.MITAD
	return p.camara.unproject_position(Vector3(m.x, maxf(p.mapa.altura(m.x, m.y), Mapa3D.AGUA) + alto, m.y))


## Dónde se ve una unidad. Si en este cuadro no se dibuja (lejos de la cámara, o recién salida de un edificio), dónde se la vería según la simulación.
func de_unidad(id: int) -> Vector2:
	if not p.entidades.lugares.has(id):
		var f: int = i.indice.fila(id)
		return en_pantalla(casillero(i.indice.unidades.slice(f, f + Simulacion.UNIDAD_CAMPOS)), 0.35)
	return p.camara.unproject_position(p.entidades.lugares[id] + Vector3.UP * 0.35)


func _sin_dibujar(id: int) -> void:
	var se_ve := de_unidad(id)
	var lugar: Vector3 = p.entidades.lugares[id]
	p.entidades.lugares.erase(id)
	var segun := de_unidad(id)
	p.entidades.lugares[id] = lugar
	comprobar(segun.distance_to(se_ve) < 12.0, "a una unidad que no se dibuja se la busca donde está: %s y %s" % [segun, se_ve])


# ---------- mirar la simulación

func filas(datos: PackedInt32Array, largo: int) -> Array:
	return range(0, datos.size(), largo).map(func(k: int) -> PackedInt32Array: return datos.slice(k, k + largo))


func pueblos() -> Array:
	return filas(sim.pueblos(), Simulacion.PUEBLO_CAMPOS).filter(func(t: PackedInt32Array) -> bool: return t[Simulacion.PUEBLO_PROPIO] == 1)


func fuertes() -> Array:
	return filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS).filter(func(e: PackedInt32Array) -> bool:
		return e[Simulacion.EDIFICIO_PROPIO] == 1 and e[Simulacion.EDIFICIO_TIPO] == FUERTE and e[Simulacion.EDIFICIO_EN_OBRA] == 0)


func propias(oficio: int) -> Array:
	return filas(sim.unidades(), Simulacion.UNIDAD_CAMPOS).filter(func(u: PackedInt32Array) -> bool:
		return u[Simulacion.UNIDAD_PROPIA] == 1 and u[Simulacion.UNIDAD_OFICIO] == oficio and u[Simulacion.UNIDAD_RANGO] == 0)


func casillero(u: PackedInt32Array) -> Vector2:
	return Vector2(u[Simulacion.UNIDAD_X] + 16, u[Simulacion.UNIDAD_Y] + 16) / 32.0


func pueblo_en(t: PackedInt32Array) -> Vector2:
	return Vector2(t[Simulacion.PUEBLO_X1] + 2, t[Simulacion.PUEBLO_Y1] + 2)


## Deja correr la partida, dibujándola, hasta que se cumpla o pasen tantos pasos.
func esperar(condicion: Callable, cuanto: int, que: String) -> bool:
	var hasta := p.pasos + cuanto
	var quieta := 0                        # en pausa no hay pasos que contar
	while not condicion.call() and p.pasos < hasta and p.sigue and quieta < 120:
		await get_tree().process_frame
		quieta = quieta + 1 if p.velocidad == 0 else 0
	return comprobar(condicion.call(), "%s, paso %d" % [que, p.pasos])


## Lo que se mira en cada cuadro: se anota la primera vez, y si alguna falla.
func comprobar_una(que: String, condicion: bool) -> void:
	if not condicion and not "NO: " + que in hecho:
		hecho.erase(que)
		comprobar(false, que)
	elif condicion and not que in hecho and not "NO: " + que in hecho:
		comprobar(true, que)


func comprobar(condicion: bool, que: String) -> bool:
	hecho.append(que if condicion else "NO: " + que)
	bien = bien and condicion
	if p.argumentos.has("contar"):         # en el momento: para ver dónde se queda
		printerr("%6.1f s  paso %d  %s" % [Time.get_ticks_msec() / 1000.0, p.pasos, hecho[-1]])
	return condicion


# ---------- la partida

func jugar() -> void:
	# el menú, y volver
	await apretar("menu", "abrir el menú")
	comprobar(i.menu.visible, "el menú se abre")
	var antes := p.pasos
	await apretar("nueva", "partida nueva")
	await apretar("raza4", "elegir pueblo")
	comprobar(i.menu.nueva.raza == 4, "se elige el pueblo")
	await apretar("volver", "volver")
	comprobar(p.pasos <= antes + 1, "con el menú abierto no avanza")
	await apretar("continuar", "seguir la partida")
	comprobar(not i.menu.visible, "el menú se cierra")
	await load("res://guiones/probar_aprender.gd").new(self).enciclopedia_con_el_mouse()
	await apretar("rapido", "más rápido")
	comprobar(p.velocidad == 15, "un paso más rápido")
	for k in 4:
		await apretar("rapido", "más rápido")
	comprobar(p.velocidad == Partida3D.SIN_LIMITE, "a toda velocidad")

	# el pueblo: reclutar cinco
	var casa: PackedInt32Array = pueblos()[0]
	var medio := pueblo_en(casa)
	await ir(medio)
	await clic(en_pantalla(medio, 0.2))
	if not comprobar(i.eleccion.clase == "p" and i.eleccion.recnos()[0] == casa[Simulacion.PUEBLO_RECNO], "un clic elige el pueblo"):
		return
	comprobar(i.panel.visible and sim.nombre("p", casa[Simulacion.PUEBLO_RECNO]) in _textos(i.panel), "el panel dice cuál es")
	for k in 5:
		if not await apretar("%d:" % Simulacion.ORDEN_RECLUTAR, "reclutar"):
			return
	if not await esperar(func() -> bool: return propias(0).size() == 5, 300, "salieron cinco campesinos"):
		return

	# elegirlos con un recuadro, y fundar
	await _pausa(true)
	await ir(casillero(propias(0)[0]))
	var lugares := Rect2(de_unidad(propias(0)[0][Simulacion.UNIDAD_ID]), Vector2.ZERO)
	for u: PackedInt32Array in propias(0):
		lugares = lugares.expand(de_unidad(u[Simulacion.UNIDAD_ID]))
	_sin_dibujar(propias(0)[0][Simulacion.UNIDAD_ID])
	lugares = lugares.grow(30)
	await arrastrar(lugares.position, lugares.end)
	if not comprobar(i.eleccion.clase == "u" and i.eleccion.ids.size() == 5, "el recuadro elige a los cinco (%d)" % i.eleccion.ids.size()):
		return
	await apretar("%d:" % Simulacion.ORDEN_ASENTAR, "fundar un pueblo")
	comprobar(i.obra.activa, "pide el lugar")
	await mover(en_pantalla(medio))
	comprobar(not i.obra.entra and i.obra.se_suma, "encima de su pueblo no se funda otro: volverían a él")
	await clic(en_pantalla(medio + Vector2(3.6, 0)))
	comprobar(i.obra.activa, "y ahí no funda")
	# Las reglas originales a veces se rinden: si cuando llega el primero otro está cruzando el lugar, no funda nadie. Una persona
	# lo pide de nuevo, y acá también
	var lugar := Vector2.ZERO
	var fundado := func() -> bool: return pueblos().any(func(t: PackedInt32Array) -> bool: return pueblo_en(t) == _lugar)
	for intento in 3:
		if intento:
			await _pausa(true)
			await apretar("%d:" % Simulacion.ORDEN_ASENTAR, "fundar otra vez")
		lugar = await _buscar_lugar(sim.donde_construir(i.eleccion.recnos()[0], 0), medio, 9 + 4 * intento, Vector2i(4, 4))
		_lugar = lugar
		comprobar(i.obra.entra, "donde entra es verde")
		await clic(en_pantalla(lugar))
		comprobar(not i.obra.activa, "se dio la orden")
		await _pausa(false)
		var hasta := p.pasos + 700
		while not fundado.call() and p.pasos < hasta:
			await get_tree().process_frame
		if fundado.call():
			break
	if not comprobar(fundado.call(), "se fundó el pueblo donde se dijo, paso %d" % p.pasos):
		return

	# un constructor, y un fuerte
	await ir(medio)
	await clic(en_pantalla(medio, 0.2))
	await apretar("entrenar", "entrenar")
	await apretar("%d:%d,%d" % [Simulacion.ORDEN_ENTRENAR, casa[Simulacion.PUEBLO_RECNO], CONSTRUCCION], "un constructor")
	if not await esperar(func() -> bool: return propias(CONSTRUCCION).size() == 1, 600, "salió el constructor"):
		return
	await _pausa(true)
	await ir(casillero(propias(CONSTRUCCION)[0]))
	await clic(de_unidad(propias(CONSTRUCCION)[0][Simulacion.UNIDAD_ID]))
	comprobar(i.eleccion.clase == "u" and i.eleccion.ids.size() == 1 and i.eleccion.ids[0] == propias(CONSTRUCCION)[0][Simulacion.UNIDAD_ID], "un clic elige al constructor")
	await apretar("construir", "construir")
	await apretar("%d:%d,%d" % [Simulacion.ORDEN_CONSTRUIR, propias(CONSTRUCCION)[0][Simulacion.UNIDAD_RECNO], FUERTE], "un fuerte")
	comprobar(i.obra.activa and i.obra.planta == Vector2i(3, 3), "la figura del fuerte es de 3x3")
	lugar = await _buscar_lugar(sim.donde_construir(i.eleccion.recnos()[0], FUERTE), medio, 7, Vector2i(3, 3))
	comprobar(i.obra.entra, "el fuerte entra")
	await clic(en_pantalla(lugar))
	await _pausa(false)
	var en_obra := func() -> Array: return filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS).filter(func(e: PackedInt32Array) -> bool:
		return e[Simulacion.EDIFICIO_PROPIO] == 1 and e[Simulacion.EDIFICIO_EN_OBRA] == 1)
	if await esperar(func() -> bool: return en_obra.call().size() == 1, 1500, "empieza la obra"):
		await _pausa(true)
		await _tocar("e", en_obra.call()[0][Simulacion.EDIFICIO_RECNO])
		await _cuadros(8)
		comprobar(buscar("%d:" % Simulacion.ORDEN_CANCELAR_OBRA) != null and not i.panel.find_child("jefe", true, false), "se puede cancelar, y todavía no hay lugar para nadie")
		if carpeta:
			await _guardar("en-obra")
		await _pausa(false)
	if not await esperar(func() -> bool: return fuertes().size() == 2, 3000, "se construyó el fuerte"):
		return
	# se terminó mientras estaba elegido, y «Vender» ya está donde va a estar la próxima vez que se lo elija
	await _cuadros(8)
	var vender := buscar("%d:" % Simulacion.ORDEN_VENDER)
	var donde := vender.get_global_rect() if vender else Rect2()
	var fuerte := i.eleccion.recnos()[0]
	i.eleccion.vaciar()
	await _tocar("e", fuerte)
	await _cuadros(8)
	vender = buscar("%d:" % Simulacion.ORDEN_VENDER)
	comprobar(donde.has_area() and vender and vender.get_global_rect() == donde, "al terminar la obra y al volver a elegirlo, «Vender» está en el mismo lugar")
	if carpeta:
		await _guardar("terminado")
	if p.argumentos.has("corta"):          # lo que sigue, la pelea y la propuesta, ya se juega en 4K
		return

	# soldados
	await ir(medio)
	await clic(en_pantalla(medio, 0.2))
	await apretar("entrenar", "entrenar")
	for k in 3:
		await apretar("%d:%d,%d" % [Simulacion.ORDEN_ENTRENAR, casa[Simulacion.PUEBLO_RECNO], LIDERAZGO], "un soldado")
	if not await esperar(func() -> bool: return propias(LIDERAZGO).size() == 3, 1500, "salieron tres soldados"):
		printerr(filas(sim.unidades(), Simulacion.UNIDAD_CAMPOS).filter(func(u): return u[Simulacion.UNIDAD_PROPIA]).map(func(u): return [u[Simulacion.UNIDAD_RECNO], u[Simulacion.UNIDAD_OFICIO], u[Simulacion.UNIDAD_RANGO]]), filas(sim.cola("p", casa[Simulacion.PUEBLO_RECNO]), 3), sim.grabacion())
		return
	await _pausa(true)
	await ir(casillero(propias(LIDERAZGO)[0]))
	lugares = Rect2(de_unidad(propias(LIDERAZGO)[0][Simulacion.UNIDAD_ID]), Vector2.ZERO)
	for u: PackedInt32Array in propias(LIDERAZGO):
		lugares = lugares.expand(de_unidad(u[Simulacion.UNIDAD_ID]))
	await arrastrar(lugares.grow(25).position, lugares.grow(25).end)
	comprobar(i.eleccion.ids.size() >= 3, "el recuadro elige a los soldados")

	# pelear: clic derecho en el pueblo independiente más cercano
	var blanco: PackedInt32Array = []
	for t: PackedInt32Array in filas(sim.pueblos(), Simulacion.PUEBLO_CAMPOS):
		if t[Simulacion.PUEBLO_REINO] == 0 and (blanco.is_empty() or pueblo_en(t).distance_to(medio) < pueblo_en(blanco).distance_to(medio)):
			blanco = t
	await ir(pueblo_en(blanco))
	await mover(en_pantalla(pueblo_en(blanco), 0.2))
	await _cuadros(2)
	comprobar(i.eleccion.orden == Simulacion.ORDEN_ATACAR_PUEBLO, "sobre el pueblo ajeno, el mouse dice atacar")
	await clic(en_pantalla(pueblo_en(blanco), 0.2), MOUSE_BUTTON_RIGHT)
	await _pausa(false)
	var peleando := func() -> bool:
		return filas(sim.pueblos(), Simulacion.PUEBLO_CAMPOS).any(func(t: PackedInt32Array) -> bool: return t[Simulacion.PUEBLO_RECNO] == blanco[Simulacion.PUEBLO_RECNO] and t[Simulacion.PUEBLO_ATACADO] == 1)
	await esperar(peleando, 2500, "el pueblo está bajo ataque")
	await esperar(func() -> bool:
		return filas(sim.unidades(), Simulacion.UNIDAD_CAMPOS).any(func(u: PackedInt32Array) -> bool: return u[Simulacion.UNIDAD_VIDA] < u[Simulacion.UNIDAD_VIDA_MAX]),
		800, "hay heridos")
	if carpeta:
		await _cuadros(6)
		await _guardar("pelea")

	# contestar la primera propuesta
	if await esperar(func() -> bool: return sim.mensajes().size() > 0, 15000, "llegó una propuesta"):
		await _pausa(true)
		i.avisos.ensuciar()
		await _cuadros(3)
		var m := sim.mensajes()
		comprobar(sim.nombre("m", m[Simulacion.MENSAJE_RECNO]) in _textos(i.avisos), "la propuesta se lee: «%s»" % sim.nombre("m", m[Simulacion.MENSAJE_RECNO]).replace("\n", " "))
		if carpeta:
			await _guardar("propuesta")
		await apretar("contestar%d_0" % m[Simulacion.MENSAJE_RECNO], "rechazar")
		await _pausa(false)
		await esperar(func() -> bool: return not m[Simulacion.MENSAJE_RECNO] in filas(sim.mensajes(), Simulacion.MENSAJE_CAMPOS).map(func(f: PackedInt32Array) -> int: return f[Simulacion.MENSAJE_RECNO]), 100, "quedó contestada")
	_revisar_idioma()


## Los botones de cada panel, con la partida de ejemplo, que tiene de todo. Cada uno con un clic, y mirando qué cambió.
## Devuelve lo que tiene que haber cuando se cargue la partida que guarda al final.
func botones() -> Dictionary:
	p.pasos_por_cuadro = 1
	var caja := func() -> int: return sim.reinos()[i.indice.propio + Simulacion.REINO_CAJA]
	var valor := func(clase: String, recno: int, orden: int) -> int:
		var a := sim.acciones(clase, PackedInt32Array([recno]))
		for k in range(0, a.size(), Simulacion.ACCION_CAMPOS):
			if a[k] == orden:
				return a[k + Simulacion.ACCION_VALOR]
		return -1
	var tiene := func(recno: int, rotulo: int) -> PackedInt32Array:
		for f: PackedInt32Array in filas(sim.datos("e", recno), Simulacion.DATO_CAMPOS):
			if f[Simulacion.DATO_CUAL] == rotulo:
				return f
		return PackedInt32Array([0, 0, 0, 0, 0])

	# en pausa, lo que se manda se ve en el momento, y los botones no se corren
	var pueblo := await _tocar("p", 32)
	await _pausa(true)
	var reclutar := "%d:" % Simulacion.ORDEN_RECLUTAR
	var lugar := buscar(reclutar).get_global_rect()
	var habia := i.indice.unidades.size()
	await apretar(reclutar, "reclutar, en pausa")
	await _cuadros(4)
	comprobar(p.velocidad == 0 and i.indice.unidades.size() == habia + Simulacion.UNIDAD_CAMPOS, "en pausa, el campesino sale en el momento")
	comprobar(buscar(reclutar).get_global_rect() == lugar, "el botón de reclutar está donde estaba")
	await _rueda()
	await _tocar("p", pueblo)
	await _pausa(false)

	# pueblo: impuesto, a mano y automático
	var antes: int = caja.call()
	await apretar("%d:" % Simulacion.ORDEN_COBRAR_IMPUESTO, "cobrar impuestos")
	await esperar(func() -> bool: return caja.call() > antes, 20, "el impuesto entró en la caja")
	await apretar("impuesto", "impuesto automático")
	await apretar("auto%d_60" % pueblo, "cuando la lealtad llegue a 60")
	await esperar(func() -> bool: return valor.call("p", pueblo, Simulacion.ORDEN_IMPUESTO_AUTOMATICO) == 60, 20, "quedó en 60")
	antes = caja.call()
	await apretar("%d:" % Simulacion.ORDEN_SUBVENCIONAR, "subvención")
	await esperar(func() -> bool: return caja.call() < antes - 400, 20, "la subvención se pagó")

	await _enlaces_y_mudanza(pueblo)

	# fuerte: alerta, premiar a un soldado, desplegar
	var fuerte := await _tocar("e", 44)
	var alerta: int = valor.call("e", fuerte, Simulacion.ORDEN_DEFENDER)
	await apretar("%d:" % Simulacion.ORDEN_DEFENDER, "alerta")
	await esperar(func() -> bool: return valor.call("e", fuerte, Simulacion.ORDEN_DEFENDER) == 1 - alerta, 20, "la alerta cambió")
	await apretar("trabajador1", "elegir a un soldado")
	var lealtad := func() -> int:
		for w: PackedInt32Array in filas(sim.trabajadores(fuerte), Simulacion.TRABAJADOR_CAMPOS):
			if w[Simulacion.TRABAJADOR_CUAL] == 1:
				return w[Simulacion.TRABAJADOR_LEALTAD]
		return 0
	antes = lealtad.call()
	await apretar("%d:%d,1" % [Simulacion.ORDEN_PREMIAR_EN_EDIFICIO, fuerte], "premiarlo")
	await esperar(func() -> bool: return lealtad.call() > antes, 20, "con el premio es más leal")
	await apretar("%d:" % Simulacion.ORDEN_PATRULLAR, "desplegar")
	await esperar(func() -> bool: return i.eleccion.clase == "u" and i.eleccion.ids.size() > 4, 60, "la tropa sale y queda elegida")

	# clic derecho en el minimapa: van para ahí
	var id := i.eleccion.ids[0]
	var desde := casillero(i.indice.unidades.slice(i.indice.fila(id), i.indice.fila(id) + Simulacion.UNIDAD_CAMPOS))
	await clic(i.minimapa.get_global_rect().position + (desde + Vector2(14, 12)) * i.minimapa.lado / Mapa3D.LADO, MOUSE_BUTTON_RIGHT)
	await esperar(func() -> bool:
		return i.indice.esta(id) and casillero(i.indice.unidades.slice(i.indice.fila(id), i.indice.fila(id) + Simulacion.UNIDAD_CAMPOS)).distance_to(desde) > 3.0, 200, "el minimapa también manda")
	comprobar(i.minimapa._caminos.any(func(c: Array) -> bool: return (c[1] / (i.minimapa.lado / Mapa3D.LADO) as Vector2).distance_to(desde + Vector2(14, 12)) < 6.0), "y dibuja por dónde van")

	# torre, fábrica de guerra, puerto, fábrica
	var torre := await _tocar("e", 8)
	var estudia: int = tiene.call(torre, Simulacion.ROTULO_INVESTIGA)[Simulacion.DATO_DE]
	await apretar("investigar", "investigar")
	var otra := 0
	for f: PackedInt32Array in i.panel.acciones.get(Simulacion.ORDEN_INVESTIGAR, []):
		if f[Simulacion.ACCION_DATO2] != estudia:
			otra = f[Simulacion.ACCION_DATO2]
	await apretar("%d:%d,%d" % [Simulacion.ORDEN_INVESTIGAR, torre, otra], "otra tecnología")
	await esperar(func() -> bool: return tiene.call(torre, Simulacion.ROTULO_INVESTIGA)[Simulacion.DATO_DE] == otra, 20, "investiga otra cosa")
	for caso in [["e", 85, "armas"], ["e", 97, "barcos"]]:
		var taller := await _tocar(caso[0], caso[1])
		await apretar("fabricar", "fabricar")
		var que: int = i.panel.acciones[Simulacion.ORDEN_FABRICAR][0][Simulacion.ACCION_DATO2]
		await apretar("%d:%d,%d" % [Simulacion.ORDEN_FABRICAR, taller, que], "uno")
		await apretar("%d:%d,%d" % [Simulacion.ORDEN_FABRICAR, taller, que], "otro")
		await esperar(func() -> bool: return sim.cola("e", taller).size() == 2 * Simulacion.ENCOLA_CAMPOS, 30, "dos %s en la cola" % caso[2])
		await apretar("%d:%d,%d" % [Simulacion.ORDEN_FABRICAR, taller, que], "sacar uno con el clic derecho", MOUSE_BUTTON_RIGHT)
		await esperar(func() -> bool: return sim.cola("e", taller).size() == Simulacion.ENCOLA_CAMPOS, 30, "queda uno")
	var fabrica := await _tocar("e", 2)
	var hace: int = tiene.call(fabrica, Simulacion.ROTULO_PRODUCE)[Simulacion.DATO_DE]
	await apretar("producir", "cambiar la producción")
	await apretar("%d:%d,%d" % [Simulacion.ORDEN_PRODUCIR, fabrica, hace % 3 + 1], "otro producto")
	await esperar(func() -> bool: return tiene.call(fabrica, Simulacion.ROTULO_PRODUCE)[Simulacion.DATO_DE] == hace % 3 + 1, 20, "produce otra cosa")
	await _cuadros(8)
	for prende: int in [1, 0]:
		await apretar("%d:%d" % [Simulacion.ORDEN_PRODUCIR_SOLA, fabrica], "la producción automática")
		await esperar(func() -> bool: return valor.call("e", fabrica, Simulacion.ORDEN_PRODUCIR_SOLA) == prende, 20, "automática: %d" % prende)
		await _cuadros(8)
		if prende and carpeta:
			await _guardar("fabrica-automatica")

	# desde un edificio: cortar y unir con un pueblo, y mudar a un trabajador
	var con_pueblo := func(campo: int) -> int:
		for f: PackedInt32Array in filas(sim.enlaces("e", fabrica), Simulacion.ENLACE_CAMPOS):
			if f[Simulacion.ENLACE_CLASE] == "p".unicode_at(0) and f[Simulacion.ENLACE_RECNO] == pueblo:
				return f[campo]
		return -1
	await _cuadros(8)
	await clic(await _nudo("enlace", pueblo, "p"))
	await esperar(func() -> bool: return con_pueblo.call(Simulacion.ENLACE_PRENDIDO) == 0, 20, "la fábrica corta el enlace con el pueblo")
	await _cuadros(8)
	await clic(await _nudo("enlace", pueblo, "p"))
	await esperar(func() -> bool: return con_pueblo.call(Simulacion.ENLACE_PRENDIDO) == 1, 20, "y lo une")
	await apretar("trabajador1", "elegir a un trabajador")
	await _cuadros(8)
	var casa := func() -> int: return sim.trabajadores(fabrica)[Simulacion.TRABAJADOR_PUEBLO]
	var otra_casa := 0
	for x in i.enlaces.lista:
		if x.clase == "p" and x.recno != casa.call() and sim.puedo(Simulacion.ORDEN_MUDAR_TRABAJADOR, PackedInt32Array(), PackedInt32Array([fabrica, 1, x.recno])) == 0:
			otra_casa = x.recno
	if comprobar(otra_casa > 0, "hay otro pueblo donde puede vivir"):
		await clic(await _nudo("enlace", otra_casa, "p"), MOUSE_BUTTON_RIGHT)
		await esperar(func() -> bool: return casa.call() == otra_casa, 20, "con el derecho se muda a %s" % sim.nombre("p", otra_casa))

	# posada, y vender la mina
	var posada := await _tocar("e", 50)
	var gente := sim.contratables(posada).size()
	await apretar("contratable1", "elegir a uno, que no lo contrata")
	await apretar("%d:%d,1" % [Simulacion.ORDEN_CONTRATAR, posada], "contratar")
	await esperar(func() -> bool: return sim.contratables(posada).size() < gente, 20, "contratado")
	var mina := await _tocar("e", 41)
	antes = caja.call()
	await apretar("%d:" % Simulacion.ORDEN_VENDER, "vender")
	await _cuadros(6)
	comprobar(i.menu.visible and i.indice.id_de("e", mina) != 0, "antes de vender, pregunta")
	await apretar("si", "que sí")
	await esperar(func() -> bool: return i.indice.id_de("e", mina) == 0 and caja.call() > antes, 20, "la mina se vendió")
	comprobar(i.eleccion.clase == "" and not i.panel.visible, "y su panel se cerró")

	await _reportes(valor)

	# guardar en pausa, con una orden recién dada que todavía no entró; y encima de la misma, diciendo que sí
	await _tocar("e", 44)
	await _pausa(true)
	alerta = valor.call("e", fuerte, Simulacion.ORDEN_DEFENDER)
	await apretar("%d:" % Simulacion.ORDEN_DEFENDER, "alerta, en pausa")
	for k in [2, 0, 1, 1]:                 # los globos del minimapa; el de los reinos, la segunda vez, también en el terreno
		await apretar("mapa%d" % k, "el globo %d del minimapa" % (k + 1))
		var globos := i.barra._globos
		comprobar(i.minimapa.modo == k and range(3).all(func(g: int) -> bool: return globos[g].hundido == (g == k)), "queda hundido, y el minimapa en ese modo")
		comprobar(globos[1].flecha == (0 if k != 1 else -1 if i.minimapa.en_el_suelo else 1), "y la flecha dice si los reinos van también en el terreno")
	await apretar("menu", "abrir el menú")
	await _con_nombre()
	await apretar("guardar", "guardar la partida")
	await apretar("archivo_nuevo", "en un archivo nuevo")
	await _cuadros(4)
	var ruta := OS.get_environment("SKCONFIG").path_join("ELEN_001.SAV")
	comprobar(p.archivo == ruta and FileAccess.file_exists(ruta) and "ELEN_001.SAV" in " ".join(_textos(i.menu)), "guardada en %s, y lo dice" % ruta.get_file())
	if carpeta:
		await _guardar("guardada")
	var sola := ruta.get_base_dir().path_join("AUTO3D.SAV")      # la partida pasó por el 1 de octubre
	comprobar(sim.que_partida(sola).get_slice("\t", 1).begins_with("1 oct") and p.tardo_en_guardar < 50000, "y sola se había guardado el %s, en %.1f ms" % [sim.que_partida(sola).get_slice("\t", 1), p.tardo_en_guardar / 1000.0])
	var suma := FileAccess.get_md5(ruta)
	await apretar("guardar", "guardar otra vez")
	await apretar("archivo_" + ruta, "sobre la misma")
	await apretar("guardar_encima", "guardarla ahí")
	comprobar(buscar("si") != null and FileAccess.get_md5(ruta) == suma, "antes de pisarla, pregunta")
	if carpeta:
		await _guardar("pisar")
	await apretar("no", "que no")
	comprobar(FileAccess.get_md5(ruta) == suma, "con que no, no la toca")
	if carpeta:
		await _guardar("guardar")
	await apretar("archivo_" + ruta, "sobre la misma")
	await apretar("guardar_encima", "guardarla ahí")
	await apretar("si", "que sí")
	await _cuadros(4)
	comprobar(FileAccess.get_md5(ruta) != suma, "con que sí, la reemplaza")       # lleva la hora
	var fecha := sim.nombre("c", 0)        # ya: lo que sigue deja andar la partida unos pasos
	await _muchas_guardadas(ruta)
	await apretar("nueva", "partida nueva")
	var mapa := i.menu.nueva.mapa
	await apretar("empezar", "empezarla")
	comprobar(sim.texto("pregunta_dejar") in " ".join(_textos(i.menu)) and p.hay_partida, "antes de dejar una partida en curso, pregunta")
	await apretar("no", "que no")
	comprobar(i.menu.nueva.mapa == mapa, "con que no, lo elegido queda, y el número de mapa también")
	await _calidades()
	await _opciones()
	await apretar("continuar", "continuar")
	await _pausa(false)
	await esperar(func() -> bool: return valor.call("e", fuerte, Simulacion.ORDEN_DEFENDER) == 1 - alerta, 20, "y la partida sigue")
	return {"ruta": ruta, "fuerte": fuerte, "alerta": 1 - alerta, "mira": p.camara.blanco, "fecha": fecha, "valor": valor}


## Con más partidas guardadas de las que entran: cada lista abre desde arriba, «Guardar nueva» está siempre a la vista, y «Borrar» pregunta y saca esa
## partida y ninguna otra. Empieza y termina en la primera hoja del menú.
func _muchas_guardadas(ruta: String) -> void:
	const CUANTAS := 24
	var donde := ruta.get_base_dir()
	for k in CUANTAS:
		DirAccess.copy_absolute(ruta, donde.path_join("PRUEBA%02d.SAV" % k))
	var corre: ScrollContainer = null
	var a_mano := func(clave: String) -> bool:      # a la vista y sin nada encima, sin correr la lista
		var b := buscar(clave)
		if b == null:
			return false
		await mover(b.get_global_rect().get_center())
		var encima := get_viewport().gui_get_hovered_control()
		return encima != null and (encima == b or b.is_ancestor_of(encima))
	var al_fondo := func() -> void:
		corre = i.menu.partidas.lista.corre      # lo de afuera, la función lo recibe como estaba al escribirla
		var medio := corre.get_global_rect().get_center()
		await mover(medio)
		for k in 60:
			var estaba := corre.scroll_vertical
			await _boton(medio, MOUSE_BUTTON_WHEEL_DOWN, true)
			await _boton(medio, MOUSE_BUTTON_WHEEL_DOWN, false)
			if corre.scroll_vertical == estaba:
				return
	await _esc()
	for hoja: String in ["cargar", "guardar", "cargar"]:      # con la tecla: del menú cerrado a la lista, sin pasar por otra hoja
		await _tecla(KEY_L if hoja == "cargar" else KEY_S, hoja == "guardar")
		await _cuadros(4)
		corre = i.menu.partidas.lista.corre
		comprobar(corre.scroll_vertical == 0, "«%s» abre desde arriba" % sim.texto(hoja))
		if hoja == "guardar":
			comprobar(await a_mano.call("archivo_nuevo"), "y «%s» se ve" % sim.texto("guardar_nueva"))
		await al_fondo.call()
		comprobar(corre.scroll_vertical > 300, "con %d partidas, la lista se corre" % (CUANTAS + 2))
		if hoja == "guardar":
			comprobar(await a_mano.call("archivo_nuevo"), "y al bajar, «%s» se sigue viendo" % sim.texto("guardar_nueva"))
			if carpeta:
				await _guardar("guardar-abajo")
		await _esc()
	await apretar("menu", "abrir el menú")

	var hay := func() -> Dictionary:
		var r := {}
		for a in DirAccess.get_files_at(donde):
			if a.get_extension() != "jpg":         # las capturas de esta prueba
				r[a] = FileAccess.get_md5(donde.path_join(a))
		return r
	var antes: Dictionary = hay.call()
	for hoja: String in ["guardar", "cargar"]:
		await apretar(hoja, hoja)
		var claves := i.menu.find_children("*", "Button", true, false).map(func(b: Node) -> String: return b.clave).filter(func(c: String) -> bool: return c.begins_with("archivo_") and "PRUEBA" in c)
		var cual: String = claves[claves.size() * 3 / 4].get_file()
		await apretar("archivo_" + donde.path_join(cual), "una del medio")
		await apretar("borrar", "borrarla")
		await _cuadros(4)
		var dice := " ".join(_textos(i.menu))
		comprobar(cual.get_basename() in dice and sim.texto("borrar_partida") in dice and hay.call() == antes, "antes de borrar %s, pregunta: «%s»" % [cual, sim.texto("borrar_partida")])
		if carpeta:
			await _guardar("borrar-" + hoja)
		await apretar("no", "que no")
		comprobar(i.menu.hoja == hoja and hay.call() == antes, "con que no, están todas")
		var corrida := corre.scroll_vertical
		await apretar("borrar", "borrarla")
		await apretar("si", "que sí")
		await _cuadros(4)
		antes.erase(cual)
		comprobar(hay.call() == antes, "con que sí, se va %s, y los otros %d archivos de la carpeta siguen iguales" % [cual, antes.size()])
		comprobar(i.menu.hoja == hoja and buscar("archivo_" + donde.path_join(cual)) == null and buscar("archivo_" + ruta) != null and absi(corre.scroll_vertical - corrida) < 60 and corrida > 0,
				"y la lista queda donde estaba, sin ella (%d y %d)" % [corrida, corre.scroll_vertical])
		await _esc()
	for k in CUANTAS:
		DirAccess.remove_absolute(donde.path_join("PRUEBA%02d.SAV" % k))
	await _no_se_puede_guardar(ruta)


## Guardada desde el menú, lo dice sin tapar ningún botón; y el aviso se va solo o, si no, apenas se hace algo.
func _avisa_que_guardo(solo: bool) -> void:
	await apretar("guardar", "guardar")
	await apretar("archivo_nuevo", "en un archivo nuevo")
	await _cuadros(4)
	var esta := func() -> bool: return p.archivo.get_file() in " ".join(_textos(i.menu))
	comprobar(i.menu.hoja == "principal" and esta.call(), "dice que se guardó en %s" % p.archivo.get_file())
	var aviso: Rect2 = i.menu.piedra._hay.aviso_atras.pieza.get_global_rect()
	comprobar(i.menu.find_children("*", "Button", true, false).filter(func(b: Node) -> bool: return b.is_visible_in_tree() and b.get_global_rect().intersects(aviso)).is_empty(), "sin tapar ningún botón")
	if solo:
		var puesto := Time.get_ticks_msec()
		while esta.call() and Time.get_ticks_msec() - puesto < 8000:
			await _cuadros(1)
	else:
		await _tecla(KEY_DOWN)
	comprobar(not esta.call(), "y el aviso se va solo" if solo else "o al hacer algo")


## Borrar contestando con el teclado, con la tecla mantenida: un Intro borra ésa y nada más. No carga la que toma su lugar, ni pregunta si se la pisa. Y con
## «No» marcado con Tab, Intro es que no. Al guardar, al cargar y al cargar desde la portada.
func _borrar_con_intro() -> void:
	get_window().size = Vector2i(1920, 1008)      # sin pantalla nace de 64 x 64
	get_viewport().disable_3d = true
	await _pausa(true)
	var donde := OS.get_environment("SKCONFIG")
	for k in 9:
		DirAccess.copy_absolute(JSON.parse_string(p.argumentos.sim).partida, donde.path_join("PRUEBA%02d.SAV" % k))
	var hay := func() -> Dictionary:
		var r := {}
		for a in DirAccess.get_files_at(donde):
			if a.get_extension() == "SAV":
				r[a] = FileAccess.get_md5(donde.path_join(a))
		return r
	var era_modo := i.teclado.modo
	for modo: String in TecladoInterfaz.MODOS:      # las letras que dicen los botones, y ninguna otra
		i.teclado.poner(modo, false)
		for va: Array in [[KEY_O, false, "opciones"], [KEY_L, false, "cargar"], [KEY_S, modo == "moderno", "guardar"], [KEY_S, modo != "moderno", "principal"], [KEY_O, true, "principal"]]:
			i.menu.abrir()
			await _cuadros(2)
			await _tecla(va[0], va[1])
			comprobar(i.menu.hoja == va[2], "%s, en el menú: %s%s lleva a «%s»" % [modo, "Ctrl+" if va[1] else "", OS.get_keycode_string(va[0]), i.menu.hoja])
	i.teclado.poner(era_modo, false)
	i.menu.abrir()
	await _cuadros(2)
	await _avisa_que_guardo(true)
	await _avisa_que_guardo(false)
	for caso: String in ["guardar", "cargar", "portada"]:
		var hoja := "cargar" if caso == "portada" else caso
		if caso == "portada":
			p.dejar()
			await _cuadros(4)
			await apretar("un_jugador", "un jugador")
		else:
			i.menu.abrir()
			await _cuadros(2)
		await apretar(hoja, caso)
		var claves := i.menu.find_children("*", "Button", true, false).map(func(b: Node) -> String: return b.clave).filter(func(c: String) -> bool: return c.begins_with("archivo_") and "PRUEBA" in c)
		var cual: String = claves[2].get_file()
		await apretar("archivo_" + donde.path_join(cual), "una del medio")
		var antes: Dictionary = hay.call()
		var era := [p.hay_partida, p.archivo, p.pasos]
		await apretar("borrar", "borrarla")
		await _tecla(KEY_TAB)
		if i.menu.piedra._marcado != "no":
			await _tecla(KEY_TAB)
		comprobar(i.menu.piedra._marcado == "no", "%s: en la pregunta, Tab marca «No»" % caso)
		await _tecla(KEY_ENTER)
		comprobar(i.menu.hoja == hoja and hay.call() == antes, "%s: Intro, con «No» marcado, no borra nada" % caso)
		await apretar("borrar", "borrarla")
		await _tecla(KEY_ENTER)
		for k in 6:                        # sin soltarla
			await _tecla(KEY_ENTER, false, true)
		await _cuadros(60)
		antes.erase(cual)
		comprobar(hay.call() == antes, "%s: borrar con Intro se lleva %s, y las otras %d partidas siguen iguales" % [caso, cual, antes.size()])
		comprobar(i.menu.visible and i.menu.hoja == hoja and buscar("si") == null and era == [p.hay_partida, p.archivo, p.pasos], "%s: y nada más: sigue la lista, sin otra pregunta ni otra partida (%s)" % [caso, i.menu.hoja])


## Como el 2D: cargada adentro de una partida, queda a la velocidad con la que se guardó, o en pausa, y al sacarla va a la de siempre al cargar. Desde el menú
## principal, siempre en marcha.
func _cargar_en_pausa() -> void:
	var donde := OS.get_environment("SKCONFIG")
	p.empezar({"partida": JSON.parse_string(p.argumentos.sim).partida}, 0)
	i.menu.cerrar()
	var suya: int = sim.estado().velocidad
	p.poner_velocidad(18)
	comprobar(p.guardar(donde.path_join("A18.SAV"), true), "guardada a 18")
	await _pausa(true)
	comprobar(p.guardar(donde.path_join("QUIETA.SAV"), true) and p.velocidad == 0 and sim.estado().velocidad == suya, "y en pausa; guardar no cambia la que se juega")
	for caso: Array in [["QUIETA", 0, true], ["A18", 18, true], ["QUIETA", 0, true], ["QUIETA", Partida3D.AL_CARGAR, false]]:
		if caso[2]:
			i.menu.abrir()
		else:
			p.dejar()
			await _cuadros(4)
			await apretar("un_jugador", "un jugador")
		await _cuadros(2)
		await apretar("cargar", "cargar")
		await apretar("archivo_" + donde.path_join(caso[0] + ".SAV"), caso[0])
		await apretar("abrir", "abrirla")
		if caso[2]:
			await apretar("si", "que sí")
		await _cuadros(4)
		await esperar(func() -> bool: return not i.menu.visible and p.hay_partida, 200, "y se carga")
		var van := p.pasos
		await _cuadros(30)
		comprobar(p.velocidad == caso[1] and (p.pasos == van) == (caso[1] == 0), "%s, %s: queda a %d, y tiene que ser %d; dio %d pasos" % [caso[0], "adentro de otra" if caso[2] else "desde el menú principal", p.velocidad, caso[1], p.pasos - van])
		if caso[1] == 0:
			await _pausa(false)
			comprobar(p.velocidad == Partida3D.AL_CARGAR, "y al sacarle la pausa va a %d" % p.velocidad)


## Con la carpeta de sólo lectura, guardar a mano y el guardado de cada dos meses avisan, y la partida sigue. Empieza y termina en la primera hoja del menú.
func _no_se_puede_guardar(ruta: String) -> void:
	var donde := ruta.get_base_dir()
	var permisos := FileAccess.get_unix_permissions(donde)
	var archivos := DirAccess.get_files_at(donde)
	FileAccess.set_unix_permissions(donde, FileAccess.UNIX_READ_OWNER | FileAccess.UNIX_EXECUTE_OWNER)
	await apretar("guardar", "guardar, en una carpeta donde no se puede")
	await apretar("archivo_nuevo", "en un archivo nuevo")
	await _cuadros(4)
	comprobar(sim.texto("no_guardo") in " ".join(_textos(i.menu)) and DirAccess.get_files_at(donde) == archivos, "avisa: «%s»" % sim.texto("no_guardo"))
	p._guardar_sola()
	await apretar("continuar", "volver a la partida")
	var va := p.pasos
	await _pausa(false)
	await esperar(func() -> bool: return p.pasos > va + 4 or not p.sigue, 20, "que ande")
	await _pausa(true)
	comprobar(p.sigue and p.pasos > va + 4 and sim.error() == "" and not i.menu.visible, "sin poder guardar, ni a mano ni sola, la partida sigue")
	FileAccess.set_unix_permissions(donde, permisos)
	await apretar("menu", "abrir el menú")
	comprobar(buscar("continuar") != null and buscar("guardar") != null, "se puede continuar y guardar")
	await apretar("guardar", "guardar, ahora que se puede")
	await apretar("archivo_nuevo", "en un archivo nuevo")
	await _cuadros(4)
	comprobar(p.archivo != ruta and FileAccess.file_exists(p.archivo), "y esta vez queda, en %s" % p.archivo.get_file())


# La calidad gráfica se elige en el menú, cambia en el momento y queda para la próxima. Con otro nivel la imagen se puede parar: lo avisa, y el aviso se va
# solo. Una prueba empieza siempre en automática, que ahí es la media, si no se la pidió en otra: ./sk probar jugar3d --calidad baja
func _calidades() -> void:
	var v := p.get_viewport()
	var era := p.nitidez.calidad
	var pedida := OS.get_environment("SK_CALIDAD")
	comprobar(era == (pedida if pedida else "automatica"), "en una prueba, la calidad es la automática o la que se pidió: %s" % era)
	var empezo := Nivel3D.actual
	var antes := [v.scaling_3d_scale, v.msaa_3d, p.sol.directional_shadow_mode]
	await apretar("opciones", "las opciones")
	comprobar(v.disable_3d, "las opciones tapan la partida: no se dibuja")
	await apretar("calidad", "la calidad gráfica")
	comprobar(not v.disable_3d and i.menu.visible and not i.menu._tapa.visible, "y la hoja de la calidad la deja ver")
	comprobar(i.avisos.modulate.a == 0.0 and i._ayuda.modulate.a == 0.0, "sin noticias ni ayuda encima")
	for cual: String in ["maxima", "alta", "media", "baja", "automatica"] + ([pedida] if pedida else []):
		var otro := p.nitidez.nivel_de(cual) != Nivel3D.actual
		await apretar("calidad_" + cual, "calidad " + cual)
		var avisa := func() -> bool: return sim.texto("preparando") in _textos(i.menu)
		if otro:
			comprobar(avisa.call(), "antes de armar todo de nuevo, avisa")
		await esperar(func() -> bool: return p.nitidez.calidad == cual and not avisa.call() and not i.menu.empieza, 60, "calidad %s: está lista" % cual)
		var es := [v.scaling_3d_scale, v.msaa_3d, p.sol.directional_shadow_mode]
		comprobar(p.nitidez.calidad == cual and Nitidez3D.recordada() == cual, "calidad %s: se recuerda, y se dibuja con %s" % [cual, es])
		if Nivel3D.actual != Nivel3D.MAXIMA and empezo != Nivel3D.MAXIMA:      # la alta y la máxima, en esto son iguales
			comprobar((es == antes) == (Nivel3D.actual == empezo), "en el momento")
	comprobar(sim.texto("calidad_" + Nivel3D.NOMBRES[Nivel3D.actual]) in " ".join(_textos(i.menu)), "automática dice cuál le tocó")
	await _la_sangre()
	await apretar("volver", "volver")
	comprobar(i.menu.hoja == "opciones" and i.avisos.modulate.a == 1.0 and i._ayuda.modulate.a == 1.0, "y se vuelve a las opciones")
	await apretar("volver", "volver")


# Se apaga y se prende en el momento, en pausa y con lo que ya estaba manchado; se recuerda, y «Cancelar» la repone. Empieza y termina en la hoja de la calidad
func _la_sangre() -> void:
	var s := p.entidades.sangre
	var guardada := func() -> Variant:
		var c := ConfigFile.new()
		c.load(Interfaz3D.AJUSTES)
		return c.get_value("opciones", "sangre", true)
	comprobar(Tropa.con_sangre and buscar("sangre_si").button_pressed, "la sangre viene prendida")
	var c := p.camara.blanco
	s._manchar(c, Vector2.DOWN, 1.0, Color.RED, 0.5, 60.0, 1.0, 0.0)
	await _cuadros(2)
	comprobar(s.visible and s._manchas.size() > 0, "hay una mancha en el suelo")
	await apretar("sangre_no", "sin sangre")
	await _cuadros(2)
	comprobar(not Tropa.con_sangre and not s.visible and s._manchas.is_empty() and guardada.call() == false, "sin sangre: las manchas que había se fueron, y se recuerda")
	await apretar("volver", "volver")
	await apretar("cancelar_opciones", "cancelar")
	await _cuadros(2)
	comprobar(Tropa.con_sangre and guardada.call() == true, "cancelar la repone")
	await apretar("opciones", "las opciones")
	await apretar("calidad", "la calidad gráfica")


# Lo que en el 2D se elige en «Opciones»: cada una hace lo suyo en la partida, se guarda, y «Cancelar» repone todo. Empieza y termina en la primera hoja del menú, en pausa
func _opciones() -> void:
	var guardado := func(cual: String) -> Variant:
		var c := ConfigFile.new()
		c.load(Interfaz3D.AJUSTES)
		return c.get_value("opciones", cual)
	var en_la_perilla := func(clave: String, parte: float) -> void:
		var r := buscar(clave).get_global_rect()
		var u: float = buscar(clave)._punto
		await clic(Vector2(r.position.x + 12.0 * u + (r.size.x - 24.0 * u) * parte, r.get_center().y))
	comprobar(PreferenciasInterfaz.todas() == PreferenciasInterfaz.DE_FABRICA, "una prueba empieza con las opciones de fábrica")
	var pausa := p.velocidad
	var tras := p._antes_de_pausa
	comprobar(i.menu.piedra.find_children("*", "Button", false, false).filter(func(b: Node) -> bool: return b.is_visible_in_tree()).size() == 9 and buscar("clasica") != null, "el menú de la partida tiene los ocho botones del original y «Vista clásica», y ninguno más")
	p.argumentos["con_musica"] = ""        # en esta PC puede no estar: se mira qué tema se pide
	await apretar("opciones", "las opciones")
	var pidio := []
	for raza: int in MenuOpciones.RAZAS:
		await apretar("musica%d" % raza, "su música")
		pidio.append(p.sonido.pidio)
	comprobar(pidio == [7, 4, 8, 3, 6, 2, 5], "cada botón de «Tocar música» pide el tema de su pueblo: %s" % [pidio])      # Music::play: 2 normando, 3 maya, 4 griego, 5 vikingo, 6 persa, 7 chino, 8 japonés
	p.argumentos.erase("con_musica")
	await apretar("ayuda_ayuda0", "ninguna ayuda")
	comprobar(i._ayuda.modulate.a == 0.0 and guardado.call("ayuda") == 0, "ayuda: ninguna")
	await apretar("informes_opacos_opaco", "informes opacos")
	comprobar(i.reportes.self_modulate.a == 1.0 and guardado.call("informes_opacos") == true, "el fondo de los informes, opaco")
	await apretar("todas_las_noticias_noticias_importantes", "las importantes")
	await apretar("insignias_siempre_insignias_al_apuntar", "al apuntar")
	await _cuadros(3)
	var marcas := i.marcas.de_unidades().values()
	var con := marcas.filter(func(m: MarcasInterfaz.Marca) -> bool: return m.icono != "").size()
	var se_ven := marcas.filter(func(m: MarcasInterfaz.Marca) -> bool: return m.icono != "" and m.se_ve and m.con_rango).size()      # la que está afuera de la pantalla se pone al día al entrar
	comprobar(con > 0 and se_ven <= i.eleccion.ids.size() + 1, "insignias al apuntar: de %d quedan %d" % [con, se_ven])
	await en_la_perilla.call("velocidad", 1.0)
	comprobar(p.velocidad == Partida3D.SIN_LIMITE, "la velocidad del juego, al tope: %d" % p.velocidad)
	await en_la_perilla.call("velocidad", 9.0 / 31.0)
	comprobar(p.velocidad == 9, "y a un tercio: %d" % p.velocidad)
	await en_la_perilla.call("velocidad", 0.0)
	comprobar(p.velocidad == 0, "y en pausa")
	await en_la_perilla.call("velocidad_mapa", 1.0)
	comprobar(is_equal_approx(p.camara.rapidez, 11.0 / 6.0) and guardado.call("velocidad_mapa") == 10, "la del mapa, %.2f veces" % p.camara.rapidez)
	var estaban := [i.eleccion.clase, i.eleccion.ids.duplicate()]
	var andan: Array[int] = []             # las propias que van a algún lado
	var u := i.indice.unidades
	for f in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
		if u[f + Simulacion.UNIDAD_PROPIA] and i.entidades.lugares.has(u[f]):
			andan.append(u[f])
	i.eleccion.elegir("u", andan)
	for caso: Array in [["no", false], ["minimapa", true], ["rutas1", false], ["rutas3", true]]:
		await apretar("rutas_" + caso[0], "rutas: " + caso[0])
		await _cuadros(3)
		comprobar(i.minimapa._caminos.is_empty() != (caso[1] and not i.marcas.caminos().is_empty()), "rutas, «%s»: %d tramos en el minimapa, de %d que van a algún lado" % [caso[0], i.minimapa._caminos.size(), i.marcas.caminos().size()])
	i.eleccion.elegir(estaban[0], estaban[1])
	await apretar("cancelar_opciones", "cancelar")
	comprobar(i.menu.hoja == "principal" and PreferenciasInterfaz.todas() == PreferenciasInterfaz.DE_FABRICA and p.velocidad == pausa and p._antes_de_pausa == tras and p.camara.rapidez == 1.0,
			"«Cancelar» repone todo lo de antes")
	await _segun_las_opciones()


## Deja andar la partida hasta que haya una noticia menor y una importante, las dos recientes: en las demás pruebas casi nunca coinciden
func _noticias_menores() -> void:
	var hay := func(importante: bool) -> bool:
		return i.avisos._noticias().any(func(f: Dictionary) -> bool: return f.importante == importante and f.dias <= AvisosInterfaz.DIAS - 2)
	p.set_process(false)
	while p.sigue and p.pasos < 60000 and not (hay.call(false) and hay.call(true)):
		for k in 50:
			p._paso(false)
		sim.foto()
	comprobar(hay.call(false) and hay.call(true), "en el paso %d hay noticias menores e importantes" % p.pasos)
	await _las_importantes()


## «Mostrar noticias»: de fábrica, con las importantes nada más, y de vuelta. En pausa
func _las_importantes() -> void:
	i.avisos._borradas = 0
	var se_leen := func() -> Array:
		i.avisos.ensuciar()
		i.avisos.mirar(0.0)
		await _cuadros(2)
		return i.avisos.find_children("*", "NoticiaInterfaz", true, false).filter(func(n: Node) -> bool: return n.is_visible_in_tree() and not n.is_queued_for_deletion()).map(func(n: Node) -> String: return n.name)
	var hay: Array = i.avisos._noticias().filter(func(f: Dictionary) -> bool: return f.dias <= AvisosInterfaz.DIAS)
	var menores := hay.filter(func(f: Dictionary) -> bool: return not f.importante).size()
	var todas: Array = await se_leen.call()
	PreferenciasInterfaz.poner(i, {"todas_las_noticias": false})
	var pocas: Array = await se_leen.call()
	PreferenciasInterfaz.poner(i, {"todas_las_noticias": true})
	var otra_vez: Array = await se_leen.call()
	comprobar(todas == otra_vez and pocas.size() == mini(hay.size() - menores, AvisosInterfaz.NOTICIAS) and (menores == 0 or pocas != todas),
			"noticias: %d a la vista con todas, %d con las importantes; de las %d recientes, %d son menores" % [todas.size(), pocas.size(), hay.size(), menores])


# Lo que cambian la ayuda y las noticias, mirado en la partida y no en el menú. Empieza y termina en la primera hoja del menú, en pausa
func _segun_las_opciones() -> void:
	var recuadros := func() -> Array:
		return get_tree().root.find_children("*", "PopupPanel", true, false).filter(func(w: Node) -> bool: return (w as Window).visible)
	var dice := func(b: Control) -> String:      # lo que se lee con el mouse encima, o "" si no sale nada
		await mover(Vector2(900, 700))
		await _cuadros(3)
		await mover(b.get_global_rect().get_center() - Vector2(2, 0))
		await mover(b.get_global_rect().get_center())
		var desde := Time.get_ticks_msec()
		while recuadros.call().is_empty() and Time.get_ticks_msec() - desde < 1500:
			await get_tree().process_frame
		await _cuadros(3)
		var que := ""
		for w: Node in recuadros.call():
			for l: Label in w.find_children("*", "Label", true, false):
				que += l.text
		await mover(Vector2(900, 700))
		await _cuadros(3)
		return que
	var estaban := [i.eleccion.clase, i.eleccion.ids.duplicate()]
	i.menu.cerrar()
	var pueblo := 0
	for f in range(0, i.indice.pueblos.size(), Simulacion.PUEBLO_CAMPOS):
		if i.indice.pueblos[f + Simulacion.PUEBLO_PROPIO]:
			pueblo = i.indice.pueblos[f]
	i.eleccion.elegir("p", [pueblo] as Array[int])
	await _cuadros(6)
	var con := i.panel.find_children("*", "Button", true, false).filter(func(b: Node) -> bool: return b.is_visible_in_tree() and b.tooltip_text.contains("\n") and get_viewport().get_visible_rect().encloses(b.get_global_rect()))
	if comprobar(con.size() > 0, "hay un botón con su título y su explicación"):
		var b: Control = con[0]
		var toda: String = b.tooltip_text
		var salio := {}
		for cual in [2, 1, 0]:
			PreferenciasInterfaz.poner(i, {"ayuda": cual})
			salio[cual] = await dice.call(b)
		comprobar(toda.get_slice("\n", 1).strip_edges() in salio[2] and salio[1].begins_with(toda.get_slice("\n", 0)) and salio[1].length() < toda.length() and salio[0] == "",
				"ayuda detallada, %d letras de %d; breve, «%s»; ninguna, «%s»" % [salio[2].length(), toda.length(), salio[1], salio[0]])
	PreferenciasInterfaz.poner(i, {"ayuda": 2})
	await _las_importantes()
	i.eleccion.elegir(estaban[0], estaban[1])
	i.menu.abrir()
	await _cuadros(3)


## Todo lo que se puede elegir o abrir, en los nueve idiomas y con la ventana grande y chica: ningún panel se acomoda sin fin. Primero, con un clic, un
## edificio propio en obra: en español, así se caía una partida (G-29).
func paneles() -> void:
	p.sonido.anotar = true
	get_window().size = Vector2i(1920, 1008)      # la suya; y sin pantalla, la ventana nace de 64 x 64
	await _cuadros(4)
	var sin_lugar := i.find_children("*", "ScrollContainer", true, false).filter(func(s: Node) -> bool: return s.vertical_scroll_mode == ScrollContainer.SCROLL_MODE_AUTO)
	comprobar(sin_lugar.is_empty(), "lo que se corre tiene reservado el lugar de su barra (TemaInterfaz.corredizo) %s" % [sin_lugar.map(_de_quien) if sin_lugar else ""])
	if sim.herederos().is_empty():         # en la de ejemplo; en la que arma todas.cpp, el rey acaba de morir y hay de todo
		_que_se_mira = " al elegir un edificio en obra"
		await _tocar("e", EN_OBRA)
		comprobar(buscar("%d:" % Simulacion.ORDEN_CANCELAR_OBRA) != null, "está en obra")
	else:
		await _cuadros(40)                 # los avisos se ponen al día una vez por segundo
		comprobar(buscar("heredero0") != null, "está el aviso de la sucesión")

	var cosas := []                        # una de cada clase
	var vistas := {}
	for t: Array in [["e", sim.edificios(), Simulacion.EDIFICIO_CAMPOS, Simulacion.EDIFICIO_ID, [Simulacion.EDIFICIO_PROPIO, Simulacion.EDIFICIO_TIPO, Simulacion.EDIFICIO_EN_OBRA]],
			["p", sim.pueblos(), Simulacion.PUEBLO_CAMPOS, Simulacion.PUEBLO_ID, [Simulacion.PUEBLO_PROPIO]],
			["u", sim.unidades(), Simulacion.UNIDAD_CAMPOS, Simulacion.UNIDAD_ID, [Simulacion.UNIDAD_PROPIA, Simulacion.UNIDAD_CLASE, Simulacion.UNIDAD_OFICIO, Simulacion.UNIDAD_RANGO]]]:
		for f: PackedInt32Array in filas(t[1], t[2]):
			var clase := [t[0]] + (t[4] as Array).map(func(campo: int) -> int: return f[campo])
			if not vistas.has(clase) and i.indice.esta(f[t[3]]):
				vistas[clase] = true
				cosas.append([t[0], f[t[3]]])
	await _retratos_vivos()
	var robos := []                        # [espía, reporte, de qué reino], y el lugar donde está ese espía
	for t: Array in [["p", sim.pueblos(), Simulacion.PUEBLO_CAMPOS, Simulacion.PUEBLO_ID, Simulacion.PUEBLO_RECNO], ["e", sim.edificios(), Simulacion.EDIFICIO_CAMPOS, Simulacion.EDIFICIO_ID, Simulacion.EDIFICIO_RECNO]]:
		for f: PackedInt32Array in filas(t[1], t[2]):
			var l := sim.espias(t[0], f[t[4]])
			var s := sim.secretos(l[Simulacion.AGENTE_RECNO]) if l else PackedInt32Array()
			if s.is_empty() or not i.indice.esta(f[t[3]]):
				continue
			if not [t[0], f[t[3]]] in cosas:
				cosas.append([t[0], f[t[3]]])
			for k in range(0, s.size(), Simulacion.SECRETO_CAMPOS):
				if s[k + Simulacion.SECRETO_ALCANZA] and not robos.any(func(r: Array) -> bool: return r[1] == s[k + Simulacion.SECRETO_REPORTE]):
					robos.append([l[Simulacion.AGENTE_RECNO], s[k + Simulacion.SECRETO_REPORTE], i.indice.reino_de(f[t[3]])])
	comprobar(robos.size() > 1, "hay %d informes para robar" % robos.size())
	var carteles := []                     # qué orden pide un lugar, a quién, cuál y con qué alcance
	for u: PackedInt32Array in _de_clase("C").slice(0, 1) + _de_clase("S").slice(0, 1):
		carteles.append([Simulacion.ORDEN_PARADA, u[Simulacion.UNIDAD_ID], 1, 0])
	for u: PackedInt32Array in _de_clase("G").slice(0, 1):
		carteles.append_array([[Simulacion.ORDEN_PODER_DIVINO, u[Simulacion.UNIDAD_ID], 1, 0], [Simulacion.ORDEN_PODER_DIVINO, u[Simulacion.UNIDAD_ID], 1, 3]])

	var largo := "Wilhelm von Habsburg\t1234567\t12345\t1000\t1152\t250\t2026-12-24\n"
	FileAccess.open(MenuSalon.ruta(), FileAccess.WRITE).store_string(largo.repeat(MenuSalon.PUESTOS))
	i.menu.puesto = 2
	var idioma := i.idioma
	var cuantas := 0
	p.set_process(false)                   # el mundo, quieto y sin dibujar: sólo la interfaz
	get_viewport().disable_3d = true
	for tamano: Vector2i in [Vector2i(1920, 1008), Vector2i(1280, 720)].slice(0, 0 if p.argumentos.has("nada") else 1 if p.argumentos.has("corta") else 2):
		get_window().size = tamano
		for codigo: String in MenuInterfaz.IDIOMAS:
			i.poner_idioma(codigo, false)
			for c: Array in cosas:
				await _mostrar(i.nombre_de(c[1]), func() -> void: i.eleccion.elegir(c[0], [c[1]] as Array[int]))
				if tamano.y == 720 and codigo in ["es", "ru"]:
					i.panel.position.y += 330.0      # casi todos entran enteros: con menos lugar, no
					for k in 3:
						i.dibujar(PanelInterfaz.CADA)
						await _cuadros(1)
					await _se_queda_donde_estaba(i.panel._corre, i.panel.ensuciar)
					i.panel.position.y -= 330.0
				var claves := i.panel.find_children("*", "Button", true, false).map(func(b: Node) -> String: return b.clave)
				cuantas += 1
				for lista: String in LISTAS:
					if lista in claves:
						await _mostrar("%s: %s" % [i.nombre_de(c[1]), lista], i.panel.abrir.bind(lista))
						i.panel.abrir("")
						cuantas += 1
			i.eleccion.vaciar()
			for hoja in ["portada", "un_jugador", "creditos", "principal", "nueva", "guardar", "cargar", "idioma", "opciones", "calidad", "teclado", "salon"]:
				await _mostrar("menú " + hoja, i.menu.abrir.bind(hoja))
			await _hojas_de_nueva()
			for que in ["pregunta_dejar", "pregunta_salir", "pregunta_retirarse", "pregunta_vender"]:
				await _mostrar(que, i.menu.preguntar.bind(sim.texto(que), Callable(), Callable()))
			i.menu.cerrar()
			for k in range(1, 9):
				await _mostrar("reporte %d" % k, i.reportes.abrir.bind(k))
				if tamano.y == 720 and codigo in ["es", "ru"]:
					await _se_queda_donde_estaba(i.reportes._corre, i.reportes.armar)
			if tamano.y == 720 and codigo in ["es", "ru"]:
				await _mostrar("el registro de noticias", i.avisos.abrir_registro)
				await _se_queda_donde_estaba(i.avisos._corre, i.avisos.ensuciar)
				i.avisos.abrir_registro()
			for r: Array in robos:
				await _mostrar("informe robado %d" % r[1], i.reportes.robar.bind(r[0], r[1], r[2]))
				if not (i.reportes.visible and i.reportes.espia == r[0]):
					comprobar(false, "se ve el informe robado %d" % r[1])
			for b: Node in i.barra.find_children("*", "Button", true, false):
				_mirar_ayuda(b)
			i.reportes.cerrar()
			for c: Array in carteles:
				i.eleccion.elegir("u", [c[1]] as Array[int])
				await _mostrar("cartel de la orden %d" % c[0], i.obra.empezar.bind(c[0], [c[1]] as Array[int], c[2], c[3]))
				i.obra.dejar()
			for c: Array in cosas.filter(func(c: Array) -> bool: return c[0] == "e").slice(0, 1):
				await _como_salio(c[1])
			for u: PackedInt32Array in _de_clase("C").slice(0, 1) + _de_clase("S").slice(0, 1):
				i.eleccion.vaciar()
				await _mostrar("de paso por una parada", func() -> void:
					i.eleccion.adentro = {"id": 0, "fila": u}
					i.panel.ensuciar())
			i.eleccion.vaciar()
			cuantas += 25 + robos.size() + carteles.size()
	await _la_barra()
	await _sin_tira(cosas)
	await _margenes()
	await _datos_arriba()
	await _vender()
	comprobar(_mal_salio.is_empty(), "de un soborno o un asesinato, lo bueno va en verde y lo malo en rojo, en los nueve idiomas" + ("" if _mal_salio.is_empty() else ": %d no, como%s" % [_mal_salio.size(), "\n      ".join(_mal_salio.slice(0, 6))]))
	await _con_un_fuerte_nuevo()
	await _respuestas_quietas()
	await _explicaciones()
	if p.argumentos.has("corta"):          # la partida que tiene de todo
		await _venga_de_donde_venga(cosas)
	await _motivos_iguales()
	await _ayuda_en_otro_idioma()
	await _rutas_enteras()
	var aprender = load("res://guiones/probar_aprender.gd").new(self)
	if p.argumentos.has("corta"):          # con la que termina antes: así la tanda no se alarga
		await aprender.hojas()
	await _finales()
	get_viewport().disable_3d = false
	p.set_process(true)
	i.poner_idioma(idioma, false)
	var suenan := Array(p.sonido.pedidos).filter(func(l: String) -> bool: return not "~" in l).size()
	comprobar(_cortados.is_empty(), "nada queda cortado abajo" + ("" if _cortados.is_empty() else ": %d, como%s" % [_cortados.size(), "\n      ".join(_cortados.slice(0, 6))]))
	comprobar(_corridas.is_empty(), "en las cuatro hojas de una partida nueva, las solapas y «Comenzar» están en el mismo lugar, y todo se lee" + ("" if _corridas.is_empty() else ": %d no, como%s" % [_corridas.size(), "\n      ".join(_corridas.slice(0, 6))]))
	comprobar(_se_vuelven.is_empty(), "un panel bajado se queda donde estaba, y también un reporte y las noticias: %d" % _bajados.size() + ("" if _se_vuelven.is_empty() else ": %d no, como%s" % [_se_vuelven.size(), "\n      ".join(_se_vuelven.slice(0, 6))]))
	comprobar(_de_tablas.is_empty(), "nada de los reportes queda cortado" + ("" if _de_tablas.is_empty() else ": %d textos, como\n      %s" % [_de_tablas.size(), "\n      ".join(_de_tablas.keys().slice(0, 40).map(func(t: String) -> String: return "«%s»%s" % [t, _de_tablas[t]]))]))
	comprobar(_sin_motivo.is_empty(), "un botón apagado dice por qué" + ("" if _sin_motivo.is_empty() else ": %d no, como\n      %s" % [_sin_motivo.size(), "\n      ".join(_sin_motivo.keys().slice(0, 60).map(func(t: String) -> String: return "%s%s" % [t, _sin_motivo[t]]))]))
	comprobar(_botones_leidos > 1000 and _letras_chicas.is_empty(), "lo que dicen los botones se lee: ninguno de %d baja de %d, ni su motivo de %d, ni parte una palabra" % [_botones_leidos, TemaInterfaz.CHICA, BotonInterfaz.MOTIVO]
			+ ("" if _letras_chicas.is_empty() else ". %d no, como: %s" % [_letras_chicas.size(), "; ".join(_letras_chicas.keys().slice(0, 40).map(func(k: String) -> String: return k + _letras_chicas[k]))]))
	comprobar(_ayudas.size() > 100 and _tapan.is_empty(), "ninguna de las %d ayudas tapa su botón ni el de al lado" % _ayudas.size() + ("" if _tapan.is_empty() else ": %d sí, como\n      %s" % [_tapan.size(), "\n      ".join(_tapan.keys().slice(0, 6).map(func(k: String) -> String: return k + _tapan[k]))]))
	comprobar(_estirones.is_empty(), "ningún panel se estira de más al abrirse" + ("" if _estirones.is_empty() else ": %d, como%s" % [_estirones.size(), _estirones[0]]))
	comprobar(suenan > 0 or not sim.herederos().is_empty(), "y mientras tanto suena: %d sonidos" % suenan)
	if p.argumentos.has("corta"):          # al final: deja otra partida
		await aprender.sin_partida()
	comprobar(cuantas > 400 and carteles.size() > 1, "%d vistas de paneles, menús, reportes, informes robados y carteles, en %d idiomas: ningún contenedor se acomodó más de %d veces en un cuadro" % [cuantas, MenuInterfaz.IDIOMAS.size(), _maximo])


## Las cuatro hojas de una partida nueva: al pasar de una a otra no se corre nada, y ninguna letra se achica hasta no leerse.
func _hojas_de_nueva() -> void:
	var lugares := {}
	i.menu.abrir("nueva")
	for h: String in MenuNueva.HOJAS:
		await _mostrar("partida nueva: " + h, func() -> void:
			i.menu.nueva.hoja = h
			i.menu.armar())
		for clave in ["hoja_objetivos", "empezar"]:
			var r := buscar(clave).get_global_rect()
			if lugares.get(clave, r) != r:
				_corridas.append("%s: %s está en %s, y estaba en %s" % [_que_se_mira, clave, r, lugares[clave]])
			lugares[clave] = r
		for l: LetraMenu in i.menu.find_children("*", "Label", true, false).filter(func(l: Node) -> bool: return l is LetraMenu and l.text != "" and l.is_visible_in_tree()):
			if l.tamano < TemaInterfaz.CHICA or not l.entera():
				_corridas.append("%s: «%s» a %d" % [_que_se_mira, l.text, l.tamano])


## La hoja del final, al retirarse, y la del salón de la fama: entran, y ninguna celda de sus tablas queda cortada. Lo último, porque la partida termina.
func _finales() -> void:
	var cortadas := []
	var celdas := 0
	i.menu.abrir("final")
	comprobar(sim.reporte(Simulacion.REPORTE_FINAL, 0, 0) == "" and i.menu.hoja == "principal", "antes de terminar no hay final, y su hoja no se abre")
	i.menu.cerrar()
	sim.ordenar(Simulacion.ORDEN_RETIRARSE, PackedInt32Array(), PackedInt32Array())
	comprobar(not sim.aplicar() and sim.estado().resultado == Simulacion.SE_RETIRO, "se retira")
	for caso in MenuInterfaz.IDIOMAS.size() * 3:
		var codigo: String = MenuInterfaz.IDIOMAS.keys()[caso / 3]
		var hoja: String = ["final", "final, la segunda página", "salon"][caso % 3]
		i.poner_idioma(codigo, false)
		await _mostrar(hoja, i.menu.final.pasar if caso % 3 == 1 else i.menu.abrir.bind(hoja))
		for l: LetraMenu in i.menu.piedra.find_children("*", "Label", false, false).filter(func(n: Node) -> bool: return n is LetraMenu and n.text != "" and n.is_visible_in_tree()):
			celdas += 1
			if not l.entera() or l.tamano < TemaInterfaz.CHICA:
				cortadas.append("%s: %s" % [codigo, l.text])
		for t: TablaInterfaz in i.menu.find_children("*", "TablaInterfaz", true, false).filter(func(n: Node) -> bool: return n.is_visible_in_tree()):
			for f in t.filas:
				var anchos := Array(f.slice(2)).map(t._ancho_de)
				celdas += anchos.size()
				if f[0] == ":":
					if anchos.reduce(func(a: float, b: float) -> float: return a + b + 8.0, TablaInterfaz.HUECO) > t.size.x:
						cortadas.append("%s: %s" % [codigo, " ".join(f.slice(2))])
					continue
				for k in anchos.size():
					if anchos[k] > t._anchos[k] - TablaInterfaz.HUECO + 1.0:
						cortadas.append("%s: %s" % [codigo, f[k + 2]])
	i.menu.cerrar()
	_reglas_del_salon()
	comprobar(celdas > 400 and cortadas.is_empty(), "el final y el salón de la fama se leen enteros en los nueve idiomas, %d celdas%s" % [celdas, "" if cortadas.is_empty() else ". Cortadas: " + "; ".join(cortadas.slice(0, 5))])


## Cuándo entra un puntaje en el salón de la fama: HallOfFame::add_hall_of_fame. Con la partida terminada.
func _reglas_del_salon() -> void:
	var este := int(sim.salon().get_slice("\t", MenuSalon.PUNTAJE))
	var entra := func(habia: Array) -> Array:      # el puesto, y cómo queda la lista
		var f := FileAccess.open(MenuSalon.ruta(), FileAccess.WRITE)
		for n: int in habia:
			f.store_line("Ana\t%d\t1\t1000\t1001\t10\t2026-12-24" % n)
		f.close()
		return [MenuSalon.anotar(sim)] + Array(MenuSalon.leer()).map(func(c: PackedStringArray) -> int: return int(c[MenuSalon.PUNTAJE]))
	comprobar(este > 1 and entra.call([]) == [1, este], "el primero entra en el salón de la fama: %d" % este)
	comprobar(entra.call([este + 1, este, este, este - 1]) == [4, este + 1, este, este, este, este - 1], "con el mismo puntaje que otros, abajo de ellos")
	comprobar(entra.call([este + 2, este + 1, este - 1, este - 1, este - 1, este - 1]) == [3, este + 2, este + 1, este, este - 1, este - 1, este - 1], "con los seis puestos llenos, se va el último")
	comprobar(entra.call([este + 1, este, este, este, este, este]) == [0, este + 1, este, este, este, este, este], "y si no supera a ninguno, no entra")


## Cada partida de pruebas/puente/nuevas.txt, elegida en el menú con el mouse y el teclado. La grabación dice con qué empezó, y ./sk probar puente
## la compara con la que se elige en el 2D.
func nuevas() -> void:
	var n := 0
	get_window().size = Vector2i(1920, 1008)      # sin pantalla nace de 64 x 64
	get_viewport().disable_3d = true
	await _cuadros(4)
	for renglon in FileAccess.get_file_as_string(p.argumentos.casos).split("\n", false):
		if renglon.begins_with("#"):
			continue
		var c := renglon.split("\t")
		i.menu.nueva = MenuNueva.new()         # como la primera vez
		await apretar("menu", "abrir el menú")
		await apretar("nueva", "partida nueva")
		var velocidad := p.velocidad
		if c[1] != "-":
			await _escribir("tu_nombre", c[1])
		for t in c[3].split(" ", false):
			await _elegir_en_nueva(t.get_slice("=", 0), int(t.get_slice("=", 1)))
		await apretar("hoja_avanzadas1", "la hoja del mapa")
		await _escribir("numero_de_mapa", c[2])
		comprobar(i.menu.hoja == "nueva" and p.velocidad == velocidad, "%s: lo que se escribe no es un atajo" % c[0])
		var eligio := i.menu.nueva.ajustes
		await apretar("empezar", "empezar")
		await apretar("si", "dejar la que estaba")
		await esperar(func() -> bool: return not i.menu.visible, 100, "%s: empieza" % c[0])
		var f := FileAccess.open(carpeta.path_join("nueva-%d.ordenes" % n), FileAccess.WRITE)
		f.store_string(sim.grabacion())
		f.close()
		i.menu.nueva = MenuNueva.new()         # como al abrir el programa otra vez
		i.menu.abrir("nueva")
		i.menu.nueva.recordar()
		comprobar(i.menu.nueva.ajustes == eligio and (c[1] == "-" or c[1].begins_with(i.menu.nueva.jugador) and i.menu.nueva.jugador != ""), "%s: se recuerda para la próxima" % c[0])
		i.menu.cerrar()
		n += 1
	await _numeros_de_mapa()


## El número de mapa: uno nuevo cada vez que se abre la hoja, como el 2D, también si en el medio se vio jugar a la computadora. El que se escribió
## queda mientras no se lo juegue, y para repetir un mapa se lo escribe de nuevo.
func _numeros_de_mapa() -> void:
	var abrir := func() -> String:
		await apretar("nueva", "partida nueva")
		return i.menu.nueva.mapa
	var escribir := func(numero: String) -> void:
		await apretar("hoja_avanzadas1", "la hoja del mapa")
		await _escribir("numero_de_mapa", numero)
	var jugar := func(boton: String) -> int:
		await apretar(boton, "empezar")
		if buscar("si"):
			await apretar("si", "dejar la que estaba")
		await esperar(func() -> bool: return not i.menu.visible, 100, "empieza")
		await apretar("menu", "abrir el menú")
		return sim.estado().semilla
	i.menu.nueva = MenuNueva.new()
	await apretar("menu", "abrir el menú")
	var uno: String = await abrir.call()
	await apretar("volver", "volver")
	comprobar(uno != await abrir.call(), "sin escribir nada, cada vez propone otro número")
	await escribir.call("447")
	await apretar("hoja_basicas", "otra hoja")
	await apretar("volver", "volver")
	comprobar(await abrir.call() == "447", "el que se escribió queda, si no se lo jugó")
	comprobar(await jugar.call("empezar") == 447, "y se juega ése")
	comprobar(await jugar.call("demo") != 447, "después, ver jugar a la computadora")
	comprobar(await abrir.call() != "447", "y la próxima no propone el que ya se jugó")
	await escribir.call("447")
	comprobar(await jugar.call("empezar") == 447, "pero escribiéndolo de nuevo, se repite")
	comprobar(await abrir.call() != "447", "y otra vez propone otro")
	i.menu.cerrar()


# Guardar con el nombre que se quiera: se escribe y se guarda; si ya hay una que se llama así, pregunta
func _con_nombre() -> void:
	for va: Array in [["Mi reino", "Mi reino"], ["a/b:c", "a b c"], [" ..x.sav ", "x"], ["auto", "auto_"], ["nul", "nul_"], ["Com1", "Com1_"], ["con.v2", "con_.v2"], ["Conan", "Conan"], ["  ", ""], ["Año 1", "Año 1"]]:
		comprobar(MenuPartidas.nombre_de_archivo(va[0]) == va[1], "«%s» se guarda como «%s»" % va)
	var donde := OS.get_environment("SKCONFIG")
	var ruta := donde.path_join("Mi reino.SAV")
	await apretar("guardar", "guardar con un nombre")
	await _escribir("nombre", "Mi reino")
	if carpeta:
		await _guardar("con-nombre")
	await apretar("archivo_nuevo", "guardarla")
	await _cuadros(4)
	comprobar(p.archivo == ruta and FileAccess.file_exists(ruta) and "Mi reino.SAV" in " ".join(_textos(i.menu)), "guardada como «Mi reino», y lo dice")
	var suma := FileAccess.get_md5(ruta)
	await apretar("guardar", "guardar otra")
	comprobar(i.menu.partidas.escrito == "" and buscar("archivo_" + ruta) != null, "el nombre empieza vacío, y la guardada está en la lista")
	await _escribir("nombre", "mi reino")
	await apretar("archivo_nuevo", "con el mismo nombre")
	comprobar(buscar("si") != null and FileAccess.get_md5(ruta) == suma, "antes de pisarla, pregunta")
	await apretar("no", "que no")
	comprobar(FileAccess.get_md5(ruta) == suma, "con que no, no la toca")
	var largo := donde.path_join("%s final 7.SAV" % "Una partida con un nombre larguísimo ".repeat(3).left(90))
	var chica := func() -> int: return i.menu.partidas.lista.find_children("*", "LetraMenu", true, false).map(func(l: LetraMenu) -> int: return l.tamano).min()
	var antes: int = chica.call()
	DirAccess.copy_absolute(ruta, largo)
	i.menu.abrir("guardar")
	await _cuadros(4)
	if carpeta:
		await _guardar("nombre-largo")
	var dicen := " ".join(_textos(i.menu))
	comprobar("…al 7.SAV" in dicen and "Mi reino.SAV" in dicen and chica.call() == antes, "un nombre muy largo se recorta, y la letra de la lista no se achica")
	DirAccess.remove_absolute(largo)
	i.menu.abrir("guardar")
	await _cuadros(4)
	await apretar("archivo_" + ruta, "elegirla")
	await apretar("borrar", "borrarla")
	await apretar("si", "que sí")
	comprobar(not FileAccess.file_exists(ruta), "y se puede borrar")
	await _esc()
	if buscar("guardar") == null:
		await apretar("menu", "abrir el menú")


# La escribe letra por letra en ese campo, con el teclado
func _escribir(clave: String, que: String) -> void:
	var campo: Control = null
	for l in i.menu.find_children("*", "LineEdit", true, false):
		campo = l if l.clave == clave else campo
	if not comprobar(campo != null, "está el campo %s" % clave):
		return
	await clic(campo.get_global_rect().get_center())
	for letra in que:
		for apretada in [true, false]:
			var e := InputEventKey.new()
			e.keycode = OS.find_keycode_from_string(letra.to_upper())
			e.unicode = letra.unicode_at(0)
			e.pressed = apretada
			Input.parse_input_event(e)
		await _cuadros(1)
	await _cuadros(2)


func _elegir_en_nueva(que: String, valor: int) -> void:
	var m := i.menu.nueva
	var va: String = MenuNueva.NUMEROS.get(que, ["basicas"])[0]
	for h: String in MenuNueva.FILAS:
		if (MenuNueva.FILAS[h] as Array).any(func(f: Array) -> bool: return f[0] == que):
			va = h
	if MenuNueva.METAS.any(func(f: Array) -> bool: return que in f):
		va = "objetivos"
	if m.hoja != va:
		await apretar("hoja_" + va, "la hoja " + va)
	if va != "objetivos" and not MenuNueva.NUMEROS.has(que):
		await apretar(que + str(valor), "%s: %d" % [que, valor])
	elif que.begins_with("meta_"):
		if m.ajustes[que] != valor:
			await apretar(que, que)
	else:
		for k in 100:
			if m.ajustes[que] != valor:
				await apretar(que + ("+" if m.ajustes[que] < valor else "-"), que)
		comprobar(m.ajustes[que] == valor, "%s llega a %d" % [que, valor])


func _jugar_en_red(creo: bool) -> void:
	var m := i.menu
	if p.hay_partida:
		p.dejar()
	m.abrir("multijugador")
	m.abrir("red_crear" if creo else "red_unirse")
	if creo:
		m.red._crear()
	else:
		await get_tree().create_timer(1.0).timeout
		m.red.direccion = "127.0.0.1"
		m.red._unirse()
	var desde := Time.get_ticks_msec()
	var listo := false
	var visto := ""
	while Time.get_ticks_msec() - desde < 60000 and not (p.en_red and p.pasos > 100):
		await get_tree().process_frame
		if m.red.etapa != "sala" or m.red.jugadores.size() < 2:
			continue
		var ahora := "%s | %s | gente %s | charla %s | terreno %d | raza %d color %d" % [m.hoja, m.red.etapa, m.red.jugadores, m.red.charla, m.nueva.ajustes.terreno, m.nueva.raza, m.nueva.color]
		if ahora != visto:
			visto = ahora
			print("SALA ", ahora)
		if not listo:
			listo = true
			if creo:
				m.nueva.ajustes.terreno = 2
			m.red.decir = "soy " + ("la anfitriona" if creo else "el invitado")
			m.red._decir()
			await get_tree().create_timer(2.0).timeout
			m.red._red.red_elegir("listo", 1)
		elif creo and m.red.puedo_empezar:
			await get_tree().create_timer(2.0).timeout
			m.red._red.red_elegir("empezar", 1)
	print("JUEGO en_red=%s pasos=%d menu=%s terreno=%d" % [p.en_red, p.pasos, m.visible, m.nueva.ajustes.terreno])
	Entidades3D.salir(get_tree())


## La barra de arriba: todo lo que dice entra en su lugar, en los nueve idiomas, de una pantalla de 4:3 a una bien ancha, y con los números más largos.
func _la_barra() -> void:
	const NOMBRE_LARGO := "Rajasthani-Ghassanzadeh"
	var antes := get_window().size
	var idioma := i.idioma
	var mal := []
	var b := i.barra
	for tamano: Vector2i in [Vector2i(1920, 1080), Vector2i(1280, 720), Vector2i(1440, 1080), Vector2i(2560, 1080), Vector2i(3840, 2160)]:
		get_window().size = tamano
		for codigo: String in MenuInterfaz.IDIOMAS:
			i.poner_idioma(codigo, false)
			await _cuadros(2)
			b._desde = -9.0                # que no vuelva a escribir los de la partida
			b._valor("comida", -1234567, -123456)
			b._valor("tesoro", 12345678, 1234567)
			b._valor("reputacion", -100, -100)
			b._reino.poner(NOMBRE_LARGO, "renglon", 1, HORIZONTAL_ALIGNMENT_LEFT)
			b._letras()
			var letra: Font = b._valores.fecha.get_theme_font("font")
			var fechas := range(365).map(func(k: int) -> String: return i.sim.nombre("c", k))      # la más ancha del año
			b._poner_fecha(fechas.reduce(func(a: String, q: String) -> String: return q if letra.get_string_size(q).x > letra.get_string_size(a).x else a))
			await _cuadros(1)
			var letras: Array = b._reportes.map(func(q: BotonBarra) -> LetraMenu: return q.letra) + [b._menu.letra, b._reino]
			for l: LetraMenu in letras:
				if l.tamano < TemaInterfaz.CHICA or not l.entera():
					mal.append("%s, %s: «%s» a %d" % [tamano, codigo, l.text, l.tamano])
			var lugares := []              # lo que ocupa cada cosa, con su dibujo: nada pisa a lo de al lado
			for que: String in BarraInterfaz.COSAS:
				var c: Control = b._cajas[que]
				lugares.append([que, Rect2(c.position, Vector2(c.get_combined_minimum_size().x, c.size.y))])
			lugares.append(["reino", b._color.get_rect().merge(b._reino.get_rect())])
			lugares.append(["velocidad", b._lento.get_rect().merge(b._pausa.get_rect())])
			lugares.append(["rótulos", b._partes[0].grow(-ArteInterfaz.GRANITO)])
			lugares.append(["globos", b._partes[2].grow(-ArteInterfaz.GRANITO)])
			for k in lugares.size():
				for j in k:
					if (lugares[k][1] as Rect2).intersects(lugares[j][1]):
						mal.append("%s, %s: se pisan %s y %s, %s y %s" % [tamano, codigo, lugares[k][0], lugares[j][0], lugares[k][1], lugares[j][1]])
			if b._pausa.get_rect().end.x > b._partes[1].end.x - ArteInterfaz.MARCO - 4.0:
				mal.append("%s, %s: la pausa, pegada al filete" % [tamano, codigo])
			if b._velocidad.get_minimum_size().x > BarraInterfaz.DE_VELOCIDAD:
				mal.append("%s, %s: «%s» no entra" % [tamano, codigo, b._velocidad.text])
	get_window().size = antes
	i.poner_idioma(idioma, false)
	b._desde = 1.0
	b._visto = []
	await _cuadros(2)
	comprobar(mal.is_empty(), "la barra de arriba se lee entera en los nueve idiomas y en cinco pantallas" + ("" if mal.is_empty() else ": %d no, como\n      %s" % [mal.size(), "\n      ".join(mal.slice(0, 8))]))


## Lo de adentro queda igual de lejos de los dos lados en el panel, los informes y las noticias; y cuando hace falta la barra para correrlo, no se mueve ni se angosta.
func _margenes() -> void:
	for caso: Array in [["el panel", i.panel, func() -> void: i.eleccion.elegir("e", [i.indice.id_de("e", filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS)[0][Simulacion.EDIFICIO_RECNO])] as Array[int])],
			["un informe", i.reportes, func() -> void: i.reportes.abrir(Simulacion.REPORTE_REINOS)], ["las noticias", i.avisos._marco, func() -> void: i.reportes.cerrar()]]:
		caso[2].call()
		for k in 10:
			i.dibujar(PanelInterfaz.CADA)
			await _cuadros(1)
		var corre: ScrollContainer = caso[1].find_children("*", "ScrollContainer", true, false)[0]
		var dentro: Control = corre.get_child(0).get_child(0)
		var hoja: Rect2 = caso[1].get_global_rect()
		var antes := dentro.get_global_rect()
		comprobar(absf((antes.position.x - hoja.position.x) - (hoja.end.x - antes.end.x)) < 1.0, "%s: %.1f puntos de margen a la izquierda y %.1f a la derecha" % [caso[0], antes.position.x - hoja.position.x, hoja.end.x - antes.end.x])
		var largo := Control.new()
		largo.custom_minimum_size.y = 3000
		dentro.add_child(largo)
		for k in 3:
			i.dibujar(0.0)
			await _cuadros(2)
		var ahora := dentro.get_global_rect()
		var barra := corre.get_v_scroll_bar()
		comprobar(barra.is_visible_in_tree() and is_equal_approx(ahora.position.x, antes.position.x) and is_equal_approx(ahora.size.x, antes.size.x) and barra.get_global_rect().position.x >= ahora.end.x,
				"con la barra puesta, lo de %s no se corre ni se angosta" % caso[0])
		largo.free()
	i.avisos.abrir_registro()
	for k in 10:
		i.dibujar(PanelInterfaz.CADA)
		i.avisos.ensuciar()
		await _cuadros(1)
	var lista: ScrollContainer = i.avisos._corre
	var ve := lista.get_global_rect()
	var cortadas: Array = i.avisos._piezas_n.caja.get_children().filter(func(c: Control) -> bool: return c.get_global_rect().position.y < ve.end.y - 1.0 and c.get_global_rect().end.y > ve.end.y + 1.0)
	comprobar(cortadas.is_empty(), "en el registro de noticias no queda ninguna cortada al pie, de %d" % i.avisos._piezas_n.caja.get_child_count())
	i.avisos.abrir_registro()
	i.eleccion.vaciar()
	await _cuadros(4)


## Los datos y la gente van arriba de los botones: con el mouse en el panel, un renglón de más no los corre; al salir, el panel se acomoda.
func _datos_arriba() -> void:
	var soldado: PackedInt32Array = _de_clase("H").filter(func(u: PackedInt32Array) -> bool: return u[Simulacion.UNIDAD_PROPIA] == 1)[0]
	var pueblo := 0
	for t: PackedInt32Array in filas(sim.pueblos(), Simulacion.PUEBLO_CAMPOS):
		if i.indice.es_propio(i.indice.id_de("p", t[Simulacion.PUEBLO_RECNO])):
			pueblo = t[Simulacion.PUEBLO_RECNO]
	for caso: Array in [["u", soldado[Simulacion.UNIDAD_RECNO], "botones"], ["p", pueblo, "todos"]]:
		await mover(get_viewport().get_visible_rect().size / 2.0)
		i.eleccion.elegir(caso[0], [i.indice.id_de(caso[0], caso[1])] as Array[int])
		for k in 10:                       # el mundo está quieto: la interfaz se dibuja a mano
			i.dibujar(PanelInterfaz.CADA)
			await _cuadros(1)
		var arriba := i.panel.find_child("arriba", true, false) as ReservaInterfaz
		var boton: BotonInterfaz = null
		for b in i.panel.find_children("*", "Button", true, false):
			if b is BotonInterfaz and b._figura and boton == null:
				boton = b
		if not comprobar(arriba != null and boton != null, "%s %d tiene sus datos arriba, y botones con figura" % [caso[0], caso[1]]):
			continue
		var antes := boton.global_position.y
		comprobar(arriba.get_global_rect().end.y <= antes, "los datos de %s, arriba de los botones" % caso[0])
		await mover(boton.get_global_rect().get_center())
		i.dibujar(0.0)
		await _cuadros(2)
		var de_mas := TemaInterfaz.letrero("88")
		arriba.adentro.add_child(de_mas)
		i.dibujar(0.0)
		await _cuadros(3)
		comprobar(is_equal_approx(boton.global_position.y, antes), "con el mouse encima, un renglón más no corre los botones de %s" % caso[0])
		await mover(get_viewport().get_visible_rect().size / 2.0)
		i.dibujar(0.0)
		await _cuadros(3)
		comprobar(boton.global_position.y > antes + 8.0, "y al salir, entra")
		de_mas.free()
	i.eleccion.vaciar()
	await _cuadros(4)


## «Vender» no cambia de lugar: en cada tipo de edificio y en los nueve idiomas, con y sin cada uno de los botones que van y vienen, con «Demoler» en su lugar, y cuando la obra
## termina con el edificio elegido, y con el nombre de pueblo más largo. Las órdenes que hay se le dan al panel a mano; lo demás lo arma él.
## Y «Cancelar obra» se lee del tamaño de los demás.
func _vender() -> void:
	const PUEBLO_LARGO := "KwaKhandempemvu"
	const VAN_Y_VIENEN := [Simulacion.ORDEN_PEDIR_REPARACION, Simulacion.ORDEN_SACAR_CONSTRUCTOR, Simulacion.ORDEN_FABRICAR, Simulacion.ORDEN_INVESTIGAR]
	var piezas: PiezasInterfaz = i.panel._piezas
	var esta := func() -> Rect2:
		await _cuadros(2)
		for orden: int in [Simulacion.ORDEN_VENDER, Simulacion.ORDEN_DEMOLER]:
			if buscar("%d:" % orden):
				return buscar("%d:" % orden).get_global_rect()
		return Rect2()
	var donde := func(ordenes: Dictionary) -> Rect2:
		i.panel.acciones = ordenes
		piezas.empezar()
		PanelEdificio.armar(i.panel, piezas)
		piezas.terminar()
		return await esta.call()
	var nombres := pueblos().map(func(t: PackedInt32Array) -> String: return sim.nombre("p", t[Simulacion.PUEBLO_RECNO]))
	var mal := []
	var chicos := []
	var largos := 0
	var lugar := {}                        # el de cada tipo, en cada idioma
	for codigo: String in MenuInterfaz.IDIOMAS:
		i.poner_idioma(codigo, false)
		for e: PackedInt32Array in filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS):
			if not e[Simulacion.EDIFICIO_PROPIO] or e[Simulacion.EDIFICIO_EN_OBRA] or lugar.has([codigo, e[Simulacion.EDIFICIO_TIPO]]):
				continue
			i.eleccion.elegir("e", [e[Simulacion.EDIFICIO_ID]] as Array[int])
			i.dibujar(PanelInterfaz.CADA)
			var hay := i.panel.acciones.duplicate()
			var r := e[Simulacion.EDIFICIO_RECNO]
			var fila := func(orden: int) -> Array: return [PackedInt32Array([orden, r, 0, 0, 0, 0, 0, 0, 0, 0])]
			var pelado := hay.duplicate()
			for orden: int in VAN_Y_VIENEN:
				pelado.erase(orden)
			var casos := {"como está": hay, "sin nada más": pelado}
			for orden: int in VAN_Y_VIENEN.slice(0, 2):
				casos[sim.nombre("b", orden).get_slice("\n", 0)] = pelado.merged({orden: fila.call(orden)})
			var roto := hay.duplicate()
			roto.erase(Simulacion.ORDEN_VENDER)
			roto[Simulacion.ORDEN_DEMOLER] = fila.call(Simulacion.ORDEN_DEMOLER)
			casos["muy dañado"] = roto
			var lugares := {}
			for caso: String in casos:
				piezas.soltar_fijos()
				lugares[caso] = await donde.call(casos[caso])
			for antes: Array in [["al terminar la obra", Simulacion.ORDEN_CANCELAR_OBRA], ["al tomarlo", Simulacion.ORDEN_TOMAR_EDIFICIO]]:
				piezas.soltar_fijos()          # estaba elegido desde antes
				await donde.call({antes[1]: fila.call(antes[1])})
				var cancelar := buscar("%d:" % Simulacion.ORDEN_CANCELAR_OBRA) as BotonInterfaz
				if cancelar and cancelar._texto.get_theme_font_size("font_size") < TemaInterfaz.NORMAL:
					chicos.append("%s, «%s» a %d" % [codigo, cancelar._texto.text, cancelar._texto.get_theme_font_size("font_size")])
				lugares[antes[0]] = await donde.call(hay)
			var titulo := i.nombre_de(e[Simulacion.EDIFICIO_ID])
			for n: String in nombres:
				if n in titulo:
					(piezas._hay["encabezado"] as EncabezadoInterfaz).poner(titulo.replace(n, PUEBLO_LARGO), i.nombre_de_reino(e[Simulacion.EDIFICIO_REINO]), Color.RED, null)
					lugares["con un nombre largo"] = await esta.call()
					largos += 1
			var va: Rect2 = lugares["como está"]
			lugar[[codigo, e[Simulacion.EDIFICIO_TIPO]]] = va
			for caso: String in lugares:
				var este: Rect2 = lugares[caso]
				if este.position != va.position or absf(este.size.x - va.size.x) > 3.0 or not este.has_area():      # solo, es 3 más ancho: no hay separación
					mal.append("%s, %s: %s, y va en %s" % [i.nombre_de(e[Simulacion.EDIFICIO_ID]), caso, lugares[caso], va])
	i.eleccion.vaciar()
	comprobar(lugar.values().all(func(r: Rect2) -> bool: return r.position == lugar.values()[0].position), "y es el mismo en todos los tipos e idiomas")
	comprobar(largos > 0 and mal.is_empty(), "«Vender» está siempre en el mismo lugar en los %d tipos de edificio, también con %d nombres largos" % [lugar.size() / MenuInterfaz.IDIOMAS.size(), largos] + ("" if mal.is_empty() else ". Se corre %d veces, como: %s" % [mal.size(), "; ".join(mal.slice(0, 3))]))
	comprobar(chicos.is_empty(), "y «Cancelar obra» se lee del tamaño de los demás" + ("" if chicos.is_empty() else ". Se achica %d veces, como: %s" % [chicos.size(), "; ".join(chicos.slice(0, 3))]))


## Cómo salió un soborno o un asesinato: el que salió bien pero le costó la vida al espía no va todo en verde. En el panel del edificio y, si se eligió
## otra cosa, en un cartel, que tiene un solo color. Y cambia de idioma mientras se lo mira.
func _como_salio(edificio: int) -> void:
	const CASOS := [[Simulacion.SOBORNADO, 1, {"soborno_bien": true}], [Simulacion.SOBORNADO, 0, {"soborno_mal": false, "espia_ejecutado": false}],
			[Simulacion.ASESINADO, 1, {"asesinato_bien": true, "espia_escapo": true}], [Simulacion.ASESINADO, 2, {"asesinato_bien": true, "espia_ejecutado": false}],
			[Simulacion.ASESINADO, 0, {"asesinato_mal": false, "espia_ejecutado": false}]]
	var idioma := i.idioma
	for caso: Array in CASOS:
		var recno := i.indice.recno(edificio)
		i.eleccion.elegir("e", [edificio] as Array[int])
		i.panel.soborno_en = recno
		await _mostrar("cómo salió", func() -> void:
			i._salio(recno, caso[0], caso[1])
			i.panel.ensuciar())
		for codigo in [idioma, "de" if idioma == "es" else "es", idioma]:
			i.poner_idioma(codigo, false)
			await _mostrar("cómo salió", i.panel.ensuciar)
			for clave: String in caso[2]:
				var son := i.panel.find_children("*", "Label", true, false).filter(func(l: Label) -> bool: return l.is_visible_in_tree() and sim.texto(clave) in l.text)
				if son.size() != 1 or (son[0] as Label).get_theme_color("font_color") != TemaInterfaz.en_piedra(TemaInterfaz.VERDE if caso[2][clave] else TemaInterfaz.ROJO):
					_mal_salio.append("%s: «%s»" % [_que_se_mira, sim.texto(clave)])
		i.eleccion.vaciar()
		i.panel.soborno_en = recno
		i._salio(recno, caso[0], caso[1])
		var color := i.avisos._dice.get_theme_color("font_color")
		var buenas: Array = (caso[2] as Dictionary).values()
		if color != TemaInterfaz.en_piedra(TemaInterfaz.VERDE if not false in buenas else TemaInterfaz.ROJO if not true in buenas else TemaInterfaz.LETRA):
			_mal_salio.append("%s, en el cartel" % _que_se_mira)
		i.callar()


## Un botón de los que tienen su lugar fijo, apagado: con lo que la simulación puede contestar a cada orden, el motivo se lee en los nueve idiomas, y nada se achica para que entre: crece el botón.
func _motivos_iguales() -> void:
	var tenia := get_window().size
	await _motivos_a(tenia)
	for chica: Vector2i in [Vector2i(1366, 768), Vector2i(1280, 720)]:
		get_window().size = chica
		await _cuadros(4)
		await _motivos_a(chica)
	get_window().size = tenia
	await _cuadros(4)
	await _crece_y_vuelve()


## Un botón que creció para su motivo: cuando el motivo se va conserva el alto mientras el mouse está en el panel, y después vuelve al suyo.
func _crece_y_vuelve() -> void:
	var v := VBoxContainer.new()
	i._raiz.add_child(v)
	v.size.x = TemaInterfaz.CONTENIDO
	i.poner_idioma("de", false)      # «Höheres Wesen beschwören», con su motivo, crece en cualquier ventana
	var g := PiezasInterfaz.new(v).fijos("g")
	var altos := []
	for motivo: String in [i.panel.motivo_de(Simulacion.ORDEN_INVOCAR_DIOS, Simulacion.MOTIVO_YA_HAY_UNO), "", ""]:
		var b := g.boton("uno", {"texto": sim.nombre("b", Simulacion.ORDEN_INVOCAR_DIOS).get_slice("\n", 0), "motivo": motivo})
		g.boton("otro", {"texto": "—"})
		for k in 2:
			g.seguir_reservas(altos.size() == 2)
			await _cuadros(1)
		altos.append(b.size.y)
	v.queue_free()
	comprobar(altos[0] > BotonInterfaz.alto_fijo and altos[1] == altos[0] and altos[2] == BotonInterfaz.alto_fijo, "un botón que creció para su motivo no se achica con el mouse en el panel, y después vuelve a su alto: %s" % [altos])


func _motivos_a(tamano: Vector2i) -> void:
	const CASOS := [[Simulacion.ORDEN_PREMIAR, [Simulacion.MOTIVO_FALTA_DINERO], "$30"], [Simulacion.ORDEN_PREMIAR_EN_EDIFICIO, [Simulacion.MOTIVO_FALTA_DINERO], "$30"],
			[Simulacion.ORDEN_PATRULLAR, [Simulacion.MOTIVO_FALTA_GENTE]], [Simulacion.ORDEN_SACAR_TRABAJADORES, [Simulacion.MOTIVO_FALTA_GENTE, "viven_afuera"]],
			[Simulacion.ORDEN_CONTRATAR_CARAVANA, [Simulacion.MOTIVO_FALTA_DINERO, Simulacion.MOTIVO_FALTA_GENTE]], [Simulacion.ORDEN_PEDIR_REPARACION, [Simulacion.MOTIVO_FALTA_CONSTRUCTOR]],
			[Simulacion.ORDEN_INVOCAR_DIOS, [Simulacion.MOTIVO_YA_HAY_UNO, Simulacion.MOTIVO_FALTA_JEFE, Simulacion.MOTIVO_FALTAN_ORACIONES]],
			[Simulacion.ORDEN_RECLUTAR, [Simulacion.MOTIVO_FALTA_FUERTE, Simulacion.MOTIVO_FALTA_GENTE, Simulacion.MOTIVO_FALTA_LEALTAD]],
			[Simulacion.ORDEN_ENTRENAR, [Simulacion.MOTIVO_FALTA_FUERTE, Simulacion.MOTIVO_FALTA_GENTE, Simulacion.MOTIVO_FALTA_DINERO]],
			[Simulacion.ORDEN_COBRAR_IMPUESTO, [Simulacion.MOTIVO_FALTA_LEALTAD]], [Simulacion.ORDEN_SUBVENCIONAR, [Simulacion.MOTIVO_FALTA_DINERO], "$1.200"],
			[Simulacion.ORDEN_SUBVENCIONAR + 1000, [Simulacion.MOTIVO_FALTA_DINERO], "$1.200"], [Simulacion.ORDEN_DESEMBARCAR, [Simulacion.MOTIVO_FALTA_GENTE, "a_la_costa"]],
			[Simulacion.ORDEN_PODER_DIVINO + 2100, [Simulacion.MOTIVO_FALTAN_ORACIONES]], [Simulacion.ORDEN_PODER_DIVINO + 3100, [Simulacion.MOTIVO_FALTAN_ORACIONES]], [Simulacion.ORDEN_PODER_DIVINO + 4100, [Simulacion.MOTIVO_FALTAN_ORACIONES]],
			[Simulacion.ORDEN_PODER_DIVINO + 4200, [Simulacion.MOTIVO_FALTAN_ORACIONES]], [Simulacion.ORDEN_PODER_DIVINO + 5100, [Simulacion.MOTIVO_FALTAN_ORACIONES]], [Simulacion.ORDEN_PODER_DIVINO + 6100, [Simulacion.MOTIVO_FALTAN_ORACIONES]],
			[Simulacion.ORDEN_PODER_DIVINO + 7100, [Simulacion.MOTIVO_FALTAN_ORACIONES]], [Simulacion.ORDEN_PODER_DIVINO + 8100, [Simulacion.MOTIVO_FALTAN_ORACIONES]], [Simulacion.ORDEN_PODER_DIVINO + 9100, [Simulacion.MOTIVO_FALTAN_ORACIONES]],
			[Simulacion.ORDEN_PODER_DIVINO + 10100, [Simulacion.MOTIVO_FALTAN_ORACIONES]]]
	var v := VBoxContainer.new()
	i._raiz.add_child(v)
	var g := PiezasInterfaz.new(v).fijos("g")
	var letra := 99.0                      # la más chica de un motivo, en puntos de la pantalla
	var chicos := {}
	var mirados := 0
	var mal := []
	for codigo: String in MenuInterfaz.IDIOMAS:
		i.poner_idioma(codigo, false)
		for caso: Array in CASOS:
			var dice := sim.nombre("b", caso[0]).get_slice("\n", 0)
			for motivo: Variant in caso[1] if dice else []:
				var b := g.boton("uno", {"texto": dice, "motivo": i.panel.motivo_de(caso[0], motivo) if motivo is int else sim.texto(motivo), "extra": caso[2] if caso.size() > 2 else ""})
				g.boton("otro", {"texto": "—"})
				v.size.x = TemaInterfaz.CONTENIDO
				await _cuadros(1)
				b._achicar()
				await _cuadros(1)
				mirados += 1
				var suya := b._porque.get_theme_font_size("font_size") * i.escala
				letra = minf(letra, suya)
				if suya < BotonInterfaz.SE_LEE - 0.1:
					(chicos.get_or_add("%s: %s" % [dice, b.motivo], []) as Array).append(codigo)
				if not b._porque.visible or b._caja.get_combined_minimum_size().y > b.size.y - 2.0:
					mal.append("«%s», «%s», en %s" % [dice, b.motivo, codigo])
				_que_se_mira = " (apagado, en %s, con la ventana de %s)" % [codigo, tamano]
				_mirar_letra(b)
	v.queue_free()
	comprobar(chicos.is_empty(), "en %d x %d, la letra más chica de un motivo es de %.1f puntos" % [tamano.x, tamano.y, letra] + ("" if chicos.is_empty() else ". Demasiado chicos: %s" % chicos))
	comprobar(mal.is_empty() and mirados > 160, "de %d botones apagados, en los nueve idiomas, se lee entero el motivo" % mirados + ("" if mal.is_empty() else ". No en %d:\n      %s" % [mal.size(), "\n      ".join(mal)]))


## Diplomacia: mientras se elige qué decir, el otro contesta o cambia la relación. Lo que se puede decir cambia, y lo que ya estaba no se corre.
func _respuestas_quietas() -> void:
	const CORTAN := [4, 5, 6, 12]  # TALK_END_TRADE_TREATY, _FRIENDLY_ y _ALLIANCE_, y TALK_DECLARE_WAR: valen en el momento
	var dicen := func() -> Dictionary:
		var r := {}
		for b in i.reportes.find_children("*", "Button", true, false):
			if b is BotonInterfaz and b.is_visible_in_tree() and b.clave.begins_with("decir"):
				r[b.clave] = b.get_global_rect()
		return r
	i.poner_idioma("es", false)
	i.reportes.abrir(1)
	i.reportes.parte = "hablar"
	var mirados := 0
	var corridos := []
	for f in range(0, sim.reinos().size(), Simulacion.REINO_CAMPOS):
		var r := sim.reinos()[f + Simulacion.REINO_RECNO]
		var temas := CORTAN.filter(func(t: int) -> bool: return r != i.indice.jugador and sim.puedo(Simulacion.ORDEN_PROPONER, PackedInt32Array(), PackedInt32Array([r, t])) == 0)
		if temas.is_empty():
			continue
		await _mostrar("diplomacia", func() -> void:
			i.reportes.reino = r
			i.reportes.armar())
		var antes: Dictionary = dicen.call()
		sim.ordenar(Simulacion.ORDEN_PROPONER, PackedInt32Array(), PackedInt32Array([r, temas[0]]))
		sim.aplicar()
		await _mostrar("diplomacia", i.reportes.armar)
		var ahora: Dictionary = dicen.call()
		mirados += int(ahora.keys() != antes.keys())
		for k: String in ahora:
			if antes.has(k) and ahora[k] != antes[k]:
				corridos.append("%s: %s, de %s a %s" % [i.nombre_de_reino(r), (buscar(k) as BotonInterfaz)._texto.text, antes[k].position, ahora[k].position])
	i.reportes.cerrar()
	comprobar(mirados > 0 and corridos.is_empty(), "al cambiar lo que se le puede decir a un reino, los botones que siguen no se corren (%d)" % mirados + ("" if corridos.is_empty() else ". %d sí, como: %s" % [corridos.size(), "; ".join(corridos.slice(0, 4))]))


## Lo que el panel explica: por qué está parado un edificio, por qué baja la lealtad de alguien, y para qué sirve lo que se puede construir. Que sea
## cierto lo mira prueba_porque.gd.
func _explicaciones() -> void:
	const CONSTRUCCION := 1
	i.poner_idioma("es", false)
	var mal := []
	var parados := 0
	var se_van := 0
	var lista := 0
	var pueblos_que_se_van := 0
	var de_afuera := 0
	var adentro := 0
	var elegir := func(clase: String, id: int) -> void:
		i.eleccion.elegir(clase, [id] as Array[int])
		i.dibujar(PanelInterfaz.CADA)
		await _cuadros(1)
	for e: PackedInt32Array in filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS):
		if not e[Simulacion.EDIFICIO_PROPIO]:
			continue
		var recno := e[Simulacion.EDIFICIO_RECNO]
		await elegir.call("e", e[Simulacion.EDIFICIO_ID])
		var dice := sim.nombre("d", recno)
		parados += int(dice != "")
		if dice and not dice in _textos(i.panel):
			mal.append("%s no dice «%s»" % [sim.nombre("e", recno), dice])
		var sacar := buscar("%d:" % Simulacion.ORDEN_SACAR_TRABAJADORES) as BotonInterfaz
		if sacar and e[Simulacion.EDIFICIO_TRABAJADORES] == 0 and sacar.motivo != sim.texto("nadie_adentro"):
			mal.append("%s, vacío, dice «%s»" % [sim.nombre("e", recno), sacar.motivo])
		for w: PackedInt32Array in filas(sim.trabajadores(recno), Simulacion.TRABAJADOR_CAMPOS):      # uno por edificio
			var por_que := sim.nombre("W", recno * 100 + w[Simulacion.TRABAJADOR_CUAL])
			if por_que:
				adentro += 1
				i.panel.trabajador = w[Simulacion.TRABAJADOR_CUAL]
				i.panel.ensuciar()
				i.dibujar(PanelInterfaz.CADA)
				await _cuadros(1)
				if not buscar("dato_lealtad").tooltip_text.begins_with(por_que):
					mal.append("en %s, la lealtad del %d no dice «%s»" % [sim.nombre("e", recno), w[Simulacion.TRABAJADOR_CUAL], por_que])
				i.panel.trabajador = 0
				break
		if sacar and e[Simulacion.EDIFICIO_TRABAJADORES] > 0 and sacar.motivo:
			de_afuera += 1
			if sacar.motivo != sim.texto("viven_afuera"):
				mal.append("%s, con gente de otro reino, dice «%s»" % [sim.nombre("e", recno), sacar.motivo])
	for t: PackedInt32Array in pueblos():
		await elegir.call("p", t[Simulacion.PUEBLO_ID])
		for z: PackedInt32Array in filas(sim.razas(t[Simulacion.PUEBLO_RECNO]), Simulacion.RAZA_CAMPOS):
			var por_que := sim.nombre("P", t[Simulacion.PUEBLO_RECNO] * 100 + z[Simulacion.RAZA_RAZA])
			pueblos_que_se_van += int(por_que != "")
			if (buscar("raza%d" % z[Simulacion.RAZA_RAZA]) as ColumnasInterfaz).tooltip_text != por_que:
				mal.append("en %s, los de la raza %d no dicen «%s»" % [sim.nombre("p", t[Simulacion.PUEBLO_RECNO]), z[Simulacion.RAZA_RAZA], por_que])
	for u: PackedInt32Array in filas(sim.unidades(), Simulacion.UNIDAD_CAMPOS):
		var por_que := sim.nombre("w", u[Simulacion.UNIDAD_RECNO]) if u[Simulacion.UNIDAD_PROPIA] else ""
		if not por_que and u[Simulacion.UNIDAD_OFICIO] != CONSTRUCCION:
			continue
		await elegir.call("u", u[Simulacion.UNIDAD_ID])
		if por_que:
			se_van += 1
			if not i.panel.find_children("*", "HBoxContainer", true, false).any(func(c: Node) -> bool: return (c as Control).tooltip_text == por_que):
				mal.append("la lealtad de %s no dice «%s»" % [sim.nombre("u", u[Simulacion.UNIDAD_RECNO]), por_que])
		if u[Simulacion.UNIDAD_OFICIO] != CONSTRUCCION or lista > 0 or not i.panel.acciones.has(Simulacion.ORDEN_CONSTRUIR):
			continue
		i.panel.abrir("construir")
		i.dibujar(PanelInterfaz.CADA)
		await _cuadros(1)
		for f: PackedInt32Array in i.panel.acciones[Simulacion.ORDEN_CONSTRUIR]:
			var tipo := f[Simulacion.ACCION_DATO2]
			var b := buscar("%d:%d,%d" % [Simulacion.ORDEN_CONSTRUIR, f[Simulacion.ACCION_DATO1], tipo]) as BotonInterfaz
			var sirve := sim.nombre("F", tipo + 100 * u[Simulacion.UNIDAD_RAZA])
			lista += 1
			if not b or b._dibujo.texture == null or b._extra.text != TemaInterfaz.plata(f[Simulacion.ACCION_COSTO]) or sirve.length() < 40 or not b.tooltip_text.contains(sirve):
				mal.append("%s, en la lista de construir" % sim.nombre("f", tipo))
	i.eleccion.vaciar()
	comprobar(not p.argumentos.has("corta") or (pueblos_que_se_van > 1 and de_afuera > 0), "también en los pueblos: %d veces; y %d edificios en los que nadie es del reino" % [pueblos_que_se_van, de_afuera])
	comprobar(parados > 0 and se_van > 0 and adentro > 0 and (lista > 7 or p.argumentos.has("corta")) and mal.is_empty(), "%d edificios parados y %d lealtades que bajan dicen por qué, y los %d que se pueden construir llevan dibujo, precio y para qué sirven" % [parados, se_van + pueblos_que_se_van + adentro, lista]
			+ ("" if mal.is_empty() else ". %d no: %s" % [mal.size(), "; ".join(mal.slice(0, 5))]))


## Un pueblo propio consigue su fuerte con el panel abierto: los botones que ya estaban no se mueven, y cada «Automático» llega al lado de lo suyo.
## Las órdenes se le dan al panel a mano, como en _vender().
func _con_un_fuerte_nuevo() -> void:
	const DEL_FUERTE := [Simulacion.ORDEN_COBRAR_IMPUESTO, Simulacion.ORDEN_IMPUESTO_AUTOMATICO, Simulacion.ORDEN_SUBVENCIONAR, Simulacion.ORDEN_SUBVENCION_AUTOMATICA]
	var piezas: PiezasInterfaz = i.panel._piezas
	var armar := func(ordenes: Dictionary) -> Dictionary:
		i.panel.acciones = ordenes
		piezas.empezar()
		PanelPueblo.armar(i.panel, piezas)
		piezas.terminar()
		await _cuadros(3)
		return _lugares()
	var mal := []
	var probados := 0
	for codigo: String in MenuInterfaz.IDIOMAS:
		i.poner_idioma(codigo, false)
		for t: PackedInt32Array in pueblos():
			i.eleccion.elegir("p", [t[Simulacion.PUEBLO_ID]] as Array[int])
			i.dibujar(PanelInterfaz.CADA)
			var con := i.panel.acciones.duplicate()
			if not DEL_FUERTE.all(func(orden: int) -> bool: return con.has(orden)):
				continue
			var sin := con.duplicate()
			for orden: int in DEL_FUERTE:
				sin.erase(orden)
			piezas.soltar_fijos()
			var antes: Dictionary = await armar.call(sin)
			var ahora: Dictionary = await armar.call(con)
			probados += 1
			if not _automaticos_al_lado():
				mal.append("%s, %s: los «Automático», lejos de lo suyo" % [codigo, i.nombre_de(t[Simulacion.PUEBLO_ID])])
			for k: String in antes:
				if not k.begins_with("raza") and ahora.get(k) != antes[k]:
					mal.append("%s, %s: se corre %s" % [codigo, i.nombre_de(t[Simulacion.PUEBLO_ID]), k])
			var y_sin: Dictionary = await armar.call(sin)      # y si lo pierde, lo que no se ve no se puede tocar
			if y_sin.size() != antes.size() or not i.panel.find_children("*", "Button", true, false).filter(func(b: Node) -> bool: return b is BotonInterfaz and b.clave == "" and b.mouse_filter == Control.MOUSE_FILTER_STOP and b.is_visible_in_tree()).is_empty():
				mal.append("%s, %s: al perder el fuerte quedan botones" % [codigo, i.nombre_de(t[Simulacion.PUEBLO_ID])])
	i.eleccion.vaciar()
	comprobar(probados >= MenuInterfaz.IDIOMAS.size() and mal.is_empty(), "si un pueblo consigue su fuerte con el panel abierto, los botones no se corren y cada «Automático» queda al lado de lo suyo, %d veces" % probados + ("" if mal.is_empty() else ". %d no, como: %s" % [mal.size(), "; ".join(mal.slice(0, 4))]))


## El panel de cada cosa es el mismo, venga de donde venga la elección: sin nada elegido, o desde dos pueblos, un edificio o una unidad.
func _venga_de_donde_venga(cosas: Array) -> void:
	var elegir := func(c: Array, cuadros: int) -> void:
		i.eleccion.elegir(c[0], [c[1]] as Array[int])
		for k in cuadros:
			i.dibujar(PanelInterfaz.CADA)
			await _cuadros(1)
	var mal := []
	var pares := 0
	var solos := {}
	for c: Array in cosas:
		i.eleccion.vaciar()
		i.dibujar(PanelInterfaz.CADA)
		await _cuadros(1)
		await elegir.call(c, 3)
		solos[c] = _lugares()
	var de := func(clase: String, cuantas: int) -> Array:
		return cosas.filter(func(c: Array) -> bool: return c[0] == clase).slice(0, cuantas)
	for antes: Array in de.call("p", 2) + de.call("e", 1) + de.call("u", 1):
		for c: Array in cosas:
			if antes == c:
				continue
			pares += 1
			await elegir.call(antes, 1)
			await elegir.call(c, 3)
			if _lugares() != solos[c]:
				mal.append("%s, después de %s" % [i.nombre_de(c[1]), i.nombre_de(antes[1])])
	i.eleccion.vaciar()
	comprobar(pares > 20 and mal.is_empty(), "el panel de cada cosa es el mismo venga de donde venga la elección: %d pares" % pares + ("" if mal.is_empty() else ". %d no, como: %s" % [mal.size(), "; ".join(mal.slice(0, 6))]))


## Con la ayuda de abajo a la vista se abre el menú y se cambia el idioma: se lee entera, igual que al cerrarlo.
func _ayuda_en_otro_idioma() -> void:
	var mal := []
	var ayuda: Control = i._ayuda
	var dibujar := func() -> void:
		for k in 3:
			i.dibujar(0.0)
			await _cuadros(1)
	for tamano: Vector2i in [Vector2i(1920, 1080), Vector2i(1600, 900), Vector2i(1280, 720)]:
		get_window().size = tamano
		for de: String in ["en", "de"]:        # la más corta y la más larga
			for a: String in MenuInterfaz.IDIOMAS:
				i._ordenes = 0
				i._con_ayuda = true
				i.poner_idioma(de, false)
				await dibujar.call()
				if not ayuda.visible:
					mal.append("no se ve")
				i.menu.abrir("idioma")
				await dibujar.call()
				i.poner_idioma(a, false)
				await dibujar.call()
				var asi := ayuda.get_global_rect()
				i.menu.cerrar()
				await dibujar.call()
				if asi != ayuda.get_global_rect() or not get_viewport().get_visible_rect().encloses(asi):
					mal.append("de %s a %s en %s: %s, y va en %s" % [de, a, tamano, asi, ayuda.get_global_rect()])
			i._que_ayuda.custom_minimum_size.x = 0.0      # como en el primer cuadro de una partida
			i._que_ayuda.size.x = 0.0
			i.dibujar(0.0)
			if ayuda.size.y > 150.0:
				mal.append("en el primer cuadro mide %s, en %s" % [ayuda.size, tamano])
	comprobar(mal.is_empty(), "al cambiar el idioma, la ayuda de abajo se lee entera en los ocho" + ("" if mal.is_empty() else ". %d veces no, como: %s" % [mal.size(), "; ".join(mal.slice(0, 3))]))


## Una caravana o un barco con sus paradas: lo que lleva se ve entero, si no de entrada, al bajar; y la barra no toca los botones.
func _rutas_enteras() -> void:
	var mal := []
	var miradas := 0
	var corre := i.panel._corre
	var quienes := {}                      # uno de cada clase con dos paradas, y otro con tres
	var cuantas := func(u: PackedInt32Array) -> int: return sim.paradas(u[Simulacion.UNIDAD_RECNO]).size() / Simulacion.PARADA_CAMPOS
	var barcos := _de_clase("S")           # primero el que lleva gente: su panel es el más largo
	barcos.sort_custom(func(a: PackedInt32Array, b: PackedInt32Array) -> bool: return sim.a_bordo("u", a[Simulacion.UNIDAD_RECNO]).size() > sim.a_bordo("u", b[Simulacion.UNIDAD_RECNO]).size())
	for u: PackedInt32Array in _de_clase("C") + barcos:
		for hasta: int in [2, 3]:
			var clave := [u[Simulacion.UNIDAD_CLASE], hasta]
			if quienes.has(clave) or quienes.values().has(u):
				continue
			for e: PackedInt32Array in filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS):      # se le agregan las que falten; a la caravana, donde haya qué cargar
				var hay: int = cuantas.call(u)
				if hay >= hasta or filas(sim.paradas(u[Simulacion.UNIDAD_RECNO]), Simulacion.PARADA_CAMPOS).any(func(f: PackedInt32Array) -> bool: return f[Simulacion.PARADA_EDIFICIO] == e[Simulacion.EDIFICIO_RECNO]):
					continue
				if sim.ordenar(Simulacion.ORDEN_PARADA, PackedInt32Array(), PackedInt32Array([u[Simulacion.UNIDAD_RECNO], hay + 1, e[Simulacion.EDIFICIO_RECNO]])) == 0:
					sim.aplicar()
					if char(u[Simulacion.UNIDAD_CLASE]) == "C" and cuantas.call(u) > hay and sim.paradas(u[Simulacion.UNIDAD_RECNO])[hay * Simulacion.PARADA_CAMPOS + Simulacion.PARADA_HAY] == 0:
						sim.ordenar(Simulacion.ORDEN_QUITAR_PARADA, PackedInt32Array(), PackedInt32Array([u[Simulacion.UNIDAD_RECNO], hay + 1]))
						sim.aplicar()
			if cuantas.call(u) == hasta:
				quienes[clave] = u
	comprobar(quienes.size() > 1, "hay rutas de dos y de tres paradas: %s" % [quienes.keys().map(func(c: Array) -> String: return "%s con %d" % [char(c[0]), c[1]])])
	for tamano: Vector2i in [Vector2i(1920, 1080), Vector2i(1600, 900), Vector2i(1280, 720)]:
		get_window().size = tamano
		for codigo: String in MenuInterfaz.IDIOMAS:
			i.poner_idioma(codigo, false)
			for u: PackedInt32Array in quienes.values():
				var paradas: int = cuantas.call(u)
				await _mostrar("paradas", func() -> void: i.eleccion.elegir("u", [u[Simulacion.UNIDAD_ID]] as Array[int]))
				miradas += 1
				var pide := (corre.get_child(0) as Control).size.y
				var bienes := i.panel.find_child("bienes_g", true, false) as Control
				var barra := corre.get_v_scroll_bar().get_global_rect()
				var aire := INF
				for b in i.panel.find_children("*", "Button", true, false):
					if (b as Control).is_visible_in_tree():
						aire = minf(aire, barra.position.x - (b as Control).get_global_rect().end.x)
				var en := "%s con %d paradas, en %s a %s" % [i.nombre_de(u[Simulacion.UNIDAD_ID]), paradas, codigo, tamano]
				if aire < 5.0:
					mal.append("%s: la barra, a %.1f de los botones" % [en, aire])
				if char(u[Simulacion.UNIDAD_CLASE]) == "C" and pide > corre.size.y:
					mal.append("%s: no entra, le faltan %.0f" % [en, pide - corre.size.y])
				corre.scroll_vertical = 10000
				await _cuadros(2)
				if tamano.y == 720:
					await _entra_y_sale(u[Simulacion.UNIDAD_ID])
				if bienes == null or bienes.get_global_rect().end.y > corre.get_global_rect().end.y + 0.5:
					mal.append("%s: lo que lleva no se ve entero, le faltan %.1f" % [en, bienes.get_global_rect().end.y - corre.get_global_rect().end.y if bienes else INF])
	i.eleccion.vaciar()
	comprobar(miradas > 0 and mal.is_empty(), "las rutas se ven enteras en %d paneles" % miradas + ("" if mal.is_empty() else ". %d no, como:\n      %s" % [mal.size(), "\n      ".join(mal.slice(0, 8))]))


## Un panel, un reporte o las noticias que no entran, bajados hasta el final, siguen ahí cuando se ponen al día.
func _se_queda_donde_estaba(corre: ScrollContainer, poner_al_dia: Callable) -> void:
	if (corre.get_child(0) as Control).size.y <= corre.size.y:
		return
	corre.scroll_vertical = 10000
	var estaba := corre.scroll_vertical
	_bajados[_que_se_mira] = estaba
	for k in 6:
		poner_al_dia.call()
		i.dibujar(PanelInterfaz.CADA)
		await _cuadros(1)
	if corre.scroll_vertical != estaba:
		_se_vuelven.append("%s: de %d a %d" % [_que_se_mira, estaba, corre.scroll_vertical])
	corre.scroll_vertical = 0
	await _cuadros(1)


## Con el panel bajado, pasa por una de sus paradas, donde el panel es más corto, y sale: vuelve a estar donde se lo dejó. Y si se lo corre, queda ahí.
func _entra_y_sale(id: int) -> void:
	var corre := i.panel._corre
	var mirar := func() -> void:
		for k in 4:
			i.dibujar(PanelInterfaz.CADA)
			await _cuadros(1)
	for lugar: int in [corre.scroll_vertical, corre.scroll_vertical / 2]:
		corre.scroll_vertical = lugar
		await mirar.call()
		i.eleccion._de_paso(true, id)
		await mirar.call()
		i.eleccion._de_paso(false, id)
		await mirar.call()
		if corre.scroll_vertical != lugar:
			_se_vuelven.append("%s, al salir de una parada: de %d a %d" % [_que_se_mira, lugar, corre.scroll_vertical])
	corre.scroll_vertical = 10000
	await mirar.call()


func _mostrar(que: String, hacer: Callable) -> void:
	_que_se_mira = " (%s, en %s, con la ventana de %s)" % [que, i.idioma, get_window().size]
	var altos := [i.panel.size.y]
	hacer.call()
	for k in 4:                            # se arma, espera el ancho, mide lo que pide, y se acomoda con ese alto
		i.dibujar(PanelInterfaz.CADA)
		await _cuadros(1)
		altos.append(i.panel.size.y)
	if altos.max() > maxf(altos[0], altos[-1]) + 1.0:
		_estirones.append("%s %s" % [_que_se_mira, altos])
	for hoja: Control in [i.menu, i.panel, i.reportes]:      # si entra en la pantalla, sobra algo abajo: midiendo justo se corta el último borde
		if not hoja.is_visible_in_tree():
			continue
		if hoja == i.menu:                 # de piedra: nada se corre, y cada texto tiene su lugar
			for l: LetraMenu in hoja.find_children("*", "Label", true, false).filter(func(n: Node) -> bool: return n is LetraMenu and n.text != "" and n.is_visible_in_tree()):
				if l.tamano < TemaInterfaz.CHICA or not l.entera():
					_cortados.append("%s: «%s» a %d" % [_que_se_mira, l.text, l.tamano])
			for t: TablaInterfaz in hoja.find_children("*", "TablaInterfaz", true, false).filter(func(n: Node) -> bool: return n.is_visible_in_tree()):
				for texto in t.cortados():
					_de_tablas[texto] = _que_se_mira
			continue
		var corre: ScrollContainer = hoja.get("_corre")
		var falta := (corre.get_child(0) as Control).size.y + 1.0 - corre.size.y
		for t: TablaInterfaz in hoja.find_children("*", "TablaInterfaz", true, false):
			for texto in t.cortados():
				_de_tablas[texto] = _que_se_mira
		for b: Node in hoja.find_children("*", "Button", true, false):
			if b is BotonInterfaz:
				_mirar_ayuda(b)
				_mirar_letra(b)
			if b is BotonInterfaz and b.is_visible_in_tree() and b._con_motivo and not b._porque.visible:
				_sin_motivo["«%s», «%s»" % [b._texto.text.replace("\n", " "), b.motivo]] = _que_se_mira
		if falta > 0.0 and corre.get_global_rect().size.y < get_viewport().get_visible_rect().size.y * 0.55:
			_cortados.append("%s: %s, le faltan %.1f de %.1f" % [_que_se_mira, hoja.get_script().get_global_name(), falta, corre.size.y])


## Al elegir algo sin nada elegido, el panel no se ve hasta que tiene su alto, y eso es enseguida.
func _sin_tira(cosas: Array) -> void:
	var mal := []
	var tardan := 0
	for c: Array in cosas:
		i.eleccion.vaciar()
		for k in 3:
			i.dibujar(PanelInterfaz.CADA)
			await _cuadros(1)
		i.eleccion.elegir(c[0], [c[1]] as Array[int])
		var desde := -1
		for k in 4:
			i.dibujar(PanelInterfaz.CADA)
			await _cuadros(1)
			if not i.panel.visible or i.panel.modulate.a < 1.0:
				continue
			if desde < 0:
				desde = k
			var corre := i.panel._corre
			var entra := i.panel.get_viewport_rect().size.y - i.panel.position.y - PanelInterfaz.ARRIBA - PanelInterfaz.ABAJO
			if corre.size.y < minf((corre.get_child(0) as Control).size.y, entra) - 1.0:
				mal.append("%s, en el cuadro %d: mide %.0f de %.0f" % [i.nombre_de(c[1]), k, corre.size.y, (corre.get_child(0) as Control).size.y])
		tardan = maxi(tardan, desde if desde >= 0 else 99)
	i.eleccion.vaciar()
	comprobar(mal.is_empty() and tardan <= 1, "al elegir algo sin nada elegido, el panel aparece con su alto, a lo sumo %d cuadro después, en %d paneles" % [tardan, cosas.size()] + ("" if mal.is_empty() else ". %d no, como: %s" % [mal.size(), "; ".join(mal.slice(0, 5))]))


## Lo que dice ese botón se lee: ni su letra ni la del motivo son demasiado chicas, ninguna palabra queda partida, y todo entra en su alto.
func _mirar_letra(b: BotonInterfaz) -> void:
	if not b.is_visible_in_tree() or b._texto.text == "":
		return
	_botones_leidos += 1
	var mide := b._texto.get_theme_font_size("font_size")
	var del_motivo := b._porque.get_theme_font_size("font_size")
	var mal := []
	if mide < TemaInterfaz.CHICA:
		mal.append("a %d" % mide)
	if b._con_motivo and del_motivo < BotonInterfaz.letra_motivo:
		mal.append("el motivo a %d" % del_motivo)
	if b._texto.autowrap_mode != TextServer.AUTOWRAP_OFF and not b._entra_entera(b._texto.size.x + 1.0, mide):
		mal.append("con una palabra partida")
	if b._fijo and b._caja.get_combined_minimum_size().y > b.size.y - 2.0:
		mal.append("no entra en su alto")
	if mal:
		var dice := b._texto.text.replace("\n", " / ") + (" (%s)" % b.motivo if b.motivo else "")
		_letras_chicas["%s: «%s» %s" % [i.idioma, dice, ", ".join(mal)]] = _que_se_mira


## El recuadro de ayuda de ese botón entra en la pantalla, y no tapa el botón ni a los que tiene al lado.
func _mirar_ayuda(b: BotonInterfaz) -> void:
	if b.tooltip_text == "" and b._make_custom_tooltip("") != null:      # Godot lo pide aunque no haya nada que decir, y muestra lo que le den
		_tapan["«%s»" % b._texto.text] = "%s: sin explicación, y sale un recuadro vacío" % _que_se_mira
	if not b.is_visible_in_tree() or b.tooltip_text == "" or not get_viewport().get_visible_rect().has_point(b.get_global_rect().get_center()):
		return
	if not _ayudas.has(b.tooltip_text):
		var l := TemaInterfaz.ayuda(b.tooltip_text)
		i._raiz.add_child(l)
		l.size = Vector2(l.custom_minimum_size.x, 0)
		_ayudas[b.tooltip_text] = l.get_combined_minimum_size() + Vector2.ONE * 2.0 * TemaInterfaz.MARGEN
		l.free()
	var suyo := b.get_global_rect()
	var va := Rect2(AyudaInterfaz.lugar(suyo, AyudaInterfaz.panel_de(b), _ayudas[b.tooltip_text], get_viewport().get_visible_rect()), _ayudas[b.tooltip_text])
	var tapa := va.intersects(suyo) or not get_viewport().get_visible_rect().encloses(va)
	for otro: Node in b.get_parent().get_children():
		tapa = tapa or (otro is BotonInterfaz and otro.visible and absf(otro.global_position.y - suyo.position.y) < 1.0 and va.intersects(otro.get_global_rect()))
	if tapa:
		_tapan["«%s»" % b._texto.text] = "%s: %s, y el botón está en %s" % [_que_se_mira, va, suyo]


## Los ocho reportes, y con otro reino: proponerle un tratado, regalarle algo, marcarlo para atacar, y contestar lo que pide un tercero.
func _reportes(valor: Callable) -> void:
	const AMIGO := 5
	const EXIGE := 3
	var cartas := func(reino: int) -> int: return sim.reporte(Simulacion.REPORTE_CARTAS, 0, reino).count("\n+")
	var r := i.reportes
	for k in range(1, 9):
		await apretar("solapa%d" % k if k > 1 else "reporte1", "abrir el reporte %d" % k)
		var hay := 0
		for t in r.find_children("*", "TablaInterfaz", true, false):
			hay += (t as TablaInterfaz).filas.size() if (t as Control).is_visible_in_tree() else 0
		comprobar(r.cual == k and hay >= 3, "reporte de %s: %d renglones" % [sim.texto(ReportesInterfaz.NOMBRES[k]), hay])
		if carpeta:
			await _guardar("reporte%d" % k)

	await apretar("solapa1", "los reinos")
	await clic(_fila("r%d" % AMIGO))
	comprobar(r.reino == AMIGO, "un clic elige a %s" % i.nombre_de_reino(AMIGO))
	await apretar("atacar1", "permitir atacarlo")
	await esperar(func() -> bool: return valor.call("r", AMIGO, Simulacion.ORDEN_ATACABLE) == 1, 20, "se lo puede atacar")
	await apretar("atacar0", "no permitir atacarlo")
	await esperar(func() -> bool: return valor.call("r", AMIGO, Simulacion.ORDEN_ATACABLE) == 0, 20, "ya no se lo puede atacar")
	await apretar("parte_hablar", "diplomacia")
	if carpeta:
		await _guardar("diplomacia")
	var antes: int = cartas.call(AMIGO)
	await apretar("decir2", "proponer un tratado de amistad")
	await esperar(func() -> bool: return cartas.call(AMIGO) > antes, 20, "salió la propuesta")
	await apretar("decir0", "seguir")
	await apretar("decir13", "ofrecer tributo")
	await _cuadros(4)
	var monto := buscar("decir500") as BotonInterfaz
	comprobar(monto != null and monto._texto.text.ends_with("500"), "el monto no termina en punto: «%s»" % (monto._texto.text if monto else ""))
	await apretar("decir500", "de $500")
	await esperar(func() -> bool: return "$500" in sim.reporte(Simulacion.REPORTE_CARTAS, 0, AMIGO), 20, "salió el tributo, con su monto")
	await apretar("parte_cartas", "el registro")
	await _cuadros(4)
	if carpeta:
		await _guardar("cartas")

	var m := filas(sim.mensajes(), Simulacion.MENSAJE_CAMPOS)
	if comprobar(m.size() > 0 and m[0][Simulacion.MENSAJE_REINO] == EXIGE, "%s espera respuesta" % i.nombre_de_reino(EXIGE)):
		antes = cartas.call(EXIGE)
		await apretar("contestar%d_0" % m[0][Simulacion.MENSAJE_RECNO], "rechazar")
		await esperar(func() -> bool: return sim.mensajes().is_empty() and cartas.call(EXIGE) > antes, 20, "contestado, y queda en el registro")

	await apretar("solapa2", "los pueblos")
	await clic(_fila("p5"))
	comprobar(not r.visible and i.eleccion.ids == [i.indice.id_de("p", 5)], "un clic en un pueblo cierra el reporte y lo elige")


## Dónde está esa fila en el reporte abierto.
func _fila(clave: String) -> Vector2:
	for t in i.reportes.find_children("*", "TablaInterfaz", true, false):
		var c := (t as TablaInterfaz).lugar_de(clave)
		if (t as Control).is_visible_in_tree() and c.x >= 0:
			return c
	comprobar(false, "no está la fila " + clave)
	return Vector2.ZERO


## Desde el menú, la que guardó botones(): la misma partida en el mismo lugar, y con la orden que se dio justo antes.
func _cargar(g: Dictionary) -> void:
	i.minimapa.poner_modo(0)
	i.menu.abrir()
	await _cuadros(4)
	await apretar("un_jugador", "un jugador")      # sin ninguna en curso: con los pasos del 2D
	await apretar("cargar", "cargar una partida")
	await apretar("archivo_" + g.ruta, "la que se guardó")
	await apretar("abrir", "cargarla")
	await esperar(func() -> bool: return not i.menu.visible and p.hay_partida, 100, "y se carga")
	comprobar(p.camara.blanco.distance_to(g.mira) < 1.0, "mirando al mismo lugar")
	comprobar(i.minimapa.modo == Minimapa3D.REINOS and i.minimapa.en_el_suelo, "y con el minimapa en el mismo modo")
	comprobar(g.valor.call("e", g.fuerte, Simulacion.ORDEN_DEFENDER) == g.alerta and sim.nombre("c", 0) == g.fecha, "el mismo día, y con lo último que se había ordenado: %s y %s, %d y %d" % [sim.nombre("c", 0), g.fecha, g.valor.call("e", g.fuerte, Simulacion.ORDEN_DEFENDER), g.alerta])


## Con el pueblo elegido: cortar el enlace con un edificio y volver a unirlo, mandar a alguien a trabajar, y mudar gente a otro pueblo.
func _enlaces_y_mudanza(pueblo: int) -> void:
	var unido := func(edificio: int) -> int:
		for f: PackedInt32Array in filas(sim.enlaces("p", pueblo), Simulacion.ENLACE_CAMPOS):
			if f[Simulacion.ENLACE_CLASE] == "e".unicode_at(0) and f[Simulacion.ENLACE_RECNO] == edificio:
				return f[Simulacion.ENLACE_PRENDIDO]
		return -1
	var gente := func(cual: int) -> int:
		var t := sim.pueblos()
		return t[i.indice.fila(i.indice.id_de("p", cual)) + Simulacion.PUEBLO_POBLACION]
	await _cuadros(8)
	var l: Dictionary = {}
	for x in i.enlaces.lista:              # uno propio a la vista, en el que entre alguien más si lo hay
		if x.que == "enlace" and x.get("se_ve", false) and x.se_cambia and x.aca and x.alla and i.indice.es_propio(x.id):
			var hay_lugar := sim.puedo(Simulacion.ORDEN_TRAER_GENTE, PackedInt32Array(), PackedInt32Array([x.recno, pueblo, i.panel.raza])) == 0
			if l.is_empty() or (hay_lugar and not l.lugar):
				l = {"recno": x.recno, "lugar": hay_lugar}
	if not comprobar(not l.is_empty(), "hay un enlace a la vista"):
		return
	await clic(await _nudo("enlace", l.recno))
	await esperar(func() -> bool: return unido.call(l.recno) == 0, 20, "un clic en el nudo corta el enlace con %s" % sim.nombre("e", l.recno))
	await _cuadros(8)
	comprobar(i.eleccion.clase == "p", "y el pueblo sigue elegido")
	if carpeta:
		await _guardar("enlaces")
	await clic(await _nudo("enlace", l.recno))
	await esperar(func() -> bool: return unido.call(l.recno) == 1, 20, "otro clic lo une")
	var en_la_linea := Vector2.ZERO        # y en la línea, donde no haya nada más
	var cual := 0
	for x in i.enlaces.lista:
		for k in 30:
			var c: Vector2 = (x.desde as Vector2).lerp(x.hasta, 0.05 + k * 0.03) if x.que == "enlace" and x.get("se_ve", false) and x.se_cambia and x.aca else Vector2.ZERO
			if cual == 0 and c and get_viewport().get_visible_rect().grow(-60).has_point(c) and c.distance_to(x.nudo) > 40 and i.eleccion.que_hay(c) == 0:
				await mover(c)
				if i.enlaces.sobre == x:
					en_la_linea = c
					cual = x.recno
	if comprobar(cual > 0, "hay un pedazo de línea libre para tocar"):
		await clic(en_la_linea)
		await esperar(func() -> bool: return unido.call(cual) == 0, 20, "un clic en la línea, lejos del nudo, corta el enlace con %s" % sim.nombre("e", cual))
		await clic(en_la_linea)
		await esperar(func() -> bool: return unido.call(cual) == 1, 20, "y otro lo une")
	if l.lugar:
		var antes := sim.trabajadores(l.recno).size()
		await clic(await _nudo("enlace", l.recno), MOUSE_BUTTON_RIGHT)
		await esperar(func() -> bool: return sim.trabajadores(l.recno).size() > antes, 20, "con el derecho va alguien a trabajar")
	var destino: int = i.enlaces.destinos(pueblo)[0] if i.enlaces.destinos(pueblo) else 0
	if not comprobar(destino > 0, "hay a dónde mudar gente"):
		return
	var alla: int = gente.call(destino)
	await clic(await _nudo("mudar", destino))
	await esperar(func() -> bool: return gente.call(destino) > alla, 20, "un clic en el otro pueblo muda a uno")
	alla = gente.call(destino)
	var aca: int = gente.call(pueblo)
	await apretar("mudar", "mudar gente")
	await apretar("mudar%d_10" % destino, "a diez")
	await esperar(func() -> bool: return gente.call(destino) >= alla + 2 and gente.call(pueblo) <= aca - 2, 20, "y desde el panel, a varios más a %s" % sim.nombre("p", destino))


func _nudo(que: String, recno: int, clase := "") -> Vector2:
	for k in 10:                           # la lista se arma de nuevo con el panel: puede faltar un cuadro para saber dónde va
		for x in i.enlaces.lista:
			if x.que == que and x.recno == recno and (clase == "" or x.clase == clase) and x.get("se_ve", false):
				return x.nudo
		await _cuadros(1)
	comprobar(false, "no se ve el nudo de %s %d" % [que, recno])
	return Vector2.ZERO


## Va con el minimapa y elige eso con un clic. Devuelve su recno.
func _tocar(clase: String, recno: int) -> int:
	var id := i.indice.id_de(clase, recno)
	var h := i.indice.huella(id)
	var medio := Vector2(h.position) + Vector2(h.size) / 2.0
	await ir(medio)
	await clic(en_pantalla(medio, i.eleccion.volumen(id).size.y - 0.15))
	comprobar(i.eleccion.ids == [id], "un clic elige: %s" % i.nombre_de(id))
	await _cuadros(4)
	return recno


## Sobre la partida que arma pruebas/eventos/todas.cpp: el rey acaba de morir, y hay de todo.
func de_todo() -> void:
	p.poner_velocidad(Partida3D.SIN_LIMITE)
	p.pasos_por_cuadro = 1                 # y 10 donde hay que esperar
	await _comercio()                      # sin rey, las caravanas siguen
	await _sucesion()
	await _poder()                         # antes de que pasen los meses: tenerlos en el mundo gasta oraciones
	await _traidores()
	await _secretos()
	await _barco()
	await _espia()
	await _posada()
	await _rendirse()


## Sobre la misma partida, y aparte, porque con los días el pueblo se rinde solo y a la fábrica llega gente: lo que cambia de dueño con su panel abierto.
## Y una parada que se vende a mitad de un día.
func cambian_de_dueno() -> void:
	p.poner_velocidad(Partida3D.SIN_LIMITE)
	p.pasos_por_cuadro = 1
	await _donde_hay_espias()
	await _se_rinde()
	await _toma_un_espia()
	await _panel_de_un_barco()
	await _fecha_de_la_noticia()
	await _se_corona()
	await _deja_de_espiar()                # sin rey, el panel de una persona sólo ofrece la corona


## Un espía propio que deja de serlo, con su panel abierto: se van dos botones, y los demás no quedan salteados.
func _deja_de_espiar() -> void:
	var espias := _de_clase("H").filter(func(u: PackedInt32Array) -> bool: return u[Simulacion.UNIDAD_ESPIA] and u[Simulacion.UNIDAD_REINO] == i.indice.jugador and sim.puedo(Simulacion.ORDEN_DEJAR_DE_ESPIAR, PackedInt32Array([u[Simulacion.UNIDAD_RECNO]]), PackedInt32Array()) == 0)
	if not comprobar(espias.size() > 0, "hay un espía propio afuera, sin disfraz"):
		return
	var id: int = espias[0][Simulacion.UNIDAD_ID]
	i.eleccion.elegir("u", [id] as Array[int])
	await _cuadros(12)
	await apretar("%d:" % Simulacion.ORDEN_DEJAR_DE_ESPIAR, "dejar de ser espía")
	await esperar(func() -> bool: return i.indice.esta(id) and i.indice.unidades[i.indice.fila(id) + Simulacion.UNIDAD_ESPIA] == 0, 20, "ya no es espía")
	await _pausa(true)
	await _como_recien_elegido("al que deja de ser espía con su panel abierto")
	await _pausa(false)


## Alguien que está afuera hereda la corona con su panel abierto: cambia de rango, y con eso los botones que lleva.
func _se_corona() -> void:
	var afuera := filas(sim.herederos(), Simulacion.HEREDERO_CAMPOS).filter(func(f: PackedInt32Array) -> bool: return char(f[Simulacion.HEREDERO_CLASE]) == "u" and f[Simulacion.HEREDERO_DONDE] == f[Simulacion.HEREDERO_RECNO])
	if not comprobar(afuera.size() > 0, "no hay rey, y alguien que está afuera puede heredar"):
		return
	var recno: int = afuera[0][Simulacion.HEREDERO_RECNO]
	i.eleccion.elegir("u", [i.indice.id_de("u", recno)] as Array[int])
	await _cuadros(12)
	await apretar("%d:" % Simulacion.ORDEN_CORONAR, "heredar la corona")
	await esperar(func() -> bool: return sim.herederos().is_empty(), 20, "hay rey")
	await _pausa(true)
	if carpeta:
		await _guardar("coronado")
	await _como_recien_elegido("al que se corona con su panel abierto")
	await _pausa(false)


## «(Espía)» sobre los pueblos y edificios con un espía propio, y sobre ningún otro: cuáles son lo compara con el 2D ./sk probar puente (prueba_teclas).
## No pisa el nombre del pueblo ni la barra de vida.
func _donde_hay_espias() -> void:
	await _pausa(true)
	var tienen := {}
	for t: Array in [["p", sim.pueblos(), Simulacion.PUEBLO_CAMPOS, Simulacion.PUEBLO_ID, Simulacion.PUEBLO_ESPIA], ["e", sim.edificios(), Simulacion.EDIFICIO_CAMPOS, Simulacion.EDIFICIO_ID, Simulacion.EDIFICIO_ESPIA]]:
		for f: PackedInt32Array in filas(t[1], t[2]):
			if f[t[4]]:
				tienen[f[t[3]]] = t[0]
	var mal := []
	var clases := {}
	for id: int in tienen:
		var h := i.indice.huella(id)
		await ir(Vector2(h.position) + Vector2(h.size) / 2.0)
		i.eleccion.elegir(tienen[id], [id] as Array[int])      # elegido, un edificio lleva también su barra de vida
		await _cuadros(4)
		var hay: Dictionary = i.marcas.escrito
		if i.marcas._titulos.get_index() < i.marcas._capa.get_index() or i.marcas._titulos.get_index() > i.marcas._encima.get_index():
			mal.append("los nombres de los pueblos no van sobre las marcas")
		if not hay.has([id, "espia"]):
			mal.append("%s no lo dice" % i.nombre_de(id))
			continue
		clases[tienen[id]] = clases.get(tienen[id], 0) + 1
		for que: String in ["nombre", "vida"]:
			if hay.has([id, que]) and (hay[[id, "espia"]] as Rect2).intersects(hay[[id, que]]):
				mal.append("%s: encima de %s" % [i.nombre_de(id), que])
		if not hay.has([id, "nombre" if tienen[id] == "p" else "vida"]):
			mal.append("%s: sin su %s" % [i.nombre_de(id), "nombre" if tienen[id] == "p" else "barra de vida"])
		for otro: Array in hay:
			if otro[1] == "espia" and not tienen.has(otro[0]):
				mal.append("%s lo dice, y no tiene" % i.nombre_de(otro[0]))
		if carpeta:
			await _guardar("espia-" + str(tienen[id]))
	i.eleccion.vaciar()
	comprobar(clases.size() == 2 and mal.is_empty(), "«%s» sobre %d pueblos y %d edificios%s" % [sim.texto("hay_espia"), clases.get("p", 0), clases.get("e", 0), "" if mal.is_empty() else ". Mal: " + "; ".join(mal.slice(0, 6))])
	await _pausa(false)
	p.poner_velocidad(Partida3D.SIN_LIMITE)


## Dónde está cada botón del panel.
func _lugares() -> Dictionary:
	var r := {}
	for b in i.panel.find_children("*", "Button", true, false):
		if b is BotonInterfaz and b.is_visible_in_tree() and b.clave:
			r[b.clave] = b.get_global_rect()
	return r


## Cada «Automático», en el renglón de lo suyo y a la derecha.
func _automaticos_al_lado() -> bool:
	return [["impuesto", Simulacion.ORDEN_COBRAR_IMPUESTO], ["subvencion", Simulacion.ORDEN_SUBVENCIONAR]].all(func(par: Array) -> bool:
		var suyo := buscar("%d:" % par[1])
		var auto := buscar(par[0])
		return suyo != null and auto != null and auto.get_global_rect().position.y == suyo.get_global_rect().position.y and auto.get_global_rect().position.x == suyo.get_global_rect().end.x + TemaInterfaz.ENTRE)


## Lo elegido cambió de dueño con el panel abierto: cada botón está donde va a estar la próxima vez que se lo elija.
func _como_recien_elegido(que: String) -> void:
	await mover(get_viewport().get_visible_rect().size / 2.0)      # con el mouse en el panel, el botón que creció con su motivo no se achica: lo mira _crece_y_vuelve()
	await _cuadros(12)
	var asi := _lugares()
	var clase := i.eleccion.clase
	var ids := i.eleccion.ids.duplicate()
	i.eleccion.vaciar()
	await _cuadros(4)
	i.eleccion.elegir(clase, ids)
	await _cuadros(12)
	var va := _lugares()
	var corridos := va.keys().filter(func(k: String) -> bool: return asi.get(k) != va[k])
	comprobar(va.size() > 2 and corridos.is_empty() and asi.size() == va.size(), "%s, sus %d botones están en su lugar%s" % [que, va.size(), "" if corridos.is_empty() else ", menos " + ", ".join(corridos.map(func(k: String) -> String: return "%s (%s, y va en %s)" % [k, asi.get(k, "no se ve"), va[k]]))])


## Un pueblo independiente se rinde con su panel abierto, a fuerza de subvenciones.
func _se_rinde() -> void:
	var pueblo := 0
	for t: PackedInt32Array in filas(sim.pueblos(), Simulacion.PUEBLO_CAMPOS):
		if t[Simulacion.PUEBLO_REINO] == 0 and sim.puedo(Simulacion.ORDEN_SUBVENCIONAR, PackedInt32Array(), PackedInt32Array([t[Simulacion.PUEBLO_RECNO]])) == 0:
			pueblo = t[Simulacion.PUEBLO_RECNO]
	if not comprobar(pueblo > 0, "hay un pueblo independiente al que se le puede dar dinero"):
		return
	await _tocar("p", pueblo)
	var id := i.indice.id_de("p", pueblo)
	while not i.indice.es_propio(id) and sim.razas(pueblo)[Simulacion.RAZA_LEALTAD] > 0:
		if not await apretar("%d:" % Simulacion.ORDEN_SUBVENCIONAR, "subvención"):
			return
		await _cuadros(8)
	if not await esperar(func() -> bool: return i.indice.es_propio(id), 400, "%s se rinde" % sim.nombre("p", pueblo)) \
			or not await esperar(func() -> bool: return buscar("impuesto") != null, 60, "y su fuerte empieza a contar"):
		return
	await _pausa(true)
	await _cuadros(12)
	if carpeta:
		await _guardar("se-rindio")
	comprobar(_automaticos_al_lado(), "cada «%s» está al lado de lo suyo" % sim.texto("automatico"))
	await _como_recien_elegido("cuando %s se rinde" % sim.nombre("p", pueblo))
	await _pausa(false)
	p.poner_velocidad(Partida3D.SIN_LIMITE)


## Una fábrica ajena en la que todos son espías propios: la toman, con su panel abierto.
func _toma_un_espia() -> void:
	var edificio := 0
	var espia := 0
	for e: PackedInt32Array in filas(sim.espias("", 0), Simulacion.AGENTE_CAMPOS):
		if char(e[Simulacion.AGENTE_CLASE]) == "e" and not i.indice.es_propio(i.indice.id_de("e", e[Simulacion.AGENTE_DONDE])) \
				and sim.puedo(Simulacion.ORDEN_TOMAR_CON_ESPIA, PackedInt32Array(), PackedInt32Array([e[Simulacion.AGENTE_RECNO]])) == 0:
			edificio = e[Simulacion.AGENTE_DONDE]
			espia = e[Simulacion.AGENTE_RECNO]
	if not comprobar(edificio > 0, "hay un edificio que un espía puede tomar"):
		return
	await _tocar("e", edificio)
	await apretar("espias", "sus espías")
	await apretar("espia%d" % espia, "elegirlo a él")
	await apretar("%d:%d," % [Simulacion.ORDEN_TOMAR_CON_ESPIA, espia], "tomarlo")
	await esperar(func() -> bool: return i.indice.es_propio(i.indice.id_de("e", edificio)), 30, "%s pasa a ser del jugador" % sim.nombre("e", edificio))
	await _pausa(true)
	await _cuadros(12)
	if carpeta:
		await _guardar("tomado")
	await _como_recien_elegido("cuando se lo toma")
	await _pausa(false)
	p.poner_velocidad(Partida3D.SIN_LIMITE)


## Con la partida en pausa, el retrato de quien está elegido se mueve igual, y ningún otro: ni en la lista de quien va con él, ni en los informes, ni cuando no hay nadie elegido
func _retratos_vivos() -> void:
	await _pausa(true)
	var vivas := {}                        # video -> una unidad que lo lleva
	var quieta := 0
	for u in filas(sim.unidades(), Simulacion.UNIDAD_CAMPOS):
		if i.indice.esta(u[Simulacion.UNIDAD_ID]):
			var ruta := RetratosInterfaz.vivo(u[Simulacion.UNIDAD_TIPO], Gente.aspecto(u, 0))
			if ruta:
				vivas[ruta] = u[Simulacion.UNIDAD_ID]
			else:
				quieta = u[Simulacion.UNIDAD_ID]
	if not comprobar(vivas.size() > 1, "hay gente de %d retratos distintos" % vivas.size()):
		return
	var andando := func() -> Array: return i.find_children("*", "VideoStreamPlayer", true, false).filter(func(v: Node) -> bool: return v.stream != null and not v.is_queued_for_deletion())
	var mal := []
	for ruta: String in vivas:
		i.eleccion.elegir("u", [vivas[ruta]] as Array[int])
		i.dibujar(PanelInterfaz.CADA)
		if andando.call().any(func(v: RetratoVivo) -> bool: return v.ruta != ruta):
			mal.append("%s: sigue el de antes" % ruta.get_file())
		var limite := Time.get_ticks_msec() + 5000      # por reloj: sin ventana, 400 cuadros pueden ser menos que lo que tarda en asomar
		while Time.get_ticks_msec() < limite and not (andando.call() and andando.call()[0]._donde.asoma == 1.0):
			await _cuadros(1)
		var hay: Array = andando.call()
		if hay.size() != 1 or hay[0].ruta != ruta or not hay[0].is_playing() or hay[0]._donde.vivo == null or hay[0]._donde.asoma < 1.0:
			mal.append("%s: %s" % [ruta.get_file(), hay.map(func(v: RetratoVivo) -> String: return "%s %s %.2f" % [v.ruta.get_file(), v.is_playing(), v._donde.asoma])] + " (está %s, elegidas %s)" % [i.indice.esta(vivas[ruta]), i.eleccion.ids])
			continue
		var iba: float = hay[0].stream_position
		i.panel.ensuciar()                 # se arma de nuevo: tiene que seguir por donde iba
		i.dibujar(PanelInterfaz.CADA)
		limite = Time.get_ticks_msec() + 1000
		await _cuadros(3)
		while Time.get_ticks_msec() < limite and andando.call() == hay and hay[0].stream_position == iba:
			await _cuadros(1)
		if andando.call() != hay or hay[0].stream_position <= iba:
			mal.append("%s: al armar el panel de nuevo volvió a empezar" % ruta.get_file())
	comprobar(mal.is_empty(), "de los %d retratos vivos se mueve sólo el de quien está elegido%s" % [vivas.size(), "" if mal.is_empty() else ": no, como " + "; ".join(mal.slice(0, 8))])
	i.eleccion.elegir("u", Array(vivas.values(), TYPE_INT, "", null))
	i.dibujar(PanelInterfaz.CADA)
	await _cuadros(60)
	comprobar(andando.call().size() <= 1, "con varias elegidas se mueve uno solo")
	if quieta:
		i.eleccion.elegir("u", [quieta] as Array[int])
		i.dibujar(PanelInterfaz.CADA)
		await _cuadros(60)
		comprobar(andando.call().is_empty(), "un arma o un barco, quieto")
	i.eleccion.elegir("u", [vivas.values()[0]] as Array[int])
	i.dibujar(PanelInterfaz.CADA)
	await _cuadros(60)
	i.eleccion.vaciar()
	i.dibujar(PanelInterfaz.CADA)
	await _cuadros(2)
	comprobar(andando.call().is_empty(), "y sin nadie elegido no queda ninguno cargado")
	await _pausa(false)


## Un barco con gente y ruta, con el panel bajado para ver lo que lleva: entra a un puerto, donde su panel es más corto, y al salir sigue bajado.
func _panel_de_un_barco() -> void:
	var barcos := _de_clase("S").filter(func(u: PackedInt32Array) -> bool: return sim.a_bordo("u", u[Simulacion.UNIDAD_RECNO]).size() > 0)
	if not comprobar(barcos.size() > 0, "hay un barco con gente"):
		return
	var barco: int = barcos[0][Simulacion.UNIDAD_RECNO]
	var id: int = barcos[0][Simulacion.UNIDAD_ID]
	await _pausa(true)                     # está al lado del puerto: enseguida entra
	i.eleccion.elegir("u", [id] as Array[int])
	for e: PackedInt32Array in filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS):
		var k := sim.paradas(barco).size() / Simulacion.PARADA_CAMPOS
		if k < 2 and sim.ordenar(Simulacion.ORDEN_PARADA, PackedInt32Array(), PackedInt32Array([barco, k + 1, e[Simulacion.EDIFICIO_RECNO]])) == 0:
			p.orden_dada()
			await _cuadros(4)
	await _cuadros(8)
	await mover(i.panel.get_global_rect().get_center())
	for k in 10:
		await _boton(_raton, MOUSE_BUTTON_WHEEL_DOWN, true)
		await _boton(_raton, MOUSE_BUTTON_WHEEL_DOWN, false)
	var corre := i.panel._corre
	var bajado := corre.scroll_vertical
	if carpeta:
		await _guardar("barco-bajado")
	await _pausa(false)
	p.poner_velocidad(Partida3D.SIN_LIMITE)
	var arriba := [0]                      # cuántos cuadros estuvo adentro, con el panel arriba porque no hay más que mostrar
	await esperar(func() -> bool:
		arriba[0] += int(not i.eleccion.adentro.is_empty() and corre.scroll_vertical < bajado)
		return arriba[0] > 0 and i.eleccion.ids == [id], 3000, "el barco entra a un puerto y sale")
	await _cuadros(12)
	comprobar(bajado > 30 and i.eleccion.ids == [id] and corre.scroll_vertical == bajado, "y su panel sigue bajado (quedó en %d, y estaba en %d)" % [corre.scroll_vertical, bajado])
	if carpeta:
		await _guardar("barco-sale")


## Se vende una parada en pausa, a mitad de un día: la noticia es de ese día, y lo sigue siendo a la mañana siguiente.
func _fecha_de_la_noticia() -> void:
	var mercado := 0
	for u: PackedInt32Array in _de_clase("C"):
		var paran := filas(sim.paradas(u[Simulacion.UNIDAD_RECNO]), Simulacion.PARADA_CAMPOS).map(func(f: PackedInt32Array) -> int: return f[Simulacion.PARADA_EDIFICIO])
		for e: int in paran:
			if paran.size() == 2 and i.indice.es_propio(i.indice.id_de("e", e)) and sim.puedo(Simulacion.ORDEN_VENDER, PackedInt32Array(), PackedInt32Array([e])) == 0:
				mercado = e
	if not comprobar(mercado > 0, "hay una parada propia que se puede vender"):
		return
	for k in 100:
		if sim.estado().cuadro_dia == 7:
			break
		await get_tree().process_frame
	p.poner_velocidad(0)
	await _cuadros(40)                     # las rutas se miran una vez por segundo
	await _tocar("e", mercado)
	await apretar("%d:" % Simulacion.ORDEN_VENDER, "venderlo")
	await apretar("si", "que sí")
	await _cuadros(40)
	var hoy := sim.nombre("c", 0)
	var de_rutas := func() -> Array:
		return i.avisos.find_children("*", "NoticiaInterfaz", true, false).filter(func(n: NoticiaInterfaz) -> bool:
			return i.rutas.avisos.any(func(a: Dictionary) -> bool: return i.rutas.dice(a) == n._dice.text)).map(func(n: NoticiaInterfaz) -> String: return n._fecha.text)
	if not comprobar(sim.estado().cuadro_dia == 7 and de_rutas.call().size() > 0, "a mitad del %s, alguna caravana se queda sin ruta, y hay una noticia" % hoy):
		return
	if carpeta:
		await _guardar("noticia")
	# en otro idioma, como las demás; y si la caravana ya no está, también
	var idioma := i.idioma
	var dicen := func() -> Array:
		i.avisos.ensuciar()
		i.avisos.mirar(0.0)
		return i.avisos.find_children("*", "NoticiaInterfaz", true, false).filter(func(n: NoticiaInterfaz) -> bool: return n._dice.text.contains(sim.texto("sin_ruta").get_slice("%s", 1))).map(func(n: NoticiaInterfaz) -> String: return n._dice.text)
	var cual := filas(sim.unidades(), Simulacion.UNIDAD_CAMPOS).filter(func(u: PackedInt32Array) -> bool: return u[Simulacion.UNIDAD_ID] == i.rutas.avisos[-1].id)[0] as PackedInt32Array
	var habia: Array = dicen.call()
	comprobar(habia.any(func(t: String) -> bool: return t.begins_with(sim.nombre("u", cual[Simulacion.UNIDAD_RECNO]) + " ")), "la nombra como el juego: %s" % sim.nombre("u", cual[Simulacion.UNIDAD_RECNO]))
	for vez in 2:
		for codigo: String in ["de", "ru", idioma]:
			i.poner_idioma(codigo, false)
			var ahora: Array = dicen.call()
			var nombre := "%s %d" % [sim.nombre("t", cual[Simulacion.UNIDAD_TIPO]), cual[Simulacion.UNIDAD_NOMBRE]]
			comprobar(ahora.size() == habia.size() and ahora.any(func(t: String) -> bool: return t.begins_with(nombre)), "en %s%s: «%s»" % [codigo, "" if vez == 0 else ", y aunque la hayan licenciado", ahora[-1] if ahora else "ninguna"])
		if vez == 0:
			sim.ordenar(Simulacion.ORDEN_DESBANDAR, PackedInt32Array([cual[Simulacion.UNIDAD_RECNO]]), PackedInt32Array())
			p.orden_dada()
			await _cuadros(20)
			comprobar(i.indice.id_de("u", cual[Simulacion.UNIDAD_RECNO]) == 0, "la caravana ya no está")
	var fechas := {}
	p.poner_velocidad(Partida3D.SIN_LIMITE)
	for k in 25:
		await get_tree().process_frame
		i.avisos.ensuciar()
		i.avisos.mirar(0.0)
		for f: String in de_rutas.call():
			fechas[f] = true
	p.poner_velocidad(0)
	comprobar(fechas.keys() == [hoy] and sim.nombre("c", 0) != hoy, "y el %s, la noticia sigue siendo del %s (dijo: %s)" % [sim.nombre("c", 0), hoy, ", ".join(fechas.keys())])


## Los propios de esa clase ("C" caravana, "S" barco, "G" dios...), de la foto.
func _de_clase(clase: String) -> Array:
	return filas(sim.unidades(), Simulacion.UNIDAD_CAMPOS).filter(func(u: PackedInt32Array) -> bool:
		return u[Simulacion.UNIDAD_PROPIA] == 1 and char(u[Simulacion.UNIDAD_CLASE]) == clase)


func _elegir_unidad(recno: int) -> int:
	var id := i.indice.id_de("u", recno)
	await ir(casillero(i.indice.unidades.slice(i.indice.fila(id), i.indice.fila(id) + Simulacion.UNIDAD_CAMPOS)))
	await clic(de_unidad(id))
	comprobar(i.eleccion.ids == [id], "un clic elige: %s" % i.nombre_de(id))
	await _cuadros(8)
	return id


## Una caravana sin ruta: una parada en un mercado, otra en una mina o una fábrica, qué cargar, y que vaya.
func _comercio() -> void:
	var libres := _de_clase("C").filter(func(u: PackedInt32Array) -> bool: return sim.paradas(u[Simulacion.UNIDAD_RECNO]).is_empty())
	if not comprobar(libres.size() > 0, "hay una caravana sin ruta"):
		return
	var u: PackedInt32Array = libres[0]
	var recno := u[Simulacion.UNIDAD_RECNO]
	var cerca := func(tipos: Array) -> int:
		var mejor := 0
		var lejos := INF
		for e: PackedInt32Array in filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS):
			var d := Vector2(e[Simulacion.EDIFICIO_X1], e[Simulacion.EDIFICIO_Y1]).distance_to(casillero(u))
			if e[Simulacion.EDIFICIO_TIPO] in tipos and d < lejos and sim.puedo(Simulacion.ORDEN_PARADA, PackedInt32Array(), PackedInt32Array([recno, 1, e[Simulacion.EDIFICIO_RECNO]])) == 0:
				mejor = e[Simulacion.EDIFICIO_RECNO]
				lejos = d
		return mejor
	var van := [cerca.call([FABRICA, MINA]), cerca.call([MERCADO])]
	if not comprobar(van[0] and van[1], "hay a dónde mandarla"):
		return
	var id := await _elegir_unidad(recno)
	await _pausa(true)
	await clic(await _al_edificio(van[1]), MOUSE_BUTTON_RIGHT)
	await esperar(func() -> bool: return sim.paradas(recno).size() == Simulacion.PARADA_CAMPOS and sim.paradas(recno)[Simulacion.PARADA_EDIFICIO] == van[1], 20, "el clic derecho en un mercado lo suma a la ruta")
	comprobar(sim.texto("parada1") in " ".join(_textos(i.avisos)), "y lo dice")
	if carpeta:
		await _guardar("comerciar")
	await _cuadros(8)
	await clic(await _al_edificio(van[1]), MOUSE_BUTTON_RIGHT)
	await _cuadros(8)
	comprobar(sim.paradas(recno).size() == Simulacion.PARADA_CAMPOS, "y otra vez en el mismo no lo repite")
	await apretar("%d:%d,1," % [Simulacion.ORDEN_QUITAR_PARADA, recno], "quitar la parada 1")
	await esperar(func() -> bool: return sim.paradas(recno).is_empty(), 20, "se quita")
	await _pausa(false)
	for k in 2:
		await apretar("%d:%d,%d," % [Simulacion.ORDEN_PARADA, recno, k + 1], "fijar la parada %d" % (k + 1))
		if k == 0:                         # un fuerte no es una parada: lo dice, y sigue esperando
			await clic(await _al_edificio(fuertes()[0][Simulacion.EDIFICIO_RECNO]))
			comprobar(i.obra.activa and sim.paradas(recno).is_empty() and sim.texto("donde_parada") in " ".join(_textos(i.avisos)), "en un fuerte no para, y dice dónde sí")
		await clic(await _al_edificio(van[k]))
		await esperar(func() -> bool: return sim.paradas(recno).size() == (k + 1) * Simulacion.PARADA_CAMPOS, 20, "la parada %d es %s" % [k + 1, sim.nombre("e", van[k])])
		await _cuadros(8)
	var bienes := func(cual: int) -> int: return sim.paradas(recno)[(cual - 1) * Simulacion.PARADA_CAMPOS + Simulacion.PARADA_BIENES]
	await apretar("%d:%d,2,7," % [Simulacion.ORDEN_CARGAR_EN_PARADA, recno], "que en el mercado no cargue nada")
	await esperar(func() -> bool: return bienes.call(2) == 1 << 7, 20, "ahí no carga nada")
	if carpeta:
		await _guardar("ruta")
	var pasa := {}                         # por dónde va, y qué lleva
	p.pasos_por_cuadro = 10
	await esperar(func() -> bool:
		var l := sim.paradas(recno)
		for k in range(0, l.size(), Simulacion.PARADA_CAMPOS):
			if l[k + Simulacion.PARADA_PROXIMA]:
				pasa[l[k + Simulacion.PARADA_EDIFICIO]] = true
		for d: PackedInt32Array in filas(sim.datos("u", recno), Simulacion.DATO_CAMPOS):
			if d[Simulacion.DATO_CUAL] == Simulacion.ROTULO_CARGA and d[Simulacion.DATO_VALOR] > 0:
				pasa.carga = true
		if i.indice.id_de("u", recno):
			comprobar_una("al salir sigue elegida", not pasa.has("adentro") or i.eleccion.ids == [id])
		else:                              # adentro de una parada: el 2D la deja elegida
			pasa.adentro = true
			comprobar_una("mientras está adentro, su panel sigue", i.panel.visible and sim.nombre("u", recno) in _textos(i.panel))
			if filas(sim.datos("u", recno), Simulacion.DATO_CAMPOS).any(func(d: PackedInt32Array) -> bool: return d[Simulacion.DATO_VALOR] > 0):
				pasa.se_ve_la_carga = i.panel.find_child("bienes_g", true, false) != null or pasa.get("se_ve_la_carga", false)
		return pasa.has("carga") and pasa.has("adentro") and pasa.has(van[0]) and pasa.has(van[1]) and pasa.get("se_ve_la_carga", false) and i.indice.id_de("u", recno) != 0, 3000, "va de una a la otra, cargada")
	await _cuadros(4)
	comprobar(i.panel.visible and buscar("%d:%d,1," % [Simulacion.ORDEN_PARADA, recno]) != null, "y se le puede cambiar la ruta sin volver a buscarla")
	p.pasos_por_cuadro = 1

	# una tercera parada, en un mercado que no tiene nada: el juego la deja en "nada", y el panel dice por qué
	var vacio := 0
	for e: PackedInt32Array in filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS):
		if e[Simulacion.EDIFICIO_PROPIO] and e[Simulacion.EDIFICIO_TIPO] == MERCADO and not filas(sim.datos("e", e[Simulacion.EDIFICIO_RECNO]), Simulacion.DATO_CAMPOS).any(
				func(d: PackedInt32Array) -> bool: return d[Simulacion.DATO_CUAL] == Simulacion.ROTULO_BIEN):
			vacio = e[Simulacion.EDIFICIO_RECNO]
	if not comprobar(vacio > 0, "hay un mercado vacío"):
		return
	for k in 20:                           # en pausa y afuera: mientras se aprieta el botón sigue andando, y puede entrar en la que sigue
		await esperar(func() -> bool: return i.indice.id_de("u", recno) != 0, 1000, "está afuera")
		await _pausa(true)
		await _cuadros(4)
		if i.indice.id_de("u", recno) != 0:
			break
		await _pausa(false)
	await _elegir_unidad(recno)
	await apretar("%d:%d,3," % [Simulacion.ORDEN_PARADA, recno], "fijar la parada 3")
	await clic(await _al_edificio(vacio))
	await _cuadros(8)
	comprobar(sim.paradas(recno).size() == 3 * Simulacion.PARADA_CAMPOS and bienes.call(3) == 1 << 7 and sim.texto("nada_que_cargar") in _textos(i.panel),
			"en %s no hay nada que cargar, y lo dice" % sim.nombre("e", vacio))
	if carpeta:
		await _guardar("vacia")
	i.callar()                             # si se vacía mientras se la mira, además un cartel: una vez sola
	i.panel.cargaba["%d_3_%d" % [recno, vacio]] = 1
	var veces := 0
	for k in 3:
		i.panel.ensuciar()
		await _cuadros(8)
		veces += int(sim.texto("nada_que_cargar") in " ".join(_textos(i.avisos)))
		i.callar()
	comprobar(veces == 1, "y si se acaba de vaciar, un cartel, una sola vez")
	await _vender_paradas(recno, id)
	await _pausa(false)
	p.poner_velocidad(Partida3D.SIN_LIMITE)


## En pausa, vender las paradas: la caravana dice que ese edificio ya no está y, cuando queda una sola, un aviso que lleva a ella.
func _vender_paradas(recno: int, id: int) -> void:
	var quedan := func() -> Array: return filas(sim.paradas(recno), Simulacion.PARADA_CAMPOS).map(func(f: PackedInt32Array) -> int: return f[Simulacion.PARADA_EDIFICIO]).filter(func(e: int) -> bool: return e > 0)
	var se_dice := func() -> bool: return i.rutas.avisos.any(func(a: Dictionary) -> bool: return a.id == id)
	await _cuadros(40)                     # las rutas se miran una vez por segundo
	for e: int in quedan.call():
		if quedan.call().size() < 2:
			break
		if not i.indice.es_propio(i.indice.id_de("e", e)):
			continue
		var habia: int = quedan.call().size()
		await _tocar("e", e)
		await apretar("%d:" % Simulacion.ORDEN_VENDER, "vender una parada")
		await apretar("si", "que sí")
		await _cuadros(40)
		await _elegir_unidad(recno)
		comprobar(quedan.call().size() == habia - 1 and sim.nombre("v", Simulacion.MOTIVO_NO_ESTA) in _textos(i.panel), "en pausa, su panel dice que ese edificio ya no está")
		comprobar(se_dice.call() == (habia == 2), "con %d paradas, %s" % [habia - 1, "un aviso de que se quedó sin ruta" if habia == 2 else "todavía no avisa"])
		if carpeta:
			await _guardar("parada-vendida-%d" % habia)
	if not comprobar(se_dice.call(), "se quedó sin ruta"):
		return
	i.eleccion.vaciar()
	await ir(Vector2(190, 190))
	var dice := i.rutas.dice(i.rutas.avisos.filter(func(a: Dictionary) -> bool: return a.id == id)[0])      # otras pueden parar en el mismo mercado
	var avisa := i.avisos.find_children("*", "NoticiaInterfaz", true, false).filter(func(n: NoticiaInterfaz) -> bool: return dice in _textos(n))
	if comprobar(avisa.size() == 1, "está entre las noticias: «%s»" % dice):
		await clic((avisa[0] as Control).get_global_rect().get_center())
		comprobar(i.eleccion.ids == [id] and (casillero(i.indice.unidades.slice(i.indice.fila(id), i.indice.fila(id) + Simulacion.UNIDAD_CAMPOS)) - Vector2.ONE * Mapa3D.MITAD).distance_to(p.camara.blanco) < 12.0,
				"y tocarlo lleva a la caravana, y la elige")


func _al_edificio(recno: int) -> Vector2:
	var id := i.indice.id_de("e", recno)
	var h := i.indice.huella(id)
	var medio := Vector2(h.position) + Vector2(h.size) / 2.0
	await ir(medio)
	return en_pantalla(medio, i.eleccion.volumen(id).size.y - 0.15)


## Un barco con gente, en la costa: bajan, vuelven a subir, y en alta mar no se puede.
func _barco() -> void:
	var a_bordo := func(cual: int) -> int: return sim.a_bordo("u", cual).size() / Simulacion.ABORDO_CAMPOS
	var barcos := _de_clase("S").filter(func(u: PackedInt32Array) -> bool:
		return a_bordo.call(u[Simulacion.UNIDAD_RECNO]) > 1 and sim.puedo(Simulacion.ORDEN_DESEMBARCAR, PackedInt32Array(), PackedInt32Array([u[Simulacion.UNIDAD_RECNO]])) == 0)
	if not comprobar(barcos.size() > 0, "hay un barco con gente en la costa"):
		return
	var barco: int = barcos[0][Simulacion.UNIDAD_RECNO]
	var eran: int = a_bordo.call(barco)
	var id := await _elegir_unidad(barco)
	if carpeta:
		await _guardar("barco")
	await apretar("%d:" % Simulacion.ORDEN_DESEMBARCAR, "desembarcar")
	await esperar(func() -> bool: return a_bordo.call(barco) == 0 and i.eleccion.ids.size() == eran and i.eleccion.ids[0] != id, 30, "bajan los %d, y quedan elegidos" % eran)
	var bajaron := i.eleccion.recnos()
	comprobar(Array(bajaron).all(func(r: int) -> bool: return sim.nombre("u", r) != "" and i.indice.id_de("u", r) != 0), "y están en tierra")
	var donde := de_unidad(id)             # los que bajaron pueden estar parados delante
	for k in 48:
		if i.eleccion.que_hay(donde) != id:
			donde = de_unidad(id) + Vector2.from_angle(k * 0.8) * (4 + k)
	await clic(donde, MOUSE_BUTTON_RIGHT)
	await esperar(func() -> bool: return a_bordo.call(barco) == eran, 400, "con el clic derecho en el barco suben todos")
	await _elegir_unidad(barco)
	var suelo := sim.capa(Simulacion.CAPA_SUELO)
	var c := casillero(i.indice.unidades.slice(i.indice.fila(id), i.indice.fila(id) + Simulacion.UNIDAD_CAMPOS))
	var lugares := []                      # agua con agua alrededor, de la más cercana a la más lejana
	for y in range(-8, 9):
		for x in range(-8, 9):
			var m := c + Vector2(x, y)
			if Vector2(x, y).length() > 3.0 and Rect2(4, 4, Mapa3D.LADO - 8, Mapa3D.LADO - 8).has_point(m):
				var agua := true
				for k in [Vector2(-3, -3), Vector2(3, -3), Vector2(0, 0), Vector2(-3, 3), Vector2(3, 3), Vector2(3, 0), Vector2(-3, 0), Vector2(0, 3), Vector2(0, -3)]:
					var q := Vector2i(m + k)
					agua = agua and suelo[q.y * Mapa3D.LADO + q.x] & 7 == 1
				if agua:
					lugares.append(m)
	lugares.sort_custom(func(a: Vector2, b: Vector2) -> bool: return a.distance_to(c) < b.distance_to(c))
	var mar := Vector2.ZERO
	for m: Vector2 in lugares:             # sin nada encima, ni en el mapa ni en la pantalla
		await mover(en_pantalla(m))
		if get_viewport().get_visible_rect().has_point(en_pantalla(m)) and not i.raton_sobre_la_interfaz() and i.eleccion.sobre == 0 and i.eleccion.orden == Simulacion.ORDEN_MOVER:
			mar = m
			break
	if not comprobar(mar != Vector2.ZERO, "hay mar abierto cerca"):
		return
	await clic(en_pantalla(mar), MOUSE_BUTTON_RIGHT)
	p.pasos_por_cuadro = 10
	await esperar(func() -> bool: return casillero(i.indice.unidades.slice(i.indice.fila(id), i.indice.fila(id) + Simulacion.UNIDAD_CAMPOS)).distance_to(mar) < 2.5, 400, "y zarpa")
	p.pasos_por_cuadro = 1
	await _cuadros(20)
	var b := buscar("%d:" % Simulacion.ORDEN_DESEMBARCAR)
	comprobar(b and (b as Button).disabled and b.motivo == sim.texto("a_la_costa"), "en alta mar no se baja nadie, y dice por qué")

	# de paso por un puerto, tampoco se vacía su panel
	var puertos := filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS).filter(func(e: PackedInt32Array) -> bool:
		return sim.puedo(Simulacion.ORDEN_PARADA, PackedInt32Array(), PackedInt32Array([barco, 1, e[Simulacion.EDIFICIO_RECNO]])) == 0)
	puertos.sort_custom(func(x: PackedInt32Array, y: PackedInt32Array) -> bool:
		return c.distance_to(Vector2(x[Simulacion.EDIFICIO_X1], x[Simulacion.EDIFICIO_Y1])) < c.distance_to(Vector2(y[Simulacion.EDIFICIO_X1], y[Simulacion.EDIFICIO_Y1])))
	if not comprobar(puertos.size() > 1, "hay dos puertos"):
		return
	for k in 2:
		await apretar("%d:%d,%d," % [Simulacion.ORDEN_PARADA, barco, k + 1], "fijar la parada %d" % (k + 1))
		await clic(await _al_edificio(puertos[k][Simulacion.EDIFICIO_RECNO]))
		await _cuadros(8)
	var sin_nada := 0                      # lo que hay en un puerto es lo de sus vecinos: otra cuenta que la de las caravanas
	for f: PackedInt32Array in filas(sim.paradas(barco), Simulacion.PARADA_CAMPOS):
		sin_nada += int(f[Simulacion.PARADA_HAY] == 0)
	comprobar(Array(_textos(i.panel)).count(sim.texto("nada_que_cargar")) == sin_nada, "de sus dos puertos, %d sin nada que cargar, y lo dice en cada uno" % sin_nada)
	p.pasos_por_cuadro = 10
	var entro := {}
	await esperar(func() -> bool:
		if sim.de_paso(barco):
			entro.si = true
			comprobar_una("adentro del puerto, el panel del barco sigue", i.panel.visible and sim.nombre("u", barco) in _textos(i.panel))
		return entro.has("si") and i.indice.id_de("u", barco) != 0, 2500, "el barco entra a un puerto y sale")
	comprobar(i.eleccion.ids == [id], "y sigue elegido")
	p.pasos_por_cuadro = 1


## El dios vikingo hace llover. A otro no le alcanzan las oraciones. Y de uno con alcance, se ve a quiénes toca.
func _poder() -> void:
	var dioses := _de_clase("G")
	var puede := func(u: PackedInt32Array, lugar: Vector2i) -> int:
		return sim.puedo(Simulacion.ORDEN_PODER_DIVINO, PackedInt32Array(), PackedInt32Array([u[Simulacion.UNIDAD_RECNO], 1, lugar.x, lugar.y]))
	var hizo := {}
	for u: PackedInt32Array in dioses:
		var recno := u[Simulacion.UNIDAD_RECNO]
		var aca := Vector2i(casillero(u))
		var vikingo := u[Simulacion.UNIDAD_DIOS] == VIKINGO
		if puede.call(u, aca) == 0 and not hizo.has(vikingo):
			hizo[vikingo] = true
			await _elegir_unidad(recno)
			await apretar("%d:%d,1," % [Simulacion.ORDEN_PODER_DIVINO, recno], "usar su poder")
			await mover(en_pantalla(Vector2(aca) + Vector2(2.5, 2.5)))
			comprobar(i.obra.activa and i.obra.entra and sim.texto("donde_poder_ir" if vikingo else "donde_poder") in " ".join(_textos(i.avisos)), "pide el lugar, y dice qué va a pasar")
			if carpeta and not vikingo:
				await _guardar("poder")
			var tenia := i.indice.unidades[i.indice.fila(i.indice.id_de("u", recno)) + Simulacion.UNIDAD_VIDA]
			await clic(en_pantalla(Vector2(aca) + Vector2(2.5, 2.5)))
			await esperar(func() -> bool: return i.indice.unidades[i.indice.fila(i.indice.id_de("u", recno)) + Simulacion.UNIDAD_VIDA] <= tenia - 90, 300, "%s lo usa, y le cuesta oraciones" % sim.nombre("u", recno))
			if not vikingo:
				var va := p.entidades.poderes
				comprobar(va.size() == 1 and (va[0][0] as Vector2).distance_to(Vector2(aca) + Vector2(2.5, 2.5) - Vector2.ONE * Mapa3D.MITAD) < 1.5, "se ve una onda donde lo usó")
				await _cuadros(12)
				if carpeta:
					await _guardar("onda")
			if vikingo:
				await esperar(func() -> bool: return sim.estado().lluvia > 0, 300, "y llueve")
				await _cuadros(20)
				comprobar(i.lluvia.visible and i.lluvia.fuerza > 2.0, "y se ve")
				if carpeta:
					await _guardar("lluvia")
	comprobar(hizo.has(true) and hizo.has(false), "probado el del vikingo y uno con alcance")


## Un espía suelto se pone el color de otro reino, entra a uno de sus pueblos, cambia de tarea y vuelve a salir.
func _espia(vez_de := 1) -> void:
	var elegido := {}
	for vez in 60:                         # en pausa: andando, el clic le erra, y mientras tanto puede llegar un enemigo, y con uno cerca no se disfraza
		await _pausa(true)
		for e: PackedInt32Array in filas(sim.espias("", 0), Simulacion.AGENTE_CAMPOS):
			if char(e[Simulacion.AGENTE_CLASE]) != "u" or not i.indice.id_de("u", e[Simulacion.AGENTE_DONDE]):
				continue
			var f := i.indice.fila(i.indice.id_de("u", e[Simulacion.AGENTE_DONDE]))
			var aca := casillero(i.indice.unidades.slice(f, f + Simulacion.UNIDAD_CAMPOS))
			for t: PackedInt32Array in filas(sim.pueblos(), Simulacion.PUEBLO_CAMPOS):
				var reino := t[Simulacion.PUEBLO_REINO]
				var d := aca.distance_to(pueblo_en(t))
				if reino and not t[Simulacion.PUEBLO_PROPIO] and t[Simulacion.PUEBLO_POBLACION] < 50 and d < elegido.get("d", INF) and reino != e[Simulacion.AGENTE_DISFRAZ] \
						and sim.puedo(Simulacion.ORDEN_ENTRAR_A_PUEBLO, PackedInt32Array([e[Simulacion.AGENTE_DONDE]]), PackedInt32Array([t[Simulacion.PUEBLO_RECNO]])) != Simulacion.MOTIVO_NO_LLEGA \
						and sim.puedo(Simulacion.ORDEN_DISFRAZAR, PackedInt32Array([e[Simulacion.AGENTE_DONDE]]), PackedInt32Array([reino])) == 0:
					elegido = {"d": d, "espia": e[Simulacion.AGENTE_RECNO], "unidad": e[Simulacion.AGENTE_DONDE], "pueblo": t[Simulacion.PUEBLO_RECNO], "reino": reino}
		if not elegido.is_empty():
			break
		await _pausa(false)
		await _cuadros(10)
	if not comprobar(not elegido.is_empty(), "hay un espía suelto que se puede disfrazar"):
		return
	var id := await _elegir_unidad(elegido.unidad)
	for e: PackedInt32Array in filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS):      # uno de otro reino, y con otro color encima
		var c := Vector2i(e[Simulacion.EDIFICIO_X1], e[Simulacion.EDIFICIO_Y1])
		if e[Simulacion.EDIFICIO_REINO] and not e[Simulacion.EDIFICIO_PROPIO] and e[Simulacion.EDIFICIO_REINO] != i.indice.reino_de(id) \
				and sim.que_haria(PackedInt32Array([elegido.unidad]), c.x, c.y, "e", e[Simulacion.EDIFICIO_RECNO]) == Simulacion.ORDEN_MOVER:
			await clic(await _al_edificio(e[Simulacion.EDIFICIO_RECNO]), MOUSE_BUTTON_RIGHT)
			comprobar(sim.texto("espia_color") in " ".join(_textos(i.avisos)), "con otro color no entra a %s, y dice por qué" % sim.nombre("e", e[Simulacion.EDIFICIO_RECNO]))
			break
	await _elegir_unidad(elegido.unidad)
	await apretar("%d:%d," % [Simulacion.ORDEN_DISFRAZAR, elegido.reino], "disfrazarse")
	await esperar(func() -> bool: return i.indice.reino_de(id) == elegido.reino, 20, "se ve del color de %s, y sigue obedeciendo" % i.nombre_de_reino(elegido.reino))
	await _pausa(false)
	p.poner_velocidad(Partida3D.SIN_LIMITE)
	var t := i.indice.id_de("p", elegido.pueblo)
	var medio := Vector2(i.indice.huella(t).position) + Vector2(i.indice.huella(t).size) / 2.0
	var adentro := func() -> PackedInt32Array:
		for e: PackedInt32Array in filas(sim.espias("p", elegido.pueblo), Simulacion.AGENTE_CAMPOS):
			if e[Simulacion.AGENTE_RECNO] == elegido.espia:
				return e
		return PackedInt32Array()
	await ir(medio)
	await clic(en_pantalla(medio, 0.2), MOUSE_BUTTON_RIGHT)
	p.pasos_por_cuadro = 10
	var vive := func() -> bool: return filas(sim.espias("", 0), Simulacion.AGENTE_CAMPOS).any(func(e: PackedInt32Array) -> bool: return e[Simulacion.AGENTE_RECNO] == elegido.espia)
	await esperar(func() -> bool: return adentro.call().size() > 0 or not vive.call(), 4000, "llega a %s" % sim.nombre("p", elegido.pueblo))
	if adentro.call().is_empty() and not vive.call() and vez_de < 3:      # lo mataron por el camino, que depende de los días que pasaron: con otro
		p.pasos_por_cuadro = 1
		await _espia(vez_de + 1)
		return
	comprobar(adentro.call().size() > 0, "y entra")
	p.poner_velocidad(0)                   # en el acto, sin ir hasta el botón: en unos días el pueblo se lo puede llevar de soldado
	p.pasos_por_cuadro = 1
	if adentro.call().is_empty():
		p.poner_velocidad(Partida3D.SIN_LIMITE)
		return
	await _tocar("p", elegido.pueblo)
	await apretar("espias", "sus espías")
	await apretar("espia%d" % elegido.espia, "elegirlo a él")
	var hacia: int = adentro.call()[Simulacion.AGENTE_MISION]
	await apretar("%d:%d," % [Simulacion.ORDEN_CAMBIAR_MISION, elegido.espia], "cambiarle la tarea")
	await esperar(func() -> bool: return adentro.call()[Simulacion.AGENTE_MISION] != hacia, 20, "ahora: %s" % sim.nombre("q", elegido.espia))
	await apretar("secreto%d_%d" % [elegido.espia, Simulacion.REPORTE_PUEBLOS], "robar un reporte")
	await apretar("%d:%d," % [Simulacion.ORDEN_SACAR_ESPIA, elegido.espia], "sacarlo, con el informe abierto")
	await esperar(func() -> bool: return adentro.call().is_empty() and i.eleccion.clase == "u" and i.indice.unidades[i.indice.fila(i.eleccion.ids[0]) + Simulacion.UNIDAD_ESPIA] == 1, 20, "sale, y queda elegido")
	await _pausa(false)
	p.poner_velocidad(Partida3D.SIN_LIMITE)
	await esperar(func() -> bool: return sim.mirando() == 0 and not i.reportes.visible, 20, "el informe se cierra")
	await esperar(func() -> bool: return not vive.call(), 30, "y como en el 2D, salir no lo salva: lo habían descubierto")


## Un espía soborna a otro, y después intenta matar al jefe. Cada vez el panel dice cómo salió, y tiene que ser lo que pasó en la simulación;
## y con más de uno adentro, se distinguen por el nombre y los botones son del elegido.
func _traidores() -> void:
	var adentro := func(edificio: int) -> Array: return filas(sim.espias("e", edificio), Simulacion.AGENTE_CAMPOS).map(func(e: PackedInt32Array) -> int: return e[Simulacion.AGENTE_RECNO])
	var edificio := 0
	var espia := 0
	var blanco := 0
	for e: PackedInt32Array in filas(sim.espias("", 0), Simulacion.AGENTE_CAMPOS):
		if char(e[Simulacion.AGENTE_CLASE]) != "e" or edificio or sim.puedo(Simulacion.ORDEN_ASESINAR, PackedInt32Array(), PackedInt32Array([e[Simulacion.AGENTE_RECNO]])):
			continue
		for w: PackedInt32Array in filas(sim.trabajadores(e[Simulacion.AGENTE_DONDE]), Simulacion.TRABAJADOR_CAMPOS):
			if w[Simulacion.TRABAJADOR_CUAL] and not edificio and sim.puedo(Simulacion.ORDEN_SOBORNAR, PackedInt32Array(),
					PackedInt32Array([e[Simulacion.AGENTE_DONDE], e[Simulacion.AGENTE_RECNO], w[Simulacion.TRABAJADOR_CUAL], 4000])) == 0:
				edificio = e[Simulacion.AGENTE_DONDE]
				espia = e[Simulacion.AGENTE_RECNO]
				blanco = w[Simulacion.TRABAJADOR_CUAL]
	if not comprobar(edificio > 0, "hay un espía que puede sobornar y asesinar"):
		return
	await _tocar("e", edificio)
	await apretar("espias", "sus espías")
	await _cuadros(8)
	comprobar(sim.nombre("Q", espia) in " ".join(_textos(i.panel)), "el espía figura con su nombre: %s" % sim.nombre("Q", espia))
	await apretar("trabajador%d" % blanco, "elegir a quién sobornar")
	await apretar("soborno4000", "ofrecerle $4000")
	await _cuadros(6)
	var bien: bool = adentro.call(edificio).size() == 2
	comprobar(_dice_como(["soborno_bien"] if bien else ["soborno_mal", "espia_ejecutado"]), "el panel dice cómo salió el soborno: %s" % ("bien" if bien else "mal"))
	if carpeta:
		await _guardar("soborno")
	await apretar("seguir_resultado", "continuar")
	await _cuadros(4)
	if comprobar(bien, "ahora hay dos espías adentro"):
		var otro: int = adentro.call(edificio).filter(func(r: int) -> bool: return r != espia)[0]
		comprobar(sim.nombre("Q", espia) != sim.nombre("Q", otro) and buscar("espia%d" % espia) != null and buscar("espia%d" % otro) != null, "cada uno con su nombre: %s y %s" % [sim.nombre("Q", espia), sim.nombre("Q", otro)])
		for cual: int in [otro, espia]:
			await apretar("espia%d" % cual, "elegir a %s" % sim.nombre("Q", cual))
			await _cuadros(4)
			var suyos := true
			for b in i.panel.find_children("*", "Button", true, false):
				for orden in [Simulacion.ORDEN_CAMBIAR_MISION, Simulacion.ORDEN_SACAR_ESPIA, Simulacion.ORDEN_ASESINAR]:
					suyos = suyos and (not (b.clave as String).begins_with("%d:" % orden) or (b.clave as String).begins_with("%d:%d," % [orden, cual]))
				suyos = suyos and (not (b.clave as String).begins_with("secreto") or (b.clave as String).begins_with("secreto%d_" % cual))
			comprobar(suyos and buscar("%d:%d," % [Simulacion.ORDEN_SACAR_ESPIA, cual]) != null, "todos los botones son de %s" % sim.nombre("Q", cual))
		if carpeta:
			await _guardar("dos-espias")
	var jefe := sim.nombre("j", edificio)
	await apretar("%d:%d," % [Simulacion.ORDEN_ASESINAR, espia], "asesinar a %s" % jefe)
	await _cuadros(6)
	var murio := sim.nombre("j", edificio) != jefe
	var vive: bool = espia in adentro.call(edificio)
	comprobar(_dice_como(["asesinato_bien", "espia_escapo" if vive else "espia_ejecutado"] if murio else ["asesinato_mal", "espia_ejecutado"]),
			"el panel dice cómo salió el asesinato: %s, y el espía %s" % ["bien" if murio else "mal", "escapó" if vive else "murió"])
	comprobar(murio or not vive, "y es lo que pasó")
	if carpeta:
		await _guardar("asesinato")
	await apretar("seguir_resultado", "continuar")


func _dice_como(claves: Array) -> bool:
	var dice := "\n".join(_textos(i.panel))
	return claves.all(func(c: String) -> bool: return sim.texto(c) in dice) \
			and not ["soborno_bien", "soborno_mal", "asesinato_bien", "asesinato_mal", "espia_escapo", "espia_ejecutado"].any(func(c: String) -> bool: return not c in claves and sim.texto(c) in dice)


## La rueda es de lo que hay debajo del mouse: sobre el mapa acerca y aleja; sobre un panel, nunca, ni cuando ya no tiene más que correr.
func _rueda() -> void:
	var gira := func(donde: Vector2, veces: int) -> float:
		await mover(donde)
		var antes: float = p.camara._ancho_va
		for boton in [MOUSE_BUTTON_WHEEL_DOWN, MOUSE_BUTTON_WHEEL_UP]:
			var hubo := 0.0
			for k in veces:
				await _boton(donde, boton, true)
				await _boton(donde, boton, false)
				hubo = maxf(hubo, absf(p.camara._ancho_va - antes))
			if hubo:
				return hubo
		return 0.0
	var en: Callable = func(c: Control) -> Vector2: return c.get_global_rect().get_center()
	comprobar(await gira.call(Vector2(700, 420), 1) > 0.5, "la rueda sobre el mapa acerca y aleja")
	var mal := []
	for c: Array in [["el panel", en.call(i.panel), 8], ["la barra", en.call(i.barra), 2], ["el minimapa", en.call(i.minimapa), 2], ["las noticias", en.call(i.avisos._marco), 4]]:
		if await gira.call(c[1], c[2]):
			mal.append(c[0])
	i.reportes.abrir(4)
	await _cuadros(4)
	if await gira.call(en.call(i.reportes), 16):
		mal.append("un reporte")
	i.reportes.cerrar()
	i.menu.abrir()
	await _cuadros(4)
	if await gira.call(en.call(i.menu), 6):
		mal.append("el menú")
	i.menu.cerrar()
	comprobar(mal.is_empty(), "y sobre un panel, un reporte, el menú, la barra, las noticias o el minimapa, no" + ("" if mal.is_empty() else ": la mueve " + ", ".join(mal)))


## La cámara, como la encuentra quien juega, con el mouse y el teclado de verdad (xdotool): el mouse empujado contra cada borde, y las teclas,
## la llevan hasta la orilla del mundo; la rueda acerca y aleja sin correr la vista, y se puede girar. La ventana no ocupa toda la pantalla: a los
## costados hay más, como con otro monitor, y arriba está su barra de título. Hasta dónde acerca la rueda sale de una cámara recién hecha: a la de
## la partida, algo se lo pudo cambiar.
func _camara() -> void:
	if not comprobar(OS.get_environment("DISPLAY") != ":0", "la pantalla es una virtual: esto mueve el mouse"):
		return
	var c := p.camara
	var v := get_window()
	var limpia := Camara3DPartida.new()
	limpia.mapa = p.mapa
	var hacer := func(que: Array, cuadros := 3) -> void:
		OS.execute("xdotool", que.map(func(x: Variant) -> String: return str(x)))
		await _cuadros(cuadros)
	var al_medio := func() -> void: await hacer.call(["mousemove", v.position.x + v.size.x / 2, v.position.y + v.size.y / 2], 20)
	var orilla := func() -> void:          # hasta que no va más
		for k in 400:
			var estaba := c.blanco
			await _cuadros(1)
			if c.blanco == estaba:
				return
	var va_derecho := func(antes: Vector2, hacia: Vector2) -> bool:
		var anduvo := c.blanco - antes
		return anduvo.dot(hacia) > 1.0 and absf(anduvo.dot(hacia.orthogonal())) < 0.1

	comprobar(_con_borde, "el borde de la pantalla mueve el mapa desde que empieza la partida")
	var espera := Time.get_ticks_msec()    # al principio compila los sombreados y va a una imagen por segundo: lo que se mida ahí no vale
	while Engine.get_frames_per_second() <= 20.0 and Time.get_ticks_msec() - espera < 30000:
		await get_tree().process_frame
	await ir(Vector2(150, 40))             # lejos del medio
	await al_medio.call()
	await hacer.call(["click", 1], 10)     # le da el foco
	if not comprobar(v.has_focus(), "la ventana tiene el foco"):
		return
	var mira := c.blanco
	await hacer.call(["click", "--repeat", 14, "--delay", 15, 4], 40)
	comprobar(absf(c.ancho - limpia.cerca) < 0.1 and c.blanco.distance_to(mira) < 0.1, "la rueda acerca hasta %.0f casilleros, sin correr la vista" % c.ancho)
	await hacer.call(["click", "--repeat", 24, "--delay", 15, 5], 40)
	comprobar(absf(c.ancho - limpia.alejada) < 0.1 and c.blanco.distance_to(mira) < 0.1, "y aleja hasta %.0f" % c.ancho)
	for tecla: String in ["ctrl", "shift"]:      # como lo manda el sistema: con Mayúsculas hay algunos que la hacen de costado
		await hacer.call(["keydown", tecla])
		await hacer.call(["click", "--repeat", 3, "--delay", 30, 5], 40)
		await hacer.call(["keyup", tecla])
	comprobar(c.inclinada < -6.0 and absf(c.giro + 45.0) < 1.0 and absf(c.ancho - limpia.alejada) < 0.1, "con Ctrl la rueda inclina (%.0f grados), y con Mayúsculas gira (%.0f)" % [c.inclinada, c.giro])
	await hacer.call(["key", "Home"], 60)
	comprobar(c.inclinada == 0.0 and absf(c.giro) < 0.1, "y con Inicio vuelve")
	await ir(Vector2(150, 40))
	await al_medio.call()
	# la cámara frena donde el último casillero de ese lado todavía se ve sin nada encima (Camara3DPartida._frenar): con eso alcanza para saber que llegó
	var llego := func(va: Vector2) -> bool:
		var e := va * (Mapa3D.MITAD - 0.5) + c.blanco * va.orthogonal().abs()
		var en := c.unproject_position(Vector3(e.x, p.mapa.mirada(e.x, e.y), e.y)) / get_viewport().get_visible_rect().size
		return c.despejado.grow(0.01).has_point(en)
	comprobar(not llego.call(Vector2.LEFT) and not llego.call(Vector2.RIGHT), "todavía lejos de las orillas")

	const LADOS := [["izquierda", Vector2.LEFT, "Left", "a"], ["arriba", Vector2.UP, "Up", "w"], ["derecha", Vector2.RIGHT, "Right", "d"], ["abajo", Vector2.DOWN, "Down", "s"]]
	for l: Array in LADOS:
		var antes := c.blanco
		await hacer.call(["keydown", l[2]], 10)
		var derecho: bool = va_derecho.call(antes, l[1])
		await orilla.call()
		await hacer.call(["keyup", l[2]], 20)
		comprobar(derecho and llego.call(l[1]), "la flecha para %s lleva hasta la orilla del mundo (%.1f)" % [l[0], c.blanco.dot(l[1])])
	await ir(Vector2(100, 100))
	await al_medio.call()
	for l: Array in LADOS:
		var antes := c.blanco
		await hacer.call(["keydown", l[3]], 10)
		await hacer.call(["keyup", l[3]], 20)
		comprobar(va_derecho.call(antes, l[1]), "la %s mueve para %s" % [(l[3] as String).to_upper(), l[0]])

	c.con_mouse = true
	await _cuadros(4)
	for l: Array in LADOS:
		var antes := c.blanco
		var empujon: Vector2 = l[1] * 60.0
		for k in 20:                       # como una mano: de a poco, y sin frenar en el borde
			await hacer.call(["mousemove_relative", "--", int(empujon.x), int(empujon.y)], 1)
		var adentro := Rect2i(v.position, v.size).has_point(DisplayServer.mouse_get_position())
		await _cuadros(6)
		var derecho: bool = va_derecho.call(antes, l[1])
		await orilla.call()
		comprobar(derecho and llego.call(l[1]), "empujar el mouse para %s lleva hasta la orilla del mundo (%.1f)%s" % [
				l[0], c.blanco.dot(l[1]), "" if adentro else ": el mouse se fue de la ventana"])
		await al_medio.call()
	await _soltar_el_mouse(hacer, al_medio)

	c.con_mouse = false
	await ir(Vector2(100, 100))
	await al_medio.call()
	await hacer.call(["keydown", "e"], 15)
	await hacer.call(["keyup", "e"], 30)
	var giro := c.giro
	var de := c.blanco
	await hacer.call(["keydown", "Left"], 10)
	await hacer.call(["keyup", "Left"], 20)
	if carpeta:
		await _guardar("camara")
	comprobar(absf(giro) > 20.0 and (c.blanco - de).normalized().dot(Vector2.LEFT.rotated(-deg_to_rad(giro))) > 0.99, "girada %.0f grados, la izquierda es la de la pantalla" % giro)
	await _en_la_orilla(limpia)
	limpia.free()

	# maximizada, como juega casi todo el mundo: arriba sigue estando la barra de título
	if OS.execute("wmctrl", ["-r", ":ACTIVE:", "-b", "add,maximized_vert,maximized_horz"]) != 0:
		return                             # sin gestor de ventanas no hay cómo
	var chica := v.size
	for k in 200:
		await _cuadros(1)
		if v.size.x > chica.x and v.size.y > chica.y:
			break
	comprobar(v.size.x > chica.x and v.position.y > 0, "la ventana se maximiza, con su barra de título (%s en %s)" % [v.size, v.position])
	await hacer.call(["key", "Home"])      # derecha otra vez
	for k in 200:
		if absf(c.giro) < 0.001:
			break
		await _cuadros(1)
	c.con_mouse = true
	await ir(Vector2(100, 100))
	await al_medio.call()
	var mal := []
	for l: Array in LADOS:
		var antes := c.blanco
		for k in 32:
			await hacer.call(["mousemove_relative", "--", int(l[1].x * 60), int(l[1].y * 60)], 1)
		await _cuadros(6)
		if not va_derecho.call(antes, l[1]):
			mal.append(l[0])
		await al_medio.call()
	if carpeta:
		await _guardar("maximizada")
	comprobar(mal.is_empty(), "y maximizada, los cuatro bordes mueven el mapa" + ("" if mal.is_empty() else ", salvo para %s (girada %.2f)" % [", ".join(mal), c.giro]))
	c.con_mouse = false
	await _doble_clic(hacer)


## Contra la orilla del mundo: un recuadro que empieza afuera del mapa elige a todos los que encierra, y lo alto que está construido ahí se ve entero.
func _en_la_orilla(limpia: Camara3DPartida) -> void:
	var c := p.camara
	var mia: PackedInt32Array = []
	var lejos := INF
	var lado := Vector2.ZERO
	for u: PackedInt32Array in filas(sim.unidades(), Simulacion.UNIDAD_CAMPOS):
		var m := casillero(u) - Vector2.ONE * Mapa3D.MITAD
		for l: Vector2 in [Vector2.LEFT, Vector2.UP, Vector2.RIGHT, Vector2.DOWN]:
			if u[Simulacion.UNIDAD_PROPIA] and Mapa3D.MITAD - m.dot(l) < lejos:
				lejos = Mapa3D.MITAD - m.dot(l)
				mia = u
				lado = l
	await _pausa(true)
	# girada para que esa orilla quede a la izquierda, donde la interfaz no tapa
	var va := casillero(mia) - Vector2.ONE * Mapa3D.MITAD + lado * 60.0
	c.mirar(va.x, va.y, limpia.alejada, 0.0, rad_to_deg(lado.angle_to(Vector2.LEFT)))
	await _cuadros(4)
	var de := de_unidad(mia[Simulacion.UNIDAD_ID])
	var caja := Rect2(Vector2(3, de.y - 40), Vector2(de.x + 40, 80))
	var adentro := 0
	for u: PackedInt32Array in filas(sim.unidades(), Simulacion.UNIDAD_CAMPOS):
		adentro += int(u[Simulacion.UNIDAD_PROPIA] and u[Simulacion.UNIDAD_ID] in i.entidades.lugares and caja.has_point(de_unidad(u[Simulacion.UNIDAD_ID])))
	comprobar(i.eleccion.suelo_en(caja.position) == null and i.eleccion.suelo_en(caja.end) != null, "el recuadro empieza afuera del mapa, a %.0f casilleros de alguien propio" % lejos)
	await arrastrar(caja.position, caja.end)
	comprobar(adentro > 0 and i.eleccion.clase == "u" and i.eleccion.ids.size() == adentro, "y elige a los %d que encierra (%d)" % [adentro, i.eleccion.ids.size()])

	var alto := 4.0
	var techos := PackedFloat32Array()
	techos.resize(Mapa3D.LADO)
	techos.fill(alto)
	var barra := TemaInterfaz.BARRA_ALTO
	var punta := func() -> float:          # el renglón de la pantalla donde queda la punta de algo así de alto en el último casillero de arriba
		c.mirar(0.0, -Mapa3D.MITAD, Camara3DPartida.ANCHO)
		return c.unproject_position(Vector3(c.blanco.x, p.mapa.mirada(c.blanco.x, 0.5 - Mapa3D.MITAD) + alto, 0.5 - Mapa3D.MITAD)).y
	var estaba := c.en_la_orilla
	c.en_la_orilla = [PackedFloat32Array(), PackedFloat32Array(), PackedFloat32Array(), PackedFloat32Array()] as Array[PackedFloat32Array]
	var antes: float = punta.call()
	c.en_la_orilla = [PackedFloat32Array(), PackedFloat32Array(), PackedFloat32Array(), techos] as Array[PackedFloat32Array]
	var ahora: float = punta.call()
	c.en_la_orilla = estaba
	comprobar(antes < barra and ahora > barra, "lo alto contra la orilla de arriba queda abajo de la barra: la punta, en el renglón %.0f, y no en el %.0f" % [ahora, antes])


## Un doble clic de verdad, a 120 y a 250 ms: el segundo no contesta lo que preguntó el primero, aunque el botón haya salido abajo del mouse. Sobre una
## partida guardada, para pisarla y para borrarla, y en la diplomacia, donde elegir un tributo pone los montos en el mismo lugar. Y «Reclutar», que no
## pregunta nada, vale las dos veces.
func _doble_clic(hacer: Callable) -> void:
	var v := get_window()
	get_viewport().disable_3d = true       # con el mundo a la vista, acá un cuadro puede tardar más que el doble clic, y los dos llegan juntos
	var en := func(b: Control) -> Vector2: return Vector2(v.position) + b.get_global_rect().get_center() * i.escala
	var doble := func(donde: Vector2, ms: int) -> void:
		await hacer.call(["mousemove", int(donde.x), int(donde.y)], 4)
		var va := OS.create_process("xdotool", ["click", "--repeat", "2", "--delay", str(ms), "1"])      # sin esperarlo: entre los dos tiene que haber cuadros
		while OS.is_process_running(va):
			await _cuadros(1)
		await _cuadros(8)
	await _esc()
	await apretar("guardar", "guardar")
	await apretar("archivo_nuevo", "una partida")
	var donde := p.archivo.get_base_dir()
	var original := p.archivo
	for k in 16:                           # que haya una en cada lugar de la pantalla
		DirAccess.copy_absolute(original, donde.path_join("DOBLE%02d.SAV" % k))
	await _cuadros(4)
	await apretar("guardar", "guardar")
	await apretar("archivo_" + donde.path_join("DOBLE08.SAV"), "encima de una")
	await apretar("guardar_encima", "guardarla ahí")
	await _cuadros(8)
	var si: Vector2 = en.call(buscar("si"))
	await apretar("no", "que no")
	var sumas := func() -> Array: return Array(DirAccess.get_files_at(donde)).filter(func(a: String) -> bool: return a.ends_with(".SAV")).map(func(a: String) -> Array: return [a, FileAccess.get_md5(donde.path_join(a))])
	var antes: Array = sumas.call()
	for ms: int in [120, 250]:
		for que: String in ["archivo_", "borrar"]:
			# el renglón que queda a la altura de «Sí»
			var debajo := i.menu.find_children("*", "Button", true, false).filter(func(b: Node) -> bool: return b is RenglonMenu and b.is_visible_in_tree() and b.clave.begins_with("archivo_") and (b as Control).get_global_rect().has_point((si - Vector2(v.position)) / i.escala))
			if not comprobar(debajo.size() > 0, "hay un renglón donde va a salir «Sí»"):
				break
			await apretar(debajo[0].clave, "elegirlo")
			await doble.call(si if que == "archivo_" else en.call(buscar("borrar")), ms)
			comprobar(i.menu.hoja == "pregunta" and sumas.call() == antes, "un doble clic de %d ms en «%s» sólo pregunta" % [ms, que])
			await _esc()
	for k in 16:
		DirAccess.remove_absolute(donde.path_join("DOBLE%02d.SAV" % k))
	await _esc()
	await _esc()

	await _pausa(true)
	i.reportes.abrir(1)
	for f in range(0, sim.reinos().size(), Simulacion.REINO_CAMPOS):
		var r := sim.reinos()[f + Simulacion.REINO_RECNO]
		if r != i.indice.jugador and not sim.dialogo(r, 13, 0).is_empty():
			i.reportes.reino = r
	i.reportes.parte = "hablar"
	i.reportes.armar()
	await _cuadros(6)
	var cartas := func() -> int: return sim.reporte(Simulacion.REPORTE_CARTAS, 0, i.reportes.reino).count("\n+")
	var habia: int = cartas.call()
	if comprobar(buscar("decir13") != null, "se puede ofrecer un tributo"):
		await doble.call(en.call(buscar("decir13")), 120)
		comprobar(i.reportes._tema == 13 and cartas.call() == habia, "un doble clic en «%s» no manda ningún monto" % sim.dialogo(i.reportes.reino, 0, 0).opciones.filter(func(o: Dictionary) -> bool: return o.dato == 13)[0].texto)
	i.reportes.cerrar()
	await _tocar("p", 32)
	await _sale_la_ayuda(buscar("%d:" % Simulacion.ORDEN_RECLUTAR), hacer)
	var abajo: Array[Node] = []            # y uno contra el borde de abajo, con una ayuda larga
	for e: PackedInt32Array in filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS):
		if abajo.is_empty() and e[Simulacion.EDIFICIO_PROPIO]:
			i.eleccion.elegir("e", [e[Simulacion.EDIFICIO_ID]] as Array[int])
			await _cuadros(4)
			i.panel._corre.scroll_vertical = 10000
			await _cuadros(4)
			abajo = i.panel.find_children("*", "Button", true, false).filter(func(c: Node) -> bool:
				return c is BotonInterfaz and c.is_visible_in_tree() and c.tooltip_text.length() > 120 and c.get_global_rect().end.y > i.panel._corre.get_global_rect().end.y - 12.0 and c.get_global_rect().end.y > get_viewport().get_visible_rect().end.y - 90.0)
	if comprobar(abajo.size() > 0, "un botón contra el borde de abajo, y una ayuda larga"):
		await _sale_la_ayuda(abajo[0], hacer)
		var suelta := InputEventKey.new()    # _esc() la deja apretada, y la primera de verdad contaría como repetida
		suelta.keycode = KEY_ESCAPE
		Input.parse_input_event(suelta)
		for ya: bool in [true, false]:       # con la ayuda a la vista, o por salir, la L abre Cargar y queda sola
			if not ya:
				await hacer.call(["mousemove_relative", "--", -300, -300], 4)
				await hacer.call(["mousemove_relative", 300, 300], 4)
			await hacer.call(["key", "l"], 4)
			var desde := Time.get_ticks_msec()
			while Time.get_ticks_msec() - desde < 1200:
				await get_tree().process_frame
			var quedan := get_tree().root.find_children("*", "PopupPanel", true, false).filter(func(w: Node) -> bool: return (w as Window).visible)
			comprobar(i.menu.hoja == "cargar" and quedan.is_empty(), "la L abre Cargar, y la ayuda %s no queda encima" % ("que estaba" if ya else "que iba a salir"))
			await hacer.call(["key", "Escape"], 4)
			desde = Time.get_ticks_msec()
			while i.menu.visible and Time.get_ticks_msec() - desde < 1000:
				await get_tree().process_frame
			comprobar(not i.menu.visible, "y con un Esc se vuelve a la partida")
	await _tocar("p", 32)
	var gente := i.indice.unidades.size()
	await doble.call(en.call(buscar("%d:" % Simulacion.ORDEN_RECLUTAR)), 120)
	comprobar(i.indice.unidades.size() == gente + 2 * Simulacion.UNIDAD_CAMPOS, "y en «Reclutar», salen dos")
	await _tocar("e", 2)
	for ms: int in [120, 250]:
		await doble.call(en.call(buscar("%d:" % Simulacion.ORDEN_VENDER)), ms)
		comprobar(i.menu.visible and i.menu.hoja == "pregunta" and i.indice.id_de("e", 2) != 0, "un doble clic de %d ms en «Vender» pregunta una vez, y no vende" % ms)
		await _esc()
		comprobar(not i.menu.visible, "y Esc deja la pregunta")
	for u: PackedInt32Array in filas(sim.unidades(), Simulacion.UNIDAD_CAMPOS):
		if u[Simulacion.UNIDAD_PROPIA] and sim.nombre("w", u[Simulacion.UNIDAD_RECNO]):
			i.eleccion.elegir("u", [u[Simulacion.UNIDAD_ID]] as Array[int])
			break
	await _cuadros(12)
	var lealtad := i.panel.find_children("*", "HBoxContainer", true, false).filter(func(c: Node) -> bool: return (c as Control).tooltip_text != "" and (c as Control).is_visible_in_tree())
	if comprobar(lealtad.size() == 1, "alguien pierde la lealtad, y su panel dice por qué"):
		await _sale_la_ayuda(lealtad[0], hacer)
		await _sale_la_ayuda(i.panel.find_children("*", "HBoxContainer", true, false).filter(func(c: Node) -> bool: return c is PiezasInterfaz.Renglon and (c as Control).tooltip_text == "")[0], hacer)
	get_viewport().disable_3d = false
	await _pausa(false)


## Con el mouse encima de ese botón sale su ayuda, y no lo tapa, ni a los de su renglón. Si no tiene, no sale nada: ni un recuadro vacío.
func _sale_la_ayuda(b: Control, hacer: Callable) -> void:
	var a_la_vista := func() -> Array:
		return get_tree().root.find_children("*", "PopupPanel", true, false).filter(func(w: Node) -> bool: return (w as Window).visible)
	var medio := Vector2(get_window().position) + b.get_global_rect().get_center() * i.escala
	await hacer.call(["mousemove", int(medio.x) - 9, int(medio.y)], 4)
	await hacer.call(["mousemove", int(medio.x), int(medio.y)], 4)
	var desde := Time.get_ticks_msec()
	if b.tooltip_text == "":
		while a_la_vista.call().is_empty() and Time.get_ticks_msec() - desde < 1200:      # el doble de lo que tarda en salir
			await get_tree().process_frame
		comprobar(a_la_vista.call().is_empty(), "sin explicación, no sale ningún recuadro sobre %s" % b.name)
		return
	while a_la_vista.call().is_empty() and Time.get_ticks_msec() - desde < 5000:
		await get_tree().process_frame
	comprobar(a_la_vista.call().size() == 1, "sale el cartelito de ayuda")
	await _cuadros(2)
	for w: Window in a_la_vista.call():
		var va := Rect2(w.position, w.size)
		var renglon := b.get_parent().get_children().filter(func(o: Node) -> bool: return o is BotonInterfaz and o.visible and absf(o.global_position.y - b.global_position.y) < 1.0)
		comprobar(va.size.x > 40.0 and not va.intersects(b.get_global_rect()) and get_viewport().get_visible_rect().encloses(va) and not renglon.any(func(o: Control) -> bool: return va.intersects(o.get_global_rect())),
				"y no lo tapa, ni a los %d que tiene al lado: %s y %s" % [renglon.filter(func(o: Node) -> bool: return o != b).size(), va, b.get_global_rect()])
	if carpeta:
		await _guardar("ayuda-" + str(b.name))


## Mientras se juega, el mouse queda en la ventana. El menú lo suelta, y Ctrl+G, y Alt o Super mientras están apretadas, para que el escritorio pueda
## lo suyo. Y con un cartelito de ayuda a la vista, Esc cierra el menú a la primera: Godot se quedaba con ése para cerrar el cartelito.
func _soltar_el_mouse(hacer: Callable, al_medio: Callable) -> void:
	var v := get_window()
	var sale := func() -> bool:            # si se lo lleva a la izquierda, ¿se va?
		await al_medio.call()
		for k in 20:
			await hacer.call(["mousemove_relative", "--", -60, 0], 1)
		await _cuadros(4)
		var afuera := not Rect2i(v.position, v.size).has_point(DisplayServer.mouse_get_position())
		await al_medio.call()
		return afuera

	await hacer.call(["key", "Escape"], 6)
	comprobar(i.menu.visible, "Esc abre el menú")
	await _sale_la_ayuda(buscar("guardar"), hacer)
	await apretar("guardar", "guardar")
	await _cuadros(6)
	var b := buscar("archivo_nuevo")
	if comprobar(b != null, "el botón de guardar una nueva, que tiene ayuda"):
		await _sale_la_ayuda(b, hacer)
		await hacer.call(["key", "Escape"], 6)
		comprobar(i.menu.visible and i.menu.hoja == "principal", "con el cartelito a la vista, Esc vuelve a la hoja anterior a la primera")
		await hacer.call(["key", "Escape"], 6)
		comprobar(not i.menu.visible, "y otra vez cierra el menú")
	comprobar(not await sale.call(), "jugando, el mouse no se va de la ventana")
	await hacer.call(["key", "Escape"], 6)
	comprobar(i.menu.visible and await sale.call(), "con el menú abierto, puede salir")
	await hacer.call(["key", "Escape"], 6)
	comprobar(not i.menu.visible and not await sale.call(), "y al cerrarlo, ya no")
	await hacer.call(["key", "ctrl+g"], 6)
	var suelto: bool = await sale.call()
	var en_el_borde := func() -> bool:     # si apoyado en el borde izquierdo mueve la vista
		var estaba := p.camara.blanco
		await hacer.call(["mousemove", v.position.x + 1, v.position.y + v.size.y / 2], 20)
		var movio := p.camara.blanco != estaba
		await al_medio.call()
		return movio
	comprobar(not await en_el_borde.call(), "con el mouse suelto, el borde no mueve el mapa")
	await hacer.call(["key", "ctrl+g"], 6)
	comprobar(suelto and not await sale.call(), "Ctrl+G lo suelta, y otra vez lo encierra")
	comprobar(await en_el_borde.call(), "y el borde vuelve a mover el mapa")
	for t: Array in [["alt", "Alt"], ["super", "Super"]]:
		await hacer.call(["keydown", t[0]], 6)
		suelto = await sale.call()
		await hacer.call(["keyup", t[0]], 6)
		comprobar(suelto and not await sale.call(), "%s lo suelta mientras está apretada" % t[1])


## Una posada mucho tiempo: los que esperan van cambiando, y la lista no se llena de huecos.
func _posada() -> void:
	var posadas := filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS).filter(func(e: PackedInt32Array) -> bool:
		return e[Simulacion.EDIFICIO_PROPIO] == 1 and e[Simulacion.EDIFICIO_TIPO] == POSADA and e[Simulacion.EDIFICIO_EN_OBRA] == 0)
	if not comprobar(posadas.size() > 0, "hay una posada"):
		return
	var recno: int = posadas[0][Simulacion.EDIFICIO_RECNO]
	await _tocar("e", recno)
	await mover(Vector2(500, 400))
	var pasaron := {}
	var peor := 0
	p.pasos_por_cuadro = 25
	var hasta := p.pasos + 3000
	while p.pasos < hasta and i.eleccion.ids == [i.indice.id_de("e", recno)]:
		await get_tree().process_frame
		var lista := i.panel.find_child("contratables", true, false)
		if lista:
			for b in lista.get_children():
				pasaron[b.name] = true
			peor = maxi(peor, lista.get_child_count() - sim.contratables(recno).size() / Simulacion.CONTRATABLE_CAMPOS)
	p.pasos_por_cuadro = 1
	comprobar(p.pasos >= hasta and pasaron.size() > 8 and peor <= 2, "en %d pasos pasan %d por la posada, y nunca hay más de %d huecos" % [p.pasos - hasta + 3000, pasaron.size(), peor])


## Desde el reporte de reinos. Lo último: el reino deja de existir.
func _rendirse() -> void:
	var a := 0
	for r: PackedInt32Array in filas(sim.reinos(), Simulacion.REINO_CAMPOS):
		if a == 0 and sim.puedo(Simulacion.ORDEN_RENDIRSE, PackedInt32Array(), PackedInt32Array([r[Simulacion.REINO_RECNO]])) == 0:
			a = r[Simulacion.REINO_RECNO]
	if not comprobar(a > 0, "hay a quién rendirse"):
		return
	var yo := i.indice.jugador
	await apretar("reporte1", "los reinos")
	await clic(_fila("r%d" % a))
	await apretar("parte_hablar", "diplomacia")
	await apretar("decir%d" % ReportesInterfaz.RENDIRSE, "rendirse")
	await _cuadros(4)
	if carpeta:
		await _guardar("rendirse")
	comprobar(sim.puedo(Simulacion.ORDEN_RENDIRSE, PackedInt32Array(), PackedInt32Array([a])) == 0 and i.reportes.visible, "pregunta antes de entregar el reino")
	await apretar("decir1", "sí")
	await esperar(func() -> bool: return i.indice.jugador != yo or not p.sigue, 30, "el reino pasa a %s" % i.nombre_de_reino(a))
	comprobar(sim.estado().resultado == Simulacion.PERDIO, "y se terminó")


## Un espía metido en un pueblo ajeno mira un reporte de ese reino. La primera vez que se cierra uno, el sorteo del juego siempre lo delata.
func _secretos() -> void:
	var pueblo := 0
	for f: PackedInt32Array in filas(sim.pueblos(), Simulacion.PUEBLO_CAMPOS):
		if f[Simulacion.PUEBLO_ESPIA] and f[Simulacion.PUEBLO_REINO] and not f[Simulacion.PUEBLO_PROPIO]:
			pueblo = f[Simulacion.PUEBLO_RECNO]
	if not comprobar(pueblo > 0, "hay un pueblo ajeno con un espía propio"):
		return
	await _tocar("p", pueblo)
	var nombre := sim.nombre("p", pueblo)
	var habia := sim.espias("p", pueblo).size()
	var espia := sim.espias("p", pueblo)[Simulacion.AGENTE_RECNO]
	var propio := sim.reporte(Simulacion.REPORTE_PUEBLOS, 0, 0)
	await apretar("espias", "sus espías")
	await apretar("secreto%d_%d" % [espia, Simulacion.REPORTE_PUEBLOS], "robar el reporte de pueblos")
	await _cuadros(4)
	var ajeno := sim.reporte(Simulacion.REPORTE_PUEBLOS, 0, 0)
	comprobar(i.reportes.visible and sim.mirando() == espia and nombre in ajeno and not nombre in propio, "se ven los pueblos del otro reino, con %s" % nombre)
	if carpeta:
		await _guardar("secretos")
	await apretar("cerrar_reporte", "cerrarlo")
	comprobar(sim.mirando() == 0 and not nombre in sim.reporte(Simulacion.REPORTE_PUEBLOS, 0, 0), "cerrado, los reportes vuelven a ser los propios")
	await esperar(func() -> bool: return sim.espias("p", pueblo).size() < habia, 30, "lo descubrieron y lo ejecutaron")
	comprobar(" delatar %d\n" % espia in sim.grabacion(), "y quedó en la grabación")


## Del aviso al trono. El que mejor manda está adentro de un fuerte: primero hay que sacarlo.
func _sucesion() -> void:
	var primero := func() -> PackedInt32Array: return sim.herederos().slice(0, Simulacion.HEREDERO_CAMPOS)
	var h: PackedInt32Array = primero.call()
	if not comprobar(h.size() > 0 and char(h[Simulacion.HEREDERO_CLASE]) == "e", "no hay rey, y quien mejor manda está en un fuerte"):
		return
	await _cuadros(40)                     # los avisos se ponen al día una vez por segundo
	if carpeta:
		await _guardar("sin-rey")
	var todos := filas(sim.herederos(), Simulacion.HEREDERO_CAMPOS)
	var en_barco := todos.filter(func(f: PackedInt32Array) -> bool: return char(f[Simulacion.HEREDERO_CLASE]) == "u" and f[Simulacion.HEREDERO_DONDE] != f[Simulacion.HEREDERO_RECNO])
	comprobar(en_barco.size() > 0 and en_barco.all(func(f: PackedInt32Array) -> bool:
		return sim.nombre("U", f[Simulacion.HEREDERO_RECNO]) != "" and i.avisos.quien_hereda(f) == "%s (%s)" % [sim.nombre("U", f[Simulacion.HEREDERO_RECNO]), sim.nombre("u", f[Simulacion.HEREDERO_DONDE])]),
			"al que va en un barco se lo llama por su nombre: %s" % (i.avisos.quien_hereda(en_barco[0]) if en_barco else ""))
	var con_etnia := i.avisos.quien_hereda(h) + GenteInterfaz.PUNTO + sim.texto("persona%d" % h[Simulacion.HEREDERO_RAZA])
	comprobar(con_etnia in _textos(i.avisos), "y el cartel dice %s" % con_etnia)
	var alto: float = i.avisos._corona.size.y
	comprobar(i.avisos._corona_queda < AvisosInterfaz.CORONA_DURA and buscar("heredero0") != null, "el cartel grande cuenta el tiempo que le queda")
	i.avisos._corona_queda = 0.2
	await _cuadros(20)
	comprobar(buscar("heredero0") == null and i.avisos._corona.visible, "si no se lo toca, a los 20 segundos se achica solo")
	await apretar("achicar_corona", "abrirlo de nuevo")
	await _cuadros(4)
	comprobar(buscar("heredero0") != null and i.avisos._corona_queda == INF, "y abierto a mano ya no se achica solo")
	await apretar("achicar_corona", "achicar el cartel")
	await _cuadros(4)
	if carpeta:
		await _guardar("sin-rey-achicado")
	comprobar(buscar("heredero0") == null and i.avisos._corona.visible and i.avisos._corona.size.y < alto / 3.0 and sim.texto("sin_rey") in _textos(i.avisos), "el cartel se achica a un renglón, y sigue diciendo que no hay rey")
	await _cuadros(40)
	comprobar(buscar("heredero0") == null, "y se queda así")
	await apretar("achicar_corona", "abrirlo de nuevo")
	if not await apretar("heredero0", "ir a ver al heredero"):
		return
	comprobar(i.eleccion.ids == [i.indice.id_de("e", h[Simulacion.HEREDERO_DONDE])], "el aviso elige el fuerte donde está")
	await apretar("%d:" % Simulacion.ORDEN_SACAR_JEFE, "hacerlo salir")
	await esperar(func() -> bool: return char(primero.call()[Simulacion.HEREDERO_CLASE]) == "u", 20, "sale del fuerte")
	await _cuadros(40)
	await apretar("heredero0", "ir a verlo afuera")
	comprobar(i.eleccion.ids == [i.indice.id_de("u", h[Simulacion.HEREDERO_RECNO])], "el aviso lo elige a él")
	await apretar("%d:" % Simulacion.ORDEN_CORONAR, "heredar la corona")
	await esperar(func() -> bool: return sim.herederos().is_empty(), 20, "hay rey")
	var id := i.indice.id_de("u", h[Simulacion.HEREDERO_RECNO])
	comprobar(i.indice.unidades[i.indice.fila(id) + Simulacion.UNIDAD_RANGO] == 2 and sim.nombre("U", h[Simulacion.HEREDERO_RECNO]) == sim.nombre("r", i.indice.jugador), "y es %s" % sim.nombre("r", i.indice.jugador))
	await _cuadros(40)
	comprobar(buscar("heredero0") == null, "el aviso se va")


## Dejar la partida desde su menú: pregunta, con «No» sigue como estaba, y con «Sí» se va al principal, desde donde se empieza otra.
func _al_menu_principal() -> void:
	if not p.hay_partida or i.indice.jugador == 0:
		p.empezar({"partida": JSON.parse_string(p.argumentos.sim).partida}, 0)
		await _cuadros(8)
	i.menu.abrir()
	await apretar("al_menu_principal", "salir al menú principal")
	comprobar(p.hay_partida, "pregunta antes de dejar la partida")
	await apretar("no", "que no")
	comprobar(p.hay_partida and i.menu.visible and buscar("continuar") != null, "con «No» la partida sigue ahí, con su menú abierto")
	await apretar("al_menu_principal", "salir al menú principal, otra vez")
	await apretar("si", "que sí")
	await _cuadros(8)
	comprobar(not p.hay_partida and i.menu.visible and buscar("al_menu_principal") == null and buscar("un_jugador") != null, "con «Sí» se está en el menú principal")
	comprobar(sim.error() == "", "sin ningún error: %s" % sim.error())
	await apretar("un_jugador", "un jugador")
	await apretar("nueva", "partida nueva")
	await apretar("empezar", "comenzar")
	await esperar(func() -> bool: return p.hay_partida and not i.menu.visible and i.indice.jugador > 0, 200, "y se empieza otra partida")
	comprobar(p.mapa.visible and p.entidades.visible, "que se ve")


## Nadie manda, y el reino cae: tiene que preguntar si se sigue. Seguir es quedarse mirando; después, retirarse al menú.
func perder() -> void:
	p.con_final = true
	p.poner_velocidad(Partida3D.SIN_LIMITE)
	if not await esperar(func() -> bool: return i.menu.visible, 6000, "el reino cae y la partida se detiene"):
		return
	var pasos := p.pasos
	await _lamina("perder", false)
	comprobar(sim.estado().resultado == Simulacion.PERDIO and _se_ve_el_final(), "dice cómo terminó, con las estadísticas y el puntaje: «%s»" % sim.nombre("y", 0))
	if carpeta:
		i.menu.final.pasar()
		await _cuadros(4)
		await _guardar("perder-2")
		i.menu.final.pasar()
	if carpeta:
		await _guardar("perder")
	await _salon(1, 1)
	var puntos := int(MenuSalon.leer()[0][MenuSalon.PUNTAJE])
	await apretar("al_menu", "al menú")
	await _salon(1, 1)
	await apretar("resultado", "y volver a ver el resultado")
	await apretar("seguir", "seguir mirando")
	await esperar(func() -> bool: return p.pasos > pasos + 60, 200, "la partida sigue")
	comprobar(not i.menu.visible and i.indice.jugador == 0, "sin reino propio")
	await _cuadros(4)
	comprobar(not i.barra.find_child("tesoro", true, false).visible, "la barra ya no muestra su dinero")
	if carpeta:
		await _guardar("mirando")
	comprobar(buscar("reporte1") == null, "sin reino, los reportes no se ofrecen")
	await apretar("reporte8", "salvo la clasificación")
	await _cuadros(4)
	comprobar(i.reportes.visible and i.reportes.find_children("*", "TablaInterfaz", true, false).size() > 0, "que muestra a los que quedan")
	if carpeta:
		await _guardar("clasificacion")
	await apretar("cerrar_reporte", "cerrarla")
	await apretar("menu", "abrir el menú")
	comprobar((buscar("retirarse") as Button).disabled and buscar("continuar") != null, "en el menú se puede continuar, y no hay de qué retirarse")
	await apretar("nueva", "partida nueva")
	await apretar("empezar", "empezar otra")
	await esperar(func() -> bool: return not i.menu.visible and i.indice.jugador > 0, 100, "y empezar otra partida")
	p.poner_velocidad(12)
	await apretar("menu", "abrir el menú")
	await apretar("retirarse", "retirarse")
	await apretar("si", "que sí")
	await esperar(func() -> bool: return i.menu.visible, 60, "se retira")
	await _cuadros(3)
	comprobar(sim.estado().resultado == Simulacion.SE_RETIRO and _se_ve_el_final() and buscar("seguir") == null and not i.lamina.visible, "y al retirarse, lo mismo, sin lámina y sin poder seguir")
	await _salon(2, 1 if int(sim.salon().get_slice("\t", MenuSalon.PUNTAJE)) > puntos else 2)
	if carpeta:
		await _guardar("retirarse")
	await apretar("nueva", "partida nueva")
	for hoja in ["final", "portada"]:
		await _esc()
		comprobar(i.menu.hoja == hoja, "Esc vuelve a la hoja anterior: %s" % i.menu.hoja)
	await apretar("un_jugador", "un jugador")      # sin partida en curso, el menú es el de las espadas, con los pasos del 2D
	await apretar("nueva", "partida nueva")
	await apretar("empezar", "empezar otra")
	await esperar(func() -> bool: return not i.menu.visible and p.sigue, 100, "y desde ahí, otra partida")


## Una partida en la que se cumple un objetivo: se gana, se sigue con el mismo reino, y después uno se retira.
func ganar() -> void:
	p.con_final = true
	p.poner_velocidad(12)
	var yo := i.indice.jugador
	if not await esperar(func() -> bool: return i.menu.visible, 60, "se cumple el objetivo"):
		return
	await _lamina("ganar", true)
	comprobar(sim.estado().resultado == Simulacion.GANO and _se_ve_el_final(), "se ganó, con las estadísticas y el puntaje: «%s»" % sim.nombre("y", 0))
	comprobar(i.sim.texto("en_el_salon").replace("%d", "1") in _textos(i.menu), "y que entró en el salón de la fama")
	if carpeta:
		await _guardar("ganar")
	await _salon(1, 1)
	var c := MenuSalon.leer()[0]
	comprobar(c[MenuSalon.NOMBRE] == "Elena" and c[MenuSalon.PUNTAJE] == "244" and c[MenuSalon.DIA] == Time.get_date_string_from_system(), "anotado con el nombre, el puntaje y la fecha: %s" % ", ".join(c))
	await apretar("seguir", "seguir jugando")
	var pasos := p.pasos
	await esperar(func() -> bool: return p.pasos > pasos + 30, 60, "la partida sigue")
	comprobar(i.indice.jugador == yo and not i.menu.visible, "con el mismo reino")
	await apretar("menu", "abrir el menú")
	await apretar("retirarse", "retirarse")
	await apretar("si", "que sí")
	await esperar(func() -> bool: return i.menu.visible, 60, "se retira")
	await _cuadros(3)
	comprobar(sim.estado().resultado == Simulacion.SE_RETIRO and _se_ve_el_final() and not i.lamina.visible, "y al retirarse después de ganar, el final de nuevo, sin lámina")
	await _salon(1, 0)                     # la misma partida no se anota dos veces


## El salón de la fama, desde el menú o el final: cuántos hay anotados, en qué puesto entró ésta, y abajo los del 2D, que puso la prueba en HALLFAME.DAT.
func _salon(cuantos: int, puesto: int) -> void:
	var desde := i.menu.hoja
	await apretar("salon", "el salón de la fama")
	var nombres := func() -> Array:        # los de las placas que tienen a alguien, sin su número
		return range(MenuSalon.PUESTOS).map(func(k: int) -> Control: return i.menu.piedra.find_child("nombre%d" % k, false, false)).filter(func(l: Control) -> bool: return l and l.visible).map(
				func(l: LetraMenu) -> String: return l.text.get_slice(". ", 1))
	comprobar(nombres.call().size() == cuantos and i.menu.puesto == puesto, "%d anotados, y ésta en el puesto %d" % [cuantos, puesto])
	await apretar("de_cual", "los del 2D")
	comprobar(nombres.call() == ["Wilhelm von Habsburg", "Íñigo", sim.texto("sin_nombre"), "Elena", "Ana"].map(func(n: String) -> String: return "%s %s" % [sim.texto("rey"), n]), "y los del 2D: %s" % ", ".join(nombres.call()))
	await apretar("de_cual", "y los de acá")
	if carpeta and puesto:
		await _guardar("salon")
	await _esc()
	comprobar(i.menu.hoja == desde, "y Esc vuelve")


## Antes de la hoja del final: la lámina que corresponde, entera y sin deformar. La saca un clic o Esc, que no llegan a lo de abajo.
func _lamina(nombre: String, con_esc: bool) -> void:
	var l := i.lamina
	if not comprobar(l.visible, "primero está la lámina"):
		return
	l.set_process(false)                   # todavía está apareciendo
	await clic(get_viewport().get_visible_rect().get_center())
	comprobar(l.visible, "un clic de lo que se estaba jugando no la saca")
	l.set_process(true)
	for k in 600:
		if l.imagen.modulate.a == 1.0:
			break
		await get_tree().process_frame
	await _cuadros(2)
	await RenderingServer.frame_post_draw
	var se_ve := get_viewport().get_texture().get_image()
	var es := l.imagen.texture.get_image()
	es.decompress()
	comprobar(l.imagen.texture == LaminasMenu.de("final%d" % (i.indice.reinos[i.indice.propio + Simulacion.REINO_RAZA] if sim.estado().resultado == Simulacion.GANO else 0)), "y es la que toca: %s" % l.imagen.texture.resource_path.get_file())
	var t := Vector2(se_ve.get_size())
	var mide := t / maxf(t.x / es.get_width(), t.y / es.get_height())      # llena la pantalla: lo que sobra de un lado, se corta
	es = es.get_region(Rect2i(((Vector2(es.get_size()) - mide) / 2.0).round(), mide.round()))
	for img: Image in [se_ve, es]:
		img.convert(Image.FORMAT_RGB8)
		img.resize(160, 120, Image.INTERPOLATE_LANCZOS)
	var error: float = se_ve.compute_image_metrics(es, false).root_mean_squared
	comprobar(error < 6.0, "llena la pantalla de %d x %d sin deformarse (se aparta %.1f de 255)" % [t.x, t.y, error])
	if carpeta:
		await _guardar(nombre + "-lamina")
	if con_esc:
		await _esc()
	else:
		await clic(get_viewport().get_visible_rect().get_center())
	await _cuadros(3)
	comprobar(not l.visible and i.menu.hoja == "final", "%s pasa a las estadísticas" % ("Esc" if con_esc else "un clic"))


func _esc() -> void:
	await _tecla(KEY_ESCAPE)


func _tecla(cual: Key, con_ctrl := false, repetida := false) -> void:
	var e := InputEventKey.new()
	e.keycode = cual
	e.ctrl_pressed = con_ctrl
	e.echo = repetida
	e.pressed = true
	Input.parse_input_event(e)
	await _cuadros(3)


func _se_ve_el_final() -> bool:
	var filas_de := []                     # de las dos páginas; y queda en la primera
	var dice := " ".join(_textos(i.menu))
	for k in MenuFinal.PAGINAS:
		filas_de.append_array(i.menu.find_children("*", "TablaInterfaz", true, false).filter(func(t: Node) -> bool: return t.is_visible_in_tree()).map(func(t: Node) -> int: return t.filas.size()))
		if k == 0:                         # las catorce cuentas del reinado, sueltas
			filas_de.append(i.menu.piedra.find_children("cuanto*", "Label", false, false).filter(func(l: Node) -> bool: return l.is_visible_in_tree() and l.text != "").size())
		i.menu.final.pasar()
	return i.menu.hoja == "final" and sim.nombre("y", 0) in dice and filas_de.size() == 3 and filas_de.min() > 0


# Con el botón de la barra. Quieta, para apuntar: a toda velocidad las cosas se mueven entre mirar y tocar
func _pausa(si: bool) -> void:
	if (p.velocidad == 0) != si:
		await apretar("pausa", "pausa")
	comprobar((p.velocidad == 0) == si, "en pausa" if si else "sigue andando")


# El lugar verde más cercano a "medio" que no esté pegado: el mouse va hasta ahí y la figura tiene que quedar en esa esquina
func _buscar_lugar(donde: PackedByteArray, medio: Vector2, desde: int, planta: Vector2i) -> Vector2:
	var mejor := Vector2i(-1, -1)
	var distancia := 1000.0
	for k in donde.size():
		var c := Vector2i(k % Simulacion.MAPA, k / Simulacion.MAPA)
		var d := (Vector2(c) + Vector2(planta) / 2.0 - medio).length()
		if donde[k] and d >= desde and d < distancia:
			distancia = d
			mejor = c
	var lugar := Vector2(mejor) + Vector2(planta) / 2.0
	await ir(lugar)
	await mover(en_pantalla(lugar))
	await _cuadros(3)
	comprobar(i.obra.esquina == mejor, "la figura queda donde apunta el mouse: %s y %s" % [i.obra.esquina, mejor])
	return lugar


func _textos(de: Node) -> PackedStringArray:
	var t := PackedStringArray()
	for n: Label in de.find_children("*", "Label", true, false):
		if n.is_visible_in_tree() and n.text:
			t.append(n.text)
	return t


# Todo lo que se lee ahora en la pantalla tiene que haber salido del catálogo: con otro idioma, cada texto cambia o ya era igual
func _revisar_idioma() -> void:
	var antes := i.idioma
	var malos := []
	for clave in ["ayuda_ordenes", "este_pueblo", "no_empezo", "costo"]:
		i.poner_idioma("en", false)
		var ingles := sim.texto(clave)
		i.poner_idioma(antes, false)
		if antes != "en" and sim.texto(clave) == ingles:
			malos.append(clave)
	comprobar(malos.is_empty(), "los textos nuevos están en %s %s" % [antes, malos if malos else ""])


func _guardar(nombre: String) -> void:
	if DisplayServer.get_name() == "headless":      # no hay nada dibujado, y esperarlo no termina nunca
		return
	await RenderingServer.frame_post_draw
	var foto := get_viewport().get_texture().get_image()
	if p.argumentos.has("elegir"):
		foto.save_png(carpeta.path_join(nombre + ".png"))
	else:                                  # en 4K, un PNG tarda un segundo largo
		foto.save_jpg(carpeta.path_join(nombre + ".jpg"), 0.9)


# ---------- la misma partida, sin interfaz

func _repetir() -> void:
	if carpeta == "":
		return
	var grabacion := sim.grabacion()
	var pasos := p.pasos                   # los dados, no estado().cuadro: una partida cargada no empieza en cero
	var cada: int = JSON.parse_string(p.argumentos.sim).get("cada", 20)
	p.hay_partida = false
	sim.terminar()
	var f := FileAccess.open(carpeta.path_join("jugada.ordenes"), FileAccess.WRITE)
	f.store_string(grabacion)
	f.close()
	var opciones := {"ordenes": carpeta.path_join("jugada.ordenes"), "config": carpeta, "cada": cada, "partes": carpeta.path_join("repetida.tsv")}
	if not comprobar(sim.iniciar(i.opciones_de_idioma().merged(opciones)), "se puede repetir la grabación"):
		return
	sim.paso(pasos)
	comprobar(sim.error() == "", "la repetición no se separa")
	sim.terminar()
	var a := FileAccess.get_file_as_string(carpeta.path_join("jugada.tsv")).split("\n", false)
	var b := FileAccess.get_file_as_string(carpeta.path_join("repetida.tsv")).split("\n", false)
	var igual := mini(a.size(), b.size())
	var distinto := -1
	for k in igual:
		if a[k] != b[k]:
			distinto = k
			break
	comprobar(distinto < 0 and absi(a.size() - b.size()) <= 1 and a.size() >= mini(100, pasos / cada), "con la interfaz y sin ella, la misma partida en %d pasos y %d órdenes%s" % [
			pasos, grabacion.count("\n") - grabacion.count("=") - 1, "" if distinto < 0 else ": se separan en el renglón %d\n%s\n%s" % [distinto, a[distinto].left(300), b[distinto].left(300)]])


# ---------- para las capturas

## "p3", "e12", "u40:construir", "u4+u5": elige eso, lleva la cámara y abre esa lista. Con --carpeta, una captura de cada uno
## (separados por comas) y termina.
# Un mundo aparte, con algo que gira: así va a ser una miniatura animada. La interfaz sólo recibe su textura
func _retrato_vivo(tipo: int) -> void:
	var v := SubViewport.new()
	v.size = RetratoInterfaz.HUECO * 2.0
	v.own_world_3d = true
	v.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	var camara := Camera3D.new()
	camara.position = Vector3(0, 0.6, 2.4)
	camara.rotation.x = -0.24
	v.add_child(camara)
	var luz := DirectionalLight3D.new()
	luz.rotation = Vector3(-0.8, -0.6, 0)
	v.add_child(luz)
	var cosa := MeshInstance3D.new()
	cosa.mesh = BoxMesh.new()
	v.add_child(cosa)
	add_child(v)
	cosa.create_tween().set_loops().tween_property(cosa, "rotation:y", TAU, 2.0).as_relative()
	i._dibujos[["t", tipo, 0]] = v.get_texture()
	i.panel.olvidar_retratos()


func _elegir(cosas: String) -> void:
	for k in 4:
		await get_tree().process_frame
	for que in cosas.split(","):
		if que.begins_with("menu"):            # menu:nueva:avanzadas1, menu:enciclopedia:7:3 (clase y tema), menu:escenarios:12, menu:principal... menu:final se retira antes
			if que == "menu:final":
				sim.ordenar(Simulacion.ORDEN_RETIRARSE, PackedInt32Array(), PackedInt32Array())
				sim.aplicar()
			i.menu.abrir(que.get_slice(":", 1))
			if que.begins_with("menu:enciclopedia:"):
				i.menu.enciclopedia.ver(int(que.get_slice(":", 2)), int(que.get_slice(":", 3)))
			elif que.begins_with("menu:escenarios:") or que.begins_with("menu:lecciones:"):
				(i.menu.get(que.get_slice(":", 1)) as MenuParaElegir).elegir(int(que.get_slice(":", 2)))
			elif que.count(":") > 1:
				i.menu.nueva.hoja = que.get_slice(":", 2)
				i.menu.armar()
			await _cuadros(6)
			await _guardar(que.replace(":", "-"))
			i.menu.cerrar()
			continue
		if que.begins_with("juego:"):          # juego:crear o juego:unirse, contra otro igual en 127.0.0.1, con las hojas del menú: de la sala a jugar
			await _jugar_en_red(que.get_slice(":", 1) == "crear")
			continue
		if que.begins_with("red:"):
			var m := i.menu
			var cual := que.get_slice(":", 1)
			if cual == "entrada" or cual == "crear":
				m.abrir("multijugador")
				if cual == "crear":
					m.abrir("red_crear")
			elif cual == "opciones":
				m.abrir("red_opciones")
			else:
				m.abrir("multijugador")
				if cual == "anfitrion":
					m.abrir("red_crear")
					m.red._crear()
				else:
					m.abrir("red_unirse")
					await _cuadros(6)
					if cual != "lista":
						m.red.elegida = 2 if cual == "clave" else 1
						m.red._unirse()
			await _cuadros(14)
			await _guardar(que.replace(":", "-"))
			continue
		if que.begins_with("idioma:"):         # los que siguen, en ése
			i.poner_idioma(que.get_slice(":", 1), false)
			continue
		if que == "en_rojo":                   # la barra con el dinero y la comida que no alcanzan
			i.barra._desde = -9.0
			i.barra._valor("comida", 312, -840)
			i.barra._valor("tesoro", -1250, -4300)
			i.barra._valor("reputacion", -18, -6)
			await _cuadros(4)
			await _guardar(que)
			continue
		if que.begins_with("mapa"):            # mapa0 a mapa2: aprieta ese globo del minimapa
			await apretar(que, que)
			await mover(get_viewport().get_visible_rect().size / 2.0)
			await _cuadros(12)
			await _guardar(que + ("b" if i.minimapa.en_el_suelo else ""))
			continue
		if que.begins_with("cartel:"):         # cartel:nadie_adentro, el aviso del medio con ese texto
			i.avisos.decir(sim.texto(que.get_slice(":", 1)), false, TemaInterfaz.ROJO)
			await _cuadros(4)
			await _guardar(que.replace(":", "-"))
			i.avisos.callar()
			continue
		if que.begins_with("ayuda:"):          # ayuda:clave, el recuadro de ese botón
			var b := buscar(que.trim_prefix("ayuda:"))
			if b:
				await mover(b.get_global_rect().get_center() - Vector2(2, 0))
				await mover(b.get_global_rect().get_center())
				await get_tree().create_timer(1.2).timeout
				await _guardar("ayuda-" + que.get_slice(":", 1))
				await mover(get_viewport().get_visible_rect().size / 2.0)
			else:
				printerr("no hay un botón ", que)
			continue
		if que.begins_with("encima:") or que.begins_with("apretado:"):      # encima:clave, con el mouse encima; apretado:clave, sin soltarlo, y después se suelta afuera: no da la orden
			var b := buscar(que.get_slice(":", 1) if que.count(":") == 1 else que.substr(que.find(":") + 1))
			if b == null:
				printerr("no hay un botón ", que)
				continue
			var medio := b.get_global_rect().get_center()
			await mover(medio)
			if que.begins_with("apretado:"):
				_boton(medio, MOUSE_BUTTON_LEFT, true)
			await _cuadros(3)
			await _guardar(que.replace(":", "-"))
			var afuera := get_viewport().get_visible_rect().size / 2.0
			await mover(afuera, MOUSE_BUTTON_MASK_LEFT if que.begins_with("apretado:") else 0)
			if que.begins_with("apretado:"):
				_boton(afuera, MOUSE_BUTTON_LEFT, false)
			continue
		if que.begins_with("raton:"):          # raton:1300:600:NOMBRE, con el mouse en ese punto de la pantalla
			await mover(Vector2(int(que.get_slice(":", 1)), int(que.get_slice(":", 2))))
			await _cuadros(8)
			await _guardar(que.get_slice(":", 3))
			continue
		if que == "cola":                      # pide que se entrenen unos cuantos en el pueblo elegido
			var pide := 0
			for f: PackedInt32Array in i.panel.acciones.get(Simulacion.ORDEN_ENTRENAR, []):
				if f[Simulacion.ACCION_MOTIVO] == 0 and pide < 3:
					pide += 1
					i.dar(Simulacion.ORDEN_ENTRENAR, f.slice(1, 6))
					i.dar(Simulacion.ORDEN_ENTRENAR, f.slice(1, 6))
			sim.aplicar()
			i.foto()
			i.panel.abrir("")
			i.panel.ensuciar()
			await _cuadros(14)
			await _guardar(que)
			continue
		if que.begins_with("bajar:"):          # bajar:NOMBRE, hasta el final de lo que esté abierto y tenga con qué
			for corre: ScrollContainer in [i.reportes._corre, i.avisos._corre, i.panel._corre]:
				if corre.is_visible_in_tree():
					corre.scroll_vertical = 100000
			await _cuadros(6)
			await _guardar(que.trim_prefix("bajar:"))
			continue
		if que.begins_with("informe:"):        # informe:4, y queda abierto
			i.reportes.cerrar()
			i.reportes.abrir(int(que.get_slice(":", 1)))
			await _cuadros(8)
			continue
		if que.begins_with("memoria:"):        # la de la placa que ocupan las texturas
			await _cuadros(30)
			print("MEMORIA %s %.2f MB" % [que, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576.0])
			continue
		if que.begins_with("calidad:"):        # calidad:baja, como desde el menú, con la partida abierta
			p.nitidez.elegir(que.get_slice(":", 1), false)
			await _cuadros(30)
			continue
		if que.begins_with("clic:"):           # clic:CLAVE, sin foto
			await apretar(que.trim_prefix("clic:"), que)
			await _cuadros(12)
			continue
		if que == "cerrar":                    # el informe que un «+» dejó abierto
			i.reportes.cerrar()
			continue
		if que.begins_with("foto:"):           # foto:NOMBRE, medio segundo después y sin tocar nada
			await get_tree().create_timer(0.5).timeout
			await _guardar(que.trim_prefix("foto:"))
			continue
		if que.begins_with("vivo:"):           # vivo:4: el retrato de ese tipo de unidad, soldado, pasa a ser uno que se mueve. Lo muestran los que siguen
			_retrato_vivo(int(que.get_slice(":", 1)))
			i.panel.ensuciar()
			await _cuadros(12)
			continue
		if que.begins_with("nace:"):           # nace:e12, los tres primeros cuadros del panel, sin nada elegido antes
			i.eleccion.vaciar()
			await _cuadros(12)
			i.eleccion.elegir(que.substr(5, 1), [i.indice.id_de(que.substr(5, 1), int(que.substr(6)))] as Array[int])
			for k in 3:
				await _guardar("%s-%d" % [que.replace(":", "-"), k])
			continue
		if que == "registro":                  # todas las noticias, F9
			i.avisos.abrir_registro()
			await _cuadros(75)                 # se rehacen una vez por segundo
			await _guardar(que)
			i.avisos.abrir_registro()
			await _cuadros(75)
			continue
		if que.begins_with("pagina"):          # de la lección que se está jugando
			i.leccion.pasar(int(que.substr(6)))
			await _cuadros(6)
			await _guardar(que)
			continue
		if que.begins_with("reporte"):         # reporte2, reporte1:hablar:5 (qué parte y de qué reino)
			i.reportes.cerrar()
			i.reportes.abrir(int(que.get_slice(":", 0).substr(7)))
			i.reportes.reino = int(que.get_slice(":", 2))
			i.reportes.parte = que.get_slice(":", 1) if ":" in que else "datos"
			i.reportes.armar()
			await _cuadros(8)
			await _guardar(que.replace(":", "-"))
			i.reportes.cerrar()
			continue
		var ids: Array[int] = []
		for r in que.get_slice(":", 0).split("+"):
			var id := i.indice.id_de(r.left(1), int(r.substr(1)))
			if i.indice.esta(id):              # u1+u2+...: las que se vean
				ids.append(id)
		if ids.is_empty():
			printerr("no está a la vista: ", que)
			continue
		i.eleccion.elegir(que.left(1), ids)
		if not p.argumentos.has("camara"):
			i.ir_a(ids[0])
		if que.contains(":"):
			i.panel.abrir(que.get_slice(":", 1))
		await _cuadros(12)
		if carpeta:
			await _guardar(que.replace(":", "-"))
	if carpeta:
		Entidades3D.salir(get_tree())
