# Lo que los barcos dejan alrededor: la espuma y la estela en el agua (sombreadores/estela.gdshader), el remolino del que se hunde y el humo de los cañones,
# que sale de las bocas de la banda que tiró. Es sólo aspecto: sale de lo que entidades3d.gd ya dibuja, y no pregunta nada más a la simulación.
#
# Cuánto mide cada casco a flote y dónde están sus bocas lo dice el .tres del modelo (metadata/flota y metadata/bocas, que escribe arte/unidades/barco_piezas.py);
# un barco que no los tiene no deja nada. Dos órdenes de dibujo, y ninguna si no hay barcos a la vista.
# 7k-moderno. GPL-3.0-or-later.
class_name Estelas3D
extends Node3D

const POR_UNO := 20                  # lo de Tropa: 12 de posición, 4 de color, 4 propios
const ARRANCA := 0.9                 # segundos que tarda en formarse la estela, y en irse
const REMOLINO := 3.6                # lo que dura el del que se hundió
const HUMO := 1.5
const AL_RAS := 0.012                # por encima del agua

var _agua := nodo("res://sombreadores/estela.gdshader", {"olas": "res://arte/terreno/agua.png"}, _plano())
var _humo := nodo("res://sombreadores/humo_de_canon.gdshader", {"humo": "res://arte/normandos/humo_color.webp"}, QuadMesh.new())
var _ficha := {}                     # nombre -> {flota, bocas}
var _marcha := {}                    # id -> cuánta estela lleva, de 0 a 1
var _hundidos := {}                  # id -> {cual, donde, hace}
var _tiros: Array[Dictionary] = []   # {donde, va, hace, azar, talla}
var _vistos := {}                    # proyectiles que ya salieron
var _aca := {}                       # id -> [nombre, dónde]: los barcos de este cuadro
var _bandas := {}                    # id -> por cuál tiró la última vez: 1 babor, -1 estribor


func _ready() -> void:
	add_child(_agua)
	add_child(_humo)


func empezar() -> void:
	_aca.clear()
	_agua.set_meta("cuantos", 0)
	_humo.set_meta("cuantos", 0)


## Un barco en este cuadro. nombre = el de su modelo; donde = dónde se dibujó; hundiendose = si ya está cayendo.
func barco(id: int, nombre: String, donde: Transform3D, anda: bool, hundiendose: bool, delta: float) -> void:
	var f := ficha(nombre)
	if not f.has("flota"):
		return
	if hundiendose:
		if not _hundidos.has(id):
			_hundidos[id] = {"cual": f, "donde": donde, "hace": 0.0, "marcha": _marcha.get(id, 0.0)}
		return
	_aca[id] = [nombre, donde]
	var m := move_toward(_marcha.get(id, 1.0 if anda else 0.0), 1.0 if anda else 0.0, delta / ARRANCA)
	_marcha[id] = m
	_poner_agua(f, donde, m, -1.0)


## Por qué banda tira: el juego pone el barco de costado, y el blanco puede quedar de cualquiera de los dos lados.
func banda(id: int) -> float:
	return _bandas.get(id, 1.0)


## Los proyectiles que acaban de salir de un barco: el humo va en las bocas de esa banda. Después de poner a todos los barcos.
func tiros(proyectiles: PackedInt32Array) -> void:
	var quedan := {}
	for i in range(0, proyectiles.size(), Simulacion.PROYECTIL_CAMPOS):
		var id := proyectiles[i + Simulacion.PROYECTIL_ID]
		quedan[id] = true
		if _vistos.has(id) or char(proyectiles[i + Simulacion.PROYECTIL_CLASE]) != "P" or proyectiles[i + Simulacion.PROYECTIL_PASO] > 3:
			continue
		var origen := Vector2(Entidades3D.mundo(proyectiles[i + Simulacion.PROYECTIL_ORIGEN_X]), Entidades3D.mundo(proyectiles[i + Simulacion.PROYECTIL_ORIGEN_Y]))
		var va := Vector2(proyectiles[i + Simulacion.PROYECTIL_DESTINO_X] - proyectiles[i + Simulacion.PROYECTIL_ORIGEN_X],
				proyectiles[i + Simulacion.PROYECTIL_DESTINO_Y] - proyectiles[i + Simulacion.PROYECTIL_ORIGEN_Y])
		for barco: int in _aca:
			var t: Transform3D = _aca[barco][1]
			if ficha(_aca[barco][0]).has("bocas") and Vector2(t.origin.x, t.origin.z).distance_squared_to(origen) < 1.0:
				_bandas[barco] = 1.0 if Vector2(t.basis.x.x, t.basis.x.z).dot(va) > 0.0 else -1.0
				_andanada(ficha(_aca[barco][0]), t, _bandas[barco], id)
				break
	_vistos = quedan


# El azar sale del número del proyectil: la misma partida se ve igual dos veces
func _andanada(f: Dictionary, t: Transform3D, banda: float, cual: int) -> void:
	var azar := RandomNumberGenerator.new()
	azar.seed = cual
	for boca: Vector3 in f.get("bocas", []):
		var p := Vector3(boca.x * banda, boca.y, boca.z)
		for k in 2:
			_tiros.append({"donde": t * p, "va": t.basis.x * banda * (0.55 - 0.30 * k) + Vector3(0.03, 0.16 + 0.05 * k, 0), "hace": -azar.randf() * 0.05, "azar": azar.randf(),
					"talla": 0.15 + 0.05 * azar.randf()})


