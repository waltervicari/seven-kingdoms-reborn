# La obra, el daño y el derrumbe por piezas (piezas3d.gd) en una partida de verdad, con sus cuadros: lo que probar_edificios.gd no puede ver, porque
# juega los pasos de corrido. La llama comprobar3d.gd con --prueba=obra, y es cuatro pruebas:
#
#   una de máquinas (--hasta poco antes de que caiga un fuerte)    el daño, el derrumbe, la niebla, guardar y cargar con daño
#   otra, con --atacada=x,z (la esquina de una obra)               la atacan y la destruyen: nada de lo que se soltó se borra antes de tiempo
#   otra, con --etnias                                             al empezar se leen sólo los edificios que hacen falta, y los de otra gente llegan sin frenar
#   una de una persona                                             construir, pausar, guardar a la mitad, cancelar, construir encima, vender
#
# Con --carpeta=RUTA deja además un cuadro de cada diez, en una carpeta por momento, para mirarlos (arte/armado/tira.py las junta). Necesita
# --fixed-fps 30: sin eso el reloj sale de lo que tarda cada cuadro. GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

const Aguante := preload("res://guiones/probar_aguante.gd")
const FUERTE := 5
const CONSTRUCCION := 1            # SKILL_CONSTRUCTION
const CPS := 30.0

var p: Partida3D
var e: Entidades3D
var falla: Callable
var r := {}
var _foto := 0
var _bloques := {}
var _momento := ""


func _init(partida: Partida3D, avisa: Callable) -> void:
	p = partida
	falla = avisa


func correr() -> Dictionary:
	p.set_process(true)
	p.sonido.anotar = true
	e = p.entidades
	for k in Entidades3D.ENSAYO + 4:
		await _cuadro()
	_comprobar(e._ensayo == null, "lo que se ensaya bajo tierra al empezar sigue ahí")
	if p.argumentos.has("etnias"):
		await _las_etnias()
		return r
	var otros := _el_fuerte_comun()
	if p.argumentos.has("atacada"):
		await _la_atacan()
	elif p.sim.estado().jugador:
		if otros:                      # se ensaya de nuevo, como en una partida que empieza así: si no, el primero que se ve en obra paga el cambio
			e._ensayado = 0
			for k in Entidades3D.ENSAYO + 4:
				await _cuadro()
		await _de_una_persona()
	else:
		await _de_maquinas()
	return r


# Lo que se prueba acá es el fuerte que se arma por piezas y con grúa. El de una etnia que se arma solo (obra_sola.gd) no tiene piezas, y los que las
# tienen se arman sin grúa; quién es el rey de cada esquina lo decide la semilla: si alguno lo tiene, mientras dura la prueba todos llevan el común. Dice si hubo que cambiarlo
func _el_fuerte_comun() -> bool:
	var suyas := e.escenas.keys().filter(func(k: String) -> bool:
		if not k.begins_with("edificio%d_etnia" % FUERTE):
			return false
		var n: Node = e.ficha(FUERTE, 0, int(k.get_slice("_etnia", 1))).escena.instantiate()
		var con_grua: bool = n is EdificioVivo and (load((n.get_node("Piezas") as Piezas3D).datos + ".json") as JSON).data.grua != null
		n.free()
		return not con_grua)
	if not e._obras.values().any(func(o: Dictionary) -> bool: return o.nodo and o.nodo.scene_file_path.get_file().get_basename() in suyas):
		return false                   # nadie lo tiene: rehacer todo de gusto armaría programas en la placa, y eso también se mide
	for k: String in suyas:
		e.escenas.erase(k)
	e.leer_fichas()
	for id in e._obras.keys():
		e._demoler(id)
	e._leer_construcciones(p.sim)
	return true


# ---------- lo que hace falta

func _cuadro() -> void:
	if _momento and p.argumentos.has("carpeta") and Engine.get_process_frames() % 10 == 0:
		await RenderingServer.frame_post_draw
		_foto += 1
		var donde := "%s/%s" % [p.argumentos.carpeta, _momento]
		DirAccess.make_dir_recursive_absolute(donde)
		p.get_viewport().get_texture().get_image().save_jpg("%s/%05d_%07.2f.jpg" % [donde, _foto, p.pasos / 12.0], 0.9)
	await p.get_tree().process_frame
	if e and is_instance_valid(e) and e == p.entidades:
		Aguante.bloques(e, falla, _bloques)


func _comprobar(bien: bool, que: String) -> bool:
	if not bien:
		falla.call(que)
	return bien


## Cuadros de verdad, hasta que se cumpla. Devuelve si se cumplió.
func _mirar(cuantos: int, hasta := func() -> bool: return false, en_cada := func() -> void: pass) -> bool:
	for k in cuantos:
		if hasta.call():
			return true
		await _cuadro()
		en_cada.call()
	return hasta.call()


## Pasos de corrido, sin mostrarlos.
func _adelantar(cuantos: int, hasta: Callable) -> bool:
	for k in cuantos:
		if hasta.call():
			return true
		p._paso()
	return hasta.call()


func _filas(datos: PackedInt32Array, largo: int) -> Array:
	return range(0, datos.size(), largo).map(func(i: int) -> PackedInt32Array: return datos.slice(i, i + largo))


## El fuerte que tiene esa esquina, o el que está en obra ahí: su fila, o vacía.
func _fuerte(esquina: Vector2i) -> PackedInt32Array:
	for f: PackedInt32Array in _filas(p.sim.edificios(), Simulacion.EDIFICIO_CAMPOS):
		if f[Simulacion.EDIFICIO_TIPO] == FUERTE and Vector2i(f[Simulacion.EDIFICIO_X1], f[Simulacion.EDIFICIO_Y1]) == esquina:
			return f
	return PackedInt32Array()


func _parte(esquina: Vector2i) -> float:
	var f := _fuerte(esquina)
	return float(f[Simulacion.EDIFICIO_VIDA]) / f[Simulacion.EDIFICIO_VIDA_MAX] if f else -1.0


func _nodo(esquina: Vector2i) -> EdificioVivo:
	var f := _fuerte(esquina)
	return e._obras.get(f[Simulacion.EDIFICIO_ID], {}).get("nodo") as EdificioVivo if f else null


## Después de adelantar: hasta que se dibujó lo que hay ahora.
func _aparece(esquina: Vector2i) -> EdificioVivo:
	await _mirar(12, func() -> bool: return _nodo(esquina) != null)
	_comprobar(_nodo(esquina) != null, "%s: no está el fuerte de %s" % [_momento, esquina])
	return _nodo(esquina)


func _ir(esquina: Vector2i, ancho := 14.0) -> void:
	p.camara.mirar(esquina.x + 1.5 - Mapa3D.MITAD, esquina.y + 1.5 - Mapa3D.MITAD, ancho)


