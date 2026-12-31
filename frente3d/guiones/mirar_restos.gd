# Mira los cuerpos caídos en una partida de verdad y deja las hojas en --salida=CARPETA: --prueba=mirar_restos, la llama comprobar3d.gd. No entra en "probar todo".
# --que=monstruos   los trece, caídos de espaldas y de cara, de recién caídos a los huesos: cada uno, un renglón. --solo=30,25: ésos (UNIDAD_TIPO)
# --que=gente       lo mismo con las personas, un renglón cada una y cada una con otra de las cuatro caídas. --solo=normanda:rey,china:minero
# --que=campo       las ochenta juntas, a la distancia de juego (--ancho=24), en cinco momentos: campo-0.jpg...
# --que=niebla      una hilera de cuerpos de toda edad, que empieza a la vista y termina bajo la niebla de guerra
# --que=obra        cuerpos donde la computadora está por construir, antes, apenas empieza la obra y después
# --que=cargar      cuerpos en el suelo, se guarda, se carga, y tienen que estar todos donde estaban
# --que=primero     cuánto tarda el cuadro en el que aparece, cae y se empieza a pudrir el primero de cada etnia: lo que se nota si la imagen se frena
# La ventana es de lo que mida un cuadro (--tamano de ./sk godot). 7k-moderno. GPL-3.0-or-later.
extends RefCounted

const CUADRO := 1.0 / 30.0

var p: Partida3D
var falla: Callable
var _numero := 5000000


func _init(partida: Partida3D, avisa: Callable) -> void:
	p = partida
	falla = avisa


func correr() -> Dictionary:
	DirAccess.make_dir_recursive_absolute(_salida())
	for i in Entidades3D.ENSAYO + 20:      # que la placa conozca todo y las texturas estén
		p._process(CUADRO)
		await p.get_tree().process_frame
	match p.argumentos.get("que", "monstruos"):
		"monstruos": return await _monstruos()
		"gente": return await _gente()
		"campo": return await _campo()
		"niebla": return await _niebla()
		"obra": return await _obra()
		"cargar": return await _cargar()
		"primero": return await _primero()
	return {"error": "no sé mirar " + p.argumentos.que}


func _salida() -> String:
	return p.argumentos.get("salida", "/tmp")


# Uno que recién empieza a caer, como lo deja la simulación cuando lo borra
func _cae(clase: int, tipo: int, donde: Vector2, rumbo: float, caida := "", aspecto := 0) -> Entidades3D.Ser:
	var e := p.entidades
	var s := Entidades3D.Ser.new()
	_numero += 1
	s.id = _numero
	s.azar = fmod(_numero * 0.61803, 1.0)
	s.clase = clase
	s.tipo = tipo
	s.movil = 76
	s.raza = tipo if clase == 72 else 0
	s.forma = Entidades3D._forma(clase, s.raza)
	s.gesto = Gestos.new(s.azar)
	s.tropa = e.gente.tropa(tipo, aspecto) if clase == 72 else e.unidades.tropa(tipo)
	s.color = Reino.COLORES[1 + _numero % 7]
	s.ahora = donde
	s.antes = donde
	s.visto_en = donde
	s.rumbo_ahora = deg_to_rad(rumbo)
	s.rumbo_antes = s.rumbo_ahora
	s.rumbo = s.rumbo_ahora
	s.accion = Entidades3D.MUERE
	s.cuadro = 1
	s.cuadros = 8
	s.falta = 1.0 if clase == 72 else 0.0
	s.gesto.seguir(donde, s.rumbo, 0.0, 0.0)      # si no, mira al sur
	if caida:
		s.lucha = Pelea3D.Lucha.new()
		s.lucha.cae = caida
	e._cuerpos.append(s)
	return s


func _sangra(s: Entidades3D.Ser) -> void:
	s.sangro = Sangre3D.sangra(s.clase, s.tipo)
	if s.sangro and Tropa.con_sangre:
		p.camara.mirar(s.ahora.x, s.ahora.y)      # lejos de la cámara no se anota
		p.entidades.sangre._caidos.append(s)
		p.entidades.dibujar(1.0, 0.0, 0.0, p.camara, p.camara.centro(), p.camara.radio())


