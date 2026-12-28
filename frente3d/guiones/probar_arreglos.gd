# Lo que estorbaba al jugar (G-101), con el mouse: la cola de un pueblo se ve al volver a elegirlo; en una posada, el clic en alguien muestra lo suyo y contratar
# es otro botón; un dato de alguien que está en un edificio se muestra en todos los demás (G-102); y una propuesta contestada se va de la pantalla en el momento, a cualquier velocidad. Mide también cuánto tarda cada parte.
# La corre probar_mouse.gd con --solo=arreglos: ./sk probar jugar3d. GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

const PUEBLO := 32
const POSADA := 50
const FUERTE := 44
const ESPERA := 3              # cuadros: lo más que puede tardar algo que se ve «en el momento»

var m                          # probar_mouse.gd
var p: Partida3D
var i: Interfaz3D
var sim: Simulacion


func _init(probador: Node) -> void:
	m = probador
	p = m.p
	i = m.i
	sim = m.sim


func correr() -> void:
	await m.con_tamano()
	var ejemplo := p.archivo
	if p.argumentos.has("cuanto"):         # sin --fijo: con el reloj de verdad
		await _cuanto(ejemplo)
		return
	await _la_cola()
	await _abrir(ejemplo)
	await _la_posada()
	await _abrir(ejemplo)
	await _la_posada(true)
	await _abrir(ejemplo)
	await _doble_clic()
	for v: int in [0, 3, 12, 24, Partida3D.SIN_LIMITE]:
		await _abrir(ejemplo)
		await _la_propuesta(v)
	await _abrir(ejemplo)
	await _con_la_tecla()
	await _abrir(ejemplo)
	await _las_estadisticas()
	await _la_ayuda(ejemplo)


func _abrir(ruta: String) -> void:
	await p.elegir({"partida": ruta})
	p.pasos_por_cuadro = 1
	await m._cuadros(4)


# ---------- la ayuda de abajo: una vez por jugador, y no en cada carga

func _la_ayuda(ejemplo: String) -> void:
	i._ayuda_vista = false
	await _abrir(ejemplo)
	m.comprobar(i._ayuda.visible, "a quien juega por primera vez le sale la ayuda")
	await _abrir(ejemplo)
	m.comprobar(i._ayuda.visible, "si cargó otra enseguida, sin tocar nada, todavía le sale")
	i.anotar_orden()
	await m._cuadros(4)
	m.comprobar(i._ayuda.visible, "con la primera orden queda")
	i.anotar_orden()
	i.anotar_orden()
	await m._cuadros(4)
	m.comprobar(not i._ayuda.visible, "con la tercera se va")
	await _abrir(ejemplo)
	m.comprobar(not i._ayuda.visible, "y al cargar otra partida no vuelve")
	i._ayuda_vista = false
	await _abrir(ejemplo)
	i.dibujar(Interfaz3D.RATO_DE_LA_AYUDA + 1.0)
	await _abrir(ejemplo)
	m.comprobar(not i._ayuda.visible, "tampoco si la tuvo un rato a la vista sin dar órdenes")
	if OS.get_environment("XDG_DATA_HOME"):      # sólo con una carpeta de datos aparte: el archivo es de quien juega
		var antes := i._ayuda_anotada()
		i._anotar_la_ayuda()
		m.comprobar(not antes and i._ayuda_anotada(), "queda anotado para la próxima vez que se abra el juego")


# ---------- la cola de un pueblo

# Los que esperan, sin el que se está entrenando: "etnia · oficio" -> cuántos
func _esperan() -> Dictionary:
	var hay := {}
	for c: PackedInt32Array in m.filas(sim.cola("p", PUEBLO), Simulacion.ENCOLA_CAMPOS):
		if not c[Simulacion.ENCOLA_EN_MARCHA]:
			var que := GenteInterfaz.con_etnia(i, c[Simulacion.ENCOLA_RAZA], sim.nombre("h", c[Simulacion.ENCOLA_TIPO]))
			hay[que] = hay.get(que, 0) + 1
	return hay


