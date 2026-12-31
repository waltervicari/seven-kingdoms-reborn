# Lo que Thor lleva encima y lo que hace con su poder. Es sólo aspecto: sale de la foto, y no le contesta nada a la simulación.
#
#   en calma    va en una nube de tormenta con volumen, que relampaguea por dentro y gotea; a Mjölnir le corren arcos y chispas
#   su poder    se carga (los arcos suben de la nube al martillo), le baja un rayo del cielo a los 0,25 s, y al descargar el golpe corre una onda por el suelo
#   tormenta    los rayos caen donde pegaron: la foto no trae el casillero, pero el rayo deja huella (los tres por tres de árboles que prende, y lo que les saca a los
#               edificios y a las unidades), y de ahí se lo saca. El que no dejó huella pegó en tierra pelada, vaya a saber dónde: corre entre las nubes y no toca el suelo
#   tornado     un embudo de polvo con volumen, donde lo dice la foto, que arranca tierra, ramas y piedras
#   se va       alza el martillo, la nube sube y lo tapa, sale un rayo para arriba y no queda nadie
#
# Todo anda con su propio reloj, así que en pausa se queda quieto. Cada clase de cosa es una orden de dibujo, y ninguna si no hay. Lo usa dioses_cielo3d.gd. Cuánto de cada
# cosa: Nivel3D, «particulas». 7k-moderno. GPL-3.0-or-later.
class_name Thor3D
extends Node3D

const CIELO := 10.5                  # desde qué altura cae un rayo
const VARIOS := 6                    # rayos distintos
const ARCOS := 3
const TOPE := 460                    # chispas y bocanadas sueltas a la vez
const AZUL := Color(0.50, 0.74, 1.0)
const LILA := Color(0.62, 0.66, 1.0)
const QUEMA := 14.0                  # lo que dura en el suelo la marca de un rayo
const AVISA := 106                   # la señal del rayo (SimEstado.rayo) baja de a uno: relampaguea desde 108, y pega en el paso que la deja en 105
const ATACA := 5                     # UNIDAD_ACCION
const HUELLA := [12, 13]             # lo que saca un rayo: 50 / ATTACK_SLOW_DOWN, redondeado
const RUIDO := "res://arte/unidades/thor_ruido.png"
const HUMO := {"humo": "res://arte/normandos/humo_color.webp"}

var mapa: Mapa3D                     # sin él, el suelo está en 0

var _nubes := Estelas3D.nodo("res://sombreadores/thor_nube.gdshader", {}, _caja())
var _embudos := Estelas3D.nodo("res://sombreadores/thor_tornado.gdshader", {}, _caja())
var _suelo := Estelas3D.nodo("res://sombreadores/thor_suelo.gdshader", {}, _caja())
var _humos := Estelas3D.nodo("res://sombreadores/thor_humo.gdshader", HUMO, QuadMesh.new())
var _halos := Estelas3D.nodo("res://sombreadores/thor_halo.gdshader", {}, QuadMesh.new())
var _chispas := Estelas3D.nodo("res://sombreadores/thor_chispa.gdshader", {}, _trazo())
var _rayos: Array[MultiMeshInstance3D] = []      # uno por dibujo: los primeros VARIOS bajan, los otros son arcos
var _luces: Array[OmniLight3D] = []
var _relampago := 0.0                # cuánto aclara todo un rayo: se le suma al sol, que otra luz entera costaba un milisegundo
var _piden: Array[Array] = []        # las luces de este cuadro: [cuánta, dónde, hasta dónde]
var _sueltas: Array[Dictionary] = [] # lo que vuela
var _pasan: Array[Dictionary] = []   # lo que está pasando: {que, donde, hace, dura, azar}
var _suyos := {}                     # id -> {martillo, viento, prende, golpeo, visto}
var _tornados := {}                  # id -> cuándo apareció
var _antes := {}                     # lo que había justo antes de que pegara un rayo
var _senal := 0
var _tormenta := 0                   # cuántas fotos más se ve oscuro
var _nublado := -1.0                 # de 0 a 1. Menos que cero: todavía no se vio ninguna foto
var _azar := RandomNumberGenerator.new()
var _reloj := 0.0
var _delta := 0.0
var _cuanto := 1.0
var _medio := Vector2.ZERO
var _radio := 12.0
var _listo := false


func _ready() -> void:
	_azar.seed = 1997
	for n in [_suelo, _nubes, _embudos, _humos, _halos, _chispas]:
		add_child(n)
	_suelo.material_override.render_priority = 0
	_halos.material_override.render_priority = 2
	_chispas.material_override.render_priority = 2


# Lo que pesa se arma la primera vez que hace falta: una partida sin Thor no lo paga
func _armar() -> void:
	if _listo:
		return
	_listo = true
	var ruido: Texture3D = load(RUIDO)
	for n in [_nubes, _embudos, _suelo]:
		n.material_override.set_shader_parameter("ruido_", ruido)
	var azar := RandomNumberGenerator.new()
	for k in VARIOS + ARCOS:
		azar.seed = 793 + k
		var n := Estelas3D.nodo("res://sombreadores/thor_rayo.gdshader", {}, _un_rayo(azar, k >= VARIOS))
		n.material_override.render_priority = 2
		add_child(n)
		_rayos.append(n)
	for k in 3:
		var l := OmniLight3D.new()
		l.visible = false
		l.shadow_enabled = false
		l.light_color = Color(0.60, 0.80, 1.0)
		l.omni_attenuation = 1.3
		add_child(l)
		_luces.append(l)


