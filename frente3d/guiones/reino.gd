# Edificio de un reino: pinta con su color todas las mallas que cuelgan de este nodo (parámetro por objeto "reino")
# y, si tiene "modelo_lejos", lo cambia por el modelo detallado cuando la cámara se acerca.
# Los colores son los del juego: Game::init_remap_table, 1 a 7; 0 = independiente.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name Reino
extends Node3D

const COLORES: Array[Color] = [
	Color8(150, 160, 155), Color8(172, 10, 8), Color8(16, 72, 200), Color8(26, 138, 62),
	Color8(120, 44, 140), Color8(240, 128, 16), Color8(226, 204, 14), Color8(134, 80, 78),
]

@export_range(0, 7) var reino := 1:
	set(v):
		reino = v
		if is_node_ready():
			pintar()
## Los mismos nodos que "Modelo", con el mismo nombre y el mismo padre, con menos triángulos.
@export var modelo_lejos: PackedScene
## Distancia a la cámara desde la que se usa el modelo de lejos, en la calidad media: en las otras es más o menos (Nivel3D). La cámara de juego está a unos 18.
@export var distancia_lejos := 11.0


func _ready() -> void:
	pintar()
	if modelo_lejos:
		_poner_lejos($Modelo, modelo_lejos, "Lejos")


func pintar(de: Node = self) -> void:
	for n: Node in de.find_children("*", "GeometryInstance3D", true, false):
		(n as GeometryInstance3D).set_instance_shader_parameter("reino", COLORES[reino])
		if n is GPUParticles3D:
			Nivel3D.humo(n)
	for n: Node in de.find_children("bandera*", "GeometryInstance3D", true, false):
		(n as Node3D).visible = reino > 0      # un pueblo independiente no lleva bandera


func _poner_lejos(cerca: Node3D, escena: PackedScene, nombre: String) -> Node3D:
	var lejos: Node3D = escena.instantiate()
	lejos.name = nombre
	add_child(lejos)
	for l: GeometryInstance3D in lejos.find_children("*", "GeometryInstance3D", true, false):
		var c := cerca.get_node_or_null(lejos.get_path_to(l)) as GeometryInstance3D
		if c == null:
			push_error("falta en el modelo de cerca de ", scene_file_path, ": ", lejos.get_path_to(l))
			continue
		Nivel3D.alcance(l, "modelo_de_cerca", distancia_lejos)
		c.visibility_parent = c.get_path_to(l)      # el de cerca se ve sólo cuando el de lejos no
	pintar(lejos)
	return lejos
