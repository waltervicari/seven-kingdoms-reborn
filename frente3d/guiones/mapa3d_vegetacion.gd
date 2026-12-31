# Lo que crece y lo que está tirado sobre el mapa de una partida: los árboles de la simulación, uno por uno y en su
# lugar, las rocas, los sitios de mineral, y el adorno chico que siembra Relieve (flores, cantos, helechos, juncos).
# Las mallas, los materiales y el pasto son los de la propuesta (vegetacion.gd): esto cambia de dónde salen los lugares.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name Mapa3DVegetacion
extends Vegetacion

const EN_UN_PUEBLO := 0.5        # el tamaño de una planta de pueblo, al lado del mismo árbol en el monte
const ADORNO_HASTA := 44.0       # más lejos que esto no se siembra; en otros niveles de calidad, más cerca o más lejos: _adorno_hasta()
# Lo sembrado en los campos arados se ve desde cualquier distancia: si no, de dos campos iguales a la vista uno tenía plantas y el otro no
const CULTIVOS := ["mies", "brote"]
const CULTIVO_HASTA := 96.0
const MARCAN := ["arbusto", "piedra", "mato"]      # de lo que se siembra, lo que va sólo donde no se pasa: en ningún nivel hay menos, ni se deja de ver antes
const ESTIRON := 1.5             # segundos: los árboles tienen cuatro tamaños, y pasan del uno al otro cada tanto
# Los adornos sueltos del mapa caen en cualquier prado: plantas de prado y a su tamaño, el de Relieve::decorado(). El helecho, sólo a la sombra
const EN_EL_PRADO := {"flor": Vector2(0.7, 1.3), "llanten": Vector2(0.70, 1.20), "mata": Vector2(0.50, 1.05), "cardo": Vector2(0.75, 1.10), "canto": Vector2(0.8, 1.4),
		"espiga": Vector2(0.65, 1.15), "hueso": Vector2(0.85, 1.15)}
const SUELTOS: Array[Array] = [["flor", "llanten", "mata", "flor", "cardo", "canto"], ["mata", "espiga", "canto", "mata", "canto", "espiga"], ["mata", "canto", "hueso", "mata", "cardo", "canto"]]      # por terreno
# Lo que siembra Relieve, en los otros dos terrenos: qué va en lugar de cada cosa, o nada. Bajo la nieve no hay flores ni hojas verdes; en el árido, sólo lo que aguanta
const EN_LUGAR_DE: Array[Dictionary] = [{},
	{"helecho": "", "flor": "", "ortiga": "", "llanten": "", "cardo": "", "nenufar": "", "brote": "", "mies": ""},
	{"arbusto": "mato", "helecho": "", "flor": "", "ortiga": "", "llanten": "", "nenufar": ""}]
const VARIA := {1: Vector2(0.92, 1.08), 2: Vector2(0.72, 1.20), 3: Vector2(0.85, 1.12)}      # cuánto cambia de tamaño un árbol del de al lado. En el nevado son todos abetos
const DE_POCA_SOMBRA := ["arbusto", "tronco", "tocon", "mato", "cardon", "seco"]

# Qué árbol va en lugar de cada dibujo del original (PLANTBM1.RES a 3): por juego de terreno, [primer dibujo, árbol,
# tono, escala de cada tamaño]. Los nombres de las tablas de 1998 engañan ("CTUS" es un árbol de copa): se miró el dibujo.
# El tono puede ser uno por tamaño. En el normal hay tres modelos: palmeras, cactus y árboles secos no tienen todavía. En el nevado son todos abetos, como en
# el original, y la nieve la traen en su lámina de hojas.
const COPA := [0.62, 0.80, 0.95, 1.12]
const ESPECIES := {
	1: [
		[1, "roble", 0.75, COPA], [5, "roble", 0.05, COPA], [9, "roble", 0.40, COPA], [13, "roble", 0.55, COPA], [16, "roble", 0.25, COPA],
		[18, "roble", 0.65, COPA], [20, "roble", 0.30, COPA], [24, "abedul", 0.15, COPA], [28, "abedul", 1.0, COPA], [32, "abedul", 0.80, COPA],
		[36, "abeto", 0.45, [0.50, 0.65, 0.80, 0.95]], [40, "abeto", 0.10, [0.60, 0.75, 0.95, 1.10]], [44, "roble", 0.45, [0.70, 0.85, 1.05, 1.25]], [48, "abedul", 0.5, COPA],
	],
	2: [
		[1, "abeto", 0.05, COPA], [5, "abeto", 0.80, COPA], [9, "arbusto", 0.4, [0.5, 0.6, 0.8, 0.9]], [13, "abeto", 0.55, COPA],
		[17, "abeto", 0.10, COPA], [21, "abeto", 0.45, COPA], [25, "abeto", 0.25, [0.50, 0.65, 0.80, 0.95]],
	],
	3: [
		[1, "tocon", 0.5, [0.75, 0.95, 1.05, 1.25]], [5, "mato", 0.6, [0.80, 1.0, 1.15, 1.30]], [9, "cardon", 0.5, [0.80, 1.0, 1.15, 1.30]],
		[13, "acacia", 0.5, [0.70, 0.90, 1.05, 1.22]], [17, "seco", 0.5, [0.65, 0.85, 1.05, 1.25]], [21, "cipres", [0.05, 0.40, 0.70, 0.95], [0.85, 0.92, 1.0, 1.05]],
	],
}
# Un yacimiento: "mineral" son los bloques y "trozo" los pedazos sueltos de alrededor, con el número del bien: 1 arcilla, 2 cobre, 3 hierro. La arcilla y el
# cobre son peñascos de otro color; el hierro así parecía uno cualquiera, y tiene malla propia: una cresta de lajas (mena, en rocas.py)
const MINERALES := {1: Vector3(1.15, 0.50, 0.30), 2: Vector3(0.45, 0.95, 0.72), 3: Vector3(0.70, 0.68, 0.64)}
const HIERRO := 3
const ARCILLA_DEL_ARIDO := Vector3(0.62, 0.15, 0.08)      # más roja: la de siempre, sobre tierra seca, se veía rosada

