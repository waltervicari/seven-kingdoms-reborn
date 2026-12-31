# Las guaridas de los monstruos: todas las edificio10_*.tscn que haya, sin lista, que una nueva entra sola. Cada una tiene su daño por grados y dos caídas
# distintas; acá se la rompe y se la derrumba de las dos maneras, y se mira que nada quede en el aire. La llama probar_edificios.gd.
# Lo del aire es una cuenta gruesa, con cubos de CUBO: ve lo que quedó separado de todo por más de uno o dos. La fina es arte/armado/apoyos.py.
# GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

const CUANTAS := 13                     # una escena cada una
const CUBO := 0.1                       # casilleros
const EN_EL_PISO := 0.12
const ALTO := 0.2                       # más abajo que esto no se nota: el mismo de apoyos.py
const GRADOS := [0.8, 0.66, 0.5, 0.33, 0.2, 0.0]
const PASO := 1.0 / 12.0
const DISTINTAS := 0.25                 # casilleros, de promedio, entre donde queda cada cuerpo en una caída y en la otra

var p: Partida3D
var falla: Callable


func _init(partida: Partida3D, avisa: Callable) -> void:
	p = partida
	falla = avisa


func correr() -> Dictionary:
	var r := {}
	for archivo in ResourceLoader.list_directory(Entidades3D.EDIFICIOS):
		if archivo.begins_with("edificio10_") and archivo.ends_with(".tscn"):
			r[archivo.get_basename()] = _una(Entidades3D.EDIFICIOS + "/" + archivo)
	if r.size() != CUANTAS:
		falla.call("hay %d guaridas, y son %d" % [r.size(), CUANTAS])
	return r


func _una(ruta: String) -> Dictionary:
	var mal := func(que: String) -> void: falla.call("%s: %s" % [ruta.get_file(), que])
	var n := (load(ruta) as PackedScene).instantiate() as Edificio3D
	var z := n.get_node_or_null("Piezas") as Piezas3D
	if z == null or not n is EdificioVivo:
		mal.call("no tiene sus piezas: ni se rompe ni se cae")
		n.free()
		return {}
	for termina: String in [".glb", ".json", ".exr", "_derrumbe.png", "_suelo.png"]:
		if not ResourceLoader.exists(z.datos + termina):
			mal.call("falta " + z.datos + termina)
			n.free()
			return {}
	var j: Dictionary = (load(z.datos + ".json") as JSON).data
	var tabla := (load(z.datos + ".exr") as Texture2D).get_image()
	if tabla.is_compressed():
		tabla.decompress()
	tabla.convert(Image.FORMAT_RGBAF)
	var puntos := _puntos(n, j, z.datos)
	var r := {"piezas": 0, "caen_con_el_dano": 0, "en_el_aire": []}
	# el daño: cuáles se sueltan, y que no sea todo de golpe
	var turnos := {}
	var dano := {}                         # fila -> con cuánta vida se cae
	for fila: int in puntos.filas:
		var d := tabla.get_pixel(fila, 3).r
		r.piezas += 1
		if d < 1.5:
			dano[fila] = d
			turnos[snappedf(d, 0.05)] = true
	r.caen_con_el_dano = dano.size()
	if dano.size() < 3 or turnos.size() < 3:
		mal.call("con el daño se le caen %d piezas, en %d momentos: tiene que romperse de a poco" % [dano.size(), turnos.size()])
	# rota, lo que se sostenía entera se tiene que seguir sosteniendo
	var entera := _celdas(puntos.filas, {})
	var de_antes := _en_el_aire(entera, {})
	for grado: float in GRADOS:
		var faltan := {}
		for fila: int in dano:
			if grado < dano[fila]:
				faltan[fila] = true
		var cuelgan := _en_el_aire(entera, faltan).filter(func(k: int) -> bool: return not k in de_antes)
		r.en_el_aire.append(cuelgan.size())
		if cuelgan:
			mal.call("con %d %% de vida le quedan %d piezas en el aire: %s" % [grado * 100, cuelgan.size(), _donde(puntos.filas, cuelgan, {})])
	# las caídas
	if j.variantes != 2 or j.golpes.size() < 2:
		mal.call("tiene %d caídas, y son dos" % j.variantes)
		n.free()
		return r
	var quedan := [_final(z.datos, puntos.cuerpos, j.golpes.size(), 0), _final(z.datos, puntos.cuerpos, j.golpes.size(), 1)]
	for v in 2:
		var cuelgan := _en_el_aire(_celdas(puntos.cuerpos, quedan[v]), {})
		r.en_el_aire.append(cuelgan.size())
		if cuelgan:
			mal.call("en la caída %d quedan %d cuerpos en el aire: %s" % [v, cuelgan.size(), _donde(puntos.cuerpos, cuelgan, quedan[v])])
	var suma := 0.0
	for k: int in quedan[0]:
		suma += quedan[0][k].origin.distance_to(quedan[1][k].origin)
	r["distintas"] = snappedf(suma / maxf(quedan[0].size(), 1.0), 0.01)
	if r.distintas < DISTINTAS:
		mal.call("las dos caídas son casi la misma: %.2f entre una y otra" % r.distintas)
	n.free()
	r["segundos"] = [_se_rompe_y_cae(mal, ruta, 0, j), _se_rompe_y_cae(mal, ruta, 1, j)]
	return r


