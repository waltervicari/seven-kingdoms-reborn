# Lo elegido se va con su panel abierto: lo destruyen, lo toman, muere, o se va lo que hacía falta para esa lista. No puede quedar nada a medias: ni una lista
# que no se ve y se come un Esc, ni un cartel, ni un botón de lo que ya no está. Primero con SE_VAN.SAV, donde pasa de verdad (los_que_se_van(), en
# pruebas/eventos/todas.cpp), y después vendiendo o licenciando en TODAS.SAV. Y el teclado moderno en cada panel.
# La corre probar_mouse.gd con --solo=desaparecen: ./sk probar detodo3d. GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

const LISTAS := {2: "producir", 7: "investigar", 8: "fabricar", 9: "fabricar"}      # FIRM_* -> la que se abre en ese edificio
const NOMBRES := {1: "la sede", 2: "la fábrica", 3: "la posada", 4: "el mercado", 5: "el fuerte", 6: "la mina", 7: "la torre", 8: "la fábrica de armas", 9: "el puerto"}
const DIA := 10                # pasos
const FUERTE := 5
const CONSTRUCCION := 1
const DEL_FUERTE := ["entrenar", "impuesto", "subvencion"]      # las de un pueblo que gobierna un fuerte

var m                          # probar_mouse.gd
var p: Partida3D
var i: Interfaz3D
var sim: Simulacion


func _init(probador: Node) -> void:
	m = probador
	p = m.p
	i = m.i
	sim = m.sim


func correr() -> void:
	await m.con_tamano()
	var todas := p.archivo
	if p.argumentos.has("teclas"):
		await _con_la_b(todas)
		await _teclas(todas)
		return
	await _de_verdad(todas.get_base_dir().path_join("SE_VAN.SAV"))
	await _sin_fuerte(todas)
	await _al_mudar(todas.get_base_dir().path_join("SE_VAN.SAV"))
	await _con_espias(todas)
	await _obras(todas)


# ---------- la partida

func _abrir(ruta: String) -> void:
	await p.elegir({"partida": ruta})
	if p.velocidad:
		p.poner_velocidad(0)
	p.pasos_por_cuadro = 1
	await m._cuadros(4)


func _tipo(recno: int) -> int:
	return i.indice.edificios[i.indice.fila(i.indice.id_de("e", recno)) + Simulacion.EDIFICIO_TIPO]


func _puede(recno: int, orden: int, clase := "u") -> bool:
	return m.filas(sim.acciones(clase, PackedInt32Array([recno])), Simulacion.ACCION_CAMPOS).any(func(a: PackedInt32Array) -> bool: return a[Simulacion.ACCION_ORDEN] == orden)


# [clase, recno] -> id, de lo que es del jugador
func _lo_mio() -> Dictionary:
	var r := {}
	for clase: String in ["u", "e", "p"]:
		var largo: int = {"u": Simulacion.UNIDAD_CAMPOS, "e": Simulacion.EDIFICIO_CAMPOS, "p": Simulacion.PUEBLO_CAMPOS}[clase]
		var f := i.indice.filas(clase)
		for k in range(0, f.size(), largo):
			if i.indice.es_propio(f[k]):
				r[[clase, f[k + 1]]] = f[k]
	return r


## Da pasos hasta que se cumpla. Falso si no pasó en tantos.
func _hasta(condicion: Callable, cuanto: int) -> bool:
	var tope := p.pasos + cuanto
	if p.velocidad == 0:
		p.poner_velocidad(Partida3D.SIN_LIMITE)
	while not condicion.call() and p.pasos < tope and p.sigue:
		await m._cuadros(1)
	if p.velocidad:
		p.poner_velocidad(0)
	return condicion.call()


# ---------- lo que tiene que quedar

func _elegir(clase: String, recno: int) -> int:
	var id := i.indice.id_de(clase, recno)
	i.eleccion.vaciar()
	i.eleccion.elegir(clase, [id] as Array[int])
	await m._cuadros(4)
	return id


