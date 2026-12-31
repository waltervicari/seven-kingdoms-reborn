# Filma las tomas de la intro (arte/intro): la partida de verdad, o un ejército o una flota puestos en un prado o en el mar, con cielo y con la cámara a la altura
# de la gente. Deja un JPG por cuadro.
#   ./sk godot partida3d --fijo 30 -- --prueba=filmar --toma='{...}' --carpeta=/ruta       lo que lleva cada toma, en arte/intro/escenas.py
# Con «calco» la imagen sale como el dibujo de 1997: el suelo de frente, con los casilleros cuadrados, y lo que tiene alto echado para arriba, así que el lugar cae
# encima del que saca arte/intro/vieja.py. calco: [x, z, ancho] en casilleros, el medio de la imagen; con dos, va de uno al otro. La cámara es una común, y anota en
# esquinas.txt dónde cayeron las cuatro esquinas de ese rectángulo de suelo: arte/intro/endereza.py las lleva a las de la imagen. Es la lente corrida de las cámaras
# de fotografiar edificios; la de Godot (set_frustum) no sirve, porque las sombras del sol le salen sólo en una parte.
# Con «juego» es la cámara de siempre: [x, z, ancho, inclinación, giro], uno o dos; «parejo»: sin frenar en las puntas.
# Con las dos y «baja» [desde, hasta], en partes de la toma, empieza calcada y pasa de a poco a la de siempre, sin corte: se mueven la cámara y, con ella, el enderezado.
# Los puntos de la cámara son [x, z, altura sobre el suelo], en casilleros: del mapa si la partida corre, y desde el medio del lugar si es una escena armada.
# GPL-3.0-or-later. Parte de 7k-moderno.
extends "res://guiones/laminas.gd"

var cuadro := 1.0 / 30.0        # lo que dura: 1/60 si se filma con --fijo 60

var toma := {}
var esquinas: Array = []
var caen: Array[Vector2] = []      # y dónde caen en la foto, de 0 a 1
var _campo := 0.0                   # el de la cámara del juego
var viva := false
var medio := Vector2.ZERO
var _va := 0.0                 # por dónde va la toma, de 0 a 1
var van: Array = []            # [quién, desde dónde, hacia dónde por segundo]


func _ready() -> void:
	p = get_parent()
	toma = JSON.parse_string(p.argumentos.toma)
	if p.fijo > 0.0:
		cuadro = 1.0 / p.fijo
	viva = toma.has("partida") and not toma.get("armada", false)      # armada: en el campo de esa partida, vacío, lo que diga la toma
	p.interfaz.visible = false
	p.niebla.layers = 0            # la partida la vuelve a prender sola
	process_priority = 100         # después de la partida, que en su cuadro acomoda la cámara
	domo.mesh = SphereMesh.new()
	(domo.mesh as SphereMesh).radius = 480.0
	(domo.mesh as SphereMesh).height = 960.0
	domo.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	domo.extra_cull_margin = 1000.0
	domo.sorting_offset = -1000.0
	var m := ShaderMaterial.new()
	m.shader = Shader.new()
	m.shader.code = CIELO
	domo.material_override = m
	p.add_child(domo)
	e = p.entidades
	if toma.has("lluvia"):
		p.interfaz.lluvia.a_mano(float(toma.lluvia))      # de 0 a 12, diga lo que diga la partida
	if toma.get("sin_dioses", false):
		e.sin_dioses = true
		e.foto(p.sim)            # que se vaya antes de empezar
	if viva:
		camara = p.camara
		medio = -Vector2.ONE * Mapa3D.MITAD
	else:
		p.set_process(false)
		camara = Camera3D.new()
		p.add_child(camara)
		camara.make_current()
		_empezo()
		medio = mar if toma.get("lugar", "") == "mar" else prado
		if toma.has("donde"):
			medio = Vector2(toma.donde[0], toma.donde[1]) - Vector2.ONE * Mapa3D.MITAD
		_armar()
	_campo = camara.fov
	camara.far = 1000.0
	camara.near = 0.05
	for g: String in toma.get("sin", []):
		for n in get_tree().get_nodes_in_group(g):
			n.visible = false
	cielo(toma.get("cielo", "tarde"), int(toma.get("nubes", 7)), float(toma.get("sol", 0.0)))
	await _filmar()
	print("SECUENCIA lista")
	Entidades3D.salir(get_tree())