# Pasa ese tiempo sin que ande la simulación
func _pasan(segundos: float) -> void:
	var e := p.entidades
	e.todas = true
	e.pausar(false)
	for k in ceili(segundos / CUADRO):
		e.dibujar(1.0, CUADRO, CUADRO * 12.0, p.camara, p.camara.centro(), p.camara.radio())
	await p.get_tree().process_frame


func _foto(x: float, y: float, ancho: float, grados: float) -> Image:
	p.camara.mirar(x, y, ancho, grados)
	p.entidades.pausar(true)
	p.entidades.dibujar(1.0, 0.0, 0.0, p.camara, p.camara.centro(), p.camara.radio() + 4.0)
	p.entidades.pausar(false)
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var i := p.get_viewport().get_texture().get_image()
	i.convert(Image.FORMAT_RGB8)
	return i


# Lugares llanos y vacíos de ese tamaño, separados
func _claros(cuantos: int, lado: Vector2i) -> Array[Vector2]:
	var cosas := p.sim.capa(Simulacion.CAPA_COSAS)
	var r: Array[Vector2] = []
	for y in range(8, Mapa3D.LADO - 8 - lado.y, 2):
		for x in range(8, Mapa3D.LADO - 8 - lado.x, 2):
			var medio := Vector2(x, y) + Vector2(lado) / 2.0 - Vector2.ONE * Mapa3D.MITAD
			if r.any(func(o: Vector2) -> bool: return o.distance_to(medio) < 9.0):
				continue
			var bien := true
			var alto := p.mapa.altura(medio.x, medio.y)
			for b in lado.y:
				for a in lado.x:
					var c := Vector2(x + a + 0.5, y + b + 0.5) - Vector2.ONE * Mapa3D.MITAD
					bien = bien and cosas[(y + b) * Mapa3D.LADO + x + a] == 0 and absf(p.mapa.altura(c.x, c.y) - alto) < 0.12 and alto > Mapa3D.AGUA + 0.1
				if not bien:
					break
			if bien:
				r.append(medio)
				if r.size() == cuantos:
					return r
	return r


func _monstruos() -> Dictionary:
	const EN := [0.4, 1.0, 2.5, 8.0, 15.0, 21.0, 28.0, 36.0]
	var cuales := Array((p.argumentos.solo as String).split_floats(",")).map(func(q: float) -> int: return int(q)) if p.argumentos.has("solo") else range(25, 38)
	var claros := _claros(cuales.size(), Vector2i(6, 4))
	var t := p.get_viewport().get_texture().get_image().get_size()
	var hoja := Image.create_empty(t.x * EN.size(), t.y * cuales.size(), false, Image.FORMAT_RGB8)
	var r := {}
	for k in cuales.size():
		for caida: String in ["morir", "morir_2"]:
			var tr: Tropa = p.entidades.unidades.tropa(cuales[k])
			if not tr.clips.has(caida):
				falla.call("%s no tiene %s" % [tr.name, caida])
				continue
			var s := _cae(77, cuales[k], claros[k] + Vector2(-1.25 if caida == "morir" else 1.25, 0.0), float(p.argumentos.get("rumbo", "20")), caida)
			_sangra(s)
			var fin := PeleaMonstruos.tronco(tr, "pecho", 0.75, caida, 99.0)
			r["%s %s" % [tr.name, caida]] = {"dura": snappedf(tr.clips[caida][1], 0.01), "toca": snappedf(PeleaMonstruos.llega_al_suelo(tr, caida), 0.01), "pecho": [snappedf(fin.x, 0.01), snappedf(fin.y, 0.01), snappedf(fin.z, 0.01)]}
	var va := 0.0
	for n in EN.size():
		await _pasan(EN[n] - va)
		va = EN[n]
		for k in cuales.size():
			hoja.blit_rect(await _foto(claros[k].x, claros[k].y, float(p.argumentos.get("ancho", "6")), float(p.argumentos.get("grados", "42"))), Rect2i(Vector2i.ZERO, t), Vector2i(n, k) * t)
	hoja.save_jpg(_salida().path_join("monstruos.jpg"), 0.9)
	var quedan := p.entidades.restos.lista.size()
	await _pasan(p.entidades.restos.dura)
	if p.entidades.restos.lista or p.entidades._cuerpos:
		falla.call("a los %.0f segundos quedan %d cuerpos" % [va + p.entidades.restos.dura, p.entidades.restos.lista.size() + p.entidades._cuerpos.size()])
	return {"claros": claros.size(), "restos": quedan, "caidas": r}


