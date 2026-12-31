# Prueba la obra, el daño y el derrumbe de un edificio sin partida: le habla como le habla el juego y saca los cuadros.
#   ./sk godot obra_prueba --fijo 30 --cuadros 330 --nombre x -- --guion="obra 0 1 10" --salida=/tmp/x --cada=10
#   arte/armado/tira.py arma con ellos una tira o un video
#
#   --huella=4  una sede o una guarida: 4 x 4 casilleros
#   --escena=   la del edificio (fuerte_normando)      --salida=  carpeta donde deja los cuadros    --cada=  uno de cada tantos
#   --ancho=    casilleros a lo ancho (24, la cámara de juego; 8, de cerca)     --giro=  --incl=  --mira=x,y,z    --luz=dorada
#   --reino=    --numero=  elige el derrumbe             --lado=  ancho en píxeles de lo que guarda (960)
#   --png=1     guarda los cuadros enteros y sin comprimir, para restar uno de otro: con --fijo y el mismo guion salen siempre iguales. Sin la bandera,
#               las llamas ni el humo, que van con el reloj del motor; y con el azar del polvo siempre el mismo
#   --guion=    órdenes separadas por ";", una después de la otra:
#       obra DESDE HASTA SEGUNDOS     el avance llega a saltos, como en el juego (6 veces por segundo). DESDE puede ser "-": desde donde está
#       vida DESDE HASTA SEGUNDOS     lo mismo, ya terminado
#       quieto SEGUNDOS               no trabaja nadie y el avance no se mueve
#       espera SEGUNDOS               sigue igual
#       pausa SEGUNDOS                en pausa; después sigue
#       destruido | vendido | cancelado    y espera a que avise que terminó
#       encima                        construyen encima: apura al que se va y empieza otro ahí mismo. "destruido;espera 1;encima;obra 0 .4 6"
#   --agua=1    para el puerto: la orilla al fondo, el agua a -0,12 y el lecho a -0,87
#   --mundo=1   en el paisaje de la propuesta, con relieve, pasto y tropa: usa el edificio que ya está ahí. --luz=mediodia o dorada
#   --sinpolvo=1  para ver el derrumbe
#   --costo=ARCHIVO.json   en vez de todo eso, mide cuánto cuesta: ver _costo(). Con --contra=ESCENA compara el edificio quieto con otro.
#               --casos=quietos mide sólo los que llevan esa palabra. Hacen falta --cuadros 1500
# GPL-3.0-or-later. Parte de 7k-moderno.
extends Node3D

const CAMPO := 40.0
const CALIENTA := 12                 # cuadros antes de empezar

var edificio: Node3D
var _a := {}
var _cola: Array = []
var _cuadro := 0
var _guardados := 0
var _t := 0.0
var _golpes := 0

@onready var camara: Camera3D = $Camara


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--") and "=" in a:
			_a[a.get_slice("=", 0).trim_prefix("--")] = a.substr(a.find("=") + 1)
	Nubes.ver = not _a.has("sinpolvo")
	if _a.has("costo"):
		_cuadro = -1
		_encuadrar()
		_costo(_a.costo)
		return
	if _a.has("mundo"):
		_al_mundo()
	else:
		_poner(int(_a.get("reino", "1")))
	if _a.has("agua"):
		_al_agua()
	_escuchar()
	for o: String in String(_a.get("guion", "obra 0 1 12")).split(";", false):
		_cola.append(o.strip_edges().split(" ", false))
	if _a.has("salida"):
		DirAccess.make_dir_recursive_absolute(_a.salida)
	if not _a.has("mundo"):
		_encuadrar()


func _poner(reino: int) -> void:
	edificio = (load("res://escenas/%s.tscn" % _a.get("escena", "fuerte_normando")) as PackedScene).instantiate()
	if _a.has("huella"):
		edificio.set("huella", Vector2i.ONE * int(_a.huella))
	edificio.set("reino", reino)
	add_child(edificio)
	if _a.has("png"):
		seed(1)
		for n: Node3D in edificio.find_children("*", "Node3D", true, false):
			if n is Antorcha or n is GPUParticles3D or n.name == "bandera":
				n.visible = false


