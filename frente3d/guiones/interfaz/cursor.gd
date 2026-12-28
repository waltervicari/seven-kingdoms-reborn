# El cursor: la mano enguantada del 2D, con lo que decía cada color (Power::detect_cursor... de OPOWER.cpp): clara y brillante sobre lo propio, roja sobre lo
# que no lo es, azul en el nudo de un enlace que se puede tocar, y verde sobre lo que se detonaría con Mayúsculas. Lo demás, el guante de siempre.
#
# Es el cursor del sistema con otra imagen, no algo que dibuje el juego: lo mueve la placa, aunque el juego vaya a tirones, y afuera de la ventana el escritorio
# pone la suya solo. Todas las manos quedan cargadas de una vez, cada una en una forma del sistema que la interfaz no usa, y cambiar de mano es cambiar de
# forma. Se rehacen sólo si cambia el tamaño de la ventana. Las fotos: arte/interfaz/cursor.py. GPL-3.0-or-later. Parte de 7k-moderno.
class_name CursorInterfaz
extends Node

const ALTO := 38.0             # a 1080; en 4K, el doble
const MENOS := 30              # en una pantalla chica no se achica más: es lo que medía en el 2D
const REPONER := 0.3           # segundos: al sacarle o ponerle el marco a la ventana (F11), hay escritorios que le dejan su flecha, y Godot no se entera
const LADO := 512.0            # de las fotos, y dónde está en ellas la punta del dedo: PUNTA de cursor.py
const PUNTA := 20.0
const MANOS := {"normal": Input.CURSOR_ARROW, "propio": Input.CURSOR_CROSS, "ajeno": Input.CURSOR_MOVE, "enlace": Input.CURSOR_DRAG, "detona": Input.CURSOR_CAN_DROP}
const TAMBIEN: Array[Input.CursorShape] = [Input.CURSOR_POINTING_HAND, Input.CURSOR_HELP]      # sobre los botones, en el 2D, seguía siendo la misma

var p: Partida3D
var cual := "normal"
var _lado := 0
var _reponer := 0.0            # lo que falta para volver a ponerla


func _init(partida: Partida3D) -> void:
	p = partida


func _ready() -> void:
	if not DisplayServer.has_feature(DisplayServer.FEATURE_CUSTOM_CURSOR_SHAPE):
		set_process(false)
		return
	var v := get_window()
	v.size_changed.connect(_a_medida)
	for s: Signal in [v.size_changed, v.focus_entered, v.mouse_entered]:
		s.connect(func() -> void: _reponer = REPONER)
	_a_medida()


func _exit_tree() -> void:
	Input.set_default_cursor_shape(Input.CURSOR_ARROW)


## La mano, de tantos píxeles de lado, y dónde apunta.
static func mano(nombre: String, lado: int) -> Image:
	var img: Image = load("res://arte/interfaz/cursor_%s.webp" % nombre).duplicate()
	img.premultiply_alpha()                    # si no, al achicar, lo transparente mancha el filo
	img.resize(lado, lado, Image.INTERPOLATE_LANCZOS)
	for y in lado:
		for x in lado:
			var c := img.get_pixel(x, y)
			if c.a > 0.0:
				img.set_pixel(x, y, Color(minf(c.r / c.a, 1.0), minf(c.g / c.a, 1.0), minf(c.b / c.a, 1.0), c.a))
	return img


static func punta(lado: int) -> Vector2:
	return (Vector2.ONE * PUNTA * lado / LADO).floor()


static func lado_para(escala: float) -> int:
	return maxi(MENOS, roundi(ALTO * escala))


func _a_medida() -> void:
	var lado := lado_para(p.interfaz.escala)
	if lado == _lado:
		return
	_lado = lado
	for nombre: String in MANOS:
		var t := ImageTexture.create_from_image(mano(nombre, lado))
		Input.set_custom_mouse_cursor(t, MANOS[nombre], punta(lado))
		if nombre == "normal":
			for forma in TAMBIEN:
				Input.set_custom_mouse_cursor(t, forma, punta(lado))


func _process(dt: float) -> void:
	if _reponer > 0.0:
		_reponer -= dt
		if _reponer <= 0.0:
			var forma := DisplayServer.cursor_get_shape()
			DisplayServer.cursor_set_shape(DisplayServer.CURSOR_WAIT)
			DisplayServer.cursor_set_shape(forma)
	var toca := _la_que_toca()
	if toca != cual:
		cual = toca
		Input.set_default_cursor_shape(MANOS[toca])


func _la_que_toca() -> String:
	var i := p.interfaz
	if not p.hay_partida or i.menu.visible or i.obra.activa or i.raton_sobre_la_interfaz() or i.eleccion.recuadro.size != Vector2.ZERO:
		return "normal"
	if i.enlaces.sobre:
		return "enlace"
	var id := i.eleccion.sobre
	if not id or not i.indice.esta(id) or i.indice.clase(id) == "s":
		return "normal"
	if i.indice.es_propio(id):
		return "detona" if i.eleccion.orden == Simulacion.ORDEN_ATACAR_UNIDAD else "propio"
	return "ajeno"
