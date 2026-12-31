# Las actualizaciones: al llegar al menú pregunta en GitHub si hay una versión más nueva, y si la persona dice que sí, baja sólo lo que cambió, arma los archivos
# nuevos al lado de los de siempre, los comprueba uno por uno y recién ahí los cambia, todos o ninguno. Lo que publica: herramientas/instalador/publicar.py.
# No manda nada: es una consulta a una página, y se apaga en las opciones. Lo que baja va firmado: sin la firma de LLAVE no se toca ningún archivo.
# No puede nombrar ninguna clase que use la biblioteca del puente, ni instalado.gd tampoco: si un corte la dejó sin poner, no abrirían, y es acá donde se arregla.
# Sólo en un juego instalado. Las partidas están en otra carpeta y no se tocan. GPL-3.0-or-later. Parte de 7k-moderno.
class_name Actualizador
extends Node

signal cambio

const PAGINA := "https://github.com/waltervicari/seven-kingdoms-reborn"
const AVISO := PAGINA + "/releases/latest/download/actualizacion.json"
const LLAVE := """-----BEGIN PUBLIC KEY-----
MIIBojANBgkqhkiG9w0BAQEFAAOCAY8AMIIBigKCAYEAyJSdBlrull1p/60x4z9V
u8usPS9JNuWGVBYLPVDuFtfk0pufUon754ZFUp5yDLRdfN7eM1KtQ9TET8dQ2FTr
Z5JEtcbP96L/+7ZQ5FwZgph/uG4Wt+z23RfDPixieyHhDWekwgyCzYzY32nfdcC0
Jdcmg6GxnNA+Cw2Hp02dO0QJjyC+GXRgtkFhCa9ojc0b3Jux27+/zNc89FRm/InZ
em3rwrLEFaTjXau3ZAprYhSnRsfc6qUKrsCKfh8kID0sFEJW1IhX+U7GCakOsH21
rjlE3r+4j5DNasp4kSSexHNLHA3e8avckrjryj6dJYlovGupATd+1qalBAHJ8DFm
0I5Su8YJC6yg6fbaq7NyOVE/7PoM/dyiQbJ4Uh7NRmXKM5TY+w7ckvZ5E9L1sDwY
1JOuhG0XzJ2ZeCFRzeyeNmgq4jl6OPGeTcWCG3snHUf0iYAyIgtomTDEKKRpAEg/
kGBetHb5TWzJIN8cVAddnNFFI7Zcpl3J8uPJSIrEjs5tAgMBAAE=
-----END PUBLIC KEY-----
"""      # la pública: la otra mitad la tiene sólo quien publica, y nunca está en el repositorio
const MARCA := "7KSALTO1"
const APARTE := ".actualizacion"          # adentro de la carpeta del juego: en el mismo disco, así cambiar un archivo por otro es un solo paso
const TROZO := 1 << 22
const OTRA := "hay otra copia abierta"
const ESPERA := 15000                     # milisegundos que una copia espera a que otra termine un cambio

enum { NADA, HAY, BAJANDO, ARMANDO, LISTA, FALLO }

