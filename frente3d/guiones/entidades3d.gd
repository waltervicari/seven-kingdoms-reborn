# Todo lo que se apoya en el mapa de una partida: unidades, edificios, pueblos, proyectiles, efectos y fuego.
# Dos ritmos: foto() cada vez que la simulación avanzó un paso, y dibujar() en cada cuadro de pantalla, que pone cada
# cosa entre la foto anterior y la última. Las reglas para interpolar están en docs/analisis/03, sección 1, y 10, 4 y 5.
#
# Con modelo: la gente (gente.gd); las armas, los barcos, la caravana, los monstruos y los dioses que tengan su archivo en arte/unidades (unidades.gd); los
# pueblos (G-07), y todo edificio que tenga su escena en escenas/edificios (edificio3d.gd: ahí está
# cómo se hace una). Lo demás son marcadores de posición (marcadores3d.gd).
# Lo que no está en la foto no se dibuja: la simulación ya sacó lo que el jugador no puede ver.
#
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name Entidades3D
extends Node3D

## Pegó algo pesado de un edificio que se arma o se cae, y el jugador lo está viendo: para el sonido. Ver Piezas3D.golpe.
signal golpe(lugar: Vector3, fuerza: float, material: String)

# Lo que se mueve y no es gente y ya tiene modelo: forma (ver _forma) -> su .glb, para Tropa. Los edificios y los pueblos se encuentran solos
# Es para vestir una forma entera con lo mismo: el modelo de cada una (la catapulta, el galeón) se encuentra solo, en unidades.gd, y le gana a éste
const TROPAS := {}
const EDIFICIOS := "res://escenas/edificios"
const PUEBLOS := "res://escenas/pueblos"
const POR_CICLO := Tropa.POR_CICLO    # casilleros que avanza en un ciclo de "caminar": sin esto, patina
const CUADRO := 1.0 / 12.0           # segundos de clip por paso de la simulación
const CAMBIO := 0.14                 # lo que tarda en pasar de un clip a otro lo que no es gente; la gente, Gestos.TARDA
const ASIENTO := 0.10                # segundos: cuando se construye al lado y el suelo se aplana, no salta: se acomoda
const CUERPO := 0.5                  # segundos que quedan un barco y un dios después de que la simulación los borra. Lo demás termina de caer y pasa a restos3d.gd
const ASENTADO := 0.15               # segundos: quieto en el suelo, antes de pasar
const PACIENCIA := 3                 # pasos parado antes de dejar de marchar: las esperas cortas no se notan
const VUELO := 2.3                   # a qué altura van los dioses
const CON_ZONA := [2, 5, 7, 8, 9, 10]      # GOD_*: los que usan su poder en un lugar. Los otros cuatro tiran, traen tornados o hacen llover
const ONDA := 1.5                    # segundos, vaya la partida a la velocidad que vaya
const SE_DESHACE := 1.6              # segundos que tarda un dios en irse del todo
const DEL_GOLPE := 3                 # en qué paso del gesto lo usa

const _TIROS: Array[String] = ["ballesta", "ballesta_2", "ballesta_3"]

enum { QUIETA = 1, MARCHA = 3, ATACA = 5, PLAYA = 7, MUERE = 8 }      # cur_action

# FIRM_*: alto del marcador del que no tiene modelo
const ALTOS := {1: 1.5, 2: 0.95, 3: 0.95, 4: 0.6, 5: 1.4, 6: 0.55, 7: 1.9, 8: 1.15, 9: 0.45, 10: 0.9}
const PUERTO := 9
const SEDE := 1
const GUARIDA := 10
const MIRA := {1: 16, 2: 13, 4: 15, 8: 14}      # por dónde tiene el mar (can_build_firm) -> su modelo
const CON_ARENA := Relieve.CON_ARENA                 # clase de huella de Relieve
const RECIEN := 6                    # pasos sin avanzar antes de decir que la obra está parada: con un constructor, avanza cada dos
const SUAVE := 2.0                   # pasos: la vida sube de a saltos, y la obra que se ve la sigue de a poco
const CAEN_HASTA := 12.0             # segundos: si la escena no avisa que terminó de caerse, se saca igual
const APURO := 1.5                   # segundos: lo que tiene para irse la que sabe apurarse, si construyen ahí mismo
const CAEN_A_LA_VEZ := 24            # si se cae una ciudad entera, los que empezaron primero se van
const A_LA_VEZ := 4                 # cuadros que se ensaya todo menos lo que echa humo, polvo o fuego, y otros tantos eso: ver _ensayar()
const ENSAYO := 8                    # cuadros, entre los dos
const POR_TURNO := 1                 # a toda velocidad, cuántos edificios nuevos y cuántos pueblos que cambiaron se ponen por vez: son 4 a 50 ms cada uno
const ABAJO := 7.0                   # a cuántos casilleros del suelo, del otro lado: que no asome nada, y sin pasar de donde llegan las sombras
const SE_OYE := Sonido3D.SE_OYE_HASTA * 1.42      # casilleros: los golpes de una obra se oyen aunque no se la vea, y ésos se miden en cuadrado
const RECORDADO := 30                # CAPA_VISTA: se exploró, y ahora no se ve
const MOTIVOS := {Simulacion.BAJA_DESTRUIDO: "destruido", Simulacion.BAJA_VENDIDO: "destruido", Simulacion.BAJA_CANCELADO: "destruido",      # lo que se deja también se derrumba
		Simulacion.BAJA_DEMOLIDO: "destruido", Simulacion.BAJA_CERRADO: "destruido"}
const CHAPA := 2.16                  # la chapa con el nombre de un pueblo sin modelo sale por delante de su base
const CHAPA_DE_MERCADO := -1.0       # el nombre de un mercado sin modelo, atrás: en el medio va la mercadería


class Ser:
	var id: int
	var fila := 0                  # dónde empieza su registro en la última foto
	var forma := ""                # "humano" y la raza, "arma", "barco"...
	var raza := 0
	var senas := -1                # rango, oficio y si es espía propio: si cambian, cambia de aspecto (gente.gd)
	var tropa: Tropa               # si no tiene modelo, va el marcador de su forma
	var clase := 0
	var propia := false            # es del jugador
	var tipo := 0
	var movil := 0
	var color := Color.GRAY
	var antes := Vector2.ZERO      # x, z del mundo en la foto anterior
	var ahora := Vector2.ZERO
	var rumbo_antes := 0.0
	var rumbo_ahora := 0.0
	var rumbo := 0.0               # el que se ve
	var accion := 0
	var cuadro := 1
	var cuadros := 1
	var ataque := 0
	var cubierta := false          # levantó el escudo
	var vaiven := 0.0
	var golpe := 0                 # pasos desde que empezó el golpe en curso
	var parada := 99               # pasos sin avanzar
	var numero := 0                # última foto en la que estuvo
	var visto_en := Vector2.ZERO   # lo último que se dibujó
	var andado := 0.0
	var azar := 0.0
	var clip := ""
	var t := 0.0
	var clip_antes := ""
	var t_antes := 0.0
	var cambio := 0.0              # lo que falta para terminar de pasar de un clip a otro
	var hace := 0.0                # segundos desde que la simulación borró el cuerpo
	var alto := 0.0                # a qué altura se dibujó
	var pisa := Vector2.INF        # dónde se le buscó el suelo por última vez, y a qué altura está
	var piso := 0.0
	var corrido := 0.0             # lo que le falta para bajar o subir al suelo, si el suelo cambió abajo suyo
	var vida_vista := -1           # y lo de sangre3d.gd: la de la última foto,
	var falta := 0.0               # qué parte le falta, y la que se ve, que la sigue enseguida,
	var herida := 0.0
	var perdio := 0.0              # cuánta perdió en esta foto,
	var herido_en := -1000.0       # cuándo le pegaron por última vez,
	var goteo := -1000.0           # cuándo manchó el suelo,
	var sangro := false            # y si alguna vez le pegaron
	var donde := Transform3D()     # cómo se dibujó la última vez, si tiene modelo
	var gesto: Gestos              # si es gente: cómo se mueve
	var a_la_vista := false        # se lo dibujó en el último cuadro
	var casilla := -1              # la que ocupa
	var herido := false            # le bajó la vida en esta foto
	var lucha: Pelea3D.Lucha       # cómo pelea: sólo el que peleó o recibió (pelea3d.gd)
	var tiro := 0                  # con qué postura tira: 0 a 2
	var cuesta := Vector2.INF      # cuánto sube el suelo donde cayó; donde está, si es un monstruo,
	var cuesta_en := Vector2.INF   # y dónde se miró
	var pasos := 0.0               # de simulación, desde que ella borró el cuerpo
	var licenciado := false        # lo despidió un jugador: la simulación lo borró de una, y acá cae entero
	var en_rapido: UbicarRapido    # si la mueve Rust: lo de arriba que cambia en cada cuadro está allá, y al_dia() lo trae
	var dada: Pelea3D.Lucha        # la última pelea que se le contó, y en qué estaba: ubicar_rapido.gd
	var dado_que := 0

	func al_dia() -> void:
		if en_rapido:
			en_rapido.al_dia(self)


var mapa: Mapa3D
var sim: Simulacion                  # sólo para los nombres que se escriben sobre el yeso
var sin_dioses := false              # no ponerlos: para filmar la intro
var todas := false                   # calcular también lo que no se ve: para las pruebas
var lugares := {}                    # id -> dónde está cada unidad de las que se dibujaron en este cuadro: el lugar que dice la simulación
var asoma := {}                      # id -> dónde está su cuerpo, si es una persona que pelea: se echa adelante, y su marca con ella
var colores: PackedColorArray        # por reino
var blancos := {}                    # id de un dios del jugador -> x, z del mundo donde se le mandó usar su poder
var poderes := []                    # los que se acaban de usar: [dónde, desde cuándo]. Los dibuja cada dios; esto lo mira la prueba

var tropas := {}                     # forma -> Tropa
var gente := Gente.new()
var unidades := Unidades.new()       # todo lo demás que se mueve
var estelas := Estelas3D.new()       # lo que los barcos dejan en el agua, y el humo de sus cañones
var tiros := Tiros3D.new()           # lo que vuela, lo que revienta y lo que arde
var sangre := Sangre3D.new()         # lo que salpica y lo que queda en el suelo cuando le pegan a alguien
var cielo := DiosesCielo3D.new()     # el poder del dragón, el de Thor y el del Fénix, y los tornados
var sabios := DiosesSabios3D.new()   # la nube, el fuego y el poder de tres dioses
var de_kukulcan := PoderKukulcan.new()  # la Vista de Serpiente y lo que lleva encima
var de_isis := PoderIsis.new()       # la luz de Isis, su poder y cómo se va
var del_humo := PoderHumo.new()      # el poder del genio y el de uNkulunkulu
var restos := Restos3D.new()         # lo que queda de los que cayeron
var pelea := Pelea3D.new()           # qué golpe da cada persona, cómo recibe y para dónde cae
var escenas := {}                    # "pueblo" y la raza, "edificio" y el tipo, o "edificio", el tipo, "_" y el modelo: la ruta, o la escena
var vestir := Callable()             # (nodo, clave de la escena, huella): para probar con copias (costo3d.gd)

var tardo_ubicar := 0                # microsegundos, en el último cuadro: ubicar a todos, y mandárselos a la placa. Los mira probar_rapido.gd
var tardo_subir := 0

var ubicar: UbicarRapido             # la misma cuenta en Rust, si se la pidió y está: rapido.gd

var _moviles := Marcadores3D.new()
var _fijos := Marcadores3D.new()
var _seres := {}
var _pasa := 0.0                     # segundos de la simulación desde el cuadro anterior
var _cuerpos: Array[Ser] = []
var _entera := false
var por_pasos := false               # antes de entrar al árbol: que _ready() no haga nada, porque quien la creó va a hacer pasos()
var _desde_el_ensayo := 0            # cuadros desde que terminó: ver asentada()
var _con_restos := 0                 # cuántas tropas había cuando todas tenían listos sus restos
var _numero := 0
var _paso_visto := 0                 # en qué paso de la simulación fue la última foto
var _obras := {}                     # id de edificio o pueblo -> {firma, nodo, letrero}
var de_fondo := true                 # leer lo que falte sin frenar la partida; si no, todo de entrada: para las pruebas que juegan de corrido, sin cuadros
var _fichas := {}                    # clave de la escena -> ver ficha()
var _de_cada := {}                   # tipo, modelo y etnia -> la suya, si ya está leída: se pregunta por todos en cada foto
var _guaridas := PackedInt32Array()   # las que hay: ver _mirar_las_guaridas()
var _sin_modelo := {}                # id de los que hay que mostrar y no se puede todavía, porque el suyo no llegó y no hay uno de todos -> cuál esperan
var _faltan: Array[String] = []      # las que se están yendo a buscar
var _reyes := {}                     # _razas, cuando se vio por última vez qué puede construir cada uno: ver _las_que_puede()
static var _andando := {}            # archivo que Godot está leyendo en otro hilo -> los de quién: ver recoger()
static var _saliendo := false
var _leida := {}                     # la que se está trayendo: {clave, archivos: lo ya leído, para que no se suelte, escena, juego}, y cuántos cuadros lleva en la prueba
var _prueba: Node3D
var _razas := {}                     # reino -> la de su rey
var _etnias := {}                    # id de edificio -> la del rey que había cuando se lo vio por primera vez: ver etnia_de()
var _catalogos := {}                 # race_id -> un Pueblo3D sin casas, para las de esa gente en un pueblo mezclado
var _giran := {}                     # id -> el edificio que tiene algo dando vueltas
var _en_obra := {}                   # id -> lo suyo en _obras: el que tiene modelo y se está construyendo
var _por_piezas := {}                # id -> el edificio por piezas en obra o dañado: lejos de la cámara descansa
var _hay_piezas := false             # si hay que volver a mirar cuáles
var _miraba := Vector3.INF
var _se_mudan := {}                  # id -> el pueblo que tiene una casa subiendo o yéndose
var _se_van: Array[Dictionary] = []  # los que ya no existen y se están cayendo: {nodo, huella, hace, listo, hasta: si está apurado}
var _se_vuelcan: Array[BanderasDeObra] = []      # las de una obra que ya no es
var quedan_a_la_vista := false        # a toda velocidad: no entró en su turno algo que está en la pantalla, y va en el cuadro que viene
var _de_a_uno := false
var _esperan := {}                   # id -> cuántos turnos lleva esperando
var _bajas := PackedInt32Array()     # las de las fotos que hubo desde el último cuadro: ver anotar_bajas()
var _despedidos := -1                # la última foto de la que se leyeron las bajas
var _en_pausa := false
var _fuegos := {}                    # casillero -> intensidad
var _fuego_visto := 0
var _firma_fijos := []
var _proyectiles := PackedInt32Array()
var _efectos := PackedInt32Array()
var _ruinas := PackedInt32Array()
var _reloj := 0.0
var _por_ensayar := {}               # material, o la clave de la escena -> la escena: ver ensayar(), en edificio3d.gd
var _ensayo: Node3D
var _humos: Node3D                   # las partículas de lo que se ensaya, que esperan su turno
## Mientras partida3d.gd le va dando lo suyo a la placa, el ensayo no avanza.
var ensayo_quieto := false
var _ensayado := 0                   # cuadros
var _bordes := -1                    # con qué suavizado de bordes y en qué nivel de calidad