var mapa: Mapa3D
## Las razas que ya tienen casas de verdad -> su Pueblo3D, que dice qué plantas lleva. Lo llena entidades3d.gd con las escenas que hay. A los demás, de
## yeso, no se les pone ninguna: les quedaría encima de la placa.
var con_casas := {}
var _juego := 1                  # juego de terreno de la partida
var _arboles := {}               # casillero -> [x, z, árbol, tono, escala, azar]
var _sombras := PackedFloat32Array()
var _su_sombra := {}             # casillero -> dónde está en _sombras
var _plantados := {}             # sector -> nodos de sus árboles
var _sueltos := {}               # sector -> nodos de rocas y sitios
var _que_sueltos := {}           # y qué lleva cada uno
var _adornos := {}               # sector -> nodos, o null si está vacío
var _cultivos := {}              # ídem, lo de los campos arados. Llega más lejos: donde hay adornos, está
var _tocados := {}               # sectores que hay que rehacer
var _movidos := {}               # y de esos, en los que cambió el suelo: en cuántos segundos (0, de una vez)
var _crecidos := {}              # ídem, en los que creció un árbol: si es sólo eso, y no algo que se acaba de descubrir
var _por_sembrar := {}           # los que ya están sembrados y hay que mirar de nuevo, y en cuántos segundos cambian
var _mudan: Array[Dictionary] = []      # lo que crece o se va de a poco: {nodos, de, a: renglones parejos, t, dura, donde, s}
var _desde_mudanza := 0.0
var _conocidas := {}             # las rocas y los sitios que ya se vieron: si vuelven a aparecer, es que se fue lo que tenían encima
var _camara := Vector3.ZERO
var _sueltos_antes := PackedInt32Array()
var _de_pueblos := {}            # sector -> las plantas de los pueblos que hay ahí
var _pueblos := {}               # id -> {huella, raza, filas: lo suyo de sim.lugares(), plantas: sector -> las suyas}. El que se vació sigue hasta que se va su ruina
var _fundados := {}              # ids de los que aparecieron donde ya se conocía el lugar: ver recien_fundado()
var _en_pueblos := {}            # de los tocados, donde cambió a la vista un pueblo: sus plantas se van y crecen a la par, aunque ahí cerca cambie otra cosa
var _lugares_antes := PackedInt32Array()
var _gentes_antes := PackedInt32Array()
var _variantes := {}             # de cada adorno, cuántas mallas distintas hay
var _de_cultivo := {}            # ídem, de lo que va en los campos
var _rapido: Object              # _que_sembrar() en Rust, si está
var _manda := false              # y es la que vale
var _tapado := PackedFloat32Array()      # x, z y radio de cada casa, huerta y bandera: ahí no se siembra


func _ready() -> void:
	_rapido = Rapido.pieza(&"CuentasMapa")
	_manda = _rapido != null and Rapido.elegido() == Rapido.RUST
	_leer_mallas()
	_pasto(Mapa3D.MITAD, 27.0, Mapa3D.MITAD)
	var cuanto: Array[float] = [Nivel3D.de("adorno")]
	Nivel3D.cambio.connect(func(_nivel: int) -> void:
		if cuanto[0] != Nivel3D.de("adorno"):      # lo sembrado se cambia de una: lo tapa el aviso del menú
			cuanto[0] = Nivel3D.de("adorno")
			for s: int in _cultivos:
				_por_sembrar[s] = 0.0)


func material_de_risco() -> Material:
	return _material("roca", "acantilado")


# ---------- lo que trae la simulación

func leer(sim: Simulacion) -> void:
	_juego = Mundos3D.actual
	Tropa.que_tapa(sim.capa(Simulacion.CAPA_COSAS))
	var nuevos := mapa.relieve.arboles_nuevos(sim.capa(Simulacion.CAPA_COSAS), sim.capa(Simulacion.CAPA_DATO))
	for i in range(0, nuevos.size(), 2):
		var c := nuevos[i]
		var x := c % Simulacion.MAPA
		var z := c / Simulacion.MAPA
		var s := z / Relieve.SECTOR_ROCA * Relieve.SECTORES_ROCA + x / Relieve.SECTOR_ROCA
		_crecidos[s] = _crecidos.get(s, true) and (_arboles.has(c) or mapa.relieve.conocido(Rect2i(x, z, 1, 1)))
		if nuevos[i + 1] >= 0:
			_arboles[c] = _arbol(x, z, nuevos[i + 1])
		else:
			_arboles.erase(c)
		_anotar_sombra(c)
		_tocados[s] = true
	# de las rocas y los sitios importa cuáles hay: el cuadro de animación y la reserva cambian a cada rato
	var r := sim.rocas()
	var t := sim.sitios()
	var hay := PackedInt32Array()
	for i in range(0, r.size(), Simulacion.ROCA_CAMPOS):
		hay.append(r[i + Simulacion.ROCA_ID])
	for i in range(0, t.size(), Simulacion.SITIO_CAMPOS):
		hay.append_array([t[i + Simulacion.SITIO_ID], t[i + Simulacion.SITIO_TAPADO]])
	if hay != _sueltos_antes:
		_sueltos_antes = hay
		_poner_sueltos(r, t)


func _arbol(x: int, z: int, dato: int) -> Array:
	var dibujo := dato >> 16 & 255
	var especie: Array = ESPECIES[_juego][0]
	for e in ESPECIES[_juego]:
		if dibujo >= e[0]:
			especie = e
	var talla := clampi(dibujo - especie[0], 0, 3)
	return [x + clampf((dato & 255) / 32.0, 0.1, 0.9), z + clampf((dato >> 8 & 255) / 32.0, 0.1, 0.9), especie[1], especie[2][talla] if especie[2] is Array else especie[2],
			especie[3][talla], _azar(x, z)]


