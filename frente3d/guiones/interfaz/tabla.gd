# Una tabla de un reporte, dibujada de una vez: títulos, filas, totales y renglones sueltos, con los dibujos que vengan adentro de las
# celdas. El formato es el de SimApi::reporte (puente/sim/sim.h). Las filas que son de algo que se puede ir a ver se iluminan al pasar
# el mouse. GPL-3.0-or-later. Parte de 7k-moderno.
class_name TablaInterfaz
extends Control

const ALTO := 27.0
const LETRAS := 16
const HUECO := 22.0            # entre columnas
const LADO := 18.0             # de un dibujo
const BARRA := 130.0

var i: Interfaz3D
var titulos: PackedStringArray = []        # con "<" o ">" adelante
var filas: Array[PackedStringArray] = []   # [tipo, clave, celda, celda...]
var elegida := ""
var se_toca := Callable()      # (clave) -> bool
var al_tocar := Callable()     # (clave)

var _anchos: PackedFloat32Array = []
var _bajan: PackedFloat32Array = [0.0]     # dónde empieza cada fila, y dónde termina la última
var _sobre := -1

static var _cajas := {}


static func _caja(cual: String) -> CajaPiedra:
	if _cajas.is_empty():
		_cajas = {"titulos": CajaPiedra.de("losa", Color(0.90, 0.89, 0.87), ["losa"]), "elegida": CajaPiedra.de("losa", TemaInterfaz.DORADO, ["hueco"]),
				"encima": CajaPiedra.de("losa", TemaInterfaz.CREMA_ENCIMA, ["losa"]), "cano": CajaPiedra.de("", Color.WHITE, ["cano"]), "lleno": TemaInterfaz.liquido(TemaInterfaz.VERDE)}
	return _cajas[cual]


func _init(interfaz: Interfaz3D) -> void:
	i = interfaz
	mouse_filter = MOUSE_FILTER_PASS
	texture_filter = TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	size_flags_horizontal = SIZE_EXPAND_FILL
	size_flags_vertical = SIZE_SHRINK_BEGIN
	resized.connect(_medir)
	mouse_exited.connect(_pasar.bind(-1))


func poner(nuevos: PackedStringArray, nuevas: Array[PackedStringArray], cual := "") -> void:
	if nuevos == titulos and nuevas == filas and cual == elegida:
		return
	titulos = nuevos
	filas = nuevas
	elegida = cual
	_medir()


func _arriba() -> float:
	return ALTO + 2.0 if Array(titulos).any(func(t: String) -> bool: return t.length() > 1) else 0.0


## Dónde está esa fila en la pantalla, para tocarla.
func lugar_de(clave: String) -> Vector2:
	for k in filas.size():
		if filas[k][1] == clave:
			return get_global_rect().position + Vector2(60, _bajan[k] + 0.5 * ALTO)
	return Vector2(-1, -1)


# ---------- medir

func _medir() -> void:
	var letra := get_theme_default_font()
	_anchos.resize(titulos.size())
	_anchos.fill(0.0)
	for k in titulos.size():
		if k + 1 == titulos.size() or titulos[k + 1].length() > 1:      # si al lado no hay nada, se estira por encima
			_anchos[k] = letra.get_string_size(titulos[k].substr(1), HORIZONTAL_ALIGNMENT_LEFT, -1, TemaInterfaz.CHICA + 1).x
	for f in filas:
		if f[0] != ":":
			for k in mini(titulos.size(), f.size() - 2):
				_anchos[k] = maxf(_anchos[k], _ancho_de(f[k + 2]))
	var total := 0.0
	for k in _anchos.size():
		_anchos[k] += HUECO
		total += _anchos[k]
	if total > 0.0:
		if total <= size.x:
			for k in _anchos.size():
				_anchos[k] *= size.x / total
		else:                                  # no entra: que ceda la más ancha
			var ancha := Array(_anchos).find(Array(_anchos).max())
			_anchos[ancha] = maxf(_anchos[ancha] - (total - size.x), 80.0)
	_bajan = [_arriba()]
	for n in filas.size():
		_bajan.append(_bajan[n] + ALTO + _de_mas(n))
	custom_minimum_size.y = _bajan[-1] + 4.0
	queue_redraw()


# En una tabla de una sola columna, el texto que no entra sigue abajo: cuánto más alta es esa fila
func _de_mas(n: int) -> float:
	if titulos.size() != 1 or filas[n][0] == ":" or filas[n][2].contains("\u0001") or size.x <= HUECO or _ancho_de(filas[n][2]) <= _libre(n, 0):
		return 0.0
	return _en_renglones(n).y - get_theme_default_font().get_height(LETRAS)


func _en_renglones(n: int) -> Vector2:
	return get_theme_default_font().get_multiline_string_size(filas[n][2], HORIZONTAL_ALIGNMENT_LEFT, _libre(n, 0), LETRAS)


