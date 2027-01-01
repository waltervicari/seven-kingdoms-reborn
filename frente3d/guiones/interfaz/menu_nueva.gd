# La partida nueva: la hoja de piedra del 2D con sus cuatro solapas, y cada opción donde estaba. Qué cambia cada nivel de dificultad y cuánto vale el puntaje
# lo dice el juego (Simulacion.ajustes y dificultad); acá no hay ninguna regla.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name MenuNueva
extends RefCounted

const RECUERDOS := "user://partida_nueva.cfg"        # propio: la configuración del 2D no se toca
const HOJAS := ["basicas", "avanzadas1", "avanzadas2", "objetivos"]
const RAZAS := 10
const COLORES := 7
const A_MEDIDA := 6            # el nivel, cuando se tocó algo de lo que fija
const LETRAS := 20             # bytes: HUMAN_NAME_LEN, y lo que mide el campo del número en el 2D

# Dónde va todo, en puntos de 800 x 600: OGAMSING.cpp y GameOptionLabels.cpp
const ANCHO := 78.0            # de un botón, y su alto
const ALTO := 32.0
const CUADRADO := 35.0         # el de un color, el del número, el + y el -
const TABLERO := Rect2(89, 179, 621, 316)
const SOLAPAS := [Rect2(89, 129, 136, 50), Rect2(232, 129, 136, 50), Rect2(375, 129, 136, 50), Rect2(517, 129, 137, 50)]
const POR_NOMBRE := [6, 8, 3, 7, 2, 9, 1, 5, 4, 10]      # las razas, en el orden del 2D

const A_LA_IZQUIERDA := {"renglones": 2, "lado": HORIZONTAL_ALIGNMENT_LEFT, "grupo": "rotulos"}      # los rótulos de una hoja, todos con la misma letra

# De cada una: qué es, cómo se titula, qué se puede elegir, dónde empieza, y sus textos si no son "terreno1" (que se dicen con su nombre)
const FILAS := {
	"basicas": [["terreno", "terreno", [1, 2, 3], Vector2(168, 399)], ["tierra", "tierra", [1, 2, 3], Vector2(439, 399)]],
	"avanzadas1": [["explorado", "explorado", [1, 0], Vector2(335, 227)], ["niebla", "niebla", [1, 0], Vector2(335, 259)], ["tesoro", "tesoro_tuyo", [1, 2, 3, 4], Vector2(335, 291)],
		["tesoro_rivales", "tesoro_rivales", [1, 2, 3, 4], Vector2(335, 323), "tesoro"], ["agresividad", "agresividad", [1, 2, 3, 4], Vector2(335, 355)],
		["fryhtans", "fryhtans", [0, 1, 2], Vector2(335, 387)], ["reinos_al_azar", "reinos_al_azar", [1, 0], Vector2(335, 419), "si_no"]],
	"avanzadas2": [["recursos_cerca", "recursos_cerca", [1, 0], Vector2(332, 256), "si_no"], ["pueblos", "pueblos_independientes", [7, 15, 30], Vector2(332, 288)],
		["resistencia", "resistencia_independiente", [1, 2, 3], Vector2(332, 320)], ["surgen_pueblos", "surgen_pueblos", [1, 0], Vector2(332, 352), "si_no"],
		["surgen_reinos", "surgen_reinos", [1, 0], Vector2(332, 384), "si_no"], ["sucesos", "sucesos", [0, 1, 2, 3], Vector2(332, 416)]],
}
# Los que se cambian de a uno, con el + y el -: en qué hoja y dónde está su número
const NUMEROS := {"reinos": ["basicas", Vector2(560, 287)], "recursos": ["avanzadas2", Vector2(332, 224)]}
const METAS := [["meta_aliados", ""], ["meta_fryhtans", ""], ["meta_poblacion", "cuanta_poblacion"], ["meta_economia", "cuanta_economia"], ["meta_puntaje", "cuanto_puntaje"], ["meta_plazo", "cuantos_anios"]]
const METAS_Y := 280.0        # en el 2D, 18 más abajo: con una meta más, la última tocaba el borde

