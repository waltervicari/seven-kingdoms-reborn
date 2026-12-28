# La construcción de todo edificio que no trae la suya (ni nodo "Obra" ni método obra()): se arma sola con el modelo terminado. El modelo sube de abajo
# hacia arriba, de a pedazos, detrás de un andamio de palos y tablas que sigue el contorno y el alto de cada parte, va un piso más arriba que la obra y
# al final se desarma de arriba para abajo: así el edificio terminado no aparece de golpe. Las tres etapas del 2D son un tercio cada una: el pie y el
# primer piso del andamio; las paredes a medio hacer; y los techos, con el andamio entero.
# La pone y la saca edificio3d.gd: ninguna escena tiene que escribir nada. El que tiene su obra por piezas no pasa por acá.
#
# Cómo se corta: las mallas llevan, mientras dura, el mismo material con otro sombreador, que sale de edificio.gdshader con dos agregados (se ve también
# el lado de adentro, de madera en bruto, y lo que pasa de "corte" no se dibuja). El de todos los días no cambia ni paga nada. GPL-3.0-or-later. Parte de 7k-moderno.
class_name ObraSola
extends MeshInstance3D

const CASI := 0.90               # con cuánto avance tiene ya casi todo, menos lo que sobresale: las puntas, una chimenea
const LISTO := 0.94              # y con cuánto llega arriba de todo
const DESARMA := 0.93            # y desde cuándo se desarma el andamio
const PISO := 0.52               # casilleros de un piso del andamio al otro
const ASOMA := 0.20              # lo que los palos pasan del último piso
const TRAMO := 0.72              # entre un palo y el siguiente; en uno grande y alto, más, hasta que entre en TOPE
const TOPE := 2800               # triángulos del andamio: la prueba acepta 3.000
const AFUERA := 0.11             # del andamio a la pared
const CELDA := 0.25              # la cuadrícula con la que se mira el contorno del modelo
# las franjas del atlas de base (arte/normandos/atlas.py): x, y, ancho y alto en píxeles, y cuántos píxeles son un casillero
const ATLAS := Vector2(4096, 3072)
const PX := 448.0
const VIGA := Rect2(0, 1728, 2048, 96)
const TABLON := Rect2(0, 2368, 2048, 256)
const PIEDRA := Rect2(3072, 1728, 1024, 96)
const MADERA := "res://arte/normandos/normando.tres"

static var _cortados := {}       # material -> el mismo, con el sombreador de la obra
static var _sombreadores := {}   # sombreador -> el de la obra
static var _andamios := {}       # escena -> [la malla, hasta dónde llega, y hasta dónde el grueso]

var alto := 1.0                  # hasta dónde llega el modelo, en casilleros
var grueso := 1.0                # y hasta dónde casi todo: por encima quedan sólo las puntas
var hasta := 0.0                 # por dónde va
var avance := 0.0

var _alto_andamio := 1.0
var _mallas: Array[MeshInstance3D] = []
var _pie: PackedFloat32Array = []        # a qué altura tiene su origen cada una
var _apagados: Array[Node3D] = []
var _enteros := {}               # lo que no se corta, como un toldo que mueve el viento -> [sus capas, a qué altura llega]. La bandera, recién al final


static func hace_falta(e: Edificio3D) -> bool:
	return not e.has_method("obra") and not e.has_node("Obra")


