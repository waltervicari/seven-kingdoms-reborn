# Lo que vuela, lo que pega y lo que arde: flechas, lanzones, piedras y balas con su forma y su material; la llamarada del lanzallamas; el estallido de una
# bala, la piedra que se hace pedazos, las chispas de un golpe, el humo de un cañón; y el fuego del suelo. Es sólo aspecto: sale de las listas de proyectiles
# y de efectos de la foto, y del fuego de cada casillero. Los dibujos de 1997 que se siguen son FL_ARROW, CANBALL, CATSTONE, CATFIRE, HITSPARK y CANSMOKE.
#
# Sin texturas nuevas: el humo usa la del humo de los edificios. Una orden de dibujo por clase de cosa, y ninguna si no hay de ésa a la vista.
# 7k-moderno. GPL-3.0-or-later.
class_name Tiros3D
extends Node3D

# Qué se ve volar por cada dibujo del original (PROYECTIL_SPRITE: el número de fila de la tabla SPRITE). El que no está, una flecha
const COSAS := {17: "bala", 28: "piedra", 45: "piedra", 31: "lanzon", 34: "lanzon", 37: "lanzon", 88: "saeta", 81: "lanza", 68: "jabalina", 50: "fuego", 52: "fuego"}
const ARDEN := {45: 0.55, 83: 0.32, 50: 0.62, 52: 0.70}      # con cuánta llama atrás, en casilleros
const CHISPAZO := [43, 44]           # EFECTO_SPRITE: HITSPARK y HITSPAR2, las chispas de un golpe
const CANONAZO := [62, 63]           # CANSMOKE y STEAM
const DE_DIOS := [54, 59, 85, 86, 87]      # GP_STAR, GJ_STAR, GE_STAR, GI_STAR y GZ_STAR, las estrellas de los poderes en el 2D: acá cada dios pone lo suyo
const MUERE := 8                     # PROYECTIL_ACCION: llegó, y está reventando
const CHORRO := 1.75                 # hasta dónde llega la llamarada desde la boca, en casilleros
const BOCA := Vector2(0.62, 0.50)    # dónde está la boca del lanzallamas: adelante del medio, y del suelo
const SALE := {"bala": 0.55, "lanzon": 0.5, "saeta": 0.7, "piedra": 0.1, "jabalina": 0.45}      # a cuántos casilleros del medio de quien tira aparece; lo demás, a 0,3
const DE_LA_MANO := Vector2(0.12, 1.06)      # el Doink la suelta por encima del hombro derecho: a cuánto del medio y del suelo (SUELTA, arte/unidades/doink.py)
const DURA := 1.1                    # segundos que tarda en irse el humo de un estallido, después de que el juego ya lo sacó
const POR_FUEGO := 3                 # llamas por casillero

var mapa: Mapa3D
var cielo: DiosesCielo3D             # la bola del dragón la pone él
var sangre: Sangre3D                 # en la gente, en vez de las chispas de un golpe va lo suyo
var sabios: DiosesSabios3D           # los que tiran o hacen algo propio: ver dioses_sabios3d.gd

var _llamas := Estelas3D.nodo("res://sombreadores/dragon_llama.gdshader", {"lamina": "res://arte/unidades/dragon_llama.webp"}, _cartel(Vector3(0, 0.5, 0)))
var quemado := Quemado3D.new()       # el suelo de donde arde, las brasas y el humo
var _chorros := Estelas3D.nodo("res://sombreadores/llamarada.gdshader", {}, _cartel(Vector3(0, 0.5, 0)))
var _nubes := Estelas3D.nodo("res://sombreadores/estallido.gdshader", {"humo": "res://arte/normandos/humo_color.webp"}, _cartel(Vector3.ZERO))
var _chispas := Estelas3D.nodo("res://sombreadores/chispas.gdshader", {}, _cartel(Vector3.ZERO))
var _cosas := {}                     # nombre -> su MultiMeshInstance3D
var _estallidos := {}                # id del proyectil o del efecto -> {donde, clase, hace, azar, agua}
var _vistos := {}
var de_flecha := 1.0                 # más larga que una de verdad, para que se la vea de lejos; con la cámara cerca, de su tamaño: lo pone Entidades3D
var _reloj := 0.0
var _puestas := -1                   # las llamas del suelo: de qué foto son, alrededor de dónde y hasta qué distancia
var _vivas := {}                     # casillero -> cuánto se ve arder, de 0 a 1
var _quietas := true                 # nadie está prendiendo ni apagándose
var _donde := Vector2.INF
var _hasta := 0.0