func _al_agua() -> void:
	$Piso.position = Vector3(0, 0, -31.55)      # la tierra, hasta la orilla
	for q: Array in [[-0.87, Color(0.55, 0.47, 0.33), 1.0], [-0.12, Color(0.10, 0.27, 0.36, 0.72), 0.15]]:
		var mat := StandardMaterial3D.new()
		mat.albedo_color = q[1]
		mat.roughness = q[2]
		mat.metallic_specular = 0.05
		if q[1].a < 1.0:
			mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
		var n := MeshInstance3D.new()
		n.mesh = PlaneMesh.new()
		n.mesh.size = Vector2(60, 60)
		n.material_override = mat
		n.position = Vector3(0, q[0], 28.3)
		add_child(n)


func _escuchar() -> void:
	var e := edificio
	e.get_node("Piezas").numero = int(_a.get("numero", "0"))
	e.termino.connect(func() -> void:
		print("OBRA termino en el segundo %.2f, %d golpes" % [_t, _golpes])
		e.queue_free()
		if edificio == e:
			edificio = null)
	e.golpe.connect(func(_l: Vector3, _f: float, _m: String) -> void: _golpes += 1)


func _al_mundo() -> void:
	for n in ["Ambiente", "Sol", "Camara", "Piso"]:
		get_node(n).free()
	OS.set_environment("SK_LUZ", _a.get("luz", "mediodia"))
	OS.set_environment("SK_REINO", _a.get("reino", "1"))
	var m: Node3D = (load("res://escenas/propuesta.tscn") as PackedScene).instantiate()
	add_child(m)
	Piezas3D.relieve = true
	edificio = m.find_children("*", "EdificioVivo", true, false)[0]
	var c := edificio.global_position
	m.mirar(Vector2(c.x, c.z - 0.4), float(_a.get("ancho", "9")), float(_a.get("incl", "46")), float(_a.get("giro", "0")))


func _encuadrar() -> void:
	var ancho := float(_a.get("ancho", "24"))
	var m := String(_a.get("mira", "0,0.6,0" if ancho < 12 else "0,0,0")).split_floats(",")
	var centro := Vector3(m[0], m[1], m[2])
	var aspecto: float = float(get_viewport().size.x) / get_viewport().size.y
	var dist: float = ancho / (2.0 * tan(deg_to_rad(CAMPO / 2.0)) * aspecto)
	var incl := deg_to_rad(float(_a.get("incl", "50")))
	var giro := deg_to_rad(float(_a.get("giro", "0")))
	camara.fov = CAMPO
	$Sol.directional_shadow_max_distance = dist * 2.1 + 4.0
	if _a.get("luz", "") == "dorada":
		$Sol.rotation_degrees = Vector3(-34, -63, 0)
		$Sol.light_color = Color(1.0, 0.83, 0.60)
		$Sol.light_energy = 2.6
	camara.position = centro + Vector3(sin(giro) * cos(incl), sin(incl), cos(giro) * cos(incl)) * dist
	camara.look_at(centro)


func _process(delta: float) -> void:
	if _a.has("costo"):
		return
	_cuadro += 1
	if _cuadro == 2:
		_mandar(0.0)      # que ya esté como al principio mientras se compilan los sombreadores
	if _cuadro <= CALIENTA:
		return
	_t += delta
	_mandar(delta)
	if _a.has("salida") and (_cuadro - CALIENTA - 1) % int(_a.get("cada", "10")) == 0:
		_guardar.call_deferred(_t)


func _guardar(t: float) -> void:
	await RenderingServer.frame_post_draw
	var i := get_viewport().get_texture().get_image()
	if _a.has("png"):
		i.save_png("%s/%05d_%.2f.png" % [_a.salida, _guardados, t])
		_guardados += 1
		return
	var lado := int(_a.get("lado", "960"))
	i.resize(lado, roundi(lado * float(i.get_height()) / i.get_width()), Image.INTERPOLATE_LANCZOS)
	i.save_jpg("%s/%05d_%.2f.jpg" % [_a.salida, _guardados, t], 0.92)
	_guardados += 1


