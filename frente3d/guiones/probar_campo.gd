# El campo (G-70): que sea el mismo antes de guardar y después de cargar, y que donde se empieza a construir cambie de a poco. La llama comprobar3d.gd con
# --prueba=campo. Necesita la placa: los mapas que se ven no son los que calcula Relieve mientras están cambiando. GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

const CERCA := 30.0            # a cuántos casilleros de la cámara tiene que ser la obra que se mira

var p: Partida3D
var falla: Callable


func _init(partida: Partida3D, avisa: Callable) -> void:
	p = partida
	falla = avisa


func correr() -> Dictionary:
	var r := {}
	r["obra"] = await _una_obra_nueva()
	r["guardada"] = _guardar_y_cargar()
	r["encima"] = _guardar_encima()
	r["danadas"] = await load("res://guiones/probar_carga.gd").new(p, falla).correr()
	return r


func _comprobar(bien: bool, que: String) -> void:
	if not bien:
		falla.call(que)


# De a un paso, hasta que en algún lugar cerca de la cámara empiece una obra: en ese cuadro el suelo se tiene que ver igual que en el de antes
func _una_obra_nueva() -> Dictionary:
	var m := p.mapa
	p.set_process(false)
	m.set_process(false)
	m.vegetacion.seguir(p.camara.centro())
	var tope := p.pasos + 3000
	while p.pasos < tope and p.sigue:
		m._process(10.0)
		var conocidos := {}
		for i in range(0, p.sim.edificios().size(), Simulacion.EDIFICIO_CAMPOS):
			conocidos[p.sim.edificios()[i + Simulacion.EDIFICIO_ID]] = true
		p._paso()
		var e := p.sim.edificios()
		var nueva := Vector2.INF
		for i in range(0, e.size(), Simulacion.EDIFICIO_CAMPOS):
			var c := Vector2(e[i + Simulacion.EDIFICIO_X1], e[i + Simulacion.EDIFICIO_Y1]) - Vector2.ONE * (Mapa3D.MITAD - 1.5)
			if not conocidos.has(e[i + Simulacion.EDIFICIO_ID]) and c.distance_to(p.camara.blanco) < CERCA:
				nueva = c
		p._mostrar_foto(1.0 / 12.0)
		if nueva == Vector2.INF:
			continue
		_comprobar(not m._se_pisa.is_empty(), "empezó una obra en %s y el suelo cambió de una vez" % (nueva + Vector2.ONE * Mapa3D.MITAD))
		var cambian := m._se_pisa.size()
		for s: int in m._se_pisa:
			var era := m.relieve.antes(s)
			_comprobar(era and m._como_se_ve(s, m.relieve.antes(s)) == era and m._parte(s) == 0.0, "el sector %d ya no se ve como un paso antes" % s)
		m.vegetacion.seguir(p.camara.centro())
		m._process(Mapa3D.SE_PISA * 0.5)
		_comprobar(m._se_pisa.size() == cambian, "a la mitad del tiempo, el suelo ya terminó de cambiar")
		m._process(Mapa3D.SE_PISA)
		_comprobar(m._se_pisa.is_empty(), "el suelo no termina de cambiar")
		for k in 60:
			m.vegetacion.seguir(p.camara.centro())
		m._process(10.0)
		_comprobar(m.vegetacion._mudan.is_empty(), "las plantas no terminan de cambiar")
		await p.get_tree().process_frame
		return {"paso": p.pasos, "sectores": cambian}
	falla.call("en 3.000 pasos no empezó ninguna obra cerca de la cámara")
	return {}


# Si no se puede escribir, quedan la partida que estaba y su campo, también las automáticas; y un campo que quedó de otra no se usa. Los nombres provisorios son
# enlaces a /dev/full, que es un disco sin lugar; Godot no abre ésos, y el del campo es una carpeta
func _guardar_encima() -> int:
	var carpeta := OS.get_user_data_dir().path_join("encima-%d" % OS.get_process_id())
	var habia := OS.get_environment("SKCONFIG")
	var archivo := p.archivo
	DirAccess.make_dir_recursive_absolute(carpeta)
	OS.set_environment("SKCONFIG", carpeta)      # las automáticas van ahí
	p.archivo = carpeta.path_join("X.SAV")
	var aparte := OS.get_user_data_dir().path_join("simulacion/guardando")      # la carpeta de la simulación, si no se le dice otra
	var probadas := 0
	for caso: Array in [["X", func() -> void: p.guardar(carpeta.path_join("X.SAV"), true)], ["AUTO3D", p._guardar_sola]]:
		for vez in 2:                  # nueva, y encima
			p._paso()
			caso[1].call()
		var suyas := ["AUTO3D", "AUTO3D2"] if caso[0] == "AUTO3D" else ["X"]
		var antes := _hay(carpeta)
		for nombre: String in suyas:
			_comprobar(_su_campo(carpeta, nombre), "%s quedó sin su campo" % nombre)
		_comprobar(antes.size() == 2 if caso[0] == "X" else antes.size() == 6, "de más o de menos: %s" % [antes.keys()])
		for tapado: String in [aparte.path_join("SAVING.TMP"), carpeta.path_join(caso[0] + ".SAV.parte"), carpeta.path_join(caso[0] + ".CAMPO.parte")]:
			p._paso()
			var del_campo := tapado.ends_with(".CAMPO.parte")
			_comprobar((DirAccess.make_dir_absolute(tapado) if del_campo else OS.execute("ln", ["-s", "/dev/full", tapado])) == 0, "no se pudo tapar %s" % tapado)
			caso[1].call()
			var ahora := _hay(carpeta)
			if del_campo:
				DirAccess.remove_absolute(tapado)
				_comprobar(ahora[caso[0] + ".SAV"] != antes[caso[0] + ".SAV"] and not _su_campo(carpeta, caso[0]), "%s sin su campo: se guarda igual, y el de antes no se usa" % caso[0])
			else:
				_comprobar(ahora == antes, "%s: al fallar en %s, la carpeta no quedó como estaba: %s" % [caso[0], tapado.get_file(), ahora.keys()])
			_comprobar(not DirAccess.get_files_at(aparte).has("SAVING.TMP"), "quedó una a medias")
			probadas += 1
		caso[1].call()
		_comprobar(_su_campo(carpeta, caso[0]), "%s: con lugar otra vez, el campo no es el suyo" % caso[0])
	for a in DirAccess.get_files_at(carpeta):
		DirAccess.remove_absolute(carpeta.path_join(a))
	DirAccess.remove_absolute(carpeta)
	if habia:
		OS.set_environment("SKCONFIG", habia)
	else:
		OS.unset_environment("SKCONFIG")
	p.archivo = archivo
	return probadas