func _todos() -> Array:
	return [_suelo, _nubes, _embudos, _humos, _halos, _chispas] + _rayos


## Antes de poner nada. delta = 0 en pausa. medio y radio: qué parte del mapa se ve.
func empezar(delta: float, medio: Vector2, radio: float) -> void:
	_reloj += delta
	_delta = delta
	_medio = medio
	_radio = radio
	_cuanto = float(Nivel3D.de("particulas"))
	_piden.clear()
	for n: MultiMeshInstance3D in _todos():
		n.set_meta("cuantos", 0)


# ---------- la tormenta

## En cada foto. senal: SimEstado.rayo, que en 108 relampaguea y al bajar de 106 ya pegó. sim: de ahí se saca dónde.
func tormenta(senal: int, truena: bool, lluvia: int, sim: Simulacion) -> void:
	_tormenta = 40 if (senal > 0 or truena) and lluvia > 5 else maxi(_tormenta - 1, 0)
	if _nublado < 0.0:                       # la partida empieza en medio de una: el cielo ya está oscuro, también en pausa
		_nublado = 1.0 if _tormenta > 0 else 0.0
	if senal >= AVISA and senal <= 110:
		_armar()
		if _senal < 108 or _senal > 108:
			if senal == 108:                 # el cielo avisa
				_pasan.append({"que": "aviso", "donde": Vector3.ZERO, "hace": 0.0, "dura": 0.45, "azar": _azar.randf()})
		_antes = _lo_que_hay(sim)
	elif senal < AVISA and _senal >= AVISA and _senal <= 110 and _antes:
		var donde: Variant = _donde_pego(sim)
		if donde is Vector3:
			if Vector2(donde.x, donde.z).distance_to(_medio) < _radio * 1.6:
				caer(Vector2(donde.x, donde.z), donde.y)
		else:
			_entre_nubes()
		_antes = {}
	_senal = senal


## Para guardarlo con la partida (caidos3d.gd): cuánto se oscureció el cielo, y cuántas fotos más.
func guardar() -> Array:
	return [maxf(_nublado, 0.0), _tormenta]


## Después de la primera foto. Pasaron tantos segundos, y tantos pasos, desde que se guardó.
func recordar(q: Array, segundos: float, pasos: int) -> void:
	_tormenta = maxi(_tormenta, int(q[1]) - pasos)
	_nublado = move_toward(q[0], 1.0 if _tormenta > 0 else 0.0, segundos * 0.8)


## Un rayo en ese lugar del mundo. alto: a cuánto del suelo le pega a lo que hay ahí
func caer(p: Vector2, alto := 0.0) -> void:
	_armar()
	_pasan.append({"que": "rayo", "donde": _sobre(p, 0.0), "alto": alto, "hace": 0.0, "dura": QUEMA, "azar": _azar.randf(), "corre": Vector3(_azar.randf_range(-2.2, 2.2), CIELO, _azar.randf_range(-2.4, -0.6))})


# El que no se sabe dónde pegó
func _entre_nubes() -> void:
	var a := _azar.randf() * TAU
	var p := _medio + Vector2(cos(a), sin(a)) * minf(_radio, 12.0) * _azar.randf_range(0.03, 0.20)      # cerca de él: más lejos parecía un rayo acostado sobre la tropa
	_pasan.append({"que": "alto", "donde": _sobre(p, 6.4), "hace": 0.0, "dura": 0.5, "azar": _azar.randf(), "corre": Vector3(_azar.randf_range(4.0, 8.0) * (1.0 if _azar.randf() < 0.5 else -1.0), _azar.randf_range(-0.6, 1.4), _azar.randf_range(-3.0, 1.0))})


func _lo_que_hay(sim: Simulacion) -> Dictionary:
	return {"foto": sim.numero_de_foto(), "fuego": sim.capa(Simulacion.CAPA_FUEGO), "gente": _vidas(sim.unidades(), Simulacion.UNIDAD_CAMPOS, Simulacion.UNIDAD_ID, Simulacion.UNIDAD_VIDA),
			"casas": _vidas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS, Simulacion.EDIFICIO_ID, Simulacion.EDIFICIO_VIDA)}


static func _vidas(de: PackedInt32Array, campos: int, id: int, vida: int) -> Dictionary:
	var r := {}
	for i in range(0, de.size(), campos):
		r[de[i + id]] = de[i + vida]
	return r


