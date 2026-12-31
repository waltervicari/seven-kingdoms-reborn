# «Vista clásica»: la partida sigue en el juego original, en 2D, y vuelve acá (juego/include/HandOver.h dice qué archivos se pasan). Nunca corren las dos: mientras el
# 2D está abierto, ésta espera quieta, minimizada y callada. Cada traspaso tiene su carpeta, y las partidas de quien juega no se tocan.
# Lo que se jugó en el 2D no depende de que este programa siga abierto: queda en esa carpeta y está en «Cargar» hasta que se guarda acá. GPL-3.0-or-later. Parte de 7k-moderno.
class_name VistaClasica
extends Node

const QUEDAN := 3              # copias de otras veces que nadie guardó: como AUTO3D y AUTO3D2, las últimas
const ESPERA := 60000          # milisegundos que tiene el 2D para abrir

var p: Partida3D
var fuera := false             # el 2D está abierto, o abriéndose
var no_cerrar := false                # con el 2D abierto, la X no hace nada: ver Partida3D._notification()
var tardo := {}                # milisegundos: "ida", "vuelta". Para las pruebas

var _carpeta := ""
var _proceso := 0
var _dejada := ""              # la del último traspaso, hasta que se guarde
var _sirven := {}              # [ruta, cuándo]: si se puede abrir


static var _de_prueba := false      # nada va adonde guarda quien juega


func _init(partida: Partida3D) -> void:
	p = partida
	_de_prueba = p.automatica


func _ready() -> void:
	if not p.automatica and not p.argumentos.has("menu"):
		await get_tree().process_frame      # no con call_deferred(): entraría mientras el menú espera sus imágenes, y Godot se cae
		_retomar()


# Está último en la escena, así que las teclas y el mouse le llegan antes que a nadie
func _input(_e: InputEvent) -> void:
	if fuera:
		get_viewport().set_input_as_handled()


static func _raiz() -> String:
	var pedida := OS.get_environment("SKCONFIG")
	return (pedida if pedida else OS.get_user_data_dir().path_join("pruebas") if _de_prueba else OS.get_user_data_dir()).path_join("traspaso")


static func _nueva_carpeta() -> String:
	var carpeta := _raiz().path_join("%d-%d" % [int(Time.get_unix_time_from_system() * 1000.0), OS.get_process_id()])
	DirAccess.make_dir_recursive_absolute(carpeta)
	return carpeta


## Con una partida en curso, la lleva; si no, abre el menú principal del 2D.
func ir() -> void:
	if fuera or p.interfaz.menu.empieza:
		return
	var viejas := pendientes()
	for k in viejas.size() - QUEDAN:
		_borrar(viejas[k].get_base_dir())
	for vacia in _que_quedaron():
		if not _ocupada(vacia) and _las_que_hay(vacia).is_empty():
			_borrar(vacia)
	var empezo := Time.get_ticks_msec()
	var con := p.hay_partida and p.sigue
	_carpeta = _nueva_carpeta()
	if con and not p._con_su_velocidad(p.sim.traspasar.bind(_carpeta.path_join("IDA.SAV"), p._mira())) or not _escribir_ida():
		_borrar(_carpeta)
		p.interfaz.menu.avisar(p.sim.texto("no_guardo"))
		return
	fuera = true
	_decir("clasica_abriendo")
	await get_tree().process_frame
	await get_tree().process_frame
	_proceso = _lanzar()
	while _proceso > 0 and OS.is_process_running(_proceso) and not _esta("ABIERTA.TXT") and Time.get_ticks_msec() < empezo + ESPERA:
		await get_tree().process_frame
	if not _esta("ABIERTA.TXT"):
		if _proceso > 0 and OS.is_process_running(_proceso):
			OS.kill(_proceso)
		_borrar(_carpeta)
		_seguir_aca("clasica_no_abrio")
		return
	tardo.ida = Time.get_ticks_msec() - empezo
	await _esperar(func() -> bool: return OS.is_process_running(_proceso))
	await _volver(con)


static func _juego() -> String:
	return Instalado.en("juego") if Instalado.si() else ProjectSettings.globalize_path("res://").path_join("../juego").simplify_path()


static func _programa() -> String:
	var pedido := OS.get_environment("SK_CLASICO")
	return pedido if pedido else _juego().path_join(("7kaa" if Instalado.si() else "src/7kaa") + (".exe" if OS.get_name() == "Windows" else ""))


## Si está el juego original en 2D. Si no vino, los menús no lo ofrecen.
static func hay() -> bool:
	return FileAccess.file_exists(_programa())


