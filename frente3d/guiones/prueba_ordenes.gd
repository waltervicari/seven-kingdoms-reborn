# Juega una partida corta desde GDScript, sin arte: recluta, funda un pueblo, construye un fuerte, entrena soldados, los
# manda a atacar y contesta una propuesta. En cada cosa mira el estado para ver que pasó. Después repite la grabación:
# tiene que ser la misma partida, cuadro por cuadro. La usa ./sk probar puente. GPL-3.0-or-later.
#
#   godot --path frente3d --headless --script res://guiones/prueba_ordenes.gd -- --carpeta=/ruta/absoluta
#
# Es también el ejemplo de cómo se dan órdenes y se arma un panel.
extends SceneTree

const FUERTE := 5  # FIRM_CAMP
const CONSTRUCCION := 1  # SKILL_CONSTRUCTION
const LIDERAZGO := 2  # SKILL_LEADING: sale soldado

var sim := Simulacion.new()
var carpeta := ""
var hecho: PackedStringArray = []
var bien := true


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--carpeta="):
			carpeta = a.trim_prefix("--carpeta=")
	var opciones := {"modo": "nueva", "semilla": 777, "dificultad": 1, "reinos": 3, "idioma": "es", "config": carpeta, "cada": 1}
	if not sim.iniciar(opciones.merged({"partes": carpeta + "/jugada.tsv"})):
		return salir(sim.error())
	jugar()
	var pasos: int = sim.estado().cuadro
	var grabacion := sim.grabacion()
	sim.terminar()
	if not bien:
		return salir("quedó en " + ", ".join(hecho))

	var archivo := carpeta + "/partida.ordenes"
	var f := FileAccess.open(archivo, FileAccess.WRITE)
	f.store_string(grabacion)
	f.close()
	Engine.print_error_messages = false  # seguir() después de retirarse tiene que fallar
	if not sim.iniciar({"ordenes": archivo, "idioma": "es", "config": carpeta, "cada": 1, "partes": carpeta + "/repetida.tsv"}):
		return salir(sim.error())
	sim.paso(pasos)
	comprobar(sim.parar(PackedInt32Array([1])) != Simulacion.MOTIVO_REPITIENDO, "la grabación terminó y se puede seguir jugando")
	comprobar(sim.grabacion() == grabacion, "la repetición da la misma grabación")
	comprobar(sim.error() == "", "la repetición no se separó")
	comprobar(sim.retirarse() == 0 and not sim.paso() and sim.estado().resultado == Simulacion.SE_RETIRO and not sim.seguir(), "retirarse la termina")
	sim.terminar()
	comprobar(FileAccess.get_file_as_string(carpeta + "/jugada.tsv") == FileAccess.get_file_as_string(carpeta + "/repetida.tsv"),
			"la misma partida en los %d cuadros" % pasos)
	seguir_despues_de_rendirse()
	salir("" if bien else "no dio igual")


func seguir_despues_de_rendirse() -> void:
	sim.iniciar({"modo": "nueva", "semilla": 777, "dificultad": 1, "reinos": 3, "config": carpeta})
	sim.paso(50)
	pedir(sim.rendirse(2), "rendirse")
	comprobar(not sim.paso() and sim.estado().resultado == Simulacion.PERDIO, "rendirse termina la partida")
	comprobar(sim.seguir() and sim.paso(100) and sim.estado().jugador == 0, "se puede seguir mirando")
	comprobar(sim.parar(PackedInt32Array([1])) == Simulacion.MOTIVO_SIN_JUGADOR, "pero ya no manda")
	var azar: int = sim.estado().azar
	var archivo := carpeta + "/rendida.ordenes"
	FileAccess.open(archivo, FileAccess.WRITE).store_string(sim.grabacion())
	sim.terminar()
	sim.iniciar({"ordenes": archivo, "config": carpeta})
	comprobar(sim.paso(150) and sim.estado().azar == azar, "la repetición también sigue")
	sim.terminar()