# World::lightning_strike le pega a un cuadrado de tres por tres: les pone 80 de fuego a sus árboles y 5 al medio de los edificios, y les saca lo mismo a todos los que toca.
# De ahí sale el lugar, en el mundo, o null si no tocó nada; la Y es a qué altura le pega: la copa, el techo o la cabeza
func _donde_pego(sim: Simulacion) -> Variant:
	var fuego := sim.capa(Simulacion.CAPA_FUEGO)
	var suma := Vector2.ZERO
	var son := 0
	for p in sim.parches(Simulacion.CAPA_FUEGO, _antes.foto):
		for k in Simulacion.PARCHE * Simulacion.PARCHE:
			var x: int = p % Simulacion.PARCHES * Simulacion.PARCHE + k % Simulacion.PARCHE
			var y: int = p / Simulacion.PARCHES * Simulacion.PARCHE + k / Simulacion.PARCHE
			var c := y * Simulacion.MAPA + x
			if fuego[c] >= 60 and _antes.fuego[c] < fuego[c] - 30:
				suma += Vector2(x + 0.5, y + 0.5)
				son += 1
	if son and son <= 9:
		return Vector3(suma.x / son - Mapa3D.MITAD, 1.3, suma.y / son - Mapa3D.MITAD)
	# un golpe de una pelea también puede sacar 12: vale sólo si uno solo, o varios que entran juntos en el cuadro, perdieron eso y nadie más
	var alli: Array[Rect2] = []
	var alto := 0.5
	var e := sim.edificios()
	for i in range(0, e.size(), Simulacion.EDIFICIO_CAMPOS):
		if _antes.casas.get(e[i + Simulacion.EDIFICIO_ID], -1) - e[i + Simulacion.EDIFICIO_VIDA] in HUELLA:
			var desde := Vector2(e[i + Simulacion.EDIFICIO_X1], e[i + Simulacion.EDIFICIO_Y1])
			alli.append(Rect2(desde, Vector2(e[i + Simulacion.EDIFICIO_X2] + 1, e[i + Simulacion.EDIFICIO_Y2] + 1) - desde))
			alto = 1.8
	var u := sim.unidades()
	for i in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
		if _antes.gente.get(u[i + Simulacion.UNIDAD_ID], -1) - u[i + Simulacion.UNIDAD_VIDA] in HUELLA:
			if u[i + Simulacion.UNIDAD_ACCION] == ATACA:
				return null                  # hay una pelea: no se sabe de quién fue el golpe
			alli.append(Rect2(u[i + Simulacion.UNIDAD_X] / 32, u[i + Simulacion.UNIDAD_Y] / 32, 1, 1))
	if alli.is_empty():
		return null
	var cabe := alli[0].grow(2.0)            # dónde puede estar el medio: a no más de uno de cada uno de ellos
	for r in alli:
		cabe = cabe.intersection(r.grow(1.0))
	return Vector3(cabe.get_center().x - Mapa3D.MITAD, alto, cabe.get_center().y - Mapa3D.MITAD) if cabe.has_area() else null


# ---------- él

## Usó su poder: el rayo le cae a él. id: el suyo
func lanzar(id: int, donde: Vector3) -> void:
	_armar()
	_pasan.append({"que": "llamado", "donde": donde, "de": id, "hace": 0.0, "dura": 1.6, "azar": _azar.randf()})


## Lo que lleva encima en este cuadro. t: por dónde va del movimiento
func ser(id: int, tropa: Tropa, donde: Transform3D, clip: String, t: float, azar: float) -> void:
	_armar()
	if not _suyos.has(id) and tropa._cerca.material_override.has_meta("ejes"):
		var e: Array = tropa._cerca.material_override.get_meta("ejes")
		_eje_x = e[0]
		_eje_y = e[1]
		_eje_z = _eje_x.cross(_eje_y)
	var s: Dictionary = _suyos.get_or_add(id, {"martillo": donde.origin, "viento": 0.0, "prende": 0.0, "golpeo": false, "visto": 0.0})
	s.visto = _reloj
	for n: MultiMeshInstance3D in [tropa._cerca, tropa._juego, tropa._lejos]:
		if n:
			n.material_override.set_shader_parameter("reloj", _reloj)
			n.material_override.set_shader_parameter("golpe", Vector3(tropa.clips.atacar_1[0], tropa.clips.morir[0], Tropa.FPS))
	var muere := clip == "morir"
	var sube := smoothstep(0.30, 1.10, t) + smoothstep(1.15, 1.80, t) if muere else 0.0
	if muere and t > 1.85:
		return
	var carga := smoothstep(0.0, 0.25, t) * smoothstep(1.0, 0.50, t) if clip.begins_with("atacar") else 0.0
	s.viento = lerpf(s.viento, 1.0 if clip == "caminar" else 0.0, 1.0 - exp(-3.0 * _delta))
	s.prende = maxf(s.prende * exp(-9.0 * _delta), 0.0)
	# relampaguea adentro de la nube, de a ratos y sin compás; con el poder, seguido
	var ritmo := _reloj * 1.7 + azar * 9.0
	var destello := (0.35 + 0.65 * _dado(floorf(ritmo) + 3.0)) * smoothstep(0.30, 0.0, fposmod(ritmo, 1.0)) * float(_dado(floorf(ritmo)) > 0.52)
	destello = maxf(maxf(destello, s.prende), carga * (0.6 + 0.4 * sin(_reloj * 40.0)))
	if muere:
		destello = maxf(destello, smoothstep(0.5, 1.05, t) * smoothstep(1.5, 1.15, t))
	var crece := minf(sube, 1.0)
	var talla := maxf(donde.basis.x.length() - 1.0, 0.0)
	_poner(_nubes, donde * Transform3D(Basis.from_scale(Vector3(3.1, lerpf(1.5, 3.5, crece), 2.8)), Vector3(0, lerpf(0.17, 1.22, crece), 0)), Color(0, talla, s.viento, 1.0),
			Color(_reloj, azar, destello, sube))
	_piden.append([2.2 * destello, donde * Vector3(0, 0.05, 0.4), 3.2])
	var cabeza := donde * tropa.punto(tropa.reposo("martillo"), "martillo", clip, t)
	var antes: Vector3 = s.martillo
	s.martillo = cabeza
	if muere:
		if t > 1.08 and not s.golpeo:
			s.golpeo = true
			_pasan.append({"que": "se_va", "donde": donde * Vector3(0, 0.95, 0), "hace": 0.0, "dura": 0.6, "azar": _azar.randf()})
		if t > 0.8:
			return
	_arma(tropa, donde, clip, t, azar, carga, cabeza)
	# la lluvia que se le escurre a la nube
	if _toca(14.0):
		var a := _azar.randf() * TAU
		var r := sqrt(_azar.randf()) * 0.85
		_soltar("gota", donde * Vector3(cos(a) * r, -0.12, sin(a) * r * 0.8), Vector3(0, -2.6, 0), 0.55, 0.012, Color(0.66, 0.74, 0.84, 0.34), 5.0)
	if clip.begins_with("atacar"):
		if carga > 0.2 and _delta > 0.0:           # el aire que se quema detrás del martillo
			var va := cabeza - antes
			if va.length() > 0.04 and va.length() < 1.5:
				_soltar("estela", cabeza, va, 0.22, 0.075, Color(AZUL, 0.55 * carga), 0.0)
		if t >= 0.46 and t < 0.8 and not s.golpeo:
			s.golpeo = true
			_pasan.append({"que": "descarga", "donde": cabeza, "hace": 0.0, "dura": 1.3, "azar": _azar.randf()})
	else:
		s.golpeo = false


