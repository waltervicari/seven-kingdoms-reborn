# Las hojas para aprender: la Enciclopedia, los escenarios y las lecciones. Que se lean enteras en los nueve idiomas y en tres tamaños de ventana, con y sin partida, y que
# con el mouse se llegue a cada cosa, se empiece y se vuelva a donde se estaba. Que digan lo mismo que el 2D, y que la partida que se empieza sea la suya, lo
# mira ./sk probar puente (prueba_aprender). La usa probar_mouse.gd: ./sk probar paneles3d, puente y jugar3d. GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

const NOMBRE := "Íñigo"         # el mismo que en prueba_aprender, de ./sk
const TAMANOS := [Vector2i(1920, 1080), Vector2i(1600, 900), Vector2i(1280, 720)]

var m                          # probar_mouse.gd
var p: Partida3D
var i: Interfaz3D
var sim: Simulacion
var _mal: PackedStringArray = []


func _init(probador: Node) -> void:
	m = probador
	p = m.p
	i = m.i
	sim = m.sim


# Lo que se juntó en _mal, en un solo renglón
func _decir(que: String) -> void:
	m.comprobar(_mal.is_empty(), que + ("" if _mal.is_empty() else ". %d no, como: %s" % [_mal.size(), " | ".join(_mal.slice(0, 8))]))
	_mal.clear()


# La hoja que está abierta entra en la pantalla sin bajar, y los botones se leen
func _entra(que: String) -> void:
	for l: LetraMenu in i.menu.find_children("*", "Label", true, false).filter(func(n: Node) -> bool: return n is LetraMenu and n.text != "" and n.is_visible_in_tree()):
		if l.tamano < TemaInterfaz.CHICA or not l.entera():
			_mal.append("%s, en %s a %s: «%s» a %d" % [que, i.idioma, p.get_window().size, l.text, l.tamano])


## Todas, quieta la partida y sin dibujar el mundo.
func hojas() -> void:
	p.set_process(false)
	p.get_viewport().disable_3d = true
	await enciclopedia()
	await para_elegir("escenarios", i.menu.escenarios)
	await para_elegir("lecciones", i.menu.lecciones)


## En el menú, con el mouse: lo que se puede empezar. Deja la grabación de cada una, que dice cuál es, para compararla con la del 2D.
func jugando() -> void:
	await m.con_tamano()
	await enciclopedia_con_el_mouse()
	await escenario()
	await leccion()
	if DisplayServer.get_name() == "headless":
		await paginas()


func _foto(nombre: String) -> void:
	if m.carpeta:
		await m._guardar(nombre)


func _grabar(nombre: String) -> void:
	var f := FileAccess.open(m.carpeta.path_join(nombre + ".ordenes"), FileAccess.WRITE)
	f.store_string(sim.grabacion())
	f.close()


# ---------- las listas para elegir

func para_elegir(hoja: String, lista: MenuParaElegir) -> void:
	var antes := i.idioma
	var miradas := 0
	for tamano: Vector2i in TAMANOS:
		p.get_window().size = tamano
		for codigo: String in MenuInterfaz.IDIOMAS:
			i.poner_idioma(codigo, false)
			i.menu.abrir(hoja)
			var boton := Rect2()
			for cual in range(1, lista._filas.size() + 1 if tamano == TAMANOS[0] else 2):
				lista.elegir(cual)
				await m._cuadros(2)
				miradas += 1
				var que := "%s, %s" % [hoja, lista.fila()[1]]
				_entra(que)
				if lista._foto == null or lista._de_que_se_trata() == "":
					_mal.append("%s, en %s: sin foto o sin texto" % [que, codigo])
				var esta: Rect2 = m.buscar("empezar").get_global_rect()
				if boton.has_area() and esta != boton:
					_mal.append("%s, en %s: «%s» se corrió de %s a %s" % [que, codigo, sim.texto("empezar"), boton, esta])
				boton = esta
			lista.elegir(1)
	i.menu.cerrar()
	i.poner_idioma(antes, false)
	_decir("la hoja de %s se lee entera en los nueve idiomas, con la ventana de 1080, 900 y 720, y sus botones no se corren: %d" % [hoja, miradas])


