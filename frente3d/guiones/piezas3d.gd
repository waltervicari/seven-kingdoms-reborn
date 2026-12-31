# La obra, el daño, el desarme y el derrumbe de un edificio hecho de piezas. Va como hijo de la escena del edificio, al lado de
# "Modelo", y no hace nada ni cuesta nada mientras está terminado y sano: ahí se dibuja el modelo de siempre, con su material.
#
#   obra(avance, trabajando)   de 0 a 1. La primera vez aparece como está; después alcanza al avance sin saltos
#   vida(parte)                de 0 a 1, ya terminado
#   terminar(motivo)           "destruido", "vendido" o "cancelado". Sigue solo y avisa con la señal termino
#   apurar()                   construyen encima: en menos de un segundo y medio ya no está, esté como esté
#   pausa(si)
#
# Lo que hace falta lo escribe arte/armado/ (ver docs/obra-y-derrumbe.md): DATOS.glb, con lo que se agrega mientras tanto; DATOS.exr, la
# tabla de las piezas; DATOS_derrumbe.png, por dónde va cada cuerpo; y DATOS.json. El movimiento lo hace la placa (sombreadores/piezas.gdshaderinc): acá se
# lleva el reloj, y se sueltan el polvo y las astillas en el momento de cada golpe.
# Es aspecto: no lee ni toca la simulación, y el azar es propio. GPL-3.0-or-later. Parte de 7k-moderno.
class_name Piezas3D
extends Node3D

## Ya se puede sacar el edificio.
signal termino
## Pegó algo pesado: para engancharle un sonido. fuerza de 0 a 1; material: "piedra", "madera", "teja", "metal" o "tela".
signal golpe(lugar: Vector3, fuerza: float, material: String)

enum { EN_PIE, OBRA, DANADO, CAYENDO, DESARMANDO }
const QUE := {EN_PIE: 0, OBRA: 1, DANADO: 2, CAYENDO: 3, DESARMANDO: 4}      # PZ_* del sombreador
const NUDOS := 16                    # los de la historia, con el de ahora: PZ_NUDOS. Ver _elegir_paso()
const CADA := 0.35                   # segundos: cada cuánto se elige a qué paso va lo que se ve. RECUERDA / CADA, y alguno más, tienen que entrar en NUDOS
const RECUERDA := 3.9                # segundos: lo que entra en doce bits (pz_nudo(), en el sombreador), y más de lo que tarda en irse lo más lento, un andamio
const ASIENTA := 1.3                 # lo que puede tardar en quedar quieta una pieza que llega
const CAE := 2.1                     # y en irse una que se suelta: hasta entonces no puede volver
const SE_RETIRA := 3.6               # ídem, el andamio y la grúa
const ALCANZA := 0.5                 # segundos: lo que tarda en alcanzar al avance
const POCO := 0.003                  # y si falta menos que esto, llega justo
const APENAS := 0.01                 # avance: una obra que baja menos que esto no se toca. Con alguien construyendo, un golpe se repone enseguida
const APURO := 0.35                  # avance por segundo, como mucho
const DE_A_POCO := 0.05              # ídem, desde que se empieza a sacar el andamio: si no, la obra que se termina de golpe lo suelta entero
const SANO := 0.72                   # con más vida que esto vuelve al modelo de siempre
const ENTERO := 0.62                 # y con más que esto no se cae ninguna pieza: al primer golpe se llega enseguida
const GOLPEADO := 4.0                # vida por segundo, como mucho
const DESARME := 5.4                 # segundos, un edificio entero. Una obra, lo que le toque por su avance
const IZA := [0.9, 2.1]               # entre cuántos segundos después de que le toca a su asta se iza una bandera
const CARGADA := [0.42, 0.36, 0.80, 0.78]      # en qué parte del viaje termina de subir el gancho, empieza y termina de girar, y empieza a bajar: ver _por_la_grua()
const VACIA := [0.35, 0.06, 0.90, 0.62]
const VUELVE := 1.3                  # segundos que tarda la grúa en volver a su pila, como mucho
const QUEDAN := 1.5                  # lo que quedan los materiales, o la ruina, antes de hundirse
const SE_HUNDE := 3.4
const SE_VAN := 1.4                  # lo que tardan en irse los materiales
const YA := 1.15                     # lo que tarda en irse cuando la apuran
const HUMO := [0.70, 0.52, 0.40]     # con cuánta vida empieza a salir humo de cada foco, y con cuánta fuego
const FUEGO := [0.36, 0.28, 0.22]
const SOPLA := 0.13                  # cada cuánto sale humo
const PIE := 1.45                    # hasta dónde llega el hollín y el resplandor de una llama, de lado a lado
const PRENDE := 0.6                   # segundos en crecer, o en apagarse, una llama
const SUELO := "res://arte/obra/suelo_obra.tres"
const REPETIDA := 5.0                # cuánto pesa que uno de al lado esté cayendo igual, contra lo que tira encima (_tira_encima)
const CERCA := 9.0                   # casilleros: a menos de esto, dos que caen a la vez no caen igual

## Sin la terminación: "res://arte/normandos/fuerte_piezas".
@export var datos := ""
## El del edificio, con sombreadores/edificio_piezas.gdshader. La tabla y el derrumbe se le ponen solos.
@export var material: ShaderMaterial
## Para elegir el derrumbe: en la partida, el número del edificio. Si nadie lo pone, sale del casillero donde está: siempre el mismo.
@export var numero := -1
## Para qué lados tiene algo pegado: este, oeste, sur y norte. Ver Edificio3D.pegado.
var pegado: Array[bool] = [false, false, false, false]

var _que := EN_PIE
var _d: Dictionary                   # lo que comparten todos los edificios iguales
var _mallas: Array[GeometryInstance3D] = []
var _suelos: Array[GeometryInstance3D] = []
var _agregado: Array[Node3D] = []
var _nubes: Nubes
var _reloj := 0.0
var _quieto := false                 # en pausa
var _se_ve := true                   # o está en la niebla
var _cerca := true                   # o tan lejos que ni se ve ni se oye: ver cerca()
var _visto := 0.0                    # el avance, o la vida, que se está mostrando
var _meta := 0.0
var _trabaja := false
var _va := 0.0                       # a qué paso, por segundo
var _hasta := 0.0                    # y hasta qué hora
var _nudos: Array[Vector2] = []      # (reloj, visto), de lo más nuevo a lo más viejo: entre dos, fue derecho
var _resta := 1.0                    # por dónde va el desarme, de lo último que se puso a lo primero
var _subio := -9.0                   # cuándo fue la última vez que subió, y que bajó
var _bajo := -9.0
var _vida := 1.0
var _vida_meta := 1.0
var _al_terminar := false            # la obra ya está: falta que se asiente lo último
var _ya_se_sabe := false             # ya le dijeron cómo está: de acá en más, lo que cambie se ve cambiar
var _t := 0.0                        # segundos desde que empezó a caer o a desarmarse
var _era := EN_PIE                   # qué le pasaba en ese momento
var _cayo_en := 1.0                  # y cuánto había construido
var _variante := 0
var _fin := 0.0                      # a qué segundo ya no se mueve nada
var _hunde := 0.0                    # cuánto lleva hundiéndose la ruina (hasta SE_HUNDE) o los materiales (hasta 1)
var _hunde_va := 1.0
var _apurado := false
var _prisa := 1.0
var _golpean: Array = []             # los golpes de este derrumbe que tienen con qué: [golpe, fuerza]
var _sigue := 0                      # próximo golpe del derrumbe, o de la obra
var _pendientes: Array = []          # [cuándo, golpe, si es la tierra] de las piezas que están llegando
var _desde := 1.0
var _prendidos := {}
var _variantes: Variantes3D            # si lo suelto cambia de lugar de un edificio a otro
var _suelo: MeshInstance3D
var _grua := {}                      # sus tres partes
var _grua_t := 0.0                   # su propio reloj: anda sólo mientras trabajan, y arranca y frena de a poco
var _grua_va := 0.0
var _grua_gira := 0.0
var _grua_puesta := 0.0
var _grua_cae := -99.0               # segundos desde que se empezó a volcar; -99, está en pie
var _grua_guarda := 0.0              # segundos desde que terminó su trabajo y la están bajando
var _grua_guardada := false          # y ya no está
var _grua_era: Array[Transform3D] = []
var _gancho := Vector3.INF           # dónde está, si la grúa lleva cosas de verdad (_izar)
var _grua_libre := 9.0               # segundos desde que soltó la última
var _hay_novedad := true

## Hay un mundo con relieve: los escombros que caen afuera de la huella siguen el suelo. Se pone antes de la primera obra.
static var relieve := false
static var _juegos := {}
static var _caen: Array[Piezas3D] = []         # los que se están cayendo ahora
static var _fuegos: Array[QuadMesh] = []       # las dos llamas de cada foco: las mismas para todos, y siempre a mano (ver Nubes._mallas)
static var _pie: BoxMesh                       # y lo que queman donde nacen


func _ready() -> void:
	_ver_si_anda()


func _exit_tree() -> void:
	if self in _caen:
		_caen.erase(self)
		Nubes.cayendo = _caen.size()


func _notification(que: int) -> void:
	if que == NOTIFICATION_PREDELETE and _d:
		for cual: String in _d.usan:
			_devolver(_d, cual, get_instance_id())


# ---------- lo que se le pide

func obra(avance: float, trabajando: bool) -> void:
	_trabaja = trabajando
	_ya_se_sabe = true
	if _que != OBRA:
		if _que != EN_PIE:
			return
		_vida = 1.0
		_vestir(OBRA)
		_empezar_en(avance)
		_sigue = _cuantos_golpes(avance)
		_grua_puesta = 9.0
		_grua_guardada = _d.j.grua != null and avance >= _d.poste_sale
		_mover_grua(0.0)                 # una partida se puede cargar en pausa, y ahí no pasa el tiempo: que ya esté
	_meta = clampf(avance, 0.0, 1.0)
	_ver_si_anda()