# Los renglones del panel, y sólo lo que entra en la pantalla: [rótulo, valor]
func _renglones() -> Array:
	var caja: Rect2 = i.panel._corre.get_global_rect().grow(1.0)
	return i.panel.find_children("*", "HBoxContainer", true, false).filter(func(h: Control) -> bool:
		return h is PiezasInterfaz.Renglon and h.is_visible_in_tree() and caja.encloses(h.get_global_rect())).map(func(h: Node) -> Array: return [h.get_child(0).text, h.get_child(1).text])


func _se_ve_la_cola(cuando: String) -> void:
	await m._cuadros(12)
	var hay := _esperan()
	var ve := _renglones()
	var faltan := hay.keys().filter(func(que: String) -> bool: return not [que, str(hay[que])] in ve)
	m.comprobar(hay.size() > 1 and faltan.is_empty(), "%s, se ve quiénes esperan para entrenarse: %s%s" % [cuando, hay, "" if faltan.is_empty() else ". Faltan %s" % [faltan]])


func _la_cola() -> void:
	await m._tocar("p", PUEBLO)
	await m._pausa(true)
	await m.apretar("entrenar", "entrenar")
	for oficio: int in [m.CONSTRUCCION, m.CONSTRUCCION, m.LIDERAZGO, m.LIDERAZGO, m.LIDERAZGO, m.CONSTRUCCION]:
		await m.apretar("%d:%d,%d" % [Simulacion.ORDEN_ENTRENAR, PUEBLO, oficio], "uno más")
	await m._tocar("e", FUERTE)
	await m._tocar("p", PUEBLO)
	await _se_ve_la_cola("en pausa, antes de que empiece ninguno, al volver al pueblo")
	await m._pausa(false)
	p.pasos_por_cuadro = 1
	await m.esperar(func() -> bool: return sim.cola("p", PUEBLO)[Simulacion.ENCOLA_EN_MARCHA] == 1, 100, "empezó el primero")
	await m._pausa(true)
	await m._tocar("e", FUERTE)
	await m._tocar("p", PUEBLO)
	await _se_ve_la_cola("con uno entrenándose, al volver al pueblo")
	await m.apretar("entrenar", "entrenar")
	await m._cuadros(12)
	var dicen := [m.CONSTRUCCION, m.LIDERAZGO].map(func(oficio: int) -> String: return (m.buscar("%d:%d,%d" % [Simulacion.ORDEN_ENTRENAR, PUEBLO, oficio]) as BotonInterfaz)._extra.text)
	m.comprobar(dicen == ["3", "3"], "en «Entrenar», el número cuenta también al que está en marcha: %s" % [dicen])
	await m.apretar("volver", "volver")
	await m._guardar("la-cola")
	await m._pausa(false)


# ---------- la posada

func _gente() -> Array:            # sin el lugar, que cambia cuando alguien se va
	return m.filas(sim.contratables(POSADA), Simulacion.CONTRATABLE_CAMPOS).map(func(c: PackedInt32Array) -> PackedInt32Array: return c.slice(1))


func _fila_de(quien: PackedInt32Array) -> BotonInterfaz:
	var lista := i.panel.find_child("contratables", true, false)
	var dice := GenteInterfaz.contratable(i, quien[Simulacion.CONTRATABLE_RAZA - 1], quien[Simulacion.CONTRATABLE_OFICIO - 1], quien[Simulacion.CONTRATABLE_NIVEL - 1], quien[Simulacion.CONTRATABLE_COMBATE - 1])
	for b: BotonInterfaz in lista.get_children() if lista else []:
		if b.modulate.a > 0.0 and b._texto.text == dice and b._extra.text == TemaInterfaz.plata(quien[Simulacion.CONTRATABLE_COSTO - 1]):
			return b
	return null