# Con el reloj a mano: de entera a muy dañada, y al suelo. Devuelve cuánto tarda en irse
func _se_rompe_y_cae(mal: Callable, ruta: String, cual: int, j: Dictionary) -> float:
	var n := (load(ruta) as PackedScene).instantiate() as EdificioVivo
	n.numero = cual
	n.huella = Vector2i(4, 4)
	p.add_child(n)
	var z := n.piezas
	var cuenta := {"golpes": 0, "termino": false}
	n.golpe.connect(func(_l: Vector3, _f: float, _m: String) -> void: cuenta.golpes += 1)
	n.termino.connect(func() -> void: cuenta.termino = true)
	n.vida(1.0)
	if z._que != Piezas3D.EN_PIE:
		mal.call("entera, sus piezas ya se mueven")
	for grado: float in [0.6, 0.2]:
		n.vida(grado)
		var t := 0.0
		while z._visto > grado + 0.001 and t < 8.0:
			z._process(PASO)
			t += PASO
		if z._que != Piezas3D.DANADO or z._visto > grado + 0.001:
			mal.call("le queda %.2f de vida y se la ve en %.2f" % [grado, z._visto])
	for k in 12:
		z._process(PASO)
	if z._llamas.size() != j.focos.size():
		mal.call("muy dañada tiene %d fuegos, y le tocan %d" % [z._llamas.size(), j.focos.size()])
	# lejos descansa, y al volver aparece como quedó
	z.cerca(false)
	if z.is_processing():
		mal.call("dañada y lejos, trabaja")
	n.vida(0.1)
	if z.is_processing():
		mal.call("le pegan estando lejos, y trabaja")
	z.cerca(true)
	if absf(z._visto - 0.1) > 0.001 or z._que != Piezas3D.DANADO:
		mal.call("al volver a verla le queda 0.10 de vida y se la ve en %.2f" % z._visto)
	if j.focos.size() > 0 and not z.is_processing():
		mal.call("arde a la vista, y no trabaja")
	n.terminar("destruido")
	if z._que != Piezas3D.CAYENDO or z._variante != cual:
		mal.call("tenía que caer de la manera %d, y va por la %d" % [cual, z._variante])
	var t := 0.0
	while not cuenta.termino and t < Entidades3D.CAEN_HASTA:
		z._process(PASO)
		t += PASO
	if not cuenta.termino:
		mal.call("la caída %d no termina en %.0f segundos" % [cual, t])
	if cuenta.golpes == 0:
		mal.call("la caída %d no pega en ningún lado: ni polvo ni ruido" % cual)
	n.free()
	return snappedf(t, 0.1)


# ---------- qué se apoya en qué

# {filas: {pieza: puntos}, cuerpos: {cuerpo: puntos}}, con todo en su lugar: unos cuantos por cara, y no más de uno cada medio cubo
func _puntos(n: Node3D, j: Dictionary, datos: String) -> Dictionary:
	var r := {"filas": {}, "cuerpos": {}}
	var hay := {}
	var otra := (load(datos + ".glb") as PackedScene).instantiate() as Node3D
	var mallas: Array = n.get_node("Modelo").find_children("*", "MeshInstance3D", true, false) + otra.find_children("*", "MeshInstance3D", true, false)
	if n.get_node("Modelo") is MeshInstance3D:
		mallas.append(n.get_node("Modelo"))
	if otra is MeshInstance3D:
		mallas.append(otra)
	for m: MeshInstance3D in mallas:
		if not String(m.name) in j.mallas and not String(m.name) in ["dentro", "partidas"]:
			continue
		for s in m.mesh.get_surface_count():
			var a := m.mesh.surface_get_arrays(s)
			var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
			if a[Mesh.ARRAY_CUSTOM0] == null:
				continue
			var c: PackedFloat32Array = a[Mesh.ARRAY_CUSTOM0]
			var de := c.size() / v.size()
			var i: PackedInt32Array = a[Mesh.ARRAY_INDEX]
			for k in range(0, i.size(), 3):
				var x := c[i[k] * de]
				var cuerpo := roundi(c[i[k] * de + 1])
				if x < -0.5 or cuerpo < 0 or fposmod(x, 1.0) > 0.1 and fposmod(x, 1.0) < 0.9:
					continue
				var fila := roundi(x)
				var p0 := v[i[k]]
				var u := v[i[k + 1]] - p0
				var w := v[i[k + 2]] - p0
				var partes := maxi(1, ceili(maxf(maxf(u.length(), w.length()), (u - w).length()) / (CUBO * 0.7)))
				for q in partes + 1:
					for t in partes + 1 - q:
						var punto := p0 + (u * q + w * t) / partes
						var clave := Vector4i(floori(punto.x / CUBO * 2.0), floori(punto.y / CUBO * 2.0), floori(punto.z / CUBO * 2.0), fila * 4096 + cuerpo)
						if hay.has(clave):
							continue
						hay[clave] = true
						for g: Array in [[r.filas, fila], [r.cuerpos, cuerpo]]:
							if not g[0].has(g[1]):
								g[0][g[1]] = PackedVector3Array()
							g[0][g[1]].append(punto)
	otra.free()
	return r