func vida(parte: float) -> void:
	_vida_meta = clampf(parte, 0.0, 1.0)
	match _que:
		OBRA:
			_meta = 1.0
			_al_terminar = true
		DANADO:
			_meta = _vida_meta
		EN_PIE:
			var venia := _vida if _ya_se_sabe else _vida_meta      # la primera vez aparece como está; después, lo que se rompe se ve caer
			_vida = _vida_meta
			if _vida_meta < SANO:
				_vida = venia
				_vestir(DANADO)
				_empezar_en(venia)
				_arder(0.0)              # ídem, las llamas
				_meta = _vida_meta
	_ya_se_sabe = true
	if not _cerca and (_al_terminar or _que == DANADO and _meta >= SANO):      # lejos no hay nada que esperar: que vuelva ya al modelo de siempre
		_ponerse_al_dia()
	_ver_si_anda()


# No borra nada de lo que estaba pasando: lo que venía por el aire termina de llegar, el andamio que se estaba yendo se va, las llamas se apagan de a
# poco, la zanja se tapa. La historia (de la obra o de la vida) queda como estaba y sigue envejeciendo, y lo nuevo va encima.
func terminar(motivo: String) -> void:
	if _que == CAYENDO or _que == DESARMANDO:
		return
	cerca(true)
	_era = _que
	_frenar()
	var avance := _visto if _que == OBRA else 1.0
	if _que == DANADO:
		_vida = _visto
	elif _que == EN_PIE:
		_vestir(CAYENDO)
		_empezar_en(1.0)
	_t = 0.0
	_hunde = 0.0
	_cayo_en = avance
	if motivo == "destruido":
		_que = CAYENDO
		_variante = _elegir()
		_prestar(_d, "pz_derrumbe", get_instance_id())
		_preparar_caida()
		_caen.append(self)
		Nubes.cayendo = _caen.size()
	else:
		_que = DESARMANDO
		_desde = minf(avance, float(_d.ultimo))      # desde lo último que se puso: el primer pedazo se suelta en el acto
		_resta = _desde
		_sigue = _cuantos_golpes(avance)
	_mostrar_utileria()
	_ver_si_anda()
	_subir()
	if _apurado:
		apurar()


## Alguien quiere construir en ese lugar: se va ya, en menos de lo que espera el juego (1,5 segundos), esté como esté.
func apurar() -> void:
	_apurado = true
	if _que == CAYENDO:
		_hunde_va = maxf(_hunde_va, (SE_HUNDE - _hunde) / YA)
		_prisa = 1.5 if _t < _fin else 1.0
		for i in 14:
			_nubes.golpear(Vector3(randf_range(-1.3, 1.3), 0.05, randf_range(-1.3, 1.3)), 0.45, "agua" if _d.j.has("agua") else "tierra")
	elif _que == DESARMANDO:
		_prisa = maxf(1.0, _le_falta() / YA)


func pausa(si: bool) -> void:
	_quieto = si
	_ver_si_anda()


## Si el jugador lo está viendo, o sólo se acuerda de él. El humo sube y se asoma a donde sí se ve: en la niebla no hay ni humo, ni llamas, ni polvo.
func a_la_vista(si: bool) -> void:
	_se_ve = si
	_tapar()
	if si and _que == DANADO:
		_humo_de_antes()
	_ver_si_anda()


## Si está donde se lo puede ver o, en obra, oír. Lejos no trabaja, y lo que le digan lo guarda; al acercarse aparece como quedó, sin repetir lo que se perdió.
func cerca(si: bool) -> void:
	if si == _cerca:
		return
	_cerca = si
	if si:
		_ponerse_al_dia()
	_ver_si_anda()


func _ponerse_al_dia() -> void:
	if _que == OBRA and _al_terminar or _que == DANADO and _meta >= SANO:
		_al_terminar = false
		_desvestir()
		_ya_se_sabe = false              # si además quedó dañado, dañado aparece
		vida(_vida_meta)
	elif _que == OBRA:
		_pendientes.clear()
		_sigue = _cuantos_golpes(_meta)
		for n: String in _grua:
			_grua[n].visible = false
		_grua_cae = -99.0
		_grua_guarda = 0.0
		_grua_puesta = 9.0
		_grua_guardada = _d.j.grua != null and _meta >= _d.poste_sale
		_gancho = Vector3.INF
		_empezar_en(_meta)
		_mover_grua(0.0)
	elif _que == DANADO:
		_empezar_en(_meta)
		_vida = _visto
		for i in _prende.size():
			_prende[i] = float(_visto < FUEGO[i])
		_arder(0.0)
		_humo_de_antes()


# Si trabaja en cada cuadro. Una obra a la vista, siempre: le flamean las banderas. Lo dañado, mientras algo se le caiga, humee o arda. Es el único lugar
# donde se decide: lo llama todo lo que lo puede cambiar
func _ver_si_anda() -> void:
	var anda := false
	match _que:
		OBRA:
			anda = _cerca
		DANADO:
			var novedad := _novedad()
			_mostrar_lo_de_adentro(novedad)
			anda = _cerca and (novedad or _se_ve and (_humea() or not _llamas.is_empty() or _nubes.ultimo > _reloj))
		CAYENDO, DESARMANDO:
			_mostrar_lo_de_adentro(true)
			anda = _edificio().visible       # si no, ya terminó: ver _ya_esta()
	set_process(anda and not _quieto)


# Si todavía se mueve alguna pieza. Dañado y sin nada cayendo queda mucho tiempo, y una obra que nadie sigue, también
func _novedad() -> bool:
	match _que:
		OBRA:
			return _va != 0.0 or _reloj - maxf(_subio, _bajo) < RECUERDA + 0.3
		DANADO:
			return absf(_meta - _visto) > 1e-5 or _va != 0.0 or _reloj - maxf(_subio, _bajo) < CAE + 0.2
	return true


func _mostrar_lo_de_adentro(si: bool) -> void:
	if si == _hay_novedad:
		return
	_hay_novedad = si
	for g in _mallas:
		if String(g.name).begins_with("dentro"):
			g.visible = si
	if si:                               # mientras no se los veía, no se les decía nada
		_subir()


func _tapar() -> void:
	if _nubes:
		_nubes.visible = _se_ve and Nubes.ver
	for n in _llamas:
		n.visible = _se_ve


func repintar(color: Color) -> void:
	for g in _mallas:
		g.set_instance_shader_parameter("reino", color)


## Deja todo cargado antes de que haga falta: la primera obra de la partida no da un tirón.
static func preparar(cuales: String, con: ShaderMaterial) -> Dictionary:
	if not _juegos.has(cuales):
		_juegos[cuales] = armar(cuales, con)
	return _juegos[cuales]


## Lo que se armó con armar().
static func guardar(cuales: String, juego: Dictionary) -> void:
	if not _juegos.has(cuales):
		_juegos[cuales] = juego


## Los que no son de ésos se sueltan: eran de la partida anterior. El que todavía los usa, los tiene.
static func quedarse_con(cuales: Array) -> void:
	for k: String in _juegos.keys():
		if not k in cuales:
			_juegos.erase(k)


## Lo que lee armar(), para tenerlo leído de antes
static func archivos(cuales: String) -> Array:
	return [".json", ".exr", "_derrumbe.png", "_suelo.png", ".glb"].map(func(termina: String) -> String: return cuales + termina).filter(
			func(ruta: String) -> bool: return ResourceLoader.exists(ruta))


## Sólo en el hilo de la partida: ver Entidades3D._traer()
static func armar(cuales: String, con: ShaderMaterial) -> Dictionary:
	var j: Dictionary = (load(cuales + ".json") as JSON).data
	var m: ShaderMaterial = con.duplicate()
	var tablas := {"pz_tabla": (load(cuales + ".exr") as Texture2D).get_image()}      # a la placa van recién cuando alguno las usa: ver _prestar()
	if ResourceLoader.exists(cuales + "_derrumbe.png"):
		var i: Image = load(cuales + "_derrumbe.png")      # son enteros de 16 bits: en el archivo, cada uno en dos canales de 8
		tablas["pz_derrumbe"] = Image.create_from_data(i.get_width() / 2, i.get_height(), false, Image.FORMAT_RGBA16I, i.get_data())
		m.set_shader_parameter("pz_variantes", j.golpes.size())
		m.set_shader_parameter("pz_cps", float(j.cps))
	var f: Array = []
	for q: Array in j.focos:
		f.append(Vector4(q[0], q[1], q[2], q[3]))
	while f.size() < 3:                  # los que faltan no pesan nada: sin hollín
		f.append(Vector4.ZERO)
	m.set_shader_parameter("focos", f)
	var s: ShaderMaterial = (load(SUELO) as ShaderMaterial).duplicate()
	s.set_shader_parameter("mascara", load(cuales + "_suelo.png"))
	m.set_shader_parameter("pz_en_terreno", relieve)
	m.set_shader_parameter("pz_esperan", j.get("esperan", false))
	if j.grua != null:
		m.set_shader_parameter("pz_eje", Vector2(j.grua.donde[0], j.grua.donde[2]))
	var d := {"material": m, "suyo": el_suyo(con.resource_path, m), "suelo": s, "j": j, "tablas": tablas, "usan": {"pz_tabla": {}, "pz_derrumbe": {}}, "escena": load(cuales + ".glb") if ResourceLoader.exists(cuales + ".glb") else null}
	d.merge(_leer_tabla(tablas.pz_tabla.duplicate(), j))
	return d


