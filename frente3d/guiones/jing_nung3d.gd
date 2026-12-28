# Lo que acompaña a Jing Nung y no es su cuerpo: las nubes entre las que nada, el aliento, el polvo de oro, la perla de fuego que escupe, cómo revienta, y el agua
# en la que se va. Es sólo aspecto: sale de la foto de la simulación. dioses_sabios3d.gd, que es su dueño, llama a empezar(), fuego() y subir(); entidades3d.gd, a ser().
#
# Las nubes y el humo son cuadros simulados (arte/unidades/jing_nung_efectos.py) que saben qué luz les llega de cada lado: los alumbra el sol, y también su fuego.
# Tres clases de cosas y una orden de dibujo por cada una; ninguna si no hay dragón. Cuántas van lo dice Nivel3D («particulas»).
# Lo que se ve en cada momento sale de cuánto hace que empezó, y no de lo que pasó cuadro a cuadro: en pausa queda quieto, y a cualquier velocidad es igual. 7k-moderno. GPL-3.0-or-later.
class_name JingNung3D
extends Node3D

const NOMBRE := &"jing_nung"
const FUEGO := 52                    # PROYECTIL_SPRITE: GC_ARROW
const BOCA := Vector3(0, -0.16, 0.68)      # en la pose de modelado, respecto del hueso «cabeza»
const NARIZ := Vector3(0.085, 0.05, 0.74)
const LARGO := 2.6                   # la cola de la perla, en casilleros
const ANCHO := 0.92
const DURA := 1.1                    # segundos que dura un estallido
const ORO := Color(1.0, 0.76, 0.34)
const BRASA := Color(1.0, 0.56, 0.17)
const AGUA := Color(0.55, 0.98, 0.86)
const NUBE := Color(1.0, 0.985, 0.95)
const VAN_CON := [2, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23]      # los nudos del lomo que llevan un jirón

var mapa: Mapa3D

var _nubes := Estelas3D.nodo("res://sombreadores/jing_nung_nube.gdshader",
		{"lados": "res://arte/unidades/jing_nung_efectos_lados_propio.webp", "calor": "res://arte/unidades/jing_nung_efectos_calor_propio.webp"}, QuadMesh.new())
var _perlas := Estelas3D.nodo("res://sombreadores/jing_nung_perla.gdshader", {}, Tiros3D._cartel(Vector3(0, 0.5, 0)))
var _brasas := Estelas3D.nodo("res://sombreadores/jing_nung_brasa.gdshader", {}, QuadMesh.new())
var _luces: Array[OmniLight3D] = []
var _nudos := PackedVector3Array()   # dónde está cada hueso del lomo, e00 a e25, en la pose de modelado
var _piden: Array[Array] = []        # las luces de este cuadro: [cuánta, dónde, color, hasta dónde]
var _copos: Array[Array] = []        # las nubes de este cuadro, para ponerlas de atrás para adelante
var _bocas := {}                     # id del dragón -> dónde tiene la boca
var _lomos := {}                     # id del dragón -> dónde va cada jirón, que no salta cuando cambia de movimiento
var _salen := {}                     # id del proyectil -> de dónde salió
var _revientan := {}                 # id del proyectil -> {donde, hace, azar}
var _se_van := {}                    # id del que se está yendo -> [tropa, donde, t, azar, si está en la foto]: la neblina termina aunque el juego ya lo haya sacado
var _reloj := 0.0
var _delta := 0.0
var _parte := 1.0


func _ready() -> void:
	for n: MultiMeshInstance3D in [_nubes, _perlas, _brasas]:
		add_child(n)
	_perlas.material_override.render_priority = 2
	_brasas.material_override.render_priority = 3
	for k in 3:
		var l := OmniLight3D.new()
		l.shadow_enabled = false
		l.visible = false
		l.omni_attenuation = 1.35
		add_child(l)
		_luces.append(l)


