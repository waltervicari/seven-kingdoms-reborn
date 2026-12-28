# Escena de la propuesta de estilo (G-07): cámara, dos luces, lugares del pueblo, el fuerte y los soldados,
# y las tomas fijas. La maneja arte/terreno/tomas.py con variables de entorno (./sk no reenvía argumentos):
#   SK_LUZ=dorada|mediodia   SK_VISTA=juego|pueblo|fuerte|costa|batalla|general|mar|meseta
#   SK_REINO=0..7  color del pueblo, el fuerte y su tropa
#   SK_CAMARA=x,z,ancho,grados[,giro]  mira cualquier otro lugar (para revisar de cerca)
#   SK_TOMAS=CARPETA  saca todas las vistas, las mide y termina    SK_SIN=pasto,arboles,...  apaga partes para medir
#   SK_CAMARAS="nombre=x,z,ancho,grados,giro;..."  con SK_TOMAS: esas cámaras en vez de las vistas fijas
# GPL-3.0-or-later
extends Node3D

const CARPETA_NORMANDOS := "res://arte/normandos/"
# en qué momento se saca cada toma: la patrulla queda en el camino, a la vista y sin tapar
const MOMENTOS := {"juego": -2.6, "general": -2.6, "pueblo": -5.6, "fuerte": 3.0, "costa": 1.0, "batalla": 0.9, "mar": 1.0, "meseta": -2.6}
const PENUMBRA := 0.0           # tamaño del sol, en grados: con más, el filtro de 8 muestras puntea las sombras finas
# hacia dónde mira, ancho visible en celdas, grados bajo la horizontal y giro. La guía fija juego (24, 50°) y cerca (8).
const VISTAS := {
	"juego": [Vector2(-0.4, -1.4), 24.0, 50.0],
	"pueblo": [Vector2(-6.3, 1.9), 8.5, 40.0],
	"fuerte": [Vector2(5.4, -1.2), 8.0, 40.0],
	"costa": [Vector2(8.6, 4.2), 9.5, 38.0],
	"batalla": [Vector2(-1.2, -4.0), 7.5, 32.0, -42.0],
	"general": [Vector2(0.5, -0.5), 50.0, 52.0],
	"mar": [Vector2(16.0, 4.0), 24.0, 50.0],
	"meseta": [Vector2(-11.5, 9.5), 24.0, 50.0, 180.0],      # desde atrás: la cara del acantilado no se ve
}

@export var luces: Dictionary[String, Environment]
@export_range(0, 7) var reino := 2      # el azul de la guía; 0 es independiente

@onready var terreno: Terreno = $Terreno
@onready var camara: Camara3DPartida = $Camara
@onready var sol: DirectionalLight3D = $Sol


func _ready() -> void:
	camara.mapa = terreno
	camara.sol = sol
	var luz := OS.get_environment("SK_LUZ")
	poner_luz(luz if luces.has(luz) else "dorada")
	var vista := OS.get_environment("SK_VISTA")
	poner_vista(vista if VISTAS.has(vista) else "juego")
	if OS.has_environment("SK_CAMARA"):
		var c := OS.get_environment("SK_CAMARA").split_floats(",")
		mirar(Vector2(c[0], c[1]), c[2], c[3], c[4] if c.size() > 4 else 0.0)
	if OS.has_environment("SK_REINO"):
		reino = clampi(int(OS.get_environment("SK_REINO")), 0, 7)
	_lugares()
	for parte in OS.get_environment("SK_SIN").split(",", false):
		apagar(parte)
	if OS.has_environment("SK_TOMAS"):
		_tomas(OS.get_environment("SK_TOMAS"))


func poner_vista(nombre: String) -> void:
	var v: Array = VISTAS[nombre]
	mirar(v[0], v[1], v[2], v[3] if v.size() > 3 else 0.0)


