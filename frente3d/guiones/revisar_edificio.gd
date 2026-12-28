# Un edificio solo, sobre el terreno y con las luces de la partida, para mirarlo mientras se hace. Anda con su escena o con un .glb suelto.
#
#   ./sk godot revisar_edificio --nombre mina -- --cual=mina --ancho=8 --reino=3 --luz=dorada
#   ./sk godot revisar_edificio --nombre mina -- --cual=/ruta/mina.glb          un .glb de cualquier carpeta: toma también mina_lejos, mina_obra y
#                                                                               mina_obra_lejos si están al lado, y los materiales por su nombre
#   ./sk godot revisar_edificio --nombre mina --tamano 1920x1500 -- --cual=mina --hoja       al lado del original, a la misma escala: arriba la tira de
#                                                                               arte/edificios/original.py, en el medio lo mismo en 3D, abajo otros reinos y el daño
#
#   --cual=mina|fabrica|mercado|torre|guerra|posada|puerto|fuerte|ejemplo, un número de FIRM_*, un .glb, o res://una/escena.tscn
#   --avance=0.4   en obra, de 0 a 1; si no, terminado         --vida=0.3   cuánta le queda, de 0 a 1         --activo   produciendo
#   --termina=destruido|vendido|cancelado   se va, a los 0,2 s o a los que diga --a_los=N: con --fijo 60 y --cuadros se elige qué momento sale en la captura
#   --reino=0..7   --luz=mediodia|dorada             --modelo=13..16   hacia dónde mira el puerto; de una sede, la raza: --cual=sede --modelo=4
#   --etnia=2..10  la variante de esa gente, edificioTIPO_etniaRAZA.tscn
#   --ancho=24     casilleros a lo ancho de la pantalla: 24 es la cámara de juego, 8 lo más cerca          --giro=30   --inclinacion=50
#   --en=1,1.3     a qué lugar mira, en casilleros al este y al sur del centro    --variante=0   cuál de las de variantes3d.gd: en la 0 del mercado está el camello
#   --lejos        siempre el modelo de lejos        --cerca   siempre el de cerca    --arena   el piso del mercado
# GPL-3.0-or-later. Parte de 7k-moderno.
extends Node3D

const TIPOS := {"sede": 1, "fabrica": 2, "posada": 3, "mercado": 4, "fuerte": 5, "mina": 6, "torre": 7, "guerra": 8, "puerto": 9}
const HUELLAS := {1: Vector2i(4, 4), 7: Vector2i(2, 3)}      # los demás, 3 x 3
const CON_MODELO := [1, 10]        # cada uno con su escena, edificioTIPO_MODELO.tscn
const LADOS := {13: "s", 14: "e", 15: "o", 16: "n"}
const EJEMPLO := "res://escenas/ejemplo_edificio/edificio.tscn"
const MARGEN := 1.5              # lo que la tira del original deja alrededor de la huella, en casilleros
const DE_JUEGO := 18.0           # distancia de la cámara al suelo en la partida
const SEPARACION := 12.0

@export var luces: Dictionary[String, Environment]

var a := {}
var escena: PackedScene
var con_obra := false
var con_arena := false
var huella := Vector2i(3, 3)
var mapa: Mapa3D
var puestos: Array[Edificio3D] = []
var _hace := 0.0

@onready var camara: Camara3DPartida = $Camara