## Nada elegido, y nada que lo recuerde. Un Esc tiene que abrir el menú: si hace falta más de uno, algo quedó abierto sin verse.
func _nada(que: String) -> void:
	await m._cuadros(12)
	var mal: PackedStringArray = []
	if i.eleccion.ids or i.eleccion.clase or i.panel.visible:
		mal.append("sigue elegido")
	if i.panel.submenu:
		mal.append("quedó la lista «%s»" % i.panel.submenu)
	if i.enlaces.lista:
		mal.append("quedaron los enlaces")
	if i.obra.activa or i.obra._figura or i.obra.get_child_count():
		mal.append("quedó eligiendo un lugar")
	if i.avisos._queda == INF:
		mal.append("quedó el cartel")
	if i.reportes.visible or i.menu.visible:
		mal.append("se abrió algo")
	mal.append_array(await _un_esc())
	m.comprobar(mal.is_empty(), "%s: no queda nada%s" % [que, "" if mal.is_empty() else ", salvo que " + ", ".join(mal)])


func _un_esc() -> PackedStringArray:
	await m._esc()
	if not i.menu.visible:
		for k in 3:
			await m._esc()
			if i.menu.visible:
				break
		i.menu.cerrar()
		return ["Esc no abre el menú a la primera"]
	await m._esc()
	return [] if not i.menu.visible else ["Esc no cierra el menú"]


## Lo elegido sigue, y es de otro o le falta algo: el panel es el de siempre para eso, sin ninguna lista.
func _como_nuevo(que: String) -> void:
	await m._cuadros(12)
	m.comprobar(i.panel.visible and i.panel.submenu == "", "%s: el panel vuelve al principio%s" % [que, "" if i.panel.submenu == "" else ", y quedó en «%s»" % i.panel.submenu])
	var asi := _lo_que_muestra()
	var clase := i.eleccion.clase
	var ids := i.eleccion.ids.duplicate()
	i.eleccion.vaciar()
	await m._cuadros(4)
	i.eleccion.elegir(clase, ids)
	await m._cuadros(12)
	var mal: PackedStringArray = [] if asi == _lo_que_muestra() else ["no es como recién elegido: %s, y era %s" % [_lo_que_muestra(), asi]]
	mal.append_array(await _un_esc())
	m.comprobar(mal.is_empty(), "%s: queda como recién elegido%s" % [que, "" if mal.is_empty() else ", salvo que " + ", ".join(mal)])


func _lo_que_muestra() -> Array:
	return [m._textos(i.panel), m._lugares()]


# ---------- de verdad

# La misma partida dos veces: en la primera, sin dibujarla, se mira qué se va y cuándo; en la segunda, eso está elegido y con su lista abierta cuando pasa
func _de_verdad(ruta: String) -> void:
	await _abrir(ruta)
	var se_van := []               # [paso, clase, recno, si lo toman]
	var estaban := _lo_mio()
	for paso in range(1, 61 * DIA):
		if not sim.paso() or not sim.foto():
			break
		i.indice.leer(sim)
		var estan := _lo_mio()
		for cual: Array in estaban:
			if not estan.has(cual):
				se_van.append([paso, cual[0], cual[1], cual[0] != "u" and i.indice.esta(estaban[cual])])
		estaban = estan
	var vistos := {}
	while se_van:                      # si dos se van a la vez, el segundo queda para otra vuelta
		var quedan := []
		await _abrir(ruta)
		for s: Array in se_van:
			if s[0] <= p.pasos:
				quedan.append(s)
			else:
				await _uno_que_se_va(s, vistos)
		if quedan.size() == se_van.size():
			break
		se_van = quedan
	m.comprobar(vistos.size() == NOMBRES.size() + 8, "se vio irse todo lo que se tenía que ir, %d: %s" % [vistos.size(), ", ".join(vistos.keys())])      # nueve se derrumban, toman seis y un pueblo, y muere uno


