# Los tres terrenos y la nieve (G-17): que el normal, el nevado y el árido se vean cada uno como lo que es, y que la nieve del suelo siga a la simulación. La llama
# comprobar3d.gd con --prueba=terrenos. Necesita la placa: mira el mapa dibujado desde arriba, un color por casillero, y no le pregunta nada a Mundos3D ni a
# Nieve3D: si una textura, una paleta o el parámetro de la nieve dejan de llegar a la pantalla, acá se nota.
#
# El mapa es el mismo en los tres (la misma semilla), así que se compara casillero contra casillero. GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

const SEMILLA := 42
const VERANO := 300                # paso del 1 de julio: en ninguno hay nieve en el suelo
const PASOS_DE_NIEVE := 3400       # desde ahí hasta el verano siguiente, como mucho: nieva y se derrite en el normal y en el nevado
const PX := 4                      # píxeles por casillero de la foto
const LUGARES := ["llano", "meseta", "risco", "orilla", "arboles"]
# La distancia más chica que puede haber entre dos terrenos en cada lugar, en Lab: 2 es lo que apenas se nota. Es la mitad de la más chica que se midió
const SE_DISTINGUEN := {"llano": 7.0, "meseta": 8.0, "risco": 4.0, "orilla": 6.0, "arboles": 11.0}

var p: Partida3D
var falla: Callable
var _camara: SubViewport


func _init(partida: Partida3D, avisa: Callable) -> void:
	p = partida
	falla = avisa


func correr() -> Dictionary:
	p.set_process(false)
	Engine.time_scale = 0.0              # el tiempo de los sombreadores, quieto: que ni el viento ni las olas cuenten como un cambio
	_poner_camara()
	var fotos := {}
	var r := {"colores": {}, "nieve": {}}
	for t in [1, 2, 3]:
		_comprobar(p.empezar({"semilla": SEMILLA, "reinos": 2, "terreno": t}, VERANO), "no empezó la partida del terreno %d" % t)
		p.set_process(false)
		fotos[t] = await _foto()
		_comprobar(p.sim.estado().nieve_suelo == 0, "en el terreno %d ya hay nieve en julio" % t)
		r.colores[t] = _por_lugar(fotos[t], _casilleros())
		if t != 3:
			r.nieve[t] = await _un_invierno(fotos[t], r.colores[t])
		else:
			for k in 3650:
				p.sigue = p.sim.paso()
				if p.sim.estado().nieve_suelo > 0 or p.sim.estado().nieve > 0:
					falla.call("en el árido nieva")
					break
	_como_lo_que_son(r.colores)
	r["distancias"] = _se_distinguen(r.colores)
	# el normal con toda la nieve encima no puede pasar por el nevado
	var nevando := _lejos(r.nieve[1].lleno.get("llano", Color.WHITE), r.colores[2].llano)
	r["normal_nevado"] = nevando
	_comprobar(nevando > SE_DISTINGUEN.llano, "el normal con toda la nieve se ve como el nevado: %.1f" % nevando)
	r["huellas"] = await _las_huellas()
	Engine.time_scale = 1.0
	_camara.queue_free()
	for que: Dictionary in [r.colores[1], r.colores[2], r.colores[3], r.nieve[1].lleno, r.nieve[2].lleno]:
		for l: String in que:
			que[l] = "#" + (que[l] as Color).to_html(false)
	return r


# Las huellas en la nieve: las deja lo que camina, a la vista y donde hay nieve; pasado el tiempo no queda ninguna, y en el árido y en verano no hay
func _las_huellas() -> Dictionary:
	var r := {}
	for t in [1, 2, 3]:
		p.empezar({"semilla": SEMILLA, "reinos": 2, "terreno": t}, VERANO)
		p.set_process(false)
		for k in 1500:
			p.sigue = p.sim.paso()
			p.sim.foto()
			p.huellas.foto(p.sim, p.nieve.hay)
		r[t] = p.huellas.puestas
		if t != 2:
			_comprobar(r[t] == 0 and not p.huellas._nodo.visible, "terreno %d, sin nieve: hay %d huellas" % [t, r[t]])
			continue
		var tope: int = p.huellas._nodo.multimesh.instance_count
		_comprobar(r[t] > 20 and tope == Huellas3D.TOPES[Nivel3D.actual], "en el nevado nadie dejó huellas: %d, con un tope de %d" % [r[t], tope])
		# de cerca, donde se puso la última: desde arriba de todo, una pisada es mucho menos que un píxel
		var ojo := _camara.get_camera_3d()
		var ultima := p.huellas._nodo.multimesh.get_instance_transform(posmod(p.huellas._va - 1, tope)).origin
		ojo.position = Vector3(ultima.x, 30.0, ultima.z)
		ojo.size = 12.0
		var vistas := []
		for espera: float in [0.0, 100.0]:
			p.huellas.dibujar(espera, 0.0)
			p.huellas._nodo.visible = true
			var con := await _foto(false)
			p.huellas._nodo.visible = false
			vistas.append(_cuantos_cambian(con, await _foto(false)))
		r["se ven"] = vistas
		_comprobar(vistas[0] > 200 and vistas[1] == 0, "en el nevado las huellas no se ven, o no se borran nunca: cambian %s píxeles" % [vistas])
		ojo.position = Vector3(0, 30, 0)
		ojo.size = Mapa3D.LADO
	return r


