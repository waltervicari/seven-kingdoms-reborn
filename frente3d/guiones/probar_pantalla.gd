# La pantalla completa con el mouse y el teclado de verdad (xdotool), en una pantalla virtual con varios monitores: ./sk probar pantalla3d.
# Empieza en el monitor más grande, con la ventana chica: F11, la calidad, los cuatro bordes, Esc, Alt+Tab, y volver; y otra vez maximizada, desde
# el menú. Lo que se recuerda de una vez a la otra lo mira ./sk desde afuera. GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

var p: Partida3D
var hecho := PackedStringArray()
var mal := PackedStringArray()
var _v: Window


func _init(partida: Partida3D) -> void:
	p = partida
	_v = p.get_window()


func correr() -> Dictionary:
	if OS.get_environment("DISPLAY") == ":0":
		return {"error": "la pantalla no es una virtual, y esto mueve el mouse"}
	print("EMPIEZA")      # sk cuenta el tiempo desde acá, y no lo que tardó en cargar
	p.set_process(true)
	p.camara.con_mouse = true
	p.poner_velocidad(0)
	var monitor := Rect2i()
	for k in DisplayServer.get_screen_count():
		var este := Rect2i(DisplayServer.screen_get_position(k), DisplayServer.screen_get_size(k))
		monitor = este if este.get_area() > monitor.get_area() else monitor
	comprobar(DisplayServer.get_screen_count() > 1, "hay %d monitores" % DisplayServer.get_screen_count())
	comprobar(not p.pantalla.completa(), "una prueba no lee lo que se eligió: abre en ventana")
	_v.position = monitor.position + Vector2i(300, 200)
	await _cuadros(30)
	await _al_medio()
	await _teclear("click", "1")
	comprobar(_v.has_focus(), "la ventana tiene el foco")
	await _cursor("en la ventana")
	await _afuera()

	var ventana := _donde()
	var nitidez := _v.scaling_3d_scale
	await _teclear("key", "F11")
	comprobar(await _hasta(monitor), "F11: ocupa el monitor entero, %s, y es %s" % [monitor, _donde()])
	comprobar(p.pantalla.completa() and _v.scaling_3d_scale < nitidez, "la calidad automática se acomoda: dibuja al %d %%, y en la ventana al %d %%" % [
			roundi(_v.scaling_3d_scale * 100), roundi(nitidez * 100)])
	await _al_medio()
	await _cuadros(60)
	comprobar(_que_mano(_el_cursor()) == "normal", "y al entrar a pantalla completa el cursor sigue siendo la mano")
	await _cursor("en pantalla completa")
	await _bordes()
	await _alt_tab()

	await _teclear("key", "Escape")
	comprobar(p.interfaz.menu.visible and Input.mouse_mode == Input.MOUSE_MODE_VISIBLE, "Esc abre el menú y suelta el mouse")
	comprobar(_dice_el_menu("si"), "el menú dice que está en pantalla completa")
	await RenderingServer.frame_post_draw
	_v.get_texture().get_image().save_jpg(p.argumentos.carpeta.path_join("menu.jpg"))
	await _teclear("key", "Escape")
	comprobar(not p.interfaz.menu.visible, "y otra vez Esc lo cierra")
	await _teclear("key", "F11")
	comprobar(await _hasta(ventana) and not p.pantalla.completa() and _v.scaling_3d_scale == nitidez, "F11 de nuevo: la ventana vuelve a %s, y es %s" % [ventana, _donde()])

	_v.mode = Window.MODE_MAXIMIZED
	await _cuadros(40)
	ventana = _donde()
	p.interfaz.menu.abrir()
	comprobar(_v.mode == Window.MODE_MAXIMIZED and _dice_el_menu("no"), "maximizada, el menú dice que no")
	await _tocar_el_boton()
	comprobar(await _hasta(monitor) and p.pantalla.completa() and _dice_el_menu("si"), "desde el menú: ocupa el monitor entero")
	await _tocar_el_boton()
	comprobar(await _hasta(ventana) and _v.mode == Window.MODE_MAXIMIZED, "y vuelve maximizada, en %s: %s" % [ventana, _donde()])
	return {"hecho": hecho, "mal": mal}


