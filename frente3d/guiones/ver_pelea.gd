# Mira de cerca una o varias peleas de una partida, cuadro por cuadro, y las deja en tiras: --prueba=ver_pelea, la llama comprobar3d.gd. Lo usa pruebas/unidades/pelea_monstruo.sh.
# --donde=perfil:88:119,...   qué mirar: nombre y casillero          --salida=CARPETA    ahí deja NOMBRE.jpg, los cuadros uno al lado del otro, y cuadros.json
# --pasos=24 --desde=0        cuántos pasos de la simulación, y cuántos se saltean antes     --cada=2   cuadros por paso
# --ancho=3.6 --grados=30     casilleros de ancho y cuánto se inclina la cámara; con 8 y 50 se ve del tamaño que tiene al jugar
# La ventana es de lo que mida un cuadro (--tamano de ./sk godot). 7k-moderno. GPL-3.0-or-later.
extends RefCounted

const POR_FILA := 8

var p: Partida3D
var falla: Callable


func _init(partida: Partida3D, avisa: Callable) -> void:
	p = partida
	falla = avisa


func correr() -> Dictionary:
	var arbol := p.get_tree()
	var a := p.argumentos
	var pasos := int(a.get("pasos", "24"))
	var cada := int(a.get("cada", "2"))
	var lugares: Array[Array] = []
	for q: String in a.get("donde", "").split(",", false):
		var de := q.split(":")
		lugares.append([de[0], float(de[1]) + 0.5 - Mapa3D.MITAD, float(de[2]) + 0.1 - Mapa3D.MITAD])      # un poco más al norte: que entren las cabezas
	var salida: String = a.get("salida", "/tmp")
	DirAccess.make_dir_recursive_absolute(salida)
	for i in 30:                         # que la placa conozca todo y las texturas estén
		await arbol.process_frame
	p.fijo = 12.0
	p.velocidad = 12
	for i in int(a.get("desde", "0")):
		p._process(0.0)
	p.fijo = 12.0 * cada
	await RenderingServer.frame_post_draw
	var t := p.get_viewport().get_texture().get_image().get_size()
	var hojas: Array[Image] = []
	for q in lugares:
		hojas.append(Image.create_empty(t.x * POR_FILA, t.y * ceili(float(pasos * cada) / POR_FILA), false, Image.FORMAT_RGB8))
	p.entidades.todas = true             # los de las otras escenas también se tienen que mover, aunque la cámara esté en ésta
	var vidas := {}
	var cuadros := []
	for k in pasos * cada:
		p._process(0.0)
		var u := p.sim.unidades()
		var ahora := {}
		for i in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
			ahora[u[i + Simulacion.UNIDAD_ID]] = i
		for n in lugares.size():
			var q := lugares[n]
			p.camara.mirar(q[1], q[2], float(a.get("ancho", "3.6")), float(a.get("grados", "30")))
			p.camara.acomodar()
			p.entidades.dibujar(p.alfa, 0.0, 0.0, p.camara, p.camara.centro(), p.camara.radio() + 4.0)
			await RenderingServer.frame_post_draw
			var im := p.get_viewport().get_texture().get_image()
			im.convert(Image.FORMAT_RGB8)
			hojas[n].blit_rect(im, Rect2i(Vector2i.ZERO, t), Vector2i(k % POR_FILA, k / POR_FILA) * t)
			var hay := []
			for s: Entidades3D.Ser in p.entidades._seres.values() + p.entidades._cuerpos:
				if s.ahora.distance_to(Vector2(q[1], q[2])) > 2.4:
					continue
				var vivo := ahora.has(s.id)
				hay.append({"id": s.id, "tipo": s.tipo, "clase": s.clase, "accion": s.accion, "cuadro": s.cuadro, "cuadros": s.cuadros, "ataque": s.ataque,
						"espera": u[ahora[s.id] + Simulacion.UNIDAD_ESPERA] if vivo else 0, "dir": u[ahora[s.id] + Simulacion.UNIDAD_DIR] if vivo else 0,
						"clip": s.clip, "t": snappedf(s.t, 0.001), "vida": s.vida_vista, "baja": maxi(vidas.get(s.id, s.vida_vista) - s.vida_vista, 0),
						"cuerpo": not vivo})
			cuadros.append({"en": q[0], "k": k, "hay": hay})
		for s: Entidades3D.Ser in p.entidades._seres.values():
			vidas[s.id] = s.vida_vista
	for n in lugares.size():
		hojas[n].save_jpg(salida.path_join(lugares[n][0] + ".jpg"), 0.92)
	var f := FileAccess.open(salida.path_join("cuadros.json"), FileAccess.WRITE)
	f.store_string(JSON.stringify({"cada": cada, "por_fila": POR_FILA, "ancho": t.x, "alto": t.y, "cuadros": cuadros}))
	return {"escenas": lugares.size(), "cuadros": pasos * cada}