static func _cuantos_cambian(a: Image, b: Image) -> int:
	var son := 0
	for y in a.get_height():
		for x in a.get_width():
			var c := a.get_pixel(x, y) - b.get_pixel(x, y)
			if absf(c.r) + absf(c.g) + absf(c.b) > 0.012:
				son += 1
	return son


func _comprobar(bien: bool, que: String) -> void:
	if not bien:
		falla.call(que)


# ---------- mirar

func _poner_camara() -> void:
	_camara = SubViewport.new()
	_camara.size = Vector2i.ONE * Mapa3D.LADO * PX
	_camara.world_3d = p.get_world_3d()
	_camara.render_target_update_mode = SubViewport.UPDATE_DISABLED
	p.add_child(_camara)
	var c := Camera3D.new()
	c.projection = Camera3D.PROJECTION_ORTHOGONAL
	c.size = Mapa3D.LADO
	c.near = 1.0
	c.far = 60.0
	c.rotation_degrees.x = -90
	c.position.y = 30.0
	_camara.add_child(c)
	c.current = true


# El mapa entero desde arriba, sin lo que se construye ni lo que camina, y un píxel por casillero; o todos los que son
func _foto(chica := true) -> Image:
	while p.mapa.relieve.continuar(Relieve.SECTORES * Relieve.SECTORES).size():
		pass
	for g in ["construcciones", "marcadores", "tropa"]:
		for n in p.get_tree().get_nodes_in_group(g):
			n.visible = false
	p.niebla.visible = false
	p.nieve._copos.visible = false       # los que caen se miran aparte
	p.interfaz.lluvia.empezar(0)         # y la lluvia también: una partida que empieza lloviendo ya tiene el suelo mojado, y acá se compara seco
	_camara.render_target_update_mode = SubViewport.UPDATE_ONCE
	for i in 2:
		await p.get_tree().process_frame
	await RenderingServer.frame_post_draw
	var i := _camara.get_texture().get_image()
	i.convert(Image.FORMAT_RGB8)
	while chica and i.get_width() > Mapa3D.LADO:
		i.shrink_x2()
	return i


# Los casilleros de cada lugar: lejos de todo lo construido, y los del llano y la meseta, lejos de los árboles. Los mismos en los tres terrenos no pueden ser,
# porque los árboles y los pueblos son otros, pero son miles
func _casilleros() -> Dictionary:
	var celdas := p.mapa.relieve.celdas()
	var cosas := p.sim.capa(Simulacion.CAPA_COSAS)
	var r := {}
	for l in LUGARES + ["agua", "no_se_junta"]:
		r[l] = PackedInt32Array()
	var suelo := p.sim.capa(Simulacion.CAPA_SUELO)
	const L := Mapa3D.LADO
	for z in range(3, L - 3):
		for x in range(3, L - 3):
			var c := z * L + x
			var que := cosas[c] & 15
			var agua := 0
			var tapado := false
			for v in [-L - 1, -L, -L + 1, -1, 0, 1, L - 1, L, L + 1]:
				agua += int(celdas[c + v] == Relieve.AGUA)
				tapado = tapado or (cosas[c + v] & 15) in [2, 3, 4, 5, 15] or cosas[c + v] >> 4 in [1, 3]
			if que == 2 and agua == 0:
				r.arboles.append(c)
			elif celdas[c] == Relieve.COLINA:
				r.risco.append(c)
			elif celdas[c] == Relieve.AGUA:
				if agua == 9:
					r.agua.append(c)
			elif tapado:
				continue
			elif agua:
				r.orilla.append(c)
			elif celdas[c] == Relieve.LLANO:
				r.llano.append(c)
			elif celdas[c] == Relieve.MESETA:
				r.meseta.append(c)
			if not suelo[c] & 128 and not tapado and celdas[c] != Relieve.AGUA and agua > 2:
				r.no_se_junta.append(c)
	return r


