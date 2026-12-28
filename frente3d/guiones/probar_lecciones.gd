# Las lecciones, jugadas: cada una en su partida, página por página, y en cada página que pide algo se lo hace con el mouse y con los botones de los que habla.
# La 1, la 2 y la 9, enteras; de las demás, lo que mandan hacer. La usa probar_mouse.gd con --solo=lecciones:1,2,9: ./sk probar jugar3d.
# En la 13 hay que ganarles antes un pergamino a los fryhtans: lo que se hace en una sede, en la partida de ejemplo ("ejemplo").
# GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

const MINERIA := 3             # SKILL_*
const FABRICACION := 4
const ESPIONAJE := 6
const NOTICIA_TECNOLOGIA := 25  # NEWS_TECH_RESEARCHED
const EDIFICIOS := {"fábrica": 2, "posada": 3, "mercado": 4, "fuerte": 5, "mina": 6, "torre": 7, "de guerra": 8, "puerto": 9}      # FIRM_*

var m                          # probar_mouse.gd
var p: Partida3D
var i: Interfaz3D
var sim: Simulacion
var l: LeccionInterfaz
var _cual := 0
var _salen := []               # las noticias que en la lección no se veían: ver _noticias()


func _init(probador: Node) -> void:
	m = probador
	p = m.p
	i = m.i
	sim = m.sim
	l = i.leccion


func correr(cuales: String) -> void:
	await m.con_tamano()
	for cual in cuales.split(","):
		if cual == "ejemplo":              # la que ya está cargada
			await _la_sede()
			continue
		_cual = int(cual)
		await _empezar()
		await call("leccion_%d" % _cual)
		await _salir()


func _empezar() -> void:
	await m.apretar("menu", "abrir el menú")
	await m.apretar("lecciones", "las lecciones")
	await m.apretar("fila%d" % _cual, "la lección %d" % _cual)
	await m.apretar("empezar", "empezar")
	await m.apretar("si", "dejar la que estaba")
	await m.esperar(func() -> bool: return not i.menu.visible, 100, "empieza la lección %d, de %d páginas" % [_cual, l.paginas().size()])
	p.poner_velocidad(Partida3D.SIN_LIMITE)
	await _hasta(1)


## Pasa las páginas hasta ésa.
func _hasta(n: int) -> void:
	while l.pagina < n and await m.apretar("pagina_siguiente", "la página que sigue"):
		pass
	i.callar()


func _que(n: int, que: String) -> String:
	return "%d, página %d: %s" % [_cual, n, que]


## Lo que hay que hacer en esa página, y hasta cuándo se lo espera.
func _espera(n: int, que: String, condicion: Callable, pasos := 1500) -> bool:
	p.pasos_por_cuadro = 300 if pasos > 20000 else 30      # años
	var salio: bool = await m.esperar(condicion, pasos, _que(n, que))
	p.pasos_por_cuadro = 30
	return salio


func _dice(n: int, que: String, condicion: bool) -> bool:
	return m.comprobar(condicion, _que(n, que))


## El botón del que habla la página está en el panel, con el nombre que la página le da.
func _esta_su_boton(n: int) -> void:
	await m._cuadros(8)
	var nombre := l.paginas()[n - 1].get_slice("\t", 1)
	var hay := " | ".join(m._textos(i.panel))
	if not _dice(n, "el botón «%s» está en el panel" % nombre, nombre != "" and nombre in hay):
		printerr("campo ", hay.replace("\n", " "))


func _foto(n: int) -> void:
	if m.carpeta:
		await m._cuadros(4)
		await m._guardar("l%d-p%02d" % [_cual, n])


## En una lección, como en el 2D, sólo se ven las noticias importantes, y en el registro están todas. Acá tiene que haber una de cada clase.
func _noticias(n: int) -> void:
	i.avisos.ensuciar()
	await m._cuadros(4)
	var menores := _menores()
	if not _dice(n, "hay una noticia que no es importante: %s" % ", ".join(menores), menores.size() > 0):
		return
	_dice(n, "en la lección no se ve", not menores.any(func(que: String) -> bool: return que in m._textos(i.avisos)))
	await _foto(n)
	await m.apretar("noticias", _que(n, "el registro"))
	await m._cuadros(4)
	_dice(n, "y en el registro sí", menores.all(func(que: String) -> bool: return que in m._textos(i.avisos)))
	await m.apretar("noticias", _que(n, "cerrar el registro"))
	_salen = menores


# Las que se verían si no fuera una lección, y no son importantes
func _menores() -> Array:
	return m.filas(sim.noticias(), Simulacion.NOTICIA_CAMPOS).slice(0, AvisosInterfaz.NOTICIAS).filter(func(f: PackedInt32Array) -> bool:
		return f[Simulacion.NOTICIA_IMPORTANTE] == 0 and f[Simulacion.NOTICIA_DIAS] < AvisosInterfaz.DIAS).map(func(f: PackedInt32Array) -> String: return sim.nombre("n", f[Simulacion.NOTICIA_CUAL]))


# En la última no hay más páginas, y al salir la partida sigue
func _salir() -> void:
	await _hasta(l.paginas().size())
	_dice(l.pagina, "es la última, y no hay más", l.pagina == l.paginas().size() and m.buscar("pagina_siguiente").modulate.a == 0.0)
	await m.apretar("dejar_leccion", "salir de la lección")
	if _salen:
		i.avisos.ensuciar()
		await m._cuadros(4)
		_dice(l.pagina, "y al salir de la lección, las demás noticias se ven", _salen.all(func(que: String) -> bool: return que in m._textos(i.avisos)))
		_salen = []
	var pasos := p.pasos
	p.poner_velocidad(Partida3D.SIN_LIMITE)
	await m.esperar(func() -> bool: return not l.visible and p.pasos > pasos + 20, 200, "se sale de la lección %d, y la partida sigue" % _cual)


# ---------- lo que se hace en varias

func _orden(orden: int, datos := "") -> String:
	return "%d:%s" % [orden, datos]


func _recnos(filas: Array, campo: int) -> PackedInt32Array:
	return PackedInt32Array(filas.map(func(f: PackedInt32Array) -> int: return f[campo]))


func _edificios(tipo: int, en_obra := 0) -> Array:
	return m.filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS).filter(func(e: PackedInt32Array) -> bool:
		return e[Simulacion.EDIFICIO_PROPIO] == 1 and e[Simulacion.EDIFICIO_TIPO] == tipo and e[Simulacion.EDIFICIO_EN_OBRA] == en_obra)


func _trabajan(edificio: int) -> int:
	return sim.trabajadores(edificio).size() / Simulacion.TRABAJADOR_CAMPOS


func _unidad(recno: int) -> PackedInt32Array:
	var f := i.indice.fila(i.indice.id_de("u", recno))
	return i.indice.unidades.slice(f, f + Simulacion.UNIDAD_CAMPOS)


## Entrena a tantos en el pueblo, con el botón, y espera a que salgan. Devuelve quiénes son.
func _entrenar(n: int, pueblo: int, oficio: int, cuantos: int) -> PackedInt32Array:
	var son := func() -> PackedInt32Array:      # un espía no lleva oficio
		return _recnos(m._de_clase("H").filter(func(u: PackedInt32Array) -> bool: return u[Simulacion.UNIDAD_ESPIA] == 1) if oficio == ESPIONAJE else m.propias(oficio), Simulacion.UNIDAD_RECNO)
	var antes: PackedInt32Array = son.call()
	await m._tocar("p", pueblo)
	await m.apretar("entrenar", _que(n, "«Entrenar»"))
	for k in cuantos:
		await m.apretar(_orden(Simulacion.ORDEN_ENTRENAR, "%d,%d," % [pueblo, oficio]), _que(n, "un clic en el oficio suma uno"))
	await _foto(n)
	await _espera(n, "salen %d entrenados" % cuantos, func() -> bool: return son.call().size() == antes.size() + cuantos, 3000)
	return PackedInt32Array(Array(son.call()).filter(func(r: int) -> bool: return not r in antes))


