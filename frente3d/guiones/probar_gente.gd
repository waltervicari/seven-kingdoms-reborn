# La gente (gente.gd, arte/gente): que cada etnia y aspecto tenga su modelo, con todos los movimientos que se le van a pedir, dentro de lo que
# puede costar y con el color del reino a la vista; y que en una partida cada uno se vea como lo que es, sin que se le note a nadie un oficio
# que el 2D oculta. La llama comprobar3d.gd con --prueba=gente: --pasos=N, cuántos se juegan; --exige=..., qué tiene que haber pasado.
# GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

## Los que piden entidades3d.gd y gestos.gd
const MOVIMIENTOS := ["quieto", "quieto_2", "quieto_3", "caminar", "guardia", "guardia_2", "avanzar", "atacar_1", "atacar_2", "cubrirse", "golpeado", "ballesta", "morir"]
const DE_PELEA := ["atacar_3", "golpeado_2", "ballesta_2", "ballesta_3", "morir_2", "morir_3", "morir_4"]      # y además, los de las realistas (pelea3d.gd), con los "sigue" y los "_l"
const SE_REPITEN := ["quieto", "quieto_2", "quieto_3", "caminar", "guardia", "guardia_2", "avanzar"]
const TRIANGULOS := {"cerca": 3300, "lejos": 800}      # docs/ESTANDAR-VISUAL.md, «Límites»
const DE_PERSONA := {"cerca": 12000, "juego": 3200, "lejos": 900}      # las realistas (arte/personas): tres niveles, y la piel, la ropa y el pelo aparte. Los que se ven de cada uno
const EN_LA_MALLA := {"cerca": 15000, "juego": 4300, "lejos": 1400}      # con el pelo de las otras dos caras, que no se dibuja
const DE_SUS_TEXTURAS := {"piel": 2.8, "pelo": 0.8, "ropa": 3.5}      # MB, enteras, por cara; a la mitad, la cuarta parte
const CARAS := 3                     # cuántas personas distintas hay en cada etnia
const DEL_REINO := 0.10              # de lo que se ve de cada uno, qué parte lleva como mínimo el color del reino
const LADO := 1024
const MEGAS := 3.6                   # las cuatro texturas de una etnia

var p: Partida3D
var falla: Callable
var sangre := {"golpes": 0, "sin_golpe": 0, "charcos": 0, "manchados": 0, "sin_sangre": 0, "chispas": 0}


func _init(partida: Partida3D, avisa: Callable) -> void:
	p = partida
	falla = avisa


func correr() -> Dictionary:
	var r := {"modelos": _modelos()}
	_reglas()
	_a_quien_le_sale()
	_cuanta_sangre()
	_los_restos()
	r.partida = _partida(int(p.argumentos.get("pasos", "2000")))
	r.golpes_con_otro_cuerpo = _otro_cuerpo_en_medio_del_golpe()
	r.sangre = sangre
	return r


# ---------- los modelos