func _uno_que_se_va(s: Array, vistos: Dictionary) -> void:
	if not await _hasta(func() -> bool: return p.pasos >= s[0] - 1, 61 * DIA) or i.indice.id_de(s[1], s[2]) == 0:
		return
	var que := i.nombre_de(i.indice.id_de(s[1], s[2]))
	if s[1] == "e":
		que = NOMBRES[_tipo(s[2])]
	elif s[1] == "u":
		if not _puede(s[2], Simulacion.ORDEN_CONSTRUIR):
			return
		que = "un constructor"
	var dice := "%s %s" % ["toman" if s[3] else "muere" if s[1] == "u" else "se derrumba", que]
	if vistos.has(dice):
		return
	vistos[dice] = true
	var id := await _elegir(s[1], s[2])
	var lista := _con_lista(s[1], s[2])
	await m._cuadros(12)
	if lista:
		dice += ", con «%s»" % lista
		if i.panel.submenu != lista:
			m.comprobar(false, dice + ": no se abrió")
	await _hasta(func() -> bool: return p.pasos >= s[0], 1)
	if i.indice.esta(id) and i.indice.es_propio(id):
		m.comprobar(false, "%s en el paso %d" % [dice, s[0]])
	elif s[3]:
		await _como_nuevo(dice)
	else:
		await _nada(dice)


# Abre la lista de eso, o elige a alguien de adentro. Devuelve cuál
func _con_lista(clase: String, recno: int) -> String:
	if clase == "p":
		i.panel.abrir("mudar")
		return "mudar"
	if clase == "u":
		i.panel.abrir("construir")
		i.obra.empezar(Simulacion.ORDEN_CONSTRUIR, i.eleccion.ids, FUERTE)
		return "construir"
	var tipo := _tipo(recno)
	if LISTAS.has(tipo):
		i.panel.abrir(LISTAS[tipo])
		return LISTAS[tipo]
	var t := sim.trabajadores(recno)
	if t.size() > Simulacion.TRABAJADOR_CAMPOS:
		i.panel.trabajador = t[Simulacion.TRABAJADOR_CAMPOS + Simulacion.TRABAJADOR_CUAL]
		i.panel.ensuciar()
	return ""


# ---------- por orden: lo que le hacía falta a la lista

func _dar(orden: int, datos: Array, unidades: Array = []) -> bool:
	var motivo := sim.ordenar(orden, PackedInt32Array(unidades), PackedInt32Array(datos))
	p.orden_dada()
	await m._cuadros(3)
	return motivo == 0


func _deshacerse(recno: int) -> bool:
	return await _dar(Simulacion.ORDEN_VENDER, [recno]) or await _dar(Simulacion.ORDEN_DEMOLER, [recno])


# El fuerte que gobernaba el pueblo se derrumba, con la lista de entrenar o la de los impuestos abierta
func _sin_fuerte(todas: String) -> void:
	for lista: String in DEL_FUERTE:
		await _abrir(todas)
		var pueblo := 0
		var suyos := []
		for t: PackedInt32Array in m.pueblos():
			await _elegir("p", t[Simulacion.PUEBLO_RECNO])
			var fuertes: Array = m.filas(sim.enlaces("p", t[Simulacion.PUEBLO_RECNO]), Simulacion.ENLACE_CAMPOS).filter(func(e: PackedInt32Array) -> bool:
				return char(e[Simulacion.ENLACE_CLASE]) == "e" and _tipo(e[Simulacion.ENLACE_RECNO]) == FUERTE and i.indice.es_propio(i.indice.id_de("e", e[Simulacion.ENLACE_RECNO])))
			if i.panel.acciones.has(PanelInterfaz.LISTAS[lista]) and fuertes and (not pueblo or fuertes.size() < suyos.size()):
				pueblo = t[Simulacion.PUEBLO_RECNO]
				suyos = fuertes
		if not m.comprobar(pueblo > 0, "hay un pueblo con un fuerte, para «%s»" % lista):
			continue
		await _elegir("p", pueblo)
		i.panel.abrir(lista)
		await m._cuadros(12)
		for f: PackedInt32Array in suyos:
			await _deshacerse(f[Simulacion.ENLACE_RECNO])
		await _hasta(func() -> bool: return not _puede(pueblo, PanelInterfaz.LISTAS[lista], "p"), 2 * DIA)      # se entera en su próximo día
		await m._cuadros(12)
		if m.comprobar(not i.panel.acciones.has(PanelInterfaz.LISTAS[lista]), "%s se queda sin fuerte" % sim.nombre("p", pueblo)):
			await _como_nuevo("con «%s» abierta, su fuerte se derrumba" % lista)


