# Lo que uNkulunkulu lleva alrededor, su poder y cómo se va. Lo llama poder_humo.gd. Es sólo aspecto: qué hace está en la simulación (UnitGod::cast_power).
#   En reposo   le cae de arriba la luz de su lámina, con polvo flotando adentro; luciérnagas de cuatro colores le andan cerca, y alumbra apenas el suelo de abajo.
#   Su poder    un general zulú propio manda mejor. Junta la luz en los puños y la siembra en el casillero: la tierra salta, se le encienden raíces, y salen otras de
#               verdad, que se enroscan en el general (o en el fuerte, si está adentro), echan hojas y le cierran una corona encima. Al final se secan y se deshacen.
#               Si ahí no había nadie, salen, buscan, no encuentran y se vuelven a hundir. El casillero que alcanza es el que reverdece y echa brotes; las raíces de luz del suelo se le escapan un poco.
#   Se va       la luz lo llena y se deshace en hojas (el sombreador del modelo); queda una bolita, que se abre en semillas.
# Las cuentas salen del reloj de la partida y de un número: en pausa todo queda quieto, y la misma partida se ve igual dos veces. Sin él, ninguna orden de dibujo.
# Cuántas partículas: Nivel3D «particulas»; lo que dice qué pasa y dónde (raíces, corona, casillero) está en todos los niveles.
# 7k-moderno. GPL-3.0-or-later.
class_name PoderUnkulunkulu
extends Node3D

const SALE := 0.30                   # cuánto falta para que lo suelte, desde que Entidades3D lo avisa
const DURA := 3.8
const EN_VANO := 2.1                 # y lo que dura si no había nadie
const LADO_SUELO := 1.7              # medio lado del pedazo de suelo que se enciende: el casillero y las raíces que se le escapan
const VERDE := Color(0.62, 0.95, 0.36)
const ORO := Color(1.0, 0.84, 0.42)
const LILA := Color(0.80, 0.74, 1.0)
const LUCES := [Color(0.55, 1.0, 0.50), Color(1.0, 0.50, 0.62), Color(0.58, 0.68, 1.0), Color(1.0, 0.86, 0.45)]      # las de su lámina
const TEXTURAS := "res://arte/unidades/unkulunkulu_"

enum { LUCIERNAGA, JIRON, HOJA, HOJA_DOBLADA, SEMILLA, POLVO, CHISPA, TIERRA }      # en el orden de unkulunkulu_luces.py

var mapa: Mapa3D

var _cosas := Estelas3D.nodo("res://sombreadores/unkulunkulu_luces.gdshader", {"dibujos": TEXTURAS + "luces_color.webp"}, QuadMesh.new())
var _rayo := Estelas3D.nodo("res://sombreadores/unkulunkulu_rayo.gdshader", {}, _cono())
var _hojas := Estelas3D.nodo("res://sombreadores/unkulunkulu_hoja.gdshader", {"dibujos": TEXTURAS + "luces_color.webp"}, _hoja())
var _lamparas := {}                  # id -> la luz de cada uno: [OmniLight3D, si se lo vio en este cuadro]
var _poderes: Array[Dictionary] = []
var _reloj := 0.0
var _muchas := 1.0


func _ready() -> void:
	add_child(_rayo)
	add_child(_hojas)
	add_child(_cosas)
	_rayo.material_override.render_priority = 0
	_cosas.material_override.render_priority = 3


## delta = 0 en pausa.
func empezar(delta: float) -> void:
	_reloj += delta
	_muchas = Nivel3D.de("particulas")
	for n: MultiMeshInstance3D in [_cosas, _rayo, _hojas]:
		n.set_meta("cuantos", 0)
	for l: Array in _lamparas.values():
		l[1] = false


