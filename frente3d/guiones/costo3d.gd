# Cuánto cuesta una partida en 3D. La llama comprobar3d.gd con --prueba=costo | barrido | procesador, y desde afuera
# ./sk probar costo3d. GPL-3.0-or-later. Parte de 7k-moderno.
#
#   --lo_que_falta    además, vestido lo que todavía es yeso: las sedes y las guaridas con copias del fuerte, y las armas, los barcos, las caravanas, los
#                     monstruos y los dioses con copias del soldado, cada una con sus texturas y materiales propios. Es una estimación
#   --todas_realistas las diez etnias y todos los oficios con las personas de arte/personas que ya están, repetidas: lo que va a costar cuando estén todas
#   --lugares=...     "nombre=x,z,ancho,inclinación,giro;..." en casilleros. Si no, los de siempre
#                     "junta" al principio del nombre trae a ese lugar a todas las unidades del mapa: la batalla más grande posible
#   --modos=...       "nombre=opción,opción;..." cambia cómo se dibuja: calidad:baja fsr1:0.67 fsr2:0.67 escala:0.67 msaa:0 msaa:4 smaa fxaa
#                     nieve:1 (el suelo lleno y nevando con toda la fuerza; en pausa, que si no manda la simulación; nieve:0, ninguna) lluvia:12 (la más fuerte, con el suelo mojado; lluvia:0, ninguna) sombra:1024 cascadas:1 triangulos:3 dorada, y lo que entiende _aplicar()
#   --partes=...      además, qué parte cuesta cuánto, en esos lugares (por su nombre, separados por comas)
#   --dios=thor       en vez de lo demás, cuánto cuesta ese dios con sus efectos en el primer lugar, segundo por segundo, mientras la partida corre: con
#                     las partidas de pruebas/unidades/dioses.sh. "todos", los diez; "thor:modelo", "thor:efectos" o "thor:luces", una parte. --cuadros=500
#   --maxima=...      además, en esos lugares, con la simulación a toda velocidad. Va al final: en pocos segundos pasan años de juego
#
# De cada cuadro se toman cuatro tiempos: el entero, de un cuadro al siguiente en el reloj de pared, que es el que siente el
# jugador; la placa; los guiones con la simulación; y lo que tarda el procesador en preparar el dibujo.
extends Node

const DE_SIEMPRE := "pueblo;fuerte;pelea;pelea_cerca=pelea,10;bosque;meseta;de_lejos=pueblo,62"

var p: Partida3D

var _entero := PackedFloat32Array()
var _placa := PackedFloat32Array()
var _guiones := PackedFloat32Array()
var _dibujo := PackedFloat32Array()
var _suma := PackedFloat32Array()        # lo peor que podría tardar: la placa esperando a que el procesador termine
var _antes := 0
var _empezo := 0
var _anotando := false
var _guion := 0.0


func medir(que: String) -> Dictionary:
	p.set_process(true)
	var t := Time.get_ticks_msec()
	if p.argumentos.has("lo_que_falta"):
		_vestir_lo_que_falta()
	if p.argumentos.has("todas_realistas"):
		_todas_realistas()
	p._todo_a_la_vista = false             # nadie juega, y se ve todo: pero la niebla de guerra se paga siempre
	var r := {"hay": p.entidades.cuantas(), "vestir_ms": Time.get_ticks_msec() - t}
	r.hay.erase("cuerpos")
	_prestar_atencion()
	for k in 1500:                       # los edificios que llegan con la partida empezada, primero: ver Entidades3D.leyendo()
		if not p.entidades.leyendo():
			break
		await get_tree().process_frame
	if p.entidades.leyendo():
		push_error("se mide con edificios sin leer")
	match que:
		"procesador": r["procesador_us"] = {"a velocidad normal": await _procesador(_lugar("pelea")[0]), "a toda velocidad": await _procesador(_lugar("pelea")[0], Partida3D.SIN_LIMITE, 200)}
		"barrido": r["barrido"] = await _barrido()
		_: r.merge(await _dios(p.argumentos.dios) if p.argumentos.has("dios") else await _costo())
	var texturas := RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED)
	r["memoria_mb"] = {"texturas": texturas / 1048576, "mallas": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_BUFFER_MEM_USED) / 1048576}
	return r


