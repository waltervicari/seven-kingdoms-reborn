# Las armas, los barcos, la caravana, los monstruos y los dioses (unidades.gd, arte/unidades): que todo modelo que haya en la carpeta cumpla lo que pide
# arte/unidades/LEEME.md, y que en una partida cada uno se vea con el suyo, o con el marcador de su clase si todavía no tiene. De paso, que cada guarida y
# cada sede encuentre su escena. La llama comprobar3d.gd con --prueba=unidades: --pasos=N, cuántos se juegan; --exige=caravana,..., de qué tiene que haber.
# Lo que sale de las tablas del juego (cuántos ataques, cuánto dura la muerte, el tamaño del dibujo) lo compara ./sk con lo que esto devuelve.
# GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

const TOPES := {true: {"cerca": 6000, "lejos": 1500}, false: {"cerca": 3000, "lejos": 750}}      # si es grande; los mismos de taller_unidad.py
const TOPES_ESCULPIDO := {"G": {"cerca": 40000, "juego": 10000, "lejos": 2500}, "M": {"cerca": 12000, "juego": 3500, "lejos": 1200}, "C": {"cerca": 12000, "juego": 3500, "lejos": 1200}}      # los que traen tres niveles: dioses, monstruos y la caravana
const GRANDE := 1.1                  # lo es si su lado más largo pasa de esto
const DEL_REINO := {"C": 0.05, "W": 0.05, "S": 0.05, "G": 0.02}      # qué parte de lo que se ve lleva el color, como mínimo. Un monstruo no es de nadie: nada
const FORMAS := {"C": "caravana", "W": "arma", "S": "barco", "M": "monstruo", "G": "dios"}
const PINTA := {"G": 2048, "C": 1792}      # hasta cuánto mide el mapa propio, o un atlas de familia: 1024; el de un dios, el doble. El de la caravana lleva todo lo suyo, también la carga: no usa ningún atlas
const PINTA_DE := {"isis_color.webp": 4096}      # sólo ése, medido: 16 MB más y el mismo costo (nota de G-99). Los demás siguen con el suyo
const EJEMPLO := "res://escenas/ejemplo_edificio/edificio.tscn"
const SEDE := 1
const GUARIDA := 10
const GUARIDAS := [20, 32]           # firm_build_id, de la primera a la última

var p: Partida3D
var falla: Callable


func _init(partida: Partida3D, avisa: Callable) -> void:
	p = partida
	falla = avisa


func correr() -> Dictionary:
	if p.argumentos.has("genio"):
		return _genio()
	return {"modelos": _modelos(), "alcanzan": _alcanzan(), "charcos": _charcos(), "partida": _partida(int(p.argumentos.get("pasos", "300"))), "mouse": _con_el_mouse(), "casas_de": _por_modelo(),
			"caidos": load("res://guiones/probar_caidos.gd").new(p, falla).correr()}