# filas: [clase, tipo, reino, cuántos de frente, cuántas filas, x, z, separación, rumbo, velocidad, aspecto]
func _armar() -> void:
	seed(int(toma.get("semilla", 3)))
	for f: Array in toma.get("filas", []):
		var rumbo := deg_to_rad(float(f[8]))
		var hacia := Vector2(sin(rumbo), cos(rumbo))
		var lado := Vector2(hacia.y, -hacia.x)
		for a in int(f[4]):
			for b in int(f[3]):
				var donde: Vector2 = Vector2(f[5], f[6]) + (lado * (b - (f[3] - 1) / 2.0) - hacia * a) * float(f[7]) + Vector2(randf_range(-0.07, 0.07), randf_range(-0.07, 0.07)) * float(f[7])
				var anda := float(f[9]) > 0.0
				var s := ser(int(f[0]), int(f[1]), medio + donde, float(f[8]) + randf_range(-3, 3), {"reino": int(f[2]), "accion": Entidades3D.MARCHA if anda else Entidades3D.QUIETA, "aspecto": int(f[10]) if f.size() > 10 else 0})
				s.andado = randf() * 0.35
				if anda:
					s.parada = 0
					van.append([s, medio + donde, hacia * float(f[9])])
	for q: Array in toma.get("edificios", []):      # tipo, modelo, etnia, x, z, reino
		edificio(int(q[0]), int(q[1]), int(q[2]), medio + Vector2(q[3], q[4]), {"reino": int(q[5])})


func _punto(de: Array, a: Array, t: float) -> Vector3:
	var x := medio.x + lerpf(de[0], a[0], t)
	var z := medio.y + lerpf(de[1], a[1], t)
	# la altura del suelo, promediada alrededor: que un pozo no haga saltar la cámara
	var alto := 0.0
	for k in 9:
		alto += maxf(p.mapa.altura(x + (k % 3 - 1) * 1.5, z + (k / 3 - 1) * 1.5), Mapa3D.AGUA) / 9.0
	return Vector3(x, alto + lerpf(de[2], a[2], t), z)


const ALTA := 1.15              # la altura de la cámara del calco, en anchos de imagen; más alta, menos se abren los edificios de los costados
const ECHADA := 0.62            # cuánto sube en la imagen, por casillero de alto

func _calcar(t: float) -> void:
	var s: float = smoothstep(0.0, 1.0, t)
	var a: Array = toma.calco[0]
	var b: Array = toma.calco[-1]
	var ancho := lerpf(a[2], b[2], s)
	var mira := Vector2(lerpf(a[0], b[0], s), lerpf(a[1], b[1], s)) + medio
	var alta: float = ancho * float(toma.get("alta", ALTA))
	var echada: float = toma.get("echada", ECHADA)
	p.camara.mapa = p.mapa
	p.camara.mirar(mira.x, mira.y, ancho, 55.0)
	var suelo: float = p.camara.centro().y
	camara.position = Vector3(mira.x, suelo + alta, mira.y + alta * echada)
	var medio_alto := ancho * 9.0 / 32.0
	esquinas = [Vector3(mira.x - ancho / 2, suelo, mira.y - medio_alto), Vector3(mira.x + ancho / 2, suelo, mira.y - medio_alto),
			Vector3(mira.x + ancho / 2, suelo, mira.y + medio_alto), Vector3(mira.x - ancho / 2, suelo, mira.y + medio_alto)]
	camara.look_at(Vector3(mira.x, suelo, mira.y - medio_alto * 0.12))
	var hace := camara.global_transform.affine_inverse()
	var t2 := get_viewport().get_visible_rect().size
	var tan_alto := 0.0
	for q: Vector3 in esquinas:      # lo justo para que entren las cuatro
		var v := hace * q
		tan_alto = maxf(tan_alto, maxf(absf(v.y / v.z), absf(v.x / v.z) * t2.y / t2.x))
	camara.fov = rad_to_deg(atan(tan_alto * 1.01)) * 2.0
	p.sol.directional_shadow_max_distance = camara.position.distance_to(esquinas[0]) + 4.0
	domo.position = camara.position