# Lo que le corre por el arma: arcos entre dos puntos de la cabeza, o de la nube al martillo cuando se carga; y chispas que caen
func _arma(tropa: Tropa, donde: Transform3D, clip: String, t: float, azar: float, carga: float, cabeza: Vector3) -> void:
	var reposo := tropa.reposo("martillo")
	var punta := func(k: float) -> Vector3:      # un punto cualquiera de la cabeza de Mjölnir, siempre el mismo para el mismo número
		var largo := (_dado(k) * 2.0 - 1.0) * 0.25
		var a := _dado(k + 0.5) * TAU
		return donde * tropa.punto(reposo + _eje_x * largo + (_eje_y * cos(a) + _eje_z * sin(a)) * 0.120, "martillo", clip, t)
	var cada := 9.0 if carga > 0.1 else 3.2
	for k in (3 if carga > 0.1 else 2):
		var f := _reloj * cada + azar * 7.0 + k * 0.37
		var n := floorf(f) + k * 31.0
		if _dado(n * 1.7) > (0.05 if carga > 0.1 else 0.55):
			var hace := fposmod(f, 1.0) / cada
			_arco(punta.call(n), punta.call(n + 0.3), int(n), hace, 0.22 if carga < 0.1 else 0.11, 0.0055 + 0.004 * carga)
	if carga > 0.05:
		for k in 3:                              # suben de la nube
			var f := _reloj * 7.0 + k * 0.33
			var n := floorf(f) + k * 17.0
			var a := _dado(n) * TAU
			_arco(donde * Vector3(cos(a) * 0.75, 0.22, sin(a) * 0.65), cabeza, int(n), fposmod(f, 1.0) / 7.0, 0.14, 0.008 * carga)
	var late := 0.10 + 0.05 * sin(_reloj * 2.1)
	_poner(_halos, _de_frente(cabeza, 0.85 + 0.75 * carga), Color(AZUL, late + 0.45 * carga), Color(2.6 - 0.8 * carga, _reloj * 0.6, 0.8 * carga, 0))
	_piden.append([0.40 + 3.4 * carga, cabeza + Vector3.UP * 0.1, 2.2 + 3.0 * carga])
	if _toca(5.0 + 60.0 * carga):
		_soltar("chispa", punta.call(_azar.randf() * 97.0), _al_azar(0.7 + 1.6 * carga) + Vector3.UP * 0.5, _azar.randf_range(0.25, 0.6), 0.011, Color(0.66, 0.84, 1.0), 3.2)


# Los ejes de Mjölnir en la pose de modelado, en los de Godot: a lo largo de la cabeza, y los otros dos. Los escribe thor.py en el .tres
var _eje_x := Vector3.RIGHT
var _eje_y := Vector3.UP
var _eje_z := Vector3.BACK


