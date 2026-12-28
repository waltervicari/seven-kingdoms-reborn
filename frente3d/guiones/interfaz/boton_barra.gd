# Un botón de la barra de piedra. La forma dice cuál: "rollo" (el rótulo de un informe), "boton" (el chico, con su dibujo tallado), "menu" y "globo" (un modo del
# minimapa, o la brújula). La explicación, la clave y lo que hace son los de cualquier otro botón de la partida. GPL-3.0-or-later. Parte de 7k-moderno.
class_name BotonBarra
extends BotonInterfaz

# aire de la sombra, orilla que no se estira y alto con el que se hizo: arte/interfaz/barra.py
const PIEZAS := {"rollo": [Vector2(4, 6), Vector2(22, 12), 38.0], "menu": [Vector2(3, 3), Vector2(14, 14), 52.0]}
const CLARO := Color(1.13, 1.12, 1.08)
const TINTA := Color(0.17, 0.10, 0.05)
const TINTA_ENCIMA := Color(0.44, 0.08, 0.02)
const AMARILLO := Color(1.0, 0.93, 0.16)

var letra := LetraMenu.new()
var tallado := ""              # lento, rapido, pausa o andar
var flecha := 0                # al lado del globo: 1 a la derecha, -1 a la izquierda
var hundido := false:          # el globo del modo que se está viendo
	set(si):
		if hundido != si:
			hundido = si
			queue_redraw()

var aguja := 0.0:              # de la brújula, los grados que gira
	set(va):
		if aguja != va:
			aguja = va
			queue_redraw()

var _forma := "boton"
var _globo := ""


func _init(forma: String, globo := "") -> void:
	super()
	_forma = forma
	_globo = globo
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	for e in ["normal", "hover", "pressed", "hover_pressed", "disabled", "focus"]:
		add_theme_stylebox_override(e, StyleBoxEmpty.new())
	_caja.visible = false          # lo que lleva escrito va en su letra, y no en la de los paneles
	letra.sola = false
	add_child(letra)
	for s: Signal in [mouse_entered, mouse_exited, button_down, button_up]:
		s.connect(_mirarse)


## Lo mismo que poner(), más: tallado, y rotulo, que es lo que dice.
func vestir(d: Dictionary) -> void:
	poner(d)
	_texto.text = d.get("rotulo", "")      # para quien busca un botón por lo que dice
	tallado = d.get("tallado", "")
	if letra.text != _texto.text or letra.estilo == "":
		letra.poner(_texto.text, "oro_chico" if _forma == "menu" else "tecla")
		letra.add_theme_color_override("font_color", AMARILLO if _forma == "menu" else TINTA)
	queue_redraw()


func _medir() -> void:
	custom_minimum_size = Vector2.ZERO


## Dónde va, y cuál es el lugar de su letra.
func ubicar(r: Rect2) -> void:
	position = r.position
	size = r.size
	var aire := {"rollo": 13.0, "menu": 10.0}.get(_forma, 2.0) as float
	letra.position = Vector2(aire, 0)
	letra.size = r.size - Vector2(2.0 * aire, 0)
	queue_redraw()


func _mirarse() -> void:
	var encima := is_hovered() and not disabled
	self_modulate = CLARO if encima and _forma != "rollo" else Color.WHITE      # el rollo tiene el suyo, encendido
	if _forma == "rollo":
		letra.add_theme_color_override("font_color", TINTA_ENCIMA if encima else TINTA)
	letra.position.y = 1.0 if _abajo() else 0.0
	queue_redraw()


func _abajo() -> bool:
	return get_draw_mode() in [DRAW_PRESSED, DRAW_HOVER_PRESSED] and _forma != "rollo"


func _draw() -> void:
	var r := Rect2(Vector2.ZERO, size)
	if _forma == "globo":
		var g := r.grow(size.x / 62.0)       # la imagen trae un punto de aire y otro de sombra
		ArteInterfaz.suelta(self, "globo_" + _globo + ("_hundido" if hundido or _abajo() else ""), Rect2(g.position, g.size * 67.0 / 64.0 * 0.985))
		if _globo == "brujula":
			var l := size.x * (0.70 if hundido or _abajo() else 0.78)
			draw_set_transform(size / 2.0, deg_to_rad(aguja))
			ArteInterfaz.suelta(self, "aguja", Rect2(-l / 2.0, -l / 2.0, l, l))
			draw_set_transform(Vector2.ZERO)
		if flecha:
			var de := Rect2(Vector2(size.x - 13.0 if flecha > 0 else 2.0, size.y / 2.0 - 8.6), Vector2(11.0 * flecha, 17.3))      # adentro del hueco; con el ancho negativo, Godot la da vuelta en el mismo lugar
			ArteInterfaz.suelta(self, "flecha", de)
		return
	if _forma == "boton":
		if tallado:
			ArteInterfaz.suelta(self, "boton_" + tallado + ("_hundido" if _abajo() else ""), r.grow(3.0))
		return
	var q: Array = PIEZAS[_forma]
	var cual := _forma
	if _forma == "rollo":
		cual = "rollo_elegido" if button_pressed else "rollo_encima" if is_hovered() and not disabled else "rollo"
	elif _abajo():
		cual += "_hundido"
	ArteInterfaz.estirar(self, cual, r, q[0], q[1], size.y / q[2])