## delta = 0 en pausa.
func empezar(delta: float) -> void:
	_reloj += delta
	_delta = delta
	_parte = float(Nivel3D.de("particulas"))
	_piden.clear()
	_copos.clear()
	_bocas.clear()
	for id: int in _se_van:
		_se_van[id][4] = false
	for n: MultiMeshInstance3D in [_nubes, _perlas, _brasas]:
		n.set_meta("cuantos", 0)


func _cuantas(n: int) -> int:
	return maxi(roundi(n * _parte), 1)


static func _al(k: int, que := 0.618034, mas := 0.0) -> float:      # repartidos parejo, de 0 a 1
	return fposmod(k * que + mas, 1.0)


static func _dado(k: int, cual: float) -> float:      # y a la bartola
	return fposmod(sin(k * 12.9898 + cual * 78.233) * 43758.5453, 1.0)


func _nube(p: Vector3, ancho: float, alto: float, cuadro: float, tapa: float, c := NUBE, giro := 0.0, arde := 0.0, luz := 0.0) -> void:
	if tapa > 0.01:
		_copos.append([p, Basis().scaled(Vector3(ancho, alto, 1.0)), Color(c.r, c.g, c.b, giro), Color(cuadro, tapa, arde, luz)])


func _brasa(p: Vector3, va: Vector3, talla: float, c: Color, fuerza: float, azar: float, clase := 0, largo := 1.0) -> void:
	if fuerza > 0.01:
		var t := Tiros3D._acostado(p, va if va.length_squared() > 1e-6 else Vector3.UP, talla * largo, talla)
		Estelas3D.poner(_brasas, t, c, Color(fuerza, azar, clase, 0))


func _resplandor(p: Vector3, talla: float, c: Color, fuerza: float, azar := 0.0) -> void:
	_brasa(p, Vector3.UP, talla, c, fuerza, azar, 1)


# Dónde está ahora un nudo del lomo, en los ejes del modelo
func _nudo(tropa: Tropa, k: int, clip: String, t: float) -> Vector3:
	return tropa.punto(_nudos[k], "e%02d" % k, clip, t)


## El dragón, en este cuadro. donde: cómo se lo dibujó. clip y t: qué hace. anda: si avanza.
func ser(id: int, tropa: Tropa, donde: Transform3D, clip: String, t: float, anda: bool, azar: float) -> void:
	if _nudos.is_empty():
		_nudos = load(Unidades.CARPETA + NOMBRE + ".tres").get_meta("lomo")
	var cabeza := tropa.reposo("cabeza")
	var boca := donde * tropa.punto(cabeza + BOCA, "cabeza", clip, t)
	var para := (donde.basis * (tropa.punto(cabeza + BOCA + Vector3(0, 0, 1), "cabeza", clip, t) - tropa.punto(cabeza + BOCA, "cabeza", clip, t))).normalized()
	_bocas[id] = boca
	var queda := smoothstep(1.35, 0.30, t) if clip == "morir" else 1.0
	_entre_nubes(id, tropa, donde, clip, t, azar, queda, anda)
	if clip == "morir":
		_se_van[id] = [tropa, donde, t, azar, true]
		_irse(tropa, donde, clip, t, azar)
		return
	for k in _cuantas(12):                       # el polvo de oro que se le desprende y sube
		var f := fposmod(_reloj * (0.17 + 0.06 * _al(k, 0.37)) + _al(k, 0.618, azar), 1.0)
		var a := k * 2.4 + azar * 9.0 + _reloj * 0.25
		var z := lerpf(1.5, -2.8, _al(k, 0.755, azar)) - (1.6 * f if anda else 0.0)
		var p := donde * Vector3(sin(a) * (0.35 + 0.35 * f), -0.35 + 1.25 * f, z)
		_brasa(p, Vector3.UP, 0.085 + 0.05 * _al(k, 0.27), ORO, sin(f * PI) * (0.65 + 0.35 * sin(_reloj * 5.0 + k * 2.0)), _al(k))
	if clip.begins_with("atacar"):
		_por_escupir(boca, para, clip, t, azar)
	else:
		_aliento(tropa, cabeza, donde, clip, t, azar, anda)