var raza := 1
var color := 1
var jugador := ""              # vacío: el que trae el juego
var mapa := ""                 # como se escribió
var a_mano := false            # lo escribió quien juega, y todavía no lo jugó
var ajustes := {}              # los de SIM_AJUSTES (puente/sim/sim.h), por su nombre
var hoja: String = HOJAS[0]

var _menu: MenuInterfaz


func abrir(menu: MenuInterfaz) -> void:
	_menu = menu
	hoja = HOJAS[0]
	if mapa == "" or not a_mano:             # el 2D propone uno nuevo cada vez
		mapa = str(randi() % 9999 + 1)
		a_mano = false
	if ajustes.is_empty():
		ajustes = menu.i.sim.ajustes(1)
		if not menu.i.p.automatica:          # una prueba no puede depender de lo que eligió alguien
			recordar()


## Empezó una partida. Si era el mapa que se había escrito, la próxima vez toca otro.
func empezo(semilla: int) -> void:
	if numero_de(mapa) == semilla:
		a_mano = false


## Lo que se eligió la última vez que se empezó una. Lo que no sirva se cambia por lo que trae el juego.
func recordar() -> void:
	var c := ConfigFile.new()
	if c.load(RECUERDOS) != OK:
		return
	raza = clampi(int(c.get_value("reino", "raza", 1)), 1, RAZAS)
	color = clampi(int(c.get_value("reino", "color", 1)), 1, COLORES)
	jugador = str(c.get_value("reino", "jugador", ""))
	var habia := {}
	for k: String in ajustes:
		habia[k] = int(c.get_value("ajustes", k, ajustes[k]))
	ajustes = _menu.i.sim.ajustes(habia.dificultad, habia)


func _anotar() -> void:
	var c := ConfigFile.new()
	c.set_value("reino", "raza", raza)
	c.set_value("reino", "color", color)
	c.set_value("reino", "jugador", jugador)
	for k: String in ajustes:
		c.set_value("ajustes", k, ajustes[k])
	c.save(RECUERDOS)


## Lo que lleva Simulacion.iniciar().
func opciones() -> Dictionary:
	var semilla := numero_de(mapa)
	return {"modo": "nueva", "semilla": semilla if semilla else randi() % 9999 + 1, "raza": raza, "color": color, "jugador": jugador.strip_edges(), "ajustes": ajustes.duplicate()}


## Como lo lee el 2D (Info::read_map_id): sólo las cifras, con lo que haya en el medio, "12.345" o "12 345"; negativo, si el menos está pegado a la primera.
static func numero_de(escrito: String) -> int:
	var n := 0
	var menos := false
	var cifras := 0
	for k in escrito.length():
		var c := escrito.unicode_at(k) - 48
		if c >= 0 and c <= 9:
			if cifras == 0:
				menos = k > 0 and escrito[k - 1] == "-"
			cifras += 1
			n = (n * 10 + c) & 0xFFFFFFFF
	n = (-n if menos else n) & 0xFFFFFFFF
	return n - 0x100000000 if n > 0x7FFFFFFF else n


# ---------- elegir

## Una de las que fija el nivel deja la dificultad a medida, como en el 2D: es de ésas si al poner el nivel de nuevo vuelve atrás.
func elegir(que: String, valor: int) -> void:
	if ajustes[que] == valor:
		return
	ajustes[que] = valor
	if ajustes.dificultad != A_MEDIDA and _menu.i.sim.ajustes(ajustes.dificultad, ajustes)[que] != valor:
		ajustes.dificultad = A_MEDIDA


func nivel(cual: int) -> void:
	if cual == A_MEDIDA:           # no es algo que se elija: es lo que queda al tocar lo demás
		hoja = "avanzadas1"
	else:
		ajustes = _menu.i.sim.ajustes(cual, ajustes)


