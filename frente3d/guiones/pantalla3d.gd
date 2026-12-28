# La pantalla completa: con F11 o desde el menú, en el momento, y se recuerda con el idioma, el volumen y la calidad. De fábrica, en ventana.
# Es una ventana sin bordes del tamaño del monitor donde estaba, y no la "exclusiva": así andan Alt+Tab y los otros monitores. La próxima vez se
# abre en el mismo; si ese monitor ya no está, en el principal. Una prueba o una captura no leen lo que se eligió. ./sk probar pantalla3d.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name Pantalla3D
extends Node

var p: Partida3D

var _agrandada := false            # si la ventana estaba maximizada: Godot no lo recuerda


func _init(partida: Partida3D) -> void:
	p = partida


func _ready() -> void:
	if Instalado.si():             # con window.title, Godot le agrega «(DEBUG)». Y al rato, porque al terminar de abrir pone el suyo
		get_tree().create_timer(0.5).timeout.connect(func() -> void: DisplayServer.window_set_title("Seven Kingdoms"))
	get_window().size_changed.connect(func() -> void: p.interfaz.menu.armar())      # también la puede cambiar el escritorio
	var c := ConfigFile.new()
	if p.automatica or c.load(Interfaz3D.AJUSTES) != OK or not c.get_value("pantalla", "completa", false):
		return
	var cual := DisplayServer.get_primary_screen()
	for k in DisplayServer.get_screen_count():
		if DisplayServer.screen_get_position(k) == c.get_value("pantalla", "monitor", Vector2i.ZERO):
			cual = k
	_agrandada = c.get_value("pantalla", "agrandada", false)
	get_window().current_screen = cual
	get_window().mode = Window.MODE_FULLSCREEN


# Al salir se anota de nuevo: el escritorio la pudo llevar a otro monitor
func _exit_tree() -> void:
	if not p.automatica:
		_recordar()


func completa() -> bool:
	return get_window().mode in [Window.MODE_FULLSCREEN, Window.MODE_EXCLUSIVE_FULLSCREEN]


func cambiar() -> void:
	var v := get_window()
	if completa():
		v.mode = Window.MODE_MAXIMIZED if _agrandada else Window.MODE_WINDOWED      # de a uno: pedidos los dos juntos, el segundo se pierde
	else:
		_agrandada = v.mode == Window.MODE_MAXIMIZED
		v.mode = Window.MODE_FULLSCREEN
	_recordar()
	p.interfaz.menu.armar()


func _recordar() -> void:
	var c := ConfigFile.new()
	c.load(Interfaz3D.AJUSTES)
	if completa():
		c.set_value("pantalla", "monitor", DisplayServer.screen_get_position(get_window().current_screen))
		c.set_value("pantalla", "agrandada", _agrandada)
	elif not c.get_value("pantalla", "completa", false):
		return
	c.set_value("pantalla", "completa", completa())
	c.save(Interfaz3D.AJUSTES)


func _input(e: InputEvent) -> void:
	if e is InputEventKey and e.keycode == KEY_F11 and e.pressed and not e.echo:
		get_viewport().set_input_as_handled()
		cambiar()
