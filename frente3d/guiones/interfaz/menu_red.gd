# Las hojas del juego en red, como las del 2D (OGAMMP.cpp): crear o unirse, la lista de partidas de la red local y la sala. La red la lleva la
# simulación (red_*); acá sólo se muestra lo que dice red_sala() y se le pide lo que se toca. GPL-3.0-or-later. Parte de 7k-moderno.
class_name MenuRed
extends RefCounted

const HOJAS := ["multijugador", "red_crear", "red_unirse", "red_internet", "red_sala", "red_opciones"]
const DICE_QUE_NO := {"ocupado": "red_no_ocupado", "hoy": "red_no_hoy", "muchas": "red_no_muchas", "no_esta": "red_no_esta", "version": "red_no_version", "clave": "red_no_clave",
		"espera": "red_no_espera", "empezo": "red_no_empezo", "tarde": "red_no_empezo", "llena": "red_llena", "no_empezo": "red_no_esta", "no_se_mira": "red_no_se_mira"}
const LETRAS_CHARLA := 60
const PLACA := Vector2(165, 46)

var etapa := ""                 # buscando | conectando | sala | empieza | cortada
var soy_anfitrion := false
var puedo_empezar := false
var motivo := ""
var jugadores: Array = []       # [id, nombre, listo, soy_yo]
var partidas: Array = []        # [cual, nombre, tiene_clave, llena]
var charla: Array = []          # [quien, texto]

var nombre_partida := ""
var clave := ""
var direccion := ""
var elegida := -1
var decir := ""

# por Internet: la lista la da el servidor, y desde la sala todo es como en la red local
var internet: Internet          # null, en la red local
var salas: Array = []           # como las manda el servidor: ver servidor/sala/sala.js
var sala_elegida := ""
var pide_clave := false
var dejar_mirar := true
var mirando := false
var dejar_abierta := false      # se puede entrar con la partida empezada
var entrando := false           # a una así
var tandas := 0                 # cuánto hay que repasar, en pedazos del servidor
var cambia_velocidad := true    # jugando. De 1 a 9, como las teclas
var velocidad_de := 1
var velocidad_a := 9
var velocidad_fija := 4
var velocidades := Vector2i(1, 9)      # las de la sala: si son la misma, no se cambia
var falta := 0                  # cuándo se empieza a ver, en milisegundos

var de_prueba := {}             # opciones de más, para probar_red.gd

var _red: Object
var _menu: MenuInterfaz
var _visto := ""
var _abierta := false           # hay una conexión: al salir, red_salir()
var _mis_ajustes := {}
var _para_uno := {}             # las opciones propias, mientras se ven las de quien creó la partida


static func es_de_red(hoja: String) -> bool:
	return hoja in HOJAS


func abrir(menu: MenuInterfaz, de: String) -> void:
	_menu = menu
	if _red == null:
		_red = menu.i.sim
	if menu.nueva.ajustes.is_empty():
		menu.nueva.abrir(menu)
	if menu.hoja == "multijugador" and de != "pregunta" or menu.hoja == "red_crear" and internet == null:
		salir()
	if menu.hoja == "red_internet" and de != "pregunta":
		if de != "red_crear" or internet == null or _abierta:      # de la hoja de crear se vuelve a la misma lista
			salir()
			internet = Internet.new()
			internet.empezar(_red, menu.i.p.argumentos.get("sala", ""), _version())
		pide_clave = false
		clave = ""
	if menu.hoja == "red_unirse" and de != "pregunta":
		salir()
		direccion = ""
		clave = ""
		elegida = -1
		_abierta = _red.red_buscar(_opciones())
	if menu.hoja == "red_opciones":
		menu.nueva.hoja = MenuNueva.HOJAS[0]


func salir() -> void:
	if _abierta:
		_red.red_salir()
	_abierta = false
	if internet:                  # después: así lo último que dijo el juego, sale
		internet.terminar()
		internet = null
	salas = []
	sala_elegida = ""
	pide_clave = false
	mirando = false
	entrando = false
	falta = 0
	_reponer()
	etapa = ""
	motivo = ""
	_visto = ""
	jugadores.clear()
	partidas.clear()
	charla.clear()
	_mis_ajustes = {}


