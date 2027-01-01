# Juega una partida en red con otro juego igual a éste, de los menús al final: ./sk probar red abre los dos y compara lo que pasó en cada uno.
#   --red=crear, unirse o mirar, con --sala=ws://127.0.0.1:PUERTO/sala --nombre=LA_PARTIDA: lo mismo por Internet, contra un servidor de esta PC (./sk probar internet)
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
var _dichos: Array[String] = []
var _azar := RandomNumberGenerator.new()


func _ready() -> void:
	p = get_parent()
	sim = p.sim
	creo = p.argumentos.red == "crear"
	hasta = int(p.argumentos.get("hasta", "600"))
	carpeta = p.argumentos.carpeta
	_azar.seed = 7 if creo else 8
	_jugar.call_deferred()


# Lo que le tiene que avisar a quien no cambió la velocidad
func _process(_d: float) -> void:
	if p and p._armando and p.argumentos.has("tarda"):      # como una PC lenta: los demás ya juegan cuando todavía arma el mundo
		OS.delay_msec(60)
	if _dichos and p.interfaz.avisos._cartel.visible and p.interfaz.avisos._dice.text in _dichos:
		_dichos.erase(p.interfaz.avisos._dice.text)
		_foto("aviso_%d" % _dichos.size())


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


func _perilla(cual: String, v: int) -> void:
	(p.interfaz.menu.piedra._hay[cual].pieza as PerillaMenu).ajustar(v - 1)


func _hasta(que: Callable, dice: String, limite := LIMITE) -> bool:
	var desde := Time.get_ticks_msec()
	while not que.call():
		await get_tree().process_frame
		if Time.get_ticks_msec() - desde > limite:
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
	if p.argumentos.has("sala"):
		await _por_internet()
		return
	await _escribir("tu_nombre", "Ana" if creo else "Beto")
	if not creo:
		m.nueva.ajustes.pueblos = 7 if m.nueva.ajustes.pueblos != 7 else 15      # otras que las de quien la creó
	var mios := m.nueva.ajustes.duplicate()
	await _foto("entrada")
	await _clic("red_crear" if creo else "red_unirse")
	if creo:
		await _escribir("nombre_partida", "La de Ana")
		await _escribir("clave", "pepe")
		await _clic("cambia_velocidad")
		_perilla("velocidad_fija", 7)
		await _foto("crear_fija")
		await _clic("cambia_velocidad")
		_perilla("velocidad_a", 1)
		_bien(red.velocidad_de == 1 and red.velocidad_a == 1, "la más rápida no empuja a la más lenta")
		_perilla("velocidad_de", 3)
		_perilla("velocidad_a", 9)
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
	if not creo:
		_dichos = [sim.texto("red_velocidad_puso") % ["Ana", 9], sim.texto("red_velocidad_paro") % "Ana", sim.texto("red_velocidad_siguio") % "Ana"]
	await _hasta(func() -> bool: return red.velocidades == Vector2i(3, 9), "no dice entre qué velocidades se puede cambiar")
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
		var era := p.velocidad
		p.poner_velocidad(Partida3D.VELOCIDADES[2])
		_bien(p.velocidad == era and p.interfaz.avisos._dice.text == sim.texto("red_velocidad_fuera") % [3, 9], "se pudo ir más lento de lo que se eligió, o no dijo por qué no")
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
	_bien(_dichos.is_empty(), "no avisó que el otro cambió la velocidad: faltó %s" % [_dichos])
	_bien(sim.error() == "", sim.error())
	print("RED pasos=%d cuadro=%d" % [p.pasos, sim.estado().get("cuadro", -1)])
	p.dejar()
	_salir()