## Con alguien que sabe construirlo: «Construir», el edificio, y un clic en el lugar más cercano donde quede enlazado con todo eso (["p", 3], ["e", 7]...), o en
## ese lugar. Devuelve cuál es el edificio, terminado.
func _construir(n: int, quien: int, tipo: int, unido: Array, lugar := Vector2(-1, -1)) -> int:
	var planta := i.planta_de(tipo)
	await m._pausa(true)
	await m._elegir_unidad(quien)
	if i.panel.submenu != "construir":
		await m.apretar("construir", _que(n, "«Construir»"))
	await m.apretar(_orden(Simulacion.ORDEN_CONSTRUIR, "%d,%d" % [quien, tipo]), _que(n, "qué construir"))
	_dice(n, "pide el lugar, con la planta del edificio", i.obra.activa and i.obra.planta == planta)
	if lugar.x < 0.0:
		lugar = _lugar_unido(sim.donde_construir(quien, tipo), tipo, planta, unido, m.casillero(_unidad(quien)))
		if not _dice(n, "hay un lugar donde queda enlazado", lugar.x >= 0.0):
			return 0
	await m.ir(lugar)
	await m.mover(m.en_pantalla(lugar))
	await m._cuadros(4)
	_dice(n, "ahí la planta es verde, y muestra los enlaces", i.obra.entra and not i.obra.sin_mineral and unido.all(func(u: Array) -> bool: return _enlazado(i.obra.enlaces, u)))
	await _foto(n)
	var antes := _recnos(_edificios(tipo), Simulacion.EDIFICIO_RECNO)
	await m.clic(m.en_pantalla(lugar))
	await m._pausa(false)
	p.poner_velocidad(Partida3D.SIN_LIMITE)
	var nuevo := func() -> Array: return Array(_recnos(_edificios(tipo), Simulacion.EDIFICIO_RECNO)).filter(func(r: int) -> bool: return not r in antes)
	if not await _espera(n, "se construye", func() -> bool: return nuevo.call().size() == 1, 6000):
		return 0
	return nuevo.call()[0]


func _enlazado(enlaces: PackedInt32Array, con: Array) -> bool:
	return m.filas(enlaces, Simulacion.ENLACE_CAMPOS).any(func(f: PackedInt32Array) -> bool: return char(f[Simulacion.ENLACE_CLASE]) == con[0] and f[Simulacion.ENLACE_RECNO] == con[1])


func _lugar_unido(donde: PackedByteArray, tipo: int, planta: Vector2i, unido: Array, cerca: Vector2) -> Vector2:
	var lugares := []
	for k in donde.size():
		if donde[k]:
			lugares.append(Vector2(k % Simulacion.MAPA, k / Simulacion.MAPA) + Vector2(planta) / 2.0)
	lugares.sort_custom(func(a: Vector2, b: Vector2) -> bool: return a.distance_squared_to(cerca) < b.distance_squared_to(cerca))
	for c: Vector2 in lugares:
		var e := Vector2i(c - Vector2(planta) / 2.0)
		var enlaces := sim.enlaces("f", (tipo * Mapa3D.LADO + e.y) * Mapa3D.LADO + e.x)
		if unido.all(func(u: Array) -> bool: return _enlazado(enlaces, u)):
			return c
	return Vector2(-1, -1)


# ---------- la 1, Militar

func leccion_1() -> void:
	await m._pausa(true)
	await _hasta(7)
	var casa: PackedInt32Array = m.pueblos()[0]
	await m.clic(m.en_pantalla(m.pueblo_en(casa), 0.2))
	_dice(7, "un clic en el pueblo lo elige", i.eleccion.clase == "p")
	await _hasta(9)
	await _esta_su_boton(9)
	await _foto(9)
	for k in 8:
		await m.apretar(_orden(Simulacion.ORDEN_RECLUTAR), _que(9, "reclutar"))
	await m._pausa(false)
	await _espera(10, "hay ocho campesinos afuera", func() -> bool: return m.propias(0).size() == 8, 300)
	await _hasta(14)
	await m._pausa(true)
	var recuadro := Rect2(m.de_unidad(m.propias(0)[0][Simulacion.UNIDAD_ID]), Vector2.ZERO)
	for u: PackedInt32Array in m.propias(0):
		recuadro = recuadro.expand(m.de_unidad(u[Simulacion.UNIDAD_ID]))
	recuadro = recuadro.grow(24)
	await m.arrastrar(recuadro.position, recuadro.end)
	_dice(14, "el recuadro elige a los ocho: %d" % i.eleccion.ids.size(), i.eleccion.clase == "u" and i.eleccion.ids.size() == 8)
	await _hasta(15)
	var fuerte: int = m.fuertes()[0][Simulacion.EDIFICIO_RECNO]
	var adentro := _trabajan(fuerte)       # el rey también cuenta
	await m.clic(await m._al_edificio(fuerte), MOUSE_BUTTON_RIGHT)
	await m._pausa(false)
	await _espera(15, "el clic derecho en el fuerte los manda a entrenarse", func() -> bool: return _trabajan(fuerte) == adentro + 8)
	await _hasta(18)
	await m._pausa(true)
	await m._tocar("e", fuerte)
	_dice(18, "un clic en el fuerte muestra quiénes están", i.panel.visible and m.buscar("trabajador8") != null)
	await _foto(18)
	await _hasta(21)
	await _esta_su_boton(21)
	await m.apretar(_orden(Simulacion.ORDEN_PATRULLAR), _que(21, "salir a patrullar"))
	await m._pausa(false)
	await _espera(22, "sale la tropa con el rey, y queda elegida", func() -> bool: return _trabajan(fuerte) == 0 and i.eleccion.clase == "u" and i.eleccion.ids.size() == adentro + 8, 300)
	await m._pausa(true)
	var tropa := i.eleccion.ids.duplicate()
	tropa.sort()
	await _hasta(23)
	await m._tocar("p", casa[Simulacion.PUEBLO_RECNO])
	_dice(23, "con un clic en el pueblo, la tropa ya no está elegida", i.eleccion.clase == "p")
	await _hasta(24)
	var son := func() -> bool:
		var ids := i.eleccion.ids.duplicate()
		ids.sort()
		return i.eleccion.clase == "u" and ids == tropa
	var uno := await _suelto(tropa)
	await m.doble_clic(m.de_unidad(uno))
	_dice(24, "dos clics en un soldado eligen a toda su tropa: %d" % tropa.size(), son.call())
	await _foto(24)
	await _hasta(26)
	uno = await _suelto(tropa)
	await m.clic(m.de_unidad(uno))
	_dice(26, "y uno, sólo a él", i.eleccion.ids == [uno])
	await m.mayus(true)
	await m.doble_clic(m.de_unidad(uno))
	await m.mayus(false)
	_dice(26, "con Mayúsculas también vuelve toda", son.call())
	await _hasta(27)
	var guia := i.indice.recno(i.eleccion.ids[0])
	var adonde: Vector2 = m.casillero(_unidad(guia)) + Vector2(0, 5)
	await m.clic(m.en_pantalla(adonde), MOUSE_BUTTON_RIGHT)
	await m._pausa(false)
	await _espera(27, "el clic derecho en el suelo la mueve", func() -> bool: return m.casillero(_unidad(guia)).distance_to(adonde) < 2.5)
	await _hasta(30)
	await _esta_su_boton(30)
	await m.apretar(_orden(Simulacion.ORDEN_VOLVER_AL_FUERTE), _que(30, "volver al fuerte"))
	await _espera(30, "y vuelve", func() -> bool: return _trabajan(fuerte) == adentro + 8, 3000)


# De esos, uno al que no tape otro: el clic en él es de él
func _suelto(de: Array) -> int:
	await m.ir(m.casillero(_unidad(i.indice.recno(de[0]))))
	for id: int in de:
		if i.eleccion.que_hay(m.de_unidad(id)) == id and not i.sim.nombre("k", i.indice.recno(id)).is_empty():
			return id
	m.comprobar(false, "hay uno de la tropa a la vista")
	return de[0]


# ---------- la 2, Economía básica

