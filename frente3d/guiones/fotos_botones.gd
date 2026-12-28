# Hace las fotos de los botones: los edificios de «Construir», las armas y los barcos, desde sus modelos y con el encuadre y la vista que tenía cada una en 1997.
# Se rehacen con «arte/laminas/construir.sh botones», y hay que hacerlo cuando cambia un edificio, un arma o un barco.
#
#   ./sk godot fotos_botones --nombre x -- --carpeta=/ruta --cuales=edificio5,canon --reinos=1,2
#
# Un edificio lleva el color del reino, como en el 2D: sale una foto por color y por escena. Las escenas son las de escenas/edificios, así que **la variante de una
# etnia tiene su foto con sólo existir** (edificio6_etnia3.tscn -> edificio6_etnia3_r1.png). El arma y el barco van siempre de azul, como sus íconos.
# Cada uno está solo, sin mapa y sin fondo; lo que se ve abajo es su sombra. GPL-3.0-or-later. Parte de 7k-moderno.
extends Node3D

const EDIFICIO := Vector2i(384, 336)      # 64 x 56 en el 2D: seis puntos por cada uno. En 4K el botón la muestra de 150 de ancho
const ICONO := Vector2i(736, 608)         # la medida de arte/interfaz/retratos/marco.py
const MAS := 3                            # se dibuja así de grande y se achica: los bordes salen limpios
const AZUL := 2
const CAMPO := 14.0
# Desde dónde se lo mira en su dibujo de 1997: giro (con más, se le ve más el lado este), inclina (90, desde arriba) y qué parte del cuadro ocupa, a lo ancho y a lo alto. El mercado, más bajo que en 1997 (56): se le ve la cabeza al camello
const DE_EDIFICIO := {1: [28.0, 38.0], 2: [-6.0, 38.0], 3: [32.0, 40.0], 4: [18.0, 42.0], 5: [30.0, 40.0], 6: [-24.0, 36.0], 7: [20.0, 34.0], 8: [24.0, 38.0], 9: [4.0, 62.0]}
# rumbo (0 mira a la cámara, 90 a la derecha), inclina, qué parte del cuadro ocupa y dónde va su medio: los que en 1997 se salían del cuadro, se salen
const DE_ICONO := {"catapulta": [58.0, 24.0, Vector2(0.98, 0.94), Vector2(0.5, 0.53)], "balista": [58.0, 20.0, Vector2(0.94, 0.90), Vector2(0.5, 0.5)],
		"canon": [72.0, 14.0, Vector2(1.06, 0.92), Vector2(0.45, 0.52)], "puercoespin": [45.0, 14.0, Vector2(1.0, 0.90), Vector2(0.5, 0.5)],
		"lanzallamas": [62.0, 22.0, Vector2(0.98, 0.94), Vector2(0.5, 0.5)], "unicornio": [-62.0, 10.0, Vector2(1.26, 1.26), Vector2(0.67, 0.55)],
		"mercante": [52.0, 24.0, Vector2(0.9, 0.86), Vector2(0.5, 0.5)], "transporte": [48.0, 22.0, Vector2(0.9, 0.88), Vector2(0.5, 0.5)],
		"carabela": [62.0, 16.0, Vector2(0.9, 0.88), Vector2(0.5, 0.5)], "galeon": [50.0, 16.0, Vector2(0.9, 0.90), Vector2(0.5, 0.5)]}

var o := {"carpeta": "user://", "cuales": "", "reinos": "1,2,3,4,5,6,7", "hechas": ""}
var _vista := SubViewport.new()
var _camara := Camera3D.new()
var _piso := MeshInstance3D.new()
var _a_oscuras := Environment.new()
var _sol := DirectionalLight3D.new()
var _relleno := DirectionalLight3D.new()      # del otro lado y sin sombra: a 46 puntos, un costado negro no se entiende
var _tropa: Tropa
var _rumbo := 0.0


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--") and a.contains("="):
			o[a.get_slice("=", 0).trim_prefix("--")] = a.get_slice("=", 1)
	Nivel3D.poner(Nivel3D.MAXIMA)
	_armar()
	var pedidos: PackedStringArray = o.cuales.split(",", false)
	for archivo in ResourceLoader.list_directory(Entidades3D.EDIFICIOS):
		var clave := archivo.trim_suffix(".tscn")
		var tipo := int(clave.trim_prefix("edificio").get_slice("_", 0))
		if archivo.ends_with(".tscn") and DE_EDIFICIO.has(tipo) and (not pedidos or clave in pedidos):
			await _edificio(clave, tipo)
	for nombre: String in DE_ICONO:
		if not pedidos or nombre in pedidos:
			await _icono(nombre)
	print("FOTOS listas")
	get_tree().quit()


