# Cuánto tardan las marcas de la interfaz (marcas.gd), lo que va pegado al suelo (suelo.gd) y leer la foto (indice.gd), con cuadros de verdad; las de las unidades,
# con los guiones y con Rust, de a 30 cuadros cada uno. Microsegundos por cuadro: el promedio sin el décimo de cada punta, y el 95 %.
# Con --iguales, en vez de medir: en pausa y sin el mundo atrás, las dos dibujan lo mismo, píxel por píxel, mientras la cámara se acerca y se aleja, con y sin elegidas. Con el reloj fijo (--fixed-fps 60).
# La llama comprobar3d.gd con --prueba=marcas --cuentas=rust --lugares="nombre=x,z,ancho;...". GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

const TANDA := 30
const ESPERA := 4              # los primeros de cada tanda se tiran: se hacen todas de nuevo

var p: Partida3D
var falla: Callable


func _init(partida: Partida3D, avisa: Callable) -> void:
	p = partida
	falla = avisa


static func _medio(o: Array) -> Array:
	if o.is_empty():
		return []
	o.sort()
	var m := o.slice(o.size() / 10, maxi(o.size() * 9 / 10, 1))
	return [m.reduce(func(a: int, b: int) -> int: return a + b, 0) / m.size(), o[int(o.size() * 0.95)]]


func _iguales() -> Dictionary:
	var i := p.interfaz
	var r := {"fotos": 0, "pixeles_distintos": 0, "pintados": 0, "marcas_de_rust": 0}
	p.set_process(false)
	p.velocidad = 0
	p.camara.cull_mask = 0
	for n in i._raiz.get_children():      # la barra y las noticias tienen cosas que se mueven solas
		if n is CanvasItem and n != i.marcas:
			n.modulate.a = 0.0
	for l: String in p.argumentos.lugares.split(";"):
		var d := l.get_slice("=", 1).split_floats(",")
		p.camara.mirar(d[0] - Mapa3D.MITAD, d[1] - Mapa3D.MITAD, d[2] * 1.3)
		for k in 200:                        # que terminen de acomodarse
			p.dibujar(1.0 / 60.0, 0.0)
		for k in 12:                         # y que coronilla.gd lea a los que falten
			i.dibujar(1.0 / 60.0)
			await RenderingServer.frame_post_draw
		for elegidas in [0, 15]:
			var fotos := {"guion": [], "rust": []}
			for con: String in fotos:
				i.eleccion.elegir("", [])
				i.marcas.sin_rapidas = con == "guion"
				i.marcas._marcas.clear()
				i.marcas._vuelta = 0
				for k in 50:
					p.camara.mirar(d[0] - Mapa3D.MITAD, d[1] - Mapa3D.MITAD, d[2] * (1.0 + 0.3 * sin(minf(k, 40) * 0.2)))      # sin p.dibujar(): hasta en pausa respiran, y la de un general sigue a su cabeza
					if k == 3 and elegidas:
						var ids: Array[int] = []
						ids.assign(p.entidades.lugares.keys().filter(i.indice.esta))
						ids.sort()
						i.eleccion.elegir("u", ids.slice(0, elegidas))
					i.dibujar(1.0 / 60.0)
					await RenderingServer.frame_post_draw
					if k > 4 and k % 6 == 0:
						fotos[con].append(p.get_viewport().get_texture().get_image())
				if con == "rust":
					r.marcas_de_rust += i.marcas.rapidas._r.cuantas() if i.marcas.rapidas else 0
			for k in fotos.rust.size():
				var a: PackedByteArray = fotos.guion[k].get_data()
				var b: PackedByteArray = fotos.rust[k].get_data()
				var x := a.to_int32_array()
				var y := b.to_int32_array()
				r.fotos += 1
				r.pintados += x.size() - x.count(x[x.size() / 2])
				if a != b:
					for n in x.size():
						r.pixeles_distintos += int(x[n] != y[n])
					if p.argumentos.has("salida"):
						fotos.guion[k].save_png("%s/%d-guion.png" % [p.argumentos.salida, r.fotos])
						fotos.rust[k].save_png("%s/%d-rust.png" % [p.argumentos.salida, r.fotos])
	if r.pixeles_distintos or not r.marcas_de_rust:
		falla.call("las marcas no se dibujan igual, o no hubo ninguna de Rust")
	return r


func correr() -> Dictionary:
	if p.argumentos.has("iguales"):
		return await _iguales()
	var i := p.interfaz
	var r := {"en_el_mapa": p.entidades._seres.size(), "edificios": i.indice.edificios.size() / Simulacion.EDIFICIO_CAMPOS}
	p.set_process(false)
	p.velocidad = int(p.argumentos.get("velocidad", "12"))
	for l: String in p.argumentos.lugares.split(";"):
		var d := l.get_slice("=", 1).split_floats(",")
		for como: String in ["quieta", "se acerca", "elegidas"]:
			var v := {}
			i.eleccion.elegir("", [])
			for k in TANDA * int(p.argumentos.get("vueltas", "10")):
				var con := "rust" if k / TANDA % 2 else "guion"
				i.marcas.sin_rapidas = con == "guion"
				p.camara.mirar(d[0] - Mapa3D.MITAD, d[1] - Mapa3D.MITAD, d[2] * (1.0 + 0.3 * sin(k * TAU / TANDA)) if como == "se acerca" else d[2])
				if k == 0 and como == "elegidas":
					var ids: Array[int] = []
					ids.assign(p.entidades.lugares.keys().filter(i.indice.esta).slice(0, 40))
					i.eleccion.elegir("u", ids)
				var n := p.pasos
				var van := p.avanzar(1.0 / 60.0)
				var medido := {}
				if p.pasos != n:
					p.entidades.despedir(p.sim)
					p.mapa.actualizar(p.sim, 1.0 / 60.0)
					p.entidades.foto(p.sim)
					var t := Time.get_ticks_usec()
					i.indice.leer(p.sim)
					medido.leer = Time.get_ticks_usec() - t
					i.foto()
				p.mapa.vegetacion.seguir(p.camara.centro())
				p.dibujar(1.0 / 60.0, van)
				var t := Time.get_ticks_usec()
				i.suelo.empezar()
				i.marcas.en_el_suelo(i.suelo, 0.0)
				i.suelo.terminar()
				medido.suelo = Time.get_ticks_usec() - t
				i.dibujar(1.0 / 60.0)
				await p.get_tree().process_frame
				medido.merge(i.marcas.partes)
				medido.marcas = i.marcas.tardo
				medido.se_ven = i.marcas.de_unidades().values().filter(func(m: MarcasInterfaz.Marca) -> bool: return m.se_ve).size()
				if (i.marcas.rapidas != null) != (con == "rust"):
					falla.call("tocaba %s y no fue" % con)
				if k % TANDA >= ESPERA:
					for q: String in medido:
						v.get_or_add(q, {}).get_or_add(con, []).append(medido[q])
			var s := {}
			for q: String in v:
				for con: String in v[q]:
					s.get_or_add(q, {})[con] = _medio(v[q][con])
			r[l.get_slice("=", 0) + ", " + como] = s
	return r