# Con la lista de mudar abierta, se va el pueblo al que se podía ir, y el pueblo mismo
func _al_mudar(ruta: String) -> void:
	for se_va_el_otro: bool in [true, false]:
		await _abrir(ruta)
		var chico := 0
		var otro := 0
		for t: PackedInt32Array in m.pueblos():
			await _elegir("p", t[Simulacion.PUEBLO_RECNO])
			var van := i.enlaces.destinos(t[Simulacion.PUEBLO_RECNO])
			var r := sim.razas(t[Simulacion.PUEBLO_RECNO])
			if van and r.size() == Simulacion.RAZA_CAMPOS and r[Simulacion.RAZA_POBLACION] == r[Simulacion.RAZA_SIN_TRABAJO] and r[Simulacion.RAZA_POBLACION] < 4:
				chico = t[Simulacion.PUEBLO_RECNO]
				otro = van[0]
		if not m.comprobar(chico > 0, "hay un pueblo chico con otro a donde mudarse"):
			return
		await _elegir("p", otro if se_va_el_otro else chico)
		var raza := sim.razas(chico)[Simulacion.RAZA_RAZA]
		i.panel.abrir("mudar")
		await m._cuadros(12)
		m.comprobar(i.panel.submenu == "mudar", "la lista de mudar")
		var id := i.indice.id_de("p", chico)
		for k in 40:
			if not await _dar(Simulacion.ORDEN_MIGRAR, [chico, otro, raza, 1]):
				break
		await _hasta(func() -> bool: return not i.indice.esta(id), 40)
		if not m.comprobar(not i.indice.esta(id), "el pueblo chico queda vacío y desaparece (quedan %s)" % [sim.razas(chico)]):
			return
		await m._cuadros(12)
		if se_va_el_otro:
			m.comprobar(m.buscar("ver%d" % chico) == null and i.panel.visible, "el que se va deja la lista")
			await m._esc()
			m.comprobar(not i.menu.visible and i.panel.submenu == "", "y Esc la cierra")
		else:
			await _nada("se vacía el pueblo, con la lista de mudar")


# La lista de los espías que hay adentro de lo propio, y el cartelito de ayuda de un botón: el edificio se vende con eso a la vista
func _con_espias(todas: String) -> void:
	await _abrir(todas)
	var hay: Array = m.filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS).filter(func(e: PackedInt32Array) -> bool:
		return e[Simulacion.EDIFICIO_PROPIO] and not e[Simulacion.EDIFICIO_EN_OBRA] and sim.espias("e", e[Simulacion.EDIFICIO_RECNO]).size() > 0)
	if m.comprobar(hay.size() > 0, "hay un edificio propio con un espía"):
		await _elegir("e", hay[0][Simulacion.EDIFICIO_RECNO])
		i.panel.abrir("espias")
		await m._cuadros(12)
		m.comprobar(i.panel.submenu == "espias", "la lista de sus espías")
		await _deshacerse(hay[0][Simulacion.EDIFICIO_RECNO])
		await _nada("se vende con la lista de sus espías")
	for e: PackedInt32Array in m.filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS):
		if e[Simulacion.EDIFICIO_PROPIO] and sim.puedo(Simulacion.ORDEN_VENDER, PackedInt32Array(), PackedInt32Array([e[Simulacion.EDIFICIO_RECNO]])) == 0:
			await _elegir("e", e[Simulacion.EDIFICIO_RECNO])
			var cartel := func() -> Array:
				return p.get_tree().root.find_children("*", "PopupPanel", true, false).filter(func(w: Node) -> bool: return (w as Window).visible)
			await m.mover(m.buscar("%d:" % Simulacion.ORDEN_VENDER).get_global_rect().get_center() - Vector2(9, 0))
			await m.mover(m.buscar("%d:" % Simulacion.ORDEN_VENDER).get_global_rect().get_center())
			var desde := Time.get_ticks_msec()
			while cartel.call().is_empty() and Time.get_ticks_msec() - desde < 3000:
				await m._cuadros(1)
			m.comprobar(cartel.call().size() == 1, "sale la ayuda de «Vender»")
			await _deshacerse(e[Simulacion.EDIFICIO_RECNO])
			await _nada("se vende con la ayuda de un botón a la vista")
			m.comprobar(cartel.call().is_empty(), "y la ayuda se va con él")
			break