# ---------- un cuadro

func _prestar_atencion() -> void:
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	get_tree().process_frame.connect(_al_empezar)
	RenderingServer.frame_pre_draw.connect(_al_dibujar)


func _al_empezar() -> void:
	var t := Time.get_ticks_usec()
	if _anotando and _antes:
		var vp := get_viewport().get_viewport_rid()
		_entero.append((t - _antes) / 1000.0)
		_placa.append(RenderingServer.viewport_get_measured_render_time_gpu(vp))
		_dibujo.append(RenderingServer.viewport_get_measured_render_time_cpu(vp) + RenderingServer.get_frame_setup_time_cpu())
		_suma.append(_placa[-1] + _dibujo[-1] + _guion)
	_antes = t
	_empezo = t


func _al_dibujar() -> void:
	_guion = (Time.get_ticks_usec() - _empezo) / 1000.0
	if _anotando:
		_guiones.append(_guion)


# Con segundos, hasta que pasen esos: en una PC lenta, menos cuadros
func _medir(cuadros: int, segundos := 0.0) -> Dictionary:
	for i in 4:
		await get_tree().process_frame
	for v: PackedFloat32Array in [_entero, _placa, _guiones, _dibujo, _suma]:
		v.clear()
	_anotando = true
	var paso := p.pasos
	var t := Time.get_ticks_usec()
	for i in cuadros:
		await get_tree().process_frame
		if segundos > 0.0 and i >= 10 and Time.get_ticks_usec() - t > segundos * 1e6:
			break
	_anotando = false
	var r := {"cuadros": _entero.size(), "pasos_por_segundo": roundi((p.pasos - paso) * 1e6 / (Time.get_ticks_usec() - t))}      # a toda velocidad, cuánto rinde
	for v in [["entero", _entero], ["placa", _placa], ["guiones", _guiones], ["dibujo", _dibujo], ["suma", _suma]]:
		var o: PackedFloat32Array = v[1].duplicate()
		o.sort()
		var n := o.size()
		r[v[0]] = [snappedf(o[n / 2], 0.1), snappedf(o[mini(int(n * 0.95), n - 1)], 0.1), snappedf(o[-1], 0.1)]
		r["bajo_" + v[0]] = o[n / 5]          # el quinto más bajo: lo que otros programas demoran sólo suma
	return r


# ---------- los lugares y las maneras de dibujar

func _lugar(texto: String) -> Array:
	var c := texto.get_slice("=", texto.count("=")).split(",")
	var donde: Vector2
	if c[0].is_valid_float():
		donde = Vector2(float(c[0]), float(c[1])) - Vector2.ONE * Mapa3D.MITAD
		c = c.slice(2)
	else:
		match c[0]:
			"bosque": donde = _bosque()
			"meseta": donde = _meseta()
			_: donde = get_parent().buscar(p, c[0]) - Vector2.ONE * Mapa3D.MITAD
		c = c.slice(1)
	return [donde, float(c[0]) if c.size() > 0 else 24.0, float(c[1]) if c.size() > 1 else 0.0, float(c[2]) if c.size() > 2 else 0.0]


func _ir(l: Array, sembrar := true) -> void:
	p.camara.mirar(l[0].x, l[0].y, l[1], l[2], l[3])
	while sembrar and not p.mapa.vegetacion.listo(p.camara.centro()):
		pass