## Las tablas ocupan lugar en la placa, y la mayoría de los edificios está terminada y sana casi siempre. Quedan en la memoria, y suben cuando el primero de esa
## clase entra en obra o se rompe, y la del derrumbe, cuando cae; se van con el último. Son dos megas a lo sumo, que ya están leídos: no hay nada que esperar.
static func _prestar(d: Dictionary, cual: String, a: int) -> void:
	if d.usan[cual].is_empty() and d.tablas.has(cual):
		_poner_tabla(d, cual, ImageTexture.create_from_image(d.tablas[cual]))
	d.usan[cual][a] = true


static func _devolver(d: Dictionary, cual: String, a: int) -> void:
	if d.usan[cual].erase(a) and d.usan[cual].is_empty():
		_poner_tabla(d, cual, null)


static func _poner_tabla(d: Dictionary, cual: String, t: ImageTexture) -> void:
	d.material.set_shader_parameter(cual, t)
	if d.suyo:
		d.suyo.set_shader_parameter(cual, t)


## El segundo material de lo que lleva también el atlas de su etnia: igual a m, con las mismas tablas, y ese atlas. ruta es la del primero; el otro está al lado,
## NOMBRE_piezas_suyo.tres. Lo que es todo del atlas de base no lo tiene: null.
static func el_suyo(ruta: String, m: ShaderMaterial) -> ShaderMaterial:
	var suya := ruta.trim_suffix(".tres") + "_suyo.tres"
	if ruta.is_empty() or not ResourceLoader.exists(suya):
		return null
	var de: ShaderMaterial = load(suya)
	var r: ShaderMaterial = m.duplicate()
	for n: String in ["atlas_color", "atlas_normal", "atlas_orm"]:
		r.set_shader_parameter(n, de.get_shader_parameter(n))
	return r


## Le pone a una malla el material de las piezas. Con dos, a cada superficie el de su atlas: lo dice el material con el que vino, que el orden cambia (una
## malla toda de la etnia trae una sola superficie, y es la suya).
static func cubrir(g: MeshInstance3D, m: ShaderMaterial, suyo: ShaderMaterial) -> void:
	if suyo == null:
		g.material_override = m
		return
	var atlas: Variant = suyo.get_shader_parameter("atlas_color")
	for i in g.mesh.get_surface_count():
		var de := g.mesh.surface_get_material(i) as ShaderMaterial
		g.set_surface_override_material(i, suyo if de and de.get_shader_parameter("atlas_color") == atlas else m)


static func descubrir(g: MeshInstance3D) -> void:
	g.material_override = null
	for i in g.get_surface_override_material_count():
		g.set_surface_override_material(i, null)


# La tabla de las piezas también hace falta acá: para saber cuál es la última que se pone, desde cuándo se saca el andamio, y cómo se mueve la que
# lleva algo agarrado (ver _asta)
static func _leer_tabla(i: Image, j: Dictionary) -> Dictionary:
	if i.is_compressed():
		i.decompress()
	i.convert(Image.FORMAT_RGBAF)
	var r := {"tabla": i, "astas": {}, "ultimo": 0.0, "se_retira": 0.90, "poste_sale": 9.0}
	if j.grua != null:                       # el número justo, el que usa la placa
		r.poste_sale = i.get_pixel(int(j.grua.fila), 3).g
		r.se_retira = r.poste_sale - 0.002
	for k in i.get_width():
		if i.get_pixel(k, 3).g > 1.5:        # del edificio: lo de alrededor tiene su hora de irse
			r.ultimo = maxf(r.ultimo, i.get_pixel(k, 0).a)
	return r


# La columna de la pieza de la que va agarrado algo: de las que tienen su turno, la que está más cerca, visto de arriba
func _asta(nombre: String, donde: Vector3) -> int:
	if not _d.astas.has(nombre):
		var t: Image = _d.tabla
		var cerca := 0.3
		_d.astas[nombre] = -1
		for k in t.get_width():
			var a := t.get_pixel(k, 0)
			var lejos := Vector2(a.r, a.b).distance_to(Vector2(donde.x, donde.z))
			if lejos < cerca and absf(a.a + 0.012 - _d.j.prendidos[nombre].turno) < 0.0006:      # taller.py lo da por puesto un poco después que su pieza
				cerca = lejos
				_d.astas[nombre] = k
	return _d.astas[nombre]


## Pone a la vista de una vez todo lo que se dibuja con otro material que el del edificio terminado: las piezas, los andamios, la tierra, la grúa, el
## polvo, las astillas y las llamas. Para que la placa lo vaya conociendo: la primera obra, sin esto, para la imagen hasta tres segundos.
func ensayar() -> void:
	obra(0.5, true)
	_visto = 0.0                         # con los tres focos prendidos
	_arder(0.0)
	for n: String in _grua:
		_grua[n].visible = true
	pausa(true)


# ---------- vestirse y desvestirse

func _edificio() -> Node3D:
	return get_parent() as Node3D


func _vestir(que: int) -> void:
	_d = Piezas3D.preparar(datos, material)
	_prestar(_d, "pz_tabla", get_instance_id())
	_que = que
	_hay_novedad = true
	var e := _edificio()
	var reino: Variant = null
	_mallas.clear()
	_suelos.clear()
	var caja := AABB()
	for n: Node in e.find_children("*", "MeshInstance3D", true, false):
		var g := n as MeshInstance3D
		if String(g.name) in _d.j.mallas:
			reino = g.get_instance_shader_parameter("reino")
			if not caja.has_volume():
				caja = g.mesh.get_aabb().grow(_d.j.aire)      # el mismo centro: cerca y lejos cambian a la misma distancia
			_poner_malla(g, caja, reino)
		elif String(g.name).begins_with("suelo_"):
			_suelos.append(g)
	if _d.escena:
		var s: Node3D = (_d.escena as PackedScene).instantiate()
		s.name = "DePiezas"
		add_child(s)
		_agregado.append(s)
		var limite: float = e.get("distancia_lejos") if e.get("distancia_lejos") != null else 11.0
		_grua = {}
		_grua_cae = -99.0
		_grua_guarda = 0.0
		_gancho = Vector3.INF
		_grua_libre = 9.0
		for g: MeshInstance3D in s.find_children("*", "MeshInstance3D", true, false):
			if String(g.name) == "suelo_obra":
				g.material_override = _d.suelo
				g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				_suelo = g
				continue
			if String(g.name).begins_with("grua_"):
				_grua[String(g.name)] = g
				g.visible = false
				continue
			_poner_malla(g, caja, reino)
			if String(g.name).ends_with("_lejos"):
				Nivel3D.alcance(g, "modelo_de_cerca", limite)
			else:
				Nivel3D.alcance(g, "modelo_de_cerca", 0.0, limite)
	_mostrar_utileria()
	_nubes = Nubes.new()
	add_child(_nubes)
	_agregado.append(_nubes)
	_tapar()
	_variantes = null
	for n: Node in e.get_children():
		if n is Variantes3D:
			_variantes = n
	for n: String in _d.j.prendidos:
		for q: Node3D in e.find_children(n, "Node3D", true, false):      # el de cerca y el de lejos
			var suelto: bool = _d.j.prendidos[n].cae is String and _d.j.prendidos[n].cae == "suelto"
			_prendidos["%s %d" % [n, _prendidos.size()]] = {"nodo": q, "de": n, "era": q.transform, "se_veia": q.visible, "asta": -1 if suelto else _asta(n, q.position), "energia": q.get("energia"),
					"cual": _variantes.cual if _variantes else 0, "cayendo": false}
	set_process(true)


func _poner_malla(g: MeshInstance3D, caja: AABB, reino: Variant) -> void:
	cubrir(g, _d.material, _d.suyo)
	g.custom_aabb = caja
	g.lod_bias = 100.0                   # lo que simplifica Godot junta vértices de piezas distintas
	var cual := 1 if String(g.name).begins_with("dentro") else 2 if String(g.name).begins_with("util") else 0      # PZ_ADENTRO, PZ_UTILERIA
	g.set_instance_shader_parameter("pz_malla", cual)
	var planta: Variant = _edificio().get("huella")
	if planta != null:
		g.set_instance_shader_parameter("pz_huella", Vector2(planta))
	if cual == 1:                        # lo de adentro ya queda en la sombra de su cara de afuera
		g.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if reino != null:
		g.set_instance_shader_parameter("reino", reino)
	_mallas.append(g)


# Los andamios y las pilas se dibujan sólo cuando puede verse alguno
func _mostrar_utileria() -> void:
	for g in _mallas:
		if String(g.name).begins_with("util"):
			g.visible = _que == OBRA or _que == DESARMANDO or _que == CAYENDO and _cayo_en < 1.0


func _desvestir() -> void:
	for n in _agregado:
		n.get_parent().remove_child(n)       # ya: si la obra se termina con daño, en este mismo cuadro se vuelve a vestir, y no tiene que encontrarlo
		n.queue_free()
	_agregado.clear()
	for g in _mallas:
		if is_instance_valid(g) and not g.is_queued_for_deletion():
			descubrir(g)
			g.custom_aabb = AABB()
			g.lod_bias = 1.0
	_mallas.clear()
	for g in _suelos:
		g.set_instance_shader_parameter("asentado", Vector2.ONE)
	_suelo = null
	_grua = {}
	_llamas.clear()
	_prende.clear()
	for n: String in _prendidos:
		_prendidos[n].nodo.transform = _prendidos[n].era
		_prendidos[n].nodo.visible = _prendidos[n].se_veia
		if _prendidos[n].energia != null:
			_prendidos[n].nodo.set("energia", _prendidos[n].energia)
	_prendidos.clear()
	_nubes = null
	_que = EN_PIE
	_devolver(_d, "pz_tabla", get_instance_id())
	_cerca = true                        # sano no se le avisa más: ver Entidades3D._por_piezas
	_nudos.clear()
	set_process(false)


