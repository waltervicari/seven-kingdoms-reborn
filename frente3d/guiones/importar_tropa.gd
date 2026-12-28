# Se corre solo al importar un .glb que se dibuja con Tropa: deja una escena vacía con todo ya preparado (hornear_tropa.gd), así al usarlo en
# la partida no hay que calcular nada. En el .import: import_script/path="res://guiones/importar_tropa.gd". 7k-moderno. GPL-3.0-or-later.
@tool
extends EditorScenePostImport

const Hornear := preload("res://guiones/hornear_tropa.gd")


func _post_import(escena: Node) -> Object:
	escena.set_meta("tropa", Hornear.modelo(escena))
	for n in escena.get_children():
		escena.remove_child(n)
		n.free()
	return escena