func _aplicar(opcion: String) -> void:
	var vp := get_viewport()
	var v := float(opcion.get_slice(":", 1)) if opcion.contains(":") else 1.0
	match opcion.get_slice(":", 0):
		"entera":
			vp.scaling_3d_mode = Viewport.SCALING_3D_MODE_BILINEAR
			vp.scaling_3d_scale = 1.0
		"fsr1", "fsr2", "escala":
			vp.scaling_3d_mode = {"fsr1": Viewport.SCALING_3D_MODE_FSR, "fsr2": Viewport.SCALING_3D_MODE_FSR2, "escala": Viewport.SCALING_3D_MODE_BILINEAR}[opcion.get_slice(":", 0)]
			vp.scaling_3d_scale = v
			if opcion.begins_with("fsr2"):
				vp.msaa_3d = Viewport.MSAA_DISABLED      # ya suaviza los bordes él, y las dos cosas a la vez se pagan dos veces
		"msaa": vp.msaa_3d = {0: Viewport.MSAA_DISABLED, 2: Viewport.MSAA_2X, 4: Viewport.MSAA_4X}[int(v)]
		"smaa": vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_SMAA
		"fxaa": vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA
		"calidad": p.nitidez.elegir(opcion.get_slice(":", 1), false)
		"sombra": RenderingServer.directional_shadow_atlas_set_size(int(v), true)
		"filtro": RenderingServer.directional_soft_shadow_filter_set_quality(int(v))
		"cascadas": p.sol.directional_shadow_mode = int(v) / 2      # 1, 2 o 4: ortogonal, de a dos, de a cuatro
		"triangulos": vp.mesh_lod_threshold = v
		"dorada": p.poner_luz("dorada")
		"nieve": p.nieve.a_mano(v, v)
		"lluvia": p.interfaz.lluvia.a_mano(v)
		"elegidas": p.interfaz.eleccion.elegir("u", Array(p.entidades._seres.keys().slice(0, 40), TYPE_INT, "", null))      # con su panel
		"elegida":                                    # una sola, con su retrato que respira; elegida:0, la misma con el retrato quieto
			if v == 0.0:
				get_tree().node_added.connect(_que_no_respire)
			var todas := p.sim.unidades()
			for k in range(0, todas.size(), Simulacion.UNIDAD_CAMPOS):
				if p.interfaz.indice.esta(todas[k + Simulacion.UNIDAD_ID]) and RetratosInterfaz.vivo(todas[k + Simulacion.UNIDAD_TIPO], Gente.aspecto(todas, k)) != "":
					p.interfaz.eleccion.elegir("u", [todas[k + Simulacion.UNIDAD_ID]] as Array[int])
					break
		"noche": Antorcha.noche = 1.0                  # sólo por las luces de las antorchas: una luz de noche todavía no hay
		_: _prender(opcion.trim_prefix("sin_"), false)


func _que_no_respire(n: Node) -> void:
	if n is RetratoVivo:
		n.process_mode = PROCESS_MODE_DISABLED


func _como_siempre() -> void:
	if get_tree().node_added.is_connected(_que_no_respire):
		get_tree().node_added.disconnect(_que_no_respire)
	var vp := get_viewport()
	p.nitidez._sombras_puestas = []                # _aplicar() las cambia sin avisarle
	p.nitidez.elegir(p.argumentos.get("calidad", "automatica"), false)
	vp.screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED
	Antorcha.noche = 0.0
	p.nieve.foto(p.sim, true)
	p.interfaz.lluvia.a_mano(-1.0)
	p.interfaz.eleccion.elegir("", [])
	p.poner_luz(p.argumentos.get("luz", "mediodia"))


