# Escribe la licencia de Godot y las de lo que trae adentro, como las dice el mismo programa. Lo corre linux.py. GPL-3.0-or-later.
extends SceneTree


func _init() -> void:
	var t := "Godot Engine\n\n" + Engine.get_license_text() + "\n\n---- Componentes / Components ----\n"
	for c: Dictionary in Engine.get_copyright_info():
		t += "\n" + c.name + "\n"
		for parte: Dictionary in c.parts:
			t += "  (c) %s\n  %s\n" % ["\n  (c) ".join(parte.copyright), parte.license]
	var textos := Engine.get_license_info()
	for cual: String in textos:
		t += "\n---- %s ----\n\n%s\n" % [cual, textos[cual]]
	FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE).store_string(t)
	quit()
