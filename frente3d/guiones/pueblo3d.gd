# Un pueblo de la partida: cada casa, cultivo y bandera donde la pone el 2D (TOWNSLOT) y con el dibujo que le tocó (TOWNBULD), como vienen en la foto.
# Acá no se decide nada: cuando cambia la cantidad de gente, el juego elige otra distribución y otras casas, con su azar. Las plantas las pone
# mapa3d_vegetacion.gd, menos las que sean piezas propias. Con esto, sumar una raza es agregar escenas/pueblos/puebloRAZA.tscn (race_id): está en docs/propuestas/edificios/guia.md.
#
# La escena son propiedades, no nodos: qué pieza va por cada código. Una pieza es
#   - el nombre de un nodo de "piezas", que está también en "piezas_lejos", con el origen en el centro de la base y mirando al sur;
#   - el de un recorte: una caja adentro del nodo "objetos", para usar suelto algo que se modeló con todo lo demás;
#   - o la ruta de una escena. La raíz puede tener los métodos que quiera de estos: aparecer(animar: bool), terminar(motivo: String), pausa(si: bool),
#     con la señal termino. Lo que no tenga, lo hace éste: sube del suelo, y se hunde.
# Con "obra", las del primer grupo se arman y se caen pieza por pieza: son un Casa3D cada una (casa3d.gd).
#
# Cada vez que cambia la cantidad de casas (una cada seis personas) el juego muda TODAS de lugar: en tres partidas de mil segundos no quedó ni una de
# las 2.000. Con todas armándose de cero, un pueblo parecería siempre en obra. Así que acá se emparejan (_emparejar): cada casa que se va es la que llega más
# cerca, del mismo tamaño y de la misma gente, y sigue siendo la misma casa: se desarma y se arma al lado, en un par de segundos. Sólo la que sobra cuenta algo:
# es nueva, y se construye; o quedó abandonada, y se cae. Y sólo si el pueblo creció o se achicó de verdad: los hay que van y vienen de cuatro a cinco casas
# cada pocos segundos (_hubo). Si la mayoría pasa a ser de otra gente el pueblo sigue siendo el mismo (ser_de): se muda sólo lo que es de la mayoría.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name Pueblo3D
extends Reino

## Se terminó de ver cómo se vaciaba: se puede borrar.
signal se_fue
## Un golpe pesado de una casa que se construye o se cae, para el sonido: ver Casa3D.golpe.
signal golpe(lugar: Vector3, fuerza: float, material: String)

enum { CASA = 1, PLANTA, CULTIVO, BANDERA }      # LUGAR_TIPO
const GIROS := {1: 0.0, 2: -15.0, 3: -60.0, 4: -100.0}      # para dónde mira la puerta, según el último número del código: en las diez razas, igual
const FONDO := 0.32              # el dato es el medio de la base del dibujo: el centro de la casa queda más atrás
const ESQUINA := Vector2(12.5, 10.5) / 32.0      # y el de un cultivo es su esquina, de un dibujo de 25 x 21 píxeles
const SUBE := 1.2                # segundos
const BAJA := 1.0
const A_LOS := 12.0              # si una pieza no avisa que terminó de irse, se saca igual
const RETRASO := 0.5             # segundos: las casas no se mudan todas en el mismo instante
const LIBRE := 0.55              # y la que llega espera a que se haya desarmado esta parte de la que estaba en su lugar
const DE_VERDAD := 150.0         # segundos de juego, medio año: si en ese tiempo ya hubo tantas casas, no hay ninguna nueva; si ya hubo tan pocas, ninguna abandonada
const RUINAS := 2                # que se estén cayendo a la vez en un pueblo que sigue vivo
const SE_ESTAN_YENDO := 40       # más que éstas no: a toda velocidad cambia varias veces por segundo
const ENTRA := 0.34            # el radio de un adorno
const AIRE := 0.10             # lo que el mástil deja a cada lado, por las piedras de su pie
const AIRE_PLANTA := 0.18
const CAPAS := [0.10, 0.45, 99.0]      # una casa ocupa lugar en dos alturas: abajo, con sus escalones, su tapia y su leñera, y la del techo
const SE_CORRE := 0.20         # y cuánto se aparta una casa, como mucho
const SE_NOTA := 0.03          # si apartadas todavía se pisan más que esto, en ese lugar va otra pieza
const REPETIR := 0.10          # y cuánto tienen que dejar de pisarse para que valga la pena repetir una en el mismo pueblo
const PLANTA_SE_CORRE := 0.35  # una planta propia que cae en una casa sale por el lado más cercano; más lejos que esto, no se dibuja

@export var piezas: PackedScene
@export var piezas_lejos: PackedScene
## Código de TOWNBULD -> pieza, o varias separadas por comas, para que un pueblo no repita siempre la misma casa. El primer número es el tamaño (1 a 3) y el segundo, para dónde mira (1 a 4): el giro lo pone el juego.
@export var casas: Dictionary[int, String] = {}
@export var cultivo := ""
@export var talla_cultivo := 1.0
@export var mastil := ""
## La tela, que nace en el mástil y crece hacia +X; y a qué altura va.
@export var bandera: PackedScene
@export var alto_bandera := 1.62
## Lo que no está en el 2D y llena los lugares libres: un pozo, un carro. Uno de cada uno, si entra.
@export var adornos: PackedStringArray = []
## Qué crece en los lugares de planta: piezas (una palmera, maíz) o árboles del monte, por su nombre en Vegetacion.COSAS (abeto, abedul). Se reparten por
## el lugar. Vacío: el árbol que ese dibujo tiene en el mapa.
@export var plantas: PackedStringArray = []
## Pieza -> su caja adentro del nodo "objetos" de piezas.
@export var recortes: Dictionary[String, AABB] = {}
## Pieza -> dónde tiene la boca de la chimenea.
@export var humos: Dictionary[String, Vector3] = {}
@export var talla := 1.0
## Cómo se arman y se caen sus piezas: "res://arte/normandos/pueblo_piezas", sin la terminación (arte/armado/casas.py). Sin esto suben del suelo y se hunden.
@export var obra := ""

