# El poder de Kukulcán, lo que lleva siempre alrededor y cómo se va. Es sólo aspecto: qué hace está en la simulación (UnitGod::cast_power), y acá se muestra qué,
# dónde y hasta dónde: a los soldados mayas del mismo reino que estén adentro los hace pelear mejor.
#   Antes    (0,42 s) la luz se le junta en la cúpula de la frente, y el corazón de la rueda ya se enciende en la tierra, ahí donde va a caer.
#   El golpe una serpiente de luz baja de su boca al suelo; polvo, y una rueda del calendario se dibuja glifo por glifo hasta el borde de lo que alcanza.
#   Después  a cada soldado maya de ese reino que quedó adentro le trepa un remolino de luz y plumas. A los demás, nada: así se ve a quién le sirvió. La rueda se apaga
#            a pedazos, como una brasa, y las últimas plumas caen.
# Una orden de dibujo para todo lo que flota, una más y una luz por poder, y ninguna si no hay ningún Kukulcán a la vista. Las cuentas salen de la hora y de un número:
# la misma partida se ve igual dos veces. Cuánto flota lo dice Nivel3D («particulas»). 7k-moderno. GPL-3.0-or-later.
class_name PoderKukulcan
extends Node3D

const DIOS := 2                      # GOD_MAYA
const RAZA := 2                      # RACE_MAYA
const SALE := 0.42                   # cuánto falta para que salga, desde que Entidades3D lo avisa (DEL_GOLPE)
const DURA := 3.2
const ALCANCE := 4                   # cast_power_range - 1
## La mitad de lo que mide la zona, de lado y de fondo. Una elipse de esto pasa justo entre los casilleros que alcanza() dice que sí y los que no: lo revisa _ready().
const RADIOS := Vector2(4.38, 4.74)
const NARANJA := Color(1.0, 0.62, 0.20)
const ORO := Color(1.0, 0.82, 0.42)
const POLVO := Color(0.86, 0.76, 0.58)
const DE_PENACHO: Array[Color] = [Color(0.93, 0.27, 0.16), Color(0.98, 0.94, 0.86), Color(0.24, 0.70, 0.84), Color(1.0, 0.60, 0.20), Color(0.93, 0.27, 0.16)]
const FRENTE := Vector3(0, 1.10, 0.82)      # la cúpula y la boca, en los ejes del modelo quieto
const BOCA := Vector3(0, 0.55, 1.15)

enum { DESTELLO, POLVO_A, POLVO_B, QUETZAL, PLUMA, BRASA, FILAMENTO, VAPOR, COLUMNA }

var mapa: Mapa3D

var _motas := Estelas3D.nodo("res://sombreadores/kukulcan_mota.gdshader", {"motas": "res://arte/unidades/kukulcan_motas_color.webp"}, QuadMesh.new())
var _poderes: Array[Dictionary] = []
var _donde := {}                     # id -> cómo se dibujó cada Kukulcán en este cuadro
var _reloj := 0.0
var _cuanto := 1.0                   # Nivel3D «particulas»


func _ready() -> void:
	(_motas.material_override as ShaderMaterial).render_priority = 2
	add_child(_motas)
	for y in range(-6, 7):
		for x in range(-6, 7):
			assert(alcanza(Vector2i(x, y)) == ((Vector2(x, y) / RADIOS).length() < 1.0))
	# uno escondido: Entidades3D lo ensaya al empezar, y la placa ya conoce el dibujo del suelo cuando se usa el primer poder
	var muestra := _dibujo(PackedVector3Array([Vector3.ZERO, Vector3.RIGHT, Vector3.BACK]), PackedVector2Array([Vector2.ZERO, Vector2.RIGHT, Vector2.DOWN]), PackedInt32Array([0, 1, 2]))
	muestra.visible = false
	add_child(muestra)


## Si a ese casillero, contado desde el del medio, llega: el mismo recorrido de UnitGod::cast_power.
static func alcanza(d: Vector2i) -> bool:
	return absi(d.y) <= ALCANCE and absi(d.x) <= ALCANCE - absi(d.y) / 2


