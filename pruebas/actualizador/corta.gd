# Para pruebas/actualizador/en_windows.py, que en el juego de mentira pasa por acá cada cambio de nombre y cada borrado de actualizador.gd: el juego muere, sin aviso,
# justo antes del número CORTA_EN. Es lo que hace corta.c en Linux, que en Windows no sirve: ahí los archivos los mueve el sistema.
# Si FALLA nombra un archivo, ponerlo no anda. Con LENTA, tarda esos milisegundos en cada uno. GPL-3.0-or-later. Parte de 7k-moderno.
class_name Corta
extends RefCounted

static var van := 0


static func mover(de: String, a: String) -> Error:
	var falla := OS.get_environment("FALLA")
	if falla and "/nuevo/" in de and a.ends_with(falla):
		return ERR_BUSY
	_uno("mover %s a %s" % [de.get_file(), a.get_base_dir().get_file().path_join(a.get_file())])
	return DirAccess.rename_absolute(de, a)


static func sacar(cual: String) -> Error:
	if ".actualizacion" in cual:
		_uno("borrar %s" % cual.get_file())
	return DirAccess.remove_absolute(cual)


static func _uno(que: String) -> void:
	van += 1
	OS.delay_msec(int(OS.get_environment("LENTA")))
	if OS.get_environment("CORTA_EN") == str(van):
		var f := FileAccess.open(OS.get_environment("PRUEBA_CORTO"), FileAccess.WRITE)
		f.store_string(que)
		f.close()
		OS.kill(OS.get_process_id())
		while true:      # que no siga ni un paso
			OS.delay_msec(10)
