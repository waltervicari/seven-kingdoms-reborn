# Por qué está parado un edificio y por qué baja la lealtad de alguien, contra lo que pasa en la partida: mientras el puente lo dice, no se produce nada y
# la lealtad no sube; y cuando se arregla, deja de decirlo y anda. También, que haya para qué sirve cada edificio, y su dibujo. La usa ./sk probar puente.
# GPL-3.0-or-later.
#
#   godot --path frente3d --headless --script res://guiones/prueba_porque.gd -- --config=CARPETA UNA.SAV OTRA.SAV
extends SceneTree

const DIA := 10                # cuadros
const DIAS := 60
const TIPOS := {2: "fábrica", 3: "posada", 4: "mercado", 5: "fuerte", 6: "mina", 7: "torre", 8: "fábrica de armas", 1: "sede"}      # FIRM_*
const HACE := {2: Simulacion.ROTULO_PRODUCCION, 4: Simulacion.ROTULO_DEPOSITO, 6: Simulacion.ROTULO_RESERVA, 7: Simulacion.ROTULO_INVESTIGA, 8: Simulacion.ROTULO_FABRICA, 1: Simulacion.ROTULO_ORACION}
const SEDE := 1
const FABRICA := 2
const MERCADO := 4
const FUERTE := 5
const TORRE := 7
const DISTINTOS := {2: 3, 3: 1, 4: 2, 5: 1, 6: 3, 7: 3, 8: 4, 1: 2}      # cuántas cosas distintas se tienen que llegar a ver de cada uno, y de la lealtad
const DE_LEALTAD := 17

var sim := Simulacion.new()
var mal := {}
var parados := {}              # tipo -> lo que se llegó a decir
var andan := {}                # tipo -> cuántas veces anduvo uno del que no se dice nada
var bajan := {}
var sin_explicar := {}
var recien := false            # si una fábrica que produjo hace poco ya dijo que le falta la materia prima
var numeros := RegEx.create_from_string("[0-9]+")


func _initialize() -> void:
	var config := ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--config="):
			config = a.trim_prefix("--config=")
	for a in OS.get_cmdline_user_args():
		if a.ends_with(".SAV"):
			if not sim.iniciar({"partida": a, "config": config, "idioma": "en"}):
				mal["no se abre %s: %s" % [a, sim.error()]] = true
				continue
			var partida := a.get_file().get_basename()
			if partida == "DISGUSTO":
				_se_entregan()
				sim.terminar()
				continue
			_mirar(partida)
			_elegir_que_investigar(partida)
			_sacar_a_todos()
			_mirar(partida + ", sin gente")
			sim.terminar()
	bajan.erase("")
	for t: int in TIPOS:
		print("  %s: %s (y %d días andando)" % [TIPOS[t], " / ".join(parados.get(t, {}).keys()), andan.get(t, 0)])
		if parados.get(t, {}).size() < DISTINTOS[t] or (andan.get(t, 0) == 0 and HACE.has(t)):
			mal["no se vio todo lo que puede parar a una %s, o ninguna anduvo" % TIPOS[t]] = true
	if not recien:
		mal["ninguna fábrica dijo que le falta la materia prima en el mes en que la gastó"] = true
	print("  lealtad: %s" % " / ".join(bajan.keys()))
	if bajan.size() < DE_LEALTAD:
		mal["no se vieron las %d causas de que baje la lealtad" % DE_LEALTAD] = true
	for m: String in mal:
		print("  NO: ", m)
	print("PORQUE ", "bien" if mal.is_empty() else "mal")
	quit(0 if mal.is_empty() else 1)


func _filas(datos: PackedInt32Array, largo: int) -> Array:
	return range(0, datos.size(), largo).map(func(k: int) -> PackedInt32Array: return datos.slice(k, k + largo))