## race_id -> su Pueblo3D, de donde salen las casas de esa gente en un pueblo mezclado. La que no está usa las de la mayoría.
var catalogos := {}
## La hora del juego, en segundos a velocidad normal. Se pone antes de poner().
var hora := 0.0
## race_id de la mayoría: de esa gente son la bandera, las huertas, las plantas y los adornos. La cambia ser_de().
var raza := 0

var _puestas := {}               # clave del lugar -> {nodo, sube: segundos o -1, falta: los que espera antes, alto, humo, tipo, raza, tamano, lugar}
var _se_van: Array[Dictionary] = []      # {nodo, hace, listo, sola: si se mueve por su cuenta, cae: si es una casa que se viene abajo}
## Hubo un poner() y los árboles del monte que van entre las casas todavía no se corrieron: ver Mapa3DVegetacion.acomodar().
var cambio := false

var _quieto := false             # se miró pieza por pieza y ninguna se mueve: vale hasta que se ponga, se saque o se mude algo
var _en_pausa := false
var _motivo := ""
var _hubo: Array[Vector2] = []           # (hasta qué hora, cuántas casas): lo de los últimos DE_VERDAD segundos
var _se_ve := true

static var _mallas := {}         # "ruta de piezas:pieza" -> [cerca, lejos]


func _init() -> void:
	Nivel3D.cambio.connect(func(_nivel: int) -> void: _echar_humo())      # en cada uno humean más o menos chimeneas


# ---------- lo que le dicen

## La mayoría pasó a ser de otra gente. El pueblo sigue siendo el mismo, y lo que ya está puesto no cambia: el próximo poner() deja las casas que siguen, y muda
## lo que era de los otros.
func ser_de(otra: Pueblo3D, cual: int) -> void:
	raza = cual
	for p: Dictionary in get_property_list():
		if p.usage & PROPERTY_USAGE_SCRIPT_VARIABLE and p.usage & PROPERTY_USAGE_STORAGE and p.name != "reino":      # todo lo que se elige en la escena
			set(p.name, otra.get(p.name))


## Lo que hay en el pueblo ahora, en filas de Simulacion.lugares(); "esquina" es x1, y1. Lo que sigue igual no se toca: lo nuevo aparece y lo que ya no
## está se va. Sin "animar", de una: es lo que se ve por primera vez, o en la niebla. "fundado": el pueblo es nuevo, y todo se construye.
func poner(lugares: PackedInt32Array, esquina: Vector2i, animar: bool, fundado := false) -> void:
	_quieto = false
	var hay := {}
	var vienen: Array[Dictionary] = []
	var son := 0                     # casas
	for i in range(0, lugares.size(), Simulacion.LUGAR_CAMPOS):
		var tipo := lugares[i + Simulacion.LUGAR_TIPO]
		var px := Vector2i(lugares[i + Simulacion.LUGAR_X], lugares[i + Simulacion.LUGAR_Y]) - esquina * 32
		var codigo := lugares[i + Simulacion.LUGAR_CODIGO]
		var suya := lugares[i + Simulacion.LUGAR_RAZA]
		if tipo != CASA or catalogos and not catalogos.has(suya):      # lo que no es de nadie en particular es de la mayoría
			suya = raza
		var clave := "%d_%d_%d_%d" % [tipo, suya * 100 + codigo, px.x, px.y]
		hay[clave] = true
		son += int(tipo == CASA)
		if _puestas.has(clave):
			continue
		var v := {"clave": clave, "tipo": tipo, "px": px, "raza": suya, "tamano": codigo / 10, "lugar": Vector2(px) / 32.0 - Vector2.ONE * 2.0, "giro": 0.0, "de": self, "era": ""}
		match tipo:
			PLANTA:
				v.pieza = planta_de(lugares[i + Simulacion.LUGAR_X], lugares[i + Simulacion.LUGAR_Y])
				if v.pieza == "" or Vegetacion.COSAS.has(v.pieza):
					continue                 # un árbol: lo pone mapa3d_vegetacion.gd
				v.giro = float(hash(px) % 360)
			CASA:
				v.de = catalogos.get(suya, self)
				v.cuales = v.de.casas.get(codigo, "").split(",")
				v.lugar.y -= FONDO
				v.giro = GIROS.get(codigo % 10, 0.0)
			CULTIVO:
				v.pieza = cultivo
				v.lugar += ESQUINA
			BANDERA: v.pieza = mastil
		vienen.append(v)
	var se_van := _puestas.keys().filter(func(k: String) -> bool: return not hay.has(k) and not k.begins_with("adorno"))
	_emparejar(vienen, se_van)
	_elegir_piezas(vienen, se_van)
	_separar_casas(vienen, se_van)
	# cuántas son nuevas de verdad, y cuántas quedaron abandonadas
	var hubo := _cuantas_hubo()
	var nuevas := son if fundado else maxi(son - hubo.y, 0)
	var solas := maxi(hubo.x - son, 0)
	_hubo.append(Vector2(hora, son))
	var siguen := vienen.map(func(v: Dictionary) -> String: return v.era)
	var cuando := {}                 # la que se va -> cuándo empieza
	for clave: String in se_van:
		var v: Dictionary = _puestas[clave]
		cuando[clave] = RETRASO * fposmod(v.lugar.x * 0.31 + v.lugar.y * 0.23, 1.0)      # según el lugar: el pueblo se muda como una ola, no de un golpe
	var libre := {}                  # y dónde estaba, para el que llega
	for clave: String in se_van:
		libre[clave] = _puestas[clave].lugar
		var abandonada: bool = solas > 0 and clave.begins_with("%d_" % CASA) and not siguen.has(clave) \
				and _se_van.filter(func(q: Dictionary) -> bool: return q.get("cae", false)).size() < RUINAS
		solas -= int(abandonada)
		_sacar(clave, animar, "vacio" if abandonada else "mudanza", 0.0 if abandonada else cuando[clave])
	for v in vienen:
		var es_nueva: bool = fundado or v.tipo == CASA and v.era == "" and nuevas > 0
		nuevas -= int(es_nueva and v.tipo == CASA)
		var espera := 0.0
		for clave: String in libre:
			if v.lugar.distance_to(libre[clave]) < 1.05 or clave == v.era:
				espera = maxf(espera, cuando[clave] + LIBRE)
		if fundado and v.tipo != CASA:
			espera = 1.5 if v.tipo == BANDERA else 2.5      # primero la casa
		_agregar(v.clave, v.pieza, v.lugar, v.giro, animar, v.de, es_nueva, espera, v)
		if v.has("va") and _puestas.has(v.clave):
			_correr(_puestas[v.clave], v.va)
	_correr_plantas()
	_correr_mastil(lugares, esquina, animar)
	_adornar(lugares, esquina, animar, fundado)
	_echar_humo()
	cambio = true