# SKCONFIG es sólo para el 2D: que sus partidas nuevas y sus opciones queden donde guarda éste
func _lanzar() -> int:
	var juego := _juego()
	var programa := _programa()
	if not FileAccess.file_exists(programa):
		return -1
	var pone := {"SKDATA": juego.path_join("data"), "SKCONFIG": p.interfaz.menu.carpeta_para_guardar(),
			"SKLOCALE": p.interfaz.opciones_de_idioma().get("idiomas", juego.path_join("../.sk/locale").simplify_path())}
	if Instalado.si():                 # las suyas van sólo para él: al 3D le cambiarían las del sistema
		pone.LD_LIBRARY_PATH = juego.path_join("bibliotecas")
	var habia := {}
	for k: String in pone:
		if OS.has_environment(k):
			habia[k] = OS.get_environment(k)
		OS.set_environment(k, pone[k])
	var con := PackedStringArray(["-handover", _carpeta])
	if AudioServer.get_driver_name() == "Dummy":
		con.append("-noaudio")
	var proceso := OS.create_process(programa, con)
	for k: String in pone:
		if habia.has(k):
			OS.set_environment(k, habia[k])
		else:
			OS.unset_environment(k)
	return proceso


func _escribir_ida() -> bool:
	var v := get_window()
	var dice := "idioma %s\nvelocidad %d %d\nventana %d %d %d %d\n" % [p.interfaz.idioma, p.velocidad, p._antes_de_pausa, v.position.x, v.position.y, v.size.x, v.size.y] + _quien_soy()
	var f := FileAccess.open(_carpeta.path_join("IDA.TXT"), FileAccess.WRITE)
	return f != null and f.store_string(dice + ("entera\n" if p.pantalla.completa() else "")) and f.get_error() == OK


# Mientras el otro está abierto
func _esperar(sigue: Callable) -> void:
	fuera = true
	_decir("clasica_abierta")
	var modo := get_window().mode
	var ritmo := Engine.max_fps
	no_cerrar = true                             # cerrar ésta dejaría al 2D sin adónde volver: el cartel dice cuál hay que cerrar
	AudioServer.set_bus_mute(0, true)
	Engine.max_fps = 10
	get_window().mode = Window.MODE_MINIMIZED
	while sigue.call():
		await get_tree().process_frame
	Engine.max_fps = ritmo
	AudioServer.set_bus_mute(0, false)
	no_cerrar = false
	get_window().mode = modo
	get_window().grab_focus()


# Lo que dejó el 2D: la partida, o que se la dejó. Si se cortó o vino dañada, la última que guardó solo; y si no hay ninguna, sigue la de acá, que no se movió
func _volver(con: bool) -> void:
	var empezo := Time.get_ticks_msec()
	var dice := _leer(_carpeta.path_join("VUELTA.TXT"))
	var termino := dice.has("fin")
	if not termino:
		dice = _leer(_carpeta.path_join("ABIERTA.TXT"))
	if dice.has("idioma") and dice.idioma[0] != p.interfaz.idioma:
		p.interfaz.poner_idioma(dice.idioma[0], true)
	if termino and int(dice.partida[0]) == 0:
		_borrar(_carpeta)
		_seguir_aca("")
		if con:
			p.dejar()
		return
	_decir("preparando")
	await get_tree().process_frame
	await get_tree().process_frame
	var anterior := _dejada            # empezar() la olvida
	var que := "clasica_vino_mala" if _esta("VUELTA.SAV") else "clasica_se_corto"
	for cual: String in ["VUELTA.SAV", "SOLA.SAV", "IDA.SAV"]:
		if not _esta(cual) or cual == "IDA.SAV" and p.hay_partida or not await _cargar(_carpeta.path_join(cual), con, dice):
			continue
		if anterior:
			_borrar(anterior)
		_dejada = _carpeta
		tardo.vuelta = Time.get_ticks_msec() - empezo
		_seguir_aca({"VUELTA.SAV": "", "SOLA.SAV": que, "IDA.SAV": que + "_ida"}[cual])
		if cual == "VUELTA.SAV":
			p.interfaz.menu.cerrar()
		return
	if p.hay_partida and not _esta("SOLA.SAV") and not _esta("VUELTA.SAV"):      # si están y no se pudieron abrir, que no se pierdan
		_borrar(_carpeta)
	_seguir_aca(que + ("_ida" if con else "_nada"))