func _empezar_en(valor: float) -> void:
	_visto = clampf(valor, 0.0, 1.0)
	_meta = _visto
	_nudos.assign([Vector2(_reloj - 9.0, _visto)])
	_va = 0.0
	_hasta = _reloj
	_subio = _reloj - 9.0
	_bajo = _reloj - 9.0
	_subir()


func _elegir() -> int:
	var cuantas: int = _d.j.variantes
	if _cayo_en <= _d.j.baja:            # recién empezada: tiene su propio derrumbe
		return cuantas
	# los edificios miden tres casilleros o más: con la cuenta de los casilleros, los que se tocan por un lado nunca caen igual
	var cual := numero if numero >= 0 else floori(global_position.x / 3.0) + floori(global_position.z / 3.0)
	# si tiene algo pegado, la que menos le tira encima; y si no, la suya. Con el número pueden tocarle la misma a dos vecinos que caen a la vez, y se
	# nota: el segundo toma la que sigue
	var mejor := 0
	var menos := INF
	for k in cuantas:
		var v := posmod(cual + k, cuantas)
		var mal := _tira_encima(v)
		if _caen.any(func(o: Piezas3D) -> bool: return o._variante == v and o._t < 6.0 and o.datos == datos and o.global_position.distance_to(global_position) < CERCA):
			mal += REPETIDA
		if mal < menos - 0.001:
			menos = mal
			mejor = v
	return mejor


# Cuánto cae de esa manera del lado de afuera de la huella, para donde hay alguien: la suma de los golpes
func _tira_encima(variante: int) -> float:
	if not pegado.has(true):
		return 0.0
	var h: Variant = _edificio().get("huella")
	var medio := (Vector2(h) if h != null else Vector2(3, 3)) * 0.5 - Vector2(0.1, 0.1)
	var va := 0.0
	for q: Array in _d.j.golpes[variante]:
		for lado in 4:
			if pegado[lado] and [q[1] - medio.x, -q[1] - medio.x, q[3] - medio.y, -q[3] - medio.y][lado] > 0.0:
				va += q[4]
	return va


# ---------- el reloj

func _process(delta: float) -> void:
	var dt := delta * (Edificio3D.ritmo if _que == OBRA or _que == DANADO else _prisa)      # el derrumbe va en segundos de verdad
	_reloj += dt
	match _que:
		OBRA:
			_seguir(dt)
			_golpes_de_obra()
			if _al_terminar and _visto >= 1.0 and _reloj - _subio > ASIENTA + 0.3 and (_grua.is_empty() or _grua_guardada):
				_al_terminar = false
				_desvestir()
				_vida = 1.0
				vida(_vida_meta)
				return
		DANADO:
			_seguir(dt)
			_vida = _visto
			_arder(dt)
			if _visto >= SANO and _meta >= SANO and _llamas.is_empty() and _reloj - maxf(_subio, _bajo) > CAE:
				_desvestir()
				_vida = _vida_meta
				return
		CAYENDO:
			_t += dt
			_golpes_del_derrumbe()
			_soltar_pendientes()
			_humear_ruina(dt)
			_apagarse(dt)
			if _t > _fin + lerpf(0.5, QUEDAN, _cuanto_cae()) or _apurado:
				_hunde += delta * _hunde_va
			if _hunde >= SE_HUNDE:
				_ya_esta()
				return
		DESARMANDO:
			_t += dt
			_resta = maxf(_desde - _t / DESARME, 0.0)
			_golpes_al_desarmar()
			_apagarse(dt)
			_hunde = clampf(1.0 - _le_falta() / SE_VAN, 0.0, 1.0)
			if _hunde >= 1.0:
				_ya_esta()
				return
	_nubes.reloj = _reloj
	if _hunde > 0.0:
		_nubes.queda = 1.0 - smoothstep(0.55, 0.98, _hunde / (SE_HUNDE if _que == CAYENDO else 1.0))
	if _novedad():
		_subir()
	elif _que == OBRA:
		_subir_el_reloj()
	_mover_grua(dt)
	if _que == DANADO:
		_ver_si_anda()


func _ya_esta() -> void:
	set_process(false)
	_edificio().visible = false      # el que la saca puede tardar un cuadro
	termino.emit()


func _le_falta() -> float:
	return _desde * DESARME + QUEDAN + SE_VAN - _t


# De 0 a 1: cuánto derrumbe hay para ver. Lo que recién se empezaba deja unas estacas tiradas y una zanja que se tapa, no una nube.
func _cuanto_cae() -> float:
	return smoothstep(0.05, 0.50, _cayo_en)


# Persigue la meta derecho y a paso parejo: el paso se elige cada tanto, y en el medio no cambia
func _seguir(dt: float) -> void:
	var t := _reloj - dt
	while t < _reloj:
		if t >= _hasta:
			_elegir_paso(t)
		var a := minf(_hasta, _reloj) if _hasta > t else _reloj
		_visto = clampf(_visto + _va * (a - t), 0.0, 1.0)
		t = a
		if _va > 0.0:
			_subio = t
		elif _va < 0.0:
			_bajo = t


# La historia va en nudos: por dónde iba, y a qué hora. El sombreador supone que entre dos fue derecho, y así es: va uno cada vez que se elige el paso, y
# no se mueve más. Como el paso dura CADA, entran siempre, por seguidos que vengan los golpes: si se perdiera uno, lo que se está cayendo o quedó tirado
# desde entonces se borraría todo junto.
# Lo que venía llegando se puede caer en el acto, que una cosa va encima de la otra. Al revés no: lo que se cayó tiene que terminar de irse antes de
# volver, y el andamio lo mismo.
func _elegir_paso(t: float) -> void:
	var falta := _meta - _visto
	if absf(falta) < 1e-5:
		_visto = _meta
		falta = 0.0
	var retira: float = _d.se_retira if _que == OBRA else INF      # desde ahí se va el andamio, y hay que llegar justo: cambia el paso
	var va := 0.0
	var dura := CADA
	if falta > 0.0 and t - _bajo > CAE or falta < 0.0 and (_que == DANADO or (_va < 0.0 or falta < -APENAS) and (_visto < retira or t - _subio > SE_RETIRA)):
		var tope := DE_A_POCO if falta > 0.0 and _visto > retira - 1e-4 else APURO
		if _que == DANADO and falta < 0.0:
			tope = GOLPEADO
		va = clampf(falta / (ALCANZA if absf(falta) > POCO else CADA), -tope, tope)
		if _que == DANADO and _meta < ENTERO and _visto > ENTERO + 1e-4:
			va = -GOLPEADO
			dura = (_visto - ENTERO) / GOLPEADO
		elif va > 0.0 and _visto < retira - 1e-4:
			dura = minf(CADA, (retira - _visto) / va)
	if va != 0.0 or _va != 0.0:
		_nudos.push_front(Vector2(t, _visto))
		_hasta = t + dura
	_va = va


func _frenar() -> void:
	if _va != 0.0:
		_nudos.push_front(Vector2(_reloj, _visto))
		_va = 0.0


# Hace cuánto pasó por ese valor, la última vez: la misma cuenta que pz_hace(), en el sombreador
func _hace(x: float) -> float:
	var a := Vector2(_reloj, _visto)
	for b in _nudos:
		if (a.y >= x) != (b.y >= x):
			var t := _reloj - lerpf(a.x, b.x, (a.y - x) / (a.y - b.y))
			return t if t < RECUERDA else 99.0
		a = b
	return 99.0


# Hace cuánto le tocó irse al desarmar: pz_desarme(), en el sombreador
func _hace_que_se_fue(turno: float) -> float:
	return _t - (_desde - turno) * DESARME


# Para lo que flamea en una obra a la que no le está pasando nada más
func _subir_el_reloj() -> void:
	var era := Vector4(fposmod(_reloj, 600.0), QUE[_era], _visto, _visto)
	for g in _mallas:
		if g.visible:
			g.set_instance_shader_parameter(&"pz_era", era)


func _subir() -> void:
	while _nudos.size() > 1 and _nudos[-2].x < _reloj - RECUERDA:
		_nudos.pop_back()
	var h := PackedInt32Array()
	var menos := _visto
	var mas := _visto
	for i in NUDOS:
		var q := Vector2(_reloj, _visto) if i == 0 else _nudos[mini(i, _nudos.size()) - 1]
		h.append(roundi(clampf(q.y, 0.0, 1.0) * 524287.0) << 12 | clampi(roundi((_reloj - q.x) * 1000.0), 0, 4095))
		menos = minf(menos, q.y)
		mas = maxf(mas, q.y)
	var cae := _que == CAYENDO
	var desarma := _que == DESARMANDO
	var temblor := smoothstep(0.0, 0.12, _t) * (1.0 - smoothstep(0.25, 0.7, _t))
	var pone := {&"pz_ahora": Vector4(QUE[_que], _t if cae or desarma else 0.0, _vida, _variante),
			&"pz_h0": Vector4i(h[0], h[1], h[2], h[3]), &"pz_h1": Vector4i(h[4], h[5], h[6], h[7]), &"pz_h2": Vector4i(h[8], h[9], h[10], h[11]), &"pz_h3": Vector4i(h[12], h[13], h[14], h[15]),
			&"pz_mas": Vector4(_desde, _hunde, _cayo_en, temblor if cae else DESARME),
			&"pz_era": Vector4(fposmod(_reloj, 600.0), QUE[_era], menos, mas)}
	for g in _mallas:
		if g.visible:
			for n: StringName in pone:
				g.set_instance_shader_parameter(n, pone[n])
	# el suelo: lo que se pisó y la sombra del edificio salen de cuánto hay hecho, y al caer se van desde ahí
	var v := _cayo_en if cae else maxf(_resta, minf(_d.j.materiales, _desde)) + (_cayo_en - _desde) * (1.0 - smoothstep(0.0, 0.8, _t)) if desarma else _visto
	var pisado := Vector2(clampf(v * 1.15 - 0.1, 0.0, 1.0), smoothstep(0.0, 0.10, v))
	var queda := 1.0 - _hunde
	if cae:
		queda = 1.0 - smoothstep(0.55, 1.0, _hunde / SE_HUNDE)
		pisado.x *= 1.0 - smoothstep(0.5, 1.8, _t)
	if _que == DANADO:
		pisado = Vector2.ONE
	pisado.y *= queda
	for g in _suelos:
		g.set_instance_shader_parameter("asentado", pisado)
	if _suelo:
		var barro := (1.0 - smoothstep(0.93, 1.0, v)) * queda if _que != DANADO else 0.0
		var cuanto := _cuanto_cae() if cae else 0.0
		_suelo.set_instance_shader_parameter("obra", Vector4(_desde if desarma else v, barro, smoothstep(0.9, 2.8, _t) * cuanto, minf(cuanto * 2.0, 1.0) * smoothstep(0.5, 1.8, _t) * queda))
		_suelo.set_instance_shader_parameter("tapa", smoothstep(0.0, 1.0, _t / (1.6 if cae else 0.9)) if cae or desarma else 0.0)
	_mover_prendidos()


