# Los pueblos con modelo, contra las tablas del juego 2D: que en la escena haya, en cada lugar de su distribución, la casa, el cultivo, la planta o la
# bandera que dice TOWNSLOT, con la pieza que le toca al código de TOWNBULD, y nada más. La distribución y el dibujo de cada casa son los que eligió la
# simulación; todo lo demás sale de STD.SET, que ./sk extrae en --tablas=CARPETA. Lo que se mira son los nodos y las multimallas, no la foto.
# En un pueblo mezclado, además, que cada casa sea la malla de su gente: la etnia la dice TOWNBULD, y el nombre de la pieza no alcanza («alta_salon» hay en dos).
# Y que dos vecinas no se atraviesen: con --solo=cruces juega --pasos mirando cada tanto, y sólo cuenta eso.
# La llama comprobar3d.gd con --prueba=pueblos. GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

const CERCA := 0.01
const CUBITO := 0.06             # casilleros: en cubitos de este lado se cuenta cuánto se cruzan dos casas, con todo lo que sobresale
const SE_TOCAN := 10             # con menos, son dos aleros que se rozan
const SE_CRUZAN := 40            # y con tantos se nota jugando: ninguna
const DE_LADO := 0.04            # dos paredes derechas a un dedo una de la otra también comparten cubitos: si con este aire se separan, no se cruzaban

var p: Partida3D
var falla: Callable
var _lugares: Array[Dictionary] = []     # TOWNSLOT
var _trazas: Array[Dictionary] = []      # TOWNLAY
var _dibujos: Array[Dictionary] = []     # TOWNBULD
var _huellas := {}                       # id del pueblo -> la suya
var _vacios := {}                        # el que se vació a la vista -> sus plantas, mientras se cae
var _suelo := PackedByteArray()          # lo explorado hasta la foto anterior
var _ya_estaban := {}                    # y los pueblos que había, también los de yeso
var _puntos := {}                        # malla -> su superficie, en puntos


func _init(partida: Partida3D, avisa: Callable) -> void:
	p = partida
	falla = avisa


func correr() -> Dictionary:
	var de: String = p.argumentos.get("tablas", "")
	_lugares = _leer(de + "/TOWNSLOT.csv")
	_trazas = _leer(de + "/TOWNLAY.csv")
	_dibujos = _leer(de + "/TOWNBULD.csv")
	if _lugares.is_empty() or _trazas.is_empty() or _dibujos.is_empty():
		return {"error": "faltan las tablas en --tablas=" + de}
	if p.argumentos.get("solo", "") == "cruces":
		return _jugar_mirando(int(p.argumentos.get("pasos", "6000")))
	var r := {"trazas": {}, "casas": 0, "cultivos": 0, "plantas": 0, "plantas_sin_lugar": 0, "arboles_mirados": 0, "arboles_en_casas": 0, "arboles_corridos": 0, "banderas": 0, "siguen": 0, "nuevas": 0, "se_vaciaron": 0, "otra_mayoria": 0, "crecen": 0, "se_achican": 0, "mudadas": 0, "en_la_niebla": 0, "fundados": 0, "descubiertos": 0,
			"etnias": {}, "mezclados": {}, "prestadas": 0}
	var antes := {}                      # id del pueblo -> {clave: nodo}
	for k in int(p.argumentos.get("pasos", "4000")):
		if not p.sigue:
			break
		p._paso()
		p._mostrar_foto(1.0 / 12.0)
		_las_que_siguen(antes, r)
		p.entidades._mudar(1.0 / 12.0)
		p.entidades._derrumbar(1.0 / 12.0)
		if k % 100 == 0:
			_todos(r)
	_todos(r)
	_cruces(r)
	_aparece_y_se_vacia()
	r["por_piezas"] = _por_piezas()
	await _con_sus_cuadros(r)
	if p.argumentos.has("descubrir"):
		_descubrir(int(p.argumentos.descubrir), r)
	for que: String in String(p.argumentos.get("exige", "")).split(",", false):
		if not r[que]:
			falla.call("en esta partida tenía que pasar, y no pasó: " + que)
	if r.trazas.size() < 3:
		falla.call("se vieron %d distribuciones, y tienen que ser tres" % r.trazas.size())
	return r


func _leer(archivo: String) -> Array[Dictionary]:
	var r: Array[Dictionary] = []
	var f := FileAccess.open(archivo, FileAccess.READ)
	if f == null:
		return r
	var titulos := f.get_csv_line()
	while not f.eof_reached():
		var l := f.get_csv_line()
		if l.size() == titulos.size():
			var d := {}
			for k in l.size():
				d[titulos[k]] = l[k]
			r.append(d)
	return r


func _todos(r: Dictionary) -> void:
	var v := p.mapa.vegetacion
	while v._tocados:
		v._rehacer(1000, Vector3.ZERO)
	var arboles := {}                    # las plantas que hay en la escena, por casillero de 32 píxeles -> qué es y lo que necesita alrededor
	for nodos: Array in v._plantados.values():
		for n: MultiMeshInstance3D in nodos:
			var b: PackedFloat32Array = n.get_meta("filas")
			for i in range(0, b.size(), 16):
				var c := Vector2i(roundi((b[i + 3] + Mapa3D.MITAD) * 32.0), roundi((b[i + 11] + Mapa3D.MITAD) * 32.0))
				if not arboles.has(c):             # el primero es el modelo de cerca, que es el que se ve; después vienen los de lejos
					arboles[c] = [n.get_meta("clave").get_slice(":", 0), Vector3(b[i + 3], b[i + 7], b[i + 11]), Pueblo3D.al_pie(n.multimesh.mesh) * b[i + 5]]
	var t := p.sim.pueblos()
	for i in range(0, t.size(), Simulacion.PUEBLO_CAMPOS):
		var o: Dictionary = p.entidades._obras[t[i + Simulacion.PUEBLO_ID]]
		if o.nodo:
			_uno(t.slice(i, i + Simulacion.PUEBLO_CAMPOS), o.nodo, arboles, r)
			_arboles_en_casas(o.nodo, o.huella, arboles, r)


