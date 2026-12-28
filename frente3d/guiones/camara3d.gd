# La cámara de todas las escenas: mira siempre un punto del suelo. Flechas, WASD o el mouse en el borde para mover, rueda
# para acercar, Ctrl y la rueda para inclinar, Mayúsculas y la rueda (o Q y E, o el botón del medio) para girar, Inicio para volver al ángulo de
# siempre. En una partida, qué letras son suyas lo dice interfaz/teclado.gd.
# Las medidas son las de la propuesta: 40° de campo, 50° de inclinación, 24 casilleros de ancho.
#
# En una partida la mueve partida3d.gd. En las demás escenas sólo la mueve paseo.gd (./sk ver3d), que le pone sus propios
# límites; si no, queda donde la dejó mirar(). GPL-3.0-or-later. Parte de 7k-moderno.
class_name Camara3DPartida
extends Camera3D

const ANCHO := 24.0
const BORDE := 4                 # píxeles
const VELOCIDAD := 0.9           # anchos de pantalla por segundo
const INCLINA := 3.0             # grados, cada punto de la rueda
const GIRA := 15.0
const EMPINADA := 78.0           # lo más de arriba que se puede poner; desde ahí para abajo no se distingue qué es cada cosa
const DE_AFUERA := 10.0          # casilleros de afuera del mundo que puede mostrar acostada: hasta ahí es bruma, y más allá, negro
const AIRE := 1.2                # lo que tiene que haber entre la cámara y el suelo que le queda debajo

var mapa: Suelo3D                # si no hay, el suelo está en 0
var sol: DirectionalLight3D      # si hay, su sombra se reparte sólo sobre lo que se ve
var blanco := Vector2.ZERO       # el punto que mira, en el mundo
var ancho := ANCHO
var grados := 0.0                # 0 = la inclinación que le toca a esa distancia
var inclinada := 0.0             # cuántos grados se la inclinó, sumados a los que le tocan: así sigue al acercar y alejar
var giro := 0.0
var con_mouse := true            # llevar el mouse al borde mueve
var suelto := false              # salvo que se lo haya soltado de la ventana, con Ctrl+G
var lejos := 18.0                # distancia al punto que mira
var con_letras := true           # si W, A, S y D también la mueven
var giran: Array = [KEY_Q, KEY_E]
var tapadas := {}                # las teclas que se apretaron con Ctrl o Alt: hasta que se sueltan son de otra cosa

# lo que cambia de una escena a otra
var cerca := 8.0                 # el ancho más chico y el más grande que da la rueda
var alejada := 62.0
## Cuántos grados bajo la horizontal según el ancho: más cerca, más de costado: se ven las caras y no los techos.
var inclinar := func(a: float) -> float: return remap(clampf(a, 8.0, ANCHO), 8.0, ANCHO, 38.0, 50.0) + maxf(a - ANCHO, 0.0) * 0.12
## Lo más acostada que se puede poner. De lejos, menos: el horizonte nunca entra en la pantalla, y no hay que dibujar medio mundo.
var acostada := func(a: float) -> float: return remap(clampf(a, ANCHO, 62.0), ANCHO, 62.0, 30.0, 40.0)
## Hasta dónde se puede llevar el punto que mira, desde el medio del mundo.
var alcance := func(_a: float) -> float: return mapa.mitad - 3.0
var rapidez := 1.0             ## la de correrse, por la elegida en las opciones
## La parte de la pantalla que la interfaz deja libre, de 0 a 1. Si está, la cámara frena apenas la orilla del mundo entra ahí. Ver _frenar()
var despejado := Rect2()
## Cuánto se levanta de su último casillero lo construido contra cada orilla, casillero por casillero: "derecha", "abajo", "izquierda" y "arriba",
## como en _frenar(). Con eso frena más afuera, y el techo de un fuerte contra la orilla no queda abajo de la barra. Vacíos si no hay nada.
var en_la_orilla: Array[PackedFloat32Array] = [PackedFloat32Array(), PackedFloat32Array(), PackedFloat32Array(), PackedFloat32Array()]

var _ancho_va := ANCHO
var _giro_va := 0.0
var _inclinada_va := 0.0
var _a := 0.87                   # los radianes bajo la horizontal, como quedó
var _va := Vector2.ZERO          # anchos de pantalla por segundo: arranca y frena de a poco


