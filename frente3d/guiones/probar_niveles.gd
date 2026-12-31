# Los cuatro niveles de calidad (G-74): que cada uno cambie de verdad lo que hace la placa, renglón por renglón de la tabla de docs/ESTANDAR-VISUAL.md, y que
# se juegue igual en todos. La llama comprobar3d.gd con --prueba=niveles, en la partida de ejemplo, que tiene persona, niebla y yacimientos. Necesita la placa.
#
# Lo que hace la placa se le pregunta al motor (triángulos, órdenes de dibujo, memoria) o se mira en la imagen, nunca a Nivel3D: si un renglón deja de
# llegar a la pantalla, la tabla seguiría diciendo lo mismo. El juego está en pausa y el tiempo de los sombreadores quieto: dos imágenes seguidas son iguales,
# y lo que cambie lo cambió el nivel. GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

const MIRADAS := {"de juego": 24.0, "de lejos": 58.0, "de cerca": 9.0}      # anchos, sobre lo del jugador
# Cada una se puede correr sola, con --solo=una,otra. La primera mide la placa: sin otra prueba al lado
const PARTES: Array[String] = ["niveles", "renglones", "mas renglones", "copos", "tormenta", "multitud", "tapados", "interfaz"]
const GRILLA := Vector2i(32, 18)

var p: Partida3D
var falla: Callable
var campos := {}                   # sector -> cuántas plantas de campo arado se ven en él: ver _cosas()


func _init(partida: Partida3D, avisa: Callable) -> void:
	p = partida
	falla = avisa


func correr() -> Dictionary:
	_elige_bien()
	var inventadas := _no_se_deja_enganar()
	_texturas_de_la_gente()
	p.set_process(true)
	p.poner_velocidad(0)
	for k in 1500:                       # los edificios que llegan con la partida empezada, primero: después nada cambia lo que se dibuja
		if not p.entidades.leyendo():
			break
		await p.get_tree().process_frame
	_comprobar(not p.entidades.leyendo(), "después de 1500 cuadros en pausa, todavía falta leer edificios")
	Engine.time_scale = 0.0
	RenderingServer.viewport_set_measure_render_time(p.get_viewport().get_viewport_rid(), true)
	var lugares := _lugares()
	var solo: String = p.argumentos.get("solo", "")
	var r := {"medidas inventadas": inventadas, "partes": {}}
	for parte: String in PARTES if solo == "" else solo.split(","):
		var desde := Time.get_ticks_msec()
		var van := Engine.get_process_frames()
		var antes := await _en_la_media(lugares) if parte in ["renglones", "mas renglones", "copos"] else []
		match parte:
			"niveles": r.merge(await _los_cuatro(lugares))
			"renglones":
				r["renglones"] = await _cada_renglon(lugares, 0)
				await _el_agua_y_el_suelo(lugares)
			"mas renglones": r["mas renglones"] = await _cada_renglon(lugares, 1)
			"copos": r["copos"] = await _los_copos(lugares)
			"tormenta": r["tormenta"] = load("res://guiones/probar_tormenta.gd").new(p, falla).correr()
			"multitud": await _la_multitud(lugares)
			"tapados": r["tapados"] = await _los_tapados(lugares)
			"interfaz": r["de la interfaz"] = await _la_interfaz_entera(lugares)
			_: falla.call("no hay ninguna parte que se llame %s" % parte)
		if antes:
			var ahora := await _en_la_media(lugares)
			var d := _distinta(antes[0], ahora[0])
			# de a mil triángulos, y uno de más no dice nada: al volver con la cámara se cuentan las llamas que arden fuera de cuadro, son 50, y a veces cruzan el millar
			_comprobar(d < 0.002 and absi(antes[1] - ahora[1]) <= 1, "después de «%s», la media no es la de antes: la imagen cambió %.4f, y %s ahora es %s" % [parte, d, antes.slice(1), ahora.slice(1)])
		r.partes[parte] = [snappedf((Time.get_ticks_msec() - desde) / 1000.0, 0.1), Engine.get_process_frames() - van]      # segundos y cuadros
		print("PARTE %s: %.1f s, %d cuadros" % [parte, r.partes[parte][0], r.partes[parte][1]])
	Engine.time_scale = 1.0
	return r


# Para saber si una parte dejó algo cambiado: la imagen de lo suyo en la media, y los triángulos
func _en_la_media(lugares: Dictionary) -> Array:
	p.nitidez.elegir("media", false)
	var r := await _firma(lugares["lo suyo"], 24.0)
	return [r[0], r[1]]


# Los cuatro niveles, mirados igual: lo que cambia, lo que no, la media de vuelta, y la medición automática, que se compara con estos mismos ms
func _los_cuatro(lugares: Dictionary) -> Dictionary:
	var hay := []
	for nivel in 4:
		p.nitidez.elegir(Nivel3D.NOMBRES[nivel], false)
		hay.append(await _mirar_todo(lugares))
		if p.argumentos.has("carpeta"):
			for m: String in hay[-1].imagenes:
				hay[-1].imagenes[m].save_jpg("%s/%s-%s.jpg" % [p.argumentos.carpeta, m, Nivel3D.NOMBRES[nivel]], 0.9)
	_comprobar(not hay[1].cosas["de lejos"]["piedras y arbustos"].is_empty(), "de lejos no se ve ninguna piedra ni arbusto de los que marcan por dónde no se pasa")
	# de dos campos iguales no puede haber uno con plantas y otro sin: en todos los niveles las tienen los mismos, aunque en la baja sean la mitad
	_comprobar(hay[1].campos.size() >= 3, "de lejos se ven plantas en %d lugares nada más" % hay[1].campos.size())
	for nivel in 4:
		for s: int in hay[1].campos:
			_comprobar(hay[1].campos[s] < 20 or hay[nivel].campos.get(s, 0) > hay[1].campos[s] * 0.25, "en la %s, el campo del sector %d tiene %d plantas, y en la media %d" % [Nivel3D.NOMBRES[nivel], s, hay[nivel].campos.get(s, 0), hay[1].campos[s]])
	_cambia_el_trabajo(hay)
	_se_juega_igual(hay)
	var otra := await _de_ida_y_vuelta(lugares, hay)
	Engine.time_scale = 1.0
	var medida := await _automatica(minf(hay[1].cuenta["de juego"].ms, otra.cuenta["de juego"].ms))
	Engine.time_scale = 0.0
	return {"niveles": hay.map(func(h: Dictionary) -> Dictionary: return h.cuenta), "automatica": medida, "tiempos": _los_tiempos(hay, otra, medida.ms)}


