# Un edificio de la partida: en obra, trabajando o quieto, sano o dañado, y cómo se va. Sólo muestra lo que le dicen: entidades3d.gd le pasa lo que
# hay en la foto. Con esto, sumar un edificio es agregar escenas/edificios/edificioTIPO.tscn y nada más (TIPO es FIRM_*; edificioTIPO_MODELO.tscn si
# cada variante tiene el suyo, como las sedes de cada raza: MODELO es firm_build_id). Todo está explicado en docs/propuestas/edificios/guia.md.
#
# HAY DOS MANERAS, y se pueden mezclar.
#
# 1. La escena se anima sola. Su raíz lleva un guion propio que extiende éste ("extends Edificio3D") y tiene los métodos que quiera de estos cinco:
#   obra(avance: float, trabajando: bool)      en obra: de 0 a 1, de a poco. La primera vez es cómo está: sin animar lo de antes
#   vida(parte: float)                         terminado: cuánta vida le queda, de 0 a 1
#   terminar(motivo: String)                   ya no existe: "destruido", "vendido" o "cancelado". Cuando se terminó de ver, emite termino
#   pausa(si: bool)                            el juego se paró, o sigue
#   apurar()                                   mientras se cae: construyeron ahí mismo, y tiene un segundo y medio para irse. Sin esto, se saca en el acto
#   signal termino                             obligatoria si hay terminar(). Si no llega, a los 12 s se saca igual
# y, si le sirven, estas cuatro:
#   a_la_vista(si: bool)                       en obra o con daño: si alguno de sus casilleros se ve ahora, o sólo se recuerda. Lo recordado se ve como
#                                              en el 2D, en sombra y al día, pero sin humo, llamas ni polvo, que el 2D no tiene
#   preparar()                                 una vez al empezar la partida, con la escena afuera del árbol: para cargar lo que haga falta después
#   ensayar() -> Material                      ídem, ya en el árbol: mostrar lo que recién aparece en obra o al caer. El juego la dibuja unos cuadros
#                                              bajo tierra, para que la placa arme sus programas ahí y no en la primera obra. Devuelve el material
#                                              que ensayó: de las que comparten el mismo, se ensaya una sola
#   signal golpe(lugar, fuerza, material)      pegó algo pesado: el juego le pone el sonido, sólo si el jugador lo está viendo
# El que se arma por piezas no escribe ninguno: su raíz es edificio_vivo.gd, que ya los tiene, y lo suyo va en el nodo "Piezas".
# Sin ninguna llamada, la escena se tiene que ver terminada y sana.
#
# 2. Lo que no tenga, lo hace éste con nodos que se prenden y se apagan. La raíz va en el centro de la huella, a ras del suelo y mirando al sur (+Z):
#   Modelo          el terminado. Su versión de lejos va en "modelo_lejos". Lo que lo acompaña siempre, como una antorcha, cuelga de él
#   Obra            opcional: con obra1, obra2 y obra3 adentro, una por tercio. Su versión de lejos, en "obra_lejos". Si falta, y tampoco hay obra(), la
#                   construcción se hace sola con el modelo terminado, que sube detrás de un andamio (obra_sola.gd)
#   Trabajando      lo que se ve sólo cuando produce: humo, fuego
#   Ruina           opcional: lo que queda en el suelo mientras se hunde. La nube de polvo la pone el juego
#   fuego_1 a 3     opcionales: un punto (Marker3D, o un vacío de Blender) de donde salen el humo y el fuego. Si faltan, uno en el medio
# Y en cualquier lado, adentro de los .glb o en la escena, según cómo empieza el nombre del nodo:
#   gira_x_... gira_y_... gira_z_...   da vueltas alrededor de su propio eje cuando produce
#   sano_...        está sólo si no tiene daño: la pieza que después falta
#   dano1_...       se ve dañado y muy dañado          dano2_...   se ve sólo muy dañado
#   bandera...      no se ve si es independiente       suelo_...   no se ve si el terreno de al lado no es llano
#
# Lo que no se ve no cuesta: lo de lejos y el fuego se arman recién cuando hacen falta, y la obra se borra al terminar.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name Edificio3D
extends Reino

## Se terminó de ver cómo se iba: se puede borrar. La de afuera; la escena emite "termino".
signal se_fue

## Cuántas veces más rápido que lo normal, 12 pasos por segundo, va la partida: para lo que acompaña a la obra. Lo pone partida3d.gd.
static var ritmo := 1.0

enum { SANO, DANADO, MUY_DANADO }
const HASTA := [0.66, 0.33]                    # con cuánta vida pasa a dañado y a muy dañado
const GIROS := {14: 90.0, 15: -90.0, 16: 180.0}      # el puerto que mira al este, al oeste y al norte; el 13, al sur, no gira
const EJES := {"gira_x_": Vector3.RIGHT, "gira_y_": Vector3.UP, "gira_z_": Vector3.BACK}
const CAIDA := 1.7                             # segundos que tarda en hundirse: los 20 pasos del original, a la velocidad de fábrica
const FUEGO := "res://escenas/fuego_edificio.tscn"
const POLVO := "res://escenas/polvo_derrumbe.tscn"      # se levanta alrededor mientras se hunde