# Se va quien iba a hacerlo, mientras se elige dónde: construir, fundar, una parada, un poder. Y de un grupo, uno
func _obras(todas: String) -> void:
	await _abrir(todas)
	var suelo := func() -> void:           # el mouse sobre el terreno
		await m.mover(Vector2(700, 500))
	var hechos := 0
	var de := func(orden: int) -> int:     # una unidad que la pueda dar, y que se pueda licenciar
		for u: PackedInt32Array in m.filas(sim.unidades(), Simulacion.UNIDAD_CAMPOS):
			if u[Simulacion.UNIDAD_PROPIA] and sim.puedo(Simulacion.ORDEN_DESBANDAR, PackedInt32Array([u[Simulacion.UNIDAD_RECNO]]), PackedInt32Array()) == 0 \
					and _puede(u[Simulacion.UNIDAD_RECNO], orden):
				return u[Simulacion.UNIDAD_RECNO]
		return 0
	await _coronar()
	for caso: Array in [[Simulacion.ORDEN_CONSTRUIR, FUERTE, "construir"], [Simulacion.ORDEN_ASENTAR, 0, "fundar"], [Simulacion.ORDEN_PARADA, 1, "fijar una parada"]]:
		var quien: int = de.call(caso[0])
		if not m.comprobar(quien > 0, "hay quien pueda %s" % caso[2]):
			continue
		await _elegir("u", quien)
		i.obra.empezar(caso[0], i.eleccion.ids, caso[1])
		await suelo.call()
		m.comprobar(i.obra.activa and i.avisos._cartel.visible, "se elige dónde %s" % caso[2])
		await _dar(Simulacion.ORDEN_DESBANDAR, [], [quien])
		await _nada("se va el que iba a %s" % caso[2])
		await m.clic(Vector2(700, 500))
		hechos += 1
	# de un grupo se va el primero: los demás siguen elegidos
	var van: Array[int] = []
	for u: PackedInt32Array in m.propias(0) + m.propias(CONSTRUCCION):
		if van.size() < 4 and sim.puedo(Simulacion.ORDEN_DESBANDAR, PackedInt32Array([u[Simulacion.UNIDAD_RECNO]]), PackedInt32Array()) == 0:
			van.append(u[Simulacion.UNIDAD_ID])
	if m.comprobar(van.size() == 4, "hay un grupo"):
		i.eleccion.vaciar()
		i.eleccion.elegir("u", van)
		await m._cuadros(4)
		i.obra.empezar(Simulacion.ORDEN_ASENTAR, i.eleccion.ids)
		await suelo.call()
		await _dar(Simulacion.ORDEN_DESBANDAR, [], [i.indice.recno(i.eleccion.ids[0])])
		await m._cuadros(12)
		m.comprobar(i.eleccion.ids.size() == 3 and i.obra.activa and i.obra._quien() > 0, "se va el primero de un grupo que iba a fundar, y los otros tres siguen eligiendo dónde")
		i.obra.dejar()
	# la obra se vende con el panel abierto
	for e: PackedInt32Array in m.filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS):
		if e[Simulacion.EDIFICIO_PROPIO] and e[Simulacion.EDIFICIO_EN_OBRA]:
			await _elegir("e", e[Simulacion.EDIFICIO_RECNO])
			await _dar(Simulacion.ORDEN_CANCELAR_OBRA, [e[Simulacion.EDIFICIO_RECNO]])
			await _nada("se cancela la obra")
			break


# Sin rey, el panel de una persona sólo ofrece la corona
func _coronar() -> void:
	for u: PackedInt32Array in m.filas(sim.unidades(), Simulacion.UNIDAD_CAMPOS):
		if u[Simulacion.UNIDAD_PROPIA] and sim.puedo(Simulacion.ORDEN_CORONAR, PackedInt32Array(), PackedInt32Array([u[Simulacion.UNIDAD_RECNO]])) == 0:
			await _dar(Simulacion.ORDEN_CORONAR, [u[Simulacion.UNIDAD_RECNO]])
			return


