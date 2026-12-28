# Escena para mirar las caras (arte/personas) con la luz de la partida. Lee .sk/caras/ETNIA.glb, que deja arte/personas/mirar.py.
#   ./sk godot revision_caras --nombre x --tamano 1500x1000 -- y cualquiera de estos:
#   --etnias=normanda,china     cuáles; una columna por persona, seguidas. --cuales=0,2 sólo esas de cada una
#   --vistas=cara,cerca,frente,tres,perfil,atras,arriba,juego,lejos    una fila por vista. "juego" y "lejos": al tamaño de la partida (200 y 60 puntos la persona), ampliado
#   --rotulos=0                 sin nombres, para la prueba a ciegas. --orden=5,2,0 el orden en que se ponen
#   --sin_pelo=1                las caras solas: ¿se distinguen por los rasgos?
#   --de_lado=1                 una fila por persona y una columna por vista
#   --columnas=10               cuántas por renglón
#   --luz=dorada                las dos luces de la partida (luz3d.gd). Sin esto, la del mediodía con el sol más de frente, que muestra mejor la cara
#   En "juego" y "lejos" va el pelo liviano, el que lleva la partida a esa distancia. --pelo=juego lo pone en todas las vistas
#   antes_ETNIA.glb, si alguien lo guardó, se mira igual: --etnias=antes_normanda,normanda
# 7k-moderno. GPL-3.0-or-later.
extends Node3D

@export var pasto: Texture2D
@export var luces: Dictionary[String, Environment]
const LEJOS := 3.0
const PIEL := preload("res://escenas/revision_caras_piel.gdshader")
const PELO := preload("res://escenas/revision_caras_pelo.gdshader")
# giro, inclinación, cuánto se ve de alto (metros)
const VISTAS := {"frente": [0.0, 4.0, 0.40], "tres": [38.0, 8.0, 0.40], "perfil": [90.0, 3.0, 0.40], "atras": [150.0, 15.0, 0.42], "arriba": [22.0, 45.0, 0.42],
		"cerca": [20.0, 6.0, 0.26], "cara": [0.0, 2.0, 0.22], "juego": [20.0, 50.0, 0.44], "lejos": [20.0, 50.0, 0.44]}

var o := {"etnias": "normanda", "vistas": "frente,tres,arriba", "rotulos": "1", "columnas": "99", "orden": "", "cuales": "", "aspero": "0.58", "luz": "", "pelo": ""}
var _hechas := {}
var _livianos := {}


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--") and a.contains("="):
			o[a.get_slice("=", 0).trim_prefix("--")] = a.get_slice("=", 1)
	var gente: Array[Node3D] = []
	for e in o.etnias.split(","):
		var d := GLTFDocument.new()
		var s := GLTFState.new()
		if d.append_from_file(ProjectSettings.globalize_path("res://").path_join("../.sk/caras/%s.glb" % e), s) != OK:
			push_error("falta .sk/caras/%s.glb" % e)
			continue
		var raiz := d.generate_scene(s)
		var hijos := raiz.get_children()
		if raiz.get_child_count() and raiz.get_child(0) is MeshInstance3D:
			hijos = [raiz]
		for i in hijos.size():
			if o.cuales == "" or str(i) in o.cuales.split(","):
				if hijos[i].get_parent():
					hijos[i].owner = null
					hijos[i].get_parent().remove_child(hijos[i])
				hijos[i].set_meta("etnia", e)
				gente.append(hijos[i])
	if o.orden != "":
		var otra: Array[Node3D] = []
		for i in o.orden.split(","):
			otra.append(gente[int(i)])
		gente = otra
	if o.luz != "":
		Luz3D.poner(o.luz, luces, $Ambiente, $Sol)
	for i in gente.size():
		add_child(gente[i])
		gente[i].position = Vector3(i * LEJOS, 0, 0)
		_materiales(gente[i])
		var liviano: Node3D = gente[i].duplicate()          # el mismo, con el pelo de la partida, más allá
		add_child(liviano)
		liviano.position = Vector3(i * LEJOS, 0, 20)
		var hay := false
		for m: MeshInstance3D in liviano.find_children("liviano*", "MeshInstance3D", true, false):
			hay = true
		for m: MeshInstance3D in liviano.find_children("*", "MeshInstance3D", true, false):
			if hay and (m.name.begins_with("pelo") or m.name.begins_with("adorno")):
				m.visible = false
		for m: MeshInstance3D in gente[i].find_children("liviano*", "MeshInstance3D", true, false):
			m.visible = false
		_livianos[gente[i]] = liviano
	_piso(gente.size())
	var vistas: PackedStringArray = o.vistas.split(",")
	var por := mini(int(o.columnas), gente.size())
	var renglones := ceili(gente.size() / float(por))
	var todo := get_viewport().get_visible_rect().size
	var celda := Vector2(floorf(todo.x / por), floorf(todo.y / (renglones * vistas.size())))
	if o.has("de_lado"):
		celda = Vector2(floorf(todo.x / vistas.size()), floorf(todo.y / gente.size()))
		for i in gente.size():
			for v in vistas.size():
				_celda(gente[i], vistas[v], Vector2(v * celda.x, i * celda.y), celda, _nombre(gente[i]) if v == 0 and o.rotulos == "1" else "")
		vistas = []
	for i in gente.size():
		for v in vistas.size():
			var pos := Vector2((i % por) * celda.x, (i / por * vistas.size() + v) * celda.y)
			_celda(gente[i], vistas[v], pos, celda, _nombre(gente[i]) if v == 0 and o.rotulos == "1" else str(i + 1) if v == 0 else "")
	var plano := Camera3D.new()          # la cámara de la ventana no tiene nada que mostrar
	plano.position = Vector3(0, 500, 0)
	add_child(plano)


