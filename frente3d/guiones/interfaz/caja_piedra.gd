# Una caja del tema tallada en piedra: la piedra de abajo, que se repite, y encima su canto (arte/interfaz/paneles.py), que trae la luz y la sombra. Es un StyleBox
# como cualquier otro: vale para un panel, para cada estado de un botón y para una barra. Son imágenes sueltas, sin sombreador.
# Quien la use lleva la textura repetida y con mipmaps: TemaInterfaz.de_piedra(). GPL-3.0-or-later. Parte de 7k-moderno.
class_name CajaPiedra
extends StyleBox

# nombre: el aire de su sombra (izquierda y arriba, derecha y abajo), la orilla que no se estira, contando el aire, y cuánto se mete la piedra para no asomar en la esquina
const CANTOS := {"losa": [2.0, 4.0, 8.0, 0.4], "boton": [3.0, 6.0, 16.0, 0.0], "boton_apagado": [3.0, 6.0, 16.0, 0.0], "boton_hundido": [3.0, 6.0, 16.0, 0.0], "filete": [3.0, 6.0, 16.0, 0.0], "filete_fino": [0.0, 0.0, 12.0, 0.0], "taco": [0.0, 1.0, 5.0, 0.6],
		"hueco": [1.0, 1.0, 6.0, 0.0], "cuadro": [3.0, 4.0, 11.0, 0.0], "cano": [2.0, 3.0, 9.0, 0.0], "relleno": [0.0, 0.0, 3.0, 0.0]}
const LLENOS := ["cano", "relleno"]      # los demás no tienen nada en el medio
const REDONDO := 4.6           # la esquina de un botón

var piedra := ""               # "losa", la pulida de los menús; "piedra", la de la barra; "", ninguna
var tono := Color.WHITE
var cantos: PackedStringArray = []
var marco := false             # el de granito y oro, el de la barra y el minimapa
var costado := 0.0             # y de más, a los dos lados, granito, como MarcoMinimapa
var redonda := false
var mete := 0.0                # dibuja todo más adentro
var sale := Vector2.ZERO       # y esto, más afuera: que lo de adentro no toque el canto sin correrlo
var color_canto := Color.WHITE


static func de(que: String, color: Color, con: Array, margen := 0.0, es_redonda := false) -> CajaPiedra:
	var c := CajaPiedra.new()
	c.piedra = que
	c.tono = color
	c.cantos = PackedStringArray(con)
	c.redonda = es_redonda
	c.set_content_margin_all(margen)
	return c


func _draw(en: RID, r: Rect2) -> void:
	r = r.grow(-mete).grow_individual(sale.x, sale.y, sale.x, sale.y)
	if r.size.x < 1.0 or r.size.y < 1.0:
		return
	if piedra:
		var t := ArteMenus.de("losa") if piedra == "losa" else ArteInterfaz.de("piedra")
		var de_donde := Rect2(corrida(r) * ArteInterfaz.PUNTO, r.size * ArteInterfaz.PUNTO)
		if redonda:
			_redonda(en, r, de_donde, t)
		else:
			RenderingServer.canvas_item_add_texture_rect_region(en, r.grow(-0.4) if cantos else r, t.get_rid(), de_donde, tono)
	for n in cantos:
		canto(en, n, r, color_canto)
	if marco:
		_marco(en, r.grow_individual(-costado, 0, -costado, 0))
		if costado:
			_granito(en, r)


## Que dos piezas vecinas no tengan la misma mancha.
static func corrida(r: Rect2) -> Vector2:
	return Vector2(fposmod(r.size.x * 7.3 + r.position.y * 1.7, 256.0), fposmod(r.size.y * 11.9 + r.position.x * 2.3, 256.0)).floor()


