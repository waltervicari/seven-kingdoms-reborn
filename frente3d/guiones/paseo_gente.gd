# Para mirar y medir cómo se mueve la gente: unos pocos hacen siempre el mismo recorrido (esperan, arrancan, doblan, frenan, pegan y caen), paso a paso como
# en la simulación, y los dibuja lo mismo que los dibuja en la partida (Entidades3D y Gestos). Una foto no alcanza: hace falta la tira o el video.
#   ./sk godot paseo_gente --nombre x --fijo 30 --cuadros 700 --tamano 960x540 -- --seres=china:soldado,maya:aldeano
#   --seres=...              etnia:aspecto o etnia:aspecto:tono, uno por carril
#   --guion=...              qué hacen: "espera 2;va 3 0;va 2 2;golpe 1;cae". va: casilleros a lo largo y a lo ancho; marcha, lo mismo con el escudo en alto; espera, en segundos; golpe, cuántos
#   --secuencia=RUTA,CADA    guarda un .jpg cada tantos cuadros; el video lo hace ffmpeg
#   --sigue=0                la cámara va con ése; con --ancho=1.8 --inclina=20 --giro=60
#   --volcar=RUTA            lo que recibe la placa, cuadro por cuadro, para arte/personas/medir_andar.py
#   --huesos=RUTA            los movimientos de arte/personas/borrador_mov.py, sin construir nada
#   --costo=400              con --headless: cuánto tarda el procesador por persona y cuadro, con tantos
# 7k-moderno. GPL-3.0-or-later.
extends Node3D

@export var luces: Dictionary[String, Environment]

const GUION := "espera 2.5;va 3 0;va 2 2;va 0 2;espera 2;va 0 -1;espera 1.2;va -3 0;golpe 2;espera .6;va -1 -1;golpe 1;va 1 0;espera 3;va 0 -2;va -1 0;espera 2.5"
const VELOCIDAD := 0.125             # casilleros por paso

var o := {"seres": "normanda:soldado", "guion": GUION, "ancho": "7", "inclina": "35", "giro": "0"}
var e := Entidades3D.new()
var seres: Array[Entidades3D.Ser] = []
var ordenes := []                    # de cada uno: [qué, cuánto le falta...]
var va := []                         # por cuál va
var falta := []
var alfa := 0.0
var cuadro := 0
var volcado: FileAccess
var datos := PackedFloat32Array()


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--") and a.contains("="):
			o[a.get_slice("=", 0).trim_prefix("--")] = a.substr(a.find("=") + 1)
	Nivel3D.poner(Nivel3D.NOMBRES.find(o.get("calidad", "maxima")))
	Luz3D.poner("mediodia", luces, $Ambiente, $Sol)
	_piso()
	if o.has("huesos"):
		_borrador()
	add_child(e.gente)
	var quienes: PackedStringArray = o.seres.split(",")
	if o.has("costo"):
		var uno := quienes
		quienes = PackedStringArray()
		for i in int(o.costo):
			quienes.append(uno[i % uno.size()])
	for i in quienes.size():
		var de := quienes[i].split(":")
		var s := Entidades3D.Ser.new()
		s.id = i + 1
		s.azar = float(de[2]) if de.size() > 2 else fmod((i + 1) * 0.61803, 1.0)
		s.clase = 72
		s.gesto = Gestos.new(s.azar)
		s.raza = Gente.ETNIAS.find(de[0])
		s.tropa = e.gente.tropa(s.raza, Gente.ASPECTOS.find(de[1]))
		s.tropa.en_terreno(false)
		s.color = Reino.COLORES[2]
		s.accion = Entidades3D.QUIETA
		s.ahora = Vector2(0, i * 1.6) if not o.has("costo") else Vector2(i % 20, i / 20)
		s.antes = s.ahora
		s.visto_en = s.ahora
		seres.append(s)
		ordenes.append(o.guion.split(";"))
		va.append(-1)
		falta.append(0.0)
		if o.has("costo"):           # que no hagan todos lo mismo a la vez
			va[i] = i % (ordenes[i].size() - 1) - 1
	if o.has("secuencia"):
		DirAccess.make_dir_recursive_absolute(o.secuencia.get_slice(",", 0).get_base_dir())
	if o.has("nivel"):
		for t in e.gente.todas():
			t.fijar(o.nivel)
	if o.has("volcar"):
		_volcar_modelo()
	if o.has("costo"):
		_costo()
	_camara()


func _paso() -> void:
	for i in seres.size():
		var s := seres[i]
		s.antes = s.ahora
		s.rumbo_antes = s.rumbo_ahora
		if falta[i] <= 0.0 and va[i] + 1 < ordenes[i].size():
			va[i] += 1
			var n: PackedStringArray = ordenes[i][va[i]].split(" ")
			falta[i] = {"espera": float(n[1]) * 12.0, "va": maxf(absf(float(n[1])), absf(float(n[2] if n.size() > 2 else "0"))) * (1.41421 if n.size() > 2 and float(n[1]) and float(n[2]) else 1.0) / VELOCIDAD,
					"golpe": float(n[1]) * 7.0}.get("va" if n[0] == "marcha" else n[0], 9999.0) if n.size() > 1 else 9999.0
			s.golpe = 0
		var q: PackedStringArray = ordenes[i][va[i]].split(" ")
		match q[0]:
			"va", "marcha":
				var d := Vector2(float(q[1]), float(q[2])).normalized()
				s.ahora += d * minf(VELOCIDAD, falta[i] * VELOCIDAD)
				s.rumbo_ahora = atan2(d.x, d.y)
				s.accion = Entidades3D.MARCHA
				s.cubierta = q[0] == "marcha"
			"golpe":
				s.accion = Entidades3D.ATACA
				s.golpe = s.golpe % 7 + 1
			"cae":
				s.accion = Entidades3D.MUERE
				s.golpe = 0
			_:
				s.accion = Entidades3D.QUIETA
		s.cuadro = s.cuadro + 1 if s.accion == Entidades3D.MUERE else 1
		s.golpe = s.golpe if s.accion == Entidades3D.ATACA else 0
		s.parada = 0 if s.antes != s.ahora else s.parada + 1
		falta[i] -= 1.0