func _costo() -> Dictionary:
	var r := {"lugares": {}, "por_parte": {}}
	var cuadros := int(p.argumentos.get("cuadros", "300"))
	var modos: PackedStringArray = p.argumentos.get("modos", "comun").split(";", false)
	for texto: String in p.argumentos.get("lugares", DE_SIEMPRE).split(";", false):
		var n := texto.get_slice("=", 0)
		var velocidad := p.velocidad
		_ir(_lugar(texto))
		if n.begins_with("junta"):
			p.velocidad = 0
			_juntar(_lugar(texto)[0])
		var medidas := {}
		for modo in modos:
			for o in modo.get_slice("=", 1).split(",") if modo.contains("=") else PackedStringArray():
				_aplicar(o)
			while not p._dibuja_todo():      # con otro nivel hay que sembrar de nuevo
				await get_tree().process_frame
			for i in 30:
				await get_tree().process_frame
			medidas[modo.get_slice("=", 0)] = await _medir(cuadros)
			medidas[modo.get_slice("=", 0)].hay = _que_hay()
			if p.argumentos.has("carpeta"):
				await RenderingServer.frame_post_draw
				DirAccess.make_dir_recursive_absolute(p.argumentos.carpeta)
				get_viewport().get_texture().get_image().save_png("%s/%s-%s.png" % [p.argumentos.carpeta, n, modo.get_slice("=", 0)])
			for o in modo.get_slice("=", 1).split(",") if modo.contains("=") else PackedStringArray():
				if o.begins_with("sin_"):
					_prender(o.trim_prefix("sin_"), true)
			_como_siempre()
		for i in 4:
			await get_tree().process_frame
		r.lugares[n] = {"medidas": medidas, "hay": _que_hay(), "a_la_vista": _a_la_vista()}
		if n in p.argumentos.get("partes", "").split(","):
			r.por_parte[n] = await _por_parte()
		p.velocidad = velocidad
	if p.argumentos.has("maxima"):
		r["procesador_us"] = {"a velocidad normal": await _procesador(_lugar("pelea")[0])}
		var normal := p.velocidad
		p.velocidad = Partida3D.SIN_LIMITE
		for texto: String in p.argumentos.get("lugares", DE_SIEMPRE).split(";", false):
			var n := texto.get_slice("=", 0)
			if n in p.argumentos.maxima.split(","):
				_ir(_lugar(texto))
				for i in 20:
					await get_tree().process_frame
				r.lugares[n].medidas["a toda velocidad"] = await _medir(150)
		p.velocidad = normal
		r.procesador_us["a toda velocidad"] = await _procesador(_lugar("pelea")[0], Partida3D.SIN_LIMITE, 150)
		r.procesador_us["todas las unidades a la vista"] = await _procesador(_lugar("pelea")[0], 0, 200)
	return r


# Con él y sin él, alternando de a pocos cuadros: así pesa igual lo que hagan otros programas y lo que pase en la partida
func _dios(texto: String) -> Dictionary:
	var e := p.entidades
	var cual := texto.get_slice(":", 0)
	var nodos := {"dragon": [e.cielo.del_dragon], "thor": [e.cielo.trueno], "fenix": [e.cielo.fenix], "jing_nung": [e.sabios.dragon], "gran_sanador": [e.sabios.sanador],
			"dominamentes": [e.sabios.mentes], "kukulcan": [e.de_kukulcan], "isis": [e.de_isis], "genio": [e.del_humo.genio], "unkulunkulu": [e.del_humo.viejo]}
	for n: String in nodos:
		if cual == "todos" or cual == n:
			var modelo: Array = e.unidades.todas().filter(func(t: Tropa) -> bool: return t.name == n)
			for q: Node in modelo if texto.ends_with(":modelo") else nodos[n] if texto.ends_with(":efectos") else nodos[n] + modelo:
				q.add_to_group("dios")
	_ir(_lugar(p.argumentos.lugares.get_slice(";", 0)))
	var apagar := func(si: bool) -> void:
		if not texto.ends_with(":luces"):
			_prender("dios", not si)
			return
		for n: Node in get_tree().get_nodes_in_group("dios"):
			for l: Light3D in n.find_children("*", "Light3D", true, false):      # a su visible lo maneja cada uno
				l.light_cull_mask = 0 if si else 0xFFFFFFFF
	var bloques: Array[Vector2] = []      # cuándo, y el quinto más bajo de lo que tardó la placa
	var empezo := Time.get_ticks_msec()
	for k in int(p.argumentos.get("cuadros", "500")) / 8:
		apagar.call(k % 2 == 1)
		for i in 3:                       # la placa contesta atrasada: éstos todavía son del estado anterior
			await get_tree().process_frame
		_placa.clear()
		_anotando = true
		for i in 5:
			await get_tree().process_frame
		_anotando = false
		var v := _placa.duplicate()
		v.sort()
		bloques.append(Vector2((Time.get_ticks_msec() - empezo) / 1000.0, v[1]))
	apagar.call(false)
	var segundos := {}
	var sin := 0.0
	for k in range(2, bloques.size() - 1, 2):
		var habia := (bloques[k - 1].y + bloques[k + 1].y) / 2.0
		(segundos.get_or_add(int(bloques[k].x), []) as Array).append(bloques[k].y - habia)
		sin += habia / (bloques.size() / 2 - 1)
	for s: int in segundos:
		segundos[s].sort()
		segundos[s] = snappedf(segundos[s][segundos[s].size() / 2], 0.01)
	return {"dios": texto, "ms_en_cada_segundo": segundos, "sin": snappedf(sin, 0.1)}


