# Marcadores de posición: piezas de maqueta para lo que todavía no tiene modelo (otras naciones, otros edificios, armas,
# barcos, monstruos, dioses, caravanas). Son provisorias y se tienen que ver provisorias: yeso, el color del reino y,
# en los edificios, el nombre. Nada de esto es arte del juego: cuando llega un modelo, el marcador se saca. Dos se quedan acá porque no se mueven ni son
# de nadie, y ya tienen el suyo: el pergamino y las monedas que se juntan en el mapa.
#
# Cada forma es una MultiMesh: todo el mapa cuesta una orden de dibujo por forma. La base está en y = 0 y miran a +Z.
#
#   var m := Marcadores3D.new(); add_child(m)
#   m.empezar()                                   # una tanda nueva
#   m.poner("peon", Transform3D(...), color)
#   m.subir()
#
# GPL-3.0-or-later. Parte de 7k-moderno.
class_name Marcadores3D
extends Node3D

const YESO := Color(1, 1, 1, 0)      # luz, y nada de color de reino
const POR_UNO := 16
const SE_MUEVEN: Array[String] = ["peon", "caravana", "arma", "barco", "monstruo", "dios"]      # si los tapan, se marcan: Tropa.siluetas

var _datos := {}                     # forma -> buffer
var _cuantos := {}
var _nodos := {}
static var _mallas := {}


func _init() -> void:
	if _mallas.is_empty():
		_modelar()


func empezar() -> void:
	for f in _cuantos:
		_cuantos[f] = 0


## Que esa forma ya esté, aunque todavía no se ponga ninguna.
func tener(forma: String) -> void:
	if not _nodos.has(forma):
		_crear(forma)


func poner(forma: String, donde: Transform3D, reino: Color) -> void:
	tener(forma)
	var i: int = _cuantos[forma]
	var d: PackedFloat32Array = _datos[forma]
	var k := i * POR_UNO
	if k + POR_UNO > d.size():
		d.resize(maxi(d.size() * 2, 16 * POR_UNO))
	var b := donde.basis
	var o := donde.origin
	var c := reino.srgb_to_linear()
	d[k] = b.x.x; d[k + 1] = b.y.x; d[k + 2] = b.z.x; d[k + 3] = o.x
	d[k + 4] = b.x.y; d[k + 5] = b.y.y; d[k + 6] = b.z.y; d[k + 7] = o.y
	d[k + 8] = b.x.z; d[k + 9] = b.y.z; d[k + 10] = b.z.z; d[k + 11] = o.z
	d[k + 12] = c.r; d[k + 13] = c.g; d[k + 14] = c.b; d[k + 15] = 1.0
	_datos[forma] = d
	_cuantos[forma] = i + 1


func subir() -> void:
	for f in _nodos:
		var mm: MultiMesh = _nodos[f].multimesh
		var d: PackedFloat32Array = _datos[f]
		if mm.instance_count != d.size() / POR_UNO:
			mm.instance_count = d.size() / POR_UNO
		if _cuantos[f]:
			mm.buffer = d
		mm.visible_instance_count = _cuantos[f]


func _crear(forma: String) -> void:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = _mallas[forma]
	mm.custom_aabb = AABB(Vector3(-110, -3, -110), Vector3(220, 14, 220))
	var n := MultiMeshInstance3D.new()
	n.multimesh = mm
	n.add_to_group("marcadores")
	add_child(n)
	if forma in SE_MUEVEN:
		Tropa.siluetas(self, mm, "silueta_marcador")
	_nodos[forma] = n
	_datos[forma] = PackedFloat32Array()
	_cuantos[forma] = 0


# ---------- las formas

