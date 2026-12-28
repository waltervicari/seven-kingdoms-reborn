# Se corre solo al importar soldado.glb: deja cada nivel de detalle visible en su distancia, para que el
# modelo se pueda instanciar tal cual. A la cámara de juego (unas 18 unidades) se ve el liviano.
# 7k-moderno. GPL-3.0-or-later.
@tool
extends EditorScenePostImport

const CAMBIO := 13.0


func _post_import(escena: Node) -> Object:
	for m: Node in escena.find_children("*", "MeshInstance3D", true, false):
		var malla := m as MeshInstance3D
		if malla.name == "cerca":
			malla.visibility_range_end = CAMBIO
			malla.visibility_range_end_margin = 1.0
		elif malla.name == "lejos":
			malla.visibility_range_begin = CAMBIO
			malla.visibility_range_begin_margin = 1.0
	return escena