func _ancho_de(celda: String) -> float:
	var p := celda.split("\u0001")
	var ancho := 0.0
	for k in p.size():
		if k % 2:
			ancho += BARRA if p[k][0] == "b" else LADO + 5.0
		elif p[k]:
			ancho += get_theme_default_font().get_string_size(p[k], HORIZONTAL_ALIGNMENT_LEFT, -1, LETRAS).x
	return ancho


## Cuánto puede ocupar esa celda sin pisar a la de al lado: si la que sigue va a la derecha y es corta, también lo que le sobra.
func _libre(n: int, k: int) -> float:
	var libre := _anchos[k] - HUECO
	if titulos[k][0] != ">" and k + 1 < titulos.size() and titulos[k + 1][0] == ">" and k + 3 < filas[n].size():
		libre += maxf(_anchos[k + 1] - HUECO - _ancho_de(filas[n][k + 3]), 0.0)
	return libre


func _libre_del_titulo(k: int) -> float:
	var libre := _anchos[k] - HUECO
	for otra in range(k + 1, titulos.size()):
		if titulos[otra].length() > 1:
			break
		libre += _anchos[otra]
	return libre


## Los textos que no entran donde van.
func cortados() -> PackedStringArray:
	var r := PackedStringArray()
	for k in titulos.size():
		if titulos[k].length() > 1 and get_theme_default_font().get_string_size(titulos[k].substr(1), HORIZONTAL_ALIGNMENT_LEFT, -1, TemaInterfaz.CHICA + 1).x > _libre_del_titulo(k) + 1.0:
			r.append(titulos[k].substr(1))
	for n in filas.size():
		if filas[n][0] == ":":
			if Array(filas[n].slice(2)).map(_ancho_de).reduce(func(a: float, b: float) -> float: return a + b + 8.0, HUECO) > size.x:
				r.append(" ".join(filas[n].slice(2)))
			continue
		for k in mini(titulos.size(), filas[n].size() - 2):
			if (_en_renglones(n).x if _de_mas(n) else _ancho_de(filas[n][k + 2])) > _libre(n, k) + 1.0:
				r.append(filas[n][k + 2])
	return r


# ---------- dibujar

func _draw() -> void:
	var y := 0.0
	if _arriba():
		draw_style_box(_caja("titulos"), Rect2(1, 0, size.x - 2, ALTO))
		var x := 0.0
		for k in titulos.size():
			draw_string(get_theme_default_font(), Vector2(x + HUECO / 2.0, 19), titulos[k].substr(1), HORIZONTAL_ALIGNMENT_RIGHT if titulos[k][0] == ">" else HORIZONTAL_ALIGNMENT_LEFT,
					maxf(_libre_del_titulo(k), 10.0) + 1.0, TemaInterfaz.CHICA + 1, TemaInterfaz.TINTA_DE_TITULO)
			x += _anchos[k]
		y = _arriba()
	for n in filas.size():
		var f := filas[n]
		var r := Rect2(0, y, size.x, _bajan[n + 1] - _bajan[n])
		if f[0] == "+" and elegida != "" and f[1] == elegida:
			draw_style_box(_caja("elegida"), r.grow(-1.0))
		elif n == _sobre:
			draw_style_box(_caja("encima"), r.grow(-1.0))
		elif f[0] == "=":
			draw_style_box(_caja("titulos"), r.grow(-1.0))
		elif f[0] == ":":
			draw_rect(r, Color(0.25, 0.16, 0.06, 0.13))
		elif n % 2:
			draw_rect(r, Color(0.25, 0.16, 0.06, 0.07))
		if f[0] == ":":
			_sueltos(f, y)
		elif r.size.y > ALTO:
			draw_multiline_string(get_theme_default_font(), Vector2(HUECO / 2.0, y + 19), f[2], HORIZONTAL_ALIGNMENT_LEFT, _libre(n, 0), LETRAS, -1, TemaInterfaz.TINTA if f[0] == "+" else TemaInterfaz.TINTA_DE_TITULO)
		else:
			var x := 0.0
			for k in mini(titulos.size(), f.size() - 2):
				var ancho := _libre(n, k)
				var usa := _ancho_de(f[k + 2])
				_celda(f[k + 2], x + HUECO / 2.0 + (maxf(ancho - usa, 0.0) if titulos[k][0] == ">" else 0.0), y, ancho, TemaInterfaz.TINTA if f[0] == "+" else TemaInterfaz.TINTA_DE_TITULO)
				x += _anchos[k]
		y = _bajan[n + 1]