func _armar() -> void:
	_vista.own_world_3d = true
	_vista.transparent_bg = true
	_vista.msaa_3d = Viewport.MSAA_4X
	_vista.positional_shadow_atlas_size = 0
	_vista.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(_vista)
	var ambiente := WorldEnvironment.new()
	ambiente.environment = (load("res://arte/terreno/luz_mediodia.tres") as Environment).duplicate()
	ambiente.environment.fog_enabled = false
	ambiente.environment.ssao_enabled = true
	ambiente.environment.ssao_radius = 0.4
	ambiente.environment.ssao_intensity = 2.0
	_vista.add_child(ambiente)
	_sol.light_color = Color(1.0, 0.94, 0.84)
	_sol.light_energy = 3.4
	_sol.shadow_enabled = true
	_sol.shadow_bias = 0.03
	_sol.shadow_normal_bias = 1.0
	_sol.shadow_blur = 0.6
	_sol.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	RenderingServer.directional_shadow_atlas_set_size(8192, false)
	_vista.add_child(_sol)
	_relleno.light_color = Color(0.82, 0.90, 1.0)
	_relleno.light_energy = 0.9
	_relleno.light_specular = 0.2
	_vista.add_child(_relleno)
	_camara.fov = CAMPO
	_vista.add_child(_camara)
	_camara.make_current()
	# sólo para la foto de la sombra: ver _sacar_sombra()
	var plano := PlaneMesh.new()
	plano.size = Vector2(80, 80)
	var m := StandardMaterial3D.new()
	m.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
	_piso.mesh = plano
	_piso.material_override = m
	_piso.visible = false
	_piso.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_vista.add_child(_piso)
	_a_oscuras.background_mode = Environment.BG_COLOR
	_a_oscuras.background_color = Color.WHITE
	_a_oscuras.ambient_light_source = Environment.AMBIENT_SOURCE_DISABLED


func _process(_delta: float) -> void:
	if _tropa:
		_tropa.cuantos = 0
		_tropa.poner(0, Transform3D(Basis(Vector3.UP, deg_to_rad(_rumbo)), Vector3.ZERO), "quieto", 0.0, Reino.COLORES[AZUL], 0.3)
		_tropa.fijar("cerca")
		_tropa.subir()
		_tropa._cerca.visible = not _piso.visible      # en la foto de la sombra, sólo la que la hace


func _edificio(clave: String, tipo: int) -> void:
	var reinos: Array = Array(o.reinos.split(",")).filter(func(r: String) -> bool: return not _esta("%s_r%s" % [clave, r]))
	if not reinos and _esta(clave + "_sombra"):
		return
	var n: Edificio3D = (load("%s/%s.tscn" % [Entidades3D.EDIFICIOS, clave]) as PackedScene).instantiate()
	n.distancia_lejos = 10000.0      # siempre el de cerca
	n.reino = int(reinos[0]) if reinos else 1
	if tipo == 9:
		n.modelo = 14
	_vista.add_child(n)
	n.mostrar_vida(1.0)
	for sobra: Node in n.find_children("*", "GPUParticles3D", true, false):
		sobra.free()
	_vista.size = EDIFICIO * MAS
	var de: Array = DE_EDIFICIO[tipo]
	if n.piso:
		_arena(n)
	await _encuadrar(de[0], de[1], Vector2(0.88, 0.96), Vector2(0.55, 0.5))
	for r: String in reinos:
		n.reino = int(r)
		await _sacar("%s_r%s" % [clave, r])
	await _sacar_sombra(clave, n)
	n.queue_free()
	await get_tree().process_frame


func _icono(nombre: String) -> void:
	var flota: bool = Unidades.NOMBRES.find_key(nombre) in [14, 15, 16, 17]      # UNIT_*: los barcos
	if _esta(nombre + ("" if flota else "_sombra")):
		return
	_tropa = Tropa.new()
	_vista.add_child(_tropa)
	_tropa.preparar(Unidades.CARPETA + nombre + ".glb", 1)
	_tropa.en_terreno(false)
	_rumbo = DE_ICONO[nombre][0]
	_vista.size = ICONO * MAS
	await _encuadrar(0.0, DE_ICONO[nombre][1], DE_ICONO[nombre][2], DE_ICONO[nombre][3])
	await _sacar(nombre)
	if not flota:
		await _sacar_sombra(nombre, null)
	_tropa.queue_free()
	_tropa = null
	await get_tree().process_frame


