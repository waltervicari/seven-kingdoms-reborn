# El final de una partida, al retirarse, perder o ganar: las dos páginas del 2D (OGAMEND.cpp). En la primera, cómo terminó y las estadísticas del reinado; en la
# segunda, la clasificación y el puntaje con su cuenta. Un clic en la piedra pasa de una a la otra. Los botones de abajo son lo que el 2D pregunta después.
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name MenuFinal
extends RefCounted

const PAGINAS := 2

var pagina := 0


func pasar(cuanto := 1) -> void:
	pagina = posmod(pagina + cuanto, PAGINAS)
	_menu.armar()


var _menu: MenuInterfaz


func armar(menu: MenuInterfaz) -> void:
	_menu = menu
	var i := menu.i
	var h := menu.piedra
	h.pared("hoja")
	h.marco("clara_")
	var reinado := i.reportes._leer(Simulacion.REPORTE_FINAL, 0)
	var puestos := i.reportes._leer(Simulacion.REPORTE_FINAL, 1)
	if pagina == 0:
		h.letra("cartel", Rect2(110, 28, 580, 76), i.sim.nombre("y", 0), "encabezado", {"renglones": 3})
		h.losa("de_reinado", Rect2(104, 112, 592, 378), MenuOpciones.LOSA)
		_reinado(h, reinado[0][1])
	else:
		h.losa("de_clasificacion", Rect2(92, 28, 616, 226), MenuOpciones.LOSA)
		tabla(menu, h, "clasificacion", Rect2(104, 38, 592, 208), puestos[0])
		(h._hay.clasificacion.pieza as TablaMenu).centradas = true
		h.losa("de_puntaje", Rect2(150, 266, 500, 224), MenuOpciones.LOSA)
		tabla(menu, h, "puntaje", Rect2(166, 274, 468, 208), puestos[1])
	if menu.puesto:
		h.letra("en_el_salon", Rect2(110, 496, 580, 24), menu._t("en_el_salon").replace("%d", str(menu.puesto)), "parte")
	var se_queda: bool = i.sim.estado().resultado != Simulacion.SE_RETIRO and not i.p.en_red      # como en el 2D: en red no se puede seguir
	var van := [["nueva", "nueva", menu.abrir.bind("nueva")], ["salon", "salon", menu.abrir.bind("salon")], ["al_menu", "al_menu_principal", menu.abrir]]
	if se_queda:
		van.push_front(["seguir", "continuar", i.seguir])
	var x := 400.0 - van.size() * 73.0
	for k in van.size():
		h.boton(van[k][0], Rect2(x + k * 146.0, 526, 142, 38), {"texto": menu._t(van[k][1]), "tocar": van[k][2], "grupo": "botones", "renglones": 2})
	h.boton("otra_pagina", Rect2(642 if pagina == 0 else 598, 465, 46, 22), {"forma": "nada", "estilo": "rotulo", "texto": "%d / %d" % [pagina + 1, PAGINAS], "tocar": pasar})


# Cada renglón donde lo pone el 2D: de a pares, lo del enemigo y lo propio
func _reinado(h: HojaMenu, filas: Array[PackedStringArray]) -> void:
	for k in filas.size():
		var y := 122.0 + (k / 2) * 52.0 + (k % 2) * 22.0
		h.letra("que%d" % k, Rect2(140, y, 392, 24), filas[k][2], "renglon", {"lado": HORIZONTAL_ALIGNMENT_LEFT, "grupo": "reinado"})
		h.letra("cuanto%d" % k, Rect2(540, y, 146, 24), filas[k][3], "renglon", {"lado": HORIZONTAL_ALIGNMENT_LEFT, "grupo": "reinado"})


static func tabla(menu: MenuInterfaz, h: HojaMenu, nombre: String, lugar: Rect2, datos: Array, elegida := "") -> void:
	var t := h.pieza(nombre, lugar, func() -> Control: return TablaMenu.new(menu.i)) as TablaMenu
	h._hay[nombre].mide = func(u: float) -> void: t.medir_en(h.donde(lugar), u)
	t.poner(datos[0], datos[1], elegida)