# Cuántos programas armó la placa, sin los que mejora después, de a poco: si uno nuevo hace falta para dibujar este cuadro, la imagen se para a esperarlo
static func _programas() -> int:
	return int(Performance.get_monitor(Performance.PIPELINE_COMPILATIONS_DRAW) + Performance.get_monitor(Performance.PIPELINE_COMPILATIONS_SURFACE)
			+ Performance.get_monitor(Performance.PIPELINE_COMPILATIONS_MESH))


# Terminado y sano: el modelo de siempre, con su material, y nada de más
func _limpio(n: EdificioVivo) -> bool:
	return n.piezas._que == Piezas3D.EN_PIE and n.piezas.get_child_count() == 0 and not n.piezas.is_processing() \
			and n.find_children("*", "GeometryInstance3D", true, false).all(func(m: Node) -> bool: return (m as GeometryInstance3D).material_override == null \
			and (not m is MeshInstance3D or range(m.get_surface_override_material_count()).all(func(k: int) -> bool: return m.get_surface_override_material(k) == null)))


## Sigue a uno que se va hasta que ya no está. Devuelve en cuántos segundos.
func _hasta_que_se_va(n: EdificioVivo, tope := 13.0) -> float:
	var hace := [0.0]
	var id := n.get_instance_id()
	await _mirar(int(tope * CPS), func() -> bool: return not is_instance_id_valid(id), func() -> void: hace[0] += 1.0 / CPS)
	_comprobar(not is_instance_id_valid(id) and hace[0] < Entidades3D.CAEN_HASTA, "%s: a los %.1f s sigue ahí: nadie avisó que terminó" % [_momento, hace[0]])
	return snappedf(hace[0], 0.1)


# ---------- entre máquinas: un fuerte dañado que cae

func _de_maquinas() -> void:
	var c := (p.argumentos.fuerte as String).split_floats(",")
	var aca := Vector2i(int(c[0]), int(c[1]))
	await _la_camara_viaja()
	_ir(aca)
	await _mirar(3)
	var n := _nodo(aca)
	if not _comprobar(n != null, "no está el fuerte de %s" % aca):
		return
	# dañado al aparecer: como está, sin que se le caiga nada
	var z := n.piezas
	_comprobar(z._que == Piezas3D.DANADO and absf(z._visto - _parte(aca)) < 0.05 and z._reloj - z._bajo > 5.0, "al empezar, el fuerte tiene %.2f de vida, y se ve %.2f" % [_parte(aca), z._visto])
	_momento = "1-dañado"
	await _la_niebla(n)
	await _el_descanso(n, aca)
	# guardarlo y cargarlo así
	var ruta := OS.get_user_data_dir().path_join("obra-%d.SAV" % OS.get_process_id())
	var antes := _parte(aca)
	var cuantas := z._llamas.size()
	_comprobar(p.guardar(ruta, true), "no se pudo guardar")
	await _mirar(60)
	_comprobar(p.empezar({"partida": ruta}, 0), "no se pudo cargar")
	DirAccess.remove_absolute(ruta)
	e = p.entidades
	_el_fuerte_comun()
	p.velocidad = 0                    # en pausa tiene que estar igual: ahí no pasa el tiempo
	_ir(aca)
	n = _nodo(aca)
	z = n.piezas
	await _mirar(3)
	_comprobar(z._quieto and z._llamas.size() == cuantas, "cargado en pausa, ardía en %d lugares y arde en %d" % [cuantas, z._llamas.size()])
	p.velocidad = 12
	_comprobar(z._que == Piezas3D.DANADO and absf(z._visto - antes) < 0.011 and z._reloj - z._bajo > 5.0, "cargado, el fuerte tenía %.2f de vida, y se ve %.2f" % [antes, z._visto])
	await _mirar(Entidades3D.ENSAYO + 4)
	# y cae
	_momento = "2-cae"
	p.sonido.golpes.clear()
	var programas := [0]
	if not _comprobar(await _mirar(900, func() -> bool: return n.motivo != "", func() -> void: programas[0] = _programas() if n.motivo == "" else programas[0]), "no cayó"):
		return
	r["pasos_hasta_caer"] = p.pasos
	r["pegado"] = z.pegado
	r["variante"] = "la %d; por su número le tocaba la %d" % [z._variante, posmod(z.numero, z._d.j.variantes)]
	_comprobar(n.motivo == "destruido" and z._que == Piezas3D.CAYENDO, "cayó por %s, y está en %d" % [n.motivo, z._que])
	_comprobar(not n.has_node("Fuego") and n.get_node("Modelo").position == Vector3.ZERO and n.get_node("Modelo").visible, "el juego le tocó el modelo")
	await _mirar(15)
	r["programas"] = _programas() - programas[0]
	_comprobar(r.programas == 0, "al caer, la placa armó %d programas: la imagen se para" % r.programas)
	r["segundos"] = await _hasta_que_se_va(n) + 0.5
	await _mirar(3)
	_comprobar(not p.mapa._crece.is_empty(), "se fue la última pieza y el pasto volvió de golpe")
	await _mirar(int((Mapa3D.CRECE + 0.5) * CPS))
	_comprobar(p.mapa._crece.is_empty(), "el pasto no termina de volver")
	r["golpes"] = p.sonido.golpes.size()
	_los_golpes()
	await _terminado_con_dano()
	await _apurados()
	await _cancelada_al_terminar()


# La cámara llega a árboles, rocas, pueblos y tropa que nunca se dibujaron, y la imagen no se para. Con otra calidad que la del arranque, que es cuando
# pasa: los programas de lo que ya está cargado son de la otra. Lejos de la orilla: ahí se prende la niebla, que con todo a la vista está apagada
func _la_camara_viaja() -> void:
	var antes := p.velocidad
	p.velocidad = 0
	var calidad := p.nitidez.calidad
	r["programas_al_viajar"] = 0
	for otra: String in [calidad, "alta" if calidad != "alta" else "media"]:      # la que está, elegida de nuevo, también: volver a poner el filtro de las sombras los rehacía
		p.nitidez.elegir(otra, false)
		await _mirar(Entidades3D.ENSAYO + 6)
		var programas := _programas()
		for a: Vector2i in [Vector2i(40, 40), Vector2i(100, 40), Vector2i(160, 60), Vector2i(60, 100), Vector2i(150, 130), Vector2i(50, 160), Vector2i(110, 160)]:
			_ir(a, 30.0)
			await _mirar(3)
		r["programas_al_viajar"] += _programas() - programas
		_comprobar(_programas() == programas, "en %s, la cámara recorre el mapa, y la placa arma %d programas: la imagen se para" % [otra, _programas() - programas])
	p.nitidez.elegir(calidad, false)
	await _mirar(Entidades3D.ENSAYO + 6)
	p.velocidad = antes


