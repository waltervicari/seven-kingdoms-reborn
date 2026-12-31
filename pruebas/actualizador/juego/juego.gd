# El juego de mentira de pruebas/actualizador/probar.py: se abre, busca una actualización con el actualizador de verdad, la acepta y reinicia. Lo que va pasando
# queda en el archivo de PRUEBA_DICE, también lo que dice el que se abre después. GPL-3.0-or-later. Parte de 7k-moderno.
extends Node


func _ready() -> void:
	var a := Actualizador.new()
	_anotar("ABRE %s %d" % [a.version, OS.get_process_id()])
	if FileAccess.get_file_as_string(OS.get_environment("PRUEBA_DICE")).count("\n") > 3:
		_anotar("QUEDO dando vueltas")
		get_tree().quit()
		return
	if not (FileAccess.file_exists(a.carpeta.path_join("puente.so")) or FileAccess.file_exists(a.carpeta.path_join("puente.dll"))):
		_anotar("QUEDO sin el puente")      # el de verdad tampoco sigue: casi ningún guion compila
		get_tree().quit()
		return
	if OS.get_environment("PRUEBA_CON"):
		FileAccess.open(OS.get_environment("PRUEBA_CON"), FileAccess.WRITE).store_string(JSON.stringify([OS.get_cmdline_args(), OS.get_cmdline_user_args()]))
	a.aviso = OS.get_environment("PRUEBA_AVISO")
	a.llave_publica = FileAccess.get_file_as_string(OS.get_environment("PRUEBA_LLAVE"))
	add_child(a)      # como en interfaz.gd
	if a.reabre:      # terminó o deshizo un cambio a medias
		return
	if FileAccess.file_exists(OS.get_environment("PRUEBA_JUEGA")):      # abierta, hasta que se borre ese archivo
		_anotar("JUEGA")
		while FileAccess.file_exists(OS.get_environment("PRUEBA_JUEGA")):
			await get_tree().process_frame
	if a.aviso:
		await a.buscar()
	if a.estado == Actualizador.HAY and a.salto():
		a.bajar()
		while a.estado in [Actualizador.BAJANDO, Actualizador.ARMANDO]:
			await get_tree().process_frame
		if a.estado == Actualizador.LISTA:
			var traba := OS.get_environment("PRUEBA_TRABA")
			if traba:      # uno de los nuevos desaparece antes de cambiarlos: tienen que volver todos
				DirAccess.remove_absolute(a.carpeta.path_join(Actualizador.APARTE).path_join("nuevo").path_join(traba))
			var resto := OS.get_environment("PRUEBA_RESTO")
			if resto:      # algo que quedó de otra vez y no se había dejado borrar
				DirAccess.make_dir_recursive_absolute(a.carpeta.path_join(Actualizador.APARTE).path_join(resto).get_base_dir())
				FileAccess.open(a.carpeta.path_join(Actualizador.APARTE).path_join(resto), FileAccess.WRITE)
			var agarra := OS.get_environment("PRUEBA_AGARRA")
			var agarrado := FileAccess.open(a.carpeta.path_join(agarra), FileAccess.READ) if agarra else null      # en Windows, así no se deja mover
			while FileAccess.file_exists(OS.get_environment("PRUEBA_ESPERA")):      # para abrir otra copia mientras tanto
				await get_tree().process_frame
			a.reiniciar()
			agarrado = null
			if a.estado == Actualizador.LISTA and not a.get("espera"):      # la 1.0 no lo tiene
				return
	_anotar("QUEDO %s %s" % [["NADA", "HAY", "BAJANDO", "ARMANDO", "LISTA", "FALLO"][a.estado], "quieto" if a.quieto else a.error])
	get_tree().quit()


func _anotar(que: String) -> void:
	var ruta := OS.get_environment("PRUEBA_DICE")
	var f := FileAccess.open(ruta, FileAccess.READ_WRITE)
	f.seek_end()
	f.store_line(que)
