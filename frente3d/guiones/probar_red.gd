# Juega una partida en red con otro juego igual a éste, de los menús al final: ./sk probar red abre los dos y compara lo que pasó en cada uno.
#   --red=crear o la dirección del otro   --carpeta=DÓNDE (partes.tsv y las capturas)   --hasta=PASOS   --velocidad_red=60   --fotos=1
# GPL-3.0-or-later. Parte de 7k-moderno.
extends Node

const LIMITE := 60000      # milisegundos para llegar a empezar, o entre un paso y otro

var p: Partida3D
var sim: Simulacion
var creo := false
var fallas := 0
var hasta := 600
var carpeta := ""
var _azar := RandomNumberGenerator.new()


func _ready() -> void:
	p = get_parent()
	sim = p.sim
	creo = p.argumentos.red == "crear"
	hasta = int(p.argumentos.get("hasta", "600"))
	carpeta = p.argumentos.carpeta
	_azar.seed = 7 if creo else 8
	_jugar.call_deferred()


func _bien(que: bool, dice: String) -> void:
	if not que:
		fallas += 1
		print("FALLA ", dice)


func _salir() -> void:
	print("RED %s fallas=%d" % ["bien" if fallas == 0 else "mal", fallas])
	Entidades3D.salir(get_tree(), 1 if fallas else 0)


func _foto(nombre: String) -> void:
	if p.argumentos.has("fotos"):
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(carpeta.path_join(nombre + ".png"))


func _cuadros(n: int) -> void:
	for k in n:
		await get_tree().process_frame


# Un clic de verdad, en el botón o el renglón de ese nombre
func _clic(cual: String) -> void:
	var m := p.interfaz.menu
	await _cuadros(3)
	var c := m.piedra.find_child(cual, false, false) as Control
	if not c or not c.is_visible_in_tree():
		return _bien(false, "no está el botón «%s» en «%s»" % [cual, m.hoja])
	var donde := c.get_global_rect().get_center() * p.interfaz.escala
	var va := InputEventMouseMotion.new()
	va.position = donde
	va.global_position = donde
	Input.parse_input_event(va)
	await _cuadros(2)
	for apretado: bool in [true, false]:
		var e := InputEventMouseButton.new()
		e.button_index = MOUSE_BUTTON_LEFT
		e.pressed = apretado
		e.position = donde
		e.global_position = donde
		Input.parse_input_event(e)
		await _cuadros(1)
	await _cuadros(2)


func _escribir(campo: String, que: String) -> void:
	await _cuadros(2)
	var c := p.interfaz.menu.piedra._hay["campo_" + campo].pieza as CampoInterfaz
	c.text = que
	c.text_changed.emit(que)


func _hasta(que: Callable, dice: String) -> bool:
	var desde := Time.get_ticks_msec()
	while not que.call():
		await get_tree().process_frame
		if Time.get_ticks_msec() - desde > LIMITE:
			_bien(false, dice + ": " + sim.red_sala())
			return false
	return true


