# El camino de lo elegido, dibujado en el mundo: con el mouse se manda a cada clase de unidad propia, y tiene que caminar por donde se dibujó, hasta donde se la
# mandó. De lo ajeno, nada; y sin nada elegido o con la opción apagada, tampoco. También, el número de mapa con su tamaño en el menú de la partida.
# La corre probar_mouse.gd con --solo=rutas: ./sk probar jugar3d, que la parte en dos para que cada una sea corta. GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

const PRIMERAS := [72, 67, 71]                   # H, C y G: gente, caravanas y dioses van en la primera mitad; lo demás, en la segunda
const RODEOS := 6                            # más, en 700 pasos, sería que la línea no es la que sigue
const LEJOS := {76: 0.8, 83: 2.0, 65: 2.0}      # UNIDAD_MOVIL -> cuánto se puede apartar de la línea, en casilleros: por agua y aire se va de a dos

var m                          # probar_mouse.gd
var p: Partida3D
var i: Interfaz3D


func _init(probador: Node) -> void:
	m = probador
	p = m.p
	i = m.i


func correr(mitad := "") -> void:
	await m.con_tamano()
	await m._pausa(true)
	if mitad == "3":                # en una partida para ellas solas: pasa un buen rato
		await _sin_los_camellos()
		await _sale_la_guarnicion()
		await _postas()
		return
	var clases := {}               # una de cada clase que se pueda mandar
	for u: PackedInt32Array in m.filas(p.sim.unidades(), Simulacion.UNIDAD_CAMPOS):
		if u[Simulacion.UNIDAD_PROPIA] and i.entidades.lugares.has(u[0]):
			clases.get_or_add(u[Simulacion.UNIDAD_CLASE], u[Simulacion.UNIDAD_ID])
	m.comprobar(clases.size() >= 3, "hay unidades propias de %d clases" % clases.size())
	if mitad != "2":
		await _de_paso(clases[72])       # en pausa todavía: después, alguno puede haber muerto
		await _la_opcion(clases[72])
	for clase: int in clases:
		if (mitad == "" or (clase in PRIMERAS) == (mitad == "1")) and i.entidades.lugares.has(clases[clase]):
			await _seguir(clase, clases[clase])
	if mitad != "2":
		await _de_a_muchos()                # al final: la guarnición sale, y la partida ya es otra
		await _en_plena_pelea()
	if mitad == "1":
		return
	await _lo_ajeno()
	await _el_menu()
	await _sin_explorar()


func _fila(id: int) -> PackedInt32Array:
	for u: PackedInt32Array in m.filas(p.sim.unidades(), Simulacion.UNIDAD_CAMPOS):
		if u[Simulacion.UNIDAD_ID] == id:
			return u
	return []


func _donde(id: int) -> Vector2:
	var l: Vector3 = i.entidades.lugares[id]
	return Vector2(l.x, l.z)


# Los extremos de cada pieza, como fueron a la placa: [de, a], en el mundo
func _dibujado(de_paso := false) -> Array:
	var r := []
	var mm := i.suelo._rutas.multimesh
	for k in mm.visible_instance_count:
		if mm.get_instance_custom_data(k).b > 0.5 == de_paso:
			var t := mm.get_instance_transform(k)
			var a := Vector2(t.origin.x, t.origin.z)
			r.append([a, a + Vector2(t.basis.x.x, t.basis.x.z)])
	return r


static func _aparte(q: Vector2, piezas: Array) -> float:
	var r := INF
	for x: Array in piezas:
		r = minf(r, q.distance_to(Geometry2D.get_closest_point_to_segment(q, x[0], x[1])))
	return r