## Uno en este cuadro: cómo se dibujó y qué hace.
func ser(id: int, donde: Transform3D, clip: String, t: float, azar: float) -> void:
	var se_va := clip == "morir"
	var junta := smoothstep(0.04, 0.42, t) * smoothstep(0.72, 0.52, t) if clip.begins_with("atacar") else 0.0
	var queda := smoothstep(0.95, 0.60, t) if se_va else 1.0
	var o := donde.origin
	# la luz que le cae: no gira con él
	var fuerza := (0.26 + 0.04 * sin(_reloj * 0.9 + azar * 9.0) + 0.9 * junta + (1.3 * smoothstep(0.0, 0.18, t) if se_va else 0.0)) * queda
	Estelas3D.poner(_rayo, Transform3D(Basis().scaled(Vector3(1.25, 3.7, 1.25)), o + Vector3.UP * 0.05), Color(LILA, fuerza), Color(_reloj, azar, junta, 0))
	_alumbrar(id, o + Vector3(0, -0.45, 0.2), VERDE.lerp(LILA, 0.35).lerp(ORO, junta * 0.6), (0.55 + 0.08 * sin(_reloj * 1.7 + azar * 5.0) + 2.6 * junta + (2.4 * smoothstep(0.0, 0.2, t) if se_va else 0.0)) * queda)
	for k in _n(12):                 # el polvo adentro de la luz
		var f := fposmod(_reloj * (0.045 + 0.03 * _d(k, 1)) + _d(k, 2), 1.0)
		var a := TAU * _d(k, 3) + _reloj * 0.10
		var r := 0.95 * sqrt(_d(k, 4)) * (0.45 + 0.55 * f)
		_uno(o + Vector3(cos(a) * r, 3.1 - 2.7 * f, sin(a) * r), 0.18 + 0.12 * _d(k, 5), LILA.lerp(Color.WHITE, 0.55), 0.26 * sin(f * PI) * queda, POLVO, a)
	if se_va:
		_se_deshace(o, donde, t, azar)
		return
	for k in _n(11):                 # las luciérnagas: cada una con su vuelta, sus paradas y su manera de latir
		_luciernaga(donde, k, azar)
	for k in _n(5):                  # y alguna hoja que se suelta de las zarzas
		var f := fposmod(_reloj * 0.16 + _d(k, 11), 1.0)
		var a := TAU * _d(k, 12)
		var p := donde * (Vector3(cos(a) * 0.8, 0.75 - 1.6 * f, sin(a) * 1.0) + Vector3(sin(f * 9.0 + k) * 0.16, 0, cos(f * 7.0 + k) * 0.12 - f * 0.3))
		_uno(p, 0.11 + 0.04 * _d(k, 13), Color(0.80, 0.86, 0.72), smoothstep(0.0, 0.12, f) * smoothstep(1.0, 0.75, f), HOJA + k % 2, f * 7.0 + k + sin(f * 11.0))
	if junta > 0.0:
		_juntar(donde, t, junta)


func _luciernaga(donde: Transform3D, k: int, azar: float) -> void:
	var color: Color = LUCES[k % 4]
	var quien := azar * 37.0 + k * 5.3
	var late := pow(0.5 + 0.5 * sin(_reloj * (1.5 + _d(k, 21)) + k * 2.4 + 1.4 * sin(_reloj * 0.7 + k)), 1.6)
	for j in 4:                      # ella y su estela
		var q := _vuela(quien, _reloj - 0.055 * j)
		_uno(donde * q, (0.17 + 0.05 * _d(k, 22)) * (1.0 - 0.20 * j), color, (0.25 + 0.75 * late) * [1.0, 0.34, 0.18, 0.08][j], LUCIERNAGA, 0.4 * sin(quien + _reloj))


# Dónde anda una luciérnaga: tres vaivenes que no se repiten, alrededor de él y sin cruzarle la cara
static func _vuela(quien: float, t: float) -> Vector3:
	var a := quien * 2.4 + t * (0.22 + 0.10 * sin(quien)) + 0.55 * sin(t * 0.61 + quien * 1.7)
	var r := 1.02 + 0.22 * sin(t * 0.83 + quien * 3.1) + 0.10 * sin(t * 2.3 + quien)
	return Vector3(cos(a) * r, 0.62 + 0.46 * sin(t * 0.47 + quien * 2.2) + 0.10 * sin(t * 1.9 + quien * 0.7), sin(a) * r * 1.16)


# Antes de soltarlo: la luz le baja por el rayo y le corre a los puños
func _juntar(donde: Transform3D, t: float, junta: float) -> void:
	for l: float in [-1.0, 1.0]:
		var puno := donde * Vector3(0.56 * l, lerpf(1.34, 0.72, smoothstep(0.35, 0.50, t)), lerpf(0.10, 0.62, smoothstep(0.35, 0.50, t)))
		_uno(puno, 0.55, VERDE.lerp(ORO, 0.4), 0.55 * junta, JIRON, _reloj * 2.0 * l)
		_uno(puno, 0.42, ORO, 0.9 * junta, LUCIERNAGA, 0.0)
		for k in _n(13):
			var f := (t - 0.02 - 0.26 * _d(k, 15)) / 0.24
			if f > 0.0 and f < 1.0:
				var a := TAU * _d(k, 16) + f * 4.0
				var q := (donde.origin + Vector3(cos(a) * 0.5, 2.9, sin(a) * 0.5)).lerp(puno, f * f) + Vector3(cos(a), 0, sin(a)) * 0.35 * sin(f * PI)
				_uno(q, 0.10 + 0.06 * _d(k, 18), LILA.lerp(ORO, f), sin(f * PI), LUCIERNAGA, 0.0)


