# Lo que se rompe por insistir: cargar y salir muchas veces, en cualquier momento, y jugar a toda velocidad con edificios que nacen, cambian de dueño y caen. Mira que
# no se vea nunca un bloque donde hay un modelo, que las tablas de las piezas estén en la placa sólo mientras alguien las usa, y que no quede nada tomado. La
# llama comprobar3d.gd con --prueba=aguante, y con --cuadros=N juega N cuadros y se va (--equis: con la X de la ventana). La corre ./sk probar aguante3d.
# GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

const VUELTAS := 28
const Memoria := preload("res://guiones/probar_memoria.gd")

var p: Partida3D
var e: Entidades3D
var falla: Callable
var r := {}
var _ya := {}                      # lo que ya se contó como falla


func _init(partida: Partida3D, avisa: Callable) -> void:
	p = partida
	falla = avisa


func correr() -> Dictionary:
	p.set_process(true)
	e = p.entidades
	if p.argumentos.has("cuadros"):
		p.velocidad = Partida3D.SIN_LIMITE
		await _cuadros(int(p.argumentos.cuadros))
		r["cuadros"] = int(p.argumentos.cuadros)
		r["leyendo"] = not Entidades3D._andando.is_empty()
		if p.argumentos.has("equis"):
			print("PRUEBA ", JSON.stringify(r))
			p.sonido.set_process(false)
			p.sonido.callar()
			var t := Time.get_ticks_msec()
			while Time.get_ticks_msec() - t < 100:      # como comprobar3d.gd: si se sale con algo sonando, Godot avisa que quedó memoria tomada
				await p.get_tree().process_frame
			p.get_window().propagate_notification(Node.NOTIFICATION_WM_CLOSE_REQUEST)
			while true:
				await p.get_tree().process_frame
		return r
	await _ida_y_vuelta()
	await _a_toda_velocidad()
	return r


func _comprobar(bien: bool, que: String) -> void:
	if not bien and not _ya.has(que):
		_ya[que] = true
		falla.call(que)


func _cuadros(cuantos: int) -> void:
	for k in cuantos:
		await p.get_tree().process_frame
		_revisar()


func _hasta_que_lea() -> void:
	for k in 3000:
		if not e.leyendo():
			return
		await _cuadros(1)
	_comprobar(false, "después de 3000 cuadros, todavía falta leer edificios: %s" % [e._faltan])


# En cada cuadro
func _revisar() -> void:
	if not p.hay_partida:
		return
	bloques(e, falla, _ya)
	for ruta: String in Piezas3D._juegos:
		var d: Dictionary = Piezas3D._juegos[ruta]
		for cual: String in d.tablas:
			var esta: bool = d.material.get_shader_parameter(cual) != null
			_comprobar(esta != d.usan[cual].is_empty(), "%s: %s %s en la placa, y la usan %d" % [ruta.get_file(), cual, "está" if esta else "no está", d.usan[cual].size()])
			_comprobar(d.usan[cual].keys().all(is_instance_id_valid), "%s: %s la tiene tomada uno que ya no existe" % [ruta.get_file(), cual])
	var nodos: Array = e._obras.values().map(func(o: Dictionary) -> Node3D: return o.nodo)
	nodos.append_array(e._se_van.map(func(v: Dictionary) -> Node3D: return v.nodo))
	for n in nodos:
		if is_instance_valid(n) and n is EdificioVivo and n.piezas and n.piezas._que != Piezas3D.EN_PIE:
			var z: Piezas3D = n.piezas
			_comprobar(z._d.material.get_shader_parameter("pz_tabla") != null, "%s se arma por piezas sin su tabla" % n.name)
			if z._que == Piezas3D.CAYENDO:
				_comprobar(z._d.material.get_shader_parameter("pz_derrumbe") != null or not z._d.tablas.has("pz_derrumbe"), "%s cae sin su tabla" % n.name)


## Los que se ven como un bloque aunque hay un modelo para ellos: ninguno, nunca.
static func bloques(de: Entidades3D, avisa: Callable, ya: Dictionary) -> void:
	for id: int in de._obras:
		var o: Dictionary = de._obras[id]
		if o.nodo or not o.edificio:
			continue
		var clave := de.clave_de(o.edificio[Simulacion.EDIFICIO_TIPO], o.edificio[Simulacion.EDIFICIO_MODELO])
		var e := de.sim.edificios()
		if not clave or ya.has("bloque " + clave) or not range(0, e.size(), Simulacion.EDIFICIO_CAMPOS).any(func(i: int) -> bool: return e[i + Simulacion.EDIFICIO_ID] == id):
			continue
		ya["bloque " + clave] = true
		avisa.call("%s se ve como un bloque%s" % [clave, ", en obra" if o.firma[1] else ""])


func _hay() -> Dictionary:
	return {"objetos": Performance.get_monitor(Performance.OBJECT_COUNT), "nodos": Performance.get_monitor(Performance.OBJECT_NODE_COUNT),
			"memoria_mb": snappedf(Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0, 0.1),
			"texturas_mb": snappedf(Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1048576.0, 0.1),
			"rss_mb": snappedf(Memoria.ocupa(), 0.1),
			"sueltos": Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT)}


