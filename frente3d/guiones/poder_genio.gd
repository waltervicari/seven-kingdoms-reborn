# El genio de los mogoles: el colchón de humo que lleva a su alfombra, las chispas que lo siguen, su poder y cómo se va. Lo tiene y lo llama PoderHumo.
# Es sólo aspecto: qué hace está en la simulación (UnitGod::cast_power), y acá se muestra qué, dónde y hasta dónde. A los enemigos que alcanza les mete miedo, y le pierden
# lealtad a su rey: junta el viento del suelo, lo suelta, y donde cae se levanta un remolino de arena del que sale su propia cara; la arena llena los casilleros que
# alcanza y ni uno más, y a cada enemigo de adentro se le va una luz que la cara se traga: a los demás, no.
# Todo sale de la hora y de un número, sin nada que se vaya sumando: anda igual en pausa y a cualquier velocidad, y la misma partida se ve igual dos veces.
# Cuántas bocanadas y chispas, según Nivel3D («particulas»). Sin genio no hay ninguna orden de dibujo.
# 7k-moderno. GPL-3.0-or-later.
class_name PoderGenio
extends Node3D

const SALE := 0.30                   # cuánto falta para que lo suelte, desde que Entidades3D lo avisa (DEL_GOLPE)
const DURA := 3.4
const ALCANCE := 4                   # cast_power_range - 1
const MODELO := "res://arte/unidades/genio"
const ARENA := Color(0.58, 0.50, 0.38)
const TIERRA := Color(0.49, 0.40, 0.28)
const HUMO := Color(0.43, 0.44, 0.52)
const JADE := Color(0.33, 0.44, 0.40)      # el mismo humo, con algo de él
const LUZ := Color(0.42, 1.0, 0.62)         # la de su poder; el violeta, como sus ojos, es sólo del miedo
const VIOLETA := Color(0.72, 0.34, 1.0)
const VERDE := Color(0.36, 1.0, 0.42)
const ORO := Color(1.0, 0.72, 0.28)
const COLORES := [VERDE, VIOLETA, ORO, Color(0.95, 0.35, 0.75), Color(0.35, 0.80, 1.0)]

var mapa: Mapa3D

var _humo := Estelas3D.nodo("res://sombreadores/genio_humo.gdshader", {"humo": "res://arte/unidades/genio_humo.webp"}, QuadMesh.new())
var _luz := Estelas3D.nodo("res://sombreadores/genio_luz.gdshader", {}, QuadMesh.new())
var _manos := OmniLight3D.new()      # la luz que junta entre las manos
var _bocanadas: Array[Array] = []    # las de este cuadro: [a cuánto de la cámara, dónde, color, lo suyo]
var _cara: ArrayMesh                 # la cabeza, sacada de su propio modelo
var _embudo: ArrayMesh
var _poderes: Array[Dictionary] = []
var _reloj := 0.0
var _cuantas := 1.0
var _ojo := Vector3.ZERO


func _ready() -> void:
	(_humo.material_override as Material).render_priority = 2
	(_luz.material_override as Material).render_priority = 4
	_manos.omni_range = 3.2
	_manos.visible = false
	for n: Node in [_humo, _luz, _manos]:
		add_child(n)


## delta = 0 en pausa.
func empezar(delta: float) -> void:
	_reloj += delta
	_humo.set_meta("cuantos", 0)
	_luz.set_meta("cuantos", 0)
	_bocanadas.clear()
	_manos.visible = false
	_cuantas = float(Nivel3D.de("particulas"))
	var camara := get_viewport().get_camera_3d()
	_ojo = camara.global_position if camara else Vector3.ZERO


