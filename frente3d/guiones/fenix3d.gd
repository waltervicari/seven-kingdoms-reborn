# Lo que el Fénix lleva encima y lo que hace. Es sólo aspecto: sale de la foto, y no le contesta nada a la simulación. Lo llama dioses_cielo3d.gd.
#
#   Siempre      le arden las puntas de las alas y los ojos de la cola; suelta brasas, polvo de oro y, cada tanto, una pluma que se consume mientras cae
#   Su poder     ve más lejos que nadie. Se le junta lumbre en la corona, y sale una onda fina, pegada al suelo, que se abre hasta donde ve: el cuadrado de casilleros de
#                World::visit. Ahí se queda un momento, marcada, y se va en motas. Es suya nada más: la de otro reino no se ve
#   Al irse      arde de las puntas al pecho; la última llamarada baja al suelo, y ahí queda la ceniza, que late y se apaga sola
#
# De dónde salen las brasas lo dice el modelo (metadata/brotes, de arte/unidades/fenix.py). Las partículas son una sola orden de dibujo, con la hoja de fenix_brotes.py; la onda y la ceniza,
# otra cada una; y ninguna si no hay Fénix. Cuántas: Nivel3D «particulas». Él aletea también en pausa, y su fuego lo sigue. 7k-moderno. GPL-3.0-or-later.
class_name Fenix3D
extends Node3D

enum { LENGUA = 0, BRASA = 8, COPO = 12, PLUMA = 16, BOCANADA = 24 }      # en qué cuadro de la hoja empieza cada clase; de brasas y copos hay cuatro, de lo demás ocho

const VE := 10.5                     # VIS_RANGE del Fénix, hasta el borde del casillero
const CADA := 18.0                   # segundos entre una onda y la otra. Si hay varios Fénix, van de a una
const JUNTA := 1.1                   # lo que tarda en juntar la lumbre
const ABRE := 2.6                    # en llegar hasta donde ve
const QUEDA := 1.7                   # y en apagarse ahí
const CENIZA := 11.0                 # segundos que dura en el suelo
const CAE := 0.75                    # lo que tarda en bajar la última llamarada, del pecho al suelo
const TOPE := 640                    # partículas a la vez
const FUEGO := Color(1.0, 0.60, 0.15)
const TINTAS := [Color(0.36, 0.08, 0.40), Color(0.55, 0.09, 0.05), Color(0.74, 0.26, 0.05)]      # las plumas que suelta: de las alas, de la melena y del cuerpo
const VUELTAS := 288                 # en cuántos tramos va la onda

var mapa: Mapa3D

var _brotes := Estelas3D.nodo("res://sombreadores/fenix_brote.gdshader", {"hoja": "res://arte/unidades/fenix_brotes_color.webp"}, QuadMesh.new())
var _ondas := Estelas3D.nodo("res://sombreadores/fenix_onda.gdshader", {}, _aro())
var _cenizas := Estelas3D.nodo("res://sombreadores/fenix_ceniza.gdshader", {}, _mantel())
var _de := {}                        # parte -> [hueso, lugar, hueso, lugar...]
var _vistos := {}                    # id -> {antes: dónde estaba, va: a cuánto, desde: cuándo empieza la onda que sigue, ceniza: si ya la dejó, hace}
var _sueltas: Array[Dictionary] = []
var _pasan: Array[Dictionary] = []   # las cenizas: {donde, pecho: de dónde baja la llamarada, hace, azar}
var _azar := RandomNumberGenerator.new()
var _reloj := 0.0
var _delta := 0.0
var _ocupada := 0.0                  # hasta cuándo hay una onda andando: los otros esperan
var _cuantas := 1.0


func _ready() -> void:
	for n: Node in [_cenizas, _ondas, _brotes]:
		add_child(n)
	_azar.seed = 1997
	(_brotes.material_override as ShaderMaterial).render_priority = 2      # arriba de la ceniza de la que salen


func empezar() -> void:
	_delta = minf(get_process_delta_time(), 0.1)
	_reloj += _delta
	_cuantas = float(Nivel3D.de("particulas"))
	for n: MultiMeshInstance3D in [_cenizas, _ondas, _brotes]:
		n.set_meta("cuantos", 0)