## Las plantas de los pueblos. Las de uno que cambia a la vista se achican y crecen; en la niebla, y en el que se acaba de descubrir, están como son. Cuando se
## va el último, el pueblo queda como estaba, con sus plantas, sus senderos y su campo arado, hasta que termina de irse la ruina.
func leer_pueblos(sim: Simulacion) -> void:
	var l := sim.lugares()
	var p := sim.pueblos()
	var gentes := PackedInt32Array()       # si la mayoría pasa a ser de otra etnia, los lugares son los mismos y las plantas no
	for i in range(0, p.size(), Simulacion.PUEBLO_CAMPOS):
		gentes.append(p[i + Simulacion.PUEBLO_RAZA])
	if l == _lugares_antes and gentes == _gentes_antes and not _pueblos.values().any(func(q: Dictionary) -> bool: return q.vacio and not q.huella in mapa.quedan):
		return
	_gentes_antes = gentes
	var primera := _lugares_antes.is_empty()
	_lugares_antes = l
	_juego = Mundos3D.actual
	var son := {}
	for i in range(0, p.size(), Simulacion.PUEBLO_CAMPOS):
		var id := p[i + Simulacion.PUEBLO_ID]
		var era: Dictionary = _pueblos.get(id, {})
		var primero := p[i + Simulacion.PUEBLO_PRIMER_LUGAR] * Simulacion.LUGAR_CAMPOS
		var filas := l.slice(primero, primero + p[i + Simulacion.PUEBLO_LUGARES] * Simulacion.LUGAR_CAMPOS)
		var raza := p[i + Simulacion.PUEBLO_RAZA]
		if era and (raza == 0 or raza == era.raza and filas == era.filas):      # sin gente no es de ninguna raza; y en la foto que viene ya no está
			son[id] = era
			continue
		son[id] = {"huella": Rect2i(p[i + Simulacion.PUEBLO_X1], p[i + Simulacion.PUEBLO_Y1], 4, 4), "raza": raza, "filas": filas, "vacio": false,
				"plantas": _plantas_de(con_casas.get(raza), filas)}
		if not era and not primera and mapa.relieve.conocido(son[id].huella):      # el suelo todavía es el de la foto anterior
			_fundados[id] = true
	for id: int in _pueblos:
		if not son.has(id) and _pueblos[id].huella in mapa.quedan:
			son[id] = _pueblos[id]
			son[id].vacio = true
	var hay := {}
	var filas := PackedInt32Array()
	for q: Dictionary in son.values():
		filas.append_array(q.filas)
		for s: int in q.plantas:
			hay.get_or_add(s, []).append_array(q.plantas[s])
	_tapar(Pueblo3D.lo_que_tapa(filas))
	for s in _de_pueblos.keys() + hay.keys():
		if _de_pueblos.get(s) != hay.get(s):
			_tocados[s] = true
	var vista := sim.capa(Simulacion.CAPA_VISTA)
	for id: int in _pueblos.keys() + son.keys():
		var era: Dictionary = _pueblos.get(id, {})
		var es: Dictionary = son.get(id, {})
		if not is_same(era, es) and (era or _fundados.has(id)) and Entidades3D.alguno_se_ve(vista, era.huella if era else es.huella):
			for s: int in era.get("plantas", {}).keys() + es.get("plantas", {}).keys():
				if _tocados.has(s):
					_en_pueblos[s] = true
	_pueblos = son
	_de_pueblos = hay


## Ese pueblo terminó de poner sus casas: los árboles que van entre ellas, donde no queden adentro de ninguna.
func acomodar(id: int, puesto: Pueblo3D) -> void:
	var q: Dictionary = _pueblos.get(id, {})
	if q.is_empty() or q.vacio:
		return
	var eran: Dictionary = q.plantas
	q.plantas = _plantas_de(con_casas.get(q.raza), q.filas, puesto, Vector2(q.huella.position) + Vector2(2, 2))
	for s: int in eran.keys() + q.plantas.keys():
		if eran.get(s) == q.plantas.get(s):
			continue
		_tocados[s] = true
		_de_pueblos.erase(s)
		for otro: Dictionary in _pueblos.values():
			if otro.plantas.has(s):
				_de_pueblos.get_or_add(s, []).append_array(otro.plantas[s])


## Si ese pueblo lo acaban de fundar, y no es que recién se lo descubre. Se pregunta una sola vez.
func recien_fundado(id: int) -> bool:
	return _fundados.erase(id)


## De qué gente es. En la foto en que se va el último no es de ninguna: sigue siendo de la que era.
func gente_de(id: int, raza: int) -> int:
	return raza if raza or not _pueblos.has(id) else int(_pueblos[id].raza)


## Las huellas de los pueblos que se vaciaron y todavía se están cayendo.
func vacios() -> Array:
	return _pueblos.values().filter(func(q: Dictionary) -> bool: return q.vacio).map(func(q: Dictionary) -> Rect2i: return q.huella)