func _init(e: Edificio3D) -> void:
	name = "ObraSola"
	var partes: Array[Node3D] = [e.get_node("Modelo")]
	if e._lejos:
		partes.append(e._lejos)
	for de in partes:
		for m in _mallas_de(de):
			if _se_corta(m):
				_mallas.append(m)
				_pie.append(_respecto(m, de).origin.y)
				for s in m.mesh.get_surface_count():
					m.set_surface_override_material(s, _cortar(m.get_active_material(s)))
			else:
				_enteros[m] = [m.layers, INF if m.name.begins_with("bandera") else (_respecto(m, de) * m.get_aabb()).end.y]
	for h: Node in partes[0].get_children():      # las antorchas y el humo que acompañan siempre al terminado
		if h is Node3D and h.visible and not _mallas.any(func(m: MeshInstance3D) -> bool: return m == h or h.is_ancestor_of(m)):
			_apagados.append(h)
			h.visible = false
	var clave := e.scene_file_path if e.scene_file_path else str(e.modelo_lejos)
	if e.scene_file_path == "" or not _andamios.has(clave):
		_andamios[clave] = _armar(partes[-1], e)
	alto = _andamios[clave][1]
	grueso = _andamios[clave][2]
	mesh = _andamios[clave][0]
	_alto_andamio = mesh.get_aabb().end.y + 0.1
	set_surface_override_material(0, _cortar(load(MADERA)))
	mostrar(0.0)


func mostrar(cuanto: float) -> void:
	avance = cuanto
	hasta = 0.02 + grueso * minf(avance / CASI, 1.0) + (alto - grueso) * clampf((avance - CASI) / (LISTO - CASI), 0.0, 1.0) + (0.0 if avance < LISTO else 1.0)
	for k in _mallas.size():
		_mallas[k].set_instance_shader_parameter("corte", hasta - _pie[k])
	for m: GeometryInstance3D in _enteros:
		m.layers = _enteros[m][0] if hasta > _enteros[m][1] else 0
	# el andamio: hasta el piso desde donde se llega a lo que se está haciendo. El que sigue sube de a poco, un rato antes de que haga falta
	var va := minf(hasta, alto) / PISO
	var pisos := maxf(floorf(va) + smoothstep(0.3, 0.8, va - floorf(va)), smoothstep(0.0, 0.05, avance))
	var suyo := minf(pisos * (PISO + ASOMA * minf(1.0, 1.0 / maxf(pisos, 1.0))), _alto_andamio)
	set_instance_shader_parameter("corte", suyo * (1.0 - smoothstep(DESARMA, 0.995, avance)))


## Terminado: todo como estaba.
func terminar() -> void:
	for m in _mallas:
		for s in m.mesh.get_surface_count():
			m.set_surface_override_material(s, null)
	for m: GeometryInstance3D in _enteros:
		m.layers = _enteros[m][0]
	for n in _apagados:
		n.visible = true


static func _mallas_de(n: Node3D) -> Array[MeshInstance3D]:
	var r: Array[MeshInstance3D] = []
	if n is MeshInstance3D:
		r.append(n)
	for m: MeshInstance3D in n.find_children("*", "MeshInstance3D", true, false):
		r.append(m)
	return r


static func _se_corta(m: MeshInstance3D) -> bool:
	for s in m.mesh.get_surface_count():
		var de := m.get_active_material(s) as ShaderMaterial
		if de == null or de.shader == null or de.shader.resource_path.get_file() != "edificio.gdshader":
			return false
	return not m.name.begins_with("bandera")


static func _respecto(n: Node3D, de: Node3D) -> Transform3D:
	var t := Transform3D()
	while n != de:
		t = n.transform * t
		n = n.get_parent()
	return t


# ---------- el corte

static func _cortar(de: ShaderMaterial) -> ShaderMaterial:
	if not _cortados.has(de):
		if not _sombreadores.has(de.shader):
			_sombreadores[de.shader] = _sombreador(de.shader)
		var m: ShaderMaterial = de.duplicate()
		m.shader = _sombreadores[de.shader]
		_cortados[de] = m
	return _cortados[de]