func _modelos() -> Dictionary:
	var g := p.entidades.gente
	var r := {"cuantos": 0, "megas": 0.0, "menos_reino": [1.0, ""], "pocos_de_frente": [], "mas_triangulos": {"cerca": 0, "lejos": 0}, "tardo_ms": 0.0}
	var desde := Time.get_ticks_usec()
	for m: String in MOVIMIENTOS:              # acá y no sólo en cada tropa, que al que le falta uno le da otro
		if not g._movimientos().clips.has(m):
			falla.call("movimientos.glb: falta " + m)
	for raza in range(1, Gente.ETNIAS.size()):
		var siluetas := {}
		for a in Gente.ASPECTOS.size():
			var quien := "%s, %s" % [Gente.ETNIAS[raza], Gente.ASPECTOS[a]]
			var t := g.tropa(raza, a)
			if t == null:
				falla.call(quien + ": no tiene modelo")
				continue
			r.cuantos += 1
			for m: String in MOVIMIENTOS:
				if not t.clips.has(m):
					falla.call("%s: no sabe %s" % [quien, m])
				elif t.clips[m][1] < 0.2 or t.clips[m][2] != (m in SE_REPITEN):
					falla.call("%s: %s dura %.2f s y %s" % [quien, m, t.clips[m][1], "se repite" if t.clips[m][2] else "no se repite"])
			var tiene_tiro: bool = Gente.TIRAN.has(raza)
			if a == 0 and (t.clips.ballesta == t.clips.atacar_2) == tiene_tiro:
				falla.call("%s: %s" % [quien, "tira, y no tiene con qué" if tiene_tiro else "no tira, y tiene con qué"])
			if Gente.realista(raza, a):
				_persona(t, quien, r)
				var faltan := DE_PELEA.duplicate()
				for uno in range(1, 4):
					for fin: String in ["", "_l"]:
						faltan.append("atacar_%d%s" % [uno, fin])
						faltan.append_array(range(1, 4).filter(func(h: int) -> bool: return h != uno).map(func(h: int) -> String: return "sigue_%d%d%s" % [uno, h, fin]))
				faltan = faltan.filter(func(m: String) -> bool: return not t.clips.has(m))
				if faltan:
					falla.call("%s: no sabe %s" % [quien, faltan])
				siluetas[hash(t._lejos.multimesh.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]) + a] = a
				continue
			for nivel: String in TRIANGULOS:
				var malla: Mesh = (t._cerca if nivel == "cerca" else t._lejos).multimesh.mesh
				var n: int = malla.surface_get_array_index_len(0) / 3
				r.mas_triangulos[nivel] = maxi(r.mas_triangulos[nivel], n)
				if nivel == "lejos":
					siluetas[hash(malla.surface_get_arrays(0)[Mesh.ARRAY_VERTEX])] = a
				if raza == 1 and a == 0:         # el primero que hubo: tiene 18 de más, y el límite salió de él
					continue
				if n > TRIANGULOS[nivel] or n < 100:
					falla.call("%s, de %s: %d triángulos; van de 100 a %d" % [quien, nivel, n, TRIANGULOS[nivel]])
		if siluetas.size() != Gente.ASPECTOS.size():
			falla.call("%s: hay aspectos con la misma forma; distintos: %s" % [Gente.ETNIAS[raza], siluetas.values().map(func(k: int) -> String: return Gente.ASPECTOS[k])])
	r.tardo_ms = (Time.get_ticks_usec() - desde) / 1000.0
	r.movimientos_mb = g._movimientos().huesos.get_data_size() / 1048576.0
	for raza in range(1, Gente.ETNIAS.size()):
		var material: ShaderMaterial = load(Gente.CARPETA + Gente.ETNIAS[raza] + ".tres")
		var megas := 0.0
		for que in ["color", "normal", "orm", "mascara"]:
			var i: Image = (material.get_shader_parameter("tex_" + que) as Texture2D).get_image()
			megas += i.get_data_size() / 1048576.0
			if not i.is_compressed() or not i.has_mipmaps() or i.get_width() > LADO or i.get_height() > LADO:
				falla.call("%s_%s: tiene que ir comprimida para la placa, con sus versiones chicas, y medir hasta %d" % [Gente.ETNIAS[raza], que, LADO])
		if megas > MEGAS:
			falla.call("%s: %.1f MB de texturas; entran %.1f" % [Gente.ETNIAS[raza], megas, MEGAS])
		r.megas += megas
		var mascara: Image = (material.get_shader_parameter("tex_mascara") as Texture2D).get_image()
		mascara.decompress()
		for a in Gente.ASPECTOS.size():
			if (raza == 1 and a == 0) or Gente.realista(raza, a):           # el soldado normando y las personas realistas tienen su propia textura
				continue
			var figura := g.tropa(raza, a)._lejos.multimesh.mesh
			var parte := _del_reino(figura, mascara, [0, 1, 2, 3])
			if _del_reino(figura, mascara, [0]) < DEL_REINO:      # se informa: de espaldas y de costado sí se ve
				r.pocos_de_frente.append(Gente.ETNIAS[raza] + ", " + Gente.ASPECTOS[a])
			if parte < r.menos_reino[0]:
				r.menos_reino = [snappedf(parte, 0.001), Gente.ETNIAS[raza] + ", " + Gente.ASPECTOS[a]]
			if parte < DEL_REINO:
				falla.call("%s, %s: el color del reino ocupa el %d %%, y va por lo menos el %d %%" % [Gente.ETNIAS[raza], Gente.ASPECTOS[a], roundi(parte * 100), roundi(DEL_REINO * 100)])
	return r