func _hay_cerca(arboles: Dictionary, c: Vector2i) -> bool:
	var hasta := ceili(Pueblo3D.PLANTA_SE_CORRE * 32.0)
	for x in range(-hasta, hasta + 1):
		for z in range(-hasta, hasta + 1):
			if arboles.has(c + Vector2i(x, z)):
				return true
	return false


# Ningún árbol, sea de los del pueblo o de un monte que llegue hasta ahí, tiene el pie en una casa
func _arboles_en_casas(n: Pueblo3D, h: Rect2i, arboles: Dictionary, r: Dictionary) -> void:
	for x in range(h.position.x * 32 - 16, h.end.x * 32 + 17):
		for z in range(h.position.y * 32 - 16, h.end.y * 32 + 17):
			var a: Variant = arboles.get(Vector2i(x, z))
			if a == null:
				continue
			r.arboles_mirados += 1
			for v: Dictionary in n._puestas.values():
				if v.tipo != Pueblo3D.CASA or not v.nodo.has_node("lejos"):
					continue
				var casa: MeshInstance3D = v.nodo.get_node("lejos")
				var ahi: Vector3 = casa.global_transform.affine_inverse() * a[1]
				for planta: Rect2 in Pueblo3D._capas_de(casa.mesh):
					if planta.has_area() and planta.grow(0.7 * a[2] / v.nodo.scale.x).has_point(Vector2(ahi.x, ahi.z)):      # 0,7: la esquina, que va redondeada
						falla.call("el pueblo de (%d, %d) tiene un %s adentro de %s: ocupa %.2f, y el pie está en (%.2f, %.2f) de %s" % [h.position.x, h.position.y, a[0], v.nodo.get_meta("pieza"), a[2] / v.nodo.scale.x, ahi.x, ahi.z, planta])
						r.arboles_en_casas += 1
						break


func _uno(t: PackedInt32Array, n: Pueblo3D, arboles: Dictionary, r: Dictionary) -> void:
	var traza := _trazas[t[Simulacion.PUEBLO_TRAZA] - 1]
	var nombre: String = p.sim.nombre("p", t[Simulacion.PUEBLO_RECNO])
	var mal := func(que: String) -> void: falla.call("%s, distribución %s: %s" % [nombre, traza.CODE, que])
	r.trazas[traza.CODE] = [t[Simulacion.PUEBLO_X1], t[Simulacion.PUEBLO_Y1]]      # dónde mirarla
	var hay: Array[Node3D] = []
	for h: Node in n.get_children():
		if h.has_meta("pieza") and not h.name.begins_with("adorno") and not h.name.begins_with("se_va"):
			hay.append(h)
	var l := p.sim.lugares()
	var fila := t[Simulacion.PUEBLO_PRIMER_LUGAR]
	var gentes := {}                     # las etnias con casas propias que hay en éste
	for k in int(traza.SLOTCOUNT):
		var lugar := _lugares[int(traza.FIRSTSLOT) - 1 + k]
		var px := Vector2(int(lugar.BASE_X), int(lugar.BASE_Y)) / 32.0
		if lugar.TYPE == "FLAG" and t[Simulacion.PUEBLO_REINO] == 0:
			continue
		var de_la_foto := l.slice(fila * Simulacion.LUGAR_CAMPOS, (fila + 1) * Simulacion.LUGAR_CAMPOS)      # sólo para saber qué dibujo eligió
		fila += 1
		if lugar.TYPE == "PLANT":
			var c := Vector2i(t[Simulacion.PUEBLO_X1] * 32 + int(lugar.BASE_X), t[Simulacion.PUEBLO_Y1] * 32 + int(lugar.BASE_Y))
			r.plantas += 1
			var cual := n.planta_de(c.x, c.y)
			if cual == "" or Vegetacion.COSAS.has(cual):
				if not arboles.has(c):         # se corrió porque caía en una casa, o no tenía por dónde salir
					var cae := n._puestas.values().any(func(v: Dictionary) -> bool: return v.tipo == Pueblo3D.CASA and v.lugar.distance_to(px - Vector2(2, 2)) < 1.6)
					if not cae:
						mal.call("falta la planta de (%s, %s)" % [lugar.BASE_X, lugar.BASE_Y])
					elif _hay_cerca(arboles, c):
						r.arboles_corridos += 1
					else:
						r.plantas_sin_lugar += 1
				continue
			var suya := hay.filter(func(h: Node3D) -> bool: return h.get_meta("pieza") == cual and Vector2(h.position.x, h.position.z).distance_to(px - Vector2(2, 2)) < CERCA)
			if suya.is_empty() or arboles.has(c):
				mal.call("en (%s, %s) va su «%s», y %s" % [lugar.BASE_X, lugar.BASE_Y, cual, "falta" if suya.is_empty() else "hay además un árbol"])
			for h in suya:
				hay.erase(h)
			_planta_en_casa(n, suya, r, mal)
			continue
		var quiere := px - Vector2(2, 2)
		if lugar.TYPE == "HOUSE":
			quiere.y -= Pueblo3D.FONDO
		elif lugar.TYPE == "FARM":
			quiere += Vector2(25, 21) / 64.0            # el dibujo se pone por su esquina (Town::draw_farm)
		var esta: Node3D = null
		for h in hay:
			if Vector2(h.position.x, h.position.z).distance_to(quiere) < CERCA:
				esta = h
		if esta == null:
			mal.call("falta %s en (%s, %s)" % [{"HOUSE": "la casa", "FARM": "el cultivo", "FLAG": "la bandera"}[lugar.TYPE], lugar.BASE_X, lugar.BASE_Y])
			continue
		hay.erase(esta)
		var pieza: String = esta.get_meta("pieza")
		match lugar.TYPE:
			"HOUSE":
				r.casas += 1
				var dibujo := _dibujos[de_la_foto[Simulacion.LUGAR_OBJETO] - 1]
				if dibujo.CODE != lugar.CODE:
					mal.call("en un lugar de casa %s el juego puso una %s" % [lugar.CODE, dibujo.CODE])
				var raza := int(dibujo.RACE_ID)
				var de: Pueblo3D = p.entidades._catalogos.get(raza, n)      # la que todavía no tiene casas usa las de la mayoría
				if not pieza in de.casas.get(int(dibujo.CODE), "").split(","):
					mal.call("a la casa %s de la etnia %d le tocó la pieza %s" % [dibujo.CODE, raza, pieza])
				if esta.has_node("cerca") and [esta.get_node("cerca").mesh, esta.get_node("lejos").mesh] != de._mallas_de(pieza):
					mal.call("la casa %s es de la etnia %d, y tiene la malla de otra (%s)" % [dibujo.CODE, raza, pieza])
				if p.entidades._catalogos.has(raza):
					r.etnias[raza] = r.etnias.get(raza, 0) + 1
					gentes[raza] = true
				else:
					r.prestadas += 1
				var giro: float = [0.0, -15.0, -60.0, -100.0][int(dibujo.CODE) % 10 - 1]
				if absf(wrapf(esta.rotation_degrees.y - giro, -180, 180)) > 0.1:
					mal.call("la casa %s mira para otro lado" % dibujo.CODE)
			"FARM":
				r.cultivos += 1
				if pieza != n.cultivo or not _es_de(esta, t[Simulacion.PUEBLO_RAZA]):
					mal.call("en un cultivo hay %s, y no es de la etnia de la mayoría" % pieza)
			"FLAG":
				r.banderas += 1
				if pieza != n.mastil or esta.find_children("bandera*", "MeshInstance3D", true, false).filter(func(b: Node) -> bool: return b.visible).is_empty():
					mal.call("la bandera no se ve")
				if not _es_de(esta, t[Simulacion.PUEBLO_RAZA]):
					mal.call("el mástil no es de la etnia de la mayoría")
				var palo: Vector3 = esta.position + esta.get_node("cerca").position
				for clave: String in n._puestas:
					var casa: Node3D = n._puestas[clave].nodo
					if clave.begins_with("1_") and casa.has_node("cerca"):
						var ahi: Vector3 = casa.get_node("cerca").global_transform.affine_inverse() * n.to_global(Vector3(palo.x, 0, palo.z))
						if Pueblo3D._techo(casa).has_point(Vector2(ahi.x, ahi.z)):
							mal.call("el mástil atraviesa " + casa.get_meta("pieza"))
		if absf(esta.position.y) > 0.001 and not n.se_mueve():
			mal.call("%s quedó a %.2f del suelo" % [pieza, esta.position.y])
		if esta.has_node("cerca") and (esta.get_node("cerca").mesh.get_faces().is_empty() or esta.get_node("lejos").mesh.get_faces().is_empty()):
			mal.call("la pieza %s está vacía" % pieza)
	for h in hay:
		mal.call("sobra %s (%s)" % [h.get_meta("pieza"), h.name])
	if gentes.size() > 1:
		r.mezclados[nombre] = gentes.keys()