## Los mismos nodos que "Obra", con el mismo nombre y el mismo padre, con menos triángulos.
@export var obra_lejos: PackedScene
## Hasta dónde llega, terminado, lo que se elige con el mouse. A esa altura, en el medio de la huella, tiene que haber edificio.
@export_range(0.2, 6.0, 0.05) var alto := 1.2
## Lo mismo, en obra.
@export_range(0.2, 6.0, 0.05) var alto_obra := 0.6
## Lo que pone el terreno debajo, solo.
@export_enum("tierra", "arena") var piso := 0
## Por segundo, los nodos gira_...
@export var vueltas := 0.25

## 0, terminado; 1 a 3, en obra. Ya está puesta cuando la escena entra al árbol. Una obra terminada no vuelve atrás.
var etapa := 0:
	set(v):
		if v != etapa:
			etapa = v
			_acomodar()
## Está produciendo.
var activo := false:
	set(v):
		if v != activo:
			activo = v
			_acomodar()
## SANO, DANADO o MUY_DANADO.
var dano := SANO:
	set(v):
		if v != dano:
			dano = v
			_acomodar()
## firm_build_id: del puerto, para dónde mira.
var modelo := 0:
	set(v):
		modelo = v
		rotation_degrees.y = GIROS.get(v, 0.0)
## En casilleros.
var huella := Vector2i(3, 3)
## El suyo en la partida, siempre el mismo: para que la escena elija algo, y dos vecinos elijan distinto.
var numero := -1
## Por qué se va, o "" si sigue en pie.
var motivo := ""
## Si tiene otra construcción pegada, o a un casillero, al este, al oeste, al sur y al norte. Se pone justo antes de despedirlo: el que tenga más de una
## manera de caer, que elija la que cae para donde no hay nadie.
var pegado: Array[bool] = [false, false, false, false]

var _lejos: Node3D
var _obra_lejos: Node3D
var _sola: ObraSola                  # la construcción de los que no traen la suya
var _fuego: Node3D
var _fuego_de := SANO
var _polvo: GPUParticles3D
var _giran: Array[Node3D] = []
var _caido := 0.0
var _alto_del_modelo := 0.0
var _armado := false


static func paso_de_dano(parte: float) -> int:
	return MUY_DANADO if parte < HASTA[1] else DANADO if parte < HASTA[0] else SANO


# En _notification y no en _ready: así una escena que tiene su propio _ready no tiene que acordarse de llamar a éste, y ya encuentra todo puesto
func _notification(que: int) -> void:
	if que != NOTIFICATION_ENTER_TREE or _armado:
		return
	_armado = true
	if etapa == 0 and has_node("Obra") and not has_method("obra"):      # antes de que la placa se entere de que existe
		$Obra.free()
	pintar()
	_acomodar()


# Reino pinta en su _ready, y de lo de lejos se ocupa éste
func _ready() -> void:
	pass


# ---------- lo que le dicen

## Si tiene cómo mostrarse en obra: todos, porque al que no trae la suya se la hace obra_sola.gd.
func tiene_obra() -> bool:
	return true


func mostrar_obra(avance: float, trabajando: bool) -> void:
	if has_method("obra"):
		call("obra", avance, trabajando)
	else:
		etapa = clampi(int(avance * 3.0), 0, 2) + 1      # Firm::construction_frame
		if _sola:
			_sola.mostrar(avance)


## Terminado. La primera vez después de una obra, además, la da por terminada.
func mostrar_vida(parte: float) -> void:
	etapa = 0
	if has_method("vida"):
		call("vida", parte)
	else:
		dano = paso_de_dano(parte)


func poner_pausa(si: bool) -> void:
	if _polvo:
		_polvo.speed_scale = 0.0 if si else 1.0
	if has_method("pausa"):
		call("pausa", si)


## Ya no existe en la partida. Lo que gira o arde se para en el momento; lo demás lo hace terminar(), o se hunde. Al final, se_fue.
func despedir(por_que: String) -> void:
	motivo = por_que
	activo = false
	if has_method("terminar"):
		if has_signal("termino"):
			connect("termino", se_fue.emit, CONNECT_ONE_SHOT)
		call("terminar", por_que)
	else:
		_acomodar()


## Si hay que llamar a girar() en cada cuadro.
func gira() -> bool:
	return not _giran.is_empty()


func girar(delta: float) -> void:
	for n in _giran:
		n.rotate_object_local(EJES.get(n.name.substr(0, 7), Vector3.UP), delta * vueltas * TAU)


