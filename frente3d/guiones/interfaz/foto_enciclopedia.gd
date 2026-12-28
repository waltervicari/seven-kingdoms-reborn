# La foto de una lámina de la Enciclopedia, con su borde: la del mundo 3D (laminas_menu.gd) o, si falta, la del 2D. En las guaridas son varias, con el nombre de
# cada una abajo, en su orden (Simulacion.enciclopedia, "@"). GPL-3.0-or-later. Parte de 7k-moderno.
class_name FotoEnciclopedia
extends Control

const LADO := Vector2(614, 576)
const LETRA := 24
const ENTRE := 6.0             # una guarida y otra

var nombres: Array[PackedStringArray] = []      # x, y, ancho, alto, nombre

var _cual := 0
var _fotos: Array[Texture2D] = []
var _lugares: Array[Rect2] = []


func _init() -> void:
	custom_minimum_size = LADO
	mouse_filter = MOUSE_FILTER_IGNORE
	texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


## dice: los renglones de esa lámina
func poner(sim: Simulacion, cual: int, dice: PackedStringArray) -> void:
	nombres.clear()
	for l in dice:
		if l[0] == "@":
			nombres.append(l.substr(1).split("\t"))
	if cual != _cual:
		_cual = cual
		_leer(sim, "enciclopedia%d_%d" % [cual / 100, cual % 100])
	if _fotos.size() == nombres.size():      # los nombres, abajo de cada foto de las nuevas
		for k in nombres.size():
			var r := _lugares[k]
			nombres[k] = PackedStringArray([str(r.position.x + 6), str(r.end.y - 36), str(r.size.x - 12), "32", nombres[k][4]])
	queue_redraw()


func _leer(sim: Simulacion, clave: String) -> void:
	_fotos.clear()
	_lugares.clear()
	if nombres:
		var medio := (LADO - Vector2.ONE * ENTRE) / 2.0
		for k in nombres.size():
			var foto := LaminasMenu.de("%s_%d" % [clave, k + 1])
			if foto:
				_fotos.append(foto)
				_lugares.append(Rect2(Vector2(k % 2, k / 2) * (medio + Vector2.ONE * ENTRE), medio if k < 2 or nombres.size() == 4 else Vector2(LADO.x, medio.y)))
	elif LaminasMenu.de(clave):
		_fotos.append(LaminasMenu.de(clave))
		_lugares.append(Rect2(Vector2.ZERO, LADO))
	if _fotos.size() < maxi(nombres.size(), 1):
		var img := sim.dibujo("E", _cual)
		_fotos.clear()
		_lugares.clear()
		if img:
			img.generate_mipmaps()
			_fotos.append(ImageTexture.create_from_image(img))
			_lugares.append(Rect2(Vector2.ZERO, LADO))


func hay_foto() -> bool:
	return not _fotos.is_empty()


## Todos con la misma letra, la que hace falta para que entre el más largo
func letra() -> int:
	var tamano := LETRA
	for n in nombres:
		while tamano > TemaInterfaz.CHICA and TemaInterfaz.titulos().get_string_size(n[4], HORIZONTAL_ALIGNMENT_LEFT, -1, tamano).x > float(n[2]):
			tamano -= 1
	return tamano


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, LADO), Color(0.05, 0.05, 0.05))
	for k in _fotos.size():
		LaminasMenu.llenar(self, _fotos[k], _lugares[k])
	var tamano := letra()
	var letras := TemaInterfaz.titulos()
	for n in nombres:
		var donde := Vector2(float(n[0]), float(n[1]) + (float(n[3]) + letras.get_ascent(tamano) - letras.get_descent(tamano)) / 2.0)
		draw_string_outline(letras, donde, n[4], HORIZONTAL_ALIGNMENT_CENTER, float(n[2]), tamano, 7, Color(0.05, 0.035, 0.02, 0.85))
		draw_string(letras, donde, n[4], HORIZONTAL_ALIGNMENT_CENTER, float(n[2]), tamano, TemaInterfaz.ORO)