## De una, sin viaje. x, z en el mundo.
func mirar(x: float, z: float, nuevo_ancho := ANCHO, inclinacion := 0.0, nuevo_giro := 0.0) -> void:
	blanco = Vector2(x, z)
	ancho = nuevo_ancho
	_ancho_va = nuevo_ancho
	grados = inclinacion
	giro = nuevo_giro
	_giro_va = nuevo_giro
	_va = Vector2.ZERO
	acomodar()


## Sigue desde donde la dejó otro que no usa mirar().
func tomar() -> void:
	var hacia := -global_basis.z
	var suelo := global_position + hacia * (global_position.y / maxf(-hacia.y, 0.05))
	mirar(suelo.x, suelo.z, clampf(global_position.distance_to(suelo) * 2.0 * _medio(), cerca, alejada), 0.0, rad_to_deg(atan2(-hacia.x, -hacia.z)))


func centro() -> Vector3:
	return Vector3(blanco.x, mapa.mirada(blanco.x, blanco.y) if mapa else 0.0, blanco.y)


## Hasta dónde se ve algo, desde el punto que mira. Acostada se ve mucho más allá.
func radio() -> float:
	return lejos * (1.45 if _a > deg_to_rad(inclinar.call(ancho)) - 0.01 else maxf(1.45, _rincon().x * 1.1)) + 6.0


## Y desde la cámara.
func alcanza() -> float:
	return lejos * maxf(3.0, _rincon().y * 1.1)


# A qué distancia está el suelo de los rincones de arriba de la pantalla, del punto que mira y de la cámara, con "lejos" como unidad
func _rincon() -> Vector2:
	var medio := deg_to_rad(fov / 2.0)
	var t := get_viewport().get_visible_rect().size
	var arriba := maxf(_a - medio, 0.1)
	var largo := sin(_a) / sin(arriba)
	var costado := largo * sin(medio) * t.x / t.y
	return Vector2(Vector2(sin(_a) / tan(arriba) - cos(_a), costado).length(), Vector2(largo, costado).length())


## Los grados bajo la horizontal con ese ancho y esa inclinación.
func pendiente(con_ancho: float, sumados: float) -> float:
	var suya: float = inclinar.call(con_ancho)
	return suya if sumados == 0.0 else clampf(suya + sumados, minf(acostada.call(con_ancho), suya), EMPINADA)


## Como al empezar: derecha y con la inclinación de siempre. La distancia y el lugar no cambian.
func volver() -> void:
	giro = wrapf(giro, -180.0, 180.0)
	_giro_va = 0.0
	_inclinada_va = 0.0


## De una, sin viaje: otra partida.
func enderezar() -> void:
	inclinada = 0.0
	_inclinada_va = 0.0


func es_la_de_siempre() -> bool:
	return _inclinada_va == 0.0 and absf(wrapf(_giro_va, -180.0, 180.0)) < 0.5


# Un punto de la rueda. En el tope no se acumula: al volver responde en el momento
func _inclinar(cuanto: float) -> void:
	var suya: float = inclinar.call(_ancho_va)
	_inclinada_va = clampf(pendiente(_ancho_va, _inclinada_va) + cuanto, minf(acostada.call(_ancho_va), suya), EMPINADA) - suya
	if absf(_inclinada_va) < INCLINA / 2.0:
		_inclinada_va = 0.0


func _medio() -> float:
	return tan(deg_to_rad(fov / 2.0)) * 16.0 / 9.0


func acomodar() -> void:
	lejos = ancho / 2.0 / _medio()
	var a := deg_to_rad(grados if grados > 0.0 else pendiente(ancho, inclinada))
	var pedido := blanco
	_colocar(pedido, a)
	if mapa and despejado.has_area() and inclinada < 0.0 and _afuera(a) > DE_AFUERA:      # contra una orilla o un rincón se levanta lo justo
		var bien := deg_to_rad(pendiente(ancho, 0.0))
		_colocar(pedido, bien)
		var tope := maxf(_afuera(bien), DE_AFUERA)
		for k in 8:
			var medio := (a + bien) / 2.0
			_colocar(pedido, medio)
			if _afuera(medio) > tope:
				a = medio
			else:
				bien = medio
		a = bien
		_colocar(pedido, a)
	var c := centro()
	if mapa and inclinada < 0.0:      # acostada, una loma de este lado la taparía: pasa por arriba
		var esta := 0
		while esta < 40 and _se_hunde(c, a):
			a += 0.01
			esta += 1
		var justo := a - 0.01
		for k in 5 if esta else 0:     # lo justo, que si no al correr la vista sube a escalones
			var medio := (a + justo) / 2.0
			if _se_hunde(c, medio):
				justo = medio
			else:
				a = medio
	_a = a
	position = _desde(c, a)
	look_at(c)
	if sol:      # hasta el borde de arriba de la pantalla, contando que allá el suelo puede estar más abajo: más nítida de cerca
		sol.directional_shadow_max_distance = (lejos * sin(a) + (mapa.debajo(c.y) if mapa else 0.0)) / sin(maxf(a - deg_to_rad(fov / 2.0), 0.2)) + 2.0