func _seguir(clase: int, id: int) -> void:
	var movil := _fila(id)[Simulacion.UNIDAD_MOVIL]
	var que := "%s (%s)" % [i.nombre_de(id), char(clase)]
	var mejor := []
	var cual := Vector2i.ZERO
	# a varios lados, sin salir de la pausa: se queda con el camino de más vueltas
	for va: Vector2i in [Vector2i(22, 6), Vector2i(-22, 9), Vector2i(8, 22), Vector2i(-9, -24), Vector2i(24, -18), Vector2i(-30, 24)]:
		var c := Vector2i(_donde(id) + Vector2.ONE * Mapa3D.MITAD) + va
		if not Rect2i(4, 4, 192, 192).has_point(c):
			continue
		i.eleccion.elegir("u", [id])
		i.eleccion.mandar_a(c)
		await m._cuadros(6)
		var hay := _dibujado()
		if hay.size() and i.marcas._rutas[id].filas.size() + 1 > mejor.size():
			mejor = []
			mejor.resize(i.marcas._rutas[id].filas.size() + 1)
			cual = c
	if not cual:
		m.comprobar(clase == 67, "%s no fue a ningún lado" % que)       # una caravana no se manda con un clic: va de parada en parada
		if clase != 67:
			return
	else:
		i.eleccion.mandar_a(cual)
		await m._cuadros(6)
	if _dibujado().is_empty():
		await m._pausa(false)
		await m.esperar(func() -> bool: return not _dibujado().is_empty(), 600, "%s sale para algún lado, y se ve por dónde" % que)
		await m._pausa(true)
	var piezas := _dibujado()
	if piezas.is_empty():
		return
	var fin: Vector2 = i.marcas._rutas[id].fin
	m.comprobar(_aparte(_donde(id), piezas) < 0.05 and _aparte(fin, piezas) < 0.05, "%s: el camino empieza en ella y llega hasta el final, en %d piezas" % [que, piezas.size()])
	if m.carpeta:
		var medio := (_donde(id) + fin) / 2.0
		i.camara.mirar(medio.x, medio.y, clampf(_donde(id).distance_to(fin) * 1.7, 18.0, 60.0))
		await m._cuadros(40)
		await m._guardar("rutas-%s" % char(clase))
	# y va por ahí. Si otro se le cruza, la simulación le busca un rodeo a mitad de camino: entonces la línea se tiene que haber mudado con ella, y se sigue la nueva
	await m._pausa(false)
	var peor := 0.0
	var ultimo := 0
	var rodeos := 0
	var hasta := p.pasos + 700
	while p.pasos < hasta and i.entidades.lugares.has(id) and i.marcas._rutas.has(id) and i.marcas._rutas[id].fin.distance_to(fin) < 0.1:
		if i.marcas._rutas[id].sale != Vector2.INF and _aparte(i.marcas._rutas[id].sale, piezas) > 0.1:      # va hacia un giro que no estaba
			rodeos += 1
			piezas = _dibujado()
			if piezas.is_empty() or _aparte(i.marcas._rutas[id].sale, piezas) > 0.1:
				m.comprobar(false, "%s: cambió de camino y la línea no" % que)
				break
		peor = maxf(peor, _aparte(_donde(id), piezas))
		ultimo += 1
		await m._cuadros(1)
	await m._pausa(true)
	m.comprobar(ultimo > 20 and peor < LEJOS[movil] and rodeos <= RODEOS, "%s: en %d cuadros nunca se apartó más de %.2f casilleros de lo dibujado, con %d rodeos" % [que, ultimo, peor, rodeos])


func _de_paso(id: int) -> void:
	i.eleccion.elegir("u", [id])
	i.camara.mirar(_donde(id).x, _donde(id).y, 30.0)
	await m._cuadros(40)
	var c := _donde(id) + Vector2.ONE * Mapa3D.MITAD
	for va: Array in [[Vector2(5, 3), 1], [Vector2(8, -2), 2], [Vector2(2, -4), 0]]:      # los dos primeros con Mayúsculas; con Alt, como en el 2D, también
		var e := InputEventMouseButton.new()
		e.button_index = MOUSE_BUTTON_RIGHT
		e.shift_pressed = va[1] > 0
		e.alt_pressed = va[1] == 0
		for apretado: bool in [true, false]:
			e = e.duplicate()
			e.pressed = apretado
			m._evento(e, m.en_pantalla(c + va[0]))
			await m._cuadros(3)
	await m._cuadros(6)
	m.comprobar(i.marcas._rutas.has(id) and i.marcas._rutas[id].pasos.size() >= 2 and not _dibujado(true).is_empty(), "con Mayúsculas, los puntos de paso se ven unidos: %d" % (i.marcas._rutas[id].pasos.size() if i.marcas._rutas.has(id) else 0))
	if m.carpeta:
		await m._guardar("rutas-de-paso")


