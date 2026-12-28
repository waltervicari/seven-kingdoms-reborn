# Pone en el mundo lo que repartió arte/terreno/mundo.py (árboles, arbustos, piedras, acantilado, flores) y el pasto.
# Todo va en MultiMesh por sectores: cerca, la malla buena; lejos, la liviana, que además da la sombra de las dos.
# GPL-3.0-or-later
class_name Vegetacion
extends Node3D

const CARPETA := "res://arte/terreno/"
const SECTOR := 16.0
const SECTOR_PASTO := 8.0
const CERCA := 40.0            # hasta acá, la malla buena: a la cámara de juego entra todo, así ningún árbol cambia a la vista (cuesta igual)

# tipo -> [archivo, prefijo de malla, variantes (0 = una sola, sin número), tiene versión de lejos, hasta dónde se ve, da sombra, grupo, y si la sombra la hace otra malla más liviana, cuál]
const COSAS := {
	"roble": ["arboles", "roble", 3, true, 0.0, true, "arboles"],
	"abedul": ["arboles", "abedul", 3, true, 0.0, true, "arboles"],
	"abeto": ["arboles", "abeto", 3, true, 0.0, true, "arboles"],
	"arbusto": ["matas", "arbusto", 3, false, 60.0, true, "arbustos"],
	"cuelga": ["matas", "cuelga", 3, false, 38.0, false, "pasto"],
	"piedra": ["rocas", "piedra", 4, false, 0.0, true, "piedras"],
	"canto": ["rocas", "canto", 5, false, 34.0, true, "cantos"],
	"lasca": ["rocas", "lasca", 4, false, 34.0, true, "cantos"],
	"mena": ["rocas", "mena", 3, false, 0.0, true, "piedras"],
	"helecho": ["matas", "helecho", 4, false, 34.0, false, "arbustos"],
	"flor": ["matas", "flor", 2, false, 34.0, false, "flores"],
	"mata": ["matas", "pasto_alto", 0, false, 38.0, false, "pasto"],
	"espiga": ["matas", "espiga", 2, false, 42.0, false, "pasto", "espiga_sombra"],
	"ortiga": ["matas", "ortiga", 2, false, 30.0, false, "pasto"],
	"llanten": ["matas", "llanten", 2, false, 26.0, false, "pasto"],
	"cardo": ["matas", "cardo", 2, false, 34.0, false, "pasto"],
	"brote": ["matas", "brote", 1, false, 38.0, false, "pasto"],
	"mies": ["matas", "mies", 2, false, 44.0, false, "pasto", "mies_sombra"],
	"nenufar": ["matas", "nenufar", 2, false, 44.0, false, "flores"],
	"junco": ["matas", "junco", 2, false, 60.0, true, "flores"],
	"tronco": ["matas", "tronco", 1, false, 0.0, true, "arbustos"],
}
# Lo que sólo hay en el terreno árido (arte/terreno/arido.py). Aparte, porque un pueblo tiene piezas suyas que se llaman igual, y las reconoce por no estar en COSAS
const DEL_ARIDO := {
	"acacia": ["arido", "acacia", 3, true, 0.0, true, "arboles"],
	"seco": ["arido", "seco", 3, true, 0.0, true, "arboles"],
	"cipres": ["arido", "cipres", 3, true, 0.0, true, "arboles"],
	"tocon": ["arido", "tocon", 3, true, 0.0, true, "arbustos"],
	"cardon": ["arido", "cardon", 3, true, 0.0, true, "arbustos"],
	"mato": ["arido", "mato", 3, false, 60.0, true, "arbustos"],
	"hueso": ["arido", "hueso", 2, false, 34.0, true, "cantos"],
}
# colores de las hojas por especie: instancia "fría" e instancia "cálida"
const HOJAS := {
	"roble": [Color(0.50, 0.54, 0.58), Color(0.80, 0.72, 0.66), 0.05],
	"abedul": [Color(0.60, 0.66, 0.62), Color(0.90, 0.74, 0.54), 0.08],
	"abeto": [Color(0.70, 0.76, 0.70), Color(0.92, 0.90, 0.72), 0.03],
	"arbusto": [Color(0.44, 0.51, 0.52), Color(0.72, 0.65, 0.56), 0.03],
	"helecho": [Color(0.50, 0.56, 0.46), Color(0.80, 0.70, 0.48), 0.03],
}
# y en los otros dos terrenos, donde la lámina es otra (arte/terreno/hojas_otras.py): la nieve casi sin teñir, y un verde apagado que en el ciprés va a naranja
const HOJAS_DE: Array[Dictionary] = [HOJAS, {
	"roble": [Color(0.84, 0.87, 0.92), Color(0.93, 0.93, 0.93), 0.03],
	"abedul": [Color(0.85, 0.88, 0.93), Color(0.94, 0.94, 0.95), 0.05],
	"abeto": [Color(0.82, 0.89, 0.97), Color(0.95, 0.94, 0.86), 0.02],
	"arbusto": [Color(0.80, 0.83, 0.88), Color(0.92, 0.91, 0.89), 0.02],
	"helecho": [Color(0.75, 0.74, 0.70), Color(0.92, 0.88, 0.80), 0.03],
}, {
	"roble": [Color(0.72, 0.76, 0.66), Color(0.96, 0.88, 0.70), 0.05],
	"abedul": [Color(0.66, 0.74, 0.60), Color(1.0, 0.80, 0.50), 0.07],
	"abeto": [Color(0.92, 0.76, 0.62), Color(1.18, 0.87, 0.58), 0.03],
	"arbusto": [Color(0.66, 0.70, 0.62), Color(0.92, 0.84, 0.66), 0.03],
	"helecho": [Color(0.72, 0.68, 0.56), Color(0.94, 0.86, 0.66), 0.03],
	"acacia": [Color(0.70, 0.75, 0.66), Color(0.97, 0.89, 0.70), 0.05],
	"cipres": [Color(0.56, 0.68, 0.52), Color(1.20, 0.66, 0.36), 0.03],
	"mato": [Color(0.66, 0.70, 0.60), Color(0.98, 0.84, 0.62), 0.03],
}]
const CANTOS := [Vector3(0.58, 0.57, 0.54), Vector3(0.44, 0.50, 0.60), Vector3(0.66, 0.60, 0.50)]
const PIEDRAS := [Vector3(0.70, 0.68, 0.64), Vector3(0.92, 0.92, 0.92), Vector3(0.80, 0.62, 0.42)]
# Lo que se dibuja con el sombreador de la corteza y no es un tronco parado común
const CORTEZAS := {
	"tronco": {"parado": 0.0},
	"seco": {"tinte": Vector3(1.75, 1.62, 1.38)},
	"tocon": {"tinte": Vector3(1.30, 1.18, 1.00)},
	"acacia": {"tinte": Vector3(1.35, 1.24, 1.06)},
	"cardon": {"lisa": 0.82, "tinte": Vector3(0.36, 0.55, 0.26)},
	"hueso": {"lisa": 0.9, "tinte": Vector3(2.30, 2.12, 1.76), "parado": 0.0},
}

