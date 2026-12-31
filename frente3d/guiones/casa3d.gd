# Una casa de un pueblo, o su pozo, su huerta, su mástil: se arma y se cae pieza por pieza. La pone y la mueve pueblo3d.gd; sola no hace nada.
#
#   nueva                 antes de aparecer(): si es una casa que no estaba, se arma como una obra, en unos segundos; si no, se está mudando y va rápido
#   espera                ídem: cuántos segundos antes de empezar
#   aparecer(animar)      con false, como está
#   terminar(motivo)      "mudanza": se desarma, lo último que se puso primero. "vacio": quedó abandonada y se viene abajo. Al final, termino
#   mover(delta)          en cada cuadro, mientras se_mueve
#   pausa(si), apurar()   se para; o construyen encima, y se va en poco más de un segundo
#
# Quieta es la malla de siempre, con su material de siempre. Mientras se mueve lleva el de las piezas (sombreadores/edificio_piezas.gdshader), el mismo de los
# edificios. No hay nada simulado: dónde está cada pieza sale de una tabla chica, una para todo el pueblo, y de un reloj. La escribe arte/armado/casas.py.
#
# Todo lo que se ve es una función del reloj de la obra, _va. Por eso mudarse es la obra al revés: se le da marcha atrás, y si la casa estaba a medio hacer se va
# desde ahí, sin un salto. GPL-3.0-or-later. Parte de 7k-moderno.
class_name Casa3D
extends Node3D

## Ya se puede sacar.
signal termino
## Pegó algo pesado: para el sonido. En el lugar del mundo; fuerza de 0 a 1.
signal golpe(lugar: Vector3, fuerza: float, material: String)

enum { QUIETA, SE_ARMA, SE_DESARMA, SE_CAE }
const OBRA := 1                      # PZ_* del sombreador
const DERRUMBE := 3
const RECUERDA := 3.9                # segundos: lo que entra en un nudo de la historia (pz_nudo)
const ASIENTA := 1.05                # lo que tarda la última pieza en quedar quieta
const MUDANZA := 1.5                 # segundos de obra de la que se muda, sin contar lo que se asienta
const LLEGA := 1.35                  # y en cuántos se ve: la obra entera, apurada
const SE_VA := 0.95                  # en cuántos se desarma
const QUEDA := 1.7                   # lo que queda la ruina antes de que se la trague la tierra
const SE_HUNDE := 3.4                # hasta dónde se hunde: lo que espera pz_piso()
const HUNDE_EN := 2.6                # y en cuántos segundos
const YA := 1.1                      # ídem, si construyen encima
const IZA := [0.55, 1.25]            # entre cuántos segundos de obra después de que se para el palo se iza la bandera

var nueva := true
var espera := 0.0
## Cuántas veces más rápido va lo que se cae: en un pueblo que sigue vivo, la ruina estorba.
var prisa := 1.0
var se_mueve := false

var pieza := ""
var _d: Dictionary                   # lo del pueblo entero: ver preparar()
var _j: Dictionary                   # y lo de esta
var _que := QUIETA
var _quieto := false
var _va := 0.0                       # segundos de obra; negativo, todavía no empezó
var _dura := MUDANZA                 # cuántos lleva poner todas las piezas
var _paso := 1.0                     # cuánto corre ese reloj por segundo
var _t := 0.0                        # segundos desde que empezó a caer
var _hunde := 0.0
var _hunde_va := 1.0
var _reloj := 0.0
var _mallas: Array[MeshInstance3D] = []
var _adentro: MeshInstance3D         # los lados que en la casa entera no se ven
var _nubes: Nubes
var _sigue := 0                      # próximo golpe
var _pendientes: Array = []          # [cuándo, golpe]
var _tela: Node3D
var _tela_era: Transform3D
var _se_ve := true

static var _juegos := {}             # ruta -> lo que comparten todas. Queda siempre a mano: si Godot soltara el material, la próxima lo armaría de nuevo


