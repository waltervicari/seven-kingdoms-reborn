# Escena para mirar a la gente (arte/gente). ./sk godot revision_gente --nombre x -- y cualquiera de estos:
#   --etnias=maya,griega     cuáles (todas); una fila por etnia
#   --aspectos=rey,minero    cuáles (los ocho); una columna por aspecto
#   --clip=caminar --t=0.2   qué hacen y en qué momento (quieto; sin t, se mueven)
#   --reino=2                0 a 7; "todos", uno distinto por fila
#   --ancho=24               casilleros a lo ancho: la cámara de juego. Sin esto, entra justo
#   --inclina=50 --giro=25   desde qué alto se mira, y hacia dónde miran ellos
#   --comparar=1             cada una, al lado de la de antes (arte/gente): vieja, nueva, vieja, nueva
#   --alto=0.42              a qué altura se mira: 0.85, la cara
#   --anda=1                 caminan de verdad, avanzando lo que avanzan en la partida
#   --calidad=media          con las texturas y los niveles de esa calidad (maxima)
#   --msaa=0|2|4             bordes suaves (2)
#   --nivel=cerca|juego|lejos  qué modelo; si no, el que toca por la distancia
#   --en_fila=1              una etnia al lado de la otra: para una sola fila con todas
#   --mezcla=normanda:soldado,vieja:maya:rey   una sola fila con cualquiera de cualquier etnia; con «vieja:», la de arte/gente
#   --clips=guardia,atacar_1 columnas de movimientos en vez de aspectos, con el primer aspecto; «atacar_1@0.22», cada una en su momento
#   --tonos=6                columnas de individuos distintos del mismo aspecto
#   --multitud=330           tantos del primero, en una grilla: para medir. aspectos=vieja:aldeano, los de antes
#   --luz=mediodia          la luz: mediodia y dorada son las de la partida (luz3d.gd); taller, la que tenía antes esta escena, más débil
#   --heridas=0,0.3,0.6,1    columnas de cuánta vida le falta, del primer aspecto; --herida=0.5, todos igual; --fresca=0 a 1, qué tan nueva es (1)
#   --fondo=4a0c0a           sin pasto ni cielo, con ese color detrás: para los retratos (arte/interfaz/retratos/bustos.py)
#   --tiempos=0,0.1,0.2      columnas de momentos de un mismo movimiento (--clip)
# 7k-moderno. GPL-3.0-or-later.
extends Node3D

@export var luces: Dictionary[String, Environment]