func leccion_2() -> void:
	var casa: PackedInt32Array = m.pueblos()[0]
	var pueblo := casa[Simulacion.PUEBLO_RECNO]
	await _hasta(3)
	var sitios: Array = m.filas(sim.sitios(), Simulacion.SITIO_CAMPOS).filter(func(s: PackedInt32Array) -> bool: return s[Simulacion.SITIO_TIPO] == 1)
	sitios.sort_custom(func(a: PackedInt32Array, b: PackedInt32Array) -> bool:
		return Vector2(a[Simulacion.SITIO_X], a[Simulacion.SITIO_Y]).distance_to(m.pueblo_en(casa)) < Vector2(b[Simulacion.SITIO_X], b[Simulacion.SITIO_Y]).distance_to(m.pueblo_en(casa)))
	var sitio: PackedInt32Array = sitios[0]
	await m._tocar("s", sitio[Simulacion.SITIO_RECNO])
	await m._cuadros(8)
	_dice(3, "un clic dice qué mineral es y cuánto hay: %s" % " ".join(m._textos(i.panel)), " ".join(m._textos(i.panel)).replace(".", "").contains(str(sitio[Simulacion.SITIO_RESERVA])))
	await _foto(3)
	await _hasta(5)
	await m._tocar("p", pueblo)
	await _esta_su_boton(5)
	await _hasta(6)
	var mineros := await _entrenar(6, pueblo, MINERIA, 2)
	await _hasta(7)
	await m._elegir_unidad(mineros[0])
	await _esta_su_boton(7)
	await _hasta(8)
	await m.apretar("construir", _que(8, "«Construir»"))
	await m._cuadros(8)
	_dice(8, "un minero sólo sabe hacer minas", i.panel.acciones[Simulacion.ORDEN_CONSTRUIR].size() == 1)
	await _foto(8)
	await _hasta(10)
	await m.apretar(_orden(Simulacion.ORDEN_CONSTRUIR, "%d,%d" % [mineros[0], EDIFICIOS["mina"]]), _que(10, "una mina"))
	await m.ir(m.pueblo_en(casa))
	await m.mover(m.en_pantalla(m.pueblo_en(casa)))
	await m._cuadros(4)
	_dice(10, "encima del pueblo la planta es roja", i.obra.activa and not i.obra.entra)
	await _foto(10)
	await m.clic(m.en_pantalla(m.pueblo_en(casa)), MOUSE_BUTTON_RIGHT)
	await _hasta(11)
	var mina := await _construir(11, mineros[0], EDIFICIOS["mina"], [["p", pueblo]], Vector2(sitio[Simulacion.SITIO_X], sitio[Simulacion.SITIO_Y]) + Vector2(0.5, 0.5))
	if not mina:
		return
	await _hasta(12)
	await m._elegir_unidad(mineros[1])
	await m.clic(await m._al_edificio(mina), MOUSE_BUTTON_RIGHT)
	await _espera(12, "el otro minero entra con el clic derecho", func() -> bool: return i.indice.id_de("u", mineros[1]) == 0)
	await _hasta(13)
	await _espera(13, "y se llena con campesinos del pueblo", func() -> bool: return _trabajan(mina) == 8, 4000)
	await _hasta(17)
	var obreros := await _entrenar(17, pueblo, FABRICACION, 2)
	await _hasta(18)
	await m._elegir_unidad(obreros[0])
	await _esta_su_boton(18)
	await _hasta(19)
	await m.apretar("construir", _que(19, "«Construir»"))
	await m._cuadros(8)
	_dice(19, "sabe hacer fábricas y fábricas de guerra", i.panel.acciones[Simulacion.ORDEN_CONSTRUIR].map(func(f: PackedInt32Array) -> int: return f[Simulacion.ACCION_DATO2]) == [EDIFICIOS["fábrica"], EDIFICIOS["de guerra"]])
	await _foto(19)
	await _hasta(21)
	var fabrica := await _construir(21, obreros[0], EDIFICIOS["fábrica"], [["p", pueblo], ["e", mina]])
	if not fabrica:
		return
	await _hasta(24)
	await m._elegir_unidad(obreros[1])
	await m.clic(await m._al_edificio(fabrica), MOUSE_BUTTON_RIGHT)
	await _espera(24, "el otro entra a la fábrica", func() -> bool: return i.indice.id_de("u", obreros[1]) == 0)
	await _hasta(25)
	await m._tocar("e", fabrica)
	var unido := func() -> int:
		for f: PackedInt32Array in m.filas(sim.enlaces("e", fabrica), Simulacion.ENLACE_CAMPOS):
			if char(f[Simulacion.ENLACE_CLASE]) == "p" and f[Simulacion.ENLACE_RECNO] == pueblo:
				return f[Simulacion.ENLACE_PRENDIDO]
		return -1
	await m._cuadros(8)
	await _foto(24)
	await m.clic(await m._nudo("enlace", pueblo, "p"))
	await _espera(25, "un clic en el enlace con el pueblo lo corta", func() -> bool: return unido.call() == 0, 60)
	await _foto(25)
	await m._cuadros(8)
	await m.clic(await m._nudo("enlace", pueblo, "p"))
	await _espera(25, "y otro lo vuelve a unir", func() -> bool: return unido.call() == 1, 60)
	await _hasta(27)
	await _esta_su_boton(27)
	await _espera(28, "la fábrica trabaja", func() -> bool: return _trabajan(fabrica) == 8 and _valor("e", fabrica, Simulacion.ROTULO_PRODUCCION) > 0, 6000)
	await _hasta(30)
	var constructores := await _entrenar(30, pueblo, m.CONSTRUCCION, 1)
	await _hasta(31)
	await m._elegir_unidad(constructores[0])
	await _esta_su_boton(31)
	await _hasta(34)
	var mercado := await _construir(34, constructores[0], EDIFICIOS["mercado"], [["p", pueblo], ["e", fabrica]])
	if not mercado:
		return
	await _hasta(36)
	await _espera(36, "llega lo que hace la fábrica", func() -> bool: return m.filas(sim.datos("e", mercado), Simulacion.DATO_CAMPOS).any(
			func(d: PackedInt32Array) -> bool: return d[Simulacion.DATO_CUAL] == Simulacion.ROTULO_BIEN and d[Simulacion.DATO_VALOR] > 0), 6000)
	await _hasta(37)
	var fuerte: int = m.fuertes()[0][Simulacion.EDIFICIO_RECNO]
	await m._elegir_unidad(constructores[0])
	await m.clic(await m._al_edificio(fuerte), MOUSE_BUTTON_RIGHT)
	await _espera(37, "el constructor entra al fuerte", func() -> bool: return i.indice.id_de("u", constructores[0]) == 0)
	await _hasta(38)
	await m._tocar("e", fuerte)
	await _foto(38)
	await m.apretar(_orden(Simulacion.ORDEN_SACAR_CONSTRUCTOR), _que(38, "hacerlo salir"))
	await _espera(38, "y sale", func() -> bool: return m.propias(m.CONSTRUCCION).size() == 1, 60)
	await _hasta(39)
	await m._tocar("e", mercado)
	await _espera(39, "el mercado vende", func() -> bool: return _valor("e", mercado, Simulacion.ROTULO_INGRESO) > 0, 4000)
	await _foto(39)
	await _hasta(43)
	await m._tocar("p", pueblo)
	await _esta_su_boton(43)
	var caja := func() -> int: return sim.reinos()[i.indice.propio + Simulacion.REINO_CAJA]
	await m._pausa(true)
	var habia: int = caja.call()
	await m.apretar(_orden(Simulacion.ORDEN_COBRAR_IMPUESTO), _que(43, "cobrar impuestos"))
	await m._cuadros(4)
	_dice(44, "entran $%d" % (caja.call() - habia), caja.call() > habia)
	await m._pausa(false)
	var automatico := func() -> int: return i.panel.acciones[Simulacion.ORDEN_IMPUESTO_AUTOMATICO][0][Simulacion.ACCION_VALOR]
	for n: int in [45, 46]:
		await _hasta(n)
		await m.apretar("impuesto", _que(n, "«Automático»"))
		await _foto(n)
		await m.apretar("auto%d_%d" % [pueblo if n == 45 else 0, 70 if n == 45 else 80], _que(n, "con cuánta lealtad se cobra"))
		await m._cuadros(12)
		_dice(n, "queda en %d" % automatico.call(), automatico.call() == (70 if n == 45 else 80))


## Los que caminan son difíciles de tocar: en pausa, y después sigue.
func _elegir(recno: int) -> void:
	await m._pausa(true)
	await m._elegir_unidad(recno)


func _seguir() -> void:
	await m._pausa(false)
	p.poner_velocidad(Partida3D.SIN_LIMITE)


func _valor(clase: String, recno: int, rotulo: int) -> int:
	for f: PackedInt32Array in m.filas(sim.datos(clase, recno), Simulacion.DATO_CAMPOS):
		if f[Simulacion.DATO_CUAL] == rotulo:
			return f[Simulacion.DATO_VALOR]
	return 0


# ---------- la 9, Armas