# sector -> [árbol, x, z, giro, escala, tono, azar] de cada una: el mismo árbol que tendría ese dibujo suelto en el mapa, algo más chico, que van entre las casas
# puesto: el pueblo ya armado, si está. El árbol que cae adentro de una casa sale por el lado más cercano, y si no tiene por dónde no se dibuja: en el 2D una
# cosa tapaba a la otra
func _plantas_de(suyo: Pueblo3D, filas: PackedInt32Array, puesto: Pueblo3D = null, centro := Vector2.ZERO) -> Dictionary:
	var r := {}
	if suyo == null:
		return r
	for k in range(0, filas.size(), Simulacion.LUGAR_CAMPOS):
		if filas[k + Simulacion.LUGAR_TIPO] != Pueblo3D.PLANTA:
			continue
		var x := filas[k + Simulacion.LUGAR_X] / 32.0
		var z := filas[k + Simulacion.LUGAR_Y] / 32.0
		var a := _arbol(0, 0, filas[k + Simulacion.LUGAR_OBJETO] << 16)
		var planta := suyo.planta_de(filas[k + Simulacion.LUGAR_X], filas[k + Simulacion.LUGAR_Y])
		if planta and not COSAS.has(planta):
			continue                     # una palmera, maíz: es una pieza suya, y la pone el pueblo
		if planta:
			a[2] = planta
		var azar := _azar(filas[k + Simulacion.LUGAR_X], filas[k + Simulacion.LUGAR_Y])
		if puesto:
			var de: Array = cosa(a[2])
			var malla := _malla("%s_%d" % [de[1], int(azar * 997.0) % int(de[2])] if de[2] else String(de[1]), a[2])      # la misma que elige _reemplazar()
			var va := puesto.donde_entra(Vector2(x, z) - centro, Pueblo3D.al_pie(malla) * a[4] * EN_UN_PUEBLO, Vector2.INF, true)
			if va == Vector2.INF:
				continue
			x += va.x
			z += va.y
		r.get_or_add(int(z) / Relieve.SECTOR_ROCA * Relieve.SECTORES_ROCA + int(x) / Relieve.SECTOR_ROCA, []).append(
				[a[2], x, z, azar * TAU, a[4] * EN_UN_PUEBLO, clampf(a[3] + azar * 0.25 - 0.12, 0.0, 1.0), azar])
	return r


# Donde cambió una casa hay que volver a sembrar: si no, la nueva sale encima de una planta
func _tapar(nuevo: PackedFloat32Array) -> void:
	var antes := {}
	for i in range(0, _tapado.size(), 3):
		antes[Vector3(_tapado[i], _tapado[i + 1], _tapado[i + 2])] = true
	for i in range(0, nuevo.size(), 3):
		var c := Vector3(nuevo[i], nuevo[i + 1], nuevo[i + 2])
		if not antes.erase(c):
			antes[c] = true
	for c: Vector3 in antes:          # lo que hay ahora y antes no, y al revés
		for q in 4:
			var x := clampi(int(c.x + (c.z if q % 2 else -c.z)), 0, Simulacion.MAPA - 1)
			var z := clampi(int(c.y + (c.z if q / 2 else -c.z)), 0, Simulacion.MAPA - 1)
			_por_sembrar.get_or_add(z / Relieve.SECTOR_ROCA * Relieve.SECTORES_ROCA + x / Relieve.SECTOR_ROCA, Mapa3D.SE_PISA)
	_tapado = nuevo


# Siempre el mismo número para el mismo casillero. Es sólo aspecto: nunca se usa el azar de la simulación.
static func _azar(x: int, z: int) -> float:
	return float(hash(Vector2i(x, z)) % 10007) / 10007.0


## x, z y radio de la sombra de cada árbol, para que Relieve oscurezca el suelo y ralee el pasto. Radio 0: ya no está.
## La lista se lleva al día: son miles, y armarla entera cada vez que crece uno eran 8 ms.
func sombras() -> PackedFloat32Array:
	return _sombras


func _anotar_sombra(c: int) -> void:
	if not _su_sombra.has(c):
		_su_sombra[c] = _sombras.size()
		_sombras.append_array([0.0, 0.0, 0.0])
	var k: int = _su_sombra[c]
	var a: Variant = _arboles.get(c)
	if a:
		_sombras[k] = a[0]
		_sombras[k + 1] = a[1]
		_sombras[k + 2] = (0.42 if a[2] in DE_POCA_SOMBRA else 0.72) * a[4]
	else:
		_sombras[k + 2] = 0.0


# El sector de 16x16 donde está uno de suelo, de 8x8
static func _el_grande(s: int) -> int:
	return s / Relieve.SECTORES / 2 * Relieve.SECTORES_ROCA + s % Relieve.SECTORES / 2


## Cambió la altura en esos sectores de suelo: hay que volver a apoyar lo que tienen encima. De a poco si es por algo que se construyó o que ya no está.
func apoyar(sectores: PackedInt32Array, tarda: float) -> void:
	for s in sectores:
		var r := _el_grande(s)
		_tocados[r] = true
		_movidos[r] = minf(_movidos.get(r, tarda), 0.0 if mapa.relieve.antes(s).is_empty() else tarda)


## En ese sector de suelo cambió una construcción, un camino o un campo: qué crece ahí hay que mirarlo de nuevo.
func resembrar(s: int, tarda: float) -> void:
	var r := _el_grande(s)
	if _cultivos.has(r):
		_por_sembrar[r] = minf(_por_sembrar.get(r, tarda), tarda)


## Cuántos casilleros hay del medio de la pantalla al medio de ese sector de suelo.
func lejos_de_la_vista(s: int) -> float:
	const L := float(Relieve.SECTOR)
	return lejos(Vector2((s % Relieve.SECTORES + 0.5) * L, (s / Relieve.SECTORES + 0.5) * L))


## Y a ese punto, en casilleros.
func lejos(c: Vector2) -> float:
	return Vector2(_camara.x, _camara.z).distance_to(c - Vector2.ONE * Mapa3D.MITAD)


