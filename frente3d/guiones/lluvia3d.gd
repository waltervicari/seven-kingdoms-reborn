# La lluvia, la del tiempo y la que hace caer un dios: las gotas, donde pegan, y el suelo mojado. Cuánta cae lo dice la simulación, estado().lluvia, de 0 a 12; acá
# sólo se la ve. Las gotas y los golpes son mallas repetidas que mueve la placa (gotas.gdshader, salpica.gdshader). Lo mojado es el parámetro global "lluvia", de 0 a
# 1 (mundo.gdshaderinc): el suelo y el pasto se oscurecen, y la tierra brilla. Tarda unos segundos en empaparse, y más en secarse. Sin lluvia no cuesta nada, y se
# ve igual que si esto no existiera. En pausa todo queda quieto. GPL-3.0-or-later. Parte de 7k-moderno.
class_name Lluvia3D
extends Node3D

const MAS_FUERTE := 12.0
const GOTAS := 3000            # a la vez, con la más fuerte y en la calidad media
const GOLPES := 700
const TARDA := 1.5             # segundos en empezar o en parar del todo
const SE_MOJA := 5.0           # y el suelo, en empaparse y en secarse
const SE_SECA := 25.0
const RAPIDEZ := 15.0          # casilleros por segundo, a la distancia de juego
const SE_NUBLA := [0.32, 0.55, 0.32]      # en el normal, el nevado y el árido, cuánto se apaga el sol: es lo que más avisa que llueve, también sobre la nieve, y a la placa no le cuesta nada
const DURA := 0.38             # segundos, lo que se ve un golpe

var fuerza := 0.0              # la que se ve, de 0 a 12
var mojado := 0.0              # lo del suelo, de 0 a 1

var _guardada := []            # [fuerza, mojado, segundos desde entonces]: de la que se está cargando

var _gotas := MultiMeshInstance3D.new()
var _golpes := MultiMeshInstance3D.new()
var _corrida := Vector3.ZERO
var _medio := Vector3.ZERO
var _hora := 0.0
var _a_mano := -1.0            # para medir: cuánta cae, diga lo que diga la simulación


func _ready() -> void:
	_armar(_gotas, "gotas")
	_armar(_golpes, "salpica")
	(_golpes.material_override as ShaderMaterial).set_shader_parameter("agua", Mapa3D.AGUA)
	_del_nivel()
	Nivel3D.cambio.connect(func(_nivel: int) -> void: _del_nivel())
	visible = false


func _armar(n: MultiMeshInstance3D, sombreador: String) -> void:
	var m := ShaderMaterial.new()
	m.shader = load("res://sombreadores/%s.gdshader" % sombreador)
	m.render_priority = 1              # encima del agua, que también es transparente
	n.material_override = m
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	n.extra_cull_margin = 16384.0      # las mueve la placa: Godot no sabe dónde están
	n.multimesh = MultiMesh.new()
	n.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	n.multimesh.use_custom_data = true
	var q := QuadMesh.new()
	q.size = Vector2.ONE * 2.0
	n.multimesh.mesh = q
	n.name = sombreador.capitalize()
	n.add_to_group("se_ensaya")        # que la primera lluvia no arme su programa a la vista (entidades3d.gd)
	add_child(n)


func _del_nivel() -> void:
	# Las gotas encima del agua cuestan 0,25 ms en una placa integrada: desde la alta. En las otras, sobre el mar se ven los aros
	_gotas.material_override.render_priority = 1 if Nivel3D.actual > Nivel3D.MEDIA else 0
	var azar := RandomNumberGenerator.new()
	azar.seed = 23
	for r: Array in [[_gotas, GOTAS], [_golpes, GOLPES]]:
		var son := int(r[1] * float(Nivel3D.de("particulas")))
		var b := PackedFloat32Array()
		b.resize(son * 16)
		for i in son:
			b[i * 16] = 1.0
			b[i * 16 + 5] = 1.0
			b[i * 16 + 10] = 1.0
			for k in 4:
				b[i * 16 + 12 + k] = azar.randf()
		var mm: MultiMesh = r[0].multimesh
		mm.instance_count = son
		mm.buffer = b
	_llevar(24.0)


func _exit_tree() -> void:
	RenderingServer.global_shader_parameter_set("lluvia", 0.0)