## El 14, que está más abajo de lo que se ve: Arqueros desesperados. Se escribe un nombre, se deja la partida que había, y queda anotado como jugado.
func escenario() -> void:
	const CUAL := 14
	var e := i.menu.escenarios
	await m.apretar("menu", "abrir el menú")
	await m.apretar("escenarios", "los escenarios")
	await m.apretar("fila%d" % CUAL, "uno de más abajo")
	m.comprobar(e.elegido == CUAL and e._de_que_se_trata() in m._textos(i.menu) and e.fila()[MenuEscenarios.COMO_LE_FUE] == "0", "un clic elige «%s», y dice de qué se trata" % e.fila()[1])
	var otra := m.buscar("fila%d" % (CUAL + 2)) as RenglonMenu
	await m._traer(otra)
	await m.mover(otra.get_global_rect().get_center())
	var esta := m.buscar("fila%d" % CUAL) as RenglonMenu
	m.comprobar(otra.is_hovered() and otra._claro > 0.0 and otra._hundido == 0.0 and esta._hundido == 1.0, "la que está debajo del mouse no parece la elegida")
	await _foto("escenarios")
	await m._escribir("tu_nombre", NOMBRE)
	await m.apretar("empezar", "empezar")
	m.comprobar(i.menu.hoja == "pregunta", "pregunta si se deja la que había")
	await m.apretar("no", "no")
	m.comprobar(not e.fila().is_empty() and i.menu.visible and p.hay_partida, "decir que no la deja como estaba")
	await m.apretar("escenarios", "los escenarios")
	m.comprobar(e.elegido == CUAL, "y al volver, sigue elegido el mismo")
	await m.apretar("empezar", "empezar")
	await m.apretar("si", "dejar la que estaba")
	await m.esperar(func() -> bool: return not i.menu.visible, 100, "empieza")
	var reino := sim.nombre("r", i.indice.jugador)
	m.comprobar(p.hay_partida and p.sigue and NOMBRE in reino, "el escenario se juega con el nombre que se escribió: %s" % reino)
	_grabar("S%d" % CUAL)
	await m._cuadros(8)
	await _foto("un-escenario")
	await m.apretar("menu", "abrir el menú")
	await m.apretar("escenarios", "los escenarios")
	m.comprobar(e.fila()[MenuEscenarios.COMO_LE_FUE] == "1", "y en la lista queda como jugado")
	await m._esc()
	await m._esc()
	m.comprobar(not i.menu.visible, "Esc vuelve a la partida")


# ---------- la Enciclopedia

func enciclopedia() -> void:
	var antes := i.idioma
	var miradas := 0
	var e := i.menu.enciclopedia
	i.menu.abrir()
	for tamano: Vector2i in TAMANOS:
		p.get_window().size = tamano
		for codigo: String in MenuInterfaz.IDIOMAS:
			i.poner_idioma(codigo, false)
			i.menu.abrir()
			await m._cuadros(3)
			_entra("la primera hoja del menú")
			i.menu.abrir("enciclopedia")
			var volver := Rect2()
			for c in range(1, MenuEnciclopedia.CLASES + 1):
				# en las tres ventanas se acomoda igual, salvo el redondeo: en las otras dos, la primera lámina de cada clase
				for cual in range(1, sim.enciclopedia(c).count("\n") if tamano == TAMANOS[0] else 2):
					e.ver(c, cual)
					await m._cuadros(2)
					miradas += 1
					var que := "la lámina %d de la clase %d" % [cual, c]
					_entra(que)
					var foto := i.menu.find_children("*", "FotoEnciclopedia", true, false)[0] as FotoEnciclopedia
					if not foto.hay_foto() or foto.letra() < TemaInterfaz.CHICA + 4 or foto.nombres.size() != (0 if c < MenuEnciclopedia.CLASES else 4 if cual == 1 else 3):
						_mal.append("%s, en %s: la foto, con %d nombres a %d" % [que, codigo, foto.nombres.size(), foto.letra()])
					var esta: Rect2 = m.buscar("volver").get_global_rect()
					if volver.has_area() and esta != volver:
						_mal.append("%s, en %s: «%s» se corrió de %s a %s" % [que, codigo, sim.texto("volver"), volver, esta])
					volver = esta
	i.menu.cerrar()
	i.poner_idioma(antes, false)
	_decir("la Enciclopedia se lee entera en los nueve idiomas, con la ventana de 1080, 900 y 720, y sus botones no se corren: %d láminas" % miradas)


