# La pila de un panel: detrás de lo que se lee (nombre, datos, tablas) pone solo una losa clara, y deja los botones sobre la piedra áspera, como en el 2D.
# No cambia el lugar de nada: un VBoxContainer que además dibuja. GPL-3.0-or-later. Parte de 7k-moderno.
class_name LosasInterfaz
extends VBoxContainer

const SALE := Vector2(5.0, 2.5)      # cuánto sobresale la losa de lo que lleva encima

static var _losa: CajaPiedra


func _init() -> void:
	if _losa == null:
		_losa = CajaPiedra.de("losa", Color.WHITE, ["losa"])
	sort_children.connect(queue_redraw)


# 0, va suelto sobre la piedra; 1, se junta con sus vecinos en una losa; 2, tiene la suya
func _como(c: Control) -> int:
	if c is EncabezadoInterfaz or c is ProgressBar:
		return 2
	if c is ReservaInterfaz:         # tiene las suyas
		return 0
	if c is GenteInterfaz.Cuantas and c.text == "":      # nadie adentro: el lugar queda, sin una losa vacía
		return 0
	if c is Button:
		return 1 if c is ColumnasInterfaz else 0
	if c is GridContainer or c is BoxContainer and not c is PiezasInterfaz.Renglon:      # un rótulo con su botón al lado
		return 1 if c.get_child_count() and c.get_child(0) is Label else 0
	return 1


func _es_dato(c: Control) -> bool:
	return c is PiezasInterfaz.Renglon or c is ColumnasInterfaz and c.theme_type_variation == &"Dato"


func _draw() -> void:
	var va := Rect2()
	var antes: Control = null      # el renglón de arriba, en la misma losa
	var surcos: Array[float] = []
	for c: Control in get_children():
		if not c.visible or c.size.y < 1.0:
			continue
		var como := _como(c)
		if c is SurcoInterfaz:         # separa adentro de una losa; entre una y otra ya alcanza con la piedra
			c.self_modulate.a = 1.0 if va.has_area() else 0.0
			como = 1 if va.has_area() else 0
		if como != 1 or not va.has_area():
			_poner(va, surcos)
			va = Rect2()
			antes = null
		if como:
			var r := Rect2(-SALE.x, c.position.y - SALE.y, size.x + 2.0 * SALE.x, c.size.y + 2.0 * SALE.y)
			if _es_dato(antes) and _es_dato(c):
				surcos.append((antes.position.y + antes.size.y + c.position.y) / 2.0)
			va = va.merge(r) if va.has_area() else r
			antes = c
		if como == 2:
			_poner(va, surcos)
			va = Rect2()
			antes = null
	_poner(va, surcos)


func _poner(r: Rect2, surcos: Array[float]) -> void:
	if r.has_area():
		draw_style_box(_losa, r)
		for y in surcos:
			SurcoInterfaz.tallar(self, 0.0, size.x, y, 0.55)
	surcos.clear()