## delta = 0 en pausa.
func empezar(delta: float) -> void:
	_reloj += delta
	_donde.clear()
	_cuanto = float(Nivel3D.de("particulas"))
	_motas.set_meta("cuantos", 0)


## Usó su poder. donde: x, z del mundo. Mira en la foto a quién le toca.
func lanzar(id: int, reino: int, donde: Vector2, sim: Simulacion) -> void:
	var c := Vector2i((donde + Vector2.ONE * Mapa3D.MITAD).floor())
	var p := {"id": id, "hace": -SALE, "medio": Vector2(c) + Vector2.ONE * (0.5 - Mapa3D.MITAD), "a": []}
	var u := sim.unidades()
	for i in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
		var suyo := Vector2i((Vector2(Entidades3D.mundo(u[i + Simulacion.UNIDAD_X]), Entidades3D.mundo(u[i + Simulacion.UNIDAD_Y])) + Vector2.ONE * Mapa3D.MITAD).floor()) - c
		if u[i + Simulacion.UNIDAD_REINO] == reino and u[i + Simulacion.UNIDAD_RAZA] == RAZA and char(u[i + Simulacion.UNIDAD_CLASE]) == "H" and alcanza(suyo):
			p.a.append(u[i + Simulacion.UNIDAD_ID])
	p.suelo = _suelo(p.medio)
	p.luz = OmniLight3D.new()
	p.luz.light_color = NARANJA.lerp(ORO, 0.6)
	p.luz.omni_range = 7.5
	p.luz.omni_attenuation = 1.2
	p.luz.light_energy = 0.0
	add_child(p.suelo)
	add_child(p.luz)
	_poderes.append(p)


## Un Kukulcán en este cuadro: cómo se dibujó y qué hace.
func ser(id: int, donde: Transform3D, clip: String, t: float, azar: float) -> void:
	_donde[id] = donde
	if clip == "morir":
		_se_va(donde, t, azar)
		return
	# las del original, que siempre lo acompañan: acá, destellos que se encienden y se apagan mientras derivan, cada uno a su hora
	for k in maxi(roundi(9 * _cuanto), 4):
		var dura := 2.2 + 1.6 * _d(k, 1)
		var f := (_reloj + azar * 31.0) / dura + _d(k, 2)
		var vez := int(floorf(f)) * 17 + k
		f = fposmod(f, 1.0)
		var a := _d(vez, 3) * TAU + f * 0.8
		var q := donde * Vector3(cos(a) * (0.75 + 0.45 * _d(vez, 4)), -0.35 + 1.5 * _d(vez, 5) + 0.25 * f, sin(a) * 1.45 - 0.3 - 0.35 * f)
		var va := pow(sin(f * PI), 2.0) * (0.75 + 0.25 * sin(_reloj * 13.0 + k * 2.3))
		_uno(q, (0.30 + 0.30 * _d(vez, 6)) * (0.6 + 0.4 * va), NARANJA.lerp(ORO, _d(vez, 7)), va, DESTELLO, _d(vez, 8) * TAU)
	# y polvo de oro muy fino que le sale del manto
	for k in roundi(16 * _cuanto):
		var f := _reloj / 3.4 + _d(k, 11) + azar
		var vez := int(floorf(f)) * 29 + k
		f = fposmod(f, 1.0)
		var q := donde * Vector3((_d(vez, 12) - 0.5) * 1.1 + 0.15 * sin(f * 6.0 + k), 0.15 - 0.95 * f + 0.45 * _d(vez, 13), 0.5 - 1.5 * _d(vez, 14) - 0.5 * f)
		_uno(q, 0.035 + 0.03 * _d(vez, 15), ORO, 0.75 * sin(f * PI), BRASA, k)
	# de vez en cuando se le suelta una pluma
	var f := _reloj / 5.5 + azar
	var vez := int(floorf(f)) + int(azar * 1000.0)
	f = fposmod(f, 1.0) * 1.35
	if f < 1.0:
		var q := donde * Vector3((_d(vez, 16) - 0.5) * 0.9 + 0.30 * sin(f * 8.0), -0.25 - 1.7 * f, -0.75 - 0.6 * f)
		_pluma(q, 0.26, QUETZAL if vez % 3 else PLUMA, smoothstep(0.0, 0.08, f) * smoothstep(1.0, 0.85, f), f * 8.0 + vez, vez)


