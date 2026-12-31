# Cargar un archivo que no sirve (G-108): avisa, y la partida que se estaba jugando sigue igual, en pausa; desde la portada, vuelve a la lista. Los cortes en muchos
# puntos y los bytes al azar se prueban sin Godot, en ./sk probar guardados. La llama probar_campo.gd. GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

var p: Partida3D
var falla: Callable
var _carpeta := ""
var _buena := PackedByteArray()


func _init(partida: Partida3D, avisa: Callable) -> void:
	p = partida
	falla = avisa


func _comprobar(bien: bool, que: String) -> void:
	if not bien:
		falla.call(que)


func correr() -> Dictionary:
	_carpeta = OS.get_user_data_dir().path_join("danadas-%d" % OS.get_process_id())
	DirAccess.make_dir_recursive_absolute(_carpeta)
	var habia := OS.get_environment("SKCONFIG")
	OS.set_environment("SKCONFIG", _carpeta)
	p.set_process(false)
	var buena := _carpeta.path_join("BUENA.SAV")
	_comprobar(p.guardar(buena, true), "no se pudo guardar")
	_buena = FileAccess.get_file_as_bytes(buena)
	_comprobar(p.empezar({"partida": buena, "velocidad": 12}, 0) and p.sim.estado().velocidad == 12, "no queda a la velocidad de una nueva")
	for k in 5:
		p._paso()                      # que la que está en curso no sea la guardada
	p._sacar_foto()
	p.camara.mirar(p.camara.blanco.x + 3.0, p.camara.blanco.y - 2.0, 31.0, 5.0, 40.0)
	p.velocidad = 7
	var antes := _como_esta()
	var mapa := p.mapa
	var hechas := 0
	for nombre: String in _danadas():
		var ruta := _escribir(nombre)
		await p.elegir({"partida": ruta})
		_comprobar(p.mapa == mapa and _como_esta() == antes, "%s: la partida en curso cambió" % nombre)
		await _retratar("en-partida-" + nombre)
		_avisa(nombre, "no_esta" if nombre == "borrada" else "no_sirve", true)
		hechas += 1
	# y si se probó y falla igual, vuelve la que estaba, con una copia
	p.comprueba = false
	for nombre: String in ["700 bytes", "sin el final", "de otra versión"]:
		await p.elegir({"partida": _escribir(nombre)})
		var que := _en_que_cambio(antes)
		_comprobar(p.mapa != mapa and que == "", "%s, sin probarla antes: no volvió la que estaba: %s" % [nombre, que])
		_avisa(nombre, "no_sirve", true)
		hechas += 1
	p.comprueba = true
	_comprobar(DirAccess.get_directories_at(_carpeta.path_join("traspaso")).is_empty(), "quedó una copia de más")
	p.interfaz.menu.cerrar()
	p._paso()
	_comprobar(p.sigue and p.sim.error() == "" and p.sim.estado().cuadro == antes.estado.cuadro + 1, "la que estaba no sigue")
	# lo que no contesta: un disco colgado, que se espera un rato y nada más, y una tubería. La configuración es lo primero que lee el otro proceso
	var colgada := _carpeta.path_join("colgada")
	DirAccess.make_dir_absolute(colgada)
	OS.execute("mkfifo", [colgada.path_join("config.txt"), _carpeta.path_join("TUBO.SAV")])
	var espero := Time.get_ticks_msec()
	_comprobar(p.sim.sirve(buena, {"config": colgada}) and Time.get_ticks_msec() - espero in range(7000, 12000), "no se cansa de esperar a los 8 segundos: %d ms" % (Time.get_ticks_msec() - espero))
	espero = Time.get_ticks_msec()
	_comprobar(not p.sim.sirve(_carpeta.path_join("TUBO.SAV"), {}) and Time.get_ticks_msec() - espero < 1000, "una tubería no es una partida")
	DirAccess.remove_absolute(colgada.path_join("config.txt"))
	DirAccess.remove_absolute(colgada)
	DirAccess.remove_absolute(_carpeta.path_join("TUBO.SAV"))
	# lo que agrega a una carga normal: probar el archivo, y apartar la que está
	var empezo := Time.get_ticks_usec()
	_comprobar(p.sim.sirve(buena, {}), "una buena no sirve")
	var probar := (Time.get_ticks_usec() - empezo) / 1000.0
	empezo = Time.get_ticks_usec()
	var copia := p.clasica.apartar()
	var apartar := (Time.get_ticks_usec() - empezo) / 1000.0
	_comprobar(not copia.is_empty(), "no se pudo apartar la que está")
	# lo dañado es lo que dejó el traspaso al lado: se abre sin eso
	var agregado: String = copia.carpeta.path_join("IDA.TRASPASO")
	var bytes := FileAccess.get_file_as_bytes(agregado)
	_comprobar(bytes.size() > 200, "no hay .TRASPASO")
	for k in range(80, bytes.size() - 4):      # la firma y el final, bien
		bytes[k] = 0x7f
	_poner(agregado, bytes)
	_comprobar(p.empezar({"partida": copia.carpeta.path_join("IDA.SAV")}, 0) and not FileAccess.file_exists(agregado), "con el .TRASPASO dañado, no se abre sin él")
	p.clasica.soltar(copia)
	# desde la portada
	p.dejar()
	for nombre: String in ["la mitad", "borrada"]:
		await p.elegir({"partida": _escribir(nombre)})
		await _retratar("portada-" + nombre)
		_comprobar(not p.hay_partida, "%s, desde la portada: quedó una partida" % nombre)
		_avisa(nombre, "no_esta" if nombre == "borrada" else "no_sirve", false)
		hechas += 1
	await p.elegir({"partida": buena})
	_comprobar(p.hay_partida and not p.interfaz.menu.visible and p.sim.estado().semilla == antes.estado.semilla, "después de las que no sirven, la buena no se abre")
	await _mientras_se_arma(buena)
	OS.set_environment("SKCONFIG", habia)
	if not habia:
		OS.unset_environment("SKCONFIG")
	for a in DirAccess.get_files_at(_carpeta):
		DirAccess.remove_absolute(_carpeta.path_join(a))
	DirAccess.remove_absolute(_carpeta.path_join("traspaso"))
	DirAccess.remove_absolute(_carpeta)
	p.set_process(true)
	return {"cuantas": hechas, "ms_probar": probar, "ms_apartar": apartar}