func dejar_sala() -> void:
	_menu.abrir(_de_donde())


# De la sala, o si se cortó, se vuelve a la lista de Internet o a la hoja de la red local
func _de_donde() -> String:
	return "red_internet" if internet else "multijugador"


static func _version() -> String:
	return str(ProjectSettings.get_setting("application/config/version"))


static func _filas(texto: String, columnas: int) -> Array:
	var hay := []
	for r in texto.split("\n", false):
		var c := r.split("\t")
		if c.size() >= columnas:
			hay.append(c)
	return hay


## En cada cuadro, mientras se ve una de estas hojas: red_sala() además atiende la red.
func atender() -> void:
	if internet and not _abierta:
		_atender_internet()
	if not _abierta:
		return
	var sala: String = _red.red_sala()
	var filas := sala.split("\n", false)
	if filas.is_empty():
		return
	var uno := filas[0].split("\t")
	if uno.size() < 7:
		return
	etapa = uno[1]
	soy_anfitrion = uno[2] == "1"
	puedo_empezar = uno[3] == "1"
	var raza := int(uno[4])
	var color := int(uno[5])
	motivo = uno[6]
	if uno.size() > 9:
		velocidades = Vector2i(Partida3D.paso_de(int(uno[8])), Partida3D.paso_de(int(uno[9])))
	if etapa == "empieza":
		_abierta = false          # la conexión sigue, con la partida, que también se queda con la de Internet
		_reponer()
		_empezar()
		return
	if etapa == "cortada":
		var por_que := motivo
		_menu.abrir(_de_donde())
		_menu.avisar(por_que)
		return
	if etapa == "sala":
		if _menu.hoja == "red_opciones" and soy_anfitrion:      # ahí también se tocan la raza y el color
			if raza != _menu.nueva.raza:
				_red.red_elegir("raza", _menu.nueva.raza)
			if color != _menu.nueva.color:
				_red.red_elegir("color", _menu.nueva.color)
		else:
			_menu.nueva.raza = raza if raza else _menu.nueva.raza
			_menu.nueva.color = color if color else _menu.nueva.color
	var lista: String = _red.red_partidas() if etapa == "buscando" else ""
	var dicho: String = _red.red_charla() if etapa == "sala" else ""
	_ajustes()
	var ahora := "\n".join([sala, lista, dicho, str(_mis_ajustes)])
	if etapa == "sala" and _menu.hoja in ["red_crear", "red_unirse", "red_internet"]:
		_menu.abrir("red_sala")
	if ahora == _visto:
		return
	_visto = ahora
	jugadores = _filas(sala, 4).filter(func(c: PackedStringArray) -> bool: return c[0] != "#")
	partidas = _filas(lista, 4)
	charla = _filas(dicho, 2)
	_menu.armar()


# Las opciones de la partida: las manda quien la creó, y los demás las leen
func _ajustes() -> void:
	if etapa != "sala":
		return
	var nueva := _menu.nueva
	if soy_anfitrion:
		if nueva.ajustes != _mis_ajustes and _red.red_poner_ajustes(nueva.ajustes):
			_mis_ajustes = nueva.ajustes.duplicate()
	else:
		var hay: Dictionary = _red.red_ajustes()
		if not hay.is_empty() and hay != _mis_ajustes:
			_mis_ajustes = hay.duplicate()
			if _para_uno.is_empty():
				_para_uno = nueva.ajustes.duplicate()
			nueva.ajustes = hay.duplicate()


# Las de otro no quedan para la próxima partida propia: además, una sala del 2D puede tener alguna que el 3D no ofrece
func _reponer() -> void:
	if not _para_uno.is_empty():
		_menu.nueva.ajustes = _para_uno
		_para_uno = {}


