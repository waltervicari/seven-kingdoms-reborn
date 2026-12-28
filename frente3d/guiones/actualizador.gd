# Las actualizaciones: al llegar al menú pregunta en GitHub si hay una versión más nueva, y si la persona dice que sí, baja sólo lo que cambió, arma los archivos
# nuevos al lado de los de siempre, los comprueba uno por uno y recién ahí los cambia, todos o ninguno. Lo que publica: herramientas/instalador/publicar.py.
# No manda nada: es una consulta a una página, y se apaga en las opciones. Lo que baja va firmado: sin la firma de LLAVE no se toca ningún archivo.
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

enum { NADA, HAY, BAJANDO, ARMANDO, LISTA, FALLO }

# Son pocos y sólo de acá: en los idiomas que faltan, en inglés
const DICE := {
	"en": {"hay": "New version: %s", "pregunta": "Version %s is available.\n\n%s\n\nThe download is %s. Your saved games are kept. Download it now?", "bajando": "Downloading… %d %%", "armando": "Preparing…", "lista": "Restart to update",
		"reiniciar": "Version %s is ready.\n\nThe game will close and open again. Restart now?", "fallo": "The update failed. Nothing was changed.\n\nOpen the download page?", "entera": "Version %s is available.\n\n%s\n\nIt has to be downloaded from the web page and installed over this one. Your saved games are kept. Open the page?",
		"buscar": "Look for updates"},
	"es": {"hay": "Versión nueva: %s", "pregunta": "Está la versión %s.\n\n%s\n\nLa descarga es de %s. Tus partidas quedan. ¿Bajarla ahora?", "bajando": "Bajando… %d %%", "armando": "Preparando…", "lista": "Reiniciar y actualizar",
		"reiniciar": "La versión %s está lista.\n\nEl juego se cierra y se abre de nuevo. ¿Reiniciar ahora?", "fallo": "La actualización falló. No se cambió nada.\n\n¿Abrir la página de descargas?", "entera": "Está la versión %s.\n\n%s\n\nHay que bajarla de la página e instalarla encima de ésta. Tus partidas quedan. ¿Abrir la página?",
		"buscar": "Buscar actualizaciones"},
	"de": {"hay": "Neue Version: %s", "pregunta": "Version %s ist verfügbar.\n\n%s\n\nDer Download ist %s groß. Spielstände bleiben erhalten. Jetzt herunterladen?", "bajando": "Lädt… %d %%", "armando": "Wird vorbereitet…", "lista": "Neu starten",
		"reiniciar": "Version %s ist bereit.\n\nDas Spiel wird beendet und neu gestartet. Jetzt neu starten?", "fallo": "Das Update ist fehlgeschlagen. Es wurde nichts geändert.\n\nDownload-Seite öffnen?", "entera": "Version %s ist verfügbar.\n\n%s\n\nSie muss von der Webseite geladen und über diese installiert werden. Spielstände bleiben erhalten. Seite öffnen?",
		"buscar": "Nach Updates suchen"}}

var estado := NADA
var nueva := {}                # lo que dice el aviso de la versión nueva
var parte := 0                 # cuánto se bajó, en porcentaje
var error := ""                # qué falló, para el registro
var aviso := AVISO             # las pruebas ponen otro
var carpeta := OS.get_executable_path().get_base_dir()
var version: String = ProjectSettings.get_setting("application/config/version")
var llave_publica := LLAVE      # las pruebas ponen otra
var sistema := "windows" if OS.get_name() == "Windows" else "linux"

var _pide: HTTPRequest
var _mide := 1
var _hilo: Thread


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


## Para una captura del menú: --actualizacion=1 (HAY), 2, 4 o 5, sin preguntar nada a nadie
static func de_muestra(cual: int) -> Actualizador:
	var a := Actualizador.new()
	a.estado = cual as int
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
		_borrar(carpeta.path_join(APARTE))      # lo de la vez anterior: la versión vieja, o una descarga cortada


func _exit_tree() -> void:
	if _hilo:
		_hilo.wait_to_finish()


## Pregunta si hay una más nueva. Sin internet, o si algo no cierra, no dice nada: se juega igual
func buscar() -> void:
	if estado != NADA or _pide.get_http_client_status() != HTTPClient.STATUS_DISCONNECTED:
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
	_hilo.start(_armar.bind(_pide.download_file, s))


func _process(_d: float) -> void:
	var hay := int(_pide.get_downloaded_bytes() * 100.0 / maxf(1.0, float(_mide)))
	if hay != parte:
		parte = mini(hay, 100)
		cambio.emit()


# En el hilo: cada archivo nuevo, entero y comprobado, en APARTE/nuevo
func _armar(de: String, s: Dictionary) -> void:
	var mal := armar_en(de, s)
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
	for a: Dictionary in indice.archivos:
		if not _es_de_aca(a.ruta):
			return "ruta de afuera: %s" % a.ruta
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
	var g := FileAccess.open(carpeta.path_join(APARTE).path_join("indice"), FileAccess.WRITE)
	if not g:
		return "no se puede escribir"
	g.store_string(JSON.stringify(indice))
	return ""


## Cambia los archivos y abre el juego de nuevo. Si uno no se deja, vuelven todos los de antes
func reiniciar() -> void:
	if estado != LISTA:
		return
	var mal := cambiar()
	if mal:
		_fallar(mal)
		return
	if sistema == "windows":
		OS.execute("reg", ["add", "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\7k-moderno", "/v", "DisplayVersion", "/d", str(nueva.version), "/f"])
	OS.create_process(OS.get_executable_path(), OS.get_cmdline_args())
	get_tree().quit()


func cambiar() -> String:
	var aparte := carpeta.path_join(APARTE)
	var indice: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(aparte.path_join("indice")))
	var hechos: Array[Array] = []      # [desde, hasta] de cada paso, para deshacerlos
	var saca: Array = indice.archivos.map(func(a: Dictionary) -> String: return a.ruta) + indice.get("borrar", [])
	for ruta: String in saca:
		if not _es_de_aca(ruta):
			return _deshacer(hechos, ruta)
		var esta := carpeta.path_join(ruta)
		if FileAccess.file_exists(esta) and not _mover(esta, aparte.path_join("viejo").path_join(ruta), hechos):
			return _deshacer(hechos, ruta)
	for a: Dictionary in indice.archivos:
		if not _mover(aparte.path_join("nuevo").path_join(a.ruta), carpeta.path_join(a.ruta), hechos):
			return _deshacer(hechos, a.ruta)
	return ""


# En Windows, el antivirus puede tener agarrado un archivo un instante
func _mover(desde: String, hasta: String, hechos: Array[Array]) -> bool:
	DirAccess.make_dir_recursive_absolute(hasta.get_base_dir())
	for vez in 20:
		if DirAccess.rename_absolute(desde, hasta) == OK:
			hechos.append([desde, hasta])
			return true
		OS.delay_msec(100)
	return false


func _deshacer(hechos: Array[Array], cual: String) -> String:
	hechos.reverse()
	for h: Array in hechos:
		DirAccess.rename_absolute(h[1], h[0])
	return "no se pudo cambiar %s" % cual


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
	_borrar(carpeta.path_join(APARTE))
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