## Usó su poder ahí. medio: x, z del mundo. a: a quiénes les toca. fuerte: el lugar que ocupa el edificio donde está, en casilleros del mapa, o vacío.
func lanzar(id: int, medio: Vector2, a: Array, fuerte: Rect2i) -> void:
	var p := {"id": id, "medio": medio, "a": a, "hace": -SALE, "sirve": not a.is_empty() or fuerte.has_area(), "radio": 0.25, "alto": 0.98, "eje": medio}
	if fuerte.has_area():
		p.eje = Vector2(fuerte.position) + Vector2(fuerte.size) * 0.5 - Vector2.ONE * Mapa3D.MITAD
		p.radio = fuerte.size.x * 0.5 + 0.12
		p.alto = 2.5
	p.dura = DURA if p.sirve else EN_VANO
	p.suelo = _suelo(medio)
	p.raices = _raices(p)
	p.luz = _lampara(4.2)
	p.luz.position = _sobre(p.eje, 1.7 if a else 0.9 + p.alto)
	for n: Node3D in [p.suelo, p.raices, p.luz]:
		n.visible = false
		add_child(n)
	_poderes.append(p)


## Después de poner a todos. lugares: id -> dónde quedó cada uno.
func subir(lugares: Dictionary, delta: float) -> void:
	for id: int in _lamparas.keys():
		if not _lamparas[id][1]:
			_lamparas[id][0].queue_free()
			_lamparas.erase(id)
	var quedan: Array[Dictionary] = []
	for p in _poderes:
		p.hace += delta
		if p.hace >= p.dura:
			for n: Node in [p.suelo, p.raices, p.luz]:
				n.queue_free()
			continue
		quedan.append(p)
		_brotar(p, p.hace, lugares)
	_poderes = quedan
	for n: MultiMeshInstance3D in [_rayo, _hojas, _cosas]:
		Estelas3D.subir_uno(n)