# Forzado: una obra que se termina mientras la atacan se viste de nuevo en el mismo cuadro en que se saca el andamio
func _terminado_con_dano() -> void:
	_momento = "3-terminado con daño"
	var n: EdificioVivo = e.ficha(FUERTE).escena.instantiate()
	n.etapa = 1
	e.add_child(n)
	n.position = Vector3(p.camara.blanco.x, 0.5, p.camara.blanco.y)
	n.mostrar_obra(0.97, true)
	n.mostrar_obra(1.0, false)
	n.mostrar_vida(0.3)
	var z := n.piezas
	await _mirar(150, func() -> bool: return z._que == Piezas3D.DANADO)
	await _mirar(120, func() -> bool: return z._visto < 0.31)
	_comprobar(z._que == Piezas3D.DANADO and absf(z._visto - 0.3) < 0.02, "terminado con 0,30 de vida, está en %d y se ve %.2f" % [z._que, z._visto])
	_comprobar(z.find_children("DePiezas*", "", false, false).size() == 1 and z._suelos.all(func(g: Variant) -> bool: return is_instance_valid(g) and not z.is_ancestor_of(g)), "terminado con daño, le quedó lo de la obra anterior")
	n.free()


# Ninguna partida junta esto cuando hace falta, así que se fuerza, con la simulación quieta: dos vecinos que caen a la vez, y que construyan encima de uno
# que recién empieza a caer y de otro que ya es una ruina
func _apurados() -> void:
	_momento = "4-apurados"
	p.sigue = false
	var suyos := e._obras.values().filter(func(o: Dictionary) -> bool: return o.nodo is EdificioVivo and o.firma[1] == 0)
	if not _comprobar(suyos.size() >= 2, "no hay dos fuertes"):
		return
	var van := []
	for o: Dictionary in suyos.slice(0, 2):
		o.nodo.position = Vector3(p.camara.blanco.x + 3.0 * van.size(), 0.5, p.camara.blanco.y)
		o.nodo.piezas.numero = 0               # a los dos les toca el mismo
		e._dejar_caer(o.nodo, o.huella, "destruido")
		van.append(o.nodo)
		o.nodo = null
		e._obras.erase(e._obras.find_key(o))
	_comprobar(van[0].piezas._variante != van[1].piezas._variante, "dos vecinos que caen a la vez, caen igual")
	# con algo pegado de un solo lado, cae para otro
	var z: Piezas3D = van[0].piezas
	for lado in 4:
		z.pegado.assign([lado == 0, lado == 1, lado == 2, lado == 3])
		var elige := z._elegir()
		_comprobar(range(z._d.j.variantes).all(func(v: int) -> bool: return z._tira_encima(elige) <= z._tira_encima(v) + Piezas3D.REPETIDA), "con un vecino en el lado %d, elige la que le cae encima" % lado)
	z.pegado.assign([false, false, false, false])
	r["apurados"] = []
	for cuando: float in [0.7, 5.0]:
		var n: EdificioVivo = van.pop_front()
		await _mirar(int(cuando * CPS), func() -> bool: return n.piezas._t >= cuando)
		var id := n.get_instance_id()
		for v in e._se_van:
			if v.nodo == n:
				e._apurar(v)
		var cuadros := [0]
		await _mirar(60, func() -> bool: return not is_instance_id_valid(id), func() -> void: cuadros[0] += 1)
		_comprobar(cuadros[0] / CPS < Entidades3D.APURO, "a los %.1f s de caer construyen encima, y %.2f s después sigue ahí" % [cuando, cuadros[0] / CPS])
		r.apurados.append(snappedf(cuadros[0] / CPS, 0.01))
	_comprobar(e._se_van.is_empty() and Nubes.cayendo == 0, "se fueron todos y quedan %d cayendo" % Nubes.cayendo)


# Forzado, que es una ventana de un par de segundos: cancelar una obra mientras se sacan la grúa y el andamio. Se empieza a desarmar en el cuadro del
# pedido, la grúa termina de irse en vez de quedar flotando, y nada se queda para siempre
func _cancelada_al_terminar() -> void:
	_momento = "5-cancelada al terminar"
	r["desarmes"] = []
	for avance: float in [0.87, 0.90, 0.96]:
		var n: EdificioVivo = e.ficha(FUERTE).escena.instantiate()
		n.etapa = 1
		e.add_child(n)
		n.position = Vector3(p.camara.blanco.x, 0.5, p.camara.blanco.y)
		n.mostrar_obra(0.84, true)
		n.mostrar_obra(avance, true)
		var z := n.piezas
		await _mirar(120, func() -> bool: return z._visto > avance - 0.004)
		var brazo: int = z._grua.grua_brazo.get_instance_id()
		var la_sacaban := z._grua_guarda > 0.0 or z._grua_guardada
		_comprobar(la_sacaban == (avance > 0.88), "con %.2f de avance, la grúa %s" % [avance, "ya se va" if la_sacaban else "sigue"])
		var id := n.get_instance_id()
		n.se_fue.connect(n.queue_free)
		n.despedir("cancelado")
		var va := [0.0, 0.0]
		await _cuadro()
		_comprobar(z._resta < z._desde and z._t < 0.1, "cancelada con %.2f, espera antes de empezar a desarmarse" % avance)
		await _mirar(int(12.0 * CPS), func() -> bool: return not is_instance_id_valid(id), func() -> void:
			va[0] += 1.0 / CPS
			if is_instance_id_valid(brazo) and (instance_from_id(brazo) as Node3D).visible:
				va[1] = va[0])
		_comprobar(not is_instance_id_valid(id), "cancelada con %.2f, a los 12 s sigue ahí" % avance)
		_comprobar(not la_sacaban or va[1] < 3.6, "cancelada con %.2f mientras bajaban la grúa, el brazo sigue a la vista %.1f s" % [avance, va[1]])
		r.desarmes.append(snappedf(va[0], 0.1))


# Los que sonaron: alguno, y nunca amontonados
func _los_golpes() -> void:
	_uno_de_lejos()
	_comprobar(p.sonido.golpes.size() >= 5, "cae un fuerte a la vista y suenan %d golpes" % p.sonido.golpes.size())
	var por_paso := {}
	for g in p.sonido.golpes:
		por_paso[g.get_slice(" ", 0)] = por_paso.get(g.get_slice(" ", 0), 0) + 1
	_comprobar(por_paso.values().max() <= 2, "suenan %d golpes en un mismo paso" % por_paso.values().max())


# De dos que pegan a la vez suena el que más se oye: el de al lado, aunque el de lejos sea más fuerte. Y uno que no se oye no le saca el turno a nadie
func _uno_de_lejos() -> void:
	var s := p.sonido
	var antes := s.golpes.duplicate()
	var c := Vector3(p.camara.blanco.x, 0, p.camara.blanco.y)
	for lejos: float in [30.0, Sonido3D.SE_OYE_HASTA + 5.0]:
		s.golpes.clear()
		s._pegan.clear()
		s._reloj += 1.0
		s.golpe(c + Vector3(lejos, 0, 0), 1.0, "piedra")
		s.golpe(c, 0.3, "piedra")
		s.golpe(c + Vector3(lejos, 0, 0), 1.0, "madera")
		s._golpear(0.0)
		_comprobar(s.golpes.size() == 1 and Sonido3D.GOLPES.piedra[0] in s.golpes[0], "pegan uno fuerte a %.0f casilleros y uno flojo acá, y suena %s" % [lejos, s.golpes])
	s.golpes = antes