# Son pocos y sólo de acá: en los idiomas que faltan, en inglés
const DICE := {
	"en": {"hay": "New version: %s", "pregunta": "Version %s is available.\n\n%s\n\nThe download is %s. Your saved games are kept. Download it now?", "bajando": "Downloading… %d %%", "armando": "Preparing…", "lista": "Restart to update",
		"reiniciar": "Version %s is ready.\n\nThe game will close and open again. Restart now?", "fallo": "The update failed. Nothing was changed.\n\nOpen the download page?", "entera": "Version %s is available.\n\n%s\n\nIt has to be downloaded from the web page and installed over this one. Your saved games are kept. Open the page?",
		"buscar": "Look for updates", "quieto": "Updating is not possible right now: another copy of the game is open, or something is blocking it.\n\nOpen the download page?"},
	"es": {"hay": "Versión nueva: %s", "pregunta": "Está la versión %s.\n\n%s\n\nLa descarga es de %s. Tus partidas quedan. ¿Bajarla ahora?", "bajando": "Bajando… %d %%", "armando": "Preparando…", "lista": "Reiniciar y actualizar",
		"reiniciar": "La versión %s está lista.\n\nEl juego se cierra y se abre de nuevo. ¿Reiniciar ahora?", "fallo": "La actualización falló. No se cambió nada.\n\n¿Abrir la página de descargas?", "entera": "Está la versión %s.\n\n%s\n\nHay que bajarla de la página e instalarla encima de ésta. Tus partidas quedan. ¿Abrir la página?",
		"buscar": "Buscar actualizaciones", "quieto": "Ahora no se puede actualizar: hay otra copia del juego abierta, o algo lo impide.\n\n¿Abrir la página de descargas?"},
	"de": {"hay": "Neue Version: %s", "pregunta": "Version %s ist verfügbar.\n\n%s\n\nDer Download ist %s groß. Spielstände bleiben erhalten. Jetzt herunterladen?", "bajando": "Lädt… %d %%", "armando": "Wird vorbereitet…", "lista": "Neu starten",
		"reiniciar": "Version %s ist bereit.\n\nDas Spiel wird beendet und neu gestartet. Jetzt neu starten?", "fallo": "Das Update ist fehlgeschlagen. Es wurde nichts geändert.\n\nDownload-Seite öffnen?", "entera": "Version %s ist verfügbar.\n\n%s\n\nSie muss von der Webseite geladen und über diese installiert werden. Spielstände bleiben erhalten. Seite öffnen?",
		"buscar": "Nach Updates suchen", "quieto": "Das Update ist gerade nicht möglich: Das Spiel ist noch einmal geöffnet, oder etwas blockiert es.\n\nDownload-Seite öffnen?"},
	"it": {"hay": "Nuova versione: %s", "pregunta": "È disponibile la versione %s.\n\n%s\n\nIl download è di %s. Le tue partite salvate restano. Scaricarla ora?", "bajando": "Download… %d %%", "armando": "Preparazione…", "lista": "Riavvia e aggiorna",
		"reiniciar": "La versione %s è pronta.\n\nIl gioco si chiude e si riapre. Riavviare ora?", "fallo": "L'aggiornamento non è riuscito. Non è stato modificato nulla.\n\nAprire la pagina dei download?", "entera": "È disponibile la versione %s.\n\n%s\n\nVa scaricata dalla pagina web e installata sopra questa. Le tue partite salvate restano. Aprire la pagina?",
		"buscar": "Cerca aggiornamenti", "quieto": "Ora non è possibile aggiornare: un'altra copia del gioco è aperta, o qualcosa lo impedisce.\n\nAprire la pagina dei download?"}}

var estado := NADA
var nueva := {}                # lo que dice el aviso de la versión nueva
var parte := 0                 # cuánto se bajó, en porcentaje
var error := ""                # qué falló, para el registro
var aviso := AVISO             # las pruebas ponen otro
var programa := OS.get_executable_path()      # se anota al abrir: en Linux, cuando cambiar() lo mueve, el sistema contesta la ruta nueva, y se abriría el viejo
var carpeta := programa.get_base_dir()
var version: String = ProjectSettings.get_setting("application/config/version")
var llave_publica := LLAVE      # las pruebas ponen otra
var sistema := "windows" if OS.get_name() == "Windows" else "linux"

var _pide: HTTPRequest
var _mide := 1
var _hilo: Thread
# Quien escucha en el número de esta carpeta tiene el turno, y es la única copia del juego que toca APARTE. Las demás se conectan con ella, y así sabe que están.
# Si una muere, el sistema cierra lo suyo. De la clase y no de cada uno: arranque.gd lo abre antes que nada, y dura lo que dura el juego
static var _turno := TCPServer.new()
static var _otras: Array[StreamPeerTCP] = []      # las que se conectaron con ésta
static var _con: StreamPeerTCP                    # la conexión con la que tiene el turno, si no es ésta
static var _se_va := false
var trabado := false           # hay un cambio que no se pudo terminar ni deshacer
var quieto: bool:              # eso, o el turno lo tiene otra copia: acá no se busca ni se borra nada
	get: return trabado or Instalado.si() and (not _turno.is_listening() or _empezado())
