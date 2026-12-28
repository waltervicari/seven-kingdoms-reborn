# El fuego del dragón: el humo que le sale por la nariz cuando está quieto, el aire que junta, el chorro, la bola en vuelo, el estallido y el suelo que queda chamuscado. Lo tiene
# dioses_cielo3d.gd, que le pasa lo suyo; las luces se las pide a él. Es sólo aspecto. Las láminas de fuego son simuladas: arte/unidades/dragon_fuego.py.
#
# El alcance (ALCANCE) es el de la simulación y se marca siempre igual; brasas, humo y llamitas van según Nivel3D («particulas»). Cada clase de cosa es una orden de dibujo, y
# ninguna si no hay dragón ni nada suyo a la vista. 7k-moderno. GPL-3.0-or-later.
class_name DragonFuego3D
extends Node3D

const ALCANCE := 1.4                 # BUL_RADIUS
const DURA := 2.2                    # el estallido, hasta que se va el humo
const MANCHA := 16.0                 # lo que tarda en irse lo quemado
const MANCHAS := 24                  # cuántas a la vez, como mucho: se van las más viejas
const TOPE := 420                    # brasas y bocanadas a la vez
const FUEGO := Color(1.0, 0.50, 0.16)
const HUMO := Color(0.50, 0.47, 0.45)
const LAMINAS := "res://arte/unidades/dragon_%s.webp"

var cielo: DiosesCielo3D

var _suelos := Estelas3D.nodo("res://sombreadores/dragon_suelo.gdshader", {}, _lamina_de_suelo())
var _humos := Estelas3D.nodo("res://sombreadores/dragon_estallido.gdshader", {"lamina": LAMINAS % "estallido"}, _cartel(Vector3.ZERO))
var _llamitas := Estelas3D.nodo("res://sombreadores/dragon_llama.gdshader", {"lamina": LAMINAS % "llama"}, _cartel(Vector3(0, 0.5, 0)))
var _chorros := Estelas3D.nodo("res://sombreadores/dragon_chorro.gdshader", {"chorro": LAMINAS % "chorro", "cola": LAMINAS % "cola"}, _cartel(Vector3(0, 0.5, 0)))
var _brasas := Estelas3D.nodo("res://sombreadores/dragon_brasa.gdshader", {}, _cartel(Vector3.ZERO))
var _boca := Vector3(0, 0.8, 1.5)    # en la pose de modelado: las dice el .tres
var _garganta := Vector3(0, 0.8, 1.1)
var _nariz := Vector3(0.05, 0.85, 1.6)
var _bocas := {}                     # id -> dónde la tiene en este cuadro
var _salio := {}                     # id de la bola -> de dónde salió
var _reventaron := {}                # id de la bola -> cuándo
var _estallidos: Array[Dictionary] = []
var _quemados: Array[Dictionary] = []
var _sueltas: Array[Dictionary] = []
var _falta := {}                     # de a cuántas toca soltar, y lo que sobró del cuadro anterior
var _azar := RandomNumberGenerator.new()
var _reloj := 0.0
var _delta := 0.0
var _cuantas := 1.0


func _ready() -> void:
	# de abajo para arriba: lo quemado, el fuego, el humo que lo tapa y las brasas
	(_suelos.material_override as ShaderMaterial).render_priority = 0
	(_humos.material_override as ShaderMaterial).render_priority = 2
	(_brasas.material_override as ShaderMaterial).render_priority = 3
	for n: Node in _todos():
		add_child(n)
	_azar.seed = 1066
	var ruta := Unidades.CARPETA + "dragon.tres"
	if ResourceLoader.exists(ruta):
		var m := load(ruta)
		_boca = m.get_meta("boca", _boca)
		_garganta = m.get_meta("garganta", _garganta)
		_nariz = m.get_meta("nariz", _nariz)


func _todos() -> Array:
	return [_suelos, _humos, _llamitas, _chorros, _brasas]


