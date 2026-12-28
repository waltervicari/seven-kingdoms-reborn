# La mercadería apilada afuera de la mina, la fábrica y el mercado, contra las reglas del 2D. Cuántos bultos entran y dónde va cada uno lo saca ./sk del
# código del juego (OFIRMDRW.cpp, OF_MARKIF.cpp y OFIRM.h) y lo pasa en --reglas=ARCHIVO; qué hay en cada edificio, de la foto; y lo que se ve, de los
# nodos que están en la escena. Los bloques se prueban como están y los que tienen modelo, con el edificio de ejemplo (--ejemplo).
# La llama comprobar3d.gd con --prueba=mercaderia. GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

const FABRICA := 2
const MERCADO := 4
const MINA := 6

var p: Partida3D
var falla: Callable
var _reglas := {}


func _init(partida: Partida3D, avisa: Callable) -> void:
	p = partida
	falla = avisa


func correr() -> Dictionary:
	var de: Variant = JSON.parse_string(FileAccess.get_file_as_string(p.argumentos.get("reglas", "")))
	if not de is Dictionary:
		return {"error": "faltan las reglas en --reglas=" + p.argumentos.get("reglas", "")}
	_reglas = de
	if p.argumentos.has("ejemplo"):
		load("res://guiones/probar_edificios.gd").con_ejemplo(p)
	var r := {"minas": 0, "fabricas": 0, "mercados": 0, "de_a_uno": 0, "llenas": 0, "de_varias": 0, "con_hueco": 0, "calladas": 0, "cambios": 0, "bultos": {}}
	var antes := {}                      # id -> [su nodo o su letrero, los bultos que tenía]
	_todos(r, antes, true)
	for k in int(p.argumentos.get("pasos", "3000")):
		if not p.sigue:
			break
		p._paso()
		p._mostrar_foto(1.0 / 12.0)
		_todos(r, antes, k % 100 == 0)
	_a_mano(r)
	# si no pasó, no se probó nada
	for que: String in p.argumentos.get("exige", "minas,fabricas,mercados,de_a_uno,llenas,de_varias,con_hueco,cambios").split(","):
		if not r[que]:
			falla.call("no se vio: " + que)
	r.bultos = r.bultos.keys()
	return r


# Quién tiene que tener y quién no, siempre; cuánta y dónde está cada bulto, cuando cambia y cada cien pasos
func _todos(r: Dictionary, antes: Dictionary, a_fondo: bool) -> void:
	var f := p.sim.edificios()
	for i in range(0, f.size(), Simulacion.EDIFICIO_CAMPOS):
		var tipo := f[i + Simulacion.EDIFICIO_TIPO]
		var quiere := _del_2d(f, i, r)
		var o: Dictionary = p.entidades._obras[f[i]]
		var hay: Node3D = o.get("mercaderia")
		if quiere.is_empty():
			if hay and hay.get_children().any(func(n: Node3D) -> bool: return n.visible):
				falla.call("el edificio %d, de tipo %d, muestra mercadería y en el 2D no" % [f[i], tipo])
			continue
		r[{MINA: "minas", FABRICA: "fabricas", MERCADO: "mercados"}[tipo]] += 1
		if hay == null:
			falla.call("el edificio %d, de tipo %d, no muestra su mercadería" % [f[i], tipo])
			continue
		if a_fondo or not antes.has(f[i]) or antes[f[i]][1] != quiere:
			_uno(f, i, quiere, o, hay)
		# que los bultos cambien no rehace el edificio
		var suyo: Object = o.nodo if o.nodo else o.letrero
		var es_otro: bool = antes.has(f[i]) and antes[f[i]][0] != suyo.get_instance_id()
		if antes.has(f[i]) and antes[f[i]][1] != quiere:
			r.cambios += 1
			if es_otro and antes[f[i]][2] == f[i + Simulacion.EDIFICIO_REINO]:
				falla.call("al cambiar la mercadería se hizo de nuevo el edificio %d" % f[i])
		antes[f[i]] = [suyo.get_instance_id(), quiere, f[i + Simulacion.EDIFICIO_REINO]]


# Lo que una partida no junta siempre: un mercado con el primer lugar vacío, que se llena y se vacía de a un bulto. Se le cambia la fila de la foto
func _a_mano(r: Dictionary) -> void:
	var f := p.sim.edificios()
	for i in range(0, f.size(), Simulacion.EDIFICIO_CAMPOS):
		if f[i + Simulacion.EDIFICIO_TIPO] != MERCADO or f[i + Simulacion.EDIFICIO_EN_OBRA]:
			continue
		var fila := f.slice(i, i + Simulacion.EDIFICIO_CAMPOS)
		var o: Dictionary = p.entidades._obras[fila[0]]
		var entra := fila[Simulacion.EDIFICIO_PILA_MAX]
		for cuanto: int in [0, 1, entra / 9, entra / 2, entra - 1, entra, 0]:
			for que: Array in [[0, 0, 12, cuanto, 3, entra], [0, 0, 0, 0, 1, cuanto], [2, cuanto, 0, 0, 13, 0]]:
				for k in 6:
					fila[Simulacion.EDIFICIO_PILA1 + k] = que[k]
				p.entidades._apilar(o, fila, 0)
				_uno(fila, 0, _del_2d(fila, 0, r), o, o.mercaderia)
		p.entidades._apilar(o, f, i)
		return