# Sale del de siempre, y no de una copia: lo que se le cambie a uno le cambia al otro
static func _sombreador(de: Shader) -> Shader:
	const ADENTRO := """
	// de a pedazos: cada columna de un sexto de casillero termina en su propia hilada
	vec3 aca = (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz - MODEL_MATRIX[3].xyz;
	vec2 col = floor(aca.xz * 6.0 + 0.013);
	float suerte = fract(sin(dot(col, vec2(12.9898, 78.233))) * 43758.5453);
	if (aca.y > (floor((corte - 0.16 * suerte) / 0.11 + suerte) + 1.0 - suerte) * 0.11) { discard; }
"""
	# por dentro, tablas en bruto. Con el color de afuera, por oscuro que sea el techo o la roca, a la distancia de juego se ve negro como un agujero: casi
	# siempre está en sombra. Lo que el modelo pinta de negro para que parezca hondo, como la boca de la mina, también, mientras se le ve el borde cortado
	const POR_DENTRO := """
	float luz_de_afuera = dot(ALBEDO, vec3(0.3, 0.59, 0.11));
	float dentro = FRONT_FACING ? (1.0 - smoothstep(0.006, 0.020, luz_de_afuera)) * (1.0 - smoothstep(0.30, 0.65, corte - aca.y)) : 1.0;
	float fila = aca.y * 13.0;
	float suya = fract(sin(floor(fila) * 12.9898 + floor((aca.x + aca.z) * 1.9 + floor(fila) * 0.37) * 78.233) * 43758.5453);
	vec3 tablas = vec3(0.235, 0.150, 0.085) * (0.62 + 0.60 * suya) * mix(0.35, 1.0, smoothstep(0.02, 0.16, fract(fila))) * (0.7 + min(luz_de_afuera, 0.5));
	ALBEDO = mix(ALBEDO, tablas, dentro);
	AO = mix(AO, max(AO, 0.8), dentro);
	METALLIC *= 1.0 - dentro;
	ROUGHNESS = mix(ROUGHNESS, 0.9, dentro);
"""
	var s := Shader.new()
	var t := de.code.replace("#include \"", "#include \"" + de.resource_path.get_base_dir() + "/").replace(de.resource_path.get_base_dir() + "/res://", "res://")
	if not "cull_back" in t or not "void fragment() {" in t:
		push_error(de.resource_path, ": no encuentro dónde cortar para la obra")
	t = t.replace("cull_back", "cull_disabled")
	var k := t.find("void fragment() {")
	var cuerpo := t.substr(k).replace("void fragment() {", "void fragment() {" + ADENTRO)
	var fin := cuerpo.rfind("}")
	cuerpo = cuerpo.substr(0, fin) + POR_DENTRO + "}\n"
	s.code = t.substr(0, k) + "instance uniform float corte = 1000.0;\n\n" + cuerpo
	return s


# ---------- el andamio