# PODER_HUMO.SAV, de pruebas/unidades/dioses_humo.cpp: el genio usa su poder con gente de tres reinos cerca. A la del jugador no la toca, ni a la de un reino en
# guerra al que se mandó no atacar: ésos no llevan marca. Los demás ajenos, sí los de adentro y no los de afuera; el que está justo en el borde y caminando, según
# en qué casillero lo cuenten las reglas, así que a ése no se lo mira
func _genio() -> Dictionary:
	var genio := p.entidades.del_humo.genio
	for k in 200:
		p._paso()
		p._mostrar_foto(1.0 / 30.0)
		p.dibujar(1.0 / 30.0, 1.0)
		if p.sim.asustadas():
			break
	if genio._poderes.is_empty() or genio._poderes[-1].a.is_empty():
		falla.call("el genio no usó su poder, o no asustó a nadie")
		return {}
	var marcados: Array = genio._poderes[-1].a
	var r := {"marcados": marcados.size(), "adentro": 0, "perdonados": 0, "propios": 0}
	var ataca := {}
	for i in range(0, p.sim.reinos().size(), Simulacion.REINO_CAMPOS):
		var de := p.sim.reinos()[i + Simulacion.REINO_RECNO]
		for a in p.sim.acciones("r", PackedInt32Array([de])).size() / Simulacion.ACCION_CAMPOS:
			var fila := p.sim.acciones("r", PackedInt32Array([de])).slice(a * Simulacion.ACCION_CAMPOS)
			if fila[Simulacion.ACCION_ORDEN] == Simulacion.ORDEN_ATACABLE:
				ataca[de] = fila[Simulacion.ACCION_DATO2] == 0      # lo que ofrece es cambiarlo
	var u := p.sim.unidades()
	for i in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
		if u[i + Simulacion.UNIDAD_CLASE] != 72:
			continue
		var de := u[i + Simulacion.UNIDAD_REINO]
		var d: Vector2 = Vector2(Entidades3D.mundo(u[i + Simulacion.UNIDAD_X]), Entidades3D.mundo(u[i + Simulacion.UNIDAD_Y])) - genio._poderes[-1].medio
		var esta: bool = u[i + Simulacion.UNIDAD_ID] in marcados
		var adentro := PoderGenio.alcanza(Vector2i(d.round())) and [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN].all(func(q: Vector2i) -> bool: return PoderGenio.alcanza(Vector2i(d.round()) + q))
		var toca: bool = not u[i + Simulacion.UNIDAD_PROPIA] and ataca.get(de, true)
		if esta and (not toca or d.length() > 6.5) or toca and adentro and not esta:
			falla.call("el genio %s a uno del reino %d que está a %s" % ["marca" if esta else "no marca", de, d])
		if adentro:
			r["propios" if u[i + Simulacion.UNIDAD_PROPIA] else "adentro" if toca else "perdonados"] += 1
	if not r.adentro or not r.perdonados or not r.propios:
		falla.call("en la partida del genio no hay de los tres adentro: %s" % r)
	return {"genio": r}


# ---------- los modelos

static func clase(tipo: int) -> String:
	return "C" if tipo == 8 else "W" if tipo in [9, 10, 11, 12, 13, 44] else "S" if tipo in [14, 15, 16, 17] else "M" if tipo >= 25 and tipo <= 37 else "G"


# Que el arma de cada monstruo llegue, en el segundo en que dice que toca, hasta donde dice que llega: con eso se paran a la distancia justa (pelea_monstruos.gd)
func _alcanzan() -> Dictionary:
	var r := {}
	for tipo: int in Unidades.NOMBRES:
		var nombre: String = Unidades.NOMBRES[tipo]
		if not PeleaMonstruos.FICHA.has(nombre):
			continue
		var t := p.entidades.unidades.tropa(tipo)
		var f: Dictionary = PeleaMonstruos.FICHA[StringName(nombre)]
		for clip: String in f:
			if not clip.begins_with("atacar") or f[clip][1] == 0.0:
				continue
			if not t.clips.has(clip):
				falla.call("%s: en la FICHA de pelea_monstruos.gd está %s, y el modelo no lo tiene" % [nombre, clip])
				continue
			var llega := PeleaMonstruos.medir(t, clip, f[clip][0], f[clip][2] if f[clip].size() > 2 else 0.35)
			r["%s %s" % [nombre, clip]] = snappedf(llega, 0.01)
			if absf(llega - f[clip][1]) > 0.12:
				falla.call("%s: %s llega a %.2f a los %.2f s, y la FICHA de pelea_monstruos.gd dice %.2f" % [nombre, clip, llega, f[clip][0], f[clip][1]])
	return r


