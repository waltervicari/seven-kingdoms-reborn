# De qué etnia es cada persona, escrito con la palabra del pueblo, en la ficha de una unidad y en toda lista de gente (interfaz/gente.gd). En los nueve idiomas, y que
# se lea entero en 720, 900 y 1080. Lo que da el puente se compara con el 2D en prueba_paneles, de sk.
# La corre probar_mouse.gd con --prueba=paneles --solo=etnia: ./sk probar paneles3d. GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

const TAMANOS := [Vector2i(1280, 720), Vector2i(1600, 900), Vector2i(1920, 1080)]
const POSADA := 3

var m                          # probar_mouse.gd
var p: Partida3D
var i: Interfaz3D
var sim: Simulacion

var _falta := {}               # «dónde: qué» -> en qué idiomas y tamaños
var _miradas := {}             # qué clase de lista -> cuánta gente
var _donde := ""


func _init(probador: Node) -> void:
	m = probador
	p = m.p
	i = m.i
	sim = m.sim


func correr() -> void:
	await m.con_tamano()
	await _mandar_a_entrenar()
	p.set_process(false)       # el mundo, quieto: sólo la interfaz
	p.get_viewport().disable_3d = true
	var idioma := i.idioma
	for tamano: Vector2i in TAMANOS:
		p.get_window().size = tamano
		await m._cuadros(3)
		for codigo: String in MenuInterfaz.IDIOMAS:
			i.poner_idioma(codigo, false)
			_donde = "%s a %d" % [codigo, tamano.y]
			await _herederos()
			await _unidades()
			await _varias()
			await _edificios()
			await _barcos()
			await _se_entrena()
			i.eleccion.vaciar()
			_en_los_reportes()
			if tamano == TAMANOS[0]:      # la columna mide lo mismo en los tres: cambia la escala
				await _peores()
	i.poner_idioma(idioma, false)
	for que: String in ["una unidad propia", "una ajena", "un rey ajeno", "varias unidades", "la posada", "el que manda", "un trabajador", "un soldado", "los de un edificio", "los espías",
			"un pasajero", "los de un barco", "un heredero", "el que se entrena", "un retrato del reporte militar", "cualquiera en una posada", "cualquiera en la ficha", "cualquiera en un edificio", "cuatro etnias juntas"]:
		if not _miradas.has(que):
			_falta["no se miró %s" % que] = [""]
	var dice := _falta.keys().map(func(que: String) -> String: return "%s (%s)" % [que, ", ".join(_falta[que].slice(0, 6))])
	m.comprobar(_falta.is_empty(), "la etnia está escrita, y se lee entera, en %s" % ", ".join(_miradas.keys().map(func(que: String) -> String: return "%s (%d)" % [que, _miradas[que]]))
			if _falta.is_empty() else "%d cosas sin la etnia, o que no se leen: %s" % [_falta.size(), "; ".join(dice.slice(0, 14))])


func _mal(que: String) -> void:
	var l: Array = _falta.get_or_add(que, [])
	if not _donde in l:
		l.append(_donde)


func _ver(id: int, clase: String) -> void:
	i.eleccion.elegir(clase, [id] as Array[int])
	await _armar()


func _armar() -> void:
	i.panel.ensuciar()
	for k in 3:
		i.dibujar(PanelInterfaz.CADA)
		await m._cuadros(1)


## Que "donde" diga esa etnia y, además, eso otro. De varios, con la palabra del pueblo.
func _dice(que: String, texto: String, raza: int, ademas := "", varios := false) -> void:
	_miradas[que] = _miradas.get(que, 0) + 1
	var z := sim.nombre("z", raza) if varios else sim.texto("persona%d" % raza)
	if z == "" or not z in texto or not ademas in texto:
		_mal("%s: «%s» no dice «%s» y «%s»" % [que, texto.replace("\n", " / "), z, ademas])


