# Para probar el juego en otra PC (G-75): se abre, corre solo cinco minutos por los lugares más pesados de una partida llena, con cada calidad, y deja un
# archivo de texto con la placa, el procesador, la memoria, los tiempos y la calidad que recomienda. No hay que tocar nada.
#   res://escenas/medir_pc.tscn -- --carpeta=DÓNDE --segundos=300 --tamano=1920x1080      ./sk medir-pc la corre así, en una pantalla virtual
# Sin --tamano usa la pantalla entera, que es lo que va a ver quien juegue; con él, dibuja aparte, como medir3d.gd.
# El archivo va a pasar de mano en mano: nada de nombres de usuario, de la PC ni de carpetas. GPL-3.0-or-later. Parte de 7k-moderno.
extends Node

const NOMBRE := "medida-de-esta-pc.txt"
# La partida y los lugares de ./sk probar costo3d (PARTIDA_LLENA y LUGARES_CAROS, en sk): así se puede comparar con lo ya medido
const PARTIDA := {"semilla": 387, "reinos": 7, "dificultad": 3}
const HASTA := "42000"
const LUGARES := {"bosque": "105,49,24", "ciudad": "35,180,24", "ciudad de lejos": "35,180,62", "de cerca": "189,49,9", "toda la tropa junta": "100,30,24"}
const JUNTA := "toda la tropa junta"
const NIVELES: Array[String] = ["media", "baja", "alta", "maxima"]      # primero la media: si algo se corta, es la que más dice
const ALCANZA := 33.4                  # ms: 30 cuadros por segundo, en el peor lugar, 95 de cada 100 cuadros
const ASIENTA := 0.8                   # segundos quieto en cada lugar antes de contar

var p: Partida3D
var _costo: Node
var _opciones := {}


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		_opciones[a.trim_prefix("--").get_slice("=", 0)] = a.get_slice("=", 1)
	var donde: Node = self
	if _opciones.has("tamano"):
		var t: PackedStringArray = _opciones.tamano.split("x")
		var v := SubViewport.new()
		v.size = Vector2i(int(t[0]), int(t[1]))
		v.size_2d_override = Vector2i(roundi(1080.0 * v.size.x / v.size.y), 1080)
		v.size_2d_override_stretch = true
		v.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		add_child(v)
		get_viewport().disable_3d = true
		donde = v
	else:
		DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	DisplayServer.screen_set_keep_on(true)
	await get_tree().process_frame
	var empezo := Time.get_ticks_msec()
	p = (load("res://escenas/partida3d.tscn") as PackedScene).instantiate()
	# "captura" sin archivo: nadie juega, no se guarda ni se lee ninguna preferencia de quien usa la PC
	p.argumentos = {"captura": "", "sim": JSON.stringify(PARTIDA), "hasta": HASTA, "velocidad": "12", "calidad": "media"}
	donde.add_child(p)
	if not p.hay_partida:
		Entidades3D.salir(get_tree(), 1)
		return
	_costo = load("res://guiones/costo3d.gd").new()
	_costo.p = p
	p.add_child(_costo)
	p._todo_a_la_vista = false
	_costo._prestar_atencion()
	var armar := (Time.get_ticks_msec() - empezo) / 1000.0
	var r := await _recorrer(float(_opciones.get("segundos", "300")))
	r.merge(_la_pc())
	r["armar_s"] = snappedf(armar, 0.1)
	r["recomienda"] = _recomendar(r.medidas)
	var ruta := _carpeta().path_join(NOMBRE)
	var f := FileAccess.open(ruta, FileAccess.WRITE)
	if f == null:
		push_error("no se pudo escribir la medida: ", error_string(FileAccess.get_open_error()))
		Entidades3D.salir(get_tree(), 1)
		return
	f.store_string(_escrito(r))
	f.close()
	print("MEDIDA ", JSON.stringify(r))
	if OS.has_feature("template"):         # en la PC de otro: que encuentre el archivo
		OS.shell_show_in_file_manager(ruta)
	Entidades3D.salir(get_tree())


# Al lado del programa, que es donde lo va a buscar quien lo abrió; si ahí no se puede escribir, en la de datos del juego
func _carpeta() -> String:
	if _opciones.has("carpeta"):
		return _opciones.carpeta
	var c := OS.get_executable_path().get_base_dir() if OS.has_feature("template") else OS.get_user_data_dir()
	var f := FileAccess.open(c.path_join(NOMBRE), FileAccess.WRITE)
	return c if f else OS.get_user_data_dir()


