# El menú principal y «Un jugador», como los del 2D (OGAMMAIN.cpp): el logo, las espadas en la pared de roca y la versión abajo a la derecha. Salen cuando no hay
# una partida en curso; en medio de una, el menú es el de siempre. Las opciones son una espada más, y adentro están el idioma y el juego original en 2D. En placas, abajo a la izquierda, la intro y lo que sale a veces: el resultado de la última partida, y «Mirar a la computadora» en «Un jugador». GPL-3.0-or-later. Parte de 7k-moderno.
class_name MenuPortada
extends RefCounted

const APELLIDO := "Reborn"        # así se llama esta versión . Es un nombre: igual en todos los idiomas
const VENTANA := "7K Reborn"      # en la barra de la ventana. El mismo que config/name
const TITULO := "Seven Kingdoms: Ancient Adversaries " + APELLIDO


# clave, qué dice, la espada, lo que se toca (OptionInfo) y la altura de su eje
const PRINCIPAL := [
	["un_jugador", "un_jugador", 1, Rect2(264, 206, 276, 46), 229.0], ["multijugador", "multijugador", 2, Rect2(264, 254, 276, 46), 277.0],
	["enciclopedia", "enciclopedia", 3, Rect2(264, 302, 276, 46), 325.0], ["salon", "salon", 4, Rect2(264, 350, 276, 46), 373.0],
	["opciones", "opciones", 1, Rect2(264, 398, 276, 46), 421.0], ["creditos", "creditos", 5, Rect2(264, 446, 276, 46), 469.0],
	["salir", "salir", 6, Rect2(298, 494, 214, 40), 514.0]]      # Opciones, que en el 2D no estaba acá, usa la espada de la primera
const UN_JUGADOR := [
	["lecciones", "lecciones", 1, Rect2(263, 204, 277, 52), 230.5], ["nueva", "nueva", 2, Rect2(263, 261, 277, 45), 284.5],
	["cargar", "cargar", 3, Rect2(263, 314, 277, 55), 341.0], ["escenarios", "escenarios", 4, Rect2(263, 376, 277, 41), 397.0],
	["volver", "cancelar", 6, Rect2(298, 432, 214, 42), 453.0]]
const CHAPA := Rect2(530, 104, 186, 110)      # «REBORN», clavada en la punta del logo: arte/menus/reborn.py
const PLACA := Rect2(10, 557, 155, 39)
const ENTRE_PLACAS := 44.0


static func armar(menu: MenuInterfaz) -> void:
	var h := menu.piedra
	h.pared("fondo", 195.0)
	h.imagen("logo", Rect2(168, 0, 466, 182), "logo")
	h.imagen("apellido", CHAPA, "reborn")
	match menu.hoja:
		"portada": _principal(menu, h)
		"un_jugador": _un_jugador(menu, h)
		"idioma": _idiomas(menu, h)
	h.letra("derechos", Rect2(170, 534, 460, 30), menu._t("derechos"), "derechos")
	_firma(h)


static func _principal(menu: MenuInterfaz, h: HojaMenu) -> void:
	var hace := {"salir": func() -> void: Entidades3D.salir(menu.get_tree()), "multijugador": func() -> void:
		if menu.i.p.hay_partida:      # la que terminó: la red no abre con otra en marcha
			menu.i.p.dejar()
		menu.abrir("multijugador")}
	for e: Array in PRINCIPAL:
		h.espada(e[0], e[2], e[3], e[4], {"texto": menu._t(e[1]), "tocar": hace.get(e[0], menu.abrir.bind(e[0])), "grupo": "espadas",
				"motivo": menu._t("sin_multijugador") if e[0] == "multijugador" and not menu.i.sim.red_hay() else ""})
	version(menu, h, Rect2(652, 547, 140, 49), HojaMenu.ABAJO_DERECHA, HORIZONTAL_ALIGNMENT_RIGHT)
	var van := 0
	if IntroInterfaz.hay():
		_placa(h, van, "ver_intro", menu._t("ver_intro"), IntroInterfaz.poner.bind(menu.i.p))
		van += 1
	if menu.i.sim.reporte(Simulacion.REPORTE_FINAL, 0, 0):      # terminó una, y se volvió al menú: que se pueda ver de nuevo
		_placa(h, van, "resultado", menu._t("clasificacion"), menu.abrir.bind("final"))
		van += 1
	_actualizacion(menu, h, van)