# ---------- humo y fuego

var _soplo := 0.0
var _llamas: Array[Node3D] = []
var _prende := PackedFloat32Array()  # de cada una, de 0 a 1: crece de a poco al nacer y se achica al apagarse


# Con dt en cero, las que haya arden enteras: así se ve una partida recién cargada, aunque esté en pausa
func _arder(dt: float) -> void:
	_soplo += dt
	var cuantas := 0
	for i in mini(3, _d.j.focos.size()):      # lo que no arde, como una guarida de roca, tiene menos o ninguno
		if _visto < FUEGO[i]:
			cuantas = i + 1
	while _llamas.size() < cuantas:
		var f: Array = _d.j.focos[_llamas.size()]
		var n: Node3D = (load("res://escenas/antorcha.tscn") as PackedScene).instantiate()      # por su luz, que sabe de día y de noche
		n.position = Vector3(f[0], f[1] - 0.04, f[2])
		n.get_node("Luz").omni_range = 1.7
		n.set("energia", 0.0)
		n.set("de_incendio", true)
		n.get_node("Llama").visible = false
		if _pie == null:
			_pie = BoxMesh.new()
			_pie.size = Vector3.ONE * PIE
			_pie.material = load("res://sombreadores/fuego_pie.tres")
		var pie := MeshInstance3D.new()
		pie.mesh = _pie
		pie.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		pie.name = "Pie"
		n.add_child(pie)
		for k in 2:
			if _fuegos.size() <= k:
				var q := QuadMesh.new()
				q.size = [Vector2(0.62, 0.66), Vector2(0.46, 0.44)][k]
				q.center_offset = Vector3(0, q.size.y * 0.5, 0)
				q.material = load("res://sombreadores/fuego_obra.tres")
				_fuegos.append(q)
			var l := MeshInstance3D.new()
			l.mesh = _fuegos[k]
			l.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			l.position = [Vector3(0, 0, 0), Vector3(0.13, -0.07, 0.10)][k]
			l.name = "Fuego%d" % k
			n.add_child(l)
		n.visible = _se_ve
		add_child(n)
		_llamas.append(n)
		_prende.append(0.0 if dt > 0.0 else 1.0)
		_agregado.append(n)
	for i in _llamas.size():
		_prende[i] = move_toward(_prende[i], 1.0 if i < cuantas else 0.0, dt / PRENDE)
		_avivar(i, _prende[i] * clampf(0.45 + (FUEGO[i] - _visto) * 5.0, 0.45, 1.0))
	while _llamas.size() > cuantas and _prende[-1] <= 0.0:
		var n: Node3D = _llamas.pop_back()
		_prende.resize(_llamas.size())
		_agregado.erase(n)
		n.queue_free()
	if _soplo < SOPLA:
		return
	_soplo = 0.0
	_humear()


## Si se está quemando: cuando se cae así, el suelo queda chamuscado (quemado3d.gd).
func arde() -> bool:
	return not _llamas.is_empty()


func _humea() -> bool:
	return _visto < HUMO[0] and not _d.j.focos.is_empty()


func _humear() -> void:
	for i in mini(3, _d.j.focos.size()):      # lo que no arde, como una guarida de roca, tiene menos o ninguno
		if _visto < HUMO[i] and randf() < 0.6:
			var f: Array = _d.j.focos[i]
			_nubes.humear(Vector3(f[0], f[1] + (0.34 if _visto < FUEGO[i] else 0.02), f[2] - 0.05), clampf(1.25 - _visto * 1.1, 0.35, 0.95))


# Al volver a mirarlo, la columna de humo ya estaba: no empieza a salir en ese momento
func _humo_de_antes() -> void:
	if not _humea() or not _se_ve or _nubes.ultimo > _reloj:
		return
	var ahora := _reloj
	for k in range(int(3.0 / SOPLA), 0, -1):
		_nubes.reloj = ahora - k * SOPLA
		_humear()
	_nubes.reloj = ahora


func _avivar(i: int, fuerza: float) -> void:
	_llamas[i].set("energia", (0.9 if i < 2 else 0.0) * fuerza)
	for k in 3:
		var l: MeshInstance3D = _llamas[i].get_child(k - 3)      # Pie, Fuego0 y Fuego1: los últimos tres
		l.set_instance_shader_parameter(&"reloj", _reloj)
		l.set_instance_shader_parameter(&"fuerza", fuerza)


# Al empezar a caer o a desarmarse, las llamas no desaparecen: van con su techo y se apagan con el polvo, o de a poco
func _apagarse(dt: float) -> void:
	if _llamas.is_empty():
		return
	var queda := 1.0 - (smoothstep(0.6, 1.5, _t) if _que == CAYENDO else smoothstep(0.0, 1.2, _t))
	_soplo += dt
	var humea := _soplo >= 0.13 and queda > 0.15
	if humea:
		_soplo = 0.0
	for i in _llamas.size():
		var n := _llamas[i]
		var f: Array = _d.j.focos[i]
		if _que == CAYENDO:
			n.position = _caido(_d.j.focos_caen[i], Transform3D(Basis(), Vector3(f[0], f[1] - 0.04, f[2]))).origin
			_prende[i] = minf(_prende[i], _sigue_prendida(n.position, Vector3(f[0], f[1] - 0.04, f[2])))
		_avivar(i, _prende[i] * clampf(0.45 + (FUEGO[i] - _vida) * 5.0, 0.45, 1.0) * queda)
		if humea and randf() < 0.6:
			_nubes.humear(n.position + Vector3(0, 0.34, -0.05), clampf(1.25 - _vida * 1.1, 0.35, 0.95) * queda)
	if queda <= 0.0:
		for n in _llamas:
			_agregado.erase(n)
			n.queue_free()
		_llamas.clear()
		_prende.clear()


func _humear_ruina(dt: float) -> void:
	if _golpean.is_empty() or not _llamas.is_empty():
		return
	_soplo += dt
	if _soplo < 0.10 or _t < 1.4 or _hunde > 0.5 * SE_HUNDE:
		return
	_soplo = 0.0
	if randf() > _cuanto_cae():
		return
	var q: Array = _golpean[randi() % _golpean.size()][0]
	_nubes.humear(Vector3(q[1], minf(q[2], 0.3), q[3]), 0.75 if randf() < 0.35 else 0.1)