func _celda(quien: Node3D, vista: String, pos: Vector2, celda: Vector2, rotulo: String) -> void:
	var v: Array = VISTAS[vista]
	var chica := {"juego": 200.0, "lejos": 60.0}.has(vista)
	if chica or o.pelo == "juego":
		quien = _livianos[quien]
	var alto_celda := celda.y
	if chica:                             # la persona mide 1,75 m: tantos puntos por metro
		alto_celda = roundf(v[2] / 1.75 * {"juego": 200.0, "lejos": 60.0}[vista])
	var sv := SubViewport.new()
	sv.size = Vector2i(int(alto_celda * celda.x / celda.y), int(alto_celda))
	sv.msaa_3d = Viewport.MSAA_4X
	sv.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(sv)
	var c := Camera3D.new()
	c.fov = 14.0
	sv.add_child(c)
	var dist: float = v[2] * 0.5 / tan(deg_to_rad(7.0))
	var b := Basis(Vector3.UP, deg_to_rad(v[0])) * Basis(Vector3.RIGHT, deg_to_rad(-v[1]))
	var mira := quien.position + Vector3(0, -0.035, -0.04)
	c.look_at_from_position(mira + b * Vector3(0, 0, dist), mira)
	c.current = true
	var t := TextureRect.new()
	t.texture = sv.get_texture()
	t.position = pos
	t.size = celda - Vector2(2, 2)
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST if chica else CanvasItem.TEXTURE_FILTER_LINEAR
	add_child(t)
	if rotulo != "":
		var l := Label.new()
		l.text = rotulo
		l.position = pos + Vector2(6, 2)
		l.add_theme_font_size_override("font_size", 15)
		l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.7))
		l.add_theme_constant_override("outline_size", 5)
		add_child(l)


# Con la luz que tienen en la partida: el pelo, recortado por el alfa y de los dos lados
func _materiales(n: Node) -> void:
	for m: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		if o.has("sin_pelo") and (m.name.begins_with("pelo") or m.name.begins_with("adorno") or m.name.begins_with("liviano")):
			m.visible = false
		for i in m.mesh.get_surface_count():
			var x := m.mesh.surface_get_material(i) as StandardMaterial3D
			if x == null or not (x.resource_name.begins_with("pelo") or x.resource_name.begins_with("piel")):
				if x:
					x.albedo_texture = _con_niveles(x.albedo_texture, false)
				continue
			var y := ShaderMaterial.new()
			y.shader = PELO if x.resource_name.begins_with("pelo") else PIEL
			y.set_shader_parameter("tex_color", _con_niveles(x.albedo_texture, false))
			y.set_shader_parameter("tex_normal", _con_niveles(x.normal_texture, true))
			if x.roughness_texture:
				y.set_shader_parameter("tex_rugosa", _con_niveles(x.roughness_texture, false))
				y.set_shader_parameter("aspero", 1.0)
			else:
				y.set_shader_parameter("aspero", float(o.aspero))
			m.set_surface_override_material(i, y)


# Lo que se abre sin importar no trae los tamaños chicos, y de lejos titila
func _con_niveles(t: Texture2D, normal: bool) -> Texture2D:
	if t == null:
		return null
	if not _hechas.has(t):
		var im := t.get_image()
		im.generate_mipmaps(normal)
		_hechas[t] = ImageTexture.create_from_image(im)
	return _hechas[t]


func _piso(cuantos: int) -> void:
	var m := MeshInstance3D.new()
	var p := PlaneMesh.new()
	p.size = Vector2(cuantos * LEJOS + 60, 80)
	m.mesh = p
	m.position = Vector3((cuantos - 1) * LEJOS * 0.5, -1.6, 10)
	var mat := StandardMaterial3D.new()
	mat.albedo_texture = pasto
	mat.uv1_scale = Vector3(30, 40, 1)
	mat.roughness = 1.0
	m.material_override = mat
	add_child(m)


func _nombre(n: Node) -> String:
	return ("antes: " if String(n.get_meta("etnia", "")).begins_with("antes") else "") + String(n.name).trim_suffix("_001").replace("_", " ")