# Arriba de las otras placas: que hay una versión nueva, cuánto se bajó, y que ya se puede reiniciar
static func _actualizacion(menu: MenuInterfaz, h: HojaMenu, cual: int) -> void:
	var a := menu.i.actualizador
	if not a or a.estado == Actualizador.NADA:
		return
	var dice := func(que: String) -> String: return Actualizador.dice(menu.i.idioma, que)
	var texto: String
	match a.estado:
		Actualizador.BAJANDO: texto = dice.call("bajando") % a.parte
		Actualizador.ARMANDO: texto = dice.call("armando")
		Actualizador.LISTA: texto = dice.call("lista")
		_: texto = dice.call("hay") % a.nueva.version
	_placa(h, cual, "actualizacion", texto, tocar_actualizacion.bind(menu))


static func tocar_actualizacion(menu: MenuInterfaz) -> void:
	var a := menu.i.actualizador
	var dice := func(que: String) -> String: return Actualizador.dice(menu.i.idioma, que)
	var pagina := func() -> void:
		OS.shell_open(Actualizador.PAGINA + "/releases/latest")
		menu.abrir("portada")
	match a.estado:
		Actualizador.HAY:
			var s := a.salto()
			var notas := a.notas(menu.i.idioma)
			if s:
				menu.preguntar(dice.call("pregunta") % [a.nueva.version, notas, Actualizador.en_megas(int(s.mide))], func() -> void:
					menu.abrir("portada")
					a.bajar(), menu.abrir.bind("portada"))
			else:
				menu.preguntar(dice.call("entera") % [a.nueva.version, notas], pagina, menu.abrir.bind("portada"))
		Actualizador.LISTA:
			menu.preguntar(dice.call("reiniciar") % a.nueva.version, func() -> void:
				menu.abrir("portada")
				a.reiniciar()
				if a.espera:
					menu.preguntar(dice.call("quieto"), pagina, menu.abrir.bind("portada")), menu.abrir.bind("portada"))
		Actualizador.FALLO:
			menu.preguntar(dice.call("fallo"), pagina, menu.abrir.bind("portada"))


static func _un_jugador(menu: MenuInterfaz, h: HojaMenu) -> void:
	for e: Array in UN_JUGADOR:
		h.espada(e[0], e[2], e[3], e[4], {"texto": menu._t(e[1]), "tocar": menu.atras if e[0] == "volver" else menu.abrir.bind(e[0]), "grupo": "espadas"})
	_placa(h, 0, "demo", menu._t("demo"), menu.ver_jugar)


## La versión nuestra, y abajo en qué juego se basa. El número está en un solo lugar: config/version, en project.godot. La del juego original no se toca: de ella
## depende qué partidas guardadas se pueden abrir.
static func version(menu: MenuInterfaz, h: HojaMenu, lugar: Rect2, ancla := HojaMenu.MEDIO, lado := HORIZONTAL_ALIGNMENT_CENTER) -> void:
	h.letra("version", Rect2(lugar.position, Vector2(lugar.size.x, 20)), menu._t("version:" + str(ProjectSettings.get_setting("application/config/version"))), "version_nuestra", {"lado": lado}, ancla)
	h.letra("basado_en", Rect2(lugar.position + Vector2(0, 20), lugar.size - Vector2(0, 20)), menu._t("basado_en"), "basado", {"lado": lado, "renglones": 2}, ancla)