func _ready() -> void:
	var material := ShaderMaterial.new()
	material.shader = load("res://sombreadores/tiro.gdshader")
	var formas := _formas()
	for nombre: String in formas:
		var n := Estelas3D.nodo("", {}, formas[nombre])
		n.material_override = material
		n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		_cosas[nombre] = n
	for n: Node in _todos():
		add_child(n)
	quemado.mapa = mapa
	add_child(quemado)


func _todos() -> Array:
	return _cosas.values() + [_nubes, _llamas, _chorros, _chispas]


## delta = 0 en pausa.
func empezar(delta: float) -> void:
	_reloj += delta
	for n: MultiMeshInstance3D in _todos():
		if n != _llamas:
			n.set_meta("cuantos", 0)


# En el 2D cada dibujo lleva su corrimiento, y la posición que da la simulación termina hasta tres casilleros antes del blanco. Acá va derecho: de quien tira a
# donde pega
func proyectiles(b: PackedInt32Array, alfa: float) -> void:
	for i in range(0, b.size(), Simulacion.PROYECTIL_CAMPOS):
		if sabios and sabios.fuego(b, i, alfa, self):
			continue
		var id := b[i + Simulacion.PROYECTIL_ID]
		var cual := b[i + Simulacion.PROYECTIL_SPRITE]
		if cual == DiosesCielo3D.BOLA:
			cielo.del_dragon.bola(b, i, alfa, b[i + Simulacion.PROYECTIL_ACCION] == MUERE)
			continue
		var azar := fmod(id * 0.61803, 1.0)
		var origen := Vector2(Entidades3D.mundo(b[i + Simulacion.PROYECTIL_ORIGEN_X]), Entidades3D.mundo(b[i + Simulacion.PROYECTIL_ORIGEN_Y]))
		var blanco := Vector2(Entidades3D.mundo(b[i + Simulacion.PROYECTIL_BLANCO_X]), Entidades3D.mundo(b[i + Simulacion.PROYECTIL_BLANCO_Y]))
		if char(b[i + Simulacion.PROYECTIL_CLASE]) == "F":
			_llamarada(b, i, alfa, azar, origen, blanco)
			continue
		var cosa: String = COSAS.get(cual, "flecha")
		if b[i + Simulacion.PROYECTIL_ACCION] == MUERE:
			if cosa in ["bala", "piedra", "fuego"]:
				var en_el_agua := mapa.altura(blanco.x, blanco.y) < Mapa3D.AGUA      # le pega a un barco, en la cubierta
				reventar(id * 4, _sobre(blanco, 0.75 if en_el_agua else 0.22), cosa if not ARDEN.has(cual) else "bala", azar)
				continue
			if b[i + Simulacion.PROYECTIL_CUADRO] > 1 or b[i + Simulacion.PROYECTIL_PASO] != b[i + Simulacion.PROYECTIL_PASOS] + 1 or alfa > Sangre3D.LLEGA:
				continue                     # si no, le falta el último paso: hasta el cuerpo
		var pasos := maxf(b[i + Simulacion.PROYECTIL_PASOS], 1.0)
		var hecho := clampf((b[i + Simulacion.PROYECTIL_PASO] - 2 + alfa) / pasos, 0.0, 1.0)
		var va := blanco - origen
		var lejos := maxf(va.length(), 0.1)
		va /= lejos
		var sale := minf(SALE.get(cosa, 0.3), lejos * 0.5)
		var alto := lerpf(b[i + Simulacion.PROYECTIL_ALTURA_ANTES], b[i + Simulacion.PROYECTIL_ALTURA], alfa) / 32.0
		var sube := (b[i + Simulacion.PROYECTIL_ALTURA] - b[i + Simulacion.PROYECTIL_ALTURA_ANTES]) / 32.0
		var desde := _sobre(origen, 0.0).y + (0.95 if cosa == "piedra" else DE_LA_MANO.y if cosa == "jabalina" else 0.55)      # la cuchara de la catapulta está más alta que un arco
		var hasta := _sobre(blanco, 0.32).y
		var p := origen + va * lerpf(sale, lejos, hecho)
		if cosa == "jabalina":                 # ya va en el aire en el primer paso: esperando uno, quedaba colgada delante de la mano
			hecho = clampf((b[i + Simulacion.PROYECTIL_PASO] - 1 + alfa) / (pasos + 1.0), 0.0, 1.0)
			p = origen + va * lerpf(sale, lejos, hecho)
			p += Vector2(-va.y, va.x) * DE_LA_MANO.x * (1.0 - hecho)
		var lugar := Vector3(p.x, maxf(lerpf(desde, hasta, hecho) + alto, _sobre(p, 0.10).y), p.y)
		var rumbo := Vector3(va.x * (lejos - sale) / pasos, sube + (hasta - desde) / pasos, va.y * (lejos - sale) / pasos).normalized()
		if ARDEN.has(cual):
			_poner(_chorros, _acostado(lugar + rumbo * 0.07, -rumbo + Vector3.UP * 0.35, ARDEN[cual], ARDEN[cual] * 0.62), Color.WHITE, Color(0.5, azar, 1.0, 0))
		if cosa == "fuego":
			continue
		var base := Basis.looking_at(-rumbo)
		if cosa in ["piedra", "bala"]:         # da vueltas en el aire
			base = base * Basis(Vector3(1, 0.3 * azar, 0).normalized(), (b[i + Simulacion.PROYECTIL_PASO] + alfa) * (0.55 if cosa == "piedra" else 0.2))
		elif cosa == "flecha":
			base = base.scaled(Vector3.ONE * de_flecha)
		_poner(_cosas[cosa], Transform3D(base, lugar), Color(1, 1, 1, 1), Color(azar, 0, 0, 0))