func _ready() -> void:
	for paso in pasos() if not por_pasos else []:
		while paso.call():
			pass


## Los archivos de toda la gente y de lo demás que se mueve, que gente.gd y unidades.gd leen de una vez al entrar.
static func para_leer() -> PackedStringArray:
	var r := PackedStringArray()
	for e in Gente.ETNIAS.slice(1):
		r.append_array([Gente.PERSONAS + e + ".glb", Gente.PERSONAS + e + ".json", Gente.CARPETA + e + ".glb", Gente.CARPETA + e + ".tres"])
	r.append_array([Gente.MOVIMIENTOS, Gente.PERSONAS + "movimientos.glb"])
	for archivo in ResourceLoader.list_directory(Unidades.CARPETA):
		if archivo.ends_with(".glb"):
			r.append_array([Unidades.CARPETA + archivo, Unidades.CARPETA + archivo.get_basename() + ".tres"])
	return PackedStringArray(Array(r).filter(func(ruta: String) -> bool: return ResourceLoader.exists(ruta)))


## Lo que hay que hacer al entrar, en orden y ya en el árbol. El que devuelve verdadero va de nuevo. Los hace _ready() o, con por_pasos, quien la creó.
func pasos() -> Array[Callable]:
	var r: Array[Callable] = [_poner_lo_primero, add_child.bind(gente), add_child.bind(unidades), _poner_lo_que_vuela,
			func() -> bool: return restos.preparar_una(gente.todas() + unidades.todas()), _poner_los_poderes]
	for de: Array in [[EDIFICIOS, "edificio"], [PUEBLOS, "pueblo"]]:
		for archivo in ResourceLoader.list_directory(de[0]):
			if archivo.begins_with(de[1]) and archivo.ends_with(".tscn"):
				escenas[archivo.get_basename()] = de[0] + "/" + archivo
	for clave: String in escenas:
		if clave.begins_with("pueblo"):
			r.append(_poner_catalogo.bind(int(clave.trim_prefix("pueblo"))))
	r.append(func() -> void:
		mapa.suelo_cambio.connect(_reapoyar)
		_entera = true)
	return r


# Si se la dejó antes de hacer todos sus pasos (otra partida, o se cerró el juego): lo que todavía no había entrado al árbol no lo suelta nadie más
static func _soltar_lo_que_no_entro(de: Node) -> void:
	for q in de.get_property_list():
		if q.usage & PROPERTY_USAGE_SCRIPT_VARIABLE and q.type == TYPE_OBJECT:
			var n: Variant = de.get(q.name)
			if is_instance_valid(n) and n is Node and n.get_parent() == null:
				_soltar_lo_que_no_entro(n)
				n.free()


func _poner_lo_primero() -> void:
	pelea.seres = _seres
	ubicar = UbicarRapido.nueva(self)
	add_child(_moviles)
	add_child(_fijos)
	_moviles.tener("monstruo")       # para que se ensaye al empezar (_una_de_cada), aunque no haya ninguno a la vista
	Piezas3D.relieve = true          # antes de preparar ninguno


func _poner_lo_que_vuela() -> void:
	add_child(estelas)
	tiros.mapa = mapa
	tiros.sabios = sabios
	tiros.sangre = sangre
	add_child(tiros)
	sangre.mapa = mapa
	sangre.pelea = pelea
	add_child(sangre)
	restos.mapa = mapa
	add_child(restos)


func _poner_los_poderes() -> void:
	cielo.mapa = mapa
	tiros.cielo = cielo
	add_child(cielo)
	sabios.mapa = mapa
	add_child(sabios)
	de_kukulcan.mapa = mapa
	add_child(de_kukulcan)
	de_isis.mapa = mapa
	add_child(de_isis)
	del_humo.mapa = mapa
	add_child(del_humo)
	for forma in TROPAS:
		sumar_tropa(forma, TROPAS[forma])


# Vacío: sólo para preguntarle qué casas y qué plantas tiene
func _poner_catalogo(raza: int) -> void:
	_catalogos[raza] = pueblo_de(raza).instantiate()
	mapa.vegetacion.con_casas[raza] = _catalogos[raza]
	add_child(_catalogos[raza])
	_catalogos[raza].preparar()


## El pueblo de esa raza, o null si todavía es de yeso.
func pueblo_de(raza: int) -> PackedScene:
	var suya: Variant = escenas.get("pueblo%d" % raza)
	return load(suya) if suya is String else suya


## Las que hacen falta para empezar, con la foto ya sacada: si no, la partida se frena cuando se ven. Son las de todos y las de los edificios que hay. Las que
## puede construir el jugador llegan enseguida, y las demás, cuando aparece el primero: ver la_que_hay(). Hay que llamarla otra vez si cambia "escenas".
func leer_fichas() -> void:
	for paso in pasos_de_las_fichas():
		paso.call()


## Lo mismo, de a una. Cuáles son se mira al pedirlos.
func pasos_de_las_fichas() -> Array[Callable]:
	olvidar_fichas()
	_faltan.clear()
	_leer_colores(sim)
	var van := {}
	for clave: String in escenas:
		if clave.begins_with("edificio") and (not de_fondo or not "_" in clave):
			van[clave] = true
	var e := sim.edificios()
	for i in range(0, e.size(), Simulacion.EDIFICIO_CAMPOS):
		van[clave_de(e[i + Simulacion.EDIFICIO_TIPO], e[i + Simulacion.EDIFICIO_MODELO], etnia_de(e[i + Simulacion.EDIFICIO_ID], e[i + Simulacion.EDIFICIO_REINO]))] = true
	van.erase("")                        # sin modelo
	_reyes = _razas.duplicate()
	var r: Array[Callable] = []
	for clave: String in van:
		r.append(func() -> void:
			var f := _ficha(clave)
			if f and f.piso:
				mapa.pisos[int(clave.trim_prefix("edificio").get_slice("_", 0))] = CON_ARENA)
	r.append(_pedir_las_demas)
	return r


func _pedir_las_demas() -> void:
	for clave in _las_que_puede():
		_pedir(clave)
	_mirar_las_guaridas()
	Piezas3D.quedarse_con(_fichas.values().map(func(f: Dictionary) -> String: return f.get("datos", "")))


func olvidar_fichas() -> void:
	_fichas.clear()
	_de_cada.clear()


# Las de las guaridas que hay, aunque nadie las haya descubierto: no tienen una de todos que poner mientras tanto. Que el jugador no se entere
func _mirar_las_guaridas() -> void:
	var g := sim.guaridas()
	if g == _guaridas or not de_fondo:
		return
	_guaridas = g
	for i in range(0, g.size(), 3):
		_pedir(clave_de(GUARIDA, g[i]))


# Las de lo que construye el jugador, y la sede de cada rey: ésa no tiene una de todos que poner mientras llega la suya
func _las_que_puede() -> Array[String]:
	var r: Array[String] = []
	var jugador: int = sim.estado().get("jugador", 0)
	for reino: int in _razas:
		for tipo in range(1, GUARIDA) if reino and reino == jugador else [SEDE]:
			var clave := clave_de(tipo, _razas[reino], _razas[reino])
			if clave and not clave in r:
				r.append(clave)
	return r


## Con qué etnia se muestra un edificio. En las reglas los comunes no tienen ninguna: es la del rey de su reino cuando se lo vio por primera vez, y
## ya no cambia, aunque el rey sea otro o lo capturen: un edificio hecho no se rehace solo. No se guarda con la partida: al cargarla, la del rey de ahora.
func etnia_de(id: int, reino: int) -> int:
	if not _etnias.has(id):
		_etnias[id] = _razas.get(reino, 0)
	return _etnias[id]


## Cuál es la escena de un edificio, o "" si no tiene modelo. Gana la de su modelo (las sedes); después la de la etnia, edificioTIPO_etniaRAZA, y si no hay, la
## de todos.
func clave_de(tipo: int, modelo := 0, etnia := 0) -> String:
	for clave: String in ["edificio%d_%d" % [tipo, modelo], "edificio%d_etnia%d" % [tipo, etnia], "edificio%d" % tipo]:
		if escenas.has(clave):
			return clave
	return ""


## Lo que hay que saber de un edificio antes de ponerlo: {escena, clave, alto, alto_obra, piso, obra: si tiene sus etapas, datos: los de sus piezas}. Vacío si no
## tiene modelo. Si todavía no se leyó, lo lee ahora mismo: en la partida, la_que_hay().
func ficha(tipo: int, modelo := 0, etnia := 0) -> Dictionary:
	return _ficha(clave_de(tipo, modelo, etnia))


## La misma o, si no está leída, la de todos mientras se la va a buscar.
func la_que_hay(tipo: int, modelo := 0, etnia := 0) -> Dictionary:
	var cual := Vector3i(tipo, modelo, etnia)
	if _de_cada.has(cual):
		return _de_cada[cual]
	var clave := clave_de(tipo, modelo, etnia)
	if clave == "" or _fichas.has(clave) or not de_fondo:
		_de_cada[cual] = _ficha(clave)
		return _de_cada[cual]
	_pedir(clave)
	return _ficha(clave_de(tipo, -1, -1))


func _ficha(clave: String) -> Dictionary:
	if clave == "":
		return {}
	if not _fichas.has(clave):
		var escena: PackedScene = escenas[clave] if escenas[clave] is PackedScene else load(escenas[clave])
		var n := escena.instantiate()
		var f := {}
		if n is Edificio3D:
			f = {"escena": escena, "clave": clave, "alto": n.alto, "alto_obra": n.alto_obra, "piso": n.piso, "obra": n.tiene_obra()}
			if n is EdificioVivo:
				f.datos = n.get_node("Piezas").datos
			if n.has_method("preparar"):
				n.call("preparar")
			if n.has_method("ensayar"):
				_por_ensayar[clave] = escena
		else:
			push_error(clave, ": la raíz de la escena tiene que llevar guiones/edificio3d.gd")
		n.free()
		_fichas[clave] = f
	return _fichas[clave]


# ---------- las que llegan con la partida empezada

## Si todavía falta leer alguna o ponerla donde la esperan. Para lo que mide la placa: si no, cambia lo que se dibuja entre una medida y otra.
func leyendo() -> bool:
	return _ensayado < ENSAYO or not _faltan.is_empty() or not _leida.is_empty() or not _sin_modelo.is_empty() or _obras.values().any(func(o: Dictionary) -> bool: return o.espera != "")


func _pedir(clave: String) -> void:
	if clave and not clave in _faltan and not _fichas.has(clave):
		_faltan.append(clave)


# De a una: Godot lee los archivos en otro hilo, primero la escena y después los de sus piezas; acá se la arma, de a poco por cuadro; después se la dibuja unos
# cuadros bajo tierra, para que la placa la conozca; y recién ahí está. Los que la esperaban se rehacen en _leer_construcciones().
# En el otro hilo sólo se lee. Copiar un material o armar una escena, aunque sean nuevos, toca el sombreador que usan todos, y de a ratos se caía el juego
func _traer(camara: Camera3D, centro: Vector3) -> void:
	if _leida.is_empty():
		if _faltan.is_empty() or _saliendo or _faltan_restos():
			return
		_leida = {"clave": _la_que_sigue(Vector2(centro.x, centro.z)), "archivos": []}
		if escenas[_leida.clave] is String:
			_leer(escenas[_leida.clave])
		return
	recoger()
	if _andando.values().any(func(de: Array) -> bool: return is_same(de, _leida.archivos)):
		return
	if not _leida.has("escena"):
		_leida.escena = escenas[_leida.clave] if escenas[_leida.clave] is PackedScene else load(escenas[_leida.clave])
		var n: Node = _leida.escena.instantiate()
		if n is EdificioVivo:
			_leida.datos = n.get_node("Piezas").datos
			_leida.material = n.get_node("Piezas").material
			for ruta in Piezas3D.archivos(_leida.datos):
				_leer(ruta)
		n.free()
		return
	if _leida.has("datos") and not _leida.has("juego"):
		_leida.juego = Piezas3D.armar(_leida.datos, _leida.material)
		return
	if _prueba == null:
		_prueba = Node3D.new()
		add_child(_prueba)
	_prueba.position = _abajo(camara, centro)
	_leida.cuadros = _leida.get("cuadros", 0) + 1
	match _leida.cuadros:
		1, 2, 3:                         # una por cuadro: en obra y ardiendo, terminada, y de lejos
			var n: Edificio3D = _leida.escena.instantiate()
			if _leida.cuadros < 3:
				n.distancia_lejos = 1000.0
			if n is EdificioVivo:
				Piezas3D.guardar(_leida.datos, _leida.juego)
			_prueba.add_child(n)
			if _leida.cuadros == 1 and n.has_method("ensayar"):
				n.call("ensayar")
		6:
			_ya_esta()