func _los_tapados(lugares: Dictionary) -> Dictionary:
	return await load("res://guiones/probar_tapados.gd").new(p, falla, _ir).correr(lugares["lo suyo"])


func _comprobar(bien: bool, que: String) -> void:
	if not bien:
		falla.call(que)


# ---------- qué se mira

# Lo del jugador, un yacimiento, un acantilado y una orilla: los más cercanos a lo suyo que se conozcan
func _lugares() -> Dictionary:
	var suyo: Vector2 = load("res://guiones/comprobar3d.gd").buscar(p, "fuerte")
	var r := {"lo suyo": suyo}
	var celdas := p.mapa.relieve.celdas()
	for que: Array in [["acantilado", Relieve.COLINA], ["agua", Relieve.AGUA]]:
		var mejor := 1e9
		for z in range(6, Mapa3D.LADO - 6):
			for x in range(6, Mapa3D.LADO - 6):
				var c := Vector2(x + 0.5, z + 0.5)
				if celdas[z * Mapa3D.LADO + x] == que[1] and c.distance_to(suyo) < mejor and p.mapa.relieve.conocido(Rect2i(x - 5, z - 5, 11, 11)):
					mejor = c.distance_to(suyo)
					r[que[0]] = c
	var e := p.sim.edificios()
	for i in range(0, e.size(), Simulacion.EDIFICIO_CAMPOS):
		if e[i + Simulacion.EDIFICIO_TIPO] == Mapa3D.PUERTO and not e[i + Simulacion.EDIFICIO_EN_OBRA]:      # tiene qué reflejarse en el agua
			r["puerto"] = Vector2(e[i + Simulacion.EDIFICIO_X1] + 1.5, e[i + Simulacion.EDIFICIO_Y1] + 1.5)
	var s := p.sim.sitios()
	for i in range(0, s.size(), Simulacion.SITIO_CAMPOS):
		if s[i + Simulacion.SITIO_TIPO] == 1 and not s[i + Simulacion.SITIO_TAPADO]:
			r["yacimiento"] = Vector2(s[i + Simulacion.SITIO_X] + 0.5, s[i + Simulacion.SITIO_Y] + 0.5)
	for que in ["acantilado", "agua", "yacimiento", "puerto"]:
		_comprobar(r.has(que), "en esta partida no hay %s que mirar" % que)
	return r


func _ir(donde: Vector2, ancho: float) -> void:
	p.camara.mirar(donde.x - Mapa3D.MITAD, donde.y - Mapa3D.MITAD, ancho)
	while not p.mapa.vegetacion.listo(p.camara.centro()):      # de corrido: de a un sector por cuadro, en la máxima es un minuto
		pass
	while p.entidades.ensayando():
		await p.get_tree().process_frame
	for i in 4:
		await p.get_tree().process_frame


func _imagen() -> Image:
	await RenderingServer.frame_post_draw
	return p.get_viewport().get_texture().get_image()


func _mirar_todo(lugares: Dictionary) -> Dictionary:
	var r := {"cuenta": {}, "imagenes": {}, "cosas": {}}
	for m: String in MIRADAS:
		await _ir(lugares["lo suyo"], MIRADAS[m])
		r.cuenta[m] = await _contar()
		r.cosas[m] = _cosas()
		if m == "de lejos":
			r["campos"] = campos.duplicate()
		p.interfaz.visible = false
		await p.get_tree().process_frame
		r.imagenes[m] = await _imagen()
		p.interfaz.visible = true
	for m: String in ["acantilado", "yacimiento", "agua", "puerto"]:
		await _ir(lugares[m], 16.0)
		p.interfaz.visible = false
		await p.get_tree().process_frame
		r.imagenes[m] = await _imagen()
		p.interfaz.visible = true
	return r


# Lo que trabajó la placa en ese cuadro
func _contar() -> Dictionary:
	var v := p.get_viewport()
	var t := Vector2(p.nitidez._pantalla()) * v.scaling_3d_scale
	var r := {"puntos": roundi(t.x * t.y * maxi(1, [1, 2, 4, 8][v.msaa_3d]) / 1000.0), "todo": _triangulos(), "de_sombra": _triangulos(Viewport.RENDER_INFO_TYPE_SHADOW),
			"texturas_mb": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576}
	# cuántos son de cada parte: los que dejan de dibujarse si se la esconde
	for parte in ["pasto", "adornos", "construcciones"]:
		var suyos: Array = p.mapa.vegetacion._adornos.values().reduce(func(a: Array, b: Array) -> Array: return a + b, []) if parte == "adornos" else p.get_tree().get_nodes_in_group(parte)
		if parte == "pasto":
			suyos = p.mapa.vegetacion._pastos.map(func(x: Array) -> Node: return x[0])
		suyos = suyos.filter(func(n: Node3D) -> bool: return n.visible)
		var con := _triangulos()
		for n: Node3D in suyos:
			n.visible = false
		await _dibujar()
		r[parte] = con - _triangulos()
		for n: Node3D in suyos:
			n.visible = true
		await _dibujar()
	r["bocanadas"] = _bocanadas()
	var placa := PackedFloat32Array()
	for i in 15:
		await p.get_tree().process_frame
		placa.append(RenderingServer.viewport_get_measured_render_time_gpu(v.get_viewport_rid()))
	placa.sort()
	r["ms"] = snappedf(placa[3], 0.01)       # lo que demoran otros programas sólo suma
	return r


