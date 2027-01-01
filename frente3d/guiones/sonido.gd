# Lo que se oye en la partida en 3D. Qué suena, con cuánto volumen y de qué lado lo decide el código del 2D, adentro del puente
# (puente/sim/sonidos.cpp), mirando el casillero del medio de la pantalla; acá sólo se toca. Los archivos son los del juego, leídos en
# el momento: no hay ninguna copia. La música es la de la versión original, si está instalada (SK_MUSICA, la pone ./sk ver3d).
#
#   sonido.empezar()                 una partida nueva: calla lo que venía de la otra
#   sonido.elegida(id)               el jugador eligió algo con el mouse: contesta, si es suyo
#   sonido.orden(cual, datos)        el jugador dio una orden: contesta la unidad, o hace clic el botón, como en el 2D
#   sonido.golpe(lugar, fuerza, material)   una piedra o una viga que pega, en una obra o en un derrumbe. Es lo único que el 2D no tiene: van aparte,
#                                    en sus propias voces, para que nunca le saquen el lugar a uno del juego. El derrumbe en sí lo sigue haciendo FIRM_DIE
#
# NO SE CAMBIA EL VOLUMEN NI EL CANAL DE ALGO QUE YA SUENA, ni se usa AudioStreamPlayer3D, que lo hace solo en cada cuadro: Godot borra los
# datos viejos mientras el hilo del sonido los puede estar copiando, y el programa se cierra (godotengine/godot#124217). Los canales no pasan
# por ahí. Lo vigila ./sk probar sonido3d.
#
# Para las pruebas, con anotar en true, pedidos junta un renglón por sonido. GPL-3.0-or-later. Parte de 7k-moderno.
class_name Sonido3D
extends Node

const VOCES := 24                  # las del 2D (OpenALAudio): si no alcanzan, cada sonido se oye una sola vez, el más fuerte
const CALLADO := -100.0            # decibeles
const APAGAR := 200.0              # decibeles por segundo que baja lo que se repite cuando termina: sin un chasquido
const LADOS := 20                  # canales a cada costado, además del medio: hasta 0,2 decibeles de diferencia. Un casillero son 5, o menos
const SE_REPITEN: Array[String] = ["RAIN", "WIND", "FIRE"]
const TEMAS: Array[String] = ["WAR", "NORMAN", "MAYA", "GREEK", "VIKING", "PERSIAN", "CHINESE", "JAPANESE", "WIN", "LOSE"]      # Music, OMUSIC.cpp

# Qué clic hace cada orden en los paneles del 2D. Las que no están son mudas, o las contesta la unidad
const PRENDE := "TURN_ON"
const APAGA := "TURN_OFF"
const TIRA := "PULL_MAN"
static var CLICS := {
	Simulacion.ORDEN_PREMIAR: PRENDE, Simulacion.ORDEN_ASCENDER: PRENDE, Simulacion.ORDEN_DEGRADAR: APAGA, Simulacion.ORDEN_DEJAR_DE_ESPIAR: APAGA,
	Simulacion.ORDEN_DESEMBARCAR: PRENDE,
	Simulacion.ORDEN_PREMIAR_EN_EDIFICIO: PRENDE, Simulacion.ORDEN_MUDAR_TRABAJADOR: TIRA, Simulacion.ORDEN_TRAER_GENTE: TIRA, Simulacion.ORDEN_MIGRAR: TIRA,
	Simulacion.ORDEN_TIRAR_MERCADERIA: APAGA, Simulacion.ORDEN_CAMBIAR_REPOSICION: APAGA, Simulacion.ORDEN_INVESTIGAR: PRENDE,
	Simulacion.ORDEN_INVESTIGAR_EN_TODAS: PRENDE, Simulacion.ORDEN_FABRICAR: PRENDE, Simulacion.ORDEN_QUITAR_DE_LA_COLA: APAGA,
	Simulacion.ORDEN_PRODUCIR: PRENDE, Simulacion.ORDEN_ENTRENAR: PRENDE, Simulacion.ORDEN_QUITAR_ENTRENAMIENTO: APAGA,
	Simulacion.ORDEN_COBRAR_IMPUESTO: PRENDE, Simulacion.ORDEN_SUBVENCIONAR: PRENDE, Simulacion.ORDEN_IMPUESTO_AUTOMATICO: APAGA, Simulacion.ORDEN_SUBVENCION_AUTOMATICA: APAGA,
}
# Las que prenden o apagan, y cuál de sus datos lo dice
static var SEGUN_EL_DATO := {Simulacion.ORDEN_AGRESIVAS: 0, Simulacion.ORDEN_AVISAR_DESERCION: 0, Simulacion.ORDEN_DEFENDER: 1, Simulacion.ORDEN_PRODUCIR_SOLA: 1, Simulacion.ORDEN_ENLAZAR_EDIFICIOS: 2,
	Simulacion.ORDEN_ENLAZAR_EDIFICIO: 2, Simulacion.ORDEN_ENLAZAR_PUEBLO: 2}