# Todas las unidades del mapa, en filas alrededor de un punto. Con el juego en pausa quedan ahí: la foto no se vuelve a leer.
func _juntar(donde: Vector2) -> void:
	var seres := p.entidades._seres.values()
	var lado := ceili(sqrt(seres.size()))
	for i in seres.size():
		var s: Entidades3D.Ser = seres[i]
		s.ahora = donde + Vector2(i % lado - lado / 2.0, i / lado - lado / 2.0) * Vector2(1.0, 0.8)
		s.antes = s.ahora
		s.accion = Entidades3D.ATACA if i % 3 else Entidades3D.MARCHA
		s.golpe = 1
		if s.en_rapido:
			s.en_rapido.poner_en(s)


# Órdenes de dibujo y miles de triángulos, para lo que se ve y para su sombra, y la memoria de texturas
func _que_hay() -> Dictionary:
	var info := {"texturas_mb": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576}
	for tipo in [["luz", RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE], ["sombra", RenderingServer.VIEWPORT_RENDER_INFO_TYPE_SHADOW]]:
		info["dibujos_" + tipo[0]] = get_viewport().get_render_info(tipo[1], Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME)
		info["miles_" + tipo[0]] = get_viewport().get_render_info(tipo[1], Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME) / 1000
	return info


# Cuántas cosas entran en la pantalla.
func _a_la_vista() -> Dictionary:
	var pantalla := get_viewport().get_visible_rect()
	var adentro := func(l: Vector3) -> bool: return not p.camara.is_position_behind(l) and pantalla.has_point(p.camara.unproject_position(l))
	return {"unidades": p.entidades.lugares.values().filter(adentro).size(),
			"construcciones": p.entidades._obras.values().filter(func(o: Dictionary) -> bool: return adentro.call(Vector3(o.centro.x, o.y, o.centro.y))).size()}


const PARTES := ["sombra", "suelo", "pasto", "arboles", "arbustos", "piedras", "cantos", "flores", "construcciones", "humo", "tropa", "marcadores", "agua", "niebla", "interfaz", "msaa"]

# Apagar y prender, alternando, para que lo que hagan otros programas pese igual en las dos. En ms, placa, dibujo y guiones; y miles de
# triángulos, contando los de la sombra.
# --sin_mundo: con el 3D apagado, para lo que cuesta décimas y al lado de un cuadro de 20 ms no se distingue (la interfaz).
func _por_parte() -> Dictionary:
	get_viewport().disable_3d = p.argumentos.has("sin_mundo")
	var partes := {}
	for parte: String in p.argumentos.get("cuales", ",".join(PARTES)).split(","):
		_abrir(parte)
		var placa: Array[float] = []
		var dibujo: Array[float] = []
		var guiones: Array[float] = []
		var miles := 0
		var vueltas := int(p.argumentos.get("vueltas", "5"))
		for i in vueltas:
			var con := await _medir(14)
			miles = _miles()
			_prender(parte, false)
			var sin := await _medir(14)
			miles -= _miles()
			_prender(parte, true)
			placa.append(con.bajo_placa - sin.bajo_placa)
			dibujo.append(con.bajo_dibujo - sin.bajo_dibujo)
			guiones.append(con.bajo_guiones - sin.bajo_guiones)
		var r := [placa, dibujo, guiones]
		for v: Array in r:
			v.sort()
		partes[parte] = r.map(func(v: Array) -> float: return snappedf(v[vueltas / 2], 0.01)) + [miles]
	get_viewport().disable_3d = false
	return partes


