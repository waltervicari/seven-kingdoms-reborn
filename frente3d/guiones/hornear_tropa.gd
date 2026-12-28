# Prepara un modelo con esqueleto para que Tropa lo dibuje de a cientos: los movimientos, en una textura con una fila por cuadro, y
# las mallas con sus huesos en canales que una multimalla sabe leer. Se hace una sola vez, al importar (importar_tropa.gd), así la
# partida no espera; Tropa lo usa también con un .glb que se importó de la manera común.
#
# Las columnas de la textura van por el nombre del hueso, en orden alfabético: así un modelo usa los movimientos de otro archivo.
# 7k-moderno. GPL-3.0-or-later.
@tool
class_name HornearTropa
extends RefCounted

const FPS := 30.0
const EN_EL_PISO := ["pie_d", "pie_i", "cadera", "cabeza"]      # con éstos hay mancha de contacto


## Todo lo que hace falta de una escena importada: {mallas: nombre -> ArrayMesh, sombras: nombre -> ArrayMesh, huesos: Image, clips, reposo}
static func modelo(escena: Node) -> Dictionary:
	var esq: Skeleton3D = escena.find_children("*", "Skeleton3D", true, false)[0]
	var r := {"mallas": {}, "sombras": {}, "reposo": {}}
	var columnas := _columnas(esq)
	var piel: Skin
	for m: MeshInstance3D in escena.find_children("*", "MeshInstance3D", true, false):
		piel = m.skin
		if m.mesh.surface_get_array_len(0) < 40:      # la de movimientos.glb, que no se ve
			continue
		var cual := _de_cada_union(esq, piel, columnas)
		r.mallas[String(m.name)] = convertir(m.mesh, cual)
		if m.mesh.get_surface_count() == 1:
			r.sombras[String(m.name)] = convertir(m.mesh, cual, true)
		elif String(m.name).ends_with("lejos"):       # con la piel, la ropa y el pelo aparte, la sombra es una sola silueta
			r.sombras[String(m.name)] = convertir(_de_una_pieza(m.mesh), cual)
	for n: AnimationPlayer in escena.find_children("*", "AnimationPlayer", true, false):
		r.merge(movimientos(esq, n, piel, columnas))
	for h: String in EN_EL_PISO + ["punta_d", "punta_i", "martillo"]:
		if columnas.has(h):
			r.reposo[h] = _global(esq, esq.find_bone(h), {}).origin
	r["columnas"] = columnas
	return r


static func _columnas(esq: Skeleton3D) -> Dictionary:
	var nombres := []
	for h in esq.get_bone_count():
		nombres.append(esq.get_bone_name(h))
	nombres.sort()
	var r := {}
	for i in nombres.size():
		r[nombres[i]] = i
	return r


# Qué columna le toca a cada unión de la piel
static func _de_cada_union(esq: Skeleton3D, piel: Skin, columnas: Dictionary) -> PackedInt32Array:
	var r := PackedInt32Array()
	for b in piel.get_bind_count():
		r.append(columnas[_hueso(esq, piel, b)])
	return r


static func _hueso(esq: Skeleton3D, piel: Skin, b: int) -> String:
	var h := piel.get_bind_bone(b)
	return esq.get_bone_name(h) if h >= 0 else String(piel.get_bind_name(b))


# Dónde queda un hueso, con los que cambian en "poses" y los demás en reposo. Sin tocar el esqueleto: al importar no está en la escena
static func _global(esq: Skeleton3D, h: int, poses: Dictionary) -> Transform3D:
	var t: Transform3D = poses.get(h, esq.get_bone_rest(h))
	var p := esq.get_bone_parent(h)
	while p >= 0:
		t = (poses.get(p, esq.get_bone_rest(p)) as Transform3D) * t
		p = esq.get_bone_parent(p)
	return t


