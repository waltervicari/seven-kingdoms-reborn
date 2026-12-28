# Escena de revisión del soldado normando (propuesta de estilo G-07).
# Teclas 1 a 6, o argumentos después de "--":
#   --vista=grupo    30 soldados de dos reinos a la cámara de juego (es la que abre)
#   --vista=cerca    uno solo: --anim=quieto --giro=30 --dist=1.7 --alto=0.5 --inclina=12 --t=0.2 (si falta t, se mueve); --tono=0.4 elige al individuo
#   --vista=fila     cada animación en movimiento, una al lado de la otra
#   --vista=carga    --cuantos=300 --modo=tropa|esqueletos --nivel=cerca|lejos
#   --vista=tira     cuadros congelados de una animación; --vista=paso, la caminata sobre una grilla
#   --vista=reposo   la pose de modelado desde cinco lados
# 7k-moderno. GPL-3.0-or-later.
extends Node3D

const SOLDADO := "res://arte/normandos/soldado.glb"

@onready var camara: Camera3D = $Camara
static var elegida := "grupo"
var opciones := {"vista": elegida, "anim": "", "alto": "0.5", "dist": "", "giro": "0"}


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--") and a.contains("="):
			opciones[a.get_slice("=", 0).trim_prefix("--")] = a.get_slice("=", 1)
	_piso()
	call("_vista_" + opciones["vista"])


func _piso() -> void:
	var m := MeshInstance3D.new()
	var p := PlaneMesh.new()
	p.size = Vector2(80, 80)
	m.mesh = p
	# sólo para revisar con un suelo creíble: el terreno de verdad es de otra tarea
	var ruido := FastNoiseLite.new()
	ruido.frequency = 0.012
	ruido.fractal_octaves = 6
	var pasto := Gradient.new()
	pasto.colors = PackedColorArray([Color("3b3a20"), Color("4d5128"), Color("5f6a30"), Color("77743f")])
	pasto.offsets = PackedFloat32Array([0.2, 0.42, 0.62, 0.85])
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = _textura_ruido(ruido, pasto)
	mat.normal_enabled = true
	mat.normal_texture = _textura_ruido(ruido, null)
	mat.normal_scale = 0.8
	mat.uv1_scale = Vector3(14, 14, 1)
	mat.roughness = 1.0
	m.material_override = mat
	add_child(m)


func _textura_ruido(ruido: FastNoiseLite, colores: Gradient) -> NoiseTexture2D:
	var t := NoiseTexture2D.new()
	t.width = 1024
	t.height = 1024
	t.seamless = true
	t.noise = ruido
	t.generate_mipmaps = true
	t.color_ramp = colores
	t.as_normal_map = colores == null
	t.bump_strength = 12.0
	return t


func _soldado(pos: Vector3, giro := 0.0) -> Node3D:
	var s: Node3D = (load(SOLDADO) as PackedScene).instantiate()
	add_child(s)
	s.position = pos
	s.rotation_degrees.y = giro
	for m: MeshInstance3D in s.find_children("*", "MeshInstance3D", true, false):
		m.visible = m.name == "cerca"            # para revisar, siempre el detallado
		m.visibility_range_end = 0.0
		if opciones.has("tono"):
			m.set_instance_shader_parameter("tono", float(opciones["tono"]))
	return s


func _mirar(objetivo: Vector3, dist: float, inclina: float, fov := 40.0) -> void:
	camara.fov = fov
	var a := deg_to_rad(inclina)
	camara.position = objetivo + Vector3(0, sin(a), cos(a)) * dist
	camara.look_at(objetivo)


# Pose de modelado desde cinco lados, para juzgar silueta y proporciones.
func _vista_reposo() -> void:
	var giros := [0, 45, 90, 180, 235]
	for i in giros.size():
		var s := _soldado(Vector3((i - 2) * 0.86, 0, 0), giros[i])
		var e: Skeleton3D = s.find_children("*", "Skeleton3D", true, false)[0]
		for n in ["escudo", "espada", "ballesta"]:
			e.set_bone_pose_scale(e.find_bone(n), Vector3.ONE * 0.001)
	_mirar(Vector3(0, 0.5, 0), 3.4, 8, 40)