## Uno, en este cuadro. piden: las luces de los dioses del cielo, [cuánta, dónde, color, hasta dónde]
func ser(id: int, tropa: Tropa, donde: Transform3D, clip: String, t: float, azar: float, propio: bool, piden: Array[Array]) -> void:
	if _de.is_empty():
		_de = load("res://arte/unidades/fenix.tres").get_meta("brotes")
	var nuevo := not _vistos.has(id)
	if nuevo:
		_vistos[id] = {"antes": donde.origin, "va": Vector3.ZERO, "desde": _reloj + 0.6 + azar * 2.0, "ceniza": false, "hace": _reloj, "mira": false}
	var v: Dictionary = _vistos[id]
	v.hace = _reloj
	if _delta > 0.0:
		v.va = (v.va as Vector3).lerp(((donde.origin - v.antes) / _delta).limit_length(6.0), 0.3)
		v.antes = donde.origin
	var pecho := donde * tropa.punto(Vector3(0, 0.50, 0.08), "pecho", clip, t)
	if clip == "morir":
		_irse(v, tropa, donde, clip, t, azar, pecho, piden)
		return
	if nuevo:                            # que ya venga ardiendo, también si la partida está en pausa
		var d := _delta
		_delta = 0.06
		for k in 26:
			var son := _sueltas.size()
			_arder(v, tropa, donde, clip, t - k * 0.06, 1.0)
			for i in range(son, _sueltas.size()):
				_andar(_sueltas[i], k * 0.06)
		_delta = d
	_arder(v, tropa, donde, clip, t, 1.0)
	var late := 1.0 + 0.10 * sin(_reloj * 9.0 + azar * 7.0) + 0.07 * sin(_reloj * 17.3)
	_poner(pecho, Vector3.UP * 2.1, 2.1, BOCANADA + 1, 0.0, _reloj * 0.10, 1.0, Color(1.0, 0.48, 0.08, 0.075 * late))
	_poner(pecho, Vector3.UP * 1.3, 1.3, BOCANADA + 4, 0.0, -_reloj * 0.16, 1.0, Color(1.0, 0.56, 0.12, 0.10 * late))
	piden.append([1.7 * late, pecho + Vector3.DOWN * 0.55, FUEGO, 4.6])
	if propio:
		_ver(v, tropa, donde, clip, t, piden)


# ---------- siempre

func _arder(v: Dictionary, tropa: Tropa, donde: Transform3D, clip: String, t: float, fuerza: float) -> void:
	var va: Vector3 = v.va
	for k in _salen(66.0 * fuerza):
		var p := _un_brote("ala", tropa, donde, clip, t)
		_soltar(LENGUA, p + _al_azar(0.03), va * 0.45 + Vector3(0, _azar.randf_range(0.15, 0.5), 0) - donde.basis.z * 0.25 + _al_azar(0.12), _azar.randf_range(0.20, 0.42), _azar.randf_range(0.14, 0.29), -0.5)
	for k in _salen(46.0 * fuerza):
		var p := _un_brote("cola", tropa, donde, clip, t)
		_soltar(LENGUA, p + _al_azar(0.05), va * 0.45 + Vector3(0, _azar.randf_range(0.10, 0.45), 0) - donde.basis.z * 0.35 + _al_azar(0.10), _azar.randf_range(0.26, 0.52), _azar.randf_range(0.17, 0.33), -0.5)
	for k in _salen(9.0 * fuerza):       # la corona de lumbre
		_soltar(LENGUA, _un_brote("cresta", tropa, donde, clip, t), va * 0.7 + Vector3.UP * 0.2 + _al_azar(0.05), _azar.randf_range(0.25, 0.45), _azar.randf_range(0.09, 0.16), -0.3)
	for k in _salen(15.0 * fuerza):
		var p := _un_brote(["ala", "cola", "ala", "cinta"][_azar.randi() % 4], tropa, donde, clip, t)
		_soltar(BRASA, p, va * 0.30 + _al_azar(0.22) + Vector3.UP * 0.12, _azar.randf_range(0.9, 2.2), _azar.randf_range(0.045, 0.085), -0.08)
	for k in _salen(9.0 * fuerza):       # polvo de oro, de la corona y las cintas
		var p := _un_brote(["cresta", "cinta", "cuerpo"][_azar.randi() % 3], tropa, donde, clip, t)
		_soltar(BRASA, p + _al_azar(0.10), va * 0.15 + _al_azar(0.07), _azar.randf_range(1.0, 2.0), _azar.randf_range(0.024, 0.040), 0.10)
	for k in _salen(0.75 * fuerza):
		var de: String = ["ala", "cuerpo"][_azar.randi() % 2]
		_pluma(_un_brote(de, tropa, donde, clip, t), va * 0.2 + _al_azar(0.18), 0 if de == "ala" else 1 + _azar.randi() % 2)