# Los mismos pasos que los botones del 2D. Si se pasa, queda donde estaba
func _sumar(que: String, para: int) -> void:
	var hay: int = ajustes[que]
	var paso := 1 if NUMEROS.has(que) else 100
	if que == "cuantos_anios":
		paso = 5 if hay > 20 or (hay == 20 and para > 0) else 1
	elif que == "cuanto_puntaje" and (hay > 2000 or (hay == 2000 and para > 0)):
		paso = 500
	var prueba := ajustes.merged({que: hay + para * paso}, true)
	if _menu.i.sim.ajustes(0, prueba)[que] != prueba[que]:
		return
	if NUMEROS.has(que):
		elegir(que, prueba[que])
	else:
		ajustes = prueba


# ---------- mostrar

func armar() -> void:
	var h := _menu.piedra
	h.pared("hoja")
	h.marco()
	h.letra("titulo", Rect2(200, 11, 400, 34), _t("red_nueva" if _menu.hoja == "red_opciones" else "titulo_nueva"), "titulo")
	var va := HOJAS.find(hoja)
	for k in HOJAS.size():
		if k != va:                # la elegida es parte del tablero, que va encima de las otras
			_solapa(h, k, "solapa")
	h.losa("dificultad_atras", Rect2(713, 179, 74, 55), {"radios": Vector2(5, 5), "canto": 3.0, "alto": 0.9, "sombra": 3.5, "tono": Color(1.08, 1.08, 1.08)})
	h.losa("tablero", TABLERO, {"radios": Vector2(5, 6), "canto": 3.2, "alto": 1.0, "sombra": 4.5, "tono": Color(1.08, 1.08, 1.08)}, SOLAPAS[va].grow_individual(0, 0, 0, 20))
	_solapa(h, va, "nada")
	h.letra("dificultad_titulo", Rect2(717, 184, 66, 21), _t("dificultad"), "rotulo")
	h.letra("dificultad_total", Rect2(717, 206, 66, 21), str(_menu.i.sim.dificultad(ajustes)), "rotulo")
	match hoja:
		"basicas": _basicas(h)
		"objetivos": _objetivos(h)
		"avanzadas1":
			h.letra("titulo_numero_de_mapa", Rect2(494, 228, 66, 30), _t("numero_de_mapa"), "rotulo")
			_campo(h, "numero_de_mapa", Rect2(564, 230, 126, 25), mapa, "", func(que: String) -> void:
				mapa = que
				a_mano = true)
	for n: String in NUMEROS:
		if NUMEROS[n][0] == hoja:
			_numero(h, n, Rect2(NUMEROS[n][1], Vector2(CUADRADO, ALTO)), str(ajustes[n] - int(n == "reinos")))
	if hoja == "avanzadas2":
		h.letra("titulo_recursos", Rect2(138, 223, 190, 34), _t("recursos"), "rotulo", A_LA_IZQUIERDA)
	for f: Array in FILAS.get(hoja, []):
		var textos: String = f[4] if f.size() > 4 else f[0]
		var de: Vector2 = f[3]
		if hoja == "basicas":      # el título, arriba
			h.letra("titulo_" + f[0], Rect2(de.x, 373, ANCHO * 3, 25), _t(f[1]), "rotulo")
		else:
			h.letra("titulo_" + f[0], Rect2(156 if hoja == "avanzadas1" else 138, de.y - 1, 175 if hoja == "avanzadas1" else 190, ALTO + 2), _t(f[1]), "rotulo", A_LA_IZQUIERDA)
		_fila(h, f[0], f[2], de, ajustes[f[0]], func(n: int) -> void: elegir(f[0], n), func(n: int) -> String:
			return _t("si" if n else "no") if textos == "si_no" else _t(textos + str(n)))
	if _menu.hoja == "red_opciones":       # en red las mira la sala, que es la que empieza: desde acá sólo se vuelve
		h.boton("volver", Rect2(318, 538, 165, 46), {"forma": "placa", "texto": _t("volver_a_la_sala"), "tocar": _menu.atras, "grupo": "placas"})
		return
	h.boton("empezar", Rect2(195, 538, 165, 46), {"forma": "placa", "texto": _t("empezar"), "tocar": empezar, "grupo": "placas"})
	h.boton("volver", Rect2(441, 538, 165, 46), {"forma": "placa", "texto": _t("cancelar"), "tocar": _menu.atras, "grupo": "placas"})


