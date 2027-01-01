# El teclado del 2D en la partida en 3D: los grupos, ir a algo, los botones del panel, la cola y el juego (docs/analisis/02, sección 6). Con Ctrl, Alt o
# Mayúsculas, la tecla simple no responde. Una letra es la que tiene escrita o, si el teclado es de otro alfabeto, la de ese lugar en uno inglés:
# Godot ya la da así en keycode, salvo donde ese alfabeto pone un signo: en el griego, el lugar de la Q es un punto y coma, y tampoco anda en el 2D.
#
# Hay dos modos, y se elige en el menú. En el clásico, cada letra hace lo del 2D. En el moderno, W, A, S, D, Q y E son de la cámara, y lo que hacían en
# el 2D se pide con Ctrl. En los dos, las flechas son de la cámara: lo que hacían en el 2D pasa a Tab, Av Pág y Re Pág.
#
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name TecladoInterfaz
extends Node

const MODOS := ["moderno", "clasico"]
const CTRL := 1
const ALT := 2
const MAYUS := 4

# Acción -> tecla, en los dos modos
const TECLAS := {"rey": KEY_K, "general": KEY_G, "espia": KEY_Y, "barco": KEY_H, "fuerte": KEY_F, "yacimiento": KEY_J, "construir": KEY_B, "salir": KEY_R, "asentar": KEY_T,
		"dejar": KEY_DELETE, "cargar": KEY_L, "opciones": KEY_O, "borrar_noticias": KEY_X, "registro": KEY_F9, "menu": KEY_F10}
# Las que en el moderno son de la cámara: ahí van con Ctrl
const DE_LA_CAMARA := {"guardar": KEY_S, "mensaje": KEY_D, "mapa0": KEY_Q, "mapa1": KEY_W, "mapa2": KEY_E}
const GIRAN := {"moderno": [KEY_Q, KEY_E], "clasico": [KEY_V, KEY_N]}      # el 2D no usa ni V ni N, y están en el mismo lugar en todos los teclados latinos
const LUZ := KEY_F12
const BARCO := 83              # "S", en UNIDAD_CLASE

# Qué busca cada una (SimApi::buscar)
const IR := {"rey": "K", "general": "G", "espia": "Y", "barco": "H", "fuerte": "F", "yacimiento": "J"}
# Los botones del panel que aprieta cada una: el primero que esté a la vista. Cada panel tiene uno solo de cada grupo
const LISTAS_DE_B := ["construir", "entrenar", "fabricar", "investigar", "producir"]
const LOTE := {"entrenar": 8, "fabricar": 10, "barcos": 5}      # con Mayúsculas: TOWN_TRAIN, FIRMWAR_BUILD y HARBOR_BUILD_BATCH_COUNT

var i: Interfaz3D
var modo := "moderno"

var _ultimo := []              # lo que se buscó, lo que quedó elegido, y a qué unidad se fue
var _marcadas := {"entrenar": 0, "fabricar": 0}      # el renglón de cada lista en el que se dejó: el 2D también lo recuerda


## El que se eligió la última vez.
static func recordado() -> String:
	var c := ConfigFile.new()
	return str(c.get_value("interfaz", "teclado", MODOS[0])) if c.load(Interfaz3D.AJUSTES) == OK else str(MODOS[0])


func poner(cual: String, recordar := true) -> void:
	modo = cual if cual in MODOS else str(MODOS[0])
	i.camara.con_letras = modo == "moderno"
	i.camara.giran = GIRAN[modo]
	i.barra.rotular()              # los globos del minimapa dicen su tecla
	if recordar:
		var c := ConfigFile.new()
		c.load(Interfaz3D.AJUSTES)
		c.set_value("interfaz", "teclado", modo)
		c.save(Interfaz3D.AJUSTES)