func jugar() -> void:
	var casa: Array = pueblos_propios()[0]
	var raza: int = sim.razas(casa[Simulacion.PUEBLO_RECNO])[Simulacion.RAZA_RAZA]
	var p: int = casa[Simulacion.PUEBLO_RECNO]

	# lo que no se puede dice por qué, y no entra en la cola
	comprobar(sim.reclutar(p + 1, raza) == Simulacion.MOTIVO_AJENO, "no recluta en un pueblo ajeno")
	comprobar(sim.construir(9999, FUERTE, 10, 10) == Simulacion.MOTIVO_NO_ESTA, "no manda a quien no existe")
	comprobar(sim.grabacion().count("\n") == sim.grabacion().count("=") + 1, "lo rechazado no queda grabado")

	# gente para fundar, y un constructor
	esperar(func(): return sim.puedo(Simulacion.ORDEN_ENTRENAR, [], [p, CONSTRUCCION, raza, 1]) == 0, 100, "el fuerte se enlaza con el pueblo")
	pedir(sim.entrenar(p, CONSTRUCCION, raza, 1), "entrenar un constructor")
	for i in 5:
		pedir(sim.reclutar(p, raza), "reclutar")
		sim.paso()
	esperar(func(): return propias().size() == 6, 600, "salieron 5 campesinos y el constructor")
	var gente := propias(func(u): return u[Simulacion.UNIDAD_OFICIO] == 0)
	var constructor := propias(func(u): return u[Simulacion.UNIDAD_OFICIO] == CONSTRUCCION)

	# fundar un pueblo en el lugar libre más cercano que no esté pegado al otro
	var lugar := cerca_de(casa, sim.donde_construir(gente[0], 0), 9)
	comprobar(sim.asentar(gente, casa[Simulacion.PUEBLO_X1], casa[Simulacion.PUEBLO_Y1]) == Simulacion.MOTIVO_OCUPADO, "no funda encima de otro")
	pedir(sim.mover(gente, lugar.x + 1, lugar.y + 5), "mover")
	sim.paso(40)
	pedir(sim.asentar(gente, lugar.x, lugar.y), "asentar")
	esperar(func(): return pueblos_propios().size() == 2, 1500, "se fundó el pueblo")

	# un fuerte
	lugar = cerca_de(casa, sim.donde_construir(constructor[0], FUERTE), 7)
	pedir(sim.construir(constructor[0], FUERTE, lugar.x, lugar.y), "construir")
	esperar(func(): return edificios_propios(FUERTE).size() == 2, 3000, "se construyó el fuerte")

	# otro, y arrepentirse a mitad de la obra
	esperar(func(): return constructor[0] in propias(), 100, "el constructor salió solo")
	lugar = cerca_de(casa, sim.donde_construir(constructor[0], FUERTE), 7)
	pedir(sim.construir(constructor[0], FUERTE, lugar.x, lugar.y), "construir otro")
	esperar(func(): return obras().size() == 1, 1500, "empezó la obra")
	pedir(sim.cancelar_obra(obras()[0]), "cancelar la obra")
	sim.paso()
	comprobar(obras().is_empty() and edificios_propios(FUERTE).size() == 2, "se canceló la obra")

	# soldados
	pedir(sim.entrenar(p, LIDERAZGO, raza, 3), "entrenar soldados")
	comprobar(sim.puedo(Simulacion.ORDEN_ENTRENAR, [], [p, LIDERAZGO, raza, 99]) == Simulacion.MOTIVO_MAL_PEDIDA, "no entrena 99 de una vez")
	var soldado := func(u): return u[Simulacion.UNIDAD_OFICIO] == LIDERAZGO
	esperar(func(): return propias(soldado).size() == 3, 1500, "salieron 3 soldados")
	var tropa := propias(soldado)
	var x: int = casa[Simulacion.PUEBLO_X1]
	var y: int = casa[Simulacion.PUEBLO_Y1]
	comprobar(sim.unidades_en(x - 12, y - 12, x + 12, y + 12).size() >= 3, "el recuadro los encuentra")
	pedir(sim.mover(tropa, x, y + 30), "mover la tropa")
	sim.paso(12)
	pedir(sim.parar(tropa), "parar")
	sim.paso(20)
	var quietos := lugares_de(tropa)
	sim.paso(20)
	comprobar(lugares_de(tropa) == quietos, "la tropa se paró")

	# atacar el pueblo independiente más cercano, con el clic derecho
	var blanco := []
	for q in filas(sim.pueblos(), Simulacion.PUEBLO_CAMPOS):
		if q[Simulacion.PUEBLO_REINO] == 0 and (blanco.is_empty() or lejos(q, casa) < lejos(blanco, casa)):
			blanco = q
	var b: int = blanco[Simulacion.PUEBLO_RECNO]
	comprobar(sim.que_haria(tropa, blanco[Simulacion.PUEBLO_X1], blanco[Simulacion.PUEBLO_Y1], "p", b) == Simulacion.ORDEN_ATACAR_PUEBLO, "el cursor dice atacar")
	pedir(sim.mandar(tropa, blanco[Simulacion.PUEBLO_X1], blanco[Simulacion.PUEBLO_Y1], "p", b), "atacar")
	sim.eventos()
	esperar(func(): return pueblo(b)[Simulacion.PUEBLO_ATACADO] == 1, 1500, "el pueblo está bajo ataque")
	comprobar(filas(sim.eventos(), Simulacion.EVENTO_CAMPOS).any(func(e): return e[Simulacion.EVENTO_TIPO] == Simulacion.EV_SONIDO), "se oye la pelea")

	# contestar la primera propuesta de otro reino
	esperar(func(): return sim.mensajes().size() > 0, 15000, "llegó una propuesta")
	var m := sim.mensajes()
	if m.is_empty():
		return
	var texto := sim.nombre("m", m[Simulacion.MENSAJE_RECNO])
	comprobar("reino" in texto, "la propuesta está en español: «%s»" % texto)
	pedir(sim.contestar(m[Simulacion.MENSAJE_RECNO], 1), "contestar que sí")
	sim.paso()
	comprobar(sim.mensajes().size() < m.size() or sim.mensajes()[Simulacion.MENSAJE_RECNO] != m[Simulacion.MENSAJE_RECNO], "la propuesta quedó contestada")
	sim.paso(200)


