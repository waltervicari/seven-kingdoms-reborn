# Hasta dónde llega una persona en la pantalla, con lo que lleve en la cabeza: la insignia y la barra de vida van justo encima, sea una corona, un penacho o
# un turbante, y se mire de donde se mire. Sale de la malla: son los puntos que se mueven con la cabeza, y lo que asoma detrás. Las armas no cuentan: se levantan y se bajan.
#
# Se mide hacia arriba de la pantalla y no del mundo: desde lo alto, lo que asoma más arriba en la pantalla es el borde de atrás del sombrero.
# Lo que se hace en cada cuadro está también en rust/src/marcas.rs: lo que se cambie acá se cambia allá.
# Sólo lee de Tropa, de Gestos y de Entidades3D. GPL-3.0-or-later. Parte de 7k-moderno.
class_name CoronillaInterfaz
extends RefCounted

const CABEZA := "cabeza"
const PECHO := "pecho"
const OJOS := 0.86             # la gente mide entre 1 y 1,2 con lo que lleva puesto
const RUMBOS := 16             # con cuántas direcciones se eligen los puntos que cuentan, a tres alturas
const MUCHAS := 4              # nuevas a la vez: es una partida que empieza
const AL_ANDAR := 0.032        # lo que adelanta la cabeza al caminar: así la marca no tiene que hamacarse con cada paso
const VUELTAS := 16            # de una persona cualquiera, desde cuántos lados se la mira distinto

var _puntas := {}              # Tropa -> los puntos de la cabeza que pueden ser el más alto, en la pose de modelado
var _de_cada := {}             # y los mismos, por hueso
var _parada := {}              # Tropa -> de cada vuelta, el que queda más alto en la pantalla con esta cámara
var _leyo := -1                # en qué cuadro se leyó la última
var _arriba := Vector3.ZERO
var _adelante := Vector3.ZERO
var _ojo := Vector3.ZERO


## Antes de preguntar, en cada cuadro.
func mirar(camara: Camera3D) -> void:
	var b := camara.global_basis
	_ojo = camara.global_position
	if b.y.distance_squared_to(_arriba) > 1e-7:
		_parada.clear()
	_arriba = b.y
	_adelante = -b.z


## Si ya puede contestar por ésta. Leer una malla frena a la placa (hasta 15 ms con la PC cargada). Al empezar una partida se leen todas las de esa partida, que es
## cuando no se nota; después, si aparece alguien que no estaba, una por cuadro.
func sabe(s: Entidades3D.Ser, todos: Dictionary) -> bool:
	if s == null or s.tropa == null or s.gesto == null or s.gesto.de != s.tropa:
		return false
	if not _puntas.has(s.tropa):
		if _leyo == Engine.get_process_frames():
			return false
		_leyo = Engine.get_process_frames()
		puntas(s.tropa)
		var faltan := {}
		for otro: Entidades3D.Ser in todos.values():
			if otro.tropa and not _puntas.has(otro.tropa):
				faltan[otro.tropa] = true
		if faltan.size() >= MUCHAS:
			for t: Tropa in faltan:
				puntas(t)
	return true


## Hacia dónde se sube en la pantalla desde ese lugar: con la perspectiva, en el borde de abajo se mira más desde arriba que en el de arriba.
func hacia_arriba(lugar: Vector3) -> Vector3:
	var va := lugar - _ojo
	return _arriba - _adelante * (_arriba.dot(va) / _adelante.dot(va))


## Desde sus pies, el punto que queda más alto en la pantalla, parada. No se mueve mientras camina.
func parada(s: Entidades3D.Ser) -> Vector3:
	var suyas: Array = _parada.get_or_add(s.tropa, [])
	if suyas.is_empty():
		suyas.resize(VUELTAS)
	var k := posmod(roundi(s.gesto.rumbo / TAU * VUELTAS), VUELTAS)
	if suyas[k] == null:
		suyas[k] = _la_mas_alta(s.tropa, _arriba, TAU * k / VUELTAS) + _arriba * AL_ANDAR
	return suyas[k] * s.gesto._talla


## Lo mismo, justo para donde mira y desde donde se la ve: para el rey y el general, que llevan tocados anchos.
func mirando(s: Entidades3D.Ser, arriba: Vector3) -> Vector3:
	return _la_mas_alta(s.tropa, arriba, s.gesto.rumbo) * s.gesto._talla