func _ready() -> void:
	for t in OS.get_cmdline_user_args():
		if t.begins_with("--"):
			a[t.trim_prefix("--").get_slice("=", 0)] = t.get_slice("=", 1) if t.contains("=") else ""
	var cual: String = a.get("cual", "fuerte")
	var tipo := int(cual) if cual.is_valid_int() else TIPOS.get(cual.get_file().get_basename(), 0) as int
	huella = HUELLAS.get(tipo, huella)
	escena = _buscar(cual, tipo)
	if escena == null:
		push_error("no hay escena ni .glb para «", cual, "». Con escena están: ", ", ".join(ResourceLoader.list_directory(Entidades3D.EDIFICIOS)))
		get_tree().quit(1)
		return
	var uno: Edificio3D = escena.instantiate()
	con_obra = uno.tiene_obra()
	con_arena = a.has("arena") or uno.piso
	uno.free()
	Luz3D.poner(a.get("luz", "mediodia"), luces, $Ambiente, $Sol)
	camara.sol = $Sol
	camara.con_mouse = false
	mapa = Mapa3D.new()
	add_child(mapa)
	camara.mapa = mapa
	if a.has("hoja"):
		_hoja(cual if not cual.is_valid_int() else TIPOS.find_key(tipo))
	else:
		_suelo([Vector2.ZERO])
		_poner(Vector2.ZERO, {"avance": float(a.get("avance", "1")), "vida": float(a.get("vida", "1")), "activo": a.has("activo"), "reino": int(a.get("reino", "1"))})
		var en: PackedStringArray = a.get("en", "0,0").split(",")
		camara.mirar(float(en[0]), float(en[1]), float(a.get("ancho", "24")), float(a.get("inclinacion", "0")), float(a.get("giro", "0")))
	while not mapa.vegetacion.listo(camara.centro()):
		pass


func _process(delta: float) -> void:
	for n in puestos:
		n.girar(delta)
		if n.motivo:
			n.hundir(delta)
	if a.has("termina"):
		_hace += delta
		if _hace >= float(a.get("a_los", "0.2")) and puestos and puestos[0].motivo == "":
			puestos[0].se_fue.connect(func() -> void: print("termino, a los %.2f s" % (_hace - float(a.get("a_los", "0.2")))))
			puestos[0].despedir(a.termina)


# ---------- de dónde sale

func _buscar(cual: String, tipo: int) -> PackedScene:
	if cual == "ejemplo":
		return load(EJEMPLO)
	if cual.ends_with(".tscn"):
		return load(cual)
	if cual.ends_with(".glb"):
		return _de_glb(cual)
	var suya := "%s/edificio%d%s.tscn" % [Entidades3D.EDIFICIOS, tipo, "_etnia" + a.etnia if a.has("etnia") else "_" + a.get("modelo", "1") if tipo in CON_MODELO else ""]
	if ResourceLoader.exists(suya):
		return load(suya)
	return _de_glb("res://arte/edificios/%s.glb" % cual)


# Lo mismo que la escena, armado con los .glb que haya
func _de_glb(ruta: String) -> PackedScene:
	var base := ruta.trim_suffix(".glb").trim_suffix("_obra_lejos").trim_suffix("_obra").trim_suffix("_lejos")
	if not FileAccess.file_exists(base + ".glb"):
		return null
	var n := Edificio3D.new()
	for parte: Array in [["", "Modelo"], ["_obra", "Obra"]]:
		if FileAccess.file_exists(base + parte[0] + ".glb"):
			var m := _leer(base + parte[0] + ".glb")
			m.name = parte[1]
			n.add_child(m)
		else:
			print("falta ", base, parte[0], ".glb")
	for parte: Array in [["_lejos", "modelo_lejos"], ["_obra_lejos", "obra_lejos"]]:
		if FileAccess.file_exists(base + parte[0] + ".glb"):
			n.set(parte[1], _empaquetar(_leer(base + parte[0] + ".glb")))
		else:
			print("falta ", base, parte[0], ".glb")
	return _empaquetar(n)


func _leer(ruta: String) -> Node3D:
	var g := GLTFDocument.new()
	var e := GLTFState.new()
	const CON_TANGENTES := 8        # EditorSceneFormatImporter.IMPORT_GENERATE_TANGENT_ARRAYS
	if g.append_from_file(ruta, e, CON_TANGENTES) != OK:
		push_error("no pude leer ", ruta)
		return Node3D.new()
	var n: Node3D = g.generate_scene(e)
	MaterialesPorNombre.poner(n)
	return n


static func _empaquetar(n: Node) -> PackedScene:
	for h: Node in n.find_children("*", "", true, false):
		h.owner = n
	var e := PackedScene.new()
	e.pack(n)
	n.free()
	return e