# Una persona realista: que cada nivel tenga lo suyo, que ninguna superficie quede sin textura, y el color del reino
func _persona(t: Tropa, quien: String, r: Dictionary) -> void:
	r.personas = r.get("personas", 0) + 1
	var caras := t._tallas.size()
	if caras != CARAS:
		falla.call("%s: trae %d caras y van %d" % [quien, caras, CARAS])
	var hubo := PackedInt32Array([0, 0, 0])
	for id in range(1, 61):                  # que los que nacen seguidos no salgan iguales, y que estén las tres
		var c := t.cara_de(fmod(id * 0.61803, 1.0))
		hubo[c] += 1
		if caras > 1 and c == t.cara_de(fmod((id + 1) * 0.61803, 1.0)) and c == t.cara_de(fmod((id + 2) * 0.61803, 1.0)):
			falla.call("%s: del %d al %d tienen la misma cara" % [quien, id, id + 2])
	if caras > 1 and Array(hubo).min() < 10:
		falla.call("%s: entre sesenta, las caras salen %s veces" % [quien, hubo])
	var mallas := {"cerca": t._cerca, "juego": t._juego, "lejos": t._lejos}
	for nivel: String in DE_PERSONA:
		var malla: ArrayMesh = mallas[nivel].multimesh.mesh
		var n := 0
		var de_uno := PackedInt32Array([0, 0, 0])      # los que se ven de cada cara
		for s in malla.get_surface_count():
			n += malla.surface_get_array_index_len(s) / 3
			var arreglos := malla.surface_get_arrays(s)
			var clases: PackedVector2Array = arreglos[Mesh.ARRAY_TEX_UV2]
			var indices: PackedInt32Array = arreglos[Mesh.ARRAY_INDEX]
			for i in range(0, indices.size(), 3):
				var de := roundi(clases[indices[i]].x * 8.0) - 9
				for c in 3:
					de_uno[c] += int(de < 0 or de == c)
			if caras > 1 and not String(malla.surface_get_name(s)).begins_with("pelo") and not (malla.surface_get_format(s) & Mesh.ARRAY_FORMAT_CUSTOM2 and malla.surface_get_format(s) & Mesh.ARRAY_FORMAT_CUSTOM3):
				falla.call("%s, de %s: %s no sabe dónde va en las otras caras" % [quien, nivel, malla.surface_get_name(s)])
			var m := malla.surface_get_material(s) as ShaderMaterial
			var clase: String = malla.surface_get_name(s).rstrip("0123456789")
			var megas := 0.0
			for que in ["color", "normal", "orm"]:
				var x: Texture2D = m.get_shader_parameter("tex_" + que) if m else null
				if x == null:
					if clase != "pelo" or que != "orm":
						falla.call("%s, de %s: %s no tiene %s" % [quien, nivel, malla.surface_get_name(s), que])
					continue
				var i := x.get_image()
				megas += i.get_data_size() / 1048576.0
				if not i.is_compressed() or not i.has_mipmaps():
					falla.call("%s: %s tiene que ir comprimida para la placa, con sus versiones chicas" % [quien, x.resource_path])
			if megas > DE_SUS_TEXTURAS.get(clase, DE_SUS_TEXTURAS.ropa) * (caras if clase in ["piel", "pelo"] else 1):
				falla.call("%s: %.1f MB de texturas en %s" % [quien, megas, malla.surface_get_name(s)])
			if nivel == "lejos" and clase not in ["piel", "pelo"]:
				var orm := (m.get_shader_parameter("tex_orm") as Texture2D).get_image()
				orm.decompress()
				var parte := _del_reino(malla, orm, [0, 1, 2, 3], s, 3)
				if parte < DEL_REINO:
					falla.call("%s: el color del reino ocupa el %d %% de la ropa, y va por lo menos el %d %%" % [quien, roundi(parte * 100), roundi(DEL_REINO * 100)])
		var peor: int = Array(de_uno).max()
		r.mas_triangulos["persona, " + nivel] = maxi(r.mas_triangulos.get("persona, " + nivel, 0), peor)
		if peor > DE_PERSONA[nivel] or n > EN_LA_MALLA[nivel] or n < 100:
			falla.call("%s, de %s: se ven %d triángulos de los %d de la malla; van hasta %d y %d" % [quien, nivel, peor, n, DE_PERSONA[nivel], EN_LA_MALLA[nivel]])


