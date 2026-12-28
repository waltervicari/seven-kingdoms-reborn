# Las piezas pintadas de la barra y del minimapa (arte/interfaz): cuatro píxeles por cada punto de la interfaz, el doble de 4K. Ya vienen alumbradas: cada una se
# dibuja como cualquier imagen. GPL-3.0-or-later. Parte de 7k-moderno.
class_name ArteInterfaz
extends RefCounted

const CARPETA := "res://arte/interfaz/%s.webp"
const PUNTO := 4.0             # píxeles por punto: D de arte/interfaz/barra.py
const MARCO := 8.5             # de la orilla de un marco hasta donde termina su último filete de oro
const GRANITO := 5.0           # y lo que mide el granito: lo que se montan dos marcos vecinos

static var _hay := {}
static var _cajas := {}


static func de(n: String) -> Texture2D:
	if not _hay.has(n):
		_hay[n] = load(CARPETA % n)
	return _hay[n]


## Una pieza que se estira: aire, los puntos que trae de más alrededor para su sombra (izquierda y arriba, derecha y abajo); orilla, los que no se
## estiran, contando el aire; achica, para una más baja que la original.
static func estirar(en: CanvasItem, n: String, r: Rect2, aire: Vector2, orilla: Vector2, achica := 1.0) -> void:
	if not _cajas.has(n):
		var s := StyleBoxTexture.new()
		s.texture = de(n)
		s.texture_margin_left = orilla.x * PUNTO
		s.texture_margin_right = orilla.x * PUNTO
		s.texture_margin_top = orilla.y * PUNTO
		s.texture_margin_bottom = orilla.y * PUNTO
		_cajas[n] = s
	en.draw_set_transform(r.position - Vector2.ONE * aire.x * achica, 0.0, Vector2.ONE / PUNTO * achica)
	en.draw_style_box(_cajas[n], Rect2(Vector2.ZERO, (r.size / achica + Vector2.ONE * (aire.x + aire.y)) * PUNTO))
	en.draw_set_transform(Vector2.ZERO)


## El marco de una parte: las esquinas, y las orillas repetidas de a tramos. A mano y no con StyleBoxTexture, que donde empieza cada tramo elige mal el
## tamaño de la imagen y deja una raya.
static func marco(en: CanvasItem, r: Rect2) -> void:
	const E := 16.0            # la esquina, y el tramo: arte/interfaz/barra.py
	const T := 256.0
	var x := _tramos(r.size.x, E, T)
	var y := _tramos(r.size.y, E, T)
	for a: Array in x:
		for b: Array in y:
			if a[0] > 0.0 and b[0] > 0.0 and a[1] + a[0] < r.size.x and b[1] + b[0] < r.size.y:
				continue       # adentro no hay nada
			en.draw_texture_rect_region(de("marco"), Rect2(r.position + Vector2(a[0], b[0]), Vector2(a[1], b[1])), Rect2(Vector2(a[2], b[2]) * PUNTO, Vector2(a[3], b[3]) * PUNTO))


# Los pedazos de un lado: [dónde va, cuánto mide, de dónde sale, cuánto mide ahí]
static func _tramos(largo: float, esquina: float, tramo: float) -> Array:
	var r := [[0.0, esquina, 0.0, esquina]]
	var medio := largo - 2.0 * esquina
	var son := maxi(1, roundi(medio / tramo))
	for k in son:                  # enteros, apenas estirados o apretados, para que sigan de uno al otro y hasta la esquina; uno muy corto, cortado
		r.append([esquina + medio * k / son, medio / son, esquina, tramo if medio > tramo * 0.6 else medio])
	r.append([largo - esquina, esquina, esquina + tramo, esquina])
	return r


## La piedra clara, que se repite: quien la dibuja lleva texture_repeat.
static func piedra(en: CanvasItem, r: Rect2, corrida := Vector2.ZERO) -> void:
	en.draw_texture_rect_region(de("piedra"), r, Rect2((r.position + corrida) * PUNTO, r.size * PUNTO))


## Entera, con ese ancho o ese alto.
static func suelta(en: CanvasItem, n: String, r: Rect2, color := Color.WHITE) -> void:
	en.draw_texture_rect(de(n), r, false, color)


## Una sombra que se va: desde el lado a-b hacia afuera, cada vez menos y sin escalones.
static func sombra(en: CanvasItem, a: Vector2, b: Vector2, hacia: Vector2, fuerza: float) -> void:
	const PASOS := 8
	for k in PASOS:
		var t := float(k) / PASOS
		var u := float(k + 1) / PASOS
		var uno := Color(0, 0, 0, fuerza * (1.0 - t) * (1.0 - t))
		var otro := Color(0, 0, 0, fuerza * (1.0 - u) * (1.0 - u))
		en.draw_polygon([a + hacia * t, b + hacia * t, b + hacia * u, a + hacia * u], [uno, uno, otro, otro])