# Ya va a un lado, y con Mayúsculas se le agregan dos postas: pasa por las tres, en orden, y se queda en la última. Después, lo mismo de a varios
func _postas() -> void:
	var gente: Array[int] = []
	for u: PackedInt32Array in m.filas(p.sim.unidades(), Simulacion.UNIDAD_CAMPOS):
		if u[Simulacion.UNIDAD_PROPIA] and u[Simulacion.UNIDAD_CLASE] == 72 and i.entidades.lugares.has(u[0]):
			gente.append(u[0])
	var medio := _donde(gente[0])
	gente.sort_custom(func(a: int, b: int) -> bool: return _donde(a).distance_squared_to(medio) < _donde(b).distance_squared_to(medio))
	if not m.comprobar(gente.size() >= 9, "hay gente para las postas: %d" % gente.size()):
		return
	var postas := {}                   # de cada uno. Salen todos a la vez: en esta partida después llega una batalla
	var grupos := [gente.slice(8, 9), gente.slice(0, 8)]
	for van: Array[int] in grupos:
		await m._pausa(true)
		i.eleccion.elegir("u", van)
		var c := Vector2i(_donde(van[0]) + Vector2.ONE * Mapa3D.MITAD)
		var hacia := Vector2i(1 if c.x < 100 else -1, 1 if c.y < 100 else -1)
		var suyas: Array[Vector2i] = []
		for va: Vector2i in [Vector2i(8, 0), Vector2i(8, 7), Vector2i(1, 7)]:
			suyas.append(c + va * hacia)
		for id in van:
			postas[id] = suyas
		i.eleccion.mandar_a(suyas[0])
		await m._pausa(false)
		await m.esperar(func() -> bool: return i.entidades.lugares.has(van[0]) and _donde(van[0]).distance_to(Vector2(c) - Vector2.ONE * Mapa3D.MITAD) > 2.0, 300, "salen")
		await m._pausa(true)
		i.eleccion.mandar_a(suyas[1], 0, false, false, true)
		i.eleccion.mandar_a(suyas[2], 0, false, false, true)
		await m._cuadros(6)
		m.comprobar(i.marcas._rutas.has(van[0]) and i.marcas._rutas[van[0]].pasos.size() == 3, "a %d en camino: el destino que tenían y las dos postas: %s" % [van.size(), str(i.marcas._rutas.get(van[0], {}).get("pasos"))])
		if m.carpeta:
			i.camara.mirar(suyas[1].x - Mapa3D.MITAD - 5.0 * hacia.x, suyas[1].y - Mapa3D.MITAD - 5.0 * hacia.y, 40.0)
			await m._cuadros(40)
			await m._guardar("postas-de-%d" % van.size())
	await m._pausa(false)
	var toca := {}                     # por cuál va cada uno
	var llegan := func() -> bool:
		for id: int in postas:
			if i.entidades.lugares.has(id) and toca.get(id, 0) < 3 and _donde(id).distance_to(Vector2(postas[id][toca.get(id, 0)]) - Vector2.ONE * Mapa3D.MITAD) < 3.5:
				toca[id] = toca.get(id, 0) + 1
		return postas.keys().all(func(id: int) -> bool: return toca.get(id, 0) == 3 or not i.entidades.lugares.has(id))
	var bien: bool = await m.esperar(llegan, 2500, "los que siguen vivos pasan por sus postas en orden, y llegan a la última")      # los atacan: con --fijo mueren cuatro
	m.comprobar(bien and toca.values().count(3) >= 4, "por cuál iba cada uno: %s" % str(toca))


# El recuadro no se lleva las caravanas que están entre la tropa; si no hay otra cosa, sí
func _sin_los_camellos() -> void:
	await m._pausa(true)
	var suyas := {true: [], false: []}
	for u: PackedInt32Array in m.filas(p.sim.unidades(), Simulacion.UNIDAD_CAMPOS):
		if u[Simulacion.UNIDAD_PROPIA] and i.entidades.lugares.has(u[0]):
			suyas[u[Simulacion.UNIDAD_CLASE] == 67].append(u[0])
	var par := [0, 0, INF]
	for a: int in suyas[true]:
		for b: int in suyas[false]:
			if _donde(a).distance_to(_donde(b)) < par[2]:
				par = [a, b, _donde(a).distance_to(_donde(b))]
	if not m.comprobar(par[0] and par[2] < 40.0, "hay una caravana cerca de alguien"):
		return
	var medio := (_donde(par[0]) + _donde(par[1])) / 2.0
	i.camara.mirar(medio.x, medio.y, maxf(par[2] * 2.5, 24.0))
	await m._cuadros(40)
	var caja := Rect2(m.de_unidad(par[0]), Vector2.ZERO).expand(m.de_unidad(par[1])).grow(25)
	await m.arrastrar(caja.position, caja.end)
	m.comprobar(par[1] in i.eleccion.ids and not i.eleccion.ids.any(func(id: int) -> bool: return id in suyas[true]), "el recuadro elige a la tropa y deja la caravana: %d" % i.eleccion.ids.size())
	caja = Rect2(m.de_unidad(par[0]), Vector2.ZERO).grow(12)
	if not suyas[false].any(func(id: int) -> bool: return caja.grow(20).has_point(m.de_unidad(id))):
		await m.arrastrar(caja.position, caja.end)
		m.comprobar(par[0] in i.eleccion.ids, "y si sólo encierra a la caravana, la elige")
	i.eleccion.elegir("", [])


