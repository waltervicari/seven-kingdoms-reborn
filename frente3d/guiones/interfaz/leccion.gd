# El texto de la lección que se está jugando, por páginas, arriba y al medio; con el botón del 2D del que habla cada una, y cómo se llama acá. Las páginas se
# pasan con sus flechas o, como en el 2D, con «<» y «>» o la coma y el punto. En cuál va es de la partida: se guarda con ella. Con un reporte abierto no se ve.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name LeccionInterfaz
extends PanelContainer

const LETRA := TemaInterfaz.NORMAL + 1
const DEL_BOTON := Vector2(62, 52)     # la de los del panel, con su figura sola
const DE_COSTADO := 460.0              # las propuestas de otros reinos, a la izquierda, llegan hasta acá

var i: Interfaz3D
var cual := 0                  # desde 1, o 0 si no hay
var pagina := 0
var _piezas: PiezasInterfaz


func _init() -> void:
	visible = false
	add_theme_stylebox_override("panel", TemaInterfaz.pared(14.0))
	TemaInterfaz.de_piedra(self)
	var v := LosasInterfaz.new()
	v.add_theme_constant_override("separation", 8)
	add_child(v)
	_piezas = PiezasInterfaz.new(v)


## Otra partida: si es una lección, o una guardada en medio de una, la página en la que está.
func empezar() -> void:
	var l := i.sim.leccion()
	cual = l.x
	pagina = l.y
	armar()


func paginas() -> PackedStringArray:
	return i.sim.paginas(_codigo()).split("\n", false)


func _codigo() -> String:
	return i.sim.lecciones().split("\n")[cual - 1].get_slice("\t", 0)


func pasar(a: int) -> void:
	i.sim.pasar_pagina(a)          # si no hay tal página, queda donde estaba
	pagina = i.sim.leccion().y
	armar()


## La partida sigue sin ella
func salir() -> void:
	if i.sim.dejar_leccion():
		cual = 0
		armar()


func otra() -> void:
	i.menu.lecciones.elegido = cual + 1        # la hoja lo corrige si era la última
	i.menu.abrir("lecciones")


func armar() -> void:
	if cual == 0:
		visible = false
		return
	var todas := paginas()
	var p := todas[clampi(pagina, 1, todas.size()) - 1].split("\t")
	_piezas.escala = i.escala
	_piezas.empezar()
	var arriba := _piezas.grupo("arriba", 0)
	arriba.texto("titulo", "%d. %s" % [cual, i.sim.lecciones().split("\n")[cual - 1].get_slice("\t", 1)], TemaInterfaz.GRANDE - 2, TemaInterfaz.ORO, true).size_flags_horizontal = SIZE_EXPAND_FILL
	for b: Array in [["otra_leccion", otra], ["dejar_leccion", salir]]:
		_chico(arriba, b[0], {"texto": i.sim.texto(b[0]), "tocar": b[1], "letra": TemaInterfaz.CHICA + 1})
	_flecha(arriba, "al_principio", pagina > 1, pasar.bind(1), "")
	_flecha(arriba, "pagina_anterior", pagina > 1, pasar.bind(pagina - 1), "<")
	var n := arriba.texto("pagina", "%d / %d" % [pagina, todas.size()], TemaInterfaz.NORMAL, TemaInterfaz.LETRA_SUAVE, false, true)
	n.custom_minimum_size.x = 70
	n.size_flags_vertical = SIZE_SHRINK_CENTER
	_flecha(arriba, "pagina_siguiente", pagina < todas.size(), pasar.bind(pagina + 1), ">")
	arriba.terminar()

	var medio := _piezas.grupo("medio", 0, 16)
	var dice := medio.texto("dice", p[2].replace("\v", "\n"), LETRA)
	dice.size_flags_horizontal = SIZE_EXPAND_FILL
	dice.size_flags_vertical = SIZE_SHRINK_BEGIN
	if p[0]:
		var boton := medio.grupo("boton", 1, 2)
		boton.caja.size_flags_horizontal = SIZE_FILL
		boton.caja.custom_minimum_size.x = 130
		var foto := boton.pieza("foto", func() -> Control:
			var c := Panel.new()
			TemaInterfaz.de_piedra(c)
			c.add_theme_stylebox_override("panel", TemaInterfaz.tema().get_stylebox("normal", "Button"))
			c.custom_minimum_size = DEL_BOTON
			c.size_flags_horizontal = SIZE_SHRINK_CENTER
			c.mouse_filter = MOUSE_FILTER_IGNORE
			var t := TextureRect.new()
			t.name = "figura"
			t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
			t.mouse_filter = MOUSE_FILTER_IGNORE
			t.set_anchors_and_offsets_preset(PRESET_FULL_RECT, PRESET_MODE_MINSIZE, 5)
			c.add_child(t)
			return c) as Panel
		(foto.get_node("figura") as TextureRect).texture = FigurasInterfaz.textura(FigurasInterfaz.de_boton(i.sim, p[0]))
		boton.texto("como_se_llama", p[1], TemaInterfaz.CHICA + 1, TemaInterfaz.LETRA_SUAVE, false, true)
		boton.terminar()
	medio.terminar()
	_piezas.terminar()


func _chico(p: PiezasInterfaz, clave: String, datos: Dictionary) -> BotonInterfaz:
	var b := p.boton(clave, datos.merged({"clave": clave, "alto": 32}))
	b.size_flags_horizontal = SIZE_FILL
	b.size_flags_vertical = SIZE_SHRINK_BEGIN
	b.custom_minimum_size.x = 38.0 if not datos.has("texto") else b.ancho_de_lo_que_dice() + 6.0
	return b


# La que no lleva a ningún lado no se ve, como en el 2D, pero deja su lugar: las otras no se corren
func _flecha(p: PiezasInterfaz, clave: String, sirve: bool, tocar: Callable, tecla: String) -> void:
	var b := _chico(p, clave, {"dibujo": IconosInterfaz.de(clave, 18, i.escala), "lado": Vector2(18, 18), "tocar": tocar, "ayuda": tecla})
	b.modulate.a = 1.0 if sirve else 0.0
	b.mouse_filter = MOUSE_FILTER_STOP if sirve else MOUSE_FILTER_IGNORE


## En cada cuadro: entre las propuestas y el minimapa, debajo del aviso de la sucesión si está.
func mirar() -> void:
	visible = cual > 0 and not i.reportes.visible
	if not visible:
		return
	custom_minimum_size.x = get_viewport_rect().size.x - TemaInterfaz.COLUMNA - 2 * TemaInterfaz.MARGEN - DE_COSTADO
	reset_size()
	var corona := i.avisos._corona
	position = Vector2(DE_COSTADO, corona.get_rect().end.y + TemaInterfaz.MARGEN if corona.visible else TemaInterfaz.BARRA_ALTO + TemaInterfaz.MARGEN)


func _unhandled_key_input(evento: InputEvent) -> void:
	var e := evento as InputEventKey
	if not visible or i.menu.visible or not e.pressed or e.ctrl_pressed or e.alt_pressed or e.meta_pressed:
		return
	match String.chr(e.unicode) if e.unicode else "":      # Mayúsculas o una flecha no escriben nada
		"<", ",": pasar(pagina - 1)
		">", ".": pasar(pagina + 1)