# Qué parte de la figura vista desde la cámara de juego es del color del reino. No cuenta qué tapa a qué: alcanza para comparar
func _del_reino(malla: Mesh, mascara: Image, desde: Array, superficie := 0, canal := 0) -> float:
	var a := malla.surface_get_arrays(superficie)
	var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var n: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
	var uv: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]
	var indices: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	var suyo := 0.0
	var todo := 0.0
	var mira := Vector3(0, sin(deg_to_rad(50.0)), cos(deg_to_rad(50.0)))
	for i in range(0, indices.size(), 3):
		var j := [indices[i], indices[i + 1], indices[i + 2]]
		var medio := (v[j[0]] + v[j[1]] + v[j[2]]) / 3.0
		if absf(medio.x) > 0.5:                # lo que lleva en las manos se modela a un costado, en sus propios ejes
			continue
		var cuanto := (v[j[1]] - v[j[0]]).cross(v[j[2]] - v[j[0]]).length() * 0.5
		var ve := 0.0
		for giro: int in desde:                # 0 de frente, 2 de espaldas, 1 y 3 de los costados
			ve += maxf((n[j[0]] + n[j[1]] + n[j[2]]).normalized().dot(mira.rotated(Vector3.UP, giro * PI / 2.0)), 0.0)
		for q: Vector3 in [Vector3(0.6, 0.2, 0.2), Vector3(0.2, 0.6, 0.2), Vector3(0.2, 0.2, 0.6)]:
			var donde := uv[j[0]] * q.x + uv[j[1]] * q.y + uv[j[2]] * q.z
			var c := mascara.get_pixel(clampi(int(donde.x * mascara.get_width()), 0, mascara.get_width() - 1), clampi(int(donde.y * mascara.get_height()), 0, mascara.get_height() - 1))
			suyo += cuanto * ve * c[canal]
			todo += cuanto * ve
	return suyo / todo


# ---------- quién se ve como qué

# Escrito aparte de Gente.aspecto, para que se controlen uno al otro
static func le_toca(rango: int, oficio: int) -> String:
	if rango == 2:
		return "rey"
	if rango == 1:
		return "general"
	return {1: "constructor", 2: "soldado", 3: "minero", 4: "obrero", 5: "cientifico"}.get(oficio, "aldeano")


func _reglas() -> void:
	var u := PackedInt32Array()
	u.resize(Simulacion.UNIDAD_CAMPOS * 2)
	var f := Simulacion.UNIDAD_CAMPOS          # no en la primera fila, para notar si alguien se olvida de sumarla
	for rango in 3:
		for oficio in 7:
			for espia in 2:
				u[f + Simulacion.UNIDAD_RANGO] = rango
				u[f + Simulacion.UNIDAD_OFICIO] = oficio
				u[f + Simulacion.UNIDAD_ESPIA] = espia
				var es := Gente.ASPECTOS[Gente.aspecto(u, f)]
				if es != le_toca(rango, oficio):
					falla.call("rango %d, oficio %d, espía %d: se ve como %s" % [rango, oficio, espia, es])
	u[f + Simulacion.UNIDAD_RANGO] = 0
	u[f + Simulacion.UNIDAD_OFICIO] = 6         # si algún día la foto lo dejara pasar, igual no se tiene que ver
	u[f + Simulacion.UNIDAD_ESPIA] = 0
	if Gente.ASPECTOS[Gente.aspecto(u, f)] != "aldeano":
		falla.call("quien se entrenó para espiar no se ve como un aldeano")