# El mundo se arma de a poco (V-05): el menú sigue vivo, nada avanza, no se lo puede cerrar ni tocar, y queda lo mismo que de una vez. Y si en el medio se pide otra, o
# se la deja, no queda nada de la primera
func _mientras_se_arma(buena: String) -> void:
	var m := p.interfaz.menu
	p.set_process(true)
	_comprobar(p.empezar({"partida": buena}, 0), "no se abre de una vez")
	await p._de_a_poco()
	var de_una := _el_mundo()
	var estado := p.sim.estado()
	m.abrir()
	p.elegir({"partida": buena})
	var cuadros := 0
	var iba := -1
	while m.empieza and cuadros < 2000:
		cuadros += 1
		var esc := InputEventKey.new()
		esc.keycode = KEY_ESCAPE
		esc.pressed = true
		p._input(esc)
		_comprobar(m.visible and p.sim.texto("preparando").left(8) in m._aviso, "mientras se arma, Esc cierra el menú o se va el cartel: «%s»" % m._aviso)
		_comprobar(m.find_children("*", "Control", true, false).all(func(c: Control) -> bool: return not (c is BaseButton and c.is_visible_in_tree())), "mientras se arma hay un botón a la vista")
		if p._armando and "%" in m._aviso:
			var va := _por_donde_va()
			_comprobar(va >= iba, "el porcentaje va para atrás: %d después de %d" % [va, iba])
			iba = va
		_comprobar(p.sim.estado().cuadro == estado.cuadro, "la partida avanza mientras se arma")
		await p.get_tree().process_frame
	_comprobar(cuadros > 5 and iba > 50, "se armó de una vez: %d cuadros, hasta %d %%" % [cuadros, iba])
	_comprobar(p.hay_partida and not m.visible and not p.preparando, "no quedó en la partida")
	p.set_process(false)
	var de_a_poco := _el_mundo()
	_comprobar(de_a_poco == de_una, "de a poco no queda el mismo mundo: %s" % [_diferencia(de_una, de_a_poco)])
	p.set_process(true)
	var era := p.respira_ms
	p.respira_ms = 0
	for otra: String in ["elegir", "empezar", "dejar"]:
		for hasta: int in ([0, 12, 36, 60, 75, 88, 97] if otra == "elegir" else [12, 75]):      # leyendo los modelos, con el mundo a medio poner, y al final
			m.abrir()
			p.elegir({"semilla": 7, "reinos": 3})
			await p.get_tree().process_frame
			while (p.preparando and not p._armando) or (p._armando and _por_donde_va() < hasta):
				await p.get_tree().process_frame
			_comprobar(p._armando, "%s, al %d %%: ya estaba" % [otra, hasta])
			match otra:
				"elegir": await p.elegir({"partida": buena})
				"empezar": p.empezar({"partida": buena}, 0)
				"dejar": p.dejar()
			var es: int = p.sim.estado().get("semilla", 0)
			for k in 30:
				await p.get_tree().process_frame
			_comprobar(not p._armando and not p.preparando and not m.empieza and p._viejos.is_empty() and p._sin_dibujo.is_empty() and not p.get_tree().node_added.is_connected(p._entro), "%s en el medio: quedó algo a medio armar" % otra)
			_comprobar(p.find_children("*", "Mapa3D", true, false).size() <= 1 and p.find_children("*", "Entidades3D", true, false).size() <= 1, "%s en el medio: quedaron dos mundos" % otra)
			if otra != "dejar":
				_comprobar(p.hay_partida and not m.visible and es == estado.semilla and p.archivo == buena, "%s en el medio: no queda la segunda" % otra)
			else:
				_comprobar(not p.hay_partida and m.visible, "dejarla en el medio: no queda en el menú")
	# se elige y se la deja antes de que empiece
	m.abrir()
	p.elegir({"semilla": 7, "reinos": 3})
	p.dejar()
	for k in 5:
		await p.get_tree().process_frame
	_comprobar(not p.hay_partida and not p.preparando and not m.empieza and m.visible and m._aviso == "", "dejarla antes de empezar: empezó igual, o avisa algo: «%s»" % m._aviso)
	# la simulación queda en error en el medio, como cuando se corta la red: vuelve al menú y lo dice
	p.respira_ms = era
	for hasta: int in [12, 60]:
		p.elegir({"semilla": 42, "reinos": 4})
		await p.get_tree().process_frame
		while (p.preparando and not p._armando) or (p._armando and _por_donde_va() < hasta):
			await p.get_tree().process_frame
		_comprobar(p._armando, "un error al %d %%: ya estaba" % hasta)
		p.sonido.pidio = -1
		p.sonido._otro_tema()
		_comprobar(p.sonido.pidio == -1, "mientras se arma empieza la música del menú")
		Engine.print_error_messages = false
		p.sim.seguir()                   # no hay ningún final después del que seguir
		Engine.print_error_messages = true
		for k in 60:
			if not m.empieza:
				break
			await p.get_tree().process_frame
		_comprobar(not p.hay_partida and not p.preparando and not p._armando and not m.empieza and not p.sim.activa() and p._viejos.is_empty(), "un error al %d %%: la partida no se deja" % hasta)
		_comprobar(m.visible and m.hoja == "portada" and m._aviso == p.sim.texto("no_empezo"), "un error al %d %%: el menú no lo dice: %s, «%s»" % [hasta, m.hoja, m._aviso])
		_comprobar([p.mapa, p.entidades].all(func(n: Node3D) -> bool: return n == null or not n.visible), "un error al %d %%: el mundo a medio armar queda a la vista" % hasta)
	await p.elegir({"partida": buena})
	p.set_process(false)