func _sale_la_guarnicion() -> void:
	for e: PackedInt32Array in m.filas(p.sim.edificios(), Simulacion.EDIFICIO_CAMPOS):      # la guarnición, afuera
		if e[Simulacion.EDIFICIO_PROPIO] == 1 and e[Simulacion.EDIFICIO_TIPO] == m.FUERTE:
			i.eleccion.elegir("e", [e[Simulacion.EDIFICIO_ID]])
			await m._cuadros(3)
			i.dar(Simulacion.ORDEN_PATRULLAR, PackedInt32Array([e[Simulacion.EDIFICIO_RECNO]]))
	await m._pausa(false)
	await m.esperar(func() -> bool: return i.entidades.lugares.keys().filter(func(id: int) -> bool: return i.indice.clase(id) == "u" and i.indice.es_propio(id)).size() >= 16, 200, "sale la guarnición")
	await m._pausa(true)


# Con más de GRUPO elegidas, los caminos repetidos los dibuja una sola; pero nadie puede quedar sin camino, ni se puede perder un destino
func _de_a_muchos() -> void:
	await _sale_la_guarnicion()
	var gente := []
	var otra := 0                   # la más cercana que no es gente ni caravana, que no se manda con un clic
	for u: PackedInt32Array in m.filas(p.sim.unidades(), Simulacion.UNIDAD_CAMPOS):
		if u[Simulacion.UNIDAD_PROPIA] and i.entidades.lugares.has(u[0]):
			if u[Simulacion.UNIDAD_CLASE] == 72:
				gente.append(u[0])
			elif u[Simulacion.UNIDAD_CLASE] != 67 and u[Simulacion.UNIDAD_MOVIL] != 83:
				otra = u[0]
	# las más juntas, y la más apartada
	var medio: Vector2 = _donde(gente[0])
	gente.sort_custom(func(a: int, b: int) -> bool: return _donde(a).distance_squared_to(medio) < _donde(b).distance_squared_to(medio))
	var lejos: int = gente[-1]
	var todas := gente
	gente = gente.slice(0, 12)
	if not m.comprobar(gente.size() >= 8 and not lejos in gente, "hay gente para mandar junta: %d" % gente.size()):
		return
	var c := Vector2i(medio + Vector2.ONE * Mapa3D.MITAD)
	var hacia := Vector2i(1 if c.x < 100 else -1, 1 if c.y < 100 else -1)
	var a := gente.slice(0, gente.size() / 2)
	var b := gente.slice(gente.size() / 2)
	await _mandar_y_mirar("una orden", [[gente, [Vector2i(16, 6)]]], c, hacia)
	m.comprobar(_solas() < gente.size(), "una orden a %d: la dibujan %d" % [gente.size(), _solas()])
	await _mandar_y_mirar("dos órdenes a 10 casilleros", [[a, [Vector2i(16, 0)]], [b, [Vector2i(16, 10)]]], c, hacia)
	await _mandar_y_mirar("el mismo punto de paso y dos finales", [[a, [Vector2i(10, 4), Vector2i(22, 0)]], [b, [Vector2i(10, 4), Vector2i(16, 20)]]], c, hacia)
	# de dos lados distintos, al medio de los demás: el camino de una no le sirve a la otra
	var sola := func(id: int) -> float: return minf(_donde(id).distance_to(medio), _donde(id).distance_to(_donde(lejos)))
	var opuesta: int = todas.reduce(func(x: int, y: int) -> int: return x if sola.call(x) >= sola.call(y) else y)
	await _mandar_y_mirar("dos apartadas, a %d y %d casilleros" % [_donde(lejos).distance_to(medio), sola.call(opuesta)], [[gente + [lejos, opuesta], [Vector2i.ZERO]]], c, hacia)
	m.comprobar(sola.call(opuesta) > 10.0 and not i.marcas._la_lleva_otra(lejos) and not i.marcas._la_lleva_otra(opuesta), "las dos apartadas dibujan el suyo")
	if otra:
		await _mandar_y_mirar("una de otra clase", [[gente + [otra], [Vector2i(12, 4)]]], c, hacia)
	i.eleccion.elegir("", [])


