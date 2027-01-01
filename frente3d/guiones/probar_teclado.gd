# Las teclas del 2D en la partida en 3D (interfaz/teclado.gd), con el teclado de verdad: xdotool aprieta cada una por su lugar, y se mira qué hizo.
# En los dos modos, y con el teclado ruso. A dónde lleva cada tecla de ir a algo, contra el 2D, lo mira ./sk probar puente (prueba_teclas).
# La corre probar_mouse.gd con --solo=teclado: ./sk probar jugar3d. GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

# El número de cada tecla para X: el lugar, no lo que tenga escrito. La de Escape es la 9, y para xdotool un 9 es la letra
const LUGAR := {"q": 24, "w": 25, "e": 26, "r": 27, "t": 28, "y": 29, "o": 32, "a": 38, "s": 39, "d": 40, "f": 41, "g": 42, "h": 43, "j": 44, "k": 45, "l": 46,
		"x": 53, "v": 55, "b": 56, "n": 57, "-": 20, "=": 21, "+": 35, "tab": 23, "espacio": 65, "intro": 36, "esc": "Escape", "supr": 119, "avpag": 117, "repag": 112, "derecha": 114, "f9": 75, "f10": 76, "f12": 96}
const CON := {"ctrl": 37, "mayus": 50, "alt": 64}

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


func correr() -> void:
	if not m.comprobar(OS.get_environment("DISPLAY") != ":0", "la pantalla es una virtual: esto usa el teclado"):
		return
	var partida := p.archivo
	await m._pausa(true)                   # lo que tarda en empezar depende de la PC: que no pasen los días
	OS.execute("setxkbmap", ["us"])
	var espera := Time.get_ticks_msec()
	while Engine.get_frames_per_second() <= 15.0 and Time.get_ticks_msec() - espera < 30000:
		await p.get_tree().process_frame
	var v := p.get_window()
	OS.execute("xdotool", ["mousemove", str(v.position.x + v.size.x / 2), str(v.position.y + v.size.y / 2), "click", "1"])      # le da el foco
	await m._cuadros(10)
	await tecla("esc")
	if not m.comprobar(v.has_focus() and i.menu.visible, "la ventana tiene el foco, y Esc abre el menú"):
		return
	await tecla("esc")
	for modo: String in TecladoInterfaz.MODOS:
		var ctrl := "ctrl+" if modo == "moderno" else ""      # con qué van las letras que en el moderno son de la cámara
		# Cada uno con la partida recién abierta. Seguir con la del otro fallaba a veces: los días que habían pasado dependían de la PC, y si en el pueblo
		# quedaba un solo campesino sin trabajo, la R lo reclutaba y el = no tenía a quién entrenar (G-68)
		if modo != TecladoInterfaz.MODOS[0]:
			p.elegir({"partida": partida})
			await m._cuadros(12)
		await _elegir_modo(modo)
		await _camara(modo)
		await _ir_a()
		await _del_panel()
		await _del_juego(ctrl)
		m.comprobar(_mal.is_empty(), "en el modo %s, cada tecla hace lo suyo%s" % [modo, "" if _mal.is_empty() else ", salvo: " + "; ".join(_mal)])
		_mal.clear()
		await _grupos(modo)
	await _rendimiento()
	await _otros_teclados()
	i.teclado.poner("moderno")             # queda grabado, y con esta misma carpeta se juega después en ./sk ver3d --virtual