# La cámara queda a la altura que estaba, y lo que es sólo del 3D (los campos, los caídos, lo mojado, lo elegido) como estaba, si es el mismo mapa: en el 2D se pudo
# abrir otra partida. Lo que pasó mientras tanto en el 2D cuenta: los cuerpos vuelven más viejos
func _cargar(ruta: String, con: bool, dice: Dictionary) -> bool:
	var c := [p.camara.ancho, p.camara.grados, p.camara.giro]
	var semilla: int = p.sim.estado().semilla if con and p.hay_partida else -1
	var archivo := p.archivo
	var miraba := p.camara.blanco
	var anotada := p.sim.vista() if semilla >= 0 else Vector2i(-1, -1)      # la que se llevó el 2D: en casilleros enteros, y sin salirse de su mapa
	var elegido := _lo_elegido() if semilla >= 0 else []
	if dice.has("semilla") and int(dice.semilla[0]) == semilla:
		p.mapa.anotar_en(ruta)
		Caidos3D.anotar(p, ruta, _ritmo(dice))
	if not await p.empezar_de_a_poco({"partida": ruta}):
		return false
	p.archivo = archivo if int(p.sim.estado().semilla) == semilla else ""
	if con:
		var ahi := miraba if semilla >= 0 and int(p.sim.estado().semilla) == semilla and p.sim.vista() == anotada else p.camara.blanco
		p.camara.mirar(ahi.x, ahi.y, c[0], c[1], c[2])
		if int(p.sim.estado().semilla) == semilla:
			_elegir(elegido)
	if dice.has("velocidad"):
		p.velocidad = int(dice.velocidad[0])
		p._antes_de_pausa = p.velocidad if p.velocidad else maxi(int(dice.velocidad[1]), 1)
		p.interfaz.barra.velocidad()
	return true


# A cuántos pasos por segundo se jugó en el 2D: la velocidad con la que volvió. A toda velocidad no se sabe
static func _ritmo(dice: Dictionary) -> float:
	var v := int(dice.velocidad[0]) if dice.has("velocidad") else 0
	if v == 0 and dice.has("velocidad"):
		v = int(dice.velocidad[1])
	return float(v) if v > 0 and v < Partida3D.SIN_LIMITE else Partida3D.NORMAL


# [clase, [[recno, quién es]]]. El id no sirve: es de esta vez. Y un recno se vuelve a usar, así que se mira que sea el mismo
func _lo_elegido() -> Array:
	var e := p.interfaz.eleccion
	return [e.clase, e.ids.filter(p.interfaz.indice.esta).map(func(id: int) -> Array: return [p.interfaz.indice.recno(id), _quien_es(e.clase, id)])] if e.clase else []


func _quien_es(clase: String, id: int) -> Array:
	var f := p.interfaz.indice.filas(clase)
	var k := p.interfaz.indice.fila(id)
	match clase:
		"u": return [f[k + Simulacion.UNIDAD_TIPO], f[k + Simulacion.UNIDAD_RAZA], f[k + Simulacion.UNIDAD_NOMBRE]]
		"e": return [f[k + Simulacion.EDIFICIO_TIPO], f[k + Simulacion.EDIFICIO_X1], f[k + Simulacion.EDIFICIO_Y1]]
		"p": return [f[k + Simulacion.PUEBLO_NOMBRE], f[k + Simulacion.PUEBLO_X1], f[k + Simulacion.PUEBLO_Y1]]
	return [f[k + Simulacion.SITIO_TIPO], f[k + Simulacion.SITIO_X], f[k + Simulacion.SITIO_Y]]


func _elegir(eran: Array) -> void:
	if eran.is_empty():
		return
	var son: Array[int] = []
	for q: Array in eran[1]:
		var id := p.interfaz.indice.id_de(eran[0], q[0])
		if id and _quien_es(eran[0], id) == q[1]:
			son.append(id)
	if son:
		p.interfaz.eleccion.elegir(eran[0], son)
		p.interfaz.eleccion.revisar()


# ---------- la que se está jugando, por si la que se va a abrir falla

## La aparta en una carpeta como las del traspaso: si el programa se cortara, la próxima vez está en «Cargar». Vacío si no se pudo.
func apartar() -> Dictionary:
	var antes := _carpeta
	_carpeta = _nueva_carpeta()
	var c := p.camara
	var copia := {"carpeta": _carpeta, "dejada": _dejada, "archivo": p.archivo, "velocidad": p.velocidad, "antes_de_pausa": p._antes_de_pausa, "suya": p.sim.estado().velocidad, "mira": c.blanco, "camara": [c.ancho, c.grados, c.giro]}
	var bien := _escribir_ida() and p._con_su_velocidad(p.sim.traspasar.bind(_carpeta.path_join("IDA.SAV"), p._mira()))
	if not bien:
		_borrar(_carpeta)
	_carpeta = antes
	return copia if bien else {}


