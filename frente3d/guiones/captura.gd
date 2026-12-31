# Autoarranque para pruebas: deja correr la escena, mide y guarda una captura.
# Lo usa ./sk godot. Parámetros después de "--": --captura=RUTA --cuadros=N
extends Node

var ruta := ""
var cuadros := 120
var vistos := 0
var gpu_ms: Array[float] = []
var cpu_ms: Array[float] = []


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--captura="):
			ruta = a.trim_prefix("--captura=")
		elif a.begins_with("--cuadros="):
			cuadros = int(a.trim_prefix("--cuadros="))
	if ruta.is_empty():
		queue_free()  # uso normal: no molesta
		return
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)


func _process(_delta: float) -> void:
	vistos += 1
	var vp := get_viewport().get_viewport_rid()
	if vistos > cuadros / 3:  # los primeros compilan shaders y no representan nada
		gpu_ms.append(RenderingServer.viewport_get_measured_render_time_gpu(vp))
		cpu_ms.append(RenderingServer.viewport_get_measured_render_time_cpu(vp))
	if vistos == cuadros:
		_terminar()


func _terminar() -> void:
	await RenderingServer.frame_post_draw
	var error := get_viewport().get_texture().get_image().save_png(ruta)
	print("SK3D ", JSON.stringify({
		"placa": RenderingServer.get_video_adapter_name(),
		"metodo": ProjectSettings.get_setting_with_override("rendering/renderer/rendering_method"),
		"tamano": [get_viewport().size.x, get_viewport().size.y],
		"cuadros": gpu_ms.size(),
		"gpu_ms_mediana": _percentil(gpu_ms, 0.5),
		"gpu_ms_p95": _percentil(gpu_ms, 0.95),
		"cpu_ms_mediana": _percentil(cpu_ms, 0.5),
		"objetos": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_OBJECTS_IN_FRAME),
		"ordenes": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
		"texturas_mb": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576,
		"triangulos": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
		"captura": error == OK,
	}))
	Entidades3D.salir(get_tree(), 0 if error == OK else 1)


func _percentil(v: Array[float], p: float) -> float:
	if v.is_empty():
		return -1.0
	var o := v.duplicate()
	o.sort()
	return snappedf(o[mini(int(o.size() * p), o.size() - 1)], 0.01)