func _colocar(donde: Vector2, a: float) -> void:
	blanco = donde
	if mapa and despejado.has_area():
		_frenar(a)
	elif mapa:
		blanco = blanco.clamp(Vector2.ONE * (3.0 - mapa.mitad), Vector2.ONE * (mapa.mitad - 3.0))


# Cuánto se pasan del mundo los dos rincones de arriba de lo que se ve libre, en casilleros
func _afuera(a: float) -> float:
	var medio := tan(deg_to_rad(fov / 2.0))
	var t := get_viewport().get_visible_rect().size
	var sube := (1.0 - 2.0 * despejado.position.y) * medio
	var largo := lejos * sin(a) / maxf(sin(a) - sube * cos(a), 0.02)
	var sale := -INF
	for x: float in [despejado.position.x, despejado.end.x]:
		var s := blanco + Vector2((2.0 * x - 1.0) * medio * t.x / t.y * largo, lejos * cos(a) - (cos(a) + sube * sin(a)) * largo).rotated(-deg_to_rad(giro))
		sale = maxf(sale, maxf(absf(s.x), absf(s.y)) - mapa.mitad)
	return sale


func _desde(c: Vector3, a: float) -> Vector3:
	return c + Vector3(0, sin(a), cos(a)).rotated(Vector3.UP, deg_to_rad(giro)) * lejos


func _se_hunde(c: Vector3, a: float) -> bool:
	var d := _desde(c, a)
	return d.y < mapa.mirada(d.x, d.z) + AIRE


# Cada orilla del mundo puede entrar en la pantalla justo hasta que su último casillero, también el de la esquina, se ve sin nada encima: de ahí
# para afuera no hay nada que mirar. "a", los grados bajo la horizontal. Las distancias, desde el punto que mira y con "lejos" como unidad.
func _frenar(a: float) -> void:
	var medio := tan(deg_to_rad(fov / 2.0))
	var t := get_viewport().get_visible_rect().size
	# el rectángulo del suelo que se ve libre: tan ancho como entra en su renglón de abajo, que es el más angosto
	var hondo := func(alto: float, loma: float) -> float: return (sin(a) - loma) / tan(a - atan(alto * medio)) - cos(a)
	var abajo: float = -hondo.call(1.0 - 2.0 * despejado.end.y, 0.0)
	# cuánto se sale un punto, si ahí el suelo es así de alto: 1 es justo en el borde
	var se_sale := func(v: Vector2, loma: float) -> float:
		var media := (1.0 - abajo * cos(a) - loma * sin(a)) * medio * t.x / t.y
		var de_costado := v.x / (2.0 * despejado.end.x - 1.0) if v.x > 0.0 else -v.x / (1.0 - 2.0 * despejado.position.x)
		return maxf(de_costado / media, v.y / abajo if v.y > 0.0 else -v.y / maxf(hondo.call(1.0 - 2.0 * despejado.position.y, loma), 0.15))
	var mundo: Array[Vector2] = [Vector2.RIGHT, Vector2.DOWN, Vector2.LEFT, Vector2.UP]
	var lados: Array[Vector2] = []
	var lomas: Array[float] = []
	for k in 4:
		var l := mundo[k]
		lomas.append(_loma(l, en_la_orilla[k]) / lejos)
		var v := l.rotated(deg_to_rad(giro))
		lados.append(v / se_sale.call(v, lomas[-1]))
	var achica: Array[float] = [1.0, 1.0, 1.0, 1.0]
	for k in 4:                    # la esquina de cada lado con el que sigue
		var q := (k + 1) % 4
		var s: float = se_sale.call(lados[k] + lados[q], maxf(lomas[k], lomas[q]))
		achica[k] = maxf(achica[k], s)
		achica[q] = maxf(achica[q], s)
	var hasta := func(k: int) -> float: return mapa.mitad - lados[k].length() / achica[k] * lejos
	blanco = blanco.clamp(Vector2(-hasta.call(2), -hasta.call(3)), Vector2(hasta.call(0), hasta.call(1)))