# recno -> [tipo, qué dice, lo hecho, y en qué]. De la mina, lo que le queda al yacimiento, que baja; de los demás, algo que sube
func _edificios() -> Dictionary:
	var r := {}
	sim.foto()
	for e: PackedInt32Array in _filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS):
		var tipo := e[Simulacion.EDIFICIO_TIPO]
		var recno := e[Simulacion.EDIFICIO_RECNO]
		if not e[Simulacion.EDIFICIO_PROPIO]:
			if sim.nombre("d", recno):
				mal["dice algo del edificio ajeno %d" % recno] = true
			continue
		var hecho := 0
		var en_que := 0
		for d: PackedInt32Array in _filas(sim.datos("e", recno), Simulacion.DATO_CAMPOS):
			if d[Simulacion.DATO_CUAL] == HACE.get(tipo, -1):
				hecho += d[Simulacion.DATO_VALOR] * (-1 if tipo == 6 else 1)
				en_que = d[Simulacion.DATO_DE]
		if tipo == FUERTE:             # lo que pelean los que están adentro, si son los mismos
			for w: PackedInt32Array in _filas(sim.trabajadores(recno), Simulacion.TRABAJADOR_CAMPOS):
				hecho += w[Simulacion.TRABAJADOR_COMBATE]
				en_que += w[Simulacion.TRABAJADOR_NOMBRE]
		r[recno] = [tipo, sim.nombre("d", recno), hecho, en_que]
	return r


# [clase, recno o recno*100+cual] -> [lealtad, a dónde va, por qué, cuántos son]
func _gente() -> Dictionary:
	var r := {}
	for u: PackedInt32Array in _filas(sim.unidades(), Simulacion.UNIDAD_CAMPOS):
		if not u[Simulacion.UNIDAD_PROPIA]:
			continue
		for d: PackedInt32Array in _filas(sim.datos("u", u[Simulacion.UNIDAD_RECNO]), Simulacion.DATO_CAMPOS):
			if d[Simulacion.DATO_FORMA] == Simulacion.FORMA_META:
				r[["w", u[Simulacion.UNIDAD_RECNO]]] = [d[Simulacion.DATO_VALOR], d[Simulacion.DATO_OTRO], sim.nombre("w", u[Simulacion.UNIDAD_RECNO]), 1]
	for e: PackedInt32Array in _filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS):
		if e[Simulacion.EDIFICIO_PROPIO]:
			for t: PackedInt32Array in _filas(sim.trabajadores(e[Simulacion.EDIFICIO_RECNO]), Simulacion.TRABAJADOR_CAMPOS):
				if t[Simulacion.TRABAJADOR_RANGO] != 2 and t[Simulacion.TRABAJADOR_LEALTAD] >= 0:
					var cual := e[Simulacion.EDIFICIO_RECNO] * 100 + t[Simulacion.TRABAJADOR_CUAL]
					r[["W", cual]] = [t[Simulacion.TRABAJADOR_LEALTAD], t[Simulacion.TRABAJADOR_LEALTAD_META], sim.nombre("W", cual), 1]
	for t: PackedInt32Array in _filas(sim.pueblos(), Simulacion.PUEBLO_CAMPOS):
		for z: PackedInt32Array in _filas(sim.razas(t[Simulacion.PUEBLO_RECNO]), Simulacion.RAZA_CAMPOS):
			var cual := t[Simulacion.PUEBLO_RECNO] * 100 + z[Simulacion.RAZA_RAZA]
			if t[Simulacion.PUEBLO_PROPIO]:
				r[["P", cual]] = [z[Simulacion.RAZA_LEALTAD], z[Simulacion.RAZA_LEALTAD_META], sim.nombre("P", cual), z[Simulacion.RAZA_POBLACION]]
			elif sim.nombre("P", cual):
				mal["dice algo del pueblo ajeno %d" % t[Simulacion.PUEBLO_RECNO]] = true
	return r