# Por los menús, con clics: crear con contraseña, unirse con una equivocada y después la buena, el pueblo, hablar, y a empezar
func _jugar() -> void:
	var m := p.interfaz.menu
	var red := m.red
	red.de_prueba = {"config": carpeta, "partes": carpeta.path_join("partes.tsv"), "cuadros": hasta}
	m.abrir("portada")
	await _clic("multijugador")
	await _escribir("tu_nombre", "Ana" if creo else "Beto")
	if not creo:
		m.nueva.ajustes.pueblos = 7 if m.nueva.ajustes.pueblos != 7 else 15      # otras que las de quien la creó
	var mios := m.nueva.ajustes.duplicate()
	await _foto("entrada")
	await _clic("red_crear" if creo else "red_unirse")
	if creo:
		await _escribir("nombre_partida", "La de Ana")
		await _escribir("clave", "pepe")
		await _foto("crear")
		await _clic("crear")
	else:
		await _escribir("direccion", p.argumentos.red)
		await _foto("unirse")
		await _clic("unirse")
		if not await _hasta(func() -> bool: return red.motivo == "clave", "no pidió la contraseña"):
			return _salir()
		await _escribir("clave", "otra")
		await _clic("unirse")
		await _cuadros(30)
		if not await _hasta(func() -> bool: return red.motivo == "clave", "con la equivocada no la volvió a pedir"):
			return _salir()
		await _foto("clave")
		await _escribir("clave", "pepe")
		await _clic("unirse")
	if not await _hasta(func() -> bool: return m.hoja == "red_sala" and red.jugadores.size() == 2, "no llegó a la sala con el otro"):
		return _salir()
	await _clic("raza%d" % (3 if creo else 7))
	await _hasta(func() -> bool: return m.nueva.raza == (3 if creo else 7), "no quedó el pueblo elegido")
	await _escribir("decir", "¡Hola, soy " + ("Ana" if creo else "Beto") + "!")
	red._decir()
	if not await _hasta(func() -> bool: return red.charla.size() == 2, "no llegó lo que dijo el otro"):
		return _salir()
	_bien((m.nueva.ajustes == mios) == creo, "en la sala se tienen que ver las opciones de quien la creó")
	await _clic("listo")
	if creo:
		await _hasta(func() -> bool: return red.puedo_empezar, "el otro no está listo")
		await _foto("sala")
		await _clic("comenzar")
	else:
		await _foto("sala")
	if not await _hasta(func() -> bool: return p.hay_partida and not m.empieza, "no empezó, " + sim.error()):
		return _salir()
	await _cuadros(2)
	_bien(m.nueva.ajustes == mios, "las opciones propias no volvieron")
	_bien(p.en_red and p.sigue and not m.visible, "tenía que estar jugando")
	_bien(sim.estado().velocidad > 0, "empezó en pausa")
	if creo:
		p.poner_velocidad(int(p.argumentos.get("velocidad_red", "60")))
	var antes := p.pasos
	var quieto := Time.get_ticks_msec()
	var hechas := {}
	while p.sigue:
		await get_tree().process_frame
		if Time.get_ticks_msec() - quieto > LIMITE:
			_bien(false, "nadie avanza: " + sim.red_aviso())
			break
		if p.pasos == antes:
			continue
		quieto = Time.get_ticks_msec()
		if p.pasos / 20 != antes / 20:
			_mandar()
		antes = p.pasos
		if creo and p.pasos > hasta / 4 and not hechas.has("pausa"):
			hechas.pausa = true
			await _en_pausa()
		if p.pasos > hasta / 2 and not hechas.has("menu"):      # el menú no la para
			hechas.menu = true
			p.interfaz.menu.abrir()
			var van := p.pasos
			for k in 300:
				await get_tree().process_frame
				if p.pasos > van + 5:
					break
			_bien(p.pasos > van, "el menú la paró")
			await _foto("menu")
			p.interfaz.menu.cerrar()
		if p.pasos > hasta * 3 / 4 and not hechas.has("foto"):
			hechas.foto = true
			await _foto("jugando")
	_bien(sim.error() == "", sim.error())
	print("RED pasos=%d cuadro=%d" % [p.pasos, sim.estado().cuadro])
	p.dejar()
	_salir()


# Quien la creó la para, y el otro también se para: lo dice la velocidad del suyo
func _en_pausa() -> void:
	var habia := p.velocidad
	p.poner_velocidad(0)
	var van := p.pasos
	for k in 60:
		await get_tree().process_frame
	_bien(p.pasos == van and p.velocidad == 0, "anduvo en pausa")
	await _foto("pausa")
	p.poner_velocidad(0)
	_bien(p.velocidad == habia, "al sacar la pausa quedó en %d" % p.velocidad)


# A pasear, y a pedirle cosas al otro: órdenes de verdad, de las que da el mouse
func _mandar() -> void:
	var mias := PackedInt32Array()
	var donde := Vector2i(100, 100)
	var u := p.interfaz.indice.unidades
	for k in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
		if u[k + Simulacion.UNIDAD_PROPIA]:
			mias.append(u[k + Simulacion.UNIDAD_RECNO])
			donde = Vector2i(u[k + Simulacion.UNIDAD_X], u[k + Simulacion.UNIDAD_Y]) / 32
	if mias.is_empty():
		return
	var a := (donde + Vector2i(_azar.randi_range(-12, 12), _azar.randi_range(-12, 12))).clamp(Vector2i.ZERO, Vector2i(199, 199))
	sim.ordenar(Simulacion.ORDEN_MOVER, PackedInt32Array([mias[_azar.randi() % mias.size()]]), PackedInt32Array([a.x, a.y]))