# De a pocos sectores por cuadro, los más cercanos primero: rehacer un bosque entero de golpe se siente.
func _rehacer(cuantos: int, camara: Vector3) -> void:
	if _tocados.is_empty():
		return
	var cuales := _tocados.keys()
	if cuales.size() > cuantos:
		cuales.sort_custom(func(a: int, b: int) -> bool: return _lejos(a, camara) < _lejos(b, camara))
		cuales = cuales.slice(0, cuantos)
	for s: int in cuales:
		var cosas := []
		for z in range(s / Relieve.SECTORES_ROCA * Relieve.SECTOR_ROCA, mini((s / Relieve.SECTORES_ROCA + 1) * Relieve.SECTOR_ROCA, Simulacion.MAPA)):
			for x in range(s % Relieve.SECTORES_ROCA * Relieve.SECTOR_ROCA, mini((s % Relieve.SECTORES_ROCA + 1) * Relieve.SECTOR_ROCA, Simulacion.MAPA)):
				var a: Variant = _arboles.get(z * Simulacion.MAPA + x)
				if a:
					cosas.append([a[2], a[0], a[1], a[5] * TAU, a[4] * lerpf(VARIA[_juego].x, VARIA[_juego].y, fmod(a[5] * 7.0, 1.0)), clampf(a[3] + a[5] * 0.25 - 0.12, 0.0, 1.0), a[5]])
		cosas.append_array(_de_pueblos.get(s, []))
		var estiron: bool = _crecidos.get(s, false) and Edificio3D.ritmo < 3.0      # a toda velocidad crecen tantos que no terminarían nunca
		_crecidos.erase(s)
		var tarda: float = _movidos.get(s, ESTIRON if estiron else 0.0)
		_reemplazar(_plantados, s, cosas, Mapa3D.SE_PISA if _en_pueblos.erase(s) else tarda)
		_tocados.erase(s)
		if _movidos.erase(s):
			if _que_sueltos.has(s):
				_reemplazar(_sueltos, s, _que_sueltos[s], tarda)
			if _cultivos.has(s):
				_por_sembrar[s] = minf(_por_sembrar.get(s, tarda), tarda)


static func _lejos(s: int, camara: Vector3) -> float:
	const L := float(Relieve.SECTOR_ROCA)
	return Vector2(camara.x, camara.z).distance_to(Vector2((s % Relieve.SECTORES_ROCA + 0.5) * L, (s / Relieve.SECTORES_ROCA + 0.5) * L) - Vector2.ONE * Mapa3D.MITAD)


# Rocas que estorban, suelo decorativo y minerales. Las que tienen algo encima no se ven, igual que en el 2D.
func _poner_sueltos(r: PackedInt32Array, t: PackedInt32Array) -> void:
	var por_sector := {}
	var agregar := func(cosa: Array) -> void:
		var s := int(cosa[2]) / Relieve.SECTOR_ROCA * Relieve.SECTORES_ROCA + int(cosa[1]) / Relieve.SECTOR_ROCA
		if not por_sector.has(s):
			por_sector[s] = []
		por_sector[s].append(cosa)
	for i in range(0, r.size(), Simulacion.ROCA_CAMPOS):
		var x: int = r[i + Simulacion.ROCA_X1]
		var z: int = r[i + Simulacion.ROCA_Y1]
		var ancho: int = r[i + Simulacion.ROCA_X2] - x + 1
		var largo: int = r[i + Simulacion.ROCA_Y2] - z + 1
		var azar := RandomNumberGenerator.new()
		azar.seed = hash(Vector3i(x, z, r[i + Simulacion.ROCA_MODELO]))
		if r[i + Simulacion.ROCA_SUELO]:
			for k in 2 + ancho * largo:
				var que: String = Mundos3D.de(SUELTOS)[azar.randi() % 6]
				if que == "hueso" and k:                # uno solo, y no siempre
					que = "canto"
				var talla: Vector2 = EN_EL_PRADO[que]
				agregar.call([que, x + azar.randf() * ancho, z + azar.randf() * largo, azar.randf() * TAU, azar.randf_range(talla.x, talla.y), azar.randf(), azar.randf()])
			continue
		# una grande en el medio y otras que tapan los casilleros que no se pueden pisar
		var talla := minf(ancho, largo)
		agregar.call(["piedra", x + ancho / 2.0, z + largo / 2.0, azar.randf() * TAU, 0.95 * talla + 0.25, azar.randf(), azar.randf()])
		for a in ancho:
			for b in largo:
				agregar.call(["piedra", x + a + azar.randf_range(0.3, 0.7), z + b + azar.randf_range(0.3, 0.7), azar.randf() * TAU, azar.randf_range(0.55, 0.95), azar.randf(), azar.randf()])
				agregar.call(["canto", x + a + azar.randf(), z + b + azar.randf(), azar.randf() * TAU, azar.randf_range(0.8, 1.6), azar.randf(), azar.randf()])
	for i in range(0, t.size(), Simulacion.SITIO_CAMPOS):
		if t[i + Simulacion.SITIO_TIPO] != 1 or t[i + Simulacion.SITIO_TAPADO]:
			continue       # pergaminos y monedas van con los marcadores
		var x: int = t[i + Simulacion.SITIO_X]
		var z: int = t[i + Simulacion.SITIO_Y]
		var azar := RandomNumberGenerator.new()
		azar.seed = hash(Vector2i(x, z))
		var cual := clampi(t[i + Simulacion.SITIO_OBJETO], 1, 3)
		if cual == HIERRO:
			var rumbo := azar.randf_range(-0.5, 0.5)
			for l: Array in [[0.0, 0.0, 1.35], [-0.38, 0.27, 0.85], [0.38, -0.24, 0.75]]:      # la veta va siguiendo una línea
				var c := Vector2(l[0], l[1]).rotated(-rumbo)
				agregar.call(["mineral3", x + 0.5 + c.x, z + 0.5 + c.y, rumbo + azar.randf_range(-0.2, 0.2), l[2] * azar.randf_range(0.92, 1.08), azar.randf(), azar.randf()])
		else:
			for k in 6:
				var a := k * TAU / 5.0 + azar.randf() * 0.7
				var lejos := 0.0 if k == 5 else azar.randf_range(0.22, 0.40)
				agregar.call(["mineral%d" % cual, x + 0.5 + cos(a) * lejos, z + 0.5 + sin(a) * lejos, azar.randf() * TAU, azar.randf_range(0.34, 0.60) if k < 5 else 0.72, azar.randf(), azar.randf()])
		for k in 14:
			var c := Vector2.from_angle(k * 2.4 + azar.randf() * 0.6) * azar.randf_range(0.42, 0.95)
			agregar.call(["trozo%d" % cual, x + 0.5 + c.x, z + 0.5 + c.y, azar.randf() * TAU, azar.randf_range(0.45, 1.05), azar.randf(), azar.randf()])
	for s in _que_sueltos.keys() + por_sector.keys():
		var cosas: Array = por_sector.get(s, [])
		if cosas != _que_sueltos.get(s, []):      # cuando se ocupa una mina cambia un sector, no el mapa
			var nuevas := cosas.filter(func(c: Array) -> bool: return not _conocidas.has([c[1], c[2]]))
			_reemplazar(_sueltos, s, cosas, 0.0 if nuevas else mapa._tarda)      # lo que se acaba de descubrir ya estaba
			for c: Array in nuevas:
				_conocidas[[c[1], c[2]]] = true
	_que_sueltos = por_sector