## Antes de poner nada. delta = 0 en pausa.
func empezar(delta: float) -> void:
	_reloj += delta
	_delta = delta
	_cuantas = Nivel3D.de("particulas")
	_bocas.clear()
	for n: MultiMeshInstance3D in _todos():
		n.set_meta("cuantos", 0)


# Cuántas toca soltar en este cuadro, a tantas por segundo, sea cual sea el paso
func _tocan(que: String, por_segundo: float) -> int:
	var v: float = _falta.get(que, 0.0) + por_segundo * _delta * _cuantas
	_falta[que] = v - floorf(v)
	return mini(int(v), 12)


## Lo que lleva encima en este cuadro. t: por dónde va del movimiento, en segundos
func ser(id: int, tropa: Tropa, donde: Transform3D, clip: String, t: float, azar: float) -> void:
	var boca := donde * tropa.punto(_boca, "cabeza", clip, t)
	var garganta := donde * tropa.punto(_garganta, "cabeza", clip, t)
	var para := (boca - garganta).normalized()
	_bocas[id] = boca
	if clip == "morir":
		_se_va(donde, tropa, t)
	elif clip == "atacar_1":
		_escupe(id, boca, garganta, para, t, azar)
	else:
		_respira(id, donde, tropa, clip, t, boca, para)


# Quieto o de viaje: a cada respiro, dos hilos de humo por la nariz, y de a ratos una brasa
func _respira(id: int, donde: Transform3D, tropa: Tropa, clip: String, t: float, boca: Vector3, para: Vector3) -> void:
	var sopla := smoothstep(0.35, 0.9, sin(t * TAU / 3.0)) if clip != "caminar" else 0.45
	for k in _tocan("nariz%d" % id, 30.0 * sopla):
		var lado := 1.0 if _azar.randf() < 0.5 else -1.0
		var p := donde * tropa.punto(Vector3(_nariz.x * lado, _nariz.y, _nariz.z), "cabeza", clip, t)
		_humo(p, para * _azar.randf_range(0.35, 0.65) + donde.basis.x * lado * 0.20 + _al_azar(0.05), _azar.randf_range(1.0, 1.9), 0.15, Color(0.60, 0.57, 0.55), 0.30, 0.52)
	for k in _tocan("chispa%d" % id, 5.0):
		_brasa(boca + _al_azar(0.05), para * 0.25 + _al_azar(0.15) + Vector3.UP * 0.12, _azar.randf_range(0.9, 2.0), 0.040, -0.12)


# 0 a 0,28 s: junta aire y se le prende la garganta. 0,28 a 0,68: el chorro. Después, humo
func _escupe(id: int, boca: Vector3, garganta: Vector3, para: Vector3, t: float, azar: float) -> void:
	var junta := smoothstep(0.0, 0.26, t) * smoothstep(0.36, 0.30, t)
	if junta > 0.0:
		for k in _tocan("junta%d" % id, 110.0):
			var de := boca + para * _azar.randf_range(0.2, 0.7) + _al_azar(0.42)
			var va := maxf(0.31 - t, 0.08)
			_brasa(de, (boca - de) / va, va, 0.034, 0.0)
		cielo.brillo(garganta.lerp(boca, 0.6), 0.95 * junta, Color(FUEGO, 0.55 * junta), 2.2)
		cielo.pedir_luz(2.8 * junta, boca + para * 0.25, FUEGO, 3.4)
	var h := (t - 0.27) / 0.44
	if h > 0.0 and h < 1.0:
		var fuerza := smoothstep(0.0, 0.10, h) * smoothstep(1.0, 0.72, h)
		_poner(_chorros, _acostado(garganta.lerp(boca, 0.45), para, 1.95, 0.95), Color.WHITE, Color(h, azar, 0, 0))
		_poner(_chorros, _acostado(garganta.lerp(boca, 0.55), para, 1.45, 0.62), Color.WHITE, Color(minf(h * 1.15, 1.0), fmod(azar + 0.41, 1.0), 0, 0))
		cielo.brillo(boca + para * 0.30, 1.9 * fuerza, Color(FUEGO, 0.42 * fuerza), 2.0)
		cielo.pedir_luz(4.6 * fuerza, boca + para * 0.5, FUEGO, 5.5)
		for k in _tocan("chorro%d" % id, 85.0 * fuerza):
			_brasa(boca + para * _azar.randf_range(0.0, 0.8) + _al_azar(0.06), para * _azar.randf_range(1.6, 3.6) + _al_azar(0.7), _azar.randf_range(0.4, 1.0), 0.040, 1.1)
	if t > 0.60:
		for k in _tocan("despues%d" % id, 34.0 * smoothstep(1.0, 0.7, t)):
			_humo(boca + _al_azar(0.05), para * 0.55 + Vector3.UP * 0.30 + _al_azar(0.22), _azar.randf_range(1.0, 1.7), 0.24, Color(0.50, 0.47, 0.45), 0.26, 0.55)