## Qué planta va en ese lugar, en píxeles del mapa. "" = la del terreno.
func planta_de(x: int, y: int) -> String:
	return plantas[hash(Vector2i(x, y)) % plantas.size()] if plantas else ""


## x, z (en casilleros) y radio de lo que ocupa cada casa, huerta y bandera de esas filas de Simulacion.lugares(), con lo que sobresale: escalones,
## leña y cercos. Es para que no crezca una planta atravesada (mapa3d_vegetacion.gd).
static func lo_que_tapa(lugares: PackedInt32Array) -> PackedFloat32Array:
	var r := PackedFloat32Array()
	for i in range(0, lugares.size(), Simulacion.LUGAR_CAMPOS):
		var x := lugares[i + Simulacion.LUGAR_X] / 32.0
		var z := lugares[i + Simulacion.LUGAR_Y] / 32.0
		match lugares[i + Simulacion.LUGAR_TIPO]:
			CASA: r.append_array([x, z - FONDO, 0.80])
			CULTIVO: r.append_array([x + ESQUINA.x, z + ESQUINA.y, 0.62])
			BANDERA: r.append_array([x, z, 0.12])
	return r


## El pueblo ya no existe: se quedó sin gente. Al final, se_fue.
func despedir(motivo: String) -> void:
	_motivo = motivo
	var k := 0
	for clave: String in _puestas.keys():      # primero las casas; lo demás, detrás
		var casa := clave.begins_with("%d_" % CASA)
		_sacar(clave, true, motivo, 0.0 if casa else 0.35 + 0.22 * k)
		k += int(not casa)


## Construyeron encima de lo que se está cayendo: se va enseguida.
func apurar() -> void:
	for v in _se_van:
		if v.nodo.has_method("apurar"):
			v.nodo.call("apurar")


## Si el jugador lo está viendo, o sólo se acuerda de él: en la niebla no se levanta polvo.
func a_la_vista(si: bool) -> void:
	if si == _se_ve:
		return
	_se_ve = si
	for v: Dictionary in _puestas.values() + _se_van:
		if v.nodo is Casa3D:
			v.nodo.a_la_vista(si)


func poner_pausa(si: bool) -> void:
	_en_pausa = si
	for v: Dictionary in _puestas.values() + _se_van:
		if v.nodo.has_method("pausa"):
			v.nodo.call("pausa", si)


## Si hay algo creciendo o yéndose, y hay que llamar a mover() en cada cuadro.
func se_mueve() -> bool:
	if _quieto:
		return false
	_quieto = _se_van.is_empty() and not _puestas.values().any(func(v: Dictionary) -> bool: return v.sube >= 0.0 or v.nodo is Casa3D and v.nodo.se_mueve)
	return not _quieto


func mover(delta: float) -> void:
	if _en_pausa:
		return
	var en_pie := false
	for v: Dictionary in _puestas.values():
		if v.nodo is Casa3D:
			if v.nodo.se_mueve:
				v.nodo.mover(delta)
				en_pie = en_pie or not v.nodo.se_mueve
		elif v.sube >= 0.0:
			v.sube += maxf(delta - v.falta, 0.0)
			v.falta = maxf(v.falta - delta, 0.0)
			var f := minf(v.sube / SUBE, 1.0)
			v.nodo.position.y = -v.alto * pow(1.0 - f, 2.0)
			if f >= 1.0:
				v.sube = -1.0
	if en_pie:
		_echar_humo(true)
	for v in _se_van:
		v.hace += maxf(delta - v.falta, 0.0)
		v.falta = maxf(v.falta - delta, 0.0)
		if v.nodo is Casa3D and v.nodo.se_mueve:
			v.nodo.mover(delta)
		if v.sola:
			v.listo = v.listo or v.hace > A_LOS
		else:
			v.nodo.position.y = -v.alto * pow(minf(v.hace / BAJA, 1.0), 2.0)
			v.listo = v.hace >= BAJA
		if v.listo:
			v.nodo.queue_free()
	_se_van = _se_van.filter(func(v: Dictionary) -> bool: return not v.listo)
	if _motivo and _se_van.is_empty():
		se_fue.emit()


# ---------- las piezas

# De quién es cada lugar nuevo: la casa que se va que mejor le queda, por gente, por tamaño y por cercanía. Las que sobran, de un lado o del otro, quedan solas.
func _emparejar(vienen: Array[Dictionary], se_van: Array) -> void:
	var pares: Array[Vector3] = []             # cuánto les cuesta, y cuáles son
	for i in vienen.size():
		for k in se_van.size():
			var a: Dictionary = vienen[i]
			var b: Dictionary = _puestas[se_van[k]]
			if a.tipo == b.tipo:
				pares.append(Vector3((20.0 if a.raza != b.raza else 0.0) + (10.0 if a.tamano != b.tamano else 0.0) + a.lugar.distance_to(b.lugar), i, k))
	pares.sort()
	var ya := {}
	for q in pares:
		if vienen[int(q.y)].era == "" and not ya.has(int(q.z)):
			vienen[int(q.y)].era = se_van[int(q.z)]
			ya[int(q.z)] = true


