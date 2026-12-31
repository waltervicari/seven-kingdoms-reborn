# La tecla Suprimir, como la aprieta quien juega: una persona, una caravana, un arma y un barco caen a la vista como si los mataran, con su sangre y sus restos,
# y un edificio terminado y una obra se derrumban. Ninguno desaparece. Las reglas son las de licenciar, vender y dejar la obra: la plata y la reputación no cambian acá.
# La corre probar_mouse.gd con --solo=suprimir, sobre TODAS.SAV: ./sk probar detodo3d. GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

const CLASES := {72: "persona", 67: "caravana", 87: "arma", 83: "barco"}
const SUENA := {72: "DEATH", 67: "CM_DIE", 87: "W__DIE", 83: "SINK"}
const FOTOS := [2, 10, 22, 45, 100]
const DEL_DERRUMBE := [2, 45, 100, 170, 260]      # cuadros de pantalla, de a 1/30 s, desde que la simulación lo borró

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
	await _coronar()
	p.sonido.anotar = true
	for clase: int in CLASES:
		await _unidad(clase)
	await _varias()
	await _edificio(false)
	await _empezar_una_obra()
	await _edificio(true)


# Sin rey, el panel de una persona sólo ofrece la corona
func _coronar() -> void:
	for u: PackedInt32Array in m.filas(sim.unidades(), Simulacion.UNIDAD_CAMPOS):
		if u[Simulacion.UNIDAD_PROPIA] and sim.puedo(Simulacion.ORDEN_CORONAR, PackedInt32Array(), PackedInt32Array([u[Simulacion.UNIDAD_RECNO]])) == 0:
			sim.ordenar(Simulacion.ORDEN_CORONAR, PackedInt32Array(), PackedInt32Array([u[Simulacion.UNIDAD_RECNO]]))
			p.orden_dada()
			await m._cuadros(4)
			return


# La partida no trae ninguna: el primero que pueda levanta un fuerte lo más cerca posible, y se espera a que vaya por la mitad
func _empezar_una_obra() -> void:
	for u: PackedInt32Array in m.filas(sim.unidades(), Simulacion.UNIDAD_CAMPOS):
		if not u[Simulacion.UNIDAD_PROPIA] or u[Simulacion.UNIDAD_CLASE] != 72:
			continue
		var c := Vector2i(m.casillero(u))
		for lejos in range(1, 9):
			for x in range(-lejos, lejos + 1):
				for y in range(-lejos, lejos + 1):
					var donde := PackedInt32Array([u[Simulacion.UNIDAD_RECNO], 5, c.x + x, c.y + y])
					if maxi(absi(x), absi(y)) != lejos or sim.puedo(Simulacion.ORDEN_CONSTRUIR, PackedInt32Array(), donde) != 0:
						continue
					sim.ordenar(Simulacion.ORDEN_CONSTRUIR, PackedInt32Array(), donde)
					p.orden_dada()
					p.poner_velocidad(30)
					for k in 400:
						await m._cuadros(1)
						for e: PackedInt32Array in m.filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS):
							if e[Simulacion.EDIFICIO_PROPIO] and e[Simulacion.EDIFICIO_EN_OBRA] and e[Simulacion.EDIFICIO_VIDA] * 2 > e[Simulacion.EDIFICIO_VIDA_MAX]:
								return
					return


# Elegido y de cerca, Suprimir, y que sí si pregunta. Falso si no pasó nada
func _suprimir(clase: String, ids: Array[int], ancho: float) -> bool:
	i.eleccion.vaciar()
	i.eleccion.elegir(clase, ids)
	i.ir_a(ids[0])
	i.camara.mirar(i.camara.blanco.x, i.camara.blanco.y, ancho, 0.0, i.camara.giro)
	p.poner_velocidad(12)
	await m._cuadros(20)
	await m._tecla(KEY_DELETE)
	if i.menu.visible:
		await m._tecla(KEY_ENTER)
	for k in 60:
		if not i.indice.esta(ids[0]):
			return true
		await m._cuadros(1)
	return false


func _cayendo(id: int) -> Entidades3D.Ser:
	for s in p.entidades._cuerpos:
		if s.id == id:
			return s
	return null