func empezar() -> void:
	_anotar()
	_menu._empezar(opciones())


func _solapa(h: HojaMenu, k: int, forma: String) -> void:
	h.boton("hoja_" + HOJAS[k], SOLAPAS[k].grow_individual(0, 0, 0, 3), {"forma": forma, "estilo": "solapa", "texto": _t(HOJAS[k]), "renglones": 2, "grupo": "solapas", "tocar": func() -> void:
		hoja = HOJAS[k]
		_menu.armar()})


func _basicas(h: HojaMenu) -> void:
	h.letra("titulo_raza", Rect2(94, 205, 122, 64), _t("tu_pueblo"), "rotulo", {"renglones": 2})
	for k in RAZAS:
		var n: int = POR_NOMBRE[k]
		_boton(h, "raza%d" % n, Rect2(222 + k % 5 * ANCHO, 205 + k / 5 * ALTO, ANCHO, ALTO), _t("raza%d" % n), func() -> void: raza = n, {"prendido": n == raza, "grupo": "raza", "renglones": 2})
	h.letra("titulo_color", Rect2(100, 287, 92, ALTO), _t("tu_color"), "rotulo", {"renglones": 2})
	for n in range(1, COLORES + 1):
		_boton(h, "color%d" % n, Rect2(195 + (n - 1) * CUADRADO, 287, CUADRADO, ALTO), "", func() -> void: color = n, {"prendido": n == color, "color": Reino.COLORES[n]})
	h.letra("titulo_reinos", Rect2(450, 280, 104, 47), _t("rivales"), "rotulo", {"renglones": 3})
	h.letra("titulo_nivel", Rect2(94, 335, 108, ALTO), _t("dificultad"), "rotulo", {"renglones": 2})
	for n in range(1, A_MEDIDA + 1):
		_boton(h, "dificultad%d" % n, Rect2(205 + (n - 1) * ANCHO, 335, ANCHO, ALTO), _t("nivel%d" % n), nivel.bind(n), {"prendido": n == ajustes.dificultad, "grupo": "nivel"})
	h.letra("titulo_tu_nombre", Rect2(190, 446, 122, 27), _t("tu_nombre"), "rotulo", {"lado": HORIZONTAL_ALIGNMENT_RIGHT})
	_campo(h, "tu_nombre", Rect2(320, 447, 250, 25), jugador, _t("sin_nombre"), func(que: String) -> void: jugador = que)


func _objetivos(h: HojaMenu) -> void:
	h.letra("se_gana", Rect2(213, METAS_Y - 69.0, 486, 30), _t("se_gana"), "encabezado", {"lado": HORIZONTAL_ALIGNMENT_LEFT})
	_meta(h, 0, "meta_vencer", [_t("meta_vencer")], func() -> void: pass, true)
	for k in METAS.size():
		var que: String = METAS[k][0]
		var cuanto: String = METAS[k][1]
		# lo que va antes y después del número, que tiene su cuadro
		var partes := _alrededor(_t("meta_plazo:%d" % ajustes.cuantos_anios), str(ajustes.cuantos_anios)) if que == "meta_plazo" else Array(_t(que).split("%s"))
		_meta(h, k + 1, que, partes, func() -> void: elegir(que, 1 - ajustes[que]), ajustes[que] == 1)
		if cuanto:
			var y := METAS_Y + (k + 1) * 32.0 - 31.0
			var dice := TemaInterfaz.miles(ajustes[cuanto])
			_numero(h, cuanto, Rect2(452, y, ANCHO, ALTO), dice + (" " + partes[1] if que == "meta_plazo" else ""))


func _meta(h: HojaMenu, k: int, que: String, partes: Array, tocar: Callable, si: bool) -> void:
	var y := METAS_Y + k * 32.0 - 31.0 + (3.0 if k == 0 else 0.0)
	_boton(h, que, Rect2(214, y + 6.0, 20, 20), "", tocar, {"forma": "casilla", "prendido": si})
	var con_numero := partes.size() > 1
	h.letra("titulo_" + que, Rect2(245, y - 1.0, 203 if con_numero else 369, 34), partes[0].strip_edges(), "rotulo", A_LA_IZQUIERDA)
	if con_numero and que != "meta_plazo" and partes[1].strip_edges():
		h.letra("sigue_" + que, Rect2(604, y - 1.0, 98, 34), partes[1].strip_edges(), "rotulo", A_LA_IZQUIERDA)