func _llamado(o: Dictionary) -> void:
	var p: Vector3 = _suyos[o.de].martillo if _suyos.has(o.de) else o.donde      # sigue pegado al martillo mientras lo baja
	if o.hace == 0.0:
		for k in int(34 * _cuanto):
			_soltar("chispa", p, Vector3(_azar.randf_range(-1, 1), _azar.randf_range(-0.3, 1.0), _azar.randf_range(-1, 1)).normalized() * _azar.randf_range(1.2, 4.2), _azar.randf_range(0.3, 0.9), 0.014, Color(0.72, 0.87, 1.0), 4.5)
		if _suyos.has(o.de):
			_suyos[o.de].prende = 1.6
	var suelo := _sobre(Vector2(p.x, p.z), 0.0)
	for k in 3:                              # el que manda, y dos que lo siguen de más lejos
		var va: float = o.hace - k * 0.13
		if va >= 0.0 and va < 0.6:
			_rayo_entre(p, p + Vector3([0.7, -3.0, 2.8][k], CIELO, [-1.6, -2.2, -0.4][k]), int(o.azar * 60.0) + k, va, 0.6, 0.021 if k == 0 else 0.011)
	var luz := exp(-5.0 * o.hace) + 0.6 * exp(-14.0 * absf(o.hace - 0.18))
	_poner(_halos, _de_frente(p, 3.0), Color(AZUL, 0.60 * luz), Color(3.4, o.azar * 6.0, 1.0, 0))
	_piden.append([7.0 * luz, p + Vector3.UP * 0.6, 10.0])
	_alumbrar(1.2 * luz)
	if o.hace < 1.2:
		_marcar(suelo, 9.0, Color(LILA, 0.55), Color(o.hace / 1.2, o.azar, 3, 0))      # la onda: de acá sale la tormenta


# Descarga el martillo: el trueno levanta el polvo de abajo
func _descarga(o: Dictionary) -> void:
	var h: float = o.hace / o.dura
	var suelo := _sobre(Vector2(o.donde.x, o.donde.z), 0.0)
	if o.hace == 0.0:
		for k in int(16 * _cuanto):
			var a := _azar.randf() * TAU
			_soltar("humo", suelo + Vector3(cos(a), 0.10, sin(a)) * 0.5, Vector3(cos(a), 0.12, sin(a)) * _azar.randf_range(1.2, 2.6), _azar.randf_range(0.8, 1.3), _azar.randf_range(0.5, 0.9), Color(0.55, 0.49, 0.40, 0.34), 0.0)
	_marcar(suelo, 3.0, Color(0.62, 0.55, 0.45, 0.65), Color(h, o.azar, 2, 0))


func _se_va(o: Dictionary) -> void:
	if o.hace == 0.0:
		for k in int(26 * _cuanto):
			_soltar("chispa", o.donde + _al_azar(0.5), _al_azar(2.4) + Vector3.UP * 2.0, _azar.randf_range(0.3, 0.9), 0.013, Color(0.72, 0.87, 1.0), 2.5)
	_rayo_entre(o.donde, o.donde + Vector3(0.9, CIELO, -1.4), int(o.azar * 60.0), o.hace, 0.6, 0.019)
	var luz := exp(-6.0 * o.hace)
	_poner(_halos, _de_frente(o.donde, 4.0), Color(AZUL, 0.8 * luz), Color(2.0, 0, 0, 0))
	_piden.append([12.0 * luz, o.donde, 8.0])
	_alumbrar(1.0 * luz)


# ---------- el rayo que cae

func _rayo(o: Dictionary) -> void:
	var p: Vector3 = o.donde
	var pega: Vector3 = p + Vector3.UP * o.alto
	if o.hace < 0.7:
		_rayo_entre(pega, p + o.corre, int(o.azar * 60.0), o.hace, 0.7, 0.021)
	var s := maxf(o.hace - 0.07, 0.0)        # ya tocó
	if o.hace >= 0.07 and not o.has("toco"):
		o.toco = true
		for k in int(30 * _cuanto):
			var a := _azar.randf() * TAU
			_soltar("chispa", pega + Vector3.UP * 0.05, Vector3(cos(a), _azar.randf_range(0.6, 2.6), sin(a)) * _azar.randf_range(0.9, 2.6), _azar.randf_range(0.3, 0.8), 0.014, Color(0.80, 0.90, 1.0) if k % 3 else Color(1.0, 0.66, 0.30), 7.0)
		for k in int(14 * _cuanto):          # terrones
			var a := _azar.randf() * TAU
			_soltar("tierra", p + Vector3.UP * 0.05, Vector3(cos(a), _azar.randf_range(1.6, 3.4), sin(a)) * _azar.randf_range(0.6, 1.3), _azar.randf_range(0.6, 1.0), 0.030, Color(0.26, 0.20, 0.14), 8.0)
		for k in int(9 * _cuanto):           # el polvo que salta, y después el humo que sube
			var a := _azar.randf() * TAU
			_soltar("humo", pega + Vector3(cos(a), 0.15, sin(a)) * 0.2, Vector3(cos(a) * 1.1, _azar.randf_range(0.2, 0.9), sin(a) * 1.1), _azar.randf_range(0.8, 1.4), _azar.randf_range(0.5, 0.9), Color(0.50, 0.44, 0.36, 0.55), 0.0)
	if s > 0.0 and s < 3.5 and _toca(9.0 * smoothstep(3.5, 0.5, s)):
		_soltar("humo", pega + Vector3(_azar.randf_range(-0.15, 0.15), 0.08, _azar.randf_range(-0.15, 0.15)), Vector3(0.16, _azar.randf_range(0.35, 0.6), 0.03), _azar.randf_range(1.6, 2.4), _azar.randf_range(0.35, 0.6), Color(0.30, 0.29, 0.29, 0.42), -0.05)
	if o.hace < 0.07:
		return
	if s < 0.6:
		var luz := exp(-16.0 * s) + 0.75 * float(s > 0.11) * exp(-15.0 * (s - 0.11)) + 0.5 * float(s > 0.24) * exp(-9.0 * (s - 0.24))      # late con el trazo
		_poner(_halos, _de_frente(pega + Vector3.UP * 0.12, 3.0), Color(AZUL, luz), Color(2.2, o.azar * 6.0, 1.2, 0))
		_marcar(p, 3.4, Color(AZUL, 0.9 * luz), Color(s, o.azar, 1, 0))
		_piden.append([15.0 * luz, pega + Vector3.UP * 0.8, 9.0])
		_alumbrar(1.4 * luz)
	if s < 0.9:
		_marcar(p, 1.7, Color(0.62, 0.55, 0.45, 0.7), Color(s / 0.9, o.azar, 2, 0))
	_marcar(p, 0.95, Color(1, 1, 1, 0.95), Color(s / QUEMA, o.azar, 0, 0))