# ---------- dónde se pone

# Un llano de pasto con la tierra pisada que el terreno pone solo debajo de cada edificio
func _suelo(donde: Array) -> void:
	var suelo := PackedByteArray()
	suelo.resize(Mapa3D.LADO * Mapa3D.LADO)
	suelo.fill(3 | 3 << 3)
	var cosas := PackedByteArray()
	cosas.resize(suelo.size())
	var alturas := PackedByteArray()
	alturas.resize((Mapa3D.LADO + 1) * (Mapa3D.LADO + 1))
	alturas.fill(100)
	var huellas := PackedInt32Array()
	for d: Vector2 in donde:
		var x := roundi(d.x + Mapa3D.MITAD - huella.x / 2.0)
		var z := roundi(d.y + Mapa3D.MITAD - huella.y / 2.0)
		huellas.append_array([x, z, x + huella.x - 1, z + huella.y - 1, Entidades3D.CON_ARENA if con_arena else 0])
	mapa._subir(mapa.relieve.actualizar(suelo, cosas, alturas, huellas, PackedFloat32Array()))


func _lugar(d: Vector2) -> Vector3:
	var c := Vector2(roundf(d.x + Mapa3D.MITAD - huella.x / 2.0), roundf(d.y + Mapa3D.MITAD - huella.y / 2.0)) + huella / 2.0 - Vector2.ONE * Mapa3D.MITAD
	return Vector3(c.x, mapa.altura(c.x, c.y), c.y)


func _que_toque(n: Edificio3D, cual: int) -> void:
	await get_tree().process_frame      # la que le tocaba por el casillero ya está
	for v: Variantes3D in n.find_children("*", "Variantes3D", false, false):
		v.cual = cual
		for m in ["Modelo", "Lejos"]:
			if n.has_node(m):
				v._acomodar(n.get_node(m))


func _poner(d: Vector2, como: Dictionary) -> void:
	var n: Edificio3D = escena.instantiate()
	var avance: float = como.get("avance", 1.0)
	if avance < 1.0 and not con_obra:
		print("todavía no tiene cómo mostrarse en obra")
		avance = 1.0
	n.etapa = 0 if avance >= 1.0 else 1
	n.reino = como.reino
	n.huella = huella
	n.modelo = int(a.get("modelo", "0"))
	if a.has("lejos") or a.has("cerca"):
		n.distancia_lejos = 0.01 if a.has("lejos") else 1000.0
	n.position = _lugar(d)
	if a.has("variante"):
		_que_toque.call_deferred(n, int(a.variante))
	add_child(n)
	if avance < 1.0:
		n.mostrar_obra(avance, true)
		var b := BanderasDeObra.new(huella, como.reino)
		b.position = n.position
		add_child(b)
	else:
		n.mostrar_vida(como.get("vida", 1.0))
	n.activo = como.get("activo", false)
	puestos.append(n)


# ---------- al lado del original

