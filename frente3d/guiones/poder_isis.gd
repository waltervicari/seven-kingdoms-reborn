# Lo que rodea a Isis, su poder y su despedida.
#   Siempre    el disco de su corona alumbra de verdad lo que tiene abajo, y de las alas se desprende polvo de oro.
#   Su poder   nacen hasta cinco habitantes en un pueblo propio (UnitGod::cast_power). Junta luz en el disco, y de las manos le sale hacia el pueblo; ahí bajan
#              rayos de sol, un cerco de jeroglíficos marca el pueblo entero, que es a lo que le sirve, y cinco luces bajan a las casas: los que nacen.
#              Si no hay ahí un pueblo suyo, sólo una luz de un casillero que se apaga: no pasó nada.
#   Se va      se enciende, y sube hecha motas, plumas y el signo de su nombre.
# Los dibujos salen de arte/unidades/isis_luz.py. Una orden de dibujo para todo, otra por poder en el suelo, y una luz por diosa a la vista; ninguna si no hay.
# Las cuentas salen de la hora y de un número: la misma partida se ve igual dos veces. Cuántas partículas, en Nivel3D («particulas»). 7k-moderno. GPL-3.0-or-later.
class_name PoderIsis
extends Node3D

const DIOS := 8                      # GOD_EGYPTIAN
const SALE := 0.27                   # cuánto falta para que salga, desde que Entidades3D lo avisa (DEL_GOLPE)
const DURA := 3.4
const NACEN := 5
const ATRAS := 1.8                   # casilleros detrás de donde está, visto desde la cámara
const DISCO := Vector3(-0.037, 0.894, 0.024)      # dónde lo tiene, en el modelo (SOL, en isis.py): el mismo de isis.gdshaderinc
const DEL_CIELO := Vector3(0.30, 1.0, -0.22)      # de dónde vienen los rayos: del lado del sol del juego
const ORO := Color(1.0, 0.68, 0.22)
const CLARO := Color(1.0, 0.86, 0.50)
const TURQUESA := Color(0.36, 0.92, 0.86)
const LAPIS := Color(0.40, 0.58, 1.0)
const CAPA := 1 << 14                # la suya: ver ser()
const HOJA := "res://arte/unidades/isis_luz_color.webp"

enum { MOTA, DESTELLO, POLVO, HUMO, SIGNOS, PLUMA = 14, CORONA }
enum { CARTEL = 0, RAYO = 16 }

var mapa: Mapa3D

var _luces := Estelas3D.nodo("res://sombreadores/isis_luz.gdshader", {"hoja": HOJA}, QuadMesh.new())
var _poderes: Array[Dictionary] = []
var _lampara := {}                   # id -> la luz de su disco
var _vistas := {}
var _idas := {}                      # id -> la que se está yendo. El juego la borra al segundo, y lo que sube tarda más: sigue solo
var _reloj := 0.0
var _cuantas := 1.0


func _ready() -> void:
	add_child(_luces)
	# uno escondido: Entidades3D lo ensaya al empezar, y la placa ya conoce el dibujo del suelo cuando se usa el primer poder
	var muestra := _dibujo(PackedVector3Array([Vector3.ZERO, Vector3.RIGHT, Vector3.BACK]), PackedVector2Array([Vector2.ZERO, Vector2.RIGHT, Vector2.DOWN]), PackedInt32Array([0, 1, 2]))
	muestra.visible = false
	add_child(muestra)


## delta = 0 en pausa.
func empezar(delta: float) -> void:
	_reloj += delta
	_cuantas = float(Nivel3D.de("particulas"))
	_luces.set_meta("cuantos", 0)
	_vistas.clear()


