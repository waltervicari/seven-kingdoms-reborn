# Llena un contenedor con piezas que tienen nombre. Cada vez que cambia algo se pide todo de nuevo, en orden; la pieza que ya
# estaba se reusa y sólo se le cambia el dato, así un botón no parpadea ni pierde el mouse de encima. La que no se pidió, se va.
#
#   p.empezar(); p.fila("vida", "Puntos", "80/100"); p.boton("reclutar", datos); p.terminar()
#
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name PiezasInterfaz
extends RefCounted

var caja: Container
var escala := 1.0
var fijo := false              # cada pieza conserva su lugar aunque otra aparezca o se vaya: ver fijos()
var cierra := false            # y los huecos se cierran cuando el mouse no está encima

var _hay := {}                 # nombre -> Control
var _pedidas := {}
var _lugar := 0
var _relleno: Control
var _adentro := {}             # nombre de una pieza que es contenedor -> sus piezas


class Renglon extends HBoxContainer:
	func _make_custom_tooltip(que: String) -> Object:
		return TemaInterfaz.ayuda(que)


func _init(donde: Container) -> void:
	caja = donde


func empezar() -> void:
	_pedidas.clear()
	_lugar = 0


func terminar() -> void:
	var quedan := fijo and not (cierra and not caja.get_global_rect().has_point(caja.get_global_mouse_position()))
	for n in _hay.keys():
		if quedan and not _pedidas.has(n):      # queda el hueco, por si vuelve
			if _adentro.has(n):                 # y nada de lo que tiene se puede tocar
				_adentro[n].empezar()
				_adentro[n].terminar()
			if _hay[n] is BotonInterfaz:
				_hay[n].poner({"fijo": true})
			_hay[n].modulate.a = 0.0
			_hay[n].mouse_filter = Control.MOUSE_FILTER_IGNORE
		elif not _pedidas.has(n):
			_sacar(n)
	if caja is GridContainer and caja.columns == 2:
		_emparejar()


# Un botón solo en su renglón mide lo mismo que los de a dos: Godot no cuenta el espacio de la columna que falta, y le salía más ancho
func _emparejar() -> void:
	var solo: bool = _hay.size() == 1 and _hay.values()[0] is BotonInterfaz
	if solo and _relleno == null:
		_relleno = Control.new()
		_relleno.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		_relleno.mouse_filter = Control.MOUSE_FILTER_IGNORE
		caja.add_child(_relleno)
	elif _relleno and not solo:
		caja.remove_child(_relleno)
		_relleno.queue_free()
		_relleno = null


func _sacar(nombre: String) -> void:
	caja.remove_child(_hay[nombre])
	_hay[nombre].queue_free()
	_hay.erase(nombre)
	_adentro.erase(nombre)


func vaciar() -> void:
	fijo = false
	empezar()
	terminar()


## Se eligió otra cosa: los grupos fijos se arman de nuevo.
func soltar_fijos() -> void:
	for g: PiezasInterfaz in _adentro.values():
		if g.fijo:
			g.vaciar()
	for c: Control in _hay.values():
		if c is ReservaInterfaz:
			c.soltar()


## Un grupo que va arriba de los botones: con el mouse en el panel, no cambia de alto.
func reserva(nombre: String) -> PiezasInterfaz:
	var c := pieza(nombre, func() -> Control: return ReservaInterfaz.new()) as ReservaInterfaz
	if not _adentro.has(nombre):
		_adentro[nombre] = PiezasInterfaz.new(c.adentro)
	_adentro[nombre].escala = escala
	_adentro[nombre].empezar()
	return _adentro[nombre]


func seguir_reservas(libre: bool) -> void:
	for c: Control in _hay.values():
		if c is ReservaInterfaz or c is BotonInterfaz:
			c.seguir(libre)
	for g: PiezasInterfaz in _adentro.values():
		g.seguir_reservas(libre)


## La que hay con ese nombre, si se pidió esta vez.
func tiene(nombre: String) -> Control:
	return _hay[nombre] if _pedidas.has(nombre) else null


## La pieza de ese nombre: la que estaba, o una nueva.
func pieza(nombre: String, crear: Callable) -> Control:
	var c: Control = _hay.get(nombre)
	if c == null:
		c = crear.call()
		c.name = nombre.validate_node_name()
		_hay[nombre] = c
		caja.add_child(c)
	if fijo:
		c.modulate.a = 1.0
		c.mouse_filter = Control.MOUSE_FILTER_STOP
	elif c.get_index() != _lugar:
		caja.move_child(c, _lugar)
	_lugar += 1
	_pedidas[nombre] = true
	return c