# Atacan el pueblo ajeno más cercano: quien ya pegó da pasitos de un enemigo a otro, y eso no se dibuja. Si en el medio se manda a dos lejos, su camino está enseguida
func _en_plena_pelea() -> void:
	var gente: Array[int] = []
	for u: PackedInt32Array in m.filas(p.sim.unidades(), Simulacion.UNIDAD_CAMPOS):
		if u[Simulacion.UNIDAD_PROPIA] and u[Simulacion.UNIDAD_CLASE] == 72 and i.entidades.lugares.has(u[0]):
			gente.append(u[0])
	var pueblos: Array = m.filas(p.sim.pueblos(), Simulacion.PUEBLO_CAMPOS).filter(func(f: PackedInt32Array) -> bool: return not i.indice.es_propio(f[0]))
	var medio := _donde(gente[0]) + Vector2.ONE * Mapa3D.MITAD
	pueblos.sort_custom(func(a: PackedInt32Array, b: PackedInt32Array) -> bool:
		return Vector2(i.indice.huella(a[0]).get_center()).distance_to(medio) < Vector2(i.indice.huella(b[0]).get_center()).distance_to(medio))
	var pueblo: int = pueblos[0][0]
	i.eleccion.elegir("u", gente)
	i.eleccion.mandar_a(i.indice.huella(pueblo).get_center(), pueblo)
	await m._cuadros(6)
	m.comprobar(_solas() > 0, "la orden de atacar se ve: la dibujan %d de %d" % [_solas(), gente.size()])
	await m._pausa(false)
	var pegaron := {}
	var pasitos := {}
	var mira := func() -> void:
		var u := i.indice.unidades
		for id in gente:
			if i.indice.esta(id) and u[i.indice.fila(id) + Simulacion.UNIDAD_ACCION] == 5:
				pegaron[id] = true
	var ya := func() -> bool:
		mira.call()
		return pegaron.size() >= 4
	if not await m.esperar(ya, 2500, "llegan y pelean"):
		await m._pausa(true)
		i.eleccion.elegir("", [])
		return
	var hasta := p.pasos + 200
	var lineas := 0                 # las que se ven a la vez, como mucho
	var dan := {}                   # las que caminaron un poco después de pegar: si no hay, no se probó nada
	while p.pasos < hasta and p.sigue:
		await m.get_tree().process_frame
		for id: int in pegaron:
			var r: Dictionary = i.marcas._rutas.get(id, {})
			if r and r.sale != Vector2.INF and r.pasos.is_empty() and _donde(id).distance_to(r.fin) < 10.0 and r.falta < 10.0:
				dan[id] = true
				if id in _dibujan():
					pasitos[id] = true
		lineas = maxi(lineas, _solas())
		mira.call()
	m.comprobar(dan.size() >= 2 and pasitos.is_empty(), "en la pelea, los pasitos de %d no dibujan camino, y hay %d a la vez como mucho%s" % [dan.size(), lineas, "" if pasitos.is_empty() else ": sí el de %s" % str(pasitos.keys())])
	await m._pausa(true)
	for cuanto: int in [25, 12]:                    # el doble clic: marchan sin contestar los golpes. El corto es más corto que lo que se calla
		var quedan := pegaron.keys().filter(func(id: int) -> bool: return i.indice.esta(id) and i.entidades.lugares.has(id))
		quedan.sort_custom(func(a: int, b: int) -> bool: return i.indice.unidades[i.indice.fila(a) + Simulacion.UNIDAD_VIDA] > i.indice.unidades[i.indice.fila(b) + Simulacion.UNIDAD_VIDA])
		var dos: Array[int] = []        # los más sanos, para que lleguen
		dos.assign(quedan.slice(0, 2))
		if not m.comprobar(dos.size() == 2, "quedan dos que pelearon"):
			break
		gente.assign(gente.filter(i.indice.esta))
		var c := Vector2i(_donde(dos[0]) + Vector2.ONE * Mapa3D.MITAD)
		var va := c + Vector2i(cuanto if c.x < 100 else -cuanto, 5 if c.y < 100 else -5)
		i.eleccion.elegir("u", dos)
		i.eleccion.mandar_a(va, 0, true)
		i.eleccion.elegir("u", gente)
		await m._cuadros(3)
		m.comprobar(_sin_camino(dos).is_empty() and _dibujan().any(func(id: int) -> bool: return id in dos), "a dos que peleaban se las manda a %d: su camino se ve enseguida" % cuanto)
		await m._pausa(false)
		var desde := p.pasos
		var andan := 0
		var sin := {}
		while p.pasos < desde + 45 and p.sigue:
			await m.get_tree().process_frame
			if p.pasos > desde + 20:                 # cuando ya no es una orden recién dada
				andan += int(dos.any(func(id: int) -> bool: return i.marcas._rutas.get(id, {}).get("sale", Vector2.INF) != Vector2.INF))
				for id: int in _sin_camino(dos):
					sin[id] = true
		await m._pausa(true)
		m.comprobar(andan > 10 and sin.is_empty(), "y mientras andan se sigue viendo: %d cuadros%s" % [andan, "" if sin.is_empty() else "; sin él, %s" % str(sin.keys())])
	i.eleccion.elegir("", [])