# El charco del que cae sin que se lo vea queda debajo de sus restos: cuando la cámara llega, los dos están ahí. A cuánto queda el peor, en casilleros
func _charcos() -> Dictionary:
	var e := p.entidades
	var seco := Vector2.INF
	for i in 40000:
		var q := Vector2(i % 200 - 99.5, i / 200 - 99.5)
		if p.mapa.altura(q.x, q.y) > 0.1:
			seco = q
			break
	var sangre := Sangre3D.new()
	sangre.mapa = p.mapa
	p.add_child(sangre)
	var r := {}
	for tipo: int in Unidades.NOMBRES:
		if clase(tipo) != "M" or not Sangre3D.sangra(77, tipo) or not PeleaMonstruos.FICHA.has(Unidades.NOMBRES[tipo]):
			continue
		var peor := 0.0
		for n in 8:
			var s := Entidades3D.Ser.new()
			s.id = -1 - n
			s.azar = n / 8.0
			s.clase = 77
			s.tipo = tipo
			s.movil = 76
			s.forma = Entidades3D._forma(77, 0)
			s.tropa = e.unidades.tropa(tipo)
			s.gesto = Gestos.new(s.azar)
			s.ahora = seco
			s.antes = seco
			s.visto_en = seco
			s.rumbo_ahora = n * TAU / 8.0
			s.rumbo_antes = s.rumbo_ahora
			s.accion = Entidades3D.MUERE
			s.cuadros = 8
			s.numero = -1                # ya no está en la simulación: la foto que sigue lo pasa a los caídos
			e._seres[s.id] = s
			e.foto(p.sim)
			sangre._charco(s)
			s.pasos = 999
			s.hace = 9.0
			e._termina_de_caer(s, 0.0, seco + Vector2.ONE * 1000.0, 1.0)
			e._cuerpos.erase(s)
			var f: PackedFloat32Array = e.restos.lista[-1].fila if e.restos.lista else PackedFloat32Array()
			if f.is_empty() or e.restos.lista[-1].id != s.id or sangre._manchas.is_empty():
				falla.call("%s: cae sin que se lo vea y no deja %s" % [Unidades.NOMBRES[tipo], "charco" if f else "restos"])
			else:
				var cuerpo := Transform3D(Basis(Vector3(f[0], f[4], f[8]), Vector3(f[1], f[5], f[9]), Vector3(f[2], f[6], f[10])), Vector3(f[3], f[7], f[11]))
				var a := cuerpo * PeleaMonstruos.tronco(s.tropa, "cadera", 0.50, "morir", 99.0)
				var b := cuerpo * PeleaMonstruos.tronco(s.tropa, "pecho", 0.75, "morir", 99.0)
				var m: PackedFloat32Array = sangre._manchas[-1].fila
				peor = maxf(peor, Vector2(m[3], m[11]).distance_to(Vector2(b.x, b.z).lerp(Vector2(a.x, a.z), 0.35)))
				e.restos.lista.pop_back()
			sangre._manchas.clear()
		r[Unidades.NOMBRES[tipo]] = snappedf(peor, 0.01)
		if peor > 0.15:
			falla.call("%s: cae sin que se lo vea, y su charco queda a %.2f casilleros de sus restos" % [Unidades.NOMBRES[tipo], peor])
	sangre.free()
	return r