## Usó su poder. donde: x, z del mundo. Mira en la foto si hay un pueblo suyo.
func lanzar(id: int, reino: int, donde: Vector2, sim: Simulacion) -> void:
	var c := Vector2i((donde + Vector2.ONE * Mapa3D.MITAD).floor())
	var p := {"id": id, "hace": -SALE, "medio": Vector2(c) + Vector2.ONE * (0.5 - Mapa3D.MITAD), "radio": 0.8, "pueblo": false}
	var t := sim.pueblos()
	for i in range(0, t.size(), Simulacion.PUEBLO_CAMPOS):
		var esquina := Vector2i(t[i + Simulacion.PUEBLO_X1], t[i + Simulacion.PUEBLO_Y1])
		if t[i + Simulacion.PUEBLO_REINO] == reino and Rect2i(esquina, Vector2i(4, 4)).has_point(c):
			p.medio = Vector2(esquina) + Vector2.ONE * (2.0 - Mapa3D.MITAD)
			p.radio = 2.85               # el círculo que encierra sus cuatro por cuatro casilleros
			p.pueblo = true
	p.suelo = _suelo(p)
	p.luz = OmniLight3D.new()
	p.luz.light_color = Color(1.0, 0.68, 0.28)
	p.luz.omni_range = p.radio * 2.0 + 2.0
	p.luz.omni_attenuation = 1.2
	p.luz.light_energy = 0.0
	p.luz.light_cull_mask = 0xFFFFF & ~CAPA      # es para el pueblo: a ella le lavaba la cabeza
	p.luz.position = _sobre(p.medio, 2.4)
	add_child(p.suelo)
	add_child(p.luz)
	_poderes.append(p)


## Isis en este cuadro: cómo se dibujó y qué hace.
func ser(id: int, tropa: Tropa, donde: Transform3D, clip: String, t: float, azar: float) -> void:
	if not tropa.has_meta("sin_lampara"):      # su lámpara la tiene en la cabeza: a ella no la toca, que la lavaba. Lo que le toca lo pone isis.gdshaderinc
		tropa.set_meta("sin_lampara", true)
		for n: MultiMeshInstance3D in [tropa._cerca, tropa._juego, tropa._lejos]:
			n.layers = CAPA
	var disco := donde * tropa.punto(DISCO, "sol", clip, t)
	var late_ := 1.0 + 0.10 * sin(_reloj * 1.9 + azar * 9.0) + 0.05 * sin(_reloj * 4.7)
	var junta := 0.0
	var hay := 1.0
	if clip == "morir":
		hay = smoothstep(0.95, 0.55, t)
		junta = 1.6 * smoothstep(0.0, 0.16, t) * hay
		_idas[id] = {"donde": donde, "t": t, "azar": azar, "vista": true}
		_se_va(donde, t, azar)
	elif clip.begins_with("atacar"):
		junta = smoothstep(0.0, 0.40, t) * smoothstep(1.15, 0.60, t)
		_junta(donde, disco, t, [donde * tropa.punto(tropa.reposo("dedos_d"), "dedos_d", clip, t), donde * tropa.punto(tropa.reposo("dedos_i"), "dedos_i", clip, t)])
	if hay > 0.0:
		_lampara_de(id, disco, (0.75 * late_ + 1.5 * junta) * hay)
		# el resplandor va detrás de ella: por delante le ponía un velo encima
		_uno(disco, 1.5 + 0.6 * junta, ORO, 0.20 * late_ * hay, MOTA, 0.0, 0.0, ATRAS)
		_uno(disco, 0.42 + 0.10 * junta, ORO, (0.07 + 0.30 * junta) * late_ * hay, MOTA)      # chico: más grande, le tapaba la cara
		_uno(disco, 2.1 + 1.5 * junta, ORO, (0.16 + 0.50 * junta) * hay, CORONA, _reloj * 0.07, 0.0, ATRAS)
		_uno(disco, 2.7 + 1.3 * junta, CLARO, (0.08 + 0.24 * junta) * hay, CORONA, -_reloj * 0.05 + 2.0, 0.0, ATRAS)
	if clip == "morir":
		return
	# el polvo de las alas: sale de las plumas, baja despacio y se queda atrás
	var va := 1.0 if clip == "caminar" else 0.0
	for k in _son(26):
		var dura := 2.2 + 1.4 * _d(k, 1)
		var f := fposmod(_reloj / dura + _d(k, 2) + azar, 1.0)
		var vez := floorf(_reloj / dura + _d(k, 2) + azar)
		var x := (_d(k, 3 + int(vez) % 7) * 2.0 - 1.0) * 1.9
		var q := Vector3(x + 0.12 * sin(f * 5.0 + k), 0.30 + 0.40 * absf(x) - 1.25 * f * f - 0.15 * f, -0.25 - 0.65 * _d(k, 12) - va * 1.3 * f)
		var brilla := pow(0.5 + 0.5 * sin(_reloj * (2.5 + 2.0 * _d(k, 13)) + k * 1.7), 3.0)
		var fuerza := smoothstep(0.0, 0.12, f) * smoothstep(1.0, 0.45, f)
		_uno(donde * q, 0.075 + 0.05 * _d(k, 14), ORO.lerp(CLARO, brilla), fuerza * (0.40 + 0.6 * brilla), MOTA)
		if k % 4 == 0 and brilla > 0.3:
			_uno(donde * q, 0.24 * brilla, CLARO, fuerza * brilla, DESTELLO, 0.2 * sin(k))
	for k in 3:                      # un velo de oro apenas visible debajo de ella
		var f := fposmod(_reloj * 0.16 + k / 3.0 + azar, 1.0)
		_uno(donde * Vector3(0.5 * sin(k * 2.4), -1.0 - 0.6 * f, -0.75 - va * f), 0.8 + 0.8 * f, ORO, 0.07 * sin(f * PI), HUMO, k * 2.0 + f)