# Qué casa va en cada lugar. La que se muda sigue siendo la misma; para las demás, la que menos se repite en este pueblo: así no se ven tres iguales
# juntas. Entre las que empatan, según el lugar
func _elegir_piezas(vienen: Array[Dictionary], se_van: Array) -> void:
	var veces := {}
	for clave: String in _puestas:
		if not clave in se_van:
			var p: String = _puestas[clave].nodo.get_meta("pieza")
			veces[p] = veces.get(p, 0) + 1
	for v in vienen:
		if v.tipo == CASA and v.era:
			var suya: String = _puestas[v.era].nodo.get_meta("pieza")
			if suya in v.cuales:
				v.pieza = suya
				veces[suya] = veces.get(suya, 0) + 1
	for v in vienen:
		if not v.has("pieza"):
			v.pieza = ""
			for k in v.cuales.size():
				var esta: String = v.cuales[(v.px.x * 7 + v.px.y * 13 + k) % v.cuales.size()]
				if v.pieza == "" or veces.get(esta, 0) < veces.get(v.pieza, 0):
					v.pieza = esta
			veces[v.pieza] = veces.get(v.pieza, 0) + 1


# Entre cuántas casas y cuántas tuvo en el último medio año
func _cuantas_hubo() -> Vector2i:
	if _hubo.is_empty():                   # recién se lo ve: ni nuevas ni abandonadas
		return Vector2i(0, 999)
	_hubo[-1].x = hora                     # la cuenta de antes valió hasta ahora
	while _hubo[0].x < hora - DE_VERDAD:
		_hubo.pop_front()
	var r := Vector2i(999, 0)
	for v in _hubo:
		r = Vector2i(mini(r.x, int(v.y)), maxi(r.y, int(v.y)))
	return r


func _agregar(clave: String, pieza: String, donde: Vector2, giro: float, animar: bool, de: Pueblo3D = self, nueva := false, espera := 0.0, mas := {}) -> void:
	var n := de._pieza(pieza)
	if n == null:
		push_error(scene_file_path, ": no hay pieza para ", clave, " («", pieza, "»)")
		return
	n.name = clave
	n.set_meta("pieza", pieza)
	n.position = Vector3(donde.x, 0, donde.y)
	n.rotation_degrees.y = giro
	add_child(n)
	if pieza == cultivo:
		n.scale *= talla_cultivo
	if clave.begins_with("%d_" % BANDERA) and bandera:
		var tela: Node3D = bandera.instantiate()
		tela.name = "tela"
		tela.position.y = alto_bandera
		n.add_child(tela)
	pintar(n)
	_quieto = false
	var v := {"nodo": n, "sube": -1.0, "falta": 0.0, "alto": _alto(n), "humo": de.humos.get(pieza), "tipo": mas.get("tipo", 0), "raza": mas.get("raza", 0), "tamano": mas.get("tamano", 0), "lugar": donde}
	_puestas[clave] = v
	if n is Casa3D:
		n.golpe.connect(golpe.emit)
		n.a_la_vista(_se_ve)
	if "nueva" in n:
		n.set("nueva", nueva)
	if "espera" in n:
		n.set("espera", espera)
	if n.has_method("aparecer"):
		n.call("aparecer", animar)
	elif animar:
		v.sube = 0.0
		v.falta = espera
		n.position.y = -v.alto
	if _en_pausa and n.has_method("pausa"):
		n.call("pausa", true)


func _sacar(clave: String, animar: bool, motivo: String, espera := 0.0) -> void:
	_quieto = false
	var v: Dictionary = _puestas[clave]
	_puestas.erase(clave)
	if not animar:
		remove_child(v.nodo)             # puede volver a haber una igual, ahí mismo
		v.nodo.queue_free()
		return
	v.nodo.name = "se_va_" + clave
	if v.nodo.has_node("Humo"):              # el humo que ya salió se termina de ir solo
		v.nodo.get_node("Humo").emitting = false
	_se_va(v, motivo, espera)


func _se_va(v: Dictionary, motivo: String, espera: float) -> void:
	var sola: bool = v.nodo.has_method("terminar")
	v.merge({"hace": 0.0 if sola else BAJA * sqrt(clampf(-v.nodo.position.y / v.alto, 0.0, 1.0)), "listo": false, "sola": sola, "cae": motivo == "vacio" and v.tipo == CASA,
			"falta": espera if motivo == "mudanza" and not sola else 0.0}, true)      # la que estaba subiendo se hunde desde donde iba
	_se_van.append(v)
	for k in _se_van.size() - SE_ESTAN_YENDO:
		_se_van[k].listo = true
	if v.sola:
		if "espera" in v.nodo:
			v.nodo.set("espera", espera)
		if v.nodo is Casa3D and _motivo == "":     # el pueblo sigue: que la ruina no estorbe
			v.nodo.prisa = clampf(Edificio3D.ritmo, 1.25, 4.0)
		if v.nodo.has_signal("termino"):
			v.nodo.connect("termino", func() -> void: v.listo = true, CONNECT_ONE_SHOT)
		v.nodo.call("terminar", motivo)


static func _alto(n: Node3D) -> float:
	var t := 0.3
	for m: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		t = maxf(t, m.get_aabb().end.y)
	return t


# Una pieza lista para poner: la de cerca y la de lejos, o la escena que diga
func _pieza(pieza: String) -> Node3D:
	if pieza.begins_with("res://"):
		return (load(pieza) as PackedScene).instantiate()
	var dos := _mallas_de(pieza)
	if dos.is_empty():
		return null
	var n: Node3D = Casa3D.new() if _obra().has("piezas") and _obra().piezas.has(pieza) else Node3D.new()
	if n is Casa3D:
		n.pieza = pieza
		n._d = _obra()
		n._j = n._d.piezas[pieza]
	n.scale = Vector3.ONE * talla
	var cerca := MeshInstance3D.new()
	cerca.name = "cerca"
	cerca.mesh = dos[0]
	n.add_child(cerca)
	if dos[1]:
		var lejos := MeshInstance3D.new()
		lejos.name = "lejos"
		lejos.mesh = dos[1]
		Nivel3D.alcance(lejos, "modelo_de_cerca", distancia_lejos)
		n.add_child(lejos)
		cerca.visibility_parent = NodePath("../lejos")
	return n