# En lo que sólo se recuerda, sin llamas ni humo; y debajo de lo que no se exploró no asoma nada, ni ardiendo
func _la_niebla(n: EdificioVivo) -> void:
	var z := n.piezas
	await _mirar(20)
	_comprobar(z._llamas.size() > 0 and z._llamas[0].is_visible_in_tree() and z._nubes.is_visible_in_tree(), "está muy dañado, a la vista, y no arde")
	n.a_la_vista(false)
	_comprobar(z._llamas.all(func(l: Node3D) -> bool: return not l.visible) and not z._nubes.visible, "en la niebla se ven las llamas o el humo")
	n.a_la_vista(true)
	var antes := p.velocidad
	p.velocidad = 0
	var nada := PackedByteArray()
	nada.resize(Mapa3D.LADO * Mapa3D.LADO)
	var negra := ImageTexture.create_from_image(Image.create_from_data(Mapa3D.LADO, Mapa3D.LADO, false, Image.FORMAT_RG8, Relieve.niebla(nada)))
	var eran := p._nieblas.duplicate()
	p._nieblas.assign([negra, negra])
	p._todo_a_la_vista = false
	p.interfaz.visible = false
	await _mirar(3)
	await RenderingServer.frame_post_draw
	var foto := p.get_viewport().get_texture().get_image()
	var peor := 0.0
	for y in range(0, foto.get_height(), 3):
		for x in range(0, foto.get_width(), 3):
			peor = maxf(peor, foto.get_pixel(x, y).v)
	r["asoma"] = snappedf(peor, 0.001)
	_comprobar(peor < 0.12, "con todo sin explorar, un fuerte que arde asoma en la niebla (%.2f)" % peor)
	p._nieblas.assign(eran)
	p._todo_a_la_vista = true
	p.interfaz.visible = true
	p.velocidad = antes


# Lejos no trabaja, y lo que le pase mientras tanto está hecho al volver. A la vista, sólo si hay algo que mover. La vida que se le dice acá no es la de la
# partida, que se le vuelve a decir al final
func _el_descanso(n: EdificioVivo, aca: Vector2i) -> void:
	_momento = "1-descansa"
	var z := n.piezas
	p.sigue = false                    # lo están atacando
	var parte := _parte(aca)
	await _mirar(5)
	var reloj := z._reloj
	await _mirar(5)
	var llama := z._llamas[0].get_node("Fuego0") as MeshInstance3D
	_comprobar(z._reloj > reloj and is_equal_approx(llama.get_instance_shader_parameter("reloj"), z._reloj) and z._nubes.ultimo > z._reloj, "arde a la vista, y las llamas o el humo están quietos")
	var lejos := Vector2i(aca.x + 100 if aca.x < 100 else aca.x - 100, aca.y)
	for vida: float in [0.33, 0.12, 0.65]:
		_ir(lejos)
		await _mirar(3)
		_comprobar(not z.is_processing(), "dañado y a cien casilleros, trabaja")
		reloj = z._reloj
		n.vida(vida)
		await _mirar(20)
		_comprobar(not z.is_processing() and z._reloj == reloj, "le cambió la vida a cien casilleros, y trabaja")
		_ir(aca)
		await _mirar(2)
		_comprobar(z.is_processing() and absf(z._visto - vida) < 0.0001 and z._reloj - z._bajo > 5.0, "al volver tiene %.2f de vida, y se ve %.2f" % [vida, z._visto])
		_comprobar(z._llamas.size() == Piezas3D.FUEGO.filter(func(f: float) -> bool: return vida < f).size() and z._prende.count(1.0) == z._llamas.size() and z._nubes.ultimo > z._reloj,
				"al volver con %.2f de vida arde en %d lugares" % [vida, z._llamas.size()])
	_ir(lejos)
	await _mirar(3)
	n.vida(0.95)
	_comprobar(_limpio(n), "se curó a cien casilleros, y no volvió al modelo de siempre")
	n.vida(0.71)                       # dañado, y sin humo todavía
	e._hay_piezas = true               # lo que hace la foto cuando le dice algo a uno
	await _mirar(2)
	_ir(aca)
	await _mirar(3)
	_comprobar(z._que == Piezas3D.DANADO and is_equal_approx(z._visto, 0.71) and not z.is_processing(), "dañado, sin nada que mover y a la vista, trabaja")
	n.vida(0.45)
	await _mirar(3)
	_comprobar(z.is_processing() and z._visto < 0.71 and z._visto > 0.45, "le pegan mientras descansa, y se ve %.2f" % z._visto)
	await _mirar(int(4.0 * CPS))
	_comprobar(is_equal_approx(z._visto, 0.45) and z.is_processing(), "le pegaron mientras descansaba, y se ve %.2f" % z._visto)
	n.a_la_vista(false)
	await _mirar(int(4.0 * CPS))
	_comprobar(not z.is_processing(), "dañado y en la niebla, trabaja")
	n.a_la_vista(true)
	_comprobar(z.is_processing(), "salió de la niebla, y no humea")
	n.vida(parte)
	await _mirar(int(4.0 * CPS))
	p.sigue = true


# Se cierra el juego, o se carga otra partida, con una a medio leer: si el que se va espera al otro hilo, se esperan los dos y el juego queda colgado, y esta
# prueba no termina
func _se_va_a_medio_leer() -> void:
	var veces := 0
	for clave: String in e.escenas:
		if not "_" in clave or not clave.begins_with("edificio") or e._fichas.has(clave) or not e.escenas[clave] is String or ResourceLoader.has_cached(e.escenas[clave]):
			continue
		e._faltan.assign([clave])
		e._traer(p.camara, Vector3.ZERO)
		OS.delay_msec(veces * 7 % 40)
		for k in veces % 7:              # a medio leer, y también a medio armar
			await _cuadro()
		e._exit_tree()
		_comprobar(e._leida.is_empty(), "se fue a medio leer %s, y quedó algo pendiente" % clave)
		_comprobar(await _mirar(600, Entidades3D.recoger), "se fue a medio leer %s, y no terminó nunca" % clave)
		veces += 1
	e._faltan.clear()
	_comprobar(veces >= 5, "se probó irse a medio leer %d veces" % veces)
	r["se_va_a_medio_leer"] = veces


# ---------- con una persona: los modelos de cada etnia se leen cuando hacen falta

