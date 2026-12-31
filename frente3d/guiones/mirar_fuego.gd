# Mira un incendio en una partida de verdad: --prueba=mirar_fuego, la llama comprobar3d.gd. Las partidas las arma pruebas/unidades/incendio.sh. No entra en "probar todo".
#   --donde=monte,39,131/cuartel,77,113    nombre y casillero de cada lugar
#   --momentos=2,20,45                     fotos a esos segundos de juego, de cada lugar, en --salida=CARPETA: NOMBRE-SEGUNDOS.png. «+5» es
#                                          cinco segundos después de que se apagó el último casillero de esos lugares. --anchos=24,11: a esas distancias
#   --que=costo                            cuánto tarda la placa en cada lugar, con el fuego del suelo y sin él, en turnos: en el primero de los momentos, y en pausa
# GPL-3.0-or-later. Parte de 7k-moderno.
extends RefCounted

const CUADRO := 1.0 / 30.0
const TURNOS := 32
const POR_TURNO := 8

var p: Partida3D
var falla: Callable


func _init(partida: Partida3D, avisa: Callable) -> void:
	p = partida
	falla = avisa


func correr() -> Dictionary:
	var salida: String = p.argumentos.get("salida", "/tmp")
	DirAccess.make_dir_recursive_absolute(salida)
	var lugares := {}
	for l: String in p.argumentos.donde.split("/"):
		lugares[l.get_slice(",", 0)] = Vector2(float(l.get_slice(",", 1)), float(l.get_slice(",", 2))) - Vector2.ONE * Mapa3D.MITAD
	var anchos: PackedStringArray = p.argumentos.get("anchos", "24").split(",")
	var primero: Vector2 = lugares.values()[0]
	p.camara.mirar(primero.x, primero.y, float(anchos[0]))
	p.interfaz.visible = false
	p.poner_velocidad(0)
	for i in 1500:                         # que la placa conozca todo y los edificios estén
		p._process(CUADRO)
		await p.get_tree().process_frame
		if i > Entidades3D.ENSAYO + 20 and not p.entidades.leyendo():
			break
	p.poner_velocidad(12)
	var r := {"arden": []}
	var hace := 0.0
	var apagado := -1.0
	for m: String in p.argumentos.get("momentos", "2").split(","):
		if m.begins_with("+") and apagado < 0.0:
			while hace < 120.0 and _arde(lugares.values()):
				hace += CUADRO
				p._process(CUADRO)
				if fmod(hace, 0.5) < CUADRO:
					await p.get_tree().process_frame
			apagado = hace
			r["apagado"] = snappedf(hace, 0.1)
		while hace < float(m) + (apagado if m.begins_with("+") else 0.0):
			hace += CUADRO
			p._process(CUADRO)
			if fmod(hace, 0.5) < CUADRO:
				await p.get_tree().process_frame
		r.arden.append(p.entidades._fuegos.size())
		if p.argumentos.get("que", "") == "costo":
			for l: String in lugares:
				r[l] = await _costo(lugares[l], float(anchos[0]))
			return r
		for l: String in lugares:
			for ancho in anchos:
				await _mirar(lugares[l], float(ancho))
				p.get_viewport().get_texture().get_image().save_png(salida.path_join("%s-%s%s.png" % [l, m, "" if ancho == anchos[0] else "-" + ancho]))
	return r


func _arde(lugares: Array) -> bool:
	return p.entidades._fuegos.keys().any(func(c: int) -> bool:
		var q := Vector2(c % Mapa3D.LADO, c / Mapa3D.LADO) - Vector2.ONE * Mapa3D.MITAD
		return lugares.any(func(l: Vector2) -> bool: return l.distance_to(q) < 14.0))


# Quieta: el tiempo de la partida no pasa, y lo que llega con la cámara tiene unos cuadros para acomodarse
func _mirar(donde: Vector2, ancho: float) -> void:
	p.camara.mirar(donde.x, donde.y, ancho)
	var v := p.velocidad
	p.poner_velocidad(0)
	for k in 12:
		p._process(CUADRO)
		await RenderingServer.frame_post_draw
	p.poner_velocidad(v)


func _costo(donde: Vector2, ancho: float) -> Dictionary:
	var v := p.get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(v, true)
	await _mirar(donde, ancho)
	p.poner_velocidad(0)
	# De a turnos cortos: todo; sin nada del fuego; y sin cada una de las partes de lo quemado. La placa sube y baja su reloj sola, y el mismo cuadro da 1,6 o 9 ms: por eso se
	# compara cada turno con el que tiene al lado, y la proporción del medio se lleva a lo que tarda con el reloj arriba (el décimo mejor)
	var partes := {"con": null, "sin": p.entidades.tiros}
	if p.entidades.tiros.get("quemado"):
		for n: Node3D in p.entidades.tiros.quemado.get_children():
			partes["sin " + n.name.to_lower()] = n
	var veces := {}
	for t in TURNOS * partes.size():
		var cual: String = partes.keys()[t % partes.size()]
		if partes[cual]:
			partes[cual].visible = false
		var va: Array[float] = []
		for k in POR_TURNO:
			p._process(CUADRO)
			await RenderingServer.frame_post_draw
			if k >= POR_TURNO / 2:
				va.append(RenderingServer.viewport_get_measured_render_time_gpu(v))
		va.sort()
		veces.get_or_add(cual, []).append(va[va.size() / 2])
		if partes[cual]:
			partes[cual].visible = true
	var todo: Array = veces.con.duplicate()
	todo.sort()
	var r := {"con": snappedf(todo[todo.size() / 10], 0.001)}
	for cual: String in veces:
		if cual != "con":
			var otra := []
			for k in TURNOS:
				otra.append(1.0 - veces[cual][k] / veces.con[k])
			otra.sort()
			r["cuesta " + ("todo" if cual == "sin" else cual.trim_prefix("sin "))] = snappedf(otra[TURNOS / 2] * r.con, 0.001)
	return r
