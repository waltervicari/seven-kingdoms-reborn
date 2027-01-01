# Lo que pasa y hay que saber: las noticias, abajo a la izquierda; las propuestas de otros reinos, arriba, con sus dos botones; y
# el cartel del medio, para decir por qué algo no se pudo. Y si el reino se queda sin rey, uno grande que dice qué hacer, que se puede achicar y que a los 20 segundos se achica solo. GPL-3.0-or-later. Parte de 7k-moderno.
class_name AvisosInterfaz
extends Control

const NOTICIAS := 5            # las que se ven sin abrir el registro
const EN_EL_REGISTRO := 40
const HEREDEROS := 3           # los que se ofrecen cuando muere el rey
const DIAS := 60               # el 2D las saca de la pantalla a los 60
const DURA := 3.5              # segundos
const CORONA_DURA := 20.0      # el de la muerte del rey, después se achica solo
const AL_COSTADO := 17.5       # de las noticias, lo mismo a los dos lados: a la derecha entra la barra del registro, a dos puntos del filete
const AIRE := 3
const DE_MAS := 50.0           # dos renglones del registro

var i: Interfaz3D
var registro := false          # abierto

var _cartel := PanelContainer.new()
var _dice := TemaInterfaz.letrero("", TemaInterfaz.NORMAL + 1)
var _queda := 0.0
var _propuestas := VBoxContainer.new()
var _piezas_p: PiezasInterfaz
var _corona := PanelContainer.new()
var _piezas_c: PiezasInterfaz
var _corona_chica := false     # hasta que haya rey
var _corona_queda := CORONA_DURA      # cuánto más se queda grande; INF si el jugador ya eligió con el botón
var _corre := TemaInterfaz.corredizo()
var _marco := PanelContainer.new()
var vidrio := VidrioInterfaz.new(_marco)
var _piezas_n: PiezasInterfaz
var _titulo: PiezasInterfaz
var _desde := 9.0
var _contestadas := {}         # las propuestas con la respuesta ya dada, hasta que la partida la cumpla: no se muestran
var _borradas := 0             # día hasta el que se limpiaron las noticias


func _init() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(PRESET_FULL_RECT)

	_dice.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_dice.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_cartel.mouse_filter = MOUSE_FILTER_IGNORE
	_cartel.visible = false
	_cartel.add_child(_dice)
	for c: CanvasItem in [_cartel, _propuestas, _corona, _marco]:
		TemaInterfaz.de_piedra(c)
	add_child(_cartel)

	_propuestas.position = Vector2(TemaInterfaz.MARGEN, TemaInterfaz.BARRA_ALTO + TemaInterfaz.MARGEN)
	_propuestas.custom_minimum_size.x = 448
	_propuestas.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_propuestas)
	_piezas_p = PiezasInterfaz.new(_propuestas)

	_corona.visible = false
	_corona.custom_minimum_size.x = 560
	_corona.add_theme_stylebox_override("panel", TemaInterfaz.pared(15.0))
	_corona.add_child(LosasInterfaz.new())
	add_child(_corona)
	_piezas_c = PiezasInterfaz.new(_corona.get_child(0))

	_marco.set_anchors_and_offsets_preset(PRESET_BOTTOM_LEFT)
	_marco.grow_vertical = GROW_DIRECTION_BEGIN
	_marco.offset_left = TemaInterfaz.MARGEN
	_marco.offset_bottom = -TemaInterfaz.MARGEN
	_marco.offset_right = 640
	var hoja := CajaPiedra.de("losa", Color(1.06, 1.02, 0.93), ["losa", "filete_fino"], 9.0)      # como la de los informes, y con un filete solo
	hoja.content_margin_left = AL_COSTADO
	hoja.content_margin_right = AL_COSTADO - AIRE - TemaInterfaz.BARRA
	_marco.add_theme_stylebox_override("panel", hoja)
	add_child(vidrio)
	add_child(_marco)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 2)
	_marco.add_child(v)
	var arriba := VBoxContainer.new()
	v.add_child(TemaInterfaz.con_aire(arriba, AIRE + TemaInterfaz.BARRA))
	_titulo = PiezasInterfaz.new(arriba)
	v.add_child(_corre)
	var lista := VBoxContainer.new()
	lista.size_flags_horizontal = SIZE_EXPAND_FILL
	lista.add_theme_constant_override("separation", 0)
	_corre.add_child(TemaInterfaz.con_aire(lista, AIRE))
	_piezas_n = PiezasInterfaz.new(lista)