func _pluma(p: Vector3, va: Vector3, tinta: int) -> void:
	_soltar(PLUMA, p, va, _azar.randf_range(2.0, 3.0), _azar.randf_range(0.13, 0.19), 0.42, TINTAS[tinta])


# ---------- su poder

func _ver(v: Dictionary, tropa: Tropa, donde: Transform3D, clip: String, t: float, piden: Array[Array]) -> void:
	var hace: float = _reloj - v.desde
	if hace < 0.0:
		return
	if not v.mira:
		if _reloj < _ocupada:
			v.desde = _ocupada + 2.0
			return
		v.mira = true
		_ocupada = v.desde + JUNTA + ABRE + QUEDA
	var corona := donde * tropa.punto(Vector3(0, 1.18, 0.50), "cresta", clip, t)
	if hace < JUNTA + 0.7:               # se le junta en la corona, y de ahí sale
		var f := smoothstep(0.0, JUNTA, hace) * smoothstep(JUNTA + 0.7, JUNTA, hace)
		_poner(corona, Vector3.UP * (1.9 * f + 0.2), 1.9 * f + 0.2, BRASA + 2, 0.55, _reloj * 0.7, 1.0, Color(1, 1, 1, 0.8 * f))
		_poner(corona, Vector3.UP * 0.9, 0.9 * f + 0.05, BRASA, 0.0, -_reloj, 1.0, Color(1, 1, 1, f))
		piden.append([8.0 * f, corona, FUEGO, 6.0])
		if hace < JUNTA:
			for k in _salen(70.0):       # las motas vienen de afuera
				var d := Vector3(_azar.randf_range(-1, 1), _azar.randf_range(-0.6, 0.8), _azar.randf_range(-1, 1)).normalized() * _azar.randf_range(0.7, 1.3)
				_soltar(BRASA, corona + d, -d / 0.45, 0.45, _azar.randf_range(0.05, 0.09), 0.0)
	hace -= JUNTA
	if hace < 0.0:
		return
	if hace > ABRE + QUEDA:
		v.mira = false
		v.desde += CADA
		if v.desde < _reloj:
			v.desde = _reloj + CADA - JUNTA - ABRE - QUEDA
		return
	var medio := Vector3(donde.origin.x, 0, donde.origin.z)
	var f := clampf(hace / ABRE, 0.0, 1.0)
	var llego := 1.0 - pow(1.0 - f, 2.2)
	var se_va := smoothstep(ABRE + QUEDA, ABRE + 0.2, hace)
	# de redonda a cuadrada: el lugar justo que ve
	Estelas3D.poner(_ondas, Transform3D(Basis(), medio), Color(1.0, 0.56, 0.18, 0.80 * smoothstep(0.0, 0.10, f) * se_va), Color(lerpf(0.3, VE, llego), smoothstep(ABRE - 0.5, ABRE + 0.3, hace), smoothstep(0.45, 1.0, llego), v.antes.x))
	var g := clampf((hace - 0.42) / ABRE, 0.0, 1.0)
	if g > 0.0 and g < 1.0:              # y otra, más tenue, que la sigue y no llega
		var l := 1.0 - pow(1.0 - g, 2.2)
		Estelas3D.poner(_ondas, Transform3D(Basis(), medio), Color(1.0, 0.40, 0.14, 0.20 * smoothstep(0.0, 0.10, g) * smoothstep(0.55, 0.20, g)), Color(lerpf(0.3, VE - 1.0, l), 0.0, smoothstep(0.45, 1.0, l), v.antes.z))
	if hace > ABRE * 0.72 and hace < ABRE + QUEDA * 0.6:
		for k in _salen(46.0):           # donde termina, se desprende en motas
			var a := _azar.randf() * TAU
			var e := lerpf(2.0, 7.0, smoothstep(0.45, 1.0, llego))
			var r := lerpf(0.3, VE, llego) / pow(pow(absf(cos(a)), e) + pow(absf(sin(a)), e), 1.0 / e)
			_soltar(BRASA, _sobre(Vector2(medio.x + cos(a) * r, medio.z + sin(a) * r), 0.06), Vector3(0, _azar.randf_range(0.15, 0.5), 0) + _al_azar(0.05), _azar.randf_range(0.9, 1.7), _azar.randf_range(0.05, 0.09), 0.0)


