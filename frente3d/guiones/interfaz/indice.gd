# Lo que hay en la última foto de la partida, buscable. La interfaz recuerda las cosas por su id, que no cambia; las órdenes y las
# consultas van con el recno, que se busca acá cada vez. GPL-3.0-or-later. Parte de 7k-moderno.
class_name IndiceInterfaz
extends RefCounted

# En los cuatro registros, los dos primeros campos son id y recno
const LARGOS := {"u": Simulacion.UNIDAD_CAMPOS, "e": Simulacion.EDIFICIO_CAMPOS, "p": Simulacion.PUEBLO_CAMPOS, "s": Simulacion.SITIO_CAMPOS}

var unidades := PackedInt32Array()
var edificios := PackedInt32Array()
var pueblos := PackedInt32Array()
var sitios := PackedInt32Array()
var reinos := PackedInt32Array()
var jugador := 0
var lecturas := 0              # cuántas hubo: para saber si lo que se sacó de acá todavía vale
var propio := -1               # la fila del reino del jugador, o -1

var _fila := {}                # id -> dónde empieza su registro
var _clase := {}               # id -> "u", "e", "p" o "s"
var _por_recno := {}           # "u12" -> id. Se arma recién cuando alguien lo pide: en casi todas las fotos, nadie
var _reino := {}               # recno -> fila


func leer(sim: Simulacion) -> void:
	lecturas += 1
	unidades = sim.unidades()
	edificios = sim.edificios()
	pueblos = sim.pueblos()
	sitios = sim.sitios()
	reinos = sim.reinos()
	_fila.clear()
	_clase.clear()
	_por_recno.clear()
	_reino.clear()
	for que: String in LARGOS:
		var f := filas(que)
		for i in range(0, f.size(), LARGOS[que]):
			_fila[f[i]] = i
			_clase[f[i]] = que
	propio = -1
	jugador = 0
	for i in range(0, reinos.size(), Simulacion.REINO_CAMPOS):
		_reino[reinos[i + Simulacion.REINO_RECNO]] = i
		if reinos[i + Simulacion.REINO_PROPIO]:
			propio = i
			jugador = reinos[i + Simulacion.REINO_RECNO]


func esta(id: int) -> bool:
	return _fila.has(id)


func clase(id: int) -> String:
	return _clase.get(id, "")


func fila(id: int) -> int:
	return _fila[id]


func filas(que: String) -> PackedInt32Array:
	match que:
		"u": return unidades
		"e": return edificios
		"p": return pueblos
	return sitios


func recno(id: int) -> int:
	return filas(_clase[id])[_fila[id] + 1] if _fila.has(id) else 0


func id_de(que: String, cual: int) -> int:
	if _por_recno.is_empty():
		for clase_: String in LARGOS:
			var f := filas(clase_)
			for i in range(0, f.size(), LARGOS[clase_]):
				_por_recno[clase_ + str(f[i + 1])] = f[i]
	return _por_recno.get(que + str(cual), 0)


func recnos(ids: Array[int]) -> PackedInt32Array:
	var r := PackedInt32Array()
	for id in ids:
		if _fila.has(id):
			r.append(recno(id))
	return r


## De qué reino se ve esa cosa: 0 si es independiente.
func reino_de(id: int) -> int:
	var i: int = _fila[id]
	match _clase[id]:
		"u": return unidades[i + Simulacion.UNIDAD_REINO]
		"e": return edificios[i + Simulacion.EDIFICIO_REINO]
		"p": return pueblos[i + Simulacion.PUEBLO_REINO]
	return 0


func es_propio(id: int) -> bool:
	var i: int = _fila[id]
	match _clase[id]:
		"u": return unidades[i + Simulacion.UNIDAD_PROPIA] == 1
		"e": return edificios[i + Simulacion.EDIFICIO_PROPIO] == 1
		"p": return pueblos[i + Simulacion.PUEBLO_PROPIO] == 1
	return false


func hay_reino(cual: int) -> bool:
	return _reino.has(cual)


func reino(cual: int, campo: int) -> int:
	return reinos[_reino[cual] + campo] if _reino.has(cual) else 0


func color(cual: int) -> Color:
	return Reino.COLORES[reino(cual, Simulacion.REINO_ESQUEMA)] if _reino.has(cual) else Reino.COLORES[0]


## La planta de un pueblo o un edificio, en casilleros.
func huella(id: int) -> Rect2i:
	var f := filas(_clase[id])
	var i: int = _fila[id]
	match _clase[id]:
		"e": return Rect2i(f[i + Simulacion.EDIFICIO_X1], f[i + Simulacion.EDIFICIO_Y1], f[i + Simulacion.EDIFICIO_X2] - f[i + Simulacion.EDIFICIO_X1] + 1, f[i + Simulacion.EDIFICIO_Y2] - f[i + Simulacion.EDIFICIO_Y1] + 1)
		"p": return Rect2i(f[i + Simulacion.PUEBLO_X1], f[i + Simulacion.PUEBLO_Y1], f[i + Simulacion.PUEBLO_X2] - f[i + Simulacion.PUEBLO_X1] + 1, f[i + Simulacion.PUEBLO_Y2] - f[i + Simulacion.PUEBLO_Y1] + 1)
		"s": return Rect2i(f[i + Simulacion.SITIO_X], f[i + Simulacion.SITIO_Y], 1, 1)
	return Rect2i(f[i + Simulacion.UNIDAD_OCUPA_X] / 32, f[i + Simulacion.UNIDAD_OCUPA_Y] / 32, 1, 1)      # vienen en píxeles del 2D