func de_nuevo() -> void:
	registro = false
	_contestadas.clear()
	_borradas = 0
	_desde = 9.0
	_corona_chica = false
	_corona_queda = CORONA_DURA
	callar()


## Un cartel que se va solo, o que queda hasta callar().
func decir(que: String, queda := false, color := TemaInterfaz.LETRA) -> void:
	if que == "":
		return
	_dice.text = que
	_dice.add_theme_color_override("font_color", TemaInterfaz.en_piedra(color))
	_queda = INF if queda else DURA
	_cartel.visible = true
	_cartel.modulate.a = 1.0


func callar() -> void:
	_queda = 0.0
	_cartel.visible = false


## Lo que ocupan ahora las noticias y las propuestas.
func tapan() -> Array[Rect2]:
	var r: Array[Rect2] = []
	if _marco.visible:
		r.append(_marco.get_global_rect())
	for c in _propuestas.get_children():
		r.append((c as Control).get_global_rect())
	return r


func ancho_de_propuestas() -> float:
	return _propuestas.size.x + TemaInterfaz.MARGEN if _propuestas.get_child_count() else 0.0


func opacidad(cuanto: float) -> void:
	_marco.self_modulate.a = cuanto


func fin_de_las_noticias() -> float:
	return _marco.get_rect().end.x if _marco.visible else 0.0


func ensuciar() -> void:
	_desde = 9.0


## Las últimas, o todas las que quedan anotadas. En el 2D el registro es un reporte más: reemplaza al que esté abierto, y al revés.
func abrir_registro() -> void:
	registro = not registro
	if registro and i.reportes.visible:
		i.reportes.cerrar()
	_corre.scroll_vertical = 0
	ensuciar()


## Las saca de la vista; en el registro siguen.
func borrar() -> void:
	var e := i.sim.estado()
	_borradas = e.anio * 372 + e.mes * 31 + e.dia
	registro = false
	ensuciar()


func mirar(delta: float) -> void:
	if _cartel.visible and _queda != INF:
		_queda -= delta
		_cartel.modulate.a = clampf(_queda / 0.5, 0.0, 1.0)
		if _queda <= 0.0:
			if i.obra.activa:          # vuelve a decir qué hay que hacer
				i.obra.explicar()
			else:
				_cartel.visible = false
	_desde += delta
	if _desde >= 1.0:
		_desde = 0.0
		i.rutas.revisar()
		_poner_propuestas()
		_poner_noticias()
		_poner_corona()
	if _corona.visible and not _corona_chica and not i.menu.visible and not _corona.get_global_rect().has_point(get_global_mouse_position()):
		_corona_queda -= delta
		if _corona_queda <= 0.0:
			_corona_chica = true
			_corona_queda = INF
			_poner_corona()
	if _corona.visible:            # entre las propuestas y el minimapa
		_corona.reset_size()
		var desde := maxf(ancho_de_propuestas(), 0.0) + TemaInterfaz.MARGEN
		var hasta := get_viewport_rect().size.x - TemaInterfaz.COLUMNA - 2 * TemaInterfaz.MARGEN
		_corona.position = Vector2(maxf((desde + hasta - _corona.size.x) / 2.0, desde), TemaInterfaz.BARRA_ALTO + TemaInterfaz.MARGEN)
	if _cartel.visible:
		_ubicar_cartel()
	_marco.visible = not (i.reportes.visible and i.reportes.get_global_rect().intersects(_marco.get_global_rect()))
	if _marco.visible:
		_corre.custom_minimum_size.y = _alto_justo(get_viewport_rect().size.y * 0.5)
		_marco.offset_top = _marco.offset_bottom      # crece para arriba, lo que haga falta