# La grúa busca una carga en la pila, la levanta, la lleva hasta donde se está trabajando, la baja y vuelve
func _mover_grua(dt: float) -> void:
	var g: Variant = _d.j.grua
	if g == null or _grua.is_empty():
		return
	var brazo: Node3D = _grua.grua_brazo
	var soga: Node3D = _grua.grua_soga
	var carga: Node3D = _grua.grua_carga
	if _grua_guarda > 0.0:               # una vez que la empezaron a bajar no mira más el avance: termina, pase lo que pase
		_guardar_grua(dt, g)
		return
	if _grua_cae > -90.0:
		if _que != OBRA or _visto < g.poste:
			_volcar_grua(dt, g)
			return
		_grua_cae = -99.0                # la obra volvió a avanzar: se para de nuevo
		_grua_puesta = 0.0
	if _que == OBRA and _visto >= _d.poste_sale:
		if not _grua_guardada and brazo.visible:
			_guardar_grua(dt, g)
		else:
			_grua_guardada = true
		return
	if _grua_guardada:
		if _que != OBRA:
			return
		_grua_guardada = false           # atacaron la obra cuando ya la habían sacado: se arma otra vez
		_grua_puesta = 0.0
	# el brazo va cuando el poste ya se paró, aunque el avance corra; y si atacan la obra, cae con él
	_grua_puesta = minf(_grua_puesta + dt, 9.0) if _visto >= (g.poste if brazo.visible else g.turno) else 0.0
	var va := smoothstep(1.0, 1.5, _grua_puesta)
	if brazo.visible and _que != DANADO and (_que == CAYENDO or _que == DESARMANDO and _hace_que_se_fue(g.poste) > 0.0 or _visto < g.poste):      # se queda sin lo que la sostenía
		_grua_era.assign([brazo.transform, soga.transform, carga.transform])
		_grua_cae = -float(g.cae.espera) if _que == CAYENDO else 0.0
		_volcar_grua(0.0, g)
		return
	if _que == DESARMANDO:               # si cancelaron, es lo último que se va
		va = brazo.scale.x if brazo.visible else 0.0
	if _que != OBRA and _que != DESARMANDO or va <= 0.0:
		brazo.visible = false
		soga.visible = false
		carga.visible = false
		return
	var visto := _visto if _que == OBRA else _desde
	if g.get("iza"):
		_izar(dt, g, visto, va)
		return
	_grua_va = move_toward(_grua_va, 1.0 if _trabaja and _que == OBRA else 0.0, dt * 1.2)
	_grua_t += dt * _grua_va
	var l: Array = g.trabajo
	var i := mini(int(visto * (l.size() - 1)), l.size() - 2)
	var e := visto * (l.size() - 1) - i
	var alla: float = lerpf(l[i][1], l[i + 1][1], e)
	var techo: float = g.alto - 0.10
	var arriba: float = minf(lerpf(l[i][2], l[i + 1][2], e) + 0.42, techo)
	var pila: float = g.pila[0]
	var c := fposmod(_grua_t / 5.2, 1.0)
	var lleva := smoothstep(0.16, 0.46, c) * (1.0 - smoothstep(0.66, 0.94, c))
	var giro := lerp_angle(pila, alla, lleva)
	_grua_gira = lerpf(_grua_gira, (giro - brazo.rotation.y) / maxf(dt, 0.001), 0.15) if dt > 0.0 else _grua_gira
	var alto_viaje := minf(maxf(arriba, 1.0) + 0.12, techo)
	var alto: float = lerpf(g.pila[1] + 0.05, alto_viaje, smoothstep(0.02, 0.20, c) * (1.0 - smoothstep(0.90, 1.0, c)))
	alto = lerpf(alto, arriba - 0.10, smoothstep(0.44, 0.52, c) * (1.0 - smoothstep(0.58, 0.66, c)))
	brazo.visible = true
	soga.visible = true
	carga.visible = true
	brazo.position = Vector3(g.donde[0], g.alto - 0.02, g.donde[2])
	brazo.rotation = Vector3(0, giro, 0)
	brazo.scale = Vector3.ONE * maxf(va, 0.01)
	var punta := brazo.position + Basis(Vector3.UP, giro) * Vector3(g.brazo - 0.015, 0.13, 0) * va
	# la carga se atrasa al girar y se hamaca
	var hamaca := Basis(Vector3.UP, giro) * Vector3(0.010 * sin(_grua_t * 3.1), 0, 1) * clampf(_grua_gira * 0.045, -0.10, 0.10)
	var gancho := Vector3(punta.x, maxf(alto + 0.18, 0.2), punta.z) + hamaca * (punta.y - alto) * 0.6
	_estirar(soga, punta, gancho)
	carga.position = gancho
	carga.rotation = Vector3(0, giro * 0.6 + 0.12 * sin(_grua_t * 1.3), 0)
	carga.scale = Vector3.ONE * maxf(va, 0.01)


# La grúa que lleva piezas del edificio, de su pila a su lugar: la pieza la mueve la placa, con la misma cuenta. El brazo sube y baja para que la punta quede
# justo arriba del gancho. Entre una y otra vuelve a buscar la que sigue, y ahí la espera: tarda VUELVE o, si la obra va más rápido, lo que haya hasta que le
# toque. Si llegara tarde, el brazo saltaría de una punta a la otra.
func _izar(dt: float, g: Dictionary, visto: float, va: float) -> void:
	var l: Array = g.iza
	var k := -1
	while k + 1 < l.size() and l[k + 1][0] <= visto:
		k += 1
	var p := 1.0
	if k >= 0:
		var hace := _hace(l[k][0])
		if hace < 98.0:
			p = clampf(maxf(hace / l[k][1], (visto - l[k][0]) / l[k][2]), 0.0, 1.0)
	_grua_libre = _grua_libre + dt if p >= 1.0 else 0.0
	var va_a: Vector3
	if p < 1.0:
		va_a = _por_la_grua(g, _punto(l[k], 3), _punto(l[k], 6), l[k][9], p)
	else:
		var de := _punto(l[maxi(k, 0)], 6) if k >= 0 else _punto(l[0], 3) + Vector3(0, 0.8, 0)
		var sigue := _punto(l[k + 1], 3) + Vector3(0, 0.03, 0) if k + 1 < l.size() else de + Vector3(0, 0.5, 0)
		var vuelve := _grua_libre / VUELVE
		if k >= 0 and k + 1 < l.size():
			var solto: float = l[k][0] + l[k][2]
			vuelve = maxf(vuelve, (visto - solto) / maxf(l[k + 1][0] - solto, 0.001))
		va_a = _por_la_grua(g, de, sigue, minf(maxf(de.y, sigue.y) + 0.35, g.alto + 0.8), clampf(vuelve, 0.0, 1.0), VACIA)
	# la primera vez, ya está ahí; y si el avance saltó, va de a poco
	_gancho = va_a if _gancho == Vector3.INF or dt <= 0.0 else _gancho.lerp(va_a, maxf(1.0 - exp(-9.0 * dt), smoothstep(0.0, 0.07, p) if p < 1.0 else 0.0))
	var eje := Vector3(g.donde[0], g.alto - 0.02, g.donde[2])
	var sale := Vector2(_gancho.x - eje.x, _gancho.z - eje.z)
	var largo := Vector2(g.brazo - 0.015, 0.13)
	var giro := atan2(-sale.y, sale.x)
	var sube := acos(clampf(sale.length() / largo.length(), 0.05, 0.999)) - largo.angle()
	var brazo: Node3D = _grua.grua_brazo
	brazo.transform = Transform3D(Basis(Vector3.UP, giro) * Basis(Vector3.BACK, sube) * Basis.from_scale(Vector3.ONE * maxf(va, 0.01)), eje)
	var punta := brazo.transform * Vector3(largo.x, largo.y, 0)
	_grua_t += dt
	var cuelga := Vector3(punta.x, minf(_gancho.y, punta.y - 0.15), punta.z) if va < 0.99 else _gancho
	_estirar(_grua.grua_soga, punta, cuelga)
	_grua.grua_carga.transform = Transform3D(Basis(Vector3.UP, giro).scaled(Vector3.ONE * maxf(va, 0.01)), cuelga)
	for n: String in _grua:
		_grua[n].visible = true


static func _punto(l: Array, i: int) -> Vector3:
	return Vector3(l[i], l[i + 1], l[i + 2])


# Dónde está el gancho, con p de 0 a 1: pz_por_la_grua(), en el sombreador. Cuándo sube, gira y baja, cargada; vacía no hay nada que cuidar, y gira casi
# todo el camino
static func _por_la_grua(g: Dictionary, de: Vector3, hasta: Vector3, viaje: float, p: float, cuando: Array = CARGADA) -> Vector3:
	var va := smoothstep(cuando[1], cuando[2], p)
	var eje := Vector2(g.donde[0], g.donde[2])
	var a := Vector2(de.x, de.z) - eje
	var b := Vector2(hasta.x, hasta.z) - eje
	var lugar := eje + Vector2.from_angle(lerp_angle(a.angle(), b.angle(), va)) * lerpf(a.length(), b.length(), va)
	return Vector3(lugar.x, lerpf(lerpf(de.y, viaje, sin(smoothstep(0.05, cuando[0], p) * PI * 0.5)), hasta.y, smoothstep(cuando[3], 0.94, p)), lugar.y)


# Cuánto se bajó el poste, de 0 a 1: pz_tramos(), en el sombreador
static func _tramos(t: float) -> float:
	return (smoothstep(0.6, 1.0, t) + smoothstep(1.2, 1.6, t) + smoothstep(2.4, 2.8, t)) / 3.0


# Terminó: recoge la soga, gira el brazo para afuera y baja con el poste, por tramos. A la altura del muro, el brazo sale por arriba y queda en el suelo
func _guardar_grua(dt: float, g: Dictionary) -> void:
	if _grua_guarda == 0.0:
		_grua_era.assign([_grua.grua_brazo.transform, _grua.grua_soga.transform, _grua.grua_carga.transform])
		_grua_guarda = maxf(_hace(_d.poste_sale), 1e-5) if _que == OBRA else 1e-5
	else:
		_grua_guarda += dt
	var t := _grua_guarda
	var era := _grua_era[0]
	if g.get("iza"):                     # está metida entre las casetas: recoge la soga, levanta el brazo y la desarman por tramos, de arriba para abajo
		var queda := 1.0 - _tramos(t)
		var estaba := era.basis.get_euler()
		_grua.grua_brazo.transform = Transform3D(Basis(Vector3.UP, estaba.y) * Basis(Vector3.BACK, lerpf(estaba.z, 1.46, smoothstep(0.0, 0.9, t)))
				* Basis.from_scale(Vector3(maxf(queda, 0.01), 1.0, 1.0)), Vector3(era.origin.x, era.origin.y * queda, era.origin.z))
		var arriba_de: Vector3 = _grua.grua_brazo.transform * Vector3(g.brazo - 0.015, 0.13, 0)
		var soga := lerpf(maxf(_grua_era[2].origin.distance_to(era * Vector3(g.brazo - 0.015, 0.13, 0)), 0.02), 0.22, smoothstep(0.0, 0.6, t))
		var abajo := Vector3(arriba_de.x, maxf(arriba_de.y - soga, 0.10), arriba_de.z)
		_grua.grua_carga.transform = Transform3D(_grua_era[2].basis, abajo)
		_estirar(_grua.grua_soga, arriba_de, abajo)
		if queda <= 0.0:
			_grua_guarda = 0.0
			_grua_guardada = true
			for n: String in _grua:
				_grua[n].visible = false
		return
	var afuera := Vector3(g.donde[0], 0, g.donde[2]).normalized()
	var venia := era.basis.get_euler().y
	var hacia := atan2(-afuera.z, afuera.x)
	var sale := smoothstep(1.6, 2.2, t)
	var h := clampf((t - 2.9) / 0.5, 0.0, 1.0)      # la tierra se lo traga
	var giro := lerp_angle(lerp_angle(venia, hacia, smoothstep(0.0, 1.1, t)), hacia + PI * 0.5, sale)      # acostado a lo largo del muro: al lado puede haber otro edificio
	var arriba := era.origin.y * (1.0 - _tramos(minf(t, 1.7)))
	var lugar := era.origin.lerp(afuera * 1.62 - Basis(Vector3.UP, giro) * Vector3(g.brazo * 0.4, 0, 0), sale)
	lugar.y = lerpf(arriba, 0.05, pow(clampf((t - 1.75) / 0.6, 0.0, 1.0), 2.0)) - 0.30 * h * h
	_grua.grua_brazo.transform = Transform3D(Basis(Vector3.UP, giro) * Basis(Vector3.BACK, 0.10 * h) * Basis.from_scale(era.basis.get_scale()), lugar)
	var punta: Vector3 = _grua.grua_brazo.transform * Vector3(g.brazo - 0.015, 0.13, 0)
	var largo := lerpf(maxf((era * Vector3(g.brazo - 0.015, 0.13, 0)).y - _grua_era[2].origin.y, 0.02), 0.30, smoothstep(0.0, 0.7, t))
	var colgada := punta - Vector3(0, largo, 0)
	colgada.y = maxf(colgada.y, 0.17) - 0.36 * h * h
	_grua.grua_carga.transform = Transform3D(Basis(Vector3.UP, giro - venia) * _grua_era[2].basis, colgada)
	_estirar(_grua.grua_soga, punta, colgada)
	if h >= 1.0:
		_grua_guarda = 0.0
		_grua_guardada = true
		for n: String in _grua:
			_grua[n].visible = false