# Los jirones le van pegados al cuerpo, por abajo y a los lados, como en el dibujo de 1997, y se quedan atrás; debajo, unas pocas nubes redondas
func _entre_nubes(id: int, tropa: Tropa, donde: Transform3D, clip: String, t: float, azar: float, queda: float, anda: bool) -> void:
	var ojo := get_viewport().get_camera_3d()
	var der := ojo.global_basis.x if ojo else Vector3.RIGHT
	var arr := ojo.global_basis.y if ojo else Vector3.UP
	var atras := -ojo.global_basis.z if ojo else Vector3.ZERO      # la mayoría va detrás de él, vistas desde la cámara: no lo tapan
	var nuevos: Array[Vector3] = []
	for h: int in VAN_CON:
		nuevos.append(_nudo(tropa, h, clip, t))
	var son: Array = _lomos.get(id, nuevos)
	var q := 1.0 - exp(-_delta * 7.0)
	for k in nuevos.size():
		son[k] = (son[k] as Vector3).lerp(nuevos[k], q)
	_lomos[id] = son
	var n := _cuantas(15)
	for k in n:
		var j := k % son.size()
		var f := fposmod(_reloj * (0.34 if anda else 0.10) + _al(k, 0.618, azar), 1.0)
		var p: Vector3 = son[j]
		var va: Vector3 = (son[maxi(j - 1, 0)] - son[mini(j + 1, son.size() - 1)]).normalized()
		var lado := 1.0 if k % 2 else -1.0
		var alla := donde * (p + Vector3(lado * (0.16 + 0.22 * _al(k, 0.37)), -0.16 - 0.16 * _al(k, 0.53), 0.0) - va * lerpf(-0.45, 0.85 if anda else 0.45, f)) + atras * 0.42
		var d := donde.basis * va
		var giro := atan2(d.dot(arr), absf(d.dot(der)) + 0.6) * signf(d.dot(der)) / TAU * 0.8      # sigue al cuerpo, sin pararse del todo
		var mide := (1.25 + 0.55 * _al(k, 0.27)) * (0.75 + 0.45 * f)
		_nube(alla, mide, mide * 0.95, 8 + (k * 3) % 8, 0.62 * queda * sin(f * PI), NUBE, giro, 0.0, 0.03)
	for k in _cuantas(7):
		var j := (k * 3 + 1) % son.size()
		var f := fposmod(_reloj * (0.22 if anda else 0.055) + _al(k, 0.618, azar + 0.3), 1.0)
		var p: Vector3 = son[j]
		var alla := donde * (p + Vector3((0.30 if k % 2 else -0.30) + 0.12 * sin(_reloj * 0.4 + k), -0.36, 0.25 - (1.5 if anda else 0.6) * f)) + atras * 0.42
		var mide := (0.58 + 0.34 * _al(k, 0.53)) * (0.8 + 0.4 * f)
		_nube(alla, mide * 1.15, mide, k % 8, 0.80 * queda * sin(f * PI), NUBE, 0.02 * sin(_reloj * 0.5 + k), 0.0, 0.03)


# Respira por la nariz, una vez por vuelta de «quieto»: dos hilos de humo con alguna brasa
func _aliento(tropa: Tropa, cabeza: Vector3, donde: Transform3D, clip: String, t: float, azar: float, anda: bool) -> void:
	for lado: float in [1.0, -1.0]:
		var nariz := donde * tropa.punto(cabeza + NARIZ * Vector3(lado, 1, 1), "cabeza", clip, t)
		var sale := (donde.basis * Vector3(lado * 0.55, -0.35, -0.1 if anda else 0.55)).normalized()
		for k in _cuantas(4):
			var f := fposmod(_reloj / 4.0 + azar - k * 0.045, 1.0) * 2.2
			if f < 1.0:
				_nube(nariz + sale * 0.55 * (1.0 - pow(1.0 - f, 2.0)) + Vector3.UP * 0.35 * f * f, 0.26 + 0.55 * f, 0.26 + 0.55 * f, 38 + 18.0 * f, 0.62 * sin(f * PI) * (1.0 - f * 0.5), Color(0.93, 0.89, 0.84),
						_al(k, 0.37, azar + lado * 0.2), 0.9 * (1.0 - f), 0.05)
		for k in _cuantas(2):
			var f := fposmod(_reloj / 4.0 + azar - k * 0.06, 1.0) * 2.6
			if f < 1.0:
				_brasa(nariz + sale * 0.5 * f + Vector3(0.05 * sin(f * 9.0 + k), 0.45 * f * f, 0.05 * cos(f * 7.0 + k)), sale, 0.055, BRASA, 1.2 * (1.0 - f), _al(k))