## Después de poner a todos. lugares: id -> dónde quedó cada uno. delta = 0 en pausa.
func subir(lugares: Dictionary, delta: float) -> void:
	var quedan: Array[Dictionary] = []
	for p in _poderes:
		p.hace += delta
		var h: float = p.hace
		if h >= DURA:
			p.suelo.queue_free()
			p.luz.queue_free()
			continue
		quedan.append(p)
		p.suelo.visible = h > 0.0
		p.suelo.material_override.set_shader_parameter("hace", maxf(h, 0.0))
		p.luz.light_energy = (1.9 if p.pueblo else 1.5) * smoothstep(0.05, 0.40, h) * smoothstep(DURA if p.pueblo else 1.4, 0.7, h)
		_poder(p, h, lugares)
	_poderes = quedan
	for id: int in _idas.keys():
		var ida: Dictionary = _idas[id]
		if ida.vista:
			ida.vista = false
			continue
		ida.t += delta
		if ida.t < 1.6:
			_se_va(ida.donde, ida.t, ida.azar)
		else:
			_idas.erase(id)
	for id: int in _lampara.keys():
		if not _vistas.has(id):
			_lampara[id].queue_free()
			_lampara.erase(id)
	_luces.material_override.set_shader_parameter("reloj", _reloj)
	Estelas3D.subir_uno(_luces)


func _lampara_de(id: int, donde: Vector3, fuerza: float) -> void:
	_vistas[id] = true
	var l: OmniLight3D = _lampara.get(id)
	if l == null:
		l = OmniLight3D.new()
		l.light_color = Color(1.0, 0.72, 0.34)
		l.omni_range = 6.5
		l.omni_attenuation = 0.35      # pareja: lo de abajo la recibe, y a ella, que la tiene en la cabeza, no la lava
		l.light_specular = 0.6
		l.light_cull_mask = 0xFFFFF & ~CAPA
		add_child(l)
		_lampara[id] = l
	l.position = donde + Vector3.UP * 0.05
	l.light_energy = fuerza