## Lee de una vez lo que escribió arte/armado/casas.py. "cuales" es la ruta sin la terminación: "res://arte/normandos/pueblo_piezas".
static func preparar(cuales: String) -> Dictionary:
	if _juegos.has(cuales):
		return _juegos[cuales]
	var m: ShaderMaterial = (load(cuales + ".tres") as ShaderMaterial).duplicate()
	m.set_shader_parameter("pz_tabla", load(cuales + ".exr"))
	m.set_shader_parameter("pz_en_terreno", Piezas3D.relieve)
	var j: Dictionary = (load(cuales + ".json") as JSON).data
	var adentro := {}
	var s: Node = (load(cuales + ".glb") as PackedScene).instantiate()
	for n: MeshInstance3D in s.find_children("*", "MeshInstance3D", true, false):
		adentro[String(n.name)] = n.mesh
	s.free()
	_juegos[cuales] = {"material": m, "suyo": Piezas3D.el_suyo(cuales + ".tres", m), "piezas": j.piezas, "adentro": adentro}
	return _juegos[cuales]


# ---------- lo que se le pide

func aparecer(animar: bool) -> void:
	if not animar:
		return
	_dura = _j.segundos if nueva else MUDANZA
	_paso = 1.0 if nueva else (MUDANZA + ASIENTA) / LLEGA
	_va = -maxf(espera, 0.0) * _paso
	_que = SE_ARMA
	_vestir()
	_subir()


## Le corrieron todo lo de adentro (Pueblo3D._correr): la bandera tiene que saber dónde va a quedar.
func correr(cuanto: Vector3) -> void:
	_tela_era.origin += cuanto
	if se_mueve:
		_subir()


## La misma, en otro lugar: la que estaba ya se está yendo aparte.
func replantar(en: float) -> void:
	if _que != QUIETA:
		_desvestir()
	nueva = false
	espera = en
	aparecer(true)


func terminar(motivo: String) -> void:
	if _que == QUIETA:
		_dura = MUDANZA
		_va = MUDANZA + ASIENTA
		_vestir()
	elif _que == SE_DESARMA or _que == SE_CAE:
		return
	if motivo != "vacio" or _va < 0.35 * _dura:      # lo que recién se empezaba no tiene qué derrumbar
		_que = SE_DESARMA
		_paso = maxf(_va, 0.3) / SE_VA
	else:
		_que = SE_CAE
		_t = -espera
		_sigue = 0
		_pendientes.clear()
		if _nubes == null:
			_levantar_polvo()
		if _adentro == null:
			_poner_adentro()
	_subir()


func pausa(si: bool) -> void:
	_quieto = si


func apurar() -> void:
	if _que == SE_CAE:
		_hunde_va = maxf(_hunde_va, (SE_HUNDE - _hunde) / YA)
		_hunde = maxf(_hunde, 0.01)


## En la niebla no se ve polvo: subía y se asomaba a donde sí se ve.
func a_la_vista(si: bool) -> void:
	_se_ve = si
	if _nubes:
		_nubes.visible = si and Nubes.ver


## A medio hacer, o cayéndose, y ahí se queda: ver Pueblo3D.ensayar().
func ensayar(cae: bool) -> void:
	_va = 0.5 * _dura
	if cae:
		terminar("vacio")
		_t = 0.8
	_nubes.golpear(Vector3.ZERO, 0.8, "piedra")
	_quieto = true
	_subir()


## Si ya se sostiene sola: el humo de la chimenea espera a que esté.
func esta_en_pie() -> bool:
	return _que == QUIETA


# ---------- el reloj

func mover(delta: float) -> void:
	if _quieto or _que == QUIETA:
		return
	match _que:
		SE_ARMA:
			var dt := delta * Edificio3D.ritmo
			_reloj += dt
			_va += dt * _paso
			_golpes_de_obra()
			if _va >= _dura + ASIENTA and _pendientes.is_empty():
				_desvestir()
				return
		SE_DESARMA:
			var dt := delta * maxf(Edificio3D.ritmo, 1.0)
			_reloj += dt
			if espera > 0.0:
				espera -= dt
			else:
				_va -= dt * _paso
			if _va <= 0.0:
				_ya_esta()
				return
		SE_CAE:
			var dt := delta * prisa
			_reloj += dt
			_t += dt
			_golpes_al_caer()
			if _hunde > 0.0 or _t > float(_j.dura) + QUEDA:
				_hunde += dt * maxf(SE_HUNDE / HUNDE_EN, _hunde_va)
			if _hunde >= SE_HUNDE:
				_ya_esta()
				return
	if _nubes:
		_nubes.reloj = _reloj
		if _hunde > 0.0:
			_nubes.queda = 1.0 - smoothstep(0.50, 0.95, _hunde / SE_HUNDE)
	_subir()