# ---------- el teclado moderno en los paneles

const OTRAS := [KEY_EQUAL, KEY_MINUS, KEY_TAB, KEY_PAGEDOWN, KEY_PAGEUP, KEY_ENTER, KEY_SPACE, KEY_W, KEY_F1]      # además de las que tienen nombre en TecladoInterfaz


func _tecla(cual: Key, ctrl := false) -> void:
	for apretada: bool in [true, false]:
		var e := InputEventKey.new()
		e.keycode = cual
		e.physical_keycode = cual
		e.ctrl_pressed = ctrl
		e.pressed = apretada
		Input.parse_input_event(e)
		await m._cuadros(1)


# Lo que está abierto y se ve: cada Esc cierra uno
func _capas() -> int:
	return int(i.obra.activa) + int(i.reportes.visible) + int(i.avisos.registro) + (i.menu._camino.size() if i.menu.visible else 0) + int(i.panel.visible and i.panel.submenu != "")


## Las listas que abre la B, sin tocar el mouse: Av Pág y Re Pág marcan un renglón, e Intro es un clic ahí.
func _con_la_b(todas: String) -> void:
	await _abrir(todas)
	await _coronar()
	i.teclado.poner("moderno", false)
	var vistas := {}
	var constructor := 0
	for u: PackedInt32Array in m.propias(CONSTRUCCION):
		constructor = u[Simulacion.UNIDAD_RECNO] if _puede(u[Simulacion.UNIDAD_RECNO], Simulacion.ORDEN_CONSTRUIR) else constructor
	var donde := [["u", constructor]]
	for e: PackedInt32Array in m.filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS):
		if e[Simulacion.EDIFICIO_PROPIO] and not e[Simulacion.EDIFICIO_EN_OBRA] and LISTAS.has(e[Simulacion.EDIFICIO_TIPO]):
			donde.append(["e", e[Simulacion.EDIFICIO_RECNO]])
	for c: Array in donde:
		await _elegir(c[0], c[1])
		await _tecla(KEY_B)
		await m._cuadros(12)
		var lista := i.panel.submenu
		if not lista or vistas.has(lista):
			continue
		var filas := func() -> Array: return i.teclado._renglones()
		var marcado := func() -> int:
			var r: Array = filas.call()
			for k in r.size():
				if r[k].button_pressed:
					return k
			return -1
		var cuantos: int = filas.call().size()
		i.panel.marcada = -1
		for t: Key in [KEY_PAGEDOWN, KEY_PAGEDOWN, KEY_PAGEUP]:
			await _tecla(t)
			await m._cuadros(12)
		var ultimo: BotonInterfaz = filas.call()[-1]
		if not m.comprobar(cuantos > 1 and marcado.call() == 0, "«%s»: Av Pág, Av Pág y Re Pág marcan el primero de %d" % [lista, cuantos]):
			continue
		await _tecla(KEY_PAGEUP)
		await m._cuadros(12)
		var se_ve := i.panel._corre.get_global_rect().encloses(ultimo.get_global_rect())
		var apagado := ultimo.disabled
		var cual := int(ultimo.clave.get_slice(",", 1))
		await _tecla(KEY_ENTER)
		await m._cuadros(12)
		var hizo := false
		match lista:
			"construir": hizo = i.obra.activa and i.obra.tipo == cual
			"investigar", "producir": hizo = i.panel.submenu == "" and m.filas(sim.acciones("e", PackedInt32Array([c[1]])), Simulacion.ACCION_CAMPOS).any(func(a: PackedInt32Array) -> bool:
				return a[Simulacion.ACCION_ORDEN] == PanelInterfaz.LISTAS[lista] and a[Simulacion.ACCION_DATO2] == cual and a[Simulacion.ACCION_VALOR] == (cual if lista == "producir" else 1))
			"fabricar": hizo = sim.cola("e", c[1]).size() > 0
		vistas[lista] = true
		m.comprobar(se_ve and hizo and not apagado, "y Re Pág da la vuelta al último, que queda a la vista, e Intro lo elige%s" % ("" if se_ve and hizo else " (se ve: %s; se hizo: %s; apagado: %s)" % [se_ve, hizo, apagado]))
		i.obra.dejar()
	m.comprobar(vistas.size() == 4, "con la B se abren y se usan %s" % ", ".join(vistas.keys()))