# Se deshace de las puntas para adentro: brasas que suben de todo el cuerpo, y el humo
func _se_va(donde: Transform3D, tropa: Tropa, t: float) -> void:
	var va := smoothstep(0.02, 0.30, t) * smoothstep(1.60, 1.0, t)
	var medio := donde * tropa.punto(Vector3(0, 0.45, 0.1), "pecho", "morir", t)
	cielo.brillo(medio, 3.2 * va, Color(FUEGO, 0.22 * va), 1.8)
	cielo.pedir_luz(6.0 * va, medio, FUEGO, 6.0)
	for k in _tocan("morir", 190.0 * va):
		var r := _azar.randf()
		var p: Vector3
		if r < 0.55:
			var l := _azar.randf_range(-1.0, 1.0)
			p = donde * tropa.punto(Vector3(l * 1.7, 0.82, -0.25 + _azar.randf_range(-0.4, 0.5)), ("mano_i" if l > 0.0 else "mano_d"), "morir", t)
		else:
			p = donde * tropa.punto(Vector3(_azar.randf_range(-0.25, 0.25), 0.45, _azar.randf_range(-1.4, 1.4)), "pecho", "morir", t)
		_brasa(p, Vector3(0.10, _azar.randf_range(0.5, 1.5), 0) + _al_azar(0.35), _azar.randf_range(0.7, 1.6), 0.042, -0.5)
	for k in _tocan("morir_humo", 18.0 * va):
		_humo(medio + Vector3(_azar.randf_range(-0.9, 0.9), _azar.randf_range(-0.2, 0.3), _azar.randf_range(-0.9, 0.9)), Vector3(0.05, 0.55, 0) + _al_azar(0.12), _azar.randf_range(1.0, 1.7), 0.75, Color(0.36, 0.33, 0.31), 0.40, 0.45)