# Una planta propia sale de la casa en la que cae; si no tiene por dónde, no se dibuja
func _planta_en_casa(n: Pueblo3D, suya: Array, r: Dictionary, mal: Callable) -> void:
	for h: Node3D in suya:
		if not h.visible:
			r.plantas_sin_lugar += 1
			continue
		var pie: Vector3 = h.get_node("cerca").global_position
		for v: Dictionary in n._puestas.values():
			if v.tipo == Pueblo3D.CASA and v.nodo.has_node("lejos"):
				var ahi: Vector3 = v.nodo.get_node("cerca").global_transform.affine_inverse() * pie
				for planta: Rect2 in Pueblo3D._capas_de(v.nodo.get_node("lejos").mesh):
					if planta.has_point(Vector2(ahi.x, ahi.z)):
						mal.call("hay un %s adentro de %s" % [h.get_meta("pieza"), v.nodo.get_meta("pieza")])
						return


# Si eso que no es una casa (el mástil, una huerta, una planta, un adorno) es de esa etnia: que la malla sea la suya, que los nombres se repiten
func _es_de(h: Node3D, raza: int) -> bool:
	var de: Pueblo3D = p.entidades._catalogos.get(raza)
	if de == null or not h.has_node("cerca"):
		return true
	var pieza: String = h.get_meta("pieza")
	return h.get_node("cerca").mesh == de._mallas_de(pieza)[0] and (not h.has_node("tela") or h.get_node("tela").scene_file_path == de.bandera.resource_path)