const CAIDAS: Array[String] = ["morir", "morir_2", "morir_3", "morir_4"]

func _gente() -> Dictionary:
	const EN := [0.5, 1.6, 6.0, 12.0, 17.0, 22.0, 28.0, 36.0]
	var quienes := (p.argumentos.solo as String).split(",")
	var claros := _claros(quienes.size(), Vector2i(3, 3))
	var t := p.get_viewport().get_texture().get_image().get_size()
	var hoja := Image.create_empty(t.x * EN.size(), t.y * quienes.size(), false, Image.FORMAT_RGB8)
	for k in quienes.size():
		var s := _cae(72, Gente.ETNIAS.find(quienes[k].get_slice(":", 0)), claros[k], float(p.argumentos.get("rumbo", "60")), CAIDAS[k % 4], Gente.ASPECTOS.find(quienes[k].get_slice(":", 1)))
		if not s.tropa.clips.has(CAIDAS[k % 4]):
			falla.call("%s no tiene %s" % [s.tropa.name, CAIDAS[k % 4]])
		_sangra(s)
	var va := 0.0
	for n in EN.size():
		await _pasan(EN[n] - va)
		va = EN[n]
		for k in quienes.size():
			hoja.blit_rect(await _foto(claros[k].x, claros[k].y, float(p.argumentos.get("ancho", "2.6")), float(p.argumentos.get("grados", "42"))), Rect2i(Vector2i.ZERO, t), Vector2i(n, k) * t)
	hoja.save_jpg(_salida().path_join("gente%s.jpg" % p.argumentos.get("nombre", "")), 0.9)
	return {"restos": p.entidades.restos.lista.size()}


func _campo() -> Dictionary:
	var medio := _claros(1, Vector2i(19, 11))
	if medio.is_empty():
		falla.call("no hay un claro tan grande")
		return {}
	var antes := RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED)
	var de: Array[Tropa] = []
	for raza in range(1, 11):
		for aspecto in 8:
			de.append(p.entidades.gente.tropa(raza, aspecto))
	await p.get_tree().process_frame
	var con := RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED)
	p.entidades.restos.preparar(de)
	await p.get_tree().process_frame
	await p.get_tree().process_frame
	var r := {"las_tropas_mb": (con - antes) / 1048576, "sus_restos_mb": (RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED) - con) / 1048576, "triangulos": []}
	for k in 80:
		_sangra(_cae(72, 1 + k % 10, medio[0] + Vector2(-8.1 + (k % 10) * 1.8, -4.2 + (k / 10) * 1.2), k * 77.0, CAIDAS[k * 7 % 4], k / 10))
	var va := 0.0
	for n in 5:
		await _pasan([1.5, 9.0, 16.0, 24.0, 33.0][n] - va)
		va = [1.5, 9.0, 16.0, 24.0, 33.0][n]
		(await _foto(medio[0].x, medio[0].y, float(p.argumentos.get("ancho", "24")), 0.0)).save_jpg(_salida().path_join("campo-%d.jpg" % n), 0.92)
		r.triangulos.append(p.entidades.restos.triangulos.values().reduce(func(a: int, b: Array) -> int: return a + b[1], 0))      # con el modelo de juego
	return r


# Ya caídos, y de esa edad: 0 recién, 1 nada
func _viejos(lugares: Array[Vector2], edades: Array[float]) -> void:
	var suyos := []
	for k in lugares.size():
		var s := _cae(72, 1 + k % 10, lugares[k], k * 77.0) if k % 3 else _cae(77, 25 + k % 13, lugares[k], k * 77.0)
		_sangra(s)
		suyos.append(s.id)
	await _pasan(3.5)
	var r := p.entidades.restos
	for u in r.lista:
		var k := suyos.find(u.id)
		if k >= 0:
			u.nace = Restos3D.reloj - edades[k] * r.dura
			u.fila[17] = u.nace
	r._toca = 0.0