func _ya_esta() -> void:
	_prueba.queue_free()
	_prueba = null
	if _leida.clave in _faltan:              # si no, cambiaron las escenas mientras tanto
		_faltan.erase(_leida.clave)
		_ficha(_leida.clave)
	_leida = {}
	if _en_pausa:                            # si no, la pone la foto que viene
		_leer_construcciones(sim)


# Primero lo que ya tendría que verse; después las guaridas, de la más cercana a la más lejana, y las sedes; y al final lo que el jugador podría construir
func _la_que_sigue(centro: Vector2) -> String:
	var turno := {}
	for i in range(0, _guaridas.size(), 3):
		var clave := clave_de(GUARIDA, _guaridas[i])
		var lejos := centro.distance_to(Vector2(_guaridas[i + 1], _guaridas[i + 2]) - Vector2.ONE * Mapa3D.MITAD)
		turno[clave] = minf(lejos, turno.get(clave, INF))
	for o: Dictionary in _obras.values():
		turno[o.espera] = -1.0
	for id: int in _sin_modelo:
		turno[_sin_modelo[id]] = -2.0
	var va := _faltan[0]
	for clave in _faltan:
		if not turno.has(clave):
			turno[clave] = 1000.0 if clave.begins_with("edificio%d_" % SEDE) else 2000.0
		if turno[clave] < turno[va]:
			va = clave
	return va


## Copiar una malla es leerla de la placa. Si se lo hace mientras todavía está dibujando lo que se ensaya bajo tierra, en las NVIDIA a veces se pierde la placa y el
## juego se cae (Xid 13; ver _ensayar(), que es de donde sale). Por eso los restos se preparan unos cuadros después.
func asentada() -> bool:
	return _desde_el_ensayo >= A_LA_VEZ


# Los de quien apareció de otra etnia u oficio, de a uno, y nunca a la vez que llega un edificio
func _preparar_restos() -> void:
	_desde_el_ensayo = 0 if _ensayado < ENSAYO else _desde_el_ensayo + 1
	if asentada() and _leida.is_empty() and _faltan_restos() and not restos.preparar_una(gente.todas() + unidades.todas()):
		_con_restos = gente.tropas.size() + unidades.todas().size()


func _faltan_restos() -> bool:
	return _con_restos != gente.tropas.size() + unidades.todas().size()


func _leer(ruta: String) -> void:
	if not _andando.has(ruta):           # si no, ya la estaba leyendo otra partida
		ResourceLoader.load_threaded_request(ruta)
	_andando[ruta] = _leida.archivos


# Se fue la partida con una a medio leer. No se la espera: el otro hilo, para subir una malla, espera a su vez cosas que sólo pasan entre un cuadro y otro, y no
# terminaría ninguno de los dos. Termina sola, y la recoge la partida que sigue, o salir()
func _exit_tree() -> void:
	if not _entera:
		_soltar_lo_que_no_entro(self)
	_leida = {}
	_dejar_de_ensayar()
	if _prueba:
		_prueba.queue_free()
		_prueba = null


## Lo que ya se leyó se le da a quien lo pidió, sea esta partida u otra que ya no está. Dice si no queda nada leyéndose.
static func recoger() -> bool:
	for ruta: String in _andando.keys():
		if ResourceLoader.load_threaded_get_status(ruta) != ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			_andando[ruta].append(ResourceLoader.load_threaded_get(ruta))
			_andando.erase(ruta)
	return _andando.is_empty()


## Para cerrar el juego, en vez de SceneTree.quit(): si hay una a medio leer, unos cuadros más, hasta que esté. Cerrar sin eso lo deja colgado.
static func salir(arbol: SceneTree, codigo := 0) -> void:
	if _saliendo:
		return
	_saliendo = true                     # nadie empieza a leer otra
	for k in 600:
		if recoger():
			break
		await arbol.process_frame
	arbol.quit(codigo)


static func _abajo(camara: Camera3D, centro: Vector3) -> Vector3:
	return centro + (centro - camara.position).normalized() * ABAJO


func sumar_tropa(forma: String, modelo: String) -> Tropa:
	var t := Tropa.new()
	add_child(t)                     # antes de preparar: fuera del árbol la animación queda en una sola pose
	t.add_to_group("tropa")
	t.preparar(modelo, 400)
	t.en_terreno(true)
	tropas[forma] = t
	return t


func cuantas() -> Dictionary:
	return {"unidades": _seres.size(), "cuerpos": _cuerpos.size() + restos.lista.size(), "construcciones": _obras.size(), "proyectiles": _proyectiles.size() / Simulacion.PROYECTIL_CAMPOS}


# ---------- un paso de la simulación

static func mundo(px: int) -> float:
	return (px + 16) / 32.0 - Mapa3D.MITAD


static func rumbo_de(octavos: float) -> float:       # 0 norte, 2 este; el modelo mira al sur (+Z)
	return PI - octavos * PI / 4.0


## construcciones: si toca mirar los edificios y los pueblos. de_a_uno: a toda velocidad, sin poner más que POR_TURNO de los que cambiaron. Sin decir nada,
## todo: es lo que hace falta al empezar, a velocidad normal y al volver a ella.
func foto(sim: Simulacion, construcciones := true, de_a_uno := false) -> void:
	despedir(sim)
	_numero += 1
	_leer_colores(sim)
	var u := sim.unidades()
	if ubicar:
		ubicar.antes_de_la_foto()
	const C := Simulacion.UNIDAD_CAMPOS
	for i in range(0, u.size(), C):
		if sin_dioses and u[i + Simulacion.UNIDAD_CLASE] == 71:
			continue
		var id := u[i + Simulacion.UNIDAD_ID]
		var s: Ser = _seres.get(id)
		var nueva := s == null
		if nueva:
			s = Ser.new()
			s.id = id
			s.azar = fmod(id * 0.61803, 1.0)
			s.clase = u[i + Simulacion.UNIDAD_CLASE]
			s.tipo = u[i + Simulacion.UNIDAD_TIPO]
			s.movil = u[i + Simulacion.UNIDAD_MOVIL]
			s.raza = u[i + Simulacion.UNIDAD_RAZA]
			if s.clase == 72 or s.clase == 77:
				s.gesto = Gestos.new(s.azar)
			s.forma = _forma(s.clase, u[i + Simulacion.UNIDAD_RAZA])
			s.tropa = unidades.tropa(u[i + Simulacion.UNIDAD_TIPO])
			if s.tropa == null:
				s.tropa = tropas.get(s.forma)
			_seres[id] = s
		elif s.en_rapido and u[i + Simulacion.UNIDAD_ACCION] == MUERE:      # cae: desde acá sigue el guion
			s.en_rapido.soltar(s)
		s.fila = i
		s.color = colores[u[i + Simulacion.UNIDAD_REINO]]
		s.numero = _numero
		s.ahora = Vector2(mundo(u[i + Simulacion.UNIDAD_X]), mundo(u[i + Simulacion.UNIDAD_Y]))
		var salta := nueva or u[i + Simulacion.UNIDAD_SEGUIDA] == 0
		s.antes = s.ahora if salta else Vector2(mundo(u[i + Simulacion.UNIDAD_X_ANTES]), mundo(u[i + Simulacion.UNIDAD_Y_ANTES]))
		s.rumbo_antes = s.rumbo_ahora
		s.rumbo_ahora = rumbo_de(u[i + Simulacion.UNIDAD_DIR] + (u[i + Simulacion.UNIDAD_GIRO] / 60.0 if s.clase != 72 else 0.0))
		if salta:
			s.rumbo_antes = s.rumbo_ahora
			s.rumbo = s.rumbo_ahora
			s.visto_en = s.ahora
			s.parada = 99
			if s.gesto:
				s.gesto.perder()
		s.parada = 0 if s.antes != s.ahora else s.parada + 1
		var accion := u[i + Simulacion.UNIDAD_ACCION]
		s.propia = u[i + Simulacion.UNIDAD_PROPIA] > 0
		if s.clase == 72:
			var senas := u[i + Simulacion.UNIDAD_RANGO] * 100 + u[i + Simulacion.UNIDAD_OFICIO] * 10 + u[i + Simulacion.UNIDAD_ESPIA]
			if senas != s.senas and (accion != MUERE or s.senas < 0):      # el que cae, cae como estaba
				s.senas = senas
				_cambiar_de_cuerpo(s, gente.tropa(s.raza, Gente.aspecto(u, i)))
				if ubicar:
					ubicar.cambian.append(s)
		var cuadro := u[i + Simulacion.UNIDAD_CUADRO]
		var venia := s.golpe
		if accion != ATACA:
			s.golpe = 0
		elif cuadro > 1:
			s.golpe = cuadro - 1
		elif s.golpe > 0 and u[i + Simulacion.UNIDAD_ESPERA] > 0:
			s.golpe += 1               # el original ya espera en el cuadro 1; acá termina de volver a la guardia
		else:
			s.golpe = 0
		var dios := u[i + Simulacion.UNIDAD_DIOS]
		if u[i + Simulacion.UNIDAD_PODER_X] >= 0:      # también los de la computadora: el casillero de verdad
			blancos[id] = Vector2(u[i + Simulacion.UNIDAD_PODER_X] + 0.5 - Mapa3D.MITAD, u[i + Simulacion.UNIDAD_PODER_Y] + 0.5 - Mapa3D.MITAD)
		if venia < DEL_GOLPE and s.golpe >= DEL_GOLPE and dios == DiosesCielo3D.DIOS_THOR:
			cielo.trueno.lanzar(id, Vector3(s.ahora.x, mapa.altura(s.ahora.x, s.ahora.y) + VUELO + 1.6, s.ahora.y))
		if venia < DEL_GOLPE and s.golpe >= DEL_GOLPE and dios in CON_ZONA:
			var alla: Vector2 = blancos.get(id, s.ahora)
			poderes.append([alla, _reloj])
			if dios == PoderKukulcan.DIOS:
				de_kukulcan.lanzar(id, u[i + Simulacion.UNIDAD_REINO], alla, sim)
			elif dios == PoderIsis.DIOS:
				de_isis.lanzar(id, u[i + Simulacion.UNIDAD_REINO], alla, sim)
			elif PoderHumo.atiende(dios):
				del_humo.lanzar(dios, id, u[i + Simulacion.UNIDAD_REINO], alla, sim)
			else:
				_de_un_sabio(u, i, s, alla)
			blancos.erase(id)
		if s.accion == ATACA and s.cuadro == s.cuadros and s.cuadros > 1 and (accion != ATACA or cuadro != s.cuadro):
			sangre.pego(s)
		if u[i + Simulacion.UNIDAD_VIDA] != s.vida_vista:
			if s.gesto and u[i + Simulacion.UNIDAD_VIDA] < s.vida_vista:
				pelea.herir(s)
			sangre.cambio_la_vida(s, u[i + Simulacion.UNIDAD_VIDA], u[i + Simulacion.UNIDAD_VIDA_MAX])
			if ubicar:                   # también a la que se acaba de ver
				ubicar.cambian.append(s)
		if accion == MUERE and s.accion != MUERE and not nueva:
			sangre.cae(s)
		s.accion = accion
		s.cuadro = cuadro
		s.cuadros = u[i + Simulacion.UNIDAD_CUADROS]
		s.ataque = u[i + Simulacion.UNIDAD_ATAQUE]
		s.cubierta = u[i + Simulacion.UNIDAD_GUARDIA] > 0
		s.vaiven = u[i + Simulacion.UNIDAD_VAIVEN] / 32.0
		if s.gesto:
			if s.golpe == 1 and venia != 1:
				s.tiro = Pelea3D.otro_tiro(s)
				if ubicar:
					ubicar.cambian.append(s)
			if s.parada == 0 or nueva:
				pelea.esta_en(s, u[i + Simulacion.UNIDAD_OCUPA_X], u[i + Simulacion.UNIDAD_OCUPA_Y])
			if accion == ATACA or s.lucha and s.lucha.que:
				pelea.paso(s, u, i)
	pelea.repartir(u)
	del_humo.foto(sim)
	var licenciadas := {}
	var fuera := sim.licenciadas()
	for i in range(0, fuera.size(), Simulacion.LICENCIADA_CAMPOS):
		licenciadas[fuera[i + Simulacion.LICENCIADA_ID]] = true
	for id in _seres.keys():
		var s: Ser = _seres[id]
		if s.numero != _numero:
			if licenciadas.has(id) and s.accion != MUERE:
				_licenciar(s)
			_seres.erase(id)
			pelea.pelean.erase(id)
			if ubicar:
				ubicar.a_mano.erase(id)
			if s.accion == MUERE:      # si no, entró en algún lado o dejó de verse: desaparece ya
				s.hace = 0.0
				if s.gesto and not s.a_la_vista:
					s.gesto.seguir(s.ahora, s.rumbo_ahora, 0.0, 0.0)      # cayó sin que se lo viera: sus restos sí se van a ver, y sin esto miran para cualquier lado, fuera de su charco
				_cuerpos.append(s)

	_proyectiles = sim.proyectiles()
	_efectos = sim.efectos()
	var tiempo := sim.estado()
	sangre.foto(u, _proyectiles, _efectos, tiempo.cuadro > _paso_visto + 1)
	pelea.los_demas()
	if ubicar:
		ubicar.foto(u)
	_paso_visto = tiempo.cuadro
	cielo.trueno.tormenta(tiempo.rayo, tiempo.truena == 1, tiempo.lluvia, sim)
	_ruinas = sim.ruinas()
	_leer_fuego(sim)
	_de_a_uno = de_a_uno
	if construcciones:
		_leer_construcciones(sim)
	else:
		_soltar_los_que_se_van()