# Cuando cambia la gente, lo que sigue en su lugar es el mismo nodo, también si la mayoría pasa a ser de otra etnia: ahí las casas siguen todas, y la bandera, las
# huertas, las plantas y los adornos se mudan. Y cuando se va el último, se lo ve irse
func _las_que_siguen(antes: Dictionary, r: Dictionary) -> void:
	var hay := {}
	for id in p.entidades._obras:
		var o: Dictionary = p.entidades._obras[id]
		if not o.nodo is Pueblo3D:
			continue
		var suyas := {"mayoria": o.firma[1], "pueblo": o.nodo, "lugares": o.lugares}
		var estaba: bool = antes.has(id)
		if estaba and antes[id].pueblo != o.nodo:
			falla.call("el pueblo %d se hizo de nuevo entero" % id)
		if estaba and antes[id].mayoria != o.firma[1]:
			r.otra_mayoria += 1
			for clave: String in o.nodo._puestas:
				var v: Dictionary = o.nodo._puestas[clave]
				if v.tipo != Pueblo3D.CASA and not _es_de(v.nodo, o.firma[1]):
					falla.call("la mayoría del pueblo %d cambió, y %s sigue siendo de la otra etnia" % [id, clave])
			for clave: String in antes[id]:
				if antes[id].lugares == o.lugares and clave.begins_with("%d_" % Pueblo3D.CASA) and not o.nodo._puestas.has(clave):
					falla.call("la mayoría del pueblo %d cambió, y se llevó %s, que tenía que seguir" % [id, clave])
			if p.entidades.se_ve(o.huella) and not o.nodo.se_mueve():
				falla.call("la mayoría del pueblo %d cambió a la vista, y lo de la otra etnia se cambió de golpe" % id)
		for clave: String in o.nodo._puestas:
			suyas[clave] = o.nodo._puestas[clave].nodo
			if estaba:
				if antes[id].has(clave):
					r.siguen += 1
					if antes[id][clave] != suyas[clave]:
						falla.call("se hizo de nuevo %s, que ya estaba" % clave)
				else:
					r.nuevas += 1
					var v: Dictionary = o.nodo._puestas[clave]
					if v.tipo == Pueblo3D.CASA and v.nodo is Casa3D and v.nodo.se_mueve:
						r["crecen" if v.nodo.nueva else "mudadas"] += 1
		for v: Dictionary in o.nodo._se_van:
			if v.cae and v.hace == 0.0:
				r.se_achican += 1
		if antes.has(id) and antes[id] != suyas and not p.entidades.se_ve(o.huella):
			r.en_la_niebla += 1
			if suyas.keys().any(func(k: String) -> bool: return not antes[id].has(k) and suyas[k] is Casa3D and suyas[k].se_mueve):
				falla.call("un pueblo que está en la niebla se muda a la vista")
		hay[id] = suyas
		_huellas[id] = o.huella
	var v := p.mapa.vegetacion
	for id in antes:
		if not hay.has(id):
			r.se_vaciaron += 1
			var h: Rect2i = _huellas[id]
			if p.entidades.se_ve(h) and not p.entidades._se_van.any(func(q: Dictionary) -> bool: return q.nodo is Pueblo3D and q.huella == h):
				falla.call("el pueblo %d se quedó sin gente y desaparece de golpe" % id)
			if p.entidades.se_ve(h):
				_vacios[id] = _plantas_en(h)
				if _plantas_en(h).is_empty() and v._pueblos.get(id, {}).get("plantas", {}):
					falla.call("el pueblo %d se quedó sin gente, y sus plantas se borran de golpe" % id)
	# mientras se cae, sus plantas siguen y el suelo de abajo es el de un pueblo; cuando se va la ruina, se achican, y no en un cuadro
	for id in _vacios.keys():
		var h: Rect2i = _huellas[id]
		if p.mapa.quedan.has(h):
			if _plantas_en(h) != _vacios[id] or not h in v.vacios():
				falla.call("el pueblo %d todavía se está cayendo, y sus plantas o su suelo ya cambiaron" % id)
			continue
		var eran: Dictionary = _vacios[id]
		_vacios.erase(id)
		v.mudar(10.0)                      # lo que ya estaba cambiando por otra cosa
		var son := _plantas_en(h)
		if p.entidades.se_ve(h) and eran and not v._mudan.any(func(m: Dictionary) -> bool: return is_same(m.donde, v._plantados)):
			falla.call("el pueblo %d terminó de caerse, y sus plantas se borran de golpe" % id)
		if son.keys().any(func(c: Vector2i) -> bool: return eran.has(c)):
			falla.call("el pueblo %d ya no está, y sus plantas sí" % id)
	# el que aparece donde ya se conocía el lugar, lo acaban de fundar, y se construye. El que se descubre ya estaba
	for id in hay:
		if antes.has(id) or _ya_estaban.is_empty() or _ya_estaban.has(id):      # el que ya estaba, y ahora es de otra gente, no es nuevo
			continue
		var h: Rect2i = _huellas[id]
		var conocido := false
		for c in h.size.x * h.size.y:
			conocido = conocido or _suelo[(h.position.y + c / h.size.x) * Mapa3D.LADO + h.position.x + c % h.size.x] & 7 != 0
		if conocido and p.entidades.se_ve(h):
			r.fundados += 1
			if not p.entidades._obras[id].nodo.se_mueve():
				falla.call("al pueblo %d lo acaban de fundar a la vista, y aparece ya hecho" % id)
		elif not conocido:
			r.descubiertos += 1
			if p.entidades._obras[id].nodo.se_mueve():
				falla.call("al pueblo %d recién se lo descubre, y se construye como si fuera nuevo" % id)
	_suelo = p.sim.capa(Simulacion.CAPA_SUELO)
	_ya_estaban.clear()
	var t := p.sim.pueblos()
	for i in range(0, t.size(), Simulacion.PUEBLO_CAMPOS):
		_ya_estaban[t[i + Simulacion.PUEBLO_ID]] = true
	antes.clear()
	antes.merge(hay)


# La partida jugada, mirando cada cien pasos: en qué lugar queda cada casa y cuál es dependen de las que había antes
func _jugar_mirando(pasos: int) -> Dictionary:
	var r := {}
	for k in pasos + 1:
		if k % 100 == 0:
			p._mostrar_foto(1.0 / 12.0)
			for q: Dictionary in p.entidades._obras.values():
				if q.nodo is Pueblo3D:
					q.nodo.mover(20.0)
		if k % 3000 == 0 or k == pasos:
			_cruces(r)
		if k < pasos and p.sigue:
			p._paso()
	return r


# De cada par de casas vecinas, en cuántos cubitos están las superficies de las dos, quietas y donde quedaron
func _cruces(r: Dictionary) -> void:
	r.merge({"vecinas": 0, "se_tocan": 0, "se_cruzan": 0})
	for id in p.entidades._obras:
		var n: Node3D = p.entidades._obras[id].nodo
		if not n is Pueblo3D:
			continue
		var casas := []
		for v: Dictionary in n._puestas.values():
			if v.tipo == Pueblo3D.CASA and v.nodo.has_node("lejos"):
				casas.append([v, _cubitos(v)])
		for i in casas.size():
			for j in i:
				if casas[i][0].lugar.distance_to(casas[j][0].lugar) > 1.8:
					continue
				r.vecinas += 1
				var juntos := _comparten(casas[i][1], casas[j][1])
				var se_cruzan := juntos >= SE_CRUZAN and _comparten(_cubitos(casas[i][0], (casas[i][0].lugar - casas[j][0].lugar).normalized() * DE_LADO), casas[j][1]) >= SE_TOCAN
				r.se_tocan += int(juntos >= SE_TOCAN and not se_cruzan)
				if se_cruzan:
					r.se_cruzan += 1
					falla.call("en el pueblo de %s, en el paso %d, se atraviesan %s y %s (%d cubitos)" % [p.entidades._obras[id].huella.get_center(), p.pasos, casas[i][0].nodo.get_meta("pieza"), casas[j][0].nodo.get_meta("pieza"), juntos])