# La misma partida guardada, otra y nuevas, cortadas a medio leer, a medio armar y a medio jugar; desde el menú y encima de la que se juega
func _ida_y_vuelta() -> void:
	var carpeta := OS.get_user_data_dir()
	var una := carpeta.path_join("aguante-%d-1.SAV" % OS.get_process_id())
	var otra := carpeta.path_join("aguante-%d-2.SAV" % OS.get_process_id())
	_comprobar(p.guardar(una, true), "no se pudo guardar")
	p.velocidad = Partida3D.SIN_LIMITE
	await _cuadros(200)
	_comprobar(p.guardar(otra, true), "no se pudo guardar la segunda")
	var cortadas := 0
	var medidas: Array[Dictionary] = []
	for k in VUELTAS:
		var mide := k % 7 == 6
		var como: Dictionary = {"partida": una} if mide else [{"partida": otra}, {"modo": "nueva", "semilla": 100 + k, "dificultad": 1, "reinos": 7}, {"partida": una}][k % 3]
		if k % 4 == 1:                   # por el menú principal, con lo que se leía a medio camino
			p.dejar()
			await _cuadros(k % 9)
		if k % 2:
			await p.elegir(como)
		else:
			_comprobar(p.empezar(como, 0), "vuelta %d: no empezó %s: %s" % [k, como, p.por_que_no])
			p.interfaz.menu.cerrar()
		e = p.entidades
		_comprobar(p.hay_partida, "vuelta %d: no quedó ninguna partida" % k)
		if mide:
			p.velocidad = 0
			await _hasta_que_lea()
			await _cuadros(30)
			medidas.append(_hay())
		else:
			p.velocidad = [Partida3D.SIN_LIMITE, 12, 0][k % 3]
			await _cuadros([0, 1, 3, 8, 21, 55, 144][k % 7])
			cortadas += int(e.leyendo())
	DirAccess.remove_absolute(una)
	DirAccess.remove_absolute(otra)
	r["vueltas"] = VUELTAS
	r["cortadas_a_medio_leer"] = cortadas
	r["medidas"] = medidas
	_comprobar(cortadas >= 8, "de %d vueltas, sólo %d se cortaron a medio leer: no se probó" % [VUELTAS, cortadas])
	for que: String in medidas[0]:       # la primera ya viene después de seis: lo que se carga una sola vez está
		var crece: float = medidas[-1][que] - medidas[1][que]
		# ni un objeto por partida: los 30 a 65 que quedaban antes, que parecían no molestar, tenían tomado el suelo entero (pelea_monstruos.gd)
		_comprobar(crece <= (14 * 8 if que == "objetos" else 14 * Memoria.TOPE if que == "rss_mb" else maxf(medidas[1][que] * 0.03, 5.0)), "la misma partida, %d vueltas después, tiene más %s: %s" % [VUELTAS - 14, que, medidas.map(func(m: Dictionary) -> float: return m[que])])


func _a_toda_velocidad() -> void:
	_comprobar(p.empezar({"semilla": 42, "reinos": 7, "dificultad": 4}, 11000), "no empezó la de máquinas")
	p.interfaz.menu.cerrar()
	e = p.entidades
	var pasa := {"nacen": 0, "cambian": 0, "caen": 0, "por_piezas": 0, "caen_a_la_vista": 0}
	var eran := {}
	var cayendo := {}
	var desde := p.pasos
	var k := 0
	p.pasos_por_cuadro = 10                # con una PC rápida entran más de cien, y así los cuadros son muchos en cualquiera
	while p.pasos < desde + 16000 and p.sigue and k < 20000:
		if k % 60 == 0:                    # de un lado a otro del mapa, donde haya algo roto o en obra, y cada tanto a velocidad normal
			var de: Array = e._por_piezas.keys() if e._por_piezas and k % 180 else e._obras.keys()
			var i: Dictionary = e._obras[de[k / 60 * 37 % de.size()]]
			p.camara.mirar(i.centro.x, i.centro.y)
			p.velocidad = 12 if k % 900 == 840 else Partida3D.SIN_LIMITE
		await _cuadros(1)
		k += 1
		var son := {}
		var f := p.sim.edificios()
		for i in range(0, f.size(), Simulacion.EDIFICIO_CAMPOS):
			son[f[i + Simulacion.EDIFICIO_ID]] = f[i + Simulacion.EDIFICIO_REINO]
		if eran:
			for id: int in son:
				pasa.nacen += int(not eran.has(id))
				pasa.cambian += int(eran.has(id) and eran[id] != son[id])
			for id: int in eran:
				pasa.caen += int(not son.has(id))
		eran = son
		pasa.por_piezas = maxi(pasa.por_piezas, e._por_piezas.size())
		for z: Piezas3D in Piezas3D._caen:
			cayendo[z.get_instance_id()] = true
	pasa.caen_a_la_vista = cayendo.size()
	pasa["pasos"] = p.pasos - desde
	pasa["cuadros"] = k
	_comprobar(pasa.nacen > 20 and pasa.cambian > 0 and pasa.caen > 5 and pasa.caen_a_la_vista > 0, "a toda velocidad pasó poco: %s" % pasa)
	p.pasos_por_cuadro = 0
	p.velocidad = 0
	await _hasta_que_lea()
	await _lo_que_tarda_en_subir()
	r["a_toda_velocidad"] = pasa


# Las tablas suben a la placa en el cuadro en que hacen falta: que no se note
func _lo_que_tarda_en_subir() -> void:
	var peor := {}
	for ruta: String in Piezas3D._juegos:
		var d: Dictionary = Piezas3D._juegos[ruta]
		for cual: String in d.tablas:
			if d.usan[cual].is_empty():
				var t := Time.get_ticks_usec()
				Piezas3D._prestar(d, cual, 1)
				RenderingServer.force_sync()
				peor[cual] = maxf(peor.get(cual, 0.0), (Time.get_ticks_usec() - t) / 1000.0)
				await p.get_tree().process_frame
				Piezas3D._devolver(d, cual, 1)
	r["subir_ms"] = peor
	_comprobar(peor.size() == 2 and peor.values().max() < 8.0, "subir una tabla a la placa tarda %s ms: se nota" % peor)