func _opciones() -> Dictionary:
	return _menu.i.opciones_de_idioma().merged(_menu.nueva.opciones(), true).merged({"jugador": _quien()}, true).merged(de_prueba, true)


func _empezar() -> void:
	_menu.i.p.se_mira = mirando
	_menu.i.p.entra = entrando
	_menu.i.p.tandas = tandas
	_menu.i.p.velocidades_red = velocidades
	_menu.i.p.internet = internet
	internet = null
	await _menu.i.p.elegir({"modo": "red"}.merged(de_prueba))
	if not _menu.i.p.hay_partida:
		_menu.i.p.dejar_internet()
		_red.red_salir()
		salir()
		_menu.abrir("multijugador")
		_menu.avisar(_menu.i.sim.texto(_menu.i.p.por_que_no if _menu.i.p.por_que_no else "no_empezo"))


# La lista, y lo que contestó el servidor a crear, unirse o mirar
func _atender_internet() -> void:
	var como := internet.estado()
	var a := internet.aviso()
	if a and a.t == "no":
		pide_clave = a.get("por", "") in ["clave", "espera"]
		_visto = ""
		_menu.avisar(_t(DICE_QUE_NO.get(a.get("por", ""), "red_no_ocupado")))
		return
	if a:
		mirando = a.t == "mirando"
		entrando = a.t == "entrando"
		tandas = int(a.get("tandas", 0))
		falta = Time.get_ticks_msec() + int(a.get("falta", 0)) * 1000 if mirando else 0
		var yo := int(a.get("yo", 255))
		_abierta = _red.red_internet(_opciones(), Simulacion.RED_MIRA if mirando else Simulacion.RED_ENTRA if entrando else Simulacion.RED_CREA if yo == 1 else Simulacion.RED_INVITADO, yo, nombre_partida.strip_edges())
		if not _abierta:
			_menu.abrir("multijugador")
			return _menu.avisar(_t("no_empezo"))
		internet.pasar()
		_poner_velocidades()
		if entrando:
			_red.red_elegir("raza", _menu.nueva.raza)
			_red.red_elegir("color", _menu.nueva.color)
		if yo == 1 and dejar_abierta:
			_red.red_elegir("abierta", 1)
		_visto = ""
		pide_clave = false
		if _menu.hoja != "red_internet" and mirando:
			_menu.abrir("red_internet")
		return
	salas = internet.salas()
	if como == Internet.ADENTRO:
		return
	var ahora := str(como, salas, internet.volviendo())
	if ahora != _visto:
		_visto = ahora
		_menu.armar()


func _la_elegida() -> Dictionary:
	for s: Variant in salas:
		if s is Dictionary and str(s.get("id", "")) == sala_elegida:
			return s
	return {}


func _se_entra(s: Dictionary) -> bool:
	return s.get("version", "") == _version() and (int(s.get("lugares", 0)) > 0 if s.get("empezo", false) and s.get("entran", false) \
			else not s.get("empezo", false) and int(s.get("gente", 0)) < int(s.get("caben", 7)))


func _mirar() -> void:
	internet.pedir({"t": "mirar", "sala": sala_elegida})


func _entrar() -> void:
	var s := _la_elegida()
	if s.is_empty():
		return
	if s.get("empezo", false) and not _se_entra(s):
		return _mirar()
	if (s.get("clave", false) or s.get("empezo", false)) and not pide_clave:      # a la empezada no hay sala donde elegir el pueblo: se elige ahí
		pide_clave = true
		clave = ""
		return _menu.armar()
	nombre_partida = str(s.get("nombre", ""))
	internet.pedir({"t": "unirse", "sala": sala_elegida, "clave": clave})


func _crear() -> void:
	if internet:
		return internet.pedir({"t": "crear", "nombre": nombre_partida.strip_edges() if nombre_partida.strip_edges() else _quien(), "clave": clave, "mirar": dejar_mirar, "entran": dejar_abierta})
	_abierta = _red.red_crear(_opciones(), nombre_partida.strip_edges() if nombre_partida.strip_edges() else _quien(), clave)
	if not _abierta:
		_menu.avisar(motivo if motivo else _t("sin_multijugador"))
	_poner_velocidades()