# Por qué cubitos pasa la superficie de una casa, corrida así de más
func _cubitos(v: Dictionary, corre := Vector2.ZERO) -> Dictionary:
	var lejos: MeshInstance3D = v.nodo.get_node("lejos")
	var donde := Transform3D(v.nodo.basis, Vector3(v.nodo.position.x + corre.x, 0, v.nodo.position.z + corre.y)) * lejos.transform
	var r := {}
	for q: Vector3 in _superficie(lejos.mesh):
		var g := donde * q
		if g.y > 0.06:
			r[Vector3i((g / CUBITO).floor())] = true
	return r


static func _comparten(a: Dictionary, b: Dictionary) -> int:
	return a.keys().reduce(func(suma: int, c: Vector3i) -> int: return suma + int(b.has(c)), 0)


func _superficie(m: Mesh) -> PackedVector3Array:
	if not _puntos.has(m):
		var r := PackedVector3Array()
		var f := m.get_faces()
		for k in range(0, f.size(), 3):
			var s := clampi(int(maxf(f[k].distance_to(f[k + 1]), maxf(f[k + 1].distance_to(f[k + 2]), f[k + 2].distance_to(f[k]))) / (CUBITO * 0.9)) + 1, 1, 30)
			for u in s + 1:
				for w in s + 1 - u:
					r.append(f[k] + (f[k + 1] - f[k]) * (float(u) / s) + (f[k + 2] - f[k]) * (float(w) / s))
		_puntos[m] = r
	return _puntos[m]


# Los árboles que están en la escena entre las casas de ese lugar: casillero de 32 píxeles -> true
func _plantas_en(h: Rect2i) -> Dictionary:
	var v := p.mapa.vegetacion
	v._camara = Vector3(h.get_center().x - Mapa3D.MITAD, 0, h.get_center().y - Mapa3D.MITAD)
	v._rehacer(1000, v._camara)
	var r := {}
	for nodos: Array in v._plantados.values():
		for n: MultiMeshInstance3D in nodos:
			var b: PackedFloat32Array = n.get_meta("filas")
			for i in range(0, b.size(), 16):
				var c := Vector2(b[i + 3], b[i + 11]) + Vector2.ONE * Mapa3D.MITAD
				if h.has_point(Vector2i(c)):
					r[Vector2i((c * 32.0).round())] = true
	return r


# Con el mapa sin explorar y la niebla apagada, un pueblo está a la vista en cuanto se lo descubre. Dónde están los demás, lo dice la misma partida ya
# explorada; y ahí va la gente que se recluta en el propio
func _descubrir(pasos: int, r: Dictionary) -> void:
	var otros: Array[Vector2i] = []
	var mio := PackedInt32Array()
	for explorado in [1, 0]:
		var como := p.sim.ajustes(0)
		como.merge({"explorado": explorado, "niebla": 0, "reinos": 7}, true)
		if not p.empezar({"modo": "nueva", "semilla": 5, "ajustes": como}, 0):
			falla.call("no empezó la partida para descubrir pueblos")
			return
		p.set_process(false)
		p._mostrar_foto(1.0 / 12.0)
		var t := p.sim.pueblos()
		if explorado:
			for i in range(0, t.size(), Simulacion.PUEBLO_CAMPOS):
				if t[i + Simulacion.PUEBLO_PROPIO]:
					mio = t.slice(i, i + Simulacion.PUEBLO_CAMPOS)
				elif p.entidades.escenas.has("pueblo%d" % t[i + Simulacion.PUEBLO_RAZA]):
					otros.append(Vector2i(t[i + Simulacion.PUEBLO_X1], t[i + Simulacion.PUEBLO_Y1]))
			var casa := Vector2i(mio[Simulacion.PUEBLO_X1], mio[Simulacion.PUEBLO_Y1])
			otros.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return a.distance_squared_to(casa) < b.distance_squared_to(casa))
	_ya_estaban.clear()
	var antes := {}
	var van := {}
	var lugar := Vector2i(-1, -1)
	for k in pasos:
		if k == pasos - 400 and van:         # y uno de los que fueron, bien lejos, funda otro ahí nomás: al fundarlo se descubre también lo de alrededor
			var u := p.sim.unidades()
			var quien := 0
			var aca := Vector2i()
			for i in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
				if van.has(u[i + Simulacion.UNIDAD_RECNO]):
					quien = u[i + Simulacion.UNIDAD_RECNO]
					aca = Vector2i(u[i + Simulacion.UNIDAD_X], u[i + Simulacion.UNIDAD_Y]) / 32
			var libres := p.sim.donde_construir(quien, 0)
			for c in libres.size():
				var q := Vector2i(c % Mapa3D.LADO, c / Mapa3D.LADO)
				if libres[c] and (lugar.x < 0 or q.distance_squared_to(aca) < lugar.distance_squared_to(aca)):
					lugar = q
			p.sim.asentar([quien], lugar.x, lugar.y)
		if k % 10 == 0 and van.size() < 4:
			p.sim.reclutar(mio[Simulacion.PUEBLO_RECNO], mio[Simulacion.PUEBLO_RAZA])
			var u := p.sim.unidades()
			for i in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
				var recno := u[i + Simulacion.UNIDAD_RECNO]
				if u[i + Simulacion.UNIDAD_PROPIA] and not van.has(recno):
					p.sim.mover([recno], otros[van.size() % otros.size()].x, otros[van.size() % otros.size()].y - 1)
					van[recno] = true
		p._paso()
		p._mostrar_foto(1.0 / 12.0)
		_las_que_siguen(antes, r)
		p.entidades._mudar(1.0 / 12.0)
		p.entidades._derrumbar(1.0 / 12.0)


# Filas de Simulacion.lugares() con casas nada más: cada una, su código y dónde va
static func _casas(cuales: Array) -> PackedInt32Array:
	var r := PackedInt32Array()
	for q: Array in cuales:
		r.append_array([0, 1, 0, 1, q[0], q[1], q[2]])
	return r


