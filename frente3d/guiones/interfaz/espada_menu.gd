# Una espada con su nombre grabado en la hoja, como las del menú del 2D. Con el mouse encima, o con las flechas, se adelanta un poco, le sale el halo y un
# brillo la recorre. Apagada, dice por qué en una placa al lado. GPL-3.0-or-later. Parte de 7k-moderno.
class_name EspadaMenu
extends BotonMenu

const MEDIDA := Vector2(295, 72)     # de la imagen, en puntos, con el eje de la hoja al medio
const CORTA := 6
const HOJAS := {1: [72, 258], 6: [98, 238]}      # entre qué puntos va el nombre
const ADELANTE := 5.0          # cuánto se adelanta
const RECORRE := 0.75          # segundos que tarda el brillo

var _cuerpo := Control.new()
var _espada := TextureRect.new()
var _nota := TextureRect.new()
var _dice := LetraMenu.new()
var _cual := 0
var _corre := Vector2.ZERO     # dónde empieza la imagen, desde la esquina de lo que se toca
var _brillo := -1.0


func _init() -> void:
	super()
	remove_child(letra)
	_cuerpo.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_cuerpo)
	for t: TextureRect in [_espada, _nota]:
		t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		t.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		t.mouse_filter = MOUSE_FILTER_IGNORE
	_espada.material = ArteMenus.material("espada")
	_cuerpo.add_child(_espada)
	_cuerpo.add_child(letra)
	_nota.texture = ArteMenus.de("placa_oscura")
	_nota.visible = false
	_nota.add_child(_dice)
	add_child(_nota)


## cual: de 1 a 6. corre: de la esquina del botón a la de la imagen, en puntos
func ser(cual: int, corre: Vector2) -> void:
	_corre = corre
	if cual == _cual:
		return
	_cual = cual
	_espada.texture = ArteMenus.de("espada%d" % cual)
	(_espada.material as ShaderMaterial).set_shader_parameter("relieve", ArteMenus.de("espada%d_normal" % cual))


func poner(d: Dictionary) -> void:
	super(d.merged({"forma": "espada", "estilo": "espada"}, true))
	tooltip_text = ""              # el motivo sale enseguida, en su placa
	_dice.poner(motivo, "nota", 3)


func medir(punto: float) -> void:
	_punto = punto
	_espada.position = _corre * punto
	_espada.size = MEDIDA * punto
	var hoja: Array = HOJAS.get(_cual, HOJAS[1])
	letra.position = (_corre + Vector2(hoja[0], MEDIDA.y / 2.0 - 13.0)) * punto
	letra.size = Vector2(hoja[1] - hoja[0], 26.0) * punto
	letra.entrar(letra.size, punto)
	_nota.position = (_corre + Vector2(MEDIDA.x + 2.0, MEDIDA.y / 2.0 - 24.0)) * punto
	_nota.size = Vector2(192, 48) * punto
	_dice.position = Vector2(12, 6) * punto
	_dice.size = _nota.size - Vector2(24, 12) * punto
	_dice.entrar(_dice.size, punto)
	set_process(true)


func _process(delta: float) -> void:
	var sobre := is_hovered() or marcado
	_nota.visible = disabled and sobre
	var va := 1.0 if sobre and not disabled else 0.0
	if va == 1.0 and _claro == 0.0:
		_brillo = 0.15
	_claro = move_toward(_claro, va, delta / TARDA)
	if _brillo >= 0.0:
		_brillo = _brillo + delta / RECORRE if _brillo < 1.25 else -1.0
	_cuerpo.position.x = roundf(ADELANTE * _punto * ease(_claro, -1.8)) - (1.0 * _punto if is_pressed() and not disabled else 0.0)
	var m := _espada.material as ShaderMaterial
	m.set_shader_parameter("prendida", _claro)
	m.set_shader_parameter("brillo", _brillo)
	m.set_shader_parameter("apagada", 1.0 if disabled else 0.0)
	letra.modulate = Color(1, 1, 1, 0.88) if disabled else Color.WHITE
	if _claro == va and _brillo < 0.0:
		set_process(false)


func _draw() -> void:
	pass                           # que esté marcada lo dicen el halo y el lugar