## Los números, y el = y el - de la cola, valen también por el lugar: en el teclado francés un número se escribe con Mayúsculas, y en el español el =
## también. El + hace lo mismo que el =.
static func cual(e: InputEventKey) -> Key:
	var lugar := e.physical_keycode
	if lugar >= KEY_0 and lugar <= KEY_9:
		return lugar
	if e.keycode >= KEY_KP_0 and e.keycode <= KEY_KP_9:
		return (KEY_0 + e.keycode - KEY_KP_0) as Key
	if e.keycode in [KEY_EQUAL, KEY_PLUS, KEY_KP_ADD] or lugar == KEY_EQUAL:
		return KEY_EQUAL
	if e.keycode in [KEY_MINUS, KEY_KP_SUBTRACT] or lugar == KEY_MINUS:
		return KEY_MINUS
	return e.keycode


func _unhandled_key_input(evento: InputEvent) -> void:
	var e := evento as InputEventKey
	if e.echo:
		return
	# Ctrl+W no mueve la cámara, tampoco si Ctrl se suelta antes que la W
	if e.pressed and (e.ctrl_pressed or e.alt_pressed or e.meta_pressed):
		i.camara.tapadas[e.keycode] = true
	else:
		i.camara.tapadas.erase(e.keycode)
	if not e.pressed or e.meta_pressed:
		return
	var t := cual(e)
	var con := int(e.ctrl_pressed) * CTRL + int(e.alt_pressed) * ALT + int(e.shift_pressed) * MAYUS
	if t == LUZ and not con:
		i.p.otra_luz()
	elif i.hay_partida() and not i.menu.visible:      # las del menú las atiende él: ver MenuInterfaz._unhandled_key_input
		_jugando(t, con)
		if i.menu.visible:             # la que lo abrió no es también para él
			get_viewport().set_input_as_handled()


func _jugando(t: Key, con: int) -> void:
	if t >= KEY_0 and t <= KEY_9:
		var n := t - KEY_0
		if not con:
			i.p.poner_velocidad(Partida3D.VELOCIDADES[n])
		elif n and con == CTRL:
			_armar_grupo(n)
		elif n and con == ALT:
			_llamar_grupo(n)
	elif t == KEY_G and con == CTRL:
		i.camara.suelto = not i.camara.suelto
	elif t == KEY_F and con == CTRL:
		i.rendimiento.cambiar()
	elif t in [KEY_EQUAL, KEY_MINUS] and con in [0, MAYUS]:
		_cola(t == KEY_EQUAL, con == MAYUS)
	elif t == KEY_TAB and con in [0, MAYUS]:
		_ir(">" if not con else "<")
	elif not con and t in [KEY_PAGEDOWN, KEY_PAGEUP]:
		if not _marcar(1 if t == KEY_PAGEDOWN else -1):
			_ir("+" if t == KEY_PAGEDOWN else "-")
	elif not con and t in [KEY_ENTER, KEY_KP_ENTER]:
		_apretar_el_marcado()
	elif not con and t == KEY_SPACE:
		i.p.poner_velocidad(0)
	elif not con and t >= KEY_F1 and t <= KEY_F8:
		i.reportes.abrir(t - KEY_F1 + 1)
	else:
		for que: String in TECLAS:
			if t == TECLAS[que] and not con:
				return _hacer(que)
		for que: String in DE_LA_CAMARA:
			if t == DE_LA_CAMARA[que] and con == (CTRL if modo == "moderno" else 0):
				return _hacer(que)


