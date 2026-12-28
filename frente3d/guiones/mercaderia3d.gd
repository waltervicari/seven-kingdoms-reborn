# La mercadería que un edificio apila afuera: la mina, lo que saca; la fábrica, lo que hace; el mercado, hasta tres cosas. Las reglas son las del 2D
# (Firm::draw_cargo y FirmMarket::draw): de 1 a 9 bultos por pila, según lo lleno que esté el depósito, cada uno en su lugar. Qué hay y cuánto lo dice
# la foto, que en la mina y la fábrica ya calla lo que el jugador no puede ver.
#
# La pone entidades3d.gd en cualquiera de los tres, tenga modelo o sea todavía un bloque: ninguna escena de edificio trae la suya.
#
# PARA PONER LOS BULTOS DE VERDAD alcanza con agregar ARTE: un .glb con un nodo por bulto, llamado bulto1 (arcilla), bulto2 (cobre), bulto3 (hierro),
# bulto11 (loza), bulto12 (cobre trabajado) o bulto13 (hierro trabajado). Los que falten siguen siendo éstos, hechos acá con unas pocas caras. Cada uno
# con el origen en el centro de su base, de hasta 0,17 x 0,17 (están a 0,22 uno del otro) y 0,21 de alto.
#
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name Mercaderia3D
extends Node3D

const ARTE := "res://arte/edificios/mercaderia.glb"
const EN := [2, 4, 6]                # FIRM_FACTORY, FIRM_MARKET y FIRM_MINE
const MERCADO := 4
const BULTOS := 9                    # MAX_CARGO
const PIE := 5.5                     # del borde de abajo del dibujo al medio del bulto, en píxeles
const DIBUJO := 10                   # lo que mide el dibujo, en píxeles
# Dónde dibuja el 2D cada bulto, en píxeles desde la esquina noroeste del edificio. En la mina y la fábrica, tres filas de tres, una detrás de la otra: en
# el dibujo parecen pilas, pero uno arriba del otro nadie apila vasijas. Todos van en el suelo. Lo mismo está en arte/edificios/bultos.py, que cuida que
# los modelos dejen el lugar
const PILA: Array[Vector2i] = [Vector2i(1, 86), Vector2i(8, 84), Vector2i(15, 86), Vector2i(1, 79), Vector2i(8, 77), Vector2i(15, 79), Vector2i(1, 72), Vector2i(8, 70), Vector2i(15, 72)]
# Lo que se corre cada fila en 3D, en píxeles, la de adelante primero: van a tresbolillo. Alineadas, con la cámara de juego volvían a parecer columnas
const CORRIDO: Array[Vector2] = [Vector2(-1.7, 1.7), Vector2(1.8, 0.8), Vector2(-1.5, 0.7)]
# En el mercado van en el suelo, en tres filas
const PILA_DE_MERCADO: Array[Vector2i] = [Vector2i(0, 0), Vector2i(6, 1), Vector2i(12, 2), Vector2i(8, 6), Vector2i(14, 7), Vector2i(20, 8), Vector2i(16, 12), Vector2i(22, 13), Vector2i(28, 14)]
const SECCIONES: Array[Vector2i] = [Vector2i(40, 30), Vector2i(29, 42), Vector2i(24, 56)]

static var _mallas := {}             # bulto -> Mesh

var pilas := []                      # lo que se ve: [bulto, cuántos] por pila


## Lo que muestra el 2D con esa fila de la foto: [bulto, cuántos] por pila. En el mercado, un lugar vacío no deja hueco: la que sigue ocupa el suyo.
static func de_la_foto(e: PackedInt32Array, i: int) -> Array:
	var r := []
	var entra := maxi(e[i + Simulacion.EDIFICIO_PILA_MAX], 1)
	for k: int in [Simulacion.EDIFICIO_PILA1, Simulacion.EDIFICIO_PILA2, Simulacion.EDIFICIO_PILA3]:
		if e[i + k]:
			r.append([e[i + k], clampi(BULTOS * e[i + k + 1] / entra, 1, BULTOS)])
	return r


## Cambia sólo lo que cambió. huella: en casilleros.
func mostrar(nuevas: Array, en_mercado: bool, huella: Vector2i) -> void:
	for n in maxi(nuevas.size(), get_child_count()):
		if n >= nuevas.size():
			get_child(n).visible = false
			continue
		if n == get_child_count():
			add_child(_pila(n, malla(nuevas[n][0]), en_mercado, huella))
		var suya: MultiMeshInstance3D = get_child(n)
		suya.visible = true
		suya.multimesh.mesh = malla(nuevas[n][0])
		suya.multimesh.visible_instance_count = nuevas[n][1]
	pilas = nuevas


static func _pila(n: int, de: Mesh, en_mercado: bool, huella: Vector2i) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = de                     # antes que los lugares: sin malla, Godot no puede calcular cuánto ocupan y da un error
	mm.instance_count = BULTOS
	for k in BULTOS:
		var px := Vector2(PILA_DE_MERCADO[k] + SECCIONES[n]) if en_mercado else Vector2(PILA[k]) + CORRIDO[k / 3]
		var donde := (px + Vector2(DIBUJO / 2.0, DIBUJO - PIE)) / 32.0 - Vector2(huella) / 2.0
		mm.set_instance_transform(k, Transform3D(Basis(Vector3.UP, k * 2.4 + n), Vector3(donde.x, 0.0, donde.y)))
	var r := MultiMeshInstance3D.new()
	r.name = "pila%d" % (n + 1)
	r.multimesh = mm
	r.add_to_group("construcciones")
	return r