## Ya no hace falta.
func soltar(copia: Dictionary) -> void:
	if copia:
		_borrar(copia.carpeta)


## Sigue la que se apartó, como estaba. Si no se pudo, está en «Cargar».
func devolver(copia: Dictionary, opciones: Dictionary) -> bool:
	var ruta: String = copia.carpeta.path_join("IDA.SAV")
	p.mapa.anotar_en(ruta)
	Caidos3D.anotar(p, ruta)
	var con := {"partida": ruta, "velocidad": copia.suya}
	if opciones.has("config"):
		con.config = opciones.config
	if not p.empezar(con, 0):
		FileAccess.open(copia.carpeta.path_join("ABIERTA.TXT"), FileAccess.WRITE)      # sin nada: ya no la tiene nadie, y figura
		return false
	_dejada = copia.dejada
	p.archivo = copia.archivo
	p.camara.mirar(copia.mira.x, copia.mira.y, copia.camara[0], copia.camara[1], copia.camara[2])
	p.velocidad = copia.velocidad
	p._antes_de_pausa = copia.antes_de_pausa
	p.interfaz.barra.velocidad()
	_borrar(copia.carpeta)
	return true


func _seguir_aca(aviso: String) -> void:
	fuera = false
	_proceso = 0
	p.interfaz.menu.empieza = false
	p.interfaz.menu.abrir()
	if aviso:
		p.interfaz.menu.avisar(p.sim.texto(aviso))


func _decir(que: String) -> void:
	p.interfaz.menu.empieza = true
	p.interfaz.menu.avisar(p.sim.texto(que))


## Se dejó esa partida sin guardarla: la copia queda en «Cargar», y ya no es de la que siga.
func olvidar() -> void:
	_dejada = ""


## La partida ya está en otro archivo: la copia que quedó de la última vuelta no hace falta.
func ya_se_guardo() -> void:
	if _dejada:
		_borrar(_dejada)
		_dejada = ""


# ---------- si este programa se cerró mientras el 2D seguía, o hay otro abierto

# El 2D de antes, si sigue abierto, es el que tiene la partida: se lo espera en vez de empezar otra. Pero si el 3D que lo abrió también sigue, vuelve a ése
func _retomar() -> void:
	var en_otra := false
	for carpeta in _que_quedaron():
		if _vive_el_3d(carpeta):
			en_otra = en_otra or _ocupada(carpeta)
		elif _vive_el_2d(carpeta) and _anotarse(carpeta):
			_carpeta = carpeta
			await _esperar(func() -> bool: return _vive_el_2d(carpeta))
			await _volver(false)
			return
	if en_otra:
		p.interfaz.menu.avisar(p.sim.texto("clasica_en_otra"), 3600000)      # hasta que se toque algo: tarda más en mirarla que en abrir


# Desde ahora vuelve a éste, y un tercero lo sabe
func _anotarse(carpeta: String) -> bool:
	var queda := ""
	for r in FileAccess.get_file_as_string(carpeta.path_join("IDA.TXT")).split("\n", false):
		if not r.begins_with("frente "):
			queda += r + "\n"
	var f := FileAccess.open(carpeta.path_join("NUEVA3D.TXT"), FileAccess.WRITE)
	if f == null or not f.store_string(queda + _quien_soy()):
		return false
	f.close()
	return DirAccess.rename_absolute(carpeta.path_join("NUEVA3D.TXT"), carpeta.path_join("IDA.TXT")) == OK


## Para la lista de «Cargar»: la copia de la que se está jugando no figura hasta que se la deja sin guardar, o el programa se corta.
func para_cargar() -> PackedStringArray:
	var hay := PackedStringArray()
	for ruta in pendientes():
		if ruta.get_base_dir() != _dejada:
			hay.append(ruta)
	return hay


## Si esa partida es una copia de éstas: su archivo se llama VUELTA.SAV o algo así, que a quien juega no le dice nada.
static func es_copia(ruta: String) -> bool:
	return ruta.begins_with(_raiz() + "/")


## Las partidas que quedaron de un traspaso y nadie tiene abiertas.
func pendientes() -> PackedStringArray:
	var hay := PackedStringArray()
	for carpeta in _que_quedaron():
		var cual := "" if _ocupada(carpeta) else _la_ultima(carpeta)
		if cual:
			hay.append(carpeta.path_join(cual))
	return hay