func _hoja(nombre: String) -> void:
	if nombre == "puerto":
		nombre += "_" + LADOS[int(a.get("modelo", "13"))]
	if nombre == "sede":
		nombre += "_" + ["normanda", "maya", "griega", "vikinga", "persa", "china", "japonesa", "egipcia", "india", "zulu"][int(a.get("modelo", "1")) - 1]
	var archivo := ProjectSettings.globalize_path("res://") + "../docs/propuestas/edificios/original-%s.png" % nombre
	if not FileAccess.file_exists(archivo):
		OS.execute("python3", [ProjectSettings.globalize_path("res://") + "../arte/edificios/original.py"])
	var tira := Image.load_from_file(archivo) if FileAccess.file_exists(archivo) else null
	var reino := int(a.get("reino", "1"))
	var filas := [
		[["obra, 17 %", {"avance": 0.17, "reino": reino}], ["obra, 50 %", {"avance": 0.5, "reino": reino}], ["obra, 85 %", {"avance": 0.85, "reino": reino}], ["terminado", {"reino": reino}]],
		[["trabajando, otro reino", {"activo": true, "reino": reino % 7 + 1}], ["otro reino, de cerca", {"reino": (reino + 3) % 7 + 1}], ["dañado: 50 % de vida", {"vida": 0.5, "reino": reino}], ["muy dañado: 20 %", {"vida": 0.2, "reino": reino}]]]
	# todo a la misma escala: cada cuadro muestra la huella y el mismo margen que la tira
	const RENGLON := 22.0
	var t := get_viewport().get_visible_rect().size
	var cuadro := Vector2(huella.x + MARGEN, huella.y + MARGEN + 0.6)
	var alto_tira := (huella.y + MARGEN) if tira else 0.0
	var px := minf(t.x / (4.0 * cuadro.x), (t.y - 3.0 * RENGLON) / (alto_tira + 2.0 * cuadro.y))
	var fondo := CanvasLayer.new()
	add_child(fondo)
	var negro := ColorRect.new()
	negro.color = Color(0.12, 0.11, 0.10)
	negro.size = t
	fondo.add_child(negro)
	var y := 0.0
	if tira:
		var r := TextureRect.new()
		r.texture = ImageTexture.create_from_image(tira)
		r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		r.size = Vector2(4.0 * cuadro.x * px, 4.0 * cuadro.x * px * tira.get_height() / tira.get_width())
		fondo.add_child(r)
		y = r.size.y
	else:
		print("no hay tira del original para ", nombre)
	var donde := []
	for k in 8:
		donde.append(Vector2((k % 4 - 1.5) * SEPARACION, (k / 4 - 0.5) * SEPARACION))
	_suelo(donde)
	camara.mirar(0, 0, 40)
	while not mapa.vegetacion.listo(Vector3.ZERO):
		pass
	for k in 8:
		var que: Array = filas[k / 4][k % 4]
		var lugar := _lugar(donde[k])
		if que[1].has("avance") and not con_obra:
			que[0] += ": falta"
		else:
			_poner(donde[k], que[1])
		_cuadricula(lugar)
		var v := SubViewport.new()
		v.size = (cuadro * px).floor()
		v.world_3d = get_world_3d()
		v.msaa_3d = Viewport.MSAA_4X
		v.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		add_child(v)
		var c := Camera3D.new()
		var lejos := 8.0 if "de cerca" in que[0] else DE_JUEGO
		c.fov = rad_to_deg(2.0 * atan(cuadro.y / 2.0 / lejos))
		var incl := deg_to_rad(float(a.get("inclinacion", "50")))
		var mira := lugar + Vector3(0, 0.35, 0)
		v.add_child(c)
		c.position = mira + Vector3(0, sin(incl), cos(incl)).rotated(Vector3.UP, deg_to_rad(float(a.get("giro", "0")))) * lejos
		c.look_at(mira)
		c.current = true
		var r := TextureRect.new()
		r.texture = v.get_texture()
		r.position = Vector2(k % 4 * cuadro.x * px, y + RENGLON + k / 4 * (cuadro.y * px + RENGLON))
		fondo.add_child(r)
		var l := Label.new()
		l.text = que[0]
		l.add_theme_font_size_override("font_size", 14)
		l.position = r.position - Vector2(-6, RENGLON)
		fondo.add_child(l)


# Los casilleros, como en la tira
func _cuadricula(c: Vector3) -> void:
	var m := ImmediateMesh.new()
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = Color(1, 1, 1, 0.45)
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.surface_begin(Mesh.PRIMITIVE_LINES, mat)
	var h := Vector2(huella) / 2.0
	for k in huella.x + 1:
		m.surface_add_vertex(Vector3(k - h.x, 0.02, -h.y))
		m.surface_add_vertex(Vector3(k - h.x, 0.02, h.y))
	for k in huella.y + 1:
		m.surface_add_vertex(Vector3(-h.x, 0.02, k - h.y))
		m.surface_add_vertex(Vector3(h.x, 0.02, k - h.y))
	m.surface_end()
	var n := MeshInstance3D.new()
	n.mesh = m
	n.position = c
	add_child(n)