func _aviso(o: Dictionary) -> void:
	var h: float = o.hace
	_alumbrar(0.75 * (exp(-22.0 * h) + 0.8 * float(h > 0.13) * exp(-14.0 * (h - 0.13))))


func _alto(o: Dictionary) -> void:
	_rayo_entre(o.donde - o.corre / 2.0, o.donde + o.corre / 2.0, int(o.azar * 60.0), o.hace, 0.5, 0.012)
	_alumbrar(0.6 * exp(-7.0 * o.hace))


# ---------- el tornado

## Un tornado, en su lugar. queda: cuadros que le quedan
func tornado(id: int, p: Vector2, queda: int) -> void:
	_armar()
	var azar := fmod(id * 0.61803, 1.0)
	if not _tornados.has(id):
		_tornados[id] = [_reloj, _reloj]
	_tornados[id][1] = _reloj
	var va := smoothstep(0.0, 1.4, _reloj - _tornados[id][0]) * smoothstep(0.0, 16.0, queda)
	var pie := _sobre(p, 0.0)
	var ritmo := _reloj * 1.3 + azar * 5.0
	var destello := smoothstep(0.25, 0.0, fposmod(ritmo, 1.0)) * float(_dado(floorf(ritmo)) > 0.45)
	_poner(_embudos, Transform3D(Basis.from_scale(Vector3(3.6, 3.9, 3.6)), pie + Vector3.UP * 1.9), Color(0.44, 0.36, 0.26), Color(_reloj, azar, destello, va))
	_marcar(pie, 1.6, Color(0.50, 0.42, 0.32, 0.50 * va), Color(fposmod(_reloj * 0.9, 1.0), azar, 2, 0))
	_piden.append([2.4 * destello * va, pie + Vector3.UP * 2.4, 4.0])
	if _toca(30.0 * va):                     # lo que arranca: gira, sube y sale despedido
		var a := _azar.randf() * TAU
		_soltar("gira", pie, Vector3(a, _azar.randf_range(0.7, 1.5), _azar.randf_range(4.5, 7.5)), _azar.randf_range(1.0, 2.0), _azar.randf_range(0.014, 0.034), Color(0.24, 0.18, 0.12) if _azar.randf() < 0.7 else Color(0.34, 0.42, 0.18), 0.0)
	if _toca(16.0 * va):
		var a := _azar.randf() * TAU
		_soltar("humo", pie + Vector3(cos(a) * 0.5, 0.10, sin(a) * 0.5), Vector3(cos(a) * 0.7 - sin(a) * 1.5, 0.25, sin(a) * 0.7 + cos(a) * 1.5), _azar.randf_range(0.8, 1.3), _azar.randf_range(0.45, 0.8), Color(0.52, 0.44, 0.34, 0.40), 0.0)


# ---------- lo común

# clase: chispa, tierra, gota, estela, gira (alrededor de un pie: el ángulo, lo que sube y lo que da vuelta) o humo
func _soltar(clase: String, p: Vector3, va: Vector3, dura: float, talla: float, color: Color, peso: float) -> void:
	if _sueltas.size() < TOPE * _cuanto:
		_sueltas.append({"clase": clase, "p": p, "va": va, "hace": 0.0, "dura": dura, "talla": talla, "color": color, "peso": peso, "azar": _azar.randf()})


# Si toca soltar una en este cuadro, con tantas por segundo
func _toca(por_segundo: float) -> bool:
	return _delta > 0.0 and _azar.randf() < _delta * por_segundo * _cuanto


