# Los edificios con modelo: que cada escena de escenas/edificios cumpla el contrato (guiones/edificio3d.gd, docs/propuestas/edificios/guia.md) y que en una
# partida muestren lo que dice la foto. Los tipos que todavía no tienen escena se prueban con el edificio de ejemplo, hecho con cajas.
# La llama comprobar3d.gd con --prueba=edificios; con --pasos=N, cuántos se juegan, y con --guaridas=1, sólo las escenas. GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

const EJEMPLO := "res://escenas/ejemplo_edificio/edificio.tscn"
const POR_PARTES := "res://escenas/ejemplo_edificio/por_partes.tscn"      # el que se arma y se cae solo: obra(), vida(), terminar() y pausa()
const LOS_DE_PARTES := [1, 3, 7, 9]     # qué tipos lo llevan mientras no tienen escena; los otros, el simple
# La posada y la torre ya la tienen: en la partida la llevan todos los reinos menos los normandos, que usan el que se arma y se cae por partes. Así se
# prueban las dos cosas: en la semilla 42 esos reinos hacen siete y venden dos posadas
const Y_ADEMAS := [3, 7]
const DE_ETNIA := 1
const DE_VARIOS := [2, 4, 5, 6, 7, 8]    # los que hace cualquier reino: en ellos se prueba qué escena lleva cada etnia
const HUELLAS := {1: Vector2i(4, 4), 7: Vector2i(2, 3), 10: Vector2i(4, 4)}
const ANDAMIO := 3000                   # triángulos del de la obra que se hace sola (obra_sola.gd): se paga en las dos distancias
const SOMBREADORES := ["edificio", "viento", "caravana_quieta"]      # cada edificio tiene su .tres, con su mapa propio; el sombreador es uno solo (arte/normandos/LEEME.md)
# Triángulos: la bandera cuenta, el suelo pisado y lo que no es del modelo (humo, llamas) no. De cerca, un tercio más que los 27.000 del estándar:
# se ven uno o dos a la vez, y lo que se paga es el de lejos
const TERMINADO := [36500, 13000]
const UNA_SEDE := [45000, 15000]        # 4x4 y una por reino
const EN_OBRA := [12000, 6000]
const SE_SALE := 0.13                   # de la huella; y un alero, más arriba de ALERO, hasta SALE_EL_ALERO
const ALERO := 0.45
const SALE_EL_ALERO := 0.35
const UN_CUADRO_CADA := 200              # pasos: ver _un_cuadro()
const MEGAS := 6.0                       # los .glb del edificio, juntos: 5, y uno más porque cada vértice lleva su número de pieza

var p: Partida3D
var falla: Callable


func _init(partida: Partida3D, avisa: Callable) -> void:
	p = partida
	falla = avisa


func correr() -> Dictionary:
	var r := {"escenas": {}}
	_escena(EJEMPLO, 6)
	_escena(POR_PARTES, 6)
	for archivo in ResourceLoader.list_directory(Entidades3D.EDIFICIOS):
		if archivo.ends_with(".tscn"):
			r.escenas[archivo.get_basename()] = _escena(Entidades3D.EDIFICIOS + "/" + archivo, int(archivo.trim_prefix("edificio").get_slice("_", 0)))
	r["guaridas"] = load("res://guiones/probar_guaridas.gd").new(p, falla).correr()
	if p.argumentos.has("guaridas"):         # sólo eso: medio minuto
		return r
	r["partida"] = await _partida(int(p.argumentos.get("pasos", "6000")))
	return r


# ---------- una escena sola