# ------------------------------------------------------------------ mirar el estado

func filas(datos: PackedInt32Array, largo: int) -> Array:
	return range(0, datos.size(), largo).map(func(i): return Array(datos.slice(i, i + largo)))


func pueblos_propios() -> Array:
	sim.foto()
	return filas(sim.pueblos(), Simulacion.PUEBLO_CAMPOS).filter(func(p): return p[Simulacion.PUEBLO_PROPIO] == 1)


func pueblo(recno: int) -> Array:
	sim.foto()
	for p in filas(sim.pueblos(), Simulacion.PUEBLO_CAMPOS):
		if p[Simulacion.PUEBLO_RECNO] == recno:
			return p
	return range(Simulacion.PUEBLO_CAMPOS).map(func(_i): return 0)


func edificios_propios(tipo: int) -> Array:
	sim.foto()
	var terminado := func(e): return e[Simulacion.EDIFICIO_TIPO] == tipo and e[Simulacion.EDIFICIO_EN_OBRA] == 0
	return filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS).filter(func(e): return e[Simulacion.EDIFICIO_PROPIO] and terminado.call(e))


func obras() -> Array:
	sim.foto()
	var estas := filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS).filter(func(e): return e[Simulacion.EDIFICIO_PROPIO] and e[Simulacion.EDIFICIO_EN_OBRA])
	return estas.map(func(e): return e[Simulacion.EDIFICIO_RECNO])


func lugares_de(unidades: PackedInt32Array) -> Array:
	sim.foto()
	var estas := filas(sim.unidades(), Simulacion.UNIDAD_CAMPOS).filter(func(u): return u[Simulacion.UNIDAD_RECNO] in unidades)
	return estas.map(func(u): return [u[Simulacion.UNIDAD_X], u[Simulacion.UNIDAD_Y]])


func propias(condicion := func(_u): return true) -> PackedInt32Array:
	sim.foto()
	var estas := filas(sim.unidades(), Simulacion.UNIDAD_CAMPOS).filter(func(u): return u[Simulacion.UNIDAD_PROPIA] and condicion.call(u))
	return PackedInt32Array(estas.map(func(u): return u[Simulacion.UNIDAD_RECNO]))


func lejos(a: Array, b: Array) -> int:
	return maxi(absi(a[Simulacion.PUEBLO_X1] - b[Simulacion.PUEBLO_X1]), absi(a[Simulacion.PUEBLO_Y1] - b[Simulacion.PUEBLO_Y1]))


func cerca_de(casa: Array, mapa: PackedByteArray, desde: int) -> Vector2i:
	var mejor := Vector2i(-1, -1)
	var distancia := 1000
	for i in mapa.size():
		var donde := Vector2i(i % Simulacion.MAPA, i / Simulacion.MAPA)
		var d := maxi(absi(donde.x - casa[Simulacion.PUEBLO_X1]), absi(donde.y - casa[Simulacion.PUEBLO_Y1]))
		if mapa[i] and d >= desde and d < distancia:
			distancia = d
			mejor = donde
	return mejor


# ------------------------------------------------------------------ comprobar

func comprobar(condicion: bool, que: String) -> void:
	hecho.append(que if condicion else "NO: " + que)
	bien = bien and condicion


func pedir(motivo: int, que: String) -> void:
	if motivo:
		comprobar(false, "%s (%s)" % [que, Simulacion.motivo(motivo)])


func esperar(condicion: Callable, cuanto: int, que: String) -> void:
	for i in cuanto:
		if condicion.call():
			break
		if not sim.paso():
			break
	comprobar(condicion.call(), "%s, cuadro %d" % [que, sim.estado().cuadro])


func salir(error: String) -> void:
	for h in hecho:
		print("  ", h)
	if error:
		printerr("ORDENES: ", error)
	else:
		print("ORDENES bien")
	quit(1 if error else 0)