## Pone la cámara mirando un punto, con tantas celdas a lo ancho y tantos grados bajo la horizontal.
func mirar(punto: Vector2, ancho: float, grados: float, giro := 0.0) -> void:
	camara.mirar(punto.x, punto.y, ancho, grados, giro)
	# de cerca, la sombra se ablanda con la distancia a lo que la hace; a la cámara de juego esa penumbra
	# mide un par de píxeles, no se nota y cuesta 1 ms
	sol.light_angular_distance = PENUMBRA * smoothstep(13.0, 11.0, camara.lejos)


func poner_luz(nombre: String) -> void:
	Luz3D.poner(nombre, luces, $Ambiente, sol)


func poner_reino(cual: int) -> void:
	reino = clampi(cual, 0, 7)
	for n in get_children():
		if n is Reino:
			n.reino = reino
	$Vida.reino = reino


## Apaga o prende una parte para medir cuánto cuesta. Las que empiezan con "+" son al revés: se agregan.
func apagar(parte: String, no := false) -> void:
	var e: Environment = $Ambiente.environment
	match parte:
		"penumbra": sol.light_angular_distance = 0.0 if no else PENUMBRA
		"franja": sol.directional_shadow_blend_splits = no
		"sombra": sol.shadow_enabled = no
		"+sombra4096": RenderingServer.directional_shadow_atlas_set_size(2048 if no else 4096, true)
		"ssao_media": RenderingServer.environment_set_ssao_quality(RenderingServer.ENV_SSAO_QUALITY_MEDIUM if no else RenderingServer.ENV_SSAO_QUALITY_VERY_LOW, true, 0.5, 2 if no else 1, 50.0, 300.0)
		"ssao": e.ssao_enabled = no
		"ajuste": e.adjustment_enabled = no
		"niebla": e.fog_enabled = no
		"msaa": get_viewport().msaa_3d = Viewport.MSAA_2X if no else Viewport.MSAA_DISABLED
		"+msaa4": get_viewport().msaa_3d = Viewport.MSAA_2X if no else Viewport.MSAA_4X
		"+smaa": get_viewport().screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED if no else Viewport.SCREEN_SPACE_AA_SMAA
		"+fxaa": get_viewport().screen_space_aa = Viewport.SCREEN_SPACE_AA_DISABLED if no else Viewport.SCREEN_SPACE_AA_FXAA
		"escala": get_viewport().scaling_3d_scale = 1.0 if no else 0.8
		"+sdfgi": e.sdfgi_enabled = not no
		"+ssil": e.ssil_enabled = not no
		_:
			for n in get_tree().get_nodes_in_group(parte):
				n.visible = no


# ---------- lugares donde van el pueblo, el fuerte y los soldados

func _lugares() -> void:
	var p: Array = terreno.datos.pueblo
	var f: Array = terreno.datos.fuerte
	_poner("pueblo", Vector3(p[0], 0, p[1]), Vector3(p[2], 1.3, p[2]), 0.0)
	_poner("fuerte", Vector3(f[0], 0, f[1]), Vector3(f[2], 1.8, f[2]), 0.0)
	poner_reino(reino)
	if not ResourceLoader.exists(CARPETA_NORMANDOS + "soldado.glb"):   # si está, los pone vida.gd
		for i in 8:
			_poner("soldado", Vector3(2.2 + (i % 4) * 0.52, 0, 3.1 + (i / 4) * 0.55), Vector3(0.36, 1.0, 0.36), -12.0)


## Pone la escena NOMBRE_normando.tscn o, si no hay, arte/normandos/NOMBRE.glb. Si todavía no existe ninguna,
## una caja rotulada (y lo dice en el registro).
func _poner(nombre: String, donde: Vector3, tamano: Vector3, giro: float) -> Node3D:
	donde.y = terreno.altura(donde.x, donde.z)
	var nodo: Node3D
	for ruta in ["res://escenas/%s_normando.tscn" % nombre, CARPETA_NORMANDOS + nombre + ".glb"]:
		if ResourceLoader.exists(ruta):
			nodo = (load(ruta) as PackedScene).instantiate()
			break
	if nodo == null:
		print("PROVISORIO falta ", nombre, " en ", CARPETA_NORMANDOS, ": va una caja")
		nodo = _caja(nombre, tamano)
	nodo.position = donde
	nodo.rotation_degrees.y = giro
	nodo.add_to_group("construcciones")
	add_child(nodo)
	return nodo