## En cada cuadro mientras se va, menos en pausa. La que tiene terminar() se mueve sola.
func hundir(delta: float) -> void:
	if has_method("terminar") or _caido >= 1.0:
		return
	if _alto_del_modelo == 0.0:
		_alto_del_modelo = maxf(tope(true), 0.1) if _sola == null else maxf(minf(_sola.hasta, tope()), ObraSola.PISO) + 0.3
		_levantar_polvo()
	_caido = minf(_caido + delta / CAIDA, 1.0)
	for n: Node3D in [get_node_or_null("Modelo"), _lejos, get_node_or_null("Obra"), _obra_lejos, _sola, _fuego]:
		if n:
			n.position.y = -_caido * _caido * _alto_del_modelo
			n.rotation.x = -0.10 * _caido
	if _caido >= 1.0:
		if _polvo:                             # el edificio ya no está, y el polvo se asienta solo
			_polvo.reparent(get_parent())
			_polvo.finished.connect(_polvo.queue_free)
			_polvo = null
		se_fue.emit()


func _levantar_polvo() -> void:
	_polvo = (load(POLVO) as PackedScene).instantiate()
	add_child(_polvo)
	(_polvo.process_material as ParticleProcessMaterial).emission_shape_scale = Vector3(huella.x * 0.62, 0.06, huella.y * 0.62)
	_polvo.emitting = true


## Hasta dónde llega el modelo terminado; sin la bandera, si no se la pide.
func tope(con_bandera := false) -> float:
	var t := 0.0
	for n: MeshInstance3D in $Modelo.find_children("*", "MeshInstance3D", true, false):
		if con_bandera or not n.name.begins_with("bandera"):
			t = maxf(t, ($Modelo.global_transform.affine_inverse() * n.global_transform * n.get_aabb()).end.y)
	return t


# ---------- lo simple

func _acomodar() -> void:
	if not _armado:
		return
	var se_arma := has_method("obra")          # ésta decide sola qué se ve de Modelo, de Obra y de lo de lejos
	var de_obra := get_node_or_null("Obra") as Node3D
	var se_hace_sola := etapa > 0 and ObraSola.hace_falta(self)
	if modelo_lejos and _lejos == null and (etapa == 0 or se_arma or se_hace_sola):
		_lejos = _poner_lejos($Modelo, modelo_lejos, "Lejos")
	if se_hace_sola and _sola == null:
		_sola = ObraSola.new(self)
		add_child(_sola)
	elif etapa == 0 and _sola:
		_sola.terminar()
		remove_child(_sola)
		_sola.queue_free()
		_sola = null
	if not se_arma:
		if etapa == 0 and de_obra:
			for n: Node3D in [de_obra, _obra_lejos]:
				if n:
					remove_child(n)
					n.queue_free()
			de_obra = null
			_obra_lejos = null
		elif de_obra and obra_lejos and _obra_lejos == null:
			_obra_lejos = _poner_lejos(de_obra, obra_lejos, "ObraLejos")
		for n: Node3D in [$Modelo, _lejos]:
			if n:
				_mostrar(n, etapa == 0 or se_hace_sola)
		for de: Node3D in [de_obra, _obra_lejos]:
			if de:
				for k in 3:
					var n := de.get_node_or_null("obra%d" % (k + 1)) as Node3D
					if n:
						_mostrar(n, etapa == k + 1)
	if has_node("Trabajando"):
		_mostrar($Trabajando, activo and etapa == 0)
	if has_node("Ruina"):
		_mostrar($Ruina, motivo != "" and not has_method("terminar"))      # la que se cae sola trae la suya
	_giran.clear()
	if activo and etapa == 0:
		_giran.assign(find_children("gira_*", "Node3D", true, false))
	if has_method("vida"):
		return
	for n: Node3D in find_children("sano_*", "Node3D", true, false):
		_mostrar(n, dano == SANO)
	for k in [DANADO, MUY_DANADO]:
		for n: Node3D in find_children("dano%d_*" % k, "Node3D", true, false):
			_mostrar(n, dano >= k)
	_poner_fuego(dano if etapa == 0 else SANO)


# Lo escondido no se dibuja, y así tampoco corre su guion
static func _mostrar(n: Node3D, si: bool) -> void:
	n.visible = si
	n.process_mode = Node.PROCESS_MODE_INHERIT if si else Node.PROCESS_MODE_DISABLED


# Dañado, un hilo de humo del primer lugar; muy dañado, fuego y humo en todos
func _poner_fuego(paso: int) -> void:
	if paso == _fuego_de:
		return
	_fuego_de = paso
	if _fuego:
		remove_child(_fuego)
		_fuego.queue_free()
		_fuego = null
	if paso == SANO:
		return
	_fuego = Node3D.new()
	_fuego.name = "Fuego"
	var lugares: Array = find_children("fuego_*", "Node3D", true, false).map(func(m: Node3D) -> Vector3: return global_transform.affine_inverse() * m.global_position)
	if lugares.is_empty():
		lugares = [Vector3(0, alto * 0.75, 0)]
	for l: Vector3 in lugares.slice(0, 3 if paso == MUY_DANADO else 1):
		var f: Node3D = (load(FUEGO) as PackedScene).instantiate()
		f.position = l
		f.get_node("Llamas").visible = paso == MUY_DANADO
		f.get_node("Humo").amount_ratio = 1.0 if paso == MUY_DANADO else 0.7
		_fuego.add_child(f)
	add_child(_fuego)