func _ya_esta() -> void:
	se_mueve = false
	visible = false                  # el que la saca puede tardar un cuadro
	termino.emit()


# ---------- vestirse y desvestirse

func _cerca() -> MeshInstance3D:
	return get_node("cerca")


func _vestir() -> void:
	se_mueve = true
	if _mallas:
		return
	var caja: AABB = _cerca().mesh.get_aabb().grow(0.75)      # el mismo centro para todas: cambian a la misma distancia
	for n: String in ["cerca", "lejos"]:
		if has_node(n):
			_poner_malla(get_node(n), caja, 0)
	if nueva and _que != QUIETA:
		_poner_adentro()
		_levantar_polvo()
	_tela = get_node_or_null("tela")
	if _tela:
		_tela_era = _tela.transform


func _poner_malla(g: MeshInstance3D, caja: AABB, cual: int) -> void:
	Piezas3D.cubrir(g, _d.material, _d.suyo)
	g.custom_aabb = caja
	g.lod_bias = 100.0               # lo que simplifica Godot junta vértices de piezas distintas
	g.set_instance_shader_parameter("pz_malla", cual)      # PZ_EDIFICIO o PZ_ADENTRO
	for k in 4:                      # lo de más atrás que RECUERDA: nunca se llega a mirar
		g.set_instance_shader_parameter(&"pz_h%d" % k, Vector4i(4095, 4095, 4095, 4095))
	_mallas.append(g)


func _poner_adentro() -> void:
	var malla: Mesh = _d.adentro.get(pieza)
	if malla == null:
		return
	var de := _cerca()
	_adentro = MeshInstance3D.new()
	_adentro.name = "adentro"
	_adentro.mesh = malla
	_adentro.transform = de.transform
	_adentro.visibility_parent = de.visibility_parent
	_adentro.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF      # ya queda en la sombra de su cara de afuera
	add_child(_adentro)
	_adentro.set_instance_shader_parameter("reino", de.get_instance_shader_parameter("reino"))
	_poner_malla(_adentro, de.custom_aabb, 1)


func _levantar_polvo() -> void:
	_nubes = Nubes.new()
	_nubes.visible = _se_ve and Nubes.ver
	add_child(_nubes)


func _desvestir() -> void:
	_que = QUIETA
	se_mueve = false
	for g in _mallas:
		if g != _adentro:
			Piezas3D.descubrir(g)
			g.custom_aabb = AABB()
			g.lod_bias = 1.0
	_mallas.clear()
	if _adentro:                     # si no, Godot lo deja anotado en el modelo de lejos después de borrarlo, y es un error cuando a ése le cambia el dibujo
		_adentro.visibility_parent = NodePath()
	for n: Node in [_adentro, _nubes]:
		if n:
			remove_child(n)
			n.queue_free()
	_adentro = null
	_nubes = null
	if _tela:
		_tela.transform = _tela_era
		_tela.visible = true
	_tela = null


# ---------- lo que ve la placa

# Un nudo de la historia de la obra: por dónde iba, en 19 bits, y hace cuánto, en 12. Lo desarma pz_nudo()
static func _nudo(valor: float, hace: float) -> int:
	return roundi(clampf(valor, 0.0, 1.0) * 524287.0) << 12 | clampi(roundi(hace * 1000.0), 0, 4095)