# despedir() se llevó el nodo de lo que se está cayendo, y hasta que toque mirar las construcciones nadie más lo saca de lo que se mueve
func _soltar_los_que_se_van() -> void:
	for lista: Dictionary in [_giran, _en_obra, _por_piezas, _se_mudan]:
		for id: int in lista.keys():
			if _obras[id].nodo == null:
				lista.erase(id)


func _en_la_pantalla(h: Rect2i) -> bool:
	return mapa.vegetacion.lejos(Vector2(h.get_center())) < mapa.se_ve_hasta + h.size.x


# Los que no entran en este turno, cuáles sí: primero lo que está en la pantalla, y después lo que más esperó. que: [id, huella, lo que hay que hacer]
func _los_que_tocan(que: Array[Array]) -> void:
	quedan_a_la_vista = false
	if not _de_a_uno:
		_esperan.clear()
	for q in que:
		_esperan[q[0]] = _esperan.get(q[0], 0) + 1 + (1000000 if _en_la_pantalla(q[1]) else 0)
	que.sort_custom(func(a: Array, b: Array) -> bool: return _esperan[a[0]] > _esperan[b[0]])
	for k in que.size():
		if k < POR_TURNO:
			que[k][2].call()
			_esperan.erase(que[k][0])
		else:
			quedan_a_la_vista = quedan_a_la_vista or _en_la_pantalla(que[k][1])
			_esperan[que[k][0]] %= 1000000


func _leer_colores(sim: Simulacion) -> void:
	colores.resize(9)
	colores.fill(Reino.COLORES[0])
	var r := sim.reinos()
	for i in range(0, r.size(), Simulacion.REINO_CAMPOS):
		colores[r[i + Simulacion.REINO_RECNO]] = Reino.COLORES[r[i + Simulacion.REINO_ESQUEMA]]
		_razas[r[i + Simulacion.REINO_RECNO]] = r[i + Simulacion.REINO_RAZA]


static func _forma(clase: int, raza: int) -> String:
	match char(clase):
		"H": return "humano%d" % raza
		"C": return "caravana"
		"W": return "arma"
		"S": return "barco"
		"M": return "monstruo"
	return "dios"


func _leer_fuego(sim: Simulacion) -> void:
	if sim.capa_cambio(Simulacion.CAPA_FUEGO) <= _fuego_visto:
		return
	var capa := sim.capa(Simulacion.CAPA_FUEGO)
	for p in sim.parches(Simulacion.CAPA_FUEGO, _fuego_visto):
		for k in Simulacion.PARCHE * Simulacion.PARCHE:
			var c: int = (p / Simulacion.PARCHES * Simulacion.PARCHE + k / Simulacion.PARCHE) * Simulacion.MAPA \
					+ p % Simulacion.PARCHES * Simulacion.PARCHE + k % Simulacion.PARCHE
			if capa[c]:
				_fuegos[c] = capa[c]
			else:
				_fuegos.erase(c)
	_fuego_visto = sim.numero_de_foto()


# ---------- un cuadro de pantalla

## alfa: 0 = la foto anterior, 1 = la última. pasos: cuántos pasos de simulación pasaron desde el cuadro anterior.
func dibujar(alfa: float, delta: float, pasos: float, camara: Camera3D, centro: Vector3, radio: float) -> void:
	_reloj += delta
	var todas_las_tropas: Array[Tropa] = gente.todas()
	todas_las_tropas.append_array(unidades.todas())
	todas_las_tropas.append_array(tropas.values())
	var lejos := camara.position.distance_to(centro)
	var vista := camara.get_viewport()
	var pixeles := vista.get_visible_rect().size.y * vista.scaling_3d_scale / (2.0 * tan(deg_to_rad(camara.fov) / 2.0) * maxf(lejos, 0.1))      # lo que mide un casillero
	Tropa.repartir(todas_las_tropas, pixeles, restos.triangulos)
	for t in todas_las_tropas:
		t.cuantos = 0
	_moviles.empezar()
	estelas.empezar()
	tiros.empezar(0.0 if _en_pausa else delta)
	tiros.de_flecha = remap(clampf(pixeles, 55.0, 160.0), 55.0, 160.0, 1.0, 0.6)
	cielo.empezar(0.0 if _en_pausa else delta, Vector2(centro.x, centro.z), radio)
	sabios.empezar(0.0 if _en_pausa else delta)
	de_kukulcan.empezar(0.0 if _en_pausa else delta)
	de_isis.empezar(0.0 if _en_pausa else delta)
	del_humo.empezar(0.0 if _en_pausa else delta)
	lugares.clear()
	asoma.clear()
	var medio := Vector2(centro.x, centro.z)
	_pasa = pasos * CUADRO
	var empieza := Time.get_ticks_usec()
	if ubicar:
		ubicar.cuadro(alfa, delta, medio, radio)
	for s: Ser in ubicar.a_mano.values() if ubicar and ubicar.manda else _seres.values():
		var p := s.antes.lerp(s.ahora, alfa)
		if not todas and p.distance_squared_to(medio) > radio * radio:
			s.visto_en = p
			s.rumbo = s.rumbo_ahora
			if s.a_la_vista:                 # una sola vez, al salir de la vista: los que no se ven son cientos, en cada cuadro
				s.a_la_vista = false
				if s.gesto:
					s.gesto.perder()
			continue
		s.a_la_vista = true
		var g := s.gesto
		if g:
			var hacia := s.rumbo_ahora if s.parada == 0 else s.rumbo_ahora + g.mira
			if p != g.quieto_en or hacia != g.quieto_hacia:      # casi todos están quietos, y llamar para que no haga nada también cuesta
				p = g.seguir(p, hacia, delta, _pasa)      # dónde se lo ve: sale y llega con impulso, y dobla redondo
				s.rumbo = g.rumbo
				s.visto_en = p
		else:
			s.rumbo = lerp_angle(s.rumbo_antes, s.rumbo_ahora, alfa)
			s.andado += p.distance_to(s.visto_en)
			s.visto_en = p
		_poner_ser(s, p, alfa, delta)
		if ubicar and not ubicar.manda:
			ubicar.anotar(s)
	if ubicar and not ubicar.manda:
		ubicar.comparar()
	tardo_ubicar = Time.get_ticks_usec() - empieza
	var quedan: Array[Ser] = []
	for s in _cuerpos:
		s.hace += 0.0 if _en_pausa else delta
		s.pasos += pasos
		if s.tropa and s.clase != 71 and s.movil == 76:
			if _termina_de_caer(s, delta, medio, radio):
				quedan.append(s)
		elif s.hace < CUERPO or _le_falta_caer(s):                # un barco ya se hundió, y un dios se va por el aire
			quedan.append(s)
			_poner_ser(s, s.visto_en, 1.0, delta, s.pasos)
	_cuerpos = quedan
	_preparar_restos()
	restos.dibujar(0.0 if _en_pausa else delta, medio, radio, pixeles)
	tiros.proyectiles(_proyectiles, alfa)
	tiros.efectos(_efectos, alfa)
	tiros.fuegos(_fuegos, _fuego_visto, medio, radio, 0.0 if _en_pausa else delta)
	_poner_tornados(alfa)
	poderes = poderes.filter(func(o: Array) -> bool: return _reloj - o[1] < ONDA)
	for n: Edificio3D in _giran.values() if not _en_pausa else []:
		if todas or Vector2(n.position.x, n.position.z).distance_squared_to(medio) < radio * radio:
			n.girar(delta)
	var mira := Vector3(medio.x, radio, medio.y)
	if mira != _miraba or _hay_piezas:   # con la cámara quieta y ninguno nuevo, los que descansan son los mismos
		_miraba = mira
		_hay_piezas = false
		for id: int in _por_piezas:
			var n: Edificio3D = _por_piezas[id]
			var hasta := maxf(radio, SE_OYE) if _en_obra.has(id) else radio
			n.call("cerca", todas or Vector2(n.position.x, n.position.z).distance_squared_to(medio) < hasta * hasta)
	_construir_de_a_poco(pasos)
	_mudar(delta)
	_derrumbar(delta)
	empieza = Time.get_ticks_usec()
	for t in todas_las_tropas:
		t.subir()
	tardo_subir = Time.get_ticks_usec() - empieza
	_moviles.subir()
	estelas.tiros(_proyectiles)
	estelas.subir(0.0 if _en_pausa else delta)
	tiros.subir(0.0 if _en_pausa else delta)
	sangre.dibujar(alfa, 0.0 if _en_pausa else delta, medio, radio)
	cielo.subir()
	sabios.subir(0.0 if _en_pausa else delta, lugares)
	de_kukulcan.subir(lugares, 0.0 if _en_pausa else delta)
	de_isis.subir(lugares, 0.0 if _en_pausa else delta)
	del_humo.subir(lugares, 0.0 if _en_pausa else delta)
	if _como_se_dibuja() != _bordes:      # cambió la calidad: los programas son otros
		_bordes = _como_se_dibuja()
		_ensayado = 0
		_desde_el_ensayo = 0
		_dejar_de_ensayar()
		if _prueba:                          # el que estaba llegando se ensaya con todos
			_ya_esta()
	if _ensayado < ENSAYO:
		_ensayar(camara, centro)
	else:
		_traer(camara, centro)


# Las reglas lo borran sin que muera. Acá cae donde estaba, con su sangre, como si lo hubieran matado
func _licenciar(s: Ser) -> void:
	if s.en_rapido:
		s.en_rapido.soltar(s)
	s.licenciado = true
	s.accion = MUERE
	s.cuadro = 1
	s.golpe = 0
	s.ahora = s.visto_en if s.a_la_vista else s.ahora      # si caminaba, a mitad de su paso
	s.rumbo_ahora = s.rumbo if s.a_la_vista else s.rumbo_ahora
	s.antes = s.ahora
	s.rumbo_antes = s.rumbo_ahora
	s.visto_en = s.ahora
	pelea.cae_solo(s)
	sangre.licenciado(s)
	if s.clase == 87 and not (s.tropa and s.tropa.name == &"puercoespin"):      # el carro explosivo ya revienta al caer
		tiros.reventar(s.id * 4 + 3, Vector3(s.ahora.x, mapa.altura(s.ahora.x, s.ahora.y) + 0.35, s.ahora.y), "bala", s.azar)


# Un barco licenciado se tiene que hundir entero, y un dios irse: a los que matan, eso ya se los mostró la simulación
func _le_falta_caer(s: Ser) -> bool:
	return s.licenciado and s.tropa != null and s.tropa.clips.has("morir") and s.pasos * CUADRO < s.tropa.clips["morir"][1]


# Al que cae en tierra se lo dibuja hasta que queda quieto, y ahí pasa a ser restos. Si todavía es de acá
func _termina_de_caer(s: Ser, delta: float, medio: Vector2, radio: float) -> bool:
	var cae := s.lucha.cae if s.lucha and s.lucha.cae else "morir"
	var listo: bool = (s.cuadro + s.pasos) * CUADRO > s.tropa.clips[cae][1] + ASENTADO
	if listo or todas or s.visto_en.distance_squared_to(medio) < radio * radio:      # al que no se ve, una vez: así se sabe cómo quedó
		_poner_ser(s, s.visto_en, 1.0, delta, s.pasos)
	if not listo:
		return true
	var fila := s.tropa.ultima_fila()
	if (fila[17] or fila[18]) and s.hace < 3.0:      # le queda algo de la pose de antes
		return true
	s.tropa.cuantos -= 1                             # ya lo dibuja el otro, en este mismo cuadro
	restos.recibir(s.id, s.tropa, fila, s.hace)
	return false


## Dónde quedó tendida una persona que cayó: el medio del pecho, en el mundo. Y a los cuántos segundos de empezar a caer toca el suelo: CAE_A_LOS.
const CAE_A_LOS := 0.86
func tendido(s: Ser) -> Vector3:
	return s.donde * s.tropa.punto(Vector3(0.0, 0.74, 0.0), "pecho", s.clip, 9.0)