func _obra() -> Dictionary:
	return Casa3D.preparar(obra) if obra else {}


## Una vez, al empezar la partida: que la primera casa que se construye no dé un tirón.
func preparar() -> void:
	_obra()
	for p: String in _obra().get("piezas", {}):
		_capas(self, p)              # y de paso, sus mallas


## Casas a medio hacer y una que se cae, de cerca y de lejos, quietas: todo lo que la placa todavía no dibujó de un pueblo que cambia. El juego las dibuja unos
## cuadros bajo tierra (entidades3d.gd). Al importar, Godot guarda unas mallas más apretadas que otras, y para la placa son otra cosa: va una de cada clase.
## Vacío si no se arman por piezas.
func ensayar() -> Array[Node3D]:
	var r: Array[Node3D] = []
	var ya := {}
	for pieza: String in _obra().get("piezas", {}):
		var clase := (_mallas_de(pieza) + [_obra().adentro.get(pieza)]).map(func(m: Mesh) -> Array: return range(m.get_surface_count()).map(func(k: int) -> int: return m.surface_get_format(k)) if m else [])
		if ya.has(clase):
			continue
		ya[clase] = true
		for de_cerca: bool in [true, false]:
			var n: Casa3D = _pieza(pieza)
			if de_cerca:
				n.get_node("lejos").visibility_range_begin = 1000.0      # está lejos: que se dibuje también la de cerca
			n.aparecer(true)
			n.ensayar(r.is_empty())
			r.append(n)
	return r


func _mallas_de(pieza: String) -> Array:
	if piezas == null:
		return []
	var clave := piezas.resource_path + ":" + pieza
	if not _mallas.has(clave):
		var dos := []
		for de: PackedScene in [piezas, piezas_lejos]:
			dos.append(_sacar_malla(de, pieza) if de else null)
		_mallas[clave] = dos if dos[0] else []
	return _mallas[clave]


func _sacar_malla(de: PackedScene, pieza: String) -> Mesh:
	var escena := de.instantiate()
	var n := escena.find_child("objetos" if recortes.has(pieza) else pieza, true, false) as MeshInstance3D
	var m: Mesh = null
	if n:
		m = _recortar(n.mesh, recortes[pieza]) if recortes.has(pieza) else n.mesh
	escena.free()
	return m


# Los triángulos que tienen el medio adentro de la caja, corridos para que el centro de su base quede en el origen
static func _recortar(malla: Mesh, caja: AABB) -> Mesh:
	var r := ArrayMesh.new()
	var origen := Vector3(caja.get_center().x, 0, caja.get_center().z)
	for s in malla.get_surface_count():
		var a := malla.surface_get_arrays(s)
		var puntos: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var caras: PackedInt32Array = a[Mesh.ARRAY_INDEX]
		var quedan := PackedInt32Array()
		var nuevo := {}              # vértice de antes -> el suyo
		for k in range(0, caras.size(), 3):
			if caja.has_point((puntos[caras[k]] + puntos[caras[k + 1]] + puntos[caras[k + 2]]) / 3.0):
				for j in 3:
					if not nuevo.has(caras[k + j]):
						nuevo[caras[k + j]] = nuevo.size()
					quedan.append(nuevo[caras[k + j]])
		if quedan.is_empty():
			continue
		var b := []
		b.resize(Mesh.ARRAY_MAX)
		for tipo in Mesh.ARRAY_MAX:
			if a[tipo] == null or tipo == Mesh.ARRAY_INDEX:
				continue
			var por_punto: int = a[tipo].size() / puntos.size()
			var lista: Variant = a[tipo].duplicate()
			lista.resize(nuevo.size() * por_punto)
			for v: int in nuevo:
				for j in por_punto:
					lista[nuevo[v] * por_punto + j] = a[tipo][v * por_punto + j]
			if tipo == Mesh.ARRAY_VERTEX:
				for k in lista.size():
					lista[k] -= origen
			b[tipo] = lista
		b[Mesh.ARRAY_INDEX] = quedan
		r.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, b)
		r.surface_set_material(r.get_surface_count() - 1, malla.surface_get_material(s))
	return r if r.get_surface_count() else null


# ---------- lo que en el 2D se tapa y acá se metería una cosa en otra. Los nodos quedan donde dice el juego: lo que se corre es lo de adentro.
# arte/normandos/revisar_pueblos.py hace las mismas cuentas con las 78 distribuciones

func _correr(v: Dictionary, cuanto: Vector2) -> void:
	var n: Node3D = v.nodo
	var mas: Vector2 = (cuanto - v.get("corrido", Vector2.ZERO)).rotated(n.rotation.y) / n.scale.x
	v["corrido"] = cuanto
	for h: Node in n.get_children():
		if h is Node3D:
			h.position += Vector3(mas.x, 0, mas.y)
	if n is Casa3D:
		n.correr(Vector3(mas.x, 0, mas.y))