@export var matas_por_celda := 25

var _mallas := {}
var _materiales := {}
var _repartos: Array[MultiMesh] = []      # las matas de pasto tupidas y las ralas: las mismas para todos los sectores
var _pastos: Array = []                   # [nodo, si es de las tupidas]
var _ralo := 0.0


func _ready() -> void:
	_leer_mallas()
	_acantilado()
	_sembrar()
	_pasto((get_node("../Terreno") as Terreno).mitad, 33.0, 38.0)


## La fila de esa cosa, sea de los tres terrenos o sólo del árido.
static func cosa(tipo: String) -> Array:
	return COSAS[tipo] if COSAS.has(tipo) else DEL_ARIDO[tipo]


func _leer_mallas() -> void:
	for a: String in ["arboles", "rocas", "matas"] + (["arido"] if Mundos3D.actual == Mundos3D.ARIDO else []):
		var e: Node = (load(CARPETA + a + ".glb") as PackedScene).instantiate()
		for n in e.find_children("*", "MeshInstance3D", true, false):
			_mallas[String(n.name)] = n.mesh
		e.free()


## La pared de roca viene hecha por sectores, con el centro de cada uno en su nombre.
func _acantilado() -> void:
	var e: Node = (load(CARPETA + "acantilado.glb") as PackedScene).instantiate()
	for n: MeshInstance3D in e.find_children("*", "MeshInstance3D", true, false):
		var k := String(n.name).split("_").slice(1)
		var m := Suelo3D.nodo_de_nucleo(n.mesh) if n.name.begins_with("nucleo") else Suelo3D.nodo_de_roca(n.mesh, _material("roca", "acantilado"))
		m.position = Vector3((int(k[0]) + 0.5) * SECTOR, 0, (int(k[1]) + 0.5) * SECTOR)
		m.add_to_group("piedras")
		add_child(m)
	e.free()


