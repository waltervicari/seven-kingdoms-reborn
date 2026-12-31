# Polvo, humo y astillas de un edificio. Cada copo se tira una vez y su camino sale de una cuenta en la placa a partir de cuándo
# nació: en pausa se detiene el reloj y queda todo quieto, y la misma escena da siempre la misma imagen.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name Nubes
extends Node3D

const COPOS := 90                    # y no más: más nube que ésa ya no se distingue, y cuesta
const GUARDADOS := 30                # de ésos, los que sólo puede usar un golpe fuerte: si no, lo chico que cae primero deja sin polvo a la torre
const SE_DESHIZO := 0.75             # con más que esta parte de su vida, un copo ya casi no se ve
const FUERTE := 0.45                  # desde qué fuerza lo es
const ASTILLAS := 90
const POLVO := {"piedra": Color(0.60, 0.50, 0.34), "madera": Color(0.46, 0.36, 0.22), "teja": Color(0.52, 0.39, 0.26), "metal": Color(0.50, 0.42, 0.28), "tela": Color(0.52, 0.43, 0.29), "tierra": Color(0.42, 0.33, 0.19), "agua": Color(0.80, 0.88, 0.90),
	"hueso": Color(0.66, 0.60, 0.46), "barro": Color(0.46, 0.33, 0.21), "nieve": Color(0.90, 0.93, 0.98), "cuero": Color(0.55, 0.43, 0.24)}      # y las guaridas
const TROZO := {"piedra": Color(0.62, 0.58, 0.50), "madera": Color(0.46, 0.32, 0.19), "teja": Color(0.45, 0.20, 0.14), "metal": Color(0.3, 0.3, 0.3), "tela": Color(0.5, 0.4, 0.3), "tierra": Color(0.36, 0.27, 0.18), "agua": Color(0.86, 0.94, 0.96),
	"hueso": Color(0.78, 0.74, 0.60), "barro": Color(0.40, 0.27, 0.17), "nieve": Color(0.94, 0.96, 1.0), "cuero": Color(0.55, 0.40, 0.14)}

## Para mirar un derrumbe sin que lo tape la nube.
static var ver := true
## Cuántos edificios se están cayendo. Las nubes se enciman y son lo que más cuesta: si son varios, cada uno levanta algo menos.
static var cayendo := 0
# Las mismas para todos, y siempre a mano: si al terminar una obra nadie las usara, Godot soltaría el sombreador y la próxima lo armaría de nuevo
static var _mallas := {}

var reloj := 0.0:
	set(v):
		reloj = v
		_copos.set_instance_shader_parameter(&"reloj", v)
		_astillas.set_instance_shader_parameter(&"reloj", v)

## De 1 a 0: para que lo que todavía flota se vaya con la ruina.
var queda := 1.0:
	set(v):
		queda = v
		_copos.set_instance_shader_parameter("queda", v)
		_astillas.set_instance_shader_parameter("queda", v)

## Hasta qué hora hay algo en el aire.
var ultimo := -99.0

var _copos := _crear("res://sombreadores/nube.tres", COPOS, true)
var _astillas := _crear("res://sombreadores/astilla.tres", ASTILLAS, false)
var _nace := PackedFloat32Array()    # a qué hora empieza cada copo
var _muere := PackedFloat32Array()   # y a qué hora termina
var _i := 0
var _j := 0
var _azar := RandomNumberGenerator.new()


func _init() -> void:
	_azar.seed = 11
	_nace.resize(COPOS)
	_muere.resize(COPOS)
	_muere.fill(-99.0)
	visible = ver
	add_child(_copos)
	add_child(_astillas)


static func _crear(material: String, cuantos: int, cartel: bool) -> MultiMeshInstance3D:
	var m := MultiMesh.new()
	m.transform_format = MultiMesh.TRANSFORM_3D
	m.use_colors = true
	m.use_custom_data = true
	if not _mallas.has(material):
		var q: Mesh = _octogono() if cartel else PrismMesh.new()
		if not cartel:
			(q as PrismMesh).size = Vector3(0.35, 1.0, 0.22)
		q.surface_set_material(0, load(material))
		_mallas[material] = q
	m.mesh = _mallas[material]
	m.instance_count = cuantos
	for i in cuantos:
		m.set_instance_transform(i, Transform3D(Basis(), Vector3.ZERO))
		m.set_instance_custom_data(i, Color(-99, 0.1, 0, 0))
	var n := MultiMeshInstance3D.new()
	n.multimesh = m
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	n.custom_aabb = AABB(Vector3(-4, -1, -4), Vector3(8, 7, 8))
	return n


# El cartel de un copo. En un cuadrado, dos tercios son esquinas vacías, y con tantos encimados es lo que más cuesta del derrumbe
static func _octogono() -> ArrayMesh:
	var p := PackedVector3Array()
	var uv := PackedVector2Array()
	for i in 8:
		var a := (i + 0.5) * TAU / 8.0
		p.append(Vector3(cos(a), sin(a), 0) * 0.433)      # justo alrededor de lo pintado, que llega a 0,4 del centro
		uv.append(Vector2(0.5 + p[i].x, 0.5 - p[i].y))
	var l := []
	l.resize(Mesh.ARRAY_MAX)
	l[Mesh.ARRAY_VERTEX] = p
	l[Mesh.ARRAY_TEX_UV] = uv
	l[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3, 0, 3, 4, 0, 4, 5, 0, 5, 6, 0, 6, 7])
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, l)
	return m