func _dibujar() -> void:
	for i in 3:
		await p.get_tree().process_frame


func _triangulos(cuales := Viewport.RENDER_INFO_TYPE_VISIBLE) -> int:
	return p.get_viewport().get_render_info(cuales, Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME)


# Lo que hace falta para decidir, y dónde se dibujó: tiene que ser lo mismo en los cuatro
func _cosas() -> Dictionary:
	var e := p.entidades
	var veg := p.mapa.vegetacion
	# lo que hay en la partida de árboles, rocas y yacimientos: cuántos de cada uno, y desde qué distancia deja de verse
	var plantado := {}
	for de: Dictionary in [veg._plantados, veg._sueltos]:
		for n: MultiMeshInstance3D in de.values().reduce(func(a: Array, b: Array) -> Array: return a + b, []):
			var que: String = n.get_meta("clave")
			if n.visibility_range_begin == 0.0 and not n.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY and n.visibility_range_end == 0.0:
				plantado[que] = plantado.get(que, 0) + n.multimesh.instance_count
	# las piedras y los arbustos que se siembran donde no se pasa: cuántos hay hasta donde siembra la media, y que se vean
	var de_paso := {}
	for n: MultiMeshInstance3D in veg._adornos.values().reduce(func(a: Array, b: Array) -> Array: return a + b, []):
		var que: String = n.get_meta("clave")
		if not que.get_slice(":", 0) in Mapa3DVegetacion.MARCAN or n.visibility_range_end > 0.0 and n.visibility_range_end < 60.0:
			continue
		var filas: PackedFloat32Array = n.get_meta("filas")
		for k in range(0, filas.size(), 16):
			if Vector2(filas[k + 3], filas[k + 11]).distance_to(p.camara.blanco) < Mapa3DVegetacion.ADORNO_HASTA:
				de_paso[que] = de_paso.get(que, 0) + 1
	# los campos arados: los que tienen sus plantas a la vista
	campos.clear()
	for s: int in veg._cultivos:
		if Mapa3DVegetacion._lejos(s, p.camara.centro()) < Mapa3DVegetacion.CULTIVO_HASTA:
			for n: MultiMeshInstance3D in veg._cultivos[s]:
				if n.visible and n.visibility_range_end == 0.0:
					campos[s] = campos.get(s, 0) + n.multimesh.instance_count
	var marcas := {}                     # de cada unidad a la vista, dónde está su marca y si lleva la vida
	var hay := p.interfaz.marcas.de_unidades()
	for id: int in hay:
		var m: Variant = hay[id]
		if m.se_ve:
			marcas[id] = [Vector2i(m.lugar.round()), m.con_barra, m.herida]
	return {
		"unidades": e.lugares.keys(), "dónde están": e.lugares.values().map(func(l: Vector3) -> Vector3: return l.snappedf(0.01)),
		"tropa dibujada": (e.gente.todas() + e.tropas.values()).reduce(func(a: int, t: Tropa) -> int: return a + t.cuantos, 0),
		"construcciones": e._obras.keys(), "letreros": e._obras.values().filter(func(o: Dictionary) -> bool: return o.letrero != null).size(),
		"dónde van la vida y el nombre": p.interfaz.marcas.escrito.values().map(func(l: Variant) -> String: return str(l)), "marcas de unidades": marcas,
		"árboles": veg._arboles.size(), "riscos": p.mapa._rocas.size(), "rocas y yacimientos": plantado, "piedras y arbustos": de_paso, "niebla": p.niebla.visible,
	}


# ---------- que cada nivel cambie el trabajo

func _cambia_el_trabajo(hay: Array) -> void:
	# [qué, en qué mirada, y cuánto tiene que ser por lo menos cada nivel contra el anterior: media / baja, alta / media, máxima / alta; 0 es que da lo mismo]
	for r: Array in [
		["puntos", "de juego", 1.9, 1.9, 0.0],
		["de_sombra", "de juego", 1.2, 1.1, 0.0], ["pasto", "de juego", 3.0, 1.4, 1.25], ["pasto", "de lejos", 0.0, 3.0, 1.8], ["adornos", "de juego", 1.8, 1.0, 1.2],
		["construcciones", "de juego", 0.0, 1.5, 1.0], ["construcciones", "de cerca", 1.5, 1.0, 1.0], ["bocanadas", "de juego", 1.5, 1.0, 1.5], ["texturas_mb", "de juego", 1.3, 1.0, 0.0],
	]:
		var son: Array = hay.map(func(h: Dictionary) -> float: return float(h.cuenta[r[1]][r[0]]))
		for k in 3:
			_comprobar(son[k + 1] >= son[k] * r[k + 2] and (r[k + 2] <= 1.0 or son[k + 1] > son[k]), "%s, %s: en la %s son %s y en la %s %s, y tenía que ser por lo menos %s veces más" % [
					r[0], r[1], Nivel3D.NOMBRES[k + 1], son[k + 1], Nivel3D.NOMBRES[k], son[k], r[k + 2]])