# Ctrl+F: el panel con cómo anda el juego en esta PC. No tapa los clics, y al cerrarlo deja de medir
func _rendimiento() -> void:
	await tecla("ctrl+f")
	var r := i.rendimiento
	m.comprobar(r.visible, "Ctrl+F abre el panel de rendimiento")
	await p.get_tree().create_timer(2.0).timeout
	m.comprobar(r.procesador > 0.0 and r.veredicto != "" and r.find_children("*", "Control", true, false).all(func(c: Control) -> bool: return c.mouse_filter == Control.MOUSE_FILTER_IGNORE),
			"mide la placa (%.1f ms) y el procesador (%.1f ms): %s" % [r.placa, r.procesador, sim.texto(r.veredicto)])
	m.comprobar(not r.get_global_rect().intersects(i.panel.get_global_rect()) and not r.get_global_rect().intersects(i.minimapa.get_global_rect()), "y no tapa el minimapa ni el panel")
	if m.carpeta:
		await m._guardar("rendimiento")
	await tecla("ctrl+f")
	m.comprobar(not r.visible, "y otra vez lo cierra")
	var casos := [[60.0, 5.0, 4.0, "rinde_de_sobra"], [60.0, 14.0, 4.0, "rinde_justo"], [30.0, 30.0, 8.0, "frena_la_placa"], [30.0, 6.0, 30.0, "frena_el_procesador"],
			[25.0, 9.0, 8.0, "frena_la_placa"]]      # con pocos cuadros nunca dice que va fluido
	m.comprobar(casos.all(func(c: Array) -> bool: return RendimientoInterfaz.que_frena(c[0], c[1], c[2], 16.7) == c[3]) and RendimientoInterfaz.que_frena(60.0, 5.0, 4.0, 16.7, true) == "rinde_de_sobra_ya", "dice bien qué lo frena")
	var libre := RendimientoInterfaz._memoria_libre(OS.get_memory_info())
	var sale := []
	OS.execute("free", ["-b"], sale)
	var dice := int((sale[0] as String).split("\n")[1].split(" ", false)[6])
	m.comprobar(absf(libre - dice) < 1e9, "y la memoria libre es la que dice el sistema: %.1f GB" % (libre / RendimientoInterfaz.GB))


# ---------- las teclas

## "k", "ctrl+s", "mayus+="... Con "cuanto", la deja apretada tantos cuadros.
func tecla(cual: String, cuanto := 0) -> void:
	var partes := cual.split("+", true, 1) if cual.length() > 1 and cual.contains("+") else PackedStringArray([cual])
	var t: Variant = 9 + int(partes[-1]) if partes[-1] in "123456789" else 19 if partes[-1] == "0" else 66 + int(partes[-1].substr(1)) if partes[-1].length() == 2 and partes[-1][0] == "f" and partes[-1] < "f9" else LUGAR[partes[-1]]
	var van: PackedStringArray = []
	if partes.size() > 1:
		van.append_array(["keydown", str(CON[partes[0]])])
	if cuanto:
		van.append_array(["keydown", str(t)])
		OS.execute("xdotool", van)
		await m._cuadros(cuanto)
		van = ["keyup", str(t)]
	else:
		van.append_array(["key", str(t)])
	if partes.size() > 1:
		van.append_array(["keyup", str(CON[partes[0]])])
	OS.execute("xdotool", van)
	await m._cuadros(4)


func ver(condicion: bool, que: String) -> bool:
	if not condicion:
		_mal.append(que)
	return condicion


func _elegir_modo(modo: String) -> void:
	await m._pausa(true)
	await tecla("esc")
	await m.apretar("opciones", "las opciones")
	await m.apretar("teclado", "las teclas")
	await m.apretar("teclado_" + modo, "modo " + modo)
	await m._cuadros(3)
	if m.carpeta:
		await m._guardar("teclado-" + modo)
	m.comprobar(i.teclado.modo == modo and TecladoInterfaz.recordado() == modo, "se elige el modo %s en el menú, y se recuerda" % modo)
	var con_ctrl: String = m.sim.texto("tecla_ctrl") + "+"
	m.comprobar(range(3).all(func(k: int) -> bool: return (("(" + con_ctrl if modo == "moderno" else "(") + "QWE"[k] + ")") in i.barra._globos[k].tooltip_text), "y los globos del minimapa dicen su tecla en ese modo")
	await tecla("esc")
	m.comprobar(i.menu.hoja == "opciones", "Esc vuelve a las opciones")
	await tecla("esc")
	m.comprobar(i.menu.hoja == "principal", "Esc vuelve a la hoja anterior")
	await tecla("esc")
	m.comprobar(not i.menu.visible, "y otra vez, a la partida")


