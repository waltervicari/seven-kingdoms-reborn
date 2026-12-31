# Escena para mirar lo que hay en arte/unidades. ./sk godot revision_unidades --nombre x -- y cualquiera de estos:
#   --cuales=caravana,balista   cuáles (todos los que hay)
#   --clip=caminar --t=0.2      qué hacen y en qué momento (quieto; sin t, se mueven)
#   --clips=quieto,atacar_1     columnas de movimientos, uno por fila; --tiempos=0,0.1,0.2, columnas de momentos de --clip
#   --giros=20,110,200,290      columnas mirando para otros lados: con --t=0, los cuatro costados
#   --giro=20 --inclina=50      hacia dónde miran, y desde qué alto se los mira
#   --reino=2                   0 a 7; "todos", uno distinto por columna
#   --ancho=24                  casilleros a lo ancho: la cámara de juego. Sin esto, entra justo
#   --nivel=cerca|juego|lejos   qué modelo; si no, el que toca por la distancia
#   --escala=1                  al lado, para comparar el tamaño: un soldado y el fuerte. Con --escala=0, nadie; con --escala=soldado, sólo él
#   --separa=2.2                casilleros entre uno y otro
#   --piso=agua                 un mar de estudio en lugar del pasto, para los barcos
#   --alto=2.3                  a cuántos casilleros del suelo: los dioses vuelan
#   --cuantos=20                tantos de cada uno: para comparar lo que cuestan
#   --mira=0,1.0,0.7            a qué punto apunta la cámara (x, alto, hacia acá): para ver una parte de cerca, con --ancho=0.8
# 7k-moderno. GPL-3.0-or-later.
extends Node3D

const FUERTE := "res://arte/normandos/fuerte.glb"

var o := {"cuales": "", "clip": "quieto", "reino": "2", "inclina": "50", "giro": "20", "separa": "2.2", "escala": "soldado"}
var unidades := Unidades.new()
var gente := Gente.new()
var sabios := DiosesSabios3D.new()
var trueno: Thor3D = Thor3D.new()
var puestos: Array[Dictionary] = []
var reloj := 0.0


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--") and a.contains("="):
			o[a.get_slice("=", 0).trim_prefix("--")] = a.get_slice("=", 1)
	add_child(unidades)
	add_child(gente)
	add_child(sabios)
	add_child(trueno)
	Luz3D.tomar($Sol)
	var cuales: Array = Array(o.cuales.split(",", false)) if o.cuales else unidades.modelos.keys()
	var por := "clips" if o.has("clips") else "tiempos" if o.has("tiempos") else "giros" if o.has("giros") else ""
	if o.has("cuantos"):
		var uno := cuales.duplicate()
		for i in int(o.cuantos) - 1:
			cuales.append_array(uno)
	var columnas: Array = Array(o[por].split(",")) if por else cuales
	var filas := cuales.size() if por else 1
	var separa := float(o.separa)
	var lados := Vector2(columnas.size(), filas) * separa
	for f in filas:
		for c in columnas.size():
			var nombre: String = cuales[f] if por else columnas[c]
			var t := unidades.tropa(Unidades.NOMBRES.find_key(nombre) if nombre in Unidades.NOMBRES.values() else 0)
			if t == null:
				push_error("no hay modelo de «%s»; hay: %s" % [nombre, ", ".join(unidades.modelos.keys())])
				continue
			_poner(t, Vector3((c - (columnas.size() - 1) * 0.5) * separa, 0, (f - (filas - 1) * 0.5) * separa), columnas[c] if por == "clips" else o.clip,
					float(columnas[c]) if por == "tiempos" else float(o.t) if o.has("t") else -1.0, float(columnas[c] if por == "giros" else o.giro), c)
	if o.escala != "0":
		var borde := lados.x / 2.0
		_poner(gente.tropa(1, 0), Vector3(borde + 0.35, 0, lados.y / 2.0 - separa * 0.5), "quieto", 0.0, 20.0, 0)
		lados.x += 1.5
		if o.escala == "1":
			var fuerte: Node3D = load(FUERTE).instantiate()
			fuerte.position = Vector3(borde + 2.6, 0, -0.6)
			add_child(fuerte)
			lados = Vector2(lados.x + 6.0, maxf(lados.y, 3.4))
	var forma := get_viewport().get_visible_rect().size.aspect()
	var a := deg_to_rad(float(o.inclina))
	var ancho := float(o.ancho) if o.has("ancho") else maxf(lados.x + 0.3, (lados.y * sin(a) + 1.0) * forma)
	var dist := ancho * 0.5 / (tan(deg_to_rad(20)) * forma)
	var medio := Vector3(0.6 if o.escala == "soldado" else 0.0, 0.45, 0)
	if o.has("mira"):
		var m: PackedFloat64Array = o.mira.split_floats(",")
		medio = Vector3(m[0], m[1], m[2])
	$Camara.fov = 40.0
	$Camara.position = medio + Vector3(0, sin(a) * dist, cos(a) * dist)
	$Camara.look_at(medio)
	for p in puestos:
		p.tropa.fijar(o.get("nivel", "cerca" if dist < 13.0 else "lejos"))
	_piso()
	_process(0.0)