func _partida(pasos: int) -> Dictionary:
	var e := p.entidades
	var visto := {"aspectos": {}, "etnias": {}, "ajenos_callados": 0, "ajenos": 0, "cambios": 0, "caidos": 0, "espias": 0, "tropas": 0}
	var vidas := {}                            # id -> la de la foto anterior
	var era := {}                              # id -> [qué era, si se estaba muriendo]
	for k in pasos:
		if not p.sigue:
			break
		p.sigue = p.sim.paso()
		p.pasos += 1
		p.sim.foto()
		e.foto(p.sim)
		if k % 5 == 0:
			e.dibujar(1.0, 1.0 / 12.0, 1.0, p.camara, p.camara.centro(), 300.0)
		vidas = _sangre(vidas, k % 5 == 0)
		if k % 250 == 249:                     # se apaga y se prende en plena partida
			Tropa.con_sangre = not Tropa.con_sangre
			e.dibujar(1.0, 1.0 / 12.0, 1.0, p.camara, p.camara.centro(), 300.0)
			e.sangre.ultimos.clear()
			_sangre(vidas, true)
		var hay_persona: bool = p.sim.estado().jugador > 0
		var u := p.sim.unidades()
		for f in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
			if char(u[f + Simulacion.UNIDAD_CLASE]) != "H":
				continue
			var id := u[f + Simulacion.UNIDAD_ID]
			var s: Entidades3D.Ser = e._seres[id]
			var oficio := u[f + Simulacion.UNIDAD_OFICIO]
			var toca := le_toca(u[f + Simulacion.UNIDAD_RANGO], oficio)
			var muere := u[f + Simulacion.UNIDAD_ACCION] == Entidades3D.MUERE
			if muere and era.has(id):          # el que cae, cae como estaba
				toca = era[id][0]
				visto.caidos += int(not era[id][1])
			var raza := u[f + Simulacion.UNIDAD_RAZA]
			if s.tropa == null or s.tropa != e.gente.tropas.get(raza * 100 + Gente.ASPECTOS.find(toca)):
				falla.call("paso %d: %s de raza %d se ve como %s" % [p.pasos, toca, raza, s.tropa.name if s.tropa else "un peón gris"])
			if hay_persona and not u[f + Simulacion.UNIDAD_PROPIA] and u[f + Simulacion.UNIDAD_RANGO] == 0:
				visto.ajenos += 1
				if oficio not in [0, 2] or u[f + Simulacion.UNIDAD_ESPIA]:
					falla.call("paso %d: de una unidad ajena se sabe el oficio %d (espía: %d)" % [p.pasos, oficio, u[f + Simulacion.UNIDAD_ESPIA]])
				if oficio != 2:
					visto.ajenos_callados += 1
					if toca != "aldeano":
						falla.call("paso %d: a una unidad ajena se le nota que es %s" % [p.pasos, toca])
			if era.has(id) and era[id][0] != toca:
				visto.cambios += 1
			era[id] = [toca, muere]
			visto.aspectos[toca] = visto.aspectos.get(toca, 0) + 1
			visto.espias += u[f + Simulacion.UNIDAD_ESPIA]      # propios, y se ven como lo que fingen ser
			visto.etnias[Gente.ETNIAS[raza]] = true
	Tropa.con_sangre = true
	sangre.charcos = e.sangre.charcos
	visto.tropas = e.gente.todas().filter(func(t: Tropa) -> bool: return t.cuantos > 0).size()
	for que in p.argumentos.get("exige", "").split(",", false):      # si no pasó, no se probó nada
		if sangre.has(que) and sangre[que]:
			continue
		if not (visto.aspectos.has(que) if que in Gente.ASPECTOS else visto.get(que)):
			falla.call("en %d pasos no se vio: %s" % [pasos, que])
	visto.etnias = visto.etnias.size()
	return visto


# ---------- la sangre: sangre3d.gd

# De la foto que se acaba de leer: que haya sangrado sólo quien debe, y con la sangre apagada, nadie ni nada. Devuelve la vida de cada uno
func _sangre(vidas: Dictionary, dibujado: bool) -> Dictionary:
	var e := p.entidades
	var s := e.sangre
	var ahora := {}
	var u := p.sim.unidades()
	for f in range(0, u.size(), Simulacion.UNIDAD_CAMPOS):
		var id := u[f + Simulacion.UNIDAD_ID]
		var clase := char(u[f + Simulacion.UNIDAD_CLASE])
		ahora[id] = u[f + Simulacion.UNIDAD_VIDA]
		var pierde: bool = vidas.has(id) and vidas[id] > ahora[id]
		if id in s.ultimos:
			sangre.golpes += 1
			if not pierde or clase not in ["H", "M"]:
				falla.call("paso %d: sangra una unidad de clase %s que %s" % [p.pasos, clase, "perdió vida" if pierde else "no perdió vida"])
		elif pierde and clase == "H" and Tropa.con_sangre:
			sangre.sin_golpe += 1
	if s.tapa(-1):
		falla.call("tapa unas chispas que no son de nadie")
	if dibujado:
		var con := 0
		for t in e.gente.todas():
			for i in t.cuantos if t.con_heridas else 0:
				con += int(fposmod(t._datos[i * Tropa.POR_UNO + 19], 1.0) > 0.0)      # la parte entera es la sacudida
		sangre.manchados = maxi(sangre.manchados, con)
		if not Tropa.con_sangre and (con or s.visible or s._manchas or s._en_el_aire or s.ultimos):
			falla.call("paso %d, con la sangre apagada: %d con heridas, %d manchas en el suelo" % [p.pasos, con, s._manchas.size()])
		var chispas: int = e.tiros._chispas.get_meta("cuantos")
		if not Tropa.con_sangre:
			sangre.sin_sangre += 1
			sangre.chispas += chispas
	return ahora