func _la_posada(con_la_r := false) -> void:
	await m._tocar("e", POSADA)
	await m._pausa(true)
	await m._cuadros(12)
	var antes := _gente()
	if not m.comprobar(antes.size() > 1, "en la posada esperan %d" % antes.size()):
		return
	for quien: PackedInt32Array in [antes[1], antes[0], antes[1]]:
		var b := _fila_de(quien)
		if not m.comprobar(b != null, "está su renglón"):
			return
		await m._traer(b)
		await m.clic(b.get_global_rect().get_center())
		await m._cuadros(12)
		if not m.comprobar(_gente() == antes, "un clic en alguien de la posada no lo contrata"):
			return
		var ve := _renglones()
		var suyo := [[sim.texto("combate"), str(quien[Simulacion.CONTRATABLE_COMBATE - 1])], [sim.nombre("h", quien[Simulacion.CONTRATABLE_OFICIO - 1]), str(quien[Simulacion.CONTRATABLE_NIVEL - 1])]]
		m.comprobar(suyo.all(func(r: Array) -> bool: return r in ve) and _fila_de(quien).button_pressed, "y muestra lo suyo: %s" % [suyo])
	await m._guardar("la-posada")
	if con_la_r:
		await m._tecla(KEY_R)
	else:
		await m.apretar("%d:" % Simulacion.ORDEN_CONTRATAR, "contratar")
	await m._cuadros(4)
	var quedan := antes.duplicate()
	quedan.remove_at(1)
	m.comprobar(_gente() == quedan, "%s se lleva al que se eligió, y a nadie más" % ("la R" if con_la_r else "«Contratar»"))


# Al irse el contratado, el que sigue queda elegido y «Contratar» sigue debajo del mouse: a ése nadie lo eligió
func _doble_clic() -> void:
	for velocidad: int in [3, 24]:
		await _abrir(p.archivo)
		await m._tocar("e", POSADA)
		p.poner_velocidad(velocidad)
		await m._cuadros(12)
		var antes := _gente()
		var b: Control = m.buscar("%d:" % Simulacion.ORDEN_CONTRATAR)
		if not m.comprobar(b != null and antes.size() > 1, "hay dos a quienes contratar"):
			return
		await m._traer(b)
		await m.doble_clic(b.get_global_rect().get_center())
		await m._cuadros(40)
		m.comprobar(antes.filter(func(q: PackedInt32Array) -> bool: return not q in _gente()).size() == 1, "con un doble clic en «Contratar», a velocidad %d, se contrata a uno solo" % velocidad)


# ---------- una propuesta

func _tarjeta(cual: int) -> Control:
	return i.avisos.find_child("propuesta%d" % cual, true, false)


func _espera_respuesta(cual: int) -> bool:
	return cual in m.filas(sim.mensajes(), Simulacion.MENSAJE_CAMPOS).map(func(f: PackedInt32Array) -> int: return f[Simulacion.MENSAJE_RECNO])


# Contesta la que haya. Devuelve [cuadros, pasos, milisegundos] desde que el botón hace lo suyo hasta que la orden entró, hasta que la tarjeta se fue y hasta que
# avisa. "peor": que el próximo paso no caiga en ese mismo cuadro, que es lo que pasa casi siempre
func _contestar(velocidad: int, peor: bool) -> Dictionary:
	if p.velocidad != velocidad:
		p.poner_velocidad(velocidad)
	i.avisos.ensuciar()
	await m._cuadros(20)
	var hay := sim.mensajes()
	if not m.comprobar(hay.size() > 0, "alguien espera respuesta"):
		return {}
	var cual := hay[Simulacion.MENSAJE_RECNO]
	var b: Button = m.buscar("contestar%d_1" % cual)
	if b == null or b.disabled:            # si no tiene con qué, no se puede aceptar
		b = m.buscar("contestar%d_0" % cual)
	if not m.comprobar(b != null, "está el botón para contestar"):
		return {}
	var sale := []
	b.pressed.connect(func() -> void:
		sale.append_array([Engine.get_process_frames(), p.pasos, Time.get_ticks_usec() / 1000.0])
		if peor:
			p._acumulado = 0.0)
	await m.clic(b.get_global_rect().get_center())
	var r := {"cual": cual}
	for k in 200:
		var ahora := [Engine.get_process_frames() - sale[0], p.pasos - sale[1], Time.get_ticks_usec() / 1000.0 - sale[2]]
		if not r.has("entro") and not _espera_respuesta(cual):
			r.entro = ahora
		if not r.has("fue") and _tarjeta(cual) == null:
			r.fue = ahora
		if not r.has("dice") and i.avisos._cartel.visible and i.avisos._dice.text == sim.texto("mensaje_enviado"):
			r.dice = ahora
		if r.has("entro") and r.has("fue"):
			break
		await p.get_tree().process_frame
	return r


func _dicho(d: Array) -> String:
	return "%d cuadros, %d pasos, %.0f ms" % d if d else "nunca"