func _escena(ruta: String, tipo: int) -> Dictionary:
	var de := ruta.get_file()
	var mal := func(que: String) -> void: falla.call("%s: %s" % [de, que])
	var es_ejemplo := ruta == EJEMPLO or ruta == POR_PARTES
	if tipo < 1 or tipo > 10:
		mal.call("el nombre tiene que ser edificioTIPO.tscn, con el número de FIRM_*")
	var n := (load(ruta) as PackedScene).instantiate() as Edificio3D
	if n == null:
		mal.call("la raíz no lleva guiones/edificio3d.gd")
		return {}
	if not n.get_node_or_null("Modelo") is Node3D:
		mal.call("falta Modelo")
		return {}
	if n.modelo_lejos == null:
		mal.call("falta modelo_lejos")
	var huella: Vector2i = HUELLAS.get(tipo, Vector2i(3, 3))
	var cuenta := {"terminado": _partes(mal, "Modelo", n.get_node("Modelo"), n.modelo_lejos, huella, es_ejemplo, UNA_SEDE if tipo == 1 and not es_ejemplo else TERMINADO)}
	if n.has_method("terminar") != n.has_signal("termino"):
		mal.call("terminar() y la señal termino van juntas")
	if n.has_node("Piezas") or n is EdificioVivo:      # se arma y se cae por piezas: con la raíz general y sus archivos no hace falta nada más
		var z := n.get_node_or_null("Piezas") as Piezas3D
		if z == null or not n is EdificioVivo:
			mal.call("el nodo Piezas y la raíz guiones/edificio_vivo.gd van juntos")
		else:
			for termina: String in [".glb", ".json", ".exr", "_derrumbe.png", "_suelo.png"]:
				if not ResourceLoader.exists(z.datos + termina):
					mal.call("falta " + z.datos + termina)
			if z.material == null or z.material.shader == null or not "piezas.gdshaderinc" in z.material.shader.code:
				mal.call("el material de Piezas no usa sombreadores/piezas.gdshaderinc")
			for de_mas in ["Obra", "Ruina"]:
				if n.has_node(de_mas):
					mal.call("con Piezas, " + de_mas + " sobra")
	if n.has_node("Obra"):
		if n.obra_lejos == null:
			mal.call("falta obra_lejos")
		for k in 3:
			var nombre := "obra%d" % (k + 1)
			if not n.has_node("Obra/" + nombre):
				mal.call("falta Obra/" + nombre)
			else:
				cuenta[nombre] = _partes(mal, nombre, n.get_node("Obra/" + nombre), n.obra_lejos, huella, es_ejemplo, EN_OBRA)
	if ObraSola.hace_falta(n):
		cuenta["andamio"] = _se_hace_sola(mal, ruta, huella)
	# el alto: un clic a esa altura, en el medio de la huella y desde la cámara de juego, tiene que caer sobre el edificio
	p.add_child(n)
	for giro in [0, 90, 180, 270] if tipo == Entidades3D.PUERTO else [0]:
		if not _se_toca(n.get_node("Modelo"), n.alto - 0.15, giro):
			mal.call("alto = %.2f: a esa altura, en el medio, no hay nada que tocar. El modelo llega a %.2f" % [n.alto, n.tope()])
	if n.alto > n.tope() + 0.05:
		mal.call("alto = %.2f, y el modelo llega a %.2f" % [n.alto, n.tope()])
	if n.alto_obra > n.alto:
		mal.call("alto_obra es más que alto")
	n.free()
	var luces := 0
	n = (load(ruta) as PackedScene).instantiate()
	for l: Light3D in n.find_children("*", "Light3D", true, false):
		luces += 1
		if l.shadow_enabled:
			mal.call("%s hace sombra" % l.name)
	if luces > 2:
		mal.call("%d luces, y pueden ser dos" % luces)
	if not n.has_method("vida") and n.find_children("fuego_*", "Node3D", true, false).is_empty():
		mal.call("falta fuego_1: de dónde sale el humo cuando está dañado")
	n.free()
	var bytes := 0
	for d in ResourceLoader.get_dependencies(ruta):
		var archivo := d.get_slice("::", 2) if d.contains("::") else d
		if archivo.ends_with(".glb"):
			bytes += FileAccess.get_file_as_bytes(archivo).size()
	cuenta["mb"] = snappedf(bytes / 1048576.0, 0.1)
	if cuenta.mb > MEGAS:
		mal.call("los .glb suman %.1f MB, y pueden ser %.0f" % [cuenta.mb, MEGAS])
	return cuenta


# Las mallas de una parte y las de lejos: [triángulos de cerca, de lejos]
func _partes(mal: Callable, nombre: String, cerca: Node3D, lejos: PackedScene, huella: Vector2i, es_ejemplo: bool, tope: Array) -> Array:
	var r := [_mallas(mal, nombre, cerca, huella, es_ejemplo), 0]
	if lejos:
		var l := lejos.instantiate() as Node3D
		var suyo := l if nombre == "Modelo" else l.get_node_or_null(nombre) as Node3D
		if suyo == null:
			mal.call("en el de lejos falta " + nombre)
		else:
			r[1] = _mallas(mal, nombre + " de lejos", suyo, huella, es_ejemplo)
			var de_lejos := _con_malla(suyo)
			for m: MeshInstance3D in de_lejos:
				if not (cerca if m == suyo else cerca.get_node_or_null(suyo.get_path_to(m))) is MeshInstance3D:
					mal.call("%s: «%s» está de lejos y no de cerca" % [nombre, suyo.get_path_to(m)])
			for m: MeshInstance3D in _con_malla(cerca):      # la que no tiene la suya se dibuja siempre: la bandera, el suelo
				if m != cerca and not suyo.has_node(cerca.get_path_to(m)):
					r[1] += _triangulos(m)
		l.free()
	for k in 2:
		if r[k] > tope[k]:
			mal.call("%s: %d triángulos de %s, y pueden ser %d" % [nombre, r[k], ["cerca", "lejos"][k], tope[k]])
	return r


# La construcción que se hace sola: el modelo sube, el andamio no se sale, y al terminar no queda nada de ella. Devuelve los triángulos del andamio
func _se_hace_sola(mal: Callable, ruta: String, huella: Vector2i) -> int:
	var n := (load(ruta) as PackedScene).instantiate() as Edificio3D
	n.huella = huella
	n.etapa = 1
	p.add_child(n)
	var s := n._sola
	if s == null:
		mal.call("en obra no se hace sola")
		n.free()
		return 0
	var antes := -1.0
	for k in 4:
		n.mostrar_obra([0.05, 0.17, 0.5, 0.85][k], true)
		if s.hasta <= antes or n.etapa != [1, 1, 2, 3][k] or s.hasta >= s.alto:
			mal.call("en obra, al %d %% va por la etapa %d y llega a %.2f de %.2f" % [[5, 17, 50, 85][k], n.etapa, s.hasta, s.alto])
		antes = s.hasta
	if s._mallas.is_empty() or s._mallas.any(func(m: MeshInstance3D) -> bool: return m.get_surface_override_material(0) == null or not "corte" in m.get_surface_override_material(0).shader.code):
		mal.call("en obra, el modelo no se corta")
	var caja := s.get_aabb()
	if maxf(maxf(-caja.position.x, caja.end.x) - huella.x / 2.0, maxf(-caja.position.z, caja.end.z) - huella.y / 2.0) > SE_SALE:
		mal.call("el andamio se sale de la huella: %s" % caja)
	var r := _triangulos(s)
	if r > ANDAMIO:
		mal.call("el andamio tiene %d triángulos, y pueden ser %d" % [r, ANDAMIO])
	var suyas := s._mallas.duplicate()
	n.mostrar_obra(1.0, false)
	n.mostrar_vida(1.0)
	if n._sola or suyas.any(func(m: MeshInstance3D) -> bool: return m.get_surface_override_material(0) != null):
		mal.call("terminado, le queda algo de la obra")
	n.free()
	return r