# Las de la gente, por el nombre: así están en arte/personas. Cuáles van a la mitad en cada nivel
func _texturas_de_la_gente() -> void:
	var era := Nivel3D.actual
	var de_ellos := {"normanda_piel0_color": "sí sí no no", "normanda_piel0_normal": "sí sí sí no", "normanda_piel0_orm": "sí sí sí no", "normanda_aldeano_color": "sí sí no no", "normanda_pelo0_color": "sí sí no no",
			"normanda_aldeano_normal": "sí sí sí no", "normanda_aldeano_orm": "sí sí sí no", "normanda_pelo0_normal": "sí sí sí no"}
	var son := {}
	for n in 4:
		Nivel3D.actual = n
		for t: String in de_ellos:
			son[t] = (son.get(t, "") + (" sí" if Texturas3D.a_la_mitad(Texturas3D.PERSONAS + t + ".webp") else " no")).strip_edges()
		_comprobar(Texturas3D.a_la_mitad("res://arte/normandos/base.webp") == (n == 0), "en la %s, las de un edificio van a la mitad, o en la baja no" % Nivel3D.NOMBRES[n])
	Nivel3D.actual = era
	for t: String in de_ellos:
		_comprobar(son[t] == de_ellos[t], "%s a la mitad en cada nivel: %s, y tenía que ser %s" % [t, son[t], de_ellos[t]])


# Cada renglón de Nivel3D.VALORES por separado: con todo lo demás igual, si ése solo vale lo de la media, algo tiene que cambiar en la imagen, en los
# triángulos, en la memoria o en el humo. Un renglón nuevo se suma acá: [en qué nivel es distinto de la media, en qué lugar y con qué ancho se nota, y si
# hace falta, la carpeta de lo que cambia: mientras no exista, no se mira]. Vacío: lo mira otra parte (_la_multitud, o donde diga)
const RENGLONES := {
	"pixeles": [0, "agua", 16.0], "bordes": [0, "agua", 16.0], "con_fsr": [0, "agua", 16.0], "triangulos": [0, "lo suyo", 40.0],
	"mapa_de_sombra": [2, "lo suyo", 24.0], "cascadas": [0, "lo suyo", 24.0], "filtro_de_sombra": [2, "lo suyo", 16.0], "ancho_del_sol": [3, "lo suyo", 16.0],
	"texturas_a_la_mitad": [0, "lo suyo", 9.0], "reflejos": [3, "puerto", 11.0],
	"pasto_con_sombra": [2, "yacimiento", 16.0], "pasto": [0, "agua", 16.0], "pasto_ralo": [0, "agua", 16.0], "pasto_hasta": [0, "agua", 24.0], "adorno": [0, "agua", 16.0], "adorno_lejos": [2, "agua", 58.0],
	"suelto_lejos": [2, "acantilado", 58.0], "arbol_de_cerca": [2, "agua", 58.0], "modelo_de_cerca": [0, "lo suyo", 9.0], "tropa_cerca": [0, "agua", 9.0], "tropa_juego": [0, "lo suyo", 16.0], "tropa_triangulos": [],
	"chimeneas": [0, "agua", 24.0], "particulas": [0, "lo suyo", 24.0], "personas_a_la_mitad": [3, "agua", 11.0, Texturas3D.PERSONAS],
	"sangre_suelo": [], "sangre_vuela": [], "sangre_gotas": [],      # probar_gente.gd, _cuanta_sangre()
	"restos_duran": [], "restos_cuerpos": [], "restos_cerca": [],      # y _los_restos()
}

# Son la parte más larga: van la mitad en cada parte, uno sí y uno no
func _cada_renglon(lugares: Dictionary, mitad: int) -> Dictionary:
	var r := {}
	p.interfaz.visible = false
	var va := 0
	for que: String in Nivel3D.VALORES:
		va += 1
		if va % 2 != mitad:
			continue
		if not RENGLONES.has(que):
			falla.call("%s es nuevo en Nivel3D: falta decir en RENGLONES dónde se nota" % que)
			continue
		var c: Array = RENGLONES[que]
		if c.is_empty():
			continue
		if c.size() > 3 and not DirAccess.dir_exists_absolute(c[3]):
			continue
		p.nitidez.elegir(Nivel3D.NOMBRES[c[0]], false)
		var es := await _firma(lugares[c[1]], c[2])
		var quieta := _distinta(es[0], (await _firma(lugares[c[1]], c[2]))[0])
		Nivel3D.prestar(que)
		var sin := await _firma(lugares[c[1]], c[2])
		Nivel3D.prestar()
		var cambio := _distinta(es[0], sin[0])
		r[que] = [snappedf(cambio * 1000.0, 0.01), sin[1] - es[1], sin[2] - es[2], sin[3] - es[3]]
		_comprobar(quieta < 0.0002, "en pausa la imagen se mueve sola (%.5f): no se puede comparar %s" % [quieta, que])
		_comprobar(cambio > 0.0003 or sin.slice(1) != es.slice(1), "%s: en la %s no cambia nada (imagen %.5f)" % [que, Nivel3D.NOMBRES[c[0]], cambio])
	p.interfaz.visible = true
	return r


# La imagen, los miles de triángulos, los MB de texturas y las bocanadas de humo
func _firma(donde: Vector2, ancho: float) -> Array:
	await _ir(donde, ancho)
	await _dibujar()
	return [await _imagen(), _triangulos() / 1000, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576, _bocanadas()]


func _bocanadas() -> int:
	return p.get_tree().get_nodes_in_group("humo").reduce(func(a: int, n: Node) -> int: return a + (n.amount if n is GPUParticles3D and n.is_visible_in_tree() else 0), 0)