func _hay(carpeta: String) -> Dictionary:
	var hay := {}
	for a in DirAccess.get_files_at(carpeta):
		hay[a] = FileAccess.get_md5(carpeta.path_join(a))
	return hay


func _su_campo(carpeta: String, nombre: String) -> bool:
	var otro := Mapa3D.new()
	var esta := otro.recordar_de(carpeta.path_join(nombre + ".SAV"))
	otro.free()
	return esta


# Lo que se ve del suelo y todo lo que hay sembrado, comparados número por número
func _guardar_y_cargar() -> Dictionary:
	var antes := _el_campo()
	var ruta := OS.get_user_data_dir().path_join("campo-%d.SAV" % OS.get_process_id())
	_comprobar(p.guardar(ruta, true), "no se pudo guardar")
	var suya := FileAccess.get_file_as_bytes(ruta)
	var campo := FileAccess.get_file_as_bytes(Mapa3D.campo_de(ruta))
	_comprobar(p.sim.guardar(ruta, p._mira(), true), "no se pudo guardar otra vez")
	var del_juego := FileAccess.get_file_as_bytes(ruta)
	_comprobar(p.mapa.anotar_en(ruta) and FileAccess.get_file_as_bytes(ruta) == del_juego and del_juego.size() == suya.size(), "el 3D le cambió algo al .SAV que escribe el juego")
	suya = del_juego
	campo = FileAccess.get_file_as_bytes(Mapa3D.campo_de(ruta))
	_comprobar(p.empezar({"partida": ruta}, 0), "no se pudo cargar")
	_comprobar(p.mapa._se_pisa.is_empty() and p.mapa._crece.is_empty(), "al cargar, lo que ya estaba construido aparece de a poco")
	var despues := _el_campo()
	for que: String in antes:
		_comprobar(antes[que] == despues[que], "al cargar cambia el campo: %s" % que)
	# si el 2D guarda otra encima, o una se copia sin su campo, se abre igual, y los campos se eligen de nuevo
	var otro := Mapa3D.new()
	var otra := suya.duplicate()
	otra[-1] = otra[-1] ^ 1
	for caso: Array in [[otra, campo, "de otra partida"], [suya, campo.slice(1), "sin la firma"], [suya, PackedByteArray(), "vacío"]]:
		for q: Array in [[ruta, caso[0]], [Mapa3D.campo_de(ruta), caso[1]]]:
			var f := FileAccess.open(q[0], FileAccess.WRITE)
			f.store_buffer(q[1])
			f.close()
		_comprobar(not otro.recordar_de(ruta), "usó un campo %s" % caso[2])
	DirAccess.remove_absolute(Mapa3D.campo_de(ruta))
	_comprobar(not otro.recordar_de(ruta), "encontró un campo donde no hay")
	otro.free()
	_comprobar(p.empezar({"partida": ruta}, 0), "sin el campo, la partida no se abre")
	DirAccess.remove_absolute(ruta)
	return {"caminos": antes.memoria, "adornos": antes.adornos.size(), "bytes": campo.size()}


func _el_campo() -> Dictionary:
	var m := p.mapa
	while m.relieve.continuar(Relieve.SECTORES * Relieve.SECTORES).size():
		pass
	var r := {"memoria": m.relieve.memoria().size()}
	for t: Array in [["altura", Relieve.ALTURAS], ["tierra y pasto", Relieve.MASCARAS], ["charcos y claros", Relieve.ZONAS]]:
		r[t[0]] = hash(m.relieve.textura(t[1], 0, 0, Relieve.MUESTRAS, Relieve.MUESTRAS))
	var adornos := {}
	for s in Relieve.SECTORES_ROCA * Relieve.SECTORES_ROCA:
		for cosa in m.relieve.decorado(s, m.vegetacion._variantes.merged(m.vegetacion._de_cultivo), m.vegetacion._tapado).values():
			adornos[hash(cosa)] = true
	r["adornos"] = adornos
	return r