func _por_donde_va() -> int:
	var a := p.interfaz.menu._aviso
	return int(a.trim_suffix(" %").get_slice(" ", a.count(" ") - 1)) if "%" in a else 0


# Todo lo que se dibuja del mundo, cuántas veces y dónde: [qué es, qué malla, el lugar, lo que lleva adentro] -> cuántos. Sin lo que se mueve solo
func _el_mundo() -> Dictionary:
	var r := {}
	for de: Node in [p.mapa, p.entidades]:
		for n: GeometryInstance3D in de.find_children("*", "GeometryInstance3D", true, false):
			if n.is_queued_for_deletion() or n is GPUParticles3D:
				continue
			var malla: Mesh = n.multimesh.mesh if n is MultiMeshInstance3D and n.multimesh else n.mesh if n is MeshInstance3D else null
			var muchas: MultiMesh = n.multimesh if n is MultiMeshInstance3D else null
			var es := str([n.get_class(), String(malla.resource_path) if malla else "", malla.get_aabb() if malla else AABB(), n.global_transform if n.is_inside_tree() else n.transform, n.is_visible_in_tree(),
					hash(muchas.buffer.slice(0, muchas.visible_instance_count * 20 if muchas.visible_instance_count >= 0 else muchas.buffer.size())) if muchas and de == p.mapa else 0])
			r[es] = r.get(es, 0) + 1
	return r