# Quien crea la partida dice entre qué velocidades se la puede cambiar jugando
func _poner_velocidades() -> void:
	var v := Partida3D.VELOCIDADES
	_red.red_elegir("velocidades", v[velocidad_de] * 100 + v[velocidad_a] if cambia_velocidad else v[velocidad_fija] * 101)


func _velocidad_de_a(de: int, a: int) -> void:
	velocidad_de = de
	velocidad_a = a
	_menu.armar()


func _quien() -> String:
	var n := _menu.nueva.jugador.strip_edges()
	return n if n else _t("sin_nombre")


func _unirse() -> void:
	if direccion.strip_edges():
		_abierta = _red.red_unirse(0, direccion.strip_edges(), clave)
	elif elegida >= 0:
		_abierta = _red.red_unirse(elegida, "", clave)


func _mandar_clave() -> void:
	_red.red_clave(clave)


func _decir() -> void:
	if decir.strip_edges() and _red.red_decir(decir.strip_edges()):
		decir = ""
		var c: CampoInterfaz = _menu.piedra._hay["campo_decir"].pieza
		c.text = ""
		c.grab_focus.call_deferred()


func _t(que: String) -> String:
	return _menu._t(que)


# ---------- mostrar

func armar(menu: MenuInterfaz) -> void:
	_menu = menu
	if menu.hoja == "red_opciones":
		menu.nueva.armar()
		var h0 := menu.piedra
		if not soy_anfitrion:       # las ve: sólo se cambian las solapas
			var tapa := h0.pieza("no_se_toca", MenuNueva.TABLERO.grow_individual(0, 0, 90, 0), func() -> Control: return Control.new())
			h0.move_child.call_deferred(tapa, -1)
		return
	var h := menu.piedra
	h.pared("hoja")
	h.marco()
	h.letra("titulo", Rect2(150, 11, 500, 34), _t("red_nueva"), "titulo")
	match menu.hoja:
		"multijugador": _entrada(h)
		"red_crear": _hoja_crear(h)
		"red_unirse": _hoja_unirse(h)
		"red_internet": _hoja_internet(h)
		"red_sala": _sala(h)


func _tablero(h: HojaMenu, nombre: String, r: Rect2) -> void:
	h.losa(nombre, r, {"radios": Vector2(3, 3), "canto": 3.2, "alto": 1.0, "sombra": 4.5, "tono": Color(1.08, 1.08, 1.08)})


func _placa(h: HojaMenu, clave_: String, x: float, texto: String, tocar: Callable, mas := {}) -> void:
	h.boton(clave_, Rect2(Vector2(x, 538), PLACA), {"forma": "placa", "texto": texto, "tocar": tocar, "grupo": "placas"}.merged(mas, true))


# Un rótulo y al lado su renglón para escribir
func _renglon(h: HojaMenu, nombre: String, y: float, rotulo: String, escrito: String, vacio: String, bytes: int, cambiar: Callable, al_dar := Callable(), x := 100.0, ancho := 600.0) -> void:
	var corte := ancho * 0.42
	h.letra("rotulo_" + nombre, Rect2(x, y, corte - 10.0, 30), rotulo, "rotulo", {"lado": HORIZONTAL_ALIGNMENT_RIGHT, "renglones": 2})
	var estaba := h.has_node("campo_" + nombre)
	_menu.nueva._campo(h, nombre, Rect2(x + corte, y + 2, ancho - corte, 27), escrito, vacio, cambiar)
	var c: CampoInterfaz = h._hay["campo_" + nombre].pieza
	c.bytes = bytes
	if not estaba and al_dar.is_valid():
		c.text_submitted.connect(func(_q: String) -> void: al_dar.call())