# ---------- los bultos

static func malla(bulto: int) -> Mesh:
	if _mallas.is_empty():
		_hacer()
	return _mallas.get(bulto, _mallas[1])


static func _hacer() -> void:
	var mate := StandardMaterial3D.new()
	mate.vertex_color_use_as_albedo = true
	mate.roughness = 0.9
	var metal := StandardMaterial3D.new()
	metal.vertex_color_use_as_albedo = true
	metal.metallic = 0.55
	metal.roughness = 0.38
	# como los dibujos de I_RAW.RES: terrones anaranjados, piedra parda con verde, piedra gris; una vasija clara, una urna de cobre y un cilindro azulado
	_mallas[1] = _terrones(mate, [Color(0.56, 0.25, 0.11), Color(0.68, 0.35, 0.17), Color(0.46, 0.19, 0.09)], 11)
	_mallas[2] = _terrones(mate, [Color(0.30, 0.20, 0.13), Color(0.13, 0.42, 0.20), Color(0.42, 0.29, 0.17), Color(0.30, 0.52, 0.16)], 22)
	_mallas[3] = _terrones(mate, [Color(0.40, 0.41, 0.41), Color(0.52, 0.53, 0.51), Color(0.30, 0.31, 0.31)], 33)
	const BARRO := Color(0.68, 0.30, 0.11)
	const CREMA := Color(0.86, 0.76, 0.60)
	_mallas[11] = _torno(mate, [[0.0, 0.0, BARRO], [0.055, 0.0, BARRO], [0.105, 0.075, BARRO], [0.103, 0.115, CREMA], [0.060, 0.170, BARRO], [0.048, 0.185, BARRO], [0.064, 0.205, CREMA], [0.040, 0.205, CREMA], [0.030, 0.165, Color(0.20, 0.09, 0.04)]])
	const COBRE := Color(0.88, 0.42, 0.16)
	const BRILLO := Color(1.0, 0.68, 0.36)
	_mallas[12] = _torno(metal, [[0.0, 0.0, COBRE], [0.075, 0.0, COBRE], [0.050, 0.030, COBRE], [0.082, 0.105, BRILLO], [0.066, 0.150, COBRE], [0.108, 0.205, BRILLO], [0.085, 0.205, COBRE], [0.045, 0.150, Color(0.30, 0.11, 0.05)]])
	const ACERO := Color(0.24, 0.25, 0.36)
	const FILO := Color(0.54, 0.56, 0.67)
	_mallas[13] = _torno(metal, [[0.0, 0.0, ACERO], [0.088, 0.0, ACERO], [0.088, 0.060, ACERO], [0.096, 0.066, FILO], [0.096, 0.086, FILO], [0.088, 0.092, ACERO], [0.088, 0.190, ACERO], [0.080, 0.205, FILO], [0.0, 0.205, Color(0.16, 0.17, 0.23)]])
	if ResourceLoader.exists(ARTE):
		var de := (load(ARTE) as PackedScene).instantiate()
		for bulto: int in _mallas.keys():
			var suyo := de.find_child("bulto%d" % bulto, true, false) as MeshInstance3D
			if suyo:
				_mallas[bulto] = suyo.mesh
		de.free()


# Un perfil [radio, altura, color] que da la vuelta
static func _torno(material: Material, perfil: Array) -> Mesh:
	const LADOS := 10
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in LADOS:
		for k in perfil.size() - 1:
			var v := func(cual: int, vuelta: int) -> void:
				var a := TAU * vuelta / LADOS
				st.set_color(perfil[cual][2].srgb_to_linear())
				st.add_vertex(Vector3(sin(a) * perfil[cual][0], perfil[cual][1], cos(a) * perfil[cual][0]))
			for q: Array in [[k, i], [k + 1, i], [k + 1, i + 1], [k, i], [k + 1, i + 1], [k, i + 1]]:
				v.call(q[0], q[1])
	st.generate_normals()
	st.set_material(material)
	return st.commit()


# Tres piedras de veinte caras, apretadas, cada cara de un color: siempre las mismas
static func _terrones(material: Material, colores: Array, semilla: int) -> Mesh:
	var azar := RandomNumberGenerator.new()
	azar.seed = semilla
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(-1)
	for l: Array in [[Vector3(-0.030, 0.085, -0.022), 0.100], [Vector3(0.048, 0.070, 0.036), 0.086], [Vector3(0.012, 0.140, 0.004), 0.080]]:
		var puntas: Array[Vector3] = []
		for q: Vector3 in ICOSAEDRO:
			puntas.append(l[0] + q.normalized() * l[1] * azar.randf_range(0.86, 1.12))
		for c: Array in CARAS:
			st.set_color((colores[azar.randi() % colores.size()] as Color).srgb_to_linear())
			for k: int in [c[2], c[1], c[0]]:
				st.add_vertex(Vector3(puntas[k].x, maxf(puntas[k].y, 0.0), puntas[k].z))
	st.generate_normals()
	st.set_material(material)
	return st.commit()


const _F := 1.618034
const ICOSAEDRO: Array[Vector3] = [Vector3(-1, _F, 0), Vector3(1, _F, 0), Vector3(-1, -_F, 0), Vector3(1, -_F, 0), Vector3(0, -1, _F), Vector3(0, 1, _F),
		Vector3(0, -1, -_F), Vector3(0, 1, -_F), Vector3(_F, 0, -1), Vector3(_F, 0, 1), Vector3(-_F, 0, -1), Vector3(-_F, 0, 1)]
const CARAS := [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8],
		[3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]]