func _modelos() -> Dictionary:
	var u := p.entidades.unidades
	var r := {}
	var pesadas := {}                # textura -> MB, cada una una vez: las de una familia se comparten
	for nombre: String in u.modelos:
		var tipo: int = Unidades.NOMBRES.find_key(nombre) if nombre in Unidades.NOMBRES.values() else 0
		if tipo == 0:
			falla.call("%s.glb: no hay ninguna unidad que se llame así; los nombres, en unidades.gd" % nombre)
			continue
		if not ResourceLoader.exists(Unidades.CARPETA + nombre + ".tres"):
			falla.call("%s: falta %s.tres" % [nombre, nombre])
			continue
		var t := u.tropa(tipo)
		var suya := clase(tipo)
		var cerca: ArrayMesh = t._cerca.multimesh.mesh
		var lejos: ArrayMesh = t._lejos.multimesh.mesh
		if cerca.surface_get_arrays(0)[Mesh.ARRAY_CUSTOM2] == null:
			falla.call("%s: se importó de la manera común; en su .import va import_script/path=\"res://guiones/importar_unidad.gd\"" % nombre)
			continue
		if cerca == lejos:
			falla.call("%s: no tiene la malla «lejos»" % nombre)
		var caja := cerca.get_aabb().merge(lejos.get_aabb()) if t._juego else cerca.get_aabb()      # la nube de Thor: de cerca son jirones, y en el modelo está sólo de lejos
		var largo := maxf(maxf(caja.size.x, caja.size.y), caja.size.z)
		var son := {}
		var topes: Dictionary = TOPES_ESCULPIDO.get(suya, TOPES[true]) if t._juego else TOPES[largo > GRANDE]
		for nivel: String in topes:
			son[nivel] = {"cerca": cerca, "juego": t._juego.multimesh.mesh if t._juego else cerca, "lejos": lejos}[nivel].surface_get_array_index_len(0) / 3
			if son[nivel] > topes[nivel] or son[nivel] < 100:
				falla.call("%s, de %s: %d triángulos; van de 100 a %d" % [nombre, nivel, son[nivel], topes[nivel]])
		if suya in ["C", "W", "M"] and absf(caja.position.y) > 0.06:
			falla.call("%s: lo más bajo queda a %.2f del suelo" % [nombre, caja.position.y])
		if suya == "S" and caja.position.y > -0.05:
			falla.call("%s: el agua está en 0, y el casco tiene que seguir hacia abajo" % nombre)
		var clips := {}
		var propios: Dictionary = t.clips.duplicate()
		for n: String in propios:
			clips[n] = snappedf(propios[n][1], 0.001)
		for n in ["quieto", "caminar", "morir"]:
			if not propios.has(n):
				falla.call("%s: no sabe %s" % [nombre, n])
			elif propios[n][2] != (n != "morir"):
				falla.call("%s: %s %s" % [nombre, n, "tiene que repetirse: NOMBRE-loop" if n != "morir" else "no se repite"])
		if propios.has("caminar") and suya in ["C", "W", "M"] and propios.caminar == propios.get("quieto"):
			falla.call("%s: camina como quieto" % nombre)
		var material: ShaderMaterial = t._cerca.material_override
		var color := 0.0 if suya == "M" and not _tiene_atlas(material) else _del_reino(cerca, material)      # el monstruo pintado entero en su mapa no tiene de dónde sacarlo
		if suya == "M" and color > 0.005:
			falla.call("%s: es un monstruo, y el %d %% lleva color de reino" % [nombre, roundi(color * 100)])
		elif suya != "M" and color < DEL_REINO[suya]:
			falla.call("%s: el color del reino ocupa el %.1f %%, y va por lo menos el %d %%" % [nombre, color * 100, roundi(DEL_REINO[suya] * 100)])
		var suyas := 0.0
		for que in ["propio", "suyo_color", "suyo_normal", "suyo_orm", "propio_normal", "propio_orm", "normal", "orm"]:
			var x: Texture2D = t._cerca.material_override.get_shader_parameter(que)
			if x == null:
				if que == "propio":
					falla.call("%s: no tiene mapa propio" % nombre)
				continue
			var i := x.get_image()
			var tope: int = PINTA_DE.get(x.resource_path.get_file(), PINTA.get(suya, 1024))
			if not i.is_compressed() or not i.has_mipmaps() or maxi(i.get_width(), i.get_height()) > tope:
				falla.call("%s: tiene que ir comprimida para la placa, con sus versiones chicas, y medir hasta %d" % [x.resource_path.get_file(), tope])
			pesadas[x.resource_path] = i.get_data_size() / 1048576.0
			suyas += pesadas[x.resource_path]
		r[nombre] = {"tipo": tipo, "cerca": son.cerca, "lejos": son.lejos, "color": snappedf(color, 0.001), "clips": clips, "largo": snappedf(maxf(caja.size.x, caja.size.z), 0.01),
				"alto": snappedf(caja.end.y, 0.01), "paso": t.paso, "megas": snappedf(suyas, 0.01)}
	return {"cada_uno": r, "megas": snappedf(pesadas.values().reduce(func(a: float, b: float) -> float: return a + b, 0.0), 0.01)}


static func _tiene_atlas(m: ShaderMaterial) -> bool:
	return m.get_shader_parameter("atlas_color") != null or m.get_shader_parameter("suyo_color") != null