## Usó su poder. donde: el casillero del medio.
func lanzar(id: int, donde: Vector2i) -> void:
	var p := {"id": id, "hace": -SALE, "medio": Vector2(donde) + Vector2.ONE * (0.5 - Mapa3D.MITAD), "a": []}
	if _cara == null and ResourceLoader.exists(MODELO + ".glb"):
		_cara = _cabeza(MODELO + ".glb")
	if _embudo == null:
		_embudo = _tornear()
	p.luz = OmniLight3D.new()
	p.luz.light_color = LUZ.lerp(Color.WHITE, 0.25)
	p.luz.omni_range = 7.0
	p.luz.omni_attenuation = 1.3
	p.luz.light_energy = 0.0
	p.luz.position = _sobre(p.medio, 1.5)
	p.suelo = _suelo(p.medio)
	p.embudo = _pieza(_embudo, "genio_remolino", 2)
	p.cara = _pieza(_cara, "genio_espectro", 3)
	for que in ["atlas_color:_propio", "atlas_normal:_normal", "atlas_orm:_orm"]:
		(p.cara.material_override as ShaderMaterial).set_shader_parameter(que.get_slice(":", 0), load(MODELO + que.get_slice(":", 1) + ".webp"))
	p.nodos = [p.suelo, p.luz, p.embudo, p.cara]
	for n: Node in p.nodos:
		add_child(n)
	_poderes.append(p)


## El poder de ese genio alcanzó a esa unidad.
func asusta(dios: int, id: int) -> void:
	for k in range(_poderes.size() - 1, -1, -1):
		if _poderes[k].id == dios:
			if id not in _poderes[k].a:
				_poderes[k].a.append(id)
			return


## Si a ese casillero, contado desde el del medio, llega: el mismo recorrido de UnitGod::cast_power.
static func alcanza(d: Vector2i) -> bool:
	return absi(d.y) <= ALCANCE and absi(d.x) <= ALCANCE - absi(d.y) / 2


## Uno en este cuadro: cómo se dibujó y qué hace.
func ser(donde: Transform3D, clip: String, t: float, azar: float) -> void:
	var o := donde.origin
	if clip == "morir":
		_despedida(o + Vector3.UP * 0.55, t, azar)
		return
	var marcha := clip == "caminar" or clip == "avanzar"
	var n := _son(32)
	for k in n:                      # el colchón de humo: sale de abajo del rollo, se abre para los costados y queda atrás
		var f := fposmod(_reloj * (0.42 if marcha else 0.21) + _d(k, 1) + azar, 1.0)
		var lado := (_d(k, 2) * 2.0 - 1.0)
		var largo := (0.85 - f * 3.3) if marcha else (_d(k, 3) * 2.5 - 1.45)
		var q := Vector3(lado * (0.62 + 0.34 * f) + 0.10 * sin(f * 6.0 + k), -0.20 - 0.16 * _d(k, 4) - 0.10 * f, largo + 0.10 * sin(_reloj * 0.8 + k))
		_bocanada(donde * q, 0.62 + 0.80 * f + 0.45 * _d(k, 5), JADE.lerp(HUMO, _d(k, 6)), (0.80 if marcha else 0.72) * smoothstep(0.0, 0.22, f) * smoothstep(1.0, 0.45, f), f * 14.0, k * 2.4 + f * 0.9 * signf(lado), 0.03, true)
	for k in _son(7):                # y por debajo, su colita que busca el suelo
		var f := fposmod(_reloj * 0.45 + float(k) / _son(7), 1.0)
		var a := f * 7.0 + _reloj * 2.2 + k
		_bocanada(donde * Vector3(cos(a) * 0.24 * (1.0 - f), -0.38 - 0.85 * f, sin(a) * 0.24 * (1.0 - f) - (0.9 * f if marcha else 0.1)), 0.62 - 0.34 * f, HUMO, 0.55 * sin(f * PI), 3.0 + f * 10.0, a, 0.08, true)
	for k in _son(16):               # chispas de color que suben despacio alrededor
		var f := fposmod(_reloj * (0.16 + 0.10 * _d(k, 11)) + _d(k, 12) + azar, 1.0)
		var a := TAU * _d(k, 13) + f * 2.6
		var de := Vector3(cos(a) * (0.80 + 0.35 * _d(k, 14)), -0.35 + 1.9 * f, sin(a) * 1.15 - (1.4 * f if marcha else 0.0))
		var titila := 0.55 + 0.45 * sin(_reloj * 5.0 + k * 2.3)
		_chispa(donde * de, donde.basis * Vector3(-sin(a) * 0.05, 0.05, cos(a) * 0.05 - (0.12 if marcha else 0.0)), 0.062, COLORES[k % 5], sin(f * PI) * titila)
	if clip.begins_with("atacar"):
		_junta(donde, t)