func _del_juego(t: float) -> void:
	var s: float = t if toma.get("parejo", false) else smoothstep(0.0, 1.0, t)
	var a: Array = toma.juego[0]
	var b: Array = toma.juego[-1]
	p.camara.mirar(lerpf(a[0], b[0], s) + medio.x, lerpf(a[1], b[1], s) + medio.y, lerpf(a[2], b[2], s), lerpf(a[3], b[3], s), lerpf(a[4], b[4], s))
	domo.position = camara.position


const PUNTAS := [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]

func _bajar(t: float) -> void:
	var s := smoothstep(float(toma.baja[0]), float(toma.baja[1]), t)
	_calcar(0.0)
	_anotar_esquinas()
	if s <= 0.0:
		return
	var una := camara.global_transform
	var campo := camara.fov
	var mira_calco: Vector3 = p.camara.centro()
	var sombra: float = p.sol.directional_shadow_max_distance
	camara.fov = float(toma.get("campo_de_juego", _campo))
	_del_juego(0.0)
	var otra := camara.global_transform
	camara.global_transform = Transform3D(Basis(una.basis.get_rotation_quaternion().slerp(otra.basis.get_rotation_quaternion(), s)), una.origin.lerp(otra.origin, s))
	# lo que entra en la imagen se achica parejo: con la lente y el lugar cada uno por su lado, primero se alejaba y recién después se acercaba
	var mira: Vector3 = mira_calco.lerp(p.camara.centro(), s)
	var entra := lerpf(una.origin.distance_to(mira_calco) * tan(deg_to_rad(campo / 2.0)), otra.origin.distance_to(p.camara.centro()) * tan(deg_to_rad(camara.fov / 2.0)), s)
	camara.fov = rad_to_deg(atan(entra / camara.position.distance_to(mira))) * 2.0
	p.sol.directional_shadow_max_distance = lerpf(sombra, p.sol.directional_shadow_max_distance, s)
	domo.position = camara.position
	for k in 4:
		caen[k] = caen[k].lerp(PUNTAS[k], s)


func _anotar_esquinas() -> void:
	var t := get_viewport().get_visible_rect().size      # en partes de la foto: con la interfaz agrandada, la ventana dice otra medida
	caen.assign(esquinas.map(func(q: Vector3) -> Vector2: return camara.unproject_position(q) / t))