# Sale de la boca, crece, y al final se corta y se va: FL_ARROW, trece cuadros
func _llamarada(b: PackedInt32Array, i: int, alfa: float, azar: float, origen: Vector2, blanco: Vector2) -> void:
	if b[i + Simulacion.PROYECTIL_ACCION] == MUERE:
		return
	var f := (b[i + Simulacion.PROYECTIL_CUADRO] - 1 + alfa) / maxf(b[i + Simulacion.PROYECTIL_CUADROS], 1.0)
	var r := Entidades3D.rumbo_de(b[i + Simulacion.PROYECTIL_DIR])      # para donde está puesto el lanzallamas, que tira a ocho lados
	var va := Vector2(sin(r), cos(r))
	var desde := _sobre(origen, BOCA.y) + Vector3(va.x, 0, va.y) * BOCA.x
	var hasta := _sobre(origen + va * clampf(origen.distance_to(blanco) + 0.25, BOCA.x + 0.7, BOCA.x + CHORRO), 0.22)
	_poner(_chorros, _acostado(desde, hasta - desde, desde.distance_to(hasta), 0.80), Color.WHITE, Color(clampf(f, 0.0, 1.0), azar, 0.0, 0.0))


func efectos(e: PackedInt32Array, alfa: float) -> void:
	for i in range(0, e.size(), Simulacion.EFECTO_CAMPOS):
		if e[i + Simulacion.EFECTO_TORNADO] or e[i + Simulacion.EFECTO_SPRITE] in DE_DIOS:
			continue
		if sangre and sangre.tapa(e[i + Simulacion.EFECTO_ID]):
			continue
		var p := Vector2(Entidades3D.mundo(e[i + Simulacion.EFECTO_X]), Entidades3D.mundo(e[i + Simulacion.EFECTO_Y]))
		var f := clampf((e[i + Simulacion.EFECTO_CUADRO] - 1 + alfa) / maxf(e[i + Simulacion.EFECTO_CUADROS], 1.0), 0.0, 1.0)
		var azar := fmod(e[i + Simulacion.EFECTO_ID] * 0.61803, 1.0)
		var cual := e[i + Simulacion.EFECTO_SPRITE]
		if cual in CANONAZO:
			var r := Entidades3D.rumbo_de(e[i + Simulacion.EFECTO_DIR])
			p += Vector2(sin(r), cos(r)) * (0.85 if cual == 62 else 0.0)      # en la boca del cañón
			reventar(e[i + Simulacion.EFECTO_ID] * 4 + 1, _sobre(p, 0.42), "humo", azar)
			continue
		var clara := Color(1.0, 0.80, 0.35) if cual in CHISPAZO else Color(1.0, 0.92, 0.70)
		_poner(_chispas, Transform3D(Basis().scaled(Vector3.ONE * (0.62 if cual in CHISPAZO else 0.95)), _sobre(p, 0.48)), clara, Color(f, azar, 0.0 if cual in CHISPAZO else 1.0, 0))