static func _modelar() -> void:
	var mat := ShaderMaterial.new()
	mat.shader = load("res://sombreadores/marcador3d.gdshader")
	var color := Color(1, 1, 1, 1)
	var hechas := {}

	# persona: un peón, con una quilla adelante para saber hacia dónde mira
	var p := _abrir()
	_torno(p, [[0.0, 0.0], [0.21, 0.0], [0.21, 0.05], [0.17, 0.08]], YESO)
	_torno(p, [[0.17, 0.08], [0.13, 0.30], [0.095, 0.52], [0.13, 0.58], [0.08, 0.62]], color)
	_torno(p, [[0.0, 0.56], [0.085, 0.60], [0.115, 0.68], [0.115, 0.74], [0.075, 0.82], [0.0, 0.85]], YESO)
	_prisma(p, [Vector2(-0.05, 0.10), Vector2(0.05, 0.10), Vector2(0.0, 0.24)], 0.16, 0.46, color)
	hechas["peon"] = p

	p = _abrir()      # caravana: caja con toldo sobre una base
	_caja(p, Vector3(-0.24, 0.0, -0.42), Vector3(0.24, 0.10, 0.42), YESO)
	_caja(p, Vector3(-0.20, 0.10, -0.38), Vector3(0.20, 0.34, 0.22), YESO)
	_techo(p, Vector3(-0.23, 0.34, -0.40), Vector3(0.23, 0.56, 0.24), color)
	_caja(p, Vector3(-0.09, 0.10, 0.26), Vector3(0.09, 0.34, 0.40), YESO)
	hechas["caravana"] = p

	p = _abrir()      # arma: base ancha y brazo inclinado
	_caja(p, Vector3(-0.30, 0.0, -0.42), Vector3(0.30, 0.16, 0.42), YESO)
	_caja(p, Vector3(-0.24, 0.16, -0.30), Vector3(0.24, 0.30, 0.10), color)
	_prisma(p, [Vector2(-0.07, -0.30), Vector2(0.07, -0.30), Vector2(0.05, 0.52), Vector2(-0.05, 0.52)], 0.34, 0.46, YESO)
	hechas["arma"] = p

	p = _abrir()      # barco: casco en punta y una vela
	var casco := [Vector2(-0.30, -0.80), Vector2(0.30, -0.80), Vector2(0.36, 0.10), Vector2(0.0, 0.95), Vector2(-0.36, 0.10)]
	_prisma(p, casco, -0.10, 0.22, YESO)
	_caja(p, Vector3(-0.03, 0.22, -0.03), Vector3(0.03, 1.10, 0.03), YESO)
	_caja(p, Vector3(-0.36, 0.42, 0.04), Vector3(0.36, 1.02, 0.08), color)
	hechas["barco"] = p

	p = _abrir()      # monstruo: un peón macizo con cuernos
	_torno(p, [[0.0, 0.0], [0.30, 0.0], [0.30, 0.06], [0.25, 0.10]], YESO)
	_torno(p, [[0.25, 0.10], [0.27, 0.34], [0.22, 0.62], [0.12, 0.72], [0.0, 0.74]], color)
	_torno(p, [[0.0, 0.66], [0.13, 0.72], [0.15, 0.84], [0.09, 0.95], [0.0, 0.97]], YESO)
	for l in [-1, 1]:
		_prisma(p, [Vector2(l * 0.10 - 0.03, -0.03), Vector2(l * 0.10 + 0.03, -0.03), Vector2(l * 0.10, 0.03)], 0.90, 1.08, YESO)
	_prisma(p, [Vector2(-0.07, 0.20), Vector2(0.07, 0.20), Vector2(0.0, 0.40)], 0.20, 0.52, color)
	hechas["monstruo"] = p

	p = _abrir()      # dios: una aguja que flota
	_torno(p, [[0.0, 0.0], [0.26, 0.34], [0.12, 0.60], [0.0, 1.30]], color)
	_torno(p, [[0.34, 0.40], [0.40, 0.44], [0.34, 0.48], [0.34, 0.40]], YESO)
	_prisma(p, [Vector2(-0.06, 0.22), Vector2(0.06, 0.22), Vector2(0.0, 0.42)], 0.30, 0.50, color)
	hechas["dios"] = p

	p = _abrir()      # bloques de edificio: miden 1 y se estiran al ponerlos
	_caja(p, Vector3(-0.5, 0, -0.5), Vector3(0.5, 1, 0.5), YESO)
	hechas["bloque"] = p
	p = _abrir()
	_caja(p, Vector3(-0.5, 0, -0.5), Vector3(0.5, 1, 0.5), color)
	hechas["franja"] = p
	p = _abrir()
	_techo(p, Vector3(-0.5, 0, -0.5), Vector3(0.5, 1, 0.5), YESO)
	hechas["techo"] = p
	p = _abrir()
	_caja(p, Vector3(-0.025, 0, -0.025), Vector3(0.025, 1.5, 0.025), YESO)
	_caja(p, Vector3(0.025, 1.10, -0.012), Vector3(0.62, 1.44, 0.012), color)
	hechas["bandera"] = p

	for f in hechas:
		var st: SurfaceTool = hechas[f]
		st.generate_normals()
		st.set_material(mat)
		_mallas[f] = st.commit()
	_traer_lo_tirado()