# Textos repartidos a lo ancho; si alguno es largo, uno detrás del otro
func _sueltos(f: PackedStringArray, y: float) -> void:
	var cuantos := f.size() - 2
	var parejo := true
	for k in cuantos:
		parejo = parejo and _ancho_de(f[k + 2]) < size.x / cuantos - HUECO
	var x := HUECO / 2.0
	for k in cuantos:
		if parejo and cuantos != 4:            # la cuenta del puntaje son cuatro, y se lee de corrido
			x = HUECO / 2.0 + k * size.x / cuantos
		_celda(f[k + 2], x, y, size.x - x, TemaInterfaz.TINTA_SUAVE)
		x += _ancho_de(f[k + 2]) + (8.0 if cuantos == 4 else HUECO)


func _celda(celda: String, x: float, y: float, ancho: float, color: Color) -> void:
	var p := celda.split("\u0001")
	var fin := x + ancho
	for k in p.size():
		if k % 2 == 0:
			if p[k]:
				draw_string(get_theme_default_font(), Vector2(x, y + 19), p[k], HORIZONTAL_ALIGNMENT_LEFT, maxf(fin - x, 1.0) + 1.0, LETRAS, color)
				x += get_theme_default_font().get_string_size(p[k], HORIZONTAL_ALIGNMENT_LEFT, -1, LETRAS).x
			continue
		var cual := int(p[k].substr(1))
		if p[k][0] == "a":                     # lo que haya, o nada
			var letra := i.inicial(cual != 0)
			var de_ancho := get_theme_default_font().get_string_size(letra, HORIZONTAL_ALIGNMENT_LEFT, -1, LETRAS).x
			draw_string(get_theme_default_font(), Vector2(x + (LADO - de_ancho) / 2.0, y + 19), letra, HORIZONTAL_ALIGNMENT_LEFT, -1, LETRAS, TemaInterfaz.TINTA_DE_TITULO)
		elif p[k][0] in ["c", "k"]:              # de un reino, o un color suelto: el de uno que ya no existe
			var r := Rect2(x + 1, y + (ALTO - 14) / 2.0, 14, 14)
			draw_rect(r, Color(0.82, 0.80, 0.76) if cual == 0 else i.indice.color(cual) if p[k][0] == "c" else Reino.COLORES[cual])
			draw_rect(r, Color(0, 0, 0, 0.7), false, 1.0)
		elif p[k][0] == "b":
			var r := Rect2(x, y + (ALTO - 14) / 2.0, BARRA, 14)
			draw_style_box(_caja("cano"), r.grow_individual(0, 2, 0, 2))
			if cual > 0:
				draw_style_box(_caja("lleno"), Rect2(r.position - Vector2(0, 2), Vector2(6.0 + (BARRA - 6.0) * cual / 1000.0, 18)))
			x += BARRA
			continue
		else:
			var t := i.panel.retrato(cual / 10, cual % 10) if p[k][0] == "t" else i.dibujo(p[k][0], cual)
			if t:
				var m := t.get_size() * minf(LADO / t.get_width(), LADO / t.get_height())
				draw_texture_rect(t, Rect2(Vector2(x + (LADO - m.x) / 2.0, y + (ALTO - m.y) / 2.0), m), false)
		x += LADO + (0.0 if k + 1 < p.size() and p[k + 1].left(1) in [",", ":"] else 5.0)


# ---------- el mouse

func _fila_en(p: Vector2) -> int:
	var n := _bajan.bsearch(p.y, false) - 1
	return n if n >= 0 and n < filas.size() and filas[n][0] == "+" and se_toca.is_valid() and se_toca.call(filas[n][1]) else -1


func _pasar(n: int) -> void:
	if n != _sobre:
		_sobre = n
		mouse_default_cursor_shape = CURSOR_POINTING_HAND if n >= 0 else CURSOR_ARROW
		queue_redraw()


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseMotion:
		_pasar(_fila_en(e.position))
	elif e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT and e.pressed:
		var n := _fila_en(e.position)
		if n >= 0:
			accept_event()
			al_tocar.call(filas[n][1])


# Qué es el dibujo que está debajo del mouse
func _get_tooltip(donde: Vector2) -> String:
	var n := _bajan.bsearch(donde.y, false) - 1
	if n < 0 or n >= filas.size() or filas[n][0] == ":":
		return ""
	var x := 0.0
	for k in mini(titulos.size(), filas[n].size() - 2):
		if donde.x < x + _anchos[k]:
			var p := filas[n][k + 2].split("\u0001")
			var a := x + HUECO / 2.0
			for q in p.size():
				var ancho := _ancho_de("\u0001".join(["", p[q], ""])) if q % 2 else _ancho_de(p[q])
				if q % 2 and donde.x >= a and donde.x < a + LADO:
					return i.reportes.que_es(p[q][0], int(p[q].substr(1)))
				a += ancho
			return ""
		x += _anchos[k]
	return ""