## Algo reventó, o echó humo: se puede llamar en cada cuadro, y empieza una sola vez. id: uno por cosa. clase: bala, piedra, humo o polvorin (el carro explosivo).
func reventar(id: int, donde: Vector3, clase: String, azar: float) -> void:
	if not _vistos.has(id):
		_estallidos[id] = {"donde": donde, "clase": clase, "hace": 0.0, "azar": azar}
	_vistos[id] = _reloj


# El fuego de cada casillero (de 0 a 100): tres llamas juntas, una grande y dos chicas, siempre en el mismo lugar, que prenden y se apagan de a poco. Donde hay un árbol, dos van en la copa.
# Lo que le hacen al suelo, las brasas y el humo, en quemado3d.gd. Las mece el sombreador, así que sólo se
# vuelven a poner si cambió el fuego (cuando: en qué foto) o si la cámara se fue lejos. delta = 0 en pausa
func fuegos(donde: Dictionary, cuando: int, medio: Vector2, radio: float, delta: float) -> void:
	quemado.dibujar(_vivas, delta, false)
	if _puestas == cuando and _quietas and _donde.distance_to(medio) + radio < _hasta:
		return
	var recien := _puestas < 0
	_quietas = true
	for c: int in donde:
		var va := 0.45 + 0.55 * clampf(donde[c] / 100.0, 0.0, 1.0)
		_vivas[c] = move_toward(_vivas.get(c, 0.0), va, delta * 2.2) if _puestas >= 0 else va      # al abrir la partida, como estaba
		_quietas = _quietas and _vivas[c] == va
	for c: int in _vivas.keys():
		if not donde.has(c):
			_vivas[c] = move_toward(_vivas[c], 0.0, delta * 2.2)
			_quietas = false
			if _vivas[c] == 0.0:
				_vivas.erase(c)
	if recien and _vivas:
		quemado.dibujar(_vivas, delta, true)
	_puestas = cuando
	_donde = medio
	_hasta = radio + 6.0
	radio = _hasta
	_llamas.set_meta("cuantos", 0)
	var grandes: Array[Array] = []
	for c: int in _vivas:
		var p := Vector2(c % Simulacion.MAPA + 0.5 - Mapa3D.MITAD, c / Simulacion.MAPA + 0.5 - Mapa3D.MITAD)
		if p.distance_squared_to(medio) > radio * radio:
			continue
		var fuerza: float = _vivas[c]
		var fila := c / Simulacion.MAPA                # sin ella, la llama de un casillero caía igual que la del de abajo, y se veían en columnas
		p += Vector2(fmod(c * 0.7549 + fila * 0.3819, 1.0) - 0.5, fmod(c * 0.5698 + fila * 0.2361, 1.0) - 0.5) * 0.45      # con más, la llama quedaba al lado de su mancha
		var arbol: Vector3 = mapa.vegetacion.arbol_en(c)      # con un árbol, dos de las tres van en la copa: abajo no se ven, y es él lo que arde
		for k in POR_FUEGO:
			var azar := fmod(c * 0.61803 + k * 0.381, 1.0)
			var a := k * 2.1 + c * 1.7
			var q := p + Vector2(cos(a), sin(a)) * 0.13 * k
			var talla := (1.24 - 0.34 * k) * (0.72 + 0.56 * fmod(azar * 7.0, 1.0)) * fuerza * (0.62 + 0.62 * fmod(c * 0.3247, 1.0))
			var sube := -0.03
			var asoma := 0.0
			if arbol and k < 2:
				q = Vector2(arbol.x, arbol.z) + Vector2(cos(a), sin(a)) * arbol.y * (0.06 + 0.12 * k)
				sube = arbol.y * (0.44 if k else 0.66)
				asoma = arbol.y * 0.26
				talla = maxf(talla, 0.62 * fuerza) * clampf(arbol.y * 0.55, 0.7, 1.25)
			var lugar := Vector3(q.x, mapa.altura(q.x, q.y) + sube, q.y)
			_poner(_llamas, Transform3D(Basis().scaled(Vector3(talla * 1.15, talla * 1.25, talla)), lugar), Color.WHITE, Color(azar, fuerza, asoma, 0))
			if k == 0:
				grandes.append([lugar, talla, azar])
	Estelas3D.subir_uno(_llamas)
	quemado.sueltan(grandes)