func _caja(texto: String, tamano: Vector3) -> Node3D:
	var m := MeshInstance3D.new()
	var b := BoxMesh.new()
	b.size = tamano
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.72, 0.68, 0.62)
	mat.roughness = 0.9
	b.material = mat
	m.mesh = b
	var raiz := Node3D.new()
	raiz.add_child(m)
	m.position.y = tamano.y / 2.0
	if tamano.x > 1.0:
		var l := Label3D.new()
		l.text = texto.to_upper() + "\n(provisorio)"
		l.font_size = 64
		l.pixel_size = 0.006
		l.modulate = Color(0.15, 0.12, 0.1)
		l.outline_size = 0
		l.position = Vector3(0, tamano.y * 0.5, tamano.z / 2.0 + 0.01)
		raiz.add_child(l)
	return raiz


# ---------- tomas fijas y mediciones

func _tomas(carpeta: String) -> void:
	DirAccess.make_dir_recursive_absolute(carpeta)
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	var pedidas := OS.get_environment("SK_VISTA").split(",", false)
	var medidas := {}
	var vistas := VISTAS.duplicate()
	if OS.has_environment("SK_CAMARAS"):
		vistas.clear()
		for texto in OS.get_environment("SK_CAMARAS").split(";", false):
			var n := texto.split("=")
			var c := n[1].split_floats(",")
			vistas[n[0]] = [Vector2(c[0], c[1]), c[2], c[3], c[4] if c.size() > 4 else 0.0]
	for luz in luces:
		if OS.has_environment("SK_LUZ") and OS.get_environment("SK_LUZ") != luz:
			continue
		poner_luz(luz)
		for parte in OS.get_environment("SK_SIN").split(",", false):
			apagar(parte)
		for vista in vistas:
			if not pedidas.is_empty() and not pedidas.has(vista):
				continue
			var v: Array = vistas[vista]
			mirar(v[0], v[1], v[2], v[3] if v.size() > 3 else 0.0)
			$Vida.fijar(MOMENTOS.get(vista, 1.0))
			var m := await _medir(14, 40)
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("%s/%s-%s.png" % [carpeta, luz, vista])
			m["triangulos"] = RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
			m["dibujos"] = RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)
			medidas["%s-%s" % [luz, vista]] = m
			var partes := OS.get_environment("SK_COSTOS").split(",", false)
			if not partes.is_empty():
				m["costos"] = await _costos(partes)
	var f := FileAccess.open(carpeta + "/medidas.json", FileAccess.WRITE)
	f.store_string(JSON.stringify(medidas))
	f.close()
	print("TOMAS listas")


func _medir(espera: int, cuadros: int) -> Dictionary:
	var vp := get_viewport().get_viewport_rid()
	for i in espera:
		await get_tree().process_frame
	var ms: Array[float] = []
	for i in cuadros:
		await get_tree().process_frame
		ms.append(RenderingServer.viewport_get_measured_render_time_gpu(vp))
	ms.sort()
	return {"gpu_ms": ms[cuadros / 2], "bajo": ms[cuadros / 5], "p95": ms[int(cuadros * 0.95)]}


## Prende y apaga cada parte varias veces, alternando, para que el ruido de la PC afecte igual a las dos.
func _costos(partes: PackedStringArray) -> Dictionary:
	var r := {}
	for parte in partes:
		var d: Array[float] = []
		for i in 5:
			var con := await _medir(8, 14)
			apagar(parte)
			var sin := await _medir(8, 14)
			apagar(parte, true)
			d.append(con.bajo - sin.bajo)   # el quinto más bajo: lo que otros programas demoran sólo suma
		d.sort()
		r[parte] = d[2]
	return r