func _brotar(p: Dictionary, h: float, lugares: Dictionary) -> void:
	var medio := _sobre(p.medio, 0.04)
	if not p.has("donde") and lugares.has(p.id):
		p.donde = lugares[p.id]          # desde donde lo sembró: después puede irse
	var dios: Vector3 = p.get("donde", medio + Vector3.UP * 2.3)
	var va: Vector3 = (medio - dios) * Vector3(1, 0, 1)
	va = va.normalized() if va.length() > 0.1 else Vector3.BACK
	for l: float in [-1.0, 1.0]:     # de cada puño, un chorro de luz y semillas que cae en arco y se trenza con el otro
		var puno := dios + Vector3.UP * 0.72 + va * 0.60 + va.cross(Vector3.UP) * 0.33 * l
		for k in 22:
			var f := (h + 0.02 - 0.009 * k) / 0.26
			if f > 0.0 and f < 1.0:
				var a := f * 7.0 + PI * l * 0.5
				var q := puno.lerp(medio, f * f * 0.6 + f * 0.4) + (va.cross(Vector3.UP) * cos(a) + Vector3.UP * sin(a) * 0.6) * 0.20 * sin(f * PI)
				_uno(q, 0.24 * (1.0 - k / 30.0), VERDE.lerp(ORO, 0.5 + 0.5 * l), sin(clampf(f, 0.08, 0.92) * PI) * (1.0 - k / 26.0), LUCIERNAGA if k % 3 else JIRON, a)
	if h < 0.20:
		return
	var g := h - 0.20                # desde que la semilla toca la tierra
	var fin: float = p.dura - 0.20
	var seca := clampf((g - fin + 1.25) / 1.15, 0.0, 1.0)
	var crece := smoothstep(0.0, 0.95, g)
	if not p.sirve:
		crece *= 0.62
	p.suelo.visible = true
	p.raices.visible = true
	p.luz.visible = true
	p.luz.light_color = VERDE.lerp(ORO, 0.35 + 0.4 * smoothstep(0.7, 1.2, g))
	p.luz.light_energy = (0.9 * exp(-g * 5.0) + 0.45 * smoothstep(0.0, 0.3, g) + (0.7 * exp(-pow((g - 1.15) / 0.22, 2.0)) if p.sirve else 0.0)) * (1.0 - seca)
	var ms := p.suelo.material_override as ShaderMaterial
	ms.set_shader_parameter("hace", g)
	ms.set_shader_parameter("seca", seca)
	var mr := p.raices.material_override as ShaderMaterial
	mr.set_shader_parameter("crece", crece)
	mr.set_shader_parameter("seca", seca)
	mr.set_shader_parameter("hace", g)
	# la tierra que salta
	for k in _n(8):
		var f := (g - 0.05 * _d(k, 31)) / (0.42 + 0.25 * _d(k, 32))
		if f > 0.0 and f < 1.0:
			var a := TAU * (k + _d(k, 33)) / 8.0
			var r := 0.18 + 0.42 * (1.0 - pow(1.0 - f, 2.0))
			_uno(medio + Vector3(cos(a) * r, 0.10 + 1.5 * f * (0.62 - f * 0.55), sin(a) * r), 0.20 + 0.26 * _d(k, 34) + 0.30 * f, Color(0.92, 0.86, 0.78), 0.85 * smoothstep(1.0, 0.45, f), TIERRA, a + f * 1.5)
	_uno(medio + Vector3.UP * 0.16, 1.5, ORO, 0.75 * exp(-g * 7.0), LUCIERNAGA, 0.0)
	_savia(p, crece, seca, g)
	_retonos(p, g, seca)
	_hojas_de(p, crece, seca, g)
	if p.sirve:
		_corona(p, g, seca, lugares)
	for k in _n(26):                 # semillas y luces que suben mientras crece, y las que quedan al secarse
		var f := (g - (1.5 if k % 2 == 0 else 0.75) * _d(k, 35) - (fin - 1.25 if k % 2 else 0.0)) / (1.0 + 0.5 * _d(k, 36))
		if f > 0.0 and f < 1.0:
			var a := TAU * _d(k, 37) + f * 2.0
			var r: float = (p.radio + 0.12 + 0.25 * _d(k, 38)) * (1.0 + 0.4 * f)
			var de := _sobre(p.eje if p.sirve else p.medio, 0.1) + Vector3(cos(a) * r, f * (p.alto + 0.5) * (0.6 + 0.5 * _d(k, 39)), sin(a) * r)
			_uno(de, 0.17 if k % 3 == 0 else 0.12, LUCES[k % 4].lerp(ORO, 0.45), sin(f * PI), SEMILLA if k % 3 == 0 else LUCIERNAGA, 0.5 * sin(f * 5.0 + k))


# Los brotes que marcan el casillero: ése y ninguno más
func _retonos(p: Dictionary, g: float, seca: float) -> void:
	for k in 24:
		var lado := k / 6
		var u := (k % 6 + 0.25 + 0.5 * _d(k, 41)) / 6.0 - 0.5
		var q := Vector2(u, 0.46 - 0.05 * _d(k, 42)).rotated(lado * PI / 2.0)
		var f := smoothstep(0.0, 0.5, g - 0.10 - 0.35 * _d(k, 43)) * (1.0 - smoothstep(0.0, 0.8, seca - 0.3 * _d(k, 44)))
		if f <= 0.0:
			continue
		for j in 3:
			var giro := TAU * (j / 3.0 + _d(k, 45))
			var b := Basis(Vector3.UP, giro) * Basis(Vector3.RIGHT, 0.55 + 0.25 * sin(_reloj * 1.7 + k + j) * 0.3 + 0.7 * (1.0 - f))
			_hoja_en(Transform3D(b.scaled(Vector3.ONE * (0.13 + 0.08 * _d(k, 46 + j)) * f), _sobre(p.medio + q, 0.0)), seca, 0.16 * (1.0 - seca) * exp(-g * 0.9), _d(k, 47))


# La luz que les corre: la punta encendida mientras crecen, y después unas motas que suben por el tallo y lo que alumbran alrededor
func _savia(p: Dictionary, crece: float, seca: float, g: float) -> void:
	var grande := 1.0 if p.radio < 1.0 else 2.2
	for r: int in p.tallos.size():
		var tallo: Array[Vector3] = p.tallos[r][0]
		var hasta := clampf((crece * 1.06 - p.tallos[r][1] - 0.05) / 0.94, 0.0, 1.0)
		if hasta <= 0.0:
			continue
		_uno(_por(tallo, hasta), 0.42 * grande, ORO.lerp(VERDE, 0.35), 0.95 * (1.0 - smoothstep(0.90, 1.0, crece)), LUCIERNAGA, 0.0)
		for k in 3:
			var f := fposmod(g * 0.55 + k / 3.0 + _d(r, 81), 1.0)
			if f < hasta:
				_uno(_por(tallo, f), (0.30 - 0.12 * f) * grande, VERDE.lerp(ORO, f), 0.62 * sin(f * PI) * (1.0 - seca), LUCIERNAGA if k else JIRON, f * 5.0 + r)