# Dónde tiene las muñecas (genio.py: ABRE, JUNTA, ALZA, SUELTA), con la mano sumada: x para afuera, alto y para adelante
static func _mano(t: float) -> Vector3:
	var ks := [[0.0, Vector3(0.05, 0.70, 0.55)], [0.12, Vector3(0.34, 0.62, 0.80)], [0.24, Vector3(0.38, 0.36, 0.86)], [0.40, Vector3(0.16, 1.00, 0.80)], [0.50, Vector3(0.28, 1.28, 0.90)], [0.62, Vector3(0.34, 1.20, 0.92)], [0.80, Vector3(0.05, 0.70, 0.55)]]
	for i in range(1, ks.size()):
		if t < ks[i][0]:
			return (ks[i - 1][1] as Vector3).lerp(ks[i][1], smoothstep(ks[i - 1][0], ks[i][0], t))
	return ks[-1][1]


# La anticipación: el humo y las chispas del suelo le corren a las manos, y entre las dos se prende
func _junta(donde: Transform3D, t: float) -> void:
	var m := _mano(t)
	var luz := smoothstep(0.12, 0.46, t) * smoothstep(0.72, 0.52, t)
	var centro := Vector3(0, m.y + 0.06, m.z + 0.05)
	for l: float in [-1.0, 1.0]:
		var q := Vector3(m.x * l, m.y, m.z)
		_resplandor(donde * q, 0.34 + 0.22 * luz, VERDE.lerp(LUZ, smoothstep(0.36, 0.5, t)), 0.85 * luz)
		for k in _son(22):
			var f := (t - 0.04 - 0.30 * _d(k, 21)) / 0.24
			if f <= 0.0 or f >= 1.0:
				continue
			var a := TAU * _d(k, 22) + f * 4.5 * l
			var lejos := (1.0 - f) * (0.55 + 0.75 * _d(k, 23))
			var de := q + Vector3(cos(a) * lejos, -(1.0 - f) * (0.55 + 0.5 * _d(k, 24)), sin(a) * lejos)
			var va := (q - de).normalized() * 0.16 + Vector3(-sin(a) * l, 0, cos(a) * l) * 0.10
			_chispa(donde * de, donde.basis * va, 0.040, COLORES[k % 3], sin(f * PI))
		for k in _son(7):
			var f := (t - 0.02 - 0.26 * _d(k, 25)) / 0.30
			if f > 0.0 and f < 1.0:
				var a := TAU * _d(k, 26) + f * 5.0 * l
				_bocanada(donde * (q + Vector3(cos(a) * (1.0 - f) * 0.6, -(1.0 - f) * 0.8, sin(a) * (1.0 - f) * 0.6)), 0.55 - 0.30 * f, HUMO.lerp(ARENA, _d(k, 27)), 0.55 * sin(f * PI), 2.0 + f * 9.0, a, 0.35 * f)
	var bola := smoothstep(0.26, 0.48, t) * smoothstep(0.60, 0.50, t)
	_resplandor(donde * centro, 0.55 + 0.75 * bola, LUZ.lerp(Color.WHITE, 0.2), bola)
	for k in _son(16):               # y al soltarlo, salpica
		var f := (t - 0.47) / (0.22 + 0.12 * _d(k, 28))
		if f > 0.0 and f < 1.0:
			var d := Vector3(_d(k, 29) * 2.0 - 1.0, _d(k, 30) * 1.4 - 0.4, _d(k, 31) * 1.6).normalized()
			_chispa(donde * (centro + d * (0.15 + 0.95 * sqrt(f)) + Vector3.DOWN * 0.4 * f * f), donde.basis * (d * 0.22 * (1.0 - f)), 0.045 * (1.0 - 0.5 * f), COLORES[k % 5], 1.0 - f)
	_manos.visible = luz > 0.02
	_manos.position = donde * (centro + Vector3(0, 0, 0.25))
	_manos.light_color = VERDE.lerp(LUZ, smoothstep(0.36, 0.5, t)).lerp(Color.WHITE, 0.2)
	_manos.light_energy = 2.6 * luz


## Después de poner a todos. lugares: id -> dónde quedó cada uno. delta = 0 en pausa.
func subir(lugares: Dictionary, delta: float) -> void:
	var quedan: Array[Dictionary] = []
	for p in _poderes:
		p.hace += delta
		if p.hace >= DURA:
			for n: Node in p.nodos:
				n.queue_free()
			continue
		quedan.append(p)
		_tormenta(p, p.hace, lugares)
	_poderes = quedan
	_bocanadas.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])      # las de atrás, primero
	for b in _bocanadas:
		Estelas3D.poner(_humo, b[1], b[2], b[3])
	Estelas3D.subir_uno(_humo)
	Estelas3D.subir_uno(_luz)