func leccion_9() -> void:
	const CATAPULTA := 9            # UNIT_*
	const LANZALLAMAS := 11
	const PUERCOESPIN := 13
	const MONTON := 10
	var guerra := EDIFICIOS["de guerra"] as int
	# en la partida de esta lección todavía no se inventó ninguna: primero lo de la 8, en sus dos torres. Un puercoespín pide un lanzallamas II, y ése una catapulta II
	for arma: int in [CATAPULTA, LANZALLAMAS, PUERCOESPIN]:
		await _investigar(1, _edificios(EDIFICIOS["torre"])[0][Simulacion.EDIFICIO_RECNO], arma)
	await _hasta(2)
	var casa: PackedInt32Array = _el_mas_poblado()
	var pueblo := casa[Simulacion.PUEBLO_RECNO]
	var obrero := (await _entrenar(2, pueblo, FABRICACION, 1))[0]
	var taller := await _construir(2, obrero, guerra, [["p", pueblo]])
	if not taller:
		return
	await _hasta(3)
	await m._tocar("e", taller)
	await _espera(3, "ya se sabe hacer una catapulta y un puercoespín", func() -> bool:
		return [CATAPULTA, PUERCOESPIN].all(func(arma: int) -> bool: return sim.puedo(Simulacion.ORDEN_FABRICAR, PackedInt32Array(), PackedInt32Array([taller, arma, 1])) == 0), 200000)
	await _esta_su_boton(3)
	await _foto(3)
	await m.apretar("fabricar", _que(3, "«Fabricar un arma»"))
	await _hasta(4)
	await m._cuadros(8)
	var arma := func(cual: int) -> String: return _orden(Simulacion.ORDEN_FABRICAR, "%d,%d," % [taller, cual])
	var son := func(cual: int) -> PackedInt32Array:
		return _recnos(m._de_clase("W").filter(func(u: PackedInt32Array) -> bool: return u[Simulacion.UNIDAD_TIPO] == cual), Simulacion.UNIDAD_RECNO)
	await _foto(4)
	await m.apretar(arma.call(CATAPULTA), _que(4, "un clic en su nombre"))
	await _espera(4, "la catapulta sale apenas está lista", func() -> bool: return son.call(CATAPULTA).size() == 1, 12000)
	await _hasta(6)
	await m._pausa(true)
	var encola := func() -> int:
		var n := 0
		for f: PackedInt32Array in m.filas(sim.cola("e", taller), Simulacion.ENCOLA_CAMPOS):
			n += int(f[Simulacion.ENCOLA_TIPO] == PUERCOESPIN)
		return n
	for k in 3:
		await m.apretar(arma.call(PUERCOESPIN), _que(6, "cada clic suma uno"))
	await m._cuadros(12)
	await _foto(6)
	_dice(6, "tres clics, tres en la cola: %d" % encola.call(), encola.call() == 3)
	await m.apretar(arma.call(PUERCOESPIN), _que(6, "el derecho saca"), MOUSE_BUTTON_RIGHT)
	await m._cuadros(8)
	_dice(6, "el clic derecho saca uno", encola.call() == 2)
	await m.mayus(true)
	await m.apretar(arma.call(PUERCOESPIN), _que(6, "de a varios"))
	await m._cuadros(8)
	_dice(6, "con Mayúsculas son diez: %d" % encola.call(), encola.call() == 2 + MONTON)
	await m.apretar(arma.call(PUERCOESPIN), _que(6, "de a varios"), MOUSE_BUTTON_RIGHT)
	await m._cuadros(8)
	_dice(6, "y también las saca", encola.call() == 2)
	await m.mayus(false)
	await m._pausa(false)
	p.poner_velocidad(Partida3D.SIN_LIMITE)
	await _espera(7, "salen los dos", func() -> bool: return son.call(PUERCOESPIN).size() == 2, 12000)
	await _hasta(11)

	# juntos en un lugar libre, y la catapulta a tiro
	await m._pausa(true)
	var carros: PackedInt32Array = son.call(PUERCOESPIN)
	var catapulta: int = son.call(CATAPULTA)[0]
	await m._elegir_unidad(carros[0])
	await m.mayus(true)
	await m.clic(m.de_unidad(i.indice.id_de("u", carros[1])))
	await m.mayus(false)
	_dice(11, "con Mayúsculas se suma el otro", i.eleccion.ids.size() == 2)
	var campo := _campo_libre(m.casillero(_unidad(carros[0])))
	await m.ir(campo)
	await m.clic(m.en_pantalla(campo), MOUSE_BUTTON_RIGHT)
	await m._pausa(false)
	p.poner_velocidad(Partida3D.SIN_LIMITE)
	var parados := func() -> bool: return Array(carros).all(func(r: int) -> bool: return _unidad(r)[Simulacion.UNIDAD_ACCION] == 1 and m.casillero(_unidad(r)).distance_to(campo) < 5.0)
	var separados := func() -> int:
		var d := ((m.casillero(_unidad(carros[0])) - m.casillero(_unidad(carros[1]))) as Vector2).abs()
		return int(maxf(d.x, d.y))
	await _espera(11, "van para ahí", parados, 6000)
	if separados.call() > 2:               # CHAIN_TRIGGER_RANGE: el fuego de uno enciende al otro
		await m._elegir_unidad(carros[1])
		await m.clic(m.en_pantalla(m.casillero(_unidad(carros[0])) + Vector2(1, 1)), MOUSE_BUTTON_RIGHT)
		await _espera(11, "y se arrima al otro", func() -> bool: return parados.call() and separados.call() <= 2)
	await _hasta(12)
	await m._pausa(true)
	await m._elegir_unidad(catapulta)
	await m.ir(campo)
	var blanco := i.indice.id_de("u", carros[0])
	await m.mover(m.de_unidad(blanco))
	await m._cuadros(3)
	_dice(12, "sin Mayúsculas, sobre uno propio no hay nada que atacar", i.eleccion.sobre == blanco and i.eleccion.orden != Simulacion.ORDEN_ATACAR_UNIDAD)
	await m.mayus(true)
	await m._cuadros(3)
	_dice(12, "con Mayúsculas, el cursor dice atacar", i.eleccion.orden == Simulacion.ORDEN_ATACAR_UNIDAD)
	await _foto(12)
	await m.clic(m.de_unidad(blanco), MOUSE_BUTTON_RIGHT)
	await m.mayus(false)
	_dice(12, "y la orden es ésa", "atacar_unidad" in sim.grabacion())
	await m._pausa(false)
	await _espera(12, "la catapulta lo hace estallar", func() -> bool: return i.indice.id_de("u", carros[0]) == 0, 4000)
	await _foto(13)
	await _hasta(13)
	await _espera(13, "y al que estaba al lado también", func() -> bool: return i.indice.id_de("u", carros[1]) == 0, 600)
	_dice(13, "la catapulta sigue ahí", i.indice.id_de("u", catapulta) != 0)


## En esa torre, «Investigar» y esa arma, cuando se pueda: con el clic derecho, en todas las torres.
func _investigar(n: int, torre: int, arma: int) -> void:
	await m._tocar("e", torre)
	var cual := func() -> int:
		for f: PackedInt32Array in i.panel.acciones.get(Simulacion.ORDEN_INVESTIGAR, []):
			if sim.nombre("i", f[Simulacion.ACCION_DATO2]).begins_with(sim.nombre("a", arma)):
				return f[Simulacion.ACCION_DATO2]
		return 0
	await _espera(n, "ya se puede investigar: %s" % sim.nombre("a", arma), func() -> bool: return cual.call() > 0, 200000)
	if i.panel.submenu != "investigar":
		await m.apretar("investigar", _que(n, "«Investigar»"))
	await m._cuadros(8)
	await _foto(n)
	await m.apretar(_orden(Simulacion.ORDEN_INVESTIGAR, "%d,%d" % [torre, cual.call()]), _que(n, "en todas"), MOUSE_BUTTON_RIGHT)
	await m._cuadros(12)
	_dice(n, "la torre investiga: %s" % sim.nombre("i", cual.call()), m.filas(sim.datos("e", torre), Simulacion.DATO_CAMPOS).any(
			func(d: PackedInt32Array) -> bool: return d[Simulacion.DATO_CUAL] == Simulacion.ROTULO_INVESTIGA and d[Simulacion.DATO_DE] == cual.call()))


func _el_mas_poblado() -> PackedInt32Array:
	var todos: Array = m.pueblos()
	todos.sort_custom(func(a: PackedInt32Array, b: PackedInt32Array) -> bool: return a[Simulacion.PUEBLO_POBLACION] > b[Simulacion.PUEBLO_POBLACION])
	return todos[0]


## Un lugar cerca de ahí, sin nada en un cuadrado de once casilleros: por donde se camina, y lejos de lo construido.
func _campo_libre(cerca: Vector2) -> Vector2:
	var paso := sim.capa(Simulacion.CAPA_PASO)
	var ocupa: Array[Rect2i] = []
	for clase: String in ["e", "p", "s"]:
		var filas := i.indice.filas(clase)
		for k in range(0, filas.size(), {"e": Simulacion.EDIFICIO_CAMPOS, "p": Simulacion.PUEBLO_CAMPOS, "s": Simulacion.SITIO_CAMPOS}[clase]):
			ocupa.append(i.indice.huella(filas[k]))
	for lejos in range(8, 40):
		for vuelta in 16:
			var c := Vector2i((cerca + Vector2.from_angle(vuelta * TAU / 16.0) * lejos).round())
			var cuadro := Rect2i(c - Vector2i.ONE * 5, Vector2i.ONE * 11)
			if not Rect2i(4, 4, Mapa3D.LADO - 8, Mapa3D.LADO - 8).encloses(cuadro) or ocupa.any(func(r: Rect2i) -> bool: return r.intersects(cuadro)):
				continue
			var libre := true
			for y in range(cuadro.position.y, cuadro.end.y):
				for x in range(cuadro.position.x, cuadro.end.x):
					libre = libre and paso[y * Mapa3D.LADO + x] & 1 == 1
			if libre:
				return Vector2(c) + Vector2(0.5, 0.5)
	return cerca


# ---------- la 3, Comercio