func _entrada(h: HojaMenu) -> void:
	_tablero(h, "tablero", Rect2(150, 130, 500, 340))
	_renglon(h, "tu_nombre", 158, _t("tu_nombre"), _menu.nueva.jugador, _t("sin_nombre"), MenuNueva.LETRAS, func(que: String) -> void: _menu.nueva.jugador = que, Callable(), 170, 440)
	for k in 2:
		var cual: String = ["red_crear", "red_unirse"][k]
		h.boton(cual, Rect2(215 + k * 205, 250, PLACA.x, PLACA.y), {"forma": "placa", "texto": _t(cual), "tocar": _menu.abrir.bind(cual), "grupo": "placas"})
	h.letra("en_la_red_local", Rect2(170, 214, 460, 28), _t("red_local"), "encabezado")
	h.letra("por_internet", Rect2(170, 340, 460, 28), _t("red_por_internet"), "encabezado")
	h.boton("red_internet", Rect2(318, 376, PLACA.x, PLACA.y), {"forma": "placa", "texto": _t("red_ver_partidas"), "tocar": _menu.abrir.bind("red_internet"), "grupo": "placas"})
	_placa(h, "volver", 318, _t("volver"), _menu.atras)


func _hoja_crear(h: HojaMenu) -> void:
	_tablero(h, "tablero", Rect2(90, 120, 620, 300 if internet == null else 400))
	_renglon(h, "nombre_partida", 145, _t("red_nombre_partida"), nombre_partida, _quien(), MenuNueva.LETRAS, func(que: String) -> void: nombre_partida = que, _crear)
	_renglon(h, "clave", 200, _t("red_clave"), clave, "", MenuNueva.LETRAS, func(que: String) -> void: clave = que, _crear)
	var y := 255.0
	if internet:
		h.boton("dejar_abierta", Rect2(170, y + 10, 20, 20), {"forma": "casilla", "texto": "", "prendido": dejar_abierta, "tocar": func() -> void:
			dejar_abierta = not dejar_abierta
			_menu.armar()})
		h.letra("titulo_dejar_abierta", Rect2(200, y, 490, 40), _t("red_dejar_abierta"), "rotulo", {"lado": HORIZONTAL_ALIGNMENT_LEFT, "renglones": 2})
		y += 50.0
		h.boton("dejar_mirar", Rect2(170, y + 10, 20, 20), {"forma": "casilla", "texto": "", "prendido": dejar_mirar, "tocar": func() -> void:
			dejar_mirar = not dejar_mirar
			_menu.armar()})
		h.letra("titulo_dejar_mirar", Rect2(200, y, 490, 40), _t("red_dejar_mirar"), "rotulo", {"lado": HORIZONTAL_ALIGNMENT_LEFT, "renglones": 2})
		y += 50.0
	h.boton("cambia_velocidad", Rect2(170, y + 10, 20, 20), {"forma": "casilla", "texto": "", "prendido": cambia_velocidad, "tocar": func() -> void:
		cambia_velocidad = not cambia_velocidad
		_menu.armar()})
	h.letra("titulo_cambia_velocidad", Rect2(200, y, 490, 40), _t("red_velocidad_cambia"), "rotulo", {"lado": HORIZONTAL_ALIGNMENT_LEFT, "renglones": 2})
	if cambia_velocidad:      # una empuja a la otra: la más lenta nunca queda por encima
		_perilla(h, "velocidad_de", y + 50, _t("red_velocidad_lenta"), velocidad_de, func(n: int) -> void: _velocidad_de_a(n, maxi(n, velocidad_a)))
		_perilla(h, "velocidad_a", y + 90, _t("red_velocidad_rapida"), velocidad_a, func(n: int) -> void: _velocidad_de_a(mini(n, velocidad_de), n))
	else:
		_perilla(h, "velocidad_fija", y + 50, _t("red_velocidad_una"), velocidad_fija, func(n: int) -> void:
			velocidad_fija = n
			_menu.armar())
	_placa(h, "crear", 195, _t("red_crear"), _crear)
	_placa(h, "volver", 441, _t("cancelar"), _menu.atras)