func _tormenta(p: Dictionary, h: float, lugares: Dictionary) -> void:
	var medio := _sobre(p.medio, 0.1)
	if not p.has("donde"):           # desde donde lo tiró: después puede irse. Si está casi encima, el remolino sale un poco más allá, para que no se tapen
		p.donde = lugares.get(p.id, medio + Vector3.UP * 2.3)
		var aparta := Vector2(medio.x - p.donde.x, medio.z - p.donde.z)
		var falta := clampf(2.6 - aparta.length(), 0.0, 1.5)
		p.pie = _sobre(p.medio + (aparta.normalized() if aparta.length() > 0.2 else Vector2(0, 1)) * falta, 0.06)
	var pie: Vector3 = p.pie
	var de: Vector3 = p.donde + Vector3.UP * 1.15
	var n := _son(34)
	for k in n:                      # el chorro, de las manos al suelo, trenzado
		var f := (h + 0.12 - 0.22 * k / n) / 0.26
		if f > 0.0 and f < 1.0:
			var q := de.lerp(pie, f) + Vector3.UP * sin(f * PI) * 0.45
			var a := f * 8.0 + k * 2.1
			var gira := Vector3(cos(a), sin(a) * 0.5, sin(a)) * 0.26 * sin(f * PI)
			if k % 2:
				_bocanada(q + gira, 0.42 + 0.75 * f, JADE.lerp(ARENA, _d(k, 41)), 0.75 * sin(f * PI), 1.0 + 9.0 * f, a, 0.5 * (1.0 - f))
			_chispa(q - gira, (pie - de) * 0.07 + gira.cross(Vector3.UP) * 0.4, 0.055, COLORES[k % 3], sin(f * PI))
	var g := h - 0.10                # llega
	p.suelo.visible = g > 0.0
	(p.suelo.material_override as ShaderMaterial).set_shader_parameter("hace", maxf(g, 0.0))
	var va := smoothstep(0.0, 0.15, g) * smoothstep(3.1, 2.0, g)
	p.luz.light_energy = 1.5 * va * (0.85 + 0.15 * sin(h * 23.0) * sin(h * 9.0)) + 3.5 * smoothstep(0.0, 0.06, g) * smoothstep(0.40, 0.08, g)
	p.luz.position = pie + Vector3.UP * (0.5 + 1.2 * smoothstep(0.0, 0.7, g))
	p.embudo.visible = g > 0.05
	p.cara.visible = g > 0.18 and g < 2.95
	if g <= 0.0:
		return
	_resplandor(pie + Vector3.UP * 0.3, 1.2 + 4.0 * smoothstep(0.0, 0.25, g), LUZ, 0.75 * smoothstep(0.35, 0.0, g))
	var abre := 1.0 - pow(1.0 - clampf(g / 0.60, 0.0, 1.0), 2.4)
	n = _son(20)
	for k in n:                      # el golpe: un anillo de polvo que se abre a ras del suelo
		var f := g / (0.75 + 0.30 * _d(k, 42))
		if f < 1.0:
			var a := TAU * (k + 0.6 * _d(k, 43)) / n
			var r := 0.4 + 3.6 * (1.0 - pow(1.0 - f, 2.6))
			_bocanada(_sobre(p.medio + Vector2(cos(a), sin(a)) * r, 0.16 + 0.30 * f), 0.95 + 1.5 * f, TIERRA.lerp(ARENA, _d(k, 44)), 0.42 * smoothstep(0.0, 0.08, f) * pow(1.0 - f, 1.4), 1.0 + 14.0 * f, a * 3.0, 0.12)
	n = _son(28)
	for k in n:                      # la arena baja que gira con el suelo: hasta las rodillas, así se ve quién está
		var r := 0.9 + 3.35 * sqrt(_d(k, 45))
		var a := _d(k, 46) * TAU + h * (2.5 - 0.40 * r)
		var f := fposmod(h * 0.50 + _d(k, 47), 1.0)
		var q := Vector2(cos(a), sin(a)) * r * abre
		if _adentro(q) > 0.25:
			_bocanada(_sobre(p.medio + q, 0.06 + 0.16 * f), 1.05 + 0.85 * f, ARENA.lerp(TIERRA, _d(k, 48)), 0.33 * va * smoothstep(0.0, 0.25, f) * smoothstep(1.0, 0.55, f), 2.0 + f * 13.0, a * 1.3 + k, 0.02)
	n = _son(46)
	for k in n:                      # chispas arrastradas por el viento, en caracol y para arriba
		var f := fposmod(h * (0.55 + 0.35 * _d(k, 51)) + _d(k, 52), 1.0)
		var r := lerpf(0.8 + 3.2 * sqrt(_d(k, 53)), 0.5 + 0.9 * _d(k, 54), f) * abre
		var a := _d(k, 55) * TAU + h * 2.4 + f * 3.6
		var q := Vector2(cos(a), sin(a)) * r
		if _adentro(q) > 0.1:
			_chispa(_sobre(p.medio.lerp(Vector2(pie.x, pie.z), f) + q, 0.15 + 2.4 * f * f), Vector3(-sin(a), 0.35 + f, cos(a)) * (0.24 + 0.14 * f), 0.080, COLORES[k % 5], va * sin(f * PI))
	# el remolino crece, y al final se estira para arriba y se deshace
	var alto := lerpf(0.4, 1.0, smoothstep(0.0, 0.55, g)) * (1.0 + 0.35 * smoothstep(2.3, 3.2, g))
	var grueso := lerpf(0.45, 1.0, smoothstep(0.0, 0.5, g)) * (1.0 - 0.45 * smoothstep(2.2, 3.2, g))
	p.embudo.transform = Transform3D(Basis.IDENTITY.scaled(Vector3(grueso, alto, grueso)), pie)
	var m: ShaderMaterial = p.embudo.material_override
	m.set_shader_parameter("hace", h)
	m.set_shader_parameter("cuanto", smoothstep(0.02, 0.40, g) * smoothstep(3.15, 2.25, g))
	for k in _son(14):               # y lo que sube girando pegado a él, que le da cuerpo
		var f := fposmod(h * 0.75 + float(k) / _son(14), 1.0)
		var a := f * 9.0 + h * 5.0 + k * 1.3
		var r := (0.20 + 0.85 * pow(f, 1.4)) * grueso
		_bocanada(pie + Vector3(cos(a) * r, 0.10 + 2.15 * f * alto, sin(a) * r), 0.36 + 0.70 * f, TIERRA.lerp(ARENA, _d(k, 56)), 0.55 * va * smoothstep(0.0, 0.15, f) * smoothstep(1.0, 0.7, f), 1.0 + f * 12.0, a, 0.16)
	_la_cara(p, g, h, pie, va)
	for id: int in p.a:              # a quién le dio miedo: se le va una luz, y la cara se la traga
		if lugares.has(id):
			_miedo(lugares[id], pie + Vector3.UP * 2.60, h - 0.40 - 0.10 * Vector2(lugares[id].x, lugares[id].z).distance_to(p.medio))


