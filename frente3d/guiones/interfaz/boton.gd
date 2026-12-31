# Un botón de la interfaz: qué hace, cuánto cuesta y, si está apagado, por qué. La ayuda larga sale al dejar el mouse encima.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name BotonInterfaz
extends Button

signal derecho                 # clic derecho

var clave := ""                # para que la prueba lo encuentre: "RECLUTAR:3,1"
var motivo := ""
var alto := float(TemaInterfaz.BOTON_ALTO)

const MARCA := Vector2(22, 19)
const LETRA_CHICA := TemaInterfaz.CHICA      # la más chica de lo que dice un botón: antes crece, y va sin su figura. Lo vigila ./sk probar paneles3d
const AIRE_DE_CARA := 10       # de una cara en una lista a lo que dice
const ALTO := 54.0             # el de los que tienen su lugar fijo: entran dos renglones, o tres si uno es del motivo
const MOTIVO := 12             # la letra del motivo, en 1080
const SE_LEE := 10.0           # puntos de la pantalla: con menos, un motivo no se lee
const ENTRE_RENGLONES := -2
const AIRE_DEL_ALTO := 4.0     # lo que sobra, por lo menos, de arriba a abajo

const PRECIO_ABAJO := 13

# Los que gastan o no tienen vuelta ("cuida") no aceptan un clic que era para otra cosa: el segundo de dos seguidos en el mismo lugar, si abajo ya hay otro u otra
# persona, y uno que llega cuando lo de abajo del mouse quieto recién cambió solo. Dos clics seguidos en lo mismo valen los dos
const APURO := 800             # ms entre dos clics seguidos: los de un doble clic lento
const RECIEN := 500            # ms para darse cuenta de que cambió
const EL_MISMO_LUGAR := 12.0

static var alto_fijo := ALTO
static var letra_motivo := MOTIVO

static var _el_primero := []   # qué botón, y haciendo qué, recibió el último clic
static var _ultimo := {}       # el último clic que valió: {quien, donde, cuando}
static var _bajo := []         # el _quien() de los que cuidan y están abajo del mouse
static var el_mouse := Vector2.INF      # dónde está, según el último aviso que llegó: lo pone Interfaz3D
static var _mouse := Vector2.INF        # y dónde estaba en el último mirar()
static var _cambio := -100000  # cuándo cambió solo

var _caja := HBoxContainer.new()
var _dibujo := RetratoInterfaz.new()
var _texto := TemaInterfaz.letrero()
var _porque := TemaInterfaz.letrero("", TemaInterfaz.CHICA, TemaInterfaz.TINTA_DE_MOTIVO)
var _precio := TemaInterfaz.letrero("", PRECIO_ABAJO, TemaInterfaz.ORO)      # el precio, si al lado no deja entrar la figura
var _extra := TemaInterfaz.letrero("", TemaInterfaz.CHICA, TemaInterfaz.ORO)
var _cuantos := TemaInterfaz.letrero()      # los que hay en la cola, aparte del precio
var _marca := TextureRect.new()
var _letra := TemaInterfaz.NORMAL
var _figura := false           # lleva una tallada, que se ve si entra
var _solo_texto := false
var _fijo := false
var _con_motivo := false
var _pide := 0.0               # el alto que le hace falta ahora, si es de los de lugar fijo
var _crecio := {}              # si no entraba en alto_fijo: {texto, alto}. Con el mouse en el panel no vuelve a achicarse, aunque el motivo se vaya: lo de abajo no se corre
var _al_tocar := Callable()
var _al_derecho := Callable()
var _sobre: Variant            # a quién o a qué le toca, si la clave no alcanza para saberlo
var _cuida := false
var _bajo_el_clic := []        # para quién se apretó, hasta que se suelta


