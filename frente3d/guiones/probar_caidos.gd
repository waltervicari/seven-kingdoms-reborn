# Los cuerpos y la sangre del suelo se guardan con la partida (caidos3d.gd): al cargarla están donde estaban, igual de podridos, y el que todavía caía ya está tendido.
# Si en el medio la partida siguió en el 2D, todo es más viejo. Lo mismo el suelo mojado, y la tormenta, que a la vuelta ya oscurece el cielo.
# Con el archivo dañado, de otra partida o sin él, el suelo empieza limpio y la partida se abre igual. La corre probar_unidades.gd. GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

var p: Partida3D
var falla: Callable


func _init(partida: Partida3D, avisa: Callable) -> void:
	p = partida
	falla = avisa


func _comprobar(bien: bool, que: String) -> void:
	if not bien:
		falla.call(que)


func correr() -> Dictionary:
	var ruta := OS.get_user_data_dir().path_join("caidos-%d.SAV" % OS.get_process_id())
	var donde := _seco()
	p.entidades.restos.olvidar()
	p.entidades._cuerpos.clear()
	p.entidades.sangre._manchas.clear()
	var quienes := [p.entidades.gente.tropa(1, 0), p.entidades.gente.tropa(4, 0), p.entidades.unidades.tropa(8)]
	for k in 3:                              # tres ya quietos, uno a punto de irse
		var t: Tropa = quienes[k]
		t.cuantos = 0
		t.poner(0, Transform3D(Basis(Vector3.UP, 1.0 + k), Vector3(donde.x + k, p.mapa.altura(donde.x + k, donde.y), donde.y)), "morir", 99.0, Color(0.8, 0.1, 0.1), 0.3, "", 0.0, 0.0, 0.5)
		p.entidades.restos.recibir(900001 + k, t, t.ultima_fila(), [2.0, 0.4 * p.entidades.restos.dura, 0.95 * p.entidades.restos.dura][k])
	var s := Entidades3D.Ser.new()           # y uno que recién empieza a caer
	s.id = 900010
	s.clase = 72
	s.tipo = 1
	s.raza = 1
	s.movil = 76
	s.tropa = quienes[0]
	s.gesto = Gestos.new(0.4)
	s.color = Color.RED
	s.ahora = donde + Vector2(0, 2)
	s.visto_en = s.ahora
	s.accion = Entidades3D.MUERE
	s.falta = 1.0
	s.sangro = true
	p.entidades._cuerpos.append(s)
	var arma := Entidades3D.Ser.new()        # y una máquina de guerra, que no tiene gestos
	arma.id = 900011
	arma.clase = 87
	arma.tipo = Unidades.NOMBRES.find_key("catapulta")
	arma.movil = 76
	arma.tropa = p.entidades.unidades.tropa(arma.tipo)
	arma.ahora = donde + Vector2(2, 2)
	arma.visto_en = arma.ahora
	arma.accion = Entidades3D.MUERE
	p.entidades._cuerpos.append(arma)
	p.entidades.sangre.reloj = 40.0
	_que_no_llueva()
	p.entidades.sangre._manchar(donde, Vector2.DOWN, 0.9, Sangre3D.COLOR_DE[72], 0.5, 20.0, 1.0, 0.0)
	var eran := _como_estan()
	_comprobar(eran.size() == 3 and p.entidades.sangre._manchas.size() == 1, "no se armó la prueba de los caídos: %s" % [eran])
	_comprobar(p.guardar(ruta, true) and FileAccess.file_exists(Caidos3D.archivo_de(ruta)), "no guardó los caídos")
	var bytes := FileAccess.get_file_as_bytes(Caidos3D.archivo_de(ruta))
	_comprobar(p.empezar({"partida": ruta}, 0), "no se pudo cargar")
	var son := _como_estan()
	for id: int in eran:
		_comprobar(son.has(id) and _parecidos(eran[id], son[id]), "al cargar, el cuerpo %d cambió: era %s y es %s" % [id, eran[id], son.get(id)])
	var tendido := p.entidades.restos.lista.filter(func(u: Restos3D.Uno) -> bool: return u.id == s.id)
	_comprobar(tendido.size() == 1 and tendido[0].lugar.distance_to(donde + Vector2(0, 2)) < 0.5, "el que estaba cayendo no quedó tendido")
	_comprobar(p.entidades.restos.lista.any(func(u: Restos3D.Uno) -> bool: return u.id == arma.id), "la catapulta que caía no quedó")
	var m := p.entidades.sangre._manchas
	_comprobar(m.size() == 1 and absf(m[0].hasta - p.entidades.sangre.reloj - 20.0) < 0.1 and Vector2(m[0].fila[3], m[0].fila[11]).distance_to(donde) < 0.01, "la sangre del suelo no volvió igual")
	p.entidades.dibujar(1.0, 0.1, 1.0, p.camara, Vector3(donde.x, 0, donde.y), 20.0)      # que se pueda dibujar, y que no se vayan
	_comprobar(p.entidades.restos.lista.size() == 5, "después de un cuadro quedan %d cuerpos de 5" % p.entidades.restos.lista.size())
	_mas_viejos(ruta, eran)
	_el_clima(ruta)
	var malos := {"cortado": bytes.slice(0, bytes.size() - 9), "vacío": PackedByteArray(), "con basura": bytes.slice(0, 80) + PackedByteArray([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15]), "de otra partida": bytes.duplicate()}
	malos["de otra partida"][12] ^= 1
	for cual: String in malos:
		var f := FileAccess.open(Caidos3D.archivo_de(ruta), FileAccess.WRITE)
		f.store_buffer(malos[cual])
		f.close()
		_comprobar(p.empezar({"partida": ruta}, 0) and p.entidades.restos.lista.is_empty(), "con el archivo %s no se abre la partida, o usa lo que dice" % cual)
	_que_no_llueva()
	_comprobar(p.guardar(ruta, true) and not FileAccess.file_exists(Caidos3D.archivo_de(ruta)), "sin ningún caído, deja el archivo de antes")
	for a in [ruta, Mapa3D.campo_de(ruta), Caidos3D.archivo_de(ruta)]:
		DirAccess.remove_absolute(a)
	return {"cuerpos": eran.size() + 2, "bytes": bytes.size()}