func comprobar(condicion: bool, que: String) -> void:
	(hecho if condicion else mal).append(que)


func _cuadros(n: int) -> void:
	for k in n:
		await p.get_tree().process_frame


func _teclear(que: String, cual: String) -> void:
	OS.execute("xdotool", [que, cual])
	await _cuadros(12)


func _donde() -> Rect2i:
	return Rect2i(_v.position, _v.size)


# El gestor de ventanas tarda unos cuadros
func _hasta(donde: Rect2i) -> bool:
	for k in 90:
		if _donde() == donde:
			await _cuadros(10)
			return _donde() == donde
		await _cuadros(1)
	return false


func _al_medio() -> void:
	var m := _donde().get_center()
	OS.execute("xdotool", ["mousemove", str(m.x), str(m.y)])
	await _cuadros(20)


# Empujar el mouse contra cada borde mueve la cámara para ese lado, y no se va a otro monitor
func _bordes() -> void:
	const LADOS := {"la izquierda": Vector2.LEFT, "arriba": Vector2.UP, "la derecha": Vector2.RIGHT, "abajo": Vector2.DOWN}
	for lado: String in LADOS:
		p.camara.mirar(0.0, 0.0)
		await _al_medio()
		var antes := p.camara.blanco
		var empujon := Vector2i(LADOS[lado] * 200.0)
		for k in 14:
			OS.execute("xdotool", ["mousemove_relative", "--", str(empujon.x), str(empujon.y)])
			await _cuadros(1)
		await _cuadros(10)
		var anduvo := p.camara.blanco - antes
		comprobar(anduvo.dot(LADOS[lado]) > 1.0 and absf(anduvo.dot(LADOS[lado].orthogonal())) < 0.1 and _donde().has_point(DisplayServer.mouse_get_position()),
				"empujar el mouse para %s corre la vista %.0f casilleros, y no se sale" % [lado, anduvo.dot(LADOS[lado])])
	await _al_medio()


# A otra ventana, que abre ./sk en otro monitor, y de vuelta
# ---------- la mano del cursor: qué muestra de verdad la pantalla, que las capturas del juego no traen

func _el_cursor() -> Dictionary:
	var sale := []
	var png: String = p.argumentos.carpeta.path_join("cursor.png")
	OS.execute("python3", [ProjectSettings.globalize_path("res://").path_join("../herramientas/cursor_x.py"), OS.get_environment("DISPLAY"), png], sale, true)
	var d: Variant = JSON.parse_string("".join(sale))
	if not d is Dictionary:
		return {"mal": "".join(sale)}
	d.imagen = Image.load_from_file(png)
	return d


# Cuál de las manos es, y si no es ninguna, ""
func _que_mano(d: Dictionary) -> String:
	var lado := CursorInterfaz.lado_para(p.interfaz.escala)
	if d.has("mal") or d.ancho != lado or d.alto != lado or Vector2(d.punta[0], d.punta[1]) != CursorInterfaz.punta(lado):
		return ""
	for nombre: String in CursorInterfaz.MANOS:
		var es := CursorInterfaz.mano(nombre, lado)
		var lejos := 0.0
		for y in lado:
			for x in lado:
				var a := es.get_pixel(x, y)
				var b: Color = d.imagen.get_pixel(x, y)
				lejos += absf(a.a - b.a) + (absf(a.r - b.r) + absf(a.g - b.g) + absf(a.b - b.b)) * a.a
		if lejos / (lado * lado) < 0.02:
			return nombre
	return ""


func _mouse_a(donde: Vector2) -> void:
	var m := Vector2(_v.position) + donde * _v.content_scale_factor
	OS.execute("xdotool", ["mousemove", str(roundi(m.x)), str(roundi(m.y))])
	await _cuadros(6)


