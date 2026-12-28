# Que la insignia y la barra de vida vayan por encima de la cabeza de cualquiera, y no lejos: la cuenta de interfaz/coronilla.gd contra todos los puntos de la
# malla, movidos hueso por hueso como los mueve la placa. Las diez etnias; al rey y al general, también peleando. No cuentan los brazos ni lo que llevan
# en las manos. La usa ./sk probar unidades. GPL-3.0-or-later. Parte de 7k-moderno.
#
#   godot --path frente3d --headless --script res://guiones/prueba_coronilla.gd
extends SceneTree

const INCLINA: Array[float] = [28.0, 50.0, 75.0]
const SOBRA := 0.16            # en casilleros: más que esto por encima del que está parado es una marca suelta
const FALTA := 0.045           # y esto por debajo todavía cae en el aire que se deja (AIRE, de marcas.gd)
const CLIPS := {"rey": ["quieto", "caminar", "guardia", "atacar_1", "atacar_2"], "general": ["quieto", "caminar", "guardia", "atacar_1", "atacar_2"], "soldado": ["quieto", "caminar"], "aldeano": ["quieto", "caminar"]}


func _initialize() -> void:
	var gente := Gente.new()
	root.add_child(gente)
	await process_frame
	var mal := PackedStringArray()
	var camara := Camera3D.new()
	root.add_child(camara)
	var tardo := 0
	for raza in range(1, Gente.ETNIAS.size()):
		for aspecto: String in CLIPS:
			var t := gente.tropa(raza, Gente.ASPECTOS.find(aspecto))
			var s := Entidades3D.Ser.new()
			s.tropa = t
			s.gesto = Gestos.new(0.5)
			s.gesto.vestir(t)
			var c := CoronillaInterfaz.new()
			var desde := Time.get_ticks_usec()
			var puntas := c.puntas(t)
			tardo = maxi(tardo, Time.get_ticks_usec() - desde)
			var alta := 0.0
			for q in puntas:
				alta = maxf(alta, q.y)
			var justo := 0.0
			var suelto := 0.0
			for clip: String in CLIPS[aspecto]:
				for paso in 4:
					s.gesto._clip = clip
					s.gesto._t = t.clips[clip][1] * paso / 4.0
					var malla := _movida(t, clip, s.gesto._t)
					for grados in INCLINA:
						for vuelta in 4:
							s.gesto.rumbo = TAU * vuelta / 4.0 + 0.4
							var arriba := Vector3(0.0, cos(deg_to_rad(grados)), -sin(deg_to_rad(grados)))
							camara.global_basis = Basis(Vector3.RIGHT, -deg_to_rad(grados))
							c.mirar(camara)
							arriba = camara.global_basis.y
							var d := arriba.rotated(Vector3.UP, -s.gesto.rumbo)
							var va := -INF
							for q in malla:
								va = maxf(va, d.dot(q))
							va *= s.gesto._talla
							var pone := c.parada(s).dot(arriba)
							if aspecto in ["rey", "general"]:
								pone = maxf(c.mirando(s, arriba).dot(arriba), c.ahora(s, arriba))
							justo = maxf(justo, va - pone)
							if clip == "quieto":
								suelto = maxf(suelto, pone - va)
			var linea := "%s %s: la cabeza llega a %.2f; a lo sumo asoma %.3f y sobra %.3f" % [Gente.ETNIAS[raza], aspecto, alta, justo, suelto]
			print("CORONILLA ", linea)
			if justo > FALTA or suelto > SOBRA:
				mal.append(linea)
	print("CORONILLA leer una malla tarda a lo sumo %.1f ms" % (tardo / 1000.0))
	print("CORONILLA ", "MAL " + "; ".join(mal) if mal else "BIEN")
	quit(1 if mal else 0)


# Los puntos de la malla en esa pose, menos los de los brazos
static func _movida(t: Tropa, clip: String, segundos: float) -> PackedVector3Array:
	var img: Image = t._movimientos.huesos
	var y := clampi(int(t.fila(clip, segundos) + 0.5), 0, img.get_height() - 1)
	var por := {}
	var brazos := {}
	for h: String in t._modelo.columnas:
		var k: int = t._modelo.columnas[h]
		var m := []
		for e in 3:
			m.append(img.get_pixel(k * 3 + e, y))
		por[k] = Transform3D(Vector3(m[0].r, m[1].r, m[2].r), Vector3(m[0].g, m[1].g, m[2].g), Vector3(m[0].b, m[1].b, m[2].b), Vector3(m[0].a, m[1].a, m[2].a))
		if ["mano", "brazo", "dedos", "yemas", "pulgar", "espada", "vaina", "ballesta", "escudo"].any(func(q: String) -> bool: return h.contains(q)):
			brazos[k] = true
	var r := PackedVector3Array()
	var malla: Mesh = (t._juego if t._juego else t._cerca).multimesh.mesh
	for s in malla.get_surface_count():
		var a := malla.surface_get_arrays(s)
		var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var h: PackedByteArray = a[Mesh.ARRAY_CUSTOM0]
		var w: PackedByteArray = a[Mesh.ARRAY_CUSTOM1]
		for k in v.size():
			if v[k].y < 0.68 or brazos.has(h[k * 4]):
				continue
			var q := Vector3.ZERO
			for e in 4:
				if w[k * 4 + e]:
					q += por[h[k * 4 + e]] * v[k] * (w[k * 4 + e] / 255.0)
			r.append(q)
	return r