# Una velocidad, de 1 a 9
func _perilla(h: HojaMenu, nombre: String, y: float, rotulo: String, cual: int, mover: Callable) -> void:
	h.letra("rotulo_" + nombre, Rect2(200, y, 220, 30), rotulo % cual, "rotulo", {"lado": HORIZONTAL_ALIGNMENT_LEFT})
	var b := h.pieza(nombre, Rect2(440, y + 3, 200, 24), func() -> Control: return PerillaMenu.new()) as PerillaMenu
	b.poner({"clave": nombre, "valor": cual - 1, "hasta": 8, "paso": 1, "salto": 1, "mover": func(n: int) -> void: mover.call(n + 1)})


func _hoja_unirse(h: HojaMenu) -> void:
	if etapa == "conectando":
		_tablero(h, "tablero", Rect2(150, 200, 500, 200))
		if motivo == "clave":
			h.letra("pide", Rect2(170, 225, 460, 50), _t("red_pide_clave"), "encabezado", {"renglones": 2})
			_renglon(h, "clave", 300, _t("red_clave"), clave, "", MenuNueva.LETRAS, func(que: String) -> void: clave = que, _mandar_clave, 170, 440)
			_placa(h, "unirse", 195, _t("red_unirse"), _mandar_clave)
			_placa(h, "volver", 441, _t("cancelar"), dejar_sala)
		else:
			h.letra("conectando", Rect2(170, 260, 460, 80), _t("red_conectando"), "encabezado", {"renglones": 3})
			_placa(h, "volver", 318, _t("cancelar"), dejar_sala)
		return
	_tablero(h, "tablero", Rect2(90, 70, 620, 450))
	h.letra("que_lista", Rect2(200, 82, 400, 30), _t("red_partidas"), "encabezado")
	h.losa("hueco", Rect2(108, 118, 584, 318), {"radios": Vector2(1, 1), "canto": 2.0, "alto": 1.0, "hundida": 1.0, "sombra": 0.0, "tono": Color(0.80, 0.77, 0.72)})
	var lista := h.lista("partidas", Rect2(110, 120, 580, 314))
	lista.empezar(52, 546)
	for p: PackedStringArray in partidas:
		var cual := int(p[0])
		lista.renglon("partida_%d" % cual, {"prendido": cual == elegida, "tocar": func() -> void:
			elegida = cual
			direccion = ""
			_menu.armar(), "doble": _unirse, "columnas": [[p[1], Rect2(20, 10, 330, 30), "renglon"],
				[_t("red_clave").trim_suffix(":") if p[2] == "1" else "", Rect2(360, 10, 200, 30), "renglon"]]})
	lista.completar(6)
	_renglon(h, "direccion", 448, _t("red_direccion"), direccion, "192.168.1.10", 45, func(que: String) -> void:
		direccion = que, _unirse, 100, 590)
	if motivo:
		h.letra("motivo", Rect2(100, 486, 600, 28), motivo, "rotulo", {"renglones": 2})
	_placa(h, "unirse", 195, _t("red_unirse"), _unirse)
	_placa(h, "volver", 441, _t("cancelar"), _menu.atras)


