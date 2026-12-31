# Cómo se marca a cada uno cuando algo lo tapa (sombreadores/silueta.gdshaderinc). La gente armada, con el tinte de su reino y su contorno; las caravanas y los civiles, sólo
# con el contorno. Y qué tan grande es cada cuerpo, para saber qué parte le tapan. GPL-3.0-or-later. Parte de 7k-moderno.
class_name Siluetas3D
extends RefCounted

const DE_PAZ := ["aldeano", "constructor", "minero", "obrero", "cientifico"]      # Gente.ASPECTOS

static var _vistas := {}            # el número de cada Tropa que ya lo sabe


## Con cada foto: las tropas se crean cuando aparece el primero de su clase.
static func poner_al_dia(arbol: SceneTree) -> void:
	var una := arbol.get_first_node_in_group("tropa")      # con otra partida son otras, aunque sean las mismas en número
	if not una or _vistas.has(una.get_instance_id()) and arbol.get_node_count_in_group("tropa") == _vistas.size():
		return
	var hay := {}
	for t: Tropa in arbol.get_nodes_in_group("tropa"):
		hay[t.get_instance_id()] = true
		if _vistas.has(t.get_instance_id()):
			continue
		var de_paz := t.name == &"caravana" or String(t.name).get_slice("_", 1) in DE_PAZ
		for n in t._siluetas:
			var m: ShaderMaterial = n.material_override
			if de_paz:
				m.set_shader_parameter("relleno", 0.0)
			if t.get_parent() is Unidades:
				m.set_shader_parameter("medidas", Vector2((t.apoyo.x + t.apoyo.y) * 0.45, t.alto * 0.85))
	_vistas = hay