# Antes del golpe la luz corre por las alas hacia el disco; en el golpe sale de las dos manos
func _junta(donde: Transform3D, disco: Vector3, t: float, manos: Array) -> void:
	if t < 0.50:
		for k in _son(44):
			var f := (t - 0.02 - 0.22 * _d(k, 21)) / 0.26
			if f > 0.0 and f < 1.0:
				var lado := 1.0 if k % 2 else -1.0
				var de := donde * Vector3(lado * (0.4 + 1.2 * _d(k, 22)), 0.5 + 0.9 * _d(k, 23), -0.55 + 0.4 * _d(k, 24))
				var q := de.lerp(disco, f * f) + Vector3.UP * 0.25 * sin(f * PI)
				_uno(q, 0.10 + 0.10 * _d(k, 25), ORO.lerp(CLARO, f), sin(f * PI) * 0.9, MOTA)
				if k % 5 == 0:
					_uno(q, 0.34 * f, CLARO, sin(f * PI), DESTELLO)
	var g := (t - 0.40) / 0.75
	if g > 0.0 and g < 1.0:
		_uno(disco, 2.6 * sin(minf(g * 2.2, 1.0) * PI), CLARO, 0.8 * smoothstep(0.5, 0.0, g), DESTELLO, 0.0, 0.0, ATRAS)
		_uno(disco, 0.9 * sin(minf(g * 2.2, 1.0) * PI), CLARO, 0.7 * smoothstep(0.5, 0.0, g), DESTELLO)
		for lado: float in [-1.0, 1.0]:
			var mano: Vector3 = manos[1 if lado > 0.0 else 0]
			_uno(mano, 0.75, ORO, 0.75 * sin(g * PI), MOTA)
			_uno(mano, 0.9 * sin(minf(g * 1.6, 1.0) * PI), CLARO, 0.9 * smoothstep(0.7, 0.1, g), DESTELLO)
			for k in _son(14):       # las estrellas que caen, como en el dibujo del mapa
				var f := (t - 0.42 - 0.03 * k) / 0.62
				if f > 0.0 and f < 1.0:
					var q := mano + donde.basis * Vector3((_d(k, 26 + int(lado)) - 0.5) * 0.8 * f, 0.12 * sin(f * PI) - 0.95 * f * f, 0.5 * f * _d(k, 28))
					_uno(q, 0.10 + 0.16 * _d(k, 29), [ORO, CLARO, TURQUESA][k % 3], sin(f * PI), DESTELLO if k % 3 == 0 else MOTA)