# La sala de Internet: las que esperan gente y las que se están jugando, que se pueden mirar
func _hoja_internet(h: HojaMenu) -> void:
	if _abierta or internet and internet.estado() == Internet.CONECTANDO:
		_tablero(h, "tablero", Rect2(150, 200, 500, 200))
		h.letra("conectando", Rect2(170, 220, 460, 160), _t("red_mirar_atraso") if mirando else _t("red_conectando"), "encabezado", {"renglones": 5})
		return _placa(h, "volver", 318, _t("cancelar"), dejar_sala if _abierta else _menu.atras)
	if internet == null or internet.estado() == Internet.SIN_SERVIDOR:
		_tablero(h, "tablero", Rect2(150, 200, 500, 200))
		h.letra("conectando", Rect2(170, 220, 460, 160), _t("red_sin_servidor"), "encabezado", {"renglones": 5})
		return _placa(h, "volver", 318, _t("volver"), _menu.abrir.bind("multijugador"))
	var empezada: bool = _la_elegida().get("empezo", false)
	if pide_clave and empezada:
		var con_clave: bool = _la_elegida().get("clave", false)
		_tablero(h, "tablero", Rect2(60, 190, 680, 260 if con_clave else 205))
		h.letra("pide", Rect2(80, 202, 640, 44), _t("red_va_a_surgir"), "encabezado", {"renglones": 2})
		_elegir_reino(h, 262, func(n: int) -> void:
			_menu.nueva.raza = n
			_menu.armar(), func(n: int) -> void:
			_menu.nueva.color = n
			_menu.armar())
		if con_clave:
			_renglon(h, "clave", 392, _t("red_clave"), clave, "", MenuNueva.LETRAS, func(que: String) -> void: clave = que, _entrar, 100, 600)
	elif pide_clave:
		_tablero(h, "tablero", Rect2(150, 200, 500, 200))
		h.letra("pide", Rect2(170, 225, 460, 50), _t("red_pide_clave"), "encabezado", {"renglones": 2})
		_renglon(h, "clave", 300, _t("red_clave"), clave, "", MenuNueva.LETRAS, func(que: String) -> void: clave = que, _entrar, 170, 440)
	if pide_clave:
		_placa(h, "unirse", 195, _t("red_unirse"), _entrar)
		return _placa(h, "volver", 441, _t("cancelar"), func() -> void:
			pide_clave = false
			_menu.armar())
	_tablero(h, "tablero", Rect2(60, 70, 680, 450))
	h.letra("que_lista", Rect2(200, 82, 400, 30), _t("red_por_internet"), "encabezado")
	h.losa("hueco", Rect2(76, 118, 648, 386), {"radios": Vector2(1, 1), "canto": 2.0, "alto": 1.0, "hundida": 1.0, "sombra": 0.0, "tono": Color(0.80, 0.77, 0.72)})
	var lista := h.lista("salas", Rect2(78, 120, 644, 382))
	lista.empezar(54, 610)
	for s: Variant in salas:
		if s is Dictionary:
			var cual := str(s.get("id", ""))
			var empezo: bool = s.get("empezo", false)
			var como := _t("red_hace") % int(s.get("minutos", 0)) if empezo else _t("red_espera_gente")
			if s.get("version", "") != _version():
				como = _t("red_otra_version")
			elif empezo and _se_entra(s):
				como = _t("red_se_entra")
			elif empezo and not s.get("mirar", false):
				como = _t("red_no_se_mira")
			lista.renglon("sala_" + cual, {"prendido": cual == sala_elegida, "tocar": func() -> void:
				sala_elegida = cual
				_menu.armar(), "doble": _entrar, "columnas": [[str(s.get("nombre", "")), Rect2(16, 11, 215, 30), "renglon"],
					["%d/%d" % [int(s.get("gente", 0)), int(s.get("caben", 7))], Rect2(236, 11, 50, 30), "renglon"], [como, Rect2(290, 11, 200, 30), "renglon"],
					[_t("red_clave").trim_suffix(":").strip_edges() if s.get("clave", false) and (not empezo or _se_entra(s)) else "", Rect2(494, 11, 106, 30), "renglon"]]})
	lista.completar(7)
	if salas.is_empty():
		h.letra("nadie", Rect2(90, 279, 600, 60), _t("red_nadie"), "encabezado", {"renglones": 2})
	var s := _la_elegida()
	var misma: bool = s.get("version", "") == _version()
	var jugando: bool = s.get("empezo", false)
	_placa(h, "crear", 60, _t("red_crear"), _menu.abrir.bind("red_crear"))
	_placa(h, "unirse", 232, _t("red_unirse"), _entrar, {"apagado": not _se_entra(s)})
	_placa(h, "mirar", 404, _t("red_mirar"), _mirar, {"apagado": not misma or not jugando or not s.get("mirar", false)})
	_placa(h, "volver", 576, _t("volver"), _menu.atras)


