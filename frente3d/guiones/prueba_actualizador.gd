# Lo que hace un juego instalado con una actualización, sin ventana: buscarla, bajarla, armarla y cambiar los archivos. Lo llama pruebas/actualizador/probar.py, que
# pone la carpeta, la página, la llave y qué tiene que pasar. Dice «QUEDO estado error». GPL-3.0-or-later. Parte de 7k-moderno.
extends SceneTree


func _init() -> void:
	_probar.call_deferred()


func _probar() -> void:
	var dice := {}
	for a in OS.get_cmdline_user_args():
		dice[a.get_slice("=", 0)] = a.substr(a.find("=") + 1)
	var a := Actualizador.new()
	a.carpeta = dice.carpeta
	a.aviso = dice.aviso
	a.version = dice.version
	a.sistema = "linux"
	a.llave_publica = FileAccess.get_file_as_string(dice.llave)
	root.add_child(a)
	await a.buscar()
	if a.estado == Actualizador.HAY and a.salto():
		a.bajar()
		while a.estado in [Actualizador.BAJANDO, Actualizador.ARMANDO]:
			await process_frame
		if a.estado == Actualizador.LISTA:
			if dice.has("traba"):      # uno de los nuevos desaparece antes de cambiarlos: tienen que volver todos
				DirAccess.remove_absolute(a.carpeta.path_join(Actualizador.APARTE).path_join("nuevo").path_join(dice.traba))
			var mal := a.cambiar()
			if mal:
				a._fallar(mal)
	print("QUEDO %s %s" % [["NADA", "HAY", "BAJANDO", "ARMANDO", "LISTA", "FALLO"][a.estado], a.error])
	quit()
