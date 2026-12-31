# Para elegir los encuadres de la intro (arte/intro): juega partidas sin pantalla y anota cada tanto qué hay y dónde. Cada anotación deja también la partida
# guardada con su traspaso, que abren tanto el 3D como la vista clásica: así los dos muestran el mismo momento.
#   python3 arte/intro/censo.py [SEMILLA...]        GPL-3.0-or-later. Parte de 7k-moderno.
extends SceneTree


func _init() -> void:
	var a := {}
	for x in OS.get_cmdline_user_args():
		a[x.trim_prefix("--").get_slice("=", 0)] = x.substr(x.find("=") + 1)
	var sim := Simulacion.new()
	var carpeta: String = a.carpeta
	DirAccess.make_dir_recursive_absolute(carpeta)
	if not sim.iniciar(JSON.parse_string(a.sim)):
		printerr(sim.error())
		quit(1)
		return
	var f := FileAccess.open(carpeta + "/censo.jsonl", FileAccess.WRITE)
	var paso := 0
	while paso < int(a.hasta):
		var n := int(a.cada) if paso else int(a.get("desde", a.cada))
		if not sim.paso(n):
			break
		paso += n
		sim.foto()
		var d := {"paso": paso, "estado": sim.estado(), "edificios": _filas(sim.edificios(), Simulacion.EDIFICIO_CAMPOS, ["TIPO", "MODELO", "REINO", "RAZA", "X1", "Y1", "X2", "Y2", "EN_OBRA", "ETAPA", "RECNO", "VIDA", "VIDA_MAX"], "EDIFICIO_"),
			"pueblos": _filas(sim.pueblos(), Simulacion.PUEBLO_CAMPOS, ["REINO", "RAZA", "X1", "Y1", "X2", "Y2", "POBLACION"], "PUEBLO_"),
			"unidades": _filas(sim.unidades(), Simulacion.UNIDAD_CAMPOS, ["TIPO", "CLASE", "REINO", "RAZA", "OCUPA_X", "OCUPA_Y", "ACCION"], "UNIDAD_")}
		f.store_line(JSON.stringify(d))
		f.flush()
		sim.traspasar("%s/%05d.SAV" % [carpeta, paso], Vector2i(100, 100))
	print("CENSO listo ", paso)
	quit()


func _filas(datos: PackedInt32Array, campos: int, cuales: Array, prefijo: String) -> Array:
	var salen := []
	var donde := cuales.map(func(c: String) -> int: return ClassDB.class_get_integer_constant("Simulacion", prefijo + c))
	for k in range(0, datos.size(), campos):
		salen.append(donde.map(func(c: int) -> int: return datos[k + c]))
	return salen