func _pueblo(por_piezas := true) -> Pueblo3D:
	var n: Pueblo3D = p.entidades.pueblo_de(1).instantiate()
	if not por_piezas:
		n.obra = ""
	n.reino = 0
	n.adornos = []
	p.entidades.add_child(n)
	return n


# Una nación que todavía no tiene sus casas por piezas: la que aparece sube del suelo, la que se va se hunde, y cuando el pueblo queda vacío avisa al final
func _aparece_y_se_vacia() -> void:
	var n := _pueblo(false)
	n.poner(_casas([[13, 92, 73]]), Vector2i.ZERO, false)
	var primera: Node3D = n._puestas["1_113_92_73"].nodo
	if primera.position.y != 0.0 or n.se_mueve():
		falla.call("la primera vez, el pueblo tiene que aparecer como está")
	n.poner(_casas([[13, 92, 73], [31, 30, 50]]), Vector2i.ZERO, true)
	var otra: Node3D = n._puestas["1_131_30_50"].nodo
	if primera != n._puestas["1_113_92_73"].nodo or otra.position.y > -1.0:
		falla.call("la casa nueva no sube del suelo")
	n.mover(0.5)
	n.poner_pausa(true)
	var y := otra.position.y
	n.mover(1.0)
	if y <= -1.7 or y >= 0.0 or otra.position.y != y:
		falla.call("la casa nueva no sube de a poco, o no para en pausa")
	n.poner_pausa(false)
	n.mover(1.0)
	if otra.position.y != 0.0:
		falla.call("la casa nueva no llega al suelo")
	n.poner(_casas([[13, 92, 73]]), Vector2i.ZERO, true)
	n.mover(0.5)
	if n._puestas.has("1_131_30_50") or otra.position.y >= 0.0:
		falla.call("la casa que ya no está no se hunde")
	var aviso := []
	n.se_fue.connect(func() -> void: aviso.append(true))
	n.despedir("vacio")
	n.mover(0.4)
	if aviso:
		falla.call("el pueblo avisa que se fue y todavía se ve")
	n.mover(1.0)
	if aviso.size() != 1:
		falla.call("el pueblo no avisa que se fue")
	n.queue_free()


# ---------- pieza por pieza: qué cuenta cada casa cuando el pueblo cambia (Pueblo3D.poner y Casa3D). Con el reloj a mano

const DE_A := 1.0 / 30.0
# Tres distribuciones inventadas, sin un lugar en común: así es siempre en el juego
const UNA := [[11, 30, 40]]
const DOS := [[11, 90, 50], [21, 40, 90]]
const TRES := [[11, 40, 60], [11, 95, 95], [21, 100, 40]]


# Cuánto tarda en quedar quieto, en segundos
func _hasta_quieto(n: Pueblo3D, tope := 20.0) -> float:
	var t := 0.0
	while n.se_mueve() and t < tope:
		n.mover(DE_A)
		t += DE_A
	return t


# Cuántas se construyen de cero, cuántas se mudan y cuántas se vienen abajo, recién puesto el pueblo
static func que_cuenta(n: Pueblo3D) -> Dictionary:
	var r := {"nuevas": 0, "mudadas": 0, "caen": 0}
	for v: Dictionary in n._puestas.values():
		if v.nodo is Casa3D and v.tipo == Pueblo3D.CASA and v.nodo.se_mueve:
			r["nuevas" if v.nodo.nueva else "mudadas"] += 1
	for v in n._se_van:
		r.caen += int(v.cae)
	return r


func _ordenada(n: Pueblo3D, que: String) -> void:
	for v: Dictionary in n._puestas.values():
		var de := []
		for m: MeshInstance3D in v.nodo.find_children("*", "MeshInstance3D", true, false):
			if m.material_override or m.custom_aabb.has_volume() or m.lod_bias != 1.0:
				de.append(m.name)
		if de or v.nodo.has_node("adentro") or v.nodo.find_children("*", "MultiMeshInstance3D", true, false):
			falla.call("%s, %s quedó vestida de obra: %s" % [que, v.nodo.get_meta("pieza"), de])
	if n._se_van or n.get_children().any(func(h: Node) -> bool: return h.name.begins_with("se_va") and not h.is_queued_for_deletion()):
		falla.call("%s, quedó algo de lo que se iba" % que)