static func _con_malla(n: Node3D) -> Array:
	return ([n] if n is MeshInstance3D else []) + n.find_children("*", "MeshInstance3D", true, false).filter(func(m: Node) -> bool:
		return not m.name.begins_with("suelo_") and not m.get_parent() is Antorcha)


static func _triangulos(m: MeshInstance3D) -> int:
	return m.mesh.get_faces().size() / 3


func _mallas(mal: Callable, nombre: String, raiz: Node3D, huella: Vector2i, es_ejemplo: bool) -> int:
	var suma := 0
	for m: MeshInstance3D in _con_malla(raiz):
		suma += _triangulos(m)
		if not es_ejemplo:
			for s in m.mesh.get_surface_count():
				var suyo := m.get_active_material(s)
				if not suyo is ShaderMaterial or suyo.resource_path.get_extension() != "tres" or not suyo.shader.resource_path.get_file().get_basename() in SOMBREADORES:
					mal.call("%s: «%s» usa un material que no es del juego: %s" % [nombre, m.name, suyo.resource_path if suyo else "ninguno"])
		if m.name.begins_with("bandera"):
			continue                       # flamea hacia afuera
		var t := m.transform
		var arriba := m.get_parent()
		while m != raiz and arriba != raiz:
			t = arriba.transform * t
			arriba = arriba.get_parent()
		if m != raiz and raiz.name.begins_with("obra"):
			t = raiz.transform * t
		var peor := 0.0
		for v in m.mesh.get_faces():
			var q := t * v
			peor = maxf(peor, maxf(absf(q.x) - huella.x / 2.0, absf(q.z) - huella.y / 2.0) - (SALE_EL_ALERO - SE_SALE if q.y > ALERO else 0.0))
		if peor > SE_SALE:
			mal.call("%s: «%s» se sale %.2f de la huella" % [nombre, m.name, peor])
	return suma


func _se_toca(modelo: Node3D, y: float, giro: float) -> bool:
	var hacia := -Vector3(0, sin(deg_to_rad(50)), cos(deg_to_rad(50))).rotated(Vector3.UP, deg_to_rad(giro))
	var desde := Vector3(0, y, 0) - hacia * 20.0
	for m: MeshInstance3D in _con_malla(modelo):
		var a := (modelo.get_parent() as Node3D).global_transform.affine_inverse() * m.global_transform
		var caras := m.mesh.get_faces()
		var de := a.affine_inverse() * desde
		var va := a.basis.inverse() * hacia
		if not m.get_aabb().grow(0.01).intersects_ray(de, va):
			continue
		for k in range(0, caras.size(), 3):
			if Geometry3D.ray_intersects_triangle(de, va, caras[k], caras[k + 1], caras[k + 2]) != null:
				return true
	return false


# ---------- en una partida

## Pone el edificio de ejemplo en todo lo que todavía no tiene modelo.
static func con_ejemplo(p: Partida3D) -> void:
	var e := p.entidades
	e.de_fondo = false
	for tipo in range(1, 11):
		if not e.escenas.has("edificio%d" % tipo):
			e.escenas["edificio%d" % tipo] = POR_PARTES if tipo in LOS_DE_PARTES else EJEMPLO
	e.leer_fichas()
	e.vestir = func(n: Node3D, _clave: String, h: Rect2i) -> void:
		if n.scene_file_path == EJEMPLO or n.scene_file_path == POR_PARTES:
			n.scale = Vector3(h.size.x / 3.0, 1.0, h.size.y / 3.0)
	for id in e._obras.keys():
		e._demoler(id)
	e.foto(p.sim)


# Godot borra lo que se sacó con queue_free() recién al terminar el cuadro. Jugando pasa solo; acá, con 20.000 pasos de corrido, se juntaban 11.000 mallas ya
# sacadas, cada una con su lugar para las variables por instancia, y se llenaba el cupo. En pausa, para que en ese
# cuadro nada se mueva con el reloj de verdad.
func _un_cuadro() -> void:
	var t := p.get_tree()
	t.paused = true
	await t.process_frame                # si no empezó ninguno todavía, éste es el que estaba en curso
	await t.process_frame
	t.paused = false