# Antes de escupir se le junta el fuego en la boca, y al salir da un fogonazo. Los tiempos son los de sus golpes: el primero tira a los 0,33 s y los otros dos a los 0,08
func _por_escupir(boca: Vector3, para: Vector3, clip: String, t: float, azar: float) -> void:
	var tira := 0.33 if clip == "atacar_1" else 0.083
	var junta := smoothstep(0.02, tira, t) * smoothstep(tira + 0.07, tira, t)
	if junta > 0.0:
		_resplandor(boca, 1.15 * junta, BRASA, 0.6 * junta, azar)
		_resplandor(boca, 0.42 * junta, Color(1.0, 0.90, 0.62), 0.9 * junta, azar + 0.4)
		if clip == "atacar_1":
			for k in _cuantas(12):                 # chispas que la boca se traga
				var f := clampf((t - 0.02 - 0.12 * _al(k)) / 0.19, 0.0, 1.0)
				if f > 0.0 and f < 1.0:
					var de := (para * 0.6 + Vector3(sin(k * 2.4), cos(k * 2.4), sin(k * 1.7)) * 0.75).normalized()
					_brasa(boca + de * 0.95 * (1.0 - f * f), de, 0.075, ORO, 1.5 * f, _al(k, 0.37), 0, 2.6)
		_piden.append([2.6 * junta, boca + para * 0.2, BRASA, 4.0])
	var h := (t - tira) / 0.34
	if h > 0.0 and h < 1.0:
		_nube(boca + para * (0.20 + 0.55 * sqrt(h)), 0.65 + 0.75 * h, 0.65 + 0.75 * h, 16 + 7.0 * h, 0.75 * (1.0 - h * h), Color(0.46, 0.39, 0.35), _al(int(azar * 97.0), 0.37, 0.5), 1.2 * (1.0 - h))
		_resplandor(boca + para * 0.25, 1.7, BRASA, 0.6 * (1.0 - h) * (1.0 - h), azar)
		_piden.append([4.5 * (1.0 - h), boca + para * 0.35, BRASA, 5.0])