func _sembrar() -> void:
	var terreno: Terreno = get_node("../Terreno")
	var tipos: Array = terreno.datos.tipos
	var d := FileAccess.get_file_as_bytes(CARPETA + "mundo_objetos.bin").to_float32_array()
	var grupos := {}
	for i in range(0, d.size(), 8):
		var tipo: String = tipos[int(d[i])]
		var c: Array = COSAS[tipo]
		var k := [tipo, int(d[i + 7] * 997.0) % maxi(int(c[2]), 1), floori(d[i + 1] / SECTOR), floori(d[i + 3] / SECTOR)]
		if not grupos.has(k):
			grupos[k] = PackedInt32Array()
		grupos[k].append(i)
	for k in grupos:
		var c: Array = COSAS[k[0]]
		var centro := Vector3((k[2] + 0.5) * SECTOR, 0, (k[3] + 0.5) * SECTOR)
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = _malla("%s_%d" % [c[1], k[1]] if c[2] else c[1], k[0])
		mm.instance_count = grupos[k].size()
		for j in grupos[k].size():
			var i: int = grupos[k][j]
			var b := Basis(Vector3.UP, d[i + 4]).scaled(Vector3.ONE * d[i + 5])
			if k[0] == "canto":                    # recostado en la pendiente, más chato y nunca redondo
				b = _al_suelo(terreno, d[i + 1], d[i + 3]) * Basis(Vector3.UP, d[i + 4]).scaled(
						Vector3(1.0 + 0.35 * d[i + 6], 0.72 + 0.25 * d[i + 7], 1.0 - 0.15 * d[i + 6]) * d[i + 5])
			elif k[0] == "lasca":
				b = _al_suelo(terreno, d[i + 1], d[i + 3]) * b
			mm.set_instance_transform(j, Transform3D(b, Vector3(d[i + 1], d[i + 2], d[i + 3]) - centro))
			mm.set_instance_custom_data(j, Color(d[i + 6], d[i + 7], 0, 0))
		if c[3]:
			var lejos := mm.duplicate() as MultiMesh
			lejos.mesh = _malla("%s_%d_lejos" % [c[1], k[1]], k[0])
			_nodo(mm, centro, 0.0, CERCA, GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, c[6], "arbol_de_cerca")
			_nodo(lejos, centro, 0.0, CERCA, GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY, c[6], "arbol_de_cerca")
			_nodo(lejos, centro, CERCA, 0.0, GeometryInstance3D.SHADOW_CASTING_SETTING_ON, c[6], "arbol_de_cerca")
		else:
			_nodo(mm, centro, 0.0, c[4], GeometryInstance3D.SHADOW_CASTING_SETTING_ON if c[5] else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, c[6])


## Giro que acuesta algo sobre la pendiente del suelo en ese punto.
func _al_suelo(terreno: Terreno, x: float, z: float) -> Basis:
	var e := 0.12
	var n := Vector3(terreno.altura(x - e, z) - terreno.altura(x + e, z), 2.0 * e, terreno.altura(x, z - e) - terreno.altura(x, z + e)).normalized()
	return Basis(Quaternion(Vector3.UP, n))