func _la_cara(p: Dictionary, g: float, h: float, pie: Vector3, va: float) -> void:
	if not p.cara.visible:
		return
	var sale := smoothstep(0.18, 0.72, g)
	var ruge := smoothstep(0.75, 0.95, g) * smoothstep(1.75, 1.45, g)
	var ojo := get_viewport().get_camera_3d()
	var mira := ojo.global_basis.orthonormalized() if ojo else Basis()      # siempre derecha: en una esquina de la pantalla quedaba volcada
	var talla := 2.9 * (0.40 + 0.60 * sale) * (1.0 + 0.10 * ruge + 0.02 * ruge * sin(h * 46.0) + 0.18 * smoothstep(2.2, 2.95, g))
	var sitio := pie + Vector3.UP * (lerpf(1.0, 2.95, sale) + 0.05 * sin(h * 3.0) + 0.6 * smoothstep(2.3, 2.95, g))
	p.cara.transform = Transform3D((mira * Basis(Vector3.RIGHT, -0.20 - 0.10 * ruge) * Basis(Vector3.UP, 0.16 * sin(h * 1.7))).scaled(Vector3.ONE * talla), sitio)
	var m: ShaderMaterial = p.cara.material_override
	m.set_shader_parameter("hace", h)
	m.set_shader_parameter("ruge", ruge)
	m.set_shader_parameter("cuanto", smoothstep(0.18, 0.62, g) * smoothstep(2.95, 2.15, g))
	for k in _son(13):               # la melena de humo, por detrás
		var f := fposmod(h * 0.7 + float(k) / _son(13), 1.0)
		var a := PI * (0.02 + 0.96 * _d(k, 61))
		var q := mira * Vector3(cos(a) * (0.55 + 0.45 * f), 0.05 + sin(a) * (0.40 + 0.45 * f), -0.65)
		_bocanada(sitio + q * talla / 3.7, 0.65 + 0.70 * f, JADE.lerp(HUMO, _d(k, 62)), 0.62 * va * sale * smoothstep(0.0, 0.2, f) * smoothstep(1.0, 0.5, f), f * 14.0, a + k, 0.02)


