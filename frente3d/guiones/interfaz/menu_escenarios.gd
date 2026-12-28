# Los escenarios del 2D, en su orden: cada uno con su dificultad y sus puntos extra, de qué se trata, y si ya se lo jugó (la raya) o se lo ganó (la tilde).
# Se juega con el nombre de «Partida nueva», que también se puede cambiar acá. GPL-3.0-or-later. Parte de 7k-moderno.
class_name MenuEscenarios
extends MenuParaElegir

enum { CUAL, NOMBRE, DIFICULTAD, PUNTOS, COMO_LE_FUE }        # las columnas de Simulacion.escenarios()


func _leer() -> Array[PackedStringArray]:
	var r: Array[PackedStringArray] = []
	for l in _menu.i.sim.escenarios().split("\n", false):
		r.append(l.split("\t"))
	return r


func _del_renglon(f: PackedStringArray) -> Dictionary:
	var valor := func(que: String, n: String) -> String: return _menu._t("rotulo_y_valor") % [_menu._t(que), n]
	return {"ancho": 385.0, "marca": int(f[COMO_LE_FUE]), "lugar_marca": Rect2(686, 14, 16, 16), "columnas": [
			[valor.call("dificultad", f[DIFICULTAD]), Rect2(402, 0, 132, RENGLON), "renglon"], [valor.call("puntos_extra", f[PUNTOS]), Rect2(542, 0, 136, RENGLON), "renglon"]]}


func _lugares() -> Dictionary:
	return {"texto": Rect2(43, 194, 727, 104), "lista": Rect2(30, 334, 741, 176), "empezar": Vector2(373, 533), "volver": Vector2(545, 533)}


func _de_que_se_trata() -> String:
	return _menu.i.sim.escenarios(fila()[CUAL]).get_slice("\t", 0)


func _de_la_foto() -> String:
	return "S"


func _ademas(h: HojaMenu) -> void:
	var nueva := _menu.nueva
	if nueva.ajustes.is_empty():           # el nombre de la última vez
		nueva.abrir(_menu)
	h.letra("titulo_tu_nombre", Rect2(92, 543, 88, 26), (_menu._t("rotulo_y_valor") % [_menu._t("tu_nombre"), ""]).strip_edges(), "rotulo", {"lado": HORIZONTAL_ALIGNMENT_RIGHT})
	nueva._campo(h, "tu_nombre", Rect2(186, 543, 176, 26), nueva.jugador, _menu._t("sin_nombre"), func(que: String) -> void: nueva.jugador = que)


func empezar() -> void:
	_menu.nueva._anotar()
	super()


func _opciones() -> Dictionary:
	return {"escenario": fila()[CUAL], "jugador": _menu.nueva.jugador.strip_edges()}