# Lo que recién aparece con la primera obra o el primer derrumbe, y una de cada cosa que hay en el mapa, se dibujan unos cuadros al empezar, del otro lado
# del suelo que está en el medio de la pantalla: no se ve, y la placa ya lo conoce. Medido sin nada guardado en el disco, la primera obra paraba la
# imagen tres segundos, y dos la primera vez que la cámara llegaba a unos árboles o a un pueblo.
func _ensayar(camara: Camera3D, centro: Vector3) -> void:
	if ensayo_quieto:
		return
	_ensayado += 1
	if _ensayado == A_LA_VEZ and _humos:
		_ensayo.queue_free()
		_ensayo = _humos
		_humos = null
		add_child(_ensayo)
	if _ensayado == ENSAYO:
		if _ensayo:
			_ensayo.queue_free()
			_ensayo = null
		return
	if _ensayo == null:
		_ensayo = Node3D.new()
		add_child(_ensayo)
		_ensayo.add_child(BanderasDeObra.new())
		var ya := []
		var de_piezas := {}
		for clave: String in _por_ensayar:
			var n: Edificio3D = _por_ensayar[clave].instantiate()
			var clase := _clase_de_piezas(n)       # los de las etnias tienen cada uno su material, pero para la placa son pocos programas distintos
			if de_piezas.has(clase):
				n.free()
				continue
			de_piezas[clase] = true
			_ensayo.add_child(n)
			var con: Material = n.call("ensayar")
			if con in ya:
				n.free()
				continue
			ya.append(con)
			for terminado: bool in [false, true]:      # y sin ensayar, como queda
				n = _por_ensayar[clave].instantiate()
				n.distancia_lejos = 1000.0             # está lejos: que se dibuje también lo de cerca
				_ensayo.add_child(n)
				if not terminado:
					n.call("ensayar")
		var clases := {}
		for f: Dictionary in _fichas.values():         # de los que no traen su obra (obra_sola.gd), a medio hacer y ardiendo: uno por cada clase de malla. Con uno solo no
			var n: Edificio3D = f.escena.instantiate() if f else null      # alcanza: Godot comprime unas y otras no, y para la placa son programas distintos
			if n == null:
				continue
			var nuevas := _clases_de_malla(n).filter(func(c: Array) -> bool: return not clases.has(c)) if ObraSola.hace_falta(n) else []
			if nuevas.is_empty():
				n.free()
				continue
			for c: Array in nuevas:
				clases[c] = true
			n.distancia_lejos = 1000.0
			n.etapa = 1
			_ensayo.add_child(n)
			n.mostrar_obra(0.5, false)
			n = f.escena.instantiate()
			_ensayo.add_child(n)
			n.mostrar_vida(0.1)
		for raza: int in _catalogos:         # y una casa que se construye y otra que se cae
			if not _catalogos[raza].obra in ya:
				ya.append(_catalogos[raza].obra)
				for n: Node3D in _catalogos[raza].ensayar():
					_ensayo.add_child(n)
		_ensayo.add_child((load(Edificio3D.POLVO) as PackedScene).instantiate())      # el del primer edificio que caiga
		_una_de_cada()
		# Las partículas, después y solas. Las mueve la placa con sus cuentas, y si en esos mismos cuadros tiene que armar todo lo demás, en las NVIDIA a veces se
		# pierde y el juego se cae (Xid 13): 19 de 92 partidas nuevas con todo junto, ninguna de 40 así
		_humos = Node3D.new()
		for n in _ensayo.find_children("*", "GPUParticles3D", true, false):
			n.get_parent().remove_child(n)
			n.owner = null
			_humos.add_child(n)
	_ensayo.position = _abajo(camara, centro)


# Lo mismo, para uno por piezas: las suyas, terminado, y las que se le agregan en la obra. Sin repetir, y en orden: así dos iguales dan lo mismo
func _clase_de_piezas(n: Edificio3D) -> String:
	if not n is EdificioVivo:
		return n.scene_file_path
	var d := Piezas3D.preparar(n.get_node("Piezas").datos, n.get_node("Piezas").material)
	var son := {"con el suyo": d.suyo != null}
	for c: Array in _clases_de_malla(n):
		son[str(c)] = true
	if d.escena:
		var s: Node3D = d.escena.instantiate()
		for m in ObraSola._mallas_de(s):
			for k in m.mesh.get_surface_count():
				son["%s %d" % [m.name.get_slice("_", 0), m.mesh.surface_get_format(k)]] = true
		s.free()
	var r := son.keys()
	r.sort()
	return str(r) + str(son["con el suyo"])


# Las mallas de un edificio, de cerca y de lejos, como las distingue la placa: con qué sombreador van y cómo están guardados sus vértices
func _clases_de_malla(n: Edificio3D) -> Array:
	var r := []
	var lejos: Node3D = n.modelo_lejos.instantiate() if n.modelo_lejos else Node3D.new()
	for m in ObraSola._mallas_de(n) + ObraSola._mallas_de(lejos):
		for k in m.mesh.get_surface_count():
			var de := m.get_active_material(k) as ShaderMaterial
			r.append([de.shader if de else null, m.mesh.surface_get_format(k) if m.mesh is ArrayMesh else m.mesh.get_class()])
	lejos.free()
	return r


func _dejar_de_ensayar() -> void:
	if _ensayo:
		_ensayo.queue_free()
	if _humos:
		_humos.free()                    # todavía no estaba en ningún lado
	_ensayo = null
	_humos = null


## Cuántos están peleando a menos de tantos casilleros de ahí. No sirve Ser.a_la_vista: de los que lleva Rust no se anota.
func peleando(medio: Vector3, radio: float) -> int:
	var n := 0
	for s: Ser in _seres.values():
		if s.accion == ATACA and s.ahora.distance_squared_to(Vector2(medio.x, medio.z)) < radio * radio:
			n += 1
	return n


## Todo lo que lleva el ensayo, hasta lo que todavía no puso.
func los_del_ensayo() -> Array:
	var r := []
	for de: Node in [_ensayo, _humos]:
		if de:
			r.append_array(de.find_children("*", "GeometryInstance3D", true, false))
	return r


## Si falta, o cambiaron los bordes y todavía no se dibujó con ésos.
func ensayando() -> bool:
	return _ensayado < ENSAYO or _bordes != _como_se_dibuja()


func _como_se_dibuja() -> int:
	return get_viewport().msaa_3d + Nivel3D.actual * 8


# De todo lo que está en el mapa, a la vista o no, y de lo del grupo "se_ensaya", una copia de cada clase: lo que le importa a la placa es el sombreador,
# qué trae cada vértice, si es una malla suelta o muchas iguales, y si hace sombra. De las plantas y las piedras, todas las que hay, se vean ya o no
func _una_de_cada() -> void:
	var ya := {}
	restos.preparar(gente.todas() + unidades.todas())
	var plantas := mapa.vegetacion.una_de_cada()
	for g: GeometryInstance3D in mapa.find_children("*", "GeometryInstance3D", true, false) + find_children("*", "GeometryInstance3D", true, false) + get_tree().get_nodes_in_group("se_ensaya"):
		if _ensayo.is_ancestor_of(g):
			continue
		var clase := clase_de(g)
		if clase.is_empty():
			continue
		var muchas: MultiMesh = g.multimesh if g is MultiMeshInstance3D else null
		var humo := g as GPUParticles3D
		var malla := _malla_de(g)
		if ya.has(clase):
			continue
		ya[clase] = true
		var copia: GeometryInstance3D
		if muchas:
			var una := MultiMesh.new()
			una.transform_format = muchas.transform_format
			una.use_colors = muchas.use_colors
			una.use_custom_data = muchas.use_custom_data
			una.mesh = malla
			una.instance_count = 1
			una.set_instance_transform(0, Transform3D())
			copia = MultiMeshInstance3D.new()
			copia.multimesh = una
		elif humo:
			copia = humo.duplicate()
		else:
			copia = MeshInstance3D.new()
			copia.mesh = malla
			for k in g.get_surface_override_material_count():
				copia.set_surface_override_material(k, g.get_surface_override_material(k))
		copia.material_override = g.material_override
		copia.cast_shadow = g.cast_shadow
		# al medio y achicada: un acantilado trae sus vértices en el lugar del mapa donde va, y quedaría afuera de la pantalla
		var caja := malla.get_aabb()
		var chico := minf(1.0, 3.0 / maxf(caja.get_longest_axis_size(), 0.01))
		copia.transform = Transform3D(Basis.from_scale(Vector3.ONE * chico), -caja.get_center() * chico)
		_ensayo.add_child(copia)
	for n in plantas:
		n.free()


static func _malla_de(g: GeometryInstance3D) -> Mesh:
	if g is MultiMeshInstance3D:
		return g.multimesh.mesh if g.multimesh else null
	return g.draw_pass_1 if g is GPUParticles3D else g.mesh if g is MeshInstance3D else null


## Lo que le importa a la placa de una cosa: dos de la misma clase usan los mismos programas. Vacío si no lleva malla.
static func clase_de(g: GeometryInstance3D) -> Array:
	var malla := _malla_de(g)
	if malla == null:
		return []
	var muchas: MultiMesh = g.multimesh if g is MultiMeshInstance3D else null
	var clase := [g.cast_shadow, g is GPUParticles3D, muchas != null, muchas != null and muchas.use_colors, muchas != null and muchas.use_custom_data]
	for k in malla.get_surface_count():
		var m: Material = g.material_override if g.material_override else g.get_active_material(k) if g is MeshInstance3D else malla.surface_get_material(k)
		clase.append(m.shader if m is ShaderMaterial else m)
		clase.append(malla.surface_get_format(k) if malla is ArrayMesh else malla.get_class())
	return clase


func _suelo(s: Ser, p: Vector2) -> float:
	if s.movil == 83:                # "S", un barco
		return Mapa3D.AGUA + s.vaiven * 0.4
	if p != s.pisa:                  # casi todos están quietos
		s.pisa = p
		s.piso = mapa.altura(p.x, p.y)
	if s.movil == 65:                # "A", por el aire
		return s.piso + VUELO + 0.08 * sin(_reloj * 1.7 + s.azar * TAU)
	return s.piso + s.corrido


# Lo que rueda o va en cuatro patas pisa la cuesta con las cuatro: se inclina con el suelo de adelante, de atrás y de los costados. La gente, derecha
func _acostar(s: Ser, lugar: Vector3) -> Transform3D:
	var b := Basis(Vector3.UP, s.rumbo)
	if s.clase == 72 or s.movil != 76:
		return Transform3D(b, lugar)
	var z := b.z * s.tropa.apoyo.y
	var x := b.x * s.tropa.apoyo.x
	var adelante := mapa.altura(lugar.x + z.x, lugar.z + z.z)
	var atras := mapa.altura(lugar.x - z.x, lugar.z - z.z)
	z.y = (adelante - atras) / 2.0
	x.y = (mapa.altura(lugar.x + x.x, lugar.z + x.z) - mapa.altura(lugar.x - x.x, lugar.z - x.z)) / 2.0
	var arriba := z.cross(x).normalized()
	z = z.normalized()
	lugar.y = maxf((adelante + atras) / 2.0 + s.corrido, lugar.y - 0.05)      # en el canto de la meseta, apoya la panza
	return Transform3D(Basis(arriba.cross(z), arriba, z), lugar)


func _poner_ser(s: Ser, p: Vector2, alfa: float, delta: float, de_mas := 0.0) -> void:
	if s.corrido:
		s.corrido = s.corrido * exp(-delta / ASIENTO) if absf(s.corrido) > 1e-5 else 0.0
	var lugar := Vector3(p.x, _suelo(s, p), p.y)
	s.alto = lugar.y
	lugares[s.id] = lugar
	if s.tropa:
		_poner_soldado(s, lugar, alfa, delta, de_mas)
		return
	# un marcador no se anima: apenas se hamaca al marchar, se adelanta al golpear y cae al morir
	var b := Basis(Vector3.UP, s.rumbo)
	if s.accion == MUERE:
		var caida := clampf((s.cuadro - 1 + alfa + de_mas) / 5.0, 0.0, 1.0)
		b = b * Basis(Vector3.RIGHT, -PI / 2.0 * caida * caida)
	elif s.accion == ATACA and s.golpe > 0:
		var f := clampf((s.golpe - 1 + alfa) / maxf(s.cuadros - 1, 1.0), 0.0, 1.6)
		lugar += b.z * 0.16 * sin(minf(f, 1.0) * PI) if s.forma != "barco" else Vector3.ZERO
	elif s.parada == 0 and s.clase == 72:
		b = b * Basis(Vector3.BACK, 0.07 * sin(s.andado / POR_CICLO * TAU))
	_moviles.poner("peon" if s.clase == 72 else s.forma, Transform3D(b, lugar), s.color)


# Lo coronaron, tomó un oficio o encabeza una rebelión: es otro, a veces en medio de un golpe. Lo que el cuerpo nuevo no sabe hacer, se olvida
func _cambiar_de_cuerpo(s: Ser, tropa: Tropa) -> void:
	s.tropa = tropa
	s.lucha = null
	if tropa and not tropa.clips.has(s.clip):
		s.clip = "quieto"


# Lo manchado que se lo ve, que sigue enseguida a lo que le falta de vida; y qué tan nueva es la última herida
func _su_herida(s: Ser, delta: float) -> float:
	if s.herida != s.falta:
		s.herida = move_toward(s.herida, s.falta, delta * 0.8) if s.herida else s.falta
	return s.herida


func _que_fresca(s: Ser) -> float:
	return maxf(1.0 - (sangre.reloj - s.herido_en) / Sangre3D.SECA, 0.0) if s.sangro else 0.0


# El monstruo, que casi siempre es más largo, acompaña la cuesta también en pie
func _en_la_cuesta(s: Ser, lugar: Vector3) -> void:
	var p := Vector2(lugar.x, lugar.z)
	if p.distance_squared_to(s.cuesta_en) > 0.01:
		var a := s.tropa.apoyo.x + 0.1
		s.cuesta_en = p
		s.cuesta = Vector2(mapa.altura(p.x + a, p.y) - mapa.altura(p.x - a, p.y), mapa.altura(p.x, p.y + a) - mapa.altura(p.x, p.y - a)) / (2.0 * a)
	if s.cuesta:
		s.tropa.sobre_la_cuesta(s.cuesta)


# El que cae en una cuesta queda acostado sobre ella: si no, siete segundos con medio cuerpo en el aire
func _tender(s: Ser, lugar: Vector3, t: float) -> void:
	const A := 0.35
	if t < 0.3 or mapa == null:
		return
	if s.cuesta == Vector2.INF:
		s.cuesta = Vector2(mapa.altura(lugar.x + A, lugar.z) - mapa.altura(lugar.x - A, lugar.z), mapa.altura(lugar.x, lugar.z + A) - mapa.altura(lugar.x, lugar.z - A)) / (2.0 * A)
	if s.cuesta:
		s.tropa.sobre_la_cuesta(s.cuesta * smoothstep(0.3, CAE_A_LOS, t))


