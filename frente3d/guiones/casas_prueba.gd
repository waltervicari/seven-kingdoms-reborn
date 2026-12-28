# Prueba cómo se arman, se mudan y se caen las casas de un pueblo, sin partida: las pone en fila, les habla como les habla pueblo3d.gd y saca los cuadros.
#   ./sk godot casas_prueba --fijo 30 --cuadros 500 --nombre x -- "--guion=nueva;espera 9;mudanza;espera 3;vacio;espera 8" --salida=/tmp/x --cada=10
#   arte/armado/tira.py arma con ellos una tira o un video
#
#   --cuales=   qué piezas, separadas por comas (todas las casas)      --raza=   de qué pueblo (1)      --columnas=  por fila (6)      --reino=
#   --ancho= --giro= --incl= --mira=x,y,z --luz=dorada --salida= --cada= --lado= --png=1 --sinpolvo=1      como en obra_prueba.gd
#   --cerca=1   que se dibuje la versión de cerca aunque la cámara esté lejos
#   --guion=    nueva | muda (aparece mudándose) | quieta | mudanza | vacio | apurar | pausa SEGUNDOS | espera SEGUNDOS
# GPL-3.0-or-later. Parte de 7k-moderno.
extends "res://guiones/obra_prueba.gd"

var pueblo: Pueblo3D
var _casas: Array[Node3D] = []


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--") and "=" in a:
			_a[a.get_slice("=", 0).trim_prefix("--")] = a.substr(a.find("=") + 1)
	Nubes.ver = not _a.has("sinpolvo")
	pueblo = (load("res://escenas/pueblos/pueblo%s.tscn" % _a.get("raza", "1")) as PackedScene).instantiate()
	pueblo.reino = int(_a.get("reino", "1"))
	if _a.has("cerca"):
		pueblo.distancia_lejos = 1000.0
	add_child(pueblo)
	pueblo.preparar()
	edificio = pueblo                    # obra_prueba.gd no manda nada sin uno
	for o: String in String(_a.get("guion", "nueva")).split(";", false):
		_cola.append(o.strip_edges().split(" ", false))
	if _a.has("salida"):
		DirAccess.make_dir_recursive_absolute(_a.salida)
	if _a.has("png"):
		seed(1)
	_encuadrar()


func _poner_casas(nueva: bool, animar: bool) -> void:
	for n in _casas:
		if is_instance_valid(n):
			n.queue_free()
	_casas.clear()
	var cuales: PackedStringArray = _a.cuales.split(",") if _a.has("cuales") else pueblo.humos.keys()
	var ancho := mini(int(_a.get("columnas", "6")), cuales.size())
	for k in cuales.size():
		var clave := "%d_%d" % [Pueblo3D.BANDERA if cuales[k] == pueblo.mastil else Pueblo3D.CASA, k]
		var donde: Vector2 = Vector2(k % ancho - (ancho - 1) * 0.5, k / ancho - (ceilf(float(cuales.size()) / ancho) - 1) * 0.5) * float(_a.get("paso", "1.9"))
		pueblo._agregar(clave, cuales[k], donde, 0.0, animar, pueblo, nueva)
		_casas.append(pueblo._puestas[clave].nodo)


func _process(delta: float) -> void:
	super(delta)
	if _cuadro > CALIENTA:
		pueblo.mover(delta)


func _mandar(delta: float) -> void:
	if _cola.is_empty() or delta <= 0.0:
		return
	var o: PackedStringArray = _cola[0]
	_va += delta
	match o[0]:
		"nueva", "muda", "quieta":
			_poner_casas(o[0] == "nueva", o[0] != "quieta")
			_pasar()
		"mudanza", "vacio":
			for clave: String in pueblo._puestas.keys():
				pueblo._sacar(clave, true, o[0])
			_pasar()
		"apurar":
			pueblo.apurar()
			_pasar()
		"pausa":
			pueblo.poner_pausa(true)
			if _va >= float(o[1]):
				pueblo.poner_pausa(false)
				_pasar()
		"espera":
			if _va >= float(o[1]):
				_pasar()