func _las_etnias() -> void:
	_momento = "etnias"
	r["de_entrada"] = _las_justas("al empezar")
	# jugando de verdad, a toda velocidad: las que van apareciendo
	var habia := e._fichas.size()
	var antes := p.velocidad
	p.velocidad = Partida3D.SIN_LIMITE
	await _mirar(1500, func() -> bool: return p.pasos > 9000)
	r["pasos"] = p.pasos
	p.velocidad = 0
	await _mirar(600, func() -> bool: return e._faltan.is_empty() and e._leida.is_empty())
	p.velocidad = antes
	await _mirar(60)
	r["llegaron_jugando"] = e._fichas.size() - habia
	_cada_uno_la_suya("después de jugar")

	# uno capturado al que se ve por primera vez, de una gente que no está en la partida: el común primero, y enseguida el suyo
	p.sigue = false
	var de := e._obras.keys().filter(func(id: int) -> bool: return e._obras[id].nodo is EdificioVivo and e._obras[id].edificio[Simulacion.EDIFICIO_TIPO] in [2, 3, 4, 6, 7, 8] and not e._obras[id].firma[1])
	if not _comprobar(de.size() > 0, "no hay ningún edificio común"):
		return
	var id: int = de[0]
	var tipo: int = e._obras[id].edificio[Simulacion.EDIFICIO_TIPO]
	var raza := range(1, 11).filter(func(k: int) -> bool: return not e._razas.values().has(k) and not e._fichas.has(e.clave_de(tipo, 0, k)))
	if not _comprobar(raza.size() > 0, "están las diez etnias"):
		return
	var suya := e.clave_de(tipo, 0, raza[0])
	_comprobar(not e._fichas.has(suya), "%s está leída, y no la usa nadie" % suya)
	_ir(e._obras[id].huella.position)
	await _mirar(30)
	var normal := await _peor_cuadro(120)
	var los_demas := e._obras.keys().filter(func(k: int) -> bool: return k != id and e._obras[k].nodo).map(func(k: int) -> Array: return [k, e._obras[k].nodo])
	var programas := _programas()
	e._etnias[id] = raza[0]
	e._demoler(id)
	e._leer_construcciones(p.sim)
	_comprobar(e._obras[id].nodo.scene_file_path == e.escenas["edificio%d" % tipo] and e._obras[id].espera == suya, "mientras no llega %s, no se ve el de todos" % suya)
	e._obras[id].nodo.mostrar_vida(0.6)
	var fue := [0.0, 0]
	var t := [Time.get_ticks_usec()]
	await _mirar(400, func() -> bool: return e._obras[id].espera == "", func() -> void:
		fue[0] = maxf(fue[0], (Time.get_ticks_usec() - t[0]) / 1000.0)
		fue[1] += 1
		t[0] = Time.get_ticks_usec()
		e._leer_construcciones(p.sim))
	_comprobar(e._obras[id].nodo.scene_file_path == e.escenas[suya], "%s no llegó nunca" % suya)
	_comprobar(los_demas.all(func(o: Array) -> bool: return e._obras[o[0]].nodo == o[1]), "llegó un modelo y se rehicieron otros edificios")
	await _mirar(10)
	_comprobar(_programas() == programas, "llega otra etnia y la placa arma %d programas: la imagen se para" % (_programas() - programas))
	r["peor_cuadro_ms"] = {"antes": snappedf(normal, 0.1), "mientras_llega": snappedf(fue[0], 0.1), "cuadros": fue[1]}

	# el rey es de otra gente: lo que puede construir desde ahora
	var jugador: int = p.sim.estado().jugador
	if _comprobar(jugador > 0, "no hay ningún jugador, a los %d pasos" % p.pasos):
		e._razas[jugador] = raza[0]
		e._leer_construcciones(p.sim)
		var nuevas := e._las_que_puede().filter(func(k: String) -> bool: return k.ends_with("_etnia%d" % raza[0]) or k == "edificio1_%d" % raza[0])
		_comprobar(nuevas.size() >= 8 and nuevas.all(func(k: String) -> bool: return k in e._faltan or e._fichas.has(k)), "el rey es de otra gente, y no se fue a buscar lo suyo: %s" % [nuevas])
		normal = await _peor_cuadro(1000, func() -> bool: return e._faltan.is_empty())
		r.peor_cuadro_ms["todo_lo_de_un_rey"] = snappedf(normal, 0.1)
		_comprobar(nuevas.all(func(k: String) -> bool: return e._fichas.has(k)), "lo del rey nuevo no llegó")

	await _se_va_a_medio_leer()

	# guardar y cargar, con una a medio llegar: sólo lo de esa partida, y cada uno con el suyo desde el primer cuadro
	var ruta := OS.get_user_data_dir().path_join("etnias-%d.SAV" % OS.get_process_id())
	p.sigue = true
	p.velocidad = 0
	_comprobar(p.guardar(ruta, true), "no se pudo guardar")
	e._pedir(e.clave_de(tipo, 0, raza[-1]))
	await _mirar(2)
	_comprobar(p.empezar({"partida": ruta}, 0), "no se pudo cargar")
	DirAccess.remove_absolute(ruta)
	e = p.entidades
	r["cargada"] = _las_justas("cargada")
	_cada_uno_la_suya("cargada")
	await _mirar(60)
	_cada_uno_la_suya("cargada, y un rato después")


# Qué edificios están leídos: los de todos y los que hacen falta, y ninguno más
func _las_justas(cuando: String) -> int:
	var van := {}
	var f := p.sim.edificios()
	for i in range(0, f.size(), Simulacion.EDIFICIO_CAMPOS):
		van[e.clave_de(f[i + Simulacion.EDIFICIO_TIPO], f[i + Simulacion.EDIFICIO_MODELO], e.etnia_de(f[i + Simulacion.EDIFICIO_ID], f[i + Simulacion.EDIFICIO_REINO]))] = true
	for k in e._las_que_puede():
		van[k] = true
	var pedidas := e._las_que_puede()
	var g := p.sim.guaridas()          # también las que no se descubrieron: ver Entidades3D._mirar_las_guaridas()
	for i in range(0, g.size(), 3):
		pedidas.append(e.clave_de(10, g[i]))
		van[pedidas[-1]] = true
	var leidas := e._fichas.keys().filter(func(k: String) -> bool: return "_" in k)
	var de_mas := leidas.filter(func(k: String) -> bool: return not van.has(k))
	_comprobar(de_mas.is_empty(), "%s: se leyó lo que nadie tiene: %s" % [cuando, de_mas])
	_comprobar(van.keys().all(func(k: String) -> bool: return e._fichas.has(k) or k in e._faltan and k in pedidas), "%s: falta leer alguno de los que hay" % cuando)
	_comprobar(Piezas3D._juegos.size() <= e._fichas.size(), "%s: quedan %d juegos de piezas, de %d edificios" % [cuando, Piezas3D._juegos.size(), e._fichas.size()])
	return leidas.size()