## {huesos: la textura, clips: nombre -> [primera fila, segundos, se repite]}. Una fila por cuadro: de cada hueso, su matriz de la pose de
## modelado a la animada, en tres texeles.
static func movimientos(esq: Skeleton3D, anim: AnimationPlayer, piel: Skin, columnas: Dictionary) -> Dictionary:
	var clips := {}
	var filas := 0
	for a in anim.get_animation_list():
		var an := anim.get_animation(a)
		clips[String(a)] = [filas, an.length, an.loop_mode != Animation.LOOP_NONE]
		filas += int(ceil(an.length * FPS - 0.01)) + 2
	var ancho := columnas.size() * 3
	var datos := PackedFloat32Array()
	datos.resize(ancho * filas * 4)
	var huesos := esq.get_bone_count()
	var inversa: Array[Transform3D] = []
	inversa.resize(huesos)
	for b in piel.get_bind_count():
		inversa[esq.find_bone(_hueso(esq, piel, b))] = piel.get_bind_pose(b)
	for a: String in clips:
		var an := anim.get_animation(a)
		var c: Array = clips[a]
		var pistas := {}                       # hueso -> {tipo: pista}
		for k in an.get_track_count():
			var h := esq.find_bone(an.track_get_path(k).get_concatenated_subnames())
			if h >= 0:
				pistas.get_or_add(h, {})[an.track_get_type(k)] = k
		for f in int(ceil(c[1] * FPS - 0.01)) + 2:
			var t := f / FPS
			t = fposmod(t, c[1]) if c[2] else minf(t, c[1])
			var poses: Array[Transform3D] = []
			poses.resize(huesos)
			for h in huesos:                   # los padres van antes que los hijos
				var p := esq.get_bone_rest(h)
				if pistas.has(h):
					var s: Dictionary = pistas[h]
					var lugar := an.position_track_interpolate(s[Animation.TYPE_POSITION_3D], t) if s.has(Animation.TYPE_POSITION_3D) else p.origin
					var giro := an.rotation_track_interpolate(s[Animation.TYPE_ROTATION_3D], t) if s.has(Animation.TYPE_ROTATION_3D) else p.basis.get_rotation_quaternion()
					var talla := an.scale_track_interpolate(s[Animation.TYPE_SCALE_3D], t) if s.has(Animation.TYPE_SCALE_3D) else Vector3.ONE
					p = Transform3D(Basis(giro).scaled_local(talla), lugar)
				var padre := esq.get_bone_parent(h)
				poses[h] = p if padre < 0 else poses[padre] * p
				var m := poses[h] * inversa[h]
				var k: int = ((c[0] + f) * ancho + columnas[esq.get_bone_name(h)] * 3) * 4
				for e in 3:
					datos[k] = m.basis.x[e]; datos[k + 1] = m.basis.y[e]; datos[k + 2] = m.basis.z[e]; datos[k + 3] = m.origin[e]
					k += 4
	var img := Image.create_from_data(ancho, filas, false, Image.FORMAT_RGBAF, datos.to_byte_array())
	img.convert(Image.FORMAT_RGBAH)
	return {"huesos": img, "clips": clips}


static func _de_una_pieza(m: Mesh) -> ArrayMesh:
	var v := PackedVector3Array()
	var n := PackedVector3Array()
	var h := PackedInt32Array()
	var w := PackedFloat32Array()
	var i := PackedInt32Array()
	var c := PackedVector2Array()              # la clase: el sombrero que sólo llevan algunos no le hace sombra a los demás
	var otras := [PackedFloat32Array(), PackedFloat32Array()]      # dónde va cada punto en las otras dos caras; el pelo ya está en la suya
	for s in m.get_surface_count():
		var a := m.surface_get_arrays(s)
		for k: int in a[Mesh.ARRAY_INDEX]:
			i.append(k + v.size())
		v.append_array(a[Mesh.ARRAY_VERTEX])
		n.append_array(a[Mesh.ARRAY_NORMAL])
		h.append_array(a[Mesh.ARRAY_BONES])
		w.append_array(a[Mesh.ARRAY_WEIGHTS])
		c.append_array(a[Mesh.ARRAY_TEX_UV2])
		for o in 2:
			var de = a[Mesh.ARRAY_CUSTOM0 + o]
			if de != null:
				otras[o].append_array(de)
			else:
				var nada := PackedFloat32Array()
				nada.resize(a[Mesh.ARRAY_VERTEX].size() * 4)
				otras[o].append_array(nada)
	var j := []
	j.resize(Mesh.ARRAY_MAX)
	j[Mesh.ARRAY_VERTEX] = v
	j[Mesh.ARRAY_NORMAL] = n
	j[Mesh.ARRAY_BONES] = h
	j[Mesh.ARRAY_WEIGHTS] = w
	j[Mesh.ARRAY_TEX_UV2] = c
	j[Mesh.ARRAY_INDEX] = i
	j[Mesh.ARRAY_CUSTOM0] = otras[0]
	j[Mesh.ARRAY_CUSTOM1] = otras[1]
	var r := ArrayMesh.new()
	r.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, j, [], {}, (Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT) | (Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT))
	return r