# Lo más alto de esa orilla en el pedazo que se ve: el último casillero de una meseta queda más arriba en la pantalla. Lo de las puntas cuenta de
# a poco, y se mira siempre en los mismos casilleros: así la cámara no salta al pasar.
func _loma(orilla: Vector2, construido: PackedFloat32Array) -> float:
	var alta := 0.0
	var va := orilla.orthogonal().abs()
	var aca := blanco.clampf(-mapa.mitad, mapa.mitad).dot(va)
	var cada := ceilf(ancho / 24.0)
	for k in range(ceili((aca - ancho * 0.65) / cada), floori((aca + ancho * 0.65) / cada) + 1):
		var p := (orilla * mapa.mitad + va * (k + 0.5) * cada).clampf(0.5 - mapa.mitad, mapa.mitad - 0.5)
		var techo := 0.0
		for c in range(floori(p.dot(va) + mapa.mitad), ceili(p.dot(va) + mapa.mitad + cada) if construido else 0):
			techo = maxf(techo, construido[clampi(c, 0, construido.size() - 1)])
		alta = maxf(alta, (mapa.mirada(p.x, p.y) + techo) * clampf((0.65 - absf(k * cada - aca) / ancho) / 0.2, 0.0, 1.0))
	return alta


func mover(delta: float) -> void:
	var va := Vector2(Input.get_axis("ui_left", "ui_right"), Input.get_axis("ui_up", "ui_down"))
	if con_letras:
		va += Vector2(_tecla(KEY_D) - _tecla(KEY_A), _tecla(KEY_S) - _tecla(KEY_W))
	var v := get_viewport()
	if con_mouse and not suelto and get_window().has_focus():
		var m := v.get_mouse_position()
		var t := v.get_visible_rect().size
		if Rect2(Vector2.ZERO, t).grow(1).has_point(m):
			va.x += float(m.x >= t.x - BORDE) - float(m.x < BORDE)
			va.y += float(m.y >= t.y - BORDE) - float(m.y < BORDE)
	giro_con_teclas(delta)
	var antes := [blanco, ancho, giro, inclinada]
	var suave := 1.0 - exp(-delta * 10.0)
	va = va.limit_length(1.0)
	_va = _va.lerp(va, suave) if _va.distance_squared_to(va) > 1e-5 else va
	blanco += _va.rotated(-deg_to_rad(giro)) * ancho * VELOCIDAD * rapidez * delta
	ancho = lerpf(ancho, _ancho_va, suave) if absf(ancho - _ancho_va) > 0.02 else _ancho_va
	giro = lerpf(giro, _giro_va, suave) if absf(giro - _giro_va) > 0.05 else _giro_va
	inclinada = lerpf(inclinada, _inclinada_va, suave) if absf(inclinada - _inclinada_va) > 0.05 else _inclinada_va
	if antes != [blanco, ancho, giro, inclinada]:
		var tope: float = alcance.call(ancho)
		blanco = blanco.clamp(Vector2.ONE * -tope, Vector2.ONE * tope)
		grados = 0.0
		acomodar()


func giro_con_teclas(delta: float) -> void:
	_giro_va += (_tecla(giran[1]) - _tecla(giran[0])) * 90.0 * delta


func _tecla(t: Key) -> float:
	return float(Input.is_key_pressed(t) and not tapadas.has(t))


func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.pressed:
		var va: int = {MOUSE_BUTTON_WHEEL_UP: 1, MOUSE_BUTTON_WHEEL_RIGHT: 1, MOUSE_BUTTON_WHEEL_DOWN: -1, MOUSE_BUTTON_WHEEL_LEFT: -1}.get(e.button_index, 0)
		if va and e.shift_pressed:         # hay sistemas que con Mayúsculas la mandan como rueda de costado
			_giro_va += va * GIRA
		elif va and e.ctrl_pressed:
			if e.button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]:
				_inclinar(va * INCLINA)
		elif e.button_index == MOUSE_BUTTON_WHEEL_UP:
			_ancho_va = maxf(_ancho_va / 1.13, cerca)
		elif e.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			_ancho_va = minf(_ancho_va * 1.13, alejada)
	elif e is InputEventMouseMotion and e.button_mask & MOUSE_BUTTON_MASK_MIDDLE:
		_giro_va -= e.relative.x * 0.3
	elif e is InputEventKey and e.pressed and e.keycode == KEY_HOME:
		volver()