# alcance: si esas distancias dependen del nivel de calidad, cuál de Nivel3D.VALORES las multiplica
func _nodo(mm: MultiMesh, donde: Vector3, desde: float, hasta: float, sombra: int, grupo: String, alcance := "") -> MultiMeshInstance3D:
	var n := MultiMeshInstance3D.new()
	n.multimesh = mm
	n.position = donde
	if alcance:
		Nivel3D.alcance(n, alcance, desde, hasta)
	else:
		n.visibility_range_begin = desde
		n.visibility_range_end = hasta
	n.cast_shadow = sombra
	n.add_to_group(grupo)
	add_child(n)
	return n


func _malla(nombre: String, tipo: String) -> Mesh:
	var clave := nombre + tipo
	if not _materiales.has(clave):
		var m: ArrayMesh = _mallas[nombre].duplicate()
		for s in m.get_surface_count():
			m.surface_set_material(s, _material(m.surface_get_material(s).resource_name, tipo))
		_materiales[clave] = m
	return _materiales[clave]


func _material(nombre: String, tipo: String) -> Material:
	var clave := nombre + ":" + (tipo if nombre != "corteza" or CORTEZAS.has(tipo) else "")
	if _materiales.has(clave):
		return _materiales[clave]
	var m: Material
	match nombre:
		"hojas":
			var suyas: Array = Mundos3D.de(HOJAS_DE)[tipo]
			m = _sombreador("hojas", {"lamina": "hojas_color", "color_a": suyas[0], "color_b": suyas[1], "flexion": suyas[2]})
		"roca":
			m = _sombreador("roca", {"suelo_color": "suelo_color", "risco_color": "risco_color", "risco_normal": "risco_normal",
				"matiz": Mundos3D.de(CANTOS) if tipo == "canto" else Mundos3D.de(PIEDRAS) if tipo in ["piedra", "lasca"] else Vector3(0.84, 0.82, 0.79),
				"verdor": Mundos3D.de([0.0, 0.75, 0.0]) if tipo == "canto" else 0.4 if tipo == "lasca" else 1.0, "veta": 0.35 if tipo == "canto" else 1.0,
				"escala": 0.42 if tipo == "acantilado" else 0.9, "capas": 1.0 if tipo == "acantilado" else 0.0})
			if tipo != "acantilado" and Mundos3D.actual == Mundos3D.ARIDO:      # la barranca es de tierra: un peñasco suelto, con sus canaletas, parecía manchado
				m.set_shader_parameter("risco_color", load(CARPETA + "risco_color.webp"))
				m.set_shader_parameter("risco_normal", load(CARPETA + "risco_normal.jpg"))
		"pasto":
			m = _sombreador("pasto", {"suelto": true, "claridad": 1.05})
		"corteza":
			m = _sombreador("corteza", {"corteza_color": "corteza_color", "corteza_normal": "corteza_normal"}.merged(CORTEZAS.get(tipo, {})))
	_materiales[clave] = m
	return m


func _sombreador(nombre: String, valores: Dictionary) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = Mundos3D.sombreador(nombre)
	for k in valores:
		var v: Variant = valores[k]
		m.set_shader_parameter(k, load(Mundos3D.arte(v)) if v is String else v)
	return m


# ---------- pasto: un solo reparto para todos los sectores; el sombreador lo apoya, lo tiñe y lo saca donde no va