var espera := false            # está todo listo, pero hay otra copia abierta: se cambia la próxima vez que se abra una sola
var reabre := false            # al abrir terminó o deshizo un cambio, y hay que abrir de nuevo
var sale := func() -> void: get_tree().quit()      # el juego pone la suya, que espera a lo que se esté leyendo
var _hechos := 0               # cuántos archivos se movieron
var _veces := 20               # cuántas veces insiste con un archivo que no se deja mover, cada 100 ms


static func dice(idioma: String, que: String) -> String:
	return DICE.get(idioma, DICE.en)[que]


## 1.10.0 es más nueva que 1.9.2
static func mas_nueva(a: String, b: String) -> bool:
	var x := a.split(".")
	var y := b.split(".")
	for k in maxi(x.size(), y.size()):
		var p := int(x[k]) if k < x.size() else 0
		var q := int(y[k]) if k < y.size() else 0
		if p != q:
			return p > q
	return false


static func en_megas(mide: int) -> String:
	return "%d MB" % maxi(1, ceili(mide / 1e6))


## Para una captura del menú: --actualizacion=0 (no se puede: con --menu=buscar_actualizaciones), 1 (HAY), 2, 4 o 5, sin preguntar nada a nadie
static func de_muestra(cual: int) -> Actualizador:
	var a := Actualizador.new()
	a.estado = cual as int
	a.trabado = cual == NADA
	a.parte = 42
	a.version = "1.0"
	a.nueva = {"version": "1.1", "notas": {"en": "Multiplayer on Windows, and more detailed buildings.", "es": "Multijugador en Windows, y edificios con más detalle.", "de": "Mehrspielermodus unter Windows und detailliertere Gebäude."},
			"sistemas": {a.sistema: {"saltos": {"1.0": {"mide": 38_000_000}}}}}
	return a


func _ready() -> void:
	_pide = HTTPRequest.new()
	_pide.use_threads = true
	add_child(_pide)
	set_process(false)
	if Instalado.si():
		trabado = _tomar_turno() and _terminar()
		if reabre:
			_reabrir.call_deferred()
		Instalado.acomodar_acceso()


func _tomar_turno() -> bool:
	return _turno.is_listening() or _turno.listen(_numero(), "127.0.0.1") == OK


func _numero() -> int:
	return 20000 + carpeta.hash() % 10000


## Que se sepa que esta copia está abierta: toma el turno o, si es de otra, se conecta con ella. La llama arranque.gd todo el tiempo, por si la otra se cierra
func anunciar() -> void:
	if _se_va:
		return
	if _tomar_turno():
		_con = null
		_hay_otras()
		return
	if _con:
		_con.poll()
		if _con.get_status() in [StreamPeerTCP.STATUS_CONNECTED, StreamPeerTCP.STATUS_CONNECTING]:
			return
	_con = StreamPeerTCP.new()
	_con.connect_to_host("127.0.0.1", _numero())


func _hay_otras() -> bool:
	while _turno.is_connection_available():
		_otras.append(_turno.take_connection())
	_otras.assign(_otras.filter(func(o: StreamPeerTCP) -> bool:
		o.poll()
		return o.get_status() == StreamPeerTCP.STATUS_CONNECTED))
	return not _otras.is_empty()


# Si la que tenía el turno se acaba de cerrar, las que quedan tardan medio segundo en conectarse con ésta
func _sola() -> bool:
	for vez in 15:
		if _hay_otras():
			return false
		OS.delay_msec(100)
	return true


func _soltar_turno() -> void:
	_se_va = true
	_turno.stop()
	_otras.clear()
	_con = null