# Al que coronan, toma un oficio o encabeza una rebelión en medio de un golpe le cambia el cuerpo, y el nuevo puede no saber ese golpe. De cada cuerpo a cada otro de su
# etnia, a la mitad de todo lo que hace en una pelea, y después sigue pegando, tira, espera o cae. Va también el soldado de antes de las realistas, que sabe mucho menos
func _otro_cuerpo_en_medio_del_golpe() -> int:
	var e := p.entidades
	var g := e.gente
	var u := PackedInt32Array()
	u.resize(Simulacion.UNIDAD_CAMPOS)
	var cuantos := 0
	var no_lo_sabe := 0
	var ya := {}                               # lo que se dijo, una vez
	for t in g.todas():
		t.cuantos = 0
	for raza in range(1, Gente.ETNIAS.size()):
		var cuerpos: Array[Tropa] = []
		for a in Gente.ASPECTOS.size():
			cuerpos.append(g.tropa(raza, a))
		var habia := g.tropas.has(raza * 100 + 10000)
		cuerpos.append(g.tropa(raza, 0, true))
		for de in cuerpos:
			for a in cuerpos:
				if de == null or a == null or de == a:
					continue
				var pelea: bool = de.clips.has("sigue_12")
				for clip: String in de.clips:
					if clip.get_slice("_", 0) not in (["atacar", "sigue", "cubrirse", "golpeado", "guardia"] if pelea else ["atacar"]):
						continue
					for sigue: String in ["pega", "tira", "espera", "cae"]:
						var ataque: int = range(3).find_custom(func(k: int) -> bool: return Gente.tira(raza, k) == (sigue == "tira"))
						if ataque < 0:
							continue
						var s := Entidades3D.Ser.new()
						s.id = -7
						s.azar = 0.3
						s.clase = 72
						s.raza = raza
						s.gesto = Gestos.new(s.azar)
						s.numero = 16 * cuantos      # los dos golpes de los que no tienen Lucha
						s.accion = Entidades3D.ATACA
						s.cuadro = 4
						s.cuadros = 7
						s.golpe = 3
						s.tropa = de
						if pelea:
							s.lucha = Pelea3D.Lucha.new()
							s.lucha.que = Pelea3D.ATACA
							s.lucha.clip = clip
							s.lucha.t1 = 0.2
							s.lucha.cae = Pelea3D.A_SU_DERECHA
						e._poner_soldado(s, Vector3(0, 1, 0), 0.5, 0.03, 0.0)
						if pelea and s.clip != clip:
							falla.call("%s: iba a hacer %s y hace %s" % [de.name, clip, s.clip])
						no_lo_sabe += int(not a.clips.has(s.clip))
						var hacia := s.clip
						e._cambiar_de_cuerpo(s, a)
						s.ataque = ataque
						s.cuadro = 5
						s.golpe = 4
						if sigue == "espera":
							s.accion = Entidades3D.QUIETA
							s.golpe = 0
							s.parada = 1
						elif sigue == "cae":         # le dan, y ahí se muere
							e.pelea.le_dieron(s, Vector2.RIGHT, 0.0)
							s.accion = Entidades3D.MUERE
							s.golpe = 0
							s.cuadro = 1
						else:
							e.pelea.paso(s, u, 0)
						var hay := a.cuantos
						e._poner_soldado(s, Vector3(0, 1, 0), 0.5, 0.03, 0.0)
						var l := s.lucha
						if a.cuantos != hay + 1 or not a.clips.has(s.clip) or l and (l.clip and not a.clips.has(l.clip) or l.cae and not a.clips.has(l.cae)):
							var que := "%s pasa a %s en medio de %s" % [de.name, a.name, hacia]
							if not ya.has(que):
								ya[que] = true
								falla.call("%s, y al que %s no se lo dibuja: le queda %s" % [que, sigue, s.clip])
						elif sigue == "cae" and not e.tendido(s).is_finite():
							falla.call("%s: no se sabe dónde quedó tendido" % a.name)
						cuantos += 1
						de.cuantos = 0
						a.cuantos = 0
		if not habia:                          # la partida que sigue no la usa
			var vieja: Tropa = g.tropas[raza * 100 + 10000]
			g.tropas.erase(raza * 100 + 10000)
			if vieja:
				vieja.free()
	e.asoma.erase(-7)
	if no_lo_sabe == 0:
		falla.call("de %d cambios de cuerpo en medio de un golpe, ninguno fue a uno que no lo supiera: no se probó nada" % cuantos)
	return cuantos