# ---------- la despedida

func _irse(v: Dictionary, tropa: Tropa, donde: Transform3D, clip: String, t: float, azar: float, pecho: Vector3, piden: Array[Array]) -> void:
	var f := smoothstep(0.0, 0.30, t) * smoothstep(1.40, 1.05, t)
	var late := 1.0 + 0.14 * sin(_reloj * 23.0)
	if f > 0.0:
		_poner(pecho, Vector3.UP * 3.2, 3.2 * (0.6 + 0.4 * f), BOCANADA + 1, 0.0, _reloj * 0.4, 1.0, Color(1.0, 0.30, 0.05, 0.34 * f * late))
		_poner(pecho, Vector3.UP * 1.7, 1.7 * f, BOCANADA + 6, 0.0, -_reloj * 0.6, 1.0, Color(1.0, 0.48, 0.12, 0.50 * f * late))
		piden.append([10.0 * f * late, pecho + Vector3.UP * 0.2, FUEGO, 7.5])
		var cerca := smoothstep(0.35, 1.2, t)                # el fuego va de las puntas al pecho, como lo que se consume
		for k in _salen(210.0 * f):
			var p := pecho + _al_azar(0.22) if _azar.randf() < cerca else _un_brote(["ala", "cola", "cuerpo", "cuerpo"][_azar.randi() % 4], tropa, donde, clip, t)
			_soltar(LENGUA, p.lerp(pecho, 0.4 * cerca), Vector3(0, _azar.randf_range(0.5, 1.5), 0) + (pecho - p) * 0.5 + _al_azar(0.2), _azar.randf_range(0.35, 0.75), _azar.randf_range(0.32, 0.78) * (0.6 + 0.4 * f), -0.9)
		for k in _salen(70.0 * f):
			_soltar(BRASA, pecho + _al_azar(0.5), Vector3(0, _azar.randf_range(0.5, 1.8), 0) + _al_azar(0.8), _azar.randf_range(0.8, 2.2), _azar.randf_range(0.05, 0.10), -0.15)
		for k in _salen(15.0 * f):
			_pluma(_un_brote(["ala", "cuerpo"][_azar.randi() % 2], tropa, donde, clip, t), _al_azar(0.8) + Vector3.UP * 0.5, _azar.randi() % 3)
	if t > 0.6:
		for k in _salen(44.0 * smoothstep(2.0, 1.4, t)):
			_soltar(COPO, pecho + _al_azar(0.55), _al_azar(0.35), _azar.randf_range(2.6, 5.0), _azar.randf_range(0.035, 0.085), 0.55)
		for k in _salen(7.0 * smoothstep(2.0, 1.4, t)):
			_soltar(BOCANADA, pecho + _al_azar(0.3), Vector3(0.08, _azar.randf_range(0.35, 0.7), 0), _azar.randf_range(1.2, 2.0), _azar.randf_range(0.5, 0.9), 0.0, Color(0.13, 0.11, 0.11))
	if t > 1.15 and not v.ceniza:
		v.ceniza = true
		if mapa.altura(donde.origin.x, donde.origin.z) > Mapa3D.AGUA:
			_pasan.append({"donde": Vector3(donde.origin.x, 0, donde.origin.z), "pecho": pecho, "hace": 0.0, "azar": azar})


