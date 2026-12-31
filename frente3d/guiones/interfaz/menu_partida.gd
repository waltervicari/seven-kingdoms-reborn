# El menú en medio de una partida: el tablero del 2D (OINGMENU.cpp), con su logo, sus ocho botones, el que lleva la partida a los gráficos originales y el número de mapa. A lo demás (partida
# nueva, escenarios, enciclopedia, salón, ver jugar) se llega como en el 2D, por «Salir al menú principal». GPL-3.0-or-later. Parte de 7k-moderno.
class_name MenuPartida
extends RefCounted

const TABLERO := Rect2(230, 100, 340, 432)


static func armar(menu: MenuInterfaz) -> void:
	var h := menu.piedra
	var i := menu.i
	h.losa("tablero", TABLERO, {"radios": Vector2(1.5, 1.5), "canto": 3.6, "alto": 1.2, "filete": 1.2, "hilo": 5.6, "sombra": 6.0, "tono": Color(0.95, 0.925, 0.88)})
	const LOGO := Rect2(310, 109, 180, 70.3)      # el de la portada, con su chapa en la misma punta: que no llegue al primer botón
	const DE_LA_PORTADA := Rect2(168, 0, 466, 182)
	const TALLA := 180.0 / 466.0
	h.imagen("logo", LOGO, "logo")
	h.imagen("apellido", Rect2(LOGO.position + (MenuPortada.CHAPA.position - DE_LA_PORTADA.position) * TALLA, MenuPortada.CHAPA.size * TALLA), "reborn")
	var ctrl := menu._t("tecla_ctrl") + "+" if i.teclado.modo == "moderno" else ""
	var manda: bool = i.indice.jugador > 0
	var filas := [["opciones", "opciones", "O", menu.abrir.bind("opciones")], ["guardar", "guardar", ctrl + "S", menu.abrir.bind("guardar")], ["cargar", "cargar", "L", menu.abrir.bind("cargar")],
			["lecciones", "lecciones", "", menu.abrir.bind("lecciones")], ["clasica", "vista_clasica", "", i.p.clasica.ir], ["retirarse", "retirarse", "", _retirarse.bind(menu)], ["al_menu_principal", "al_menu_principal", "", _al_menu.bind(menu)],
			["salir", "salir_del_juego", "", _salir.bind(menu)], ["continuar", "continuar", "", menu.cerrar]]
	var alto := 191.0
	if not VistaClasica.hay():
		filas = filas.filter(func(f: Array) -> bool: return f[0] != "clasica")
		alto += 17.0
	if i.p.en_red:             # es de todos: ni se guarda ni se cambia por otra
		filas = filas.filter(func(f: Array) -> bool: return not f[0] in ["guardar", "cargar", "lecciones", "clasica"])
		alto = 259.0
	for k in filas.size():
		var f: Array = filas[k]
		h.boton(f[0], Rect2(306, alto + k * 34, 188, 33), {"texto": menu._t(f[1]) + (" (%s)" % f[2] if f[2] else ""), "tocar": f[3], "estilo": "solapa", "grupo": "tablero", "apagado": f[0] == "retirarse" and not manda})
	var e: Dictionary = i.sim.estado()
	h.letra("mapa", Rect2(240, 499, 320, 24), "%s: %d %s" % [menu._t("numero_de_mapa"), e.semilla, menu._t("tierra%d" % e.tierra)], "rotulo")      # para poder repetirlo: con otro tamaño, el mismo número es otro mapa


## Las letras que dicen los botones, como menu_hot_key del 2D: O, L y, según el modo del teclado, S o Ctrl+S. Devuelve si era una.
static func atajo(menu: MenuInterfaz, e: InputEventKey) -> bool:
	if e.alt_pressed or e.meta_pressed or e.shift_pressed:
		return false
	var moderno := menu.i.teclado.modo == "moderno"
	for que: String in ["opciones"] if menu.i.p.en_red else ["opciones", "cargar", "guardar"]:
		var tecla: Key = TecladoInterfaz.TECLAS[que] if que != "guardar" else TecladoInterfaz.DE_LA_CAMARA[que]
		if e.keycode == tecla and e.ctrl_pressed == (moderno and que == "guardar"):
			menu.abrir(que)
			return true
	return false


static func _retirarse(menu: MenuInterfaz) -> void:
	menu.preguntar(menu._t("pregunta_retirarse"), func() -> void:
		menu.cerrar()
		menu.i.dar(Simulacion.ORDEN_RETIRARSE, PackedInt32Array()), menu.abrir)


# Quien sólo mira no pierde nada: como en el 2D, no se le pregunta
static func _al_menu(menu: MenuInterfaz) -> void:
	if menu.i.indice.jugador:
		menu.preguntar(menu._t("pregunta_al_menu"), menu.i.p.dejar, menu.abrir)
	else:
		menu.i.p.dejar()


static func _salir(menu: MenuInterfaz) -> void:
	menu.preguntar(menu._t("pregunta_salir"), func() -> void: Entidades3D.salir(menu.get_tree()), menu.abrir)