func _camara(modo: String) -> void:
	var c := p.camara
	await m.ir(Vector2(100, 100))
	var anda := func(cual: String, cuanto := 12) -> Array:      # cuánto se corre y cuánto gira
		for k in 60:                       # que termine de frenar la de antes
			var estaba := [c.blanco, c.giro]
			await m._cuadros(1)
			if estaba == [c.blanco, c.giro]:
				break
		var antes := [c.blanco, c.giro]
		await tecla(cual, cuanto)
		await m._cuadros(12)
		return [c.blanco.distance_to(antes[0]), c.giro - antes[1]]
	var giran := ["q", "e"] if modo == "moderno" else ["v", "n"]
	ver((await anda.call("w"))[0] > 0.5 if modo == "moderno" else (await anda.call("w"))[0] == 0.0, "la W mueve la cámara sólo en el moderno")
	ver((await anda.call("derecha"))[0] > 0.5, "las flechas mueven la cámara")
	var uno: float = (await anda.call(giran[0]))[1]
	var otro: float = (await anda.call(giran[1]))[1]
	ver(uno < -5.0 and otro > 5.0, "%s y %s giran (%.0f y %.0f)" % [giran[0], giran[1], uno, otro])
	if modo == "clasico":
		var quieta: Array = await anda.call("q")
		ver(quieta == [0.0, 0.0], "la Q no gira")
	var con_ctrl: Array = await anda.call("ctrl+w")
	ver(con_ctrl == [0.0, 0.0], "con Ctrl, la W no mueve la cámara")
	c.giro = 0.0
	c._giro_va = 0.0
	i.minimapa.modo = 0
	i.minimapa.en_el_suelo = false


# ---------- ir a algo

func _campo(campo: int) -> int:
	return i.indice.unidades[i.indice.fila(i.eleccion.ids[0]) + campo] if i.eleccion.clase == "u" else -1


func _tipo() -> int:
	return i.indice.edificios[i.indice.fila(i.eleccion.ids[0]) + Simulacion.EDIFICIO_TIPO] if i.eleccion.clase == "e" else 0


func _jefe() -> int:                   # el rango de quien manda en el edificio elegido
	var t := sim.trabajadores(i.eleccion.recnos()[0]) if i.eleccion.clase == "e" else PackedInt32Array()
	return t[Simulacion.TRABAJADOR_RANGO] if t and t[Simulacion.TRABAJADOR_CUAL] == 0 else -1


func _se_mira() -> bool:
	var h := i.indice.huella(i.eleccion.ids[0])
	return (Vector2(h.position) + Vector2(h.size) / 2.0 - Vector2.ONE * Mapa3D.MITAD).distance_to(p.camara.blanco) < 8.0      # al borde del mundo, frena antes


# Aprieta la tecla hasta volver al primero: cuántos distintos hay, y si todos son de los que tienen que ser
func _vuelta(cual: String, es: Callable) -> int:
	var vistos := {}
	for k in 60:
		await tecla(cual)
		if not ver(i.eleccion.ids.size() == 1 and es.call(), "%s lleva a %s" % [cual, i.nombre_de(i.eleccion.ids[0]) if i.eleccion.ids else "nada"]) or not ver(_se_mira(), "%s mueve la cámara ahí" % cual):
			break
		var quien := str(i.eleccion.ids[0], ":", i.teclado._ultimo[2])
		if vistos.has(quien):
			break
		vistos[quien] = true
	return vistos.size()


func _ir_a() -> void:
	i.eleccion.vaciar()
	var hay := {}
	hay.k = await _vuelta("k", func() -> bool: return _campo(Simulacion.UNIDAD_RANGO) == 2 or _jefe() == 2)
	hay.g = await _vuelta("g", func() -> bool: return _campo(Simulacion.UNIDAD_RANGO) == 1 or _jefe() == 1 or _campo(Simulacion.UNIDAD_CLASE) == 83)
	hay.y = await _vuelta("y", func() -> bool: return _campo(Simulacion.UNIDAD_ESPIA) == 1)
	hay.h = await _vuelta("h", func() -> bool: return _campo(Simulacion.UNIDAD_CLASE) == 83 or _tipo() == 9)
	hay.f = await _vuelta("f", func() -> bool: return _tipo() == 5)
	hay.j = await _vuelta("j", func() -> bool: return i.eleccion.clase == "s" or _tipo() == 6)
	var fuertes: int = m.fuertes().size()
	ver(hay.k == 1 and hay.g > 1 and hay.y > 1 and hay.h > 0 and hay.f == fuertes and hay.j > 0, "repetir la tecla pasa al siguiente: %s, y hay %d fuertes" % [hay, fuertes])
	await tecla("f")
	var primero := i.eleccion.ids[0]
	await tecla("tab")
	var segundo := i.eleccion.ids[0]
	ver(segundo != primero and _tipo() == 5 and i.indice.es_propio(segundo), "Tab: el siguiente fuerte propio")
	await tecla("mayus+tab")
	ver(i.eleccion.ids[0] == primero, "Mayúsculas y Tab, el de antes")
	await tecla("avpag")
	ver(i.eleccion.ids[0] != primero and _tipo() == 5, "Av Pág: otro fuerte, de cualquier reino")
	await tecla("repag")
	ver(i.eleccion.ids[0] == primero, "y Re Pág, el de antes")
	await tecla("ctrl+k")
	await tecla("mayus+k")
	await tecla("alt+k")
	ver(i.eleccion.ids[0] == primero, "con Ctrl, Alt o Mayúsculas, la K no hace nada")