## Después de poner todo. delta = 0 en pausa.
func subir(delta: float) -> void:
	for id: int in _vistos.keys():
		if _reloj - _vistos[id] > 1.0:
			_vistos.erase(id)
	for id: int in _estallidos.keys():
		var s: Dictionary = _estallidos[id]
		s.hace += delta
		var dura: float = DURA * (2.0 if s.clase == "polvorin" else 1.0)
		if s.hace >= dura:
			_estallidos.erase(id)
		elif s.clase == "piedra":
			_pedazos(s)
		else:
			_bocanadas(s, s.hace / dura)
	for n: MultiMeshInstance3D in _todos():
		if n != _llamas:
			Estelas3D.subir_uno(n)


# El fuego que se abre y se vuelve humo, según cuánto hace (0 a 1)
func _bocanadas(s: Dictionary, h: float) -> void:
	var talla: float = {"bala": 0.50, "humo": 0.38, "polvorin": 1.15}[s.clase]
	var fuego: float = {"bala": 1.0, "humo": 0.40, "polvorin": 1.0}[s.clase]
	var cuantas: int = {"bala": 4, "humo": 3, "polvorin": 9}[s.clase]
	var abre := 1.0 - exp(-4.5 * h)
	for k in cuantas:
		var a: float = s.azar * TAU + k * 2.4
		var lejos := sqrt((k + 0.4) / cuantas) * talla * 0.62
		var d := Vector3(cos(a) * lejos, talla * (0.10 + 0.30 * fmod(k * 0.618, 1.0)), sin(a) * lejos) * abre + Vector3(0.10, 0.55, -0.03) * h * talla
		_poner(_nubes, Transform3D(Basis().scaled(Vector3.ONE * talla * (0.50 + 0.85 * sqrt(h)) * (0.80 + 0.4 * fmod(s.azar * 5.0 + k * 0.37, 1.0))), s.donde + d), Color(0.60, 0.585, 0.57),
				Color(h, fmod(s.azar + k * 0.29, 1.0), fuego, 0))
	if h < 0.42 and s.clase != "humo":
		_poner(_chispas, Transform3D(Basis().scaled(Vector3.ONE * talla * 2.6), s.donde + Vector3.UP * 0.12), Color(1.0, 0.72, 0.28), Color(h / 0.42, s.azar, 0, 0))


# La piedra se parte: polvo, y siete pedazos que saltan, caen y se achican hasta irse
func _pedazos(s: Dictionary) -> void:
	var h: float = s.hace / DURA
	for k in 3:
		var a: float = s.azar * TAU + k * TAU / 3.0
		_poner(_nubes, Transform3D(Basis().scaled(Vector3.ONE * 0.42 * (0.55 + 0.95 * sqrt(h))), s.donde + Vector3(cos(a), 0.4, sin(a)) * 0.20 * (1.0 - exp(-4.0 * h))), Color(0.62, 0.54, 0.43),
				Color(h, fmod(s.azar + k * 0.29, 1.0), 0, 0))
	for k in 7:
		var a: float = s.azar * 9.0 + k * 0.9
		var sube := 1.4 + 0.8 * fmod(s.azar * 3.0 + k * 0.53, 1.0)
		var t := minf(s.hace, sube / 4.6)      # hasta que toca el suelo
		var lejos := (0.9 + 0.7 * fmod(s.azar * 11.0 + k * 0.41, 1.0)) * t
		var talla := (0.26 + 0.26 * fmod(s.azar * 13.0 + k * 0.3, 1.0)) * clampf((1.0 - h) * 4.0, 0.0, 1.0)
		_poner(_cosas.piedra, Transform3D(Basis(Vector3(sin(a), 0.4, cos(a)).normalized(), t * 14.0).scaled(Vector3.ONE * talla),
				s.donde + Vector3(cos(a) * lejos, sube * t - 4.6 * t * t - 0.19, sin(a) * lejos)), Color.WHITE, Color(fmod(s.azar + k * 0.2, 1.0), 0, 0, 0))


func _sobre(p: Vector2, alto: float) -> Vector3:
	return Vector3(p.x, maxf(mapa.altura(p.x, p.y), Mapa3D.AGUA) + alto, p.y)