# Devuelve [malla, hasta dónde llega el modelo, y a qué altura ya está el 97 % de su superficie]
static func _armar(modelo: Node3D, e: Edificio3D) -> Array:
	# cuánto mide el modelo en cada casilla de la cuadrícula
	var n := Vector2i(e.huella) * int(1.0 / CELDA) + Vector2i(4, 4)
	var medio := Vector2(n) * CELDA / 2.0
	var altos := PackedFloat32Array()
	altos.resize(n.x * n.y)
	var tope := 0.0
	var por_altura := PackedFloat32Array()      # cuánta superficie hay cada 5 centésimos
	por_altura.resize(200)
	var superficie := 0.0
	for m in _mallas_de(modelo):
		if m.name.begins_with("bandera") or m.name.begins_with("dano") or m.get_parent() is Antorcha:
			continue
		var t := _respecto(m, modelo)
		var caras := m.mesh.get_faces()
		for k in range(0, caras.size(), 3):
			var a := t * caras[k]
			var b := t * caras[k + 1]
			var c := t * caras[k + 2]
			var arriba := maxf(a.y, maxf(b.y, c.y))
			tope = maxf(tope, arriba)
			var cuanta := (b - a).cross(c - a).length()
			por_altura[clampi(int((a.y + b.y + c.y) / 0.15), 0, 199)] += cuanta
			superficie += cuanta
			for q: Vector3 in [a, b, c, (a + b + c) / 3.0]:
				var i := clampi(int((q.x + medio.x) / CELDA), 0, n.x - 1) + clampi(int((q.z + medio.y) / CELDA), 0, n.y - 1) * n.x
				altos[i] = maxf(altos[i], q.y)
	var h := func(x: int, z: int) -> float: return altos[z * n.x + x] if x >= 0 and z >= 0 and x < n.x and z < n.y else 0.0
	var en_el_agua := e.modelo >= 13       # el puerto
	var todo := _rueda(h, n, 0.25, medio)
	var torre := _rueda(h, n, tope * 0.62, medio)
	var tramo := TRAMO
	var malla: ArrayMesh
	while true:
		var s := SurfaceTool.new()
		s.begin(Mesh.PRIMITIVE_TRIANGLES)
		var azar := RandomNumberGenerator.new()
		azar.seed = 1066 + int(tope * 1000.0)
		_anillo(s, azar, todo, h, n, medio, -0.62 if en_el_agua else -0.05, tope, Vector2(e.huella) / 2.0, tramo)
		# una torre que sale del medio lleva además el suyo, pegado
		if tope > 1.3 and torre.has_area() and torre.get_area() < todo.get_area() * 0.55:
			_anillo(s, azar, torre, h, n, medio, -0.62 if en_el_agua else -0.05, tope, Vector2(e.huella) / 2.0, tramo)
		if not en_el_agua:
			_acopio(s, azar, h, n, medio)
		s.set_material(load(MADERA))
		s.generate_tangents()
		malla = s.commit()
		if malla.surface_get_array_len(0) / 3 <= TOPE or tramo > 2.0:
			break
		tramo *= 1.2
	var casi := 0
	var suma := por_altura[0]
	while suma < superficie * 0.97 and casi < 199:
		casi += 1
		suma += por_altura[casi]
	return [malla, tope, minf((casi + 1) * 0.05, tope)]


# Lo que abarca todo lo que pasa de esa altura
static func _rueda(h: Callable, n: Vector2i, de: float, medio: Vector2) -> Rect2:
	var r := Rect2()
	for z in n.y:
		for x in n.x:
			if h.call(x, z) > de:
				var c := Rect2(Vector2(x, z) * CELDA - medio, Vector2.ONE * CELDA)
				r = r.merge(c) if r.has_area() else c
	return r