# Qué parte de lo que se ve desde la cámara de juego, mirado de los cuatro costados, va del color del reino: tela que se tiñe o pintura (tintes.gdshaderinc).
# No cuenta qué tapa a qué
func _del_reino(malla: ArrayMesh, m: ShaderMaterial) -> float:
	var a := malla.surface_get_arrays(0)
	var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var n: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
	var uv: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]
	var c: PackedByteArray = a[Mesh.ARRAY_CUSTOM2]
	var indices: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	var atlas := {}
	for que in ["atlas_color", "suyo_color", "propio"]:      # «propio» es el color entero sólo si no hay atlas
		var x: Texture2D = m.get_shader_parameter(que)
		if x:
			atlas[que] = x.get_image().duplicate()      # sin placa, get_image() da la misma de la textura
			atlas[que].decompress()
	var mira := Vector3(0, sin(deg_to_rad(50.0)), cos(deg_to_rad(50.0)))
	var suyo := 0.0
	var todo := 0.0
	for i in range(0, indices.size(), 3):
		var j := [indices[i], indices[i + 1], indices[i + 2]]
		var normal := (n[j[0]] + n[j[1]] + n[j[2]]).normalized()
		var ve := 0.0
		for giro in 4:
			ve += maxf(normal.dot(mira.rotated(Vector3.UP, giro * PI / 2.0)), 0.0)
		ve *= (v[j[1]] - v[j[0]]).cross(v[j[2]] - v[j[0]]).length()
		var donde := (uv[j[0]] + uv[j[1]] + uv[j[2]]) / 3.0
		var de: Image = atlas["suyo_color" if donde.y < -4.0 else "atlas_color" if atlas.has("atlas_color") else "propio"]
		var alfa := de.get_pixel(int(fposmod(donde.x, 1.0) * de.get_width()) % de.get_width(), int(fposmod(donde.y, 1.0) * de.get_height()) % de.get_height()).a
		suyo += ve * (clampf(2.0 * alfa - 1.0, 0.0, 1.0) if c[j[0] * 4 + 3] > 127 else clampf(1.0 - 2.0 * alfa, 0.0, 1.0))
		todo += ve
	return suyo / maxf(todo, 1e-6)


# ---------- quién se ve como qué

# "Dragón" -> "dragon", "Gran Sanador" -> "gran_sanador": cómo se tiene que llamar su archivo
static func en_limpio(nombre: String) -> String:
	var r := nombre.to_lower().replace(" ", "_")
	for k in ["áa", "ée", "íi", "óo", "úu", "ñn"]:
		r = r.replace(k[0], k[1])
	return r