func _volar() -> void:
	var vivas: Array[Dictionary] = []
	for m in _sueltas:
		m.hace += _delta
		if m.hace >= m.dura:
			continue
		vivas.append(m)
		var h: float = m.hace / m.dura
		if m.clase == "gira":
			var y: float = m.va.y * m.hace * (1.0 + m.hace)
			var r: float = 0.30 + 0.16 * y + 0.7 * h * h * m.azar
			var a: float = m.va.x + m.va.z * m.hace
			var p: Vector3 = m.p + Vector3(cos(a) * r, 0.08 + y, sin(a) * r)
			_trazar(p, Vector3(-sin(a), 0.25, cos(a)) * m.talla * 2.6, m.talla, Color(m.color, 1.0 - h * h * h), 1.0)
			continue
		if m.clase == "humo":
			m.va *= exp(-1.6 * _delta)
			m.va.y -= m.peso * _delta
			m.p += m.va * _delta
			var luz := 0.0
			for q in _piden:
				luz = maxf(luz, q[0] * 0.03 * clampf(1.0 - m.p.distance_to(q[1]) / q[2], 0.0, 1.0))
			_poner(_humos, _de_frente(m.p, m.talla * (0.65 + 1.5 * sqrt(h))), m.color, Color(h, m.azar, luz, 0))
			continue
		if m.clase == "estela":
			_trazar(m.p, m.va * 1.15, m.talla * (1.0 - h), Color(m.color, m.color.a * (1.0 - h)), 0.0)
			continue
		m.va.y -= m.peso * _delta
		m.va *= exp(-0.9 * _delta)
		m.p += m.va * _delta
		if mapa and m.clase != "gota" and m.va.y < 0.0:      # rebota en el suelo
			var piso := maxf(mapa.altura(m.p.x, m.p.z), Mapa3D.AGUA) + 0.02
			if m.p.y < piso:
				m.p.y = piso
				m.va = Vector3(m.va.x * 0.5, -m.va.y * 0.35, m.va.z * 0.5)
		if m.clase == "tierra":
			_trazar(m.p, m.va.normalized() * m.talla * 1.8, m.talla, Color(m.color, 1.0 - h * h * h), 1.0)
		elif m.clase == "gota":
			_trazar(m.p, m.va * 0.045, m.talla, m.color, 1.0)
		else:
			_trazar(m.p, m.va * 0.055, m.talla, Color(m.color.lerp(Color(0.35, 0.50, 1.0) if m.color.b > 0.6 else Color(1.0, 0.25, 0.05), h), 1.0 - h * h), 0.0)
	_sueltas = vivas


func _trazar(p: Vector3, va: Vector3, ancho: float, color: Color, mate: float) -> void:
	_poner(_chispas, _acostado(p - va, va, maxf(va.length(), ancho * 3.0), ancho * 1.4), color, Color(mate, 0, 0, 0))


## Después de poner todo: lo que estaba pasando sigue, y se manda a la placa.
func subir() -> void:
	_relampago = 0.0
	if _listo:
		var siguen: Array[Dictionary] = []
		for o in _pasan:
			match o.que:
				"rayo": _rayo(o)
				"llamado": _llamado(o)
				"descarga": _descarga(o)
				"aviso": _aviso(o)
				"alto": _alto(o)
				"se_va": _se_va(o)
			o.hace += maxf(_delta, 1e-6)
			if o.hace < o.dura:
				siguen.append(o)
		_pasan = siguen
		_volar()
		for de: Dictionary in [_suyos, _tornados]:
			for id: int in de.keys():
				if _reloj - (de[id].visto if de == _suyos else de[id][1]) > 3.0:
					de.erase(id)
		_piden.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
		for k in _luces.size():
			var l := _luces[k]
			l.visible = k < _piden.size() and _piden[k][0] > 0.05
			if l.visible:
				l.light_energy = _piden[k][0]
				l.position = _piden[k][1]
				l.omni_range = _piden[k][2]
	_nublar()
	for n: MultiMeshInstance3D in _todos():
		Estelas3D.subir_uno(n)


func _nublar() -> void:
	_nublado = move_toward(maxf(_nublado, 0.0), 1.0 if _tormenta > 0 else 0.0, _delta * 0.8)
	Luz3D.tormenta = 1.0 - 0.50 * _nublado
	Luz3D.relampago = 1.1 * _relampago
	var sol := Luz3D.sol
	if is_instance_valid(sol) and _nubes.get_meta("cuantos") + _embudos.get_meta("cuantos") + _humos.get_meta("cuantos") > 0:
		var claro := Vector3(sol.light_color.r, sol.light_color.g, sol.light_color.b) * (Luz3D.energia() / 3.2 + _relampago * 0.3)
		for n in [_nubes, _embudos, _humos]:
			n.material_override.set_shader_parameter("sol", sol.global_basis.z)
			n.material_override.set_shader_parameter("luz", claro)
		for n in [_nubes, _embudos]:
			n.material_override.set_shader_parameter("pasos", 21 if _cuanto < 1.0 else 26 if _cuanto < 1.5 else 40)


func _alumbrar(cuanto: float) -> void:
	_relampago = maxf(_relampago, cuanto)


# Un rayo de abajo (a) hasta arriba (b); cual: con qué dibujo y girado cuánto
func _rayo_entre(a: Vector3, b: Vector3, cual: int, hace: float, dura: float, ancho: float) -> void:
	_poner(_rayos[posmod(cual, VARIOS)], _girado(a, b, cual), AZUL, Color(hace, dura, ancho, 0))


func _arco(a: Vector3, b: Vector3, cual: int, hace: float, dura: float, ancho: float) -> void:
	if hace < dura and a.distance_squared_to(b) > 0.02:
		_poner(_rayos[VARIOS + posmod(cual, ARCOS)], _girado(a, b, cual), AZUL, Color(hace, dura, ancho, 1))


static func _girado(a: Vector3, b: Vector3, cual: int) -> Transform3D:
	var largo := a.distance_to(b)
	var t := _acostado(a, b - a, largo, largo)
	t.basis = t.basis * Basis(Vector3.UP, cual * 2.4)
	return t