func leccion_3() -> void:
	const TRATADO := 1                 # TALK_PROPOSE_TRADE_TREATY
	const ROMPER := 4                  # TALK_END_TRADE_TREATY
	var otro := 2
	var mercados: Array = m.filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS).filter(func(e: PackedInt32Array) -> bool: return e[Simulacion.EDIFICIO_REINO] == otro and e[Simulacion.EDIFICIO_TIPO] == EDIFICIOS["mercado"])
	await _hasta(3)
	await m.apretar("reporte1", _que(3, "el ícono de los reinos"))
	await _foto(3)
	await m.clic(m._fila("r%d" % otro))
	_dice(5, "un clic en el reino lo elige", i.reportes.reino == otro)
	await m.apretar("parte_hablar", _que(5, "«Diplomacia»"))
	await _foto(5)
	var hay_tratado := func() -> bool: return sim.puedo(Simulacion.ORDEN_PROPONER, PackedInt32Array(), PackedInt32Array([otro, ROMPER, 0, 0])) == 0
	for vez in 12:                         # página 9: si dice que no, otra vez más adelante
		if hay_tratado.call():
			break
		if m.buscar("decir%d" % TRATADO) == null or (m.buscar("decir%d" % TRATADO) as Button).disabled:
			await m.esperar(func() -> bool: return m.buscar("decir%d" % TRATADO) != null, 3000, _que(6, "se lo puede volver a proponer"))
		await m.apretar("decir%d" % TRATADO, _que(6, "proponer un tratado comercial"))
		await _foto(6)
		await m.apretar("decir0", _que(6, "continuar"))
		await _espera(7, "contesta, o pasa el tiempo", func() -> bool: return hay_tratado.call() or sim.mensajes().size() > 0, 900) if vez > 3 else await m._cuadros(20)
		if sim.mensajes().size() > 0:      # página 10: puede proponerlo él
			await m._esc()
			i.avisos.ensuciar()
			await m._cuadros(4)
			await _hasta(11)
			await _foto(11)
			await m.apretar("contestar%d_1" % sim.mensajes()[Simulacion.MENSAJE_RECNO], _que(11, "«Aceptar»"))
			await m._cuadros(20)
			break
	await _espera(8, "hay tratado", hay_tratado)
	if i.reportes.visible:
		await m._esc()
	await _hasta(13)
	var mercado: int = _edificios(EDIFICIOS["mercado"])[0][Simulacion.EDIFICIO_RECNO]
	await m._tocar("e", mercado)
	await _hasta(14)
	await _esta_su_boton(14)
	var antes := _recnos(m._de_clase("C"), Simulacion.UNIDAD_RECNO)
	await m.apretar(_orden(Simulacion.ORDEN_CONTRATAR_CARAVANA), _que(14, "contratar una caravana"))
	await _espera(14, "sale", func() -> bool: return m._de_clase("C").size() == antes.size() + 1, 200)
	var caravana: int = Array(_recnos(m._de_clase("C"), Simulacion.UNIDAD_RECNO)).filter(func(r: int) -> bool: return not r in antes)[0]
	await _hasta(17)
	await _elegir(caravana)
	await _hasta(19)
	var para := func(cual: int) -> PackedInt32Array:
		for f: PackedInt32Array in m.filas(sim.paradas(caravana), Simulacion.PARADA_CAMPOS):
			if f[Simulacion.PARADA_CUAL] == cual:
				return f
		return PackedInt32Array()
	_dice(19, "la primera parada es el mercado donde se la contrató", para.call(1)[Simulacion.PARADA_EDIFICIO] == mercado)
	await _foto(19)
	await _hasta(20)
	var ajeno := 0
	for e: PackedInt32Array in mercados:
		if sim.puedo(Simulacion.ORDEN_PARADA, PackedInt32Array(), PackedInt32Array([caravana, 2, e[Simulacion.EDIFICIO_RECNO]])) == 0 and (not ajeno or not m.filas(sim.datos("e", ajeno), Simulacion.DATO_CAMPOS).any(
				func(d: PackedInt32Array) -> bool: return d[Simulacion.DATO_CUAL] == Simulacion.ROTULO_BIEN)):
			ajeno = e[Simulacion.EDIFICIO_RECNO]
	if not _dice(20, "hay un mercado de otro reino donde puede parar", ajeno > 0):
		return
	await _parada(20, caravana, 2, ajeno, para)
	await _hasta(23)
	await _que_recoja(23, caravana, 2, para)
	await _hasta(32)
	await _que_recoja(32, caravana, 1, para)
	await _hasta(36)
	await m.apretar("ver2", _que(36, "«Ver parada»"))
	await m._cuadros(8)
	var h := i.indice.huella(i.indice.id_de("e", ajeno))
	_dice(36, "la cámara va a esa parada", (Vector2(h.position) - Vector2.ONE * Mapa3D.MITAD).distance_to(p.camara.blanco) < 8.0)
	await _hasta(35)
	await m.apretar(_orden(Simulacion.ORDEN_QUITAR_PARADA, "%d,2" % caravana), _que(35, "«Quitar»"))
	await m._cuadros(8)
	_dice(35, "y queda libre", para.call(2).is_empty())
	await _hasta(41)
	await _parada(41, caravana, 1, _edificios(EDIFICIOS["mina"])[0][Simulacion.EDIFICIO_RECNO], para)
	await _hasta(42)
	var fabrica: int = _edificios(EDIFICIOS["fábrica"])[0][Simulacion.EDIFICIO_RECNO]
	await _parada(42, caravana, 2, fabrica, para)
	await _foto(42)
	await _hasta(43)
	await m._tocar("e", fabrica)
	await _esta_su_boton(43)
	await _cambiar_produccion(43, fabrica)
	await _seguir()
	await m.apretar("reporte1", _que(37, "otra vez los reinos"))
	await m.clic(m._fila("r%d" % otro))
	await m.apretar("parte_hablar", _que(37, "«Diplomacia»"))
	await m.apretar("decir%d" % ROMPER, _que(37, "romper el tratado"))
	await _espera(37, "ya no hay tratado", func() -> bool: return not hay_tratado.call(), 300)
	await m._esc()


## Con la caravana o el barco elegido: «Fijar», y un clic en ese edificio.
func _parada(n: int, quien: int, cual: int, edificio: int, para: Callable) -> void:
	await m.apretar(_orden(Simulacion.ORDEN_PARADA, "%d,%d," % [quien, cual]), _que(n, "«Fijar» la parada %d" % cual))
	await m.mover(await m._al_edificio(edificio))
	await m._cuadros(3)
	_dice(n, "el cursor dice que ahí puede parar", i.obra.activa and i.obra.entra)
	await _foto(n)
	await m.clic(await m._al_edificio(edificio))
	await m._cuadros(12)
	_dice(n, "la parada %d es %s" % [cual, sim.nombre("e", edificio)], not para.call(cual).is_empty() and para.call(cual)[Simulacion.PARADA_EDIFICIO] == edificio)


## Un clic en el bien que hay para recoger ahí.
func _que_recoja(n: int, quien: int, cual: int, para: Callable) -> void:
	var hay: int = para.call(cual)[Simulacion.PARADA_HAY]
	if not _dice(n, "ahí hay algo para recoger", hay != 0):
		return
	var bien := range(1, 7).filter(func(b: int) -> bool: return hay >> b & 1)[0] as int
	var antes: int = para.call(cual)[Simulacion.PARADA_BIENES]
	await _foto(n)
	await m.apretar(_orden(Simulacion.ORDEN_CARGAR_EN_PARADA, "%d,%d,%d" % [quien, cual, bien]), _que(n, "recoger %s" % sim.rotulo(Simulacion.ROTULO_CARGA, bien)))
	await m._cuadros(8)
	_dice(n, "cambia lo que recoge", para.call(cual)[Simulacion.PARADA_BIENES] != antes)


func _cambiar_produccion(n: int, fabrica: int) -> void:
	var hace := func() -> int:
		for d: PackedInt32Array in m.filas(sim.datos("e", fabrica), Simulacion.DATO_CAMPOS):
			if d[Simulacion.DATO_CUAL] == Simulacion.ROTULO_PRODUCE:
				return d[Simulacion.DATO_DE]
		return 0
	var otro: int = hace.call() % 3 + 1
	await m.apretar("producir", _que(n, "«Cambiar producción»"))
	await _foto(n)
	await m.apretar(_orden(Simulacion.ORDEN_PRODUCIR, "%d,%d" % [fabrica, otro]), _que(n, "otro producto"))
	await m._cuadros(8)
	_dice(n, "la fábrica hace otra cosa", hace.call() == otro)


# ---------- la 4, Lealtad y reputación

