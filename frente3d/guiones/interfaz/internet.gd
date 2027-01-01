# La conexión con el servidor de la sala (servidor/sala), para jugar por Internet. Va en un hilo: mientras se arma el mapa o se hace un cuadro largo, lo que
# llega y lo que sale sigue andando. Del juego sólo toca red_sale(), red_entra(), red_enlace() y red_tanda(), que son para eso. Sólo se conecta si se entra
# a la sala de Internet. GPL-3.0-or-later. Parte de 7k-moderno.
class_name Internet
extends RefCounted

const DIRECCION := "wss://7kreborn.vicari.ar/sala"
const VUELVE_EN := 28.0          # segundos: el servidor guarda el lugar 30
const TARDA := 12.0              # en contestar
const VIVO := 10000              # milisegundos

enum { CONECTANDO, EN_LA_SALA, ADENTRO, SIN_SERVIDOR }

var _hilo := Thread.new()
var _traba := Mutex.new()
# lo que sigue, con la traba puesta
var _estado := CONECTANDO
var _pedidos: Array[Dictionary] = []
var _salas: Array = []
var _avisos: Array[Dictionary] = []      # dentro, mirando y no, para la pantalla
var _pasa := false                       # el juego ya está listo para recibir
var _termina := false
var _volviendo := false

# éstas, sólo del hilo
var _red: Object
var _ws: WebSocketPeer
var _direccion := ""
var _version := ""
var _lugar := {}                         # con qué se vuelve después de un corte
var _unirse := {}                        # con la partida empezada: lo que se pidió, para pedirlo de nuevo si se corta antes de tener todo lo que pasó
var _entrando := false
var _guardado: Array[PackedByteArray] = []
var _vivo := 0
var _pedida := -1


func empezar(red: Object, direccion: String, version: String) -> void:
	_red = red
	_direccion = direccion if direccion else DIRECCION
	_version = version
	_hilo.start(_andar)


func estado() -> int:
	_traba.lock()
	var e := _estado
	_traba.unlock()
	return e


func volviendo() -> bool:
	_traba.lock()
	var e := _volviendo
	_traba.unlock()
	return e


func salas() -> Array:
	_traba.lock()
	var s := _salas
	_traba.unlock()
	return s


func aviso() -> Dictionary:
	_traba.lock()
	var a: Dictionary = _avisos.pop_front() if _avisos else {}
	_traba.unlock()
	return a


func pedir(que: Dictionary) -> void:
	_traba.lock()
	_pedidos.append(que)
	_traba.unlock()


## Después de red_internet(): lo que llegó mientras tanto entra ahora
func pasar() -> void:
	_traba.lock()
	_pasa = true
	_traba.unlock()


## Lo que quedaba por mandar, sale. No espera más de un segundo
func terminar() -> void:
	_traba.lock()
	_termina = true
	_traba.unlock()
	if _hilo.is_started():
		_hilo.wait_to_finish()


# ---------- el hilo

func _poner(e: int) -> void:
	_traba.lock()
	_estado = e
	_traba.unlock()


func _toca_terminar() -> bool:
	_traba.lock()
	var e := _termina
	_traba.unlock()
	return e


func _enchufar() -> bool:
	_ws = WebSocketPeer.new()
	_ws.inbound_buffer_size = 1 << 22      # al volver de un corte, o al mirar una partida empezada, llega mucho junto
	_ws.outbound_buffer_size = 1 << 20
	_ws.max_queued_packets = 16384
	_ws.heartbeat_interval = 4.0           # así se nota si la red se fue sin avisar. Al servidor no le cuesta nada
	if _ws.connect_to_url(_direccion) != OK:
		return false
	var hasta := Time.get_ticks_msec() + int(TARDA * 1000)
	while Time.get_ticks_msec() < hasta and not _toca_terminar():
		_ws.poll()
		match _ws.get_ready_state():
			WebSocketPeer.STATE_OPEN:
				_ws.set_no_delay(true)
				_decir({"t": "hola", "version": _version})
				return true
			WebSocketPeer.STATE_CLOSED:
				return false
		OS.delay_msec(10)
	return false


func _decir(que: Dictionary) -> void:
	_ws.send_text(JSON.stringify(que))
	_vivo = Time.get_ticks_msec()


