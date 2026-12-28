# De qué etnia es alguien, con palabras: «Normando · Soldado». Van separadas para no tener que concordar. El 2D la muestra con el retrato, también la de alguien ajeno
# o la de un espía con otro color; lo que no dice de un ajeno es el oficio, y eso ya lo calla el puente.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name GenteInterfaz
extends RefCounted

const PUNTO := " · "
const JUNTO := "\u00a0"        # no se parte: el nombre y cuántos


# «Normando 5 · Maya 3», debajo de una lista de retratos. Siempre un renglón, aunque no haya nadie: la gente entra y sale sola, y no puede correr los botones de más
# abajo. Si son tantas que no entran, enteras en la ayuda
class Cuantas extends Label:
	const MENOR := 11

	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_PASS
		clip_text = true
		text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		custom_minimum_size.y = 20
		add_theme_color_override("font_color", TemaInterfaz.TINTA_SUAVE)
		add_theme_font_size_override("font_size", TemaInterfaz.CHICA)
		resized.connect(_achicar)

	func decir(que: String) -> void:
		text = que
		tooltip_text = que
		_achicar()

	func ancho() -> float:
		return get_theme_default_font().get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, get_theme_font_size("font_size")).x

	func _achicar() -> void:
		var tamano := TemaInterfaz.CHICA
		while tamano > MENOR and size.x > 0.0 and get_theme_default_font().get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, tamano).x > size.x:
			tamano -= 1
		if get_theme_font_size("font_size") != tamano:
			add_theme_font_size_override("font_size", tamano)

	func _make_custom_tooltip(que: String) -> Object:
		return TemaInterfaz.ayuda(que)


## De una persona sola. La de un pueblo o de varias es sim.nombre("z"): en alemán, «Grieche» y «Griechen».
static func una(i: Interfaz3D, raza: int) -> String:
	return i.sim.texto("persona%d" % raza)


static func con_etnia(i: Interfaz3D, raza: int, que: String) -> String:
	return que if not raza else una(i, raza) + (PUNTO + que if que else "")


## La de cualquier unidad a la vista. Un dios lleva la de su pueblo, y no es de ahí.
static func de_unidad(i: Interfaz3D, f: int) -> String:
	return con_etnia(i, etnia(i, f), i.sim.nombre("k", i.indice.unidades[f + Simulacion.UNIDAD_RECNO]))


static func etnia(i: Interfaz3D, f: int) -> int:
	return i.indice.unidades[f + Simulacion.UNIDAD_RAZA] if char(i.indice.unidades[f + Simulacion.UNIDAD_CLASE]) == "H" else 0


## La de quien está adentro de algo, por lo que dicen las listas. Un arma no tiene.
static func adentro(i: Interfaz3D, tipo: int, raza: int, rango: int, oficio: int) -> String:
	return i.sim.nombre("t", tipo) if not raza else con_etnia(i, raza, i.sim.texto("rey") if rango == 2 else i.sim.texto("general") if rango == 1 else i.sim.nombre("o", oficio))


## Por su retrato, que es lo único que trae un reporte: cada pueblo tiene su guerrero, y en el juego se llama como el pueblo.
static func del_retrato(i: Interfaz3D, tipo: int, rango: int) -> String:
	var se_llama := i.sim.nombre("t", tipo)
	for raza in range(1, 11):
		if i.sim.nombre("z", raza) == se_llama:
			return con_etnia(i, raza, i.sim.texto("rey") if rango == 2 else i.sim.texto("general") if rango == 1 else "")
	return se_llama


## El renglón de uno que espera en una posada.
static func contratable(i: Interfaz3D, raza: int, oficio: int, nivel: int, combate: int) -> String:
	return con_etnia(i, raza, "%s %d" % [i.sim.nombre("h", oficio), nivel] if oficio else "") + "\n%s %d" % [i.sim.texto("combate"), combate]


## El número al lado de un retrato: con tres cifras, más chico, que si no se sale del botón.
static func numero(n: int) -> Dictionary:
	return {"texto": str(n), "letra": TemaInterfaz.CHICA if n > 99 else TemaInterfaz.NORMAL}


## Cuántos hay de cada una, primero la de más gente.
static func cuantos(i: Interfaz3D, razas: Array) -> String:
	var hay := {}
	for r: int in razas:
		if r:
			hay[r] = hay.get(r, 0) + 1
	var orden := hay.keys()
	orden.sort_custom(func(a: int, b: int) -> bool: return hay[a] > hay[b] or (hay[a] == hay[b] and a < b))
	return PUNTO.join(orden.map(func(r: int) -> String: return i.sim.nombre("z", r) + JUNTO + str(hay[r])))


static func renglon(p: PiezasInterfaz, i: Interfaz3D, nombre: String, razas: Array) -> void:
	(p.pieza(nombre, func() -> Control: return Cuantas.new()) as Cuantas).decir(cuantos(i, razas))