## Después de poner a todos. lugares: id -> dónde quedó cada uno. delta = 0 en pausa.
func subir(lugares: Dictionary, delta: float) -> void:
	var quedan: Array[Dictionary] = []
	for p in _poderes:
		p.hace += delta
		if p.hace >= DURA:
			p.suelo.queue_free()
			p.luz.queue_free()
			continue
		quedan.append(p)
		(p.suelo.material_override as ShaderMaterial).set_shader_parameter("hace", p.hace)
		_del_poder(p, p.hace, lugares)
	_poderes = quedan
	Estelas3D.subir_uno(_motas)


func _del_poder(p: Dictionary, h: float, lugares: Dictionary) -> void:
	var medio := _sobre(p.medio, 0.05)
	var suyo: Transform3D = _donde.get(p.id, Transform3D(Basis(), (lugares.get(p.id, medio + Vector3.UP * 2.3) as Vector3)))
	var luz: OmniLight3D = p.luz
	if h < 0.0:                      # antes: la luz entra en espiral a la cúpula, y se enciende
		var f := h / SALE + 1.0
		var a_donde := suyo * FRENTE
		luz.position = a_donde
		luz.light_energy = 1.6 * f * f
		for k in roundi(30 * _cuanto):
			var s := clampf(f * 1.5 - 0.5 * _d(k, 21), 0.0, 1.0)
			var a := _d(k, 22) * TAU + s * s * 5.0
			var r := (1.0 - s) * (0.7 + 1.0 * _d(k, 23))
			_uno(a_donde + Vector3(cos(a) * r, (1.0 - s) * (_d(k, 24) - 0.4) * 1.6, sin(a) * r), 0.10 + 0.16 * _d(k, 25) * s, ORO, sin(s * PI), DESTELLO if k % 3 == 0 else BRASA, k)
		_uno(a_donde, 0.5 + 1.1 * f, ORO, 0.7 * f * f, DESTELLO, 0.4)
		_uno(medio + Vector3.UP * 0.1, 0.8 * f, ORO, 0.4 * f, DESTELLO, 1.0)
		return
	luz.position = medio + Vector3.UP * 1.5
	luz.light_energy = (1.5 + 3.0 * smoothstep(0.55, 0.05, h)) * smoothstep(0.0, 0.10, h) * smoothstep(DURA * 0.96, 0.7, h) * (0.94 + 0.06 * sin(h * 23.0))
	_serpiente(suyo * BOCA, medio, h, p.id)
	# el golpe: destello, y el polvo que corre hasta el borde
	var golpe := smoothstep(0.10, 0.18, h) * smoothstep(0.75, 0.18, h)
	_uno(medio + Vector3.UP * 0.35, 1.0 + 3.6 * golpe, ORO, golpe, DESTELLO, 0.7)
	for k in roundi(42 * _cuanto):
		var f := (h - 0.14 - 0.06 * _d(k, 31)) / (1.1 + 0.7 * _d(k, 32))
		if f > 0.0 and f < 1.0:
			var a := TAU * (k + 0.8 * _d(k, 33)) / (42.0 * _cuanto)
			var r := (0.35 + 0.60 * _d(k, 34)) * (1.0 - pow(1.0 - f, 3.2))
			_uno(_sobre(p.medio + Vector2(cos(a), sin(a)) * RADIOS * r, 0.12 + 0.35 * f), 0.5 + 1.3 * f, POLVO, 0.42 * smoothstep(0.0, 0.08, f) * pow(1.0 - f, 1.5), POLVO_A + k % 2, a + f * 0.7, 0.85)
	# de los glifos suben brasas, cada una cuando su glifo ya está
	for k in roundi(110 * _cuanto):
		var a := _d(k, 41) * TAU
		var r := sqrt(_d(k, 42)) * 0.96
		var f := (h - 0.15 - 0.75 * r - 1.1 * _d(k, 43)) / (0.9 + 0.7 * _d(k, 44))
		if f > 0.0 and f < 1.0:
			var q: Vector2 = p.medio + Vector2(cos(a), sin(a)) * RADIOS * r + Vector2(sin(f * 5.0 + k), cos(f * 4.0 + k * 2.0)) * 0.12
			_uno(_sobre(q, 0.05 + (0.6 + 1.1 * _d(k, 45)) * f), (0.05 + 0.07 * _d(k, 46)) * (1.0 - 0.5 * f), NARANJA.lerp(ORO, _d(k, 47)), smoothstep(0.0, 0.1, f) * (1.0 - f), BRASA if k % 5 else DESTELLO, k)
	# las plumas: saltan con el golpe, giran en rueda y caen planeando
	for k in roundi(26 * _cuanto):
		var f := (h - 0.14 - 0.25 * _d(k, 51)) / (2.0 + 0.8 * _d(k, 52))
		if f > 0.0 and f < 1.0:
			var a := _d(k, 53) * TAU + 1.5 * (1.0 - pow(1.0 - f, 2.0))
			var r := (0.15 + 0.70 * _d(k, 54)) * (1.0 - pow(1.0 - f, 3.0))
			var alto := (1.3 + 1.2 * _d(k, 55)) * (1.0 - pow(1.0 - minf(f * 3.0, 1.0), 2.0)) * (1.0 - smoothstep(0.25, 1.0, f))
			_pluma(_sobre(p.medio + Vector2(cos(a), sin(a)) * RADIOS * r + Vector2(sin(f * 10.0 + k), 0) * 0.14, 0.05 + alto), 0.34 + 0.14 * _d(k, 56), QUETZAL if k % 2 else PLUMA,
					smoothstep(0.0, 0.05, f) * smoothstep(1.0, 0.88, f), f * 11.0 + k, k)
	for id: int in p.a:              # a quién le sirvió
		if not lugares.has(id):
			continue
		var pie: Vector3 = lugares[id]
		var f: float = (h - 0.30 - 0.11 * Vector2(pie.x, pie.z).distance_to(p.medio)) / 1.75
		if f <= 0.0 or f >= 1.0:
			continue
		var va := smoothstep(0.0, 0.10, f) * smoothstep(1.0, 0.60, f)
		_poner(Transform3D(Basis(Vector3.RIGHT * 0.85, Vector3.UP * (1.2 + 0.9 * smoothstep(0.0, 0.3, f)), Vector3.BACK), pie), NARANJA, 0.75 * va, COLUMNA, 0.0, h * 1.1 + _d(id, 61))
		_uno(pie + Vector3.UP * 0.10, 1.1, NARANJA, 0.55 * va, DESTELLO, id)
		for k in maxi(roundi(9 * _cuanto), 4):      # dos hebras de luz que le trepan
			var s := fposmod(f * 1.9 + k / 9.0, 1.0)
			var a := PI * (k % 2) + s * 6.5 + id
			_uno(pie + Vector3(cos(a) * 0.32, 0.05 + s * 1.25, sin(a) * 0.32), 0.07 + 0.09 * (k % 2), ORO, va * sin(s * PI), BRASA if k % 3 else DESTELLO, k)
		for k in 2:
			var s := clampf(f * 1.3 - 0.2 * k, 0.0, 1.0)
			var a := PI * k + s * 7.0 + id
			_pluma(pie + Vector3(cos(a) * 0.42, 0.15 + s * 1.3, sin(a) * 0.42), 0.22, QUETZAL, va * sin(s * PI), a, id + k)