## Lo primero que corre, desde arranque.gd: si quedó un cambio a medias, lo termina o lo deshace, abre de nuevo y se va sin seguir. El resto del juego puede no
## abrir: sin la biblioteca del puente, o con una de otra versión, casi ningún guion compila.
## Si lo está terminando otra copia, espera: lo que ésta ya abrió es de antes. Y si quedó una actualización lista porque había otra abierta, la pone
func retomar() -> void:
	anunciar()      # antes de mirar: quien cambia empieza por viejo/ y después mira si hay otras, y así una de las dos ve a la otra
	for vez in 20:
		if not _con or _con.poll() != OK or _con.get_status() != StreamPeerTCP.STATUS_CONNECTING:
			break
		OS.delay_msec(10)
	var hasta := Time.get_ticks_msec() + ESPERA
	var espere := false
	while _empezado() and not _tomar_turno() and Time.get_ticks_msec() < hasta:
		espere = true
		OS.delay_msec(100)
	if _empezado() and _turno.is_listening():
		var de: Variant = _indice().get("de")
		_terminar()
		reabre = reabre or de == version and not _empezado()      # lo hizo otra mientras ésta abría: lo que leyó puede ser de antes
	elif _preparada() and _turno.is_listening() and _sola():
		var mal := cambiar() if _entero(_indice()) else "algo de lo bajado se dañó"
		reabre = not mal
		if mal and mal != OTRA and not _empezado():
			_limpiar()
	if reabre or espere and not _empezado():
		_soltar_turno()
		_abrir_otro()
		OS.kill(OS.get_process_id())      # todavía no hay nada que cerrar, y quit() dejaría que se cargue todo


func _exit_tree() -> void:
	if _hilo:
		_hilo.wait_to_finish()


## Pregunta si hay una más nueva. Sin internet, o si algo no cierra, no dice nada: se juega igual
func buscar() -> void:
	if quieto or estado != NADA or _pide.get_http_client_status() != HTTPClient.STATUS_DISCONNECTED:
		return
	_pide.timeout = 15.0
	_pide.download_file = ""
	if _pide.request(aviso) != OK:
		return
	var r: Array = await _pide.request_completed
	if r[0] != HTTPRequest.RESULT_SUCCESS or r[1] != 200:
		return
	var datos := abrir_aviso(r[3])
	if datos and mas_nueva(str(datos.get("version", "0")), version) and (datos.get("sistemas", {}) as Dictionary).has(sistema):
		nueva = datos
		_pasar(HAY)


## El aviso, si la firma es de la llave que trae el juego; si no, vacío
func abrir_aviso(crudo: PackedByteArray) -> Dictionary:
	var sobre: Variant = JSON.parse_string(crudo.get_string_from_utf8())
	if not sobre is Dictionary or not sobre.get("datos") is String or not sobre.get("firma") is String:
		return {}
	var llave := CryptoKey.new()
	if llave.load_from_string(llave_publica, true) != OK:
		return {}
	if not Crypto.new().verify(HashingContext.HASH_SHA256, (sobre.datos as String).sha256_buffer(), Marshalls.base64_to_raw(sobre.firma), llave):
		push_warning("Actualizador: el aviso no tiene la firma del juego")
		return {}
	var datos: Variant = JSON.parse_string(sobre.datos)
	return datos if datos is Dictionary else {}


## El paquete chico, de esta versión a la nueva; vacío, si no hay o no se puede escribir en la carpeta del juego: entonces va el instalador entero
func salto() -> Dictionary:
	if not nueva or not _se_puede_escribir():
		return {}
	return nueva.sistemas[sistema].get("saltos", {}).get(version, {})


func notas(idioma: String) -> String:
	var n: Dictionary = nueva.get("notas", {})
	return str(n.get(idioma, n.get("en", ""))).left(180)