## Un contenedor adentro de éste, con sus propias piezas. Hay que terminar() las dos. Con 0 columnas, un renglón que se reparte según el
## size_flags_stretch_ratio de cada una: en las columnas de verdad, Godot no lo mira.
func grupo(nombre: String, columnas := 1, separacion := TemaInterfaz.ENTRE) -> PiezasInterfaz:
	var forma := "HBoxContainer" if columnas == 0 else "VBoxContainer" if columnas == 1 else "GridContainer"
	if _hay.has(nombre) and _hay[nombre].get_class() != forma:      # otro panel tenía uno que se llamaba igual, con otra forma
		_sacar(nombre)
	var c := pieza(nombre, func() -> Control:
		if columnas == 1:
			var v := VBoxContainer.new()
			v.add_theme_constant_override("separation", separacion)
			return v
		if columnas == 0:
			var h := HBoxContainer.new()
			h.add_theme_constant_override("separation", separacion)
			return h
		var g := GridContainer.new()
		g.columns = columnas
		g.add_theme_constant_override("h_separation", separacion)
		g.add_theme_constant_override("v_separation", separacion)
		return g) as Container
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if c is GridContainer:
		c.columns = columnas
	if not _adentro.has(nombre):
		_adentro[nombre] = PiezasInterfaz.new(c)
	_adentro[nombre].escala = escala
	_adentro[nombre].empezar()
	return _adentro[nombre]


## Un grupo de botones que no se corren: el que se va deja su hueco, y el nuevo va al final. Todos miden lo mismo. Con "se_cierran", el
## hueco dura mientras el mouse esté sobre el grupo: para una lista en la que el que se va no vuelve, y con el tiempo sería toda huecos.
func fijos(nombre: String, columnas := 2, se_cierran := false) -> PiezasInterfaz:
	var g := grupo(nombre, columnas)
	g.fijo = true
	g.cierra = se_cierran
	return g


func texto(nombre: String, que: String, tamano := TemaInterfaz.NORMAL, color := TemaInterfaz.LETRA, de_titulo := false, centrado := false) -> Label:
	var l := pieza(nombre, func() -> Control:
		var n := TemaInterfaz.letrero("", tamano, TemaInterfaz.LETRA, de_titulo)
		n.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		return n) as Label
	l.text = que
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER if centrado else HORIZONTAL_ALIGNMENT_LEFT
	l.add_theme_color_override("font_color", TemaInterfaz.en_piedra(color))
	return l


## "Lealtad ........ 88 → 100", y al dejar el mouse encima, la ayuda
func fila(nombre: String, rotulo: String, valor: String, color := TemaInterfaz.LETRA, ayuda := "") -> void:
	var h := pieza(nombre, func() -> Control:
		var n := Renglon.new()
		var a := TemaInterfaz.letrero("", TemaInterfaz.NORMAL, TemaInterfaz.LETRA_SUAVE)
		a.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		a.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		n.add_child(a)
		n.add_child(TemaInterfaz.letrero())
		return n)
	(h.get_child(0) as Label).text = rotulo
	(h.get_child(1) as Label).text = valor
	h.get_child(1).add_theme_color_override("font_color", TemaInterfaz.en_piedra(color))
	h.tooltip_text = ayuda
	h.mouse_default_cursor_shape = Control.CURSOR_HELP if ayuda else Control.CURSOR_ARROW


## Una barra de 0 a 1, con texto encima.
func barra(nombre: String, parte: float, encima: String, color := TemaInterfaz.VERDE, alto := 22) -> void:
	var b := pieza(nombre, func() -> Control:
		var n := ProgressBar.new()
		n.max_value = 1.0
		n.step = 0.0
		n.show_percentage = false
		n.custom_minimum_size.y = alto
		n.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var t := TemaInterfaz.letrero("", TemaInterfaz.CHICA if alto < 24 else TemaInterfaz.NORMAL, Color.WHITE)
		t.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		t.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		t.add_theme_constant_override("outline_size", 5)
		t.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.75))
		n.add_child(t)
		return n) as ProgressBar
	b.value = clampf(parte, 0.0, 1.0)
	if b.get_meta("color", Color.TRANSPARENT) != color:
		b.set_meta("color", color)
		b.add_theme_stylebox_override("fill", TemaInterfaz.liquido(color))
	(b.get_child(0) as Label).text = encima


func linea(nombre: String) -> void:
	pieza(nombre, func() -> Control: return SurcoInterfaz.new())


func boton(nombre: String, datos: Dictionary) -> BotonInterfaz:
	var b := pieza(nombre, func() -> Control: return BotonInterfaz.new()) as BotonInterfaz
	b.poner(datos.merged({"fijo": true}) if fijo else datos)
	return b