func _marcar(p: Vector3, radio: float, color: Color, propio: Color) -> void:
	_poner(_suelo, Transform3D(Basis.from_scale(Vector3(radio * 2.0, minf(radio * 1.2, 2.4), radio * 2.0)), p), color, propio)


static func _dado(x: float) -> float:
	return fposmod(sin(x * 127.1 + 11.7) * 43758.5453, 1.0)


func _al_azar(cuanto: float) -> Vector3:
	return Vector3(_azar.randf_range(-1, 1), _azar.randf_range(-1, 1), _azar.randf_range(-1, 1)) * cuanto


func _sobre(p: Vector2, alto: float) -> Vector3:
	return Vector3(p.x, (maxf(mapa.altura(p.x, p.y), Mapa3D.AGUA) if mapa else 0.0) + alto, p.y)


static func _de_frente(p: Vector3, talla: float) -> Transform3D:
	return Transform3D(Basis.from_scale(Vector3.ONE * maxf(talla, 0.001)), p)


static func _acostado(desde: Vector3, para: Vector3, largo: float, ancho: float) -> Transform3D:
	var y := para.normalized() if para.length_squared() > 1e-9 else Vector3.UP
	var x := y.cross(Vector3.UP if absf(y.y) < 0.95 else Vector3.RIGHT).normalized()
	return Transform3D(Basis(x * ancho, y * largo, x.cross(y) * ancho), desde)


static func _poner(n: MultiMeshInstance3D, t: Transform3D, c: Color, propio: Color) -> void:
	Estelas3D.poner(n, t, c, propio)


static func _caja() -> BoxMesh:
	return BoxMesh.new()


static func _trazo() -> QuadMesh:      # nace abajo, y va para arriba
	var q := QuadMesh.new()
	q.center_offset = Vector3(0, 0.5, 0)
	return q


# ---------- las mallas de los rayos

# Un camino quebrado: se parte por la mitad y se corre el medio, muchas veces. En cada punto, además, por dónde va
static func _camino(azar: RandomNumberGenerator, a: Vector3, b: Vector3, veces: int, cuanto: float) -> PackedVector3Array:
	var r := PackedVector3Array([a, b])
	var k := a.distance_to(b) * cuanto
	for v in veces:
		var n := PackedVector3Array([r[0]])
		for i in r.size() - 1:
			var g := azar.randf() * TAU
			n.append(r[i].lerp(r[i + 1], azar.randf_range(0.38, 0.62)) + Vector3(cos(g), azar.randf_range(-0.3, 0.3), sin(g)) * k * azar.randf_range(0.35, 1.0))
			n.append(r[i + 1])
		r = n
		k *= 0.54
	return r


static func _cinta(st: SurfaceTool, base: int, p: PackedVector3Array, de: float, hasta: float, grueso: float, fin: float, rama: float) -> int:
	var n := p.size()
	for i in n:
		var t := (p[mini(i + 1, n - 1)] - p[maxi(i - 1, 0)]).normalized()
		var f := float(i) / (n - 1)
		for lado: float in [-1.0, 1.0]:
			st.set_uv(Vector2(lado, lerpf(de, hasta, f)))
			st.set_uv2(Vector2(lerpf(grueso, fin, f), rama))
			st.set_normal(Vector3.UP)
			st.set_tangent(Plane(t, 1.0))
			st.add_vertex(p[i])
		if i:
			for v in [-2, -1, 0, -1, 1, 0]:
				st.add_index(base + i * 2 + v)
	return base + n * 2


# De (0, 1, 0) a (0, 0, 0), de alto 1. El que baja echa ramas, y las ramas, ramitas
static func _un_rayo(azar: RandomNumberGenerator, arco: bool) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	if arco:
		_cinta(st, 0, _camino(azar, Vector3.UP, Vector3.ZERO, 5, 0.17), 0.0, 1.0, 1.0, 0.7, 0.0)
		return st.commit()
	var p := _camino(azar, Vector3.UP, Vector3.ZERO, 6, 0.085)
	var base := _cinta(st, 0, p, 0.0, 1.0, 0.85, 1.0, 0.0)
	for k in 9:
		var i := int(p.size() * (0.10 + 0.70 * (k + azar.randf()) / 9.0))
		var g := azar.randf() * TAU
		var largo := azar.randf_range(0.10, 0.34) * (1.1 - 0.5 * float(i) / p.size())
		var fin := p[i] + Vector3(cos(g) * azar.randf_range(0.45, 0.9), -azar.randf_range(0.5, 1.0), sin(g) * azar.randf_range(0.45, 0.9)) * largo
		fin.y = maxf(fin.y, 0.04)
		var y := float(i) / p.size()
		var q := _camino(azar, p[i], fin, 4, 0.13)
		base = _cinta(st, base, q, y, y + largo * 1.3, 0.50, 0.12, 1.0)
		for m in azar.randi_range(1, 2):
			var j := azar.randi_range(4, 11)
			var h := azar.randf() * TAU
			base = _cinta(st, base, _camino(azar, q[j], q[j] + Vector3(cos(h) * 0.7, -0.8, sin(h) * 0.7) * largo * azar.randf_range(0.25, 0.5), 3, 0.14), y + largo * j / 12.0, y + largo * 1.5, 0.26, 0.06, 1.0)
	return st.commit()
