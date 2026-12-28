# Mide la partida sin contar la pantalla virtual. En Xvfb cada cuadro se copia a mano de la placa a la memoria: a 1080p son
# unos 10 ms, y más si la PC está ocupada, que en una pantalla de verdad no existen. Acá la ventana es una estampilla y la
# partida se dibuja, con su interfaz, en un viewport aparte del tamaño pedido: el reloj de pared da lo que tarda el cuadro.
#   res://escenas/medir3d.tscn -- --tamano=3840x2160 y todo lo que entiende partida3d.gd. La usa ./sk probar costo3d.
# GPL-3.0-or-later. Parte de 7k-moderno.
extends Node


func _ready() -> void:
	var t := Vector2i(1920, 1080)
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--tamano="):
			var p := a.get_slice("=", 1).split("x")
			t = Vector2i(int(p[0]), int(p[1]))
	var v := SubViewport.new()
	v.size = t
	v.size_2d_override = Vector2i(roundi(1080.0 * t.x / t.y), 1080)      # la interfaz se agranda entera, como con content_scale_factor
	v.size_2d_override_stretch = true
	v.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	v.msaa_3d = get_viewport().msaa_3d
	v.mesh_lod_threshold = get_viewport().mesh_lod_threshold
	add_child(v)
	get_viewport().disable_3d = true
	v.add_child((load("res://escenas/partida3d.tscn") as PackedScene).instantiate())