# De éstas, las que van a algún lado y no tienen su camino, ni una que se lo dibuje
func _sin_camino(ids: Array[int]) -> Array:
	return ids.filter(func(id: int) -> bool:
		var r: Dictionary = i.marcas._rutas.get(id, {})
		return not r.is_empty() and r.sale != Vector2.INF and not i.marcas._la_lleva_otra(id) and not id in _dibujan())


# Cada orden es [quiénes, [por dónde, ..., a dónde]], en casilleros desde "c"
func _mandar_y_mirar(que: String, ordenes: Array, c: Vector2i, hacia: Vector2i) -> void:
	var todas: Array[int] = []
	for o: Array in ordenes:
		var ids: Array[int] = []
		ids.assign(o[0])
		i.eleccion.elegir("u", ids)
		for va: Vector2i in o[1]:
			i.eleccion.mandar_a(c + va * hacia, 0, false, o[1].size() > 1)
		todas.append_array(ids)
	i.eleccion.elegir("u", todas)
	await m._cuadros(6)
	_nadie_sin_su_linea(que, ordenes)


# Cuántas dibujan su camino
func _solas() -> int:
	return _dibujan().size()


func _dibujan() -> Array:
	return i.marcas._rutas.keys().filter(func(id: int) -> bool: return i.marcas._rutas[id].sale != Vector2.INF and not i.marcas._rutas[id].callada and not i.marcas._la_lleva_otra(id))


func _nadie_sin_su_linea(que: String, ordenes: Array) -> void:
	var piezas := _dibujado()
	var de_paso := _dibujado(true)
	var andan := 0
	var sin := []
	var u := i.indice.unidades
	for o: Array in ordenes:
		for id: int in o[0]:
			var r: Dictionary = i.marcas._rutas.get(id, {})
			if r.is_empty() or r.sale == Vector2.INF:
				continue
			andan += 1
			var otra: int = i.marcas._manda.get(id, id)
			var suya := _aparte(_donde(id), piezas) < 0.05
			var al_lado: bool = otra != id and otra in o[0] and _aparte(_donde(id), piezas) < 10.0 \
					and u[i.indice.fila(id) + Simulacion.UNIDAD_CLASE] == u[i.indice.fila(otra) + Simulacion.UNIDAD_CLASE]
			# donde termina: su camino, o el del grupo, que llega al lado; y por lo no explorado, la raya
			var llega: bool = _aparte(r.fin, piezas) < (8.0 if i.marcas._manda.has(id) else 0.05) or i.marcas.rumbos.get(otra, Vector2.INF).distance_to(r.fin) < 8.0
			for q: Vector2 in r.pasos:
				llega = llega and _aparte(q, de_paso) < 0.05
			if not (suya or al_lado) or not llega:
				sin.append(id)
	m.comprobar(andan >= 7 and sin.is_empty(), "%s: las %d que andan tienen su camino, propio o al lado, hasta su destino; lo dibujan %d%s" % [que, andan, _solas(), "" if sin.is_empty() else "; sin él, %s" % str(sin)])