# ---------- multimallas por sector

func _borrar(donde: Dictionary, s: int) -> void:
	if donde.get(s):
		for n: Node in donde[s]:
			n.queue_free()
	donde.erase(s)


# cosas: [tipo, x, z (en casilleros), giro, escala, tono, azar]
func _reemplazar(donde: Dictionary, s: int, cosas: Array, tarda := 0.0) -> void:
	var grupos := {}
	for c in cosas:
		var molde: Array = cosa(_molde(c[0]))
		var k := "%s:%d" % [c[0], int(c[6] * 997.0) % maxi(int(molde[2]), 1)]
		if not grupos.has(k):
			grupos[k] = PackedFloat32Array()
		var co: float = cos(c[3]) * c[4]
		var se: float = sin(c[3]) * c[4]
		var x: float = c[1] - Mapa3D.MITAD
		var z: float = c[2] - Mapa3D.MITAD
		grupos[k].append_array(PackedFloat32Array([co, 0, se, x, 0, c[4], 0, mapa.altura(x, z) - 0.04 * c[4], -se, 0, co, z, c[5], c[6], 0, 0]))
	_poner(donde, s, grupos, tarda if _lejos(s, _camara) < _adorno_hasta() else 0.0)


# Nunca más cerca que en la media: con el adorno van las piedras y los arbustos de MARCAN
static func _adorno_hasta() -> float:
	return ADORNO_HASTA * Nivel3D.de("adorno_lejos")


static func _molde(tipo: String) -> String:
	return "mena" if tipo == "mineral3" else "piedra" if tipo.begins_with("mineral") else "lasca" if tipo.begins_with("trozo") else tipo


# Lo que hay en un sector pasa a ser esto: "tipo:variante" -> renglones. Si tarda, lo que ya no va se achica hasta irse, lo nuevo crece y lo que sigue se
# acomoda al suelo; en ese rato el suelo de abajo también está cambiando (mapa3d.gd)
func _poner(donde: Dictionary, s: int, filas: Dictionary, tarda: float) -> void:
	if mapa.con_apuro and _lejos(s, _camara) > mapa.se_ve_hasta + Relieve.SECTOR_ROCA:      # fuera de la pantalla, de una vez
		tarda = 0.0
	var estaban := {}
	for n: Node in donde.get(s, []):
		estaban.get_or_add(n.get_meta("clave"), []).append(n)
	var hay: Array[Node] = []
	for k: String in filas:
		var nodos: Array = estaban.get(k, [])
		estaban.erase(k)
		if nodos.is_empty():
			nodos = _multimalla(k.get_slice(":", 0), int(k.get_slice(":", 1)), filas[k], is_same(donde, _adornos))
			if tarda > 0.0:
				_mudar(nodos, PackedFloat32Array(), filas[k], tarda, donde, s)
		elif nodos[0].get_meta("filas") != filas[k]:
			_mudar(nodos, _como_estan(nodos[0]), filas[k], tarda, donde, s)
		hay.append_array(nodos)
	for nodos: Array in estaban.values():
		_mudar(nodos, _como_estan(nodos[0]), PackedFloat32Array(), tarda, donde, s)
		if tarda > 0.0:
			hay.append_array(nodos)
	donde[s] = hay


# Los renglones que se ven ahora, también si iba por la mitad
func _como_estan(n: Node) -> PackedFloat32Array:
	for m in _mudan:
		if n in m.nodos:
			return Relieve.mezclar_filas(m.de, m.a, smoothstep(0.0, m.dura, m.t))
	return n.get_meta("filas")


func _mudar(nodos: Array, de: PackedFloat32Array, a: PackedFloat32Array, tarda: float, donde: Dictionary, s: int) -> void:
	_mudan = _mudan.filter(func(m: Dictionary) -> bool: return not nodos[0] in m.nodos)
	for n: Node in nodos:
		n.set_meta("filas", a)
	if tarda > 0.0:
		var parejos := Relieve.emparejar(de, a)
		_mudan.append({"nodos": nodos, "de": parejos[0], "a": parejos[1], "t": 0.0, "dura": tarda, "donde": donde, "s": s})
		_llenar(nodos, parejos[0])
	else:
		_llegaron(nodos, donde, s)


static func _llenar(nodos: Array, filas: PackedFloat32Array) -> void:
	for n: MultiMeshInstance3D in nodos:
		if n.multimesh.instance_count != filas.size() / 16:
			n.multimesh.instance_count = filas.size() / 16
		n.multimesh.buffer = filas


func _llegaron(nodos: Array, donde: Dictionary, s: int) -> void:
	var filas: PackedFloat32Array = nodos[0].get_meta("filas")
	if filas:
		_llenar(nodos, filas)
		return
	for n: Node in nodos:
		if donde.has(s):
			donde[s].erase(n)
		n.queue_free()


## Lo que está creciendo o yéndose. Lo llama mapa3d.gd: en pausa, no.
func mudar(delta: float) -> void:
	_desde_mudanza = _desde_mudanza + delta if _mudan else 0.0
	if _desde_mudanza < Mapa3D.CRECE_CADA:
		return
	var siguen: Array[Dictionary] = []
	for m in _mudan:
		if not is_instance_valid(m.nodos[0]) or m.nodos[0].is_queued_for_deletion():
			continue
		m.t += _desde_mudanza
		if m.t < m.dura:
			_llenar(m.nodos, Relieve.mezclar_filas(m.de, m.a, smoothstep(0.0, m.dura, m.t)))
			siguen.append(m)
		else:
			_llegaron(m.nodos, m.donde, m.s)
	_mudan = siguen
	_desde_mudanza = 0.0