# Todas las noticias, aunque se pase por dos renglones; si no, las que entren enteras: ninguna cortada al pie, ni una barra por unos puntos
func _alto_justo(hasta: float) -> float:
	var todas := TemaInterfaz.alto_de(_corre)
	if todas <= hasta + DE_MAS:
		return todas
	var alto := 0.0
	for r: Control in _piezas_n.caja.get_children():
		var suyo := r.get_combined_minimum_size().y if r.visible else 0.0
		if alto + suyo > hasta:
			break
		alto += suyo
	return alto


# Abajo y al medio, pero nunca encima de las noticias. El ancho sale del texto y de la pantalla: no depende del alto
func _ubicar_cartel() -> void:
	var pantalla := get_viewport_rect().size
	var desde := fin_de_las_noticias() + TemaInterfaz.MARGEN
	var hasta := pantalla.x - TemaInterfaz.COLUMNA - 2 * TemaInterfaz.MARGEN
	var letra := _dice.get_theme_font_size("font_size")
	_dice.custom_minimum_size.x = minf(_dice.get_theme_font("font").get_multiline_string_size(_dice.text, 0, -1, letra).x + 4.0, hasta - desde - 40.0)
	_dice.size.x = _dice.custom_minimum_size.x      # ya, y que cuente sus renglones: si no, en el primer cuadro es una franja de arriba a abajo
	_dice.get_line_count()
	_cartel.reset_size()
	var pie := pantalla.y - 90.0
	if i._ayuda.visible:      # la del mouse, al empezar: va arriba de ella
		pie = minf(pie, i._ayuda.position.y - TemaInterfaz.MARGEN)
	_cartel.position = Vector2(clampf((pantalla.x - _cartel.size.x) / 2.0, desde, maxf(hasta - _cartel.size.x, desde)), pie - _cartel.size.y)


## Acepta o rechaza una propuesta. La partida la cumple en el próximo paso; acá se ve ya, que si no parece que el clic no hizo nada.
func contestar(cual: int, acepta: int) -> void:
	if i.dar(Simulacion.ORDEN_CONTESTAR, PackedInt32Array([cual, acepta])) == 0:
		_contestadas[cual] = true
		decir(i.sim.texto("mensaje_enviado"))
	ensuciar()


## Hubo un paso: lo contestado ya entró. Si no se pudo, la propuesta vuelve; y su número puede ser ahora de otra.
func entraron_las_respuestas() -> void:
	if _contestadas:
		_contestadas.clear()
		ensuciar()


func _poner_propuestas() -> void:
	var m := i.sim.mensajes()
	_piezas_p.escala = i.escala
	_piezas_p.empezar()
	for k in range(0, m.size(), Simulacion.MENSAJE_CAMPOS):
		var cual := m[k + Simulacion.MENSAJE_RECNO]
		if _contestadas.has(cual):
			continue
		var marco := _piezas_p.pieza("propuesta%d" % cual, func() -> Control:
			var c := PanelContainer.new()
			c.add_child(LosasInterfaz.new())
			c.set_meta("piezas", PiezasInterfaz.new(c.get_child(0)))
			return c)
		var q: PiezasInterfaz = marco.get_meta("piezas")
		q.empezar()
		var reino := m[k + Simulacion.MENSAJE_REINO]
		var e := q.pieza("de", func() -> Control: return EncabezadoInterfaz.new()) as EncabezadoInterfaz
		e.poner(i.nombre_de_reino(reino), "", i.indice.color(reino), null)
		q.texto("dice", i.sim.nombre("m", cual))
		q.texto("dias", i.sim.texto("dias_para_contestar").replace("%d", str(m[k + Simulacion.MENSAJE_DIAS])), TemaInterfaz.CHICA, TemaInterfaz.LETRA_SUAVE)
		var g := q.grupo("botones", 2)
		for acepta in [1, 0]:
			var motivo := i.sim.puedo(Simulacion.ORDEN_CONTESTAR, PackedInt32Array(), PackedInt32Array([cual, acepta]))
			g.boton("contesta%d" % acepta, {"texto": i.sim.texto("aceptar" if acepta else "rechazar").trim_suffix("."), "clave": "contestar%d_%d" % [cual, acepta], "cuida": true, "sobre": [cual, acepta, i.sim.nombre("m", cual)],
					"motivo": i.sim.nombre("v", motivo) if motivo else "",
					"tocar": contestar.bind(cual, acepta)})
		g.terminar()
		q.terminar()
	_piezas_p.terminar()