func bajar() -> void:
	var s := salto()
	if estado != HAY or not s:
		return
	if _preparada() and _indice().a == nueva.version:      # la bajó otra copia, y no se pudo poner
		_pasar(ARMANDO)
		_hilo = Thread.new()
		_hilo.start(_armar.bind(func() -> String: return "" if _entero(_indice()) else "algo de lo bajado se dañó"))
		return
	_limpiar()
	if DirAccess.dir_exists_absolute(_en("viejo")):      # no se dejó borrar, y parecería un cambio empezado
		_fallar("queda algo de la vez anterior")
		return
	DirAccess.make_dir_recursive_absolute(carpeta.path_join(APARTE))
	_pide.timeout = 0.0
	_pide.download_file = carpeta.path_join(APARTE).path_join("salto")
	if _pide.request(s.url) != OK:
		_fallar("no se pudo pedir")
		return
	parte = 0
	_mide = int(s.mide)
	_pasar(BAJANDO)
	set_process(true)
	var r: Array = await _pide.request_completed
	set_process(false)
	if r[0] != HTTPRequest.RESULT_SUCCESS or r[1] != 200:
		_fallar("la descarga dio %d, %d" % [r[0], r[1]])
		return
	_pasar(ARMANDO)
	_hilo = Thread.new()
	_hilo.start(_armar.bind(armar_en.bind(_pide.download_file, s)))


func _process(_d: float) -> void:
	var hay := int(_pide.get_downloaded_bytes() * 100.0 / maxf(1.0, float(_mide)))
	if hay != parte:
		parte = mini(hay, 100)
		cambio.emit()


# En el hilo: cada archivo nuevo, entero y comprobado, en APARTE/nuevo
func _armar(como: Callable) -> void:
	var mal: String = como.call()
	(func() -> void:
		_hilo.wait_to_finish()
		_hilo = null
		if mal:
			_fallar(mal)
		else:
			_pasar(LISTA)).call_deferred()


func armar_en(de: String, s: Dictionary) -> String:
	if FileAccess.get_sha256(de) != s.sha256:
		return "lo bajado no es lo publicado"
	var f := FileAccess.open(de, FileAccess.READ)
	if not f or f.get_buffer(MARCA.length()).get_string_from_ascii() != MARCA:
		return "no es un paquete"
	var mide := f.get_32()
	var indice: Dictionary = JSON.parse_string(f.get_buffer(mide).get_string_from_utf8())
	var datos := f.get_position()
	if indice.de != version:
		return "es para la versión %s" % indice.de
	for ruta: String in indice.borrar + indice.archivos.map(func(a: Dictionary) -> String: return a.ruta):
		if not _es_de_aca(ruta):
			return "ruta de afuera: %s" % ruta
	for a: Dictionary in indice.archivos:
		a.agrega = not FileAccess.file_exists(carpeta.path_join(a.ruta))
		var viejo := FileAccess.open(carpeta.path_join(a.ruta), FileAccess.READ)
		var queda := carpeta.path_join(APARTE).path_join("nuevo").path_join(a.ruta)
		DirAccess.make_dir_recursive_absolute(queda.get_base_dir())
		var w := FileAccess.open(queda, FileAccess.WRITE)
		if not w:
			return "no se puede escribir %s" % a.ruta
		for p: Array in a.partes:      # [0, desde, cuánto]: del archivo que ya está. [1, desde, apretado, suelto]: del paquete
			if int(p[0]) == 0:
				if not viejo:
					return "falta %s" % a.ruta
				viejo.seek(int(p[1]))
				var falta := int(p[2])
				while falta > 0:
					var b := viejo.get_buffer(mini(falta, TROZO))
					if not b:
						return "%s es más corto" % a.ruta
					w.store_buffer(b)
					falta -= b.size()
			else:
				f.seek(datos + int(p[1]))
				w.store_buffer(f.get_buffer(int(p[2])).decompress(int(p[3]), FileAccess.COMPRESSION_DEFLATE))
		w.close()
		if w.get_error() != OK and w.get_error() != ERR_FILE_EOF or FileAccess.get_sha256(queda) != a.sha256:
			return "%s no quedó como el publicado" % a.ruta
		if a.get("ejecuta", false) and OS.get_name() != "Windows":
			FileAccess.set_unix_permissions(queda, 0x1ed)      # 755
	var g := FileAccess.open(_en("indice"), FileAccess.WRITE)
	if not g:
		return "no se puede escribir"
	g.store_string(JSON.stringify(indice))
	g.close()
	if FileAccess.get_file_as_string(_en("indice")) != JSON.stringify(indice):      # el disco lleno
		return "no se pudo escribir el índice"
	# que esté todo en el disco antes de cambiar nada, por si se corta la luz. En Windows no hay con qué
	if sistema == "linux" and not (_correr("sync", ["-f", _en("indice")]) or _correr("sync", [])):
		return "no se pudo asegurar en el disco"
	return ""