# El humo que lo envuelve por los pies y la luz que se le va. f: segundos desde que le toca
func _miedo(pie: Vector3, boca: Vector3, hace: float) -> void:
	var f := hace / 1.9
	if f <= 0.0 or f >= 1.0:
		return
	var fuerza := smoothstep(0.0, 0.1, f) * smoothstep(1.0, 0.7, f)
	for k in _son(4):
		var s := fposmod(f * 2.4 + k / 4.0, 1.0)
		var a := TAU * k / 4.0 + f * 9.0
		_bocanada(pie + Vector3(cos(a) * 0.26, 0.08 + s * 0.45, sin(a) * 0.26), 0.60 + 0.3 * s, Color(0.42, 0.33, 0.52), 0.34 * fuerza * sin(s * PI), 6.0 + 8.0 * s, a, 0.25)
	for k in _son(11):
		var s := (f - 0.04 - 0.05 * k * 11.0 / _son(11)) / 0.32
		if s > 0.0 and s < 1.0:
			var a := pie + Vector3.UP * 0.75
			var q := a.lerp(boca, s * s) + Vector3.UP * sin(s * PI) * 0.6 + Vector3(sin(s * 9.0 + k), 0, cos(s * 9.0 + k)) * 0.10
			_chispa(q, ((boca - a) * (1.0 + 2.0 * s)).limit_length(0.42) + Vector3.UP * cos(s * PI) * 0.10, 0.105 * (1.0 - 0.45 * s), VIOLETA if k % 3 else Color(0.95, 0.60, 1.0), sin(s * PI))
	_resplandor(pie + Vector3.UP * 0.7, 0.55, VIOLETA, 0.40 * fuerza)


# Cómo se va: ocho nubes de polvo se le vienen encima, lo tapan, y se cierran hasta un punto. Los 0,67 s del original, y el medio que queda
func _despedida(o: Vector3, t: float, azar: float) -> void:
	var cae := t / 0.28
	if cae < 1.0:
		for k in 8:
			var a := TAU * k / 8.0 + azar + cae * 0.9
			for j in 3:              # cada una, de tres bocanadas
				var q := Vector3(cos(a + 0.14 * (j - 1)), 0.28 * sin(k * 2.0) + 0.10 * j, sin(a + 0.14 * (j - 1))) * lerpf(2.2, 0.60, cae * cae)
				_bocanada(o + q, 0.55 + 0.80 * cae + 0.15 * j, TIERRA.lerp(ARENA, _d(k * 3 + j, 71)), 0.80 * smoothstep(0.0, 0.25, cae) * smoothstep(1.0, 0.85, cae), 1.0 + 6.0 * cae, a * 2.0 + j + cae * 2.0, 0.05)
	var cierra := smoothstep(0.34, 0.82, t)
	for k in _son(38):
		var a := _d(k, 72) * TAU + t * (3.0 + 5.0 * cierra)
		var b := _d(k, 73) * 2.0 - 1.0
		var lejos := 1.15 * (1.0 - cierra) * sqrt(_d(k, 74))
		_bocanada(o + Vector3(cos(a) * lejos, b * 0.80 * (1.0 - cierra), sin(a) * lejos), (1.25 - 1.05 * cierra) * (0.75 + 0.5 * _d(k, 75)), TIERRA.lerp(ARENA, _d(k, 76)), 0.85 * smoothstep(0.12, 0.27, t) * smoothstep(0.95, 0.76, t),
				2.0 + 9.0 * smoothstep(0.1, 0.9, t), a + k, 0.05 + 0.5 * cierra)
	for k in _son(26):               # las chispas que se lleva el remolino, y la que queda
		var f := (t - 0.10 - 0.25 * _d(k, 77)) / 0.55
		if f > 0.0 and f < 1.0:
			var a := _d(k, 78) * TAU + f * 7.0
			var r := (1.0 - f) * (0.7 + 0.8 * _d(k, 79))
			_chispa(o + Vector3(cos(a) * r, (_d(k, 80) * 1.8 - 0.9) * (1.0 - f), sin(a) * r), Vector3(-sin(a), 0.1, cos(a)) * 0.22 * (1.0 - 0.5 * f), 0.045, COLORES[k % 3], sin(f * PI))
	_resplandor(o, 1.6 - 0.9 * cierra, VERDE, 0.65 * smoothstep(0.05, 0.2, t) * smoothstep(0.70, 0.35, t))
	_resplandor(o, 0.9, ORO.lerp(Color.WHITE, 0.4), smoothstep(0.66, 0.80, t) * smoothstep(1.08, 0.84, t))
	for k in _son(12):
		var f := (t - 0.78) / 0.30
		if f > 0.0 and f < 1.0:
			var d := Vector3(_d(k, 81) - 0.5, _d(k, 82) - 0.3, _d(k, 83) - 0.5).normalized()
			_chispa(o + d * 0.7 * sqrt(f), d * 0.14 * (1.0 - f), 0.035, COLORES[k % 5], 1.0 - f)


