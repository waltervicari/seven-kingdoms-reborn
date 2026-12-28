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
	OS.set_environment("SKCONFIG", habia)
	if not habia:
		OS.unset_environment("SKCONFIG")
	for a in DirAccess.get_files_at(_carpeta):
		DirAccess.remove_absolute(_carpeta.path_join(a))
	DirAccess.remove_absolute(_carpeta.path_join("traspaso"))
	DirAccess.remove_absolute(_carpeta)
	p.set_process(true)
	return {"cuantas": hechas, "ms_probar": probar, "ms_apartar": apartar}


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