func _congelar(s: Node3D, anim: String, t: float) -> void:
	var ap: AnimationPlayer = s.find_children("*", "AnimationPlayer", true, false)[0]
	if not ap.has_animation(anim):
		push_error("no existe la animación " + anim)
		return
	ap.play(anim)
	ap.seek(t, true)
	ap.pause()


# Tira: N copias congeladas a lo largo de una animación. --giro=90 las muestra de costado.
# --avance=1.5 corre cada copia lo que habría caminado: el pie apoyado no tiene que moverse del suelo.
func _vista_tira() -> void:
	var anim: String = opciones["anim"]
	var n := int(opciones.get("n", "8"))
	var filas := int(opciones.get("filas", "1"))
	var paso := float(opciones.get("paso", "0.9"))
	var inclina := float(opciones.get("inclina", "8"))
	var largo := 0.0
	for i in n:
		var c := i % (n / filas)
		var f := i / (n / filas)
		var s := _soldado(Vector3((c - (n / filas - 1) * 0.5) * paso, 0, f * 1.5), float(opciones["giro"]))
		if largo == 0.0:
			var ap: AnimationPlayer = s.find_children("*", "AnimationPlayer", true, false)[0]
			largo = ap.get_animation(anim).length
		var t := largo * i / n if opciones.get("ciclo", "1") == "1" else largo * i / (n - 1)
		_congelar(s, anim, t)
	var ancho := (n / filas) * paso
	_mirar(Vector3(0, float(opciones["alto"]), (filas - 1) * 0.6), ancho * 0.5 / tan(deg_to_rad(20)) / 1.7778 * 1.04 if opciones["dist"] == "" else float(opciones["dist"]), inclina, 40)


# Un soldado animado, de cerca. --dist, --giro, --alto
func _vista_cerca() -> void:
	var s := _soldado(Vector3.ZERO, float(opciones["giro"]))
	if opciones["anim"] == "" and opciones["vista"] == "cerca":
		opciones["anim"] = "quieto"
	if opciones["anim"] != "":
		if opciones.has("t"):
			_congelar(s, opciones["anim"], float(opciones["t"]))
		else:
			_reproducir(s, opciones["anim"])
	_mirar(Vector3(0, float(opciones["alto"]), 0), 1.75 if opciones["dist"] == "" else float(opciones["dist"]), float(opciones.get("inclina", "12")))



# ---------------------------------------------------------------- multitudes
const REINOS := [Color("2b4fbd"), Color("b0201a"), Color("2f8a3a"), Color("d08c1a")]

var tropa: Tropa
var gente: Array[Dictionary] = []
var reloj := 0.0
var _t0 := 0
var _tiempos: Array[float] = []


# Cámara de juego de la guía: 40 grados de campo, inclinada 50, unas 24 celdas de ancho a la vista.
func _camara_juego(centro := Vector3.ZERO, ancho := 24.0) -> void:
	var dist := ancho * 0.5 / (tan(deg_to_rad(20)) * 16.0 / 9.0)
	_mirar(centro, dist, 50)


