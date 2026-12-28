# Terreno de la propuesta (G-07): un mundo hecho de antemano. Arma el suelo por sectores y el agua; las alturas, las máscaras
# y el lugar de cada cosa los dejó arte/terreno/mundo.py. Todo lo que se apoya pregunta la altura acá.
# El de una partida es mapa3d.gd; lo que comparten está en suelo3d.gd. GPL-3.0-or-later
class_name Terreno
extends Suelo3D

const CARPETA := "res://arte/terreno/"
const SECTOR := 8.0

@export var material_suelo: ShaderMaterial
@export var material_agua: ShaderMaterial

var datos: Dictionary
var _alturas: Image


func _enter_tree() -> void:
	datos = JSON.parse_string(FileAccess.get_file_as_string(CARPETA + "mundo.json"))
	mitad = datos.lado / 2.0
	_alturas = (load(CARPETA + "mundo_alturas.exr") as Texture2D).get_image()


func _ready() -> void:
	_suelo()
	_agua()


func altura(x: float, z: float) -> float:
	var n := _alturas.get_width()
	var u: float = clampf((x / datos.lado + 0.5) * n - 0.5, 0, n - 1.001)
	var v: float = clampf((z / datos.lado + 0.5) * n - 0.5, 0, n - 1.001)
	var i := int(u)
	var j := int(v)
	var a := lerpf(_alturas.get_pixel(i, j).r, _alturas.get_pixel(i + 1, j).r, u - i)
	var b := lerpf(_alturas.get_pixel(i, j + 1).r, _alturas.get_pixel(i + 1, j + 1).r, u - i)
	return lerpf(a, b, v - j)


func _suelo() -> void:
	var finas := placa(SECTOR, 31, material_suelo, -3.2, 5.8)
	var gruesas := placa(SECTOR, 15, material_suelo, -3.2, 5.8)
	var de_borde := placa(SECTOR, 63, material_suelo, -3.2, 5.8)        # donde pasa un acantilado: una muestra de altura por vértice
	var escalones := {}
	for e in datos.escalones:
		escalones[Vector2i(int(e[1]), int(e[0]))] = true
	var cuantos := int(datos.lado / SECTOR)
	for i in cuantos:
		for j in cuantos:
			var c: Vector2 = (Vector2(i, j) + Vector2(0.5, 0.5)) * SECTOR - Vector2.ONE * float(datos.lado) / 2.0
			var m := nodo_de_suelo(de_borde if escalones.has(Vector2i(i, j)) else finas if maxf(absf(c.x), absf(c.y)) < 28.0 else gruesas)
			m.position = Vector3(c.x, 0, c.y)
			add_child(m)


func _agua() -> void:
	if material_agua == null:
		return
	var p := PlaneMesh.new()
	p.size = Vector2(56, 72)
	p.subdivide_width = 1
	p.material = material_agua
	add_child(nodo_de_agua(p, Vector3(20, datos.agua, 12)))
