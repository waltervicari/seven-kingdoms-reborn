# El retrato de quien está elegido respira: un video corto y mudo que empieza y termina en el retrato quieto (arte/interfaz/retratos/vivos.py). Primero se ve el quieto; el
# video se abre un momento después, así pasar rápido de una unidad a otra no abre ninguno, y aparece de a poco encima. Hay uno solo, y se va con el encabezado del panel.
# No lo frenan la pausa ni la velocidad de la partida. GPL-3.0-or-later. Parte de 7k-moderno.
class_name RetratoVivo
extends VideoStreamPlayer

const ESPERA := 0.2
const APARECE := 0.4

var ruta := ""

var _donde: RetratoInterfaz
var _falta := 0.0


func _init(donde: RetratoInterfaz) -> void:
	_donde = donde
	visible = false                  # no se dibuja él: su textura la muestra el retrato
	loop = true
	process_mode = PROCESS_MODE_ALWAYS


func _ready() -> void:
	set_process(ruta != "")          # al entrar, Godot lo prende solo


## La misma de antes sigue por donde iba: el panel se arma de nuevo a cada rato. "" lo suelta.
func poner(cual: String) -> void:
	if cual == ruta:
		return
	ruta = cual
	stop()
	stream = null
	_donde.vivo = null
	_donde.asoma = 0.0
	_falta = ESPERA
	set_process(cual != "")


func _process(delta: float) -> void:
	if stream == null:
		_falta -= delta
		if _falta > 0.0:
			return
		stream = load(ruta)
		if stream == null:
			return set_process(false)
		play()
	_donde.vivo = get_video_texture()
	if _donde.vivo and stream_position > 0.0:
		_donde.asoma = minf(_donde.asoma + delta / APARECE, 1.0)
	if _donde.asoma >= 1.0:
		set_process(false)           # de acá en más, Godot cambia la textura solo
