# Escena de revisión de los pueblos y del fuerte (G-07). Se maneja con variables de entorno, o con lo mismo en minúsculas después de «--»:
#   ./sk godot revision_edificios --nombre x --tamano 1920x1200 -- --raza=4 --vista=piezas
#   VISTA = juego (el pueblo y el fuerte) | fuerte | aldea | pueblo | pueblo_grande (3, 7 y 10 casas, en distribuciones del juego)
#           | piezas (todas las del pueblo, en filas) | casa_1, pozo... (una sola)   REINO = 1..7   REINO2 = 1..7
#   LEJOS = 1 (el modelo de la cámara de juego, aunque se mire de cerca)   ANCHO = casilleros a lo ancho   MIRA = x,y,z
#   RAZA = 4: el pueblo de esa etnia (race_id) en vez del normando; RAZA = 1,4: mezclado, una casa de cada una, como en la partida
#   LUZ = mediodia | dorada (las dos luces que usa la escena del terreno)
#   COSTO = archivo.json (mide cuánto cuestan el pueblo y el fuerte prendiéndolos y apagándolos, y lo guarda ahí)
#   SIN = 1 (sin edificios, para medir el piso solo)   GIRO = grados de la cámara alrededor del punto mirado
# GPL-3.0-or-later. Parte de 7k-moderno.
extends Node3D

const TRAZAS := {      # distribuciones de TOWNSLOT: tipo de lugar, código, x, y
	"aldea": [[3, 2, 101, 7], [4, 0, 27, 50], [1, 31, 38, 58], [1, 31, 99, 74], [3, 2, 86, 77], [3, 2, 112, 89], [3, 2, 87, 102], [1, 21, 47, 110]],      # A-21
	"pueblo": [[1, 12, 60, 20], [1, 31, 112, 34], [1, 12, 20, 37], [3, 2, 66, 49], [4, 0, 27, 50], [3, 2, 51, 73], [1, 12, 106, 77], [1, 31, 29, 110], [1, 12, 111, 114], [1, 12, 74, 124]],      # A-43
	"pueblo_grande": [[1, 13, 77, 24], [1, 13, 113, 26], [1, 13, 31, 31], [4, 0, 27, 50], [1, 13, 123, 64], [1, 12, 30, 66], [1, 23, 77, 73], [1, 12, 12, 101], [1, 12, 57, 103], [1, 13, 118, 105], [1, 12, 92, 128]],      # A-78
}
const INCLINACION := 50.0
const CAMPO := 40.0

var _razas: PackedStringArray

@onready var camara: Camera3D = $Camara


func _ready() -> void:
	var vista := _env("VISTA", "juego")
	var pueblo: Node3D = get_node_or_null("Pueblo")
	_razas = _env("RAZA", "1").split(",")
	if _razas[0] != "1":
		var otro: Pueblo3D = load("res://escenas/pueblos/pueblo%s.tscn" % _razas[0]).instantiate()
		otro.position = pueblo.position
		pueblo.free()
		pueblo = otro
		add_child(otro)
	var fuerte: Node3D = get_node_or_null("Fuerte")
	if _env("SIN", "0") == "1":
		for n in [pueblo, fuerte]:
			if n:
				n.free()
		pueblo = null
		fuerte = null
	if pueblo:
		pueblo.set("reino", int(_env("REINO", "1")))
	if fuerte:
		fuerte.set("reino", int(_env("REINO2", _env("REINO", "1"))))
		if _env("LEJOS", "0") == "1":
			for g: GeometryInstance3D in fuerte.get_node("Lejos").find_children("*", "GeometryInstance3D", true, false):
				g.visibility_range_begin = 0.01
	var centro := Vector3.ZERO
	var ancho := 24.0
	var filas := {}
	if pueblo:
		filas = _armar_pueblo(pueblo, vista)
	if vista in TRAZAS:
		centro = $LugarPueblo.position
		ancho = 8.0
	elif vista == "piezas":
		centro = Vector3(0, 0, 0.6)
		ancho = 9.5
	elif filas.has(vista):
		centro = pueblo.position + filas[vista] + Vector3(0, 0.5, 0)
		ancho = 3.2
	elif vista == "fuerte":
		centro = $LugarFuerte.position
		ancho = 8.0
	ancho = float(_env("ANCHO", str(ancho)))
	if _env("MIRA", "") != "":
		var q := _env("MIRA", "").split_floats(",")
		centro = Vector3(q[0], q[1], q[2])
	var aspecto: float = float(get_viewport().size.x) / get_viewport().size.y
	var dist: float = ancho / (2.0 * tan(deg_to_rad(CAMPO / 2.0)) * aspecto)
	var incl := deg_to_rad(float(_env("INCL", str(INCLINACION))))
	var giro := deg_to_rad(float(_env("GIRO", "0")))
	camara.fov = CAMPO
	$Sol.directional_shadow_max_distance = dist * 2.1 + 4.0
	if _env("LUZ", "mediodia") == "dorada":
		$Sol.rotation_degrees = Vector3(-34, -63, 0)
		$Sol.light_color = Color(1.0, 0.83, 0.60)
		$Sol.light_energy = 2.6
		var cielo: ProceduralSkyMaterial = $Ambiente.environment.sky.sky_material
		cielo.sky_top_color = Color(0.24, 0.38, 0.62)
		cielo.sky_horizon_color = Color(0.86, 0.70, 0.52)
		cielo.ground_horizon_color = Color(0.62, 0.52, 0.40)
	camara.position = centro + Vector3(sin(giro) * cos(incl), sin(incl), cos(giro) * cos(incl)) * dist
	camara.look_at(centro)
	if _env("COSTO", "") != "":
		_costo(_env("COSTO", ""), [pueblo, fuerte])