func _niebla() -> Dictionary:
	var vista := p.sim.capa(Simulacion.CAPA_VISTA)
	var cosas := p.sim.capa(Simulacion.CAPA_COSAS)
	var libre := func(x: int, y: int) -> bool: return cosas[y * Mapa3D.LADO + x] == 0 and p.mapa.altura(x + 0.5 - Mapa3D.MITAD, y + 0.5 - Mapa3D.MITAD) > Mapa3D.AGUA + 0.1
	var mejor := Vector2i.ZERO
	var vale := 0
	for y in range(10, Mapa3D.LADO - 10):       # donde haya más lugar a los dos lados del borde: de uno se ve, del otro se conoce y ahora no se ve
		for x in range(14, Mapa3D.LADO - 14):
			var de_este := 0
			var del_otro := 0
			for a in range(-6, 6):
				var v := vista[y * Mapa3D.LADO + x + a]
				if libre.call(x + a, y) and v > 0:
					de_este += int(v > Entidades3D.RECORDADO)
					del_otro += int(v <= Entidades3D.RECORDADO)
			if mini(de_este, del_otro) > vale:
				vale = mini(de_este, del_otro)
				mejor = Vector2i(x, y)
	if vale < 3:
		var cuantos := {}
		for v in vista:
			cuantos[v] = cuantos.get(v, 0) + 1
		falla.call("no hay dónde: hace falta una partida de una persona, con algo explorado. %s" % cuantos)
		return {}
	var medio := Vector2(mejor) - Vector2.ONE * Mapa3D.MITAD + Vector2(0.0, 0.5)
	var donde: Array[Vector2] = []
	var edad: Array[float] = []
	for fila in range(-1, 2):
		for a in range(-6, 6):
			if libre.call(mejor.x + a, mejor.y + fila * 2):
				donde.append(medio + Vector2(a + 0.5, fila * 1.6))
				edad.append([0.05, 0.40, 0.70][posmod(a + fila, 3)])
	(await _foto(medio.x, medio.y, 15.0, 0.0)).save_jpg(_salida().path_join("niebla-sin.jpg"), 0.92)
	await _viejos(donde, edad)
	(await _foto(medio.x, medio.y, 15.0, 0.0)).save_jpg(_salida().path_join("niebla.jpg"), 0.92)
	return {"medio": [mejor.x, mejor.y], "restos": p.entidades.restos.lista.size()}


func _obras() -> Dictionary:
	var r := {}
	var e := p.sim.edificios()
	for i in range(0, e.size(), Simulacion.EDIFICIO_CAMPOS):
		r[e[i + Simulacion.EDIFICIO_ID]] = Rect2i(e[i + Simulacion.EDIFICIO_X1], e[i + Simulacion.EDIFICIO_Y1], e[i + Simulacion.EDIFICIO_X2] - e[i + Simulacion.EDIFICIO_X1] + 1, e[i + Simulacion.EDIFICIO_Y2] - e[i + Simulacion.EDIFICIO_Y1] + 1)
	return r