func _por_lugar(i: Image, casilleros: Dictionary) -> Dictionary:
	var r := {}
	for l: String in casilleros:
		var suma := Vector3.ZERO
		for c: int in casilleros[l]:
			var q := i.get_pixel(c % Mapa3D.LADO, c / Mapa3D.LADO)
			suma += Vector3(q.r, q.g, q.b)
		suma /= maxf(casilleros[l].size(), 1)
		_comprobar(casilleros[l].size() > 100, "hay sólo %d casilleros de %s que mirar" % [casilleros[l].size(), l])
		r[l] = Color(suma.x, suma.y, suma.z)
	return r


# Cuánto se parecen dos colores a la vista: distancia en Lab
static func _lejos(a: Color, b: Color) -> float:
	return _lab(a).distance_to(_lab(b))


static func _lab(c: Color) -> Vector3:
	var l := c.srgb_to_linear()
	var f := func(v: float) -> float: return pow(v, 1.0 / 3.0) if v > 0.008856 else 7.787 * v + 16.0 / 116.0
	var x: float = f.call((0.4124 * l.r + 0.3576 * l.g + 0.1805 * l.b) / 0.9505)
	var y: float = f.call(0.2126 * l.r + 0.7152 * l.g + 0.0722 * l.b)
	var z: float = f.call((0.0193 * l.r + 0.1192 * l.g + 0.9505 * l.b) / 1.089)
	return Vector3(116.0 * y - 16.0, 500.0 * (x - y), 200.0 * (y - z))


# ---------- los tres terrenos

func _se_distinguen(colores: Dictionary) -> Dictionary:
	var r := {}
	for l: String in LUGARES:
		r[l] = []
		for par: Array in [[1, 2], [1, 3], [2, 3]]:
			var d := _lejos(colores[par[0]][l], colores[par[1]][l])
			r[l].append(snappedf(d, 0.1))
			_comprobar(d > SE_DISTINGUEN[l], "%s: el terreno %d y el %d se ven iguales (%.1f)" % [l, par[0], par[1], d])
	return r


# No alcanza con que sean distintos: el normal es verde, el nevado blanco y el árido pardo
func _como_lo_que_son(colores: Dictionary) -> void:
	for l: String in ["llano", "meseta"]:
		var n: Vector3 = _lab(colores[1][l])
		var b: Vector3 = _lab(colores[2][l])
		var a: Vector3 = _lab(colores[3][l])
		_comprobar(b.x > 70.0 and Vector2(b.y, b.z).length() < 12.0, "%s: el nevado no es blanco, %s" % [l, b])
		_comprobar(a.z > 18.0 and a.y > n.y + 3.0 and a.x > 40.0 and a.x < 78.0, "%s: el árido no es pardo, %s" % [l, a])
		if l == "llano":
			_comprobar(n.y < -4.0 and n.z > 15.0, "el llano del normal no es verde, %s" % n)


# ---------- la nieve