func _partida(pasos: int) -> Dictionary:
	var e := p.entidades
	for tipo in Y_ADEMAS:
		if e.escenas.has("edificio%d" % tipo):
			e.escenas["edificio%d_etnia%d" % [tipo, DE_ETNIA]] = POR_PARTES
	con_ejemplo(p)
	var nodos := {}                        # id -> el nodo que le tocó: tiene que ser siempre el mismo
	var vistas := {}                       # tipo -> etapas de obra que se le vieron
	var visto := {"obras": 0, "obras_por_partes": 0, "paradas": 0, "terminadas": 0, "trabajando": 0, "danado": 0, "muy_danado": 0, "puertos": {}, "giran": 0,
			"se_van": {}, "caidas": 0, "caidas_por_partes": 0, "caidas_por_piezas": 0, "sin_avisar": false, "en_la_niebla": 0, "a_la_vez": 0}
	var antes := {}                        # id -> su fila de la foto anterior, con lo que se le vio
	var caen := {}                         # nodo -> cuándo empezó
	_contra_la_foto(nodos, vistas, visto, antes)
	_las_que_ya_estaban(antes)
	var mandadas := {}
	for k in pasos:
		if not p.sigue:
			break
		if p.argumentos.has("mandar") and k % 40 == 20:
			_mandar(mandadas, antes)
		p.sigue = p.sim.paso()
		p.pasos += 1
		p.sim.foto()
		e.foto(p.sim)
		_los_que_se_fueron(antes, visto, caen, mandadas, k)
		if k % 10 == 0:
			e.dibujar(1.0, 1.0 / 12.0, 1.0, p.camara, p.camara.centro(), 300.0)
		else:
			e._construir_de_a_poco(1.0)
			e._derrumbar(1.0 / 12.0)
		_contra_la_foto(nodos, vistas, visto, antes)
		if k % UN_CUADRO_CADA == UN_CUADRO_CADA - 1:
			await _un_cuadro()
	_la_pausa()
	_los_limites()
	await _un_cuadro()
	visto["de_su_etnia"] = await _segun_la_etnia()
	visto["etapas"] = {}
	for tipo in vistas:
		visto.etapas["edificio%d" % tipo] = vistas[tipo].keys()
	# si no pasó, no se probó nada
	var exige: PackedStringArray = p.argumentos.get("exige", "obras,obras_por_partes,paradas,terminadas,trabajando,danado,muy_danado,caidas,caidas_por_partes,giran,etapas,de_su_etnia").split(",")
	for que in exige:
		if not visto[que]:
			falla.call("en %d pasos no se vio: %s" % [pasos, que])
	if "etapas" in exige and vistas.values().filter(func(v: Dictionary) -> bool: return v.size() == 3).size() < 3:
		falla.call("menos de tres tipos de edificio pasaron por sus tres etapas")
	visto.puertos = visto.puertos.keys()
	return visto


# Una partida que empieza con obras a medio hacer: aparecen como están, con una sola llamada
func _las_que_ya_estaban(antes: Dictionary) -> void:
	for id in antes:
		var o: Dictionary = p.entidades._obras[id]
		if antes[id].en_obra and o.nodo:
			if o.avance != antes[id].parte:
				falla.call("una obra que ya iba por %.3f aparece en %.3f" % [antes[id].parte, o.avance])
			if o.nodo is EdificioVivo:
				if o.nodo.piezas._visto != antes[id].parte or o.nodo.piezas._sigue != o.nodo.piezas._cuantos_golpes(antes[id].parte):
					falla.call("una obra por piezas que ya iba por %.3f aparece en %.3f" % [antes[id].parte, o.nodo.piezas._visto])
			elif o.nodo.has_method("obra") and o.nodo.llamadas != PackedStringArray(["obra"]):
				falla.call("una obra empezada recibe %s" % ", ".join(o.nodo.llamadas))


# Vender, demoler y dejar una obra, dando la orden: el motivo tiene que ser ése
func _mandar(mandadas: Dictionary, antes: Dictionary) -> void:
	for id in antes:
		var f: PackedInt32Array = antes[id].fila
		if not f[Simulacion.EDIFICIO_PROPIO] or mandadas.has(id):
			continue
		var cual := f[Simulacion.EDIFICIO_RECNO]
		for que: String in ["cancelado", "vendido", "demolido"]:
			if mandadas.values().count(que) >= 2:
				continue
			var no: int = p.sim.cancelar_obra(cual) if que == "cancelado" else p.sim.vender(cual) if que == "vendido" else p.sim.demoler(cual)
			if no == 0:
				mandadas[id] = que
				return