# Un cartel que nace en un punto y se estira para un lado: el sombreador lo gira sobre ese eje, de cara a la cámara
static func _acostado(desde: Vector3, para: Vector3, largo: float, ancho: float) -> Transform3D:
	var y := para.normalized()
	var x := y.cross(Vector3.UP if absf(y.y) < 0.95 else Vector3.RIGHT).normalized()
	return Transform3D(Basis(x * ancho, y * largo, x.cross(y) * ancho), desde)


static func _poner(n: MultiMeshInstance3D, t: Transform3D, c: Color, propio: Color) -> void:
	Estelas3D.poner(n, t, c, propio)


static func _cartel(medio: Vector3) -> QuadMesh:
	var q := QuadMesh.new()
	q.center_offset = medio
	return q


# ---------- las formas. COLOR del vértice: el color, y cuánto tiene de metal

const MADERA := Color(0.36, 0.24, 0.145, 0.0)
const PALO := Color(0.30, 0.19, 0.12, 0.0)
const FRESNO := Color(0.50, 0.38, 0.25, 0.0)
const HIERRO := Color(0.20, 0.20, 0.21, 0.85)
const ACERO := Color(0.62, 0.63, 0.64, 1.0)
const PLUMA := Color(0.78, 0.74, 0.66, 0.0)
const SOGA := Color(0.55, 0.45, 0.30, 0.0)
const PIEDRA := Color(0.34, 0.315, 0.285, 0.0)


# Todas vuelan hacia +Z, con el medio en el origen
static func _formas() -> Dictionary:
	var r := {}
	var st := _abrir()
	_vara(st, [[-0.33, 0.011, FRESNO], [0.24, 0.011, FRESNO]], 5)      # más gruesa que una de verdad: a la cámara de juego tiene que verse
	_vara(st, [[0.23, 0.015, SOGA], [0.26, 0.014, SOGA]], 5)
	_punta(st, 0.25, 0.37, 0.034, 0.010, ACERO)
	for k in 3:                                       # tres plumas
		var g := k * TAU / 3.0
		var l := Vector3(sin(g), cos(g), 0)
		_dos_caras(st, [l * 0.010 + Vector3.BACK * -0.17, l * 0.046 + Vector3.BACK * -0.22, l * 0.046 + Vector3.BACK * -0.33, l * 0.010 + Vector3.BACK * -0.31], PLUMA)
	r["flecha"] = st

	st = _abrir()                                     # el lanzón de la balista: el mismo que lleva montado
	_vara(st, [[-0.50, 0.018, HIERRO], [-0.46, 0.024, HIERRO], [-0.44, 0.020, MADERA], [0.22, 0.022, MADERA], [0.24, 0.028, HIERRO], [0.31, 0.024, HIERRO]], 7)
	_punta(st, 0.29, 0.56, 0.068, 0.022, ACERO)
	for s in [-1.0, 1.0]:
		_dos_caras(st, [Vector3(s * 0.018, 0, -0.30), Vector3(s * 0.065, 0, -0.38), Vector3(s * 0.065, 0, -0.47), Vector3(s * 0.018, 0, -0.45)], HIERRO)
	r["lanzon"] = st

	st = _abrir()                                     # la del unicornio: gruesa, de madera, y de tres filos con púas para atrás
	_vara(st, [[-0.45, 0.030, MADERA], [0.12, 0.034, MADERA], [0.13, 0.044, SOGA], [0.19, 0.044, SOGA], [0.20, 0.030, HIERRO]], 7)
	for k in 3:
		var g := k * TAU / 3.0
		var l := Vector3(sin(g), cos(g), 0)
		_dos_caras(st, [Vector3(0, 0, 0.50), l * 0.125 + Vector3.BACK * 0.13, l * 0.030 + Vector3.BACK * 0.21], ACERO)
	r["saeta"] = st

	st = _abrir()                                     # la lanza zulú
	_vara(st, [[-0.42, 0.007, FRESNO], [0.0, 0.012, FRESNO], [0.22, 0.010, FRESNO]], 5)
	_vara(st, [[0.17, 0.015, SOGA], [0.23, 0.014, SOGA]], 5)
	_punta(st, 0.22, 0.44, 0.036, 0.010, ACERO)
	r["lanza"] = st

	st = _abrir()                                     # la del Doink, que es la única que usa RM_ARROW: igual a la que tiene en la mano, de tamaño y de color, y agarrada del mismo lugar
	_vara(st, [[-0.66, 0.0125, PALO], [0.0, 0.0135, PALO], [0.60, 0.0145, PALO]], 6)
	_vara(st, [[0.51, 0.0195, SOGA], [0.61, 0.0185, SOGA]], 6)
	_punta(st, 0.60, 0.87, 0.046, 0.013, ACERO)
	r["jabalina"] = st

	st = _abrir()
	_bola(st, 0.078, HIERRO, 0.0, 10, 7)
	r["bala"] = st
	st = _abrir()
	_bola(st, 0.118, PIEDRA, 0.30, 9, 7)
	r["piedra"] = st
	for n: String in r:
		(r[n] as SurfaceTool).generate_normals()
		r[n] = r[n].commit()
	return r