func _la_propuesta(velocidad: int) -> void:
	var r := await _contestar(velocidad, true)
	if r.is_empty():
		return
	m.comprobar(r.get("fue", [99])[0] <= ESPERA, "a velocidad %d, la propuesta contestada se va de la pantalla en el momento: a los %s" % [velocidad, _dicho(r.get("fue", []))])
	m.comprobar(r.get("dice", [99])[0] <= ESPERA, "y avisa que la respuesta fue enviada")
	await m._cuadros(40)
	m.comprobar(_tarjeta(r.cual) == null and not _espera_respuesta(r.cual), "quedó contestada, y no vuelve")


# Para el informe: ocho veces a cada velocidad, con la placa a su ritmo
func _cuanto(ejemplo: String) -> void:
	for velocidad: int in [0, 3, 6, 12, 24, Partida3D.SIN_LIMITE]:
		var entro := []
		var fue := []
		for k in 8:
			await _abrir(ejemplo)
			await m._cuadros(k * 3)
			var r := await _contestar(velocidad, false)
			entro.append(roundi(r.entro[2]) if r.has("entro") else -1)
			fue.append(roundi(r.fue[2]) if r.has("fue") else -1)
		entro.sort()
		fue.sort()
		print("  velocidad %d: la orden entró a los %s ms; la tarjeta se fue a los %s ms" % [velocidad, entro, fue])
	await _abrir(ejemplo)
	p.poner_velocidad(0)
	var cual := sim.mensajes()[Simulacion.MENSAJE_RECNO]
	sim.ordenar(Simulacion.ORDEN_CONTESTAR, PackedInt32Array(), PackedInt32Array([cual, 1]))
	var t := Time.get_ticks_usec()
	sim.aplicar()
	print("  la regla la cumple en %d microsegundos; quedó contestada: %s" % [Time.get_ticks_usec() - t, not _espera_respuesta(cual)])


# Lo mismo con la tecla de contestar, que pregunta en el menú
func _con_la_tecla() -> void:
	p.poner_velocidad(3)
	i.avisos.ensuciar()
	await m._cuadros(20)
	var hay := sim.mensajes()
	if hay.is_empty():
		return
	var cual := hay[hay.size() - Simulacion.MENSAJE_CAMPOS + Simulacion.MENSAJE_RECNO]
	i.teclado._hacer("mensaje")
	await m._cuadros(4)
	await m.apretar("no", "rechazar")
	p._acumulado = 0.0
	await m._cuadros(2)
	m.comprobar(_tarjeta(cual) == null, "contestada con la tecla, también se va en el momento")


# ---------- las estadísticas de la gente de un edificio

# Lo que tiene que decir al lado de su cara, y si es algo que no tiene, una raya
func _lo_suyo(dato: String, w: PackedInt32Array) -> String:
	if dato == "lealtad":
		return "—" if w[Simulacion.TRABAJADOR_RANGO] == 2 or w[Simulacion.TRABAJADOR_LEALTAD] < 0 else str(w[Simulacion.TRABAJADOR_LEALTAD])
	if dato == "vida":
		return str(w[Simulacion.TRABAJADOR_VIDA])
	if dato == "reside":
		return sim.nombre("p", w[Simulacion.TRABAJADOR_PUEBLO]) if w[Simulacion.TRABAJADOR_PUEBLO] else "—"
	if w[Simulacion.TRABAJADOR_RAZA] == 0:
		return "—"
	return str(w[Simulacion.TRABAJADOR_COMBATE]) if dato == "combate" else str(w[Simulacion.TRABAJADOR_NIVEL]) if dato == "oficio%d" % w[Simulacion.TRABAJADOR_OFICIO] else "—"


# Lo que se lee al lado de cada cara, y si entra
func _al_lado(gente: Array) -> Array:
	return gente.map(func(w: PackedInt32Array) -> String:
		var b := m.buscar("trabajador%d" % w[Simulacion.TRABAJADOR_CUAL]) as BotonInterfaz
		var l: Label = b._extra if w[Simulacion.TRABAJADOR_CUAL] == 0 else b._texto
		var entra := l.get_line_count() <= 1 and b.get_global_rect().grow(1.0).encloses(l.get_global_rect()) and l.get_theme_default_font().get_string_size(l.text, HORIZONTAL_ALIGNMENT_LEFT, -1, l.get_theme_font_size("font_size")).x <= l.size.x + 1.0
		return l.text if l.is_visible_in_tree() and entra else "no se lee: " + l.text)


