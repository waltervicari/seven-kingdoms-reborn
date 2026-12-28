# Paseo: deja recorrer una escena con el teclado y la rueda. Lo abre ./sk ver3d (argumento --paseo); en cualquier
# otro uso se borra solo, así no toca ni las capturas ni las mediciones.
# La que se mueve es la cámara de siempre (camara3d.gd), con los límites de un mundo chico; acá están las otras teclas.
# Si la escena tiene poner_luz() y poner_reino(), las usa. GPL-3.0-or-later
extends CanvasLayer

const CERCA := 6.0                # celdas a lo ancho, de lo más cerca a lo más lejos
const LEJOS := 44.0

var _escena: Node
var _camara: Camara3DPartida
var _luces: Array = []
var _luz := 0
var _reino := 2
var _cartel: PanelContainer


func _ready() -> void:
	if not OS.get_cmdline_user_args().has("--paseo"):
		queue_free()
		return
	layer = 100
	_empezar.call_deferred()


func _empezar() -> void:
	if is_queued_for_deletion():      # la partida ya lo echó (partida3d.gd): que no le deje a su cámara los límites de un mundo chico
		return
	_escena = get_tree().current_scene
	DisplayServer.window_set_title("7k-moderno: paseo")
	_camara = get_viewport().get_camera_3d() as Camara3DPartida
	if _camara:
		_camara.con_mouse = false
		_camara.cerca = CERCA
		_camara.alejada = LEJOS
		# de cerca la cámara se acuesta un poco, para ver las fachadas y no los techos
		_camara.inclinar = func(a: float) -> float: return lerpf(37.0, 50.0, smoothstep(8.0, 22.0, a))
		# de lejos entra más en el cuadro: que no se vea el borde del mundo
		_camara.alcance = func(a: float) -> float: return 18.0 - maxf(a - Camara3DPartida.ANCHO, 0.0) * 0.45
		if not _escena.has_method("mirar"):
			_camara.tomar()
	if _escena.has_method("poner_luz"):
		_luces = _escena.luces.keys()
	if _escena.has_method("poner_reino"):
		_reino = _escena.reino
	_poner_cartel()


func _poner_cartel() -> void:
	var partes := ["Flechas o WASD: moverse", "Rueda: acercarse", "Q y E: girar"]
	if _luces.size() > 1:
		partes.append("L: cambiar la luz")
	if _escena.has_method("poner_reino"):
		partes.append("R: color del reino")
	partes.append_array(["H: ocultar esto", "Esc: salir"])
	var fondo := StyleBoxFlat.new()
	fondo.bg_color = Color(0.05, 0.05, 0.04, 0.55)
	fondo.set_corner_radius_all(6)
	fondo.content_margin_left = 16
	fondo.content_margin_right = 16
	fondo.content_margin_top = 6
	fondo.content_margin_bottom = 7
	var texto := Label.new()
	texto.text = "    ".join(partes)
	texto.add_theme_font_size_override("font_size", 16)
	texto.add_theme_color_override("font_color", Color(0.95, 0.92, 0.84, 0.92))
	_cartel = PanelContainer.new()
	_cartel.add_theme_stylebox_override("panel", fondo)
	_cartel.add_child(texto)
	_cartel.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM, Control.PRESET_MODE_MINSIZE, 14)
	_cartel.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_cartel.grow_vertical = Control.GROW_DIRECTION_BEGIN
	add_child(_cartel)


func _unhandled_input(e: InputEvent) -> void:
	if _escena == null:
		return
	if e is InputEventKey and e.pressed and not e.echo:
		match e.keycode:
			KEY_L:
				if _luces.size() > 1:
					_luz = (_luz + 1) % _luces.size()
					_escena.poner_luz(_luces[_luz])
			KEY_R:
				if _escena.has_method("poner_reino"):
					_reino = _reino % 7 + 1
					_escena.poner_reino(_reino)
			KEY_H:
				_cartel.visible = not _cartel.visible
			KEY_ESCAPE:
				get_tree().quit()


func _process(delta: float) -> void:
	if _camara:
		_camara.mover(minf(delta, 0.1))
