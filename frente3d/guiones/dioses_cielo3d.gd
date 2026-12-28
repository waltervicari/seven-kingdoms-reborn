# Los dioses del cielo: el dragón, Thor y el Fénix. Cada uno tiene lo suyo en su archivo; acá está lo que comparten, el resplandor y las luces. Es sólo aspecto: sale de la foto,
# y no le contesta nada a la simulación.
#
#   Dragón   escupe una bola de fuego: dragon_fuego3d.gd
#   Thor     la nube, los rayos, la tormenta y el tornado: thor3d.gd
#   Fénix    no pelea, ve más lejos que nadie: fenix3d.gd
#
# Cada clase de cosa es una orden de dibujo, y ninguna si no hay. 7k-moderno. GPL-3.0-or-later.
class_name DiosesCielo3D
extends Node3D

const DRAGON := &"dragon"
const THOR := &"thor"
const FENIX := &"fenix"
const DE := [DRAGON, THOR, FENIX]
const DIOS_THOR := 4                 # GOD_VIKING
const BOLA := 50                     # PROYECTIL_SPRITE: DR_ARROW

var mapa: Mapa3D:
	set(m):
		mapa = m
		trueno.mapa = m
		fenix.mapa = m
var trueno: Thor3D = Thor3D.new()
var fenix := Fenix3D.new()
var del_dragon := DragonFuego3D.new()

var _brillos := Estelas3D.nodo("res://sombreadores/dios_resplandor.gdshader", {}, _cartel(Vector3.ZERO))
var _luces: Array[OmniLight3D] = []
var _piden: Array[Array] = []        # las luces de este cuadro: [cuánta, dónde, color, hasta dónde]


func _ready() -> void:
	add_child(trueno)
	add_child(fenix)
	del_dragon.cielo = self
	add_child(del_dragon)
	add_child(_brillos)
	for k in 4:
		var l := OmniLight3D.new()
		l.visible = false
		l.shadow_enabled = false
		l.omni_attenuation = 1.3
		add_child(l)
		_luces.append(l)


## Antes de poner nada. delta = 0 en pausa. medio y radio: qué parte del mapa se ve.
func empezar(delta: float, medio: Vector2, radio: float) -> void:
	_piden.clear()
	_brillos.set_meta("cuantos", 0)
	trueno.empezar(delta, medio, radio)
	fenix.empezar()                      # con su propio reloj: aletea también en pausa, y su fuego lo sigue
	del_dragon.empezar(delta)


## Lo que cada dios lleva encima en este cuadro. t: por dónde va del movimiento
func ser(id: int, tropa: Tropa, donde: Transform3D, clip: String, t: float, azar: float, propio: bool) -> void:
	match tropa.name:
		DRAGON: del_dragon.ser(id, tropa, donde, clip, t, azar)
		THOR: trueno.ser(id, tropa, donde, clip, t, azar)
		FENIX: fenix.ser(id, tropa, donde, clip, t, azar, propio, _piden)


## Para los que se dibujan en su propio archivo: una luz sin forma, y una de verdad (se prenden las cuatro más fuertes)
func brillo(p: Vector3, talla: float, color: Color, junto: float) -> void:
	Estelas3D.poner(_brillos, _de_frente(p, talla), color, Color(junto, 0, 1, 0))


func pedir_luz(cuanta: float, p: Vector3, color: Color, hasta: float) -> void:
	_piden.append([cuanta, p, color, hasta])


## Después de poner todo: lo que estaba pasando sigue, y se manda a la placa.
func subir() -> void:
	trueno.subir()
	del_dragon.subir()
	fenix.subir(_piden)
	_piden.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	for k in _luces.size():
		var l := _luces[k]
		l.visible = k < _piden.size() and _piden[k][0] > 0.05
		if l.visible:
			l.light_energy = _piden[k][0]
			l.position = _piden[k][1]
			l.light_color = _piden[k][2]
			l.omni_range = _piden[k][3]
	Estelas3D.subir_uno(_brillos)


func _sobre(p: Vector2, alto: float) -> Vector3:
	return Vector3(p.x, maxf(mapa.altura(p.x, p.y), Mapa3D.AGUA) + alto, p.y)


static func _de_frente(p: Vector3, talla: float) -> Transform3D:
	return Transform3D(Basis().scaled(Vector3.ONE * maxf(talla, 0.001)), p)


static func _acostado(desde: Vector3, para: Vector3, largo: float, ancho: float) -> Transform3D:
	return Tiros3D._acostado(desde, para, maxf(largo, 0.01), maxf(ancho, 0.01))


static func _cartel(medio: Vector3) -> QuadMesh:
	var q := QuadMesh.new()
	q.center_offset = medio
	return q