# ---------- el panel

func _elegir(clase: String, recno: int) -> void:
	i.eleccion.elegir(clase, [i.indice.id_de(clase, recno)] as Array[int])
	await m._cuadros(3)


func _del_panel() -> void:
	var pueblo := 0
	for t: PackedInt32Array in m.pueblos():      # donde se pueda reclutar y entrenar a los de la primera raza, que es la que elige el panel
		var r := t[Simulacion.PUEBLO_RECNO]
		var raza := sim.razas(r)[Simulacion.RAZA_RAZA]
		if not pueblo and sim.razas(r)[Simulacion.RAZA_SIN_TRABAJO] > 1 and sim.puedo(Simulacion.ORDEN_RECLUTAR, PackedInt32Array(), PackedInt32Array([r, raza])) == 0 \
				and sim.puedo(Simulacion.ORDEN_ENTRENAR, PackedInt32Array(), PackedInt32Array([r, 1, raza, 1])) == 0 and sim.cola("p", r).is_empty():
			pueblo = r
	if not ver(pueblo > 0, "hay un pueblo con uno para reclutar y otro para entrenar"):
		return
	await _elegir("p", pueblo)
	var suyas := func() -> Array: return m.filas(sim.unidades(), Simulacion.UNIDAD_CAMPOS).map(func(u: PackedInt32Array) -> int: return u[Simulacion.UNIDAD_RECNO])
	var habia: Array = suyas.call()
	await tecla("r")
	var sale: Array = suyas.call().filter(func(r: int) -> bool: return not r in habia)
	if not ver(sale.size() == 1, "la R recluta"):
		return
	await _elegir("u", sale[0])
	await tecla("t")
	ver(i.obra.activa and i.obra.orden == Simulacion.ORDEN_ASENTAR, "con el campesino, la T busca dónde fundar un pueblo")
	await tecla("esc")
	ver(not i.obra.activa and not i.menu.visible, "Esc lo deja")
	await _elegir("p", pueblo)
	await tecla("b")
	ver(i.panel.submenu == "entrenar", "la B abre la lista de entrenar")
	var en_cola := func(clase: String, recno: int) -> int: return sim.cola(clase, recno).size() / Simulacion.ENCOLA_CAMPOS
	await tecla("=")
	ver(en_cola.call("p", pueblo) == 1, "el = suma uno (%s)" % [i.teclado._renglones().map(func(b: BotonInterfaz) -> String: return b.motivo)])
	var antes := i.panel.marcada
	await tecla("avpag")
	ver(i.panel.marcada == antes + 1, "Av Pág pasa al renglón de abajo")
	await tecla("mayus+=")
	ver(en_cola.call("p", pueblo) > 1, "Mayúsculas y =, varios (%d)" % en_cola.call("p", pueblo))
	await tecla("mayus+-")
	ver(en_cola.call("p", pueblo) == 1, "Mayúsculas y -, los saca (quedan %d)" % en_cola.call("p", pueblo))
	await tecla("repag")
	await tecla("-")
	ver(en_cola.call("p", pueblo) == 0, "y el -, uno")
	await tecla("esc")
	ver(i.panel.submenu == "" and not i.menu.visible, "Esc cierra la lista")
	for caso: Array in [[8, "investigar"], [85, "fabricar"], [97, "fabricar"]]:
		await _elegir("e", caso[0])
		await tecla("b")
		ver(i.panel.submenu == caso[1], "en %s, la B abre %s" % [sim.nombre("e", caso[0]), caso[1]])
		if caso[1] == "fabricar":
			await tecla("=")
			ver(en_cola.call("e", caso[0]) == 1, "y el = suma uno")
			await tecla("-")
			ver(en_cola.call("e", caso[0]) == 0, "y el - lo saca")
		await tecla("esc")
	for u: PackedInt32Array in m.propias(1).slice(0, 1):      # un constructor
		await _elegir("u", u[Simulacion.UNIDAD_RECNO])
		await tecla("b")
		ver(i.panel.submenu == "construir", "con un constructor, la B abre lo que se puede construir")
		await tecla("avpag")
		if m.carpeta:
			await m._guardar("lista-con-el-teclado")
		await tecla("intro")
		ver(i.obra.activa and i.obra.orden == Simulacion.ORDEN_CONSTRUIR, "Av Pág e Intro eligen el primero")
		await tecla("esc")
		ver(not i.obra.activa and not i.menu.visible, "y Esc lo deja")
	await _elegir("e", 2)
	await tecla("supr")
	ver(i.menu.visible and i.menu.hoja == "pregunta", "Supr pregunta si se vende el edificio")
	await tecla("n")
	ver(not i.menu.visible and i.indice.id_de("e", 2) != 0, "y la N contesta que no")