static func _anillo(s: SurfaceTool, azar: RandomNumberGenerator, r: Rect2, h: Callable, n: Vector2i, medio: Vector2, pie: float, tope: float, borde: Vector2, tramo: float) -> void:
	var q := r.grow(AFUERA)
	q = q.intersection(Rect2(-borde, borde * 2.0))
	var puntos: Array[Vector3] = []          # x, z y hasta dónde llega el palo
	var esquinas := [q.position, Vector2(q.end.x, q.position.y), q.end, Vector2(q.position.x, q.end.y)]
	for lado in 4:
		var a: Vector2 = esquinas[lado]
		var b: Vector2 = esquinas[(lado + 1) % 4]
		var adentro := (b - a).normalized().rotated(PI / 2.0)
		var cuantos := maxi(2, roundi(a.distance_to(b) / tramo))
		for k in cuantos:
			var c := a.lerp(b, float(k) / cuantos)
			# hasta 0,3 casilleros para adentro, el palo se arrima a la pared; y sube lo que mida lo que tiene cerca
			var entra := 0.0
			var alto_ := 0.0
			for paso in 5:
				var ahi := c + adentro * (paso * 0.125 + AFUERA)
				var mide := 0.0
				for d in [-1, 0, 1]:
					var o: Vector2 = (ahi + (b - a).normalized() * CELDA * d + medio) / CELDA
					mide = maxf(mide, h.call(int(o.x), int(o.y)))
				if mide < 0.25 and alto_ < 0.25 and k > 0:
					entra = minf(paso * 0.125, 0.3)
				alto_ = maxf(alto_, mide)
			c += adentro * entra
			puntos.append(Vector3(c.x, c.y, clampf(alto_ * 0.92, 0.45, tope)))
	for k in puntos.size():
		var a := puntos[k]
		var b := puntos[(k + 1) % puntos.size()]
		var antes := puntos[k - 1]
		var pisos := func(p: Vector3, o: Vector3) -> int: return maxi(1, roundi(maxf(p.z, o.z * 0.8) / PISO))
		var suben: int = pisos.call(a, b)
		var llega := maxi(suben, pisos.call(antes, a)) * PISO + ASOMA * azar.randf_range(0.6, 1.2)
		var torcido := Vector3(azar.randf_range(-0.02, 0.02), 0, azar.randf_range(-0.02, 0.02))
		_palo(s, azar, Vector3(a.x, pie, a.y), Vector3(a.x, llega, a.y) + torcido, 0.025, 0.018)
		var va := Vector3(b.x - a.x, 0, b.y - a.y)
		if va.length() < 0.12 or va.length() > tramo * 2.2:
			continue
		var de := Vector3(a.x, 0, a.y)
		var hacia := va.normalized()
		var adentro := Vector3(-hacia.z, 0, hacia.x)
		for piso in range(1, suben + 1):
			var y := piso * PISO
			var sale := hacia * 0.06
			_palo(s, azar, de - sale + Vector3.UP * (y - 0.04 + azar.randf_range(-0.02, 0.02)), de + va + sale + Vector3.UP * (y - 0.04 + azar.randf_range(-0.02, 0.02)), 0.016, 0.014)
			if azar.randf() < 0.9:             # el piso de tablas, despareja y a veces sin la segunda. Al frente, menos: es por donde se mira la obra
				for t in 2 if azar.randf() < (0.35 if hacia.x < -0.7 else 0.75) else 1:
					var corre := adentro * (0.040 + 0.080 * t) + hacia * azar.randf_range(-0.05, 0.05)
					_tabla(s, azar, de + corre + Vector3.UP * (y + 0.010 * t), de + va + corre + Vector3.UP * (y + azar.randf_range(-0.008, 0.012)), 0.074, 0.018)
			if (k + piso) % 3 == 0:            # la cruz
				_palo(s, azar, de + Vector3.UP * (y - PISO + 0.05), de + va + Vector3.UP * (y - 0.02), 0.013, 0.012)
		if k == puntos.size() * 5 / 8:         # una escalera, al frente
			_escalera(s, azar, de + va * 0.5 - adentro * 0.10 + Vector3.UP * pie, de + va * 0.5 + adentro * 0.05 + Vector3.UP * (PISO + 0.16), hacia)


static func _escalera(s: SurfaceTool, azar: RandomNumberGenerator, abajo: Vector3, arriba: Vector3, lado: Vector3) -> void:
	for d: float in [-0.075, 0.075]:
		_palo(s, azar, abajo + lado * d * 1.15, arriba + lado * d, 0.013, 0.012)
	for k in 6:
		var c := abajo.lerp(arriba, 0.14 + k * 0.145)
		_palo(s, azar, c - lado * 0.085, c + lado * 0.085, 0.010, 0.010)


# Tablas y piedras apiladas, en el lugar libre que haya más al frente
static func _acopio(s: SurfaceTool, azar: RandomNumberGenerator, h: Callable, n: Vector2i, medio: Vector2) -> void:
	var puestos := 0
	for z in range(n.y - 4, 1, -1):
		for x in range(2, n.x - 4):
			var libre := true
			for i in 3:
				for j in 2:
					libre = libre and h.call(x + i, z + j) < 0.03
			if not libre or puestos == 2 or (puestos == 1 and x < n.x / 2):
				continue
			var c := Vector3((x + 1.5) * CELDA - medio.x, 0.0, (z + 1) * CELDA - medio.y)
			for k in 7:
				if puestos == 0:
					var corre := Vector3(azar.randf_range(-0.04, 0.04), 0.012 + 0.024 * (k / 3), (k % 3 - 1) * 0.095)
					_tabla(s, azar, c + corre - Vector3(0.30, 0, 0), c + corre + Vector3(0.30, 0, azar.randf_range(-0.03, 0.03)), 0.085, 0.022)
				else:
					var lado := Vector3((k % 3 - 1) * 0.15 + 0.05 * (k / 3), 0.045 + 0.085 * (k / 3), azar.randf_range(-0.04, 0.04))
					_caja(s, c + lado - Vector3(0.062, 0, 0), c + lado + Vector3(0.062, 0, azar.randf_range(-0.02, 0.02)), Vector3.UP, 0.10, 0.085, PIEDRA, azar, 1.0)
			puestos += 1


