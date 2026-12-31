# Cuánto se queda quieta la imagen al empezar una partida: --menu=principal --prueba=arranque --medir, --otra, --despues=baja y --salida=CARPETA; ahí, con --mitad, una foto a mitad de camino, y con --quieta=900 --fijo=60 y --fixed-fps 60, el mapa terminado en el cuadro 900. Con carpetas de datos y de sombreadores vacías es la primera
# vez en esa PC. Con --cerrar=1500, la X de la ventana a esos milisegundos. No entra en "probar todo". Dice cada cuadro que tardó más de un quinto de segundo y en qué estaba. GPL-3.0-or-later. Parte de 7k-moderno.
extends Node

var _antes := 0
var _desde := 0
var _largos := []
var _que := "menú"
var _cpu := 0
var _cuadros := 0
var _foto := {}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_desde = Time.get_ticks_msec()
	_antes = _desde
	_correr()


func _process(_delta: float) -> void:
	var ya := Time.get_ticks_msec()
	_cuadros += 1
	if ya - _antes > 200:
		_largos.append([_que, _antes - _desde, ya - _antes, _programas() + [_procesador() - _cpu], get_parent().interfaz.menu._aviso])
	if _que != "menú" and ya - _desde > 12000 and not _foto.has(_que) and get_parent().argumentos.has("salida"):
		_foto[_que] = true
		get_viewport().get_texture().get_image().save_jpg(get_parent().argumentos.salida.path_join("arranque-%s.jpg" % _que))
	if get_parent().argumentos.has("mitad") and "5" in get_parent().interfaz.menu._aviso.get_slice("%", 0).right(3).left(1) and not _foto.has("mitad"):
		_foto.mitad = true
		get_viewport().get_texture().get_image().save_jpg(get_parent().argumentos.salida.path_join("arranque-mitad.jpg"))
	if get_parent().argumentos.has("cerrar") and get_parent()._armando and ya - _desde > int(get_parent().argumentos.cerrar):
		print("CERRAR en ", get_parent().interfaz.menu._aviso)
		get_parent().argumentos.erase("cerrar")
		get_parent().notification(NOTIFICATION_WM_CLOSE_REQUEST)
	_antes = ya
	_cpu = _procesador()


# Los que armó la placa: al leer una malla, al ponerla, al dibujar, y los afinados en otro hilo
func _programas() -> Array:
	return [RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_CANVAS, RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_MESH, RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_SURFACE,
			RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_DRAW, RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_SPECIALIZATION].map(func(q: int) -> int: return RenderingServer.get_rendering_info(q))


# Centésimos de segundo de procesador de este programa, entre todos sus hilos
func _procesador() -> int:
	var f := FileAccess.open("/proc/self/stat", FileAccess.READ)
	var d := f.get_line().get_slice(") ", 1).split(" ") if f else PackedStringArray()
	return int(d[11]) + int(d[12]) if d.size() > 12 else 0


func _correr() -> void:
	var p: Partida3D = get_parent()
	await get_tree().create_timer(3.0).timeout
	for k in int(p.argumentos.get("demora", "0")):
		await get_tree().process_frame
	_que = "cargar"
	p.poner_velocidad(0)
	_cuadros = 0
	_desde = Time.get_ticks_msec()
	await p.elegir(JSON.parse_string(p.argumentos.get("con", '{"semilla": 42, "reinos": 4, "dificultad": 4}')))
	var listo := Time.get_ticks_msec() - _desde
	var cuadros := _cuadros
	var otra := 0
	if p.argumentos.has("otra"):         # y la misma, desde adentro de ésta
		await get_tree().create_timer(4.0).timeout
		_que = "otra"
		_desde = Time.get_ticks_msec()
		await p.elegir(JSON.parse_string(p.argumentos.get("con", '{"semilla": 42, "reinos": 4, "dificultad": 4}')))
		otra = Time.get_ticks_msec() - _desde
	if p.argumentos.has("quieta"):       # en pausa, y siempre en el mismo cuadro: el viento y el agua van por la cuenta de cuadros
		p.poner_velocidad(0)
		while Engine.get_process_frames() < int(p.argumentos.quieta):
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(p.argumentos.salida.path_join("arranque-quieta.png"))
	if p.argumentos.has("despues"):      # y cambiar de calidad en el menú
		_que = "calidad"
		_desde = Time.get_ticks_msec()
		p.interfaz.menu.abrir("calidad")
		await p.elegir_calidad(p.argumentos.despues)
		p.interfaz.menu.cerrar()
	_que = "jugando"
	await get_tree().create_timer(5.0).timeout
	if p.argumentos.has("salida"):
		get_viewport().get_texture().get_image().save_jpg(p.argumentos.salida.path_join("arranque-final.jpg"))
	print("PRUEBA ", JSON.stringify({"fallas": 0, "listo_ms": listo, "cuadros": cuadros, "otra_ms": otra, "midio_s": p.nitidez.tardo, "nivel": Nivel3D.actual, "largos": _largos}))
	Entidades3D.salir(get_tree(), 0)