# ---------- el juego

func _del_juego(ctrl: String) -> void:
	var menu := func(cual: String, hoja: String) -> void:
		await tecla(cual)
		ver(i.menu.visible and i.menu.hoja == hoja, "%s abre %s (está %s)" % [cual, hoja, i.menu.hoja])
		await tecla("esc")
		ver(not i.menu.visible, "y Esc vuelve a la partida")
	await menu.call(ctrl + "s", "guardar")
	await menu.call("l", "cargar")
	await menu.call("o", "opciones")
	await menu.call("f10", "principal")
	for va: Array in [["o", "opciones"], ["l", "cargar"], [ctrl + "s", "guardar"]]:      # con el menú abierto, las que dicen sus botones
		await tecla("f10")
		await tecla(va[0])
		ver(i.menu.hoja == va[1], "en el menú de la partida, %s abre %s (está %s)" % [va[0], va[1], i.menu.hoja])
		await tecla("esc")
		ver(i.menu.hoja == "principal", "y Esc vuelve a él")
		await tecla("esc")
	await tecla("o")
	await m.apretar("teclado", "las teclas")
	await tecla("esc")
	ver(i.menu.hoja == "opciones", "desde una hoja de opciones, Esc vuelve a opciones")
	await tecla("esc")
	i.menu.abrir("cargar")
	i.menu.preguntar(sim.texto("pregunta_dejar"), Callable(), func() -> void: i.menu.abrir())
	await tecla("n")
	ver(i.menu.hoja == "principal", "contestar que no vuelve al menú")
	await tecla("esc")
	ver(not i.menu.visible, "y de ahí, Esc no vuelve a la pregunta")
	for otra: String in ["mayus+s", "alt+s", "alt+l", "mayus+o", "s" if ctrl else "ctrl+s"]:
		await tecla(otra)
		if not ver(not i.menu.visible, "%s no abre nada" % otra):
			await tecla("esc")
	var espera := sim.mensajes().size() > 0
	await tecla(ctrl + "d")
	ver(i.menu.visible == espera and (not espera or sim.nombre("m", sim.mensajes()[Simulacion.MENSAJE_RECNO]) in " ".join(m._textos(i.menu))), "la D abre el mensaje que espera respuesta")
	if i.menu.visible:
		if m.carpeta:
			await m._guardar("mensaje")
		if ctrl:
			await tecla("esc")
			ver(not i.menu.visible and sim.mensajes().size() > 0, "con Esc, queda sin contestar")
		else:
			await tecla("r")
			ver(not i.menu.visible and sim.mensajes().is_empty(), "y la R lo rechaza")
	for k in 9:
		await tecla(str(k + 1))
		ver(p.velocidad == Partida3D.VELOCIDADES[k + 1], "velocidad %d" % (k + 1))
	await tecla("5")
	await tecla("espacio")
	ver(p.velocidad == 0, "la barra pausa")
	await tecla("0")
	ver(p.velocidad == 15, "y el 0 sigue")
	await tecla("0")
	for k in range(1, 9):
		await tecla("f%d" % k)
		ver(i.reportes.visible and i.reportes.cual == k, "F%d" % k)
	await tecla("f8")
	ver(not i.reportes.visible, "F8 otra vez lo cierra")
	for k in range(1, 10):
		await tecla("f%d" % k)
		await tecla("esc")
		ver(not i.reportes.visible and not i.avisos.registro and not i.menu.visible, "Esc cierra lo que abre F%d, y nada más" % k)
		if i.menu.visible:
			await tecla("esc")
		if i.avisos.registro:
			await tecla("f9")
	for vez in 2:                          # como en el 2D, donde es un reporte más: uno reemplaza al otro
		await tecla("f3")
		ver(i.reportes.visible and not i.avisos.registro, "F3 reemplaza al registro de noticias")
		await tecla("f9")
		ver(i.avisos.registro and i.avisos._marco.visible and not i.reportes.visible, "y F9, al reporte")
	await tecla("f9")
	ver(not i.avisos.registro and not i.reportes.visible, "F9 otra vez lo cierra")
	await tecla("f9")
	ver(i.avisos.registro, "F9 abre el registro de noticias")
	await tecla("x")
	ver(not i.avisos.registro and i.avisos._borradas > 0, "la X las limpia")
	i.avisos._borradas = 0
	for k in 3:
		await tecla(ctrl + "qwe"[k])
		ver(i.minimapa.modo == k, "la %s, un modo del minimapa" % "QWE"[k])
		if m.carpeta:
			await m._guardar("minimapa-%d" % k)
	await tecla(ctrl + "w")
	await tecla(ctrl + "w")
	ver(i.minimapa.en_el_suelo, "la W otra vez pinta los reinos en el terreno")
	await m._cuadros(4)
	if m.carpeta:
		await m._guardar("reinos-en-el-suelo")
	await tecla(ctrl + "q")
	ver(not p._territorio.visible, "y la Q vuelve al terreno")
	var luz := p._luz
	await tecla("f12")
	ver(p._luz != luz, "F12 cambia la luz")
	await tecla("f12")
	luz = p._luz
	await tecla("l")
	ver(p._luz == luz, "y la L no")
	await tecla("esc")


