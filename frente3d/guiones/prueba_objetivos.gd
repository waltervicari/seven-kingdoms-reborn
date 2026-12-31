# El objetivo de cada escenario, en F8, en los nueve idiomas y en la columna más angosta: entra entero, con el año hasta el que hay tiempo. Los textos son los
# del 2D (OR_RANK.cpp), que ahí tienen toda la pantalla de ancho. La usa ./sk probar puente. GPL-3.0-or-later.
#
#   godot --path frente3d --headless --script res://guiones/prueba_objetivos.gd -- --config=CARPETA
extends SceneTree

const IDIOMAS := ["en", "es", "fr", "de", "pt_BR", "pl", "ru", "eo", "it"]


func _initialize() -> void:
	var config := OS.get_cmdline_user_args()[0].trim_prefix("--config=")
	var sim := Simulacion.new()
	sim.preparar({"config": config})
	var hoja := Control.new()
	hoja.theme = TemaInterfaz.tema()
	root.add_child(hoja)
	var tabla := TablaInterfaz.new(null)
	hoja.add_child(tabla)
	tabla.size.x = (ReportesInterfaz.ANGOSTO - 14.0) / 2.0 - 2.0 * TemaInterfaz.MARGEN
	var mal := {}
	var distintos := {}
	var anios := RegEx.create_from_string("[0-9]{4}")
	var con_limite := 0
	var escenarios := sim.escenarios().split("\n", false)
	for e in escenarios:
		var archivo := e.get_slice("\t", 0)
		if not sim.iniciar({"escenario": archivo, "config": config}):
			mal["%s: %s" % [archivo, sim.error()]] = true
			continue
		var hasta := ""                    # el año, o nada si no hay apuro
		for idioma: String in IDIOMAS:
			sim.idioma(idioma)
			var filas: Array[PackedStringArray] = []
			for l in sim.reporte(Simulacion.REPORTE_CLASIFICACION, 0, sim.estado().jugador).split("\n", false):
				if l.begins_with("#"):
					filas.clear()          # la del objetivo es la última
				else:
					var c := l.split("\t")
					if c[0] != "+":
						c.insert(1, "-")
					filas.append(c)
			tabla.poner(["<"], filas)
			distintos[filas[0][2]] = true
			var anio := anios.search(filas[0][2])
			if idioma == "en":
				hasta = anio.get_string() if anio else ""
				con_limite += int(hasta != "")
			elif hasta != (anio.get_string() if anio else ""):
				mal["%s, en %s: «%s», y es hasta %s" % [archivo, idioma, filas[0][2], hasta]] = true
			for corta in tabla.cortados():
				mal["%s, en %s: no entra «%s»" % [archivo, idioma, corta]] = true
		sim.terminar()
	if escenarios.size() != 38:
		mal["los escenarios son %d, y no 38" % escenarios.size()] = true
	for m: String in mal.keys().slice(0, 12):
		print("  NO: ", m)
	print("OBJETIVOS %s: %d escenarios, %d con fecha, %d textos distintos, %d mal" % ["bien" if mal.is_empty() else "mal", escenarios.size(), con_limite, distintos.size(), mal.size()])
	quit(0 if mal.is_empty() else 1)