# Lo de las personas en pie está también en Rust: rust/src/ubicar.rs. Lo que se cambie acá se cambia allá
func _poner_soldado(s: Ser, lugar: Vector3, alfa: float, delta: float, de_mas: float) -> void:
	var g := s.gesto
	if g and s.clase == 72 and s.parada >= PACIENCIA and s.accion != ATACA and s.accion != MUERE and not s.lucha and not s.falta and not s.cubierta and g.de == s.tropa:
		s.clip = "quieto"                # el que está sano y esperando, que son casi todos: nada de lo que sigue le toca
		lugar.x += g.corre.x
		lugar.z += g.corre.y
		g.poner(g.de, "quieto", -1.0, lugar, s.color, delta, _pasa, _reloj)
		return
	var clip := "quieto"
	var t := _reloj + s.azar * 4.0
	var talla := 1.0                 # la de la gente la sabe Gestos
	if g == null:
		talla = lerpf(0.96, 1.04, s.azar) * s.tropa.talla_de(s.azar) * float(Unidades.TALLA.get(s.tropa.name, 1.0))
	elif g.de != s.tropa:
		g.vestir(s.tropa)
	var l := s.lucha
	if s.accion == MUERE:
		clip = l.cae if l and l.cae else "morir"
		t = (s.cuadro - 1 + alfa + de_mas) * CUADRO
		if s.clase == 77:
			t = PeleaMonstruos.hasta(s, t)
		if s.clase == 87 and t > 0.1 and s.tropa.name == &"puercoespin":      # el carro explosivo
			tiros.reventar(s.id * 4 + 2, lugar + Vector3.UP * 0.35, "polvorin", s.azar)
	elif l and l.que == Pelea3D.GUARDIA:
		clip = Pelea3D.ESPERANDO[l.cuenta % 3]
		t = (l.quieto + alfa) * CUADRO      # la empieza por el principio, que es donde terminan los golpes
	elif l and l.que:
		clip = l.clip
		t = maxf(l.t0 + (l.t1 - l.t0) * alfa, 0.0)
		if l.a_destiempo or l.tarda:
			t = l.corrido(t)
	elif s.accion == ATACA:
		# de cerca, sus dos golpes se alternan: es sólo aspecto. El de lejos se llama "ballesta" en todas las razas, sea arco o lanza
		var golpe: String = _TIROS[s.tiro if s.tropa.clips.has("ballesta_3") else 0] if Gente.tira(s.raza, s.ataque) else ("atacar_1" if (s.id + s.numero / 16) % 2 else "atacar_2")
		if s.clase != 72:
			golpe = "atacar_%d" % (s.ataque + 1)      # cada ataque del original, el suyo
			if not s.tropa.clips.has(golpe):
				golpe = "atacar_1"
			if s.tropa.clips.has("atacar_estribor") and estelas.banda(s.id) < 0.0:
				golpe = "atacar_estribor"
		elif s.golpe > 0 and s.clip.begins_with("atacar") and s.tropa.clips.has(s.clip) and not golpe.begins_with("ballesta"):
			golpe = s.clip             # no cambia de golpe por la mitad
		t = maxf(s.golpe - 1 + alfa, 0.0) * CUADRO
		clip = golpe
		if s.golpe == 0 or t >= s.tropa.clips[golpe][1]:
			clip = "guardia"
			t = _reloj + s.azar * 2.0
	elif s.parada == 0 or not g and (s.accion == MARCHA or s.accion == PLAYA or s.parada < PACIENCIA) \
			or s.parada < PACIENCIA and (s.accion == MARCHA or s.accion == PLAYA):      # la persona a la que hacen esperar en el camino no se queda con un pie en el aire
		clip = "avanzar" if s.cubierta else "caminar"
		if not g:
			t = (s.andado / (s.tropa.paso * talla) + s.azar) * s.tropa.clips[clip][1]      # el más alto da el paso más largo
	elif s.cubierta:
		clip = "guardia"
	if g:                      # la gente: cómo pasa de una cosa a la otra, y cómo camina y espera cada uno
		var w := 0.0
		var inclina := Vector3.ZERO
		if l:
			var sale := l.adelanta if s.clase != 72 and l.que else 0.0 if not l.que or s.accion == MUERE else 0.42 if clip.ends_with("_l") else 0.24      # el que pelea se echa adelante: su marca, con él y no sobre el casillero
			if l.sale != sale:
				l.sale = move_toward(l.sale, sale, maxf(delta, _pasa) * (1.2 if s.clase == 72 else PeleaMonstruos.SALE_A))
			if l.sale:
				asoma[s.id] = lugar + Vector3(sin(s.rumbo), 0.0, cos(s.rumbo)) * l.sale
				if s.clase != 72:        # a la persona la adelanta su movimiento; al monstruo hay que correrlo
					lugar = asoma[s.id]
			if clip != s.clip and l.seguido and l.que and s.accion != MUERE:      # un golpe tras otro: empieza en la misma pose en que termina el anterior
				g.sin_mezclar = true
			if l.hace < Pelea3D.DURA:      # el golpe lo inclina hacia donde empuja; los pies no se mueven
				var corre := Pelea3D.sacudida(l, delta, _pasa)
				w = corre.length()
				inclina = Vector3(corre.x, -0.25 * w, corre.y)
				w /= Pelea3D.CORRE_HERIDO
		if s.falta and Tropa.con_sangre and s.tropa.con_heridas:
			w = Tropa.golpe_y_herida(_su_herida(s, delta), w, _que_fresca(s))
		elif w:
			w = Tropa.golpe_y_herida(0.0, w)
		s.clip = clip
		s.t = t
		lugar.x += g.corre.x
		lugar.z += g.corre.y
		g.poner(s.tropa, clip, t, lugar, s.color, delta, _pasa, _reloj, w, inclina)
		if s.clase != 72:
			s.donde = g.donde(lugar)
			_en_la_cuesta(s, lugar)
		elif s.accion == MUERE:
			s.donde = g.donde(lugar)
			_tender(s, lugar, t)
		return
	if clip != s.clip:
		s.clip_antes = s.clip
		s.t_antes = s.t
		s.cambio = CAMBIO if s.clip != "" else 0.0
		s.clip = clip
	s.t = t
	s.cambio = maxf(s.cambio - delta, 0.0)
	var donde := _acostar(s, lugar)
	donde.basis = donde.basis.scaled(Vector3.ONE * talla)
	s.donde = donde
	var herida := clampf(t / SE_DESHACE, 0.0, 1.0) if s.clase == 71 and clip == "morir" else 0.0
	s.tropa.poner(s.tropa.cuantos, donde, clip, t, s.color, s.azar, s.clip_antes if s.cambio > 0.0 else "", s.t_antes, s.cambio / CAMBIO, herida)
	if s.forma == "dios":
		var quien := String(s.tropa.name)
		if quien in DiosesCielo3D.DE:
			cielo.ser(s.id, s.tropa, donde, clip, t, s.azar, s.propia)
		elif quien == "kukulcan":
			de_kukulcan.ser(s.id, donde, clip, t, s.azar)
		elif quien == "isis":
			de_isis.ser(s.id, s.tropa, donde, clip, t, s.azar)
		elif PoderHumo.DE.has(quien):
			del_humo.ser(s.id, quien, donde, clip, t, s.azar)
		elif quien == JingNung3D.NOMBRE:
			sabios.dragon.ser(s.id, s.tropa, donde, clip, t, s.parada < PACIENCIA, s.azar)
		else:
			sabios.dios(s.id, s.tipo, donde, clip, t, s.parada < PACIENCIA, s.azar)
	if s.forma == "barco":
		estelas.barco(s.id, s.tropa.name, donde, s.accion == MARCHA or s.accion == PLAYA or s.parada < PACIENCIA, s.accion == MUERE, delta)


## Dónde se ve el cuerpo de esa unidad, para ponerle la marca o elegirla.
func cuerpo_de(id: int) -> Vector3:
	return asoma[id] if asoma.has(id) else lugares[id]


## A qué distancia toca un rayo a esa unidad, tal como se la ve, o INF. Sólo las que tienen modelo y no son gente: a una persona se le apunta de cerca.
func toca(id: int, desde: Vector3, rayo: Vector3) -> float:
	var s: Ser = _seres.get(id)
	return s.tropa.toca(s.donde, desde, rayo) if s and s.tropa and s.clase != 72 else INF


## La mitad de su lado más largo, en casilleros, o 0 si es gente o todavía no tiene modelo.
func largo(id: int) -> float:
	var s: Ser = _seres.get(id)
	return s.tropa.largo if s and s.tropa and s.clase != 72 else 0.0


# A quiénes les hace algo: el Sanador, a la gente propia; el Dominamentes, a la ajena (UnitGod::cast_on_unit)
func _de_un_sabio(u: PackedInt32Array, i: int, s: Ser, centro: Vector2) -> void:
	var tipo: int = DiosesSabios3D.PODER_DE[u[i + Simulacion.UNIDAD_DIOS]]
	var a: Array[int] = []
	for k in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
		var d := Vector2(mundo(u[k + Simulacion.UNIDAD_X]), mundo(u[k + Simulacion.UNIDAD_Y])) - centro
		if u[k + Simulacion.UNIDAD_CLASE] == 72 and maxf(absf(d.y), absf(d.x) + absf(d.y) * 0.5) < 4.5 \
				and (u[k + Simulacion.UNIDAD_REINO] == u[i + Simulacion.UNIDAD_REINO]) == (tipo == DiosesSabios3D.SANADOR):
			a.append(u[k + Simulacion.UNIDAD_ID])
	sabios.poder(s.id, tipo, centro, s.azar, a)


func _poner_tornados(alfa: float) -> void:
	var e := _efectos
	for i in range(0, e.size(), Simulacion.EFECTO_CAMPOS):
		if e[i + Simulacion.EFECTO_TORNADO]:
			var p := Vector2(mundo(e[i + Simulacion.EFECTO_X_ANTES]), mundo(e[i + Simulacion.EFECTO_Y_ANTES])) \
					.lerp(Vector2(mundo(e[i + Simulacion.EFECTO_X]), mundo(e[i + Simulacion.EFECTO_Y])), alfa)
			cielo.trueno.tornado(e[i + Simulacion.EFECTO_ID], p, e[i + Simulacion.EFECTO_VIDA])


# ---------- pueblos, edificios, ruinas y sitios: cambian poco

func _leer_construcciones(sim: Simulacion) -> void:
	var hay := {}
	var cambian: Array[Array] = []       # a toda velocidad, lo que hay que poner: ver _los_que_tocan()
	var firma := [sim.sitios(), _ruinas]
	_mirar_las_guaridas()
	_sin_modelo.clear()
	var recambio := false                # el que esperaba el modelo de su etnia: de a uno
	if _razas != _reyes:                 # otro rey, u otro reino
		_reyes = _razas.duplicate()
		for clave in _las_que_puede():
			_pedir(clave)
	var e := sim.edificios()
	for i in range(0, e.size(), Simulacion.EDIFICIO_CAMPOS):
		var id := e[i + Simulacion.EDIFICIO_ID]
		var en_obra := e[i + Simulacion.EDIFICIO_EN_OBRA]
		var suya := la_que_hay(e[i + Simulacion.EDIFICIO_TIPO], e[i + Simulacion.EDIFICIO_MODELO], etnia_de(id, e[i + Simulacion.EDIFICIO_REINO]))
		if suya.is_empty() and clave_de(e[i + Simulacion.EDIFICIO_TIPO], e[i + Simulacion.EDIFICIO_MODELO]):
			_sin_modelo[id] = clave_de(e[i + Simulacion.EDIFICIO_TIPO], e[i + Simulacion.EDIFICIO_MODELO])      # unos cuadros sin nada, o como estaba, y no un bloque
			hay[id] = true
			continue
		var con_modelo: bool = suya and (suya.obra or not en_obra)
		var f := [e[i + Simulacion.EDIFICIO_REINO], en_obra, e[i + Simulacion.EDIFICIO_ETAPA], con_modelo, colores[e[i + Simulacion.EDIFICIO_REINO]]]
		hay[id] = true
		if not recambio and _obras.has(id) and _obras[id].nodo and _fichas.has(_obras[id].espera):
			recambio = true
			_construir(id, f, _obras[id].espera, e.slice(i, i + Simulacion.EDIFICIO_CAMPOS), PackedInt32Array(), _obras[id].huella)
			continue
		if con_modelo and _obras.has(id) and _obras[id].nodo:      # ya está: el nodo sigue siendo el mismo
			_obras[id].firma = f
			_al_dia(id, _obras[id], e, i)
			continue
		firma.append(f)
		if not _obras.has(id) or _obras[id].firma != f:
			var h := _huella(e, i + Simulacion.EDIFICIO_X1)
			var poner := _construir.bind(id, f, suya.clave if con_modelo else "", e.slice(i, i + Simulacion.EDIFICIO_CAMPOS), PackedInt32Array(), h)
			if _de_a_uno and con_modelo:
				cambian.append([id, h, poner])
			else:
				poner.call()
	var p := sim.pueblos()
	var l := sim.lugares()
	for i in range(0, p.size(), Simulacion.PUEBLO_CAMPOS):
		var id := p[i + Simulacion.PUEBLO_ID]
		if p[i + Simulacion.PUEBLO_POBLACION] == 0 and _obras.has(id):      # se fue el último: en esta foto no es de ninguna raza, y en la próxima no está. Sigue
			hay[id] = true                 # como estaba, y despedir() lo ve irse
			continue
		var clave := "pueblo%d" % p[i + Simulacion.PUEBLO_RAZA]
		var con_modelo: bool = escenas.has(clave)
		var desde := p[i + Simulacion.PUEBLO_PRIMER_LUGAR] * Simulacion.LUGAR_CAMPOS
		var suyos := l.slice(desde, desde + p[i + Simulacion.PUEBLO_LUGARES] * Simulacion.LUGAR_CAMPOS)
		var f := [p[i + Simulacion.PUEBLO_REINO], p[i + Simulacion.PUEBLO_RAZA], 0 if con_modelo else p[i + Simulacion.PUEBLO_TRAZA], colores[p[i + Simulacion.PUEBLO_REINO]]]
		hay[id] = true
		if con_modelo and _obras.has(id) and _obras[id].nodo:      # aunque la mayoría sea otra gente: las casas que siguen, siguen
			if _de_a_uno and (_obras[id].nodo.raza != f[1] or suyos != _obras[id].lugares):
				cambian.append([id, _obras[id].huella, _pueblo_al_dia.bind(id, f, suyos)])
			else:
				_pueblo_al_dia(id, f, suyos)
			continue
		firma.append(f)
		if not _obras.has(id) or _obras[id].firma != f:
			var h := Rect2i(p[i + Simulacion.PUEBLO_X1], p[i + Simulacion.PUEBLO_Y1], 4, 4)
			var poner := _construir.bind(id, f, clave if con_modelo else "", PackedInt32Array(), suyos, h)
			if _de_a_uno and con_modelo:
				cambian.append([id, h, poner])
			else:
				poner.call()
	_los_que_tocan(cambian)
	for id: int in _obras:
		if _obras[id].nodo is Pueblo3D and _obras[id].nodo.cambio:      # las casas ya están: los árboles que caían adentro de una, se corren
			_obras[id].nodo.cambio = false
			mapa.vegetacion.acomodar(id, _obras[id].nodo)
	for id in _obras.keys():
		if not hay.has(id):
			_demoler(id)
	for i in range(0, e.size(), Simulacion.EDIFICIO_CAMPOS):
		if e[i + Simulacion.EDIFICIO_TIPO] in Mercaderia3D.EN and _obras.has(e[i + Simulacion.EDIFICIO_ID]):
			_apilar(_obras[e[i + Simulacion.EDIFICIO_ID]], e, i)
	if firma != _firma_fijos:
		_firma_fijos = firma
		_poner_marcadores(sim)