func _mias(clase: int) -> Array[int]:
	var r: Array[int] = []
	for u: PackedInt32Array in m.filas(sim.unidades(), Simulacion.UNIDAD_CAMPOS):
		if u[Simulacion.UNIDAD_CLASE] == clase and u[Simulacion.UNIDAD_PROPIA] and u[Simulacion.UNIDAD_ACCION] != Entidades3D.MUERE \
				and sim.puedo(Simulacion.ORDEN_DESBANDAR, PackedInt32Array([u[Simulacion.UNIDAD_RECNO]]), PackedInt32Array()) == 0:
			r.append(u[Simulacion.UNIDAD_ID])
	var techos: Array = p.entidades._obras.values().map(func(o: Dictionary) -> Rect2i: return o.huella)
	var lejos := func(id: int) -> float:      # la que está más a campo abierto primero, que se vea
		var c := Vector2(i.indice.huella(id).position)
		return techos.map(func(h: Rect2i) -> float: return c.distance_to(Vector2(h.get_center()))).min()
	r.sort_custom(func(a: int, b: int) -> bool: return lejos.call(a) > lejos.call(b))
	return r


func _unidad(clase: int) -> void:
	var que: String = CLASES[clase]
	var hay := _mias(clase)
	if not m.comprobar(hay.size() > 0, "hay %s para suprimir" % que):
		return
	p.sonido.pedidos.clear()
	var charcos := p.entidades.sangre.charcos
	if not m.comprobar(await _suprimir("u", [hay[0]] as Array[int], 11.0), "Suprimir: se va la unidad (%s)" % que):
		return
	var s := _cayendo(hay[0])
	if not m.comprobar(s != null and s.accion == Entidades3D.MUERE, "Suprimir: cae a la vista y no desaparece (%s)" % que):
		return
	var van := 0
	for k: int in FOTOS:
		await m._cuadros(k - van)
		van = k
		if k == FOTOS[1]:
			m.comprobar(s.clip.begins_with("morir") and _cayendo(hay[0]) != null, "Suprimir: a los %d cuadros está cayendo (%s): «%s»" % [k, que, s.clip])
		await m._guardar("%s-%03d" % [que, k])
	var suenan := Array(p.sonido.pedidos).filter(func(q: String) -> bool: return SUENA[clase] in q)
	m.comprobar(suenan.size() > 0, "Suprimir: se oye (%s): %s" % [que, ", ".join(suenan)])
	if clase == 72:
		m.comprobar(p.entidades.sangre.charcos == charcos + 1, "Suprimir: queda su charco")
	if clase != 83:
		m.comprobar(p.entidades.restos.lista.size() > 0 or _cayendo(hay[0]) != null, "Suprimir: quedan sus restos (%s)" % que)


func _varias() -> void:
	var van := _mias(72).slice(0, 5)
	if not m.comprobar(van.size() > 1, "hay varias personas para suprimir"):
		return
	m.comprobar(await _suprimir("u", van, 16.0), "Suprimir: se van todas")
	await m._cuadros(4)
	var caen := van.filter(func(id: int) -> bool: return _cayendo(id) != null)
	m.comprobar(caen.size() == van.size(), "Suprimir: de %d elegidas caen %d" % [van.size(), caen.size()])
	await m._cuadros(30)
	await m._guardar("varias")


func _edificio(en_obra: bool) -> void:
	var que := "obra" if en_obra else "edificio"
	for e: PackedInt32Array in m.filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS):
		if not e[Simulacion.EDIFICIO_PROPIO] or bool(e[Simulacion.EDIFICIO_EN_OBRA]) != en_obra:
			continue
		var id := e[Simulacion.EDIFICIO_ID]
		if not m.comprobar(await _suprimir("e", [id] as Array[int], 18.0), "Suprimir: se va el edificio (%s)" % que):
			return
		var cae: Array = p.entidades._se_van.filter(func(v: Dictionary) -> bool: return v.nodo.motivo == "destruido")
		m.comprobar(cae.size() > 0, "Suprimir: se derrumba (%s)" % que)
		var van := 0
		for k: int in DEL_DERRUMBE:
			await m._cuadros(k - van)
			van = k
			await m._guardar("%s-%03d" % [que, k])
		return
	m.comprobar(false, "hay un edificio para suprimir (%s)" % que)