# De qué suena cada material: el golpe chico y el grande, de los que ya trae el juego. Una tela no hace ruido
const GOLPES := {"piedra": ["ET_A1", "WP_A_DIE"], "madera": ["ARR_HIT", "MA_A1"], "teja": ["RO_A1", "RO_A1"], "metal": ["NO_A1", "NO_A1"],
	"hueso": ["ARR_HIT", "MA_A1"], "barro": ["ET_A1", "WP_A_DIE"], "cuero": ["ARR_HIT", "MA_A1"]}      # la nieve cae callada
const GRANDE := 0.6                # con cuánta fuerza pasa de uno a otro
const VOCES_DE_GOLPES := 4
const ENTRE_GOLPES := 0.11         # segundos, por lo menos, entre dos cualquiera, y el doble entre dos del mismo material: no se amontonan
const BAJA_POR_CASILLERO := 1.0    # decibeles, como PosVolume y RelVolume (OVOLUME.cpp): a 40 casilleros ya no se oye
const SE_OYE_HASTA := 40.0

# El juego hace sonar cada arma cuando la hoja va por el aire, de uno a tres pasos antes de que saque vida, según la etnia. Acá la hoja llega justo cuando la saca (pelea3d.gd):
# cuántos pasos espera cada sonido para que lo más fuerte caiga en ese momento. PE_A1 es de los persas y de los zulúes, y va al medio de los dos.
# Queda a menos de medio paso; el segundo ataque griego, que suena con el mismo nombre que el primero, un paso tarde
const ESPERA := {"NO_A1": 1.0, "MA_A1": 1.2, "GR_A1": 1.4, "VI_A1": 2.0, "PE_A1": 2.5, "JA_A1": 2.9, "CH_A1": 2.0}

# A las que contesta la unidad: "¡Sí, señor!"
static var CONTESTA := [Simulacion.ORDEN_MANDAR, Simulacion.ORDEN_ASENTAR, Simulacion.ORDEN_CONSTRUIR, Simulacion.ORDEN_VOLVER_AL_FUERTE, Simulacion.ORDEN_PODER_DIVINO,
	Simulacion.ORDEN_PARADA]

var p: Partida3D
var efectos := 100                 # de 0 a 100; 0 es silencio
var musica := 100
var anotar := false
var pedidos := PackedStringArray()

var golpes := PackedStringArray()  # lo mismo que pedidos, de los golpes: aparte, porque el 2D no los tiene

