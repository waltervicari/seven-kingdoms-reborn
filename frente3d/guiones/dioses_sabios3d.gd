# Los dioses sabios: Jing Nung, el Gran Sanador y el Dominamentes. Cada uno tiene en su archivo la nube que lo lleva, su poder y cómo se va; acá sólo se reparte. Es sólo aspecto:
# sale de la foto de la simulación. entidades3d.gd llama a empezar(), dios(), poder(), fuego() y subir(); lo de Jing Nung mientras anda va derecho a dragon.ser().
#
# El poder, como en UnitGod::cast_power: el Sanador cura a la gente propia y el Dominamentes le saca lealtad a la ajena, los dos en una zona. Jing Nung escupe fuego.
# 7k-moderno. GPL-3.0-or-later.
class_name DiosesSabios3D
extends Node3D

const SANADOR := 20                  # UNIDAD_TIPO
const DOMINAMENTES := 24
const PODER_DE := {5: SANADOR, 7: DOMINAMENTES}      # GOD_*, los que hacen algo en una zona

var mapa: Mapa3D:
	set(v):
		mapa = v
		dragon.mapa = v
		sanador.mapa = v
var dragon := JingNung3D.new()
var sanador := GranSanador3D.new()
var mentes := preload("res://guiones/dominamentes3d.gd").new()


func _ready() -> void:
	mentes.de_donde = _sobre
	for n: Node in [dragon, sanador, mentes]:
		add_child(n)


## Antes de poner nada. delta = 0 en pausa.
func empezar(delta: float) -> void:
	dragon.empezar(delta)
	sanador.empezar(delta)
	mentes.empezar(delta)


## Uno de los dos que usan su poder en una zona, en cada cuadro. donde: cómo se dibujó. clip y t: qué hace. anda: si avanza.
func dios(id: int, tipo: int, donde: Transform3D, clip: String, t: float, anda: bool, azar: float) -> void:
	match tipo:
		SANADOR: sanador.dios(id, donde, clip, t, anda, azar)
		DOMINAMENTES: mentes.dios(id, donde, clip, t, anda, azar)


## El dios usó su poder ahí: centro, en x, z del mundo. a: los id de la gente a la que le hace algo.
func poder(id: int, tipo: int, centro: Vector2, azar: float, a: Array[int]) -> void:
	match tipo:
		SANADOR: sanador.curar(id, centro, azar, a)
		DOMINAMENTES: mentes.poder(id, centro, azar, a)


## El fuego de Jing Nung, si ese proyectil lo es.
func fuego(b: PackedInt32Array, i: int, alfa: float, _tiros: Tiros3D) -> bool:
	return dragon.fuego(b, i, alfa)


## Después de poner todo. lugares: id -> dónde se dibujó cada uno. delta = 0 en pausa.
func subir(delta: float, lugares: Dictionary) -> void:
	dragon.subir(delta)
	sanador.subir(delta, lugares)
	mentes.subir(delta, lugares)


func _sobre(p: Vector2, alto: float) -> Vector3:
	return Vector3(p.x, maxf(mapa.altura(p.x, p.y), Mapa3D.AGUA) + alto if mapa else alto, p.y)