## La bola en el aire (PROYECTIL_*), y al llegar
func bola(b: PackedInt32Array, i: int, alfa: float, muere: bool) -> void:
	var id := b[i + Simulacion.PROYECTIL_ID]
	var azar := fmod(id * 0.61803, 1.0)
	var origen := Vector2(Entidades3D.mundo(b[i + Simulacion.PROYECTIL_ORIGEN_X]), Entidades3D.mundo(b[i + Simulacion.PROYECTIL_ORIGEN_Y]))
	var blanco := Vector2(Entidades3D.mundo(b[i + Simulacion.PROYECTIL_BLANCO_X]), Entidades3D.mundo(b[i + Simulacion.PROYECTIL_BLANCO_Y]))
	var fin := cielo._sobre(blanco, 0.35)
	if muere:
		if not _reventaron.has(id):
			_revienta(fin, azar)
		_reventaron[id] = _reloj
		return
	if not _salio.has(id):                   # de qué boca salió: la más cercana. Queda fija, aunque él se mueva
		var de := cielo._sobre(origen, Entidades3D.VUELO + 0.8)
		for k: int in _bocas:
			if Vector2(_bocas[k].x, _bocas[k].z).distance_to(origen) < 3.0:
				de = _bocas[k]
		_salio[id] = {"de": de, "visto": _reloj}
	_salio[id].visto = _reloj
	var desde: Vector3 = _salio[id].de
	var hecho := clampf((b[i + Simulacion.PROYECTIL_PASO] - 1 + alfa) / maxf(b[i + Simulacion.PROYECTIL_PASOS], 1.0), 0.0, 1.0)
	var p := desde.lerp(fin, hecho)
	var rumbo := (fin - desde).normalized()
	var crece := smoothstep(0.0, 0.22, hecho) * 0.65 + 0.35
	var tiembla := 1.0 + 0.06 * sin(_reloj * 41.0 + azar * 9.0)
	_poner(_chorros, _acostado(p + rumbo * 0.36 * crece, -rumbo + Vector3.UP * 0.06, 2.7 * crece, 1.35 * crece), Color.WHITE, Color(0, azar, 1, 0))
	_poner(_chorros, _acostado(p + rumbo * 0.30 * crece, -rumbo + Vector3.UP * 0.02, 1.8 * crece, 1.00 * crece * tiembla), Color(1, 1, 1, 0.8), Color(0, fmod(azar + 0.53, 1.0), 1, 0))
	cielo.brillo(p, 2.2 * crece * tiembla, Color(FUEGO, 0.30), 2.2)
	cielo.pedir_luz(7.0 * crece, p, FUEGO, 6.0)
	for k in _tocan("bola%d" % id, 80.0):
		_brasa(p - rumbo * _azar.randf_range(0.2, 0.7) + _al_azar(0.14), -rumbo * 0.7 + _al_azar(0.65), _azar.randf_range(0.5, 1.2), 0.040, 0.9)
	for k in _tocan("estela%d" % id, 24.0 * smoothstep(0.14, 0.40, hecho)):
		_humo(p - rumbo * 1.3 * crece + _al_azar(0.10), Vector3(0.06, 0.22, 0) + _al_azar(0.10), _azar.randf_range(0.9, 1.6), 0.46, Color(0.40, 0.37, 0.35), 0.26, 0.50)


func _revienta(p: Vector3, azar: float) -> void:
	_estallidos.append({"donde": p, "hace": 0.0, "azar": azar})
	var suelo := cielo._sobre(Vector2(p.x, p.z), 0.0)
	_quemados.append({"donde": suelo, "hace": 0.0, "azar": azar})
	if _quemados.size() > MANCHAS:
		_quemados.pop_front()
	for k in int(46 * _cuantas):
		var a := _azar.randf() * TAU
		var sube := _azar.randf_range(0.4, 2.6)
		_brasa(p + Vector3(cos(a), 0.3, sin(a)) * 0.2, Vector3(cos(a) * _azar.randf_range(0.6, 2.9), sube, sin(a) * _azar.randf_range(0.6, 2.9)), _azar.randf_range(0.6, 1.7), _azar.randf_range(0.035, 0.065), 3.0)