# La serpiente de luz: sale de la boca, baja ondulando y entra en la tierra. Un cuerpo de filamentos, y plumas a los costados
func _serpiente(de: Vector3, a: Vector3, h: float, id: int) -> void:
	if h > 0.75:
		return
	var n := 16
	var lado := (a - de).cross(Vector3.UP).normalized() if absf((a - de).normalized().y) < 0.99 else Vector3.RIGHT
	var otro := (a - de).normalized().cross(lado)
	var antes := de
	for k in n + 1:
		var s := float(k) / n
		var t := s * 1.0
		var panza := sin(s * PI)
		var q := de.lerp(a, t) + Vector3.UP * panza * 0.35 + (lado * sin(s * 10.0 - h * 17.0) + otro * cos(s * 10.0 - h * 17.0)) * 0.24 * panza
		# la cabeza llega a los 0,16 s; la cola, a los 0,5
		var va := smoothstep(s * 0.16, s * 0.16 + 0.03, h) * smoothstep(0.30 + s * 0.35, 0.10 + s * 0.35, h)
		if k > 0 and va > 0.0:
			_poner(Transform3D(Basis(Vector3.RIGHT * (0.55 - 0.2 * s), (q - antes) * 1.7, Vector3.BACK), antes), ORO, va, COLUMNA, 0.0, h * 2.0 + s * 0.8)
			_uno(q, 0.55, NARANJA, 0.65 * va, DESTELLO, k)
			if k % 2:
				_uno(q + lado * sin(k * 2.0) * 0.12, 0.40, ORO, 0.8 * va, PLUMA, k * 1.3 + h * 4.0)
		antes = q