func _cada_uno_la_suya(cuando: String) -> void:
	for id: int in e._obras:
		var o: Dictionary = e._obras[id]
		if o.edificio and o.nodo:
			var suya := e.clave_de(o.edificio[Simulacion.EDIFICIO_TIPO], o.edificio[Simulacion.EDIFICIO_MODELO], e._etnias[id])
			_comprobar(o.espera == "" and o.nodo.scene_file_path == e.escenas[suya], "%s: el edificio %d lleva %s y es %s" % [cuando, id, o.nodo.scene_file_path.get_file(), suya])


func _peor_cuadro(cuantos: int, hasta := func() -> bool: return false) -> float:
	var peor := [0.0]
	var t := [Time.get_ticks_usec()]
	await _mirar(cuantos, hasta, func() -> void:
		peor[0] = maxf(peor[0], (Time.get_ticks_usec() - t[0]) / 1000.0)
		t[0] = Time.get_ticks_usec())
	return peor[0]


# ---------- entre máquinas: una obra atacada

# Con los golpes de verdad y a paso de partida: el avance baja de a medio punto, varias veces por segundo. De cada altura se sigue hace cuánto se soltó lo
# que va ahí. Mientras se está yendo, no se puede olvidar (se borraría todo junto, en un cuadro) ni pasarle más tiempo que el que pasó (daría un tirón)
func _la_atacan() -> void:
	_momento = "1-atacada"
	var c := (p.argumentos.atacada as String).split_floats(",")
	var aca := Vector2i(int(c[0]), int(c[1]))
	_ir(aca)
	var n := await _aparece(aca)
	if n == null:
		return
	var z := n.piezas
	const ALTURAS := 200
	var va := {"olvida": 0, "tirones": 0, "cayeron": 0, "nudos": 0, "brazo": 0.0, "reloj": z._reloj, "hacia": []}
	var empezo := z._visto
	var brazo: Node3D = z._grua.grua_brazo
	var mirar := func() -> void:
		var pasa := z._reloj - float(va.reloj)
		var hace := range(ALTURAS).map(func(k: int) -> float: return z._hace((k + 0.5) / ALTURAS))
		for k in ALTURAS if va.hacia else 0:
			var antes: float = va.hacia[k]
			if antes + pasa > Piezas3D.SE_RETIRA:
				continue
			va.olvida += int(hace[k] > 90.0)
			va.tirones += int(hace[k] < 90.0 and hace[k] - antes > pasa + 0.05)
			va.cayeron += int(antes <= pasa and z._visto < (k + 0.5) / ALTURAS)
		va.nudos = maxi(va.nudos, z._nudos.size())
		va.reloj = z._reloj
		va.hacia = hace
		if not brazo.visible and va.brazo > 0.3:
			falla.call("atacada, la grúa se borra a %.1f casilleros del suelo" % va.brazo)
		va.brazo = brazo.position.y if brazo.visible else 0.0
	_comprobar(await _mirar(600, func() -> bool: return n.motivo != "", mirar), "no la destruyen")
	_comprobar(z._que == Piezas3D.CAYENDO and empezo - z._visto > 0.4 and va.cayeron > 70, "la atacan, y se ve bajar de %.2f a %.2f" % [empezo, z._visto])
	_comprobar(va.olvida == 0, "atacada, %d veces se borró de golpe lo que estaba cayendo" % va.olvida)
	_comprobar(va.tirones == 0, "atacada, %d veces lo que estaba cayendo dio un tirón" % va.tirones)
	_comprobar(va.nudos < Piezas3D.NUDOS, "la historia lleva %d nudos, y en el sombreador entran %d" % [va.nudos, Piezas3D.NUDOS - 1])
	r["nudos"] = va.nudos
	_momento = "2-destruida"
	var estaba: float = va.brazo
	await _cuadro()
	_comprobar(estaba < 0.3 or brazo.visible and absf(brazo.position.y - estaba) < 0.4, "destruida mientras la grúa se volcaba, el brazo salta")
	await _se_vuelcan(aca, "destruida")


# Las banderas de la obra que hubo ahí, si se están cayendo
func _banderas(esquina: Vector2i) -> BanderasDeObra:
	for b: BanderasDeObra in e._se_vuelcan:
		if Vector2(b.position.x, b.position.z).distance_to(Vector2(esquina) + Vector2.ONE * (1.5 - Mapa3D.MITAD)) < 0.1:
			return b
	return null


# Cuando la obra ya no está: siguen a la vista, se acuestan, y a los dos segundos no queda ninguna
func _se_vuelcan(esquina: Vector2i, que: String) -> void:
	if not _comprobar(_banderas(esquina) != null, "%s, las banderas de las esquinas se borran" % que):
		return
	var id := _banderas(esquina).get_instance_id()
	var parado := func() -> float: return (instance_from_id(id).get_node("Esquina1/palo1") as Node3D).global_basis.y.y if is_instance_id_valid(id) else 1.0
	_comprobar(parado.call() > 0.95, "%s, las banderas pegan un salto" % que)
	var acostada := [1.0]
	await _mirar(60, func() -> bool: return not is_instance_id_valid(id), func() -> void: acostada[0] = minf(acostada[0], parado.call()))
	_comprobar(acostada[0] < 0.2 and not is_instance_id_valid(id), "%s, las banderas no se caen, o no se van" % que)


# ---------- una persona

func _constructores() -> PackedInt32Array:
	var v := PackedInt32Array()
	for u: PackedInt32Array in _filas(p.sim.unidades(), Simulacion.UNIDAD_CAMPOS):
		if u[Simulacion.UNIDAD_PROPIA] and u[Simulacion.UNIDAD_OFICIO] == CONSTRUCCION:
			v.append(u[Simulacion.UNIDAD_RECNO])
	return v


# Un clic en cada uno, del lado de afuera, que el de adelante no tapa, con la obra del segundo, su grúa y sus andamios al lado: se elige el que se toca
func _elegir(uno: Vector2i, obra: Vector2i) -> void:
	for c: Vector2i in [uno, obra, uno]:
		var medio := Vector2(c) + Vector2.ONE * (1.5 - Mapa3D.MITAD) + Vector2(c - (obra if c == uno else uno)).limit_length(1.2)
		var q := p.camara.unproject_position(Vector3(medio.x, p.mapa.altura(medio.x, medio.y) + 0.5, medio.y))
		for apretado: int in [-1, 1, 0]:
			var ev: InputEventMouse = InputEventMouseMotion.new() if apretado < 0 else InputEventMouseButton.new()
			if apretado >= 0:
				ev.button_index = MOUSE_BUTTON_LEFT
				ev.pressed = apretado == 1
				ev.button_mask = apretado
			ev.position = q * p.interfaz.escala
			ev.global_position = ev.position
			Input.parse_input_event(ev)
			await _cuadro()
			await _cuadro()
		var f := _fuerte(c)
		_comprobar(f and p.interfaz.eleccion.ids == ([f[Simulacion.EDIFICIO_ID]] as Array[int]), "un clic en el fuerte de %s, con una obra pegada, elige %s" % [c, p.interfaz.eleccion.ids])
	p.interfaz.eleccion.vaciar()