var _voces: Array[AudioStreamPlayer] = []
var _esperan := []                 # [en qué paso, nombre, decibeles, paneo]
var _de_golpes: Array[AudioStreamPlayer] = []
var _pegan := {}                   # material -> [decibeles, fuerza, paneo]: de los que esperan, el que más se oye
var _ultimo_golpe := {}            # material -> cuándo sonó; "" es el último de todos
var _reloj := 0.0
var _bucles := {}                  # "RAIN" -> AudioStreamPlayer
var _fuerza: Dictionary[String, AudioEffectAmplify] = {}      # el volumen de cada uno de esos, en su canal: va de a poco, sin chasquidos
var _ondas := {}                   # nombre -> AudioStreamWAV, o null si no está
var _tema := AudioStreamPlayer.new()
var _que_tema := 0
var pidio := 0                     # el último tema que se pidió, esté o no la música: para la prueba
var _carpeta := ""


func _init(partida: Partida3D) -> void:
	p = partida


func _ready() -> void:
	_armar_canales()
	for k in VOCES:
		_voces.append(AudioStreamPlayer.new())
		add_child(_voces[k])
	for k in VOCES_DE_GOLPES:
		_de_golpes.append(AudioStreamPlayer.new())
		add_child(_de_golpes[k])
	_tema.finished.connect(_otro_tema)
	add_child(_tema)
	_carpeta = OS.get_environment("SK_MUSICA") if OS.has_environment("SK_MUSICA") else Instalado.musica()
	if not p.argumentos.has("prueba") and not p.argumentos.has("captura") and not p.argumentos.has("secuencia"):
		var c := ConfigFile.new()
		if c.load(Interfaz3D.AJUSTES) == OK:
			efectos = c.get_value("sonido", "efectos", efectos)
			musica = c.get_value("sonido", "musica", musica)
	poner_volumen(efectos, musica, false)


## Efectos y Musica, con el volumen que elige el jugador; y adentro de Efectos, uno fijo por cada costado y uno por cada sonido que se repite.
## Van todos juntos: add_bus() y set_bus_send() no esperan al hilo del sonido, y también cierran el programa.
func _armar_canales() -> void:
	var canales := [["Efectos", "Master", null], ["Musica", "Master", null]]
	for k in range(-LADOS, LADOS + 1):
		var costado := AudioEffectPanner.new()
		costado.pan = float(k) / LADOS
		canales.append(["Lado%d" % k, "Efectos", costado])
	for nombre in SE_REPITEN:
		_fuerza[nombre] = AudioEffectAmplify.new()
		_fuerza[nombre].volume_db = CALLADO
		canales.append([nombre, "Efectos", _fuerza[nombre]])
	canales.append(["Intro", "Musica", null])      # con el volumen de la música; el suyo baja al saltearla
	var todos := AudioBusLayout.new()        # el 0 es Master
	for k in canales.size():
		todos.set("bus/%d/name" % (k + 1), canales[k][0])
		todos.set("bus/%d/send" % (k + 1), canales[k][1])
		if canales[k][2]:
			todos.set("bus/%d/effect/0/effect" % (k + 1), canales[k][2])
			todos.set("bus/%d/effect/0/enabled" % (k + 1), true)
	AudioServer.set_bus_layout(todos)


func poner_volumen(de_efectos: int, de_musica: int, recordar := true) -> void:
	efectos = de_efectos
	musica = de_musica
	for par: Array in [["Efectos", efectos], ["Musica", musica]]:
		var bus := AudioServer.get_bus_index(par[0])
		AudioServer.set_bus_mute(bus, par[1] == 0)
		AudioServer.set_bus_volume_db(bus, linear_to_db(maxf(par[1] / 100.0, 0.001)))
	if recordar:
		var c := ConfigFile.new()
		c.load(Interfaz3D.AJUSTES)
		c.set_value("sonido", "efectos", efectos)
		c.set_value("sonido", "musica", musica)
		c.save(Interfaz3D.AJUSTES)


func callar() -> void:
	_tema.stop()
	for v in _voces + _de_golpes:
		v.stop()
	_pegan.clear()
	_esperan.clear()
	for nombre: String in _bucles:
		_bucles[nombre].stop()
		_fuerza[nombre].volume_db = CALLADO      # la próxima vez, que no empiece con el volumen de ésta