func _por_piezas() -> Dictionary:
	var r := {}
	Edificio3D.ritmo = 1.0
	var n := _pueblo()
	var mal := func(que: String) -> void: falla.call("casas por piezas: " + que)
	for pieza: String in n.casas.values().map(func(c: String) -> PackedStringArray: return c.split(",")).reduce(func(a: Array, b: PackedStringArray) -> Array: return a + Array(b), []) + Array(n.adornos) + [n.cultivo, n.mastil]:
		if not n._obra().piezas.has(pieza):
			mal.call("%s no está en %s" % [pieza, n.obra])
	var tabla: Texture2D = n._obra().material.get_shader_parameter("pz_tabla")
	r.megas = snappedf(tabla.get_image().get_data_size() / 1048576.0, 0.01)
	if r.megas > 1.0:
		mal.call("la tabla ocupa %.2f MB, y puede 1" % r.megas)

	# la primera vez, como está; y en la niebla, también
	n.hora = 0.0
	n.poner(_casas(UNA), Vector2i.ZERO, false)
	if n.se_mueve():
		mal.call("la primera vez el pueblo tiene que aparecer como está")
	var pieza: String = n._puestas["1_111_30_40"].nodo.get_meta("pieza")

	# uno más: la que estaba se muda y sigue siendo la misma; la otra se construye
	n.hora = 10.0
	n.poner(_casas(DOS), Vector2i.ZERO, true)
	if que_cuenta(n) != {"nuevas": 1, "mudadas": 1, "caen": 0}:
		mal.call("de una casa a dos, una se muda y otra se construye: %s" % que_cuenta(n))
	var muda: Casa3D = n._puestas["1_111_90_50"].nodo
	var nueva: Casa3D = n._puestas["1_121_40_90"].nodo
	if muda.get_meta("pieza") != pieza or muda.nueva or not nueva.nueva:
		mal.call("la que se muda tenía que seguir siendo %s, y es %s" % [pieza, muda.get_meta("pieza")])
	var t := 0.0
	while muda.se_mueve and t < 9.0:
		n.mover(DE_A)
		t += DE_A
	r.mudarse = snappedf(t, 0.1)
	if t > 3.0 or not nueva.se_mueve:
		mal.call("la mudanza tardó %.1f s, y tiene que ser corta; la casa nueva, más larga" % t)
	n.poner_pausa(true)
	var iba := nueva._va
	n.mover(1.0)
	if nueva._va != iba:
		mal.call("en pausa se sigue construyendo")
	n.a_la_vista(false)
	if nueva._nubes.visible or not nueva.visible:
		mal.call("en la niebla la obra se tiene que seguir viendo, y el polvo no")
	n.a_la_vista(true)
	n.poner_pausa(false)
	r.construir = snappedf(t + _hasta_quieto(n), 0.1)
	if r.construir < 5.0 or r.construir > 11.0:
		mal.call("la casa nueva tardó %.1f s" % r.construir)
	_ordenada(n, "terminada la casa nueva")

	# va y viene: ni nuevas ni abandonadas
	for k in 4:
		n.hora += 20.0
		n.poner(_casas(DOS if k % 2 else [[11, 60, 60]]), Vector2i.ZERO, true)
		var c := que_cuenta(n)
		if k and (c.nuevas or c.caen):
			mal.call("el pueblo va y viene de una casa a dos, y en la vuelta %d cuenta %s" % [k, c])
		_hasta_quieto(n)
	_ordenada(n, "después de ir y venir")

	# medio año después, crece de verdad; y otro medio año después se achica: una queda abandonada, y se cae
	n.hora += 300.0
	n.poner(_casas(TRES), Vector2i.ZERO, true)
	if que_cuenta(n).nuevas != 1 or que_cuenta(n).mudadas != 2:
		mal.call("de dos casas a tres: %s" % que_cuenta(n))
	_hasta_quieto(n)
	n.hora += 300.0
	n.poner(_casas(DOS), Vector2i.ZERO, true)
	if que_cuenta(n) != {"nuevas": 0, "mudadas": 2, "caen": 1}:
		mal.call("de tres casas a dos: %s" % que_cuenta(n))
	r.abandonada = snappedf(_hasta_quieto(n), 0.1)
	_ordenada(n, "caída la casa abandonada")

	# otro cambio a mitad de camino: la que estaba a medio hacer se desarma desde donde iba
	n.hora += 300.0
	n.poner(_casas(TRES), Vector2i.ZERO, true)
	for k in 90:
		n.mover(DE_A)
	var media: Casa3D = n._puestas.values().map(func(v: Dictionary) -> Node3D: return v.nodo).filter(func(c: Casa3D) -> bool: return c.nueva)[0]
	iba = media._va
	n.poner(_casas(UNA), Vector2i.ZERO, true)
	if media._va != iba or media._que != Casa3D.SE_DESARMA:
		mal.call("la que estaba a medio hacer iba por %.2f y saltó a %.2f" % [iba, media._va])
	if _hasta_quieto(n) > 9.0:
		mal.call("un cambio a mitad de otro no termina")
	_ordenada(n, "después de un cambio a mitad de otro")

	# a toda velocidad, un cambio por cuadro: no se junta nada
	Edificio3D.ritmo = 8.0
	var mas := 0
	for k in 60:
		n.hora += 40.0
		n.poner(_casas([UNA, DOS, TRES][k % 3]), Vector2i.ZERO, true)
		n.mover(DE_A)
		mas = maxi(mas, n._se_van.size())
	if mas > Pueblo3D.SE_ESTAN_YENDO:
		mal.call("a toda velocidad se juntan %d que se van" % mas)
	_hasta_quieto(n)
	_ordenada(n, "a toda velocidad")
	Edificio3D.ritmo = 1.0

	# se queda sin gente
	var aviso := []
	n.se_fue.connect(func() -> void: aviso.append(true))
	n.despedir("vacio")
	n.mover(DE_A)
	if que_cuenta(n).caen != n._se_van.filter(func(v: Dictionary) -> bool: return v.tipo == Pueblo3D.CASA).size() or aviso:
		mal.call("al quedarse sin gente, todas las casas se caen")
	r.vaciarse = snappedf(_hasta_quieto(n), 0.1)
	if aviso.size() != 1 or r.vaciarse < 4.0 or r.vaciarse > Entidades3D.CAEN_HASTA:
		mal.call("el pueblo vacío tardó %.1f s en irse, y avisó %d veces" % [r.vaciarse, aviso.size()])
	n.queue_free()

	# recién fundado: todo se construye, con su bandera y su huerta. Y si construyen encima cuando se cae, se va enseguida
	n = _pueblo()
	n.reino = 2
	n.poner(_casas(UNA) + PackedInt32Array([0, Pueblo3D.CULTIVO, 0, 1, 0, 90, 90, 0, Pueblo3D.BANDERA, 0, 1, 0, 20, 100]), Vector2i.ZERO, true, true)
	if not n._puestas.values().all(func(v: Dictionary) -> bool: return v.nodo.se_mueve and v.nodo.nueva):
		mal.call("al fundar un pueblo, todo se construye")
	r.fundar = snappedf(_hasta_quieto(n), 0.1)
	_ordenada(n, "fundado")
	n.despedir("vacio")
	for k in 40:
		n.mover(DE_A)
	n.apurar()
	t = _hasta_quieto(n)
	if t > Entidades3D.APURO:
		mal.call("construyeron encima, y la ruina tardó %.1f s en irse" % t)
	n.queue_free()
	return r