func _los_que_se_fueron(antes: Dictionary, visto: Dictionary, caen: Dictionary, mandadas: Dictionary, paso: int) -> void:
	var e := p.entidades
	var quedan := {}
	var f := p.sim.edificios()
	for i in range(0, f.size(), Simulacion.EDIFICIO_CAMPOS):
		quedan[f[i + Simulacion.EDIFICIO_ID]] = true
	var bajas := {}
	var b := p.sim.bajas()
	for i in range(0, b.size(), Simulacion.BAJA_CAMPOS):
		bajas[b[i + Simulacion.BAJA_ID]] = b[i + Simulacion.BAJA_MOTIVO]
	var ruinas := []                       # las que hizo este paso: sólo deja una el que estaba terminado
	var r := p.sim.ruinas()
	for i in range(0, r.size(), Simulacion.RUINA_CAMPOS):
		ruinas.append(Vector2i(r[i + Simulacion.RUINA_X1], r[i + Simulacion.RUINA_Y1]))
	for id in antes.keys():
		if quedan.has(id):
			continue
		var a: Dictionary = antes[id]
		antes.erase(id)
		var quien := "el edificio %d, de tipo %d" % [id, a.fila[Simulacion.EDIFICIO_TIPO]]
		if not bajas.has(id):
			falla.call(quien + ": se fue y no dice por qué")
			continue
		var por: int = bajas[id]
		bajas.erase(id)
		visto.se_van[por] = visto.se_van.get(por, 0) + 1
		if ruinas.has(a.huella.position) == a.en_obra:
			falla.call(quien + ": en obra %s, y su ruina %s" % [a.en_obra, "está" if a.en_obra else "no está"])
		if por == Simulacion.BAJA_CANCELADO and not a.en_obra:
			falla.call(quien + ": estaba terminado, y dice que dejaron la obra")
		if mandadas.has(id) and por != {"cancelado": Simulacion.BAJA_CANCELADO, "vendido": Simulacion.BAJA_VENDIDO, "demolido": Simulacion.BAJA_DEMOLIDO}[mandadas[id]]:
			falla.call(quien + ": %s, y dice %d" % [mandadas[id], por])
		if a.nodo == null:
			continue
		var se_cae := e._se_van.any(func(v: Dictionary) -> bool: return v.nodo == a.nodo)
		if se_cae != e.se_ve(a.huella):
			if e._se_van.size() < e.CAEN_A_LA_VEZ and not _tapado(a.huella):
				falla.call(quien + ": %s, y %s" % ["está a la vista" if e.se_ve(a.huella) else "está en la niebla", "se cae" if se_cae else "no se cae"])
		if not se_cae:
			visto.en_la_niebla += 1
			continue
		caen[a.nodo] = paso
		visto.caidas += 1
		if a.nodo.has_node("Trabajando") and a.nodo.get_node("Trabajando").visible:
			falla.call(quien + ": se cae, y sigue trabajando")
		if a.nodo.has_method("terminar"):
			visto.caidas_por_partes += 1
			if a.nodo is EdificioVivo:
				var z: Piezas3D = a.nodo.piezas
				visto.caidas_por_piezas += 1
				if not z._se_ve:
					falla.call(quien + ": cae a la vista, y sin polvo")
				if z._que != (Piezas3D.CAYENDO if e.MOTIVOS[por] == "destruido" else Piezas3D.DESARMANDO) or a.nodo.motivo != e.MOTIVOS[por]:
					falla.call(quien + ": se va por «%s», y sus piezas están en %d" % [e.MOTIVOS[por], z._que])
				continue
			var ultima: String = a.nodo.llamadas[-1]
			if ultima != "terminar " + e.MOTIVOS[por]:
				falla.call(quien + ": al irse recibió «%s»" % ultima)
			if not visto.sin_avisar:
				visto.sin_avisar = true
				a.nodo._cae = -1.0             # a éste se le olvida avisar: lo saca el tope de tiempo
				a.nodo.set_meta("no_avisa", true)
	for id in bajas:
		if mandadas.has(id):
			falla.call("dice que se fue el edificio %d, y sigue en la foto o ya no estaba" % id)
	visto.a_la_vez = maxi(visto.a_la_vez, e._se_van.size())
	if e._se_van.size() > e.CAEN_A_LA_VEZ:
		falla.call("se caen %d a la vez" % e._se_van.size())
	for v in e._se_van:
		if _tapado(v.huella) and v.hace > v.get("hasta", -1.0) + 0.1:
			falla.call("se construyó encima de uno que se cae, y sigue ahí")
		if v.nodo is Edificio3D and not _tapado(v.huella) and _hay_bloques(v.huella):
			falla.call("%s se cae entre bloques de yeso" % v.nodo.scene_file_path.get_file())
	for n in caen.keys():
		var hace: float = (paso - caen[n]) / 12.0
		if not is_instance_valid(n) or n.is_queued_for_deletion():
			caen.erase(n)
		elif hace > (e.CAEN_HASTA if n.has_meta("no_avisa") else 2.5) + 0.3 and not n.has_method("terminar"):
			falla.call("un edificio se cae hace %.1f s" % hace)
		elif hace > e.CAEN_HASTA + 0.3:
			falla.call("a uno que no avisa no lo saca nadie")
			caen.erase(n)


# Los marcadores de lo que todavía no tiene modelo: donde se cae uno que sí tiene, no puede haber ninguno
func _hay_bloques(h: Rect2i) -> bool:
	var m := p.entidades._fijos
	for forma: String in ["bloque", "franja"]:
		var d: PackedFloat32Array = m._datos.get(forma, PackedFloat32Array())
		for k in range(0, m._cuantos.get(forma, 0) * Marcadores3D.POR_UNO, Marcadores3D.POR_UNO):
			if h.has_point(Vector2i((Vector2(d[k + 3], d[k + 11]) + Vector2.ONE * Mapa3D.MITAD).floor())):
				return true
	return false


func _tapado(h: Rect2i) -> bool:
	for f: Array in [[p.sim.edificios(), Simulacion.EDIFICIO_CAMPOS, Simulacion.EDIFICIO_X1], [p.sim.pueblos(), Simulacion.PUEBLO_CAMPOS, Simulacion.PUEBLO_X1]]:
		for i in range(0, f[0].size(), f[1]):
			if Entidades3D._huella(f[0], i + f[2]).intersects(h):
				return true
	return false