# De los menús al final, por el servidor. Quien mira espera a que empiece, entra sin contraseña y no puede tocar nada
func _por_internet() -> void:
	var m := p.interfaz.menu
	var red := m.red
	var como: String = p.argumentos.red
	var nombre: String = p.argumentos.nombre
	var abierta: bool = p.argumentos.has("abierta")      # quien la creó empieza sin nadie más, y los otros entran después
	var tarde := como == "entrar"
	await _escribir("tu_nombre", {"crear": "Ana", "unirse": "Beto"}.get(como, "Caro"))
	await _foto("entrada")
	await _clic("red_internet")
	if not await _hasta(func() -> bool: return red.internet and red.internet.estado() == Internet.EN_LA_SALA, "no se conectó con el servidor"):
		return _salir()
	var esta := func() -> Dictionary:
		for s: Dictionary in red.salas:
			if s.nombre == nombre:
				return s
		return {}
	if creo:
		await _foto("sin_partidas")
		if p.argumentos.has("fotos"):
			await _cuadros(90)
			await _foto("sin_partidas2")
		await _clic("crear")
		await _escribir("nombre_partida", nombre)
		await _escribir("clave", "pepe")
		_perilla("velocidad_de", 3)
		if abierta:
			await _clic("dejar_abierta")
		await _foto("crear")
		await _clic("crear")
	else:
		if not await _hasta(func() -> bool: return not esta.call().is_empty() and esta.call().empezo == (como == "mirar" or tarde) and (not tarde or esta.call().lugares != null), "no apareció la partida"):
			print("RED hay: ", red.salas)
			return _salir()
		await _clic_en_la_lista("sala_" + str(esta.call().id))
		await _foto("lista")
		await _clic("unirse" if tarde else como)
		if como != "mirar":
			await _hasta(func() -> bool: return red.pide_clave, "no pidió la contraseña")
			await _escribir("clave", "otra")
			await _clic("unirse")
			await _hasta(func() -> bool: return m._aviso == sim.texto("red_no_clave"), "no dijo que la contraseña está mal")
			if tarde:
				await _clic("raza5")
			await _foto("clave")
			await _escribir("clave", "pepe")
			await _clic("unirse")
	if como != "mirar" and not tarde:
		if not await _hasta(func() -> bool: return m.hoja == "red_sala" and red.jugadores.size() == (1 if abierta else 2), "no llegó a la sala con el otro"):
			return _salir()
		await _hasta(func() -> bool: return red.velocidades == Vector2i(3, 9), "no dice entre qué velocidades se puede cambiar")
		await _escribir("decir", "Hola")
		red._decir()
		await _hasta(func() -> bool: return red.charla.size() == (1 if abierta else 2), "no llegó lo que dijo el otro")
		await _clic("listo")
		if creo:
			await _hasta(func() -> bool: return red.puedo_empezar, "el otro no está listo")
			await _foto("sala")
			await _clic("comenzar")
	if not creo and not tarde and not abierta:
		_dichos = [sim.texto("red_velocidad_puso") % ["Ana", 9]]
	var pidio := Time.get_ticks_msec()
	if tarde and p.argumentos.has("se_van"):      # se va el único que jugaba, antes de que surja el reino de éste: tiene que volver al menú, y decir por qué
		await _hasta(func() -> bool: return m.empieza, "no empezó")
		FileAccess.open(carpeta.get_base_dir().path_join("ya_entra"), FileAccess.WRITE).close()
		await _hasta(func() -> bool: return not m.empieza and m.visible and m.hoja == "multijugador" and m._aviso == sim.texto("red_no_esta"), "no volvió al menú, o no dijo que ya no está", 8000)
		print("RED dice: ", m._aviso, " en ", m.hoja)
		print("RED bien fallas=0" if fallas == 0 else "RED mal")
		return Entidades3D.salir(get_tree(), 1 if fallas else 5)
	if tarde:
		await _hasta(func() -> bool: return m.empieza, "no empezó")
		await _foto("repasa")
		await _hasta(func() -> bool: return sim.red_entrada() > Simulacion.ENTRA_REPASA, "no la alcanzó")
		print("RED la alcanzó a los %d ms, en el cuadro %d" % [Time.get_ticks_msec() - pidio, sim.estado().get("cuadro", -1)])
		await _hasta(func() -> bool: return p.hay_partida and not p.preparando, "no armó el mundo")
		print("RED armó el mundo a los %d ms, en el cuadro %d, y le faltan %d" % [Time.get_ticks_msec() - pidio, sim.estado().get("cuadro", -1), sim.red_faltan()])
	if not await _hasta(func() -> bool: return p.hay_partida and not m.empieza, "no empezó, " + sim.error(), LIMITE * (4 if como == "mirar" else 1)):          # quien mira espera el atraso del servidor
		return _salir()
	await _cuadros(2)
	_bien(p.en_red and p.sigue and not m.visible and p.internet != null and p.se_mira == (como == "mirar"), "tenía que estar en la partida")
	_bien((p.interfaz.indice.jugador == 0) == p.se_mira, "el reino propio")
	if tarde:
		_bien(p.camara.ancho > 0 and sim.red_entrada() == 0 and not p.entra, "no surgió")
		_bien(p.interfaz.indice.reino(p.interfaz.indice.jugador, Simulacion.REINO_RAZA) == 5, "no es del pueblo que eligió")
		print("RED surgió en el paso %d, a los %d ms de pedirlo, a %d pasos de los demás" % [sim.estado().get("cuadro", -1), Time.get_ticks_msec() - pidio, sim.red_faltan()])
		await _cuadros(60)
		await _foto("surgio")
	if creo:
		p.poner_velocidad(int(p.argumentos.get("velocidad_red", "60")))
	var se_apuro := false
	var antes := p.pasos
	var quieto := Time.get_ticks_msec()
	while p.sigue and not (creo and p.argumentos.has("se_van") and FileAccess.file_exists(carpeta.get_base_dir().path_join("ya_entra"))):
		await get_tree().process_frame
		se_apuro = se_apuro or p._se_apura
		if Time.get_ticks_msec() - quieto > LIMITE:
			_bien(false, "nadie avanza: " + sim.red_aviso())
			break
		if p.pasos == antes:
			continue
		quieto = Time.get_ticks_msec()
		if p.pasos / 20 != antes / 20:
			if p.se_mira and p.sigue:
				var v := p.velocidad
				p.poner_velocidad(0)
				_bien(p.velocidad == v and v > 0, "quien mira la paró: %d y %d, paso %d" % [v, p.velocidad, p.pasos])
				_bien(sim.ordenar(Simulacion.ORDEN_RETIRARSE, PackedInt32Array(), PackedInt32Array()) != 0, "quien mira pudo mandar")
			elif not p.se_mira:
				_mandar()
		if antes < hasta / 2 and p.pasos >= hasta / 2:
			await _foto("jugando")
		antes = p.pasos
	_bien(_dichos.is_empty(), "no avisó que el otro cambió la velocidad")
	_bien(sim.error() == "", sim.error())
	print("RED pasos=%d cuadro=%d se_apuro=%s" % [p.pasos, sim.estado().cuadro, se_apuro])
	p.dejar()
	_salir()


func _clic_en_la_lista(cual: String) -> void:
	await _cuadros(3)
	var hay := p.interfaz.menu.piedra.find_children(cual, "", true, false)
	if hay.is_empty():
		return _bien(false, "no está «%s» en la lista" % cual)
	var c: Control = hay[0]
	for apretado: bool in [true, false]:
		var e := InputEventMouseButton.new()
		e.button_index = MOUSE_BUTTON_LEFT
		e.pressed = apretado
		e.position = c.get_global_rect().get_center() * p.interfaz.escala
		e.global_position = e.position
		Input.parse_input_event(e)
		await _cuadros(2)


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