func _pedir(motivo: int, que: String) -> void:
	_comprobar(motivo == 0, "%s: %s" % [que, Simulacion.motivo(motivo)])


# La esquina libre más cercana a un punto
func _lugar(quien: int, cerca: Vector2, sirve := func(_c: Vector2i) -> bool: return true) -> Vector2i:
	var mejor := Vector2i(-1, -1)
	var libres := p.sim.donde_construir(quien, FUERTE)
	for k in libres.size():
		var c := Vector2i(k % Mapa3D.LADO, k / Mapa3D.LADO)
		if libres[k] and (mejor.x < 0 or Vector2(c).distance_to(cerca) < Vector2(mejor).distance_to(cerca)) and sirve.call(c):
			mejor = c
	return mejor


# Lo manda a construir y adelanta hasta que la obra va por ese avance. Si justo pasa alguien por ahí cuando llega, el juego lo deja sin construir: otra vez
func _construir(donde: Vector2i, hasta: float) -> bool:
	var v := _constructores()
	if not _comprobar(v.size() > 0, "no hay quién construya"):
		return false
	_pedir(p.sim.construir(v[0], FUERTE, donde.x, donde.y), "construir en %s" % donde)
	for k in 5:
		if _adelantar(300, func() -> bool: return _parte(donde) >= 0.0):
			break
		p.sim.construir(v[0], FUERTE, donde.x, donde.y)
	return _comprobar(_adelantar(4000, func() -> bool: return _parte(donde) >= hasta), "en 4000 pasos no llegó a %.2f la obra de %s" % [hasta, donde])


# Los edificios que no traen su obra por piezas (obra_sola.gd): la primera vez que se ve uno en obra, o ardiendo, tampoco se para la imagen.
# Desde que las guaridas tienen sus piezas no queda ninguno: está por si se suma uno sin ellas
func _las_que_se_hacen_solas(aca: Vector2i) -> void:
	_ir(aca)
	await _mirar(20)
	r["programas_solas"] = {}
	for clave: String in e.escenas:
		if not clave.begins_with("edificio"):
			continue
		var n: Edificio3D = load(e.escenas[clave]).instantiate()
		if ObraSola.hace_falta(n):
			var antes := _programas()
			n.etapa = 1
			e.add_child(n)
			n.position = Vector3(aca.x + 1.5 - Mapa3D.MITAD, p.mapa.altura(aca.x + 1.5 - Mapa3D.MITAD, aca.y + 1.5 - Mapa3D.MITAD), aca.y + 1.5 - Mapa3D.MITAD)
			n.mostrar_obra(0.5, true)
			await _mirar(3)
			n.mostrar_vida(0.2)
			await _mirar(3)
			r.programas_solas[clave] = _programas() - antes
		n.free()
	_comprobar(r.programas_solas.values().all(func(k: int) -> bool: return k == 0), "la primera vez que se ven en obra, la placa arma programas y la imagen se para: %s" % r.programas_solas)


