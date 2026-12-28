# La nieve: la que cae, la que se junta en el suelo mientras nieva, y cómo se derrite. Sigue a la simulación: cuánta cae es estado().nieve (0 a 8); cuánta hay,
# estado().nieve_suelo; y dónde se puede juntar, el bit 7 de la capa SUELO (en el agua y en la costa, no). Vale para los tres terrenos; en el árido el clima no
# la trae nunca. En el juego de 1998 estaba hecho y quedó apagado (config.snow_ground): el 2D no la muestra.
#
# Todo lo que se ve blanco por esto lee dos parámetros globales: "nieve", de 0 a 1, y "mapa_nieve" (mundo.gdshaderinc). Con "nieve" en 0 no cuesta nada, y se ve
# igual que si esto no existiera. La simulación la cambia una vez por paso, de a un 2 %, y a toda velocidad de a mucho: acá se llega de a poco.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name Nieve3D
extends Node3D

const TODA := 0x1800               # nieve_suelo llega hasta acá: MAX_SNOW_THICKNESS (OSNOWG.cpp)
const MAS_FUERTE := 8              # nieve, cuando más cae
const COPOS := 9000                # a la vez, con la más fuerte y en la calidad media
const EMPIEZA_EN := 1.5            # segundos en empezar o en parar del todo
const POR_SEGUNDO := 0.45          # lo más rápido que cambia lo que se ve: a velocidad normal, la simulación tarda 5 a 7 segundos en llenar o vaciar

const EN_LOS_TECHOS := [0.0, 0.62, 0.0]      # la que tienen siempre, por terreno: en el nevado, todo el año

var hay := 0.0                     # la del suelo que se ve, de 0 a 1
var cae := 0.0                     # y la que se ve caer, de 0 a 1

var _tiene := 0.0                  # las de la simulación
var _cae := 0.0
var _copos := MultiMeshInstance3D.new()
var _material := ShaderMaterial.new()
var _corrida := Vector3.ZERO
var _medio := Vector3.ZERO
var _caja := Vector3.ONE
var _hora := 0.0
var _viento := Vector2.ZERO        # hacia dónde se los lleva, en casilleros por segundo
var _mapa: ImageTexture
var _visto := 0


func _ready() -> void:
	_material.shader = load("res://sombreadores/copos.gdshader")
	_copos.material_override = _material
	_copos.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_copos.extra_cull_margin = 16384.0          # los mueve la placa: Godot no sabe dónde están
	_copos.multimesh = MultiMesh.new()
	_copos.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	_copos.multimesh.use_custom_data = true
	var q := QuadMesh.new()
	q.size = Vector2.ONE * 2.0
	_copos.multimesh.mesh = q
	_copos.name = "Copos"
	_copos.add_to_group("se_ensaya")      # que la primera nevada no arme su programa a la vista (entidades3d.gd)
	add_child(_copos)
	_del_nivel()
	Nivel3D.cambio.connect(func(_nivel: int) -> void: _del_nivel())


# Cuántos copos hay para repartir: los de la media, por lo que diga el nivel
func _del_nivel() -> void:
	var azar := RandomNumberGenerator.new()
	azar.seed = 17
	var b := PackedFloat32Array()
	var son := int(COPOS * float(Nivel3D.de("particulas")))
	b.resize(son * 16)
	for i in son:
		b[i * 16] = 1.0
		b[i * 16 + 5] = 1.0
		b[i * 16 + 10] = 1.0
		for k in 4:
			b[i * 16 + 12 + k] = azar.randf()
	_copos.multimesh.instance_count = son
	_copos.multimesh.buffer = b
	_llevar()


func _exit_tree() -> void:
	RenderingServer.global_shader_parameter_set("nieve", 0.0)
	RenderingServer.global_shader_parameter_set("nieve_techos", 0.0)


## Después de cada foto. de_una: al empezar o al cargar una partida, lo que ya estaba juntado aparece como es.
func foto(sim: Simulacion, de_una := false) -> void:
	var e := sim.estado()
	_tiene = clampf(e.nieve_suelo / float(TODA), 0.0, 1.0)
	_cae = clampf(e.nieve / float(MAS_FUERTE), 0.0, 1.0)
	_viento = Vector2.from_angle(deg_to_rad(e.viento_dir)) * e.viento * 0.035
	if _mapa == null or de_una or sim.capa_cambio(Simulacion.CAPA_SUELO) > _visto:
		_visto = sim.numero_de_foto()
		var i := Image.create_from_data(Simulacion.MAPA, Simulacion.MAPA, false, Image.FORMAT_R8, sim.capa(Simulacion.CAPA_SUELO))      # tal cual: qué bit mirar lo sabe mundo.gdshaderinc
		if _mapa:
			_mapa.update(i)
		else:
			_mapa = ImageTexture.create_from_image(i)
			RenderingServer.global_shader_parameter_set("mapa_nieve", _mapa.get_rid())
	if de_una:
		_poner(_tiene)
		cae = _cae
		_llevar()


## Para medir: cuánta hay en el suelo y cuánta cae, de 0 a 1, diga lo que diga la simulación. En pausa se queda así.
func a_mano(juntada: float, cayendo: float) -> void:
	_tiene = juntada
	_cae = cayendo
	cae = cayendo
	_poner(juntada)
	_llevar()


## En cada cuadro: a dónde mira la cámara, y cuántos casilleros entran a lo ancho. En pausa el tiempo no pasa, pero los copos siguen en su lugar aunque se la mueva.
func dibujar(delta: float, donde_mira: Vector3, ancho: float) -> void:
	if hay != _tiene:
		_poner(move_toward(hay, _tiene, POR_SEGUNDO * delta))
	cae = move_toward(cae, _cae, delta / EMPIEZA_EN)
	_copos.visible = cae > 0.0
	if not _copos.visible:
		return
	_hora += delta
	var caja := Vector3(1.90, 0.62, 1.70) * ancho
	var medio := donde_mira + Vector3(0, caja.y * 0.42, 0)
	_corrida += (Vector3(_viento.x, -(1.1 + 1.6 * cae), _viento.y) * delta * sqrt(ancho / 24.0) - (medio - _medio)) / caja
	_corrida = _corrida.posmod(100.0)          # sin esto, a la hora de jugar los copos iban a los saltos
	_medio = medio
	_caja = caja
	_llevar()


func _llevar() -> void:
	_copos.visible = cae > 0.0
	_material.set_shader_parameter("medio", _medio)
	_material.set_shader_parameter("caja", _caja)
	_material.set_shader_parameter("corrida", _corrida)
	_material.set_shader_parameter("hora", _hora)
	_material.set_shader_parameter("cuantos", pow(cae, 0.7) * _copos.multimesh.instance_count)      # con la más débil, 1 de 8, tienen que verse


func _poner(cuanta: float) -> void:
	hay = cuanta
	RenderingServer.global_shader_parameter_set("nieve", hay)
	RenderingServer.global_shader_parameter_set("nieve_techos", maxf(hay, Mundos3D.de(EN_LOS_TECHOS)))

