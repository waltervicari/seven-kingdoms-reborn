# La calidad gráfica, la pantalla completa y la sangre, que el 2D no tiene: una losa abajo de todo, con la partida a la vista atrás, así se ve cambiar lo que se elige.
# Se llega desde las opciones. Qué cambia cada calidad lo decide Nitidez3D. GPL-3.0-or-later. Parte de 7k-moderno.
class_name MenuCalidad


static func armar(menu: MenuInterfaz) -> void:
	var h := menu.piedra
	var i := menu.i
	h.con_intro = menu.atras
	h.losa("tablero", Rect2(57, 362, 686, 214), MenuOpciones.LOSA)
	h.letra("titulo_calidad", Rect2(200, 370, 400, 26), menu._t("calidad"), "encabezado")
	var puesta := i.p.nitidez.calidad
	for k in Nitidez3D.OPCIONES.size():
		var cual: String = Nitidez3D.OPCIONES[k]
		h.boton("calidad_" + cual, Rect2(68 + k * 133, 400, 132, 32), {"texto": nombre(menu, cual, puesta == cual), "prendido": puesta == cual, "tocar": i.p.elegir_calidad.bind(cual), "grupo": "calidades", "renglones": 2})
	h.letra("que_es_calidad", Rect2(68, 436, 664, 34), menu._t("que_es_" + puesta), "rotulo", {"renglones": 2})
	h.letra("titulo_pantalla", Rect2(68, 487, 214, 34), menu._t("pantalla_completa") + " (F11)", "rotulo", {"renglones": 2, "lado": HORIZONTAL_ALIGNMENT_LEFT})
	h.letra("titulo_sangre", Rect2(68, 529, 214, 34), menu._t("sangre"), "rotulo", {"renglones": 2, "lado": HORIZONTAL_ALIGNMENT_LEFT})
	for k in 2:
		h.boton("pantalla_completa" + ["_si", "_no"][k], Rect2(290 + k * 79, 488, 78, 32), {"texto": menu._t(["si", "no"][k]), "prendido": i.p.pantalla.completa() == (k == 0), "tocar": func() -> void:
			if i.p.pantalla.completa() != (k == 0):
				i.p.pantalla.cambiar()
			else:
				menu.armar(), "grupo": "si_no"})
		h.boton("sangre" + ["_si", "_no"][k], Rect2(290 + k * 79, 530, 78, 32), {"texto": menu._t(["si", "no"][k]), "prendido": PreferenciasInterfaz.de("sangre") == (k == 0), "tocar": func() -> void:
			PreferenciasInterfaz.poner(i, {"sangre": k == 0})
			menu.armar(), "grupo": "si_no"})
	if not Instalado.de_la_tienda():
		h.letra("titulo_actualizaciones", Rect2(460, 487, 112, 34), Actualizador.dice(i.idioma, "buscar"), "rotulo", {"renglones": 2, "lado": HORIZONTAL_ALIGNMENT_LEFT})
		for k in 2:
			h.boton("actualizaciones" + ["_si", "_no"][k], Rect2(574 + k * 79, 488, 78, 32), {"texto": menu._t(["si", "no"][k]), "prendido": PreferenciasInterfaz.de("actualizaciones") == (k == 0), "tocar": func() -> void:
				PreferenciasInterfaz.poner(i, {"actualizaciones": k == 0})
				menu.armar()
				if k == 0 and i.actualizador:
					buscar_actualizaciones(menu), "grupo": "si_no"})
	h.boton("volver", Rect2(567, 525, 165, 44), {"forma": "placa", "texto": menu._t("cerrar_opciones"), "tocar": menu.atras})


static func buscar_actualizaciones(menu: MenuInterfaz) -> void:
	if menu.i.actualizador.quieto:
		menu.preguntar(Actualizador.dice(menu.i.idioma, "quieto"), func() -> void:
			OS.shell_open(Actualizador.PAGINA + "/releases/latest")
			menu.abrir("calidad"), menu.abrir.bind("calidad"))
	else:
		menu.i.actualizador.buscar()


## Cómo se llama; automática, si es la que está y ya midió, dice además cuál le tocó.
static func nombre(menu: MenuInterfaz, cual: String, puesta: bool) -> String:
	var dice := menu._t("calidad_" + cual)
	return "%s (%s)" % [dice, menu._t("calidad_" + Nivel3D.NOMBRES[Nivel3D.actual])] if cual == "automatica" and puesta and not menu.i.p.nitidez.falta_medir() else dice