func _que_no_llueva() -> void:
	p.interfaz.lluvia.fuerza = 0.0
	p.interfaz.lluvia._mojar(0.0)
	p.entidades.cielo.trueno._tormenta = 0
	p.entidades.cielo.trueno._nublado = 0.0


# La vista clásica: pasaron 10 segundos desde que se anotó. Y uno de otra vuelta, más nuevo que la partida, no se usa
func _mas_viejos(ruta: String, eran: Dictionary) -> void:
	var dura := p.entidades.restos.dura
	var que := Caidos3D._leer(Caidos3D.archivo_de(ruta), ruta)
	var ahora: int = que.cuadro
	que.cuadro = ahora - 240
	que.ritmo = 24.0
	Caidos3D._escribir(ruta, que)
	p.empezar({"partida": ruta}, 0)
	var son := _como_estan()
	for id: int in eran:
		var toca: float = eran[id][2] + 10.0 / dura
		_comprobar(absf(son[id][2] - toca) < 0.005 if son.has(id) else toca >= 0.995, "10 segundos después, el cuerpo %d va por %s y no por %f" % [id, son.get(id, [0, 0, "ninguna parte"])[2], toca])
	var m := p.entidades.sangre._manchas
	_comprobar(m.size() == 1 and absf(m[0].hasta - p.entidades.sangre.reloj - 10.0) < 0.1, "10 segundos después, a la sangre le queda lo mismo")
	que.cuadro = ahora - int(dura * 24.0) - 24
	Caidos3D._escribir(ruta, que)
	p.empezar({"partida": ruta}, 0)
	_comprobar(p.entidades.restos.lista.is_empty() and p.entidades._cuerpos.is_empty() and p.entidades.sangre._manchas.is_empty(), "queda alguno al que ya se le pasó la hora")
	que.cuadro = ahora + 10
	Caidos3D._escribir(ruta, que)
	p.empezar({"partida": ruta}, 0)
	_comprobar(p.entidades.restos.lista.is_empty(), "pone los cuerpos de una más nueva que la partida")