func _estirar(soga: Node3D, de: Vector3, a: Vector3) -> void:
	soga.transform = Transform3D(Basis(Quaternion(Vector3.DOWN, (a - de).normalized())) * Basis.from_scale(Vector3(1, maxf((a - de).length(), 0.01), 1)), de)


# El poste es una pieza más y se vuelca en la placa (pz_caer); el brazo hace la misma cuenta para ir en su punta, y se acuesta. La soga se corta: la carga
# cae con su peso, y lo que queda de soga cuelga de la punta.
func _volcar_grua(dt: float, g: Dictionary) -> void:
	var brazo: Node3D = _grua.grua_brazo
	var carga: Node3D = _grua.grua_carga
	var antes := _grua_cae
	var c: Dictionary = g.cae
	var atacada: bool = (_que == OBRA or _era == OBRA) and _visto < g.poste      # se volcó en la obra: aunque después la destruyan, sigue cayendo de ésa
	_grua_cae = _hace(g.poste) if atacada else _t - float(c.espera) if _que == CAYENDO else _hace_que_se_fue(g.poste)      # la hora del poste
	var t := maxf(_grua_cae, 0.0)
	var p := minf(t / c.seg, 1.0)
	var rebota := clampf((t - c.seg) / 0.28, 0.0, 1.0)
	var a := pow(p, 2.6) - 0.06 * sin(rebota * PI) * (1.0 - rebota)
	var giro := Vector3(c.giro[0], c.giro[1], c.giro[2])
	var pie := Vector3(c.centro[0], c.centro[1], c.centro[2])
	var corre := Vector3(c.corre[0] * p, c.corre[1] * p * p, c.corre[2] * p)
	var era := _grua_era[0]
	var o := Quaternion(giro.normalized(), giro.length() * a) * (era.origin - pie) + pie + corre
	var baja := 0.0                                  # la tierra se la traga al mismo tiempo que al poste
	if _que == CAYENDO and not atacada:
		var h := maxf(_hunde - fposmod(g.fila * 0.61803, 1.0), 0.0)
		baja = (0.06 * h + 0.16 * h * h) * 0.65
	else:
		baja = pow(clampf((t - c.seg - 0.06) / (0.5 if atacada else 0.35), 0.0, 1.0), 2.0) * 0.35
	var acostado := Basis(Vector3.UP, 0.3) * era.basis * Basis(Vector3.RIGHT, PI * 0.5)
	if g.get("iza"):                     # un brazo tan largo queda sobre el lugar de al lado: que caiga doblado, para el lado del pie
		var va := giro.normalized().cross(Vector3.UP)
		acostado = Basis(Vector3.UP, 0.3 + atan2(va.z, -va.x)) * Basis(Vector3.RIGHT, PI * 0.5)
	brazo.transform = Transform3D(Basis(era.basis.get_rotation_quaternion().slerp(acostado.get_rotation_quaternion(), clampf(a, 0.0, 1.0))), Vector3(o.x, maxf(o.y, 0.05) - baja, o.z))
	var de := _grua_era[2]
	var llega := sqrt(maxf(de.origin.y - 0.19, 0.0) * 2.0 / 3.9)
	carga.transform = Transform3D(de.basis, Vector3(de.origin.x, maxf(de.origin.y - 1.95 * t * t, 0.19) - baja, de.origin.z))
	var punta := brazo.transform * Vector3(g.brazo - 0.015, 0.13, 0)
	var largo := minf((_grua_era[1].basis.y).length() * (0.75 if t > 0.0 else 1.0), maxf(punta.y - 0.02, 0.02))
	var viento := Basis(Vector3.RIGHT, 0.35 * sin(t * 4.0) * minf(t, 1.0)) * Vector3.DOWN
	_estirar(_grua.grua_soga, punta, carga.position if t <= 0.0 else punta + (carga.position - punta).normalized().slerp(viento, smoothstep(0.0, 0.25, t)) * largo)
	if antes < llega and _grua_cae >= llega:
		_nubes.golpear(Vector3(de.origin.x, 0.05, de.origin.z), 0.35, "piedra")
	if antes < c.seg and _grua_cae >= c.seg:
		_nubes.golpear(Vector3((pie.x + o.x) * 0.5, 0.05, (pie.z + o.z) * 0.5), 0.45, "madera")
		golpe.emit(to_global(Vector3(o.x, 0.05, o.z)), 0.5, "madera")
	for n: String in _grua:
		_grua[n].visible = baja < 0.34


# Lo que no es de piezas pero va agarrado a una: la bandera, una antorcha. En la obra aparece cuando su pieza ya se asentó: la bandera se iza, la antorcha
# se enciende. Después va adonde vaya la pieza: la bandera, hasta el piso; la antorcha se apaga apenas se mueve
func _mover_prendidos() -> void:
	for n: String in _prendidos:
		var q: Dictionary = _prendidos[n]
		var p: Dictionary = _d.j.prendidos[q.de]
		if p.cae is String:
			_mover_entero(q, p)
			continue
		var nodo: Node3D = q.nodo
		var hace := _hace(p.turno) if _que == OBRA or _era == OBRA else 99.0
		var esta: bool = (_cayo_en if _que == CAYENDO or _que == DESARMANDO else _visto) >= p.turno or _que == DANADO
		var puesta := smoothstep(IZA[0], IZA[1], hace) if esta else 1.0 - smoothstep(0.0, 0.3, hace)
		var va: Transform3D = q.era
		if p.cae:
			va = Transform3D(va.basis * Basis.from_scale(Vector3(maxf(puesta, 0.01), lerpf(0.4, 1.0, puesta), 1.0)), va.origin - Vector3(0, 0.24 * (1.0 - puesta), 0))
		if _que == CAYENDO:
			var suelto := _caido(p, va)
			if not p.cae:
				puesta *= 1.0 - smoothstep(0.03, 0.30, suelto.origin.distance_to(va.origin))
			va = suelto
			nodo.visible = va.origin.y > -0.3
		else:
			nodo.visible = true
			if _que == DESARMANDO:
				var t := _hace_que_se_fue(p.turno - 0.012)
				if p.cae and q.asta >= 0 and t > 0.0:
					va = _suelta(q.asta, t, va)
					nodo.visible = va.basis.x.length() > 0.0
				elif t > 0.0:
					puesta *= 1.0 - smoothstep(0.0, 0.3, t)
		if not p.cae:
			va.basis = va.basis * Basis.from_scale(Vector3.ONE * maxf(puesta, 0.01))
			if q.energia != null:                      # el humo de un fogón no tiene: con no verse alcanza
				nodo.set("energia", q.energia * puesta)
		nodo.transform = va
		nodo.visible = nodo.visible and q.se_veia and puesta > 0.0
		if _que == CAYENDO or _que == DESARMANDO:      # en pausa la bandera y las antorchas también se paran: pasan de a poco al reloj de acá
			for g: GeometryInstance3D in nodo.find_children("*", "GeometryInstance3D", true, false) + ([nodo] if nodo is GeometryInstance3D else []):
				g.set_instance_shader_parameter("reloj_propio", Vector2(_reloj, clampf(maxf(_t, 0.0) / 0.4, 0.001, 1.0)))


