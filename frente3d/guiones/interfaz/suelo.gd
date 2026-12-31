# Lo que se dibuja sobre el terreno: el anillo de cada unidad elegida, el contorno de lo construido, a dónde se mandó y la figura de
# lo que se va a construir, casillero por casillero; y por dónde va lo elegido. Sigue las lomas. GPL-3.0-or-later. Parte de 7k-moderno.
class_name SueloInterfaz
extends Node3D

const ALTO := 0.05
const PIEZA := 6.0             # casilleros, lo más largo de una pieza de ruta: ver ruta.gdshader
# El color de cada punto, sin luz; y nada donde lo tapa un informe, que deja ver el mundo y no las marcas
const PINTURA := "shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;
uniform vec4 tapado;
void vertex() { COLOR.rgb = mix(pow((COLOR.rgb + 0.055) / 1.055, vec3(2.4)), COLOR.rgb / 12.92, lessThan(COLOR.rgb, vec3(0.04045))); }
void fragment() {
	if (all(greaterThan(SCREEN_UV, tapado.xy)) && all(lessThan(SCREEN_UV, tapado.zw))) { discard; }
	ALBEDO = COLOR.rgb;
	ALPHA = COLOR.a;
}"

var mapa: Mapa3D

var _anillos := MultiMeshInstance3D.new()
var _planos := MeshInstance3D.new()
var _rutas := MultiMeshInstance3D.new()
var _malla := ImmediateMesh.new()
var _cuantos := 0
var _abierta := false
var _tapado := Vector4.ZERO

static var _pintura: Shader


func _init() -> void:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = _anillo()
	mm.instance_count = 64
	mm.custom_aabb = AABB(Vector3(-110, -3, -110), Vector3(220, 14, 220))
	_anillos.multimesh = mm
	_anillos.material_override = _material(1)
	_planos.mesh = _malla
	_planos.material_override = _material(0)
	var rr := MultiMesh.new()
	rr.transform_format = MultiMesh.TRANSFORM_3D
	rr.use_custom_data = true
	rr.mesh = _cinta()
	rr.custom_aabb = mm.custom_aabb
	rr.instance_count = 1
	rr.visible_instance_count = 0
	_rutas.multimesh = rr
	var m := ShaderMaterial.new()
	m.shader = load("res://sombreadores/ruta.gdshader")
	m.set_shader_parameter("tapado", Vector4.ZERO)
	m.set_shader_parameter("color", TemaInterfaz.VERDE)
	m.set_shader_parameter("agua", Mapa3D.AGUA)
	m.render_priority = 1                # después del agua
	_rutas.material_override = m
	_rutas.add_to_group("se_ensaya")
	for n: GeometryInstance3D in [_anillos, _planos, _rutas]:
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(n)
	_anillos.add_to_group("se_ensaya")      # ver _ensayar(), en entidades3d.gd: elegir por primera vez no tiene que parar la imagen


static func _material(prioridad: int) -> ShaderMaterial:
	if _pintura == null:
		_pintura = Shader.new()
		_pintura.code = PINTURA
	var m := ShaderMaterial.new()
	m.shader = _pintura
	m.set_shader_parameter("tapado", Vector4.ZERO)
	m.render_priority = prioridad
	return m


# Radio 1, con los bordes difuminados y un filo oscuro para que se vea sobre el pasto claro
static func _anillo() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var perfil := [[0.80, Color(0, 0, 0, 0.0)], [0.86, Color(0, 0, 0, 0.40)], [0.875, Color(1, 1, 1, 1)], [0.95, Color(1, 1, 1, 1)], [0.965, Color(0, 0, 0, 0.40)], [1.03, Color(0, 0, 0, 0.0)]]
	const LADOS := 40
	for k in LADOS:
		var a := Vector3(sin(TAU * k / LADOS), 0, cos(TAU * k / LADOS))
		var b := Vector3(sin(TAU * (k + 1) / LADOS), 0, cos(TAU * (k + 1) / LADOS))
		for j in perfil.size() - 1:
			var p: Array = perfil[j]
			var q: Array = perfil[j + 1]
			for v in [[a * p[0], p[1]], [a * q[0], q[1]], [b * q[0], q[1]], [a * p[0], p[1]], [b * q[0], q[1]], [b * p[0], p[1]]]:
				st.set_color(v[1])
				st.add_vertex(v[0])
	return st.commit()


# De 0 a 1 a lo largo, partida para que siga las lomas; UV: a lo largo y de lado a lado
static func _cinta() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	const PARTES := 24
	for k in PARTES:
		var a := float(k) / PARTES
		var b := float(k + 1) / PARTES
		for v: Vector2 in [Vector2(a, 0), Vector2(b, 0), Vector2(b, 1), Vector2(a, 0), Vector2(b, 1), Vector2(a, 1)]:
			st.set_uv(v)
			st.add_vertex(Vector3(v.x, 0, v.y * 2.0 - 1.0))
	return st.commit()


## Un tramo recto, en el mundo, partido en piezas y agregado a "filas". "falta": lo que queda desde su final hasta llegar. Se corta desde el final: así, al avanzar
## la unidad, cambia sólo la primera.
static func tramo(filas: PackedFloat32Array, a: Vector2, b: Vector2, falta: float, de_paso: bool) -> void:
	var largo := a.distance_to(b)
	if largo < 0.01:
		return
	var van := ceili(largo / PIEZA)
	var va := (b - a) / largo
	for k in range(van - 1, -1, -1):
		var d := b - va * minf(PIEZA * (k + 1), largo)
		var mide := minf(PIEZA * (k + 1), largo) - PIEZA * k
		var x := va * mide
		filas.append_array([x.x, 0, -va.y, d.x, 0, 1, 0, 0, x.y, 0, va.x, d.y, falta + PIEZA * k + mide, mide, float(de_paso), 0])