static func _palo(s: SurfaceTool, azar: RandomNumberGenerator, a: Vector3, b: Vector3, abajo: float, arriba: float) -> void:
	_caja(s, a, b, Vector3(0.31, 0.2, 0.93) if absf((b - a).normalized().y) > 0.7 else Vector3.UP, abajo * 2.0, arriba * 2.0, VIGA, azar, 1.25)


static func _tabla(s: SurfaceTool, azar: RandomNumberGenerator, a: Vector3, b: Vector3, ancho: float, grueso: float) -> void:
	_caja(s, a, b, Vector3.UP, ancho, grueso, TABLON, azar, 0.88)


# Una caja de a hasta b. El color es el tono (0,5 = igual) y el alfa, la oclusión de lo que no va pintado: el contrato de arte/normandos/malla.py
static func _caja(s: SurfaceTool, a: Vector3, b: Vector3, arriba: Vector3, ancho: float, grueso: float, franja: Rect2, azar: RandomNumberGenerator, tono: float) -> void:
	var eje := (b - a).normalized()
	var lado := eje.cross(arriba).normalized()
	var sube := lado.cross(eje)
	var largo := minf(a.distance_to(b), franja.size.x / PX - 0.1)
	var u := azar.randf_range(0.02, franja.size.x / PX - largo - 0.03)
	var fila := 64.0 / PX if franja == TABLON else franja.size.y / PX
	var v := azar.randi() % int(franja.size.y / PX / fila + 0.01) * fila
	var claro := tono * azar.randf_range(0.80, 1.10) * 0.5
	var color := Color(claro, claro * 0.97, claro * 0.93, 0.44)
	for cara in 5 if franja == VIGA else 6:      # la punta de abajo de un palo no se ve nunca
		var nor: Vector3 = [sube, -sube, lado, -lado, eje, -eje][cara]
		var x: Vector3 = [lado, lado, sube, sube, lado, lado][cara] * ([ancho, ancho, grueso, grueso, ancho, ancho][cara] / 2.0)
		var mide: float = x.length() * 2.0
		var y: Vector3 = eje if cara < 4 else sube * grueso
		var c: Vector3 = nor * ([grueso, grueso, ancho, ancho, 0.0, 0.0][cara] / 2.0)
		var p := [a + c - x, b + c - x, b + c + x, a + c + x] if cara < 4 else [(b if cara == 4 else a) - x - y / 2.0, (b if cara == 4 else a) + x - y / 2.0, (b if cara == 4 else a) + x + y / 2.0, (b if cara == 4 else a) - x + y / 2.0]
		var uv := [Vector2(u, v), Vector2(u + largo, v), Vector2(u + largo, v + minf(mide, fila) - 0.004), Vector2(u, v + minf(mide, fila) - 0.004)] if cara < 4 else [Vector2(u, v), Vector2(u + 0.05, v), Vector2(u + 0.05, v + 0.05), Vector2(u, v + 0.05)]
		var va := [0, 1, 2, 0, 2, 3]
		if (p[1] - p[0]).cross(p[2] - p[0]).dot(nor) > 0.0:       # Godot: el frente es el de las agujas del reloj
			va = [0, 2, 1, 0, 3, 2]
		for i: int in va:
			s.set_normal(nor)
			s.set_color(color)
			s.set_uv((franja.position + uv[i] * PX) / ATLAS)
			s.set_uv2(Vector2(0.002, 0.002))
			s.add_vertex(p[i])