func _cursor(donde: String) -> void:
	var i := p.interfaz
	var vistas := {}
	var todos: Array[int] = []
	for f in range(0, i.indice.edificios.size(), Simulacion.EDIFICIO_CAMPOS):
		todos.append(i.indice.edificios[f])
	for f in range(0, i.indice.pueblos.size(), Simulacion.PUEBLO_CAMPOS):
		todos.append(i.indice.pueblos[f])
	for id in todos:
		var quiero := "propio" if i.indice.es_propio(id) else "ajeno"
		if vistas.has(quiero):
			continue
		var h := i.indice.huella(id)
		var c := Vector2(h.position) + Vector2(h.size) / 2.0
		i.ir_al_casillero(c)
		await _cuadros(30)
		var medio := p.camara.unproject_position(i.eleccion.volumen(id).get_center())
		await _mouse_a(medio)
		if i.eleccion.sobre != id:
			continue
		var d := _el_cursor()
		vistas[quiero] = _que_mano(d)
		comprobar(vistas[quiero] == quiero, "%s, sobre lo %s la mano es la que toca (%s), de %s píxeles" % [donde, quiero, vistas[quiero], d.get("ancho")])
		var va := Vector2(DisplayServer.mouse_get_position())
		comprobar(Vector2(d.x, d.y).distance_to(va) < 1.5 and d.imagen.get_pixel(int(d.punta[0]), int(d.punta[1])).a > 0.95,
				"%s, la punta del dedo está donde hace clic: %s y %s" % [donde, Vector2(d.x, d.y), va])
		if vistas.size() == 2:
			break
	comprobar(vistas.size() == 2, "%s, se encontró algo propio y algo ajeno para señalar: %s" % [donde, vistas])
	await _mouse_a(i.barra.get_global_rect().get_center())
	comprobar(_que_mano(_el_cursor()) == "normal", "%s, sobre la barra es la de siempre" % donde)
	p.camara.mirar(0.0, 0.0)
	await _al_medio()


# Con la ventana chica y el menú abierto, que no encierra el mouse: afuera, el escritorio pone la suya
func _afuera() -> void:
	p.interfaz.menu.abrir()
	await _cuadros(5)
	var m := _v.position + Vector2i(_v.size.x + 120, _v.size.y / 2)
	OS.execute("xdotool", ["mousemove", str(m.x), str(m.y)])
	await _cuadros(10)
	var d := _el_cursor()
	comprobar(not d.has("mal") and _que_mano(d) == "", "afuera de la ventana vuelve la flecha del sistema: %s x %s" % [d.get("ancho"), d.get("alto")])
	p.interfaz.menu.cerrar()
	await _al_medio()
	await _cuadros(10)


func _alt_tab() -> void:
	await _teclear("key", "alt+Tab")
	await _cuadros(20)
	comprobar(not _v.has_focus() and Input.mouse_mode == Input.MOUSE_MODE_VISIBLE and p.pantalla.completa(), "Alt+Tab pasa a otra ventana, suelta el mouse y ésta sigue entera")
	await _teclear("key", "alt+Tab")
	await _cuadros(20)
	comprobar(_v.has_focus() and p.pantalla.completa(), "y Alt+Tab la trae de vuelta")


# En las opciones: el «Sí» o el «No» de la pantalla completa
func _boton(cual: String) -> BotonMenu:
	return p.interfaz.menu.piedra.find_child("pantalla_completa_" + cual, false, false) as BotonMenu


func _dice_el_menu(que: String) -> bool:
	p.interfaz.menu.abrir("calidad")
	var dice := _boton(que) != null and _boton(que).button_pressed
	p.interfaz.menu.abrir()
	return dice


func _tocar_el_boton() -> void:
	p.interfaz.menu.abrir("calidad")
	await _cuadros(10)
	var m := Vector2(_v.position) + _boton("no" if p.pantalla.completa() else "si").get_global_rect().get_center() * p.interfaz.escala
	OS.execute("xdotool", ["mousemove", str(int(m.x)), str(int(m.y))])
	await _cuadros(5)
	await _teclear("click", "1")
