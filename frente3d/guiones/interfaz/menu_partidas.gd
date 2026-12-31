# Cargar y guardar, como en el 2D (OGFILEA.cpp): se elige una de la lista y se aprieta qué hacer con ella; dos clics en la elegida también. Al guardar, el primer
# renglón es para escribir con qué nombre: si no se escribe nada, va el que pondría el 2D, que se lee ahí. «Guardar nueva» está siempre. «Borrar» también está al cargar, que en el 2D no. GPL-3.0-or-later. Parte de 7k-moderno.
class_name MenuPartidas
extends RefCounted

const TABLERO := Rect2(81, 115, 638, 398)
const RENGLON := 62.0
const SE_VEN := 5
const BYTES := 32               # lo que puede medir el nombre: con más, el 2D lo corta en su lista
const RESERVADOS: Array[String] = ["AUTO", "AUTO2", "AUTO3D", "AUTO3D2", "CON", "PRN", "AUX", "NUL"]      # los pisa el juego cuando guarda solo, o no los acepta Windows

var elegida := ""              # su ruta; al guardar, "" es una nueva
var escrito := ""              # el nombre de la nueva, como se lo va escribiendo
var lista: ListaMenu

var _menu: MenuInterfaz
var _recien := false            # se acaba de abrir: el renglón del nombre ya espera que se escriba
var _rutas: Array[String] = []


## Se abre desde otra hoja: desde arriba, y elegida la última que se guardó o se cargó, como el 2D
func abrir(menu: MenuInterfaz) -> void:
	_menu = menu
	elegida = menu.i.p.archivo if menu.hoja == "cargar" else ""
	escrito = ""
	_recien = true
	if lista:
		lista.corre.scroll_vertical = 0


func _elegir(ruta: String) -> void:
	elegida = ruta
	_menu.armar()


func _mover(cuanto: int) -> void:
	if _rutas:
		_elegir(_rutas[clampi(_rutas.find(elegida) + cuanto, 0, _rutas.size() - 1)])
		lista.traer("archivo_" + elegida)


func _hacer() -> void:
	if _menu.hoja == "cargar":
		if elegida:
			var p := _menu.i.p
			# como el 2D: con una en curso queda como se la guardó, también en pausa (Sys::load_game); desde el menú principal, siempre en marcha (OGAMMAIN.cpp)
			_menu._empezar({"partida": elegida, "velocidad": -1} if p.hay_partida and p.sigue else {"partida": elegida})
	elif elegida == "":
		guardar_nueva()
	else:
		_pisar(elegida)


func _pisar(ruta: String) -> void:
	_menu.preguntar(ruta.get_file().get_basename() + "\n" + _menu._t("pisar"), func() -> void: _menu._guardar_en(ruta, true), func() -> void: _menu.abrir("guardar"))


func guardar_nueva() -> void:
	var carpeta := _menu.carpeta_para_guardar()
	var nombre := nombre_de_archivo(escrito)
	if nombre == "":
		_menu._guardar_en(carpeta.path_join(_menu.i.sim.nombre_para_guardar(carpeta)), false)
		return
	for a in DirAccess.get_files_at(carpeta):      # «Mi reino» y «mi reino» son la misma: en Windows no pueden estar las dos
		if a.to_lower() == (nombre + ".SAV").to_lower():
			_pisar(carpeta.path_join(a))
			return
	_menu._guardar_en(carpeta.path_join(nombre + ".SAV"), false)


## Lo escrito, sin lo que no puede ir en el nombre de un archivo, acá o en Windows
static func nombre_de_archivo(que: String) -> String:
	var r := ""
	for letra in que:
		r += " " if letra in "/\\:*?\"<>|%" or letra.unicode_at(0) < 32 else letra
	r = r.strip_edges()
	if r.to_upper().ends_with(".SAV"):
		r = r.left(-4)
	r = r.lstrip(". ").rstrip(". ")
	var antes_del_punto := r.get_slice(".", 0).strip_edges()      # para Windows, «con.algo» también es «con»
	var puerto := antes_del_punto.length() == 4 and antes_del_punto.left(3).to_upper() in ["COM", "LPT"] and antes_del_punto[3] in "123456789"
	return antes_del_punto + "_" + r.substr(antes_del_punto.length()) if puerto or antes_del_punto.to_upper() in RESERVADOS else r


func _escribir(que: String) -> void:
	escrito = que
	if elegida:                     # escribiendo se vuelve a la nueva
		elegida = ""
		_menu.armar()


# El renglón de la nueva, arriba de la lista y siempre a la vista
func _nueva(h: HojaMenu, de: Vector2) -> void:
	var lugar := Rect2(de + Vector2(236, 43), Vector2(326, 34))
	h.losa("fondo_nombre", Rect2(de + Vector2(34, 31), Vector2(538, RENGLON - 2.0)), {"radios": Vector2(1, 1), "canto": 1.6, "alto": 0.8, "sombra": 0.0, "tono": Color(1.02, 0.98, 0.90)})
	h.letra("titulo_nombre", Rect2(de + Vector2(44, 43), Vector2(184, 34)), _menu._t("archivo"), "renglon", {"lado": HORIZONTAL_ALIGNMENT_LEFT})
	var estaba := h.has_node("campo_nombre")
	_menu.nueva._campo(h, "nombre", lugar, escrito, _menu.i.sim.nombre_para_guardar(_menu.carpeta_para_guardar()).get_basename(), _escribir)
	var c: CampoInterfaz = h._hay["campo_nombre"].pieza
	c.bytes = BYTES
	if not estaba:
		c.text_submitted.connect(func(_que: String) -> void: _hacer())
	if _recien:
		c.text = ""
		c.grab_focus.call_deferred()
	elif elegida:
		c.release_focus()
	_recien = false