## Con cada panel, y con cada lista abierta, todas las teclas: ninguna deja algo abierto que no se ve, y con una lista abierta ninguna da una orden de atrás.
func _teclas(todas: String) -> void:
	await _abrir(todas)
	await _coronar()
	i.teclado.poner("moderno", false)
	var paneles := []                      # [clase, recno, lista]
	var vistos := {}
	for clase: String in ["e", "p", "u"]:
		var largo: int = {"u": Simulacion.UNIDAD_CAMPOS, "e": Simulacion.EDIFICIO_CAMPOS, "p": Simulacion.PUEBLO_CAMPOS}[clase]
		for f: PackedInt32Array in m.filas(i.indice.filas(clase), largo):
			var que := [clase]             # de lo ajeno, uno de cada; de lo suyo, uno por cada panel distinto
			if i.indice.es_propio(f[0]):
				que.append(true)
				for campo: int in {"e": [Simulacion.EDIFICIO_TIPO, Simulacion.EDIFICIO_EN_OBRA], "p": [],
						"u": [Simulacion.UNIDAD_CLASE, Simulacion.UNIDAD_RANGO, Simulacion.UNIDAD_OFICIO, Simulacion.UNIDAD_ESPIA]}[clase]:
					que.append(f[campo])
			if vistos.has(que):
				continue
			vistos[que] = true
			await _elegir(clase, f[1])
			paneles.append([clase, f[1], ""])
			for lista: String in PanelInterfaz.LISTAS:
				if i.panel.acciones.has(PanelInterfaz.LISTAS[lista]):
					paneles.append([clase, f[1], lista])
	var mal := {}
	var cuantas := 0
	for c: Array in paneles:
		for van: Array in [[TecladoInterfaz.TECLAS.values() + OTRAS, false], [TecladoInterfaz.DE_LA_CAMARA.values(), true]]:
			for t: Key in van[0]:
				if i.indice.id_de(c[0], c[1]) == 0:
					break
				if i.eleccion.ids != [i.indice.id_de(c[0], c[1])] or i.eleccion.clase != c[0]:
					await _elegir(c[0], c[1])
				if i.panel.submenu != c[2]:
					i.panel.submenu = c[2]
					i.panel.armar()
				var ordenes: int = i._ordenes
				await _tecla(t, van[1])
				cuantas += 1
				var que := "%s%s en %s%s" % ["Ctrl+" if van[1] else "", OS.get_keycode_string(t), i.nombre_de(i.indice.id_de(c[0], c[1])) if i.indice.id_de(c[0], c[1]) else str(c), ", con «%s»" % c[2] if c[2] else ""]
				if c[2] and i._ordenes != ordenes and not t in [KEY_EQUAL, KEY_MINUS, KEY_ENTER, KEY_KP_ENTER]:
					mal[que + ": da una orden que no se ve"] = true
				if i.panel.submenu and not i.panel.visible:
					mal[que + ": queda una lista que no se ve"] = true
				for k in 6:                    # cada Esc, algo que se veía
					var hay := _capas()
					if not hay:
						break
					await m._esc()
					if _capas() >= hay:
						mal["%s: Esc no cierra nada (%d abiertas)" % [que, hay]] = true
						i.menu.cerrar()
						i.reportes.cerrar()
						i.panel.submenu = ""
						break
				if i.menu.visible:
					i.menu.cerrar()
				if p.velocidad:
					p.poner_velocidad(0)
	m.comprobar(mal.is_empty() and paneles.size() > 30, "%d teclas en %d paneles y listas, en el modo moderno: ninguna deja nada a medias%s" % [cuantas, paneles.size(), "" if mal.is_empty() else ". %d sí, como:\n      %s" % [mal.size(), "\n      ".join(mal.keys().slice(0, 30))]])