func _hacer(que: String) -> void:
	if IR.has(que):
		if not _ir(IR[que]):
			if que == "barco" and i.eleccion.clase == "u" and i.eleccion.ids and i.indice.unidades[i.indice.fila(i.eleccion.ids[0]) + Simulacion.UNIDAD_CLASE] == BARCO:
				i.ir_a(i.eleccion.ids[0])      # es el único
			elif i.indice.jugador:
				i.avisar(i.sim.texto("no_hay"))
		return
	match que:
		"construir":
			for lista: String in LISTAS_DE_B:
				if _apretar([lista]):
					if _marcadas.has(lista) and i.panel.submenu == lista:
						i.panel.marcada = _marcadas[lista]
						i.panel.armar()
					return
		"salir": _apretar(_ordenes([Simulacion.ORDEN_RECLUTAR, Simulacion.ORDEN_VOLVER_AL_FUERTE, Simulacion.ORDEN_DESEMBARCAR, Simulacion.ORDEN_PATRULLAR,
				Simulacion.ORDEN_CONTRATAR, Simulacion.ORDEN_CONTRATAR_CARAVANA, Simulacion.ORDEN_ZARPAR]))
		"asentar": _apretar(_ordenes([Simulacion.ORDEN_ASENTAR]))
		"dejar": _apretar(_ordenes([Simulacion.ORDEN_CANCELAR_OBRA, Simulacion.ORDEN_VENDER, Simulacion.ORDEN_DEMOLER, Simulacion.ORDEN_DESBANDAR]))
		"guardar":
			if i.p.sigue and not i.p.en_red:
				i.menu.abrir("guardar")
		"cargar", "opciones":
			if que == "opciones" or not i.p.en_red:
				i.menu.abrir(que)
		"menu": i.menu.abrir()
		"registro": i.avisos.abrir_registro()
		"borrar_noticias": i.avisos.borrar()
		"mensaje": _contestar_mensaje()
		"mapa0", "mapa1", "mapa2":
			i.minimapa.poner_modo(int(que.right(1)))
			if PreferenciasInterfaz.de("ayuda"):      # el 2D no dice nada
				i.avisar(i.sim.texto(Minimapa3D.MODOS[i.minimapa.modo]))


# ---------- los grupos: el dato es de la partida, el mismo que usa y guarda el 2D

func de_grupo(n: int) -> Array[int]:
	var r: Array[int] = []
	var u := i.indice.unidades
	for f in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
		if u[f + Simulacion.UNIDAD_GRUPO] == n and u[f + Simulacion.UNIDAD_ACCION] != Entidades3D.MUERE:
			r.append(u[f + Simulacion.UNIDAD_ID])
	return r


# El grupo pasa a ser lo elegido: las que estaban y no están elegidas, salen
func _armar_grupo(n: int) -> void:
	var cuantas := i.sim.agrupar(n, i.eleccion.recnos()) if i.eleccion.clase == "u" else 0
	if cuantas:
		i.p.orden_dada()           # que en pausa también se saque otra foto
		i.avisar("%s · %s: %d" % [i.sim.texto("grupo").replace("%d", str(n)), i.sim.texto("unidades"), cuantas])


# Las que están a la vista. No mueve la cámara, como en el 2D
func _llamar_grupo(n: int) -> void:
	var van := de_grupo(n)
	if van:
		i.eleccion.elegir("u", van)


# ---------- ir a algo

# Va y lo elige. La tecla otra vez, al que sigue. Falso si no hay
func _ir(que: String) -> bool:
	var e := i.eleccion
	var clase := e.clase
	var recno := i.indice.recno(e.ids[0]) if e.ids else 0
	if e.adentro:                  # de paso por una parada
		clase = "u"
		recno = e.adentro.fila[Simulacion.UNIDAD_RECNO]
	var b := i.sim.buscar(que, clase, recno, _ultimo[2] if _ultimo and _ultimo[0] == que and _ultimo[1] == e.ids else 0)
	if b.is_empty():
		return false
	var id := i.indice.id_de(char(b[Simulacion.BUSCADO_CLASE]), b[Simulacion.BUSCADO_RECNO]) if b[Simulacion.BUSCADO_CLASE] else 0
	if id:
		e.elegir(i.indice.clase(id), [id] as Array[int])
	i.ir_al_casillero(Vector2(b[Simulacion.BUSCADO_X] + 0.5, b[Simulacion.BUSCADO_Y] + 0.5))
	_ultimo = [que, e.ids.duplicate(), b[Simulacion.BUSCADO_QUIEN]]
	return true


# ---------- el panel

func _ordenes(cuales: Array) -> Array:
	return cuales.map(func(orden: int) -> String: return "%d:" % orden)


func _botones(comienzos: Array) -> Array:
	return i.panel.find_children("*", "BotonInterfaz", true, false).filter(func(b: BotonInterfaz) -> bool:
		return b.is_visible_in_tree() and comienzos.any(func(c: String) -> bool: return b.clave.begins_with(c)))