# GameFileArray::del_game: pregunta, y saca ese archivo, con su campo, y ningún otro. Queda elegida la que toma su lugar
func _borrar() -> void:
	var ruta := elegida
	var desde := _menu.hoja
	var k := _rutas.find(ruta)
	_menu.preguntar(_como_se_llama(ruta).get_basename() + "\n" + _menu._t("borrar_partida"), func() -> void:
		var bien := DirAccess.remove_absolute(ruta) == OK
		if bien:
			if FileAccess.file_exists(Mapa3D.campo_de(ruta)):
				DirAccess.remove_absolute(Mapa3D.campo_de(ruta))
			Caidos3D.borrar(ruta)
			elegida = _rutas[k + 1] if k + 1 < _rutas.size() else _rutas[k - 1] if k > 0 else ""
		_menu.abrir(desde)
		if not bien:
			_menu.avisar(_menu._t("no_borro")), func() -> void: _menu.abrir(desde))


func armar(menu: MenuInterfaz) -> void:
	_menu = menu
	var h := menu.piedra
	var cargar := menu.hoja == "cargar"
	var de := TABLERO.position
	var hay := menu._guardadas()
	_rutas.clear()
	for a: Array in hay:
		_rutas.append(a[1])
	if not cargar:
		_rutas.push_front("")
	var ven := SE_VEN if cargar else SE_VEN - 1
	var baja := 0.0 if cargar else RENGLON
	if not elegida in _rutas:
		elegida = _rutas[0] if _rutas else ""
	h.losa("tablero", TABLERO, {"radios": Vector2(1.5, 1.5), "canto": 3.4, "alto": 1.1, "filete": 1.2, "hilo": 5.4, "sombra": 6.0, "tono": Color(0.95, 0.925, 0.88)})
	h.losa("hueco", Rect2(de + Vector2(32, 29), Vector2(542, 314)), {"radios": Vector2(1, 1), "canto": 2.0, "alto": 1.0, "hundida": 1.0, "sombra": 0.0, "tono": Color(0.80, 0.77, 0.72)})
	lista = h.lista("partidas", Rect2(de + Vector2(34, 31 + baja), Vector2(576, RENGLON * ven)))
	lista.empezar(RENGLON, 538)
	for a: Array in hay:
		var dice := menu.dice_de(a)
		var ruta: String = a[1]
		var valor := func(que: String, cuanto: String) -> String: return menu._t("rotulo_y_valor") % [menu._t(que), cuanto]
		lista.renglon("archivo_" + ruta, {"prendido": ruta == elegida, "tocar": _elegir.bind(ruta), "doble": _hacer, "ayuda": ruta,
				"color": Reino.COLORES[int(dice[2])], "lugar_color": Rect2(12, 13, 34, 36), "columnas": [
				[dice[0], Rect2(60, 6, 260, 25), "renglon"], [valor.call("fecha_del_juego", dice[1]), Rect2(60, 31, 260, 25), "renglon"],
				[LetraMenu.recortar(valor.call("archivo", _como_se_llama(ruta)), "renglon_chico", 202.0), Rect2(328, 8, 202, 23), "renglon_chico"], [valor.call("fecha_del_archivo", dice[3]), Rect2(328, 31, 202, 23), "renglon_chico"]]})
	lista.completar(ven)
	lista.terminar()
	if not cargar:
		_nueva(h, de)
	if hay.is_empty() and cargar:
		h.letra("ninguna", Rect2(de + Vector2(44, 31), Vector2(518, RENGLON)), menu._t("sin_guardadas"), "renglon")
	h.con_flechas = _mover
	h.con_intro = _hacer
	var y := de.y + 351.0
	var boton := func(clave: String, x: float, que: String, tocar: Callable, apagado := false, ayuda := "") -> void:
		h.boton(clave, Rect2(de.x + x, y, 106, 30), {"texto": menu._t(que), "tocar": tocar, "grupo": "botones", "apagado": apagado, "ayuda": ayuda, "renglones": 2})
	if cargar:
		boton.call("abrir", 34, "abrir", _hacer, elegida == "")
	else:
		boton.call("guardar_encima", 34, "guardar_encima", _hacer)
		boton.call("archivo_nuevo", 147, "guardar_nueva", guardar_nueva, false, menu.carpeta_para_guardar())
	boton.call("borrar", 260, "borrar", _borrar, elegida == "")
	boton.call("volver", 466, "cancelar", menu.atras)
	if menu._aviso:
		h.losa("aviso_atras", Rect2(200, 520, 400, 34), {"radios": Vector2(1.5, 1.5), "canto": 3.0, "alto": 1.0, "filete": 1.0, "sombra": 4.0})
		h.letra("aviso_abajo", Rect2(208, 520, 384, 34), menu._aviso, "rotulo", {"renglones": 2})


func _como_se_llama(ruta: String) -> String:
	return _menu._t("vista_clasica") if VistaClasica.es_copia(ruta) else ruta.get_file()