# Uno que está quieto y uno que le pega, o un tiro: quién sangra y quién no. [clase, tipo, qué lo lastima, si tiene que sangrar]
func _a_quien_le_sale() -> void:
	for caso: Array in [["H", 3, "golpe", true], ["H", 3, "nada", false], ["H", 3, "de los suyos", false], ["H", 3, "mira a otro lado", false], ["H", 3, "lejos", false], ["H", 3, "flecha", true],
			["H", 3, "piedra", true], ["H", 3, "llama", false], ["H", 3, "fuego", false], ["H", 3, "sin perder vida", false], ["H", 3, "salteada", false], ["M", 26, "golpe", true], ["M", 25, "golpe", false],
			["M", 30, "golpe", false], ["M", 36, "flecha", false], ["G", 21, "golpe", false], ["W", 9, "golpe", false], ["S", 16, "piedra", false], ["C", 8, "golpe", false]]:
		var s := Sangre3D.new()
		s.mapa = p.mapa
		var u := PackedInt32Array()
		u.resize(2 * Simulacion.UNIDAD_CAMPOS)
		var tiros := PackedInt32Array()
		var el := Entidades3D.Ser.new()
		var otro := Entidades3D.Ser.new()
		el.clase = caso[0].unicode_at(0)
		el.tipo = caso[1]
		otro.clase = 72
		otro.fila = Simulacion.UNIDAD_CAMPOS
		otro.ahora = Vector2(-1, 0) if caso[2] != "lejos" else Vector2(-3, 0)
		otro.rumbo_ahora = PI / 2.0 if caso[2] != "mira a otro lado" else -PI / 2.0      # el modelo mira a +Z
		u[Simulacion.UNIDAD_REINO] = 1
		u[otro.fila + Simulacion.UNIDAD_REINO] = 1 if caso[2] == "de los suyos" else 2
		s.cambio_la_vida(el, 100, 100)
		s.cambio_la_vida(el, 100 if caso[2] == "sin perder vida" else 97, 100)
		if caso[2] in ["flecha", "piedra", "llama", "fuego"]:
			tiros.resize(Simulacion.PROYECTIL_CAMPOS)
			tiros[Simulacion.PROYECTIL_ACCION] = Tiros3D.MUERE
			tiros[Simulacion.PROYECTIL_REINO] = 2
			tiros[Simulacion.PROYECTIL_CLASE] = "F".unicode_at(0) if caso[2] == "llama" else "S".unicode_at(0)
			tiros[Simulacion.PROYECTIL_SPRITE] = {"flecha": 10, "piedra": 28, "llama": 41, "fuego": 52}[caso[2]]
			tiros[Simulacion.PROYECTIL_BLANCO_X] = int(Mapa3D.MITAD) * 32 - 16
			tiros[Simulacion.PROYECTIL_BLANCO_Y] = int(Mapa3D.MITAD) * 32 - 16
			tiros[Simulacion.PROYECTIL_ORIGEN_X] = int(Mapa3D.MITAD - 5) * 32 - 16
			tiros[Simulacion.PROYECTIL_ORIGEN_Y] = int(Mapa3D.MITAD) * 32 - 16
		elif caso[2] != "nada":
			s.pego(otro)
		s.foto(u, tiros, PackedInt32Array(), caso[2] == "salteada")
		if (s.ultimos.size() > 0) != caso[3]:
			falla.call("sangre, clase %s, tipo %d, %s: %s" % [caso[0], caso[1], caso[2], "no sangra" if caso[3] else "sangra"])
		elif caso[3] and s._esperan[0].va.x < 0.9:
			falla.call("sangre, %s: empuja para %s" % [caso[2], s._esperan[0].va])
		if not s.is_inside_tree():
			s._suelo.free()
			s._gotas.free()
		s.free()