# El bulto de un árbol, algo más grande que él: tapadera.gdshader
func _tapadera(nombre: String, tipo: String) -> Mesh:
	var clave := nombre + ":tapadera"
	if not _materiales.has(clave):
		var caja := _malla(nombre, tipo).get_aabb().grow(0.12)
		var bola := SphereMesh.new()
		bola.radial_segments = 6
		bola.rings = 2
		bola.radius = 0.5
		bola.height = 1.0
		var st := SurfaceTool.new()
		st.append_from(bola, 0, Transform3D(Basis.from_scale(caja.size * 1.12), caja.get_center()))
		var m := ShaderMaterial.new()
		m.shader = load("res://sombreadores/tapadera.gdshader")
		m.render_priority = 100            # antes que las siluetas
		st.set_material(m)
		_materiales[clave] = st.commit()
	return _materiales[clave]


# Las cosas ya vienen en coordenadas del mundo: el nodo queda en el origen y la caja la calcula Godot. El adorno se ve desde más cerca o más lejos según el
# nivel de calidad; lo que está en la partida, nunca desde más cerca que en la media
func _multimalla(tipo: String, variante: int, b: PackedFloat32Array, adorno := false) -> Array[Node]:
	var c: Array = cosa(_molde(tipo))
	var nombre := "%s_%d" % [c[1], variante] if c[2] else String(c[1])
	var nodos: Array[Node] = []
	var hacer := func(malla: String, desde: float, hasta: float, sombra: int) -> void:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = _malla(malla, tipo)
		mm.instance_count = b.size() / 16
		mm.buffer = b
		_nodo(mm, Vector3.ZERO, desde, hasta, sombra, c[6], "arbol_de_cerca" if c[3] else "adorno_lejos" if adorno and not tipo in MARCAN else "suelto_lejos")
		nodos.append(get_child(-1))
		nodos[-1].set_meta("filas", b)              # y no multimesh.buffer: eso lo trae de vuelta de la placa y la frena 50 ms
		nodos[-1].set_meta("clave", "%s:%d" % [tipo, variante])
	const NO := GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	const SI := GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	if c[3]:
		hacer.call(nombre, 0.0, CERCA, NO)
		hacer.call(nombre + "_lejos", 0.0, CERCA, GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY)
		hacer.call(nombre + "_lejos", CERCA, 0.0, SI)
		var bulto := MultiMesh.new()
		bulto.transform_format = MultiMesh.TRANSFORM_3D
		bulto.use_custom_data = true
		bulto.mesh = _tapadera(nombre, tipo)
		bulto.instance_count = b.size() / 16
		bulto.buffer = b
		nodos.append(_nodo(bulto, Vector3.ZERO, 0.0, 0.0, NO, "siluetas"))
		nodos[-1].set_meta("filas", b)
		nodos[-1].set_meta("clave", "%s:%d" % [tipo, variante])
	else:
		var hasta: float = 0.0 if tipo in CULTIVOS else c[4]
		hacer.call(nombre, 0.0, hasta, SI if c[5] else NO)
		if c.size() > 7:
			hacer.call(c[7], 0.0, hasta, GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY)
	return nodos


# Los minerales son la misma piedra con otro color, y sin musgo.
func _material(nombre: String, tipo: String) -> Material:
	if not (tipo.begins_with("mineral") or tipo.begins_with("trozo")):
		return super(nombre, tipo)
	var cual := int(tipo.right(1))
	var clave := "%s:mineral%d" % [nombre, cual]
	if not _materiales.has(clave):
		var m := super(nombre, "piedra").duplicate() as ShaderMaterial
		m.set_shader_parameter("matiz", ARCILLA_DEL_ARIDO if cual == 1 and Mundos3D.actual == Mundos3D.ARIDO else MINERALES[cual])
		m.set_shader_parameter("verdor", 0.0)
		m.set_shader_parameter("mena", float(cual == HIERRO))
		m.set_shader_parameter("limpia", 0.75)
		m.set_shader_parameter("risco_color", load(CARPETA + "risco_color.webp"))      # un mineral es el mismo en los tres terrenos: si no, el cobre era del color del suelo árido
		m.set_shader_parameter("risco_normal", load(CARPETA + "risco_normal.jpg"))
		_materiales[clave] = m
	return _materiales[clave]


## Una de cada cosa que se planta o se siembra, haya o no cerca de la cámara: para que la placa las conozca desde el principio (_una_de_cada(), en
## entidades3d.gd). Quien las pide las borra.
func una_de_cada() -> Array[Node]:
	var r: Array[Node] = []
	var no: Array = ["mena", "lasca"] + Mundos3D.de(EN_LUGAR_DE).keys()
	for tipo: String in COSAS.keys().filter(func(t: String) -> bool: return not t in no) + (DEL_ARIDO.keys() if Mundos3D.actual == Mundos3D.ARIDO else []) + ["mineral1", "mineral3", "trozo1"]:
		for k in maxi(int(cosa(_molde(tipo))[2]), 1):
			r.append_array(_multimalla(tipo, k, PackedFloat32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0])))
	return r


var _alto_de := {}               # tipo de árbol -> cuánto mide, a escala 1

## El árbol de ese casillero: su pie, en el mundo, y cuánto mide de alto. ZERO si no hay. Para el fuego, que si no queda escondido abajo de las copas.
func arbol_en(c: int) -> Vector3:
	if not _arboles.has(c):
		return Vector3.ZERO
	var a: Array = _arboles[c]
	if not _alto_de.has(a[2]):
		_alto_de[a[2]] = mallas_de(a[2])[0].get_aabb().end.y
	return Vector3(a[0] - Mapa3D.MITAD, _alto_de[a[2]] * a[4], a[1] - Mapa3D.MITAD)