static func _por(tallo: Array[Vector3], f: float) -> Vector3:
	var i := mini(int(f * (tallo.size() - 1)), tallo.size() - 2)
	return tallo[i].lerp(tallo[i + 1], f * (tallo.size() - 1) - i)


# Las hojas que echan las raíces, a medida que les llega la savia
func _hojas_de(p: Dictionary, crece: float, seca: float, g: float) -> void:
	for h: Array in p.hojas:
		var f := smoothstep(h[1], h[1] + 0.14, crece)
		if f <= 0.0:
			continue
		var suelta := smoothstep(0.15 + 0.6 * h[2], 0.45 + 0.55 * h[2], seca)
		var t: Transform3D = h[0]
		t.basis = t.basis * Basis(Vector3.RIGHT, 0.9 * (1.0 - f) + 0.10 * sin(_reloj * 2.1 + h[2] * 40.0))
		if suelta > 0.0:
			t.origin += Vector3(sin(suelta * 7.0 + h[2] * 9.0) * 0.10, -suelta * suelta * 0.55, cos(suelta * 6.0 + h[2] * 7.0) * 0.10)
			t.basis = t.basis.rotated(Vector3(h[2], 1, 0).normalized(), suelta * 3.0)
		t.basis = t.basis.scaled(Vector3.ONE * f * (1.0 - smoothstep(0.7, 1.0, suelta)))
		_hoja_en(t, seca, 0.30 * exp(-pow((g - 0.2 - h[1]) / 0.35, 2.0)), h[2])


# La corona que le cierran encima, y que lo sigue si camina: hojas y capullos en rueda. Con un golpe de luz, baja y se queda
func _corona(p: Dictionary, g: float, seca: float, lugares: Dictionary) -> void:
	var sale := smoothstep(0.80, 1.15, g)
	if sale <= 0.0:
		return
	var de_general: bool = not p.a.is_empty()
	var pie := _sobre(p.eje, 0.0)
	if de_general and lugares.has(p.a[0]):
		pie = lugares[p.a[0]]
	var alto: float = lerpf(1.34, 1.10, smoothstep(1.05, 1.40, g)) if de_general else p.alto + 0.75
	var r := (0.19 if de_general else 0.62) * lerpf(1.7, 1.0, smoothstep(0.85, 1.35, g))
	var medio := pie + Vector3.UP * alto
	var queda := 1.0 - smoothstep(0.55, 1.0, seca)
	var n := 12 if de_general else 20
	var talla := 0.17 if de_general else 0.40
	for k in n:
		var a := TAU * k / n + g * 0.35
		var fuera := Vector3(cos(a), 0, sin(a))
		var b := Basis(fuera.cross(Vector3.UP), Vector3.UP, -fuera).orthonormalized() * Basis(Vector3.RIGHT, -0.55 if k % 2 else -0.15)
		_hoja_en(Transform3D(b.scaled(Vector3.ONE * talla * sale * queda * (1.0 if k % 2 else 1.25)), medio + fuera * r), 0.0, 0.16 + 0.5 * exp(-pow((g - 1.18) / 0.30, 2.0)), _d(k, 61))
		if k % 3 == 0:
			_uno(medio + fuera * r + Vector3.UP * talla * 0.85, talla * 0.9, LUCES[(k / 3) % 4].lerp(ORO, 0.4), 0.8 * sale * queda * (0.75 + 0.25 * sin(_reloj * 3.0 + k)), LUCIERNAGA, 0.0)
	var golpe := exp(-pow((g - 1.18) / 0.16, 2.0))
	_uno(medio, (1.5 if de_general else 3.4) * (0.6 + 0.4 * golpe), ORO, 0.85 * golpe + 0.16 * sale * queda, LUCIERNAGA, 0.0)
	Estelas3D.poner(_rayo, Transform3D(Basis().scaled(Vector3(p.radio + 0.35, alto + (0.85 if de_general else 1.5), p.radio + 0.35)), pie), Color(ORO.lerp(VERDE, 0.25), (0.35 * sale + 0.9 * golpe) * queda), Color(_reloj, 0.4, 0.6, 0))
	for k in _n(16):                 # y la luz que se le derrama por los hombros
		var f := (g - 1.12 - 0.12 * _d(k, 63)) / 0.6
		if f > 0.0 and f < 1.0:
			var a := TAU * _d(k, 64)
			_uno(medio + Vector3(cos(a), 0, sin(a)) * r * (1.0 + 1.6 * sqrt(f)) + Vector3.UP * (0.25 * sin(f * PI) - 0.75 * f * f), 0.11 if de_general else 0.24, ORO, 1.0 - f, LUCIERNAGA, 0.0)