func _exit_tree() -> void:
	callar()


func empezar() -> void:
	callar()
	p.sim.sonidos(0, 0, 0, 0)        # lo que pasó al adelantar la partida, que se pierda
	tema(0)
	for k in range(0, p.sim.reinos().size(), Simulacion.REINO_CAMPOS):
		if p.sim.reinos()[k + Simulacion.REINO_RECNO] == p.sim.estado().jugador:
			var raza := p.sim.reinos()[k + Simulacion.REINO_RAZA]
			tema(raza + 1 if raza <= 7 else 0)      # el de su pueblo; de los tres nuevos no hay
	if not _tema.playing:
		_otro_tema()


func _process(delta: float) -> void:
	if p.hay_partida:
		oir(delta)
		_golpear(delta)
	elif not _tema.playing and p.interfaz.menu.visible and not p.preparando and not p.intro:      # entre una partida y otra, no
		tema(1)


## El casillero del medio de la pantalla: desde ahí se mide todo.
func donde() -> Vector2i:
	return Vector2i((p.camara.blanco + Vector2.ONE * Mapa3D.MITAD).floor())


func oir(delta: float) -> void:
	var d := donde()
	var libres := VOCES
	if not anotar:
		for v in _voces:
			libres -= int(v.playing)
	var s := p.sim.sonidos(d.x, d.y, roundi(p.camara.giro), libres)
	for k in range(0, s.size(), Simulacion.SONIDO_CAMPOS):
		var nombre := p.sim.nombre("s", s[k + Simulacion.SONIDO_CUAL])
		var volumen := s[k + Simulacion.SONIDO_VOLUMEN]
		if s[k + Simulacion.SONIDO_TIPO] == Simulacion.SUENA_SIN_PARAR:
			_sin_parar(nombre, volumen / 100.0, s[k + Simulacion.SONIDO_VUELVE], delta)
		elif (ESPERA.has(nombre) or p.entidades.pelea.monstruos.suenan.has(nombre)) and not anotar:      # si lo pidió un monstruo, cuánto le falta lo sabe él
			_esperan.append([p.pasos + p.entidades.pelea.monstruos.suenan.get(nombre, ESPERA.get(nombre, 0.0)), nombre, volumen / 100.0, s[k + Simulacion.SONIDO_PANEO] / 10000.0])
		else:
			tocar(nombre, volumen / 100.0, s[k + Simulacion.SONIDO_PANEO] / 10000.0)
	p.entidades.pelea.monstruos.suenan.clear()
	if _esperan:
		var va := p.pasos + p.alfa
		for q: Array in _esperan:
			if q[0] <= va:
				tocar(q[1], q[2], q[3])
		_esperan = _esperan.filter(func(q: Array) -> bool: return q[0] > va)


## Ya se sabe que el jugador lo está viendo: lo mira entidades3d.gd. Suena en el próximo cuadro, si le toca.
func golpe(lugar: Vector3, fuerza: float, material: String) -> void:
	var va := (Vector2(lugar.x, lugar.z) - p.camara.blanco).rotated(deg_to_rad(p.camara.giro))
	var lejos := maxf(absf(va.x), absf(va.y))
	if not GOLPES.has(material) or lejos > SE_OYE_HASTA:
		return
	var decibeles := -lejos * BAJA_POR_CASILLERO + lerpf(-26.0, -9.0, clampf(fuerza, 0.0, 1.0))
	if decibeles > _pegan.get(material, [CALLADO])[0]:
		_pegan[material] = [decibeles, fuerza, clampf(va.x / 100.0, -1.0, 1.0)]