func _ceniza(c: Dictionary) -> void:
	var suelo := _sobre(Vector2(c.donde.x, c.donde.z), 0.12)
	if c.hace < CAE:                     # baja como un leño prendido, y deja la estela
		var f: float = c.hace / CAE
		var p := (c.pecho as Vector3).lerp(suelo, f * f)
		var va: Vector3 = (suelo - c.pecho) * 2.0 * f / CAE
		_poner(p, Vector3.UP * 1.3, 1.3, BOCANADA + 6, 0.0, _reloj, 1.0, Color(1.0, 0.44, 0.08, 0.55))
		for k in _salen(110.0):
			_soltar(LENGUA, p + _al_azar(0.16), va * 0.25 + _al_azar(0.2), _azar.randf_range(0.35, 0.75), _azar.randf_range(0.30, 0.62), -1.2)
		for k in _salen(50.0):
			_soltar(BRASA, p + _al_azar(0.2), va * 0.15 + _al_azar(0.4), _azar.randf_range(0.6, 1.5), _azar.randf_range(0.05, 0.10), 0.2)
		return
	if not c.has("toco"):                # toca el suelo: un golpe de chispas para los costados
		c.toco = true
		for k in int(46 * _cuantas):
			var a := _azar.randf() * TAU
			_soltar(BRASA, suelo, Vector3(cos(a), _azar.randf_range(0.5, 1.6), sin(a)) * _azar.randf_range(0.6, 1.8), _azar.randf_range(0.7, 1.7), _azar.randf_range(0.05, 0.10), 1.3)
	var h: float = (c.hace - CAE) / CENIZA
	for k in _salen(75.0 * smoothstep(0.17, 0.0, h)):      # y arde un momento antes de ser ceniza
		_soltar(LENGUA, suelo + Vector3.UP * 0.10 + Vector3(_azar.randf_range(-1, 1), 0, _azar.randf_range(-1, 1)) * 0.26, Vector3.UP * _azar.randf_range(0.2, 0.7), _azar.randf_range(0.3, 0.6), _azar.randf_range(0.30, 0.66), -0.6)
	Estelas3D.poner(_cenizas, Transform3D(Basis().scaled(Vector3.ONE * 2.7), c.donde), Color.WHITE, Color(h, c.azar, c.hace, smoothstep(0.0, 0.5, c.hace - CAE)))
	var calor := smoothstep(0.75, 0.05, h)
	for k in _salen(16.0 * calor):
		_soltar(BRASA, _sobre(Vector2(c.donde.x, c.donde.z) + Vector2.from_angle(_azar.randf() * TAU) * sqrt(_azar.randf()) * 0.6, 0.05), Vector3(0.05, _azar.randf_range(0.2, 0.55), 0) + _al_azar(0.08), _azar.randf_range(0.8, 1.8), _azar.randf_range(0.04, 0.075), 0.0)


# ---------- lo común

## Después de poner todo.
func subir(piden: Array[Array]) -> void:
	var siguen: Array[Dictionary] = []
	for c in _pasan:
		_ceniza(c)
		var baja: float = smoothstep(0.0, 1.0, c.hace / CAE)
		var arde: float = lerpf(6.0, 1.2, smoothstep(CAE, CAE + 1.6, c.hace)) * smoothstep(0.8, 0.0, (c.hace - CAE) / CENIZA)
		piden.append([arde * (0.8 + 0.2 * sin(c.hace * 3.4)), (c.pecho as Vector3).lerp(_sobre(Vector2(c.donde.x, c.donde.z), 0.45), baja * baja), FUEGO, lerpf(6.0, 2.6, baja)])
		c.hace += _delta
		if c.hace < CAE + CENIZA:
			siguen.append(c)
	_pasan = siguen
	var vivas: Array[Dictionary] = []
	for m in _sueltas:
		_andar(m, _delta)
		if m.hace >= m.dura:
			continue
		vivas.append(m)
		var h: float = m.hace / m.dura
		var hacia: Vector3 = Vector3.UP
		var talla: float = m.talla
		var ancha := 1.0
		var giro: float = m.giro
		var alfa := 1.0
		var suma := 1.0
		if m.que < BRASA:
			hacia = (m.va * 0.6 + Vector3.UP * 0.8)
			talla *= (0.65 + 0.55 * h) * 1.4      # más alta que ancha
			ancha = 0.62
			alfa = smoothstep(0.0, 0.12, h) * smoothstep(1.0, 0.75, h)
		elif m.que < COPO:
			talla *= 1.0 - 0.55 * h
			alfa = smoothstep(0.0, 0.06, h) * smoothstep(1.0, 0.55, h) * (0.75 + 0.25 * sin(m.hace * 19.0 + m.azar * 40.0))
		elif m.que < PLUMA:
			giro += m.hace * (m.azar - 0.5) * 5.0 * float(not m.quieta)
			alfa = smoothstep(1.0, 0.7, h)
		elif m.que < BOCANADA:
			giro += 0.9 * sin(m.hace * 3.1 + m.azar * 6.3)
		else:
			talla *= 0.7 + 1.2 * h
			alfa = 0.45 * smoothstep(0.0, 0.2, h) * smoothstep(1.0, 0.3, h)
			suma = 0.0
		_poner(m.p, hacia.normalized() * talla, talla * ancha, m.que, h, giro, suma, Color(m.color, alfa))
	_sueltas = vivas
	for id: int in _vistos.keys():
		if _reloj - _vistos[id].hace > 20.0:
			_vistos.erase(id)
	for n: MultiMeshInstance3D in [_cenizas, _ondas, _brotes]:
		Estelas3D.subir_uno(n)