# Se enrosca, y se deshace en agua y neblina: gotas que caen por donde estaba y salpican, como en 1997
func _irse(tropa: Tropa, donde: Transform3D, clip: String, t: float, azar: float) -> void:
	var f := t / 1.8                             # pasa de 1: el dragón ya no está, y la neblina todavía se deshace
	var luz := sin(clampf(f / 1.15, 0.0, 1.0) * PI)
	var medio := donde * _nudo(tropa, 10, clip, t)
	var piso := _sobre(Vector2(medio.x, medio.z), 0.03).y
	for k in _cuantas(56):
		var nace := 0.35 + 1.05 * _al(k, 0.618, azar)
		var h := t - nace
		if h < 0.0 or h > 0.85:
			continue
		var de := donde * _nudo(tropa, int(_al(k, 0.755) * 25.0), clip, nace)
		var va := Vector3(sin(k * 2.4), 0.5 + 0.8 * _al(k, 0.37), cos(k * 2.4)) * 0.75
		var p := de + va * h + Vector3.DOWN * 4.2 * h * h
		var rumbo := va + Vector3.DOWN * 8.4 * h
		if p.y > piso:
			_brasa(p, -rumbo, 0.075 + 0.05 * _al(k, 0.27), AGUA, 1.15 * smoothstep(0.0, 0.08, h), _al(k), 2, 1.6 + minf(rumbo.length() * 0.22, 1.6))
	for k in _cuantas(16):                       # la neblina que sube girando
		var h := (f - 0.16 - 0.40 * _al(k, 0.618)) / 0.52
		if h > 0.0 and h < 1.0:
			var a := k * 2.4 + h * 3.2
			var r := 0.30 + 0.75 * h
			_nube(medio + Vector3(sin(a) * r, -0.9 + 1.9 * _al(k, 0.37) + 0.55 * h, cos(a) * r), 0.9 + 0.8 * h, 0.8 + 0.7 * h, 8 + k % 8 if k % 3 else k % 8, 0.46 * sin(h * PI),
					Color(0.86, 1.0, 0.96), 0.08 * sin(a), 0.0, 0.42 * (1.0 - h))
	for k in _cuantas(22):                       # y lo que era de oro, para arriba
		var h := (f - 0.30 - 0.42 * _al(k, 0.618)) / 0.38
		if h > 0.0 and h < 1.0:
			var a := k * 2.4 + h * 2.0
			_brasa(medio + Vector3(sin(a) * (0.55 - 0.2 * h), -0.8 + 1.8 * _al(k, 0.37) + 1.3 * h, cos(a) * (0.55 - 0.2 * h)), Vector3.UP, 0.13, ORO, 1.4 * sin(h * PI), _al(k), 0, 1.5)
	_resplandor(medio, 3.0, AGUA, 0.55 * luz, azar)
	_piden.append([2.4 * luz, medio, AGUA, 5.0])


# ---------- el fuego

