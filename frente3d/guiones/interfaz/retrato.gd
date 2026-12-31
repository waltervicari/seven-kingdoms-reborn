# La cara de alguien en su marco de oro hundido. Muestra la textura que le den tal cual, sin copiarla ni achicarla: vale una ViewportTexture que cambia en cada
# cuadro. Conserva la proporción. La textura sale siempre de PanelInterfaz.retrato(). GPL-3.0-or-later. Parte de 7k-moderno.
class_name RetratoInterfaz
extends TextureRect

const HUECO := Vector2(86, 71)       # lo que se ve de la cara, en puntos de 1080, donde se elige a alguien: la proporción de los 46 x 38 del 2D
const MARCO := 3.0                   # lo que el marco ocupa alrededor
const ALTO_VIDA := 4.0
const SELLO := Vector2(20, 14)

## El mismo retrato, moviéndose: va encima del quieto, debajo del marco y de la barra de vida. Lo pone RetratoVivo.
var vivo: Texture2D
var asoma := 0.0:                    # de 0, no se ve, a 1
	set(a):
		if asoma != a:
			asoma = a
			queue_redraw()

var enmarcado := true:
	set(si):
		enmarcado = si
		queue_redraw()

## Cuánto le queda, de 0 a 1: una barrita al pie, como en el 2D. Menos de 0, no va.
var vida := -1.0:
	set(v):
		if vida != v:
			vida = v
			queue_redraw()
## Otro dibujo, en la esquina de arriba: el ojo del espía.
var sello: Texture2D:
	set(t):
		if sello != t:
			sello = t
			queue_redraw()


func _init() -> void:
	expand_mode = EXPAND_IGNORE_SIZE
	stretch_mode = STRETCH_KEEP_ASPECT_CENTERED
	mouse_filter = MOUSE_FILTER_IGNORE
	texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	texture_repeat = TEXTURE_REPEAT_DISABLED


## Donde quedó la cara, adentro de la medida.
func lugar() -> Rect2:
	if texture == null or texture.get_width() == 0:
		return Rect2(Vector2.ZERO, size)
	var t := texture.get_size() * minf(size.x / texture.get_width(), size.y / texture.get_height())
	return Rect2((size - t) / 2.0, t)


func _draw() -> void:
	if texture == null:
		return
	var r := lugar()
	if vivo and asoma > 0.0:
		draw_texture_rect(vivo, r, false, Color(1, 1, 1, asoma))
	if vida >= 0.0:
		var pie := Rect2(r.position.x, r.end.y - ALTO_VIDA, r.size.x, ALTO_VIDA)
		draw_rect(pie, Color(0.07, 0.05, 0.04))
		draw_rect(Rect2(pie.position + Vector2(0, 1), Vector2(pie.size.x * vida, ALTO_VIDA - 1.0)), TemaInterfaz.color_de_liquido(TemaInterfaz.de_vida(vida)))
		draw_rect(Rect2(pie.position + Vector2(0, 1), Vector2(pie.size.x * vida, 1.0)), Color(1, 1, 1, 0.35))
	if sello:
		draw_rect(Rect2(r.position, SELLO), Color(0.07, 0.05, 0.04, 0.72))
		draw_texture_rect(sello, Rect2(r.position + (SELLO - Vector2(18, 18 * sello.get_height() / float(sello.get_width()))) / 2.0, Vector2(18, 18 * sello.get_height() / float(sello.get_width()))), false)
	if enmarcado:
		CajaPiedra.canto(get_canvas_item(), "cuadro", lugar().grow(MARCO))
