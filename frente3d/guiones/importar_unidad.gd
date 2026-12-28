# Se corre solo al importar un .glb de arte/unidades. Lo mismo que importar_tropa.gd, para un modelo hecho con el taller de los edificios, donde el color
# de cada vértice (tono, oclusión y si va pintado) y la segunda UV (el mapa propio) quieren decir otra cosa que en la gente:
#   - el color pasa a CUSTOM2, porque en COLOR una multimalla le multiplica el del reino;
#   - la sombra lleva el modelo entero: la segunda UV no dice qué se puede sacar.
# En el .import: import_script/path="res://guiones/importar_unidad.gd" (lo pone arte/unidades/taller_unidad.py). 7k-moderno. GPL-3.0-or-later.
@tool
extends EditorScenePostImport

const Hornear := preload("res://guiones/hornear_tropa.gd")
const RGBA := Mesh.ARRAY_CUSTOM_RGBA8_UNORM


func _post_import(escena: Node) -> Object:
	var m := Hornear.modelo(escena)
	for n: String in m.mallas:
		m.sombras[n] = _pasar(m.mallas[n], true, 0.006 if m.mallas.has("juego") else 0.0)
		m.mallas[n] = _pasar(m.mallas[n], false)
	escena.set_meta("tropa", m)
	for n in escena.get_children():
		escena.remove_child(n)
		n.free()
	return escena


# adentro: cuánto se achica la que hace la sombra. La de los esculpidos es la de lejos, que asoma por afuera de la de cerca y la salpicaba de sombra
func _pasar(malla: ArrayMesh, para_sombra: bool, adentro := 0.0) -> ArrayMesh:
	assert(malla.get_surface_count() == 1)
	var a := malla.surface_get_arrays(0)
	if para_sombra:
		for que in [Mesh.ARRAY_TANGENT, Mesh.ARRAY_TEX_UV, Mesh.ARRAY_TEX_UV2]:
			a[que] = null
		if adentro > 0.0:
			var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
			var n: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
			for i in v.size():
				v[i] -= n[i] * adentro
			a[Mesh.ARRAY_VERTEX] = v
	else:
		var color: PackedColorArray = a[Mesh.ARRAY_COLOR]
		var c := PackedByteArray()
		c.resize(color.size() * 4)
		for i in color.size():
			c.encode_u32(i * 4, color[i].to_abgr32())
		a[Mesh.ARRAY_CUSTOM2] = c
	a[Mesh.ARRAY_COLOR] = null
	var r := ArrayMesh.new()
	r.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, (RGBA << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT) | (RGBA << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT)
			| (0 if para_sombra else RGBA << Mesh.ARRAY_FORMAT_CUSTOM2_SHIFT))
	return r