func _init() -> void:
	focus_mode = Control.FOCUS_NONE
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	custom_minimum_size.y = alto
	_caja.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_caja.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 7)
	add_child(_caja)
	_caja.add_child(_dibujo)
	var v := VBoxContainer.new()
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_theme_constant_override("separation", 0)
	_caja.add_child(v)
	for l: Label in [_texto, _porque]:
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		v.add_child(l)
	_precio.visible = false
	v.add_child(_precio)
	_texto.add_theme_constant_override("line_spacing", ENTRE_RENGLONES)
	_porque.add_theme_constant_override("line_spacing", ENTRE_RENGLONES)
	_marca.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_marca.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	_marca.custom_minimum_size = MARCA
	_marca.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_caja.add_child(_marca)
	_extra.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_caja.add_child(_extra)
	_cuantos.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_cuantos.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_cuantos.custom_minimum_size.x = 34
	_cuantos.visible = false
	_caja.add_child(_cuantos)
	_caja.minimum_size_changed.connect(_medir)
	resized.connect(_achicar)
	pressed.connect(func() -> void:
		var era := _bajo_el_clic
		_bajo_el_clic = []
		if _cuida and era and era != _quien():      # cambió entre apretar y soltar
			return
		if _al_tocar.is_valid():
			_al_tocar.call())
	button_up.connect(func() -> void: _bajo_el_clic = [])
	derecho.connect(func() -> void:
		if _al_derecho.is_valid():
			_al_derecho.call())


# Una palabra larga ("Hinausschicken") se escribe más chica antes que partirla, y va sin su figura antes que con la letra más chica
func _achicar() -> void:
	var entra := size.x - (_caja.offset_left - _caja.offset_right) - 1.0
	_precio.visible = false
	_extra.visible = _extra.text != ""
	var separa := _caja.get_theme_constant("separation")
	for c: Control in [_marca, _extra, _cuantos] if _figura else [_dibujo, _marca, _extra, _cuantos]:
		if c.visible:
			entra -= c.get_combined_minimum_size().x + separa
	var letra := _que_letra(entra)
	var del_precio := 0.0          # lo que ocupa abajo del texto
	if _fijo and _extra.visible and letra[0] < LETRA_CHICA:
		del_precio = PRECIO_ABAJO + 4.0
		entra += _extra.get_combined_minimum_size().x + separa
		letra = _que_letra(entra, del_precio)
		_extra.visible = false
		_precio.visible = true
	if _figura:
		var lleva := Vector2.ZERO
		for lado: Vector2 in FigurasInterfaz.MEDIDAS.slice(0 if _fijo else 1):      # en una lista, el renglón no crece
			if lleva == Vector2.ZERO and _que_letra(entra - lado.x - separa, del_precio) == letra:
				lleva = lado
		if lleva == Vector2.ZERO and _fijo:      # con la letra algo más chica, y el precio al lado o abajo del texto: lo que la deje más grande
			var mejor := 0.0
			var con := letra
			for abajo in ([false, true] if _extra.visible and not _con_motivo else [false]):
				for lado: Vector2 in FigurasInterfaz.MEDIDAS + [FigurasInterfaz.CHICA]:
					var otra := _que_letra(entra - lado.x - separa + (_extra.get_combined_minimum_size().x + separa if abajo else 0.0), PRECIO_ABAJO + 4.0 if abajo else del_precio)
					var vale: float = otra[0] + lado.x / 8.0
					if otra[0] >= LETRA_CHICA and otra[1] == con[1] and vale > mejor and _entra_entera(entra - lado.x - separa + (_extra.get_combined_minimum_size().x + separa if abajo else 0.0), otra[0]):
						mejor = vale
						lleva = lado
						letra = otra
						_precio.visible = abajo or del_precio > 0.0
			if _precio.visible:
				_extra.visible = false
		if lleva:
			_dibujo.custom_minimum_size = lleva
		_dibujo.visible = lleva != Vector2.ZERO
		_alinear(_solo_texto and not _dibujo.visible)
	var suya: int = letra_motivo if _fijo else maxi(TemaInterfaz.CHICA, letra_motivo)
	if _porque.get_theme_font_size("font_size") != suya:
		_porque.add_theme_font_size_override("font_size", suya)
	if _texto.get_theme_font_size("font_size") != letra[0]:
		_texto.add_theme_font_size_override("font_size", letra[0])
	_pide = letra[1]
	if _fijo and letra[1] > maxf(alto_fijo, _crecio.get("alto", 0.0)):
		_crecio = {"texto": _texto.text, "alto": letra[1]}
	_medir()