# Cómo se va: la luz blanca, las hojas en que se deshace, que suben en remolino, y la bolita que queda, que se abre en semillas
func _se_deshace(o: Vector3, donde: Transform3D, t: float, azar: float) -> void:
	_uno(o + Vector3.UP * 0.7, 3.4, Color(0.96, 1.0, 0.86), 0.35 * smoothstep(0.0, 0.10, t) * smoothstep(0.45, 0.12, t), LUCIERNAGA, 0.0)
	for k in _n(84):
		var nace := 0.14 + 0.44 * _d(k, 51)
		var f := (t - nace) / 0.56
		if f > 0.0 and f < 1.0:
			var alto := (nace - 0.14) / 0.44 * 1.3      # de abajo para arriba, como se deshace
			var a := TAU * _d(k, 52) + azar + f * 3.4
			var r := (0.35 + 0.75 * _d(k, 53) * (1.0 - alto * 0.5)) * (1.0 - 0.35 * f)
			var q := donde.origin + Vector3(cos(a) * r, alto + 1.1 * f * f + 0.2 * f, sin(a) * r)
			if k % 3:
				_uno(q, 0.075 + 0.08 * _d(k, 54), Color(0.95, 1.0, 0.75).lerp(Color(1.0, 0.80, 0.55), _d(k, 55)), smoothstep(0.0, 0.1, f) * smoothstep(1.0, 0.55, f), HOJA + k % 2, a * 2.0 + f * 6.0)
			else:
				_uno(q, 0.15, LUCES[k % 4].lerp(ORO, 0.4), sin(f * PI), LUCIERNAGA, 0.0)
	var medio := o + Vector3.UP * 1.05
	_uno(medio, 0.50, Color(0.92, 1.0, 0.72), smoothstep(0.42, 0.62, t) * smoothstep(0.84, 0.72, t), LUCIERNAGA, 0.0)
	_uno(medio, 1.6, VERDE.lerp(ORO, 0.5), 0.6 * smoothstep(0.70, 0.76, t) * smoothstep(1.02, 0.80, t), JIRON, t)
	for k in _n(26):
		var f := (t - 0.72) / 0.45
		if f > 0.0 and f < 1.0:
			var a := TAU * (k + _d(k, 56)) / 26.0
			_uno(medio + Vector3(cos(a), 0.25 + 0.6 * sin(k * 2.0) + 0.30 * f, sin(a)) * (0.25 + 0.75 * _d(k, 57)) * 1.1 * sqrt(f), 0.20 if k % 2 else 0.10, LUCES[k % 4].lerp(Color.WHITE, 0.5), 1.0 - f * f, SEMILLA if k % 2 else LUCIERNAGA, 0.6 * cos(a))


# ---------- una lámpara para cada uno, que se saca sola cuando deja de verse

func _alumbrar(id: int, donde: Vector3, color: Color, fuerza: float) -> void:
	if Nivel3D.actual == Nivel3D.BAJA:
		return
	if not _lamparas.has(id):
		var l := _lampara(3.4)
		add_child(l)
		_lamparas[id] = [l, true]
	var luz: OmniLight3D = _lamparas[id][0]
	_lamparas[id][1] = true
	luz.position = donde
	luz.light_color = color
	luz.light_energy = fuerza


static func _lampara(alcance: float) -> OmniLight3D:
	var l := OmniLight3D.new()
	l.omni_range = alcance
	l.omni_attenuation = 1.4
	l.light_specular = 0.3
	return l


func _uno(donde: Vector3, talla: float, color: Color, fuerza: float, que: int, giro: float) -> void:
	color.a = clampf(fuerza, 0.0, 1.0)
	if color.a > 0.006 and talla > 0.004:
		Estelas3D.poner(_cosas, Transform3D(Basis().scaled(Vector3.ONE * talla), donde), color, Color(giro, que, 0, 0))