func _mirar(partida: String) -> void:
	for tipo in range(1, 10):
		var raza := 4
		if sim.nombre("F", tipo + 100 * raza).length() < 40 or sim.dibujo("f", tipo, raza) == null:
			mal["%s: el edificio %d no dice para qué sirve, o no tiene dibujo" % [partida, tipo]] = true
	sin_explicar.clear()
	var antes := _edificios()
	var gente := _gente()
	var quietos := antes.keys().filter(func(r: int) -> bool: return HACE.has(antes[r][0]) and antes[r][0] != MERCADO)
	var prometidos := {}
	for dia in DIAS:
		if not sim.paso(DIA):
			break
		var ahora := _edificios()
		for recno: int in ahora:
			var a: Array = ahora[recno]
			recien = recien or (a[0] == FABRICA and a[2] > 0 and "raw material" in a[1])
			var b: Array = antes.get(recno, [0, "", 0, 0])
			if a[1] or a[2] != b[2]:
				quietos.erase(recno)
			prometidos[recno] = prometidos.get(recno, 0) + 1 if "will come" in a[1] else 0
			for renglon: String in a[1].split("\n", false):
				parados.get_or_add(a[0], {})[renglon] = true
			if a[0] != b[0] or a[3] != b[3]:
				continue
			if not a[1] and not b[1] and a[2] > b[2]:
				andan[a[0]] = andan.get(a[0], 0) + 1
			if a[0] == TORRE and ahora.keys().any(func(otra: int) -> bool: return otra != recno and ahora[otra][0] == TORRE and ahora[otra][3] == a[3]):
				continue               # lo que se investiga en dos avanza en las dos
			if a[1] and a[1] == b[1] and a[2] > b[2]:
				mal["%s, día %d: %s %d dice «%s», y anda: de %d a %d" % [partida, dia, TIPOS[a[0]], recno, a[1], b[2], a[2]]] = true
		antes = ahora
		var va := _gente()
		for quien: Array in gente:
			bajan[numeros.sub(gente[quien][2], "%d", true)] = true
		for quien: Array in va:
			var a: Array = va[quien]
			var b: Array = gente.get(quien, [101, 0, "", 1])
			if a[2]:
				if a[1] >= a[0] and a[0] > 0:
					mal["%s: %s tiene %d, va a %d y dice «%s»" % [partida, quien, a[0], a[1], a[2]]] = true
				if b[2] == a[2] and a[0] > b[0] and a[3] == b[3]:      # de un pueblo es el promedio, y cambia si entra o sale alguien
					mal["%s, día %d: %s dice «%s», y sube de %d a %d" % [partida, dia, quien, a[2], b[0], a[0]]] = true
			elif a[1] >= 0 and a[1] < a[0]:    # la cuenta se hace una vez por mes: hasta entonces puede bajar por algo que ya no pasa
				sin_explicar[quien] = sin_explicar.get(quien, 0) + 1
				if sin_explicar[quien] > 31:
					mal["%s: %s baja de %d a %d hace un mes, y no se dice por qué" % [partida, quien, a[0], a[1]]] = true
			if a[2] or a[1] >= a[0]:
				sin_explicar.erase(quien)
		gente = va
	for r: int in prometidos:
		if prometidos[r] > DIAS / 2:
			mal["%s: a %s %d le van a venir campesinos hace %d días, y no viene ninguno" % [partida, TIPOS[antes[r][0]], r, prometidos[r]]] = true
	for r: int in quietos:
		if antes[r][0] != SEDE or antes[r][2] < 1000:      # con todas las oraciones, no le falta nada
			mal["%s: %s %d no hizo nada en %d días, y no dice por qué" % [partida, TIPOS[antes[r][0]], r, DIAS]] = true