var o := {"etnias": "", "aspectos": "", "clip": "quieto", "reino": "2", "inclina": "50", "giro": "20", "separa": "1.0", "luz": "mediodia"}
var gente := Gente.new()
var puestos: Array[Dictionary] = []
var reloj := 0.0


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--") and a.contains("="):
			o[a.get_slice("=", 0).trim_prefix("--")] = a.get_slice("=", 1)
	Nivel3D.poner(Nivel3D.NOMBRES.find(o.get("calidad", "maxima")))
	Texturas3D.acomodar.call_deferred()      # cuando ya estén cargadas: al tamaño que van en la partida con esa calidad
	if o.has("msaa"):
		get_viewport().msaa_3d = {"0": Viewport.MSAA_DISABLED, "2": Viewport.MSAA_2X, "4": Viewport.MSAA_4X}[o.msaa]
	if o.luz != "taller":
		Luz3D.poner(o.luz, luces, $Ambiente, $Sol)
	if o.has("fondo"):
		$Ambiente.environment = $Ambiente.environment.duplicate()
		$Ambiente.environment.background_mode = Environment.BG_COLOR
		$Ambiente.environment.background_color = Color(o.fondo)
		$Ambiente.environment.ambient_light_source = Environment.AMBIENT_SOURCE_SKY      # si no, el fondo tiñe los metales
		$Ambiente.environment.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
		$Ambiente.environment.fog_enabled = false
	else:
		_piso()
	add_child(gente)
	var etnias: Array = Array(o.etnias.split(",", false)) if o.etnias else Gente.ETNIAS.slice(1)
	var aspectos: Array = Array(o.aspectos.split(",", false)) if o.aspectos else Array(Gente.ASPECTOS)
	var columnas: Array = Array(o.clips.split(",")) if o.has("clips") else Array(o.heridas.split(",")) if o.has("heridas") else range(int(o.tonos)) if o.has("tonos") else Array(o.tiempos.split(",")) if o.has("tiempos") else aspectos
	if o.has("comparar"):
		var dobles := []
		for a in columnas:
			if etnias.any(func(e: String) -> bool: return Gente.realista(Gente.ETNIAS.find(e), Gente.ASPECTOS.find(a))):
				dobles.append("vieja:" + a)
			dobles.append(a)
		columnas = dobles
	var mezcla: bool = o.has("mezcla")
	if mezcla:
		etnias = [""]
		columnas = Array(o.mezcla.split(","))
	var separa := float(o.separa)
	for f in etnias.size():
		for c in columnas.size():
			var cual: String = columnas[c] if mezcla else aspectos[0] if o.has("clips") or o.has("heridas") or o.has("tonos") or o.has("tiempos") else columnas[c]
			var vieja := cual.begins_with("vieja:")
			cual = cual.trim_prefix("vieja:")
			var t := gente.tropa(Gente.ETNIAS.find(cual.get_slice(":", 0) if mezcla else etnias[f]), Gente.ASPECTOS.find(cual.get_slice(":", 1) if mezcla else cual), vieja)
			if t == null:
				continue
			t.en_terreno(false)
			puestos.append({"tropa": t, "pos": Vector3((c - (columnas.size() - 1) * 0.5) * separa, 0, (f - (etnias.size() - 1) * 0.5) * separa * 1.25),
					"reino": Reino.COLORES[(f % 7 + 1) if o.reino == "todos" else int(o.reino)], "clip": columnas[c].get_slice("@", 0) if o.has("clips") else o.clip,
					"herida": float(columnas[c]) if o.has("heridas") else float(o.get("herida", "0")),
					"t": float(columnas[c]) if o.has("tiempos") else float(str(columnas[c]).get_slice("@", 1)) if str(columnas[c]).contains("@") else float(o.t) if o.has("t") else -1.0,
					"tono": fmod(0.13 + (f * 9 + c) * 0.61803, 1.0) if not o.has("tono") else float(o.tono)})
	if o.has("multitud"):
		var uno: Dictionary = puestos[0]
		puestos.clear()
		var n := int(o.multitud)
		var por_fila := ceili(sqrt(n * 1.6))
		for i in n:
			puestos.append(uno.merged({"pos": Vector3((i % por_fila - por_fila * 0.5) * separa, 0, (i / por_fila - n / por_fila * 0.5) * separa), "tono": fmod(i * 0.61803, 1.0)}, true))
	var lados := Vector2(columnas.size() * separa, etnias.size() * separa * 1.25)
	if o.has("en_fila"):
		for q in puestos:
			q.pos = Vector3(q.pos.z / 1.25, 0, q.pos.x * 1.25)
		lados = Vector2(etnias.size() * separa, columnas.size() * separa * 1.25)
	var forma := get_viewport().get_visible_rect().size.aspect()
	var ancho := float(o.ancho) if o.has("ancho") else maxf(lados.x + 0.5, (lados.y * sin(deg_to_rad(float(o.inclina))) + 1.1) * forma)
	var dist := ancho * 0.5 / (tan(deg_to_rad(20)) * forma)
	var a := deg_to_rad(float(o.inclina))
	$Camara.fov = 40.0
	var alto := float(o.get("alto", "0.42"))
	$Camara.position = Vector3(0, alto + sin(a) * dist, cos(a) * dist)
	$Camara.look_at(Vector3(0, alto, 0))
	_process(0.0)                    # los cuenta
	Tropa.repartir(gente.todas(), get_viewport().get_visible_rect().size.x / ancho)
	if o.has("nivel"):
		for t in gente.todas():
			t.fijar(o.nivel)
	_process(0.0)


func _process(delta: float) -> void:
	reloj += delta
	for p in puestos:
		p.tropa.cuantos = 0
	for p in puestos:
		var t: float = p.t if p.t >= 0.0 else reloj * (2.0 if p.clip.begins_with("caminar") or p.clip == "avanzar" else 1.0) + p.tono * 3.0      # caminar va al doble: movimientos.py, de_verdad
		if not p.tropa.clips[p.clip][2] and p.t < 0.0:
			t = fposmod(t, p.tropa.clips[p.clip][1] + 0.4)
		var b := Basis(Vector3.UP, deg_to_rad(float(o.giro)))
		var va: Vector3 = b.z * (t / p.tropa.clips[p.clip][1] * Entidades3D.POR_CICLO) if o.has("anda") else Vector3.ZERO
		p.tropa.poner(p.tropa.cuantos, Transform3D(b, p.pos + va), p.clip, t, p.reino, p.tono, "", 0.0, 0.0, p.herida, 0.0, float(o.get("fresca", "1")))
	for p in puestos:
		p.tropa.subir()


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