## Un letrero, o el texto de un botón: con sus renglones, sin partir ninguna palabra ni salirse del botón.
func _entero(que: String, l: Label) -> void:
	var ancho := func(s: String) -> float: return l.get_theme_font("font").get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, l.get_theme_font_size("font_size")).x
	var largo := 0.0
	for s in l.text.replace("\n", " ").split(" ") if l.autowrap_mode != TextServer.AUTOWRAP_OFF else PackedStringArray([l.text]):
		largo = maxf(largo, ancho.call(s))
	var b: Node = l.get_parent()
	while b and not b is BotonInterfaz:
		b = b.get_parent()
	var adentro: Control = b if b else i.panel if i.panel.is_ancestor_of(l) else i.avisos
	if not l.is_visible_in_tree() or largo > l.size.x + 1.0 or l.get_line_count() != l.get_visible_line_count() or not adentro.get_global_rect().grow(1.0).encloses(l.get_global_rect()):
		_mal("%s: «%s» no se lee entero" % [que, l.text.replace("\n", " / ")])


func _pieza(nombre: String) -> Control:
	return i.panel.find_child(nombre, true, false)


func _unidades() -> void:
	var vistas := {}           # una de cada etnia, oficio y rango, propia y ajena
	for u: PackedInt32Array in m.filas(sim.unidades(), Simulacion.UNIDAD_CAMPOS):
		var propia := u[Simulacion.UNIDAD_PROPIA]
		var clase := [propia, u[Simulacion.UNIDAD_RAZA], sim.nombre("k", u[Simulacion.UNIDAD_RECNO])]
		if char(u[Simulacion.UNIDAD_CLASE]) != "H" or vistas.has(clase) or not i.indice.esta(u[Simulacion.UNIDAD_ID]):
			continue
		vistas[clase] = true
		await _ver(u[Simulacion.UNIDAD_ID], "u")
		var que: String = "una unidad propia" if propia else "un rey ajeno" if u[Simulacion.UNIDAD_RANGO] == 2 else "una ajena"
		var e := i.panel.find_children("*", "EncabezadoInterfaz", true, false)[0] as EncabezadoInterfaz
		_dice(que, e._que.text, u[Simulacion.UNIDAD_RAZA], clase[2])
		_entero(que, e._que)


func _varias() -> void:
	var ids: Array[int] = []
	var hay := {}
	for u: PackedInt32Array in m._de_clase("H"):
		ids.append(u[Simulacion.UNIDAD_ID])
		hay[u[Simulacion.UNIDAD_RAZA]] = hay.get(u[Simulacion.UNIDAD_RAZA], 0) + 1
	i.eleccion.elegir("u", ids)
	await _armar()
	_cuantos("varias unidades", "etnias_elegidas", hay)


# «Normando 5 · Maya 3»
func _cuantos(que: String, nombre: String, hay: Dictionary) -> void:
	var l := _pieza(nombre) as Label
	if l == null:
		return _mal("%s: no dice cuántos hay de cada una" % que)
	for r: int in hay:
		_dice(que, l.text.replace(GenteInterfaz.JUNTO, " ") + GenteInterfaz.PUNTO, r, "%s %d%s" % [sim.nombre("z", r), hay[r], GenteInterfaz.PUNTO], true)
	if l.text:
		_entero(que, l)