func _andar() -> void:
	if not _enchufar():
		_ws.close()
		return _poner(SIN_SERVIDOR)
	_poner(EN_LA_SALA)
	while true:
		var ultima := _toca_terminar()      # antes de mandar: así sale lo último que dejó el juego
		_mandar()
		_ws.poll()
		if _ws.get_ready_state() == WebSocketPeer.STATE_CLOSED:
			if ultima:
				return
			if not _volver():
				_perdido()
				return
		_oir()
		if ultima:
			break
		OS.delay_msec(3 if _lugar else 20)
	_decir({"t": "salir"})
	_ws.close()
	var hasta := Time.get_ticks_msec() + 1000
	while _ws.get_ready_state() != WebSocketPeer.STATE_CLOSED and Time.get_ticks_msec() < hasta:
		_ws.poll()
		OS.delay_msec(5)


func _mandar() -> void:
	_traba.lock()
	var pedidos := _pedidos
	_pedidos = []
	var pasa := _pasa
	_traba.unlock()
	for p in pedidos:
		if p.t == "unirse":
			_unirse = p
		_decir(p)
	if pasa:
		for g in _guardado:
			_red.red_entra(g)
		_guardado.clear()
		while true:
			var sale: PackedByteArray = _red.red_sale()
			if sale.is_empty():
				break
			_ws.send(sale)
		var n: int = _red.red_tanda()
		if n >= 0 and n != _pedida:
			_pedida = n
			_decir({"t": "tanda", "n": n})
	if Time.get_ticks_msec() - _vivo > VIVO:
		_decir({"t": "vivo"})


# Devuelve lo último que dijo en texto
func _oir() -> Dictionary:
	var dijo := {}
	while _ws.get_available_packet_count():
		var p := _ws.get_packet()
		if not _ws.was_string_packet():
			if _pasa and _guardado.is_empty():
				_red.red_entra(p)
			else:
				_guardado.append(p)
			continue
		var m: Variant = JSON.parse_string(p.get_string_from_utf8())
		if not m is Dictionary:
			continue
		dijo = m
		var t: String = str(dijo.get("t", ""))
		if t == "dentro" and dijo.has_all(["sala", "yo", "ficha"]):
			_lugar = {"t": "vuelvo", "sala": dijo.sala, "yo": int(dijo.yo), "ficha": dijo.ficha}
			if _entrando:            # es su lugar en la que ya está viendo: a la pantalla no le cambia nada
				continue
		elif t == "mirando" and dijo.has("sala"):
			_lugar = {"t": "mirar", "sala": dijo.sala}
		elif t == "no" and _entrando and _lugar == _unirse and _pasa:      # se acabó, o la dejaron sin entrada, antes de que tuviera lugar
			_red.red_enlace(false)
		elif t == "entrando":
			_lugar = _unirse
			_entrando = true
		_traba.lock()
		if t == "lista" and dijo.get("salas") is Array:
			_salas = dijo.salas
		elif t in ["dentro", "mirando", "entrando", "no"] and not _volviendo:
			_avisos.append(dijo)
			if t != "no":
				_estado = ADENTRO
		_traba.unlock()
	return dijo


# Se cortó. En la sala, o jugando: se vuelve al mismo lugar, y cada uno manda de nuevo lo último
func _volver() -> bool:
	var hasta := Time.get_ticks_msec() + int(VUELVE_EN * 1000)
	_traba.lock()
	_volviendo = true
	_traba.unlock()
	var volvio := false
	while not volvio and Time.get_ticks_msec() < hasta and not _toca_terminar():
		if not _enchufar():
			OS.delay_msec(500)
			continue
		if _lugar.is_empty():
			volvio = true
			break
		if _entrando and _red.red_tanda() >= 0:      # no llegó a tener lugar, o le falta lo último
			_lugar = _unirse
		_decir(_lugar)
		var contesta := Time.get_ticks_msec() + int(TARDA * 1000)
		while Time.get_ticks_msec() < contesta and _ws.get_ready_state() == WebSocketPeer.STATE_OPEN:
			_ws.poll()
			var t: String = str(_oir().get("t", ""))
			if t in ["volviste", "mirando", "entrando"]:
				volvio = true
				break
			if t == "no":
				contesta = 0
				hasta = 0
			OS.delay_msec(5)
	_traba.lock()
	_volviendo = false
	var pasa := _pasa
	_traba.unlock()
	if volvio and _lugar:
		_pedida = -1
		if pasa:
			_red.red_enlace(true)
	return volvio


func _perdido() -> void:
	_traba.lock()
	var pasa := _pasa
	_estado = SIN_SERVIDOR
	_traba.unlock()
	if pasa:
		_red.red_enlace(false)