# Cuatrocientos soldados y un aldeano: con la cámara de juego, el montón se aliviana hasta entrar en el tope del nivel, y el que está solo sigue como va
func _la_multitud(lugares: Dictionary) -> void:
	var g := Gente.new()
	p.add_child(g)
	var cuales: Array[Tropa] = [g.tropa(6, 0), g.tropa(6, 3)]
	for n in 4:
		p.nitidez.elegir(Nivel3D.NOMBRES[n], false)
		await _ir(lugares["lo suyo"], 24.0)      # y que termine de sembrar: si no, el pasto que cambia entra en la cuenta
		for t in cuales:
			t.cuantos = 0
		for i in 401:
			var en := Vector3(p.camara.blanco.x + i % 20 - 10, 0.0, p.camara.blanco.y + i / 20 - 10)
			cuales[0 if i < 400 else 1].poner(i % 400, Transform3D(Basis(), en), "quieto", 0.0, Color.RED, fmod(i * 0.61803, 1.0))
		Tropa.repartir(cuales, 80.0)
		var van := cuales.map(func(t: Tropa) -> int: return t._nivel)
		_comprobar(van == [[2, 2], [2, 1], [1, 0], [0, 0]][n], "400 soldados y un aldeano, en la %s: van con los modelos %s" % [Nivel3D.NOMBRES[n], van])
		for t in cuales:
			t.subir()
			for q in t._siluetas:            # están al lado de un fuerte: lo de probar_tapados.gd, aparte
				q.visible = false
		await _dibujar()
		var con := _triangulos()
		g.visible = false
		await _dibujar()
		con -= _triangulos()
		g.visible = true
		var suyos := 400 * cuales[0]._triangulos[van[0]] + cuales[1]._triangulos[van[1]]
		_comprobar(absf(con - suyos) < suyos * 0.03 and (con <= Nivel3D.de("tropa_triangulos") * 1.25 or n == Nivel3D.BAJA), "400 soldados y un aldeano, en la %s: la placa dibujó %d triángulos, y eran %d" % [Nivel3D.NOMBRES[n], con, suyos])
	g.queue_free()


# Lo que cambia en el sombreador del agua y del suelo no está en esa tabla
func _el_agua_y_el_suelo(lugares: Dictionary) -> void:
	p.nitidez.elegir("media", false)
	p.interfaz.visible = false
	var antes := await _firma(lugares["agua"], 16.0)
	RenderingServer.global_shader_parameter_set("nivel_grafico", Nivel3D.BAJA)
	_comprobar(_distinta(antes[0], (await _firma(lugares["agua"], 16.0))[0]) > 0.004, "el agua y el suelo de la baja son los de la media")
	RenderingServer.global_shader_parameter_set("nivel_grafico", Nivel3D.MEDIA)
	p.interfaz.visible = true


# Los copos: con la nevada más fuerte se ven en los cuatro niveles, y son tantos como dice "particulas". Cuántos dibuja la placa, y en qué parte de la imagen
# se notan. El tiempo está quieto: lo único que cambia es que estén
func _los_copos(lugares: Dictionary) -> Array:
	var r := []
	p.interfaz.visible = false
	for n in 4:
		p.nitidez.elegir(Nivel3D.NOMBRES[n], false)
		p.nieve.a_mano(1.0, 1.0)
		await _ir(lugares["lo suyo"], 24.0)
		await _dibujar()
		var con := await _imagen()
		var son := _triangulos()
		p.nieve.a_mano(1.0, 0.0)
		await _dibujar()
		son -= _triangulos()
		var sin := await _imagen()
		await _dibujar()
		var ruido := _distinta(sin, await _imagen()) * 1000.0      # lo que cambia solo, de un cuadro a otro
		r.append([son / 2, snappedf(_distinta(con, sin) * 1000.0, 0.01), snappedf(ruido, 0.01)])
		_comprobar(absf(son / 2.0 - Nieve3D.COPOS * float(Nivel3D.VALORES.particulas[n])) < 50.0, "en la %s la placa dibuja %d copos" % [Nivel3D.NOMBRES[n], son / 2])
		_comprobar(r[n][1] > 0.2 + 3.0 * ruido, "en la %s nieva y no se ve ningún copo: %s" % [Nivel3D.NOMBRES[n], r[n]])
	_comprobar(r[0][1] < r[1][1] and r[1][1] < r[3][1], "los copos que se ven no siguen al nivel: %s" % [r])
	p.nieve.foto(p.sim, true)
	# la lluvia, lo mismo: las gotas y los golpes que dice "particulas", y que en los cuatro se vea que llueve. Sin lluvia no se dibuja nada
	for n in 4:
		p.nitidez.elegir(Nivel3D.NOMBRES[n], false)
		p.interfaz.lluvia.a_mano(Lluvia3D.MAS_FUERTE)
		await _ir(lugares["lo suyo"], 24.0)
		await _dibujar()
		var llueve := await _imagen()
		var gotas := _triangulos()
		p.interfaz.lluvia.a_mano(0.0)
		await _dibujar()
		gotas -= _triangulos()
		var cambia := _distinta(llueve, await _imagen()) * 1000.0
		var tienen := (Lluvia3D.GOTAS + Lluvia3D.GOLPES) * float(Nivel3D.VALORES.particulas[n])
		r.append([gotas / 2, snappedf(cambia, 0.01)])
		_comprobar(absf(gotas / 2.0 - tienen) < 50.0, "en la %s la placa dibuja %d gotas y golpes, y son %d" % [Nivel3D.NOMBRES[n], gotas / 2, tienen])
		_comprobar(cambia > 2.0, "en la %s llueve y no se nota: %s" % [Nivel3D.NOMBRES[n], r[-1]])
	p.interfaz.lluvia.a_mano(-1.0)
	p.interfaz.visible = true
	return r