func _edificios() -> void:
	var vistos := {}
	for e: PackedInt32Array in m.filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS):
		var recno := e[Simulacion.EDIFICIO_RECNO]
		var tipo := e[Simulacion.EDIFICIO_TIPO]
		var gente: Array = m.filas(sim.trabajadores(recno), Simulacion.TRABAJADOR_CAMPOS)
		var espias: Array = m.filas(sim.espias("e", recno), Simulacion.AGENTE_CAMPOS)
		if e[Simulacion.EDIFICIO_EN_OBRA] or not i.indice.esta(e[Simulacion.EDIFICIO_ID]) or (vistos.has(tipo) and (espias.is_empty() or vistos.has("espias"))) \
				or (gente.is_empty() and tipo != POSADA) or (tipo == POSADA and sim.contratables(recno).size() < 3 * Simulacion.CONTRATABLE_CAMPOS):
			continue
		vistos[tipo] = true
		await _ver(e[Simulacion.EDIFICIO_ID], "e")
		if tipo == POSADA:
			_posada(recno)
			continue
		var hay := {}
		for w: PackedInt32Array in gente:
			var raza := w[Simulacion.TRABAJADOR_RAZA]
			var cual := w[Simulacion.TRABAJADOR_CUAL]
			if raza == 0:
				continue
			if cual == 0:
				var b := _pieza("jefe") as BotonInterfaz
				_dice("el que manda", b._texto.text, raza, sim.nombre("j", recno))
				_entero("el que manda", b._texto)
				continue
			hay[raza] = hay.get(raza, 0) + 1
			if w[Simulacion.TRABAJADOR_ESPIA] == 0:
				_entero("el número de un trabajador", (_pieza("trabajador%d" % cual) as BotonInterfaz)._texto)
			_dice("un soldado" if tipo == PanelEdificio.FUERTE else "un trabajador", (_pieza("trabajador%d" % cual) as BotonInterfaz).tooltip_text, raza, sim.nombre("o", w[Simulacion.TRABAJADOR_OFICIO]))
		_cuantos("los de un edificio", "etnias_adentro", hay)
		var uno: Array = gente.filter(func(w: PackedInt32Array) -> bool: return w[Simulacion.TRABAJADOR_CUAL] > 0 and w[Simulacion.TRABAJADOR_RAZA] > 0)
		if uno:
			i.panel.trabajador = uno[0][Simulacion.TRABAJADOR_CUAL]
			await _armar()
			var l := _pieza("w_quien") as Label
			_dice("un trabajador", l.text if l else "", uno[0][Simulacion.TRABAJADOR_RAZA], sim.nombre("o", uno[0][Simulacion.TRABAJADOR_OFICIO]))
			if l:
				_entero("un trabajador", l)
		if espias:
			vistos.espias = true
			i.panel.abrir("espias")
			await _armar()
			for s: PackedInt32Array in espias:
				var b := _pieza("espia%d" % s[Simulacion.AGENTE_RECNO]) as BotonInterfaz
				_dice("los espías", b._texto.text, s[Simulacion.AGENTE_RAZA], sim.nombre("Q", s[Simulacion.AGENTE_RECNO]))
				_entero("los espías", b._texto)
			i.panel.abrir("")


func _posada(recno: int) -> void:
	var botones := _pieza("contratables").get_children().filter(func(b: Node) -> bool: return b is BotonInterfaz and b.modulate.a > 0.0)
	for c: PackedInt32Array in m.filas(sim.contratables(recno), Simulacion.CONTRATABLE_CAMPOS):
		var oficio := c[Simulacion.CONTRATABLE_OFICIO]
		var sabe := "%s %d" % [sim.nombre("h", oficio), c[Simulacion.CONTRATABLE_NIVEL]] if oficio else ""
		var suyo := botones.filter(func(b: BotonInterfaz) -> bool: return b._extra.text == TemaInterfaz.plata(c[Simulacion.CONTRATABLE_COSTO]) and GenteInterfaz.una(i, c[Simulacion.CONTRATABLE_RAZA]) in b._texto.text)
		_dice("la posada", suyo[0]._texto.text if suyo else "", c[Simulacion.CONTRATABLE_RAZA], sabe)
		if suyo:
			_entero("la posada", suyo[0]._texto)
			_entero("la posada", suyo[0]._extra)


