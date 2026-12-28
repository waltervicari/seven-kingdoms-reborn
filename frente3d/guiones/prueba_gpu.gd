# Escena de prueba: NO es arte del juego. Sirve para comprobar que la placa real dibuja luz,
# sombras y materiales, y para medir una carga parecida a una partida avanzada
# (300 unidades, 100 edificios, 5000 árboles) con formas simples.
extends Node3D

const LADO := 120.0


func _ready() -> void:
	var azar := RandomNumberGenerator.new()
	azar.seed = 1234
	_suelo()
	_repartir(azar, 5000, _arbol(), Color(0.12, 0.28, 0.1), 0.35, Vector2(0.7, 1.3))
	_repartir(azar, 100, _caja(Vector3(2.4, 1.6, 2.4)), Color(0.62, 0.55, 0.45), 0.8, Vector2(0.8, 1.2))
	_repartir(azar, 300, _capsula(), Color(0.7, 0.08, 0.06), 0.28, Vector2.ONE)


func _suelo() -> void:
	var ruido := FastNoiseLite.new()
	ruido.seed = 1234
	ruido.frequency = 0.02
	var textura := NoiseTexture2D.new()
	textura.noise = ruido
	textura.seamless = true
	var rampa := Gradient.new()
	rampa.set_color(0, Color(0.16, 0.24, 0.08))
	rampa.set_color(1, Color(0.42, 0.38, 0.22))
	textura.color_ramp = rampa
	var normal := NoiseTexture2D.new()
	normal.noise = ruido
	normal.as_normal_map = true
	normal.seamless = true
	var material := StandardMaterial3D.new()
	material.albedo_texture = textura
	material.normal_enabled = true
	material.normal_texture = normal
	material.roughness = 0.95
	material.uv1_scale = Vector3(12, 12, 12)
	var malla := PlaneMesh.new()
	malla.size = Vector2(LADO * 1.5, LADO * 1.5)
	malla.material = material
	var suelo := MeshInstance3D.new()
	suelo.mesh = malla
	add_child(suelo)


func _repartir(azar: RandomNumberGenerator, cuantos: int, malla: Mesh, color: Color, alto: float, escala: Vector2) -> void:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.8
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.mesh = malla
	multi.instance_count = cuantos
	for i in cuantos:
		var e := azar.randf_range(escala.x, escala.y)
		var base := Basis(Vector3.UP, azar.randf() * TAU).scaled(Vector3.ONE * e)
		var lugar := Vector3(azar.randf_range(-0.5, 0.5) * LADO, alto * e, azar.randf_range(-0.5, 0.5) * LADO)
		multi.set_instance_transform(i, Transform3D(base, lugar))
	var nodo := MultiMeshInstance3D.new()
	nodo.multimesh = multi
	nodo.material_override = material
	add_child(nodo)


func _arbol() -> Mesh:
	var m := CylinderMesh.new()
	m.top_radius = 0.0
	m.bottom_radius = 0.45
	m.height = 1.8
	m.radial_segments = 10
	return m


func _caja(t: Vector3) -> Mesh:
	var m := BoxMesh.new()
	m.size = t
	return m


func _capsula() -> Mesh:
	var m := CapsuleMesh.new()
	m.radius = 0.16
	m.height = 0.56
	return m