# De un verano al otro, mirando cada vez que la simulación cambió bastante. Lo que se ve tiene que ir con ella: más blanco cuando se junta, menos cuando se
# derrite, y al final como antes; y donde el casillero no la deja, nada
func _un_invierno(antes: Image, colores: Dictionary) -> Dictionary:
	var t: int = p.sim.estado().terreno
	var casilleros := _casilleros()
	var donde := "llano" if t == 1 else "risco"      # el suelo del nevado ya es blanco: se nota en la piedra
	var vistas := []                     # [cuánta dice la simulación, cuánto se blanqueó ahí, cuánto donde no se junta]
	var lleno := {}
	var ultima := 0.0
	var mayor_salto := 0.0
	for k in PASOS_DE_NIEVE:
		p._paso()
		var e := p.sim.estado()
		var hay: float = e.nieve_suelo / float(0x1800)
		if absf(hay - ultima) < 0.24 and not (hay != ultima and hay in [0.0, 1.0]):
			continue
		ultima = hay
		p._mostrar_foto(0.08)
		_comprobar(is_equal_approx(p.nieve._cae, e.nieve / 8.0), "terreno %d: nieva con fuerza %d y los copos no lo saben" % [t, e.nieve])
		var cuadros := 0
		while absf(p.nieve.hay - hay) > 0.001 and cuadros < 400:      # con el tiempo de verdad, a 30 cuadros por segundo
			var era := p.nieve.hay
			p.nieve.dibujar(1.0 / 30.0, p.camara.centro(), p.camara.ancho)
			mayor_salto = maxf(mayor_salto, absf(p.nieve.hay - era))
			cuadros += 1
		_comprobar(cuadros < 100, "terreno %d: la nieve del suelo no llega a lo que dice la simulación en 3 segundos" % t)
		var i := await _foto()
		var va := _por_lugar(i, casilleros)
		vistas.append([snappedf(hay, 0.01), snappedf(_mas_blanco(antes, i, casilleros[donde]), 0.001), snappedf(_mas_blanco(antes, i, casilleros.no_se_junta), 0.001)])
		if hay == 1.0 and lleno.is_empty():
			lleno = va
		if hay == 0.0 and not lleno.is_empty():
			break
	_comprobar(mayor_salto < 0.03, "terreno %d: la nieve cambia de golpe, %.3f en un cuadro" % [t, mayor_salto])
	_comprobar(not lleno.is_empty() and vistas[-1][0] == 0.0, "terreno %d: en un año no se llenó de nieve o no se derritió: %s" % [t, vistas])
	var tope: float = vistas.map(func(v: Array) -> float: return v[1]).max()
	_comprobar(tope > (0.10 if t == 1 else 0.03), "terreno %d: con toda la nieve, el suelo no se ve más blanco (%.3f)" % [t, tope])
	for a: Array in vistas:
		for b: Array in vistas:
			if a[0] > b[0] + 0.15:
				_comprobar(a[1] > b[1] - 0.003, "terreno %d: con %.2f de nieve se ve menos que con %.2f: %.3f y %.3f" % [t, a[0], b[0], a[1], b[1]])
	_comprobar(absf(vistas[-1][1]) < 0.12 * tope, "terreno %d: se derritió y el suelo no quedó como antes: %.3f" % [t, vistas[-1][1]])
	var donde_no: float = vistas.map(func(v: Array) -> float: return absf(v[2])).max()
	_comprobar(donde_no < 0.2 * tope, "terreno %d: se junta donde la simulación no la deja: %.3f contra %.3f" % [t, donde_no, tope])
	await _copos(t)
	return {"vistas": vistas, "lleno": lleno, "salto": snappedf(mayor_salto, 0.001)}


# Cuánto subió lo más oscuro de los tres colores, que es lo que hace blanco a un color: 0, nada
func _mas_blanco(antes: Image, ahora: Image, casilleros: PackedInt32Array) -> float:
	var suma := 0.0
	for c in casilleros:
		var a := antes.get_pixel(c % Mapa3D.LADO, c / Mapa3D.LADO)
		var b := ahora.get_pixel(c % Mapa3D.LADO, c / Mapa3D.LADO)
		suma += minf(b.r, minf(b.g, b.b)) - minf(a.r, minf(a.g, a.b))
	return suma / casilleros.size()


# Los que caen: se ven cuando nieva, más cuanto más fuerte, y ninguno cuando no
func _copos(t: int) -> void:
	var cuantos := {}
	for n: int in [0, 1, 4, 8]:
		p.nieve._cae = n / 8.0           # a cuánto nieva lo dice la simulación; acá, uno por uno, sin esperar a que haga tanto frío
		for k in 90:
			p.nieve.dibujar(1.0 / 30.0, p.camara.centro(), p.camara.ancho)
		await p.get_tree().process_frame
		await RenderingServer.frame_post_draw
		var con := p.get_viewport().get_texture().get_image()
		p.nieve._copos.visible = false
		await p.get_tree().process_frame
		await RenderingServer.frame_post_draw
		var sin_copos := p.get_viewport().get_texture().get_image()
		var distintos := 0
		for y in range(60, con.get_height() - 80, 3):
			for x in range(10, con.get_width() - 320, 3):
				distintos += int(absf(con.get_pixel(x, y).get_luminance() - sin_copos.get_pixel(x, y).get_luminance()) > 0.02)
		cuantos[n] = distintos
	_comprobar(cuantos[0] == 0 and cuantos[1] > 40 and cuantos[4] > cuantos[1] and cuantos[8] > cuantos[4], "terreno %d: la nieve que cae no sigue a la simulación: %s" % [t, cuantos])
	p.nieve.foto(p.sim, true)