func _andar(m: Dictionary, delta: float) -> void:
	m.hace += delta
	if m.quieta:
		return
	m.va.y -= m.peso * delta
	m.va *= exp(-1.1 * delta)
	var p: Vector3 = m.p + m.va * delta
	if m.que < BRASA:
		p.x += sin(m.hace * 11.0 + m.azar * 20.0) * 0.10 * delta
	elif m.que >= PLUMA and m.que < BOCANADA:      # se hamaca
		p += Vector3(cos(m.azar * 6.3), 0, sin(m.azar * 6.3)) * sin(m.hace * 3.1 + m.azar * 6.3) * 0.34 * delta
	else:
		p += Vector3(sin(m.hace * 2.3 + m.azar * 30.0), 0, cos(m.hace * 1.9 + m.azar * 50.0)) * 0.10 * delta
	if m.que >= COPO and m.que < BOCANADA and mapa:
		var suelo := maxf(mapa.altura(p.x, p.z), Mapa3D.AGUA) + 0.03
		if p.y < suelo:
			p.y = suelo
			m.quieta = true
	m.p = p


# Cuántas salen en este cuadro, si salen tantas por segundo
func _salen(por_segundo: float) -> int:
	var x := por_segundo * _delta * _cuantas
	return int(x) + int(_azar.randf() < x - int(x))


func _un_brote(de: String, tropa: Tropa, donde: Transform3D, clip: String, t: float) -> Vector3:
	var van: Array = _de[de]
	var i := _azar.randi() % (van.size() / 2) * 2
	return donde * tropa.punto(van[i + 1], van[i], clip, t)


func _soltar(que: int, p: Vector3, va: Vector3, dura: float, talla: float, peso: float, color := Color.WHITE) -> void:
	if _sueltas.size() < TOPE:
		_sueltas.append({"que": que + _azar.randi() % (4 if que == BRASA or que == COPO else 8), "p": p, "va": va, "hace": 0.0, "dura": dura, "talla": talla, "peso": peso, "color": color,
				"giro": _azar.randf_range(-0.35, 0.35) if que == LENGUA else _azar.randf() * TAU, "azar": _azar.randf(), "quieta": false})


func _al_azar(cuanto: float) -> Vector3:
	return Vector3(_azar.randf_range(-1, 1), _azar.randf_range(-1, 1), _azar.randf_range(-1, 1)) * cuanto


# alto: hacia dónde apunta lo de arriba del cuadro, y cuánto mide. suma: 1 si es luz, 0 si tapa
func _poner(p: Vector3, alto: Vector3, ancho: float, cual: int, edad: float, giro: float, suma: float, color: Color) -> void:
	Estelas3D.poner(_brotes, Transform3D(Vector3(maxf(ancho, 0.001), 0, 0), alto, Vector3(0, 0, 1), p), color, Color(cual, edad, fposmod(giro, TAU), suma))


func _sobre(p: Vector2, alto: float) -> Vector3:
	return Vector3(p.x, maxf(mapa.altura(p.x, p.y), Mapa3D.AGUA) + alto, p.y)


# Una banda de 0 a 1 de vuelta (x) por 0 a 1 de adentro afuera (z): dónde queda cada punto lo dice el sombreador
static func _aro() -> ArrayMesh:
	const FILAS := 6
	var v := PackedVector3Array()
	var t := PackedInt32Array()
	for i in VUELTAS + 1:
		for k in FILAS + 1:
			v.append(Vector3(float(i) / VUELTAS, 0, float(k) / FILAS))
			if i < VUELTAS and k < FILAS:
				var a := i * (FILAS + 1) + k
				t.append_array([a, a + 1, a + FILAS + 1, a + 1, a + FILAS + 2, a + FILAS + 1])
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_INDEX] = t
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	return m


static func _mantel() -> PlaneMesh:
	var p := PlaneMesh.new()
	p.size = Vector2.ONE
	p.subdivide_width = 12
	p.subdivide_depth = 12
	return p