func _barcos() -> void:
	for u: PackedInt32Array in m._de_clase("S"):
		var gente: Array = m.filas(sim.a_bordo("u", u[Simulacion.UNIDAD_RECNO]), Simulacion.ABORDO_CAMPOS)
		if gente.is_empty():
			continue
		await _ver(u[Simulacion.UNIDAD_ID], "u")
		var ayudas := _pieza("gente").get_children().map(func(b: BotonInterfaz) -> String: return b.tooltip_text)
		for b: BotonInterfaz in _pieza("gente").get_children():
			_entero("la vida de un pasajero", b._texto)
		var hay := {}
		for k in gente.size():
			var raza: int = gente[k][Simulacion.ABORDO_RAZA]
			_dice("un pasajero", ayudas[k], raza, sim.nombre("o", gente[k][Simulacion.ABORDO_OFICIO]) if gente[k][Simulacion.ABORDO_RANGO] == 0 else "")
			hay[raza] = hay.get(raza, 0) + 1
		_cuantos("los de un barco", "etnias_a_bordo", hay)


# En la partida de prueba no se entrena nadie
func _mandar_a_entrenar() -> void:
	for f: PackedInt32Array in m.filas(sim.pueblos(), Simulacion.PUEBLO_CAMPOS):
		var recno := f[Simulacion.PUEBLO_RECNO]
		for a: PackedInt32Array in m.filas(sim.acciones("p", PackedInt32Array([recno])), Simulacion.ACCION_CAMPOS):
			if a[Simulacion.ACCION_ORDEN] == Simulacion.ORDEN_ENTRENAR and a[Simulacion.ACCION_MOTIVO] == 0:
				sim.ordenar(Simulacion.ORDEN_ENTRENAR, PackedInt32Array(), a.slice(1, 6))
				for k in 200:
					await m._cuadros(1)
					var cola := sim.cola("p", recno)
					if cola and cola[Simulacion.ENCOLA_EN_MARCHA]:
						return


func _se_entrena() -> void:
	for f: PackedInt32Array in m.filas(sim.pueblos(), Simulacion.PUEBLO_CAMPOS):
		var cola := sim.cola("p", f[Simulacion.PUEBLO_RECNO])
		if cola.is_empty() or not cola[Simulacion.ENCOLA_EN_MARCHA] or not i.indice.esta(f[Simulacion.PUEBLO_ID]):
			continue
		await _ver(f[Simulacion.PUEBLO_ID], "p")
		for l: Label in i.panel.find_children("dato%d_*t" % Simulacion.ROTULO_ENTRENA, "Label", true, false):
			_dice("el que se entrena", l.text, cola[Simulacion.ENCOLA_RAZA], sim.nombre("h", cola[Simulacion.ENCOLA_TIPO]))
			_entero("el que se entrena", l)


# El reporte militar pone el retrato de cada general, y al lado, el nombre
func _en_los_reportes() -> void:
	var generales: Array = m._de_clase("H").filter(func(u: PackedInt32Array) -> bool: return u[Simulacion.UNIDAD_RANGO] == 1)
	i.reportes.abrir(Simulacion.REPORTE_MILITAR)
	var filas := sim.reporte(Simulacion.REPORTE_MILITAR, 0, 0)
	for u: PackedInt32Array in generales:
		var dibujo := u[Simulacion.UNIDAD_TIPO] * 10 + 1
		if not "t%d" % dibujo in filas:
			_mal("el reporte militar no trae el retrato de %s" % sim.nombre("u", u[Simulacion.UNIDAD_RECNO]))
		_dice("un retrato del reporte militar", i.reportes.que_es("t", dibujo), u[Simulacion.UNIDAD_RAZA], sim.texto("general"))
	i.reportes.cerrar()