# De los que pegaron desde el último, sólo el que más se oye de cada material, y de a uno
func _golpear(delta: float) -> void:
	_reloj += delta
	if _pegan.is_empty() or _reloj - _ultimo_golpe.get("", -9.0) < ENTRE_GOLPES:
		return
	var cual := ""
	for m: String in _pegan:
		if _reloj - _ultimo_golpe.get(m, -9.0) >= 2.0 * ENTRE_GOLPES and (cual == "" or _pegan[m][0] > _pegan[cual][0]):
			cual = m
	if cual == "":
		return
	var este: Array = _pegan[cual]
	_pegan.clear()                   # los que esperaban, ya pasaron
	_ultimo_golpe[cual] = _reloj
	_ultimo_golpe[""] = _reloj
	var nombre: String = GOLPES[cual][int(este[1] >= GRANDE)]
	if anotar:
		golpes.append("%d %s %s %d" % [p.pasos, cual, nombre, roundi(este[0] * 100.0)])
	for v in _de_golpes:
		if not v.playing:
			_en_un_costado(v, onda(nombre), este[0], este[2])
			return


## Cuánto va a cada parlante de un sonido de un canal. El 2D lo pone en (20 * paneo, 0, -1) y lo deja en manos de OpenAL, que además de
## correrlo lo baja con la distancia: a 9 casilleros ya sale todo por un lado, y a la mitad. Medido con pruebas/eventos/openal.cpp.
static func lados(paneo: float) -> Vector2:
	var x := 20.0 * paneo
	var a := clampf(atan(x) * 1.5, -PI / 2.0, PI / 2.0)
	var medio := 0.5 + 0.0956 * cos(a)
	return Vector2(medio - sin(a) / 2.0, medio + sin(a) / 2.0) / sqrt(1.0 + x * x)


## Lo mismo para lo que suena en el medio, en decibeles. Los de dos canales OpenAL los deja como están, sin correrlos ni bajarlos.
static func _en_el_medio(o: AudioStreamWAV) -> float:
	return 0.0 if o.stereo else linear_to_db(lados(0.0).x)


## El único lugar donde un reproductor recibe volumen y canal: callado, y después de stop(), que lo suelta de lo que tocaba. Que playing sea
## false no alcanza: el hilo del sonido puede estar terminando con él.
func _arrancar(quien: AudioStreamPlayer, que: AudioStream, canal: String, decibeles: float) -> void:
	quien.stop()
	quien.stream = que
	quien.bus = canal
	quien.volume_db = decibeles
	quien.play()


## paneo: de -1, a la izquierda, a 1.
func tocar(nombre: String, decibeles := 0.0, paneo := 0.0) -> void:
	if anotar:
		pedidos.append("%d %s %d %d" % [p.pasos, nombre, roundi(decibeles * 100.0), roundi(paneo * 10000.0)])
	var o := onda(nombre)
	if not o:
		return
	for v in _voces:
		if not v.playing:
			_en_un_costado(v, o, decibeles, paneo)
			return


func _en_un_costado(quien: AudioStreamPlayer, o: AudioStreamWAV, decibeles: float, paneo: float) -> void:
	if o:
		var l := Vector2.ONE if o.stereo else lados(paneo)
		var costado := (l.y - l.x) / (l.y + l.x)      # el canal deja 1 - costado a la izquierda y 1 + costado a la derecha
		_arrancar(quien, o, "Lado%d" % roundi(costado * LADOS), decibeles + linear_to_db((l.x + l.y) / 2.0))


func _sin_parar(nombre: String, decibeles: float, vuelve: int, delta: float) -> void:
	if anotar:
		pedidos.append("%d ~%s %d 0" % [p.pasos, nombre, roundi(decibeles * 100.0)])
	var b: AudioStreamPlayer = _bucles.get(nombre)
	if decibeles <= CALLADO:
		if b and b.playing:
			_fuerza[nombre].volume_db -= APAGAR * delta
			if _fuerza[nombre].volume_db < -60.0:
				b.stop()
		return
	if not b and onda(nombre):
		b = AudioStreamPlayer.new()
		b.stream = onda(nombre).duplicate()
		b.stream.loop_mode = AudioStreamWAV.LOOP_FORWARD
		b.stream.loop_begin = vuelve
		b.stream.loop_end = roundi(b.stream.get_length() * b.stream.mix_rate)
		add_child(b)
		_bucles[nombre] = b
	if b:
		_fuerza[nombre].volume_db = decibeles + _en_el_medio(b.stream)
		if not b.playing:
			_arrancar(b, b.stream, nombre, 0.0)