# La mercadería que tiene afuera. El edificio no se entera: puede cambiar en cada paso
func _apilar(o: Dictionary, e: PackedInt32Array, i: int) -> void:
	var pilas := Mercaderia3D.de_la_foto(e, i)
	var suya: Mercaderia3D = o.get("mercaderia")
	if pilas == (suya.pilas if suya else []):
		return
	if suya == null:
		suya = Mercaderia3D.new()
		o.mercaderia = suya
		add_child(suya)
		_apoyar(o)
	suya.mostrar(pilas, e[i + Simulacion.EDIFICIO_TIPO] == Mercaderia3D.MERCADO, o.huella.size)


func _pueblo_al_dia(id: int, firma: Array, suyos: PackedInt32Array) -> void:
	var o: Dictionary = _obras[id]
	var n: Pueblo3D = o.nodo
	o.firma = firma
	var reino := Reino.COLORES.find(firma[-1])
	if n.reino != reino:
		n.reino = reino
	var otra_gente: bool = n.raza != firma[1]
	if otra_gente:                     # la bandera, las huertas, las plantas y los adornos son de la mayoría: se mudan
		n.ser_de(_catalogos[firma[1]], firma[1])
	if otra_gente or suyos != o.lugares:
		o.lugares = suyos
		n.hora = float(sim.estado().get("cuadro", 0)) / 12.0
		n.poner(suyos, o.huella.position, se_ve(o.huella) and (not _de_a_uno or _en_la_pantalla(o.huella)))      # fuera de la pantalla, de una vez
	if n.se_mueve():
		_se_mudan[id] = n


# Lo que el edificio muestra, de su fila de la foto. El orden, que es parte del contrato: el color, la obra o la vida, y si trabaja
func _al_dia(id: int, o: Dictionary, e: PackedInt32Array, i: int) -> void:
	var n: Edificio3D = o.nodo
	var reino := Reino.COLORES.find(o.firma[-1])
	if n.reino != reino:
		n.reino = reino
		if o.get("banderas"):
			o.banderas.reino = reino
	var vida := e[i + Simulacion.EDIFICIO_VIDA]
	var parte := float(vida) / maxf(e[i + Simulacion.EDIFICIO_VIDA_MAX], 1.0)
	if e[i + Simulacion.EDIFICIO_EN_OBRA]:
		if vida > o.get("vida", vida):
			o.avanzo = _numero
		if not _en_obra.has(id):       # recién se la ve: como está, sin repetir lo que ya se hizo
			_en_obra[id] = o
			o.avance = parte
			o.trabajando = false
			n.mostrar_obra(parte, false)
			_poner_banderas(o, reino)
		o.meta = parte
		o.termina = false
	elif _en_obra.has(id):             # se terminó: la obra llega a 1, y recién ahí se la da por terminada
		o.meta = 1.0
		o.termina = true
	elif vida != o.get("vida", -1):
		n.mostrar_vida(parte)
	if n.has_method("cerca") and (_en_obra.has(id) or parte < 1.0):
		_hay_piezas = true               # si se curó y lo volvieron a romper, el nodo empieza por creerse cerca
		_por_piezas[id] = n
	else:
		_por_piezas.erase(id)
	if n.has_method("a_la_vista") and (_en_obra.has(id) or parte < 1.0):
		var ve := se_ve(o.huella)
		if ve != o.get("ve", true):
			o.ve = ve
			n.call("a_la_vista", ve)
	o.vida = vida
	o.parte = parte
	n.activo = e[i + Simulacion.EDIFICIO_ACTIVO] == 1
	_anotar_si_gira(id, n)


func _anotar_si_gira(id: int, n: Edificio3D) -> void:
	if n.gira():
		_giran[id] = n
	else:
		_giran.erase(id)


func _construir_de_a_poco(pasos: float) -> void:
	for id in _en_obra.keys():
		var o: Dictionary = _en_obra[id]
		var avance: float = lerpf(o.avance, o.meta, 1.0 - exp(-pasos / SUAVE))
		if absf(o.meta - avance) < 0.001:
			avance = o.meta
		var trabajando: bool = not o.termina and _numero - o.get("avanzo", -1000) <= RECIEN
		if avance != o.avance or trabajando != o.trabajando:
			o.avance = avance
			o.trabajando = trabajando
			o.nodo.mostrar_obra(avance, trabajando)
		if o.termina and avance >= 1.0:
			_en_obra.erase(id)
			_sacar_banderas(o)
			o.nodo.mostrar_vida(o.parte)
			_anotar_si_gira(id, o.nodo)


func _mudar(delta: float) -> void:
	for id in _se_mudan.keys():
		_se_mudan[id].a_la_vista(se_ve(_obras[id].huella))
		_se_mudan[id].mover(delta)
		if not _se_mudan[id].se_mueve():
			_se_mudan.erase(id)


# ---------- los que se van

## Después de una foto que quizá no se dibuje: despedir() los ve a todos juntos, una vez por cuadro.
func anotar_bajas(sim: Simulacion) -> void:
	_bajas.append_array(sim.bajas())


## Los que ya no existen: se quedan en la escena hasta que terminan de caerse. Ni se eligen ni ocupan lugar, que de eso se ocupa la foto. Va antes que
## Mapa3D.actualizar(), para que el suelo de abajo no cambie mientras tanto.
func paso_visto() -> int:
	return _paso_visto


func despedir(sim: Simulacion) -> void:
	if sim.numero_de_foto() == _despedidos:
		return
	_despedidos = sim.numero_de_foto()
	var b := _bajas + sim.bajas()      # si alguno está dos veces no pasa nada: la primera le saca el nodo
	_bajas.clear()
	for i in range(0, b.size(), Simulacion.BAJA_CAMPOS):
		var id := b[i + Simulacion.BAJA_ID]
		_etnias.erase(id)
		var o: Dictionary = _obras.get(id, {})
		if not o or not o.nodo or not se_ve(o.huella):      # en la niebla no se ve caer nada, y al volver ya no está
			continue
		o.nodo.pegado.assign(_pegados(id, o.huella))
		if o.nodo.has_method("a_la_vista"):      # sano y terminado no se le avisaba: quizá lo último que supo es que estaba en la niebla
			o.nodo.call("a_la_vista", true)
		if b[i + Simulacion.BAJA_MOTIVO] == Simulacion.BAJA_DESTRUIDO and o.nodo.has_method("arde") and o.nodo.call("arde"):      # si se vende, no quedan rescoldos
			tiros.quemado.quemar(o.huella)
		_dejar_caer(o.nodo, o.huella, MOTIVOS[b[i + Simulacion.BAJA_MOTIVO]])
		o.nodo = null                  # _demoler ya no lo borra
	var p := sim.pueblos()
	var siguen := {}
	for i in range(0, p.size(), Simulacion.PUEBLO_CAMPOS):
		siguen[p[i + Simulacion.PUEBLO_ID]] = true
	for id in _obras:
		var o: Dictionary = _obras[id]
		if o.nodo is Pueblo3D and not siguen.has(id) and se_ve(o.huella):      # se quedó sin gente: no deja ruina, ni hay otro motivo
			_dejar_caer(o.nodo, o.huella, "vacio")
			o.nodo = null
	if _se_van:
		var ocupa: Array[Rect2i] = []
		var e := sim.edificios()
		for i in range(0, e.size(), Simulacion.EDIFICIO_CAMPOS):
			ocupa.append(_huella(e, i + Simulacion.EDIFICIO_X1))
		for i in range(0, p.size(), Simulacion.PUEBLO_CAMPOS):
			ocupa.append(_huella(p, i + Simulacion.PUEBLO_X1))
		for v in _se_van:
			if not se_ve(v.huella):
				v.listo = true
			elif ocupa.any(func(h: Rect2i) -> bool: return h.intersects(v.huella)):
				_apurar(v)
		for k in _se_van.size() - CAEN_A_LA_VEZ:
			_se_van[k].listo = true
	_limpiar()


# Si hay otra construcción a menos de un casillero al este, al oeste, al sur y al norte de ésa
func _pegados(id: int, h: Rect2i) -> Array[bool]:
	var lados: Array[Rect2i] = [Rect2i(h.end.x, h.position.y, 2, h.size.y), Rect2i(h.position.x - 2, h.position.y, 2, h.size.y),
			Rect2i(h.position.x, h.end.y, h.size.x, 2), Rect2i(h.position.x, h.position.y - 2, h.size.x, 2)]
	var r: Array[bool] = []
	for l in lados:
		r.append(_obras.keys().any(func(otro: int) -> bool: return otro != id and _obras[otro].huella.intersects(l)))
	return r


func _dejar_caer(n: Reino, huella: Rect2i, motivo: String) -> void:
	var va := {"nodo": n, "huella": huella, "hace": 0.0, "listo": false}
	_se_van.append(va)
	n.connect("se_fue", func() -> void: va.listo = true)
	n.call("despedir", motivo)


# Construyeron encima: se va en el acto, o enseguida si la escena sabe cómo
func _apurar(v: Dictionary) -> void:
	if not v.nodo.has_method("apurar"):
		v.listo = true
	elif not v.has("hasta"):
		v.hasta = minf(v.hace + APURO, CAEN_HASTA)
		v.nodo.call("apurar")


## Si algún casillero de ahí está a la vista ahora, y no sólo explorado.
func se_ve(h: Rect2i) -> bool:
	return alguno_se_ve(sim.capa(Simulacion.CAPA_VISTA), h)


static func alguno_se_ve(vista: PackedByteArray, h: Rect2i) -> bool:
	if vista.is_empty():               # la partida ya se cerró, y lo que se estaba cayendo todavía pega contra el suelo
		return false
	for z in range(h.position.y, h.end.y):
		for x in range(h.position.x, h.end.x):
			if vista[z * Mapa3D.LADO + x] > RECORDADO:
				return true
	return false


func _pego(lugar: Vector3, fuerza: float, material: String) -> void:
	var c := Vector2i((Vector2(lugar.x, lugar.z) + Vector2.ONE * Mapa3D.MITAD).floor()).clampi(0, Mapa3D.LADO - 1)
	if se_ve(Rect2i(c, Vector2i.ONE)):
		golpe.emit(lugar, fuerza, material)


# x1, y1, x2, y2 seguidos, como van en las filas de edificios y pueblos
static func _huella(f: PackedInt32Array, i: int) -> Rect2i:
	return Rect2i(f[i], f[i + 1], f[i + 2] - f[i] + 1, f[i + 3] - f[i + 1] + 1)


# A su propio ritmo, vaya la partida a la velocidad que vaya; pero en pausa se paran
func _derrumbar(delta: float) -> void:
	if _en_pausa:
		return
	for b in _se_vuelcan.duplicate():
		if not b.caer(delta):
			_se_vuelcan.erase(b)
			b.queue_free()
	if not _se_van:
		return
	for v in _se_van:
		v.hace += delta
		if v.nodo is Pueblo3D:
			v.nodo.mover(delta)
		else:
			v.nodo.hundir(delta)
		v.listo = v.listo or v.hace > v.get("hasta", CAEN_HASTA)
	_limpiar()


func _limpiar() -> void:
	for v in _se_van:
		if v.listo:
			v.nodo.queue_free()
	_se_van = _se_van.filter(func(v: Dictionary) -> bool: return not v.listo)
	mapa.quedan.assign(_se_van.map(func(v: Dictionary) -> Rect2i: return v.huella))


