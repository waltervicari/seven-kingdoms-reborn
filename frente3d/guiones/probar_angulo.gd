# El ángulo de la cámara (G-103), con el mouse: Ctrl y la rueda inclinan sin cambiar la distancia ni el punto que se mira, Mayúsculas y la rueda giran, y la
# brújula de arriba del minimapa devuelve los dos. En los extremos no se ve afuera del mundo, y elegir y ordenar siguen cayendo donde está el mouse.
# La corre probar_mouse.gd con --solo=angulo: ./sk probar jugar3d. GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

const PUEBLO := 32
const FUERTE := 44
const VACIO := Vector2(760, 470)      # de la pantalla, sin nada de la interfaz encima

var m                          # probar_mouse.gd
var p: Partida3D
var i: Interfaz3D
var c: Camara3DPartida


func _init(probador: Node) -> void:
	m = probador
	p = m.p
	i = m.i
	c = p.camara


func correr() -> void:
	await m.con_tamano()
	await m._pausa(true)
	await m._tocar("p", PUEBLO)
	await _la_rueda()
	await _los_topes()
	await _elegir_en_los_extremos()
	await _la_brujula()


# Un punto de la rueda, con esa tecla apretada
func _rueda(cual: int, veces: int, ctrl: bool, mayus: bool, donde := VACIO) -> void:
	await m.mover(donde)
	for k in veces:
		for apretado: bool in [true, false]:
			var e := InputEventMouseButton.new()
			e.button_index = cual
			e.pressed = apretado
			e.ctrl_pressed = ctrl
			e.shift_pressed = mayus
			e.position = donde * i.escala
			e.global_position = e.position
			Input.parse_input_event(e)
			await m._cuadros(1)
	await m._cuadros(50)           # que termine el viaje


func _grados() -> float:
	return rad_to_deg(asin(-(-c.global_basis.z).y))


func _la_rueda() -> void:
	var eran := i.eleccion.ids.duplicate()
	var antes := [c.blanco, c.ancho, c.global_position.distance_to(c.centro())]
	var normal := _grados()
	var igual := func() -> bool: return c.blanco.is_equal_approx(antes[0]) and is_equal_approx(c.ancho, antes[1]) and absf(c.global_position.distance_to(c.centro()) - antes[2]) < 0.01
	await _rueda(MOUSE_BUTTON_WHEEL_DOWN, 2, true, false)
	m.comprobar(_grados() < normal - 4.0 and igual.call(), "Ctrl y la rueda para abajo bajan la cámara, a la misma distancia del mismo lugar: de %.0f a %.0f grados" % [normal, _grados()])
	await _rueda(MOUSE_BUTTON_WHEEL_UP, 6, true, false)
	m.comprobar(_grados() > normal + 8.0 and igual.call(), "y para arriba la suben: %.0f" % _grados())
	await _rueda(MOUSE_BUTTON_WHEEL_UP, 30, true, false)
	var tope := _grados()
	await _rueda(MOUSE_BUTTON_WHEEL_DOWN, 1, true, false)
	m.comprobar(tope < 80.0 and _grados() < tope - 2.0, "tiene un tope, en %.0f grados, y al volver responde en el primer punto" % tope)
	await _rueda(MOUSE_BUTTON_WHEEL_DOWN, 40, true, false)
	tope = _grados()
	await _rueda(MOUSE_BUTTON_WHEEL_UP, 1, true, false)
	m.comprobar(tope > 25.0 and tope < normal - 15.0 and _grados() > tope + 2.0, "y otro abajo, en %.0f" % tope)
	c.volver()
	await m._cuadros(60)
	for va: Array in [[MOUSE_BUTTON_WHEEL_UP, 1], [MOUSE_BUTTON_WHEEL_DOWN, -1], [MOUSE_BUTTON_WHEEL_RIGHT, 1], [MOUSE_BUTTON_WHEEL_LEFT, -1]]:
		var de := c.giro
		await _rueda(va[0], 3, false, true)
		m.comprobar(absf(c.giro - de - va[1] * 45.0) < 1.0 and igual.call() and absf(_grados() - normal) < 0.1, "Mayúsculas y la rueda (%d) giran: de %.0f a %.0f" % [va[0], de, c.giro])
	await _rueda(MOUSE_BUTTON_WHEEL_DOWN, 1, false, false)
	m.comprobar(c.ancho > antes[1] + 1.0 and absf(c.giro) < 0.5 and absf(_grados() - normal) < 1.0, "sola, acerca y aleja como siempre")
	await _rueda(MOUSE_BUTTON_WHEEL_UP, 1, false, false)
	m.comprobar(i.eleccion.ids == eran, "y nada de eso cambia lo elegido")
	var mal := []
	for donde: Control in [i.panel, i.barra, i.minimapa]:
		for tecla in 2:
			for cual in [MOUSE_BUTTON_WHEEL_DOWN, MOUSE_BUTTON_WHEEL_LEFT]:
				await _rueda(cual, 2, tecla == 0, tecla == 1, donde.get_global_rect().get_center())
				if not c.es_la_de_siempre():
					mal.append(donde.get_class())
					c.volver()
	m.comprobar(mal.is_empty(), "sobre un panel, la barra o el minimapa, la rueda es de ellos también con Ctrl y con Mayúsculas %s" % [mal])