func _poder(p: Dictionary, h: float, lugares: Dictionary) -> void:
	var radio: float = p.radio
	var dios: Vector3 = lugares.get(p.id, _sobre(p.medio, 2.3))
	# de las manos al pueblo, en arco: una corriente de polvo de oro
	for k in _son(54 if p.pueblo else 18):
		var f := (h + 0.20 - 0.0075 * k * (54.0 / _son(54))) / 0.50
		if f > 0.0 and f < 1.0:
			var fin := _sobre(p.medio + Vector2(_d(k, 31) - 0.5, _d(k, 32) - 0.5) * radio * 1.1, 1.6)
			var q := (dios + Vector3((_d(k, 33) - 0.5) * 1.2, -0.05, (_d(k, 34) - 0.5) * 0.7)).lerp(fin, f) + Vector3.UP * sin(f * PI) * (0.9 + 0.5 * _d(k, 35))
			_uno(q, 0.12 + 0.16 * _d(k, 36), ORO.lerp(CLARO, _d(k, 37)), sin(f * PI) * 0.9, MOTA)
			if k % 6 == 0:
				_uno(q, 0.42, CLARO, sin(f * PI), DESTELLO)
	if h < 0.0:
		return
	if not p.pueblo:                 # no hay a quién: se abre una luz chica y se apaga
		var g := h / 1.3
		if g < 1.0:
			_rayo(p.medio, 0.9, 3.0, ORO, 0.45 * sin(g * PI), minf(h / 0.2, 1.0), 0.3)
			for k in _son(16):
				var a := _d(k, 38) * TAU
				_uno(_sobre(p.medio + Vector2(cos(a), sin(a)) * 0.7 * g, 0.2 + 0.5 * sin(g * PI) * _d(k, 39)), 0.12, ORO, 0.8 * sin(g * PI), MOTA)
		return
	var se_va := smoothstep(DURA - 0.1, 2.2, h)
	# los rayos: bajan del cielo uno tras otro, el del medio el más ancho, y se corren apenas
	for k in 9:
		var nace := 0.035 * k
		var f := (h - nace) / 0.22
		if f <= 0.0:
			continue
		var a := k * 2.39996 + 0.12 * h
		var q: Vector2 = p.medio + Vector2(cos(a), sin(a)) * radio * 0.72 * sqrt(k / 9.0)
		var fuerza := (0.26 if k else 0.30) * se_va * (0.72 + 0.28 * sin(h * (2.1 + 0.4 * k) + k * 2.0))
		_rayo(q, 2.5 if k == 0 else 0.75 + 0.7 * _d(k, 41), 6.4, ORO, fuerza, minf(f, 1.0), _d(k, 42))
	# el golpe
	var golpe := smoothstep(0.16, 0.26, h) * smoothstep(0.95, 0.30, h)
	_uno(_sobre(p.medio, 0.9), 7.0, ORO, 0.38 * golpe, CORONA, 0.4)
	_uno(_sobre(p.medio, 0.9), 4.6, ORO, 0.26 * golpe, MOTA)
	for k in _son(20):               # la tierra devuelve una ola de polvo de oro, hasta el cerco
		var f := (h - 0.20 - 0.08 * _d(k, 43)) / 1.1
		if f > 0.0 and f < 1.0:
			var a := TAU * (k + 0.6 * _d(k, 44)) / _son(20)
			var q: Vector2 = p.medio + Vector2(cos(a), sin(a)) * radio * (0.35 + 0.68 * (1.0 - pow(1.0 - f, 2.6)))
			_uno(_sobre(q, 0.22 + 0.35 * f), 1.0 + 1.0 * f, ORO, 0.20 * sin(pow(f, 0.6) * PI), HUMO, k * 1.3 + f * 0.6)
	# los signos se despegan del cerco y suben
	for k in 14:
		var f := (h - 0.45 - 0.085 * k) / 1.75
		if f > 0.0 and f < 1.0:
			var a := TAU * (k * 5 % 14) / 14.0 + 0.32 * f
			var q: Vector2 = p.medio + Vector2(cos(a), sin(a)) * radio * (0.98 - 0.12 * f)
			var fuerza := smoothstep(0.0, 0.14, f) * smoothstep(1.0, 0.62, f)
			var alto := _sobre(q, 0.30 + 1.9 * f * (1.4 - 0.4 * f))
			_uno(alto, 0.50 + 0.10 * sin(f * PI), CLARO.lerp(ORO, 0.4), fuerza, SIGNOS + 1 + (k * 2 + p.id) % 9, 0.10 * sin(f * 6.0 + k), 0.75)
	# polvo de oro que llueve despacio sobre las casas
	for k in _son(80):
		var f := (h - 0.25 - 1.5 * _d(k, 45)) / 1.35
		if f > 0.0 and f < 1.0:
			var a := _d(k, 46) * TAU
			var q: Vector2 = p.medio + Vector2(cos(a), sin(a)) * radio * sqrt(_d(k, 47)) * 0.95 + Vector2(sin(f * 4.0 + k), cos(f * 3.0 + k)) * 0.10
			var brilla := pow(0.5 + 0.5 * sin(h * (7.0 + 5.0 * _d(k, 48)) + k), 2.0)
			_uno(_sobre(q, 2.7 * (1.0 - f) + 0.15), 0.09 + 0.08 * _d(k, 49), ORO.lerp(CLARO, brilla), sin(f * PI) * (0.45 + 0.55 * brilla), MOTA)
			if k % 5 == 0:
				_uno(_sobre(q, 2.7 * (1.0 - f) + 0.15), 0.42 * brilla, CLARO, sin(f * PI) * brilla, DESTELLO)
			if k % 8 == 0:
				_uno(_sobre(q, 2.7 * (1.0 - f) + 0.15), 0.85, ORO, 0.75 * sin(f * PI), POLVO, k + f)
	# los que nacen: cinco luces que bajan dando una vuelta, cada una a una casa, y al llegar un anj
	for k in NACEN:
		var f := (h - 0.55 - 0.20 * k) / 1.25
		if f <= 0.0 or f >= 1.5:
			continue
		var fin := smoothstep(1.25, 1.0, f)
		var color := CLARO.lerp(TURQUESA, 0.35) if k % 2 else CLARO
		for j in range(7, -1, -1):   # la cola primero
			var g := clampf(f - 0.035 * j, 0.0, 1.0)
			var a := TAU * k / NACEN + 0.6 + (1.0 - g) * (1.0 - g) * 4.2
			var q: Vector2 = p.medio + Vector2(cos(a), sin(a)) * radio * (0.52 + 0.30 * (1.0 - g))
			var alto := _sobre(q, 0.65 + 3.0 * pow(1.0 - g, 1.7))
			var queda := fin * smoothstep(0.0, 0.1, f - 0.035 * j)
			if j:
				_uno(alto, 0.44 * (1.0 - 0.10 * j), ORO, 0.55 * queda * (1.0 - 0.11 * j), MOTA)
			else:
				_uno(alto, 0.95, ORO, 0.75 * queda, MOTA)
				_uno(alto, 0.80 + 0.12 * sin(h * 14.0 + k), color, queda, DESTELLO, h * 0.5)
				var llega := smoothstep(0.94, 1.04, f) * smoothstep(1.5, 1.05, f)
				_uno(alto, 1.7 * llega + 0.2, ORO, 0.8 * llega, CORONA, k)
				_uno(alto + Vector3.UP * (0.35 + 0.9 * smoothstep(1.0, 1.5, f)), 0.62, CLARO, llega, SIGNOS + 1, 0.0, 0.75)