func _la_opcion(id: int) -> void:
	i.eleccion.elegir("u", [id])
	i.eleccion.mandar_a(Vector2i(_donde(id) + Vector2.ONE * Mapa3D.MITAD) + Vector2i(12, 6))
	await m._cuadros(6)
	var con: int = i.suelo.piezas_de_ruta()
	PreferenciasInterfaz._son["rutas"] = 2      # sólo en el minimapa
	await m._cuadros(3)
	m.comprobar(i.suelo.piezas_de_ruta() == 0, "con las rutas sólo en el minimapa, en el mundo no se dibujan")
	PreferenciasInterfaz._son["rutas"] = 3
	i.eleccion.elegir("", [])
	await m._cuadros(4)
	m.comprobar(con > 0 and i.suelo.piezas_de_ruta() == 0, "sin nada elegido no queda ningún camino: había %d piezas" % con)


# De otro reino se ve que anda, y no a dónde
func _lo_ajeno() -> void:
	await m._pausa(false)
	var visto := 0
	var de_mas := 0
	for vuelta in 20:
		var ajenas := []
		for u: PackedInt32Array in m.filas(p.sim.unidades(), Simulacion.UNIDAD_CAMPOS):
			if not u[Simulacion.UNIDAD_PROPIA] and u[Simulacion.UNIDAD_ACCION] == 3 and i.entidades.lugares.has(u[0]):
				ajenas.append(u[0])
		for id: int in ajenas.slice(0, 6):
			i.eleccion.elegir("u", [id])
			await m._cuadros(2)
			visto += 1
			de_mas += i.suelo.piezas_de_ruta()
		await m._cuadros(2)
	await m._pausa(true)
	m.comprobar(visto > 0 and de_mas == 0, "de las ajenas que andan no se dibuja ningún camino: %d miradas, %d piezas" % [visto, de_mas])


func _el_menu() -> void:
	i.menu.abrir()
	await m._cuadros(10)
	var letras := i.menu.find_children("*", "Control", true, false).filter(func(n: Control) -> bool: return n is LetraMenu and n.is_visible_in_tree())
	var dicen := letras.map(func(n: LetraMenu) -> String: return n.text)
	var e := p.sim.estado()
	var va := "%d %s" % [e.semilla, p.sim.texto("tierra%d" % e.tierra)]
	m.comprobar(dicen.any(func(d: String) -> bool: return d.ends_with(": " + va)), "el menú de la partida dice el número de mapa y su tamaño: %s" % va)
	if m.carpeta:
		await m._guardar("rutas-menu")
	i.menu.cerrar()