# Las casas que se pisan se apartan un poco, cada una la mitad. La que ya estaba no se mueve: se aparta la nueva. Donde ni así entran, va otra pieza del mismo
# tamaño. Deja en "va" de cada una cuánto se corre
func _separar_casas(vienen: Array[Dictionary], se_van: Array) -> void:
	var casas: Array[Dictionary] = []
	for clave: String in _puestas:
		if _puestas[clave].tipo == CASA and not clave in se_van:
			var v: Dictionary = _puestas[clave]
			var c := {"nueva": false, "va": v.corrido, "raza": v.raza, "pieza": v.nodo.get_meta("pieza")}
			_ocupa(c, _capas(catalogos.get(v.raza, self), c.pieza), v.lugar, v.nodo.rotation.y, v.nodo.scale.x)
			casas.append(c)
	for v in vienen:
		if v.tipo == CASA:
			var c := {"nueva": true, "va": Vector2.ZERO, "raza": v.raza, "pieza": v.pieza, "v": v}
			_ocupa(c, _capas(v.de, v.pieza), v.lugar, deg_to_rad(v.giro), v.de.talla)
			casas.append(c)
	Casas.apartar(casas, Casas.vecinas(casas), SE_CORRE)      # las cuentas, en frente3d/puente/src/casas.cpp
	for vez in 6:                      # la peor, la que se pueda arreglar
		var vecinas := Casas.vecinas(casas)
		var pisan := Casas.empujes(casas, vecinas)
		var pares := []
		for k in pisan.size():
			var a := casas[vecinas[2 * k]]
			var b := casas[vecinas[2 * k + 1]]
			if (a.nueva or b.nueva) and pisan[k] > SE_NOTA:
				pares.append([a, b, pisan[k]])
		pares.sort_custom(func(p: Array, q: Array) -> bool: return p[2] > q[2])
		if not pares.any(func(p: Array) -> bool: return _otra_pieza(p, casas)):
			break
	for c in casas:
		if c.nueva:
			c.v.pieza = c.pieza
			c.v.va = c.va


# Prueba en cada una de esas dos las demás piezas de su código, y deja la que mejor entra entre sus vecinas. Si ninguna entra mejor, false
func _otra_pieza(par: Array, casas: Array[Dictionary]) -> bool:
	var cerca: Array[Dictionary] = []      # las que se tocan con alguna de las dos, y las que se tocan con ésas
	for c in casas:
		if c.d.distance_to(par[0].d) < 2.4 or c.d.distance_to(par[1].d) < 2.4:
			cerca.append(c)
	var pares := Casas.vecinas(cerca)
	var eran := cerca.map(func(c: Dictionary) -> Vector2: return c.va)
	var habia := Casas.encima(cerca, pares)
	var mejor := 0.01                  # cuánto tiene que ganarse, por lo menos
	var gano := {}
	for c: Dictionary in par.slice(0, 2):
		if not c.nueva:
			continue
		var era := {"pieza": c.pieza, "c": c.c, "m": c.m}
		var probadas := [c.pieza]
		var repetida := func(cual: String) -> float: return REPETIR if casas.any(func(q: Dictionary) -> bool: return q != c and q.raza == c.raza and q.pieza == cual) else 0.0
		var sobraba: float = repetida.call(c.pieza)
		for otra: String in c.v.cuales:
			if otra in probadas:
				continue
			probadas.append(otra)
			_ocupa(c, _capas(c.v.de, otra), c.v.lugar, deg_to_rad(c.v.giro), c.v.de.talla)
			c.pieza = otra
			for q in cerca:
				if q.nueva:
					q.va = Vector2.ZERO
			Casas.apartar(cerca, pares, SE_CORRE)
			var menos := habia - Casas.encima(cerca, pares)
			var gana: float = menos + sobraba - repetida.call(otra)
			if menos > 0.01 and gana > mejor:
				mejor = gana
				gano = {"casa": c, "pieza": otra, "c": c.c, "m": c.m, "van": cerca.map(func(q: Dictionary) -> Vector2: return q.va)}
		c.merge(era, true)
	var van: Array = gano.van if gano else eran
	for k in cerca.size():
		cerca[k].va = van[k]
	if gano:
		gano.casa.merge({"pieza": gano.pieza, "c": gano.c, "m": gano.m}, true)
	return not gano.is_empty()


# El lugar que ocupa una casa: en cada altura, el centro y la mitad de su planta, y para dónde mira
static func _ocupa(c: Dictionary, capas: Array, donde: Vector2, giro: float, talla_: float) -> void:
	c.d = donde
	c.x = Vector2.RIGHT.rotated(-giro)
	c.z = Vector2.DOWN.rotated(-giro)
	c.c = capas.map(func(r: Rect2) -> Vector2: return donde + (r.get_center() * talla_).rotated(-giro))
	c.m = capas.map(func(r: Rect2) -> Vector2: return r.size * talla_ / 2.0)


# La planta de una pieza en cada altura, en sus ejes: [abajo, a la altura del techo]. Lo que está tirado en el suelo no cuenta. Las cuentas quedan anotadas en la malla,
# y no en una lista de acá: las de los árboles son otras en cada partida, y la lista las guardaba a todas
static func _capas(de: Pueblo3D, pieza: String) -> Array:
	var dos: Array = [] if pieza.begins_with("res://") else de._mallas_de(pieza)
	return [Rect2(), Rect2()] if dos.is_empty() else _capas_de(dos[1] if dos[1] else dos[0])


static func _capas_de(malla: Mesh) -> Array:
	if not malla.has_meta("plantas"):
		malla.set_meta("plantas", Casas.plantas(malla.get_faces(), CAPAS))
	return malla.get_meta("plantas")


# La planta de una casa a la altura del techo, en sus ejes
static func _techo(n: Node3D) -> Rect2:
	var m: MeshInstance3D = n.get_node_or_null("lejos") if n.has_node("lejos") else n.find_children("*", "MeshInstance3D", true, false).front()
	return _capas_de(m.mesh)[1] if m else Rect2()


# Dónde está una casa o una huerta, para dónde mira, su tamaño y su planta en cada altura
static func _paredes_de(v: Dictionary) -> Array:
	var n: Node3D = v.nodo
	var m: MeshInstance3D = n.get_node_or_null("lejos") if n.has_node("lejos") else n.find_children("*", "MeshInstance3D", true, false).front()
	return [v.lugar + v.get("corrido", Vector2.ZERO), n.rotation.y, n.scale.x, _capas_de(m.mesh).filter(func(r: Rect2) -> bool: return r.has_area()) if m else [], v.tipo]