func _partida(pasos: int) -> Dictionary:
	var e := p.entidades
	for tipo: int in Unidades.NOMBRES:
		var es := en_limpio(p.sim.nombre("t", tipo))
		if es != Unidades.NOMBRES[tipo]:
			falla.call("la unidad %d se llama «%s» en el juego, y en unidades.gd «%s»" % [tipo, es, Unidades.NOMBRES[tipo]])
	var de_alguien := []                # un retrato con el nombre mal escrito no se vería nunca
	for tipo in range(1, 45):
		for cargo in RetratosInterfaz.CARGOS.size():
			de_alguien.append(RetratosInterfaz.nombre(tipo, cargo) + ".webp")
	for archivo in ResourceLoader.list_directory(RetratosInterfaz.CARPETA):
		if archivo.get_extension() == "webp":
			var t: Texture2D = load(RetratosInterfaz.CARPETA + archivo)
			if archivo not in de_alguien or t.get_width() * 38 != t.get_height() * 46:
				falla.call("el retrato %s no es de nadie o no tiene la proporción de los íconos, 46 x 38" % archivo)
	# Los seres vivos respiran; las armas y los barcos, no
	for tipo in range(1, 45):
		for cargo in (1 if Unidades.NOMBRES.has(tipo) else RetratosInterfaz.CARGOS.size()):
			var vive := not (tipo in range(9, 18) or tipo == 44)
			if not Unidades.NOMBRES.has(tipo) and not RetratosInterfaz.de(tipo, cargo):      # la gente, una por cargo: si falta una, el panel mostraría la de 1997
				falla.call("%s no tiene su retrato" % RetratosInterfaz.nombre(tipo, cargo))
			if RetratosInterfaz.de(tipo, cargo) and vive != (RetratosInterfaz.vivo(tipo, cargo) != ""):
				falla.call("%s %s" % [RetratosInterfaz.nombre(tipo, cargo), "no tiene su retrato vivo: arte/interfaz/retratos/vivos.py" if vive else "no respira, y tiene un video"])
	for archivo in ResourceLoader.list_directory(RetratosInterfaz.VIVOS):
		if archivo.ends_with(".ogv") and archivo.replace(".ogv", ".webp") not in de_alguien:
			falla.call("el retrato vivo %s no es de nadie" % archivo)
	var sin_foto := []                  # no es un error: mientras, se ve la del que es igual para todos. Se arregla con arte/laminas/construir.sh botones
	for archivo in ResourceLoader.list_directory(Entidades3D.EDIFICIOS):
		var clave := archivo.trim_suffix(".tscn")
		if archivo.ends_with(".tscn") and not clave.begins_with("edificio10"):
			for color in range(1, Reino.COLORES.size()):
				if not RetratosInterfaz.de_edificio(clave, color):
					falla.call("%s no tiene ninguna foto para «Construir», con el color %d" % [clave, color])
				elif not ResourceLoader.exists("%s%s_r%d.webp" % [RetratosInterfaz.EDIFICIOS, clave, color]) and clave not in sin_foto:
					sin_foto.append(clave)
	if sin_foto:
		print("todavía sin su foto en «Construir»: ", ", ".join(sin_foto))
	var visto := {"con_modelo": {}, "con_marcador": {}, "movimientos": {}, "guaridas": {}}
	for k in pasos:
		if not p.sigue:
			break
		p.sigue = p.sim.paso()
		p.pasos += 1
		p.sim.foto()
		e.foto(p.sim)
		if k % 5 == 0:
			e.dibujar(1.0, 1.0 / 12.0, 1.0, p.camara, p.camara.centro(), 300.0)
		var u := p.sim.unidades()
		for f in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
			var suya := char(u[f + Simulacion.UNIDAD_CLASE])
			if suya == "H":
				continue
			var tipo := u[f + Simulacion.UNIDAD_TIPO]
			var nombre: String = Unidades.NOMBRES.get(tipo, "")
			if suya != clase(tipo):
				falla.call("paso %d: %s es de la clase %s" % [p.pasos, nombre, suya])
			var s: Entidades3D.Ser = e._seres[u[f + Simulacion.UNIDAD_ID]]
			if e.unidades.modelos.has(nombre):
				if s.tropa == null or s.tropa != e.unidades._tropas.get(nombre):
					falla.call("paso %d: hay modelo de %s, y no se usa" % [p.pasos, nombre])
				visto.con_modelo[nombre] = true
				if s.clip:
					visto.movimientos[nombre + ": " + s.clip] = true
			else:
				if s.tropa or s.forma != FORMAS[suya] or not Marcadores3D._mallas.has(s.forma):
					falla.call("paso %d: %s no tiene modelo, y tampoco va con su marcador" % [p.pasos, nombre])
				visto.con_marcador[nombre] = true
	for que in p.argumentos.get("exige", "").split(",", false):      # si no pasó, no se probó nada
		if not visto.con_modelo.has(que) and not visto.movimientos.has(que):
			falla.call("en %d pasos no se vio: %s" % [pasos, que])
	for que: String in visto:
		visto[que] = visto[que].keys()
	return visto


# A cada arma, barco y caravana se lo elige por donde se lo ve: la vela, la proa, una rueda. De 24 casilleros de ancho, un punto por cada pedazo de su modelo que
# quede adelante de todo lo demás
func _con_el_mouse() -> Dictionary:
	var e := p.entidades
	var r := {}
	for id: int in e._seres:
		var s: Entidades3D.Ser = e._seres[id]
		if s.tropa == null or s.clase == 72 or r.get(s.tropa.name, [0, 0])[1] > 400:
			continue
		p.camara.mirar(s.ahora.x, s.ahora.y, 24.0)
		e.dibujar(1.0, 1.0 / 12.0, 0.0, p.camara, p.camara.centro(), 300.0)
		p.interfaz.indice.leer(p.sim)
		var malla := s.tropa._lejos.multimesh.mesh.get_faces()
		var bien := 0
		var todos := 0
		for k in range(0, malla.size(), 3 * maxi(malla.size() / 3 / 150, 1)):
			var q := s.donde * ((malla[k] + malla[k + 1] + malla[k + 2]) / 3.0)
			var donde := p.camara.unproject_position(q)
			if not p.camara.get_viewport().get_visible_rect().has_point(donde):
				continue
			var o := p.camara.project_ray_origin(donde)
			var rayo := p.camara.project_ray_normal(donde)
			var delante := 0
			var cerca := INF
			for otro: int in e._seres:
				var d := e.toca(otro, o, rayo)
				if d < cerca:
					cerca = d
					delante = otro
			if delante == id:
				todos += 1
				bien += int(p.interfaz.eleccion.que_hay(donde) == id)
		var va: Array = r.get(s.tropa.name, [0, 0])
		r[s.tropa.name] = [va[0] + bien, va[1] + todos]
	for nombre in r:
		if r[nombre][0] < r[nombre][1] * 0.93:
			falla.call("%s: de %d puntos donde se lo ve, el mouse lo elige en %d" % [nombre, r[nombre][1], r[nombre][0]])
	return r


