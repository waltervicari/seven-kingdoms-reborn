# Qué le cuesta a la placa una batalla: --prueba=batalla, en res://escenas/medir3d.tscn y con pruebas/unidades/batalla-48.SAV. A los --segundos=12 de pelea para la
# partida, mide como está y después sacando o cambiando una cosa por vez, siempre contra otra medida de como estaba. No entra en "probar todo".
# --viva: la pelea sigue, en Automática, y dice cuándo se achica y cuándo vuelve lo que hace Nitidez3D, y cuánto tardó el cuadro en el que lo hizo.
# GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

var p: Partida3D
var v: Viewport
var falla: Callable


func _init(partida: Partida3D, avisa: Callable) -> void:
	p = partida
	falla = avisa
	v = p.get_viewport()


func correr() -> Dictionary:
	RenderingServer.viewport_set_measure_render_time(v.get_viewport_rid(), true)
	var medio := _medio()
	p.camara.mirar(medio.x, medio.y, float(p.argumentos.get("ancho", "24")))
	p.poner_velocidad(1)
	p.set_process(true)
	var pasos := int(float(p.argumentos.get("segundos", "12")) * 30.0)
	for k in pasos:
		p._paso()
		p._mostrar_foto(1.0 / 30.0)
		if k % 10 == 0:
			await p.get_tree().process_frame
	medio = _medio()
	p.camara.mirar(medio.x, medio.y, float(p.argumentos.get("ancho", "24")))
	if p.argumentos.has("viva"):
		return await _viva()
	p.poner_velocidad(0)
	for k in 40:
		await p.get_tree().process_frame
	if p.argumentos.has("salida"):
		v.get_texture().get_image().save_jpg(p.argumentos.salida.path_join("batalla.jpg"))
	var r := {"fallas": 0, "nivel": Nivel3D.actual, "cuadro_ms": 0.0}
	var t := Time.get_ticks_usec()
	for k in 60:
		await p.get_tree().process_frame
	r.cuadro_ms = snappedf((Time.get_ticks_usec() - t) / 60000.0, 0.1)
	var e := p.entidades
	var tropas: Array = e.gente.todas() + e.unidades.todas()
	var sin := func(que: Array) -> Array: return [func() -> void: que.map(func(n: Node3D) -> void: n.visible = false), func() -> void: que.map(func(n: Node3D) -> void: n.visible = true)]
	var escala := func(a: float, modo: int) -> Array: return [func() -> void: v.scaling_3d_mode = modo; v.scaling_3d_scale = a, func() -> void: v.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR; v.scaling_3d_scale = 1.0]
	for caso: Array in [["la gente", sin.call(tropas)], ["los restos", sin.call([e.restos])], ["la sangre", sin.call([e.sangre])], ["las plantas", sin.call([p.mapa.vegetacion])], ["entidades", sin.call([e])], ["mapa", sin.call([p.mapa])],
			["sombras", [func() -> void: p.sol.shadow_enabled = false, func() -> void: p.sol.shadow_enabled = true]],
			["msaa", [func() -> void: v.msaa_3d = Viewport.MSAA_DISABLED, func() -> void: v.msaa_3d = Viewport.MSAA_2X]],
			["0.85 fsr", escala.call(0.85, Viewport.SCALING_3D_MODE_FSR)], ["0.75 fsr", escala.call(0.75, Viewport.SCALING_3D_MODE_FSR)], ["0.85", escala.call(0.85, Viewport.SCALING_3D_MODE_BILINEAR)], ["0.75", escala.call(0.75, Viewport.SCALING_3D_MODE_BILINEAR)]]:
		var antes := await _placa()
		caso[1][0].call()
		var con := await _placa()
		caso[1][1].call()
		r[caso[0]] = [antes, con]
	return r


func _medio() -> Vector2:
	var u := p.sim.unidades()
	var suma := Vector2.ZERO
	var n := 0
	for i in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
		if u[i + Simulacion.UNIDAD_ACCION] == Entidades3D.ATACA:
			suma += Vector2(Entidades3D.mundo(u[i + Simulacion.UNIDAD_X]), Entidades3D.mundo(u[i + Simulacion.UNIDAD_Y]))
			n += 1
	return suma / n if n else p.camara.blanco


func _placa() -> float:
	for k in 8:
		await p.get_tree().process_frame
	var t := PackedFloat32Array()
	for k in 24:
		await p.get_tree().process_frame
		t.append(RenderingServer.viewport_get_measured_render_time_gpu(v.get_viewport_rid()))
	t.sort()
	return snappedf(t[8], 0.1)


func _viva() -> Dictionary:
	var n := p.nitidez
	n.mide = true
	n.calidad = "automatica"
	p.poner_velocidad(9)
	var r := {"fallas": 0, "nivel": Nivel3D.actual, "cambios": [], "ms": []}
	var hace := 0.0
	var era := n.achicado
	var antes := Time.get_ticks_usec()
	var suma := 0.0
	var cuantos := 0
	while hace < 18.0:
		await p.get_tree().process_frame
		var ms := (Time.get_ticks_usec() - antes) / 1000.0
		antes = Time.get_ticks_usec()
		if int(hace + ms / 1000.0) != int(hace):
			r.ms.append([int(hace), snappedf(suma / maxi(cuantos, 1), 0.1), p.entidades.peleando(p.camara.centro(), p.camara.radio())])
			suma = 0.0
			cuantos = 0
		hace += ms / 1000.0
		suma += ms
		cuantos += 1
		if n.achicado != era:
			era = n.achicado
			await p.get_tree().process_frame
			await p.get_tree().process_frame
			r.cambios.append([snappedf(hace, 0.1), era, v.scaling_3d_scale, snappedf((Time.get_ticks_usec() - antes) / 2000.0, 0.1)])
			if p.argumentos.has("salida"):
				v.get_texture().get_image().save_png(p.argumentos.salida.path_join("batalla-%d.png" % r.cambios.size()))
			antes = Time.get_ticks_usec()
		if hace > 10.0 and p.velocidad:
			p.poner_velocidad(0)
	if r.cambios.size() != 2 or r.cambios[0][1] >= 1.0 or r.cambios[1][1] != 1.0:
		falla.call("en la batalla no se achicó y volvió: %s" % [r.cambios])
	r.fallas = int(r.cambios.size() != 2)
	return r