# Lo que se junta en un sitio, el pergamino y las monedas, ya no es de maqueta: tienen su modelo (arte/objetos), y el color que les pasen no se usa
static func _traer_lo_tirado() -> void:
	var mat := ShaderMaterial.new()
	mat.shader = load("res://sombreadores/tirados.gdshader")
	for que in ["color", "normal", "orm"]:
		mat.set_shader_parameter(que, load("res://arte/objetos/tirados_%s.webp" % que))
	var escena: Node = load("res://arte/objetos/tirados.glb").instantiate()
	for n: MeshInstance3D in escena.find_children("*", "MeshInstance3D"):
		n.mesh.surface_set_material(0, mat)
		_mallas[str(n.name)] = n.mesh
	escena.free()


static func _abrir() -> SurfaceTool:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_smooth_group(-1)            # caras planas: se nota que es una maqueta
	return st


# La luz de la base se apaga un poco: hace de sombra de contacto.
static func _punto(st: SurfaceTool, v: Vector3, c: Color) -> void:
	var luz := c.r * lerpf(0.62, 1.0, clampf(v.y / 0.25, 0.0, 1.0)) if v.y >= 0.0 else c.r
	st.set_color(Color(luz, luz, luz, c.a))
	st.add_vertex(v)


static func _cuadro(st: SurfaceTool, a: Vector3, b: Vector3, c: Vector3, d: Vector3, color: Color) -> void:
	for v in [a, b, c, a, c, d]:
		_punto(st, v, color)


# Un perfil [radio, altura] que da la vuelta.
static func _torno(st: SurfaceTool, perfil: Array, color: Color, centro := Vector3.ZERO, lados := 12) -> void:
	for i in lados:
		var a := TAU * i / lados
		var b := TAU * (i + 1) / lados
		for k in perfil.size() - 1:
			var p: Array = perfil[k]
			var q: Array = perfil[k + 1]
			var v := func(r: float, g: float, y: float) -> Vector3: return centro + Vector3(sin(g) * r, y, cos(g) * r)
			_cuadro(st, v.call(p[0], a, p[1]), v.call(q[0], a, q[1]), v.call(q[0], b, q[1]), v.call(p[0], b, p[1]), color)


static func _caja(st: SurfaceTool, m: Vector3, n: Vector3, color: Color) -> void:
	_prisma(st, [Vector2(m.x, m.z), Vector2(n.x, m.z), Vector2(n.x, n.z), Vector2(m.x, n.z)], m.y, n.y, color)


# Una planta convexa (x, z) levantada de y0 a y1, sin el piso.
static func _prisma(st: SurfaceTool, planta: Array, y0: float, y1: float, color: Color) -> void:
	var giro := 0.0
	for i in planta.size():
		giro += (planta[i] as Vector2).cross(planta[(i + 1) % planta.size()])
	if giro < 0.0:
		planta = planta.duplicate()
		planta.reverse()
	for i in planta.size():
		var a: Vector2 = planta[i]
		var b: Vector2 = planta[(i + 1) % planta.size()]
		_cuadro(st, Vector3(a.x, y0, a.y), Vector3(b.x, y0, b.y), Vector3(b.x, y1, b.y), Vector3(a.x, y1, a.y), color)
		if i > 1:
			for v in [planta[0], planta[i - 1], a]:
				_punto(st, Vector3(v.x, y1, v.y), color)


# Techo a dos aguas, con la cumbrera a lo largo de z.
static func _techo(st: SurfaceTool, m: Vector3, n: Vector3, color: Color) -> void:
	var x := (m.x + n.x) / 2.0
	_cuadro(st, Vector3(m.x, m.y, n.z), Vector3(m.x, m.y, m.z), Vector3(x, n.y, m.z), Vector3(x, n.y, n.z), color)
	_cuadro(st, Vector3(n.x, m.y, m.z), Vector3(n.x, m.y, n.z), Vector3(x, n.y, n.z), Vector3(x, n.y, m.z), color)
	for v in [Vector3(m.x, m.y, n.z), Vector3(x, n.y, n.z), Vector3(n.x, m.y, n.z), Vector3(n.x, m.y, m.z), Vector3(x, n.y, m.z), Vector3(m.x, m.y, m.z)]:
		_punto(st, v, color)