# Cómo se va, en 1,33 s: la luz le entra, revienta en polvo de oro y plumas, queda la cruz de luz del original, y las plumas bajan solas
func _se_va(donde: Transform3D, t: float, azar: float) -> void:
	var o := donde * Vector3(0, 0.45, 0)
	var junta := smoothstep(0.0, 0.55, t) * smoothstep(0.95, 0.60, t)
	for k in roundi(26 * _cuanto):
		var s := clampf((t - 0.3 * _d(k, 71)) / 0.5, 0.0, 1.0)
		if s > 0.0 and s < 1.0:
			var a := _d(k, 72) * TAU + s * 3.0
			_uno(o + Vector3(cos(a), (_d(k, 73) - 0.4) * 1.2, sin(a)) * (1.0 - s) * 2.0, 0.08 + 0.12 * s, ORO, sin(s * PI), BRASA, k)
	_uno(o, 0.8 + 3.4 * junta, ORO, 0.85 * junta, DESTELLO, 0.0)
	var f := (t - 0.55) / 1.05
	if f <= 0.0 or f >= 1.0:
		return
	var abre := 1.0 - pow(1.0 - f, 3.0)
	for k in roundi(16 * _cuanto):   # las puntas del estallido, como en el dibujo del mapa
		var d := Vector3(_d(k, 81) * 2.0 - 1.0, _d(k, 82) * 1.5 - 0.5, _d(k, 83) * 2.0 - 1.0).normalized()
		var largo := (0.7 + 1.3 * _d(k, 84)) * smoothstep(0.0, 0.18, f)
		if largo > 0.02 and f < 0.5:
			_poner(Transform3D(Basis(Vector3.RIGHT * minf(0.26, largo * 0.24), d * largo, Vector3.BACK), o + d * abre * 0.25), NARANJA.lerp(ORO, _d(k, 85)), 0.7 * smoothstep(0.5, 0.08, f), COLUMNA, 0.0, _d(k, 86) + f)
	for k in roundi(20 * _cuanto):
		var a := _d(k, 91) * TAU
		var r := (0.5 + 1.1 * _d(k, 92)) * abre
		_uno(o + Vector3(cos(a) * r, (_d(k, 93) - 0.4) * 1.2 * abre, sin(a) * r), 0.5 + 1.3 * abre, ORO.lerp(POLVO, 0.6), 0.40 * smoothstep(0.0, 0.08, f) * pow(1.0 - f, 1.4), POLVO_A + k % 2, a + f, 0.35)
	for k in roundi(44 * _cuanto):
		var a := _d(k, 101) * TAU + azar + 0.8 * abre
		var r := (0.3 + 1.7 * _d(k, 102)) * abre
		_pluma(o + Vector3(cos(a) * r, (_d(k, 103) - 0.15) * 1.7 * abre - 1.5 * f * f, sin(a) * r), 0.34 + 0.20 * _d(k, 104), QUETZAL if k % 2 else PLUMA, smoothstep(0.0, 0.04, f) * smoothstep(1.0, 0.75, f), f * 9.0 + k, k)
	for k in roundi(60 * _cuanto):
		var a := TAU * _d(k, 111)
		var r := (0.6 + 1.6 * _d(k, 112)) * abre
		_uno(o + Vector3(cos(a) * r, (_d(k, 113) - 0.4) * 2.0 * abre + 0.4 * f, sin(a) * r), 0.06 + 0.10 * _d(k, 114), NARANJA.lerp(ORO, _d(k, 115)), pow(1.0 - f, 1.2), BRASA if k % 4 else DESTELLO, k)
	_uno(o, 2.8 * sin(sqrt(f) * PI) + 0.1, ORO, smoothstep(0.9, 0.2, f), DESTELLO, 0.0)