# ---------- los grupos

func _grupos(modo: String) -> void:
	var van: Array[int] = []
	var otras: Array[int] = []
	for f in range(0, i.indice.unidades.size(), Simulacion.UNIDAD_CAMPOS):
		var u := i.indice.unidades.slice(f, f + Simulacion.UNIDAD_CAMPOS)
		if u[Simulacion.UNIDAD_PROPIA] and u[Simulacion.UNIDAD_REINO] == i.indice.jugador:
			(van if van.size() < 5 else otras).append(u[Simulacion.UNIDAD_ID])
	var iguales := func(a: Array, b: Array) -> bool:
		var x := a.duplicate()
		var y := b.duplicate()
		x.sort()
		y.sort()
		return x == y
	i.eleccion.elegir("u", van)
	p.poner_velocidad(18)
	p.poner_velocidad(0)
	await tecla("ctrl+1")
	m.comprobar(p.velocidad == 0 and iguales.call(i.teclado.de_grupo(1), van), "%s: Ctrl+1 arma el grupo, y la partida sigue en pausa" % modo)
	i.eleccion.elegir("u", otras.slice(0, 3))
	await tecla("ctrl+2")
	i.eleccion.vaciar()
	var mira := p.camara.blanco
	await tecla("alt+1")
	m.comprobar(iguales.call(i.eleccion.ids, van) and p.camara.blanco == mira, "%s: Alt+1 lo llama, sin mover la cámara" % modo)
	await tecla("alt+2")
	m.comprobar(iguales.call(i.eleccion.ids, otras.slice(0, 3)), "%s: y Alt+2, al otro" % modo)
	i.eleccion.elegir("u", [van[0], otras[0]] as Array[int])
	await tecla("ctrl+1")
	m.comprobar(iguales.call(i.teclado.de_grupo(1), [van[0], otras[0]]) and iguales.call(i.teclado.de_grupo(2), otras.slice(1, 3)), "%s: armarlo otra vez lo reemplaza, y cada unidad está en uno solo" % modo)
	if modo != "moderno":
		return
	# se guardan con la partida, y el que entra a un edificio lo pierde
	i.eleccion.elegir("e", [i.indice.id_de("e", 44)] as Array[int])
	await m._cuadros(3)
	await tecla("r")
	var tropa := i.eleccion.ids.duplicate()
	if not m.comprobar(i.eleccion.clase == "u" and tropa.size() > 1, "la R hace salir a la tropa del fuerte"):
		return
	await tecla("ctrl+3")
	await tecla("ctrl+s")
	await m.apretar("archivo_nuevo", "guardar")
	m.comprobar(not i.menu.visible and p.archivo in [p.archivo, ""] and FileAccess.file_exists(p.archivo), "guardar con la tecla vuelve a la partida")
	var ruta := p.archivo
	await tecla("r")                       # vuelven al fuerte
	p.poner_velocidad(Partida3D.SIN_LIMITE)
	p.pasos_por_cuadro = 10
	await m.esperar(func() -> bool: return i.teclado.de_grupo(3).is_empty(), 1500, "la R los manda de vuelta, y el que entra sale del grupo")
	await m._pausa(true)
	i.p.elegir({"partida": ruta})
	await m._cuadros(12)
	m.comprobar(i.teclado.de_grupo(3).size() == tropa.size() and i.teclado.de_grupo(1).size() == 2, "y al cargar la partida guardada, los grupos están: %d y %d" % [i.teclado.de_grupo(3).size(), i.teclado.de_grupo(1).size()])
	p.poner_velocidad(0) if p.velocidad else null


