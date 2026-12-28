# Se corre solo al importar un .glb nuevo (project.godot, importer_defaults): le pone los materiales del juego por su nombre, así no hay que
# tocar su .import. Los que ya tenían el suyo no cambian. GPL-3.0-or-later. Parte de 7k-moderno.
@tool
extends EditorScenePostImport


func _post_import(escena: Node) -> Object:
	MaterialesPorNombre.poner(escena)
	return escena
