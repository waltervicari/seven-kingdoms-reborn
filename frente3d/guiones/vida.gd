# Vida del paisaje de la propuesta: ovejas pastando, gaviotas en la costa, botes, y la tropa (guarnicion.gd).
# Es decorado: no lee ni toca la simulación. SK_MOMENTO=segundos lo arranca más adelante, para ver otra parte de la ronda.
# GPL-3.0-or-later
class_name Vida
extends Node3D

const OVEJAS := Vector2(2.2, -0.9)       # centro del rebaño, en el prado entre el pueblo y el fuerte

@export_range(0, 7) var reino := 2:
	set(v):
		reino = v
		if _guarnicion:
			_guarnicion.reino = v
@export_range(0, 7) var enemigo := 1

var _terreno: Terreno
var _gaviotas: Array[Node3D] = []
var _bote: Node3D
var _guarnicion: Guarnicion
var _t := 0.0
var _fijo := false                       # en las tomas el tiempo avanza parejo: la misma vista da la misma imagen


func _ready() -> void:
	_terreno = get_node("../Terreno")
	_t = float(OS.get_environment("SK_MOMENTO"))
	var azar := RandomNumberGenerator.new()
	azar.seed = 7
	var mallas := {}
	var e: Node = (load("res://arte/terreno/vida.glb") as PackedScene).instantiate()
	for n in e.find_children("*", "MeshInstance3D", true, false):
		mallas[String(n.name)] = n.mesh
	e.free()
	for i in 10:
		var p := OVEJAS + Vector2.from_angle(i * 2.4 + azar.randf()) * (0.3 + 0.36 * sqrt(i * 1.6))
		var o := _poner(mallas["oveja_%d" % (0 if i % 5 < 3 else i % 5 - 2)], "bicho", Vector3(p.x, _terreno.altura(p.x, p.y), p.y), azar.randf() * TAU)
		o.scale = Vector3.ONE * azar.randf_range(1.05, 1.3) * (0.7 if i > 7 else 1.0)
		o.set_instance_shader_parameter("fase", azar.randf())
	for i in 7:
		var g := _poner(mallas["gaviota"], "vuela", Vector3.ZERO, 0.0)
		g.set_instance_shader_parameter("fase", azar.randf())
		g.scale = Vector3.ONE * 1.15
		g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF    # una mancha suelta en el pasto no se entiende
		g.set_meta("vuelta", [Vector2(azar.randf_range(9, 13), azar.randf_range(2, 7)), azar.randf_range(1.6, 4.2), azar.randf_range(1.0, 1.9), azar.randf() * TAU, azar.randf_range(0.24, 0.36)])
		_gaviotas.append(g)
	_varar(_poner(mallas["bote"], "madera", Vector3.ZERO, 0.0), _terreno.datos.varado)
	_bote = _poner(mallas["bote"], "madera", Vector3(11.6, 0, 5.6), deg_to_rad(20))
	_navegar()
	_formar()


## Deja un bote en la playa como queda de verdad: la quilla sigue la pendiente, medio hundida en la arena, y el casco
## cae hacia un costado. Todo sale de la altura del suelo en ese lugar.
func _varar(bote: Node3D, donde: Array) -> void:
	const ESCORA := 6.5                    # grados que se recuesta sobre el costado que mira al agua
	const HUNDIDO := 0.050                  # cuánto entra la quilla en la arena
	var giro := Basis(Vector3.UP, deg_to_rad(donde[2]))
	var suelo := func(x: float, z: float) -> Vector3:
		var p := giro * Vector3(x, 0, z) + Vector3(donde[0], 0, donde[1])
		return Vector3(p.x, _terreno.altura(p.x, p.z), p.z)
	var largo: Vector3 = (suelo.call(0.8, 0.0) - suelo.call(-0.8, 0.0)).normalized()
	var ancho: Vector3 = (suelo.call(0.0, 0.45) - suelo.call(0.0, -0.45)).normalized()
	var arriba := ancho.cross(largo).normalized()
	bote.basis = Basis(largo, deg_to_rad(ESCORA)) * Basis(largo, arriba, largo.cross(arriba))
	# baja hasta que la quilla, en promedio, quede hundida lo pedido
	var falta := 0.0
	for i in 9:
		var q := bote.basis * Vector3(-0.8 + i * 0.2, 0.0, 0.0)
		falta += _terreno.altura(donde[0] + q.x, donde[1] + q.z) - q.y
	bote.position = Vector3(donde[0], falta / 9.0 + donde[3] - HUNDIDO, donde[1])      # donde[3]: el hueco que le hizo mundo.py
	for i in 9:
		var q := bote.basis * Vector3(-0.8 + i * 0.2, 0.0, 0.0) + bote.position
		print_verbose("BOTE quilla %.1f: %.3f sobre el suelo" % [-0.8 + i * 0.2, q.y - _terreno.altura(q.x, q.z)])


## El bote a flote: hundido hasta la tercera tabla y meciéndose. El agua necesita saber dónde está el casco para no
## dibujarse adentro y hacer espuma alrededor.
func _navegar() -> void:
	const CALADO := 0.155
	_bote.position.y = _terreno.datos.agua - CALADO + 0.010 * sin(_t * 1.1)
	_bote.rotation.x = 0.035 * sin(_t * 0.9)
	_bote.rotation.z = 0.014 * sin(_t * 1.3)
	(_terreno.material_agua as ShaderMaterial).set_shader_parameter("casco", _bote.transform.affine_inverse())


func _poner(malla: Mesh, material: String, donde: Vector3, giro: float) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	var mat := ShaderMaterial.new()
	mat.shader = load("res://sombreadores/vida.gdshader")
	mat.set_shader_parameter("madera", material == "madera")
	mat.set_shader_parameter("vuela", material == "vuela")
	m.mesh = malla
	m.material_override = mat
	m.position = donde
	m.rotation.y = giro
	m.add_to_group("vida")
	add_child(m)
	return m


# ---------- tropa: qué hace cada uno está en guiones/guarnicion.gd

func _formar() -> void:
	if not ResourceLoader.exists(Guarnicion.SOLDADO):
		print("PROVISORIO falta ", Guarnicion.SOLDADO, ": no hay tropa")
		return
	_guarnicion = Guarnicion.new()
	_guarnicion.name = "Guarnicion"
	_guarnicion.terreno = _terreno
	_guarnicion.reino = reino
	_guarnicion.enemigo = enemigo
	add_child(_guarnicion)


## Pone el reloj del decorado en un momento y lo hace avanzar igual en cada cuadro, tarde lo que tarde.
func fijar(momento: float) -> void:
	_t = momento
	_fijo = true


func _process(delta: float) -> void:
	_t += 1.0 / 60.0 if _fijo else delta
	for g in _gaviotas:
		var v: Array = g.get_meta("vuelta")
		var a: float = v[3] + _t * v[4]
		g.position = Vector3(v[0].x + cos(a) * v[1], v[2] + 0.25 * sin(_t * 0.6 + v[3]), v[0].y + sin(a) * v[1] * 0.7)
		g.rotation = Vector3(-0.35, atan2(-cos(a) * 0.7, -sin(a)), 0)
	if _bote:
		_navegar()
	if _guarnicion:
		_guarnicion.en_momento(_t)