func _son(cuantas: int) -> int:
	return maxi(roundi(cuantas * _cuantas), 2)


# debajo: del colchón, que no pasa nunca por encima de la alfombra
func _bocanada(donde: Vector3, talla: float, color: Color, fuerza: float, cuadro: float, giro: float, brilla: float, debajo := false) -> void:
	if fuerza > 0.012 and talla > 0.02:
		color.a = minf(fuerza, 1.0)
		_bocanadas.append([donde.distance_squared_to(_ojo), Transform3D(Basis().scaled(Vector3.ONE * talla), donde), color, Color(giro, clampf(cuadro, 0.0, 14.99), -1.0 if debajo else 1.0, brilla)])


# va: para dónde, y en cuánto se estira
func _chispa(donde: Vector3, va: Vector3, ancho: float, color: Color, fuerza: float) -> void:
	if fuerza > 0.01:
		color.a = minf(fuerza, 1.0)
		Estelas3D.poner(_luz, Transform3D(Basis(va if va.length() > ancho else Vector3.RIGHT * ancho, Vector3.UP * ancho, Vector3.BACK * ancho), donde), color, Color(0, 0, 0, 0))


func _resplandor(donde: Vector3, talla: float, color: Color, fuerza: float) -> void:
	if fuerza > 0.01:
		color.a = minf(fuerza, 1.0)
		Estelas3D.poner(_luz, Transform3D(Basis().scaled(Vector3.ONE * talla), donde), color, Color(1, 0, 0, 0))


# A cuánto de la orilla de lo que alcanza, en casilleros desde el medio: más de 0, adentro
static func _adentro(p: Vector2) -> float:
	var q := p.abs()
	return maxf(maxf(minf(4.5 - q.x, 1.5 - q.y), minf(3.5 - q.x, 3.5 - q.y)), minf(2.5 - q.x, 4.5 - q.y))


func _sobre(p: Vector2, alto: float) -> Vector3:
	return Vector3(p.x, maxf(mapa.altura(p.x, p.y), Mapa3D.AGUA) + alto, p.y)


# Azar repetible de 0 a 1
static func _d(k: int, cual: int) -> float:
	return fposmod(sin(k * 127.1 + cual * 311.7) * 43758.5453, 1.0)


static func _pieza(malla: Mesh, sombreador: String, turno: int) -> MeshInstance3D:
	var r := MeshInstance3D.new()
	var m := ShaderMaterial.new()
	m.shader = load("res://sombreadores/%s.gdshader" % sombreador)
	m.render_priority = turno
	r.mesh = malla
	r.material_override = m
	r.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	r.visible = false
	return r