func _de_una_persona() -> void:
	var casa: PackedInt32Array
	for t: PackedInt32Array in _filas(p.sim.pueblos(), Simulacion.PUEBLO_CAMPOS):
		if t[Simulacion.PUEBLO_PROPIO]:
			casa = t
	var raza := p.sim.razas(casa[Simulacion.PUEBLO_RECNO])[Simulacion.RAZA_RAZA]
	var entrenar := func() -> bool: return p.sim.puedo(Simulacion.ORDEN_ENTRENAR, PackedInt32Array(), PackedInt32Array([casa[Simulacion.PUEBLO_RECNO], CONSTRUCCION, raza, 2])) == 0
	_adelantar(200, entrenar)
	_pedir(p.sim.entrenar(casa[Simulacion.PUEBLO_RECNO], CONSTRUCCION, raza, 2), "entrenar constructores")
	if not _comprobar(_adelantar(2000, func() -> bool: return _constructores().size() == 2), "no salieron los constructores"):
		return
	var pueblo := Vector2(casa[Simulacion.PUEBLO_X1], casa[Simulacion.PUEBLO_Y1])
	var aca := _lugar(_constructores()[0], pueblo + Vector2(6, 6), func(c: Vector2i) -> bool: return Vector2(c).distance_to(pueblo) > 6.0)
	r["donde"] = str(aca)
	await _las_que_se_hacen_solas(aca)

	# de cero, mirándola: a la vista no se para la imagen, y el avance que se ve es el de la vida
	_momento = "1-empieza"
	_ir(aca)
	await _mirar(20)
	if not _construir(aca, 0.0):
		return
	var programas := _programas()
	var n := await _aparece(aca)
	if n == null:
		return
	await _mirar(4)
	r["programas"] = _programas() - programas
	_comprobar(r.programas == 0, "en la primera obra, la placa armó %d programas: la imagen se para" % r.programas)
	var z := n.piezas
	_comprobar(z._que == Piezas3D.OBRA and z._visto < 0.06, "la obra empieza en %.2f" % z._visto)
	_comprobar(z.numero == _fuerte(aca)[Simulacion.EDIFICIO_ID], "no sabe qué número de edificio es")
	var peor := [0.0, 0.0, z._visto]
	var brazo: Node3D = z._grua.grua_brazo
	var gira := {"antes": INF, "peor": 0.0, "todo": 0.0}
	var sigue := func() -> void:
		peor[0] = maxf(peor[0], absf(z._visto - _parte(aca)))
		peor[1] = maxf(peor[1], absf(z._visto - peor[2]))
		peor[2] = z._visto
		if brazo.visible:
			var hacia := brazo.basis.x
			var giro := atan2(-hacia.z, hacia.x)
			if gira.antes != INF:
				gira.peor = maxf(gira.peor, absf(angle_difference(gira.antes, giro)))
				gira.todo += absf(angle_difference(gira.antes, giro))
			gira.antes = giro
	await _mirar(400, func() -> bool: return _parte(aca) > 0.36, sigue)
	_comprobar(peor[0] < 0.06 and peor[1] < 0.02, "la obra se atrasa hasta %.3f y salta hasta %.3f" % [peor[0], peor[1]])
	# en ese rato lleva tres cargas y vuelve a buscar dos: si no le alcanza el tiempo entre una y otra, el brazo aparece de vuelta en la pila
	r["grua_gira"] = snappedf(rad_to_deg(gira.peor), 0.1)
	_comprobar(gira.todo > TAU and gira.peor < deg_to_rad(20.0), "la grúa gira %.0f grados en total, y hasta %.0f en un cuadro" % [rad_to_deg(gira.todo), rad_to_deg(gira.peor)])

	# en pausa no se mueve nada, y sigue desde ahí
	_momento = "2-pausa"
	p.poner_velocidad(0)
	await _cuadro()
	var quieto := [z._reloj, z._visto, z._nubes.reloj, z._grua_t]
	await _mirar(30)
	_comprobar(quieto == [z._reloj, z._visto, z._nubes.reloj, z._grua_t], "en pausa la obra se mueve")
	p.poner_velocidad(0)
	await _mirar(5)
	_comprobar(z._reloj > quieto[0] and p.velocidad > 0, "después de la pausa la obra no sigue")

	# guardar a la mitad, y cargarla: está como estaba, sin armarse de nuevo
	_momento = "3-antes de guardar"
	await _mirar(900, func() -> bool: return _parte(aca) >= 0.5)
	var ruta := OS.get_user_data_dir().path_join("obra-%d.SAV" % OS.get_process_id())
	var iba := _parte(aca)
	_comprobar(p.guardar(ruta, true), "no se pudo guardar")
	await _mirar(30)
	_comprobar(p.empezar({"partida": ruta}, 0), "no se pudo cargar")
	DirAccess.remove_absolute(ruta)
	_momento = "4-cargada"
	e = p.entidades
	_el_fuerte_comun()
	p.velocidad = 0
	_ir(aca)
	n = _nodo(aca)
	z = n.piezas
	await _mirar(3)
	_comprobar(z._quieto and z._grua.grua_brazo.is_visible_in_tree(), "cargada en pausa, a la obra le falta la grúa")
	p.poner_velocidad(12)
	_comprobar(z._que == Piezas3D.OBRA and absf(z._visto - iba) < 0.011 and z._pendientes.is_empty() and z._reloj - z._subio > 5.0, "cargada, la obra iba por %.2f, y se ve %.2f" % [iba, z._visto])
	await _mirar(60)

	# lejos no trabaja, y al volver está por donde va
	_ir(Vector2i(aca.x + 100 if aca.x < 100 else aca.x - 100, aca.y))
	await _mirar(3)
	iba = z._visto
	await _mirar(90)
	_comprobar(not z.is_processing() and z._visto == iba and _parte(aca) > iba + 0.01, "la obra a cien casilleros trabaja")
	_ir(aca)
	await _mirar(2)
	_comprobar(z.is_processing() and absf(z._visto - _parte(aca)) < 0.011 and z._pendientes.is_empty() and z._grua.grua_brazo.is_visible_in_tree(), "de vuelta, la obra va por %.2f y se ve %.2f" % [_parte(aca), z._visto])
	await _mirar(30)

	# cancelarla: se desarma y se va
	_momento = "5-cancelada"
	_pedir(p.sim.cancelar_obra(_fuerte(aca)[Simulacion.EDIFICIO_RECNO]), "cancelar la obra")
	await _mirar(10, func() -> bool: return n.motivo != "")
	_comprobar(n.motivo == "destruido" and z._que == Piezas3D.CAYENDO, "cancelada, dice «%s» y está en %d" % [n.motivo, z._que])
	await _se_vuelcan(aca, "cancelada")
	var ya := z._t
	r["cancelada"] = snappedf(await _hasta_que_se_va(n) + ya, 0.1)

	# al terminarla, a toda velocidad, queda el modelo de siempre
	_momento = "6-terminada"
	if not _construir(aca, 0.6):
		return
	n = await _aparece(aca)
	if n == null:
		return
	p.poner_velocidad(Partida3D.SIN_LIMITE)
	p.pasos_por_cuadro = 20
	var vuelcan := [false]
	_comprobar(await _mirar(240, func() -> bool: return _limpio(n), func() -> void: vuelcan[0] = vuelcan[0] or _banderas(aca) != null),
			"terminada, no vuelve al modelo de siempre: está en %d" % n.piezas._que)
	_comprobar(vuelcan[0], "terminada, las banderas de las esquinas se borran")
	p.poner_velocidad(12)
	p.pasos_por_cuadro = 0

	# un vecino pegado, y los dos vendidos a la vez no se tocan; encima del primero se construye enseguida
	var pegado := _lugar(_constructores()[0], Vector2(aca), func(c: Vector2i) -> bool: return Rect2i(aca, Vector2i(3, 3)).grow(1).intersects(Rect2i(c, Vector2i(3, 3))))
	r["vecino"] = str(pegado)
	_momento = "7-con un vecino"
	if pegado.x < 0 or not _construir(pegado, 0.97):
		return
	_ir(aca, 18.0)
	var vecino := await _aparece(pegado)
	if vecino == null:
		return
	await _elegir(aca, pegado)
	await _mirar(400, func() -> bool: return _limpio(vecino))
	await _mirar(20)
	_momento = "8-vendida, y otra encima"
	_pedir(p.sim.vender(_fuerte(aca)[Simulacion.EDIFICIO_RECNO]), "vender")
	n = _nodo(aca)
	await _mirar(30, func() -> bool: return n.motivo != "")
	_comprobar(n.motivo == "destruido" and n.piezas._que == Piezas3D.CAYENDO, "vendido, dice «%s»" % n.motivo)
	vecino = _nodo(pegado)
	_comprobar(vecino.motivo == "" and _limpio(vecino), "se vendió uno y se movió el de al lado")
	var id := n.get_instance_id()
	_pedir(p.sim.construir(_constructores()[0], FUERTE, aca.x, aca.y), "construir donde se vendió")
	var llego := await _mirar(400, func() -> bool: return _fuerte(aca).size() > 0)
	r["encima_a_los"] = snappedf(n.piezas._t, 0.1) if is_instance_id_valid(id) else -1.0
	_comprobar(llego, "no llegó a construir encima")
	var nueva := await _aparece(aca)
	_comprobar(nueva != null and nueva.piezas._que == Piezas3D.OBRA, "la obra nueva no se ve")
	await _mirar(int((Entidades3D.APURO + 0.2) * CPS), func() -> bool: return not is_instance_id_valid(id))
	_comprobar(not is_instance_id_valid(id), "construyen encima y lo vendido sigue ahí")
	await _mirar(60)
	_comprobar(p.sonido.golpes.size() > 3, "construyendo a la vista suenan %d golpes" % p.sonido.golpes.size())
	r["golpes"] = p.sonido.golpes.size()

	# a toda velocidad entran cuatro fotos en un cuadro, y esto se cae en la primera: también deja su ruina
	_momento = "9-vendida a toda velocidad"
	id = vecino.get_instance_id()
	p.poner_velocidad(Partida3D.SIN_LIMITE)
	p.pasos_por_cuadro = 4 * Partida3D.FOTO_CADA
	_pedir(p.sim.vender(_fuerte(pegado)[Simulacion.EDIFICIO_RECNO]), "vender a toda velocidad")
	await _mirar(10, func() -> bool: return _fuerte(pegado).is_empty())
	p.poner_velocidad(12)
	p.pasos_por_cuadro = 0
	await _mirar(30)
	_comprobar(is_instance_id_valid(id) and vecino.motivo == "destruido", "lo que se cae a toda velocidad no deja ruina")