static func _abrir() -> SurfaceTool:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	return st


static func _cara(st: SurfaceTool, v: Array, c: Array, liso: bool) -> void:
	st.set_smooth_group(0 if liso else -1)
	for k in range(1, v.size() - 1):
		for q in [0, k, k + 1]:
			st.set_color(c[q])
			st.add_vertex(v[q])


static func _dos_caras(st: SurfaceTool, v: Array, color: Color) -> void:
	var c := v.map(func(_p: Vector3) -> Color: return color)
	_cara(st, v, c, false)
	v = v.duplicate()
	v.reverse()
	_cara(st, v, c, false)


# Un palo a lo largo de Z: [z, radio, color] de atrás para adelante, tapado en las dos puntas
static func _vara(st: SurfaceTool, perfil: Array, lados: int) -> void:
	perfil = [[perfil[0][0], 0.0, perfil[0][2]]] + perfil + [[perfil[-1][0], 0.0, perfil[-1][2]]]
	for i in lados:
		var a := Vector3(cos(TAU * i / lados), sin(TAU * i / lados), 0)
		var b := Vector3(cos(TAU * (i + 1) / lados), sin(TAU * (i + 1) / lados), 0)
		for k in perfil.size() - 1:
			var p: Array = perfil[k]
			var q: Array = perfil[k + 1]
			_cara(st, [a * p[1] + Vector3.BACK * p[0], a * q[1] + Vector3.BACK * q[0], b * q[1] + Vector3.BACK * q[0], b * p[1] + Vector3.BACK * p[0]], [p[2], q[2], q[2], p[2]], k > 0 and k < perfil.size() - 2)


# Un hierro de lanza: ancho, con nervio al medio y el filo más claro
static func _punta(st: SurfaceTool, desde: float, hasta: float, ancho: float, grueso: float, color: Color) -> void:
	var panza := lerpf(desde, hasta, 0.32)
	var filo := Color(minf(color.r * 1.3, 1.0), minf(color.g * 1.3, 1.0), minf(color.b * 1.3, 1.0), color.a)
	for x in [-1.0, 1.0]:
		for y in [-1.0, 1.0]:
			var v := [Vector3(0, y * grueso * 0.6, desde), Vector3(x * ancho * 0.25, 0, desde), Vector3(x * ancho, 0, panza), Vector3(0, 0, hasta), Vector3(0, y * grueso, panza)]
			var c := [color, color, filo, filo, color]
			if x * y > 0.0:
				v.reverse()
				c.reverse()
			_cara(st, v, c, false)


# Una bola; con desparejo > 0, una piedra
static func _bola(st: SurfaceTool, radio: float, color: Color, desparejo: float, lados: int, filas: int) -> void:
	var azar := RandomNumberGenerator.new()
	azar.seed = 7
	var v := []
	var c := []
	for f in filas + 1:
		var a := PI * f / filas
		var fila := []
		var suyos := []
		for i in lados:
			var g := TAU * i / lados
			var k := 1.0 - desparejo * azar.randf() if f % filas else 1.0 - desparejo * 0.4
			fila.append(Vector3(sin(a) * cos(g), cos(a) * (1.0 - desparejo * 0.35), sin(a) * sin(g)) * radio * k)
			var t := 1.0 + desparejo * azar.randf_range(-0.9, 0.7)
			suyos.append(Color(color.r * t, color.g * t, color.b * t, color.a))
		v.append(fila)
		c.append(suyos)
	for f in filas:
		for i in lados:
			var j := (i + 1) % lados
			_cara(st, [v[f][i], v[f][j], v[f + 1][j], v[f + 1][i]], [c[f][i], c[f][j], c[f + 1][j], c[f + 1][i]], desparejo == 0.0)
