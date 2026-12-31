# La gente de las diez etnias: qué aspecto le toca a cada persona, y la Tropa que lo dibuja.
#
# Cada etnia es un .glb con ocho aspectos (arte/gente/etnias/*.py) y todas comparten movimientos.glb. La Tropa de una etnia y un aspecto se
# crea recién cuando aparece alguien así; los archivos se leen todos al entrar en la partida, que son una décima de segundo, para que después
# nada se frene. No con load_threaded_request: las texturas de un material leído así dejan objetos sin soltar al salir (Godot 4.8).
#
# Lo que el 2D oculta sigue oculto: la foto trae el oficio en 0 cuando no se puede saber (foto.cpp), y sin oficio cualquiera es un aldeano.
# Un espía se ve como lo que finge ser, también para su dueño : el soldado sobornado, como soldado; el entrenado para espiar, como
# aldeano. Que es espía lo dicen el ícono sobre la cabeza y el panel, que los ve sólo su dueño.
#
# 7k-moderno. GPL-3.0-or-later.
class_name Gente
extends Node3D

## Por raza (race_id): el archivo de cada una en res://arte/gente
const ETNIAS: Array[String] = ["", "normanda", "maya", "griega", "vikinga", "persa", "china", "japonesa", "egipcia", "mogola", "zulu"]
const ASPECTOS: Array[String] = ["soldado", "general", "rey", "aldeano", "constructor", "minero", "obrero", "cientifico"]
const DE_OFICIO := {1: "constructor", 2: "soldado", 3: "minero", 4: "obrero", 5: "cientifico"}      # SKILL_*; el 6, espiar, no: ver aspecto()
## Con cuál de sus ataques (UNIDAD_ATAQUE, desde 0) tira cada raza: los que en UNITATTK llegan a más de un casillero
const TIRAN := {1: [1], 5: [1], 6: [1], 8: [1, 2], 10: [1]}
const CARPETA := "res://arte/gente/"
## Las realistas (arte/personas). Mientras se hacen conviven: si una etnia ya tiene ahí el aspecto que toca, va ése; si no, el de siempre
const PERSONAS := "res://arte/personas/"
const MOVIMIENTOS := CARPETA + "movimientos.glb"
const SOLDADO_NORMANDO := "res://arte/normandos/soldado.glb"      # el primero que hubo: es más detallado y trae sus propios movimientos
const CAPACIDAD := 16                # para empezar: crece sola

var tropas := {}                     # raza * 100 + aspecto -> Tropa
var _comunes := {}                   # archivo -> lo que comparten sus tropas
var _leidos: Array[Resource] = []    # mientras estén acá, load() los da al instante


func _ready() -> void:
	for e in ETNIAS.slice(1):
		_leer(PERSONAS + e + ".glb")
		_leer(PERSONAS + e + ".json")
		_leer(CARPETA + e + ".glb")
		_leer(CARPETA + e + ".tres")
	_leer(MOVIMIENTOS)
	# estos dos, ahora: el soldado normando es el único que se prepara al abrirlo, y con el otro la placa conoce ya el sombreador de todos los demás
	tropa(1, 0)
	tropa(1, 3)


func _leer(archivo: String) -> void:
	if ResourceLoader.exists(archivo):
		_leidos.append(load(archivo))


## Cuál de los ocho, según una fila de Simulacion.unidades() que empieza en f.
static func aspecto(u: PackedInt32Array, f: int) -> int:
	return cargo(u[f + Simulacion.UNIDAD_RANGO], u[f + Simulacion.UNIDAD_OFICIO])


## El mismo, para quien no está en el mapa: el que trabaja adentro, va a bordo o espera en una posada. De acá salen el modelo y la miniatura del panel, así que siempre coinciden:
## la de un espía es la de lo que finge ser.
static func cargo(rango: int, oficio: int) -> int:
	return rango if rango in [1, 2] else ASPECTOS.find(DE_OFICIO.get(oficio, "aldeano"))


static func tira(raza: int, ataque: int) -> bool:
	return ataque in TIRAN.get(raza, [])


## Si ese aspecto ya está hecho entre las personas realistas.
static func realista(raza: int, cual: int) -> bool:
	var f := PERSONAS + (ETNIAS[raza] if raza < ETNIAS.size() else "") + ".json"
	return ResourceLoader.exists(f) and (load(f) as JSON).data.aspectos.has(ASPECTOS[cual])


## La que dibuja a los de esa raza y aspecto; null si no hay modelo (va el marcador). vieja: la de antes, aunque ya esté la nueva (para compararlas).
func tropa(raza: int, cual: int, vieja := false) -> Tropa:
	var clave := raza * 100 + cual + (10000 if vieja else 0)
	if tropas.has(clave):
		return tropas[clave]
	if not vieja and realista(raza, cual):
		var nueva := PERSONAS + ETNIAS[raza] + ".glb"
		var c: Dictionary = _comunes.get_or_add(nueva, {})
		if not c:
			c.movimientos = _movimientos(PERSONAS + "movimientos.glb")
		tropas[clave] = _nueva(nueva, cual, c)
		return tropas[clave]
	var archivo := SOLDADO_NORMANDO if raza == 1 and cual == 0 else CARPETA + (ETNIAS[raza] if raza < ETNIAS.size() else "") + ".glb"
	var t: Tropa
	if ResourceLoader.exists(archivo):
		var comun: Dictionary = _comunes.get_or_add(archivo, {})
		if not comun and archivo != SOLDADO_NORMANDO:
			comun.movimientos = _movimientos()
		t = _nueva(archivo, cual, comun)
	tropas[clave] = t
	return t


func _nueva(archivo: String, cual: int, comun: Dictionary) -> Tropa:
	var t := Tropa.new()
	t.name = archivo.get_file().get_basename() + "_" + ASPECTOS[cual]
	add_child(t)
	t.add_to_group("tropa")
	t.preparar(archivo, CAPACIDAD, "" if archivo == SOLDADO_NORMANDO else ASPECTOS[cual], comun)
	t.en_terreno(true)
	return t


func _movimientos(de := MOVIMIENTOS) -> Dictionary:
	if not _comunes.has(de):
		var n: Node = (load(de) as PackedScene).instantiate()
		var m: Dictionary = n.get_meta("tropa") if n.has_meta("tropa") else HornearTropa.modelo(n)
		_comunes[de] = {"clips": m.clips, "huesos": m.huesos}
		n.free()
	return _comunes[de]


func todas() -> Array[Tropa]:
	var r: Array[Tropa] = []
	for t: Tropa in tropas.values():
		if t:
			r.append(t)
	return r