# La más nueva que se puede abrir. Si no sirve ninguna, la más nueva igual: al elegirla se avisa, y es mejor que hacerla desaparecer
func _la_ultima(carpeta: String) -> String:
	var hay := _las_que_hay(carpeta)
	for cual in hay:
		var esta := [carpeta.path_join(cual), FileAccess.get_modified_time(carpeta.path_join(cual))]
		if hay.size() > 1 and not _sirven.has(esta):
			_sirven[esta] = p._sirve(esta[0], {})
		if _sirven.get(esta, true):
			return cual
	return hay[0] if hay else ""


# De la más nueva a la más vieja. IDA.SAV es la que vale si se cortaron los dos antes de que el 2D guardara
static func _las_que_hay(carpeta: String) -> Array[String]:
	var hay: Array[String] = ["VUELTA.SAV", "SOLA.SAV", "IDA.SAV"]
	return hay.filter(func(cual: String) -> bool: return FileAccess.file_exists(carpeta.path_join(cual)))


static func _que_quedaron() -> PackedStringArray:
	var hay := PackedStringArray()
	if DirAccess.dir_exists_absolute(_raiz()):
		for c in DirAccess.get_directories_at(_raiz()):
			if FileAccess.file_exists(_raiz().path_join(c).path_join("IDA.TXT")):
				hay.append(_raiz().path_join(c))
	hay.sort()                     # llevan la hora: la más vieja, primera
	return hay


# El 2D la está jugando, o abriéndola
static func _ocupada(carpeta: String) -> bool:
	return _vive_el_2d(carpeta) or not FileAccess.file_exists(carpeta.path_join("ABIERTA.TXT")) and _vive_el_3d(carpeta)


# Los números de proceso se vuelven a usar: tiene que ser uno que se abrió con esa carpeta
static func _vive_el_2d(carpeta: String) -> bool:
	return _del_proceso(int(_leer(carpeta.path_join("ABIERTA.TXT")).get("proceso", ["0"])[0]), "cmdline").contains(carpeta)


# Y éste, uno que empezó en el mismo momento que el que se anotó
static func _vive_el_3d(carpeta: String) -> bool:
	var quien: Array = _leer(carpeta.path_join("IDA.TXT")).get("frente", [])
	return quien.size() == 2 and quien[1] != "no" and quien[1] == _empezo(int(quien[0]))      # sin /proc es siempre "no": no se sabe, y la partida tiene que figurar


static func _quien_soy() -> String:
	return "frente %d %s\n" % [OS.get_process_id(), _empezo(OS.get_process_id())]


# Cuándo empezó un proceso (man proc_pid_stat, el campo 22). Si ya terminó, "no"
static func _empezo(proceso: int) -> String:
	var dice := _del_proceso(proceso, "stat")
	var partes := dice.substr(dice.rfind(")") + 2).split(" ")     # el nombre, entre paréntesis, puede tener cualquier cosa
	return partes[19] if partes.size() > 19 and not partes[0] in ["Z", "X"] else "no"


# Los de /proc dicen que miden cero: hay que leerlos hasta que se terminen
static func _del_proceso(proceso: int, cual: String) -> String:
	var f := FileAccess.open("/proc/%d/%s" % [proceso, cual], FileAccess.READ) if proceso > 0 else null
	if f == null:
		return ""
	var lee := PackedByteArray()
	while not f.eof_reached() and lee.size() < 8192:
		var b := f.get_8()
		lee.append(b if b else 32)
	return lee.get_string_from_utf8()


# ---------- los archivos

func _esta(cual: String) -> bool:
	return FileAccess.file_exists(_carpeta.path_join(cual))


# Cada renglón, una palabra y sus valores
static func _leer(ruta: String) -> Dictionary:
	var d := {}
	if FileAccess.file_exists(ruta):
		for r in FileAccess.get_file_as_string(ruta).split("\n", false):
			var partes := r.split(" ")
			d[partes[0]] = partes.slice(1)
	return d


# Sólo lo que pone el traspaso: si hay otra cosa, la carpeta queda
static func _borrar(carpeta: String) -> void:
	for a in DirAccess.get_files_at(carpeta):
		if a.get_extension() in ["TXT", "SAV", "TRASPASO", "CAMPO", "CAIDOS"]:
			DirAccess.remove_absolute(carpeta.path_join(a))
	DirAccess.remove_absolute(carpeta)