# El panel de la primera unidad propia, o el informe de economía, que son de los que más llevan
func _abrir(parte: String) -> void:
	if parte in ["panel", "panel_e_informe"]:
		var u := p.interfaz.indice.unidades
		for f in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
			if p.interfaz.indice.es_propio(u[f]):
				p.interfaz.eleccion.elegir("u", [u[f]] as Array[int])
				break
	if parte in ["informe", "panel_e_informe"] and not p.interfaz.reportes.visible:
		p.interfaz.reportes.abrir(Simulacion.REPORTE_ECONOMIA)


func _miles() -> int:
	return RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1000


func _prender(parte: String, si: bool) -> void:
	match parte:
		"sombra": p.sol.shadow_enabled = si
		"msaa": get_viewport().msaa_3d = Nivel3D.de("bordes") if si else Viewport.MSAA_DISABLED
		"interfaz": p.interfaz.visible = si
		"niebla": p._todo_a_la_vista = not si          # y la apaga partida3d.gd en el cuadro siguiente
		"minimapa": p.interfaz.minimapa.visible = si
		"marcas": p.interfaz.marcas.visible = si
		"barra": p.interfaz.barra.visible = si
		"panel", "informe", "panel_e_informe", "noticias":      # con la transparencia: lo que no se ve no se dibuja, y ellos se prenden solos
			for n: Control in [p.interfaz.panel] if parte == "panel" else [p.interfaz.reportes] if parte == "informe" else [p.interfaz.avisos] if parte == "noticias" else [p.interfaz.panel, p.interfaz.reportes]:
				n.modulate.a = 1.0 if si else 0.0
		"barra_y_minimapa":
			p.interfaz.barra.visible = si
			p.interfaz.minimapa.visible = si
		_:
			for n in get_tree().get_nodes_in_group(parte):
				if si:
					n.visible = n.get_meta("se_veia", true)
				else:
					n.set_meta("se_veia", n.visible)
					n.visible = false


# ---------- la peor cámara

## Recorre el mapa entero mirando desde cada lugar, y se queda con los más caros para la placa y para el procesador.
## --anchos=24,16.5,8,62  --cada=12 casilleros
func _barrido() -> Dictionary:
	p.velocidad = 0
	var r := {}
	for ancho in p.argumentos.get("anchos", "24").split_floats(","):
		var cada := int(p.argumentos.get("cada", "12"))
		var filas := []
		for z in range(cada / 2, Mapa3D.LADO, cada):
			for x in range(cada / 2, Mapa3D.LADO, cada):
				filas.append(await _probar([Vector2(x, z) - Vector2.ONE * Mapa3D.MITAD, ancho, 0.0, 0.0]))
		filas.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.placa > b.placa)
		# alrededor de los cinco peores, más fino y girando
		var finas := filas.slice(0, 3)
		for f: Dictionary in filas.slice(0, 5):
			for giro in [0.0, 90.0, 180.0, 270.0]:
				for d in [Vector2.ZERO, Vector2(cada / 3.0, 0), Vector2(-cada / 3.0, 0), Vector2(0, cada / 3.0), Vector2(0, -cada / 3.0)]:
					finas.append(await _probar([f.donde + d, ancho, 0.0, giro]))
		finas.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.placa > b.placa)
		var todas := filas.map(func(f: Dictionary) -> float: return f.placa)
		var por_dibujo := filas + finas
		por_dibujo.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.dibujo > b.dibujo)
		r[str(ancho)] = {"lugares": filas.size(), "placa_mediana": todas[todas.size() / 2], "placa_p95": todas[todas.size() / 20],
				"peores": finas.slice(0, 5).map(_contar), "peores_para_el_procesador": por_dibujo.slice(0, 3).map(_contar)}
	return r


func _contar(f: Dictionary) -> Dictionary:
	return {"camara": "%.0f,%.0f,%.1f,0,%.0f" % [f.donde.x + Mapa3D.MITAD, f.donde.y + Mapa3D.MITAD, f.ancho, f.giro], "placa": f.placa, "dibujo": f.dibujo, "unidades": f.hay.unidades, "construcciones": f.hay.construcciones}


func _probar(l: Array) -> Dictionary:
	_ir(l)
	for i in 3:
		await get_tree().process_frame
	var m := await _medir(5)
	return {"donde": l[0], "ancho": l[1], "giro": l[3], "placa": m.placa[0], "dibujo": m.dibujo[0], "hay": _a_la_vista()}