## Su nombre y, si está adentro de un edificio o de un barco, de cuál: hay que hacerlo salir.
func quien_hereda(h: PackedInt32Array) -> String:
	var nombre := i.sim.nombre("U", h[Simulacion.HEREDERO_RECNO])
	var clase := char(h[Simulacion.HEREDERO_CLASE])
	return nombre if clase == "u" and h[Simulacion.HEREDERO_DONDE] == h[Simulacion.HEREDERO_RECNO] else "%s (%s)" % [nombre, i.sim.nombre(clase, h[Simulacion.HEREDERO_DONDE])]


# Murió el rey: los que mejor mandan, y cada uno lleva a esa persona o al lugar donde está metida
func _poner_corona() -> void:
	var h := i.sim.herederos()
	_corona.visible = not h.is_empty() and not i.reportes.visible
	if h.is_empty():
		_corona_chica = false
		_corona_queda = CORONA_DURA
		return
	_corona.custom_minimum_size.x = 400 if _corona_chica else 560
	_piezas_c.escala = i.escala
	_piezas_c.empezar()
	var arriba := _piezas_c.grupo("arriba", 2)
	arriba.texto("titulo%d" % int(_corona_chica), i.sim.texto("sin_rey"), TemaInterfaz.NORMAL + 1 if _corona_chica else TemaInterfaz.GRANDE + 4, TemaInterfaz.ORO, true, true).size_flags_horizontal = SIZE_EXPAND_FILL
	var b := arriba.boton("achicar", {"dibujo": IconosInterfaz.de("agrandar" if _corona_chica else "achicar", 18, i.escala), "lado": Vector2(18, 18), "clave": "achicar_corona", "alto": 30,
			"ayuda": i.sim.texto("agrandar" if _corona_chica else "achicar"), "tocar": func() -> void:
				_corona_chica = not _corona_chica
				_corona_queda = INF
				_poner_corona()})
	b.size_flags_horizontal = SIZE_FILL
	b.custom_minimum_size.x = 36
	arriba.terminar()
	if _corona_chica:
		_piezas_c.terminar()
		return
	_piezas_c.texto("que_hacer", i.sim.texto("sin_rey_que_hacer"), TemaInterfaz.NORMAL, TemaInterfaz.LETRA, false, true)
	for k in range(0, mini(h.size(), HEREDEROS * Simulacion.HEREDERO_CAMPOS), Simulacion.HEREDERO_CAMPOS):
		var recno := h[k + Simulacion.HEREDERO_RECNO]
		var clase := char(h[k + Simulacion.HEREDERO_CLASE])
		var donde := h[k + Simulacion.HEREDERO_DONDE]
		_piezas_c.boton("heredero%d" % recno, {"texto": quien_hereda(h.slice(k, k + Simulacion.HEREDERO_CAMPOS)) + GenteInterfaz.PUNTO + GenteInterfaz.una(i, h[k + Simulacion.HEREDERO_RAZA]), "extra": "%s %d" % [i.sim.nombre("h", MarcasInterfaz.LIDERAZGO), h[k + Simulacion.HEREDERO_LIDERAZGO]], "clave": "heredero%d" % (k / Simulacion.HEREDERO_CAMPOS),
				"dibujo": FigurasInterfaz.textura("estrella" if h[k + Simulacion.HEREDERO_RANGO] else "soldado"), "lado": FigurasInterfaz.MEDIDAS[1], "tocar": func() -> void:
					var id := i.indice.id_de(clase, donde)
					if id:
						i.eleccion.elegir(clase, [id] as Array[int])
						i.ir_a(id)})
	_piezas_c.terminar()