func _la_mas_alta(t: Tropa, arriba: Vector3, rumbo: float) -> Vector3:
	var d := arriba.rotated(Vector3.UP, -rumbo)
	var va := -INF
	var r := Vector3.ZERO
	for q: Vector3 in puntas(t):
		var x := d.dot(q)
		if x > va:
			va = x
			r = q
	return r.rotated(Vector3.UP, rumbo)


## Cuánto sube, a lo largo de "arriba", en la pose en que está ahora: el que se echa adelante para pegar saca la cabeza de su lugar, y levanta el carcaj.
func ahora(s: Entidades3D.Ser, arriba: Vector3) -> float:
	var t := s.tropa
	var g := s.gesto
	if not t.clips.has(g._clip):
		return 0.0
	puntas(t)
	var img: Image = t._movimientos.huesos
	var y := clampi(int(t.fila(g._clip, g._t) + 0.5), 0, img.get_height() - 1)
	var d := arriba.rotated(Vector3.UP, -g.rumbo)
	var va := 0.0
	var suyos: Dictionary = _de_cada[t]
	for hueso: String in suyos:
		var k: int = t._modelo.columnas.get(hueso, 0) * 3
		var q := Vector3.ZERO
		var medio := 0.0
		for e in 3:                                # d por la matriz del hueso: así se gira una vez la cámara y no cada punto
			var c := img.get_pixel(k + e, y)
			q += Vector3(c.r, c.g, c.b) * d[e]
			medio += c.a * d[e]
		for p: Vector3 in suyos[hueso]:
			va = maxf(va, medio + q.dot(p))
	return va * g._talla


## Los que pueden ser el más alto, en la pose de modelado.
func puntas(t: Tropa) -> PackedVector3Array:
	if not _puntas.has(t):
		var r := PackedVector3Array()
		_de_cada[t] = {}
		var hay := _de_la_cabeza(t)
		for hueso: String in hay:
			_de_cada[t][hueso] = _elegir(hay[hueso])
			r.append_array(_de_cada[t][hueso])
		_puntas[t] = r
	return _puntas[t]


## De quiénes ya se leyó, y lo leído por hueso: se lo pasa a Rust marcas_rapido.gd.
func leidas() -> Array:
	return _puntas.keys().filter(is_instance_valid)


func cuantas() -> int:
	return _puntas.size()


func de_cada(t: Tropa) -> Dictionary:
	return _de_cada[t]


# hueso -> los puntos de la malla que lo siguen más que a ningún otro: los de la cabeza, con el pelo suelto y los penachos, que cuelgan de ella; y los del
# pecho que le llegan a la altura de los ojos: un carcaj, un estandarte a la espalda
static func _de_la_cabeza(t: Tropa) -> Dictionary:
	var columnas: Dictionary = t._modelo.columnas
	var de := {columnas.get(CABEZA, -1): CABEZA, columnas.get("pelo", -1): CABEZA, columnas.get(PECHO, -1): PECHO}
	var r := {}
	var malla: Mesh = (t._juego if t._juego else t._cerca).multimesh.mesh
	for s in malla.get_surface_count():
		var a := malla.surface_get_arrays(s)
		var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var h: PackedByteArray = a[Mesh.ARRAY_CUSTOM0]      # los cuatro huesos de cada punto, el que más pesa primero: HornearTropa
		for k in v.size():
			var suyo: String = de.get(h[k * 4], "")
			if suyo == CABEZA or suyo == PECHO and v[k].y > OJOS:
				if not r.has(suyo):
					r[suyo] = PackedVector3Array()
				r[suyo].append(v[k])
	return r if r else {CABEZA: PackedVector3Array([Vector3(0.0, t.alto, 0.0)])}


static func _elegir(todos: PackedVector3Array) -> PackedVector3Array:
	var r := {}
	var hacia := PackedVector3Array([Vector3.UP])
	for alto: float in [0.25, 0.8, 1.8]:
		for k in RUMBOS:
			hacia.append(Vector3(cos(TAU * k / RUMBOS), alto, sin(TAU * k / RUMBOS)).normalized())
	for d in hacia:
		var mejor := todos[0]
		var va := -INF
		for p in todos:
			var x := d.dot(p)
			if x > va:
				va = x
				mejor = p
		r[mejor] = true
	return PackedVector3Array(r.keys())