# Lo mismo que un clic en el primero de esos botones; si está apagado, dice por qué. Como en el 2D, no con una lista abierta
func _apretar(comienzos: Array) -> bool:
	var hay := _botones(comienzos) if i.panel.visible and i.panel.submenu == "" else []
	if hay.is_empty():
		return false
	var b: BotonInterfaz = hay[0]
	if b.disabled:
		i.avisar(b.motivo)
	else:
		b.pressed.emit()
	return true


# Los renglones de la lista que está abierta, si es una de las que abre la B
func _renglones() -> Array:
	return _botones(_ordenes([PanelInterfaz.LISTAS[i.panel.submenu]])) if i.panel.submenu in LISTAS_DE_B and i.panel.visible else []


func _marcar(hacia: int) -> bool:
	var r := _renglones()
	if r.is_empty():
		return false
	i.panel.marcada = posmod(i.panel.marcada + hacia, r.size()) if i.panel.marcada >= 0 else 0 if hacia > 0 else r.size() - 1
	if _marcadas.has(i.panel.submenu):
		_marcadas[i.panel.submenu] = i.panel.marcada
	i.panel.armar()
	i.panel.traer(r[i.panel.marcada])
	return true


# Lo mismo que un clic en el renglón marcado
func _apretar_el_marcado() -> void:
	var r := _renglones()
	if r.is_empty() or i.panel.marcada < 0:
		return
	var b: BotonInterfaz = r[mini(i.panel.marcada, r.size() - 1)]
	if b.disabled:
		i.avisar(b.motivo)
	else:
		b.pressed.emit()


# Uno más o uno menos del renglón marcado; si todavía no hay ninguno, lo marca
func _cola(suma: bool, lote: bool) -> void:
	var r := _renglones() if _marcadas.has(i.panel.submenu) else []
	if r.is_empty():
		return
	if i.panel.marcada < 0:
		_marcar(1)
		return
	var b: BotonInterfaz = r[mini(i.panel.marcada, r.size() - 1)]
	var orden := int(b.clave.get_slice(":", 0))
	var d := Array(b.clave.get_slice(":", 1).split(",")).map(func(n: String) -> int: return int(n))
	var entrena := orden == Simulacion.ORDEN_ENTRENAR
	var cuantos: int = 1 if not lote else LOTE.entrenar if entrena else LOTE.barcos if i.panel.es_puerto() else LOTE.fabricar
	if suma:
		if b.disabled:
			i.avisar(b.motivo)
		else:
			d[3 if entrena else 2] = cuantos
			i.dar(orden, PackedInt32Array(d))
		return
	var sacar := Simulacion.ORDEN_QUITAR_ENTRENAMIENTO if entrena else Simulacion.ORDEN_QUITAR_DE_LA_COLA
	var datos := PackedInt32Array([d[0], d[1], cuantos])
	if i.sim.puedo(sacar, PackedInt32Array(), datos) == 0:
		i.dar(sacar, datos)


# ---------- la diplomacia

# El 2D abre el más viejo de los que esperan respuesta. Acá también, con la partida quieta: se acepta, se rechaza, o con Esc queda para después
func _contestar_mensaje() -> void:
	var m := i.sim.mensajes()
	if m.is_empty():
		if i.indice.jugador:
			i.avisar(i.sim.texto("sin_mensajes"))
		return
	m = m.slice(m.size() - Simulacion.MENSAJE_CAMPOS)
	var cual_es := m[Simulacion.MENSAJE_RECNO]
	var contestar := func(acepta: int) -> void:
		i.menu.cerrar()
		i.avisos.contestar(cual_es, acepta)
	i.menu.preguntar(i.nombre_de_reino(m[Simulacion.MENSAJE_REINO]) + "\n\n" + i.sim.nombre("m", cual_es), contestar.bind(1), contestar.bind(0),
			{"rotulos": ["aceptar", "rechazar"], "esc": i.menu.cerrar, "motivo": i.sim.puedo(Simulacion.ORDEN_CONTESTAR, PackedInt32Array(), PackedInt32Array([cual_es, 1]))})