# A cuánto está un punto del pueblo de la más cercana de esas paredes; negativo, adentro
static func _a_la_pared(c: Vector2, de: Array) -> float:
	var menos := INF
	var l: Vector2 = (c - de[0]).rotated(de[1]) / de[2]
	for r: Rect2 in de[3]:
		var fuera := Vector2(maxf(r.position.x - l.x, l.x - r.end.x), maxf(r.position.y - l.y, l.y - r.end.y))
		menos = minf(menos, (fuera.max(Vector2.ZERO).length() if maxf(fuera.x, fuera.y) > 0.0 else maxf(fuera.x, fuera.y)) * de[2])
	return menos


## Cuánto hay que correr una planta que cae en ese punto del pueblo para que no quede adentro de una casa: sale por el lado más cercano. INF si no tiene por
## dónde, y entonces no se dibuja. ancho: lo que necesita alrededor, abajo. primero: si ya estaba corrida y sigue libre, ahí se queda. arbol: es de los que
## planta mapa3d_vegetacion.gd, que llega con la bandera y los adornos ya puestos: que tampoco caiga ahí.
func donde_entra(lugar: Vector2, ancho: float, primero := Vector2.INF, arbol := false) -> Vector2:
	var estorban := []
	var puntos: Array[Vector3] = []        # x, z y a cuánto hay que estar
	for q: Dictionary in _puestas.values():
		if (q.tipo == CASA or q.tipo == CULTIVO) and q.lugar.distance_to(lugar) < 1.6:
			estorban.append(_paredes_de(q))
		elif arbol and q.tipo == BANDERA:
			var palo: Vector2 = q.lugar + q.get("corrido", Vector2.ZERO)
			puntos.append(Vector3(palo.x, palo.y, AIRE_PLANTA))
		elif arbol and q.tipo == 0:
			puntos.append(Vector3(q.lugar.x, q.lugar.y, ENTRA + ancho))
	for d: Vector2 in ([primero] if primero != Vector2.INF else []) + Array(_por_cercania()):
		if d.length() > PLANTA_SE_CORRE:
			break
		var c := lugar + d
		if d != Vector2.ZERO and (maxf(absf(c.x), absf(c.y)) >= 2.05 or puntos.any(func(p: Vector3) -> bool: return Vector2(p.x, p.y).distance_to(c) < p.z)):
			continue
		if estorban.all(func(q: Array) -> bool: return d == Vector2.ZERO and q[4] == CULTIVO or _a_la_pared(c, q) > ancho):
			return d
	return Vector2.INF


# Una planta propia (un ciprés, una palmera) que cae en una casa
func _correr_plantas() -> void:
	for clave: String in _puestas:
		var v: Dictionary = _puestas[clave]
		if v.tipo != PLANTA:
			continue
		var va := donde_entra(v.lugar, _al_pie(v.nodo), v.corrido if v.has("corrido") and v.nodo.visible else Vector2.INF)
		v.nodo.visible = va != Vector2.INF
		_correr(v, va if v.nodo.visible else Vector2.ZERO)


# Lo que una planta necesita alrededor, abajo: poco una palmera, que es un tronco, y más un ciprés
static func _al_pie(n: Node3D) -> float:
	return al_pie(n.find_children("*", "MeshInstance3D", true, false).front().mesh) * n.scale.x


static func al_pie(malla: Mesh) -> float:
	var r := _capas_de(malla)[0] as Rect2
	return 0.35 * minf(r.size.x, r.size.y)


# En el 2D la bandera se dibuja siempre en el mismo lugar, y en la mitad de los pueblos cae sobre una casa o una huerta. El nodo queda ahí; adentro, el palo
# y la tela van al lugar libre más cercano. La tela, que vuela al este, tampoco corta una casa alta.
func _correr_mastil(lugares: PackedInt32Array, esquina: Vector2i, animar: bool) -> void:
	var cajas := []                    # nodo, su planta y su alto
	var palos: PackedStringArray = []
	for clave: String in _puestas:
		var n: Node3D = _puestas[clave].nodo
		if clave.begins_with("%d_" % BANDERA):
			palos.append(clave)
		elif not clave.begins_with("adorno") and not clave.begins_with("%d_" % PLANTA):      # de las plantas se cuida abajo
			var c := _caja(n)
			cajas.append([n, Rect2(c.position.x, c.position.z, c.size.x, c.size.z), c.end.y, _puestas[clave].get("corrido", Vector2.ZERO)])
	var plantas: PackedVector2Array = []
	for clave: String in _puestas:         # las que se corrieron
		if _puestas[clave].tipo == PLANTA and _puestas[clave].nodo.visible:
			plantas.append(_puestas[clave].lugar + _puestas[clave].corrido)
	for i in range(0, lugares.size(), Simulacion.LUGAR_CAMPOS):
		if lugares[i + Simulacion.LUGAR_TIPO] == PLANTA:
			plantas.append(Vector2(lugares[i + Simulacion.LUGAR_X], lugares[i + Simulacion.LUGAR_Y]) / 32.0 - Vector2(esquina) - Vector2.ONE * 2.0)
	for clave in palos:
		var v: Dictionary = _puestas[clave]
		var n: Node3D = v.nodo
		var tela := _caja(n.get_node("tela")) if n.has_node("tela") else AABB()
		var va := Vector2.ZERO
		for d: Vector2 in _por_cercania():
			var c := Vector2(n.position.x, n.position.z) + d
			if maxf(absf(c.x), absf(c.y)) < 1.95 and _mastil_libre(c, cajas, plantas, tela):
				va = d
				break
		if v.get("corrido") == va:
			continue
		if animar and v.has("corrido"):           # ya estaba plantado: ése se va, y sale en el lugar nuevo
			_puestas.erase(clave)
			_agregar(clave, n.get_meta("pieza"), v.lugar, 0.0, false, self, false, 0.0, v)      # uno igual, que se va; el nodo sigue siendo el que era
			var viejo: Dictionary = _puestas[clave]
			_correr(viejo, v.corrido)
			viejo.nodo.name = "se_va_" + clave
			_se_va(viejo, "mudanza", 0.0)
			_puestas[clave] = v
			if n is Casa3D:
				n.replantar(LIBRE)
			else:
				v.sube = 0.0
				v.falta = LIBRE
				n.position.y = -v.alto
		_correr(v, va)