## Con el mouse, desde el menú, y de vuelta con Esc a donde se estaba.
func enciclopedia_con_el_mouse() -> void:
	var e := i.menu.enciclopedia
	await m.apretar("menu", "abrir el menú")
	var pasos := p.pasos
	await m.apretar("enciclopedia", "la Enciclopedia")
	m.comprobar(i.menu.hoja == "enciclopedia" and [e.clase, e.tema()] == [1, 1], "se abre en la primera lámina")
	await m.apretar("clase5", "las sedes")
	await m.apretar("tema3", "la de los griegos")
	await m.apretar("clase7", "los fryhtans")
	await m.apretar("tema13", "el último")
	var nombre := sim.enciclopedia(7, 13).get_slice("\n", 0).substr(1)
	m.comprobar(nombre != "" and nombre in m._textos(i.menu), "un clic lleva a cada tema: %s" % nombre)
	await _foto("enciclopedia")
	await m.apretar("clase5", "otra vez las sedes")
	m.comprobar(e.tema() == 3, "cada clase queda en el tema en que se la dejó")
	await m._esc()
	m.comprobar(i.menu.hoja == "principal" and i.menu.visible, "Esc vuelve al menú")
	await m._esc()
	m.comprobar(not i.menu.visible and p.pasos <= pasos + 1, "y otra vez, a la partida, que esperó")


## Lo mismo antes de empezar ninguna. Va al final: la partida se termina.
func sin_partida() -> void:
	sim.terminar()
	p.hay_partida = false
	p.sigue = false
	i.menu.abrir()
	await m._cuadros(4)
	await m.apretar("enciclopedia", "la Enciclopedia, sin partida")
	await m.apretar("clase8", "las guaridas")
	var foto := i.menu.find_children("*", "FotoEnciclopedia", true, false)[0] as FotoEnciclopedia
	m.comprobar(foto.hay_foto() and foto.nombres.size() == 4 and sim.enciclopedia(1, 1).contains("\n*"), "sin partida están las fotos, los nombres y las fichas")
	await m.apretar("volver", "volver")
	m.comprobar(i.menu.hoja == "portada", "y se vuelve al menú")
	await m.apretar("un_jugador", "un jugador")
	await m.apretar("escenarios", "los escenarios, sin partida")
	m.comprobar(i.menu.escenarios._filas.size() == 38 and i.menu.escenarios._foto != null, "también está la lista de escenarios")
	await m.apretar("volver", "volver")
	await m.apretar("lecciones", "las lecciones, sin partida")
	await m.apretar("fila13", "la última")
	await m.apretar("empezar", "empezar")
	await m.esperar(func() -> bool: return not i.menu.visible, 100, "y una lección empieza sin preguntar nada")
	m.comprobar(sim.leccion() == Vector2i(13, 1), "es la última")


# ---------- las lecciones