# La bola que se abre y se vuelve humo, con tres más chicas que revientan después alrededor; llamitas que quedan, y la luz
func _estallido(o: Dictionary) -> void:
	var t: float = o.hace
	var h := t / DURA
	var p: Vector3 = o.donde
	var se_ve := smoothstep(1.0, 0.45, h)
	var cuadro := 1.0 - pow(1.0 - h, 1.35)
	_poner(_humos, _de_frente(p + Vector3.UP * (1.30 + 0.25 * h), 3.9 + 0.5 * h), Color(HUMO, lerpf(1.0, 0.72, smoothstep(0.15, 0.40, h)) * se_ve), Color(cuadro, o.azar, 1.0, 0.0))
	for k in 3:
		var ht := (t - 0.05 - 0.07 * k) / (DURA * 0.62)
		if ht > 0.0 and ht < 1.0:
			var a: float = o.azar * TAU + k * TAU / 3.0 + 0.5
			_poner(_humos, _de_frente(p + Vector3(cos(a) * 0.80, 0.62 + 0.2 * ht, sin(a) * 0.80), 1.75 + 0.35 * ht), Color(HUMO.darkened(0.1), 0.66 * smoothstep(1.0, 0.45, ht)),
					Color(1.0 - pow(1.0 - ht, 1.3), fmod(o.azar + 0.31 * k + 0.2, 1.0), 1.0, (k - 1) * 0.35))
	var luz := exp(-3.6 * t) * smoothstep(-0.01, 0.03, t)
	cielo.brillo(p + Vector3.UP * 0.4, 5.0, Color(FUEGO, 0.55 * exp(-7.0 * t)), 2.0)
	cielo.pedir_luz(15.0 * luz, p + Vector3.UP * 0.8, FUEGO, 7.5)
	if t > 0.15 and t < DURA:
		var quedan := int(ceilf(7 * minf(_cuantas, 1.3)))
		for k in quedan:
			var a: float = k * 2.39996 + o.azar * 9.0
			var r := ALCANCE * sqrt((k + 0.7) / quedan) * 0.78
			var c := cielo._sobre(Vector2(p.x + cos(a) * r, p.z + sin(a) * r), -0.02)
			if cielo.mapa.altura(c.x, c.z) < Mapa3D.AGUA:
				continue
			var va := smoothstep(0.15, 0.45, t) * smoothstep(DURA * (0.55 + 0.42 * fmod(k * 0.618, 1.0)), DURA * 0.30, t)
			var talla := (0.42 + 0.30 * fmod(k * 0.37 + o.azar, 1.0)) * va
			if talla > 0.03:
				_poner(_llamitas, Transform3D(Basis().scaled(Vector3(talla, talla * 1.15, talla)), c), Color.WHITE, Color(fmod(o.azar + k * 0.381, 1.0), va, 0, 0))
	for k in _tocan("quema", 16.0 * smoothstep(0.1, 0.5, t) * smoothstep(DURA, 1.0, t)):
		var a := _azar.randf() * TAU
		_brasa(p + Vector3(cos(a), 0, sin(a)) * _azar.randf_range(0.1, 1.0), Vector3(0.08, _azar.randf_range(0.4, 1.1), 0) + _al_azar(0.2), _azar.randf_range(0.8, 1.6), 0.036, -0.25)