## Los huesos y pesos de cada vértice pasan a canales propios, que una multimalla sí puede leer. Cada superficie conserva el nombre de su material.
## para_sombra: sin las piezas que el modelo marca (en la V de la segunda UV) como que no se notan en la sombra.
static func convertir(m: Mesh, columna: PackedInt32Array, para_sombra := false) -> ArrayMesh:
	var r := ArrayMesh.new()
	for s in m.get_surface_count():
		_sumar(r, m, s, columna, para_sombra)
		if m.surface_get_material(s):
			r.surface_set_name(s, m.surface_get_material(s).resource_name)
	return r


static func _sumar(r: ArrayMesh, m: Mesh, cual: int, columna: PackedInt32Array, para_sombra: bool) -> void:
	var a := m.surface_get_arrays(cual)
	if para_sombra:
		if a[Mesh.ARRAY_TEX_UV2] != null:
			var clase: PackedVector2Array = a[Mesh.ARRAY_TEX_UV2]
			var todos: PackedInt32Array = a[Mesh.ARRAY_INDEX]
			var quedan := PackedInt32Array()
			for i in range(0, todos.size(), 3):
				if clase[todos[i]].y < 0.5:
					quedan.append_array(todos.slice(i, i + 3))
			a[Mesh.ARRAY_INDEX] = quedan
		a[Mesh.ARRAY_TANGENT] = null
	var h: PackedInt32Array = a[Mesh.ARRAY_BONES]
	var w: PackedFloat32Array = a[Mesh.ARRAY_WEIGHTS]
	var n: int = a[Mesh.ARRAY_VERTEX].size()
	var por := h.size() / n
	var c0 := PackedByteArray()
	var c1 := PackedByteArray()
	c0.resize(n * 4)
	c1.resize(n * 4)
	for v in n:
		var orden := range(por)
		orden.sort_custom(func(x: int, y: int) -> bool: return w[v * por + x] > w[v * por + y])
		var suma := 0.0
		for k in 4:
			suma += w[v * por + orden[k]]
		var resto := 255
		for k in range(3, -1, -1):
			var p := int(round(w[v * por + orden[k]] / suma * 255.0)) if k > 0 else resto
			resto -= p
			c0[v * 4 + k] = columna[h[v * por + orden[k]]]
			c1[v * 4 + k] = p
	a[Mesh.ARRAY_BONES] = null
	a[Mesh.ARRAY_WEIGHTS] = null
	var forma := (Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT) | (Mesh.ARRAY_CUSTOM_RGBA8_UNORM << Mesh.ARRAY_FORMAT_CUSTOM1_SHIFT)
	# las personas traen dónde está cada punto en sus otras dos caras (arte/personas/glb.py, "otros"): Godot deja ahí las UV 3 a 6
	a[Mesh.ARRAY_CUSTOM2] = a[Mesh.ARRAY_CUSTOM0]
	a[Mesh.ARRAY_CUSTOM3] = a[Mesh.ARRAY_CUSTOM1]
	if a[Mesh.ARRAY_CUSTOM2] != null:
		forma |= (Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM2_SHIFT) | (Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM3_SHIFT)
	a[Mesh.ARRAY_CUSTOM0] = c0
	a[Mesh.ARRAY_CUSTOM1] = c1
	r.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, forma)