# El nombre entero y «Walter Vicari», en un renglón abajo de los derechos del original, con el nombre más grande. Son dos letras: se acomodan juntas, al medio
static func _firma(h: HojaMenu) -> void:
	const LUGAR := Rect2(172, 567, 456, 30)
	const CHICA := 0.80          # lo que mide la letra de adelante, por cada una del nombre
	var que := h.letra("nombre_entero", LUGAR, TITULO + "  ·", "derechos", {"lado": HORIZONTAL_ALIGNMENT_LEFT})
	var quien := h.letra("modernizador", LUGAR, MenuCreditos.MODERNIZADOR, "firma", {"lado": HORIZONTAL_ALIGNMENT_LEFT})
	h._hay["modernizador"].mide = func(u: float) -> void:
		var r := h.donde(LUGAR)
		var ancho := func(l: LetraMenu, t: int) -> float: return ceilf(l.get_theme_font("font").get_string_size(l.text, HORIZONTAL_ALIGNMENT_LEFT, -1, t).x) + 2.0
		var t := roundi(LetraMenu.ESTILOS.firma.tam * 0.92 * u)
		var aire := roundf(7.0 * u)
		while t > LetraMenu.MINIMA and ancho.call(que, roundi(t * CHICA)) + aire + ancho.call(quien, t) > r.size.x:
			t -= 1
		var uno: float = ancho.call(que, roundi(t * CHICA))
		var otro: float = ancho.call(quien, t)
		que.usar(roundi(t * CHICA))
		quien.usar(t)
		que.size.x = uno
		que.position = Vector2(roundf(r.get_center().x - (uno + aire + otro) / 2.0), r.position.y + roundf(t * (1.0 - CHICA) * 0.34))      # apoyadas en el mismo renglón
		quien.size.x = otro
		quien.position.x = que.position.x + uno + aire


static func _placa(h: HojaMenu, cual: int, clave: String, dice: String, tocar: Callable, mas := {}) -> void:
	h.boton(clave, Rect2(PLACA.position - Vector2(0, cual * ENTRE_PLACAS), PLACA.size), {"forma": "oscura", "texto": dice, "tocar": tocar, "renglones": 2}.merged(mas), HojaMenu.ABAJO_IZQUIERDA)


# LanguageMenu.cpp: la lista tapa las espadas, y se cierra con Esc, con el otro botón del mouse o tocando afuera
static func _idiomas(menu: MenuInterfaz, h: HojaMenu) -> void:
	lista_de_idiomas(menu, h)
	version(menu, h, Rect2(652, 547, 140, 49), HojaMenu.ABAJO_DERECHA, HORIZONTAL_ALIGNMENT_RIGHT)


static func lista_de_idiomas(menu: MenuInterfaz, h: HojaMenu) -> void:
	const LISTA := Rect2(291.5, 188, 217, 336)
	h.losa("lista", LISTA, {"radios": Vector2(1.5, 1.5), "canto": 3.0, "alto": 1.0, "filete": 1.2, "hilo": 4.6, "sombra": 5.0, "tono": Color(0.93, 0.90, 0.85)})
	h.letra("que_lista", Rect2(315, 198, 170, 32), menu._t("idioma"), "encabezado")
	var y := LISTA.position.y + 48.0
	var paso := (LISTA.size.y - 64.0) / MenuInterfaz.IDIOMAS.size()      # entran todos: abajo de la lista está el renglón de los derechos
	for codigo: String in MenuInterfaz.IDIOMAS:
		h.boton("idioma_" + codigo, Rect2(315, y, 170, paso - 1.0), {"texto": MenuInterfaz.IDIOMAS[codigo], "prendido": codigo == menu.i.idioma, "estilo": "solapa", "tocar": func() -> void:
			menu.i.poner_idioma(codigo, true)
			menu.atras()})
		y += paso