# La de abajo, la de arriba, y girada: [inclinación, giro]
func _poner(inclinada: float, giro: float, ancho: float, donde: Vector2) -> void:
	c.inclinada = inclinada
	c._inclinada_va = inclinada
	c.mirar(donde.x, donde.y, ancho, 0.0, giro)


# Cuánto se ve de afuera del mundo en la parte de la pantalla que no tapa la interfaz, en casilleros
func _afuera() -> float:
	var t := c.get_viewport().get_visible_rect().size
	var sale := 0.0
	for k in 9:
		for q: Vector2 in [Vector2(k / 8.0, 0), Vector2(k / 8.0, 1), Vector2(0, k / 8.0), Vector2(1, k / 8.0)]:
			var de := (c.despejado.position + q * c.despejado.size) * t
			var o := c.project_ray_origin(de)
			var r := c.project_ray_normal(de)
			if r.y > -0.03:
				return INF             # el horizonte
			var s := o + r * (o.y - c.centro().y) / -r.y
			sale = maxf(sale, maxf(absf(s.x), absf(s.z)) - Mapa3D.MITAD)
	return sale


func _los_topes() -> void:
	const LUGARES := [Vector2(-1, -1), Vector2(0, -1), Vector2(1, -1), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1), Vector2(-1, 1), Vector2(-1, 0), Vector2.ZERO]
	var de_siempre := {}               # la vista entera girada ya muestra más de afuera; con ésa se compara, y unos casilleros en un costado no se notan: es bruma
	var peor := 0.0
	var donde := []
	var hundida := []
	for inclinada: float in [0.0, -60.0, 60.0]:
		for ancho: float in [c.cerca, 24.0, c.alejada]:
			for giro in range(0, 360, 30):
				for l: Vector2 in LUGARES:
					_poner(inclinada, giro, ancho, l * 200.0)
					var sale := _afuera()
					if inclinada == 0.0:
						de_siempre[[ancho, giro, l]] = sale
					var se_pasa := sale - maxf(de_siempre[[ancho, giro, l]], c.DE_AFUERA)
					if se_pasa > 1.0:
						donde.append([inclinada, ancho, giro, l, snappedf(se_pasa, 0.1), roundi(_grados())])
					peor = maxf(peor, se_pasa)
					if c.global_position.y < p.mapa.mirada(c.global_position.x, c.global_position.z) + 1.0:
						hundida.append([inclinada, giro, ancho, c.blanco])
	m.comprobar(peor < 4.0, "contra las orillas y los rincones, en ningún extremo se ve el horizonte, ni más afuera del mundo que con la de siempre o que %.0f casilleros: se pasa %.1f %s" % [c.DE_AFUERA, peor, donde.slice(0, 12)])
	m.comprobar(hundida.is_empty(), "y la cámara nunca queda adentro de una loma %s" % [hundida.slice(0, 4)])
	hundida.clear()
	for ancho: float in [c.cerca, 24.0]:
		for x in range(-90, 91, 6):
			for y in range(-90, 91, 6):
				_poner(-60.0, x * 7.0, ancho, Vector2(x, y))
				if c.global_position.y < p.mapa.mirada(c.global_position.x, c.global_position.z) + 1.0:
					hundida.append([x, y, ancho])
	m.comprobar(hundida.is_empty(), "tampoco recorriendo el mapa entero %s" % [hundida.slice(0, 4)])
	for caso: Array in [["norte", 0.0, 24.0, Vector2(0, -200)], ["rincon", 45.0, 24.0, Vector2(-200, -200)], ["lejos", 45.0, 62.0, Vector2(-200, -200)], ["norte-lejos", 0.0, 62.0, Vector2(0, -200)]] if m.carpeta else []:
		for inclinada: float in [0.0, -60.0]:
			_poner(inclinada, caso[1], caso[2], caso[3])
			await m._cuadros(20)
			print("  orilla ", caso[0], " ", inclinada, " afuera ", _afuera())
			await m._guardar("angulo-orilla-%s-%s" % [caso[0], "baja" if inclinada else "siempre"])
	_poner(0.0, 0.0, 24.0, Vector2.ZERO)