## En cada cuadro. libre: nadie está por tocar nada del panel, y el que había crecido vuelve a lo que le hace falta.
func seguir(libre: bool) -> void:
	if libre and _fijo and _crecio.get("alto", 0.0) > maxf(_pide, alto_fijo):
		_crecio = {"texto": _texto.text, "alto": _pide}
		_medir()


# Si la palabra más larga entra sin partirse
func _entra_entera(ancho: float, tamano: int) -> bool:
	for palabra in _texto.text.split(" "):
		if get_theme_default_font().get_string_size(palabra, HORIZONTAL_ALIGNMENT_LEFT, -1, tamano).x > ancho:
			return false
	return true


# Con ese ancho para el texto: [el tamaño de la letra, el alto que hace falta si es de los de lugar fijo]
func _que_letra(entra: float, abajo := 0.0) -> Array:
	var tamano := _letra
	if entra <= 40.0:              # todavía no tiene su ancho
		return [tamano, alto_fijo]
	var letras := get_theme_default_font()
	for palabra in _texto.text.split(" "):
		while tamano > TemaInterfaz.CHICA - 4 and letras.get_string_size(palabra, HORIZONTAL_ALIGNMENT_LEFT, -1, tamano).x > entra:
			tamano -= 1
	if _texto.text.contains("\n"):      # en una lista, cada cosa en su renglón
		for renglon in _texto.text.split("\n"):
			while tamano > LETRA_CHICA and letras.get_string_size(renglon, HORIZONTAL_ALIGNMENT_LEFT, -1, tamano).x > entra:
				tamano -= 1
	if not _fijo:
		return [tamano, 0.0]
	var del_motivo := _alto_de(_porque.text, entra, letra_motivo) if _con_motivo else 0.0
	var usan := func(t: int) -> float: return _alto_de(_texto.text, entra, t) + del_motivo + abajo + AIRE_DEL_ALTO
	while tamano > maxi(LETRA_CHICA, letra_motivo) and usan.call(tamano) > alto_fijo:
		tamano -= 1
	var pide: float = usan.call(tamano)
	return [tamano, alto_fijo if pide <= alto_fijo else ceilf(pide) + AIRE_DEL_ALTO]


func _alto_de(que: String, ancho: float, tamano: int) -> float:
	var letras := get_theme_default_font()
	var suyo := letras.get_multiline_string_size(que, HORIZONTAL_ALIGNMENT_LEFT, ancho, tamano).y
	return suyo + (roundf(suyo / letras.get_height(tamano)) - 1.0) * ENTRE_RENGLONES


func _alinear(al_medio: bool) -> void:
	for l: Label in [_texto, _porque]:
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER if al_medio else HORIZONTAL_ALIGNMENT_LEFT


func ancho_de_lo_que_dice() -> float:
	return get_theme_default_font().get_string_size(_texto.text, HORIZONTAL_ALIGNMENT_LEFT, -1, _letra).x + 16.0


