# Comprueba que Godot carga el puente, que la simulación arranca y que los errores vuelven como errores.
# La usan ./sk puente y ./sk probar puente. GPL-3.0-or-later.
extends SceneTree


func _init() -> void:
	if not ClassDB.class_exists("Simulacion"):
		printerr("PUENTE: la clase Simulacion no existe")
		quit(1)
		return
	var sim := Simulacion.new()
	var otra := Simulacion.new()
	Engine.print_error_messages = false  # lo que sigue tiene que fallar
	var bien := not sim.iniciar({"semila": 1}) and "semila" in sim.error()
	bien = bien and not sim.iniciar({"reinos": 9}) and "reinos" in sim.error()
	bien = bien and not sim.iniciar({"datos": "res://"}) and "datos" in sim.error()
	bien = bien and not sim.iniciar({"partida": "res://no.SAV"}) and "no.SAV" in sim.error()
	bien = bien and not sim.paso() and not sim.foto() and sim.unidades().is_empty() and sim.estado().is_empty()
	Engine.print_error_messages = true
	bien = bien and sim.iniciar({"modo": "nueva", "semilla": 1234, "raza": 4, "color": 3}) and sim.paso(2000) and sim.foto()
	Engine.print_error_messages = false
	bien = bien and not otra.iniciar({}) and "dos" in otra.error()
	Engine.print_error_messages = true
	if not bien:
		printerr("PUENTE: ", sim.error(), " / ", otra.error())
		quit(1)
		return

	var e := sim.estado()
	var r := sim.reinos()
	var u := sim.unidades()
	print("PUENTE simulación: %d-%02d-%02d, el jugador es de la raza %d, %d unidades a la vista, «%s»" % [e.anio, e.mes, e.dia,
			r[Simulacion.REINO_RAZA], u.size() / Simulacion.UNIDAD_CAMPOS, sim.nombre("u", u[Simulacion.UNIDAD_RECNO])])
	quit(0)  # a mitad de partida y sin terminar(): tiene que salir limpio igual