func _marcados() -> Array:
	return i.panel.find_children("*", "Button", true, false).filter(func(b: Button) -> bool: return b is ColumnasInterfaz and b.is_visible_in_tree() and b.button_pressed and b.clave.begins_with("dato_")).map(func(b: Button) -> String: return b.clave)


func _las_estadisticas() -> void:
	await m._pausa(true)
	var tipos := {}
	var e := i.indice.edificios
	for f in range(0, e.size(), Simulacion.EDIFICIO_CAMPOS):
		var recno := e[f + Simulacion.EDIFICIO_RECNO]
		var tipo := e[f + Simulacion.EDIFICIO_TIPO]
		var gente: Array = m.filas(sim.trabajadores(recno), Simulacion.TRABAJADOR_CAMPOS)
		if i.indice.es_propio(e[f + Simulacion.EDIFICIO_ID]) and gente.filter(func(w: PackedInt32Array) -> bool: return w[Simulacion.TRABAJADOR_CUAL] > 0).size() > 1 and gente.size() > tipos.get(tipo, [0, []])[1].size():
			tipos[tipo] = [recno, gente]
	m.comprobar(tipos.size() > 2 and tipos.has(PanelEdificio.FUERTE), "hay gente en %d clases de edificio" % tipos.size())
	for tipo: int in tipos:
		var gente: Array = tipos[tipo][1]
		var se_llama := sim.nombre("e", tipos[tipo][0])
		await m._tocar("e", tipos[tipo][0])
		await m._cuadros(12)
		var trabajan := gente.filter(func(w: PackedInt32Array) -> bool: return w[Simulacion.TRABAJADOR_CUAL] > 0)
		var de_antes := _al_lado(trabajan)
		if i.panel.trabajador != trabajan[0][Simulacion.TRABAJADOR_CUAL]:
			await m.apretar("trabajador%d" % trabajan[0][Simulacion.TRABAJADOR_CUAL], "uno de %s" % se_llama)
			await m._cuadros(12)
		var datos: Array = i.panel.find_children("*", "Button", true, false).filter(func(b: Button) -> bool: return b is ColumnasInterfaz and b.is_visible_in_tree() and b.clave.begins_with("dato_")).map(func(b: Button) -> String: return b.clave.trim_prefix("dato_"))
		if not m.comprobar(datos.size() > 1, "%s: se puede elegir %s" % [se_llama, datos]):
			continue
		for dato: String in datos:
			await m.apretar("dato_" + dato, "ver " + dato)
			await m._cuadros(12)
			var va: Array = gente.map(func(w: PackedInt32Array) -> String: return _lo_suyo(dato, w))
			m.comprobar(_al_lado(gente) == va and _marcados() == ["dato_" + dato], "%s, %s: %s" % [se_llama, dato, _al_lado(gente)])
			if m.carpeta:
				await m._guardar("filtro-%d-%s" % [tipo, dato])
			var otro: PackedInt32Array = trabajan[-1] if i.panel.trabajador != trabajan[-1][Simulacion.TRABAJADOR_CUAL] else trabajan[0]
			await m.apretar("trabajador%d" % otro[Simulacion.TRABAJADOR_CUAL], "otra persona")
			await m._cuadros(12)
			m.comprobar(i.panel.trabajador == otro[Simulacion.TRABAJADOR_CUAL] and _al_lado(gente) == va and _marcados() == ["dato_" + dato], "y al pasar a otra persona sigue, marcada")
		await m.apretar("trabajador%d" % i.panel.trabajador, "soltar a la persona")
		await m._cuadros(12)
		m.comprobar(_marcados() == ["dato_" + datos[-1]], "sin nadie elegido, se ve qué son los números")
		await m.apretar("dato_" + datos[-1], "dejar de verla")
		await m._cuadros(12)
		m.comprobar(_marcados().is_empty() and _al_lado(trabajan) == de_antes, "y con otro clic vuelve el número de siempre: %s" % [de_antes])
	await m._pausa(false)