# Una pluma que cae dando vueltas sobre su cañón: el ancho que se le ve cambia. Las que no son de quetzal llevan los colores de su penacho
func _pluma(donde: Vector3, largo: float, que: int, fuerza: float, vuelta: float, k: int) -> void:
	var ancho := largo * (0.35 + 0.65 * absf(cos(vuelta * 0.7)))
	_poner(Transform3D(Basis().scaled(Vector3(ancho, largo, 1.0)), donde), Color.WHITE if que == QUETZAL else DE_PENACHO[absi(k) % DE_PENACHO.size()], fuerza, que, sin(vuelta) * 0.9 + k * 2.4, 0.0, 0.9)


func _uno(donde: Vector3, talla: float, color: Color, fuerza: float, que: int, giro: float, tapa := 0.0) -> void:
	_poner(Transform3D(Basis().scaled(Vector3.ONE * talla), donde), color, fuerza, que, giro, giro, tapa)


func _poner(donde: Transform3D, color: Color, fuerza: float, que: int, giro: float, azar: float, tapa := 0.0) -> void:
	color.a = clampf(fuerza, 0.0, 1.0)
	if color.a > 0.004:
		Estelas3D.poner(_motas, donde, color, Color(giro, que, azar, tapa))


func _sobre(p: Vector2, alto: float) -> Vector3:
	return Vector3(p.x, maxf(mapa.altura(p.x, p.y), Mapa3D.AGUA) + alto, p.y)


# Azar repetible de 0 a 1
static func _d(k: int, cual: int) -> float:
	return fposmod(sin(k * 127.1 + cual * 311.7) * 43758.5453, 1.0)


# El pedazo de suelo donde se dibuja: sigue el relieve, un poco por encima del pasto
func _suelo(medio: Vector2) -> MeshInstance3D:
	const LADO := 5.0
	const N := 36
	var v := PackedVector3Array()
	var uv := PackedVector2Array()
	var idx := PackedInt32Array()
	for j in N + 1:
		for i in N + 1:
			var q := Vector2(i, j) / N * 2.0 * LADO - Vector2.ONE * LADO
			v.append(_sobre(medio + q, 0.08))
			uv.append(q)
			if i < N and j < N:
				var k := j * (N + 1) + i
				idx.append_array([k, k + 1, k + N + 2, k, k + N + 2, k + N + 1])
	var r := _dibujo(v, uv, idx)
	var m: ShaderMaterial = r.material_override
	m.set_shader_parameter("hace", -SALE)
	m.set_shader_parameter("dura", DURA)
	m.set_shader_parameter("radios", RADIOS)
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
	m.shader = load("res://sombreadores/kukulcan_suelo.gdshader")
	m.render_priority = 1
	m.set_shader_parameter("glifos", load("res://arte/unidades/kukulcan_glifos_color.webp"))
	m.set_shader_parameter("motas", load("res://arte/unidades/kukulcan_motas_color.webp"))
	var r := MeshInstance3D.new()
	r.mesh = malla
	r.material_override = m
	r.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return r