var _va := 0.0                       # segundos dentro de la orden de ahora
var _ultimo := 0.0
var _cada := 0.0


func _mandar(delta: float) -> void:
	if _cola.is_empty() or edificio == null:
		return
	var o: PackedStringArray = _cola[0]
	_va += delta
	match o[0]:
		"obra", "vida":
			var desde := _ultimo if o[1] == "-" else float(o[1])
			var dura := float(o[3])
			_cada -= delta
			if _cada <= 0.0 or _va >= dura:
				_cada = 1.0 / 6.0
				var v := lerpf(desde, float(o[2]), clampf(_va / maxf(dura, 0.001), 0.0, 1.0))
				v = floorf(v * 200.0 + 0.001) / 200.0
				if o[0] == "obra":
					edificio.obra(v, true)
				else:
					edificio.vida(v)
			if _va >= dura and delta > 0.0:
				_ultimo = float(o[2])
				_pasar()
		"quieto":
			edificio.obra(_ultimo, false)
			if _va >= float(o[1]):
				_pasar()
		"espera":
			if _va >= float(o[1]):
				_pasar()
		"pausa":
			edificio.pausa(true)
			if _va >= float(o[1]):
				edificio.pausa(false)
				_pasar()
		"encima":
			if delta > 0.0:
				edificio.apurar()
				_poner(2)
				_escuchar()
				edificio.obra(0.0, true)      # en este mismo cuadro, como la partida: si no, se lo ve uno entero, terminado
				_ultimo = 0.0
				_pasar()
		"destruido", "vendido", "cancelado":
			if delta > 0.0:
				edificio.terminar(o[0])
				_pasar()


func _pasar() -> void:
	_cola.pop_front()
	_va = 0.0
	_cada = 0.0


# ---------- costo
# La placa integrada baja su reloj cuando le sobra tiempo, y la comparten otros programas: se la mantiene ocupada con un dibujo aparte, se
# mide de a pares, un caso y el otro alternados, y el resultado se lleva a 2000 MHz (el mismo método que revision_edificios.gd).

const VUELTAS := 11
var _mhz := 0.0


func _costo(archivo: String) -> void:
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	_lastre()
	var nada := Node3D.new()
	add_child(nada)
	var casos := {"cinco quietos": _grupo(5, func(_e: Node3D, _i: int) -> void: pass),
			"tres obras y dos derrumbes": _grupo(5, func(e: Node3D, i: int) -> void:
				if i < 3:
					e.obra([0.35, 0.55, 0.75][i], true)
				else:
					e.terminar("destruido")),
			"cinco dañados": _grupo(5, func(e: Node3D, _i: int) -> void: e.vida(0.3)),
			"cinco obras": _grupo(5, func(e: Node3D, i: int) -> void: e.obra([0.35, 0.55, 0.75, 0.45, 0.65][i], true)),
			"cinco derrumbes": _grupo(5, func(e: Node3D, _i: int) -> void: e.terminar("destruido"))}
	if _a.has("contra"):
		casos["cinco quietos, los de antes"] = _grupo(5, func(_e: Node3D, _i: int) -> void: pass, _a.contra)
	var r := {}
	if _a.has("casos"):                # todos juntos no entran en los 90 segundos que da ./sk godot
		for c: String in casos.keys():
			if not c.contains(_a.casos):
				casos[c].free()
				casos.erase(c)
	for c: String in casos:
		_prender(casos[c], false)
	for c: String in casos:
		var d: Array[float] = []
		for v in VUELTAS:
			for e: Node3D in casos[c].get_children():        # los derrumbes, siempre en el mismo momento: a mitad de la caída
				var p := e.get_node_or_null("Piezas") as Piezas3D
				if p and p._que == Piezas3D.CAYENDO:
					p._t = 1.6
					p._sigue = 0
			_prender(casos[c], true)
			var con := await _medir()
			_prender(casos[c], false)
			var sin := await _medir()
			d.append(con - sin)
		d.sort()
		r[c] = {"placa_ms": snappedf(d[VUELTAS / 2], 0.01), "de": snappedf(d[1], 0.01), "a": snappedf(d[-2], 0.01), "guiones_ms": snappedf(_guiones(casos[c]), 0.001), "reloj_mhz": roundi(_mhz)}
	r["triangulos"] = {}
	for c: String in casos:
		_prender(casos[c], true)
		for i in 3:
			await get_tree().process_frame
		r.triangulos[c] = RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
		_prender(casos[c], false)
	var f := FileAccess.open(archivo, FileAccess.WRITE)
	f.store_string(JSON.stringify(r, "  "))
	f.close()
	print("COSTO ", JSON.stringify(r))
	var foto := get_node_or_null("/root/CapturaAutomatica")
	if foto:                               # ya está: que saque la foto y cierre
		foto.vistos = foto.cuadros - 2


