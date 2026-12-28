# Las cuatro banderas del reino en las esquinas de lo que se está construyendo, como en el 2D (FLAG-S0: 0,69 casilleros de alto). Las pone entidades3d.gd
# en toda obra, así que ninguna escena de edificio trae las suyas. Cuando la obra termina o ya no está, se vuelcan, quedan un momento en el suelo y la
# tierra se las traga, como los andamios. GPL-3.0-or-later. Parte de 7k-moderno.
class_name BanderasDeObra
extends Reino

const ALTO := 0.72
const PANO := Vector2(0.30, 0.19)
const ADENTRO := 0.10            # del borde de la huella
const CAEN := 0.5                # segundos
const QUEDAN := 0.15
const SE_HUNDEN := 0.5
const UNA_A_UNA := 0.04          # lo que espera cada una a la anterior
const ORDEN := [2, 0, 3, 1]

static var _palo: Mesh
static var _pano: Mesh

var _hace := 0.0
var _acostada: Array[float] = []      # cuánto gira cada una hasta quedar en el suelo


func _init(huella := Vector2i(3, 3), cual := 1) -> void:
	if _palo == null:
		_hacer()
	reino = cual
	for k in 4:
		var pie := Node3D.new()
		pie.name = "Esquina%d" % (k + 1)
		pie.position = Vector3((k % 2 - 0.5) * (huella.x - 2.0 * ADENTRO), 0, (k / 2 - 0.5) * (huella.y - 2.0 * ADENTRO))
		add_child(pie)
		for m: Mesh in [_palo, _pano]:
			var n := MeshInstance3D.new()
			n.name = "%s%d" % ["bandera" if m == _pano else "palo", k + 1]
			n.mesh = m
			n.position.y = ALTO * 0.5 if m == _palo else ALTO - PANO.y * 0.55
			pie.add_child(n)


## La obra ya no está. altura(x, z) es la del suelo: al lado de la huella puede subir o bajar.
func soltar(altura: Callable) -> void:
	for pie: Node3D in get_children():
		var punta := pie.global_position + Vector3(0, 0, signf(pie.position.z) * ALTO)
		_acostada.append(PI * 0.5 - atan2(altura.call(punta.x, punta.z) - pie.global_position.y, ALTO))


## En cada cuadro desde que se soltaron, menos en pausa. Devuelve si todavía queda algo a la vista. Caen para afuera, al sur o al norte: así la tela, que
## mira al este, queda acostada.
func caer(delta: float) -> bool:
	_hace += delta
	for k in 4:
		var pie: Node3D = get_child(k)
		var t: float = _hace - UNA_A_UNA * ORDEN[k]
		var p := clampf(t / CAEN, 0.0, 1.0)
		var bote := clampf((t - CAEN) / QUEDAN, 0.0, 1.0)
		var h := clampf((t - CAEN - QUEDAN) / SE_HUNDEN, 0.0, 1.0)
		var lado := signf(pie.position.z)
		pie.rotation.x = lado * (_acostada[k] * pow(p, 2.6) - 0.09 * sin(bote * PI) * (1.0 - bote) + 0.10 * h * h * h)
		pie.position.y = 0.02 * p - 0.09 * h * h * h
		# en el suelo la tela no flamea, y se hunde desde la punta: acostada, si bajara pareja se borraría entera en un cuadro
		(pie.get_child(1) as Node3D).transform.basis = Basis(Vector3.UP, -lado * 1.1 * h * h) * Basis.from_scale(Vector3(1.0, 1.0, lerpf(1.0, 0.1, p * p)))
	return _hace < UNA_A_UNA * 3.0 + CAEN + QUEDAN + SE_HUNDEN


# Una tela lisa: la del atlas normando trae un león. El tinte entero es UV2.y (viento.gdshader)
static func _hacer() -> void:
	var c := CylinderMesh.new()
	c.top_radius = 0.012
	c.bottom_radius = 0.016
	c.height = ALTO
	c.radial_segments = 6
	c.rings = 0
	var madera := StandardMaterial3D.new()
	madera.albedo_color = Color(0.36, 0.25, 0.16)
	madera.roughness = 0.9
	c.material = madera
	_palo = c
	const PARTES := 6
	var s := SurfaceTool.new()
	s.begin(Mesh.PRIMITIVE_TRIANGLES)
	s.set_material(load("res://arte/normandos/normando_viento.tres"))
	for cara: float in [1.0, -1.0]:
		for i in PARTES:
			for q: Vector2 in [Vector2(0, 0), Vector2(1, 1), Vector2(1, 0), Vector2(0, 0), Vector2(0, 1), Vector2(1, 1)] if cara > 0.0 else [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
				var x := (i + q.x) / PARTES
				s.set_normal(Vector3(0, 0, cara))
				s.set_tangent(Plane(1, 0, 0, 1))
				s.set_color(Color(0.62, 0.62, 0.62, 1.0))
				s.set_uv(Vector2(2300.0 + x * 134.0, 2100.0 + q.y * 85.0) / Vector2(4096, 3072))      # "manto", en el atlas (arte/normandos/atlas.py)
				s.set_uv2(Vector2(0.0, 1.0))
				s.add_vertex(Vector3(x * PANO.x, (q.y - 0.5) * PANO.y * (1.0 - 0.35 * x), 0.0))
	_pano = s.commit()