## Una de sus perlas, si ese proyectil lo es: sale de la boca y va a donde pega.
func fuego(b: PackedInt32Array, i: int, alfa: float) -> bool:
	if b[i + Simulacion.PROYECTIL_SPRITE] != FUEGO:
		return false
	var id := b[i + Simulacion.PROYECTIL_ID]
	var azar := fmod(id * 0.61803, 1.0)
	var origen := Vector2(Entidades3D.mundo(b[i + Simulacion.PROYECTIL_ORIGEN_X]), Entidades3D.mundo(b[i + Simulacion.PROYECTIL_ORIGEN_Y]))
	var blanco := Vector2(Entidades3D.mundo(b[i + Simulacion.PROYECTIL_BLANCO_X]), Entidades3D.mundo(b[i + Simulacion.PROYECTIL_BLANCO_Y]))
	var hasta := _sobre(blanco, 0.38)
	if b[i + Simulacion.PROYECTIL_ACCION] == Tiros3D.MUERE:
		# el reloj del estallido arranca con el de la foto, y después sigue solo: dura más que el proyectil
		if not _revientan.has(id):
			_revientan[id] = {"donde": hasta, "hace": (b[i + Simulacion.PROYECTIL_CUADRO] - 1 + alfa) * Entidades3D.CUADRO, "azar": azar}
		return true
	if not _salen.has(id):                   # de la boca más cercana, y queda fija aunque él se mueva
		var va := (blanco - origen).normalized()
		var de := _sobre(origen, Entidades3D.VUELO + 0.5) + Vector3(va.x, 0, va.y) * minf(1.9, origen.distance_to(blanco) * 0.5)
		for k: int in _bocas:
			if Vector2(_bocas[k].x, _bocas[k].z).distance_to(origen) < 3.5:
				de = _bocas[k]
		_salen[id] = de
	var desde: Vector3 = _salen[id]
	var hecho := clampf((b[i + Simulacion.PROYECTIL_PASO] - 1 + alfa) / maxf(b[i + Simulacion.PROYECTIL_PASOS], 1.0), 0.0, 1.0)
	var lejos := desde.distance_to(hasta)
	var rumbo := (hasta - desde) / maxf(lejos, 0.01)
	var p := desde.lerp(hasta, hecho)
	var hizo := lejos * hecho
	var talla := 0.72 + 0.28 * smoothstep(0.0, 0.25, hecho)
	var adelante := 0.31 * ANCHO * talla       # lo que el cartel sobresale de la perla
	Estelas3D.poner(_perlas, Tiros3D._acostado(p + rumbo * adelante - rumbo * LARGO * talla, rumbo, LARGO * talla, ANCHO * talla), Color(1, 1, 1, clampf(hizo / (LARGO * talla) + 0.12, 0.0, 1.0)),
			Color(LARGO / ANCHO, azar, 1.0, 0))
	var x := rumbo.cross(Vector3.UP).normalized()
	var y := x.cross(rumbo)
	for k in _cuantas(30):                       # dos hilos de oro que se le trenzan alrededor
		var atras := 0.05 + k * 0.075 / _parte
		if atras > hizo:
			break
		var a := atras * 5.2 - _reloj * 15.0 + PI * (k % 2)
		var r := 0.24 + 0.13 * atras
		var tangente := (x * cos(a) - y * sin(a)) * r * 5.2 + rumbo
		_brasa(p - rumbo * atras + (x * sin(a) + y * cos(a)) * r, tangente, 0.105 * (1.0 - 0.22 * atras), ORO, 1.0 * (1.0 - atras / 2.6), _al(k), 0, 1.9)
	for k in _cuantas(7):                        # y el humo claro que deja, prendido por adentro
		var f := (k + 1.0) / (_cuantas(7) + 1.0)
		var atras := 0.55 + 2.6 * f
		if atras < hizo:
			_nube(p - rumbo * atras + Vector3.UP * 0.28 * f + x * 0.10 * sin(k * 2.4 + azar * 9.0), 0.55 + 0.75 * f, 0.55 + 0.75 * f, 17 + 6.0 * f, 0.40 * (1.0 - f), Color(0.48, 0.40, 0.36), _al(k, 0.37, azar), 0.85 * (1.0 - f) * (1.0 - f))
	_resplandor(p, 2.1 * talla * (1.0 + 0.07 * sin(_reloj * 37.0 + azar * 9.0)), BRASA, 0.20, azar)
	_piden.append([4.0, p, BRASA, 5.5])
	return true


