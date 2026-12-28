# La lámina del final, a pantalla entera: la del pueblo del jugador si ganó, o la de la derrota. Las hace guiones/laminas.gd; si falta una, va la del 2D. Un clic o una
# tecla la sacan, y abajo ya está la hoja con las estadísticas. GPL-3.0-or-later. Parte de 7k-moderno.
class_name LaminaInterfaz
extends ColorRect

const APARECE := 0.4           # segundos. Mientras tanto no se la puede sacar: puede venir un clic de lo que se estaba jugando

var imagen := TextureRect.new()


func _init() -> void:
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	color = Color.BLACK
	visible = false
	imagen.set_anchors_and_offsets_preset(PRESET_FULL_RECT)
	imagen.mouse_filter = MOUSE_FILTER_IGNORE
	imagen.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	imagen.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	imagen.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	add_child(imagen)


## Si no hay ninguna que mostrar, nada.
func mostrar(cual: Image) -> void:
	if cual == null:
		return
	var nueva := LaminasMenu.de(_cual())
	imagen.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED if nueva else TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	if nueva == null:
		cual.generate_mipmaps()
	imagen.texture = nueva if nueva else ImageTexture.create_from_image(cual)
	imagen.modulate.a = 0.0
	visible = true


# "final" y la etnia del que ganó, o final0: qué lámina toca lo decide lamina_del_final (puente/sim/fichas.cpp), y acá es la misma
func _cual() -> String:
	var i := get_parent().get_parent() as Interfaz3D
	if i == null or i.sim.estado().resultado != Simulacion.GANO or i.indice.propio < 0:
		return "final0"
	return "final%d" % i.indice.reinos[i.indice.propio + Simulacion.REINO_RAZA]


func _process(delta: float) -> void:
	if visible:
		imagen.modulate.a = minf(imagen.modulate.a + delta / APARECE, 1.0)


# Va antes que el Esc de la partida y que los botones de la hoja de abajo. F11 y F12 siguen siendo de la ventana y de la luz
func _input(e: InputEvent) -> void:
	var tecla := e as InputEventKey
	var saca: bool = e is InputEventMouseButton and e.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT] or tecla and (tecla.unicode or tecla.keycode in [KEY_ESCAPE, KEY_ENTER, KEY_KP_ENTER])
	if not visible or not saca:
		return
	get_viewport().set_input_as_handled()
	if e.is_pressed() and not e.is_echo() and imagen.modulate.a == 1.0:
		visible = false
		imagen.texture = null
