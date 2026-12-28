# Los créditos: las cinco páginas del original, cada renglón en su lugar y con los nombres como están (puente/sim/creditos.cpp), y al final quién modernizó el
# juego. Un clic, Intro o la flecha pasan de página; Esc vuelve. Las empresas, que en el 2D eran un logo pintado, van escritas en su lugar.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name MenuCreditos
extends RefCounted

const PAGINAS := [1, 2, 3, 4, 6, 0]      # las del original; 0, la nuestra
const EMPRESAS := {1: ["Enlight Software", Rect2(30, 60, 215, 100)], 2: ["Interactive Magic", Rect2(200, 70, 400, 80)]}
const MODERNIZADOR := "Walter Vicari"
const WEB := "https://Walter.Vicari.ar"
const ESTILOS := {"P": "puesto", "N": "nombre", "T": "seccion", "F": "seccion", "W": "nombre"}

var pagina := 0                # en PAGINAS
var abrir_web := _abrir_web    # la prueba la cambia por otra: ninguna abre un navegador
var se_pidio := ""             # la última dirección que se quiso abrir

var _menu: MenuInterfaz


func abrir(menu: MenuInterfaz) -> void:
	_menu = menu
	pagina = 0


func pasar(cuanto := 1) -> void:
	if pagina + cuanto >= PAGINAS.size():
		_menu.atras()
	elif pagina + cuanto >= 0:
		pagina += cuanto
		_menu.armar()


func armar(menu: MenuInterfaz) -> void:
	_menu = menu
	var h := menu.piedra
	h.pared("fondo", 195.0)
	h.pieza("velo", Rect2(), func() -> Control:
		var v := ColorRect.new()
		v.color = Color(0.02, 0.018, 0.015, 0.52)
		v.mouse_filter = Control.MOUSE_FILTER_IGNORE
		return v)
	h._hay["velo"].mide = func(_u: float) -> void:
		h._hay["velo"].pieza.position = Vector2.ZERO
		h._hay["velo"].pieza.size = h.size
	var cual: int = PAGINAS[pagina]
	if EMPRESAS.has(cual):
		h.letra("empresa%d" % cual, EMPRESAS[cual][1], EMPRESAS[cual][0], "firma", {"renglones": 2})
	if cual == 0:
		_nuestra(menu, h)
	else:
		var n := 0
		for r in menu._t("creditos:%d" % cual).split("\n", false):
			var c := r.split("\t")
			var lugar := Rect2(int(c[1]), int(c[2]), int(c[3]) - int(c[1]), int(c[4]) - int(c[2]))
			h.letra("p%d_%d" % [cual, n], lugar, c[5], ESTILOS[c[0]], {"grupo": c[0]})
			n += 1
	h.letra("cuantas", Rect2(690, 580, 100, 16), "%d / %d" % [pagina + 1, PAGINAS.size()], "version", {"lado": HORIZONTAL_ALIGNMENT_RIGHT}, HojaMenu.ABAJO_DERECHA)


func _nuestra(menu: MenuInterfaz, h: HojaMenu) -> void:
	h.imagen("logo", Rect2(168, 40, 466, 182), "logo")
	h.imagen("apellido", Rect2(MenuPortada.CHAPA.position + Vector2(0, 40), MenuPortada.CHAPA.size), "reborn")
	h.letra("p0_puesto", Rect2(100, 292, 600, 28), MenuPortada.TITULO, "puesto")
	h.letra("p0_nombre", Rect2(100, 320, 600, 40), MODERNIZADOR, "firma")
	MenuPortada.version(menu, h, Rect2(250, 412, 300, 50))
	h.boton("web", Rect2(270, 372, 260, 26), {"forma": "nada", "estilo": "enlace", "texto": WEB, "ayuda": WEB, "tocar": func() -> void: abrir_web.call(WEB)})


# Sólo cuando hay alguien jugando: una prueba, una captura o una partida en una pantalla virtual (SKCONFIG) abrirían el navegador en el escritorio de quien las corre
func _abrir_web(cual: String) -> void:
	se_pidio = cual
	if not _menu.i.p.automatica and not OS.has_environment("SKCONFIG") and DisplayServer.get_name() != "headless":
		OS.shell_open(cual)
