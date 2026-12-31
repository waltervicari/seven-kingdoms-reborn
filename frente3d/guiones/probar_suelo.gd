# El suelo que se va rehaciendo de a pedazos mientras se juega tiene que ser el mismo que sale de una sola vez al cargar, y un camino que no se pudo hacer porque
# algo estorbaba tiene que aparecer cuando eso se va (V-12). Va en un llano inventado, sin partida ni placa, en unos segundos: es una parte de ./sk probar partida3d.
# GPL-3.0-or-later. Parte de 7k-moderno.
extends SceneTree

const L := Relieve.LADO
const M := Relieve.SECTOR * Relieve.POR_CELDA
const ADMITE := 2              # de 255: lo que cambia menos de 2 milésimas no se rehace, y no se ve
const VUELTAS := 14

var suelo := PackedByteArray()
var cosas := PackedByteArray()
var alturas := PackedByteArray()
var arboles := PackedFloat32Array()
var fallas := 0


func _init() -> void:
	suelo.resize(L * L)
	suelo.fill(3 | 3 << 3)
	cosas.resize(L * L)
	alturas.resize((L + 1) * (L + 1))
	alturas.fill(80)
	var azar := RandomNumberGenerator.new()
	azar.seed = 12
	for i in 60:
		arboles.append_array([azar.randf_range(70, 130), azar.randf_range(70, 130), azar.randf_range(0.3, 0.6)])
	print("PRUEBA ", JSON.stringify({"camino": _se_fue_lo_que_estorbaba(), "vueltas": _de_a_pedazos(azar), "fallas": fallas}))
	quit()


func _nuevo(memoria := PackedByteArray()) -> Relieve:
	var r := Relieve.new()
	r.llevar(true, true, true)      # con la nieve arrimada a las paredes, que también se pinta de a pedazos
	if memoria.size():
		r.recordar(memoria)
	return r


func _poner(r: Relieve, huellas: Array, con := arboles) -> void:
	var h := PackedInt32Array()
	for q: Array in huellas:
		h.append_array(q)
	r.actualizar(suelo, cosas, alturas, h, con)
	while r.continuar(Relieve.SECTORES * Relieve.SECTORES).size():
		pass


func _comparar(a: Relieve, b: Relieve, cuando: String) -> void:
	for que: Array in [["tierra y pasto", Relieve.MASCARAS], ["charcos y claros", Relieve.ZONAS]]:
		for s in Relieve.SECTORES * Relieve.SECTORES:
			var x := s % Relieve.SECTORES * M
			var z := s / Relieve.SECTORES * M
			var p := a.textura(que[1], x, z, M, M)
			var q := b.textura(que[1], x, z, M, M)
			if p == q:
				continue
			var son := 0
			var peor := 0
			for i in p.size():
				peor = maxi(peor, absi(p[i] - q[i]))
				son += int(absi(p[i] - q[i]) > ADMITE)
			if son:
				fallas += 1
				print("FALLA %s: %s, en el sector de (%d, %d), %d puntos distintos, hasta %d de 255" % [cuando, que[0], x / Relieve.POR_CELDA, z / Relieve.POR_CELDA, son, peor])


# Una mina en ruinas, encima una obra, y una casa al lado: mientras está la ruina no hay por dónde salir de la obra. Es lo que pasa en eco-3 en el paso 701
func _se_fue_lo_que_estorbaba() -> int:
	var casa := [30, 158, 33, 161, Relieve.PUEBLO]
	var obra := [35, 159, 37, 161, Relieve.EDIFICIO]
	var ruina := [36, 158, 38, 160, Relieve.EDIFICIO]
	var jugando := _nuevo()
	for h: Array in [[ruina, casa], [obra, ruina, casa], [obra, casa]]:
		_poner(jugando, h, PackedFloat32Array())
	var cargada := _nuevo(jugando.memoria())
	_poner(cargada, [obra, casa], PackedFloat32Array())
	var otra := _nuevo()
	_poner(otra, [obra, casa], PackedFloat32Array())
	_comparar(jugando, cargada, "al cargar")
	_comparar(jugando, otra, "cuando se fue la ruina")
	return jugando.memoria().size()


# Edificios que se construyen y se caen, y árboles que se talan, en cualquier orden
func _de_a_pedazos(azar: RandomNumberGenerator) -> int:
	var jugando := _nuevo()
	var hay: Array = []
	for vez in VUELTAS:
		if hay.size() > 12 or hay.size() and azar.randf() < 0.3:
			hay.remove_at(azar.randi() % hay.size())
		else:
			var x := azar.randi_range(80, 118)
			var z := azar.randi_range(80, 118)
			var son := azar.randi_range(2, 4)
			var nueva := [x, z, x + son - 1, z + son - 1, [Relieve.EDIFICIO, Relieve.PUEBLO, Relieve.FUERTE, Relieve.CON_ARENA][azar.randi() % 4]]
			if hay.any(func(q: Array) -> bool: return Rect2i(q[0], q[1], q[2] - q[0] + 1, q[3] - q[1] + 1).intersects(Rect2i(x, z, son, son))):
				continue
			hay.append(nueva)
		arboles[azar.randi() % 60 * 3 + 2] = 0.0 if azar.randf() < 0.2 else azar.randf_range(0.3, 0.6)
		_poner(jugando, hay)
		var cargada := _nuevo(jugando.memoria())
		_poner(cargada, hay)
		_comparar(jugando, cargada, "vuelta %d" % vez)
	return VUELTAS