# Cómo se va, en 0,67 s más el rato que queda
func _se_va(donde: Transform3D, t: float, azar: float) -> void:
	var o := donde.origin + Vector3.UP * 0.35
	var golpe := smoothstep(0.0, 0.16, t) * smoothstep(0.60, 0.18, t)
	_uno(o, 4.6, ORO, 0.55 * golpe, CORONA, azar)
	_uno(o, 3.2, CLARO, 0.65 * golpe, MOTA)
	_rayo(Vector2(o.x, o.z), 1.5, 6.0, ORO, 0.40 * smoothstep(0.1, 0.4, t) * smoothstep(1.45, 0.7, t), 1.0, azar)      # la luz que se la lleva
	for k in _son(130):              # motas desde donde estaban el cuerpo y las alas
		var f := (t - 0.14 - 0.40 * _d(k, 71)) / 0.95
		if f > 0.0 and f < 1.0:
			var x := (_d(k, 72) * 2.0 - 1.0) * (1.9 if k % 3 else 0.35)
			var q := donde * Vector3(x * (1.0 + 0.25 * f), (0.35 + 0.35 * absf(x) if k % 3 else -0.35) + (_d(k, 73) - 0.5) * (0.6 if k % 3 else 2.2), -0.4 * _d(k, 74))
			q += Vector3(sin(f * 4.0 + k) * 0.16, 2.1 * f * f + 0.3 * f, cos(f * 3.0 + k) * 0.16)
			_uno(q, (0.10 + 0.13 * _d(k, 75)) * (1.0 - 0.5 * f), [ORO, CLARO, TURQUESA, ORO, LAPIS][k % 5], sin(pow(f, 0.7) * PI), DESTELLO if k % 7 == 0 else MOTA)
	for k in _son(14):               # y plumas que se quedan bajando
		var f := (t - 0.25 - 0.15 * _d(k, 76)) / 1.2
		if f > 0.0 and f < 1.0:
			var x := (_d(k, 77) * 2.0 - 1.0) * 1.7
			var q := donde * Vector3(x, 0.15 + 1.1 * _d(k, 79) - (0.9 + 0.7 * _d(k, 80)) * f, -0.8 * _d(k, 78)) + Vector3(sin(f * 7.0 + k) * 0.2, 0, 0)
			_uno(q, 0.66, [LAPIS, TURQUESA, ORO][k % 3], sin(pow(f, 0.6) * PI) * 0.55, PLUMA, sin(f * 7.0 + k) * 0.8 + k, 0.95)
	var g := (t - 0.35) / 1.15
	if g > 0.0 and g < 1.0:
		_uno(o + Vector3.UP * (0.5 + 1.3 * g), 0.95, CLARO, sin(pow(g, 0.7) * PI), SIGNOS + 2, 0.0, 0.7)


