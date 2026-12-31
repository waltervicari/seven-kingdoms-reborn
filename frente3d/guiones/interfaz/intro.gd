# La intro: el juego de 1997 convirtiéndose en éste (arte/intro). Se ve entera la primera vez que se abre el juego, y después desde la placa «Ver la intro» del menú
# principal. Cualquier tecla o botón la saltea. Va encima de todo; atrás ya está el menú, que es donde termina el video, y la música espera. Sin el archivo no hay
# intro ni placa. Con --intro se ve siempre, también en una prueba. GPL-3.0-or-later. Parte de 7k-moderno.
class_name IntroInterfaz
extends CanvasLayer

const RUTA := "res://arte/intro/intro.ogv"
const ESPERA := 2.0            # como mucho, a que el menú termine de prepararse atrás: en esos cuadros la imagen daría saltos
const ANTES := 0.4             # segundos sin atender nada: el clic que abrió el juego no la saltea
const SE_VA := 0.5             # lo que tarda en dejar ver el menú
const SIN_AVANZAR := 5.0       # si el video no arranca o se traba, se va sola

var video := VideoStreamPlayer.new()
var yendose := false

var p: Partida3D
var _fondo := ColorRect.new()
var _lleva := 0.0
var _quieta := 0.0
var _iba := -1.0
var _mouse := Input.MOUSE_MODE_VISIBLE


static func hay() -> bool:
	return ResourceLoader.exists(RUTA)


## Al abrir el juego: la primera vez, y nunca en una prueba o una captura, salvo que se pida
static func toca(partida: Partida3D) -> bool:
	if not hay() or partida.argumentos.has("sin_intro"):
		return false
	if partida.argumentos.has("intro"):
		return true
	var c := ConfigFile.new()
	c.load(Interfaz3D.AJUSTES)
	return not partida.automatica and c.get_value("interfaz", "intro_vista", false) != true


static func poner(partida: Partida3D) -> void:
	if hay() and not partida.intro:
		partida.intro = IntroInterfaz.new(partida)
		partida.add_child(partida.intro)


func _init(partida: Partida3D) -> void:
	p = partida
	layer = 100
	process_mode = PROCESS_MODE_ALWAYS


func _ready() -> void:
	if not p.automatica:           # al empezar: si algo saliera mal con el video, la próxima vez el juego abre directo en el menú
		var c := ConfigFile.new()
		c.load(Interfaz3D.AJUSTES)
		c.set_value("interfaz", "intro_vista", true)
		c.save(Interfaz3D.AJUSTES)
	p.sonido.callar()
	_mouse = Input.mouse_mode
	Input.mouse_mode = Input.MOUSE_MODE_HIDDEN
	_fondo.color = Color.BLACK
	_fondo.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(_fondo)
	var medida := AspectRatioContainer.new()
	medida.ratio = 16.0 / 9.0
	medida.mouse_filter = Control.MOUSE_FILTER_IGNORE
	medida.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_fondo.add_child(medida)
	video.expand = true
	video.mouse_filter = Control.MOUSE_FILTER_IGNORE
	video.stream = load(RUTA)
	video.finished.connect(irse)
	medida.add_child(video)


func _process(delta: float) -> void:
	_lleva += delta
	if yendose:
		return
	if _iba < 0.0:
		if p.interfaz.menu.preparado() or _lleva > ESPERA:
			_iba = 0.0
			_arrancar()
		return
	_quieta = 0.0 if video.stream_position != _iba else _quieta + delta
	_iba = video.stream_position
	if _quieta > SIN_AVANZAR:
		irse()


func _arrancar() -> void:
	_fuerza(0.0)
	video.bus = "Intro"            # antes de que suene
	video.play()


func _fuerza(decibeles: float) -> void:
	AudioServer.set_bus_volume_db(AudioServer.get_bus_index("Intro"), decibeles)


func _input(e: InputEvent) -> void:
	if e is InputEventKey and e.keycode == KEY_F11:
		return
	get_viewport().set_input_as_handled()
	if (e is InputEventKey or e is InputEventMouseButton or e is InputEventJoypadButton) and e.is_pressed() and not e.is_echo() and _lleva > ANTES:
		irse()


func irse() -> void:
	if yendose:
		return
	yendose = true
	Input.mouse_mode = _mouse
	var de_a_poco := create_tween().set_parallel()
	de_a_poco.tween_property(_fondo, "modulate:a", 0.0, SE_VA)
	de_a_poco.tween_method(_fuerza, 0.0, -40.0, SE_VA)      # del canal: el de algo que ya suena no se toca, que puede cerrar el juego
	de_a_poco.chain().tween_callback(func() -> void:
		video.stop()
		p.intro = null
		queue_free())