func _poner(t: Tropa, donde: Vector3, clip: String, momento: float, giro: float, k: int) -> void:
	t.en_terreno(false)
	puestos.append({"tropa": t, "pos": donde + Vector3.UP * float(o.get("alto", "0")), "clip": clip, "t": momento, "giro": deg_to_rad(giro), "tono": fmod(0.13 + k * 0.61803, 1.0),
			"reino": Reino.COLORES[(k % 7 + 1) if o.reino == "todos" else int(o.reino)]})


func _process(delta: float) -> void:
	reloj += delta
	for p in puestos:
		p.tropa.cuantos = 0
	sabios.empezar(delta)
	trueno.empezar(delta, Vector2.ZERO, 12.0)
	for p in puestos:
		var t: float = p.t if p.t >= 0.0 else reloj + p.tono * 3.0
		if not p.tropa.clips[p.clip][2] and p.t < 0.0:
			t = fposmod(t, p.tropa.clips[p.clip][1] + 0.5)
		var donde := Transform3D(Basis(Vector3.UP, p.giro).scaled(Vector3.ONE * float(Unidades.TALLA.get(p.tropa.name, 1.0))), p.pos)
		p.tropa.poner(p.tropa.cuantos, donde, p.clip, t, p.reino, p.tono)
		if p.tropa.name == JingNung3D.NOMBRE:
			sabios.dragon.ser(puestos.find(p), p.tropa, donde, p.clip, t, p.clip == "caminar", p.tono)
		sabios.dios(0, Unidades.NOMBRES.find_key(String(p.tropa.name)) if String(p.tropa.name) in Unidades.NOMBRES.values() else 0, donde, p.clip, t, p.clip == "caminar", p.tono)
		if p.tropa.name == &"thor":
			trueno.ser(puestos.find(p), p.tropa, donde, p.clip, t, p.tono)
	trueno.subir()
	Luz3D.alumbrar()
	sabios.subir(delta, {})
	for p in puestos:
		p.tropa.subir()


func _piso() -> void:
	var m := MeshInstance3D.new()
	var p := PlaneMesh.new()
	p.size = Vector2(80, 80)
	m.mesh = p
	var mat := StandardMaterial3D.new()
	if o.get("piso", "") == "agua":
		var olas := NoiseTexture2D.new()
		olas.width = 512
		olas.height = 512
		olas.seamless = true
		olas.as_normal_map = true
		olas.bump_strength = 5.0
		olas.noise = FastNoiseLite.new()
		olas.noise.frequency = 0.012
		await olas.changed
		mat.albedo_color = Color(0.10, 0.27, 0.32)
		mat.normal_enabled = true
		mat.normal_texture = olas
		mat.uv1_scale = Vector3(14, 14, 1)
		mat.roughness = 0.35
		m.material_override = mat
		add_child(m)
		return
	mat.albedo_texture = load("res://arte/normandos/revision_pasto_color.webp")
	mat.uv1_scale = Vector3(26, 26, 1)
	mat.roughness = 1.0
	m.material_override = mat
	add_child(m)