## La tercera, Comercio: su texto se pasa con el mouse y con el teclado, se guarda en qué página iba, y al salir de ella la partida sigue como una común. No
## toca ni el nombre ni las opciones de quien juega.
func leccion() -> void:
	const CUAL := 3
	var l := i.leccion
	var opciones := [i.menu.nueva.jugador, i.menu.nueva.raza, i.menu.nueva.ajustes.duplicate()]
	m.comprobar(not l.visible and l.cual == 0, "en un escenario no hay texto de ninguna lección")
	await m.apretar("menu", "abrir el menú")
	await m.apretar("lecciones", "las lecciones")
	await m.apretar("fila%d" % CUAL, "la tercera")
	await _foto("lecciones")
	var doble := InputEventMouseButton.new()
	doble.button_index = MOUSE_BUTTON_LEFT
	doble.double_click = true
	doble.pressed = true
	m._evento(doble, m.buscar("fila%d" % CUAL).get_global_rect().get_center())
	await m._cuadros(4)
	m.comprobar(i.menu.hoja == "pregunta", "dos clics en ella también la empiezan")
	await m.apretar("si", "dejar la que estaba")
	await m.esperar(func() -> bool: return not i.menu.visible, 100, "empieza la lección")
	_grabar("T%d" % CUAL)
	await m._cuadros(4)
	var todas := l.paginas()
	var dice := func(n: int) -> bool: return l.visible and l.pagina == n and sim.leccion() == Vector2i(CUAL, n) and todas[n - 1].get_slice("\t", 2) in m._textos(l)
	m.comprobar(dice.call(1) and todas.size() == 45, "se lee la primera de sus %d páginas" % todas.size())
	m.comprobar(m.buscar("pagina_anterior").mouse_filter == Control.MOUSE_FILTER_IGNORE and m.buscar("pagina_anterior").modulate.a == 0.0, "en la primera no hay ninguna antes")
	for k in 3:
		await m.apretar("pagina_siguiente", "la página que sigue")
	m.comprobar(dice.call(4), "con el mouse, a la cuarta")
	await m.apretar("pagina_anterior", "la de antes")
	await m.apretar("al_principio", "la primera")
	m.comprobar(dice.call(1), "y a la primera")
	await _letra(">")
	await _letra(".")
	await _letra("<")
	await _letra(".")
	m.comprobar(dice.call(3), "con «<» y «>», o la coma y el punto, también")
	for cual: Key in [KEY_SHIFT, KEY_LEFT, KEY_RIGHT, KEY_TAB, KEY_F12, KEY_F12]:      # la luz, de ida y vuelta
		await _tecla(cual, 0)
	m.comprobar(dice.call(3), "las teclas que no escriben nada la dejan donde estaba")      # si anotan un error, lo ve leer_jugada(), en ./sk
	await _tecla(KEY_F1, 0)
	m.comprobar(i.reportes.visible and i.reportes.cual == 1, "y F1 abre su reporte")
	await _tecla(KEY_F1, 0)
	await m.apretar("reporte1", "un reporte")
	await m._cuadros(3)
	m.comprobar(not l.visible, "con un reporte abierto no se ve")
	await m._esc()
	await m._cuadros(3)
	m.comprobar(dice.call(3), "y al cerrarlo, sigue en la misma página")

	var ruta: String = m.carpeta.path_join("LECCION.SAV")
	m.comprobar(i.p.guardar(ruta, true) and p.empezar({"partida": ruta}, 0), "se guarda y se carga")
	await m._cuadros(4)
	m.comprobar(dice.call(3), "la partida guardada en medio de una lección se abre en la misma página")

	await m.apretar("otra_leccion", "la lección que sigue")
	m.comprobar(i.menu.hoja == "lecciones" and i.menu.lecciones.elegido == CUAL + 1, "«Siguiente lección» abre la lista en la cuarta")
	await m._esc()
	m.comprobar(not i.menu.visible and dice.call(3), "y Esc vuelve a la que se estaba jugando")
	var pasos := p.pasos
	await m.apretar("dejar_leccion", "salir de la lección")
	await m._cuadros(3)
	m.comprobar(not l.visible and sim.leccion() == Vector2i.ZERO and "dejar_leccion" in sim.grabacion(), "al salir de la lección, el texto se va")
	await m.esperar(func() -> bool: return p.pasos > pasos + 5, 100, "y la partida sigue")
	m.comprobar(opciones == [i.menu.nueva.jugador, i.menu.nueva.raza, i.menu.nueva.ajustes], "el nombre y las opciones de quien juega son los de antes")

	await m.apretar("menu", "abrir el menú")
	await m.apretar("nueva", "una partida nueva")
	await m.apretar("empezar", "empezar")
	await m.apretar("si", "dejar la que estaba")
	await m.esperar(func() -> bool: return not i.menu.visible, 100, "empieza una partida nueva")
	await m._cuadros(4)
	m.comprobar(NOMBRE in sim.nombre("r", i.indice.jugador) and not l.visible and p.velocidad == 12, "y la que se empieza después lleva ese nombre, y no es una lección")