func _poner_camara(t: float) -> void:
	if toma.has("baja"):
		_bajar(t)
		return
	if toma.has("calco"):
		_calcar(t)
		_anotar_esquinas()
		return
	if toma.has("juego"):
		_del_juego(t)
		return
	var s: float = lerpf(t, smoothstep(0.0, 1.0, t), float(toma.get("suave", 0.5)))
	var ojo := _punto(toma.ojo[0], toma.ojo[1], s)
	var mira := _punto(toma.mira[0], toma.mira[1], s)
	ojo.y = maxf(ojo.y, maxf(p.mapa.altura(ojo.x, ojo.z), Mapa3D.AGUA) + 0.18)
	var campo := lerpf(toma.campo[0], toma.campo[1], s)
	var lejos := ojo.distance_to(mira)
	if viva:
		var h := mira - ojo
		p.camara.fov = campo
		p.camara.mirar(mira.x, mira.z, maxf(lejos * 2.0 * tan(deg_to_rad(campo / 2.0)) * 16.0 / 9.0, 8.0), clampf(rad_to_deg(asin(-h.y / lejos)), 6.0, 80.0), rad_to_deg(atan2(-h.x, -h.z)))
	camara.fov = campo
	camara.position = ojo
	camara.look_at(mira)
	if toma.has("tiembla"):      # las pisadas y los golpes
		var r := t * float(toma.cuadros) * cuadro
		camara.rotate_object_local(Vector3.RIGHT, sin(r * 31.0) * sin(r * 7.3) * float(toma.tiembla) * 0.004)
		camara.rotate_object_local(Vector3.FORWARD, sin(r * 23.0 + 1.0) * sin(r * 5.1) * float(toma.tiembla) * 0.004)
	domo.position = ojo
	p.sol.directional_shadow_max_distance = lejos + float(toma.get("sombras", 26.0))
	var foco := float(toma.get("foco", 0.0))
	if foco > 0.0:
		var a := camara.attributes as CameraAttributesPractical
		if not a:
			a = CameraAttributesPractical.new()
			a.dof_blur_far_enabled = true
			a.dof_blur_amount = foco
			camara.attributes = a
		a.dof_blur_far_distance = lejos * 1.7
		a.dof_blur_far_transition = lejos * 1.5


func _un_cuadro(k: int, cuadros: int) -> void:
	_va = clampf(k / maxf(cuadros - 1, 1.0), 0.0, 1.0)
	if not viva:
		_poner_camara(_va)
	if not viva:
		for q: Array in van:
			var s: Entidades3D.Ser = q[0]
			s.ahora = q[1] + q[2] * (k * cuadro)
			s.antes = s.ahora
		p.mapa.vegetacion.seguir(camara.position)
		e.dibujar(1.0, cuadro, 12.0 * cuadro, camara, _punto(toma.mira[0], toma.mira[0], 0.0), 90.0)
	for t in _tropas():
		t.fijar("cerca")
		t.subir()
	get_tree().set_group("siluetas", "layers", 0)


func _filmar() -> void:
	var cuadros := int(toma.cuadros)
	var cada := int(p.argumentos.get("cada", "1"))
	var carpeta: String = p.argumentos.carpeta
	DirAccess.make_dir_recursive_absolute(carpeta)
	var velocidad := p.velocidad
	p.velocidad = 0
	for k in 60 if viva else 40:      # quieta: que se siembre y se carguen las texturas
		_un_cuadro(-40 + k if not viva else 0, cuadros)
		await get_tree().process_frame
	for k in 300:
		if p.mapa.vegetacion.listo(camara.position):
			break
		_un_cuadro(0, cuadros)
		await get_tree().process_frame
	p.velocidad = velocidad
	var salen := []
	for k in cuadros:
		_un_cuadro(k, cuadros)
		await get_tree().process_frame
		if k % cada == 0:
			await RenderingServer.frame_post_draw
			if caen:
				var f := FileAccess.open(carpeta + "/esquinas.txt", FileAccess.READ_WRITE if k else FileAccess.WRITE)
				f.seek_end()
				f.store_line(" ".join(caen.map(func(q: Vector2) -> String: return "%.7f %.7f" % [q.x, q.y])))
			var im := get_viewport().get_texture().get_image()      # se guardan aparte, de a varias
			salen.append([WorkerThreadPool.add_task(im.save_jpg.bind("%s/%04d.jpg" % [carpeta, k], 0.97)), im])      # con ella al lado: la tarea sola no la retiene
			if salen.size() > 4:
				WorkerThreadPool.wait_for_task_completion(salen.pop_front()[0])
	for q: Array in salen:
		WorkerThreadPool.wait_for_task_completion(q[0])



func _process(_delta: float) -> void:
	if viva and toma:
		_poner_camara(_va)
		get_tree().set_group("siluetas", "layers", 0)