## Cambia los archivos y abre el juego de nuevo. Si uno no se deja, vuelven todos los de antes. Si hay otra copia abierta no cambia nada, que leería el .pck nuevo
## como si fuera el de antes: queda «espera», y se cambia al tocar de nuevo o la próxima vez que se abra una sola
func reiniciar() -> void:
	if estado != LISTA:
		return
	var mal := cambiar()
	espera = mal == OTRA
	if espera:
		FileAccess.open(_en("espera"), FileAccess.WRITE)
		return
	if mal:
		_fallar(mal)
		return
	_reabrir()


func _reabrir() -> void:
	_soltar_turno()
	_abrir_otro()
	sale.call()


func _abrir_otro() -> void:
	var con := OS.get_cmdline_args()
	if OS.get_cmdline_user_args():      # lo que va después de «--» viene aparte
		con.append("--")
		con.append_array(OS.get_cmdline_user_args())
	OS.create_process(programa, con)


# Si quedó un cambio de archivos sin terminar
func _empezado() -> bool:
	return DirAccess.dir_exists_absolute(_en("viejo")) and FileAccess.file_exists(_en("indice"))


# Si hay una actualización de esta versión, entera y aceptada, que no se puso porque había otra copia abierta
func _preparada() -> bool:
	return FileAccess.file_exists(_en("espera")) and not DirAccess.dir_exists_absolute(_en("viejo")) and _indice().get("de") == version


## Pone cada archivo de nuevo/ en su lugar y guarda el de antes en viejo/. Se puede cortar en cualquier momento: con lo que queda en APARTE, _terminar() sigue
## donde estaba. En Linux nunca falta ninguno; en Windows, el que se está cambiando falta un instante
func cambiar() -> String:
	var indice := _indice()
	if not indice:
		return "falta el índice"
	for resto: String in ["listo", "vuelve"]:      # si quedó de otra vez, al abrir se tomaría por terminado o por deshecho
		DirAccess.remove_absolute(_en(resto))
		if FileAccess.file_exists(_en(resto)) or DirAccess.dir_exists_absolute(_en(resto)):
			return "no se pudo borrar %s" % resto
	for ruta in _en_orden(indice):
		if not FileAccess.file_exists(_en("nuevo").path_join(ruta)):
			return "falta %s" % ruta
	DirAccess.make_dir_recursive_absolute(_en("viejo"))
	if _hay_otras():      # recién ahora: la que se abra desde acá ve viejo/, y espera
		DirAccess.remove_absolute(_en("viejo"))
		return OTRA
	return _seguir(indice)


# Desde que está viejo/, hay un cambio empezado. También si lo empezó la 1.0
func _seguir(indice: Dictionary) -> String:
	DirAccess.make_dir_recursive_absolute(_en("viejo"))
	for ruta in _en_orden(indice):
		if not _poner(ruta):
			return _deshacer(ruta)
	for ruta: String in indice.borrar:
		if FileAccess.file_exists(carpeta.path_join(ruta)) and not _mover(carpeta.path_join(ruta), _en("viejo").path_join(ruta)):
			return _deshacer(ruta)
	if sistema == "linux":      # en Windows no hay con qué asegurar el disco: al abrir se comprueba siempre. Y si no se puede escribir, también
		FileAccess.open(_en("listo"), FileAccess.WRITE)
	_anotar_version(indice.a)
	return ""


