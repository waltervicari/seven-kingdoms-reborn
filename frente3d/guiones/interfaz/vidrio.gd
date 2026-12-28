# Detrás de una hoja que deja ver el mundo: el mundo y nada más. Repinta ahí la imagen de antes de escribirle los nombres, las barras, las insignias y los otros
# paneles, así de la hoja no asoma ningún letrero. La copia la hace un BackBufferCopy puesto abajo de todo eso, y sólo de lo que hace falta.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name VidrioInterfaz
extends ColorRect

const COPIA := "shader_type canvas_item;
render_mode unshaded, blend_disabled;
uniform sampler2D mundo : hint_screen_texture, repeat_disable, filter_nearest;
void fragment() { COLOR = vec4(textureLod(mundo, SCREEN_UV, 0.0).rgb, 1.0); }"

var de_quien: Control
var opaco := false             # la hoja no deja ver nada: no hace falta

static var _material: ShaderMaterial


func _init(hoja: Control) -> void:
	de_quien = hoja
	mouse_filter = MOUSE_FILTER_IGNORE
	visible = false
	if _material == null:
		_material = ShaderMaterial.new()
		_material.shader = Shader.new()
		_material.shader.code = COPIA
	material = _material


## En cada cuadro, con la hoja ya en su lugar. Lo que hay que copiar.
func seguir() -> Rect2:
	visible = de_quien.is_visible_in_tree() and not opaco
	if not visible:
		return Rect2()
	var r := de_quien.get_global_rect().grow(-1.0)
	global_position = r.position
	size = r.size
	return r.grow(2.0)
