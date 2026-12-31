# Las huellas en la nieve de todo lo que camina o rueda y está a la vista. No son de las reglas ni las ve el 2D: se sacan de dónde está cada unidad en la foto, y
# lo que no se ve no deja ninguna. Cada una es un paño de casi un casillero, detrás del que pasó; hay un tope, y la más vieja deja su lugar. Dónde hay nieve lo
# sabe el sombreador; acá sólo se mira si en este terreno, ahora, puede haber: en el árido no cuesta nada. GPL-3.0-or-later. Parte de 7k-moderno.
class_name Huellas3D
extends Node3D

const TRECHO := 0.72           # casilleros de cada paño
const SALTO := 4.0             # más lejos que esto entre dos fotos no caminó: apareció ahí, o la partida va a toda velocidad
const ANCHO := 0.62
const TIERRA := 76             # UNIDAD_MOVIL: L
const POR_UNO := 16
const TOPES: Array[int] = [1200, 3000, 4500, 6000]      # cuántas a la vez, por nivel
enum { PERSONA, ANIMAL, RUEDAS, MONSTRUO }
const DE_CLASE := {67: ANIMAL, 72: PERSONA, 77: MONSTRUO, 87: RUEDAS}      # UNIDAD_CLASE: C, H, M, W

var puestas := 0               # desde que empezó la partida

var _nodo := MultiMeshInstance3D.new()
var _material := ShaderMaterial.new()
var _ultimas := {}             # id -> [dónde terminó la última, cuánto lleva andado, en qué foto se lo vio]
var _hora := 0.0
var _numero := 0
var _va := 0


func _ready() -> void:
	var malla := PlaneMesh.new()
	malla.size = Vector2(ANCHO, 1.0)
	malla.subdivide_depth = 1
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = malla
	mm.custom_aabb = AABB(Vector3(-110, -3, -110), Vector3(220, 14, 220))
	_nodo.multimesh = mm
	_nodo.material_override = _material
	_nodo.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_nodo.name = "Huellas"
	_nodo.add_to_group("se_ensaya")
	add_child(_nodo)
	Nivel3D.cambio.connect(func(_nivel: int) -> void: _borrar())
	empezar()


## Otra partida, quizás en otro terreno.
func empezar() -> void:
	_material.shader = Mundos3D.sombreador("huellas")
	_material.render_priority = -1                # abajo de los anillos, de la sangre y de lo demás que va en el suelo
	_material.set_shader_parameter("agua", Mapa3D.AGUA)
	_ultimas.clear()
	puestas = 0
	_borrar()


func _borrar() -> void:
	var mm := _nodo.multimesh
	mm.instance_count = TOPES[Nivel3D.actual]
	var b := PackedFloat32Array()
	b.resize(mm.instance_count * POR_UNO)
	for k in mm.instance_count:
		b[k * POR_UNO + 12] = -1e6
	mm.buffer = b
	_va = 0
	_nodo.visible = false


## Para guardarlas con la partida (caidos3d.gd). Nada si no hay ninguna.
func guardar() -> Array:
	return [_hora, _va, _nodo.multimesh.buffer] if _nodo.visible else []


## Después de empezar(). Con otra calidad entran otras tantas, y ésas no se ponen.
func recordar(q: Array, hace := 0.0) -> void:
	if q.size() != 3 or q[2].size() != _nodo.multimesh.instance_count * POR_UNO:
		return
	_hora = q[0] + hace
	_va = q[1]
	_nodo.multimesh.buffer = q[2]
	_nodo.visible = true


## Después de cada foto.
func foto(sim: Simulacion, nieve: float) -> void:
	_numero += 1
	if Mundos3D.actual != Mundos3D.NEVADO and nieve <= 0.0:
		if _ultimas:
			_ultimas.clear()
		return
	var u := sim.unidades()
	for i in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
		if u[i + Simulacion.UNIDAD_MOVIL] != TIERRA or u[i + Simulacion.UNIDAD_ACCION] == Entidades3D.MUERE:
			continue
		var id := u[i + Simulacion.UNIDAD_ID]
		var esta := Vector2(Entidades3D.mundo(u[i + Simulacion.UNIDAD_X_ANTES]), Entidades3D.mundo(u[i + Simulacion.UNIDAD_Y_ANTES]))      # lo que se dibuja viene un paso atrás
		var l: Array = _ultimas.get(id, [])
		if l.is_empty() or not u[i + Simulacion.UNIDAD_SEGUIDA] or l[2] < _numero - 1 or l[0].distance_to(esta) > SALTO:
			_ultimas[id] = [esta, l[1] if l else fmod(id * 0.37, 1.0), _numero]
			continue
		l[2] = _numero
		var d: float = l[0].distance_to(esta)
		if d < TRECHO:
			continue
		_poner(l[0], esta, l[1], DE_CLASE.get(u[i + Simulacion.UNIDAD_CLASE], PERSONA))
		l[0] = esta
		l[1] = fmod(l[1] + d, 60.0)
	if _numero % 200 == 0:
		for id: int in _ultimas.keys():
			if _ultimas[id][2] < _numero - 1:
				_ultimas.erase(id)


func _poner(a: Vector2, b: Vector2, andado: float, que: int) -> void:
	var va := b - a
	var x := Vector2(va.y, -va.x).normalized()
	var medio := (a + b) / 2.0
	var mm := _nodo.multimesh
	mm.set_instance_transform(_va, Transform3D(Vector3(x.x, 0, x.y), Vector3.UP, Vector3(va.x, 0, va.y), Vector3(medio.x, 0, medio.y)))
	mm.set_instance_custom_data(_va, Color(_hora, andado + va.length() / 2.0, que, 0))
	_va = (_va + 1) % mm.instance_count
	puestas += 1
	_nodo.visible = true


## En cada cuadro; en pausa, 0. "cae": cuánta nieve, de 0 a 1.
func dibujar(delta: float, cae: float) -> void:
	_hora += delta * (1.0 + 1.5 * cae)
	_material.set_shader_parameter("ahora", _hora)