func _estallido(o: Dictionary) -> void:
	var h: float = o.hace / DURA
	var p: Vector3 = o.donde
	var az: float = o.azar
	var abre := 1.0 - exp(-6.0 * h)
	# el fogonazo; la bola, que se abre y se hace humo; y un anillo de nubes que corre por el suelo
	var golpe := exp(-9.0 * h)
	_resplandor(p + Vector3.UP * 0.25, 4.2, BRASA, 0.40 * golpe, az)
	_resplandor(p + Vector3.UP * 0.25, 1.7, Color(1.0, 0.86, 0.52), 0.6 * exp(-22.0 * h), az + 0.5)
	var cuadro := 24.0 + 39.0 * pow(h, 0.85)
	var espejo := 1.0 if az > 0.5 else -1.0
	var ojo := get_viewport().get_camera_3d()
	var aca := ojo.global_basis.z * 0.85 if ojo else Vector3.ZERO      # adelante de lo que golpea, o quedaría metido adentro
	var humo := Color(0.42, 0.355, 0.305)
	_nube(p + aca + Vector3.UP * (0.50 + 0.55 * h), espejo * 2.9, 2.9, cuadro, 1.9 * smoothstep(1.0, 0.35, h), humo, 0.10 * (az - 0.5), 1.9 - 0.5 * h)
	_nube(p + aca * 0.7 + Vector3(0.30 * sin(az * 40.0), 0.10 + 0.20 * h, 0.30 * cos(az * 40.0)), -espejo * 2.0, 2.0, minf(cuadro + 3.0, 63.0), 1.5 * smoothstep(0.75, 0.2, h), humo, 0.3 * az, 2.0 - 0.5 * h)
	var n := _cuantas(9)
	for k in n:
		var a := TAU * (k + az) / n
		var d := Vector3(sin(a), 0, cos(a))
		_nube(p + d * (0.25 + 1.0 * abre) + Vector3.UP * (-0.22 + 0.16 * h), 0.75 + 0.55 * h, 0.55 + 0.35 * h, 8 + (k * 3) % 8, 0.42 * smoothstep(0.0, 0.05, h) * smoothstep(0.65, 0.15, h), Color(0.94, 0.86, 0.74), 0.0, 0.0, 0.25 * golpe)
	for k in _cuantas(34):                       # las pavesas, que saltan, caen y se apagan
		var dura := 0.55 + 0.75 * _al(k, 0.37, az)
		var t: float = o.hace
		if t >= dura:
			continue
		var a := TAU * _dado(k, az)
		var v := Vector3(sin(a), 0, cos(a)) * (0.4 + 2.6 * _dado(k, az + 1.0)) + Vector3.UP * (0.9 + 3.1 * _dado(k, az + 2.0))
		var fr := (1.0 - exp(-1.7 * t)) / 1.7      # el aire las frena
		var q := p + v * fr + Vector3.DOWN * 2.3 * t * t
		var va := v * exp(-1.7 * t) + Vector3.DOWN * 4.6 * t
		q.y = maxf(q.y, _sobre(Vector2(q.x, q.z), 0.03).y)
		_brasa(q, va, 0.060 + 0.045 * _al(k, 0.27), ORO.lerp(BRASA, _al(k, 0.53)), 1.9 * (1.0 - t / dura) * (0.7 + 0.3 * sin(t * 40.0 + k)), _al(k), 0, 1.0 + minf(va.length() * 0.75, 2.6))
	_piden.append([9.0 * exp(-4.0 * h), p + Vector3.UP * 0.7, BRASA, 6.0])


# ---------- al final de cada cuadro

func _sobre(p: Vector2, alto: float) -> Vector3:
	return Vector3(p.x, maxf(mapa.altura(p.x, p.y), Mapa3D.AGUA) + alto if mapa else alto, p.y)


## Después de poner todo. delta = 0 en pausa.
func subir(delta: float) -> void:
	for id: int in _se_van.keys():
		var v: Array = _se_van[id]
		if v[4]:
			continue
		v[2] += delta
		if v[2] > 2.6 or not is_instance_valid(v[0]):
			_se_van.erase(id)
		else:
			_irse(v[0], v[1], "morir", v[2], v[3])
	for id: int in _revientan.keys():
		var o: Dictionary = _revientan[id]
		if o.hace < DURA:
			_estallido(o)
		elif o.hace > DURA + 4.0:                # se lo recuerda un rato: a velocidad baja, su proyectil puede seguir ahí
			_revientan.erase(id)
			_salen.erase(id)
			continue
		o.hace += delta
	if _salen.size() > 64 and _revientan.is_empty():
		_salen.clear()
	if _lomos.size() > 8:
		_lomos.clear()
	var ojo := get_viewport().get_camera_3d()
	if ojo and _copos.size() > 1:                # de atrás para adelante: la multimalla no los ordena
		var de := ojo.global_position
		_copos.sort_custom(func(a: Array, c: Array) -> bool: return a[0].distance_squared_to(de) > c[0].distance_squared_to(de))
	for c in _copos:
		Estelas3D.poner(_nubes, Transform3D(c[1], c[0]), c[2], c[3])
	_piden.sort_custom(func(a: Array, c: Array) -> bool: return a[0] > c[0])
	for k in _luces.size():
		var l := _luces[k]
		l.visible = k < _piden.size() and _piden[k][0] > 0.05
		if l.visible:
			l.light_energy = _piden[k][0]
			l.position = _piden[k][1]
			l.light_color = _piden[k][2]
			l.omni_range = _piden[k][3]
	for n: MultiMeshInstance3D in [_nubes, _perlas, _brasas]:
		Estelas3D.subir_uno(n)