# El pedazo de suelo donde se dibuja: sigue el relieve, un poco por encima del pasto
func _suelo(medio: Vector2) -> MeshInstance3D:
	var lado := 5.0
	var n := 30
	var v := PackedVector3Array()
	var uv := PackedVector2Array()
	var idx := PackedInt32Array()
	for j in n + 1:
		for i in n + 1:
			var q := Vector2(i, j) / n * 2.0 * lado - Vector2.ONE * lado
			v.append(_sobre(medio + q, 0.08))
			uv.append(q)
			if i < n and j < n:
				var k := j * (n + 1) + i
				idx.append_array([k, k + 1, k + n + 2, k, k + n + 2, k + n + 1])
	var r := _pieza(_malla(v, uv, idx), "genio_suelo", 1)
	(r.material_override as ShaderMaterial).set_shader_parameter("dura", DURA - 0.1)
	return r


static func _malla(v: PackedVector3Array, uv: PackedVector2Array, idx: PackedInt32Array, normales := PackedVector3Array(), colores := PackedColorArray()) -> ArrayMesh:
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_TEX_UV] = uv
	a[Mesh.ARRAY_INDEX] = idx
	if normales:
		a[Mesh.ARRAY_NORMAL] = normales
		a[Mesh.ARRAY_COLOR] = colores
	var r := ArrayMesh.new()
	r.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	return r


# El embudo: tres capas, finas en el suelo y abiertas arriba, donde se vuelven los hombros de la cara
static func _tornear() -> ArrayMesh:
	var v := PackedVector3Array()
	var uv := PackedVector2Array()
	var nor := PackedVector3Array()
	var col := PackedColorArray()
	var idx := PackedInt32Array()
	var lados := 40
	var pisos := 18
	for c in 3:
		var base := v.size()
		for j in pisos + 1:
			var y := float(j) / pisos
			var r := (0.17 + 0.95 * pow(y, 1.6) + 0.55 * exp(-y * 16.0)) * (1.0 - 0.24 * c)
			for i in lados + 1:
				var a := TAU * i / lados
				v.append(Vector3(cos(a) * r, y * 2.6, sin(a) * r))
				nor.append(Vector3(cos(a), -0.45, sin(a)).normalized())
				uv.append(Vector2(float(i) / lados, y))
				col.append(Color(c / 2.0, 0, 0))
				if i < lados and j < pisos:
					var k := base + j * (lados + 1) + i
					idx.append_array([k, k + lados + 1, k + lados + 2, k, k + lados + 2, k + 1])
	return _malla(v, uv, idx, nor, col)


# La cabeza sola, con el centro en el medio: los triángulos del modelo que se mueven con ella, sin el rodete ni los aros
static func _cabeza(ruta: String) -> ArrayMesh:
	var escena: Node = (load(ruta) as PackedScene).instantiate()
	var m: Dictionary = escena.get_meta("tropa")
	escena.free()
	var suyos := ["cabeza", "barba", "oreja_i", "oreja_d"].map(func(h: String) -> int: return m.columnas[h])
	var a: Array = (m.mallas.cerca as ArrayMesh).surface_get_arrays(0)
	var huesos: PackedByteArray = a[Mesh.ARRAY_CUSTOM0]
	var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var quedan := PackedInt32Array()
	var caja := AABB()
	var todos: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	for i in range(0, todos.size(), 3):
		var q0 := v[todos[i]]
		if q0.y > 1.418 and absf(q0.x) < 0.062:      # el anillo del rodete
			continue
		if [0, 1, 2].all(func(k: int) -> bool: return huesos[todos[i + k] * 4] in suyos):
			for k in 3:
				quedan.append(todos[i + k])
				var q := v[todos[i + k]]
				caja = AABB(q, Vector3.ZERO) if quedan.size() == 1 else caja.expand(q)
	var medio := caja.get_center()
	medio.y = caja.position.y + 0.30
	for i in v.size():
		v[i] -= medio
	var b := []
	b.resize(Mesh.ARRAY_MAX)
	b[Mesh.ARRAY_VERTEX] = v
	for que in [Mesh.ARRAY_NORMAL, Mesh.ARRAY_TANGENT, Mesh.ARRAY_TEX_UV]:
		b[que] = a[que]
	b[Mesh.ARRAY_INDEX] = quedan
	var r := ArrayMesh.new()
	r.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, b)
	return r