func _mastil_libre(c: Vector2, cajas: Array, plantas: PackedVector2Array, tela: AABB) -> bool:
	for p in plantas:
		if p.distance_to(c) < AIRE_PLANTA:
			return false
	for q: Array in cajas:
		var n: Node3D = q[0]
		for k in 5 if q[2] > alto_bandera + tela.position.y - 0.08 else 1:      # el palo, y si la casa es alta, a lo largo de la tela
			var l: Vector2 = (c + Vector2(tela.end.x * k / 4.0, 0) - Vector2(n.position.x, n.position.z) - q[3]).rotated(n.rotation.y) / n.scale.x
			var r: Rect2 = q[1]
			var fuera := Vector2(maxf(r.position.x - l.x, l.x - r.end.x), maxf(r.position.y - l.y, l.y - r.end.y))
			if fuera.max(Vector2.ZERO).length() < (AIRE if k == 0 else 0.01):
				return false
	return true


static var _corridas: PackedVector2Array = []

# Los corrimientos que se prueban, del más corto al más largo: cada 0,05 casilleros
static func _por_cercania() -> PackedVector2Array:
	if _corridas.is_empty():
		var q: Array[Vector3i] = []
		for i in range(-30, 31):
			for k in range(-30, 31):
				q.append(Vector3i(i * i + k * k, i, k))
		q.sort()
		for e in q:
			_corridas.append(Vector2(e.y, e.z) * 0.05)
	return _corridas


static func _caja(n: Node3D) -> AABB:
	var t := AABB()
	for m: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		t = t.merge(m.get_aabb()) if t.has_volume() else m.get_aabb()
	return t


# ---------- lo que no está en el 2D

# Un pozo, un carro: cada uno en el lugar más despejado que quede, si entra. Sin azar: el mismo pueblo da siempre lo mismo
func _adornar(lugares: PackedInt32Array, esquina: Vector2i, animar: bool, fundado := false) -> void:
	var ocupado: Array[Vector3] = []       # x, z y radio
	for i in range(0, lugares.size(), Simulacion.LUGAR_CAMPOS):
		var c := Vector2(lugares[i + Simulacion.LUGAR_X], lugares[i + Simulacion.LUGAR_Y]) / 32.0 - Vector2(esquina) - Vector2.ONE * 2.0
		match lugares[i + Simulacion.LUGAR_TIPO]:
			CASA: ocupado.append(Vector3(c.x, c.y - FONDO, 0.62))
			CULTIVO: ocupado.append(Vector3(c.x + ESQUINA.x, c.y + ESQUINA.y, 0.45))
			BANDERA: pass
			_: ocupado.append(Vector3(c.x, c.y, 0.12))
	for clave: String in _puestas:
		if clave.begins_with("%d_" % BANDERA):      # el mástil, donde quedó
			var n: Node3D = _puestas[clave].nodo
			var va: Vector2 = _puestas[clave].corrido
			ocupado.append(Vector3(n.position.x + va.x, n.position.z + va.y, 0.12))
	var van := {}
	for pieza in adornos:
		var mejor := Vector2.ZERO
		var lejos := ENTRA                 # lo que tiene que sobrar alrededor
		for z in range(-7, 8):
			for x in range(-7, 8):
				var c := Vector2(x, z) * 0.22
				var d := 2.1 - maxf(absf(c.x), absf(c.y))
				for q in ocupado:
					d = minf(d, Vector2(q.x, q.y).distance_to(c) - q.z)
				if d > lejos + 0.001:
					lejos = d
					mejor = c
		if lejos <= ENTRA:
			break
		ocupado.append(Vector3(mejor.x, mejor.y, 0.35))
		van["adorno_%d_%s_%d_%d" % [raza, pieza, roundi(mejor.x * 100), roundi(mejor.y * 100)]] = [pieza, mejor]
	for clave: String in _puestas.keys():
		if clave.begins_with("adorno") and not van.has(clave):
			_sacar(clave, animar, "mudanza")
	for clave: String in van:
		if not _puestas.has(clave):
			_agregar(clave, van[clave][0], van[clave][1], fmod(van[clave][1].x * 173.0 + van[clave][1].y * 311.0, 360.0), animar, self, fundado, 3.5 if fundado else LIBRE)


# recien: acaban de prender el fuego, y la columna sube desde la chimenea. Si no, ya está hecha: es lo que se ve por primera vez
func _echar_humo(recien := false) -> void:
	var van := 0
	var humean: int = Nivel3D.de("chimeneas")
	for clave: String in _puestas:
		var v: Dictionary = _puestas[clave]
		if v.humo == null or v.nodo is Casa3D and not v.nodo.esta_en_pie():      # la que se está armando todavía no tiene fuego
			continue
		van += 1
		if van <= humean and not v.nodo.has_node("Humo"):
			var h: Node3D = (load("res://escenas/humo_chimenea.tscn") as PackedScene).instantiate()
			h.name = "Humo"
			if recien:
				h.set("preprocess", 0.0)
			Nivel3D.humo(h)
			var va: Vector2 = v.get("corrido", Vector2.ZERO).rotated(v.nodo.rotation.y) / v.nodo.scale.x
			h.position = v.humo + Vector3(va.x, 0, va.y)
			v.nodo.add_child(h)
		elif van > humean and v.nodo.has_node("Humo"):
			var de_mas: Node = v.nodo.get_node("Humo")
			v.nodo.remove_child(de_mas)      # ya: si el nivel de calidad cambia dos veces seguidas, tiene que faltar
			de_mas.queue_free()