## En cada cuadro. cuanta: estado().lluvia. anda: si el tiempo pasa; si no, las gotas quedan en su lugar, aunque se mueva la cámara.
func mirar(cuanta: int, delta: float, anda: bool, donde_mira := Vector3.ZERO, ancho := 24.0) -> void:
	if _a_mano >= 0.0:
		fuerza = _a_mano
	elif anda:
		fuerza = move_toward(fuerza, cuanta, MAS_FUERTE / TARDA * delta)
	if anda and (fuerza > 0.0 or mojado > 0.0):
		var hasta := clampf(fuerza / 5.0, 0.0, 1.0)
		_mojar(move_toward(mojado, hasta, delta / (SE_MOJA if hasta > mojado else SE_SECA)))
	visible = fuerza > 0.0
	if not visible:
		return
	var caja := _caja(ancho)
	var medio := donde_mira + Vector3(0, caja.y * 0.30, 0)
	if anda:
		_hora = fmod(_hora + delta / DURA, 6100.0)
		_corrida += _hacia() * RAPIDEZ * sqrt(ancho / 24.0) * delta / caja
	_corrida = (_corrida - (medio - _medio) / caja).posmod(100.0)
	_medio = medio
	_llevar(ancho)


## Lo que se guarda con la partida (caidos3d.gd). La simulación sabe cuánto llueve, pero no que el suelo sigue mojado después.
func guardar() -> Array:
	return [fuerza, mojado]


## Antes de empezar(). Pasaron tantos segundos desde que se guardó: en ellos llovió lo que llueve ahora.
func recordar(q: Array, segundos: float) -> void:
	_guardada = [q[0], q[1], segundos]


## Otra partida, o ninguna: de una vez, sin nada de la anterior. Una guardada mientras llovía empieza lloviendo, y con el suelo ya mojado.
func empezar(cuanta: int) -> void:
	var era := _guardada
	_guardada = []
	if _a_mano >= 0.0:
		return
	fuerza = move_toward(era[0], cuanta, MAS_FUERTE / TARDA * era[2]) if era else float(cuanta)
	visible = visible and fuerza > 0.0
	var hasta := clampf(fuerza / 5.0, 0.0, 1.0)
	_mojar(move_toward(era[1], hasta, era[2] / (SE_MOJA if hasta > era[1] else SE_SECA)) if era else hasta)


## Para medir y para las fotos: cuánta cae, de 0 a 12, y el suelo ya empapado, diga lo que diga la simulación. -1: otra vez lo que diga ella.
func a_mano(cuanta: float) -> void:
	_a_mano = cuanta
	fuerza = maxf(cuanta, 0.0)
	_mojar(clampf(cuanta / 5.0, 0.0, 1.0))


func _mojar(cuanto: float) -> void:
	mojado = cuanto
	RenderingServer.global_shader_parameter_set("lluvia", mojado)
	Luz3D.lluvia = 1.0 - float(Mundos3D.de(SE_NUBLA)) * (sqrt(mojado) if Mundos3D.actual == Mundos3D.NEVADO else mojado)      # sobre lo blanco, también con poca


func _caja(ancho: float) -> Vector3:
	return Vector3(1.60, 0.55, 1.40) * ancho


func _hacia() -> Vector3:
	return Vector3(-0.16, -1.0, 0.05).normalized()


func _llevar(ancho: float) -> void:
	var blanco := 1.0 if Mundos3D.actual == Mundos3D.NEVADO else 0.0
	var parte := pow(fuerza / MAS_FUERTE, 0.5 if blanco else 0.7)      # con la más débil también tiene que verse, y sobre la nieve cuesta más
	var m := _gotas.material_override as ShaderMaterial
	m.set_shader_parameter("blanco", blanco)
	m.set_shader_parameter("medio", _medio)
	m.set_shader_parameter("caja", _caja(ancho))
	m.set_shader_parameter("corrida", _corrida)
	m.set_shader_parameter("cae", _hacia())
	m.set_shader_parameter("largo", 0.42 * sqrt(ancho / 24.0))
	m.set_shader_parameter("cuantas", parte * _gotas.multimesh.instance_count)
	m = _golpes.material_override
	m.set_shader_parameter("blanco", blanco)
	m.set_shader_parameter("medio", Vector2(_medio.x, _medio.z))
	m.set_shader_parameter("caja", Vector2(1.9, 1.7) * 24.0 * pow(1.5, roundf(log(ancho / 24.0) / log(1.5))))      # de a escalones: al acercar, los golpes no se corren
	m.set_shader_parameter("hora", _hora)
	m.set_shader_parameter("cuantas", parte * _golpes.multimesh.instance_count)
