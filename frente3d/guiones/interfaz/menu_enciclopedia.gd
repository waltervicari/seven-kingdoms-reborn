# La Enciclopedia, como en el 2D (OGAMENCY.cpp): a la izquierda las clases y los temas, y al lado la foto entera con el texto encima y, en las naciones, la ficha de
# combate en un rincón. Los textos son los del juego (Simulacion.enciclopedia). GPL-3.0-or-later. Parte de 7k-moderno.
class_name MenuEnciclopedia
extends RefCounted

const CLASES := 8              # las siete del 2D, y las guaridas aparte: ahí son la última página de los fryhtans
const BOTON := Vector2(148, 26)
const ABAJO := [6, 7]          # las clases que llevan el texto abajo: los dioses y los fryhtans, como en el 2D

var clase := 1
var temas: Array[int] = []     # en cuál quedó cada clase

var _menu: MenuInterfaz


func _init() -> void:
	temas.resize(CLASES)
	temas.fill(1)


func tema() -> int:
	return temas[clase - 1]


func ver(nueva_clase: int, cual: int) -> void:
	clase = nueva_clase
	temas[clase - 1] = cual
	_menu.armar()


func armar(menu: MenuInterfaz) -> void:
	_menu = menu
	var h := menu.piedra
	var sim := menu.i.sim
	h.pared("hoja")
	h.marco_solo()
	h.losa("de_clases", Rect2(9, 10, 160, 222), MenuOpciones.LOSA)
	h.losa("de_temas", Rect2(9, 238, 160, 306), MenuOpciones.LOSA)
	var lista := PackedStringArray()
	for c in range(1, CLASES + 1):
		var hay := sim.enciclopedia(c).split("\n", false)
		if c == clase:
			lista = hay.slice(1)
		h.boton("clase%d" % c, Rect2(Vector2(15, 14.5 + (c - 1) * 26.6), BOTON), {"texto": hay[0], "tocar": ver.bind(c, temas[c - 1]), "prendido": c == clase, "grupo": "clases"})
	var paso := minf(29.6, 297.0 / lista.size())
	for k in lista.size():
		h.boton("tema%d" % (k + 1), Rect2(15, 242.5 + k * paso, BOTON.x, minf(BOTON.y, paso - 0.6)), {"texto": lista[k], "tocar": ver.bind(clase, k + 1), "prendido": k + 1 == tema(), "grupo": "temas"})
	h.boton("volver", Rect2(9, 548, 160, 42), {"forma": "placa", "texto": menu._t("cerrar_opciones"), "tocar": menu.atras})

	# la foto llena su marco, como en el 2D, y el texto va encima: arriba, en el cielo, o abajo si vuela o es un fryhtan. Un velo lo deja leer
	var dice := sim.enciclopedia(clase, tema()).split("\n", false)
	var ficha := PackedStringArray()
	var parrafos := PackedStringArray()
	for l in dice:
		if l[0] == ":":
			parrafos.append(l.substr(1))
		elif l[0] in ["*", "-"]:
			ficha.append(l)
	h.losa("de_foto", Rect2(178, 11, 613, 578), {"radios": Vector2(2, 2), "canto": 3.4, "alto": 1.5, "hundida": 1.0, "sombra": 0.0, "tono": Color(0.20, 0.19, 0.18)})
	var donde := Rect2(182.4, 15, 604.2, 570)
	var f := h.pieza("foto", donde, func() -> Control: return FotoEnciclopedia.new()) as FotoEnciclopedia
	h._hay["foto"].mide = func(_u: float) -> void:
		f.scale = h.donde(donde).size / FotoEnciclopedia.LADO
		f.size = FotoEnciclopedia.LADO
	f.poner(sim, clase * 100 + tema(), dice)
	if parrafos:
		var abajo := clase in ABAJO
		var texto := "\n".join(parrafos)
		if abajo:
			LaminasMenu.velo(h, "velo", Rect2(donde.position.x, donde.end.y - 170, donde.size.x, 170), Color(0.04, 0.03, 0.03, 0.80), true)
			h.letra("tema", Rect2(donde.position.x + 14, donde.end.y - 128, donde.size.x - 28, 26), dice[0].substr(1), "ficha_titulo")
			h.letra("dice", Rect2(donde.position.x + 14, donde.end.y - 100, donde.size.x - 28, 94), texto, "lamina_oscura", {"renglones": 9}).vertical_alignment = VERTICAL_ALIGNMENT_TOP
		else:
			LaminasMenu.velo(h, "velo", Rect2(donde.position, Vector2(donde.size.x, 180)), Color(1.0, 0.98, 0.94, 0.74), false)
			h.letra("dice", Rect2(donde.position + Vector2(16, 10), Vector2(donde.size.x - 32, 122)), texto, "lamina_clara", {"renglones": 9, "lado": HORIZONTAL_ALIGNMENT_LEFT}).vertical_alignment = VERTICAL_ALIGNMENT_TOP
	if ficha:
		const ANCHO := 226.0
		var alto := 14.0
		var altos: Array[float] = []
		for l in ficha:
			altos.append(_alto_de(l, ANCHO))
			alto += altos[-1]
		var r := Rect2(donde.end.x - ANCHO - 10, donde.end.y - alto - 10, ANCHO, alto)
		h.pieza("de_ficha", r, func() -> Control:
			var c := Panel.new()
			c.mouse_filter = Control.MOUSE_FILTER_IGNORE
			c.add_theme_stylebox_override("panel", TemaInterfaz.caja(Color(0.05, 0.04, 0.035, 0.66), Color(0.75, 0.58, 0.25, 0.55), 1, 0, 4))
			return c)
		var y := r.position.y + 7.0
		for k in ficha.size():
			var es_parte := ficha[k][0] == "*"
			h.letra("ficha%d" % k, Rect2(r.position.x + (9.0 if es_parte else 20.0), y, ANCHO - (18.0 if es_parte else 29.0), altos[k]), ficha[k].substr(1), "ficha" if es_parte else "ficha_valor",
					{"lado": HORIZONTAL_ALIGNMENT_LEFT, "renglones": roundi(altos[k] / 17.5)}.merged({"grupo": "partes" if es_parte else "valores"} if altos[k] < 20.0 else {}))
			y += altos[k]


# Lo que ocupa un renglón de la ficha: los que explican una defensa van en dos o tres
static func _alto_de(l: String, ancho: float) -> float:
	var es_parte := l[0] == "*"
	var e: Dictionary = LetraMenu.ESTILOS["ficha" if es_parte else "ficha_valor"]
	var mide := ArteMenus.letra(e.angosta, e.negra, e.abierta).get_string_size(l.substr(1), HORIZONTAL_ALIGNMENT_LEFT, -1, int(e.tam * 10.0)).x / 10.0
	var son := clampf(ceilf(mide * 0.88 / (ancho - (18.0 if es_parte else 29.0))), 1.0, 4.0)      # apenas pasado, se achica
	return son * 17.0 + (2.0 if es_parte else 0.0)


## Con las flechas, de un tema a otro
func pasar(cuanto: int) -> void:
	ver(clase, clampi(tema() + cuanto, 1, _menu.i.sim.enciclopedia(clase).split("\n", false).size() - 1))