static func _alrededor(dice: String, numero: String) -> Array:
	var donde := dice.find(numero)
	return [dice.left(donde), dice.substr(donde + numero.length()).strip_edges()] if donde >= 0 else [dice, ""]


func _t(que: String) -> String:
	return _menu._t(que)


# Uno que cambia algo de la hoja, y la hoja se vuelve a armar
func _boton(h: HojaMenu, clave: String, lugar: Rect2, texto: String, tocar: Callable, mas := {}) -> BotonMenu:
	return h.boton(clave, lugar, {"texto": texto, "tocar": func() -> void:
		tocar.call()
		_menu.armar()}.merged(mas, true))


func _fila(h: HojaMenu, que: String, valores: Array, de: Vector2, elegido: int, elige: Callable, dice: Callable) -> void:
	for k in valores.size():
		var n: int = valores[k]
		_boton(h, que + str(n), Rect2(de + Vector2(k * ANCHO, 0), Vector2(ANCHO, ALTO)), dice.call(n), elige.bind(n), {"prendido": n == elegido, "grupo": que, "renglones": 2})


# Un cuadro con el número, y al lado el + y el -
func _numero(h: HojaMenu, que: String, cuadro: Rect2, dice: String) -> void:
	h.losa("cuadro_" + que, cuadro, {"radios": Vector2(1.6, 1.6), "canto": 2.6, "alto": 0.9, "filete": 0.95, "sombra": 0.0, "tono": Color(1.10, 1.10, 1.10)})
	h.letra("cuanto_" + que, cuadro.grow_individual(-4, 0, -4, 0), dice, "rotulo")
	for para: int in [1, -1]:
		var x := cuadro.end.x + (CUADRADO if para < 0 else 0.0)
		_boton(h, que + ("-" if para < 0 else "+"), Rect2(x, cuadro.position.y, CUADRADO, ALTO), "−" if para < 0 else "+", _sumar.bind(que, para), {"estilo": "encabezado"})


func _campo(h: HojaMenu, que: String, lugar: Rect2, escrito: String, vacio: String, cambiar: Callable) -> void:
	h.losa("hueco_" + que, lugar, {"radios": Vector2(1.6, 1.6), "canto": 2.2, "alto": 0.9, "hundida": 1.0, "sombra": 0.0, "tono": Color(1.10, 1.09, 1.07)})
	var c := h.pieza("campo_" + que, lugar.grow_individual(-5, 0, -5, 0), func() -> Control: return _nuevo_campo()) as CampoInterfaz
	h._hay["campo_" + que].mide = func(u: float) -> void:
		c.add_theme_font_size_override("font_size", roundi(15.0 * u))
		c.size = h.donde(lugar.grow_individual(-5, 0, -5, 0)).size
	c.poner({"clave": que, "texto": escrito, "vacio": vacio, "bytes": LETRAS, "cambiar": cambiar})


static func _nuevo_campo() -> CampoInterfaz:
	var c := CampoInterfaz.new()
	c.custom_minimum_size = Vector2.ZERO
	for e in ["normal", "focus", "read_only"]:
		c.add_theme_stylebox_override(e, StyleBoxEmpty.new())
	c.add_theme_font_override("font", ArteMenus.letra(1.0, 0.35, 1))
	for e: Array in [["font_color", Color(0.05, 0.04, 0.03)], ["font_placeholder_color", Color(0.05, 0.04, 0.03, 0.62)], ["caret_color", Color(0.45, 0.09, 0.03)],
			["selection_color", Color(0.72, 0.52, 0.20, 0.55)], ["font_selected_color", Color(0.05, 0.04, 0.03)]]:
		c.add_theme_color_override(e[0], e[1])
	return c