# Un cartel que mira a la cámara. tapa: cuánto tapa lo de atrás, para que sobre la nieve o la arena no se pierda. lejos: cuánto se lo corre para atrás
func _uno(donde: Vector3, talla: float, color: Color, fuerza: float, cual: int, giro := 0.0, tapa := 0.0, lejos := 0.0) -> void:
	if fuerza > 0.004 and talla > 0.005:
		color.a = minf(fuerza, 1.0)
		Estelas3D.poner(_luces, Transform3D(Basis().scaled(Vector3.ONE * talla), donde), color, Color(giro, CARTEL + cual, lejos, tapa))


# Un rayo de sol que llega a ese punto del suelo. baja: qué parte del camino hizo
func _rayo(donde: Vector2, ancho: float, largo: float, color: Color, fuerza: float, baja: float, azar: float) -> void:
	if fuerza > 0.004:
		color.a = minf(fuerza, 1.0)
		Estelas3D.poner(_luces, Transform3D(Basis(Vector3.RIGHT * ancho, DEL_CIELO.normalized() * largo, Vector3.BACK), _sobre(donde, -0.05)), color, Color(0.0, RAYO, azar, baja))


func _son(n: int) -> int:
	return maxi(roundi(n * _cuantas), 1)


func _sobre(p: Vector2, alto: float) -> Vector3:
	return Vector3(p.x, maxf(mapa.altura(p.x, p.y), Mapa3D.AGUA) + alto, p.y)


# Azar repetible de 0 a 1
static func _d(k: int, cual: int) -> float:
	return fposmod(sin(k * 127.1 + cual * 311.7) * 43758.5453, 1.0)


# El pedazo de suelo donde se dibuja: sigue el relieve, un poco por encima del pasto
func _suelo(p: Dictionary) -> MeshInstance3D:
	var lado: float = p.radio + 0.9
	var n := int(ceil(lado * 6.0))
	var v := PackedVector3Array()
	var uv := PackedVector2Array()
	var idx := PackedInt32Array()
	for j in n + 1:
		for i in n + 1:
			var q := Vector2(i, j) / n * 2.0 * lado - Vector2.ONE * lado
			v.append(_sobre(p.medio + q, 0.07))
			uv.append(q)
			if i < n and j < n:
				var k := j * (n + 1) + i
				idx.append_array([k, k + 1, k + n + 2, k, k + n + 2, k + n + 1])
	var r := _dibujo(v, uv, idx)
	r.material_override.set_shader_parameter("dura", DURA if p.pueblo else 1.4)
	r.material_override.set_shader_parameter("radio", p.radio)
	r.material_override.set_shader_parameter("signos", 28.0 if p.pueblo else 0.0)
	return r


static func _dibujo(v: PackedVector3Array, uv: PackedVector2Array, idx: PackedInt32Array) -> MeshInstance3D:
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_TEX_UV] = uv
	a[Mesh.ARRAY_INDEX] = idx
	var malla := ArrayMesh.new()
	malla.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	var m := ShaderMaterial.new()
	m.shader = load("res://sombreadores/isis_suelo.gdshader")
	m.set_shader_parameter("hoja", load(HOJA))
	var r := MeshInstance3D.new()
	r.mesh = malla
	r.material_override = m
	r.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return r