# ---------- lo que todavía no tiene modelo, estimado

func _todas_realistas() -> void:
	var g := p.entidades.gente
	var hay := range(1, 11).filter(func(r: int) -> bool: return Gente.realista(r, 0) and Gente.realista(r, 3))
	for s: Entidades3D.Ser in p.entidades._seres.values():
		if s.clase != 72 or s.tropa == null or s.tropa._juego:
			continue
		var cual := Gente.ASPECTOS.find(str(s.tropa.name).get_slice("_", 1))
		var clave := 1000000 + s.raza * 100 + cual
		if not g.tropas.has(clave):
			var otra: int = hay[(s.raza + cual) % hay.size()]
			g.tropa(otra, 0)                     # que esté abierto su archivo
			var de := Gente.PERSONAS + Gente.ETNIAS[otra] + ".glb"
			g.tropas[clave] = g._nueva(de, 0 if cual < 3 else 3, g._comunes[de])
		s.tropa = g.tropas[clave]


func _vestir_lo_que_falta() -> void:
	var e := p.entidades
	for forma in ["caravana", "arma", "barco", "monstruo", "dios"]:      # la gente ya tiene los suyos
		if not e.tropas.has(forma):
			var t := e.sumar_tropa(forma, Gente.SOLDADO_NORMANDO)
			for n: MultiMeshInstance3D in t.get_children():
				_copiar_texturas(n.material_override)
	_propias = e.escenas.keys()            # lo que ya tiene su modelo va con el suyo
	for i in range(1, 11):
		if not e.escenas.has("edificio%d" % i):
			e.escenas["edificio%d" % i] = e.escenas.edificio5
	e.leer_fichas()
	e.vestir = _vestir
	for id in e._obras.keys():
		e._demoler(id)
	e._seres.clear()
	e.foto(p.sim)


var _propias := []
var _copias := {}            # "clave de la escena:material" -> su copia
var _texturas := {}

func _vestir(n: Node3D, clave: String, huella: Rect2i) -> void:
	if clave in _propias:
		return
	if clave.begins_with("edificio") and huella.size != Vector2i(3, 3):
		n.scale = Vector3(huella.size.x / 3.0, minf(huella.size.x, huella.size.y) / 3.0, huella.size.y / 3.0)
	for m: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		for s in m.mesh.get_surface_count():
			var de := m.get_active_material(s)
			var k := "%s:%d" % [clave, de.get_instance_id()]
			if not _copias.has(k):
				_copias[k] = de.duplicate()
				_copiar_texturas(_copias[k], clave)
			m.set_surface_override_material(s, _copias[k])


# Una textura distinta de verdad, con su lugar en la memoria de la placa. Las del suelo pisado y el atlas de los edificios son de todos: no se copian.
func _copiar_texturas(m: ShaderMaterial, clave := "") -> void:
	for u in m.shader.get_shader_uniform_list():
		var v: Variant = m.get_shader_parameter(u.name)
		if v is Texture2D and not (v is ImageTexture) and not v.resource_path.contains("suelo_"):
			if v.resource_path.get_file().begins_with("normando_"):
				continue
			var k := "%s:%s" % [clave, v.resource_path]
			if clave == "" or not _texturas.has(k):
				_texturas[k] = ImageTexture.create_from_image(v.get_image())
			m.set_shader_parameter(u.name, _texturas[k])


# ---------- el procesador

