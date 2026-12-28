# Lo que tapa un edificio o un árbol de alguien que se mueve se ve como una silueta (sombreadores/silueta.gdshaderinc), en los cuatro niveles de calidad. La
# llama probar_niveles.gd, con la partida de ejemplo en pausa: pone a alguien en cada caso y compara la imagen con las siluetas y sin ellas.
# GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

const REINO := 1                  # rojo
var p: Partida3D
var falla: Callable
var ir: Callable
var _foto := 0
var gente := Gente.new()
var unidades := Unidades.new()


func _init(partida: Partida3D, avisa: Callable, va: Callable) -> void:
	p = partida
	falla = avisa
	ir = va


func correr(fuerte: Vector2) -> Dictionary:
	p.add_child(gente)
	p.add_child(unidades)
	p.interfaz.visible = false
	var arbol := _un_arbol(fuerte)
	var r := {}
	for nivel in ([Nivel3D.MEDIA] if p.argumentos.has("solo") else [0, 1, 2, 3]):
		p.nitidez.elegir(Nivel3D.NOMBRES[nivel], false)
		var de_este := {}
		for c: Array in [["un fuerte", fuerte, 2.0, 2.6], ["un árbol", arbol, 0.7, 3.0]]:
			await ir.call(c[1], 14.0)
			var hacia := -p.camara.global_basis.z * Vector3(1, 0, 1)
			var pie: Vector2 = c[1]
			var atras := _en_el_suelo(pie + Vector2(hacia.x, hacia.z).normalized() * float(c[2]))
			var adelante := _en_el_suelo(pie) + p.camara.global_basis.z * float(c[3]) + Vector3.UP * 0.5
			for quien: String in ["un soldado", "una catapulta"]:
				var t := gente.tropa(6, 0) if quien == "un soldado" else unidades.tropa(_tipo("catapulta"))
				var detras := await _pintados(t, atras, "quieto")
				de_este["%s detrás de %s" % [quien, c[0]]] = detras
				_comprobar(detras > 60, nivel, "%s detrás de %s no se marca (%d píxeles)" % [quien, c[0], detras])
				var delante := await _pintados(t, adelante, "quieto")
				_comprobar(delante == 0, nivel, "%s delante de %s, a la vista, tiene %d píxeles de silueta" % [quien, c[0], delante])
				var muerto := await _pintados(t, atras, "morir", 0.3)
				_comprobar(muerto == 0, nivel, "%s que cae detrás de %s tiene %d píxeles de silueta" % [quien, c[0], muerto])
			var tapado := await _con_niebla(func() -> int: return await _pintados(gente.tropa(6, 0), atras, "quieto"))
			_comprobar(tapado == 0, nivel, "un soldado detrás de %s, en lo que no se exploró, tiene %d píxeles de silueta" % [c[0], tapado])
		r[Nivel3D.NOMBRES[nivel]] = de_este
	p.interfaz.visible = true
	gente.queue_free()
	unidades.queue_free()
	return r


func _comprobar(bien: bool, nivel: int, que: String) -> void:
	if not bien:
		falla.call("en la %s, %s" % [Nivel3D.NOMBRES[nivel], que])


func _tipo(nombre: String) -> int:
	return Unidades.NOMBRES.find_key(nombre)


func _en_el_suelo(c: Vector2) -> Vector3:
	var q := c - Vector2.ONE * Mapa3D.MITAD
	return Vector3(q.x, p.mapa.altura(q.x, q.y), q.y)


# Cuántos píxeles cambian al sacar las siluetas de ésa, con uno solo puesto ahí
func _pintados(t: Tropa, donde: Vector3, clip: String, segundos := 0.0) -> int:
	t.cuantos = 0
	t.poner(0, Transform3D(Basis(), donde), clip, segundos, Reino.COLORES[REINO], 0.2)
	t.subir()
	_foto += 1
	var con := await _imagen()
	if p.argumentos.has("carpeta"):
		con.save_jpg("%s/tapado-%s-%s-%s-%d.jpg" % [p.argumentos.carpeta, Nivel3D.NOMBRES[Nivel3D.actual], t.name, clip, _foto], 0.92)
	for n in t._siluetas:
		n.visible = false
	var sin := await _imagen()
	t.cuantos = 0
	t.subir()
	var r := 0
	var a := con.get_data()
	var b := sin.get_data()
	var paso := a.size() / (con.get_width() * con.get_height())
	for i in range(0, a.size(), paso):
		if absi(a[i] - b[i]) + absi(a[i + 1] - b[i + 1]) + absi(a[i + 2] - b[i + 2]) > 24:
			r += 1
	return r


func _imagen() -> Image:
	for i in 3:
		await p.get_tree().process_frame
	await RenderingServer.frame_post_draw
	return p.get_viewport().get_texture().get_image()


# Como si ahí no hubiera estado nadie nunca
func _con_niebla(que: Callable) -> int:
	var era: Array = p._nieblas.duplicate()
	var negra := ImageTexture.create_from_image(Image.create_empty(4, 4, false, Image.FORMAT_RG8))
	for i in era.size():
		p._nieblas[i] = negra
	var toda: bool = p._todo_a_la_vista
	p._todo_a_la_vista = false              # con todo a la vista la niebla ni se dibuja
	var r: int = await que.call()
	p._todo_a_la_vista = toda
	for i in era.size():
		p._nieblas[i] = era[i]
	return r


# El más cercano al fuerte que esté en lo conocido, y no pegado a él
func _un_arbol(cerca: Vector2) -> Vector2:
	var mejor := Vector2(-1, -1)
	for g: MultiMeshInstance3D in p.get_tree().get_nodes_in_group("arboles"):
		for i in g.multimesh.instance_count:
			var o := g.global_transform * g.multimesh.get_instance_transform(i).origin
			var c := Vector2(o.x, o.z) + Vector2.ONE * Mapa3D.MITAD
			if c.distance_to(cerca) > 5.0 and c.distance_to(cerca) < mejor.distance_to(cerca) and p.mapa.relieve.conocido(Rect2i(int(c.x) - 2, int(c.y) - 2, 5, 5)):
				mejor = c
	return mejor