## Las mallas que se usan para un tipo de cosa: para las pruebas.
func mallas_de(tipo: String) -> Array:
	return range(cosa(tipo)[2]).map(func(i: int) -> Mesh: return _malla("%s_%d" % [cosa(tipo)[1], i], tipo))


# ---------- adorno chico: se siembra cerca de la cámara y se borra al alejarse

func seguir(camara: Vector3) -> void:
	_camara = camara
	_rehacer(1 if _plantados else 1000, camara)
	if _variantes.is_empty():
		for t in ["arbusto", "piedra", "canto", "helecho", "flor", "junco", "mata", "espiga", "ortiga", "llanten", "cardo", "mies", "brote", "nenufar"]:
			var va: String = Mundos3D.de(EN_LUGAR_DE).get(t, t)
			if va and (t != "nenufar" or Mapa3D.adornos.nenufares):
				(_de_cultivo if t in CULTIVOS else _variantes)[t] = cosa(va)[2]
	if _resembrar():
		return
	var hasta := _adorno_hasta()
	var que := _que_sembrar(camara, hasta) if not _manda else _de_rust(camara, hasta)
	if _rapido and not _manda and Rapido.elegido() == Rapido.LAS_DOS:
		Rapido.comparar("qué sembrar", mapa._foto, 0, PackedFloat32Array(Array(que)), PackedFloat32Array(Array(_de_rust(camara, hasta))))
	var i := 2 + que[1]
	for s in que.slice(2, i):
		_borrar(_adornos, s)
	for s in que.slice(i + 1, i + 1 + que[i]):
		_borrar(_cultivos, s)
	for s in que.slice(i + 1 + que[i]):      # un campo por cuadro; los sectores donde no hay ninguno se pasan de largo
		_poner(_cultivos, s, _lo_del_campo(s), 0.0)
		if _cultivos[s]:
			break
	if que[0] >= 0:                          # y de a un adorno, el más cercano que falte
		_poner(_adornos, que[0], _lo_del_prado(que[0]), 0.0)


# El adorno que falta más cerca, o -1; cuántos adornos se borran, y cuáles; cuántos campos se borran, y cuáles; y los campos que faltan, en orden.
# En Rust, rust/src/mapa.rs
func _que_sembrar(camara: Vector3, hasta: float) -> PackedInt32Array:
	var falta := -1
	var cerca := hasta + Relieve.SECTOR_ROCA * 0.7
	var sobran := PackedInt32Array()
	var campos_sobran := PackedInt32Array()
	var campos_faltan := PackedInt32Array()
	for s in Relieve.SECTORES_ROCA * Relieve.SECTORES_ROCA:
		var d := _lejos(s, camara)
		if _adornos.has(s):
			if d > hasta + Relieve.SECTOR_ROCA * 1.6:
				sobran.append(s)
		elif d < cerca:
			cerca = d
			falta = s
		if _cultivos.has(s):
			if d > CULTIVO_HASTA + Relieve.SECTOR_ROCA * 1.6:
				campos_sobran.append(s)
		elif d < CULTIVO_HASTA + Relieve.SECTOR_ROCA * 0.7:
			campos_faltan.append(s)
	return PackedInt32Array([falta, sobran.size()]) + sobran + PackedInt32Array([campos_sobran.size()]) + campos_sobran + campos_faltan


func _de_rust(camara: Vector3, hasta: float) -> PackedInt32Array:
	return _rapido.que_sembrar(Vector2(camara.x, camara.z), hasta, CULTIVO_HASTA, _adornos, _cultivos, Relieve.SECTORES_ROCA, Relieve.SECTOR_ROCA, Mapa3D.MITAD)


# En la calidad baja el pasto alto es bajo (pasto.gdshader): sin él, sus espigas eran púas sueltas
func _lo_del_prado(s: int) -> Dictionary:
	var cuales := _variantes
	if Nivel3D.actual == Nivel3D.BAJA:
		cuales = _variantes.duplicate()
		cuales.erase("espiga")
	return _con_lo_de_aca(mapa.relieve.decorado(s, cuales, _tapado, Nivel3D.de("adorno")))


# En la calidad baja, la mitad de las plantas y no un cuarto: con menos, un campo es tierra pelada
func _lo_del_campo(s: int) -> Dictionary:
	return _con_lo_de_aca(mapa.relieve.decorado(s, _de_cultivo, _tapado, clampf(Nivel3D.de("adorno"), 0.5, 1.0)))


# Lo sembrado, con las plantas de este terreno en lugar de las del normal
static func _con_lo_de_aca(filas: Dictionary) -> Dictionary:
	var otro: Dictionary = Mundos3D.de(EN_LUGAR_DE)
	for k: String in filas.keys():
		var que: String = otro.get(k.get_slice(":", 0), "")
		if que:
			filas[que + ":" + k.get_slice(":", 1)] = filas[k]
			filas.erase(k)
	return filas


# Uno de los sembrados donde cambió el suelo, el más cercano. Donde sólo creció un árbol, no: son unos milisegundos cada vez, y crecen a cada rato
func _resembrar() -> bool:
	var cual := -1
	for s: int in _por_sembrar.keys():
		if not _cultivos.has(s):
			_por_sembrar.erase(s)
		elif cual < 0 or _lejos(s, _camara) < _lejos(cual, _camara):
			cual = s
	if cual < 0:
		return false
	_poner(_cultivos, cual, _lo_del_campo(cual), _por_sembrar[cual])
	if _adornos.has(cual):
		_poner(_adornos, cual, _lo_del_prado(cual), _por_sembrar[cual])
	_por_sembrar.erase(cual)
	return true


## Si ya está sembrado todo lo que se ve desde ahí: las capturas esperan esto.
func listo(camara: Vector3) -> bool:
	var antes := _adornos.size() + _cultivos.size() + _tocados.size() * 1000
	seguir(camara)
	return _adornos.size() + _cultivos.size() == antes and _tocados.is_empty() and _por_sembrar.is_empty()