## El procesador: cada tarea por separado, en microsegundos, mirando una pelea. A toda velocidad, "un paso" son todos los del cuadro.
## Con velocidad 0, junta ahí a todas las unidades del mapa.
func _procesador(donde: Vector2, velocidad := 12, cuadros := 1800) -> Dictionary:
	var r := {}
	var habia := p.velocidad
	p.velocidad = velocidad
	p.set_process(false)
	p.camara.mirar(donde.x, donde.y)
	if velocidad == 0:
		_juntar(donde)
	var us := {"un paso con su foto": [], "poner el mapa al día": [], "poner las cosas al día": [], "dibujar un cuadro": [], "sembrar": [], "minimapa": [],
			"las partes de un turno": [], "interfaz: un paso": [], "interfaz: un cuadro": [], "interfaz: las marcas": []}
	var suyas: Array[int] = []          # lo peor: muchas elegidas
	for k in range(0, p.sim.unidades().size(), Simulacion.UNIDAD_CAMPOS):
		suyas.append(p.sim.unidades()[k])
	p.interfaz.eleccion.elegir("u", suyas.slice(0, 40))
	for i in cuadros:
		var t := Time.get_ticks_usec()
		var n := p.pasos
		var van := p.avanzar(1.0 / 60.0)
		if p.pasos != n:
			us["un paso con su foto"].append(Time.get_ticks_usec() - t)
			if velocidad >= Partida3D.SIN_LIMITE:      # ahí no va todo en cada cuadro
				t = Time.get_ticks_usec()
				p.mapa.con_apuro = true
				p.mapa.se_ve_hasta = p.camara.radio()
				p._mostrar_de_a_partes(1.0 / 60.0)
				us["las partes de un turno"].append(Time.get_ticks_usec() - t)
			else:
				t = Time.get_ticks_usec()
				p.entidades.despedir(p.sim)
				p.mapa.actualizar(p.sim, 1.0 / 60.0)
				us["poner el mapa al día"].append(Time.get_ticks_usec() - t)
				if us["poner el mapa al día"][-1] > 8000:
					print("PICO ", us["poner el mapa al día"][-1], " µs en el paso ", p.pasos, ", ", p.mapa.relieve.movidos().size(), " sectores movidos, ", p.mapa.tiempos())
				t = Time.get_ticks_usec()
				p.entidades.foto(p.sim)
				us["poner las cosas al día"].append(Time.get_ticks_usec() - t)
				t = Time.get_ticks_usec()
				p.interfaz.minimapa.foto(p.sim)
				us["minimapa"].append(Time.get_ticks_usec() - t)
			t = Time.get_ticks_usec()
			p.interfaz.foto()
			us["interfaz: un paso"].append(Time.get_ticks_usec() - t)
		t = Time.get_ticks_usec()
		if velocidad < Partida3D.SIN_LIMITE or p._turno == 2:
			p.mapa.vegetacion.seguir(p.camara.centro())
			us["sembrar"].append(Time.get_ticks_usec() - t)
		t = Time.get_ticks_usec()
		p.dibujar(1.0 / 60.0, van)
		us["dibujar un cuadro"].append(Time.get_ticks_usec() - t)
		t = Time.get_ticks_usec()
		p.interfaz.dibujar(1.0 / 60.0)
		us["interfaz: un cuadro"].append(Time.get_ticks_usec() - t)
		if i % (20 if velocidad == 12 else 1) == 0:      # con mucho que subir a la placa y ningún cuadro en el medio, se frena sola
			await get_tree().process_frame
			us["interfaz: las marcas"].append(p.interfaz.marcas.tardo)
	for k in us:
		if us[k].is_empty():
			continue
		us[k].sort()
		r[k] = {"mediana": us[k][us[k].size() / 2], "p95": us[k][int(us[k].size() * 0.95)], "maximo": us[k][-1]}
	p.velocidad = habia
	p.set_process(true)
	return r


func _bosque() -> Vector2:
	var u := PackedInt32Array()
	for c in p.mapa.vegetacion._arboles:
		var fila := PackedInt32Array()
		fila.resize(Simulacion.UNIDAD_CAMPOS)
		fila[Simulacion.UNIDAD_X] = c % Mapa3D.LADO * 32
		fila[Simulacion.UNIDAD_Y] = c / Mapa3D.LADO * 32
		u.append_array(fila)
	return get_parent()._amontonadas(u, func(_i: int) -> bool: return true) - Vector2.ONE * Mapa3D.MITAD


func _meseta() -> Vector2:
	var rampas := p.mapa.relieve.rampas()
	return Vector2(rampas[0], rampas[1]) - Vector2.ONE * Mapa3D.MITAD if rampas else Vector2.ZERO