# Con una escena edificioTIPO_etniaRAZA, la llevan los reinos cuyo rey es de esa gente y nadie más; y no cambia aunque cambie el rey. Los demás llevan
# la de todos. Primero, con las escenas que hay; después se elige un tipo y se le dejan sólo la de todos y la de una etnia: así las dos cosas se
# prueban igual cuando ya no le falta ninguna
func _segun_la_etnia() -> int:
	var e := p.entidades
	var suyo := func(id: int) -> String: return e._obras[id].nodo.scene_file_path
	var f := p.sim.edificios()
	for i in range(0, f.size(), Simulacion.EDIFICIO_CAMPOS):
		var id := f[i + Simulacion.EDIFICIO_ID]
		var t := f[i + Simulacion.EDIFICIO_TIPO]
		if t in DE_VARIOS and e._etnias.has(id) and e._obras.has(id) and e._obras[id].nodo:
			var toca: String = e.escenas.get("edificio%d_etnia%d" % [t, e._etnias[id]], e.escenas["edificio%d" % t])
			if suyo.call(id) != toca:
				falla.call("el edificio %d, de la etnia %d, lleva %s y le toca %s" % [id, e._etnias[id], suyo.call(id).get_file(), toca.get_file()])
	var tipo := 0                          # uno de los comunes, que sea de varios reinos
	var quienes := {}
	for i in range(0, f.size(), Simulacion.EDIFICIO_CAMPOS):
		var t := f[i + Simulacion.EDIFICIO_TIPO]
		if t in DE_VARIOS and f[i + Simulacion.EDIFICIO_REINO]:
			if not quienes.has(t):
				quienes[t] = {}
			quienes[t][e.etnia_de(f[i + Simulacion.EDIFICIO_ID], f[i + Simulacion.EDIFICIO_REINO])] = true
	for t: int in quienes:
		if tipo == 0 or quienes[t].size() > quienes[tipo].size():
			tipo = t
	if tipo == 0 or quienes[tipo].size() < 2:
		return 0
	var etnia: int = quienes[tipo].keys()[0]
	var las_que_hay := e.escenas.duplicate()
	for k: String in las_que_hay:
		if k.begins_with("edificio%d_" % tipo):
			e.escenas.erase(k)
	var comun: String = e.escenas["edificio%d" % tipo]
	var otra: String = POR_PARTES if comun != POR_PARTES else EJEMPLO
	e.escenas["edificio%d_etnia%d" % [tipo, etnia]] = otra
	e.leer_fichas()
	var de_todos := e._razas.duplicate()
	var con := e._etnias.duplicate()       # con qué rey se vio cada uno
	var cuantos := 0
	var de_los_demas := 0
	for r: int in e._razas:
		if e.etnia_de(-r, r) != e._razas[r]:
			falla.call("un edificio nuevo del reino %d no sale con la etnia de su rey" % r)
		e._etnias.erase(-r)
	for vuelta in 2:
		if vuelta:                         # ahora todos los reyes son de esa etnia, y se vuelve a ver cada edificio
			for r in e._razas:
				e._razas[r] = etnia
		for id in e._obras.keys():
			e._demoler(id)
		e._leer_construcciones(p.sim)
		for i in range(0, f.size(), Simulacion.EDIFICIO_CAMPOS):
			var id := f[i + Simulacion.EDIFICIO_ID]
			if f[i + Simulacion.EDIFICIO_TIPO] != tipo or e._obras[id].nodo == null:
				continue
			var es_suyo: bool = con[id] == etnia
			cuantos += int(es_suyo and vuelta == 0)
			de_los_demas += int(not es_suyo and vuelta == 0)
			if not es_suyo and not suyo.call(id) in [comun, otra]:
				falla.call("el edificio %d, de la etnia %d, que no tiene escena, no lleva la de todos: %s" % [id, con[id], suyo.call(id).get_file()])
			if (suyo.call(id) == otra) != es_suyo:
				falla.call("el edificio %d, de un rey de la etnia %d%s, %s la escena de la etnia %d" % [id, con[id],
						", que después cambió" if vuelta else "", "no lleva" if es_suyo else "lleva", etnia])
		await _un_cuadro()
	e._razas = de_todos
	e.escenas = las_que_hay
	e.leer_fichas()
	if cuantos == 0:
		falla.call("ningún edificio llevó la escena de su etnia")
	if de_los_demas == 0:
		falla.call("ningún edificio de una etnia sin escena llevó la de todos")
	return cuantos


# En pausa se para todo lo que se cae, y cada escena se entera una vez
func _la_pausa() -> void:
	var e := p.entidades
	var uno: Dictionary = {}
	for o: Dictionary in e._obras.values():
		if o.nodo is Edificio3D and "llamadas" in o.nodo:      # el de ejemplo, que las anota
			uno = o
			break
	if not uno:
		return
	var n: Edificio3D = uno.nodo
	var simple := (load(EJEMPLO) as PackedScene).instantiate() as Edificio3D
	e.add_child(simple)
	e._dejar_caer(simple, Rect2i(0, 0, 1, 1), "vendido")
	e._derrumbar(0.5)
	e.pausar(true)
	e.pausar(true)
	var y: float = simple.get_node("Modelo").position.y
	e._derrumbar(5.0)
	if n.llamadas[-1] != "pausa" or n.llamadas.count("pausa") != 1 or y >= 0.0 or simple.get_node("Modelo").position.y != y:
		falla.call("en pausa se sigue cayendo")
	e.pausar(false)
	e._derrumbar(0.5)
	if n.llamadas[-1] != "sigue" or simple.get_node("Modelo").position.y >= y:
		falla.call("después de la pausa no sigue cayéndose")