func _dibujar(delta: float) -> void:
	e._reloj += delta
	for t in e.gente.todas():
		t.cuantos = 0
	for s in seres:
		var p := s.antes.lerp(s.ahora, alfa)
		e._pasa = delta
		p = s.gesto.seguir(p, s.rumbo_ahora, delta, delta)
		s.rumbo = s.gesto.rumbo
		s.visto_en = p
		var i := s.tropa.cuantos
		e._poner_soldado(s, Vector3(p.x, 0, p.y), alfa, delta, 0.0)
		if volcado:
			var m := s.antes.lerp(s.ahora, alfa)
			datos.append_array([cuadro, s.id, s.accion, s.golpe, s.parada, m.x, m.y, 0.0])
			datos.append_array(s.tropa._datos.slice(i * 20, i * 20 + 20))
	for t in e.gente.todas():
		t.subir()


func _process(delta: float) -> void:
	if o.has("costo"):
		return
	alfa += delta * 12.0
	while alfa >= 1.0:
		alfa -= 1.0
		_paso()
	_dibujar(delta)
	if cuadro == 0:
		Tropa.repartir(e.gente.todas(), 960.0 / float(o.ancho))
	if o.has("sigue"):
		_camara()
	cuadro += 1
	if o.has("secuencia"):
		var q: PackedStringArray = o.secuencia.split(",")
		if cuadro % int(q[1]) == 0:
			_guardar("%s%04d.jpg" % [q[0], cuadro / int(q[1])])
	if o.has("volcar") and cuadro == int(o.get("cuadros", "600")):
		volcado.store_buffer(datos.to_byte_array())
		volcado.close()
		print("VOLCADO ", cuadro)
		get_tree().quit()


func _guardar(ruta: String) -> void:
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_jpg(ruta, 0.93)


func _camara() -> void:
	var a := deg_to_rad(float(o.inclina))
	var g := deg_to_rad(float(o.giro))
	var medio := Vector3(1.5, 0.42, (seres.size() - 1) * 0.8)
	if o.has("sigue"):
		var s := seres[int(o.sigue)]
		medio = Vector3(s.visto_en.x, 0.45, s.visto_en.y)
	var dist := float(o.ancho) * 0.5 / (tan(deg_to_rad(20)) * get_viewport().get_visible_rect().size.aspect())
	$Camara.fov = 40.0
	$Camara.position = medio + Vector3(sin(g) * cos(a), sin(a), cos(g) * cos(a)) * dist
	$Camara.look_at(medio)


func _costo() -> void:
	for k in 60:
		_paso()
		_dibujar(1.0 / 12.0)
	var mejor := INF
	var todo := 0.0
	for vuelta in 12:
		var us := 0
		for k in 60:                 # a 60 cuadros por segundo
			alfa += 12.0 / 60.0
			if alfa >= 1.0:
				alfa -= 1.0
				_paso()
			var t := Time.get_ticks_usec()
			_dibujar(1.0 / 60.0)
			us += Time.get_ticks_usec() - t
		var c := us / 60.0 / seres.size()
		mejor = minf(mejor, c)
		todo += c / 12.0
	print("COSTO %d personas: %.2f us por persona y cuadro la mejor vuelta, %.2f la media" % [seres.size(), mejor, todo])
	get_tree().quit()


# Los movimientos de borrador_mov.py, en vez de los de movimientos.glb
func _borrador() -> void:
	var b := FileAccess.get_file_as_bytes(o.huesos + ".huesos")
	var clips: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(o.huesos + ".json")).clips
	e.gente._comunes[Gente.PERSONAS + "movimientos.glb"] = {"clips": clips, "huesos": Image.create_from_data(b.decode_u32(0), b.decode_u32(4), false, Image.FORMAT_RGBAH, b.slice(8))}


func _volcar_modelo() -> void:
	var c: Dictionary = seres[0].tropa._movimientos
	var img: Image = c.huesos
	var f := FileAccess.open(o.volcar + ".huesos", FileAccess.WRITE)
	f.store_32(img.get_width())
	f.store_32(img.get_height())
	f.store_buffer(img.get_data())
	f.close()
	f = FileAccess.open(o.volcar + ".json", FileAccess.WRITE)
	f.store_string(JSON.stringify({"clips": c.clips, "columnas": seres[0].tropa._modelo.columnas, "de": seres.map(func(s: Entidades3D.Ser) -> Dictionary: return s.tropa.clips)}))
	f.close()
	volcado = FileAccess.open(o.volcar + ".cuadros", FileAccess.WRITE)


func _piso() -> void:
	var m := MeshInstance3D.new()
	var p := PlaneMesh.new()
	p.size = Vector2(80, 80)
	m.mesh = p
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = load("res://arte/normandos/revision_pasto_color.webp")
	mat.uv1_scale = Vector3(26, 26, 1)
	mat.roughness = 1.0
	m.material_override = mat
	add_child(m)