## Después de poner todo: lo que estaba pasando sigue, y se manda a la placa.
func subir() -> void:
	for id: int in _reventaron.keys():
		if _reloj - _reventaron[id] > 2.0:
			_reventaron.erase(id)
	for id: int in _salio.keys():
		if _reloj - _salio[id].visto > 2.0:
			_salio.erase(id)
	if _falta.size() > 64:
		_falta.clear()
	for o in _quemados:
		_poner(_suelos, Transform3D(Basis(), o.donde), Color.WHITE, Color(o.hace, o.azar, MANCHA, ALCANCE))
		o.hace += _delta
	# pegando siempre en el mismo lugar, la mancha nueva tapa a la de abajo: sin sacarla se juntaban diez, y era lo que más costaba
	for o in _quemados:
		if o.hace > 0.4 and o.hace < 1.0:
			for v in _quemados:
				if v.hace > o.hace and v.donde.distance_squared_to(o.donde) < 0.36:
					v.hace = MANCHA
	_quemados = _quemados.filter(func(o: Dictionary) -> bool: return o.hace < MANCHA)
	for o in _estallidos:
		_estallido(o)
		o.hace += _delta
	_estallidos = _estallidos.filter(func(o: Dictionary) -> bool: return o.hace < DURA)
	var vivas: Array[Dictionary] = []
	var copos: Array[Array] = []
	for m in _sueltas:
		m.hace += _delta
		if m.hace >= m.dura:
			continue
		vivas.append(m)
		m.va.y -= m.peso * _delta
		m.va *= exp(-(1.1 if m.humo else 0.7) * _delta)
		if not m.humo:                       # el aire las lleva de un lado a otro
			m.va += Vector3(sin(_reloj * 5.0 + m.azar * 40.0), 0, cos(_reloj * 4.3 + m.azar * 57.0)) * 0.9 * _delta
		m.p += m.va * _delta
		var h: float = m.hace / m.dura
		if m.humo:
			copos.append([_de_frente(m.p, m.talla * (0.55 + 1.6 * sqrt(h))), Color(m.color, m.tapa * smoothstep(0.0, 0.15, h) * smoothstep(1.0, 0.35, h)), Color(lerpf(m.desde, 0.88, h), m.azar, 0, m.azar * 6.3 + h * (m.azar - 0.5) * 1.6)])
		else:
			var rapido: float = m.va.length()
			_poner(_brasas, _acostado(m.p, m.va if rapido > 0.05 else Vector3.UP, m.talla * (1.0 + minf(rapido * 0.85, 2.6)), m.talla), Color.WHITE, Color(1.0 - h * h, m.azar, 0, 0))
	_sueltas = vivas
	var ojo := get_viewport().get_camera_3d()
	if ojo and copos.size() > 1:             # de atrás para adelante: la multimalla no los ordena
		var de := ojo.global_position
		copos.sort_custom(func(x: Array, y: Array) -> bool: return x[0].origin.distance_squared_to(de) > y[0].origin.distance_squared_to(de))
	for c in copos:
		_poner(_humos, c[0], c[1], c[2])
	for n: MultiMeshInstance3D in _todos():
		Estelas3D.subir_uno(n)


func _brasa(p: Vector3, va: Vector3, dura: float, talla: float, peso: float) -> void:
	if _sueltas.size() < TOPE * _cuantas:
		_sueltas.append({"p": p, "va": va, "hace": 0.0, "dura": dura, "talla": talla * _azar.randf_range(0.5, 1.15), "peso": peso, "humo": false, "azar": _azar.randf()})


# desde: por qué cuadro del estallido empieza el jirón
func _humo(p: Vector3, va: Vector3, dura: float, talla: float, color: Color, tapa: float, desde: float) -> void:
	if _sueltas.size() < TOPE * _cuantas:
		_sueltas.append({"p": p, "va": va, "hace": 0.0, "dura": dura, "talla": talla * _azar.randf_range(0.8, 1.25), "peso": -0.10, "humo": true, "color": color, "tapa": tapa, "desde": desde, "azar": _azar.randf()})


func _al_azar(cuanto: float) -> Vector3:
	return Vector3(_azar.randf_range(-1, 1), _azar.randf_range(-1, 1), _azar.randf_range(-1, 1)) * cuanto


static func _poner(n: MultiMeshInstance3D, t: Transform3D, c: Color, propio: Color) -> void:
	Estelas3D.poner(n, t, c, propio)


static func _de_frente(p: Vector3, talla: float) -> Transform3D:
	return DiosesCielo3D._de_frente(p, talla)


static func _acostado(desde: Vector3, para: Vector3, largo: float, ancho: float) -> Transform3D:
	return DiosesCielo3D._acostado(desde, para, largo, ancho)


static func _cartel(medio: Vector3) -> QuadMesh:
	return DiosesCielo3D._cartel(medio)


# Pegada al relieve por su sombreador: con puntos de sobra para doblarse en una cuesta
static func _lamina_de_suelo() -> PlaneMesh:
	var p := PlaneMesh.new()
	p.size = Vector2.ONE * (ALCANCE * 3.1)
	p.subdivide_width = 18
	p.subdivide_depth = 18
	return p
