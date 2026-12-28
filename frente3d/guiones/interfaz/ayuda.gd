# Dónde sale el recuadro de ayuda. Godot lo pone al lado del mouse, y tapa el botón que explica y los que lo siguen: acá va al costado del panel, a la
# altura del botón, y si ahí no entra, abajo o arriba de su renglón. GPL-3.0-or-later. Parte de 7k-moderno.
class_name AyudaInterfaz
extends RefCounted

const AIRE := 6.0


## Desde ahora, todos. El menú tapa lo demás: si se abre con una tecla, sin mover el mouse, la ayuda de lo que quedó atrás se va.
static func acomodar(arbol: SceneTree, menu: Control) -> void:
	arbol.node_added.connect(func(n: Node) -> void:
		if n is PopupPanel and n.theme_type_variation == &"TooltipPanel":
			n.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_LINEAR_WITH_MIPMAPS      # es otra ventana: no hereda TemaInterfaz.de_piedra()
			n.canvas_item_default_texture_repeat = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_REPEAT_ENABLED
			var poner := _acomodar.bind(n, menu)
			poner.call_deferred()            # Godot recién ahora le va a dar su medida
			n.size_changed.connect(poner)    # y otra, más alta, cuando el texto se parte en renglones
			menu.visibility_changed.connect(n.hide))


static func _acomodar(cartel: PopupPanel, menu: Control) -> void:
	if not is_instance_valid(cartel) or not cartel.is_embedded() or not cartel.get_parent() is Control:
		return
	var de := cartel.get_parent() as Control
	if menu.visible and not menu.is_ancestor_of(de):
		cartel.hide()
		return
	var cuanta: int = PreferenciasInterfaz.de("ayuda")
	if cuanta == 0:
		cartel.hide()
		return
	if cuanta == 1:
		_abreviar(cartel, de)
	cartel.position = Vector2i(lugar(de.get_global_rect(), panel_de(de), cartel.size, de.get_viewport_rect()).round())


# «Breve»: sólo el título, y por qué no se puede, si el botón está apagado
static func _abreviar(cartel: PopupPanel, de: Control) -> void:
	for l: Node in cartel.get_children():
		if l is Label:
			var dice: String = l.text.get_slice("\n", 0)
			var motivo: String = de.motivo if de is BotonInterfaz else ""
			if motivo and motivo != dice:
				dice += "\n" + motivo
			if dice != l.text:
				l.text = dice
				var medida := TemaInterfaz.ayuda(dice)
				l.custom_minimum_size.x = medida.custom_minimum_size.x
				medida.free()
				cartel.reset_size()


## El panel donde está, o él mismo si está suelto.
static func panel_de(c: Control) -> Rect2:
	var n := c.get_parent()
	while n is Control:
		if n is PanelContainer:
			return n.get_global_rect()
		n = n.get_parent()
	return c.get_global_rect()


static func lugar(boton: Rect2, panel: Rect2, mide: Vector2, pantalla: Rect2) -> Vector2:
	var adentro := pantalla.grow(-1.0)
	var y := clampf(boton.position.y, adentro.position.y, maxf(adentro.end.y - mide.y, adentro.position.y))
	var izquierda := panel.position.x - AIRE - mide.x
	var derecha := panel.end.x + AIRE
	var a_los_costados := [[boton.position.x - izquierda - mide.x, izquierda], [derecha - boton.end.x, derecha]]
	a_los_costados.sort()                  # el que queda más cerca del botón
	for lado: Array in a_los_costados:
		if lado[0] <= TemaInterfaz.COLUMNA and lado[1] >= adentro.position.x and lado[1] + mide.x <= adentro.end.x:
			return Vector2(lado[1], y)
	if panel.position.y <= 0.0 and panel.size.x >= pantalla.size.x:      # la barra de arriba: debajo de toda, para no tapar el otro renglón
		boton.end.y = panel.end.y
	var x := clampf(boton.position.x, adentro.position.x, maxf(adentro.end.x - mide.x, adentro.position.x))
	return Vector2(x, boton.end.y + AIRE if boton.end.y + AIRE + mide.y <= adentro.end.y else boton.position.y - AIRE - mide.y)