# Quiénes están en cada cubo, con cada uno llevado a donde queda
func _celdas(quienes: Dictionary, donde: Dictionary) -> Dictionary:
	var r := {"cubos": {}, "de": {}, "bajo": {}}
	for k: int in quienes:
		var suyos := {}
		var bajo := INF
		var va: Transform3D = donde.get(k, Transform3D.IDENTITY)
		for q: Vector3 in va * (quienes[k] as PackedVector3Array):
			suyos[Vector3i((q / CUBO).floor())] = true
			bajo = minf(bajo, q.y)
		r.de[k] = suyos.keys()
		r.bajo[k] = bajo
		for c: Vector3i in suyos:
			if not r.cubos.has(c):
				r.cubos[c] = PackedInt32Array()
			r.cubos[c].append(k)
	return r


# Los que no llegan al piso ni pasando de uno a otro que lo toca
func _en_el_aire(c: Dictionary, faltan: Dictionary) -> Array:
	var firmes := {}
	var cola := []
	for k: int in c.de:
		if c.bajo[k] < EN_EL_PISO and not faltan.has(k):
			firmes[k] = true
			cola.append(k)
	var vistos := {}
	while cola:
		for cubo: Vector3i in c.de[cola.pop_back()]:
			for x in range(-1, 2):
				for y in range(-1, 2):
					for z in range(-1, 2):
						var otro := cubo + Vector3i(x, y, z)
						if vistos.has(otro):
							continue
						vistos[otro] = true
						for k: int in c.cubos.get(otro, PackedInt32Array()):
							if not firmes.has(k) and not faltan.has(k):
								firmes[k] = true
								cola.append(k)
	return c.de.keys().filter(func(k: int) -> bool: return not firmes.has(k) and not faltan.has(k) and c.bajo[k] > ALTO)


func _donde(quienes: Dictionary, cuales: Array, van: Dictionary) -> String:
	var r := PackedStringArray()
	for k: int in cuales.slice(0, 4):
		r.append("%d en %s" % [k, (van.get(k, Transform3D.IDENTITY) * (quienes[k] as PackedVector3Array)[0]).snappedf(0.01)])
	return ", ".join(r)


# Dónde queda cada cuerpo al final de esa caída: la última clave de pz_cuerpo(), en sombreadores/piezas.gdshaderinc
func _final(datos: String, cuerpos: Dictionary, variantes: int, cual: int) -> Dictionary:
	var b := (load(datos + "_derrumbe.png") as Image).get_data()
	var de := func(i: int, k: int) -> int: return b.decode_u16(i * 8 + k * 2)
	var r := {}
	for k: int in cuerpos:
		var suyo := k * (1 + 3 * variantes)
		var centro := Vector3(de.call(suyo, 0), de.call(suyo, 1), de.call(suyo, 2)) / 4096.0 - Vector3.ONE * 8.0
		suyo += 1 + 3 * cual
		var claves := 0
		for i in 6:
			var bits: int = de.call(suyo + i / 4, i % 4)
			while bits:
				claves += bits & 1
				bits >>= 1
		if claves == 0:
			r[k] = Transform3D.IDENTITY
			continue
		var junto: int = de.call(suyo + 1, 2) | de.call(suyo + 1, 3) << 16
		var i: int = (junto & 1048575) + claves - 1
		var g: int = de.call(i, 0) | de.call(i, 1) << 16
		var c: int = de.call(i, 2) | de.call(i, 3) << 16
		var corre := Vector3((c & 2047) - 1024, (c >> 11 & 2047) - 1024, ((c >> 22) - 512) * 2) * float(junto >> 20) / (512.0 * 1023.0)
		var t := (Vector3(g & 1023, g >> 10 & 1023, g >> 20 & 1023) - Vector3.ONE * 512.0) * (0.70710678 / 511.0)
		var w := sqrt(maxf(1.0 - t.length_squared(), 0.0))
		var q: Quaternion = [Quaternion(w, t.x, t.y, t.z), Quaternion(t.x, w, t.y, t.z), Quaternion(t.x, t.y, w, t.z), Quaternion(t.x, t.y, t.z, w)][g >> 30]
		var gira := Basis(q.normalized())
		r[k] = Transform3D(gira, centro + corre - gira * centro)
	return r