func leccion_4() -> void:
	var pueblo := _el_mas_poblado()[Simulacion.PUEBLO_RECNO]
	await _hasta(2)
	await m._tocar("p", pueblo)
	await m._cuadros(8)
	_dice(2, "se ve la lealtad de cada nacionalidad", sim.texto("lealtad") in m._textos(i.panel))
	await _foto(2)
	await _hasta(5)
	await m._pausa(true)
	for k in 6:                            # con cada uno que se va, baja
		await m.apretar(_orden(Simulacion.ORDEN_RECLUTAR), _que(5, "reclutar"))
	await _esta_su_boton(5)
	var leal := func() -> int: return m.filas(sim.razas(pueblo), Simulacion.RAZA_CAMPOS)[0][Simulacion.RAZA_LEALTAD]
	var antes: int = leal.call()
	await m.apretar(_orden(Simulacion.ORDEN_SUBVENCIONAR), _que(5, "«Subvención»"))
	await m._cuadros(8)
	_dice(5, "la lealtad sube, de %d a %d" % [antes, leal.call()], leal.call() > antes)
	await _hasta(8)
	var campesino := _gente()[0]
	await _seguir()
	await _espera(8, "su lealtad ya no es de 100", func() -> bool: return _valor("u", campesino, Simulacion.ROTULO_LEALTAD) < 90, 6000)
	await _elegir(campesino)
	await _esta_su_boton(8)
	antes = _valor("u", campesino, Simulacion.ROTULO_LEALTAD)
	await m.apretar(_orden(Simulacion.ORDEN_PREMIAR), _que(8, "«Honores»"))
	await m._cuadros(8)
	_dice(8, "es más leal", _valor("u", campesino, Simulacion.ROTULO_LEALTAD) > antes)
	await _hasta(9)
	var fuerte: int = m.fuertes()[0][Simulacion.EDIFICIO_RECNO]
	await m._tocar("e", fuerte)
	await m.apretar("trabajador1", _que(9, "uno de adentro"))
	await m._cuadros(8)
	_dice(9, "también se lo puede premiar ahí", m.buscar(_orden(Simulacion.ORDEN_PREMIAR_EN_EDIFICIO, "%d,1" % fuerte)) != null)
	await _foto(9)
	await _hasta(10)
	_dice(10, "la reputación está en la barra de arriba", str(sim.reinos()[i.indice.propio + Simulacion.REINO_REPUTACION]) in " ".join(m._textos(i.barra)))
	await _hasta(17)
	await _ascender_a_uno_de(17, fuerte)


## Las personas del jugador que están afuera.
func _gente() -> PackedInt32Array:
	return _recnos(m._de_clase("H"), Simulacion.UNIDAD_RECNO)


## Un soldado de ese fuerte sale y asciende. Devuelve quién es, y deja la partida en pausa.
func _ascender_a_uno_de(n: int, fuerte: int) -> int:
	await m._pausa(true)
	await m._tocar("e", fuerte)
	if i.panel.trabajador != 1:
		await m.apretar("trabajador1", _que(n, "un soldado"))
	var antes := _gente()
	await m.apretar(_orden(Simulacion.ORDEN_SACAR_TRABAJADOR, "%d,1" % fuerte), _que(n, "«Hacer salir»"))
	await m._cuadros(8)
	var salio := Array(_gente()).filter(func(r: int) -> bool: return not r in antes)
	if not _dice(n, "sale", salio.size() == 1):
		return 0
	var recno: int = salio[0]
	await m._elegir_unidad(recno)
	await _esta_su_boton(n)
	await _foto(n)
	await m.apretar(_orden(Simulacion.ORDEN_ASCENDER, "%d" % recno), _que(n, "«Ascender»"))
	await m._cuadros(8)
	_dice(n, "ya es general", _unidad(recno)[Simulacion.UNIDAD_RANGO] == 1)
	return recno


# ---------- la 5, Mercenarios

func leccion_5() -> void:
	await _hasta(2)
	var pueblo := _el_mas_poblado()[Simulacion.PUEBLO_RECNO]
	var constructor := (await _entrenar(2, pueblo, m.CONSTRUCCION, 1))[0]
	var posada := await _construir(2, constructor, EDIFICIOS["posada"], [])
	if not posada:
		return
	await _hasta(3)
	await m._tocar("e", posada)
	await _espera(3, "llega alguien", func() -> bool: return sim.contratables(posada).size() > 0, 6000)
	await _hasta(5)
	await _foto(5)
	var antes := _gente().size()
	await m.apretar(_orden(Simulacion.ORDEN_CONTRATAR, "%d,1" % posada), _que(5, "«Contratar» se lleva al elegido"))
	await _espera(5, "sale de la posada", func() -> bool: return _gente().size() > antes, 60)


# ---------- la 6, Espionaje

func leccion_6() -> void:
	await _hasta(2)
	var pueblo := _el_mas_poblado()[Simulacion.PUEBLO_RECNO]
	var espia := (await _entrenar(2, pueblo, ESPIONAJE, 1))[0]
	await _hasta(4)
	await _elegir(espia)
	await _foto(4)
	await m.apretar(_orden(Simulacion.ORDEN_DISFRAZAR, "0"), _que(4, "el color de los independientes"))
	await m._cuadros(12)
	_dice(4, "se viste de independiente, y sigue obedeciendo", _unidad(espia)[Simulacion.UNIDAD_REINO] == 0 and i.eleccion.recnos()[0] == espia)
	for n: int in [5, 6]:
		await _hasta(n)
		await _esta_su_boton(n)
		await _foto(n)
		await m.apretar(_orden(Simulacion.ORDEN_AVISAR_DESERCION), _que(n, "avisar o no el cambio de color"))
		await m._cuadros(12)
	await _hasta(7)
	await _esta_su_boton(7)
	var destino := _independiente_cerca(m.casillero(_unidad(espia)), func(t: PackedInt32Array) -> bool:
		return sim.puedo(Simulacion.ORDEN_ENTRAR_A_PUEBLO, PackedInt32Array([espia]), PackedInt32Array([t[Simulacion.PUEBLO_RECNO]])) == 0)
	await m.apretar(_orden(Simulacion.ORDEN_ASENTAR), _que(7, "«Asentar»"))
	await m.ir(m.pueblo_en(destino))
	await m.mover(m.en_pantalla(m.pueblo_en(destino), 0.2))
	await m._cuadros(3)
	_dice(7, "encima del pueblo, el cursor muestra que se puede meter ahí", i.obra.se_suma and i.obra.icono() == "bandera")
	await _foto(7)
	await m.clic(m.en_pantalla(m.pueblo_en(destino), 0.2))
	await _seguir()
	var alla := destino[Simulacion.PUEBLO_RECNO]
	await _espera(7, "llega y se mete en %s" % sim.nombre("p", alla), func() -> bool: return sim.espias("p", alla).size() > 0, 6000)
	await _hasta(8)
	await m._pausa(true)
	await m._tocar("p", alla)
	await _esta_su_boton(8)
	await _foto(8)
	await m.apretar("espias", _que(8, "sus opciones"))
	await _hasta(9)
	await _esta_su_boton(9)
	var hace := func() -> int: return sim.espias("p", alla)[Simulacion.AGENTE_MISION]
	var cual: int = sim.espias("p", alla)[Simulacion.AGENTE_RECNO]
	var antes: int = hace.call()
	await m._cuadros(8)
	await _foto(9)
	await m.apretar(_orden(Simulacion.ORDEN_CAMBIAR_MISION, "%d," % cual), _que(9, "de inactivo a sembrar discordia"))
	await m._cuadros(8)
	_dice(9, "cambia de tarea: %s" % sim.nombre("q", cual), hace.call() != antes)
	await _hasta(26)
	await _esta_su_boton(26)
	await m.apretar(_orden(Simulacion.ORDEN_SACAR_ESPIA, "%d," % cual), _que(26, "«Evacuar»"))
	await _espera(26, "sale del pueblo", func() -> bool: return sim.espias("p", alla).is_empty(), 60)
	await _seguir()


## El pueblo independiente más cercano que sirva.
func _independiente_cerca(de: Vector2, sirve: Callable) -> PackedInt32Array:
	var todos: Array = m.filas(sim.pueblos(), Simulacion.PUEBLO_CAMPOS).filter(func(t: PackedInt32Array) -> bool: return t[Simulacion.PUEBLO_REINO] == 0 and sirve.call(t))
	todos.sort_custom(func(a: PackedInt32Array, b: PackedInt32Array) -> bool: return m.pueblo_en(a).distance_to(de) < m.pueblo_en(b).distance_to(de))
	return todos[0]


# ---------- la 7, Capturar pueblos