func _diferencia(a: Dictionary, b: Dictionary) -> Array:
	var r := []
	for k: String in a:
		if b.get(k, 0) != a[k]:
			r.append("falta %s" % k.left(260))
	for k: String in b:
		if a.get(k, 0) != b[k]:
			r.append("sobra %s" % k.left(260))
	return [r.size()] + r.slice(0, 6)


# nombre -> qué bytes; null, ninguno: se borró un instante antes
func _danadas() -> Dictionary:
	var n := _buena.size()
	var otra := _buena.duplicate()
	var cabecera := _buena.decode_u16(0) + 2      # el registro lleva adelante cuánto mide, y después viene la versión
	otra.encode_s16(cabecera, 30000)
	var pisada := _buena.duplicate()
	var azar := RandomNumberGenerator.new()
	azar.seed = 108
	for k in 60:
		pisada[azar.randi_range(cabecera, n - 1)] = azar.randi_range(0, 255)
	return {"vacía": PackedByteArray(), "700 bytes": _buena.slice(0, 700), "un cuarto": _buena.slice(0, n / 4), "la mitad": _buena.slice(0, n / 2), "sin el final": _buena.slice(0, n - 50),
			"sin el último byte": _buena.slice(0, n - 1), "de otra versión": otra, "con bytes pisados": pisada, "borrada": null}


func _escribir(nombre: String) -> String:
	var ruta := _carpeta.path_join("MALA.SAV")
	var bytes: Variant = _danadas()[nombre]
	if bytes == null:
		DirAccess.remove_absolute(ruta)
	else:
		_poner(ruta, bytes)
	return ruta


# Con --retratos=CARPETA, para mirarlas
func _retratar(nombre: String) -> void:
	if p.argumentos.has("retratos"):
		DirAccess.make_dir_recursive_absolute(p.argumentos.retratos)
		for k in 3:
			await RenderingServer.frame_post_draw
		p.get_viewport().get_texture().get_image().save_jpg(p.argumentos.retratos.path_join(nombre.replace(" ", "-") + ".jpg"), 0.9)


func _poner(ruta: String, bytes: PackedByteArray) -> void:
	var f := FileAccess.open(ruta, FileAccess.WRITE)
	f.store_buffer(bytes)
	f.close()


func _avisa(nombre: String, que: String, con_partida: bool) -> void:
	var m := p.interfaz.menu
	_comprobar(p.hay_partida == con_partida and m.visible and m.hoja == "cargar" and m._aviso == p.sim.texto(que) and not m.empieza, "%s: no avisa en la lista: %s «%s»" % [nombre, m.hoja, m._aviso])
	m.atras()
	_comprobar(m.hoja in (["principal"] if con_partida else ["portada", "un_jugador"]) or con_partida and not m.visible, "%s: al volver de la lista queda en %s" % [nombre, m.hoja])


func _como_esta() -> Dictionary:
	var c := p.camara
	return {"estado": p.sim.estado(), "unidades": p.sim.unidades(), "edificios": p.sim.edificios(), "sigue": p.sigue, "hay": p.hay_partida, "archivo": p.archivo, "velocidad": p.velocidad,
			"de_pausa": p._antes_de_pausa, "mira": c.blanco, "camara": [c.ancho, c.grados, c.giro]}


# El número que le pone la foto a cada cosa, y si la vio en la anterior, no son de la partida: al cargar empiezan de nuevo
func _en_que_cambio(antes: Dictionary) -> String:
	var ahora := _como_esta()
	var dice := ""
	for k: String in antes:
		if antes[k] is PackedInt32Array:
			var campos: int = Simulacion.UNIDAD_CAMPOS if k == "unidades" else Simulacion.EDIFICIO_CAMPOS
			var cuales := {}
			for n in mini(antes[k].size(), ahora[k].size()):
				if antes[k][n] != ahora[k][n] and n % campos != 0 and not (k == "unidades" and n % campos == Simulacion.UNIDAD_SEGUIDA):
					cuales[n % campos] = cuales.get(n % campos, 0) + 1
			if cuales or antes[k].size() != ahora[k].size():
				dice += "%s %d → %d, campos %s; " % [k, antes[k].size() / campos, ahora[k].size() / campos, cuales]
		elif antes[k] != ahora[k]:
			dice += "%s %s → %s; " % [k, antes[k], ahora[k]]
	return dice