# Pone el pueblo como lo pone la partida, o todas sus piezas en filas; devuelve dónde quedó cada una
func _armar_pueblo(p: Pueblo3D, vista: String) -> Dictionary:
	p.distancia_lejos = 0.01 if _env("LEJOS", "0") == "1" else 1000.0 if vista != "juego" else p.distancia_lejos
	if vista == "juego" or vista in TRAZAS or vista == "fuerte":
		var filas := PackedInt32Array()
		for r in _razas:
			var suyo: Pueblo3D = load("res://escenas/pueblos/pueblo%s.tscn" % r).instantiate()
			suyo.distancia_lejos = p.distancia_lejos
			p.catalogos[int(r)] = suyo
			tree_exiting.connect(suyo.free)
		for l: Array in TRAZAS.get(vista, TRAZAS.pueblo):
			filas.append_array([0, l[0], 0, int(_razas[filas.size() / Simulacion.LUGAR_CAMPOS % _razas.size()]), l[1], l[2], l[3]])
		p.poner(filas, Vector2i.ZERO, false)
		return {}
	$Fuerte.visible = false
	p.position = Vector3.ZERO
	var donde := {}
	var todas := p.piezas.instantiate()
	for n in todas.get_children():
		donde[String(n.name)] = Vector3((donde.size() % 5 - 2) * 1.9, 0, donde.size() / 5 * 1.9 - 1.9)
	todas.free()
	for n: String in donde:
		var m := p._pieza(n)
		p.add_child(m)
		m.position = donde[n]
	p.pintar()
	return donde


# ---------- costo: el mismo método que la escena del terreno
# La placa integrada baja su reloj cuando le sobra tiempo, y la comparten otros programas: se la mantiene ocupada con
# un dibujo aparte, se alterna con y sin edificios, y el resultado se lleva a 2000 MHz.

func _costo(archivo: String, partes: Array) -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	_lastre()
	var r := {}
	for caso: String in ["los dos", "pueblo", "fuerte"]:
		var cuales: Array = partes if caso == "los dos" else [partes[0] if caso == "pueblo" else partes[1]]
		var d: Array[float] = []
		var total: Array[float] = []
		for i in 5:
			for n: Node3D in cuales:
				n.visible = true
			var con := await _medir()
			for n: Node3D in cuales:
				n.visible = false
			var sin := await _medir()
			for n: Node3D in cuales:
				n.visible = true
			d.append(con - sin)
			total.append(con)
		d.sort()
		total.sort()
		r[caso] = {"cuesta_ms": snappedf(d[2], 0.01), "cuadro_entero_ms": snappedf(total[2], 0.01), "reloj_mhz": roundi(_mhz), "min": snappedf(d[0], 0.01), "max": snappedf(d[4], 0.01)}
	var f := FileAccess.open(archivo, FileAccess.WRITE)
	f.store_string(JSON.stringify(r, "  "))
	f.close()


func _medir() -> float:
	var vp := get_viewport().get_viewport_rid()
	for i in 4:
		await get_tree().process_frame
	var v: Array[float] = []
	var mhz := 0.0
	for i in 10:
		await get_tree().process_frame
		v.append(RenderingServer.viewport_get_measured_render_time_gpu(vp))
		mhz += _reloj() / 10.0
	v.sort()
	_mhz = mhz
	return v[5] * mhz / 2000.0


var _mhz := 0.0      # reloj medio de la última medición


func _reloj() -> float:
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


func _env(n: String, d: String) -> String:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--%s=" % n.to_lower()):
			return a.get_slice("=", 1)
	var v := OS.get_environment(n)
	return v if v != "" else d