func _hoja_en(t: Transform3D, seca: float, luz: float, azar: float) -> void:
	Estelas3D.poner(_hojas, t, Color(seca, luz, azar, 1), Color(0, 0, 0, 0))


func _n(cuantas: int) -> int:
	return maxi(roundi(cuantas * _muchas), 1)


func _sobre(p: Vector2, alto: float) -> Vector3:
	return Vector3(p.x, maxf(mapa.altura(p.x, p.y), Mapa3D.AGUA) + alto, p.y)


# Azar repetible de 0 a 1
static func _d(k: int, cual: int) -> float:
	return fposmod(sin(k * 127.1 + cual * 311.7) * 43758.5453, 1.0)


# ---------- las mallas

# De un casillero de alto y uno de radio abajo: el sombreador lo afina arriba
static func _cono() -> ArrayMesh:
	var n := 28
	var v := PackedVector3Array()
	var uv := PackedVector2Array()
	var idx := PackedInt32Array()
	for j in 9:
		for i in n + 1:
			var a := TAU * i / n
			v.append(Vector3(cos(a), j / 8.0, sin(a)))
			uv.append(Vector2(float(i) / n, j / 8.0))
			if i < n and j < 8:
				var k := j * (n + 1) + i
				idx.append_array([k, k + n + 1, k + 1, k + 1, k + n + 1, k + n + 2])
	return _malla(v, uv, idx)


# Una hoja de un casillero de largo, para +Y, con el lomo para +Z
static func _hoja() -> ArrayMesh:
	var v := PackedVector3Array()
	var uv := PackedVector2Array()
	var idx := PackedInt32Array()
	for j in 5:
		for i in 3:
			var u := j / 4.0
			v.append(Vector3((i - 1) * 0.5, u, 0.10 * absf(i - 1) - 0.32 * u * u + 0.10 * u))
			uv.append(Vector2(i / 2.0, 1.0 - u))
			if j < 4 and i < 2:
				var k := j * 3 + i
				idx.append_array([k, k + 3, k + 1, k + 1, k + 3, k + 4])
	return _malla(v, uv, idx)


static func _malla(v: PackedVector3Array, uv: PackedVector2Array, idx: PackedInt32Array) -> ArrayMesh:
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_TEX_UV] = uv
	a[Mesh.ARRAY_INDEX] = idx
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	return m


# El pedazo de suelo que se enciende: sigue el relieve, un poco por encima del pasto
func _suelo(medio: Vector2) -> MeshInstance3D:
	var n := 14
	var v := PackedVector3Array()
	var uv := PackedVector2Array()
	var idx := PackedInt32Array()
	for j in n + 1:
		for i in n + 1:
			var q := (Vector2(i, j) / n * 2.0 - Vector2.ONE) * LADO_SUELO
			v.append(_sobre(medio + q, 0.06))
			uv.append(q)
			if i < n and j < n:
				var k := j * (n + 1) + i
				idx.append_array([k, k + 1, k + n + 2, k, k + n + 2, k + n + 1])
	var m := ShaderMaterial.new()
	m.shader = load("res://sombreadores/unkulunkulu_suelo.gdshader")
	m.render_priority = 1
	m.set_shader_parameter("venas", load(TEXTURAS + "venas_color.webp"))
	return _pieza(_malla(v, uv, idx), m)


static func _pieza(malla: ArrayMesh, m: ShaderMaterial) -> MeshInstance3D:
	var r := MeshInstance3D.new()
	r.mesh = malla
	r.material_override = m
	r.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return r