func _elegir_en_los_extremos() -> void:
	var tropa: Array = m._de_clase("H").filter(func(u: PackedInt32Array) -> bool: return u[Simulacion.UNIDAD_ID] in i.entidades.lugares)
	for caso: Array in [["abajo", -60.0, 0.0], ["abajo y girada", -60.0, 130.0], ["arriba", 60.0, 0.0], ["arriba y girada", 60.0, -75.0]]:
		_poner(caso[1], caso[2], 24.0, c.blanco)
		await m._cuadros(3)
		var bien := []
		for que: Array in [["e", FUERTE], ["p", PUEBLO]]:
			var id := i.indice.id_de(que[0], que[1])
			await m.ir(Rect2(i.indice.huella(id)).get_center())
			await m._cuadros(4)
			var caja := i.eleccion.volumen(id)
			await m.clic(c.unproject_position(caja.get_center() + Vector3.UP * caja.size.y * 0.3))
			await m._cuadros(3)
			bien.append(i.eleccion.ids == [id])
			if m.carpeta:
				await m._guardar("angulo-%s-%s" % [(caso[0] as String).replace(" ", "-"), que[0]])
		m.comprobar(bien == [true, true] and absf(c.giro - caso[2]) < 0.5, "%s (%.0f grados): un clic elige el fuerte y el pueblo %s" % [caso[0], _grados(), bien])
		# del suelo a la pantalla y de vuelta, por toda la pantalla
		var lejos := 0.0
		var vistos := 0
		for x in range(200, 1500, 100):
			for y in range(120, 900, 60):
				var s: Variant = i.eleccion.suelo_en(Vector2(x, y))
				if s != null:
					vistos += 1
					lejos = maxf(lejos, m.en_pantalla(s).distance_to(Vector2(x, y)))
		m.comprobar(vistos > 160 and lejos < 3.0, "y cada punto de la pantalla da el suelo que se ve ahí (%d puntos, a %.1f píxeles)" % [vistos, lejos])
		if tropa:
			await m._elegir_unidad(tropa[0][Simulacion.UNIDAD_RECNO])
			var de: Vector2 = m.casillero(tropa[0])
			var va: Vector2 = de + Vector2(3, -4)
			await m.clic(m.en_pantalla(va), MOUSE_BUTTON_RIGHT)
			await m._cuadros(6)
			if m.carpeta:
				await m._guardar("angulo-%s-orden" % (caso[0] as String).replace(" ", "-"))
		var caja_de := Rect2(500, 300, 500, 400)
		var adentro := []
		for u: PackedInt32Array in m.filas(p.sim.unidades(), Simulacion.UNIDAD_CAMPOS):
			if u[Simulacion.UNIDAD_PROPIA] and u[Simulacion.UNIDAD_ID] in i.entidades.lugares and caja_de.has_point(m.de_unidad(u[Simulacion.UNIDAD_ID])):
				adentro.append(u[Simulacion.UNIDAD_ID])
		if adentro:
			await m.arrastrar(caja_de.position, caja_de.end)
			var eligio := Array(i.eleccion.ids)
			adentro.sort()
			eligio.sort()
			m.comprobar(eligio == adentro, "y el recuadro elige a los que encierra: %d de %d" % [eligio.size(), adentro.size()])
	_poner(0.0, 0.0, 24.0, Vector2.ZERO)


func _la_brujula() -> void:
	await m.ir(Vector2(90, 110))
	await _rueda(MOUSE_BUTTON_WHEEL_DOWN, 2, false, false)
	var b: BotonBarra = m.buscar("brujula")
	if not m.comprobar(b != null and b.hundido, "la brújula está al lado de los globos del minimapa, hundida: no hay nada que devolver"):
		return
	var normal := _grados()
	for como: String in ["con la brújula", "con Inicio"]:
		await _rueda(MOUSE_BUTTON_WHEEL_DOWN, 4, true, false)
		await _rueda(MOUSE_BUTTON_WHEEL_UP, 4, false, true)
		var de := [c.blanco, c.ancho]
		m.comprobar(not b.hundido and absf(b.aguja - c.giro) < 0.5 and absf(c.giro - 60.0) < 1.0 and _grados() < normal - 8.0, "girada e inclinada, la brújula se levanta y la aguja marca el norte")
		if m.carpeta and como == "con la brújula":
			await m.mover(b.get_global_rect().get_center())
			await m._cuadros(60)
			await m._guardar("angulo-brujula")
		if como == "con Inicio":
			await m._tecla(KEY_HOME)
		else:
			await m.apretar("brujula", "volver al ángulo de siempre")
		await m._cuadros(70)
		m.comprobar(absf(c.giro) < 0.1 and absf(_grados() - normal) < 0.1 and b.hundido, "%s vuelven el giro y la inclinación" % como)
		m.comprobar(c.blanco.is_equal_approx(de[0]) and is_equal_approx(c.ancho, de[1]), "y no cambian la distancia ni el lugar")
	i.menu.abrir("teclado")
	await m._cuadros(10)
	if m.carpeta:
		await m._guardar("angulo-teclado")
	i.menu.cerrar()