# Que alcance con dejar edificio10_23.tscn para que la guarida 23 se vea con ella, y ninguna otra; y lo mismo las sedes. Con escenas de mentira
func _por_modelo() -> Dictionary:
	var e := p.entidades
	for clave: String in e.escenas:
		var de := clave.trim_prefix("edificio").split("_")
		if de[0] == str(GUARIDA) and de.size() > 1 and (not de[1].is_valid_int() or int(de[1]) < GUARIDAS[0] or int(de[1]) > GUARIDAS[1]):
			falla.call("%s.tscn: las guaridas van de edificio10_%d a edificio10_%d" % [clave, GUARIDAS[0], GUARIDAS[1]])
	var habia: Dictionary = e.escenas.duplicate()
	var r := {"variantes": 0, "guaridas": 0, "sedes": 0}
	for caso: Array in [[GUARIDA, range(GUARIDAS[0], GUARIDAS[1] + 1)], [SEDE, range(1, 11)]]:
		var general := "edificio%d" % caso[0]
		for modelo: int in caso[1]:
			e.escenas = habia.duplicate()
			e.escenas[general] = EJEMPLO
			for otra: int in caso[1]:
				e.escenas.erase("%s_%d" % [general, otra])
			e.olvidar_fichas()
			if e.ficha(caso[0], modelo).clave != general:
				falla.call("%s de modelo %d: sin escena propia no usa la de todas" % [general, modelo])
			e.escenas["%s_%d" % [general, modelo]] = EJEMPLO
			e.olvidar_fichas()
			for otra: int in caso[1]:
				if e.ficha(caso[0], otra).clave != ("%s_%d" % [general, otra] if otra == modelo else general):
					falla.call("%s de modelo %d se ve con %s" % [general, otra, e.ficha(caso[0], otra).clave])
			r.variantes += 1
	# y en la partida: cada una con la suya, y las guaridas sin color de ningún reino
	for caso: Array in [[GUARIDA, range(GUARIDAS[0], GUARIDAS[1] + 1)], [SEDE, range(1, 11)]]:
		for modelo: int in caso[1]:
			e.escenas["edificio%d_%d" % [caso[0], modelo]] = EJEMPLO
	e.olvidar_fichas()
	var de_fondo: bool = e.de_fondo
	e.de_fondo = false                   # acá no pasan cuadros: las que se leen de fondo no llegarían nunca
	p.sim.foto()
	e.foto(p.sim)
	e.de_fondo = de_fondo
	var f := p.sim.edificios()
	for i in range(0, f.size(), Simulacion.EDIFICIO_CAMPOS):
		var tipo := f[i + Simulacion.EDIFICIO_TIPO]
		if tipo not in [SEDE, GUARIDA] or f[i + Simulacion.EDIFICIO_EN_OBRA]:
			continue
		var n: Edificio3D = e._obras[f[i + Simulacion.EDIFICIO_ID]].nodo
		if n == null or n.modelo != f[i + Simulacion.EDIFICIO_MODELO]:
			falla.call("el edificio %d de modelo %d no se ve con su escena" % [tipo, f[i + Simulacion.EDIFICIO_MODELO]])
		elif tipo == GUARIDA and (f[i + Simulacion.EDIFICIO_REINO] or n.reino != 0):
			falla.call("una guarida lleva el color del reino %d" % n.reino)
		r["sedes" if tipo == SEDE else "guaridas"] += 1
	e.escenas = habia
	return r