# La que se ve en «Aplicaciones instaladas», de Windows
func _anotar_version(cual: String) -> void:
	if sistema == "windows":
		OS.execute("reg", ["add", "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\7k-moderno", "/v", "DisplayVersion", "/d", cual, "/f"])


# Al final, y seguidos, los que hacen falta para abrir: las bibliotecas, el programa y el .pck
func _en_orden(indice: Dictionary) -> Array[String]:
	var grupos: Array = [[], [], [], []]
	for a: Dictionary in indice.archivos:
		var r: String = a.ruta
		grupos[3 if r.ends_with(".pck") else 2 if r == programa.get_file() else 1 if ".so" in r or r.ends_with(".dll") else 0].append(r)
	var todos: Array[String] = []
	for g: Array in grupos:
		todos.append_array(g)
	return todos


func _poner(ruta: String) -> bool:
	var nuevo := _en("nuevo").path_join(ruta)
	var esta := carpeta.path_join(ruta)
	var viejo := _en("viejo").path_join(ruta)
	if not FileAccess.file_exists(nuevo):      # ya se puso: lo comprobó cambiar() o _entero()
		return true
	if FileAccess.file_exists(esta) and not FileAccess.file_exists(viejo):
		if sistema == "linux":      # el mismo archivo con otro nombre o, si el disco no sabe, una copia: así el de siempre no falta nunca
			var copia := _en("copia")
			if not (_correr("cp", ["-plf", esta, copia]) or _correr("cp", ["-pf", esta, copia])) or not _mover(copia, viejo):
				return false
		elif not _mover(esta, viejo):
			return false
	return _mover(nuevo, esta)


# OS.execute no sirve: pasa por la terminal, y una carpeta con «$» en el nombre llega cambiada
func _correr(programa_de_linux: String, con: Array[String]) -> bool:
	var pid := OS.create_process(programa_de_linux, con)
	while pid > 0 and OS.is_process_running(pid):
		OS.delay_msec(1)
	return pid > 0 and OS.get_process_exit_code(pid) == 0


# En Windows, el antivirus puede tener agarrado un archivo un instante. Y un programa abierto no se puede pisar, pero sí cambiar de nombre
func _mover(desde: String, hasta: String) -> bool:
	DirAccess.make_dir_recursive_absolute(hasta.get_base_dir())
	for vez in _veces:
		var sobra := _en("sobra-%d" % Time.get_ticks_usec()) if sistema == "windows" and FileAccess.file_exists(hasta) else ""
		if not sobra or DirAccess.rename_absolute(hasta, sobra) == OK:
			if DirAccess.rename_absolute(desde, hasta) == OK:
				_hechos += 1
				return true
			if sobra:
				DirAccess.rename_absolute(sobra, hasta)
		OS.delay_msec(100)
	return false


func _deshacer(cual: String) -> String:
	return "no se pudo cambiar %s" % cual + ("" if _volver() else ", y falta deshacer: sigue al abrir de nuevo")


# Vuelven los de antes. Al primero que no se deja, para: queda todo en APARTE, y se sigue la próxima vez que se abra
func _volver() -> bool:
	if not FileAccess.open(_en("vuelve"), FileAccess.WRITE):
		return false
	var indice := _indice()
	var agrega: Array = indice.archivos.filter(func(a: Dictionary) -> bool: return a.get("agrega", false)).map(func(a: Dictionary) -> String: return a.ruta)
	var rutas: Array = indice.borrar + _en_orden(indice)
	rutas.reverse()
	for ruta: String in rutas:
		var esta := carpeta.path_join(ruta)
		var hay := FileAccess.file_exists(esta)
		if hay and FileAccess.file_exists(_en("nuevo").path_join(ruta)):      # no se llegó a cambiar
			continue
		if FileAccess.file_exists(_en("viejo").path_join(ruta)):
			if not _mover(_en("viejo").path_join(ruta), esta):
				return false
		elif hay and ruta in agrega and DirAccess.remove_absolute(esta) != OK:
			return false
	_anotar_version(indice.de)
	_limpiar()
	return true