# Button calcula su medida con su propio texto y no pregunta: hay que decírsela
func _medir() -> void:
	custom_minimum_size.y = maxf(alto_fijo, _crecio.get("alto", 0.0)) if _fijo else maxf(alto, _caja.get_combined_minimum_size().y + 12.0)


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT and e.pressed:
		# El segundo de un doble clic es para el que recibió el primero: si éste salió recién abajo del mouse, como el «Sí» de una pregunta, nadie lo eligió
		if e.double_click and _el_primero != [get_instance_id(), clave]:
			accept_event()
		elif _cuida and _no_es_para_este():
			accept_event()
		else:
			_bajo_el_clic = _quien()
			anotar(_quien(), el_mouse)
		_el_primero = [get_instance_id(), clave]
	if e is InputEventMouseButton and e.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
		_mouse = Vector2.INF       # corre la lista: lo que llega abajo del mouse lo trajo quien juega
	if e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_RIGHT and e.pressed and not disabled:
		derecho.emit()
		accept_event()


func _quien() -> Array:
	return [clave] if _sobre == null else [clave.get_slice(":", 0), _sobre]      # el lugar en la lista va en la clave, y puede cambiar sin que cambie la persona


static func anotar(quien: Array, donde: Vector2) -> void:
	_ultimo = {"quien": quien, "donde": donde, "cuando": Time.get_ticks_msec()}


static func es_para_otro(quien: Array, donde: Vector2) -> bool:
	var ahora := Time.get_ticks_msec()
	return not _ultimo.is_empty() and ahora - _ultimo.cuando < APURO and donde.distance_to(_ultimo.donde) < EL_MISMO_LUGAR and quien != _ultimo.quien


# Ídem, y además: el mouse estaba quieto y esto recién llegó ahí
func _no_es_para_este() -> bool:
	var donde := el_mouse
	return es_para_otro(_quien(), donde) or donde == _mouse and (Time.get_ticks_msec() - _cambio < RECIEN or not _quien() in _bajo)


## En cada cuadro: si con el mouse quieto cambió lo que tiene abajo.
static func mirar(arbol: SceneTree) -> void:
	var donde := el_mouse
	var hay := []
	for b: BotonInterfaz in arbol.get_nodes_in_group(&"cuidan"):
		if b.is_visible_in_tree() and b.get_global_rect().has_point(donde):
			hay.append(b._quien())
	if donde != _mouse:
		_cambio = -100000
	elif hay != _bajo:
		_cambio = Time.get_ticks_msec()
	_mouse = donde
	_bajo = hay


## Para una prueba: el clic que sigue es de alguien que miró lo que apretaba.
static func con_calma() -> void:
	_ultimo = {}
	_mouse = Vector2.INF


## En una pantalla chica todo se achica, y el motivo de uno apagado quedaba en 7 puntos: ahí va más grande, y los que tienen lugar fijo son más altos para que entre.
static func medidas(escala: float) -> void:
	letra_motivo = clampi(ceili(SE_LEE / escala), MOTIVO, 15)
	alto_fijo = ALTO + 5.0 * (letra_motivo - MOTIVO)