# Con la calidad cambiada y vuelta a poner, la imagen y las cuentas son las de antes: no queda nada de la otra
func _de_ida_y_vuelta(lugares: Dictionary, hay: Array) -> Dictionary:
	p.nitidez.elegir("media", false)
	var otra := await _mirar_todo(lugares)
	for m: String in otra.cuenta:
		for que: String in otra.cuenta[m]:
			if que != "ms":              # de la copia de la pantalla para el reflejo de la máxima, Godot puede guardar 31 MB hasta que cambie la ventana
				_comprobar(absf(otra.cuenta[m][que] - hay[1].cuenta[m][que]) <= (32.0 if que == "texturas_mb" else 0.02 * hay[1].cuenta[m][que]), "de vuelta en la media, %s, %s es %s y era %s" % [m, que, otra.cuenta[m][que], hay[1].cuenta[m][que]])
	for m: String in otra.imagenes:
		var d := _distinta(otra.imagenes[m], hay[1].imagenes[m])
		_comprobar(d < 0.002, "de vuelta en la media, %s, la imagen es otra (%.4f)" % [m, d])
	return otra


# Nada de la interfaz se achica, en ningún nivel (G-108): los marcos se recortan con medidas fijas, y a la mitad quedan corridos y sin filete. Con todas sus texturas
# cargadas, se le pregunta a la placa cuánto mide de verdad cada una; y la barra de arriba, que no deja ver el mundo, tiene que ser la misma imagen en los cuatro.
# Devuelve cuántas miró
func _la_interfaz_entera(lugares: Dictionary) -> int:
	var son := {}
	for c in DirAccess.get_directories_at(Texturas3D.CARPETA):
		if not c in DEL_MUNDO:
			_cargar(Texturas3D.CARPETA.path_join(c), son)
	_comprobar(son.size() > 300 and son.keys().any(func(r: String) -> bool: return r.ends_with("interfaz/marco.webp")), "de la interfaz se cargaron %d texturas nada más" % son.size())
	var placa := RenderingServer.get_rendering_device()
	var barra := {}
	for n in [Nivel3D.MAXIMA, Nivel3D.BAJA, Nivel3D.MEDIA, Nivel3D.ALTA, Nivel3D.BAJA]:
		p.nitidez.elegir(Nivel3D.NOMBRES[n], false)
		var mal := []
		for r: String in son:
			var f := placa.texture_get_format(RenderingServer.texture_get_rd_texture(son[r].get_rid()))
			if f.width < son[r].get_width() or f.height < son[r].get_height():      # más sí: comprimida, va de a cuatro
				mal.append("%s mide %d x %d y es de %d x %d" % [r.trim_prefix(Texturas3D.CARPETA + "/"), f.width, f.height, son[r].get_width(), son[r].get_height()])
		_comprobar(mal.is_empty(), "en la %s, %d texturas de la interfaz están achicadas: %s" % [Nivel3D.NOMBRES[n], mal.size(), "; ".join(mal.slice(0, 4))])
		await _ir(lugares["lo suyo"], 24.0)
		var i := await _imagen()
		barra[n] = i.get_region(Rect2i(0, 0, i.get_width(), int((TemaInterfaz.BARRA_ALTO - 4) * p.interfaz.escala)))
	for n: int in barra:
		var d := _distinta(barra[n], barra[Nivel3D.MEDIA])
		_comprobar(d < 0.0005, "la barra de arriba no es la misma en la %s que en la media (%.4f)" % [Nivel3D.NOMBRES[n], d])
	return son.size()


# Las carpetas de arte que se achican. Va escrito acá, y no se lee de texturas3d.gd: una nueva tiene que quedar entera hasta que alguien diga otra cosa en los dos lados
const DEL_MUNDO: Array[String] = ["edificios", "etnias", "gente", "normandos", "objetos", "obra", "personas", "terreno", "unidades"]

func _cargar(carpeta: String, son: Dictionary) -> void:
	for d in DirAccess.get_directories_at(carpeta):
		_cargar(carpeta.path_join(d), son)
	for a in DirAccess.get_files_at(carpeta):
		if a.ends_with(".import"):
			var t: Resource = load(carpeta.path_join(a.trim_suffix(".import")))
			if t is Texture2D:
				son[carpeta.path_join(a.trim_suffix(".import"))] = t


# Cuánto más tarda la placa en cada nivel, sólo si trabaja a fondo. A una potente le sobra tiempo y baja sola el reloj: en la RTX 3090, libre, la media dio
# 13,3 ms y con otra prueba al lado 6,2, y lo que tarda de verdad es 1,4. Ahí no se comparan: queda lo que cuenta el motor, que no depende del reloj
const A_FONDO := 5.0

func _los_tiempos(hay: Array, otra: Dictionary, automatica: float) -> String:
	if minf(automatica, minf(hay[1].cuenta["de juego"].ms, otra.cuenta["de juego"].ms)) < A_FONDO:
		return "no se comparan entre niveles: a esta placa le sobra tiempo, baja el reloj, y los ms no dicen cuánto trabaja"
	for m: String in ["de juego", "de lejos"]:
		var son: Array = hay.map(func(h: Dictionary) -> float: return float(h.cuenta[m].ms))
		son[1] = minf(son[1], otra.cuenta[m].ms)
		for k in 3:
			var veces: float = [1.5, 1.15, 1.1][k]
			_comprobar(son[k + 1] >= son[k] * veces, "ms, %s: en la %s son %s y en la %s %s, y tenía que ser por lo menos %s veces más" % [m, Nivel3D.NOMBRES[k + 1], son[k + 1], Nivel3D.NOMBRES[k], son[k], veces])
	return "la placa trabaja a fondo, y cada nivel tarda más que el anterior"


static func _distinta(a: Image, b: Image) -> float:
	var x := a.get_data()
	var y := b.get_data()
	var suma := 0
	var van := 0
	for i in range(0, x.size(), 7):          # salteado: alcanza, y tarda la séptima parte
		suma += absi(x[i] - y[i])
		van += 1
	return suma / 255.0 / van


# ---------- que se juegue igual