# ---------- otros teclados

func _otros_teclados() -> void:
	OS.execute("setxkbmap", ["ru"])
	await m._cuadros(4)
	i.eleccion.vaciar()
	await tecla("k")
	ver(i.eleccion.ids.size() == 1 and (_campo(Simulacion.UNIDAD_RANGO) == 2 or _jefe() == 2), "la Л está donde la K: el rey")
	for caso: Array in [["s", "guardar"], ["l", "cargar"], ["o", "opciones"]]:
		await tecla(caso[0])
		ver(i.menu.hoja == caso[1] and i.menu.visible, "la que está donde la %s abre %s" % caso)
		await tecla("esc")
	for k in 3:
		await tecla("qwe"[k])
		ver(i.minimapa.modo == k, "la que está donde la %s, un modo del minimapa" % "QWE"[k])
	i.teclado.poner("moderno", false)
	var antes := p.camara.blanco
	await tecla("w", 12)
	ver(p.camara.blanco != antes, "en el moderno, la Ц mueve la cámara")
	await tecla("ctrl+s")
	ver(i.menu.hoja == "guardar" and i.menu.visible, "y Ctrl+Ы guarda")
	await tecla("esc")
	m.comprobar(_mal.is_empty(), "con el teclado ruso, cada tecla es la de ese lugar%s" % ("" if _mal.is_empty() else ", salvo: " + "; ".join(_mal)))
	_mal.clear()
	OS.execute("setxkbmap", ["fr"])        # los números, con Mayúsculas
	await m._cuadros(4)
	await tecla("4")
	ver(p.velocidad == 12, "en el francés, el 4 sin Mayúsculas es la velocidad 4")
	await tecla("0")
	OS.execute("setxkbmap", ["es"])        # el = se escribe con Mayúsculas; el +, solo
	await m._cuadros(4)
	await _elegir("e", 85)
	await tecla("b")
	await tecla("+")
	ver(sim.cola("e", 85).size() == Simulacion.ENCOLA_CAMPOS, "en el español, el + suma uno")
	await tecla("esc")
	m.comprobar(_mal.is_empty(), "y con el francés y el español, los números y el +%s" % ("" if _mal.is_empty() else ", salvo: " + "; ".join(_mal)))
	OS.execute("setxkbmap", ["us"])