## cuantos (los que esperan, a la derecha de todo), cuida (gasta o no tiene vuelta), sobre (de quién es, si la clave no lo dice),
## texto, extra (a la derecha: el costo, cuántos hay), ayuda, motivo (si no se puede), dibujo y su lado, figura (la tallada de FigurasInterfaz, en vez del dibujo), marca (otro dibujo, chico),
## vida (de 0 a 1, una barrita al pie de la cara), sello (otro dibujo, en la esquina de la cara),
## prendido, tocar, derecho, clave, alto, letra, de_lista (el texto a la izquierda aunque esté solo)
func poner(d: Dictionary) -> void:
	clave = d.get("clave", "")
	_sobre = d.get("sobre")
	if _cuida != d.get("cuida", false):
		_cuida = not _cuida
		if _cuida:
			add_to_group(&"cuidan")
		else:
			remove_from_group(&"cuidan")
	_fijo = d.get("fijo", false)
	_caja.offset_top = 1.0 if _fijo else 7.0
	_caja.offset_bottom = -_caja.offset_top
	_texto.text = d.get("texto", "")
	_texto.visible = _texto.text != ""
	if _texto.text and _crecio.get("texto", "") != _texto.text:
		_crecio = {}
	_texto.autowrap_mode = TextServer.AUTOWRAP_OFF if _texto.text.length() <= 4 else TextServer.AUTOWRAP_WORD_SMART      # un número no se parte
	_extra.text = d.get("extra", "")
	_extra.visible = _extra.text != ""
	_precio.text = _extra.text
	_cuantos.visible = d.has("cuantos")      # el lugar está siempre: el precio no se corre con el primero
	_cuantos.text = "× %d" % d.cuantos if d.get("cuantos", 0) else ""
	motivo = d.get("motivo", "")
	disabled = motivo != ""
	_porque.text = motivo
	_con_motivo = motivo != "" and d.get("motivo_a_la_vista", true)
	_porque.visible = _con_motivo
	_texto.add_theme_color_override("font_color", TemaInterfaz.en_piedra(TemaInterfaz.LETRA_APAGADA if disabled else TemaInterfaz.LETRA))
	_extra.add_theme_color_override("font_color", TemaInterfaz.en_piedra(TemaInterfaz.LETRA_APAGADA if disabled else d.get("color_extra", TemaInterfaz.ORO)))
	_precio.add_theme_color_override("font_color", _extra.get_theme_color("font_color"))
	_figura = d.get("figura", "") != "" and d.get("dibujo") == null
	_dibujo.texture = FigurasInterfaz.textura(d.figura) if _figura else d.get("dibujo")
	if not _figura:                # si no, lo dice _achicar()
		_dibujo.visible = _dibujo.texture != null
	_dibujo.enmarcado = _dibujo.texture != null and _dibujo.texture.has_meta(&"retrato")
	_dibujo.sello = d.get("sello")
	_dibujo.vida = d.get("vida", -1.0)
	_marca.texture = d.get("marca")
	_marca.visible = _marca.texture != null
	var ajustado: bool = _dibujo.texture != null and not _figura and not _extra.visible and not _con_motivo and (not _texto.visible or _marca.visible)      # un dibujo y nada que leer
	_caja.offset_left = 4.0 if ajustado else 7.0
	_caja.offset_right = -_caja.offset_left
	(_texto.get_parent() as Control).visible = _texto.visible or _porque.visible
	var solo_texto: bool = _dibujo.texture == null and not _extra.visible and not d.get("de_lista", false)
	_caja.alignment = BoxContainer.ALIGNMENT_CENTER if not _texto.visible and not _porque.visible and not _extra.visible else BoxContainer.ALIGNMENT_BEGIN
	_solo_texto = not _extra.visible and not d.get("de_lista", false)
	_alinear(solo_texto)
	_letra = d.get("letra", TemaInterfaz.NORMAL)
	_caja.remove_theme_constant_override("separation")
	if not _figura:
		_dibujo.custom_minimum_size = d.get("lado", Vector2(24, 24))
		if _dibujo.enmarcado and _dibujo.custom_minimum_size.x > 40.0:      # en una lista, aire entre la cara y lo que dice
			_dibujo.custom_minimum_size.x += 2.0 * ColumnasInterfaz.AIRE
			_caja.add_theme_constant_override("separation", AIRE_DE_CARA)
	_achicar()
	alto = d.get("alto", TemaInterfaz.BOTON_ALTO)
	_medir()
	_dibujo.modulate = Color(1, 1, 1, 0.45) if disabled else Color.WHITE
	toggle_mode = d.has("prendido")
	if toggle_mode:
		set_pressed_no_signal(d.prendido)
	_al_tocar = d.get("tocar", Callable())
	_al_derecho = d.get("derecho", Callable())
	var ayuda: String = d.get("ayuda", "")
	if motivo and not ayuda.contains(motivo):
		ayuda = (ayuda + "\n\n" if ayuda else "") + motivo
	tooltip_text = ayuda


# La de Godot no corta los renglones
func _make_custom_tooltip(que: String) -> Object:
	return TemaInterfaz.ayuda(que)