func leccion_7() -> void:
	await _hasta(2)
	var casa := _el_mas_poblado()
	var destino := _independiente_cerca(m.pueblo_en(casa), func(t: PackedInt32Array) -> bool:
		return sim.razas(t[Simulacion.PUEBLO_RECNO]).size() == Simulacion.RAZA_CAMPOS and sim.razas(t[Simulacion.PUEBLO_RECNO])[Simulacion.RAZA_RAZA] == casa[Simulacion.PUEBLO_RAZA])
	var alla := destino[Simulacion.PUEBLO_RECNO]
	await m._tocar("p", alla)
	await m._cuadros(8)
	await _hasta(3)
	_dice(3, "se ve cuánto resiste cada nacionalidad", sim.texto("resistencia") in " ".join(m._textos(i.panel)))
	await _foto(3)
	await _hasta(4)
	var pasa := {}
	for k in 4:
		var e := InputEventKey.new()
		e.keycode = KEY_TAB
		e.physical_keycode = KEY_TAB
		e.pressed = true
		Input.parse_input_event(e)
		await m._cuadros(3)
		pasa[i.eleccion.recnos()[0]] = i.eleccion.clase == "p" and i.indice.reino_de(i.eleccion.ids[0]) == 0
	_dice(4, "Tab va de un pueblo independiente a otro: %s" % ", ".join(pasa.keys().map(func(r: int) -> String: return sim.nombre("p", r))), pasa.size() == 4 and not false in pasa.values())
	await _hasta(7)
	var constructor := (await _entrenar(7, casa[Simulacion.PUEBLO_RECNO], m.CONSTRUCCION, 1))[0]
	var fuerte := await _construir(7, constructor, EDIFICIOS["fuerte"], [["p", alla]])
	if not fuerte:
		return
	await _hasta(9)
	var del_rey := 0
	for e: PackedInt32Array in m.fuertes():
		var jefe: Array = m.filas(sim.trabajadores(e[Simulacion.EDIFICIO_RECNO]), Simulacion.TRABAJADOR_CAMPOS).filter(func(w: PackedInt32Array) -> bool: return w[Simulacion.TRABAJADOR_CUAL] == 0)
		if jefe.size() and jefe[0][Simulacion.TRABAJADOR_RANGO] == 2:
			del_rey = e[Simulacion.EDIFICIO_RECNO]
	var antes := _gente()
	await m._pausa(true)
	await m._tocar("e", del_rey)
	await m.apretar(_orden(Simulacion.ORDEN_PATRULLAR), _que(9, "que salga el rey con sus soldados"))
	await m._cuadros(12)
	_dice(9, "salen, y quedan elegidos: %d" % i.eleccion.ids.size(), i.eleccion.clase == "u" and _unidad(i.eleccion.recnos()[0])[Simulacion.UNIDAD_RANGO] == 2)
	await m.clic(await m._al_edificio(fuerte), MOUSE_BUTTON_RIGHT)
	await _seguir()
	await _espera(9, "entran al fuerte nuevo", func() -> bool: return m.filas(sim.trabajadores(fuerte), Simulacion.TRABAJADOR_CAMPOS).any(
			func(w: PackedInt32Array) -> bool: return w[Simulacion.TRABAJADOR_RANGO] == 2), 9000)
	await _hasta(10)
	await m._tocar("p", alla)
	await m._cuadros(12)
	_dice(11, "la resistencia baja: %s" % " ".join(m._textos(i.panel)).replace("\n", " "), "→" in " ".join(m._textos(i.panel)))
	await _foto(10)
	await _hasta(13)
	await _esta_su_boton(13)
	await m._pausa(true)
	await m.apretar(_orden(Simulacion.ORDEN_SUBVENCIONAR), _que(13, "«Subvención»"))
	await _hasta(14)
	await _seguir()
	await _espera(14, "%s es del jugador" % sim.nombre("p", alla), func() -> bool: return i.indice.es_propio(i.indice.id_de("p", alla)), 20000)
	await m._pausa(true)
	await _noticias(14)
	await _hasta(15)
	await _ascender_a_uno_de(15, fuerte)


# ---------- la 8, Investigación

func leccion_8() -> void:
	const INVESTIGACION := 5           # SKILL_RESEARCH
	const CATAPULTA := 9
	await _hasta(2)
	var pueblo := _el_mas_poblado()[Simulacion.PUEBLO_RECNO]
	await m._tocar("p", pueblo)
	await _esta_su_boton(2)
	var cientifico := (await _entrenar(2, pueblo, INVESTIGACION, 1))[0]
	await _hasta(3)
	var torre := await _construir(3, cientifico, EDIFICIOS["torre"], [["p", pueblo]])
	if not torre:
		return
	await _hasta(4)
	await _espera(4, "se queda adentro, y vienen campesinos", func() -> bool: return _trabajan(torre) == 8, 6000)
	await _hasta(5)
	await m._tocar("e", torre)
	await _esta_su_boton(5)
	await _hasta(7)
	await _investigar(7, torre, CATAPULTA)
	await _hasta(9)
	await _espera(9, "avisa cuando la termina, y sigue con la que viene", func() -> bool: return m.filas(sim.noticias(), Simulacion.NOTICIA_CAMPOS).any(
			func(f: PackedInt32Array) -> bool: return f[Simulacion.NOTICIA_TIPO] == NOTICIA_TECNOLOGIA), 60000)
	i.avisos.ensuciar()
	await m._cuadros(4)
	await _foto(9)
	await _hasta(12)
	await m.apretar("reporte6", _que(12, "el ícono de la tecnología"))
	await m._cuadros(8)
	_dice(12, "se abre el informe", i.reportes.cual == 6)
	await _foto(12)
	await m._esc()


# ---------- la 10, Barcos

func leccion_10() -> void:
	const TRANSPORTE := 15             # UNIT_TRANSPORT
	await _hasta(1)
	var lugar := _pueblo_de_la_costa()
	var pueblo := lugar[Simulacion.PUEBLO_RECNO]
	var constructor := (await _entrenar(1, pueblo, m.CONSTRUCCION, 1))[0]
	var puerto := await _construir(1, constructor, EDIFICIOS["puerto"], [])
	if not puerto:
		return
	await _hasta(2)
	await m._tocar("e", puerto)
	await _esta_su_boton(2)
	await m.apretar("fabricar", _que(2, "«Construir un barco»"))
	await _hasta(4)
	await m.apretar(_orden(Simulacion.ORDEN_FABRICAR, "%d,%d," % [puerto, TRANSPORTE]), _que(4, "el transporte"))
	await _espera(5, "queda en el puerto", func() -> bool: return sim.a_bordo("e", puerto).size() > 0, 9000)
	await _hasta(6)
	await m._cuadros(12)
	if i.panel.submenu:
		await m.apretar("volver", _que(6, "volver"))
	await _esta_su_boton(6)
	await _foto(6)
	var barco := sim.a_bordo("e", puerto)[Simulacion.ABORDO_RECNO]
	await m._pausa(true)
	await m.apretar(_orden(Simulacion.ORDEN_ZARPAR, "%d,%d" % [puerto, barco]), _que(6, "«Zarpar»"))
	await m._cuadros(12)
	_dice(7, "aparece afuera", i.indice.id_de("u", barco) != 0)
	await _hasta(9)
	await m._tocar("p", pueblo)
	for k in 3:
		await m.apretar(_orden(Simulacion.ORDEN_RECLUTAR), _que(9, "reclutar"))
	await m._cuadros(12)
	var van := _gente_cerca(m.pueblo_en(lugar), 3)
	await m._elegir_unidad(van[0])
	await m.mayus(true)
	for k in range(1, 3):
		await m.clic(m.de_unidad(i.indice.id_de("u", van[k])))
	await m.mayus(false)
	_dice(9, "tres elegidos", i.eleccion.ids.size() == 3)
	await m.ir(m.casillero(_unidad(barco)))
	await m.clic(m.de_unidad(i.indice.id_de("u", barco)), MOUSE_BUTTON_RIGHT)
	await _seguir()
	var a_bordo := func() -> int: return sim.a_bordo("u", barco).size() / Simulacion.ABORDO_CAMPOS
	await _espera(10, "suben los tres", func() -> bool: return a_bordo.call() == 3, 6000)
	await _hasta(12)
	await _elegir(barco)
	await _foto(12)
	await m.apretar(_orden(Simulacion.ORDEN_DESEMBARCAR_A_UNO, "%d,1" % barco), _que(12, "un clic en su retrato"))
	await m._cuadros(12)
	_dice(12, "baja uno", a_bordo.call() == 2)
	await m._elegir_unidad(barco)
	await _hasta(11)
	await _esta_su_boton(11)
	await m.apretar(_orden(Simulacion.ORDEN_DESEMBARCAR), _que(11, "«Desembarcar»"))
	await m._cuadros(12)
	_dice(11, "bajan los demás, y quedan elegidos", a_bordo.call() == 0 and i.eleccion.ids.size() == 2)
	await _seguir()


## El pueblo propio con más gente entre los que tienen dónde hacer un puerto a la vuelta.
func _pueblo_de_la_costa() -> PackedInt32Array:
	var paso := sim.capa(Simulacion.CAPA_PASO)
	var mejor := PackedInt32Array()
	for t: PackedInt32Array in m.pueblos():
		var c := Vector2i(m.pueblo_en(t))
		var hay := false
		for y in range(maxi(c.y - 12, 0), mini(c.y + 12, Mapa3D.LADO)):
			for x in range(maxi(c.x - 12, 0), mini(c.x + 12, Mapa3D.LADO)):
				hay = hay or paso[y * Mapa3D.LADO + x] & 8
		if hay and (mejor.is_empty() or t[Simulacion.PUEBLO_POBLACION] > mejor[Simulacion.PUEBLO_POBLACION]):
			mejor = t
	return mejor