func _subir() -> void:
	var cae := _que == SE_CAE
	var hace := maxf(_t, 0.0) if cae else 0.0      # la obra se frenó cuando empezó a caer
	var va := maxf(_va, 0.0)
	var v := clampf(va / _dura, 0.0, 1.0)
	var ultimo := minf(hace + va, RECUERDA)
	var cola := clampf((va - maxf(ultimo - hace, 0.0)) / _dura, 0.0, 1.0)
	var quieta := hace + maxf(va - _dura, 0.0)     # hace cuánto que el avance no se mueve
	if ultimo <= quieta:
		cola = v
	var medio := _nudo(v, quieta) if quieta < ultimo else _nudo(cola, ultimo)
	var h := Vector4i(_nudo(v, 0.0), medio, _nudo(cola, ultimo), _nudo(cola, ultimo))
	var ahora := Vector4(DERRUMBE, hace, 1.0 - 0.5 * smoothstep(-0.2, 0.7, _t), 0.0) if cae else Vector4(OBRA, 0.0, 1.0, 0.0)
	var era := Vector4(fposmod(_reloj, 600.0), OBRA if va < _dura + ASIENTA else QUIETA, cola, v)
	for g in _mallas:
		g.set_instance_shader_parameter(&"pz_ahora", ahora)
		g.set_instance_shader_parameter(&"pz_h0", h)
		g.set_instance_shader_parameter(&"pz_era", era)
		if cae:
			g.set_instance_shader_parameter(&"pz_mas", Vector4(1.0, _hunde, v, smoothstep(0.0, 0.12, hace) * (1.0 - smoothstep(0.35, 0.9, hace))))
	if _tela:
		_mover_tela()


# La bandera va agarrada del palo: en la obra se iza cuando el palo ya está parado, al desarmar se arría antes, y si el palo se tumba va con él
func _mover_tela() -> void:
	var a: Dictionary = _j.asta
	var izada := smoothstep(IZA[0], IZA[1], _va - float(a.turno) * _dura)
	var va := _tela_era
	va.basis = va.basis * Basis.from_scale(Vector3(maxf(izada, 0.01), lerpf(0.4, 1.0, izada), 1.0))
	va.origin.y -= 0.5 * (1.0 - izada)
	if _que == SE_CAE:
		var pie := Vector3(a.centro[0], a.centro[1], a.centro[2]) + _cerca().position
		var p := clampf((_t - float(a.espera)) / float(a.seg), 0.0, 1.0)      # pz_caer(), del sombreador
		var r := clampf((_t - float(a.espera) - float(a.seg)) / 0.28, 0.0, 1.0)
		var giro := Vector3(a.giro[0], a.giro[1], a.giro[2])
		var q := Quaternion(giro.normalized(), giro.length() * (pow(p, 2.6) - 0.06 * sin(r * PI) * (1.0 - r)))
		va = Transform3D(Basis(q) * va.basis, q * (va.origin - pie) + pie + Vector3(a.corre[0] * p, a.corre[1] * p * p, a.corre[2] * p))
		va.origin.y -= 0.35 * smoothstep(0.0, 1.0, _hunde / SE_HUNDE)
	_tela.transform = va
	_tela.visible = izada > 0.0 and _hunde < SE_HUNDE * 0.95
	for g: GeometryInstance3D in _tela.find_children("*", "GeometryInstance3D", true, false):      # y en pausa se para: al caerse pasa de a poco al reloj de acá
		g.set_instance_shader_parameter("reloj_propio", Vector2(_reloj, clampf(_t / 0.4, 0.001, 1.0) if _que == SE_CAE else 0.0))


# ---------- golpes: polvo, astillas y la señal para el sonido

func _golpes_de_obra() -> void:
	if not nueva:                    # la que se muda, sin polvo ni ruido
		return
	var g: Array = _j.obra
	while _sigue < g.size() and float(g[_sigue][0]) * _dura <= _va:
		_pendientes.append([_va + float(g[_sigue][6]), g[_sigue]])
		_sigue += 1
	for p: Array in _pendientes.duplicate():
		if _va >= p[0]:
			_pendientes.erase(p)
			var q: Array = p[1]
			var donde := Vector3(q[1], q[2], q[3]) + _cerca().position
			_nubes.asentar(donde, q[4], q[5])
			golpe.emit(to_global(donde), float(q[4]) * 0.6, q[5])


func _golpes_al_caer() -> void:
	var g: Array = _j.cae
	while _sigue < g.size() and float(g[_sigue][0]) <= _t:
		var q: Array = g[_sigue]
		_sigue += 1
		var donde := Vector3(q[1], q[2], q[3]) + _cerca().position
		_nubes.golpear(donde, q[4], q[5])
		golpe.emit(to_global(donde), q[4], q[5])