# Lo que una partida no siempre junta: que se construya encima, que esté en la niebla, y que se caigan muchos a la vez
func _los_limites() -> void:
	var e := p.entidades
	var caer := func(h: Rect2i) -> Edificio3D:
		var n := (load(EJEMPLO) as PackedScene).instantiate() as Edificio3D
		e.add_child(n)
		e._dejar_caer(n, h, "destruido")
		return n
	var mirar := func() -> void:
		e._despedidos = -1
		e.despedir(p.sim)
	e._limpiar()
	var f := p.sim.edificios()
	var encima: Edificio3D = caer.call(Entidades3D._huella(f, Simulacion.EDIFICIO_X1))
	mirar.call()
	if not encima.is_queued_for_deletion():
		falla.call("se construyó encima de uno que se cae, y no se fue")
	var sabe := (load(POR_PARTES) as PackedScene).instantiate() as Edificio3D      # y la que sabe apurarse: sigue un momento, y se va aunque no avise
	e.add_child(sabe)
	e._dejar_caer(sabe, Entidades3D._huella(f, Simulacion.EDIFICIO_X1), "destruido")
	mirar.call()
	mirar.call()
	if sabe.is_queued_for_deletion() or Array(sabe.llamadas).count("apurar") != 1:
		falla.call("a la que sabe apurarse no se le avisó una vez y se la dejó terminar")
	e._derrumbar(e.APURO + 0.1)
	if not sabe.is_queued_for_deletion():
		falla.call("se construyó encima de una que sabe apurarse, y no se fue")
	var vista := p.sim.capa(Simulacion.CAPA_VISTA)
	var libre := Rect2i()
	for c in vista.size():
		var h := Rect2i(c % Mapa3D.LADO, c / Mapa3D.LADO, 1, 1)
		if vista[c] <= Entidades3D.RECORDADO:
			var oculto: Edificio3D = caer.call(h)
			mirar.call()
			if not oculto.is_queued_for_deletion():
				falla.call("en la niebla se ve caer un edificio")
			break
		elif libre.size == Vector2i.ZERO and not _tapado(h):
			libre = h
	var primero: Edificio3D = caer.call(libre)
	for k in e.CAEN_A_LA_VEZ + 5:
		caer.call(libre)
	mirar.call()
	if e._se_van.size() != e.CAEN_A_LA_VEZ or not primero.is_queued_for_deletion():
		falla.call("se caen %d a la vez" % e._se_van.size())
	if p.mapa.quedan.size() != e._se_van.size():
		falla.call("el suelo de abajo de los que se caen no los acompaña")
	e._derrumbar(Edificio3D.CAIDA + 0.1)
	if e._se_van or p.mapa.quedan:
		falla.call("terminaron de caerse y siguen ahí")