## mitad: del medio al borde del mundo. ralo: desde qué distancia van las matas livianas. borde: más afuera que eso no se siembra.
func _pasto(mitad: float, ralo: float, borde: float) -> void:
	_ralo = ralo
	_repartos = [_reparto("pasto_0", matas_por_celda, 1), _reparto("pasto_lejos", int(matas_por_celda * 0.5), 2)]
	var n := int(mitad * 2.0 / SECTOR_PASTO)
	for i in n:
		for j in n:
			var c := (Vector2(i, j) + Vector2(0.5, 0.5)) * SECTOR_PASTO - Vector2.ONE * mitad
			if maxf(absf(c.x), absf(c.y)) > borde:
				continue
			for tupidas: bool in [true, false]:
				_pastos.append([_nodo(_repartos[0 if tupidas else 1], Vector3(c.x, 0, c.y), 0.0, 0.0, GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "pasto"), tupidas])
	_pasto_del_nivel()
	Nivel3D.cambio.connect(func(_nivel: int) -> void: _pasto_del_nivel())


# Cuántas matas se dibujan y hasta dónde. No se siembra de nuevo: están todas, y se usa la primera parte de la lista
func _pasto_del_nivel() -> void:
	var hasta: float = Nivel3D.de("pasto_hasta")
	var ralo: float = _ralo * Nivel3D.de("pasto_ralo")
	for mm in _repartos:
		mm.visible_instance_count = int(mm.get_meta("matas") * Nivel3D.de("pasto"))
		(mm.mesh.surface_get_material(0) as ShaderMaterial).set_shader_parameter("lejos", hasta)
		(mm.mesh.surface_get_material(0) as ShaderMaterial).set_shader_parameter("con_sombra", maxf(ralo, 0.01))
	for x: Array in _pastos:
		x[0].visibility_range_begin = 0.0 if x[1] else ralo
		x[0].visibility_range_end = maxf(ralo, 0.01) if x[1] else hasta      # 0 sería sin límite
		x[0].cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if x[1] and Nivel3D.de("pasto_con_sombra") else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


# Dos veces las matas de un sector: las de siempre, y el resto para las calidades más altas. Ordenadas de manera que cualquier primera parte de la lista queda
# pareja en todo el sector: la baja dibuja sólo la primera mitad de las de siempre
func _reparto(malla: String, densidad: int, semilla: int) -> MultiMesh:
	var azar := RandomNumberGenerator.new()
	azar.seed = semilla
	var lado := int(SECTOR_PASTO * sqrt(densidad))
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = _malla(malla, "pasto").duplicate()
	mm.mesh.surface_set_material(0, _sombreador("pasto", {"suelto": false}))
	var matas := lado * lado
	mm.instance_count = matas * 2
	mm.set_meta("matas", matas)
	var turno := range(matas)
	turno.sort_custom(func(i: int, j: int) -> bool: return _salteado(i % lado, i / lado) < _salteado(j % lado, j / lado))
	var lugar := PackedInt32Array()
	lugar.resize(matas)
	for k in matas:
		lugar[turno[k]] = k
	var b := PackedFloat32Array()
	b.resize(matas * 2 * 12)
	for q in matas * 2:
		var i := q % matas
		var e := azar.randf_range(0.8, 1.15)
		var a := azar.randf() * TAU
		var x := (float(i % lado) + azar.randf()) / lado * SECTOR_PASTO - SECTOR_PASTO / 2.0
		var z := (float(i / lado) + azar.randf()) / lado * SECTOR_PASTO - SECTOR_PASTO / 2.0
		var k := (lugar[i] + q - i) * 12
		b[k] = cos(a) * e; b[k + 2] = sin(a) * e; b[k + 3] = x
		b[k + 5] = e * azar.randf_range(0.85, 1.12)
		b[k + 8] = -sin(a) * e; b[k + 10] = cos(a) * e; b[k + 11] = z
	mm.buffer = b
	mm.custom_aabb = AABB(Vector3(-SECTOR_PASTO / 2, -1, -SECTOR_PASTO / 2), Vector3(SECTOR_PASTO, 6, SECTOR_PASTO))
	return mm


# El turno de un lugar en una grilla de 64 x 64, para que los primeros, sean cuantos sean, queden repartidos: el orden de Bayer
static func _salteado(x: int, z: int) -> int:
	var r := 0
	for k in 6:
		r = r << 2 | ((x ^ z) >> k & 1) << 1 | (z >> k & 1)
	return r