# Lo mismo en la partida, dibujado: que el primer pueblo que cambia no arme nada en la placa, que es lo que para la imagen; que guardada a la mitad y vuelta a
# cargar todo aparezca terminado; y que en la niebla no se anime ni se levante polvo
func _con_sus_cuadros(r: Dictionary) -> void:
	var programas := func() -> int: return int([Performance.PIPELINE_COMPILATIONS_DRAW, Performance.PIPELINE_COMPILATIONS_SURFACE, Performance.PIPELINE_COMPILATIONS_MESH] \
			.reduce(func(s: float, m: int) -> float: return s + Performance.get_monitor(m), 0.0))
	var cuadros := func(cuantos: int) -> void:
		for k in cuantos:
			await p.get_tree().process_frame
	var e := p.entidades
	p.sigue = false                      # la simulación, quieta: lo que cambia es un pueblo de los suyos, a mano
	p.velocidad = 12
	p.set_process(true)
	var cuantas := func(k: int) -> int: return e._obras[k].nodo._puestas.values().filter(func(v: Dictionary) -> bool: return v.tipo == Pueblo3D.CASA).size()
	var suyos := e._obras.keys().filter(func(k: int) -> bool: return e._obras[k].nodo is Pueblo3D and e._obras[k].nodo.obra and e.se_ve(e._obras[k].huella))
	suyos.sort_custom(func(a: int, b: int) -> bool: return cuantas.call(a) < cuantas.call(b))
	var id: int = suyos[0]
	var o: Dictionary = e._obras[id]
	var n: Pueblo3D = o.nodo
	await cuadros.call(Entidades3D.ENSAYO + 6)
	for k in 3000:                       # los edificios que llegan de fondo arman los suyos: que no se cuenten como del pueblo
		if not e.leyendo():
			break
		await p.get_tree().process_frame
	if e._ensayo:
		falla.call("lo que se ensaya bajo tierra sigue ahí")
	var al_llegar: int = programas.call()
	for ancho: float in [5.0, 12.0]:         # lo que haya alrededor, de cerca y de lejos: lo que se cuenta después es sólo del pueblo
		p.camara.mirar(o.centro.x, o.centro.y, ancho)
		await cuadros.call(10)
	var carga := func() -> Vector2i: return Vector2i(int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)),
			int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)))
	var quieto: Vector2i = carga.call()
	var antes: int = programas.call()
	n.hora += 1000.0
	var lugares := TRES + [[31, 60, 100], [11, 20, 20], [21, 20, 60], [11, 60, 20], [11, 100, 118], [11, 118, 70], [21, 20, 110], [11, 75, 75], [11, 110, 15]]
	n.poner(_casas(lugares.slice(0, mini(cuantas.call(id) + 1, lugares.size()))), o.huella.position, true)
	var cuenta := que_cuenta(n)
	e._se_mudan[id] = n
	var peor := Vector2i.ZERO
	for k in 45:
		await p.get_tree().process_frame
		peor = peor.max(carga.call())
	if cuenta.nuevas == 0 or cuenta.mudadas == 0 or not n.se_mueve():
		falla.call("el pueblo de prueba tenía que crecer, y cuenta %s" % cuenta)
	r["programas_al_llegar"] = antes - al_llegar      # los de lo que se vio por primera vez alrededor, antes de tocar el pueblo
	r["programas"] = programas.call() - antes
	# de cerca es la otra malla
	p.camara.mirar(o.centro.x, o.centro.y, 5.0)
	await cuadros.call(20)
	# y todas las demás, de cerca y de lejos, que no en cualquier partida aparecen
	var todas: Array[Casa3D] = []
	for pieza: String in n._obra().piezas:
		todas.append(n._pieza(pieza))
		n.add_child(todas[-1])
		todas[-1].aparecer(true)
		todas[-1]._va = 0.5 * todas[-1]._dura
		todas[-1]._subir()
	for ancho: float in [5.0, 12.0]:
		p.camara.mirar(o.centro.x, o.centro.y, ancho)
		await cuadros.call(6)
	for c in todas:
		c.queue_free()
	r.programas = programas.call() - antes
	if r.programas:
		falla.call("en el primer pueblo que cambia, la placa armó %d programas: la imagen se para" % r.programas)
	await cuadros.call(330)
	if n.se_mueve() or e._se_mudan.has(id):
		falla.call("el pueblo de prueba no termina de crecer")
	_ordenada(n, "crecido en la partida")
	p.camara.mirar(o.centro.x, o.centro.y, 12.0)
	await cuadros.call(3)
	r["dibujos"] = {"antes": quieto.x, "mientras": peor.x, "despues": carga.call().x}
	r["triangulos"] = {"antes": quieto.y, "mientras": peor.y, "despues": carga.call().y}
	# y se vacía
	antes = programas.call()
	e._dejar_caer(n, o.huella, "vacio")
	o.nodo = null
	peor = Vector2i.ZERO
	for k in 100:
		await p.get_tree().process_frame
		peor = peor.max(carga.call())
	r.dibujos["al_vaciarse"] = peor.x
	r.triangulos["al_vaciarse"] = peor.y
	r["programas_al_caer"] = programas.call() - antes
	if r.programas_al_caer:
		falla.call("en el primer pueblo que se vacía, la placa armó %d programas: la imagen se para" % r.programas_al_caer)
	await cuadros.call(260)
	if e._se_van:
		falla.call("el pueblo vacío sigue ahí")
	# guardada mientras uno cambia, y vuelta a cargar: cada pueblo, terminado
	for otra: int in e._obras.keys().filter(func(k: int) -> bool: return e._obras[k].nodo is Pueblo3D):
		var suyo: Pueblo3D = e._obras[otra].nodo
		suyo.poner(_casas(DOS), e._obras[otra].huella.position, true)
		e._se_mudan[otra] = suyo
	await cuadros.call(10)
	var ruta := OS.get_user_data_dir().path_join("pueblos-%d.SAV" % OS.get_process_id())
	if not p.guardar(ruta, true) or not p.empezar({"partida": ruta}, 0):
		falla.call("no se pudo guardar y cargar")
	DirAccess.remove_absolute(ruta)
	e = p.entidades
	var pueblos := e._obras.values().filter(func(q: Dictionary) -> bool: return q.nodo is Pueblo3D)
	if pueblos.is_empty() or e._se_mudan or pueblos.any(func(q: Dictionary) -> bool: return q.nodo.se_mueve()):
		falla.call("al cargar la partida, algún pueblo se está armando")
	for q: Dictionary in pueblos:
		_ordenada(q.nodo, "recién cargada")
	p.set_process(false)