func _contra_la_foto(nodos: Dictionary, vistas: Dictionary, visto: Dictionary, antes: Dictionary) -> void:
	var e := p.entidades
	var f := p.sim.edificios()
	for i in range(0, f.size(), Simulacion.EDIFICIO_CAMPOS):
		var id := f[i + Simulacion.EDIFICIO_ID]
		var tipo := f[i + Simulacion.EDIFICIO_TIPO]
		var en_obra := f[i + Simulacion.EDIFICIO_EN_OBRA] == 1
		var suya := e.ficha(tipo, f[i + Simulacion.EDIFICIO_MODELO], e.etnia_de(id, f[i + Simulacion.EDIFICIO_REINO]))
		var quien := "el edificio %d, de tipo %d" % [id, tipo]
		var o: Dictionary = e._obras[id]
		var n: Edificio3D = o.nodo
		var a: Dictionary = antes.get(id, {"parte": -1.0, "avanzo": -1000})
		var parte := float(f[i + Simulacion.EDIFICIO_VIDA]) / f[i + Simulacion.EDIFICIO_VIDA_MAX]
		a.avanzo = p.pasos if a.parte >= 0.0 and parte > a.parte else a.avanzo
		var se_veia: float = a.get("avance", -1.0)
		antes[id] = {"fila": f.slice(i, i + Simulacion.EDIFICIO_CAMPOS), "huella": Entidades3D._huella(f, i + Simulacion.EDIFICIO_X1), "nodo": n, "en_obra": en_obra,
				"parte": parte, "avanzo": a.avanzo, "avance": o.get("avance", -1.0) if en_obra else -1.0}
		if en_obra != (o.get("banderas") != null) and not (o.get("banderas") and e._en_obra.has(id)):
			falla.call(quien + ": las banderas de la obra %s" % ("faltan" if en_obra else "quedaron"))
		if suya.obra or not en_obra:
			if n == null:
				falla.call(quien + ": no tiene su modelo")
				continue
		else:
			if n:
				falla.call(quien + ": está en obra, no tiene cómo mostrarla, y se ve terminado")
			continue
		if nodos.get(id, n) != n:
			falla.call(quien + ": se hizo de nuevo")
		nodos[id] = n
		var solo := n.has_method("obra")
		if n is EdificioVivo and (en_obra or parte < 1.0) and n.piezas._se_ve != e.se_ve(antes[id].huella):
			falla.call(quien + ": %s, y su humo y su polvo %s" % (["está en la niebla", "se ven"] if n.piezas._se_ve else ["está a la vista", "no se ven"]))
		if en_obra:
			visto.obras += 1
			visto.obras_por_partes += int(solo)
			if absf(o.avance - parte) > 0.05:
				falla.call(quien + ": va por %.3f y se ve %.3f" % [parte, o.avance])
			if se_veia >= 0.0 and absf(o.avance - se_veia) > 0.05:
				falla.call(quien + ": la obra salta de %.3f a %.3f" % [se_veia, o.avance])
			var trabajan: bool = p.pasos - a.avanzo <= e.RECIEN
			if o.trabajando != trabajan and a.parte >= 0.0:
				falla.call(quien + ": %s, y la escena recibió lo contrario" % ("trabajan" if trabajan else "la obra está parada"))
			visto.paradas += int(not trabajan)
			var etapa := clampi(int(o.avance * 3.0), 0, 2) + 1
			if solo:
				var recibio: float = n.piezas._meta if n is EdificioVivo else n.avance
				if recibio != o.avance:
					falla.call(quien + ": recibió %.3f y va por %.3f" % [recibio, o.avance])
			elif ObraSola.hace_falta(n):
				if n._sola == null or n._sola.avance != o.avance or n.etapa != etapa:
					falla.call(quien + ": su obra se hace sola, va por %.3f, y se ve otra cosa" % o.avance)
			else:
				if n.get_node("Modelo").visible:
					falla.call(quien + ": el terminado se ve en obra")
				for k in 3:
					if n.get_node("Obra/obra%d" % (k + 1)).visible != (etapa == k + 1):
						falla.call(quien + ": va por la etapa %d, y obra%d está mal" % [etapa, k + 1])
				if o.meta == o.avance and etapa != f[i + Simulacion.EDIFICIO_ETAPA] + 1 and absf(parte * 3.0 - roundf(parte * 3.0)) > 0.03:      # la vida viene sin decimales
					falla.call(quien + ": se ve la etapa %d, y el 2D muestra la %d" % [etapa, f[i + Simulacion.EDIFICIO_ETAPA] + 1])
			if not vistas.has(tipo):
				vistas[tipo] = {}
			vistas[tipo][etapa] = true
		elif not e._en_obra.has(id):               # si no, son los últimos pasos de la obra: enseguida se da por terminada
			visto.terminadas += 1
			if n is EdificioVivo:
				if absf(n.piezas._vida_meta - parte) > 0.0001:
					falla.call(quien + ": le queda %.2f de vida, y recibió %.2f" % [parte, n.piezas._vida_meta])
			elif solo:
				if absf(n.parte - parte) > 0.0001 or n.llamadas.find("vida") < 0 or n.llamadas.rfind("obra") > n.llamadas.find("vida"):
					falla.call(quien + ": le queda %.2f de vida, y recibió %.2f después de %s" % [parte, n.parte, ", ".join(n.llamadas.slice(-3))])
			elif n.has_node("Obra") or n._sola or not n.get_node("Modelo").visible:
				falla.call(quien + ": está terminado y se ve la obra")
			if not solo and n.has_node("Fuego") != (parte < 0.66) or (n.has_node("Fuego") and n.get_node("Fuego").get_child(0).get_node("Llamas").visible != (parte < 0.33)):
				falla.call(quien + ": le queda el %d %% de la vida, y el fuego está mal" % (parte * 100))
			visto.danado += int(parte < 0.66 and parte >= 0.33)
			visto.muy_danado += int(parte < 0.33)
			var trabaja := f[i + Simulacion.EDIFICIO_ACTIVO] == 1
			if n.has_node("Trabajando") and n.get_node("Trabajando").visible != trabaja:
				falla.call(quien + ": %s, y no se nota" % ("trabaja" if trabaja else "está parado"))
			visto.trabajando += int(trabaja)
		visto.giran += int(n.gira())
		if e._giran.has(id) != n.gira():
			falla.call(quien + ": gira, y nadie lo mueve")
		var c := Vector2(f[i + Simulacion.EDIFICIO_X1] + f[i + Simulacion.EDIFICIO_X2] + 1, f[i + Simulacion.EDIFICIO_Y1] + f[i + Simulacion.EDIFICIO_Y2] + 1) / 2.0 - Vector2.ONE * Mapa3D.MITAD
		if Vector2(n.position.x, n.position.z).distance_to(c) > 0.001:
			falla.call(quien + ": no está en el medio de su huella")
		if tipo == Entidades3D.PUERTO:
			var modelo := f[i + Simulacion.EDIFICIO_MODELO]
			visto.puertos[modelo] = true
			# contra el mapa, y no contra la tabla de giros: atrás tiene la costa y adelante el agua
			var suelo := p.sim.capa(Simulacion.CAPA_SUELO)
			var medio := Vector2i(f[i + Simulacion.EDIFICIO_X1] + 1, f[i + Simulacion.EDIFICIO_Y1] + 1)
			var mira := Vector2i(roundi(n.basis.z.x), roundi(n.basis.z.z))
			var agua := func(q: Vector2i) -> bool: return suelo[q.y * Mapa3D.LADO + q.x] & 7 == 1
			if absi(mira.x) + absi(mira.y) != 1 or not agua.call(medio + mira) or agua.call(medio - mira):
				falla.call(quien + ": el puerto, modelo %d, mira a %s y ahí no está el mar" % [modelo, mira])