## Las piezas de todas las rutas, ya juntas. "fuerza": con muchas, cada una se ve menos.
func rutas(filas: PackedFloat32Array, fuerza: float) -> void:
	var son := filas.size() / 16
	var mm := _rutas.multimesh
	if son > mm.instance_count or son * 4 < mm.instance_count and mm.instance_count > 64:
		mm.instance_count = maxi(son + son / 2, 16)
	if son:
		var todas := filas.duplicate()
		todas.resize(mm.instance_count * 16)
		mm.buffer = todas
	mm.visible_instance_count = son
	(_rutas.material_override as ShaderMaterial).set_shader_parameter("fuerza", fuerza)


## Cuántas piezas de ruta se dibujan. Para la prueba.
func piezas_de_ruta() -> int:
	return _rutas.multimesh.visible_instance_count


## Dónde no se pinta: detrás de esa hoja, si se la ve. "pantalla", su medida en puntos.
func tapar(hoja: Control, pantalla: Vector2) -> void:
	var r := hoja.get_global_rect() if hoja.visible else Rect2()
	var va := Vector4(r.position.x / pantalla.x, r.position.y / pantalla.y, r.end.x / pantalla.x, r.end.y / pantalla.y)
	if va != _tapado:
		_tapado = va
		for m: ShaderMaterial in [_anillos.material_override, _planos.material_override, _rutas.material_override]:
			m.set_shader_parameter("tapado", va)


func empezar() -> void:
	_cuantos = 0
	_malla.clear_surfaces()
	_abierta = false


func terminar() -> void:
	if _abierta:
		_malla.surface_end()
	_anillos.multimesh.visible_instance_count = _cuantos


## x, z en el mundo.
func anillo(donde: Vector3, radio: float, color: Color) -> void:
	var mm := _anillos.multimesh
	if _cuantos >= mm.instance_count:
		var antes := []
		for k in _cuantos:
			antes.append([mm.get_instance_transform(k), mm.get_instance_color(k)])
		mm.instance_count *= 2           # vacía todo
		for k in _cuantos:
			mm.set_instance_transform(k, antes[k][0])
			mm.set_instance_color(k, antes[k][1])
	# acostado sobre la pendiente
	var dx := Vector3(0.6, mapa.altura(donde.x + 0.3, donde.z) - mapa.altura(donde.x - 0.3, donde.z), 0)
	var dz := Vector3(0, mapa.altura(donde.x, donde.z + 0.3) - mapa.altura(donde.x, donde.z - 0.3), 0.6)
	var b := Basis(dx.normalized(), dz.cross(dx).normalized(), dz.normalized())
	mm.set_instance_transform(_cuantos, Transform3D(b.scaled_local(Vector3(radio, 1, radio)), donde + Vector3.UP * ALTO))
	mm.set_instance_color(_cuantos, color)
	_cuantos += 1


func _punto(x: float, z: float, color: Color, minimo: float) -> void:
	if not _abierta:
		_malla.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
		_abierta = true
	_malla.surface_set_color(color)
	_malla.surface_add_vertex(Vector3(x, maxf(mapa.altura(x, z), minimo) + ALTO, z))


func _banda(a: Vector2, b: Vector2, c: Vector2, d: Vector2, color: Color, minimo: float) -> void:
	for p: Vector2 in [a, b, c, a, c, d]:
		_punto(p.x, p.y, color, minimo)


## El contorno de una planta, en casilleros.
func contorno(h: Rect2, color: Color, grosor := 0.09) -> void:
	var m := Rect2(h.position - Vector2.ONE * Mapa3D.MITAD, h.size)
	for borde: Array in [[Color(0, 0, 0, 0.45), grosor * 1.7, 0.0], [color, grosor, grosor * 0.35]]:
		var g: float = borde[1]
		var r := m.grow(-borde[2])
		var pasos := int(maxf(h.size.x, h.size.y)) * 2
		for k in pasos:
			var a := float(k) / pasos
			var b := float(k + 1) / pasos
			for lado: Array in [[r.position, Vector2(r.size.x, 0), Vector2(0, g)], [Vector2(r.position.x, r.end.y - g), Vector2(r.size.x, 0), Vector2(0, g)],
					[r.position, Vector2(0, r.size.y), Vector2(g, 0)], [Vector2(r.end.x - g, r.position.y), Vector2(0, r.size.y), Vector2(g, 0)]]:
				_banda(lado[0] + lado[1] * a, lado[0] + lado[1] * b, lado[0] + lado[1] * b + lado[2], lado[0] + lado[1] * a + lado[2], borde[0], Mapa3D.AGUA)


## Un casillero pintado.
func casillero(c: Vector2i, color: Color) -> void:
	var p := Vector2(c) - Vector2.ONE * Mapa3D.MITAD
	for a in 2:
		for b in 2:
			var q := p + Vector2(a, b) * 0.5
			_banda(q, q + Vector2(0.5, 0), q + Vector2(0.5, 0.5), q + Vector2(0, 0.5), color, Mapa3D.AGUA)