# De la más nueva a la más vieja: las del juego y las de rutas.gd, que el 2D no da
func _noticias() -> Array:
	var r := []
	var n := i.sim.noticias()
	for k in range(0, mini(n.size(), EN_EL_REGISTRO * Simulacion.NOTICIA_CAMPOS), Simulacion.NOTICIA_CAMPOS):
		var cual := n[k + Simulacion.NOTICIA_CUAL]
		var x := n[k + Simulacion.NOTICIA_X]
		var y := n[k + Simulacion.NOTICIA_Y]
		r.append({"nombre": "noticia%d" % cual, "dias": n[k + Simulacion.NOTICIA_DIAS], "dia": n[k + Simulacion.NOTICIA_ANIO] * 372 + n[k + Simulacion.NOTICIA_MES] * 31 + n[k + Simulacion.NOTICIA_DIA],
				"dice": i.sim.nombre.bind("n", cual), "color": n[k + Simulacion.NOTICIA_COLOR1], "importante": n[k + Simulacion.NOTICIA_IMPORTANTE] == 1,
				"ir": (func() -> void: i.ir_al_casillero(Vector2(x + 0.5, y + 0.5))) if x >= 0 else Callable()})
	var e := i.sim.estado()
	for a: Dictionary in i.rutas.avisos:
		var dias: int = (e.cuadro - e.cuadro_dia - a.empezo) / 10      # días del calendario: lo que pasó a la tarde, a la mañana siguiente es de ayer
		var va := r.find_custom(func(f: Dictionary) -> bool: return f.dias >= dias)
		r.insert(va if va >= 0 else r.size(), {"nombre": "ruta%d_%d" % [a.id, a.cuadro], "dias": dias, "dia": a.dia, "dice": i.rutas.dice.bind(a), "color": 0,      # no nombra a ningún reino
				"importante": true, "ir": func() -> void:
					if i.indice.esta(a.id):
						i.eleccion.elegir("u", [a.id] as Array[int])
						i.ir_a(a.id)})
	return r


func _poner_noticias() -> void:
	var filas := []
	for f: Dictionary in _noticias():
		if not registro and (f.dias > DIAS or f.dia <= _borradas):
			break
		if not registro and not f.importante and (i.leccion.cual or not PreferenciasInterfaz.de("todas_las_noticias")):      # como en el 2D: en una lección, sólo las importantes
			continue
		filas.append(f)
		if filas.size() >= (EN_EL_REGISTRO if registro else NOTICIAS):
			break
	_corre.visible = filas.size() > 0
	_titulo.escala = i.escala
	_titulo.empezar()
	var h := _titulo.grupo("arriba", 2)
	h.boton("noticias", {"texto": i.sim.texto("noticias"), "clave": "noticias", "prendido": registro, "alto": 26, "letra": TemaInterfaz.CHICA,
			"ayuda": "F9", "tocar": abrir_registro})
	h.boton("borrar", {"texto": i.sim.texto("borrar_noticias"), "clave": "borrar_noticias", "alto": 26, "letra": TemaInterfaz.CHICA,
			"ayuda": "X", "tocar": borrar})
	h.terminar()
	_titulo.terminar()
	_piezas_n.empezar()
	if not registro:                   # la más nueva abajo, como en el 2D
		filas.reverse()
	for f: Dictionary in filas:
		var r := _piezas_n.pieza(f.nombre, func() -> Control: return NoticiaInterfaz.new()) as NoticiaInterfaz
		var ir: Callable = f.ir
		r.poner(i.sim.nombre("c", f.dias), (f.dice as Callable).call(), Reino.COLORES[f.color] if f.color > 0 else Color.TRANSPARENT, f.importante, i.sim.texto("ir") if ir.is_valid() else "")
		r.al_tocar = ir
	_piezas_n.terminar()