# Los minutos se reparten en partes iguales entre lo que falta: una PC lenta, que tarda en sembrar y en preparar la placa, mide menos cuadros y termina igual
func _recorrer(segundos: float) -> Dictionary:
	var medidas := {}
	var empezo := Time.get_ticks_msec()
	var faltan := NIVELES.size() * LUGARES.size()
	var memoria := 0
	for nivel in NIVELES:
		p.nitidez.elegir(nivel, false)
		medidas[nivel] = {}
		for l: String in LUGARES:
			var desde := Time.get_ticks_msec()
			var toca := maxf((segundos - (desde - empezo) / 1000.0) / faltan, 2.0)
			var c: PackedFloat64Array = LUGARES[l].split_floats(",")
			p.camara.mirar(c[0] - Mapa3D.MITAD, c[1] - Mapa3D.MITAD, c[2])
			p.velocidad = 0 if l == JUNTA else 12
			if l == JUNTA:
				_costo._juntar(Vector2(c[0], c[1]) - Vector2.ONE * Mapa3D.MITAD)
			while not p._dibuja_todo():
				await get_tree().process_frame
			await get_tree().create_timer(ASIENTA).timeout
			var m: Dictionary = await _costo._medir(100000, maxf(toca - (Time.get_ticks_msec() - desde) / 1000.0, 1.0))
			medidas[nivel][l] = {"cuadros": m.cuadros, "cuadro": m.entero, "placa": m.placa, "procesador": [snappedf(m.guiones[0] + m.dibujo[0], 0.1), snappedf(m.guiones[1] + m.dibujo[1], 0.1)],
					"texturas_mb": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576}
			memoria = maxi(memoria, _memoria())
			faltan -= 1
	return {"medidas": medidas, "lugares": LUGARES.keys(), "memoria_mb": memoria, "segundos": roundi((Time.get_ticks_msec() - empezo) / 1000.0), "hay": {"unidades": p.entidades.cuantas().unidades, "construcciones": p.entidades.cuantas().construcciones}}


# La que ocupa el juego, en MB. En Windows no hay de dónde leerla sin otro programa: la que Godot sabe
func _memoria() -> int:
	var f := FileAccess.open("/proc/self/status", FileAccess.READ)
	while f and not f.eof_reached():
		var l := f.get_line()
		if l.begins_with("VmRSS:"):
			return int(l) / 1024
	return int(Performance.get_monitor(Performance.MEMORY_STATIC)) / 1048576


func _la_pc() -> Dictionary:
	var v := get_viewport() if p.get_viewport() == get_viewport() else p.get_viewport()
	var tamano := (v as Window).size if v is Window else (v as SubViewport).size
	return {"placa": RenderingServer.get_video_adapter_name(), "placa_de": RenderingServer.get_video_adapter_vendor(), "controlador": " ".join(OS.get_video_adapter_driver_info()),
			"vulkan": RenderingServer.get_video_adapter_api_version(), "metodo": RenderingServer.get_current_rendering_method(), "procesador": OS.get_processor_name(), "hilos": OS.get_processor_count(),
			"ram_mb": int(OS.get_memory_info().physical / 1048576), "sistema": OS.get_name() + " " + OS.get_version(), "tamano": "%d x %d" % [tamano.x, tamano.y], "aparte": v is SubViewport, "version": 1}


# La más alta que en el peor lugar mantiene 30 cuadros por segundo
func _recomendar(medidas: Dictionary) -> String:
	var va := "baja"
	for nivel: String in ["baja", "media", "alta", "maxima"]:
		if _peor(medidas[nivel]) > ALCANZA:
			break
		va = nivel
	return va


func _peor(de: Dictionary) -> float:
	return de.values().map(func(m: Dictionary) -> float: return m.cuadro[1]).max()


func _escrito(r: Dictionary) -> String:
	var t := PackedStringArray(["Seven Kingdoms en 3D: cuánto tarda en esta PC", "",
			"Placa de video:  %s (%s), Vulkan %s, %s" % [r.placa, r.placa_de, r.vulkan, r.controlador],
			"Procesador:      %s, %d hilos" % [r.procesador, r.hilos],
			"Memoria:         %.1f GB; el juego usó hasta %d MB" % [r.ram_mb / 1024.0, r.memoria_mb],
			"Sistema:         %s" % r.sistema,
			"Se dibujó a:     %s%s" % [r.tamano, ", sin mostrarlo" if r.aparte else ""],
			"Partida:         %d unidades y %d construcciones; armarla tardó %.1f s, y medir, %d s" % [r.hay.unidades, r.hay.construcciones, r.armar_s, r.segundos], "",
			"CALIDAD QUE CONVIENE: %s" % {"baja": "Baja", "media": "Media", "alta": "Alta", "maxima": "Máxima"}[r.recomienda],
			("Es la más alta que en el peor lugar mantiene 30 cuadros por segundo." if _peor(r.medidas[r.recomienda]) <= ALCANZA else "Y aun así, en el peor lugar no llega a 30 cuadros por segundo."), "",
			"Tiempos en milésimas de segundo; cuanto menos, mejor: 33 son 30 cuadros por segundo, y 16, 60.",
			"«95 %» es lo que tarda el cuadro lento: 95 de cada 100 tardan menos."])
	for nivel: String in ["baja", "media", "alta", "maxima"]:
		t.append_array(["", "%-22s %8s %8s %8s %11s %9s" % [{"baja": "BAJA", "media": "MEDIA", "alta": "ALTA", "maxima": "MÁXIMA"}[nivel], "cuadro", "95 %", "placa", "procesador", "cuadros"]])
		for l: String in r.medidas[nivel]:
			var m: Dictionary = r.medidas[nivel][l]
			t.append("  %-20s %8.1f %8.1f %8.1f %11.1f %9d" % [l, m.cuadro[0], m.cuadro[1], m.placa[0], m.procesador[0], m.cuadros])
		t.append("  %d MB de texturas" % r.medidas[nivel].values().map(func(m: Dictionary) -> int: return m.texturas_mb).max())
	t.append_array(["", "Lo mismo, para la computadora:", JSON.stringify(r)])
	return "\n".join(t) + "\n"