func onda(nombre: String) -> AudioStreamWAV:
	if not _ondas.has(nombre):
		var datos := p.sim.onda(nombre)
		_ondas[nombre] = AudioStreamWAV.load_from_buffer(datos) if datos else null
		if not _ondas[nombre]:
			push_error("no está el sonido ", nombre)
	return _ondas[nombre]


# ---------- lo que hace el jugador

## Contesta la que se tocó, si quedó elegida; si no, la que manda.
func elegida(tocada := 0) -> void:
	var e := p.interfaz.eleccion
	if e.ids and e.clase != "s":
		p.sim.hablar(Simulacion.VOZ_ELEGIDA, e.clase, p.interfaz.indice.recno(tocada if tocada in e.ids else e.ids[0]))


## Después de darla. La partida recién la cumple en el paso que sigue: el contratado todavía está en la posada, y el botón, como estaba.
func orden(cual: int, datos := PackedInt32Array()) -> void:
	if cual in CONTESTA:
		var e := p.interfaz.eleccion
		if e.clase == "u" and e.ids:
			p.sim.hablar(Simulacion.VOZ_ORDEN, "u", p.interfaz.indice.recno(e.ids[0]))
	elif cual == Simulacion.ORDEN_CONTRATAR:
		p.sim.hablar(Simulacion.VOZ_CONTRATADA, "e", datos[0], datos[1])
	elif cual == Simulacion.ORDEN_CARGAR_EN_PARADA:
		var a := p.sim.acciones("u", PackedInt32Array([datos[0]]))
		for k in range(0, a.size(), Simulacion.ACCION_CAMPOS):
			if a[k] == cual and a.slice(k + 1, k + 4) == datos.slice(0, 3):
				tocar(APAGA if a[k + Simulacion.ACCION_VALOR] else PRENDE)
	elif cual == Simulacion.ORDEN_QUITAR_PARADA:      # el 2D prende con los barcos y apaga con las caravanas
		var f := p.interfaz.indice.fila(p.interfaz.indice.id_de("u", datos[0]))
		tocar(PRENDE if p.interfaz.indice.unidades[f + Simulacion.UNIDAD_MOVIL] == 83 else APAGA)
	elif cual in SEGUN_EL_DATO:
		tocar(PRENDE if datos[SEGUN_EL_DATO[cual]] else APAGA)
	elif CLICS.has(cual):
		tocar(CLICS[cual])


# ---------- la música

## --con_musica: para ver las opciones enteras en una PC donde no está
func hay_musica() -> bool:
	return p.argumentos.has("con_musica") or _carpeta != "" and FileAccess.file_exists(_carpeta.path_join(TEMAS[0] + ".WAV"))


## De 1 a 10, como en Music::play. 0, o uno que no hay: silencio.
func tema(cual: int) -> void:
	pidio = cual
	_tema.stop()
	_que_tema = 0
	var ruta := _carpeta.path_join(TEMAS[cual - 1] + ".WAV") if _carpeta and cual >= 1 and cual <= TEMAS.size() else ""
	if ruta and FileAccess.file_exists(ruta):
		var o := AudioStreamWAV.load_from_file(ruta)
		_arrancar(_tema, o, "Musica", _en_el_medio(o))
		_que_tema = cual


# Terminó: otro de los siete pueblos (Music::random_bgm_track). En el menú, el de la portada otra vez
func _otro_tema() -> void:
	if not p.hay_partida:
		if not p.preparando:             # como en _process()
			tema(1)
		return
	var cual := randi_range(2, 8)
	tema(cual if cual != _que_tema else 2 + (cual - 1) % 7)