# Lo mira de lejos, se fija qué lugar ocupa sin contar la sombra, y se acerca hasta que ocupe esa parte del cuadro, con su medio ahí
func _encuadrar(giro: float, inclina: float, ocupa: Vector2, medio: Vector2) -> void:
	_sol.rotation_degrees = Vector3(-46, giro + 58, 0)      # siempre del mismo lado de la foto: de la derecha y de adelante
	_relleno.rotation_degrees = Vector3(-28, giro - 48, 0)
	_camara.rotation_degrees = Vector3(-inclina, giro, 0)
	var mira := Vector3(0, 0.6, 0)
	var alto := 12.0
	for vuelta in 4:      # la última sólo corrige el medio: de cerca, la perspectiva lo corre un poco
		if vuelta == 3 and maxf(ocupa.x, ocupa.y) > 1.0:
			break
		var lejos := alto / 2.0 / tan(deg_to_rad(CAMPO / 2.0))
		_camara.position = mira + _camara.basis.z * lejos
		_camara.far = lejos + 60.0
		_sol.directional_shadow_max_distance = lejos + 12.0
		for k in 40 if vuelta == 0 else 4:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var img := _vista.get_texture().get_image()
		var hay := _ocupado(img)
		var t := Vector2(img.get_size())
		var parte := Vector2(hay.size) / t
		mira += _en_la_foto(Vector2(hay.get_center()) / t - (medio if vuelta == 3 else Vector2(0.5, 0.5)), alto)
		if vuelta < 2:
			alto *= maxf(parte.x, parte.y) / 0.85
		elif vuelta == 2:
			alto *= maxf(parte.x / ocupa.x, parte.y / ocupa.y)
			mira -= _en_la_foto(medio - Vector2(0.5, 0.5), alto)
	_camara.position = mira + _camara.basis.z * (alto / 2.0 / tan(deg_to_rad(CAMPO / 2.0)))


# Cuánto hay que correr la cámara para que pase al medio lo que está a esa parte del cuadro
func _en_la_foto(corre: Vector2, alto: float) -> Vector3:
	return (_camara.basis.x * corre.x * Vector2(_vista.size).aspect() - _camara.basis.y * corre.y) * alto


static func _ocupado(img: Image) -> Rect2i:
	var chica := img.duplicate() as Image
	chica.convert(Image.FORMAT_RGBA8)
	return chica.get_used_rect()


# La sombra en el suelo, en gris: blanco donde da el sol. Va aparte, y arte/laminas/botones.py la pone abajo: el visor sin fondo no la sabe dejar transparente
func _sacar_sombra(clave: String, n: Node3D) -> void:
	if n:
		for g: GeometryInstance3D in n.find_children("*", "GeometryInstance3D", true, false):
			if g.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF:
				g.visible = false
			else:
				g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	_piso.visible = true
	_relleno.visible = false
	_camara.environment = _a_oscuras
	await _sacar(clave + "_sombra")
	_camara.environment = null
	_relleno.visible = true
	_piso.visible = false


# El mercado está sobre arena, que en la partida la pone el terreno
func _arena(n: Node3D) -> void:
	var m := ShaderMaterial.new()
	var como := Shader.new()
	como.code = ARENA
	m.shader = como
	m.set_shader_parameter("color", load("res://arte/terreno/suelo_arido_color.webp"))
	var plano := PlaneMesh.new()
	plano.size = Vector2(4, 4)
	var a := MeshInstance3D.new()
	a.mesh = plano
	a.material_override = m
	a.position.y = 0.004
	a.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	n.add_child(a)


const ARENA := """shader_type spatial;
render_mode cull_back;
uniform sampler2DArray color : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
void fragment() {
	vec2 u = (UV - 0.5) * 4.0;
	float a = atan(u.y, u.x);
	float borde = 1.42 + 0.05 * sin(a * 3.0 + 1.0) + 0.035 * sin(a * 7.0) + 0.02 * sin(a * 17.0 + 2.0) + 0.012 * sin(a * 41.0);
	if (pow(pow(abs(u.x), 3.4) + pow(abs(u.y), 3.4), 1.0 / 3.4) > borde) discard;
	vec3 c = texture(color, vec3(u * 0.42, 2.0)).rgb;
	ALBEDO = mix(vec3(dot(c, vec3(0.3, 0.6, 0.1))), c, 0.75) * vec3(1.15, 1.12, 1.02);
	ROUGHNESS = 0.95;
}"""


func _sacar(archivo: String) -> void:
	for k in 6:
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var img := _vista.get_texture().get_image()
	DirAccess.make_dir_recursive_absolute(o.carpeta)
	img.save_png((o.carpeta as String).path_join(archivo + ".png"))
	print("FOTO ", archivo)


func _esta(archivo: String) -> bool:
	return archivo in (o.hechas as String).split(",")