# Los pueblos de los otros reinos, disgustados: mientras dice qué falta, ninguno pasa al jugador; y el que no dice nada, con un buen general suyo al lado, se
# entrega (Town::think_surrender)
func _se_entregan() -> void:
	var dichos := {}
	var antes := {}                # recno -> lo que decía ayer, de los ajenos
	var entregados := 0
	var unidos := {}               # recno -> si se pudo dar la orden
	for dia in 20:
		sim.foto()
		var hoy := {}
		for t: PackedInt32Array in _filas(sim.pueblos(), Simulacion.PUEBLO_CAMPOS):
			var recno := t[Simulacion.PUEBLO_RECNO]
			var dice := sim.nombre("E", recno)
			if t[Simulacion.PUEBLO_PROPIO] or t[Simulacion.PUEBLO_REINO] == 0:
				if dice:
					mal["dice por qué no se entrega %d, que es propio o de nadie: «%s»" % [recno, dice]] = true
				if t[Simulacion.PUEBLO_PROPIO] and antes.has(recno):
					entregados += 1
					if antes[recno] and not unidos.has(recno):
						mal["el día %d se entregó %s, y el anterior decía «%s»" % [dia, sim.nombre("p", recno), antes[recno]]] = true
				continue
			hoy[recno] = dice
			if dice:
				dichos[dice] = dichos.get(dice, 0) + 1
		antes = hoy
		if dia == 1:                   # el que tiene el enlace cortado dice cómo unirlo: se le hace caso
			for e: PackedInt32Array in _filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS):
				if e[Simulacion.EDIFICIO_PROPIO] and e[Simulacion.EDIFICIO_TIPO] == FUERTE:
					for l: PackedInt32Array in _filas(sim.enlaces("e", e[Simulacion.EDIFICIO_RECNO]), Simulacion.ENLACE_CAMPOS):
						if char(l[Simulacion.ENLACE_CLASE]) == "p" and "restore" in hoy.get(l[Simulacion.ENLACE_RECNO], "") and l[Simulacion.ENLACE_PRENDIDO] == 0:
							unidos[l[Simulacion.ENLACE_RECNO]] = sim.ordenar(Simulacion.ORDEN_ENLAZAR_EDIFICIO, PackedInt32Array(), PackedInt32Array([e[Simulacion.EDIFICIO_RECNO], l[Simulacion.ENLACE_RECNO], 1]))
		if not sim.paso(DIA):
			break
	print("  no se entregan: %s; y se entregaron %d de los que no decían nada" % [dichos, entregados])
	if dichos.size() < 4 or entregados == 0:
		mal["no se vieron las cuatro cosas que le pueden faltar a un pueblo ajeno para entregarse (%d), o ninguno se entregó (%d) al unir el enlace (%s)" % [dichos.size(), entregados, unidos]] = true


# De todos los edificios se va la gente, y también el que manda
func _sacar_a_todos() -> void:
	for e: PackedInt32Array in _filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS):
		if e[Simulacion.EDIFICIO_PROPIO]:
			for f: PackedInt32Array in _filas(sim.acciones("e", PackedInt32Array([e[Simulacion.EDIFICIO_RECNO]])), Simulacion.ACCION_CAMPOS):
				if f[Simulacion.ACCION_ORDEN] in [Simulacion.ORDEN_SACAR_TRABAJADORES, Simulacion.ORDEN_SACAR_JEFE] and f[Simulacion.ACCION_MOTIVO] == 0:
					sim.ordenar(f[Simulacion.ACCION_ORDEN], PackedInt32Array(), f.slice(1, 6))
	sim.paso(2)


# Una torre que no investiga nada lo dice; al elegir algo, deja de decirlo y avanza
func _elegir_que_investigar(partida: String) -> void:
	for recno: int in _edificios():
		var e: Array = _edificios()[recno]
		if e[0] != TORRE or not "Choose" in e[1]:
			continue
		var hay := _filas(sim.acciones("e", PackedInt32Array([recno])), Simulacion.ACCION_CAMPOS).filter(func(f: PackedInt32Array) -> bool: return f[Simulacion.ACCION_ORDEN] == Simulacion.ORDEN_INVESTIGAR)
		sim.ordenar(Simulacion.ORDEN_INVESTIGAR, PackedInt32Array(), (hay[0] as PackedInt32Array).slice(1, 6))
		sim.paso(DIA * 5)
		var va: Array = _edificios()[recno]
		print("  %s: la torre %d decía «%s»; con algo para investigar, «%s», y va por %d" % [partida, recno, e[1], va[1], va[2]])
		if "Choose" in va[1] or (va[1] == "") != (va[2] > 0):
			mal["%s: la torre %d, con algo para investigar, dice «%s» y va por %d" % [partida, recno, va[1], va[2]]] = true