# Con el mapa sin explorar: a un lugar que no se conoce el camino no se muestra, que delataría orillas y cerros; va una recta desde lo último conocido
func _sin_explorar() -> void:
	var ajustes := {"dificultad": 3, "reinos": 3, "terreno": 1, "tierra": 2, "explorado": 0, "niebla": 1, "tesoro": 3, "tesoro_rivales": 3, "agresividad": 2, "fryhtans": 1, "reinos_al_azar": 0,
			"recursos": 5, "recursos_cerca": 1, "pueblos": 30, "resistencia": 2, "surgen_pueblos": 1, "surgen_reinos": 1, "sucesos": 1, "meta_aliados": 0, "meta_fryhtans": 0, "meta_poblacion": 0, "cuanta_poblacion": 100,
			"meta_economia": 0, "cuanta_economia": 300, "meta_puntaje": 0, "cuanto_puntaje": 600, "meta_plazo": 0, "cuantos_anios": 20}
	m.comprobar(p.empezar({"modo": "nueva", "semilla": 42, "ajustes": ajustes}, 0), "empieza otra partida, con el mapa sin explorar")
	await m._cuadros(20)
	var mio: PackedInt32Array = m.pueblos()[0]
	p.sim.reclutar(mio[Simulacion.PUEBLO_RECNO], mio[Simulacion.PUEBLO_RAZA])
	var sale := func() -> int:
		for u: PackedInt32Array in m.filas(p.sim.unidades(), Simulacion.UNIDAD_CAMPOS):
			if u[Simulacion.UNIDAD_PROPIA] and i.entidades.lugares.has(u[0]):
				return u[0]
		return 0
	await m.esperar(func() -> bool: return sale.call() != 0, 200, "sale uno del pueblo")
	await m._pausa(true)
	var id: int = sale.call()
	if not id:
		return
	var desde := Vector2i(_donde(id) + Vector2.ONE * Mapa3D.MITAD)
	var vistos := 0
	var a_lo_oscuro := desde
	for va: Vector2i in [Vector2i(40, 10), Vector2i(-40, 10), Vector2i(10, 40), Vector2i(10, -40), Vector2i(34, 34), Vector2i(-34, -34), Vector2i(-34, 34), Vector2i(34, -34)]:
		if not Rect2i(4, 4, 192, 192).has_point(desde + va):
			continue
		i.eleccion.elegir("u", [id])
		i.eleccion.mandar_a(desde + va)
		await m._cuadros(6)
		var r: Dictionary = i.marcas._rutas.get(id, {})
		if r.is_empty() or r.sale == Vector2.INF or i.marcas._conocido(r.fin):
			continue
		vistos += 1
		a_lo_oscuro = desde + va
		m.comprobar(r.oscuro != Vector2.INF and i.marcas._conocido(r.oscuro), "a lo que no se exploró, el camino se corta en lo último que se conoce")
		var medio: Vector2 = (_donde(id) + r.fin) / 2.0
		i.camara.mirar(medio.x, medio.y, 62.0)
		await m._cuadros(40)
		if not m.carpeta or DisplayServer.get_name() == "headless":
			continue
		if vistos == 1:
			await m._guardar("rutas-sin-explorar")
		# con la cinta y sin ella: donde no se conoce, la imagen tiene que ser la misma
		await RenderingServer.frame_post_draw
		var con: Image = m.get_viewport().get_texture().get_image()
		i.suelo._rutas.visible = false
		await m._cuadros(3)
		await RenderingServer.frame_post_draw
		var sin: Image = m.get_viewport().get_texture().get_image()
		i.suelo._rutas.visible = true
		var delata := 0
		var miro := 0
		for x: Array in _dibujado():
			for k in 5:
				var q: Vector2 = (x[0] as Vector2).lerp(x[1], k / 4.0)
				var lejos := range(9).all(func(n: int) -> bool: return not i.marcas._conocido(q + Vector2(n % 3 - 1, n / 3 - 1) * 1.5))
				var e := Vector2i(m.en_pantalla(q + Vector2.ONE * Mapa3D.MITAD) * i.escala)
				if lejos and Rect2i(4, 4, con.get_width() - 8, con.get_height() - 8).has_point(e):
					miro += 1
					var d := con.get_pixelv(e) - sin.get_pixelv(e)
					delata += int(absf(d.r) + absf(d.g) + absf(d.b) > 0.02)
		m.comprobar(miro > 5 and delata == 0, "y en lo negro no se ve por dónde va: %d puntos mirados, %d delatan" % [miro, delata])
	m.comprobar(vistos > 0, "hubo a dónde mandarlo: %d" % vistos)
	# y un grupo: una sola raya, y que se vea hasta dónde
	await m._pausa(false)
	var mios := func() -> Array:
		return i.entidades.lugares.keys().filter(func(cual: int) -> bool: return i.indice.clase(cual) == "u" and i.indice.es_propio(cual) and i.indice.unidades[i.indice.fila(cual) + Simulacion.UNIDAD_CLASE] == 72)
	for k in 8:
		p.sim.reclutar(mio[Simulacion.PUEBLO_RECNO], mio[Simulacion.PUEBLO_RAZA])
		await m.esperar(func() -> bool: return mios.call().size() >= k + 2, 100, "sale otro")
	await m._pausa(true)
	var c := Vector2i(_donde(id) + Vector2.ONE * Mapa3D.MITAD)
	await _mandar_y_mirar("a lo no explorado", [[mios.call(), [a_lo_oscuro - c]]], c, Vector2i.ONE)
	m.comprobar(i.marcas.rumbos.size() == _solas() and _solas() < 4 and not i.marcas._manda.is_empty(), "a lo no explorado va una raya por cada camino dibujado: %d de %d" % [i.marcas.rumbos.size(), _solas()])
	var medio: Vector2 = Vector2(a_lo_oscuro) - Vector2.ONE * Mapa3D.MITAD
	i.camara.mirar(medio.x, medio.y, 40.0)
	await m._cuadros(20)
	if m.carpeta:
		await m._guardar("rutas-grupo-sin-explorar")