# 30 soldados de dos reinos: caminan, esperan, pelean, tiran y caen.
func _vista_grupo() -> void:
	seed(7)
	var c: PackedStringArray = opciones.get("centro", "0,0").split(",")
	_camara_juego(Vector3(float(c[0]), 0, float(c[1])), float(opciones.get("ancho", "24")))
	_armar_tropa(60)
	for i in 10:     # columna que camina hacia el sudeste
		_alistar(Vector3(-6.2 + (i % 2) * 1.0, 0, -4.6 + (i / 2) * 1.0), 40.0, "caminar", 0, true)
	for i in 5:      # choque de dos líneas
		_alistar(Vector3(-1.2 + i * 1.05, 0, -1.3), 0.0, ["atacar_1", "atacar_2", "guardia", "atacar_1", "guardia"][i], 0)
		_alistar(Vector3(-1.1 + i * 1.05, 0, -0.05), 180.0, ["guardia", "atacar_1", "atacar_2", "morir", "atacar_2"][i], 1)
	for i in 5:      # ballesteros atrás
		_alistar(Vector3(0.2 + i * 1.0, 0, 2.5), 180.0, "ballesta", 1)
	for i in 5:      # descansan
		_alistar(Vector3(-4.0 + (i % 3) * 0.95, 0, 2.2 + (i / 3) * 1.0), randf_range(-40, 40), "quieto", 1)


# --modo=tropa (una orden de dibujo) o esqueletos (un nodo por soldado). --cuantos=300
func _vista_carga() -> void:
	if DisplayServer.get_name() == "headless":      # si no, duerme 6,9 ms por cuadro y no se mide nada
		OS.low_processor_usage_mode = false
		OS.low_processor_usage_mode_sleep_usec = 0
	seed(7)
	_camara_juego(Vector3(0, 0, 0), float(opciones.get("ancho", "24")))
	var n := int(opciones.get("cuantos", "300"))
	var lados := 25
	if opciones.get("modo", "tropa") == "tropa":
		_armar_tropa(n)
		for i in n:
			_alistar(Vector3((i % lados - 12) * 0.95, 0, (i / lados - n / lados * 0.5) * 1.05), randf_range(0, 360),
					["caminar", "caminar", "guardia", "atacar_1", "atacar_2", "ballesta", "quieto"].pick_random(), i % 4)
	else:
		for i in n:
			var s := _soldado(Vector3((i % lados - 12) * 0.95, 0, (i / lados - n / lados * 0.5) * 1.05), randf_range(0, 360))
			var ap: AnimationPlayer = s.find_children("*", "AnimationPlayer", true, false)[0]
			ap.play(["caminar", "guardia", "quieto"].pick_random())
			ap.seek(randf() * 2.0)
			for m: MeshInstance3D in s.find_children("*", "MeshInstance3D", true, false):
				m.visible = m.name == opciones.get("nivel", "lejos")
				m.visibility_range_begin = 0.0
				m.set_instance_shader_parameter("reino", REINOS[i % 4])
				m.set_instance_shader_parameter("tono", randf())


func _armar_tropa(capacidad: int) -> void:
	tropa = Tropa.new()
	add_child(tropa)
	tropa.preparar(SOLDADO, capacidad)
	# el mismo cambio que usa el .glb: a la cámara de juego se dibuja el liviano
	var cerca := camara.position.length() < 13.0
	tropa.nivel(opciones["nivel"] == "cerca" if opciones.has("nivel") else cerca)


func _alistar(pos: Vector3, giro: float, clip: String, reino: int, marcha := false) -> void:
	gente.append({"pos": pos, "giro": giro + randf_range(-6, 6), "clip": clip, "fase": randf() * 4.0, "reino": REINOS[reino],
			"tono": randf(), "talla": randf_range(0.96, 1.04), "marcha": marcha})


var _cpu_tropa: Array[float] = []