## vel: hacia dónde sale; se frena sola. crece: tamaño al nacer y al morir. importa: de un golpe fuerte; si no queda lugar, se queda con el de uno que ya
## casi no se ve. Si no hay ninguno así, no sale: sacar uno que se ve es un salto.
func copo(donde: Vector3, vel: Vector3, vida: float, crece: Vector2, color: Color, retraso := 0.0, importa := false) -> void:
	var libre := -1
	var libres := 0
	var viejo := -1
	var edad := SE_DESHIZO
	for k in COPOS:
		if _muere[k] <= reloj:
			libre = k
			libres += 1
		elif importa and (reloj - _nace[k]) / (_muere[k] - _nace[k]) > edad:
			edad = (reloj - _nace[k]) / (_muere[k] - _nace[k])
			viejo = k
	if not importa and libres <= GUARDADOS or libre < 0 and viejo < 0:
		return
	_i = libre if libre >= 0 else viejo
	_nace[_i] = reloj + retraso
	_muere[_i] = reloj + retraso + vida
	ultimo = maxf(ultimo, _muere[_i])
	var m := _copos.multimesh
	m.set_instance_transform(_i, Transform3D(Basis(vel, Vector3.UP, Vector3.BACK), donde))
	m.set_instance_custom_data(_i, Color(reloj + retraso, vida, crece.x, crece.y))
	m.set_instance_color(_i, color)


func astilla(donde: Vector3, vel: Vector3, largo: float, color: Color) -> void:
	var m := _astillas.multimesh
	m.set_instance_transform(_j, Transform3D(Basis(vel, Vector3.UP, Vector3.BACK), donde))
	m.set_instance_custom_data(_j, Color(reloj, _azar.randf_range(1.6, 2.8), largo, _azar.randf()))
	m.set_instance_color(_j, color)
	_j = (_j + 1) % ASTILLAS
	ultimo = maxf(ultimo, reloj + 2.8)


func _alrededor(fuerza: float, arriba: float) -> Vector3:
	var a := _azar.randf() * TAU
	return Vector3(cos(a) * fuerza, arriba, sin(a) * fuerza)


## Una pieza que se asienta en la obra.
func asentar(donde: Vector3, fuerza: float, material: String) -> void:
	var c: Color = POLVO.get(material, POLVO.piedra)
	c.a = 0.32 + 0.22 * fuerza
	for i in 1 + int(fuerza * 1.6):
		copo(donde, _alrededor(0.10 + 0.16 * fuerza, 0.04), _azar.randf_range(0.7, 1.2), Vector2(0.06, 0.16 + 0.18 * fuerza), c)
	if material == "madera":
		for i in 1 + int(fuerza * 2.0):
			astilla(donde, _alrededor(0.35, _azar.randf_range(0.5, 1.0)), _azar.randf_range(0.015, 0.03), TROZO.madera)


## Un golpe del derrumbe: la nube nace densa y pegada al suelo, y se abre para afuera. Hay de todos los tamaños.
func golpear(donde: Vector3, fuerza: float, material: String) -> void:
	var c: Color = POLVO.get(material, POLVO.piedra)
	if material != "agua" and material != "nieve":
		c = c.lerp(POLVO.tierra, 0.30)
	c.a = 0.62 + 0.33 * fuerza if material != "agua" else 0.30 + 0.25 * fuerza
	var bajo := Vector3(donde.x, maxf(donde.y * 0.45, 0.05) if material != "agua" else donde.y, donde.z)
	for i in int((fuerza * 1.4 + 0.62 * _azar.randf()) / sqrt(maxf(cayendo, 1.0)) + 0.12 * _azar.randf()):
		var v := _alrededor(0.30 + 0.75 * fuerza, _azar.randf_range(0.0, 0.14)) + Vector3(donde.x, 0, donde.z) * (0.25 + 0.40 * fuerza)
		var tam := _azar.randf_range(0.55, 1.45)
		copo(bajo + _alrededor(0.12, 0.0), v, _azar.randf_range(0.9, 1.5) * (0.7 + 0.4 * tam), Vector2(0.14 + 0.12 * fuerza, 0.40 + 0.44 * fuerza) * tam, c, _azar.randf() * 0.10, fuerza > FUERTE)
	for i in int(fuerza * 4.0 + _azar.randf()):
		astilla(donde, _alrededor(_azar.randf_range(0.4, 1.3), _azar.randf_range(0.6, 1.7)), _azar.randf_range(0.018, 0.045), TROZO.get(material, TROZO.piedra))


## Lo que queda flotando sobre la ruina, y los hilos de humo.
func humear(donde: Vector3, oscuro: float) -> void:
	var c := Color(0.44, 0.39, 0.33).lerp(Color(0.12, 0.11, 0.10), oscuro)
	c.a = lerpf(0.20, 0.62, oscuro)
	copo(donde + _alrededor(0.04, 0.0), _alrededor(0.05, _azar.randf_range(0.35, 0.60)), _azar.randf_range(1.8, 3.0), Vector2(0.07, _azar.randf_range(0.28, 0.46)), c)