func _se_juega_igual(hay: Array) -> void:
	for nivel: int in [0, 2, 3]:
		for m: String in MIRADAS:
			for que: String in hay[1].cosas[m]:
				_comprobar(hay[nivel].cosas[m][que] == hay[1].cosas[m][que], "%s, %s: en la %s no es lo mismo que en la media" % [que, m, Nivel3D.NOMBRES[nivel]])
		for m: String in hay[1].imagenes:
			_se_lee_igual(hay[nivel].imagenes[m], hay[1].imagenes[m], "%s, %s" % [Nivel3D.NOMBRES[nivel], m])


# La misma imagen a grandes rasgos: lo que está en la niebla sigue oscuro y lo que se ve sigue claro, cuadro por cuadro de una grilla; y de los colores de los
# reinos, que son los más vivos del mapa, hay casi lo mismo en cada lugar
func _se_lee_igual(a: Image, b: Image, donde: String) -> void:
	var x := _resumen(a)
	var y := _resumen(b)
	var oscuras := 0
	var peor := 0.0
	var cual := Vector2i.ZERO
	for i in x.size():
		oscuras += int((x[i].v < 0.05) != (y[i].v < 0.05) and absf(x[i].v - y[i].v) > 0.03)
		if absf(x[i].v - y[i].v) > peor:
			peor = absf(x[i].v - y[i].v)
			cual = Vector2i(i % GRILLA.x, i / GRILLA.x)
	_comprobar(oscuras == 0, "%s: %d lugares de la pantalla están en la niebla en un nivel y a la vista en el otro" % [donde, oscuras])
	_comprobar(peor < 0.16, "%s: el lugar %s de la pantalla es mucho más claro o más oscuro que en la media (%.2f)" % [donde, cual, peor])
	var de_reino := [_vivos(a), _vivos(b)]
	_comprobar(de_reino[0] > de_reino[1] * 0.7 - 0.0005 and de_reino[0] < de_reino[1] * 1.4 + 0.0005, "%s: el color del reino ocupa %.4f de la pantalla y en la media %.4f" % [donde, de_reino[0], de_reino[1]])


static func _resumen(i: Image) -> PackedColorArray:
	var c := i.duplicate() as Image
	c.convert(Image.FORMAT_RGBF)
	c.resize(GRILLA.x, GRILLA.y, Image.INTERPOLATE_LANCZOS)      # las otras no promedian: agarran un punto suelto
	var r := PackedColorArray()
	for y in GRILLA.y:
		for x in GRILLA.x:
			r.append(c.get_pixel(x, y))
	return r


# Qué parte de la imagen tiene el color del reino del jugador
func _vivos(i: Image) -> float:
	var c := i.duplicate() as Image
	c.resize(480, 270, Image.INTERPOLATE_BILINEAR)
	var reino: Color = Reino.COLORES[p.sim.estado().jugador]
	var son := 0
	for y in c.get_height():
		for x in c.get_width():
			var q := c.get_pixel(x, y)
			var dh := absf(q.h - reino.h)
			son += int(q.s > 0.5 and q.v > 0.12 and minf(dh, 1.0 - dh) < 0.05)
	return son / float(c.get_width() * c.get_height())


# ---------- automática

# De lo que se mide a qué nivel va, sin placa: una integrada, una más floja, y otras que nadie probó todavía
func _elige_bien() -> void:
	for caso: Array in [[15.0, Vector2i(1920, 1080), Nivel3D.MEDIA], [17.0, Vector2i(3840, 2160), Nivel3D.MEDIA], [15.0, Vector2i(1280, 720), Nivel3D.MEDIA], [40.0, Vector2i(1920, 1080), Nivel3D.BAJA],
			[4.5, Vector2i(1920, 1080), Nivel3D.ALTA], [4.5, Vector2i(3840, 2160), Nivel3D.MEDIA], [1.0, Vector2i(1920, 1080), Nivel3D.MAXIMA], [1.0, Vector2i(2560, 1440), Nivel3D.MAXIMA], [1.0, Vector2i(3840, 2160), Nivel3D.ALTA]]:
		var da := Nitidez3D.elige(caso[0], caso[1])
		_comprobar(da == caso[2], "con %s ms en la media y la pantalla de %s, automática elige la %s" % [caso[0], caso[1], Nivel3D.NOMBRES[da]])