func _process(delta: float) -> void:
	var ahora := Time.get_ticks_usec()
	if _t0 > 0:
		_tiempos.append((ahora - _t0) / 1000.0)
	_t0 = ahora
	reloj += delta
	if tropa:
		for i in gente.size():
			var g := gente[i]
			var b := Basis(Vector3.UP, deg_to_rad(g.giro)).scaled(Vector3.ONE * g.talla)
			var p: Vector3 = g.pos
			var t: float = g.fase + reloj
			if g.marcha:
				# el paso depende de lo recorrido, no del reloj: 0,75 celdas por ciclo de medio segundo
				var d := 1.5 * reloj
				p += b.z.normalized() * d
				t = g.fase + d / (0.75 * g.talla) * 0.5
			elif not tropa.clips[g.clip][2] and g.clip != "morir":
				t = fposmod(t, tropa.clips[g.clip][1])
			tropa.poner(i, Transform3D(b, p), g.clip, t, g.reino, g.tono)
		tropa.subir()
		_cpu_tropa.append((Time.get_ticks_usec() - ahora) / 1000.0)
	if _tiempos.size() == int(opciones.get("medir", "90")):
		var v := _tiempos.slice(30)
		v.sort()
		print("CUADRO ms: mediana %.2f, p95 %.2f, proceso de CPU %.2f" % [v[v.size() / 2], v[int(v.size() * 0.95)], Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0])
		if tropa:
			_cpu_tropa.sort()
			print("TROPA ms de CPU para ubicar y animar a todos: mediana %.2f" % _cpu_tropa[_cpu_tropa.size() / 2])


# Media vuelta de caminata a velocidad 4 (1,5 celdas por segundo), con una copia cada 1/24 s puesta donde
# estaría de verdad y separada en filas. La grilla del suelo es de 0,1 celdas: el pie que apoya no se corre.
func _vista_paso() -> void:
	for i in 6:
		var t := i / 24.0
		var s := _soldado(Vector3(-0.5 + 1.5 * t + (i % 6) * 0.0, 0, 0), 90)
		s.position += Vector3((i - 2.5) * 1.0, 0, 0)
		_congelar(s, "caminar", t)
		for k in 9:
			var l := MeshInstance3D.new()
			var b := BoxMesh.new()
			b.size = Vector3(0.006, 0.002, 0.5)
			l.mesh = b
			l.position = Vector3((i - 2.5) * 1.0 - 0.5 + (k - 3) * 0.1, 0.002, 0.05)
			var m := StandardMaterial3D.new()
			m.albedo_color = Color(1, 0.3, 0.1) if k == 3 else Color(0.9, 0.9, 0.8)
			l.material_override = m
			add_child(l)
	_mirar(Vector3(0, 0.45, 0), 4.7, 12)


# Cada animación en movimiento, con su nombre.
func _vista_fila() -> void:
	var nombres := ["quieto", "caminar", "guardia", "avanzar", "atacar_1", "atacar_2", "ballesta", "morir"]
	for i in nombres.size():
		var x := (i - (nombres.size() - 1) * 0.5) * 1.15
		var s := _soldado(Vector3(x, 0, 0), 25)
		_reproducir(s, nombres[i])
		for m: MeshInstance3D in s.find_children("*", "MeshInstance3D", true, false):
			m.set_instance_shader_parameter("tono", i * 0.137)
		var l := Label3D.new()
		l.text = nombres[i]
		l.font_size = 40
		l.pixel_size = 0.003
		l.position = Vector3(x, 0.12, 0.55)
		l.rotation_degrees.x = -60
		add_child(l)
	_mirar(Vector3(0, 0.45, 0), 7.2, 20)


func _reproducir(s: Node3D, anim: String) -> void:
	var ap: AnimationPlayer = s.find_children("*", "AnimationPlayer", true, false)[0]
	ap.play(anim)
	if ap.get_animation(anim).loop_mode == Animation.LOOP_NONE:
		ap.animation_finished.connect(func(_n: StringName) -> void:
			if anim == "morir":
				await get_tree().create_timer(1.5).timeout
			ap.stop()
			ap.play(anim))


func _unhandled_key_input(e: InputEvent) -> void:
	var k := e as InputEventKey
	var i := k.keycode - KEY_1
	var vistas := ["grupo", "cerca", "fila", "carga", "paso", "reposo"]
	if k.pressed and i >= 0 and i < vistas.size():
		elegida = vistas[i]
		get_tree().reload_current_scene()