# Una letra del teclado, como llega
func _letra(cual: String) -> void:
	await _tecla({"<": KEY_LESS, ">": KEY_GREATER, ".": KEY_PERIOD, ",": KEY_COMMA}[cual], cual.unicode_at(0))


func _tecla(cual: Key, escribe: int) -> void:
	for apretada in [true, false]:
		var e := InputEventKey.new()
		e.keycode = cual
		e.unicode = escribe
		e.pressed = apretada
		Input.parse_input_event(e)
	await m._cuadros(2)


## De cada lección y en los nueve idiomas, las páginas más largas, las de botones con el nombre más largo, la primera y la última: el texto entra, no pisa a
## nadie, no llega a la mitad de la pantalla y las flechas no se corren.
func paginas() -> void:
	var antes := i.idioma
	var miradas := 0
	var l := i.leccion
	p.set_process(false)
	for tamano: Vector2i in TAMANOS:
		p.get_window().size = tamano
		for codigo: String in MenuInterfaz.IDIOMAS:
			i.poner_idioma(codigo, false)
			for cual in range(1, i.menu.lecciones._filas.size() + 1 if tamano == TAMANOS[0] else 2):
				l.cual = cual
				var flecha := Rect2()
				var todas := Array(l.paginas()).map(func(t: String) -> PackedStringArray: return t.split("\t"))
				var por := func(columna: int) -> Array:
					var orden := range(1, todas.size() + 1)
					orden.sort_custom(func(a: int, b: int) -> bool: return todas[a - 1][columna].length() > todas[b - 1][columna].length())
					return orden.slice(0, 2)
				var cuales := {1: true, todas.size(): true}
				for n: int in por.call(2) + por.call(1):
					cuales[n] = true
				for n: int in cuales:
					l.pagina = n
					l.armar()
					l.mirar()
					await m._cuadros(1)
					l.mirar()
					miradas += 1
					var que := "la página %d de la lección %d, en %s a %s" % [n, cual, codigo, tamano]
					var r := l.get_global_rect()
					if r.end.x > i.minimapa.get_global_rect().position.x or r.position.y < i.barra.get_global_rect().end.y or r.position.x < i.avisos._propuestas.get_global_rect().position.x + 440.0:
						_mal.append("%s: pisa lo que tiene al lado, %s" % [que, r])
					if r.end.y > p.get_viewport().get_visible_rect().size.y * 0.4:
						_mal.append("%s: llega hasta %.0f" % [que, r.end.y])
					for t: Label in l.find_children("*", "Label", true, false):
						if t.is_visible_in_tree() and (t.get_visible_line_count() < t.get_line_count() or not r.encloses(t.get_global_rect())):
							_mal.append("%s: no se lee entero «%s»" % [que, t.text])
					var esta: Rect2 = m.buscar("pagina_siguiente").get_global_rect()
					if flecha.has_area() and esta != flecha:
						_mal.append("%s: la flecha se corrió de %s a %s" % [que, flecha, esta])
					flecha = esta
	i.avisos._corona.visible = true        # murió el rey: su aviso va primero
	i.avisos._corona.size = Vector2(560, 200)
	l.mirar()
	if l.get_global_rect().intersects(i.avisos._corona.get_global_rect()):
		_mal.append("pisa el aviso de la sucesión")
	i.avisos._corona.visible = false
	i.poner_idioma(antes, false)
	l.empezar()
	p.set_process(true)
	_decir("el texto de las lecciones se lee entero en los nueve idiomas, con la ventana de 1080, 900 y 720: %d páginas" % miradas)