func _elegir_reino(h: HojaMenu, y: float, de_raza: Callable, de_color: Callable) -> void:
	h.letra("titulo_raza", Rect2(76, y, 150, 64), _t("tu_pueblo"), "rotulo", {"renglones": 2})
	for k in MenuNueva.RAZAS:
		var n: int = MenuNueva.POR_NOMBRE[k]
		h.boton("raza%d" % n, Rect2(240 + k % 5 * 96, y + k / 5 * 34, 96, 34), {"texto": _t("raza%d" % n), "prendido": n == _menu.nueva.raza, "grupo": "raza",
				"tocar": de_raza.bind(n), "renglones": 2})
	h.letra("titulo_color", Rect2(76, y + 78, 150, 34), _t("tu_color"), "rotulo", {"renglones": 2})
	for n in range(1, MenuNueva.COLORES + 1):
		h.boton("color%d" % n, Rect2(240 + (n - 1) * 40, y + 78, 38, 34), {"texto": "", "prendido": n == _menu.nueva.color, "color": Reino.COLORES[n],
				"tocar": de_color.bind(n)})


func _sala(h: HojaMenu) -> void:
	_tablero(h, "tablero_gente", Rect2(60, 52, 680, 118))
	for k in 7:
		if k >= jugadores.size():
			break
		var j: PackedStringArray = jugadores[k]
		var r := Rect2(78 + (k % 2) * 330, 60 + k / 2 * 26, 320, 25)
		h.letra("jugador%d" % k, r, ("✔ " if j[2] == "1" else "—  ") + j[1], "encabezado" if j[3] == "1" else "renglon", {"lado": HORIZONTAL_ALIGNMENT_LEFT})
	_tablero(h, "tablero_charla", Rect2(60, 178, 680, 150))
	h.letra("mensajes", Rect2(76, 184, 120, 24), _t("red_mensajes"), "rotulo", {"lado": HORIZONTAL_ALIGNMENT_LEFT})
	var dichos := charla.slice(-4)
	for k in dichos.size():
		h.letra("dicho%d" % k, Rect2(200, 184 + k * 25, 525, 24), _t("rotulo_y_valor") % [dichos[k][0], dichos[k][1]], "renglon", {"lado": HORIZONTAL_ALIGNMENT_LEFT})
	var estaba := h.has_node("campo_decir")
	_menu.nueva._campo(h, "decir", Rect2(76, 290, 648, 27), decir, "", func(que: String) -> void: decir = que)
	var c: CampoInterfaz = h._hay["campo_decir"].pieza
	c.bytes = LETRAS_CHARLA
	if not estaba:
		c.text_submitted.connect(func(_q: String) -> void: _decir())
	_tablero(h, "tablero_reino", Rect2(60, 336, 680, 188))
	_elegir_reino(h, 348, func(n: int) -> void: _red.red_elegir("raza", n), func(n: int) -> void: _red.red_elegir("color", n))
	h.boton("opciones_partida", Rect2(300, 472, 200, 40), {"texto": _t("opciones"), "tocar": _menu.abrir.bind("red_opciones")})
	h.letra("velocidades", Rect2(508, 472, 222, 40), _t("red_velocidad_fija") % velocidades.x if velocidades.x == velocidades.y else _t("red_velocidad_entre") % [velocidades.x, velocidades.y],
			"rotulo", {"renglones": 2})
	var listo: bool = jugadores.any(func(j: PackedStringArray) -> bool: return j[3] == "1" and j[2] == "1")
	_placa(h, "listo", 110 if soy_anfitrion else 195, _t("red_listo"), func() -> void: _red.red_elegir("listo", 0 if listo else 1), {"prendido": listo})
	if soy_anfitrion:
		_placa(h, "comenzar", 318, _t("empezar"), func() -> void: _red.red_elegir("empezar", 1), {"apagado": not puedo_empezar})
	_placa(h, "volver", 526 if soy_anfitrion else 441, _t("volver"), dejar_sala)