func _prender(n: Node3D, si: bool) -> void:
	n.visible = si
	n.process_mode = Node.PROCESS_MODE_INHERIT if si else Node.PROCESS_MODE_DISABLED


func _grupo(cuantos: int, que: Callable, escena := "") -> Node3D:
	var g := Node3D.new()
	add_child(g)
	for i in cuantos:
		var e: Node3D = (load(escena if escena else "res://escenas/%s.tscn" % _a.get("escena", "fuerte_normando")) as PackedScene).instantiate()
		e.position = Vector3((i % 3 - 1) * 5.0, 0, (i / 3 - 0.5) * 5.0)
		g.add_child(e)
		if e.has_node("Piezas"):
			e.get_node("Piezas").numero = i
		que.call(e, i)
	return g


# Lo que tardan en el procesador, por cuadro, los guiones de todo el grupo
func _guiones(g: Node3D) -> float:
	var t := Time.get_ticks_usec()
	for i in 60:
		for e in g.get_children():
			if e.has_node("Piezas") and e.get_node("Piezas").is_processing():
				e.get_node("Piezas")._process(0.004)
	return (Time.get_ticks_usec() - t) / 60000.0


func _medir() -> float:
	var vp := get_viewport().get_viewport_rid()
	for i in 4:
		await get_tree().process_frame
	var v: Array[float] = []
	var mhz := 0.0
	for i in 12:
		await get_tree().process_frame
		v.append(RenderingServer.viewport_get_measured_render_time_gpu(vp))
		mhz += _reloj_placa() / 12.0
	v.sort()
	_mhz = mhz
	return v[6] * mhz / 2000.0


func _reloj_placa() -> float:
	for d in DirAccess.get_directories_at("/sys/class/drm/card1/device/hwmon/"):
		var f := FileAccess.open("/sys/class/drm/card1/device/hwmon/" + d + "/freq1_input", FileAccess.READ)
		if f:
			return f.get_line().to_float() / 1e6
	return 2000.0


func _lastre() -> void:
	var s := Shader.new()
	s.code = "shader_type canvas_item; void fragment(){ float a = UV.x + TIME; for (int i = 0; i < 3000; i++) { a = sin(a * 1.7 + UV.y); } COLOR = vec4(a); }"
	var m := ShaderMaterial.new()
	m.shader = s
	var c := ColorRect.new()
	c.size = Vector2(2000, 1500)
	c.material = m
	var v := SubViewport.new()
	v.size = Vector2i(2000, 1500)
	v.disable_3d = true
	v.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	v.add_child(c)
	add_child(v)
	# y algo que lea la profundidad, como la niebla de guerra: en una partida eso ya está pagado, y el polvo también la lee
	var q := MeshInstance3D.new()
	q.mesh = QuadMesh.new()
	var n := ShaderMaterial.new()
	n.shader = Shader.new()
	n.shader.code = "shader_type spatial; render_mode unshaded, blend_mix, depth_draw_never; uniform sampler2D d : hint_depth_texture; void fragment(){ ALBEDO = vec3(texture(d, SCREEN_UV).r); ALPHA = 0.01; }"
	q.mesh.surface_set_material(0, n)
	q.position = Vector3(0, 0.5, 0)
	add_child(q)
