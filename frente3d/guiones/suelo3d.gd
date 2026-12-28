# Lo que comparten el mapa de una partida (mapa3d.gd) y el mundo fijo de la propuesta (terreno.gd): cómo se pone en la
# escena un pedazo de suelo, el agua y una pared de roca, y qué le puede preguntar a un suelo la cámara y lo que se apoya.
# Los materiales y los sombreadores son los mismos en los dos. De dónde salen las alturas, no: en una partida las hace
# Relieve (frente3d/puente/src/relieve.h) y en la propuesta están hechas por arte/terreno/mundo.py.
# 1 casillero = 1 unidad, con el medio del mundo en (0, 0). GPL-3.0-or-later. Parte de 7k-moderno.
class_name Suelo3D
extends Node3D

var mitad := 100.0               # del medio al borde del mundo

static var _opaco: StandardMaterial3D


## La misma altura que dibuja el sombreador del suelo.
func altura(_x: float, _z: float) -> float:
	return 0.0


## A qué altura mira la cámara ahí.
func mirada(x: float, z: float) -> float:
	return altura(x, z)


## Cuánto más abajo que "y" puede haber suelo cerca.
func debajo(_y: float) -> float:
	return 0.0


## Un cuadrado de suelo con tantas divisiones: las alturas se las pone el sombreador, por eso hay que decirle hasta dónde llega.
static func placa(lado: float, divisiones: int, material: Material, de: float, hasta: float) -> PlaneMesh:
	var p := PlaneMesh.new()
	p.size = Vector2(lado, lado)
	p.subdivide_width = divisiones
	p.subdivide_depth = divisiones
	p.material = material
	p.custom_aabb = AABB(Vector3(-lado / 2, de, -lado / 2), Vector3(lado, hasta - de, lado))
	return p


## Desde y hasta qué distancia de la cámara se ve; 0 es siempre.
static func nodo_de_suelo(malla: Mesh, desde := 0.0, hasta := 0.0) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = malla
	m.visibility_range_begin = desde
	m.visibility_range_end = hasta
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF   # la sombra del escalón la da la piedra
	m.add_to_group("suelo")
	return m


static func nodo_de_agua(malla: Mesh, donde: Vector3) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = malla
	m.position = donde
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	m.add_to_group("agua")
	return m


## La pared de un acantilado. También hace sombra el lado que no ve el sol.
static func nodo_de_roca(malla: Mesh, material: Material) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	m.mesh = malla
	m.material_override = material
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	m.add_to_group("piedras")
	return m


## La cara de la roca es una lámina y a contraluz se cuela el sol por el pie: adentro va una pared lisa que sólo hace sombra.
static func nodo_de_nucleo(malla: Mesh) -> MeshInstance3D:
	if _opaco == null:
		_opaco = StandardMaterial3D.new()
		_opaco.cull_mode = BaseMaterial3D.CULL_DISABLED
	var m := MeshInstance3D.new()
	m.mesh = malla
	m.material_override = _opaco
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	return m