# Lo mismo con la placa dormida, ocupada, o lenta de verdad: tiempos inventados, cuadro por cuadro. Devuelve lo que se midió en cada caso
func _no_se_deja_enganar() -> Dictionary:
	var azar := RandomNumberGenerator.new()
	azar.seed = 74
	var pantalla := Vector2i(1920, 1080)
	# en el segundo t, cuánto tarda la placa: su tiempo de verdad por lo que la demora
	var casos := {
		"rápida y libre": [1.6, func(_t: float) -> float: return 1.0, Nivel3D.MAXIMA, false],
		"rápida, dormida un segundo": [1.6, func(t: float) -> float: return lerpf(5.5, 1.0, smoothstep(1.0, 1.8, t)), Nivel3D.MAXIMA, false],
		"rápida, que se despierta de a poco": [1.6, func(t: float) -> float: return lerpf(6.0, 1.0, clampf(t / 3.5, 0.0, 1.0)), Nivel3D.MAXIMA, false],
		"mediana, ocupada la mitad del tiempo": [4.5, func(t: float) -> float: return 1.0 if fmod(t, 0.6) < 0.3 else azar.randf_range(2.0, 3.0), Nivel3D.ALTA, false],
		"una integrada": [15.0, func(_t: float) -> float: return 1.0 if azar.randf() < 0.9 else 1.3, Nivel3D.MEDIA, false],
		"lenta de verdad": [40.0, func(_t: float) -> float: return 1.0, Nivel3D.BAJA, false],
	}
	var r := {}
	for caso: String in casos:
		var c: Array = casos[caso]
		var m := _inventada(c[0], c[1], azar)
		var va := Nitidez3D.elige(m.mejor, pantalla)
		r[caso] = [snappedf(m.mejor, 0.01), snappedf(m.segundos, 0.1), m.duda(), Nivel3D.NOMBRES[va]]
		_comprobar(va == c[2], "placa %s: midió %.2f ms en %.1f s y va a la %s, y era para la %s" % [caso, m.mejor, m.segundos, Nivel3D.NOMBRES[va], Nivel3D.NOMBRES[c[2]]])
		_comprobar(m.duda() == c[3], "placa %s: %s, y no era así" % [caso, "queda en duda" if m.duda() else "no duda"])
		_comprobar(m.segundos >= Nitidez3D.Medida.MENOS and m.segundos < Nitidez3D.Medida.TOPE + 0.1, "placa %s: midió %.1f s" % [caso, m.segundos])
	# ocupada todo el tiempo la primera vez, y libre la segunda: duda, mide de nuevo una sola vez, y el nivel sube
	var ocupada := func(_t: float) -> float: return azar.randf_range(2.6, 5.0)
	var libre := func(_t: float) -> float: return 1.0
	for orden: Array in [[ocupada, libre], [ocupada, ocupada]]:
		var una := _inventada(4.5, orden[0], azar)
		var queda := Nitidez3D.juntar({}, una.mejor, una.duda())
		var primero := Nitidez3D.elige(queda.ms, pantalla)
		_comprobar(queda.duda, "ocupada todo el tiempo: %.2f ms, y no lo duda" % una.mejor)
		var otra := _inventada(4.5, orden[1], azar)
		queda = Nitidez3D.juntar(queda, otra.mejor, otra.duda())
		var despues := Nitidez3D.elige(queda.ms, pantalla)
		_comprobar(not queda.duda and queda.ms <= una.mejor and despues >= primero, "la segunda vez sigue dudando, o empeora: %s" % queda)
		if orden[1] == libre:
			_comprobar(primero == Nivel3D.MEDIA and despues == Nivel3D.ALTA, "ocupada y después libre: %s y %s" % [Nivel3D.NOMBRES[primero], Nivel3D.NOMBRES[despues]])
			r["mediana, ocupada y la próxima vez libre"] = [snappedf(una.mejor, 0.01), snappedf(queda.ms, 0.01), Nivel3D.NOMBRES[primero], Nivel3D.NOMBRES[despues]]
	return r


# ms: lo que tarda de verdad; demora: por cuánto, en el segundo t. Con un 3 % de azar, y 5 ms de procesador en cada cuadro
func _inventada(ms: float, demora: Callable, azar: RandomNumberGenerator) -> Nitidez3D.Medida:
	var m := Nitidez3D.Medida.new()
	while true:
		var tarda: float = ms * demora.call(m.segundos) * azar.randf_range(1.0, 1.03)
		if m.suma(tarda, (tarda + 5.0) / 1000.0):
			return m
	return m


# Mide una vez, o dos si quedó en duda, lo recuerda, no cambia después, y vuelve a medir si se la elige de nuevo. "tardaba": los ms de la media que vio esta
# misma prueba, con el mismo cuadro
func _automatica(tardaba: float) -> Dictionary:
	var n := p.nitidez
	n.elegir("automatica", false)
	_comprobar(Nivel3D.actual == Nivel3D.MEDIA and not n.falta_medir(), "en una prueba, automática es la media, sin medir")
	n.mide = true
	n.olvidar()
	_comprobar(n.falta_medir(), "nunca midió, y no le falta medir")
	var cambios := [0]
	var cuenta := func(_nivel: int) -> void: cambios[0] += 1
	Nivel3D.cambio.connect(cuenta)
	await n.medir(p._dibuja_todo)
	var dio := Nivel3D.actual
	var r := {"ms": snappedf(n.medida().ms, 0.01), "segundos": snappedf(n.tardo, 0.1), "duda": n.medida().duda, "nivel": Nivel3D.NOMBRES[dio], "la prueba vio": tardaba}
	_comprobar(cambios[0] <= 1, "al medir cambió de nivel %d veces" % cambios[0])
	for i in 90:
		await p.get_tree().process_frame
	_comprobar(n.falta_medir() == r.duda and n.nivel_de("automatica") == dio and Nivel3D.actual == dio and cambios[0] <= 1, "después de medir, el nivel va y viene")
	n.elegir("baja", false)
	n.elegir("automatica", false)
	_comprobar(Nivel3D.actual == dio and n.midio == 1, "de vuelta en automática, no se acuerda de lo que midió")
	if r.duda:                         # la próxima partida
		await n.medir(p._dibuja_todo)
		r["la segunda vez"] = [snappedf(n.medida().ms, 0.01), Nivel3D.NOMBRES[Nivel3D.actual]]
		_comprobar(not n.falta_medir() and Nivel3D.actual >= dio, "la segunda vez sigue dudando, o baja de nivel")
	# por el nivel y no por los ms, que dependen del reloj: si la prueba vio a la placa más rápida, a automática la engañaron
	var debia := Nitidez3D.elige(tardaba * 1.15, Vector2i(1920, 1080))
	_comprobar(Nitidez3D.elige(n.medida().ms, Vector2i(1920, 1080)) >= debia, "automática midió %.2f ms en la media, y esta prueba, con la misma placa, vio %.2f: le tocaba por lo menos la %s" % [n.medida().ms, tardaba, Nivel3D.NOMBRES[debia]])
	Nivel3D.cambio.disconnect(cuenta)
	n.olvidar()
	n.mide = false
	n.elegir("automatica", false)
	return r