## Después de poner a todos. delta = 0 en pausa.
func subir(delta: float) -> void:
	for id: int in _hundidos.keys():
		var h: Dictionary = _hundidos[id]
		h.hace += delta
		if h.hace > REMOLINO:
			_hundidos.erase(id)
			_marcha.erase(id)
			_bandas.erase(id)
		else:
			_poner_agua(h.cual, h.donde, h.marcha, h.hace)
	for de: Dictionary in [_marcha, _bandas]:      # los que entraron a un puerto o quedaron lejos: si vuelven, empiezan de nuevo
		if de.size() > 2 * _aca.size() + 16:
			for id: int in de.keys():
				if not _aca.has(id) and not _hundidos.has(id):
					de.erase(id)
	var siguen: Array[Dictionary] = []
	for q in _tiros:
		q.hace += delta
		if q.hace < HUMO:
			siguen.append(q)
			if q.hace >= 0.0:
				var s: float = q.hace / HUMO
				var lugar: Vector3 = q.donde + q.va * (1.0 - exp(-4.0 * s)) * 0.55
				poner(_humo, Transform3D(Basis().scaled(Vector3.ONE * q.talla * (0.75 + 2.4 * sqrt(s))), lugar), Color.WHITE, Color(s, q.azar, 0, 0))
	_tiros = siguen
	subir_uno(_agua)
	subir_uno(_humo)


func ficha(nombre: String) -> Dictionary:
	if not _ficha.has(nombre):
		var r := {}
		var ruta := Unidades.CARPETA + nombre + ".tres"
		if ResourceLoader.exists(ruta):
			var m := load(ruta)
			for que in ["flota", "bocas"]:
				if m.has_meta(que):
					r[que] = m.get_meta(que)
		_ficha[nombre] = r
	return _ficha[nombre]


func _poner_agua(f: Dictionary, donde: Transform3D, marcha: float, muere: float) -> void:
	var c: Vector4 = f.flota
	poner(_agua, Transform3D(donde.basis, Vector3(donde.origin.x, Mapa3D.AGUA + AL_RAS, donde.origin.z)), Color(c.x, c.y, c.z, c.w), Color(marcha, muere, 0, 0))


# Estos tres los usa también tiros3d.gd: poner uno en la tanda, mandarla a la placa, y hacer el nodo que la dibuja
static func poner(n: MultiMeshInstance3D, t: Transform3D, c: Color, propio: Color) -> void:
	var i: int = n.get_meta("cuantos")
	var d: PackedFloat32Array = n.get_meta("datos")
	var k := i * POR_UNO
	if k >= d.size():
		d.resize(maxi(d.size() * 2, 16 * POR_UNO))
	var b := t.basis
	d[k] = b.x.x; d[k + 1] = b.y.x; d[k + 2] = b.z.x; d[k + 3] = t.origin.x
	d[k + 4] = b.x.y; d[k + 5] = b.y.y; d[k + 6] = b.z.y; d[k + 7] = t.origin.y
	d[k + 8] = b.x.z; d[k + 9] = b.y.z; d[k + 10] = b.z.z; d[k + 11] = t.origin.z
	d[k + 12] = c.r; d[k + 13] = c.g; d[k + 14] = c.b; d[k + 15] = c.a
	d[k + 16] = propio.r; d[k + 17] = propio.g; d[k + 18] = propio.b; d[k + 19] = propio.a
	n.set_meta("datos", d)
	n.set_meta("cuantos", i + 1)


static func subir_uno(n: MultiMeshInstance3D) -> void:
	var cuantos: int = n.get_meta("cuantos")
	n.visible = cuantos > 0
	if cuantos:
		var d: PackedFloat32Array = n.get_meta("datos")
		if n.multimesh.instance_count * POR_UNO != d.size():
			n.multimesh.instance_count = d.size() / POR_UNO
		n.multimesh.buffer = d
		n.multimesh.visible_instance_count = cuantos


# De casi dos casilleros delante de la proa a cuatro detrás: ahí entra la estela entera
static func _plano() -> PlaneMesh:
	var p := PlaneMesh.new()
	p.size = Vector2(3.0, 6.0)
	p.center_offset = Vector3(0, 0, -1.3)
	return p


static func nodo(sombreador: String, texturas: Dictionary, malla: Mesh) -> MultiMeshInstance3D:
	var m := ShaderMaterial.new()
	m.shader = load(sombreador) if sombreador else null
	m.render_priority = 1              # después del agua, que también es transparente
	for que: String in texturas:
		m.set_shader_parameter(que, load(texturas[que]))
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = malla
	mm.custom_aabb = AABB(Vector3(-110, -3, -110), Vector3(220, 14, 220))
	var n := MultiMeshInstance3D.new()
	n.multimesh = mm
	n.material_override = m
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	n.visible = false
	n.set_meta("cuantos", 0)
	n.set_meta("datos", PackedFloat32Array())
	return n
