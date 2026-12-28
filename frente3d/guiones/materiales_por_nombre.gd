# Un .glb trae los nombres de sus materiales, no los materiales: a cada uno le pone el .tres que se llama igual. Lo usan el importador de los
# modelos nuevos (importar_modelo.gd) y la revisión de un .glb suelto (revisar_edificio.gd). GPL-3.0-or-later. Parte de 7k-moderno.
class_name MaterialesPorNombre

# gana la primera que lo tenga. Los de una etnia empiezan con su nombre (vikinga_pueblo, vikinga_pueblo_suyo, vikinga_viento) y están en su carpeta
const CARPETAS := ["res://arte/etnias/%s/", "res://arte/edificios/", "res://arte/normandos/"]


static func poner(escena: Node) -> void:
	for n: MeshInstance3D in escena.find_children("*", "MeshInstance3D", true, false):
		for s in n.mesh.get_surface_count():
			var era: Material = n.mesh.surface_get_material(s)
			if era == null or era.resource_name == "":
				push_error("sin material: ", n.name)
				continue
			for c: String in CARPETAS:
				var ruta := c.replace("%s", era.resource_name.get_slice("_", 0)) + era.resource_name + ".tres"
				if ResourceLoader.exists(ruta):
					n.mesh.surface_set_material(s, load(ruta))
					break