func _redonda(en: RID, r: Rect2, de_donde: Rect2, t: Texture2D) -> void:
	var puntos := PackedVector2Array()
	var uvs := PackedVector2Array()
	var e := minf(REDONDO, minf(r.size.x, r.size.y) / 2.0)
	for k in 4:
		var centro := Vector2(r.end.x - e if k in [0, 1] else r.position.x + e, r.end.y - e if k in [1, 2] else r.position.y + e)
		for q in 4:
			puntos.append(centro + Vector2.from_angle(-PI / 2.0 + (k + q / 3.0) * PI / 2.0) * e)
	for p in puntos:
		uvs.append((de_donde.position + (p - r.position) * ArteInterfaz.PUNTO) / t.get_size())
	RenderingServer.canvas_item_add_polygon(en, puntos, PackedColorArray([tono]), uvs, t.get_rid())


# De a nueve pedazos y no con el nine_patch de Godot, que en un botón bajo aprieta el medio, elige una imagen más chica y deja una mancha: acá lo que sobra se corta.
static func canto(en: RID, n: String, r: Rect2, color := Color.WHITE) -> void:
	var c: Array = CANTOS[n]
	var t := ArteInterfaz.de("panel_" + n)
	var lleva := Rect2(r.position - Vector2.ONE * c[0], r.size + Vector2.ONE * (c[0] + c[1]))
	var x := _pedazos(lleva.size.x, c[2], t.get_width() / ArteInterfaz.PUNTO)
	var y := _pedazos(lleva.size.y, c[2], t.get_height() / ArteInterfaz.PUNTO)
	for a: Array in x:
		for b: Array in y:
			if a[1] > 0.0 and b[1] > 0.0 and (a[4] == 0 or b[4] == 0 or n in LLENOS):
				RenderingServer.canvas_item_add_texture_rect_region(en, Rect2(lleva.position + Vector2(a[0], b[0]), Vector2(a[1], b[1])), t.get_rid(),
						Rect2(Vector2(a[2], b[2]) * ArteInterfaz.PUNTO, Vector2(a[3], b[3]) * ArteInterfaz.PUNTO), color)


# [dónde va, cuánto mide, de dónde sale, cuánto mide ahí, si es el medio]
static func _pedazos(largo: float, orilla: float, de_la_pieza: float) -> Array:
	var e := minf(orilla, largo / 2.0)
	var medio := largo - 2.0 * e
	return [[0.0, e, 0.0, e, 0], [e, medio, orilla, minf(medio, de_la_pieza - 2.0 * orilla), 1], [largo - e, e, de_la_pieza - e, e, 0]]


# Lo que va del marco a la orilla. Tapa el canto de afuera del marco
func _granito(en: RID, r: Rect2) -> void:
	const ANCHO := 24.0        # lo que mide la imagen, que se repite para abajo cada TRAMO: arte/interfaz/barra.py
	const TRAMO := 256.0
	var a := costado + ArteInterfaz.GRANITO / 2.0
	var t := ArteInterfaz.de("costado").get_rid()
	var y := 0.0
	while y < r.size.y:
		var alto := minf(TRAMO, r.size.y - y)
		for lado: Array in [[r.position.x, 0.0], [r.end.x - a, ANCHO - a]]:
			RenderingServer.canvas_item_add_texture_rect_region(en, Rect2(lado[0], r.position.y + y, a, alto), t, Rect2(Vector2(lado[1], 16.0) * ArteInterfaz.PUNTO, Vector2(a, alto) * ArteInterfaz.PUNTO))
		y += TRAMO


# Como ArteInterfaz.marco(), sobre un RID
static func _marco(en: RID, r: Rect2) -> void:
	const E := 16.0
	const T := 256.0
	var t := ArteInterfaz.de("marco").get_rid()
	for a: Array in ArteInterfaz._tramos(r.size.x, E, T):
		for b: Array in ArteInterfaz._tramos(r.size.y, E, T):
			if a[0] > 0.0 and b[0] > 0.0 and a[1] + a[0] < r.size.x and b[1] + b[0] < r.size.y:
				continue
			RenderingServer.canvas_item_add_texture_rect_region(en, Rect2(r.position + Vector2(a[0], b[0]), Vector2(a[1], b[1])), t,
					Rect2(Vector2(a[2], b[2]) * ArteInterfaz.PUNTO, Vector2(a[3], b[3]) * ArteInterfaz.PUNTO))