# Guardada recién parada la lluvia, sin ningún caído. En pausa y de cualquier otra forma: se mira apenas carga
func _el_clima(ruta: String) -> void:
	var l := p.interfaz.lluvia
	_comprobar(p.sim.estado().lluvia == 0, "en la partida de esta prueba tiene que estar seco")
	l._mojar(0.75)
	p.entidades.cielo.trueno._nublado = 0.6
	var antes := [l.mojado, p.entidades.paso_visto(), p.sim.estado().cuadro, l._a_mano]
	var guardo := p.guardar(ruta, true)
	var hay := Caidos3D._leer(Caidos3D.archivo_de(ruta), ruta)
	var cargo := p.empezar({"partida": ruta}, 0)
	if not is_equal_approx(l.mojado, 0.75):
		falla.call("DETALLE antes %s guardo %s clima %s cuadro %s cargo %s paso %d cuadro %d lluvia %s error «%s» archivo %s" % [antes, guardo, hay.get("clima"), hay.get("cuadro"), cargo, p.entidades.paso_visto(), p.sim.estado().cuadro, p.sim.estado().lluvia, p.sim.error(), p.archivo])
	_comprobar(is_equal_approx(l.mojado, 0.75) and l.fuerza == 0.0 and is_equal_approx(p.entidades.cielo.trueno._nublado, 0.6), "recién parada la lluvia, carga con %f de mojado y %f de tormenta" % [l.mojado, p.entidades.cielo.trueno._nublado])
	var que := Caidos3D._leer(Caidos3D.archivo_de(ruta), ruta)
	que.cuadro -= int(Partida3D.NORMAL * 5.0)
	Caidos3D._escribir(ruta, que)
	p.empezar({"partida": ruta}, 0)
	_comprobar(absf(l.mojado - 0.75 + 5.0 / Lluvia3D.SE_SECA) < 0.001 and p.entidades.cielo.trueno._nublado == 0.0, "5 segundos después, no se secó lo que tenía: %f" % l.mojado)
	for campo in ["clima", "cuadro", "ritmo"]:      # como los de antes
		que.erase(campo)
	Caidos3D._escribir(ruta, que)
	_comprobar(p.empezar({"partida": ruta}, 0) and l.mojado == 0.0 and p.entidades.cielo.trueno._nublado == 0.0, "un archivo de antes no carga, o moja")
	l._mojar(0.75)
	p.guardar(ruta, true)
	Caidos3D.borrar(ruta)
	p.empezar({"partida": ruta}, 0)
	_comprobar(l.mojado == 0.0, "sin archivo, queda mojado lo de la partida anterior")
	# la tormenta la dice la simulación, y en la primera foto ya está oscuro: en pausa no hay otra
	for caso: Array in [[5, false, 8, 1.0], [0, true, 8, 1.0], [0, false, 8, 0.0], [5, true, 3, 0.0]]:
		var t := Thor3D.new()
		p.add_child(t)               # con lo suyo adentro, o no se libera
		t.tormenta(caso[0], caso[1], caso[2], p.sim)
		_comprobar(t._nublado == caso[3], "la partida empieza con rayo %d, truena %s y lluvia %d, y la tormenta en %f" % [caso[0], caso[1], caso[2], t._nublado])
		t.free()


func _seco() -> Vector2:
	for i in 40000:
		var q := Vector2(i % 190 - 95.5, i / 200 - 95.5)
		if range(4).all(func(k: int) -> bool: return p.mapa.altura(q.x + k, q.y) > 0.1 and p.mapa.altura(q.x, q.y + k) > 0.1):
			return q
	return Vector2.ZERO


# id -> [quién, sus números sin los del reloj, cuánto lleva podrido]
func _como_estan() -> Dictionary:
	var r := {}
	for u in p.entidades.restos.lista:
		var f := u.fila.duplicate()
		f[17] = 0.0
		f[18] = 0.0
		r[u.id] = [String(u.tropa.name), f, u.edad(Restos3D.reloj) / p.entidades.restos.dura]
	return r


func _parecidos(a: Array, b: Array) -> bool:
	if a[0] != b[0] or absf(a[2] - b[2]) > 0.02:
		return false
	for k in a[1].size():
		if absf(a[1][k] - b[1][k]) > 0.02:
			return false
	return true
