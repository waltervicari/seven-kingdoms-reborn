# Una tabla de un reporte (TablaInterfaz) escrita sobre piedra: con la letra de los menús, en negro, y sin renglones de colores. Se mide sola para una pantalla de
# 1080, y se agranda a la que haya. GPL-3.0-or-later. Parte de 7k-moderno.
class_name TablaMenu
extends TablaInterfaz

const TINTA := Color(0.05, 0.04, 0.03)

var centradas := false:        # menos la primera columna
	set(si):
		centradas = si
		queue_redraw()
var _letra: FontVariation      # propia: se dibuja al tamaño al que se la agranda, y no se ve borrosa


func _init(interfaz: Interfaz3D) -> void:
	super(interfaz)
	mouse_filter = MOUSE_FILTER_IGNORE
	theme = Theme.new()
	_letra = ArteMenus.letra(1.0, 0.5, 0).duplicate()
	_letra.base_font = _letra.base_font.duplicate()
	theme.default_font = _letra


## Dónde va, en la pantalla, y cuánto mide un punto de 800 x 600. "alto": si le falta, se achica entera
func medir_en(r: Rect2, punto: float) -> void:
	var e := punto / 1.8 * 1.75
	for k in 24:
		size.x = r.size.x / e
		_medir()
		if cortados().is_empty() and custom_minimum_size.y * e <= r.size.y:
			break
		e *= 0.97
	scale = Vector2.ONE * e
	(_letra.base_font as FontFile).oversampling = e * i.escala
	position = r.position
	size = Vector2(r.size.x / e, custom_minimum_size.y)


func _draw() -> void:
	var y := 0.0
	var letras := get_theme_default_font()
	if _arriba():
		var x := 0.0
		for k in titulos.size():
			draw_string(letras, Vector2(x + HUECO / 2.0, 19), titulos[k].substr(1), HORIZONTAL_ALIGNMENT_RIGHT if titulos[k][0] == ">" else HORIZONTAL_ALIGNMENT_LEFT,
					maxf(_libre_del_titulo(k), 10.0) + 1.0, TemaInterfaz.CHICA + 1, Color(0.44, 0.10, 0.03))
			x += _anchos[k]
		draw_line(Vector2(0, ALTO - 1), Vector2(size.x, ALTO - 1), Color(TINTA, 0.55), 1.0)
		y = _arriba()
	for n in filas.size():
		var f := filas[n]
		if f[0] == "+" and elegida != "" and f[1] == elegida:
			draw_rect(Rect2(0, y, size.x, _bajan[n + 1] - _bajan[n]), Color(0.75, 0.52, 0.16, 0.35))
		if f[0] == "=":
			draw_line(Vector2(0, y), Vector2(size.x, y), Color(TINTA, 0.8), 1.5)
		if f[0] == ":":
			_sueltos(f, y)
		elif _bajan[n + 1] - _bajan[n] > ALTO:
			draw_multiline_string(letras, Vector2(HUECO / 2.0, y + 19), f[2], HORIZONTAL_ALIGNMENT_LEFT, _libre(n, 0), LETRAS, -1, TINTA)
		else:
			var x := 0.0
			for k in mini(titulos.size(), f.size() - 2):
				var ancho := _libre(n, k)
				var corre := maxf(ancho - _ancho_de(f[k + 2]), 0.0) if titulos[k][0] == ">" else 0.0
				if centradas and k > 0:      # cada puesto, abajo del medio de su título
					corre = maxf((letras.get_string_size(titulos[k].substr(1), HORIZONTAL_ALIGNMENT_LEFT, -1, TemaInterfaz.CHICA + 1).x - _ancho_de(f[k + 2])) / 2.0, 0.0)
				_celda(f[k + 2], x + HUECO / 2.0 + corre, y, ancho, TINTA)
				x += _anchos[k]
		y = _bajan[n + 1]


func _celda(celda: String, x: float, y: float, ancho: float, _color: Color) -> void:
	super(celda, x, y, ancho, TINTA)