func _gente_cerca(de: Vector2, cuantos: int) -> PackedInt32Array:
	var todos := Array(_gente())
	todos.sort_custom(func(a: int, b: int) -> bool: return m.casillero(_unidad(a)).distance_to(de) < m.casillero(_unidad(b)).distance_to(de))
	return PackedInt32Array(todos.slice(0, cuantos))


# ---------- la 11, Comercio marítimo

func leccion_11() -> void:
	const CARABELA := 16               # UNIT_CARAVEL
	await _hasta(3)
	var puerto: int = _edificios(EDIFICIOS["puerto"])[0][Simulacion.EDIFICIO_RECNO]
	var sabe := func(que: int) -> bool: return sim.puedo(Simulacion.ORDEN_FABRICAR, PackedInt32Array(), PackedInt32Array([puerto, que, 1])) != Simulacion.MOTIVO_FALTA_TECNOLOGIA
	if not sabe.call(CARABELA):                # una carabela pide un cañón, y un cañón, una balista II
		for arma: int in [10, 12, CARABELA]:
			await _investigar(3, _edificios(EDIFICIOS["torre"])[0][Simulacion.EDIFICIO_RECNO], arma)
		await _espera(3, "ya se sabe hacer una carabela", sabe.bind(CARABELA), 200000)
	await _hasta(5)
	await m._tocar("e", puerto)
	await m.apretar("fabricar", _que(5, "un barco"))
	await m._cuadros(8)
	await m.apretar(_orden(Simulacion.ORDEN_FABRICAR, "%d,%d," % [puerto, CARABELA]), _que(5, "un barco"))
	var esta := func() -> int:
		for f: PackedInt32Array in m.filas(sim.a_bordo("e", puerto), Simulacion.ABORDO_CAMPOS):
			if f[Simulacion.ABORDO_TIPO] == CARABELA:
				return f[Simulacion.ABORDO_RECNO]
		return 0
	await _espera(5, "queda en el puerto", func() -> bool: return esta.call() > 0, 9000)
	var barco: int = esta.call()
	await m._cuadros(12)
	if i.panel.submenu:
		await m.apretar("volver", _que(5, "volver"))
	await _hasta(7)
	await m._pausa(true)
	await m.apretar(_orden(Simulacion.ORDEN_ZARPAR, "%d,%d" % [puerto, barco]), _que(7, "que salga"))
	await m._cuadros(12)
	await m._elegir_unidad(barco)
	await _hasta(10)
	_dice(10, "tiene tres paradas para fijar", i.panel.acciones[Simulacion.ORDEN_PARADA].size() == 3)
	await _foto(10)
	await _hasta(11)
	var para := func(cual: int) -> PackedInt32Array:
		for f: PackedInt32Array in m.filas(sim.paradas(barco), Simulacion.PARADA_CAMPOS):
			if f[Simulacion.PARADA_CUAL] == cual:
				return f
		return PackedInt32Array()
	await _parada(11, barco, 1, puerto, para)
	await _hasta(13)
	var ajenos: Array = m.filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS).filter(func(e: PackedInt32Array) -> bool:
		return e[Simulacion.EDIFICIO_RECNO] != puerto and sim.puedo(Simulacion.ORDEN_PARADA, PackedInt32Array(), PackedInt32Array([barco, 2, e[Simulacion.EDIFICIO_RECNO]])) == 0)
	if _dice(13, "hay otro puerto donde puede parar", ajenos.size() > 0):
		await _parada(13, barco, 2, ajenos[0][Simulacion.EDIFICIO_RECNO], para)
	for n: int in [1, 2]:                  # si no está unido a nada, como dice la página 6, no hay nada que recoger
		if para.call(n)[Simulacion.PARADA_HAY]:
			await _que_recoja(12, barco, n, para)
		else:
			_dice(12, "en la parada %d no hay nada, y lo dice" % n, sim.texto("nada_que_cargar") in m._textos(i.panel))
	var sigue := func() -> int: return i.panel.acciones[Simulacion.ORDEN_COMERCIO_AUTOMATICO][0][Simulacion.ACCION_VALOR]
	for n: int in [17, 19]:
		await _hasta(n)
		var antes: int = sigue.call()
		await _foto(n)
		await m.apretar(_orden(Simulacion.ORDEN_COMERCIO_AUTOMATICO), _que(n, "seguir o no la ruta"))
		await m._cuadros(12)
		_dice(n, "pasa de %d a %d" % [antes, sigue.call()], sigue.call() != antes)
	await _seguir()


# ---------- la 12, Fryhtans

func leccion_12() -> void:
	const GUARIDA := 10                # FIRM_MONSTER
	await _hasta(4)
	var armas: Array = m._de_clase("W")
	var cerca := func(e: PackedInt32Array) -> float: return Vector2(e[Simulacion.EDIFICIO_X1], e[Simulacion.EDIFICIO_Y1]).distance_to(m.casillero(armas[0]))
	var guaridas: Array = m.filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS).filter(func(e: PackedInt32Array) -> bool: return e[Simulacion.EDIFICIO_TIPO] == GUARIDA)
	guaridas.sort_custom(func(a: PackedInt32Array, b: PackedInt32Array) -> bool: return cerca.call(a) < cerca.call(b))
	var guarida: int = guaridas[0][Simulacion.EDIFICIO_RECNO]
	await _elegir(armas[0][Simulacion.UNIDAD_RECNO])
	await m.mover(await m._al_edificio(guarida))
	await m._cuadros(3)
	_dice(4, "sobre una guarida, el cursor dice atacar", i.eleccion.orden == Simulacion.ORDEN_ATACAR_EDIFICIO)
	await _foto(4)
	await m.clic(await m._al_edificio(guarida), MOUSE_BUTTON_RIGHT)
	await _seguir()
	var vida := func() -> int:
		var id := i.indice.id_de("e", guarida)
		return i.indice.edificios[i.indice.fila(id) + Simulacion.EDIFICIO_VIDA] if id else 0
	var entera: int = vida.call()
	var salieron := func() -> bool: return m.filas(sim.unidades(), Simulacion.UNIDAD_CAMPOS).any(func(u: PackedInt32Array) -> bool: return char(u[Simulacion.UNIDAD_CLASE]) == "M")
	await _espera(4, "la ataca, y salen los que la cuidan", func() -> bool: return vida.call() < entera and salieron.call(), 9000)


# ---------- la 13, Sedes del poder y seres superiores: hace falta un pergamino, que todavía no se ganó. Lo de adentro de una sede, en la partida de
# ejemplo, que tiene una con su dios en el mundo

func leccion_13() -> void:
	await _hasta(2)
	var saben := Array(_gente()).filter(func(r: int) -> bool: return m.filas(sim.acciones("u", PackedInt32Array([r])), Simulacion.ACCION_CAMPOS).any(
			func(f: PackedInt32Array) -> bool: return f[Simulacion.ACCION_ORDEN] == Simulacion.ORDEN_CONSTRUIR and f[Simulacion.ACCION_DATO2] == 1))
	_dice(2, "sin un pergamino, nadie puede hacer una sede", saben.is_empty())


func _la_sede() -> void:
	_cual = 13
	var sede: int = _edificios(1)[0][Simulacion.EDIFICIO_RECNO]
	var h := i.indice.huella(i.indice.id_de("e", sede))
	var van := Array(_gente_cerca(Vector2(h.position), 100)).filter(func(r: int) -> bool:
		return _unidad(r)[Simulacion.UNIDAD_RANGO] == 0 and _unidad(r)[Simulacion.UNIDAD_OFICIO] == 0 and sim.que_haria(PackedInt32Array([r]), h.position.x, h.position.y, "e", sede) == Simulacion.ORDEN_ENTRAR_A_EDIFICIO)
	if not _dice(4, "hay quien puede ir a rezar", van.size() > 0):
		return
	var rezan := _trabajan(sede)
	await _elegir(van[0])
	await m.clic(await m._al_edificio(sede), MOUSE_BUTTON_RIGHT)
	await _seguir()
	await _espera(4, "el clic derecho en la sede lo manda a rezar", func() -> bool: return _trabajan(sede) == rezan + 1, 600)
	await m._tocar("e", sede)
	await m._cuadros(8)
	var dice := " ".join(m._textos(i.panel))
	_dice(5, "se ve cuánto rezaron, y el botón: %s" % dice.replace("\n", " "), "%" in dice and sim.nombre("b", Simulacion.ORDEN_INVOCAR_DIOS).get_slice("\n", 0) in dice)
	if m.carpeta:
		await m._guardar("l13-p05")