# Al abrir: si quedó un cambio a medias, lo termina o lo deshace, y abre de nuevo. Dice si hay que quedarse quieto
func _terminar() -> bool:
	var indice := _indice()
	if _empezado():
		if not indice:      # no se sabe qué es cada cosa: que quede, y se arregla instalando encima
			return true
		_veces = 3
		# si es de otras versiones, es un resto de otra instalación: no tiene que ver con ésta
		if version in [indice.de, indice.a] and not FileAccess.file_exists(_en("listo")):
			if FileAccess.file_exists(_en("vuelve")) or not _entero(indice):
				if not _volver():
					return true
			elif _seguir(indice) != "" and _indice():      # sin índice, lo deshizo entero
				return true
		_veces = 20
	if _preparada():
		return false
	_limpiar()
	if FileAccess.file_exists(_en("indice")):
		return true
	reabre = _hechos > 0
	return reabre


# Si cada archivo de la versión nueva está bien, en nuevo/ o ya en su lugar. El .pck con el que se abrió no se suma, que pesa más de 1 GB y dejaría el juego
# quieto varios segundos: alcanza con que diga ser la versión nueva y mida lo justo
func _entero(indice: Dictionary) -> bool:
	return indice.archivos.all(func(a: Dictionary) -> bool:
		var nuevo := _en("nuevo").path_join(a.ruta)
		if FileAccess.file_exists(nuevo):
			return FileAccess.get_sha256(nuevo) == a.sha256
		var esta := carpeta.path_join(a.ruta)
		var mide: int = a.get("partes", []).reduce(func(suma: int, p: Array) -> int: return suma + int(p[-1]), 0)
		return a.ruta == "7k-moderno.pck" and version == indice.a and FileAccess.get_size(esta) == mide or FileAccess.get_sha256(esta) == a.sha256)


func _en(que: String) -> String:
	return carpeta.path_join(APARTE).path_join(que)


func _indice() -> Dictionary:
	var dice: Variant = JSON.parse_string(FileAccess.get_file_as_string(_en("indice"))) if FileAccess.file_exists(_en("indice")) else null
	return dice if dice is Dictionary else {}


# Primero el índice: sin él, lo que quede no es un cambio a medias
func _limpiar() -> void:
	if not FileAccess.file_exists(_en("indice")) or DirAccess.remove_absolute(_en("indice")) == OK:
		_borrar(carpeta.path_join(APARTE))


func _es_de_aca(ruta: String) -> bool:
	return ruta != "" and not ruta.is_absolute_path() and not ".." in ruta and not "\\" in ruta and not ":" in ruta


func _se_puede_escribir() -> bool:
	var ruta := carpeta.path_join(".se-puede")
	var f := FileAccess.open(ruta, FileAccess.WRITE)
	if not f:
		return false
	f.close()
	return DirAccess.remove_absolute(ruta) == OK


func _fallar(que: String) -> void:
	error = que
	push_warning("Actualizador: " + que)
	if not DirAccess.dir_exists_absolute(_en("viejo")):      # si está, es lo que falta deshacer
		_limpiar()
	_pasar(FALLO)


func _pasar(cual: int) -> void:
	estado = cual as int
	cambio.emit()


static func _borrar(ruta: String) -> void:
	var d := DirAccess.open(ruta)
	if not d:
		return
	d.include_hidden = true
	for f in d.get_files():
		d.remove(f)
	for c in d.get_directories():
		_borrar(ruta.path_join(c))
	DirAccess.remove_absolute(ruta)