## El juego se paró, o sigue: lo dice partida3d.gd en cada cuadro.
func pausar(si: bool) -> void:
	if si == _en_pausa:
		return
	_en_pausa = si
	mapa.set_process(not si)             # el pasto que vuelve donde hubo una ruina
	for o: Dictionary in _obras.values():
		if o.nodo:
			o.nodo.poner_pausa(si)
	for v in _se_van:
		v.nodo.poner_pausa(si)


# Las cuatro banderas del reino en las esquinas, como en el 2D: van con toda obra, tenga o no modelo
func _poner_banderas(o: Dictionary, reino: int) -> void:
	if o.get("banderas"):              # el bloque de yeso se rehace en cada etapa; ellas son las mismas
		o.banderas.reino = reino
		return
	o.banderas = BanderasDeObra.new(o.huella.size, reino)
	o.banderas.position = Vector3(o.centro.x, o.get("y", 0.0), o.centro.y)
	add_child(o.banderas)


# La obra terminó, o ya no está. En la niebla no se ve caer nada
func _sacar_banderas(o: Dictionary) -> void:
	var b: BanderasDeObra = o.get("banderas")
	o.banderas = null
	if b and se_ve(o.huella):
		b.soltar(mapa.altura)
		_se_vuelcan.append(b)
	elif b:
		b.queue_free()


func _demoler(id: int) -> void:
	_giran.erase(id)
	_en_obra.erase(id)
	_por_piezas.erase(id)
	_se_mudan.erase(id)
	_sacar_banderas(_obras[id])
	for n in ["nodo", "letrero", "mercaderia"]:
		if _obras[id].get(n):
			_obras[id][n].queue_free()
	_obras.erase(id)


func _construir(id: int, firma: Array, clave: String, edificio: PackedInt32Array, suyos: PackedInt32Array, huella: Rect2i) -> void:
	var fundado := not edificio and mapa.vegetacion.recien_fundado(id) and se_ve(huella)
	var banderas: BanderasDeObra
	if _obras.has(id):
		if edificio and firma[1]:
			banderas = _obras[id].get("banderas")
			_obras[id].banderas = null
		_demoler(id)
	var o := {"firma": firma, "nodo": null, "letrero": null, "huella": huella, "edificio": edificio, "lugares": suyos, "banderas": banderas, "espera": "",
			"centro": Vector2(huella.get_center()) + Vector2(huella.size % 2) * 0.5 - Vector2.ONE * Mapa3D.MITAD}
	_obras[id] = o
	if clave:
		var n: Reino
		if edificio:
			n = _fichas[clave].escena.instantiate()
			var la_suya := clave_de(edificio[Simulacion.EDIFICIO_TIPO], edificio[Simulacion.EDIFICIO_MODELO], etnia_de(id, edificio[Simulacion.EDIFICIO_REINO]))
			if la_suya in _faltan:
				o.espera = la_suya
			n.modelo = edificio[Simulacion.EDIFICIO_MODELO]
			n.huella = huella.size
			n.numero = id
			if n.has_signal("golpe"):
				n.connect("golpe", _pego)
			n.etapa = 1 if firma[1] else 0         # antes de entrar: lo que no va a mostrar, ni lo arma
			n.reino = Reino.COLORES.find(firma[-1])
		else:
			n = pueblo_de(firma[1]).instantiate()
			n.catalogos = _catalogos
			n.raza = firma[1]
			n.golpe.connect(_pego)
			n.reino = Reino.COLORES.find(firma[-1])
		add_child(n)
		n.add_to_group("construcciones")
		o.nodo = n
		o.pisado = n.find_children("suelo_*", "", true, false)
		if edificio:
			_al_dia(id, o, edificio, 0)
		else:
			n.hora = float(sim.estado().get("cuadro", 0)) / 12.0
			n.poner(suyos, huella.position, fundado, fundado)
			if n.se_mueve():
				_se_mudan[id] = n
		if _en_pausa:
			n.poner_pausa(true)
		if vestir.is_valid():
			vestir.call(n, clave, huella)
	else:
		if edificio and firma[1]:
			_poner_banderas(o, Reino.COLORES.find(firma[-1]))
		var t := Label3D.new()
		t.text = _letrero(o)
		t.font_size = 40
		t.pixel_size = 0.0075 if not edificio else 0.0085 if huella.size.x > 2 else 0.0052
		t.modulate = Color(0.16, 0.13, 0.10)
		t.outline_size = 0
		t.line_spacing = -8
		t.autowrap_mode = TextServer.AUTOWRAP_WORD
		t.width = (huella.size.x - 0.75 if edificio else 3.0) / t.pixel_size
		t.rotation_degrees.x = -90
		t.shaded = true
		t.visibility_range_end = 60.0
		t.add_to_group("marcadores")
		add_child(t)
		o.letrero = t
	_apoyar(o)


func _letrero(o: Dictionary) -> String:
	if not o.edificio:
		return sim.nombre("z", o.firma[1]).to_upper()
	return sim.nombre("f", o.edificio[Simulacion.EDIFICIO_TIPO]).to_upper() + ("\n" + sim.rotulo(Simulacion.ROTULO_EN_OBRA) if o.firma[1] else "")


## Cambió el idioma.
func renombrar() -> void:
	for o: Dictionary in _obras.values():
		if o.letrero:
			o.letrero.text = _letrero(o)


func _alto(o: Dictionary) -> float:
	var alto: float = ALTOS[o.edificio[Simulacion.EDIFICIO_TIPO]]
	return alto * (0.25 + 0.6 * o.firma[2] / maxf(o.edificio[Simulacion.EDIFICIO_ETAPAS], 1.0)) if o.firma[1] else alto


# Cuánto al sur del medio va su letrero
func _chapa(o: Dictionary) -> float:
	if not o.edificio:
		return CHAPA
	return CHAPA_DE_MERCADO if o.edificio[Simulacion.EDIFICIO_TIPO] == Mercaderia3D.MERCADO and not o.firma[1] else 0.0


func _apoyar(o: Dictionary) -> void:
	var c: Vector2 = o.centro
	var y := mapa.altura(c.x, c.y)
	if o.edificio and o.edificio[Simulacion.EDIFICIO_TIPO] == PUERTO:
		y = Mapa3D.AGUA + 0.12
	o.y = y
	if o.get("banderas"):
		o.banderas.position.y = y
	if o.get("mercaderia"):              # en el suelo; en un bloque, sobre su base, y la del mercado, que va en el medio, arriba
		o.mercaderia.position = Vector3(c.x, y + (0.0 if o.nodo else 0.15 + _alto(o) if o.edificio[Simulacion.EDIFICIO_TIPO] == Mercaderia3D.MERCADO else 0.10), c.y)
	if o.nodo:
		o.nodo.position = Vector3(c.x, y, c.y)
		# el suelo pisado sobresale de la huella: contra un acantilado o el agua quedaría en el aire
		var suelto := false
		var m: float = o.huella.size.x / 2.0 + 0.6
		for d in [Vector2(m, m), Vector2(m, -m), Vector2(-m, m), Vector2(-m, -m), Vector2(m, 0), Vector2(-m, 0), Vector2(0, m), Vector2(0, -m)]:
			suelto = suelto or absf(mapa.altura(c.x + d.x, c.y + d.y) - y) > 0.03
		for n in o.pisado:
			n.visible = not suelto
	if o.letrero:
		if o.edificio:
			o.letrero.position = Vector3(c.x, y + 0.10 + _alto(o) + 0.075, c.y + _chapa(o))
		else:
			o.letrero.position = Vector3(c.x, y + 0.095, c.y + _chapa(o))


func _reapoyar(sectores: PackedInt32Array) -> void:
	for o: Dictionary in _obras.values():
		var c: Vector2 = (o.centro + Vector2.ONE * Mapa3D.MITAD) / Relieve.SECTOR
		if sectores.has(int(c.y) * Relieve.SECTORES + int(c.x)):
			_apoyar(o)
	for s in _cuerpos:
		s.pisa = Vector2.INF
	restos.reapoyar()
	if ubicar:
		ubicar.reapoyar(sectores)
	for s: Ser in _seres.values():
		if s.en_rapido:
			continue
		s.pisa = Vector2.INF
		var c := (s.visto_en + Vector2.ONE * Mapa3D.MITAD) / Relieve.SECTOR
		if char(s.movil) == "L" and s.id in lugares and sectores.has(int(c.y) * Relieve.SECTORES + int(c.x)):
			s.corrido = s.alto - mapa.altura(s.visto_en.x, s.visto_en.y)
	_firma_fijos = []          # los marcadores, con la foto que viene


func _poner_marcadores(sim: Simulacion) -> void:
	_fijos.empezar()
	var caja := func(forma: String, c: Vector2, y: float, tamano: Vector3, color: Color, giro := 0.0) -> void:
		_fijos.poner(forma, Transform3D(Basis(Vector3.UP, giro).scaled_local(tamano), Vector3(c.x, y, c.y)), color)
	for o: Dictionary in _obras.values():
		if o.nodo:
			continue
		var c: Vector2 = o.centro
		var y: float = o.y
		var w: float = o.huella.size.x
		var h: float = o.huella.size.y
		var color: Color = o.firma[-1]
		if o.edificio:
			var alto := _alto(o)
			caja.call("bloque", c, y - 0.4, Vector3(w - 0.14, 0.5, h - 0.14), color)
			caja.call("bloque", c, y + 0.10, Vector3(w - 0.66, alto, h - 0.66), color)
			if not o.firma[1]:
				caja.call("franja", c, y + 0.10 + alto * 0.62, Vector3(w - 0.60, alto * 0.24, h - 0.60), color)
			caja.call("bloque", c, y + 0.10 + alto, Vector3(w - 0.52, 0.05, h - 0.52), color)
		else:
			caja.call("franja", c, y - 0.3, Vector3(w - 0.06, 0.34, h - 0.06), color)
			caja.call("bloque", c, y - 0.3, Vector3(w - 0.26, 0.365, h - 0.26), color)
			caja.call("bloque", c + Vector2(0, CHAPA), y - 0.3, Vector3(2.1, 0.365, 0.46), color)
			var l: PackedInt32Array = o.lugares
			for i in range(0, l.size(), Simulacion.LUGAR_CAMPOS):
				var p := Vector2(l[i + Simulacion.LUGAR_X], l[i + Simulacion.LUGAR_Y]) / 32.0 - Vector2.ONE * Mapa3D.MITAD
				match l[i + Simulacion.LUGAR_TIPO]:
					1:
						p.y -= 0.32       # el dato es el medio de la base del dibujo, que mira de frente
						caja.call("bloque", p, y + 0.06, Vector3(0.62, 0.42, 0.66), color)
						caja.call("techo", p, y + 0.48, Vector3(0.74, 0.34, 0.76), color)
					3:
						caja.call("bloque", p - Vector2(0, 0.25), y + 0.06, Vector3(0.7, 0.04, 0.5), color)
					4:
						_fijos.poner("bandera", Transform3D(Basis(), Vector3(p.x, y + 0.06, p.y)), color)
	for i in range(0, _ruinas.size(), Simulacion.RUINA_CAMPOS):
		var r := _ruinas
		if clave_de(r[i + Simulacion.RUINA_TIPO], r[i + Simulacion.RUINA_MODELO]):      # el que tiene modelo se cae solo: los escombros son para los bloques
			continue
		var w := r[i + Simulacion.RUINA_X2] - r[i + Simulacion.RUINA_X1] + 1.0
		var h := r[i + Simulacion.RUINA_Y2] - r[i + Simulacion.RUINA_Y1] + 1.0
		var c := Vector2(r[i + Simulacion.RUINA_X1] + w / 2.0, r[i + Simulacion.RUINA_Y1] + h / 2.0) - Vector2.ONE * Mapa3D.MITAD
		# escombros que se asientan: pedazos sueltos y torcidos, cada vez más bajos
		var queda := 1.0 - r[i + Simulacion.RUINA_CUADRO] / 7.0
		var azar := RandomNumberGenerator.new()
		azar.seed = r[i + Simulacion.RUINA_ID]
		for k in 14:
			var q := c + Vector2(azar.randf_range(-0.40, 0.40) * w, azar.randf_range(-0.40, 0.40) * h)
			var b := Basis.from_euler(Vector3(azar.randf_range(-0.5, 0.5), azar.randf() * TAU, azar.randf_range(-0.5, 0.5)))
			_fijos.poner("bloque" if k % 4 else "franja", Transform3D(b.scaled_local(Vector3(azar.randf_range(0.25, 0.65), azar.randf_range(0.15, 0.45), azar.randf_range(0.2, 0.5))),
					Vector3(q.x, mapa.altura(q.x, q.y) - 0.18 + 0.30 * queda, q.y)), colores[r[i + Simulacion.RUINA_REINO]])
	var s := sim.sitios()
	for i in range(0, s.size(), Simulacion.SITIO_CAMPOS):
		if s[i + Simulacion.SITIO_TIPO] == 1 or s[i + Simulacion.SITIO_TAPADO]:
			continue
		var c := Vector2(s[i + Simulacion.SITIO_X] + 0.5, s[i + Simulacion.SITIO_Y] + 0.5) - Vector2.ONE * Mapa3D.MITAD
		var pergamino := s[i + Simulacion.SITIO_TIPO] == 2
		_fijos.poner("pergamino" if pergamino else "monedas", Transform3D(Basis(Vector3.UP, 0.5), Vector3(c.x, mapa.altura(c.x, c.y), c.y)),
				Color(0.55, 0.25, 0.12) if pergamino else Color(0.95, 0.72, 0.15))
	_fijos.subir()