# Las raíces que salen de la tierra: siete gruesas y siete finas que corren por el suelo, llegan a lo que haya en el medio y suben enroscadas. Cada vértice sabe
# dónde está el medio de su tallo (CUSTOM0) y cuándo le toca (UV2.x). Deja en p.hojas dónde va cada hoja: [lugar, cuándo le toca, azar]
func _raices(p: Dictionary) -> MeshInstance3D:
	var v := PackedVector3Array()
	var normales := PackedVector3Array()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()
	var ejes := PackedFloat32Array()
	var idx := PackedInt32Array()
	var lados := 7
	var con_fuerte: bool = p.radio > 1.0
	p.hojas = []
	p.tallos = []
	var cuantas := 18 if con_fuerte else 12
	for r in cuantas:
		var fina := r % 2 == 1
		var gordo := (0.022 if fina else 0.040) * (1.7 if con_fuerte else 1.0)
		var a0 := TAU * (r + 0.6 * _d(r, 71)) / cuantas
		var gira := (1.0 if r % 3 else -1.0) * (0.55 if con_fuerte else (1.25 + 0.7 * _d(r, 72))) * PI
		var sube: float = p.alto * (0.62 + 0.42 * _d(r, 73)) * (1.0 if p.sirve else 0.55)
		var lejos: float = p.radio + (0.42 + 0.18 * _d(r, 74)) * (1.6 if con_fuerte else 1.0)
		var tramos := 34
		var medios: Array[Vector3] = []
		for i in tramos + 1:
			var s := float(i) / tramos
			var piso := clampf(s / 0.28, 0.0, 1.0)         # primero por el suelo, y después para arriba
			var trepa := clampf((s - 0.22) / 0.78, 0.0, 1.0)
			var a := a0 + 0.5 * piso + gira * trepa
			var radio: float = lerpf(lejos, p.radio, smoothstep(0.0, 1.0, piso)) + 0.028 * sin(s * 23.0 + r * 2.0) * (2.0 if con_fuerte else 1.0)
			if p.sirve:
				radio *= 1.0 - (0.0 if con_fuerte else 0.18) * trepa
			else:                              # no encontró a nadie: se abre, y la punta se le dobla
				radio += 0.30 * trepa * trepa
			var plano := Vector2(cos(a), sin(a))
			if con_fuerte:                     # un fuerte es cuadrado
				plano /= lerpf(1.0, maxf(absf(plano.x), absf(plano.y)), 0.75)
			var q: Vector2 = p.eje + plano * radio
			var y := lerpf(-0.10, 0.09, smoothstep(0.0, 0.10, s)) + 0.06 * sin(piso * PI) * (1.0 - trepa) + sube * pow(trepa, 1.15) + (0.0 if p.sirve else -0.20 * smoothstep(0.75, 1.0, s))
			var suelo := _sobre(q, 0.0).y if trepa < 0.3 or not con_fuerte else _sobre(p.eje, 0.0).y
			medios.append(Vector3(q.x, suelo + y, q.y))
		p.tallos.append([medios, 0.05 * _d(r, 75)])
		var lado := Vector3.UP
		for i in tramos + 1:
			var s := float(i) / tramos
			var va := (medios[mini(i + 1, tramos)] - medios[maxi(i - 1, 0)]).normalized()
			lado = (lado - va * lado.dot(va)).normalized()
			var otro := va.cross(lado)
			var g := gordo * (1.0 - 0.88 * pow(s, 1.4)) * smoothstep(-0.03, 0.16, s) * (1.0 + 0.22 * sin(s * 41.0 + r) * (1.0 - s))
			for k in lados + 1:
				var b := TAU * k / lados
				var n := lado * cos(b) + otro * sin(b)
				v.append(medios[i] + n * g)
				normales.append(n)
				uv.append(Vector2(float(k) / lados, s))
				uv2.append(Vector2(s * 0.94 + 0.05 * _d(r, 75), _d(r, 76)))
				ejes.append_array([medios[i].x, medios[i].y, medios[i].z])
				if i < tramos and k < lados:
					var j := (v.size() - 1)
					idx.append_array([j, j + lados + 1, j + 1, j + 1, j + lados + 1, j + lados + 2])
			if i > 9 and i % (6 if fina else 5) == r % 5:
				var fuera := medios[i] - Vector3(p.eje.x, medios[i].y, p.eje.y)
				fuera = (fuera.normalized() + Vector3.UP * 0.55 + va * 0.5 * (1.0 if i % 2 else -0.4)).normalized()
				var x := fuera.cross(Vector3.UP).normalized()
				var talla := (0.10 + 0.06 * _d(r * 40 + i, 77)) * (2.1 if con_fuerte else 1.0)
				p.hojas.append([Transform3D(Basis(x, fuera, x.cross(fuera)).scaled(Vector3.ONE * talla), medios[i]), s * 0.94 + 0.04, _d(r * 40 + i, 78)])
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_NORMAL] = normales
	a[Mesh.ARRAY_TEX_UV] = uv
	a[Mesh.ARRAY_TEX_UV2] = uv2
	a[Mesh.ARRAY_CUSTOM0] = ejes
	a[Mesh.ARRAY_INDEX] = idx
	var malla := ArrayMesh.new()
	malla.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, Mesh.ARRAY_CUSTOM_RGB_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
	var m := ShaderMaterial.new()
	m.shader = load("res://sombreadores/unkulunkulu_raiz.gdshader")
	var pieza := _pieza(malla, m)
	pieza.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	return pieza