# Lo que dibuja el juego original: una lista de [bulto, cuántos, en qué lugar del mercado]. Está escrito como FirmMine::draw, FirmFactory::draw y
# FirmMarket::draw, y no como lo hace mercaderia3d.gd
func _del_2d(f: PackedInt32Array, i: int, r: Dictionary) -> Array:
	var tipo := f[i + Simulacion.EDIFICIO_TIPO]
	if not tipo in [MINA, FABRICA, MERCADO] or f[i + Simulacion.EDIFICIO_EN_OBRA]:
		return []
	if tipo != MERCADO and f[i + Simulacion.EDIFICIO_TRABAJADORES] < 0:      # should_show_info() da 0: el 2D tampoco muestra cuántos trabajan
		r.calladas += 1
		return []
	var lista := []
	var lugar := 0
	var hueco := false
	for n in 3:
		var que := f[i + Simulacion.EDIFICIO_PILA1 + n * 2]
		if que == 0:
			hueco = true
			continue
		r.con_hueco += int(hueco)
		var cuantos: int = int(_reglas.bultos) * f[i + Simulacion.EDIFICIO_PILA1 + n * 2 + 1] / f[i + Simulacion.EDIFICIO_PILA_MAX]
		cuantos = maxi(1, cuantos)
		lista.append([que, cuantos, lugar])
		lugar += 1
		r.de_a_uno += int(cuantos == 1)
		r.llenas += int(cuantos == _reglas.bultos)
		r.bultos[que] = true
	r.de_varias += int(lista.size() > 1)
	return lista


func _uno(f: PackedInt32Array, i: int, quiere: Array, o: Dictionary, hay: Node3D) -> void:
	var en_mercado := f[i + Simulacion.EDIFICIO_TIPO] == MERCADO
	var mal := func(que: String) -> void: falla.call("el edificio %d, de tipo %d: %s" % [f[i], f[i + Simulacion.EDIFICIO_TIPO], que])
	var esquina := Vector2(f[i + Simulacion.EDIFICIO_X1], f[i + Simulacion.EDIFICIO_Y1]) - Vector2.ONE * Mapa3D.MITAD
	var pilas := hay.get_children().filter(func(n: Node3D) -> bool: return n.visible)
	if pilas.size() != quiere.size():
		mal.call("muestra %d pilas, y en el 2D son %d" % [pilas.size(), quiere.size()])
		return
	for n in pilas.size():
		var pila: MultiMeshInstance3D = pilas[n]
		var mm := pila.multimesh
		if mm.visible_instance_count != quiere[n][1]:
			mal.call("la pila %d tiene %d bultos, y en el 2D son %d" % [n + 1, mm.visible_instance_count, quiere[n][1]])
		if mm.mesh != Mercaderia3D.malla(quiere[n][0]):
			mal.call("la pila %d no es de lo que tiene, que es %d" % [n + 1, quiere[n][0]])
		for k in mm.visible_instance_count:
			var t := pila.global_transform * mm.get_instance_transform(k)
			# el dibujo mide 10 x 10 píxeles, a 32 por casillero: el medio del bulto cae adentro. Todos van en el suelo, también en la mina y la fábrica: lo que
			# en el 2D está más arriba en la pantalla, acá está más atrás
			var px: Array = _reglas.mercado[k] if en_mercado else _reglas.pila[k]
			var de: Array = _reglas.secciones[quiere[n][2]] if en_mercado else [0, 0]
			var va := (Vector2(t.origin.x, t.origin.z) - esquina) * 32.0 - Vector2(px[0] + de[0], px[1] + de[1])
			if not Rect2(2, 2, 6, 6).has_point(va):
				mal.call("el bulto %d de la pila %d está a %s píxeles de la esquina de su dibujo" % [k + 1, n + 1, va])
			var abajo := _donde_apoya(o, t.origin)
			if absf(t.origin.y - abajo) > 0.03:
				mal.call("el bulto %d de la pila %d %s %.2f" % [k + 1, n + 1, "flota" if t.origin.y > abajo else "se hunde", absf(t.origin.y - abajo)])


# El suelo, o lo más alto del bloque de yeso que haya justo ahí: se lee de las cajas que están en la escena
func _donde_apoya(o: Dictionary, donde: Vector3) -> float:
	if o.nodo:
		return p.mapa.altura(donde.x, donde.z)
	var y := -9.0
	for forma: String in ["bloque", "franja"]:
		if not p.entidades._fijos._nodos.has(forma):
			continue
		var mm: MultiMesh = p.entidades._fijos._nodos[forma].multimesh
		var b := mm.buffer
		for k in mm.visible_instance_count:
			var j := k * Marcadores3D.POR_UNO
			if absf(donde.x - b[j + 3]) < b[j] / 2.0 and absf(donde.z - b[j + 11]) < b[j + 10] / 2.0:
				y = maxf(y, b[j + 7] + b[j + 5])
	return y