# Lo que no hay en ninguna partida de prueba: las diez etnias con cada oficio, en lo más angosto que se escriben
func _peores() -> void:
	const RAZAS := 10
	const OFICIOS := 7
	var v := VBoxContainer.new()
	i._raiz.add_child(v)
	var p2 := PiezasInterfaz.new(v)
	var g := p2.fijos("g", 1)
	var de_la_posada := []
	var fichas := []
	var renglones := []
	var juntas := []
	for raza in range(1, RAZAS + 1):
		for oficio in range(0, OFICIOS + 1):
			de_la_posada.append(g.boton("c%d_%d" % [raza, oficio], {"texto": GenteInterfaz.contratable(i, raza, oficio, 100, 100), "extra": TemaInterfaz.plata(1234), "dibujo": i.panel.retrato(1), "lado": Vector2(46, 38)}))
		for oficio in range(0, OFICIOS + 2):      # los dos últimos, el general y el rey
			var que := GenteInterfaz.adentro(i, 1, raza, maxi(oficio - OFICIOS, 0), oficio)
			var e := EncabezadoInterfaz.new()
			v.add_child(e)
			e.poner("Wilhelm", que, Color.RED, i.panel.retrato(1))
			fichas.append(e)
			renglones.append(p2.texto("w%d_%d" % [raza, oficio], que))
		var c := GenteInterfaz.Cuantas.new()
		v.add_child(c)
		c.decir(GenteInterfaz.cuantos(i, range(4).map(func(k: int) -> int: return (raza + k - 1) % RAZAS + 1) + [raza, raza]))
		juntas.append(c)
	v.size.x = TemaInterfaz.CONTENIDO
	await m._cuadros(3)
	for b: BotonInterfaz in de_la_posada:
		b._achicar()
		_un_renglon("cualquiera en una posada", b._texto, 2, int(p.get_window().size.y == 720))      # ahí, antes un renglón más que una letra que no se lee
		if b._caja.get_combined_minimum_size().y > b.size.y:
			_mal("cualquiera en una posada: «%s» no entra en el alto del botón" % b._texto.text.replace("\n", " / "))
	for e: EncabezadoInterfaz in fichas:
		_un_renglon("cualquiera en la ficha", e._que, 1)
	for l: Label in renglones:
		_un_renglon("cualquiera en un edificio", l, 1)
	for c: GenteInterfaz.Cuantas in juntas:
		_miradas["cuatro etnias juntas"] = _miradas.get("cuatro etnias juntas", 0) + 1
		if c.ancho() > c.size.x or c.tooltip_text != c.text:
			_mal("cuatro etnias juntas: «%s» no entra, %.0f en %.0f" % [c.text, c.ancho(), c.size.x])
	v.queue_free()


func _un_renglon(que: String, l: Label, renglones: int, de_mas := 0) -> void:
	_miradas[que] = _miradas.get(que, 0) + 1
	var letras := l.get_theme_font("font")
	var cabe := Array(l.text.split("\n")).all(func(s: String) -> bool: return letras.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, l.get_theme_font_size("font_size")).x <= l.size.x + 1.0)
	if l.get_line_count() < renglones or l.get_line_count() > renglones + de_mas or not cabe and not de_mas:
		_mal("%s: «%s» ocupa %d renglones de %d: %s, en %.1f" % [que, l.text.replace("\n", " / "), l.get_line_count(), l.get_theme_font_size("font_size"), Array(l.text.split("\n")).map(func(s: String) -> float: return snappedf(letras.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, l.get_theme_font_size("font_size")).x, 0.1)), l.size.x])


func _herederos() -> void:
	i.eleccion.vaciar()
	i.avisos._corona_chica = false      # a los 20 segundos se achica solo
	i.avisos._corona_queda = INF
	i.avisos.ensuciar()
	await _armar()
	for h: PackedInt32Array in m.filas(sim.herederos(), Simulacion.HEREDERO_CAMPOS).slice(0, AvisosInterfaz.HEREDEROS):
		var b := i.avisos.find_child("heredero%d" % h[Simulacion.HEREDERO_RECNO], true, false) as BotonInterfaz
		_dice("un heredero", b._texto.text if b else "", h[Simulacion.HEREDERO_RAZA], sim.nombre("U", h[Simulacion.HEREDERO_RECNO]))
		if b:
			_entero("un heredero", b._texto)