# Lo que es rígido y tiene su propio nodo. "entero": va montado en una pieza, como la rueda de la fábrica. En la obra baja a su lugar cuando su pieza ya está,
# y después se cae con ella. Dañado, no se toca, que puede estar girando. "suelto": está apoyado en el suelo por su cuenta, como el carro del mercado: llega
# de afuera cuando le toca, el derrumbe no lo mueve, y se hunde con la ruina
func _mover_entero(q: Dictionary, p: Dictionary) -> void:
	var nodo: Node3D = q.nodo
	if _variantes and q.cual != _variantes.cual:      # recién ahora se supo qué casillero es, y con eso, dónde va
		q.cual = _variantes.cual
		q.era = nodo.transform
		q.se_veia = nodo.visible
	var cae := _que == CAYENDO or _que == DESARMANDO
	if _que == DANADO:
		return
	if cae and not q.cayendo:
		q.cayendo = true
		if _era != OBRA:
			q.era = nodo.transform                      # como quedó girado
	var era: Transform3D = q.era
	var suelto: bool = p.cae == "suelto"
	var hace := _hace(p.turno) if _que == OBRA or _era == OBRA else 99.0
	var esta: bool = (_cayo_en if cae else _visto) >= p.turno
	var puesta := smoothstep(0.0, 0.7, hace) if esta else 1.0 - smoothstep(0.0, 0.3, hace)
	var va := era
	if puesta < 1.0:
		var de := Vector3(era.origin.x, 0.0, era.origin.z).normalized() * 0.35 if suelto else Vector3(0.0, 0.4, 0.0)
		va = Transform3D(era.basis * Basis.from_scale(Vector3.ONE * clampf(puesta * 5.0, 0.01, 1.0)), era.origin + de * (1.0 - puesta))
	var se_ve := puesta > 0.0
	if _que == CAYENDO and suelto:
		va.origin.y -= (0.06 * _hunde + 0.16 * _hunde * _hunde) * 1.2
	elif _que == CAYENDO:
		va = _caido(p, va)
	elif _que == DESARMANDO:
		var t := _hace_que_se_fue(p.turno - 0.012)
		if t > 0.0 and q.asta >= 0:
			va = _suelta(q.asta, t, va)
			se_ve = se_ve and va.basis.x.length() > 0.0
		elif t > 0.0:
			va.origin.y -= 0.8 * smoothstep(0.0, 1.2, t)
			se_ve = se_ve and t < 1.2
	nodo.transform = va
	nodo.visible = q.se_veia and se_ve


# Dónde está algo que va agarrado de una pieza que se soltó hace t segundos: pz_soltar(), del sombreador, con "aca". Ya bajo tierra, con la base en cero
func _suelta(k: int, t: float, era: Transform3D) -> Transform3D:
	var f := func(fila: int) -> Vector4:
		var c: Color = _d.tabla.get_pixel(k, fila)
		return Vector4(c.r, c.g, c.b, c.a)
	var c: Vector4 = f.call(4)
	var g: Vector4 = f.call(5)
	var o: Vector4 = f.call(6)
	var azar: float = f.call(3).w
	var p := clampf(t / c.w, 0.0, 1.0)
	var r := clampf((t - c.w) / 0.28, 0.0, 1.0)
	var bote := sin(r * PI) * (1.0 - r)
	var corre: Vector3
	var gira := Vector3(g.x, g.y, g.z)
	if o.w < 0.0:
		gira *= pow(p, 2.6) - 0.06 * bote
		corre = Vector3(c.x * p, c.y * p * p, c.z * p)
	else:
		var patina := 0.86 * p + 0.14 * (1.0 - exp(-maxf(t - c.w, 0.0) * 7.0))
		gira *= p
		corre = Vector3(c.x * patina, c.y * p * p + o.w * c.w * p * (1.0 - p) + 0.035 * bote, c.z * patina)
	var cerca := lerpf(-0.45, 0.85, fposmod(azar * 17.0, 1.0))
	corre = corre * Vector3(cerca, 1.0, cerca)
	var q := Quaternion(gira.normalized(), gira.length()) if absf(gira.length()) > 1e-5 else Quaternion()
	var w := (fposmod(azar * 41.0, 1.0) - 0.5) * (0.0 if o.w < -1.5 else 5.6 if o.w < 0.0 else 2.8)      # -2: justo para donde dijo arte/armado/
	q = Quaternion(Vector3.UP, w) * q * Quaternion(Vector3.UP, -w * (1.0 - p))
	var h := clampf((t - c.w - 0.25 - fposmod(azar * 29.0, 1.0)) / (0.45 + 0.35 * fposmod(azar * 13.0, 1.0)), 0.0, 1.0)
	if h >= 1.0:
		return Transform3D(Basis.from_scale(Vector3.ZERO), Vector3.ZERO)
	corre.y -= h * h * (f.call(7).w + 0.25)      # la tela sobresale más que el asta
	var pie := Vector3(o.x, o.y, o.z)
	return Transform3D(Basis(q) * era.basis, q * (era.origin - pie) + pie + corre)


# Dónde está a esta altura del derrumbe algo que iba agarrado de una pieza
# De 1 a 0. La llama va agarrada de un pedazo de techo: si ése salta por el aire, o en un puerto se va al agua, se apaga ahí mismo
func _sigue_prendida(donde: Vector3, era: Vector3) -> float:
	var r := 1.0 - smoothstep(0.08, 0.30, donde.y - era.y)
	if _d.j.has("agua"):
		r *= smoothstep(0.0, 0.18, donde.y - float(_d.j.agua)) * (1.0 - smoothstep(0.25, 0.60, Vector2(donde.x - era.x, donde.z - era.z).length()))
	return r


func _caido(p: Dictionary, era: Transform3D) -> Transform3D:
	var c: Array = p.caidas[_variante]
	var f := clampf(_t * _d.j.cps, 0.0, c.size() - 1.001)
	var a: Array = c[int(f)]
	var b: Array = c[int(f) + 1]
	var e := f - int(f)
	var qa := Quaternion(a[3], a[4], a[5], a[6]).normalized().slerp(Quaternion(b[3], b[4], b[5], b[6]).normalized(), e)
	var centro := Vector3(p.centro[0], p.centro[1], p.centro[2])
	var corre := Vector3(a[0], a[1], a[2]).lerp(Vector3(b[0], b[1], b[2]), e)
	corre.y -= (0.06 * _hunde + 0.16 * _hunde * _hunde) * (0.6 + maxf(centro.y + corre.y, 0.0))      # se hunde con la ruina, como en el sombreador
	return Transform3D(Basis(qa) * era.basis, qa * (era.origin - centro) + centro + corre)


# ---------- golpes: polvo, astillas y la señal para el sonido

func _cuantos_golpes(avance: float) -> int:
	var g: Array = _d.j.golpes_obra
	var i := 0
	while i < g.size() and g[i][0] <= avance:
		i += 1
	return i


func _golpes_de_obra() -> void:
	var g: Array = _d.j.golpes_obra
	while _sigue < g.size() and g[_sigue][0] <= _visto:
		if _pendientes.size() < 40:
			_pendientes.append([_reloj + g[_sigue][6], g[_sigue]])
		_sigue += 1
	while _sigue > 0 and g[_sigue - 1][0] > _visto:
		_sigue -= 1
	_soltar_pendientes()


func _soltar_pendientes() -> void:
	for p: Array in _pendientes.duplicate():
		if _reloj >= p[0]:
			_pendientes.erase(p)
			var q: Array = p[1]
			var donde := Vector3(q[1], q[2], q[3])
			_nubes.asentar(donde, q[4], q[5])
			golpe.emit(to_global(donde), q[4], q[5])


# Lo que se suelta al desarmar cae al pie del edificio: ahí se levanta el polvo, cuando llega
func _golpes_al_desarmar() -> void:
	var g: Array = _d.j.golpes_obra
	while _sigue > 0 and g[_sigue - 1][0] > _resta:
		_sigue -= 1
		var q: Array = g[_sigue]
		if _pendientes.size() < 60:
			var fuera := Vector3(q[1], 0, q[3]).limit_length(1.0) * 0.18
			_pendientes.append([_reloj + sqrt(maxf(q[2], 0.02) / 1.95) + 0.05, [0, q[1] + fuera.x, _d.j.get("agua", 0.04), q[3] + fuera.z, minf(q[4] + 0.25, 1.0), "agua" if _d.j.has("agua") else q[5]]])
	_soltar_pendientes()


# Con qué parte de su fuerza pega un golpe si la obra iba por ahí: q[6], q[7] y q[8] son los avances en que está el 10, el 50 y el 90 % de lo que cae
func _hay(q: Array) -> float:
	if _cayo_en >= 1.0:
		return 1.0
	if _cayo_en < q[6]:
		return 0.0
	if _cayo_en < q[7]:
		return remap(_cayo_en, q[6], q[7], 0.1, 0.5)
	return remap(_cayo_en, q[7], q[8], 0.5, 0.9) if _cayo_en < q[8] else 1.0


func _preparar_caida() -> void:
	_sigue = 0
	_golpean.clear()
	var ultimo := 0.9
	for q: Array in _d.j.golpes[_variante]:
		var f: float = q[4] * pow(_hay(q), 0.6)
		if f > 0.03:
			_golpean.append([q, f])
			ultimo = maxf(ultimo, q[0])
	_fin = _d.j.dura if _cayo_en >= 1.0 else clampf(ultimo + 0.9, 1.9, _d.j.dura)
	_hunde_va = lerpf(2.4, 1.0, _cuanto_cae())
	if _cayo_en < 0.3:                   # la zanja que se tapa
		var g: Array = _d.j.golpes_obra
		for i in 10:
			var q: Array = g[randi() % 24]
			_pendientes.append([_reloj + 0.15 + 0.12 * i, [0, q[1], 0.03, q[3], 0.45, "agua" if _d.j.has("agua") else "tierra"]])


func _golpes_del_derrumbe() -> void:
	while _sigue < _golpean.size() and _golpean[_sigue][0][0] <= _t:
		var q: Array = _golpean[_sigue][0]
		var f: float = _golpean[_sigue][1]
		_sigue += 1
		var donde := Vector3(q[1], q[2], q[3])
		_nubes.golpear(donde, f, q[5])
		if f > 0.25:
			golpe.emit(to_global(donde), f, q[5])