# Lo que cae tiene con qué pudrirse, cada cosa a su manera; no hay más de los que dice cada nivel, los que sobran se apuran sin desaparecer de golpe, y se van todos
func _los_restos() -> void:
	var habia := Nivel3D.actual
	var de := []
	for raza in range(1, 11):
		for aspecto in Gente.ASPECTOS.size():
			de.append(p.entidades.gente.tropa(raza, aspecto))
	for tipo: int in [8, 9, 10, 11, 12, 13, 44] + range(25, 38):
		de.append(p.entidades.unidades.tropa(tipo))
	de = de.filter(func(t: Tropa) -> bool: return t != null)
	for n in 4:
		Nivel3D.poner(n)
		var r := Restos3D.new()
		r.mapa = p.mapa
		p.add_child(r)
		r.preparar(de)
		for t: Tropa in de:
			var g: Restos3D.Grupo = r._grupos[t]
			if g.huesos.is_empty() != (g.familia != Restos3D.CARNE):
				falla.call("restos de %s: %s" % [t.name, "le falta su esqueleto (arte/restos)" if g.huesos.is_empty() else "le sobran huesos"])
		var fila := PackedFloat32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 1, 1, 1, 0.5, 0, 0, 0, 0])
		var tope: int = Nivel3D.de("restos_cuerpos")
		for k in tope + 30:
			r.recibir(k, de[k % de.size()], fila.duplicate(), 0.0)
		r.dibujar(0.1, Vector2.ZERO, 10.0, 60.0)
		if r.lista.size() != tope + 30 or r.lista.filter(func(u: Restos3D.Uno) -> bool: return u.apuro > 0.0).size() < 30:
			falla.call("restos, en la %s: de %d quedan %d, y no se apuran los más viejos" % [Nivel3D.NOMBRES[n], tope + 30, r.lista.size()])
		r.dibujar(r.dura / Restos3D.APURO, Vector2.ZERO, 10.0, 60.0)
		if r.lista.size() > tope:
			falla.call("restos, en la %s: quedan %d; entran %d" % [Nivel3D.NOMBRES[n], r.lista.size(), tope])
		for k in 5000 if n == 3 else 0:
			r.recibir(k, de[0], fila.duplicate(), 0.0)
		r.dibujar(0.1, Vector2.ZERO, 10.0, 60.0)
		if r.lista.size() > tope * 2:
			falla.call("restos: una matanza deja %d cuerpos" % r.lista.size())
		r.dibujar(r.dura + 1.0, Vector2.ZERO, 10.0, 60.0)
		r.dibujar(1.0, Vector2.ZERO, 10.0, 60.0)
		if r.lista or r.find_children("*", "MultiMeshInstance3D", false, false).any(func(m: Node3D) -> bool: return m.visible):
			falla.call("restos, en la %s: a los %d segundos queda algo" % [Nivel3D.NOMBRES[n], r.dura])
		r.free()
	Nivel3D.poner(habia)


# En una batalla enorme no hay más que lo que dice cada nivel de calidad, y se va sola. En el agua, nada
func _cuanta_sangre() -> void:
	var habia := Nivel3D.actual
	var seco := Vector2.INF
	var mojado := Vector2.INF
	for i in 40000:
		var q := Vector2(i % 200 - 99.5, i / 200 - 99.5)
		if p.mapa.altura(q.x, q.y) > 0.1:
			seco = q
		elif p.mapa.altura(q.x, q.y) < Mapa3D.AGUA - 0.1:
			mojado = q
	for n in 4:
		Nivel3D.poner(n)
		var s := Sangre3D.new()
		s.mapa = p.mapa
		p.add_child(s)
		var el := Entidades3D.Ser.new()
		el.clase = 72
		el.visto_en = seco
		for k in 600:
			el.goteo = -1000.0
			s._salpicar({"ser": el, "va": Vector2.RIGHT, "fuerza": 0.5, "en": 0.0, "numero": k})
		s.dibujar(1.0, 0.1, seco, 10.0)
		var van := [s._suelo.multimesh.visible_instance_count, s._gotas.multimesh.visible_instance_count, int(s._en_el_aire[0].fila[19])]
		if van != [Nivel3D.de("sangre_suelo"), Nivel3D.de("sangre_vuela"), Nivel3D.de("sangre_gotas")]:
			falla.call("sangre, en la %s: manchas, golpes y gotas, %s" % [Nivel3D.NOMBRES[n], van])
		s.dibujar(1.0, 40.0, seco, 10.0)
		if s._suelo.visible or s._gotas.visible:
			falla.call("a los 40 segundos queda sangre")
		if mojado != Vector2.INF:
			el.visto_en = mojado
			el.goteo = -1000.0
			s._salpicar({"ser": el, "va": Vector2.RIGHT, "fuerza": 0.5, "en": 0.0, "numero": 1})
			if s._manchas:
				falla.call("queda sangre sobre el agua")
		s.free()
	Nivel3D.poner(habia)
