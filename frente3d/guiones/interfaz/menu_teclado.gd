# La hoja del menú con el teclado: los dos modos, y todas las teclas del elegido. Qué hace cada una lo dice TecladoInterfaz.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name MenuTeclado

const LETRA_ALTO := 15.0        # de un renglón, en puntos
const TABLERO := Rect2(36, 88, 728, 444)


static func armar(menu: MenuInterfaz) -> void:
	var t := menu.i.teclado
	var h := menu.piedra
	h.pared("hoja")
	h.marco()
	h.letra("titulo", Rect2(200, 11, 400, 34), menu._t("teclado"), "titulo")
	MenuOpciones.modos(menu, h, Vector2(267, 50))
	h.losa("tablero", TABLERO, MenuOpciones.LOSA)

	var de := func(accion: String) -> String:
		if TecladoInterfaz.DE_LA_CAMARA.has(accion):
			return ("%s+" % menu._t("tecla_ctrl") if t.modo == "moderno" else "") + OS.get_keycode_string(TecladoInterfaz.DE_LA_CAMARA[accion])
		return OS.get_keycode_string(TecladoInterfaz.TECLAS[accion])
	var giran: Array = TecladoInterfaz.GIRAN[t.modo]
	var ctrl := menu._t("tecla_ctrl")
	var mayus := menu._t("tecla_mayus")
	_columna(menu, h, 44.0, [
		["camara", [
			["mover", ("W A S D, " if t.modo == "moderno" else "") + menu._t("tecla_flechas")],
			["girar", "%s, %s, %s+%s" % [OS.get_keycode_string(giran[0]), OS.get_keycode_string(giran[1]), mayus, menu._t("tecla_rueda")]],
			["inclinar", "%s+%s" % [ctrl, menu._t("tecla_rueda")]],
			["angulo_de_siempre", menu._t("tecla_inicio")],
			["acercar", menu._t("tecla_rueda")],
			["cambiar_luz", OS.get_keycode_string(TecladoInterfaz.LUZ)],
			["soltar_mouse", ctrl + "+G"]]],
		["mouse", [
			["toda_la_tropa", menu._t("tecla_doble_clic")],
			["sumar_uno", "%s+%s" % [mayus, menu._t("tecla_clic")]],
			["marchar", menu._t("tecla_doble_clic_derecho")],
			["punto_de_paso", "%s+%s" % [mayus, menu._t("tecla_clic_derecho")]],
			["detonar", "%s+%s" % [mayus, menu._t("tecla_clic_derecho")]]]],
		["ir_a", [
			["rey", de.call("rey")], ["general", de.call("general")], ["espia", de.call("espia")], ["barco", de.call("barco")], ["fuerte", de.call("fuerte")], ["recurso", de.call("yacimiento")],
			["parecido", "Tab, %s+Tab" % mayus],
			["parecido_de_todos", "%s, %s" % [menu._t("tecla_avpag"), menu._t("tecla_repag")]]]],
		["grupos", [
			["armar_grupo", ctrl + "+1–9"],
			["llamar_grupo", "Alt+1–9"]]]])
	_columna(menu, h, 404.0, [
		["ordenes", [
			["para_construir", de.call("construir")], ["para_salir", de.call("salir")], ["para_asentar", de.call("asentar")],
			["para_dejar", menu._t("tecla_supr")],
			["para_elegir", "%s, %s, %s" % [menu._t("tecla_avpag"), menu._t("tecla_repag"), menu._t("tecla_intro")]],
			["para_la_cola", "+ / =, −, %s" % menu._t("tecla_clic")]]],
		["juego", [
			["guardar", de.call("guardar")], ["cargar", de.call("cargar")], ["opciones", de.call("opciones")], ["responder", de.call("mensaje")], ["borrar_noticias", de.call("borrar_noticias")],
			["noticias", "F9"], ["informes", "F1–F8"], ["menu", "F10, Esc"], ["pantalla_completa", "F11"], ["rendimiento", ctrl + "+F"], ["velocidad", "1–9"], ["pausa", "0, " + menu._t("tecla_espacio")]]],
		["minimapa", [
			[Minimapa3D.MODOS[0], de.call("mapa0")], [Minimapa3D.MODOS[1], de.call("mapa1")], [Minimapa3D.MODOS[2], de.call("mapa2")]]]])
	h.boton("volver", Rect2(317, 536, 165, 46), {"forma": "placa", "texto": menu._t("cerrar_opciones"), "tocar": menu.atras})


# Lo que no entra en un renglón va en dos, mientras la losa tenga lugar: primero lo más largo
static func _columna(menu: MenuInterfaz, h: HojaMenu, x: float, partes: Array) -> void:
	const ANCHO := 352.0
	var e: Dictionary = LetraMenu.ESTILOS.tecla
	var mide := func(que: String) -> float: return ArteMenus.letra(e.angosta, e.negra, 0).get_string_size(que, HORIZONTAL_ALIGNMENT_LEFT, -1, int(e.tam * 10.0)).x / 10.0
	var sobra := TABLERO.size.y - 6.0 - partes.size() * 23.0
	var largas := []               # [por cuánto se pasa, clave]
	for parte: Array in partes:
		for r: Array in parte[1]:
			sobra -= LETRA_ALTO
			var pasa: float = mide.call(menu._t(r[0])) + clampf(mide.call(r[1]) + 6.0, 20.0, 160.0) - (ANCHO - 16.0)
			if pasa > 0.0:
				largas.append([pasa, "%s_%s" % [parte[0], r[0]]])
	largas.sort()
	largas.reverse()
	var dobles := largas.slice(0, maxi(floori(sobra / LETRA_ALTO), 0)).map(func(l: Array) -> String: return l[1])
	var y := TABLERO.position.y + 4.0
	for parte: Array in partes:
		h.letra("de_" + str(parte[0]), Rect2(x, y, ANCHO, 20), menu._t(parte[0]), "parte", {"lado": HORIZONTAL_ALIGNMENT_LEFT, "grupo": "partes"})
		y += 20.0
		for r: Array in parte[1]:
			var clave := "%s_%s" % [parte[0], r[0]]
			var teclas := clampf(mide.call(r[1]) + 6.0, 20.0, 160.0)
			var son := 2 if clave in dobles else 1
			h.letra(clave, Rect2(x + 8, y, ANCHO - 14 - teclas, son * LETRA_ALTO + 2.0), menu._t(r[0]), "tecla", {"lado": HORIZONTAL_ALIGNMENT_LEFT, "renglones": son})
			h.letra(clave + "_va", Rect2(x + ANCHO - teclas, y, teclas, LETRA_ALTO + 2.0), r[1], "tecla", {"lado": HORIZONTAL_ALIGNMENT_RIGHT})
			y += son * LETRA_ALTO
		y += 3.0