func _obra() -> Dictionary:
	const ANTES := 120
	var sim: Dictionary = JSON.parse_string(p.argumentos.sim)
	var hasta := p.pasos
	var habia := _obras()
	var h := Rect2i()
	var en := 0
	while h.size.x == 0 and p.pasos < hasta + 3000 and p.sigue:
		p._paso()
		var hay := _obras()
		for id: int in hay:
			if not habia.has(id) and p.pasos > hasta + ANTES + 10 and hay[id].size.x >= 3:
				h = hay[id]
				en = p.pasos
		habia.merge(hay)
	if en == 0:
		falla.call("nadie construyó nada")
		return {}
	p.empezar(sim, en - ANTES)                # la misma, otra vez, un rato antes
	p.camara.despejado = Rect2()
	var medio := Vector2(h.position) + Vector2(h.size) / 2.0 - Vector2.ONE * Mapa3D.MITAD
	var donde: Array[Vector2] = []
	var edad: Array[float] = []
	for y in range(-1, h.size.y + 1):
		for x in range(-1, h.size.x + 1):
			donde.append(Vector2(h.position) + Vector2(x + 0.5, y + 0.5) - Vector2.ONE * Mapa3D.MITAD)
			edad.append([0.05, 0.25, 0.45][donde.size() % 3])
	p.velocidad = 12
	p.fijo = 30.0
	p.camara.mirar(medio.x, medio.y, 9.0)
	await _viejos(donde, edad)
	var t := p.get_viewport().get_texture().get_image().get_size()
	var hoja := Image.create_empty(t.x * 3, t.y * 2, false, Image.FORMAT_RGB8)
	var n := 0
	var r := {"obra": [h.position.x, h.position.y, h.size.x, h.size.y], "en": en, "cuerpos": []}
	for pasos: int in [-3, 4, 14, 40, 90, 200]:
		while p.pasos < en + pasos and p.sigue:
			p._process(1.0 / 30.0)
			if p.pasos % 8 == 0:
				await p.get_tree().process_frame
		p.camara.mirar(medio.x, medio.y, 9.0)
		p.entidades.dibujar(p.alfa, 0.0, 0.0, p.camara, p.camara.centro(), p.camara.radio() + 4.0)
		await RenderingServer.frame_post_draw
		await RenderingServer.frame_post_draw
		var i := p.get_viewport().get_texture().get_image()
		i.convert(Image.FORMAT_RGB8)
		hoja.blit_rect(i, Rect2i(Vector2i.ZERO, t), Vector2i(n % 3, n / 3) * t)
		n += 1
		var debajo := 0
		for u in p.entidades.restos.lista:
			var c := Vector2i((u.lugar + Vector2.ONE * Mapa3D.MITAD).floor())
			debajo += int(h.has_point(c))
			if absf(u.fila[7] - p.mapa.altura(u.lugar.x, u.lugar.y)) > 0.35:
				falla.call("a los %d pasos, un cuerpo en %s quedó a %.2f del suelo" % [pasos, c, u.fila[7] - p.mapa.altura(u.lugar.x, u.lugar.y)])
		r.cuerpos.append([pasos, p.entidades.restos.lista.size(), debajo])
	if r.cuerpos[-1][2]:
		falla.call("quedan %d cuerpos adentro de la obra" % r.cuerpos[-1][2])
	hoja.save_jpg(_salida().path_join("obra.jpg"), 0.9)
	return r


func _cargar() -> Dictionary:
	var medio := _claros(1, Vector2i(10, 6))[0]
	var donde: Array[Vector2] = []
	var edad: Array[float] = []
	for k in 24:
		donde.append(medio + Vector2(-4.0 + (k % 8) * 1.15, -1.6 + (k / 8) * 1.5))
		edad.append([0.05, 0.40, 0.70][k % 3])
	await _viejos(donde, edad)
	var a := await _foto(medio.x, medio.y, 13.0, 0.0)
	var t := a.get_size()
	var hoja := Image.create_empty(t.x * 2, t.y, false, Image.FORMAT_RGB8)
	hoja.blit_rect(a, Rect2i(Vector2i.ZERO, t), Vector2i.ZERO)
	var habia := p.entidades.restos.lista.size()
	var ruta := _salida().path_join("CARGA.SAV")
	if not p.guardar(ruta, true) or not p.empezar({"partida": ruta}, 0):
		falla.call("no se pudo guardar o cargar")
		return {}
	p.camara.mirar(medio.x, medio.y, 13.0)
	for k in 30:
		p._process(CUADRO)
		await p.get_tree().process_frame
	hoja.blit_rect(await _foto(medio.x, medio.y, 13.0, 0.0), Rect2i(Vector2i.ZERO, t), Vector2i(t.x, 0))
	hoja.save_jpg(_salida().path_join("cargar.jpg"), 0.92)
	var quedan := p.entidades.restos.lista.size() + p.entidades._cuerpos.size() + p.entidades.sangre._manchas.size()
	var nodos := p.find_children("*", "Restos3D", true, false).size() + p.get_children().filter(func(n: Node) -> bool: return n is Entidades3D).size()
	if quedan < habia or nodos > 2:
		falla.call("al cargar, de %d cuerpos quedan %d cuerpos o manchas, y %d nodos" % [habia, quedan, nodos])
	for k in 5:                               # y en la partida cargada se muere y se pudre igual
		_cae(72, 1 + k * 2, medio + Vector2(-2.0 + k, 0.0), 40.0 * k)
	await _pasan(4.0)
	if p.entidades.restos.lista.size() < 5:
		falla.call("en la partida cargada, de 5 que caen quedan %d" % p.entidades.restos.lista.size())
	return {"habia": habia, "quedan": quedan}


