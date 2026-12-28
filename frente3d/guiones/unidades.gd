# Las armas, los barcos, la caravana, los monstruos y los dioses: cómo se llama cada uno y la Tropa que lo dibuja.
#
# **Para que uno tenga su modelo alcanza con dejar res://arte/unidades/NOMBRE.glb**, con su NOMBRE.tres al lado: se encuentra solo y no hay que tocar
# ningún guion. El que no tiene sigue con el marcador de su clase (marcadores3d.gd). Cómo se hace uno: arte/unidades/LEEME.md.
#
# Los archivos se leen todos al entrar en la partida, y la Tropa de cada uno se crea cuando aparece el primero, igual que en gente.gd.
# 7k-moderno. GPL-3.0-or-later.
class_name Unidades
extends Node3D

const CARPETA := "res://arte/unidades/"
## Los que no se dibujan de la medida en que se modelaron, para que entre ellos guarden la proporción de los dibujos del mapa de 1997
const TALLA := {&"thor": 1.22, &"gran_sanador": 0.92}

## UNIT_* de juego/include/OUNITRES.h (UNIDAD_TIPO en la foto) -> su nombre: el que tiene en el juego en español, en minúscula, sin tildes y con _ en lugar
## de espacios. Es la única lista: arte/unidades/original.py la lee de acá, y «./sk probar unidades» revisa que diga lo mismo que el juego. La gente, en gente.gd
const NOMBRES := {8: "caravana",
		9: "catapulta", 10: "balista", 11: "lanzallamas", 12: "canon", 13: "puercoespin", 44: "unicornio",
		14: "mercante", 15: "transporte", 16: "carabela", 17: "galeon",
		18: "dragon", 19: "jing_nung", 20: "gran_sanador", 21: "thor", 22: "fenix", 23: "kukulcan", 24: "dominamentes", 41: "isis", 42: "genio", 43: "unkulunkulu",
		25: "deezboanz", 26: "rattus", 27: "broosken", 28: "haubudam", 29: "pfith", 30: "rokken", 31: "doink", 32: "wyrm", 33: "droog", 34: "ick", 35: "sauroid",
		36: "karrotten", 37: "holgh"}
const CAPACIDAD := 16                # para empezar: crece sola

var modelos := {}                    # nombre -> su .glb
var _tropas := {}                    # nombre -> Tropa, los que ya aparecieron
var _leidos: Array[Resource] = []    # mientras estén acá, load() los da al instante


func _ready() -> void:
	for archivo in ResourceLoader.list_directory(CARPETA):
		if archivo.ends_with(".glb"):
			modelos[archivo.get_basename()] = CARPETA + archivo
			_leidos.append(load(CARPETA + archivo))
			_leidos.append(load(CARPETA + archivo.get_basename() + ".tres"))
	# uno de cada sombreador, ahora: con ellos la placa conoce ya los de todos los demás, y no se frena la partida cuando aparece el primero
	var listos := {}
	for nombre: String in modelos:
		var suyo: Shader = (load(CARPETA + nombre + ".tres") as ShaderMaterial).shader if nombre in NOMBRES.values() and ResourceLoader.exists(CARPETA + nombre + ".tres") else null
		if suyo and not listos.has(suyo):
			listos[suyo] = true
			tropa(NOMBRES.find_key(nombre))


## La que dibuja a los de ese tipo (UNIDAD_TIPO); null si todavía no hay modelo: va el marcador.
func tropa(tipo: int) -> Tropa:
	var nombre: String = NOMBRES.get(tipo, "")
	if not _tropas.has(nombre) and modelos.has(nombre):
		var t := Tropa.new()
		t.name = nombre
		add_child(t)                 # antes de preparar: fuera del árbol la animación queda en una sola pose
		t.add_to_group("tropa")
		t.preparar(modelos[nombre], CAPACIDAD)
		t.en_terreno(true)
		_tropas[nombre] = t
	return _tropas.get(nombre)


## A qué altura le queda la barra de vida sin taparlo, o 0 si no tiene modelo.
func alto(tipo: int) -> float:
	var t: Tropa = _tropas.get(NOMBRES.get(tipo, ""))
	return t.alto * TALLA.get(t.name, 1.0) + 0.1 if t else 0.0


func todas() -> Array:
	return _tropas.values()