# Lo que tarda el peor cuadro cuando aparece uno que no había, cuando pasa a ser restos y cuando cambia de modelo, contra el del medio de cuando no pasa nada
func _primero() -> Dictionary:
	var e := p.entidades
	var medio := _claros(1, Vector2i(10, 6))[0]
	p.set_process(true)
	p.velocidad = int(p.argumentos.get("anda", "0")) if p.argumentos.has("anda") else 12
	p.camara.mirar(medio.x, medio.y, 12.0)
	await _cuadros(60)
	var r := {"sin_nada": await _cuadros(200), "ya_estaban": e.gente.todas().size() + e.unidades.todas().size()}
	for q: Array in [[72, 6, 0], [72, 8, 1], [72, 10, 3], [72, 4, 5], [72, 5, 1], [72, 9, 3], [77, 26, 0], [77, 37, 0], [77, 32, 0]]:
		if q[0] == 72 and e.gente.tropas.has(q[1] * 100 + q[2]) or q[0] == 77 and e.unidades._tropas.has(Unidades.NOMBRES[q[1]]):
			continue
		var t := Time.get_ticks_usec()
		var tr: Tropa = e.gente.tropa(q[1], q[2]) if q[0] == 72 else e.unidades.tropa(q[1])
		var suyo := {"crear": snappedf((Time.get_ticks_usec() - t) / 1000.0, 0.1)}
		var s := _cae(q[0], q[1], medio, 20.0, "", q[2])
		_sangra(s)
		p.camara.mirar(medio.x, medio.y, 12.0)
		suyo.aparece = await _cuadros(8)
		suyo.preparado = e.restos._grupos.has(tr)
		var peor := 0.0
		while e.restos.lista.is_empty() or e.restos.lista[-1].id != s.id:
			suyo.entra = (await _cuadros(1))[1]      # el último es el cuadro en que pasó
			if e.restos.lista.is_empty() or e.restos.lista[-1].id != s.id:
				peor = maxf(peor, suyo.entra)
		suyo.cae = peor
		suyo.pasa = await _cuadros(4)
		var u := e.restos.lista[-1]
		for edad: float in [0.21, 0.32, 0.40, 0.64]:
			u.nace = Restos3D.reloj - edad * e.restos.dura
			u.fila[17] = u.nace
			e.restos._toca = 0.0
			suyo["a los %.2f" % edad] = (await _cuadros(5))[1]
		r[tr.name] = suyo
	for raza in range(1, 11):                 # y preparar los de una tropa, solo: lo que se le va al procesador
		for aspecto in 8:
			if not e.gente.tropas.has(raza * 100 + aspecto):
				var tr: Tropa = e.gente.tropa(raza, aspecto)
				var t := Time.get_ticks_usec()
				e.restos.preparar([tr])
				r.get_or_add("preparar", []).append(snappedf((Time.get_ticks_usec() - t) / 1000.0, 0.1))
	return r


# [el del medio, el peor], en milisegundos
func _cuadros(cuantos: int) -> Array:
	var v: Array[float] = []
	var t := Time.get_ticks_usec()
	for k in cuantos:
		await p.get_tree().process_frame
		var ahora := Time.get_ticks_usec()
		v.append((ahora - t) / 1000.0)
		t = ahora
	v.sort()
	return [snappedf(v[cuantos / 2], 0.1), snappedf(v[-1], 0.1)]
